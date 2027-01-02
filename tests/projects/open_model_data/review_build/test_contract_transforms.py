import json
import random
import string
from dataclasses import asdict, fields, replace

import pytest

from scripts.projects.open_model_data.review_build.contract import (
    Candidate,
    Citation,
    Value,
    candidate_from_dict,
    canonical,
    digest,
    record_id,
)
from scripts.projects.open_model_data.review_build.errors import BuildError
from scripts.projects.open_model_data.review_build.transforms import transform


def test_exact_contract_and_roundtrip(bundle):
    assert [f.name for f in fields(Citation)] == [
        "source_id",
        "store",
        "table",
        "row_key",
        "field",
        "locator",
        "field_sha256",
    ]
    assert [f.name for f in fields(Value)] == ["slot", "text", "citations", "span", "transform"]
    assert [f.name for f in fields(Candidate)] == [
        "component",
        "unit_id",
        "outcome",
        "reason",
        "evidence",
        "operation",
        "slots",
        "context",
        "response",
        "flags",
    ]
    candidate = bundle["candidates"][0]
    assert candidate_from_dict(json.loads(json.dumps(asdict(candidate)))) == candidate
    assert record_id(candidate) == record_id(replace(candidate, outcome="excluded", reason="synthetic_excluded"))
    assert record_id(candidate) != record_id(replace(candidate, unit_id="SYNTHETIC other"))
    value = candidate.slots[0]
    raw = {
        "component": candidate.component,
        "operation": candidate.operation,
        "unit_id": candidate.unit_id,
        "values": [
            [v.slot, v.text, [list(asdict(c).values()) for c in v.citations], v.span, v.transform]
            for v in candidate.slots + candidate.context + candidate.response
        ],
    }
    assert record_id(candidate) == digest(canonical(raw))
    assert record_id(candidate) != record_id(replace(candidate, slots=(replace(value, span=(0, 1)),)))
    assert candidate_from_dict({**asdict(candidate), "slots": [{**asdict(value), "span": [0, 1]}]}).slots[0].span == (
        0,
        1,
    )
    assert canonical({"b": 2, "a": "SYNTHETIC"}) == b'{"a":"SYNTHETIC","b":2}'


@pytest.mark.parametrize("seed", range(12))
def test_html_text_node_order_property(seed):
    generator = random.Random(seed)
    nodes = ["SYNTHETIC " + "".join(generator.choices(string.ascii_letters, k=20)) for _ in range(8)]
    html = (
        '<div title="SYNTHETIC attribute">'
        + "".join(f'<b data-note="SYNTHETIC attribute">{node}</b> ' for node in nodes)
        + "<script>SYNTHETIC script text</script></div>"
    )
    assert transform("ulif_html_text@1", html).text == " ".join([*nodes, "SYNTHETIC script text"])
    assert transform("ulif_html_text@1", "<i>SYNTHETIC &amp; text</i>").text == "SYNTHETIC & text"


@pytest.mark.parametrize("seed", range(12))
def test_line_excision_only_removes_declared_whole_lines(seed):
    generator = random.Random(seed)
    lines = [f"SYNTHETIC {'HEAD' if generator.random() < 0.3 else 'body'} {i}\n" for i in range(20)]
    result = transform("line_excision@1", "".join(lines), {"patterns": [r"SYNTHETIC HEAD \d+"]})
    assert result.text == "".join(line for line in lines if not line.startswith("SYNTHETIC HEAD"))
    assert result.dropped_lines == tuple((i, i) for i, line in enumerate(lines, 1) if line.startswith("SYNTHETIC HEAD"))


EDGE_PATTERNS = [r"SYNTHETIC HEAD", r"\d+"]


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_edge_excision_keeps_body_lines_that_match_a_running_head(newline):
    """Defect: a genuine body line identical to a running head or page number is lost."""
    page = ["SYNTHETIC HEAD", "body a", "SYNTHETIC HEAD", "1991", "body b", "42"]
    text = newline.join(page)
    result = transform("line_excision@2", text, {"patterns": EDGE_PATTERNS, "top_lines": 1, "bottom_lines": 1})
    assert result.text == newline.join(page[1:5]) + newline
    assert result.dropped_lines == ((1, 1), (6, 6))
    # The unbounded version excises the matching body lines too.
    unbounded = transform("line_excision@1", text, {"patterns": EDGE_PATTERNS})
    assert unbounded.dropped_lines == ((1, 1), (3, 3), (4, 4), (6, 6))


