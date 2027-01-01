"""Render the ten model Ukrainian word cards into one offline Trail Post HTML file."""

from __future__ import annotations

import argparse
import base64
import json
import sys
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_PATH = Path(__file__).resolve().with_name("model_cards_template.html")
DEFAULT_CARDS = ROOT / "registry" / "atlas" / "model-cards" / "cards.json"
MARKS = ("tp-m-rose", "tp-m-star", "tp-m-acorn", "tp-m-oak", "tp-m-flower")


def _fmt_forms(forms: list[dict[str, Any]]) -> str:
    return "—" if not forms else ", ".join(escape(f.get("stressed") or f["plain"]) for f in forms)


def _render_audio(card: dict[str, Any], audio_dir: Path | None) -> str:
    parts: list[str] = []
    items = card.get("audio") or []
    for idx, rec in enumerate(items):
        uri = rec.get("data_uri")
        if not uri and audio_dir and rec.get("local_file"):
            fp = audio_dir / rec["local_file"]
            if fp.exists():
                uri = f"data:audio/mpeg;base64,{base64.b64encode(fp.read_bytes()).decode('ascii')}"
        if not uri:
            continue
        aid = f"aud-{card['id']}-{idx}"
        lbl = f"Послухати: {rec['word']}" if len(items) > 1 else "Послухати"
        parts.append(
            f'<div class="audio-row"><button type="button" class="play-btn" data-audio-id="{escape(aid)}">'
            f'&#9654; {escape(lbl)}</button><audio id="{escape(aid)}" preload="none" src="{uri}"></audio>'
            f'<span class="audio-credit">{escape(rec["credit"])}</span></div>'
        )
    return "".join(parts)


def _render_tables(card: dict[str, Any]) -> str:
    tables = card.get("tables") or []
    cid = card["id"]
    if not tables:
        boxes = "".join(
            f'<div class="note-box"><strong>{escape(n["label"])}:</strong> {escape(n.get("summary") or n.get("text", ""))}'
            f'<span class="src-cite">{escape(n["source_label"])}</span>'
            + (f'<blockquote class="quote">{escape(n["example"])}<span class="src-cite">{escape(n["example_source_label"])}</span></blockquote>' if n.get("example") else "")
            + "</div>"
            for n in (card.get("invariable_notes") or [])
        )
        return f'<section class="sec" id="forms-{cid}"><h3>Незмінюване слово</h3>{boxes}</section>'
    two_col = " two-col" if len(tables) >= 4 else ""
    out = [f'<section class="sec" id="forms-{cid}"><h3>Усі форми</h3><div class="table-grid{two_col}">']
    for tbl in tables:
        cols = tbl["columns"]
        tcls, wcls = (' class="tbl-4"' if len(cols) >= 4 else ""), (' class="span-2"' if (two_col and (len(cols) >= 4 or tbl.get("wide"))) else "")
        head = "".join(f'<th scope="col">{escape(c)}</th>' for c in cols)
        rows = "".join(f'<tr><th scope="row">{escape(r["label"])}</th>' + "".join(f"<td>{_fmt_forms(c.get('forms', []))}</td>" for c in r["cells"]) + "</tr>" for r in tbl["rows"])
        out.append(f"<div{wcls}><table{tcls}><caption>{escape(tbl['caption'])}</caption><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>")
    return "".join(out) + "</div></section>"


def _render_government(card: dict[str, Any]) -> str:
    pats = card.get("government_patterns") or []
    if not pats:
        return ""
    rows = "".join(
        f'<li class="gov-item"><div class="gov-pat">{escape(p["pattern"])}</div>'
        + (f'<div class="gov-ex">{escape(p["example"])}<span class="src-cite">{escape(p["source_label"])}</span></div>' if p.get("example") else "")
        + "</li>"
        for p in pats
    )
    return f'<section class="sec" id="gov-{card["id"]}"><h3>Керування</h3><ul class="gov-list">{rows}</ul></section>'


