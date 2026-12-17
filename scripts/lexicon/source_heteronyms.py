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
    "значитися": "ULIF explains зна́читися with числитися, which ВЕСУМ does not have and Антоненко-Давидович limits to counting",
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
