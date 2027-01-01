"""Join ULIF idiom names to the 2003 «Словник фразеологізмів української мови».

Implements Requirements 1 and 2 of #14568:
1. Proves on a deterministic stratified sample of 200 dual-attested idioms that ULIF's
   ``div.p_cl`` and ``sources.db:frazeolohichnyi`` are the same lexicographic work,
   classifying every difference (citation selection/count, minor register revision,
   sub-variant split, homonym selection, or substantive divergence). Only when the
   proof passes (``verified=True``) is 2003 text authorized for the remaining names.
2. Matches the unmatched ULIF names offline via principled lexicographic variant rules
   (punctuation/dash/apostrophe, Ukrainian euphony including word-initial ``у-``/``в-``,
   structured headword-formula expansion of ``[...]``, ``(...)``, ``/`` aspect pairs,
   ``;`` clauses, sub-variant headwords, and guarded word-order permutations). A saved
   ULIF ``div.p_cl`` text always goes first; what has neither text stays open.
"""

from __future__ import annotations

import collections
import difflib
import html
import itertools
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lu_machinery.lib.readonly_sqlite import open_readonly

from scripts.atlas.ulif_idioms.clean import (
    ACUTE,
    FRAZ_2003_CITATION,
    FRAZ_2003_SOURCE_ID,
    ULIF_CITATION,
    ULIF_SOURCE_ID,
    ParsedIdiomArticle,
    clean_frazeolohichnyi_definition,
    clean_frazeolohichnyi_headwords,
    parse_idiom_article,
)
from scripts.atlas.ulif_idioms.extract import (
    UlifPhraseologyCorpus,
    normalize_idiom_key,
)

EQUIVALENCE_SAMPLE_SIZE = 200
EQUIVALENCE_PASS_THRESHOLD = 0.95

_MULTI_SPACE_RE = re.compile(r"\s+")
_PUNCT_STRIP_RE = re.compile(r"[.,!?;:«»\"„“()\[\]]+")
# «і без додатка» is read as «і», then «без додатка»; listing it whole too makes backtracking exponential.
_VALENCY_TAIL_RE = re.compile(
    r"(?:,\s*|\s+)"
    r"(?:(?:у|в|до|від|од|на|з|із|зі|про|за|під|над|перед|між|для|по|при|через|проти|серед|коло|біля|заради|навколо)\s+)?"
    r"(?:хто|що|кого|чого|кому|чому|ким|чим|чий|чия|чиє|чиї|чию|чийого|чиєї|чиїх|чиєму|чиїй|чиїм|чиїми|"
    r"який|яка|яке|які|яку|якого|якої|якому|яким|яких|де|куди|звідки|коли|як|собі)"
    r"(?:[\s,/()—–-]+(?:"
    r"без\s+додатка|рідше|перев\.?|частіше|і\s+т\.?\s*ін\.?|і\s+под\.?|"
    r"у|в|до|від|од|на|з|із|зі|про|за|під|над|перед|між|для|по|при|через|проти|серед|коло|біля|заради|навколо|"
    r"хто|що|кого|чого|кому|чому|ким|чим|чий|чия|чиє|чиї|чию|чийого|чиєї|чиїх|чиєму|чиїй|чиїм|чиїми|"
    r"який|яка|яке|які|яку|якого|якої|якому|яким|яких|де|куди|звідки|коли|як|собі|і|та|або|чи|й"
    r"))*$",
    re.IGNORECASE,
)
_LABEL_PREFIX_RE = re.compile(
    r"^(?:рідше|перев\.|частіше|діал\.|заст\.|розм\.|жарт\.|книжн\.|зневажл\.|фам\.|ірон\.|грубо|вульг\.|поет\.|нар\.-поет\.)\s+",
    re.IGNORECASE,
)
_ETC_SUFFIX_RE = re.compile(r"\s*(?:і\s+т\.?\s*ін\.?|і\s+под\.?|та\s+ін\.?|тощо)\s*$", re.IGNORECASE)

