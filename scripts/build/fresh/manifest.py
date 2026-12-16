"""Content-addressed, review-eligible fresh lesson attempt manifests.

The manifest names every file a reviewer receives, each with its sha256: the
lesson's slice of the module plan, evidence pack, word store and lessons lock (the
pack and word store verified against their locks before they are read), the built
lesson and its activity data, its provenance, the gate report, the style
card, the decisions record, the module digest, the materialized planned learner
state and the built lessons 1..N-1 (``upstream_lessons``).

The learner state has two forms. ``learner_state.sha256`` is its identity: the
canonical-JSON hash of ``planned_state(...).to_dict()``, independent of YAML
formatting, with keys sorted except ``letters``, which keeps its taught order. ``inputs.learner_state`` is the readable form the reviewer opens: a
deterministic YAML document written next to the manifest holding that same
``to_dict()`` under ``learner_state`` and the lesson's immersion rule (the
``lesson_immersion_payload`` result the writer received) under ``immersion``.
Both derive from one ``planned_state`` result.

A re-review (Contract 2) also names the previous attempt: its review file and its
receipt ledger (both hashed and refused when they no longer match) and the unified
diff between the lesson that attempt was shown and the current one. The previous
lesson's bytes come from the content-addressed snapshot every manifest write keeps
next to its history (``manifests/lesson-<n>/lesson.<sha256>.mdx``), so a rebuild
in place never loses them. ``previous_attempt`` and ``diff`` are both ``null`` on a
first review. The engine writes a re-review manifest whenever the lesson's verdict of
record (``lesson-<n>.verdict.yaml``) is REVISE (``previous_attempt_after_revise``).

Shared module and level files are pinned by the lesson's own slice (``manifest_schema: 2``,
#13803). The module plan, the evidence pack and its lock, the level word store and its lock and the
module's lessons lock each hold every lesson of the module or level, so a whole-file pin of them made
an edit to one lesson's inputs re-stale every other lesson's review. A schema-2 manifest pins instead
``inputs.slice``: a deterministic YAML snapshot (``lesson-<n>.inputs.<sha256>.yaml``, addressed by its
own bytes) of exactly what this lesson's build and review read from those files
(``project_lesson_slice``). Each section names its source path, so a reader can still locate the file.
Freshness re-projects the slice from the files on disk and compares it section by section
(``_slice_changes``). A schema-1 manifest keeps its whole-file pins and is read unchanged.

The previous receipt ledger is the one pin whose bytes are not in the reviewed checkout:
it stays in the receipt store under the configured state root, and the manifest names it
by its store-relative path ``batch_state/review-receipts/<review_id>/<attempt_id>.jsonl``.
``pinned_entries`` therefore returns only the checkout pins (what a bound attempt verifies
against the reviewed commit), and ``receipt_store_pins`` returns the store pins, which
``receipt_store_problem`` verifies against the store instead.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from scripts.build.fresh.adapt import verify_selection_pin
from scripts.build.fresh.immersion import lesson_immersion_payload
from scripts.build.fresh.path_guard import canary_state_dir, checked_existing_path, checked_path, public_diagnostic
from scripts.curriculum.evidence import lock
from scripts.curriculum.learner_state.planned import PlannedStateError, planned_state
from scripts.curriculum.validate.loader import PlanError, load_plan
from scripts.review.digest.generator import GENERATOR_VERSION, build_digest, write_digest
from scripts.review.receipts.ledger import LedgerError, records
from scripts.review.validate.validate import index_ledger, review_schema_errors

ATTEMPT_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
EVIDENCE_ROOT = "curriculum/l2-uk-en/evidence"
#: Pins whose bytes live in the receipt store, never in the checkout (see the module docstring).
RECEIPT_STORE_LOCATIONS = frozenset({"previous_attempt.ledger"})
RECEIPT_STORE_PATH = re.compile(
    r"batch_state/review-receipts/([A-Za-z0-9][A-Za-z0-9._-]{0,127})/([A-Za-z0-9][A-Za-z0-9._-]{0,127})\.jsonl\Z"
)
SCHEMA = Path(__file__).resolve().parents[3] / "schemas" / "lesson-review-manifest-v1.schema.json"
#: The lesson manifest version ``write_manifest`` emits; version 1 (whole-file pins of shared files) stays readable.
MANIFEST_SCHEMA = 2
#: The sections of the lesson slice, in the order freshness reports them.
SLICE_SECTIONS = ("plan", "pack", "words", "lessons_lock")
#: Module-level plan fields a lesson build reads: ``level`` and ``slug`` name the module and
#: ``arc_ref.position`` sets the learner state and immersion band (``planned_state``,
#: ``lesson_immersion_payload``). Every other module-level field (title, objectives, version, changelog,
#: ``evidence_ref.sha256``, the other lessons) reaches neither the lesson build nor its reviewer.
SLICE_PLAN_FIELDS = ("level", "slug", "arc_ref")


class ManifestInputError(ValueError):
    def __init__(self, path: Path, reason: str, root: Path):
        resolved = path.resolve()
        try:
            self.path = resolved.relative_to(root.resolve()).as_posix()
        except ValueError:
            self.path = resolved.as_posix()
        super().__init__(f"{reason}: {self.path}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _taught_order(value: Any, key: Any = None) -> Any:
    """Mapping keys sorted, except ``letters``, whose order is the taught order (#9182).

    The one ordering both the identity hash and the saved learner-state YAML use. Every other
    mapping is sorted, so an empty ``letters`` or one already in code-point order serializes
    exactly as the plain sorted form did before taught order became part of the identity.
    """
    if isinstance(value, dict):
        items = value.items() if key == "letters" else sorted(value.items())
        return {k: _taught_order(v, k) for k, v in items}
    if isinstance(value, (list, tuple)):
        return [_taught_order(item) for item in value]
    return value


def learner_state_sha256(state: Any) -> str:
    """Canonical JSON identity, independent of YAML formatting.

    Keys are sorted except the ``letters`` mapping, which keeps its taught order: two states
    that teach the same letters in a different order are different learner states, and a
    freshness check comparing this hash must see an order-only change in an earlier plan.
    """
    data = json.dumps(_taught_order(state.to_dict()), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def current_paths(state_dir: Path, n: int) -> tuple[Path, Path, Path]:
    base = state_dir / f"lesson-{n}.manifest.yaml"
    return base, state_dir / f"lesson-{n}.manifest.sha256", state_dir / f"lesson-{n}.manifest-error.yaml"


def unlink_current(state_dir: Path, n: int) -> None:
    for path in current_paths(state_dir, n):
        path.unlink(missing_ok=True)


def _input(path: Path, repo_root: Path) -> dict[str, str]:
    relative = path.relative_to(repo_root.resolve())
    allowed = Path(*relative.parts[:3]) if relative.parts[:2] == ("curriculum", "l2-uk-en") else relative.parts[0]
    path = checked_existing_path(repo_root, path, allowed)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    relative = path.resolve().relative_to(repo_root.resolve()).as_posix()
    return {"path": relative, "sha256": sha256(path)}


def render_lesson_status(page: bytes, *, reviewed: bool) -> bytes | None:
    """Render the fresh MDX visibility fields while preserving all other bytes.

    The renderer emits a fixed v7 frontmatter layout. Its two status forms
    are reversible so a published page can still be checked against the
    review's exact original draft hash.
    """
    opening = b"---\n"
    if not page.startswith(opening):
        return None
    header, delimiter, body = page[len(opening):].partition(b"\n---\n")
    draft_status = b"\npipeline: v7\nbuild_status: draft\n"
    reviewed_status = b"\npipeline: v7\nbuild_status: reviewed\n"
    draft_flag = b"draft: true\n"
    source, target = (draft_status, reviewed_status) if reviewed else (reviewed_status, draft_status)
    header += b"\n"
    if not delimiter or header.count(source) != 1:
        return None
    header = header.replace(source, target, 1)
    if reviewed:
        if not header.endswith(b"\n" + draft_flag):
            return None
        header = header[:-len(draft_flag)]
    else:
        header += draft_flag
    return opening + header[:-1] + delimiter + body


def _published_lesson_matches(doc: dict[str, Any], location: str, entry: dict[str, Any], root: Path) -> bool:
    """Only live lesson pages may differ from a review pin by visibility metadata."""
    if doc.get("kind") != "lesson":
        return False
    if location == "inputs.lesson":
        n = doc.get("lesson")
    elif location.startswith("upstream_lessons["):
        n = entry.get("n")
    else:
        return False
    expected = f"site/src/content/docs/{doc.get('level')}/{doc.get('slug')}/{n}.mdx"
    if type(n) is not int or entry["path"] != expected:
        return False
    draft = render_lesson_status((root / expected).read_bytes(), reviewed=False)
    return draft is not None and hashlib.sha256(draft).hexdigest() == entry["sha256"]


def _is_pin(value: Any) -> bool:
    """The shape every recorded file input has: a string ``path`` and a sha256 hex digest."""
    return (
        isinstance(value, dict)
        and isinstance(value.get("path"), str)
        and isinstance(value.get("sha256"), str)
        and SHA_RE.fullmatch(value["sha256"]) is not None
    )


def _all_pins(doc: Any, location: str = "") -> list[tuple[str, dict[str, Any]]]:
    """Every object anywhere in the manifest that carries a ``path`` and a ``sha256``, with its location.

    The walk is structural, so a field the writer adds later is covered without a change here.
    """
    if _is_pin(doc):
        return [(location, doc)]
    if isinstance(doc, dict):
        children = ((f"{location}.{key}" if location else str(key), value) for key, value in doc.items())
    elif isinstance(doc, list):
        children = ((f"{location}[{index}]", value) for index, value in enumerate(doc))
    else:
        return []
    return [pin for name, value in children for pin in _all_pins(value, name)]


def pinned_entries(doc: Any) -> list[tuple[str, dict[str, Any]]]:
    """Every pinned file of the reviewed checkout, with its location (``inputs.pack``, ``module_digest``,
    ``diff``, ``previous_attempt.review``, ``upstream_lessons[0]``).

    A bound review attempt admits only a checkout whose bytes equal each of these pins. The
    receipt-store pins (``receipt_store_pins``) are left out: their bytes are never in a checkout.
    """
    return [pin for pin in _all_pins(doc) if pin[0] not in RECEIPT_STORE_LOCATIONS]


def receipt_store_pins(doc: Any) -> list[tuple[str, dict[str, Any]]]:
    """The pins whose bytes live in the receipt store (``previous_attempt.ledger``), with their location."""
    return [pin for pin in _all_pins(doc) if pin[0] in RECEIPT_STORE_LOCATIONS]


def receipt_store_file(path: str) -> Path:
    """The receipt-store file a store-relative ``batch_state/review-receipts/<review_id>/<attempt_id>.jsonl`` names.

    The store is ``lu_machinery.state_paths.review_receipts_dir()`` under the configured state root;
    a path of any other shape raises ``ValueError``.
    """
    from lu_machinery import state_paths

    match = RECEIPT_STORE_PATH.fullmatch(path) if isinstance(path, str) else None
    if match is None:
        raise ValueError(f"not a receipt-store path: {path!r}")
    return state_paths.review_receipts_dir() / match.group(1) / f"{match.group(2)}.jsonl"


def previous_ledger_problem(ledger: Any, review: Any) -> str | None:
    """Why a ``previous_attempt.ledger`` pin is not the receipt ledger of the pinned previous review.

    ``review`` is the parsed previous review file. Its attested attempt block names the review id,
    attempt id and manifest hash the ledger must belong to: the pin sits at that attempt's store path,
    holds its pinned bytes and sidecar, and every receipt in it carries that same identity.
    """
    keys = ("review_id", "attempt_id", "manifest_sha256")
    attempt = review.get("attempt") if isinstance(review, dict) else None
    identity = tuple(attempt.get(key) for key in keys) if isinstance(attempt, dict) else (None, None, None)
    review_id, attempt_id, manifest_sha = identity
    if not (
        isinstance(review_id, str)
        and ATTEMPT_TOKEN.fullmatch(review_id)
        and isinstance(attempt_id, str)
        and ATTEMPT_TOKEN.fullmatch(attempt_id)
        and isinstance(manifest_sha, str)
        and SHA_RE.fullmatch(manifest_sha)
    ):
        return "has no attested previous review attempt to belong to"
    expected = f"batch_state/review-receipts/{review_id}/{attempt_id}.jsonl"
    if not isinstance(ledger, dict) or ledger.get("path") != expected:
        return f"is not at its expected path ({expected})"
    problem = receipt_store_problem(ledger)
    if problem is not None:
        return problem
    try:
        rows = records(receipt_store_file(expected))
    except (LedgerError, ValueError, OSError) as err:  # JSONDecodeError is a ValueError
        return f"not verified ({err})"
    foreign = [row for row in rows if tuple(row.get(key) for key in keys) != identity]
    if foreign:
        return f"holds {len(foreign)} receipt(s) of another review attempt"
    return None


def receipt_store_problem(entry: dict[str, Any]) -> str | None:
    """Why a receipt-store pin does not hold: the ledger is missing, altered, or fails its own verification."""
    try:
        path = receipt_store_file(entry["path"])
        if path.is_symlink() or not path.is_file():
            return "missing from the receipt store"
        if sha256(path) != entry["sha256"]:
            return "changed in the receipt store since it was pinned"
        index_ledger(path)
    except (LedgerError, ValueError, OSError, KeyError, TypeError) as err:  # JSONDecodeError is a ValueError
        return f"not verified ({err})"
    return None


def changed_inputs(doc: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:
    """The pinned files whose bytes now differ from what the manifest recorded, and, for a
    lesson manifest, a learner state that no longer matches the recorded identity and (schema 2)
    each slice section whose re-projection differs from the pinned snapshot (``_slice_changes``).

    One record per changed pin: ``input`` (its location in the manifest), ``entry``
    (the recorded pin) and ``current_sha256`` (``None`` when the file is gone or no
    longer resolves to the recorded path). Every checkout pin is recorded through
    ``_input``, so it is read back through ``_input`` too and recording and freshness
    cannot disagree about what a path holds. The previous ledger (a receipt-store pin)
    is read back from the receipt store; where none is configured it counts as changed.
    The learner-state record is described in ``_learner_state_change``.
    """
    root = repo_root.resolve()
    changed = []
    for name, entry in pinned_entries(doc):
        try:
            now = _input(root / entry["path"], root)
        except (FileNotFoundError, ValueError):
            now = None
        current = now["sha256"] if now and now["path"] == entry["path"] else None
        if current != entry["sha256"] and not (
            current is not None and _published_lesson_matches(doc, name, entry, root)
        ):
            changed.append({"input": name, "entry": entry, "current_sha256": current})
    for name, entry in receipt_store_pins(doc):
        try:
            current = sha256(receipt_store_file(entry["path"]))
        except (OSError, ValueError):  # gone, or no receipt store configured here: not proven unchanged
            current = None
        if current != entry["sha256"]:
            changed.append({"input": name, "entry": entry, "current_sha256": current})
    changed.extend(_slice_changes(doc, root))
    state_change = _learner_state_change(doc, root)
    if state_change is not None:
        changed.append(state_change)
    if doc.get("kind") == "lesson" and doc.get("level") == "a1":
        provenance = doc.get("inputs", {}).get("provenance")
        if _is_pin(provenance) and not any(entry["input"] == "inputs.provenance" for entry in changed):
            problem = _adapt_selection_change(doc, root, provenance)
            if problem is not None:
                changed.append(problem)
    return changed


def _adapt_selection_change(doc: dict[str, Any], root: Path, provenance: dict[str, str]) -> dict[str, Any] | None:
    path = root / provenance["path"]
    entry = provenance
    try:
        content = yaml.safe_load(path.read_bytes())
        if not isinstance(content, dict):
            raise ValueError("invalid lesson provenance")
        if "adapt" not in content:
            return None
        pin = content["adapt"]["selection"]
        if not _is_pin(pin):
            raise ValueError("invalid adapt selection pin")
        entry = pin
        current = verify_selection_pin(root, doc["slug"], doc["lesson"], entry)
        if current == entry["sha256"]:
            return None
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
        current = None
    return {"input": "adapt.selection", "entry": entry, "current_sha256": current}


def _learner_state_change(doc: dict[str, Any], root: Path) -> dict[str, Any] | None:
    """The lesson's planned learner state, recomputed from the plans on disk, against ``learner_state.sha256``.

    The saved state file's bytes cannot show that an earlier plan changed after the manifest was
    written, so the identity is recomputed the way ``write_manifest`` computed it. A difference is
    one record: ``input`` ``learner_state``, ``entry`` the saved file's path with the recorded
    identity, and ``current_sha256`` the recomputed identity (``None`` when it cannot be recomputed).
    """
    recorded = doc.get("learner_state")
    saved = (doc.get("inputs") or {}).get("learner_state")
    if doc.get("kind") != "lesson" or not isinstance(recorded, dict) or not _is_pin(saved):
        return None
    try:
        level, slug, n = doc["level"], doc["slug"], doc["lesson"]
        plans_dir = root / "curriculum/l2-uk-en/lesson-plans" / level
        plan_path = checked_existing_path(root, plans_dir / f"{slug}.yaml", "curriculum/l2-uk-en/lesson-plans")
        position = (load_plan(plan_path).get("arc_ref") or {}).get("position", 1)
        state = planned_state(
            level, position, n, allow_missing_prior=True, plans_dir=plans_dir, evidence_dir=root / EVIDENCE_ROOT / level
        )
        current = learner_state_sha256(state)
    except (OSError, yaml.YAMLError, KeyError, TypeError, AttributeError, ValueError, PlannedStateError, PlanError):
        current = None
    if current == recorded.get("sha256"):
        return None
    return {
        "input": "learner_state",
        "entry": {"path": saved["path"], "sha256": recorded.get("sha256")},
        "current_sha256": current,
    }


SliceReader = Callable[[Path], bytes]
"""Returns a slice source's bytes, raising ``OSError`` when it is absent (the working tree by default)."""


def _source_bytes(root: Path, target: Path, read: SliceReader) -> bytes:
    try:
        return read(target)
    except OSError as error:
        raise ManifestInputError(target, "slice source missing", root) from error


def _read_yaml(root: Path, path: Path, boundary: str, read: SliceReader) -> Any:
    target = checked_existing_path(root, path, boundary)
    return yaml.safe_load(_source_bytes(root, target, read))


def _locked_document(root: Path, path: Path, read: SliceReader) -> tuple[str, dict[str, Any]]:
    """A mapping parsed from the exact bytes that agree with its lock sidecar, with its repository path.

    The data is read once, checked against the sidecar and parsed from that buffer, so a writer replacing the file
    between the check and the parse cannot slip in bytes the sidecar never recorded (``lock.write`` replaces the
    data first, so a torn pair reads as a mismatch).
    """
    target = checked_existing_path(root, path, EVIDENCE_ROOT)
    data = _source_bytes(root, target, read)
    try:
        sidecar = read(Path(f"{target}.lock"))
    except OSError:
        sidecar = b""
    if sidecar != f"{hashlib.sha256(data).hexdigest()}\n".encode("ascii"):
        raise ManifestInputError(target, "lock mismatch", root)
    document = yaml.safe_load(data)
    if not isinstance(document, dict):
        raise ManifestInputError(target, "slice source is not a mapping", root)
    return target.relative_to(root).as_posix(), document


def project_lesson_slice(
    root: Path, level: str, slug: str, n: int, lessons_lock: Path, read: SliceReader = Path.read_bytes
) -> dict[str, Any]:
    """The lesson's own slice of its module plan, evidence pack, word store and lessons lock.

    ``plan`` holds the module fields a lesson build reads (``SLICE_PLAN_FIELDS``), the lesson's entry, and its
    place in the plan's lesson list (``index``, ``has_next``: the page's previous and next links). ``pack`` and
    ``words`` hold the records that entry cites, resolved by the writer's own loader
    (``scripts.build.fresh.cli._load_cited_records``), so they are the records the writer and the reviewer
    receive; each file must agree with its lock sidecar. ``lessons_lock`` holds the lesson's lock entry: its
    per-record hashes and the shared source identities its ``entry_sha256`` covers. Every section names its
    source path. ``read`` supplies each source's bytes (the parity audit passes staged index bytes). Raises
    ``ManifestInputError`` naming the file when a source is missing or invalid.
    """
    from scripts.build.fresh.cli import _load_cited_records

    root = root.resolve()
    plans = root / "curriculum/l2-uk-en/lesson-plans" / level
    evidence = root / EVIDENCE_ROOT / level
    plan_path = checked_existing_path(root, plans / f"{slug}.yaml", "curriculum/l2-uk-en/lesson-plans")
    plan = _read_yaml(root, plan_path, "curriculum/l2-uk-en/lesson-plans", read)
    listed = plan.get("lessons") if isinstance(plan, dict) else None
    lessons: list[Any] = listed if isinstance(listed, list) else []
    index = next((i for i, item in enumerate(lessons) if isinstance(item, dict) and item.get("n") == n), None)
    if index is None:
        raise ManifestInputError(plan_path, f"plan has no lesson {n}", root)
    entry = lessons[index]
    pack_rel, pack_doc = _locked_document(root, evidence / f"{slug}.yaml", read)
    words_rel, words_doc = _locked_document(root, evidence / "_words.yaml", read)
    resolved = _load_cited_records(entry, pack_doc, words_doc)
    word_ids = {record.get("id") for record in words_doc.get("words") or [] if isinstance(record, dict)}
    lock_path = checked_existing_path(root, lessons_lock, EVIDENCE_ROOT)
    lock_doc = _read_yaml(root, lock_path, EVIDENCE_ROOT, read)
    lock_entry = next(
        (item for item in (lock_doc or {}).get("lessons") or [] if isinstance(item, dict) and item.get("n") == n), None
    )
    if not lock_entry or not lock_entry.get("entry_sha256"):
        raise ManifestInputError(lock_path, f"missing lesson lock entry {n}", root)
    document: dict[str, Any] = {
        "lesson_slice": 1,
        "level": level,
        "slug": slug,
        "lesson": n,
        "plan": {
            "path": plan_path.relative_to(root).as_posix(),
            "module": {key: plan.get(key) for key in SLICE_PLAN_FIELDS},
            "index": index,
            "has_next": index + 1 < len(lessons),
            "entry": entry,
        },
        "pack": {
            "path": pack_rel,
            "lock": f"{pack_rel}.lock",
            "records": {rid: rec for rid, rec in resolved.items() if rid not in word_ids},
        },
        "words": {
            "path": words_rel,
            "lock": f"{words_rel}.lock",
            "records": {rid: rec for rid, rec in resolved.items() if rid in word_ids},
        },
        "lessons_lock": {"path": lock_path.relative_to(root).as_posix(), "entry": lock_entry},
    }
    from scripts.build.fresh.a1_trial import (
        SETTINGS_RELATIVE_PATH,
        A1TrialConfigError,
        A1TrialStructureError,
        apply_writer_structure,
        load_a1_trial,
        parse_writer_structure_bytes,
        writer_structure_path,
    )

    try:
        trial_settings = load_a1_trial(root, read=read)
    except A1TrialConfigError as err:
        raise ManifestInputError(root / SETTINGS_RELATIVE_PATH, str(err), root) from err
    trial = trial_settings.lesson_for(level, slug, n) if trial_settings is not None else None
    if trial is not None:
        document["a1_trial"] = trial.to_pin()
        if trial.writer_step_freedom:
            steps_path = writer_structure_path(lock_path.parent, n)
            if steps_path.exists():
                checked_steps = checked_existing_path(root, steps_path, EVIDENCE_ROOT)
                if checked_steps.is_file():
                    steps_bytes = read(checked_steps)
                    try:
                        ws_data = parse_writer_structure_bytes(steps_bytes, name=checked_steps.name)
                        effective_entry = apply_writer_structure(
                            entry, ws_data, level=level, pack=pack_doc, trial=trial
                        )
                    except A1TrialStructureError as err:
                        raise ManifestInputError(checked_steps, str(err), root) from err
                    extra_resolved = _load_cited_records(effective_entry, pack_doc, words_doc)
                    merged_resolved = {**resolved, **extra_resolved}
                    document["pack"]["records"] = {
                        rid: rec for rid, rec in merged_resolved.items() if rid not in word_ids
                    }
                    document["words"]["records"] = {
                        rid: rec for rid, rec in merged_resolved.items() if rid in word_ids
                    }
                    document["writer_structure"] = {
                        "path": checked_steps.resolve().relative_to(root).as_posix(),
                        "sha256": hashlib.sha256(steps_bytes).hexdigest(),
                        "structure": ws_data,
                    }
    return document


def lesson_slice_path(state_dir: Path, n: int, digest: str) -> Path:
    return state_dir / f"lesson-{n}.inputs.{digest}.yaml"


def _write_lesson_slice(root: Path, state_dir: Path, n: int, document: dict[str, Any], boundary: str | Path) -> dict[str, str]:
    """Write the slice at the path its own bytes address; the same bytes are reused, never replaced."""
    data = lock.yaml_bytes(document)
    digest = hashlib.sha256(data).hexdigest()
    target = checked_existing_path(root, lesson_slice_path(state_dir, n, digest), boundary)
    if target.exists():
        if target.read_bytes() != data:
            raise ManifestInputError(target, "lesson slice path collision", root)
    else:
        lock.atomic_write(target, data)
    return _input(target, root)


def _section_sha256(value: Any) -> str:
    return hashlib.sha256(lock.yaml_bytes(value)).hexdigest()


def _slice_changes(doc: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    """The slice sections whose re-projection from the files on disk differs from the pinned snapshot.

    One record per changed section: ``input`` ``slice.<section>``, ``entry`` the section's source path with the
    digest of its recorded value, and ``current_sha256`` the digest of its re-projected value (``None`` when the
    slice cannot be re-projected, which reports every section). A snapshot that is missing or altered is
    reported by its own ``inputs.slice`` pin, so only an intact one is compared here.
    """
    pin: Any = (doc.get("inputs") or {}).get("slice")
    if doc.get("kind") != "lesson" or doc.get("manifest_schema") != 2 or not _is_pin(pin):
        return []
    try:
        recorded: Any = yaml.safe_load((root / pin["path"]).read_bytes())
        if not isinstance(recorded, dict) or hashlib.sha256(lock.yaml_bytes(recorded)).hexdigest() != pin["sha256"]:
            return []
    except (OSError, yaml.YAMLError):
        return []
    lock_path = root / EVIDENCE_ROOT / doc["level"] / "_state" / doc["slug"] / "lessons.lock.yaml"
    try:
        live: dict[str, Any] | None = project_lesson_slice(root, doc["level"], doc["slug"], doc["lesson"], lock_path)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError):  # ManifestInputError is one
        live = None
    changes = []
    sections = list(SLICE_SECTIONS)
    for optional in ("a1_trial", "writer_structure"):
        if optional in recorded or (live is not None and optional in live):
            sections.append(optional)
    for section in sections:
        then = recorded.get(section)
        now = live.get(section) if live is not None else None
        if live is not None and now == then:
            continue
        source = (
            then.get("path")
            if isinstance(then, dict) and isinstance(then.get("path"), str)
            else now.get("path")
            if isinstance(now, dict) and isinstance(now.get("path"), str)
            else pin["path"]
        )
        changes.append({
            "input": f"slice.{section}",
            "entry": {"path": source, "sha256": _section_sha256(then)},
            "current_sha256": _section_sha256(now) if live is not None else None,
        })
    return changes


def learner_state_document(state: Any, immersion: Any | None = None) -> dict[str, Any]:
    """The readable learner-state document; the identity hash covers only ``learner_state``."""
    document: dict[str, Any] = {"learner_state": state.to_dict()}
    if immersion is not None:
        document["immersion"] = immersion.to_dict()
    return document


def learner_state_yaml_bytes(document: dict[str, Any]) -> bytes:
    """``lock.yaml_bytes`` except that ``letters`` keeps the taught order the writer block shows.

    The reviewer reads this file and recomputes ``learner_state_sha256`` from it; both use
    ``_taught_order``, so the saved order and the recorded identity agree.
    """
    return yaml.safe_dump(_taught_order(document), allow_unicode=True, sort_keys=False, width=120).encode("utf-8")


def materialize_learner_state(path: Path, document: dict[str, Any], repo_root: Path) -> dict[str, str]:
    """Write the document as deterministic YAML with its lock sidecar; return the manifest input entry."""
    root = repo_root.resolve()
    target = checked_path(root, path.resolve().relative_to(root), "curriculum/l2-uk-en/evidence")
    lock.write(target, learner_state_yaml_bytes(document))
    return _input(target, root)


def lesson_snapshot_path(state_dir: Path, n: int, digest: str) -> Path:
    return state_dir / "manifests" / f"lesson-{n}" / f"lesson.{digest}.mdx"


def _keep_lesson_snapshot(
    root: Path, state_dir: Path, n: int, page: Path, entry: dict[str, str], boundary: str | Path
) -> None:
    """Keep the exact bytes of the lesson this manifest records, addressed by their sha256."""
    data = page.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ManifestInputError(page, "lesson changed while the manifest was written", root)
    target = checked_existing_path(root, lesson_snapshot_path(state_dir, n, entry["sha256"]), boundary)
    if target.exists() and target.read_bytes() != data:
        raise ManifestInputError(target, "lesson snapshot collision", root)
    if not target.exists():
        lock.atomic_write(target, data)


def _pinned_file(root: Path, recorded: Any, expected: Path, what: str) -> tuple[Path, bytes]:
    """A previous-attempt file: at the path the layout dictates, bytes equal to the recorded sha256."""
    if not isinstance(recorded, dict) or set(recorded) != {"path", "sha256"}:
        raise ManifestInputError(expected, f"previous {what} must be {{path, sha256}}", root)
    path = checked_existing_path(root, expected, EVIDENCE_ROOT)
    if recorded["path"] != path.relative_to(root).as_posix():
        raise ManifestInputError(path, f"previous {what} is not at its expected path", root)
    if not path.is_file():
        raise ManifestInputError(path, f"previous {what} missing", root)
    data = path.read_bytes()
    if not isinstance(recorded["sha256"], str) or hashlib.sha256(data).hexdigest() != recorded["sha256"]:
        raise ManifestInputError(path, f"previous {what} changed since it was recorded", root)
    return path, data


def _previous_attempt_inputs(
    previous: dict[str, Any], *, level: str, slug: str, n: int, state_dir: Path, root: Path, page: Path
) -> tuple[dict[str, Any], bytes]:
    """The manifest's ``previous_attempt`` object and the unified diff bytes for a re-review.

    Every input is verified before it is recorded: the review and ledger files
    against their recorded hashes and expected paths, the review's attempt block
    against the attempt id, the previous manifest against its content address, and
    the previous lesson snapshot against the hash that manifest recorded.
    """
    attempt_id = previous.get("attempt_id") if isinstance(previous, dict) else None
    if not isinstance(attempt_id, str) or not ATTEMPT_TOKEN.fullmatch(attempt_id):
        raise ManifestInputError(state_dir, "previous attempt id invalid", root)
    if set(previous) != {"attempt_id", "review", "ledger"}:
        raise ManifestInputError(state_dir, "previous attempt must be {attempt_id, review, ledger}", root)
    review_path, review_bytes = _pinned_file(
        root, previous["review"], state_dir / f"lesson-{n}.review.{attempt_id}.yaml", "review"
    )
    try:
        review = yaml.safe_load(review_bytes)
    except yaml.YAMLError as err:
        raise ManifestInputError(review_path, "previous review is not valid YAML", root) from err
    invalid = review_schema_errors(review)
    if invalid:
        raise ManifestInputError(
            review_path,
            f"previous review does not conform to review-v1 ({len(invalid)} errors, first: {invalid[0]})",
            root,
        )
    attempt = review["attempt"]
    review_id, manifest_sha = attempt["review_id"], attempt["manifest_sha256"]
    if (
        review.get("kind") != "lesson"
        or attempt.get("attempt_id") != attempt_id
        or not isinstance(review_id, str)
        or not ATTEMPT_TOKEN.fullmatch(review_id)
        or not isinstance(manifest_sha, str)
        or not SHA_RE.fullmatch(manifest_sha)
    ):
        raise ManifestInputError(review_path, "previous review is not a lesson review of that attempt", root)
    ledger = previous["ledger"]
    ledger_rel = f"batch_state/review-receipts/{review_id}/{attempt_id}.jsonl"
    # Named by its store-relative path: the bytes are in the receipt store, never in this checkout.
    if not isinstance(ledger, dict) or set(ledger) != {"path", "sha256"}:
        raise ManifestInputError(root / ledger_rel, "previous ledger must be {path, sha256}", root)
    problem = previous_ledger_problem(ledger, review)
    if problem is not None:
        raise ManifestInputError(root / ledger_rel, f"previous ledger {problem}", root)
    history = checked_existing_path(
        root, state_dir / "manifests" / f"lesson-{n}" / f"{manifest_sha}.yaml", EVIDENCE_ROOT
    )
    if not history.is_file() or sha256(history) != manifest_sha:
        raise ManifestInputError(history, "previous attempt manifest missing or not at its content address", root)
    earlier = yaml.safe_load(history.read_bytes())
    if (earlier.get("level"), earlier.get("slug"), earlier.get("lesson")) != (level, slug, n):
        raise ManifestInputError(history, "previous attempt manifest is for another lesson", root)
    old = earlier["inputs"]["lesson"]
    snapshot = checked_existing_path(root, lesson_snapshot_path(state_dir, n, old["sha256"]), EVIDENCE_ROOT)
    if not snapshot.is_file() or sha256(snapshot) != old["sha256"]:
        raise ManifestInputError(snapshot, "previous lesson snapshot missing or altered", root)
    lines = difflib.unified_diff(
        snapshot.read_text(encoding="utf-8").splitlines(keepends=True),
        page.read_text(encoding="utf-8").splitlines(keepends=True),
        fromfile=f"a/{old['path']}@{old['sha256'][:12]}",
        tofile=f"b/{page.resolve().relative_to(root).as_posix()}",
    )
    entry = {
        "attempt_id": attempt_id,
        "review": {"path": review_path.relative_to(root).as_posix(), "sha256": previous["review"]["sha256"]},
        "ledger": {"path": ledger_rel, "sha256": ledger["sha256"]},
    }
    return entry, "".join(lines).encode("utf-8")


def previous_attempt_after_revise(state_dir: Path, n: int, repo_root: Path) -> dict[str, Any] | None:
    """The ``previous_attempt`` input for a lesson whose verdict of record is REVISE, else ``None``.

    Reads ``lesson-<n>.verdict.yaml`` (the projection of the latest accepted attempt). On REVISE it
    pins that attempt's review file in the state directory and its receipt ledger in the receipt
    store, both at their current bytes; ``write_manifest`` then verifies them and the earlier
    manifest and lesson snapshot. A REVISE whose review file is missing or names another manifest
    raises, so a rebuilt lesson is never given a first-review manifest by mistake.
    """
    root = repo_root.resolve()
    boundary = state_dir.resolve().relative_to(root)
    verdict_path = checked_existing_path(root, state_dir / f"lesson-{n}.verdict.yaml", boundary)
    if not verdict_path.is_file():
        return None
    record = yaml.safe_load(verdict_path.read_bytes())
    if not isinstance(record, dict) or record.get("verdict") not in ("APPROVE", "REVISE"):
        raise ManifestInputError(verdict_path, "verdict of record is not a lesson verdict", root)
    if record["verdict"] != "REVISE":
        return None
    attempt_id = record.get("attempt_id")
    if not isinstance(attempt_id, str) or not ATTEMPT_TOKEN.fullmatch(attempt_id):
        raise ManifestInputError(verdict_path, "verdict of record names no valid attempt id", root)
    review_path = checked_existing_path(root, state_dir / f"lesson-{n}.review.{attempt_id}.yaml", boundary)
    if not review_path.is_file():
        raise ManifestInputError(review_path, "the REVISE review of record is missing", root)
    review = yaml.safe_load(review_path.read_bytes())
    attempt = review.get("attempt") if isinstance(review, dict) else None
    if not isinstance(attempt, dict):
        attempt = {}
    review_id = attempt.get("review_id")
    if not isinstance(review_id, str) or not ATTEMPT_TOKEN.fullmatch(review_id):
        raise ManifestInputError(review_path, "the REVISE review of record names no valid review id", root)
    if attempt.get("manifest_sha256") != record.get("manifest_sha256"):
        raise ManifestInputError(
            review_path, "the REVISE review and the verdict of record name different manifests", root
        )
    ledger_rel = f"batch_state/review-receipts/{review_id}/{attempt_id}.jsonl"
    try:
        ledger_sha = sha256(receipt_store_file(ledger_rel))
    except OSError as err:
        raise ManifestInputError(root / ledger_rel, "previous ledger missing from the receipt store", root) from err
    return {
        "attempt_id": attempt_id,
        "review": _input(review_path, root),
        "ledger": {"path": ledger_rel, "sha256": ledger_sha},
    }


def _write_diff(root: Path, state_dir: Path, n: int, attempt_id: str, data: bytes) -> Path:
    """Write the re-review diff at a path addressed by its own bytes; never replace an existing file.

    Two rebuilds against one previous attempt produce different diffs, so each gets
    its own path and the manifest that pinned an earlier one stays valid. The same
    bytes are reused; different bytes at an existing path are refused.
    """
    digest = hashlib.sha256(data).hexdigest()
    target = checked_existing_path(root, state_dir / f"lesson-{n}.diff.{attempt_id}.{digest[:16]}.patch", EVIDENCE_ROOT)
    if target.exists():
        if target.read_bytes() != data:
            raise ManifestInputError(target, "diff path collision", root)
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, target)  # create-exclusive: fails rather than replaces
        except FileExistsError:
            if target.read_bytes() != data:
                raise ManifestInputError(target, "diff path collision", root) from None
    finally:
        os.unlink(temporary)
    return target


