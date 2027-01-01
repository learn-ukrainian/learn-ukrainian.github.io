"""v9 §2.B dictionary allowlist: partitions, senses, government, illustrations, restrictions.

Precedence: official СУМ-20 (unquarantined) → СУМ-20 mirror (served rows, labelled
mirror) → ВТС (`use_role='reference' AND sovietization_risk=0`). Every extracted value
keeps its `table:id [start:end]` locator and the article SHA-256. Nothing is paraphrased:
a definition, frame or illustration is the exact source substring.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Callable
from typing import Any

from scripts.atlas.word_card_meanings import (
    SUPERSCRIPTS,
    mirror_partitions,
    vts_partitions,
    vts_stress,
)

from .sources import ACUTE, plain, split_stress_readings

SOURCE_LABELS = {
    "sum20_articles": "СУМ-20",
    "sum20_mirror_articles": "СУМ-20 (дзеркало slovnyk.me)",
    "slovnyk_me_entries": "ВТС (slovnyk.me)",
}
SOURCE_NAMES = {
    "sum20_articles": "sum20",
    "sum20_mirror_articles": "sum20_mirror",
    "slovnyk_me_entries": "vts",
}
FOOTER = re.compile(r"\s+Джерело:.*$", re.DOTALL)
CASE_WORDS = frozenset({"кого", "чого", "кому", "чому", "що", "чим", "ким", "кім", "чім"})
GOV_TOKENS = CASE_WORDS | frozenset(
    {
        "на",
        "в",
        "у",
        "до",
        "з",
        "із",
        "за",
        "від",
        "про",
        "по",
        "при",
        "над",
        "під",
        "перед",
        "між",
        "через",
        "без",
        "для",
        "і",
        "й",
        "або",
        "та",
        "прям",
        "дод",
        "додатка",
        "спол",
        "інфін",
        "чого-небудь",
        "небудь",
    }
)
FRAME_PREPS = (
    "на",
    "в",
    "у",
    "до",
    "з",
    "із",
    "за",
    "від",
    "про",
    "по",
    "при",
    "над",
    "під",
    "перед",
    "між",
    "через",
    "без",
    "для",
)
GOV_START = re.compile(
    r"(?<![\w\u0301-])(?:(?:" + "|".join(FRAME_PREPS) + r")\s+)?(?:" + "|".join(sorted(CASE_WORDS)) + r")(?![\w\u0301])"
)
PREP_CASES = {"род": "родовим", "дав": "давальним", "знах": "знахідним", "оруд": "орудним", "місц": "місцевим"}
PREP_GOV = re.compile(r"(?<![\w-])(?:з|із|зі)\s+(род|дав|знах|оруд|місц)\.\s*в\.")
PREP_GOV_COMBO = re.compile(
    r"(?<![\w-])(?:з|із|зі)\s+(род|дав|знах|оруд|місц)\.(?:\s*,\s*(род|дав|знах|оруд|місц)\.)?"
    r"\s+і\s+(род|дав|знах|оруд|місц)\.\s*(?:в\.|відмінками)"
)
# Inflectional endings / notes that must never be mistaken for government frames.
INFLECTION_GENDER_AFTER = re.compile(r"^\s*,\s*(?:ч|ж|с|мн)\.")
INFLECTION_HEADER_POS = re.compile(
    r"(?<![\w-])(?:займ|прикм|числ|прийм|спол|част|виг|присл|невідм|недок|док)\."
    r"|(?:^|[ ,;])(?:ч|ж|с|мн)\.(?=[,;\s]|$)"
)
INFLECTION_PREP_NOTE_IN_HDR = re.compile(r"(?<![\w-])(?:після|з|із|зі)\s+прийм\.", re.IGNORECASE)
INFLECTION_PREP_PAREN = re.compile(r"\(\s*з\s+прийм\.[^)]*\)", re.IGNORECASE)
CONJ_WORD_BEFORE = re.compile(r"(?<![\w-])(?:з|із|зі)\s+спол\.\s*(?:[а-яіїєґ'’ʼ-]+,\s*)*$", re.IGNORECASE)
IMPERF_ONLY_QUAL = re.compile(
    r"(?<![\w-])(?:(?:тільки|лише|перев\.)\s+недок\.|недок\.(?!\s+і\s+док\.))",
    re.IGNORECASE,
)
PERF_EXPLICIT_QUAL = re.compile(
    r"(?<![\w-])(?:(?:тільки|лише)\s+док\.|док\.(?!\s+і\s+недок\.))",
    re.IGNORECASE,
)
DOK_DO_REF = re.compile(r"^\s*док\.\s+до\s+([А-ЯІЇЄҐа-яіїєґ'’`\u0301-]+)", re.IGNORECASE)
SUBORD_CLAUSE_STOP = re.compile(
    r"(?:;\s*|\(\s*|(?<![\w-])(?:як|що|щоб|коли|де|куди|звідки|хто|який|яка|яке|які|котрий|чи|"
    r"прот\.|протилежне|див\.)(?![\w'-]))",
    re.IGNORECASE,
)
PREPOSITION_TOKENS = frozenset(
    {
        "в",
        "у",
        "на",
        "до",
        "від",
        "од",
        "з",
        "із",
        "зі",
        "зо",
        "за",
        "під",
        "над",
        "перед",
        "між",
        "через",
        "без",
        "для",
        "про",
        "по",
        "при",
        "біля",
        "коло",
        "після",
        "крім",
        "окрім",
        "проти",
        "серед",
        "навколо",
    }
)
SG_ONLY = re.compile(r"(?:тільки|лише) одн\.")
PL_ONLY = re.compile(r"(?:тільки|лише) мн\.")
# Usage labels of the СУМ-20 and ВТС abbreviation lists that a header may print for the whole homonym
# («КОСА́⁴, и́, ж., діал.»); each is copied verbatim with its locator and shown with the senses.
HEADER_LABEL = re.compile(
    r"(?<![\w-])(?:діал|заст|розм|рідко|книжн|спец|ірон|зневажл|жарт|поет|фольк|уроч|вульг|лайл|арх|іст|офіц"
    r"|канц|фам|пестл|згруб|евф|церк|жарг|прост|бот|зоол|анат|мед|хім|фіз|грам|лінгв|муз|військ|юр|техн|мор|спорт)\."
)
_LABEL_BEFORE_CHAIN = re.compile(r"(?:" + HEADER_LABEL.pattern + r"|ц-с\.|рідко\.?)\s*[,;]?\s*$")
_LABEL_VARIANT_CONJ = re.compile(r"(?<![\w-])(?:і|й|та|або)\s+$")
_LABEL_CHAIN_NEXT = re.compile(
    r"^\s*[,;]\s*(?:"
    + HEADER_LABEL.pattern
    + r"|рідко(?:\.|(?=\s|,|;|$))"
    + r"|(?:ц-с|перен|зменш|збільш|фарм|астр|біол|геогр|геол|ек|етн|мат|міф|політ|психол|рел|с\.-г\.|театр|філос|фін|фото|шах)\.)"
)
_HEADER_LABEL_TAIL_OK = re.compile(
    r"^(?:[.;:]\s*$|[;:]"
    r"|,\s*(?:(?:перех|неперех|безос|невідм)\.|(?:тільки|лише)\s+(?:одн|мн)\.)"
    r"|[А-ЯІЇЄҐ][а-яіїєґ'’ʼ`́])"
)
ATTRIBUTION = re.compile(r"\(([А-ЯІЇЄҐ][^()]{0,70})\)(?=\s*(?:;|\.|//|$))")
WORD = re.compile(r"[А-Яа-яЄєІіЇїҐґ'ʼ’]+")
# Usage notes inside a header/sense that mention another POS («у сполуч. із займ. “я”», «із особ. займ.», «з підсил. част. ж»).
COMBINED_POS_NOTE = re.compile(
    r"(?:(?:також\s+)?(?:у\s+сполуч\.\s+)?)?(?:з|із|зі)\s+"
    r"(?:(?:підсил|особ|присв|вказ|пит|відносн|запереч|означ|неознач|зворот)\.\s+)?"
    r"(?:займ|спол|числ|прийм|част|присл|ім|прикм)\."
)
IN_MEANING_POS = re.compile(r"\bу\s+знач\.\s+(?:[а-яіїєґ'’]+\s+){0,2}(присл|прийм|спол|част|виг|займ|числ|прикм|ім)\.")
IN_MEANING_PREDIC = re.compile(r"\b(?:у\s+знач\.\s+)?(?:присудк\.\s*сл\.|пред\.)")
DERIVED_POS_OPEN = re.compile(r"^\s*(Присл|Прикм|Док|Недок)\.\s+до\b")
POS_ABBREV_MAP = {
    "присл": "adv",
    "прийм": "prep",
    "спол": "conj",
    "част": "part",
    "виг": "intj",
    "займ": "pron",
    "числ": "numr",
    "прикм": "adj",
    "ім": "noun",
    "док": "verb",
    "недок": "verb",
}
MIRROR_HEAD_CAPS = r"[А-ЯІЇЄҐ'’ʼ`́-]+"
MIRROR_EXT_HEADER = re.compile(
    r"(?<!\S)("
    + MIRROR_HEAD_CAPS
    + r")([¹²³⁴⁵⁶⁷⁸⁹]?)"
    + r"(?:"
    + r"(?:\s*\([^()]{1,80}\))?\s*(?=,|\.)"
    + r"|\s+і\s+(?:[а-яіїєґ]+\.?,?\s+){0,4}"
    + MIRROR_HEAD_CAPS
    + r"(?=,)"
    + r"|(?=\s+(?:невідм\.|див\.|"
    + r"(?:діал|заст|розм|рідко|книжн|спец|лінгв|грам|іст|арх|бот|зоол|мед|хім|фіз|муз|військ|юр|техн|мор|спорт)\."
    + r"))"
    + r"|(?:\s*\([^()]{1,80}\))?(?:,\s+(?:[а-яіїєґ]+\.?,?\s+){0,4}"
    + MIRROR_HEAD_CAPS
    + r"){0,4}\s+(?=див\.)"
    + r")"
)
MIRROR_ROMAN_SECTION = re.compile(r"(?<!\S)([IVX]+)\.\s+")
VTS_IMPLICIT_GENITIVE = re.compile(r"^\s*(-[а-яіїєґ'’`́]+),\s*(?:ч|ж|с|мн)\.")
VTS_GLUED_GRAMMAR = re.compile(
    r"^(?:присл\.|прийм\.|спол\.|част\.|виг\.|числ\.|займ\.|невідм\.|-[а-яіїєґ'’`́]+,\s*(?:ч|ж|с|мн)\.|-[ае]\b)"
)
VTS_CROSS_REF_BEFORE = re.compile(
    r"(?:(?<!\w)див\.|(?<!\w)[Тт]е\s+саме,\s*що|(?<!\w)до|(?<!\w)від)\s+[А-Яа-яІіЇїЄєҐґ'’`́-]+\s+$"
)
VTS_HEADER_REDIRECT = re.compile(
    r"^(?:[IVX]+\s+)?(?:\([^()]{1,80}\)\s*,?\s*)?(?:(?:[а-яіїєґ'’`́-]+\.?\s*,?\s+){0,6})?"
    r"(?:[Дд]ив\.|[Тт]е\s+саме,\s*що)\s+([А-Яа-яІіЇїЄєҐґ'’`́-]+)(?:([¹²³⁴⁵⁶⁷⁸⁹])|\s+([IVX]+))?\.?\s*$",
)
MIRROR_PART_REDIRECT = re.compile(
    r"^"
    + MIRROR_HEAD_CAPS
    + r"[¹²³⁴⁵⁶⁷⁸⁹]?(?:\s*\([^()]{1,80}\))?(?:,\s+(?:[а-яіїєґ]+\.?,?\s+){0,4}"
    + MIRROR_HEAD_CAPS
    + r"){0,4}\s+(?:див\.|те\s+саме,\s*що)\s+([А-Яа-яІіЇїЄєҐґ'’`́-]+)(?:([¹²³⁴⁵⁶⁷⁸⁹])|(\d)|\s+([IVX]+))?\.?\s*$",
    re.IGNORECASE,
)
EMPTY_MIRROR_STUB = re.compile(
    r"^\s*\S+\s+(" + MIRROR_HEAD_CAPS + r")(?:\s*,\s*а\s*,\s*е)?\.\s*$",
)
LOWERCASE_DEF_OPEN = re.compile(r"(?<![\w'’-])(?:те\s+саме,\s*що|те\s+ж,\s*що|а\))\s+")
INSERT_DEF_OPEN = re.compile(r"(?<![\w-])у\s+знач\.\s+вставн\.\s*сл\.\s+(?=[а-яіїєґ])")
STRESSED_TOKEN = re.compile(r"(?<![\w'’`-])([А-Яа-яЄєІіЇїҐґ'’ʼ`́-]+)")


def _locator(source: dict[str, Any], start: int, end: int) -> str:
    return f"{source['table']}:{source['id']} [{start}:{end}]"


def _strip_parens(text: str) -> str:
    out: list[str] = []
    depth = 0
    for ch in text:
        if ch == "(":
            if depth == 0:
                out.append(" ")
            depth += 1
        elif ch == ")":
            if depth > 0:
                depth -= 1
        elif depth == 0:
            out.append(ch)
    return "".join(out)


def _grammar_pos(text: str) -> str | None:
    """Explicit dictionary grammar POS, immune to acute marks and «з займ.»/«з спол.» notes."""
    cleaned = COMBINED_POS_NOTE.sub(" ", plain(_strip_parens(text)).replace("`", "").casefold())
    for pattern, pos in (
        (r"\bзайм\.", "pron"),
        (r"\bприсл\.", "adv"),
        (r"\b(?:недок|док)\.", "verb"),
        (r"\bдієприкм\.|\bдієпр\.", "adj"),
        (r"\bприкм\.", "adj"),
        (r"\bчисл\.", "numr"),
        (r"\bприйм\.", "prep"),
        (r"\bспол\.", "conj"),
        (r"\bчаст\.", "part"),
        (r"\bвиг\.", "intj"),
        (r"\bім\.", "noun"),
        (r"\b(?:присудк\.\s*сл\.|пред\.)", "predic"),
        (r"(?:^|[ ,;])-?[ая]\s*,\s*-?[еє](?=[.,;\s]|$)", "adj"),
        (r"(?:^|[ ,;])(?:ч|ж|с|мн)\.(?=[,;\s]|$)", "noun"),
    ):
        if re.search(pattern, cleaned):
            return pos
    return None


def _sense_pos(sense_body: str) -> str | None:
    """Explicit POS printed at the start of one numbered sense (or 'predic' for «у знач. присудк. сл.»)."""
    def_at = _definition_start(sense_body, 0, len(sense_body))
    qualifier = sense_body[:def_at]
    meaning = IN_MEANING_POS.search(plain(qualifier).casefold())
    if meaning:
        return POS_ABBREV_MAP[meaning.group(1)]
    if IN_MEANING_PREDIC.search(plain(qualifier).casefold()):
        return "predic"
    pos = _grammar_pos(qualifier)
    if pos:
        return pos
    derived = DERIVED_POS_OPEN.match(sense_body[def_at:])
    if derived:
        return POS_ABBREV_MAP[derived.group(1).casefold()]
    return None


def _pos_fits(teaching: str | None, printed: set[str | None]) -> bool:
    if teaching is None:
        return True
    labels = printed - {None}
    if "redirect" in labels:
        return False
    return (
        not labels
        or teaching in labels
        or (teaching == "pron" and "adj" in labels)
        or (teaching in ("adv", "noninfl") and "predic" in labels)
    )


def is_empty_stub(source: dict[str, Any]) -> bool:
    """True when a СУМ-20 mirror row prints only a headword (plus optional «а, е.») and footer."""
    if source["table"] != "sum20_mirror_articles":
        return False
    text = source["article_text"]
    footer = FOOTER.search(text)
    body = text[: footer.start()] if footer else text
    return bool(EMPTY_MIRROR_STUB.match(body))


def _trim_span(text: str, start: int, end: int) -> list[int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return [start, end]


def _split_roman_pos_sections(
    text: str, start: int, end: int, head: str, body_start: int
) -> list[dict[str, Any]] | None:
    """Split «ТАК. I. присл. 1. … II. част. …» into one partition per Roman POS section."""
    first = MIRROR_ROMAN_SECTION.match(text, body_start, end)
    if not first or first.group(1) != "I":
        return None
    markers = [first]
    expected_idx = 1
    for match in MIRROR_ROMAN_SECTION.finditer(text, first.end(), end):
        if expected_idx < len(ROMAN_ORDER) and match.group(1) == ROMAN_ORDER[expected_idx]:
            # Only a section marker followed by an explicit POS label starts a new class section.
            peek = text[match.end() : min(end, match.end() + 80)]
            if _sense_pos(peek) is not None:
                markers.append(match)
                expected_idx += 1
    first_pos = _sense_pos(text[first.end() : markers[1].start() if len(markers) > 1 else end])
    if first_pos is None:
        return None
    out: list[dict[str, Any]] = []
    for idx, marker in enumerate(markers):
        sec_start = marker.start()
        sec_end = markers[idx + 1].start() if idx + 1 < len(markers) else end
        sec_pos = _sense_pos(text[marker.end() : sec_end])
        if sec_pos == "predic":
            sec_pos = "adv"
        out.append(
            {
                "partition": marker.group(1),
                "pos": sec_pos,
                "aspect": None,
                "head": head,
                "span": _trim_span(text, sec_start, sec_end),
            }
        )
    return out


def _split_sense_pos_groups(
    source: dict[str, Any], start: int, end: int, head: str, base_partition: str
) -> list[dict[str, Any]] | None:
    """Group consecutive numbered senses by printed POS when an article covers several word classes."""
    text = source["article_text"]
    _, raw = split_senses(source, [start, end])
    if not raw:
        return None
    # Only apply when numbered senses actually exist (split_senses found explicit markers).
    first_marker = sense_markers(source).search(text, start, end)
    if first_marker is None or int(first_marker.group(1)) != raw[0]["number"]:
        return None
    labeled: list[tuple[dict[str, Any], str | None]] = []
    active: str | None = None
    for sense in raw:
        b_start, b_end = sense["body"]
        sub = SUB_SENSE_BREAK.search(text[b_start:b_end])
        main_end = b_start + sub.start() if sub else b_end
        s_pos = _sense_pos(text[b_start:main_end])
        if s_pos == "predic":
            s_pos = active if active == "adv" else "adv"
        elif s_pos is None:
            s_pos = active
        else:
            active = s_pos
        labeled.append((sense, s_pos))
    distinct = {pos for _, pos in labeled if pos is not None}
    if not distinct:
        return None
    groups: list[tuple[str | None, list[dict[str, Any]]]] = []
    for sense, s_pos in labeled:
        if groups and groups[-1][0] == s_pos:
            groups[-1][1].append(sense)
        else:
            groups.append((s_pos, [sense]))
    if len(groups) == 1:
        pos = groups[0][0]
        return [
            {
                "partition": base_partition,
                "pos": pos,
                "aspect": None,
                "head": head,
                "span": _trim_span(text, start, end),
            }
        ]
    out: list[dict[str, Any]] = []
    for idx, (pos, senses_group) in enumerate(groups):
        g_start = start if idx == 0 else senses_group[0]["span"][0]
        g_end = groups[idx + 1][1][0]["span"][0] if idx + 1 < len(groups) else end
        label = (
            f"s{senses_group[0]['number']}"
            if base_partition == "article"
            else f"{base_partition}:s{senses_group[0]['number']}"
        )
        out.append(
            {
                "partition": label,
                "pos": pos,
                "aspect": None,
                "head": head,
                "span": _trim_span(text, g_start, g_end),
            }
        )
    return out


def _mirror_header_matches(text: str, start: int, end: int, spelling: str) -> list[re.Match[str]]:
    """All candidate СУМ-20 mirror homonym headers for `spelling` within [start:end]."""
    hits: list[re.Match[str]] = []
    for match in MIRROR_EXT_HEADER.finditer(text, start, end):
        if _head_key(match.group(1)) != spelling:
            continue
        if match.start() > start:
            # A subsequent homonym header must sit at a sentence boundary.
            if not re.search(r"[.!?]\s+$", text[start : match.start()]):
                continue
            # A single-letter header inside the body must carry a superscript (avoids «“Я, я”!»).
            if len(spelling) == 1 and not match.group(2):
                continue
        hits.append(match)
    return hits


def _mirror_headers_valid(headers: list[re.Match[str]]) -> bool:
    if not headers:
        return False
    if len(headers) == 1:
        return True
    nums = [m.group(2) for m in headers]
    if all(nums):
        if nums[0] in SUPERSCRIPTS:
            offset = SUPERSCRIPTS.index(nums[0])
            if nums == list(SUPERSCRIPTS[offset : offset + len(nums)]):
                return True
        stresses = [m.group(1).lower() for m in headers]
        if len(set(stresses)) >= 2 and all(ACUTE in s for s in stresses):
            grouped: dict[str, list[str]] = {}
            for stress, num in zip(stresses, nums, strict=True):
                grouped.setdefault(stress, []).append(num)
            if all(g == list(SUPERSCRIPTS[: len(g)]) for g in grouped.values()):
                return True
        return False
    if all(not n for n in nums):
        # Unnumbered multiple headers must all carry distinct explicit stresses.
        stresses = [m.group(1).lower() for m in headers]
        return all(ACUTE in s for s in stresses) and len(set(stresses)) == len(stresses)
    # Numbered sequence followed by a distinct-stress unnumbered entry (e.g. КОСА́¹..⁴ + КО́СА).
    numbered = [m for m in headers if m.group(2)]
    unnumbered = [m for m in headers if not m.group(2)]
    if numbered and unnumbered and [m.group(2) for m in numbered] == list(SUPERSCRIPTS[: len(numbered)]):
        last_num_pos = max(headers.index(m) for m in numbered)
        first_unnum_pos = min(headers.index(m) for m in unnumbered)
        num_stresses = {m.group(1).lower() for m in numbered}
        unnum_stresses = [m.group(1).lower() for m in unnumbered]
        if (
            last_num_pos < first_unnum_pos
            and all(ACUTE in s for s in unnum_stresses)
            and len(set(unnum_stresses)) == len(unnum_stresses)
            and not (set(unnum_stresses) & num_stresses)
        ):
            return True
    return False


def _mirror_partitions_extended(source: dict[str, Any], spelling: str) -> list[dict[str, Any]]:
    text = source["article_text"]
    lookup = re.match(rf"\s*{re.escape(source['headword'])}\s+", text, re.IGNORECASE)
    start = lookup.end() if lookup else 0
    footer = FOOTER.search(text, start)
    end = footer.start() if footer else len(text)
    if is_empty_stub(source):
        return []
    headers = _mirror_header_matches(text, start, end, spelling)
    if not headers or headers[0].start() != start or not _mirror_headers_valid(headers):
        return []
    out: list[dict[str, Any]] = []
    for idx, header in enumerate(headers):
        h_start = header.start()
        h_end = headers[idx + 1].start() if idx + 1 < len(headers) else end
        trimmed = _trim_span(text, h_start, h_end)
        segment = text[trimmed[0] : trimmed[1]]
        head_raw = header.group(1)
        head = plain(head_raw.lower()) if ACUTE not in head_raw else head_raw.lower()
        base_label = header.group(1) + header.group(2) if len(headers) > 1 else "article"
        # Rule M4: redirect-only homonym header («ТА¹ див. той.», «У² (В), рідко УВ, УВІ́ див. в².»).
        redir_m = MIRROR_PART_REDIRECT.match(segment)
        if redir_m:
            hom = redir_m.group(2) or redir_m.group(3) or redir_m.group(4)
            out.append(
                {
                    "partition": base_label,
                    "pos": "redirect",
                    "aspect": None,
                    "head": head,
                    "span": trimmed,
                    "redirect_to": _head_key(redir_m.group(1)),
                    "redirect_homonym": hom,
                }
            )
            continue
        # Rule M2: period-terminated headword («ПО́КИ. 1. присл.», «ТАК. I. присл.», «УЖЕ́ (ВЖЕ). 1. присл.»).
        period_m = re.match(
            r"^" + MIRROR_HEAD_CAPS + r"[¹²³⁴⁵⁶⁷⁸⁹]?(?:\s*\([^()]{1,80}\))?\.\s+",
            segment,
        )
        if period_m:
            body_offset = trimmed[0] + period_m.end()
            if body_offset >= trimmed[1]:
                continue
            roman_parts = _split_roman_pos_sections(text, trimmed[0], trimmed[1], head, body_offset)
            if roman_parts:
                out.extend(roman_parts)
                continue
            sense_parts = _split_sense_pos_groups(source, trimmed[0], trimmed[1], head, base_label)
            if sense_parts:
                out.extend(sense_parts)
                continue
            unnum_pos = _sense_pos(text[body_offset : trimmed[1]])
            if unnum_pos == "predic":
                unnum_pos = "adv"
            out.append(
                {
                    "partition": base_label,
                    "pos": unnum_pos,
                    "aspect": None,
                    "head": head,
                    "span": trimmed,
                }
            )
            continue
        # Rules M1 & M3: comma header (incl. variants) or space header («ХО́БІ невідм., с.», «НЕІСТО́ТА лінгв.»).
        (hdr_start, hdr_end), raw_senses = split_senses(source, trimmed)
        hdr_text = text[hdr_start:hdr_end]
        pos = _grammar_pos(hdr_text)
        aspect = (
            "imperf"
            if re.search(r"(?<![\w-])недок\.", hdr_text.casefold())
            else "perf"
            if re.search(r"(?<![\w-])док\.", hdr_text.casefold())
            else None
        )
        # Verb headers with «; мн. ...» whose aspect is printed as «Док. до ...» / «Недок. до ...».
        if aspect is None and raw_senses:
            body_open = text[raw_senses[0]["body"][0] : raw_senses[0]["body"][1]]
            derived = DERIVED_POS_OPEN.match(body_open)
            if derived and derived.group(1).casefold() in ("док", "недок"):
                pos = "verb"
                aspect = "perf" if derived.group(1).casefold() == "док" else "imperf"
        if pos is None:
            sense_parts = _split_sense_pos_groups(source, trimmed[0], trimmed[1], head, base_label)
            if sense_parts:
                out.extend(sense_parts)
                continue
        out.append(
            {
                "partition": base_label,
                "pos": pos,
                "aspect": aspect,
                "head": head,
                "span": trimmed,
            }
        )
    return out


def _vts_roman_markers(text: str, start: int, end: int) -> list[re.Match[str]]:
    """Top-level Roman homonym markers in a VTS article, excluding parenthetical and cross-reference Romans."""
    candidates: list[re.Match[str]] = []
    depth = 0
    cursor = start
    for match in ROMAN.finditer(text, start, end):
        for ch in text[cursor : match.start()]:
            if ch == "(":
                depth += 1
            elif ch == ")" and depth > 0:
                depth -= 1
        cursor = match.start()
        if depth > 0:
            continue
        before = text[max(start, match.start() - 80) : match.start()]
        if VTS_CROSS_REF_BEFORE.search(before):
            continue
        candidates.append(match)
    if not candidates or candidates[0].group(1) != "I":
        return []
    ordered: list[re.Match[str]] = []
    for match in candidates:
        if len(ordered) < len(ROMAN_ORDER) and match.group(1) == ROMAN_ORDER[len(ordered)]:
            ordered.append(match)
    return ordered


def _vts_extract_head(segment: str, spelling: str, default_head: str) -> tuple[str, str]:
    """Extract an explicit or glued VTS headword from a Roman/article body, returning (head, rest)."""
    body = re.sub(r"^[IVX]+\s+", "", segment)
    first_tok = re.match(r"([А-Яа-яІіЇїЄєҐґ'’`́-]+)", body)
    if not first_tok:
        return default_head, body
    tok = first_tok.group(1)
    # Full headword or hyphen-joined inflection («зах`ідний-а»).
    stressed = vts_stress(tok)
    cut = len(tok)
    while _head_key(stressed) != spelling and "-" in stressed:
        stressed = stressed.rsplit("-", 1)[0]
        cut = tok.rfind("-", 0, cut)
    if _head_key(stressed) == spelling:
        return _vts_head(tok[:cut]), body[cut:]
    # Glued stressed headword + grammar/form («з`аразприсл.», «вон`аїї»).
    for pos in range(len(spelling), len(tok)):
        prefix = vts_stress(tok[:pos])
        if _head_key(prefix) == spelling and ACUTE in prefix:
            tail = body[pos:]
            if VTS_GLUED_GRAMMAR.match(tail) or _grammar_pos(tail.split("1》", 1)[0]) is not None:
                return prefix.lower(), tail
    return default_head, body


def _vts_partitions_extended(source: dict[str, Any], spelling: str) -> list[dict[str, Any]]:
    text = source["article_text"]
    footer = FOOTER.search(text)
    end = footer.start() if footer else len(text)
    lookup = re.match(rf"\s*{re.escape(spelling)}\s+", text[:end], re.IGNORECASE)
    if not lookup:
        return []
    after_lookup = lookup.end()
    # Optional pre-Roman stressed headword («кава ка́ва I -и, ж.»).
    default_head = spelling
    roman_start = after_lookup
    pre_head = re.match(r"([А-Яа-яІіЇїЄєҐґ'’`́-]+)\s+(?=I\s)", text[after_lookup:end])
    if pre_head and _head_key(pre_head.group(1)) == spelling:
        default_head = _vts_head(pre_head.group(1))
        roman_start = after_lookup + pre_head.end()
    markers = _vts_roman_markers(text, roman_start, end)
    # Rule V3: Roman homonym partitions (must begin right at roman_start).
    if markers and not text[roman_start : markers[0].start()].strip():
        out: list[dict[str, Any]] = []
        for idx, marker in enumerate(markers):
            p_start = marker.start()
            p_end = markers[idx + 1].start() if idx + 1 < len(markers) else end
            trimmed = _trim_span(text, p_start, p_end)
            segment = text[trimmed[0] : trimmed[1]]
            redir_m = VTS_HEADER_REDIRECT.match(segment)
            if redir_m:
                hom = redir_m.group(2) or redir_m.group(3)
                out.append(
                    {
                        "partition": marker.group(1),
                        "pos": "redirect",
                        "aspect": None,
                        "head": default_head,
                        "span": trimmed,
                        "redirect_to": _head_key(redir_m.group(1)),
                        "redirect_homonym": hom,
                    }
                )
                continue
            head, rest = _vts_extract_head(segment, spelling, default_head)
            hdr_part = rest.split("1》", 1)[0]
            def_at = _definition_start(hdr_part, 0, len(hdr_part))
            hdr_prefix = hdr_part[:def_at]
            pos = _grammar_pos(hdr_prefix)
            if pos is None and IN_MEANING_PREDIC.search(plain(hdr_prefix).casefold()):
                pos = "adv"
            aspect = (
                "imperf"
                if re.search(r"(?<![\w-])недок\.", hdr_prefix.casefold())
                else "perf"
                if re.search(r"(?<![\w-])док\.", hdr_prefix.casefold())
                else None
            )
            if pos is None:
                sense_parts = _split_sense_pos_groups(source, trimmed[0], trimmed[1], head, marker.group(1))
                if sense_parts:
                    out.extend(sense_parts)
                    continue
            out.append(
                {
                    "partition": marker.group(1),
                    "pos": pos,
                    "aspect": aspect,
                    "head": head,
                    "span": trimmed,
                }
            )
        return out
    # Rule V1: implicit headword + hyphenated genitive suffix and gender/мн. («дуб -а, ч.», «українці -ів, мн.»).
    tail = text[after_lookup:end]
    gen_m = VTS_IMPLICIT_GENITIVE.match(tail)
    if gen_m:
        trimmed = _trim_span(text, 0, end)
        return [
            {
                "partition": "article",
                "pos": "noun",
                "aspect": None,
                "head": spelling,
                "genitive": _head_key(gen_m.group(1)),
                "implicit_head": True,
                "span": trimmed,
            }
        ]
    # Rules V2 & V4: implicit or repeated headword with explicit POS header or sense-level POS.
    head, rest = _vts_extract_head(tail, spelling, spelling)
    trimmed = _trim_span(text, 0, end)
    hdr_part = rest.split("1》", 1)[0]
    def_at = _definition_start(hdr_part, 0, len(hdr_part))
    hdr_prefix = hdr_part[:def_at]
    # Check numbered class sections («так 1. присл. 1》 … 2. част. …») or sense-level POS first if header has no POS.
    pos = _grammar_pos(hdr_prefix)
    if pos is None:
        sense_parts = _split_sense_pos_groups(source, trimmed[0], trimmed[1], head, "article")
        if sense_parts:
            return sense_parts
        unnum_pos = _sense_pos(rest)
        if unnum_pos == "predic":
            unnum_pos = "adv"
        if unnum_pos is not None:
            return [
                {
                    "partition": "article",
                    "pos": unnum_pos,
                    "aspect": None,
                    "head": head,
                    "span": trimmed,
                }
            ]
        return []
    aspect = (
        "imperf"
        if re.search(r"(?<![\w-])недок\.", hdr_prefix.casefold())
        else "perf"
        if re.search(r"(?<![\w-])док\.", hdr_prefix.casefold())
        else None
    )
    return [
        {
            "partition": "article",
            "pos": pos,
            "aspect": aspect,
            "head": head,
            "span": trimmed,
        }
    ]


def _has_distinct_primary_sense_pos(source: dict[str, Any], span: list[int]) -> bool:
    """True when at least two numbered senses print distinct primary grammar POS labels (e.g. `1》 спол.` vs `2》 присл.`)."""
    text = source["article_text"]
    _, raw = split_senses(source, span)
    if len(raw) < 2:
        return False
    first_marker = sense_markers(source).search(text, span[0], span[1])
    if first_marker is None or int(first_marker.group(1)) != raw[0]["number"]:
        return False
    primary: set[str] = set()
    for sense in raw:
        b_start, b_end = sense["body"]
        sub = SUB_SENSE_BREAK.search(text[b_start:b_end])
        main_end = b_start + sub.start() if sub else b_end
        segment = text[b_start:main_end]
        def_at = _definition_start(segment, 0, len(segment))
        qualifier = segment[:def_at]
        if IN_MEANING_POS.search(plain(qualifier).casefold()):
            continue
        pos = _grammar_pos(qualifier)
        if pos and pos != "predic":
            primary.add(pos)
    return len(primary) >= 2


def partitions(source: dict[str, Any], spelling: str) -> list[dict[str, Any]]:
    """Source-local homonym partitions; [] means the article stays unresolved."""
    text = source["article_text"]
    if source["table"] == "sum20_articles":
        footer = FOOTER.search(text)
        span = _trim_span(text, 0, footer.start() if footer else len(text))
        (h_start, h_end), _ = split_senses(source, span)
        hdr_text = text[h_start:h_end]
        head = ""
        lead = re.match(r"\s*(" + MIRROR_HEAD_CAPS + r")", hdr_text)
        if lead and _head_key(lead.group(1)) == spelling:
            raw_head = lead.group(1)
            head = raw_head.replace("’", "'").lower() if ACUTE in raw_head else plain(raw_head.lower())
        pos = _grammar_pos(hdr_text)
        aspect: str | None = None
        if not re.search(r"(?<![\w-])(?:недок\.\s+і\s+док\.|док\.\s+і\s+недок\.)", hdr_text.casefold()):
            heads = aspect_heads(source, (h_start, h_end))
            own_aspects: set[str] = {
                ah["aspect"] for ah in heads if ah["head"] == spelling and isinstance(ah.get("aspect"), str)
            }
            if len(own_aspects) == 1:
                aspect = next(iter(own_aspects))
            elif not heads:
                has_imperf = bool(re.search(r"(?<![\w-])недок\.", hdr_text.casefold()))
                has_perf = bool(re.search(r"(?<![\w-])док\.", hdr_text.casefold()))
                if has_imperf != has_perf:
                    aspect = "imperf" if has_imperf else "perf"
        return [
            {
                "partition": "article",
                "pos": pos,
                "aspect": aspect,
                "head": head,
                "span": span,
            }
        ]
    if source["table"] == "sum20_mirror_articles":
        existing = mirror_partitions({"headword": source["headword"], "article_text": text}, spelling, a1_rules=True)
        if existing:
            # Preserve exact existing behavior whenever no additional header was missed (e.g. «ТЕ́ПЛО.» after «ТЕПЛО́,»).
            lookup = re.match(rf"\s*{re.escape(source['headword'])}\s+", text, re.IGNORECASE)
            start = lookup.end() if lookup else 0
            footer = FOOTER.search(text, start)
            end = footer.start() if footer else len(text)
            ext_headers = _mirror_header_matches(text, start, end, spelling)
            if len(ext_headers) <= len(existing):
                return existing
        return _mirror_partitions_extended(source, spelling)
    existing = vts_partitions(text, spelling, a1_rules=True)
    if existing:
        if len(existing) == 1:
            (h_start, h_end), _ = split_senses(source, existing[0]["span"])
            if _grammar_pos(text[h_start:h_end]) is None and (
                existing[0].get("pos") is None or _has_distinct_primary_sense_pos(source, existing[0]["span"])
            ):
                split = _split_sense_pos_groups(
                    source,
                    existing[0]["span"][0],
                    existing[0]["span"][1],
                    existing[0].get("head") or spelling,
                    "article",
                )
                if split and len(split) > 1:
                    return split
        return existing
    return _vts_partitions_extended(source, spelling)


ROMAN = re.compile(r"(?<!\S)([IVX]+)(?=\s)")
ROMAN_ORDER = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")


def explicit_partition(source: dict[str, Any], spelling: str, label: str) -> dict[str, Any] | None:
    """The homonym partition a recorded decision names, read from the store or None.

    A decision names the printed homonym label: a numbered or distinct-stress СУМ-20 mirror
    head («КОСА́¹», «НІ¹», «У²», «ВИХО́ДИТИ», or a unique bare superscript «¹») or a ВТС Roman
    number («I», «II»). For unnumbered ВТС rows, "article" must be the sole parsed partition.
    The label must occur exactly once, every header of the page must run
    in valid order, and the partition ends at the next header of the same spelling. Redirect
    partitions carry `pos='redirect'` and `redirect_to`. Nothing is guessed: any other shape
    is None.
    """
    text = source["article_text"]
    footer = FOOTER.search(text)
    end = footer.start() if footer else len(text)
    extra: dict[str, Any] = {}
    if source["table"] == "sum20_mirror_articles":
        lookup = re.match(rf"\s*{re.escape(source['headword'])}\s+", text, re.IGNORECASE)
        start = lookup.end() if lookup else 0
        heads = _mirror_header_matches(text, start, end, spelling)
        if not heads or not _mirror_headers_valid(heads):
            return None
        hits = [m for m in heads if m.group(1) + m.group(2) == label]
        if not hits and label in SUPERSCRIPTS:
            hits = [m for m in heads if m.group(2) == label]
        if not hits and ACUTE not in label and label[-1:] in SUPERSCRIPTS:
            hits = [m for m in heads if plain(m.group(1)) + m.group(2) == label]
        if len(hits) != 1:
            return None
        hit = hits[0]
        later = [m.start() for m in heads if m.start() > hit.start()]
        span = _trim_span(text, hit.start(), later[0] if later else end)
        head = plain(hit.group(1).lower()) if ACUTE not in hit.group(1) else hit.group(1).lower()
        redir_m = MIRROR_PART_REDIRECT.match(text[span[0] : span[1]])
        if redir_m:
            extra = {
                "pos": "redirect",
                "redirect_to": _head_key(redir_m.group(1)),
                "redirect_homonym": redir_m.group(2) or redir_m.group(3) or redir_m.group(4),
            }
    elif source["table"] == "slovnyk_me_entries":
        lookup = re.match(rf"\s*{re.escape(spelling)}\s+", text[:end], re.IGNORECASE)
        after_lookup = lookup.end() if lookup else 0
        default_head = ""
        roman_start = after_lookup
        pre_head = re.match(r"([А-Яа-яІіЇїЄєҐґ'’`́-]+)\s+(?=I\s)", text[after_lookup:end])
        if pre_head and _head_key(pre_head.group(1)) == spelling:
            default_head = _vts_head(pre_head.group(1))
            roman_start = after_lookup + pre_head.end()
        markers = _vts_roman_markers(text, roman_start, end)
        if not markers and label == "article":
            parts = partitions(source, spelling)
            return parts[0] if len(parts) == 1 and parts[0]["partition"] == label else None
        if not markers and re.fullmatch(r"s\d+", label):
            parts = partitions(source, spelling)
            sense_hits = [p for p in parts if p.get("partition") == label]
            if len(parts) > 1 and len(sense_hits) == 1:
                return dict(sense_hits[0])
            return None
        if not markers or [m.group(1) for m in markers] != list(ROMAN_ORDER[: len(markers)]):
            return None
        hits = [m for m in markers if m.group(1) == label]
        if len(hits) != 1:
            return None
        hit = hits[0]
        later = [m.start() for m in markers if m.start() > hit.start()]
        span = _trim_span(text, hit.start(), later[0] if later else end)
        segment = text[span[0] : span[1]]
        redir_m = VTS_HEADER_REDIRECT.match(segment)
        if redir_m:
            head = default_head
            extra = {
                "pos": "redirect",
                "redirect_to": _head_key(redir_m.group(1)),
                "redirect_homonym": redir_m.group(2) or redir_m.group(3),
            }
        else:
            head, _ = _vts_extract_head(segment, spelling, default_head)
    else:
        return None
    return {"partition": label, "pos": None, "aspect": None, "head": head, "span": span, **extra}


def _vts_head(raw: str) -> str:
    """ВТС prints the stress as a backtick before the vowel; the card keeps U+0301."""
    return plain(raw) if "`" not in raw and ACUTE not in raw else vts_stress(raw).lower()


def partition_pos(source: dict[str, Any], part: dict[str, Any]) -> set[str | None]:
    """Explicit grammar of a partition: its parsed label and the label of its whole header.

    The shared partition parser reads only up to the first full stop, so «ЛЮБИ́ТИ, люблю́,
    лю́биш; мн. лю́блять; недок.» parses as a noun; the whole header before sense 1 also
    carries «недок.». `None` means the dictionary printed no grammar label.
    """
    if part.get("pos") == "redirect":
        return {"redirect"}
    (h_start, h_end), raw = split_senses(source, part["span"])
    header_text = source["article_text"][h_start:h_end]
    inferred = _grammar_pos(header_text)
    if part.get("pos") == "verb" and inferred == "noun" and raw:
        body_open = source["article_text"][raw[0]["body"][0] : raw[0]["body"][1]]
        derived = DERIVED_POS_OPEN.match(body_open)
        if derived and derived.group(1).casefold() in ("док", "недок"):
            inferred = "verb"
    part_pos = part.get("pos")
    if part_pos == "pron" and inferred == "prep" and COMBINED_POS_NOTE.search(plain(header_text).casefold()):
        part_pos = "prep"
    return {part_pos, inferred}


def partition_aspect(source: dict[str, Any], part: dict[str, Any], spelling: str) -> str | None:
    """Explicit verb aspect of a partition from its whole header (`imperf`, `perf`, `both`, or None)."""
    (h_start, h_end), raw = split_senses(source, part["span"])
    header_text = source["article_text"][h_start:h_end]
    lowered = header_text.casefold()
    if re.search(r"(?<![\w-])(?:недок\.\s+і\s+док\.|док\.\s+і\s+недок\.)", lowered):
        return "both"
    heads = aspect_heads(source, (h_start, h_end))
    own_aspects: set[str] = {
        ah["aspect"] for ah in heads if ah["head"] == spelling and isinstance(ah.get("aspect"), str)
    }
    if len(own_aspects) == 1:
        return next(iter(own_aspects))
    if len(own_aspects) > 1:
        return "both"
    has_imperf = bool(re.search(r"(?<![\w-])недок\.", lowered))
    has_perf = bool(re.search(r"(?<![\w-])док\.", lowered))
    if not heads:
        if has_imperf and has_perf:
            return "both"
        if has_imperf != has_perf:
            return "imperf" if has_imperf else "perf"
    if raw:
        body_open = source["article_text"][raw[0]["body"][0] : raw[0]["body"][1]]
        derived = DERIVED_POS_OPEN.match(body_open)
        if derived and derived.group(1).casefold() in ("док", "недок"):
            return "perf" if derived.group(1).casefold() == "док" else "imperf"
    raw_aspect = part.get("aspect")
    return raw_aspect if isinstance(raw_aspect, str) else None


SENSE_CROSS_REF_BEFORE = re.compile(
    r"(?:(?<![\w-])(?:[Тт]е\s+саме,\s*що|[Тт]е\s+ж,\s*що|див\."
    r"|(?:[Пп]рисл|[Пп]рикм|[Дд]ок|[Нн]едок|[Пп]естл|[Зз]менш|[Зз]груб|[Жж]ін|[Чч]ол|[Вв]іддієсл)\.\s+до)"
    r"\s+[А-Яа-яЄєІіЇїҐґ'’ʼ`́-]+(?:[¹²³⁴⁵⁶⁷⁸⁹]|\s+\d+)?(?:\s*,\s*\d+)*,?\s+)$"
)
SUB_SENSE_BREAK = re.compile(r"\s(?://|\|\||◇|△|○)(?:\s|$)")
IDIOM_BREAK = re.compile(r"\s(?:◇|△|○)(?:\s|$)")
SUB_SENSE_SEP_SUM20 = re.compile(r"\s//\s+")
SUB_SENSE_SEP_VTS = re.compile(r"\s\|\|\s+")
MIRROR_SENT_START = re.compile(r"(?:^\s*|(?<=[.!?;])\s+)")
MIRROR_CLAUSE = re.compile(r"(?:[^;.!?]|[.!?](?!\s+(?:[А-ЯІЇЄҐ(\[]|$)))+")
MIRROR_NUMBERED_PHRASE = re.compile(r"^\(\d+\)\s+\[?[А-ЯІЇЄҐ]")
MIRROR_XREF_PHRASE = re.compile(r"^\[?[А-ЯІЇЄҐ].*(?<![\w-])див\.\s+[а-яіїєґ'’ʼ́-]+[¹²³⁴⁵⁶⁷⁸⁹]?\.?\s*$")
IMPERATIVE_QUALIFIER = re.compile(r"(?<![\w-])(?<!з\s)(?<!із\s)(?<!зі\s)наказ\.\s*сп\.\s+")
IMPERATIVE_LIST = re.compile(r"([а-яіїєґ'’ʼ́`-]+)!?(?:\s*(?:,\s*[а-яіїєґ'’ʼ́`-]+!?|\(\s*[а-яіїєґ'’ʼ́`-]+!?\s*\)))*")
QUOTE_OPENER_END = re.compile(r'(?:^|[\s.])(?:[–—*\[«“„"])$')
SUBSENSE_QUOTATION = re.compile(
    r":\]|\s\.\.(?:\s|$)"
    r"|\([А-ЯІЇЄҐ](?:\.|[^()]{0,70}\))"
    r"|\((?:з\s+(?:нар|газ|журн|наук|навч|казки|пісні|фольк|літ)|із\s+(?:газ|журн|нар|пісні|літ)|прислів'я|приказка|Біблія|УНТ|Сл\.)"
    r"|^(?:Образно|У\s+порівн)\.(?:\s|$)"
    r"|^(?:(?:А|І|Та|Ой|Ох|Ну)\s+)?(?:[Яя]|[Тт]и|[Вв]ін|[Вв]она|[Вв]они|[Мм]и|[Вв]и)\s+"
)
SUBSENSE_ATTR = re.compile(
    r"\([А-ЯІЇЄҐ][^()]{0,70}\)(?=\s*(?:;|\.|//|$))"
    r"|\((?:з\s+(?:нар|газ|журн|наук|навч|казки|пісні|фольк|літ)|із\s+(?:газ|журн|нар|пісні|літ)|прислів'я|приказка|Біблія|УНТ|Сл\.)"
)
SUBSENSE_PREDICATE_QUAL = re.compile(r"\bу\s+знач\.\s+(?:пред\.|присудк\.\s*сл\.|присудка\b)", re.IGNORECASE)
SUBSENSE_COLLOC_QUAL_TAIL = re.compile(r"\bу\s+сполуч\.\s+зі?\s+сл\.[^.]*,$", re.IGNORECASE)
SUBSENSE_DIALOGUE_TAIL = re.compile(r"\s+[–—]\s+[а-яіїєґ]")
DEF_START = re.compile(r"(?<![\w'’ʼ`́-])([А-ЯІЇЄҐ](?:['’]?[а-яіїєґ`́]|(?=\s+[А-Яа-яЄєІіЇїҐґ0-9«“„(])))")
DEF_END = re.compile(
    r"[.;]?\s*(?://|\|\||◇|△|○)"
    r"|[.!?](?=\s+(?:[–—*\[\◇△○А-ЯІЇЄҐ]|[«“„\"][А-ЯІЇЄҐ–—.]|\(\d+\)))"
    r"|(?<=\))[.!?](?=\s+\d{2,}\s+[а-яіїєґА-ЯІЇЄҐ])"
    r"|[.!?](?=[;\s]*$)"
)
DAMAGED_ANTONYM_TAIL = re.compile(r"\s*;\s*[ІI]прот\..*$")
CONTENTLESS_DEF_END = re.compile(
    r"(?:(?:при|на|для|з)\s+(?:позначенн[іяю]|позначенням|означенн[іяю]|означенням)"
    r"|(?:у|в)\s+знач\.?|(?:у|в)живається)[\s.:;]*$",
    re.IGNORECASE,
)
PREP_DEF_INTRO = re.compile(
    r"^(?:У|В)живається\s+(?:при|на|для|з|із)\s+(?:позначенн[іяю]|позначенням|означенн[іяю]|означенням)\b",
    re.IGNORECASE,
)
_PREP_INTRO_NORM = re.compile(
    r"^(?:у|в)живається\s+(?:при|на|для|з|із)\s+(?:позначенн[іяю]|позначенням|означенн[іяю]|означенням)\s+",
    re.IGNORECASE,
)
_VTS_SUBCLAUSE_SPLIT = re.compile(r"\s*:\s*(?:а|1)\)\s+", re.IGNORECASE)
_CLAUSE_A_OPEN = re.compile(r"(?:^|[:;\s])а\)\s+", re.IGNORECASE)
_CLAUSE_B_OPEN = re.compile(r"(?:^|[:;\s])б\)\s+", re.IGNORECASE)
_CLAUSE_1_OPEN = re.compile(r"(?:^|[:;\s])1\)\s+")
_CLAUSE_2_OPEN = re.compile(r"(?:^|[:;\s])2\)\s+")
_CASE_ABBREV_RE = re.compile(r"(?<![а-яіїєґ'])(род|дав|знах|оруд|місц)\.", re.IGNORECASE)
_PAREN_GROUP_RE = re.compile(r"\(([^()]*)\)")
_LOCATOR_SPAN = re.compile(r"\[(\d+):(\d+)\]\s*$")
_PREP_SECTION_HEAD = re.compile(
    r"\s+(?:Просторові|Часові|Кількісн[іо](?:-[а-яіїєґ]+)?|Причинові|Цільові|Об'єктні|Означальні|Порівняльні|Умовні|Допустові|Локальні|Темпоральні)\s+відношення\b"
)
LIST_FIRST_POINT = re.compile(r"\s*(?:[–—]\s*)?(?:[Аа]\)|1\)|\(1\))\s+")
LIST_SECOND_POINT = re.compile(r"[.;]?\s+(?:[–—]\s*)?(?:[Бб]\)|2\)|\(2\))\s+")
REPEATED_WORD = re.compile(
    r"(?<![А-Яа-яЄєІіЇїҐґ'’ʼ\u0301-])([А-Яа-яЄєІіЇїҐґ]+)\s+\1(?![А-Яа-яЄєІіЇїҐґ'’ʼ\u0301-])",
    re.IGNORECASE,
)
OPENING_TWO_WORDS = re.compile(r"^([А-ЯІЇЄҐ][а-яіїєґ'’ʼ]+)\s+([а-яіїєґ'’ʼ]+)(?![А-Яа-яЄєІіЇїҐґ'’ʼ-])")
BARE_WORD_TAIL = re.compile(r"^\s+[а-яіїєґ'’ʼ]+\.?\s*$")
# Ukrainian phase, modal, volitional and directive verbs that legitimately govern a bare infinitive.
INFINITIVE_GOVERNORS = frozenset(
    {
        "бажати",
        "боятися",
        "веліти",
        "вимагати",
        "вирішити",
        "вирішувати",
        "відмовитися",
        "відмовлятися",
        "вміти",
        "встигати",
        "встигнути",
        "вчити",
        "вчитися",
        "давати",
        "дати",
        "дозволити",
        "дозволяти",
        "допомагати",
        "допомогти",
        "заборонити",
        "забороняти",
        "забувати",
        "забути",
        "закінчити",
        "закінчувати",
        "залишати",
        "залишити",
        "запропонувати",
        "запросити",
        "запрошувати",
        "захотіти",
        "збиратися",
        "звикати",
        "звикнути",
        "згодитися",
        "згоджуватися",
        "зібратися",
        "змогти",
        "змусити",
        "змушувати",
        "зуміти",
        "іти",
        "йти",
        "кидати",
        "кинути",
        "лінуватися",
        "любити",
        "лягати",
        "лягти",
        "мати",
        "могти",
        "мусити",
        "наважитися",
        "наважуватися",
        "навчати",
        "навчатися",
        "навчити",
        "навчитися",
        "наказати",
        "наказувати",
        "намагатися",
        "обіцяти",
        "перестати",
        "переставати",
        "піти",
        "планувати",
        "побажати",
        "погодитися",
        "погоджуватися",
        "поїхати",
        "полюбити",
        "пообіцяти",
        "попросити",
        "порадити",
        "посміти",
        "поспішати",
        "поспішити",
        "почати",
        "починати",
        "прагнути",
        "прийти",
        "примусити",
        "примушувати",
        "припинити",
        "припиняти",
        "приходити",
        "пробувати",
        "продовжити",
        "продовжувати",
        "пропонувати",
        "просити",
        "радити",
        "сідати",
        "сісти",
        "сміти",
        "соромитися",
        "спонукати",
        "спробувати",
        "ставати",
        "старатися",
        "стати",
        "уміти",
        "учити",
        "учитися",
        "ходити",
        "хотіти",
        "їхати",
    }
)


def sense_markers(source: dict[str, Any]) -> re.Pattern[str]:
    if source["table"] == "slovnyk_me_entries":
        return re.compile(r"(?<!\S)(\d{1,2})》\s*")
    if source["table"] == "sum20_articles":
        return re.compile(r"(?<![\w.])(\d{1,2})\s*\.\s+")
    return re.compile(r"(?<![\w.])(\d{1,2})\.\s+")


def split_senses(source: dict[str, Any], span: list[int]) -> tuple[tuple[int, int], list[dict[str, Any]]]:
    """Header span and numbered top-level senses (numbers must run consecutively in order)."""
    text = source["article_text"]
    start, end = span
    footer = FOOTER.search(text, start)
    if footer and footer.start() < end:
        end = footer.start()
    pattern = sense_markers(source)
    # A sense-level POS partition may begin directly at sense N («2. у знач. присл. …»).
    cursor = start
    while cursor < end and text[cursor].isspace():
        cursor += 1
    leading = pattern.match(text, cursor, end)
    markers, expected = [], int(leading.group(1)) if leading else 1
    for match in pattern.finditer(text, start, end):
        if int(match.group(1)) == expected:
            if source["table"] != "slovnyk_me_entries":
                before = text[max(start, match.start() - 80) : match.start()]
                if SENSE_CROSS_REF_BEFORE.search(before):
                    continue
            markers.append(match)
            expected += 1
    if not markers:
        header_end = _definition_start(text, start, end)
        return (start, header_end), [{"number": 1, "span": [header_end, end], "body": [header_end, end]}]
    senses = []
    for index, match in enumerate(markers):
        stop = markers[index + 1].start() if index + 1 < len(markers) else end
        senses.append({"number": int(match.group(1)), "span": [match.start(), stop], "body": [match.end(), stop]})
    return (start, markers[0].start()), senses


def _definition_start(text: str, start: int, end: int) -> int:
    """First capitalised word (or explicit lowercase VTS opening) after a lower-case header."""
    # A capital followed by a lower-case letter, or a one-letter word («У сполуч. …»).
    for match in DEF_START.finditer(text[:end]):
        if match.start() < start:
            continue
        # A capitalised headword inside the header (e.g. «ПРИЛЕТІ́ТИ») is not a definition.
        if re.search(r"[А-ЯІЇЄҐ]{2,}", text[match.start() : match.start() + 4].replace(ACUTE, "")):
            continue
        return match.start()
    lower = LOWERCASE_DEF_OPEN.search(text, start, end)
    if lower:
        return lower.start()
    insert = INSERT_DEF_OPEN.search(text, start, end)
    if insert:
        return insert.end()
    return end


def has_unclosed_bracket(text: str) -> bool:
    """True when `text` leaves an opening `(`, `[` or `«` unclosed (ignoring `)` list markers at depth 0)."""
    for opener, closer in (("(", ")"), ("[", "]"), ("«", "»")):
        depth = 0
        for ch in text:
            if ch == opener:
                depth += 1
            elif ch == closer and depth > 0:
                depth -= 1
        if depth > 0:
            return True
    return False


def _end_of_definition(text: str, start: int, end: int) -> int:
    # «і т. ін. (про рослини, тварин).» continues the definition: a parenthesis does not end it,
    # and punctuation inside open brackets (e.g. «(уживається ..., діал. – ...)») never terminates it.
    def _inside_brackets(pos: int) -> bool:
        p_depth = 0
        b_depth = 0
        g_depth = 0
        for ch in text[start:pos]:
            if ch == "(":
                p_depth += 1
            elif ch == ")" and p_depth > 0:
                p_depth -= 1
            elif ch == "[":
                b_depth += 1
            elif ch == "]" and b_depth > 0:
                b_depth -= 1
            elif ch == "«":
                g_depth += 1
            elif ch == "»" and g_depth > 0:
                g_depth -= 1
        return p_depth > 0 or b_depth > 0 or g_depth > 0

    def _first_valid_end(from_pos: int) -> int:
        for match in DEF_END.finditer(text[:end]):
            if match.start() <= from_pos:
                continue
            token = match.group(0)
            is_hard_sep = any(sep in token for sep in ("//", "||", "◇", "△", "○"))
            if not is_hard_sep and _inside_brackets(match.start()):
                continue
            return match.start() + (1 if text[match.start()] in ".!?" else 0)
        return end

    def_end = _first_valid_end(start)
    if def_end < end and CONTENTLESS_DEF_END.search(text[start:def_end]):
        first = LIST_FIRST_POINT.match(text, def_end, end)
        if first:
            item_start = first.end()
            nxt = LIST_SECOND_POINT.search(text, item_start, end)
            nxt_stop = (nxt.start() + (1 if text[nxt.start()] == "." else 0)) if nxt else end
            norm_stop = _first_valid_end(item_start)
            return min(nxt_stop, norm_stop)
    return def_end


def _trim_damaged_tail(text: str, start: int, end: int) -> int:
    """Cut a damaged «; Іпрот. …» / «; Iпрот. …» antonym tail with exact source offsets."""
    match = DAMAGED_ANTONYM_TAIL.search(text, start, end)
    if match and match.start() > start:
        return match.start()
    return end


_MIRROR_CLAUSE_SPLIT = re.compile(r"[,.;:!?()\[\]«»–—]")
_MIRROR_TOKEN_RE = re.compile(r"[А-Яа-яЄєІіЇїҐґ'’ʼ-]+")
_VESUM_NONCLEAN = frozenset(
    {
        "arch",
        "subst",
        "short",
        "long",
        "alt",
        "rare",
        "bad",
        "slang",
        "vulg",
        "coll",
        "obsc",
        "prop",
        "fname",
        "lname",
        "patr",
        "abbr",
    }
)


def _mirror_case_number_mismatch(text: str, analyses: Callable[[str], list[dict[str, Any]]]) -> bool:
    """True when a mirror definition splices a pure singular gen/acc adjective directly onto a pure plural instrumental noun."""
    for clause in _MIRROR_CLAUSE_SPLIT.split(text):
        tokens = _MIRROR_TOKEN_RE.findall(clause)
        for first, second in itertools.pairwise(tokens):
            f_rows = [
                row
                for row in analyses(first.lower().replace("’", "'").replace("ʼ", "'"))
                if not (set(str(row.get("tags") or "").split(":")) & _VESUM_NONCLEAN)
            ]
            if not f_rows:
                continue
            f_only_sg_gen_adj = all(
                row.get("pos") == "adj"
                and not (
                    set(str(row.get("tags") or "").split(":"))
                    & {"adjp", "pron", "nv", "p", "v_oru", "v_naz", "v_dav", "v_mis"}
                )
                for row in f_rows
            )
            if not f_only_sg_gen_adj:
                continue
            s_rows = [
                row
                for row in analyses(second.lower().replace("’", "'").replace("ʼ", "'"))
                if not (set(str(row.get("tags") or "").split(":")) & _VESUM_NONCLEAN)
            ]
            if not s_rows:
                continue
            s_only_pl_oru_noun = all(
                row.get("pos") == "noun"
                and "pron" not in str(row.get("tags") or "").split(":")
                and "p" in str(row.get("tags") or "").split(":")
                and "v_oru" in str(row.get("tags") or "").split(":")
                for row in s_rows
            )
            if s_only_pl_oru_noun:
                return True
    return False


def _normalize_prep_intro(text: str) -> str:
    norm = re.sub(r"\s+", " ", text.strip()).lower()
    norm = _PREP_INTRO_NORM.sub("prep-intro: ", norm)
    return norm.rstrip(".;: ")


def sense_body_tail(source: dict[str, Any], part: dict[str, Any], sense: dict[str, Any]) -> str | None:
    """Source text remaining in `sense`'s body after its definition and before the next sense/subsense."""
    text = source.get("article_text") or ""
    loc = str(sense.get("definition_locator") or "")
    match = _LOCATOR_SPAN.search(loc)
    if not match or not text:
        return None
    def_end = int(match.group(2))
    span = part.get("span")
    limit = int(span[1]) if span and len(span) >= 2 else len(text)
    footer = FOOTER.search(text, def_end)
    if footer and footer.start() < limit:
        limit = footer.start()
    if def_end > limit:
        return ""
    segment = text[def_end:limit]
    stops = [len(segment)]
    for pat in (
        SUB_SENSE_SEP_VTS if source.get("table") == "slovnyk_me_entries" else SUB_SENSE_SEP_SUM20,
        IDIOM_BREAK,
        sense_markers(source),
        _PREP_SECTION_HEAD,
    ):
        found = pat.search(segment)
        if found:
            stops.append(found.start())
    return segment[: min(stops)]


