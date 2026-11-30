"""Phase-1 S2 dictionary & witness lookup tables, provenance, quarantine, and SUM-11 exclusion.

All tests use hermetic synthetic SQLite fixtures under ``tmp_path`` and committed
structural sample patterns; host ``data/`` stores are never opened or written.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage import topology

from scripts.atlas.atlas_db import SCHEMA as ATLAS_DDL
from scripts.lexdata import build_store, generation, transforms, verify
from scripts.lexdata import lookup_dictionaries as dicts
from scripts.lexdata import lookup_ulif_vesum as uv
from scripts.lexdata.canonical import sha256_text
from scripts.lexicon import ulif_raw_cache
from scripts.lexicon.runner import ulif_dictua_parse
from scripts.wiki.slovnyk_me import SLOVNYK_ME_SCHEMA_SQL
from scripts.wiki.sum20_mirror import SCHEMA_SQL as SUM20_MIRROR_DDL
from scripts.wiki.sum20_official import SUM20_SCHEMA_SQL
from tests.lexdata._support import NO_BUDGET, mutate_sqlite

pytestmark = pytest.mark.usefixtures("local_fs")

A = dicts.ACUTE
VTS_FOOTER = " Джерело: Великий тлумачний словник сучасної української мови на Slovnyk.me"
MIRROR_FOOTER = " Джерело: Словник української мови (СУМ-20) на Slovnyk.me"

_ULIF_L0_DDL = """
CREATE TABLE ulif_dictua_entries (
    id INTEGER PRIMARY KEY,
    normalized_query TEXT NOT NULL,
    homonym_index INTEGER NOT NULL,
    canonical_headword TEXT NOT NULL,
    grammatical_label TEXT NOT NULL,
    sense_gloss TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    register_position TEXT NOT NULL,
    homonym_checked INTEGER NOT NULL,
    raw_response_ref TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    response_sha256 TEXT NOT NULL,
    parser_version TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE ulif_dictua_sections (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    source_order INTEGER NOT NULL,
    sense_or_group_id TEXT NOT NULL,
    payload_json TEXT NOT NULL
);
CREATE TABLE ulif_forms (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL,
    entry_key TEXT NOT NULL,
    form_unstressed TEXT NOT NULL,
    form_stressed TEXT NOT NULL,
    stress_vowel_indices TEXT NOT NULL,
    grammatical_tags TEXT NOT NULL,
    unmapped_labels TEXT NOT NULL,
    variant_order INTEGER NOT NULL,
    preposition TEXT NOT NULL,
    marked_asterisk INTEGER NOT NULL,
    is_lemma INTEGER NOT NULL,
    is_invariable INTEGER NOT NULL,
    dual_stress_flag INTEGER NOT NULL,
    pedagogical_stressed_form TEXT NOT NULL,
    source_page_sha256 TEXT NOT NULL,
    parser_version TEXT NOT NULL,
    source_entry_fingerprint TEXT NOT NULL
);
CREATE TABLE ulif_forms_failures (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL,
    reason TEXT NOT NULL,
    locator TEXT NOT NULL
);
"""

_WITNESS_L0_DDL = """
CREATE TABLE puls_cefr (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    guideword TEXT DEFAULT '',
    level TEXT DEFAULT '',
    pos TEXT DEFAULT '',
    type TEXT DEFAULT '',
    text TEXT DEFAULT '',
    source TEXT DEFAULT ''
);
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
CREATE TABLE grinchenko (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    definition TEXT NOT NULL DEFAULT '',
    source TEXT DEFAULT ''
);
CREATE TABLE wiktionary (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    definitions TEXT DEFAULT '',
    synonyms TEXT DEFAULT '',
    antonyms TEXT DEFAULT '',
    text TEXT DEFAULT '',
    source TEXT DEFAULT ''
);
CREATE TABLE dmklinger_uk_en (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    pos TEXT DEFAULT '',
    translations TEXT DEFAULT '',
    text TEXT DEFAULT '',
    source TEXT DEFAULT ''
);
CREATE TABLE sum11 (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    definition TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL DEFAULT '',
    source TEXT DEFAULT '',
    sovietization_risk INTEGER NOT NULL DEFAULT 0,
    sovietization_keywords TEXT NOT NULL DEFAULT ''
);
CREATE TABLE pravopys_paragraphs (
    id INTEGER PRIMARY KEY,
    paragraph_number TEXT NOT NULL,
    text TEXT NOT NULL
);
"""

_VESUM_L0_DDL = """
CREATE TABLE forms_all (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL,
    word_form TEXT NOT NULL,
    lemma TEXT NOT NULL,
    pos TEXT NOT NULL,
    tags TEXT NOT NULL,
    source_comment TEXT,
    source_location TEXT NOT NULL,
    word_form_folded TEXT NOT NULL,
    lemma_folded TEXT NOT NULL
);
CREATE TABLE form_markers (
    form_id INTEGER NOT NULL,
    marker TEXT NOT NULL,
    origin TEXT NOT NULL,
    marker_class TEXT NOT NULL,
    PRIMARY KEY (form_id, marker, origin)
);
CREATE TABLE vesum_build_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


# 22 committed-style A1 VTS held-out entries (structural placeholder witness text;
# all 22 headwords and stress marks verified via VESUM/Sources stress oracle).
# Covers Roman-numeral multi-homonym splits (коса I-IV with stress variants, ключ I-III,
# замок, лист, місяць, мати, пара, дорога, ручка, вона), A1 pronoun/verb/indeclinable
# headers (мій, він, жоден, метро, таксі), noun note guard (істота, слово), proper/common
# case split (вікно), single-entry boundaries (швидка, лампа, книга), and A1 cross-reference
# Roman-numeral guard (річ).
VTS_A1_HELDOUT_22: tuple[tuple[int, str, str, list[tuple[str, str | None, list[str]]]], ...] = (
    (
        101,
        "коса",
        (
            f"коса I ко{A}са коса{A} -и, ж. 1》 Witness I.1. 2》 Witness I.2. "
            f"II коса{A} -и, ж. 1》 Witness II.1. "
            f"III коса{A} -и, ж. 1》 Witness III.1. "
            f"IV коса{A} -и, ж. 1》 Witness IV.1.{VTS_FOOTER}"
        ),
        [
            ("I", "noun", [f"ко{A}са", f"коса{A}"]),
            ("II", "noun", [f"коса{A}"]),
            ("III", "noun", [f"коса{A}"]),
            ("IV", "noun", [f"коса{A}"]),
        ],
    ),
    (
        102,
        "ключ",
        (
            "ключ I ключ -а, ч. 1》 Witness I.1. 2》 Witness I.2. "
            "II ключ -а, ч. 1》 Witness II.1. "
            f"III ключ -а, ч. 1》 Witness III.1.{VTS_FOOTER}"
        ),
        [("I", "noun", ["ключ"]), ("II", "noun", ["ключ"]), ("III", "noun", ["ключ"])],
    ),
    (
        103,
        "мій",
        f"мій моя, моє. 1》 Займ. Witness 1.{VTS_FOOTER}",
        [("article", "pron", ["мій"])],
    ),
    (
        104,
        "він",
        f"він його (з прийм. від нього), займ. особ. 3 ос. одн., ч. 1》 Witness 1.{VTS_FOOTER}",
        [("article", "pron", ["він"])],
    ),
    (
        105,
        "вона",
        (
            "вона I в`она-и, ж. Witness I. "
            f"II вон`аїї (з прийм. до неї), займ. особ. 3 ос. одн., ж. 1》 Witness II.{VTS_FOOTER}"
        ),
        [("I", "noun", [f"во{A}на"]), ("II", "pron", [f"вона{A}"])],
    ),
    (
        106,
        "жоден",
        f"жоден жо{A}ден -дна, -дне, жодний, -а, -е, займ. 1》 Witness 1.{VTS_FOOTER}",
        [("article", "pron", [f"жо{A}ден"])],
    ),
    (
        107,
        "істота",
        f"істота істо{A}та -и, ж. Witness 1. || у сполуч. з присв. займ. Witness 2.{VTS_FOOTER}",
        [("article", "noun", [f"істо{A}та"])],
    ),
    (
        108,
        "слово",
        f"слово сло{A}во -у, ч. Уживається як займ. Witness 1.{VTS_FOOTER}",
        [("article", "noun", [f"сло{A}во"])],
    ),
    (
        109,
        "вікно",
        f"вікно вікно{A} -а{A}, с. 1》 Witness 1. 2》 Witness 2.{VTS_FOOTER}",
        [("article", "noun", [f"вікно{A}"])],
    ),
    (
        110,
        "вікно",
        f"вікно Вікно{A} -а{A}, с. Proper witness.{VTS_FOOTER}",
        [("article", "noun", [f"Вікно{A}"])],
    ),
    (
        111,
        "швидка",
        f"швидка швидка{A} -ої, ж., розм. 1》 Witness 1. 2》 Witness 2.{VTS_FOOTER}",
        [("article", "noun", [f"швидка{A}"])],
    ),
    (
        112,
        "замок",
        f"замок I за{A}мок -мку, ч. 1》 Witness I. II замо{A}к -мка, ч. 1》 Witness II.{VTS_FOOTER}",
        [("I", "noun", [f"за{A}мок"]), ("II", "noun", [f"замо{A}к"])],
    ),
    (
        113,
        "лист",
        f"лист I лист -а, ч. 1》 Witness I. II лист -а, ч. 1》 Witness II.{VTS_FOOTER}",
        [("I", "noun", ["лист"]), ("II", "noun", ["лист"])],
    ),
    (
        114,
        "місяць",
        f"місяць I мі{A}сяць -я, ч. 1》 Witness I. II мі{A}сяць -я, ч. 1》 Witness II.{VTS_FOOTER}",
        [("I", "noun", [f"мі{A}сяць"]), ("II", "noun", [f"мі{A}сяць"])],
    ),
    (
        115,
        "мати",
        (
            f"мати I ма{A}ти -тері, ж. 1》 Witness I. "
            f"II ма{A}ти маю, маєш; мин. ч. мав, мала; наказ. сп. май; недок. 1》 Witness II.{VTS_FOOTER}"
        ),
        [("I", "noun", [f"ма{A}ти"]), ("II", "verb", [f"ма{A}ти"])],
    ),
    (
        116,
        "пара",
        f"пара I па{A}ра -и, ж. 1》 Witness I. II па{A}ра -и, ж. 1》 Witness II.{VTS_FOOTER}",
        [("I", "noun", [f"па{A}ра"]), ("II", "noun", [f"па{A}ра"])],
    ),
    (
        117,
        "дорога",
        f"дорога I доро{A}га -и, ж. 1》 Witness I. II дорога{A} -ої, прикм. 1》 Witness II.{VTS_FOOTER}",
        [("I", "noun", [f"доро{A}га"]), ("II", "adj", [f"дорога{A}"])],
    ),
    (
        118,
        "метро",
        f"метро метро{A} невідм., с. 1》 Witness 1.{VTS_FOOTER}",
        [("article", "noun", [f"метро{A}"])],
    ),
    (
        119,
        "таксі",
        f"таксі таксі{A} та{A}ксі невідм., с. 1》 Witness 1.{VTS_FOOTER}",
        [("article", "noun", [f"таксі{A}", f"та{A}ксі"])],
    ),
    (
        120,
        "ручка",
        f"ручка I ру{A}чка -и, ж. 1》 Witness I. II ру{A}чка -и, ж. 1》 Witness II.{VTS_FOOTER}",
        [("I", "noun", [f"ру{A}чка"]), ("II", "noun", [f"ру{A}чка"])],
    ),
    (
        121,
        "лампа",
        f"лампа ла{A}мпа -и, ж. 1》 Witness 1. 2》 Witness 2.{VTS_FOOTER}",
        [("article", "noun", [f"ла{A}мпа"])],
    ),
    (
        122,
        "книга",
        f"книга кни{A}га -и, ж. 1》 Witness 1. 2》 Witness 2.{VTS_FOOTER}",
        [("article", "noun", [f"кни{A}га"])],
    ),
    (
        123,
        "річ",
        f"річ річ речі, ж. 1》 Witness 1 (див. слово I 1)).{VTS_FOOTER}",
        [("article", "noun", ["річ"])],
    ),
)


def _lookup_binding(source_ids: tuple[str, ...] | None = None) -> transforms.TransformBinding:
    selected = transforms.LOOKUP_SOURCES if source_ids is None else {
        sid: transforms.LOOKUP_SOURCES[sid] for sid in source_ids
    }
    return transforms.TransformBinding(sources=selected)


def _paradigm_html(head: str, label: str, gloss: str, rows: tuple[tuple[str, str, str], ...]) -> str:
    body = "".join(
        f'<tr><td class="td_left_style">{case}</td>'
        f'<td class="td_inner_style">{sg}</td><td class="td_inner_style">{pl}</td></tr>'
        for case, sg, pl in rows
    )
    table = f'<table><tr class="td_style"><td>відмінок</td><td>однина</td><td>множина</td></tr>{body}</table>' if rows else ""
    return (
        f'<td id="ContentPlaceHolder1_article"><div align="center"><span class="word_style">{head} </span>'
        f'<span class="gram_style">– {label}</span></div>'
        f'<div align="center" class="comment_style">{gloss}<hr></div>{table}</td>'
    )


def _put_raw(raw_conn: sqlite3.Connection, body: bytes) -> str:
    sha = hashlib.sha256(body).hexdigest()
    raw_conn.execute(
        "INSERT OR IGNORE INTO ulif_dictua_raw_responses (response_sha256, body) VALUES (?, ?)",
        (sha, body),
    )
    return sha


def _add_ulif_entry(
    sources_conn: sqlite3.Connection,
    raw_conn: sqlite3.Connection,
    *,
    entry_id: int,
    query: str,
    head: str,
    label: str,
    gloss: str,
    homonym_index: int,
    rows: tuple[tuple[str, str, str], ...],
    forms_parser_version: str = uv.ULIF_PARSER_VERSION,
) -> None:
    html_text = _paradigm_html(head, label, gloss, rows)
    page_sha = _put_raw(raw_conn, html_text.encode("utf-8"))
    manifest = {"paradigm": f"sha256:{page_sha}"}
    manifest_sha = _put_raw(raw_conn, json.dumps(manifest, sort_keys=True).encode("utf-8"))
    entry = {
        "id": entry_id,
        "normalized_query": query,
        "homonym_index": homonym_index,
        "canonical_headword": head,
        "grammatical_label": label,
        "sense_gloss": gloss,
        "content_sha256": "c" * 64,
        "register_position": f"1:{entry_id}",
        "homonym_checked": 1,
        "raw_response_ref": f"sha256:{manifest_sha}",
        "retrieved_at": "2026-11-30T00:00:00Z",
        "response_sha256": manifest_sha,
        "parser_version": "ulif-dictua-v2",
        "status": "ok",
    }
    sources_conn.execute(
        "INSERT INTO ulif_dictua_entries VALUES "
        "(:id,:normalized_query,:homonym_index,:canonical_headword,:grammatical_label,:sense_gloss,"
        ":content_sha256,:register_position,:homonym_checked,:raw_response_ref,:retrieved_at,"
        ":response_sha256,:parser_version,:status)",
        entry,
    )
    sec = {
        "id": entry_id * 10 + 1,
        "entry_id": entry_id,
        "kind": "paradigm",
        "source_order": 0,
        "sense_or_group_id": "paradigm:1",
        "payload_json": json.dumps({"head": head}),
    }
    sources_conn.execute(
        "INSERT INTO ulif_dictua_sections VALUES (:id,:entry_id,:kind,:source_order,:sense_or_group_id,:payload_json)",
        sec,
    )
    fp = uv.compute_ulif_entry_fingerprint(entry, [sec])
    parsed = ulif_dictua_parse.parse_ulif_entry(html_text, homonym_index=homonym_index)["forms"]
    for idx, form in enumerate(parsed, 1):
        sources_conn.execute(
            "INSERT INTO ulif_forms VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                entry_id * 100 + idx,
                entry_id,
                form["entry_key"],
                form["form_unstressed"],
                form["form_stressed"],
                json.dumps(form["stress_vowel_indices"]),
                json.dumps(form["grammatical_tags"]),
                json.dumps(form["unmapped_labels"]),
                form["variant_order"],
                form["preposition"],
                int(form["marked_asterisk"]),
                int(form["is_lemma"]),
                int(form["is_invariable"]),
                int(form["dual_stress_flag"]),
                form["pedagogical_stressed_form"],
                page_sha,
                forms_parser_version,
                fp,
            ),
        )


