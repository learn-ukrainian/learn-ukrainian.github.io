import { describe, expect, test } from "vitest";
import { Window } from "happy-dom";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { CHROME_STRINGS } from "@site/src/lib/i18n/chrome";
import { formatOrigin } from "@site/src/lib/lexicon/format-origin";
import wordAtlasCss from "@site/src/styles/word-atlas.css?raw";
import {
  articleAttribution,
  atlasLinkLookupKeys,
  translationAttributions,
  atlasWikipediaOkAsIntro,
  buildAtlasLinkCatalogFromSearchRows,
  buildFutureTenseNumbers,
  buildWordAtlasArticleView,
  classifyRenderedArticleTier,
  formatConditionalForm,
  formatKhayImperative,
  formatPos,
  formatTranslationSource,
  isModernDefinitionCard,
  isSum11DefinitionCard,
  sanitizeWikiReference,
  shouldRenderDefinitionCard,
  type AtlasLinkCatalog,
  type Enrichment,
  type EnrichmentExample,
  type VerbParadigm,
} from "@site/src/lib/lexicon/word-atlas-article-model";
import { renderWordAtlasArticle } from "../helpers/render-word-atlas-article";
import { articleProps } from "../helpers/word-atlas-record";

describe("counted stress in Atlas teaching examples", () => {
  // Exact examples from atlas-v1-90605067cb27589f, shards p06-36, p06-0b and p06-12, asset 553734444.
  const printedExample: EnrichmentExample = Object.freeze({
    uk: "У ме́не є два моло́дші брати́.",
    en: "I have two younger brothers.",
    source: "Anna Ohoiko",
    locator: "ohoiko-1000-words entry 48",
  });
  const correctedUk = "У ме́не є два моло́дші бра́ти.";
  const sonExample: EnrichmentExample = Object.freeze({
    uk: "У Василя́ є три сини́.",
    en: "Vasyl has three sons.",
    source: "Anna Ohoiko",
    locator: "ohoiko-1000-words entry 756",
  });
  const correctedSonUk = "У Василя́ є три си́ни.";
  const timeExample: EnrichmentExample = Object.freeze({
    uk: "Миха́йло був у Пари́жі чоти́ри рази́.",
    en: "Mykhailo has been to Paris four times.",
    source: "Anna Ohoiko",
    locator: "ohoiko-1000-words entry 696",
  });
  const correctedTimeUk = "Миха́йло був у Пари́жі чоти́ри ра́зи.";
  const bookUrl = "https://www.ukrainianlessons.com/1000words/";
  const morphology: NonNullable<Enrichment["morphology"]> = {
    pos: "noun",
    form_count: 1,
    forms: [{ form: "брати", label: "називний множини", stress: "брати́" }],
    paradigm: { kind: "noun", cases: { називний: { singular: "брат", plural: "брати" } } },
    stress: { source: "ULIF", forms: { брати: "брати́" } },
    source: "ULIF",
  };
  const glosses: Record<string, string> = { брат: "brother", син: "son", раз: "time (occasion)" };

  function exampleArticle(example = printedExample, lemma = "брат") {
    return articleProps({
      lemma, url_slug: lemma, gloss: glosses[lemma] ?? null, pos: "noun", entry_type: "lemma",
      primary_source: "built_vocabulary", course_usage: [],
      enrichment: { examples: [example], morphology: lemma === "брат" ? morphology : undefined },
    });
  }

  const archivedExamples = [
    { lemma: "брат", original: printedExample, corrected: correctedUk },
    { lemma: "син", original: sonExample, corrected: correctedSonUk },
    { lemma: "раз", original: timeExample, corrected: correctedTimeUk },
  ];

  test.each([
    ["archived", printedExample],
    ["rebuilt", Object.freeze({ ...printedExample, source_file: "anna-ohoiko-1000-words-2nd-ed",
      source_title: "1000 Most Useful Ukrainian Words", source_url: bookUrl })],
  ])("%s example keeps its raw quotation, credit and dictionary morphology", (_kind, example) => {
    const { record, generatedAt, manifestVersion } = exampleArticle(example);
    const view = buildWordAtlasArticleView(record, generatedAt, manifestVersion);
    expect(view.examples).toEqual([{ example, correctedUk }]);
    expect(view.examples[0].example).toBe(example);
    expect(view.enrichment?.examples?.[0].uk).toBe(printedExample.uk);
    expect(view.enrichment?.morphology).toBe(morphology);
    expect(view.stressDisplay("брати")).toBe("брати́");
  });

  test.each([
    ["different credit", { ...printedExample, source: "Other author" }, "брат"],
    ["different locator", { ...printedExample, locator: "ohoiko-1000-words entry 49" }, "брат"],
    ["different book", { ...printedExample, source_file: "anna-ohoiko-500-verbs" }, "брат"],
    ["different text", { ...printedExample, uk: `${printedExample.uk} ` }, "брат"],
    ["already corrected", { ...printedExample, uk: correctedUk }, "брат"],
    ["different lemma", printedExample, "сестра"],
    ["the other corrected article's locator", { ...sonExample, locator: printedExample.locator }, "син"],
  ])("%s is outside the correction's exact match", (_kind, example, lemma) => {
    const props = exampleArticle(example, lemma);
    const view = buildWordAtlasArticleView(props.record, props.generatedAt, props.manifestVersion);
    expect(view.examples).toEqual([{ example, correctedUk: undefined }]);
    const doc = new DOMParser().parseFromString(renderWordAtlasArticle(props), "text/html");
    expect(doc.querySelector(".example-uk")?.textContent).toBe(example.uk);
    expect(doc.querySelector(".example-item")?.textContent).not.toContain("Наголос виправлено");
  });

  test.each(archivedExamples)("$lemma renders the correction label and keeps the original credit and English", ({ lemma, original, corrected }) => {
    const props = exampleArticle(original, lemma);
    const view = buildWordAtlasArticleView(props.record, props.generatedAt, props.manifestVersion);
    expect(view.enrichment?.examples?.[0]).toBe(original);
    const doc = new DOMParser().parseFromString(renderWordAtlasArticle(props), "text/html");
    const examples = doc.querySelectorAll(".example-item");
    expect(examples).toHaveLength(1);
    const example = examples[0];
    expect(example.querySelector(".example-uk")?.textContent).toBe(corrected);
    expect(example.querySelector(".example-en[lang=en]")?.textContent).toBe(original.en);
    expect(example.textContent).not.toContain(original.uk);
    expect(example.textContent).toContain("Наголос виправлено");
    expect(example.querySelector("blockquote")).toBeNull();
    expect(example.textContent).toContain(original.source);
    expect(example.textContent).toContain(original.locator);
    expect(example.querySelector("cite a")?.getAttribute("href")).toBe(bookUrl);
  });

  // Defect class: counted-stress correction or book attribution is hidden by CSS or missing from
  // the complete learner article at phone (390px) or desktop (1440px) widths. Evaluated in happy-dom
  // with the real word-atlas.css stylesheet instead of cold-launching Chrome in a unit worker.
  test("the complete learner article shows the correction and attribution at phone and desktop widths", async () => {
    type WindowElement = NonNullable<ReturnType<Window["document"]["querySelector"]>>;
    type WindowNode = WindowElement["childNodes"][number];

    function isElementHidden(win: Window, el: WindowElement): boolean {
      if (el.hasAttribute("hidden") || el.getAttribute("aria-hidden") === "true") return true;
      const style = win.getComputedStyle(el);
      if (style.display === "none") return true;
      if (style.visibility === "hidden" || style.visibility === "collapse") return true;
      if (style.opacity !== "" && Number(style.opacity) === 0) return true;
      if (style.fontSize === "0px") return true;
      if (
        /^rect\(\s*0(?:px)?\s*,\s*0(?:px)?\s*,\s*0(?:px)?\s*,\s*0(?:px)?\s*\)$/i.test(style.clip)
        || style.clipPath === "inset(50%)"
      ) {
        return true;
      }
      if ((style.width === "0px" || style.height === "0px") && style.overflow === "hidden") return true;
      return false;
    }

    function visibleText(win: Window, root: WindowElement | null): string {
      if (!root) return "";
      const parts: string[] = [];
      const visit = (node: WindowNode) => {
        if (node.nodeType === 3) {
          if (node.textContent) parts.push(node.textContent);
          return;
        }
        if (node.nodeType !== 1) return;
        const el = node as unknown as WindowElement;
        const tag = el.tagName.toUpperCase();
        if (tag === "SCRIPT" || tag === "STYLE" || tag === "TEMPLATE") return;
        if (isElementHidden(win, el)) return;
        for (const child of Array.from(el.childNodes)) visit(child);
      };
      visit(root);
      return parts.join("").replace(/\s+/g, " ").trim();
    }

    function isVisibleInWindow(win: Window, el: WindowElement | null): boolean {
      if (!el || !el.isConnected) return false;
      for (let current: WindowElement | null = el; current; current = current.parentElement) {
        if (isElementHidden(win, current)) return false;
      }
      return visibleText(win, el).length > 0;
    }

    const replays = archivedExamples.map(({ lemma, original, corrected }) => ({
      url: `http://localhost/lexicon/${encodeURIComponent(lemma)}/`,
      html: `<!doctype html><html lang="uk"><head><meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1"><style>${wordAtlasCss}</style>
        </head><body>${renderWordAtlasArticle(exampleArticle(original, lemma))}</body></html>`,
      original,
      corrected,
    }));

    for (const viewport of [
      { width: 390, height: 844 },
      { width: 1440, height: 900 },
    ]) {
      for (const { url, html, original, corrected } of replays) {
        const win = new Window({
          url,
          width: viewport.width,
          height: viewport.height,
          settings: {
            disableCSSFileLoading: true,
            disableJavaScriptFileLoading: true,
            disableIframePageLoading: true,
          },
        });
        try {
          win.document.write(html);
          win.document.close();
          expect(win.matchMedia("(max-width: 720px)").matches).toBe(viewport.width <= 720);
          const examples = win.document.querySelectorAll("[data-word-atlas] .example-item");
          expect(examples).toHaveLength(1);
          const example = examples[0];
          const exampleUk = example.querySelector(".example-uk");
          const exampleEn = example.querySelector(".example-en");
          expect(isVisibleInWindow(win, exampleUk)).toBe(true);
          expect(visibleText(win, exampleUk)).toBe(corrected);
          expect(visibleText(win, exampleEn)).toBe(original.en);
          const correctionNote = Array.from(example.querySelectorAll("*")).find(
            (el) =>
              visibleText(win, el).includes("Наголос виправлено")
              && !Array.from(el.children).some((child) => visibleText(win, child).includes("Наголос виправлено")),
          ) ?? null;
          expect(isVisibleInWindow(win, correctionNote)).toBe(true);
          const bookLinks = Array.from(example.querySelectorAll('a[href], [role="link"]')).filter(
            (el) => (el.getAttribute("aria-label") ?? visibleText(win, el)).trim() === "1000 Most Useful Ukrainian Words",
          );
          expect(bookLinks).toHaveLength(1);
          expect(isVisibleInWindow(win, bookLinks[0])).toBe(true);
          const exampleText = visibleText(win, example);
          expect(exampleText).toContain(original.locator);
          expect(exampleText).not.toContain(original.uk);
        } finally {
          await win.happyDOM.close();
        }
      }
    }
  });
});

describe("formatPos", () => {
  test("shows distinct morphology and article readings in stable order", () => {
    expect(formatPos("conjunction", "adverb")).toBe("прислівник · сполучник");
  });

  test("includes later enrichment readings without duplicating labels", () => {
    expect(
      formatPos("conjunction", "adverb", {
        cefrPos: "adverb",
        translationPos: "conjunction",
        definitionCards: [
          {
            id: "vts",
            source: "ВТС",
            definitions: ["1. спол. для протиставлення; 2. присл., у знач. вставн. сл."],
          },
        ],
      }),
    ).toBe("прислівник · сполучник");
  });

  test("tokenizes explicit multi-label signals", () => {
    expect(formatPos("adverb / conjunction", undefined)).toBe("прислівник · сполучник");
  });

  test("does not treat a free-text definition mention as a POS reading", () => {
    expect(
      formatPos("adjective", "adjective", {
        definitionCards: [
          {
            id: "vts",
            source: "ВТС",
            definitions: ["Уживається з іменником у словосполученні."],
          },
        ],
      }),
    ).toBe("прикметник");
  });

  test("keeps a single-POS label when all signals agree", () => {
    expect(formatPos("noun", "noun")).toBe("іменник");
  });
});

describe("formattedOrigin in article view model", () => {
  function makeEntry(etymology?: { text: string; source: string }) {
    return articleProps({
      lemma: "монета",
      url_slug: "moneta",
      gloss: "coin",
      entry_type: "lemma",
      pos: "noun",
      ipa: null,
      primary_source: "course",
      course_usage: [],
      enrichment: etymology ? { etymology } : undefined,
    });
  }

  test("returns cleaned origin for Kaikki-sourced etymology", () => {
    const view = buildWordAtlasArticleView(
      makeEntry({ text: "From Latin monēta.", source: "kaikki/Wiktionary (CC BY-SA 3.0)" }).record,
      "test",
      "test",
    );
    expect(view.formattedOrigin).toEqual({ text: "From Latin monēta.", source: "Wiktionary" });
  });

  test("returns null for ESUM-only label etymology", () => {
    const view = buildWordAtlasArticleView(
      makeEntry({ text: "Стаття ЕСУМ: монета; етимонів: 2.", source: "ЕСУМ" }).record,
      "test",
      "test",
    );
    expect(view.formattedOrigin).toBeNull();
  });

  test("overview origin card waits for a source when origin is missing", () => {
    const view = buildWordAtlasArticleView(makeEntry().record, "test", "test");
    const originCard = view.articleOverview.find((card) => card.label === "Походження");
    expect(originCard).toBeDefined();
    expect(originCard!.ready).toBe(false);
    expect(originCard!.detail).toBe("очікує джерело");
  });

  test("overview origin card uses a short count instead of formatted prose", () => {
    const view = buildWordAtlasArticleView(
      makeEntry({ text: "From Latin monēta.", source: "kaikki/Wiktionary (CC BY-SA 3.0)" }).record,
      "test",
      "test",
    );
    const originCard = view.articleOverview.find((card) => card.label === "Походження");
    expect(originCard).toBeDefined();
    expect(originCard!.ready).toBe(true);
    expect(originCard!.detail).toBe("1 картка");
  });

  test("overview origin card does not expose an ESUM-style dump", () => {
    const dump = "Вода, віднйк «діжечка для води»…";
    const view = buildWordAtlasArticleView(
      makeEntry({ text: dump, source: "ЕСУМ" }).record,
      "test",
      "test",
    );
    const originCard = view.articleOverview.find((card) => card.label === "Походження");
    expect(originCard).toBeDefined();
    expect(originCard!.ready).toBe(true);
    expect(originCard!.detail).toBe("1 картка");
    expect(originCard!.detail).not.toContain(dump);
  });

  test("article etymology renders full stored ESUM text, not a 160-char clip", () => {
    // Long enough that formatOrigin would truncate with "…" — article must keep the store.
    const fullEsum =
      "псл. *voda; споріднене з лит. vanduõ, vandеñs «вода», прус. wundan, гот. watō, двн. waʒӡаr «тс.», " +
      "інд. udakám «вода», тох. А/В wär «тс.»; іє. *u̯ed- / *u̯od- «мокрий, вода»; " +
      "пор. також дінд. unátti «змочує», лат. unda «хвиля».";
    expect(fullEsum.length).toBeGreaterThan(160);
    const clipped = formatOrigin({ text: fullEsum, source: "ЕСУМ, т. 1, с. 413" });
    expect(clipped?.text.endsWith("…")).toBe(true);
    expect(clipped!.text).not.toBe(fullEsum);

    const html = renderWordAtlasArticle(
      articleProps({
        lemma: "вода",
        url_slug: "вода",
        gloss: "water",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          etymology: { text: fullEsum, source: "ЕСУМ, т. 1, с. 413" },
        },
      }),
    );
    expect(html).toContain(fullEsum);
    expect(html).toContain("Джерело: ЕСУМ, т. 1, с. 413");
    expect(html).not.toContain(clipped!.text);
  });
});

