"""Render self-contained Ukrainian HTML pages for v9 cards (no store reads, no network).

Every learner-facing label is Ukrainian; there is no English content and no audio.
Stress is a helper line, never inside the plain headword. A `—` appears only for a
proven structural absence; an unresolved cell says so and blocks publication.
Cards render in lesson order with finished cards first by default, with client-side
search, finished/waiting filter, lesson filter, and click-to-open paradigm tables so
a 1,440-card page stays responsive when opened directly from disk.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SITE_CSS = "site/src/styles/word-card-preview.css"
STATUS = {"ready": "Готова до публікації", "held": "Утримана до перевірки", "blocked": "Заблокована"}
KIND_LABELS = {"word": "слово", "phrase": "словосполучення", "name": "власна назва"}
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
}
REASONS = {
    "required_form_unresolved": "обов'язкову форму не підтверджено джерелами",
    "required_stress_unresolved": "наголос обов'язкової форми не підтверджено (не вгадуємо)",
    "attested_slot_stress_unresolved": "наголос засвідченої форми не підтверджено (не вгадуємо)",
    "impr_absence_unreviewed": "наказового способу немає в прив'язаній статті ВЕСУМ, обмеження не перевірено",
    "noun_number_restriction_unreviewed": (
        "форми множини ще не прив'язано до значень картки, а позначки «тільки одн.» немає для кожного значення"
    ),
    "held:meaning_form_link_unreviewed": "зв'язок значення і форм не перевірено",
    "held:dictionary_homonym_unbound": "у словнику кілька омонімів, і значення картки не прив'язано до жодного",
    "held:ulif_homonyms_unseparated": (
        "у словнику УМІФ два омоніми з різним наголосом, а СУМ-20 не показує, котрий із них на картці"
    ),
    "held:dictionary_partition_unresolved": "картку ще не прив'язано до відповідного омоніма словникової статті",
    "held:dictionary_entry_missing": "немає статті в дозволених словниках",
    "held:dictionary_pos_mismatch": "частина мови у словнику не збігається",
    "held:dictionary_sense_unparsed": "не вдалося розібрати одне зі значень словникової статті",
    "optional_stress_unresolved": "наголос необов'язкової форми не підтверджено",
    "sense_not_chosen": "не вибрано значення для уроку",
    "several_dictionary_entries": "у ВЕСУМ кілька словникових статей для цього слова, потрібне уточнення",
    "phrase_no_vesum_entry": "це словосполучення або вираз без окремої словникової статті ВЕСУМ",
    "proper_name_no_vesum_entry": "власна назва без прив'язаної статті ВЕСУМ",
    "proper_name_excluded": "власна назва не входить до загальномовного набору карток",
    "no_vesum_entry": "слово не прив'язано до статті ВЕСУМ",
    "decision_definition_digest_mismatch": "текст значення у словнику змінився після затвердження рішення",
    "decision_sense_missing": "вибраного значення більше немає у словниковій статті",
    "decision_review_not_independent": "вибір значення або прикладу має схвалити незалежна модель іншої родини",
    "decision_example_digest_mismatch": "контрольна сума прикладу не збігається з рішенням",
    "decision_entry_mismatch": "номер статті ВЕСУМ у рішенні не збігається з карткою",
    "decision_duplicate_card": "для цієї картки знайдено кілька суперечливих файлів рішень",
    "decision_passage_missing": "уривка з прикладом немає в корпусі підручників",
    "decision_passage_changed": "текст уривка підручника змінився після затвердження прикладу",
    "decision_passage_malformed": "некоректне посилання на уривок підручника в рішенні",
    "example_unavailable": "на картці немає схваленого прикладу",
    "example_candidate_pending_admission": (
        "кандидата прикладу не допущено: приклад на картці можливий лише з уривка підручника після незалежної перевірки"
    ),
    "example_admission_review_missing": "незалежний рецензент ще не схвалив вибраного прикладу",
    "example_admission_review_rejected": "незалежний рецензент відхилив вибраний приклад",
    "example_card_not_ready": "прикладу не допускаємо, доки картка не готова до публікації",
    "example_admission_review_reopened": (
        "приклад, його значення або зв'язок значення з формами змінено після перевірки, потрібна нова перевірка"
    ),
    "example_admission_review_not_independent": "рецензент прикладу не є незалежним",
    "example_in_excluded_scope": (
        "уривок не може бути джерелом прикладу: у ньому є вправа, завдання, правило або виправлення помилок"
    ),
    "example_outside_corpus": "уривок не належить до дозволеного корпусу підручників",
    "example_admission_passage_changed": "уривок підручника змінився після перевірки прикладу",
    "example_admission_text_not_verbatim": "текст прикладу не збігається дослівно з уривком підручника",
    "example_sentence_not_a1_readable": "приклад містить слова поза рівнем A1/A2",
    "example_sentence_too_long": "приклад задовгий для картки A1",
    "example_sentence_without_lexeme_form": "у прикладі немає форми цього слова",
    "example_sentence_fragment": "приклад є неповним фрагментом речення",
    "example_pupil_prompt": "приклад є питанням-завданням до учня",
    "held:meaning_form_link_unresolved": "повний набір форм цього омоніма не підтверджено",
    "held:homonym_ulif_entry_missing": "повний набір форм цього омоніма не підтверджено",
}
CELL_REASONS = {
    "ulif_slot_omitted": "у прив'язаній статті УМІФ немає цієї форми",
    "ulif_entry_missing": "немає статті УМІФ",
    "trie_only": "лише резервний словник наголосів",
    "ambiguous_homograph": "омографи з різним наголосом",
    "component_stress_unresolved": "наголос складника не підтверджено",
    "required_form_missing": "форму не засвідчено",
    "plural_unattested_unverified": "у прив'язаних статтях ВЕСУМ і УМІФ немає форм множини",
    "ulif_entry_unparsed": "стаття УМІФ без таблиці форм",
    "aspect_label_conflict": "вид у словнику УМІФ не збігається з ВЕСУМ",
    "pos_label_conflict": "частина мови у словнику УМІФ не збігається",
    "vesum_impr_absent": "немає в прив'язаних статтях ВЕСУМ і УМІФ",
    "impr_ulif_only": "є лише в прив'язаній статті УМІФ, немає в статті ВЕСУМ",
    "pluralia_tantum_unconfirmed": "не підтверджено як множинний іменник",
    "constituent_form_unresolved": "складник не засвідчено",
    "vesum_futr_synthetic_absent": "немає в прив'язаній статті ВЕСУМ",
}
SOURCE_NAMES = {
    "sum20_articles": "СУМ-20",
    "sum20_mirror_articles": "СУМ-20 (дзеркало slovnyk.me)",
    "slovnyk_me_entries": "ВТС (slovnyk.me)",
}
VERB_SECTIONS = (
    ("inf", "Інфінітив"),
    ("pres", "Теперішній час"),
    ("past", "Минулий час"),
    ("future", "Майбутній час"),
    ("pluperfect", "Давноминулий час"),
    ("conditional", "Умовний спосіб"),
    ("impr", "Наказовий спосіб"),
    ("adjp", "Дієприкметник"),
    ("advp", "Дієприслівник"),
    ("impers", "Безособова форма"),
)
GOVERNMENT_MARK = re.compile(r"(?<![\w-])(?:інфін\.|спол\.|дієсл\.)")
PERSON_ROWS = ("я", "ти", "він, вона, воно", "ми", "ви", "вони")


def reason_text(code: str) -> str:
    """Plain Ukrainian description for any waiting, hold, blocker, or refusal code."""
    if code in REASONS:
        return REASONS[code]
    prefix = code.split(":", 1)[0]
    if prefix in REASONS:
        return REASONS[prefix]
    if code.startswith("refusal:"):
        return "компілятор не зміг зібрати картку за правилами джерел"
    if code.startswith("error:"):
        return "під час складання картки сталася помилка"
    return code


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
                if ev.startswith("ulif_forms:"):
                    label = "УМІФ (ULIF)"
                elif ev == "stress_overrides":
                    label = "реєстр перевірених наголосів"
                elif ev.startswith("sum20_mirror_head:"):
                    label = "СУМ-20 (дзеркало slovnyk.me)"
                else:
                    label = ev
                if label not in sources:
                    sources.append(label)
        return ", ".join(sources) if sources else "УМІФ (ULIF)"
    if state.startswith("unresolved:"):
        reason = state.split(":", 1)[1]
        return f"не підтверджено ({CELL_REASONS.get(reason, reason)})"
    return "не підтверджено"


def _vesum_source_label(card: dict[str, Any]) -> str:
    ids = card.get("identity", {}).get("vesum_entry_ids") or []
    if ids:
        joined = ", ".join(f"#{eid}" for eid in ids)
        return f"ВЕСУМ ({joined})"
    ulif = card.get("identity", {}).get("ulif") or {}
    if ulif.get("state") == "bound" and ulif.get("ulif_entry_id"):
        return f"УМІФ (#{ulif['ulif_entry_id']})"
    dic_info = card.get("identity", {}).get("dictionary") or {}
    src = SOURCE_NAMES.get(dic_info.get("source") or "", "")
    return src or "словник"


def _ulif_source_label(card: dict[str, Any]) -> str:
    ulif = card.get("identity", {}).get("ulif") or {}
    entries = ulif.get("by_aspect") or [ulif]
    ids = [str(e["ulif_entry_id"]) for e in entries if e.get("state") == "bound" and e.get("ulif_entry_id")]
    if ids:
        return "УМІФ (" + ", ".join(f"#{i}" for i in ids) + ")"
    return "УМІФ (не прив'язано)"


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
            f'<td class="wc-unresolved"><span class="wc-flag">не підтверджено</span>'
            f"<small> {escape(CELL_REASONS.get(reason, reason))}</small></td>"
        )
    parts = []
    for index, form in enumerate(cell["forms"]):
        text = stress_text(form)
        if form["stress"]["state"].startswith("unresolved:"):
            reason = form["stress"]["state"].split(":", 1)[1]
            text += (
                f" <small class='wc-flag'>наголос не підтверджено: {escape(CELL_REASONS.get(reason, reason))}</small>"
            )
        if form.get("condition"):
            text += f" <small>({escape(form['condition'])})</small>"
        if index:
            text = "<small>або</small> " + text
        parts.append(text)
    return "<td>" + "<br>".join(parts) + "</td>"


def _table(caption: str, head: list[str], rows: list[tuple[str, list[dict[str, Any] | None]]]) -> str:
    if not any(
        any(
            c is not None and not (c["obligation"] == "optional" and c["form_state"].startswith("unresolved:"))
            for c in cells
        )
        for _, cells in rows
    ):
        return ""
    th = "".join(f"<th scope='col'>{escape(h)}</th>" for h in head)
    body = "".join(
        f"<tr><th scope='row'>{escape(label)}</th>{''.join(render_cell(c) for c in cells)}</tr>"
        for label, cells in rows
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

    html = []
    for key, title in VERB_SECTIONS:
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
            html.append(_table(title, head, rows))
            continue
        if key == "impr":
            rows = [
                (label, [by_label(section(c, "impr_synthetic"), label) for c in pair]) for label in ("ти", "ми", "ви")
            ]
            rows += [
                (label, [by_label(section(c, "impr_analytical"), label) for c in pair])
                for label in ("він, вона, воно", "вони")
            ]
            html.append(_table(title, heads, rows))
            continue
        labels: list[str] = []
        for column in pair:
            for cell in section(column, key):
                if cell["label"] not in labels:
                    labels.append(cell["label"])
        rows = [(label, [by_label(section(c, key), label) for c in pair]) for label in labels]
        html.append(_table(title, heads, rows))
    return "".join(html)


def render_nominal(paradigm: dict[str, Any]) -> str:
    table = paradigm["table"]
    keys = [c["key"] for c in table["columns"]]
    head = [c["label"] for c in table["columns"]]
    labels = [cell["label"] for cell in table["cells"][keys[0]]]
    rows = [
        (label, [next((c for c in table["cells"][k] if c["label"] == label), None) for k in keys]) for label in labels
    ]
    return _table("Відмінювання", head, rows)


def governs(sense: dict[str, Any]) -> bool:
    """A sense whose qualifier prints government: a case frame, an infinitive, a clause or a verb form."""
    return bool(sense["government"]) or bool(GOVERNMENT_MARK.search(sense["qualifier"]))


def withheld_reason(card: dict[str, Any]) -> str:
    """The recorded conflict of a withheld homonym card, stated once in Ukrainian."""
    conflict = (card.get("homonym") or {}).get("meaning_form_conflict") or {}
    if conflict.get("kind") == "printed_genitive_not_in_vesum_entry":
        found = ", ".join(conflict["vesum_genitive_singular"]) or "жодної форми"
        return (
            f"словник подає скорочений запис родового відмінка «{conflict['printed']}», "
            f"а спільна стаття ВЕСУМ має лише форму «{found}»"
        )
    if conflict.get("kind") == "ulif_animacy_differs_from_vesum_entry":
        ulif, vesum = ("істоту", "неістоту") if "істота" in conflict["ulif"] else ("неістоту", "істоту")
        return f"УМІФ подає цей омонім як {ulif}, а спільна стаття ВЕСУМ — як {vesum}"
    if card["paradigm"]["reason"] == "homonym_ulif_entry_missing":
        return "у словнику УМІФ немає статті для цього омоніма"
    reason = "held:" + str(card["paradigm"]["reason"])
    return reason_text(reason)


def homonym_mark(card: dict[str, Any]) -> str:
    """The dictionary homonym number as a superscript (коса¹), never part of the plain headword."""
    homonym = card.get("homonym")
    return f"<sup>{escape(homonym['key'])}</sup>" if homonym else ""


def _lesson_label(lesson: int | None) -> str:
    return f"Урок {lesson}" if lesson is not None else "Без уроку"


def _sense_item_html(sense: dict[str, Any]) -> str:
    qualifier = f"<em class='wc-gov'>{escape(sense['qualifier'])}</em> " if sense.get("qualifier") else ""
    num = sense.get("number")
    val_attr = f" value='{int(num)}'" if isinstance(num, int) else ""
    return f"<li{val_attr}>{qualifier}{escape(sense['definition'])}</li>"


def render_card(
    card: dict[str, Any],
    *,
    lesson: int | None = None,
    finished: bool | None = None,
    waiting_reasons: list[str] | None = None,
    collapsible_forms: bool = True,
) -> str:
    grammar = card["grammar"]
    publication = card["publication"]
    status = publication["status"]
    vesum_src = _vesum_source_label(card)
    dic_info = card.get("identity", {}).get("dictionary") or {}
    dic_src = SOURCE_NAMES.get(dic_info.get("source") or "", "")
    dic_ref = f"{dic_src} (#{dic_info['id']})" if dic_src and dic_info.get("id") else dic_src

    facts: list[tuple[str, str, str]] = [("Частина мови", grammar["pos_label"], vesum_src)]
    if grammar.get("aspect_label"):
        facts.append(("Вид", grammar["aspect_label"], vesum_src))
    if grammar.get("conjugation"):
        facts.append(("Дієвідміна", ", ".join(grammar["conjugation"]), f"Правопис 2019 § 115 · {vesum_src}"))
    if grammar.get("gender"):
        facts.append(("Рід", grammar["gender"], vesum_src))
    if grammar.get("number"):
        facts.append(("Число", grammar["number"], vesum_src))
    if grammar.get("animacy"):
        facts.append(("Істота / неістота", grammar["animacy"], vesum_src))
    if grammar.get("pron_type"):
        facts.append(("Розряд", ", ".join(grammar["pron_type"]), vesum_src))
    if grammar.get("conj_type"):
        facts.append(("Тип", f"{grammar['conj_type']} сполучник", vesum_src))
    profile = card["paradigm"]["profile"]
    if profile in ("invariable", "indeclinable"):
        facts.append(("Словозміна", card["paradigm"]["label"], vesum_src))
    bound_partners = [p for p in card["aspect_partners"] if p["state"] == "bound"]
    if bound_partners:
        partner_src = dic_ref or "словник"
        facts.append(("Видова пара", ", ".join(p["lemma"] for p in bound_partners), f"{partner_src} · ВЕСУМ"))
    if grammar.get("reflexive"):
        facts.append(("Зворотна форма", grammar["reflexive"]["lemma"], "ВЕСУМ"))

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

    a1_view = (card.get("views") or {}).get("a1") or {}
    if lesson is None and "lesson" in a1_view:
        lesson = a1_view.get("lesson")
    chosen_sense_id = a1_view.get("sense_id")

    reasons_for_banner = list(waiting_reasons or [])
    if not reasons_for_banner and finished is not True:
        reasons_for_banner = list(publication["blockers"]) + list(publication["holds"])
    if finished is None:
        has_admitted = any(e.get("state") == "admitted" for e in card.get("examples") or [])
        finished = status == "ready" and bool(chosen_sense_id) and has_admitted

    codes = [f"<li>Коди стану: <code>{escape(', '.join(reasons_for_banner))}</code></li>"] if reasons_for_banner else []
    if finished:
        banner = "<p class='wc-banner wc-ready'><strong>Готова картка</strong></p>"
    else:
        missing_text = "; ".join(escape(reason_text(r)) for r in reasons_for_banner) if reasons_for_banner else ""
        detail = f"<br>Чого бракує: {missing_text}." if missing_text else ""
        banner_cls = "wc-blocked" if status == "blocked" else "wc-held"
        banner = f"<p class='wc-banner {banner_cls}'><strong>Очікує</strong> ({STATUS[status]}){detail}</p>"

    fact_html = "".join(
        f"<div><dt>{escape(k)}</dt><dd>{escape(v)} <small class='wc-src'>({escape(s)})</small></dd></div>"
        for k, v, s in facts
    )

    senses = card["senses"]
    gov_all = (card.get("dictionary_header") or {}).get("government", [])
    labels = [item["label"] for item in (card.get("dictionary_header") or {}).get("labels") or []]
    label_html = f"<p class='wc-labels'>Позначка словника: <em>{escape(' '.join(labels))}</em></p>" if labels else ""
    if senses:
        chosen = next((s for s in senses if s["sense_id"] == chosen_sense_id), None) if chosen_sense_id else None
        if chosen is not None:
            others = [s for s in senses if s["sense_id"] != chosen_sense_id]
            qualifier = f"<em class='wc-gov'>{escape(chosen['qualifier'])}</em> " if chosen.get("qualifier") else ""
            sense_html = (
                f"<h3>Значення для уроку</h3>{label_html}"
                f"<p class='wc-lesson-sense'>{qualifier}{escape(chosen['definition'])}</p>"
                f"<p class='wc-credits'>Джерело: {escape(dic_ref or dic_src)}</p>"
            )
            if others:
                other_items = "".join(_sense_item_html(s) for s in others)
                sense_html += (
                    f"<h4>Інші значення словника</h4><ol class='wc-senses'>{other_items}</ol>"
                    f"<p class='wc-credits'>Джерело: {escape(dic_ref or dic_src)}</p>"
                )
        else:
            items = "".join(_sense_item_html(s) for s in senses)
            sense_html = (
                f"<h3>Значення словника</h3>{label_html}<ol class='wc-senses'>{items}</ol>"
                f"<p class='wc-credits'>Джерело: {escape(dic_ref or dic_src)}</p>"
            )
    else:
        sense_html = "<h3>Значення</h3><p class='wc-unresolved'>Значення не прив'язано до словникової статті.</p>"

    gov_html = ""
    gov_rows = [escape(g["reading"] or g["frame"]) for g in gov_all]
    gov_rows += [f"{sense['number']}: {escape(sense['qualifier'])}" for sense in senses if governs(sense)]
    if gov_rows:
        gov_src = f"<p class='wc-credits'>Джерело: {escape(dic_ref or dic_src)}</p>" if (dic_ref or dic_src) else ""
        gov_html = "<h3>Керування</h3><ul>" + "".join(f"<li>{row}</li>" for row in gov_rows) + f"</ul>{gov_src}"

    forms_source = f"Джерело форм: {vesum_src}; наголос: {_ulif_source_label(card)}"
    if profile == "verb_paired":
        raw_forms = render_verb(card["paradigm"])
        if collapsible_forms:
            forms_block = (
                f"<details class='wc-forms'><summary>Форми слова (відкрити таблицю)</summary>"
                f"<section class='wc-paradigm'>{raw_forms}</section>"
                f"<p class='wc-credits'>{escape(forms_source)}</p></details>"
            )
        else:
            forms_block = (
                f"<h3>Форми</h3><section class='wc-paradigm'>{raw_forms}</section>"
                f"<p class='wc-credits'>{escape(forms_source)}</p>"
            )
    elif profile == "nominal":
        raw_forms = render_nominal(card["paradigm"])
        if card["paradigm"].get("number") == "pluralia_tantum":
            raw_forms += "<p>Множинний іменник: форм однини немає.</p>"
        if collapsible_forms:
            forms_block = (
                f"<details class='wc-forms'><summary>Форми слова (відкрити таблицю)</summary>"
                f"<section class='wc-paradigm'>{raw_forms}</section>"
                f"<p class='wc-credits'>{escape(forms_source)}</p></details>"
            )
        else:
            forms_block = (
                f"<h3>Форми</h3><section class='wc-paradigm'>{raw_forms}</section>"
                f"<p class='wc-credits'>{escape(forms_source)}</p>"
            )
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
            f"<p class='wc-credits'>{escape(forms_source)}</p>"
        )

    examples_html = ""
    candidates: list[str] = []
    for example in card["examples"]:
        if example.get("state") == "admitted":
            sense = next((x for x in senses if x["sense_id"] == example["sense_id"]), None)
            number = f"Значення {sense['number']}. " if sense else ""
            examples_html += (
                f"<h3>Приклад</h3><blockquote lang='uk'>{escape(example['text'])}</blockquote>"
                f"<p class='wc-credits'>{number}Джерело: {escape(example['attribution'])}</p>"
            )
            passage = example["passage"]
            audit_example = (
                f"<li>Приклад допущено: уривок <code>{escape(passage['table'])}:{passage['id']} "
                f"[{passage['span'][0]}:{passage['span'][1]}]</code>, перевірка "
                f"<code>{escape(example['review']['id'])}</code> ({escape(example['review']['reviewer_model'])})</li>"
            )
            candidates.append(audit_example)
            continue
        cite = f" <cite>({escape(example['attribution'])})</cite>" if example.get("attribution") else ""
        reason = example["review"].get("reason", "")
        kind = "Словникова ілюстрація" if reason == "design_6a_passage_admission_required" else "Кандидат прикладу"
        candidates.append(
            f"<li>{kind} (на картці не показано): {escape(example['text'])}{cite} <code>{escape(reason)}</code></li>"
        )
    if not examples_html:
        pending = [reason_text(n) for n in publication["notices"] if n.startswith("example_")]
        if pending:
            text = "; ".join(pending)
            examples_html = f"<h3>Приклад</h3><p class='wc-unresolved'>{escape(text[0].upper() + text[1:])}.</p>"

    withheld = card.get("withheld") or []
    restrictions = card.get("restrictions") or []
    audit_rows = [
        f"<li>Ідентифікатор картки: <code>{escape(card['card_id'])}</code></li>",
        f"<li>Наголос: {escape(card['stress']['state'])}</li>",
        f"<li>Словник: <code>{escape(str(card['identity']['dictionary']))}</code></li>",
        *codes,
    ]
    for partner in card["aspect_partners"]:
        audit_rows.append(
            f"<li>Видова пара {escape(partner['lemma'])}: {escape(partner['state'])}, "
            f"<code>{escape(str(partner['evidence']))}</code>, Anna-500: "
            f"{escape(str(partner['anna_500_cross_check']))}</li>"
        )
    for restriction in restrictions:
        audit_rows.append(
            f"<li>Обмеження {escape(restriction['kind'])} для {escape(restriction['sense_id'])}: "
            f"<code>{escape(', '.join(restriction['evidence']))}</code></li>"
        )
    if withheld:
        audit_rows.append(
            "<li>Ненормативні варіанти ВЕСУМ (не показано): "
            + escape(", ".join(f"{w['plain']} ({w['reason']})" for w in withheld))
            + "</li>"
        )
    for note in publication["notices"]:
        audit_rows.append(f"<li>{escape(reason_text(note))} <code>{escape(note)}</code></li>")
    audit_rows += candidates
    audit = f"<details class='wc-audit'><summary>Джерела і перевірка</summary><ul>{''.join(audit_rows)}</ul></details>"

    state_key = "finished" if finished else "waiting"
    lesson_attr = str(lesson) if lesson is not None else "none"
    search_blob = f"{card['headword'].lower()} {grammar['pos_label']} {_lesson_label(lesson).lower()}"
    state_badge = "Готова" if finished else "Очікує"
    badge_cls = "wc-pill-ready" if finished else "wc-pill-waiting"

    return (
        f"<article class='wc-entry wc-state-{state_key}' id='{escape(card['card_id'])}' lang='uk' "
        f"data-state='{state_key}' data-lesson='{lesson_attr}' data-search='{escape(search_blob)}'>"
        f"<div class='wc-head'><h2>{escape(card['headword'])}{homonym_mark(card)}</h2>"
        f"<span class='wc-pills'><span class='wc-pill'>{escape(_lesson_label(lesson))}</span>"
        f"<span class='wc-pill {badge_cls}'>{state_badge}</span></span></div>"
        f"<p class='wc-kind'>Наголос: {stress_line} <small class='wc-src'>({escape(stress_src)})</small></p>{banner}"
        f"<dl class='wc-facts'>{fact_html}</dl>{sense_html}{gov_html}"
        f"{forms_block}{examples_html}{audit}</article>"
    )


def render_waiting_entry(item: dict[str, Any]) -> str:
    """Render an uncompiled waiting entry (phrase, proper name, ambiguous entry, or refusal)."""
    word = str(item["word"])
    lesson = item.get("lesson")
    lesson_attr = str(lesson) if lesson is not None else "none"
    kind_uk = KIND_LABELS.get(item.get("kind") or "word", "слово")
    pos_uk = POS_LABELS_UK.get(item.get("pos") or "", "")
    reasons = item.get("reasons") or []
    missing_text = "; ".join(escape(reason_text(r)) for r in reasons) if reasons else "картка ще не зібрана"
    facts = [("Тип запису", kind_uk, "реєстр слів A1")]
    if pos_uk:
        facts.append(("Частина мови", pos_uk, "реєстр слів A1"))
    if item.get("entry") is not None:
        facts.append(("Стаття ВЕСУМ", f"#{item['entry']}", "реєстр слів A1"))
    fact_html = "".join(
        f"<div><dt>{escape(k)}</dt><dd>{escape(v)} <small class='wc-src'>({escape(s)})</small></dd></div>"
        for k, v, s in facts
    )
    audit = (
        f"<details class='wc-audit'><summary>Джерела і перевірка</summary><ul>"
        f"<li>Ідентифікатор картки: <code>{escape(item['card_id'])}</code></li>"
        f"<li>Коди очікування: <code>{escape(', '.join(reasons))}</code></li>"
        f"</ul></details>"
    )
    search_blob = f"{word.lower()} {kind_uk} {pos_uk} {_lesson_label(lesson).lower()}".strip()
    return (
        f"<article class='wc-entry wc-state-waiting' id='{escape(item['card_id'])}' lang='uk' "
        f"data-state='waiting' data-lesson='{lesson_attr}' data-search='{escape(search_blob)}'>"
        f"<div class='wc-head'><h2>{escape(word)}</h2>"
        f"<span class='wc-pills'><span class='wc-pill'>{escape(_lesson_label(lesson))}</span>"
        f"<span class='wc-pill wc-pill-waiting'>Очікує</span></span></div>"
        f"<p class='wc-banner wc-held'><strong>Очікує</strong><br>Чого бракує: {missing_text}.</p>"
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
.wc-lesson-sense { font-size: 1.05rem; margin: .25rem 0 .4rem; padding: .4rem .6rem; background: #f4f8f4; border-left: 3px solid #2e7d32; }
.wc-forms { margin: .6rem 0; border: 1px solid #ccc; border-radius: .25rem; padding: .3rem .7rem; }
.wc-forms > summary { cursor: pointer; font-weight: 600; padding: .2rem 0; }
.wc-controls { position: sticky; top: 0; background: #fff; padding: .6rem 0; border-bottom: 1px solid #ccc; display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; z-index: 2; }
.wc-controls input[type='search'] { flex: 1 1 14rem; padding: .35rem .55rem; font-size: 1rem; border: 1px solid #888; border-radius: .25rem; }
.wc-controls select { padding: .35rem .45rem; font-size: .95rem; border: 1px solid #888; border-radius: .25rem; background: #fff; }
.wc-filters { display: inline-flex; gap: .3rem; flex-wrap: wrap; }
.wc-filters button { padding: .35rem .65rem; font-size: .9rem; border: 1px solid #888; border-radius: .25rem; background: #f7f7f7; cursor: pointer; }
.wc-filters button[aria-pressed='true'] { background: #1d4ed8; color: #fff; border-color: #1d4ed8; }
.wc-shown { font-size: .9rem; color: #333; margin-left: auto; }
.wc-empty { padding: 1.5rem 0; font-style: italic; color: #555; }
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
  var activeFilter = 'all';

  function fold(s) {
    return (s || '').replace(/\\u0301/g, '').replace(/[’ʼ`]/g, "'").trim().toLowerCase();
  }

  var index = cards.map(function (el) {
    return {
      el: el,
      state: el.getAttribute('data-state') || 'waiting',
      lesson: el.getAttribute('data-lesson') || 'none',
      text: fold(el.getAttribute('data-search') || '')
    };
  });

  function apply() {
    var q = fold(search ? search.value : '');
    var lv = lesson ? lesson.value : 'all';
    var visible = 0;
    for (var i = 0; i < index.length; i++) {
      var item = index[i];
      var okState = activeFilter === 'all' || item.state === activeFilter;
      var okLesson = lv === 'all' || item.lesson === lv;
      var okQuery = !q || item.text.indexOf(q) !== -1;
      var show = okState && okLesson && okQuery;
      item.el.hidden = !show;
      if (show) visible++;
    }
    if (shown) shown.textContent = 'Показано ' + visible + ' із ' + total;
    if (empty) empty.hidden = visible > 0;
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
  apply();
})();
"""


