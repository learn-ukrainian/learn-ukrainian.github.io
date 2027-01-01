"""v9 §3: per-slot obligation, form and stress states for verbs and nominals.

Every cell carries an `obligation` (`required`, `conditional_required`, `optional`), a
`form_state` and a `stress_state`. A store omission never becomes `—`; only a proven
structural absence (`structurally_absent:<reason>`) prints `—`. Synthesized cells carry
`origin: synthesized`, a Правопис rule id and no VESUM form id; their stress is `marked`
only when every polysyllabic component is marked.

ULIF comes first for the table. A slot that the bound ULIF table prints empty is no gap: it never
blocks, and a VESUM form there is shown without stress (`open_ulif_gap`). A slot where ULIF prints
another form than VESUM shows the ULIF form (`ulif_form_item`). Neither rule touches the slots that
tie the two entries together: the headword, a noun's nominative and genitive singular, and every
person that ULIF prints.
"""

from __future__ import annotations

import re
from typing import Any

from . import dictionary as dic
from .sources import ACUTE, Refusal, plain, require, single_mark_readings, split_stress_readings

VOWELS = frozenset("аеєиіїоуюяАЕЄИІЇОУЮЯ")
NONSTD = frozenset({"arch", "subst", "short", "long", "alt", "rare", "bad", "slang", "vulg", "coll", "obsc"})
PROP = frozenset({"prop", "fname", "lname", "patr", "abbr"})
PERSONS = (("s:1", "я"), ("s:2", "ти"), ("s:3", "він, вона, воно"), ("p:1", "ми"), ("p:2", "ви"), ("p:3", "вони"))
PAST = (("m", "він"), ("f", "вона"), ("n", "воно"), ("p", "вони"))
IMPR = (("s:2", "ти"), ("p:1", "ми"), ("p:2", "ви"))
IMPR_3P = (("s:3", "він, вона, воно"), ("p:3", "вони"))
CASES = (
    ("v_naz", "називний"),
    ("v_rod", "родовий"),
    ("v_dav", "давальний"),
    ("v_zna", "знахідний"),
    ("v_oru", "орудний"),
    ("v_mis", "місцевий"),
    ("v_kly", "кличний"),
)
SLOT_TAGS = frozenset(
    {
        "inf",
        "pres",
        "futr",
        "past",
        "impr",
        "impers",
        "s",
        "p",
        "1",
        "2",
        "3",
        "m",
        "f",
        "n",
        "v_naz",
        "v_rod",
        "v_dav",
        "v_zna",
        "v_oru",
        "v_mis",
        "v_kly",
    }
)
NOMINAL_COLUMNS = {
    "s": "однина",
    "p": "множина",
    "m": "чоловічий рід",
    "f": "жіночий рід",
    "n": "середній рід",
    "x": "форма",
}
# Rule ids for synthesized cells (Правопис 2019).
RULE_FUTR_ANALYTIC = "pravopys_2019_115_8_1a"
RULE_PLUPERFECT = "pravopys_2019_115_9"
RULE_CONDITIONAL = "pravopys_2019_117"
RULE_IMPR_ANALYTICAL = "analytical_3p_nekhai"
RULE_REFL_PREP = "pravopys_2019_109"
RULE_DEM_NEUT_LOC = "pravopys_2019_111"
INITIALISM_RE = re.compile(r"^[А-ЯІЇЄҐA-Z]{2,}$")
ULIF_CASE_MAP = {
    "називний": "v_naz",
    "родовий": "v_rod",
    "давальний": "v_dav",
    "знахідний": "v_zna",
    "орудний": "v_oru",
    "місцевий": "v_mis",
    "кличний": "v_kly",
}
ULIF_COL_MAP = {
    "однина": "s",
    "множина": "p",
    "чол. р.": "m",
    "жін. р.": "f",
    "сер. р.": "n",
    "": "x",
}
DEM_NEUT_LOC_NORM = {
    ("цей", "цьому"): "цьо́му",
    ("оцей", "оцьому"): "оцьо́му",
}
ULIF_TENSE_BLOCKS = {"наказовий спосіб": "impr", "теперішній час": "pres", "майбутній час": "futr"}
VERB_SECTION_BLOCKS = {"pres": "pres", "futr_simple": "futr", "futr_synthetic": "futr", "impr_synthetic": "impr"}


def tag_parts(tags: str) -> list[str]:
    return tags.split(":")


def is_clean(tags: str) -> bool:
    return not (set(tag_parts(tags)) & (NONSTD | PROP))


def nonstandard(tags: str) -> str | None:
    found = sorted(set(tag_parts(tags)) & NONSTD)
    return found[0] if found else None


def syllables(word: str) -> int:
    return sum(1 for char in word if char in VOWELS)


def is_initialism(word: str, tags: str | None = None) -> bool:
    """True for all-caps initialisms/abbreviations (e.g. США) whose written vowel count is not syllable count."""
    bare = plain(word).strip()
    if INITIALISM_RE.fullmatch(bare):
        return True
    return bool(tags and "abbr" in tag_parts(tags))


def transfer_marks(marked: str, written: str) -> str:
    bare = marked.replace(ACUTE, "")
    norm_bare = bare.replace("’", "'").replace("ʼ", "'").lower()
    norm_written = written.replace("’", "'").replace("ʼ", "'").lower()
    require(norm_bare == norm_written and len(bare) == len(written), "stress_reading_base_mismatch")
    out, index = [], 0
    for char in marked:
        if char == ACUTE:
            out.append(ACUTE)
            continue
        out.append(written[index])
        index += 1
    return "".join(out)


def _teaching_from_tags(tags: str | None) -> str | None:
    if not tags:
        return None
    parts = tag_parts(tags)
    if parts[0] in ("noun", "adj") and "pron" in parts:
        return "pron"
    if parts[0] == "adj" and "numr" in parts:
        return "numr"
    return parts[0] or None


def _aspect_from_tags(tags: str | None) -> str | None:
    if not tags:
        return None
    parts = tag_parts(tags)
    if "perf" in parts:
        return "perf"
    if "imperf" in parts:
        return "imperf"
    return None


