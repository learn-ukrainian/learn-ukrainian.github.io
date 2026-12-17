"""Recount the pinned inputs in docs/atlas/ukrainian-data-overview.md."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import subprocess
import unicodedata
import zipfile
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen

from scripts.atlas.a1_v9.sources import digest as certificate_digest
from scripts.audit.atlas_entry_model_census import build_entry_model_census
from scripts.lexicon.source_attribution import ESUM_LABEL, normalize_academic_label
from scripts.practice.ulif_synonym_groups import plain
from scripts.practice_deck.io import _decode_package

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = "ff4a5916340daddc78aa37556ddf81c496c878ee"
SHIPPED = "dab26a4d2f235c307c3096b3fbdc234a31cd761f"
DIGESTS = {
    "atlas.zip": "78410e752029ee3c053040f8395c3f869b7fa6e0e25fd774bbc5117d9f7bcf3e",
    "practice.gz": "b535407c90c0e4875340673eaa77ee3b2146db89743a2bd127c8e09d77946af3",
    "manifest.json": "ca182bf5829f3ed4daa80c2394eb87e28879c3f1dc5088eef689f495b97e4f75",
    "word-cards.jsonl": "45bd9c9325a3b4221c86d1663d784e96a7edc096674415445d37113f793189e6",
    "pairs.json": "e02fcdd689a992d814f95ef4e99eb35378cde983de09e80884c8e1c71ac5f5fb",
    "ulif-pairs.json": "f9d35456d4716f29c36bc99d57838e7fdf19c578a55eb3e3ce074c768a34e18e",
}
ATLAS_MANIFEST = "626906d480dd33beeab29d64d2a76796d82a6a05f3ffee241182895d2b3ca1e0"
ULIF_FINGERPRINT = "d1d1a93417fe55ec1be950956138089d98d3604c9a85b22603ff577cc594bf12"
A1 = "registry/atlas/a1-v9"
MODEL = "registry/projects/open_model_data/release"
RELATIONS = ("synonyms", "antonyms")
SOVIET = re.compile(r"(?:[СC][УY][МM]|SUM)[\s\-‐‑‒–—]*11|в\s+11\s+томах|sum\.in\.ua|slovnyk\.me/dict/sum/", re.I)
ULIF_MATCH_TRANSLATION = str.maketrans({"’": "'", "ʼ": "'", "`": "'", "\u0300": None, "\u0301": None})
PINS = {
    "site/src/lib/lexicon/curated-heteronyms.ts": "e173ad1325b00076e4cbb4e9668f56cdc1277495",
    "site/src/lexicon/WordAtlasArticle.tsx": "8dfacd38090283b8ac5257e0f33451019b14cbd3",
    "site/src/lib/lexicon/soviet-citation-withholding.ts": "6aeefb2eb5bf7c8fe32d3ce1cebb5a7bfc601adc",
    "site/src/data/lexicon-daily-pool.json": "b735e17effe90ac2206ad0ad2fd9e33aa939c71b",
}
CANDIDATE_FILES = {
    "lib/lexicon/unsourced-description.ts": "e32e68787430673e9b1c13ce925c1b02353bb76c4f09a5541b0df7d23998e197",
    "lib/lexicon/heritage-severity.ts": "dc18cb2a6b54d978286b825bebbe2be420c6a109734b18d0972f0164e75ddc2a",
    "data/lexicon-browse-meta.json": "a4d88f04de270d9ae2d8e5bb6f603695de305f8db71f3496cf5608c3db3d87b6",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT, timeout=30)


def at_snapshot(path: str) -> bytes:
    return git("show", f"{SNAPSHOT}:{path}")


def verify_digest(data: bytes, digest: str, label: str) -> bytes:
    actual = hashlib.sha256(data).hexdigest()
    if actual != digest:
        raise ValueError(f"{label} SHA-256 mismatch: {actual}")
    return data


def pinned(inputs: Path, name: str) -> bytes:
    return verify_digest((inputs / name).read_bytes(), DIGESTS[name], name)


def cyrillic_majority(text: str | None) -> bool:
    letters = [c for c in text or "" if c.isalpha()]
    cyrillic = sum("CYRILLIC" in unicodedata.name(c, "") for c in letters)
    return 2 * cyrillic > len(letters)


def source_name(label: str) -> str:
    """Fold display aliases after removing source locators, one clause at a time."""
    text = label.removeprefix("slovnyk.me: ").split(" → ", 1)[0].split(": ", 1)[0].strip()
    if SOVIET.search(text):
        return "SUM-11"
    text = normalize_academic_label(re.sub(r"\s+\((?:etymology of )?base form .+\)$", "", text))
    folded = text.casefold()
    if folded in {"втс", "vts"} or folded.startswith("великий тлумачний словник"):
        return "VTS"
    if re.match(r"^(?:сум|sum)[ -]?20\b", folded) or folded.startswith("словник української мови у 20 томах"):
        return "SUM-20"
    if "грінченк" in folded:
        return "Hrinchenko"
    if "караванськ" in folded:
        return "Karavansky"
    if folded == "словник синонімів української мови":
        return "Academic synonyms"
    if "горох" in folded and "есум" in folded:
        return "ESUM via Horokh"
    if folded.startswith("есум") or text.split(", т. ", 1)[0] == ESUM_LABEL:
        return "ESUM"
    if "kaikki/wiktionary" in folded:
        return "Wiktionary via Kaikki"
    if "wiktionary" in folded or "вікісловник" in folded:
        return "Wiktionary"
    if folded.startswith(("dmklinger", "learner_english_gloss", "e2u.org.ua")):
        return folded.split(maxsplit=1)[0]
    return text


def sources(row: dict) -> set[str]:
    label = row.get("source") or ""
    names = {source_name(clause) for clause in re.split(r" \+ | / ", label)} - {""}
    if SOVIET.search(label):
        names.add("SUM-11")
    return names


def active_atlas(inputs: Path):
    with zipfile.ZipFile(inputs / "atlas.zip") as archive:
        pointer = json.loads(archive.read("atlas/current.json"))
        manifest_path = PurePosixPath("atlas") / pointer["manifestUrl"]
        manifest = json.loads(verify_digest(archive.read(str(manifest_path)), ATLAS_MANIFEST, "Atlas manifest"))
        for shard in manifest["entries"]["shards"].values():
            compressed = archive.read(str(manifest_path.parent / shard["url"]))
            records = json.loads(gzip.decompress(compressed))["records"]
            if len(records) != shard["count"]:
                raise ValueError("Atlas entry shard count mismatch")
            yield from records


def atlas_counts(records: list[dict]) -> tuple[dict, list[dict]]:
    routes: Counter[str] = Counter()
    fields: defaultdict[str, Counter] = defaultdict(Counter)
    flags = []
    order: defaultdict[str, Counter] = defaultdict(Counter)
    totals: Counter[str] = Counter()
    etymology_esum_routes = 0
    for record in records:
        routes[record["kind"]] += 1
        entry = record["entry"]
        enrichment = entry.get("enrichment") or {}
        sections = entry.get("sections") or {}
        if record["kind"] == "article" and cyrillic_majority(entry.get("gloss")):
            flags.append(record)
        for key in ("morphology", "stress", "etymology", "translation", "literary_attestation", "examples"):
            value = enrichment.get(key)
            if value:
                totals[key] += 1
                items = value if isinstance(value, list) else [value]
                names = set().union(*(sources(item) for item in items))
                fields[key].update(names)
                if key == "etymology" and not names.isdisjoint({"ESUM", "ESUM via Horokh"}):
                    etymology_esum_routes += 1
        for key in RELATIONS:
            if section := sections.get(key):
                totals[key] += 1
                fields[key].update(sources(section))
        cards = [source_name(card["source"]) for card in enrichment.get("definition_cards", [])]
        fields["definition_cards"].update(set(cards))
        if {"VTS", "SUM-20"}.issubset(cards):
            for kind in ("all_routes", record["kind"]):
                order[kind]["both"] += 1
                order[kind]["VTS-first"] += cards.index("VTS") < cards.index("SUM-20")
    census = build_entry_model_census({"entries": [record["entry"] for record in records]})
    return {
        "routes": routes,
        "entry_model_control": {key: census[key] for key in ("manifest_records", "non_entry_records")},
        "unsourced_cyrillic_majority": len(flags),
        "field_totals": totals,
        "field_sources": fields,
        "etymology_esum_routes": etymology_esum_routes,
        "definition_order": order,
        "embedded_stress_pair_routes": sum(bool(record["entry"].get("heteronyms")) for record in records),
    }, flags


def practice_counts(inputs: Path) -> tuple[dict, list[dict]]:
    pointer = json.loads(at_snapshot("site/src/data/lexicon-practice-deck.pointer.json"))
    files = _decode_package(gzip.decompress(pinned(inputs, "practice.gz")), pointer)
    rows: defaultdict[str, list[dict]] = defaultdict(list)
    for name, data in files:
        kind = name.removeprefix("practice-").split(".", 1)[0]
        rows[kind].extend(json.loads(data)["items" if kind == "index" else kind])
    glosses = [row["gloss"] for row in rows["lexemes"] if row.get("gloss")]
    cyrillic = sum(map(cyrillic_majority, glosses))
    day_rows = json.loads(at_snapshot("site/src/data/lexicon-daily-pool.json"))
    return {
        "files": len(files),
        "rows": {key: len(value) for key, value in rows.items()},
        "populated_glosses": len(glosses),
        "cyrillic_majority_glosses": cyrillic,
        "other_glosses": len(glosses) - cyrillic,
        "stress_sources": Counter(row.get("source", "unlabelled") for row in rows["stress"]),
        "classification_sources": Counter(row.get("source", "unlabelled") for row in rows["classify"]),
        "form_prompts_labelled": sum(bool(row.get("source")) for row in rows["paradigm"]),
        "cloze_sources": Counter((row.get("attribution") or {}).get("source", "unlabelled") for row in rows["cloze"]),
        "daily": {
            "rows": len(day_rows),
            "glosses": sum(bool(row.get("gloss")) for row in day_rows),
            "textbook_examples": sum(
                bool(row.get("example")) and (row.get("exampleProvenance") or {}).get("source") == "textbook"
                for row in day_rows
            ),
        },
    }, rows["lexemes"]


def card_counts(inputs: Path) -> dict:
    manifest = json.loads(pinned(inputs, "manifest.json"))
    data = verify_digest(pinned(inputs, "word-cards.jsonl"), manifest["dataset_sha256"], "Word Cards manifest dataset")
    cards = [json.loads(line) for line in BytesIO(data)]
    assertions: defaultdict[str, Counter] = defaultdict(Counter)
    per_card: defaultdict[str, Counter] = defaultdict(Counter)
    for card in cards:
        cited = set()
        for field in card["fields"]:
            kind, source = field["field"], field["citation"]["source_id"]
            assertions[kind][source] += 1
            cited.add((kind, source))
        for kind, source in cited:
            per_card[kind][source] += 1
    citation_count = sum(count.total() for count in assertions.values())
    if (len(cards), citation_count) != (manifest["card_count"], manifest["field_citation_count"]):
        raise ValueError("Word Cards manifest totals disagree with JSONL")
    words = json.loads(at_snapshot(f"{A1}/words.json"))["rows"]
    receipt = json.loads(at_snapshot(f"{A1}/receipt.json"))
    records = [json.loads(line) for line in BytesIO(at_snapshot(f"{A1}/records.jsonl"))]
    statuses = Counter(record["publication"]["status"] for record in records)
    if certificate_digest(records) != receipt["records_sha256"] or statuses != receipt["status"]:
        raise ValueError("A1 certificate records disagree with receipt")
    return {
        "pilot_status": Counter(card["status"] for card in cards),
        "pilot_citations": citation_count,
        "pilot_sources_by_assertion": assertions,
        "pilot_sources_by_card": per_card,
        "a1_list_rows": len(words),
        "a1_certificate_records": len(records),
        "a1_certificate_status": statuses,
        "a1_definition_locators": Counter(
            sense["definition_locator"].split(":", 1)[0]
            for record in records
            for sense in record["senses"]
            if sense.get("definition")
        ),
    }


def pair_counts(groups: dict, *, fallback: bool) -> dict:
    variants = [variant for group in groups.values() for variant in group]
    blocks: Counter = Counter()
    variants_by_source: Counter = Counter()
    box_count = 0
    for variant in variants:
        definitions = variant.get("definition_cards", [])
        if fallback:
            definitions = [variant["meaning"]] if variant.get("meaning") else []
        names = [sources(box) for box in definitions]
        box_count += len(definitions)
        for box_sources in names:
            blocks.update(box_sources)
        variants_by_source.update(set().union(*names))
    return {
        "groups": len(groups),
        "variants": len(variants),
        "english_glosses": sum(bool(variant.get("gloss")) for variant in variants),
        "definition_boxes": box_count,
        "boxes_by_source": blocks,
        "variants_by_source": variants_by_source,
    }


def pair_stress_counts(groups: dict) -> dict[str, int]:
    sides = sum(map(len, groups.values()))
    sum11_sides = sum11_groups = 0
    for group in groups.values():
        affected = sum("SUM-11" in sources(side.get("stress") or {}) for side in group)
        sum11_sides += affected
        sum11_groups += bool(affected)
    return {"groups": len(groups), "sides": sides, "sum11_sides": sum11_sides, "sum11_groups": sum11_groups}


def model_counts() -> dict:
    names = git("ls-tree", "-r", "--name-only", "-z", SNAPSHOT, "registry/artifacts").decode().split("\0")
    inventories = {
        Path(name).stem: len(json.loads(at_snapshot(name))["entries"])
        for name in names
        if Path(name).match("open_model_*.manifest.json")
    }
    releases = ("uldr_v05_grammar_valency", "uldr_v06_general_assistant")
    correction = "correction_protection_v1"
    coverage = json.loads(at_snapshot(f"{MODEL}/{correction}/coverage.json"))
    return {
        "inventory_sets": len(inventories),
        "stored_files_by_set": inventories,
        "stored_files": sum(inventories.values()),
        "registered_rows": {
            release: json.loads(at_snapshot(f"{MODEL}/{release}/sft/manifest.json"))["total_trajectories"]
            for release in releases
        },
        "tombstones": {
            release: next(
                line
                for line in at_snapshot(f"{MODEL}/{release}/TOMBSTONE.md").decode().split("\n")
                if line.startswith("# ")
            )
            for release in (*releases, correction)
        },
        "former_public_cases": coverage["public_product"]["cases"],
        "former_full_bundle_source_families": coverage["full_bundle"]["source_family"],
    }


# Bundle the original reader and renderer in memory. Paths come from the audit
# command, while the entry records and practice rows are passed as JSON.
BUNDLE = r"""
const { createRequire } = require("node:module");
const Module = require("node:module");
const path = require("node:path");
const [reader, candidate, modules] = process.argv.slice(1);
setTimeout(() => { console.error("Shipped reader replay timed out"); process.exit(1); }, 120_000).unref();
const req = createRequire(path.join(modules, "../package.json"));
const contents = [
  'import { createInterface } from "node:readline";',
  'import { createElement } from "react";',
  'import { renderToStaticMarkup } from "react-dom/server";',
  'import Article from ' + JSON.stringify(reader + "/site/src/lexicon/WordAtlasArticle.tsx") + ';',
  'import { withholdLegacySovietCitations } from ' +
    JSON.stringify(reader + "/site/src/lib/lexicon/soviet-citation-withholding.ts") + ';',
  'import { getEffectiveHeteronyms } from ' +
    JSON.stringify(reader + "/site/src/lib/lexicon/curated-heteronyms.ts") + ';',
  'import { withoutDisabledPracticeModes } from ' +
    JSON.stringify(reader + "/site/src/lib/lexicon/srs.ts") + ';',
  'import { withholdUnsourcedDescription } from ' +
    JSON.stringify(candidate + "/site/src/lib/lexicon/unsourced-description.ts") + ';',
  PROCESS_INPUT,
].join("\n");
const { outputFiles } = req("esbuild").buildSync({
  stdin: { contents, resolveDir: reader, sourcefile: "overview.mjs" },
  nodePaths: [modules], bundle: true, write: false, platform: "node", outdir: reader,
  jsx: "automatic", logLevel: "error",
  define: { "import.meta.env": "{}", "import.meta.glob": "emptyGlob" },
  banner: { js: "const emptyGlob = () => ({});" },
});
new Module("overview.cjs")._compile(outputFiles.find((file) => file.path.endsWith(".js")).text, "overview.cjs");
"""

PROCESS_INPUT = r"""
const types = ["synonyms", "antonyms"];
const relationLabel = /(?:СУМ|SUM)[-_‐‑‒–— ]?11|в\s+11\s+томах/i;
const relationLink = /sum\.in\.ua|slovnyk\.me\/dict\/sum\//i;
const hasLabel = (section) => relationLabel.test(section?.source ?? "");
const hasLink = (section) => (section?.source_urls ?? []).some((url) => relationLink.test(url));
const relation = (entry, kind) => entry.sections?.[kind];
const count = {
  raw: { synonyms: 0, antonyms: 0 }, retained: { synonyms: 0, antonyms: 0 },
  retained_ordinary: { synonyms: 0, antonyms: 0 },
  base_labels: 0, base_links: 0, fallback_articles: 0,
  affected: { synonyms: 0, antonyms: 0, either: 0, first_tab: 0 },
  rendered: { either: 0, first_tab: 0 },
  candidate: { hides: 0, previously_flagged_kept: 0, newly_hidden: 0 },
  controls: { affected_first_tab: [], affected_later_tab: [], ordinary: [] },
};
function render(record, version, date) {
  return renderToStaticMarkup(createElement(Article, { record, manifestVersion: version, generatedAt: date }));
}
function renderedLabels(html) {
  return [...html.matchAll(/<span class="src">([^<]+)<\/span>/g)].some((match) => relationLabel.test(match[1]));
}
function countRecord(record, flagged, version, date) {
  const { entry } = record;
  if (record.kind === "article" && entry.gloss?.trim()) {
    const hidden = withholdUnsourcedDescription(entry.gloss) == null;
    count.candidate.hides += Number(hidden);
    count.candidate.previously_flagged_kept += Number(flagged && !hidden);
    count.candidate.newly_hidden += Number(!flagged && hidden);
  }

  const projected = withholdLegacySovietCitations(entry);
  const projectedRecord = { ...record, entry: projected };
  const tabs = getEffectiveHeteronyms(projectedRecord);
  const ordinary = record.kind === "article" && !(tabs?.length > 1);
  for (const kind of types) {
    const hadLabel = hasLabel(relation(entry, kind));
    const base = relation(projected, kind);
    count.raw[kind] += Number(hadLabel);
    count.base_labels += Number(hasLabel(base));
    count.base_links += Number(hasLink(base));
    const retained = hadLabel && Boolean(base?.items?.length);
    count.retained[kind] += Number(record.kind === "article" && retained);
    count.retained_ordinary[kind] += Number(ordinary && retained);
  }

  if (ordinary && types.some((kind) => hasLabel(relation(entry, kind))) &&
      count.controls.ordinary.length < 3) {
    if (renderedLabels(render(projectedRecord, version, date))) throw new Error("Ordinary control retained a citation");
    count.controls.ordinary.push(record.slug);
  }
  if (record.kind !== "article" || !(tabs?.length > 1)) return;

  count.fallback_articles++;
  const affected = types.filter((kind) => tabs.some((tab) => hasLabel(relation(tab, kind))));
  if (affected.length === 0) return;
  count.affected.either++;
  for (const kind of affected) count.affected[kind]++;
  const first = types.some((kind) => hasLabel(relation(tabs[0], kind)));
  count.affected.first_tab += Number(first);
  const panels = render(projectedRecord, version, date).split(/<div id="heteronym-panel-\d+"/).slice(1);
  const rendered = panels.map(renderedLabels);
  count.rendered.either += Number(rendered.some(Boolean));
  count.rendered.first_tab += Number(Boolean(rendered[0]));
  const controls = first ? count.controls.affected_first_tab : count.controls.affected_later_tab;
  if (rendered.some(Boolean) && controls.length < 2) controls.push(record.slug);
}