def _is_truncated_mirror_preposition_definition(
    text: str,
    *,
    vts_definitions: set[str] | None = None,
    sense_tail: str | None = None,
    multi_case: bool = False,
) -> bool:
    """Detect a СУМ-20 mirror preposition sense whose `а)/б)` sub-clauses were stripped, using positive cut evidence."""
    if not PREP_DEF_INTRO.match(text):
        return False
    # 1. Dangling punctuation at the cut point («Уживається при позначенні предмета;» or «... і т. ін.» + «;» before «//»).
    if text.endswith((";", ":")):
        return True
    tail_empty = sense_tail is not None and not sense_tail.lstrip(".;: \t\n")
    if sense_tail is not None and sense_tail.lstrip().startswith((";", ":")) and tail_empty:
        return True
    # 2. Cross-source structural proof: ВТС continues the same lead-in formula with lettered/numbered sub-clauses («: а) ...»).
    if vts_definitions:
        mirror_key = _normalize_prep_intro(text)
        for vts_def in vts_definitions:
            split = _VTS_SUBCLAUSE_SPLIT.search(vts_def)
            if split and _normalize_prep_intro(vts_def[: split.start()]) == mirror_key:
                return True
    # 3. Intra-article structural proof: zero body remains after a bare introducer on a multi-case sense requiring `а)/б)` split.
    return bool(tail_empty and multi_case)


