/**
 * Site-wide `/search/` page (#12984).
 *
 * Page items (tracks, lessons, readings) are built into the page and filtered
 * synchronously on the client with no network requests. Word Atlas navigation
 * is provided via A–Я browse letter links (/lexicon/browse/?letter=…).
 */
export interface SiteSearchItem {
  title: string;
  href: string;
  type: string;
  track: string;
  text: string;
}

export const PAGE_RESULT_LIMIT = 24;
export const SUGGESTED_LIMIT = 9;

const SEARCH_I18N = {
  en: {
    resultsFor: "Results for",
    suggested: "Suggested Pages",
    match: "match",
    matches: "matches",
    matchesInIndex: "in the static learner index.",
    noPagesMatched: "No pages matched this query.",
    hint: "Start with a broad query or use the shortcuts.",
  },
  uk: {
    resultsFor: "Результати для",
    suggested: "Рекомендовані сторінки",
    match: "збіг",
    matches: "збігів",
    matchesInIndex: "у статичному покажчику курсу.",
    noPagesMatched: "Немає сторінок за цим запитом.",
    hint: "Почніть із загального запиту або скористайтеся посиланнями.",
  },
} as const;

const normalizePageText = (value: unknown) => String(value ?? "").toLocaleLowerCase("uk");

/** Substring match over the page items built into `/search/`. */
export function matchPages(items: SiteSearchItem[], query: string, limit = PAGE_RESULT_LIMIT): SiteSearchItem[] {
  const q = normalizePageText(query).trim();
  if (!q) return [];
  return items
    .filter((item) => normalizePageText(`${item.title} ${item.text} ${item.type} ${item.track}`).includes(q))
    .slice(0, limit);
}

const escapeHtml = (value: unknown) =>
  String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

function readSearchItems(root: HTMLElement): SiteSearchItem[] | null {
  const json = root.querySelector("[data-search-items]")?.textContent;
  if (!json) return null;

  let items: unknown;
  try {
    items = JSON.parse(json);
  } catch {
    return null;
  }
  if (!Array.isArray(items) || !items.length) return null;
  const valid = items.every((item) =>
    typeof item?.title === "string" && item.title.trim() &&
    typeof item.href === "string" && item.href.trim() &&
    typeof item.type === "string" &&
    typeof item.track === "string" &&
    typeof item.text === "string"
  );
  return valid ? items : null;
}

/** Bind the `/search/` page to filter inline course, lesson, and reading items without network fetches. */
export function initSiteSearch(root: HTMLElement | null): void {
  if (!root) return;
  const input = root.querySelector<HTMLInputElement>("#course-search");
  const form = root.querySelector("form");
  const results = root.querySelector<HTMLElement>("[data-search-results]");
  const count = root.querySelector<HTMLElement>("[data-search-count]");
  const heading = root.querySelector<HTMLElement>("[data-search-heading]");
  const empty = root.querySelector<HTMLElement>("[data-search-empty]");
  const error = root.querySelector<HTMLElement>("[data-search-error]");
  const loading = root.querySelector<HTMLElement>("[data-search-loading]");
  if (!results || !count || !heading || !empty || !error || !loading) return;

  const items = readSearchItems(root);
  const params = new URLSearchParams(window.location.search);
  const strings = () => SEARCH_I18N[document.documentElement.dataset.chromeLocale === "uk" ? "uk" : "en"];

  const paint = (query: string, matches: SiteSearchItem[]) => {
    const s = strings();
    const q = query.trim();
    loading.hidden = true;
    empty.hidden = matches.length !== 0 || !q;
    heading.textContent = q ? `${s.resultsFor} "${query}"` : s.suggested;
    count.textContent = matches.length
      ? `${matches.length} ${matches.length === 1 ? s.match : s.matches} ${s.matchesInIndex}`
      : q
        ? s.noPagesMatched
        : s.hint;
    results.innerHTML = matches
      .map(
        (item) =>
          `<a href="${escapeHtml(item.href)}"><span>${escapeHtml(item.type)} · ${escapeHtml(item.track)}</span><strong>${escapeHtml(item.title)}</strong></a>`,
      )
      .join("");
  };

  const render = (query: string) => {
    if (!items || params.get("state") === "error") {
      error.hidden = false;
      loading.hidden = true;
      empty.hidden = true;
      heading.textContent = "";
      count.textContent = "";
      results.replaceChildren();
      return;
    }
    error.hidden = true;
    if (!query.trim()) {
      paint(query, items.slice(0, SUGGESTED_LIMIT));
      return;
    }
    paint(query, matchPages(items, query));
  };

  if (input) {
    input.value = params.get("q") || "";
    input.addEventListener("input", () => render(input.value));
  }
  form?.addEventListener("submit", (event) => {
    event.preventDefault();
    const query = input?.value || "";
    window.history.replaceState(null, "", query ? `/search/?q=${encodeURIComponent(query)}` : "/search/");
    render(query);
  });
  render(input?.value || "");
}
