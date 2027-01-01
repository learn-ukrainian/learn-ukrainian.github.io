"""RB-1 §9 structural SQLite boundary over scripts/ (#9609).

No caller/path dataflow analysis: constructors cannot be referenced outside
explicit writer files and the single tested reader helper. Code built from
strings (exec) is out of scope. Tests build their own fixture DBs; a separate
regression checks the shared pytest hook forbids real data/*.db writable opens.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import subprocess
import sys
import threading
import uuid
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
from lu_machinery.common import repo_root
from lu_machinery.common.repo_root import machinery_path
from lu_machinery.hygiene import lint_source_db_writable_connects as lint
from lu_machinery.ops import product_entry

import scripts

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.repo_wide
def test_repo_has_no_unallowlisted_writable_source_db_connect():
    violations, unreadable = lint.find_violations()
    assert violations == [], "\n".join(violations)
    skipped = subprocess.run(
        ["git", "ls-files", "-t", "--", "scripts"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    ).stdout.splitlines()
    assert set(unreadable) <= {line[2:] for line in skipped if line.startswith("S ")}, unreadable


@pytest.mark.parametrize("entry", lint.load_scan_allowlist(REPO_ROOT), ids=lambda entry: entry.path)
def test_allowlisted_references_have_pinned_counts_and_declared_targets(entry):
    source = (machinery_path(entry.path.removeprefix("lu_machinery/")) if entry.path.startswith("lu_machinery/") else REPO_ROOT / entry.path).read_text()
    assert len(lint.classify_source(source, entry.path)) == entry.reference_count
    assert entry.reason.strip()
    if entry.kind == "writer":
        assert entry.target_db and entry.calls
        assert lint.writer_target_violations(source, entry) == []
    elif entry.kind == "store_resolver":
        assert entry.path == "lu_machinery/storage/topology.py"
        assert set(entry.functions) == {"resolve_store", "resolve_active_sources_db", "resolve_store_for_write", "_prepare_store_write_target"}
        assert entry.reference_count == 0
    else:
        assert entry.kind in {"reader_pending_migration_9662", "fixture_factory", lint.CONFIGURED_ENTRY_POINT_KIND}
        assert entry.target_db is None
        calls = [
            ast.unparse(n)
            for n in ast.walk(ast.parse(source))
            if isinstance(n, ast.Call) and ast.unparse(n.func) == "sqlite3.connect"
        ]
        assert calls == list(entry.calls)
        if entry.kind == lint.CONFIGURED_ENTRY_POINT_KIND:
            pinned = lint.CONFIGURED_ENTRY_POINTS[entry.path]
            assert entry.reference_count == pinned[0]
            assert [finding.snippet for finding in lint.classify_source(source, entry.path)] == [pinned[1]]


def test_configured_entry_point_kind_names_only_the_helper():
    """The kind pins one import site, the shared helper's; the helper runs from the installed release (#13032)."""
    configured = [entry.path for entry in lint.load_scan_allowlist(REPO_ROOT) if entry.kind == lint.CONFIGURED_ENTRY_POINT_KIND]
    assert configured == []
    assert lint.CONFIGURED_ENTRY_POINTS == {
        "lu_machinery/ops/product_entry.py": (1, "return _in_this_checkout(name, importlib.import_module(name), scripts_dir)"),
    }


FORBIDDEN = (
    [
        f"import {module}\nvalue = {module}.{name}"
        for module in sorted(lint.SQLITE_MODULES)
        for name in sorted(lint.CONSTRUCTORS)
    ]
    + [
        f"import {module} as db\nvalue = db.{name}"
        for module in sorted(lint.SQLITE_MODULES)
        for name in sorted(lint.CONSTRUCTORS)
    ]
    + [
        f"from {module} import {name} as hidden"
        for module in sorted(lint.SQLITE_MODULES)
        for name in sorted(lint.CONSTRUCTORS)
    ]
    + [f"import {module} as db\ngetattr(db, name)" for module in sorted(lint.SQLITE_MODULES)]
    + [
        "from sqlite3 import dbapi2 as db\nfactory = db.Connection",
        "import sqlite3 as db\nfactory = db.dbapi2.connect",
        "import sqlite3 as db\nalias = db\nfactory = alias.dbapi2.Connection",
        'import sqlite3\nfactory = sqlite3.connect\nfactory("other.db")',
        "import sqlite3\nclass Reader(sqlite3.Connection): pass",
        "import sqlite3\ndef reader() -> sqlite3.Connection: pass",
        "import sqlite3\nreader(sqlite3.connect)",
        "import sqlite3\ndef reader(): return sqlite3.connect",
        'import sqlite3\nmodules = [sqlite3]\nmodules[0].connect("other.db")',
        'import sqlite3\nAlias = sqlite3\nAlias.connect("other.db")',
        "from sqlite3 import *",
        "from lu_machinery.lib.readonly_sqlite import sqlite3 as db; db.connect(path)",
        "import anywhere as m; m.sqlite3.connect(path)",
        "import anywhere as m; db = m.sqlite3; db.connect(path)",
        'import sys; sys.modules["sqlite3"].connect(path)',
        'import sys as s; db = s.modules["sqlite3"]; db.connect(path)',
        'import pkgutil; pkgutil.resolve_name("sqlite3:connect")(path)',
        'import pkgutil as p; p.resolve_name("sqlite3:Connection")(path)',
        'from pkgutil import resolve_name as r; r("sqlite3:connect")(path)',
        'import pkgutil; pkgutil.resolve_name("sqli" + "te3:connect")(path)',
        'import importlib\nimportlib.import_module("sqli" + "te3").connect(path)',
        "import importlib\ndb = importlib.import_module(name)\ndb.connect(path)",
        'import importlib\ndb = importlib.import_module("sqlite3")\ndb.Connection(path)',
        'import sqlite3\nconn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)',
        'import sqlite3\nconn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)',
        'import sqlite3\nconn = sqlite3.connect("cache.db")',
        'import sqlite3\nclass Outer:\n class Reader:\n  def read(self, path="cache.db"):\n   return sqlite3.connect(path)\n Reader = Reader()\nOuter.Reader.read("sources.db")',
    ]
    + [
        f"{loader}({module!r})"
        for loader in ("__import__", "importlib.import_module")
        for module in sorted(lint.SQLITE_MODULES)
    ]
    + [
        'import importlib as loader\nloader.import_module("sqlite3")',
        'from importlib import import_module as loader\nloader("_sqlite3")',
        'from builtins import __import__ as loader\nname = "sqlite3"\nloader(name)',
        'import builtins as loader\nname = "_sqlite3"\nloader.__import__(name)',
    ]
    + [
        # The configured-entry-point helper, plain, aliased or qualified, with a constant SQLite name.
        'from lu_machinery.ops.product_entry import load_configured_module\nload_configured_module("sqlite3:connect")',
        'from lu_machinery.ops.product_entry import load_configured_module as load\nload("scripts.lib.sqlite3")',
        'import lu_machinery.ops.product_entry as entry\nentry.load_configured_module(name="sqlite3.dbapi2")',
        'from lu_machinery.ops import product_entry\ndb = product_entry.load_configured_module("_sqlite3")\ndb.connect(path)',
        'from lu_machinery.ops.product_entry import load_configured_module as load\ndb = load("sqlite3:x")\ndb.Connection',
    ]
)


