"""Compile frozen A1 selections into canonical `word-card.v3` records (design v9).

Mechanical facts (identity, POS, forms, stress, synthesized cells, dictionary partition,
senses, government, aspect partners) come from read-only store readers. The editorial choices,
a homonym card's dictionary partition and a card's example, are recorded decisions checked against
the stores; an example reaches the learner card only through the full-passage admission and
independent review of design §6.A (`examples.admit`). Ukrainian is the only card language: there are
no translations and the English toggle defaults to off everywhere.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import dictionary as dic
from . import sense_identity
from .examples import ADMISSIONS, admit, meaning_form_link
from .paradigm import (
    AuxForms,
    StressContext,
    blockers,
    cell_stress,
    conjugation_class,
    is_clean,
    make_cell,
    nominal_layout,
    nominal_table,
    nonstandard,
    notices,
    tag_parts,
    ulif_plural_cells,
    ulif_row_stress,
    verb_aspect,
    verb_column,
    verb_derivatives,
)
from .sources import ACUTE, Refusal, SourceReaders, digest, plain, require, single_mark_readings, text_sha256

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = "registry/atlas/a1-v9"
PILOT = f"{REGISTRY}/pilot.json"
RECORDS = f"{REGISTRY}/records.jsonl"
RECEIPT = f"{REGISTRY}/receipt.json"
SELECTION = "registry/atlas/a1/selection.json"
SCHEMA = "word-card.v3"
POS_LABELS = {
    "noun": "іменник",
    "adj": "прикметник",
    "pron": "займенник",
    "numr": "числівник",
    "verb": "дієслово",
    "adv": "прислівник",
    "prep": "прийменник",
    "conj": "сполучник",
    "part": "частка",
    "intj": "вигук",
    "noninfl": "незмінюване слово",
}
ULIF_POS = {
    "noun": ("іменник", "множинний іменник"),
    "adj": ("прикметник",),
    "pron": ("займенник", "прикметник", "іменник"),
    "numr": ("числівник",),
    "verb": ("дієслово",),
    "adv": ("прислівник",),
    "prep": ("прийменник",),
    "conj": ("сполучник",),
    "part": ("частка",),
    "intj": ("вигук",),
    "noninfl": ("присудкове слово", "незмінюване слово", "прислівник", "прийменник", "сполучник", "частка", "вигук"),
}
INVARIABLE = ("adv", "prep", "conj", "part", "intj", "noninfl")
PLURAL_ARTICLE_NOTE = "стаття про множину"
PRINTED_GENDER = re.compile(r"(?<![\w-])(ч|ж|с)\.(?=[,\s]|$)")
HOMONYM_FORM_HOLDS = ("held:meaning_form_link_unresolved", "held:homonym_ulif_entry_missing")
GENDERS = {"m": "чоловічий рід", "f": "жіночий рід", "n": "середній рід"}
PRON_TYPES = {
    "pers": "особовий",
    "refl": "зворотний",
    "pos": "присвійний",
    "dem": "вказівний",
    "int": "питальний",
    "rel": "відносний",
    "neg": "заперечний",
    "def": "означальний",
    "ind": "неозначений",
}
EXAMPLE_MAX = 140
ULIF_NO_PLURAL_NOTE = "УМІФ не подає форм множини"
ULIF_SEVEN_CASES = frozenset({"називний", "родовий", "давальний", "знахідний", "орудний", "місцевий", "кличний"})


# ---------------------------------------------------------------------- identity


def teaching_pos(tags: str) -> str:
    """v9 §1: `adj:pron`/`noun:pron` teach as pronouns, `adj:numr` as numerals."""
    parts = tag_parts(tags)
    if parts[0] in ("noun", "adj") and "pron" in parts:
        return "pron"
    if parts[0] == "adj" and "numr" in parts:
        return "numr"
    return parts[0]


def citation(forms: list[dict[str, Any]], lemma: str) -> dict[str, Any]:
    usable = [form for form in forms if form["form"] == lemma and is_clean(form["tags"])]
    require(usable, "vesum_citation_form_missing")
    return usable[0]


def clean_entries(readers: SourceReaders, lemma: str, stored: str) -> list[int]:
    out = []
    for entry in readers.lemma_entries(lemma, stored):
        forms = readers.entry_forms(entry)
        if any(f["form"] == lemma and is_clean(f["tags"]) for f in forms):
            out.append(entry)
    return out


def _aspect_label(label: str) -> set[str]:
    found = set()
    if re.search(r"(?<![\w])недоконаного", label):
        found.add("imperf")
    if re.search(r"(?<![\wе])доконаного", label) or "і доконаного" in label:
        found.add("perf")
    return found


def sum20_homonym(
    readers: SourceReaders, lemma: str, candidates: list[dict[str, Any]]
) -> tuple[dict[str, Any] | None, str | None]:
    """Pick one of several ULIF homonyms only when СУМ-20 prints exactly one of them as a head.

    ULIF homonyms with different stress (дя́кувати / дякува́ти) are separated by СУМ-20 alone:
    the homonym whose stressed headword is an article head binds, with that head's locator as
    evidence. No СУМ-20 article, or heads for several candidates, leaves the card blocked.
    """
    heads: dict[str, str] = {}
    for source in readers.sum20_official(lemma) + readers.sum20_mirror(lemma):
        if dic.redirect_target(source):
            continue
        for part in dic.partitions(source, lemma):
            head = (part.get("head") or "").lower()
            if ACUTE in head:
                heads.setdefault(head, dic._locator(source, *part["span"]))
    matched = [e for e in candidates if e["headword"].lower() in heads]
    if len(matched) != 1:
        return None, None
    return matched[0], heads[matched[0]["headword"].lower()]


def _ulif_pick_matches(entry: dict[str, Any], pick: dict[str, Any]) -> bool:
    """Match a recorded ULIF pick against the store entry.

    Requires exact `sense_gloss` when ULIF prints one; accepts an empty ULIF `sense_gloss` only when
    the recorded pick also has an empty gloss and matches the entry's exact stressed `headword`.
    """
    if not isinstance(pick, dict):
        return False
    sha = pick.get("sha256")
    if sha is not None and (not isinstance(sha, str) or (sha and entry.get("sha256") != sha)):
        return False
    headword = pick.get("headword")
    if headword is not None and (not isinstance(headword, str) or (headword and entry["headword"] != headword)):
        return False
    gloss = pick.get("sense_gloss")
    if gloss is not None and not isinstance(gloss, str):
        return False
    if entry["gloss"]:
        return bool(entry["gloss"] == gloss)
    return (gloss or "") == "" and bool(headword) and entry["headword"] == headword


def gloss_homonym(
    candidates: list[dict[str, Any]], decision: dict[str, Any] | None
) -> tuple[dict[str, Any] | None, str | None]:
    """The ULIF homonym named by a recorded sense decision, checked against ULIF's own gloss or headword.

    The decision names the entry and quotes its `sense_gloss` (or, when ULIF has an empty gloss, its
    exact stressed `headword`); a decision whose entry is not a candidate or does not match the store
    is refused, never trusted.
    """
    if decision is None:
        return None, None
    entry = next((e for e in candidates if e["id"] == decision["ulif_entry_id"]), None)
    require(entry is not None, f"homonym_decision_entry_not_candidate:{decision['ulif_entry_id']}")
    assert entry is not None
    require(_ulif_pick_matches(entry, decision), f"homonym_decision_gloss_mismatch:{entry['id']}")
    evidence = f"sense_gloss {entry['gloss']}" if entry["gloss"] else f"headword {entry['headword']}"
    return entry, f"ulif_dictua_entries:{entry['id']} {evidence} ({decision['decided_by']})"


def label_facts(label: str) -> dict[str, Any]:
    """Animacy, gender and plural-only status a ULIF grammatical label prints."""
    return {
        "anim": "істота" in label,
        "gender": next(
            (g for g, word in (("m", "чоловічого"), ("f", "жіночого"), ("n", "середнього")) if word in label), None
        ),
        "ns": label.startswith("множинний іменник"),
    }


def label_homonym(candidates: list[dict[str, Any]], tags: str) -> tuple[dict[str, Any] | None, str | None]:
    """The one ULIF homonym whose grammar label agrees with the card's VESUM entry (рись: істота)."""
    parts = tag_parts(tags)
    if parts[0] != "noun":
        return None, None
    vesum = {
        "anim": "anim" in parts,
        "gender": next((g for g in ("m", "f", "n") if g in parts), None),
        "ns": "ns" in parts,
    }
    fitting = [e for e in candidates if label_facts(e["label"]) == vesum]
    if len(fitting) != 1:
        return None, None
    entry = fitting[0]
    return entry, f"ulif_dictua_entries:{entry['id']} label {entry['label']} = VESUM {tags}"


def _ulif_forms_signature(forms: Any) -> frozenset[tuple[str, str, tuple[str, ...]]] | None:
    """Canonical set of (form, stressed, sorted tags) for comparing ULIF homonym paradigms."""
    if not isinstance(forms, list):
        return None
    out: set[tuple[str, str, tuple[str, ...]]] = set()
    for f in forms:
        if not isinstance(f, dict) or not isinstance(f.get("form"), str):
            return None
        stressed = f.get("stressed")
        if stressed is not None and not isinstance(stressed, str):
            return None
        tags = f.get("tags")
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            return None
        out.add((f["form"].lower(), (stressed or "").lower(), tuple(sorted(tags))))
    return frozenset(out)


def _identical_ulif_homonyms(readers: SourceReaders, matching: list[dict[str, Any]]) -> bool:
    """True when every same-POS ULIF entry prints the same stressed headword and identical stressed forms."""
    if len(matching) < 2 or len({e["headword"].lower() for e in matching}) != 1:
        return False
    forms_fn = getattr(readers, "ulif_forms", None)
    if forms_fn is None:
        return False
    sigs = [_ulif_forms_signature(forms_fn(e["id"])) for e in matching]
    if any(sig is None or not sig for sig in sigs):
        return False
    return len(set(sigs)) == 1


def ulif_binding(
    readers: SourceReaders,
    lemma: str,
    teaching: str,
    aspect: str | None,
    decision: dict[str, Any] | None = None,
    citation_tags: str | None = None,
) -> dict[str, Any]:
    """Bind the lexeme to one ULIF entry by POS (and, for verbs, by aspect label)."""
    fetched = readers.ulif_entries(lemma)
    if all(e["status"] == "not_found" for e in fetched):
        return {"state": "unresolved:ulif_entry_missing", "candidates": []}
    parsed = [e for e in fetched if e["status"] == "ok"]
    if not parsed:
        # ULIF lists the headword but its entry did not parse (він): no paradigm table to read.
        return {"state": "unresolved:ulif_entry_unparsed", "candidates": [[e["id"], e["status"]] for e in fetched]}
    # A capitalised ULIF headword is usually a proper name (Зима́, Вікно́): design §4.B excludes it.
    # Holiday common nouns that ULIF prints only capitalised (Вели́кдень, Святве́чір) bind only when
    # no lowercase entry exists and the single capitalised entry matches VESUM gender/animacy/number.
    entries = [e for e in parsed if not e["headword"][:1].isupper()]
    if not entries:
        if teaching == "noun" and citation_tags and "ns" not in tag_parts(citation_tags):
            cap_noun = [e for e in parsed if e["label"].startswith(ULIF_POS["noun"])]
            cap_entry, _ = label_homonym(cap_noun, citation_tags)
            if cap_entry is not None and len(cap_noun) == 1:
                entries = [cap_entry]
        if not entries:
            return {"state": "unresolved:ulif_entry_missing", "candidates": [[e["id"], e["headword"]] for e in parsed]}
    by_pos = [e for e in entries if e["label"].startswith(ULIF_POS[teaching])]
    if not by_pos and teaching == "adj" and citation_tags and "adjp" in tag_parts(citation_tags):
        by_pos = [e for e in entries if e["label"].startswith("дієприкметник")]
    if not by_pos:
        return {
            "state": "unresolved:pos_label_conflict",
            "candidates": [[e["id"], e["headword"], e["label"]] for e in entries],
        }
    if teaching == "verb":
        matching = [e for e in by_pos if aspect in _aspect_label(e["label"])]
        if not matching:
            # Design-approval defect 1: a ULIF entry exists but its aspect label disagrees with
            # VESUM (покупати, поспілкуватися). Kept apart from a missing entry.
            return {
                "state": "unresolved:aspect_label_conflict",
                "candidates": [[e["id"], e["headword"], e["label"]] for e in by_pos],
            }
    else:
        matching = by_pos
        if not matching:
            return {
                "state": "unresolved:pos_label_conflict",
                "candidates": [[e["id"], e["headword"], e["label"]] for e in entries],
            }
    decided_by = None
    if decision is not None:
        # (1) A recorded decision is always checked against ULIF's own gloss, even when only one
        # candidate is left: a missing or replaced entry is refused, never silently swapped.
        entry, decided_by = gloss_homonym(matching, decision)
    elif len(matching) > 1:
        # (2) ULIF's grammar label against the card's VESUM entry, (3) СУМ-20, (4) identical
        # stressed headword + forms across all same-POS ULIF entries; otherwise stay unseparated.
        entry, decided_by = None, None
        if citation_tags:
            entry, decided_by = label_homonym(matching, citation_tags)
        if entry is None:
            entry, decided_by = sum20_homonym(readers, lemma, matching)
        if entry is None and _identical_ulif_homonyms(readers, matching):
            ids = [e["id"] for e in matching]
            return {
                "decided_by": "identical_ulif_homonyms:" + ",".join(str(i) for i in ids),
                "state": "bound",
                "ulif_entry_id": matching[0]["id"],
                "ulif_entry_ids": ids,
                "headword": matching[0]["headword"],
                "label": matching[0]["label"],
                "sha256": matching[0]["sha256"],
            }
        if entry is None:
            return {
                "state": "unresolved:same_label_homonyms",
                "candidates": [[e["id"], e["headword"], e["label"]] for e in matching],
            }
    else:
        entry = matching[0]
    if entry is None:
        raise Refusal(f"homonym_decision_unresolved:{lemma}")
    return {
        "decided_by": decided_by,
        "state": "bound",
        "ulif_entry_id": entry["id"],
        "headword": entry["headword"],
        "label": entry["label"],
        "sha256": entry["sha256"],
    }


