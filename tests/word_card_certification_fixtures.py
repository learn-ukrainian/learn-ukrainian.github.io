"""Temporary synthetic authority. Never writes to repository review evidence."""

import copy
import hashlib
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest
from lu_machinery.review.model_catalog import load_model_catalog

from scripts.atlas import word_card_certification as cert
from scripts.atlas import word_card_golden_set as gold
from tests.test_word_card_golden_set import GoldFixture, write


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def dataset_files(card):
    metadata = {"version": "synthetic", "certified": True, "export_eligible": True, "draft_engineering": False}
    return metadata, [
        *({"path": path, "content": "Fixture attribution\n"} for path in ("README.md", "NOTICE.md", "ATTRIBUTION.md")),
        {"path": "dataset/_metadata.json", "content": json.dumps(metadata)},
        {"path": "dataset/default.jsonl", "content": json.dumps(card, ensure_ascii=False) + "\n"},
    ]


@pytest.fixture(name="certification")
def certification_fixture(tmp_path, monkeypatch):
    root = tmp_path / "authority"
    root.mkdir()
    schema = root / "schema.json"
    schema.write_bytes(cert.SCHEMA_PATH.read_bytes())
    code, rules, register = (root / name for name in ("implementation.py", "rules.md", "permissions.yaml"))
    code.write_text("synthetic implementation v1\n")
    rules.write_text("synthetic rules v1\n")
    register.write_text("synthetic permissions v1\n")
    ledger_path = root / "reviews.json"
    monkeypatch.setattr(cert, "PROJECT_ROOT", root)
    monkeypatch.setattr(cert, "SCHEMA_PATH", schema)
    monkeypatch.setattr(cert, "REVIEW_EVIDENCE_PATH", ledger_path)
    monkeypatch.setattr(cert, "PERMISSIONS_REGISTER_PATH", register)
    monkeypatch.setattr(cert, "IMPLEMENTATION_PATHS", (code,))
    monkeypatch.setattr(cert, "replay_implementation_paths", lambda: (code,))
    monkeypatch.setattr(cert, "REPLAY_RUNTIME_LOCKS", ())
    monkeypatch.setattr(cert, "RULE_PATHS", (rules, schema))
    bindings, inputs, snapshots = {}, {}, {}
    for category, names in {"S": ["source"], "V": ["vesum"], "I": ["registry"],
                            "O": ["overlay", "suppressions"]}.items():
        bindings[category], inputs[category] = {}, {}
        for name in names:
            path = root / f"{category}-{name}.json"
            path.write_text('{"fixture":"original"}\n')
            snapshots[category, name] = path
            bindings[category][name] = {"path": path.name}
            inputs[category][name] = {"ref": path.name, "content_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    inputs["R"] = {"rules": {"ref": "rules.md", "version": "rules-v1"}, "normaliser": {"ref": "normaliser", "version": "norm-v1"},
                   "register": {"ref": "permissions.yaml", "content_sha256": hashlib.sha256(register.read_bytes()).hexdigest()}}
    card = {
        "schema_version": "1", "card_id": "wc_0123456789ab", "card_kind": "lexeme", "state": "active",
        "merged_into": None,
        "key_at_creation": {"spelling": "fixture", "pos": "noun"},
        "identity": {"confidence": "high", "method": "unique_match", "source_keys": []},
        "senses": [], "links": [], "fields": {}, "assertions": [],
        "quality": {"identity_confidence": "high", "linguistic_review": {
            "status": "reviewed", "record": "synthetic-only", "lane": "fixture",
            "approved_for": ["site", "dataset"]}, "practice_eligibility": []},
        "build": {"build_id": "synthetic", "rules_version": "rules-v1", "inputs": inputs},
    }
    card["build"]["card_version"] = "cv_" + sha({k: v for k, v in card.items() if k != "build"})[:24]
    ledger = {"schema_version": "word-card-review-evidence.v1", "snapshot_bindings": bindings,
              "approved_reviews": []}

    def approve_review(value):
        value["build"]["card_version"] = "cv_" + sha({k: v for k, v in value.items() if k != "build"})[:24]
        ledger["approved_reviews"] = [r for r in ledger["approved_reviews"] if r["card_id"] != value["card_id"]]
        ledger["approved_reviews"].append({
            "card_id": value["card_id"], "record": "synthetic-only", "lane": "fixture", "status": "active",
            "approved_for": ["dataset", "site"], "card_version": value["build"]["card_version"],
            "build_sha256": sha(value["build"]),
            "implementation_sha256": sha({code.name: hashlib.sha256(code.read_bytes()).hexdigest()}),
            "rules_sha256": sha({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (rules, schema)}),
        })
        ledger_path.write_text(json.dumps(ledger))

    authority = SimpleNamespace(card=card, ledger=ledger, ledger_path=ledger_path, root=root,
                                code=code, rules=rules, register=register, snapshots=snapshots,
                                approve_review=approve_review)

    def approve(value):
        approve_review(value)
        # Negative controls deliberately approve malformed or stale cards at the legacy gate.
        try:
            cert.frozen_artifact(cert.CertificationAuthority(), [value])
        except ValueError:
            return
        packet_root = root / f"phase5-{len(list(root.glob('phase5-*')))}"
        packet_root.mkdir()
        packet = CertificationFixture(packet_root, SimpleNamespace(card=value, approve_review=approve_review),
                                      populate_card=False)
        ledger["approved_reviews"][-1]["certification_receipt"] = packet.receipt()
        write(ledger_path, ledger)

    authority.approve = approve
    approve(card)
    return authority


