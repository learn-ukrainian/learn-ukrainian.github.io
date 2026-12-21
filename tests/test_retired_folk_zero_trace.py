"""Zero-trace regression gate for the retired folk track and retired readings (#13928, #14078).

Defect class: retired folk module/reading slugs, legacy folk paths, or retired
reading MDX files lingering in or leaking back into the active repository tree
outside the redirect registry, operator keep-list, and dated historical notes.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import cast

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
REDIRECTS_PATH = REPO_ROOT / "site" / "src" / "data" / "folk-legacy-redirects.json"

# Eight plan-only slugs from the retired folk track that never had published pages.
PLAN_ONLY_RETIRED_FOLK_SLUGS: tuple[str, ...] = (
    "bohatyri-illiya-dobrynia",
    "bylyny-sotsialni",
    "dumy-lytsarski",
    "narodni-viruvannia-mifolohiia-demonolohiia",
    "pokhodzhennia-dum",
    "rusalni-pisni",
    "zamovliannia-zaklynannia-prymovky",
    "zastavy-bohatyrski",
)

RETIRED_PATH_RE = re.compile(
    r"(^|/)(folk|folk-epic)(/|$)|quick-ref/FOLK\.md|seminar-folk|"
    r"folk-(reading-coverage|hide-plus|lesson-design)"
)

ALLOWED_FOLK_PATHS: frozenset[str] = frozenset({"site/src/content/docs/folk/index.mdx"})

# Operator keep-list, redirects data file, dated historical records, and legacy BIO
# capsules scheduled for deletion in the immediate follow-up PR (#13929).
REFERENCE_EXCLUDES: tuple[str, ...] = (
    ":!site/src/data/folk-legacy-redirects.json",
    ":!tests/test_retired_folk_zero_trace.py",
    # Operator keep-list and Atlas / corpus records
    ":!scripts/projects/open_model_data/",
    ":!registry/projects/open_model_data/",
    ":!docs/projects/open-model-data/",
    ":!registry/lexicon/",
    ":!docs/atlas/",
    ":!docs/poc/word-atlas/",
    ":!audit/",
    ":!wiki/literature/works/",
    # Dated historical notes and C1 ethnographic gloss ("holosinnya")
    ":!docs/architecture/2026-09-17-astro-starlight-residue.md",
    ":!docs/bug-autopsies/INDEX.md",
    ":!docs/decisions/2026-06-18-seminar-terminal-dims-decolonization-only.md",
    ":!docs/epics/a1-obsolete-input-exclusion-proof.md",
    ":!docs/knowledge/inventory/catalogue-census-2026-10-01.md",
    ":!docs/knowledge/inventory/docs-census-2026-12-20.csv",
    ":!docs/l2-uk-en/C1-PLAN-GENERATED.md",
    ":!docs/proposals/module-size-policy-rfc-4801.md",
    ":!docs/research/EXISTING_CORPUS_ASSET_RECOVERY_AND_LINEAGE_AUDIT.md",
    # Legacy BIO plans/dossiers gated by bio_preparation_gate; removed in #13929
    ":!curriculum/l2-uk-en/plans/bio/",
    ":!docs/research/bio/",
)


def _load_retired_redirects() -> dict[str, list[str]]:
    return cast(dict[str, list[str]], json.loads(REDIRECTS_PATH.read_text(encoding="utf-8")))


def find_retired_paths(tracked_paths: Iterable[str]) -> list[str]:
    """Return tracked paths that belong to the retired folk tree or retired readings."""
    offenders: list[str] = []
    for path in tracked_paths:
        if path in ALLOWED_FOLK_PATHS:
            continue
        if RETIRED_PATH_RE.search(path) or (
            path.startswith("site/src/content/readings/") and path.endswith((".md", ".mdx"))
        ):
            offenders.append(path)
    return offenders


def build_reference_pattern(slugs: Iterable[str]) -> str:
    """Build the PCRE2 pattern matching retired slugs and legacy folk path tokens."""
    escaped = "|".join(re.escape(slug) for slug in sorted(set(slugs)))
    return (
        rf"(?:^|[^a-z0-9-])(?:{escaped})(?:[^a-z0-9-]|$)|"
        r"(?:^|[^A-Za-z0-9_.-])/folk/[a-z]|"
        r"(?:plans|l2-uk-en|wiki|research|orchestrators)/folk\b|"
        r"(?:^|[^A-Za-z0-9_.-])folk/(?:preflight-readiness-audit|production-build|quality-audit|remediation-build)-orchestrator\.md|"
        r"poc-folk-lesson-design\.html|"
        r"FOLK framing standard|"
        r"docs/folk-epic|folk-epic/|quick-ref/FOLK|seminar-folk"
    )


def test_retired_folk_and_reading_detector_catches_planted_regressions() -> None:
    """Negative control: detector flags planted retired paths, reading files, and slug refs."""
    planted_paths = [
        "site/src/content/docs/folk/index.mdx",
        "site/src/content/docs/folk/koliadky-shchedrivky.mdx",
        "site/src/content/readings/duma-marusia-bohuslavka.mdx",
        "docs/folk-epic/EXEMPLAR-STANDARD.md",
        "curriculum/l2-uk-en/plans/folk/zahadky.yaml",
    ]
    assert find_retired_paths(planted_paths) == planted_paths[1:]

    pattern = re.compile(build_reference_pattern(["koliadky-shchedrivky", "duma-marusia-bohuslavka"]))
    assert pattern.search("href='/folk/koliadky-shchedrivky/'")
    assert pattern.search("reading: duma-marusia-bohuslavka")
    assert pattern.search("see docs/folk-epic/rubric.md")
    assert pattern.search("- `folk/production-build-orchestrator.md`")
    assert pattern.search("- `docs/poc/poc-folk-lesson-design.html`")
    assert pattern.search("Apply the FOLK framing standard as a hard gate.")
    assert not pattern.search("href='/folk/' and level='folk'")


@pytest.mark.repo_wide
@pytest.mark.needs_sparse_tree("site/src/data")
def test_retired_folk_and_readings_paths_have_zero_trace() -> None:
    """Defect class: retired folk or reading files remain tracked in the repository."""
    tracked = subprocess.check_output(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        text=True,
        timeout=60,
    ).splitlines()
    offenders = find_retired_paths(tracked)
    assert offenders == [], f"Retired folk/reading paths still tracked ({len(offenders)}): {offenders[:15]}"


@pytest.mark.repo_wide
@pytest.mark.needs_sparse_tree("site/src/data")
def test_retired_folk_and_readings_references_return_only_redirects_and_history() -> None:
    """Defect class: stale references to retired folk/reading slugs remain outside redirects and history."""
    redirects = _load_retired_redirects()
    assert len(redirects["folk"]) == 40
    assert len(redirects["readings"]) == 43

    all_slugs = [*redirects["folk"], *PLAN_ONLY_RETIRED_FOLK_SLUGS, *redirects["readings"]]
    pattern = build_reference_pattern(all_slugs)
    result = subprocess.run(
        ["git", "grep", "-n", "-P", pattern, "--", ".", *REFERENCE_EXCLUDES],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        timeout=60,
        check=False,
    )
    assert result.returncode in (0, 1), f"git grep failed ({result.returncode}): {result.stderr}"
    hits = [line for line in result.stdout.splitlines() if line]
    assert hits == [], f"Retired folk/reading references found ({len(hits)}):\n" + "\n".join(hits[:25])