# Common Ukrainian word-initial у-/в- euphony stems (strictly closed set of attested alternating forms).
_UV_PREFIX_PAIRS = (
    "середині", "сі", "сіх", "сім", "сіма", "ся", "се", "сю", "сього", "сьому",
    "весь", "же", "дома", "гору", "низ", "бік", "війти", "віход", "зяти", "зяв",
    "зяла", "зяли", "зявши", "пасти", "пав", "пала", "пали", "бити", "бив", "била",
    "мерти", "мер", "мерла", "чити", "чути", "перше", "друге", "третє", "чотирьох",
    "двох", "трьох", "день", "ночі", "вечері", "ранці", "зимку", "літку", "осени",
    "восени", "мить", "раз", "слід", "кінець", "досталь", "рівень", "поперек",
    "довж", "шир", "глиб", "вись", "перед", "зад", "переді", "поруч", "голос",
    "лад", "тікати", "тік", "текти", "тримати", "тримувати", "пастися", "класти",
    "кладати", "дати", "давати", "датися", "даватися", "ходити", "лізти", "лізати",
    "стати", "ставати", "памятати", "піймати", "хопити", "хоплювати", "різати",
    "різувати", "стромити", "стромляти", "садити", "саджати", "кинути", "кидати",
    "лити", "ливати", "питися", "пиватися", "терти", "тирати", "тягти", "тягати",
    "тяти", "тинати", "чепити", "чіпляти", "чепитися", "чіплятися", "віч",
    "вічі", "віч-на-віч", "ві сні", "вісні", "вісь", "вічність", "ладнувати",
)


def norm_punct(text: str) -> str:
    """Normalize stress, apostrophes, dashes, punctuation, and case."""
    s = unicodedata.normalize("NFC", html.unescape(text))
    s = s.replace(ACUTE, "").replace("’", "'").replace("ʼ", "'")
    s = s.replace("—", "-").replace("–", "-")
    s = _PUNCT_STRIP_RE.sub(" ", s)
    s = re.sub(r"\s*-\s*", "-", s)
    return _MULTI_SPACE_RE.sub(" ", s).strip().lower()


def _norm_uv_token(token: str) -> str:
    if len(token) >= 3 and token[0] in ("у", "в"):
        rest = token[1:]
        for stem in _UV_PREFIX_PAIRS:
            if rest.startswith(stem):
                return "в" + rest
    return token


def norm_euphony(text: str) -> str:
    """Normalize Ukrainian euphony alternations (в/у, і/й/та, з/із/зі, ні/ані, у-/в-)."""
    toks = norm_punct(text).split()
    out: list[str] = []
    for tok in toks:
        if tok in ("в", "у", "ув", "уві", "вві"):
            out.append("В")
        elif tok in ("і", "й", "та"):
            out.append("І")
        elif tok in ("з", "із", "зі", "зо"):
            out.append("З")
        elif tok in ("ані", "ні"):
            out.append("НІ")
        else:
            out.append(_norm_uv_token(tok))
    return " ".join(out)


def _norm_for_compare(text: str) -> str:
    s = unicodedata.normalize("NFC", text).replace(ACUTE, "")
    s = s.replace("’", "'").replace("ʼ", "'")
    s = s.replace("“", '"').replace("”", '"').replace("«", '"').replace("»", '"')
    s = s.replace("…", "...").replace("—", "-").replace("–", "-")
    s = re.sub(r"\s+([.,;:!?)])", r"\1", s)
    s = re.sub(r"([(])\s+", r"\1", s)
    return _MULTI_SPACE_RE.sub(" ", s).strip().lower()


def _strip_valency(clause: str, *, min_headwords: tuple[str, ...] = ()) -> str:
    """Remove trailing grammatical valency/register descriptors from a headword clause."""
    s = clause.strip()
    # Strip register/collocation clauses at end (period optional after sentence-end split)
    s = re.sub(
        r",?\s+(?:зі\s+сл\.|зі\s+словосп\.|з\s+(?:дієсл|ім|прикм|присл|інфін|інф|прийм)\.?|перев\.?|"
        r"розм\.?|книжн\.?|жарт\.?|діал\.?|заст\.?|грубо|зневажл\.?|лайл\.?|несхв\.?|ірон\.?|фам\.?|"
        r"вульг\.?|нар\.-поет\.?|уроч\.?|поет\.?|безос\.?|рідко|осудл\.?|знев\.?|у\s+знач\.|"
        r"із\s+запереч\.?|перен\.?).*$",
        "",
        s,
        flags=re.IGNORECASE,
    )
    known_norms = {norm_punct(kw) for kw in min_headwords if norm_punct(kw)}
    # Iteratively strip trailing valency phrases like "чиє (чия), у кого, кому і без додатка",
    # never stripping a pronoun that belongs to a known headword (e.g. "ні з чим").
    for _ in range(3):
        if norm_punct(s) in known_norms:
            break
        prev = s
        cand = _VALENCY_TAIL_RE.sub("", s).strip(" ,;")
        if not cand or (len(norm_punct(cand)) <= 3 and " " not in cand):
            break
        s = cand
        if s == prev:
            break
    return s.strip(" ,;")


