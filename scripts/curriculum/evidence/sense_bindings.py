"""Sense binding integrity: book meanings, formula rows and reviewed spans."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from lu_machinery.common.jsonl import jsonl_lines as split_jsonl_lines
from lu_machinery.review.model_catalog import load_model_catalog, resolve_catalog_model_id

from scripts.curriculum.validate import a1_reference
from scripts.review.receipts import ledger

from . import formulas, lock, publication, sources
from . import reference_sense_v1 as matcher

ROOT = Path(__file__).resolve().parents[3]
INVENTORY = "registry/lexicon/source-inventory/ohoiko-oho-a1-reference.yaml"
BINDINGS = "_sense_bindings.yaml"
# Anna Ohoiko's A1 dictionary chooses the English after the request note and ULIF (operator, 2026-10-03).
BOOK_METHOD = sources.REFERENCE_SOURCE
# What CI cannot check for each binding method: the book meaning needs the extracted meanings
# file, which stays outside Git; a reviewed span needs its review dispatch in the task store.
LOCAL_PROOF_METHODS = {
    matcher.METHOD: "book_meaning",
    BOOK_METHOD: "book_meaning",
    "reviewed.v1": "review_provenance",
}
CI_NOTICE = "unverifiable in CI (book meanings file or review dispatch required)"
# The meanings extracted from the owner's copy of the book (scripts.ingest.build_ohoiko_a1_reference),
# in the product checkout's data folder; outside Git.
MEANINGS_FILE = "data/references/ohoiko-oho-a1-meanings.jsonl"
# The registry/sources/owned-rights.yaml record whose author and title credit a book binding.
CREDIT_SOURCE = "owned-oho-a1-workbook"


def local_proof(binding: dict) -> str | None:
    """What CI cannot check for this binding; a formula needs the book only when the book chose it."""
    if binding.get("method") == formulas.METHOD:
        return "book_meaning" if "meaning" in binding else None
    return LOCAL_PROOF_METHODS.get(binding.get("method"))


def meanings_path(explicit: Path | None = None) -> Path:
    """The extracted book meanings: ``explicit``, else this checkout's file, else the main checkout's."""
    if explicit is not None:
        return Path(explicit)
    path = ROOT / MEANINGS_FILE
    if path.is_file():
        return path
    from lu_machinery.guardrails.worktree_containment import resolve_main_root

    return resolve_main_root(ROOT) / MEANINGS_FILE


@lru_cache(maxsize=1)
def credit() -> str:
    """The book's author and title, as the owned-rights registry records them."""
    entry = publication.load_owned_rights()[CREDIT_SOURCE]
    return f"{entry['author']}, {entry['title']}"


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def public_entries(path: Path) -> list[dict]:
    """Disambiguate repeated page locators by their public inventory row position."""
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    rows = [row for source in payload["sources"] for row in source["headwords"]]
    return [{**row, "locator": f"{row['locator']}#{index + 1}"} for index, row in enumerate(rows)]


def reference_meanings(path: Path, inventory: list[dict]) -> dict[str, dict]:
    """The extracted book meanings by locator; total, unique, inventory-bound coverage is required."""
    if not path.is_file():
        raise ValueError("reference_meanings_missing")
    values = [json.loads(line) for line in split_jsonl_lines(path.read_text(encoding="utf-8")) if line.strip()]
    by_locator = {row["locator"]: row for row in values}
    if len(by_locator) != len(values) or set(by_locator) != {row["locator"] for row in inventory}:
        raise ValueError("reference_meanings_coverage_invalid")
    for row in inventory:
        entry = by_locator[row["locator"]]
        if (
            entry.get("inventory_label", entry.get("printed_label")) != row["stressed"]
            or not isinstance(entry.get("meaning"), str)
            or not entry["meaning"].strip()
        ):
            raise ValueError("reference_meanings_entry_invalid")
    return by_locator


def load(path: Path, level: str) -> dict[str, dict]:
    if not path.exists():
        return {}
    lock.require(path)
    payload = yaml.safe_load(path.read_text())
    schema = json.loads((ROOT / "schemas/evidence-sense-bindings-v1.schema.json").read_text())
    if list(Draft202012Validator(schema).iter_errors(payload)) or payload["level"] != level:
        raise ValueError("sense_bindings_invalid")
    entries = payload["bindings"]
    if len({entry["word"] for entry in entries}) != len(entries):
        raise ValueError("sense_bindings_duplicate")
    return {entry["word"]: entry for entry in entries}


