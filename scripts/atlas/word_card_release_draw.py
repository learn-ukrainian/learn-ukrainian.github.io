"""Deterministic pre-registration draw for Release 1 (8,000 word cards, #14568).

Reads read-only source stores before compilation or inspection (no Russian-language
source, never SUM-11) and writes row-order-invariant ``words.jsonl`` and ``draw.json``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import lzma
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from contextlib import ExitStack
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Literal

from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

from scripts.atlas.a1_v9.sources import ANNA_SOURCE, parse_anna_header

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DRAW_SCHEMA = "release-1-draw.v1"
DRAW_SEED, READ_SEED, EVAL_SEED = 14568, 1456801, 1456802
READING_PER_GROUP, EVAL_SHARE = 60, 0.20
_MASK256, _ACUTE = (1 << 256) - 1, "\u0301"

GROUP_ORDER: tuple[str, ...] = (
    "a1", "russian_interference", "stress_variation", "historical",
    "homonyms", "aspect", "ambiguous_forms", "complex_meanings", "general_vocabulary",
)
GROUP_QUOTAS: dict[str, int] = {
    "a1": 1515, "russian_interference": 800, "stress_variation": 600, "historical": 400,
    "homonyms": 900, "aspect": 1000, "ambiguous_forms": 700, "complex_meanings": 1000,
    "general_vocabulary": 1085,
}
STRATA_QUOTAS: dict[str, dict[str, int]] = {
    "a1": {"word": 1268, "phrase": 190, "name": 57},
    "russian_interference": {
        "candidate_editorial_use": 5, "candidate_uagec_bad_word": 62,
        "candidate_uagec_repeated_use": 51, "candidate_vesum_bad_adjp": 282,
        "control_matched_editorial_use": 5, "control_matched_uagec_bad_word": 62,
        "control_matched_uagec_repeated_use": 51, "control_matched_vesum_bad_adjp": 282,
    },
    "stress_variation": {
        "vesum_declared_doublet": 50, "ulif_lemma_doublet": 200,
        "ulif_inflected_doublet": 100, "competing_stress_entries": 250,
    },
    "historical": {
        "historical_ist": 100, "arch_modern_overlap": 80, "obsolete_grinchenko_1907": 80,
        "obsolete_dict_zast": 70, "vesum_arch": 70,
    },
    "homonyms": {
        "cross_pos_hub": 220, "same_pos_diff_paradigm_diff_stress": 160,
        "same_pos_diff_paradigm_same_stress": 180, "same_paradigm_diff_stress_ulif": 160,
        "same_paradigm_same_stress_ulif": 180,
    },
    "aspect": {
        "paired_1to1": 320, "reciprocal_reflexive_pair": 180, "one_to_many": 140,
        "disputed_link": 160, "biaspectual": 100, "missing_partner": 100,
    },
    "ambiguous_forms": {
        "lemma_collision_3plus": 150, "lemma_collision_2": 200,
        "inflected_shared_3plus": 150, "inflected_shared_2": 200,
    },
    "complex_meanings": {
        "repeated_definitions": 6, "polysemy_8plus": 174, "conflicting_inventories": 200,
        "polysemy_4to7": 220, "submeanings": 220, "thin_or_xref": 180,
    },
    "general_vocabulary": {
        **{f"{p}_{b}": q for p, q in (("noun", 90), ("verb", 55), ("adj", 60), ("adv", 35))
           for b in ("high_freq", "mid_freq", "rare", "missing_freq")},
        "other_high_freq": 32, "other_mid_freq": 31, "other_rare": 31, "other_missing_freq": 31,
    },
}

_RU_EVIDENCE_RE = re.compile(r"російськ|рос\.|кальк|суржик|русизм", re.I)
_STRICT_ED_PAREN_RE = re.compile(r"\(\s*(?:непр\.|неправильно)\s*:?\s*([^)]{1,90})\)", re.I)
_STRICT_ED_USE_RE = re.compile(
    r"(?:неправильн\w+|помилков\w+)\s+(?:використання|вживання|уживання)\s+"
    r"(?:дієслова|іменника|прикметника|прислівника|слова)?\s*([^\n.]{0,80})",
    re.I,
)
_STRICT_ED_SAY_RE = re.compile(r"неправильно\s*(?:кажуть|пишуть|вживати|уживати|говорити|:)\s*([^\n.;)]{0,90})", re.I)
_STRICT_ED_SENSE_RE = re.compile(r"мало\s+властивим\s+йому\s+значенням|вислів\s+неправильний", re.I)
_CYR_TOK_RE = re.compile(r"^[а-яіїєґ'-]+$")
_DOK_RE = re.compile(r"(?:^|[.;\n])\s*[Дд]ок\.\s+до\s+([А-ЯІЇЄҐа-яіїєґ'ʼ’`\u0301-]+)")
_PAIRED_RE = re.compile(r"недок\.,\s+([А-ЯІЇЄҐа-яіїєґ'ʼ’`\u0301-]+)[^.;\n]{0,40}\bдок\.")
_ONLY_ASP_RE = re.compile(r"\b(?:тільки|лише)\s+(?:недок|док)\.", re.I)
_VTS_SENSE_RE = re.compile(r"(?:^|\s)\d+\s*》")
_VTS_HOM_RE = re.compile(r"(?:^|\s)[IVX]+\s+")


class DrawVerificationError(ValueError):
    """Raised when a frozen release draw fails integrity or provenance checks."""


@dataclass(frozen=True)
class StorePaths:
    a1_words: Path
    vesum_db: Path
    sources_db: Path
    grac_db: Path
    ubertext_xz: Path
    a1_commit: str | None = None
    a1_git_path: str | None = None
    git_root: Path | None = None


class _MultisetHash:
    """Row-order-invariant streaming 256-bit multiset digest."""

    def __init__(self) -> None:
        self.acc = self.count = 0

    def add(self, text: str) -> None:
        self.acc = (self.acc + int.from_bytes(hashlib.blake2b(text.encode(), digest_size=32).digest(), "big")) & _MASK256
        self.count += 1

    def hexdigest(self) -> str:
        return hashlib.sha256(f"{self.count}:{self.acc:064x}".encode()).hexdigest()


def _fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).replace(_ACUTE, "").replace("`", "").replace("’", "'").replace("ʼ", "'").strip().lower()


_NON_HEADWORD_TAGS: tuple[str, ...] = ("advp", "compc", "comps")


def _has_tag(tags: set[str], marker: str) -> bool:
    needle = f":{marker}:"
    return any(needle in f":{t}:" for t in tags)


def _ulif_pos_from_label(gl: str) -> str | None:
    if "дієприслівник" in gl:
        return "advp"
    if "дієприкметник" in gl or "прикметник" in gl:
        return "adj"
    if "прислівник" in gl or "присудкове слово" in gl:
        return "adv"
    return None


def _rank_key(seed: int, *parts: str) -> str:
    return hashlib.sha256(f"{seed}:".encode() + ":".join(parts).encode()).hexdigest()


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _opt_hash(text: str | None) -> str | None:
    return None if text is None else hashlib.blake2b(text.encode(), digest_size=16).hexdigest()


def _stem_re(word: str) -> re.Pattern[str]:
    stem = re.escape(word[: max(4, len(word) - 2)] if len(word) >= 5 else word)
    return re.compile(rf"(?<![а-яіїєґ]){stem}[а-яіїєґ'ʼ’]*", re.I)


def _classify_editorial(nw: str, is_ru: int, text: str) -> tuple[str, str]:
    """Return ('rejects_use', passage), ('recommended', ''), ('ambiguous', ''), or ('none', '')."""
    t = text.strip()
    if not (is_ru == 1 or _RU_EVIDENCE_RE.search(t)):
        return "none", ""
    body = t[len(nw) :].strip() if t.lower().startswith(nw.lower()) else t
    w_re = _stem_re(_fold(nw))
    other_rejected = False
    for m in _STRICT_ED_PAREN_RE.finditer(body):
        if w_re.search(m.group(1)):
            return "rejects_use", re.sub(r"\s+", " ", m.group(0)).strip()[:140]
        other_rejected = True
    for pat in (_STRICT_ED_USE_RE, _STRICT_ED_SAY_RE):
        for m in pat.finditer(body):
            if w_re.search(m.group(1)):
                return "rejects_use", re.sub(r"\s+", " ", m.group(0)).strip()[:140]
    if _STRICT_ED_SENSE_RE.search(body):
        for sent in re.split(r"(?<=[.!?])\s+|\n+", body):
            if _STRICT_ED_SENSE_RE.search(sent):
                return "rejects_use", re.sub(r"\s+", " ", sent).strip()[:140]
    return ("recommended", "") if other_rejected else ("ambiguous", "")


def _freq_band(lf: str, grac: dict[str, int], uber: dict[str, int]) -> str:
    gf, uf = grac.get(lf, 0), uber.get(lf, 0)
    if gf >= 10_000 or uf >= 50_000:
        return "high_freq"
    if gf > 0 or uf >= 500:
        return "mid_freq"
    return "rare" if uf > 0 else "missing_freq"


def _resolve_sqlite_store(name: Literal["sources", "vesum"], store_root: Path) -> Path:
    binding = resolve_store(name, store_root)
    if isinstance(binding, StoreRefusal):
        raise DrawVerificationError(f"{name}_store_unavailable:{binding.reason}")
    return binding.path


def resolve_default_stores(root: Path = PROJECT_ROOT) -> StorePaths:
    store_root = root
    if isinstance(resolve_store("vesum", store_root), StoreRefusal):
        common = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "--git-common-dir"], text=True, timeout=30
        ).strip()
        store_root = (Path(common) if Path(common).is_absolute() else (root / common).resolve()).parent
    vesum_db = _resolve_sqlite_store("vesum", store_root)
    sources_db = _resolve_sqlite_store("sources", store_root)
    data_dir = vesum_db.parent
    a1_rel = "registry/atlas/a1-v9/words.json"
    a1_commit = subprocess.check_output(
        ["git", "-C", str(root), "log", "-n", "1", "--format=%H", "--", a1_rel], text=True, timeout=30
    ).strip() or None
    return StorePaths(
        a1_words=root / a1_rel,
        vesum_db=vesum_db,
        sources_db=sources_db,
        grac_db=data_dir / "grac_frequency.db",
        ubertext_xz=data_dir / "ubertext-freq/ubertext_freq.csv.xz",
        a1_commit=a1_commit,
        a1_git_path=a1_rel if a1_commit else None,
        git_root=root if a1_commit else None,
    )


def _pack_units(
    units: list[tuple[str, list[int]]], quota: int, seed: int, group: str, stratum: str,
    claimed: set[int], min_unit_size: int = 1,
) -> list[int]:
    ordered = sorted(units, key=lambda item: (_rank_key(seed, group, stratum, item[0]), item[0]))
    picked: list[int] = []
    for _uid, members in ordered:
        rem, k = quota - len(picked), len(members)
        if rem <= 0:
            break
        if k > rem or any(m in claimed for m in members):
            continue
        if min_unit_size > 1 and rem - k != 0 and rem - k < min_unit_size:
            continue
        picked.extend(members)
        claimed.update(members)
    return picked


def _read_a1_bytes(stores: StorePaths) -> bytes:
    if stores.a1_commit and stores.a1_git_path:
        repo = stores.git_root or PROJECT_ROOT
        try:
            return subprocess.check_output(
                ["git", "-C", str(repo), "show", f"{stores.a1_commit}:{stores.a1_git_path}"],
                timeout=30,
            )
        except subprocess.CalledProcessError as exc:
            raise DrawVerificationError("a1_commit_unreadable") from exc
    return stores.a1_words.read_bytes()


def _load_stores(stores: StorePaths) -> dict[str, Any]:
    a1_raw = _read_a1_bytes(stores)
    a1_obj = json.loads(a1_raw.decode())
    if not isinstance(a1_obj, dict) or not isinstance(a1_obj.get("rows"), list):
        raise DrawVerificationError("invalid_a1_words_shape")
    a1_rows: list[dict[str, Any]] = a1_obj["rows"]
    a1_eids = {int(r["entry"]) for r in a1_rows if r.get("entry") is not None}
    h_vesum, h_sources, h_grac, h_uber = _MultisetHash(), _MultisetHash(), _MultisetHash(), _MultisetHash()
    entries: dict[int, list[Any]] = {}
    form_to_eids: dict[str, set[int]] = defaultdict(set)

    with ExitStack() as stack:
        vcon = stack.enter_context(open_readonly(stores.vesum_db))
        scon = stack.enter_context(open_readonly(stores.sources_db))
        gcon = stack.enter_context(open_readonly(stores.grac_db))

        for eid, wf, wff, lem, lf, pos, tags, comment in vcon.execute(
            "SELECT entry_id, word_form, word_form_folded, lemma, lemma_folded, pos, tags, source_comment FROM forms_all"
        ):
            h_vesum.add(_canonical_json([eid, wf, wff, lem, lf, pos, tags, comment]))
            c = comment or ""
            if wf == lem:
                prev = entries.get(eid)
                if prev is None:
                    entries[eid] = [unicodedata.normalize("NFC", lem), lf, pos, {tags}, {c} if c else set()]
                else:
                    prev[3].add(tags)
                    if c:
                        prev[4].add(c)
            form_to_eids[wff].add(eid)

        grac: dict[str, int] = {}
        for word, frq in gcon.execute("SELECT str, frq FROM items WHERE attr='lemma'"):
            h_grac.add(_canonical_json([word, frq]))
            lf = _fold(word)
            grac[lf] = max(grac.get(lf, 0), int(frq))

        ulif_by_q: dict[str, list[tuple[int, str, str]]] = defaultdict(list)
        biasp_lemmas: set[str] = set()
        for uid, nq, hw, gl in scon.execute(
            "SELECT id, normalized_query, canonical_headword, grammatical_label "
            "FROM ulif_dictua_entries WHERE status='ok' AND homonym_checked=1"
        ):
            h_sources.add(_canonical_json(["ue", uid, nq, hw, gl]))
            hw_s, gl_s = hw or "", gl or ""
            if gl_s in ("прізвище", "власна назва") or (hw_s and hw_s[0].isupper()):
                continue
            q = _fold(nq)
            ulif_by_q[q].append((int(uid), unicodedata.normalize("NFC", hw_s), gl_s))
            if gl_s == "дієслово недоконаного і доконаного виду":
                biasp_lemmas.add(q)
        for ul in ulif_by_q.values():
            ul.sort()

        # Outside A1, VESUM advp/compc/comps form lemmas require a matching ULIF headword + word class.
        excluded_form_eids: set[int] = set()
        excluded_form_by_tag: dict[str, int] = {t: 0 for t in _NON_HEADWORD_TAGS}
        std_eids, std_lemmas, bad_adjp_eids, arch_eids, vesum_doublet_eids = set(), set(), set(), set(), set()
        nonprop_by_lf: dict[str, list[int]] = defaultdict(list)
        for eid, (_lem, lf, pos, tset, comments) in entries.items():
            if _has_tag(tset, "prop"):
                continue
            if eid not in a1_eids:
                hit = [t for t in _NON_HEADWORD_TAGS if _has_tag(tset, t)]
                if hit and not any(_ulif_pos_from_label(gl) == pos for _, _, gl in ulif_by_q.get(lf, ())):
                    excluded_form_eids.add(eid)
                    for t in hit:
                        excluded_form_by_tag[t] += 1
                    continue
            nonprop_by_lf[lf].append(eid)
            if _has_tag(tset, "adjp") and _has_tag(tset, "actv") and _has_tag(tset, "bad"):
                bad_adjp_eids.add(eid)
            if _has_tag(tset, "bad") or _has_tag(tset, "obsc") or _has_tag(tset, "subst"):
                continue
            std_eids.add(eid)
            std_lemmas.add(lf)
            if _has_tag(tset, "arch"):
                arch_eids.add(eid)
            if any(_ACUTE in c and ";" in c and sum(_ACUTE in p for p in c.split(";")) >= 2 for c in sorted(comments)):
                vesum_doublet_eids.add(eid)
        for v_list in nonprop_by_lf.values():
            v_list.sort()
        std_form_to_eids = {wff: f for wff, eids in form_to_eids.items() if len(f := eids & std_eids) >= 2}

        ulif_dual_lemma: dict[str, str] = {}
        ulif_dual_infl: dict[str, str] = {}
        for fid, nq, fs, is_lem, gl in scon.execute(
            "SELECT f.id, e.normalized_query, f.form_stressed, f.is_lemma, e.grammatical_label "
            "FROM ulif_forms f JOIN ulif_dictua_entries e ON e.id = f.entry_id "
            "WHERE e.status='ok' AND e.homonym_checked=1 AND f.dual_stress_flag=1"
        ):
            h_sources.add(_canonical_json(["uf", fid, nq, fs, is_lem, gl]))
            if gl in ("прізвище", "власна назва") or "-" in nq or " " in nq:
                continue
            q, fs_n = _fold(nq), unicodedata.normalize("NFC", fs or "")
            tgt = ulif_dual_lemma if is_lem == 1 else ulif_dual_infl
            if q not in tgt or fs_n < tgt[q]:
                tgt[q] = fs_n

        editorial_ev: dict[str, tuple[str, int, str]] = {}
        ed_recommended: set[str] = set()
        ed_ambiguous: set[str] = set()
        vts_hist_ist: dict[str, int] = {}
        vts_hist_zast: dict[str, int] = {}
        vts_senses: dict[str, tuple[int, int]] = {}
        vts_asp_edges: dict[str, set[str]] = defaultdict(set)
        only_asp_lemmas: set[str] = set()
        dict_verbs: set[str] = set()
        verb_lemmas = {entries[e][1] for e in std_eids if entries[e][2] == "verb"}

        def _scan_asp(lf: str, head: str, edge_map: dict[str, set[str]]) -> None:
            if lf not in verb_lemmas:
                return
            dict_verbs.add(lf)
            if _ONLY_ASP_RE.search(head):
                only_asp_lemmas.add(lf)
            for pat in (_DOK_RE, _PAIRED_RE):
                for m in pat.finditer(head):
                    t_lem = _fold(m.group(1))
                    if t_lem in verb_lemmas and t_lem != lf:
                        edge_map[lf].add(t_lem)
                        edge_map[t_lem].add(lf)

        for rid, slug, nw, is_ru, txt in scon.execute(
            "SELECT id, dictionary_slug, normalized_word, is_russianism, text FROM slovnyk_me_entries "
            "WHERE use_role='reference' AND sovietization_risk=0 "
            "AND dictionary_slug IN ('vts', 'davydov', 'linguistic_norm', 'khreshchatyk')"
        ):
            h_sources.add(_canonical_json(["sm", rid, slug, nw, is_ru, _opt_hash(txt)]))
            t = txt or ""
            lf = _fold(nw)
            if slug == "vts":
                head = t[:400]
                if "іст." in head and (lf not in vts_hist_ist or rid < vts_hist_ist[lf]):
                    vts_hist_ist[lf] = int(rid)
                if "заст." in head and (lf not in vts_hist_zast or rid < vts_hist_zast[lf]):
                    vts_hist_zast[lf] = int(rid)
                pair = (len(_VTS_SENSE_RE.findall(t)) or (1 if t else 0), max(1, len(_VTS_HOM_RE.findall(t[:200]))))
                if lf not in vts_senses or pair > vts_senses[lf]:
                    vts_senses[lf] = pair
                _scan_asp(lf, head, vts_asp_edges)
            else:
                verdict, passage = _classify_editorial(nw, int(is_ru), t)
                if verdict == "rejects_use":
                    cand = (slug, int(rid), passage)
                    if lf not in editorial_ev or cand < editorial_ev[lf]:
                        editorial_ev[lf] = cand
                elif verdict == "recommended":
                    ed_recommended.add(lf)
                elif verdict == "ambiguous":
                    ed_ambiguous.add(lf)

        s20_hist_ist: dict[str, str] = {}
        s20_hist_zast: dict[str, str] = {}
        s20_asp_edges: dict[str, set[str]] = defaultdict(set)
        s20_meta: dict[str, tuple[int, bool, bool, bool, int, str]] = {}

        def _ingest_s20(tag: str, rid: Any, key: str, txt: str, sj: str | None) -> None:
            lf, tag_id = _fold(key), f"{tag}:{rid}"
            if "іст." in txt[:400] and (lf not in s20_hist_ist or tag_id < s20_hist_ist[lf]):
                s20_hist_ist[lf] = tag_id
            if ("заст." in txt[:400] or "застар." in txt[:400]) and (lf not in s20_hist_zast or tag_id < s20_hist_zast[lf]):
                s20_hist_zast[lf] = tag_id
            _scan_asp(lf, txt[:600], s20_asp_edges)
            if sj:
                d = json.loads(sj)
                if not isinstance(d, dict):
                    raise DrawVerificationError("invalid_senses_json")
                senses = d.get("senses") or []
                if not isinstance(senses, list):
                    raise DrawVerificationError("invalid_senses_json")
                defs = [re.sub(r"\s+", " ", (x.get("definition") or "").strip()) for x in senses if isinstance(x, dict) and (x.get("definition") or "").strip()]
                row_meta = (len(senses), len(defs) != len(set(defs)), "//" in txt,
                            len(txt.strip()) < 160 or bool(d.get("cross_reference_target")), len(txt.strip()), tag_id)
                if lf not in s20_meta or tag_id < s20_meta[lf][5]:
                    s20_meta[lf] = row_meta

        for wid, key, txt in scon.execute(
            "SELECT wordid, normalized_lookup_key, article_text FROM sum20_articles WHERE COALESCE(quarantine_reason, '') = ''"
        ):
            h_sources.add(_canonical_json(["s20", wid, key, _opt_hash(txt)]))
            _ingest_s20("sum20", wid, key, txt or "", None)
        for rid, key, txt, sj in scon.execute("SELECT id, normalized_lookup_key, article_text, senses_json FROM sum20_mirror_articles"):
            h_sources.add(_canonical_json(["s20m", rid, key, _opt_hash(txt), _opt_hash(sj)]))
            _ingest_s20("s20m", rid, key, txt or "", sj)

        grinchenko: dict[str, int] = {}
        for gid, w in scon.execute("SELECT id, word FROM grinchenko"):
            h_sources.add(_canonical_json(["gr", gid, w]))
            lf = _fold(w)
            if lf not in grinchenko or int(gid) < grinchenko[lf]:
                grinchenko[lf] = int(gid)

        uagec_bad_raw: dict[int, list[tuple[str, str, int, str | None, str]]] = defaultdict(list)
        uagec_std_raw: dict[int, list[tuple[str, str, int, str | None, str]]] = defaultdict(list)
        uagec_ambig_std_raw: dict[str, list[tuple[str, str, int, str | None, str]]] = defaultdict(list)
        ambiguous_entry_spellings: set[str] = set()
        for uid, err, corr, slang, doc_id in scon.execute(
            "SELECT id, error, correct, source_lang, doc_id FROM ua_gec_errors WHERE error_type='F/Calque'"
        ):
            h_sources.add(_canonical_json(["ug", uid, err, corr, slang, doc_id]))
            e_s, c_s, d_s = (err or "").strip(), (corr or "").strip(), str(doc_id or "")
            ef = _fold(e_s)
            if not c_s or not _CYR_TOK_RE.fullmatch(ef):
                continue
            cand_eids = [e for e in form_to_eids.get(ef, set()) if not _has_tag(entries[e][3], "prop")]
            if len(cand_eids) > 1:
                if slang == "ru" and not any(e in a1_eids for e in cand_eids):
                    ambiguous_entry_spellings.add(ef)
                continue
            if len(cand_eids) != 1:
                continue
            eid = cand_eids[0]
            if eid in excluded_form_eids:
                continue
            ts = entries[eid][3]
            rec = (e_s, c_s, int(uid), slang, d_s)
            if _has_tag(ts, "bad") or _has_tag(ts, "subst"):
                uagec_bad_raw[eid].append(rec)
            elif not _has_tag(ts, "obsc"):
                lf_e = entries[eid][1]
                std_for_lf = [e for e in nonprop_by_lf.get(lf_e, []) if e in std_eids]
                if len(std_for_lf) == 1:
                    uagec_std_raw[eid].append(rec)
                elif len(std_for_lf) > 1 and eid not in a1_eids:
                    uagec_ambig_std_raw[lf_e].append(rec)

        def _pick_ru(recs: list[tuple[str, str, int, str | None, str]]) -> tuple[str, str, int, str | None, str]:
            return min(recs, key=lambda r: (0 if r[3] == "ru" else 1, r[0], r[1], r[2], r[3] or "", r[4]))

        # VESUM :bad/:subst + UA-GEC F/Calque (with >=1 raw source_lang='ru') are two independent witnesses (1+ doc);
        # standard VESUM entries (rejects_use) require >=2 distinct UA-GEC docs AND >=1 raw source_lang='ru'
        # AND exactly one standard VESUM entry for the spelling.
        uagec_bad_ev = {
            eid: _pick_ru(recs) for eid, recs in uagec_bad_raw.items() if any(r[3] == "ru" for r in recs)
        }
        uagec_rep_ev = {
            eid: (*_pick_ru(recs), len({r[4] for r in recs}))
            for eid, recs in uagec_std_raw.items()
            if len({r[4] for r in recs}) >= 2 and any(r[3] == "ru" for r in recs)
        }
        ed_excluded_set = ed_recommended | ed_ambiguous
        for lf_a, recs in uagec_ambig_std_raw.items():
            if lf_a not in ed_excluded_set and len({r[4] for r in recs}) >= 2 and any(r[3] == "ru" for r in recs):
                ambiguous_entry_spellings.add(lf_a)

        editorial_single: dict[str, tuple[int, str, int, str]] = {}
        for lf, (slug, rid, passage) in sorted(editorial_ev.items()):
            if lf in ed_excluded_set:
                continue
            eids_all = [e for e in nonprop_by_lf.get(lf, []) if not _has_tag(entries[e][3], "obsc")]
            std_for_lf = [e for e in eids_all if e in std_eids]
            bad_for_lf = [e for e in eids_all if _has_tag(entries[e][3], "bad") or _has_tag(entries[e][3], "subst")]
            if len(std_for_lf) == 1 and not bad_for_lf:
                editorial_single[lf] = (std_for_lf[0], slug, rid, passage)
            elif len(bad_for_lf) == 1 and not std_for_lf:
                editorial_single[lf] = (bad_for_lf[0], slug, rid, passage)
            elif eids_all and not any(e in a1_eids for e in eids_all):
                ambiguous_entry_spellings.add(lf)
        uagec_single_doc_count = sum(
            1 for eid, recs in uagec_std_raw.items() if eid not in a1_eids and len({r[4] for r in recs}) < 2
        )
        uagec_no_ru_count = sum(
            1 for eid, recs in uagec_bad_raw.items() if eid not in a1_eids and not any(r[3] == "ru" for r in recs)
        ) + sum(
            1 for eid, recs in uagec_std_raw.items()
            if eid not in a1_eids and len({r[4] for r in recs}) >= 2 and not any(r[3] == "ru" for r in recs)
        )

        anna_edges: dict[str, set[str]] = defaultdict(set)
        for num, txt in scon.execute("SELECT section_number, full_text FROM textbook_sections WHERE source_file=?", (ANNA_SOURCE,)):
            h_sources.add(_canonical_json(["an", num, _opt_hash(txt)]))
            parsed = parse_anna_header(int(num), txt)
            for imp in parsed["imperf"]:
                for pf in parsed["perf"]:
                    if imp in verb_lemmas and pf in verb_lemmas and imp != pf:
                        anna_edges[imp].add(pf)
                        anna_edges[pf].add(imp)

    uber: dict[str, int] = {}
    with lzma.open(stores.ubertext_xz, "rt", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        next(reader, None)
        for row in reader:
            if len(row) < 3:
                continue
            h_uber.add(_canonical_json([row[0], row[2]]))
            lem, cnt_s = row[0].lower(), row[2]
            if lem in std_lemmas and (cnt := int(cnt_s)) > uber.get(lem, 0):
                uber[lem] = cnt

    return {
        "a1_rows": a1_rows, "a1_eids": a1_eids, "entries": entries, "std_eids": std_eids,
        "bad_adjp_eids": bad_adjp_eids, "arch_eids": arch_eids, "vesum_doublet_eids": vesum_doublet_eids,
        "nonprop_by_lf": nonprop_by_lf, "std_form_to_eids": std_form_to_eids, "ulif_by_q": ulif_by_q,
        "biasp_lemmas": biasp_lemmas, "ulif_dual_lemma": ulif_dual_lemma, "ulif_dual_infl": ulif_dual_infl,
        "editorial_ev": editorial_single,
        "excluded_form_by_tag": excluded_form_by_tag,
        "ed_excluded_lemmas": ed_excluded_set,
        "ri_excluded": {
            "ambiguous_editorial": len((ed_ambiguous - ed_recommended) & set(nonprop_by_lf)),
            "ambiguous_entry": len(ambiguous_entry_spellings),
            "conflicting_editorial": len((set(editorial_ev) & ed_excluded_set) & set(nonprop_by_lf)),
            "no_ru_uagec": uagec_no_ru_count,
            "recommended_editorial": len(ed_recommended & set(nonprop_by_lf)),
            "single_doc_uagec": uagec_single_doc_count,
        },
        "uagec_bad_ev": uagec_bad_ev, "uagec_rep_ev": uagec_rep_ev, "vts_hist_ist": vts_hist_ist,
        "vts_hist_zast": vts_hist_zast, "vts_senses": vts_senses, "vts_asp_edges": vts_asp_edges,
        "s20_hist_ist": s20_hist_ist, "s20_hist_zast": s20_hist_zast, "s20_asp_edges": s20_asp_edges,
        "s20_meta": s20_meta, "only_asp_lemmas": only_asp_lemmas, "dict_verbs": dict_verbs,
        "grinchenko": grinchenko, "anna_edges": anna_edges, "grac": grac, "uber": uber,
        "store_digests": {
            "a1_words": (
                {"commit": stores.a1_commit, "path": stores.a1_git_path, "sha256": hashlib.sha256(a1_raw).hexdigest()}
                if stores.a1_commit and stores.a1_git_path
                else {"sha256": hashlib.sha256(a1_raw).hexdigest()}
            ),
            "vesum": {"sha256": h_vesum.hexdigest()},
            "sources": {"generation": stores.sources_db.resolve().name.removesuffix(".db"), "sha256": h_sources.hexdigest()},
            "grac_frequency": {"sha256": h_grac.hexdigest()},
            "ubertext_freq": {"sha256": h_uber.hexdigest()},
        },
    }


def _compute_draw_with_edges(
    stores: StorePaths, *, quotas: dict[str, int] | None = None,
    strata_quotas: dict[str, dict[str, int]] | None = None,
    draw_seed: int = DRAW_SEED, read_seed: int = READ_SEED, eval_seed: int = EVAL_SEED,
    reading_per_group: int = READING_PER_GROUP,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, set[str]]]:
    g_quotas = dict(GROUP_QUOTAS if quotas is None else quotas)
    s_quotas = {g: dict(v) for g, v in (STRATA_QUOTAS if strata_quotas is None else strata_quotas).items()}
    data = _load_stores(stores)
    entries, a1_rows, a1_eids, std_eids = data["entries"], data["a1_rows"], data["a1_eids"], data["std_eids"]
    ulif_by_q, grac, uber = data["ulif_by_q"], data["grac"], data["uber"]
    eligible_groups: dict[int, set[str]] = defaultdict(set)
    marks: dict[tuple[str, int], tuple[str, str]] = {}

    def _mark(group: str, eid: int, st: str, mk: str, bucket: dict[str, list[int]] | None = None) -> None:
        eligible_groups[eid].add(group)
        marks[(group, eid)] = (st, mk)
        if bucket is not None and eid not in a1_eids:
            bucket[st].append(eid)

    # 1. Russian interference candidates (each carries evidence_kind: rejects_word | rejects_use + passage)
    cand_strata: dict[str, list[int]] = defaultdict(list)
    ri_kind: dict[int, str] = {}
    all_ri_cands: set[int] = set()
    ed_excluded: set[str] = data["ed_excluded_lemmas"]
    for _lf, (eid, slug, rid, passage) in sorted(data["editorial_ev"].items()):
        all_ri_cands.add(eid)
        ri_kind[eid] = "rejects_use"
        _mark("russian_interference", eid, "candidate_editorial_use", f"slovnyk_me:{slug}:{rid}:{passage}", cand_strata)
    for eid, (err, corr, uid, _sl, _doc) in sorted(data["uagec_bad_ev"].items()):
        if entries[eid][1] in ed_excluded:
            continue
        all_ri_cands.add(eid)
        eligible_groups[eid].add("russian_interference")
        if ("russian_interference", eid) not in marks:
            ri_kind[eid] = "rejects_word"
            tag_s = sorted(entries[eid][3])[0]
            _mark("russian_interference", eid, "candidate_uagec_bad_word", f"ua_gec_errors:{uid}:F/Calque:ru:{err}->{corr}; vesum:{tag_s}", cand_strata)
    for eid, (err, corr, uid, _sl, _doc, ndocs) in sorted(data["uagec_rep_ev"].items()):
        if entries[eid][1] in ed_excluded:
            continue
        all_ri_cands.add(eid)
        eligible_groups[eid].add("russian_interference")
        if ("russian_interference", eid) not in marks:
            ri_kind[eid] = "rejects_use"
            _mark("russian_interference", eid, "candidate_uagec_repeated_use", f"ua_gec_errors:{uid}:F/Calque:ru:{err}->{corr} ({ndocs}_docs)", cand_strata)
    for eid in sorted(data["bad_adjp_eids"]):
        if entries[eid][1] in ed_excluded:
            continue
        all_ri_cands.add(eid)
        eligible_groups[eid].add("russian_interference")
        if ("russian_interference", eid) not in marks:
            ri_kind[eid] = "rejects_word"
            tag_s = sorted(entries[eid][3])[0]
            _mark("russian_interference", eid, "candidate_vesum_bad_adjp", f"vesum:{tag_s}", cand_strata)

    # 2. Stress variation & 3. Historical
    competing_stress = {
        q: sorted({hw.lower() for _, hw, _ in ul if _ACUTE in hw})
        for q, ul in ulif_by_q.items() if len({hw.lower() for _, hw, _ in ul if _ACUTE in hw}) >= 2
    }
    stress_strata: dict[str, list[int]] = defaultdict(list)
    hist_strata: dict[str, list[int]] = defaultdict(list)
    by_lf_std: dict[str, list[int]] = defaultdict(list)
    verb_by_lf: dict[str, list[int]] = defaultdict(list)
    for eid in sorted(std_eids):
        lf = entries[eid][1]
        by_lf_std[lf].append(eid)
        if entries[eid][2] == "verb":
            verb_by_lf[lf].append(eid)
        if eid in data["vesum_doublet_eids"]:
            _mark("stress_variation", eid, "vesum_declared_doublet", "vesum:comment_doublet", stress_strata)
        elif lf in competing_stress:
            _mark("stress_variation", eid, "competing_stress_entries", f"ulif:competing_stress:{'|'.join(competing_stress[lf])}", stress_strata)
        elif lf in data["ulif_dual_lemma"]:
            _mark("stress_variation", eid, "ulif_lemma_doublet", f"ulif:dual_stress_lemma:{data['ulif_dual_lemma'][lf]}", stress_strata)
        elif lf in data["ulif_dual_infl"]:
            _mark("stress_variation", eid, "ulif_inflected_doublet", f"ulif:dual_stress_inflected:{data['ulif_dual_infl'][lf]}", stress_strata)

        ist_mk = data["s20_hist_ist"].get(lf) or (f"vts:{data['vts_hist_ist'][lf]}" if lf in data["vts_hist_ist"] else None)
        zast_mk = data["s20_hist_zast"].get(lf) or (f"vts:{data['vts_hist_zast'][lf]}" if lf in data["vts_hist_zast"] else None)
        if eid in data["arch_eids"] or ist_mk or zast_mk:
            if ist_mk:
                _mark("historical", eid, "historical_ist", f"{ist_mk}:іст.", hist_strata)
            elif lf in grac:
                _mark("historical", eid, "arch_modern_overlap", f"{f'{zast_mk}:заст.' if zast_mk else 'vesum:arch'}+grac", hist_strata)
            elif zast_mk and lf in data["grinchenko"]:
                _mark("historical", eid, "obsolete_grinchenko_1907", f"{zast_mk}:заст.+grinchenko:{data['grinchenko'][lf]}", hist_strata)
            elif zast_mk:
                _mark("historical", eid, "obsolete_dict_zast", f"{zast_mk}:заст.", hist_strata)
            else:
                _mark("historical", eid, "vesum_arch", "vesum:arch", hist_strata)

    # 4. Homonyms
    hom_hub_strata: dict[str, list[tuple[str, list[int]]]] = defaultdict(list)
    hom_single_strata: dict[str, list[int]] = defaultdict(list)
    for lf, eids in sorted(by_lf_std.items()):
        u_list = ulif_by_q.get(lf, [])
        u_stresses = sorted({hw.lower() for _, hw, _ in u_list if _ACUTE in hw})
        if len(eids) >= 2:
            poses = sorted({entries[e][2] for e in eids})
            if len(poses) >= 2:
                st, mk = "cross_pos_hub", f"vesum:hub:cross_pos:{'+'.join(poses)}"
            elif len(u_stresses) >= 2:
                st, mk = "same_pos_diff_paradigm_diff_stress", f"vesum+ulif:hub:diff_paradigm_diff_stress:{'|'.join(u_stresses)}"
            else:
                st, mk = "same_pos_diff_paradigm_same_stress", f"vesum:hub:same_pos:n={len(eids)}"
            for e in eids:
                _mark("homonyms", e, st, mk)
            if all(e not in a1_eids for e in eids):
                hom_hub_strata[st].append((f"vesum:entry:{min(eids)}", eids))
        elif len(u_list) >= 2:
            st, mk = (
                ("same_paradigm_diff_stress_ulif", f"ulif:hub:diff_stress:{'|'.join(u_stresses)}")
                if len(u_stresses) >= 2 else ("same_paradigm_same_stress_ulif", f"ulif:hub:same_stress:n={len(u_list)}")
            )
            _mark("homonyms", eids[0], st, mk, hom_single_strata)

    # 5. Aspect (whole verb families)
    dict_edges: dict[str, set[str]] = defaultdict(set)
    for emap in (data["s20_asp_edges"], data["vts_asp_edges"]):
        for k, vs in emap.items():
            dict_edges[k] |= vs
    all_asp_edges: dict[str, set[str]] = defaultdict(set)
    for emap in (dict_edges, data["anna_edges"]):
        for k, vs in emap.items():
            all_asp_edges[k] |= vs

    visited_v: set[str] = set()
    asp_fam_strata: dict[str, list[tuple[str, list[int]]]] = defaultdict(list)
    for lf in sorted(verb_by_lf):
        if lf in visited_v:
            continue
        if lf in all_asp_edges:
            comp, stack_v = set(), [lf]
            while stack_v:
                cur = stack_v.pop()
                if cur not in comp:
                    comp.add(cur)
                    stack_v.extend(nb for nb in all_asp_edges[cur] if nb not in comp)
            visited_v |= comp
            disputed = any(nb not in dict_edges[x] for x in comp for nb in data["anna_edges"].get(x, ())) or any(
                data["s20_asp_edges"].get(x) and data["vts_asp_edges"].get(x) and data["s20_asp_edges"][x] != data["vts_asp_edges"][x]
                for x in comp
            )
            members, ps = sorted(e for x in comp for e in verb_by_lf[x]), ",".join(sorted(comp))
            if disputed:
                st, mk = "disputed_link", f"aspect:disputed:{ps}"
            elif len(comp) >= 3:
                st, mk = "one_to_many", f"aspect:one_to_many:{ps}"
            elif any(x.endswith(("ся", "сь")) for x in comp):
                st, mk = "reciprocal_reflexive_pair", f"aspect:reflexive_pair:{ps}"
            else:
                st, mk = "paired_1to1", f"aspect:paired:{ps}"
        else:
            visited_v.add(lf)
            members = verb_by_lf[lf]
            if lf in data["biasp_lemmas"]:
                st, mk = "biaspectual", "ulif:biaspectual"
            elif lf in data["only_asp_lemmas"] or lf in data["dict_verbs"]:
                st, mk = "missing_partner", "sum20_vts:only_aspect" if lf in data["only_asp_lemmas"] else "sum20_vts:no_partner"
            else:
                continue
        for e in members:
            _mark("aspect", e, st, mk)
        if all(e not in a1_eids for e in members):
            asp_fam_strata[st].append((f"vesum:entry:{members[0]}", members))

    # 6. Ambiguous forms & 7. Complex meanings
    best_form: dict[int, tuple[int, str]] = {}
    for wff, eids in data["std_form_to_eids"].items():
        k = len(eids)
        for e in eids:
            if e not in best_form or k > best_form[e][0] or (k == best_form[e][0] and wff < best_form[e][1]):
                best_form[e] = (k, wff)
    ambig_strata: dict[str, list[int]] = defaultdict(list)
    for eid in sorted(best_form):
        lf = entries[eid][1]
        lk = len(data["std_form_to_eids"].get(lf, ()))
        if lk >= 2:
            _mark("ambiguous_forms", eid, "lemma_collision_3plus" if lk >= 3 else "lemma_collision_2", f"vesum:form:{lf}:targets={lk}", ambig_strata)
        else:
            k, wff = best_form[eid]
            _mark("ambiguous_forms", eid, "inflected_shared_3plus" if k >= 3 else "inflected_shared_2", f"vesum:form:{wff}:targets={k}", ambig_strata)

    cm_strata: dict[str, list[int]] = defaultdict(list)
    for lf, (n, has_rep, has_sub, is_thin, tlen, tag_id) in sorted(data["s20_meta"].items()):
        lf_eids = by_lf_std.get(lf)
        if not lf_eids:
            continue
        v_n, v_h = data["vts_senses"].get(lf, (0, 0))
        u_h = len(ulif_by_q.get(lf, ()))
        conflict = (v_n > 0 and n > 0 and abs(n - v_n) >= 4) or (u_h >= 2 and v_h == 1 and n >= 2)
        if has_rep:
            st, mk = "repeated_definitions", f"{tag_id}:repeated_def:n={n}"
        elif n >= 8:
            st, mk = "polysemy_8plus", f"{tag_id}:senses={n}"
        elif conflict:
            st, mk = "conflicting_inventories", f"{tag_id}:conflict:s20={n},vts={v_n},ulif={u_h}"
        elif n >= 4:
            st, mk = "polysemy_4to7", f"{tag_id}:senses={n}"
        elif has_sub:
            st, mk = "submeanings", f"{tag_id}:submeanings:n={n}"
        elif is_thin:
            st, mk = "thin_or_xref", f"{tag_id}:thin_or_xref:len={tlen}"
        else:
            continue
        for eid in lf_eids:
            _mark("complex_meanings", eid, st, mk, cm_strata)

    eligible_counts: dict[str, int] = {
        "a1": len(a1_rows),
        "russian_interference": len(all_ri_cands - a1_eids),
        "stress_variation": sum(len(v) for v in stress_strata.values()),
        "historical": sum(len(v) for v in hist_strata.values()),
        "homonyms": sum(len(m) for vs in hom_hub_strata.values() for _, m in vs) + sum(len(v) for v in hom_single_strata.values()),
        "aspect": sum(len(m) for vs in asp_fam_strata.values() for _, m in vs),
        "ambiguous_forms": sum(len(v) for v in ambig_strata.values()),
        "complex_meanings": sum(len(v) for v in cm_strata.values()),
        "general_vocabulary": len(std_eids - a1_eids),
    }

    # --- Selection in frozen scarcity order ---
    claimed: set[int] = set(a1_eids)
    drawn_rows: list[dict[str, Any]] = []

    def _emit(group: str, stratum: str, eids: list[int], mk_map: dict[int, str] | None = None) -> None:
        for rank, eid in enumerate(eids, start=1):
            lem, lf, pos, _, _ = entries[eid]
            rec: dict[str, Any] = {
                "id": f"vesum:entry:{eid}", "spelling": lem, "word_class": pos, "group": group, "stratum": stratum,
                "other_groups": sorted(g for g in eligible_groups.get(eid, ()) if g != group), "rank": rank,
                "mark": mk_map[eid] if mk_map and eid in mk_map else marks[(group, eid)][1],
                "_eid": eid, "_lf": lf, "_form_of": None,
            }
            if group == "russian_interference" and stratum.startswith("candidate_"):
                rec["evidence_kind"] = ri_kind[eid]
            drawn_rows.append(rec)

    a1_rank: Counter[str] = Counter()
    for row in a1_rows:
        st = str(row["kind"])
        a1_rank[st] += 1
        eid = int(row["entry"]) if row.get("entry") is not None else None
        drawn_rows.append({
            "id": str(row["card_id"]), "spelling": unicodedata.normalize("NFC", str(row["word"])),
            "word_class": str(row["pos"] or row["kind"]), "group": "a1", "stratum": st,
            "other_groups": sorted(eligible_groups.get(eid, ())) if eid is not None else [], "rank": a1_rank[st],
            "mark": f"a1-v9:{st}", "_eid": eid, "_lf": _fold(str(row["word"])), "_form_of": row.get("form_of"),
        })

    drawn_ri_cands: dict[str, list[int]] = {}
    for st in ("candidate_editorial_use", "candidate_uagec_bad_word", "candidate_uagec_repeated_use", "candidate_vesum_bad_adjp"):
        picked = _pack_units([(f"vesum:entry:{e}", [e]) for e in sorted(set(cand_strata[st]))], s_quotas["russian_interference"][st], draw_seed, "russian_interference", st, claimed)
        drawn_ri_cands[st] = picked
        _emit("russian_interference", st, picked)

    for grp, bucket, order in (
        ("stress_variation", stress_strata, ("vesum_declared_doublet", "ulif_lemma_doublet", "ulif_inflected_doublet", "competing_stress_entries")),
        ("historical", hist_strata, ("historical_ist", "arch_modern_overlap", "obsolete_grinchenko_1907", "obsolete_dict_zast", "vesum_arch")),
    ):
        for st in order:
            _emit(grp, st, _pack_units([(f"vesum:entry:{e}", [e]) for e in sorted(bucket.get(st, []))], s_quotas[grp][st], draw_seed, grp, st, claimed))

    for st in ("cross_pos_hub", "same_pos_diff_paradigm_diff_stress", "same_pos_diff_paradigm_same_stress"):
        _emit("homonyms", st, _pack_units(hom_hub_strata.get(st, []), s_quotas["homonyms"][st], draw_seed, "homonyms", st, claimed, min_unit_size=2))
    for st in ("same_paradigm_diff_stress_ulif", "same_paradigm_same_stress_ulif"):
        _emit("homonyms", st, _pack_units([(f"vesum:entry:{e}", [e]) for e in sorted(hom_single_strata.get(st, []))], s_quotas["homonyms"][st], draw_seed, "homonyms", st, claimed))

    for st, min_sz in (("paired_1to1", 2), ("reciprocal_reflexive_pair", 2), ("one_to_many", 3), ("disputed_link", 2), ("biaspectual", 1), ("missing_partner", 1)):
        _emit("aspect", st, _pack_units(asp_fam_strata.get(st, []), s_quotas["aspect"][st], draw_seed, "aspect", st, claimed, min_unit_size=min_sz))

    simple_late: tuple[tuple[str, dict[str, list[int]], tuple[str, ...]], ...] = (
        ("ambiguous_forms", ambig_strata, ("lemma_collision_3plus", "lemma_collision_2", "inflected_shared_3plus", "inflected_shared_2")),
        ("complex_meanings", cm_strata, ("repeated_definitions", "polysemy_8plus", "conflicting_inventories", "polysemy_4to7", "submeanings", "thin_or_xref")),
    )
    for grp, bucket, strata_seq in simple_late:
        for st in strata_seq:
            _emit(grp, st, _pack_units([(f"vesum:entry:{e}", [e]) for e in sorted(bucket.get(st, []))], s_quotas[grp][st], draw_seed, grp, st, claimed))

    # Matched legitimate controls for Russian interference
    clean_by_pf: dict[tuple[str, str], list[int]] = defaultdict(list)
    clean_by_pos: dict[str, list[int]] = defaultdict(list)
    clean_all: list[int] = []
    for eid in sorted(std_eids):
        if eid not in claimed and eid not in all_ri_cands and entries[eid][1] in ulif_by_q:
            fb, pos = _freq_band(entries[eid][1], grac, uber), entries[eid][2]
            clean_by_pf[(pos, fb)].append(eid)
            clean_by_pos[pos].append(eid)
            clean_all.append(eid)
    eligible_counts["russian_interference"] += len(clean_all)

    for cand_st, ctrl_st in (
        ("candidate_editorial_use", "control_matched_editorial_use"),
        ("candidate_uagec_bad_word", "control_matched_uagec_bad_word"),
        ("candidate_uagec_repeated_use", "control_matched_uagec_repeated_use"),
        ("candidate_vesum_bad_adjp", "control_matched_vesum_bad_adjp"),
    ):
        target_q = s_quotas["russian_interference"][ctrl_st]
        need_pf = Counter((entries[e][2], _freq_band(entries[e][1], grac, uber)) for e in drawn_ri_cands[cand_st])
        picked_c: list[int] = []
        ctrl_marks: dict[int, str] = {}
        for (pos, fb), cnt in sorted(need_pf.items()):
            take = min(cnt, target_q - len(picked_c))
            if take <= 0:
                break
            got = _pack_units([(f"vesum:entry:{e}", [e]) for e in clean_by_pf.get((pos, fb), []) if e not in claimed], take, draw_seed, "russian_interference", f"{ctrl_st}:{pos}:{fb}", claimed)
            if len(got) < take:
                got.extend(_pack_units([(f"vesum:entry:{e}", [e]) for e in clean_by_pos.get(pos, []) if e not in claimed], take - len(got), draw_seed, "russian_interference", f"{ctrl_st}:{pos}", claimed))
            if len(got) < take:
                got.extend(_pack_units([(f"vesum:entry:{e}", [e]) for e in clean_all if e not in claimed], take - len(got), draw_seed, "russian_interference", ctrl_st, claimed))
            for e in got:
                ctrl_marks[e] = f"ulif:{ulif_by_q[entries[e][1]][0][0]}:ctrl_{pos}_{fb}"
            picked_c.extend(got)
        _emit("russian_interference", ctrl_st, picked_c, mk_map=ctrl_marks)

    # General vocabulary (balances to 8,000)
    gen_pools: dict[str, list[int]] = defaultdict(list)
    for eid in sorted(std_eids):
        if eid not in claimed:
            p_b = entries[eid][2] if entries[eid][2] in ("noun", "verb", "adj", "adv") else "other"
            gen_pools[f"{p_b}_{_freq_band(entries[eid][1], grac, uber)}"].append(eid)
    for st, q in s_quotas["general_vocabulary"].items():
        picked = _pack_units([(f"vesum:entry:{e}", [e]) for e in gen_pools.get(st, [])], q, draw_seed, "general_vocabulary", st, claimed)
        _emit("general_vocabulary", st, picked, mk_map={e: f"grac={grac.get(entries[e][1], 0)},ub={uber.get(entries[e][1], 0)}" for e in picked})

    # Union-Find connected lexical families (same spelling, same entry/form_of, aspect edges)
    parent = {r["id"]: r["id"] for r in drawn_rows}

    def _find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def _union(a: str, b: str) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            parent[rb if ra < rb else ra] = ra if ra < rb else rb

    by_sp: dict[str, list[str]] = defaultdict(list)
    by_eid: dict[int, list[str]] = defaultdict(list)
    for r in drawn_rows:
        by_sp[r["_lf"]].append(r["id"])
        if r["_eid"] is not None:
            by_eid[r["_eid"]].append(r["id"])
        if r["_form_of"] and r["_form_of"] in parent:
            _union(r["id"], r["_form_of"])
    for ids in (*by_sp.values(), *by_eid.values()):
        for other in ids[1:]:
            _union(ids[0], other)
    for lf, nbs in all_asp_edges.items():
        if lf in by_sp:
            for nb in nbs:
                if nb in by_sp:
                    _union(by_sp[lf][0], by_sp[nb][0])

    comps: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in drawn_rows:
        r["_fid"] = _find(r["id"])
        comps[r["_fid"]].append(r)
    fam_num = {fid: idx for idx, fid in enumerate(sorted(comps), start=1)}

    eval_target, eval_fams, eval_count = round(len(drawn_rows) * EVAL_SHARE), set(), 0
    for fid in sorted(comps, key=lambda k: (_rank_key(eval_seed, "split", k), k)):
        sz = len(comps[fid])
        if eval_count + sz <= eval_target or abs((eval_count + sz) - eval_target) < abs(eval_count - eval_target):
            eval_fams.add(fid)
            eval_count += sz
    by_group: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in drawn_rows:
        r["family"] = fam_num[r["_fid"]]
        r["split"] = "eval" if r["_fid"] in eval_fams else "train"
        by_group[r["group"]].append(r)

    for g in GROUP_ORDER:
        rows_g = sorted(by_group.get(g, []), key=lambda r: (_rank_key(read_seed, "read", g, r["_fid"], r["id"]), r["id"]))
        limit = min(reading_per_group, len(rows_g))
        seen_fams: set[str] = set()
        picked_r: list[dict[str, Any]] = []
        rest: list[dict[str, Any]] = []
        for r in rows_g:
            if r["_fid"] not in seen_fams and len(picked_r) < limit:
                seen_fams.add(r["_fid"])
                picked_r.append(r)
            else:
                rest.append(r)
        for r in picked_r + rest[: max(0, limit - len(picked_r))]:
            r["for_reading"] = True

    g_idx = {g: i for i, g in enumerate(GROUP_ORDER)}
    public_rows = sorted(
        ({k: v for k, v in r.items() if not k.startswith("_")} for r in drawn_rows),
        key=lambda r: (g_idx[r["group"]], r["stratum"], r["rank"], r["id"]),
    )
    jsonl_bytes = "".join(_canonical_json(r) + "\n" for r in public_rows).encode()
    groups_summary = {
        g: {
            "quota": g_quotas[g], "eligible": eligible_counts[g],
            "drawn": len(rg := [r for r in public_rows if r["group"] == g]),
            "missing": max(0, g_quotas[g] - len(rg)),
            "for_reading": sum(bool(r.get("for_reading")) for r in rg),
            "eval_count": sum(r["split"] == "eval" for r in rg),
            "train_count": sum(r["split"] == "train" for r in rg),
        }
        for g in GROUP_ORDER
    }
    manifest = {
        "schema": DRAW_SCHEMA, "issue": 14568,
        "seeds": {"draw": draw_seed, "reading": read_seed, "eval_split": eval_seed},
        "quotas": g_quotas, "strata_quotas": s_quotas, "stores": data["store_digests"],
        "groups": groups_summary,
        "excluded_form_entries_by_tag": data["excluded_form_by_tag"],
        "russian_interference_excluded": data["ri_excluded"],
        "totals": {
            "quota": sum(g_quotas.values()), "drawn": len(public_rows),
            "missing": sum(v["missing"] for v in groups_summary.values()),
            "for_reading": sum(v["for_reading"] for v in groups_summary.values()),
            "eval": sum(v["eval_count"] for v in groups_summary.values()),
            "train": sum(v["train_count"] for v in groups_summary.values()),
            "eval_share": round(sum(v["eval_count"] for v in groups_summary.values()) / max(1, len(public_rows)), 4),
            "families": len(comps),
        },
        "words_jsonl_sha256": hashlib.sha256(jsonl_bytes).hexdigest(),
    }
    return public_rows, manifest, all_asp_edges


def compute_draw(
    stores: StorePaths, *, quotas: dict[str, int] | None = None,
    strata_quotas: dict[str, dict[str, int]] | None = None,
    draw_seed: int = DRAW_SEED, read_seed: int = READ_SEED, eval_seed: int = EVAL_SEED,
    reading_per_group: int = READING_PER_GROUP,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows, manifest, _ = _compute_draw_with_edges(
        stores, quotas=quotas, strata_quotas=strata_quotas,
        draw_seed=draw_seed, read_seed=read_seed, eval_seed=eval_seed, reading_per_group=reading_per_group,
    )
    return rows, manifest


def write_draw(out_dir: Path, rows: list[dict[str, Any]], manifest: dict[str, Any]) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    words_path, draw_path = out_dir / "words.jsonl", out_dir / "draw.json"
    words_path.write_text("".join(_canonical_json(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    draw_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return words_path, draw_path


def verify_draw(
    stores: StorePaths, draw_path: Path, words_path: Path, *,
    expected_quotas: dict[str, int] | None = None,
    expected_strata_quotas: dict[str, dict[str, int]] | None = None,
    reading_per_group: int = READING_PER_GROUP,
) -> dict[str, Any]:
    """Verify frozen draw.json + words.jsonl against live stores, quotas, and invariants."""
    if not draw_path.exists() or not words_path.exists():
        raise DrawVerificationError("missing_draw_artifact")
    try:
        manifest: Any = json.loads(draw_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DrawVerificationError("invalid_manifest_shape") from exc
    if (
        not isinstance(manifest, dict)
        or not isinstance(manifest.get("stores"), dict)
        or not isinstance(manifest.get("seeds"), dict)
        or not isinstance(manifest.get("totals"), dict)
        or not all(
            isinstance(manifest["seeds"].get(k), int) and not isinstance(manifest["seeds"].get(k), bool)
            for k in ("draw", "reading", "eval_split")
        )
    ):
        raise DrawVerificationError("invalid_manifest_shape")
    words_bytes = words_path.read_bytes()
    if manifest.get("words_jsonl_sha256") != hashlib.sha256(words_bytes).hexdigest():
        raise DrawVerificationError("words_digest_mismatch")
    exp_q = GROUP_QUOTAS if expected_quotas is None else expected_quotas
    exp_sq = STRATA_QUOTAS if expected_strata_quotas is None else expected_strata_quotas
    if manifest.get("quotas") != exp_q or manifest.get("strata_quotas") != exp_sq:
        raise DrawVerificationError("quota_changed")

    stores_meta: dict[str, Any] = manifest["stores"]
    a1_meta_raw = stores_meta.get("a1_words")
    a1_meta: dict[str, Any] = a1_meta_raw if isinstance(a1_meta_raw, dict) else {}
    verify_stores = stores
    if a1_meta.get("commit") and a1_meta.get("path"):
        verify_stores = replace(
            stores,
            a1_commit=str(a1_meta["commit"]),
            a1_git_path=str(a1_meta["path"]),
            git_root=stores.git_root or PROJECT_ROOT,
        )

    seeds = manifest["seeds"]
    recomputed_rows, recomputed_manifest, all_asp_edges = _compute_draw_with_edges(
        verify_stores, quotas=exp_q, strata_quotas=exp_sq,
        draw_seed=int(seeds["draw"]), read_seed=int(seeds["reading"]),
        eval_seed=int(seeds["eval_split"]), reading_per_group=reading_per_group,
    )
    # Preserve the draw-time Sources generation filename as provenance while strictly verifying queried content digests.
    recomputed_cmp: dict[str, Any] = json.loads(_canonical_json(recomputed_manifest))
    src_meta = stores_meta.get("sources")
    if isinstance(src_meta, dict) and isinstance(src_meta.get("generation"), str):
        recomputed_cmp["stores"]["sources"]["generation"] = src_meta["generation"]
    if stores_meta != recomputed_cmp["stores"]:
        raise DrawVerificationError("store_changed")
    if words_bytes != "".join(_canonical_json(r) + "\n" for r in recomputed_rows).encode():
        raise DrawVerificationError("words_content_mismatch")
    if manifest != recomputed_cmp:
        raise DrawVerificationError("manifest_mismatch")

    rows = [json.loads(line) for line in words_bytes.decode().split("\n") if line]
    if len(rows) != manifest["totals"]["drawn"] or len({r["id"] for r in rows}) != len(rows):
        raise DrawVerificationError("duplicate_or_missing_word")
    sp_splits: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        sp_splits[_fold(r["spelling"])].add(r["split"])
        if (
            r["group"] == "russian_interference"
            and r["stratum"].startswith("candidate_")
            and (
                r.get("evidence_kind") not in ("rejects_word", "rejects_use")
                or not str(r.get("mark", "")).startswith(("slovnyk_me:", "ua_gec_errors:", "vesum:"))
            )
        ):
            raise DrawVerificationError("invalid_interference_evidence")
    if any(len(s) > 1 for s in sp_splits.values()):
        raise DrawVerificationError("spelling_split_violation")
    for lf, nbs in all_asp_edges.items():
        if lf in sp_splits:
            for nb in nbs:
                if nb in sp_splits and sp_splits[lf] != sp_splits[nb]:
                    raise DrawVerificationError("aspect_split_violation")
    return manifest


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise DrawVerificationError("invalid_words_jsonl_shape")
            rows.append(obj)
    return rows


def _md_cell(value: str) -> str:
    return value.replace("|", r"\|")


def format_pr_sample(words_path: Path, per_group: int = 15) -> str:
    rows = _read_jsonl(words_path)
    lines: list[str] = []
    for g in GROUP_ORDER:
        grp = sorted((r for r in rows if r["group"] == g and r.get("for_reading")), key=lambda r: (_rank_key(READ_SEED, "sample", g, r["id"]), r["id"]))
        lines += [f"### `{g}` (15 of {len(grp)} reading / {sum(r['group'] == g for r in rows)} total)",
                  "| # | id | spelling | word_class | stratum | mark |", "|---:|---|---|---|---|---|"]
        lines += [f"| {i} | `{r['id']}` | {_md_cell(r['spelling'])} | {r['word_class']} | `{r['stratum']}` | `{_md_cell(r['mark'])}` |"
                  for i, r in enumerate(grp[:per_group], start=1)]
        lines.append("")
    return "\n".join(lines)


def format_ri_audit(words_path: Path, count: int = 30) -> str:
    """Print ``count`` seeded Russian-interference candidates beside evidence_kind and passage."""
    rows = _read_jsonl(words_path)
    cands = sorted(
        (r for r in rows if r["group"] == "russian_interference" and r["stratum"].startswith("candidate_")),
        key=lambda r: (_rank_key(READ_SEED, "ri_audit", r["id"]), r["id"]),
    )
    lines = ["| # | id | spelling | stratum | evidence_kind | passage / mark |", "|---:|---|---|---|---|---|"]
    for idx, r in enumerate(cands[:count], start=1):
        lines.append(f"| {idx} | `{r['id']}` | {_md_cell(r['spelling'])} | `{r['stratum']}` | `{r['evidence_kind']}` | `{_md_cell(r['mark'])}` |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draw or verify Release 1 (8,000 word cards, #14568).")
    parser.add_argument("command", choices=("draw", "verify", "sample", "audit30"))
    parser.add_argument("--store-root", type=Path, default=None)
    parser.add_argument("--a1-words", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=PROJECT_ROOT / "registry/atlas/release-1")
    args = parser.parse_args(argv)
    d = resolve_default_stores(args.store_root or PROJECT_ROOT)
    stores = StorePaths(
        a1_words=args.a1_words or d.a1_words,
        vesum_db=d.vesum_db,
        sources_db=d.sources_db,
        grac_db=d.grac_db,
        ubertext_xz=d.ubertext_xz,
        a1_commit=None if args.a1_words else d.a1_commit,
        a1_git_path=None if args.a1_words else d.a1_git_path,
        git_root=None if args.a1_words else d.git_root,
    )
    if args.command == "draw":
        rows, manifest = compute_draw(stores)
        write_draw(args.out_dir, rows, manifest)
        print(json.dumps(manifest["groups"], indent=2))
        print(json.dumps(manifest["totals"], indent=2))
    elif args.command == "verify":
        manifest = verify_draw(stores, args.out_dir / "draw.json", args.out_dir / "words.jsonl")
        print(f"OK: {manifest['totals']['drawn']} words, sha256={manifest['words_jsonl_sha256']}")
    elif args.command == "sample":
        print(format_pr_sample(args.out_dir / "words.jsonl"))
    else:
        print(format_ri_audit(args.out_dir / "words.jsonl"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