class CertificationFixture:
    def __init__(self, root, authority, abstention=False, *, populate_card=True):
        self.root, self.authority = root, authority
        self.gold = GoldFixture(root)
        self.card = authority.card
        self.gold.cases["cases"][0]["expectations"] = []
        if populate_card:
            self.card["assertions"] = []
            for index, facet in enumerate(cert.FACETS):
                claim = copy.deepcopy(self.gold.claim)
                if facet != "identity":
                    claim.update(pointer="/edition", value="literal-fixture-edition")
                self.gold.cases["cases"][0]["expectations"].append({
                    "field": facet, "state": "value", "claims": [claim], "reason": "literal fixture evidence",
                    "votes": [{"adjudicator_id": "judge-one", "disposition": "agree"},
                              {"adjudicator_id": "judge-two", "disposition": "agree"}],
                })
                if abstention and facet == "abstention":
                    expectation = self.gold.cases["cases"][0]["expectations"][-1]
                    expectation["state"] = "abstention"
                    for vote in expectation["votes"]:
                        vote["disposition"] = "abstain"
                self.card["assertions"].append({
                    "assertion_id": "wa_" + f"{index:024x}", "subject": {"kind": "card", "id": self.card["card_id"]},
                    "field": facet, "value": None if abstention and facet == "abstention" else claim["value"],
                    "value_norm": "literal fixture",
                    "source_id": "fixture", "snapshot_id": "fixture-v1", "locator": claim["pointer"],
                    "extraction_version": "fixture-v1", "extraction_confidence": "high",
                    "producer": {"kind": "source_extract", "name": "fixture"}, "review": {"status": "none"},
                    "licence_ref": {"register_source_id": "fixture", "register_version": 1}, "status": "active",
                })
        else:
            self.prepare_export_expectations()
        self.authority.approve_review(self.card)
        self.spec_path = root / "certification-spec.json"
        self.evaluation_path = root / "evaluation.json"
        self.card_path = root / "card.json"
        self.mechanics_path = root / "mechanics.json"
        self.spec = {
            "schema_version": "word-card-certification-spec.v1",
            "author": {"id": "code-author", "family": "author-family"},
            "evaluators": copy.deepcopy(self.gold.spec["roles"]["adjudicators"]),
            "projections": {facet: {"gold_field": facet, "card_pointer": f"/assertions/{index}/value"}
                            for index, facet in enumerate(cert.FACETS)},
            "cases": [{"case_id": "case-001", "card": write(self.card_path, self.card)}], "controls": [],
        }
        if not populate_card:
            self.spec["projections"] = {
                facet: {"gold_field": "identity" if facet == "abstention" else "synthetic_" + facet,
                        "card_pointer": pointer}
                for facet, pointer in zip(cert.FACETS, self.export_pointers, strict=True)
            }
        self.gold.spec["required_fields"] = [row["gold_field"] for row in self.spec["projections"].values()]
        self.spec["frozen"] = cert.frozen_artifact(cert.CertificationAuthority(), [self.card])
        self.gold.spec["assembler_build_sha256"] = self.spec["frozen"]["implementation_sha256"]
        self.gold.seal()
        self.gold.custody()
        self.gold.isolation["assembler_build_sha256"] = self.spec["frozen"]["implementation_sha256"]
        self.gold.save_custody()
        self.spec.update(gold_spec={"path": str(self.gold.spec_path), "sha256": self.gold.spec_sha},
                         gold_seal={"path": str(self.gold.bundle / "seal.json"),
                                    "sha256": gold.sha((self.gold.bundle / "seal.json").read_bytes())},
                         isolation={"path": str(self.gold.isolation_path), "sha256": self.gold.isolation_sha},
                         complete_data_receipt=self.gold.refs["complete_data_receipt"])
        self.mechanics = {
            "schema_version": "word-card-mechanics-acceptance.v1", "status": "MECHANICS_ACCEPTED",
            "frozen": self.spec["frozen"], "cards_sha256": cert.digest([self.card]),
            "accepted_by": {"id": "mechanics-reviewer", "family": "independent-family"},
            "evidence": [self.gold.opaque],
        }
        self.spec["mechanics_receipt"] = write(self.mechanics_path, self.mechanics)
        for index, name in enumerate(cert.CONTROL_FACETS):
            self.add_control(name, f"control-{index}")
        self.save_spec()
        self.make_evaluation()

    def prepare_export_expectations(self):
        """Bind arbitrary export cards to source-free evidence without altering them."""
        self.export_pointers = (
            "/key_at_creation/spelling", "/schema_version", "/key_at_creation/pos",
            "/build/build_id", "/build/rules_version", "/merged_into",
        )
        values = {facet: gold.pointer_value(self.card, pointer)
                  for facet, pointer in zip(cert.FACETS, self.export_pointers, strict=True)}
        reference = write(self.root / "evidence" / "synthetic-projections.json", values)
        record = self.gold.source.docs["stage_evidence"]["records"][0]
        record["evidence"].append({**reference, "schema_version": "synthetic-projections.v1",
                                   "locator": "fixture:projections"})
        self.gold.source.save()
        self.gold.refs["stage_evidence"] = write(self.gold.source.paths["stage_evidence"],
                                                 self.gold.source.docs["stage_evidence"])
        self.gold.refresh_accounting()
        for facet, value in values.items():
            claim = {**copy.deepcopy(self.gold.claim), "reference": reference,
                     "pointer": "/" + facet, "value": value}
            if facet == "abstention":
                claim = copy.deepcopy(self.gold.claim)
            self.gold.cases["cases"][0]["expectations"].append({
                "field": "identity" if facet == "abstention" else "synthetic_" + facet,
                "state": "abstention" if facet == "abstention" else "value", "claims": [claim],
                "reason": "source-free export fixture, never linguistic evidence",
                "votes": [{"adjudicator_id": actor, "disposition": "abstain" if facet == "abstention" else "agree"}
                          for actor in ("judge-one", "judge-two")],
            })

    def add_control(self, name, key):
        card = copy.deepcopy(self.card)
        pointer = self.spec["projections"][cert.CONTROL_FACETS[name]]["card_pointer"]
        parent_pointer, _, leaf = pointer.rpartition("/")
        parent = gold.pointer_value(card, parent_pointer)
        parent[int(leaf) if isinstance(parent, list) else leaf] = "planted source-free wrong value"
        self.spec["controls"].append({"control_id": key, "case_id": "case-001", "class": name,
                                      "card": write(self.root / f"{key}.json", card)})

    def save_spec(self):
        self.spec_sha = write(self.spec_path, self.spec)["sha256"]

    def make_evaluation(self):
        expectations = {row["field"]: row for row in self.gold.cases["cases"][0]["expectations"]}
        reports = []
        for actor in self.spec["evaluators"]:
            items = []
            for key, card, control in [*( (row["case_id"], json.loads(Path(row["card"]["path"]).read_bytes()), None)
                                         for row in self.spec["cases"]),
                                       *( (row["control_id"], json.loads(Path(row["card"]["path"]).read_bytes()), row["class"])
                                          for row in self.spec["controls"])]:
                scores = []
                for facet in cert.FACETS:
                    failed = control is not None and cert.CONTROL_FACETS[control] == facet
                    scores.append({"facet": facet, "verdict": "fail" if failed else "pass",
                                   "reason": "literal fixture inspection", "source_claims_sha256": cert.digest(expectations[self.spec["projections"][facet]["gold_field"]]),
                                   "findings": [{"code": "material", "owner": "fixture-repair",
                                                 "dependency": "replace unsupported source claim", "evidence": self.gold.opaque}]
                                   if failed else []})
                items.append({"item_id": key, "card_sha256": cert.digest(card), "inspected_complete_card": True,
                              "scores": scores})
            reports.append({"evaluator_id": actor["id"], "items": items})
        self.evaluation = {"schema_version": "word-card-language-evaluation.v1", "spec_sha256": self.spec_sha,
                           "reports": reports}
        self.save_evaluation()

    def save_evaluation(self):
        self.evaluation_sha = write(self.evaluation_path, self.evaluation)["sha256"]

    def evaluate(self):
        return cert.evaluate_certification(self.spec_path, self.spec_sha, self.evaluation_path, self.evaluation_sha)

    def receipt(self):
        return write(self.root / "receipt.json", self.evaluate())

    def approve(self):
        self.authority.approve_review(self.card)
        self.authority.ledger["approved_reviews"][0]["certification_receipt"] = self.receipt()
        write(self.authority.ledger_path, self.authority.ledger)


