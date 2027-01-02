"""Hostile JSON is refused with the caller's code; valid JSON parses as json.loads does."""

import json
from types import SimpleNamespace

import pytest

from scripts.projects.open_model_data.review_build import bounded_json, output, request
from scripts.projects.open_model_data.review_build.bounded_json import load_bounded_json
from scripts.projects.open_model_data.review_build.components.antonenko import read_json, result_receipt
from scripts.projects.open_model_data.review_build.contract import canonical, digest
from scripts.projects.open_model_data.review_build.errors import BuildError
from scripts.projects.open_model_data.review_build.export import export_build
from scripts.projects.open_model_data.review_build.output import OutputGuard

# Far past the interpreter's own recursion limit.
DEEP = 100_000
DEEP_ARRAY = b"[" * DEEP + b"]" * DEEP
DEEP_OBJECT = b'{"a":' * DEEP + b"1" + b"}" * DEEP
LONG_STRING = b'["' + b"x" * (bounded_json.DEFAULT_MAX_STRING_LEN + 1) + b'"]'
OVERSIZED = b"[" + b" " * bounded_json.DEFAULT_MAX_BYTES + b"]"
HOSTILE = pytest.mark.parametrize(
    "hostile",
    [DEEP_ARRAY, DEEP_OBJECT, LONG_STRING, OVERSIZED],
    ids=["deep-array", "deep-object", "long-string", "oversized"],
)


def refuses(code, call, *args, **kwargs):
    with pytest.raises(BuildError) as error:
        call(*args, **kwargs)
    assert error.value.code == code


@pytest.mark.parametrize("raw", [b'["abcd"]', '["abcd"]', '["її"]'], ids=["bytes", "text", "multibyte-text"])
def test_byte_cap_refuses_one_extra_byte_without_parsing(monkeypatch, raw):
    size = len(raw.encode() if isinstance(raw, str) else raw)
    assert load_bounded_json(raw, error_code="synthetic", max_bytes=size) == json.loads(raw)
    monkeypatch.setattr(bounded_json, "json", SimpleNamespace(loads=lambda *a: pytest.fail("parsed oversized input")))
    refuses("synthetic", load_bounded_json, raw, error_code="synthetic", max_bytes=size - 1)


@pytest.mark.parametrize("opener,closer", [("[", "]"), ('{"a":', "}")], ids=["array", "object"])
def test_depth_cap_is_exact_and_precedes_parsing(monkeypatch, opener, closer):
    def nested(depth):
        return opener * depth + ("1" if opener != "[" else "") + closer * depth

    assert load_bounded_json(nested(5), error_code="synthetic", max_depth=5) == json.loads(nested(5))
    monkeypatch.setattr(bounded_json, "json", SimpleNamespace(loads=lambda *a: pytest.fail("parsed deep input")))
    for depth in (6, DEEP):
        refuses("synthetic", load_bounded_json, nested(depth), error_code="synthetic", max_depth=5)


@pytest.mark.parametrize("text", ["[" * 50, '"[' * 50, "\\" + "[" * 50, '\\"{' * 50, "]" * 50 + "[" * 50])
def test_brackets_inside_strings_do_not_count_as_depth(text):
    value = {text: [text]}
    assert load_bounded_json(canonical(value), error_code="synthetic", max_depth=2) == value


def test_depth_after_a_string_ending_in_a_backslash_still_counts():
    """A misread escape would swallow the closing quote and hide the real nesting."""
    refuses("synthetic", load_bounded_json, r'["\\",[[1]]]', error_code="synthetic", max_depth=2)


@pytest.mark.parametrize(
    "document",
    ['["{}"]', '{{"{}":1}}', '{{"a":{{"b":["{}"]}}}}', '{{"a":"{}","a":"b"}}'],
    ids=["value", "key", "nested", "replaced-duplicate"],
)
def test_string_cap_covers_every_key_and_value(document):
    assert load_bounded_json(document.format("x" * 8), error_code="synthetic", max_string_len=8)
    refuses("synthetic", load_bounded_json, document.format("x" * 9), error_code="synthetic", max_string_len=8)


def test_string_cap_counts_decoded_characters():
    """An ASCII-escaped string is six times longer in source than in memory."""
    assert load_bounded_json(json.dumps(["ї" * 8]), error_code="synthetic", max_string_len=8) == ["ї" * 8]
    refuses("synthetic", load_bounded_json, json.dumps(["ї" * 9]), error_code="synthetic", max_string_len=8)


@pytest.mark.parametrize(
    "raw",
    [b"", b"{SYNTHETIC", b'["\xff"]', b'["open', b'["open\\', b"[1}", b"[1] [2]", b"9" * 5000, '["\ud800"]'],
)
def test_malformed_input_is_typed(raw):
    refuses("synthetic", load_bounded_json, raw, error_code="synthetic")