@pytest.mark.parametrize("source", FORBIDDEN)
def test_any_constructor_reference_fails_in_injected_scripts(source, tmp_path):
    path = tmp_path / "scripts" / "injected.py"
    path.parent.mkdir()
    path.write_text(source)
    violations, unreadable = lint.find_violations(tmp_path, allowlist=())
    assert unreadable == []
    assert violations and all("scripts/injected.py:" in finding for finding in violations)


@pytest.mark.parametrize(
    "source",
    [
        "import sqlite3\nrow = sqlite3.Row\nraise sqlite3.OperationalError()",
        'import importlib\nmodule = importlib.import_module("json")',
        "from lu_machinery.lib.readonly_sqlite import open_readonly\nconn = open_readonly(path)",
        'def connect(path): pass\nconnect("cache.db")',
        '# sqlite3.connect(path)\nexample = "sqlite3.Connection"',
        # The helper refuses SQLite names, so a configured name is not a finding.
        "from lu_machinery.ops.product_entry import load_configured_module\nhooks = load_configured_module(name)\nhooks.connect(path)",
        "from lu_machinery.ops.product_entry import load_configured_module as load\nhooks = load(name=config['module'])",
        "import lu_machinery.ops.product_entry as entry\nhooks = entry.load_configured_module(name)",
        "from lu_machinery.ops import product_entry\nproduct_entry.load_configured_module('lu_machinery.review.hooks')",
    ],
)
def test_unrelated_syntax_passes(source):
    assert lint.classify_source(source, "scripts/reader.py") == []


def test_configured_entry_point_pin_rejects_other_files_and_extra_sites(tmp_path, monkeypatch):
    """Constructor rejection stays everywhere but the helper's one pinned call site."""
    import json

    helper = Path(product_entry.__file__).read_text()
    (tmp_path / "lu_machinery" / "ops").mkdir(parents=True)
    pinned = lint.AllowedReference("lu_machinery/ops/product_entry.py", 1, lint.CONFIGURED_ENTRY_POINT_KIND, None, "fixture")
    (tmp_path / "lu_machinery/ops/product_entry.py").write_text(helper)
    assert lint.find_violations(tmp_path, (pinned,)) == ([], [])
    # Without its entry, the helper's own import is a finding.
    assert lint.find_violations(tmp_path, ())[0]
    # A second import site, or a changed one, in the pinned file fails.
    (tmp_path / "lu_machinery/ops/product_entry.py").write_text(helper + "\n\ndef extra(n):\n    return importlib.import_module(n)\n")
    assert any("pinned 1 references, found 2" in v for v in lint.find_violations(tmp_path, (pinned,))[0])
    (tmp_path / "lu_machinery/ops/product_entry.py").write_text(helper.replace("importlib.import_module(name)", "importlib.import_module(name + '')"))
    assert any("differs from the pinned call site" in v for v in lint.find_violations(tmp_path, (pinned,))[0])
    # The same code in another file stays a finding, and the kind cannot name that file.
    (tmp_path / "lu_machinery/ops/product_entry.py").write_text(helper)
    (tmp_path / "lu_machinery" / "copy.py").write_text(helper)
    other = lint.AllowedReference("lu_machinery/copy.py", 1, lint.CONFIGURED_ENTRY_POINT_KIND, None, "fixture")
    assert any("lu_machinery/copy.py:" in v for v in lint.find_violations(tmp_path, (pinned,))[0])
    assert any("lu_machinery/copy.py: configured entry point differs" in v for v in lint.find_violations(tmp_path, (pinned, other))[0])
    manifest = tmp_path / "allowlist.json"
    monkeypatch.setattr(lint, "REFERENCE_MANIFEST", manifest)
    row = {"path": "lu_machinery/ops/product_entry.py", "reference_count": 1, "kind": lint.CONFIGURED_ENTRY_POINT_KIND,
           "target_db": None, "reason": "fixture"}
    manifest.write_text(json.dumps([row]))
    assert [entry.path for entry in lint.load_allowlist()] == ["lu_machinery/ops/product_entry.py"]
    for change in ({"path": "lu_machinery/copy.py"}, {"reference_count": 2}, {"target_db": "sources.db"},
                   {"calls": ["sqlite3.connect(path)"]}, {"functions": ["load_configured_module"]}):
        manifest.write_text(json.dumps([{**row, **change}]))
        with pytest.raises(ValueError, match="invalid"):
            lint.load_allowlist()


@pytest.mark.parametrize("kind", ["writer", "reader_pending_migration_9662"])
def test_new_connect_in_allowlisted_file_fails_even_on_same_line(tmp_path, kind):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    source = 'import sqlite3\nsqlite3.connect("output.db")'
    path = scripts / "existing.py"
    path.write_text(source)
    entry = lint.AllowedReference(
        "scripts/existing.py",
        1,
        kind,
        "output.db" if kind == "writer" else None,
        "synthetic fixture",
        ("sqlite3.connect('output.db')",),
    )
    assert lint.find_violations(tmp_path, (entry,)) == ([], [])
    path.write_text(source + '; sqlite3.connect("sources.db")')
    violations, unreadable = lint.find_violations(tmp_path, (entry,))
    assert unreadable == []
    assert any("pinned 1 references, found 2" in v for v in violations)


def test_writer_retargeting_fails_without_count_increase(tmp_path):
    (tmp_path / "scripts").mkdir()
    path = tmp_path / "scripts" / "writer.py"
    path.write_text('import sqlite3\nsqlite3.connect("sources.db")')
    entry = lint.AllowedReference(
        "scripts/writer.py", 1, "writer", "output.db", "fixture", ("sqlite3.connect('output.db')",)
    )
    assert lint.find_violations(tmp_path, (entry,))[0]


