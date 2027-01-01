"""Public writer entry points preserve transactions and close before lock release."""

import ast
import collections
import contextlib
import hashlib
import importlib.util
import json
import re
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from lu_machinery.lib.readonly_sqlite import import_named_module
from lu_machinery.storage import generations, topology

from scripts.ingest import dictionary_ingest as writer

REPO = Path(__file__).resolve().parents[2]


class Adapter:
    source = "fixture"

    def __init__(self):
        self.connection = None

    def parse(self, text):
        return [text]

    def ensure_schema(self, connection):
        self.connection = connection
        connection.execute("CREATE TABLE IF NOT EXISTS proof(value TEXT)")

    def insert_row(self, connection, row):
        connection.execute("INSERT INTO proof VALUES (?)", (row,))
        return True

    def rebuild_fts(self, connection):
        pass


def test_public_cli_help_exposes_creation_declarations(capsys):
    with pytest.raises(SystemExit) as stopped:
        writer.main(["--help"])
    assert stopped.value.code == 0
    help_text = capsys.readouterr().out
    assert "--db-role {active,staging,shadow}" in help_text
    assert "--create-db" in help_text


def test_public_ingest_requires_declared_creation_and_dry_run_creates_nothing(tmp_path):
    path = tmp_path / "output.db"
    source = tmp_path / "input.txt"
    source.write_text("preserved")
    with pytest.raises(ValueError, match="store_missing"):
        writer.ingest(Adapter(), source, path, dry_run=False, force=False)
    assert not path.exists()
    writer.ingest(Adapter(), source, path, dry_run=True, force=False, db_role="staging", create=True)
    assert not path.exists()
    writer.ingest(Adapter(), source, path, dry_run=False, force=False, db_role="staging", create=True)
    writer.ingest(Adapter(), source, path, dry_run=False, force=False)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT value FROM proof").fetchall() == [("preserved",), ("preserved",)]


def _select_delete_generation(selector):
    """Point ``selector`` at one held DELETE-mode generation with its published receipt: the published store layout."""
    directory = selector.parent / generations.GENERATIONS_DIRNAME
    directory.mkdir(parents=True)
    seed = directory / "seed.db"
    with contextlib.closing(sqlite3.connect(seed)) as connection:
        connection.execute("CREATE TABLE seed(value TEXT)")
        connection.commit()
    content = seed.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    generation = directory / generations.generation_name(digest, datetime(2026, 1, 1, tzinfo=UTC))
    # Hold the ordinary seed. hold_database refuses the path once it has a generation name.
    generations.hold_database(seed)
    seed.rename(generation)
    receipt = {
        "schema": generations.RECEIPT_SCHEMA,
        "generation": generation.name,
        "previous": None,
        "sha256": digest,
        "size_bytes": len(content),
        "published_at": "2026-01-01T00:00:00Z",
        "mode": "bootstrap",
        "state": "published",
    }
    generations.receipt_path(generation).write_text(json.dumps(receipt), encoding="utf-8")
    selector.symlink_to(f"{generations.GENERATIONS_DIRNAME}/{generation.name}")


def test_live_writer_connection_closes_before_lock_release(tmp_path, monkeypatch):
    root = tmp_path / "primary"
    (root / ".git").mkdir(parents=True)
    (root / "data").mkdir()
    path = root / "data" / "sources.db"
    _select_delete_generation(path)
    # The store's free-space margins are machinery settings; this store is a few kilobytes.
    monkeypatch.setenv("LU_EVIDENCE_FREE_DISK_FLOOR_BYTES", "0")
    monkeypatch.setenv("LU_SOURCES_STAGE_GROWTH_BYTES", "0")
    monkeypatch.delenv(generations.ENV_WRITER_FD, raising=False)
    monkeypatch.delenv(generations.ENV_WRITER_SELECTOR, raising=False)
    source = tmp_path / "input.txt"
    source.write_text("committed")
    monkeypatch.setattr(topology, "live_store_path", lambda: path)
    monkeypatch.setattr(writer, "__file__", str(root / "scripts/ingest/dictionary_ingest.py"))
    adapter = Adapter()

    @contextlib.contextmanager
    def observed(request):
        with generations.store_writer(request) as selected:
            yield selected
            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                adapter.connection.execute("SELECT 1")
    monkeypatch.setattr(writer, "store_writer", observed)
    writer.ingest(adapter, source, path, dry_run=False, force=False)
    from lu_machinery.lib.readonly_sqlite import open_readonly

    with open_readonly(path) as connection:
        assert connection.execute("SELECT value FROM proof").fetchall() == [("committed",)]


