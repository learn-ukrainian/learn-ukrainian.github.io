import type { APIRoute } from "astro";
import { readSelectedArtifactJson } from "../../lib/lexicon/atlas-artifact-selection.mjs";
import { isSearchRow, isLandingSlug, type LandingEntry } from "../../lib/lexicon/search.ts";
import { withholdUnsourcedDescription } from "../../lib/lexicon/unsourced-description.ts";

export const prerender = true;

/** Every row of the landing search, in the order the ranking uses to settle ties. */
export function landingEntries(): LandingEntry[] {
  const read = (name: string) => readSelectedArtifactJson(name, process.cwd());
  const rows = read("lexicon-search-index.json");
  const { total, discoveryExclusions } = read("lexicon-browse-meta.json");
  if (!Array.isArray(rows) || !rows.length || rows.length !== total ||
      discoveryExclusions?.schema !== "atlas-discovery-exclusions.v1" ||
      !Array.isArray(discoveryExclusions.slugs) ||
      !discoveryExclusions.slugs.every((s: unknown) => typeof s === "string" && isLandingSlug(s))) {
    throw new Error("Invalid Atlas search population or discovery exclusions");
  }

  // The pinned generator already applies these holds. The committed index can still contain them.
  const excluded = new Set(discoveryExclusions.slugs);
  const seen = new Set<string>();
  const entries: LandingEntry[] = [];
  for (const row of rows) {
    if (!isSearchRow(row) || !row.l.trim() || !row.r?.trim() || !isLandingSlug(row.s) || seen.has(row.s)) {
      throw new Error("Invalid or duplicate Atlas search target");
    }
    seen.add(row.s);
    if (excluded.has(row.s)) continue;
    const gloss = withholdUnsourcedDescription(row.g);
    const entry: LandingEntry = [row.l, row.r, gloss && /[a-z]/i.test(gloss) ? gloss : null];
    if (row.s !== row.l) entry.push(row.s);
    entries.push(entry);
  }
  return entries;
}

export const GET: APIRoute = () => Response.json(landingEntries());