def approve_synthetic_range(packet, monkeypatch):
    """Replay the range assembler and all local evidence. Stub sealed A1 runner custody."""
    from scripts.atlas import word_card_assembly as assembly
    from scripts.atlas import word_card_foundation as foundation
    from scripts.atlas.a1_card_receipts import make_receipt
    from tests.test_word_card_assembly import LABEL_F, A, World

    authority = packet.authority
    root = authority.ledger_path.parent
    authority.register.write_bytes((foundation.ROOT / "docs/sources/permissions-register.yaml").read_bytes())
    world = World()
    lemma, quote = "альфа", "Fixture definition."
    unit = world.ulif(1, lemma, f"а{A}льфа", LABEL_F)
    world.finish({})
    entry, = world.entries
    for key in entry["key_at_creation"]["source_keys"]:
        key["snapshot_id"] = world.records[0]["snapshot_id"]
    registry = {"schema_version": "1", "registry_version": 1, "entries": world.entries,
                "events": world.events, "source_records": world.sr}
    for conn in (world.sources, world.vesum, world.raw):
        conn.close()
    url, locator = "https://sum20ua.com/?wordid=1", "sum20:article:1"
    fetched, article_hash = "2026-01-01T00:00:00Z", "a" * 64
    body = (f"**Official СУМ-20 entries for '{lemma}'**\n\n**{lemma.upper()}** (noun)\n"
            f"**Source**: СУМ-20\n**URL**: {url}\n"
            f"**Record**: 1 · retrieved {fetched} · sha256 {article_hash} · sum20_official_v4 · ok\n1. {quote}")
    response = {"content": [{"type": "text", "text": body}], "isError": False}
    payload = {"text": body}
    call = {"tool": "query_sum20", "arguments": {"word": lemma}, "response": response}
    record = {"source_id": "sum20", "source_role": "official", "snapshot_id": "sum20@sha256:" + sha(payload),
              "locator": locator, "source_url": url, "retrieved_at": fetched, "content_sha256": article_hash,
              "parser_version": "sum20_official_v4", "tool": call["tool"], "arguments": call["arguments"],
              "payload": payload, "response_sha256": sha(response), "call_key": "sum20"}
    sources = {"calls": {"sum20": call}, "records": {"sum20": record}}
    span, sense_key = [body.index(quote), len(body)], "sum20:sense:1/1"
    receipt = make_receipt("sum20", record, "/text", span, entry["card_id"], sense_key)
    selection = {"schema_version": cert.RANGE_BUILD_VERSION, "registry_sha256": sha(registry), "units": [{
        "unit_key": unit["unit_key"], "card_id": entry["card_id"], "anchor_locator": unit["anchor_locator"],
        "definition": {"sense_id": entry["senses"][0]["sense_id"], "record_key": "sum20", "locator": locator,
                       "source_sense_key": sense_key, "span": span, "receipt_sha256": sha(receipt)},
    }]}
    suppressions = {"schema_version": "1", "entries": []}
    range_inputs = {"selection": selection, "registry": registry, "sources": sources, "suppressions": suppressions}
    refs = {name: write(root / f"range-{name}.json", value) for name, value in range_inputs.items()}
    current = {"overlay": root / "current-overlay.json", "suppressions": root / "current-suppressions.json"}
    write(current["overlay"], {"entries": []})
    write(current["suppressions"], suppressions)
    bindings = {name: Path(ref["path"]).name for name, ref in refs.items()}
    bindings.update({name: path.name for name, path in current.items()})
    for category, name, key in (("S", "range:fixture:capture", "sources"), ("I", "range:fixture:registry", "registry"),
                                ("O", "range:fixture:selection", "selection"), ("O", "overlay", "overlay"),
                                ("O", "suppressions", "suppressions")):
        authority.ledger["snapshot_bindings"][category][name] = {
            "path": bindings[key], "canonical_json": True,
        }
    write(authority.ledger_path, authority.ledger)
    rebuilt = assembly.build_range(selection, registry, sources, foundation.load_register(authority.register),
                                   suppressions)
    card, = rebuilt["cards"].values()
    build_id = rebuilt["report"]["build_id"]
    range_refs = {name: refs[name] for name in range_inputs}
    removals = {"overlay": sha({"entries": []}), "suppressions": sha(suppressions)}
    current_authority = cert.CertificationAuthority()
    frozen = {"implementation_sha256": current_authority.replay_implementation,
              "rules_sha256": current_authority.rules,
              "inputs_sha256": sha({"batch": "fixture", "author": packet.spec["author"], "assembly": sha(rebuilt),
                                    "range": {name: ref["sha256"] for name, ref in range_refs.items()},
                                    "removal_snapshots": removals})}
    spec = {"schema_version": cert.RANGE_SPEC_VERSION, "batch": "fixture", "frozen": frozen,
            "author": packet.spec["author"], "range": range_refs, "assembly_sha256": sha(rebuilt),
            "removal_snapshots": removals, "audit_selection": None,
            **dict.fromkeys(cert.RANGE_PREREQUISITES)}
    spec_path = root / "range-spec.json"
    held = cert.evaluate_certification(spec_path, write(spec_path, spec)["sha256"], None, None)
    assert held["status"] == "HELD" and held["case_count"] == 1
    spec["human_audit"] = write(root / "range-audit.json", {
        "packet_sha256": sha(held["human_packet"]), "reviewer_record": "synthetic-only",
        "decisions": [{"card_id": card["card_id"], "verdict": "accept", "field": None,
                       "reason": "Synthetic audit of a source-free fixture."}],
    })
    spec["mechanics_receipt"] = write(root / "range-mechanics.json",
                                     {**packet.mechanics, "frozen": frozen, "cards_sha256": sha([card])})
    spec["complete_data_receipt"] = write(root / "range-data.json", {
        "schema_version": "a1-complete-data-replay.v1",
        **{key: packet.gold.spec[key] for key in ("inputs", "candidate_entry_count", "universe_count")},
        "roles": {"assembler": packet.gold.spec["roles"]["assembler"]},
    })
    a1_spec = write(root / "fixture-a1-spec.json", {"schema_version": cert.SELECTION_SPEC_VERSION})
    a1_receipt = {"schema_version": cert.SELECTION_RECEIPT_VERSION, "spec": a1_spec, "status": "CERTIFIED",
                  "frozen": frozen, "build_id": cert.SELECTION_BUILD_VERSION + "@sha256:" + "a" * 64, "case_count": 1,
                  "selection_count": 1, "held_count": 0, "human_packet": None, "heldout_refusal": None,
                  "full_review_refusal": None,
                  "holds": [], "cards": {}}

    def replay_a1(path, pin, _spec):
        assert (path, pin) == (Path(a1_spec["path"]), a1_spec["sha256"])
        return a1_receipt

    monkeypatch.setattr(cert, "_evaluate_selection", replay_a1)
    spec["original50_receipt"] = write(root / "fixture-a1-receipt.json", a1_receipt)
    approval = {"status": "active", "record": "synthetic-steward", "lane": "fixture", "approved_for": ["dataset"],
                "certification_receipt": None,
                "prerequisites": {"frozen": frozen, **{key: spec[key] for key in cert.RANGE_PREREQUISITES}}}
    authority.ledger["approved_batches"] = {build_id: approval}
    write(authority.ledger_path, authority.ledger)
    result = cert.evaluate_certification(spec_path, write(spec_path, spec)["sha256"], None, None)
    assert result["status"] == "CERTIFIED" and result["cards"] == {card["card_id"]: sha(card)}
    approval["certification_receipt"] = write(root / "range-receipt.json", result)
    write(authority.ledger_path, authority.ledger)
    return card, approval, current


