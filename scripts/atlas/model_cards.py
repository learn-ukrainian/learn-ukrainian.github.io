"""Collect source evidence and verify the ten model word cards (#14568)."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from lu_machinery.lib.readonly_sqlite import open_readonly

from scripts.atlas.a1_v9.sources import ACUTE, SourceReaders, plain

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "registry" / "atlas" / "model-cards"
DEFAULT_CARDS, DEFAULT_LABELS, DEFAULT_OPEN = DATA_DIR / "cards.json", DATA_DIR / "labels.tsv", DATA_DIR / "open.tsv"
BUILT_CARDS_DEFAULT = Path("/var/lib/machinery/batch_state/tasks/cards-model-1.inputs/built-cards.jsonl")
PRIMARY_DATA = Path("/home/ops/learn-ukrainian/data")
ULIF_IDIOMS_PATH = PRIMARY_DATA / "datasets/word-cards/builds/ulif-idioms/ulif_idioms.json"

TEN_POS = ("іменник", "прикметник", "числівник", "займенник", "дієслово", "прислівник", "прийменник", "сполучник", "частка", "вигук")
ELEVEN_LEMMAS = ("день", "великий", "один", "весь", "писати", "написати", "погано", "перед", "щоб", "не", "спасибі")
ALL_FIELDS = (
    "headword_stress", "pos_grammar", "paradigm", "aspect_partner", "comparison", "variants",
    "meanings", "government", "examples", "synonyms", "antonyms", "idioms", "collocations",
    "proverbs", "diminutives", "word_family", "etymology", "orthoepy_orthography",
    "usage_russianism_notes", "paronyms", "audio",
)
BUTY_ULIF_ID = 30318
CEFR_RE = re.compile(r"\b(?:A1|A2|B1|B2|C1|C2)\b")
EXCEPTION_RE = re.compile(r"(?<!без )\b(?:виняток|винятки|винятку|винятком|винятків|exception)\b", re.I)
INTERNAL_RE = re.compile(r"(?:\(дзеркало\)|Словник\.me|УМІФ\s+\d+)", re.I)
ENGLISH_UI_RE = re.compile(
    r"\b(?:noun|verb|adjective|adverb|pronoun|numeral|preposition|conjunction|particle|interjection|"
    r"present|past|future|imperative|conditional|meaning|example|examples|synonyms|antonyms|idioms|"
    r"proverbs|usage|notes|forms|singular|plural|nominative|genitive|dative|accusative|instrumental|"
    r"locative|vocative|search|light|dark|theme|close|open|source|sources|word|card|cards)\b",
    re.I,
)
WS_RE = re.compile(r"\s+")
CUT_RE = re.compile(r"\s*(?:\[\.\.\.\]|\[…\]|…)\s*")
VOWELS = set("аеєиіїоуюяАЕЄИІЇОУЮЯ")
WORD_RE = re.compile(r"[А-Яа-яЄІЇҐєіїґ'\u2019\u0301]+")
MERGED_QUOTE_RE = re.compile(r"(?:\((?:приказка|прислів['’]я|із журн\.)\)\s*;|[*]\s*Образно\.)", re.I)


def _ro_connect(path: Path) -> Any:
    return open_readonly(path) if path.exists() else None


def _norm_ws(text: str) -> str:
    return WS_RE.sub(" ", unicodedata.normalize("NFC", text).replace("\u00a0", " ")).strip()


def _text_in_source(snippet: str, haystack: str) -> bool:
    h_norm, h_plain = _norm_ws(haystack), plain(_norm_ws(haystack))
    parts = [p for p in CUT_RE.split(_norm_ws(snippet)) if p]
    if not parts:
        return False
    pos = 0
    for part in parts:
        idx = h_norm.find(part, pos)
        if idx < 0:
            idx = h_plain.find(plain(part), pos)
            if idx < 0:
                return False
            pos = idx + len(plain(part))
        else:
            pos = idx + len(part)
    return True


def collect_all(out_path: Path, built_path: Path = BUILT_CARDS_DEFAULT) -> dict[str, Any]:
    """Collect every local source record for all eleven lemmas into one raw packet."""
    built = {json.loads(ln)["headword"]: json.loads(ln) for ln in built_path.read_text(encoding="utf-8").splitlines() if ln.strip()} if built_path.exists() else {}
    idioms_db = json.loads(ULIF_IDIOMS_PATH.read_text(encoding="utf-8")) if ULIF_IDIOMS_PATH.exists() else {}
    movaua, movne = _ro_connect(PRIMARY_DATA / "movaua.db"), _ro_connect(PRIMARY_DATA / "movne_pytannya.db")
    packet: dict[str, Any] = {"lemmas": {}}
    with ExitStack() as stack:
        readers = SourceReaders(ROOT, stack)
        src, packet["pins"] = readers.sources, readers.pins()
        anna = src.execute("SELECT section_id, full_text FROM textbook_sections WHERE source_file='anna-ohoiko-500-verbs' AND CAST(section_number AS INTEGER)=313").fetchone()
        packet["anna_313"] = {"section_id": anna[0], "text": anna[1]} if anna else None
        for lemma in ELEVEN_LEMMAS:
            ue = readers.ulif_entries(lemma)
            eids = [e["id"] for e in ue if e["status"] == "ok"]
            secs = [
                {"id": r[0], "entry_id": r[1], "kind": r[2], "group": r[3], "payload": json.loads(r[4])}
                for r in (src.execute(f"SELECT id, entry_id, kind, sense_or_group_id, payload_json FROM ulif_dictua_sections WHERE entry_id IN ({','.join('?' * len(eids))}) AND kind!='paradigm' ORDER BY kind, source_order", eids) if eids else [])
            ]
            packet["lemmas"][lemma] = {
                "built_card": built.get(lemma), "ulif_entries": ue, "ulif_sections": secs,
                "sum20_official": readers.sum20_official(lemma), "sum20_mirror": readers.sum20_mirror(lemma),
                "slovnyk_me": [{"id": r[0], "slug": r[1], "role": r[2], "sov": r[3], "text": r[4]} for r in src.execute("SELECT id, dictionary_slug, use_role, sovietization_risk, text FROM slovnyk_me_entries WHERE normalized_word=? AND dictionary_slug NOT IN ('ukreng','newsum') ORDER BY dictionary_slug, id", (lemma,))],
                "relation_pairs": [{"id": r[0], "rel": r[1], "a": r[2], "b": r[3], "src": r[4]} for r in src.execute("SELECT id, relation, word_a, word_b, source FROM relation_pairs WHERE word_a=? OR word_b=?", (lemma, lemma))],
                "esum": [{"id": r[0], "lemma": r[1], "vol": r[2], "page": r[3], "text": r[4]} for r in src.execute("SELECT id, lemma, vol, page, etymology_text FROM esum_etymology_meta WHERE lower(lemma)=?", (lemma,))],
                "ulif_idioms": {k: idioms_db["words"].get(k) for k in idioms_db.get("words_by_spelling", {}).get(lemma, [])} if idioms_db else {},
                "movaua": [{"id": r[0], "q": r[1], "rec": r[2], "reason": r[3]} for r in movaua.execute("SELECT id, questioned_form, recommended_form, reasoning FROM movaua_usage_pairs WHERE lower(questioned_form) LIKE ? OR lower(recommended_form) LIKE ? LIMIT 10", (f"%{lemma}%", f"%{lemma}%"))] if movaua else [],
                "movne": [{"id": r[0], "issue": r[1], "q": r[2], "verdict": r[3]} for r in movne.execute("SELECT id, issue_number, questioned_form, verdict_form FROM movne_word_pairs WHERE lower(questioned_form) LIKE ? OR lower(verdict_form) LIKE ? LIMIT 10", (f"%{lemma}%", f"%{lemma}%"))] if movne else [],
            }
    for c in (movaua, movne):
        if c:
            c.close()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    return packet


def _fetch_source_text(locator: str, con: Any, movaua: Any, movne: Any, idioms_db: dict[str, Any], tatoeba: dict[int, dict[str, Any]]) -> str | None:
    loc = re.sub(r"\s+\[\d+:\d+\]$", "", locator.strip())
    if ":" not in loc:
        return None
    table, raw_id = loc.split(":", 1)
    if table == "ulif_idioms":
        item = idioms_db.get("idioms", {}).get(raw_id)
        return json.dumps(item, ensure_ascii=False) if item else None
    if table == "tatoeba":
        return tatoeba[int(raw_id)]["text"] if int(raw_id) in tatoeba else None
    if table == "movaua_usage_pairs" and movaua:
        row = movaua.execute("SELECT questioned_form, recommended_form, reasoning, source_title FROM movaua_usage_pairs WHERE id=?", (int(raw_id),)).fetchone()
        return " ".join(x for x in row if x) if row else None
    if table == "movne_word_pairs" and movne:
        row = movne.execute("SELECT questioned_form, verdict_form, reasoning FROM movne_word_pairs WHERE id=?", (int(raw_id),)).fetchone()
        return " ".join(x for x in row if x) if row else None
    sql_map = {
        "pravopys_paragraphs": ("SELECT text_normalized FROM pravopys_paragraphs WHERE number=?", str),
        "sum20_articles": ("SELECT article_text FROM sum20_articles WHERE id=?", int),
        "sum20_mirror_articles": ("SELECT article_text FROM sum20_mirror_articles WHERE id=?", int),
        "slovnyk_me_entries": ("SELECT text FROM slovnyk_me_entries WHERE id=?", int),
        "ulif_dictua_sections": ("SELECT payload_json FROM ulif_dictua_sections WHERE id=?", int),
        "ulif_dictua_entries": ("SELECT canonical_headword || ' ' || grammatical_label || ' ' || COALESCE(sense_gloss,'') FROM ulif_dictua_entries WHERE id=?", int),
        "esum_etymology_meta": ("SELECT lemma || ' ' || etymology_text FROM esum_etymology_meta WHERE id=?", int),
        "textbooks": ("SELECT text FROM textbooks WHERE id=?", int),
        "textbook_sections": ("SELECT full_text FROM textbook_sections WHERE section_id=?", str),
        "literary_texts": ("SELECT text FROM literary_texts WHERE id=?", int),
    }
    spec = sql_map.get(table)
    if not spec:
        return None
    chunks = []
    for part_id in raw_id.split("+"):
        row = con.execute(spec[0], (spec[1](part_id),)).fetchone()
        if not row:
            return None
        chunks.append(re.sub(r"<[^>]+>", " ", json.dumps(json.loads(row[0]), ensure_ascii=False)) if table == "ulif_dictua_sections" else row[0])
    return " ".join(chunks)


def verify_forms_and_stresses(cards_data: dict[str, Any], sources_con: Any, vesum_con: Any) -> dict[str, Any]:
    """AC-01: compare every form and every stress against ULIF and VESUM."""
    buty = {r[0] for r in sources_con.execute("SELECT form_stressed FROM ulif_forms WHERE entry_id=?", (BUTY_ULIF_ID,))} | {"був"}
    compared, different = 0, []

    def check(cid: str, slot: str, item: dict[str, Any]) -> None:
        nonlocal compared
        compared += 1
        pf, st = item["plain"], item.get("stressed") or item["plain"]
        if item.get("origin") == "synthesized":
            for tok in st.split():
                bare = plain(tok)
                if bare in {"б", "би", "хай", "нехай", "(не)хай"} or tok in buty:
                    continue
                if ACUTE in tok and not sources_con.execute("SELECT 1 FROM ulif_forms WHERE form_stressed=? LIMIT 1", (tok,)).fetchone():
                    different.append({"card": cid, "slot": slot, "form": st, "reason": f"synth_stress_missing:{tok}"})
                if not vesum_con.execute("SELECT 1 FROM forms_all WHERE word_form=? LIMIT 1", (bare,)).fetchone():
                    different.append({"card": cid, "slot": slot, "form": st, "reason": f"synth_form_missing:{bare}"})
            return
        v_id = item.get("vesum_form_id")
        v_ok = vesum_con.execute("SELECT word_form FROM forms_all WHERE id=?", (int(v_id),)).fetchone() if v_id is not None else vesum_con.execute("SELECT word_form FROM forms_all WHERE word_form=? LIMIT 1", (pf,)).fetchone()
        if not v_ok or v_ok[0] != pf:
            different.append({"card": cid, "slot": slot, "form": pf, "reason": f"vesum_mismatch:{v_id}"})
        u_ids = item.get("ulif_form_ids") or []
        if ACUTE in st:
            if u_ids:
                u_forms = [r[0] for r in sources_con.execute(f"SELECT form_stressed FROM ulif_forms WHERE id IN ({','.join('?' * len(u_ids))})", [int(x) for x in u_ids])]
                if st not in u_forms and not any(plain(u) == pf and ACUTE in u for u in u_forms):
                    different.append({"card": cid, "slot": slot, "form": st, "reason": f"ulif_stress_mismatch:{u_ids}"})
            elif not sources_con.execute("SELECT 1 FROM ulif_forms WHERE form_unstressed=? AND form_stressed=? LIMIT 1", (pf, st)).fetchone():
                different.append({"card": cid, "slot": slot, "form": st, "reason": "ulif_stress_unattested"})

    for card in cards_data["cards"]:
        cid = card["id"]
        for k in ("headword_forms", "comparison", "variants", "extra_verified_forms"):
            for item in card.get(k, []):
                check(cid, k, item)
        for tbl in card.get("tables", []):
            for row in tbl.get("rows", []):
                for cell in row.get("cells", []):
                    for f in cell.get("forms", []):
                        check(cid, f"{tbl.get('caption', '')}:{row.get('label', '')}", f)
    return {"compared": compared, "different": len(different), "errors": different}


def verify_texts(cards_data: dict[str, Any], sources_con: Any, movaua: Any, movne: Any, idioms_db: dict[str, Any], tatoeba: dict[int, dict[str, Any]], built_path: Path | None = BUILT_CARDS_DEFAULT) -> dict[str, Any]:
    """AC-02: prove every text stands verbatim in its source AND all article qualifiers are preserved."""
    checked, checked_esum_scan, missing, cache = 0, 0, [], {}

    def check_q(cid: str, kind: str, text: str, loc: str, scan_url: str = "") -> None:
        nonlocal checked, checked_esum_scan
        checked += 1
        if loc.startswith("esum_scan:"):
            if re.fullmatch(r"esum_scan:[1-6]:\d+(?:-\d+)?", loc) and scan_url.startswith("https://archive.org/download/etslukrmov"):
                checked_esum_scan += 1
                return
            missing.append({"card": cid, "kind": kind, "locator": loc, "text": text[:100]})
            return
        if loc not in cache:
            cache[loc] = _fetch_source_text(loc, sources_con, movaua, movne, idioms_db, tatoeba)
        src_val = cache[loc]
        if not src_val or not _text_in_source(text, src_val):
            missing.append({"card": cid, "kind": kind, "locator": loc, "text": text[:100]})

    for c in cards_data["cards"]:
        cid = c["id"]
        for hm in c.get("head_meanings", []):
            check_q(cid, "head_meaning", hm["text"], hm["source_locator"])
        if c.get("comparison_note"):
            cn = c["comparison_note"]
            check_q(cid, "comparison_note", cn["text"], cn["source_locator"])
        for gp in c.get("government_patterns", []):
            if gp.get("example"):
                check_q(cid, "government_example", gp["example"], gp["source_locator"])
        for s in c.get("senses", []):
            check_q(cid, f"sense:{s['number']}", s["definition"], s["source_locator"])
            for xr in (s.get("cross_reference") or {}).get("meanings", []):
                check_q(cid, f"xref:{s['number']}:{xr['target']}:{xr['sense_number']}", xr["definition"], xr["definition_locator"])
            for ex in s.get("examples", []):
                if MERGED_QUOTE_RE.search(ex["text"]):
                    missing.append({"card": cid, "kind": f"merged_quote:{s['number']}", "locator": ex["source_locator"], "text": ex["text"][:100]})
                check_q(cid, f"example:{s['number']}", ex["text"], ex["source_locator"])
        for idm in c.get("extra_idioms", []):
            check_q(cid, "idiom", idm["phrase"], idm["source_locator"])
            if idm.get("meaning"):
                check_q(cid, "idiom_meaning", idm["meaning"], idm.get("meaning_locator") or idm["source_locator"])
        for prv in c.get("proverbs", []):
            check_q(cid, "proverb", prv["text"], prv["source_locator"])
        for nk in ("invariable_notes", "orthoepy_notes", "usage_notes", "etymology", "paronyms"):
            for n in c.get(nk) or []:
                if n.get("text"):
                    check_q(cid, nk, n["text"], n["source_locator"], n.get("scan_url", ""))
                if n.get("example"):
                    check_q(cid, f"{nk}_example", n["example"], n["example_source_locator"])

    q_in, q_on = 0, 0
    if built_path and built_path.exists():
        built = {json.loads(ln)["headword"]: json.loads(ln) for ln in built_path.read_text(encoding="utf-8").splitlines() if ln.strip()}
        for c in cards_data["cards"]:
            bc = built.get(c["headword_forms"][0]["plain"])
            if not bc:
                continue
            by_sid = {s["sense_id"]: s for s in c.get("senses", [])}
            for bs in bc.get("senses", []):
                if (bs.get("qualifier") or "").strip() or bs.get("singular_only") or bs.get("plural_only"):
                    q_in += 1
                    if by_sid.get(bs["sense_id"], {}).get("marks"):
                        q_on += 1
                    else:
                        missing.append({"card": c["id"], "kind": f"missing_qualifier:{bs['sense_id']}", "locator": bs.get("qualifier_locator", ""), "text": bs.get("qualifier", "")})
    return {"checked": checked, "checked_db": checked - checked_esum_scan, "checked_esum_scan": checked_esum_scan, "different": len(missing), "qualifiers_in_input": q_in, "qualifiers_on_page": q_on, "errors": missing}


def verify_completeness_and_labels(cards_data: dict[str, Any], labels_path: Path, open_path: Path, html_text: str | None = None) -> dict[str, Any]:
    """AC-03 & AC-04 (+ AC-05 HTML checks)."""
    errors, cards = [], cards_data["cards"]
    if len(cards) != 10:
        errors.append(f"expected_10_cards:{len(cards)}")
    if set(c["pos"] for c in cards) != set(TEN_POS) or len(cards) != 10:
        errors.append("pos_mismatch")
    open_rows: dict[tuple[str, str], dict[str, str]] = {}
    with open_path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            key = (row["card_id"], row["field"])
            if not row.get("reason") or not row.get("places_searched"):
                errors.append(f"open_tsv_incomplete:{key}")
            open_rows[key] = row
    matrix = []
    for c in cards:
        comp = c.get("completeness", {})
        row_out = {"card_id": c["id"], "word": c["display_headword"], "pos": c["pos"]}
        for f in ALL_FIELDS:
            st = comp.get(f)
            if st not in ("value", "does_not_apply", "open"):
                errors.append(f"completeness_invalid:{c['id']}:{f}:{st}")
            if st == "open" and (c["id"], f) not in open_rows:
                errors.append(f"open_missing_from_tsv:{c['id']}:{f}")
            if st != "open" and (c["id"], f) in open_rows:
                errors.append(f"open_tsv_stale:{c['id']}:{f}")
            row_out[f] = str(st)
        matrix.append(row_out)
    labels: list[str] = []
    with labels_path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            lbl = row["label"].strip()
            if lbl in labels:
                errors.append(f"duplicate_label:{lbl}")
            if not row.get("source", "").strip():
                errors.append(f"label_missing_source:{lbl}")
            labels.append(lbl)
    html_checks: dict[str, Any] = {}
    if html_text is not None:
        size_bytes = len(html_text.encode("utf-8"))
        vis = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_text, flags=re.S | re.I))
        ext = re.findall(r"""(?:src|href)=["']https?://""", html_text, re.I)
        det = re.findall(r"<details\b", html_text, re.I)
        cefr, exc, en, intr = CEFR_RE.findall(vis), EXCEPTION_RE.findall(vis), ENGLISH_UI_RE.findall(vis), INTERNAL_RE.findall(vis)
        mono = sorted({m.group(0) for m in WORD_RE.finditer(vis) if ACUTE in m.group(0) and sum(ch in VOWELS for ch in m.group(0)) <= 1})
        for cond, tag in (
            (size_bytes > 6 * 1024 * 1024, f"html_too_large:{size_bytes}"),
            (bool(ext), f"html_not_offline:{len(ext)}"),
            (bool(det), f"html_has_folded_details:{len(det)}"),
            (bool(cefr), f"html_has_cefr:{cefr[:5]}"),
            (bool(exc), f"html_has_exception_word:{exc[:5]}"),
            (bool(en), f"html_has_english:{en[:10]}"),
            (bool(intr), f"html_has_internal_jargon:{intr[:5]}"),
            (bool(mono), f"html_has_monosyllable_stress:{mono[:10]}"),
        ):
            if cond:
                errors.append(tag)
        html_checks = {"size_bytes": size_bytes, "external_refs": len(ext), "details_tags": len(det), "cefr_hits": cefr, "exception_hits": exc, "english_hits": en, "internal_hits": intr, "monosyllable_stress_hits": mono}
    return {"errors": errors, "matrix": matrix, "label_count": len(labels), "open_count": len(open_rows), "html": html_checks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Collect and verify the ten model word cards.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("collect")
    pc.add_argument("--out", type=Path, required=True)
    pc.add_argument("--built", type=Path, default=BUILT_CARDS_DEFAULT)
    pv = sub.add_parser("verify")
    for flag, default in (("--cards", DEFAULT_CARDS), ("--labels", DEFAULT_LABELS), ("--open", DEFAULT_OPEN), ("--html", None)):
        pv.add_argument(flag, type=Path, default=default)
    pv.add_argument("--skip-stores", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "collect":
        print(json.dumps({"collected": len(collect_all(args.out, args.built)["lemmas"]), "out": str(args.out)}, ensure_ascii=False))
        return 0
    cards_data = json.loads(args.cards.read_text(encoding="utf-8"))
    report: dict[str, Any] = {"ac03_04_05": verify_completeness_and_labels(cards_data, args.labels, args.open, args.html.read_text(encoding="utf-8") if args.html else None)}
    if not args.skip_stores:
        idioms_db = json.loads(ULIF_IDIOMS_PATH.read_text(encoding="utf-8")) if ULIF_IDIOMS_PATH.exists() else {}
        movaua, movne = _ro_connect(PRIMARY_DATA / "movaua.db"), _ro_connect(PRIMARY_DATA / "movne_pytannya.db")
        with ExitStack() as stack:
            r = SourceReaders(PRIMARY_DATA.parent if PRIMARY_DATA.exists() else ROOT, stack)
            report["ac01"], report["ac02"] = verify_forms_and_stresses(cards_data, r.sources, r.vesum), verify_texts(cards_data, r.sources, movaua, movne, idioms_db, r.tatoeba)
        for c in (movaua, movne):
            if c:
                c.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if (report["ac03_04_05"]["errors"] or report.get("ac01", {}).get("different", 0) or report.get("ac02", {}).get("different", 0)) else 0


if __name__ == "__main__":
    sys.exit(main())