def _sort_key(finished: bool, lesson: int | None, word: str, card_id: str) -> tuple[Any, ...]:
    return (0 if finished else 1, lesson is None, lesson if lesson is not None else 0, word.lower(), card_id)


def render_browse_page(
    compiled_cards: list[dict[str, Any]],
    waiting_rows: list[dict[str, Any]],
    summary: dict[str, Any],
    *,
    lessons: dict[str, int | None] | None = None,
    finished_ids: set[str] | None = None,
) -> str:
    """Render one self-contained Ukrainian browse page with finished cards first and lesson order."""
    css = (ROOT / SITE_CSS).read_text() if (ROOT / SITE_CSS).exists() else ""
    lesson_map = lessons or {}
    waiting_by_id = {row["card_id"]: row for row in waiting_rows}
    compiled_by_id = {card["card_id"]: card for card in compiled_cards}

    if finished_ids is None:
        finished_ids = {card["card_id"] for card in compiled_cards if card["card_id"] not in waiting_by_id}

    entries: list[tuple[tuple[Any, ...], str, int | None]] = []
    for card in compiled_cards:
        cid = card["card_id"]
        is_fin = cid in finished_ids
        lesson = lesson_map.get(cid, (card.get("views") or {}).get("a1", {}).get("lesson"))
        w_row = waiting_by_id.get(cid)
        w_reasons = w_row["reasons"] if w_row else None
        html = render_card(card, lesson=lesson, finished=is_fin, waiting_reasons=w_reasons, collapsible_forms=True)
        entries.append((_sort_key(is_fin, lesson, card["headword"], cid), html, lesson))

    for row in waiting_rows:
        cid = row["card_id"]
        if cid in compiled_by_id:
            continue
        lesson = row.get("lesson", lesson_map.get(cid))
        html = render_waiting_entry({**row, "lesson": lesson})
        entries.append((_sort_key(False, lesson, row["word"], cid), html, lesson))

    entries.sort(key=lambda item: item[0])
    total = len(entries)
    finished_count = sum(1 for item in entries if item[0][0] == 0)
    waiting_count = total - finished_count

    present_lessons = sorted({item[2] for item in entries if item[2] is not None})
    has_unassigned = any(item[2] is None for item in entries)
    lesson_options = ["<option value='all'>Усі уроки</option>"]
    for num in present_lessons:
        lesson_options.append(f"<option value='{num}'>Урок {num}</option>")
    if has_unassigned:
        lesson_options.append("<option value='none'>Без уроку</option>")

    gen = ((summary.get("pins") or {}).get("sources_generation")) or ""
    gen_note = f" Генерація джерел: {escape(gen)}." if gen else ""
    summary_line = f"Усього записів: {total} · готових карток: {finished_count} · очікують: {waiting_count}."

    controls = (
        "<div class='wc-controls' role='search'>"
        "<label class='wc-sr-only' for='wc-search'>Пошук слова</label>"
        "<input id='wc-search' type='search' placeholder='Пошук слова або уроку…' autocomplete='off'>"
        "<div class='wc-filters' role='group' aria-label='Фільтр стану'>"
        f"<button type='button' data-filter='all' aria-pressed='true'>Усі ({total})</button>"
        f"<button type='button' data-filter='finished' aria-pressed='false'>Готові ({finished_count})</button>"
        f"<button type='button' data-filter='waiting' aria-pressed='false'>Очікують ({waiting_count})</button>"
        "</div>"
        "<label class='wc-sr-only' for='wc-lesson'>Фільтр уроку</label>"
        f"<select id='wc-lesson'>{''.join(lesson_options)}</select>"
        f"<span id='wc-shown' class='wc-shown' aria-live='polite'>Показано {total} із {total}</span>"
        "</div>"
    )

    body_cards = "".join(item[1] for item in entries)
    return (
        "<!doctype html><html lang='uk'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>Картки слів A1</title><style>{css}{EXTRA_CSS}</style></head>"
        "<body class='word-card-preview'><h1 lang='uk'>Картки слів A1</h1>"
        f"<p class='wc-page-meta'>{escape(summary_line)} Джерела: ВЕСУМ, УМІФ (ULIF), СУМ-20, ВТС.{gen_note}</p>"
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
                    "kind": "word",
                    "lesson": lesson_map.get(card["card_id"], a1.get("lesson")),
                    "status": pub["status"],
                    "reasons": reasons,
                }
            )
    return render_browse_page(cards, waiting_rows, receipt, lessons=lesson_map, finished_ids=finished_ids)