def location_request(tmp_path, content=b""):
    path = tmp_path / "request.json"
    config = {
        "schema": "omd-review-request.v2",
        "databases": {},
        "ua_gec": {"root": "SYNTHETIC-gec"},
        "catalog": "SYNTHETIC-catalog",
        "register": "SYNTHETIC-register",
    }
    path.write_bytes(content or canonical(config))
    return path, config


@HOSTILE
def test_request_refuses_hostile_json(tmp_path, hostile):
    refuses("request_schema", request.read_request, location_request(tmp_path, hostile)[0])


def test_request_cap_bounds_the_read_itself(tmp_path):
    """Otherwise valid JSON, padded one byte past the request's own tighter cap."""
    path, config = location_request(tmp_path)
    content = canonical(config).ljust(request.MAX_REQUEST_BYTES)
    path.write_bytes(content)
    assert request.read_request(path) == (content, config)
    path.write_bytes(content + b" ")
    refuses("request_schema", request.read_request, path)


@HOSTILE
def test_adjudication_receipts_refuse_hostile_json(hostile):
    refuses("adjudication_receipt", read_json, hostile)
    refuses("adjudication_receipt", result_receipt, hostile, "0" * 64)
    receipt = {"batch_sha256": "0" * 64}
    valid = b"SYNTHETIC\n```json\n" + canonical(receipt) + b"\n```\n"
    assert result_receipt(valid, "0" * 64) == receipt
    # One hostile block voids the result even beside the matching receipt.
    refuses("adjudication_receipt", result_receipt, valid + b"```json\n" + hostile + b"\n```\n", "0" * 64)


def test_dispatch_result_is_bounded_before_its_blocks_are_searched():
    """Prose around a small valid block counts toward the cap."""
    receipt = {"batch_sha256": "0" * 64}
    block = b"\n```json\n" + canonical(receipt) + b"\n```\n"
    padding = bounded_json.DEFAULT_MAX_BYTES - len(block)
    assert result_receipt(b"x" * padding + block, "0" * 64) == receipt
    refuses("adjudication_receipt", result_receipt, b"x" * (padding + 1) + block, "0" * 64)


def sealed_build(root, replacements):
    """A minimal verified build whose hashes match, so only the JSON reader can refuse it."""
    register = {"sources": [{"id": "synthetic", "terms": {"licence": {"name": "SYNTHETIC"}}}]}
    provenance = {
        "source_id": "synthetic",
        "licence_ref": "permissions-register.yaml#synthetic; SYNTHETIC",
        "attribution": "SYNTHETIC",
    }
    files = {
        "permissions-register.yaml": canonical(register),
        "licence-notices.jsonl": b"",
        "accounting.json": b"{}",
        "C1/records.jsonl": canonical({"component": "C1", "provenance": {"SYNTHETIC": provenance}}) + b"\n",
    }
    files.update({name: content for name, content in replacements.items() if name in files})
    hashes = {name: digest(content) for name, content in files.items()}
    manifest = {
        "schema": "omd-review-build.v1",
        "pins": {"components": ["C1"], "register": hashes["permissions-register.yaml"]},
        "accounting": {"C1": {"accepted": 1}},
        "files": hashes,
    }
    files["manifest.json"] = replacements.get("manifest.json", canonical(manifest))
    files["private-manifest.json"] = b"{}"
    receipt = {
        "schema": "omd-review-verification.v1",
        "build_sha256": digest(files["manifest.json"]),
        "files": {name: digest(content) for name, content in files.items()},
    }
    files["verification.json"] = replacements.get("verification.json", canonical(receipt))
    with OutputGuard(root) as guard:
        for name, content in files.items():
            guard.write(name, content)
    return files


def test_export_accepts_the_sealed_fixture_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(output, "filesystem", lambda path: "ext4")
    files = sealed_build(tmp_path / "build", {})
    with OutputGuard(tmp_path / "export") as guard:
        assert export_build(tmp_path / "build", guard)["kept"] == 1
        assert guard.read("C1/records.jsonl") == files["C1/records.jsonl"]


@HOSTILE
@pytest.mark.parametrize("name", ["manifest.json", "verification.json", "C1/records.jsonl"])
def test_export_refuses_hostile_json_before_writing(tmp_path, monkeypatch, name, hostile):
    monkeypatch.setattr(output, "filesystem", lambda path: "ext4")
    sealed_build(tmp_path / "build", {name: hostile})
    with OutputGuard(tmp_path / "export") as guard:
        refuses("export_input", export_build, tmp_path / "build", guard)
        assert not list(guard.path.iterdir())
