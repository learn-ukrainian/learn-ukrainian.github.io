#!/usr/bin/env python3
"""Check every Word Atlas heteronym against modern Ukrainian dictionaries (#8964).

For each group in ``curated_heteronyms.json`` and ``curated_heteronyms_held.json``
the program asks the local ``sources`` server for the ULIF records and the official
СУМ-20 articles of the lemma, takes its ВТС article from a file, and rewrites both
files. The ВТС file is an export of our own ``slovnyk_me_entries`` rows
(``dictionary_slug='vts'``), one JSON object per line with ``word``, ``source_url``,
``text`` and ``content_sha256``. The program never contacts a dictionary site.

A variant is kept when its stressed form is a headword of ULIF or СУМ-20 and
СУМ-20 or ВТС defines that same stressed headword. Its text is cut word for word
from that dictionary. A definition with a word that ВЕСУМ does not have, or with
a wording in ``CALQUES``, is left out, because ВТС prints some Russianisms. A group is shown when at least two kept
variants differ in meaning. Everything else goes to the held file with its reason
and searches.

A lookup that fails or is unavailable stops the run before either file changes;
it is never counted as a miss.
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
from collections.abc import Callable
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
KEPT_PATH = HERE / "curated_heteronyms.json"
HELD_PATH = HERE / "curated_heteronyms_held.json"
SERVER_URL = "http://127.0.0.1:8766/mcp"
ACUTE = "\u0301"
CONTROL_WORD = "атлас"  # СУМ-20 and ВЕСУМ must find this word before a miss is believed.
ULIF_LABEL = "«Словники України» (Український мовно-інформаційний фонд НАН України)"
SOURCE_LABELS = {"sum20": "СУМ-20", "vts": "ВТС"}
POS = {"іменник": "noun", "дієслово": "verb", "прикметник": "adj", "прислівник": "adv"}
CASES = ("називний", "родовий", "давальний", "знахідний", "орудний", "місцевий", "кличний")
# Usage labels and grammar labels that ВТС prints directly before a definition. Only usage labels are shown.
USAGE = ("анат|арх|архіт|астр|біол|бот|бухг|вет|військ|війс|геогр|геол|гірн|грам|діал|друк|ек|етн|жарг|жарт|заст|зах|"
         "збірн|зневаж|зневажл|зоол|ірон|іст|карт|книжн|кул|лайл|лінгв|літ|мат|мед|мет|мисл|міф|мор|муз|нар\\.-поет|"
         "нар-поет|перен|поет|політ|рел|розм|с\\. г|с-г|спец|спорт|тех|торг|уроч|фам|фіз|фізіол|фізл|філос|фін|фольк|хім|"
         "церк|шах|юр")
LABEL = rf"(?:(?:{USAGE})\.|рідко\.?|рідше\.?)"
GRAMMAR = r"(?:(?:ч|ж|с|мн|док|недок|перех|неперех|безос|прикм|присл|присудк|сл|невідм|перев)\.|без додатка|і|-)"
LABELS_AT_END = re.compile(rf"(?:(?<![\w-])(?:{LABEL}|{GRAMMAR})[\s,]*)+$")
# Dictionary abbreviations inside a definition; СУМ-20 cuts the last full stop of "і т. ін.".
ABBREVIATED = re.compile(rf"(?<!\w)(?:{LABEL}(?!\w)|(?:абстр|вигот|дієприкм|жін|ім|ін|мин|однокр|перев|пестл|прикм|прот|теп|ч)\.|ін$)",
                         re.IGNORECASE)
POINTS_BACK = re.compile(r"\bц(?:ей|я|е|і|ього|ієї|их|ьому|ій|ю|им|ією|ими)\b", re.IGNORECASE)
# Wordings of ВТС that a learner should not copy, with the source that says so. The text is left out, never changed.
CALQUES = {
    r"\bдан(?:ий|ого|ому|им|ої|ій|ою)\b": "UA-GEC F/Calque: даний → цей",
    r"\bзустріча\w*ся\b": "Антоненко-Давидович, «Зустрічатися без зустрічі»: not for траплятися",
    r"\bнанести удари\b": "Антоненко-Давидович, p. 162: such things are not наносять but завдають",
    r"\bДотримуватися чого-небудь, керуватися чимсь\b": "UA-GEC F/Collocation: слідувати правилам → дотримуватися правил",
    r"\bпри (?:переході|розробці)\b": "Антоненко-Давидович, «При чи за»: not for the time of an action",
    r"\bдомоуправлін": "a Soviet housing office, printed without a label",
    r"\bавангардна роль\b": "Soviet ideological wording, printed without a label",
}
# Both stresses have a text of their own, but the two say the same (Ukrainian review of PR 14019).
SAME_MEANING = {"загородка", "прозірний", "романець", "повищати", "слідувати"}
# Only the sense that ВТС prints after "||" tells these two stresses apart.
WITH_SUBSENSES = {"хлібець"}
# A shortened text may not end on one of these words.
FUNCTION_WORDS = {"а", "або", "без", "від", "для", "до", "з", "за", "зі", "й", "і", "із", "на", "над", "не", "о", "об", "по",
                  "під", "при", "про", "та", "у", "в", "чи", "час", "т", "що", "як", "який", "яка", "яке", "які"}
MAX_SENSES = 3
MAX_LABEL = 120


class LookupUnavailable(RuntimeError):
    """A dictionary could not be read. The run stops."""


class Sources:
    """Minimal client of the local ``sources`` MCP server."""

    def __init__(self, url: str = SERVER_URL) -> None:
        self.url, self.session, self.calls = url, "", 0
        self.vesum: dict[str, bool] = {}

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

    def lookup(self, lemma: str) -> dict[str, str]:
        """Read ULIF and СУМ-20."""
        sum20 = self.call("query_sum20", {"word": lemma})
        if not parse_sum20(sum20) and not parse_sum20(self.call("query_sum20", {"word": CONTROL_WORD})):
            raise LookupUnavailable(f"query_sum20: no official article for the control word {CONTROL_WORD} either")
        return {"ulif": self.call("query_ulif_records", {"words": [lemma], "detail": "compact"}), "sum20": sum20}

    def missing(self, definition: str) -> list[str]:
        """Words of a definition that ВЕСУМ does not have, and its calques. A joined word may be there in parts."""
        words = checked_words(definition)
        asked = {form for word in words for part in (word, *word.split("-")) for form in (part, part.lower())}
        if new := sorted(asked - set(self.vesum)):
            reply = self.call("verify_words", {"words": [CONTROL_WORD, *new]})
            answers = dict(re.findall(r"^- \*\*(.+?)\*\* — (FOUND|NOT FOUND)", reply, re.MULTILINE))
            if set(answers) != {CONTROL_WORD, *new} or answers[CONTROL_WORD] != "FOUND":
                raise LookupUnavailable(f"verify_words gave no full answer for: {definition}")
            self.vesum.update({word: answer == "FOUND" for word, answer in answers.items()})

        def known(word: str) -> bool:
            return self.vesum[word] or self.vesum[word.lower()]

        unknown = [word for word in words if not known(word) and not ("-" in word and all(map(known, word.split("-"))))]
        return unknown + calques(definition)


def read_vts(path: Path) -> dict[str, dict[str, str]]:
    """Read the stored ВТС articles and check each text against its hash."""
    rows = {}
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            if hashlib.sha256(row["text"].encode()).hexdigest() != row["content_sha256"]:
                raise LookupUnavailable(f"ВТС file: the text of {row['word']} does not match its hash")
            rows[row["word"]] = row
    if not rows:
        raise LookupUnavailable("ВТС file: no articles")
    return rows


def plain(text: str) -> str:
    """Lower-case spelling without stress marks."""
    return unicodedata.normalize("NFC", text).replace(ACUTE, "").replace("`", "").lower()


def parse_ulif(reply: str) -> list[dict[str, Any]]:
    """Return headword, grammar label and forms table of every ULIF record."""
    payload = json.loads(reply)
    record = payload["records"][0]
    entries = [entry for entry in record["entries"] if entry["status"] != "not_found"]
    answered = all(entry["verified"] for entry in entries) if record["entries"] else record.get("authoritative") is True
    if payload["local_copy"]["complete"] is not True or not answered:
        raise LookupUnavailable(f"ULIF answered {record['status']} for {record['word']}")
    return [{"head": unicodedata.normalize("NFC", entry["canonical_headword"]),
             "label": entry["grammatical_label"],
             "rows": next((part["rows"] for part in entry["sections"].get("paradigm", [])), [])}
            for entry in entries]


def parse_sum20(reply: str) -> list[dict[str, Any]]:
    """Return the official СУМ-20 articles. Mirror copies are not used.

    The server prints the labels of a sense and of its sub-senses together, so a
    labelled sense cannot be quoted faithfully. ``partial`` holds the senses without one;
    it is used when neither dictionary has a whole article for the stress.
    """
    if not reply.startswith(("**Official СУМ-20 ", "**СУМ-20 mirror ", "No official ")):
        raise LookupUnavailable(f"СУМ-20 gave an unknown answer: {reply[:80]!r}")
    articles = []
    for block in re.split(r"\n\n(?=\*\*)", reply)[1:]:
        head = re.match(r"\*\*([^*]+)\*\* \(([^)\n]*)", block)
        url = re.search(r"^\*\*URL\*\*: (https://sum20ua\.com/\S+)$", block, re.MULTILINE)
        senses = re.findall(r"^\d+\. (.+)$", block, re.MULTILINE)
        if head and url:
            labels = [label.rstrip(".") for label in re.findall(rf"(?<![\w-]){LABEL}", head[2])]
            clean = [_labelled(labels, re.sub(r"\s*;$", "", sense)) for sense in senses[:MAX_SENSES]
                     if re.match("[А-ЯІЇЄҐ]", sense)]
            name = unicodedata.normalize("NFC", re.sub(r"[\s\d]+$", "", head[1]).lower())
            articles.append({"head": name, "url": url[1], "aspect": _aspect(head[2]), "partial": clean,
                             "definitions": clean if len(clean) == len(senses[:MAX_SENSES]) else []})
    return articles


def _aspect(grammar: str) -> set[str]:
    """Aspect that a dictionary prints for the headword itself: the first one, or both joined by "і"."""
    found = re.search(r"(?<!\w)(недок|док)\.(?: і (недок|док)\.)?", grammar)
    return set(filter(None, found.groups())) if found else set()


def _labels(prefix: str) -> list[str]:
    """Usage labels printed directly before a definition, not those of an inflected form."""
    end = LABELS_AT_END.search(prefix.strip())
    return [label.rstrip(".") for label in re.findall(rf"(?<![\w-]){LABEL}", end[0])] if end else []


def _labelled(labels: list[str], text: str) -> str:
    shown = [label if label in ("рідко", "рідше") else f"{label}." for label in dict.fromkeys(labels)]
    return f"{', '.join(shown).rstrip('.')}. {text}" if shown else text


def _headword(token: str, lemma: str) -> str:
    """The stressed headword at the start of a token; its ending may be joined to it."""
    return next((token[:cut] for cut in range(len(lemma) + 1, len(token) + 1)
                 if plain(token[:cut]) == lemma), "")


def _stressed(name: str) -> str:
    """ВТС prints a backtick before the stressed vowel; the page needs the accent after it."""
    return unicodedata.normalize("NFC", re.sub(r"`(.)", rf"\1{ACUTE}", name).lower())


def _definition(sense: str) -> tuple[str, str]:
    """Split one ВТС sense into what precedes the definition and its first sentence."""
    sense = sense.split("||")[0]
    start = re.search(r"(?<![\w-])[А-ЯІЇЄҐ]", sense)
    if start is None:
        return sense, ""
    body = sense[start.start():]
    end = next((m.end() for m in re.finditer(r"\.(?=\s+\[?[А-ЯІЇЄҐ]|\s*$)", body)
                if not re.search(r"(?<!\w)(?:[А-ЯІЇЄҐ]|див|пор|напр|ім|св)$", body[:m.start()])), None)
    return sense[:start.start()], body[:end] if end else ""


def parse_vts(row: dict[str, str] | None, lemma: str) -> list[dict[str, Any]]:
    """Split a ВТС article into its homonyms, each with its stressed headword and definitions."""
    if row is None:
        return []
    entry = row["text"].partition(" Джерело:")[0]
    heads = [(m, name) for m in re.finditer(r"(?<!\S)(?:([IVX]+)\s+)?([А-ЯІЇЄҐа-яіїєґ'’`\u0301-]+)", entry)
             if (name := _headword(m[2], lemma))]
    if not heads:
        return []
    numbers = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
    unclear = [{"head": _stressed(heads[0][1]), "url": row["source_url"], "aspect": set(), "definitions": [],
                "unclear": True}]
    if len(heads) > 1 or heads[0][0][1]:
        heads = [(m, name) for m, name in heads if m[1]]
        if not heads or [m[1] for m, _ in heads] != numbers[:len(heads)]:
            return unclear
    if re.search(rf"(?<!\S){numbers[len(heads)]}\s+(?!\d)", entry):
        return unclear  # One more numbered homonym has no readable headword: its meaning would join the one before it.
    homonyms = []
    for number, (head, name) in enumerate(heads):
        end = heads[number + 1][0].start() if number + 1 < len(heads) else None
        senses = re.split(r"\d+》|\|\|" if lemma in WITH_SUBSENSES else r"\d+》", entry[head.start(2) + len(name):end])
        shared = _labels(senses[0]) if len(senses) > 1 else []
        definitions: list[str] = []
        aspect = _aspect(senses[0] if len(senses) > 1 else _definition(senses[0])[0])
        for sense in (senses if lemma in WITH_SUBSENSES else senses[1:] or senses):
            prefix, text = _definition(sense)
            if text and not re.search(r"(?<!також )у сполуч", prefix):
                used_as = re.search(r"у знач\. (\w+)\.", prefix)
                if used_as and used_as[1] not in ("ім", "прикм"):
                    continue  # Printed for one form of the word, e.g. its instrumental used as an adverb.
                text = _labelled(shared + _labels(prefix), f"{used_as[0]} {text}" if used_as else text)
                definitions += [text] if text not in definitions else []
        homonyms.append({"head": _stressed(name), "url": row["source_url"], "aspect": aspect,
                         "definitions": definitions[:MAX_SENSES]})
    return homonyms


def _morphology(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Forms of the one ULIF table that all records of this stressed headword share."""
    if not records or any(record != records[0] for record in records):
        return {"paradigm": {"kind": "other"}}
    label = records[0]["label"]
    table = {row[0]: [cell.replace("*", "") for cell in row[1:]] for row in records[0]["rows"] if len(row) == 3}
    paradigm: dict[str, Any] = {"kind": "other"}
    if label.startswith("іменник") and all(case in table for case in CASES):
        paradigm = {"kind": "noun", "cases": {
            case: {"singular": table[case][0], "plural": table[case][1]} for case in CASES}}
    return {"pos": label, "source": ULIF_LABEL, "paradigm": paradigm}


