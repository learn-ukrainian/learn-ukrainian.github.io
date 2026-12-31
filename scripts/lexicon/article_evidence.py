"""Public evidence boundary for the legacy Word Atlas manifest (#15208).

The release imports frozen manifest bytes without running enrichment. Version 2
merged correction hints into synonym lists and overwrote source names. The
registry records the compared source family, prior members still present in
both releases, and independently reviewed directed additions. For the frozen
Ukrajinet cohort, verify_synonym_pairs --article-senses supersedes this rule:
each retained pair needs its own sense and both grammatical readings. Elsewhere prior membership
only preserves unchanged data. It cannot create a new edge. ULIF locators are
entry id and synonym group. Review locators identify the reference sense
checked during review, not a verbatim list of synonyms. Attestations record
the ULIF and VESUM ids and the manifest part of speech. Unresolved rows
have conflicting senses or parts of speech. They cannot establish either
a calque or a standard reading.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any

from scripts.lexicon.source_attribution import SUM20_ACADEMIC_LABEL, ULIF_DICTUA_LABEL, ULIF_DICTUA_URL

_REGISTRY = Path(__file__).resolve().parents[2] / "registry/lexicon/article-relation-evidence.json"
_SENSES = _REGISTRY.with_name("article-synonym-senses.json")


def check_synonym_cohort(rows: Mapping[str, object]) -> None:
    """The published cohort survives source renames and complete withdrawals."""
    digest = hashlib.sha256("".join(f"{slug}\n" for slug in sorted(rows)).encode()).hexdigest()
    if digest != "a93e048c41715e15f78938b48c48fd26cd39178c2384221ff36c6dee924defb7":
        raise ValueError("Incomplete or changed published Atlas synonym cohort")


@cache
def _synonym_senses() -> dict[str, list[dict[str, Any]]]:
    rows: dict[str, list[dict[str, Any]]] = json.loads(_SENSES.read_text(encoding="utf-8"))
    if not isinstance(rows, dict) or not all(
        isinstance(group, list) and all(isinstance(row, dict) for row in group) for group in rows.values()
    ):
        raise ValueError("Invalid Atlas synonym registry")
    check_synonym_cohort(rows)
    return rows


def has_synonym_review(entry: dict[str, Any]) -> bool:
    return entry.get("url_slug") in _synonym_senses()


def scoped_synonyms(entry: dict[str, Any], *sections: Any) -> dict[str, Any] | None:
    """Rebuild both reader paths from directed evidence. Never reuse an inherited gloss."""
    candidates = {_key(item) for section in sections if section for item in section.get("items", [])}
    groups: list[dict[str, Any]] = []
    items: list[str] = []
    sources: list[str] = []
    urls: list[str] = []
    for proof in _synonym_senses()[entry["url_slug"]]:
        term = proof["term"]
        if (term not in candidates or proof["head"] != _key(entry["lemma"]) or proof["pos"] != entry.get("pos")
                or not proof["sense"].strip() or len(proof["vesum"]) != 2 or not all(proof["vesum"])
                or len(proof["entries"]) != 2 or not all(proof["entries"])):
            continue
        source, key, number = proof["ref"].split(":")
        if source == "ulif" and key == "section" and proof["group"]:
            label, url = "Словники України", ULIF_DICTUA_URL
        elif source == "sum20":
            label, url = f"СУМ-20, {number}", f"https://sum20ua.com/?wordid={key}"
        elif source == "sum20-mirror":
            label, url = "СУМ-20 (копія slovnyk.me)", f"https://slovnyk.me/dict/newsum/{key}"
        elif source == "vts":
            label, url = "ВТС", f"https://slovnyk.me/dict/vts/{key}"
        else:
            raise ValueError("Unknown Atlas synonym authority")
        groups.append({
            "id": len(groups) + 1,
            "gloss": {"text": f"{proof['sense']} · {label}"},
            "members": [{"lemma": term, "stressed": term}],
            "evidence": proof["ref"],
        })
        items.append(term)
        sources.append(label)
        urls.append(url)
    if not groups:
        return None
    return {"items": list(dict.fromkeys(items)), "synsets": groups,
            "source": " + ".join(dict.fromkeys(sources)), "source_urls": list(dict.fromkeys(urls))}


@cache
def _evidence() -> dict[str, Any]:
    evidence: dict[str, Any] = json.loads(_REGISTRY.read_text(encoding="utf-8"))
    return evidence


def _key(word: str) -> str:
    return word.casefold().replace("́", "").replace("’", "'")


def _synonyms(section: dict[str, Any], row: dict[str, Any]) -> dict[str, Any] | None:
    source = section.get("source") or ""
    if source.split(":")[0].split(" + ")[0] != row["source"]:
        return section
    verified = {term for term, ref in row["verified"].items() if ref}
    allowed = set(row["prior"]) | verified
    items = [item for item in section["items"] if _key(item) in allowed]
    for term in row.get("restore", []):
        if term not in verified:
            raise ValueError("Atlas restoration lacks direct relation evidence")
        if term not in items:
            items.append(term)
    if not items:
        return None
    result = {**section, "items": items}
    if "synsets" in section:
        # The renderer prefers sense groups to flat items.
        groups = []
        for group in section["synsets"]:
            members = [m for m in group["members"] if _key(m["lemma"]) in allowed]
            if members:
                groups.append({**group, "members": members})
        result["synsets"] = groups
    # Retain citations for surviving items, never the pointer for a removed one.
    if items != section["items"]:
        result["source"] = " + ".join(
            clause
            for clause in source.split(" + ")
            if " → " not in clause or _key(clause.split(" → ")[-1].removesuffix(" (reciprocal)")) in allowed
        )
    if row.get("restore"):
        # Credit only the restored member. Its peers retain their sources.
        clauses = result["source"].split(" + ")
        clauses.extend(f"{ULIF_DICTUA_LABEL} → {term}" for term in row["restore"])
        result["source"] = " + ".join(dict.fromkeys(clauses))
        result["source_urls"] = list(dict.fromkeys([*section.get("source_urls", []), ULIF_DICTUA_URL]))
    return result


def _restore_readings(entry: dict[str, Any]) -> None:
    # #7916 replaced both senses, the bilingual row and a genuine quotation in
    # the asset itself. Bind narrowly to that legacy editorial substitution.
    block = entry["enrichment"]
    entry["gloss"] = "Enlightenment thinker; educator, enlightener"
    block["meaning"] = {
        "source": SUM20_ACADEMIC_LABEL,
        "mirror_source_url": "https://slovnyk.me/dict/newsum/просвітитель",
        "definitions": [
            "іст. Прихильник просвітительства (у 1 знач.).",
            "Пропагандист прогресивних ідей, знань, культури і т. ін.",
        ],
    }
    # Published atlas-v1-90605067cb27589f, verified against literary_fts
    # ukrlib-khvylovy 5d735322_c0004. The year field is not a work date.
    block["translation"] = {
        "source": "dmklinger",
        "pos": "noun",
        "en": ["Synonym of просві́тник", "(historical) Enlightenment thinker", "educator, enlightener, illuminator"],
    }
    if (block.get("literary_attestation") or {}).get("source") == "Культура слова":
        block["literary_attestation"] = {
            "source": "literary_fts",
            "source_label": "Микола Хвильовий · Україна чи Малоросія?",
            "chunk_id": "5d735322_c0004",
            "text": 'Перед нами зараз лежать народницькі памфлети Вольтера, але чи пам\'ятає наш друг, як висловлювався колись і десь — забули — про народ цей "просвітитель"? Народ, казав він, це — бидло, що потребує ярма, погонщика і паші.',
        }
    block["sources"] = list(dict.fromkeys([*block.get("sources", []), SUM20_ACADEMIC_LABEL]))


def project_article(entry: dict[str, Any]) -> dict[str, Any]:
    """Apply the legacy review at import, without changing the source record."""
    slug = entry.get("url_slug") or entry.get("lemma")
    # Source labels and enrichment versions change. The published cohort
    # always precedes the older mixed-source rule, including apostrophe slugs.
    reviewed = has_synonym_review(entry)
    sections = entry.get("sections") or {}
    if reviewed:
        # A legacy enrichment bucket can otherwise refill the database when
        # sections is empty. A separate stress reading cannot borrow the
        # parent’s evidence, and the renderer uses that reading on its own.
        if "synonyms" in (entry.get("enrichment") or {}):
            entry = {**entry, "enrichment": {k: v for k, v in entry["enrichment"].items() if k != "synonyms"}}
        if entry.get("heteronyms"):
            readings = []
            for reading in entry["heteronyms"]:
                if "synonyms" in (reading.get("sections") or {}):
                    own = {k: v for k, v in reading["sections"].items() if k != "synonyms"}
                    reading = {**reading, "sections": own}
                readings.append(reading)
            entry = {**entry, "heteronyms": readings}
    if reviewed and "synonyms" in sections:
        sections = dict(sections)
        previous = sections.pop("synonyms") or {}
        scoped = scoped_synonyms(entry, previous)
        if scoped:
            sections["synonyms"] = scoped
        entry = {**entry, "sections": sections}
        # Older enrichment copies section credits into the article footer.
        # Remove only the obsolete credit, never one used by a surviving source.
        credit = previous.get("source")
        block = entry.get("enrichment") or {}
        if credit and credit in (block.get("sources") or []):
            witnesses = [*sections.values(), *block.values(), *(block.get("definition_cards") or [])]
            if not any(isinstance(w, dict) and w.get("source") == credit for w in witnesses):
                entry["enrichment"] = {**block, "sources": [s for s in block["sources"] if s != credit]}
    if not slug or entry.get("lemma") != slug.replace("-", " ") or entry.get("enrichment_version") not in (2, None):
        return entry
    evidence = _evidence()
    row = evidence["synonyms"].get(slug)
    if not reviewed and row and entry.get("pos") == row["pos"] and sections.get("synonyms"):
        synonyms = _synonyms(sections["synonyms"], row)
        sections = dict(sections)
        if synonyms:
            sections["synonyms"] = synonyms
        else:
            sections.pop("synonyms")
        entry = {**entry, "sections": sections}

    if entry.get("enrichment_version") != 2:
        return entry
    status = entry.get("heritage_status") or {}
    warning = status.get("calque_warning") or {}
    attested = evidence["attested"].get(slug)
    confirmed = bool(attested and entry.get("pos") == attested[2])
    unresolved = evidence["unresolved"].get(slug)
    if (
        (confirmed or (unresolved and entry.get("pos") == unresolved))
        and not status.get("curated_calque")
        and set(warning) == {"standard_alternatives"}
        and (entry.get("calque_warning") or {}).get("is_calque")
    ):
        entry = dict(entry)
        entry.pop("calque_warning")
        entry["is_russianism"] = False
        entry["heritage_status"] = {
            **status,
            "classification": "standard" if confirmed else "unknown",
            "warning_severity": "none",
            "calque_warning": None,
            "russian_shadow": False,
            "is_russianism": False,
            "vesum_attested": confirmed or bool(status.get("vesum_attested")),
            "attestations": [
                a
                for a in status.get("attestations", [])
                if a.get("source") not in ("standard_alternative", "lt_replacements")
            ],
        }

    # Глазова, 10 клас (2018), s0298 explicitly contrasts the "next" use.
    # Preserve the authored warning separately from the English sense.
    if (
        slug == "слідуючий"
        and entry.get("pos") == "adj"
        and entry.get("primary_source") == "surzhyk_to_avoid"
        and entry.get("gloss") == "avoid: наступний"
    ):
        source = "Глазова, «Українська мова», 10 клас (2018), с. 218"
        note = {"text": "Замість просторічного «слідуючий» у цьому значенні вживають «наступний».", "source": source}
        sections = dict(sections)
        sections.setdefault("usage_notes", {"items": [note], "source": source})
        entry = {**entry, "gloss": "next", "sections": sections}

    block = entry.get("enrichment") or {}
    if (
        slug == entry.get("lemma") == "просвітитель"
        and entry.get("pos") == "noun"
        and (block.get("meaning") or {}).get("source") == "Культура слова"
        and "Russian calque" in (entry.get("gloss") or "")
    ):
        entry = {**entry, "enrichment": dict(block)}
        _restore_readings(entry)
    return entry
