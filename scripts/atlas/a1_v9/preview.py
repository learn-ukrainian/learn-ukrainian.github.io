"""Render self-contained Ukrainian HTML pages for v9 cards (no store reads, no network).

Every learner-facing label is Ukrainian; there is no English content and no audio.
Verified single-reading stress renders in the display heading from the structured stress
record while stable plain spellings stay in IDs, anchors, and search attributes. A `—`
appears only for a proven structural absence; an unresolved cell says so and blocks publication.
Cards render in lesson order with finished cards first by default, with client-side
search, finished/waiting filter, lesson filter, and click-to-open paradigm tables so
a 1,440-card page stays responsive when opened directly from disk.
"""

from __future__ import annotations

import re
from collections import Counter
from html import escape
from pathlib import Path
from typing import Any

from .examples import WORD, _words, display_text
from .paradigm import CASES, PAST, PERSONS, tag_parts, transfer_marks
from .sources import ACUTE, plain
from .words import normalize_key, parse_plan_word_order

ROOT = Path(__file__).resolve().parents[3]
SITE_CSS = "site/src/styles/word-card-preview.css"
STATUS = {
    "ready": "форми, наголос і тлумачення перевірено",
    "held": "відкладено до перевірки",
    "blocked": "заблоковано",
}
KIND_LABELS = {"word": "слово", "phrase": "вислів", "name": "власна назва"}
POS_LABELS_UK = {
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
REASONS = {
    "required_form_unresolved": "обов'язкову форму не підтверджено джерелами",
    "required_stress_unresolved": "наголос обов'язкової форми не підтверджено (не вгадуємо)",
    "attested_slot_stress_unresolved": "наголос засвідченої форми не підтверджено (не вгадуємо)",
    "impr_absence_unreviewed": "наказового способу немає в прив'язаній статті ВЕСУМ, обмеження не перевірено",
    "noun_number_restriction_unreviewed": (
        "форми множини ще не прив'язано до значень картки, а в словнику немає позначки «тільки одн.» "
        "або вона стосується не всіх значень"
    ),
    "held:meaning_form_link_unreviewed": "зв'язок значення і форм не перевірено",
    "held:dictionary_homonym_unbound": "у словнику кілька омонімів, і значення картки не прив'язано до жодного",
    "held:ulif_homonyms_unseparated": (
        "у словнику УМІФ два омоніми з різним наголосом, а СУМ-20 не показує, котрий із них на картці"
    ),
    "held:dictionary_partition_unresolved": "картку ще не прив'язано до відповідного омоніма цього слова у словнику",
    "held:dictionary_entry_missing": "немає статті в дозволених словниках",
    "held:dictionary_pos_mismatch": "частина мови у словнику не збігається з частиною мови у ВЕСУМ",
    "held:dictionary_sense_unparsed": "не вдалося розібрати одне зі значень словникової статті",
    "held:dictionary_definition_damaged": "у тлумаченні словникової статті виявлено пошкоджений або неповний текст",
    "held:dictionary_head_stress_mismatch": "наголос заголовного слова у словнику не збігається з наголосом слова в прив'язаній статті",
    "held:perfective_sense_missing": "у словнику немає прямого тлумачення або спільної видової прив'язки для цього доконаного дієслова",
    "optional_stress_unresolved": "наголос необов'язкової форми не підтверджено",
    "sense_not_chosen": "значення для уроку ще не вибрано",
    "sense_reference_missing": "словникове значення посилається на інше слово, але його статті не знайдено",
    "several_dictionary_entries": "у ВЕСУМ кілька словникових статей для цього слова, потрібне уточнення",
    "phrase_no_vesum_entry": "це вислів без окремої словникової статті ВЕСУМ",
    "proper_name_no_vesum_entry": "власна назва без прив'язаної статті ВЕСУМ",
    "example_above_level_not_needed": "є перевірене речення без слів вище рівня",
    "example_above_level_word_mismatch": "слово вище рівня в прикладі не відповідає вказаному в рішенні",
    "example_above_level_too_hard": "слово вище рівня в прикладі не належить до B1 і не позначене як упізнаване",
    "example_marked_word_meaning_missing": "для слова вище рівня в прикладі ще не вибрано пояснення",
    "example_marked_word_meaning_changed": "пояснення слова вище рівня змінилося у словнику після схвалення рішення",
    "example_tatoeba_not_needed_approved_book": "уже є перевірений приклад із книжки",
    "example_tatoeba_whole_sentence_required": "потрібне повне речення з Tatoeba",
    "proper_name_vesum_mismatch": "ВЕСУМ не позначає цю статтю як власну назву",
    "proper_name_identity_mismatch": "запис списку вказує на іншу статтю ВЕСУМ, ніж ця власна назва",
    "proper_name_citation_missing": "у словниках немає початкової форми цієї власної назви",
    "proper_name_ulif_unconfirmed": "УМІФ не подає власної назви цього виду, роду та істоти",
    "proper_name_ulif_ambiguous": "УМІФ подає кілька таких власних назв із різним наголосом, потрібен вибір",
    "no_vesum_entry": "слово не прив'язано до статті ВЕСУМ",
    "decision_definition_digest_mismatch": "текст значення у словнику змінився після затвердження рішення",
    "decision_sense_aspect_mismatch": "вибране значення стосується лише недоконаного виду і не підходить для дієслова доконаного виду",
    "decision_partner_sense_requires_perfective_example": (
        "для спільного значення з парної статті потрібен схвалений приклад із формою цього доконаного дієслова"
    ),
    "decision_government_reopened": "керування на картці виправлено (прибрано закінчення відмінювання), потрібна повторна перевірка",
    "decision_government_changed": "керування на картці змінилося після перевірки",
    "decision_meaning_form_link_changed": "зв'язок значення і форм змінився після перевірки",
    "decision_sense_missing": "вибраного значення більше немає у словниковій статті",
    "decision_review_not_independent": "вибір значення або прикладу має схвалити незалежна модель іншої родини",
    "decision_example_digest_mismatch": "контрольна сума прикладу не збігається із записаною в рішенні",
    "decision_entry_mismatch": "номер статті ВЕСУМ у рішенні не збігається з номером на картці",
    "decision_duplicate_card": "для цієї картки знайдено кілька суперечливих файлів рішень",
    "binding_review_not_independent": "прив'язку словникової статті мають схвалити два читачі різних родин моделей",
    "binding_duplicate_card": "для цієї картки знайдено кілька суперечливих прив'язок",
    "binding_partition_missing": "у дозволених словниках не знайдено вказаного омоніма",
    "binding_vesum_entry_missing": "вказаної статті ВЕСУМ із прив'язки більше немає у сховищі",
    "binding_ulif_entry_missing": "вказаної статті УМІФ із прив'язки більше немає у сховищі",
    "binding_ulif_digest_mismatch": "контрольна сума статті УМІФ змінилася після схвалення прив'язки",
    "binding_dictionary_entry_missing": "вказаної словникової статті із прив'язки більше немає у сховищі",
    "binding_dictionary_digest_mismatch": "текст словникової статті змінився після схвалення прив'язки",
    "binding_store_digest_mismatch": "контрольна сума сховища ВЕСУМ змінилася після схвалення прив'язки",
    "binding_headword_missing": "головного слова для цієї прив'язаної форми немає у списку слів курсу",
    "form_several_headwords": "у ВЕСУМ ця форма належить до кількох різних слів, потрібне уточнення",
    "vesum_nonstandard_only": "у ВЕСУМ це слово позначено лише як варіантне або ненормативне",
    "form_target_missing": "посилання на головне слово для цієї форми не знайдено",
    "decision_passage_missing": "уривка з прикладом немає в корпусі підручників",
    "decision_passage_changed": "текст уривка підручника змінився після затвердження прикладу",
    "decision_passage_malformed": "некоректне посилання на уривок підручника в рішенні",
    "decision_cross_reference_unbound": "значення посилається на іншу статтю, але цільове тлумачення не закріплено в рішенні",
    "decision_cross_reference_changed": "цільове тлумачення, на яке посилається значення, змінилося після затвердження рішення",
    "example_unavailable": "на картці немає схваленого прикладу",
    "example_candidate_pending_admission": (
        "запропонований приклад ще не схвалено: на картці показуємо лише приклад після незалежної перевірки"
    ),
    "example_admission_failed": "приклад не пройшов перевірку допуску",
    "example_admission_review_missing": "незалежний рецензент ще не схвалив вибраного прикладу",
    "example_admission_review_rejected": "незалежний рецензент відхилив вибраний приклад",
    "example_card_not_ready": "прикладу не допускаємо, доки картка не готова до публікації",
    "example_admission_review_reopened": (
        "приклад, його значення або зв'язок значення з формами змінено після перевірки, потрібна нова перевірка"
    ),
    "example_admission_review_not_independent": "рецензент прикладу не є незалежним",
    "example_admission_sense_missing": "значення, до якого прив'язано приклад, немає у словниковій статті",
    "example_admission_passage_missing": "уривка з прикладом немає в дозволених джерелах",
    "example_admission_passage_table_unsupported": "джерело прикладу не входить до дозволеного переліку",
    "example_in_excluded_scope": (
        "уривок не може бути джерелом прикладу: у ньому є вправа, завдання, правило або виправлення помилок"
    ),
    "example_outside_corpus": "уривок не належить до дозволеного корпусу джерел",
    "example_admission_passage_changed": "уривок джерела змінився після перевірки прикладу",
    "example_admission_text_not_verbatim": "текст прикладу не збігається дослівно з уривком джерела",
    "example_dictionary_anonymous_source": "словникову цитату наведено без імені автора",
    "example_dictionary_archaic_or_dialect": "словникова цитата належить до застарілого або діалектного значення",
    "example_dictionary_author_missing": "у словниковій цитаті не вказано автора",
    "example_dictionary_excluded_marker": "словникова цитата походить із переносного значення, фразеологізму або порівняння",
    "example_dictionary_russian_or_soviet_author": "словникова цитата походить із російськомовного або радянського джерела",
    "example_dictionary_russian_translation": "словникова цитата є перекладом, а не оригінальним українським текстом",
    "example_dictionary_verse_line_break": "приклад містить перенесення віршового рядка",
    "example_sentence_not_a1_readable": "приклад містить слова поза рівнем A1/A2",
    "example_sentence_not_standard_ukrainian": "приклад містить ненормативну або застарілу форму слова",
    "example_sentence_too_long": "приклад задовгий для картки A1",
    "example_sentence_without_lexeme_form": "у прикладі немає форми цього слова",
    "example_sentence_fragment": "приклад — це лише уривок, а не повне речення",
    "example_pupil_prompt": "приклад — це запитання або завдання для учня",
    "example_sentence_unknown_vesum_word": "у прикладі є слово, якого немає у ВЕСУМ",
    "example_literature_example_requires_readable_first": (
        "літературний приклад складнішого рівня можливий лише після простого прикладу A1"
    ),
    "example_literature_example_limit": "на картці показуємо щонайбільше один складніший літературний приклад",
    "example_sentence_too_short": "приклад закороткий для картки A1",
    "example_sentence_mixed_or_gapped": "у прикладі є пропуск, сторонні знаки або іншомовні літери",
    "example_sentence_incomplete": "приклад не є завершеним реченням",
    "held:meaning_form_link_unresolved": "повний набір форм цього омоніма не підтверджено",
    "held:homonym_ulif_entry_missing": "повний набір форм цього омоніма не підтверджено",
    "held:aspect_pair_unreviewed": "видову пару ще не підтверджено словником",
    "held:redirect_dictionary_entry_missing": "словникова стаття посилається на інше слово, якого немає в словниках",
    "held:redirect_dictionary_homonym_unbound": "словникова стаття посилається на омонім без прив'язки",
    "held:redirect_dictionary_pos_mismatch": "частина мови статті, на яку веде посилання, не збігається із частиною мови цього слова",
    "held:redirect_dictionary_partition_unresolved": "не вдалося визначити омонім у статті, на яку веде посилання",
    "held:redirect_dictionary_definition_damaged": "у тлумаченні статті, на яку веде посилання, виявлено пошкоджений або неповний текст",
    "held:redirect_dictionary_head_stress_mismatch": "наголос заголовного слова у статті, на яку веде посилання, не збігається з очікуваним",
    "held:redirect_plural_headword_definition": "словникова стаття веде на статтю про множину без підтвердженої форми однини",
    "held:redirect_chain": "словникове посилання веде на інше посилання без тлумачення",
}
WITHHELD_LABELS = {
    "vesum_rare": "рідковживаний",
    "vesum_arch": "застарілий",
    "vesum_coll": "розмовний",
    "vesum_dial": "діалектний",
    "vesum_slang": "жаргонний",
    "vesum_vulg": "грубий",
    "vesum_bad": "ненормативний",
    "vesum_subst": "просторічний",
    "vesum_alt": "варіантний",
    "vesum_short": "короткий",
    "vesum_long": "повний",
    "vesum_obsc": "маловживаний",
    "omitted_unverified_variant": "варіант без підтвердженого наголосу",
}
UK_ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
UK_CHAR_RANK = {ch: idx for idx, ch in enumerate(UK_ALPHABET)}
ULP_SEASON_RE = re.compile(r"^ulp-(\d+)-00-lesson-notes$")
SCHOOL_SLUG_RE = re.compile(r"^(\d+)-klas-([a-z0-9-]+?)(?:-(\d{4}))?(?:-\d+)?$")
SUBJECT_LABELS_UK = {
    "ukrmova": "Українська мова",
    "ukrajinska-mova": "Українська мова",
    "ukrlit": "Українська література",
    "zarlit": "Зарубіжна література",
    "bukvar": "Буквар",
    "chytannia": "Літературне читання",
    "matematyka": "Математика",
    "algebra": "Алгебра",
    "heometriia": "Геометрія",
    "fizyka": "Фізика",
    "biologiia": "Біологія",
    "heohrafiia": "Географія",
    "istoriia": "Історія",
    "pravoznavstvo": "Правознавство",
    "zdorovia": "Здоров'я, безпека та добробут",
}
GOV_EXTRA_RE = re.compile(
    r"(?<![\w-])(?:з\s+інфін\.|із\s+спол\.\s*[а-яіїєґ', ]+|зі\s+спол\.\s*[а-яіїєґ', ]+|з\s+дієсл\.|без\s+дод\.)",
    re.IGNORECASE,
)
CHUNK_PAGE_RE = re.compile(r"_p0*(\d+)(?:_|$)")
CHUNK_LESSON_RE = re.compile(r"_l0*(\d+)(?:_|$)")
CELL_REASONS = {
    "ulif_slot_omitted": "у прив'язаній статті УМІФ немає цієї форми",
    "ulif_entry_missing": "немає статті УМІФ",
    "trie_only": "лише резервний словник наголосів",
    "ambiguous_homograph": "омографи з різним наголосом",
    "component_stress_unresolved": "наголос складника не підтверджено",
    "required_form_missing": "форму не засвідчено",
    "plural_unattested_unverified": "у прив'язаних статтях ВЕСУМ і УМІФ немає форм множини",
    "ulif_entry_unparsed": "стаття УМІФ без таблиці форм",
    "aspect_label_conflict": "вид дієслова в УМІФ не збігається з видом у ВЕСУМ",
    "pos_label_conflict": "частина мови в УМІФ не збігається з частиною мови у ВЕСУМ",
    "vesum_impr_absent": "немає в прив'язаних статтях ВЕСУМ і УМІФ",
    "impr_ulif_only": "є лише в прив'язаній статті УМІФ, немає в статті ВЕСУМ",
    "pluralia_tantum_unconfirmed": "не підтверджено як множинний іменник",
    "constituent_form_unresolved": "складник не засвідчено",
    "vesum_futr_synthetic_absent": "немає в прив'язаній статті ВЕСУМ",
    "no_dictionary_reading": "немає запису з наголосом у словнику",
    "homonym_ulif_entry_missing": "у словнику УМІФ немає статті для цього омоніма",
    "same_label_homonyms": "кілька омонімів в УМІФ з однаковою позначкою",
    "dictionary_stress_conflict": "словники подають різні наголоси для цієї форми",
    "cross_lemma_ulif_form": "УМІФ подає форму іншого дієслова",
    "abbreviation_stress_unmarked": "абревіатура без позначеного наголосу в словнику",
}
SOURCE_NAMES = {
    "ulif_dictua_entries": "Словники України (УМІФ НАН України)",
    "sum20_articles": "СУМ-20",
    "sum20_mirror_articles": "СУМ-20 (дзеркало)",
    "slovnyk_me_entries": "Великий тлумачний словник (ВТС)",
    "sum20": "СУМ-20",
    "sum20_mirror": "СУМ-20 (дзеркало)",
    "vts": "Великий тлумачний словник (ВТС)",
}
DIV_REDIRECT_OPEN_RE = re.compile(r"^\s*див\.\s+([А-ЯІЇЄҐа-яіїєґ'’`\u0301-]+)(.*)$", re.IGNORECASE)
INTRA_ARTICLE_DIV_RE = re.compile(r"^\s*див\.\s+(?:[ув]\s+)?(?:\d+\s+)?знач\.", re.IGNORECASE)
RARE_HISTORICAL_SENSE_RE = re.compile(r"(?<![\w-])(?:заст|арх|іст|діал|рідко)(?:\.|(?=\s|,|;|$))", re.IGNORECASE)
VERB_CORE_SECTIONS = (
    ("inf", "Інфінітив"),
    ("pres", "Теперішній час"),
    ("past", "Минулий час"),
    ("future", "Майбутній час"),
    ("impr", "Наказовий спосіб"),
)
VERB_ADVANCED_SECTIONS = (
    ("conditional", "Умовний спосіб"),
    ("pluperfect", "Давноминулий час"),
    ("impr_analytical", "Наказовий спосіб (3-тя особа)"),
    ("adjp", "Дієприкметник"),
    ("advp", "Дієприслівник"),
    ("impers", "Безособова форма"),
)
VERB_SECTIONS = VERB_CORE_SECTIONS + VERB_ADVANCED_SECTIONS
GOVERNMENT_MARK = re.compile(r"(?<![\w-])(?:інфін\.|спол\.|дієсл\.)")
PERSON_ROWS = ("я", "ти", "він, вона, воно", "ми", "ви", "вони")
CASE_LABELS = dict(CASES)
PERSON_LABELS = dict(PERSONS)
PAST_LABELS = dict(PAST)
VERB_SECTION_LABELS = {key: title.lower() for key, title in VERB_SECTIONS}
VERB_SECTION_LABELS["futr"] = VERB_SECTION_LABELS["future"]
NOMINAL_COLUMN_GEN = {
    "s": "однини",
    "p": "множини",
    "m": "чоловічого роду",
    "f": "жіночого роду",
    "n": "середнього роду",
}


def reason_text(code: str) -> str:
    """Plain Ukrainian description for any waiting, hold, blocker, or refusal code."""
    if code in REASONS:
        return REASONS[code]
    prefix = code.split(":", 1)[0]
    if prefix in REASONS:
        return REASONS[prefix]
    if code.startswith("held:redirect_"):
        return "стаття-посилання у словнику веде на непідтверджене слово"
    if code.startswith("refusal:"):
        return REASONS.get(code.removeprefix("refusal:"), "компілятор не зміг зібрати картку за правилами джерел")
    if code.startswith("error:"):
        return "під час складання картки сталася помилка"
    return "потребує додаткової перевірки"


def stress_text(form: dict[str, Any]) -> str:
    helper = form["stress"]
    if helper["state"] == "marked":
        return " / ".join(escape(r["reading"]) for r in helper["readings"])
    return escape(str(form["plain"]))


def _stress_source_label(stress: dict[str, Any]) -> str:
    state = stress.get("state") or ""
    if state == "none":
        return "односкладове слово (наголос не ставиться)"
    if state == "marked":
        sources: list[str] = []
        for reading in stress.get("readings") or []:
            for ev in reading.get("evidence") or []:
                if ev.startswith(("ulif_forms:", "ulif_dictua_entries:")):
                    label = "УМІФ"
                elif ev == "stress_overrides":
                    label = "перевірений наголос"
                elif ev.startswith("pravopys_2019_"):
                    label = "Український правопис (2019)"
                elif ev.startswith("sum20_head:") or ev.startswith("sum20_phrase:"):
                    label = "СУМ-20"
                elif ev.startswith("sum20_mirror_head:") or ev.startswith("sum20_mirror_phrase:"):
                    label = "СУМ-20 (дзеркало)"
                elif ev.startswith("vts_head:") or ev.startswith("vts_phrase:"):
                    label = "Великий тлумачний словник (ВТС)"
                else:
                    label = "словник"
                if label not in sources:
                    sources.append(label)
        return ", ".join(sources) if sources else "УМІФ"
    if state == "partial":
        return "УМІФ (частково; потребує перевірки)"
    if state.startswith("unresolved:"):
        reason = state.split(":", 1)[1]
        return f"не підтверджено ({CELL_REASONS.get(reason, 'потребує перевірки')})"
    return "не підтверджено"


def _phrase_unresolved_note(unresolved: list[dict[str, Any]]) -> str:
    details: list[str] = []
    for comp in unresolved:
        token = str(comp.get("token") or "")
        reason = str(comp.get("reason") or "")
        readings = [str(r) for r in (comp.get("readings") or []) if r]
        if reason == "ambiguous_homograph" and readings:
            details.append(f"«{token}» (УМІФ подає варіанти: {' / '.join(readings)})")
        else:
            details.append(f"«{token}» ({CELL_REASONS.get(reason, 'немає підтвердженого наголосу')})")
    joined = "; ".join(details)
    return f"Наголос вислову потребує перевірки: без знака залишено {joined}."


def _headword_display(headword: str, stress: dict[str, Any] | None) -> tuple[str, str, str | None]:
    """Return `(displayed_heading, stress_state_attr, audit_note)` from the structured stress record."""
    if not isinstance(stress, dict):
        return headword, "none", None
    state = str(stress.get("state") or "")
    if state == "none":
        return headword, "none", None
    if state == "marked":
        readings = stress.get("readings") or []
        if len(readings) == 1:
            raw = str(readings[0].get("reading") or "")
            bare_raw = raw.replace(ACUTE, "")
            if (
                raw
                and len(bare_raw) == len(headword)
                and bare_raw.replace("’", "'").replace("ʼ", "'").lower()
                == headword.replace("’", "'").replace("ʼ", "'").lower()
            ):
                return transfer_marks(raw.lower(), headword), "single", None
            return headword, "unmarked", None
        if len(readings) >= 2:
            src = _stress_source_label(stress)
            opts = " / ".join(str(r.get("reading") or "") for r in readings if r.get("reading"))
            return headword, "multi", f"Заголовок без знака наголосу: {src} подає кілька варіантів ({opts})."
        return headword, "unresolved", "Заголовок без знака наголосу: немає підтвердженого запису."
    if state == "partial":
        display = str(stress.get("display_reading") or headword)
        unresolved = stress.get("unresolved_components") or []
        note = _phrase_unresolved_note(unresolved) if unresolved else "Наголос вислову потребує перевірки."
        return display, "partial", note
    if state.startswith("unresolved:"):
        unresolved = stress.get("unresolved_components") or []
        if unresolved:
            return headword, "unresolved", _phrase_unresolved_note(unresolved)
        conflicts = stress.get("conflicts") or []
        if conflicts:
            seen: list[str] = []
            for item in conflicts:
                rd = str(item.get("reading") or "")
                src = _human_source_label(str(item.get("source") or ""))
                entry = f"{rd} ({src})" if src else rd
                if entry and entry not in seen:
                    seen.append(entry)
            if seen:
                return (
                    headword,
                    "unresolved",
                    f"Заголовок без знака наголосу: словники подають різні наголоси ({'; '.join(seen)}).",
                )
        return headword, "unresolved", f"Заголовок без знака наголосу: {_stress_source_label(stress)}."
    return headword, "none", None


def _external_div_target(definition: str, own_headword: str) -> str | None:
    """Return the normalized target lemma when `definition` opens with an external «Див.» redirect."""
    if not definition or INTRA_ARTICLE_DIV_RE.match(definition):
        return None
    match = DIV_REDIRECT_OPEN_RE.match(definition)
    if not match:
        return None
    target = normalize_key(plain(match.group(1)).replace("`", "").strip("-"))
    if not target or target == normalize_key(own_headword):
        return None
    return target


def _human_source_label(raw: str) -> str:
    """Turn a dictionary table name or internal label into reader-friendly Ukrainian."""
    if raw in SOURCE_NAMES:
        return SOURCE_NAMES[raw]
    if "slovnyk.me" in raw:
        if "ВТС" in raw:
            return "Великий тлумачний словник (ВТС)"
        return "СУМ-20 (дзеркало)"
    return raw


def _human_book_label(
    source_file: str,
    chunk_id: str = "",
    raw_attribution: str = "",
    *,
    include_original_title: bool = False,
) -> str:
    """Turn a textbook `source_file` and `chunk_id` into a reader-friendly book name and page/lesson."""
    page_m = CHUNK_PAGE_RE.search(chunk_id or "")
    lesson_m = CHUNK_LESSON_RE.search(chunk_id or "")
    page_note = f", с. {page_m.group(1)}" if page_m else ""
    lesson_note = f", урок {lesson_m.group(1)}" if lesson_m else ""

    ulp_m = ULP_SEASON_RE.match(source_file or "")
    if ulp_m:
        if include_original_title:
            return f"подкаст Анни Огойко («Ukrainian Lessons Podcast»), сезон {ulp_m.group(1)}{lesson_note}"
        return f"подкаст Анни Огойко, сезон {ulp_m.group(1)}{lesson_note}"
    if source_file == "anna-ohoiko-1000-words-2nd-ed":
        return "Анна Огойко, «1000 найуживаніших українських слів»"
    if source_file == "anna-ohoiko-500-verbs":
        return "Анна Огойко, «500 українських дієслів»"
    if source_file == "owned-oho-a1-workbook":
        if include_original_title:
            return f"робочий зошит рівня A1 (Анна Огойко, «Oho! Ukrainian Grammar & Workbook A1»){page_note}"
        return f"робочий зошит рівня A1 (Анна Огойко){page_note}"

    school_m = SCHOOL_SLUG_RE.match(source_file or "")
    if school_m:
        grade = school_m.group(1)
        rest = school_m.group(2)
        subj = next((label for key, label in SUBJECT_LABELS_UK.items() if rest.startswith(key)), "Підручник")
        author_part = ""
        if raw_attribution:
            first_part = raw_attribution.split(" · ")[0].strip()
            if first_part and first_part != source_file and not re.match(r"^[a-z0-9-]+$", first_part):
                author_part = f" ({first_part})"
        return f"{subj}, {grade} клас{author_part}{page_note}"

    if raw_attribution:
        parts = [p.strip() for p in raw_attribution.split(" · ") if p.strip() and p.strip() != source_file]
        cleaned = [_human_source_label(p) for p in parts if not re.match(r"^[a-z0-9_:-]+$", p)]
        if cleaned:
            return " · ".join(cleaned) + page_note
    return "Український підручник" + page_note


def _human_example_source(example: dict[str, Any], *, include_original_title: bool = False) -> str:
    """Reader-friendly attribution for an admitted example (never raw slugs, row numbers, or offsets)."""
    passage = example.get("passage") or {}
    table = passage.get("table") or ""
    if table == "tatoeba":
        return str(example["attribution"])
    if table in SOURCE_NAMES:
        author = example.get("author") or ""
        work = example.get("work") or ""
        head = f"{author}, «{work}»" if author and work else author
        src = SOURCE_NAMES[table]
        return f"{head} ({src})" if head else src
    if table == "literary_texts":
        author = example.get("author") or ""
        work = example.get("work") or ""
        if author and work:
            return f"{author}, «{work}»"
        return author or work or "Художня література"
    return _human_book_label(
        str(passage.get("source_file") or ""),
        str(passage.get("chunk_id") or ""),
        str(example.get("attribution") or ""),
        include_original_title=include_original_title,
    )


def _withheld_label(reason: str) -> str:
    return WITHHELD_LABELS.get(reason, "ненормативний варіант")


def _withheld_place(tags: str, *, pos: str = "") -> str:
    """Grammatical place of a withheld VESUM form in Ukrainian, using the page's table labels."""
    if not tags:
        return ""
    parts = tag_parts(tags)
    lead = parts[0]
    if lead == "verb":
        if "inf" in parts:
            return VERB_SECTION_LABELS["inf"]
        if "impers" in parts:
            return VERB_SECTION_LABELS["impers"]
        if "past" in parts:
            who = next((PAST_LABELS[g] for g in ("m", "f", "n", "p") if g in parts), "")
            return f"{VERB_SECTION_LABELS['past']}, «{who}»" if who else VERB_SECTION_LABELS["past"]
        tense = next((t for t in ("pres", "futr", "impr") if t in parts), None)
        if tense is not None:
            num = "s" if "s" in parts else "p" if "p" in parts else ""
            person = next((p for p in ("1", "2", "3") if p in parts), "")
            who = PERSON_LABELS.get(f"{num}:{person}", "")
            label = VERB_SECTION_LABELS[tense]
            return f"{label}, «{who}»" if who else label
        return ""
    if lead == "advp":
        return VERB_SECTION_LABELS["advp"]
    if pos == "verb" and "adjp" in parts:
        return VERB_SECTION_LABELS["adjp"]
    case = next((tag for tag in parts if tag in CASE_LABELS), None)
    if case is not None:
        case_text = f"{CASE_LABELS[case]} відмінок"
        if lead == "noun" and "pron" in parts:
            return case_text
        if lead in ("adj", "numr"):
            col = next((tag for tag in ("m", "f", "n", "p") if tag in parts), "")
        else:
            col = "p" if "p" in parts else ("s" if any(tag in parts for tag in ("s", "m", "f", "n")) else "")
        if col:
            return f"{case_text} {NOMINAL_COLUMN_GEN[col]}"
        return case_text
    if "adjp" in parts:
        return VERB_SECTION_LABELS["adjp"]
    return ""


def _withheld_entry_text(item: dict[str, Any], *, pos: str = "") -> str:
    label = _withheld_label(str(item.get("reason") or ""))
    place = _withheld_place(str(item.get("tags") or ""), pos=pos)
    detail = f"{place}, {label}" if place else label
    return f"{item['plain']} ({detail})"


def _uk_sort_key(word: str) -> tuple[Any, ...]:
    folded = normalize_key(word)
    return tuple((0, UK_CHAR_RANK[ch]) if ch in UK_CHAR_RANK else (1, ord(ch)) for ch in folded)


def _cell_is_empty(cell: dict[str, Any] | None) -> bool:
    if cell is None:
        return True
    if cell["form_state"].startswith("unresolved:") and cell["obligation"] == "optional":
        return True
    return bool(cell["form_state"] == "attested" and not cell.get("forms"))


def render_cell(cell: dict[str, Any] | None) -> str:
    if cell is None:
        return "<td></td>"
    state = cell["form_state"]
    if state.startswith("structurally_absent:"):
        return "<td class='wc-absent'>—</td>"
    if state.startswith("unresolved:"):
        if cell["obligation"] == "optional":
            return "<td></td>"
        reason = state.split(":", 1)[1]
        return (
            '<td class="wc-unresolved"><span class="wc-flag">не підтверджено</span>'
            f"<small>{escape(CELL_REASONS.get(reason, 'потребує перевірки'))}</small></td>"
        )
    parts = []
    for index, form in enumerate(cell["forms"]):
        text = stress_text(form)
        if form["stress"]["state"].startswith("unresolved:"):
            text = f"<span data-stress-unresolved='1'>{text}</span>"
        if form.get("condition"):
            text += f" <small>({escape(form['condition'])})</small>"
        if index:
            text = "<small>або</small> " + text
        parts.append(text)
    return "<td>" + "<br>".join(parts) + "</td>"


def _table(caption: str, head: list[str], rows: list[tuple[str, list[dict[str, Any] | None]]]) -> str:
    if not rows or not head:
        return ""
    # Omit columns that are empty across every row (e.g. optional synthetic future when analytic is complete).
    active_cols = [
        idx for idx in range(len(head)) if any(idx < len(cells) and not _cell_is_empty(cells[idx]) for _, cells in rows)
    ]
    if not active_cols:
        return ""
    filtered_head = [head[idx] for idx in active_cols]
    filtered_rows: list[tuple[str, list[dict[str, Any] | None]]] = []
    for label, cells in rows:
        projected = [cells[idx] if idx < len(cells) else None for idx in active_cols]
        if any(not _cell_is_empty(c) for c in projected):
            filtered_rows.append((label, projected))
    if not filtered_rows:
        return ""
    th = "".join(f"<th scope='col'>{escape(h)}</th>" for h in filtered_head)
    body = "".join(
        f"<tr><th scope='row'>{escape(label)}</th>{''.join(render_cell(c) for c in cells)}</tr>"
        for label, cells in filtered_rows
    )
    return (
        f"<h4>{escape(caption)}</h4><div class='wc-table' tabindex='0'><table>"
        f"<thead><tr><th></th>{th}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def render_verb(paradigm: dict[str, Any]) -> str:
    columns = sorted(
        paradigm["own_columns"] + paradigm.get("partner_columns", []), key=lambda c: c["aspect"] != "imperf"
    )
    imperf = next((c for c in columns if c["aspect"] == "imperf"), None)
    perf = next((c for c in columns if c["aspect"] == "perf"), None)
    pair = [c for c in (imperf, perf) if c]
    heads = [("Недоконаний вид" if c["aspect"] == "imperf" else "Доконаний вид") + f": {c['lemma']}" for c in pair]

    def section(column: dict[str, Any] | None, key: str) -> list[dict[str, Any]]:
        return column["sections"].get(key, []) if column else []

    def by_label(cells: list[dict[str, Any]], label: str) -> dict[str, Any] | None:
        return next((c for c in cells if c["label"] == label), None)

    def render_section(key: str, title: str) -> str:
        if key == "future":
            sources = []
            if imperf:
                sources += [
                    ("Недоконаний вид, складена форма", section(imperf, "futr_analytic")),
                    ("Недоконаний вид, складна форма", section(imperf, "futr_synthetic")),
                ]
            if perf:
                sources.append(("Доконаний вид, проста форма", section(perf, "futr_simple")))
            head = [name for name, _ in sources]
            rows = [(label, [by_label(cells, label) for _, cells in sources]) for label in PERSON_ROWS]
            return _table(title, head, rows)
        if key == "impr":
            rows = [
                (label, [by_label(section(c, "impr_synthetic"), label) for c in pair]) for label in ("ти", "ми", "ви")
            ]
            return _table(title, heads, rows)
        if key == "impr_analytical":
            rows = [
                (label, [by_label(section(c, "impr_analytical"), label) for c in pair])
                for label in ("він, вона, воно", "вони")
            ]
            return _table(title, heads, rows)
        labels: list[str] = []
        for column in pair:
            for cell in section(column, key):
                if cell["label"] not in labels:
                    labels.append(cell["label"])
        rows = [(label, [by_label(section(c, key), label) for c in pair]) for label in labels]
        return _table(title, heads, rows)

    core_html = "".join(render_section(key, title) for key, title in VERB_CORE_SECTIONS)
    adv_parts = [part for key, title in VERB_ADVANCED_SECTIONS if (part := render_section(key, title))]
    if adv_parts:
        core_html += (
            "<details class='wc-advanced-forms'><summary>Складніші та додаткові форми</summary>"
            f"{''.join(adv_parts)}</details>"
        )
    return core_html


def render_nominal(paradigm: dict[str, Any]) -> str:
    table = paradigm["table"]
    keys = [c["key"] for c in table["columns"]]
    head = [c["label"] for c in table["columns"]]
    labels = [cell["label"] for cell in table["cells"][keys[0]]]
    rows = [
        (label, [next((c for c in table["cells"][k] if c["label"] == label), None) for k in keys]) for label in labels
    ]
    html = _table("Відмінювання", head, rows)
    note = paradigm.get("plural_note")
    if isinstance(note, str) and note:
        html += f"<p class='wc-note'>{escape(note)}</p>"
    return html


def governs(sense: dict[str, Any]) -> bool:
    """A sense whose qualifier prints government: a case frame, an infinitive, a clause or a verb form."""
    return bool(sense.get("government")) or bool(GOVERNMENT_MARK.search(sense.get("qualifier") or ""))


def sense_government_text(sense: dict[str, Any]) -> str:
    """Extract only what a sense governs (never usage/register labels such as «перен.», «розм.»)."""
    parts: list[str] = []
    for gov in sense.get("government") or []:
        frame = (gov.get("reading") or gov.get("frame") or "").strip().rstrip(".")
        if frame and frame not in parts:
            parts.append(frame)
    qual = sense.get("qualifier") or ""
    for match in GOV_EXTRA_RE.finditer(qual):
        chunk = match.group(0).strip().rstrip(",.")
        if chunk and not any(chunk in existing for existing in parts):
            parts.append(chunk)
    return ", ".join(parts)


def withheld_reason(card: dict[str, Any]) -> str:
    """The recorded conflict of a withheld homonym card, stated once in Ukrainian."""
    conflict = (card.get("homonym") or {}).get("meaning_form_conflict") or {}
    if conflict.get("kind") == "printed_genitive_not_in_vesum_entry":
        forms = [str(form) for form in (conflict.get("vesum_genitive_singular") or []) if form]
        lead = f"словник подає скорочений запис родового відмінка «{conflict['printed']}»"
        if not forms:
            return f"{lead}, а спільна стаття ВЕСУМ не має форм родового відмінка однини"
        if len(forms) == 1:
            return f"{lead}, а спільна стаття ВЕСУМ має лише форму «{forms[0]}»"
        quoted = ", ".join(f"«{form}»" for form in forms)
        return f"{lead}, а спільна стаття ВЕСУМ має лише форми {quoted}"
    if conflict.get("kind") == "ulif_animacy_differs_from_vesum_entry":
        ulif, vesum = ("істоту", "неістоту") if "істота" in conflict["ulif"] else ("неістоту", "істоту")
        return f"УМІФ подає цей омонім як {ulif}, а спільна стаття ВЕСУМ — як {vesum}"
    if card["paradigm"]["reason"] == "homonym_ulif_entry_missing":
        return "у словнику УМІФ немає статті для цього омоніма"
    reason = "held:" + str(card["paradigm"]["reason"])
    return reason_text(reason)


def _lesson_label(lesson: int | None) -> str:
    return f"Урок {lesson}" if lesson is not None else "Без уроку"


def _cross_ref_html(sense: dict[str, Any]) -> str:
    ref = sense.get("cross_reference")
    if not isinstance(ref, dict):
        return ""
    lines: list[str] = []
    for meaning in ref.get("meanings") or []:
        src = _human_source_label(str(meaning.get("source") or meaning.get("source_label") or ""))
        src_html = f" <span class='wc-ref-src'>({escape(src)})</span>" if src else ""
        number = f" {meaning['sense_number']}" if len(ref["meanings"]) > 1 and meaning.get("sense_number") else ""
        lines.append(
            f"<p class='wc-ref-def'><strong>{escape(' → '.join(filter(None, (meaning.get('via'), meaning['target']))))}"
            f"{number}</strong> — {escape(str(meaning['definition']))}{src_html}</p>"
        )
    return "".join(lines)


def _is_rare_or_historical_sense(sense: dict[str, Any]) -> bool:
    return bool(RARE_HISTORICAL_SENSE_RE.search(str(sense.get("qualifier") or "")))


def _partner_front_html(
    card: dict[str, Any], bound_partners: list[dict[str, Any]], *, rendered_ids: set[str] | None = None
) -> str:
    """Render aspect partner prominently on the front of a verb card (linked when in the page)."""
    if not bound_partners:
        return ""
    partner_stress: dict[str, str] = {}
    for col in card.get("paradigm", {}).get("partner_columns") or []:
        inf_cells = (col.get("sections") or {}).get("inf") or []
        if inf_cells and inf_cells[0].get("forms"):
            partner_stress[col["lemma"]] = stress_text(inf_cells[0]["forms"][0])
    rendered: list[str] = []
    for partner in bound_partners:
        lemma = str(partner.get("lemma") or "")
        if not lemma:
            continue
        label_html = partner_stress.get(lemma) or escape(lemma)
        cid = partner.get("card_id")
        asp = partner.get("aspect")
        asp_note = (
            " <small>(доконаний вид)</small>"
            if asp == "perf"
            else " <small>(недоконаний вид)</small>"
            if asp == "imperf"
            else ""
        )
        if cid and (rendered_ids is None or str(cid) in rendered_ids):
            rendered.append(f"<a class='wc-partner-link' href='#{escape(str(cid))}'>{label_html}</a>{asp_note}")
        else:
            rendered.append(f"<span>{label_html}</span>{asp_note}")
    if not rendered:
        return ""
    return f"<p class='wc-partner-front'><strong>Видова пара:</strong> {', '.join(rendered)}</p>"


def _shared_sense_notice_html(
    card: dict[str, Any],
    displayed_sense: dict[str, Any] | None,
    bound_partners: list[dict[str, Any]],
    *,
    rendered_ids: set[str] | None = None,
) -> str:
    """State at the top of a perfective card when its displayed meaning is a shared aspect-pair sense."""
    grammar = card.get("grammar") or {}
    if grammar.get("pos") != "verb" or grammar.get("aspect") != "perf":
        return ""
    if not isinstance(displayed_sense, dict) or displayed_sense.get("aspect_scope") != "shared_pair":
        return ""
    pair = (card.get("dictionary_header") or {}).get("shared_aspect_pair")
    imperf_lemma = str(pair.get("imperf") or "") if isinstance(pair, dict) else ""
    perf_lemma = (
        str(pair.get("perf") or card.get("headword") or "")
        if isinstance(pair, dict)
        else str(card.get("headword") or "")
    )
    if not imperf_lemma and bound_partners:
        imperf_lemma = str(bound_partners[0].get("lemma") or "")
    if not imperf_lemma or not perf_lemma:
        return ""
    partner_cid: str | None = None
    for partner in card.get("aspect_partners") or []:
        if str(partner.get("lemma") or "") == imperf_lemma and partner.get("card_id"):
            partner_cid = str(partner["card_id"])
            break
    if partner_cid and (rendered_ids is None or partner_cid in rendered_ids):
        partner_html = f"<a class='wc-partner-link' href='#{escape(partner_cid)}'>{escape(imperf_lemma)}</a>"
    else:
        partner_html = f"<span>{escape(imperf_lemma)}</span>"
    return (
        f"<p class='wc-shared-sense'><strong>Спільне значення пари:</strong> "
        f"{partner_html} (недок.) і {escape(perf_lemma)} (док.)</p>"
    )


def _collect_cell_audit_notes(paradigm: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Collect traceable cell-level unresolved stress notes and source-disagreement notes for `wc-audit`."""
    unresolved_notes: list[str] = []
    disagreement_notes: list[str] = []
    cells: list[dict[str, Any]] = []
    for col in paradigm.get("own_columns") or []:
        for rows in (col.get("sections") or {}).values():
            cells.extend(rows)
    for rows in ((paradigm.get("table") or {}).get("cells") or {}).values():
        cells.extend(rows)
    cells.extend(paradigm.get("cells") or [])
    for cell in cells:
        for form in cell.get("forms") or []:
            st = form.get("stress") or {}
            state = str(st.get("state") or "")
            if state.startswith("unresolved:"):
                reason = state.split(":", 1)[1]
                note = f"{form['plain']} ({CELL_REASONS.get(reason, 'потребує перевірки')})"
                if note not in unresolved_notes:
                    unresolved_notes.append(note)
            dis = st.get("source_disagreement")
            if isinstance(dis, dict) and dis.get("note"):
                d_note = str(dis["note"])
                if d_note not in disagreement_notes:
                    disagreement_notes.append(d_note)
    return unresolved_notes, disagreement_notes


def _example_text_html(text: str, above: dict[str, Any] | None) -> str:
    """The sentence; a word above A1 is marked and explained under it."""
    if not above:
        return f"<blockquote lang='uk'>{escape(text)}</blockquote>"
    marked = "".join(
        f"<mark>{escape(part)}</mark>" if _words(part) == [above["word"]] else escape(part)
        for part in re.split(f"((?:{WORD.pattern}|\u0301)+)", text)
    )
    gloss, note = above["gloss"], ""
    if pointer := gloss.get("pointer"):
        note = f"{escape(pointer['text'])} ({escape(SOURCE_NAMES[pointer['source']])}) {escape(pointer['target'])} — "
    return (
        f"<blockquote lang='uk'>{marked}</blockquote><p class='wc-gloss' lang='uk'>{escape(gloss['lemma'])} — "
        f"{note}{escape(gloss['definition'])} ({escape(SOURCE_NAMES[gloss['source']])})</p>"
    )


def _sense_item_html(sense: dict[str, Any]) -> str:
    qualifier = f"<em class='wc-gov'>{escape(sense['qualifier'])}</em> " if sense.get("qualifier") else ""
    num = sense.get("number")
    val_attr = f" value='{int(num)}'" if isinstance(num, int) else ""
    ref_html = _cross_ref_html(sense)
    return f"<li{val_attr}>{qualifier}{escape(sense['definition'])}{ref_html}</li>"


def _linked_forms_meta(
    headword: str,
    lesson: int | None,
    linked_forms: list[dict[str, Any]] | None,
) -> tuple[str, str, str, str, list[str], str]:
    """Return `(anchors_html, forms_display, data_forms, data_form_ids, extra_search_terms, data_lessons)`."""
    items = linked_forms or []
    seen_words: list[str] = []
    form_ids: list[str] = []
    anchors: list[str] = []
    lesson_vals: list[str] = [str(lesson) if lesson is not None else "none"]
    for item in items:
        word = str(item.get("word") or "").strip()
        cid = str(item.get("card_id") or "").strip()
        if word and word not in seen_words:
            seen_words.append(word)
        if cid and cid not in form_ids:
            form_ids.append(cid)
            anchors.append(f"<span id='{escape(cid)}' class='wc-form-anchor' aria-hidden='true'></span>")
        fl = item.get("lesson")
        fl_str = str(fl) if fl is not None else "none"
        if fl_str not in lesson_vals:
            lesson_vals.append(fl_str)
    forms_display = ", ".join(seen_words)
    folded_forms = list(dict.fromkeys([normalize_key(headword), *(normalize_key(w) for w in seen_words)]))
    data_forms = "|".join(f for f in folded_forms if f)
    data_form_ids = " ".join(form_ids)
    extra_search = [w.lower() for w in seen_words]
    return "".join(anchors), forms_display, data_forms, data_form_ids, extra_search, ",".join(lesson_vals)


def render_card(
    card: dict[str, Any],
    *,
    lesson: int | None = None,
    finished: bool | None = None,
    waiting_reasons: list[str] | None = None,
    collapsible_forms: bool = True,
    linked_forms: list[dict[str, Any]] | None = None,
    rendered_ids: set[str] | None = None,
) -> str:
    grammar = card["grammar"]
    publication = card["publication"]
    status = publication["status"]
    dic_info = card.get("identity", {}).get("dictionary") or {}
    dic_src = SOURCE_NAMES.get(dic_info.get("source") or "", "")

    facts: list[tuple[str, str]] = [("Частина мови", grammar["pos_label"])]
    name_kind = card.get("name_kind") or {}
    if name_kind:
        facts.append(("Власна назва", " ".join(filter(None, (name_kind["label"], name_kind.get("note"))))))
    if grammar.get("aspect_label"):
        facts.append(("Вид", grammar["aspect_label"]))
    if grammar.get("conjugation"):
        facts.append(("Дієвідміна", ", ".join(grammar["conjugation"])))
    if grammar.get("gender"):
        facts.append(("Рід", grammar["gender"]))
    if grammar.get("number"):
        facts.append(("Число", grammar["number"]))
    if grammar.get("animacy"):
        facts.append(("Істота / неістота", grammar["animacy"]))
    if grammar.get("pron_type"):
        facts.append(("Розряд", ", ".join(grammar["pron_type"])))
    if grammar.get("conj_type"):
        facts.append(("Тип", f"{grammar['conj_type']} сполучник"))
    profile = card["paradigm"]["profile"]
    if profile in ("invariable", "indeclinable"):
        facts.append(("Словозміна", card["paradigm"]["label"]))
    bound_partners = [p for p in card["aspect_partners"] if p["state"] == "bound"]
    partner_front_html = _partner_front_html(card, bound_partners, rendered_ids=rendered_ids)
    refl_obj = grammar.get("reflexive")
    refl_html_fact: str | None = None
    if isinstance(refl_obj, dict) and refl_obj.get("lemma") and (refl_obj.get("evidence") or refl_obj.get("card_id")):
        r_lemma = str(refl_obj["lemma"])
        r_cid = refl_obj.get("card_id")
        refl_html_fact = (
            f"<a href='#{escape(str(r_cid))}'>{escape(r_lemma)}</a>"
            if r_cid and (rendered_ids is None or str(r_cid) in rendered_ids)
            else escape(r_lemma)
        )

    anchors_html, forms_display, data_forms, data_form_ids, extra_search, data_lessons = _linked_forms_meta(
        card["headword"], lesson, linked_forms
    )
    if forms_display:
        facts.append(("Форми зі списку", forms_display))

    stress = " / ".join(r["reading"] for r in card["stress"]["readings"]) or card["headword"]
    if bound_partners and profile == "verb_paired":
        columns = sorted(
            card["paradigm"]["own_columns"] + card["paradigm"]["partner_columns"], key=lambda c: c["aspect"] != "imperf"
        )
        heads = []
        for column in columns:
            cell = column["sections"]["inf"][0]
            heads.append(stress_text(cell["forms"][0]) if cell["forms"] else escape(column["lemma"]))
        stress_line = " | ".join(heads)
    else:
        stress_line = escape(stress) if card["stress"]["state"] != "none" else escape(card["headword"])
    stress_src = _stress_source_label(card["stress"])

    display_headword, head_stress_state, head_stress_note = _headword_display(card["headword"], card.get("stress"))

    a1_view = (card.get("views") or {}).get("a1") or {}
    if lesson is None and "lesson" in a1_view:
        lesson = a1_view.get("lesson")
    chosen_sense_id = a1_view.get("sense_id")
    chosen_obj = (
        next((s for s in card.get("senses") or [] if s.get("sense_id") == chosen_sense_id), None)
        if chosen_sense_id
        else None
    )
    chosen_div_target = (
        _external_div_target(str(chosen_obj.get("definition") or ""), card["headword"])
        if chosen_obj is not None
        else None
    )
    chosen_ref = (chosen_obj.get("cross_reference") or {}) if chosen_obj is not None else {}
    div_ref_unresolved = bool(
        chosen_div_target is not None and (chosen_ref.get("status") != "resolved" or not chosen_ref.get("meanings"))
    )

    reasons_for_banner = list(waiting_reasons or [])
    if not reasons_for_banner and finished is not True:
        reasons_for_banner = list(publication["blockers"]) + list(publication["holds"])
    if div_ref_unresolved and "sense_reference_missing" not in reasons_for_banner:
        reasons_for_banner.append("sense_reference_missing")
    if finished is None:
        has_admitted = any(e.get("state") == "admitted" for e in card.get("examples") or [])
        ref_missing = bool(chosen_ref.get("status") == "missing") or div_ref_unresolved
        finished = status == "ready" and bool(chosen_sense_id) and not ref_missing and has_admitted

    if finished:
        banner = ""
    else:
        missing_text = "; ".join(escape(reason_text(r)) for r in reasons_for_banner) if reasons_for_banner else ""
        detail = f"<br>Причина: {missing_text}." if missing_text else ""
        banner_cls = "wc-blocked" if status == "blocked" else "wc-held"
        banner = f"<p class='wc-banner {banner_cls}'><strong>Очікує</strong> ({STATUS[status]}){detail}</p>"

    fact_html = "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in facts)
    if refl_html_fact:
        fact_html += f"<div><dt>Зворотна форма</dt><dd>{refl_html_fact}</dd></div>"

    senses = card["senses"]
    visible_senses = [s for s in senses if not s.get("candidate_only") or s["sense_id"] == chosen_sense_id]
    displayed_sense = chosen_obj if chosen_obj is not None else (visible_senses[0] if visible_senses else None)
    shared_sense_html = _shared_sense_notice_html(card, displayed_sense, bound_partners, rendered_ids=rendered_ids)
    gov_all = (card.get("dictionary_header") or {}).get("government", [])
    labels = [item["label"] for item in (card.get("dictionary_header") or {}).get("labels") or []]
    label_html = f"<p class='wc-labels'>Позначка словника: <em>{escape(' '.join(labels))}</em></p>" if labels else ""
    redirect_audit_row = ""
    if visible_senses:
        chosen = (
            next((s for s in visible_senses if s["sense_id"] == chosen_sense_id), None) if chosen_sense_id else None
        )
        if chosen is not None:
            others = [s for s in visible_senses if s["sense_id"] != chosen_sense_id]
            qualifier = f"<em class='wc-gov'>{escape(chosen['qualifier'])}</em> " if chosen.get("qualifier") else ""
            if chosen_div_target is not None:
                ref = chosen.get("cross_reference") if isinstance(chosen.get("cross_reference"), dict) else None
                meanings = (ref or {}).get("meanings") or []
                if meanings:
                    ref_src = _human_source_label(str(meanings[0].get("source") or meanings[0]["source_label"]))
                    ref_src_html = f" <span class='wc-ref-src'>({escape(ref_src)})</span>" if ref_src else ""
                    sense_html = (
                        f"<h3>Значення для уроку</h3>{label_html}"
                        f"<div class='wc-lesson-sense' data-redirect-lead='resolved'>"
                        f"<p class='wc-lesson-def'>{qualifier}"
                        f"{'<br>'.join(escape(str(m['definition'])) for m in meanings)}</p>"
                        f"<p class='wc-ref-def'>{escape(chosen['definition'])}{ref_src_html}</p>"
                        f"</div>"
                    )
                    origin_src = dic_src or "словник"
                    target_src = ref_src or "словник"
                    target_label = str(meanings[0].get("target") or chosen_div_target)
                    redirect_audit_row = (
                        f"<li data-check='redirect-sense' data-citations='2'>"
                        f"Переадресація значення: «{escape(chosen['definition'])}» ({escape(origin_src)}) "
                        f"→ «{escape(target_label)}» ({escape(target_src)}).</li>"
                    )
                else:
                    missing_target = str(chosen_div_target)
                    sense_html = (
                        f"<h3>Значення для уроку</h3>{label_html}"
                        f"<div class='wc-lesson-sense' data-redirect-lead='unresolved'>"
                        f"<p class='wc-ref-def'>{qualifier}{escape(chosen['definition'])}</p>"
                        f"</div>"
                    )
                    origin_src = dic_src or "словник"
                    redirect_audit_row = (
                        f"<li data-check='redirect-sense' data-citations='1'>"
                        f"Переадресація значення: «{escape(chosen['definition'])}» ({escape(origin_src)}) — "
                        f"цільову статтю «{escape(missing_target)}» не знайдено.</li>"
                    )
            else:
                sense_html = (
                    f"<h3>Значення для уроку</h3>{label_html}"
                    f"<div class='wc-lesson-sense'><p>{qualifier}{escape(chosen['definition'])}</p>"
                    f"{_cross_ref_html(chosen)}</div>"
                )
            if others:
                common_others = [s for s in others if not _is_rare_or_historical_sense(s)]
                rare_others = [s for s in others if _is_rare_or_historical_sense(s)]
                if common_others:
                    other_items = "".join(_sense_item_html(s) for s in common_others)
                    sense_html += (
                        f"<h4 class='wc-other-head'>Інші словникові значення</h4>"
                        f"<ol class='wc-senses wc-other-senses'>{other_items}</ol>"
                    )
                if rare_others:
                    rare_items = "".join(_sense_item_html(s) for s in rare_others)
                    sense_html += (
                        f"<details class='wc-rare-senses'>"
                        f"<summary>Рідкісні та історичні значення ({len(rare_others)})</summary>"
                        f"<ol class='wc-senses wc-other-senses'>{rare_items}</ol></details>"
                    )
        else:
            common_senses = [s for s in visible_senses if not _is_rare_or_historical_sense(s)]
            rare_senses = [s for s in visible_senses if _is_rare_or_historical_sense(s)]
            sense_html = f"<h3>Словникові значення</h3>{label_html}"
            if common_senses:
                items = "".join(_sense_item_html(s) for s in common_senses)
                sense_html += f"<ol class='wc-senses'>{items}</ol>"
            if rare_senses:
                rare_items = "".join(_sense_item_html(s) for s in rare_senses)
                sense_html += (
                    f"<details class='wc-rare-senses'>"
                    f"<summary>Рідкісні та історичні значення ({len(rare_senses)})</summary>"
                    f"<ol class='wc-senses wc-other-senses'>{rare_items}</ol></details>"
                )
    elif senses or name_kind:
        # A name needs no meaning. Bound «Док. до X» candidates stay hidden until an approved lesson decision chooses one with an example.
        sense_html = ""
    else:
        sense_html = "<h3>Значення</h3><p class='wc-unresolved'>Значення не прив'язано до словникової статті.</p>"

    gov_html = ""
    gov_rows = [escape(g["reading"] or g["frame"]) for g in gov_all]
    for sense in visible_senses:
        if governs(sense):
            gov_text = sense_government_text(sense)
            if gov_text:
                gov_rows.append(f"{sense['number']}: {escape(gov_text)}")
    if gov_rows:
        gov_html = "<h3>Керування</h3><ul>" + "".join(f"<li>{row}</li>" for row in gov_rows) + "</ul>"

    if profile == "verb_paired":
        raw_forms = render_verb(card["paradigm"])
        if collapsible_forms:
            forms_block = (
                f"<details class='wc-forms'><summary>Форми слова</summary>"
                f"<section class='wc-paradigm'>{raw_forms}</section></details>"
            )
        else:
            forms_block = f"<h3>Форми</h3><section class='wc-paradigm'>{raw_forms}</section>"
    elif profile == "nominal":
        raw_forms = render_nominal(card["paradigm"])
        if card["paradigm"].get("number") == "pluralia_tantum":
            raw_forms += "<p>Множинний іменник: форм однини немає.</p>"
        if collapsible_forms:
            forms_block = (
                f"<details class='wc-forms'><summary>Форми слова</summary>"
                f"<section class='wc-paradigm'>{raw_forms}</section></details>"
            )
        else:
            forms_block = f"<h3>Форми</h3><section class='wc-paradigm'>{raw_forms}</section>"
    elif profile == "withheld":
        forms_block = (
            f"<h3>Форми</h3><section class='wc-paradigm'>"
            f"<p class='wc-unresolved'>Таблиці форм немає: {escape(withheld_reason(card))}.</p></section>"
        )
    else:
        cell = card["paradigm"]["cells"][0]
        forms_block = (
            f"<h3>Форми</h3><section class='wc-paradigm'>"
            f"<p>{escape(card['paradigm']['label'])}: {render_cell(cell)[4:-5]}</p></section>"
        )

    examples_html = ""
    audit_examples: list[str] = []
    admitted_examples = [ex for ex in card["examples"] if ex.get("state") == "admitted"]
    if admitted_examples:
        heading = "Приклади" if len(admitted_examples) > 1 else "Приклад"
        blocks: list[str] = []
        for example in admitted_examples:
            shown_text = display_text(example["text"])
            human_src = _human_example_source(example)
            audit_src = _human_example_source(example, include_original_title=True)
            lit_note = " · літературний приклад" if example.get("label") == "literature" else ""
            credit = escape(human_src)
            if (example.get("passage") or {}).get("table") == "tatoeba":
                url = f"https://tatoeba.org/uk/sentences/show/{int(example['passage']['id'])}"
                credit = f"<a href='{url}'>{credit}</a>"
            blocks.append(
                f"{_example_text_html(shown_text, example.get('above_level'))}"
                f"<p class='wc-credits'>{credit}{lit_note}</p>"
            )
            audit_examples.append(f"<li>Приклад: {escape(audit_src)}; перевірив другий читач.</li>")
        examples_html = f"<h3>{heading}</h3>" + "".join(blocks)
    else:
        pending = [reason_text(n) for n in publication["notices"] if n.startswith("example_")]
        if pending and not name_kind:
            text = "; ".join(dict.fromkeys(pending))
            examples_html = f"<h3>Приклад</h3><p class='wc-unresolved'>{escape(text[0].upper() + text[1:])}.</p>"

    # One closed `Перевірка` block at the end of the card, in plain reader-friendly Ukrainian.
    audit_rows: list[str] = []
    if dic_src:
        audit_rows.append(f"<li>Словник: {escape(dic_src)}.</li>")
    partner_ref_obj = (
        displayed_sense.get("partner_ref")
        if isinstance(displayed_sense, dict) and isinstance(displayed_sense.get("partner_ref"), dict)
        else None
    )
    if isinstance(partner_ref_obj, dict) and partner_ref_obj.get("target"):
        p_from_def = str(partner_ref_obj.get("from_definition") or f"Док. до {partner_ref_obj['target']}.")
        p_origin_src = dic_src or "словник"
        p_target_src = SOURCE_NAMES.get(str(partner_ref_obj.get("target_source") or ""), "словник")
        audit_rows.append(
            f"<li data-check='shared-partner-ref' data-citations='2'>"
            f"Спільна видова прив'язка: «{escape(p_from_def)}» ({escape(p_origin_src)}) "
            f"→ стаття «{escape(str(partner_ref_obj['target']))}» ({escape(p_target_src)}).</li>"
        )
    if redirect_audit_row:
        audit_rows.append(redirect_audit_row)
    audit_rows.append(f"<li>Форми: ВЕСУМ; наголос: {escape(stress_src)}.</li>")
    name_sources = [str(name_kind[key]) for key in ("source", "note_source") if name_kind.get(key)]
    if name_sources:
        audit_rows.append(f"<li>Вид власної назви: {escape('; '.join(name_sources))}.</li>")
    if head_stress_note:
        audit_rows.append(f"<li data-check='headword-stress'>{escape(head_stress_note)}</li>")
    cell_unres_notes, source_disagreements = _collect_cell_audit_notes(card["paradigm"])
    if cell_unres_notes:
        audit_rows.append(
            f"<li data-check='form-stress'>Форми без підтвердженого наголосу: "
            f"{escape('; '.join(cell_unres_notes))}.</li>"
        )
    for d_note in source_disagreements:
        audit_rows.append(f"<li data-check='source-norm'>{escape(d_note)}</li>")
    missing_refs = [
        str(item["target"])
        for s in senses
        if isinstance(s.get("cross_reference"), dict)
        for item in s["cross_reference"].get("not_shown") or []
    ]
    if missing_refs:
        audit_rows.append(
            f"<li data-check='missing-cross-ref'>Нерозв'язані перехресні посилання: "
            f"{escape(', '.join(dict.fromkeys(missing_refs)))}.</li>"
        )
    if isinstance(refl_obj, dict) and refl_obj.get("evidence"):
        r_src = _human_source_label(str(refl_obj.get("source") or ""))
        audit_rows.append(
            f"<li data-check='reflexive-link'>Зворотна форма «{escape(str(refl_obj['lemma']))}»: "
            f"підтверджено за джерелом ({escape(r_src or 'словник')}).</li>"
        )
    if a1_view.get("decision") or chosen_sense_id:
        audit_rows.append("<li>Значення для уроку: перевірив другий читач.</li>")
    audit_rows.extend(audit_examples)
    withheld = card.get("withheld") or []
    if withheld:
        variant_notes = ", ".join(_withheld_entry_text(w, pos=str(grammar.get("pos") or "")) for w in withheld)
        audit_rows.append(f"<li>Ненормативні або рідковживані варіанти (не показано): {escape(variant_notes)}.</li>")
    if not finished and reasons_for_banner:
        plain_reasons = "; ".join(dict.fromkeys(reason_text(r) for r in reasons_for_banner))
        audit_rows.append(f"<li>Причина очікування: {escape(plain_reasons)}.</li>")
    audit = f"<details class='wc-audit'><summary>Перевірка</summary><ul>{''.join(audit_rows)}</ul></details>"

    state_key = "finished" if finished else "waiting"
    lesson_attr = str(lesson) if lesson is not None else "none"
    # Recompute lesson list if lesson was populated from views.a1 after facts construction.
    if lesson_attr not in data_lessons.split(","):
        data_lessons = ",".join([lesson_attr, *[x for x in data_lessons.split(",") if x and x != "none"]])
    search_parts = [card["headword"].lower(), grammar["pos_label"], _lesson_label(lesson).lower(), *extra_search]
    search_blob = " ".join(p for p in search_parts if p)
    state_badge = "Готова" if finished else "Очікує"
    badge_cls = "wc-pill-ready" if finished else "wc-pill-waiting"

    return (
        f"<article class='wc-entry wc-state-{state_key}' id='{escape(card['card_id'])}' lang='uk' "
        f"data-state='{state_key}' data-lesson='{lesson_attr}' data-lessons='{escape(data_lessons)}' "
        f"data-forms='{escape(data_forms)}' data-form-ids='{escape(data_form_ids)}' "
        f"data-search='{escape(search_blob)}'>"
        f"{anchors_html}"
        f"<div class='wc-head'><h2 data-stress-state='{head_stress_state}'>{escape(display_headword)}</h2>"
        f"<span class='wc-pills'><span class='wc-pill'>{escape(_lesson_label(lesson))}</span>"
        f"<span class='wc-pill {badge_cls}'>{state_badge}</span></span></div>"
        f"<p class='wc-kind'>Наголос: {stress_line}</p>{partner_front_html}{shared_sense_html}{banner}"
        f"<dl class='wc-facts'>{fact_html}</dl>{sense_html}{gov_html}"
        f"{forms_block}{examples_html}{audit}</article>"
    )


def render_waiting_entry(
    item: dict[str, Any],
    *,
    linked_forms: list[dict[str, Any]] | None = None,
) -> str:
    """Render an uncompiled waiting entry (phrase, proper name, ambiguous entry, or refusal)."""
    word = str(item["word"])
    lesson = item.get("lesson")
    lesson_attr = str(lesson) if lesson is not None else "none"
    kind_uk = KIND_LABELS.get(item.get("kind") or "word", "слово")
    pos_uk = POS_LABELS_UK.get(item.get("teaching_pos") or "", "")
    reasons = item.get("reasons") or []
    missing_text = "; ".join(escape(reason_text(r)) for r in reasons) if reasons else "картка ще не зібрана"
    facts: list[tuple[str, str]] = [("Тип запису", kind_uk)]
    if pos_uk:
        facts.append(("Частина мови", pos_uk))
    anchors_html, forms_display, data_forms, data_form_ids, extra_search, data_lessons = _linked_forms_meta(
        word, lesson, linked_forms
    )
    if forms_display:
        facts.append(("Форми зі списку", forms_display))
    fact_html = "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in facts)
    item_stress = item.get("stress") if isinstance(item.get("stress"), dict) else None
    display_word, head_stress_state, head_stress_note = _headword_display(word, item_stress)
    audit_items = ["<li>Запис зі списку слів курсу A1.</li>"]
    if item_stress is not None:
        if head_stress_note:
            audit_items.append(f"<li data-check='phrase-stress'>{escape(head_stress_note)}</li>")
        elif item_stress.get("state") == "marked":
            audit_items.append(
                f"<li data-check='phrase-stress'>Наголос: {escape(_stress_source_label(item_stress))}.</li>"
            )
        elif item_stress.get("state") == "none":
            audit_items.append(
                "<li data-check='phrase-stress'>Наголос: односкладові слова (наголос не ставиться).</li>"
            )
    audit_items.append(f"<li>Причина очікування: {missing_text}.</li>")
    audit = f"<details class='wc-audit'><summary>Перевірка</summary><ul>{''.join(audit_items)}</ul></details>"
    search_parts = [word.lower(), kind_uk, pos_uk, _lesson_label(lesson).lower(), *extra_search]
    search_blob = " ".join(p for p in search_parts if p).strip()
    return (
        f"<article class='wc-entry wc-state-waiting' id='{escape(item['card_id'])}' lang='uk' "
        f"data-state='waiting' data-lesson='{lesson_attr}' data-lessons='{escape(data_lessons)}' "
        f"data-forms='{escape(data_forms)}' data-form-ids='{escape(data_form_ids)}' "
        f"data-search='{escape(search_blob)}'>"
        f"{anchors_html}"
        f"<div class='wc-head'><h2 data-stress-state='{head_stress_state}'>{escape(display_word)}</h2>"
        f"<span class='wc-pills'><span class='wc-pill'>{escape(_lesson_label(lesson))}</span>"
        f"<span class='wc-pill wc-pill-waiting'>Очікує</span></span></div>"
        f"<p class='wc-banner wc-held'><strong>Очікує</strong><br>Причина: {missing_text}.</p>"
        f"<dl class='wc-facts'>{fact_html}</dl>{audit}</article>"
    )


EXTRA_CSS = """
body { font-family: system-ui, sans-serif; max-width: 64rem; margin: 0 auto; padding: 1rem; line-height: 1.45; }
table { border-collapse: collapse; } th, td { border: 1px solid #bbb; vertical-align: top; }
thead th { background: #f2f2f2; } .wc-absent { text-align: center; }
.wc-unresolved, .wc-flag { color: #8a1f11; } .wc-banner { padding: .5rem .75rem; border-radius: .25rem; }
.wc-ready { background: #e6f4ea; } .wc-held { background: #fff4e0; } .wc-blocked { background: #fde8e6; }
.wc-gov { font-style: italic; } blockquote { margin: .5rem 0; padding-left: .75rem; border-left: 3px solid #999; }
.wc-entry { content-visibility: auto; contain-intrinsic-size: auto 220px; }
.wc-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .5rem; }
.wc-pills { display: inline-flex; gap: .35rem; flex-wrap: wrap; }
.wc-pill { font-size: .8rem; padding: .1rem .45rem; border-radius: .25rem; border: 1px solid #888; }
.wc-pill-ready { background: #e6f4ea; border-color: #2e7d32; }
.wc-pill-waiting { background: #fff4e0; border-color: #b26a00; }
.wc-src { color: #444; font-weight: 400; }
.wc-lesson-sense { font-size: 1.2rem; font-weight: 500; line-height: 1.5; margin: .3rem 0 .5rem; padding: .5rem .75rem; background: #f4f8f4; border-left: 3px solid #2e7d32; }
.wc-lesson-sense > p:first-child { margin: 0; }
.wc-other-head { font-size: .92rem; color: #555; margin: .6rem 0 .2rem; font-weight: 600; }
.wc-other-senses { font-size: .86rem; color: #444; margin-top: .2rem; }
.wc-ref-def { font-size: .92rem; font-weight: 400; color: #333; margin: .35rem 0 0; padding-left: .6rem; border-left: 2px solid #bbb; }
.wc-ref-src { color: #666; font-size: .85em; }
.wc-top-reasons { font-size: .95rem; color: #333; margin: .25rem 0 .6rem; }
.wc-forms { margin: .6rem 0; border: 1px solid #ccc; border-radius: .25rem; padding: .3rem .7rem; }
.wc-forms > summary { cursor: pointer; font-weight: 600; padding: .2rem 0; }
.wc-partner-front { margin: .25rem 0 .5rem; padding: .3rem .6rem; background: #eef4ff; border-left: 3px solid #1d4ed8; border-radius: .2rem; font-size: .95rem; overflow-wrap: anywhere; }
.wc-shared-sense { margin: .25rem 0 .5rem; padding: .35rem .6rem; background: #f3f6fb; border-left: 3px solid #3b6ea5; border-radius: .2rem; font-size: .95rem; overflow-wrap: anywhere; }
.wc-partner-link { font-weight: 600; color: #1d4ed8; text-decoration: underline; }
.wc-advanced-forms, .wc-rare-senses { margin: .5rem 0; border: 1px dashed #aaa; border-radius: .25rem; padding: .25rem .6rem; background: #fafafa; }
.wc-advanced-forms > summary, .wc-rare-senses > summary { cursor: pointer; font-weight: 600; font-size: .92rem; color: #444; padding: .2rem 0; }
.wc-controls { position: sticky; top: 0; background: #fff; padding: .6rem 0; border-bottom: 1px solid #ccc; display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; z-index: 2; }
.wc-controls input[type='search'] { flex: 1 1 14rem; padding: .35rem .55rem; font-size: 1rem; border: 1px solid #888; border-radius: .25rem; }
.wc-controls select { padding: .35rem .45rem; font-size: .95rem; border: 1px solid #888; border-radius: .25rem; background: #fff; }
.wc-filters { display: inline-flex; gap: .3rem; flex-wrap: wrap; }
.wc-filters button { padding: .35rem .65rem; font-size: .9rem; border: 1px solid #888; border-radius: .25rem; background: #f7f7f7; cursor: pointer; }
.wc-filters button[aria-pressed='true'] { background: #1d4ed8; color: #fff; border-color: #1d4ed8; }
.wc-shown { font-size: .9rem; color: #333; margin-left: auto; }
.wc-empty { padding: 1.5rem 0; font-style: italic; color: #555; }
.wc-form-anchor { display: inline; }
"""

BROWSE_JS = """
(function () {
  var search = document.getElementById('wc-search');
  var lesson = document.getElementById('wc-lesson');
  var buttons = Array.prototype.slice.call(document.querySelectorAll('.wc-filters button[data-filter]'));
  var shown = document.getElementById('wc-shown');
  var empty = document.getElementById('wc-empty');
  var cards = Array.prototype.slice.call(document.querySelectorAll('#wc-list > article.wc-entry'));
  var total = cards.length;
  var activeFilter = 'finished';

  function fold(s) {
    return (s || '').replace(/\\u0301/g, '').replace(/[’ʼ`]/g, "'").trim().toLowerCase();
  }

  var byTarget = {};
  var index = cards.map(function (el) {
    var lessonList = (el.getAttribute('data-lessons') || el.getAttribute('data-lesson') || 'none').split(',');
    var item = {
      el: el,
      id: el.id || '',
      state: el.getAttribute('data-state') || 'waiting',
      lessons: lessonList,
      text: fold(el.getAttribute('data-search') || '')
    };
    if (item.id) byTarget[item.id] = item;
    var fids = (el.getAttribute('data-form-ids') || '').split(' ');
    for (var i = 0; i < fids.length; i++) {
      if (fids[i] && !byTarget[fids[i]]) byTarget[fids[i]] = item;
    }
    var forms = (el.getAttribute('data-forms') || '').split('|');
    for (var j = 0; j < forms.length; j++) {
      var fk = fold(forms[j]);
      if (fk && !byTarget[fk]) byTarget[fk] = item;
    }
    return item;
  });

  function apply() {
    var q = fold(search ? search.value : '');
    var lv = lesson ? lesson.value : 'all';
    var visible = 0;
    for (var i = 0; i < index.length; i++) {
      var item = index[i];
      var okState = activeFilter === 'all' || item.state === activeFilter;
      var okLesson = lv === 'all' || item.lessons.indexOf(lv) !== -1;
      var okQuery = !q || item.text.indexOf(q) !== -1;
      var show = okState && okLesson && okQuery;
      item.el.hidden = !show;
      if (show) visible++;
    }
    if (shown) shown.textContent = 'Показано ' + visible + ' із ' + total;
    if (empty) empty.hidden = visible > 0;
  }

  function followHash() {
    var raw = (window.location && window.location.hash) ? window.location.hash.slice(1) : '';
    if (!raw) return;
    var decoded = raw;
    try { decoded = decodeURIComponent(raw); } catch (e) {}
    var target = byTarget[decoded] || byTarget[fold(decoded)];
    if (!target) return;
    if (target.el.hidden) {
      activeFilter = 'all';
      buttons.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-filter') === 'all' ? 'true' : 'false'); });
      if (lesson) lesson.value = 'all';
      if (search) search.value = '';
      apply();
    }
    if (target.el.scrollIntoView) target.el.scrollIntoView();
  }

  buttons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      activeFilter = btn.getAttribute('data-filter') || 'all';
      buttons.forEach(function (b) { b.setAttribute('aria-pressed', b === btn ? 'true' : 'false'); });
      apply();
    });
  });
  if (search) search.addEventListener('input', apply);
  if (lesson) lesson.addEventListener('change', apply);
  if (window.addEventListener) window.addEventListener('hashchange', followHash);
  apply();
  followHash();
})();
"""


def _sort_key(
    finished: bool,
    lesson: int | None,
    word: str,
    card_id: str,
    plan_order: dict[int, dict[str, int]] | None = None,
) -> tuple[Any, ...]:
    plan_pos: int | None = None
    if lesson is not None and plan_order:
        plan_pos = (plan_order.get(lesson) or {}).get(normalize_key(word))
    return (
        0 if finished else 1,
        lesson is None,
        lesson if lesson is not None else 0,
        0 if plan_pos is not None else 1,
        plan_pos if plan_pos is not None else 0,
        _uk_sort_key(word),
        card_id,
    )


def _top_waiting_reasons(waiting_rows: list[dict[str, Any]], limit: int = 3) -> list[tuple[str, int]]:
    counts: Counter[str] = Counter()
    for row in waiting_rows:
        seen: set[str] = set()
        for code in row.get("reasons") or []:
            label = reason_text(str(code))
            if label not in seen:
                counts[label] += 1
                seen.add(label)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


def render_browse_page(
    compiled_cards: list[dict[str, Any]],
    waiting_rows: list[dict[str, Any]],
    summary: dict[str, Any],
    *,
    lessons: dict[str, int | None] | None = None,
    finished_ids: set[str] | None = None,
    plan_order: dict[int, dict[str, int]] | None = None,
    linked_forms: dict[str, list[dict[str, Any]]] | None = None,
) -> str:
    """Render one self-contained Ukrainian browse page with finished cards first and lesson order."""
    css = (ROOT / SITE_CSS).read_text() if (ROOT / SITE_CSS).exists() else ""
    lesson_map = lessons or {}
    forms_map = linked_forms or {}
    waiting_by_id = {row["card_id"]: row for row in waiting_rows}
    compiled_by_id = {card["card_id"]: card for card in compiled_cards}
    rendered_ids = set(compiled_by_id) | set(waiting_by_id)

    if finished_ids is None:
        finished_ids = {card["card_id"] for card in compiled_cards if card["card_id"] not in waiting_by_id}

    entries: list[tuple[tuple[Any, ...], str, int | None]] = []
    shown_forms_by_card: dict[str, list[dict[str, Any]]] = {}
    for card in compiled_cards:
        cid = card["card_id"]
        is_fin = cid in finished_ids
        lesson = lesson_map.get(cid, (card.get("views") or {}).get("a1", {}).get("lesson"))
        w_row = waiting_by_id.get(cid)
        w_reasons = w_row["reasons"] if w_row else None
        card_links = forms_map.get(cid)
        if card_links:
            shown_forms_by_card[cid] = card_links
        html = render_card(
            card,
            lesson=lesson,
            finished=is_fin,
            waiting_reasons=w_reasons,
            collapsible_forms=True,
            linked_forms=card_links,
            rendered_ids=rendered_ids,
        )
        entries.append((_sort_key(is_fin, lesson, card["headword"], cid, plan_order), html, lesson))

    for row in waiting_rows:
        cid = row["card_id"]
        if cid in compiled_by_id:
            continue
        lesson = row.get("lesson", lesson_map.get(cid))
        row_links = forms_map.get(cid)
        if row_links:
            shown_forms_by_card[cid] = row_links
        html = render_waiting_entry({**row, "lesson": lesson}, linked_forms=row_links)
        entries.append((_sort_key(False, lesson, row["word"], cid, plan_order), html, lesson))

    entries.sort(key=lambda item: item[0])
    total = len(entries)
    finished_count = sum(1 for item in entries if item[0][0] == 0)
    waiting_count = total - finished_count
    linked_forms_count = sum(len(items) for items in shown_forms_by_card.values())

    present_lessons = sorted(
        {
            *(item[2] for item in entries if item[2] is not None),
            *(f["lesson"] for items in shown_forms_by_card.values() for f in items if f.get("lesson") is not None),
        }
    )
    has_unassigned = any(item[2] is None for item in entries)
    lesson_options = ["<option value='all'>Усі уроки</option>"]
    for num in present_lessons:
        lesson_options.append(f"<option value='{num}'>Урок {num}</option>")
    if has_unassigned:
        lesson_options.append("<option value='none'>Без уроку</option>")

    if linked_forms_count > 0:
        summary_line = (
            f"Готових карток: {finished_count} із {total} · очікують: {waiting_count} "
            f"· пов'язаних форм: {linked_forms_count}."
        )
    else:
        summary_line = f"Готових карток: {finished_count} із {total} · очікують: {waiting_count}."
    top_reasons = _top_waiting_reasons(waiting_rows, limit=3)
    top_reasons_html = ""
    if top_reasons:
        joined = "; ".join(f"{escape(label)} ({count})" for label, count in top_reasons)
        top_reasons_html = f"<p class='wc-top-reasons'>Найчастіші причини очікування: {joined}.</p>"

    controls = (
        "<div class='wc-controls' role='search'>"
        "<label class='wc-sr-only' for='wc-search'>Пошук слова</label>"
        "<input id='wc-search' type='search' placeholder='Пошук слова або уроку…' autocomplete='off'>"
        "<div class='wc-filters' role='group' aria-label='Фільтр стану'>"
        f"<button type='button' data-filter='all' aria-pressed='false'>Усі ({total})</button>"
        f"<button type='button' data-filter='finished' aria-pressed='true'>Готові ({finished_count})</button>"
        f"<button type='button' data-filter='waiting' aria-pressed='false'>Очікують ({waiting_count})</button>"
        "</div>"
        "<label class='wc-sr-only' for='wc-lesson'>Показати слова уроку</label>"
        f"<select id='wc-lesson'>{''.join(lesson_options)}</select>"
        f"<span id='wc-shown' class='wc-shown' aria-live='polite'>Показано {finished_count} із {total}</span>"
        "</div>"
    )

    body_cards = "".join(item[1] for item in entries)
    return (
        "<!doctype html><html lang='uk'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>Словник A1</title><style>{css}{EXTRA_CSS}</style></head>"
        "<body class='word-card-preview'><h1 lang='uk'>Словник A1</h1>"
        f"<p class='wc-page-meta'>{escape(summary_line)}</p>{top_reasons_html}"
        f"{controls}"
        f"<main id='wc-list'>{body_cards}</main>"
        "<p id='wc-empty' class='wc-empty' hidden>Нічого не знайдено.</p>"
        f"<script>{BROWSE_JS}</script></body></html>"
    )


def render_page(
    cards: list[dict[str, Any]],
    receipt: dict[str, Any],
    *,
    lessons: dict[str, int | None] | None = None,
) -> str:
    """Render the owner preview HTML from committed records and receipt."""
    waiting_rows: list[dict[str, Any]] = []
    finished_ids: set[str] = set()
    lesson_map = lessons or {}
    for card in cards:
        pub = card["publication"]
        a1 = (card.get("views") or {}).get("a1") or {}
        has_sense = bool(a1.get("sense_id"))
        has_admitted = any(e.get("state") == "admitted" for e in card.get("examples") or [])
        if pub["status"] == "ready" and has_sense and has_admitted:
            finished_ids.add(card["card_id"])
        else:
            reasons: list[str] = []
            for code in list(pub.get("blockers") or []) + list(pub.get("holds") or []):
                if code not in reasons:
                    reasons.append(code)
            if not has_sense:
                reasons.append("sense_not_chosen")
            if not has_admitted:
                ex_notes = [
                    n
                    for n in pub.get("notices") or []
                    if n.startswith("example_") and n != "example_candidate_pending_admission"
                ]
                for note in ex_notes or ["example_unavailable"]:
                    if note not in reasons:
                        reasons.append(note)
            waiting_rows.append(
                {
                    "card_id": card["card_id"],
                    "word": card["headword"],
                    "pos": card["grammar"]["pos"],
                    "teaching_pos": card["grammar"]["pos"],
                    "kind": "word",
                    "lesson": lesson_map.get(card["card_id"], a1.get("lesson")),
                    "status": pub["status"],
                    "reasons": reasons,
                }
            )
    return render_browse_page(
        cards,
        waiting_rows,
        receipt,
        lessons=lesson_map,
        finished_ids=finished_ids,
        plan_order=parse_plan_word_order(ROOT),
    )
