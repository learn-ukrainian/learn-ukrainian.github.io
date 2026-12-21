"""Pure write-domain resolution for compiled wiki articles."""

from __future__ import annotations

from wiki.config import TRACK_WRITE_DOMAIN

# FOLK uses per-slug subdomains when populated; default fallback is "folk".
FOLK_DOMAIN_MAP: dict[str, str] = {}

SEMINAR_TRACK_DOMAIN_MAP: dict[str, str] = {
    "hist": "periods",
    "bio": "figures",
    "istorio": "historiography",
    "lit": "literature/works",
    "lit-essay": "literature/works",
    "lit-war": "literature/works",
    "lit-hist-fic": "literature/works",
    "lit-youth": "literature/works",
    "lit-fantastika": "literature/works",
    "lit-humor": "literature/works",
    "lit-drama": "literature/works",
    # lit-doc and lit-crimea were merged into other lit-* tracks; no longer
    # exist in curriculum.yaml. Removed from compile config 2026-04-27.
    "oes": "linguistics/oes",
    "ruth": "linguistics/ruthenian",
}


def resolve_write_domain(track: str, slug: str) -> str:
    """Return the wiki write domain for a track/slug pair."""
    track_key = track.strip().lower()

    if track_key in TRACK_WRITE_DOMAIN:
        return TRACK_WRITE_DOMAIN[track_key]

    if track_key == "folk":
        return FOLK_DOMAIN_MAP.get(slug, "folk")

    return SEMINAR_TRACK_DOMAIN_MAP.get(track_key, track)