describe("Atlas Wikipedia rusalka-kin intro gate (#7379)", () => {
  const liveExtract =
    "Береги́ня — істота східнослов’янської міфології, нижчий дух, споріднений із русалками. Ім'я духа пов'язують з берегами.";
  const goddessExtract =
    "Берегиня — за давньослов'янськими релігійними уявленнями, мати всього живого, первісне божество – захисниця людини.";

  test("refuses the live Берегиня rusalka-kin REST extract", () => {
    expect(
      atlasWikipediaOkAsIntro("берегиня", {
        description: "істота слов'янської міфології",
        extract: liveExtract,
      }),
    ).toBe(false);
    const sanitized = sanitizeWikiReference("берегиня", {
      wikipedia: {
        title: "Берегиня",
        summary: liveExtract,
        url: "https://uk.wikipedia.org/wiki/%D0%91%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
      },
      wiktionary_url: "https://uk.wiktionary.org/wiki/берегиня",
      attribution: "CC BY-SA 4.0",
    });
    expect(sanitized?.wikipedia).toBeUndefined();
    expect(sanitized?.wiktionary_url).toContain("wiktionary");
  });

  test("hydrated берегиня page keeps СУМ-20 lead and drops Wikipedia rusalka intro", () => {
    const html = renderWordAtlasArticle(
      articleProps({
        lemma: "берегиня",
        url_slug: "берегиня",
        gloss:
          "За давньослов'янськими релігійними уявленнями, мати всього живого, первісне божество – захисниця людини, богиня родючості, природи та добра.",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          definition_cards: [
            {
              id: "sum20",
              source: "СУМ-20",
              source_pill: "СУМ-20",
              definitions: [
                "1. За давньослов'янськими релігійними уявленнями, мати всього живого, первісне божество – захисниця людини, богиня родючості. 3. заст. Русалка.",
              ],
            },
          ],
          translation: { en: ["Berehynia"], source: "Wikidata" },
        },
        wiki_reference: {
          wikipedia: {
            title: "Берегиня",
            summary: liveExtract,
            url: "https://uk.wikipedia.org/wiki/%D0%91%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
          },
          wiktionary_url: "https://uk.wiktionary.org/wiki/берегиня",
          attribution: "CC BY-SA 4.0",
        },
      }),
    );
    expect(html).toContain("богиня родючості");
    expect(html).toContain("Berehynia");
    expect(html).toContain("заст. Русалка");
    expect(html).not.toContain("нижчий дух");
    expect(html).not.toContain("споріднений із русалками");
    expect(html).not.toContain("істота східнослов");
  });

  test("keeps a goddess-protectress excerpt and a rusalka lemma card", () => {
    expect(atlasWikipediaOkAsIntro("берегиня", { extract: goddessExtract })).toBe(true);
    expect(
      atlasWikipediaOkAsIntro("русалка", {
        extract: "Русалка — міфологічна істота, нижчий дух, споріднений із русалками.",
      }),
    ).toBe(true);

    const view = buildWordAtlasArticleView(
      articleProps({
        lemma: "берегиня",
        url_slug: "берегиня",
        gloss: goddessExtract,
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        wiki_reference: {
          wikipedia: {
            title: "Берегиня",
            summary: goddessExtract,
            url: "https://uk.wikipedia.org/wiki/%D0%91%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
          },
          attribution: "CC BY-SA 4.0",
        },
      }).record,
      "test",
      "test",
    );
    expect(view.entry.wiki_reference?.wikipedia?.summary).toBe(goddessExtract);
  });
});

describe("enrichment.examples in article view and rendering (#7452)", () => {
  test("renders bilingual examples on article HTML", () => {
    const html = renderWordAtlasArticle(
      articleProps({
        lemma: "автобус",
        url_slug: "автобус",
        gloss: "bus",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          translation: { en: ["bus"], source: "learner_english_gloss" },
          sources: ["learner_english_gloss"],
          examples: [
            {
              uk: "Сашко́ ї́здить в шко́лу авто́бусом.",
              en: "Sashko goes to school by bus.",
              source: "Anna Ohoiko",
              locator: "ohoiko-1000-words entry 3",
            },
          ],
        },
      }),
    );
    expect(html).toContain("Приклади");
    expect(html).toContain("Сашко́ ї́здить в шко́лу авто́бусом.");
    expect(html).toContain("Sashko goes to school by bus.");
    expect(html).toContain("Anna Ohoiko");
    expect(html).toContain("ohoiko-1000-words entry 3");
  });

  test("includes example source in article sources list", () => {
    const view = buildWordAtlasArticleView(
      articleProps({
        lemma: "автобус",
        url_slug: "автобус",
        gloss: "bus",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          translation: { en: ["bus"], source: "learner_english_gloss" },
          examples: [
            {
              uk: "Сашко́ ї́здить в шко́лу авто́бусом.",
              en: "Sashko goes to school by bus.",
              source: "Anna Ohoiko",
              locator: "ohoiko-1000-words entry 3",
            },
          ],
        },
      }).record,
      "test",
      "test",
    );
    expect(view.sourceList).toContain("Anna Ohoiko");
    expect(view.sourceList).not.toContain("learner_english_gloss");
    expect(view.sourceList.filter((source) => source === "Anna Ohoiko")).toHaveLength(1);
  });
});

describe("translation source humanization (#7459)", () => {
  test("maps learner_english_gloss to Anna Ohoiko", () => {
    expect(formatTranslationSource("learner_english_gloss")).toBe("Anna Ohoiko");
  });

  test("maps agy_en_proposal to the model translation label", () => {
    expect(formatTranslationSource("agy_en_proposal")).toBe("модельний переклад");
  });

  test("keeps dmklinger and other sources distinct", () => {
    expect(formatTranslationSource("dmklinger")).toBe("dmklinger");
    expect(formatTranslationSource("Wikidata")).toBe("Wikidata");
    expect(formatTranslationSource("kaikki")).toBe("kaikki");
  });

  test("handles nullish translation sources", () => {
    expect(formatTranslationSource(undefined)).toBeNull();
    expect(formatTranslationSource(null)).toBeNull();
  });

  test("buildWordAtlasArticleView exposes humanized translationSource", () => {
    const ohoikoView = buildWordAtlasArticleView(
      articleProps({
        lemma: "автобус",
        url_slug: "автобус",
        gloss: "bus",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          translation: { en: ["bus"], source: "learner_english_gloss" },
        },
      }).record,
      "test",
      "test",
    );
    expect(ohoikoView.translationSource).toBe("Anna Ohoiko");

    const dmklingerView = buildWordAtlasArticleView(
      articleProps({
        lemma: "прапор",
        url_slug: "прапор",
        gloss: "flag",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          translation: { en: ["flag"], source: "dmklinger" },
        },
      }).record,
      "test",
      "test",
    );
    expect(dmklingerView.translationSource).toBe("dmklinger");

    const emptyView = buildWordAtlasArticleView(
      articleProps({
        lemma: "слово",
        url_slug: "слово",
        gloss: "word",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
      }).record,
      "test",
      "test",
    );
    expect(emptyView.translationSource).toBeNull();
  });

  test("renders Anna Ohoiko and the supported book for a proven translation term", () => {
    const html = renderWordAtlasArticle(
      articleProps({
        lemma: "автобус",
        url_slug: "автобус",
        gloss: "bus",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          translation: { en: ["bus"], source: "learner_english_gloss", attributions: [
            { text: "bus", source: "Anna Ohoiko", source_file: "anna-ohoiko-1000-words-2nd-ed" },
          ] },
        },
      }),
    );
    expect(html).toContain("<h2>Переклад</h2>");
    expect(html).toContain("Джерело: Anna Ohoiko");
    expect(html).toContain("1000 Most Useful Ukrainian Words");
    expect(html).toContain("<q>bus</q>");
    expect(html).not.toContain("Джерело: learner_english_gloss");
  });

  test("renders dmklinger label on Переклад block for dmklinger", () => {
    const html = renderWordAtlasArticle(
      articleProps({
        lemma: "прапор",
        url_slug: "прапор",
        gloss: "flag",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          translation: { en: ["flag", "banner"], source: "dmklinger" },
        },
      }),
    );
    expect(html).toContain("<h2>Переклад</h2>");
    expect(html).toContain("Джерело: dmklinger");
    expect(html).not.toContain("Джерело: Anna Ohoiko");
  });
});

describe("verb pedagogy strip (#7471)", () => {
  function verbProps(verb_pedagogy: Enrichment["verb_pedagogy"]) {
    return articleProps({
      lemma: "аналізувати",
      url_slug: "аналізувати",
      gloss: "to analyze",
      entry_type: "lemma",
      pos: "verb",
      ipa: null,
      primary_source: "course",
      course_usage: [],
      enrichment: { verb_pedagogy },
    });
  }

  test("renders aspect, partner link, stems, and government when all present", () => {
    const html = renderWordAtlasArticle(
      verbProps({
        aspect: "imperfective",
        aspect_partner: { lemma: "проаналізувати", url_slug: "проаналізувати", source: "Anna Ohoiko" },
        stems: { present_future: ["аналізу-", "проаналізу-"], source: "Anna Ohoiko" },
        government: [{ label: "+ accusative", source: "Anna Ohoiko" }],
      }),
    );
    expect(html).toContain("<h2>Вид і керування</h2>");
    expect(html).toContain("недоконаний");
    expect(html).toContain('href="/lexicon/проаналізувати"');
    expect(html).toContain("проаналізувати");
    expect(html).toContain("аналізу- | проаналізу-");
    expect(html).toContain("+ accusative");
    expect(html).toContain("Джерело: VESUM, Anna Ohoiko");
  });

  test("renders a plain partner label without a link when url_slug is absent", () => {
    const html = renderWordAtlasArticle(
      verbProps({ aspect_partner: { lemma: "проаналізувати", source: "Anna Ohoiko" } }),
    );
    expect(html).toContain("проаналізувати");
    expect(html).not.toContain('href="/lexicon/проаналізувати"');
  });

  test("omits the whole section when verb_pedagogy is absent", () => {
    const html = renderWordAtlasArticle(
      articleProps({
        lemma: "автобус",
        url_slug: "автобус",
        gloss: "bus",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
      }),
    );
    expect(html).not.toContain("Вид і керування");
  });

  test("omits the section when verb_pedagogy is present but empty", () => {
    const html = renderWordAtlasArticle(verbProps({}));
    expect(html).not.toContain("Вид і керування");
  });
});

describe("verb imperative and past morphology blocks (#7609)", () => {
  function verbProps(
    paradigm?: VerbParadigm,
    forms: Array<{ form: string; label: string }> = [],
    lemma = "бути",
  ) {
    return articleProps({
      lemma,
      url_slug: lemma,
      gloss: lemma === "читати" ? "to read" : "to be",
      entry_type: "lemma",
      pos: "verb",
      ipa: null,
      primary_source: "course",
      course_usage: [],
      enrichment: {
        morphology: {
          pos: "verb",
          form_count: forms.length,
          forms,
          source: "VESUM",
          paradigm,
        },
      },
    });
  }

  test("renders imperative and past forms in their own tables", () => {
    const html = renderWordAtlasArticle(
      verbProps({
        kind: "verb",
        infinitive: "бути",
        tenses: {
          теперішній: { однина: { "1": "є" }, множина: { "1": "є" } },
        },
        imperative: { однина: { "2": "будь" }, множина: { "1": "будьмо", "2": "будьте" } },
        past: { "чол.": "був", "жін.": "була", "сер.": "було", множина: "були" },
      }),
    );

    const document = new DOMParser().parseFromString(html, "text/html");
    const tableWithCaption = (caption: string) =>
      Array.from(document.querySelectorAll("table")).find(
        (table) => table.querySelector("caption")?.textContent === caption,
      );
    const tableRows = (caption: string) => {
      const table = tableWithCaption(caption);
      expect(table).toBeDefined();
      return Array.from(table!.querySelectorAll("tbody tr")).map((row) =>
        Array.from(row.querySelectorAll("td")).map((cell) => cell.textContent),
      );
    };

    expect(tableRows("Наказовий")).toEqual([
      ["2 особа", "будь", ""],
      ["1 особа (мн.)", "", "будьмо"],
      ["2 особа (мн.)", "", "будьте"],
    ]);
    expect(tableRows("Минулий")).toEqual([
      ["чол.", "був"],
      ["жін.", "була"],
      ["сер.", "було"],
      ["множина", "були"],
    ]);
  });

  test("does not render imperative or past captions for a tense-only paradigm", () => {
    const html = renderWordAtlasArticle(
      verbProps({
        kind: "verb",
        tenses: {
          теперішній: { однина: { "1": "є" } },
          майбутній: {},
        },
      }),
    );

    expect(html).toContain("<caption>теперішній</caption>");
    expect(html).not.toContain("майбутній");
    expect(html).not.toContain("Наказовий");
    expect(html).not.toContain("Минулий");
  });

  test("does not render empty imperative or past sub-blocks", () => {
    const html = renderWordAtlasArticle(
      verbProps({
        kind: "verb",
        imperative: { однина: { "2": "" }, множина: {} },
        past: { "чол.": "", "жін.": "", "сер.": "", множина: "" },
      }),
    );

    expect(html).not.toContain("Наказовий");
    expect(html).not.toContain("Минулий");
  });

  test("keeps an unstructured empty-label verb on the fallback path", () => {
    const html = renderWordAtlasArticle(
      verbProps(undefined, [{ form: "читати", label: "" }], "читати"),
    );

    expect(html).toContain("читати");
    expect(html).not.toContain("Наказовий");
    expect(html).not.toContain("Минулий");
  });
});

