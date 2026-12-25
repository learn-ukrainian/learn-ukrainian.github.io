"""Careful, resumable ULIF phraseology fetcher built on ``fetch_ulif_homonyms`` (#14568).

Reuses ``scripts.lexicon.runner.fetch_ulif_homonyms`` (``PoliteClient``, ``USER_AGENT``,
``MIN_DELAY_SECONDS``, ``CONSECUTIVE_RETRY_STOP``, ``RunnerLock``, view-state helpers,
and ``ulif_raw_cache``) to fetch individual idiom entries from ULIF's
``ctl00$ContentPlaceHolder1$phras_lb`` list box for names still open after offline matching.

Safety guardrails:
- Enforces ``delay_seconds >= 1.0`` (at most one request per second).
- Defaults to ``limit=20`` idioms per run; refuses unbounded runs unless
  ``allow_full_run=True`` is explicitly passed.
- Groups open idioms by ``(spelling, homonym_index)`` so opening one word's
  phraseology tab fetches all open idioms on that word at 1 POST per idiom.
- Resumable append-only JSONL ledger (``idiom_fetch_ledger.jsonl``, fsynced per
  record; no unallowlisted SQLite writer) + content-addressed raw HTML storage via
  ``scripts.lexicon.ulif_raw_cache``.
- Stops immediately on HTTP 403 (``Forbidden``), consecutive retry exhaustion
  (``fuh.CONSECUTIVE_RETRY_STOP`` -> ``retry_storm``), request cap, or SIGINT/SIGTERM.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

from scripts.atlas.ulif_idioms.clean import ULIF_CITATION, ULIF_SOURCE_ID, parse_idiom_article
from scripts.atlas.ulif_idioms.extract import (
    UlifIdiomLink,
    normalize_idiom_key,
    parse_phraseology_page_html,
)
from scripts.lexicon import ulif_raw_cache
from scripts.lexicon.runner import fetch_ulif_homonyms as fuh

PHRAS_TAB_CONTROL = "ctl00$ContentPlaceHolder1$phras"
PHRAS_LISTBOX_CONTROL = "ctl00$ContentPlaceHolder1$phras_lb"
LEDGER_FILENAME = "idiom_fetch_ledger.jsonl"
DEFAULT_TRIAL_LIMIT = 20
DEFAULT_DELAY_SECONDS = 1.1


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class OpenFetchTarget:
    idiom_key: str
    display_name: str
    spelling: str
    homonym_index: int
    entry_key: str
    option_order: int
    option_value: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "idiom_key": self.idiom_key,
            "display_name": self.display_name,
            "spelling": self.spelling,
            "homonym_index": self.homonym_index,
            "entry_key": self.entry_key,
            "option_order": self.option_order,
            "option_value": self.option_value,
            "reason": self.reason,
        }


def build_open_fetch_list(
    open_idiom_keys: Mapping[str, tuple[str, str]],
    links: Sequence[UlifIdiomLink],
) -> list[OpenFetchTarget]:
    """Choose the best ULIF ``(spelling, homonym_index)`` page to fetch each open idiom.

    ``open_idiom_keys`` maps ``idiom_key -> (display_name, reason)``.
    Prefers pages that cover MORE open idioms (amortizing search+tab overhead) and
    smaller pages as tie-breaker, deterministic by ``(spelling, homonym_index)``.
    """
    links_by_idiom: dict[str, list[UlifIdiomLink]] = collections.defaultdict(list)
    page_size: dict[tuple[str, int], int] = collections.Counter()
    page_open_count: dict[tuple[str, int], int] = collections.Counter()

    for lk in links:
        pk = (lk.spelling, lk.homonym_index)
        page_size[pk] += 1
        if lk.idiom_key in open_idiom_keys:
            links_by_idiom[lk.idiom_key].append(lk)
            page_open_count[pk] += 1

    targets: list[OpenFetchTarget] = []
    for idiom_key in sorted(open_idiom_keys):
        display_name, reason = open_idiom_keys[idiom_key]
        cands = links_by_idiom.get(idiom_key, [])
        if not cands:
            continue
        best = min(
            cands,
            key=lambda lk: (
                -page_open_count[(lk.spelling, lk.homonym_index)],
                page_size[(lk.spelling, lk.homonym_index)],
                lk.spelling,
                lk.homonym_index,
                lk.option_order,
            ),
        )
        targets.append(
            OpenFetchTarget(
                idiom_key=idiom_key,
                display_name=display_name,
                spelling=best.spelling,
                homonym_index=best.homonym_index,
                entry_key=best.entry_key,
                option_order=best.option_order,
                option_value=best.option_value,
                reason=reason,
            )
        )
    # Sort targets grouped by word page (highest open-idiom density first for efficient batching)
    targets.sort(
        key=lambda t: (
            -page_open_count[(t.spelling, t.homonym_index)],
            t.spelling,
            t.homonym_index,
            t.option_order,
            t.idiom_key,
        )
    )
    return targets


class IdiomFetchLedger:
    """Resumable append-only JSONL ledger for targeted ULIF idiom fetches.

    Uses plain JSONL with per-record ``fsync`` rather than a writable SQLite
    connection so ``scripts/atlas/ulif_idioms`` never opens a writable SQLite
    database outside the repository's SQLite boundary allowlist.
    """

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._records: dict[str, dict[str, Any]] = {}
        if path.exists():
            raw_bytes = path.read_bytes()
            # Split strictly on LF (b"\n"), never str/bytes.splitlines(), which splits on
            # Unicode line separators inside JSON strings (test_jsonl_splitlines_guard).
            parts = raw_bytes.split(b"\n")
            lines = [p + b"\n" for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
            valid_offset = 0
            truncated_tail = False
            for idx, raw_line in enumerate(lines):
                is_last = idx == len(lines) - 1
                stripped = raw_line.strip()
                if not stripped:
                    valid_offset += len(raw_line)
                    continue
                try:
                    row = json.loads(stripped.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    if is_last:
                        # Recover cleanly from an interrupted/torn final write; truncate back to valid_offset.
                        truncated_tail = True
                        break
                    raise
                if isinstance(row, dict) and isinstance(row.get("idiom_key"), str):
                    self._records[row["idiom_key"]] = row
                valid_offset += len(raw_line)
            if truncated_tail:
                with path.open("r+b") as fh:
                    fh.truncate(valid_offset)
                    fh.flush()
                    os.fsync(fh.fileno())

    def close(self) -> None:
        return None

    def state_of(self, idiom_key: str) -> str | None:
        row = self._records.get(idiom_key)
        return None if row is None else str(row.get("state", ""))

    def record(
        self,
        target: OpenFetchTarget,
        *,
        state: str,
        response_sha256: str = "",
        clean_text: str = "",
        error: str = "",
    ) -> None:
        prev = self._records.get(target.idiom_key)
        attempts = int(prev.get("attempts", 0)) + 1 if prev is not None else 1
        row = {
            "idiom_key": target.idiom_key,
            "display_name": target.display_name,
            "spelling": target.spelling,
            "homonym_index": target.homonym_index,
            "option_value": target.option_value,
            "state": state,
            "response_sha256": response_sha256,
            "clean_text": clean_text,
            "error": error,
            "attempts": attempts,
            "updated_at": _now_iso(),
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        self._records[target.idiom_key] = row

    def load_fetched_texts(self) -> dict[str, tuple[str, str]]:
        """Return ``{idiom_key: (clean_text, response_sha256)}`` for all stored fetches."""
        out: dict[str, tuple[str, str]] = {}
        for key, row in self._records.items():
            if row.get("state") == "stored" and row.get("clean_text"):
                out[key] = (str(row["clean_text"]), str(row.get("response_sha256", "")))
        return out

    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = collections.Counter()
        for row in self._records.values():
            counts[str(row.get("state", ""))] += 1
        return dict(counts)


def _find_live_option_value(page_html: str, target_idiom_key: str) -> str | None:
    """Return the exact ``value`` attribute from live ``phras_lb`` matching *target_idiom_key*."""
    soup = BeautifulSoup(page_html, "html.parser")
    sel = soup.find("select", id="ContentPlaceHolder1_phras_lb")
    if sel is None:
        return None
    for opt in sel.find_all("option"):
        raw_val = opt.get("value")
        val = str(raw_val) if raw_val is not None else opt.get_text()
        if normalize_idiom_key(val) == target_idiom_key or normalize_idiom_key(opt.get_text()) == target_idiom_key:
            return val
    return None


def _open_phraseology_tab(
    client: fuh.PoliteClient,
    spelling: str,
    homonym_index: int,
) -> tuple[str, dict[str, str]]:
    """Open ``(spelling, homonym_index)`` in DictUA and navigate to its phraseology tab.

    Supports both the current virtual-register DictUA layout and the legacy DataGrid
    layout (for offline test fixtures).
    """
    seed_html, _ = client.exchange("GET", None)
    seed_tokens = fuh._tokens(seed_html)
    if seed_tokens is None:
        raise fuh.SessionInvalid("seed_missing_viewstate")

    seed_soup = BeautifulSoup(seed_html, "html.parser")
    submit = seed_soup.find("input", attrs={"name": fuh.SEARCH_BUTTON, "type": "submit"})
    search_fields = fuh._form_fields(
        seed_tokens,
        spelling=spelling,
        extra={fuh.SEARCH_BUTTON: str(submit.get("value", ""))} if submit else fuh._image_click(fuh.SEARCH_BUTTON),
    )
    search_html, _ = client.exchange("POST", search_fields)
    search_tokens = fuh._tokens(search_html)
    if search_tokens is None:
        raise fuh.SessionInvalid("tsearch_missing_viewstate")

    if submit is not None:
        search_soup = BeautifulSoup(search_html, "html.parser")
        center = search_soup.find(id="ContentPlaceHolder1_registryCenterOrder")
        val = str(center.get("value", "")) if center is not None else ""
        if not val.isascii() or not val.isdecimal():
            raise fuh.SessionInvalid("tsearch_missing_registry_center")
        center_order = int(val)
        start = max(0, center_order - fuh.REGISTRY_FEED_BATCH // 3)
        payload, _ = client.exchange(
            "GET", {"start": str(start), "count": str(fuh.REGISTRY_FEED_BATCH), "dir": "init"}
        )
        data = json.loads(payload)
        items = data.get("items") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise fuh.SessionInvalid("registry_feed_invalid_window")
        target_norm = fuh.normalize_ulif_spelling(spelling)
        matches = [
            it
            for it in items
            if isinstance(it, dict) and fuh.normalize_ulif_spelling(str(it.get("word", ""))) == target_norm
        ]
        if homonym_index < 1 or homonym_index > len(matches):
            raise fuh.SessionInvalid(f"homonym_index_{homonym_index}_out_of_range_{len(matches)}")
        uid = matches[homonym_index - 1]["uid"]
        entry_fields = fuh._form_fields(
            search_tokens,
            spelling=spelling,
            event_target=fuh.REGISTRY_SELECT,
            extra={fuh.REGISTRY_CLICK_UID: str(uid)},
        )
        entry_html, _ = client.exchange("POST", entry_fields)
        entry_tokens = fuh._tokens(entry_html)
        if entry_tokens is None:
            raise fuh.SessionInvalid("entry_missing_viewstate")
        phras_fields = fuh._form_fields(entry_tokens, spelling=spelling, event_target=PHRAS_TAB_CONTROL)
    else:
        rows = fuh.parse_register_list(search_html)
        matches = fuh._matching(rows, spelling)
        if homonym_index < 1 or homonym_index > len(matches):
            raise fuh.SessionInvalid(f"homonym_index_{homonym_index}_out_of_range_{len(matches)}")
        row = matches[homonym_index - 1]
        entry_fields = fuh._form_fields(
            search_tokens,
            spelling=spelling,
            event_target=fuh.GRID_TARGET,
            event_argument=str(row["select"]),
        )
        entry_html, _ = client.exchange("POST", entry_fields)
        entry_tokens = fuh._tokens(entry_html)
        if entry_tokens is None:
            raise fuh.SessionInvalid("entry_missing_viewstate")
        phras_fields = fuh._form_fields(
            entry_tokens,
            spelling=spelling,
            extra=fuh._image_click(PHRAS_TAB_CONTROL),
        )

    phras_html, _ = client.exchange("POST", phras_fields)
    phras_tokens = fuh._tokens(phras_html)
    if phras_tokens is None:
        raise fuh.SessionInvalid("phras_missing_viewstate")
    return phras_html, phras_tokens


def fetch_open_idioms(
    targets: Sequence[OpenFetchTarget],
    *,
    state_dir: Path,
    delay_seconds: float = DEFAULT_DELAY_SECONDS,
    limit: int | None = DEFAULT_TRIAL_LIMIT,
    allow_full_run: bool = False,
    max_requests: int | None = None,
    transport: fuh.Transport | None = None,
    sleep: fuh.SleepFn = time.sleep,
    clock: fuh.ClockFn = time.monotonic,
    scanner: fuh.Scanner = fuh.scan_for_legacy_crawler,
    break_stale_lock: bool = False,
) -> dict[str, Any]:
    """Fetch open ULIF idioms politely (<=1 req/s), resumably, and bounded by *limit*.

    Refuses ``delay_seconds < 1.0`` and refuses ``limit is None`` unless
    ``allow_full_run=True`` is explicitly passed. Stops with ``retry_storm`` after
    ``fuh.CONSECUTIVE_RETRY_STOP`` consecutive failed pages/requests.
    """
    if delay_seconds < fuh.MIN_DELAY_SECONDS:
        raise ValueError(f"delay_seconds must be >= {fuh.MIN_DELAY_SECONDS}, got {delay_seconds}")
    if limit is None and not allow_full_run:
        raise ValueError("unbounded fetch refused: pass an explicit limit (default 20) or allow_full_run=True")

    state_dir.mkdir(parents=True, exist_ok=True)
    lock = fuh.RunnerLock(state_dir, break_stale=break_stale_lock, scanner=scanner)
    lock.acquire()
    ledger = IdiomFetchLedger(state_dir / LEDGER_FILENAME)
    raw_cache_path = state_dir / "idiom_raw_cache.sqlite"
    active_transport = transport if transport is not None else fuh._requests_transport(fuh.USER_AGENT)
    client = fuh.PoliteClient(
        active_transport,
        delay_seconds=delay_seconds,
        sleep=sleep,
        clock=clock,
        max_requests=max_requests,
    )

    attempted = 0
    stored = 0
    skipped_done = 0
    errors = 0
    consecutive_retries = 0
    stop_reason = "completed"

    try:
        # Filter out already-completed targets for resumability, then apply limit
        pending: list[OpenFetchTarget] = []
        for t in targets:
            if ledger.state_of(t.idiom_key) == "stored":
                skipped_done += 1
                continue
            pending.append(t)
        if limit is not None:
            pending = pending[:limit]

        # Group pending targets by (spelling, homonym_index) to reuse one word-page session
        by_page: dict[tuple[str, int], list[OpenFetchTarget]] = collections.defaultdict(list)
        for t in pending:
            by_page[(t.spelling, t.homonym_index)].append(t)

        for (spelling, homonym_index), page_targets in by_page.items():
            try:
                phras_html, phras_tokens = _open_phraseology_tab(client, spelling, homonym_index)
            except fuh.Forbidden:
                stop_reason = "http_403_forbidden"
                break
            except fuh.RequestCap:
                stop_reason = "request_cap_reached"
                break
            except (fuh.SessionInvalid, fuh.RequestExhausted) as exc:
                for t in page_targets:
                    attempted += 1
                    errors += 1
                    ledger.record(t, state="error", error=f"open_page:{exc}")
                consecutive_retries += 1
                if consecutive_retries >= fuh.CONSECUTIVE_RETRY_STOP:
                    stop_reason = "retry_storm"
                    break
                continue

            current_html = phras_html
            current_tokens = phras_tokens
            is_initial_page = True
            for t in page_targets:
                attempted += 1
                live_val = _find_live_option_value(current_html, t.idiom_key)
                if live_val is None:
                    errors += 1
                    ledger.record(t, state="absent_from_phras_lb", error="option_not_found_on_live_page")
                    continue

                # Only reuse the initial page's p_cl before any selection POST has moved the article!
                opts, initial_pcl = parse_phraseology_page_html(current_html)
                if is_initial_page and opts and normalize_idiom_key(opts[0][0]) == t.idiom_key and initial_pcl:
                    resp_html = current_html
                else:
                    post_fields = fuh._form_fields(
                        current_tokens,
                        spelling=spelling,
                        event_target=PHRAS_LISTBOX_CONTROL,
                        extra={PHRAS_LISTBOX_CONTROL: live_val},
                    )
                    try:
                        resp_html, _ = client.exchange("POST", post_fields)
                    except fuh.Forbidden:
                        stop_reason = "http_403_forbidden"
                        ledger.record(t, state="retry_scheduled", error="http_403")
                        break
                    except fuh.RequestCap:
                        stop_reason = "request_cap_reached"
                        ledger.record(t, state="retry_scheduled", error="request_cap")
                        break
                    except (fuh.SessionInvalid, fuh.RequestExhausted) as exc:
                        errors += 1
                        ledger.record(t, state="error", error=f"select_option:{exc}")
                        consecutive_retries += 1
                        if consecutive_retries >= fuh.CONSECUTIVE_RETRY_STOP:
                            stop_reason = "retry_storm"
                            break
                        continue
                    is_initial_page = False
                    nxt_tokens = fuh._tokens(resp_html)
                    if nxt_tokens is not None:
                        current_tokens = nxt_tokens
                        current_html = resp_html

                _resp_opts, pcl_text = parse_phraseology_page_html(resp_html)
                if not pcl_text:
                    errors += 1
                    ledger.record(t, state="error", error="empty_p_cl")
                    continue
                # Validate cleanly parseable & free of forbidden sources before storing
                try:
                    parse_idiom_article(
                        pcl_text,
                        source_id=ULIF_SOURCE_ID,
                        source_citation=ULIF_CITATION,
                        known_headwords=(t.display_name,),
                    )
                except ValueError as exc:
                    errors += 1
                    ledger.record(t, state="error", error=f"parse_rejected:{exc}")
                    continue

                body_bytes = resp_html.encode("utf-8")
                sha = _sha256_bytes(body_bytes)
                ulif_raw_cache.put(sha, body_bytes, stored_at=_now_iso(), path=raw_cache_path)
                ledger.record(t, state="stored", response_sha256=sha, clean_text=pcl_text)
                stored += 1
                consecutive_retries = 0

            if stop_reason != "completed":
                break
    finally:
        ledger.close()
        lock.release()

    return {
        "stop_reason": stop_reason,
        "requests_made": client.requests_made,
        "attempted": attempted,
        "stored": stored,
        "skipped_already_stored": skipped_done,
        "errors": errors,
        "delay_seconds": delay_seconds,
        "limit": limit,
        "state_dir": str(state_dir),
    }


def _load_targets_json(path: Path) -> list[OpenFetchTarget]:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_items = data["items"] if isinstance(data, dict) and "items" in data else data
    return [
        OpenFetchTarget(
            idiom_key=str(it["idiom_key"]),
            display_name=str(it["display_name"]),
            spelling=str(it["spelling"]),
            homonym_index=int(it["homonym_index"]),
            entry_key=str(it["entry_key"]),
            option_order=int(it["option_order"]),
            option_value=str(it["option_value"]),
            reason=str(it.get("reason", "open")),
        )
        for it in raw_items
    ]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Careful resumable ULIF phraseology fetcher (default limit: 20 idioms, >=1s/req)."
    )
    parser.add_argument("--fetch-list", type=Path, required=True, help="JSON open fetch list from build.py")
    parser.add_argument("--state-dir", type=Path, required=True, help="Directory for resumable ledger and raw cache")
    parser.add_argument("--limit", type=int, default=DEFAULT_TRIAL_LIMIT, help="Max idioms to fetch (default 20)")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY_SECONDS, help="Seconds between requests (>=1.0)")
    parser.add_argument("--max-requests", type=int, default=None, help="Optional hard HTTP request ceiling")
    parser.add_argument("--allow-full-run", action="store_true", help="Required if passing --limit 0 (unbounded)")
    parser.add_argument("--break-stale-lock", action="store_true", help="Remove stale runner lock")
    args = parser.parse_args(argv)

    limit = None if args.limit == 0 else args.limit
    targets = _load_targets_json(args.fetch_list)
    summary = fetch_open_idioms(
        targets,
        state_dir=args.state_dir,
        delay_seconds=args.delay,
        limit=limit,
        allow_full_run=args.allow_full_run,
        max_requests=args.max_requests,
        break_stale_lock=args.break_stale_lock,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["stop_reason"] == "completed" else 2


if __name__ == "__main__":
    sys.exit(main())