def test_stale_entry_and_unreadable_script_fail(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "broken.py").write_text("def invalid(")
    entry = lint.AllowedReference("scripts/missing.py", 1, "reader_pending_migration_9662", None, "fixture")
    violations, unreadable = lint.find_violations(tmp_path, (entry,))
    assert violations == ["scripts/missing.py: stale reference allowlist entry"]
    assert unreadable == ["scripts/broken.py"]


def test_tests_are_not_script_exemptions(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "writer.py").write_text('import sqlite3\ndef factory(tmp_path): return sqlite3.connect(tmp_path / "sources.db")')
    assert lint.find_violations(tmp_path, ()) == ([], [])
    (tmp_path / "tests" / "writer.py").write_text('import sqlite3\ndef read(): return sqlite3.connect("data/sources.db")')
    assert any("raw_store_constructor" in v for v in lint.find_violations(tmp_path, ())[0])
    (tmp_path / "scripts" / "ingest").mkdir(parents=True)
    (tmp_path / "scripts" / "ingest" / "new.py").write_text('import sqlite3\nsqlite3.connect("sources.db")')
    assert lint.find_violations(tmp_path, ())[0]


def test_reader_boundary_has_one_open():
    tree = ast.parse(machinery_path(lint.READER_BOUNDARY.removeprefix("lu_machinery/")).read_text())
    assert sum(isinstance(n, ast.Call) and ast.unparse(n.func) == "sqlite3.connect" for n in ast.walk(tree)) == 1


@pytest.mark.parametrize("ignored", [False, True])
def test_scan_includes_untracked_injected_scripts(tmp_path, ignored):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, timeout=30)
    (tmp_path / "scripts").mkdir()
    if ignored:
        (tmp_path / ".gitignore").write_text("scripts/injected.py\n")
    (tmp_path / "scripts" / "injected.py").write_text('import sqlite3\nsqlite3.connect("sources.db")')
    assert lint.find_violations(tmp_path, ())[0]


def test_allowlist_schema_rejects_duplicates_and_unclassified_entries(tmp_path, monkeypatch):
    import json

    path = tmp_path / "allowlist.json"
    monkeypatch.setattr(lint, "REFERENCE_MANIFEST", path)
    entry = dict(
        path="scripts/x.py", reference_count=1, kind="reader_pending_migration_9662", target_db=None, reason="fixture"
    )
    path.write_text(json.dumps([entry, entry]))
    with pytest.raises(ValueError, match="duplicate"):
        lint.load_allowlist()
    for change in (
        {"kind": "unknown"},
        {"reference_count": 0},
        {"reason": ""},
        {"kind": "writer"},
        {"path": "scripts/../x.py"},
        {"target_db": "sources.db"},
    ):
        path.write_text(json.dumps([{**entry, **change}]))
        with pytest.raises(ValueError, match="invalid"):
            lint.load_allowlist()


# Existing source ingest/build/cache/migration writers; adding one requires an explicit inventory review.
SOURCE_INGEST_BUILD_WRITERS = {
    "scripts/audit/sum11_sovietization_scan.py",
    "scripts/etymology/extract_cognate_forms.py",
    "scripts/etymology/recover_latin_cognates.py",
    "scripts/ingest/antonenko_full_book_ingest.py",
    "scripts/ingest/apply_zno_annotations.py",
    "scripts/ingest/backfill_lesson_sections.py",
    "scripts/ingest/backfill_school_textbook_orphans.py",
    "scripts/ingest/dictionary_ingest.py",
    "scripts/ingest/esum_load.py",
    "scripts/ingest/goroh_etymology_ingest.py",
    "scripts/ingest/incremental_dmklinger_ingest.py",
    "scripts/ingest/incremental_historical_source_ingest.py",
    "scripts/ingest/incremental_textbook_ingest.py",
    "scripts/ingest/ohoiko_books_ingest.py",
    "scripts/ingest/ohoiko_to_jsonl.py",
    "scripts/ingest/ohoiko_verbs_ingest.py",
    "scripts/ingest/owned_books_ingest.py",
    "scripts/ingest/pohribnyi_pronunciation_ingest.py",
    "scripts/ingest/pravopys_2019_ingest.py",
    "scripts/ingest/private_teacher_lessons_ingest.py",
    "scripts/ingest/puls_ingest.py",
    "scripts/ingest/resource_catalogue_ingest.py",
    "scripts/ingest/slovnyk_me_ingest.py",
    "scripts/ingest/sum20_official_ingest.py",
    "scripts/ingest/sum20_quarantine_unverified.py",
    "scripts/ingest/ua_gec_ingest.py",
    "scripts/ingest/ulp_lesson_notes_ingest.py",
    "scripts/ingest/ulp_to_jsonl.py",
    "scripts/ingest/wiktionary_etymology_ingest.py",
    "scripts/ingest/zno_ingest.py",
    "scripts/lexicon/load_relation_candidates.py",
    "scripts/lexicon/migrate_sum11_sovietization.py",
    "scripts/lexicon/runner/fetch_ulif_homonyms.py",
    "scripts/lexicon/runner/ulif_forms.py",
    "scripts/lexicon/teacher_deck.py",
    "scripts/lexicon/tools/migrate_ulif_raw.py",
    "scripts/migrations/2026-05-15-add-author-uk-to-textbooks.py",
    "scripts/migrations/2026-07-06-add-subject-to-textbooks.py",
    "scripts/projects/open_model_data/phase3_saint_sophia_db_reconciliation.py",
    "scripts/projects/open_model_data/phase3_vspu_db_cutover.py",
    "scripts/rag/migrate_add_literary_source_url.py",
    "scripts/rag/scrape_wikisource.py",
    "scripts/wiki/build_sources_db.py",
    "scripts/wiki/extract_sections.py",
    "scripts/wiki/fetch_wikipedia.py",
    "scripts/wiki/migrate_external_chunks.py",
    "scripts/wiki/restore_literary_metadata.py",
    "scripts/wiki/rollback_sections.py",
    "scripts/wiki/sources_db.py",
    "scripts/wiki/ukrainian_wiki_corpus.py",
}


def test_only_listed_source_ingest_build_writers_declare_protected_databases():
    actual = {
        entry.path
        for entry in lint.load_scan_allowlist(REPO_ROOT)
        if entry.kind == "writer" and any(name in entry.target_db for name in ("sources.db", "vesum.db"))
    }
    assert actual == SOURCE_INGEST_BUILD_WRITERS


