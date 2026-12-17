import { describe, expect, test } from "vitest";
import { withholdLegacySovietCitations } from "@site/src/lib/lexicon/soviet-citation-withholding";

describe("legacy Soviet citation withholding", () => {
  test.each([
    [{}, "ВТС", true],
    [{ red_flag: true, sovietization_risk: 0, sovietization_keywords: [] }, "СУМ-20", true],
    [{ sovietization_risk: 0 }, "ВТС", false],
    [{ sovietization_keywords: ["радянськ"] }, "ВТС", false],
    [{ sovietization_keywords: ["піонер"], definitions: ["піонерський"], excerpt: "піонерський" }, "ВТС", false],
    [{ source: "ВТС / СУМ-11" }, "ВТС", false],
    [{ definitions: [] }, "ВТС", false],
    [{ excerpt: "Example from another entry: ленінський." }, "ВТС", false],
    [{ excerpt: "" }, "ВТС", false],
    [{ distortion_note: "" }, "ВТС", false],
    [{}, "Вікісловник", false],
    [{}, null, false],
  ] as const)("keeps modern cards and only admits bound excerpts for %j / %s", (changes, source, keepsExcerpt) => {
    const modern = { source, definitions: ["Modern meaning"] };
    const historical = {
      source: "СУМ-11", definitions: ["Example with радянський. Marked excerpt: ленінський."],
      excerpt: "Marked excerpt: ленінський.", distortion_note: "SYNTHETIC explanation.",
      sovietization_risk: 1, sovietization_keywords: ["ленін"],
      ...changes,
    };
    const projected = withholdLegacySovietCitations({
      enrichment: { definition_cards: [modern, historical] },
    });
    expect(projected.enrichment.definition_cards).toEqual([modern]);
    if (keepsExcerpt) {
      expect(projected).toHaveProperty("soviet_colonization_context.definition", historical.excerpt);
      expect(projected).toHaveProperty("soviet_colonization_context.distortion_note", historical.distortion_note);
    } else {
      expect(projected).not.toHaveProperty("soviet_colonization_context");
    }
    expect(JSON.stringify(projected)).not.toContain("Example with");
    expect(withholdLegacySovietCitations(projected)).toEqual(projected);
  });

  test("unrelated context does not re-filter modern relation items by pointer target", () => {
    const sections = {
      synonyms: { source: "СУМ-20: → абрикоса", items: ["абрикоса", "мореля"] },
      antonyms: { source: "", items: ["інший"] },
    };
    const entry = { sections, soviet_colonization_context: null };
    expect(withholdLegacySovietCitations(entry)).toEqual({ sections });
  });

  test("records withdrawn provenance without losing a sibling's named source and locator", () => {
    const supported = { source_title: "Course", source_locator: "entry 99" };
    expect(withholdLegacySovietCitations({
      source_provenance: [supported, { context: "СУМ-11" }],
    })).toEqual({
      source_provenance: [supported],
      gate_provenance: { source_provenance: "source-withdrawn-unverified" },
    });
  });

  test("does not pair a heteronym with the parent meaning", () => {
    const enrichment = { meaning: { source: "ВТС", definitions: ["Parent meaning"] } };
    const projected = withholdLegacySovietCitations({
      enrichment,
      heteronyms: [{
        headword: "variant",
        soviet_colonization_context: {
          source: "СУМ-11", red_flag: true, definition: "SYNTHETIC evidence", excerpt: "SYNTHETIC evidence",
          distortion_note: "SYNTHETIC explanation.",
        },
      }],
    });
    expect(projected.enrichment).toEqual(enrichment);
    expect(projected.heteronyms).toEqual([{
      headword: "variant",
      gate_provenance: { soviet_colonization_context: "source-withdrawn-unverified" },
    }]);
    expect(projected).not.toHaveProperty("gate_provenance");
  });

  test.each([
    ["абрикос", "synonyms", "Словник синонімів + СУМ-20: Те саме, що → абрикоса + ВТС: → абрикоса + СУМ-11: → абрикоса", ["абрикоса", "жерделя", "мореля"], ["абрикоса", "жерделя", "мореля"]],
    ["латиниця", "synonyms", "СУМ-20: → латинка + СУМ-11: → латинка + СУМ-11: → абетка", ["латинка", "абетка"], ["латинка"]],
    ["розширити", "antonyms", "ВТС: протилежне → звузити + СУМ-11: → скоротити", ["звузити", "скоротити"], ["звузити"]],
    ["відбігти", "synonyms", "СУМ-20: → віддалитися + СУМ-11: → відскочити", ["віддалитися", "відскочити"], ["віддалитися"]],
  ] as const)("keeps only supported items for %s", (lemma, section, source, items, expected) => {
    const entry = { lemma, sections: { [section]: { source, items } } };
    const projected = withholdLegacySovietCitations(entry);
    expect(projected.sections[section].items).toEqual(expected);
    expect(projected.sections[section].source).not.toContain("СУМ-11");
    if (expected.length !== items.length) {
      expect(projected).toHaveProperty(`gate_provenance.${section}`, "source-withdrawn-unverified");
    }
  });

  test.each([
    ["ера", "епоха", "СУМ-11/СУМ-11 stem=булий"],
    ["броня", "кольчуга", "СУМ-20/СУМ-11 stem=воїн"],
  ])("strips a gate note but keeps the WordNet item for %s", (lemma, item, gate) => {
    const source = `Ukrajinet WordNet: gated synset → ${item} [gate: VESUM both valid; ${gate}]`;
    const projected = withholdLegacySovietCitations({
      lemma, sections: { synonyms: { items: [item], source } }, enrichment: { sources: [source] },
    });
    const clean = `Ukrajinet WordNet: gated synset → ${item}`;
    expect(projected.sections.synonyms).toEqual({ items: [item], source: clean });
    expect(projected.enrichment.sources).toEqual([clean]);
  });

  test("withholds a sole-source relation and marks it unverified", () => {
    const projected = withholdLegacySovietCitations({
      sections: { synonyms: { items: ["назва"], source: "СУМ-11: → назва" } },
    });
    expect(projected.sections).not.toHaveProperty("synonyms");
    expect(projected).toHaveProperty("gate_provenance.synonyms", "source-withdrawn-unverified");
  });

  test("preserves a corpus quote but withholds the same wording as an attribution", () => {
    const quote = "«Словник української мови» в 11 томах (1970 — 80)";
    const attestation = { text: quote, source: "2004 encyclopedia" };
    expect(withholdLegacySovietCitations({ enrichment: { literary_attestation: attestation } }))
      .toEqual({ enrichment: { literary_attestation: attestation } });
    const projected = withholdLegacySovietCitations({ enrichment: { literary_attestation: {
      ...attestation, source: quote,
    } } });
    expect(projected.enrichment).not.toHaveProperty("literary_attestation");
  });
});