def extract_government_cases(sense: dict[str, Any]) -> set[str]:
    """Distinct grammatical case abbreviations (`род`, `дав`, `знах`, `оруд`, `місц`) named in `sense['government']`."""
    gov_text = " ".join(str(g.get("frame") or "") for g in (sense.get("government") or []))
    return {m.lower() for m in _CASE_ABBREV_RE.findall(gov_text)}


def _is_incomplete_preposition_definition(
    text: str,
    *,
    gov_cases: set[str] | None = None,
    group_text: str | None = None,
) -> bool:
    """Detect an incomplete preposition sense in any source strictly from the shown definition text.

    Flags a sense when the shown text:
      1. introduces the first marked clause (`а)` or `1)`) outside parens whose second clause (`б)` / `2)`) is missing;
      2. declares two or more governed cases while parenthetical case explanations in the shown scope cover only a strict subset;
      3. ends a preposition introducer formula with a dangling `;` or `:`.
    """
    scope = group_text if group_text is not None else text
    shown_outside = _mask_parens(text)
    scope_outside = _mask_parens(scope)
    if _CLAUSE_A_OPEN.search(shown_outside) and not _CLAUSE_B_OPEN.search(scope_outside):
        return True
    if _CLAUSE_1_OPEN.search(shown_outside) and not _CLAUSE_2_OPEN.search(scope_outside):
        return True
    if gov_cases and len(gov_cases) >= 2:
        explained = {m.lower() for par in _PAREN_GROUP_RE.findall(scope) for m in _CASE_ABBREV_RE.findall(par)}
        if explained and explained < gov_cases:
            return True
    return bool(PREP_DEF_INTRO.match(text) and text.endswith((";", ":")))