def _make_world(tmp_path: Path) -> dict[str, Any]:
    """Create hermetic synthetic L0 stores (sources, vesum, ulif_raw, atlas) under ``tmp_path``."""
    root = tmp_path / "repo"
    (root / "scripts").mkdir(parents=True)
    (root / "data").mkdir()
    sources_path = tmp_path / "sources.db"
    vesum_path = tmp_path / "vesum.db"
    raw_path = tmp_path / "ulif_raw.sqlite"
    atlas_path = tmp_path / "atlas.db"

    with closing(sqlite3.connect(sources_path)) as sconn, closing(sqlite3.connect(raw_path)) as rconn:
        sconn.executescript(_ULIF_L0_DDL + _WITNESS_L0_DDL + SLOVNYK_ME_SCHEMA_SQL + SUM20_SCHEMA_SQL + SUM20_MIRROR_DDL)
        rconn.executescript(ulif_raw_cache.RAW_SCHEMA)

        # ULIF: two distinct homonyms of замок.
        _add_ulif_entry(
            sconn,
            rconn,
            entry_id=1,
            query="замок",
            head=f"за{A}мок",
            label="іменник чоловічого роду",
            gloss="fortress",
            homonym_index=1,
            rows=(("називний", f"за{A}мок", f"за{A}мки"), ("родовий", f"за{A}мку", f"за{A}мків")),
        )
        _add_ulif_entry(
            sconn,
            rconn,
            entry_id=2,
            query="замок",
            head=f"замо{A}к",
            label="іменник чоловічого роду",
            gloss="lock",
            homonym_index=2,
            rows=(("називний", f"замо{A}к", f"замки{A}"), ("родовий", f"замка{A}", f"замкі{A}в")),
        )

        # VTS: 22+ A1 held-out entries.
        for row_id, word, text, _ in VTS_A1_HELDOUT_22:
            sconn.execute(
                "INSERT INTO slovnyk_me_entries "
                "(id, word, normalized_word, dictionary_slug, dictionary_label, source_url, text, content_sha256, use_role) "
                "VALUES (?, ?, ?, 'vts', 'ВТС', ?, ?, ?, 'reference')",
                (row_id, word, word, f"https://slovnyk.me/dict/vts/{word}#{row_id}", text, sha256_text(text)),
            )

        # Slovnyk secondary witnesses.
        syn_text = f"ключ Синонім witness.{VTS_FOOTER}"
        sconn.execute(
            "INSERT INTO slovnyk_me_entries "
            "(id, word, normalized_word, dictionary_slug, dictionary_label, source_url, text, content_sha256, use_role) "
            "VALUES (501, 'ключ', 'ключ', 'synonyms', 'Словник синонімів', 'https://slovnyk.me/dict/syn/ключ', ?, ?, 'reference')",
            (syn_text, sha256_text(syn_text)),
        )

        # SUM-20 official (2 homonyms of замок) + senses + citations.
        for idx, (wordid, head, text) in enumerate((
            (1001, f"за{A}мок", "Official SUM-20 witness 1."),
            (1002, f"замо{A}к", "Official SUM-20 witness 2."),
        ), 1):
            sconn.execute(
                "INSERT INTO sum20_articles VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (idx, wordid, "замок", "замок", head, "ч.", "-мку, ч.", "", text, text,
                 f"https://sum20ua.com/?wordid={wordid}", "2026-11-30", sha256_text(text), "sum20-v1", ""),
            )
            sconn.execute(
                "INSERT INTO sum20_senses VALUES (?,?,?,?,?)",
                (idx * 10, idx, 1, f"Sense {idx}.", '["книжн."]'),
            )
            sconn.execute(
                'INSERT INTO sum20_citations (id, article_id, sense_ref, "order", citation_text, parsed_bib_fields) '
                "VALUES (?,?,?,?,?,?)",
                (idx * 100, idx, 1, 1, f"Citation {idx}.", '{"author":"Fixture"}'),
            )

        # SUM-20 mirror (mirror_only for коса with numbered homonyms).
        sconn.execute(
            "INSERT INTO sum20_mirror_imports VALUES (1,'g1','sum20-mirror-rule-v1','0','1','1','u','t','o','{}','t')"
        )
        mirror_text = f"коса КОСА{A}¹, и, ж. 1. Mirror I. КОСА{A}², и, ж. 1. Mirror II.{MIRROR_FOOTER}"
        sconn.execute(
            "INSERT INTO sum20_mirror_articles VALUES (1,'https://slovnyk.me/dict/newsum/коса',"
            "'https://slovnyk.me/dict/newsum/коса','slovnyk.me','коса','коса','коса','коса',?,'{}','2026-11-30',?,1)",
            (mirror_text, sha256_text(mirror_text)),
        )

        # PULS, ESUM, Hrinchenko, Wiktionary, DMKlinger.
        sconn.execute("INSERT INTO puls_cefr VALUES (1,'коса','','A1','іменник','значення','коса (A1)','PULS')")
        sconn.execute("INSERT INTO esum_etymology_meta VALUES (1,'коса',3,42,'h1','ESUM witness.','[\"kosa\"]','ЕСУМ')")
        sconn.execute("INSERT INTO grinchenko VALUES (1,'коса','Pre-Soviet witness.','Грінченко (1907)')")
        sconn.execute("INSERT INTO wiktionary VALUES (1,'коса','def','','','Wiktionary witness.','Вікісловник')")
        sconn.execute("INSERT INTO dmklinger_uk_en VALUES (1,'коса','noun','[\"braid\",\"scythe\"]','braid','DMKlinger')")
        sconn.commit()
        rconn.commit()

    with closing(sqlite3.connect(vesum_path)) as vconn:
        vconn.executescript(_VESUM_L0_DDL)
        vconn.execute("INSERT INTO vesum_build_metadata VALUES ('canonical_jsonl_sha256', ?)", ("5" * 64,))
        vconn.executemany(
            "INSERT INTO forms_all VALUES (?,?,?,?,?,?,?,?,?,?)",
            [
                (1, 10, "замок", "замок", "noun", "noun:inanim:m:v_naz", f"за{A}мок", "dict:1", "замок", "замок"),
                (2, 10, "замку", "замок", "noun", "noun:inanim:m:v_rod", None, "dict:2", "замку", "замок"),
                (3, 10, "замкище", "замок", "noun", "noun:inanim:m:v_naz:bad", None, "dict:3", "замкище", "замок"),
                (4, 11, "замок", "замок", "noun", "noun:inanim:m:v_naz", f"замо{A}к", "dict:4", "замок", "замок"),
                (5, 11, "замка", "замок", "noun", "noun:inanim:m:v_rod", None, "dict:5", "замка", "замок"),
            ],
        )
        vconn.execute("INSERT INTO form_markers VALUES (3, 'bad', 'tag', 'register')")
        vconn.commit()

    with closing(sqlite3.connect(atlas_path)) as aconn:
        aconn.executescript(ATLAS_DDL)
        aconn.execute(
            "INSERT INTO articles VALUES ('kosa-1','коса́','коса','lemma','noun','braid','approved','public','A1',NULL,'t','t')"
        )
        aconn.execute(
            "INSERT INTO article_payloads VALUES ('kosa-1',1,?,1)",
            (json.dumps({"slug": "kosa-1", "sections": {"overview": {"source": "fixture"}}}),),
        )
        aconn.execute("INSERT INTO aliases VALUES ('коси','inflected_form','vesum','kosa-1','public')")
        aconn.execute("INSERT INTO enrichment VALUES ('kosa-1','etymology',?,'esum','t','local')", ('{"note":"x"}',))
        aconn.execute("INSERT INTO article_provenance VALUES ('kosa-1','ulif','ulif:1','exact')")
        aconn.commit()

    return {
        "root": root,
        "target": build_store.writer_target(test_data_dir=root / "data"),
        "sources_path": sources_path,
        "vesum_path": vesum_path,
        "raw_path": raw_path,
        "atlas_path": atlas_path,
        "stores": {
            "sources": topology.StoreBinding("sources", sources_path),
            "vesum": topology.StoreBinding("vesum", vesum_path),
        },
        "extra_stores": {
            "ulif_raw": raw_path,
            "atlas": atlas_path,
        },
    }