@pytest.mark.parametrize("source", [
    "from pathlib import Path as P\nROOT = P(__file__).parents[1]\ndb = ROOT / 'data' / 'sources.db'",
    "import os\ndb = os.path.join(PROJECT_ROOT, 'data', 'vesum.db')",
    "db = f'{REPO_ROOT}/data/vesum_shadow_release.db'",
    "stem = 'sou'\nother = 'unrelated'\ntail = 'rces.db'\ndb = f'{ROOT}/data/{stem}{tail}'",
    "stem = 'sources'\ndb = f'{ROOT}/data/{stem}.db'",
    "db = ROOT / 'data' / ('sour' + 'ces.db')",
    "db = str(ROOT) + '/data/' + 'sources' + '.db'",
    "import os\ndb = os.environ['LU_VESUM_DB']",
    "import os\ndb = os.getenv('LU_' + 'SOURCES_DB')",
])
@pytest.mark.parametrize("tree", ["scripts", "tests"])
def test_repository_store_construction_forms(source, tree):
    assert any(f.kind == 'store_path' for f in lint.classify_store_source(source, f'{tree}/new.py'))


@pytest.mark.parametrize("source", [
    "import sqlite3\nsqlite3.connect('data/sources.db')",
    "from sqlite3 import connect as c\ndb = REPO_ROOT / 'data' / 'vesum.db'\nc(db)",
    "import sqlite3\nalias = sqlite3\nalias.connect('sources.db')",
    "import sqlite3 as sql\ndb = ROOT / 'data' / 'vesum_shadow_release.db'\nfactory = sql.Connection\nfactory(str(db))",
])
def test_raw_store_constructor_forms(source):
    assert any(f.kind == 'raw_store_constructor' for f in lint.classify_store_source(source, 'scripts/new.py'))


@pytest.mark.parametrize("source", [
    "import sqlite3\nconn = sqlite3.connect('fixture.db')",
    "from lu_machinery.lib.readonly_sqlite import open_readonly as ro\nconn = ro(db)",
    "from lu_machinery.storage.topology import resolve_store as resolve\ndef present(): return resolve('sources')\npytestmark = pytest.mark.skipif(not present(), reason='missing')",
    "from lu_machinery.lib.readonly_sqlite import open_readonly\ndef present(): return open_readonly(db)\n@pytest.mark.skipif(present(), reason='missing')\ndef test_x(): pass",
])
def test_import_access_forms_and_helper_calls(source):
    assert any(f.kind == 'test_import_access' for f in lint.classify_store_source(source, 'tests/new.py'))
    assert not any(f.kind == 'test_import_access' for f in lint.classify_store_source(source, 'scripts/new.py'))


def test_live_collection_helpers_in_base_census():
    # Classify the current tree, as the ratchet does when a shallow clone lacks
    # the frozen base. Migrated helpers must leave the committed baseline too.
    entries = lint.census('HEAD')['entries']
    actual = {lint.StoreFinding(**e) for e in entries if e['kind'] == 'test_import_access'}
    expected = {e for e in lint.baseline_entries(REPO_ROOT / lint.PRODUCT_BASELINE) if e.kind == 'test_import_access'}
    assert actual == expected


def test_baseline_identity_survives_lines_but_counts_occurrences():
    source = "db = ROOT / 'data' / 'sources.db'\ndb = ROOT / 'data' / 'sources.db'"
    original = lint.classify_store_source(source, 'scripts/x.py')
    assert original == lint.classify_store_source('\n# comment\n' + source, 'scripts/x.py')
    assert [f.occurrence for f in original] == [0, 1]


def test_ratchet_rejects_missing_and_new_entries(tmp_path, monkeypatch):
    import json
    (tmp_path / 'tests').mkdir()
    path = tmp_path / 'tests/x.py'
    source = "def test_x(): return ROOT / 'data' / 'sources.db'"
    path.write_text(source)
    baseline = tmp_path / lint.PRODUCT_BASELINE
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text(json.dumps({'entries': [f.__dict__ for f in lint.classify_store_source(source, 'tests/x.py')]}))
    monkeypatch.setenv(repo_root.PRODUCT_ROOT_ENV, str(tmp_path))
    monkeypatch.setattr(lint, 'BASELINE', baseline)
    assert lint.find_violations(tmp_path, ()) == ([], [])
    path.write_text(source.replace('sources.db', 'vesum.db'))
    violations, _ = lint.find_violations(tmp_path, ())
    assert any('stale baseline' in v for v in violations)
    assert any('store_path' in v and 'stale' not in v for v in violations)


def test_resolver_allowlist_is_narrow(tmp_path, monkeypatch):
    import json
    path = tmp_path / 'allowlist.json'
    monkeypatch.setattr(lint, 'REFERENCE_MANIFEST', path)
    row = dict(path='lu_machinery/storage/topology.py', reference_count=0, kind='store_resolver',
               target_db=None, reason='sanctioned', functions=['resolve_store'])
    path.write_text(json.dumps([row]))
    assert lint.load_allowlist()[0].functions == ('resolve_store',)
    for change in ({'path': 'scripts/new.py'}, {'functions': ['default_repository_root']},
                   {'calls': ['sqlite3.connect(path)']}, {'reference_count': 1}):
        path.write_text(json.dumps([{**row, **change}]))
        with pytest.raises(ValueError, match='invalid'):
            lint.load_allowlist()


def test_fixture_factory_allowlist_requires_tests_and_pinned_calls(tmp_path, monkeypatch):
    import json
    path = tmp_path / 'allowlist.json'
    monkeypatch.setattr(lint, 'REFERENCE_MANIFEST', path)
    row = dict(path='tests/factory.py', reference_count=1, kind='fixture_factory',
               target_db=None, reason='synthetic', calls=['sqlite3.connect(path)'])
    path.write_text(json.dumps([row]))
    assert lint.load_allowlist()[0].kind == 'fixture_factory'
    for change in ({'path': 'scripts/factory.py'}, {'calls': []}, {'target_db': 'sources.db'}):
        path.write_text(json.dumps([{**row, **change}]))
        with pytest.raises(ValueError, match='invalid'):
            lint.load_allowlist()


@pytest.mark.parametrize("source", [
    "db = tmp_path / 'data/sources.db'",
    "def test_read(checkouts):\n    primary, worker = checkouts\n    return primary / 'data' / 'sources.db'",
    "def test_read(custom_directory): return custom_directory / 'sources.db'",
    "def test_read(tmp_path_factory): return tmp_path_factory.mktemp('db') / 'vesum.db'",
])
def test_fixture_roots_are_not_store_builders(source):
    assert lint.classify_store_source(source, 'tests/new.py') == []


