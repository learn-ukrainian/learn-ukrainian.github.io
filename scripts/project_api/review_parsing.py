"""Parse the plan review verdict used in curriculum overview counts."""

import re

_RE_PLAN_VERDICT = re.compile(r"\*{0,2}Verdict:?\*{0,2}:?\s*(PASS|NEEDS FIXES|FAIL)\b", re.IGNORECASE)


def extract_plan_verdict(text: str) -> str | None:
    """Extract PASS/NEEDS FIXES/FAIL verdict from a plan review file."""
    match = _RE_PLAN_VERDICT.search(text)
    return match.group(1).upper() if match else None