def write(path: Path, level: str, entries: dict[str, dict]) -> str:
    return lock.write(
        path,
        lock.yaml_bytes(
            {
                "bindings_schema": 1,
                "level": level,
                "matcher": matcher.VERSION,
                "bindings": [entries[k] for k in sorted(entries)],
            }
        ),
    )


@dataclass
class Context:
    level: str
    entries: dict[str, dict]
    inventory: list[dict]
    invalid: bool = False
    evidence_dir: Path | None = None
    repo_root: Path | None = None

    @classmethod
    def read(
        cls, level: str, evidence_dir: Path, inventory_path: Path | None = None, *, repo_root: Path | None = None
    ) -> Context:
        inventory = public_entries(inventory_path or a1_reference.INVENTORY_PATH) if level == "a1" else []
        try:
            entries = load(evidence_dir / BINDINGS, level)
        except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
            return cls(level, {}, inventory, True, evidence_dir, repo_root)
        return cls(level, entries, inventory, evidence_dir=evidence_dir, repo_root=repo_root)

    def members(self, word: dict) -> list[dict]:
        if word.get("kind") == "formula":
            return []
        return [
            r
            for r in self.inventory
            if a1_reference.normalize(word["lemma"])
            in {a1_reference.normalize(v) for v in (r["lemma"], *r.get("variants", []))}
        ]

    def labelled(self, word: dict) -> list[dict]:
        """POS-compatible entries whose printed headword, stress and terminal punctuation removed, is the lemma."""
        return [
            r
            for r in self.inventory
            if printed_headword(r["stressed"]) == word["lemma"] and compatible_pos(r["pos"], word["pos"])
        ]

    def select(
        self, word: dict, rows: list[dict], payload: dict | None, *, api: sources.Sources | None = None, **kwargs
    ) -> sources.GlossSelection:
        """An exact or reviewed binding wins; Anna's dictionary follows the note and ULIF; else the plain first meaning.

        A formula takes only its own ``formula_row.v1`` binding.
        """
        binding = self.entries.get(word["id"])
        if word.get("kind") == "formula":
            if self.invalid:
                return sources.GlossSelection(reason="formula_binding_invalid")
            if not binding:
                return sources.GlossSelection(reason="formula_binding_missing")
            if (
                binding.get("method") != formulas.METHOD
                or binding.get("word") != word["id"]
                or word.get("definition_sha256") != formulas.definition_digest(word)
                or binding.get("definition_sha256") != word.get("definition_sha256")
            ):
                return sources.GlossSelection(reason="formula_binding_invalid")
            basis = {"method": formulas.METHOD, "binding": f"{BINDINGS}#{word['id']}"}
            if "attestation" in binding:
                receipt = binding["attestation"]
                if api is None or binding.get("receipt_sha256") != digest(receipt):
                    return sources.GlossSelection(reason=formulas.ATTESTATION_INVALID)
                try:
                    ref = formulas.attestation_ref(word, receipt, api, self.level, self.evidence_dir, self.repo_root)
                except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, yaml.YAMLError):
                    return sources.GlossSelection(reason=formulas.ATTESTATION_INVALID)
                return sources.GlossSelection(
                    ref["span"],
                    ref["evidence_id"].partition(":")[0],
                    {**ref, "receipt_sha256": binding["receipt_sha256"]},
                    basis=basis,
                )
            pool = candidate_list(word, rows)
            selected = next((c for c in pool if all(c[k] == binding.get(k) for k in matcher.REF_FIELDS)), None)
            reference_valid = "meaning" not in binding or (
                binding.get("inventory") == INVENTORY
                and binding.get("credit") == credit()
                and binding.get("locator")
                in {
                    r["locator"]
                    for r in self.inventory
                    if any(
                        formulas.printed_headword(v) == formulas.printed_headword(word["text"])
                        for v in (r["lemma"], r.get("stressed", ""), *r.get("variants", []))
                    )
                }
            )
            if not reference_valid or selected is None or binding.get("candidates_sha256") != digest(pool):
                return sources.GlossSelection(reason="formula_binding_invalid")
            return sources.GlossSelection(
                binding["span"],
                "dmklinger_uk_en",
                {k: binding[k] for k in matcher.REF_FIELDS},
                basis=basis,
            )
        if self.invalid:
            return sources.GlossSelection(reason="reference_binding_invalid")
        if binding and binding["method"] == BOOK_METHOD:
            if (
                binding["inventory"] != INVENTORY
                or binding["credit"] != credit()
                or binding["locator"] not in {r["locator"] for r in self.labelled(word)}
            ):
                return sources.GlossSelection(reason="reference_binding_invalid")
            selection = sources.select_gloss(word, rows, payload, reference=binding, **kwargs)
            if not selection.by_reference:
                return selection
            basis = {"method": BOOK_METHOD, "binding": f"{BINDINGS}#{word['id']}", "locator": binding["locator"]}
            return replace(selection, basis=basis)
        if binding:
            if binding["method"] == formulas.METHOD:
                return sources.GlossSelection(reason="reference_binding_invalid")
            candidates = matcher.candidates(word, rows, pronoun_entry=kwargs.get("pronoun_entry"))
            selected = next(
                (c for c in candidates if all(c[k] == binding.get(k) for k in matcher.REF_FIELDS)),
                None,
            )
            if binding["method"] == matcher.METHOD and (
                binding["inventory"] != INVENTORY
                or binding["credit"] != credit()
                or binding["locator"] not in {r["locator"] for r in self.members(word)}
            ):
                selected = None
            if selected is None:
                return sources.GlossSelection(reason="reference_binding_invalid")
            return sources.GlossSelection(
                binding["span"],
                "dmklinger_uk_en",
                {k: binding[k] for k in matcher.REF_FIELDS},
                basis={"method": binding["method"], "binding": f"{BINDINGS}#{word['id']}"},
            )
        if word.get("gloss_basis"):
            return sources.GlossSelection(reason="reference_binding_invalid")
        return sources.select_gloss(word, rows, payload, **kwargs)