def test_baseline_cannot_grow_or_change_freeze(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    path = tmp_path / lint.PRODUCT_BASELINE
    path.parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / '.git').mkdir()
    previous = {'base_commit': 'base', 'entries': []}
    path.write_text(json.dumps(previous))
    monkeypatch.setenv(repo_root.PRODUCT_ROOT_ENV, str(tmp_path))
    monkeypatch.setattr(lint, 'BASELINE', path)
    monkeypatch.setattr(lint.subprocess, 'run', lambda *a, **k: SimpleNamespace(
        returncode=0, stdout=json.dumps(previous)))
    assert lint.baseline_policy_violations(tmp_path) == []
    path.write_text(json.dumps({**previous, 'base_commit': 'changed'}))
    assert lint.baseline_policy_violations(tmp_path)
    finding = lint.classify_store_source("db = ROOT / 'data' / 'sources.db'", 'tests/x.py')[0]
    path.write_text(json.dumps({**previous, 'entries': [finding.__dict__]}))
    assert lint.baseline_policy_violations(tmp_path)



def test_resolver_kind_only_exempts_builder_expressions(tmp_path):
    path = tmp_path / 'lu_machinery/storage/topology.py'
    path.parent.mkdir(parents=True)
    source = "def resolve_store(): return ROOT / 'data' / 'sources.db'"
    entry = lint.AllowedReference(str(path.relative_to(tmp_path)), 0, 'store_resolver', None,
                                  'sanctioned', functions=('resolve_store',))
    path.write_text(source)
    assert lint.find_violations(tmp_path, (entry,)) == ([], [])
    path.write_text(source.replace('resolve_store', 'other_function'))
    assert any('store_path' in v for v in lint.find_violations(tmp_path, (entry,))[0])
    path.write_text(source + "\nimport sqlite3\ndef read(): return sqlite3.connect('sources.db')")
    assert any('constructor reference' in v for v in lint.find_violations(tmp_path, (entry,))[0])



def test_fixture_sibling_cannot_hide_repository_path():
    source = "check(ROOT / 'data' / 'sources.db', tmp_path)"
    assert any(f.kind == 'store_path' for f in lint.classify_store_source(source, 'tests/new.py'))
    source = "import sqlite3\ndb = choose(ROOT / 'data' / 'sources.db', tmp_path)\nsqlite3.connect(db)"
    assert any(f.kind == 'raw_store_constructor' for f in lint.classify_store_source(source, 'tests/new.py'))
    assert any(f.kind == 'store_path' for f in lint.classify_store_source("db = Path('data') / 'sources.db'", 'tests/new.py'))



def test_cached_base_inputs_do_not_hide_changes_or_removed_entries(tmp_path, monkeypatch):
    import json
    path = tmp_path / 'tests/x.py'
    path.parent.mkdir()
    source = "def read(): return ROOT / 'data' / 'sources.db'"
    path.write_text(source)
    original = lint.classify_store_source
    entry = original(source, 'tests/x.py')[0]
    payload = dict(base_commit='base', file_counts={'tests/x.py': 1}, entries=[entry.__dict__])
    baseline = tmp_path / lint.PRODUCT_BASELINE
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text(json.dumps(payload))
    monkeypatch.setattr(lint, 'BASELINE', baseline)
    monkeypatch.setenv(repo_root.PRODUCT_ROOT_ENV, str(tmp_path))
    monkeypatch.setattr(lint, 'base_blob_ids', lambda *args: {'tests/x.py': lint.source_blob_id(source)})
    scans = []
    def counted(source, path, **kwargs):
        scans.append(path)
        return original(source, path, **kwargs)
    monkeypatch.setattr(lint, 'classify_store_source', counted)
    assert lint.find_violations(tmp_path, ()) == ([], [])
    assert scans == []
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text(json.dumps({**payload, 'entries': []}))
    assert lint.find_violations(tmp_path, ())[0]
    assert scans == ['tests/x.py']
    scans.clear()
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text(json.dumps(payload))
    path.write_text(source.replace('sources.db', 'vesum.db'))
    assert lint.find_violations(tmp_path, ())[0]
    assert scans == ['tests/x.py']


def test_base_blob_ids_include_tracked_sparse_paths(tmp_path):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True, timeout=30)
    path = tmp_path / 'scripts/x.py'
    path.parent.mkdir()
    source = "db = ROOT / 'data' / 'sources.db'\n"
    path.write_text(source)
    subprocess.run(['git', 'add', 'scripts/x.py'], cwd=tmp_path, check=True, timeout=30)
    subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                    'commit', '-qm', 'Fixture'], cwd=tmp_path, check=True, timeout=30)
    subprocess.run(['git', 'update-index', '--skip-worktree', 'scripts/x.py'], cwd=tmp_path, check=True, timeout=30)
    path.unlink()
    assert lint.base_blob_ids(tmp_path, 'HEAD') == {'scripts/x.py': lint.source_blob_id(source)}
    assert lint.base_blob_ids(tmp_path / 'no-git', 'HEAD') == {}


@pytest.mark.parametrize('source', [
    "from scripts.rag.config import DATA_DIR\nDB = DATA_DIR / 'sources.db'",
    "from lu_machinery.storage.paths import DATA_ROOT\nDB = DATA_ROOT / 'vesum.db'",
    "import os\nDB = os.path.join(DATA_DIR, 'vesum.db')",
    "DB = config.DATA_DIR / 'vesum.db'",
    "DB = helper('data', 'sources.db')",
    "DB = helper('prefix', 'data', 'sources.db')",
    "DB = helper('data', 'sources.db', mode='ro')",
    "DB = _resolve_shared_data_file('data', 'vesum.db')",
    "DB = (ROOT / 'data' / 'x').with_name('sources.db')",
    "DB = anchor.with_name('vesum_shadow_release.db')",
    "DB = (anchor / 'sources').with_suffix('.db')",
    "DB = anchor + '/vesum.db'",
    "DB = data_dir / 'vesum.db'",
    "DB = DATA_DIR.joinpath('vesum.db')",
    "DB = Path(DATA_DIR, 'sources.db')",
])
@pytest.mark.parametrize('tree', ['scripts', 'tests'])
def test_unresolved_store_builders_fail_full_lint(tmp_path, source, tree):
    path = tmp_path / tree / 'new.py'
    path.parent.mkdir()
    path.write_text(source)
    violations, unreadable = lint.find_violations(tmp_path, ())
    assert unreadable == []
    assert any('store_path' in v for v in violations), violations


