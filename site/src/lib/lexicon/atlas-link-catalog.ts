import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import searchAliases from "../../data/lexicon-search-aliases.json";
import searchArticles from "../../data/lexicon-search-index.json";
import {
  buildAtlasLinkCatalogFromSearchRows,
  type AtlasLinkCatalogOverlay,
  type AtlasSearchAliasRow,
  type AtlasSearchArticleRow,
} from "./word-atlas-article-model";

/** Process-wide catalog shared by every prerendered Word Atlas article. */
export const atlasLinkCatalog = buildAtlasLinkCatalogFromSearchRows(
  searchArticles as AtlasSearchArticleRow[],
  searchAliases as AtlasSearchAliasRow[],
);

interface DiscoveryExclusionsPolicy {
  schema?: unknown;
  schemaVersion?: unknown;
  exclusions?: unknown;
}

function readDiscoveryExclusionSlugs(): string[] {
  const candidates = [
    resolve(process.cwd(), "../registry/lexicon/atlas-discovery-exclusions.json"),
    resolve(process.cwd(), "registry/lexicon/atlas-discovery-exclusions.json"),
  ];
  const policyPath = candidates.find((candidate) => existsSync(candidate));
  if (!policyPath) {
    throw new Error(
      `Missing Atlas discovery exclusions policy (checked ${candidates.join(", ")})`,
    );
  }
  const policy = JSON.parse(readFileSync(policyPath, "utf8")) as DiscoveryExclusionsPolicy;
  if (
    policy.schema !== "atlas-discovery-exclusions" ||
    policy.schemaVersion !== 1 ||
    !Array.isArray(policy.exclusions)
  ) {
    throw new Error(`Invalid Atlas discovery exclusions schema at ${policyPath}`);
  }
  const slugs = new Set<string>();
  for (const record of policy.exclusions) {
    const slug =
      record && typeof record === "object" && "slug" in record
        ? (record as { slug?: unknown }).slug
        : undefined;
    if (typeof slug !== "string" || !slug.trim()) {
      throw new Error(`Incomplete Atlas discovery exclusion entry at ${policyPath}`);
    }
    slugs.add(slug.trim());
  }
  return [...slugs].sort();
}

/**
 * Build-time overlay passed to `WordAtlasClientShell` so raw runtime shards keep
 * discovery exclusions and gerund-parent backlinks without publishing search JSON.
 */
export function loadAtlasClientLinkCatalogOverlay(): AtlasLinkCatalogOverlay {
  const gerundParents: Record<string, string> = {};
  for (const row of searchArticles as AtlasSearchArticleRow[]) {
    const parent = typeof row.p === "string" ? row.p.trim() : "";
    if (parent) {
      gerundParents[row.s] = parent;
    }
  }
  return {
    excludedSlugs: readDiscoveryExclusionSlugs(),
    gerundParents,
  };
}