def definition_damaged(
    definition: str,
    *,
    source_table: str = "",
    vts_definitions: set[str] | None = None,
    is_infinitive: Callable[[str], bool] | None = None,
    analyses: Callable[[str], list[dict[str, Any]]] | None = None,
    is_preposition: bool = True,
    sense_tail: str | None = None,
    multi_case: bool = False,
    gov_cases: set[str] | None = None,
    group_text: str | None = None,
) -> str | None:
    """Typed damage reason when a dictionary definition is corrupted or incomplete, else None."""
    text = definition.strip()
    if not text:
        return None
    if REPEATED_WORD.search(text):
        return "repeated_word"
    if CONTENTLESS_DEF_END.search(text):
        return "contentless_definition"
    if has_unclosed_bracket(text):
        return "unclosed_bracket"
    if (
        source_table == "sum20_mirror_articles"
        and is_preposition
        and _is_truncated_mirror_preposition_definition(
            text,
            vts_definitions=vts_definitions,
            sense_tail=sense_tail,
            multi_case=multi_case,
        )
    ):
        return "truncated_preposition_definition"
    if is_preposition and _is_incomplete_preposition_definition(
        text,
        gov_cases=gov_cases,
        group_text=group_text,
    ):
        return "incomplete_preposition_definition"
    if source_table == "sum20_mirror_articles" and vts_definitions and text not in vts_definitions:
        for vts_def in vts_definitions:
            stem = vts_def.rstrip(".")
            if stem and text.startswith(stem) and BARE_WORD_TAIL.match(text[len(stem) :]):
                return "mirror_vts_bare_tail"
    if (
        source_table == "sum20_mirror_articles"
        and analyses is not None
        and _mirror_case_number_mismatch(text, analyses)
    ):
        return "case_number_mismatch"
    pair = OPENING_TWO_WORDS.match(text)
    if pair:
        first = pair.group(1).lower().replace("’", "'").replace("ʼ", "'")
        second = pair.group(2).lower().replace("’", "'").replace("ʼ", "'")
        check_inf = is_infinitive or (lambda w: w.endswith(("ти", "тися", "тись")))
        if first not in INFINITIVE_GOVERNORS and check_inf(first) and check_inf(second):
            return "adjacent_infinitives"
    return None