def printed_headword(label: str) -> str:
    """A printed dictionary label as a lemma: stress marks and terminal punctuation removed."""
    return sources.unstressed_headword(label).strip().rstrip(".,;:!?…").strip()


def book_choice(
    word: dict, rows: list[dict], payload: dict | None, meanings: list[str], *, pronoun_entry: bool | None = None
) -> tuple[dict, int] | None:
    """Anna Ohoiko's A1 dictionary chooses the English for a word it prints.

    The first open-dictionary learner candidate (inside a ULIF-pinned row
    when ULIF decides the homonym) equal to one of her meanings, compared as
    ``reference_sense_v1`` normalises, is the gloss. If none equals and ULIF
    pinned no row, her first meaning's head is the gloss when it is a learner
    gloss (verbs with ``to``). Returns the choice and the index of the meaning
    that made it, or ``None``: the plain first meaning.
    """
    pos = word["pos"]
    pool, ulif_pinned = sources.reference_pool(word, rows, payload, pronoun_entry=pronoun_entry)
    keys = [set(matcher.atoms(meaning, pos)) for meaning in meanings]
    for candidate in pool:
        key = matcher.normalize(candidate["head"], pos)
        index = next((i for i, atoms in enumerate(keys) if key in atoms), None)
        if index is not None:
            return {"gloss": candidate["span"], "match": "dictionary"}, index
    if ulif_pinned or not meanings:
        return None
    group = matcher.classify(meanings[0])
    heads = () if group.reason else matcher.source_atoms(group.head)
    if not heads:
        return None
    head = sources._gloss_head(heads[0])
    gloss = "to " + head.removeprefix("to ") if pos == "verb" else head
    return ({"gloss": gloss, "match": "book"}, 0) if sources.is_learner_gloss(gloss) else None


def compatible_pos(book_pos: str, pos: str) -> bool:
    """Her noun, verb and adjective labels bind a POS; adverb or unlabelled entries cover the closed classes."""
    open_class = {"noun", "verb", "adj"}
    return book_pos == pos or book_pos == "unlabelled" or (book_pos not in open_class and pos not in open_class)


