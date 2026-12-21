"""Unit tests for scripts/media/check_youtube.py with mocked API calls."""

from __future__ import annotations

import json
import urllib.parse
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from scripts.media import check_youtube as cy
from scripts.ocr._credentials import CredentialInsecure

SYNTHETIC_KEY = "AIzaSyTestFakeSecretKeyValue0123456789xyz"


def _gemini_ok_body(payload: dict[str, object]) -> str:
    return json.dumps(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [{"text": json.dumps(payload, ensure_ascii=False)}],
                    }
                }
            ]
        },
        ensure_ascii=False,
    )


def _sample_payload(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "plays": "yes",
        "shows": "Instructor writes letter М on a whiteboard.",
        "spoken_languages": ["Ukrainian", "English"],
        "speakers": "One female instructor",
        "length": "0:42",
        "matches_description": "yes",
        "match_notes": "Matches the description for letter М.",
    }
    base.update(overrides)
    return base


def test_normalize_youtube_url_accepts_public_forms() -> None:
    """Defect class: valid public YouTube URL variants rejected or normalized inconsistently."""
    for raw in (
        "Ez95H4ibuJo",
        "https://www.youtube.com/watch?v=Ez95H4ibuJo",
        "http://youtube.com/watch?v=Ez95H4ibuJo&t=5s",
        "https://m.youtube.com/watch?v=Ez95H4ibuJo",
        "https://youtu.be/Ez95H4ibuJo",
        "https://www.youtube.com/shorts/Ez95H4ibuJo",
        "https://www.youtube.com/embed/Ez95H4ibuJo",
    ):
        vid, url = cy.normalize_youtube_url(raw)
        assert vid == "Ez95H4ibuJo"
        assert url == "https://www.youtube.com/watch?v=Ez95H4ibuJo"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "https://evil.example/watch?v=Ez95H4ibuJo",
        "https://youtube.com.evil.example/watch?v=Ez95H4ibuJo",
        "ftp://www.youtube.com/watch?v=Ez95H4ibuJo",
        urllib.parse.urlunsplit(("https", f"{'u'}:{'p'}@www.youtube.com", "/watch", "v=Ez95H4ibuJo", "")),
        "https://www.youtube.com/watch?v=too-short",
        "https://www.youtube.com/watch?v=a&v=b",
        "not-a-valid-id",
    ],
)
def test_normalize_youtube_url_rejects_non_youtube_and_malformed_inputs(raw: str) -> None:
    """Defect class: non-YouTube host, userinfo, or malformed ID accepted into file_data."""
    with pytest.raises(cy.MediaCheckError):
        cy.normalize_youtube_url(raw)


def test_load_gemini_api_key_uses_existing_binding_and_hides_path_on_error() -> None:
    """Defect class: credential loader invents a path or leaks the bound key_file path on failure."""
    secret_path = Path("/private/sentinel/do-not-leak.key")
    binding = SimpleNamespace(key_file=secret_path)

    with (
        patch("lu_machinery.dispatcher.providers.opencode.gemini_api_binding", return_value=binding) as mock_bind,
        patch("scripts.media.check_youtube.load_credential", return_value=SYNTHETIC_KEY) as mock_load,
    ):
        assert cy.load_gemini_api_key("a") == SYNTHETIC_KEY
        mock_bind.assert_called_once_with("a")
        mock_load.assert_called_once_with(secret_path)

    with (
        patch("lu_machinery.dispatcher.providers.opencode.gemini_api_binding", return_value=binding),
        patch(
            "scripts.media.check_youtube.load_credential",
            side_effect=CredentialInsecure(f"credential file {secret_path} has mode 0o644"),
        ),
        pytest.raises(cy.MediaCheckError) as exc_info,
    ):
        cy.load_gemini_api_key("b")
    assert str(secret_path) not in str(exc_info.value)
    assert "CredentialInsecure" in str(exc_info.value)


def test_load_gemini_api_key_rejects_unknown_account() -> None:
    """Defect class: arbitrary account names forwarded to binding lookup."""
    with pytest.raises(cy.MediaCheckError, match="invalid Gemini account"):
        cy.load_gemini_api_key("z")