# Dispatcher-written task times: the freezer finishes before review tasks start, which finish before the seed.
FREEZER_FINISHED_AT, REVIEW_STARTED_AT, REVIEW_FINISHED_AT = (
    "2026-12-03T01:00:00Z", "2026-12-03T02:00:00Z", "2026-12-03T06:00:00Z")


def _task_root(root, monkeypatch):
    """A private task store standing in for the dispatcher's (`cert._task_root` resolves the real one)."""
    task_root = root / "engine-tasks"
    (task_root / "logs").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(cert, "_task_root", lambda: task_root)
    return task_root


def _task_record(task_root, actor, agent, output, **extra):
    """A finished task record and result, as the dispatcher retains them."""
    (task_root / (actor["task_id"] + ".result")).write_bytes(output)
    (task_root / (actor["task_id"] + ".json")).write_text(json.dumps({
        "status": "done", "review_branch": "engine-control", "repository": "learn-ukrainian/learn-ukrainian.github.io",
        "resolved_model_known": True, "returncode": 0, "error": None, "review_profile": "ukrainian",
        "agent": agent, "run_nonce": actor["run_nonce"], "model": actor["model"], "resolved_model": actor["model"],
        "result_sha256": gold.sha(output), "resolved_model_source": f"{agent}-stream-json",
        "started_at": REVIEW_STARTED_AT, "finished_at": REVIEW_FINISHED_AT, **extra}))


def agy_review_task(task_root, producer, payload, lemmas, *, agent="agy"):
    """A finished AGY review task whose transcript completes one Sources call per (step, lemma[, tool]).

    Engine records only: no task approval, live authority or cohort certification.
    """
    text = json.dumps(payload)
    events = [{"event": "init", "init": {"model": producer["model"]}}]
    for step, lemma, *tool in lemmas:
        events.append({"event": "step_update", "step_update": {
            "conversation_id": "ENGINE", "state": "DONE", "step_index": step, "tool_name": "call_mcp_tool",
            "tool_info": {"parameters": {"ServerName": "sources", "ToolName": (tool or ["query_sum20"])[0],
                                         "Arguments": {"word": lemma}},
                          "output": "ENGINE source capture\u0085with Unicode separators"}}})
    events.append({"event": "result", "result": {"status": "SUCCESS", "response": text}})
    transcript = task_root / "logs" / (producer["task_id"] + ".stdout.log")
    transcript.write_text("\n".join(json.dumps(event, ensure_ascii=False) for event in events) + "\n")
    _task_record(task_root, producer, agent, text.encode(), sources_mcp_call_count=len(lemmas))
    result = task_root / (producer["task_id"] + ".result")
    return ({"path": str(transcript), "sha256": gold.sha(transcript.read_bytes())},
            {"path": str(result), "sha256": gold.sha(result.read_bytes())})


def _call(step):
    return {"conversation_id": "ENGINE", "step_index": step, "quote": "ENGINE", "span": [0, 6]}


def native_inspection(root, monkeypatch, rows, frozen, selection_sha256, input_sha256, *,
                      author_model="gpt-6.1-sol", producer_agent="agy", producer_model="gemini-4-neon-high",
                      author_id="engine-author", freezer_is_task=True, freezer_frozen=None,
                      freezer_finished_at=FREEZER_FINISHED_AT):
    """A complete AGY task-custody protocol over held-out packet rows for the real inspection adapter.

    Engine records only: no task approval, live authority or cohort certification.
    """
    from lu_machinery.review import record_cf_verdict as reviews

    task_root = _task_root(root, monkeypatch)
    author = {"task_id": author_id, "run_nonce": "b" * 32, "model": author_model,
              "family": reviews.resolve_author_family(author_model)}
    producer = {"task_id": "engine-producer", "run_nonce": "b" * 32, "model": producer_model,
                "family": reviews.resolve_author_family(producer_model)}
    record = root / "engine-freeze.txt"
    record.write_text("ENGINE-FREEZER gpt-6.1-sol")
    pin = {"path": str(record), "sha256": gold.sha(record.read_bytes())}
    # The freezer is a separate dispatched task (#13639 R4).
    freezer_task = {"task_id": "ENGINE-FREEZER", "run_nonce": "b" * 32, "model": "gpt-6.1-sol", "family": "openai"}
    freezer = {"identity": "ENGINE-FREEZER", "model": "gpt-6.1-sol", "task": freezer_task if freezer_is_task else None,
               "record": pin,
               "model_record": pin, "identity_span": [0, 14], "model_identity_span": [0, 14], "model_span": [15, 26]}
    scope = cert.digest({"frozen": frozen, "heldout": rows})
    judgments = {"schema_version": "a1-original50-judgments.v1", "scope_sha256": scope, "items": []}
    lemmas = []
    for index, row in enumerate(rows):
        item = {"card_id": row["card_id"], "card_version": row["card_version"]}
        for offset, facet in enumerate(("meaning", "stress")):
            step = index * 2 + offset
            item[facet] = {"verdict": "pass", "reason": "ENGINE_FIXTURE_NOT_HUMAN_APPROVAL", "findings": [],
                           "calls": [_call(step)]}
            lemmas.append((step, row["card"]["key_at_creation"]["spelling"]))
        judgments["items"].append(item)
    transcript, result = agy_review_task(task_root, producer, judgments, lemmas, agent=producer_agent)
    _task_record(task_root, author, "codex", b"ENGINE_FIXTURE_NOT_HUMAN_APPROVAL")
    # The freezer's retained result is its draw for this freeze (R4).
    draw = {"schema_version": "a1-heldout-freeze.v1", "frozen": freezer_frozen or frozen,
            "heldout_selection_sha256": selection_sha256, "heldout_input_sha256": input_sha256}
    _task_record(task_root, freezer_task, "codex", json.dumps(draw).encode(), finished_at=freezer_finished_at)
    return {"schema_version": "a1-original50-inspection.v1", "frozen": frozen,
            "selection_sha256": selection_sha256, "input_sha256": input_sha256, "scope_sha256": scope,
            "authors": [author], "freezer": freezer, "producer": producer,
            "transcript": transcript, "result": result}


