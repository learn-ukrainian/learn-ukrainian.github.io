"""Extract ULIF phraseology links, saved first-idiom texts, and homonym assignments.

Reads:
- ``/var/lib/machinery/batch_state/ulif-walk/state/ledger.sqlite`` (``responses`` where
  ``tab_kind='phraseology'``)
- ``data/lexicon/cache/ulif_raw.sqlite`` (zstd-compressed raw DictUA HTML responses,
  verified/decompressed via ``scripts.lexicon.ulif_raw_cache``)
- ``data/sources.db`` (``ulif_dictua_entries`` for homonym metadata)

Implements Requirement 4 (word ownership and homonyms). ULIF opens each phraseology page
from one numbered entry, so ``spelling#homonym_index`` says which entry a link belongs to.
``place_links`` then tests that link against the stressed forms of all entries and answers
``card``, or ``wait`` with the reason. It never moves a link to another entry.
"""

from __future__ import annotations

import collections
import html
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from lu_machinery.lib.readonly_sqlite import open_readonly

from scripts.atlas.ulif_idioms.clean import ACUTE, clean_ulif_pcl_html
from scripts.lexicon import ulif_raw_cache

_SELECT_PHRAS_RE = re.compile(r"<select[^>]*phras_lb[^>]*>(.*?)</select>", re.DOTALL | re.IGNORECASE)
_OPTION_RE = re.compile(r"<option([^>]*)>(.*?)</option>", re.DOTALL | re.IGNORECASE)
_PCL_DIV_RE = re.compile(r"""<div[^>]*class=["']p_cl["'][^>]*>(.*?)</div>""", re.DOTALL | re.IGNORECASE)
_MULTI_SPACE_RE = re.compile(r"\s+")
_MULTI_ACUTE_RE = re.compile(r"\u0301+")
_WORD_RE = re.compile(r"[а-яіїєґ'\u0301-]+")
_VOWELS = frozenset("аеєиіїоуюя")
_SQL_BATCH = 900

StressedWord = tuple[str, frozenset[int]]
FormStresses = dict[str, set[frozenset[int]]]


def normalize_idiom_key(name: str) -> str:
    """Canonical unstressed key for joining ULIF idiom names (apostrophe-normalized)."""
    text = unicodedata.normalize("NFC", html.unescape(name))
    text = text.replace(ACUTE, "").replace("’", "'").replace("ʼ", "'")
    return _MULTI_SPACE_RE.sub(" ", text).strip(" .,").lower()


def clean_option_display(raw_option: str) -> str:
    """Clean one ``<option>`` display label while preserving exact ULIF stress."""
    text = unicodedata.normalize("NFC", html.unescape(raw_option))
    text = _MULTI_ACUTE_RE.sub(ACUTE, text)
    return _MULTI_SPACE_RE.sub(" ", text).strip()


@dataclass(frozen=True)
class UlifWordEntry:
    spelling: str
    homonym_index: int
    entry_key: str
    canonical_headword: str
    grammatical_label: str
    sense_gloss: str
    entry_id: int = 0


@dataclass(frozen=True)
class UlifIdiomLink:
    spelling: str
    homonym_index: int
    entry_key: str
    option_order: int
    option_value: str
    idiom_key: str
    place: str = "wait"
    wait_reason: str | None = "not_checked"

    def to_dict(self) -> dict[str, Any]:
        return {
            "spelling": self.spelling,
            "homonym_index": self.homonym_index,
            "entry_key": self.entry_key,
            "option_order": self.option_order,
            "option_value": self.option_value,
            "idiom_key": self.idiom_key,
            "place": self.place,
            "wait_reason": self.wait_reason,
        }


@dataclass(frozen=True)
class UlifFirstEntryText:
    idiom_key: str
    option_value: str
    spelling: str
    homonym_index: int
    response_sha256: str
    clean_text: str