def test_check_video_sends_file_data_and_header_key_not_query_param() -> None:
    """Defect class: API key placed in URL query string or request omits YouTube file_data."""
    captured: dict[str, object] = {}

    def fake_post(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, str]:
        captured["url"] = url
        captured["headers"] = headers
        captured["body"] = json.loads(body.decode("utf-8"))
        captured["timeout"] = timeout
        return 200, _gemini_ok_body(_sample_payload())

    spec = cy.VideoSpec(
        video_id="Ez95H4ibuJo",
        url="https://www.youtube.com/watch?v=Ez95H4ibuJo",
        description="Ukrainian letter М.",
        label="М/м",
    )
    result = cy.check_video(spec, api_key=SYNTHETIC_KEY, model="gemini-4-hydrogen", timeout=30.0, http_post=fake_post)

    assert result.error is None
    assert result.plays == "yes"
    assert result.spoken_languages == ["Ukrainian", "English"]
    assert result.matches_description == "yes"
    assert (
        captured["url"] == "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent"
    )
    assert SYNTHETIC_KEY not in str(captured["url"])
    assert captured["headers"] == {"Content-Type": "application/json", "x-goog-api-key": SYNTHETIC_KEY}
    parts = captured["body"]["contents"][0]["parts"]  # type: ignore[index]
    assert parts[0] == {"file_data": {"file_uri": "https://www.youtube.com/watch?v=Ez95H4ibuJo"}}
    assert "Ukrainian letter М." in parts[1]["text"]


def test_default_http_post_refuses_foreign_host() -> None:
    """Defect class: default HTTP sender transmits x-goog-api-key to a non-Gemini host."""
    with pytest.raises(cy.MediaCheckError, match="unexpected host"):
        cy.default_http_post("https://example.com/v1beta/models/x:generateContent", {}, b"{}", 5.0)


def test_no_redirect_handler_refuses_redirects() -> None:
    """Defect class: HTTP redirect forwards x-goog-api-key to another endpoint."""
    handler = cy._NoRedirectHandler()
    assert handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/") is None  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "raw",
    [
        "{not json",
        "[]",
        '["not-an-object"]',
        '[{"description": "missing url"}]',
        '[{"id": "Ez95H4ibuJo", "description": 123}]',
    ],
)
def test_load_specs_from_json_rejects_invalid_shapes(raw: str) -> None:
    """Defect class: malformed --input JSON proceeds to API calls or crashes with traceback."""
    with pytest.raises(cy.MediaCheckError):
        cy.load_specs_from_json(raw)


