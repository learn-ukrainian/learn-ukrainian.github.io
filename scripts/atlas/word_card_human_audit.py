"""Private human audit packets and proposals for the existing review ledger.

Only the steward admits a real human decision to approved_reviews. These
functions never write that authority or grant site/dataset approval.
"""

import argparse
import hashlib
import html
import json
import random
from datetime import datetime
from pathlib import Path

from scripts.atlas import word_card_golden_set as gold
from scripts.atlas.a1_card_receipts import digest
from scripts.atlas.word_card_assertion_check import CONTEXT_FIELDS

# A reader result that means the cited source row is gone or cannot be read: the assertion has no evidence.
MISSING_SOURCE = frozenset({"row_missing", "locator_unsupported"})
LEGACY_PACKET = "word-card-human-packet.v1"
RANGE_PACKET = "word-card-range-human-packet.v1"
SELECTION_PACKET = "word-card-selection-human-packet.v1"


def _packet_schema(packet):
    gold.require(isinstance(packet, dict), "invalid_human_packet")
    schema = packet.get("schema_version")
    gold.require(schema in (LEGACY_PACKET, RANGE_PACKET, SELECTION_PACKET), "unsupported_human_packet_version")
    return schema


# An owner spot check never draws fewer cards than this (#13639 R5).
OWNER_SAMPLE_MINIMUM = 30


def audit_fields():
    """Fields a human or review seat must judge: every context field and every field the judgment batch decides.

    The judgment batch chooses `english_gloss` (and `examples`). Without it, cards whose only judgment is the
    gloss would never reach any review (#13650: 79 such cards in the A1 build).
    """
    from scripts.atlas.word_card_assembly import JUDGMENT_FIELDS

    return CONTEXT_FIELDS | frozenset(JUDGMENT_FIELDS)


def judgment_population(decisions):
    """card_id -> the audit fields of its active assertions, for every card with at least one."""
    fields = audit_fields()
    by_card = {}
    for row in decisions:
        if row["field"] in fields:
            by_card.setdefault(row["card_id"], set()).add(row["field"])
    return by_card


def _seed_after(seed, issued_at, *events):
    """The steward's seed, parsed timestamps and the rule that the seed postdates every named event."""
    gold.require(isinstance(seed, str) and bool(seed) and isinstance(issued_at, str)
                 and all(isinstance(event, str) for event in events), "A post-freeze steward seed is required")
    issued = datetime.fromisoformat(issued_at.replace("Z", "+00:00"))
    times = [datetime.fromisoformat(event.replace("Z", "+00:00")) for event in events]
    gold.require(issued.tzinfo is not None and all(t.tzinfo is not None and issued > t for t in times),
                 "Steward seed must follow the freeze")
    return random.Random(int(hashlib.sha256(seed.encode()).hexdigest(), 16))


def select_cards(cards, decisions, *, frozen_at=None, seed=None, seed_issued_at=None):
    """Census through 299, otherwise steward-seeded uniform sampling and class extras."""
    gold.require(0 < len(cards) <= 10000, "Changed-card batch must contain 1..10000 cards")
    by_card = judgment_population(decisions)
    population = sorted(by_card)
    if len(population) <= 299:
        return population, {"method": "census", "population": len(population), "random_count": len(population),
                            "class_extras": [], "seed_sha256": None}
    rng = _seed_after(seed, seed_issued_at, frozen_at)
    selected = set(rng.sample(population, 299))
    extras = set()
    for field in sorted({field for fields in by_card.values() for field in fields}):
        stratum = [card for card in population if field in by_card[card]]
        extras.update(rng.sample(stratum, min(12, len(stratum))))
    return sorted(selected | extras), {"method": "uniform-without-replacement-plus-class-extras",
        "population": len(population), "random_count": 299, "class_extras": sorted(extras - selected),
        "seed_sha256": hashlib.sha256(seed.encode()).hexdigest(), "frozen_at": frozen_at,
        "seed_issued_at": seed_issued_at}


