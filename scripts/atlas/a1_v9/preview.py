"""Render the owner preview of v9 cards from canonical records only (no store reads).

Every learner-facing label is Ukrainian; there is no English content and the translation
toggle is off. Stress is a helper line, never inside the plain headword. A `—` appears
only for a proven structural absence; an unresolved cell says so and blocks publication.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SITE_CSS = "site/src/styles/word-card-preview.css"
STATUS = {"ready": "Готова до публікації", "held": "Утримана до перевірки", "blocked": "Заблокована"}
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
    "optional_stress_unresolved": "наголос необов'язкової форми не підтверджено",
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


def stress_text(form: dict[str, Any]) -> str:
    helper = form["stress"]
    if helper["state"] == "marked":
        return " / ".join(escape(r["reading"]) for r in helper["readings"])
    return escape(str(form["plain"]))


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
            head, rows = [], []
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
    html = _table("Відмінювання", head, rows)
    note = paradigm.get("plural_note")
    if isinstance(note, str) and note:
        html += f"<p class='wc-note'>{escape(note)}</p>"
    return html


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
        # The banner states the general hold; the placeholder states why.
        return "у словнику УМІФ немає статті для цього омоніма"
    reason = "held:" + str(card["paradigm"]["reason"])
    return REASONS.get(reason, reason)


def homonym_mark(card: dict[str, Any]) -> str:
    """The dictionary homonym number as a superscript (коса¹), never part of the plain headword."""
    homonym = card.get("homonym")
    return f"<sup>{escape(homonym['key'])}</sup>" if homonym else ""


def render_card(card: dict[str, Any]) -> str:
    grammar = card["grammar"]
    publication = card["publication"]
    status = publication["status"]
    facts = [("Частина мови", grammar["pos_label"])]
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
    if bound_partners:
        facts.append(("Видова пара", ", ".join(p["lemma"] for p in bound_partners)))
    # An unproven partner candidate (Anna-500 cross-check only) stays in the audit details.
    if grammar.get("reflexive"):
        facts.append(("Зворотна форма", grammar["reflexive"]["lemma"]))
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
    reasons = publication["blockers"] + publication["holds"]
    codes = [f"<li>Коди стану: <code>{escape(', '.join(reasons))}</code></li>"] if reasons else []
    banner = f"<p class='wc-banner wc-{status}'><strong>{STATUS[status]}</strong>"
    if reasons:
        # Learner-facing text is Ukrainian only (design §2.A); the reason codes are in the audit details.
        banner += "<br>" + "; ".join(escape(REASONS.get(r, r)) for r in reasons)
    banner += "</p>"
    fact_html = "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in facts)
    senses = card["senses"]
    gov_all = (card.get("dictionary_header") or {}).get("government", [])
    sense_html = ""
    if senses:
        items = []
        for sense in senses:
            # The qualifier is the dictionary's own text before the definition, printed verbatim.
            qualifier = f"<em class='wc-gov'>{escape(sense['qualifier'])}</em> " if sense["qualifier"] else ""
            items.append(f"<li>{qualifier}{escape(sense['definition'])}</li>")
        src = SOURCE_NAMES.get(card["identity"]["dictionary"]["source"], "")
        # Usage labels the article header prints for the whole homonym («діал.») apply to every sense.
        labels = [item["label"] for item in (card.get("dictionary_header") or {}).get("labels") or []]
        label_html = (
            f"<p class='wc-labels'>Позначка словника: <em>{escape(' '.join(labels))}</em></p>" if labels else ""
        )
        sense_html = (
            f"<h3>Значення</h3>{label_html}<ol class='wc-senses'>{''.join(items)}</ol>"
            f"<p class='wc-credits'>Джерело: {escape(src)}</p>"
        )
    else:
        sense_html = "<h3>Значення</h3><p class='wc-unresolved'>Значення не прив'язано до словникової статті.</p>"
    gov_html = ""
    # Each sense that prints government shows its whole verbatim qualifier, so no frame is clipped.
    gov_rows = [escape(g["reading"] or g["frame"]) for g in gov_all]
    gov_rows += [f"{sense['number']}: {escape(sense['qualifier'])}" for sense in senses if governs(sense)]
    if gov_rows:
        gov_html = "<h3>Керування</h3><ul>" + "".join(f"<li>{row}</li>" for row in gov_rows) + "</ul>"
    if profile == "verb_paired":
        forms_html = render_verb(card["paradigm"])
    elif profile == "nominal":
        forms_html = render_nominal(card["paradigm"])
        if card["paradigm"].get("number") == "pluralia_tantum":
            forms_html += "<p>Множинний іменник: форм однини немає.</p>"
    elif profile == "withheld":
        forms_html = f"<p class='wc-unresolved'>Таблиці форм немає: {escape(withheld_reason(card))}.</p>"
    else:
        cell = card["paradigm"]["cells"][0]
        forms_html = f"<p>{escape(card['paradigm']['label'])}: {render_cell(cell)[4:-5]}</p>"
    examples = ""
    candidates = []
    for example in card["examples"]:
        if example.get("state") == "admitted":
            # Only an example admitted from its whole passage with an independent review reaches the card.
            sense = next((x for x in senses if x["sense_id"] == example["sense_id"]), None)
            number = f"Значення {sense['number']}. " if sense else ""
            examples += (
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
        # A dictionary illustration is never a textbook passage, so it is never admitted (design §6.A).
        kind = "Словникова ілюстрація" if reason == "design_6a_passage_admission_required" else "Кандидат прикладу"
        candidates.append(
            f"<li>{kind} (на картці не показано): {escape(example['text'])}{cite} <code>{escape(reason)}</code></li>"
        )
    if not examples:
        # The card body says why it has no example; the codes stay in the audit details.
        pending = [REASONS.get(n, n) for n in publication["notices"] if n.startswith("example_")]
        if pending:
            text = "; ".join(pending)
            examples = f"<h3>Приклад</h3><p class='wc-unresolved'>{escape(text[0].upper() + text[1:])}.</p>"
    withheld = card.get("withheld") or []
    restrictions = card.get("restrictions") or []
    audit_rows = [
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
        audit_rows.append(f"<li>{escape(REASONS.get(note, note))} <code>{escape(note)}</code></li>")
    audit_rows += candidates
    audit = f"<details class='wc-audit'><summary>Джерела і перевірка</summary><ul>{''.join(audit_rows)}</ul></details>"
    return (
        f"<article class='wc-entry' id='{escape(card['card_id'])}' lang='uk'>"
        f"<h2>{escape(card['headword'])}{homonym_mark(card)}</h2><p class='wc-kind'>Наголос: {stress_line}</p>{banner}"
        f"<dl class='wc-facts'>{fact_html}</dl>{sense_html}{gov_html}"
        f"<h3>Форми</h3><section class='wc-paradigm'>{forms_html}</section>{examples}{audit}"
        f"<p class='wc-note'>Переклад англійською: вимкнено.</p></article>"
    )


EXTRA_CSS = """
body { font-family: system-ui, sans-serif; max-width: 62rem; margin: 0 auto; padding: 1rem; line-height: 1.45; }
table { border-collapse: collapse; } th, td { border: 1px solid #bbb; vertical-align: top; }
thead th { background: #f2f2f2; } .wc-absent { text-align: center; }
.wc-unresolved, .wc-flag { color: #8a1f11; } .wc-banner { padding: .5rem .75rem; border-radius: .25rem; }
.wc-ready { background: #e6f4ea; } .wc-held { background: #fff4e0; } .wc-blocked { background: #fde8e6; }
.wc-gov { font-style: italic; } blockquote { margin: .5rem 0; padding-left: .75rem; border-left: 3px solid #999; }
nav li { margin: .15rem 0; }
"""


def render_page(cards: list[dict[str, Any]], receipt: dict[str, Any]) -> str:
    css = (ROOT / SITE_CSS).read_text() if (ROOT / SITE_CSS).exists() else ""
    order = ("verb", "noun", "adj", "pron", "numr", "adv", "prep", "conj", "part", "intj")
    # Stable: the pilot order within each part of speech (прилетіти first).
    cards = sorted(cards, key=lambda c: order.index(c["grammar"]["pos"]))
    toc = "".join(
        f"<li><a href='#{escape(c['card_id'])}'>{escape(c['headword'])}{homonym_mark(c)}</a> · "
        f"{escape(c['grammar']['pos_label'])} · {STATUS[c['publication']['status']]}</li>"
        for c in cards
    )
    counts = receipt["status"]
    summary = (
        f"Карток: {receipt['count']} · готових: {counts['ready']} · утриманих до перевірки: {counts['held']}"
        f" · заблокованих: {counts['blocked']}"
    )
    return (
        "<!doctype html><html lang='uk'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>Картки слів A1 (дизайн v9)</title><style>{css}{EXTRA_CSS}</style></head>"
        "<body class='word-card-preview'><h1 lang='uk'>Картки слів A1: дизайн v9</h1>"
        f"<p class='wc-page-meta'>{escape(summary)}. Джерела: ВЕСУМ, УМІФ (ULIF), СУМ-20, ВТС; "
        f"генерація джерел {escape(receipt['pins']['sources_generation'])}.</p>"
        f"<nav><ol class='wc-page-list'>{toc}</ol></nav>" + "".join(render_card(c) for c in cards) + "</body></html>"
    )