# Two automated review seats from two families outside the fixture's author family (openai). The certifier
# proves only the AGY reader for google; the second family is a test stand-in for a not-yet-proven reader.
# The anthropic seat replays through AGY, so it names a Claude model the installed catalog gives an AGY wire ID.
# The release's Claude authority reviewer need not have one: AGY does not serve every Claude model.
_CLAUDE_REVIEWER = next(
    model
    for model, spec in load_model_catalog()["models"].items()
    if spec["family"] == "anthropic" and spec.get("routing_wire_ids", {}).get("agy")
)
SEATS = (("engine-seat-google", "gemini-4-neon-high"), ("engine-seat-anthropic", _CLAUDE_REVIEWER))


def full_review(root, monkeypatch, packet, frozen, *, seats=SEATS, verdicts=None, skip=None, forged=None,
                bind_frozen=None, stress_tools=("verify_stress", "query_sum20")):
    """Both seats' finished chunk tasks over the whole review population, and the receipt that names them.

    A seat is (task ID, model[, agent]). `verdicts` maps (seat index, card_id) to a reject field; `skip` drops
    one (seat index, card_id) item; `forged` gives that item's first check a quote its Sources call never returned.
    `bind_frozen` makes the chunks bind another freeze's population digest (a result reused across freezes); each
    stress check cites one call per `stress_tools`.
    """
    from lu_machinery.review import record_cf_verdict as reviews

    from scripts.atlas import word_card_human_audit as human

    task_root = _task_root(root, monkeypatch)
    bound = (human.population_digest(bind_frozen, packet["judgment_cards"]) if bind_frozen
             else packet["population_sha256"])
    rows = []
    for index, (task_id, model, *agent) in enumerate(seats):
        producer = {"task_id": task_id, "run_nonce": "c" * 32, "model": model,
                    "family": reviews.resolve_author_family(model)}
        items, lemmas = [], []
        for card in packet["judgment_cards"]:
            if skip == (index, card["card_id"]):
                continue
            checks = []
            for field in [*card["fields"], "stress"]:
                cited = []
                for tool in stress_tools if field == "stress" else ("query_sum20",):
                    lemmas.append((len(lemmas), card["card"]["key_at_creation"]["spelling"], tool))
                    cited.append(_call(len(lemmas) - 1))
                checks.append({"field": field, "calls": cited})
            if forged == (index, card["card_id"]):
                checks[0]["calls"][0]["quote"] = "FORGED"
            rejected = (verdicts or {}).get((index, card["card_id"]))
            items.append({"card_id": card["card_id"], "card_version": card["card_version"],
                          "verdict": "reject" if rejected else "accept", "field": rejected,
                          "reason": "ENGINE_FIXTURE_NOT_A_REVIEW", "checks": checks})
        payload = {"schema_version": "a1-full-review-judgments.v1",
                   "population_sha256": bound, "items": items}
        transcript, result = agy_review_task(task_root, producer, payload, lemmas, agent=(agent or ["agy"])[0])
        rows.append({"family": producer["family"],
                     "chunks": [{"producer": producer, "transcript": transcript, "result": result}]})
    return {"schema_version": "a1-full-review.v1", "frozen": frozen,
            "population_sha256": packet["population_sha256"], "seats": rows}


