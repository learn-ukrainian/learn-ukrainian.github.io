"""Check public YouTube URLs via the Gemini API using file_data inputs.

Reuses the existing Gemini API-key route binding from
``lu_machinery.dispatcher.providers.opencode.gemini_api_binding`` together with
``scripts.ocr._credentials.load_credential`` — no new credential path is added,
no environment variable is read, and no key or key path is ever printed.

Public YouTube URLs are sent directly to Gemini's ``generateContent`` endpoint
as ``file_data.file_uri``. This script never downloads video, never invokes
yt-dlp, and never fetches or scrapes youtube.com pages.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ocr._credentials import CredentialError, load_credential

DEFAULT_MODEL = "gemini-4-hydrogen"
DEFAULT_ACCOUNT = "a"
DEFAULT_TIMEOUT_SECONDS = 120.0
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_ERROR_BODY_CHARS = 500

_ALLOWED_ACCOUNTS = frozenset({"a", "b"})
_ALLOWED_YOUTUBE_HOSTS = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "youtu.be",
        "www.youtu.be",
        "youtube-nocookie.com",
        "www.youtube-nocookie.com",
    }
)
_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_MODEL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,127}$")
_GOOGLE_KEY_LIKE_RE = re.compile(r"AIza[0-9A-Za-z_-]{16,}")

RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "plays": {"type": "STRING", "enum": ["yes", "no"]},
        "shows": {"type": "STRING"},
        "spoken_languages": {"type": "ARRAY", "items": {"type": "STRING"}},
        "speakers": {"type": "STRING"},
        "length": {"type": "STRING"},
        "matches_description": {
            "type": "STRING",
            "enum": ["yes", "no", "partial", "unknown"],
        },
        "match_notes": {"type": "STRING"},
    },
    "required": [
        "plays",
        "shows",
        "spoken_languages",
        "speakers",
        "length",
        "matches_description",
        "match_notes",
    ],
}

HttpPostFn = Callable[[str, dict[str, str], bytes, float], tuple[int, str]]


class MediaCheckError(Exception):
    """Value-free error raised for invalid inputs, credentials, or transport setup."""


@dataclass(frozen=True)
class VideoSpec:
    """One public YouTube video to inspect and its expected description."""

    video_id: str
    url: str
    description: str
    label: str = ""


@dataclass(frozen=True)
class VideoCheckResult:
    """Structured inspection result for one YouTube video."""

    video_id: str
    url: str
    label: str
    description: str
    plays: str
    shows: str
    spoken_languages: list[str]
    speakers: str
    length: str
    matches_description: str
    match_notes: str
    error: str | None = None


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so the x-goog-api-key header never leaves the API host."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        return None


def redact_secret(text: str, secret: str) -> str:
    """Remove raw/encoded forms of ``secret`` and key-like tokens from ``text``."""
    sanitized = text
    if secret:
        variants = {secret, urllib.parse.quote(secret, safe="")}
        json_escaped = json.dumps(secret)[1:-1]
        if json_escaped:
            variants.add(json_escaped)
        for variant in sorted(variants, key=len, reverse=True):
            sanitized = sanitized.replace(variant, "<REDACTED>")
    return _GOOGLE_KEY_LIKE_RE.sub("<REDACTED>", sanitized)


def normalize_youtube_url(raw: str) -> tuple[str, str]:
    """Validate a public YouTube URL or 11-char ID; return ``(video_id, canonical_url)``."""
    candidate = raw.strip()
    if not candidate or any(ord(ch) < 32 or ord(ch) == 127 for ch in candidate):
        raise MediaCheckError("invalid YouTube URL or video ID: empty or control characters")

    if _VIDEO_ID_RE.fullmatch(candidate):
        video_id = candidate
        return video_id, f"https://www.youtube.com/watch?v={video_id}"

    parsed = urllib.parse.urlsplit(candidate)
    if parsed.scheme not in {"http", "https"}:
        raise MediaCheckError("invalid YouTube URL: scheme must be http or https")
    host = (parsed.hostname or "").lower()
    if host not in _ALLOWED_YOUTUBE_HOSTS:
        raise MediaCheckError("invalid YouTube URL: host is not a YouTube domain")
    if parsed.username is not None or parsed.password is not None:
        raise MediaCheckError("invalid YouTube URL: userinfo is not permitted")

    video_id = ""
    path_parts = [part for part in parsed.path.split("/") if part]
    if host in {"youtu.be", "www.youtu.be"}:
        if len(path_parts) == 1:
            video_id = path_parts[0]
    elif parsed.path == "/watch":
        values = urllib.parse.parse_qs(parsed.query).get("v", [])
        if len(values) == 1:
            video_id = values[0]
    elif len(path_parts) == 2 and path_parts[0] in {"shorts", "embed", "live"}:
        video_id = path_parts[1]

    if not _VIDEO_ID_RE.fullmatch(video_id):
        raise MediaCheckError("invalid YouTube URL: missing or malformed 11-character video ID")

    return video_id, f"https://www.youtube.com/watch?v={video_id}"


def validate_model_name(model: str) -> str:
    """Validate a Gemini API model identifier before building the endpoint URL."""
    cleaned = model.strip()
    if not _MODEL_NAME_RE.fullmatch(cleaned):
        raise MediaCheckError("invalid Gemini model identifier")
    return cleaned


def load_gemini_api_key(account: str = DEFAULT_ACCOUNT) -> str:
    """Load the API key via the existing Gemini API-key route binding and loader.

    Neither the key value nor the bound key-file path is ever included in raised
    error messages.
    """
    if account not in _ALLOWED_ACCOUNTS:
        raise MediaCheckError(f"invalid Gemini account {account!r}: expected one of {sorted(_ALLOWED_ACCOUNTS)}")

    try:
        from lu_machinery.dispatcher.providers.opencode import gemini_api_binding

        binding = gemini_api_binding(account)
    except ValueError as exc:
        detail = str(exc).split(":", 1)[0]
        raise MediaCheckError(f"gemini_api_binding_refused: {detail}") from None
    except Exception as exc:
        raise MediaCheckError(f"gemini_api_binding_error: {type(exc).__name__}") from None

    try:
        return load_credential(binding.key_file)
    except CredentialError as exc:
        raise MediaCheckError(f"gemini_api_key_refused: {type(exc).__name__}") from None
    except Exception as exc:
        raise MediaCheckError(f"gemini_api_key_error: {type(exc).__name__}") from None


def build_prompt(description: str) -> str:
    """Build the inspection prompt for one video."""
    expected = description.strip() or "(no description provided)"
    return (
        "Watch this public YouTube video carefully (both visuals and audio) and report what is actually in it.\n"
        f"Expected description: {expected}\n\n"
        "Return a JSON object with these exact keys:\n"
        '- "plays": "yes" if the video plays and you could inspect its content, otherwise "no".\n'
        '- "shows": concise description of what visually appears on screen.\n'
        '- "spoken_languages": list of spoken languages heard (use ["none"] if silent/music only).\n'
        '- "speakers": brief description of the speaker(s) (count, apparent role/voice, or "none").\n'
        '- "length": approximate total duration as M:SS (or "unknown").\n'
        '- "matches_description": "yes", "no", "partial", or "unknown".\n'
        '- "match_notes": one short sentence explaining how the video matches or diverges from the expected description.\n'
        'Do not guess if the video cannot be viewed; set plays to "no" and matches_description to "unknown".'
    )


def build_request_body(video: VideoSpec) -> bytes:
    """Build the Gemini ``generateContent`` JSON body for a YouTube URL."""
    payload = {
        "contents": [
            {
                "parts": [
                    {"file_data": {"file_uri": video.url}},
                    {"text": build_prompt(video.description)},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "responseMimeType": "application/json",
            "responseSchema": RESPONSE_SCHEMA,
        },
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def default_http_post(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, str]:
    """POST JSON to the Gemini API endpoint without following redirects."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != "generativelanguage.googleapis.com":
        raise MediaCheckError("refusing to send Gemini API key to unexpected host")

    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(request, timeout=timeout) as response:
            status = int(getattr(response, "status", 200))
            raw = response.read().decode("utf-8", errors="replace")
            return status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp is not None else str(exc.reason)
        return int(exc.code), raw


