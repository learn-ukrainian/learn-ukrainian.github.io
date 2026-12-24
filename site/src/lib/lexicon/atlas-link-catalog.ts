import browseMeta from "../../data/lexicon-browse-meta.json";
import searchAliases from "../../data/lexicon-search-aliases.json";
import searchArticles from "../../data/lexicon-search-index.json";
import {
  buildAtlasLinkCatalogFromSearchRows,
  participleParents,
  type AtlasLinkCatalogOverlay,
  type AtlasSearchAliasRow,
  type AtlasSearchArticleRow,
} from "./word-atlas-article-model";

/** Process-wide catalog shared by every prerendered Word Atlas article. */
export const atlasLinkCatalog = buildAtlasLinkCatalogFromSearchRows(
  searchArticles as AtlasSearchArticleRow[],
  searchAliases as AtlasSearchAliasRow[],
);

interface DiscoveryExclusionsProjection {
  schema?: unknown;
  slugs?: unknown;
}

function readDiscoveryExclusionSlugs(): string[] {
  const projection = (
    browseMeta as { discoveryExclusions?: DiscoveryExclusionsProjection }
  ).discoveryExclusions;
  if (
    !projection ||
    projection.schema !== "atlas-discovery-exclusions.v1" ||
    !Array.isArray(projection.slugs)
  ) {
    throw new Error(
      "Missing or invalid discoveryExclusions projection in lexicon-browse-meta.json",
    );
  }
  const slugs = new Set<string>();
  for (const slug of projection.slugs) {
    if (typeof slug !== "string" || !slug.trim()) {
      throw new Error(
        "Invalid discoveryExclusions slug entry in lexicon-browse-meta.json",
      );
    }
    slugs.add(slug.trim());
  }
  return [...slugs].sort();
}

/**
 * Build-time overlay passed to `WordAtlasClientShell`: the discovery exclusions and the
 * gerund and participle parents that the published headword list does not carry.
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
    participleParents: participleParents(atlasLinkCatalog),
  };
}