def a1_complete_data(root, selection, selection_ref, *, outcomes=None, universe=None, reconciler=None,
                     approver=None, drop=None):
    """An A1-scoped complete-data receipt over the selection words, replayable by gold.complete_data_a1.

    The accounting is the source-free 20-requirement fixture in the A1 scope: no legacy membership, SRC-LEGACY123
    wholly not applicable, and a lexical universe of exactly the selection's word IDs (or `universe`).
    """
    from scripts.projects.open_model_data import source_completeness_manifest as accounting
    from tests.projects.open_model_data.test_source_completeness_manifest import Fixture

    evidence = root / "a1-evidence"
    evidence.mkdir(exist_ok=True)
    source = Fixture(evidence)
    docs = source.docs
    legacy = docs["requirements"]["requirements"][-1]
    legacy["fields"] = [{"name": "value", "applicability": "not_applicable", "reason": "stays with #10512"}]
    ranges = docs["source_manifest"]["ranges"]
    docs["source_manifest"]["ranges"] = [row for row in ranges if row["requirement_id"] != "SRC-LEGACY123"]
    kept = {row["range_id"] for row in docs["source_manifest"]["ranges"]}
    docs["stage_evidence"]["records"] = [row for row in docs["stage_evidence"]["records"] if row["range_id"] in kept]
    # Our captured official СУМ-20 articles: one accounted SRC-SUM20 unit per covered headword, every stage complete.
    from tests.projects.open_model_data.test_source_completeness_manifest import STAGES

    covered = sorted({record["text"] for record in selection["records"] if record["word_id"] != drop
                      and (outcomes or {}).get(record["word_id"], "covered") == "covered"})
    sum20_index = next(i for i, row in enumerate(docs["source_manifest"]["ranges"])
                       if row["requirement_id"] == "SRC-SUM20")
    sum20 = docs["source_manifest"]["ranges"][sum20_index]
    sum20["units"] = [{"identity": {"key": text, "homonym": None, "sense": None, "path": [], "occurrence": 0},
                       "locator": f"fixture:sum20/{index}", "sha256": source.ref["sha256"]}
                      for index, text in enumerate(covered)]
    source.source_index(sum20_index)
    docs["stage_evidence"]["records"] = [row for row in docs["stage_evidence"]["records"]
                                         if row["range_id"] != sum20["range_id"]] + [
        {"range_id": sum20["range_id"], "identity": unit["identity"], "source_unit_sha256": unit["sha256"],
         "field": "value", "stage": stage, "state": "verified-complete", "reason": "literal structural fixture evidence",
         "evidence": [dict(source.ref)], "absence_evidence": None}
        for unit in sum20["units"] for stage in STAGES]
    unit = ranges[0]["units"][0]
    members = [{"member_id": word_id, "locator": "selection:" + word_id,
                "source_units": [{"range_id": ranges[0]["range_id"], "identity": unit["identity"]}]}
               for word_id in (universe or [row["word_id"] for row in selection["records"]])]
    index = {"schema_version": "membership-index.v1", "origin": "source_side", "members": members,
             "provenance": {"source_locator": "fixture:a1/selection", "source_snapshot": "fixture-source-version",
                            "consumer_version": "fixture-consumer-v1", "role": "lexical_universe"}}
    universe_doc = docs["lexical_universe"]
    universe_doc.update(members=members, index={**universe_doc["index"],
                                                "sha256": write(evidence / "a1-universe-index.json", index)["sha256"],
                                                "path": "a1-universe-index.json"})
    paths = {name: source.paths[name] for name in accounting.scope_inputs("a1")}
    requirements = write(paths["requirements"], docs["requirements"])["sha256"]
    docs["source_manifest"]["requirements_sha256"] = requirements
    manifest = write(paths["source_manifest"], docs["source_manifest"])["sha256"]
    for name in ("stage_evidence", "lexical_universe"):
        docs[name]["source_manifest_sha256"] = manifest
        write(paths[name], docs[name])
    outputs, receipt = accounting.account(paths, scope="a1")
    receipt.pop("_input_paths")
    directory = root / "a1-accounting"
    directory.mkdir(exist_ok=True)
    for name, raw in outputs.items():
        (directory / name).write_bytes(raw)
    refs = {name: {"path": str(path), "sha256": gold.sha(path.read_bytes())} for name, path in paths.items()}
    refs["accounting_receipt"] = write(directory / "manifest-receipt.json", receipt)
    lookup = write(root / "a1-sum20-lookup.json", {"fixture": "retained upstream response"})
    capture = {"path": str(source.raw), "sha256": source.ref["sha256"]}
    rows = []
    for record in selection["records"]:
        if record["word_id"] == drop:
            continue
        outcome = (outcomes or {}).get(record["word_id"], "covered")
        rows.append({"word_id": record["word_id"], "headword": record["text"], "outcome": outcome, "lookup": lookup,
                     "lookup_key": record["text"], "capture": capture if outcome == "covered" else None})
    refs["sum20_coverage"] = write(root / "a1-sum20-coverage.json", {
        "schema_version": "sum20-upstream-coverage.v1", "selection_sha256": selection_ref["sha256"], "rows": rows})
    opaque = write(root / "a1-independent-proof.txt", {"fixture": "external authority proof placeholder"})
    refs["complete_data_receipt"] = write(root / "a1-clearance.json", {
        "schema_version": "word-card-complete-data.a1.v1", "status": "COMPLETE_DATA_APPROVED", "scope": "A1 selection",
        "accounting_sha256": refs["accounting_receipt"]["sha256"],
        "lexical_universe_sha256": refs["lexical_universe"]["sha256"], "selection_sha256": selection_ref["sha256"],
        "sum20_coverage_sha256": refs["sum20_coverage"]["sha256"],
        "approved_by": approver or {"id": "claude-cto", "family": "anthropic"},
        "reconciled_by": reconciler or {"id": "a1-reconciler", "family": "reconciler-family"},
        "prerequisites": dict.fromkeys(("source_authority", "snapshot_boundary", "lexical_fidelity",
                                        "a1_reconciliation"), opaque)})
    return {"schema_version": "a1-selection-complete-data-replay.v1", "inputs": refs,
            "universe_count": len(selection["records"]),
            "roles": {"assembler": {"id": "a1-assembler", "family": "assembler-family"}}}