def _esum_cli(module, role, inputs):
    """The ESUM CLI checks its input file before loading, so the census needs one that exists."""
    jsonl = inputs / "e.jsonl"
    jsonl.write_text("", encoding="utf-8")
    return module.main(["--jsonl", str(jsonl), "--db-role", role])


def _discover_target_sites():
    """Find every use of ``ExplicitStoreWriteTarget`` under scripts/, by (repo-relative path, enclosing function).

    Returns ``(calls, indirect)`` counters. A *call* is the constructor (bare name, ``module.name`` or a
    ``from ... import ... as`` alias) called directly. Anything else that names it, such as an assignment to another
    name, ``getattr``, ``partial``, an annotation, or a string (adjacent literals are joined by the parser), is an
    *indirect* use: calls through the new name are invisible, so the census refuses it. A file is skipped only when the
    name cannot occur in it even after adjacent string literals are joined. Import statements themselves do not count.
    """
    calls, indirect = collections.Counter(), collections.Counter()
    for path in sorted((REPO / "scripts").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        # Parsing every script costs a minute; skip a file only when no spelling of the name can occur in it, so the
        # quotes, spaces and line continuations that split adjacent string literals are dropped before the search.
        if "ExplicitStoreWriteTarget" not in re.sub(r"[\s'\"\\]+", "", text):
            continue
        tree = ast.parse(text)
        names = {"ExplicitStoreWriteTarget"} | {
            alias.asname for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
            for alias in node.names if alias.name == "ExplicitStoreWriteTarget" and alias.asname}
        stack = []

        def named(node, names=names):
            return (getattr(node, "id", None) in names or getattr(node, "attr", None) in names
                    or (isinstance(node, ast.Constant) and node.value in names))

        def visit(node, path=path, stack=stack, named=named):
            scope = isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
            if scope:
                stack.append(node.name)
            key = (path.relative_to(REPO).as_posix(), ".".join(stack))
            if isinstance(node, ast.Call) and named(node.func):
                calls[key] += 1
                children = [*node.args, *node.keywords]
            else:
                if named(node):
                    indirect[key] += 1
                children = list(ast.iter_child_nodes(node))
            for child in children:
                visit(child)
            if scope:
                stack.pop()

        visit(tree)
    return calls, indirect


# Sites that always pass a fixed role and a required location, so no omitted --db can drop the role.
# Each exemption covers exactly this many uses, so a second use in the same function still fails the census.
UNCONDITIONAL_TARGET_SITES = {("scripts/rag/vesum_reingest.py", "build_shadow_database"): 1}

# One entry per call site found by ``_discover_target_sites`` (#13614, #13619):
# (module, enclosing function, how to call it with no explicit store for ``role``, input directory ``t``).
# A new site fails the census until it is listed here, and listing it runs its guard.
EXPLICIT_TARGET_SITES = {
    "extract_cognate_forms": ("scripts.etymology.extract_cognate_forms", "extract_database",
                              lambda m, r, t: m.extract_database(None, t / "t.json", db_role=r)),
    "recover_latin_cognates": ("scripts.etymology.recover_latin_cognates", "recover_database",
                               lambda m, r, t: m.recover_database(None, db_role=r)),
    "antonenko_full_book": ("scripts.ingest.antonenko_full_book_ingest", "_run",
                            lambda m, r, t: m._run(db_path=None, dry_run=False, force=False, db_role=r)),
    "backfill_lesson_sections": ("scripts.ingest.backfill_lesson_sections", "main",
                                 lambda m, r, t: m.main(["--db-role", r])),
    "backfill_school_textbook_orphans": ("scripts.ingest.backfill_school_textbook_orphans", "main",
                                         lambda m, r, t: m.main(["--db-role", r])),
    "dictionary_ingest": ("scripts.ingest.dictionary_ingest", "ingest",
                          lambda m, r, t: m.ingest(Adapter(), t / "in.txt", None, dry_run=False, force=False, db_role=r)),
    "esum_load": ("scripts.ingest.esum_load", "load_esum", lambda m, r, t: m.load_esum(t / "e.jsonl", None, db_role=r)),
    "esum_load_cli": ("scripts.ingest.esum_load", "load_esum", lambda m, r, t: _esum_cli(m, r, t)),
    "goroh_etymology": ("scripts.ingest.goroh_etymology_ingest", "ingest_goroh_etymology",
                        lambda m, r, t: m.ingest_goroh_etymology(None, [], refresh=False, dry_run=False, sleep_s=0,
                                                                 user_agent="test", timeout=1, max_text_chars=1,
                                                                 db_role=r)),
    "incremental_historical": ("scripts.ingest.incremental_historical_source_ingest", "ingest",
                               lambda m, r, t: m.ingest(db_path=None, jsonl_path=t / "h.jsonl",
                                                        coverage_receipt_path=t / "c.json",
                                                        output_receipt_path=t / "o.json", db_role=r)),
    "incremental_textbook": ("scripts.ingest.incremental_textbook_ingest", "ingest",
                             lambda m, r, t: m.ingest([], db_path=None, dry_run=False, db_role=r)),
    "incremental_textbook_quarantine": ("scripts.ingest.incremental_textbook_ingest", "quarantine_native_anomaly_chunks",
                                        lambda m, r, t: m.quarantine_native_anomaly_chunks(
                                            audit_path=t / "a.json", chunks_root=t, quarantine_dir=t / "q",
                                            db_path=None, dry_run=False, db_role=r)),
    "ohoiko_books": ("scripts.ingest.ohoiko_books_ingest", "main",
                     lambda m, r, t: m.main(["--book", sorted(m.BOOKS)[0], "--db-role", r])),
    "ohoiko_to_jsonl": ("scripts.ingest.ohoiko_to_jsonl", "ingest_jsonl",
                        lambda m, r, t: m.ingest_jsonl(t / "x.jsonl", db_path=None, force=False, db_role=r)),
    "ohoiko_verbs": ("scripts.ingest.ohoiko_verbs_ingest", "main", lambda m, r, t: m.main(["--db-role", r])),
    "puls_ingest": ("scripts.ingest.puls_ingest", "ingest_puls",
                    lambda m, r, t: m.ingest_puls(t / "entries.jsonl", None, db_role=r)),
    "slovnyk_me_words": ("scripts.ingest.slovnyk_me_ingest", "ingest_words",
                         lambda m, r, t: m.ingest_words(None, [], dictionaries=[], dry_run=False, sleep_s=0,
                                                        user_agent="test", max_text_chars=1, db_role=r)),
    "slovnyk_me_staging": ("scripts.ingest.slovnyk_me_ingest", "ingest_staging",
                           lambda m, r, t: m.ingest_staging(None, t / "staging.db", dry_run=False, db_role=r)),
    "slovnyk_me_cache": ("scripts.ingest.slovnyk_me_ingest", "ingest_cache",
                         lambda m, r, t: m.ingest_cache(None, t / "cache", words=[], dictionaries=None,
                                                        dry_run=False, db_role=r)),
    "sum20_official": ("scripts.ingest.sum20_official_ingest", "ingest_wordids", lambda m, r, t: m.ingest_wordids(None, db_role=r)),
    "sum20_quarantine": ("scripts.ingest.sum20_quarantine_unverified", "quarantine",
                         lambda m, r, t: m.quarantine(None, apply=True, db_role=r)),
    "sum20_quarantine_check": ("scripts.ingest.sum20_quarantine_unverified", "quarantine",
                               lambda m, r, t: m.quarantine(None, apply=False, db_role=r)),
    "ulp_lesson_notes": ("scripts.ingest.ulp_lesson_notes_ingest", "_run_book",
                         lambda m, r, t: m._run_book(next(iter(m.BOOKS.values())), db_path=None, dry_run=False,
                                                     force=False, db_role=r)),
    "ulp_to_jsonl": ("scripts.ingest.ulp_to_jsonl", "ingest_jsonl",
                     lambda m, r, t: m.ingest_jsonl(t / "x.jsonl", db_path=None, force=False, db_role=r)),
    "wiktionary_etymology": ("scripts.ingest.wiktionary_etymology_ingest", "ingest_wiktionary_etymology",
                             lambda m, r, t: m.ingest_wiktionary_etymology(None, t / "dump", [], refresh=False,
                                                                           dry_run=False, max_text_chars=1,
                                                                           db_role=r)),
    "fetch_ulif_homonyms_parse": ("scripts.lexicon.runner.fetch_ulif_homonyms", "main",
                                  lambda m, r, t: m.main(["parse", "--state-dir", str(t / "state"), "--db-role", r])),
    "migration_author_uk": ("scripts/migrations/2026-05-15-add-author-uk-to-textbooks.py", "main",
                            lambda m, r, t: m.main(["--db-role", r])),
    "migration_subject": ("scripts/migrations/2026-07-06-add-subject-to-textbooks.py", "main",
                          lambda m, r, t: m.main(["--db-role", r])),
    "activate_vesum": ("scripts.rag.activate_vesum_db", "activate_database",
                       lambda m, r, t: m.activate_database(t / "shadow.db", None, db_role=r)),
    "rollback_vesum": ("scripts.rag.activate_vesum_db", "rollback_database",
                       lambda m, r, t: m.rollback_database(t / "backup.db", target_path=None, db_role=r)),
    "literary_source_url": ("scripts.rag.migrate_add_literary_source_url", "run_migration",
                            lambda m, r, t: m.run_migration(None, db_role=r)),
    "scrape_wikisource": ("scripts.rag.scrape_wikisource", "ingest_jsonl",
                          lambda m, r, t: m.ingest_jsonl(t / "x.jsonl", None, db_role=r)),
}


def _site_path(name):
    return name if name.endswith(".py") else name.replace(".", "/") + ".py"


def _site_module(name, monkeypatch):
    if not name.endswith(".py"):
        return import_named_module(name)
    spec = importlib.util.spec_from_file_location(f"_explicit_target_{Path(name).stem.replace('-', '_')}", REPO / name)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


DISCOVERED_TARGET_SITES, INDIRECT_TARGET_USES = _discover_target_sites()
# An entry keyed ``*_cli`` or ``*_check`` is a second way into an already listed site, so it covers no extra call.
LISTED_TARGET_SITES = collections.Counter(
    (_site_path(module), function) for key, (module, function, _call) in EXPLICIT_TARGET_SITES.items()
    if not key.endswith(("_cli", "_check")))
# Discovered sites nobody listed, and every indirect use, become cases of their own, so a site without its guard run fails here.
UNLISTED_TARGET_SITES = [
    *(f"unlisted {path}::{function}" for (path, function), count in sorted(DISCOVERED_TARGET_SITES.items())
      if count > LISTED_TARGET_SITES[(path, function)] + UNCONDITIONAL_TARGET_SITES.get((path, function), 0)),
    *(f"indirect {path}::{function}" for path, function in sorted(INDIRECT_TARGET_USES))]


@pytest.mark.parametrize("role", ["staging", "shadow", "active"])
@pytest.mark.parametrize("site", sorted(EXPLICIT_TARGET_SITES) + UNLISTED_TARGET_SITES)
def test_non_active_role_without_explicit_store_is_refused_before_store_selection(site, role, tmp_path, monkeypatch,
                                                                                  capsys):
    """Defect class: a non-active Sources role without --db writes to a store the caller did not name.

    Without an explicit location machinery drops the role and selects the active store (LU_SOURCES_DB or the
    primary checkout), so a staging or shadow request must refuse before any store is selected; an active
    request without --db keeps selecting the configured store.
    """
    # Scratch stores only: any selection that escaped the spy would land here, never on a live store.
    monkeypatch.setenv(topology.STORE_FILES["sources"][1], str(tmp_path / "scratch-sources.db"))
    monkeypatch.setenv(topology.STORE_FILES["vesum"][1], str(tmp_path / "scratch-vesum.db"))
    assert all(DISCOVERED_TARGET_SITES[key] >= count for key, count in UNCONDITIONAL_TARGET_SITES.items()), (
        "stale UNCONDITIONAL_TARGET_SITES entry")
    assert site in EXPLICIT_TARGET_SITES, (
        f"{site}: call ExplicitStoreWriteTarget directly and list that call in EXPLICIT_TARGET_SITES with a call "
        "that omits --db; an indirect use (assignment, getattr, partial, annotation, string) is refused")
    module_name, function, call = EXPLICIT_TARGET_SITES[site]
    assert (_site_path(module_name), function) in DISCOVERED_TARGET_SITES, f"{site}: no such target site (stale entry)"
    module = _site_module(module_name, monkeypatch)
    selections = []

    def observe(store, *args, target=None, **kwargs):
        selections.append(target)
        return topology.StoreRefusal(store, "selection_observed")

    selector = "resolve_store_for_write" if module_name.endswith("activate_vesum_db") else "_prepare_store_write_target"
    monkeypatch.setattr(module, selector, observe)
    try:
        call(module, role, tmp_path)
        message = capsys.readouterr().err
    except SystemExit as stopped:
        message = f"{stopped.code} {capsys.readouterr().err}"
    except Exception as error:  # each site reports its refusal through its own error type
        message = str(error)
    if role == "active":
        assert "requires explicit" not in message
        assert selections in ([], [None])
    else:
        assert f"--db-role {role} requires explicit" in message
        assert selections == []