@pytest.mark.parametrize('expression', [
    "os.path.join(directory, 'data', 'sources.db')",
    "helper(directory, 'data', 'sources.db')",
    "(directory / 'x').with_name('vesum.db')",
    "(directory / 'sources').with_suffix('.db')",
    "str(directory) + '/vesum_shadow_fixture.db'",
    "f'{directory}/sources.db'",
    "'%s/vesum.db' % directory",
    "'{}/sources.db'.format(directory)",
    "'/'.join([directory, 'sources.db'])",
    "str(directory) + os.sep + 'sources.db'",
])
def test_fixture_store_builders_stay_clean(expression):
    source = f"def test_read(directory):\n    DB = {expression}"
    assert lint.classify_store_source(source, 'tests/new.py') == []


def test_absent_base_scans_every_file_and_rejects_new_builders(tmp_path, monkeypatch):
    import json
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True, timeout=30)
    path = tmp_path / 'tests/x.py'
    path.parent.mkdir()
    path.write_text("DB = DATA_DIR / 'sources.db'")
    baseline = tmp_path / lint.PRODUCT_BASELINE
    entries = [f.__dict__ for f in lint.classify_store_source(path.read_text(), 'tests/x.py')]
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text(json.dumps(dict(base_commit='0' * 40, entries=entries,
                                       file_counts={'tests/x.py': 1})))
    monkeypatch.setenv(repo_root.PRODUCT_ROOT_ENV, str(tmp_path))
    monkeypatch.setattr(lint, 'BASELINE', baseline)
    assert lint.base_blob_ids(tmp_path, '0' * 40) == {}
    assert lint.find_violations(tmp_path, ()) == ([], [])
    path.write_text(path.read_text() + "\nDB = helper('data', 'vesum.db')")
    violations, unreadable = lint.find_violations(tmp_path, ())
    assert unreadable == []
    assert len(violations) == 1 and 'store_path' in violations[0]


def _git(repo, *args):
    subprocess.run(['git', '-C', str(repo), *args], check=True, timeout=30)