describe("Atlas lexical backlinks (#7610)", () => {
  type FixtureEntry = Parameters<typeof articleProps>[0];
  type CatalogEntry = AtlasLinkCatalog["entries"][number];

  function fixtureEntry(lemma: string, overrides: Record<string, unknown> = {}): FixtureEntry {
    return {
      lemma,
      url_slug: lemma,
      gloss: null,
      entry_type: "lemma",
      pos: "noun",
      ipa: null,
      primary_source: "fixture",
      course_usage: [],
      ...overrides,
    } as FixtureEntry;
  }

  function catalogEntry(
    lemma: string,
    overrides: Partial<CatalogEntry> = {},
  ): CatalogEntry {
    return { lemma, slug: lemma, entry_type: "lemma", ...overrides };
  }

  test("links canonical synonym, antonym, alias, and paronym targets while failing closed", () => {
    const catalog: AtlasLinkCatalog = {
      entries: [
        catalogEntry("читати", { pos: "infinitive" }),
        catalogEntry("ректи", { pos: "infinitive" }),
        catalogEntry("протилежний"),
        catalogEntry("двозначний", { slug: "двозначний-1", pos: "noun" }),
        catalogEntry("двозначний", { slug: "двозначний-2", pos: "verb" }),
        catalogEntry("змішаний", { pos: "іменник або дієслово" }),
      ],
      aliases: [{ alias: "говорити", target_slug: "ректи" }],
    };
    const entry = fixtureEntry("читати", {
      pos: "verb",
      sections: {
        synonyms: { items: ["ректи (заст.)", "говорити", "відсутній", "двозначний", "змішаний"], source: "fixture" },
        antonyms: { items: ["протилежний"], source: "fixture" },
        paronyms: { items: [{ word: "ректи (заст.)", distinction: "інше значення" }], source: "fixture" },
      },
    });
    const html = renderWordAtlasArticle({
      ...articleProps(entry),
      atlasLinkCatalog: catalog,
    });

    expect(html).toContain('href="/lexicon/ректи"');
    expect(html).toContain('>ректи (заст.)</a>');
    expect(html).toContain('>говорити</a>');
    expect(html).toContain('href="/lexicon/протилежний"');
    expect(html).toContain("Не плутати з");
    expect(html).not.toContain('href="/lexicon/відсутній"');
    expect(html).not.toContain('href="/lexicon/двозначний-1"');
    expect(html).not.toContain('href="/lexicon/змішаний"');
    expect(html).not.toContain('href="/lexicon/читати"');
  });

  test("uses a verified relation target even when the in-memory catalog omits its article", () => {
    const entry = fixtureEntry("джерело", {
      sections: { synonyms: { items: ["ректи (заст.)"], source: "fixture" } },
    });
    const props = articleProps(entry);
    const record = {
      ...props.record,
      relations: [
        {
          related_slug: "ректи",
          entry_type: null,
          relation: "synonym",
          component_role: null,
          provenance: "verified",
        },
      ],
    };
    const html = renderWordAtlasArticle({
      ...props,
      record,
      atlasLinkCatalog: { entries: [catalogEntry("джерело")] },
    });

    expect(html).toContain('href="/lexicon/ректи"');
    expect(html).toContain('>ректи (заст.)</a>');
  });

  test("links passive participle parents and lists only passive participles on the verb", () => {
    const passiveParadigm = {
      kind: "participle" as const,
      voice: "passive" as const,
      aspect: "imperfective" as const,
      verb: "читати",
    };
    const activeParadigm = {
      kind: "participle" as const,
      voice: "active" as const,
      aspect: "imperfective" as const,
      verb: "читати",
    };
    const morphology = (paradigm: typeof passiveParadigm | typeof activeParadigm) => ({
      pos: "прикметник",
      form_count: 1,
      forms: [{ form: "форма", label: "називний" }],
      source: "VESUM",
      paradigm,
    });
    const catalog: AtlasLinkCatalog = {
      entries: [
        catalogEntry("читати", { pos: "infinitive" }),
        catalogEntry("читаний", { pos: "adjective", enrichment: { morphology: morphology(passiveParadigm) } }),
        catalogEntry("активний", { pos: "adjective", enrichment: { morphology: morphology(activeParadigm) } }),
        catalogEntry("читаючи", { pos: "adverb", gloss: "Дієприсл. доконаного виду до читати." }),
      ],
    };

    const participleHtml = renderWordAtlasArticle({
      ...articleProps(fixtureEntry("читаний", {
        pos: "adjective",
        enrichment: { morphology: morphology(passiveParadigm) },
      })),
      atlasLinkCatalog: catalog,
    });
    const verbHtml = renderWordAtlasArticle({
      ...articleProps(fixtureEntry("читати", { pos: "verb" })),
      atlasLinkCatalog: catalog,
    });

    expect(participleHtml).toContain('href="/lexicon/читати"');
    expect(verbHtml).toContain("<h2>Дієприкметники</h2>");
    expect(verbHtml).toContain('href="/lexicon/читаний"');
    expect(verbHtml).toContain("дієприкметник");
    expect(verbHtml).not.toContain('href="/lexicon/активний"');
    expect(verbHtml).not.toContain('href="/lexicon/читаючи"');
  });

  test("derives passive relationships from search-index glosses without treating gerund glosses as parent evidence", () => {
    const catalog = buildAtlasLinkCatalogFromSearchRows([
      { l: "читати", s: "читати", g: "to read", t: "lemma" },
      { l: "читаний", s: "читаний", g: "Дієпр. пас. мин. і теп. ч. до чита́ти.", t: "lemma" },
      { l: "читаючи", s: "читаючи", g: "Дієприсл. недоконаного виду до читати.", t: "lemma" },
    ]);
    const view = buildWordAtlasArticleView(
      articleProps(fixtureEntry("читати", { pos: "verb" })).record,
      "test",
      "test",
      catalog,
    );

    expect(view.participleLinks).toEqual([{ lemma: "читаний", slug: "читаний" }]);
    expect(view.gerundLinks).toEqual([]);
  });

  test("lists producer-verified gerunds on their verb page", () => {
    const catalog = buildAtlasLinkCatalogFromSearchRows([
      { l: "читати", s: "читати", g: "to read", t: "lemma" },
      {
        l: "читаючи",
        s: "читаючи",
        g: "while reading",
        t: "lemma",
        p: "чита́ти",
      },
    ]);
    const props = articleProps(fixtureEntry("читати", { pos: "verb" }));
    const view = buildWordAtlasArticleView(props.record, "test", "test", catalog);
    const html = renderWordAtlasArticle({ ...props, atlasLinkCatalog: catalog });

    expect(view.gerundLinks).toEqual([{ lemma: "читаючи", slug: "читаючи" }]);
    expect(html).toContain("<h2>Дієприслівники</h2>");
    expect(html).toContain('href="/lexicon/читаючи"');
    expect(html).toContain("дієприслівник");
  });

  test("fails closed for parentless, unresolved, and ambiguous gerund parents", () => {
    const catalog = buildAtlasLinkCatalogFromSearchRows([
      { l: "читати", s: "читати", g: "to read", t: "lemma" },
      { l: "читаючи", s: "читаючи", g: "while reading", t: "lemma", p: "читати" },
      { l: "зробивши", s: "зробивши", g: "having done", t: "lemma", p: "відсутній" },
      {
        l: "сидячи",
        s: "сидячи",
        g: "Дієприсл. недоконаного виду до сидіти.",
        t: "lemma",
      },
    ]);
    const props = articleProps(fixtureEntry("читати", { pos: "verb" }));
    const html = renderWordAtlasArticle({ ...props, atlasLinkCatalog: catalog });

    expect(html).toContain('href="/lexicon/читаючи"');
    expect(html).not.toContain('href="/lexicon/зробивши"');
    expect(html).not.toContain('href="/lexicon/сидячи"');

    const ambiguousCatalog = buildAtlasLinkCatalogFromSearchRows([
      { l: "читати", s: "читати-1", g: "to read", t: "lemma" },
      { l: "читати", s: "читати-2", g: "to read", t: "lemma" },
      { l: "читаючи", s: "читаючи", g: "while reading", t: "lemma", p: "читати" },
    ]);
    const ambiguousProps = articleProps(
      fixtureEntry("читати", { url_slug: "читати-1", pos: "verb" }),
    );
    const ambiguousView = buildWordAtlasArticleView(
      ambiguousProps.record,
      "test",
      "test",
      ambiguousCatalog,
    );

    expect(ambiguousView.gerundLinks).toEqual([]);
  });
});