def _build_world(world: dict[str, Any], *, binding: transforms.TransformBinding | None = None) -> build_store.BuildResult:
    return build_store.build(
        world["target"],
        binding=binding or _lookup_binding(),
        stores=world["stores"],
        extra_stores=world["extra_stores"],
        repository_root=world["root"],
        admission=NO_BUDGET,
    )


def test_homonyms_stay_distinct(tmp_path: Path) -> None:
    """Defect class: homonyms merged into one entry (plus all 11 S2 sources, 22+ VTS A1 held-out entries, and VTS-delta == clean)."""
    world = _make_world(tmp_path)
    result = _build_world(world)
    assert result.verify_receipt["ok"] is True

    opened = generation.open_generation(
        result.published,
        binding=_lookup_binding(),
        repository_root=world["root"],
    )
    assert isinstance(opened, generation.OpenGeneration)
    reader = dicts.LookupReader(opened)
    try:
        # 1. Held-out >=20 VTS A1 entries replay with distinct Roman homonym blocks & stress variants.
        assert len({word for _, word, _, _ in VTS_A1_HELDOUT_22}) >= 20
        for row_id, word, _text, expected_blocks in VTS_A1_HELDOUT_22:
            parts = [p for p in reader.vts_partitions(word, a1_rules=True) if p["source_id"] == row_id]
            got = [(p["homonym_roman"], p["pos"], p["stress_variants"]) for p in parts]
            assert got == expected_blocks, (row_id, word, got, expected_blocks)
            assert all("Джерело:" not in (p["body_text"] or "") for p in parts)
            assert all(p["prov_raw_locator"] and p["prov_parser_version"] == "vts-lookup-v1" for p in parts)

        kosa_parts = reader.vts_partitions("коса", a1_rules=True)
        assert [p["homonym_roman"] for p in kosa_parts] == ["I", "II", "III", "IV"]
        assert kosa_parts[0]["stress_variants"] == [f"ко{A}са", f"коса{A}"]
        assert kosa_parts[0]["sense_numbers"] == [1, 2]
        assert [p["homonym_roman"] for p in reader.vts_partitions("ключ", a1_rules=True)] == ["I", "II", "III"]

        # 2. ULIF homonyms stay distinct with separate authenticated paradigms.
        ulif_homs = reader.ulif_homonyms("замок")
        assert [(h["homonym_ordinal"], h["canonical_headword"]) for h in ulif_homs] == [
            (1, f"за{A}мок"),
            (2, f"замо{A}к"),
        ]
        f1 = reader.ulif_forms(1)
        f2 = reader.ulif_forms(2)
        assert f1 is not None and f2 is not None
        assert {r["form_unstressed"] for r in f1} != {r["form_unstressed"] for r in f2}
        assert len(reader.ulif_sections(1, kind="paradigm")) == 1

        # 3. VESUM keeps both entries distinct and hides HIDDEN_MARKERS by default.
        visible = reader.vesum_forms("замок")
        assert [r["id"] for r in visible] == [1, 2, 4, 5]
        all_forms = reader.vesum_forms("замок", include_hidden=True)
        assert [r["id"] for r in all_forms] == [1, 2, 3, 4, 5]
        assert [r["id"] for r in reader.vesum_by_form("замку")] == [2]

        # 4. SUM-20 official + mirror, PULS, ESUM, Hrinchenko witness, Atlas, Wiktionary, DMKlinger, Slovnyk.
        sum20 = reader.sum20_articles("замок")
        assert [(a["wordid"], a["stressed_headword"]) for a in sum20] == [(1001, f"за{A}мок"), (1002, f"замо{A}к")]
        assert len(sum20[0]["senses"]) == 1 and len(sum20[0]["citations"]) == 1
        mirrors = reader.sum20_mirror_articles("коса")
        assert len(mirrors) == 1 and mirrors[0]["official_relation"] == dicts.MIRROR_ONLY
        assert [p["partition_label"] for p in mirrors[0]["partitions"]] == [f"КОСА{A}¹", f"КОСА{A}²"]
        assert [r["level"] for r in reader.puls("коса")] == ["A1"]
        assert reader.esum("коса")[0]["vol"] == 3
        grinchenko = reader.grinchenko("коса")
        assert len(grinchenko) == 1 and grinchenko[0]["evidence_role"] == "pre_soviet_witness"
        atlas = reader.atlas_articles("коса")
        assert len(atlas) == 1 and atlas[0]["slug"] == "kosa-1" and len(atlas[0]["aliases"]) == 1
        assert len(reader.wiktionary("коса")) == 1
        assert reader.dmklinger("коса")[0]["translations"] == ["braid", "scythe"]
        assert [r["dictionary_slug"] for r in reader.slovnyk("ключ")] == ["synonyms"]
    finally:
        reader.close()

    # 5. VTS-only incremental delta build equals a clean build on logical_sha256 (Condition 7).
    updated_text = f"лампа ла{A}мпа -и, ж. 1》 Updated witness.{VTS_FOOTER}"
    mutate_sqlite(
        world["sources_path"],
        "UPDATE slovnyk_me_entries SET text = ?, content_sha256 = ? WHERE id = 121",
        (updated_text, sha256_text(updated_text)),
    )
    mutate_sqlite(world["sources_path"], "DELETE FROM slovnyk_me_entries WHERE id = 122")
    added_text = f"стіл стіл стола, ч. 1》 New witness.{VTS_FOOTER}"
    mutate_sqlite(
        world["sources_path"],
        "INSERT INTO slovnyk_me_entries "
        "(id, word, normalized_word, dictionary_slug, dictionary_label, source_url, text, content_sha256, use_role) "
        "VALUES (199, 'стіл', 'стіл', 'vts', 'ВТС', 'https://slovnyk.me/dict/vts/стіл', ?, ?, 'reference')",
        (added_text, sha256_text(added_text)),
    )
    incremental = _build_world(world)
    assert incremental.diff["sources"]["vts"]["reused_units"] == len(VTS_A1_HELDOUT_22) - 2
    assert incremental.diff["sources"]["vts"]["reparsed_units"] == 2
    assert incremental.diff["sources"]["vts"]["tombstoned_units"] == 1
    assert incremental.diff["sources"]["ulif"]["reparsed_units"] == 0
    assert incremental.diff["sources"]["vesum"]["reparsed_units"] == 0

    clean_root = tmp_path / "clean_repo"
    (clean_root / "scripts").mkdir(parents=True)
    (clean_root / "data").mkdir()
    clean = build_store.build(
        build_store.writer_target(test_data_dir=clean_root / "data"),
        binding=_lookup_binding(),
        stores=world["stores"],
        extra_stores=world["extra_stores"],
        repository_root=clean_root,
        admission=NO_BUDGET,
    )
    assert incremental.verify_receipt["counts"]["logical_sha256"] == clean.verify_receipt["counts"]["logical_sha256"]