def _expand_brackets(text: str, *, limit: int = 64) -> list[str]:
    """Expand every ``[...]`` optional segment into with/without variants."""
    results = [text]
    for _ in range(8):
        nxt: list[str] = []
        changed = False
        for item in results:
            m = re.search(r"\[([^\[\]]+)\]", item)
            if m is None:
                nxt.append(item)
                continue
            changed = True
            inner = m.group(1)
            nxt.append(item[: m.start()] + " " + item[m.end() :])
            nxt.append(item[: m.start()] + " " + inner + " " + item[m.end() :])
        results = list(dict.fromkeys(_MULTI_SPACE_RE.sub(" ", x).strip() for x in nxt))[:limit]
        if not changed:
            break
    return results


def _clean_alt_piece(piece: str) -> str:
    s = piece.strip()
    while True:
        prev = s
        s = _LABEL_PREFIX_RE.sub("", s).strip()
        if s == prev:
            break
    s = _ETC_SUFFIX_RE.sub("", s).strip(" ,")
    return s


def _expand_parens_and_slashes(text: str, *, limit: int = 128) -> set[str]:
    """Expand ``(...)`` alternatives and ``/`` aspect/lexical pairs in one bracket-free clause."""
    out: set[str] = set()
    # First handle multi-word slash clauses like "A B / C D" only when "/" is surrounded by spaces
    tokens = re.findall(r"\([^()]+\)|/|[^\s()/]+", text)
    if not tokens:
        return out

    slots: list[list[str]] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "/":
            if slots and i + 1 < len(tokens):
                nxt_tok = tokens[i + 1]
                alts = list(slots[-1])
                if not nxt_tok.startswith("("):
                    alts.append(nxt_tok)
                    i += 2
                    if i < len(tokens) and tokens[i].startswith("(") and tokens[i].endswith(")"):
                        for piece in tokens[i][1:-1].split(","):
                            cleaned = _clean_alt_piece(piece)
                            if cleaned:
                                alts.append(cleaned)
                        i += 1
                    slots[-1] = list(dict.fromkeys(alts))
                    continue
            i += 1
        elif tok.startswith("(") and tok.endswith(")"):
            inner = tok[1:-1]
            # Inner may contain "/" alternatives too, e.g. "(поможи / помагай)"
            raw_pieces: list[str] = []
            for comma_piece in inner.split(","):
                raw_pieces.extend(comma_piece.split("/"))
            alts = [_clean_alt_piece(p) for p in raw_pieces]
            alts = [a for a in alts if a]
            if slots and alts:
                # Choose span width from the alternatives (most common word count, capped by len(slots))
                word_counts = [len(a.split()) for a in alts]
                span = min(max(word_counts), len(slots)) if len(set(word_counts)) == 1 else min(word_counts[0], len(slots))
                if span == 1:
                    slots[-1] = list(dict.fromkeys(slots[-1] + alts))
                else:
                    tail_slots = slots[-span:]
                    base_phrases = [" ".join(p) for p in itertools.islice(itertools.product(*tail_slots), 24)]
                    slots = slots[:-span]
                    slots.append(list(dict.fromkeys(base_phrases + alts)))
            i += 1
        else:
            slots.append([tok])
            i += 1

    if slots:
        for combo in itertools.islice(itertools.product(*slots), limit):
            phrase = _MULTI_SPACE_RE.sub(" ", " ".join(combo)).strip()
            if phrase:
                out.add(phrase)
    return out


def expand_headword_formula(
    formula: str,
    *,
    limit: int = 192,
    known_headwords: tuple[str, ...] = (),
) -> set[str]:
    """Expand a 2003/ULIF headword formula into concrete surface variants.

    Handles:
    - ``;`` separating distinct headword clauses inside one entry
    - ``[...]`` optional segments (including inside ``(...)``)
    - ``(...)`` lexical/grammatical alternatives with register labels stripped
    - ``/`` aspect pairs and verb/noun alternations
    """
    variants: set[str] = set()
    for raw_clause in formula.split(";"):
        clause = _strip_valency(raw_clause, min_headwords=known_headwords)
        if not clause:
            continue
        for bracket_variant in _expand_brackets(clause, limit=48):
            # Re-strip valency in case optional brackets held valency words
            cleaned_bv = _strip_valency(bracket_variant, min_headwords=known_headwords)
            if not cleaned_bv:
                continue
            for expanded in _expand_parens_and_slashes(cleaned_bv, limit=limit):
                variants.add(expanded)
    return variants


