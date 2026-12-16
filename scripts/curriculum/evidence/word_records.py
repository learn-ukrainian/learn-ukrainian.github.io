"""The two shapes a level word-store record takes (#12185).

A lexical record carries `lemma`, `pos` and `forms`. A `kind: formula` record (formulas.py, #9692) carries
printed `text` and `parts` instead and has none of those three. A consumer reads the store through these
helpers rather than assuming the lexical shape. This module imports only sibling constants (`codes.py`)
so any consumer may use it.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .codes import EXCLUDING_MARKERS

# Український правопис (2019), § 108 (Київ: Наукова думка, 2019, с. 141):
# «Форми займенника третьої особи (він, вона́, воно́, вони́) після прийменників
# уживаємо з приставним н: до ньо́го, на не́ї, з них. Орудний відмінок має форму
# з н і без прийменника: ним, не́ю, ни́ми.»
# Checked against VESUM (verify_lemma він/вона/воно/вони; verify_words): these
# six forms belong exclusively to those third-person personal pronoun lemmas.
# Locative forms (ньому, нім, ній, них) have no plain counterpart under their
# tag, so dropping post-preposition forms only when a plain form exists keeps
# locatives available.
THIRD_PERSON_POST_PREPOSITION_FORMS: frozenset[str] = frozenset(
    {"нього", "неї", "них", "ньому", "нім", "ній"}
)


def is_formula(record: Any) -> bool:
    return isinstance(record, dict) and record.get("kind") == "formula"


def lexical(records: Iterable[Any]) -> list[dict]:
    """The lexical records among `records`; for consumers that need a lemma, a part of speech or forms."""
    return [r for r in records if isinstance(r, dict) and not is_formula(r)]


def printed(record: dict) -> str | None:
    """How the store prints the record: a formula's text, a lexical record's lemma (None if it has none)."""
    return record.get("text") if is_formula(record) else record.get("lemma")


def _is_learner_form(form: dict[str, Any]) -> bool:
    if form.get("learner") is not True:
        return False
    markers = {m.get("marker") if isinstance(m, dict) else m for m in form.get("markers") or []}
    return not (markers & EXCLUDING_MARKERS)


def form_for_tag(record: dict[str, Any], tag: str) -> dict[str, Any] | None:
    """Return the form entry of `record` for VESUM `tag`, or None when absent (#13994).

    When several forms share `tag`:
    1. Drop forms that are not for learners while at least one learner form exists.
    2. For third-person personal pronouns (`pron:pers:3`), drop forms that stand only
       after a preposition (Український правопис 2019, § 108) while a plain form
       exists under the same tag.
    3. Where several forms still remain, return the last one (preserving prior
       `{tag: form}` behavior without introducing a general ranking).
    """
    if not isinstance(record, dict) or not isinstance(tag, str) or not tag:
        return None
    candidates = [
        form for form in record.get("forms") or [] if isinstance(form, dict) and form.get("tags") == tag
    ]
    if not candidates:
        return None
    learner_candidates = [form for form in candidates if _is_learner_form(form)]
    if learner_candidates:
        candidates = learner_candidates
    if ":pron:pers:3:" in f":{tag}:":
        plain_candidates = [
            form
            for form in candidates
            if str(form.get("form") or "").casefold() not in THIRD_PERSON_POST_PREPOSITION_FORMS
        ]
        if plain_candidates:
            candidates = plain_candidates
    return candidates[-1]