def _short(text: str) -> str:
    """First definition for the tab, cut at a word and marked when it is long."""
    if len(text) <= MAX_LABEL:
        return text
    words = text[:MAX_LABEL].split(" ")[:-1]
    while (cut := " ".join(words)).count("(") > cut.count(")") or plain(words[-1]).strip(".,;:–") in {*FUNCTION_WORDS, ""}:
        words.pop()
    return cut.rstrip(",;:") + "…"


def _words(definition: str) -> list[str]:
    """Words of a definition without its usage labels and numbers: "вугор I" alone does not tell a learner which one."""
    words = re.findall(r"[\w\u0301]+", re.sub(rf"^(?:{LABEL},?\s*)+", "", definition))
    return [word for word in words if not re.fullmatch(r"[IVX]+|\d+", word)]


def calques(definition: str) -> list[str]:
    """Wordings of a definition that are on the calque list."""
    return [found[0] for pattern in CALQUES if (found := re.search(pattern, definition, re.IGNORECASE))]


def checked_words(definition: str) -> list[str]:
    """Words that ВЕСУМ must have: all but dictionary abbreviations and Roman numbers."""
    text = ABBREVIATED.sub(" ", definition.replace(ACUTE, ""))
    return [word for word in re.findall(r"[^\W\d_]+(?:[-'’ʼ][^\W\d_]+)*", text) if not re.fullmatch("[IVX]+", word)]