@dataclass(frozen=True)
class Fraz2003Article:
    article_id: int
    row_ids: tuple[int, ...]
    headwords: tuple[str, ...]
    clean_text: str
    parsed: ParsedIdiomArticle


@dataclass(frozen=True)
class EquivalenceCase:
    idiom_key: str
    display_name: str
    ulif_entry_key: str
    fraz_article_id: int
    category: str
    full_similarity: float
    core_similarity: float
    diff_summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "idiom_key": self.idiom_key,
            "display_name": self.display_name,
            "ulif_entry_key": self.ulif_entry_key,
            "fraz_article_id": self.fraz_article_id,
            "category": self.category,
            "full_similarity": round(self.full_similarity, 4),
            "core_similarity": round(self.core_similarity, 4),
            "diff_summary": self.diff_summary,
        }


@dataclass(frozen=True)
class EquivalenceProof:
    sample_size: int
    total_dual_attested: int
    same_work_count: int
    same_work_rate: float
    verified: bool
    mean_full_similarity: float
    median_full_similarity: float
    mean_core_similarity: float
    median_core_similarity: float
    category_counts: dict[str, int]
    cases: list[EquivalenceCase]

    def to_dict(self) -> dict[str, Any]:
        return {
            "sample_size": self.sample_size,
            "total_dual_attested": self.total_dual_attested,
            "same_work_count": self.same_work_count,
            "same_work_rate": round(self.same_work_rate, 4),
            "verified": self.verified,
            "threshold": EQUIVALENCE_PASS_THRESHOLD,
            "mean_full_similarity": round(self.mean_full_similarity, 4),
            "median_full_similarity": round(self.median_full_similarity, 4),
            "mean_core_similarity": round(self.mean_core_similarity, 4),
            "median_core_similarity": round(self.median_core_similarity, 4),
            "category_counts": dict(self.category_counts),
            "cases": [c.to_dict() for c in self.cases],
        }


@dataclass
class Fraz2003Index:
    articles: dict[int, Fraz2003Article]
    by_exact_word: dict[str, list[int]]
    by_punct_word: dict[str, list[int]]
    by_euph_word: dict[str, list[int]]
    by_bow_word: dict[tuple[str, ...], list[int]]
    by_formula_punct: dict[str, list[int]]
    by_formula_euph: dict[str, list[int]]
    by_formula_bow: dict[tuple[str, ...], list[int]]
    row_count: int


