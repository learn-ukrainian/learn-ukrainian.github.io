"""Render the internal A1 preview from canonical v5 records only (no source reads).

The header shows the plain written word; stress lives in a separate helper line. Forms are a
labelled slot table, never a flat list. Pages reuse the internal A1 preview page shell.
"""

from __future__ import annotations

from html import escape
from typing import Any

from scripts.atlas.a1_card_projection import render_page

PASSAGE_LABELS = {"literary_dialogue": "Literary dialogue", "literary_narration": "Literary narration",
                  "literary_play_dialogue": "Play dialogue", "literary_memoir": "Literary memoir in prose",
                  "textbook_reading": "Attributed textbook reading"}


def helper_text(helper: dict[str, Any], plain: str) -> str:
    if helper["state"] == "marked":
        return " / ".join(reading["reading"] for reading in helper["readings"])
    if helper["state"] == "pending":
        return f"{plain} (stress pending)"
    return plain


def render_cell(cell: dict[str, Any]) -> str:
    if cell["state"] == "absent":
        return "—"
    if cell["state"] == "missing":
        return "<em>source gap · no VESUM form for this slot</em>"
    words, helpers = [], []
    for item in cell["forms"]:
        notes = [note for note in (item["condition"], "variant" if item["variant"] else None) if note]
        words.append(escape(item["plain"]) + (f" ({escape(', '.join(notes))})" if notes else ""))
        if item["stress"]["state"] != "none":
            helpers.append(escape(helper_text(item["stress"], item["plain"])))
    body = " · ".join(words)
    if helpers:
        body += "<br><small>Stress helper · " + " · ".join(helpers) + "</small>"
    return body


def render_forms(forms: dict[str, Any]) -> str:
    if not forms["rows"]:
        return ""
    head = "".join(f"<th>{escape(col['label'])}</th>" for col in forms["columns"])
    rows = "".join(f"<tr><th>{escape(row['label'])}</th>" + "".join(f"<td>{render_cell(cell)}</td>" for cell in row["cells"])
                   + "</tr>" for row in forms["rows"])
    table = f"<table><thead><tr><th>Slot</th>{head}</tr></thead><tbody>{rows}</tbody></table>"
    withheld = forms.get("other_variants") or []
    if withheld:
        table += ("<details><summary>Withheld VESUM variants</summary><ul>"
                  + "".join(f"<li>{escape(v['plain'])} · {escape(v['slot'])}/{escape(v['column'])} · "
                            f"{escape(v['reason'])}</li>" for v in withheld) + "</ul></details>")
    return f"<section><h2>Forms</h2>{table}</section>"


def render_example(example: dict[str, Any]) -> str:
    work = example["work"]
    label = PASSAGE_LABELS.get(example["passage_type"], example["passage_type"])
    who = " · ".join(escape(x) for x in (work.get("author"), work.get("title")) if x)
    if example["passage"].get("attribution"):
        att = example["passage"]["attribution"]
        who = f"{escape(att['author'])}, {escape(att['work'])} · {escape(work.get('title') or '')}"
    helper = ""
    if example["stress_helper"] != example["plain"]:
        helper = f"<p><small>Stress helper · {escape(example['stress_helper'])}</small></p>"
    pending = [t["text"] for t in example["tokens"] if t["stress"]["state"] == "pending"]
    if pending:
        helper += f"<p><small>Stress pending · {escape(', '.join(pending))}</small></p>"
    return (f"<section><h2>Example</h2><p><q>{escape(example['plain'])}</q></p>{helper}"
            f"<p><small>{escape(label)} · {who}. {escape(example['why'])} "
            f"Review: {escape(example['review_status'])}.</small></p></section>")


def render_record(record: dict[str, Any]) -> str:
    head = record["headword"]
    parts = []
    gram = record["grammar"]
    gloss = record.get("gloss")
    line = escape(gram["label"])
    if gloss and gloss.get("en"):
        line += f" · <strong>{escape(gloss['en'])}</strong>"
    parts.append(f"<p>{line}</p>")
    if "stress" in head and head["stress"]["state"] != "none":
        parts.append(f"<p><small>Stress helper · {escape(helper_text(head['stress'], head['plain']))}</small></p>")
    elif head.get("stress_helper") and head["stress_helper"] != head["plain"]:
        parts.append(f"<p><small>Stress helper · {escape(head['stress_helper'])}</small></p>")
    publication = record["publication"]
    notices = list(publication["reasons"])
    if (record.get("a1") or {}).get("state") == "held":
        notices.insert(0, "A1 meaning held")
    if publication["state"] != "ready":
        status = escape(publication["state"].replace("_", " "))
        reasons = "".join(f"<li>{escape(reason.replace('_', ' '))}</li>" for reason in notices)
        parts.append(f'<aside aria-label="Card status"><strong>{status}</strong><ul>{reasons}</ul></aside>')
    if record.get("usage"):
        parts.append(f"<p>{escape(record['usage'])}</p>")
    parts.append(render_forms(record["forms"]))
    for example in record["examples"]:
        parts.append(render_example(example))
    sense = record.get("sense")
    if sense:
        source = sense.get("selected_source")
        if source:
            parts.append(f"<section><h2>Meaning source</h2><p>{escape(source['partition'])} · sense "
                         f"{escape(source['sense'])}: {escape(source['text'])}</p><p><small>СУМ-20 (slovnyk.me mirror) · "
                         f"<a href=\"{escape(source['url'])}\" rel=\"noreferrer\">article {source['id']}</a></small></p></section>")
        elif sense.get("hold_detail"):
            parts.append(f"<section><h2>Meaning source</h2><p>Held: {escape(sense['hold_detail'])}</p></section>")
    decisions = "".join(f"<li>{escape(d['decision_id'])} · {escape(d['state'])}"
                        + (f" · reviewer {escape(d['reviewer'])}" if d["reviewer"] else "") + "</li>"
                        for d in record["decisions"])
    if decisions:
        parts.append(f"<section><h2>Decisions</h2><ul>{decisions}</ul></section>")
    page: str = render_page(head["plain"], '<p><a href="./index.html">A1 v5 pilot</a></p>' + "".join(parts))
    return page


def page_name(record: dict[str, Any]) -> str:
    return str(record["course_ids"][0]) + ".html"


def render_site(records: list[dict[str, Any]]) -> dict[str, str]:
    links = "".join(f'<li><a href="./{page_name(r)}">{escape(r["headword"]["plain"])}</a> · '
                    f'{escape(r["course_ids"][0])} · {escape(r["publication"]["state"].replace("_", " "))}</li>'
                    for r in records)
    index: str = render_page("A1 v5 pilot", f"<p>{len(records)} course items</p><ul>{links}</ul>")
    pages = {"index.html": index}
    pages.update({page_name(record): render_record(record) for record in records})
    return pages