def book_reference(entry: dict) -> dict:
    """Where a binding's English comes from: the book entry's page locator, its meaning and the credit."""
    return {"inventory": INVENTORY, "locator": entry["locator"], "meaning": entry["meaning"], "credit": credit()}


def book_word_binding(
    word: dict, context: Context, book: dict, rows: list[dict], payload: dict | None
) -> tuple[dict | None, dict]:
    """The ``ohoiko_reference`` binding ``sense-select`` writes for one lexical word, and its decision.

    Members are the entries whose printed label (as extracted) and inventory headword are both
    the lemma; ``book_choice`` picks the English from their meanings.
    """
    members = [
        m for m in context.labelled(word) if printed_headword(book[m["locator"]]["printed_label"]) == word["lemma"]
    ]
    if not members:
        return None, {"word": word["id"], "reason": "reference_non_member"}
    result = book_choice(word, rows, payload, [book[m["locator"]]["meaning"] for m in members])
    if result is None:
        return None, {"word": word["id"], "reason": "reference_no_gloss"}
    choice, index = result
    entry = book[members[index]["locator"]]
    decision = {"word": word["id"], "match": choice["match"], "locator": entry["locator"]}
    return book_binding(word, choice, entry), decision


def book_binding(word: dict, choice: dict, entry: dict) -> dict:
    return {"word": word["id"], "method": BOOK_METHOD, **choice, **book_reference(entry)}


def reference_binding(word: dict, ref: dict, entry: dict) -> dict:
    return {"word": word["id"], "method": matcher.METHOD, **ref, **book_reference(entry)}


def candidate_list(word: dict, rows: list[dict]) -> list[dict]:
    """Reviewable public values only; their digest is the review's exact subject."""
    return [
        {
            **{k: c[k] for k in matcher.REF_FIELDS},
            "labels": list(c["labels"]),
            "definitions": list(c["definitions"]),
            **({"headword": c["headword"]} if word.get("kind") == "formula" else {}),
        }
        for c in matcher.candidates(word, rows)
    ]


def formula_binding(word: dict, pool: list[dict], chosen: dict) -> dict:
    """Pin only an eligible printed candidate; no formula review dispatch required."""
    if chosen not in pool or word.get("definition_sha256") != formulas.definition_digest(word):
        raise ValueError("formula_binding_invalid")
    return {
        "word": word["id"],
        "method": formulas.METHOD,
        "definition_sha256": word["definition_sha256"],
        "candidates_sha256": digest(pool),
        **{k: chosen[k] for k in matcher.REF_FIELDS},
    }


def choose_formula(
    word: dict, pool: list[dict], inventory: list[dict], book: dict | None = None
) -> tuple[dict | None, dict]:
    """The book meaning selects the dictionary wording, then the request note, then source order."""
    if not pool:
        return None, {"word": word["id"], "reason": "formula_binding_missing"}
    names = {formulas.printed_headword(word["text"])}
    for member in inventory:
        if not any(
            formulas.printed_headword(v) in names
            for v in (member["lemma"], member.get("stressed", ""), *member.get("variants", []))
        ):
            continue
        reference = (book or {}).get(member["locator"])
        if reference is None:
            continue
        group = matcher.classify(reference["meaning"])
        if group.reason:
            continue
        meanings = {
            matcher.normalize(a, "formula")
            for part in re.split(r"[!?]+(?:\s+|$)", group.head)
            for a in matcher.source_atoms(part)
        }
        chosen = next((c for c in pool if matcher.normalize(c["span"], "formula") in meanings), None)
        if chosen is not None:
            return chosen, {"word": word["id"], "reason": "formula_reference_match", "locator": member["locator"]}
    note = word.get("note", "")
    group = matcher.classify(note)
    meanings = (
        {matcher.normalize(a, "formula") for a in matcher.source_atoms(group.head)} if not group.reason else set()
    )
    chosen = next((c for c in pool if matcher.normalize(c["span"], "formula") in meanings), None)
    return (
        (chosen, {"word": word["id"], "reason": "formula_note_match"})
        if chosen
        else (pool[0], {"word": word["id"], "reason": "formula_first_meaning"})
    )