def _activity_imports(mdx_path: Path, repo_root: Path) -> list[Path]:
    text = mdx_path.read_text(encoding="utf-8")
    imports = re.findall(r"(?m)^\s*import\s+(?:[^\n]*?\s+from\s+)?[\"']([^\"']+)[\"']", text)
    paths: set[Path] = set()
    for value in imports:
        if value.startswith("./") or value.startswith("../"):
            target = mdx_path.parent / value
        elif value.startswith("@site/"):
            target = repo_root / "site" / value.removeprefix("@site/")
        elif value.startswith("/src/"):
            target = repo_root / "site" / value.lstrip("/")
        else:
            continue
        target = checked_existing_path(repo_root, target, "site")
        if target.suffix.lower() in {".json", ".yaml", ".yml", ".csv"} or "data" in target.parts:
            paths.add(target)
    return sorted(paths)


def canary_manifest_directory(doc: dict[str, Any], root: Path) -> Path | None:
    """Derive the canary directory from the pinned lesson page."""
    inputs = doc.get("inputs")
    lesson = inputs.get("lesson") if isinstance(inputs, dict) else None
    if doc.get("kind") != "lesson" or not isinstance(lesson, dict) or not isinstance(path := lesson.get("path"), str):
        return None
    page = root / path
    directory = page.parent.parent
    if page != directory / "site" / f"{doc['lesson']}.mdx":
        return None
    return canary_state_dir(root, doc["level"], doc["slug"], directory)