def _prep_case_prefix(case_abbrev: str) -> str:
    """Правопис 2019 § 25: «зі» before initial consonant cluster «зн-» («зі знахідним»), «з» elsewhere."""
    return "зі" if case_abbrev == "знах" else "з"


def _prep_case_reading(cases: list[str]) -> str:
    prefix = _prep_case_prefix(cases[0])
    names = [PREP_CASES[c] for c in cases]
    if len(names) == 1:
        return f"{prefix} {names[0]} відмінком"
    if len(names) == 2:
        return f"{prefix} {names[0]} і {names[1]} відмінками"
    return f"{prefix} {', '.join(names[:-1])} і {names[-1]} відмінками"


def _mask_inflection_notes(segment: str, *, is_header: bool) -> str:
    """Replace inflectional endings/notes with equal-length spaces so character offsets stay exact."""
    chars = list(segment)

    def _blank(a: int, b: int) -> None:
        for idx in range(max(0, a), min(len(chars), b)):
            chars[idx] = " "

    # Parenthetical preposition inflection notes on pronouns: «(з прийм. ні з ким, ні до кого...)».
    for match in INFLECTION_PREP_PAREN.finditer(segment):
        _blank(match.start(), match.end())

    if is_header:
        # In a dictionary header, anything before the explicit POS label («ХТО¹, кого́, займ.»,
        # «ЩО¹, чого́, знах. в. що, ... займ.») is own-lemma inflection, never government.
        # Ignore «після прийм.» / «з прийм.» notes that appear inside pronoun inflection text.
        scan = INFLECTION_PREP_NOTE_IN_HDR.sub(lambda m: " " * (m.end() - m.start()), "".join(chars))
        pos_match = INFLECTION_HEADER_POS.search(scan)
        if pos_match:
            _blank(0, pos_match.end())
    return "".join(chars)


def _is_inflection_candidate(segment: str, match: re.Match[str]) -> bool:
    """True when a GOV_START candidate is a dictionary inflection ending or conjunction word."""
    before = segment[: match.start()]
    after = segment[match.end() :]
    # «у знач. ім. вели́ке, кого, с.» / «мале́нький, кого, ч.» / «гаря́че, чого, с.»:
    # genitive ending right before a gender/number abbreviation.
    if INFLECTION_GENDER_AFTER.match(after):
        return True
    # «зі спол. що, коли», «перев. із спол. що»: «що» names the conjunction, not a governed case.
    return bool(CONJ_WORD_BEFORE.search(before))


def _extract_gov_frame(
    text: str, start: int, end: int, *, repair: bool, is_header: bool
) -> tuple[int, int, str] | None:
    """Extract the single non-prepositional government frame, optionally applying inflection/conjunction filtering."""
    segment = text[start:end]
    scan = _mask_inflection_notes(segment, is_header=is_header) if repair else segment
    first = None
    for candidate in GOV_START.finditer(scan):
        if re.search(r"(?:те саме|те ж),\s*$", scan[: candidate.start()]):
            continue
        if repair and _is_inflection_candidate(scan, candidate):
            continue
        first = candidate
        break
    if first is None:
        return None
    stops = [m.start() for m in re.finditer(r"[.;,](?=\s|$)", scan) if m.start() > first.start()]
    for stop in sorted([*stops, len(scan)], reverse=True):
        frame = scan[first.start() : stop].rstrip(" ,.;")
        if not frame or frame != segment[first.start() : first.start() + len(frame)]:
            continue
        words = [w.lower() for w in WORD.findall(frame)]
        if words and all(word in GOV_TOKENS for word in words):
            a = start + first.start()
            frame_end = a + len(frame)
            # Close a trailing abbreviation such as «дод.» that the frame ends with.
            if text[frame_end : frame_end + 1] == "." and re.search(r"(?:прям|дод|спол|інфін)$", frame):
                frame_end += 1
            return a, frame_end, text[a:frame_end]
    return None


def stripped_inflection_government(text: str, start: int, end: int, *, is_header: bool = False) -> bool:
    """True only when the inflection/conjunction repair actually changed the parsed government frame here."""
    clean = text[start:end].replace(ACUTE, "")
    legacy = _extract_gov_frame(clean, 0, len(clean), repair=False, is_header=is_header)
    repaired = _extract_gov_frame(clean, 0, len(clean), repair=True, is_header=is_header)
    return (legacy[2] if legacy else None) != (repaired[2] if repaired else None)