def is_distinct(entry: dict[str, Any], others: list[dict[str, Any]]) -> bool:
    """True when one definition says more than every definition of the other stresses."""
    def texts(items: list[dict[str, Any]]) -> list[list[str]]:
        return [_words(text) for item in items for card in item["definition_cards"] for text in card["definitions"]]

    return any(plain(" ".join(words)) != plain(entry["headword"])
               and all(other[:len(words)] != words for other in texts(others)) for words in texts([entry]))


def has_stress(head: str, found: dict[str, list[dict[str, Any]]]) -> bool:
    """True when ULIF or СУМ-20 prints exactly this stressed headword."""
    return any(part["head"].lower() == head for name in ("ulif", "sum20") for part in found[name])


def single_reading(head: str, heads: list[str], found: dict[str, list[dict[str, Any]]]) -> str:
    """An old variant with two stress marks stands for the one confirmed stress that its group does not have yet."""
    if head.count(ACUTE) < 2 or has_stress(head, found):
        return head
    parts = head.split(ACUTE)
    readings = ["".join(part + ACUTE * (number == kept) for number, part in enumerate(parts)) for kept in range(len(parts) - 1)]
    fits = [reading for reading in readings if reading not in heads and has_stress(reading, found)]
    return fits[0] if len(fits) == 1 else head


