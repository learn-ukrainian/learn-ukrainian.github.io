// @vitest-environment node

import Database from "better-sqlite3";
import { createHash } from "node:crypto";
import { copyFileSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { gzipSync } from "node:zlib";
import { expect, test, vi } from "vitest";
import { createNodeHttpAtlasDataSource } from "@site/src/lib/lexicon/http-atlas-node";
import { buildAtlasAttestationIndex, classifyPasteCandidates } from "@site/src/lib/lexicon/paste-text-vocab";
import {
  resetSqliteAtlasDataSourceCachesForTests,
  SqliteAtlasDataSource,
} from "@site/src/lib/lexicon/sqlite-atlas-data-source";
import { withholdUnsourcedDescription } from "@site/src/lib/lexicon/unsourced-description";

const ukrainian = "(Spongia fluviatilis). Прісноводна губка.";
const english = "reliable, trustworthy";
const note = "avoid: наступний";
const bilingual = "Watch (attr.) годинниковий механізм — clockwork";
const rows = [
  { s: "прапор", l: "прапор", g: ukrainian },
  { s: "достовірний", l: "достовірний", g: english },
  { s: "файний", l: "файний", g: note },
  { s: "вид", l: "вид", g: bilingual },
];

test.each([
  [ukrainian, null],
  ["Хімічний елемент, символ Al.", null],
  ["Колонок — Mustela sibirica — хижий звірок родини куницевих.", null],
  ["LG V50 ThinQ засвітився на якісних рендерах.", null],
  ["to wonder (at + dative / з + genitive)", "to wonder (at + dative / з + genitive)"],
  ["іст. Hun", "іст. Hun"],
  [bilingual, bilingual],
  ["недок. зігріватися, док. зігрітися to get warm", "недок. зігріватися, док. зігрітися to get warm"],
  ["в спол. національно-визвольний рух — national liberation movement",
    "в спол. національно-визвольний рух — national liberation movement"],
  [note, note],
  ["примітка Атласу: радять «наступний»; обсяг застереження не встановлено",
    "примітка Атласу: радять «наступний»; обсяг застереження не встановлено"],
  ["  ", null],
  [null, null],
])("withholds Ukrainian prose and preserves English and Atlas notes (%j → %j)", (input, expected) => {
  expect(withholdUnsourcedDescription(input)).toBe(expected);
});

test("the custom deck wizard leaves the meaning blank for an unsourced browse row", () => {
  const index = buildAtlasAttestationIndex(rows.map((row) => ({ ...row, c: "B1" })));
  expect(classifyPasteCandidates(rows.map((row) => row.l), index)).toMatchObject([
    { status: "atlas_attested", gloss: null, selected: true },
    { status: "atlas_attested", gloss: english, selected: true },
    { status: "atlas_attested", gloss: note, selected: true },
    { status: "atlas_attested", gloss: bilingual, selected: true },
  ]);
});

function httpSource() {
  const version = "atlas-v1-aaaaaaaaaaaaaaaa";
  const dir = `versions/${version}`;
  const files = new Map<string, Uint8Array>();
  const sha256 = (bytes: Uint8Array) => createHash("sha256").update(bytes).digest("hex");
  function shard(id: string, schema: string, records: unknown[]) {
    const raw = Buffer.from(JSON.stringify({ schema, schemaVersion: 1, dataVersion: version, records }));
    const compressed = gzipSync(raw);
    const url = `${id}.json.gz`;
    files.set(`${dir}/${url}`, compressed);
    return {
      id, url, bytes: compressed.length, uncompressedBytes: raw.length,
      sha256: sha256(compressed), jsonSha256: sha256(raw), encoding: "gzip", count: records.length,
    };
  }
  const entries = shard("entry", "atlas-entry-shard", rows.map(({ s, l, g }) => ({
    slug: s, kind: "article", entry: { lemma: l, url_slug: s, gloss: g },
    renderContext: { componentLinks: [], practiceLevels: [] },
  })));
  const articles = shard("article", "atlas-search-article-shard", rows);
  files.set("current.json", Buffer.from(JSON.stringify({
    schema: "atlas-current", schemaVersion: 1, dataVersion: version, manifestUrl: `${dir}/manifest.json`,
  })));
  files.set(`${dir}/manifest.json`, Buffer.from(JSON.stringify({
    schema: "atlas-runtime-manifest", schemaVersion: 1, dataVersion: version,
    entries: { tree: { shardId: "entry" }, shards: { entry: entries } },
    search: {
      articles: { tree: { shardId: "article" }, shards: { article: articles } },
      aliases: { tree: {}, shards: {} },
    },
    decks: { levels: {} },
  })));
  return createNodeHttpAtlasDataSource(async (url) => {
    const bytes = files.get(url);
    if (!bytes) throw new Error(`Fixture is missing ${url}`);
    return bytes;
  }, { assetBaseUrl: "" });
}

test.each(["HTTP", "SQLite"])("%s readers keep unlabelled Ukrainian prose out of entries and search rows", async (reader) => {
  const dir = mkdtempSync(resolve(tmpdir(), "atlas-unsourced-test-"));
  try {
    const sources = [];
    if (reader === "HTTP") {
      sources.push(httpSource());
    } else {
      const dbPath = resolve(dir, "atlas.db");
      copyFileSync(resolve("../tests/fixtures/atlas/runtime_shards_fixture.db"), dbPath);
      const db = new Database(dbPath);
      try {
        for (const { s, g } of rows) {
          db.prepare("UPDATE articles SET gloss = ? WHERE slug = ?").run(g, s);
          db.prepare("UPDATE article_payloads SET payload_json = json_set(payload_json, '$.gloss', ?) WHERE slug = ?").run(g, s);
        }
      } finally {
        db.close();
      }
      vi.stubEnv("ATLAS_DB_PATH", dbPath);
      resetSqliteAtlasDataSourceCachesForTests();
      sources.push(new SqliteAtlasDataSource({ searchArtifactsDir: dir }));
      writeFileSync(resolve(dir, "lexicon-search-index.json"), JSON.stringify(rows));
      writeFileSync(resolve(dir, "lexicon-search-aliases.json"), "[]");
      sources.push(new SqliteAtlasDataSource({ searchArtifactsDir: dir }));
    }

    for (const source of sources) {
      for (const [index, gloss] of [null, english, note, bilingual].entries()) {
        const { s, l } = rows[index]!;
        expect(await source.getEntry(s)).toMatchObject({ kind: "entry", record: { entry: { gloss } } });
        expect((await source.search(l)).results[0]?.article).toMatchObject({ s, g: gloss });
      }
      expect((await source.search("trustworthy")).results[0]?.article.s).toBe("достовірний");
      expect((await source.search("clockwork")).results[0]?.article.s).toBe("вид");
      expect((await source.search("spongia")).results.map((result) => result.article.s)).not.toContain("прапор");
    }
  } finally {
    vi.unstubAllEnvs();
    resetSqliteAtlasDataSourceCachesForTests();
    rmSync(dir, { recursive: true, force: true });
  }
});