def test_bad_raw_input_is_refused(tmp_path: Path) -> None:
    """Defect class: a malformed raw row enters the store."""
    world = _make_world(tmp_path)
    baseline = _build_world(world)
    baseline_sha = hashlib.sha256(baseline.published.read_bytes()).hexdigest()

    # 1. Corrupt ULIF raw cache blob -> build refused fail-closed, published generation intact.
    mutate_sqlite(world["raw_path"], "UPDATE ulif_dictua_raw_responses SET body = X'deadbeef' WHERE rowid = 1")
    with pytest.raises(build_store.BuildRefused, match="lookup_input_invalid:ulif:ulif_raw_object_corrupt"):
        _build_world(world, binding=_lookup_binding(("ulif",)))
    assert hashlib.sha256(baseline.published.read_bytes()).hexdigest() == baseline_sha

    # 2. Malformed VTS content_sha256 (non-hex) -> refused fail-closed.
    mutate_sqlite(world["sources_path"], "UPDATE slovnyk_me_entries SET content_sha256 = 'not-a-sha' WHERE id = 101")
    with pytest.raises(build_store.BuildRefused, match="lookup_input_invalid:vts:malformed_slovnyk_content_sha256"):
        _build_world(world, binding=_lookup_binding(("vts",)))

    # 3. Malformed DMKlinger JSON translations -> refused fail-closed.
    mutate_sqlite(world["sources_path"], "UPDATE dmklinger_uk_en SET translations = '{bad-json' WHERE id = 1")
    with pytest.raises(build_store.BuildRefused, match="lookup_input_invalid:dmklinger:malformed_dmklinger_translations"):
        _build_world(world, binding=_lookup_binding(("dmklinger",)))

    # 4. Malformed Atlas payload JSON -> refused fail-closed.
    mutate_sqlite(world["atlas_path"], "UPDATE article_payloads SET payload_json = '[]' WHERE slug = 'kosa-1'")
    with pytest.raises(build_store.BuildRefused, match="lookup_input_invalid:atlas:malformed_atlas_payload"):
        _build_world(world, binding=_lookup_binding(("atlas",)))

    # 5. Malformed VESUM marker origin -> refused fail-closed.
    mutate_sqlite(world["vesum_path"], "UPDATE form_markers SET origin = 'bogus' WHERE form_id = 3")
    with pytest.raises(build_store.BuildRefused, match="lookup_input_invalid:vesum:invalid_vesum_marker_origin"):
        _build_world(world, binding=_lookup_binding(("vesum",)))

    # 6. Stale ULIF derived forms refuse attachment (auth_status='stale_parser_version', forms=None).
    world2 = _make_world(tmp_path / "stale_ulif")
    mutate_sqlite(world2["sources_path"], "UPDATE ulif_forms SET parser_version = 'ulif-forms-v0' WHERE entry_id = 1")
    built = _build_world(world2, binding=_lookup_binding(("ulif",)))
    with closing(open_readonly(built.published)) as conn:
        auth = uv.lookup_ulif_auth(conn, 1)
        assert auth is not None and auth["auth_status"] == "stale_parser_version"
        assert uv.lookup_ulif_forms(conn, 1) is None
        assert uv.lookup_ulif_forms(conn, 2) is not None


