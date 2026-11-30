import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from wiki.diagnostics import retrieval_playback


def _chunk(chunk_id: str, text: str, grade: str = "2") -> dict[str, str]:
    return {
        "chunk_id": chunk_id,
        "text": text,
        "grade": grade,
        "title": f"Chunk {chunk_id}",
        "author": "test",
    }


def test_match_returned_concepts_normalizes_apostrophes():
    chunks = [
        _chunk(
            "apostrophe",
            "Після приголосних букви я, ю, є позначають один звук і пом’якшують попередній приголосний.",
        )
    ]

    results = retrieval_playback.match_returned_concepts(chunks)

    assert results["ya_yu_ye_dual"]["present_in_returned_41"] is True
    assert results["ya_yu_ye_dual"]["chunks_containing"] == ["apostrophe"]


def test_core_a1_target_is_refused_on_every_route(monkeypatch, capsys):
    """Defect class: a legacy tool reads obsolete core A1 input (#10171).

    The playback's only target is core A1: its discovery file, the tracked
    ``wiki/pedagogy/a1`` sidecar and the saved A1 playback outputs. Every route
    (replay, comparison, the saved-output loader) exits 2 with the shared
    refusal before any of them is read; another target keeps its old error.
    """
    from scripts.build.v7_build import core_a1_refusal

    def forbidden(*_args, **_kwargs):
        raise AssertionError("core A1 input was read")

    monkeypatch.setattr(retrieval_playback, "load_yaml", forbidden)
    monkeypatch.setattr(retrieval_playback, "output_paths_for_strategy", forbidden)
    expected = core_a1_refusal("a1", "all", tool="retrieval_playback")
    routes = (
        lambda: retrieval_playback.run_diagnostic("a1", "sounds-letters-and-hello"),
        lambda: retrieval_playback.run_diagnostic("a1", "sounds-letters-and-hello", retrieval_playback.STRATEGY_MODERN),
        retrieval_playback.write_comparison_report,
        lambda: retrieval_playback.load_strategy_result(retrieval_playback.STRATEGY_LEGACY),
    )

    def cli(*extra: str):
        def run() -> None:
            monkeypatch.setattr(
                sys, "argv", ["retrieval_playback.py", "--track", "a1", "--slug", "sounds-letters-and-hello", *extra]
            )
            retrieval_playback.main()

        return run

    routes += (cli(), cli("--strategy", retrieval_playback.STRATEGY_MODERN), cli("--compare"))
    for route in routes:
        with pytest.raises(SystemExit) as exc_info:
            route()
        assert exc_info.value.code == 2
        assert capsys.readouterr().err.strip() == expected

    # Case variants and spellings that would reach a path refuse too (exit 2), never the "only supports" exit.
    for track in ("A1", "a1-v1", "a1/", "./a1", "a2/../a1"):
        with pytest.raises(SystemExit) as exc_info:
            retrieval_playback.ensure_supported_target(track, "sounds-letters-and-hello")
        assert exc_info.value.code == 2
        assert capsys.readouterr().err.strip() == core_a1_refusal(track, "all", tool="retrieval_playback")

    with pytest.raises(SystemExit, match="only supports a1/sounds-letters-and-hello; received a2/x"):
        retrieval_playback.ensure_supported_target("a2", "x")