async function main() {
  const lines = createInterface({ input: process.stdin })[Symbol.asyncIterator]();
  const { lexemes, version, date } = JSON.parse((await lines.next()).value);
  for await (const line of lines) {
    const { record, flagged } = JSON.parse(line);
    countRecord(record, flagged, version, date);
  }
  const practice = withoutDisabledPracticeModes({ lexemes, index: [], synonym: [] });
  count.practice_glosses_visible = practice.lexemes.filter((row) => row.gloss || row.glossClean).length;
  console.log(JSON.stringify(count));
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
"""


def replay_reader(
    args: argparse.Namespace,
    records: list[dict],
    flagged: list[dict],
    lexemes: list[dict],
) -> dict:
    for name, blob_id in PINS.items():
        data = (args.reader / name).read_bytes()
        if data != git("show", f"{SHIPPED}:{name}"):
            raise ValueError(f"Reader differs from shipped Git blob {blob_id} at {name}")
    for name, checksum in CANDIDATE_FILES.items():
        verify_digest((args.candidate / "site/src" / name).read_bytes(), checksum, name)
    flagged_slugs = {record["slug"] for record in flagged}
    with zipfile.ZipFile(args.inputs / "atlas.zip") as archive:
        pointer = json.loads(archive.read("atlas/current.json"))
    header = {"lexemes": lexemes, "version": pointer["dataVersion"], "date": pointer["generatedAt"]}
    script = "const PROCESS_INPUT = " + json.dumps(PROCESS_INPUT) + ";\n" + BUNDLE
    with subprocess.Popen(
        [
            "node",
            "-e",
            script,
            str(args.reader.resolve()),
            str(args.candidate.resolve()),
            str(args.node_modules.resolve()),
        ],
        text=True,
        encoding="utf-8",
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as reader:
        assert reader.stdin is not None and reader.stdout is not None
        with reader.stdin as stream:
            stream.write(json.dumps(header, ensure_ascii=False) + "\n")
            for record in records:
                row = {"record": record, "flagged": record["slug"] in flagged_slugs}
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        try:
            status = reader.wait(timeout=120)
        except subprocess.TimeoutExpired:
            reader.kill()
            raise
        if status:
            raise RuntimeError(f"Shipped reader replay exited {status}")
        output = reader.stdout.read()
    report: dict = json.loads(output)
    return report


def ulif_counts(flagged: list[dict], sources_url: str) -> dict:
    """Count potential coverage from checked DictUA records and their own group text."""
    counts: Counter[str] = Counter()
    multiplicity = Counter(plain(record["entry"]["lemma"]) for record in flagged)
    lemmas = sorted(multiplicity)
    for start in range(0, len(lemmas), 200):
        batch = lemmas[start : start + 200]
        request = Request(
            sources_url,
            data=json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": start,
                    "method": "tools/call",
                    "params": {"name": "query_ulif_records", "arguments": {"words": batch, "detail": "compact"}},
                }
            ).encode(),
            headers={"Accept": "application/json, text/event-stream", "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=60) as response:
            result = json.load(response)["result"]
        if result.get("isError"):
            raise ValueError(f"Sources rejected ULIF batch starting at {start}")
        payload = json.loads(result["content"][0]["text"])
        local_copy = payload["local_copy"]
        rows = payload["records"]
        if not local_copy["complete"] or local_copy["source_fingerprint"] != ULIF_FINGERPRINT:
            raise ValueError("Sources returned a different ULIF copy")
        if [plain(row["word"]) for row in rows] != batch:
            raise ValueError(f"ULIF batch did not cover the requested lemmas at offset {start}")
        for lemma, row in zip(batch, rows, strict=True):
            entries = [
                entry for entry in row.get("entries", []) if entry["status"] == "ok" and entry["homonym_checked"]
            ]
            groups = [group for entry in entries for group in entry["sections"].get("synonyms", [])]
            short = any((entry.get("sense_gloss") or "").strip() for entry in entries)
            bracket = any(lead_parenthesis(lemma, group) for group in groups)
            articles = multiplicity[lemma]
            counts["record"] += articles * bool(entries)
            counts["short_gloss"] += articles * short
            counts["any_synonym_group"] += articles * bool(groups)
            counts["lead_parenthesis"] += articles * bracket
            counts["additional_lead_parenthesis"] += articles * (bracket and not short)
            counts["neither"] += articles * (not short and not bracket)
    return {"input_articles": len(flagged), "source_fingerprint": ULIF_FINGERPRINT, **counts}


def lead_parenthesis(lemma: str, group: dict) -> bool:
    terms = group.get("terms") or []
    if not terms:
        return False
    first = terms[0]
    head = ulif_match_text(first.get("text", "") if isinstance(first, dict) else first)
    text = ulif_match_text(group.get("text", ""))
    lemma = ulif_match_text(lemma)
    return head == lemma and re.match(re.escape(lemma) + r"\s*\(\s*[^()\s][^()]*\)", text) is not None


def ulif_match_text(text: str) -> str:
    """Keep punctuation in group text while normalizing spelling for the comparison."""
    destressed = unicodedata.normalize("NFD", text).translate(ULIF_MATCH_TRANSLATION)
    return " ".join(unicodedata.normalize("NFC", destressed).casefold().split())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="directory of verified public downloads")
    parser.add_argument("--reader", type=Path, required=True, help="scratch tree containing the shipped site source")
    parser.add_argument(
        "--candidate", type=Path, required=True, help="scratch tree containing the candidate filter source"
    )
    parser.add_argument("--node-modules", type=Path, required=True, help="locked site dependencies for reader replay")
    parser.add_argument("--sources-url", help="also count ULIF coverage through the approved Sources MCP endpoint")
    args = parser.parse_args()
    with (args.inputs / "atlas.zip").open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGESTS["atlas.zip"]:
            parser.error("Atlas ZIP SHA-256 mismatch")

    records = list(active_atlas(args.inputs))
    atlas, flagged = atlas_counts(records)
    source = at_snapshot("site/src/lib/lexicon/curated-heteronyms.ts").decode()
    fallback = json.loads("{" + source.split(" = {", 1)[1].split("\n};", 1)[0] + "}")
    practice, lexemes = practice_counts(args.inputs)
    report = {
        "atlas": atlas,
        "reader": replay_reader(args, records, flagged, lexemes),
        "practice": practice,
        "cards": card_counts(args.inputs),
        "fallback_pairs": pair_counts(fallback, fallback=True),
        "older_candidate_pairs": pair_counts(json.loads(pinned(args.inputs, "pairs.json")), fallback=False),
        "pair_stress": {
            "published_fallback": pair_stress_counts(fallback),
            "ulif_candidate": pair_stress_counts(json.loads(pinned(args.inputs, "ulif-pairs.json"))),
        },
        "model_metadata": model_counts(),
    }
    if args.sources_url:
        try:
            report["ulif_coverage"] = ulif_counts(flagged, args.sources_url)
        except OSError:
            parser.error("ULIF coverage requires the approved Sources MCP endpoint")
    print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