def decided_ulif_binding(
    readers: SourceReaders, lemma: str, teaching: str, picks: list[dict[str, Any]], decided_by: str
) -> dict[str, Any]:
    """The ULIF entries a recorded homonym-card decision names, each checked against its own gloss.

    ULIF may split one dictionary homonym into several entries by sense (зв'язо́к: «засіб
    спілкування …» and «відносини, стосунки …»). A card may bind several only when they print
    the same stressed headword; every slot then needs one agreeing reading across them.
    """
    if not picks:
        # A numbered dictionary homonym that no ULIF entry carries (кава III): no stress source.
        return {"state": "unresolved:homonym_ulif_entry_missing", "decided_by": None, "candidates": []}
    fetched = {e["id"]: e for e in readers.ulif_entries(lemma) if e["status"] == "ok"}
    chosen = []
    for pick in picks:
        entry = fetched.get(pick["ulif_entry_id"])
        require(entry is not None, f"homonym_decision_entry_not_candidate:{pick['ulif_entry_id']}")
        assert entry is not None
        require(entry["label"].startswith(ULIF_POS[teaching]), f"homonym_decision_pos_mismatch:{entry['id']}")
        require(_ulif_pick_matches(entry, pick), f"homonym_decision_gloss_mismatch:{entry['id']}")
        chosen.append(entry)
    require(chosen and len({e["headword"] for e in chosen}) == 1, f"homonym_decision_stress_differs:{lemma}")
    return {
        "decided_by": "; ".join(
            f"ulif_dictua_entries:{e['id']} "
            + (f"sense_gloss {e['gloss']}" if e["gloss"] else f"headword {e['headword']}")
            for e in chosen
        )
        + f" ({decided_by})",
        "state": "bound",
        "ulif_entry_id": chosen[0]["id"],
        "ulif_entry_ids": [e["id"] for e in chosen],
        "headword": chosen[0]["headword"],
        "label": chosen[0]["label"],
        "sha256": chosen[0]["sha256"],
    }