def _render_senses(card: dict[str, Any]) -> str:
    senses = card.get("senses") or []
    if not senses:
        return ""
    src_note = f'<p class="sec-note">{escape(card["meanings_source_label"])}</p>' if card.get("meanings_source_label") else ""
    items: list[str] = []
    for s in senses:
        num = str(s["number"])
        sub = ' class="is-sub"' if "." in num else ""
        marks = "".join(f'<span class="mark-pill">{escape(m)}</span>' for m in (s.get("marks") or []))
        xref_items = (s.get("cross_reference") or {}).get("meanings") or []
        xref = (
            '<div class="xref-box">'
            + "".join(f'<p><strong>{escape(m["target"])}, знач. {escape(str(m["sense_number"]))}:</strong> {escape(m["definition"])}</p>' for m in xref_items)
            + "</div>"
        ) if xref_items else ""
        exs = "".join(
            '<blockquote class="quote">'
            + (f'<span class="mark-pill">{escape(ex["mark"])}</span>' if ex.get("mark") else "")
            + f'{escape(ex["text"])}<span class="src-cite">{escape(ex["source_label"])}</span></blockquote>'
            for ex in s.get("examples", [])
        )
        syns = f'<p class="rel-line"><span class="rel-label">Синоніми:</span> {escape(", ".join(s["synonyms"]))}</p>' if s.get("synonyms") else ""
        ants = f'<p class="rel-line"><span class="rel-label">Антоніми:</span> {escape(", ".join(s["antonyms"]))}</p>' if s.get("antonyms") else ""
        items.append(f'<li{sub}><span class="snum">{escape(num)}</span><div>{marks}<p class="sense-def">{escape(s["definition"])}</p>{xref}{exs}{syns}{ants}</div></li>')
    return f'<section class="sec" id="senses-{card["id"]}"><h3>Значення</h3>{src_note}<ol class="sense-list">{"".join(items)}</ol></section>'


def _render_extra(card: dict[str, Any]) -> str:
    parts: list[str] = []
    cid = card["id"]
    if card.get("extra_idioms"):
        tot, shown = card.get("idioms_total", len(card["extra_idioms"])), len(card["extra_idioms"])
        cnt = f'<p class="sec-note">Показано {shown} із {tot} фразеологізмів у джерелі.</p>' if (tot > shown and tot > 8 and not card.get("hide_idioms_count")) else ""
        rows = "".join(f'<li class="idiom-item"><div class="idiom-head">{escape(i["phrase"])}</div><div>{escape(i["meaning"])}</div><span class="src-cite">{escape(i["source_label"])}</span></li>' for i in card["extra_idioms"])
        parts.append(f'<section class="sec" id="idioms-{cid}"><h3>Фразеологізми</h3>{cnt}<ul class="idiom-list">{rows}</ul></section>')
    for key, title in (("collocations", "Сполучуваність"), ("word_family", "Словотвірне гніздо"), ("diminutives", "Зменшено-пестливі форми")):
        vals = card.get(key) or []
        if vals:
            rows = "".join(f'<li class="sourced-item"><div class="sourced-term">{escape(v["phrase"] if key == "collocations" else v["word"])}</div><span class="src-cite">{escape(v["source_label"])}</span></li>' for v in vals)
            parts.append(f'<section class="sec"><h3>{title}</h3><ul class="sourced-list">{rows}</ul></section>')
    if card.get("proverbs"):
        rows = "".join(f'<li class="proverb-item"><div class="serif">{escape(p["text"])}</div><span class="src-cite">{escape(p["source_label"])}</span></li>' for p in card["proverbs"])
        parts.append(f'<section class="sec"><h3>Приповідки</h3><ul class="proverb-list">{rows}</ul></section>')
    for key, title in (("etymology", "Походження"), ("orthoepy_notes", "Вимова й правопис"), ("usage_notes", "Культура мови та вживання"), ("paronyms", "Пароніми")):
        notes = card.get(key) or []
        if notes:
            boxes = "".join(f'<div class="note-box">{escape(n["text"])}<span class="src-cite">{escape(n["source_label"])}</span></div>' for n in notes)
            parts.append(f'<section class="sec"><h3>{title}</h3>{boxes}</section>')
    if card.get("anna_comparison"):
        cmp = card["anna_comparison"]
        cmp_rows = [
            f'<tr class="compare-grp"><td colspan="3">{escape(g["heading"])}</td></tr>'
            + "".join(f'<tr><td><strong>{escape(r["item"])}</strong></td><td>{escape(r["ours"])}</td><td>{escape(r["anna"])}</td></tr>' for r in g["rows"])
            for g in cmp["groups"]
        ]
        parts.append(
            f'<section class="compare-box" id="anna-{cid}"><h3>Порівняння зі сторінкою Анни Огойко</h3>'
            f'<p class="sec-note" style="margin-top:4px">{escape(cmp["intro"])}</p>'
            f'<table class="compare-table"><thead><tr><th>Що саме</th><th>Наша картка</th><th>Сторінка Анни Огойко</th></tr></thead>'
            f'<tbody>{"".join(cmp_rows)}</tbody></table></section>'
        )
    return "".join(parts)