def test_parser_version_change_invalidates_rows(tmp_path: Path) -> None:
    """Defect class: rows built by an old parser survive a parser change."""
    world = _make_world(tmp_path)
    b1 = _lookup_binding(("ulif", "vts", "vesum"))
    g1 = _build_world(world, binding=b1)
    assert g1.verify_receipt["ok"] is True

    # Identical inputs + identical binding -> 100% reuse.
    g2 = _build_world(world, binding=b1)
    assert g2.diff["sources"]["vts"]["reused_units"] == len(VTS_A1_HELDOUT_22)
    assert g2.diff["sources"]["vts"]["reparsed_units"] == 0
    assert g2.diff["sources"]["ulif"]["reused_units"] == 2
    assert g2.verify_receipt["counts"]["logical_sha256"] == g1.verify_receipt["counts"]["logical_sha256"]

    # Bump only VTS parser version -> every VTS row reparses, ULIF & VESUM stay reused.
    parsers_v2 = {
        **b1.parsers,
        "vts": replace(b1.parsers["vts"], version="vts-lookup-v2"),
    }
    b2 = replace(b1, parsers=parsers_v2)
    g3 = _build_world(world, binding=b2)
    assert g3.diff["sources"]["vts"]["reused_units"] == 0
    assert g3.diff["sources"]["vts"]["reparse_reasons"] == {"transform_changed": len(VTS_A1_HELDOUT_22)}
    assert g3.diff["sources"]["ulif"]["reused_units"] == 2
    assert g3.diff["sources"]["vesum"]["reused_units"] == 2

    with closing(open_readonly(g3.published)) as conn:
        vts_versions = {
            row[0] for row in conn.execute("SELECT DISTINCT parser_version FROM lookup_provenance WHERE source_id = 'vts'")
        }
        assert vts_versions == {"vts-lookup-v2"}
        assert verify.verify_generation(conn, binding=b2, expect_status="published").ok

    # A reader bound to the old parser refuses G3 as stale; a reader on b2 opens it cleanly.
    stale_view = generation.open_generation(g3.published, binding=b1, repository_root=world["root"])
    assert stale_view == generation.Unavailable("lexdata_stale", g3.generation)
    fresh_view = generation.open_generation(g3.published, binding=b2, repository_root=world["root"])
    assert isinstance(fresh_view, generation.OpenGeneration)
    fresh_view.close()