def owner_sample(packet, reviews, *, frozen_at, seed, seed_issued_at, sample_size, reviews_finished_at,
                 full_review_sha256):
    """The owner's spot check over a v4 population (#13639 R5); returns the packet with `owner_sample` set.

    A uniform draw of `sample_size` (at least 30) cards without replacement, seeded by the steward after the freeze
    and after every automated review task finished (and committed to the pinned review receipt,
    `full_review_sha256`), then extra cards until each audit field present in the
    population appears on at least two sampled cards. `reviews` holds each seat's verdict per card; the sampled
    cards carry them so the owner sees what both seats decided.
    """
    gold.require(packet["schema_version"] == SELECTION_PACKET, "Owner sample needs an A1 selection packet")
    gold.require(type(sample_size) is int and sample_size >= OWNER_SAMPLE_MINIMUM,
                 f"Owner sample must draw at least {OWNER_SAMPLE_MINIMUM} cards")
    rng = _seed_after(seed, seed_issued_at, frozen_at, reviews_finished_at)
    fields = {row["card_id"]: set(row["fields"]) for row in packet["judgment_cards"]}
    population = sorted(fields)
    drawn = set(rng.sample(population, min(sample_size, len(population))))
    chosen = set(drawn)
    for field in sorted(set().union(*fields.values())):
        stratum = [card for card in population if field in fields[card]]
        while sum(card in chosen for card in stratum) < min(2, len(stratum)):
            chosen.add(rng.choice([card for card in stratum if card not in chosen]))
    gold.require(set(reviews) == set(population), "Owner sample needs both seats' verdicts on every card")
    sample = {"method": "uniform-without-replacement-plus-field-pairs", "population": len(population),
              "random_count": len(drawn), "field_extras": sorted(chosen - drawn),
              "seed_sha256": hashlib.sha256(seed.encode()).hexdigest(), "frozen_at": frozen_at,
              "seed_issued_at": seed_issued_at, "reviews_finished_at": reviews_finished_at,
              "full_review_sha256": full_review_sha256,
              "card_ids": sorted(chosen), "reviews": {card: reviews[card] for card in sorted(chosen)}}
    return {**packet, "owner_sample": sample}


def _quoted(reader, text, value):
    """The store text, and the span of the asserted value when it appears there literally.

    A derived value (for example `pos` from a ULIF grammatical label) has no span; the reader still compares it.
    """
    span = None
    if isinstance(text, str) and isinstance(value, str) and value and value in text:
        start = text.index(value)
        span = [start, start + len(value)]
    return {"reader": reader, "text": text, "span": span}


def _source_quote(resolver, card, assertion):
    """The store text that the assertion's `word_card_verify.Resolver` reader compares.

    Never the reader's own result: that is None or a reason code, not source text.
    """
    from scripts.atlas import word_card_assembly as wa
    from scripts.atlas import word_card_meanings as meanings
    from scripts.atlas import word_card_sources as src
    from scripts.atlas import word_card_verify as verifier

    sources, field, value, locator = resolver.sources, assertion["field"], assertion["value"], assertion["locator"]
    if field == "examples":
        try:
            return _quoted("example_span", sources.example_span(locator), value)
        except src.SourceAuthenticityError:
            return _quoted("example_span", None, value)
    if assertion["source_id"] in meanings.SOURCES:
        found = meanings.candidates(sources, meanings.key(card["key_at_creation"]["spelling"]))[assertion["source_id"]]
        texts = [c["text"] for c in found if c["locator"] == locator and c["snapshot"] == assertion["snapshot_id"]]
        return _quoted("meaning_candidate.text", texts[0] if texts else None, value)
    if assertion["source_id"] == "grac":
        row = sources.grac_lemma(locator.removeprefix("grac:items:lemma:"))
        return _quoted("grac.items.frq", None if row is None else str(row["frq"]), value)
    if assertion["source_id"] in wa.SUPPLEMENTAL_SOURCES:
        texts = ([c["text"] for c in resolver.current_candidates(card, field) if c["locator"] == locator]
                 if field == "english_gloss" else [])
        return _quoted("judgment_candidate.text", texts[0] if texts else None, value)
    match = verifier.LOCATOR.match(locator)
    if match is None:
        return _quoted(None, None, value)
    head, part = match.group("head"), match.group("part") or ""
    if head.startswith("atlas0:enrichment:"):
        record = resolver.inputs.records.get(head)
        form = json.loads(record["raw_row"]["payload_json"])["form"] if record else None
        return _quoted("atlas0.enrichment.form", form, value)
    table, row_id = head.split(":")[1], int(head.split(":")[-1])
    if head.startswith("vesum:entry:"):
        rows = [r for r in sources.vesum_forms(card["key_at_creation"]["spelling"]) if r["entry_id"] == row_id]
        if part.startswith("slot "):
            wanted = set(value["tags"]) if isinstance(value, dict) else set()
            rows, column = [r for r in rows if r["tags"] in wanted], "word_form"
        else:
            column = part if part in {"lemma", "pos", "source_comment", "tags"} else None
        texts = [str(r[column]) for r in rows if column and r[column] is not None]
        return _quoted(f"vesum.forms_all.{column}", "; ".join(dict.fromkeys(texts)) or None, value)
    if head.startswith("ulif:ulif_forms:entry:"):
        cited = set(value["row_ids"]) if isinstance(value, dict) else set()
        texts = [r["form_stressed"] for r in sources.forms(row_id) or [] if r["id"] in cited]
        return _quoted("ulif_forms.form_stressed", "; ".join(texts) or None, value)
    columns = {"ulif_dictua_entries": "sense_gloss" if part.startswith("sense_gloss[") else part,
               "ulif_dictua_sections": "payload_json", "puls_cefr": "level", "frazeolohichnyi": "word"}
    row = resolver.row(table, row_id) if table in columns and head.split(":")[2] == "id" else None
    if row is None:
        return _quoted(None, None, value)
    if table == "ulif_dictua_sections":
        text = verifier.squeezed(verifier.plain_text(json.loads(row["payload_json"])["raw_html"]))
        return _quoted("ulif_dictua_sections.payload_json#/raw_html", text, value)
    text = row.get(columns[table])
    return _quoted(f"{table}.{columns[table]}", None if text is None else str(text), value)