def government(text: str, start: int, end: int, locator_of, *, is_header: bool = False) -> list[dict[str, Any]]:
    """Frames printed before a definition (`кого, що`; `з род. в.`), quoted exactly."""
    out = []
    segment = text[start:end]
    covered_spans: list[tuple[int, int]] = []
    for match in PREP_GOV_COMBO.finditer(segment):
        a, b = start + match.start(), start + match.end()
        cases = [g for g in match.groups() if g]
        out.append({"frame": text[a:b], "reading": _prep_case_reading(cases), "locator": locator_of(a, b)})
        covered_spans.append((match.start(), match.end()))
    for match in PREP_GOV.finditer(segment):
        if any(cs <= match.start() and match.end() <= ce for cs, ce in covered_spans):
            continue
        a, b = start + match.start(), start + match.end()
        out.append({"frame": text[a:b], "reading": _prep_case_reading([match.group(1)]), "locator": locator_of(a, b)})
    # A frame may open with its preposition («на кого, що»); «що» closing «те саме, що» is a
    # cross-reference, not a frame. Inflection endings («вели́ке, кого, с.», «ЩО¹, чого́») and
    # conjunction words after «із спол.» are excluded at this parsing boundary.
    extracted = _extract_gov_frame(text, start, end, repair=True, is_header=is_header)
    if extracted is not None:
        a, frame_end, frame_text = extracted
        out.append({"frame": frame_text, "reading": None, "locator": locator_of(a, frame_end)})
    return out


def _mirror_quotation_end(source: dict[str, Any], start: int, end: int) -> int:
    """Stop СУМ-20 quotations where unmarked trailing set phrases begin."""
    if source["table"] not in ("sum20_articles", "sum20_mirror_articles"):
        return end
    segment = source["article_text"][start:end]
    for match in MIRROR_SENT_START.finditer(segment):
        pos = match.end()
        clause_m = MIRROR_CLAUSE.match(segment, pos)
        if clause_m:
            clause = clause_m.group(0)
            if MIRROR_NUMBERED_PHRASE.match(clause) or (ACUTE in clause and MIRROR_XREF_PHRASE.match(clause)):
                return start + pos
    return end


def imperative_qualifier_forms(qualifier: str) -> list[str]:
    """Lowercase forms explicitly named right after «наказ. сп.» in a sense qualifier."""
    cleaned = plain(qualifier).replace("`", "").replace("’", "'").replace("ʼ", "'")
    match = IMPERATIVE_QUALIFIER.search(cleaned)
    span = IMPERATIVE_LIST.match(cleaned, match.end()) if match else None
    if not span:
        return []
    return re.findall(r"[а-яіїєґ'-]+", span.group(0))


def illustrations(text: str, start: int, end: int, locator_of) -> list[dict[str, Any]]:
    """Attributed quotations inside one sense, each with exact offsets."""
    out = []
    cursor = start
    for match in ATTRIBUTION.finditer(text, start, end):
        quote_start = cursor
        while quote_start < match.start() and text[quote_start] in " ;.–—*":
            quote_start += 1
        quote = text[quote_start : match.start()].rstrip()
        cursor = match.end()
        if quote.startswith("Образно."):
            continue
        if not quote:
            continue
        out.append(
            {
                "text": quote,
                "attribution": match.group(1),
                "locator": locator_of(quote_start, quote_start + len(quote)),
                "offsets": [quote_start, quote_start + len(quote)],
            }
        )
    return out


def _mask_parens(text: str) -> str:
    """Replace parenthesised text with equal-length spaces so character offsets stay exact."""
    out: list[str] = []
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
            out.append(" ")
        elif ch == ")":
            if depth > 0:
                depth -= 1
            out.append(" ")
        else:
            out.append(" " if depth > 0 else ch)
    return "".join(out)


def header_labels(text: str, start: int, end: int, locator_of) -> list[dict[str, Any]]:
    """Whole-headword usage labels inside `text[start:end]`, excluding variant/form/government labels."""
    masked = _mask_parens(text[start:end])
    out: list[dict[str, Any]] = []
    for match in HEADER_LABEL.finditer(masked):
        group_start = match.start()
        while True:
            prev = _LABEL_BEFORE_CHAIN.search(masked[:group_start])
            if prev is None:
                break
            group_start = prev.start()
        if _LABEL_VARIANT_CONJ.search(masked[:group_start]):
            continue
        pos = match.end()
        while True:
            nxt = _LABEL_CHAIN_NEXT.match(masked, pos)
            if nxt is None:
                break
            pos = nxt.end()
        tail = masked[pos:].lstrip()
        if tail and not _HEADER_LABEL_TAIL_OK.match(tail):
            continue
        out.append({"label": match.group(0), "locator": locator_of(start + match.start(), start + match.end())})
    return out


def senses(source: dict[str, Any], part: dict[str, Any]) -> dict[str, Any]:
    text = source["article_text"]

    def locator_of(a: int, b: int) -> str:
        return _locator(source, a, b)

    (h_start, h_end), raw = split_senses(source, part["span"])
    header = {
        "text": text[h_start:h_end].strip(),
        "locator": locator_of(h_start, h_end),
        "government": government(text, h_start, h_end, locator_of, is_header=True),
        "singular_only": [
            locator_of(h_start + m.start(), h_start + m.end()) for m in SG_ONLY.finditer(text[h_start:h_end])
        ],
        "labels": header_labels(text, h_start, h_end, locator_of),
    }
    out = []
    sub_sep = SUB_SENSE_SEP_VTS if source["table"] == "slovnyk_me_entries" else SUB_SENSE_SEP_SUM20
    for sense in raw:
        b_start, b_end = sense["body"]
        idiom = IDIOM_BREAK.search(text, b_start, b_end)
        sense_end = idiom.start() if idiom else b_end
        sub_splits = list(sub_sep.finditer(text, b_start, sense_end))
        main_end = sub_splits[0].start() if sub_splits else sense_end
        definition_at = _definition_start(text, b_start, main_end)
        raw_def_end = _end_of_definition(text, definition_at, main_end)
        definition_end = _trim_damaged_tail(text, definition_at, raw_def_end)
        prefix = text[b_start:definition_at]
        qualifier_start = b_start + len(prefix) - len(prefix.lstrip())
        qualifier_end = b_start + len(prefix.rstrip())
        parent_sg = [locator_of(b_start + m.start(), b_start + m.end()) for m in SG_ONLY.finditer(prefix)]
        parent_pl = [locator_of(b_start + m.start(), b_start + m.end()) for m in PL_ONLY.finditer(prefix)]
        out.append(
            {
                "sense_id": f"s{sense['number']}",
                "number": sense["number"],
                "definition": text[definition_at:definition_end].strip(),
                "definition_locator": locator_of(definition_at, definition_end),
                # The exact source text between the sense number and the definition: usage
                # labels, government and restrictions («ба́чиш (ба́чите, ба́чте), у знач. вставн. сл.»).
                "qualifier": text[qualifier_start:qualifier_end],
                "qualifier_locator": locator_of(qualifier_start, qualifier_end),
                "government": government(text, b_start, definition_at, locator_of),
                "singular_only": parent_sg,
                "plural_only": parent_pl,
                "illustrations": illustrations(
                    text, raw_def_end, _mirror_quotation_end(source, raw_def_end, main_end), locator_of
                ),
            }
        )
        sub_idx = 0
        for idx, split_m in enumerate(sub_splits):
            c_start = split_m.end()
            c_end = sub_splits[idx + 1].start() if idx + 1 < len(sub_splits) else sense_end
            s_def_at = _definition_start(text, c_start, c_end)
            s_raw_def_end = _end_of_definition(text, s_def_at, c_end)
            s_def_end = _trim_damaged_tail(text, s_def_at, s_raw_def_end)
            s_prefix = text[c_start:s_def_at]
            s_qual_start = c_start + len(s_prefix) - len(s_prefix.lstrip())
            s_qual_end = c_start + len(s_prefix.rstrip())
            s_qual = text[s_qual_start:s_qual_end]
            s_def = text[s_def_at:s_def_end].strip()
            s_tail = text[s_raw_def_end:c_end]
            if (
                not s_def
                or QUOTE_OPENER_END.search(s_qual)
                or SUBSENSE_QUOTATION.search(s_def)
                or SUBSENSE_DIALOGUE_TAIL.match(s_tail)
                or SUBSENSE_COLLOC_QUAL_TAIL.search(s_qual)
                or (
                    s_def.endswith(("?", "!"))
                    and (re.match(r"\s+[–—]", s_tail) or SUBSENSE_ATTR.search(text, s_def_at, c_end))
                )
                or (SUBSENSE_PREDICATE_QUAL.search(s_qual) and SUBSENSE_ATTR.search(text, s_def_at, c_end))
            ):
                continue
            sub_idx += 1
            sub_num = f"{sense['number']}.{sub_idx}"
            sub_sg = [locator_of(c_start + m.start(), c_start + m.end()) for m in SG_ONLY.finditer(s_prefix)]
            sub_pl = [locator_of(c_start + m.start(), c_start + m.end()) for m in PL_ONLY.finditer(s_prefix)]
            if not sub_sg and not sub_pl:
                sub_sg = list(parent_sg)
                sub_pl = list(parent_pl)
            out.append(
                {
                    "sense_id": f"s{sub_num}",
                    "number": sub_num,
                    "definition": s_def,
                    "definition_locator": locator_of(s_def_at, s_def_end),
                    "qualifier": s_qual,
                    "qualifier_locator": locator_of(s_qual_start, s_qual_end),
                    "government": government(text, c_start, s_def_at, locator_of),
                    "singular_only": sub_sg,
                    "plural_only": sub_pl,
                    "illustrations": illustrations(
                        text, s_raw_def_end, _mirror_quotation_end(source, s_raw_def_end, c_end), locator_of
                    ),
                }
            )
    return {
        "source": source["table"],
        "source_label": SOURCE_LABELS[source["table"]],
        "id": source["id"],
        "sha256": source["sha256"],
        "partition": part["partition"],
        "header": header,
        "senses": out,
    }


HEAD_WORD = r"[А-ЯІЇЄҐа-яіїєґ'’`\u0301-]+"
ASPECT_LABEL = re.compile(r"(?<![\w-])(недок|док)\.")
ASPECT_REFERENCE = re.compile(r"(?<![\w-])(?:[Дд]ок|[Нн]едок)\.\s+до\s+(" + HEAD_WORD + r")")
REDIRECT_RAW = re.compile(
    r"^\s*\S+(?:\s+(?!див\.|те\s+саме,\s*що)[^\s,]+)?\s+(?:див\.|те саме, що)\s+("
    + HEAD_WORD
    + r")(?:([¹²³⁴⁵⁶⁷⁸⁹])|(\d)|\s+([IVX]+))?\.?\s+Джерело:",
    re.IGNORECASE,
)


def _head_key(word: str) -> str:
    return plain(word.replace("`", "").replace("’", "'").lower())


def _normalize_stressed_token(token: str, table: str) -> str | None:
    """Convert a printed stressed token (combining acute or VTS backtick) to NFC lowercase with U+0301."""
    if table == "slovnyk_me_entries" and "`" in token:
        token = vts_stress(token)
    if ACUTE not in token:
        return None
    return token.replace("’", "'").lower()


def _header_tokens_from_span(source: dict[str, Any], start: int, end: int) -> list[tuple[str, str, str]]:
    """Return (plain_lower, reading_lower, locator) for every stressed full word in text[start:end]."""
    text = source["article_text"]
    table = source["table"]
    segment = text[start:end]
    # Never read past an explicit cross-reference («див.», «те саме, що», «прот.», «пор.»).
    stop_m = re.search(r"(?<![\w-])(?:див\.|те\s+саме,\s*що|прот\.|пор\.)", segment, re.IGNORECASE)
    if stop_m:
        segment = segment[: stop_m.start()]
    out: list[tuple[str, str, str]] = []
    for match in STRESSED_TOKEN.finditer(segment):
        raw = match.group(1)
        # Skip hyphen-prefixed suffixes («-а́», «-и́») and trailing-hyphen prefixes.
        if raw.startswith("-") or raw.endswith("-"):
            continue
        norm = _normalize_stressed_token(raw, table)
        if not norm:
            continue
        key = plain(norm)
        loc = _locator(source, start + match.start(1), start + match.end(1))
        for reading in split_stress_readings(norm):
            out.append((key, reading, loc))
    return out


