// @vitest-environment happy-dom

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { gunzipSync, gzipSync } from "node:zlib";
import { afterEach, describe, expect, test, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createElement } from "react";
import {
  createFileAtlasFetch,
  createNodeHttpAtlasDataSource,
} from "@site/src/lib/lexicon/http-atlas-node";
import { parseLexiconArticleSlug } from "@site/src/lib/lexicon/atlas-lexicon-path";
import {
  analyticsClassForState,
  loadAtlasClientShellEntry,
} from "@site/src/lib/lexicon/word-atlas-client-shell";
import { reportAtlasShellAnalytics } from "@site/src/lib/lexicon/atlas-shell-analytics";
import { AtlasDataSourceError } from "@site/src/lib/lexicon/atlas-data-source";
import {
  applyAtlasLinkCatalogOverlay,
  buildAtlasLinkCatalogFromSearchRows,
  buildAtlasLinkResolver,
  buildGerundLinks,
  buildWordAtlasArticleView,
} from "@site/src/lib/lexicon/word-atlas-article-model";
import { loadAtlasClientLinkCatalogOverlay } from "@site/src/lib/lexicon/atlas-link-catalog";
import WordAtlasClientShell from "@site/src/lexicon/WordAtlasClientShell";

const fixtureRuntimeTree = resolve(
  process.cwd(),
  "../tests/fixtures/atlas/runtime-tree",
);
const assetRoot = resolve(fixtureRuntimeTree, "atlas");

function fixtureHttpSource() {
  // File fetch already roots at runtime-tree/atlas/; leave assetBaseUrl empty
  // so HttpAtlasDataSource requests `current.json` not `atlas/current.json`.
  return createNodeHttpAtlasDataSource(createFileAtlasFetch(fixtureRuntimeTree), {
    pointerTtlMs: 0,
  });
}

/** Browser-shaped fetch over the committed F006 fixture tree. */
function fixtureFetchImpl(overrides?: {
  corruptShard?: boolean;
  failUrls?: RegExp;
  failOnceUrls?: RegExp;
  searchArticleGlossOverrides?: Record<string, string>;
}): typeof fetch {
  let failOnceTripped = false;
  const patchedFiles = new Map<string, Buffer>();
  if (overrides?.searchArticleGlossOverrides) {
    const current = JSON.parse(readFileSync(resolve(assetRoot, "current.json"), "utf8")) as {
      manifestUrl: string;
    };
    const manifestRel = current.manifestUrl;
    const versionDir = manifestRel.slice(0, manifestRel.lastIndexOf("/"));
    const manifest = JSON.parse(readFileSync(resolve(assetRoot, manifestRel), "utf8")) as {
      search: {
        articles: {
          shards: Record<
            string,
            { url: string; bytes: number; uncompressedBytes: number; sha256: string; jsonSha256: string }
          >;
        };
      };
    };
    for (const descriptor of Object.values(manifest.search.articles.shards)) {
      const shardRel = `${versionDir}/${descriptor.url}`;
      const raw = gunzipSync(readFileSync(resolve(assetRoot, shardRel)));
      const payload = JSON.parse(raw.toString("utf8")) as {
        records: Array<{ s: string; g?: string | null }>;
      };
      let changed = false;
      for (const row of payload.records) {
        if (Object.hasOwn(overrides.searchArticleGlossOverrides, row.s)) {
          row.g = overrides.searchArticleGlossOverrides[row.s];
          changed = true;
        }
      }
      if (!changed) continue;
      const nextRaw = Buffer.from(JSON.stringify(payload), "utf8");
      const nextGz = gzipSync(nextRaw);
      descriptor.bytes = nextGz.length;
      descriptor.uncompressedBytes = nextRaw.length;
      descriptor.sha256 = createHash("sha256").update(nextGz).digest("hex");
      descriptor.jsonSha256 = createHash("sha256").update(nextRaw).digest("hex");
      patchedFiles.set(shardRel, nextGz);
    }
    patchedFiles.set(manifestRel, Buffer.from(JSON.stringify(manifest), "utf8"));
  }
  return (async (input: RequestInfo | URL) => {
    const url = String(input);
    const path = url.replace(/^https?:\/\/[^/]+/, "");
    if (overrides?.failUrls?.test(path)) {
      throw new TypeError(`network down: ${path}`);
    }
    if (overrides?.failOnceUrls?.test(path) && !failOnceTripped) {
      failOnceTripped = true;
      throw new TypeError(`transient network: ${path}`);
    }
    const relative = path.replace(/^\/atlas\//, "");
    const filePath = resolve(assetRoot, relative);
    let body: Buffer;
    if (patchedFiles.has(relative)) {
      body = patchedFiles.get(relative)!;
    } else {
      try {
        body = readFileSync(filePath);
      } catch {
        return new Response("missing", { status: 404 });
      }
    }
    if (overrides?.corruptShard && relative.includes("/entries/") && relative.endsWith(".json.gz")) {
      // Truncate so gunzip / integrity checks fail.
      body = body.subarray(0, Math.min(32, body.length));
    }
    return new Response(new Uint8Array(body), {
      status: 200,
      headers: { "content-type": "application/octet-stream" },
    });
  }) as typeof fetch;
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  document.title = "";
  delete document.documentElement.dataset.atlasShell;
});