def _selection_row(resolver, card, assertion):
    from scripts.atlas import word_card_sources as src

    if assertion["field"] == "examples":  # verify_a1 binds examples through example_span, not the Resolver.
        try:
            problem = None if resolver.sources.example_span(assertion["locator"]) == assertion["value"] \
                else "value_mismatch"
        except src.SourceAuthenticityError:
            problem = "row_missing"
    else:
        problem = resolver.check(card, assertion)
    # `exact`: the reader confirmed the asserted value against the quoted store text.
    return {"assertion": assertion, "source": _source_quote(resolver, card, assertion),
            "decision": {"extraction": "exact"} if problem is None else {"extraction": "unresolved", "reason": problem},
            "missing": [{"reason": problem}] if problem in MISSING_SOURCE else []}


def selection_packet(inputs, cards, frozen, heldout_selection, heldout_input):
    """Quote the store text behind every active assertion of the review population and held-out cards (spec v4).

    The population is every card with an active assertion in an audit field (`audit_fields`); both automated
    review seats judge all of it, and `population_sha256` binds their results to it. The owner's sample is drawn
    later (`owner_sample`). The consumed-read ledger keeps only digests, so the text is read again from the held
    stores. A row that no longer resolves stays visible as missing and blocks an acceptance. Held-out rows carry
    the pinned card versions and whether this build reproduced them.
    """
    from scripts.atlas import word_card_verify as verifier

    by_card = {card["card_id"]: card for card in cards}
    gold.require(len(by_card) == len(cards), "Duplicate human-packet card")
    gold.require(heldout_selection["selected"] == len(heldout_input["cards"]) == 50
                 and len(heldout_selection["versions"]) == 50
                 and {c["card_id"] for c in heldout_input["cards"]} == set(heldout_selection["versions"])
                 and heldout_input["selection"] == heldout_selection, "Held-out membership changed")
    resolver = verifier.Resolver(inputs)

    def rows(card):
        return [_selection_row(resolver, card, a) for a in card["assertions"] if a["status"] == "active"]

    gold.require(0 < len(cards) <= 10000, "Changed-card batch must contain 1..10000 cards")
    population = judgment_population({"card_id": card["card_id"], "field": a["field"]}
                                     for card in cards for a in card["assertions"] if a["status"] == "active")
    judgment = []
    for card_id in sorted(population):
        card = by_card[card_id]
        assertions = rows(card)
        judgment.append({"card_id": card_id, "card_version": card["build"]["card_version"], "card": card,
                         "fields": sorted(population[card_id]), "assertions": assertions,
                         "evidence_sha256": digest(assertions)})
    heldout = []
    for card in heldout_input["cards"]:
        cid, version = card["card_id"], card["build"]["card_version"]
        gold.require(heldout_selection["versions"][cid] == version, "Held-out version changed")
        # A version label is not the card: the supplied held-out card must be the rebuilt card, whole, or the
        # inspection would be credited for a body this build did not produce.
        rebuilt = by_card.get(cid)
        matches = rebuilt is not None and digest(rebuilt) == digest(card)
        shown = rebuilt if matches else card
        heldout.append({"card_id": cid, "card_version": version, "current_version_matches": matches,
                        "card": shown, "assertions": rows(shown)})
    return {"schema_version": SELECTION_PACKET, "frozen": frozen,
            "batch_fingerprint": digest(frozen), "card_count": len(cards),
            "sampling": {"method": "population", "population": len(judgment)},
            "population_sha256": population_digest(frozen, judgment), "judgment_cards": judgment, "heldout": heldout,
            "owner_sample": None}