describe("verb future, conditional, хай, impersonal, and aspect columns (#7608)", () => {
  function testVerbProps(args: {
    lemma?: string;
    url_slug?: string;
    paradigm?: VerbParadigm;
    verb_pedagogy?: Enrichment["verb_pedagogy"];
  }) {
    const { lemma = "читати", url_slug = lemma, paradigm, verb_pedagogy } = args;
    return articleProps({
      lemma,
      url_slug,
      gloss: "to read",
      entry_type: "lemma",
      pos: "verb",
      ipa: null,
      primary_source: "course",
      course_usage: [],
      enrichment: {
        verb_pedagogy,
        morphology: {
          pos: "verb",
          form_count: 1,
          forms: [{ form: lemma, label: "інфінітив" }],
          source: "VESUM",
          paradigm,
        },
      },
    });
  }

  function tableRows(html: string, caption: string): string[][] {
    const document = new DOMParser().parseFromString(html, "text/html");
    const table = Array.from(document.querySelectorAll("table")).find(
      (t) => t.querySelector("caption")?.textContent === caption,
    );
    if (!table) return [];
    return Array.from(table.querySelectorAll("tbody tr")).map((row) =>
      Array.from(row.querySelectorAll("td")).map((cell) => cell.textContent ?? ""),
    );
  }

  function tableHeaders(html: string, caption: string): string[] {
    const document = new DOMParser().parseFromString(html, "text/html");
    const table = Array.from(document.querySelectorAll("table")).find(
      (t) => t.querySelector("caption")?.textContent === caption,
    );
    if (!table) return [];
    return Array.from(table.querySelectorAll("thead th")).map((cell) => cell.textContent ?? "");
  }

  describe("formatConditionalForm", () => {
    test("appends би after consonants and б after vowels", () => {
      expect(formatConditionalForm("читав")).toBe("читав би");
      expect(formatConditionalForm("був")).toBe("був би");
      expect(formatConditionalForm("ніс")).toBe("ніс би");

      expect(formatConditionalForm("читала")).toBe("читала б");
      expect(formatConditionalForm("було")).toBe("було б");
      expect(formatConditionalForm("були")).toBe("були б");
    });

    test("handles combining stress marks properly", () => {
      expect(formatConditionalForm("чита́в")).toBe("чита́в би");
      expect(formatConditionalForm("чита́ла")).toBe("чита́ла б");
    });

    test("handles multiple variants separated by slash", () => {
      expect(formatConditionalForm("читав / ніс")).toBe("читав би / ніс би");
    });

    test("handles empty/nullish input", () => {
      expect(formatConditionalForm("")).toBe("");
      expect(formatConditionalForm(undefined)).toBe("");
      expect(formatConditionalForm(null)).toBe("");
    });
  });

  describe("formatKhayImperative", () => {
    test("prefixes (не)хай to 3rd person forms", () => {
      expect(formatKhayImperative("читає")).toBe("(не)хай читає");
      expect(formatKhayImperative("читають")).toBe("(не)хай читають");
    });

    test("handles multiple variants separated by slash", () => {
      expect(formatKhayImperative("читає / чита")).toBe("(не)хай читає / (не)хай чита");
    });

    test("handles empty/nullish input", () => {
      expect(formatKhayImperative("")).toBe("");
      expect(formatKhayImperative(undefined)).toBe("");
      expect(formatKhayImperative(null)).toBe("");
    });
  });

  describe("buildFutureTenseNumbers", () => {
    test("combines analytic and synthetic future for imperfective verbs", () => {
      const result = buildFutureTenseNumbers({
        infinitive: "читати",
        futureNumbers: {
          однина: { "1": "читатиму", "2": "читатимеш", "3": "читатиме" },
          множина: { "1": "читатимемо", "2": "читатимете", "3": "читатимуть" },
        },
        aspect: "imperfective",
      });

      expect(result).toEqual({
        однина: {
          "1": "буду читати / читатиму",
          "2": "будеш читати / читатимеш",
          "3": "буде читати / читатиме",
        },
        множина: {
          "1": "будемо читати / читатимемо",
          "2": "будете читати / читатимете",
          "3": "будуть читати / читатимуть",
        },
      });
    });

    test("does not generate analytic future for perfective verbs", () => {
      const result = buildFutureTenseNumbers({
        infinitive: "прочитати",
        futureNumbers: {
          однина: { "1": "прочитаю", "2": "прочитаєш", "3": "прочитає" },
          множина: { "1": "прочитаємо", "2": "прочитаєте", "3": "прочитають" },
        },
        aspect: "perfective",
      });

      expect(result).toEqual({
        однина: {
          "1": "прочитаю",
          "2": "прочитаєш",
          "3": "прочитає",
        },
        множина: {
          "1": "прочитаємо",
          "2": "прочитаєте",
          "3": "прочитають",
        },
      });
    });

    test("does not generate буду бути for бути", () => {
      const result = buildFutureTenseNumbers({
        infinitive: "бути",
        futureNumbers: {
          однина: { "1": "буду", "2": "будеш", "3": "буде" },
          множина: { "1": "будемо", "2": "будете", "3": "будуть" },
        },
        aspect: "imperfective",
      });

      expect(result?.однина["1"]).toBe("буду");
      expect(result?.однина["1"]).not.toContain("буду бути");
    });

    test("returns null when empty", () => {
      const result = buildFutureTenseNumbers({
        infinitive: undefined,
        futureNumbers: null,
      });
      expect(result).toBeNull();
    });
  });

  describe("HTML layout integration", () => {
    test("impersonal present: renders Безособова форма when present", () => {
      const html = renderWordAtlasArticle(
        testVerbProps({
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            impersonal: "читано",
          },
        }),
      );

      expect(html).toContain("Безособова форма:");
      expect(html).toContain("читано");
    });

    test("empty omitted: omits blocks when forms are absent", () => {
      const html = renderWordAtlasArticle(
        testVerbProps({
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            // impersonal absent
            // past absent
            // imperative absent
            // future absent
          },
        }),
      );

      expect(html).not.toContain("Безособова форма");
      expect(html).not.toContain("майбутній");
      expect(html).not.toContain("Наказовий");
      expect(html).not.toContain("Минулий");
      expect(html).not.toContain("Умовний");
    });

    test("conditional concatenation: renders Умовний table with past + би/б", () => {
      const html = renderWordAtlasArticle(
        testVerbProps({
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            past: { "чол.": "читав", "жін.": "читала", "сер.": "читало", множина: "читали" },
          },
        }),
      );

      expect(html).toContain("<caption>Умовний</caption>");
      expect(tableRows(html, "Умовний")).toEqual([
        ["чол.", "читав би"],
        ["жін.", "читала б"],
        ["сер.", "читало б"],
        ["множина", "читали б"],
      ]);
    });

    test("хай omitted without 3sg: renders (не)хай with 3sg and omits without 3sg", () => {
      // With 3sg:
      const with3sg = renderWordAtlasArticle(
        testVerbProps({
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            tenses: {
              теперішній: {
                однина: { "1": "читаю", "2": "читаєш", "3": "читає" },
                множина: { "1": "читаємо", "2": "читаєте", "3": "читають" },
              },
            },
            imperative: { однина: { "2": "читай" }, множина: { "1": "читаймо", "2": "читайте" } },
          },
        }),
      );

      expect(tableRows(with3sg, "Наказовий")).toEqual([
        ["2 особа", "читай", ""],
        ["1 особа (мн.)", "", "читаймо"],
        ["2 особа (мн.)", "", "читайте"],
        ["3 особа", "(не)хай читає", "(не)хай читають"],
      ]);

      // Without 3sg (only 1st person present):
      const without3sg = renderWordAtlasArticle(
        testVerbProps({
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            tenses: {
              теперішній: {
                однина: { "1": "читаю" },
                множина: { "1": "читаємо" },
              },
            },
            imperative: { однина: { "2": "читай" }, множина: { "1": "читаймо", "2": "читайте" } },
          },
        }),
      );

      expect(tableRows(without3sg, "Наказовий")).toEqual([
        ["2 особа", "читай", ""],
        ["1 особа (мн.)", "", "читаймо"],
        ["2 особа (мн.)", "", "читайте"],
      ]);
      expect(without3sg).not.toContain("(не)хай");
    });

    test("no partner → one column: renders single Форма column when partner is missing or unresolved", () => {
      const html = renderWordAtlasArticle(
        testVerbProps({
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            past: { "чол.": "читав", "жін.": "читала", "сер.": "читало", множина: "читали" },
          },
        }),
      );

      expect(tableHeaders(html, "Минулий")).toEqual(["Рід / число", "Форма"]);
      expect(tableHeaders(html, "Умовний")).toEqual(["Рід / число", "Форма"]);
      expect(tableRows(html, "Минулий")).toEqual([
        ["чол.", "читав"],
        ["жін.", "читала"],
        ["сер.", "читало"],
        ["множина", "читали"],
      ]);
    });

    test("resolved partner slug with production search catalog (no partner paradigm) → single-column headers, not empty two-column headers", () => {
      const catalog = buildAtlasLinkCatalogFromSearchRows([
        { l: "читати", s: "читати", g: "to read", t: "lemma" },
        { l: "прочитати", s: "прочитати", g: "to have read", t: "lemma" },
      ]);

      const html = renderWordAtlasArticle({
        ...testVerbProps({
          lemma: "читати",
          url_slug: "читати",
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            past: { "чол.": "читав", "жін.": "читала", "сер.": "читало", множина: "читали" },
          },
          verb_pedagogy: {
            aspect: "imperfective",
            aspect_partner: {
              lemma: "прочитати",
              url_slug: "прочитати",
              source: "VESUM",
            },
          },
        }),
        atlasLinkCatalog: catalog,
      });

      expect(tableHeaders(html, "Минулий")).toEqual(["Рід / число", "Форма"]);
      expect(tableHeaders(html, "Умовний")).toEqual(["Рід / число", "Форма"]);
      expect(tableRows(html, "Минулий")).toEqual([
        ["чол.", "читав"],
        ["жін.", "читала"],
        ["сер.", "читало"],
        ["множина", "читали"],
      ]);
      expect(html).not.toContain("Недоконаний вид");
      expect(html).not.toContain("Доконаний вид");
    });

    test("resolved partner paradigm supplied via real data path → two aspect columns: renders Недоконаний вид and Доконаний вид columns", () => {
      const catalog = buildAtlasLinkCatalogFromSearchRows([
        { l: "читати", s: "читати", g: "to read", t: "lemma" },
        { l: "прочитати", s: "прочитати", g: "to have read", t: "lemma" },
      ]);
      const partnerParadigm: VerbParadigm = {
        kind: "verb",
        infinitive: "прочитати",
        past: {
          "чол.": "прочитав",
          "жін.": "прочитала",
          "сер.": "прочитало",
          множина: "прочитали",
        },
      };

      const html = renderWordAtlasArticle({
        ...testVerbProps({
          lemma: "читати",
          url_slug: "читати",
          paradigm: {
            kind: "verb",
            infinitive: "читати",
            past: { "чол.": "читав", "жін.": "читала", "сер.": "читало", множина: "читали" },
          },
          verb_pedagogy: {
            aspect: "imperfective",
            aspect_partner: {
              lemma: "прочитати",
              url_slug: "прочитати",
              source: "VESUM",
            },
          },
        }),
        atlasLinkCatalog: catalog,
        partnerParadigm,
      });

      expect(tableHeaders(html, "Минулий")).toEqual([
        "Рід / число",
        "Недоконаний вид",
        "Доконаний вид",
      ]);
      expect(tableRows(html, "Минулий")).toEqual([
        ["чол.", "читав", "прочитав"],
        ["жін.", "читала", "прочитала"],
        ["сер.", "читало", "прочитало"],
        ["множина", "читали", "прочитали"],
      ]);

      expect(tableHeaders(html, "Умовний")).toEqual([
        "Рід / число",
        "Недоконаний вид",
        "Доконаний вид",
      ]);
      expect(tableRows(html, "Умовний")).toEqual([
        ["чол.", "читав би", "прочитав би"],
        ["жін.", "читала б", "прочитала б"],
        ["сер.", "читало б", "прочитало б"],
        ["множина", "читали б", "прочитали б"],
      ]);
    });

    test("resolved partner supplied via record.partnerRecord → two aspect columns render", () => {
      const catalog = buildAtlasLinkCatalogFromSearchRows([
        { l: "читати", s: "читати", g: "to read", t: "lemma" },
        { l: "прочитати", s: "прочитати", g: "to have read", t: "lemma" },
      ]);
      const baseProps = testVerbProps({
        lemma: "читати",
        url_slug: "читати",
        paradigm: {
          kind: "verb",
          infinitive: "читати",
          past: { "чол.": "читав", "жін.": "читала", "сер.": "читало", множина: "читали" },
        },
        verb_pedagogy: {
          aspect: "imperfective",
          aspect_partner: {
            lemma: "прочитати",
            url_slug: "прочитати",
            source: "VESUM",
          },
        },
      });
      baseProps.record.partnerRecord = {
        slug: "прочитати",
        kind: "article",
        entry: {
          lemma: "прочитати",
          url_slug: "прочитати",
          gloss: "to have read",
          enrichment: {
            morphology: {
              paradigm: {
                kind: "verb",
                infinitive: "прочитати",
                past: {
                  "чол.": "прочитав",
                  "жін.": "прочитала",
                  "сер.": "прочитало",
                  множина: "прочитали",
                },
              },
            },
          },
        },
        aliases: [],
        relations: [],
        provenance: [],
        renderContext: { componentLinks: [], practiceLevels: [] },
      };

      const html = renderWordAtlasArticle({
        ...baseProps,
        atlasLinkCatalog: catalog,
      });

      expect(tableHeaders(html, "Минулий")).toEqual([
        "Рід / число",
        "Недоконаний вид",
        "Доконаний вид",
      ]);
      expect(tableRows(html, "Минулий")).toEqual([
        ["чол.", "читав", "прочитав"],
        ["жін.", "читала", "прочитала"],
        ["сер.", "читало", "прочитало"],
        ["множина", "читали", "прочитали"],
      ]);
    });

    test("buildWordAtlasArticleView accepts partnerCandidate as argument and extracts partnerParadigm", () => {
      const catalog = buildAtlasLinkCatalogFromSearchRows([
        { l: "читати", s: "читати", g: "to read", t: "lemma" },
        { l: "прочитати", s: "прочитати", g: "to have read", t: "lemma" },
      ]);
      const baseProps = testVerbProps({
        lemma: "читати",
        url_slug: "читати",
        paradigm: {
          kind: "verb",
          infinitive: "читати",
          past: { "чол.": "читав", "жін.": "читала", "сер.": "читало", множина: "читали" },
        },
        verb_pedagogy: {
          aspect: "imperfective",
          aspect_partner: {
            lemma: "прочитати",
            url_slug: "прочитати",
            source: "VESUM",
          },
        },
      });
      const partnerParadigm: VerbParadigm = {
        kind: "verb",
        infinitive: "прочитати",
        past: {
          "чол.": "прочитав",
          "жін.": "прочитала",
          "сер.": "прочитало",
          множина: "прочитали",
        },
      };

      const viewWithout = buildWordAtlasArticleView(baseProps.record, "test", "test", catalog);
      expect(viewWithout.hasAspectPartner).toBe(false);
      expect(viewWithout.partnerParadigm).toBeNull();

      const viewWith = buildWordAtlasArticleView(
        baseProps.record,
        "test",
        "test",
        catalog,
        partnerParadigm,
      );
      expect(viewWith.hasAspectPartner).toBe(true);
      expect(viewWith.partnerParadigm).toEqual(partnerParadigm);
    });
  });

  describe("Soviet Colonization Context & Decolonized Dictionary Rendering (#8039)", () => {
    test("shouldRenderDefinitionCard filters out Soviet-era SUM-11 cards and preserves modern cards", () => {
      const sum11Card = {
        id: "sum11-123",
        source: "СУМ-11",
        definitions: ["Радянське тлумачення"],
      };
      const sum11PillCard = {
        id: "entry-1",
        source: "Словник",
        source_pill: "СУМ-11",
        definitions: ["Інше радянське тлумачення"],
      };
      const vtsCard = {
        id: "vts-456",
        source: "ВТС",
        definitions: ["Сучасне академічне тлумачення"],
      };
      const sum20Card = {
        id: "sum20-789",
        source: "СУМ-20",
        definitions: ["Сучасне офіційне тлумачення УМІФ"],
      };

      expect(isSum11DefinitionCard(sum11Card)).toBe(true);
      expect(isSum11DefinitionCard(sum11PillCard)).toBe(true);
      expect(isSum11DefinitionCard(vtsCard)).toBe(false);
      expect(isSum11DefinitionCard(sum20Card)).toBe(false);

      expect(shouldRenderDefinitionCard(sum11Card)).toBe(false);
      expect(shouldRenderDefinitionCard(sum11PillCard)).toBe(false);
      expect(shouldRenderDefinitionCard(vtsCard)).toBe(true);
      expect(shouldRenderDefinitionCard(sum20Card)).toBe(true);

      expect(isModernDefinitionCard(sum20Card)).toBe(true);
      expect(isModernDefinitionCard(vtsCard)).toBe(true);
      expect(isModernDefinitionCard(sum11Card)).toBe(false);
      expect(isModernDefinitionCard({ id: "grinchenko-1", source: "Грінченко (1907)", definitions: ["давнє значення"] })).toBe(false);
    });

    test("withholds the historical-only entry from the page and its view data", () => {
      const historicalOnlyProps = articleProps({
        lemma: "ланець-історичне",
        url_slug: "ланець-історичне",
        gloss: "",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        soviet_colonization_context: {
          source: "СУМ-11 (1970–1980)",
          definition: "ЛАНЕ́ЦЬ, нця́, ч., заст. Ланцюг.",
          sovietization_risk: 0,
          keywords: [],
          historical_note:
            "Зафіксовано в радянський окупаційний період (СУМ-11, 1970–1980). Подано для історичного аналізу.",
        },
      });

      const html = renderWordAtlasArticle(historicalOnlyProps);
      expect(html).not.toContain("soviet-colonization-box");
      expect(html).not.toContain("СУМ-11");
      expect(JSON.stringify(buildWordAtlasArticleView(historicalOnlyProps.record, "test", "test")))
        .not.toContain("ЛАНЕ́ЦЬ, нця́, ч., заст. Ланцюг.");
    });

    test("routes raw SUM-11 definition cards to soviet_colonization_context and preserves modern meaning", () => {
      const props = articleProps({
        lemma: "похідний-тест",
        url_slug: "похідний-тест",
        gloss: "marching or derived",
        entry_type: "lemma",
        pos: "adjective",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          meaning: {
            definitions: ["Сучасне наукове значення терміна."],
            source: "СУМ-20",
          },
          definition_cards: [
            {
              id: "sum11-flagged-1",
              source: "СУМ-11 (1970–1980)",
              definitions: ["Neutral sentence. SYNTHETIC excerpt: ленінський контекст."],
              excerpt: "SYNTHETIC excerpt: ленінський контекст.",
              distortion_note: "SYNTHETIC explanation of the ideological substitution.",
              sovietization_risk: 2,
              sovietization_keywords: ["ленін"],
            },
          ],
        },
      });

      const html = renderWordAtlasArticle(props);
      // Modern meaning is rendered
      expect(html).toContain("Сучасне наукове значення терміна.");
      expect(html).toContain("СУМ-20");
      expect(html).toContain("словникове тлумачення");
      // SUM-11 card is NOT rendered as regular card with "перевірено: чисто"
      expect(html).not.toContain("перевірено: чисто");
      // Routed into historical context box
      expect(html).toContain("soviet-colonization-box");
      expect(html).toContain("Як радянський словник викривив значення слова");
      expect(html).toContain("SYNTHETIC excerpt: ленінський контекст.");
      expect(html).not.toContain("Neutral sentence.");
      expect(html.indexOf("Сучасне наукове значення терміна.")).toBeLessThan(html.indexOf("soviet-colonization-box"));
    });

    test("renders Tsarist Russian imperial oppression note for Grinchenko cards", () => {
      const props = articleProps({
        lemma: "платина-тест",
        url_slug: "платина-тест",
        gloss: "traditional kerchief",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          definition_cards: [
            {
              id: "grinchenko-1",
              source: "Словарь української мови (Грінченко, 1907–1909)",
              definitions: ["Платина, -ни, ж. Платок."],
            },
          ],
        },
      });

      const html = renderWordAtlasArticle(props);
      expect(html).toContain("grinchenko-oppression-note");
      expect(html).toContain("Доба царських заборон (Валуєвський циркуляр 1863, Емський указ 1876)");
      expect(html).toContain("фіксація живої народної мови");
    });

    test("preserves modern meaning beside historical Grinchenko cards without duplicate cards", () => {
      const props = articleProps({
        lemma: "опій-тест",
        url_slug: "опій-тест",
        gloss: "equine hoof inflammation",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        enrichment: {
          meaning: {
            definitions: ["Ревматичне запалення копит у коня."],
            source: "СУМ-20",
          },
          definition_cards: [
            {
              id: "grinchenko-1",
              source: "Словарь української мови (Грінченко, 1907–1909)",
              definitions: ["Опій, -пою, м. Боль в копытах лошади."],
            },
          ],
        },
      });

      const html = renderWordAtlasArticle(props);
      // Both Grinchenko and modern SUM-20 meaning are rendered
      expect(html).toContain("Боль в копытах лошади.");
      expect(html).toContain("grinchenko-oppression-note");
      expect(html).toContain("Ревматичне запалення копит у коня.");
      expect(html).toContain("СУМ-20");
    });

    test("does not recreate Soviet context when soviet_colonization_context is explicitly null", () => {
      const props = articleProps({
        lemma: "ланець-ланцюг",
        url_slug: "ланець-ланцюг",
        gloss: "archaic chain",
        entry_type: "lemma",
        pos: "noun",
        ipa: null,
        primary_source: "course",
        course_usage: [],
        soviet_colonization_context: null,
        enrichment: {
          meaning: {
            definitions: ["Ланцюг."],
            source: "СУМ-20",
          },
          definition_cards: [
            {
              id: "sum11-1",
              source: "СУМ-11 (1970–1980)",
              definitions: ["Стаття з іншого омографа"],
            },
          ],
        },
      });

      const view = buildWordAtlasArticleView(props.record, "test", "test");
      expect(view.entry.soviet_colonization_context).toBeUndefined();

      const html = renderWordAtlasArticle(props);
      expect(html).not.toContain("soviet-colonization-box");
      expect(html).not.toContain("СУМ-11");
      expect(html).not.toContain("Стаття з іншого омографа");
      expect(html).toContain("Ланцюг.");
    });
  });
});

