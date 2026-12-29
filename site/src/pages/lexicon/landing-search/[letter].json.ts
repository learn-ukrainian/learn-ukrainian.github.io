import type { APIRoute, GetStaticPaths } from "astro";
import { landingEntriesByLetter } from "../../../lib/lexicon/search.ts";
import { landingEntries } from "../landing-search.json.ts";

export const prerender = true;

export const getStaticPaths: GetStaticPaths = () =>
  [...landingEntriesByLetter(landingEntries())].map(([letter, entries]) => ({ params: { letter }, props: { entries } }));

export const GET: APIRoute = ({ props }) => Response.json(props.entries);