describe("parseLexiconArticleSlug", () => {
  test("matches trailing-slash and Cyrillic-encoded forms", () => {
    expect(parseLexiconArticleSlug("/lexicon/прапор/")).toBe("прапор");
    expect(parseLexiconArticleSlug("/lexicon/%D0%BF%D1%80%D0%B0%D0%BF%D0%BE%D1%80/")).toBe(
      "прапор",
    );
    expect(parseLexiconArticleSlug("/lexicon/прапор")).toBe("прапор");
    expect(parseLexiconArticleSlug("/base/lexicon/прапор/", "/base/")).toBe("прапор");
  });

  test("rejects non-article lexicon paths", () => {
    expect(parseLexiconArticleSlug("/lexicon/")).toBeNull();
    expect(parseLexiconArticleSlug("/lexicon/browse/")).toBe("browse"); // article-shaped; real browse is prerendered
    expect(parseLexiconArticleSlug("/a1/")).toBeNull();
    expect(parseLexiconArticleSlug("/404/")).toBeNull();
  });
});

describe("loadAtlasClientShellEntry (fixture tree)", () => {
  test("loading→ready for a known fixture slug", async () => {
    const source = fixtureHttpSource();
    const state = await loadAtlasClientShellEntry("прапор", source);
    expect(state.status).toBe("ready");
    if (state.status === "ready") {
      expect(state.record.entry.lemma).toBe("прапор");
      expect(analyticsClassForState(state)).toBe("atlas_tail_rendered");
    }
  });

  test("not_found for an unknown slug", async () => {
    const source = fixtureHttpSource();
    const state = await loadAtlasClientShellEntry("немає-такого-слова-xyz", source);
    expect(state).toEqual({ status: "not_found", slug: "немає-такого-слова-xyz" });
    expect(analyticsClassForState(state)).toBe("atlas_not_found");
  });

  test("corrupt when shard integrity fails", async () => {
    const fetchBytes = createFileAtlasFetch(fixtureRuntimeTree);
    const wrapping: typeof fetchBytes = async (url) => {
      const bytes = await fetchBytes(url);
      if (url.includes("/entries/") && url.endsWith(".json.gz")) {
        return bytes.subarray(0, 24);
      }
      return bytes;
    };
    const source = createNodeHttpAtlasDataSource(wrapping, {
      pointerTtlMs: 0,
    });
    const state = await loadAtlasClientShellEntry("прапор", source);
    expect(state.status).toBe("corrupt");
    expect(analyticsClassForState(state)).toBe("atlas_fetch_failed");
  });

  test("network_error maps unavailable failures", async () => {
    const source = {
      async getEntry() {
        throw new AtlasDataSourceError("unavailable", "offline");
      },
      async search() {
        throw new Error("unused");
      },
      async getDeck() {
        throw new Error("unused");
      },
    };
    const state = await loadAtlasClientShellEntry("прапор", source);
    expect(state.status).toBe("network_error");
    expect(analyticsClassForState(state)).toBe("atlas_fetch_failed");
  });
});