class SelectionFixture:
    """A synthetic A1 selection build behind fake load_inputs, build and verify_a1 seams.

    No real store is opened: the fake Sources store is an in-memory table and a fixed example text.
    """

    CARDS = 50

    def __init__(self, packet, monkeypatch):
        from scripts.atlas import word_card_assembly as assembly

        self.packet, self.authority, self.monkeypatch = packet, packet.authority, monkeypatch
        self.assembly = assembly
        self.base = self.authority.root / "selection-batch"
        self.base.mkdir()
        # Fault switches for the fake seams.
        self.consumed = {"reads": "synthetic consumed reads v1"}
        self.dropped, self.extra, self.verify_passes = set(), [], True
        # Cards whose only judgment is an English gloss chosen in the judgment batch (the #13650 regression class).
        self.gloss_only: set[str] = set()
        self.gloss_row = {"record_id": 1, "pos": "noun", "translations": json.dumps(["engine"])}
        self.sources = sqlite3.connect(":memory:")
        self.sources.row_factory = sqlite3.Row
        self.sources.execute("CREATE TABLE puls_cefr (id INTEGER PRIMARY KEY, word TEXT, level TEXT)")
        self.sources.execute("INSERT INTO puls_cefr VALUES (1, 'ENGINE', 'A1')")
        self.example = "ENGINE example sentence."
        ids = [f"wc_{index:012d}" for index in range(self.CARDS)]
        records = [{"status": "selected", "text": "ENGINE", "word_id": f"w{index}", "word_sha256": "0" * 64,
                    "entry": {"entry_id": index}, "pos": "noun", "card_id": card_id, "mapping": "fixture"}
                   for index, card_id in enumerate(ids)]
        records.append({"status": "held", "text": "HELD", "word_id": "w-held", "word_sha256": "1" * 64,
                        "reason": "synthetic_hold"})
        documents = {"selection": {"schema_version": assembly.A1_SELECTION_VERSION, "records": records},
                     "registry": {"schema_version": "1", "entries": []},
                     "judgments": assembly.empty_judgments(),
                     "suppressions": {"schema_version": "1", "entries": []}}
        self.refs = {name: write(self.base / f"{name}.json", value) for name, value in documents.items()}
        monkeypatch.setattr(assembly, "load_inputs", self.load_inputs)
        monkeypatch.setattr(assembly, "build", self.build)
        monkeypatch.setattr(assembly, "verify_a1", lambda _inputs, _result, _suppressions: {"passed": self.verify_passes})
        # Stand in a second reviewer family on the AGY reader; production proves only google (#13652 adds Codex).
        monkeypatch.setattr(cert, "PRODUCER_ROUTES", {"agy": frozenset({"google", "anthropic"})})
        self.builder_authors = [{"id": "builder-author", "family": "builder-family"}]
        self.steward = {"id": "claude-cto", "family": "anthropic"}
        result = self.replay()
        block = result["block"]["inputs"]
        self.lock = {name: block[category][name]["content_sha256"] for category, name in cert.SELECTION_BINDINGS}
        write(self.base / "lock.json", self.lock)
        write(self.base / "current-overlay.json", {"entries": []})
        bindings = self.authority.ledger["snapshot_bindings"]
        for category, name in cert.SELECTION_BINDINGS:
            bindings[category]["selection:fixture:" + name] = {"path": "selection-batch/lock.json", "json_keys": [name]}
        bindings["O"]["overlay"] = {"path": "selection-batch/current-overlay.json", "canonical_json": True}
        bindings["O"]["suppressions"] = {"path": "selection-batch/suppressions.json", "canonical_json": True}
        write(self.authority.ledger_path, self.authority.ledger)
        cards = [result["cards"][card_id] for card_id in sorted(result["cards"])]
        self.spec_path = self.base / "spec.json"
        self.spec = {
            "schema_version": cert.SELECTION_SPEC_VERSION, "batch": "fixture", "author": packet.spec["author"],
            "selection": self.refs, "stores": {name: name + ".db" for name in ("sources", "vesum", "grac")},
            **self.heldout(cards),
            "removal_snapshots": {"overlay": sha({"entries": []}), "suppressions": sha(documents["suppressions"])},
            "audit_selection": None, **dict.fromkeys(cert.SELECTION_PREREQUISITES),
        }
        self.freeze()

    def heldout(self, cards):
        """The freezer's pins: the held-out membership and exact versions of these 50 cards."""
        selection = {"selected": 50, "versions": {c["card_id"]: c["build"]["card_version"] for c in cards}}
        return {"heldout_selection": write(self.base / "heldout-selection.json", selection),
                "heldout_input": write(self.base / "heldout-input.json", {"selection": selection, "cards": cards})}

    def stale_heldout(self):
        """Pin a held-out input whose first card keeps its ID and version label but carries another body."""
        replayed = self.replay()["cards"]
        cards = [copy.deepcopy(replayed[card_id]) for card_id in sorted(replayed)]
        cards[0]["key_at_creation"]["spelling"] = "STALE"
        self.spec.update(self.heldout(cards))
        self.save()

    def load_inputs(self, manifest_path, registry_path, register_path, sources_db, vesum_db, atlas_db, stack,
                    scratch, heldout_manifest=None, *, grac_db=None, judgments_path=None, allow_a1=True):
        assert atlas_db is None and isinstance(scratch, Path) and not any(scratch.iterdir()) and allow_a1
        manifest = json.loads(Path(manifest_path).read_bytes())
        judgments = json.loads(Path(judgments_path).read_bytes())
        hashes = {"manifest": sha(manifest), "registry_file": sha({"effective": "registry"}),
                  "vesum_canonical": sha({"vesum": "canonical"}), "register_entries": sha({"register": "entries"})}
        sources = SimpleNamespace(
            sources=self.sources, example_span=self.example_span, slovnyk_rows=lambda _spelling: {"ukreng": []},
            entry_rows=lambda table, _spelling: [self.gloss_row] if table == "dmklinger_uk_en" else [])
        return SimpleNamespace(a1=True, manifest=manifest, judgments_sha256=sha(judgments),
                               judgments={(card_id, "english_gloss"): self.gloss_judgment(card_id)
                                          for card_id in self.gloss_only},
                               books_sha256=sha({}), hashes=hashes, records={}, sources=sources)

    def gloss_candidate(self, card_id):
        from scripts.atlas import word_card_foundation as foundation

        return self.assembly.candidate(card_id, "english_gloss", "dmklinger", "dmklinger_uk_en:1/translations/0",
                                       "engine", "dmklinger@sha256:" + foundation.digest(self.gloss_row)[:16])

    def gloss_judgment(self, card_id):
        """A committed `select` judgment for the card's one gloss candidate, as the judgment batch records it."""
        chosen = self.gloss_candidate(card_id)
        set_sha, evidence_sha = self.assembly.candidate_digests({chosen["candidate_id"]: chosen})
        return {"decision": "select", "choices": [{"candidate_id": chosen["candidate_id"], "expected_text": "engine"}],
                "candidate_set_sha256": set_sha, "evidence_sha256": evidence_sha}

    def example_span(self, locator):
        from scripts.atlas.word_card_sources import SourceAuthenticityError

        if not locator.startswith("textbooks:fixture:"):
            raise SourceAuthenticityError("Example locator does not resolve to its source row")
        return self.example

    def build(self, inputs, suppressions):
        consumed = sha(self.consumed)
        build_id = self.assembly.A1_ASSEMBLER_VERSION + "@sha256:" + sha({
            "manifest": inputs.hashes["manifest"], "judgments": inputs.judgments_sha256,
            "suppressions": sha(suppressions), "consumed": consumed})
        block = self.assembly.build_block(inputs, suppressions, build_id, consumed, 1)
        selected = {row["card_id"]: row["word_id"] for row in inputs.manifest["records"] if row["status"] == "selected"}
        ledger, cards = self.assembly.Ledger(), {}
        for card_id in [*(c for c in selected if c not in self.dropped), *self.extra]:
            card = self.card(card_id)
            card["build"] = {**copy.deepcopy(block),
                             "card_version": "cv_" + sha({k: v for k, v in card.items() if k != "build"})[:24]}
            cards[card_id] = card
            ledger.start(card_id, selected.get(card_id, "extra"))
        queue = {"schema_version": self.assembly.QUEUE_VERSION, "build_id": build_id, "items": [],
                 "coverage": {card_id: {"word_id": selected.get(card_id, "extra")} for card_id in sorted(cards)}}
        return {"cards": cards, "ledger": ledger, "build_id": build_id, "takedown": [], "block": block,
                "consumed": {}, "queue": queue}

    def card(self, card_id):
        card = copy.deepcopy(self.authority.card)
        card.pop("build")
        card["card_id"] = card_id
        card["key_at_creation"]["spelling"] = "ENGINE"
        common = {"subject": {"kind": "card", "id": card_id}, "snapshot_id": "fixture-v1",
                  "extraction_version": "fixture-v1", "extraction_confidence": "high",
                  "producer": {"kind": "source_extract", "name": "fixture"}, "review": {"status": "none"},
                  "licence_ref": {"register_source_id": "fixture", "register_version": 1}, "status": "active"}
        card["assertions"] = [
            {**common, "field": "cefr", "value": "A1", "value_norm": "A1", "source_id": "puls",
             "locator": "puls:puls_cefr:id:1"},
            {**common, "field": "examples", "value": self.example, "value_norm": self.example,
             "source_id": "textbooks", "locator": "textbooks:fixture:1:1 [text:0:24]"},
        ]
        if card_id in self.gloss_only:
            from scripts.atlas import word_card_sources as src

            chosen = self.gloss_candidate(card_id)
            card["assertions"][1] = {
                **common, "field": "english_gloss", "value": chosen["text"], "value_norm": src.norm_v1(chosen["text"]),
                "source_id": chosen["source_id"], "snapshot_id": chosen["snapshot_id"], "locator": chosen["locator"],
                "extraction_version": src.EXTRACTION[chosen["source_id"]]}
        for assertion in card["assertions"]:
            assertion["assertion_id"] = "wa_" + sha({**assertion, "card": card_id})[:24]
        return card

    def replay(self):
        scratch = self.base / "replay-scratch"
        scratch.mkdir(exist_ok=True)
        inputs = self.load_inputs(self.base / "selection.json", None, None, None, None, None, None, scratch,
                                  judgments_path=self.base / "judgments.json")
        return self.build(inputs, json.loads((self.base / "suppressions.json").read_bytes()))

    def freeze(self):
        """The author's freeze: pin the delivered build as the fake seams now produce it."""
        result = self.replay()
        cards, files = self.assembly.output_payload(result, {})
        files.pop("report.json")
        self.spec.update(build_id=result["build_id"], assembly_sha256=sha({"cards": cards, "files": files}))
        self.save()

    def save(self):
        authority = cert.CertificationAuthority()
        self.spec["frozen"] = {
            "implementation_sha256": authority.replay_implementation, "rules_sha256": authority.rules,
            "inputs_sha256": sha({"batch": self.spec["batch"], "author": self.spec["author"],
                                  "build_id": self.spec["build_id"], "assembly_sha256": self.spec["assembly_sha256"],
                                  "selection": {name: ref["sha256"] for name, ref in self.spec["selection"].items()},
                                  "removal_snapshots": self.spec["removal_snapshots"]})}
        self.spec_sha = write(self.spec_path, self.spec)["sha256"]

    def evaluate(self):
        return cert.evaluate_certification(self.spec_path, self.spec_sha, None, None)

    def admit(self, approved_for=(), receipt=None, inspection=None):
        """The steward's batch entry for the current spec, with this inspection's authors and freezer."""
        entry = {"status": "active", "record": "synthetic-steward", "lane": "fixture",
                 "approved_for": list(approved_for), "certification_receipt": receipt,
                 "prerequisites": {"frozen": self.spec["frozen"],
                                   **{name: self.spec[name] for name in cert.SELECTION_PREREQUISITES},
                                   "heldout_authors": inspection["authors"] if inspection else None,
                                   "heldout_freezer": inspection["freezer"] if inspection else None,
                                   "builder_authors": self.builder_authors, "steward": self.steward}}
        self.authority.ledger["approved_batches"] = {self.spec["build_id"]: entry}
        write(self.authority.ledger_path, self.authority.ledger)
        return entry

    def record(self, inspection):
        """Save the spec and admit it; returns the evaluation."""
        self.save()
        self.admit(inspection=inspection)
        return self.evaluate()

    def prerequisites(self, *, inspection=True, mechanics_by=None, review=None, owner=None, data=None,
                      **inspection_options):
        """Record every prerequisite as the steward would; returns the inspection (or None).

        `review` passes options to `full_review` (None for the default two seats, False for no receipt), `owner`
        overrides the owner-sample seed and `data` the A1 complete-data options.
        """
        packet = self.evaluate()["human_packet"]
        record = None
        if inspection:
            record = native_inspection(self.base, self.monkeypatch, packet["heldout"], self.spec["frozen"],
                                       self.spec["heldout_selection"]["sha256"], self.spec["heldout_input"]["sha256"],
                                       **inspection_options)
            self.spec["heldout_receipt"] = write(self.base / "heldout-inspection.json", record)
        if review is not False:
            self.spec["full_review_receipt"] = write(self.base / "full-review.json", full_review(
                self.base, self.monkeypatch, packet, self.spec["frozen"], **(review or {})))
        # The steward's seed record names the pinned full review it follows (no receipt: a placeholder digest).
        pinned = self.spec["full_review_receipt"]["sha256"] if review is not False else "0" * 64
        self.spec["audit_selection"] = {"frozen_at": "2026-12-03T00:00:00Z", "seed": "fixture-owner-seed",
                                        "seed_issued_at": "2026-12-03T12:00:00Z", "sample_size": 30,
                                        "full_review_sha256": pinned, **(owner or {})}
        packet = self.record(record)["human_packet"]
        sample = packet["owner_sample"]
        decided = sample["card_ids"] if sample else [row["card_id"] for row in packet["judgment_cards"]]
        self.spec["human_audit"] = write(self.base / "audit.json", {
            "packet_sha256": sha(packet), "reviewer_record": "synthetic-only",
            "decisions": [{"card_id": card_id, "verdict": "accept", "field": None,
                           "reason": "Synthetic audit of a source-free fixture."} for card_id in decided]})
        replayed = self.replay()["cards"]
        cards = [replayed[card_id] for card_id in sorted(replayed)]
        self.spec["mechanics_receipt"] = write(self.base / "mechanics.json", {
            **self.packet.mechanics, "frozen": self.spec["frozen"], "cards_sha256": sha(cards),
            "accepted_by": mechanics_by or self.packet.mechanics["accepted_by"]})
        selection = json.loads((self.base / "selection.json").read_bytes())
        self.spec["complete_data_receipt"] = write(self.base / "data.json", a1_complete_data(
            self.base, selection, self.refs["selection"], **(data or {})))
        self.save()
        self.admit(inspection=record)
        return record

    def certify(self):
        """Every prerequisite admitted and the CERTIFIED receipt recorded for dataset export."""
        inspection = self.prerequisites()
        result = self.evaluate()
        assert result["status"] == "CERTIFIED", result["holds"]
        receipt = write(self.base / "receipt.json", result)
        self.admit(approved_for=["dataset"], receipt=receipt, inspection=inspection)
        return result