class StressContext:
    """Stress lookups for one lexeme, with v9 reason codes for unresolved readings."""

    def __init__(self, readers: Any, lemma: str, ulif_binding: dict[str, Any]) -> None:
        self.readers = readers
        self.lemma = lemma
        self.binding = ulif_binding
        self._entry_rows_by_entry: list[tuple[int, list[dict[str, Any]]]] | None = None
        self._dict_cache: dict[tuple[str, str | None, str | None], list[tuple[str, dict[str, dict[str, Any]]]]] = {}

    def lists(self, form: str, tags: str | None) -> bool:
        """The bound ULIF entry prints this form in this slot (stress marked or not)."""
        if self.binding.get("state") != "bound":
            return False
        return bool(self._slot_rows(form, tags, stressed_only=False))

    def _load_entries(self) -> list[tuple[int, list[dict[str, Any]]]]:
        if self._entry_rows_by_entry is None:
            # A homonym card may bind several same-stress ULIF entries (one per ULIF sense
            # group); a slot's readings must then agree across all of them.
            entry_ids = self.binding.get("ulif_entry_ids") or [self.binding["ulif_entry_id"]]
            self._entry_rows_by_entry = [(entry, self.readers.ulif_forms(entry)) for entry in entry_ids]
        return self._entry_rows_by_entry

    def printed(self, tags: str) -> list[dict[str, Any]]:
        """Every row the bound ULIF entry prints for this case or person, whatever the form.

        Rows of the last printed cell are left out: where our copy was cut off, that cell holds half a word.
        """
        if self.binding.get("state") != "bound":
            return []
        named = {tag for tag in tag_parts(tags) if tag in ("1", "2", "3") or tag.startswith("v_")}
        # «звучачи́» is printed as `pres` alone: a row counts only if it names the case or the person itself.
        last = [rows[-1].get("tags") for _, rows in self._load_entries() if rows]
        return [
            row
            for row in self._slot_rows(None, tags, stressed_only=False)
            if named <= set(row["tags"]) and row["tags"] not in last
        ]

    @staticmethod
    def _filter_rows(
        rows: list[dict[str, Any]], form: str | None, tags: str | None, *, stressed_only: bool = True
    ) -> list[dict[str, Any]]:
        parts = set(tag_parts(tags or ""))
        if parts & {"m", "f", "n"}:
            parts.add("s")  # VESUM past and adjective genders imply the singular ULIF prints
        if "impers" in parts:
            parts.add("past")  # ULIF prints «да́но» as past + impers, VESUM as impers alone
        if "numr" in parts and "p" in parts and not (parts & {"m", "f", "n"}):
            # Plural-only numerals («два» → «двома») print identical oblique forms per gender in ULIF.
            parts |= {"m", "f", "n"}
        # A ULIF row fits when every slot tag it prints is in the VESUM analysis.
        target = form.lower() if form is not None else None

        def _match(allowed: set[str]) -> list[dict[str, Any]]:
            out: list[dict[str, Any]] = []
            for row in rows:
                if not isinstance(row, dict) or not isinstance(row.get("form"), str):
                    continue
                stressed = row.get("stressed")
                if stressed is not None and not isinstance(stressed, str):
                    continue
                row_tags = row.get("tags")
                if not isinstance(row_tags, list) or not all(isinstance(tag, str) for tag in row_tags):
                    continue
                if (
                    (target is None or row["form"].lower() == target)
                    and (ACUTE in (stressed or "") or not stressed_only)
                    and all(tag in allowed for tag in row_tags if tag in SLOT_TAGS)
                ):
                    out.append(row)
            return out

        matched = _match(parts)
        if not matched and target is not None and "noun" in parts and "inanim" in parts and "v_zna" in parts:
            # Inanimate accusative is syncretic with nominative; recovers nouns ULIF tags animate («круасан»).
            matched = _match((parts - {"v_zna"}) | {"v_naz"})
        matched.sort(key=lambda row: (row.get("variant") or 1, row["id"]))
        return matched

    def _slot_rows(self, form: str | None, tags: str | None, *, stressed_only: bool = True) -> list[dict[str, Any]]:
        return [
            row
            for _, entry_rows in self._load_entries()
            for row in self._filter_rows(entry_rows, form, tags, stressed_only=stressed_only)
        ]

    def _from_bound_entry(self, form: str, tags: str | None) -> dict[str, Any]:
        loaded = self._load_entries()
        per_entry_readings: list[frozenset[str]] = []
        evidence_by_reading: dict[str, list[str]] = {}
        order: list[str] = []
        any_rows = False
        for _, entry_rows in loaded:
            matched = self._filter_rows(entry_rows, form, tags)
            if not matched:
                per_entry_readings.append(frozenset())
                continue
            any_rows = True
            entry_set: set[str] = set()
            for row in matched:
                ev = f"ulif_forms:{row['id']}"
                for reading in dic.split_stress_readings((row["stressed"] or "").lower()):
                    entry_set.add(reading)
                    if reading not in evidence_by_reading:
                        evidence_by_reading[reading] = []
                        order.append(reading)
                    if ev not in evidence_by_reading[reading]:
                        evidence_by_reading[reading].append(ev)
            per_entry_readings.append(frozenset(entry_set))
        if not any_rows:
            return {"state": "unresolved:ulif_slot_omitted", "readings": []}
        # Within a single bound ULIF entry, multiple readings in the same slot are source-printed
        # variants (e.g. locative variants); show all of them. Across multiple bound entries,
        # every entry that lists this slot must agree on the same set of readings (an entry that
        # omits plural or a variant form never conflicts with a sibling entry that prints it).
        populated = [readings for readings in per_entry_readings if readings]
        if len(loaded) > 1 and len(set(populated)) > 1:
            return {"state": "unresolved:ambiguous_homograph", "readings": []}
        return {
            "state": "marked",
            "readings": [
                {"reading": transfer_marks(reading, form), "evidence": evidence_by_reading[reading]}
                for reading in order
            ],
        }

    def _dict_tiers(
        self, target_lemma: str, teaching: str | None, aspect: str | None
    ) -> list[tuple[str, dict[str, dict[str, Any]]]]:
        key = (target_lemma, teaching, aspect)
        if key not in self._dict_cache:
            tiers: list[tuple[str, dict[str, dict[str, Any]]]] = []
            for tier_name, method in (("sum20", "sum20_official"), ("sum20_mirror", "sum20_mirror"), ("vts", "vts")):
                reader = getattr(self.readers, method, None)
                if reader is None:
                    continue
                merged: dict[str, dict[str, Any]] = {}
                for source in reader(target_lemma):
                    forms_map = dic.header_stress_forms(source, target_lemma, teaching, aspect)
                    for plain_form, payload in forms_map.items():
                        if plain_form not in merged:
                            merged[plain_form] = {
                                "readings": list(payload["readings"]),
                                "conflict": bool(payload["conflict"]),
                            }
                            continue
                        existing_set = {r["reading"] for r in merged[plain_form]["readings"]}
                        new_set = {r["reading"] for r in payload["readings"]}
                        if existing_set != new_set or payload["conflict"]:
                            merged[plain_form]["conflict"] = True
                        for item in payload["readings"]:
                            if all(r["reading"] != item["reading"] for r in merged[plain_form]["readings"]):
                                merged[plain_form]["readings"].append(item)
                if merged:
                    tiers.append((tier_name, merged))
            self._dict_cache[key] = tiers
        return self._dict_cache[key]

    def _pronoun_form_tiers(self, form_key: str, target_lemma: str) -> list[tuple[str, dict[str, dict[str, Any]]]]:
        """Standalone dictionary entries for a pronoun form explicitly citing `target_lemma` («чому» → «від що»/«див. що»)."""
        ref_re = re.compile(rf"(?<![\w-])(?:від|див\.)\s+{re.escape(target_lemma)}(?![\w-])", re.IGNORECASE)
        tiers: list[tuple[str, dict[str, dict[str, Any]]]] = []
        for tier_name, method in (("sum20", "sum20_official"), ("sum20_mirror", "sum20_mirror"), ("vts", "vts")):
            reader = getattr(self.readers, method, None)
            if reader is None:
                continue
            merged: dict[str, dict[str, Any]] = {}
            for source in reader(form_key):
                parts = dic.partitions(source, form_key)
                cites_lemma = any(
                    "pron" in dic.partition_pos(source, p)
                    and ref_re.search(plain(source["article_text"][p["span"][0] : p["span"][1]]).casefold())
                    for p in parts
                )
                if not cites_lemma:
                    continue
                payload = dic.header_stress_forms(source, form_key, "pron", None).get(form_key)
                if not payload or not payload["readings"]:
                    continue
                if form_key not in merged:
                    merged[form_key] = {"readings": list(payload["readings"]), "conflict": bool(payload["conflict"])}
                    continue
                existing_set = {r["reading"] for r in merged[form_key]["readings"]}
                new_set = {r["reading"] for r in payload["readings"]}
                if existing_set != new_set or payload["conflict"]:
                    merged[form_key]["conflict"] = True
                for item in payload["readings"]:
                    if all(r["reading"] != item["reading"] for r in merged[form_key]["readings"]):
                        merged[form_key]["readings"].append(item)
            if merged:
                tiers.append((tier_name, merged))
        return tiers

    def _dict_stress(self, form: str, target_lemma: str, tags: str | None) -> dict[str, Any] | None:
        """Header stress fallback in strict order: СУМ-20 (official, mirror), then ВТС.

        When sources agree, the highest-precedence source supplies the reading and is named.
        When sources disagree (or two fitting homonyms within one source disagree), the slot
        waits with `unresolved:dictionary_stress_conflict` and all competing readings recorded.
        """
        teaching = _teaching_from_tags(tags)
        aspect = _aspect_from_tags(tags) if teaching == "verb" else None
        form_key = form.lower()
        hits: list[tuple[str, list[dict[str, Any]], bool]] = []
        for tier_name, forms_map in self._dict_tiers(target_lemma, teaching, aspect):
            entry = forms_map.get(form_key)
            if entry and entry["readings"]:
                hits.append((tier_name, entry["readings"], entry["conflict"]))
        if not hits and teaching == "pron" and form_key != target_lemma.lower():
            for tier_name, forms_map in self._pronoun_form_tiers(form_key, target_lemma.lower()):
                entry = forms_map.get(form_key)
                if entry and entry["readings"]:
                    hits.append((tier_name, entry["readings"], entry["conflict"]))
        if not hits:
            return None
        reading_sets = {frozenset(item["reading"] for item in items) for _, items, _ in hits}
        has_conflict = any(conflict for _, _, conflict in hits) or len(reading_sets) > 1
        if has_conflict:
            conflicts: list[dict[str, Any]] = []
            seen: set[tuple[str, str]] = set()
            for _, items, _ in hits:
                for item in items:
                    pair = (item["reading"], item["source"])
                    if pair in seen:
                        continue
                    seen.add(pair)
                    conflicts.append(
                        {
                            "reading": transfer_marks(item["reading"], form),
                            "source": item["source"],
                            "evidence": [f"{item['source']}_head:{item['locator']}"],
                        }
                    )
            return {
                "state": "unresolved:dictionary_stress_conflict",
                "readings": [],
                "conflicts": conflicts,
            }
        chosen_tier, chosen_items, _ = hits[0]
        return {
            "state": "marked",
            "source": chosen_tier,
            "readings": [
                {
                    "reading": transfer_marks(item["reading"], form),
                    "source": item["source"],
                    "evidence": [f"{item['source']}_head:{item['locator']}"],
                }
                for item in chosen_items
            ],
        }

    def helper(self, form: str, tags: str | None, lemma: str | None = None) -> dict[str, Any]:
        initialism = is_initialism(form, tags)
        if not initialism and syllables(form) <= 1:
            return {"state": "none", "readings": []}
        target_lemma = lemma or self.lemma
        binding_state = self.binding.get("state") or ""
        if binding_state == "unresolved:homonym_ulif_entry_missing":
            return {"state": binding_state, "readings": []}
        if binding_state in ("unresolved:aspect_label_conflict", "unresolved:pos_label_conflict"):
            # ULIF prints this spelling under another aspect or POS: never read ULIF, but a
            # POS-/aspect-matched СУМ-20 or ВТС header may supply the stress for this slot.
            if binding_state == "unresolved:aspect_label_conflict" and _aspect_from_tags(tags) is None:
                return {"state": binding_state, "readings": []}
            fallback = self._dict_stress(form, target_lemma, tags)
            if fallback is not None:
                return fallback
            return {"state": binding_state, "readings": []}
        if self.binding.get("decided_by"):
            # A homonym chosen through СУМ-20: every slot takes its stress from that ULIF entry.
            return self._from_bound_entry(form, tags)
        result = self.readers.stress(form.lower(), tags, target_lemma)
        from_override = result["state"] == "marked" and any(
            "stress_overrides" in (item.get("evidence") or []) for item in result["readings"]
        )
        if result["state"] == "marked" and not (from_override and self.binding.get("state") == "bound"):
            return {
                "state": "marked",
                "readings": [
                    {"reading": transfer_marks(item["reading"], form), "evidence": item["evidence"]}
                    for item in result["readings"]
                ],
            }
        if self.binding.get("state") == "bound":
            bound_res = self._from_bound_entry(form, tags)
            if bound_res["state"] == "marked":
                return bound_res
        if result["state"] == "marked":
            return {
                "state": "marked",
                "readings": [
                    {"reading": transfer_marks(item["reading"], form), "evidence": item["evidence"]}
                    for item in result["readings"]
                ],
            }
        reason = result["reason"]
        if reason == "ambiguous_homograph":
            if self.binding.get("state") != "bound":
                fallback = self._dict_stress(form, target_lemma, tags)
                if fallback is not None:
                    return fallback
            return {"state": "unresolved:ambiguous_homograph", "readings": []}
        fallback = self._dict_stress(form, target_lemma, tags)
        if fallback is not None:
            return fallback
        if reason == "no_dictionary_reading":
            if initialism:
                return {"state": "unresolved:abbreviation_stress_unmarked", "readings": []}
            state = self.binding.get("state") or "unresolved:ulif_entry_missing"
            reason = "ulif_slot_omitted" if state == "bound" else state.removeprefix("unresolved:")
        return {"state": "unresolved:" + reason, "readings": []}