def header_stress_forms(
    source: dict[str, Any],
    spelling: str,
    teaching: str | None = None,
    aspect: str | None = None,
) -> dict[str, dict[str, Any]]:
    """Stressed forms printed in this article's headword or header for `spelling`.

    Returns `{plain_form: {"readings": [{"reading", "source", "locator"}], "conflict": bool}}`.
    Only partitions fitting `teaching` (and `aspect` for verbs) are consulted; if two fitting
    partitions disagree on stress for the same form, `conflict` is True and all readings are kept.
    """
    text = source["article_text"]
    table = source["table"]
    src_name = SOURCE_NAMES[table]
    # Whole-article redirect («ПІ́ДІ див. під².», «ПЕ́РЕДІ див. пе́ред.»): only the head before «див.».
    if redirect_target(source):
        stop = re.search(r"(?:див\.|те\s+саме,\s*що)", text, re.IGNORECASE)
        head_end = stop.start() if stop else len(text)
        entries = _header_tokens_from_span(source, 0, head_end)
        grouped: dict[str, list[dict[str, Any]]] = {}
        for key, reading, loc in entries:
            if key == spelling:
                bucket = grouped.setdefault(key, [])
                if all(item["reading"] != reading for item in bucket):
                    bucket.append({"reading": reading, "source": src_name, "locator": loc})
        return {k: {"readings": v, "conflict": False} for k, v in grouped.items()}
    # Empty СУМ-20 mirror stub («СПЕКО́ТНО. Джерело: …», «СИ́НЬО-ЖО́ВТИЙ, а , е. Джерело: …»).
    if is_empty_stub(source):
        footer = FOOTER.search(text)
        body_end = footer.start() if footer else len(text)
        entries = _header_tokens_from_span(source, 0, body_end)
        grouped = {}
        for key, reading, loc in entries:
            if key == spelling:
                bucket = grouped.setdefault(key, [])
                if all(item["reading"] != reading for item in bucket):
                    bucket.append({"reading": reading, "source": src_name, "locator": loc})
        return {k: {"readings": v, "conflict": False} for k, v in grouped.items()}
    parts = partitions(source, spelling)
    fitting = [p for p in parts if _pos_fits(teaching, partition_pos(source, p))]
    if aspect:
        fitting = [p for p in fitting if partition_aspect(source, p, spelling) in (aspect, "both")]
    if not fitting:
        return {}
    per_part: list[dict[str, list[dict[str, Any]]]] = []
    for part in fitting:
        part_map: dict[str, list[dict[str, Any]]] = {}
        (h_start, h_end), _ = split_senses(source, part["span"])
        # Always include the partition's printed stressed headword (covers sense-level partitions whose
        # span starts at sense 2 and glued VTS heads like «вон`аїї»).
        head = part.get("head") or ""
        if ACUTE in head:
            head_key = plain(head)
            # Find the headword's exact span: inside this partition first, then before it
            # (for sense-level partitions starting at sense 2 or pre-Roman heads like «ка́ва I … II»).
            h_loc_start, h_loc_end = part["span"][0], min(part["span"][1], h_end or part["span"][1])
            found_head_loc = False
            for search_start, search_end in (
                (part["span"][0], min(part["span"][1], max(h_end, part["span"][0] + 40))),
                (0, part["span"][0]),
            ):
                for m in STRESSED_TOKEN.finditer(text, search_start, search_end):
                    norm_m = _normalize_stressed_token(m.group(1), table)
                    if norm_m and plain(norm_m) == head_key and norm_m == head:
                        h_loc_start, h_loc_end = m.start(1), m.end(1)
                        found_head_loc = True
                        break
                if found_head_loc:
                    break
            head_loc = _locator(source, h_loc_start, h_loc_end)
            for reading in split_stress_readings(head):
                bucket = part_map.setdefault(head_key, [])
                if all(item["reading"] != reading for item in bucket):
                    bucket.append({"reading": reading, "source": src_name, "locator": head_loc})
        for key, reading, loc in _header_tokens_from_span(source, h_start, h_end):
            bucket = part_map.setdefault(key, [])
            if all(item["reading"] != reading for item in bucket):
                bucket.append({"reading": reading, "source": src_name, "locator": loc})
        if part_map:
            per_part.append(part_map)
    if not per_part:
        return {}
    all_keys = {k for pm in per_part for k in pm}
    result: dict[str, dict[str, Any]] = {}
    for key in all_keys:
        sets = [frozenset(item["reading"] for item in pm[key]) for pm in per_part if key in pm]
        conflict = len(set(sets)) > 1
        combined: list[dict[str, Any]] = []
        for pm in per_part:
            for item in pm.get(key, []):
                if all(existing["reading"] != item["reading"] for existing in combined):
                    combined.append(item)
        result[key] = {"readings": combined, "conflict": conflict}
    return result


_HEADER_SKIP_QUAL = re.compile(
    r"(?:[\s,;]+|(?:розм|рідко|діал|заст|арх|книжн|поет|фам|жарт|зневажл|перех|неперех|безос|і|й|та|або)"
    r"(?:\.|(?![А-Яа-яЄєІіЇїҐґ'’ʼ])))+",
    re.IGNORECASE,
)
_INF_END = ("ти", "тися", "тись", "ть")


def _header_segment_heads(segment: str, base_offset: int) -> list[tuple[str, int]]:
    """Extract verb headwords (including variants separated by `,` / `і діал.`) from a paired-aspect header segment."""
    out: list[tuple[str, int]] = []
    pos = 0
    while pos < len(segment):
        skip = _HEADER_SKIP_QUAL.match(segment, pos)
        if skip and skip.end() > pos:
            pos = skip.end()
        if pos >= len(segment):
            break
        # Stop at inflectional endings (`-аю`, `а́ю`, `;`) once at least one headword is collected.
        if segment[pos] in "-;":
            break
        m = re.match(r"(" + HEAD_WORD + r")", segment[pos:])
        if not m:
            break
        raw = m.group(1)
        # Skip short abbreviations ending in '.' (e.g., `мн.`, `мин.`, `наказ.`, `рідш.`).
        if pos + m.end() < len(segment) and segment[pos + m.end()] == ".":
            pos += m.end() + 1
            continue
        key = _head_key(raw)
        if out and not key.endswith(_INF_END):
            break
        out.append((key, base_offset + pos))
        pos += m.end()
        # Only continue scanning for additional variant headwords when the current head is an infinitive.
        if not key.endswith(_INF_END):
            break
    return out


def aspect_heads(
    source: dict[str, Any], header_span: tuple[int, int], *, default_head: str | None = None
) -> list[dict[str, Any]]:
    """Headwords printed with an aspect label in one article header.

    СУМ-20 prints an aspect pair as «ПРИЛІТА́ТИ, а́ю, а́єш, недок., ПРИЛЕТІ́ТИ, ечу́, ети́ш, док.» and
    ВТС as «дава́ти даю, …; недок., дати, дам, …; док.», or with qualifiers / variant headwords
    («загу́блювати ..., недок., розм., рідко, загубити, ...; док.»;
    «зустріча́тися ..., недок., зустрінутися ..., зустрітися ..., док.»).
    """
    text = source["article_text"]
    start, end = header_span
    labels = list(ASPECT_LABEL.finditer(text, start, end))
    if not labels:
        return []
    head_scan_start = start
    roman_prefix = re.match(r"\s*[IVX]+(?:\s+|$)", text[start:end])
    if roman_prefix:
        head_scan_start = start + roman_prefix.end()
    first = re.match(r"\s*(" + HEAD_WORD + r")", text[head_scan_start:end])
    first_raw = first.group(1) if first else ""
    # In VTS Roman headers like «I -аю, -аєш, недок.» the first Cyrillic token after «I » starts with «-» (an ending).
    if first_raw.startswith("-"):
        first = None
        first_raw = ""
    # In VTS headers like «II прокид`атися-аюся», trim any glued inflection suffix after «-».
    if first_raw and "-" in first_raw and not first_raw.endswith(_INF_END):
        prefix_part = first_raw.split("-", 1)[0]
        if _head_key(prefix_part).endswith(_INF_END):
            first_raw = prefix_part
    first_key = _head_key(first_raw) if first_raw else ""
    first_start = head_scan_start + first.start(1) if first else start
    # VTS Roman partitions open with «I -аю, -аєш, недок., ...» where the headword precedes the Roman numeral.
    if not first_key:
        fallback = default_head or str(source.get("headword") or "")
        first_key = _head_key(fallback) if fallback else ""
        if not first_key:
            return []
    out: list[dict[str, Any]] = [
        {
            "head": first_key,
            "aspect": "imperf" if labels[0].group(1) == "недок" else "perf",
            "locator": _locator(source, first_start, labels[0].end()),
        }
    ]
    seen: set[tuple[str, str]] = {(first_key, out[0]["aspect"])}
    for previous, label in itertools.pairwise(labels):
        asp = "imperf" if label.group(1) == "недок" else "perf"
        seg = text[previous.end() : label.start()]
        for key, head_start in _header_segment_heads(seg, previous.end()):
            if (key, asp) in seen:
                continue
            seen.add((key, asp))
            out.append(
                {
                    "head": key,
                    "aspect": asp,
                    "locator": _locator(source, head_start, label.end()),
                }
            )
    return out


def aspect_references(source: dict[str, Any], span: list[int]) -> list[dict[str, Any]]:
    """«Док. до писа́ти» style references inside the selected partition."""
    text = source["article_text"]
    return [
        {"target": _head_key(m.group(1)), "locator": _locator(source, m.start(), m.end())}
        for m in ASPECT_REFERENCE.finditer(text, span[0], span[1])
    ]


def header_lists_variant(source: dict[str, Any], part: dict[str, Any], lemma: str) -> bool:
    """True when `part`'s header explicitly prints `lemma` as a variant spelling («I (після голосних) ж, част.»)."""
    (h_start, h_end), _ = split_senses(source, part["span"])
    hdr = plain(source["article_text"][h_start:h_end]).replace("`", "").replace("’", "'").replace("ʼ", "'").casefold()
    hdr = PREP_GOV_COMBO.sub(" ", hdr)
    hdr = PREP_GOV.sub(" ", hdr)
    hdr = IN_MEANING_POS.sub(" ", hdr)
    hdr = COMBINED_POS_NOTE.sub(" ", hdr)
    key = plain(lemma).replace("’", "'").replace("ʼ", "'").casefold()
    return bool(key and re.search(rf"(?<![\w'-]){re.escape(key)}(?![\w'.-])", hdr))


def redirect_target(source: dict[str, Any]) -> str | None:
    """A whole article that only says «X див. Y.» names its target Y."""
    match = REDIRECT_RAW.match(source["article_text"])
    return _head_key(match.group(1)) if match else None


def redirect_target_readings(source: dict[str, Any]) -> list[str]:
    """Stressed target readings printed by a whole-article redirect («див. прокида́тися.» → ['прокида́тися'])."""
    match = REDIRECT_RAW.match(source["article_text"])
    if not match:
        return []
    norm = _normalize_stressed_token(match.group(1), source["table"])
    return split_stress_readings(norm) if norm else []


def redirect_homonym(source: dict[str, Any]) -> str | None:
    """The homonym label a whole-article redirect prints after its target («в²» → '²', «з II» → 'II')."""
    match = REDIRECT_RAW.match(source["article_text"])
    if not match:
        return None
    return match.group(2) or match.group(3) or match.group(4)


PLURAL_HEADWORD_LABEL = re.compile(r"(?:^|[ ,;])мн\.(?=[,;\s]|$)")
SINGULAR_IN_PLURAL_HEADER = re.compile(r"(?<![\w-])одн\.\s+")
NONINFL_QUALIFIER = re.compile(r"(?<![\w-])невідм\.")
PART_REDIRECT_TARGET = re.compile(r"(?:див\.|те\s+саме,\s*що)\s+(" + HEAD_WORD + r")", re.IGNORECASE)


def is_plural_headword_header(header_text: str) -> bool:
    """True when the article header (outside parentheses) declares a plural headword («мн.»)."""
    return bool(PLURAL_HEADWORD_LABEL.search(plain(_strip_parens(header_text)).casefold()))


def plural_header_prints_singular(
    source: dict[str, Any], header_span: tuple[int, int], lemma: str, head_readings: list[str]
) -> bool:
    """True when a plural-headword header itself prints `lemma` in «одн. ...» with an agreeing stress mark."""
    text = source["article_text"]
    h_start, h_end = header_span
    odn = SINGULAR_IN_PLURAL_HEADER.search(text, h_start, h_end)
    if not odn:
        return False
    tokens = _header_tokens_from_span(source, odn.end(), h_end)
    readings = [reading for key, reading, _ in tokens if key == lemma]
    if not readings:
        return False
    return not head_readings or any(r in head_readings for r in readings)


def part_redirect_readings(source: dict[str, Any], part: dict[str, Any]) -> list[str]:
    """Stressed target readings printed by a redirect partition («ЛИШ¹ див. лише́1.» → ['лише́'])."""
    start, end = part["span"]
    match = PART_REDIRECT_TARGET.search(source["article_text"][start:end])
    if not match:
        return []
    norm = _normalize_stressed_token(match.group(1), source["table"])
    return split_stress_readings(norm) if norm else []


