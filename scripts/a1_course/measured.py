"""Evidence for a fast fade in a line cut from a longer recording."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

FRAME_MS = 10  # the cutter measures the raw take in 10 ms frames
BEFORE_MS, AFTER_MS = 150, 20  # a full quiet tail, then the cutter's margin in the original


def quiet_span(quiet: Sequence[bool], cut_ms: int, raw: str) -> dict[str, Any] | None:
    """The uninterrupted quiet around a line's actual end, in the untrimmed take."""
    cut = cut_ms // FRAME_MS
    if cut_ms % FRAME_MS or not 0 < cut < len(quiet):
        return None
    start = end = cut
    while start and quiet[start - 1]:
        start -= 1
    while end < len(quiet) and quiet[end]:
        end += 1
    if not start:  # no sound before this quiet
        return None
    return {"raw_sha256": raw, "start_ms": start * FRAME_MS, "cut_ms": cut_ms, "end_ms": end * FRAME_MS}


def end_note(proof: Any, raw: str | None) -> str | None:
    """Recheck the signed numbers against the registered take without reading the raw audio."""
    if not raw or not isinstance(proof, dict) or proof.get("raw_sha256") != raw:
        return None
    start, cut, end = (proof.get(key, 0) for key in ("start_ms", "cut_ms", "end_ms"))
    if any(type(n) is not int or n <= 0 or n % FRAME_MS for n in (start, cut, end)):
        return None
    if cut - start < BEFORE_MS or end - cut < AFTER_MS:
        return None
    return f"the raw take is quiet for {cut - start} ms before the cut at {cut} ms and {end - cut} ms after it"