describe("reportAtlasShellAnalytics", () => {
  test("success overrides path+title once and emits classification event", () => {
    const calls: unknown[] = [];
    reportAtlasShellAnalytics({
      classification: "atlas_tail_rendered",
      slug: "прапор",
      lemma: "прапор",
      goatcounter: {
        count: (vars) => {
          calls.push(vars);
        },
      },
    });
    expect(document.title).toContain("прапор");
    expect(calls).toEqual([
      { path: "/lexicon/прапор/", title: "прапор" },
      { path: "atlas_tail_rendered", title: "прапор", event: true },
    ]);
  });

  test("failures emit classification event only", () => {
    const calls: unknown[] = [];
    reportAtlasShellAnalytics({
      classification: "atlas_not_found",
      slug: "немає",
      goatcounter: {
        count: (vars) => {
          calls.push(vars);
        },
      },
    });
    expect(calls).toEqual([{ path: "atlas_not_found", title: "немає", event: true }]);
  });
});

const linkCatalogSettled = () =>
  waitFor(() =>
    expect(document.querySelector("[data-atlas-client-article]")).toHaveAttribute(
      "data-atlas-link-catalog",
      "ready",
    ),
  );

function render404BootDocument() {
  const source = readFileSync(resolve(process.cwd(), "src/pages/404.astro"), "utf8");
  const boot = source.slice(
    source.indexOf('<div data-atlas-shell-boot hidden>'),
    source.indexOf('<div data-atlas-client-shell>'),
  );
  expect(boot).toContain('data-word-atlas-state="loading"');
  return render(createElement("div", {
    dangerouslySetInnerHTML: { __html: boot },
  }));
}