def test_vts_footer_is_quarantined_and_counted(tmp_path: Path) -> None:
    """Defect class: a source footer becomes a meaning (and footer-less entries are quarantined and counted)."""
    world = _make_world(tmp_path)
    # Short complete entry (<= 200 chars) WITH footer -> must NOT be quarantined.
    short_complete = f"сон сон -у, ч. 1》 Short witness.{VTS_FOOTER}"
    assert len(short_complete) < 200
    # Long incomplete entry (> 400 chars) WITHOUT footer -> MUST be quarantined (length is never the signal).
    long_footerless = "ліс ліс -у, ч. 1》 " + ("Incomplete witness segment. " * 20)
    assert len(long_footerless) > 400
    second_footerless = "поле по́ле -я, с. 1》 Truncated witness without footer."
    snippet_mismatch = "ріка ріка́…"

    for row_id, word, text, sha in (
        (301, "сон", short_complete, sha256_text(short_complete)),
        (302, "ліс", long_footerless, sha256_text(long_footerless)),
        (303, "поле", second_footerless, sha256_text(second_footerless)),
        (304, "ріка", snippet_mismatch, "a" * 64),
    ):
        mutate_sqlite(
            world["sources_path"],
            "INSERT INTO slovnyk_me_entries "
            "(id, word, normalized_word, dictionary_slug, dictionary_label, source_url, text, content_sha256, use_role) "
            "VALUES (?, ?, ?, 'vts', 'ВТС', ?, ?, ?, 'reference')",
            (row_id, word, word, f"https://slovnyk.me/dict/vts/{word}#{row_id}", text, sha),
        )

    binding = _lookup_binding(("vts",))
    result = _build_world(world, binding=binding)
    assert result.verify_receipt["ok"] is True
    assert result.diff["sources"]["vts"]["quarantined_units"] == 3
    assert result.verify_receipt["counts"]["vts_quarantined"] == 3
    assert result.verify_receipt["counts"]["quarantined_by_source"] == {"vts": 3}

    opened = generation.open_generation(result.published, binding=binding, repository_root=world["root"])
    assert isinstance(opened, generation.OpenGeneration)
    reader = dicts.LookupReader(opened)
    try:
        # Short entry with footer is parsed cleanly without the footer text.
        son_parts = reader.vts_partitions("сон", a1_rules=True)
        assert len(son_parts) == 1 and "Джерело:" not in (son_parts[0]["body_text"] or "")
        # Footer-less and unauthenticated entries yield ZERO meaning partitions and typed quarantine rows.
        for word in ("ліс", "поле", "ріка"):
            assert reader.vts_partitions(word, a1_rules=True) == []
            assert reader.vts_partitions(word, a1_rules=False) == []
        quarantined = {row["source_id"]: row["refusal_code"] for row in reader.vts_quarantine()}
        assert quarantined == {
            302: "missing_source_footer",
            303: "missing_source_footer",
            304: "full_source_unavailable",
        }
    finally:
        reader.close()

    # Incremental rebuild preserves exact quarantine count.
    rebuilt = _build_world(world, binding=binding)
    assert rebuilt.diff["sources"]["vts"]["quarantined_units"] == 3
    assert rebuilt.verify_receipt["counts"]["vts_quarantined"] == 3

    # Verifier catches a leaked "Джерело:" footer in lookup_vts_partitions.
    tampered = tmp_path / "tampered.db"
    tampered.write_bytes(result.published.read_bytes())
    mutate_sqlite(
        tampered,
        "UPDATE lookup_vts_partitions SET body_text = body_text || ' Джерело: ВТС' WHERE source_id = 301",
    )
    with closing(open_readonly(tampered)) as conn:
        report = verify.verify_generation(conn, binding=binding, expect_status="published")
        assert report.violations["vts_footer_leaked_into_meaning"] >= 1


