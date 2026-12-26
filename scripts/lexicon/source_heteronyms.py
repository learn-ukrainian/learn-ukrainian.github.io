#!/usr/bin/env python3
"""Compare words that differ only in stress, from ULIF («Словники України») (#8964).

For each word in ``curated_heteronyms.json`` and ``curated_heteronyms_held.json`` the
program asks the local ``sources`` server for the ULIF records and the official СУМ-20
articles, and rewrites both files.

Each stressed headword of ULIF is one side of a group. Its meaning is the short meaning
that ULIF prints beside the headword, word for word. Only where ULIF prints none, the
meaning comes from the official СУМ-20 article of the same stressed headword. A group is
shown when every side has a meaning and no two sides can be mixed up. Every other group
goes to the held file with its reason.

A lookup that fails or is unavailable stops the run before either file changes; it is
never counted as a miss.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
import urllib.request
from itertools import permutations
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE.parents[1]) not in sys.path:
    sys.path.insert(0, str(HERE.parents[1]))

from scripts.batch.batch_utils import atomic_write

KEPT_PATH = HERE / "curated_heteronyms.json"
HELD_PATH = HERE / "curated_heteronyms_held.json"
SERVER_URL = "http://127.0.0.1:8766/mcp"
ACUTE = "\u0301"
CONTROL_WORD = "атлас"  # СУМ-20 must find this word before a miss is believed.
ULIF_LABEL = "«Словники України» (Український мовно-інформаційний фонд НАН України)"
ULIF_URL = "https://lcorp.ulif.org.ua/dictua"
POS = {"іменник": "noun", "дієслово": "verb", "прикметник": "adj", "прислівник": "adv"}
CASES = ("називний", "родовий", "давальний", "знахідний", "орудний", "місцевий", "кличний")
# Usage labels that СУМ-20 prints after a headword.
LABEL = re.compile(r"(?<![\w-])(?:діал|заст|іст|розм|спец|рідко|рідше)(?!\w)")
# A meaning that says only which word this one comes from. "від: жир - речовина" says more. ULIF once has a Latin "i".
POINTER = re.compile(r"(?:дія )?(?:в[іi]д|(?:прикм\. |однокр\. )?до|те ж, що|те саме, що):? '?([\w\u0301-]+)'?[ \d]*\.?",
                     re.IGNORECASE)
# Groups that pass every rule but were held after a person read them.
NOT_IN_VESUM = "ВЕСУМ does not have this word"
READ_AND_HELD = {
    "вилітати": "ULIF has a misprint in the meaning of ви́літати: «в у повітрі»",
    "водяний": "the meanings of во́дяний (багатий на воду) and водя́ний (багатоводний) are the same",
    "відклад": "СУМ-20 explains ві́дклад with a numbered sense of another word: «осад (у 3 знач.)»",
    "відкликання": "the meanings відізвання and відзивання do not tell a learner the difference",
    "гикання": "ULIF explains ги́кання with ікання, whose own meaning depends on the stress",
    "діяння": "the first meanings both start with the word дія and do not tell the two stresses apart",
    "запальний": "запа́льний is explained only with запа́л, which has several meanings, and запальни́й uses запал too",
    "значитися": "ULIF explains зна́читися with числитися, which ВЕСУМ does not have",
    "квітковий": "both meanings are explained only with the word квітка",
    "копний": "СУМ-20 explains ко́пний only with a numbered sense of another word: «копа́ 4»",
    "коровий": "for the meaning «від: кір» ULIF allows both stresses: ко́рови́й",
    "навидіти": NOT_IN_VESUM,
    "навидітися": NOT_IN_VESUM,
    "наречений": "ULIF also has наре́че́ний, which fits both stresses, and the СУМ-20 copy gives «названий» the other stress",
    "наривний": "both meanings are explained only with the word нарив",
    "наслухати": "ULIF has misprints in the meaning of наслу́хати: «розмов,чуток по що-небудь»",
    "находитися": "ULIF gives нахо́дитися the sense «бути в наявності»; Антоненко-Давидович warns about the related знаходитися",
    "невигідність": "both meanings are explained with вигода or невигода, whose own meaning depends on the stress",
    "недіючий": NOT_IN_VESUM,
    "описка": "ULIF explains о́писка with бура alone; without the noun глина it can be read as another substance",
    "основний": "ULIF gives осно́вний only a field of use, «у хімії, ткацтві», and no meaning",
    "пересічний": "ULIF explains пересічни́й with пересікається, which ВЕСУМ does not have",
    "полупати": "ULIF explains полу́пати with лупати, whose own meaning depends on the stress",
    "поправний": "поправни́й is explained with виправний, whose own meaning depends on the stress",
    "поставляти": NOT_IN_VESUM,
    "пригар": "ULIF explains при́гар with the disputed technical term «сивушне масло», which needs a check before teaching",
    "провід": "ULIF explains про́від with the Soviet phrase «авангардна роль»",
    "прозірний": "the meanings прозорий and проникний для зору are the same",
    "роздільний": "ULIF and the official СУМ-20 give the meaning «can be divided» different stresses",
    "становий": "ULIF also has ста́нови́й, which fits both stresses, and writes «вiд» for станови́й with a Latin i",
    "транспорт": "ULIF gives транспо́рт only a field of use, «у бухгалтерії», and no meaning",
    "тучний": NOT_IN_VESUM,
    "тіпання": "ULIF gives ті́пання the meaning of the verb тіпа́ти (hemp), which has the other stress",
}
# ULIF sorts by stress. Here the everyday word opens first, as it did before.
OPENS_FIRST = {"виганяти": "виганя́ти", "город": "горо́д", "затока": "зато́ка", "ковтати": "ковта́ти"}
MAX_SENSES = 3
MAX_LABEL = 120


class LookupUnavailable(RuntimeError):
    """A dictionary could not be read. The run stops."""


class Sources:
    """Minimal client of the local ``sources`` MCP server."""

    def __init__(self, url: str = SERVER_URL) -> None:
        self.url, self.session, self.calls = url, "", 0

    def _rpc(self, method: str, params: dict[str, Any] | None, *, notify: bool = False) -> dict[str, Any]:
        self.calls += 1
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        if not notify:
            body["id"] = self.calls
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request, timeout=90) as reply:
            self.session = reply.headers.get("Mcp-Session-Id") or self.session
            text = reply.read().decode()
        if notify:
            return {}
        if not text.lstrip().startswith("{"):
            text = re.findall(r"^data:(.*)$", text, re.MULTILINE)[-1]
        payload: dict[str, Any] = json.loads(text)
        if "error" in payload or payload["result"].get("isError"):
            raise OSError(f"server error: {str(payload)[:200]}")
        result: dict[str, Any] = payload["result"]
        return result

    def call(self, tool: str, arguments: dict[str, Any]) -> str:
        """Return the tool's text. Retry an outage, then stop the run."""
        problem = ""
        for attempt in range(5):
            try:
                if not self.session:
                    self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                             "clientInfo": {"name": "source-heteronyms", "version": "1"}})
                    self._rpc("notifications/initialized", None, notify=True)
                text = "\n".join(part["text"] for part in self._rpc(
                    "tools/call", {"name": tool, "arguments": arguments})["content"])
                return text
            except (OSError, ValueError, KeyError, IndexError) as error:
                problem, self.session = repr(error)[:200], ""
            time.sleep(4 * (attempt + 1))
        raise LookupUnavailable(f"{tool} {arguments}: {problem}")

    def lookup(self, word: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Read the ULIF records and the СУМ-20 articles of one word."""
        articles = parse_sum20(self.call("query_sum20", {"word": word}))
        if not articles and not parse_sum20(self.call("query_sum20", {"word": CONTROL_WORD})):
            raise LookupUnavailable(f"query_sum20: no official article for the control word {CONTROL_WORD} either")
        return parse_ulif(self.call("query_ulif_records", {"words": [word], "detail": "compact"})), articles


def plain(text: str) -> str:
    """Lower-case spelling without stress marks."""
    return unicodedata.normalize("NFC", text).replace(ACUTE, "").lower()


def parse_ulif(reply: str) -> list[dict[str, Any]]:
    """Return headword, grammar label, meaning and forms table of every ULIF record."""
    payload = json.loads(reply)
    record = payload["records"][0]
    entries = [entry for entry in record["entries"] if entry["status"] != "not_found"]
    answered = all(entry["verified"] for entry in entries) if record["entries"] else record.get("authoritative") is True
    if payload["local_copy"]["complete"] is not True or not answered:
        raise LookupUnavailable(f"ULIF answered {record['status']} for {record['word']}")
    records = []
    for entry in entries:
        # The first parser could not read two pages; the second one read their headword from the stored page.
        name = entry if entry["canonical_headword"] else entry["identity_from_raw"]
        records.append({"head": unicodedata.normalize("NFC", name["canonical_headword"]),
                        "label": name["grammatical_label"],
                        "meaning": re.sub(r"^\((.*)\)$", r"\1", name["sense_gloss"]).strip(),
                        "rows": next((part["rows"] for part in entry["sections"].get("paradigm", [])), [])})
    return records


def parse_sum20(reply: str) -> list[dict[str, Any]]:
    """Return the official СУМ-20 articles. Mirror copies are not used.

    The server prints the labels of a sense and of its sub-senses together, so a
    labelled sense cannot be quoted faithfully and is left out.
    """
    if not reply.startswith(("**Official СУМ-20 ", "**СУМ-20 mirror ", "No official ")):
        raise LookupUnavailable(f"СУМ-20 gave an unknown answer: {reply[:80]!r}")
    articles = []
    for block in re.split(r"\n\n(?=\*\*)", reply)[1:]:
        head = re.match(r"\*\*([^*]+)\*\* \(([^)\n]*)", block)
        url = re.search(r"^\*\*URL\*\*: (https://sum20ua\.com/\S+)$", block, re.MULTILINE)
        if head and url:
            labels = "".join(f"{label}. " for label in LABEL.findall(head[2]))
            senses = re.findall(r"^\d+\. (.+)$", block, re.MULTILINE)[:MAX_SENSES]
            articles.append({"head": unicodedata.normalize("NFC", re.sub(r"[\s\d]+$", "", head[1]).lower()), "url": url[1],
                             "meanings": [labels + re.sub(r"\s*;$", "", sense) for sense in senses
                                          if re.match("[А-ЯІЇЄҐ]", sense)]})
    return articles


def is_name(record: dict[str, Any]) -> bool:
    """True for a place, a river or a surname. ULIF also writes the feast Ма́сниця with a capital letter."""
    return bool(record["head"][0].isupper()) and record["meaning"] != "свято"


def _morphology(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Forms of the one ULIF table that all records of this stressed headword share."""
    label, rows = records[0]["label"], records[0]["rows"]
    if any((record["label"], record["rows"]) != (label, rows) for record in records):
        return {"paradigm": {"kind": "other"}}
    table = {row[0]: [cell.replace("*", "") for cell in row[1:]] for row in rows if len(row) == 3}
    paradigm: dict[str, Any] = {"kind": "other"}
    if label.startswith("іменник") and all(case in table for case in CASES):
        paradigm = {"kind": "noun", "cases": {
            case: {"singular": table[case][0], "plural": table[case][1]} for case in CASES}}
    return {"pos": label, "source": ULIF_LABEL, "paradigm": paradigm}


def _short(meanings: list[str]) -> str:
    """All meanings for the tab; a long text ends after a whole part."""
    text = "; ".join(meanings)
    cut = text[:MAX_LABEL].rfind(";")
    return text if len(text) <= MAX_LABEL or cut < 0 else text[:cut] + "…"


def make_side(head: str, records: list[dict[str, Any]], articles: list[dict[str, Any]]) -> dict[str, Any]:
    """The page entry of one stressed headword. Without a meaning it has no definition card."""
    found = [("ulif", "«Словники України»", ULIF_URL, list(dict.fromkeys(record["meaning"] for record in records if record["meaning"])))]
    if not found[0][3]:
        found = [("sum20", "СУМ-20", article["url"], article["meanings"]) for article in articles if article["head"] == head]
    cards = [{"id": f"{name}-{number}", "source": source, "source_url": url, "definitions": meanings}
             for number, (name, source, url, meanings) in enumerate(found, 1) if meanings]
    pos = {next((value for key, value in POS.items() if record["label"].startswith(key)), None) for record in records}
    # The explicit empty fields stop the page from showing the unstressed word's values under one stress.
    return {"headword": head, "short_label": _short([text for card in cards for text in card["definitions"]]),
            "gloss": None, "pos": pos.pop() if len(pos) == 1 else None, "cefr": None, "heritage_status": None,
            "pronunciation": None, "stress": {"form": head, "source": ULIF_LABEL}, "morphology": _morphology(records),
            "definition_cards": cards, "examples": [], "sections": {"synonyms": None, "antonyms": None}}


def has_own_meaning(side: dict[str, Any], other: dict[str, Any]) -> bool:
    """True when one meaning of this side cannot be taken for a meaning of the other side."""
    meanings, others = ([text for card in entry["definition_cards"] for text in card["definitions"]] for entry in (side, other))
    taken = {plain(part).strip() for text in others for part in (text, *text.split(";"))}
    words = {plain(side["headword"]), *re.findall(r"[\w-]+", plain(" ".join(others)))}
    for text in meanings:
        pointer = POINTER.fullmatch(text)
        if plain(pointer[1]) not in words if pointer else not {plain(part).strip() for part in text.split(";")} <= taken:
            return True
    return False


def check_group(word: str, records: list[dict[str, Any]], articles: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str]:
    """Return the sides of one group, or the reason why it is held."""
    if not records:
        return [], "ULIF does not have this word"
    single = [record for record in records if record["head"].count(ACUTE) == 1]
    heads = list(dict.fromkeys(record["head"] for record in single if not is_name(record)))
    if names := {record["head"].lower() for record in single} - {head.lower() for head in heads}:
        return [], f"ULIF has this stress only as a name: {', '.join(sorted(names))}"
    if len(heads) < 2:
        double = [record["head"] for record in records if record["head"].count(ACUTE) > 1 and not is_name(record)]
        return [], (f"ULIF allows both stresses: {', '.join(dict.fromkeys(double))}" if double
                    else "ULIF has this word with one stress only")
    heads.sort(key=lambda head: head != OPENS_FIRST.get(word))
    sides = [make_side(head, [record for record in single if record["head"] == head], articles) for head in heads]
    if empty := [side["headword"] for side in sides if not side["definition_cards"]]:
        labelled = {article["head"] for article in articles}
        return [], "; ".join(f"ULIF prints no meaning for {head}, and " + (
            "СУМ-20 prints a label or a note before each of its first senses, which our copy does not keep apart"
            if head in labelled else "our copy of the official СУМ-20 does not have it") for head in empty)
    if mixed := [side["headword"] for side, other in permutations(sides, 2) if not has_own_meaning(side, other)]:
        return [], f"the printed meaning does not tell this stress from the other one: {', '.join(dict.fromkeys(mixed))}"
    if word in READ_AND_HELD:
        return [], READ_AND_HELD[word]
    return sides, ""


def is_pointer_only(text: str) -> bool:
    """Match complete references only. Never remove an embedded pointer."""
    body = text.strip().removeprefix("(").removesuffix(")").strip()
    if not re.search(r";| [–—-] ", body) and re.match(
        r"^(?:[\w-]+\. )?(?:те (?:саме|ж), що |.*\bза знач\. |(?:дія )?від: |збірне до |див\. )", body, re.I,
    ):
        return True
    return bool(POINTER.fullmatch(body) or re.fullmatch(
        r"(?:(?:діал|заст|розм|рідко|спец)\.\s*)?(?:див\.|(?:дія|прикм\.|зменш\.|жін\.|присл\.) до|"
        r"те саме, що|від:?)\s+[\wʼ’'\u0301-]+(?:\s*\d+|\s+\(у \d+ знач\.\))?\.?", body, re.I,
    ))


def paradigm_payload(raw: str) -> dict[str, Any]:
    try:
        section = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise LookupUnavailable("Unreadable paradigm section") from exc
    if not isinstance(section, dict):
        raise LookupUnavailable("Invalid paradigm section")
    rows = section.get("rows")
    if not isinstance(rows, list) or not all(
        isinstance(row, list) and all(isinstance(cell, str) for cell in row) for row in rows
    ) or not isinstance(section.get("raw_html", ""), str):
        raise LookupUnavailable("Invalid paradigm section")
    return section


def checked_reading(conn: Any, lemma: str, pos: str, stress: str | None) -> tuple[dict[str, Any] | None, str]:
    """Bind to the current printed table, even when the derived form index is stale."""
    key = plain(lemma).replace("’", "'").replace("ʼ", "'")
    rows = conn.execute(
        """SELECT id, homonym_index, canonical_headword, grammatical_label, sense_gloss,
                  response_sha256, status, homonym_checked
           FROM ulif_dictua_entries WHERE normalized_query=? ORDER BY homonym_index""", (key,),
    ).fetchall()
    if not rows:
        return None, "no_ulif_record"
    if any(status != "ok" or not checked for *_, status, checked in rows):
        return None, "unchecked_ulif"
    if key in READ_AND_HELD:
        return None, "editorial_hold"
    matches = []
    for ident, homonym, head, label, gloss, digest, _, _ in rows:
        if not head or not label or not re.fullmatch("[0-9a-f]{64}", digest or ""):
            return None, "incomplete_identity"
        if head.replace(ACUTE, "") != lemma.replace(ACUTE, "") or (stress and head != stress):
            continue
        if head.count(ACUTE) != 1 and not (ACUTE not in head and len(re.findall("[аеєиіїоуюя]", head)) == 1):
            return None, "ambiguous_stress"
        if not pos or POS.get(label.split()[0]) != pos:
            continue
        tables = conn.execute(
            "SELECT id, payload_json FROM ulif_dictua_sections WHERE entry_id=? AND kind='paradigm'", (ident,),
        ).fetchall()
        # An invariable adverb has only the printed header. For inflected
        # entries require the actual head in its citation-form row.
        slot = "інфінітив" if pos == "verb" else "називний"
        table = paradigm_payload(tables[0][1])["rows"] if len(tables) == 1 else []
        if not (pos == "adv" and not tables) and not any(
            row and row[0].lower() == slot and any(head in cell.split(", ") for cell in row[1:])
            for row in table
        ):
            return None, "unbound_lemma_form"
        matches.append({"head": head, "label": label, "meaning": gloss, "entry_id": ident,
                        "homonym_index": homonym, "response_sha256": digest,
                        "paradigm_section": tables[0][0] if table else None})
    if len(matches) != 1:
        return None, "ambiguous_reading" if matches else "head_pos_or_stress_mismatch"
    return matches[0], ""


def printed_morphology(conn: Any, reading: dict[str, Any]) -> dict[str, Any] | None:
    """Keep the printed cells and spans, never HTML or forms from a sibling homonym."""
    from bs4 import BeautifulSoup

    section = reading["paradigm_section"]
    if section is None:
        return None
    result = conn.execute(
        "SELECT payload_json FROM ulif_dictua_sections WHERE id=? AND entry_id=? AND kind='paradigm'",
        (section, reading["entry_id"]),
    ).fetchone()
    if not result:
        raise LookupUnavailable("Bound paradigm section unavailable")
    payload = paradigm_payload(result[0])
    tables = BeautifulSoup(payload.get("raw_html") or "", "html.parser").find_all("table")
    if len(tables) != 1:
        return None
    rows = []
    count = 0
    for tr in tables[0].find_all("tr"):
        cells = []
        for td in tr.find_all("td"):
            style = td.get("class") or tr.get("class")
            if not style or style not in (["td_style"], ["td_left_style"], ["td_inner_style"], ["td_inner_center_style"]):
                return None
            colspan, rowspan = str(td.get("colspan", "1")), str(td.get("rowspan", "1"))
            if colspan not in {"1", "2", "3"} or rowspan not in {"1", "2", "3"}:
                return None
            text = " ".join(td.get_text(" ", strip=True).split())
            form = style[0].startswith("td_inner")
            count += int(form and bool(text))
            cells.append({"text": text, "form": form, "cols": int(colspan), "rows": int(rowspan)})
        if not cells:
            return None
        rows.append(cells)
    # The normalized section omits all-empty rows. Preserve those cells in the
    # rendered table so a following form cannot acquire an earlier heading.
    printed = [[cell["text"] for cell in row] for row in rows]
    if not count or [row for row in printed if any(row)] != payload["rows"]:
        return None
    morphology = {
        "source": ULIF_LABEL, "pos": reading["label"], "form_count": count, "forms": [],
        "printed": rows, "entry_id": reading["entry_id"], "paradigm_section": section,
        "response_sha256": reading["response_sha256"],
    }
    return {**morphology, "projection_sha256": definition_digest(morphology)}


def qualify_register(conn: Any, reading: dict[str, Any], card: dict[str, Any]) -> str:
    """A synonym group's labels belong to individual members, never to the group as a whole."""
    head = re.escape(reading["head"].upper())
    member = re.compile(
        rf"(?<![\wʼ’'\u0301-]){head}(?![\wʼ’'\u0301-])(?:\s*\[ [^\]]+ \])*\s*"
        r"(?P<label>(?:[а-яіїґєʼ’-]+\s*\.(?:,\s*)?)+|рідко\b|рідше\b)"
    )
    labels = []
    for section_id, raw in conn.execute(
        "SELECT id, payload_json FROM ulif_dictua_sections WHERE entry_id=? AND kind='synonyms' ORDER BY id",
        (reading["entry_id"],),
    ):
        group = json.loads(raw)
        for hit in member.finditer(group["text"]):
            marker = re.sub(r"\s+\.", ".", hit["label"]).strip().rstrip(",")
            labels.append((section_id, marker, group, hit.end(), hashlib.sha256(raw.encode()).hexdigest()))
    if not labels:
        return ""
    # A short gloss naming exactly the group's principal term can inherit
    # the matched member's register. A different or compound sense cannot.
    if len(labels) != 1 or card["id"] != "ulif-short":
        return "unresolved_register_scope"
    section_id, marker, group, end, digest = labels[0]
    terms = group["terms"]
    if (not terms or plain(terms[0]["text"]) != plain(reading["meaning"]).strip("()")
            or group["text"][end:].lstrip().startswith("(")
            or not re.fullmatch(r"(?:розм|діал|заст|зневажл|книжн|поет|зах|жарт|фам)\.|рідко|рідше", marker)):
        return "unresolved_register_scope"
    card.update(note=marker, register_section=section_id, register_sha256=digest)
    return ""


def official_gap(conn: Any, reading: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    """One exact official partition and one sense. Never borrow mirror rows or flatten sub-senses."""
    from scripts.wiki.sum20_official import live_article_predicate_for, normalize_sum20_lookup, parse_sum20_article

    head, label = reading["head"], reading["label"]
    articles = conn.execute(
        f"""SELECT id, wordid, stressed_headword, pos, grammar, official_url, content_sha256, article_html
            FROM sum20_articles WHERE normalized_lookup_key=? AND {live_article_predicate_for(conn)}""",
        (normalize_sum20_lookup(head),),
    ).fetchall()
    if not articles:
        return None, "no_official_article"
    exact = [row for row in articles if row[2].lower() == head]
    if len(exact) != 1:
        return None, "official_stress_or_partition"
    _, wordid, _, pos, grammar, url, digest, html = exact[0]
    if url != f"https://sum20ua.com/?wordid={wordid}" or hashlib.sha256(html.encode()).hexdigest() != digest:
        raise LookupUnavailable("official article identity mismatch")
    # Grammar after the inflection can include usage labels. Preserve their order and punctuation.
    expected = {"іменник чоловічого роду": "ч.", "іменник жіночого роду": "ж.",
                "іменник середнього роду": "с.", "прислівник": "присл."}
    marker = next((value for prefix, value in expected.items() if label.startswith(prefix)), None)
    if not marker or pos != marker or grammar.count(marker) != 1:
        return None, "official_grammar"
    before, _, after = grammar.partition(marker)
    if before and not re.fullmatch(r"[\wʼ’'\u0301-]+, ", before):
        return None, "official_grammar"
    usage = after.removeprefix(", ")
    if usage and not re.fullmatch(r"[\w-]+\.(?:, [\w-]+\.)*", usage):
        return None, "official_usage_scope"
    article = parse_sum20_article(html, wordid)
    if (article.stressed_headword, article.grammar, article.pos) != (exact[0][2], grammar, pos):
        raise LookupUnavailable("official article fields disagree with the printed source")
    if len(article.senses) != 1 or article.senses[0].sense_order != 1:
        return None, "official_sense_count"
    sense = article.senses[0]
    order, definition = sense.sense_order, sense.definition
    if sense.register_labels or not definition:
        # PARAM includes labels nested in sub-senses in this source generation.
        return None, "official_usage_scope"
    if is_pointer_only(definition):
        return None, "pointer_only"
    return {"id": "sum20-official", "source": "СУМ-20", "source_url": url,
            "definitions": [f"{usage} {definition}" if usage else definition],
            "wordid": wordid, "sense_order": order, "content_sha256": digest}, ""


# The private enrollment itself stays out of the public tree. Pin its sorted
# keys separately so dropping a route and its seal cannot re-enable fallback.
STAGE_A_ROUTES_SHA256 = "60dea23ed4cf8c6d5caf80f8c29d5b7ed161fd59c5f63931db984ef8e30e01ff"


def projection_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def stage_a_inventory(metadata: dict[str, Any]) -> dict[str, str]:
    if "stage_a_projection" not in metadata and "stage_a_descriptions" not in metadata:
        return {}
    seals = metadata.get("stage_a_projection")
    if (not isinstance(seals, dict) or projection_digest(sorted(seals)) != STAGE_A_ROUTES_SHA256
            or not isinstance(metadata.get("stage_a_descriptions"), dict)
            or not all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in seals.values())):
        raise ValueError("unapproved Atlas Stage A projection inventory")
    return seals


def validate_projection(slug: str, entry: dict[str, Any], seals: dict[str, str]) -> None:
    if slug in seals and (not isinstance(entry.get("heteronyms"), list)
                          or entry.get("url_slug") != slug or projection_digest(entry) != seals[slug]):
        raise ValueError("changed Stage A article or missing reading authority")


def definition_digest(card: dict[str, Any]) -> str:
    """Bind the quotation and display fields to the immutable source selection across hydration."""
    fields = {k: v for k, v in card.items() if k != "projection_sha256"}
    return projection_digest(fields)


def description_digest(gloss: str) -> str:
    """Seal English and editorial exceptions after applying the public reader's policy."""
    return hashlib.sha256(gloss.encode()).hexdigest()


def validate_named_definitions(entry: dict[str, Any], descriptions: dict[str, str] | None = None) -> None:
    """Enforce attribution on both payload shapes, including nested stress readings."""
    if (descriptions is not None and (gloss := entry.get("gloss"))
            and description_digest(gloss) != descriptions.get(entry.get("url_slug", ""))):
        raise ValueError("unapproved Atlas description")
    for block in (entry, entry.get("enrichment") or {}):
        for card in [block.get("meaning"), *(block.get("definition_cards") or [])]:
            if card is None:
                continue
            if not isinstance(card, dict):
                raise ValueError("invalid Atlas definition")
            # Legacy top-level evidence names the work in source_label.
            source = card.get("source", card.get("source_label") if block is entry else None)
            if not isinstance(source, str) or not source.strip():
                raise ValueError("unnamed Atlas definition")
            if card.get("id") not in ("ulif-short", "sum20-official"):
                if "projection_sha256" in card:
                    raise ValueError("unrecognized Atlas projection")
                continue
            if card.get("projection_sha256") != definition_digest(card):
                raise ValueError("changed Atlas definition")
            binding = card.get("binding") or {}
            morphology = block.get("morphology")
            if morphology is not None and (
                not isinstance(morphology, dict)
                or not morphology.get("printed") or morphology.get("source") != ULIF_LABEL
                or morphology.get("pos") != binding.get("label")
                or any(morphology.get(key) != binding.get(key) for key in ("entry_id", "paradigm_section", "response_sha256"))
                or morphology.get("projection_sha256") != definition_digest(morphology)
            ):
                raise ValueError("unbound Atlas paradigm")
            head = binding.get("head", "")
            stress = (entry.get("stress") or (entry.get("enrichment") or {}).get("stress") or {}).get("form")
            if (not head or head != stress or head != entry.get("headword", head)
                    or head.replace(ACUTE, "") != entry.get("lemma", head).replace(ACUTE, "")
                    or binding.get("pos") != entry.get("pos") or not binding.get("entry_id")
                    or not binding.get("homonym_index") or not re.fullmatch("[0-9a-f]{64}", binding.get("response_sha256", ""))
                    or len(card.get("definitions", [])) != 1 or is_pointer_only(card["definitions"][0])):
                raise ValueError("unbound Atlas definition")
            if card["id"] == "ulif-short":
                if card.get("source") != ULIF_LABEL or card.get("source_url") != ULIF_URL or binding.get("ulif_gap") is not False:
                    raise ValueError("unbound ULIF source")
            elif (card.get("source") != "СУМ-20" or binding.get("ulif_gap") is not True or card.get("sense_order") != 1
                  or not re.fullmatch("[0-9a-f]{64}", card.get("content_sha256", ""))
                  or not card.get("wordid") or card.get("source_url") != f"https://sum20ua.com/?wordid={card['wordid']}"):
                raise ValueError("unbound official source")
    for side in entry.get("heteronyms") or []:
        if plain(side.get("headword", "")) != plain(entry["lemma"]):
            raise ValueError("unbound Atlas stress reading")
        validate_named_definitions(side, {} if descriptions is not None else None)


def main() -> int:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                            epilog="Exit codes: 0 both files written; 1 a dictionary was unavailable, nothing written. "
                                   "Next: scripts/lexicon/sync_curated_heteronyms_ts.py").parse_args()
    server = Sources()
    old_held = json.loads(HELD_PATH.read_text(encoding="utf-8"))
    words = sorted({*json.loads(KEPT_PATH.read_text(encoding="utf-8")), *old_held})
    kept: dict[str, Any] = {}
    held: dict[str, Any] = {}
    try:
        for word in words:
            records, articles = server.lookup(word)
            sides, reason = check_group(word, records, articles)
            if sides:
                kept[word] = sides
            else:
                held[word] = {"reason": reason, "ulif": [f"{record['head']} ({record['meaning']})".removesuffix(" ()") for record in records],
                              "sum20": [article["head"] for article in articles]}
    except LookupUnavailable as error:
        print(f"UNAVAILABLE, nothing written: {error}", file=sys.stderr)
        return 1
    # The next run reads its words from these two files. In this order each word is always in one of them,
    # and a file is only ever replaced by a complete one.
    for path, data in ((HELD_PATH, old_held | held), (KEPT_PATH, kept), (HELD_PATH, held)):
        atomic_write(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(f"checked {len(words)} groups; shown {len(kept)} groups, {sum(map(len, kept.values()))} sides; held {len(held)} groups")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