def auto_formula_binding(
    word: dict, rows: list[dict], inventory: list[dict], book: dict | None = None
) -> tuple[dict | None, dict]:
    pool = candidate_list(word, rows)
    chosen, decision = choose_formula(word, pool, inventory, book)
    if chosen is None:
        if rows:
            raise ValueError("formula_gloss_ineligible")
        return None, decision
    binding = formula_binding(word, pool, chosen)
    if decision["reason"] == "formula_reference_match":
        binding.update(book_reference(book[decision["locator"]]))
    return binding, {**decision, **{k: chosen[k] for k in ("id", "span_index", "atom_index")}}


def rows_for(word: dict, api: sources.Sources) -> list[dict]:
    if word.get("kind") == "formula":
        return api.formula_rows(word).raw
    return api.gloss_rows([(word["lemma"], word["pos"])]).raw.get((word["lemma"], word["pos"]), [])


def reviewed_binding(
    word: dict,
    pool: list[dict],
    row_id: int,
    span_index: int,
    task_id: str,
    tasks_dir: Path,
    author_model: str | None = None,
    *,
    atom_index: int = 0,
) -> dict:
    """Derive reviewer identity from a sealed terminal dispatch and MCP ledger."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", task_id):
        raise ValueError("review_task_invalid")
    task = json.loads((tasks_dir / f"{task_id}.json").read_text())
    if task.get("task_id") != task_id or task.get("status") != "done" or task.get("review_profile") != "ukrainian":
        raise ValueError("review_not_done_or_unrelated")
    if task.get("agent") == "cursor" and not task.get("resolved_model_known"):
        raise ValueError("review_identity_unknown")
    recorded_author = task.get("review_author_model")
    if not recorded_author or (author_model is not None and recorded_author != author_model):
        raise ValueError("review_author_identity_invalid")
    if task.get("effort") != "high":
        raise ValueError("review_effort_invalid")
    catalog = load_model_catalog()
    model = task.get("resolved_model") if task.get("resolved_model_known") else task.get("model")
    model_id = resolve_catalog_model_id(model, catalog)
    author_id = resolve_catalog_model_id(recorded_author, catalog)
    if not model_id or not author_id:
        raise ValueError("review_identity_unknown")
    seat, author = catalog["models"][model_id], catalog["models"][author_id]
    if (
        seat["family"] == author["family"]
        or seat["family"] not in {"openai", "anthropic", "google"}
        or seat["lifecycle"] not in {"active", "fallback"}
        or "ukrainian_review" not in seat["roles"]
    ):
        raise ValueError("review_family_invalid")
    transport = {"claude": "native_claude", "codex": "native_codex", "agy": "agy", "cursor": "cursor"}.get(
        task.get("agent")
    )
    if transport not in seat["transports"]:
        raise ValueError("review_harness_invalid")
    result = Path(task["result_file"]).read_bytes()
    if hashlib.sha256(result).hexdigest() != task.get("result_sha256"):
        raise ValueError("review_result_changed")
    verdict = json.loads(result)
    chosen = next(
        (c for c in pool if c["id"] == row_id and c["span_index"] == span_index and c["atom_index"] == atom_index), None
    )
    subject = {"word": word["id"], "candidates_sha256": digest(pool), **(chosen or {})}
    if chosen is None or verdict.get("verdict") != "APPROVE" or verdict.get("subject") != subject:
        raise ValueError("review_subject_stale_or_unapproved")
    attempt = task.get("review_attempt") or {}
    if not all(attempt.get(k) for k in ("review_id", "attempt_id", "manifest_sha256")):
        raise ValueError("review_sources_unproven")
    # Existing append-only ledger verifies its sidecar; result assertions alone
    # cannot establish a sources call or bind it to this review attempt.
    receipt_path = tasks_dir.parent / "review-receipts" / attempt["review_id"] / f"{attempt['attempt_id']}.jsonl"
    if not all(re.fullmatch(r"[a-zA-Z0-9_-]+", attempt[k]) for k in ("review_id", "attempt_id")) or not re.fullmatch(
        r"[0-9a-f]{64}", attempt["manifest_sha256"]
    ):
        raise ValueError("review_sources_unproven")
    _check_lexical_packet(task, word, pool)
    try:
        receipts = ledger.records(receipt_path)
    except (OSError, ValueError, ledger.LedgerError) as exc:
        raise ValueError("review_sources_unproven") from exc

    def proves_call(receipt: dict, tool: str) -> bool:
        arguments = receipt.get("arguments", {})
        queried = (
            arguments.get("words", [])
            if tool == "verify_words"
            else [arguments.get("query" if tool == "query_cefr_level" else "word")]
        )
        return (
            receipt.get("review_id") == attempt["review_id"]
            and receipt.get("attempt_id") == attempt["attempt_id"]
            and receipt.get("manifest_sha256") == attempt["manifest_sha256"]
            and receipt.get("tool") == tool
            and receipt.get("status") == "ok"
            and receipt.get("outcome_facts", {}).get("status") != "error"
            and not receipt.get("outcome_facts", {}).get("unavailable", True)
            and word["lemma"] in queried
        )

    if not all(
        any(proves_call(r, tool) for r in receipts)
        for tool in ("verify_words", "query_cefr_level", "check_russian_shadow")
    ):
        raise ValueError("review_sources_unproven")
    _check_lexical_prompt(task, attempt, word, pool)
    finished = task.get("finished_at", "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}T", finished):
        raise ValueError("review_date_invalid")
    return {
        "word": word["id"],
        "method": "reviewed.v1",
        **{k: chosen[k] for k in matcher.REF_FIELDS},
        "reviewer": {
            "task_id": task_id,
            "model": model,
            "author_model": recorded_author,
            "family": seat["family"],
            "harness": task.get("harness") or task["agent"],
            "date": finished[:10],
            "candidates_sha256": digest(pool),
            "result_sha256": task["result_sha256"],
        },
    }


def _check_lexical_packet(task: dict, word: dict, pool: list[dict]) -> None:
    """Refuse a candidate packet that is not the word under review, before the sources proof.

    The sources proof also compares the lemma, so this check has to run first. A caller that
    asks about a different lemma otherwise looks like a missing ledger.
    """
    from scripts.review.prompts.render import ManifestReader, RenderError

    try:
        manifest_path = Path(task["options"]["review_attempt"])
        manifest = yaml.safe_load(manifest_path.read_bytes())
        if manifest.get("kind") != "lexical" or manifest.get("word") != word["id"]:
            raise ValueError("review_prompt_unproven")
        packet = ManifestReader(manifest, Path(task["review_contract"]["input_root"])).pin_json("inputs.candidates")
        if packet != {
            "word": word["id"], "lemma": word["lemma"], "pos": word["pos"],
            "candidates_sha256": digest(pool), "candidates": pool,
        }:
            raise ValueError("review_subject_stale_or_unapproved")
    except (
        OSError, KeyError, TypeError, AttributeError, json.JSONDecodeError, yaml.YAMLError,
        UnicodeError, RenderError,
    ) as exc:
        raise ValueError("review_prompt_unproven") from exc


def _check_lexical_prompt(task: dict, attempt: dict, word: dict, pool: list[dict]) -> None:
    """Bind the consumer to the admitted lexical render, not just a result's assertions."""
    from lu_machinery.review.render_contract import ReviewContractError, recorded_core_context

    from scripts.review.prompts.render import ManifestReader, RenderError, render

    try:
        contract = task["review_contract"]
        manifest_path = Path(task["options"]["review_attempt"])
        manifest_bytes = manifest_path.read_bytes()
        manifest = yaml.safe_load(manifest_bytes)
        if (
            task.get("mode") != "read-only"
            or hashlib.sha256(manifest_bytes).hexdigest() != attempt["manifest_sha256"]
            or manifest.get("kind") != "lexical"
            or manifest.get("word") != word["id"]
            or contract.get("templates") != ["lexical-review.md.j2"]
            or any(contract.get(k) != attempt[k] for k in ("review_id", "attempt_id"))
        ):
            raise ValueError("review_prompt_unproven")
        root = Path(contract["input_root"])
        prompt = Path(task["prompt_file"]).read_bytes()
        rendered = render(
            manifest_path, repo_root=root, review_id=attempt["review_id"], attempt_id=attempt["attempt_id"],
            review_access=task.get("review_access") or "isolated",
            rules_context=recorded_core_context(
                contract["machinery_dependencies"]["rules_core"], prompt.decode("utf-8")
            ),
        )
        if (
            prompt != rendered.prompt.encode("utf-8")
            or rendered.prompt_sha256 != task.get("prompt_sha256")
            or rendered.prompt_sha256 != contract.get("prompt_sha256")
        ):
            raise ValueError("review_prompt_unproven")
        packet = ManifestReader(manifest, root).pin_json("inputs.candidates")
        if packet != {
            "word": word["id"], "lemma": word["lemma"], "pos": word["pos"],
            "candidates_sha256": digest(pool), "candidates": pool,
        }:
            raise ValueError("review_subject_stale_or_unapproved")
    except (OSError, KeyError, TypeError, AttributeError, UnicodeError, json.JSONDecodeError,
            yaml.YAMLError, RenderError, ReviewContractError) as exc:
        raise ValueError("review_prompt_unproven") from exc