def test_sum11_never_enters_the_normative_store(tmp_path: Path) -> None:
    """Defect class: Soviet normative dictionary in the normative store."""
    world = _make_world(tmp_path)
    # Populate upstream SUM-11, slovnyk_me SUM-11 slugs, and Pravopys (Phase-2 excluded).
    mutate_sqlite(
        world["sources_path"],
        "INSERT INTO sum11 VALUES (1, 'коса', 'Sovietized witness.', 'Sovietized text.', 'СУМ-11', 2, 'колгосп')",
    )
    for row_id, slug in ((901, "sum"), (902, "sum11"), (903, "SUM-11"), (904, "sum_11")):
        text = f"коса Soviet witness {row_id}.{VTS_FOOTER}"
        mutate_sqlite(
            world["sources_path"],
            "INSERT INTO slovnyk_me_entries "
            "(id, word, normalized_word, dictionary_slug, dictionary_label, source_url, text, content_sha256, use_role) "
            "VALUES (?, 'коса', 'коса', ?, 'СУМ-11', ?, ?, ?, 'reference')",
            (row_id, slug, f"https://slovnyk.me/dict/{slug}/коса", text, sha256_text(text)),
        )
    mutate_sqlite(
        world["sources_path"],
        "INSERT INTO pravopys_paragraphs VALUES (1, '§ 1', 'Pravopys witness.')",
    )

    result = _build_world(world)
    assert result.verify_receipt["ok"] is True

    opened = generation.open_generation(result.published, binding=_lookup_binding(), repository_root=world["root"])
    assert isinstance(opened, generation.OpenGeneration)
    reader = dicts.LookupReader(opened)
    try:
        # Zero SUM-11 or Pravopys provenance or Slovnyk rows anywhere in the published store.
        assert opened.conn.execute(
            "SELECT count(*) FROM lookup_provenance WHERE lower(source_id) IN ('sum11','sum_11','sum-11','pravopys','pravopys_2019')"
        ).fetchone() == (0,)
        assert opened.conn.execute(
            "SELECT count(*) FROM lookup_slovnyk WHERE lower(dictionary_slug) IN ('sum','sum11','sum_11','sum-11')"
        ).fetchone() == (0,)

        # Modern meanings expose only SUM-20, mirror fallback, and VTS — never SUM-11.
        meanings = reader.modern_meanings("коса", a1_rules=True)
        assert set(meanings) == {"sum20", "sum20_slovnyk_mirror", "vts_busel_slovnyk_me"}
        assert len(meanings["vts_busel_slovnyk_me"]) == 4

        # Hrinchenko stays strictly tagged as pre-Soviet witness.
        assert [r["evidence_role"] for r in reader.grinchenko("коса")] == ["pre_soviet_witness"]

        # Direct normative lookup for SUM-11 fails closed.
        for slug in ("sum", "sum11", "SUM-11"):
            with pytest.raises(ValueError, match="phase1_normative_source_excluded"):
                reader.slovnyk("коса", dictionary_slug=slug)
    finally:
        reader.close()

    # SQLite CHECK constraints block direct insertion of SUM-11 into lookup tables.
    tampered = tmp_path / "sum11_inject.db"
    tampered.write_bytes(result.published.read_bytes())
    with closing(sqlite3.connect(tampered)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        unit_id = conn.execute("SELECT unit_id FROM l1_source_unit LIMIT 1").fetchone()[0]
        prov_id = conn.execute("SELECT provenance_id FROM lookup_provenance LIMIT 1").fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO lookup_provenance VALUES (999999, ?, 'sum11', 'e', 'loc', ?, '1', 'v1')",
                (unit_id, "0" * 64),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO lookup_slovnyk VALUES "
                "(999999, ?, ?, 'sum', 'коса', 'коса', 'СУМ-11', 'u', 't', ?, 'reference', 0, 0, 0, 1, 0, NULL)",
                (unit_id, prov_id, "0" * 64),
            )