def check_variant(head: str, found: dict[str, list[dict[str, Any]]],
                  missing: Callable[[str], list[str]]) -> tuple[dict[str, Any] | None, str]:
    """Return the sourced entry of one stressed headword, or the reason it is held."""
    records = ([record for record in found["ulif"] if record["head"] == head]
               or [record for record in found["ulif"] if record["head"].lower() == head])  # ULIF prints Ма́сниця.
    stress = ULIF_LABEL if records else SOURCE_LABELS["sum20"]
    if head.count(ACUTE) > 1 or not has_stress(head, found):
        both = any(record["head"].count(ACUTE) > 1 for record in found["ulif"])
        return None, ("ULIF prints two stresses in one headword" if both
                      else "stressed form is not a headword in ULIF or СУМ-20")
    if missing(head.replace(ACUTE, "")):
        return None, "ВЕСУМ does not have the word"
    aspect = {name for record in records for name in re.findall(r"(недок|док)онаного", record["label"])}
    unknown: list[str] = []
    swapped = False
    for name, field in (("sum20", "definitions"), ("vts", "definitions"), ("sum20", "partial")):
        parts = []
        for part in (part for part in found[name] if part["head"] == head):
            if aspect and part["aspect"] and not aspect & part["aspect"]:
                swapped = True  # The article belongs to the other stress, or one of the two dictionaries is wrong.
                continue
            texts, left_out = [], False
            for text in part[field]:
                faults = missing(text)
                unknown, left_out = unknown + faults, left_out or bool(faults)
                # "Fruit of this plant" says nothing once the definition of the plant is left out.
                if not faults and not (left_out and POINTS_BACK.search(text)):
                    texts.append(text)
            if texts:
                parts.append({**part, "definitions": texts})
        if parts:
            cards = [{"id": f"{name}-{number}", "source": SOURCE_LABELS[name], "source_url": part["url"],
                      "definitions": part["definitions"]} for number, part in enumerate(parts, 1)]
            pos = next((value for key, value in POS.items() if records and records[0]["label"].startswith(key)), None)
            # The explicit empty fields stop the page from showing the unstressed word's values under one stress.
            return {"headword": head, "short_label": _short(parts[0]["definitions"][0]), "gloss": None, "pos": pos,
                    "cefr": None, "heritage_status": None, "pronunciation": None,
                    "stress": {"form": head, "source": stress}, "morphology": _morphology(records),
                    "definition_cards": cards, "examples": [],
                    "sections": {"synonyms": None, "antonyms": None}}, ""
    if swapped:
        return None, "the dictionaries disagree on which stress has which aspect"
    if unknown:
        return None, ("every definition has a word that ВЕСУМ does not have or a listed calque: "
                      + ", ".join(dict.fromkeys(unknown)))
    if any(part.get("unclear") for part in found["vts"]):
        return None, "ВТС has the word, but does not say which of its meanings belongs to which stress"
    return None, "СУМ-20 and ВТС give no definition under this stressed form"