class LocalProof:
    """Checks on this host what CI cannot (``local_proof``), for pack-verify.

    ``check`` returns None when the proof is absent (the CI notice stays), True when it
    verifies and False when it is present but does not. A book-backed binding's proof is the
    extracted meanings file: the binding must equal what selection derives from the book now
    (``book_word_binding`` for ``ohoiko_reference``, ``auto_formula_binding`` for a formula the
    book chose, ``reference_sense_v1`` for a legacy ``a1_reference_meaning.v1``), so its
    recorded meaning, locator and learner gloss all follow from the book. A ``reviewed.v1``
    binding's proof is its review dispatch in the task store,
    re-derived with ``reviewed_binding``; ``tasks`` resolves that store only when one is checked.
    """

    def __init__(self, level: str, inventory: list[dict], meanings: Path, tasks: Callable[[], Path]):
        self.level, self.inventory, self.meanings, self.tasks = level, inventory, meanings, tasks
        self._book_read = False
        self._book: dict[str, dict] | None = None

    def check(self, word: dict | None, binding: dict, api: sources.Sources) -> bool | None:
        kind = local_proof(binding)
        if kind == "book_meaning":
            if not self.meanings.is_file():
                return None
            if not self._book_read:
                try:
                    self._book = reference_meanings(self.meanings, self.inventory)
                except (OSError, ValueError, KeyError, TypeError):
                    self._book = None
                self._book_read = True
            if self._book is None or word is None:
                return False
            try:
                return self._rederived(word, binding, self._book, api) == binding
            except (OSError, ValueError, KeyError, TypeError):
                return False
        if kind == "review_provenance":
            task_id = (binding.get("reviewer") or {}).get("task_id")
            tasks = self.tasks()
            if not isinstance(task_id, str) or not (tasks / f"{task_id}.json").is_file():
                return None
            if word is None:
                return False
            try:
                pool = candidate_list(word, rows_for(word, api))
                current = reviewed_binding(
                    word,
                    pool,
                    binding["id"],
                    binding["span_index"],
                    task_id,
                    tasks,
                    atom_index=binding["atom_index"],
                )
            except (OSError, ValueError, KeyError, TypeError, ledger.LedgerError):
                return False
            return current == binding
        return None

    def _rederived(self, word: dict, binding: dict, book: dict, api: sources.Sources) -> dict | None:
        """The binding selection writes for ``word`` from ``book``, in the cited binding's method."""
        rows = rows_for(word, api)
        method = binding.get("method")
        if method == BOOK_METHOD:
            payload = api.kaikki_rows([word["lemma"]]).raw.get(word["lemma"])
            return book_word_binding(word, Context(self.level, {}, self.inventory), book, rows, payload)[0]
        if method == formulas.METHOD:
            return auto_formula_binding(word, rows, self.inventory, book)[0]
        entry = book[str(binding.get("locator"))]
        payload = api.kaikki_rows([word["lemma"]]).raw.get(word["lemma"])
        result = matcher.select(word, rows, entry["meaning"], payload)
        return reference_binding(word, result.ref, entry) if result.ref else None