def population_digest(frozen, judgment_cards):
    """What both review seats bind: the freeze, and each population card's exact version and quoted evidence.

    Card versions exclude the build block, so the freeze is bound separately; a rebuild that keeps every card
    version still changes this digest.
    """
    return digest({"frozen": frozen, "cards": [{"card_id": row["card_id"], "card_version": row["card_version"],
                                                "evidence_sha256": row["evidence_sha256"]} for row in judgment_cards]})


def decision_records(packet, submission):
    """Validate a human submission and return proposed approved_reviews rows only."""
    packet_sha = digest(packet)
    gold.require(submission.get("packet_sha256") == packet_sha, "Human decision packet changed")
    gold.require(isinstance(submission.get("reviewer_record"), str) and submission["reviewer_record"].strip(),
                 "Actual human reviewer record is required")
    rows = submission["decisions"]
    expected = {row["card_id"]: row for row in packet["judgment_cards"]}
    if _packet_schema(packet) == SELECTION_PACKET:  # The owner decides the seeded sample, never the census.
        gold.require(packet["owner_sample"] is not None, "Owner sample has not been drawn")
        expected = {card_id: expected[card_id] for card_id in packet["owner_sample"]["card_ids"]}
    observed = {row["card_id"] for row in rows}
    rejected = any(row.get("verdict") == "reject" for row in rows)
    gold.require(len(rows) == len(observed) and observed <= set(expected)
                 and (rejected or observed == set(expected)),
                 "Incomplete or duplicate human decision coverage")
    records = []
    for decision in rows:
        gold.require(set(decision) == {"card_id", "verdict", "field", "reason"}, "Unknown human decision fields")
        item = expected[decision["card_id"]]
        gold.require(decision.get("verdict") in {"accept", "reject"}, "Pending is never human approval")
        gold.require(isinstance(decision.get("reason"), str) and decision["reason"].strip(),
                     "Human decision requires an inspection reason")
        if decision["verdict"] == "reject":
            gold.require(decision.get("field") in {r["assertion"]["field"] for r in item["assertions"]},
                         "Rejected field must identify the material finding")
        gold.require(decision["verdict"] == "reject" or all(not row["missing"] and row["decision"]
                         and row["decision"]["extraction"] == "exact" for row in item["assertions"]),
                     "Missing source evidence cannot be accepted by a human pass")
        records.append({"card_id": item["card_id"], "card_version": item["card_version"],
            "status": "active", "record": submission["reviewer_record"], "lane": "human", "approved_for": [],
            "human_audit": {"schema_version": "word-card-human-decision.v1", "reviewer_kind": "human",
                "packet_sha256": packet_sha, "batch_fingerprint": packet["batch_fingerprint"],
                "assertion_scope": [r["assertion"]["assertion_id"] for r in item["assertions"]],
                "evidence_sha256": item["evidence_sha256"], **decision}})
    return records


