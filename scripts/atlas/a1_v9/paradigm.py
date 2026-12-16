"""v9 §3: per-slot obligation, form and stress states for verbs and nominals.

Every cell carries an `obligation` (`required`, `conditional_required`, `optional`), a
`form_state` and a `stress_state`. A store omission never becomes `—`; only a proven
structural absence (`structurally_absent:<reason>`) prints `—`. Synthesized cells carry
`origin: synthesized`, a Правопис rule id and no VESUM form id; their stress is `marked`
only when every polysyllabic component is marked.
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
BLOCKING = {
    # (obligation, failure) -> blocker code; v9 §3.B matrix.
    ("required", "form"): "required_form_unresolved",
    ("required", "stress"): "required_stress_unresolved",
    ("conditional_required", "stress"): "attested_slot_stress_unresolved",
}


def tag_parts(tags: str) -> list[str]:
    return tags.split(":")


def is_clean(tags: str) -> bool:
    return not (set(tag_parts(tags)) & (NONSTD | PROP))


def nonstandard(tags: str) -> str | None:
    found = sorted(set(tag_parts(tags)) & NONSTD)
    return found[0] if found else None


def syllables(word: str) -> int:
    return sum(1 for char in word if char in VOWELS)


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

    @staticmethod
    def _filter_rows(
        rows: list[dict[str, Any]], form: str, tags: str | None, *, stressed_only: bool = True
    ) -> list[dict[str, Any]]:
        parts = set(tag_parts(tags or ""))
        if parts & {"m", "f", "n"}:
            parts.add("s")  # VESUM past and adjective genders imply the singular ULIF prints
        if "numr" in parts and "p" in parts and not (parts & {"m", "f", "n"}):
            # Plural-only numerals («два» → «двома») print identical oblique forms per gender in ULIF.
            parts |= {"m", "f", "n"}
        # A ULIF row fits when every slot tag it prints is in the VESUM analysis.
        target = form.lower()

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
                    row["form"].lower() == target
                    and (ACUTE in (stressed or "") or not stressed_only)
                    and all(tag in allowed for tag in row_tags if tag in SLOT_TAGS)
                ):
                    out.append(row)
            return out

        matched = _match(parts)
        if not matched and "noun" in parts and "inanim" in parts and "v_zna" in parts:
            # Inanimate accusative is syncretic with nominative; recovers nouns ULIF tags animate («круасан»).
            matched = _match((parts - {"v_zna"}) | {"v_naz"})
        matched.sort(key=lambda row: (row.get("variant") or 1, row["id"]))
        return matched

    def _slot_rows(self, form: str, tags: str | None, *, stressed_only: bool = True) -> list[dict[str, Any]]:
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
        if syllables(form) <= 1:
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
            state = self.binding.get("state") or "unresolved:ulif_entry_missing"
            reason = "ulif_slot_omitted" if state == "bound" else state.removeprefix("unresolved:")
        return {"state": "unresolved:" + reason, "readings": []}


def ulif_row_stress(form: str, ulif: dict[str, Any]) -> dict[str, Any]:
    """Stress printed on the joined ULIF row itself (verb derivatives, v9 §3.A items 7-8)."""
    if syllables(form) <= 1:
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
        return order_by_ulif([form_item(form, stress) for form in clean.get(key) or []], ulif_forms)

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
        if "p" in parts and not any(g in parts for g in ("m", "f", "n")):
            return case, "x"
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


def nominal_table(forms: list[dict[str, Any]], stored: str, teaching: str, stress: StressContext) -> dict[str, Any]:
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
    table: dict[str, list[dict[str, Any]]] = {}
    for column in columns:
        rows = []
        for case, label in CASES:
            raw = cells.get((case, column)) or []
            items: list[dict[str, Any]] = []
            for form in raw:
                if any(item["plain"] == form["form"] and item["condition"] == condition(form, raw) for item in items):
                    continue
                items.append(form_item(form, stress, condition=condition(form, raw)))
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
            rows.append(
                make_cell(
                    f"{column}:{case}",
                    label,
                    obligation,
                    items,
                    absent=absent,
                    unresolved="required_form_missing" if obligation == "required" else "omitted",
                )
            )
        table[column] = rows
    return {
        "columns": [{"key": key, "label": NOMINAL_COLUMNS[key]} for key in columns],
        "cells": table,
        "withheld": withheld,
    }


PHRASE_TOKEN_RE = re.compile(r"([А-Яа-яЄєІіЇїҐґ'’ʼ-]+)")


def resolve_phrase_stress(readers: Any, phrase: str) -> dict[str, Any]:
    """Resolve verified stress for a phrase: exact ULIF headword first, then unique ULIF component forms.

    Monosyllabic words do not need marks. Ambiguous or unattested multisyllabic components stay
    unmarked and are recorded in `unresolved_components` so card checks flag the phrase for reading.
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
        has_multi = any(syllables(parts[i]) > 1 for i in range(1, len(parts), 2))
        if not has_multi:
            return {"state": "none", "readings": [], "unresolved_components": []}
        return {
            "state": "unresolved:no_dictionary_reading",
            "mode": "components",
            "display_reading": phrase,
            "readings": [],
            "evidence": [],
            "unresolved_components": [
                {"token": parts[i], "reason": "no_dictionary_reading", "readings": [], "evidence": []}
                for i in range(1, len(parts), 2)
                if syllables(parts[i]) > 1
            ],
        }

    rendered: list[str] = []
    component_evidence: list[str] = []
    unresolved: list[dict[str, Any]] = []
    multisyllabic = 0
    marked_count = 0
    for idx, part in enumerate(parts):
        if idx % 2 == 0 or syllables(part) <= 1:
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
                    "reason": "no_dictionary_reading",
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