def _parse_gemini_response(raw_body: str, api_key: str) -> dict[str, Any]:
    """Extract and validate the structured JSON object from a Gemini API response."""
    data = json.loads(raw_body)
    if not isinstance(data, dict):
        raise ValueError("Gemini API response is not a JSON object")

    prompt_feedback = data.get("promptFeedback")
    if isinstance(prompt_feedback, dict) and prompt_feedback.get("blockReason"):
        reason = redact_secret(str(prompt_feedback["blockReason"]), api_key)
        raise ValueError(f"blocked by API: {reason}")

    candidates = data.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("Gemini API response contained no candidates")

    candidate = candidates[0]
    if not isinstance(candidate, dict):
        raise ValueError("Gemini API candidate is not an object")

    content = candidate.get("content")
    parts = content.get("parts") if isinstance(content, dict) else None
    if not isinstance(parts, list) or not parts:
        finish = redact_secret(str(candidate.get("finishReason") or "empty"), api_key)
        raise ValueError(f"Gemini API candidate contained no content parts ({finish})")

    text_chunks = [part["text"] for part in parts if isinstance(part, dict) and isinstance(part.get("text"), str)]
    text = "\n".join(text_chunks).strip()
    if not text:
        raise ValueError("Gemini API candidate contained no text")

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("model JSON output is not an object")
    return parsed