def test_absent_commit_census_classifies_head(tmp_path):
    """A depth-1 checkout can classify HEAD when the frozen base object is absent."""
    _git(tmp_path, 'init', '-q')
    _git(tmp_path, 'config', 'user.email', 'census@example.com')
    _git(tmp_path, 'config', 'user.name', 'Census')
    (tmp_path / 'scripts').mkdir()
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'scripts' / 'a.py').write_text("DB = DATA_DIR / 'sources.db'\n")
    (tmp_path / 'tests' / 'empty.py').write_text('')
    _git(tmp_path, 'add', 'scripts', 'tests')
    _git(tmp_path, '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'base')
    head = lint.census('HEAD', tmp_path)
    absent = lint.census('0' * 40, tmp_path)
    assert absent['base_commit'] == head['base_commit']
    assert absent['entries'] == head['entries']
    assert any(entry['path'] == 'scripts/a.py' and entry['kind'] == 'store_path' for entry in absent['entries'])


def test_present_commit_census_does_not_substitute_later_head(tmp_path):
    _git(tmp_path, 'init', '-q')
    _git(tmp_path, 'config', 'user.email', 'census@example.com')
    _git(tmp_path, 'config', 'user.name', 'Census')
    (tmp_path / 'scripts').mkdir()
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'scripts' / 'a.py').write_text("DB = DATA_DIR / 'sources.db'\n")
    (tmp_path / 'tests' / 'empty.py').write_text('')
    _git(tmp_path, 'add', 'scripts', 'tests')
    _git(tmp_path, '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'base')
    first = subprocess.check_output(['git', '-C', str(tmp_path), 'rev-parse', 'HEAD'], text=True, timeout=30).strip()
    (tmp_path / 'scripts' / 'b.py').write_text("DB = DATA_DIR / 'vesum.db'\n")
    _git(tmp_path, 'add', 'scripts/b.py')
    _git(tmp_path, '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'later')
    old = lint.census(first, tmp_path)
    assert old['base_commit'] == first
    assert any(entry['path'] == 'scripts/a.py' for entry in old['entries'])
    assert all(entry['path'] != 'scripts/b.py' for entry in old['entries'])


@pytest.mark.parametrize('landed,reproduced', [(False, True), (True, True), (False, False)])
def test_initial_census_correction_requires_unlanded_exact_reproduction(tmp_path, monkeypatch, landed, reproduced):
    import json
    from types import SimpleNamespace
    (tmp_path / '.git').mkdir()
    path = tmp_path / lint.PRODUCT_BASELINE
    path.parent.mkdir(parents=True, exist_ok=True)
    previous = dict(base_commit='base', entries=[], file_counts={})
    entry = lint.classify_store_source("DB = DATA_DIR / 'sources.db'", 'scripts/x.py')[0].__dict__
    current = dict(base_commit='base', entries=[entry], file_counts={'scripts/x.py': 1})
    path.write_text(json.dumps(current))
    monkeypatch.setenv(repo_root.PRODUCT_ROOT_ENV, str(tmp_path))
    monkeypatch.setattr(lint, 'BASELINE', path)
    def git_run(args, **kwargs):
        return SimpleNamespace(returncode=0, stdout=(
            'tracked baseline' if landed else '') if args[1] == 'ls-tree' else json.dumps(previous))
    monkeypatch.setattr(lint.subprocess, 'run', git_run)
    monkeypatch.setattr(lint, 'census', lambda *args: current if reproduced else previous)
    assert bool(lint.baseline_policy_violations(tmp_path)) == (landed or not reproduced)
    path.write_text(json.dumps({**current, 'base_commit': 'different'}))
    assert lint.baseline_policy_violations(tmp_path)


@pytest.mark.parametrize('expression', [
    'f"Parsing {name}"',
    "'Parsing %s' % name",
    "'Parsing {}'.format(name)",
    "' '.join(['Parsing', name])",
    "'Parsing ' + str(name)",
    'f"{name}/sources.db.backup"',
])
@pytest.mark.parametrize('setup', [
    "DB = DATA_DIR / 'sources.db'\nname = DB.stem",
    "DB = ROOT / 'data' / 'sources.db'\nname = DB.stem",
    'from argparse import ArgumentParser\n'
    'parser = ArgumentParser(description="Load data/sources.db")\n'
    'args = parser.parse_args()\nbook = args.book\nname = book.txt_filename',
])
@pytest.mark.parametrize('tree', ['scripts', 'tests'])
def test_tainted_text_joins_do_not_add_store_findings(tmp_path, expression, setup, tree):
    path = tmp_path / tree / 'new.py'
    path.parent.mkdir()
    path.write_text(setup)
    expected_findings = lint.classify_store_source(setup, f'{tree}/new.py')
    expected_violations = lint.find_violations(tmp_path, ())
    source = setup + '\nmessage = ' + expression
    path.write_text(source)
    assert lint.classify_store_source(source, f'{tree}/new.py') == expected_findings
    assert lint.find_violations(tmp_path, ()) == expected_violations


@pytest.mark.parametrize('source,expression', [
    ('message = f"{ROOT / \'data\' / \'sources.db\'} is missing"', "ROOT / 'data' / 'sources.db'"),
    ("sources_path = ROOT / 'data' / 'sources.db'\n"
     'message = f"{sources_path.resolve()} is missing"', 'sources_path.resolve()'),
])
@pytest.mark.parametrize('tree', ['scripts', 'tests'])
def test_text_joins_preserve_nested_store_builders(tmp_path, source, expression, tree):
    import hashlib
    path = tmp_path / tree / 'new.py'
    path.parent.mkdir()
    path.write_text(source)
    # CPython 3.13+ omits empty lists from ast.dump unless show_empty is set; the
    # lint's fingerprints keep 3.12's full form on every interpreter.
    full_form = {"show_empty": True} if sys.version_info >= (3, 13) else {}
    fingerprint = hashlib.sha256(ast.dump(ast.parse(expression).body[0].value,
                                         include_attributes=False, **full_form).encode()).hexdigest()
    findings = lint.classify_store_source(source, f'{tree}/new.py')
    assert any(f.kind == 'store_path' and f.fingerprint == fingerprint for f in findings)
    assert len(findings) == (1 if source.startswith('message') else 2)
    violations, unreadable = lint.find_violations(tmp_path, ())
    assert unreadable == []
    assert len(violations) == len(findings)


@pytest.mark.parametrize('source', [
    "from pathlib import Path\nROOT = Path(__file__).parents[1]\nDB = ROOT / 'data' / 'sources.db'",
    "import os\nDB = os.path.join(os.path.dirname(__file__), '..', 'data', 'vesum.db')",
    "from pathlib import Path\nP = Path\nDB = P(__file__).parent.parent / 'data/sources.db'",
    "DB = str(PROJECT_ROOT) + '/data/' + 'sources.db'",
    "DB = f'{REPO_ROOT}/data/vesum.db'",
    "from pathlib import Path\nimport os\nDB = Path(os.environ.get('LU_SOURCES_DB', 'data/sources.db'))",
    "from sqlite3 import connect as c\nc('data/sources.db')",
    "import sqlite3 as s\nDB = REPO_ROOT / 'data' / 'sources.db'\ns.connect(DB)",
    "from lu_machinery.lib.readonly_sqlite import open_readonly\ndef _present(): return open_readonly(REPO / 'data' / 'sources.db')\npytestmark = pytest.mark.skipif(_present(), reason='missing')",
    "import sqlite3\nCONN = sqlite3.connect(REPO / 'data' / 'vesum.db')",
])
@pytest.mark.parametrize('tree', ['scripts', 'tests'])
def test_round_a_held_out_positives_remain_reported(tmp_path, source, tree):
    path = tmp_path / tree / 'held_out.py'
    path.parent.mkdir()
    path.write_text(source)
    violations, unreadable = lint.find_violations(tmp_path, ())
    assert unreadable == []
    assert any('store_path' in v for v in violations), violations
    if 'sqlite3' in source:
        assert any('raw_store_constructor' in v for v in violations), violations
    if tree == 'tests' and ('sqlite3' in source or 'open_readonly' in source):
        assert any('test_import_access' in v for v in violations), violations


@pytest.mark.parametrize('source', [
    "def test_read(tmp_path): return tmp_path / 'data' / 'sources.db'",
    "import sqlite3\ndef test_read(tmp_path): return sqlite3.connect(tmp_path / 'fixture.db')",
    '\"\"\"Prose mentioning data/sources.db as an example.\"\"\"',
    "import pytest\n@pytest.fixture\ndef db(tmp_path): return tmp_path / 'data' / 'sources.db'",
    "def test_read(tmp_path):\n    directory = tmp_path / 'repo' / 'data'\n    directory.mkdir(parents=True)\n    (directory / 'sources.db').write_text('fixture')",
    "DB = helper('metadata', 'sources.db')",
])
def test_review_negative_controls_remain_clean(tmp_path, source):
    path = tmp_path / 'tests' / 'held_out.py'
    path.parent.mkdir()
    path.write_text(source)
    assert lint.find_violations(tmp_path, ()) == ([], [])


@pytest.mark.parametrize('source', [
    "a = 's'\nb = 'o'\nc = 'u'\nd = 'r'\ne = 'c'\nf = 'e'\ng = '.'\nh = 'd'\ni = 'b'\nDB = DATA_DIR / (a+b+c+d+e+f+a+g+h+i)",
    "tail = 'rces.db'\nnoise = 'unrelated'\nstem = 'sou'\nDB = f'{DATA_DIR}/{stem}{tail}'",
    "prefix = 'LU_'\nnoise = 'unrelated'\nstore = 'VESUM'\nsuffix = '_DB'\nDB = os.environ[prefix + store + suffix]",
    "prefix = 'vesum_'\nnoise = 'unrelated'\ntail = 'shadow_release.db'\nDB = DATA_DIR / (prefix + tail)",
])
@pytest.mark.parametrize('tree', ['scripts', 'tests'])
def test_literal_prefilter_preserves_split_and_reordered_names(source, tree):
    assert any(f.kind == 'store_path' for f in lint.classify_store_source(source, f'{tree}/new.py'))


def test_literal_prefilter_has_no_false_negatives_for_concatenations():
    from itertools import product
    pieces = ['sou', 'rces.db', 'ves', 'um.db', 'vesum_', 'shadow_', 'release.db',
              'LU_', 'SOURCES', '_DB', 'data/', '?mode=ro']
    for parts in product(pieces, repeat=3):
        folded = ''.join(parts)
        if lint.STORE_NAME.search(folded) or folded in {'LU_SOURCES_DB', 'LU_VESUM_DB'}:
            nodes = [ast.Constant(value=value) for value in parts]
            assert lint._may_fold_store(nodes), parts
    assert not lint._may_fold_store([ast.Constant(value='metadata'), ast.Constant(value='fixture.db')])



def test_rebound_reader_alias_still_reports_collection_access():
    source = (
        'from lu_machinery.lib.readonly_sqlite import open_readonly as ro\n'
        'from lu_machinery.storage.topology import resolve_store as resolve\n'
        'def first():\n    lookup = ro\n'
        'def second():\n    lookup = resolve\n'
        'binding = lookup("sources")'
    )
    findings = lint.classify_store_source(source, 'tests/new.py')
    assert len(findings) == 1
    assert findings[0].kind == 'test_import_access'
    assert findings[0].scope == '<module>'


# --- lu_machinery.ops.product_entry.load_configured_module (#12504, LOADER-1104) ---


@pytest.fixture
def configured_module(tmp_path, monkeypatch):
    """Write a scripts.* module into a tree selected as the product checkout; drop it again afterwards.

    The tree is a self-contained product checkout (its own ``scripts`` package and the product
    marker), and its package is the cached ``scripts`` for the test, as once the machinery is
    extracted (C-4764): the loader refuses a cached package from another checkout. ``scripts``
    in this module names that product package for the test.
    """
    root = tmp_path / "checkout"
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "__init__.py").write_text("")
    marker = root / repo_root.PRODUCT_MARKER
    marker.parent.mkdir(parents=True)
    marker.write_text("levels: {}\n")
    spec = importlib.util.spec_from_file_location(
        "scripts", root / "scripts" / "__init__.py", submodule_search_locations=[str(root / "scripts")]
    )
    package = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(package)
    monkeypatch.setitem(sys.modules, "scripts", package)
    monkeypatch.setitem(globals(), "scripts", package)
    monkeypatch.setenv(repo_root.PRODUCT_ROOT_ENV, str(root))
    leaves = []

    def write(source: str) -> str:
        leaves.append(f"lu_configured_{uuid.uuid4().hex}")
        (root / "scripts" / f"{leaves[-1]}.py").write_text(source)
        importlib.invalidate_caches()
        return f"scripts.{leaves[-1]}"

    yield write
    for leaf in leaves:
        sys.modules.pop(f"scripts.{leaf}", None)


def _no_import(monkeypatch):
    def refuse(name):
        raise AssertionError(f"import attempted for {name!r}")

    monkeypatch.setattr(product_entry, "importlib", SimpleNamespace(import_module=refuse))


@pytest.mark.parametrize(
    "name",
    [None, 7, b"scripts.lib", "", "scripts", "scripts.", ".scripts.lib", "scripts..lib", "Scripts.lib",
     "scripts.Lib", "scripts.lib-x", "scripts.1lib", "os.path", "json", "scripts.lib\n", " scripts.lib",
     "lu_machinery.lib.readonly_sqlite:import_named_module", "scripts/lib", "scriptsx.lib", "scripts.lib.é"],
)
def test_configured_module_refuses_malformed_names_before_importing(name, monkeypatch):
    _no_import(monkeypatch)
    with pytest.raises(product_entry.ConfiguredModuleError):
        product_entry.load_configured_module(name)


@pytest.mark.parametrize(
    "name", ["sqlite3", "_sqlite3", "sqlite3.dbapi2", "sqlite3:connect", "scripts.sqlite3", "scripts.lib._sqlite3"]
)
def test_configured_module_refuses_sqlite_names_before_importing(name, monkeypatch):
    _no_import(monkeypatch)
    with pytest.raises(ImportError, match="SQLite modules are not loaded"):
        product_entry.load_configured_module(name)


def test_configured_module_loads_a_module_of_this_checkout():
    assert repo_root.product_root().resolve() == REPO_ROOT.resolve()
    real = product_entry.load_configured_module("scripts.project_api.route_contracts")
    assert real is sys.modules["scripts.project_api.route_contracts"]


def test_configured_module_loads_and_binds_the_parent(configured_module):
    name = configured_module("VALUE = 41\n")
    module = product_entry.load_configured_module(name)
    assert module.VALUE == 41
    assert sys.modules[name] is module
    assert getattr(scripts, name.rpartition(".")[2]) is module
    assert product_entry.load_configured_module(name) is module


def test_configured_module_refuses_a_foreign_cached_module(tmp_path, monkeypatch):
    """A module cached from another checkout, or one with no file, is not this checkout's."""
    leaf = f"lu_foreign_{uuid.uuid4().hex}"
    foreign = ModuleType(f"scripts.{leaf}")
    foreign.__file__ = str(tmp_path / "other-checkout" / "scripts" / f"{leaf}.py")
    monkeypatch.setitem(sys.modules, f"scripts.{leaf}", foreign)
    with pytest.raises(product_entry.ConfiguredModuleError, match="not a file in this checkout"):
        product_entry.load_configured_module(f"scripts.{leaf}")
    assert sys.modules[f"scripts.{leaf}"] is foreign
    namespace = ModuleType(f"scripts.{leaf}_ns")
    monkeypatch.setitem(sys.modules, f"scripts.{leaf}_ns", namespace)
    with pytest.raises(product_entry.ConfiguredModuleError, match="None"):
        product_entry.load_configured_module(f"scripts.{leaf}_ns")


def test_configured_module_refuses_a_module_found_in_another_checkout(configured_module, monkeypatch):
    """The scripts package path reaching another checkout does not rebind the loader."""
    name = configured_module("VALUE = 1\n")
    monkeypatch.setenv(repo_root.PRODUCT_ROOT_ENV, str(REPO_ROOT))
    with pytest.raises(product_entry.ConfiguredModuleError, match="not a file in this checkout"):
        product_entry.load_configured_module(name)


def test_configured_module_concurrent_imports_run_the_module_once(configured_module, tmp_path):
    runs = tmp_path / "runs.txt"
    name = configured_module(
        f"import time\nwith open({str(runs)!r}, 'a') as handle:\n    handle.write('run\\n')\ntime.sleep(0.2)\nREADY = True\n"
    )
    barrier = threading.Barrier(8)
    results, errors = [], []

    def load():
        barrier.wait()
        try:
            results.append(product_entry.load_configured_module(name))
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=load) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert errors == []
    assert len(results) == 8 and all(module is results[0] and module.READY for module in results)
    assert runs.read_text() == "run\n"


def test_configured_module_rolls_back_a_base_exception(configured_module):
    """A module whose import raises a BaseException is neither cached nor bound on its parent."""
    name = configured_module("raise SystemExit(7)\n")
    leaf = name.rpartition(".")[2]
    with pytest.raises(SystemExit):
        product_entry.load_configured_module(name)
    assert name not in sys.modules
    assert leaf not in vars(scripts)
    (repo_root.product_root() / "scripts" / f"{leaf}.py").write_text("VALUE = 2\n")
    importlib.invalidate_caches()
    sys.modules.pop(name, None)
    assert product_entry.load_configured_module(name).VALUE == 2
