/**
 * Regression: CourseLayout typography must not depend on Google Fonts CDN.
 * Retired fonts.gstatic.com Noto Sans v42 URLs 404'd and failed the
 * `/words-of-the-day/` Playwright console-error assertion.
 */

import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { describe, expect, test } from "vitest";

const GOOGLE_FONTS_HOSTS = ["fonts.googleapis.com", "fonts.gstatic.com"];
const CUSTOM_CSS = resolve(process.cwd(), "src/css/custom.css");
const DIST_DIR = resolve(process.cwd(), "dist");
const PACKAGE_JSON = resolve(process.cwd(), "package.json");

function collectFiles(dir: string, extensions: Set<string>): string[] {
  if (!existsSync(dir)) return [];
  const out: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...collectFiles(path, extensions));
    } else if ([...extensions].some((ext) => entry.name.endsWith(ext))) {
      out.push(path);
    }
  }
  return out;
}

describe("Noto Sans self-hosted (no Google Fonts runtime)", () => {
  test("package.json depends on @fontsource/noto-sans", () => {
    const pkg = JSON.parse(readFileSync(PACKAGE_JSON, "utf8")) as {
      dependencies?: Record<string, string>;
    };
    expect(pkg.dependencies?.["@fontsource/noto-sans"]).toMatch(/^\^?5\./);
  });

  test("custom.css self-hosts Noto Sans weights via Fontsource (unicode-range CSS)", () => {
    const css = readFileSync(CUSTOM_CSS, "utf8");

    // Comments may name the retired hosts; runtime @import/url must not.
    expect(css).not.toMatch(
      /@import\s+url\(['"]?https?:\/\/fonts\.(googleapis|gstatic)\.com/i,
    );
    expect(css).not.toMatch(
      /url\(['"]?https?:\/\/fonts\.(googleapis|gstatic)\.com/i,
    );
    expect(css).not.toMatch(/@import\s+url\(['"]?https?:\/\//i);
    expect(css).toContain("@fontsource/noto-sans/400.css");
    expect(css).toContain("@fontsource/noto-sans/400-italic.css");
    expect(css).toContain("@fontsource/noto-sans/600.css");
    expect(css).toContain("@fontsource/noto-sans/700.css");
  });

  test.each(["400", "400-italic", "600", "700"])(
    "Fontsource %s keeps the acute and Ukrainian letters in the same Cyrillic face",
    (variant) => {
      const css = readFileSync(
        resolve(process.cwd(), `node_modules/@fontsource/noto-sans/${variant}.css`),
        "utf8",
      );
      const [weight, style = "normal"] = variant.split("-");
      const face = css.split("@font-face").find((block) =>
        block.includes(`noto-sans-cyrillic-${weight}-${style}.woff2`),
      );
      const range = face?.match(/unicode-range:([^;]+)/i)?.[1];
      expect(range).toContain("U+0301");
      expect(range).toContain("U+0400-045F");
      expect(range).toContain("U+0490-0491");
    },
  );

  test.skipIf(collectFiles(DIST_DIR, new Set([".css", ".html"])).length === 0)(
    "built dist CSS/HTML has no Google Fonts host references when dist/ is present",
    () => {
      const files = collectFiles(DIST_DIR, new Set([".css", ".html"]));
      expect(files.length).toBeGreaterThan(0);

      const offenders: string[] = [];
      for (const file of files) {
        const text = readFileSync(file, "utf8");
        if (GOOGLE_FONTS_HOSTS.some((host) => text.includes(host))) {
          offenders.push(file.replace(process.cwd() + "/", ""));
        }
      }
      expect(offenders).toEqual([]);
    },
  );
});