def render_packet(packet):
    """Render all captured context locally, without external assets or truncation."""
    schema = _packet_schema(packet)

    def esc(value):
        return html.escape(str(value))

    def json_text(value):
        return esc(json.dumps(value, ensure_ascii=False, indent=2))

    def source_text(context, span):
        if context is None:
            return "<p>Source text unavailable.</p>"
        if span is None:
            return f"<pre>{esc(context)}</pre>"
        start, end = span
        return f"<pre>{esc(context[:start])}<mark>{esc(context[start:end])}</mark>{esc(context[end:])}</pre>"

    population = packet["sampling"]["population"]
    decided = "Judgment audit"
    sections = [(decided, packet["judgment_cards"])]
    summary = f'Judgment population {esc(population)}.'
    reviews = {}
    if schema == SELECTION_PACKET:
        # The owner sees only the seeded sample, with both automated seats' verdicts beside each card.
        gold.require(packet["owner_sample"] is not None, "Owner sample has not been drawn")
        sample = packet["owner_sample"]
        reviews = sample["reviews"]
        chosen = set(sample["card_ids"])
        decided = "Owner spot check"
        sections = [(decided, [row for row in packet["judgment_cards"] if row["card_id"] in chosen])]
        summary = (f'Review population {esc(population)}; owner sample {esc(len(chosen))} '
                   f'({esc(sample["random_count"])} drawn uniformly, {esc(len(sample["field_extras"]))} added '
                   f'so that each judgment field appears twice).')
    if schema == LEGACY_PACKET:
        sections.append(("Original50 separate obligation", packet["original50"]))
        summary = (f'{esc(packet["card_count"])} cards, {esc(packet["assertion_count"])} assertions. '
                   f'{summary} Original50 remains a separate obligation.')
    elif schema == SELECTION_PACKET:
        sections.append(("Held-out inspection", packet["heldout"]))
        summary = f'{esc(packet["card_count"])} cards. {summary} Held-out inspection remains a separate obligation.'
    title = "Range human source review" if schema == RANGE_PACKET else "A1 human source review"
    parts = [f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title>',
        '<style>body{font:17px system-ui;max-width:1100px;margin:2em auto;padding:1em}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f4f4;padding:1em}article{border-top:2px solid #555;margin-top:2em}label{display:block;margin:1em}textarea{width:95%;min-height:4em}mark{background:#fff39c}</style>',
        f'<h1>{title}</h1><p>Decisions are pending. Downloading decisions creates a proposal for the steward. It does not update the review ledger or approve publication.</p>',
        f'<p>Batch {esc(packet["batch_fingerprint"])}. {summary}</p>',
        '<label>Human reviewer record or decision reference <input id="reviewer"></label>',
        '<button id="download">Download human decision proposal</button><p id="error"></p>']
    if schema == RANGE_PACKET:
        parts.append(f'<details><summary>Unit holds</summary><pre>{json_text(packet["unit_holds"])}</pre></details>')
    for obligation, cards in sections:
        parts.append(f'<h2>{obligation}</h2>')
        for card in cards:
            cid = card["card_id"]
            parts.append(f'<article><h3>{esc(card["card"]["key_at_creation"]["spelling"])} · {esc(cid)}</h3><p>Version {esc(card["card_version"])}</p>')
            if card.get("current_version_matches") is False:
                parts.append('<p>UNRESOLVED: original version differs from current population.</p>')
            if obligation == decided and cid in reviews:
                parts.append('<h4>Automated review verdicts</h4><ul>' + ''.join(
                    f'<li>{esc(row["family"])}: {esc(row["verdict"])}'
                    f'{" · " + esc(row["field"]) if row["field"] else ""} · {esc(row["reason"])}</li>'
                    for row in reviews[cid]) + '</ul>')
            for row in card["assertions"]:
                assertion = row["assertion"]
                parts.append(f'<h4>{esc(assertion["field"])} · {esc(assertion["assertion_id"])}</h4>'
                             f'<pre>{json_text(assertion["value"])}</pre>')
                decision = row["decision"] or {"reason": "decision_missing"}
                outcome = decision["status" if schema == LEGACY_PACKET else "extraction"] if row["decision"] else "unresolved"
                reason = f': {esc(decision["reason"])}' if "reason" in decision else ""
                parts.append(f'<p>{esc(outcome)}{reason}. Missing evidence: {esc(row["missing"])}</p>')
                if schema == RANGE_PACKET:
                    parts.append(f'<details open><summary>Exact receipt and captured source record</summary>'
                                 f'<pre>{json_text(row["receipt"])}</pre><pre>{json_text(row["record"])}</pre></details>')
                elif schema == SELECTION_PACKET:
                    source = row["source"]
                    parts.append(f'<p>Source reader {esc(source["reader"])}</p>'
                                 + source_text(source["text"], source["span"]))
                else:
                    for eid in row["evidence"]:
                        evidence = packet["evidence"][eid]
                        receipt, context = evidence["receipt"], evidence["context"]
                        source = evidence["source"] or {"name": "Unknown source"}
                        parts.append(f'<p>{esc(source["name"])} · {esc(evidence["facet"])} · '
                                     f'{esc(evidence["source_role"])}</p>' + source_text(context, receipt["span"]))
                        parts.append(f'<details><summary>Exact receipt and source identity</summary>'
                                     f'<pre>{json_text(evidence)}</pre></details>'
                                     f'<p><a href="#body-{esc(evidence["body_sha256"])}">Complete captured source body</a></p>')
            parts.append(f'<details><summary>Complete exact card</summary><pre>{json_text(card["card"])}</pre></details>')
            if obligation == decided:
                parts.append(f'<div class="decision" data-card="{esc(cid)}"><label>Decision <select><option value="">Pending</option><option>accept</option><option>reject</option></select></label><label>Rejected field <input class="field"></label><label>Inspection reason <textarea></textarea></label></div>')
            parts.append('</article>')
    fingerprint = json.dumps(digest(packet))
    if schema == LEGACY_PACKET:
        parts.append('<h2>Complete captured source bodies</h2>')
        for key, body in packet["bodies"].items():
            parts.append(f'<details id="body-{esc(key)}"><summary>Source body SHA-256 {esc(key)}</summary><pre>{json_text(body)}</pre></details>')
    parts.append('''<script>
document.getElementById('download').onclick=()=>{try{
 const reviewer_record=document.getElementById('reviewer').value.trim();
 if(!reviewer_record)throw Error('Enter the human reviewer record.');
 const nodes=[...document.querySelectorAll('.decision')];
 const decisions=nodes.filter(e=>e.querySelector('select').value).map(e=>{
  const verdict=e.querySelector('select').value,reason=e.querySelector('textarea').value.trim(),field=e.querySelector('.field').value.trim();
  if(!reason||(verdict==='reject'&&!field))throw Error('Each decision needs an inspection reason; a rejection needs its field.');
  return{card_id:e.dataset.card,verdict,field:field||null,reason};
 });
 if(!decisions.some(d=>d.verdict==='reject')&&decisions.length!==nodes.length)throw Error('Acceptance requires every selected card. A material rejection can be recorded immediately.');
 const data={packet_sha256:PACKET,reviewer_record,decisions};
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
 a.download='human-decisions.json';a.click();URL.revokeObjectURL(a.href);
}catch(e){document.getElementById('error').textContent=e.message}};
</script></html>'''.replace('PACKET', fingerprint))
    return '\n'.join(parts)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Render a private human audit from a v1, v3 range, or v4 A1 selection packet, or validate a ledger proposal.\nUse only for frozen certification evidence; this never records live approval.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python -m scripts.atlas.word_card_human_audit --packet packet.json --sha256 HASH --output packet.html
  .venv/bin/python -m scripts.atlas.word_card_human_audit --packet packet.json --sha256 HASH --decisions human-decisions.json --output proposal.json