def ulif_row_stress(form: str, ulif: dict[str, Any]) -> dict[str, Any]:
    """Stress printed on the joined ULIF row itself (verb derivatives, v9 §3.A items 7-8)."""
    if not is_initialism(form) and syllables(form) <= 1:
        return {"state": "none", "readings": []}
    if ACUTE not in (ulif.get("stressed") or ""):
        return {"state": "unresolved:ulif_slot_omitted", "readings": []}
    return {
        "state": "marked",
        "readings": [
            {"reading": transfer_marks(reading, form), "evidence": [f"ulif_forms:{ulif['id']}"]}
            for reading in single_mark_readings(ulif["stressed"])
        ],
    }


def form_item(form: dict[str, Any], stress: StressContext, *, condition: str | None = None) -> dict[str, Any]:
    helper = (
        ulif_row_stress(form["form"], form["ulif"])
        if form.get("ulif")
        else stress.helper(form["form"], form["tags"], form["lemma"])
    )
    return {
        "plain": form["form"],
        "origin": "vesum",
        "vesum_form_id": form["id"],
        "tags": form["tags"],
        "condition": condition,
        "stress": helper,
    }


def ulif_form_item(row: dict[str, Any]) -> dict[str, Any]:
    """A form of the bound ULIF table that the bound VESUM entry does not have."""
    return {
        "plain": row["form"],
        "origin": "ulif",
        "vesum_form_id": None,
        "ulif_form_id": row["id"],
        "tags": ":".join(row["tags"]),
        "condition": None,
        "stress": ulif_row_stress(row["form"], row),
        "note": "vesum_entry_lacks_form",
    }


def cell_stress(items: list[dict[str, Any]]) -> str | None:
    if not items:
        return None
    states: list[str] = [item["stress"]["state"] for item in items]
    unresolved = [state for state in states if state.startswith("unresolved:")]
    if unresolved:
        return unresolved[0]
    return "marked" if "marked" in states else "none"


def make_cell(
    slot: str,
    label: str,
    obligation: str,
    items: list[dict[str, Any]],
    absent: str | None = None,
    unresolved: str | None = None,
    *,
    origin: str = "attested",
) -> dict[str, Any]:
    if obligation == "optional" and not unresolved:
        unresolved = "omitted"
    if items:
        form_state = origin
    elif absent:
        form_state = "structurally_absent:" + absent
    else:
        form_state = "unresolved:" + (unresolved or "form_missing")
    return {
        "slot": slot,
        "label": label,
        "obligation": obligation,
        "form_state": form_state,
        "stress_state": cell_stress(items),
        "forms": items,
    }


def blockers(cell: dict[str, Any]) -> list[str]:
    """v9 §3.B publication effect of one cell."""
    obligation, form_state, stress_state = cell["obligation"], cell["form_state"], cell["stress_state"]
    out = []
    if form_state.startswith("unresolved:"):
        if obligation == "required":
            out.append("required_form_unresolved")
        elif obligation == "conditional_required" and cell["slot"].startswith("impr_synthetic"):
            out.append("impr_absence_unreviewed")
        elif obligation == "conditional_required" and cell["slot"].startswith("noun_plural"):
            out.append("noun_number_restriction_unreviewed")
    elif stress_state and stress_state.startswith("unresolved:"):
        if obligation == "required":
            out.append("required_stress_unresolved")
        elif obligation == "conditional_required":
            out.append("attested_slot_stress_unresolved")
    return out