def write_manifest(
    level: str,
    slug: str,
    n: int,
    *,
    lesson_kind: str,
    state_dir: Path,
    repo_root: Path,
    plans_dir: Path,
    evidence_dir: Path,
    position: int,
    site_dir: Path | None = None,
    previous_attempt: dict[str, Any] | None = None,
    adapt_sha256: str | None = None,
) -> tuple[dict[str, Any], str]:
    root = repo_root.resolve()
    canonical_state = root / EVIDENCE_ROOT / level / "_state" / slug
    canonical_pages = root / "site/src/content/docs" / level / slug
    canary = canary_state_dir(root, level, slug, state_dir)
    expected_pages = canary / "site" if canary else canonical_pages
    page_dir = site_dir or expected_pages
    expected_paths = (
        (plans_dir, root / "curriculum/l2-uk-en/lesson-plans" / level),
        (evidence_dir, root / "curriculum/l2-uk-en/evidence" / level),
        (state_dir, canary or canonical_state),
        (page_dir, expected_pages),
    )
    for path, expected in expected_paths:
        if path.resolve() != expected.resolve():
            raise ManifestInputError(path, "digest_path_mismatch", root)
    boundary: str | Path = EVIDENCE_ROOT
    if canary:
        if canary.resolve() != canary or page_dir.resolve() != expected_pages or previous_attempt is not None:
            raise ManifestInputError(state_dir, "canary_review_layout_invalid", root)
        boundary = canary.relative_to(root)
    else:
        # Validate the current published lesson as well as the reviewer's prior-lesson digest.
        build_digest(level, slug, n + 1, repo_root=root)
    digest_doc = build_digest(level, slug, n, repo_root=root)
    if canary:
        digest_path = checked_existing_path(root, canary / f"digest-upto-{n}.yaml", boundary)
        lock.write(digest_path, lock.yaml_bytes(digest_doc))
    else:
        digest_path, _ = write_digest(digest_doc, repo_root=root)
    page = page_dir / f"{n}.mdx"
    plan_path = plans_dir / f"{slug}.yaml"
    lock_path = (canonical_state if canary else state_dir) / "lessons.lock.yaml"
    gate_path = state_dir / f"lesson-{n}.gates.yaml"
    from scripts.build.fresh.prompt import BAND_CARD_MAP

    card_name = BAND_CARD_MAP.get(level.lower().split("-")[0], "b1plus")
    card_path = checked_existing_path(root, root / "docs/style-cards" / f"{card_name}.md", "docs/style-cards")
    sidecar_path = checked_existing_path(root, root / "docs/style-cards" / f"{card_name}.sha256", "docs/style-cards")
    if not sidecar_path.is_file():
        raise ManifestInputError(sidecar_path, "style card sidecar missing", root)
    expected = sidecar_path.read_text(encoding="utf-8").strip().split()
    if not card_path.is_file() or not expected or expected[0] != sha256(card_path):
        raise ManifestInputError(sidecar_path, "style card sidecar mismatch", root)
    lock_path = checked_existing_path(root, lock_path, "curriculum/l2-uk-en/evidence")
    lock_doc = yaml.safe_load(lock_path.read_text(encoding="utf-8"))
    entry = next((item for item in lock_doc["lessons"] if item["n"] == n), None)
    if not entry or not entry.get("entry_sha256"):
        raise ValueError(f"missing lesson lock entry {n}: {lock_path}")
    upstream_dir = canonical_pages if canary else page_dir
    upstream = [{"n": k, **_input(upstream_dir / f"{k}.mdx", root)} for k in range(1, n)]
    state = planned_state(level, position, n, allow_missing_prior=True, plans_dir=plans_dir, evidence_dir=evidence_dir)
    state_path = checked_existing_path(root, state_dir / f"lesson-{n}.learner-state.yaml", boundary)
    plan_doc = yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    plan_lessons = plan_doc.get("lessons", []) if isinstance(plan_doc, dict) else []
    plan_lesson = next((item for item in plan_lessons if isinstance(item, dict) and item.get("n") == n), None)
    plan_lesson_kind = plan_lesson.get("kind") if isinstance(plan_lesson, dict) else None
    try:
        immersion = lesson_immersion_payload(level, position, n, state, lesson_kind=plan_lesson_kind)
    except Exception as err:
        raise ManifestInputError(state_path, f"immersion rule unavailable ({err})", root) from err
    state_input = materialize_learner_state(state_path, learner_state_document(state, immersion), root)
    if canary:
        page = checked_existing_path(root, page, boundary)
        gate_path = checked_existing_path(root, gate_path, boundary)
    lesson_input = _input(page, root)
    provenance_path = checked_existing_path(root, state_dir / f"lesson-{n}.provenance.yaml", boundary)
    provenance_input = _input(provenance_path, root)
    if adapt_sha256 is not None:
        provenance = yaml.safe_load(provenance_path.read_bytes())
        pin = provenance["adapt"]["selection"]
        if pin["sha256"] != adapt_sha256 or verify_selection_pin(root, slug, n, pin) != adapt_sha256:
            raise ManifestInputError(provenance_path, "adapt_input_hash_mismatch", root)
    previous_doc: dict[str, Any] | None = None
    diff_input: dict[str, str] | None = None
    if previous_attempt is not None:
        previous_doc, diff_bytes = _previous_attempt_inputs(
            previous_attempt, level=level, slug=slug, n=n, state_dir=state_dir, root=root, page=page
        )
        diff_input = _input(_write_diff(root, state_dir, n, previous_doc["attempt_id"], diff_bytes), root)
    _keep_lesson_snapshot(root, state_dir, n, page, lesson_input, boundary)
    lesson_slice = project_lesson_slice(root, level, slug, n, lock_path)
    if lesson_slice["lessons_lock"]["entry"]["entry_sha256"] != entry["entry_sha256"]:
        raise ManifestInputError(lock_path, "lessons lock changed while the manifest was written", root)
    slice_input = _write_lesson_slice(root, state_dir, n, lesson_slice, boundary)
    doc = {
        "manifest_schema": MANIFEST_SCHEMA,
        "kind": "lesson",
        "level": level,
        "slug": slug,
        "lesson": n,
        "lesson_kind": lesson_kind,
        "recap": lesson_kind == "recap",
        "review_eligible": True,
        "blocked_by": [],
        "inputs": {
            "slice": slice_input,
            "learner_state": state_input,
            "lesson": lesson_input,
            "provenance": provenance_input,
            "activity_data": [_input(path, root) for path in _activity_imports(page, root)],
            "gate_report": _input(gate_path, root),
            "style_card": _input(card_path, root),
            "decisions": _input(plans_dir / "_decisions.yaml", root),
        },
        "lesson_lock_entry": {
            "path": lock_path.resolve().relative_to(root).as_posix(),
            "lesson": n,
            "entry_sha256": entry["entry_sha256"],
        },
        "learner_state": {"sha256": learner_state_sha256(state), "source": "planned_state"},
        "module_digest": _input(digest_path, root),
        "digest_generator_version": GENERATOR_VERSION,
        "upstream_lessons": upstream,
        "previous_attempt": previous_doc,
        "diff": diff_input,
    }
    Draft202012Validator(
        json.loads(checked_existing_path(SCHEMA.parents[1], SCHEMA, "schemas").read_text(encoding="utf-8"))
    ).validate(doc)
    content = lock.yaml_bytes(doc)
    digest = hashlib.sha256(content).hexdigest()
    history = checked_existing_path(
        root, state_dir / "manifests" / f"lesson-{n}" / f"{digest}.yaml", boundary
    )
    if history.exists():
        if history.read_bytes() != content:
            raise ValueError(f"content-addressed manifest collision: {history}")
    else:
        lock.atomic_write(history, content)
    current, sidecar, error = current_paths(state_dir, n)
    current = checked_existing_path(root, current, boundary)
    sidecar = checked_existing_path(root, sidecar, boundary)
    error = checked_existing_path(root, error, boundary)
    lock.atomic_write(current, content)
    lock.atomic_write(sidecar, f"{digest}\n".encode("ascii"))
    error.unlink(missing_ok=True)
    return doc, digest


def write_manifest_error(state_dir: Path, n: int, reason: str, path: str, at: str) -> dict[str, Any]:
    current, sidecar, error = current_paths(state_dir, n)
    current.unlink(missing_ok=True)
    sidecar.unlink(missing_ok=True)
    doc = {
        "check": 12, "reason": public_diagnostic(reason, SCHEMA.parents[1]),
        "path": path, "layer": "engine", "at": at,
    }
    lock.atomic_write(error, lock.yaml_bytes(doc))
    return doc