Outputs: private HTML or proposed approved_reviews rows; no live ledger writes or network calls.
Exit codes: 0 rendered/validated; 1 refused evidence; 2 usage error.
Related: #12658, docs/atlas/word-cards/certification-spec.md
""")
    parser.add_argument('--packet', type=Path, required=True, help='Frozen packet JSON path, e.g. packet.json')
    parser.add_argument('--sha256', required=True, help='Steward-pinned exact packet file SHA-256, 64 lowercase hex digits')
    parser.add_argument('--decisions', type=Path, help='Human decision JSON to validate; default: render pending HTML')
    parser.add_argument('--output', type=Path, required=True, help='Private output file, e.g. packet.html or proposal.json')
    args = parser.parse_args(argv)
    try:
        _, packet = gold.read(args.packet, args.sha256)
        gold.require(args.output.resolve() not in {args.packet.resolve(), args.decisions.resolve() if args.decisions else None},
                     'Output must not replace frozen evidence')
        from scripts.atlas import word_card_assembly as assembly
        assembly.require_host_only([args.output])
        if args.decisions:
            _packet_schema(packet)
            _, submission = gold.read(args.decisions)
            output = json.dumps({'schema_version': 'word-card-human-ledger-proposal.v1',
                                 'approved_reviews': decision_records(packet, submission)}, ensure_ascii=False, indent=2)
        else:
            output = render_packet(packet)
        args.output.write_text(output, encoding="utf-8")
        print(json.dumps({'status': 'PROPOSAL_ONLY' if args.decisions else 'PENDING_HUMAN',
                          'packet_sha256': args.sha256, 'output_sha256': hashlib.sha256(output.encode()).hexdigest()}))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('Human audit refused: ' + str(exc))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