def load_frazeolohichnyi_index(sources_db: Path) -> Fraz2003Index:
    """Load, clean, parse, and index all 2003 dictionary rows from ``sources.db``."""
    conn = open_readonly(sources_db)
    try:
        rows = conn.execute("SELECT id, word, definition FROM frazeolohichnyi ORDER BY id").fetchall()
    finally:
        conn.close()

    # Deduplicate by cleaned article text while keeping ALL row_ids and headwords
    text_to_article_id: dict[str, int] = {}
    row_ids_by_art: dict[int, list[int]] = collections.defaultdict(list)
    headwords_by_art: dict[int, list[str]] = collections.defaultdict(list)
    clean_text_by_art: dict[int, str] = {}
    next_art_id = 1

    for row_id, raw_word, raw_def in rows:
        row_id_int = int(row_id)
        headwords = clean_frazeolohichnyi_headwords(str(raw_word))
        cleaned_parts = clean_frazeolohichnyi_definition(str(raw_def))
        for art_text in cleaned_parts:
            art_id = text_to_article_id.get(art_text)
            if art_id is None:
                art_id = next_art_id
                next_art_id += 1
                text_to_article_id[art_text] = art_id
                clean_text_by_art[art_id] = art_text
            row_ids_by_art[art_id].append(row_id_int)
            for hw in headwords:
                if hw not in headwords_by_art[art_id]:
                    headwords_by_art[art_id].append(hw)

    articles: dict[int, Fraz2003Article] = {}
    by_exact_word: dict[str, list[int]] = collections.defaultdict(list)
    by_punct_word: dict[str, list[int]] = collections.defaultdict(list)
    by_euph_word: dict[str, list[int]] = collections.defaultdict(list)
    by_bow_word: dict[tuple[str, ...], list[int]] = collections.defaultdict(list)
    by_formula_punct: dict[str, list[int]] = collections.defaultdict(list)
    by_formula_euph: dict[str, list[int]] = collections.defaultdict(list)
    by_formula_bow: dict[tuple[str, ...], list[int]] = collections.defaultdict(list)

    def _add_unique(mapping: dict[Any, list[int]], key: Any, art_id: int) -> None:
        bucket = mapping[key]
        if art_id not in bucket:
            bucket.append(art_id)

    for art_id, art_text in clean_text_by_art.items():
        hws = tuple(headwords_by_art[art_id])
        parsed = parse_idiom_article(
            art_text,
            source_id=FRAZ_2003_SOURCE_ID,
            source_citation=FRAZ_2003_CITATION,
            known_headwords=hws,
        )
        articles[art_id] = Fraz2003Article(
            article_id=art_id,
            row_ids=tuple(row_ids_by_art[art_id]),
            headwords=hws,
            clean_text=art_text,
            parsed=parsed,
        )
        for hw in hws:
            _add_unique(by_exact_word, normalize_idiom_key(hw), art_id)
            np = norm_punct(hw)
            if np:
                _add_unique(by_punct_word, np, art_id)
                ne = norm_euphony(hw)
                _add_unique(by_euph_word, ne, art_id)
                toks = tuple(sorted(ne.split()))
                if len(toks) >= 2 and any(len(t) >= 3 for t in toks):
                    _add_unique(by_bow_word, toks, art_id)

        # Expand headword formula + any embedded sub-variant headwords
        formulas = [parsed.headword_formula]
        for sense in parsed.senses:
            for sv in sense.sub_variants:
                vh = sv.get("variant_headword")
                if isinstance(vh, str) and vh.strip():
                    formulas.append(vh.strip())
        for formula in formulas:
            for variant in expand_headword_formula(formula, known_headwords=hws):
                np = norm_punct(variant)
                if not np:
                    continue
                _add_unique(by_formula_punct, np, art_id)
                ne = norm_euphony(variant)
                _add_unique(by_formula_euph, ne, art_id)
                toks = tuple(sorted(ne.split()))
                if len(toks) >= 2 and any(len(t) >= 3 for t in toks):
                    _add_unique(by_formula_bow, toks, art_id)

    return Fraz2003Index(
        articles=articles,
        by_exact_word=dict(by_exact_word),
        by_punct_word=dict(by_punct_word),
        by_euph_word=dict(by_euph_word),
        by_bow_word=dict(by_bow_word),
        by_formula_punct=dict(by_formula_punct),
        by_formula_euph=dict(by_formula_euph),
        by_formula_bow=dict(by_formula_bow),
        row_count=len(rows),
    )


def _core_text(parsed: ParsedIdiomArticle) -> str:
    """Headword + sense definitions without literary examples, for same-work comparison."""
    parts = [parsed.headword_formula]
    for sense in parsed.senses:
        if sense.sense:
            parts.append(sense.sense)
    return _norm_for_compare(" ".join(parts))


def _senses_only(parsed: ParsedIdiomArticle) -> str:
    return _norm_for_compare(" ".join(s.sense for s in parsed.senses if s.sense))


def _shared_example_quote(ulif_parsed: ParsedIdiomArticle, fraz_parsed: ParsedIdiomArticle) -> bool:
    """Return True if both articles share a verbatim literary example (or 35+ char quote substring)."""
    u_ex = [_norm_for_compare(e.text) for s in ulif_parsed.senses for e in s.examples if len(e.text) >= 25]
    f_ex = [_norm_for_compare(e.text) for s in fraz_parsed.senses for e in s.examples if len(e.text) >= 25]
    for ue in u_ex:
        for fe in f_ex:
            if ue == fe or ue in fe or fe in ue:
                return True
            if len(ue) >= 35 and ue[:35] in fe:
                return True
            if len(fe) >= 35 and fe[:35] in ue:
                return True
    return False