def printed_genitive_conflict(
    source: dict[str, Any], part: dict[str, Any], forms: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """A homonym header's or sense's printed genitive that no form of the shared VESUM entry ends with.

    СУМ-20 and ВТС print a noun's genitive singular after the head («КОСА́¹, и́, ж.»; «I
    зв'`язок-зка, ч.»; «СТІЛ¹, стола́ і сто́лу, ч.») or per sense when senses differ («О́РГАН, ч.
    1. род. а. … 2. род. у.»). A homonym card shares its VESUM entry only when every printed
    alternative is the ending of one of that entry's genitive singular forms; otherwise the
    meaning-to-forms link is in conflict (design §4.A.3). Where senses print their own genitives and
    some agree, only the others are in conflict: see `senses_of_other_genitive`.
    """
    header, senses = _genitive_conflicts(source, part, forms)
    conflicts = [conflict for conflict in senses.values() if conflict]
    return header or (conflicts[0] if conflicts and len(conflicts) == len(senses) else None)


def senses_of_other_genitive(
    source: dict[str, Any], part: dict[str, Any], forms: list[dict[str, Any]], senses: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """`(kept, omitted)`: о́рган «установа» (род. у) is no meaning of the card with the forms of `органа`."""
    other = {number for number, conflict in _genitive_conflicts(source, part, forms)[1].items() if conflict}
    kept = [s for s in senses if str(s["number"]).split(".")[0] not in other]
    omitted = [
        {
            "sense_id": s["sense_id"],
            "number": s["number"],
            "qualifier": s.get("qualifier") or "",
            "locator": s.get("definition_locator") or "",
            "reason": "printed_genitive_not_in_vesum_entry",
        }
        for s in senses
        if s not in kept
    ]
    return kept, omitted


def _genitive_conflicts(
    source: dict[str, Any], part: dict[str, Any], forms: list[dict[str, Any]]
) -> tuple[dict[str, Any] | None, dict[str, dict[str, Any] | None]]:
    """The conflict of the header, or of each sense that prints a genitive (None where it agrees)."""
    text = source["article_text"]
    (h_start, h_end), sense_spans = dic.split_senses(source, part["span"])
    # VESUM marks a singular noun form by its gender (m, f, n), a plural one by `p`.
    genitives = {
        f["form"]
        for f in forms
        if is_clean(f["tags"]) and "v_rod" in tag_parts(f["tags"]) and "p" not in tag_parts(f["tags"])
    }

    def _check_printed(raw: str, start: int, end: int) -> dict[str, Any] | None:
        printed = raw.strip()
        if "-" in printed and not printed.startswith("-"):
            printed = "-" + printed.rsplit("-", 1)[1]
        alternatives = [plain(a).replace("`", "").lstrip("-").strip(" .") for a in re.split(r"\s+і\s+", printed)]
        if all(alt and any(g.endswith(alt) for g in genitives) for alt in alternatives):
            return None
        return {
            "kind": "printed_genitive_not_in_vesum_entry",
            "printed": printed,
            "locator": dic._locator(source, start, end),
            "vesum_genitive_singular": sorted(genitives),
        }

    segment = text[h_start:h_end]
    if source["table"] == "slovnyk_me_entries":
        match = re.match(r"[IVX]+\s+([^,]+),", segment)
    else:
        match = re.match(r"\S+?,\s*([^,]+),", segment)
    if match:
        printed = match.group(1).strip()
        if not re.match(r"^(?:ч|ж|с|мн|невідм)\.", printed, re.IGNORECASE):
            return _check_printed(printed, h_start + match.start(1), h_start + match.end(1)), {}

    per_sense: dict[str, dict[str, Any] | None] = {}
    for sp in sense_spans:
        s_start, s_end = sp["body"]
        sm = re.match(r"\s*(?:[^.]{0,40},\s*)?род\.\s*([^.,;]+)", text[s_start:s_end], re.IGNORECASE)
        if sm:
            per_sense[str(sp["number"])] = _check_printed(sm.group(1), s_start + sm.start(1), s_start + sm.end(1))
    return None, per_sense


def decided_dictionary_block(
    readers: SourceReaders,
    lemma: str,
    decision: dict[str, Any],
    binding: dict[str, Any],
    *,
    teaching: str | None = None,
    head_readings: list[str] | None = None,
    is_plural_only: bool = False,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """The dictionary homonym a recorded decision names, checked against the store."""
    table, source_id = decision["table"], decision["id"]
    pool = readers.sum20_official(lemma) + readers.sum20_mirror(lemma) + readers.vts(lemma)
    source = next((s for s in pool if s["table"] == table and s["id"] == source_id), None)
    require(source is not None, f"homonym_decision_source_not_served:{table}:{source_id}")
    assert source is not None
    require(source["sha256"] == decision["sha256"], f"homonym_decision_source_changed:{table}:{source_id}")
    part = dic.explicit_partition(source, lemma, decision["partition"])
    require(part is not None, f"homonym_decision_partition_missing:{table}:{source_id}:{decision['partition']}")
    assert part is not None
    head = part["head"]
    if ACUTE in head and binding["state"] == "bound":
        # A printed stressed head must be the bound ULIF headword: за́мок is never замо́к.
        require(head == binding["headword"].lower(), f"homonym_decision_head_stress_mismatch:{decision['partition']}")
    redirect = None
    printed_as = lemma
    source_note: str | None = None
    if part.get("pos") == "redirect" and part.get("redirect_to"):
        target = part["redirect_to"]
        redirect = {"from": dic._locator(source, *part["span"]), "to": target}
        t_readings = dic.part_redirect_readings(source, part)
        t_hom = part.get("redirect_homonym")
        t_src, t_part, t_reason = _resolve_redirect_target(
            readers,
            lemma,
            target,
            teaching or "noun",
            t_readings,
            homonym=t_hom,
            allow_partial_damage=True,
        )
        if t_src is None or t_part is None or dic.redirect_target(t_src):
            return (
                {"state": "unresolved:redirect_" + (t_reason or "chain"), "senses": [], "redirect": redirect},
                None,
            )
        source, part, printed_as = t_src, t_part, target
        if (teaching or "noun") == "noun" and not is_plural_only:
            (th_start, th_end), _ = dic.split_senses(source, part["span"])
            if dic.is_plural_headword_header(source["article_text"][th_start:th_end]):
                if dic.plural_header_prints_singular(source, (th_start, th_end), lemma, head_readings or []):
                    source_note = PLURAL_ARTICLE_NOTE
                else:
                    return (
                        {
                            "state": "unresolved:redirect_plural_headword_definition",
                            "senses": [],
                            "redirect": redirect,
                        },
                        None,
                    )
    block = dic.senses(source, part)
    clean_senses, omitted_damaged = _filter_damaged_senses(readers, printed_as, source, part, block["senses"])
    if omitted_damaged:
        if sum(1 for s in clean_senses if s.get("definition")) <= len(omitted_damaged):
            return {"state": "unresolved:dictionary_definition_damaged", "senses": [], "redirect": redirect}, None
        block["senses"] = clean_senses
        block["omitted_damaged_senses"] = omitted_damaged
    block["printed"] = printed_article(readers, printed_as, source, part, block["senses"])
    if source_note:
        block["source_note"] = source_note
        block["source_label"] = f"{block['source_label']} ({source_note})"
        block["header"]["source_note"] = source_note
    if teaching == "verb":
        (h_start, h_end), _ = dic.split_senses(source, part["span"])
        block["aspect_heads"] = dic.aspect_heads(source, (h_start, h_end))
        block["aspect_references"] = dic.aspect_references(source, part["span"])
    else:
        block["aspect_heads"], block["aspect_references"] = [], []
    block["state"] = "bound"
    block["redirect"] = redirect
    check_genitive = (teaching in (None, "noun")) and redirect is None
    conflict = None
    if check_genitive:
        forms = readers.entry_forms(decision["vesum_entry_id"])
        conflict = printed_genitive_conflict(source, part, forms)
        if conflict is None:
            block["senses"], other = senses_of_other_genitive(source, part, forms, block["senses"])
            if other:
                block["omitted_damaged_senses"] = [*(block.get("omitted_damaged_senses") or []), *other]
    return block, conflict


# ---------------------------------------------------------------------- dictionary


_SUP_TO_INT = {ch: idx for idx, ch in enumerate("¹²³⁴⁵⁶⁷⁸⁹", start=1)}
_ROMAN_TO_INT = {label: idx for idx, label in enumerate(dic.ROMAN_ORDER, start=1)}
_SENSE_PART_RE = re.compile(r"^(?:.+:)?s\d+$")


def _pos_fits(teaching: str, printed: set[str | None]) -> bool:
    """A partition fits when it prints no grammar label, or one label is this lexeme's POS."""
    labels = printed - {None}
    if "redirect" in labels:
        return False
    return (
        not labels
        or teaching in labels
        or (teaching == "pron" and "adj" in labels)
        or (teaching in ("adv", "noninfl") and "predic" in labels)
    )


def _head_matches(head: str | None, head_readings: list[str]) -> bool:
    """True when `head` prints no acute or at least one of its stress readings is in `head_readings`."""
    if not head_readings or not head or ACUTE not in head:
        return True
    readings = dic.split_stress_readings(head) or [head]
    return any(reading in head_readings for reading in readings)


def _homonym_index(marker: str | None) -> int | None:
    if not marker:
        return None
    token = marker.strip()
    if token in _SUP_TO_INT:
        return _SUP_TO_INT[token]
    if token in _ROMAN_TO_INT:
        return _ROMAN_TO_INT[token]
    if token.isdigit():
        return int(token)
    return None


def _partition_homonym_index(source: dict[str, Any], part: dict[str, Any]) -> int | None:
    label = part.get("partition") or ""
    if label in _ROMAN_TO_INT:
        return _ROMAN_TO_INT[label]
    if label and label[-1] in _SUP_TO_INT:
        return _SUP_TO_INT[label[-1]]
    start, end = part["span"]
    match = re.match(r"\s*[А-ЯІЇЄҐа-яіїєґ'’ʼ`́-]+([¹²³⁴⁵⁶⁷⁸⁹])", source["article_text"][start:end])
    if match:
        return _SUP_TO_INT[match.group(1)]
    return None


def printed_article(
    readers: SourceReaders, spelling: str, source: dict[str, Any], part: dict[str, Any], senses: list[dict[str, Any]]
) -> dict[str, Any]:
    """Every article that this dictionary prints for the spelling, as evidence (`sense_identity`), and which is ours.

    Also writes into each sense the hashes of its quotations, which show a divided meaning.
    """
    served = {
        "sum20_articles": readers.sum20_official,
        "sum20_mirror_articles": readers.sum20_mirror,
        "slovnyk_me_entries": readers.vts,
    }[source["table"]](spelling)

    def label(at: dict[str, Any]) -> str:
        # «КОСА́²:s3» and «s1» are parts of one article.
        return re.sub(r"(^|:)s\d.*|^article", "", str(at.get("partition") or ""))

    found: dict[tuple[int, str], tuple[dict[str, Any], list[dict[str, Any]]]] = {}
    for row in [row for row in served if not dic.is_empty_stub(row)]:
        for at in dic.partitions(row, spelling) or [{"head": None, "span": [0, len(row["article_text"])]}]:
            found.setdefault((row["id"], label(at)), (row, []))[1].append(at)
    # A recorded decision may name our article by another label («¹» for «КОСА́¹»), so its place in the row finds it.
    at = part["span"][0]
    spans = {key: [edge for p in parts for edge in p["span"]] for key, (_, parts) in found.items()}
    mine = next((k for k, s in spans.items() if k[0] == source["id"] and min(s) <= at < max(s)), (source["id"], "?"))
    found.setdefault(mine, (source, [part]))
    candidates = []
    for (_, name), (row, parts) in found.items():
        start, end = min(at["span"][0] for at in parts), max(at["span"][1] for at in parts)
        (h_start, h_end), _ = dic.split_senses(row, [start, end])
        text, number = row["article_text"], _partition_homonym_index(row, {**parts[0], "partition": name})
        header, head = text[h_start:h_end], parts[0].get("head")
        candidates.append(sense_identity.article_evidence(text[h_end:end], head, header, number, row.get("key")))
    for sense in senses:
        quotes = [sense_identity.normal(quote["text"]) for quote in sense["illustrations"]]
        sense["quotes"] = [text_sha256(quote)[:12] for quote in quotes]
    return {"own": list(found).index(mine), "candidates": candidates}


def _pron_adverb_partition(
    source: dict[str, Any],
    parts: list[dict[str, Any]],
    teaching: str,
    head_readings: list[str],
) -> dict[str, Any] | None:
    """Keep real-definition `pron` senses alongside `teaching` senses on one unified sense-split article.

    Recovers pronominal quantifiers (`скільки`, `стільки`, `ніскільки`) whose `s1` is labeled `займ.`
    while keeping bare case-form cross-references (`чому` 1. «займ., дав. відм. від що 1.») excluded.
    """
    if not parts or not all(_SENSE_PART_RE.match(p["partition"]) for p in parts):
        return None
    kept: list[dict[str, Any]] = []
    has_pron = False
    for part in parts:
        if not _head_matches(part.get("head"), head_readings):
            continue
        pos_set = dic.partition_pos(source, part)
        if _pos_fits(teaching, pos_set):
            kept.append(part)
        elif "pron" in pos_set:
            extracted = dic.senses(source, part)["senses"]
            if extracted and all(item.get("definition") for item in extracted):
                kept.append(part)
                has_pron = True
    if not has_pron or len(kept) <= 1:
        return None
    return {
        "partition": "+".join(p["partition"] for p in kept),
        "parts": kept,
        "pos": teaching,
        "aspect": None,
        "head": kept[0].get("head") or "",
        "span": [kept[0]["span"][0], kept[-1]["span"][1]],
    }


def _vesum_is_infinitive(readers: SourceReaders, word: str) -> bool:
    """True when `word` is an infinitive in VESUM (falls back to suffix when analyses are unmocked)."""
    analyses_fn = getattr(readers, "analyses", None)
    if analyses_fn is None:
        return word.endswith(("ти", "тися", "тись"))
    rows = analyses_fn(word)
    if not rows:
        return word.endswith(("ти", "тися", "тись"))
    return any(row["pos"] == "verb" and "inf" in tag_parts(row["tags"]) for row in rows)


def _vts_definitions(readers: SourceReaders, lemma: str) -> set[str]:
    """Stripped ВТС definitions for `lemma`, used to spot СУМ-20 mirror bare-word tails."""
    out: set[str] = set()
    for src in readers.vts(lemma):
        if dic.is_empty_stub(src) or dic.redirect_target(src):
            continue
        for part in dic.partitions(src, lemma):
            for sense in dic.senses(src, part)["senses"]:
                text = (sense.get("definition") or "").strip()
                if text:
                    out.add(text)
    return out


def _sense_damage_reasons(
    readers: SourceReaders,
    lemma: str,
    source_table: str,
    sense_list: list[dict[str, Any]],
    *,
    source: dict[str, Any] | None = None,
    part: dict[str, Any] | None = None,
) -> list[tuple[dict[str, Any], str | None]]:
    """Per-sense damage reason across `sense_list`, loading ВТС definitions lazily for mirror rows."""
    vts_defs: set[str] | None = None

    def is_inf(word: str) -> bool:
        return _vesum_is_infinitive(readers, word)

    analyses_fn = getattr(readers, "analyses", None)
    is_prep = part is None or part.get("pos") == "prep"
    shown_scopes: list[str | None] = []
    if is_prep:
        for idx, s in enumerate(sense_list):
            major = str(s.get("sense_id") or "").split(".")[0]
            pieces = [str(s.get("definition") or "").strip()]
            # Include only immediately following same-major subsenses that inherit this sense's
            # government (empty `government`), never unshown `sense_body_tail` or subsenses
            # that declare their own government.
            for nxt in sense_list[idx + 1 :]:
                nxt_major = str(nxt.get("sense_id") or "").split(".")[0]
                if nxt_major != major or (nxt.get("government") or []):
                    break
                nxt_def = str(nxt.get("definition") or "").strip()
                if nxt_def:
                    pieces.append(nxt_def)
            shown_scopes.append(" ".join(p for p in pieces if p))
    else:
        shown_scopes = [None] * len(sense_list)

    out: list[tuple[dict[str, Any], str | None]] = []
    for idx, sense in enumerate(sense_list):
        text = sense.get("definition") or ""
        if not text:
            out.append((sense, None))
            continue
        if source_table == "sum20_mirror_articles" and vts_defs is None:
            vts_defs = _vts_definitions(readers, lemma)
        tail = dic.sense_body_tail(source, part, sense) if source is not None and part is not None else None
        govs = sense.get("government") or []
        gov_cases = dic.extract_government_cases(sense) if is_prep else None
        multi_case = any(
            " і " in (str(g.get("reading") or g.get("frame") or ""))
            or "," in (str(g.get("reading") or g.get("frame") or ""))
            for g in govs
        )
        reason = dic.definition_damaged(
            text,
            source_table=source_table,
            vts_definitions=vts_defs,
            is_infinitive=is_inf,
            analyses=analyses_fn,
            is_preposition=is_prep,
            sense_tail=tail,
            multi_case=multi_case,
            gov_cases=gov_cases,
            group_text=shown_scopes[idx] if is_prep else None,
        )
        out.append((sense, reason))
    return out


def _senses_damaged(
    readers: SourceReaders,
    lemma: str,
    source_table: str,
    sense_list: list[dict[str, Any]],
    *,
    source: dict[str, Any] | None = None,
    part: dict[str, Any] | None = None,
) -> str | None:
    """First damage reason across `sense_list`, loading ВТС definitions lazily for mirror rows."""
    for _, reason in _sense_damage_reasons(readers, lemma, source_table, sense_list, source=source, part=part):
        if reason:
            return reason
    return None


def _filter_damaged_senses(
    readers: SourceReaders,
    lemma: str,
    source: dict[str, Any],
    part: dict[str, Any],
    sense_list: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split `sense_list` into `(clean_senses, omitted_damaged_records)`."""
    clean: list[dict[str, Any]] = []
    omitted: list[dict[str, Any]] = []
    for sense, reason in _sense_damage_reasons(readers, lemma, source["table"], sense_list, source=source, part=part):
        if reason:
            omitted.append(
                {
                    "sense_id": sense["sense_id"],
                    "number": sense["number"],
                    "qualifier": sense.get("qualifier") or "",
                    "locator": sense.get("definition_locator") or "",
                    "reason": reason,
                }
            )
        else:
            clean.append(sense)
    return clean, omitted


def _partition_senses(source: dict[str, Any], part: dict[str, Any]) -> list[dict[str, Any]]:
    if part.get("parts"):
        return [item for sub in part["parts"] for item in dic.senses(source, sub)["senses"]]
    if part.get("substantivized_noun"):
        return dic.substantivized_noun_senses(source, part)
    if part.get("noninfl_senses"):
        return dic.noninfl_senses(source, part)
    return list(dic.senses(source, part)["senses"])


def _partition_damage_counts(
    readers: SourceReaders, lemma: str, source: dict[str, Any], part: dict[str, Any]
) -> tuple[int, int]:
    """Return `(damaged_count, clean_count)` of non-empty senses in `part`."""
    if part.get("partition") == "redirect":
        return 0, 1
    senses = [s for s in _partition_senses(source, part) if s.get("definition")]
    damaged = sum(
        1
        for _, reason in _sense_damage_reasons(readers, lemma, source["table"], senses, source=source, part=part)
        if reason
    )
    return damaged, len(senses) - damaged


def _partition_damaged(readers: SourceReaders, lemma: str, source: dict[str, Any], part: dict[str, Any]) -> str | None:
    if part.get("partition") == "redirect":
        return None
    return _senses_damaged(readers, lemma, source["table"], _partition_senses(source, part), source=source, part=part)


def _resolve_dok_do_target(
    readers: SourceReaders,
    target: str,
    head_readings: list[str],
    *,
    preferred_source: str | None = None,
    homonym: str | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
    """Resolve the imperfective partner article X named by «Док. до X», same dictionary first.

    Returns `(source, partition, None)` on an unambiguous non-redirect verb partition, or
    `(None, None, reason)` when X is a redirect (`redirect_chain`), has unresolved homonyms
    (`redirect_dictionary_homonym_unbound`), is damaged, or is missing.
    """
    wanted_hom = _homonym_index(homonym)
    ordered_tables = ["sum20_articles", "sum20_mirror_articles", "slovnyk_me_entries"]
    if preferred_source in ordered_tables:
        ordered_tables = [preferred_source, *(t for t in ordered_tables if t != preferred_source)]
    fetchers = {
        "sum20_articles": readers.sum20_official,
        "sum20_mirror_articles": readers.sum20_mirror,
        "slovnyk_me_entries": readers.vts,
    }
    fallback_reason: str | None = None
    for tbl in ordered_tables:
        group = fetchers[tbl](target)
        if not group:
            continue
        matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
        saw_redirect = False
        saw_unresolved = False
        saw_stress_mismatch = False
        saw_pos_mismatch = False
        saw_homonym_miss = False
        for source in group:
            if dic.is_empty_stub(source):
                continue
            if dic.redirect_target(source):
                saw_redirect = True
                continue
            parts = dic.partitions(source, target)
            if not parts:
                saw_unresolved = True
                continue
            if wanted_hom is not None:
                hom_parts = [p for p in parts if _partition_homonym_index(source, p) == wanted_hom]
                if not hom_parts:
                    saw_homonym_miss = True
                    continue
                parts = hom_parts
            verb_parts = [
                p
                for p in parts
                if p.get("pos") != "redirect"
                and _pos_fits("verb", dic.partition_pos(source, p))
                and p.get("aspect") != "perf"
            ]
            if verb_parts:
                stress_fitting = [p for p in verb_parts if _head_matches(p.get("head"), head_readings)]
                if stress_fitting:
                    for part in stress_fitting:
                        matches.append((source, part))
                else:
                    saw_stress_mismatch = True
                continue
            if any(p.get("pos") == "redirect" for p in parts):
                saw_redirect = True
                continue
            saw_pos_mismatch = True
        if len(matches) == 1:
            if _partition_damaged(readers, target, matches[0][0], matches[0][1]):
                fallback_reason = fallback_reason or "redirect_dictionary_definition_damaged"
                continue
            return matches[0][0], matches[0][1], None
        if len(matches) > 1:
            return None, None, "redirect_dictionary_homonym_unbound"
        if saw_redirect:
            return None, None, "redirect_chain"
        if saw_stress_mismatch:
            fallback_reason = fallback_reason or "redirect_dictionary_head_stress_mismatch"
            continue
        if saw_homonym_miss and not (saw_pos_mismatch or saw_unresolved):
            fallback_reason = fallback_reason or "redirect_dictionary_homonym_unbound"
            continue
        if saw_pos_mismatch:
            fallback_reason = fallback_reason or "redirect_dictionary_pos_mismatch"
            continue
        if saw_unresolved:
            fallback_reason = fallback_reason or "redirect_dictionary_partition_unresolved"
            continue
    return None, None, fallback_reason or "redirect_dictionary_entry_missing"


def _partition_perfective_rank(
    readers: SourceReaders,
    perf_lemma: str,
    source: dict[str, Any],
    part: dict[str, Any],
    *,
    allow_pron: bool = False,
) -> int:
    """Rank one verb partition across dictionaries for a perfective lemma.

    4 = lead sense is genuinely perfective (dictionary-choice preference);
    3 = lead sense is a shared paired-header sense or resolvable «Док. до X»;
    2 = another sense in the article is genuinely perfective, shared_pair, or resolvable «Док. до X»;
    1 = no sense in the article describes the perfective.
    """
    if part.get("partition") == "redirect":
        target = dic.redirect_target(source)
        if not target:
            return 1
        t_src, t_part, _ = choose_partition(
            readers,
            target,
            "verb",
            dic.redirect_target_readings(source),
            homonym=dic.redirect_homonym(source),
            allow_pron=allow_pron,
            allow_redirects=False,
            prefer_perfective_for=perf_lemma,
        )
        if t_src is None or t_part is None or dic.redirect_target(t_src):
            return 1
        return _partition_perfective_rank(readers, perf_lemma, t_src, t_part, allow_pron=allow_pron)
    (h_start, h_end), _ = dic.split_senses(source, part["span"])
    a_heads = dic.aspect_heads(source, (h_start, h_end), default_head=part.get("head") or source.get("headword"))
    is_comb = dic.is_combined_aspect_article(a_heads, part.get("_part_redirect"), perf_lemma)
    pair_names_both = dic.shared_aspect_partner(a_heads, perf_lemma) is not None
    analyses_fn = getattr(readers, "analyses", None)
    ulif_fn = getattr(readers, "ulif_entries", None)
    senses = [s for s in _partition_senses(source, part) if s.get("definition")]
    if not senses:
        return 1

    def _sense_fit(s: dict[str, Any]) -> str:
        ref = dic.parse_perfective_partner_ref(str(s.get("definition") or ""))
        if ref is not None:
            t_src, t_part, _ = _resolve_dok_do_target(
                readers,
                ref["target"],
                ref["head_readings"],
                preferred_source=source.get("table"),
                homonym=ref["homonym"],
            )
            if t_src is not None and t_part is not None:
                return "shared_pair"
        return dic.classify_perfective_sense(
            s,
            analyses=analyses_fn,
            ulif_entries=ulif_fn,
            is_combined_article=is_comb,
            pair_names_both=pair_names_both,
        )

    fits = [_sense_fit(s) for s in senses]
    if fits[0] == "perfective":
        return 4
    if fits[0] == "shared_pair":
        return 3
    if any(f in ("perfective", "shared_pair") for f in fits[1:]):
        return 2
    return 1


def _partition_has_perfective_sense(
    readers: SourceReaders, lemma: str, source: dict[str, Any], part: dict[str, Any]
) -> bool:
    """True when `(source, part)` has a genuinely perfective lead sense."""
    return _partition_perfective_rank(readers, lemma, source, part) == 4


def _resolve_redirect_target(
    readers: SourceReaders,
    source_lemma: str,
    target: str,
    teaching: str,
    target_readings: list[str],
    *,
    homonym: str | None = None,
    allow_pron: bool = False,
    prefer_perfective_for: str | None = None,
    allow_variant_fallback: bool = True,
    allow_partial_damage: bool = False,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
    """Resolve a redirect target; if a named homonym has another POS, accept another partition of `target`
    only when that partition's header explicitly lists `source_lemma` as a variant spelling."""
    t_src, t_part, t_reason = choose_partition(
        readers,
        target,
        teaching,
        target_readings,
        homonym=homonym,
        allow_pron=allow_pron,
        allow_redirects=False,
        prefer_perfective_for=prefer_perfective_for,
        allow_partial_damage=allow_partial_damage,
    )
    if allow_variant_fallback and t_src is None and homonym is not None and t_reason == "dictionary_pos_mismatch":
        alt_src, alt_part, _ = choose_partition(
            readers,
            target,
            teaching,
            target_readings,
            homonym=None,
            allow_pron=allow_pron,
            allow_redirects=False,
            prefer_perfective_for=prefer_perfective_for,
            allow_partial_damage=allow_partial_damage,
        )
        if (
            alt_src
            and alt_part
            and not dic.redirect_target(alt_src)
            and dic.header_lists_variant(alt_src, alt_part, source_lemma)
        ):
            return alt_src, alt_part, None
    return t_src, t_part, t_reason


def choose_partition(
    readers: SourceReaders,
    lemma: str,
    teaching: str,
    head_readings: list[str],
    *,
    aspect: str | None = None,
    homonym: str | None = None,
    allow_pron: bool = False,
    allow_redirects: bool = True,
    prefer_perfective_for: str | None = None,
    allow_partial_damage: bool = False,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
    """Allowlist precedence; inspect every row in a group, return one partition or a typed hold."""
    wanted_hom = _homonym_index(homonym)
    fallback_reason: str | None = None
    perf_lemma = prefer_perfective_for or (lemma if teaching == "verb" and aspect == "perf" else None)
    perf_fallback: tuple[int, dict[str, Any], dict[str, Any]] | None = None
    partial_fallback: tuple[tuple[int, int], dict[str, Any], dict[str, Any]] | None = None
    for group in (readers.sum20_official(lemma), readers.sum20_mirror(lemma), readers.vts(lemma)):
        if not group:
            continue
        matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
        redir_candidates: list[tuple[dict[str, Any], dict[str, Any]]] = []
        subst_matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
        saw_unresolved = False
        saw_stress_mismatch = False
        saw_pos_mismatch = False
        saw_homonym_miss = False
        for source in group:
            if dic.is_empty_stub(source):
                continue
            if dic.redirect_target(source):
                if allow_redirects:
                    matches.append((source, {"partition": "redirect", "span": [0, len(source["article_text"])]}))
                continue
            parts = dic.partitions(source, lemma)
            if not parts:
                saw_unresolved = True
                continue
            if wanted_hom is not None:
                hom_parts = [p for p in parts if _partition_homonym_index(source, p) == wanted_hom]
                if not hom_parts:
                    saw_homonym_miss = True
                    continue
                parts = hom_parts
            if allow_pron and teaching in ("adv", "numr"):
                merged = _pron_adverb_partition(source, parts, teaching, head_readings)
                if merged is not None:
                    matches.append((source, merged))
                    continue
            pos_fitting = [p for p in parts if _pos_fits(teaching, dic.partition_pos(source, p))]
            if aspect and teaching == "verb":
                pos_fitting = [p for p in pos_fitting if not p.get("aspect") or p["aspect"] == aspect]
            if pos_fitting:
                stress_fitting = [p for p in pos_fitting if _head_matches(p.get("head"), head_readings)]
                if stress_fitting:
                    for part in stress_fitting:
                        matches.append((source, part))
                else:
                    saw_stress_mismatch = True
                continue
            row_redirects = [p for p in parts if p.get("pos") == "redirect" and p.get("redirect_to")]
            if row_redirects and allow_redirects:
                for rpart in row_redirects:
                    if _head_matches(rpart.get("head"), head_readings):
                        redir_candidates.append((source, rpart))
            if teaching == "noun":
                for part in parts:
                    if not _head_matches(part.get("head"), head_readings):
                        continue
                    if dic.substantivized_noun_senses(source, part):
                        subst_matches.append((source, {**part, "substantivized_noun": True}))
            elif teaching == "noninfl":
                for part in parts:
                    if not _head_matches(part.get("head"), head_readings):
                        continue
                    if dic.noninfl_senses(source, part):
                        subst_matches.append((source, {**part, "noninfl_senses": True}))
            saw_pos_mismatch = True
        if len(matches) == 1:
            dmg_n, clean_n = _partition_damage_counts(readers, lemma, matches[0][0], matches[0][1])
            if dmg_n > 0:
                fallback_reason = fallback_reason or "dictionary_definition_damaged"
                if allow_partial_damage and clean_n > dmg_n:
                    rank_key = (dmg_n, -clean_n)
                    if partial_fallback is None or rank_key < partial_fallback[0]:
                        partial_fallback = (rank_key, matches[0][0], matches[0][1])
                continue
            if teaching == "verb" and perf_lemma is not None:
                rank = _partition_perfective_rank(
                    readers, perf_lemma, matches[0][0], matches[0][1], allow_pron=allow_pron
                )
                if rank < 4:
                    if perf_fallback is None or rank > perf_fallback[0]:
                        perf_fallback = (rank, matches[0][0], matches[0][1])
                    continue
            return matches[0][0], matches[0][1], None
        if len(matches) > 1:
            return None, None, "dictionary_homonym_unbound"
        if redir_candidates:
            resolved_redirects: list[tuple[dict[str, Any], dict[str, Any]]] = []
            for allow_fallback in (False, True):
                for r_src, r_part in redir_candidates:
                    target = r_part["redirect_to"]
                    t_readings = dic.part_redirect_readings(r_src, r_part)
                    t_hom = r_part.get("redirect_homonym")
                    t_src, t_part, t_reason = _resolve_redirect_target(
                        readers,
                        lemma,
                        target,
                        teaching,
                        t_readings,
                        homonym=t_hom,
                        allow_pron=allow_pron,
                        prefer_perfective_for=perf_lemma,
                        allow_variant_fallback=allow_fallback,
                        allow_partial_damage=allow_partial_damage,
                    )
                    if t_src is not None and t_part is not None and not dic.redirect_target(t_src):
                        redir_meta = {"from": dic._locator(r_src, *r_part["span"]), "to": target}
                        resolved_redirects.append((t_src, {**t_part, "_part_redirect": redir_meta}))
                    elif not allow_fallback and t_reason == "dictionary_definition_damaged":
                        fallback_reason = fallback_reason or t_reason
                if resolved_redirects:
                    break
            if len(resolved_redirects) == 1:
                if teaching == "verb" and perf_lemma is not None:
                    rank = _partition_perfective_rank(
                        readers, perf_lemma, resolved_redirects[0][0], resolved_redirects[0][1], allow_pron=allow_pron
                    )
                    if rank < 4:
                        if perf_fallback is None or rank > perf_fallback[0]:
                            perf_fallback = (rank, resolved_redirects[0][0], resolved_redirects[0][1])
                        continue
                return resolved_redirects[0][0], resolved_redirects[0][1], None
            if len(resolved_redirects) > 1:
                return None, None, "dictionary_homonym_unbound"
        if len(subst_matches) == 1:
            if _partition_damaged(readers, lemma, subst_matches[0][0], subst_matches[0][1]):
                fallback_reason = fallback_reason or "dictionary_definition_damaged"
                continue
            return subst_matches[0][0], subst_matches[0][1], None
        if len(subst_matches) > 1:
            return None, None, "dictionary_homonym_unbound"
        if saw_stress_mismatch:
            fallback_reason = fallback_reason or "dictionary_head_stress_mismatch"
            continue
        if saw_homonym_miss and not (saw_pos_mismatch or saw_unresolved):
            fallback_reason = fallback_reason or "dictionary_homonym_unbound"
            continue
        if saw_pos_mismatch:
            if (
                fallback_reason == "dictionary_definition_damaged"
                or perf_fallback is not None
                or partial_fallback is not None
            ):
                continue
            return None, None, "dictionary_pos_mismatch"
        if saw_unresolved:
            fallback_reason = fallback_reason or "dictionary_partition_unresolved"
            continue
    if perf_fallback is not None:
        return perf_fallback[1], perf_fallback[2], None
    if partial_fallback is not None:
        return partial_fallback[1], partial_fallback[2], None
    return None, None, fallback_reason or "dictionary_entry_missing"


def _feminine_substantivized_block(
    readers: SourceReaders, lemma: str, head_readings: list[str]
) -> dict[str, Any] | None:
    """Resolve a feminine substantivized adjectival noun («наречена», «кохана») inside its masculine adjective."""
    if not lemma.endswith(("а", "я")):
        return None
    masc = lemma[:-1] + ("ий" if lemma.endswith("а") else "ій")
    saw_damaged = False
    for group in (readers.sum20_official(masc), readers.sum20_mirror(masc), readers.vts(masc)):
        if not group:
            continue
        hits: list[tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]] = []
        for source in group:
            if dic.is_empty_stub(source) or dic.redirect_target(source):
                continue
            for part in dic.partitions(source, masc):
                found = dic.substantivized_noun_senses(source, part, feminine_lemma=lemma, head_readings=head_readings)
                if found:
                    hits.append((source, part, found))
        if len(hits) == 1:
            src, part, found = hits[0]
            if _senses_damaged(readers, masc, src["table"], found):
                saw_damaged = True
                continue
            block = dic.senses(src, part)
            block["senses"] = found
            block["printed"] = printed_article(readers, masc, src, part, block["senses"])
            block["substantivized_noun"] = True
            block["substantivized_from"] = masc
            block["head"] = part.get("head") or ""
            block["aspect_heads"], block["aspect_references"] = [], []
            block["state"] = "bound"
            block["redirect"] = None
            return block
        if len(hits) > 1:
            return {"state": "unresolved:dictionary_homonym_unbound", "senses": []}
    if saw_damaged:
        return {"state": "unresolved:dictionary_definition_damaged", "senses": []}
    return None


def dictionary_block(
    readers: SourceReaders,
    lemma: str,
    teaching: str,
    head_readings: list[str],
    *,
    aspect: str | None = None,
    allow_pron: bool = False,
    is_plural_only: bool = False,
    is_feminine: bool = False,
) -> dict[str, Any]:
    source, part, reason = choose_partition(
        readers, lemma, teaching, head_readings, aspect=aspect, allow_pron=allow_pron, allow_partial_damage=True
    )
    if source is None or part is None:
        if teaching == "noun" and is_feminine and (reason or "dictionary_entry_missing") == "dictionary_entry_missing":
            fem = _feminine_substantivized_block(readers, lemma, head_readings)
            if fem is not None:
                return fem
        return {"state": "unresolved:" + (reason or "dictionary_entry_missing"), "senses": []}
    redirect = part.get("_part_redirect")
    source_note: str | None = None
    target = dic.redirect_target(source)
    if target:
        redirect = {"from": dic._locator(source, 0, len(source["article_text"])), "to": target}
        target_readings = dic.redirect_target_readings(source)
        target_hom = dic.redirect_homonym(source)
        source, part, t_reason = _resolve_redirect_target(
            readers,
            lemma,
            target,
            teaching,
            target_readings,
            homonym=target_hom,
            allow_pron=allow_pron,
            prefer_perfective_for=lemma if (teaching == "verb" and aspect == "perf") else None,
            allow_partial_damage=True,
        )
        if source is None or part is None or dic.redirect_target(source):
            return {"state": "unresolved:redirect_" + (t_reason or "chain"), "senses": [], "redirect": redirect}
        if teaching == "noun" and not is_plural_only:
            (th_start, th_end), _ = dic.split_senses(source, part["span"])
            if dic.is_plural_headword_header(source["article_text"][th_start:th_end]):
                if dic.plural_header_prints_singular(source, (th_start, th_end), lemma, head_readings):
                    source_note = PLURAL_ARTICLE_NOTE
                else:
                    return {
                        "state": "unresolved:redirect_plural_headword_definition",
                        "senses": [],
                        "redirect": redirect,
                    }
    if part.get("parts"):
        sub_blocks = [dic.senses(source, sub) for sub in part["parts"]]
        block = dict(sub_blocks[0])
        block["partition"] = part["partition"]
        block["senses"] = [item for sub_block in sub_blocks for item in sub_block["senses"]]
    elif part.get("substantivized_noun"):
        block = dic.senses(source, part)
        block["senses"] = dic.substantivized_noun_senses(source, part)
        block["substantivized_noun"] = True
        block["head"] = part.get("head") or ""
    elif part.get("noninfl_senses"):
        block = dic.senses(source, part)
        block["senses"] = dic.noninfl_senses(source, part)
        block["noninfl_senses"] = True
        block["head"] = part.get("head") or ""
    else:
        block = dic.senses(source, part)
    printed_as = redirect["to"] if redirect else lemma
    clean_senses, omitted_damaged = _filter_damaged_senses(readers, printed_as, source, part, block["senses"])
    if omitted_damaged:
        if sum(1 for s in clean_senses if s.get("definition")) <= len(omitted_damaged):
            return {"state": "unresolved:dictionary_definition_damaged", "senses": [], "redirect": redirect}
        block["senses"] = clean_senses
        block["omitted_damaged_senses"] = omitted_damaged
    if source_note:
        block["source_note"] = source_note
        block["source_label"] = f"{block['source_label']} ({source_note})"
        block["header"]["source_note"] = source_note
    block["printed"] = printed_article(readers, printed_as, source, part, block["senses"])
    (h_start, h_end), _ = dic.split_senses(source, part["span"])
    block["aspect_heads"] = dic.aspect_heads(
        source, (h_start, h_end), default_head=part.get("head") or source.get("headword")
    )
    block["aspect_references"] = dic.aspect_references(source, part["span"])
    block["state"] = "bound"
    block["redirect"] = redirect
    return block


# ---------------------------------------------------------------------- verbs


def verb_lexeme(
    readers: SourceReaders,
    aux: AuxForms,
    lemma: str,
    entries: list[int],
    decision: dict[str, Any] | None = None,
    fixed_binding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """One verb lexeme: its own aspect column(s) and ULIF binding(s)."""
    columns, bindings, withheld = [], [], []
    for entry in entries:
        forms = readers.entry_forms(entry)
        aspect = verb_aspect(citation(forms, lemma)["tags"])
        binding = (
            fixed_binding
            if fixed_binding is not None and len(entries) == 1
            else ulif_binding(readers, lemma, "verb", aspect, decision)
        )
        ulif = readers.ulif_forms(binding["ulif_entry_id"]) if binding["state"] == "bound" else []
        derivatives, d_withheld = verb_derivatives(readers, ulif)
        stress = StressContext(readers, lemma, binding)
        column = verb_column(forms, aspect, stress, aux, ulif, derivatives)
        column["vesum_entry_id"] = entry
        column["lemma"] = lemma
        column["conjugation"] = conjugation_class(column, lemma)
        columns.append(column)
        bindings.append({"aspect": aspect, **binding})
        withheld += column.pop("withheld") + d_withheld
    columns.sort(key=lambda c: c["aspect"] != "imperf")
    return {"columns": columns, "ulif": bindings, "withheld": withheld}


def _partner_entries(readers: SourceReaders, partner: str, aspect: str) -> list[int]:
    return [
        e
        for e in clean_entries(readers, partner, "verb")
        if verb_aspect(citation(readers.entry_forms(e), partner)["tags"]) == aspect
    ]


def aspect_partners(
    readers: SourceReaders, lemma: str, aspect: str, block: dict[str, Any], selection_ids: dict[str, str]
) -> list[dict[str, Any]]:
    """Aspect partners proven by a dictionary co-mention; Anna-500 is a cross-check only.

    Evidence is either a paired article header (`… недок., … док.`) or a «Док. до X»
    reference in either partner's article. A pair only Anna-500 lists stays
    `held:aspect_pair_unreviewed` and is not rendered side by side.
    """
    other = "perf" if aspect == "imperf" else "imperf"
    anna = readers.anna_pairs().get(lemma, [])
    found: dict[str, str] = {}
    for head in block.get("aspect_heads") or []:
        if head["head"] != lemma and head["aspect"] == other:
            found.setdefault(head["head"], head["locator"])
    for ref in block.get("aspect_references") or []:
        if ref["target"] != lemma:
            found.setdefault(ref["target"], ref["locator"])
    candidates = [p for item in anna for p in item["partners"] if p not in found]
    for candidate in dict.fromkeys(candidates):
        other_block = dictionary_block(readers, candidate, "verb", [])
        for ref in other_block.get("aspect_references") or []:
            if ref["target"] == lemma:
                found.setdefault(candidate, ref["locator"])
        for head in other_block.get("aspect_heads") or []:
            if head["head"] == lemma and head["aspect"] == aspect:
                found.setdefault(candidate, head["locator"])
    partners = []
    for partner, locator in found.items():
        entries = _partner_entries(readers, partner, other)
        partners.append(
            {
                "lemma": partner,
                "aspect": other,
                "evidence": locator,
                "vesum_entry_ids": entries,
                "state": "bound" if len(entries) == 1 else "unresolved:partner_vesum_entry",
                "card_id": selection_ids.get(partner),
                "anna_500_cross_check": [i["section"] for i in anna if partner in i["partners"]],
            }
        )
    for partner in dict.fromkeys(candidates):
        if partner in found:
            continue
        partners.append(
            {
                "lemma": partner,
                "aspect": other,
                "evidence": None,
                "vesum_entry_ids": [],
                "state": "held:aspect_pair_unreviewed",
                "card_id": selection_ids.get(partner),
                "anna_500_cross_check": [i["section"] for i in anna if partner in i["partners"]],
            }
        )
    return partners


# ---------------------------------------------------------------------- nouns: number restriction


def number_restriction(block: dict[str, Any]) -> dict[str, Any]:
    """v9 §3.B/§3.C: singular-only evidence is sense-scoped; card-wide `—` needs every included sense."""
    header = block.get("header") or {}
    senses = block.get("senses") or []
    covered = {}
    for sense in senses:
        if sense.get("plural_only"):
            continue
        evidence = header.get("singular_only", []) + sense["singular_only"]
        if evidence:
            covered[sense["sense_id"]] = evidence
    restrictions = [{"kind": "singularia_tantum", "sense_id": sid, "evidence": ev} for sid, ev in covered.items()]
    card_wide = bool(senses) and len(covered) == len(senses)
    return {
        "restrictions": restrictions,
        "card_wide": card_wide,
        "uncovered": [s["sense_id"] for s in senses if s["sense_id"] not in covered],
    }


def _read_ulif_paradigm_page(readers: Any, entry_id: int) -> tuple[dict[str, Any] | None, str | None]:
    """Read the stored ULIF paradigm section and any parser failure for one entry_id."""
    getter = getattr(readers, "ulif_paradigm_page", None)
    if getter is not None:
        page, fail = getter(entry_id)
        return (page if isinstance(page, dict) else None), (str(fail) if fail is not None else None)
    conn = getattr(readers, "sources", None)
    if conn is None:
        return None, None
    fail_row = conn.execute("SELECT reason FROM ulif_forms_failures WHERE entry_id=?", (entry_id,)).fetchone()
    if fail_row is not None:
        return None, str(fail_row[0])
    sec_row = conn.execute(
        "SELECT payload_json FROM ulif_dictua_sections WHERE entry_id=? AND kind='paradigm' ORDER BY source_order, id",
        (entry_id,),
    ).fetchone()
    if sec_row is None or not sec_row[0]:
        return None, None
    try:
        payload = json.loads(sec_row[0])
    except TypeError, ValueError:
        return None, "malformed_paradigm_json"
    return (payload if isinstance(payload, dict) else None), None


def _page_has_complete_sg_and_no_pl(page: dict[str, Any] | None, failure: str | None) -> bool:
    """True iff the stored ULIF paradigm page is readable, complete in all 7 singular cases, and has no plural."""
    if failure or not isinstance(page, dict):
        return False
    raw_html = page.get("raw_html")
    if raw_html is not None:
        if not isinstance(raw_html, str):
            return False
        low = raw_html.casefold()
        if "<table" not in low or "</table>" not in low:
            return False
    rows = page.get("rows")
    if not isinstance(rows, list) or len(rows) < 8:
        return False
    if not isinstance(rows[0], list) or not all(isinstance(cell, str) for cell in rows[0]):
        return False
    header = [cell.replace("\xa0", " ").strip().casefold() for cell in rows[0]]
    if "відмінок" not in header or "однина" not in header:
        return False
    sg_idx = header.index("однина")
    pl_idx = header.index("множина") if "множина" in header else None
    seen_cases: set[str] = set()
    for row in rows[1:]:
        if not isinstance(row, list) or len(row) <= sg_idx or not all(isinstance(cell, str) for cell in row):
            return False
        if pl_idx is None and len(row) > sg_idx + 1:
            return False
        case_label = row[0].replace("\xa0", " ").strip().casefold()
        sg_val = row[sg_idx].replace("\xa0", " ").strip()
        if case_label in ULIF_SEVEN_CASES:
            if not sg_val or sg_val in ("-", "—", "–"):
                return False
            seen_cases.add(case_label)
        if pl_idx is not None and len(row) > pl_idx:
            pl_val = row[pl_idx].replace("\xa0", " ").strip()
            if pl_val:
                return False
    return seen_cases == ULIF_SEVEN_CASES


def _ulif_forms_have_plural_or_unreadable(rows: Any) -> bool:
    """True if any stored ULIF form carries a plural tag or cannot be type-checked as a list of string tags."""
    if not isinstance(rows, list):
        return True
    for row in rows:
        if not isinstance(row, dict):
            return True
        tags = row.get("tags")
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            return True
        if "p" in tags:
            return True
    return False


def ulif_page_has_no_plural(readers: Any, binding: dict[str, Any], lemma: str) -> bool:
    """True only when every bound ULIF entry's stored page is complete in all 7 singular cases and has no plural."""
    if readers is None or binding.get("state") != "bound":
        return False
    if binding.get("label", "").startswith("множинний іменник"):
        return False
    entry_ids = list(
        binding.get("ulif_entry_ids") or ([binding["ulif_entry_id"]] if binding.get("ulif_entry_id") else [])
    )
    if not entry_ids:
        return False
    for entry_id in entry_ids:
        page, failure = _read_ulif_paradigm_page(readers, entry_id)
        if not _page_has_complete_sg_and_no_pl(page, failure):
            return False
        forms_fn = getattr(readers, "ulif_forms", None)
        if forms_fn is not None and _ulif_forms_have_plural_or_unreadable(forms_fn(entry_id)):
            return False
    # If the binding was not explicitly decided by a homonym sense decision, verify no same-grammar-class
    # sibling ULIF homonym for this lemma prints a plural (or fails to parse).
    if not binding.get("decided_by"):
        entries_fn = getattr(readers, "ulif_entries", None)
        if entries_fn is not None:
            bound_facts = label_facts(binding.get("label") or "")
            for other in entries_fn(lemma):
                if other["id"] in entry_ids or other.get("status") != "ok":
                    continue
                if other["headword"][:1].isupper():
                    continue
                if not other["label"].startswith(ULIF_POS["noun"]):
                    continue
                if label_facts(other["label"]) != bound_facts:
                    continue
                other_page, other_fail = _read_ulif_paradigm_page(readers, other["id"])
                if not _page_has_complete_sg_and_no_pl(other_page, other_fail):
                    return False
                forms_fn = getattr(readers, "ulif_forms", None)
                if forms_fn is not None and _ulif_forms_have_plural_or_unreadable(forms_fn(other["id"])):
                    return False
    return True


def _vesum_plural_record(forms: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Preserve clean VESUM plural forms with their source when ULIF omits plural."""
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for form in forms:
        if not is_clean(form["tags"]):
            continue
        parts = tag_parts(form["tags"])
        if "p" not in parts:
            continue
        case = next((tag for tag in parts if tag.startswith("v_")), None)
        if case is None:
            continue
        key = (case, form["form"])
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "case": case,
                "plain": form["form"],
                "vesum_form_id": form["id"],
                "tags": form["tags"],
                "source": "vesum",
            }
        )
    return out


def noun_number(
    table: dict[str, Any],
    forms: list[dict[str, Any]],
    binding: dict[str, Any],
    block: dict[str, Any],
    readers: Any = None,
    lemma: str | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    keys = [c["key"] for c in table["columns"]]
    clean = [f for f in forms if is_clean(f["tags"])]
    restrictions: list[dict[str, Any]] = []
    if clean and all("ns" in tag_parts(f["tags"]) for f in clean):
        confirmed = binding.get("label", "").startswith("множинний іменник")
        table["columns"].insert(0, {"key": "s", "label": "однина"})
        table["cells"]["s"] = [
            make_cell(
                f"s:{row['slot'].split(':')[1]}",
                row["label"],
                "required",
                [],
                absent="pluralia_tantum" if confirmed else None,
                unresolved="pluralia_tantum_unconfirmed",
            )
            for row in table["cells"]["p"]
        ]
        return "pluralia_tantum", restrictions
    # A sense marked «тільки мн.» elsewhere in the article does not touch the number of this ULIF entry.
    ulif_no_plural = readers is not None and lemma is not None and ulif_page_has_no_plural(readers, binding, lemma)
    if "p" in keys:
        if ulif_no_plural and "s" in keys:
            table["columns"] = [c for c in table["columns"] if c["key"] != "p"]
            table["cells"].pop("p", None)
            table["plural_note"] = ULIF_NO_PLURAL_NOTE
            unshown = _vesum_plural_record(forms)
            if unshown:
                table["unshown_plural"] = unshown
            return "ulif_no_plural", restrictions
        return "both", restrictions
    plural = ulif_plural_cells(readers, binding, forms) if "s" in keys else []
    if plural:
        # ULIF comes first for the table: «лю́ті» stands in the entry of the month, not in the VESUM entry.
        table["columns"].append({"key": "p", "label": "множина"})
        table["cells"]["p"] = plural
        return "both", restrictions
    rule = number_restriction(block)
    restrictions = rule["restrictions"]
    if rule["card_wide"]:
        table["columns"].append({"key": "p", "label": "множина"})
        table["cells"]["p"] = [
            make_cell(
                f"noun_plural:{row['slot'].split(':')[1]}",
                row["label"],
                "conditional_required",
                [],
                absent="singularia_tantum",
            )
            for row in table["cells"]["s"]
        ]
        return "singularia_tantum", restrictions
    if ulif_no_plural and "s" in keys:
        table["plural_note"] = ULIF_NO_PLURAL_NOTE
        return "ulif_no_plural", restrictions
    table["columns"].append({"key": "p", "label": "множина"})
    table["cells"]["p"] = [
        make_cell(
            f"noun_plural:{row['slot'].split(':')[1]}",
            row["label"],
            "conditional_required",
            [],
            unresolved="plural_unattested_unverified",
        )
        for row in table["cells"]["s"]
    ]
    return "plural_unverified", restrictions


# ---------------------------------------------------------------------- examples and reviews


EXAMPLE_REJECT = re.compile(
    r"[A-Za-z]"  # mixed script, e.g. a Latin «i» inside a Cyrillic word
    r"|\.\.|…|\[|\]"  # elisions and editorial insertions
    r"|У порівн\.|Образно\."  # dictionary annotations, never part of a quotation
    r"|[,;:]\s+[А-ЯІЇЄҐ][а-яіїєґ'’]"  # verse lines: a capital right after a comma or semicolon
)
FUNCTION_POS = frozenset({"prep", "conj", "part", "intj"})


def a1_vocabulary(readers: SourceReaders, token: str) -> bool:
    """A token an A1 learner can read: some clean VESUM reading is a PULS A1/A2 lemma or a function word."""
    for row in readers.analyses(token.lower().replace("’", "'")):
        parts = tag_parts(row["tags"])
        if not is_clean(row["tags"]):
            continue
        if parts[0] in FUNCTION_POS or "pron" in parts:
            return True
        if readers.puls_level(row["lemma"]) in ("A1", "A2"):
            return True
    return False


def choose_example(readers: SourceReaders, block: dict[str, Any], forms: set[str]) -> dict[str, Any] | None:
    """The shortest A1-readable attributed illustration of the first sense, if it has one.

    The quotation is never edited. It must use a form of this lexeme, every other word must be
    a VESUM form of a PULS A1/A2 lemma or a function word, and it may not carry verse breaks,
    editorial marks, dictionary annotations or mixed script. No such quotation means no example.
    """
    # Only the first (basic) sense: an A1 example never illustrates a secondary meaning.
    for sense in (block.get("senses") or [])[:1]:
        fitting = []
        for quote in sense["illustrations"]:
            text = quote["text"]
            if len(text) > EXAMPLE_MAX or EXAMPLE_REJECT.search(text) or not text[0].isupper():
                continue
            words = [w.lower().replace("’", "'") for w in dic.WORD.findall(text)]
            if not set(words) & forms:
                continue
            if all(word in forms or a1_vocabulary(readers, word) for word in words):
                fitting.append(quote)
        if fitting:
            quote = min(fitting, key=lambda q: (len(q["text"]), q["offsets"][0]))
            return {
                "text": quote["text"],
                "attribution": quote["attribution"],
                "locator": quote["locator"],
                "sense_id": sense["sense_id"],
                "source": block["source"],
                "source_sha256": block["sha256"],
            }
    return None


# ---------------------------------------------------------------------- card


def _all_cells(paradigm: dict[str, Any]) -> list[dict[str, Any]]:
    cells = []
    for column in paradigm.get("own_columns", []):
        for rows in column["sections"].values():
            cells += rows
    for rows in (paradigm.get("table") or {}).get("cells", {}).values():
        cells += rows
    cells += paradigm.get("cells", [])
    return cells


def _ulif_confirmed(form: dict[str, Any], stress: StressContext | None = None) -> bool:
    if form["stress"]["state"] == "none":
        # A one-syllable form carries no stress mark; the bound ULIF entry must list it (стіл).
        return stress is not None and stress.lists(form["plain"], form["tags"])
    return form["stress"]["state"] == "marked" and any(
        ev.startswith(("ulif_forms:", "pravopys_2019_"))
        for reading in form["stress"]["readings"]
        for ev in reading["evidence"]
    )


HEAD_WORD = re.compile(r"[А-Яа-яЄєІіЇїҐґ'ʼ’\u0301]+")


def header_genitives(header: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Genitive singular forms a bound СУМ-20 mirror head prints in full with one stress mark.

    Design v9 §B (line 84) accepts the `sum20_mirror_head` genitive as a stress source. Only the
    segment after the headword counts («СТІЛ², стола́ і сто́лу, ч.»), and only whole words: a printed
    ending («КОСА́¹, и́, ж.») matches no VESUM form.
    """
    if not header or not str(header.get("locator") or "").startswith("sum20_mirror_articles:"):
        return {}
    segments = (header.get("text") or "").split(",")
    if len(segments) < 2:
        return {}
    found = {}
    for word in HEAD_WORD.findall(segments[1]):
        readings = single_mark_readings(word.lower())
        if len(readings) == 1:
            found[word.replace(ACUTE, "").lower()] = {
                "state": "marked",
                "readings": [{"reading": readings[0], "evidence": ["sum20_mirror_head:" + header["locator"]]}],
            }
    return found


def omit_unverified_variants(
    paradigm: dict[str, Any],
    bound: bool,
    stress: StressContext | None = None,
    header: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Leave off an extra VESUM variant that ULIF does not confirm, when the slot has a ULIF form.

    A card shows the forms of the bound ULIF paradigm. A further VESUM variant in the same slot
    whose stress no authority confirms (the plural variant дитини beside діти) is recorded as
    `omitted_unverified_variant`, never shown and never a reason to block. A genitive singular
    variant that the bound СУМ-20 mirror head prints in full with its stress is confirmed by that
    head and shown (стіл²: «стола́ і сто́лу»). A slot whose ULIF form has no confirmed stress still
    blocks. Only a lexeme bound to one ULIF entry has a paradigm to compare with; the partner's own
    card decides its columns.
    """
    omitted: list[dict[str, Any]] = []
    if not bound:
        return omitted
    printed = header_genitives(header)
    for cell in _all_cells(paradigm):
        if cell["form_state"] != "attested" or not any(_ulif_confirmed(f, stress) for f in cell["forms"]):
            continue
        # Only a variant ULIF does not list: a homograph ULIF lists with competing stresses blocks.
        unlisted = {"unresolved:trie_only", "unresolved:ulif_slot_omitted"}
        if cell["slot"] == "s:v_rod":
            for form in cell["forms"]:
                if form["stress"]["state"] in unlisted and form["plain"].lower() in printed:
                    form["stress"] = printed[form["plain"].lower()]
        keep = [f for f in cell["forms"] if f["stress"]["state"] not in unlisted]
        for form in cell["forms"]:
            if form["stress"]["state"] in unlisted:
                omitted.append(
                    {
                        "slot": cell["slot"],
                        "plain": form["plain"],
                        "vesum_form_id": form["vesum_form_id"],
                        "stress": form["stress"]["state"],
                        "reason": "omitted_unverified_variant",
                    }
                )
        cell["forms"] = keep
        cell["stress_state"] = cell_stress(keep)
    return omitted


_REFL_PASSIVE_OR_IMPERS_QUAL = re.compile(
    r"(?<![\w-])(?:безос|заст|арх|діал|рідко)\.|\bтільки\s+3\s+ос\.",
    re.IGNORECASE,
)
_REFL_PASSIVE_OR_IMPERS_DEF = re.compile(
    r"^(?:пас\.\s+до\b|те\s+саме,\s*що\s+|бути\s+[а-яіїєґ'’]+(?:ним|тим)\b|"
    r"про\s+(?:наявність|певні\s+умови|обставини|можливість)\b|"
    r"виконуватися|сприйматися|визнаватися|піддаватися|відзначатися)",
    re.IGNORECASE,
)
_REFL_ACTIVE_MARKER = re.compile(
    r"(?<![\w-])(?:себе|собі|собою|свій|сво[єєїю]|один\s+(?:з\s+)?одн|одне\s+(?:до\s+|з\s+)?одн)",
    re.IGNORECASE,
)


def note_left_out_forms(
    forms: list[dict[str, Any]],
    stored: str,
    paradigm: dict[str, Any],
    withheld: list[dict[str, Any]],
    omitted: list[dict[str, Any]],
) -> None:
    """Record every VESUM form of a non-verb that the card does not show, with the reason.

    The table of a name holds only what ULIF prints, and only nouns have a row for the vocative. A form that fits
    no known reason refuses the card: a gap is never silent.
    """
    shown = {(nominal_layout(f["tags"], stored), f["plain"]) for c in _all_cells(paradigm) for f in c["forms"]}
    one_form = paradigm["profile"] in ("indeclinable", "invariable")
    spellings = {plain_form for _, plain_form in shown}
    recorded = {f.get("vesum_form_id") for f in [*withheld, *omitted, *(paradigm.get("unshown_plural") or [])]}
    for form in forms:
        slot, parts = nominal_layout(form["tags"], stored), tag_parts(form["tags"])
        if form["id"] in recorded or (slot, form["form"]) in shown or (one_form and form["form"] in spellings):
            continue
        item = {"plain": form["form"], "vesum_form_id": form["id"]}
        if mark := nonstandard(form["tags"]):
            withheld.append({**item, "tags": form["tags"], "reason": "vesum_" + mark})
            continue
        require(slot is not None, f"vesum_form_left_out:{form['form']}")
        assert slot is not None
        item["slot"] = f"{slot[1]}:{slot[0]}"
        if "prop" in parts:
            # The same rule as for a common noun: ULIF does not print the form, so its stress has no source.
            item |= {"stress": "unresolved:ulif_slot_omitted", "reason": "omitted_unverified_variant"}
        else:
            require(slot[0] == "v_kly" and (stored != "noun" or "pron" in parts), f"vesum_form_left_out:{form['form']}")
            item["reason"] = "omitted_vocative_outside_nouns"
        omitted.append(item)


def _meaningful_reflexive(
    readers: SourceReaders,
    lemma: str,
    aspect: str | None,
    selection_ids: dict[str, str],
) -> dict[str, Any] | None:
    """Return a source-verified reflexive link only when `lemma + 'ся'` is a real reflexive counterpart.

    Excludes passive-only («Пас. до …»), impersonal mood/desire («працюватися», «хотітися», «пітися»),
    archaic/dialectal/rare, and unattested `-ся` forms. Keeps A1-linked reflexive pairs (`вчити` → `вчитися`,
    `познайомити` → `познайомитися`, `зустріти` → `зустрітися`) and dictionary-verified reflexive/reciprocal
    counterparts with their exact dictionary locator.
    """
    if lemma.endswith(("ся", "сь")):
        return None
    refl_lemma = lemma + "ся"
    entries = clean_entries(readers, refl_lemma, "verb")
    if aspect in ("imperf", "perf"):
        entries = [e for e in entries if verb_aspect(citation(readers.entry_forms(e), refl_lemma)["tags"]) == aspect]
    if not entries:
        return None
    card_id = selection_ids.get(refl_lemma)
    block = dictionary_block(
        readers,
        refl_lemma,
        "verb",
        [],
        aspect=aspect if aspect in ("imperf", "perf") else None,
    )
    if block.get("state") != "bound":
        return None
    senses = block.get("senses") or []
    if not senses:
        return None
    lead = senses[0]
    qual = plain(str(lead.get("qualifier") or "")).casefold()
    defn = plain(str(lead.get("definition") or "")).strip()
    if not defn or _REFL_PASSIVE_OR_IMPERS_QUAL.search(qual) or _REFL_PASSIVE_OR_IMPERS_DEF.match(defn):
        return None
    # Require either an A1 course card link or explicit reflexive/reciprocal semantics in the dictionary definition.
    if card_id is None and not _REFL_ACTIVE_MARKER.search(defn):
        return None
    return {
        "lemma": refl_lemma,
        "vesum_entry_ids": entries,
        "card_id": card_id,
        "evidence": lead.get("definition_locator") or f"{block['source']}:{block['id']}",
        "source": block.get("source"),
    }


def _other_entry_imperative(readers: SourceReaders, qualifier: str, own_entries: set[int]) -> bool:
    """True when a sense's «наказ. сп.» names form(s) VESUM knows only as another verb entry."""
    analyses_fn = getattr(readers, "analyses", None)
    if analyses_fn is None:
        return False
    known: list[set[int]] = []
    for word in dic.imperative_qualifier_forms(qualifier):
        entries = {
            row["entry_id"]
            for row in analyses_fn(word)
            if row.get("pos") == "verb" and "impr" in tag_parts(row.get("tags") or "")
        }
        if entries:
            known.append(entries)
    return bool(known) and all(not (entries & own_entries) for entries in known)


# What kind of name it is, as the VESUM tag says it.
NAME_KINDS = {"fname": "ім’я", "lname": "прізвище", "pname": "по батькові", "geo": "географічна назва"}


def _name_label_fits(label: str, parts: set[str]) -> bool:
    """The ULIF entry is the same kind of name: ULIF files surnames and abbreviations under labels of their own."""
    if "lname" in parts:
        return label == "прізвище"
    if label.startswith("абревіатура"):
        return {"nv", "inanim"} <= parts
    gender = None if "ns" in parts else next((g for g in ("m", "f", "n") if g in parts), None)
    return label_facts(label) == {"anim": "anim" in parts, "gender": gender, "ns": "ns" in parts}


def _name_sources(
    selection: dict[str, Any], readers: SourceReaders, forms: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any], dict[str, Any]]:
    """The forms, citation, ULIF binding and kind of a name. Every form carries its own ULIF row.

    VESUM must tag the entry as a name (`prop`), so a common noun with a capital is refused, and ULIF must print an
    entry of the same kind, gender and animacy: Ава as a city in Burma gives no stress for Ава as a first name.
    """
    lemma = selection["text"]
    require(
        all(f["lemma"] == lemma and {"noun", "prop"} <= set(tag_parts(f["tags"])) for f in forms),
        "proper_name_vesum_mismatch",
    )
    cite = next((f for f in forms if f["form"] == lemma and "v_naz" in tag_parts(f["tags"])), None)
    require(cite is not None, "proper_name_citation_missing")
    assert cite is not None
    parts = set(tag_parts(cite["tags"]))
    chosen = selection["entry"].get("ulif") or []
    entries = [
        e
        for e in readers.ulif_entries(lemma.lower())
        if e["status"] == "ok"
        and plain(e["headword"]) == lemma
        and e["sha256"]
        and e["homonym_checked"]
        and _name_label_fits(e["label"], parts)
        and (not chosen or e["id"] in chosen)
    ]
    require(entries, "proper_name_ulif_unconfirmed")
    tables = [_name_forms(forms, readers.ulif_forms(e["id"])) for e in entries]
    # Одеса in Ukraine and Одеса in the USA have one table. Where the entries differ (Дні́пре the river, Дніпре́ the
    # city), a recorded binding has to choose.
    printed = [[(f["id"], f["ulif"]["stressed"]) for f in table] for table in tables]
    require(all(p == printed[0] for p in printed), "proper_name_ulif_ambiguous")
    joined, source = tables[0], entries[0]
    citations = [f for f in joined if f["id"] == cite["id"]]
    require(citations and citations[0]["ulif"]["stressed"] == source["headword"], "proper_name_citation_missing")
    binding = {
        "state": "bound",
        "ulif_entry_id": source["id"],
        "ulif_entry_ids": [e["id"] for e in entries],
        "headword": source["headword"],
        "label": source["label"],
        "sha256": source["sha256"],
        "gloss": source["gloss"],
        "forms_sha256": digest(joined),
    }
    tag = next((t for t in NAME_KINDS if t in parts), None)
    kind: dict[str, Any] = {
        "label": NAME_KINDS[tag] if tag else None,
        "source": f"vesum:{cite['id']} {cite['tags']}" if tag else None,
    }
    if len(entries) == 1 and source["gloss"]:
        kind |= {"note": source["gloss"], "note_source": f"ulif_dictua_entries:{source['id']} sense_gloss"}
    return joined, citations[0], binding, kind


def _name_forms(forms: list[dict[str, Any]], ulif: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The forms that ULIF prints with exactly this spelling, case and number, each with that row.

    The general stress oracle folds case, so a name never uses it (Максиму stands in the dative, not in the locative).
    """
    joined = []
    for form in forms:
        parts = set(tag_parts(form["tags"]))
        slot = {t for t in parts if t.startswith("v_")} | {"p" if "p" in parts else "s"}
        exact = [
            u
            for u in ulif
            if plain(u["stressed"] or "") == form["form"]
            and (set(u["tags"]) == slot or ("nv" in parts and not u["tags"]))
        ]
        require(len(exact) <= 1, "proper_name_ulif_ambiguous")
        if exact:
            joined.append({**form, "ulif": exact[0]})
    return joined


def _ulif_accusative_matches_vesum(
    readers: SourceReaders, binding: dict[str, Any], forms: list[dict[str, Any]]
) -> bool:
    """True when every ULIF entry in `binding` prints `v_zna` forms identical to VESUM's clean `v_zna`."""
    entry_ids = list(
        binding.get("ulif_entry_ids") or ([binding["ulif_entry_id"]] if binding.get("ulif_entry_id") else [])
    )
    vesum_acc = {
        ("p" if "p" in tag_parts(f["tags"]) else "s", f["form"].lower())
        for f in forms
        if is_clean(f["tags"]) and "v_zna" in tag_parts(f["tags"])
    }
    if not entry_ids or not vesum_acc:
        return False
    return all(
        {
            ("p" if "p" in (u.get("tags") or []) else "s", u["form"].lower())
            for u in readers.ulif_forms(eid)
            if "v_zna" in (u.get("tags") or [])
        }
        == vesum_acc
        for eid in entry_ids
    )


def compile_card(
    selection: dict[str, Any],
    readers: SourceReaders,
    aux: AuxForms,
    selection_ids: dict[str, str],
    homonym_decisions: dict[str, dict[str, Any]] | None = None,
    homonym: dict[str, Any] | None = None,
    admission: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """One card. `homonym` is a recorded homonym-card decision (one dictionary homonym of the
    selected spelling); `admission` is the recorded example pick for this card, if any."""
    lemma = selection["text"]
    entry_id = selection["entry"]["entry_id"]
    forms = vesum_forms = readers.entry_forms(entry_id)
    name = selection.get("kind") == "name"
    if name:
        require(homonym is None, "proper_name_identity_mismatch")
        forms, cite, name_binding, name_kind = _name_sources(selection, readers, forms)
    else:
        cite = citation(forms, lemma)
    stored = tag_parts(cite["tags"])[0]
    teaching = teaching_pos(cite["tags"])
    cite_parts = tag_parts(cite["tags"])
    holds: list[str] = []
    pos_label = "присудкове слово" if teaching == "noninfl" and "predic" in cite_parts else POS_LABELS[teaching]
    grammar: dict[str, Any] = {"pos": teaching, "pos_label": pos_label, "stored_pos": stored}
    entries = [entry_id] if name else clean_entries(readers, lemma, stored)
    aspect = verb_aspect(cite["tags"]) if teaching == "verb" else None
    from .decisions import two_family_decided

    link_decided = two_family_decided(selection["entry"].get("decided_by"))
    if teaching == "verb":
        aspects = {verb_aspect(citation(readers.entry_forms(e), lemma)["tags"]): e for e in entries}
        biaspectual_ulif = [
            e
            for e in readers.ulif_entries(lemma)
            if e["label"].startswith("дієслово") and _aspect_label(e["label"]) == {"imperf", "perf"}
        ]
        # One card only for a true biaspectual verb: ULIF prints one «недок. і док.» entry.
        # Same-spelling stress-distinct pairs (виклика́ти | ви́кликати) stay two lexemes.
        if len(entries) == 2 and set(aspects) == {"imperf", "perf"} and len(biaspectual_ulif) == 1:
            grammar["aspect"] = "biaspectual"
            grammar["aspect_label"] = "двовидове дієслово"
            own_entries = sorted(entries)
        else:
            if len(entries) > 1 and not link_decided:
                holds.append("held:meaning_form_link_unreviewed")
            grammar["aspect"] = aspect
            grammar["aspect_label"] = "недоконаний вид" if aspect == "imperf" else "доконаний вид"
            own_entries = [entry_id]
    elif len(entries) > 1 and not link_decided:
        holds.append("held:meaning_form_link_unreviewed")
    decision = (homonym_decisions or {}).get(selection["word_id"])
    conflict = None
    if name:
        binding = name_binding
    elif homonym is not None:
        require(decision is None, f"homonym_card_unsupported:{selection['word_id']}")
        if homonym["ulif"]:
            binding = decided_ulif_binding(readers, lemma, teaching, homonym["ulif"], homonym["decided_by"])
        elif homonym.get("a1_view"):
            auto = ulif_binding(readers, lemma, teaching, aspect, None, cite["tags"])
            binding = (
                auto
                if auto["state"] == "bound"
                else decided_ulif_binding(readers, lemma, teaching, [], homonym["decided_by"])
            )
        else:
            binding = decided_ulif_binding(readers, lemma, teaching, [], homonym["decided_by"])
    else:
        binding = ulif_binding(readers, lemma, teaching, aspect, decision, cite["tags"])
    stress = StressContext(readers, lemma, binding)
    headword_stress = ulif_row_stress(lemma, cite["ulif"]) if name else stress.helper(lemma, cite["tags"])
    head_readings = [r["reading"].lower() for r in headword_stress["readings"]]
    if name:
        # A name needs no meaning and no example (#11943, 2026-12-16).
        block: dict[str, Any] = {"state": "bound", "senses": []}
    elif "held:meaning_form_link_unreviewed" in holds:
        # Several clean VESUM entries split this spelling (дива́н -а / -у): until a review links a
        # meaning to these forms, no dictionary homonym is bound to the card (design §4.A.3).
        block = {"state": "held_identity", "senses": []}
    elif homonym is not None:
        block, conflict = decided_dictionary_block(
            readers,
            lemma,
            {**homonym["dictionary"], "vesum_entry_id": entry_id},
            binding,
            teaching=teaching,
            head_readings=head_readings,
            is_plural_only=("ns" in cite_parts),
        )
        if binding["state"] != "bound":
            holds.append("held:homonym_ulif_entry_missing")
        elif (
            teaching == "noun"
            and conflict is None
            and label_facts(binding["label"])["anim"] != ("anim" in cite_parts)
            and not _ulif_accusative_matches_vesum(readers, binding, forms)
        ):
            conflict = {
                "kind": "ulif_animacy_differs_from_vesum_entry",
                "ulif": f"ulif_dictua_entries:{binding['ulif_entry_id']} {binding['label']}",
                "vesum": cite["tags"],
            }
        if conflict:
            # The homonym's printed genitive is not a form of the shared VESUM entry (зв'я́зок
            # «-зка» against зв'язку): forms are never borrowed across the conflict.
            holds.append("held:meaning_form_link_unresolved")
    else:
        block = dictionary_block(
            readers,
            lemma,
            teaching,
            head_readings,
            aspect=aspect if grammar.get("aspect") != "biaspectual" else None,
            allow_pron=("pron" in cite_parts),
            is_plural_only=("ns" in cite_parts),
            is_feminine=("f" in cite_parts),
        )
        if (
            teaching == "noun"
            and binding["state"] in ("unresolved:pos_label_conflict", "unresolved:ulif_entry_missing")
            and block.get("substantivized_noun")
        ):
            adj_lookup = block.get("substantivized_from") or lemma
            head_str = block.get("head") or ""
            wanted_readings = dic.split_stress_readings(head_str) if ACUTE in head_str else []
            adj_entries = [
                e
                for e in readers.ulif_entries(adj_lookup)
                if e["status"] == "ok"
                and not e["headword"][:1].isupper()
                and e["label"].startswith("прикметник")
                and _head_matches(e["headword"].lower(), wanted_readings)
            ]
            if len(adj_entries) == 1:
                adj_entry = adj_entries[0]
                binding = {
                    "decided_by": f"substantivized_adj_dict:{block['source']}:{block['id']}",
                    "state": "bound",
                    "ulif_entry_id": adj_entry["id"],
                    "headword": adj_entry["headword"],
                    "label": adj_entry["label"],
                    "sha256": adj_entry["sha256"],
                }
                stress = StressContext(readers, lemma, binding)
                headword_stress = stress.helper(lemma, cite["tags"])
        elif (
            teaching == "pron"
            and binding["state"] in ("unresolved:pos_label_conflict", "unresolved:ulif_entry_missing")
            and block["state"] == "bound"
            and block.get("redirect")
            and block["redirect"].get("to")
        ):
            redir_lemma = block["redirect"]["to"]
            pron_entries = [
                e
                for e in readers.ulif_entries(redir_lemma)
                if e["status"] == "ok" and not e["headword"][:1].isupper() and e["label"].startswith("займенник")
            ]
            if len(pron_entries) == 1:
                p_entry = pron_entries[0]
                binding = {
                    "decided_by": f"redirect_ulif:{redir_lemma}",
                    "state": "bound",
                    "ulif_entry_id": p_entry["id"],
                    "headword": p_entry["headword"],
                    "label": p_entry["label"],
                    "sha256": p_entry["sha256"],
                }
                stress = StressContext(readers, lemma, binding)
                headword_stress = stress.helper(lemma, cite["tags"])
        elif (
            teaching == "noninfl" and block.get("noninfl_senses") and headword_stress["state"].startswith("unresolved:")
        ):
            head_str = (block.get("head") or "").lower()
            if ACUTE in head_str and plain(head_str) == lemma:
                src_key = dic.SOURCE_NAMES.get(block["source"], block["source"])
                hdr_loc = (block.get("header") or {}).get("locator") or f"{block['source']}:{block['id']}"
                headword_stress = {
                    "state": "marked",
                    "source": src_key,
                    "readings": [
                        {"reading": reading, "source": src_key, "evidence": [f"{src_key}_head:{hdr_loc}"]}
                        for reading in dic.split_stress_readings(head_str)
                    ],
                }
    omitted_senses: list[dict[str, Any]] = list(block.get("omitted_damaged_senses") or [])
    if block["state"] not in ("bound", "held_identity"):
        holds.append("held:" + block["state"].removeprefix("unresolved:"))
    elif block["state"] == "bound" and not name:
        kept_senses: list[dict[str, Any]] = []
        has_blank_sense = False
        is_perf_verb = teaching == "verb" and aspect == "perf" and grammar.get("aspect") != "biaspectual"
        is_combined = (
            dic.is_combined_aspect_article(block.get("aspect_heads"), block.get("redirect"), lemma)
            if is_perf_verb
            else False
        )
        shared_partner = dic.shared_aspect_partner(block.get("aspect_heads"), lemma) if is_perf_verb else None
        pair_names_both = shared_partner is not None
        raw_senses = list(block.get("senses") or [])
        multi_own_senses = sum(1 for s in raw_senses if s.get("definition")) > 1
        perf_has_valid_sense = False
        has_shared_sense = False
        dok_shared_pair: dict[str, Any] | None = None
        dok_ref_holds: list[str] = []
        for sense in raw_senses:
            if sense["definition"]:
                if teaching == "verb" and _other_entry_imperative(
                    readers, sense.get("qualifier") or "", set(own_entries)
                ):
                    omitted_senses.append(
                        {
                            "sense_id": sense["sense_id"],
                            "number": sense["number"],
                            "qualifier": sense["qualifier"],
                            "locator": sense["qualifier_locator"],
                            "reason": "other_entry_imperative",
                        }
                    )
                elif is_perf_verb:
                    dok_ref = dic.parse_perfective_partner_ref(str(sense["definition"]))
                    if dok_ref is not None:
                        t_src, t_part, t_reason = _resolve_dok_do_target(
                            readers,
                            dok_ref["target"],
                            dok_ref["head_readings"],
                            preferred_source=block.get("source"),
                            homonym=dok_ref["homonym"],
                        )
                        if t_src is not None and t_part is not None:
                            t_parsed = dic.senses(t_src, t_part)
                            t_senses = [ts for ts in (t_parsed.get("senses") or []) if ts.get("definition")]
                            if dok_ref["sense_num"] is not None:
                                t_senses = [ts for ts in t_senses if ts.get("number") == dok_ref["sense_num"]]
                            t_printed = printed_article(readers, dok_ref["target"], t_src, t_part, t_senses)
                            expanded_any = False
                            for ts in t_senses:
                                t_fit = dic.classify_perfective_sense(
                                    ts,
                                    analyses=getattr(readers, "analyses", None),
                                    ulif_entries=getattr(readers, "ulif_entries", None),
                                    is_combined_article=True,
                                    pair_names_both=True,
                                )
                                if t_fit == "imperfective_only":
                                    omitted_senses.append(
                                        {
                                            "sense_id": f"{sense['sense_id']}:{ts['sense_id']}"
                                            if multi_own_senses
                                            else ts["sense_id"],
                                            "number": ts["number"],
                                            "qualifier": ts.get("qualifier") or "",
                                            "locator": ts.get("qualifier_locator") or ts.get("definition_locator"),
                                            "reason": "imperfective_only_sense",
                                        }
                                    )
                                    continue
                                exp_sid = (
                                    f"{sense['sense_id']}:{ts['sense_id']}" if multi_own_senses else ts["sense_id"]
                                )
                                kept_senses.append(
                                    {
                                        **ts,
                                        "sense_id": exp_sid,
                                        "aspect_scope": "shared_pair",
                                        "candidate_only": True,
                                        "partner_ref": {
                                            "target": dok_ref["target"],
                                            "from_sense_id": sense["sense_id"],
                                            "from_definition": sense["definition"],
                                            "from_locator": sense["definition_locator"],
                                            "target_source": t_src["table"],
                                            "target_id": t_src["id"],
                                            "target_partition": t_part["partition"],
                                            "target_sense_id": ts["sense_id"],
                                            "target_locator": ts["definition_locator"],
                                            "target_sha256": t_src["sha256"],
                                            "target_printed": t_printed,
                                        },
                                    }
                                )
                                expanded_any = True
                            if expanded_any:
                                has_shared_sense = True
                                perf_has_valid_sense = True
                                if dok_shared_pair is None:
                                    t_hdr = t_parsed.get("header") or {}
                                    dok_shared_pair = {
                                        "imperf": dok_ref["target"],
                                        "perf": dic._head_key(lemma),
                                        "locator": sense["definition_locator"],
                                        "target_locator": t_hdr.get("locator") or f"{t_src['table']}:{t_src['id']}",
                                        "target_source": t_src["table"],
                                        "target_id": t_src["id"],
                                        "target_sha256": t_src["sha256"],
                                    }
                            else:
                                dok_ref_holds.append("held:redirect_dictionary_sense_unparsed")
                                kept_senses.append(sense)
                        else:
                            hold_code = f"held:{t_reason or 'redirect_dictionary_entry_missing'}"
                            if hold_code not in dok_ref_holds:
                                dok_ref_holds.append(hold_code)
                            kept_senses.append(sense)
                    else:
                        fit = dic.classify_perfective_sense(
                            sense,
                            analyses=getattr(readers, "analyses", None),
                            ulif_entries=getattr(readers, "ulif_entries", None),
                            is_combined_article=is_combined,
                            pair_names_both=pair_names_both,
                            own_entries=set(own_entries),
                        )
                        if fit == "imperfective_only":
                            omitted_senses.append(
                                {
                                    "sense_id": sense["sense_id"],
                                    "number": sense["number"],
                                    "qualifier": sense["qualifier"],
                                    "locator": sense["qualifier_locator"],
                                    "reason": "imperfective_only_sense",
                                }
                            )
                        else:
                            if fit == "shared_pair" and shared_partner is not None:
                                sense = {**sense, "aspect_scope": "shared_pair"}
                                has_shared_sense = True
                            if fit in ("perfective", "shared_pair"):
                                perf_has_valid_sense = True
                            kept_senses.append(sense)
                else:
                    kept_senses.append(sense)
            elif sense.get("qualifier"):
                omitted_senses.append(
                    {
                        "sense_id": sense["sense_id"],
                        "number": sense["number"],
                        "qualifier": sense["qualifier"],
                        "locator": sense["qualifier_locator"],
                    }
                )
            else:
                has_blank_sense = True
        block["senses"] = kept_senses
        if is_perf_verb and has_shared_sense and isinstance(block.get("header"), dict):
            if shared_partner is not None:
                block["header"]["shared_aspect_pair"] = {
                    "imperf": shared_partner["head"],
                    "perf": dic._head_key(lemma),
                    "locator": shared_partner["locator"],
                }
            elif dok_shared_pair is not None:
                block["header"]["shared_aspect_pair"] = dok_shared_pair
        if has_blank_sense or not kept_senses:
            holds.append("held:dictionary_sense_unparsed")
        elif dok_ref_holds:
            for code in dok_ref_holds:
                if code not in holds:
                    holds.append(code)
        elif is_perf_verb and not perf_has_valid_sense:
            holds.append("held:perfective_sense_missing")
    paradigm: dict[str, Any]
    restrictions: list[dict[str, Any]] = []
    partners: list[dict[str, Any]] = []
    withheld: list[dict[str, Any]] = []
    parts = tag_parts(cite["tags"])
    if teaching == "verb":
        lexeme = verb_lexeme(
            readers, aux, lemma, own_entries, decision, fixed_binding=binding if homonym is not None else None
        )
        paradigm = {"profile": "verb_paired", "own_columns": lexeme["columns"], "partner_columns": []}
        withheld = lexeme["withheld"]
        binding = {"by_aspect": lexeme["ulif"]}
        grammar["conjugation"] = sorted({c["conjugation"] for c in lexeme["columns"] if c["conjugation"]})
        if aspect is not None and grammar["aspect"] != "biaspectual":
            partners = aspect_partners(readers, lemma, aspect, block, selection_ids)
            for partner in partners:
                if partner["state"] == "bound":
                    p_lexeme = verb_lexeme(readers, aux, partner["lemma"], partner["vesum_entry_ids"])
                    paradigm["partner_columns"] += p_lexeme["columns"]
                    break
        grammar["reflexive"] = _meaningful_reflexive(
            readers,
            lemma,
            aspect if grammar.get("aspect") != "biaspectual" else None,
            selection_ids,
        )
    elif teaching in INVARIABLE:
        paradigm = {
            "profile": "invariable",
            "label": "незмінюване слово",
            "cells": [
                make_cell(
                    "inv",
                    "форма",
                    "required",
                    [
                        {
                            "plain": lemma,
                            "origin": "vesum",
                            "vesum_form_id": cite["id"],
                            "tags": cite["tags"],
                            "condition": None,
                            "stress": headword_stress,
                        }
                    ],
                )
            ],
        }
        if teaching == "conj":
            grammar["conj_type"] = "підрядний" if "subord" in parts else "сурядний" if "coord" in parts else None
        if "compb" in parts:
            grammar["comparison"] = {"state": "omitted", "reason": "comparison_forms_not_linked"}
    elif "nv" in parts:
        paradigm = {
            "profile": "indeclinable",
            "label": "невідмінюваний",
            "cells": [
                make_cell(
                    "nv",
                    "усі відмінки",
                    "required",
                    [
                        {
                            "plain": lemma,
                            "origin": "vesum",
                            "vesum_form_id": cite["id"],
                            "tags": cite["tags"],
                            "condition": None,
                            "stress": headword_stress,
                        }
                    ],
                )
            ],
        }
    else:
        ulif_page = (
            _read_ulif_paradigm_page(readers, binding["ulif_entry_id"])[0]
            if binding.get("state") == "bound" and binding.get("ulif_entry_id")
            else None
        )
        table = nominal_table(forms, stored, teaching, stress, ulif_page=ulif_page)
        withheld = table.pop("withheld")
        number = None
        if teaching == "noun":
            number, restrictions = noun_number(table, forms, binding, block, readers, lemma)
        plural_note = table.pop("plural_note", None)
        unshown_plural = table.pop("unshown_plural", [])
        paradigm = {"profile": "nominal", "table": table, "number": number}
        if plural_note:
            paradigm["plural_note"] = plural_note
        if unshown_plural:
            paradigm["unshown_plural"] = unshown_plural
    withheld_reason = next((h for h in holds if h in HOMONYM_FORM_HOLDS), None) if homonym else None
    if withheld_reason:
        # The dictionary homonym and the shared VESUM entry disagree, or ULIF has no entry for this
        # homonym: no table of another reading's forms is shown (design §4.A.3).
        paradigm = {"profile": "withheld", "reason": withheld_reason.removeprefix("held:"), "cells": []}
        restrictions, withheld = [], []
    if teaching in ("noun",):
        gender = next((GENDERS[g] for g in ("m", "f", "n") if g in parts), None)
        # A plural-only noun has no grammatical gender: it is stated under number instead.
        grammar["gender"] = None if "ns" in parts else gender
        grammar["number"] = "тільки множина (множинний іменник)" if "ns" in parts else None
        grammar["animacy"] = "істота" if "anim" in parts else "неістота" if "inanim" in parts else None
        if withheld_reason:
            # The shared VESUM entry is not this homonym's: its gender and animacy are not either. Only
            # what this homonym's own ULIF label prints is shown; nothing is inferred from an absence.
            if binding["state"] == "bound":
                facts = label_facts(binding["label"])
            else:
                # No ULIF entry: the gender the dictionary header prints for this homonym («III -и, ж.»).
                printed = set(PRINTED_GENDER.findall((block.get("header") or {}).get("text") or ""))
                facts = {
                    "gender": {"ч": "m", "ж": "f", "с": "n"}[printed.pop()] if len(printed) == 1 else None,
                    "anim": False,
                }
            grammar["gender"] = GENDERS.get(facts["gender"] or "")
            grammar["number"] = None
            grammar["animacy"] = "істота" if facts["anim"] else None
    if teaching == "pron":
        grammar["pron_type"] = [PRON_TYPES[t] for t in PRON_TYPES if t in parts]
    for bound in binding.get("by_aspect", [binding]):
        stresses = {c[1].lower() for c in bound.get("candidates", [])}
        if bound["state"] == "unresolved:same_label_homonyms" and len(stresses) > 1:
            # Homonyms with different stress (дя́кувати / дякува́ти) that СУМ-20 does not separate.
            holds.append("held:ulif_homonyms_unseparated")
    bound = all(b["state"] == "bound" for b in binding.get("by_aspect", [binding]))
    # A bound non-verb ULIF entry lists forms to compare with (стіл, день, цвях, сонце).
    listing = stress if teaching != "verb" and bound else None
    omitted_variants = omit_unverified_variants(paradigm, bound, listing, block.get("header"))
    if teaching != "verb" and not withheld_reason:
        note_left_out_forms(vesum_forms, stored, paradigm, withheld, omitted_variants)
    cells = _all_cells(paradigm)
    blocking = sorted({code for cell in cells for code in blockers(cell)})
    blocked_cells = [cell["slot"] for cell in cells if blockers(cell)]
    notes = sorted({code for cell in cells for code in notices(cell)})
    own_forms = {f["form"] for f in forms} if name else {f["form"].lower() for f in forms if is_clean(f["tags"])}
    card_id = homonym["card_id"] if homonym else selection["card_id"]
    dict_identity = {k: block.get(k) for k in ("source", "id", "sha256", "partition", "redirect", "printed")}
    if homonym is not None and homonym["dictionary"]["partition"] == "article" and block["state"] == "bound":
        dict_identity["source_label"] = block["source_label"]
    if block.get("source_note"):
        dict_identity["source_note"] = block["source_note"]
    identity = {
        "vesum_entry_ids": own_entries if teaching == "verb" else ([] if withheld_reason else [entry_id]),
        "vesum_citation": None if withheld_reason else [cite["id"], cite["tags"]],
        "ulif": binding,
        "dictionary": dict_identity,
    }
    examples = []
    admitted = None
    if admission is not None and block["state"] == "bound" and not holds and not blocking:
        admitted = admit(readers, admission, card_id, block["senses"], own_forms, meaning_form_link(identity))
        if admitted["state"] == "admitted":
            examples.append(admitted)
        else:
            reason = admitted["reason"].split(":")[0]
            notes.append(reason if reason.startswith("example_") else "example_" + reason)
    elif admission is not None:
        # A recorded pick is never admitted on a held or blocked card; the audit says so.
        notes.append("example_card_not_ready")
    example = choose_example(readers, block, own_forms) if block["state"] == "bound" and not examples else None
    if admitted is not None and admitted["state"] != "admitted":
        # The recorded pick did not pass admission: it stays in the audit, never on the card.
        examples.append({**admitted, "review": {"state": "pending_admission", "reason": admitted["reason"]}})
    elif example:
        # Design §6.A admits an example only from a full-passage admission with an independent
        # review bound to the example, its sense and its meaning-to-forms link. No such admission
        # exists for dictionary illustrations here, so every example stays a candidate.
        examples.append(
            {**example, "review": {"state": "pending_admission", "reason": "design_6a_passage_admission_required"}}
        )
    elif not examples:
        notes.append("example_unavailable")
    for sense in block.get("senses") or []:
        # Records keep the source span of every quotation, never the copied quotation text.
        sense["illustrations"] = [q["locator"] for q in sense["illustrations"]]
    # An example is an editorial choice (design §6.3): until an independent APPROVE binds its
    # digest it is a candidate, kept off the learner card, and it never gates the forms.
    for example in examples:
        if example.get("state") != "admitted":
            notes.append("example_candidate_" + example["review"]["state"])
    if blocking:
        status = "blocked"
    elif holds:
        status = "held"
    else:
        status = "ready"
    record: dict[str, Any] = {
        "schema": SCHEMA,
        "card_id": card_id,
        "word_id": selection["word_id"],
        "headword": lemma,
        "homonym": (
            {
                "key": homonym["homonym_key"],
                "label": homonym["dictionary"]["partition"],
                "a1_view": homonym["a1_view"],
                "meaning_form_conflict": conflict,
            }
            if homonym
            else None
        ),
        "stress": headword_stress,
        "grammar": grammar,
        "identity": identity,
        "senses": block.get("senses") or [],
        "dictionary_header": block.get("header"),
        "aspect_partners": partners,
        "paradigm": paradigm,
        "restrictions": restrictions,
        "withheld": withheld,
        "omitted_variants": omitted_variants,
        "examples": examples,
        "views": {"a1": {"sense_id": None}} if homonym is None or homonym["a1_view"] else {},
        "translations": {},
        "default_toggle_state": "off",
        "publication": {
            "status": status,
            "blockers": blocking,
            "blocked_cells": blocked_cells,
            "holds": holds,
            "notices": sorted(set(notes)),
        },
    }
    if name:
        record["card_kind"] = "name"
        record["name_kind"] = name_kind
    if omitted_senses:
        record["omitted_senses"] = omitted_senses
    return record


# ---------------------------------------------------------------------- batch


def load_json(root: Path, rel: str) -> Any:
    return json.loads((root / rel).read_text())


def check_homonym_group(word_id: str, selection: dict[str, Any], group: dict[str, Any]) -> None:
    """One card per dictionary homonym: the selection's card ID is the A1 card, every ID is unique."""
    cards = group["cards"]
    ids = [card["card_id"] for card in cards]
    require(len(set(ids)) == len(ids), f"homonym_card_id_repeated:{word_id}")
    require(all(re.fullmatch(r"wc_[0-9a-hjkmnp-tv-z]{12}", i) for i in ids), f"homonym_card_id_malformed:{word_id}")
    a1 = [card for card in cards if card["a1_view"]]
    require(len(a1) == 1 and a1[0]["card_id"] == selection["card_id"], f"homonym_a1_card_not_selection_id:{word_id}")
    keys = [card["homonym_key"] for card in cards]
    require(len(set(keys)) == len(keys), f"homonym_key_repeated:{word_id}")


def compile_pilot(root: Path, readers: SourceReaders) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    pilot = load_json(root, PILOT)
    selection_doc = load_json(root, SELECTION)
    records = {r["word_id"]: r for r in selection_doc["records"]}
    selection_ids = {
        r["text"]: r["card_id"] for r in selection_doc["records"] if r["status"] == "selected" and r.get("card_id")
    }
    aux = AuxForms(readers)
    admissions_doc = load_json(root, ADMISSIONS) if (root / ADMISSIONS).exists() else {"admissions": {}}
    admissions = admissions_doc["admissions"]
    homonym_cards = pilot.get("homonym_cards") or {}
    out = []
    for word_id in pilot["word_ids"]:
        selection = records.get(word_id)
        if selection is None or selection["status"] != "selected" or not selection.get("card_id"):
            raise Refusal(f"selection_not_allocated:{word_id}")
        try:
            group = homonym_cards.get(word_id)
            if group is None:
                out.append(
                    compile_card(
                        selection,
                        readers,
                        aux,
                        selection_ids,
                        pilot.get("homonym_decisions"),
                        admission=admissions.get(selection["card_id"]),
                    )
                )
                continue
            check_homonym_group(word_id, selection, group)
            for card in group["cards"]:
                homonym = {**card, "decided_by": group["decided_by"]}
                out.append(
                    compile_card(selection, readers, aux, selection_ids, None, homonym, admissions.get(card["card_id"]))
                )
        except Refusal as refusal:
            raise Refusal(f"{word_id}:{refusal}") from refusal
    sense_registry = sense_identity.load(root)
    for record in out:
        sense_identity.attach(sense_registry, record)
    compiled = {record["card_id"] for record in out}
    stray = sorted(set(admissions) - compiled)
    require(not stray, "admission_for_unknown_card:" + ",".join(stray))
    receipt = {
        "schema": "a1-v9-receipt.v1",
        "pins": readers.pins(),
        "pilot_sha256": digest(pilot),
        "admissions_sha256": digest(admissions_doc),
        "selection_sha256": digest(selection_doc),
        "records_sha256": digest(out),
        "count": len(out),
        "status": {s: sum(1 for r in out if r["publication"]["status"] == s) for s in ("ready", "held", "blocked")},
    }
    return out, receipt