def _error_result(video: VideoSpec, message: str, api_key: str) -> VideoCheckResult:
    return VideoCheckResult(
        video_id=video.video_id,
        url=video.url,
        label=video.label,
        description=video.description,
        plays="no",
        shows="",
        spoken_languages=[],
        speakers="",
        length="",
        matches_description="unknown",
        match_notes="",
        error=redact_secret(message, api_key)[:MAX_ERROR_BODY_CHARS],
    )


def _extract_error_summary(raw_body: str, status: int, api_key: str) -> str:
    try:
        payload = json.loads(raw_body)
        if isinstance(payload, dict) and isinstance(payload.get("error"), dict):
            err = payload["error"]
            code = err.get("status") or err.get("code") or status
            msg = str(err.get("message") or "").strip()
            if msg:
                return redact_secret(f"HTTP {status} ({code}): {msg}", api_key)[:MAX_ERROR_BODY_CHARS]
    except json.JSONDecodeError:
        pass
    snippet = redact_secret(raw_body.strip(), api_key)[:MAX_ERROR_BODY_CHARS]
    return f"HTTP {status}: {snippet}" if snippet else f"HTTP {status}"


def check_video(
    video: VideoSpec,
    *,
    api_key: str,
    model: str = DEFAULT_MODEL,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    http_post: HttpPostFn = default_http_post,
) -> VideoCheckResult:
    """Ask Gemini to inspect one public YouTube video."""
    model_id = validate_model_name(model)
    endpoint = f"{GEMINI_API_BASE}/{model_id}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    body = build_request_body(video)

    try:
        status, raw_body = http_post(endpoint, headers, body, timeout)
    except MediaCheckError as exc:
        return _error_result(video, str(exc), api_key)
    except Exception as exc:
        return _error_result(video, f"request failed ({type(exc).__name__}): {exc}", api_key)

    if status < 200 or status >= 300:
        return _error_result(video, _extract_error_summary(raw_body, status, api_key), api_key)

    try:
        parsed = _parse_gemini_response(raw_body, api_key)
    except (json.JSONDecodeError, ValueError) as exc:
        return _error_result(video, f"invalid API response: {exc}", api_key)

    def _clean_str(key: str) -> str:
        value = parsed.get(key, "")
        return redact_secret(str(value), api_key).strip()

    raw_langs = parsed.get("spoken_languages")
    if isinstance(raw_langs, list):
        languages = [redact_secret(str(item), api_key).strip() for item in raw_langs if str(item).strip()]
    elif isinstance(raw_langs, str) and raw_langs.strip():
        languages = [redact_secret(raw_langs, api_key).strip()]
    else:
        languages = []

    plays = _clean_str("plays").lower()
    if plays not in {"yes", "no"}:
        plays = "no"
    matches = _clean_str("matches_description").lower()
    if matches not in {"yes", "no", "partial", "unknown"}:
        matches = "unknown"

    return VideoCheckResult(
        video_id=video.video_id,
        url=video.url,
        label=video.label,
        description=video.description,
        plays=plays,
        shows=_clean_str("shows"),
        spoken_languages=languages,
        speakers=_clean_str("speakers"),
        length=_clean_str("length"),
        matches_description=matches,
        match_notes=_clean_str("match_notes"),
        error=None,
    )


def _md_cell(value: str) -> str:
    collapsed = " ".join(value.replace("\r", " ").replace("\n", " ").split())
    return collapsed.replace("|", "\\|")