def _classify_pair(
    ulif_parsed: ParsedIdiomArticle,
    fraz_art: Fraz2003Article,
) -> tuple[str, float, float, str]:
    """Compare one ULIF ``div.p_cl`` article against its matched 2003 article."""
    nu = _norm_for_compare(ulif_parsed.clean_text)
    nf = _norm_for_compare(fraz_art.clean_text)
    full_sim = 1.0 if nu == nf else difflib.SequenceMatcher(None, nu, nf).ratio()

    cu = _core_text(ulif_parsed)
    cf = _core_text(fraz_art.parsed)
    core_sim = 1.0 if cu == cf else difflib.SequenceMatcher(None, cu, cf).ratio()

    su = _senses_only(ulif_parsed)
    sf = _senses_only(fraz_art.parsed)
    sense_sim = 1.0 if su == sf else difflib.SequenceMatcher(None, su, sf).ratio()

    hu = _norm_for_compare(ulif_parsed.headword_formula)
    hf = _norm_for_compare(fraz_art.parsed.headword_formula)
    head_sim = 1.0 if hu == hf else difflib.SequenceMatcher(None, hu, hf).ratio()
    best_core = max(core_sim, sense_sim)

    if nu == nf:
        return "identical_text", 1.0, 1.0, "Verbatim identical after typography normalization."
    if cu == cf or (su and su == sf):
        if nu in nf:
            return "same_definition_2003_more_citations", full_sim, best_core, "Identical headword/definition; 2003 carries additional literary citations."
        if nf in nu:
            return "same_definition_ulif_more_citations", full_sim, best_core, "Identical headword/definition; ULIF carries additional text/citations."
        return "same_definition_citation_diff", full_sim, best_core, "Identical definition; literary examples differ in selection or count."
    if best_core >= 0.78 or full_sim >= 0.80:
        return "same_work_minor_editorial_diff", full_sim, best_core, "Same work with minor editorial/register/variant wording difference."
    if head_sim >= 0.80 and _shared_example_quote(ulif_parsed, fraz_art.parsed):
        return "same_work_editorial_revision", full_sim, best_core, "Same work (matching headword and verbatim shared literary citation; editorial gloss/sense revision)."
    if su and sf and (su in sf or sf in su):
        return "same_work_sub_variant_split", full_sim, best_core, "Same work; ULIF splits a sub-variant or sense from the 2003 parent entry."
    return "substantive_difference", full_sim, best_core, "Material difference in headword or sense text."


