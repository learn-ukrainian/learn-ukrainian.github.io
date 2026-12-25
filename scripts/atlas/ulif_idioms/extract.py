"""Extract ULIF phraseology links, saved first-idiom texts, and homonym assignments.

Reads:
- ``/var/lib/machinery/batch_state/ulif-walk/state/ledger.sqlite`` (``responses`` where
  ``tab_kind='phraseology'``)
- ``data/lexicon/cache/ulif_raw.sqlite`` (zstd-compressed raw DictUA HTML responses,
  verified/decompressed via ``scripts.lexicon.ulif_raw_cache``)
- ``data/sources.db`` (``ulif_dictua_entries`` for homonym metadata)

Implements Requirement 4 (word ownership and homonyms):
- Each idiom belongs to the word(s) ULIF links it to in ``phras_lb``.
- ULIF's ledger already ties each phraseology page to ``(spelling, homonym_index)``.
- Where multiple homonyms share a spelling:
  1. If ULIF places the idiom on a single homonym page AND only that homonym's reading
     (or no other homonym) fits, keep ULIF's own ``spelling#homonym_index`` link.
  2. If ULIF places the SAME idiom on multiple homonym pages of the same spelling
     (e.g. aspect-stress pairs ``ви́кликати`` vs ``виклика́ти``) OR a spelling has
     multiple homonyms with distinct stressed/POS readings and the idiom's stressed
     form/text shows which reading is used, resolve by the reading where the text
     clearly shows it; otherwise keep the idiom at both homonyms and mark it
     ``homonym_ambiguous=True`` with an explicit ``homonym_note``.
"""

from __future__ import annotations

import collections
import html
import re
import unicodedata
from dataclasses import dataclass, field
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