def test_main_rejects_non_finite_timeout(capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: NaN or infinite --timeout bypasses the positive timeout check."""
    for bad in ("nan", "inf", "-1"):
        assert cy.main(["--url", "Ez95H4ibuJo", "--timeout", bad], key_loader=lambda _a: SYNTHETIC_KEY) == 2
        assert "finite positive" in capsys.readouterr().err


def test_api_key_never_appears_in_stdout_stderr_or_saved_outputs(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Defect class: API key leaks into JSON, Markdown, stdout, stderr, or error text."""
    encoded_key = urllib.parse.quote(SYNTHETIC_KEY, safe="")
    input_path = tmp_path / "videos.json"
    input_path.write_text(
        json.dumps(
            [
                {"id": "Ez95H4ibuJo", "description": "letter m", "label": "М/м"},
                {"id": "gJFxRIPRZbI", "description": "letter o", "label": "О/о"},
                {"id": "hvB3VpcR3ZE", "description": "letter a", "label": "А/а"},
            ]
        ),
        encoding="utf-8",
    )
    json_out = tmp_path / "out.json"
    md_out = tmp_path / "out.md"

    calls = {"n": 0}

    def leaking_post(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, str]:
        calls["n"] += 1
        if calls["n"] == 1:
            return 403, json.dumps({"error": {"status": "PERMISSION_DENIED", "message": f"bad key {SYNTHETIC_KEY}"}})
        if calls["n"] == 2:
            raise RuntimeError(f"transport echoed {encoded_key} and AIzaSyOtherLeakToken9876543210abcd")
        return 200, _gemini_ok_body(_sample_payload(match_notes=f"echoed {SYNTHETIC_KEY}"))

    rc = cy.main(
        [
            "--input",
            str(input_path),
            "--json-out",
            str(json_out),
            "--markdown-out",
            str(md_out),
            "--format",
            "markdown",
        ],
        key_loader=lambda _account: SYNTHETIC_KEY,
        http_post=leaking_post,
    )

    assert rc == 1
    captured = capsys.readouterr()
    for text in (
        captured.out,
        captured.err,
        json_out.read_text(encoding="utf-8"),
        md_out.read_text(encoding="utf-8"),
    ):
        assert SYNTHETIC_KEY not in text
        assert encoded_key not in text
        assert "AIzaSyOtherLeakToken9876543210abcd" not in text
        assert "<REDACTED>" in text or text == ""


def test_render_markdown_table_escapes_pipes_and_newlines() -> None:
    """Defect class: model output containing pipes or newlines corrupts the Markdown table."""
    result = cy.VideoCheckResult(
        video_id="m-jcLR_gK0k",
        url="https://www.youtube.com/watch?v=m-jcLR_gK0k",
        label="Т | т",
        description="letter t",
        plays="yes",
        shows="line1\nline2 | card",
        spoken_languages=["Ukrainian"],
        speakers="one speaker",
        length="0:50",
        matches_description="partial",
        match_notes="extra | note\nhere",
        error=None,
    )
    table = cy.render_markdown_table([result])
    lines = table.strip().splitlines()
    assert len(lines) == 3
    assert "line1 line2 \\| card" in lines[2]
    assert "extra \\| note here" in lines[2]
    assert "Т \\| т" in lines[2]


def test_main_single_url_json_output_and_exit_zero(capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: single --url CLI invocation fails to emit valid JSON report with exit 0."""
    rc = cy.main(
        ["--url", "https://youtu.be/VB1O6PmtYRU", "--description", "letter u", "--label", "У/у"],
        key_loader=lambda _account: SYNTHETIC_KEY,
        http_post=lambda url, headers, body, timeout: (200, _gemini_ok_body(_sample_payload(shows="Letter У"))),
    )
    assert rc == 0
    report = json.loads(capsys.readouterr().out)
    assert report["total"] == 1
    assert report["errors"] == 0
    assert report["results"][0]["video_id"] == "VB1O6PmtYRU"
    assert report["results"][0]["shows"] == "Letter У"
    assert SYNTHETIC_KEY not in json.dumps(report)


def test_main_rejects_bad_args_and_handles_credential_failure(capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: invalid CLI combinations or credential errors exit 0 or print tracebacks."""
    assert cy.main([], key_loader=lambda _a: SYNTHETIC_KEY) == 2
    assert "error:" in capsys.readouterr().err

    assert cy.main(["--url", "Ez95H4ibuJo", "--timeout", "0"], key_loader=lambda _a: SYNTHETIC_KEY) == 2
    assert "error:" in capsys.readouterr().err

    def fail_key(_account: str) -> str:
        raise cy.MediaCheckError("gemini_api_key_refused: CredentialNotFound")

    assert cy.main(["--url", "Ez95H4ibuJo"], key_loader=fail_key) == 1
    err = capsys.readouterr().err
    assert "CredentialNotFound" in err


def test_check_video_handles_blocked_and_empty_candidates() -> None:
    """Defect class: blocked or empty Gemini responses crash instead of reporting plays=no."""
    spec = cy.VideoSpec("J7sGEI4-xJo", "https://www.youtube.com/watch?v=J7sGEI4-xJo", "letter k")
    blocked = cy.check_video(
        spec,
        api_key=SYNTHETIC_KEY,
        http_post=lambda u, h, b, t: (200, json.dumps({"promptFeedback": {"blockReason": "SAFETY"}})),
    )
    assert blocked.plays == "no"
    assert blocked.matches_description == "unknown"
    assert blocked.error is not None and "SAFETY" in blocked.error

    empty = cy.check_video(
        spec,
        api_key=SYNTHETIC_KEY,
        http_post=lambda u, h, b, t: (200, json.dumps({"candidates": []})),
    )
    assert empty.plays == "no"
    assert empty.error is not None and "no candidates" in empty.error
