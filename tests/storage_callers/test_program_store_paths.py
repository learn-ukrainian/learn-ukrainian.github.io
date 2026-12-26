"""CLI store-resolution tests for practice, practice_deck, readings, etymology, and ingest (#13021).

Each test invokes the real program in a subprocess from a working directory
without ``data/`` so any hard-coded checkout or cwd ``data/*.db`` lookup fails.
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from lu_machinery.storage import topology

REPO_ROOT = Path(__file__).resolve().parents[2]


def _subprocess_env(
    *,
    sources_db: Path | str | None = None,
    vesum_db: Path | str | None = None,
) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = (
        f"{REPO_ROOT}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else str(REPO_ROOT)
    )
    if sources_db is None:
        env.pop(topology.ENV_SOURCES_DB, None)
    else:
        env[topology.ENV_SOURCES_DB] = str(sources_db)
    if vesum_db is None:
        env.pop(topology.ENV_VESUM_DB, None)
    else:
        env[topology.ENV_VESUM_DB] = str(vesum_db)
    return env


def _empty_cwd(tmp_path: Path, name: str = "no_data_cwd") -> Path:
    cwd = tmp_path / name
    cwd.mkdir(parents=True, exist_ok=True)
    return cwd


def _build_error_correction_fixtures(tmp_path: Path) -> tuple[Path, Path, Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    sources_db = tmp_path / "sources.db"
    with sqlite3.connect(sources_db) as conn:
        conn.execute(
            "CREATE TABLE textbooks (id INTEGER PRIMARY KEY, grade INTEGER, author TEXT, title TEXT, text TEXT)"
        )
        conn.execute("CREATE TABLE style_guide (id INTEGER PRIMARY KEY, word TEXT, section TEXT, text TEXT)")
        conn.execute(
            "INSERT INTO textbooks (id, grade, author, title, text) VALUES (1, 11, 'avramenko', 'Стор. 1', ?)",
            (
                "КУЛЬТУРА СЛОВА\n"
                "НЕПРАВИЛЬНО    ПРАВИЛЬНО\n"
                "влучний вираз  влучний вислів\n"
                "7. Виконайте вправу.\n",
            ),
        )
        conn.commit()

    vesum_db = tmp_path / "vesum.db"
    with sqlite3.connect(vesum_db) as conn:
        conn.execute(
            "CREATE TABLE forms_all (id INTEGER PRIMARY KEY, entry_id INTEGER, word_form TEXT, lemma TEXT,"
            " pos TEXT, tags TEXT, source_comment TEXT, source_location TEXT)"
        )
        conn.execute("CREATE TABLE form_markers (form_id INTEGER, marker TEXT, origin TEXT, marker_class TEXT)")
        for idx, (word, pos, tags) in enumerate(
            [
                ("влучний", "adj", "adj:m:v_naz:compb"),
                ("вираз", "noun", "noun:inanim:m:v_naz"),
                ("вислів", "noun", "noun:inanim:m:v_naz"),
            ],
            1,
        ):
            conn.execute(
                "INSERT INTO forms_all VALUES (?, ?, ?, ?, ?, ?, NULL, '')",
                (idx, idx, word, word, pos, tags),
            )
        conn.commit()

    withheld = tmp_path / "withheld.yaml"
    withheld.write_text("withheld: []\n", encoding="utf-8")
    return sources_db, vesum_db, withheld


def _build_end_dictionaries_db(path: Path, lemma: str = "агрономія") -> Path:
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE textbook_sections (
                section_id INTEGER PRIMARY KEY,
                source_file TEXT,
                grade INTEGER,
                section_title TEXT,
                section_number TEXT,
                page_start INTEGER,
                page_end INTEGER,
                chunk_count INTEGER,
                full_text TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO textbook_sections(
                section_id, source_file, grade, section_title, page_start, page_end, full_text
            ) VALUES (1, '10-klas-ukrajinska-mova-avramenko-2018', 10, 'Короткий словник наголосів', 203, 204, ?)
            """,
            (f"А\n{lemma}\n",),
        )
        conn.commit()
    return path


