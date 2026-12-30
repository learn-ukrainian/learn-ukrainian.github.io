import { expect, test } from "vitest";
import { initSiteSearch } from "../../src/lib/site-search";

const lesson = { title: "Greetings", href: "/hello/", type: "Lesson", track: "Intro", text: "welcome" };

function search(data: string | null) {
  const root = document.createElement("section");
  root.innerHTML = `
    <form><input id="course-search"></form>
    <div data-search-loading></div>
    <div data-search-error hidden></div>
    <div data-search-empty hidden></div>
    <h2 data-search-heading></h2>
    <p data-search-count></p>
    <div data-search-results><a href="/old/">Previous suggestion</a></div>
  `;
  if (data !== null) {
    const script = document.createElement("script");
    script.type = "application/json";
    script.textContent = data;
    script.dataset.searchItems = "";
    root.append(script);
  }
  initSiteSearch(root);
  const input = root.querySelector("input")!;
  const query = (value: string) => {
    input.value = value;
    input.dispatchEvent(new Event("input"));
  };
  return {
    query,
    error: root.querySelector<HTMLElement>("[data-search-error]")!,
    empty: root.querySelector<HTMLElement>("[data-search-empty]")!,
    loading: root.querySelector<HTMLElement>("[data-search-loading]")!,
    results: root.querySelector<HTMLElement>("[data-search-results]")!,
  };
}

test.each([
  ["missing", null],
  ["blank", "  "],
  ["truncated", "[{"],
  ["non-array", "{}"],
  ["empty", "[]"],
  ["null row", "[null]"],
  ["incomplete row", JSON.stringify([lesson, { title: "Partial" }])],
  ["invalid field", JSON.stringify([{ ...lesson, text: 42 }])],
])("%s index must show an error instead of crashing or reporting no matches", (_, data) => {
  const page = search(data);
  expect(page.error.hidden).toBe(false);
  expect(page.loading.hidden).toBe(true);
  expect(page.results.querySelector("a")).toBeNull();

  page.query("absent");
  expect(page.error.hidden).toBe(false);
  expect(page.empty.hidden).toBe(true);
});

test("a genuine miss on a valid index stays distinct from a load error and can recover", () => {
  const page = search(JSON.stringify([lesson]));
  page.query("absent");
  expect(page.error.hidden).toBe(true);
  expect(page.empty.hidden).toBe(false);
  expect(page.results.querySelector("a")).toBeNull();

  page.query(" WELCOME ");
  expect(page.empty.hidden).toBe(true);
  expect(page.results.querySelector("a")?.getAttribute("href")).toBe(lesson.href);
});