def substantivized_noun_senses(
    source: dict[str, Any],
    part: dict[str, Any],
    *,
    feminine_lemma: str | None = None,
    head_readings: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Senses/subsenses inside an adjective partition explicitly marked «у знач. ім.» with a definition.

    When `feminine_lemma` is set (e.g. «наречена» inside «наречений»), only senses whose qualifier
    explicitly names that feminine form with «ж.» (and agreeing stress if marked) are returned.
    """
    if "adj" not in partition_pos(source, part):
        return []
    extracted = senses(source, part)["senses"]
    out: list[dict[str, Any]] = []
    for item in extracted:
        raw_qual = item.get("qualifier") or ""
        qual = plain(raw_qual).casefold()
        match = IN_MEANING_POS.search(qual)
        if not (match and match.group(1) == "ім" and item.get("definition")):
            continue
        if feminine_lemma is not None:
            if not re.search(rf"(?<![\w-]){re.escape(feminine_lemma)}(?![\w-])", qual):
                continue
            if not re.search(r"(?:^|[ ,;])ж\.(?=[,;\s]|$)", qual):
                continue
            if head_readings:
                q_start, q_end = [int(n) for n in item["qualifier_locator"].split("[")[1].rstrip("]").split(":")]
                q_readings = [r for k, r, _ in _header_tokens_from_span(source, q_start, q_end) if k == feminine_lemma]
                if q_readings and not any(r in head_readings for r in q_readings):
                    continue
        out.append(item)
    return out


def noninfl_senses(source: dict[str, Any], part: dict[str, Any]) -> list[dict[str, Any]]:
    """Senses/subsenses explicitly marked «невідм.» with a definition (e.g. «мінус» / «плюс» s2)."""
    extracted = senses(source, part)["senses"]
    return [
        item
        for item in extracted
        if item.get("definition") and NONINFL_QUALIFIER.search(plain(item.get("qualifier") or "").casefold())
    ]


def shared_aspect_partner(
    aspect_heads_list: list[dict[str, Any]] | None,
    lemma: str,
) -> dict[str, Any] | None:
    """Return the paired imperfective header entry when an article header explicitly names both partners for `lemma`."""
    key = _head_key(lemma)
    heads = aspect_heads_list or []
    names_self_perf = any(ah.get("aspect") == "perf" and ah.get("head") == key for ah in heads)
    if not names_self_perf:
        return None
    for ah in heads:
        if ah.get("aspect") == "imperf" and ah.get("head") and ah.get("head") != key:
            return ah
    return None


_DOK_DO_REF_RE = re.compile(
    r"^\s*док\.\s+до\s+([А-Яа-яЄєІіЇїҐґ'’ʼ`́-]+)(.*)$",
    re.IGNORECASE,
)
_DOK_DO_SUP_RE = re.compile(r"([¹²³⁴⁵⁶⁷⁸⁹])$")
_DOK_DO_TAIL_SUP_RE = re.compile(r"^([¹²³⁴⁵])")
_DOK_DO_TAIL_ROMAN_RE = re.compile(r"^\s+([IVX]+)(?:\s+(\d{1,2})\b)?(?:\s*[,).–-]|$)")
_DOK_DO_SENSE_NUM_RE = re.compile(r"\(\s*[ув]\s+(\d{1,2})\s+знач\.", re.IGNORECASE)
_DOK_DO_BARE_NUM_RE = re.compile(r"^\s+(\d{1,2})(?:\s*[,).–-]|$)")


def parse_perfective_partner_ref(definition: str) -> dict[str, Any] | None:
    """Parse a «Док. до X» sense into target lemma, stressed readings, optional homonym, and optional sense_num."""
    match = _DOK_DO_REF_RE.match(definition or "")
    if not match:
        return None
    raw_target = match.group(1)
    tail = match.group(2) or ""
    homonym: str | None = None
    sup_m = _DOK_DO_SUP_RE.search(raw_target)
    if sup_m:
        homonym = sup_m.group(1)
        raw_target = raw_target[: sup_m.start()]
    else:
        tail_sup = _DOK_DO_TAIL_SUP_RE.match(tail)
        if tail_sup:
            homonym = tail_sup.group(1)
            tail = tail[tail_sup.end() :]
    head_readings: list[str] = []
    if ACUTE in raw_target or "`" in raw_target:
        norm = vts_stress(raw_target) if "`" in raw_target else raw_target.replace("’", "'").replace("ʼ", "'")
        head_readings = split_stress_readings(norm.strip("-").lower())
    target = _head_key(raw_target.strip("-"))
    if not target:
        return None
    sense_num: int | None = None
    num_m = _DOK_DO_SENSE_NUM_RE.search(tail)
    if num_m:
        sense_num = int(num_m.group(1))
    else:
        rom_m = _DOK_DO_TAIL_ROMAN_RE.match(tail)
        if rom_m:
            if homonym is None:
                homonym = rom_m.group(1)
            if rom_m.group(2):
                sense_num = int(rom_m.group(2))
        else:
            bare_m = _DOK_DO_BARE_NUM_RE.match(tail)
            if bare_m:
                sense_num = int(bare_m.group(1))
    return {
        "target": target,
        "head_readings": head_readings,
        "homonym": homonym,
        "sense_num": sense_num,
    }


def is_combined_aspect_article(
    aspect_heads_list: list[dict[str, Any]] | None,
    redirect: dict[str, Any] | None,
    lemma: str,
) -> bool:
    """True when the bound article is a combined `недок., ... док.` pair or redirects a perfective to another lemma."""
    aspects = {str(ah.get("aspect") or "") for ah in (aspect_heads_list or []) if ah.get("aspect")}
    if {"imperf", "perf"} <= aspects:
        return True
    return bool(redirect and redirect.get("to") and _head_key(str(redirect["to"])) != _head_key(lemma))


def _verb_infinitive_aspects(
    raw_token: str,
    analyses: Callable[[str], list[dict[str, Any]]] | None,
    ulif_entries: Callable[[str], list[dict[str, Any]]] | None,
) -> set[str]:
    """VESUM aspect set (`{'perf'}`, `{'imperf'}`, `{'imperf', 'perf'}`, or empty) for a verb infinitive token."""
    bare = plain(raw_token).replace("’", "'").replace("ʼ", "'").lower()
    if analyses is None:
        return set()
    rows = [
        row
        for row in analyses(bare)
        if row.get("pos") == "verb"
        and "inf" in str(row.get("tags") or "").split(":")
        and not (set(str(row.get("tags") or "").split(":")) & _VESUM_NONCLEAN)
    ]
    if not rows:
        return set()
    aspects = {"perf" if "perf" in str(r.get("tags") or "").split(":") else "imperf" for r in rows}
    if len(aspects) > 1 and ACUTE in raw_token and ulif_entries is not None:
        stressed = raw_token.replace("’", "'").replace("ʼ", "'").lower()
        ul_aspects: set[str] = set()
        for entry in ulif_entries(bare):
            if entry.get("status") != "ok":
                continue
            head = str(entry.get("headword") or "").replace("’", "'").replace("ʼ", "'").lower()
            if head != stressed:
                continue
            label = str(entry.get("label") or "")
            if re.search(r"(?<![\w])недоконаного", label):
                ul_aspects.add("imperf")
            if re.search(r"(?<![\wе])доконаного", label) or "і доконаного" in label:
                ul_aspects.add("perf")
        if len(ul_aspects) == 1:
            return ul_aspects
    return aspects


def classify_perfective_sense(
    sense: dict[str, Any],
    *,
    analyses: Callable[[str], list[dict[str, Any]]] | None = None,
    ulif_entries: Callable[[str], list[dict[str, Any]]] | None = None,
    is_combined_article: bool = False,
    pair_names_both: bool = False,
    own_entries: set[int] | None = None,
) -> str:
    """Classify one dictionary sense for a perfective verb using verified aspect evidence and VESUM.

    Returns:
      - `'imperfective_only'`: explicitly tagged only imperfective (`тільки недок.` / `недок.`)
      - `'perfective'`: attested perfective verbal lead or explicit perfective sense (highest priority)
      - `'shared_pair'`: shared sense from a paired article whose header names both aspect partners
        (excluding `imperfective_only` and `non_verbal`)
      - `'imperfective'`: literal imperfective wording or cross-reference to an imperfective-only verb
      - `'non_verbal'`: explicitly marked non-verbal (`у знач. част.` / `виг.` / `вставн.` / `спол.`)
      - `'unresolved'`: combined-article sense whose wording cannot be attested as perfective or paired
    """
    qual_raw = str(sense.get("qualifier") or "")
    qual = plain(qual_raw).casefold()
    if re.search(r"у\s+знач\.\s+(?:[а-яіїєґ'’ʼ-]+\.\s+)*(?:част\.|виг\.|вставн\.|спол\.|прийм\.)", qual):
        return "non_verbal"
    has_imperf_qual = bool(IMPERF_ONLY_QUAL.search(qual))
    has_perf_qual = bool(PERF_EXPLICIT_QUAL.search(qual))
    if has_imperf_qual and not has_perf_qual:
        return "imperfective_only"
    if has_perf_qual and not has_imperf_qual:
        return "perfective"

    # A sense restricted via «наказ. сп. <form>» exclusively to this perfective verb's own imperative
    # (e.g. «дай» on дати) is explicitly perfective-scoped.
    if own_entries and analyses is not None:
        impr_forms = imperative_qualifier_forms(qual_raw)
        if impr_forms:
            matched_own = False
            for word in impr_forms:
                entries = {
                    int(row["entry_id"])
                    for row in analyses(word)
                    if row.get("pos") == "verb" and "impr" in str(row.get("tags") or "").split(":")
                }
                if entries and (entries & own_entries):
                    matched_own = True
            if matched_own:
                return "perfective"

    defn = str(sense.get("definition") or "").strip()
    if not defn:
        return "unresolved"

    # «Док. до <verb>» points to an imperfective verb article and is not itself a paired-header shared sense.
    dok_m = DOK_DO_REF.match(defn)
    if dok_m:
        ref = sense.get("cross_reference")
        if isinstance(ref, dict) and ref.get("status") == "resolved":
            verdicts = {
                classify_perfective_sense(
                    {"definition": meaning["definition"], "qualifier": ""},
                    analyses=analyses,
                    ulif_entries=ulif_entries,
                    is_combined_article=True,
                    pair_names_both=False,
                )
                for meaning in ref["meanings"]
            }
            return verdicts.pop() if len(verdicts) == 1 else "unresolved"
        target = _head_key(dok_m.group(1))
        t_aspects = _verb_infinitive_aspects(target, analyses, ulif_entries)
        if not t_aspects or "imperf" in t_aspects:
            return "imperfective"
        return "perfective"

    # Extract matrix predicate infinitive(s) from the opening definition clause (before ';', '(',
    # or subordinate/contrast markers).
    stop_m = SUBORD_CLAUSE_STOP.search(defn)
    opening = defn[: stop_m.start()] if stop_m else defn
    raw_tokens = STRESSED_TOKEN.findall(opening)
    matrix_aspects: list[set[str]] = []
    prev_bare = ""
    for raw_tok in raw_tokens:
        bare = plain(raw_tok).replace("’", "'").replace("ʼ", "'").lower()
        if prev_bare in PREPOSITION_TOKENS:
            prev_bare = bare
            continue
        aspects = _verb_infinitive_aspects(raw_tok, analyses, ulif_entries)
        prev_bare = bare
        if not aspects:
            continue
        matrix_aspects.append(aspects)
        # Once a phase/modal governor (e.g. «Почати пересуватися») opens the definition, its
        # governed complement infinitive does not alter the matrix aspect.
        if bare in INFINITIVE_GOVERNORS:
            break

    if matrix_aspects:
        if all(a == {"perf"} for a in matrix_aspects):
            return "perfective"
        if any(a == {"imperf"} for a in matrix_aspects):
            return "shared_pair" if pair_names_both else "imperfective"
        # Ambiguous matrix infinitive (e.g. «Подавати допомогу» where подавати has both imperf/perf
        # entries in VESUM): a paired article naming both partners yields a shared sense; an
        # unpaired combined redirect stays imperfective.
        if is_combined_article:
            return "shared_pair" if pair_names_both else "imperfective"
        return "perfective"

    if is_combined_article:
        return "shared_pair" if pair_names_both else "unresolved"
    return "perfective"


# ------------------------------------------------------------------ allowlisted phraseology


_SUM20_PHRASE_HEAD = re.compile(r"\((\d{1,3})\)\s+([^–—\n]{2,180}?)\s+[–—]\s+")
_VTS_PHRASE_HEAD = re.compile(r"(?:^|[.?!]\s+)([А-ЯІЇЄҐ][А-Яа-яЄєІіЇїҐґ'’ʼ`\u0301\s(),!;/-]{2,100}?)\s+—\s+")
_PHRASE_OPTIONAL_BRACKET = re.compile(r"\[[^\]]*\]")
_PHRASE_ANGLE_VARIANT = re.compile(r"<([^<>]{2,120})>")
_PHRASE_MULTI_TIME_CONFLATION = re.compile(
    r"\(\s*(?:дня|вечора|удень|увечері|ввечері)\s*(?:,\s*(?:дня|вечора|удень|увечері|ввечері))*\s*\)",
    re.IGNORECASE,
)


def _norm_phrase_key(text: str) -> str:
    cleaned = plain(text).replace("`", "").replace("’", "'").replace("ʼ", "'").replace("\ufffd", "")
    cleaned = re.sub(r"[^А-Яа-яЄєІіЇїҐґ' -]+", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def _phrase_head_variants(raw_head: str) -> list[str]:
    """Expand СУМ-20/ВТС phrase head variants (`До́брий ра́нок! <До́брого ра́нку!>`, `Як [ідуть ...] спра́ви`)."""
    cleaned = raw_head.replace("\ufffd", "")
    variants: list[str] = []
    for angle in _PHRASE_ANGLE_VARIANT.findall(cleaned):
        # Strip leading qualifiers like «рідше» inside angle brackets.
        body = re.sub(r"^\s*(?:рідше|розм\.|заст\.|діал\.)\s+", "", angle, flags=re.IGNORECASE)
        variants.append(body)
    main = _PHRASE_ANGLE_VARIANT.sub("", cleaned)
    for part in re.split(r";", main):
        variants.append(part)
        if "[" in part:
            variants.append(_PHRASE_OPTIONAL_BRACKET.sub(" ", part))
    out: list[str] = []
    for v in variants:
        key = _norm_phrase_key(v)
        if key and key not in out:
            out.append(key)
    return out


def phrase_entries(source: dict[str, Any], phrase: str) -> list[dict[str, Any]]:
    """Extract exact verbatim phraseology definitions for `phrase` from one allowlisted dictionary article.

    Rejects multi-time conflated entries like «Доброго ранку (дня, вечора) — ... вранці (удень, увечері)»
    and never falls back to a single component's unrelated sense 1.
    """
    target_key = _norm_phrase_key(phrase)
    if not target_key:
        return []
    text = source["article_text"]
    footer = FOOTER.search(text)
    end = footer.start() if footer else len(text)
    body = text[:end]
    table = source["table"]
    pattern = _VTS_PHRASE_HEAD if table == "slovnyk_me_entries" else _SUM20_PHRASE_HEAD
    out: list[dict[str, Any]] = []
    for match in pattern.finditer(body):
        if table == "slovnyk_me_entries":
            raw_head = match.group(1)
            head_start, head_end = match.start(1), match.end(1)
        else:
            raw_head = match.group(2)
            head_start, head_end = match.start(2), match.end(2)
        def_start = match.end()
        # End at the first sentence stop not inside abbreviations like «і т. ін.».
        def_end = _end_of_definition(body, def_start, min(end, def_start + 360))
        raw_def = body[def_start:def_end]
        # Skip cross-reference stubs like «... див. ранок» inside phraseology.
        if re.search(r"(?<![\w-])див\.\s+", raw_head, re.IGNORECASE):
            continue
        if _PHRASE_MULTI_TIME_CONFLATION.search(raw_head) or _PHRASE_MULTI_TIME_CONFLATION.search(raw_def):
            continue
        if target_key not in _phrase_head_variants(raw_head):
            continue
        definition = raw_def.strip()
        if not definition:
            continue
        out.append(
            {
                "phrase": target_key,
                "head_text": raw_head.replace("\ufffd", "").strip(),
                "head_locator": _locator(source, head_start, head_end),
                "definition": definition,
                "definition_locator": _locator(source, def_start, def_end),
                "source": table,
                "source_label": SOURCE_LABELS[table],
                "id": source["id"],
                "sha256": source["sha256"],
            }
        )
    return out


def lookup_phrase_sense(readers: Any, phrase: str) -> dict[str, Any] | None:
    """Resolve one exact phraseology definition under allowlist precedence (СУМ-20 → mirror → ВТС; never СУМ-11)."""
    if not all(hasattr(readers, attr) for attr in ("sum20_official", "sum20_mirror", "vts")):
        return None
    tokens = [t.lower().replace("’", "'").replace("ʼ", "'") for t in WORD.findall(plain(phrase))]
    if len(tokens) < 2:
        return None
    # Collect candidate dictionary headwords (content lemmas first, via VESUM when available, plus surface tokens).
    lookup_keys: list[str] = []
    analyses_fn = getattr(readers, "analyses", None)
    for tok in reversed(tokens):
        if len(tok) <= 2 and tok in PREPOSITION_TOKENS:
            continue
        if analyses_fn is not None:
            for row in analyses_fn(tok):
                if set(str(row.get("tags") or "").split(":")) & _VESUM_NONCLEAN:
                    continue
                lem = str(row.get("lemma") or "").lower().replace("’", "'").replace("ʼ", "'")
                if lem and lem not in lookup_keys:
                    lookup_keys.append(lem)
        if tok not in lookup_keys:
            lookup_keys.append(tok)

    for method in ("sum20_official", "sum20_mirror", "vts"):
        reader = getattr(readers, method)
        for key in lookup_keys:
            for source in reader(key):
                if is_empty_stub(source) or redirect_target(source):
                    continue
                hits = phrase_entries(source, phrase)
                if hits:
                    return hits[0]
    return None