def check_group(lemma: str, heads: list[str], replies: dict[str, str], vts: dict[str, str] | None,
                missing: Callable[[str], list[str]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Return the shown entries and the held record of one group. Either may be empty."""
    found = {"ulif": parse_ulif(replies["ulif"]), "sum20": parse_sum20(replies["sum20"]),
             "vts": parse_vts(vts, lemma)}
    heads = [single_reading(head, heads, found) for head in heads]
    # One request for all words of the group; the single questions below are then answered from memory.
    missing("\n".join(text for part in [{"definitions": [lemma]}] + found["sum20"] + found["vts"]
                      for text in part["definitions"] or part.get("partial", [])))
    checked = [(head, *(check_variant(head, found, missing) if head not in heads[:number] else
                        (None, "the group already has this stressed headword")))
               for number, head in enumerate(heads)]
    kept = [entry for _, entry, _ in checked if entry]
    few = sum(has_stress(head, found) for head in heads) < 2
    reasons = [{"headword": head, "reason": "meaning not checked: the group has no second confirmed stress"
                if few and has_stress(head, found) else reason} for head, entry, reason in checked if not entry]
    group_reason = ""
    if len(kept) < 2:
        group_reason = "fewer than two variants confirmed"
    elif lemma in SAME_MEANING or not all(is_distinct(entry, [other for other in kept if other is not entry]) for entry in kept):
        group_reason = "the dictionary text does not tell the stresses apart"
    if group_reason:
        reasons += [{"headword": entry["headword"], "reason": "confirmed, but the group is held"} for entry in kept]
        kept = []
    if not reasons:
        return kept, {}
    searches: dict[str, Any] = {name: sorted({part["head"] for part in parts}) for name, parts in found.items()}
    if vts is None:
        searches["vts"] = "no stored article"
    return kept, {"reason": group_reason or "group shown without these variants", "variants": reasons,
                  "stressed_headwords_found": searches}


def read_groups() -> dict[str, list[str]]:
    """Every group and variant of both files, so that no run can lose one."""
    groups: dict[str, list[str]] = {}
    for lemma, entries in json.loads(KEPT_PATH.read_text(encoding="utf-8")).items():
        groups[lemma] = [entry["headword"] for entry in entries]
    for lemma, held in json.loads(HELD_PATH.read_text(encoding="utf-8"))["groups"].items():
        groups.setdefault(lemma, []).extend(variant["headword"] for variant in held["variants"])
    return groups


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="Exit codes: 0 both files written; 1 a dictionary was unavailable, "
                                            "nothing written. Next: scripts/lexicon/sync_curated_heteronyms_ts.py")
    parser.add_argument("--vts", type=Path, required=True, help="JSONL export of the stored ВТС articles")
    parser.add_argument("--cache", type=Path, help="Directory of raw server replies to reuse and fill; default: none")
    args = parser.parse_args()
    server, groups = Sources(), read_groups()
    kept: dict[str, Any] = {}
    held: dict[str, Any] = {}
    ulif_copies: set[str] = set()
    try:
        vts = read_vts(args.vts)
        for lemma, heads in groups.items():
            saved = args.cache / f"{lemma}.json" if args.cache else None
            if saved and saved.is_file():
                replies = json.loads(saved.read_text(encoding="utf-8"))
            else:
                replies = server.lookup(lemma)
                if saved:
                    saved.write_text(json.dumps(replies, ensure_ascii=False), encoding="utf-8")
            ulif_copies.add(json.loads(replies["ulif"])["local_copy"]["source_fingerprint"])
            shown, left = check_group(lemma, heads, replies, vts.get(lemma), server.missing)
            if shown:
                kept[lemma] = shown
            if left:
                held[lemma] = left
    except LookupUnavailable as error:
        print(f"UNAVAILABLE, nothing written: {error}", file=sys.stderr)
        return 1
    searches = {"ulif": "query_ulif_records(lemma)", "sum20": "query_sum20(lemma), official articles only",
                "vts": "stored slovnyk_me_entries row of the lemma, dictionary_slug vts",
                "vesum": "verify_words(words of each definition)"}
    words = sorted({word for entries in kept.values() for entry in entries for card in entry["definition_cards"]
                    for text in card["definitions"] for word in checked_words(text)})
    inputs = {"ulif_source_fingerprint": sorted(ulif_copies), "vts_file_sha256": hashlib.sha256(args.vts.read_bytes()).hexdigest()}
    for path, data in ((KEPT_PATH, kept), (HELD_PATH, {"searches": searches, "inputs": inputs, "groups": held,
                                                         "words_found_in_vesum": words})):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    held_count = sum(len(group["variants"]) for group in held.values())
    print(f"checked {len(groups)} groups, {sum(map(len, groups.values()))} variants; "
          f"shown {len(kept)} groups, {sum(map(len, kept.values()))} variants; held {held_count} variants")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