def render_card(card: dict[str, Any], idx: int, audio_dir: Path | None, show_back: bool = True) -> str:
    cid, mark = card["id"], MARKS[idx % len(MARKS)]
    short_senses = ""
    if card.get("head_meanings"):
        lis = "".join(f"<li>{escape(m['text'])}</li>" for m in card["head_meanings"])
        short_senses = f'<ol class="head-senses">{lis}</ol>'
    meta = [f"<dt>Граматика</dt><dd>{escape(card['grammar_summary'])}</dd>"]
    if card.get("aspect_partner_display"):
        meta.append(f"<dt>Видова пара</dt><dd>{escape(card['aspect_partner_display'])}</dd>")
    if card.get("comparison_display"):
        cn = card.get("comparison_note")
        cn_html = f'<div class="cmp-note">{escape(cn["text"])}<span class="src-cite">{escape(cn["source_label"])}</span></div>' if cn else ""
        meta.append(f"<dt>Ступені порівняння</dt><dd>{escape(card['comparison_display'])}{cn_html}</dd>")
    if card.get("variants"):
        meta.append(f"<dt>Варіанти</dt><dd>{_fmt_forms(card['variants'])}</dd>")
    jumps = [f'<a href="#forms-{cid}">{"Усі форми" if card.get("tables") else "Незмінюване слово"}</a>']
    for cond, href, lbl in ((card.get("government_patterns"), f"#gov-{cid}", "Керування"), (True, f"#senses-{cid}", "Значення"), (card.get("extra_idioms"), f"#idioms-{cid}", "Фразеологізми"), (card.get("anna_comparison"), f"#anna-{cid}", "Порівняння зі сторінкою Анни Огойко")):
        if cond:
            jumps.append(f'<a href="{href}">{lbl}</a>')
    back = '<a class="back-top" href="#top">&#8593; До змісту</a>' if show_back else ""
    return (
        f'<article class="card" id="card-{cid}"><aside class="paper">'
        f'<div class="paper-top"><span class="eyebrow">{escape(card["pos"])}</span>'
        f'<svg class="mark" aria-hidden="true"><use href="#{mark}"/></svg></div>'
        f'<h2>{escape(card["display_headword"])}</h2>{_render_audio(card, audio_dir)}{short_senses}'
        f'<dl class="meta-list">{"".join(meta)}</dl>'
        f'<nav class="jump" aria-label="Зміст">{"".join(jumps)}</nav>{back}</aside>'
        f'<div class="card-body">{_render_tables(card)}{_render_government(card)}{_render_senses(card)}{_render_extra(card)}</div></article>'
    )


def render_page(cards_data: dict[str, Any], *, only_id: str | None = None, audio_dir: Path | None = None, template_path: Path = TEMPLATE_PATH) -> str:
    cards = [c for c in cards_data["cards"] if not only_id or c["id"] == only_id]
    if not cards:
        raise ValueError(f"card_not_found:{only_id}")
    if len(cards) > 1:
        band = '<div class="band" aria-hidden="true">' + "".join(f'<svg><use href="#{m}"/></svg>' for m in MARKS) + "</div>"
        toc_items = "".join(
            f'<li><a href="#card-{c["id"]}"><svg aria-hidden="true"><use href="#{MARKS[i % len(MARKS)]}"/></svg>'
            f'<span><span class="toc-word">{escape(c["display_headword"])}</span>'
            f'<span class="toc-pos">{escape(c["pos"])}</span></span></a></li>'
            for i, c in enumerate(cards)
        )
        toc = (
            f'<section class="toc" aria-label="Зміст"><div class="toc-head"><div>'
            f'<h1>Десять зразкових словникових карток</h1>'
            f'<p class="toc-sub">По одному слову кожної з десяти частин мови української мови.</p></div>{band}</div>'
            f'<ol class="toc-grid">{toc_items}</ol></section>'
        )
        title = "Десять зразкових словникових карток"
    else:
        toc, title = "", f"{cards[0]['display_headword']} — словникова картка"
    body = "".join(render_card(c, i, audio_dir, show_back=len(cards) > 1) for i, c in enumerate(cards))
    return template_path.read_text(encoding="utf-8").replace("{{TITLE}}", escape(title)).replace("{{TOC}}", toc).replace("{{CARDS}}", body)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render model word cards to one offline HTML file.")
    ap.add_argument("--cards", type=Path, default=DEFAULT_CARDS)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", default=None)
    ap.add_argument("--audio-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    data = json.loads(args.cards.read_text(encoding="utf-8"))
    html = render_page(data, only_id=args.only, audio_dir=args.audio_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html, encoding="utf-8")
    print(json.dumps({"out": str(args.out), "bytes": len(html.encode("utf-8")), "cards": 1 if args.only else len(data["cards"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
