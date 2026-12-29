// @vitest-environment node
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { AstroComponentFactory } from "astro/runtime/server/index.js";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { build } from "esbuild";
import { Window } from "happy-dom";
import { afterEach, beforeAll, beforeEach, expect, test, vi } from "vitest";
import AtlasFullIndex from "../../src/lexicon/AtlasFullIndex.astro";

const CHUNK = 150;
const directory = resolve(__dirname, "../../src/lexicon");
type Row = { l: string; s: string; g: string; hay: string; cls?: string };
const rowsOf = (letter: string, count: number): Row[] =>
  Array.from({ length: count }, (_, index) => {
    const l = `${letter.toLowerCase()}${index}`;
    return { l, s: l, g: `word ${index}`, hay: `${l} word ${index}`, ...(index % 2 ? { cls: "arch" } : {}) };
  });
const shards: Record<string, Row[]> = { П: rowsOf("П", 900), Р: rowsOf("Р", 400) };

let html: string;
let script: string;
let window: Window;
let document: Document;

beforeAll(async () => {
  html = await (await AstroContainer.create()).renderToString(AtlasFullIndex as AstroComponentFactory);
  const source = readFileSync(resolve(directory, "AtlasFullIndex.astro"), "utf8");
  const parser = new Window();
  let contents: string;
  try {
    const scriptNode = new parser.DOMParser().parseFromString(source, "text/html").querySelector("script");
    if (!scriptNode?.textContent) throw new Error("Missing <script> block in AtlasFullIndex.astro");
    contents = scriptNode.textContent;
  } finally {
    await parser.happyDOM.abort();
  }
  const bundle = await build({
    stdin: { contents, resolveDir: directory, loader: "ts" },
    bundle: true,
    format: "iife",
    write: false,
  });
  script = bundle.outputFiles[0]!.text;
});

beforeEach(async () => {
  window = new Window({ url: "https://example.org/lexicon/browse/?letter=П" });
  document = window.document as unknown as Document;
  document.body.innerHTML = html;
  const fetchShard = async (url: string) => {
    const letter = decodeURIComponent(url).match(/browse\/(.)\.json$/)![1]!;
    return { ok: true, json: async () => shards[letter] };
  };
  new Function("window", "document", "HTMLElement", "IntersectionObserver", "fetch", script)(
    window,
    document,
    window.HTMLElement,
    window.IntersectionObserver,
    fetchShard,
  );
  await shows(shards["П"]!.slice(0, CHUNK));
});
afterEach(async () => {
  await window.happyDOM.abort();
});

const items = () => [...document.querySelectorAll<HTMLElement>("[data-index-list] > li")];
const click = (selector: string) => document.querySelector<HTMLElement>(selector)!.click();
const showMore = () => click("[data-index-more]");
/** The list holds exactly `rows`, in order: none doubled, none missing. */
const shows = (rows: Row[]) =>
  vi.waitFor(() =>
    expect(items().map((item) => item.querySelector("a")!.id)).toEqual(rows.map((row) => `word-${row.s}`)),
  );
const filterBy = (query: string) => {
  const input = document.querySelector<HTMLInputElement>("[data-index-search]")!;
  input.value = query;
  input.dispatchEvent(new window.Event("input") as unknown as Event);
};

test("showing more words keeps the rows and the focus that are there (defect class: list_rebuilt_for_every_chunk)", async () => {
  const first = items();
  const link = first[140]!.querySelector("a")!;
  link.focus();

  showMore();
  await shows(shards["П"]!.slice(0, 2 * CHUNK));

  expect(items().slice(0, CHUNK).every((item, index) => item === first[index])).toBe(true);
  expect(document.activeElement).toBe(link);
});

const archaic = (rows: Row[]) => rows.filter((row) => row.cls === "arch");
// A letter that was loaded before replaces the list at once; a new one empties it first.
const visitAnotherLetterAndReturn = async () => {
  click('[data-letter="Р"]');
  await shows(shards["Р"]!.slice(0, CHUNK));
  click('[data-letter="П"]');
};
test.each<[string, () => void | Promise<void>, Row[]]>([
  ["a letter loaded before", visitAnotherLetterAndReturn, shards["П"]!],
  ["a class", () => click('[data-chip="arch"]'), archaic(shards["П"]!)],
  ["a query that keeps the first row", () => filterBy("0"), shards["П"]!.filter((row) => row.hay.includes("0"))],
])(
  "%s chosen after three chunks shows its own rows only (defect class: rows_doubled_or_missing_after_a_filter_change)",
  async (_name, choose, wanted) => {
    showMore();
    showMore();
    await shows(shards["П"]!.slice(0, 3 * CHUNK));

    await choose();
    await shows(wanted.slice(0, CHUNK));
    showMore();
    await shows(wanted.slice(0, 2 * CHUNK));
  },
);