def with_ulif_forms(
    items: list[dict[str, Any]], stress: StressContext, tags: str, withheld: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Add the forms ULIF prints in a slot where it knows none of the VESUM forms («тат» beside «татів»).

    A spelling that VESUM withholds from this very slot (rare, archaic, bad) does not come back through ULIF.
    """
    if not items or not all(item["stress"]["state"].startswith("unresolved:") for item in items):
        return items
    rows = stress.printed(tags)
    if {row["form"].lower() for row in rows} & {item["plain"].lower() for item in items}:
        return items
    slot = set(tag_parts(tags)) & SLOT_TAGS
    marked = {form["plain"].lower() for form in withheld if slot <= set(tag_parts(form["tags"]))}
    return items + [ulif_form_item(row) for row in rows if row["form"].lower() not in marked]


def note_unshown_ulif_forms(
    cell: dict[str, Any], stress: StressContext, tags: str, withheld: list[dict[str, Any]]
) -> None:
    """Record in the cell the forms that ULIF prints beside ours and the table does not show («чита́єм»).

    Each has its ULIF row and the reason: the mark of the VESUM form withheld from this cell, or no such form in
    VESUM. Only a ULIF cell with one of our forms counts: a verb of both aspects has two cells for one person.
    """
    if getattr(stress, "binding", {}).get("state") != "bound":
        return
    known = {item["plain"].lower() for item in cell["forms"]}
    rows = stress.printed(tags)
    shared = [set(row["tags"]) for row in rows if row["form"].lower() in known]
    slot = set(tag_parts(tags)) & SLOT_TAGS
    marked = {form["plain"].lower(): form for form in withheld if slot <= set(tag_parts(form["tags"]))}
    unshown = []
    for row in rows:
        if row["form"].lower() in known or set(row["tags"]) not in shared:
            continue
        item = ulif_form_item(row)
        if ours := marked.get(row["form"].lower()):
            item |= {"vesum_form_id": ours["vesum_form_id"], "note": ours["reason"]}
        unshown.append(item)
    if unshown:
        cell["unshown_ulif_forms"] = unshown


def open_ulif_gap(cell: dict[str, Any]) -> None:
    """The bound ULIF table prints this slot empty: a VESUM form stays, unstressed; no form is no gap."""
    if cell["forms"] and not (cell["stress_state"] or "").startswith("unresolved:"):
        return
    cell["obligation"] = "optional"
    if not cell["forms"]:
        cell["form_state"] = "unresolved:not_in_ulif_or_vesum"
    for form in cell["forms"]:
        if form["stress"]["state"].startswith("unresolved:"):
            form["stress"] = {"state": "unresolved:ulif_slot_omitted", "readings": []}
    cell["stress_state"] = cell_stress(cell["forms"])


def ulif_page_rows(page: Any) -> list[list[str]]:
    """Rows of a stored ULIF table as clean text, up to the last printed form.

    An empty cell counts only when the table goes on after it. Our importer closes the tags of a page that
    was cut off, so the last cells of such a copy look empty too.
    """
    rows = page.get("rows") if isinstance(page, dict) else None
    if not isinstance(rows, list) or not all(
        isinstance(row, list) and all(isinstance(cell, str) for cell in row) for row in rows
    ):
        return []
    clean = [[cell.replace("\xa0", " ").strip() for cell in row] for row in rows]
    while clean and not (clean[-1] and clean[-1][-1]):
        clean[-1] = clean[-1][:-1]
        if not clean[-1]:
            clean.pop()
    return clean


def ulif_empty_persons(stress: StressContext) -> set[tuple[str, str]]:
    """(tense, person) pairs that every bound ULIF table prints empty: «звучати» has no first person.

    A missing row proves nothing, nor does a tense without any third person: there our copy may be cut.
    """
    binding = getattr(stress, "binding", None) or {}
    if binding.get("state") != "bound":
        return set()
    from .compiler import _read_ulif_paradigm_page

    empty: list[set[tuple[str, str]]] = []
    for entry in binding.get("ulif_entry_ids") or [binding["ulif_entry_id"]]:
        page, failure = _read_ulif_paradigm_page(stress.readers, entry)
        cells: dict[tuple[str, str], str] = {}
        block = None
        for row in [] if failure else ulif_page_rows(page):
            if len(row) == 1:
                block = ULIF_TENSE_BLOCKS.get(row[0].casefold())
            elif block and len(row) == 3 and row[0] in ("1 особа", "2 особа", "3 особа"):
                cells[(block, f"s:{row[0][0]}")], cells[(block, f"p:{row[0][0]}")] = row[1:]
        live = {tense for (tense, person), text in cells.items() if text and person.endswith("3")} | {"impr"}
        empty.append({key for key, text in cells.items() if not text and key[0] in live})
    return set.intersection(*empty)


def notices(cell: dict[str, Any]) -> list[str]:
    if cell["obligation"] == "optional" and (cell["stress_state"] or "").startswith("unresolved:"):
        return ["optional_stress_unresolved"]
    return []


def order_by_ulif(items: list[dict[str, Any]], ulif_forms: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rank: dict[str, int] = {}
    for form in ulif_forms:
        rank.setdefault(form["form"].lower(), form["variant"] or 1)
    return sorted(items, key=lambda item: (rank.get(item["plain"].lower(), 9), item["vesum_form_id"] or 0))


# ====================================================================== verbs


def verb_aspect(tags: str) -> str:
    parts = tag_parts(tags)
    return "perf" if "perf" in parts else "imperf"


def _index_verb(
    forms: list[dict[str, Any]],
) -> tuple[dict[tuple[str, ...], list[dict[str, Any]]], list[dict[str, Any]]]:
    clean: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    withheld = []
    for form in forms:
        parts = tag_parts(form["tags"])
        if parts[0] != "verb":
            continue
        reason = nonstandard(form["tags"])
        if reason:
            withheld.append(
                {"plain": form["form"], "tags": form["tags"], "vesum_form_id": form["id"], "reason": "vesum_" + reason}
            )
            continue
        if "inf" in parts:
            key: tuple[str, ...] = ("inf",)
        elif "impers" in parts:
            key = ("impers",)
        elif "past" in parts:
            key = ("past", next(tag for tag in ("m", "f", "n", "p") if tag in parts))
        else:
            tense = next((tag for tag in ("pres", "futr", "impr") if tag in parts), None)
            if tense is None:
                continue
            number = "s" if "s" in parts else "p"
            person = next(tag for tag in ("1", "2", "3") if tag in parts)
            key = (tense, f"{number}:{person}")
        bucket = clean.setdefault(key, [])
        if all(item["form"] != form["form"] for item in bucket):
            bucket.append(form)
    return clean, withheld


class AuxForms:
    """бути (ULIF 30318, VESUM) for the analytic future and the pluperfect."""

    def __init__(self, readers: Any) -> None:
        entries = readers.lemma_entries("бути", "verb")
        require(entries, "aux_buty_vesum_missing")
        self.vesum, _ = _index_verb([f for e in entries for f in readers.entry_forms(e)])
        binding = next(
            (e for e in readers.ulif_entries("бути") if e["status"] == "ok" and "дієслово" in e["label"]), None
        )
        if binding is None:
            raise Refusal("aux_buty_ulif_missing")
        self.ulif = [f for f in readers.ulif_forms(binding["id"]) if (f["variant"] or 1) == 1]
        self.stress = StressContext(readers, "бути", {"state": "bound", "ulif_entry_id": binding["id"]})

    def form(self, key: tuple[str, ...]) -> dict[str, Any] | None:
        candidates = self.vesum.get(key) or []
        primary = {f["form"] for f in self.ulif}
        chosen = [form for form in candidates if form["form"] in primary]
        return chosen[0] if chosen else None


def _compose(parts: list[tuple[str, dict[str, Any]]], rule: str) -> dict[str, Any]:
    """One synthesized form from (written, stress-helper) components."""
    written = " ".join(text for text, _ in parts)
    stressed = []
    unresolved = None
    for text, helper in parts:
        if helper["state"] == "marked":
            stressed.append(helper["readings"][0]["reading"])
        else:
            stressed.append(text)
            if helper["state"].startswith("unresolved:"):
                unresolved = unresolved or "component_stress_unresolved"
    # A component carries a mark only when its own helper is marked; «(не)хай», «б», «би»
    # and one-syllable forms are `none` and add no mark.
    polysyllabic = [helper for _, helper in parts if helper["state"] == "marked"]
    if unresolved:
        state = "unresolved:" + unresolved
        readings: list[dict[str, Any]] = []
    elif polysyllabic:
        state = "marked"
        readings = [
            {
                "reading": " ".join(stressed),
                "evidence": [
                    ev for _, helper in parts if helper["state"] == "marked" for ev in helper["readings"][0]["evidence"]
                ],
            }
        ]
    else:
        state, readings = "none", []
    return {
        "plain": written,
        "origin": "synthesized",
        "vesum_form_id": None,
        "rule": rule,
        "condition": None,
        "components": [text for text, _ in parts],
        "stress": {"state": state, "readings": readings},
    }


def _synth_cell(
    slot: str, label: str, obligation: str, parts: list[tuple[str, dict[str, Any]] | None], rule: str
) -> dict[str, Any]:
    if any(part is None for part in parts):
        return make_cell(slot, label, obligation, [], unresolved="constituent_form_unresolved")
    return make_cell(slot, label, obligation, [_compose([p for p in parts if p], rule)], origin="synthesized")


def conditional_particle(form: str) -> str:
    """Правопис § 117: «б» after a final vowel, «би» after a final consonant."""
    return "б" if form[-1].lower() in "аеєиіїоуюя" else "би"


def verb_column(
    forms: list[dict[str, Any]],
    aspect: str,
    stress: StressContext,
    aux: AuxForms,
    ulif_forms: list[dict[str, Any]],
    derivatives: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    """All v9 verb sections for one aspect of one lexeme."""
    clean, withheld = _index_verb(forms)

    def items(key: tuple[str, ...]) -> list[dict[str, Any]]:
        found = [form_item(form, stress) for form in clean.get(key) or []]
        if key[0] == "impr" or key[-1] in ("s:2", "p:2"):
            # The first and third person tie the two entries together; these slots do not.
            found = with_ulif_forms(found, stress, f"verb:{key[0]}:{key[1]}", withheld)
        return order_by_ulif(found, ulif_forms)

    def primary(key: tuple[str, ...]) -> tuple[str, dict[str, Any]] | None:
        found = items(key)
        return (found[0]["plain"], found[0]["stress"]) if found else None

    sections: dict[str, list[dict[str, Any]]] = {}
    sections["inf"] = [make_cell("inf", "інфінітив", "required", items(("inf",)))]
    if aspect == "imperf":
        sections["pres"] = [make_cell(f"pres:{key}", label, "required", items(("pres", key))) for key, label in PERSONS]
    else:
        sections["pres"] = [
            make_cell(f"pres:{key}", label, "required", [], absent="aspect_ineligible") for key, label in PERSONS
        ]
    empty = ulif_empty_persons(stress)
    nowhere = {
        key for key, _ in PERSONS if aspect == "imperf" and ("pres", key) in empty and not clean.get(("pres", key))
    }
    sections["past"] = [make_cell(f"past:{key}", label, "required", items(("past", key))) for key, label in PAST]
    pluperfect = []
    for key, label in PAST:
        main = primary(("past", key))
        aux_form = aux.form(("past", key))
        aux_part = (aux_form["form"], aux.stress.helper(aux_form["form"], aux_form["tags"])) if aux_form else None
        pluperfect.append(_synth_cell(f"pluperfect:{key}", label, "optional", [main, aux_part], RULE_PLUPERFECT))
    sections["pluperfect"] = pluperfect
    if aspect == "imperf":
        inf = primary(("inf",))
        analytic = []
        for key, label in PERSONS:
            if key in nowhere:
                # No source gives the verb this person: «я буду боліти» is not built either.
                analytic.append(
                    make_cell(f"futr_analytic:{key}", label, "optional", [], unresolved="not_in_ulif_or_vesum")
                )
                continue
            aux_form = aux.form(("futr", key))
            aux_part = (aux_form["form"], aux.stress.helper(aux_form["form"], aux_form["tags"])) if aux_form else None
            analytic.append(_synth_cell(f"futr_analytic:{key}", label, "required", [aux_part, inf], RULE_FUTR_ANALYTIC))
        sections["futr_analytic"] = analytic
        sections["futr_synthetic"] = [
            make_cell(
                f"futr_synthetic:{key}",
                label,
                "conditional_required",
                items(("futr", key)),
                unresolved="vesum_futr_synthetic_absent",
            )
            for key, label in PERSONS
        ]
    else:
        sections["futr_simple"] = [
            make_cell(f"futr_simple:{key}", label, "required", items(("futr", key))) for key, label in PERSONS
        ]
    conditional = []
    for key, label in PAST:
        main = primary(("past", key))
        part = (conditional_particle(main[0]), {"state": "none", "readings": []}) if main else None
        conditional.append(_synth_cell(f"conditional:{key}", label, "required", [main, part], RULE_CONDITIONAL))
    sections["conditional"] = conditional
    ulif_impr = [
        form
        for form in ulif_forms
        if isinstance(form, dict) and isinstance(form.get("tags"), list) and "impr" in form["tags"]
    ]
    impr_reason = "impr_ulif_only" if ulif_impr else "vesum_impr_absent"
    sections["impr_synthetic"] = [
        make_cell(f"impr_synthetic:{key}", label, "conditional_required", items(("impr", key)), unresolved=impr_reason)
        for key, label in IMPR
    ]
    analytical = []
    third = "pres" if aspect == "imperf" else "futr"
    for key, label in IMPR_3P:
        main = primary((third, key))
        analytical.append(
            _synth_cell(
                f"impr_analytical:{key}",
                label,
                "optional",
                [("(не)хай", {"state": "none", "readings": []}), main],
                RULE_IMPR_ANALYTICAL,
            )
        )
    sections["impr_analytical"] = analytical
    sections["adjp"] = [
        make_cell("adjp", "дієприкметник", "optional", [form_item(f, stress) for f in derivatives.get("adjp", [])])
    ]
    sections["advp"] = [
        make_cell("advp", "дієприслівник", "optional", [form_item(f, stress) for f in derivatives.get("advp", [])])
    ]
    sections["impers"] = [make_cell("impers", "безособова форма", "optional", items(("impers",)))]
    # A synthetic imperfective future is hidden, never `—`, when the analytic one is complete.
    if aspect == "imperf":
        analytic_ok = all(
            c["form_state"] == "synthesized" and c["stress_state"] == "marked" for c in sections["futr_analytic"]
        )
        for cell in sections["futr_synthetic"]:
            if cell["form_state"].startswith("unresolved:") and analytic_ok:
                cell["obligation"] = "optional"
    for section, tense in VERB_SECTION_BLOCKS.items():
        for cell in sections.get(section, []):
            note_unshown_ulif_forms(cell, stress, f"verb:{tense}:{cell['slot'].split(':', 1)[1]}", withheld)
            if (tense, cell["slot"].split(":", 1)[1]) in empty and not cell["form_state"].startswith("structurally"):
                open_ulif_gap(cell)
    return {"aspect": aspect, "sections": sections, "withheld": withheld}


def verb_derivatives(readers: Any, ulif_forms: list[dict[str, Any]]) -> tuple[dict[str, list], list[dict]]:
    """v9 §3.A items 7-8: ULIF adjp/advp joined to clean VESUM rows; `:bad` stays provenance-only."""
    out: dict[str, list[dict[str, Any]]] = {"adjp": [], "advp": []}
    withheld = []
    for ulif in ulif_forms:
        if not isinstance(ulif, dict) or not isinstance(ulif.get("tags"), list):
            continue
        kind = "adjp" if "adjp" in ulif["tags"] else "advp" if "advp" in ulif["tags"] else None
        if kind is None:
            continue
        pos = "adj" if kind == "adjp" else "advp"
        rows = [
            row
            for row in readers.forms_by_spelling(ulif["form"], pos)
            if row["form"] == row["lemma"] and (kind == "advp" or ":adjp:" in row["tags"])
        ]
        for row in rows:
            if not is_clean(row["tags"]):
                withheld.append(
                    {
                        "plain": row["form"],
                        "tags": row["tags"],
                        "vesum_form_id": row["id"],
                        "reason": "vesum_" + (nonstandard(row["tags"]) or "prop"),
                    }
                )
            elif all(item["form"] != row["form"] for item in out[kind]):
                out[kind].append({**row, "ulif": ulif})
                break
    return out, withheld


def conjugation_class(column: dict[str, Any], lemma: str) -> str | None:
    """Правопис § 115 п. 2 and п. 7 from the attested 1sg and 3pl personal endings."""
    key = "pres" if column["aspect"] == "imperf" else "futr_simple"
    cells = {cell["slot"]: cell for cell in column["sections"].get(key, [])}
    first = cells.get(f"{key}:s:1")
    third = cells.get(f"{key}:p:3")
    if lemma == "бути" or (first and first["forms"] and first["forms"][0]["plain"].removesuffix("ся").endswith("м")):
        return "окрема група"
    if not third or not third["forms"]:
        return None
    form = third["forms"][0]["plain"].removesuffix("ся")
    if form.endswith(("уть", "ють")):
        return "I дієвідміна"
    if form.endswith(("ать", "ять")):
        return "II дієвідміна"
    return None


# ====================================================================== nominals


def nominal_layout(tags: str, stored: str) -> tuple[str, str] | None:
    parts = tag_parts(tags)
    case = next((tag for tag in parts if tag.startswith("v_")), None)
    if case is None:
        return None
    if stored == "noun" and "pron" in parts:
        return case, "x"
    if stored in ("adj", "numr") and any(tag in parts for tag in ("m", "f", "n", "p")):
        return case, next(tag for tag in ("m", "f", "n", "p") if tag in parts)
    if "p" in parts:
        return case, "p"
    if stored == "numr":
        return case, "x"
    return case, "s"


def condition(form: dict[str, Any], siblings: list[dict[str, Any]]) -> str | None:
    parts = tag_parts(form["tags"])
    if "ranim" in parts:
        return "з назвами істот"
    if "rinanim" in parts:
        return "з назвами неістот"
    bare = [s for s in siblings if not s["form"].startswith("н")]
    if form["form"].startswith("н") and bare and "pers" in parts and "3" in parts:
        return "після прийменника"
    return None


def parse_ulif_paradigm_conditions(page: dict[str, Any] | None) -> dict[tuple[str, str], dict[str, Any]]:
    """Extract source-attested prepositional conditions from a ULIF paradigm table.

    Returns `{(case, col): {"loc_main": set[str], "loc_po": set[str], "prep_phrases": [(prep, stressed_phrase, bare_word)]}}`.
    Covers locative «на/у Льво́ві, по Льво́ву» / «на/у мо́рі, по мо́рю» and oblique pronoun pairs
    «себе́, до́ себе», «себе́, на се́бе», «мене́, до ме́не», «тебе́, до те́бе».
    A cell that the table prints empty is `{"empty": True}` (see `ulif_page_rows`), but not in a column without
    any form: whether the noun has a plural is for `noun_number` to say.
    """
    if not isinstance(page, dict):
        return {}
    rows = page.get("rows")
    if not isinstance(rows, list) or len(rows) < 2:
        return {}
    # Resolve column keys from 1-row («відмінок | однина | множина» or «відмінок | ») or 2-row
    # gender header («відмінок | однина | множина» + «чол. р. | жін. р. | сер. р.»).
    hdr0 = [str(c).replace("\xa0", " ").strip().casefold() for c in rows[0]]
    col_keys: list[str] = []
    data_start = 1
    if (
        len(rows) >= 3
        and isinstance(rows[1], list)
        and any(str(c).replace("\xa0", " ").strip().casefold() in ("чол. р.", "жін. р.", "сер. р.") for c in rows[1])
    ):
        genders = [str(c).replace("\xa0", " ").strip().casefold() for c in rows[1]]
        col_keys = [ULIF_COL_MAP.get(g, "x") for g in genders]
        if "множина" in hdr0:
            col_keys.append("p")
        data_start = 2
    else:
        col_keys = [ULIF_COL_MAP.get(h, "x") for h in hdr0[1:]]

    printed = ulif_page_rows(page)
    live = set()
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for number, row in enumerate(rows[data_start:], start=data_start):
        if not isinstance(row, list) or len(row) < 2:
            continue
        case_code = ULIF_CASE_MAP.get(str(row[0]).replace("\xa0", " ").strip().casefold())
        if case_code is None:
            continue
        for idx, raw_cell in enumerate(row[1:]):
            col = col_keys[idx] if idx < len(col_keys) else "x"
            cell_txt = str(raw_cell).replace("\xa0", " ").strip()
            if not cell_txt:
                if number < len(printed) and idx + 1 < len(printed[number]):
                    out[(case_code, col)] = {"empty": True}
                continue
            if VOWELS & set(cell_txt):  # not the «</» that a cut inside a tag leaves
                live.add(col)
            parts = [p.strip() for p in cell_txt.split(",") if p.strip()]
            loc_main: set[str] = set()
            loc_po: set[str] = set()
            prep_phrases: list[tuple[str, str, str]] = []
            bare_readings: list[str] = []
            if case_code == "v_mis":
                active_group = "main"
                for piece in parts:
                    cleaned = piece.rstrip("*")
                    if cleaned.startswith(("на/у ", "на/в ", "у ", "в ", "на ")):
                        active_group = "main"
                        word_part = cleaned.split(" ", 1)[1].strip()
                    elif cleaned.startswith("по "):
                        active_group = "po"
                        word_part = cleaned.split(" ", 1)[1].strip()
                    else:
                        word_part = cleaned
                    bare_w = plain(word_part).lower()
                    if not bare_w or " " in bare_w:
                        continue
                    if active_group == "po":
                        loc_po.add(bare_w)
                    else:
                        loc_main.add(bare_w)
            else:
                for piece in parts:
                    cleaned = piece.rstrip("*").strip()
                    m = re.match(r"^(до́?|на|у|в|від|од|при|по)\s+([А-Яа-яЄєІіЇїҐґ'’ʼ\u0301-]+)$", cleaned)
                    if m:
                        prep_phrases.append((m.group(1), cleaned, plain(m.group(2)).lower()))
                    elif " " not in cleaned:
                        bare_readings.append(cleaned)
            if loc_po or prep_phrases:
                out[(case_code, col)] = {
                    "loc_main": loc_main,
                    "loc_po": loc_po,
                    "prep_phrases": prep_phrases,
                    "bare_readings": bare_readings,
                }
    return {key: info for key, info in out.items() if key[1] in live}


def _apply_source_conditions_and_norms(
    lemma: str,
    teaching: str,
    column: str,
    case: str,
    items: list[dict[str, Any]],
    cond_info: dict[str, Any] | None,
    stress: StressContext,
) -> list[dict[str, Any]]:
    """Apply ULIF prepositional conditions and narrow documented Правопис 2019 §§ 109, 111 resolutions."""
    # 1. Правопис 2019 § 111 vs УЛІФ on neuter locative of цей / оцей (цьо́му / оцьо́му).
    if teaching == "pron" and column == "n" and case == "v_mis":
        for item in items:
            expected = DEM_NEUT_LOC_NORM.get((lemma.lower(), item["plain"].lower()))
            if not expected:
                continue
            current_readings = [r["reading"] for r in (item["stress"].get("readings") or [])]
            if current_readings and current_readings != [expected]:
                ulif_ev = [ev for r in (item["stress"].get("readings") or []) for ev in (r.get("evidence") or [])]
                item["stress"] = {
                    "state": "marked",
                    "readings": [{"reading": expected, "evidence": [RULE_DEM_NEUT_LOC]}],
                    "source_disagreement": {
                        "norm": RULE_DEM_NEUT_LOC,
                        "norm_reading": expected,
                        "ulif_readings": current_readings,
                        "ulif_evidence": ulif_ev,
                        "note": (
                            f"Правопис 2019 § 111 і шкільна граматика (6 кл. Авраменко § 102) "
                            f"подають «{expected}» для чоловічого й середнього роду; "
                            f"УМІФ у середньому роді подає «{' / '.join(current_readings)}»."
                        ),
                    },
                }

    if not cond_info:
        return items

    # 2. Locative «на/у X, по Y» conditions (Львів: у Льво́ві / по Льво́ву; море: у мо́рі / по мо́рю, etc.).
    loc_po: set[str] = cond_info.get("loc_po") or set()
    loc_main: set[str] = cond_info.get("loc_main") or set()
    if case == "v_mis" and loc_po:
        for item in items:
            low = item["plain"].lower()
            if low in loc_po and low not in loc_main:
                item["condition"] = "з прийменником «по»"
            elif low in loc_main and low not in loc_po:
                item["condition"] = "з прийменниками «у», «на»"

    # 3. Oblique pronoun prepositional variants («себе́, до се́бе», «себе́, на се́бе», «мене́, до ме́не»).
    prep_phrases: list[tuple[str, str, str]] = cond_info.get("prep_phrases") or []
    bare_readings: list[str] = cond_info.get("bare_readings") or []
    if prep_phrases and items:
        out: list[dict[str, Any]] = []
        for item in items:
            low = item["plain"].lower()
            matching_preps = [p for p in prep_phrases if p[2] == low]
            if not matching_preps:
                out.append(item)
                continue
            # Keep only the unconditioned bare stress reading(s) on the base item (e.g. себе́),
            # not the prepositional stress variant (се́бе) which belongs on «на се́бе».
            bare_norm = {r.lower() for r in bare_readings if plain(r).lower() == low}
            if bare_norm and item["stress"]["state"] == "marked":
                filtered = [r for r in item["stress"]["readings"] if r["reading"].lower() in bare_norm]
                if filtered:
                    item["stress"] = {"state": "marked", "readings": filtered}
            out.append(item)
            for prep_raw, ulif_phrase, _bare_word in matching_preps:
                prep_plain = plain(prep_raw).lower()
                plain_phrase = plain(ulif_phrase)
                # Look up any exact ULIF form row id for attribution.
                ulif_evs: list[str] = []
                binding = getattr(stress, "binding", None)
                if isinstance(binding, dict) and binding.get("state") == "bound" and hasattr(stress, "_load_entries"):
                    for _, entry_rows in stress._load_entries():
                        for row in entry_rows:
                            if (
                                str(row.get("form") or "").lower() in (plain_phrase.lower(), low)
                                and case in (row.get("tags") or [])
                                and (
                                    str(row.get("stressed") or "").lower() == ulif_phrase.lower()
                                    or (
                                        " " in ulif_phrase
                                        and str(row.get("stressed") or "").lower()
                                        == ulif_phrase.split(" ", 1)[1].lower()
                                    )
                                )
                            ):
                                ev = f"ulif_forms:{row['id']}"
                                if ev not in ulif_evs:
                                    ulif_evs.append(ev)
                if lemma.lower() == "себе" and case == "v_rod" and prep_plain == "до":
                    # Правопис 2019 § 109 (с. 141) prints «до се́бе» (corroborated by 6 кл. Авраменко § 102);
                    # УЛІФ prints «до́ себе». Resolve to Правопис § 109 and preserve exact ULIF attribution.
                    resolved_reading = "до се́бе"
                    stress_payload: dict[str, Any] = {
                        "state": "marked",
                        "readings": [{"reading": resolved_reading, "evidence": [RULE_REFL_PREP]}],
                        "source_disagreement": {
                            "norm": RULE_REFL_PREP,
                            "norm_reading": resolved_reading,
                            "ulif_readings": [ulif_phrase],
                            "ulif_evidence": ulif_evs,
                            "note": (
                                "Правопис 2019 § 109 (с. 141) і шкільна граматика (6 кл. Авраменко § 102) "
                                f"подають «{resolved_reading}»; УМІФ подає «{ulif_phrase}»."
                            ),
                        },
                    }
                    rule_id = RULE_REFL_PREP
                else:
                    evidence = list(ulif_evs)
                    if lemma.lower() == "себе" and case == "v_zna" and prep_plain == "на":
                        evidence.append(RULE_REFL_PREP)
                        rule_id = RULE_REFL_PREP
                    else:
                        rule_id = "ulif_prepositional_variant"
                    if not evidence:
                        evidence = ["ulif_paradigm"]
                    stress_payload = {
                        "state": "marked",
                        "readings": [{"reading": ulif_phrase, "evidence": evidence}],
                    }
                out.append(
                    {
                        "plain": plain_phrase,
                        "origin": "synthesized",
                        "vesum_form_id": None,
                        "rule": rule_id,
                        "tags": item["tags"],
                        "condition": "з прийменником",
                        "components": plain_phrase.split(),
                        "stress": stress_payload,
                    }
                )
        return out
    return items


def nominal_table(
    forms: list[dict[str, Any]],
    stored: str,
    teaching: str,
    stress: StressContext,
    *,
    ulif_page: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cells: dict[tuple[str, str], list[dict[str, Any]]] = {}
    withheld = []
    for form in forms:
        key = nominal_layout(form["tags"], stored)
        if key is None:
            continue
        reason = nonstandard(form["tags"])
        if reason:
            withheld.append(
                {"plain": form["form"], "tags": form["tags"], "vesum_form_id": form["id"], "reason": "vesum_" + reason}
            )
            continue
        bucket = cells.setdefault(key, [])
        if all(item["form"] != form["form"] or item["tags"] != form["tags"] for item in bucket):
            bucket.append(form)
    if stored == "numr" and not any(column in ("m", "f", "n") for _, column in cells):
        # A cardinal such as п'ять has no gender or number columns: one column of forms.
        cells = {(case, "x"): forms_ for (case, _), forms_ in cells.items()}
    columns = [key for key in ("s", "m", "f", "n", "p", "x") if any(column == key for _, column in cells)]
    # Only nouns have genuine Ukrainian vocative forms; adjectives, ordinals, and pronouns do not.
    cases_for_pos = CASES if teaching == "noun" else tuple(c for c in CASES if c[0] != "v_kly")
    ulif_conds = parse_ulif_paradigm_conditions(ulif_page)
    same_entry = teaching == "adj" or (teaching == "noun" and same_noun(getattr(stress, "binding", {}), forms))
    table: dict[str, list[dict[str, Any]]] = {}
    for column in columns:
        rows = []
        for case, label in cases_for_pos:
            raw = cells.get((case, column)) or []
            items: list[dict[str, Any]] = []
            for form in raw:
                if any(item["plain"] == form["form"] and item["condition"] == condition(form, raw) for item in items):
                    continue
                items.append(form_item(form, stress, condition=condition(form, raw)))
            lemma_key = str(getattr(stress, "lemma", None) or (forms[0].get("lemma") if forms else "") or "")
            cond_info = ulif_conds.get((case, column)) or (ulif_conds.get((case, "x")) if len(columns) == 1 else None)
            items = _apply_source_conditions_and_norms(lemma_key, teaching, column, case, items, cond_info, stress)
            obligation = "optional" if case == "v_kly" else "required"
            absent = (
                "pronoun_no_nominative"
                # Only a pronoun with no nominative at all (себе) lacks both v_naz and
                # v_kly by proof; a missing vocative beside a nominative is an omission.
                if (
                    teaching == "pron"
                    and case in ("v_naz", "v_kly")
                    and not raw
                    and not cells.get(("v_naz", column))
                    and any(cells.get((c, column)) for c, _ in CASES[1:6])
                )
                else None
            )
            # Nominative and genitive of the first column tie the two entries together: never relaxed.
            tied = column == columns[0] and case in ("v_naz", "v_rod")
            free = obligation == "required" and not tied and same_entry
            if free:
                items = with_ulif_forms(items, stress, raw[0]["tags"] if raw else "", withheld)
            cell = make_cell(
                f"{column}:{case}",
                label,
                obligation,
                items,
                absent=absent,
                unresolved="required_form_missing" if obligation == "required" else "omitted",
            )
            if free and items and (cond_info or {}).get("empty"):
                open_ulif_gap(cell)
            # ULIF prints an empty article for «ніхто»: «нікім» stays unstressed beside «ніко́му», which has a source.
            states = {item["stress"]["state"] for item in items}
            if teaching == "pron" and not tied and states == {"marked", "unresolved:ulif_entry_unparsed"}:
                open_ulif_gap(cell)
            if raw and same_entry:
                note_unshown_ulif_forms(cell, stress, raw[0]["tags"], withheld)
            rows.append(cell)
        table[column] = rows
    return {
        "columns": [{"key": key, "label": NOMINAL_COLUMNS[key]} for key in columns],
        "cells": table,
        "withheld": withheld,
    }


def same_noun(binding: dict[str, Any], forms: list[dict[str, Any]]) -> bool:
    """The bound ULIF label is a noun of the gender and animacy of the VESUM entry.

    «Бик» the animal and «бик» the pier differ only in the accusative; «кохана» is bound to an adjective.
    """
    from .compiler import label_facts

    facts = label_facts(str(binding.get("label") or ""))  # an adjective's label prints no gender
    parts = {part for form in forms for part in tag_parts(form["tags"])}
    return facts["gender"] in parts and facts["anim"] == ("anim" in parts)


def ulif_plural_cells(readers: Any, binding: dict[str, Any], forms: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The plural column of the bound ULIF noun entry, for a VESUM entry without plural forms («лютий», the month).

    Empty when it is another noun, when the bound entries differ, when VESUM marks one of the forms (rare,
    archaic, bad), or when our copy may be cut off: a case is missing, or the last one, the vocative, is not
    the nominative again as in every Ukrainian plural.
    """
    if readers is None or binding.get("state") != "bound" or not same_noun(binding, forms):
        return []
    columns = [
        [row for row in readers.ulif_forms(entry) if isinstance(row.get("tags"), list) and "p" in row["tags"]]
        for entry in binding.get("ulif_entry_ids") or [binding["ulif_entry_id"]]
    ]
    if len({tuple((row["stressed"], *row["tags"]) for row in rows) for rows in columns}) != 1:
        return []
    printed = {case: {row["form"].lower() for row in columns[0] if case in row["tags"]} for case, _ in CASES}
    marked = {form["form"].lower() for form in forms if "p" in tag_parts(form["tags"]) and nonstandard(form["tags"])}
    if not all(printed.values()) or printed["v_kly"] != printed["v_naz"] or marked & set().union(*printed.values()):
        return []
    return [
        make_cell(
            f"p:{case}",
            label,
            "optional" if case == "v_kly" else "required",
            [ulif_form_item(row) for row in columns[0] if case in row["tags"]],
        )
        for case, label in CASES
    ]


PHRASE_TOKEN_RE = re.compile(r"([А-Яа-яЄєІіЇїҐґ'’ʼ-]+)")


def _disambiguate_phrase_adjective(
    readers: Any,
    phrase: str,
    part: str,
    next_word: str | None,
    rows: list[dict[str, Any]],
    by_reading: dict[str, list[str]],
) -> tuple[str, list[str]] | None:
    """Resolve an adjective-vs-non-adjective homograph in an attested `[adj, noun]` phrase (e.g. добрий день/вечір).

    Requires:
      1. Exact phrase evidence in an allowlisted dictionary (`dic.lookup_phrase_sense`),
      2. Exactly one adjective reading among `rows` (vs non-adjective competitors like verb «добри́ти»),
      3. The following word is a noun agreeing in gender/number/case (or unique noun in ULIF).
    Never guesses without exact phrase evidence.
    """
    if not next_word:
        return None
    phrase_hit = dic.lookup_phrase_sense(readers, phrase)
    if phrase_hit is None:
        return None
    adj_rows = [r for r in rows if str(r.get("label") or "").startswith("прикметник")]
    non_adj_rows = [r for r in rows if not str(r.get("label") or "").startswith("прикметник")]
    if not adj_rows or not non_adj_rows:
        return None
    adj_readings: dict[str, list[str]] = {}
    for row in adj_rows:
        ev = f"ulif_forms:{row['id']}"
        for reading in split_stress_readings(str(row["stressed"]).lower()):
            bucket = adj_readings.setdefault(reading, [])
            if ev not in bucket:
                bucket.append(ev)
    if len(adj_readings) != 1:
        return None
    # Verify the following word is a noun (via ULIF or VESUM) agreeing with the adjective.
    next_low = next_word.replace("’", "'").replace("ʼ", "'").lower()
    next_is_noun = False
    if hasattr(readers, "analyses"):
        part_low = part.replace("’", "'").replace("ʼ", "'").lower()
        adj_feats = {
            (
                next((g for g in ("m", "f", "n", "p") if g in tag_parts(a["tags"])), None),
                next(
                    (c for c in ("v_naz", "v_rod", "v_dav", "v_zna", "v_oru", "v_mis") if c in tag_parts(a["tags"])),
                    None,
                ),
            )
            for a in readers.analyses(part_low)
            if a.get("pos") == "adj" and is_clean(a.get("tags") or "")
        }
        noun_feats = {
            (
                next((g for g in ("m", "f", "n", "p") if g in tag_parts(a["tags"])), None),
                next(
                    (c for c in ("v_naz", "v_rod", "v_dav", "v_zna", "v_oru", "v_mis") if c in tag_parts(a["tags"])),
                    None,
                ),
            )
            for a in readers.analyses(next_low)
            if a.get("pos") == "noun" and is_clean(a.get("tags") or "")
        }
        next_is_noun = bool(adj_feats & noun_feats)
    elif hasattr(readers, "ulif_stressed_forms"):
        next_rows = readers.ulif_stressed_forms(next_low, allow_capitalized_head=False)
        next_is_noun = bool(next_rows) and all(str(r.get("label") or "").startswith("іменник") for r in next_rows)
    if not next_is_noun:
        return None
    only_reading, evs = next(iter(adj_readings.items()))
    # If the exact dictionary phrase head itself prints a stressed form for this word, it must agree.
    head_text = str(phrase_hit.get("head_text") or "")
    for raw_tok in dic.STRESSED_TOKEN.findall(head_text):
        if (
            ACUTE in raw_tok
            and plain(raw_tok).replace("’", "'").replace("ʼ", "'").lower() == part.lower()
            and raw_tok.replace("’", "'").replace("ʼ", "'").lower() != only_reading
        ):
            return None
    phrase_ev = (
        f"{dic.SOURCE_NAMES.get(phrase_hit['source'], phrase_hit['source'])}_phrase:{phrase_hit['head_locator']}"
    )
    return only_reading, [*evs, phrase_ev]


def resolve_phrase_stress(readers: Any, phrase: str) -> dict[str, Any]:
    """Resolve verified stress for a phrase: exact ULIF headword first, then unique ULIF component forms.

    Monosyllabic words (excluding all-caps initialisms like США) do not need marks. Ambiguous or
    unattested multisyllabic components stay unmarked and are recorded in `unresolved_components`
    unless exact allowlisted phrase evidence disambiguates an adjective-vs-non-adjective homograph.
    """
    norm_phrase = phrase.replace("’", "'").replace("ʼ", "'").lower()
    if hasattr(readers, "ulif_entries"):
        exact_entries = [
            e
            for e in readers.ulif_entries(norm_phrase)
            if e.get("status") == "ok"
            and ACUTE in (e.get("headword") or "")
            and plain(str(e["headword"])).replace("’", "'").replace("ʼ", "'").lower() == norm_phrase
        ]
        if exact_entries:
            by_head: dict[str, list[str]] = {}
            for entry in exact_entries:
                head = str(entry["headword"]).lower()
                by_head.setdefault(head, []).append(f"ulif_dictua_entries:{entry['id']}")
            readings = [{"reading": transfer_marks(head, phrase), "evidence": evs} for head, evs in by_head.items()]
            return {
                "state": "marked",
                "mode": "exact_ulif_phrase",
                "readings": readings,
                "unresolved_components": [],
            }

    parts = PHRASE_TOKEN_RE.split(phrase)
    if not hasattr(readers, "ulif_stressed_forms"):
        has_multi = any(syllables(parts[i]) > 1 or is_initialism(parts[i]) for i in range(1, len(parts), 2))
        if not has_multi:
            return {"state": "none", "readings": [], "unresolved_components": []}
        return {
            "state": "unresolved:no_dictionary_reading",
            "mode": "components",
            "display_reading": phrase,
            "readings": [],
            "evidence": [],
            "unresolved_components": [
                {
                    "token": parts[i],
                    "reason": "abbreviation_stress_unmarked" if is_initialism(parts[i]) else "no_dictionary_reading",
                    "readings": [],
                    "evidence": [],
                }
                for i in range(1, len(parts), 2)
                if syllables(parts[i]) > 1 or is_initialism(parts[i])
            ],
        }

    rendered: list[str] = []
    component_evidence: list[str] = []
    unresolved: list[dict[str, Any]] = []
    multisyllabic = 0
    marked_count = 0
    for idx, part in enumerate(parts):
        if idx % 2 == 0 or (syllables(part) <= 1 and not is_initialism(part)):
            rendered.append(part)
            continue
        multisyllabic += 1
        norm_cased = part.replace("’", "'").replace("ʼ", "'")
        low = norm_cased.lower()
        rows = readers.ulif_stressed_forms(low, allow_capitalized_head=False)
        if not rows and part[:1].isupper():
            rows = readers.ulif_stressed_forms(norm_cased, allow_capitalized_head=True)
        by_reading: dict[str, list[str]] = {}
        for row in rows:
            ev = f"ulif_forms:{row['id']}"
            for reading in split_stress_readings(str(row["stressed"]).lower()):
                bucket = by_reading.setdefault(reading, [])
                if ev not in bucket:
                    bucket.append(ev)
        if len(by_reading) > 1:
            next_word = parts[idx + 2] if idx + 2 < len(parts) else None
            resolved_adj = _disambiguate_phrase_adjective(readers, phrase, part, next_word, rows, by_reading)
            if resolved_adj is not None:
                only_reading, evs = resolved_adj
                rendered.append(transfer_marks(only_reading, part))
                marked_count += 1
                for ev in evs:
                    if ev not in component_evidence:
                        component_evidence.append(ev)
                continue
        if len(by_reading) == 1:
            only_reading, evs = next(iter(by_reading.items()))
            rendered.append(transfer_marks(only_reading, part))
            marked_count += 1
            for ev in evs:
                if ev not in component_evidence:
                    component_evidence.append(ev)
        elif len(by_reading) > 1:
            rendered.append(part)
            all_evs: list[str] = []
            for evs in by_reading.values():
                for ev in evs:
                    if ev not in all_evs:
                        all_evs.append(ev)
            unresolved.append(
                {
                    "token": part,
                    "reason": "ambiguous_homograph",
                    "readings": [transfer_marks(r, part) for r in by_reading],
                    "evidence": all_evs,
                }
            )
        else:
            rendered.append(part)
            unresolved.append(
                {
                    "token": part,
                    "reason": "abbreviation_stress_unmarked" if is_initialism(part) else "no_dictionary_reading",
                    "readings": [],
                    "evidence": [],
                }
            )

    if multisyllabic == 0:
        return {"state": "none", "readings": [], "unresolved_components": []}
    display = "".join(rendered)
    if not unresolved:
        return {
            "state": "marked",
            "mode": "components",
            "readings": [{"reading": display, "evidence": component_evidence}],
            "unresolved_components": [],
        }
    if marked_count > 0:
        return {
            "state": "partial",
            "mode": "components",
            "display_reading": display,
            "readings": [],
            "evidence": component_evidence,
            "unresolved_components": unresolved,
        }
    return {
        "state": "unresolved:component_stress_unresolved",
        "mode": "components",
        "display_reading": phrase,
        "readings": [],
        "evidence": [],
        "unresolved_components": unresolved,
    }
