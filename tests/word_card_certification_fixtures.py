"""Temporary synthetic authority. Never writes to repository review evidence."""

import copy
import hashlib
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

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
                  "frozen": frozen, "build_id": "a1-selection-assembly.v1@sha256:" + "a" * 64, "case_count": 1,
                  "selection_count": 1, "held_count": 0, "human_packet": None, "heldout_refusal": None,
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


def native_inspection(root, monkeypatch, rows, frozen, selection_sha256, input_sha256, *,
                      author_model="gpt-6.1-sol", producer_agent="agy", producer_model="gemini-4-neon-high",
                      author_id="engine-author"):
    """A complete AGY task-custody protocol over held-out packet rows for the real inspection adapter.

    Engine records only: no task approval, live authority or cohort certification.
    """
    from lu_machinery.review import record_cf_verdict as reviews

    primary = root / "engine-primary"
    task_root = primary / "batch_state/tasks"
    (task_root / "logs").mkdir(parents=True)
    monkeypatch.setattr(reviews, "_review_repository_root", lambda *_args: primary)
    author = {"task_id": author_id, "run_nonce": "b" * 32, "model": author_model,
              "family": reviews.resolve_author_family(author_model)}
    producer = {"task_id": "ENGINE-PRODUCER", "run_nonce": "b" * 32, "model": producer_model,
                "family": reviews.resolve_author_family(producer_model)}
    record = root / "engine-freeze.txt"
    record.write_text("ENGINE-FREEZER gpt-6.1-sol")
    pin = {"path": str(record), "sha256": gold.sha(record.read_bytes())}
    freezer = {"identity": "ENGINE-FREEZER", "model": "gpt-6.1-sol", "task": None, "record": pin, "model_record": pin,
               "identity_span": [0, 14], "model_identity_span": [0, 14], "model_span": [15, 26]}
    scope = cert.digest({"frozen": frozen, "heldout": rows})
    judgments = {"schema_version": "a1-original50-judgments.v1", "scope_sha256": scope, "items": []}
    events = [{"event": "init", "init": {"model": producer["model"]}}]
    for index, row in enumerate(rows):
        lemma = row["card"]["key_at_creation"]["spelling"]
        item = {"card_id": row["card_id"], "card_version": row["card_version"]}
        for offset, facet in enumerate(("meaning", "stress")):
            step = index * 2 + offset
            item[facet] = {"verdict": "pass", "reason": "ENGINE_FIXTURE_NOT_HUMAN_APPROVAL", "findings": [],
                           "calls": [{"conversation_id": "ENGINE", "step_index": step, "quote": "ENGINE",
                                      "span": [0, 6]}]}
            events.append({"event": "step_update", "step_update": {
                "conversation_id": "ENGINE", "state": "DONE", "step_index": step, "tool_name": "call_mcp_tool",
                "tool_info": {"parameters": {"ServerName": "sources", "ToolName": "query_sum20",
                                             "Arguments": {"word": lemma}},
                              "output": "ENGINE source capture\u0085with Unicode separators"}}})
        judgments["items"].append(item)
    text = json.dumps(judgments)
    events.append({"event": "result", "result": {"status": "SUCCESS", "response": text}})
    transcript = task_root / "logs" / (producer["task_id"] + ".stdout.log")
    transcript.write_text("\n".join(json.dumps(event, ensure_ascii=False) for event in events) + "\n")
    task = {"status": "done", "review_branch": "engine-control", "repository": "learn-ukrainian/learn-ukrainian.github.io",
            "resolved_model_known": True, "returncode": 0, "error": None, "review_profile": "ukrainian",
            "sources_mcp_call_count": 2 * len(rows)}
    for actor, agent, output in ((author, "codex", b"ENGINE_FIXTURE_NOT_HUMAN_APPROVAL"),
                                 (producer, producer_agent, text.encode())):
        (task_root / (actor["task_id"] + ".result")).write_bytes(output)
        (task_root / (actor["task_id"] + ".json")).write_text(json.dumps({
            **task, "agent": agent, "run_nonce": actor["run_nonce"], "model": actor["model"],
            "resolved_model": actor["model"], "result_sha256": gold.sha(output),
            "resolved_model_source": f"{agent}-stream-json"}))
    result = task_root / (producer["task_id"] + ".result")
    return {"schema_version": "a1-original50-inspection.v1", "frozen": frozen,
            "selection_sha256": selection_sha256, "input_sha256": input_sha256, "scope_sha256": scope,
            "authors": [author], "freezer": freezer, "producer": producer,
            "transcript": {"path": str(transcript), "sha256": gold.sha(transcript.read_bytes())},
            "result": {"path": str(result), "sha256": gold.sha(result.read_bytes())}}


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
        heldout_selection = {"selected": 50, "versions": {c["card_id"]: c["build"]["card_version"] for c in cards}}
        self.spec_path = self.base / "spec.json"
        self.spec = {
            "schema_version": cert.SELECTION_SPEC_VERSION, "batch": "fixture", "author": packet.spec["author"],
            "selection": self.refs, "stores": {name: name + ".db" for name in ("sources", "vesum", "grac")},
            "heldout_selection": write(self.base / "heldout-selection.json", heldout_selection),
            "heldout_input": write(self.base / "heldout-input.json", {"selection": heldout_selection, "cards": cards}),
            "removal_snapshots": {"overlay": sha({"entries": []}), "suppressions": sha(documents["suppressions"])},
            "audit_selection": None, **dict.fromkeys(cert.SELECTION_PREREQUISITES),
        }
        self.freeze()

    def load_inputs(self, manifest_path, registry_path, register_path, sources_db, vesum_db, atlas_db, stack,
                    scratch, heldout_manifest=None, *, grac_db=None, judgments_path=None, allow_a1=True):
        assert atlas_db is None and isinstance(scratch, Path) and not any(scratch.iterdir()) and allow_a1
        manifest = json.loads(Path(manifest_path).read_bytes())
        judgments = json.loads(Path(judgments_path).read_bytes())
        hashes = {"manifest": sha(manifest), "registry_file": sha({"effective": "registry"}),
                  "vesum_canonical": sha({"vesum": "canonical"}), "register_entries": sha({"register": "entries"})}
        return SimpleNamespace(a1=True, manifest=manifest, judgments={}, judgments_sha256=sha(judgments),
                               books_sha256=sha({}), hashes=hashes, records={},
                               sources=SimpleNamespace(sources=self.sources, example_span=self.example_span))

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
                                   "heldout_freezer": inspection["freezer"] if inspection else None}}
        self.authority.ledger["approved_batches"] = {self.spec["build_id"]: entry}
        write(self.authority.ledger_path, self.authority.ledger)
        return entry

    def prerequisites(self, *, inspection=True, mechanics_by=None, **inspection_options):
        """Record every prerequisite as the steward would; returns the inspection (or None)."""
        held = self.evaluate()
        packet = held["human_packet"]
        record = None
        if inspection:
            record = native_inspection(self.base, self.monkeypatch, packet["heldout"], self.spec["frozen"],
                                       self.spec["heldout_selection"]["sha256"], self.spec["heldout_input"]["sha256"],
                                       **inspection_options)
            self.spec["heldout_receipt"] = write(self.base / "heldout-inspection.json", record)
        self.spec["human_audit"] = write(self.base / "audit.json", {
            "packet_sha256": sha(packet), "reviewer_record": "synthetic-only",
            "decisions": [{"card_id": row["card_id"], "verdict": "accept", "field": None,
                           "reason": "Synthetic audit of a source-free fixture."} for row in packet["judgment_cards"]]})
        replayed = self.replay()["cards"]
        cards = [replayed[card_id] for card_id in sorted(replayed)]
        self.spec["mechanics_receipt"] = write(self.base / "mechanics.json", {
            **self.packet.mechanics, "frozen": self.spec["frozen"], "cards_sha256": sha(cards),
            "accepted_by": mechanics_by or self.packet.mechanics["accepted_by"]})
        self.spec["complete_data_receipt"] = write(self.base / "data.json", {
            "schema_version": "a1-complete-data-replay.v1",
            **{key: self.packet.gold.spec[key] for key in ("inputs", "candidate_entry_count", "universe_count")},
            "roles": {"assembler": self.packet.gold.spec["roles"]["assembler"]}})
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
