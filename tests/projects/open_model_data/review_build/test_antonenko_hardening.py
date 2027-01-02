"""Hostile dispatch replies and sidecars fail closed; typographic compounds resolve in VESUM."""

import re
import sqlite3
import time

import pytest

from scripts.projects.open_model_data.review_build import output
from scripts.projects.open_model_data.review_build.components import antonenko
from scripts.projects.open_model_data.review_build.components.antonenko import (
    WORD_TOKEN,
    pin_dispatch_files,
    recommended_lookup,
    result_receipt,
)
from scripts.projects.open_model_data.review_build.contract import canonical
from scripts.projects.open_model_data.review_build.errors import BuildError
from scripts.projects.open_model_data.review_build.output import OutputGuard
from scripts.projects.open_model_data.review_build.snapshot import SnapshotReader

SHA = "0" * 64
# Each opener is a real one (a newline follows), and no line starts with a closing fence.
UNCLOSED = "x ```json\n" * 20_000


def test_unclosed_fences_are_refused_without_quadratic_rescans():
    """Each unclosed opener used to rescan the whole rest of the reply."""
    started = time.process_time()
    with pytest.raises(BuildError) as error:
        result_receipt(UNCLOSED.encode(), SHA)
    elapsed = time.process_time() - started
    assert error.value.code == "adjudication_receipt"
    # Linear work takes milliseconds and the rescans take many seconds, so a slow host cannot blur the two.
    assert elapsed < 1


def test_matching_fence_is_extracted_before_many_unclosed_fences():
    """The unclosed tail neither hides the receipt nor costs a rescan per opener."""
    receipt = {"batch_sha256": SHA}
    reply = b"SYNTHETIC\n```json\n" + canonical(receipt) + b"\n```\n" + UNCLOSED.encode()
    started = time.process_time()
    assert result_receipt(reply, SHA) == receipt
    assert time.process_time() - started < 1


@pytest.mark.parametrize(
    "text",
    [
        "{}",
        "```json\n{}\n```",
        "```json \t\n\n {}\n\n```",
        "```json\n{}\n```\nSYNTHETIC\n```json\n[]\n```",
        "```json\n{}\n```\n```json\n[]",
        "```json\n```",
        "```json\n\n```",
        "```json\n{}\n```\n```json\n\n```",
        "```json {}\n```",
        "```\n{}\n```",
        "```json\n```json\n{}\n```",
    ],
)
def test_fence_bounds_match_the_unbounded_search(text):
    """Bounding the search must not change which bodies a reply yields, blank or nested fences included."""
    assert antonenko.json_fences(text) == re.findall(r"```json\s*\n(.*?)\n```", text, re.S)


@pytest.mark.parametrize("sidecar", [b"[]", b"null", b'"SYNTHETIC"'], ids=["array", "null", "string"])
def test_pin_dispatch_refuses_a_sidecar_that_is_not_an_object(tmp_path, monkeypatch, sidecar):
    """Valid JSON of the wrong type used to escape as an untyped AttributeError."""
    monkeypatch.setattr(output, "filesystem", lambda path: "ext4")
    root = tmp_path / "SYNTHETIC-receipts"
    with OutputGuard(root) as guard:
        guard.write(f"{SHA}.sol.attestation.json", sidecar)
    with pytest.raises(BuildError) as error:
        pin_dispatch_files(root)
    assert error.value.code == "adjudication_attestation"


@pytest.fixture
def reader(tmp_path):
    path = tmp_path / "SYNTHETIC-vesum.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE forms_all(id INTEGER PRIMARY KEY, word_form TEXT, word_form_folded TEXT, lemma TEXT)")
        db.executemany(
            "INSERT INTO forms_all VALUES (?, ?, ?, ?)",
            [(1, "будь-який", "будь-який", "будь-який"), (2, "слово", "слово", "слово")],
        )
    with SnapshotReader({"vesum.db": path}) as snapshot:
        yield snapshot


@pytest.mark.parametrize("hyphen", ["-", "\u2011", "\u2013"], ids=["ascii", "non-breaking", "en-dash"])
def test_compound_resolves_whichever_hyphen_the_book_prints(reader, hyphen):
    """A compound split at its typographic hyphen was reported as unattested."""
    token = f"Будь{hyphen}який"
    (lookup,) = recommended_lookup(f"«{token}».", reader)
    assert lookup["token"] == token  # the source spelling stays verbatim
    assert lookup["key"] == "будь-який"
    assert lookup["lemmas"] == ["будь-який"]
    assert [cited["row_key"] for cited in lookup["citations"]] == ["id=1"]


@pytest.mark.parametrize("dash", ["\u2011", "\u2013"], ids=["non-breaking", "en-dash"])
@pytest.mark.parametrize("template", ["слово {} слово", "слово{} слово", "слово {}слово"])
def test_dash_that_touches_a_space_still_separates_words(dash, template):
    """Joining across a spaced dash would invent a compound that the book does not print."""
    assert WORD_TOKEN.findall(template.format(dash)) == ["слово", "слово"]