def _build_zno_db(path: Path, stem: str = "Наголос?") -> Path:
    with sqlite3.connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE zno_documents (
                id INTEGER PRIMARY KEY, fetch_status TEXT NOT NULL, year INTEGER NOT NULL, text_layer TEXT NOT NULL
            );
            CREATE TABLE zno_tasks (
                id INTEGER PRIMARY KEY, document_id INTEGER, year INTEGER, exam TEXT, session TEXT,
                task_no INTEGER, task_format TEXT, stem TEXT, options_json TEXT, correct_json TEXT,
                topic_tag TEXT, topic_norm TEXT, task_subtype TEXT, paronym_pair TEXT
            );
            INSERT INTO zno_documents VALUES (1, 'ok', 2024, 'clean');
            """
        )
        conn.execute(
            "INSERT INTO zno_tasks VALUES (1, 1, 2024, 'nmt', 'sesiya-1', 1, 'single-choice', ?, ?, 'А', 'ТЕМА: Наголос', '', '', '')",
            (stem, json.dumps(["альфа", "бета", "гамма", "дельта"], ensure_ascii=False)),
        )
        conn.commit()
    return path


def _build_interjection_vesum_db(path: Path) -> Path:
    from scripts.practice.interjection_mechanics_engine import build_canonical_interjection_cards

    strip_punct = ".,!?:;—…\"'«»`()[]"
    tokens: set[str] = set()
    for card in build_canonical_interjection_cards():
        for raw in card.target_token.split():
            clean = raw.strip(strip_punct).lower().replace("’", "'").replace("`", "'")
            if clean:
                tokens.add(clean)
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE forms_all (word_form TEXT, tags TEXT)")
        for token in sorted(tokens):
            conn.execute("INSERT INTO forms_all VALUES (?, ?)", (token, "intj"))
        conn.commit()
    return path


def _build_pronoun_vesum_db(path: Path) -> Path:
    from scripts.practice.pronoun_mechanics_engine import build_canonical_pronoun_cards

    tokens: set[str] = set()
    for card in build_canonical_pronoun_cards():
        for raw in card.correct_answer.strip().split():
            clean = raw.strip(".,;:!?«»\"'")
            if clean:
                tokens.add(clean)
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE forms_all (word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)")
        conn.execute("CREATE TABLE forms (word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)")
        for token in sorted(tokens):
            conn.execute("INSERT INTO forms_all VALUES (?, ?, 'pron', 'pron')", (token, token))
        conn.commit()
    return path


def test_extract_textbook_error_corrections_resolves_stores_override_and_refusal(tmp_path: Path) -> None:
    """Defect class: default --db/--vesum-db hard-code cwd data/*.db and ignore resolver settings (#13021)."""
    cwd = _empty_cwd(tmp_path)
    sources_db, vesum_db, withheld = _build_error_correction_fixtures(tmp_path / "resolved")
    resolved_out = tmp_path / "resolved_deck.json"

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice/extract_textbook_error_corrections.py"),
            "--reviewed-withheld",
            str(withheld),
            "--export-json",
            str(resolved_out),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db, vesum_db=vesum_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    deck = json.loads(resolved_out.read_text(encoding="utf-8"))
    assert deck["totalDrills"] == 1
    assert deck["drills"][0]["correctForm"] == "влучний вислів"

    # Explicit CLI paths still win over env settings and produce byte-identical output.
    explicit_out = tmp_path / "explicit_deck.json"
    proc_cli = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice/extract_textbook_error_corrections.py"),
            "--db",
            str(sources_db),
            "--vesum-db",
            str(vesum_db),
            "--reviewed-withheld",
            str(withheld),
            "--export-json",
            str(explicit_out),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db="file:/refused/sources.db", vesum_db="file:/refused/vesum.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_cli.returncode == 0, proc_cli.stderr
    assert resolved_out.read_bytes() == explicit_out.read_bytes()

    # Refused store exits non-zero with a clear diagnostic message.
    proc_refused = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice/extract_textbook_error_corrections.py"),
            "--reviewed-withheld",
            str(withheld),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db, vesum_db="file:/refused/vesum.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stderr + proc_refused.stdout)


def test_interjection_mechanics_engine_resolves_vesum_and_refuses_missing_store(tmp_path: Path) -> None:
    """Defect class: interjection engine hard-codes PROJECT_ROOT/data/vesum.db instead of resolve_store (#13021)."""
    cwd = _empty_cwd(tmp_path)
    vesum_db = _build_interjection_vesum_db(tmp_path / "vesum.db")

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice/interjection_mechanics_engine.py"),
            "--verify-vesum",
            "--json",
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db=vesum_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "passed"
    assert payload["vesum_verified"] is True

    proc_refused = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice/interjection_mechanics_engine.py"),
            "--verify-vesum",
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db="file:/refused/vesum.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stdout + proc_refused.stderr)


def test_pronoun_mechanics_engine_resolves_vesum_and_never_silently_skips_cli(tmp_path: Path) -> None:
    """Defect class: pronoun engine hard-codes data/vesum.db and exits 0 when --verify-vesum skips (#13021)."""
    cwd = _empty_cwd(tmp_path)
    vesum_db = _build_pronoun_vesum_db(tmp_path / "vesum.db")
    out_deck = tmp_path / "pronoun_deck.json"

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice/pronoun_mechanics_engine.py"),
            "--export",
            str(out_deck),
            "--verify-vesum",
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db=vesum_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "'status': 'passed'" in proc.stdout

    # Missing/refused store MUST fail --verify-vesum with non-zero exit (not silently exit 0).
    proc_refused = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice/pronoun_mechanics_engine.py"),
            "--export",
            str(tmp_path / "pronoun_deck_refused.json"),
            "--verify-vesum",
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db="file:/refused/vesum.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stdout + proc_refused.stderr)


def test_end_dictionaries_resolves_sources_override_and_refusal(tmp_path: Path) -> None:
    """Defect class: end_dictionaries walks parent dirs for data/sources.db and ignores resolve_store (#13021)."""
    cwd = _empty_cwd(tmp_path)
    sources_db = _build_end_dictionaries_db(tmp_path / "sources.db", lemma="агрономія")
    alt_db = _build_end_dictionaries_db(tmp_path / "alt_sources.db", lemma="алкоголь")
    out_resolved = tmp_path / "out_resolved"
    out_explicit = tmp_path / "out_explicit"

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice_deck/end_dictionaries.py"),
            "--out-dir",
            str(out_resolved),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    inv = json.loads((out_resolved / "inventory.json").read_text(encoding="utf-8"))
    assert [entry["lemmaPlain"] for entry in inv["entries"]] == ["агрономія"]

    # Explicit --sources-db wins over LU_SOURCES_DB.
    proc_cli = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice_deck/end_dictionaries.py"),
            "--sources-db",
            str(alt_db),
            "--out-dir",
            str(out_explicit),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_cli.returncode == 0, proc_cli.stderr
    inv_alt = json.loads((out_explicit / "inventory.json").read_text(encoding="utf-8"))
    assert [entry["lemmaPlain"] for entry in inv_alt["entries"]] == ["алкоголь"]

    # Refused store exits non-zero with a clear diagnostic.
    proc_refused = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/practice_deck/end_dictionaries.py"),
            "--out-dir",
            str(tmp_path / "out_refused"),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db="file:/refused/sources.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stderr + proc_refused.stdout)


def test_zno_resolves_sources_override_and_refusal(tmp_path: Path) -> None:
    """Defect class: practice_deck/zno.py binds DEFAULT_DB to ROOT/data/sources.db at import (#13021)."""
    cwd = _empty_cwd(tmp_path)
    sources_db = _build_zno_db(tmp_path / "sources.db", stem="Наголос зі стору?")
    alt_db = _build_zno_db(tmp_path / "alt_sources.db", stem="Наголос із прапора?")
    out_resolved = tmp_path / "out_resolved"
    out_explicit = tmp_path / "out_explicit"
    empty_explanations = tmp_path / "explanations.json"
    empty_explanations.write_text(json.dumps({"items": {}, "withheld": {}}), encoding="utf-8")
    missing_overlay = tmp_path / "missing-overlay.json"

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.practice_deck.zno",
            "--out-dir",
            str(out_resolved),
            "--fill-residual",
            str(tmp_path / "fill_resolved.json"),
            "--markup-overlay",
            str(missing_overlay),
            "--explanations",
            str(empty_explanations),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    shard = json.loads((out_resolved / "practice-zno.stress.json").read_text(encoding="utf-8"))
    assert [item["stem"] for item in shard["items"]] == ["Наголос зі стору?"]

    # Explicit --db wins over LU_SOURCES_DB.
    proc_cli = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.practice_deck.zno",
            "--db",
            str(alt_db),
            "--out-dir",
            str(out_explicit),
            "--fill-residual",
            str(tmp_path / "fill_explicit.json"),
            "--markup-overlay",
            str(missing_overlay),
            "--explanations",
            str(empty_explanations),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_cli.returncode == 0, proc_cli.stderr
    shard_alt = json.loads((out_explicit / "practice-zno.stress.json").read_text(encoding="utf-8"))
    assert [item["stem"] for item in shard_alt["items"]] == ["Наголос із прапора?"]

    # Refused store exits non-zero with a clear diagnostic.
    proc_refused = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.practice_deck.zno",
            "--out-dir",
            str(tmp_path / "out_refused"),
            "--fill-residual",
            str(tmp_path / "fill_refused.json"),
            "--markup-overlay",
            str(missing_overlay),
            "--explanations",
            str(empty_explanations),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db="file:/refused/sources.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stderr + proc_refused.stdout)


def test_readings_clean_text_resolver_finds_store_without_data_dir(tmp_path: Path) -> None:
    """Defect class: readings CLI falls back to missing checkout data/sources.db instead of resolver (#13021)."""
    cwd = _empty_cwd(tmp_path)
    sources_db = tmp_path / "sources.db"
    with sqlite3.connect(sources_db) as conn:
        conn.execute(
            """
            CREATE TABLE literary_texts (
                id INTEGER PRIMARY KEY,
                chunk_id TEXT,
                title TEXT,
                text TEXT,
                source_file TEXT,
                author TEXT,
                work TEXT,
                work_id TEXT,
                year INTEGER,
                genre TEXT,
                language_period TEXT,
                char_count INTEGER,
                source_url TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO literary_texts VALUES (
                1, 'c1', 'Заповіт', 'Як умру, то поховайте мене на могилі.', 'shevchenko.txt',
                'Тарас Шевченко', 'Заповіт', 'shevchenko-zapovit', 1845, 'poetry', 'modern', 38, ''
            )
            """
        )
        conn.commit()

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/readings/clean_text_resolver.py"),
            "--work",
            "Заповіт",
            "--author",
            "Тарас Шевченко",
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    resolved_payload = json.loads(proc.stdout)
    assert resolved_payload["in_corpus"] is True
    assert resolved_payload["matched_work"] == "Заповіт"

    proc_explicit = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/readings/clean_text_resolver.py"),
            "--db",
            str(sources_db),
            "--work",
            "Заповіт",
            "--author",
            "Тарас Шевченко",
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db="file:/refused/sources.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_explicit.returncode == 0, proc_explicit.stderr
    assert proc.stdout.encode("utf-8") == proc_explicit.stdout.encode("utf-8")


def test_etymology_build_data_manifest_finds_store_without_data_dir(tmp_path: Path) -> None:
    """Defect class: etymology CLI reads hard-coded data/sources.db instead of resolver setting (#13021)."""
    cwd = _empty_cwd(tmp_path)
    sources_db = tmp_path / "sources.db"
    with sqlite3.connect(sources_db) as conn:
        conn.executescript(
            """
            CREATE TABLE esum_etymology_meta (
                id INTEGER PRIMARY KEY,
                lemma TEXT NOT NULL,
                vol INTEGER NOT NULL,
                page INTEGER NOT NULL,
                entry_hash TEXT NOT NULL DEFAULT '',
                etymology_text TEXT NOT NULL,
                cognates TEXT NOT NULL DEFAULT '[]',
                source TEXT NOT NULL DEFAULT 'ЕСУМ'
            );
            CREATE TABLE esum_cognate_forms (
                entry_id INTEGER PRIMARY KEY,
                cognate_forms TEXT NOT NULL DEFAULT '{}',
                cognate_forms_recovered TEXT NOT NULL DEFAULT '{}',
                proto_form TEXT
            );
            INSERT INTO esum_etymology_meta (id, lemma, vol, page, entry_hash, etymology_text)
            VALUES (1, 'дім', 2, 90, 'h1', 'дім; — псл. *domъ.');
            INSERT INTO esum_cognate_forms VALUES (1, '{}', '{}', '*domъ');
            """
        )
        conn.commit()

    out_manifest = tmp_path / "etymology-manifest.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/etymology/build_data_manifest.py"),
            "--output",
            str(out_manifest),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=sources_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    manifest = json.loads(out_manifest.read_text(encoding="utf-8"))
    assert manifest["stats"]["total_entries"] == 1
    assert manifest["entries"][0]["lemma"] == "дім"


def test_ingest_esum_ingest_finds_vesum_store_without_data_dir(tmp_path: Path) -> None:
    """Defect class: ingest reader ignores LU_VESUM_DB and drops valid short text-pdf headwords without data/ (#13021)."""
    cwd = _empty_cwd(tmp_path)
    vesum_db = tmp_path / "vesum.db"
    with sqlite3.connect(vesum_db) as conn:
        conn.execute("CREATE TABLE forms (lemma TEXT)")
        conn.execute("INSERT INTO forms VALUES ('біб')")
        conn.commit()

    raw_ocr = tmp_path / "vol4.txt"
    raw_ocr.write_text(
        "біб, бобовий; — псл. *bobъ; пор. пол. bób, чеськ. bob, слово добре засвідчене в джерелах.\n",
        encoding="utf-8",
    )
    out_jsonl = tmp_path / "esum.jsonl"
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/ingest/esum_ingest.py"),
            "--input",
            str(raw_ocr),
            "--output",
            str(out_jsonl),
            "--vol",
            "4",
            "--source-format",
            "text-pdf",
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db=vesum_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    rows = [json.loads(line) for line in out_jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert [row["lemma"] for row in rows] == ["біб"]


def test_lexicon_generate_antonym_candidates_resolves_vesum_override_and_refusal(tmp_path: Path) -> None:
    """Defect class: generate_antonym_candidates defaults --vesum-db to ROOT/data/vesum.db instead of resolve_store (#13021)."""
    cwd = _empty_cwd(tmp_path)
    vesum_db = tmp_path / "vesum.db"
    with sqlite3.connect(vesum_db) as conn:
        conn.execute("CREATE TABLE forms (word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)")
        conn.executemany(
            "INSERT INTO forms VALUES (?, ?, ?, ?)",
            [
                ("великий", "великий", "adj", "adj:m:v_naz"),
                ("невеликий", "невеликий", "adj", "adj:m:v_naz"),
            ],
        )
        conn.commit()

    out_resolved = tmp_path / "antonyms_resolved.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/lexicon/generate_antonym_candidates.py"),
            "--out",
            str(out_resolved),
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db=vesum_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(out_resolved.read_text(encoding="utf-8"))
    assert [(r["word_a"], r["word_b"]) for r in payload["relations"]] == [("великий", "невеликий")]

    # Explicit --vesum-db wins over LU_VESUM_DB and produces byte-identical output.
    out_explicit = tmp_path / "antonyms_explicit.json"
    proc_cli = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/lexicon/generate_antonym_candidates.py"),
            "--vesum-db",
            str(vesum_db),
            "--out",
            str(out_explicit),
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db="file:/refused/vesum.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_cli.returncode == 0, proc_cli.stderr
    assert out_resolved.read_bytes() == out_explicit.read_bytes()

    # Refused store exits non-zero with a clear diagnostic message.
    proc_refused = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/lexicon/generate_antonym_candidates.py"),
            "--out",
            str(tmp_path / "antonyms_refused.json"),
        ],
        cwd=cwd,
        env=_subprocess_env(vesum_db="file:/refused/vesum.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stderr + proc_refused.stdout)


def test_lexicon_verify_manifest_rejects_refused_store_override(tmp_path: Path) -> None:
    """Defect class: verify_manifest treats a refused LU_VESUM_DB override as absent and exits 0 (#13021)."""
    manifest = tmp_path / "lexicon-manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "entries": [
                    {
                        "lemma": "вигаданеслово123",
                        "pos": "noun",
                        "primary_source": "built_vocabulary",
                        "synonyms": [],
                        "antonyms": [],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    vesum_db = tmp_path / "vesum.db"
    with sqlite3.connect(vesum_db) as conn:
        conn.execute("CREATE TABLE forms (word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)")
        conn.commit()
    sources_db = tmp_path / "sources.db"
    with sqlite3.connect(sources_db) as conn:
        conn.execute("CREATE TABLE grinchenko (word TEXT)")
        conn.execute("CREATE TABLE esum_etymology (lemma TEXT)")
        conn.commit()

    proc_valid = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/lexicon/verify_manifest.py"), "--manifest", str(manifest)],
        cwd=_empty_cwd(tmp_path),
        env=_subprocess_env(sources_db=sources_db, vesum_db=vesum_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_valid.returncode == 2
    assert "lemma_in_vesum" in proc_valid.stdout

    proc_refused = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/lexicon/verify_manifest.py"), "--manifest", str(manifest)],
        cwd=_empty_cwd(tmp_path),
        env=_subprocess_env(sources_db=sources_db, vesum_db="file:/refused/vesum.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode == 2
    assert "uri_override" in (proc_refused.stdout + proc_refused.stderr)
    assert "CLEAN — 0 violations" not in proc_refused.stdout


def test_lexicon_verify_synonym_pairs_rejects_refused_sources_override(tmp_path: Path) -> None:
    """Defect class: verify_synonym_pairs writes attested=false and exits 0 on refused LU_SOURCES_DB (#13021)."""
    vesum_db = tmp_path / "vesum.db"
    words = ["слово", "лексема", "книга", "місто", "річка"]
    with sqlite3.connect(vesum_db) as conn:
        conn.execute("CREATE TABLE forms (word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)")
        conn.executemany(
            "INSERT INTO forms VALUES (?, ?, 'noun', 'noun:inanim:n:v_naz')",
            [(w, w) for w in words],
        )
        conn.commit()
    manifest = tmp_path / "lexicon-manifest.json"
    def _entry(lemma: str, slug: str, gloss: str, syns: list[str] | None = None) -> dict[str, object]:
        item: dict[str, object] = {
            "lemma": lemma,
            "url_slug": slug,
            "gloss": gloss,
            "pos": "noun",
            "primary_source": "course_vocab",
            "course_usage": [{"track": "b1", "slug": "some-slug"}],
            "enrichment": {"cefr": {"level": "B1"}},
        }
        if syns:
            item["sections"] = {"synonyms": {"items": syns}}
        return item

    entries = [
        _entry("слово", "slovo", "word", ["лексема"]),
        _entry("лексема", "leksema", "lexeme", ["слово"]),
        _entry("книга", "knyha", "book"),
        _entry("місто", "misto", "city"),
        _entry("річка", "richka", "river"),
    ]
    manifest.write_text(json.dumps({"entries": entries}), encoding="utf-8")
    verdicts = tmp_path / "verdicts.yaml"
    verdicts.write_text("pairs: []\n", encoding="utf-8")
    out_jsonl = tmp_path / "new_pairs.jsonl"

    proc_refused = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/lexicon/verify_synonym_pairs.py"),
            "--manifest",
            str(manifest),
            "--verdicts",
            str(verdicts),
            "--out",
            str(out_jsonl),
        ],
        cwd=_empty_cwd(tmp_path),
        env=_subprocess_env(sources_db="file:/refused/sources.db", vesum_db=vesum_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stderr + proc_refused.stdout)
    assert not out_jsonl.exists()


def _build_extract_sections_db(path: Path) -> Path:
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE textbooks (
                id INTEGER PRIMARY KEY,
                chunk_id TEXT,
                title TEXT,
                text TEXT,
                source_file TEXT,
                grade TEXT,
                author TEXT,
                page INTEGER
            )
            """
        )
        conn.execute(
            """
            INSERT INTO textbooks (id, chunk_id, title, text, source_file, grade, author, page)
            VALUES (1, 'c1', 'Вступ', '§ 1. Мова і мовлення\nТекст параграфа.', '10-klas-avramenko-2018', '10', 'avramenko', 5)
            """
        )
        conn.commit()
    return path


def test_wiki_extract_sections_resolves_store_override_and_refusal(tmp_path: Path) -> None:
    """Defect class: extract_sections.py hard-codes DEFAULT_DB_PATH and ignores resolve_store (#13021)."""
    cwd = _empty_cwd(tmp_path)
    resolved_db = _build_extract_sections_db(tmp_path / "resolved_sources.db")
    resolved_report = tmp_path / "resolved_report.md"

    proc_resolved = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/wiki/extract_sections.py"),
            "--report",
            str(resolved_report),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db=resolved_db),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_resolved.returncode == 0, proc_resolved.stderr
    assert resolved_report.is_file()

    explicit_db = _build_extract_sections_db(tmp_path / "explicit_sources.db")
    explicit_report = tmp_path / "explicit_report.md"
    proc_cli = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/wiki/extract_sections.py"),
            "--db",
            str(explicit_db),
            "--report",
            str(explicit_report),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db="file:/refused/sources.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_cli.returncode == 0, proc_cli.stderr
    assert explicit_report.is_file()

    proc_refused = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/wiki/extract_sections.py"),
            "--report",
            str(tmp_path / "refused_report.md"),
        ],
        cwd=cwd,
        env=_subprocess_env(sources_db="file:/refused/sources.db"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc_refused.returncode != 0
    assert "uri_override" in (proc_refused.stderr + proc_refused.stdout)