@pytest.mark.parametrize(
    ("edges", "dropped"),
    [
        ({"top_lines": 2}, (1, 2)),
        ({"bottom_lines": 2}, (5, 6)),
        ({"top_lines": 1, "bottom_lines": 1}, (1, 6)),
        ({"top_lines": 3, "bottom_lines": 3}, (1, 2, 3, 4, 5, 6)),
        # Overlapping or oversized edges cover a short page once, without repeats.
        ({"top_lines": 5, "bottom_lines": 4}, (1, 2, 3, 4, 5, 6)),
        ({"bottom_lines": 50}, (1, 2, 3, 4, 5, 6)),
    ],
)
def test_edge_excision_boundaries_are_exact(edges, dropped):
    """Defect: an edge is off by one, at the wrong end, or counted twice on a short page."""
    lines = [f"{i}\n" for i in range(1, 7)]
    result = transform("line_excision@2", "".join(lines), {"patterns": [r"\d+"], **edges})
    assert result.dropped_lines == tuple((i, i) for i in dropped)
    assert result.text == "".join(line for i, line in enumerate(lines, 1) if i not in dropped)


def test_edge_excision_keeps_edge_lines_that_match_no_pattern():
    """Defect: edge lines are dropped by position alone or by a partial match."""
    text = "SYNTHETIC HEAD and body\r\nbody\npage 42"
    result = transform("line_excision@2", text, {"patterns": EDGE_PATTERNS, "top_lines": 2, "bottom_lines": 2})
    assert (result.text, result.dropped_lines) == (text, ())


@pytest.mark.parametrize(
    "policy",
    [
        {"patterns": EDGE_PATTERNS},
        {"patterns": EDGE_PATTERNS, "top_lines": 0, "bottom_lines": 0},
        {"patterns": EDGE_PATTERNS, "top_lines": True},
        {"patterns": EDGE_PATTERNS, "top_lines": 1, "bottom_lines": False},
        {"patterns": EDGE_PATTERNS, "top_lines": -1, "bottom_lines": 2},
        {"patterns": EDGE_PATTERNS, "top_lines": 2, "bottom_lines": -1},
        {"patterns": EDGE_PATTERNS, "top_lines": 1.0},
        {"patterns": EDGE_PATTERNS, "top_lines": "1"},
        {"patterns": EDGE_PATTERNS, "top_lines": 1, "bottom_lines": None},
        {"patterns": EDGE_PATTERNS, "top_lines": 1, "botom_lines": 1},
        {"patterns": [], "top_lines": 1},
        {"patterns": r"\d+", "top_lines": 1},
        {"patterns": [1], "top_lines": 1},
        {"top_lines": 1},
    ],
)
def test_edge_excision_refuses_an_invalid_policy(policy):
    """Defect: a malformed or misspelled edge policy silently changes what is excised."""
    with pytest.raises(BuildError) as refused:
        transform("line_excision@2", "SYNTHETIC HEAD\nbody\n42", policy)
    assert refused.value.code == "transform_policy"


@pytest.mark.parametrize("seed", range(12))
def test_dehyphenation_requires_positive_join_and_negative_hyphen_witness(seed):
    generator = random.Random(seed)
    left, right = ["".join(generator.choices(string.ascii_letters, k=8)) for _ in range(2)]

    class SyntheticWords:
        def __init__(self, forms):
            self.forms = forms

        def is_word(self, word, policy):
            return word in self.forms

    text = f"SYNTHETIC {left}-\n{right}"
    for forms, joins in ((set(), False), ({left + right, left + "-" + right}, False), ({left + right}, True)):
        result = transform("dehyphenate@1", text, reader=SyntheticWords(forms))
        assert result.text == (text.replace("-\n", "") if joins else text)
        assert bool(result.joins) == joins
        if joins:
            start, end, joined = result.joins[0]
            assert text[start:end] == left + "-\n" + right
            assert joined == left + right
