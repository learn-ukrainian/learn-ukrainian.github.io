// @vitest-environment node
/**
 * #12984 — site search and chrome promises.
 *
 * Defect classes: site search reads only a truncated slice of the Word Atlas,
 * the site chrome has no route to /search/, and the search empty state points
 * at the retired /etymology/ page.
 */
import { afterAll, describe, expect, test } from "vitest";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { Window } from "happy-dom";
import CourseLayout from "../../layouts/CourseLayout.astro";
import { CHROME_STRINGS } from "../../lib/i18n/chrome";
import { matchPages, type SiteSearchItem } from "../../lib/site-search";

describe("site search filters inline course, lesson, and reading items without network fetches", () => {
  const items: SiteSearchItem[] = [
    { title: "A1 · Beginner Ukrainian", href: "/a1/", type: "Core track", track: "A1", text: "alphabet greetings gender" },
    { title: "Колядки та щедрівки", href: "/folk/koliadky-shchedrivky/", type: "Seminar lesson", track: "FOLK", text: "winter songs" },
  ];

  test("matches Ukrainian and English queries case-insensitively without fetching search data", () => {
    expect(matchPages(items, "gender").map((item) => item.href)).toEqual(["/a1/"]);
    expect(matchPages(items, "КОЛЯДКИ").map((item) => item.href)).toEqual(["/folk/koliadky-shchedrivky/"]);
    expect(matchPages(items, "   ")).toEqual([]);
  });
});

describe("site chrome links to search", () => {
  const windows: Window[] = [];
  afterAll(async () => {
    await Promise.all(windows.map((window) => window.happyDOM.abort()));
  });

  test("the header controls, phone menu and footer link to /search/", async () => {
    const container = await AstroContainer.create();
    const window = new Window();
    windows.push(window);
    window.document.write(
      await container.renderToString(CourseLayout as any, { props: { title: "Course", currentPath: "/b1/" } }),
    );
    const document = window.document;
    for (const selector of ["header .lu-header-controls", 'header nav[aria-label="Mobile primary"]', "footer.lu-footer"]) {
      const link = document.querySelector(`${selector} a[href="/search/"]`);
      expect(link, selector).not.toBeNull();
      expect(link?.querySelector('[data-loc="en"]')?.textContent).toBe(CHROME_STRINGS.en["nav.search"]);
      expect(link?.querySelector('[data-loc="uk"]')?.textContent).toBe(CHROME_STRINGS.uk["nav.search"]);
    }
  });
});

test("search empty state no longer points to the retired Etymology page", () => {
  expect(CHROME_STRINGS.en["search.emptyBody"]).not.toMatch(/etymolog/i);
  expect(CHROME_STRINGS.uk["search.emptyBody"]).not.toMatch(/етимолог/i);
});