describe("404 boot handover", () => {
  test("preserves the hidden no-JS fallback and accessible pre-mount loading state", () => {
    const boot = render404BootDocument();
    const placeholder = boot.container.querySelector("[data-atlas-shell-boot]");
    expect(placeholder).toHaveAttribute("hidden");
    expect(boot.container.querySelector('[data-word-atlas-state="loading"]')).toHaveAttribute("aria-busy", "true");
    placeholder?.removeAttribute("hidden");
    expect(screen.getByRole("status")).toHaveAttribute("data-word-atlas-state", "loading");
  });

  test("boot-to-ready retires every loading marker after the real boot DOM mounts", async () => {
    const boot = render404BootDocument();
    boot.container.querySelector("[data-atlas-shell-boot]")?.removeAttribute("hidden");
    render(createElement(WordAtlasClientShell, {
      pathname: "/lexicon/прапор/",
      assetBaseUrl: "/atlas",
      fetchImpl: fixtureFetchImpl(),
    }));
    expect(screen.getByRole("status")).toHaveAttribute("aria-busy", "true");
    await waitFor(() => expect(document.querySelector("[data-word-atlas]")).toBeTruthy());
    expect(document.querySelectorAll("[data-word-atlas-state]")).toHaveLength(0);
    await linkCatalogSettled();
  });

  test.each([
    { status: "not_found", slug: "немає-такого-xyz", overrides: {} },
    { status: "corrupt", slug: "прапор", overrides: { corruptShard: true } },
    { status: "network_error", slug: "прапор", overrides: { failUrls: /current\.json$/ } },
  ])("$status replaces boot loading with one accessible terminal state", async ({ status, slug, overrides }) => {
    render404BootDocument();
    render(createElement(WordAtlasClientShell, {
      pathname: `/lexicon/${slug}/`,
      assetBaseUrl: "/atlas",
      fetchImpl: fixtureFetchImpl(overrides),
    }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveAttribute("data-word-atlas-state", status));
    expect(document.querySelectorAll('[data-word-atlas-state="loading"]')).toHaveLength(0);
    expect(document.querySelectorAll("[data-word-atlas-state]")).toHaveLength(1);
    expect(document.querySelector("[data-word-atlas]")).toBeNull();
  });

  test("nonlexicon 404 preserves the untouched hidden boot fallback", () => {
    const boot = render404BootDocument();
    const before = boot.container.innerHTML;
    const fetchImpl = vi.fn<typeof fetch>();
    const view = render(createElement(WordAtlasClientShell, { pathname: "/missing/", fetchImpl }));
    expect(view.container).toBeEmptyDOMElement();
    expect(boot.container.innerHTML).toBe(before);
    expect(document.documentElement).not.toHaveAttribute("data-atlas-shell");
    expect(fetchImpl).not.toHaveBeenCalled();
  });
});

describe("WordAtlasClientShell React mount", () => {
  test("renders fixture article via stubbed fetch", async () => {
    render(
      createElement(WordAtlasClientShell, {
        pathname: "/lexicon/прапор/",
        assetBaseUrl: "/atlas",
        fetchImpl: fixtureFetchImpl(),
      }),
    );
    expect(screen.getByRole("status")).toHaveAttribute("data-word-atlas-state", "loading");
    await waitFor(() => {
      expect(document.querySelector("[data-word-atlas]")).toBeTruthy();
    });
    expect(document.body.textContent).toContain("прапор");
    await linkCatalogSettled();
  });

  test("shows слово не знайдено for missing slug", async () => {
    render(
      createElement(WordAtlasClientShell, {
        pathname: "/lexicon/немає-такого-xyz/",
        assetBaseUrl: "/atlas",
        fetchImpl: fixtureFetchImpl(),
      }),
    );
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveAttribute("data-word-atlas-state", "not_found");
    });
    expect(screen.getByRole("heading", { level: 1 }).textContent).toMatch(/Слово не знайдено/i);
  });

  test("shows corrupt state for truncated shard", async () => {
    render(
      createElement(WordAtlasClientShell, {
        pathname: "/lexicon/прапор/",
        assetBaseUrl: "/atlas",
        fetchImpl: fixtureFetchImpl({ corruptShard: true }),
      }),
    );
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveAttribute("data-word-atlas-state", "corrupt");
    });
    expect(screen.getByRole("heading", { level: 1 }).textContent).toMatch(/пошкоджен/i);
  });

  test("network fail → retry shows pending loading until the held response completes, then recovers", async () => {
    // Hold every request issued after the user clicks retry, so the pending
    // state is observed deterministically instead of racing an immediate fetch
    // (an immediate response lets the recovered article, with its own status
    // regions, replace the loading marker before the click promise settles).
    const fixtureFetch = fixtureFetchImpl({ failOnceUrls: /current\.json$/ });
    let retryClicked = false;
    let releaseRetry!: () => void;
    const retryHeld = new Promise<void>((resolveHeld) => {
      releaseRetry = resolveHeld;
    });
    const fetchImpl = (async (input: RequestInfo | URL, init?: RequestInit) => {
      if (retryClicked) await retryHeld;
      return fixtureFetch(input, init);
    }) as typeof fetch;
    const user = userEvent.setup();
    render404BootDocument();
    render(
      createElement(WordAtlasClientShell, {
        pathname: "/lexicon/прапор/",
        assetBaseUrl: "/atlas",
        fetchImpl,
      }),
    );
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveAttribute("data-word-atlas-state", "network_error");
    });
    expect(document.querySelectorAll('[data-word-atlas-state="loading"]')).toHaveLength(0);
    retryClicked = true;
    await user.click(screen.getByRole("button", { name: /Спробувати знову/i }));
    // Pending: exactly one loading status, no alert, no recovered article.
    expect(screen.getByRole("status")).toHaveAttribute("data-word-atlas-state", "loading");
    expect(document.querySelectorAll("[data-word-atlas-state]")).toHaveLength(1);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(document.querySelector("[data-word-atlas]")).toBeNull();
    releaseRetry();
    await waitFor(() => {
      expect(document.querySelector("[data-word-atlas]")).toBeTruthy();
    });
    expect(document.querySelectorAll("[data-word-atlas-state]")).toHaveLength(0);
    await linkCatalogSettled();
  });

  test("not_found resolves from HttpAtlasDataSource without requesting removed search endpoints", async () => {
    const requested: string[] = [];
    const baseFetch = fixtureFetchImpl();
    const fetchImpl = (async (input: RequestInfo | URL, init?: RequestInit) => {
      requested.push(String(input));
      return baseFetch(input, init);
    }) as typeof fetch;

    render(
      createElement(WordAtlasClientShell, {
        pathname: "/lexicon/неіснуючесловоxyzqqq/",
        assetBaseUrl: "/atlas",
        fetchImpl,
      }),
    );
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveAttribute("data-word-atlas-state", "not_found");
    });
    expect(screen.getByRole("heading", { level: 1 }).textContent).toMatch(/Word not found|Слово не знайдено/);
    expect(requested.some((url) => url.includes("search-index.json") || url.includes("search-aliases.json"))).toBe(false);
    expect(screen.getByRole("link", { name: /Browse A–Z|Перегляд А–Я/ })).toHaveAttribute("href", "/lexicon/browse/");
  });

  test("mounted word article renders before its link catalog, then loads it from pinned runtime without search controls or /lexicon/search fetches", async () => {
    // Defect class: the article's first paint waits on the whole-runtime link
    // catalog (every search shard), so a slow catalog hides a readable article.
    // Search shards are held until the article has rendered without them.
    const requested: string[] = [];
    let releaseSearch!: () => void;
    const searchHeld = new Promise<void>((resolveHeld) => {
      releaseSearch = resolveHeld;
    });
    const baseFetch = fixtureFetchImpl({
      searchArticleGlossOverrides: {
        "доконаний": "1. Дієпр. пас. мин. ч. до прапор.",
      },
    });
    const fetchImpl = (async (input: RequestInfo | URL, init?: RequestInit) => {
      requested.push(String(input));
      if (String(input).includes("/search/")) await searchHeld;
      return baseFetch(input, init);
    }) as typeof fetch;
    const view = render(
      createElement(WordAtlasClientShell, {
        pathname: "/lexicon/прапор/",
        assetBaseUrl: "/atlas",
        linkCatalogOverlay: {
          excludedSlugs: ["іване"],
          gerundParents: { "файний": "прапор", "іване": "прапор" },
        },
        fetchImpl,
      }),
    );
    await waitFor(() => {
      expect(view.container.querySelector("[data-word-atlas]")).not.toBeNull();
    });
    expect(view.container.querySelector("[data-word-atlas-state]")).toBeNull();
    expect(view.container.querySelector("[data-atlas-client-article]")).toHaveAttribute(
      "data-atlas-link-catalog",
      "loading",
    );
    expect(view.container.querySelector('a[href="/lexicon/файний"]')).toBeNull();
    await waitFor(() => {
      expect(requested.some((url) => url.includes("/atlas/versions/") && url.includes("/search/"))).toBe(true);
    });
    releaseSearch();
    await linkCatalogSettled();
    expect(view.container.querySelector("[data-atlas-typeahead]")).toBeNull();
    expect(requested.some((url) => url.includes("search-index.json") || url.includes("search-aliases.json"))).toBe(false);
    // Gerund overlay applied inside mounted WordAtlasClientShell renders backlink to файний,
    // while discovery-excluded іване is withheld even though it also names прапор as parent.
    expect(view.container.querySelector('a[href="/lexicon/файний"]')).not.toBeNull();
    expect(view.container.querySelector('a[href="/lexicon/іване"]')).toBeNull();
    // Defect class: numbered sense gloss drops the participle backlink.
    expect(view.container.querySelector('a[href="/lexicon/доконаний"]')).not.toBeNull();

    // Verify the runtime-derived link catalog resolves cross-word links, aspect partners,
    // discovery exclusions, and gerund-parent backlinks via applyAtlasLinkCatalogOverlay.
    const source = fixtureHttpSource();
    const { articles, aliases } = await source.getLinkCatalogRows();
    const projected = applyAtlasLinkCatalogOverlay(
      articles,
      [...aliases, { a: "файний-аліас", s: "файний", h: "файний", k: "form" }],
      {
        excludedSlugs: ["файний"],
        gerundParents: { "вид": "прапор" },
      },
    );
    expect(projected.articles.some((row) => row.s === "файний")).toBe(false);
    expect(projected.aliases.some((row) => row.s === "файний")).toBe(false);
    const projectedCatalog = buildAtlasLinkCatalogFromSearchRows(projected.articles, projected.aliases);
    const projectedResolver = buildAtlasLinkResolver(projectedCatalog);
    expect(projectedResolver.resolve("файний")).toBeNull();
    expect(projectedResolver.resolve("файний-аліас")).toBeNull();
    expect(projectedResolver.resolveSlug("файний", "прапор")).toBeNull();
    expect(buildGerundLinks(projectedCatalog, projectedResolver, "прапор")).toEqual([
      { lemma: "вид", slug: "вид" },
    ]);

    // Verify build-time overlay loader reads real discovery exclusions and gerund parents.
    const buildOverlay = loadAtlasClientLinkCatalogOverlay();
    expect(buildOverlay.excludedSlugs).toContain("жорский-диск");
    expect(buildOverlay.excludedSlugs).toContain("дієслово-зв-язка");
    expect(buildOverlay.gerundParents["кажучи"]).toBe("казати");

    const catalog = buildAtlasLinkCatalogFromSearchRows(articles, aliases);
    const resolver = buildAtlasLinkResolver(catalog);
    expect(resolver.resolve("прапор")).toBe("прапор");
    expect(resolver.resolveSlug("вид", "прапор")).toBe("вид");
    const entryRes = await source.getEntry("прапор");
    const partnerRes = await source.getEntry("вид");
    expect(entryRes.kind).toBe("entry");
    expect(partnerRes.kind).toBe("entry");
    if (entryRes.kind === "entry" && partnerRes.kind === "entry") {
      const verbRecord = {
        ...entryRes.record,
        entry: {
          ...entryRes.record.entry,
          enrichment: {
            ...(entryRes.record.entry.enrichment ?? {}),
            verb_pedagogy: { aspect_partner: { lemma: "вид", url_slug: "вид" } },
          },
        },
        partnerRecord: {
          ...partnerRes.record,
          entry: {
            ...partnerRes.record.entry,
            enrichment: {
              ...(partnerRes.record.entry.enrichment ?? {}),
              morphology: {
                paradigm: {
                  kind: "verb" as const,
                  infinitive: "вид",
                  present: { "1sg": "вижу" },
                },
              },
            },
          },
        },
      };
      const articleView = buildWordAtlasArticleView(
        verbRecord,
        "2026-01-01",
        "v1",
        catalog,
        verbRecord.partnerRecord,
      );
      expect(articleView.hasAspectPartner).toBe(true);
      expect(articleView.resolvedAspectPartnerSlug).toBe("вид");
      expect(articleView.atlasLinkTargetForText("файний")).toBe("файний");
    }
  });
});