@dataclass
class UlifPhraseologyCorpus:
    page_count: int
    missing_raw_count: int
    total_links: int
    idiom_display_names: dict[str, str]
    idiom_all_display_variants: dict[str, list[str]]
    first_entry_texts: dict[str, UlifFirstEntryText]
    raw_links: list[UlifIdiomLink]
    word_entries: dict[str, UlifWordEntry]
    homonyms_by_spelling: dict[str, list[UlifWordEntry]]
    missing_raw_entries: list[str] = field(default_factory=list)


def parse_phraseology_page_html(page_html: str) -> tuple[list[tuple[str, bool]], str | None]:
    """Parse ``phras_lb`` options and ``div.p_cl`` text from one DictUA phraseology HTML page."""
    options: list[tuple[str, bool]] = []
    sel_m = _SELECT_PHRAS_RE.search(page_html)
    if sel_m is not None:
        for opt_m in _OPTION_RE.finditer(sel_m.group(1)):
            attrs, body = opt_m.group(1), opt_m.group(2)
            label = clean_option_display(body)
            if not label:
                continue
            selected = "selected" in attrs.lower()
            options.append((label, selected))

    pcl_m = _PCL_DIV_RE.search(page_html)
    pcl_text = clean_ulif_pcl_html(pcl_m.group(1)) if pcl_m is not None else None
    return options, pcl_text if pcl_text else None


def load_ulif_word_entries(sources_db: Path) -> tuple[dict[str, UlifWordEntry], dict[str, list[UlifWordEntry]]]:
    """Load homonym metadata from ``sources.db:ulif_dictua_entries``."""
    conn = open_readonly(sources_db)
    try:
        rows = conn.execute(
            "SELECT normalized_query, homonym_index, canonical_headword, grammatical_label, sense_gloss, id "
            "FROM ulif_dictua_entries ORDER BY normalized_query, homonym_index"
        ).fetchall()
    finally:
        conn.close()

    by_key: dict[str, UlifWordEntry] = {}
    by_spelling: dict[str, list[UlifWordEntry]] = collections.defaultdict(list)
    for sp, hi, head, gram, gloss, entry_id in rows:
        key = f"{sp}#{hi}"
        entry = UlifWordEntry(
            spelling=str(sp),
            homonym_index=int(hi),
            entry_key=key,
            canonical_headword=str(head or ""),
            grammatical_label=str(gram or ""),
            sense_gloss=str(gloss or ""),
            entry_id=int(entry_id),
        )
        by_key[key] = entry
        by_spelling[entry.spelling].append(entry)
    return by_key, dict(by_spelling)