@dataclass(frozen=True)
class UlifIdiomLink:
    spelling: str
    homonym_index: int
    entry_key: str
    option_order: int
    option_value: str
    idiom_key: str
    homonym_ambiguous: bool = False
    homonym_resolution: str = "ulif_direct"
    homonym_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "spelling": self.spelling,
            "homonym_index": self.homonym_index,
            "entry_key": self.entry_key,
            "option_order": self.option_order,
            "option_value": self.option_value,
            "idiom_key": self.idiom_key,
            "homonym_ambiguous": self.homonym_ambiguous,
            "homonym_resolution": self.homonym_resolution,
            "homonym_note": self.homonym_note,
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
            "SELECT normalized_query, homonym_index, canonical_headword, grammatical_label, sense_gloss "
            "FROM ulif_dictua_entries ORDER BY normalized_query, homonym_index"
        ).fetchall()
    finally:
        conn.close()

    by_key: dict[str, UlifWordEntry] = {}
    by_spelling: dict[str, list[UlifWordEntry]] = collections.defaultdict(list)
    for sp, hi, head, gram, gloss in rows:
        key = f"{sp}#{hi}"
        entry = UlifWordEntry(
            spelling=str(sp),
            homonym_index=int(hi),
            entry_key=key,
            canonical_headword=str(head or ""),
            grammatical_label=str(gram or ""),
            sense_gloss=str(gloss or ""),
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


def _stressed_tokens(text: str) -> set[str]:
    """Return lowercase stressed word tokens from *text* (retaining U+0301)."""
    normalized = unicodedata.normalize("NFC", text).replace("’", "'").replace("ʼ", "'")
    normalized = _MULTI_ACUTE_RE.sub(ACUTE, normalized)
    return {tok.lower() for tok in re.findall(r"[а-яіїєґА-ЯІЇЄҐ'\u0301-]+", normalized) if tok}


def _match_homonym_by_stress(
    idiom_text: str,
    candidate_entries: list[UlifWordEntry],
) -> UlifWordEntry | None:
    """If *candidate_entries* have distinct stressed headwords and *idiom_text* contains
    exclusively one of them, return that homonym entry; otherwise return None.
    """
    stressed_heads: dict[str, list[UlifWordEntry]] = collections.defaultdict(list)
    for entry in candidate_entries:
        head = _MULTI_ACUTE_RE.sub(ACUTE, unicodedata.normalize("NFC", entry.canonical_headword)).strip().lower()
        if head and ACUTE in head:
            stressed_heads[head].append(entry)
    if len(stressed_heads) < 2:
        return None

    tokens = _stressed_tokens(idiom_text)
    matched_entries: list[UlifWordEntry] = []
    for head, entries in stressed_heads.items():
        if head in tokens:
            matched_entries.extend(entries)
    if len(matched_entries) == 1:
        return matched_entries[0]
    return None


def resolve_homonym_links(
    raw_links: list[UlifIdiomLink],
    *,
    homonyms_by_spelling: dict[str, list[UlifWordEntry]],
    idiom_texts_by_key: dict[str, str] | None = None,
) -> tuple[list[UlifIdiomLink], dict[str, int]]:
    """Disambiguate homonym word links per Requirement 4.

    Rules:
    1. Start from ULIF's own ``(spelling, homonym_index)`` links.
    2. When the same ``(spelling, idiom_key)`` appears on multiple homonym pages of the
       same spelling (e.g. stress-differentiated aspect pairs like ``ви́кликати`` vs
       ``виклика́ти``):
       - Inspect the stressed ``option_value`` and (if available) cleaned article headword
         text.
       - If the stressed form uniquely identifies one homonym's stressed headword, assign
         the idiom to that homonym (``homonym_resolution="resolved_by_reading"``).
       - Otherwise keep the idiom at every homonym page ULIF linked it to, and mark each
         link ``homonym_ambiguous=True`` (``homonym_resolution="ambiguous_kept_both"``).
    3. When a spelling has only one phraseology page in ULIF, keep ULIF's direct link
       (``homonym_resolution="ulif_direct"``). If the spelling also has other homonyms in
       ``ulif_dictua_entries`` with a DIFFERENT stressed headword and the idiom's stressed
       text exclusively matches one of those other homonyms (never ULIF's page headword),
       mark it ``homonym_ambiguous=True`` with ``homonym_resolution="ulif_direct_cross_reading"``
       without silently severing ULIF's link.
    """
    texts = idiom_texts_by_key or {}
    grouped: dict[tuple[str, str], list[UlifIdiomLink]] = collections.defaultdict(list)
    for link in raw_links:
        grouped[(link.spelling, link.idiom_key)].append(link)

    resolved: list[UlifIdiomLink] = []
    stats: dict[str, int] = collections.Counter()

    for (spelling, idiom_key), raw_group in grouped.items():
        # Deduplicate stress-variant <option> rows that sit on the SAME homonym page
        # (e.g. "і ма́ти не впізна́є" and "і ма́ти не впізнає́" both on мати#1).
        by_homonym: dict[int, UlifIdiomLink] = {}
        for lk in raw_group:
            if lk.homonym_index not in by_homonym:
                by_homonym[lk.homonym_index] = lk
        links = [by_homonym[hi] for hi in sorted(by_homonym)]

        all_homonyms = homonyms_by_spelling.get(spelling, [])
        if len(links) == 1:
            link = links[0]
            # Check if spelling has multiple homonyms with distinct stress and text points elsewhere
            if len(all_homonyms) > 1:
                probe_text = f"{link.option_value} {texts.get(idiom_key, '')[:160]}"
                by_stress = _match_homonym_by_stress(probe_text, all_homonyms)
                if by_stress is not None and by_stress.homonym_index != link.homonym_index:
                    resolved.append(
                        UlifIdiomLink(
                            spelling=link.spelling,
                            homonym_index=link.homonym_index,
                            entry_key=link.entry_key,
                            option_order=link.option_order,
                            option_value=link.option_value,
                            idiom_key=link.idiom_key,
                            homonym_ambiguous=True,
                            homonym_resolution="ulif_direct_cross_reading",
                            homonym_note=(
                                f"ULIF linked to {link.entry_key}, but stressed reading matches "
                                f"{by_stress.entry_key} ({by_stress.canonical_headword}); kept ULIF link and marked."
                            ),
                        )
                    )
                    stats["ulif_direct_cross_reading"] += 1
                    continue
            resolved.append(link)
            stats["ulif_direct"] += 1
            continue

        # Multiple ULIF homonym pages carry the same idiom for this spelling!
        candidate_indices = {lk.homonym_index for lk in links}
        candidates = [e for e in all_homonyms if e.homonym_index in candidate_indices]
        probe_text = " ".join(lk.option_value for lk in links)
        article_head = texts.get(idiom_key, "")[:160]
        # Prefer the option_value stress first (it reflects the specific ULIF link), then article headword.
        chosen = _match_homonym_by_stress(probe_text, candidates)
        if chosen is None and article_head:
            chosen = _match_homonym_by_stress(article_head, candidates)

        # Also check if each homonym page itself had a DIFFERENT stressed option_value
        # (e.g. page #1 has "ви́кликати..." and page #2 has "виклика́ти...")
        per_page_matches: list[UlifIdiomLink] = []
        if chosen is None:
            for lk in links:
                m = _match_homonym_by_stress(lk.option_value, candidates)
                if m is not None and m.homonym_index == lk.homonym_index:
                    per_page_matches.append(lk)

        if chosen is not None:
            winner = next((lk for lk in links if lk.homonym_index == chosen.homonym_index), links[0])
            resolved.append(
                UlifIdiomLink(
                    spelling=winner.spelling,
                    homonym_index=winner.homonym_index,
                    entry_key=winner.entry_key,
                    option_order=winner.option_order,
                    option_value=winner.option_value,
                    idiom_key=winner.idiom_key,
                    homonym_ambiguous=False,
                    homonym_resolution="resolved_by_reading",
                    homonym_note=f"Disambiguated among {sorted(candidate_indices)} by stressed reading {chosen.canonical_headword}.",
                )
            )
            stats["resolved_by_reading"] += 1
        elif len(per_page_matches) == 1:
            winner = per_page_matches[0]
            resolved.append(
                UlifIdiomLink(
                    spelling=winner.spelling,
                    homonym_index=winner.homonym_index,
                    entry_key=winner.entry_key,
                    option_order=winner.option_order,
                    option_value=winner.option_value,
                    idiom_key=winner.idiom_key,
                    homonym_ambiguous=False,
                    homonym_resolution="resolved_by_reading",
                    homonym_note=f"Disambiguated among {sorted(candidate_indices)} by per-page stressed option.",
                )
            )
            stats["resolved_by_reading"] += 1
        else:
            # Ambiguous (or both readings genuinely used, e.g. aspect pair in the same entry): keep both and mark!
            joined_keys = ", ".join(sorted(lk.entry_key for lk in links))
            for lk in links:
                resolved.append(
                    UlifIdiomLink(
                        spelling=lk.spelling,
                        homonym_index=lk.homonym_index,
                        entry_key=lk.entry_key,
                        option_order=lk.option_order,
                        option_value=lk.option_value,
                        idiom_key=lk.idiom_key,
                        homonym_ambiguous=True,
                        homonym_resolution="ambiguous_kept_both",
                        homonym_note=f"Present on multiple homonym pages ({joined_keys}); reading not uniquely one homonym.",
                    )
                )
            stats["ambiguous_kept_both"] += len(links)

    resolved.sort(key=lambda lk: (lk.spelling, lk.homonym_index, lk.option_order, lk.idiom_key))
    return resolved, dict(stats)