// #9603: entry pages keep source scope — phrase/sense/reverse guidance never
// becomes a whole-headword Russianism/calque/register badge.
describe("usage-label scope on entry pages (#9603)", () => {
  function styleNotesHtml(html: string): string {
    return html.match(/<h2>Стилістичні нотатки<\/h2>[\s\S]*?<\/section>/u)?.[0] ?? "";
  }

  function heritageEntry(lemma: string, heritage_status: Record<string, unknown>, extra: Record<string, unknown> = {}) {
    return articleProps({
      lemma,
      url_slug: lemma,
      gloss: "gloss",
      entry_type: "lemma",
      pos: "noun",
      ipa: null,
      primary_source: "course",
      course_usage: [],
      heritage_status,
      ...extra,
    } as never);
  }

  test("reverse calque (бути) renders the record's direction and scope note, not a calque badge", () => {
    const props = heritageEntry("бути", {
      classification: "standard",
      attestations: [{ source: "VESUM", ref: "бути" }],
      is_russianism: false,
      russian_shadow: false,
      warning_severity: "calque_yellow",
      reverse_calques: [
        {
          calque: "являтися",
          kind: "sense_restricted",
          note: "calque only in copular use",
          source: ["avramenko-9", "zabolotnyi-9"],
          calque_sense: "to be / constitute",
        },
      ],
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.yellow).toBeUndefined();
    expect(view.statusBadges.map((badge) => badge.label)).not.toContain("Калькове застереження");
    expect(view.styleNotes).toContain(
      "Запис Атласу подає «бути» як заміну для «являтися» (лише в значенні: to be / constitute). Примітка запису: calque only in copular use. Застереження стосується «являтися», а не цього слова. Витягу з нормативного джерела, який установлював би цю заміну та її обсяг, запис не містить. Посилання запису: avramenko-9, zabolotnyi-9.",
    );
    const html = renderWordAtlasArticle(props);
    expect(html).not.toContain('data-severity="yellow"');
    expect(html).toContain("як заміну для «являтися»");
  });

  // D03: the stored sense split (law vs volcano) must survive on the replacement's page.
  test("reverse note for чинний keeps the law/volcano distinction and unknown normative support", () => {
    const props = heritageEntry("чинний", {
      classification: "standard",
      attestations: [{ source: "VESUM", ref: "чинний", detail: "lemma match (32 forms)" }],
      is_russianism: false,
      russian_shadow: false,
      warning_severity: "calque_yellow",
      reverse_calques: [
        {
          calque: "діючий",
          kind: "participle",
          note: "sense-split: діючий закон → чинний закон; діючий вулкан → активний вулкан (рос. действующий)",
          source: ["glazova-11", "avramenko-11", "avramenko-7", "zabolotnyi-7"],
        },
      ],
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    const notes = view.styleNotes.join(" ");
    expect(notes).toContain("діючий закон → чинний закон");
    expect(notes).toContain("діючий вулкан → активний вулкан");
    expect(notes).toContain("Витягу з нормативного джерела, який установлював би цю заміну та її обсяг, запис не містить.");
    expect(notes).not.toContain("рекомендований відповідник");
    expect(view.heritageBoxes.yellow).toBeUndefined();
    const html = renderWordAtlasArticle(props);
    expect(html).toContain("діючий вулкан → активний вулкан");
  });

  // b0 blocker 2: actual stored слідуючий shape; its avoid: gloss must not bypass the unresolved scope.
  const SLIDUIUCHYI_STATUS = {
    classification: "russianism",
    is_russianism: true,
    russian_shadow: true,
    warning_severity: "russianism_red",
    calque_warning: { standard_alternatives: ["наступний", "черговий", "дальший"] },
    curated_calque: {
      kind: "lexical",
      corrections: ["наступний"],
      note: "рос. следующий; use наступний for 'next'",
      source: ["voron-9", "zabolotnyi-5"],
      evidence: ["9-klas-ukrajinska-mova-voron-2017_s0232: следующий — тут: наступний"],
    },
  };
  const SLIDUIUCHYI_NOTE = "примітка Атласу: радять «наступний»; обсяг застереження не встановлено";

  test("an unresolved avoid: gloss (слідуючий) renders as a qualified Atlas note in the header and phrase gloss", () => {
    const props = heritageEntry("слідуючий", SLIDUIUCHYI_STATUS, {
      gloss: "avoid: наступний",
      primary_source: "surzhyk_to_avoid",
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.usageLabel.scope).toBe("unresolved");
    expect(view.glossDisplay).toEqual({ text: SLIDUIUCHYI_NOTE, note: true });
    expect(view.entry.gloss).toBe("avoid: наступний");
    const html = renderWordAtlasArticle(props);
    expect(html).toContain(`<div class="word-pos">іменник · ${SLIDUIUCHYI_NOTE}</div>`);
    expect(html).toContain(`<p>${SLIDUIUCHYI_NOTE}</p>`);
    expect(html).not.toContain("avoid:");
    expect(html).not.toContain("«примітка Атласу");
  });

  test("a form-of header with an editorial gloss is qualified the same way", () => {
    const props = heritageEntry("слідуючі", {}, {
      gloss: "avoid: наступні",
      form_of: { url_slug: "слідуючий", lemma: "слідуючий" },
    });
    const html = renderWordAtlasArticle(props);
    expect(html).toContain("Лексикон · Форма слова");
    expect(html).toContain("примітка Атласу: радять «наступні»; обсяг застереження не встановлено");
    expect(html).not.toContain("avoid:");
  });

  test("a lemma-bound Russianism keeps its avoid: gloss and warning (міроприємство); ordinary glosses are quoted", () => {
    const props = heritageEntry(
      "міроприємство",
      { classification: "russianism", is_russianism: true, curated_calque: { kind: "lexical", corrections: ["захід"] } },
      { gloss: "avoid: захід", primary_source: "surzhyk_to_avoid" },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.usageLabel).toMatchObject({ scope: "lemma", code: "rus" });
    expect(view.glossDisplay).toEqual({ text: "avoid: захід", note: false });
    const html = renderWordAtlasArticle(props);
    expect(html).toContain("іменник · «avoid: захід»");
    expect(html).toContain("⚠ Потребує українського відповідника");
    const plain = renderWordAtlasArticle(heritageEntry("стіл", { classification: "standard" }));
    expect(plain).toContain("іменник · «gloss»");
  });

  // 1429 control: actual stored переключити; its embedded norm clause has no lemma-scoped authority.
  const PEREKLIUCHYTY_STATUS = {
    classification: "russianism",
    attestations: [
      { source: "ua-gec", ref: "UA-GEC F/Calque", detail: "UA-GEC reviewed correction: перемкнути" },
      { source: "standard_alternative", ref: "перемкнути", detail: "Ukrainian standard alternative for переключити" },
    ],
    is_russianism: true,
    russian_shadow: true,
    vesum_attested: true,
    warning_severity: "russianism_red",
    calque_warning: { standard_alternatives: ["перемкнути", "перемикнути"] },
  };
  const PEREKLIUCHYTY_GLOSS = "to switch over (Russian calque; standard Ukrainian: перемкнути)";
  const PEREKLIUCHYTY_SHOWN =
    "to switch over (примітка Атласу: «Russian calque; standard Ukrainian: перемкнути»; обсяг застереження не встановлено)";

  test("an unresolved embedded norm clause (переключити) keeps the meaning and qualifies the clause everywhere", () => {
    const props = heritageEntry("переключити", PEREKLIUCHYTY_STATUS, {
      gloss: PEREKLIUCHYTY_GLOSS,
      enrichment: { translation: { en: [PEREKLIUCHYTY_GLOSS, "to switch"], source: "learner_english_gloss" } },
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.usageLabel).toMatchObject({ scope: "unresolved", code: null, authority: [] });
    expect(view.glossDisplay).toEqual({ text: PEREKLIUCHYTY_SHOWN, note: true });
    expect(view.entry.gloss).toBe(PEREKLIUCHYTY_GLOSS);
    const html = renderWordAtlasArticle(props);
    expect(html).toContain(`<div class="word-pos">іменник · ${PEREKLIUCHYTY_SHOWN}</div>`);
    expect(html).toContain(`<p>${PEREKLIUCHYTY_SHOWN}</p>`);
    const doc = new DOMParser().parseFromString(html, "text/html");
    expect(Array.from(doc.querySelectorAll(".en-term q")).map((q) => q.textContent)).toEqual(["to switch over ", "to switch"]);
    expect(doc.querySelector(".en-term .atlas-muted")?.textContent).toBe("(примітка Атласу: «Russian calque; standard Ukrainian: перемкнути»; обсяг застереження не встановлено)");
    // #9603 F3: unresolved alternatives without source proof are Atlas suggestions, never a reference source's.
    expect(styleNotesHtml(html)).toContain(
      "<p>Атлас пропонує відповідники, не звірені з джерелом: перемкнути, перемикнути. Перевіреного витягу з джерела запис не містить, тому слово не позначено як русизм або кальку.</p>",
    );
    expect(html).not.toContain("Довідкові джерела");
    expect(html).not.toContain("Джерело не визначає");
    // The whole render, including quotations, must not re-expose the raw claim.
    expect(html).not.toContain("(Russian calque; standard Ukrainian: перемкнути)");
    expect(doc.body.textContent).not.toContain("(Russian calque");
    const form = renderWordAtlasArticle(
      heritageEntry("переключив", {}, { gloss: PEREKLIUCHYTY_GLOSS, form_of: { url_slug: "переключити", lemma: "переключити" } }),
    );
    expect(form).toContain(`іменник · ${PEREKLIUCHYTY_SHOWN}`);
    expect(form).not.toContain("(Russian calque");
  });

  // #9603 F2: actual DB-backed виглядати (sense scope, no admitted source proof).
  const VYHLIADATY_STATUS = {
    classification: "standard",
    attestations: [{ source: "VESUM", ref: "виглядати", detail: "lemma match (25 forms)" }],
    is_russianism: false,
    russian_shadow: false,
    vesum_attested: true,
    calque_warning: null,
    warning_severity: "calque_yellow",
    curated_calque: {
      kind: "sense_restricted",
      corrections: ["здаватися", "видаватися"],
      calque_sense: "to seem / appear that (рос. выглядит = 'it seems')",
      authentic_sense: "to look (well/ill); to peer out (гарно виглядати; виглядати у вікно)",
      note: "Грінченко/СУМ-20 attest 'look; peer out'; calque only when 'виглядає' replaces 'здається' (= it seems).",
      source: ["grinchenko", "sum-20", "grok-3098"],
      evidence: [],
      heritage_guard: "",
      noteUk: "Уживання \"виглядає, що...\" у значенні \"здається, що...\" є калькою (рос. выглядит, как...).",
    },
  };

  test("виглядати Style Notes qualify the stored note and offer alternatives as Atlas suggestions", () => {
    const props = heritageEntry("виглядати", VYHLIADATY_STATUS, { gloss: "to look, to appear" });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.usageLabel).toMatchObject({ scope: "sense", authority: [] });
    expect(view.styleNotes).toEqual([
      "Примітка Атласу, не підтверджена витягом із джерела: Грінченко/СУМ-20 attest 'look; peer out'; calque only when 'виглядає' replaces 'здається' (= it seems). Атлас пропонує відповідники, не звірені з джерелом: здаватися, видаватися.",
    ]);
    const notes = styleNotesHtml(renderWordAtlasArticle(props));
    expect(notes).toContain("<p>Примітка Атласу, не підтверджена витягом із джерела: Грінченко/СУМ-20 attest");
    expect(notes).not.toMatch(/<p>Грінченко|Нейтральні відповідники|радить/u);
  });

  test("a stored calque_warning.detail is Atlas commentary in Style Notes (no actual DB row carries one)", () => {
    const view = buildWordAtlasArticleView(
      heritageEntry("синтетичний", {
        classification: "standard",
        calque_warning: { detail: "калька з російської в усіх значеннях" },
      }).record,
      "test",
      "test",
    );
    expect(view.styleNotes).toEqual([
      "Примітка Атласу, не підтверджена витягом із джерела: калька з російської в усіх значеннях.",
    ]);
  });

  test("source proof with unresolved scope is attributed to its source, distinct from no proof (бажаючий)", () => {
    const props = heritageEntry("бажаючий", {
      classification: "calque",
      curated_calque: { kind: "participle", corrections: ["охочий"], note: "use охочий" },
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.usageLabel).toMatchObject({ scope: "unresolved", reason: "curated_kind_without_scope" });
    const proof = "Джерело (antonenko-davydovych-yak-my-hovorymo_p099, 11-klas-ukrajinska-mova-avramenko-2019_s0074) радить: охочий.";
    expect(view.styleNotes).toContain(`Примітка Атласу, не підтверджена витягом із джерела: use охочий. ${proof}`);
    expect(view.styleNotes).toContain(
      `${proof} Запис Атласу не встановлює, чи це стосується всього слова, окремого значення чи сполучення, тому слово не позначено як русизм або кальку.`,
    );
    // A sense caution with admitted proof offers only the checked chunk's endorsed form.
    const sense = buildWordAtlasArticleView(
      heritageEntry("являтися", {
        classification: "standard",
        curated_calque: { kind: "sense_restricted", corrections: ["бути", "є"], note: "copular use" },
      }).record,
      "test",
      "test",
    );
    expect(sense.styleNotes).toEqual([
      "Примітка Атласу, не підтверджена витягом із джерела: copular use. Джерело (9-klas-ukrajinska-mova-avramenko-2017_s0159) радить: бути.",
    ]);
  });

  // b0 blocker 1: both cited 7-klas 2024 books are absent from sources.db.
  test("sense-restricted calque (біля) keeps its scoped caution but never cites unverified books as a source", () => {
    const props = heritageEntry("біля", {
      classification: "standard",
      attestations: [{ source: "VESUM", ref: "біля" }],
      is_russianism: false,
      russian_shadow: false,
      warning_severity: "calque_yellow",
      curated_calque: {
        kind: "sense_restricted",
        corrections: ["близько"],
        calque_sense: "approximately / about before a quantity",
        note: "calque only before approximate quantities",
        source: ["grinchenko", "litvinova-7", "zabolotnyi-7", "ua-gec"],
      },
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.yellow?.title).toBe("Калькове застереження щодо окремого значення");
    expect(view.statusBadges.map((badge) => badge.label)).not.toContain("Калькове застереження");
    const html = renderWordAtlasArticle(props);
    expect(view.heritageBoxes.usageLabel.authority).toEqual([]);
    expect(html).toContain("а не слова загалом");
    expect(html).toContain("У цьому вжитку Атлас пропонує (без звірки з джерелом): близько.");
    expect(styleNotesHtml(html)).toContain(
      "<p>Примітка Атласу, не підтверджена витягом із джерела: calque only before approximate quantities. Атлас пропонує відповідники, не звірені з джерелом: близько.</p>",
    );
    expect(html).toContain("Перевіреного витягу з нормативного джерела запис не містить.");
    expect(html).toContain("Посилання запису Атласу, не звірені з джерелом: grinchenko, litvinova-7, zabolotnyi-7, ua-gec.");
    expect(html).not.toMatch(/Джерело:[^<]*(litvinova|zabolotnyi)/u);
  });

  test("a sense-restricted record without current proof names its references, not an authority (рахувати)", () => {
    const props = heritageEntry("рахувати", {
      classification: "standard",
      curated_calque: {
        kind: "sense_restricted",
        corrections: ["вважати"],
        calque_sense: "to be of the opinion",
        note: "calque only in 'я рахую, що…'",
        source: ["grinchenko", "grok-3098"],
      },
    });
    const html = renderWordAtlasArticle(props);
    expect(html).toContain("Перевіреного витягу з нормативного джерела запис не містить.");
    expect(html).toContain("Посилання запису Атласу, не звірені з джерелом: grinchenko, grok-3098.");
  });

  // Round 3: the actual stored records of the four repaired controls.
  test("являтися cites its verified s0159 correction; the stored s0162 locator is never shown", () => {
    const props = heritageEntry("являтися", {
      classification: "standard",
      attestations: [{ source: "VESUM", ref: "являтися" }],
      warning_severity: "calque_yellow",
      curated_calque: {
        kind: "sense_restricted",
        corrections: ["бути", "є"],
        calque_sense: "to be / constitute (рос. являться = 'to be')",
        note: "Грінченко attests являтися as 'show/appear'; calque only in copular use.",
        source: ["grinchenko", "avramenko-9", "zabolotnyi-9", "ua-gec"],
        evidence: ["9-klas-ukrajinska-mova-avramenko-2017_s0162: Неправильно: являтися переможцем; Правильно: бути переможцем"],
      },
    });
    const html = renderWordAtlasArticle(props);
    expect(html).toContain("Джерело: 9-klas-ukrajinska-mova-avramenko-2017_s0159.");
    expect(html).not.toContain("s0162");
    expect(buildWordAtlasArticleView(props.record, "test", "test").statusBadges.map((badge) => badge.label)).not.toContain(
      "Калькове застереження",
    );
  });

  // #9603 CF 89dec F1: actual classify_lemma("діючий") output through the model and the rendered article.
  test("діючий keeps чинний for закон and активний for вулкан, never pooled under the law sense", () => {
    const props = heritageEntry("діючий", {
      "classification": "unknown",
      "attestations": [],
      "is_russianism": false,
      "russian_shadow": true,
      "vesum_attested": false,
      "sovietization_risk": 0,
      "calque_warning": {
        "standard_alternatives": [
          "чинний",
          "активний"
        ],
        "kind": "sense_restricted",
        "note": "sense-split: діючий закон → чинний закон; діючий вулкан → активний вулкан (рос. действующий)",
        "calque_sense": "чинний квиток, закон або документ (рос. действующий)",
        "authentic_sense": "активний вулкан або дія, що відбувається",
        "citations": [
          "glazova-11",
          "avramenko-11",
          "avramenko-7",
          "zabolotnyi-7"
        ],
        "evidence": [
          "11-klas-ukrajinska-mova-glazova-2019_s0071: Сучасній українській мові активні дієприкметники теперішнього часу не властиві, тому їх заміщують: … синонімами: зворушливий (а не хвилюючий) спогад; чинний (а не діючий) закон",
          "7-klas-ukrmova-avramenko-2024_s0106: Замість активних дієприкметників уживаємо: … синоніми: хвилюючий — зворушливий, діючий — чинний (закон) або активний (вулкан)",
          "7-klas-ukrmova-zabolotnyi-2024_s0124: чинний закон / діючий закон"
        ]
      },
      "warning_severity": "calque_yellow"
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    const body = view.heritageBoxes.yellow?.body ?? "";
    expect(body).toContain("Залежно від контексту джерело радить: чинний (закон), активний (вулкан).");
    expect(body).not.toMatch(/активний(?! \(вулкан\))/u);
    expect(view.statusBadges.map((badge) => badge.label)).not.toContain("Калькове застереження");
    const html = renderWordAtlasArticle(props);
    expect(html).toContain("чинний (закон), активний (вулкан)");
    expect(html).not.toContain("радить: чинний, активний");
    expect(html).toContain("діючий вулкан → активний вулкан");
  });

  test("неділя keeps the duration caution and marks the stored universal note as Atlas commentary", () => {
    const noteUk =
      "В українській мові слово \"неділя\" означає лише сьомий день тижня (недільний день, неділя). Його вживання для позначення семиденного проміжку часу (тижня) є калькою з російської мови.";
    const props = heritageEntry("неділя", {
      classification: "standard",
      attestations: [{ source: "VESUM", ref: "неділя" }],
      warning_severity: "calque_yellow",
      curated_calque: {
        kind: "sense_restricted",
        corrections: ["тиждень"],
        calque_sense: "week / a seven-day period (рос. неделя)",
        authentic_sense: "Sunday (day of the week)",
        note: "Грінченко attests неділя as Sunday; calque only when it means a week-long period → тиждень.",
        source: ["glazova-10", "grinchenko"],
        evidence: ["10-klas-ukrmova-glazova-2018_s0075: Прем’єра ... через дві неділі ... Довідка. Тиждень"],
        noteUk,
      },
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.yellow?.body).toContain("Джерело: 10-klas-ukrmova-glazova-2018_s0075.");
    expect(view.heritageBoxes.yellow?.detail).toBe(`Примітка Атласу, не підтверджена витягом із джерела: ${noteUk}`);
    const html = renderWordAtlasArticle(props);
    expect(html).toContain("Примітка Атласу, не підтверджена витягом із джерела: В українській мові слово");
  });

  test("тіун keeps its ЕСУМ 5:580 historism with a parenthetical explanation", () => {
    const props = heritageEntry(
      "тіун",
      {
        classification: "historism",
        attestations: [
          {
            source: "esum",
            ref: "тіун:5:580",
            word: "тіун",
            detail: "тіун (іст.) (назва ряду службових осіб на Русі ХІ-- ХМІЇ ст. управитель княжим або панським господарством, суддя нижчої категорії тощо); «(наглядач Кузі»",
          },
        ],
        warning_severity: "treasured",
      },
      { gloss: "У Київській Русі … — господарський управитель князя, бояр..." },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.statusBadges).toContainEqual({ className: "archaic", label: "Історизм · ЕСУМ, т. 5, с. 580", title: "ЕСУМ, т. 5, с. 580" });
    expect(view.styleNotes.join(" ")).not.toContain("історизм");
    // Dropping an uncredited description must not drop an independently named witness.
    const record = props.record;
    const withoutDescription = (esum_referent: string) => buildWordAtlasArticleView({
      ...record, entry: {
        ...record.entry, gloss: null,
        heritage_status: { ...record.entry.heritage_status as object, esum_referent },
      },
    }, "test", "test");
    expect(withoutDescription("управитель").statusBadges).toEqual(view.statusBadges);
    expect(withoutDescription("unrelated").statusBadges).not.toEqual(view.statusBadges);
  });

  test("платівка: an unlabelled СУМ-20 card outweighs the ЕСУМ (заст.) marker, which stays a sourced note", () => {
    const props = heritageEntry(
      "платівка",
      {
        classification: "authentic-archaism",
        attestations: [{ source: "esum", ref: "платівка:4:431", word: "платівка", detail: "платівка (заст.) «пластинка»;-очевидно" }],
        warning_severity: "treasured",
      },
      {
        gloss: "Те саме, що пласти́нка 1-3.",
        enrichment: {
          definition_cards: [{ id: "sum20", source: "СУМ-20", definitions: ["ПЛАТІ́ВКА, и, ж. Те саме, що пласти́нка 1–3. Патефонна платівка."] }],
        },
      },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.statusBadges.map((badge) => badge.className)).not.toContain("archaic");
    expect(view.styleNotes).toContain(
      "ЕСУМ, т. 4, с. 431: платівка (заст.) «пластинка». Сучасна тлумачна стаття про це слово не має такої позначки в заголовку або подає кілька значень чи омонімів, тому позначку «архаїзм» не показано як ознаку всього слова.",
    );
  });

  test("stale stored вид gets the projected landscape-sense caution, never a red box or word badge", () => {
    const props = heritageEntry("вид", {
      classification: "russianism",
      attestations: [
        { source: "VESUM", ref: "вид" },
        { source: "standard_alternative", ref: "вигляд" },
      ],
      is_russianism: true,
      russian_shadow: true,
      calque_warning: { standard_alternatives: ["вигляд"] },
      warning_severity: "russianism_red",
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.red).toBeUndefined();
    expect(view.shouldShowEditorialWarning).toBe(false);
    expect(view.heritageBoxes.yellow?.scope).toBe("sense");
    expect(view.heritageBoxes.yellow?.alternatives).toEqual(["краєвид"]);
    expect(view.heritageBoxes.yellow?.body).toContain("antonenko-davydovych-yak-my-hovorymo_p018");
    expect(view.statusBadges.map((badge) => badge.label)).not.toContain("Калькове застереження");
    const html = renderWordAtlasArticle(props);
    expect(html).not.toContain('data-editorial-warn="russianism_red"');
    expect(html).toContain("а не слова загалом");
  });

  // D01: the actual stored слідуючий record; the avoid list and the stored note are not authority.
  test("avoid-listed слідуючий without headword-bound evidence keeps its guidance as qualified notes", () => {
    const props = heritageEntry(
      "слідуючий",
      {
        classification: "russianism",
        attestations: [{ source: "standard_alternative", ref: "наступний", detail: "Ukrainian standard alternative for слідуючий" }],
        is_russianism: true,
        russian_shadow: true,
        vesum_attested: false,
        calque_warning: { standard_alternatives: ["наступний", "черговий", "дальший"] },
        warning_severity: "russianism_red",
        curated_calque: {
          kind: "lexical",
          corrections: ["наступний"],
          note: "рос. следующий; use наступний for 'next'",
          source: ["voron-9", "zabolotnyi-5"],
          evidence: [
            "9-klas-ukrajinska-mova-voron-2017_s0232: следующий — тут: наступний; Як правильно перекласти ... следующий? ... наступний",
          ],
          noteUk: "У значенні \"наступний по черзі\" слід уживати \"наступний\" (наступний крок, наступний урок).",
        },
      },
      { primary_source: "surzhyk_to_avoid" },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.red).toBeUndefined();
    expect(view.heritageBoxes.usageLabel).toMatchObject({ scope: "unresolved", reason: "no_headword_bound_evidence" });
    expect(view.statusBadges.map((badge) => badge.className)).not.toContain("heritage-warn");
    const notes = view.styleNotes.join(" ");
    expect(notes).toContain("Слово внесено до переліку Атласу «суржик, якого слід уникати».");
    expect(notes).toContain(
      "Атлас пропонує відповідники, не звірені з джерелом: наступний, черговий, дальший. Перевіреного витягу з джерела запис не містить",
    );
    expect(notes).toContain("Примітка Атласу, не підтверджена витягом із джерела: рос. следующий; use наступний for 'next'.");
    expect(notes).not.toContain("Нейтральні відповідники");
    expect(notes).toContain(
      "Посилання запису Атласу, не звірене з джерелом (9-klas-ukrajinska-mova-voron-2017_s0232): следующий — тут: наступний",
    );
    expect(notes).not.toContain("Витяг із джерела");
    expect(notes).toContain("Примітка Атласу, не підтверджена витягом із джерела: У значенні");
    const html = renderWordAtlasArticle(props);
    expect(html).not.toContain('data-severity="red"');
    expect(html).not.toContain("ненормативну");
  });

  test("avoid-listed міроприємство keeps the red warning through its reviewed Antonenko judgment", () => {
    const props = heritageEntry(
      "міроприємство",
      {
        classification: "russianism",
        attestations: [],
        is_russianism: true,
        russian_shadow: true,
        curated_calque: {
          kind: "lexical",
          corrections: ["захід", "заходи"],
          note: "рос. мероприятие; use захід / заходи",
          source: ["antonenko-p044", "glazova-10"],
          // Actual stored excerpt: it names the etymon and the replacement only.
          evidence: ["Антоненко-Давидович: Відповідником до російських мера, мероприятие є захід, а в множині — заходи"],
        },
      },
      { primary_source: "surzhyk_to_avoid" },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.red?.body).toContain("antonenko-davydovych-yak-my-hovorymo_p031");
    expect(view.heritageBoxes.red?.body).toContain("Такого слова не було й нема в українській мові");
    expect(view.statusBadges.map((badge) => badge.className)).toContain("heritage-warn");
    expect(view.styleNotes.join(" ")).not.toContain("Слово внесено до переліку Атласу");
    expect(view.styleNotes.join(" ")).not.toContain("Посилання запису Атласу, не звірене");
    expect(renderWordAtlasArticle(props)).toContain('data-severity="red"');
  });

  test("historism on one СУМ-20 sense (диван) gets no register badge; headword label (возний) keeps it", () => {
    const dyvan = heritageEntry(
      "диван",
      {
        classification: "historism",
        attestations: [{ source: "esum", ref: "диван:2:63", word: "диван", detail: "диван «канапа; (іст.) рада»" }],
        warning_severity: "treasured",
      },
      {
        enrichment: {
          definition_cards: [{ id: "sum20", source: "СУМ-20", definitions: ["ДИВА́Н, у, ч. 1. іст. Рада. 2. Меблі."] }],
        },
      },
    );
    const dyvanView = buildWordAtlasArticleView(dyvan.record, "test", "test");
    expect(dyvanView.statusBadges.map((badge) => badge.label).join(" ")).not.toContain("Історизм");
    expect(dyvanView.styleNotes.join(" ")).toContain(
      "Атлас не пов'язав класифікацію «історизм» з позначкою джерела саме для цього слова й цього значення",
    );
    expect(renderWordAtlasArticle(dyvan)).not.toContain("Історизм ·");

    const voznyi = heritageEntry(
      "возний",
      { classification: "historism", attestations: [], warning_severity: "treasured" },
      {
        enrichment: {
          definition_cards: [{ id: "sum20", source: "СУМ-20", definitions: ["ВО́ЗНИЙ, ного, ч., іст. Судовий урядовець."] }],
        },
      },
    );
    const voznyiView = buildWordAtlasArticleView(voznyi.record, "test", "test");
    expect(voznyiView.statusBadges).toContainEqual({
      className: "archaic",
      label: "Історизм · СУМ-20",
      title: "СУМ-20",
    });
  });

  // D04: a card for another headword never authorises this article's label.
  test("a СУМ-20 card for another headword (ВОЗНИЙ on живий) gives no register badge", () => {
    const props = heritageEntry(
      "живий",
      { classification: "historism", attestations: [], warning_severity: "treasured" },
      {
        enrichment: {
          definition_cards: [{ id: "sum20", source: "СУМ-20", definitions: ["ВО́ЗНИЙ, ного, ч., іст. Судовий урядовець."] }],
        },
      },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.heritageBoxes.usageLabel.code).toBeNull();
    expect(view.statusBadges.map((badge) => badge.className)).not.toContain("archaic");
  });

  // D02: an ЕСУМ headword marker with the article's referent is a historical witness.
  test("гридь keeps its ЕСУМ historism label with locator", () => {
    const props = heritageEntry(
      "гридь",
      {
        classification: "historism",
        attestations: [
          {
            source: "esum",
            ref: "гридь:1:592",
            word: "гридь",
            detail: "гридь (іст.) «нижча верхівка княжої дружини», грйдень «охоронець князя» Ж",
          },
        ],
        warning_severity: "treasured",
      },
      { gloss: "У стародавній Русі — нижча верства княжої дружини." },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.statusBadges).toContainEqual({
      className: "archaic",
      label: "Історизм · ЕСУМ, т. 1, с. 592",
      title: "ЕСУМ, т. 1, с. 592",
    });
    expect(view.styleNotes.join(" ")).not.toContain("класифікацію «історизм»");
    expect(renderWordAtlasArticle(props)).toContain("гридь (іст.) «нижча верхівка княжої дружини»");
  });

  test("a СУМ-20 headword dialect label renders the dialect badge with its authority", () => {
    const props = heritageEntry(
      "ґазда",
      { classification: "dialect", attestations: [], warning_severity: "treasured" },
      { enrichment: { definition_cards: [{ id: "sum20", source: "СУМ-20", definitions: ["ҐАЗДА́, и́, ч., діал. Господар."] }] } },
    );
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.statusBadges).toContainEqual({ className: "dialect", label: "Регіонально-літературне", title: "СУМ-20" });
  });

  test("a lexical calque bound by a reviewed judgment gets the headword calque badge; ВТС archaism its badge", () => {
    const calque = heritageEntry("міроприємство", {
      classification: "calque",
      is_russianism: false,
      curated_calque: { kind: "lexical", corrections: ["захід"], note: "рос. мероприятие", source: [] },
    });
    const view = buildWordAtlasArticleView(calque.record, "test", "test");
    expect(view.heritageBoxes.yellow?.scope).toBe("lemma");
    expect(view.statusBadges).toContainEqual({ className: "heritage-warn", label: "Калькове застереження" });

    const kryn = heritageEntry(
      "крин",
      { classification: "authentic-archaism", attestations: [] },
      { enrichment: { definition_cards: [{ id: "vts", source: "ВТС", definitions: ["крин -у, ч. , заст. Лілея."] }] } },
    );
    expect(buildWordAtlasArticleView(kryn.record, "test", "test").statusBadges).toContainEqual({
      className: "archaic",
      label: "Архаїзм",
      title: "ВТС",
    });
  });

  test("reverse notes state each record's scope, with or without its own note and references", () => {
    const props = heritageEntry("слово", {
      classification: "standard",
      reverse_calques: [
        { calque: "по словах", kind: "phrasal", note: "", source: [] },
        { calque: "словечко", kind: "sense_restricted", note: "", noteUk: "лише в розмові", source: [] },
        { calque: "слово-калька", kind: "lexical", note: "", source: ["antonenko-p001"] },
      ],
    });
    const notes = buildWordAtlasArticleView(props.record, "test", "test").styleNotes;
    expect(notes).toContain(
      "Запис Атласу подає «слово» як заміну для «по словах» (у сполученні). Застереження стосується «по словах», а не цього слова. Витягу з нормативного джерела, який установлював би цю заміну та її обсяг, запис не містить.",
    );
    expect(notes.join(" ")).toContain("як заміну для «словечко» (лише в окремому значенні). Примітка запису: лише в розмові.");
    expect(notes.join(" ")).toContain("як заміну для «слово-калька». Застереження стосується «слово-калька»");
    expect(notes.join(" ")).toContain("Посилання запису: antonenko-p001.");
  });

  test("R1: the приймати page names «приймати участь» → «брати участь», never bare «брати»", () => {
    const props = heritageEntry("приймати", {
      classification: "russianism",
      is_russianism: true,
      attestations: [{ source: "VESUM", ref: "приймати" }],
      calque_warning: { standard_alternatives: ["брати"] },
      warning_severity: "russianism_red",
    });
    const view = buildWordAtlasArticleView(props.record, "test", "test");
    expect(view.statusBadges.map((badge) => badge.label).join(" ")).not.toMatch(/русиз|кальк/iu);
    const html = renderWordAtlasArticle(props);
    expect(html).not.toContain('data-severity="red"');
    expect(html).toContain("сполучення («приймати участь»)");
    expect(html).toContain("джерело радить: брати участь.");
    expect(html).not.toMatch(/радить: брати\./u);
  });

  test("an avoid-listed record with a contextual scope keeps the list as provenance and offers its replacements", () => {
    const props = heritageEntry(
      "рахувати",
      {
        classification: "standard",
        curated_calque: {
          kind: "sense_restricted",
          corrections: ["вважати"],
          calque_sense: "to be of the opinion",
          note: "calque only in 'я рахую, що…'",
          source: ["grinchenko"],
        },
      },
      { primary_source: "surzhyk_to_avoid" },
    );
    const notes = buildWordAtlasArticleView(props.record, "test", "test").styleNotes.join(" ");
    expect(notes).toContain("Слово внесено до переліку Атласу «суржик, якого слід уникати».");
    expect(notes).toContain("Атлас пропонує відповідники: вважати; чи стосується це всього слова");
  });

  test("unresolved notes skip stored citations without a locator and use the §6 Atlas note", () => {
    const props = heritageEntry("слідуючий", {
      classification: "russianism",
      is_russianism: true,
      curated_calque: {
        kind: "lexical",
        corrections: [],
        note: "рос. следующий",
        source: [],
        evidence: ["без локатора", "voron-9: наступний урок"],
      },
      "§6_note": { corrections: [], note: "", source: [], noteUk: "Кажіть «наступний»" },
    });
    const notes = buildWordAtlasArticleView(props.record, "test", "test").styleNotes;
    expect(notes.join(" ")).not.toContain("без локатора");
    expect(notes).toContain("Посилання запису Атласу, не звірене з джерелом (voron-9): наступний урок.");
    expect(notes).toContain("Примітка Атласу, не підтверджена витягом із джерела: Кажіть «наступний».");
  });

  // D06: VESUM attests morphology only.
  test("a VESUM-only standard entry never renders a native-origin claim", () => {
    const props = heritageEntry("стіл", {
      classification: "standard",
      attestations: [{ source: "VESUM", ref: "стіл", detail: "lemma match" }],
      is_russianism: false,
      russian_shadow: false,
      vesum_attested: true,
      warning_severity: "treasured",
    });
    const html = renderWordAtlasArticle(props);
    expect(html).not.toMatch(/[Пп]итома/u);
    expect(html).toContain("Засвідчена українська форма");
    expect(html).toContain("VESUM (морфологічна фіксація форми)");
  });
});


describe("thin rendered-state presentation (#8327)", () => {
  const emptyEntry = {
    lemma: "entry", url_slug: "entry", gloss: null, entry_type: "lemma",
    pos: null, ipa: null, primary_source: "test", course_usage: [],
  };
  function view(overrides: Partial<Parameters<typeof articleProps>[0]> = {}) {
    const props = articleProps({ ...emptyEntry, ...overrides });
    return { model: buildWordAtlasArticleView(props.record, "test", "test"),
      doc: new DOMParser().parseFromString(renderWordAtlasArticle(props), "text/html") };
  }

  test("external layer chrome reuses the existing Ukrainian section heading", () => {
    const { doc } = view({ enrichment: { external_materials: [{ title: "Resource" }] } });
    const heading = Array.from(doc.querySelectorAll(".atlas-section h2"))
      .find((node) => node.textContent === "Зовнішні матеріали");
    expect(CHROME_STRINGS.uk['atlas.layer.external']).toBe("Зовнішні матеріали");
    expect(heading?.textContent).toBe("Зовнішні матеріали");
  });

  test("overview details count only the trimmed content that makes each layer ready", () => {
    const { model } = view({ enrichment: {
      translation: { en: [" ", "Translation", "\t"], source: "test" },
      external_materials: [{ title: " " }, { title: "Resource" }, { title: "", description: "Description" }],
    }, sections: {
      synonyms: { items: [" ", "synonym"], source: "test" },
      antonyms: { items: ["antonym", "\t"], source: "test" },
      homonyms: { items: [{ word: " ", gloss: "\t" }, { word: "homonym", gloss: "" }, { word: "", gloss: "Gloss" }], source: "test" },
      paronyms: { items: [{ word: " " }, { word: "paronym" }, { word: "", distinction: "Distinction" }], source: "test" },
      idioms: { items: [{ phrase: " ", definition: "\t", source: "test" }, { phrase: "Idiom", definition: "", source: "test" }, { phrase: "", text: "Text", definition: "", source: "test" }, { phrase: "", definition: "Definition", source: "test" }], source: "test" },
      proverbs: { items: [{ text: " ", source: "test" }, { text: "Proverb", source: "test" }], source: "test" },
      usage_notes: { items: [{ text: " ", source: "test" }, { text: "Usage note", source: "test" }], source: "test" },
      form_notes: { items: [{ dictionary: "orthography", text: " ", source: "test" }, { dictionary: "orthography", text: "Spelling note", source: "test" }], source: "test" },
    } });
    const details = Object.fromEntries(model.articleOverview.filter((card) => card.ready)
      .map((card) => [card.id, card.detail]));
    expect(details).toMatchObject({
      synonyms: "2 позиції", homonyms: "2 позиції", paronyms: "2 позиції", idioms: "3 вирази",
      proverbs: "1 приповідка", usageNotes: "1 нарис", formNotes: "1 джерело",
      translation: "1 англ.", external: "2 матеріали",
    });
  });

  test("no ready layer means no overview heading/grid, only enrichment disclosure", () => {
    const { model, doc } = view();
    expect(model.renderedTier).toEqual({ tier: "bare", richBuckets: 0 });
    expect(model.articleOverview.every((card) => !card.ready)).toBe(true);
    expect(doc.querySelector(".atlas-overview-section")).toBeNull();
    expect(doc.querySelector(".atlas-enrichment-note [data-loc=en]")?.textContent)
      .toBe("This entry is being enriched.");
    expect(doc.querySelector("details.marked-forms summary")).not.toBeNull();
    expect(doc.querySelector(".atlas-enrichment-note [aria-live], .atlas-enrichment-note [role=status]")).toBeNull();
    expect(model.sourceWaitingLayers.map((card) => card.id)).not.toEqual(
      expect.arrayContaining(["course", "style", "external"]));
    expect(model.sourceWaitingLayers).toHaveLength(13);
    expect(doc.querySelector("[data-testid=atlas-practice-cta-unavailable]")).not.toBeNull();
  });

  test("headword gloss supplies meaning and reaches rich at exactly five report buckets", () => {
    const { model, doc } = view({ gloss: "Gloss", enrichment: {
      morphology: { pos: "noun", form_count: 0, forms: [], source: "VESUM" },
      etymology: { text: "Origin", source: "test" },
      literary_attestation: { text: "Quotation", source: "test" },
      translation: { en: ["Translation"], source: "test" },
    } });
    expect(model.renderedTier).toEqual({ tier: "rich", richBuckets: 5 });
    expect(doc.querySelector(".atlas-enrichment-note")).toBeNull();
    expect(model.articleOverview.find((card) => card.id === "meaning")?.ready).toBe(true);
    expect(Array.from(doc.querySelectorAll("h2")).map((h) => h.textContent)).toContain("Значення");
    expect(doc.querySelector(".def-text")?.textContent).toContain("Gloss");
    // Removing origin crosses the threshold without hiding any remaining layer.
    const thin = view({ gloss: "Gloss", enrichment: {
      morphology: { pos: "noun", form_count: 0, forms: [], source: "VESUM" },
      literary_attestation: { text: "Quotation", source: "test" },
      translation: { en: ["Translation"], source: "test" },
    } });
    expect(thin.model.renderedTier).toEqual({ tier: "thin", richBuckets: 4 });
    expect(thin.doc.querySelectorAll(".atlas-overview-card.pending")).toHaveLength(0);
    expect(thin.doc.body.textContent).toContain("Quotation");
    expect(thin.doc.body.textContent).toContain("Translation");
  });

  test("empty objects, whitespace, source labels and counts never create readiness or headings", () => {
    const { model, doc } = view({ gloss: " ", enrichment: {
      meaning: { definitions: [" "], source: "test" },
      definition_cards: [{ id: "empty", source: "test", definitions: [" "] }],
      etymology: { text: " ", source: "test", stages: [] },
      morphology: { pos: "", form_count: 5, forms: [], source: "VESUM", paradigm: { kind: "other" } },
      literary_attestation: { text: " ", source: "test" },
      translation: { en: [" "], source: "test" },
    }, wiki_reference: { attribution: "test" }, sections: {
      form_notes: { items: [], source: "test" }, synonyms: { items: [" "], source: "test" },
      antonyms: { items: [], source: "test" }, homonyms: { items: [], source: "test" },
      paronyms: { items: [], source: "test" }, idioms: { items: [], source: "test" },
      proverbs: { items: [], source: "test" }, usage_notes: { items: [], source: "test" },
    } });
    expect(model.renderedTier).toEqual({ tier: "bare", richBuckets: 0 });
    expect(model.articleOverview.every((card) => !card.ready)).toBe(true);
    expect(doc.querySelectorAll(".atlas-section h2")).toHaveLength(0);
    expect(doc.querySelector(".atlas-overview-grid")).toBeNull();
  });

  test("empty meaning object cannot suppress available headword gloss", () => {
    const { model, doc } = view({ gloss: "Available gloss", enrichment: {
      meaning: { source: "test", definitions: [] },
    } });
    expect(model.phraseHasGloss).toBe(true);
    expect(model.renderedTier.tier).toBe("thin");
    expect(doc.querySelector(".def-text")?.textContent).toBe("Available gloss");
  });

  const contrast = {
    source: "СУМ-11", red_flag: true, sovietization_risk: 0,
    definition: "SYNTHETIC evidence", excerpt: "SYNTHETIC evidence", distortion_note: "SYNTHETIC explanation.",
  };
  const modernMeaning = { source: "ВТС", definitions: ["SYNTHETIC modern meaning"] };

  test.each([
    { label: "missing marker", context: { ...contrast, red_flag: false }, meaning: modernMeaning },
    { label: "note without wording", context: { ...contrast, excerpt: "  " }, meaning: modernMeaning },
    { label: "wording without explanation", context: { ...contrast, distortion_note: "" }, meaning: modernMeaning },
    { label: "missing modern definition", context: contrast, meaning: { ...modernMeaning, definitions: ["  "] } },
    { label: "unqualified source", context: contrast, meaning: { ...modernMeaning, source: "Вікісловник" } },
    { label: "mixed Soviet citation", context: contrast, meaning: { ...modernMeaning, source: "ВТС / СУМ-11" } },
  ])("ineligible context contributes no wording or citation when $label", ({ context, meaning }) => {
    const { model, doc } = view({ soviet_colonization_context: context, enrichment: { meaning } });
    expect(model.entry.soviet_colonization_context).toBeUndefined();
    expect(doc.querySelector(".soviet-colonization-box")).toBeNull();
    expect(doc.body.textContent).not.toContain("СУМ-11");
    expect(JSON.stringify(model)).not.toContain("SYNTHETIC evidence");
  });

  test("historical wording alone cannot open the meaning section or establish readiness", () => {
    const { model, doc } = view({ soviet_colonization_context: contrast });
    expect(model.renderable.meaningSection).toBe(false);
    expect(model.renderable.meaning).toBe(false);
    expect(model.renderedTier).toEqual({ tier: 'bare', richBuckets: 0 });
    expect(model.articleOverview.find((card) => card.id === 'meaning')?.ready).toBe(false);
    expect(model.sourceWaitingLayers.map((card) => card.id)).toContain('meaning');
    expect(doc.querySelector('.soviet-colonization-box')).toBeNull();
    expect(doc.querySelector('.atlas-source-waiting [data-i18n="atlas.layer.meaning"] [data-loc=en]')?.textContent).toBe('Meaning');
    expect(doc.querySelectorAll('.atlas-overview-card.ready')).toHaveLength(0);
  });

  test("shows the recorded excerpt and note below the qualified modern meaning", () => {
    const { model, doc } = view({
      soviet_colonization_context: { ...contrast, definition: "Excluded text. SYNTHETIC evidence" },
      enrichment: {
        meaning: modernMeaning,
        definition_cards: [{ id: "other", source: "Вікісловник", definitions: ["Other meaning"] }],
      },
    });
    expect(model.articleOverview.find((card) => card.id === "meaning")?.ready).toBe(true);
    expect(model.sourceWaitingLayers.map((card) => card.id)).not.toContain("meaning");
    const box = doc.querySelector(".soviet-colonization-box");
    expect(box?.previousElementSibling?.querySelector(".def-text")?.textContent).toBe("SYNTHETIC modern meaning");
    expect(box?.querySelector("blockquote p")?.textContent).toBe("SYNTHETIC evidence");
    expect(box?.querySelector(".def-flag-inline")?.textContent).toBe("SYNTHETIC explanation.");
    expect(JSON.stringify(model)).not.toContain("Excluded text.");
  });

  test.each([
    { paradigm: { kind: "noun", cases: { nom: { singular: "form", plural: "" } } } },
    { paradigm: { kind: "verb", infinitive: "form" } },
    { paradigm: { kind: "verb", impersonal: "form" } },
    { paradigm: { kind: "verb", tenses: { present: { singular: { "1": "form" } } } } },
    { paradigm: { kind: "verb", imperative: { singular: { "2": "form" } } } },
    { paradigm: { kind: "verb", past: { masculine: "form" } } },
    { paradigm: { kind: "participle", voice: "passive", aspect: "perfective", verb: "form" } },
    { forms: [{ form: "form", label: "test" }] },
    { marked_forms: [{ form: "form", label: "test", marker: "arch", marker_label: "test" }] },
  ])("morphology readiness admits available forms: %j", (content) => {
    const { model, doc } = view({ enrichment: { morphology: {
      pos: "", form_count: 0, forms: [], source: "VESUM", ...content,
    } as NonNullable<Enrichment["morphology"]> } });
    expect(model.renderable.morphology).toBe(true);
    expect(model.articleOverview.find((card) => card.id === "morphology")?.ready).toBe(true);
    expect(Array.from(doc.querySelectorAll("h2")).some((h) => h.textContent === "Морфологія")).toBe(true);
  });

  test("a sourced meaning note survives even without definition paragraphs", () => {
    const { model, doc } = view({ enrichment: { meaning: {
      definitions: [], source: "test", note: "Available source note",
    } } });
    expect(model.renderable.enrichedMeaning).toBe(true);
    expect(model.sourceWaitingLayers.find((card) => card.id === "meaning")).toBeUndefined();
    expect(doc.querySelector(".def-flag-inline")?.textContent).toBe("Available source note");
  });

  test("available definition-card notes survive when its definitions are empty", () => {
    const { model, doc } = view({ enrichment: { definition_cards: [{
      id: "source-note", source: "test", definitions: [], note: "Available card note",
      flag_note: "Available flag note",
    }] } });
    expect(model.renderedTier.tier).toBe("thin");
    expect(model.definitionCards).toHaveLength(1);
    expect(doc.querySelector(".def-source")?.textContent).toContain("Available card note");
    expect(doc.querySelector(".def-flag-inline")?.textContent).toBe("Available flag note");
  });

  test("all source layers use the same overview and actual section gates", () => {
    const { model, doc } = view({ enrichment: {
      meaning: { definitions: ["Definition"], source: "test" },
      etymology: { text: "", source: "test", stages: [{ period: "test", word: "form" }] },
      morphology: { pos: "noun", form_count: 0, forms: [], source: "VESUM" },
      literary_attestation: { text: "Attestation", source: "test" },
      translation: { en: ["Translation"], source: "test" },
      external_materials: [{ title: "Resource", description: "Description" }],
    }, sections: {
      synonyms: { items: ["synonym"], source: "test" }, antonyms: { items: ["antonym"], source: "test" },
      homonyms: { items: [{ word: "homonym", gloss: "Gloss" }], source: "test" },
      paronyms: { items: [{ word: "paronym", distinction: "Distinction" }], source: "test" },
      idioms: { items: [{ phrase: "Idiom", definition: "Definition", source: "test" }], source: "test" },
      proverbs: { items: [{ text: "Proverb", source: "test" }], source: "test" },
      usage_notes: { items: [{ text: "Usage note", source: "test" }], source: "test" },
      form_notes: { items: [{ dictionary: "orthography", text: "Spelling note", source: "test" }], source: "test" },
    }, wiki_reference: { wiktionary_url: "https://uk.wiktionary.org/wiki/test", attribution: "test" },
      course_usage: [{ track: "a1", module_num: 1, slug: "test", context: "test" }] });
    expect(model.renderedTier).toEqual({ tier: "rich", richBuckets: 8 });
    expect(model.sourceWaitingLayers).toEqual([]);
    for (const card of model.articleOverview) {
      expect(card.ready, card.id).toBe(card.id !== "style");
    }
    const headings = Array.from(doc.querySelectorAll(".atlas-section h2")).map((h) => h.textContent);
    for (const heading of ["Значення", "Етимологія", "Морфологія", "Написання і вимова",
      "Синоніми та антоніми", "Омоніми", "Пароніми", "Фразеологізми та сталі вирази", "Приповідки",
      "Стиль і норма", "Літературні засвідчення", "Переклад", "Вікіпедія", "Зовнішні матеріали"]) {
      expect(headings).toContain(heading);
    }
    const waiting = view().doc;
    for (const [id, label] of Object.entries({ etymology: 'Etymology', wiki: 'Wikipedia' })) {
      expect(waiting.querySelector(`[data-i18n="atlas.layer.${id}"] [data-loc=en]`)?.textContent).toBe(label);
    }
    const expectedHeadings = {
      meaning: 'Значення', etymology: 'Етимологія', morphology: 'Морфологія',
      formNotes: 'Написання і вимова', synonyms: 'Синоніми та антоніми',
      homonyms: 'Омоніми', paronyms: 'Пароніми', idioms: 'Фразеологізми та сталі вирази',
      proverbs: 'Приповідки', usageNotes: 'Стиль і норма', literary: 'Літературні засвідчення',
      translation: 'Переклад', wiki: 'Вікіпедія',
    };
    for (const [id, heading] of Object.entries(expectedHeadings)) {
      expect(waiting.querySelector(`[data-i18n="atlas.layer.${id}"] [data-loc=uk]`)?.textContent).toBe(heading);
      expect(headings, id).toContain(heading);
    }
  });

  test.each([
    { kind: "noun", cases: {} },
    { kind: "noun", cases: { nom: { singular: " ", plural: " " } } },
    { kind: "verb", tenses: { present: { singular: { "1": " " } } }, imperative: { singular: { "2": " " } }, past: { masculine: " " } },
  ])("empty paradigms do not create a morphology section: %j", (paradigm) => {
    const { model, doc } = view({ enrichment: { morphology: {
      pos: "", form_count: 0, forms: [], source: "VESUM", paradigm,
    } } });
    expect(model.renderable.morphology).toBe(false);
    expect(doc.querySelectorAll(".atlas-overview-card.ready")).toHaveLength(0);
    expect(doc.querySelectorAll(".atlas-section h2")).toHaveLength(0);
  });

  test("expression morphology stays suppressed in both overview and disclosure", () => {
    const { model, doc } = view({ entry_type: "expression", enrichment: { morphology: {
      pos: "noun", form_count: 0, forms: [], source: "VESUM",
    } } });
    expect(model.renderable.morphology).toBe(false);
    expect(model.articleOverview.find((card) => card.id === "morphology")).toBeUndefined();
    expect(model.sourceWaitingLayers.find((card) => card.id === "morphology")).toBeUndefined();
    expect(Array.from(doc.querySelectorAll("h2")).some((h) => h.textContent === "Морфологія")).toBe(false);
  });

  test("bare wins even with six non-meaning/non-translation buckets; translation alone is thin", () => {
    const { model } = view();
    expect(classifyRenderedArticleTier({ ...model.renderable,
      etymology: true, morphology: true, synonyms: true, idioms: true, literary: true, wiki: true,
    })).toEqual({ tier: "bare", richBuckets: 6 });
    expect(classifyRenderedArticleTier({ ...model.renderable, translation: true }))
      .toEqual({ tier: "thin", richBuckets: 1 });
    expect(classifyRenderedArticleTier({ ...model.renderable, meaning: true }))
      .toEqual({ tier: "thin", richBuckets: 1 });
  });
});


describe("article attribution metadata (#11340)", () => {
  test("each supported book resolves from term provenance, independently of examples", () => {
    expect(articleAttribution({ source: "Anna Ohoiko", source_file: "anna-ohoiko-500-verbs", locator: "entry 9" })).toEqual({
      kind: "quotation", source: "Anna Ohoiko", title: "500+ Ukrainian Verbs: Conjugation and Examples of Use",
      href: "https://www.ukrainianlessons.com/verbs/", locator: "entry 9",
    });
    const translation = { en: ["first", "retained"], source: "learner_english_gloss", attributions: [
      { text: "first", source: "Anna Ohoiko", source_file: "anna-ohoiko-500-verbs" },
      { text: "retained", source: "dictionary", locator: "sense 2" },
    ] };
    expect(translationAttributions(translation, "first")[0]).toMatchObject({ kind: "quotation", title: "500+ Ukrainian Verbs: Conjugation and Examples of Use" });
    expect(translationAttributions(translation, "retained")).toEqual([{ kind: "ordinary", source: "dictionary", locator: "sense 2" }]);
  });

  test.each(["", "unknown", "__proto__", "constructor"])("unknown book %s never borrows a title", (source_file) => {
    const credit = articleAttribution({ source: "Anna Ohoiko", source_file, source_title: "Invented", source_url: "javascript:alert(1)" });
    expect(credit).toEqual({ kind: "quotation", source: "Anna Ohoiko", title: null, href: null, locator: "" });
  });

  test("strict example locators resolve only their own book and do not override unknown source IDs", () => {
    expect(articleAttribution({ source: "Anna Ohoiko", locator: "ohoiko-500-verbs entry 1" }, true)).toMatchObject({ title: "500+ Ukrainian Verbs: Conjugation and Examples of Use" });
    for (const locator of ["ohoiko-500-verbs entry 0", "ohoiko-500-verbs entry 1 extra", "entry 1", ""]) {
      expect(articleAttribution({ source: "Anna Ohoiko", locator }, true)).toMatchObject({ title: null });
    }
    expect(articleAttribution({ source: "Anna Ohoiko", source_file: "unknown", locator: "ohoiko-1000-words entry 3" }, true)).toMatchObject({ title: null });
    expect(articleAttribution({ source: "dictionary", locator: "ohoiko-1000-words entry 3" }, true)).toEqual({ kind: "ordinary", source: "dictionary", locator: "ohoiko-1000-words entry 3" });
  });

  test("absent per-term metadata is explicit and never inherits a neighboring term", () => {
    expect(translationAttributions({ en: ["first", "other"], source: "learner_english_gloss", attributions: [
      { text: "first", source: "Anna Ohoiko", source_file: "anna-ohoiko-500-verbs" },
    ] }, "other")).toEqual([{ kind: "quotation", source: "невідоме", title: null, href: null, locator: "" }]);
    expect(articleAttribution({ source: "" }, true)).toMatchObject({ source: "невідоме", title: null });
  });

  test("empty book URLs fall back to the canonical URL without accepting unsafe protocols", () => {
    for (const source_url of [undefined, ""]) {
      expect(articleAttribution({ source: "Anna Ohoiko", source_file: "anna-ohoiko-500-verbs", source_url }))
        .toMatchObject({ href: "https://www.ukrainianlessons.com/verbs/" });
    }
    for (const source_url of ["javascript:alert(1)", "data:text/html,test"]) {
      expect(articleAttribution({ source: "Anna Ohoiko", source_file: "anna-ohoiko-500-verbs", source_url }))
        .toMatchObject({ href: null });
    }
  });

  test("episode titles require own strict locators and cannot override unknown source files", () => {
    const own = { source: "Anna Ohoiko", source_title: "Declared episode title", source_url: "javascript:alert(1)" };
    expect(articleAttribution({ ...own, locator: "fmu-booster-ep-12" })).toEqual({
      kind: "quotation", source: "Anna Ohoiko", title: "Declared episode title", href: null, locator: "fmu-booster-ep-12",
    });
    for (const locator of ["fmu-booster-ep-00", "fmu-booster-ep-04 extra", "entry 4", ""]) {
      expect(articleAttribution({ ...own, locator })).toMatchObject({ title: null });
    }
    for (const source_file of ["unknown", "__proto__", "constructor"]) {
      expect(articleAttribution({ ...own, source_file, locator: "fmu-booster-ep-04" })).toMatchObject({ title: null });
    }
    expect(articleAttribution({ source: "Anna Ohoiko", locator: "fmu-booster-ep-04" })).toMatchObject({ title: null, href: null });
  });

  test("actual booster producer output retains declared episode credit through shared SSR", () => {
    const entry = JSON.parse(execFileSync(process.env.PYTHON || resolve("../.venv/bin/python"), ["-c", `
import json
from scripts.lexicon.admit_fmu_boosters import EPISODES_DATA, build_new_atlas_entry
print(json.dumps(build_new_atlas_entry("fixture phrase", "noun", 'first / second <&>', EPISODES_DATA[0])))
`], { cwd: resolve(".."), encoding: "utf8", timeout: 30000 }));
    const html = renderWordAtlasArticle(articleProps(entry));
    const doc = new DOMParser().parseFromString(html, "text/html");
    const terms = Array.from(doc.querySelectorAll(".en-term"));
    expect(terms.map((term) => term.querySelector("q")?.textContent)).toEqual(["first", "second <&>"]);
    expect(terms.map((term) => term.querySelector("cite")?.textContent)).toEqual([
      "Anna Ohoiko - 5 Minute Ukrainian, Episode 4: Means of Transport",
      "Anna Ohoiko - 5 Minute Ukrainian, Episode 4: Means of Transport",
    ]);
    for (const term of terms) {
      expect(term.textContent).toContain("Джерело: Anna Ohoiko");
      expect(term.textContent).toContain("(fmu-booster-ep-04)");
      expect(term.querySelector("a")?.getAttribute("href")).toBe("https://www.ukrainianlessons.com/fmu4/");
    }
    expect(html).toContain("second &lt;&amp;&gt;");
  });

  test("legacy booster metadata cannot credit merged terms from a neighboring definition card", () => {
    const html = renderWordAtlasArticle(articleProps({ lemma: "fixture", url_slug: "fixture", gloss: "first",
      entry_type: "lemma", definition_cards: [{ source_dict: "ohoiko", source_url: "https://www.ukrainianlessons.com/fmu4/" }],
      enrichment: { translation: { en: ["first", "retained"], source: "learner_english_gloss" } },
    }));
    const doc = new DOMParser().parseFromString(html, "text/html");
    expect(Array.from(doc.querySelectorAll(".en-term")).map((term) => term.textContent)).toEqual([
      "first Джерело: невідоме · Книга невідома", "retained Джерело: невідоме · Книга невідома",
    ]);
    expect(doc.querySelector(".translation-block cite")).toBeNull();
    expect(doc.querySelector(".translation-block a")).toBeNull();
  });

  test("editorial-only translation claims remain qualified outside source quotations", () => {
    const html = renderWordAtlasArticle(articleProps({ lemma: "fixture", url_slug: "fixture", gloss: "first", entry_type: "lemma",
      enrichment: { translation: { en: ["avoid: next"], source: "learner_english_gloss" } },
    }));
    const term = new DOMParser().parseFromString(html, "text/html").querySelector(".en-term");
    expect(term?.querySelector("q")).toBeNull();
    expect(term?.textContent).toBe("примітка Атласу: радять «next»; обсяг застереження не встановлено Джерело: невідоме · Книга невідома");
    expect(html).not.toContain("avoid: next");
  });
});

describe("public-track course_usage filtering (#13929)", () => {
  test("renders course_usage only for public tracks and hides retired or non-public tracks (defect class: hidden_track_course_usage_rendered)", () => {
    const props = articleProps({
      lemma: "дума",
      url_slug: "дума",
      gloss: "duma; thought",
      pos: "noun",
      entry_type: "lemma",
      primary_source: "built_vocabulary",
      course_usage: [
        { track: "folk", module_num: 14, slug: "synthetic-folk-lesson", context: "built_vocabulary" },
        { track: "c1", module_num: 2, slug: "advanced-rhetoric", context: "built_vocabulary" },
        { track: "oes", module_num: 1, slug: "kyivan-rus", context: "built_vocabulary" },
        { track: "bio", module_num: 1, slug: "vasyl-stus", context: "content_backfill" },
        { track: "a1", module_num: 3, slug: "greetings", context: "built_vocabulary" },
      ],
    });
    const model = buildWordAtlasArticleView(props.record, props.generatedAt, props.manifestVersion);
    expect(model.courseUsage.map((row) => `${row.track}/${row.slug}`)).toEqual([
      "a1/greetings",
      "bio/vasyl-stus",
    ]);
    expect(model.renderable.course).toBe(true);
    expect(model.sourceList).toContain("curriculum_vocabulary");

    const doc = new DOMParser().parseFromString(renderWordAtlasArticle(props), "text/html");
    const cards = Array.from(doc.querySelectorAll(".used-in-card"));
    expect(cards).toHaveLength(2);
    const hrefs = cards.map((card) => card.querySelector("a")?.getAttribute("href"));
    expect(hrefs).toEqual(["/a1/greetings/", "/bio/vasyl-stus/"]);
    for (const forbidden of ["/folk/", "/c1/", "/oes/", "synthetic-folk-lesson", "advanced-rhetoric", "kyivan-rus"]) {
      expect(doc.body.innerHTML).not.toContain(forbidden);
    }
  });

  test("omits course_usage section and curriculum_vocabulary source when all usages belong to hidden tracks (defect class: hidden_track_course_usage_rendered)", () => {
    const props = articleProps({
      lemma: "кобзар",
      url_slug: "кобзар",
      gloss: "kobzar",
      pos: "noun",
      entry_type: "lemma",
      primary_source: "built_vocabulary",
      course_usage: [
        { track: "folk", module_num: 12, slug: "synthetic-folk-lesson-2", context: "built_vocabulary" },
        { track: "c2", module_num: 5, slug: "stylistics", context: "content_backfill" },
      ],
    });
    const model = buildWordAtlasArticleView(props.record, props.generatedAt, props.manifestVersion);
    expect(model.courseUsage).toEqual([]);
    expect(model.renderable.course).toBe(false);
    expect(model.sourceList).not.toContain("curriculum_vocabulary");
    expect(model.articleOverview.find((card) => card.id === "course")?.ready).toBe(false);

    const doc = new DOMParser().parseFromString(renderWordAtlasArticle(props), "text/html");
    expect(doc.querySelectorAll(".used-in-card")).toHaveLength(0);
    expect(doc.body.textContent).not.toContain("У курсі — модулі");
    expect(doc.body.innerHTML).not.toContain("/folk/");
    expect(doc.body.innerHTML).not.toContain("/c2/");
  });
});

test("an unnamed meaning cannot borrow the official dictionary label", () => {
  const props = articleProps({
    lemma: "амперметр", url_slug: "амперметр", gloss: null, entry_type: "lemma",
    enrichment: { meaning: { definitions: ["UNNAMED"], source: " " },
      definition_cards: [{ id: "sum20", definitions: ["NO_SOURCE"], source: "" }] },
  });
  const html = renderWordAtlasArticle(props);
  expect(html).not.toMatch(/UNNAMED|NO_SOURCE/);
});

test("a bound printed table keeps plural cells past the legacy cap and cannot mix in another homonym", () => {
  const printed = Array.from({ length: 32 }, (_, i) => [
    { text: i < 24 ? "singular" : "plural", form: false, cols: 1, rows: 1 },
    { text: "printed-" + i, form: true, cols: 2, rows: 1 },
  ]);
  const props = articleProps({
    lemma: "fixture", url_slug: "fixture", gloss: null, entry_type: "lemma",
    enrichment: { morphology: {
      pos: "adj", source: "printed source", printed, form_count: 32,
      forms: [{ form: "WRONG_HOMONYM", label: "other" }],
    } },
  });
  const doc = new DOMParser().parseFromString(renderWordAtlasArticle(props), "text/html");
  const forms = doc.querySelectorAll(".paradigm-table td.form");
  expect(forms).toHaveLength(32);
  expect(forms[31].textContent).toBe("printed-31");
  expect(forms[31].getAttribute("colspan")).toBe("2");
  expect(doc.querySelector(".paradigm-table tr:last-child th")?.textContent).toBe("plural");
  expect(doc.body.textContent).not.toContain("WRONG_HOMONYM");
});

test("projected neutral route does not pull bundled heteronym lookup keys (defect class: projected_empty_heteronyms_falls_back_to_bundle)", () => {
  const projected = articleProps({
    lemma: "замок",
    url_slug: "замок",
    gloss: null,
    entry_type: "lemma",
    heteronyms: [],
  });
  expect(atlasLinkLookupKeys(projected.record)).toEqual([]);
});