def extract_ulif_phraseology(
    *,
    ledger_db: Path,
    raw_cache_db: Path,
    sources_db: Path,
) -> UlifPhraseologyCorpus:
    """Extract all saved ULIF phraseology pages, links, and first-idiom bodies."""
    word_entries, homonyms_by_spelling = load_ulif_word_entries(sources_db)

    led_conn = open_readonly(ledger_db)
    raw_conn = open_readonly(raw_cache_db)
    try:
        zdict = ulif_raw_cache.load_dictionary(raw_conn)
        rows = led_conn.execute(
            "SELECT spelling, homonym_index, response_sha256 "
            "FROM responses WHERE tab_kind='phraseology' "
            "ORDER BY spelling, homonym_index, id"
        ).fetchall()

        idiom_display_names: dict[str, str] = {}
        idiom_all_variants: dict[str, list[str]] = collections.defaultdict(list)
        first_entry_texts: dict[str, UlifFirstEntryText] = {}
        raw_links: list[UlifIdiomLink] = []
        missing_raw = 0
        missing_raw_entries: list[str] = []
        seen_pages: set[tuple[str, int]] = set()

        for sp, hi, sha in rows:
            sp_str = str(sp)
            hi_int = int(hi)
            page_key = (sp_str, hi_int)
            if page_key in seen_pages:
                continue
            seen_pages.add(page_key)
            entry_key = f"{sp_str}#{hi_int}"

            blob_row = raw_conn.execute(
                f"SELECT body FROM {ulif_raw_cache.RAW_TABLE} WHERE response_sha256 = ?",
                (str(sha),),
            ).fetchone()
            if blob_row is None:
                missing_raw += 1
                missing_raw_entries.append(entry_key)
                continue
            body_bytes = ulif_raw_cache.decode_body(str(sha), bytes(blob_row[0]), raw_conn, dictionary=zdict)
            page_html = body_bytes.decode("utf-8", "replace")
            options, pcl_text = parse_phraseology_page_html(page_html)
            if not options:
                missing_raw += 1
                missing_raw_entries.append(entry_key)
                continue
            for order_idx, (opt_label, _selected) in enumerate(options, start=1):
                key = normalize_idiom_key(opt_label)
                if key not in idiom_display_names:
                    idiom_display_names[key] = opt_label
                if opt_label not in idiom_all_variants[key]:
                    idiom_all_variants[key].append(opt_label)
                raw_links.append(
                    UlifIdiomLink(
                        spelling=sp_str,
                        homonym_index=hi_int,
                        entry_key=entry_key,
                        option_order=order_idx,
                        option_value=opt_label,
                        idiom_key=key,
                    )
                )

            if pcl_text:
                selected_opts = [lbl for lbl, is_sel in options if is_sel]
                shown_opt = selected_opts[0] if selected_opts else options[0][0]
                shown_key = normalize_idiom_key(shown_opt)
                if shown_key not in first_entry_texts:
                    first_entry_texts[shown_key] = UlifFirstEntryText(
                        idiom_key=shown_key,
                        option_value=shown_opt,
                        spelling=sp_str,
                        homonym_index=hi_int,
                        response_sha256=str(sha),
                        clean_text=pcl_text,
                    )
    finally:
        led_conn.close()
        raw_conn.close()

    return UlifPhraseologyCorpus(
        page_count=len(seen_pages) - missing_raw,
        missing_raw_count=missing_raw,
        total_links=len(raw_links),
        idiom_display_names=idiom_display_names,
        idiom_all_display_variants=dict(idiom_all_variants),
        first_entry_texts=first_entry_texts,
        raw_links=raw_links,
        word_entries=word_entries,
        homonyms_by_spelling=homonyms_by_spelling,
        missing_raw_entries=missing_raw_entries,
    )


