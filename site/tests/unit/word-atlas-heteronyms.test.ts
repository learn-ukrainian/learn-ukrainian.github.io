// @vitest-environment happy-dom

import { describe, expect, test } from "vitest";
import { renderWordAtlasArticle } from "../helpers/render-word-atlas-article";
import type { EntryRecord } from "@site/src/lib/lexicon/atlas-data-source";
import { bindHeteronymHandlers } from "@site/src/lexicon/WordAtlasClientShell";
import { getHeteronymFragment } from "@site/src/lexicon/WordAtlasArticle";

describe("WordAtlasArticle heteronym support (#8022)", () => {
  const heteronymRecord: EntryRecord = {
    slug: "город",
    kind: "article",
    entry: {
      lemma: "город",
      url_slug: "город",
      gloss: "vegetable garden",
      pos: "noun",
      heteronyms: [
        {
          headword: "горо́д",
          short_label: "ділянка землі (A2)",
          gloss: "vegetable garden",
          pos: "noun",
          cefr: "A2",
          heritage_status: {
            classification: "standard",
            is_russianism: false,
            russian_shadow: false,
          },
          pronunciation: {
            ipa: "[ɦɔˈrɔd]",
            source: "VESUM",
          },
          sections: {
            synonyms: {
              items: ["грядка", "городчик"],
              source: "СУМ-20",
            },
          },
          distinction_note: "Не плутати з омографом «го́род» (наголос на першому складі: застаріле «місто», фортеця).",
        },
        {
          headword: "го́род",
          short_label: "заст. місто",
          gloss: "city, town, fortified settlement (archaic)",
          pos: "noun",
          cefr: null,
          heritage_status: {
            classification: "authentic-archaism",
            is_russianism: false,
            russian_shadow: false,
          },
          pronunciation: {
            ipa: "[ˈɦɔrɔd]",
            source: "kaikki/Wiktionary",
          },
          sections: {
            synonyms: {
              items: ["місто"],
              source: "СУМ-11: Те саме, що → місто",
            },
          },
          distinction_note: "Не плутати з сучасним словом «горо́д» (наголос на другому складі: ділянка землі біля хати).",
        },
      ],
    } as any,
    aliases: [],
    relations: [],
    provenance: [],
    renderContext: {
      practiceLevels: [],
      componentLinks: [],
    },
  };

  test("renders accessible heteronym switcher bar and panels when entry has multiple heteronyms", () => {
    const html = renderWordAtlasArticle({
      record: heteronymRecord,
      generatedAt: "2026-09-13T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");
    const nav = doc.querySelector(".atlas-heteronym-nav");
    expect(nav).not.toBeNull();
    expect(nav?.getAttribute("role")).toBe("tablist");

    const tabs = nav!.querySelectorAll(".atlas-heteronym-tab");
    expect(tabs.length).toBe(2);

    expect(tabs[0].textContent).toContain("горо́д");
    expect(tabs[0].textContent).toContain("ділянка землі (A2)");
    expect(tabs[0].classList.contains("active")).toBe(true);
    expect(tabs[0].getAttribute("role")).toBe("tab");
    expect(tabs[0].getAttribute("aria-selected")).toBe("true");
    expect(tabs[0].getAttribute("aria-controls")).toBe("heteronym-panel-0");

    expect(tabs[1].textContent).toContain("го́род");
    expect(tabs[1].textContent).toContain("заст. місто");
    expect(tabs[1].classList.contains("active")).toBe(false);
    expect(tabs[1].getAttribute("role")).toBe("tab");
    expect(tabs[1].getAttribute("aria-selected")).toBe("false");
    expect(tabs[1].getAttribute("aria-controls")).toBe("heteronym-panel-1");

    const panels = doc.querySelectorAll(".atlas-heteronym-panel");
    expect(panels.length).toBe(2);
    expect(panels[0].id).toBe("heteronym-panel-0");
    expect(panels[1].id).toBe("heteronym-panel-1");
  });

  test("renders distinct content and hatnotes in both heteronym panels in SSR HTML", () => {
    const html = renderWordAtlasArticle({
      record: heteronymRecord,
      generatedAt: "2026-09-13T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    const panel0 = doc.querySelector("#heteronym-panel-0");
    expect(panel0).not.toBeNull();
    expect(panel0?.getAttribute("style")).toBeNull();
    expect(panel0?.querySelector(".word-title")?.textContent).toContain("горо́д");
    expect(panel0?.querySelector(".word-pos")?.textContent).toContain("vegetable garden");
    expect(panel0?.querySelector(".atlas-heteronym-hatnote")?.textContent).toContain("Не плутати з омографом «го́род»");
    const jump0 = panel0?.querySelector("[data-heteronym-jump]");
    expect(decodeURIComponent(jump0?.getAttribute("href") || "")).toBe("#го́род");

    const panel1 = doc.querySelector("#heteronym-panel-1");
    expect(panel1).not.toBeNull();
    expect(panel1?.getAttribute("style")).toMatch(/display:\s*none/);
    expect(panel1?.querySelector(".word-title")?.textContent).toContain("го́род");
    expect(panel1?.querySelector(".word-pos")?.textContent).toContain("city, town, fortified settlement");
    expect(panel1?.querySelector(".atlas-heteronym-hatnote")?.textContent).toContain("Не плутати з сучасним словом «горо́д»");
    const jump1 = panel1?.querySelector("[data-heteronym-jump]");
    expect(decodeURIComponent(jump1?.getAttribute("href") || "")).toBe("#горо́д");
  });

  test.each(["СУМ-20", "СУМ-11"])("keeps атлас synonym lists separate and withholds legacy items from %s", (source) => {
    const atlasRecord: EntryRecord = {
      slug: "атлас",
      kind: "article",
      entry: {
        lemma: "атлас",
        url_slug: "атлас",
        gloss: "atlas (bound collection of maps)",
        pos: "noun",
        heteronyms: [
          {
            headword: "а́тлас",
            short_label: "збірник карт",
            gloss: "atlas (bound collection of maps)",
            pos: "noun",
            sections: {
              synonyms: {
                items: ["збірник карт", "географічний атлас"],
                source,
              },
            },
          },
          {
            headword: "атла́с",
            short_label: "тканина",
            gloss: "satin (glossy silk fabric)",
            pos: "noun",
            sections: {
              synonyms: {
                items: ["шовк", "сатин"],
                source,
              },
            },
          },
        ],
      } as any,
      aliases: [],
      relations: [],
      provenance: [],
      renderContext: {
        practiceLevels: [],
        componentLinks: [],
      },
    };

    const html = renderWordAtlasArticle({
      record: atlasRecord,
      generatedAt: "2026-09-13T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    const panel0 = doc.querySelector("#heteronym-panel-0");
    expect(panel0?.querySelector(".word-title")?.textContent).toContain("а́тлас");
    expect(panel0?.textContent).not.toContain("сатин");

    const panel1 = doc.querySelector("#heteronym-panel-1");
    expect(panel1?.querySelector(".word-title")?.textContent).toContain("атла́с");
    expect(panel1?.textContent).not.toContain("географічний атлас");
    const synonyms = (panel: Element | null) => Array.from(
      panel!.querySelectorAll(".atlas-section .chip-row .chip"), (chip) => chip.textContent,
    );
    expect(synonyms(panel0)).toEqual(source === "СУМ-20" ? ["збірник карт", "географічний атлас"] : []);
    expect(synonyms(panel1)).toEqual(source === "СУМ-20" ? ["шовк", "сатин"] : []);
    expect(doc.body.textContent).not.toContain("СУМ-11");
  });

  test("standard entry without heteronyms does not render switcher nav", () => {
    const standardRecord: EntryRecord = {
      slug: "книга",
      kind: "article",
      entry: {
        lemma: "книга",
        url_slug: "книга",
        gloss: "book",
        pos: "noun",
      } as any,
      aliases: [],
      relations: [],
      provenance: [],
      renderContext: {
        practiceLevels: [],
        componentLinks: [],
      },
    };

    const html = renderWordAtlasArticle({
      record: standardRecord,
      generatedAt: "2026-09-13T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    const nav = doc.querySelector(".atlas-heteronym-nav");
    expect(nav).toBeNull();
  });

  test("automatically applies curated heteronyms when record.entry.heteronyms is absent from shard (live fallback for город)", () => {
    // Mimics the live runtime shard for 'город' where record.entry.heteronyms is undefined
    const liveShardRecord: EntryRecord = {
      slug: "город",
      kind: "article",
      entry: {
        lemma: "город",
        url_slug: "город",
        gloss: "vegetable garden",
        pos: "noun",
        heritage_status: {
          classification: "authentic-archaism",
        },
        enrichment: {
          stress: { form: "го́род" },
        },
        sections: {
          synonyms: { items: ["BASE_SYNONYM_PROBE"] },
        },
      } as any,
      aliases: [],
      relations: [],
      provenance: [],
      renderContext: {
        practiceLevels: [],
        componentLinks: [],
      },
    };

    const html = renderWordAtlasArticle({
      record: liveShardRecord,
      generatedAt: "2026-09-13T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    // Must render the heteronym nav bar
    const nav = doc.querySelector(".atlas-heteronym-nav");
    expect(nav).not.toBeNull();
    const tabs = nav!.querySelectorAll(".atlas-heteronym-tab");
    expect(tabs.length).toBe(2);
    expect(tabs[0].textContent).toContain("горо́д");
    expect(tabs[1].textContent).toContain("го́род");

    // Each panel shows only its own sourced meaning and where it comes from.
    const panel0 = doc.querySelector("#heteronym-panel-0");
    expect(panel0?.textContent).toContain("для вирощування овочів");
    expect(panel0?.textContent).toContain("«Словники України»");

    const panel1 = doc.querySelector("#heteronym-panel-1");
    expect(panel1?.textContent).toContain("го́род");
    expect(panel1?.textContent).not.toContain("для вирощування овочів");

    // The base synonym belongs to one stress only, so neither panel may borrow it.
    expect(panel0?.textContent).not.toContain("BASE_SYNONYM_PROBE");
    expect(panel1?.textContent).not.toContain("BASE_SYNONYM_PROBE");
  });

  test("a word pair without a confirmed source shows no switcher, only the base article (#8964)", () => {
    const record: EntryRecord = {
      slug: "викидати",
      kind: "article",
      entry: { lemma: "викидати", url_slug: "викидати", gloss: "to throw out", pos: "verb" } as any,
      aliases: [],
      relations: [],
      provenance: [],
      renderContext: { practiceLevels: [], componentLinks: [] },
    };
    const html = renderWordAtlasArticle({ record, generatedAt: "2026-12-17T00:00:00Z", manifestVersion: "1.0" });
    const doc = new DOMParser().parseFromString(html, "text/html");
    expect(doc.querySelector(".atlas-heteronym-nav")).toBeNull();
    expect(doc.querySelector(".atlas-heteronym-panel")).toBeNull();
    expect(doc.querySelector(".word-title")?.textContent).toContain("викидати");
    expect(doc.body.textContent).toContain("to throw out");
  });

  test("automatically applies curated heteronyms for batch expansion lemma (live fallback for обід, #8039)", () => {
    const obidRecord: EntryRecord = {
      slug: "обід",
      kind: "article",
      entry: {
        lemma: "обід",
        url_slug: "обід",
        gloss: "lunch",
        pos: "noun",
      } as any,
      aliases: [],
      relations: [],
      provenance: [],
      renderContext: {
        practiceLevels: [],
        componentLinks: [],
      },
    };

    const html = renderWordAtlasArticle({
      record: obidRecord,
      generatedAt: "2026-09-14T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    const nav = doc.querySelector(".atlas-heteronym-nav");
    expect(nav).not.toBeNull();
    const tabs = nav!.querySelectorAll(".atlas-heteronym-tab");
    expect(tabs.length).toBe(2);
    expect(tabs[0].textContent).toContain("о́бід");
    expect(tabs[1].textContent).toContain("обі́д");

    const panel0 = doc.querySelector("#heteronym-panel-0");
    expect(panel0?.textContent).toContain("о́бід");
    expect(panel0?.textContent).toContain("колеса тощо");

    const panel1 = doc.querySelector("#heteronym-panel-1");
    expect(panel1?.textContent).toContain("обі́д");
    expect(panel1?.textContent).toContain("споживання страви");
    expect(panel1?.textContent).not.toContain("колеса тощо");
  });

  test("renders sense-specific definitions and prevents definition leakage across heteronym senses (опій, #8039)", () => {
    const opiyRecord: EntryRecord = {
      slug: "опій",
      kind: "article",
      entry: {
        lemma: "опій",
        url_slug: "опій",
        gloss: "opium",
        pos: "noun",
        enrichment: {
          meaning: {
            definitions: ["BASE_PROBE_MARKER_OPIUM"],
            source: "Base Source",
          },
          definition_cards: [
            {
              id: "probe-base-card",
              source: "Base Probe Source",
              definitions: ["BASE_PROBE_CARD_MARKER"],
            },
          ],
        },
      } as any,
      aliases: [],
      relations: [],
      provenance: [],
      renderContext: {
        practiceLevels: [],
        componentLinks: [],
      },
    };

    const html = renderWordAtlasArticle({
      record: opiyRecord,
      generatedAt: "2026-09-15T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    const panel0 = doc.querySelector("#heteronym-panel-0");
    const panel1 = doc.querySelector("#heteronym-panel-1");

    expect(panel0).not.toBeNull();
    expect(panel1).not.toBeNull();

    const panel0Def = panel0?.querySelector(".def-card .def-text")?.textContent;
    const panel1Def = panel1?.querySelector(".def-card .def-text")?.textContent;

    // Tab 0 must render sense 1 definition (opium) and NOT horse hoof disease
    expect(panel0?.textContent).toContain("о́пій");
    expect(panel0Def).toContain("наркотик");
    expect(panel0Def).not.toContain("хвороба коней");

    // Tab 1 must render sense 2 definition (horse hoof inflammation) and NOT sense 1 or base probe markers
    expect(panel1?.textContent).toContain("опі́й");
    expect(panel1Def).toContain("хвороба коней");
    expect(panel1Def).not.toContain("наркотик");
    expect(panel1?.textContent).not.toContain("BASE_PROBE_MARKER_OPIUM");
    expect(panel1?.textContent).not.toContain("BASE_PROBE_CARD_MARKER");
  });

  test("isolates sense definitions and adds no Soviet context box (ланець, #8039, #8964)", () => {
    const lanetsRecord: EntryRecord = {
      slug: "ланець",
      kind: "article",
      entry: {
        lemma: "ланець",
        url_slug: "ланець",
        gloss: "ragged person",
        pos: "noun",
        enrichment: {
          meaning: {
            definitions: ["BASE_RAGGED_PERSON_MEANING"],
            source: "Base Source",
          },
        },
      } as any,
      aliases: [],
      relations: [],
      provenance: [],
      renderContext: {
        practiceLevels: [],
        componentLinks: [],
      },
    };

    const html = renderWordAtlasArticle({
      record: lanetsRecord,
      generatedAt: "2026-09-15T00:00:00Z",
      manifestVersion: "1.0",
    });
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    const panel0 = doc.querySelector("#heteronym-panel-0");
    const panel1 = doc.querySelector("#heteronym-panel-1");

    expect(panel0).not.toBeNull();
    expect(panel1).not.toBeNull();

    // Tab 0: ragged person
    expect(panel0?.textContent).toContain("ла́нець");
    expect(panel0?.textContent).toContain("старець");
    expect(panel0?.textContent).not.toContain("ланцюг");

    // Tab 1: chain, no ragged person meaning, no Soviet context box
    expect(panel1?.textContent).toContain("лане́ць");
    expect(panel1?.textContent).toContain("ланцюг");
    expect(panel1?.textContent).not.toContain("старець");
    expect(panel1?.textContent).not.toContain("BASE_RAGGED_PERSON_MEANING");
    expect(panel1?.textContent).not.toContain("Радянський окупаційний контекст");
  });
});

describe("bindHeteronymHandlers interactive client wiring (#8022)", () => {
  function createFixture() {
    const container = document.createElement("div");
    container.innerHTML = `
      <div class="atlas-heteronym-nav" role="tablist">
        <button class="atlas-heteronym-tab active" data-heteronym-target="0" data-heteronym-headword="горо́д" role="tab" aria-selected="true" tabindex="0">горо́д</button>
        <button class="atlas-heteronym-tab" data-heteronym-target="1" data-heteronym-headword="го́род" role="tab" aria-selected="false" tabindex="-1">го́род</button>
      </div>
      <div id="heteronym-panel-0" data-heteronym-idx="0" role="tabpanel" style="display: block;">
        <button data-heteronym-jump="1">Go to го́род</button>
        <p>Garden content</p>
      </div>
      <div id="heteronym-panel-1" data-heteronym-idx="1" role="tabpanel" style="display: none;" hidden>
        <button data-heteronym-jump="0">Go to горо́д</button>
        <p>City content</p>
      </div>
    `;
    document.body.appendChild(container);
    return container;
  }

  test("clicking a tab switches active state and panels", () => {
    const container = createFixture();
    const cleanup = bindHeteronymHandlers(container);

    const tabs = container.querySelectorAll<HTMLElement>(".atlas-heteronym-tab");
    const panel0 = container.querySelector<HTMLElement>("#heteronym-panel-0")!;
    const panel1 = container.querySelector<HTMLElement>("#heteronym-panel-1")!;

    expect(tabs[0].classList.contains("active")).toBe(true);
    expect(tabs[1].classList.contains("active")).toBe(false);
    expect(panel0.style.display).toBe("block");
    expect(panel1.style.display).toBe("none");

    // Click tab 1
    tabs[1].click();

    expect(tabs[0].classList.contains("active")).toBe(false);
    expect(tabs[0].getAttribute("aria-selected")).toBe("false");
    expect(tabs[0].tabIndex).toBe(-1);

    expect(tabs[1].classList.contains("active")).toBe(true);
    expect(tabs[1].getAttribute("aria-selected")).toBe("true");
    expect(tabs[1].tabIndex).toBe(0);

    expect(panel0.style.display).toBe("none");
    expect(panel0.hasAttribute("hidden")).toBe(true);
    expect(panel1.style.display).toBe("block");
    expect(panel1.hasAttribute("hidden")).toBe(false);

    cleanup();
    container.remove();
  });

  test("keyboard navigation (ArrowRight, ArrowLeft, Home, End) cycles tabs", () => {
    const container = createFixture();
    const cleanup = bindHeteronymHandlers(container);

    const tabs = container.querySelectorAll<HTMLElement>(".atlas-heteronym-tab");
    const panel1 = container.querySelector<HTMLElement>("#heteronym-panel-1")!;

    // Focus tab 0 and press ArrowRight
    tabs[0].dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));

    expect(tabs[1].classList.contains("active")).toBe(true);
    expect(panel1.style.display).toBe("block");

    // Press ArrowRight again (wraps around to tab 0)
    tabs[1].dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
    expect(tabs[0].classList.contains("active")).toBe(true);

    // Press ArrowLeft (wraps backwards to tab 1)
    tabs[0].dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowLeft", bubbles: true }));
    expect(tabs[1].classList.contains("active")).toBe(true);

    // Press Home (goes to tab 0)
    tabs[1].dispatchEvent(new KeyboardEvent("keydown", { key: "Home", bubbles: true }));
    expect(tabs[0].classList.contains("active")).toBe(true);

    // Press End (goes to tab 1)
    tabs[0].dispatchEvent(new KeyboardEvent("keydown", { key: "End", bubbles: true }));
    expect(tabs[1].classList.contains("active")).toBe(true);

    cleanup();
    container.remove();
  });

  test("clicking hatnote jump button activates the target tab", () => {
    const container = createFixture();
    const cleanup = bindHeteronymHandlers(container);

    const jumpBtn = container.querySelector<HTMLElement>("[data-heteronym-jump='1']")!;
    const tabs = container.querySelectorAll<HTMLElement>(".atlas-heteronym-tab");
    const panel1 = container.querySelector<HTMLElement>("#heteronym-panel-1")!;

    jumpBtn.click();

    expect(tabs[1].classList.contains("active")).toBe(true);
    expect(panel1.style.display).toBe("block");

    cleanup();
    container.remove();
  });

  test("syncs with location.hash on load and on hashchange", () => {
    window.location.hash = "#го́род";
    const container = createFixture();
    const cleanup = bindHeteronymHandlers(container);

    const tabs = container.querySelectorAll<HTMLElement>(".atlas-heteronym-tab");
    const panel1 = container.querySelector<HTMLElement>("#heteronym-panel-1")!;

    // Initial load with hash #го́род activates tab 1
    expect(tabs[1].classList.contains("active")).toBe(true);
    expect(panel1.style.display).toBe("block");

    // Fire hashchange to #горо́д
    window.location.hash = "#горо́д";
    window.dispatchEvent(new HashChangeEvent("hashchange"));

    expect(tabs[0].classList.contains("active")).toBe(true);
    const panel0 = container.querySelector<HTMLElement>("#heteronym-panel-0")!;
    expect(panel0.style.display).toBe("block");

    cleanup();
    container.remove();
    window.location.hash = "";
  });

  test("syncs with location.hash for batch heteronym headword (e.g. #обі́д, #8039)", () => {
    const container = document.createElement("div");
    container.innerHTML = `
      <div class="atlas-heteronym-nav" role="tablist">
        <button class="atlas-heteronym-tab active" data-heteronym-target="0" data-heteronym-headword="о́бід" role="tab" aria-selected="true" tabindex="0">о́бід</button>
        <button class="atlas-heteronym-tab" data-heteronym-target="1" data-heteronym-headword="обі́д" role="tab" aria-selected="false" tabindex="-1">обі́д</button>
      </div>
      <div id="heteronym-panel-0" data-heteronym-idx="0" role="tabpanel" style="display: block;">
        <button data-heteronym-jump="1">Go to обі́д</button>
        <p>Wheel rim content</p>
      </div>
      <div id="heteronym-panel-1" data-heteronym-idx="1" role="tabpanel" style="display: none;" hidden>
        <button data-heteronym-jump="0">Go to о́бід</button>
        <p>Lunch meal content</p>
      </div>
    `;
    document.body.appendChild(container);

    window.location.hash = "#обі́д";
    const cleanup = bindHeteronymHandlers(container);

    const tabs = container.querySelectorAll<HTMLElement>(".atlas-heteronym-tab");
    const panel0 = container.querySelector<HTMLElement>("#heteronym-panel-0")!;
    const panel1 = container.querySelector<HTMLElement>("#heteronym-panel-1")!;

    // Initial load with hash #обі́д activates tab 1
    expect(tabs[1].classList.contains("active")).toBe(true);
    expect(panel1.style.display).toBe("block");
    expect(panel0.style.display).toBe("none");

    // Fire hashchange to #о́бід
    window.location.hash = "#о́бід";
    window.dispatchEvent(new HashChangeEvent("hashchange"));

    expect(tabs[0].classList.contains("active")).toBe(true);
    expect(panel0.style.display).toBe("block");
    expect(panel1.style.display).toBe("none");

    cleanup();
    container.remove();
    window.location.hash = "";
  });

  test("cleanup removes event listeners", () => {
    const container = createFixture();
    const cleanup = bindHeteronymHandlers(container);

    const tabs = container.querySelectorAll<HTMLElement>(".atlas-heteronym-tab");
    cleanup();

    // After cleanup, click should not change active tab
    tabs[1].click();
    expect(tabs[1].classList.contains("active")).toBe(false);
    expect(tabs[0].classList.contains("active")).toBe(true);

    container.remove();
  });

  test("same-headword variants use distinct fragments in URL navigation (#8039)", () => {
    const container = document.createElement("div");
    container.innerHTML = `
      <div class="atlas-heteronym-nav" role="tablist">
        <button class="atlas-heteronym-tab active" data-heteronym-target="0" data-heteronym-headword="ва́жниця" data-heteronym-fragment="ва́жниця-animate" role="tab" aria-selected="true" tabindex="0">ва́жниця — поважна особа</button>
        <button class="atlas-heteronym-tab" data-heteronym-target="1" data-heteronym-headword="ва́жниця" data-heteronym-fragment="ва́жниця-inanimate" role="tab" aria-selected="false" tabindex="-1">ва́жниця — важлива справа</button>
        <button class="atlas-heteronym-tab" data-heteronym-target="2" data-heteronym-headword="важни́ця" data-heteronym-fragment="важни́ця" role="tab" aria-selected="false" tabindex="-1">важни́ця — ваги / віз</button>
      </div>
      <div id="heteronym-panel-0" data-heteronym-idx="0" data-heteronym-fragment="ва́жниця-animate" role="tabpanel" style="display: block;">
        <button data-heteronym-jump="1">Go to важлива справа</button>
        <p>Поважна особа content</p>
      </div>
      <div id="heteronym-panel-1" data-heteronym-idx="1" data-heteronym-fragment="ва́жниця-inanimate" role="tabpanel" style="display: none;" hidden>
        <button data-heteronym-jump="0">Go to поважна особа</button>
        <p>Важлива справа content</p>
      </div>
      <div id="heteronym-panel-2" data-heteronym-idx="2" data-heteronym-fragment="важни́ця" role="tabpanel" style="display: none;" hidden>
        <p>Чумацький прилад content</p>
      </div>
    `;
    document.body.appendChild(container);

    const cleanup = bindHeteronymHandlers(container);
    const tabs = container.querySelectorAll<HTMLElement>(".atlas-heteronym-tab");
    const panel0 = container.querySelector<HTMLElement>("#heteronym-panel-0")!;
    const panel1 = container.querySelector<HTMLElement>("#heteronym-panel-1")!;
    const panel2 = container.querySelector<HTMLElement>("#heteronym-panel-2")!;

    // 1. Click tab 1 ("важлива справа") -> updates hash to distinct #ва́жниця-inanimate
    tabs[1].click();
    expect(tabs[1].classList.contains("active")).toBe(true);
    expect(tabs[0].classList.contains("active")).toBe(false);
    expect(panel1.style.display).toBe("block");
    expect(panel0.style.display).toBe("none");
    expect(decodeURIComponent(window.location.hash)).toBe("#ва́жниця-inanimate");

    // 2. Reinitialize handler from that fragment (simulating page reload with #ва́жниця-inanimate)
    cleanup();
    const cleanup2 = bindHeteronymHandlers(container);
    expect(tabs[1].classList.contains("active")).toBe(true);
    expect(panel1.style.display).toBe("block");
    expect(tabs[0].classList.contains("active")).toBe(false);

    // 3. Navigate to third variant #важни́ця via hashchange
    window.location.hash = "#важни́ця";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(tabs[2].classList.contains("active")).toBe(true);
    expect(panel2.style.display).toBe("block");
    expect(panel1.style.display).toBe("none");

    // 4. Navigate back to first variant #ва́жниця-animate via hashchange
    window.location.hash = "#ва́жниця-animate";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(tabs[0].classList.contains("active")).toBe(true);
    expect(panel0.style.display).toBe("block");

    cleanup2();
    container.remove();
    window.location.hash = "";
  });

  test("getHeteronymFragment disambiguates colliding headwords via animacy or index", () => {
    const entries = [
      { headword: "ва́жниця", morphology: { paradigm: { animacy: "animate" } } },
      { headword: "ва́жниця", morphology: { paradigm: { animacy: "inanimate" } } },
      { headword: "важни́ця", morphology: { paradigm: { animacy: "inanimate" } } },
    ] as any;
    expect(getHeteronymFragment(entries[0], 0, entries)).toBe("ва́жниця-animate");
    expect(getHeteronymFragment(entries[1], 1, entries)).toBe("ва́жниця-inanimate");
    expect(getHeteronymFragment(entries[2], 2, entries)).toBe("важни́ця");
  });
});

describe("source boundaries on stress tabs (#14025)", () => {
  test("a raw parent's historical card, English and origin cannot pass into either reading (F5)", () => {
    const record: EntryRecord = {
      slug: "замок", kind: "article", aliases: [], relations: [], provenance: [],
      renderContext: { practiceLevels: [], componentLinks: [] },
      entry: {
        lemma: "замок", url_slug: "замок", gloss: "lock, castle", pos: "noun",
        definition_cards: [{
          id: "sum11", source: "СУМ-11", definitions: ["PARENT_QUOTE"],
          excerpt: "PARENT_QUOTE", distortion_note: "PARENT_NOTE", red_flag: true,
        }],
        enrichment: {
          translation: { en: ["PARENT_ENGLISH"], source: "parent" },
          etymology: { text: "PARENT_ORIGIN", source: "parent" },
          morphology: { form_count: 81, forms: [{ form: "PARENT_FORM" }] },
        },
        heteronyms: [
          { lemma: "замок", url_slug: "замок", headword: "за́мок", gloss: null,
            enrichment: { meaning: { source: "СУМ-20", definitions: ["OWN"] } },
            morphology: { pos: "noun", form_count: 0, paradigm: { kind: "noun",
              cases: { називний: { singular: "за́мок", plural: "за́мки" } } } } },
          { lemma: "замок", url_slug: "замок", headword: "замо́к", gloss: null,
            morphology: { pos: "noun", form_count: 81, paradigm: { kind: "other" } } },
        ],
      },
    };
    const html = renderWordAtlasArticle({ record, generatedAt: "test", manifestVersion: "1" });
    const doc = new DOMParser().parseFromString(html, "text/html");
    expect(doc.body.textContent).not.toMatch(/PARENT_|lock, castle/);
    const [populated, held] = doc.querySelectorAll(".atlas-heteronym-panel");
    expect(populated.textContent).toContain("OWN");
    expect(populated.querySelectorAll(".paradigm-table td.form")).toHaveLength(14);
    expect(populated.textContent).toContain("2 форми");
    expect(held.textContent).not.toMatch(/OWN|81 форм/);
    expect(held.querySelector(".def-card, .paradigm-table")).toBeNull();
  });

  test("a pointer-only ULIF fallback has no definition or tab hint, but keeps its stress", () => {
    const record: EntryRecord = {
      slug: "валковий", kind: "article", aliases: [], relations: [], provenance: [],
      renderContext: { practiceLevels: [], componentLinks: [] },
      entry: { lemma: "валковий", url_slug: "валковий", gloss: null },
    };
    const html = renderWordAtlasArticle({ record, generatedAt: "test", manifestVersion: "1" });
    const doc = new DOMParser().parseFromString(html, "text/html");
    expect(doc.querySelectorAll(".atlas-heteronym-tab")).toHaveLength(2);
    expect(doc.body.textContent).not.toContain("від:");
    expect(doc.querySelector(".def-card")).toBeNull();
  });
});

describe("an explicit article projection wins over the bundled stress pair", () => {
  const route = { lemma: "замок", url_slug: "замок", gloss: null };
  const side = {
    ...route, headword: "за́мок",
    definition_cards: [{ id: "ulif-short", source: "ULIF", definitions: ["BOUND_MEANING"] }],
    morphology: {
      pos: "noun", source: "ULIF", form_count: 1, forms: [],
      printed: [[{ text: "BOUND_FORM", form: true, rows: 1, cols: 1 }]],
    },
  };
  function render(entry: EntryRecord["entry"]) {
    const record: EntryRecord = {
      slug: route.url_slug, kind: "article", entry, aliases: [], relations: [], provenance: [],
      renderContext: { practiceLevels: ["A1"], componentLinks: [] },
    };
    return new DOMParser().parseFromString(
      renderWordAtlasArticle({ record, generatedAt: "test", manifestVersion: "1" }), "text/html",
    );
  }

  test("a neutral route cannot fall back to bundled tabs, forms, badges or practice", () => {
    const held = render({ ...route, heteronyms: [] });
    expect(held.querySelector("h1")?.textContent).toContain(route.lemma);
    expect(held.querySelector('[role="tab"], .def-card, .paradigm-table, .status-badge')).toBeNull();
    expect(held.querySelector('[data-practice-available="true"]')).toBeNull();
    expect(held.body.textContent).not.toMatch(/будівля|пристрій|VESUM/);
    expect(render(route).querySelectorAll('[role="tab"]')).toHaveLength(2);
    expect(render({ ...route, heteronyms: null } as unknown as EntryRecord["entry"])
      .querySelectorAll('[role="tab"]')).toHaveLength(2);
  });

  test("a single attested reading replaces every parent layer without tabs", () => {
    const doc = render({
      ...route, gloss: "SIBLING_GLOSS", heteronyms: [side],
      enrichment: { translation: { en: ["SIBLING_TRANSLATION"], source: "other" } },
      wiki_reference: { wikipedia: { title: "SIBLING_WIKI", summary: "SIBLING_SUMMARY" } },
      course_usage: [{ track: "a1", module_num: 1, slug: "SIBLING_COURSE", context: "vocabulary" }],
    });
    expect(doc.querySelector('[role="tab"]')).toBeNull();
    expect(doc.querySelector("h1")?.textContent).toContain(side.headword);
    expect(doc.querySelector(".def-card")?.textContent).toContain("BOUND_MEANING");
    expect(doc.querySelector(".paradigm-table td")?.textContent).toBe("BOUND_FORM");
    expect(doc.body.textContent).not.toMatch(/SIBLING_|будівля|пристрій/);
  });

  test("spelling-level course_usage renders once above tabs with neutral note and never inside tabs (defect class: heteronym_course_usage_dropped_or_duplicated)", () => {
    const second = {
      ...route,
      headword: "замо́к",
      definition_cards: [{ id: "ulif-short", source: "ULIF", definitions: ["LOCK_MEANING"] }],
      enrichment: {
        translation: { en: ["lock"], source: "kaikki/Wiktionary (CC BY-SA 3.0)", pos: "noun" },
        etymology: { text: "From Proto-Slavic *zamъkъ.", source: "kaikki/Wiktionary (CC BY-SA 3.0)" },
      },
      sections: {
        idioms: {
          source: "ULIF",
          items: [{ phrase: "тримати за сімома замками", definition: "Замикати.", source: "ULIF" }],
        },
      },
    };
    const first = {
      ...side,
      enrichment: {
        translation: { en: ["castle"], source: "kaikki/Wiktionary (CC BY-SA 3.0)", pos: "noun" },
        etymology: { text: "Borrowed from Polish zamek.", source: "kaikki/Wiktionary (CC BY-SA 3.0)" },
      },
    };
    const doc = render({
      ...route,
      heteronyms: [first, second],
      course_usage: [
        { track: "b1", module_num: 2, slug: "b1-castle-lesson", context: "vocabulary" },
        { track: "a2", module_num: 3, slug: "a2-castle-lesson", context: "vocabulary" },
        { track: "c2", module_num: 1, slug: "hidden-c2-lesson", context: "vocabulary" },
        { track: "folk", module_num: 1, slug: "retired-folk-lesson", context: "vocabulary" },
      ],
    });
    const shared = doc.querySelector(".atlas-shared-course-usage");
    const nav = doc.querySelector(".atlas-heteronym-nav");
    expect(shared).not.toBeNull();
    expect(nav).not.toBeNull();
    // Shared spelling-level course section stands BEFORE the tab bar, sorted by public track.
    expect(Boolean(shared!.compareDocumentPosition(nav!) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
    const sharedLinks = Array.from(shared!.querySelectorAll(".used-in-card .module-title")).map((el) => el.textContent);
    expect(sharedLinks).toEqual(["a2-castle-lesson", "b1-castle-lesson"]);
    expect(shared!.textContent).toContain("можуть відповідати будь-якому з наголосів");
    expect(shared!.textContent).not.toContain("hidden-c2-lesson");
    expect(shared!.textContent).not.toContain("retired-folk-lesson");
    // Panels keep their own reading-bound English/etymology/idioms and never duplicate course links.
    const panels = doc.querySelectorAll(".atlas-heteronym-panel");
    expect(panels).toHaveLength(2);
    expect(panels[0].textContent).toContain("castle");
    expect(panels[0].textContent).toContain("Polish zamek");
    expect(panels[0].textContent).not.toContain("lock");
    expect(panels[0].textContent).not.toContain("a2-castle-lesson");
    expect(panels[1].textContent).toContain("lock");
    expect(panels[1].textContent).toContain("Proto-Slavic");
    expect(panels[1].textContent).toContain("тримати за сімома замками");
    expect(panels[1].textContent).not.toContain("castle");
    expect(panels[1].textContent).not.toContain("a2-castle-lesson");
  });
});