def render_markdown_table(results: Sequence[VideoCheckResult]) -> str:
    """Render inspection results as a compact GitHub-flavored Markdown table."""
    lines = [
        "| Video | Label | Plays | Length | Spoken language(s) | Speakers | Shows | Matches | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in results:
        video_cell = f"[{item.video_id}]({item.url})"
        langs = ", ".join(item.spoken_languages) if item.spoken_languages else "—"
        notes = f"ERROR: {item.error}" if item.error else item.match_notes
        row = [
            video_cell,
            _md_cell(item.label or "—"),
            _md_cell(item.plays),
            _md_cell(item.length or "—"),
            _md_cell(langs),
            _md_cell(item.speakers or "—"),
            _md_cell(item.shows or "—"),
            _md_cell(item.matches_description),
            _md_cell(notes or "—"),
        ]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


def load_specs_from_json(raw: str) -> list[VideoSpec]:
    """Parse a JSON array of video specs (keys: ``url`` or ``id``, ``description``, optional ``label``)."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise MediaCheckError(f"invalid input JSON: {exc.msg}") from None

    if not isinstance(data, list) or not data:
        raise MediaCheckError("input JSON must be a non-empty list of objects")

    specs: list[VideoSpec] = []
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise MediaCheckError(f"input entry {index} must be a JSON object")
        raw_url = entry.get("url") or entry.get("id")
        if not isinstance(raw_url, str):
            raise MediaCheckError(f"input entry {index} must include string 'url' or 'id'")
        description = entry.get("description", "")
        if not isinstance(description, str):
            raise MediaCheckError(f"input entry {index} 'description' must be a string")
        label = entry.get("label", "")
        if not isinstance(label, str):
            raise MediaCheckError(f"input entry {index} 'label' must be a string")
        video_id, canonical_url = normalize_youtube_url(raw_url)
        specs.append(VideoSpec(video_id=video_id, url=canonical_url, description=description, label=label))
    return specs


def build_report(
    results: Sequence[VideoCheckResult],
    *,
    model: str,
    account: str,
) -> dict[str, Any]:
    """Assemble the JSON report envelope."""
    return {
        "model": model,
        "account": account,
        "checked_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": len(results),
        "errors": sum(1 for item in results if item.error),
        "results": [asdict(item) for item in results],
    }


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check public YouTube URLs with the Gemini API (file_data input).",
    )
    parser.add_argument(
        "--input",
        help="Path to a JSON array of {url|id, description, optional label} objects, or '-' for stdin.",
    )
    parser.add_argument("--url", help="Single public YouTube URL or 11-character video ID.")
    parser.add_argument("--description", default="", help="Expected description when using --url.")
    parser.add_argument("--label", default="", help="Optional short label when using --url.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model ID (default: {DEFAULT_MODEL}).")
    parser.add_argument(
        "--account",
        default=DEFAULT_ACCOUNT,
        choices=sorted(_ALLOWED_ACCOUNTS),
        help=f"Existing Gemini API-key route account binding (default: {DEFAULT_ACCOUNT}).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"Per-video HTTP timeout in seconds (default: {DEFAULT_TIMEOUT_SECONDS}).",
    )
    parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="Stdout format when not redirected exclusively to files (default: json).",
    )
    parser.add_argument("--json-out", help="Optional path to write the JSON report.")
    parser.add_argument("--markdown-out", help="Optional path to write the Markdown table.")
    return parser.parse_args(argv)


def main(
    argv: Sequence[str] | None = None,
    *,
    key_loader: Callable[[str], str] = load_gemini_api_key,
    http_post: HttpPostFn = default_http_post,
) -> int:
    """CLI entrypoint. Exit 0 if all videos checked cleanly, 1 on API/credential error, 2 on bad args."""
    args = _parse_args(argv)

    if bool(args.input) == bool(args.url):
        sys.stderr.write("error: pass exactly one of --input or --url\n")
        return 2

    if not math.isfinite(args.timeout) or args.timeout <= 0:
        sys.stderr.write("error: --timeout must be a finite positive number\n")
        return 2

    try:
        model = validate_model_name(args.model)
        if args.input:
            raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
            specs = load_specs_from_json(raw)
        else:
            video_id, canonical_url = normalize_youtube_url(args.url)
            specs = [VideoSpec(video_id=video_id, url=canonical_url, description=args.description, label=args.label)]
    except (MediaCheckError, OSError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2

    try:
        api_key = key_loader(args.account)
    except MediaCheckError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    except Exception as exc:
        sys.stderr.write(f"error: credential load failed ({type(exc).__name__})\n")
        return 1

    results = [
        check_video(spec, api_key=api_key, model=model, timeout=args.timeout, http_post=http_post) for spec in specs
    ]

    report = build_report(results, model=model, account=args.account)
    json_text = redact_secret(json.dumps(report, ensure_ascii=False, indent=2) + "\n", api_key)
    markdown_text = redact_secret(render_markdown_table(results), api_key)

    if args.json_out:
        Path(args.json_out).write_text(json_text, encoding="utf-8")
    if args.markdown_out:
        Path(args.markdown_out).write_text(markdown_text, encoding="utf-8")

    sys.stdout.write(markdown_text if args.format == "markdown" else json_text)
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
