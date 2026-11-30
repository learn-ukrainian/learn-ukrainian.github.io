from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.reads_content

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from wiki import query_builder


def _write_fixture(tmp_path: Path, *, track: str = "a2", slug: str = "demo", query_keywords: list[str], objectives: list[str]) -> Path:
    curriculum_dir = tmp_path / "curriculum" / "l2-uk-en"
    discovery_dir = curriculum_dir / track / "discovery"
    plans_dir = curriculum_dir / "plans" / track
    discovery_dir.mkdir(parents=True)
    plans_dir.mkdir(parents=True)

    discovery_path = discovery_dir / f"{slug}.yaml"
    discovery_path.write_text(
        yaml.safe_dump({"query_keywords": query_keywords}, allow_unicode=True),
        encoding="utf-8",
    )
    (plans_dir / f"{slug}.yaml").write_text(
        yaml.safe_dump({"objectives": objectives}, allow_unicode=True),
        encoding="utf-8",
    )
    return discovery_path


def test_build_query_buckets_normalizes_apostrophes_without_dropping_tokens(tmp_path, monkeypatch):
    discovery_path = _write_fixture(
        tmp_path,
        query_keywords=["М'який знак і апостроф", "Пом’якшення приголосних"],
        objectives=["Пояснювати м’якість і роль апострофа"],
    )
    monkeypatch.setattr(query_builder, "CURRICULUM_DIR", tmp_path / "curriculum" / "l2-uk-en")

    bucket_a, bucket_b = query_builder.build_query_buckets(discovery_path, "a2")

    assert '"м\'який знак і апостроф"' in bucket_a
    assert "м'який" in bucket_b
    assert "апострофа" in bucket_b


def test_build_query_buckets_refuses_core_a1(tmp_path, monkeypatch):
    """Defect class: a legacy tool reads obsolete core A1 input (#10171).

    A path query reads the plan objectives of ``plans/<track>`` and the
    keywords of the given discovery file. A core-A1 track, or a path in a
    core-A1 directory of a curriculum tree (``a1-v1/discovery``, ``plans/a1``,
    also in another checkout), is refused before either file is read.
    """
    from wiki.sources import CoreA1Refused

    curriculum_dir = tmp_path / "curriculum" / "l2-uk-en"
    monkeypatch.setattr(query_builder, "CURRICULUM_DIR", curriculum_dir)
    monkeypatch.setattr(query_builder, "_load_yaml", lambda path: pytest.fail(f"read {path}"))
    other_checkout = tmp_path / "primary" / "curriculum" / "l2-uk-en"
    for path, track in (
        (curriculum_dir / "a2" / "discovery" / "demo.yaml", "a1"),
        (curriculum_dir / "a2" / "discovery" / "demo.yaml", "A1"),
        (curriculum_dir / "a1-v1" / "discovery" / "demo.yaml", ""),
        (curriculum_dir / "plans" / "a1" / "demo.yaml", "a2"),
        (curriculum_dir / "a2" / ".." / "a1-v1" / "discovery" / "demo.yaml", "a2"),
        (other_checkout / "a1-v1" / "discovery" / "demo.yaml", ""),
    ):
        with pytest.raises(CoreA1Refused, match=r"^sources_query: refused — V7 does not build or review core A1"):
            query_builder.build_query_buckets(path, track)
    # Track spellings that would reach plans/a1 are refused as well (not kebab-case).
    for track in ("a1/", "./a1", "a2/../a1"):
        with pytest.raises(CoreA1Refused, match=r"^sources_query: refused — level "):
            query_builder.build_query_buckets(curriculum_dir / "a2" / "discovery" / "demo.yaml", track)