def _lower_stressed(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace("’", "'").replace("ʼ", "'").lower()
    return _MULTI_ACUTE_RE.sub(ACUTE, text)


def _split_stress(word: str) -> StressedWord:
    """Return the plain word and its stressed positions; a one-vowel word tells nothing by its stress."""
    plain, stressed = "", set()
    for char in word:
        if char == ACUTE:
            stressed.add(len(plain) - 1)
        else:
            plain += char
    return plain, frozenset(stressed if sum(c in _VOWELS for c in plain) > 1 else ())


def _idiom_words(idiom: str) -> set[StressedWord]:
    """Words of an idiom with their stress; a hyphenated word counts whole and in its parts."""
    found = _WORD_RE.findall(_lower_stressed(idiom))
    parts = {part.strip("'-") for word in found for part in (word, *word.split("-"))}
    return {_split_stress(part) for part in parts if part}


def _fit(words: set[StressedWord], forms: FormStresses) -> int:
    """2: a word is a form with agreeing (or unknown) stress; 1: only the letters agree; 0: no form."""
    best = 0
    for plain, stressed in words:
        for form_stressed in forms.get(plain, ()):
            if not stressed or not form_stressed or stressed & form_stressed:
                return 2
            best = 1
    return best


def _select_in(conn: Any, sql: str, values: list[Any]) -> Iterator[Any]:
    for start in range(0, len(values), _SQL_BATCH):
        batch = values[start : start + _SQL_BATCH]
        yield from conn.execute(sql.format(",".join("?" * len(batch))), batch)


def place_links(
    raw_links: list[UlifIdiomLink],
    *,
    homonyms_by_spelling: dict[str, list[UlifWordEntry]],
    sources_db: Path,
    vesum_db: Path,
) -> list[UlifIdiomLink]:
    """Answer ``card`` or ``wait`` for every link. The first reason that applies is stored:

    - ``word_not_in_vesum``: the linked word is no VESUM lemma.
    - ``several_entries``: the forms or their stress fit a homonym better than the linked entry,
      or ULIF prints the idiom under several homonyms and the forms do not decide.
    - ``word_not_in_idiom``: no form of the linked word stands in the idiom.
    - ``form_of_another_word``: every form that supports the link also belongs to another word
      with the same stress («і ціни́ нема́» under «цінити»: also a form of «ціна»).
    """
    spellings = sorted({link.spelling for link in raw_links})
    words_of = {name: _idiom_words(name) for name in {link.option_value for link in raw_links}}
    entry_ids = [e.entry_id for sp in spellings for e in homonyms_by_spelling.get(sp, [])]
    forms: dict[int, FormStresses] = collections.defaultdict(lambda: collections.defaultdict(set))
    owners: dict[str, set[tuple[str, frozenset[int]]]] = collections.defaultdict(set)
    vesum_forms: dict[str, set[str]] = collections.defaultdict(set)

    conn = open_readonly(sources_db)
    try:
        for entry_id, form in _select_in(
            conn, "SELECT entry_id, form_stressed FROM ulif_forms WHERE entry_id IN ({})", entry_ids
        ):
            for word in _lower_stressed(form).split():
                plain, stressed = _split_stress(word)
                forms[entry_id][plain].add(stressed)
        # Names are stored with a capital letter, so they do not count as owners of a common word.
        for spelling, form in _select_in(
            conn,
            "SELECT e.normalized_query, f.form_stressed FROM ulif_forms f "
            "JOIN ulif_dictua_entries e ON e.id = f.entry_id WHERE f.form_unstressed IN ({})",
            sorted({plain for words in words_of.values() for plain, _ in words}),
        ):
            plain, stressed = _split_stress(_lower_stressed(form))
            owners[plain].add((spelling, stressed))
    finally:
        conn.close()
    conn = open_readonly(vesum_db)
    try:
        for lemma, form in _select_in(
            conn, "SELECT lemma_folded, word_form FROM forms_all WHERE lemma_folded IN ({})", spellings
        ):
            vesum_forms[lemma].add(form.lower())
    finally:
        conn.close()

    pages: dict[tuple[str, str], set[int]] = collections.defaultdict(set)
    for link in raw_links:
        pages[link.spelling, link.idiom_key].add(link.homonym_index)

    def wait_reason(link: UlifIdiomLink) -> str | None:
        words = words_of[link.option_value]
        entries = homonyms_by_spelling.get(link.spelling, [])
        own = next((forms[e.entry_id] for e in entries if e.homonym_index == link.homonym_index), {})
        fit = _fit(words, own)
        others = [forms[e.entry_id] for e in entries if e.homonym_index != link.homonym_index]
        other_fit = max((_fit(words, other) for other in others), default=0)
        if not vesum_forms[link.spelling]:
            return "word_not_in_vesum"
        printed_twice = len(pages[link.spelling, link.idiom_key]) > 1
        if (printed_twice and not fit == 2 > other_fit) or (own and other_fit > fit):
            return "several_entries"
        if not fit and not any(plain in vesum_forms[link.spelling] for plain, _ in words):
            return "word_not_in_idiom"
        support = [word for word in words if _fit({word}, own)]
        if support and all(
            any(
                spelling != link.spelling and (not stressed or not alien or stressed & alien)
                for spelling, alien in owners[plain]
            )
            for plain, stressed in support
        ):
            return "form_of_another_word"
        return None

    placed: list[UlifIdiomLink] = []
    for link in raw_links:
        reason = wait_reason(link)
        placed.append(replace(link, place="wait" if reason else "card", wait_reason=reason))
    return placed
