"""Tests for shared wiki write-domain resolution."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT))

from wiki.domains import resolve_write_domain


def test_resolve_write_domain_preserves_core_domains() -> None:
    assert resolve_write_domain("a1", "greeting") == "pedagogy/a1"
    assert resolve_write_domain("b1", "aspect") == "grammar/b1"


def test_resolve_write_domain_uses_seminar_track_domains() -> None:
    assert resolve_write_domain("BIO", "oleksandr-bilash") == "figures"
    assert resolve_write_domain("hist", "kyivan-rus") == "periods"
    assert resolve_write_domain("istorio", "debate") == "historiography"
    assert resolve_write_domain("lit-war", "poetry") == "literature/works"


def test_resolve_write_domain_uses_folk_slug_subdomains(monkeypatch) -> None:
    import wiki.domains as domains

    monkeypatch.setitem(domains.FOLK_DOMAIN_MAP, "fixture-ritual-topic", "folk/ritual")
    monkeypatch.setitem(domains.FOLK_DOMAIN_MAP, "fixture-short-topic", "folk/short-forms")
    assert resolve_write_domain("folk", "fixture-ritual-topic") == "folk/ritual"
    assert resolve_write_domain("folk", "fixture-short-topic") == "folk/short-forms"
    assert resolve_write_domain("folk", "unmapped-folk-topic") == "folk"