def prove_ulif_2003_equivalence(
    corpus: UlifPhraseologyCorpus,
    fraz_index: Fraz2003Index,
    *,
    sample_size: int = EQUIVALENCE_SAMPLE_SIZE,
    min_sample_size: int = EQUIVALENCE_SAMPLE_SIZE,
) -> EquivalenceProof:
    """Prove on *sample_size* dual-attested idioms that ULIF and 2003 are the same work.

    ``verified`` requires both ``same_work_rate >= EQUIVALENCE_PASS_THRESHOLD`` and
    at least ``min_sample_size`` evaluated idioms (default 200).
    """
    dual_keys = sorted(set(corpus.first_entry_texts) & set(fraz_index.by_exact_word))
    if not dual_keys:
        return EquivalenceProof(
            sample_size=0,
            total_dual_attested=0,
            same_work_count=0,
            same_work_rate=0.0,
            verified=False,
            mean_full_similarity=0.0,
            median_full_similarity=0.0,
            mean_core_similarity=0.0,
            median_core_similarity=0.0,
            category_counts={},
            cases=[],
        )

    actual_n = min(sample_size, len(dual_keys))
    step = len(dual_keys) / float(actual_n)
    selected_keys = [dual_keys[int(i * step)] for i in range(actual_n)]

    cases: list[EquivalenceCase] = []
    category_counts: dict[str, int] = collections.Counter()
    full_sims: list[float] = []
    core_sims: list[float] = []

    for key in selected_keys:
        u_entry = corpus.first_entry_texts[key]
        u_parsed = parse_idiom_article(
            u_entry.clean_text,
            source_id=ULIF_SOURCE_ID,
            source_citation=ULIF_CITATION,
            known_headwords=(u_entry.option_value,),
        )

        # Pick best matching 2003 article across exact word and formula matches
        cand_ids = list(dict.fromkeys([
            *fraz_index.by_exact_word[key],
            *fraz_index.by_formula_punct.get(norm_punct(u_entry.option_value), []),
        ]))
        best: tuple[int, str, float, float, str] | None = None
        for art_id in cand_ids:
            cat, fsim, csim, summary = _classify_pair(u_parsed, fraz_index.articles[art_id])
            if best is None or (csim, fsim) > (best[3], best[2]):
                best = (art_id, cat, fsim, csim, summary)
        assert best is not None
        art_id, cat, fsim, csim, summary = best
        category_counts[cat] += 1
        full_sims.append(fsim)
        core_sims.append(csim)
        cases.append(
            EquivalenceCase(
                idiom_key=key,
                display_name=corpus.idiom_display_names.get(key, u_entry.option_value),
                ulif_entry_key=f"{u_entry.spelling}#{u_entry.homonym_index}",
                fraz_article_id=art_id,
                category=cat,
                full_similarity=fsim,
                core_similarity=csim,
                diff_summary=summary,
            )
        )

    same_work_count = sum(v for k, v in category_counts.items() if k != "substantive_difference")
    same_work_rate = same_work_count / float(actual_n)
    sorted_full = sorted(full_sims)
    sorted_core = sorted(core_sims)

    return EquivalenceProof(
        sample_size=actual_n,
        total_dual_attested=len(dual_keys),
        same_work_count=same_work_count,
        same_work_rate=same_work_rate,
        verified=actual_n >= min_sample_size and same_work_rate >= EQUIVALENCE_PASS_THRESHOLD,
        mean_full_similarity=sum(full_sims) / float(actual_n),
        median_full_similarity=sorted_full[actual_n // 2],
        mean_core_similarity=sum(core_sims) / float(actual_n),
        median_core_similarity=sorted_core[actual_n // 2],
        category_counts=dict(category_counts),
        cases=cases,
    )


@dataclass(frozen=True)
class MatchedIdiomRecord:
    idiom_key: str
    display_name: str
    match_tier: str
    source_id: str | None
    source_citation: str | None
    articles: list[ParsedIdiomArticle] = field(default_factory=list)
    fraz_row_ids: list[int] = field(default_factory=list)
    ulif_response_sha256: str | None = None
    open_reason: str | None = None


def _pick_articles(
    art_ids: list[int],
    fraz_index: Fraz2003Index,
) -> tuple[list[ParsedIdiomArticle], list[int]]:
    arts = [fraz_index.articles[aid].parsed for aid in art_ids]
    rids = sorted({rid for aid in art_ids for rid in fraz_index.articles[aid].row_ids})
    return arts, rids


def match_all_ulif_idioms(
    corpus: UlifPhraseologyCorpus,
    fraz_index: Fraz2003Index,
    *,
    proof: EquivalenceProof,
    fetched_ulif_texts: dict[str, tuple[str, str]] | None = None,
) -> tuple[dict[str, MatchedIdiomRecord], dict[str, int]]:
    """Resolve every ULIF idiom name to its structured text or open status.

    Requires ``proof.verified`` to be True before using 2003 dictionary text; if not
    verified, raises ``RuntimeError`` (Requirement 1 gate).

    ``fetched_ulif_texts`` optionally supplies newly fetched ULIF ``div.p_cl`` texts
    as ``{idiom_key: (clean_text, response_sha256)}``.
    """
    if not proof.verified:
        raise RuntimeError(
            f"2003 equivalence proof failed ({proof.same_work_count}/{proof.sample_size} = "
            f"{proof.same_work_rate:.3f} < {EQUIVALENCE_PASS_THRESHOLD}); refusing to join 2003 text."
        )

    fetched = fetched_ulif_texts or {}
    records: dict[str, MatchedIdiomRecord] = {}
    tier_counts: dict[str, int] = collections.Counter()

    for key in sorted(corpus.idiom_display_names):
        display_name = corpus.idiom_display_names[key]
        np = norm_punct(display_name)
        ne = norm_euphony(display_name)
        bow = tuple(sorted(ne.split()))
        valid_bow = len(bow) >= 2 and any(len(t) >= 3 for t in bow)

        # ULIF's own text goes before the 2003 text, which is joined by name only.
        # Tier 8: ULIF's saved first-idiom div.p_cl
        if key in corpus.first_entry_texts:
            u_ent = corpus.first_entry_texts[key]
            u_art = parse_idiom_article(
                u_ent.clean_text,
                source_id=ULIF_SOURCE_ID,
                source_citation=ULIF_CITATION,
                known_headwords=(display_name, u_ent.option_value),
            )
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="8_ulif_saved_first_entry",
                source_id=ULIF_SOURCE_ID,
                source_citation=ULIF_CITATION,
                articles=[u_art],
                ulif_response_sha256=u_ent.response_sha256,
            )
            tier_counts["8_ulif_saved_first_entry"] += 1
            continue

        # Tier 9: Newly fetched from ULIF (if provided)
        if key in fetched:
            clean_txt, resp_sha = fetched[key]
            u_art = parse_idiom_article(
                clean_txt,
                source_id=ULIF_SOURCE_ID,
                source_citation=ULIF_CITATION,
                known_headwords=(display_name,),
            )
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="9_ulif_fetched",
                source_id=ULIF_SOURCE_ID,
                source_citation=ULIF_CITATION,
                articles=[u_art],
                ulif_response_sha256=resp_sha,
            )
            tier_counts["9_ulif_fetched"] += 1
            continue

        # Tier 1: Exact 2003 word match
        if key in fraz_index.by_exact_word:
            arts, rids = _pick_articles(fraz_index.by_exact_word[key], fraz_index)
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="1_exact_2003_word",
                source_id=FRAZ_2003_SOURCE_ID,
                source_citation=FRAZ_2003_CITATION,
                articles=arts,
                fraz_row_ids=rids,
            )
            tier_counts["1_exact_2003_word"] += 1
            continue

        # Tier 2: Punctuation / dash / whitespace variant of 2003 word
        if np in fraz_index.by_punct_word:
            arts, rids = _pick_articles(fraz_index.by_punct_word[np], fraz_index)
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="2_punct_2003_word",
                source_id=FRAZ_2003_SOURCE_ID,
                source_citation=FRAZ_2003_CITATION,
                articles=arts,
                fraz_row_ids=rids,
            )
            tier_counts["2_punct_2003_word"] += 1
            continue

        # Tier 3: Euphony variant (в/у, і/й/та, з/із/зі, ні/ані, у-/в-) of 2003 word
        if ne in fraz_index.by_euph_word:
            arts, rids = _pick_articles(fraz_index.by_euph_word[ne], fraz_index)
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="3_euphony_2003_word",
                source_id=FRAZ_2003_SOURCE_ID,
                source_citation=FRAZ_2003_CITATION,
                articles=arts,
                fraz_row_ids=rids,
            )
            tier_counts["3_euphony_2003_word"] += 1
            continue

        # Tier 4: Exact expanded headword formula (brackets, parens, slashes, sub-variants)
        if np in fraz_index.by_formula_punct:
            arts, rids = _pick_articles(fraz_index.by_formula_punct[np], fraz_index)
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="4_formula_variant",
                source_id=FRAZ_2003_SOURCE_ID,
                source_citation=FRAZ_2003_CITATION,
                articles=arts,
                fraz_row_ids=rids,
            )
            tier_counts["4_formula_variant"] += 1
            continue

        # Tier 5: Euphony-normalized expanded headword formula
        if ne in fraz_index.by_formula_euph:
            arts, rids = _pick_articles(fraz_index.by_formula_euph[ne], fraz_index)
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="5_formula_euphony",
                source_id=FRAZ_2003_SOURCE_ID,
                source_citation=FRAZ_2003_CITATION,
                articles=arts,
                fraz_row_ids=rids,
            )
            tier_counts["5_formula_euphony"] += 1
            continue

        # Tier 6: Guarded word-order permutation (only when unambiguous: 1 unique 2003 article)
        if valid_bow and bow in fraz_index.by_bow_word and len(fraz_index.by_bow_word[bow]) == 1:
            arts, rids = _pick_articles(fraz_index.by_bow_word[bow], fraz_index)
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="6_word_order_2003_word",
                source_id=FRAZ_2003_SOURCE_ID,
                source_citation=FRAZ_2003_CITATION,
                articles=arts,
                fraz_row_ids=rids,
            )
            tier_counts["6_word_order_2003_word"] += 1
            continue

        if valid_bow and bow in fraz_index.by_formula_bow and len(fraz_index.by_formula_bow[bow]) == 1:
            arts, rids = _pick_articles(fraz_index.by_formula_bow[bow], fraz_index)
            records[key] = MatchedIdiomRecord(
                idiom_key=key,
                display_name=display_name,
                match_tier="7_word_order_formula",
                source_id=FRAZ_2003_SOURCE_ID,
                source_citation=FRAZ_2003_CITATION,
                articles=arts,
                fraz_row_ids=rids,
            )
            tier_counts["7_word_order_formula"] += 1
            continue

        # Still open: record honestly with reason
        records[key] = MatchedIdiomRecord(
            idiom_key=key,
            display_name=display_name,
            match_tier="open",
            source_id=None,
            source_citation=None,
            articles=[],
            open_reason="not_in_2003_dictionary_and_not_saved_first_ulif_entry",
        )
        tier_counts["open"] += 1

    return records, dict(tier_counts)
