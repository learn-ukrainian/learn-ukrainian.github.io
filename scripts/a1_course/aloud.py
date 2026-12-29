"""List the Ukrainian words and phrases of A1 lessons that no recording of the lesson says.

Use it while you write a lesson with ``everyWordAloud`` and before you publish it. It reads the lesson's data with the
page's own code (site/src/components/phrases.ts), so it needs no browser and no built site. Do not use it to check the
sound of a recording: scripts.a1_course.check does that.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
LESSONS = SITE / "src/data/a1/lessons"
FOLDER = re.compile(r"lesson-(\d+)")


def find_lessons(data: Path) -> dict[int, Path]:
    """The data file of each lesson by the number of its folder."""
    found = {FOLDER.fullmatch(path.parent.name): path for path in data.glob("lesson-*/lesson.ts")}
    return {int(match[1]): found[match] for match in sorted(filter(None, found), key=lambda match: int(match[1]))}


def silent_texts(lessons: list[Path], site: Path = SITE) -> list[dict[str, str | int | None]]:
    """Each text without a recording: ``lesson``, ``section``, ``exercise`` (or None), ``place`` and ``text``."""
    imports = "\n".join(
        f"import {{ lesson as lesson{index} }} from {json.dumps(str(path.resolve()))};"
        for index, path in enumerate(lessons)
    )
    walker = json.dumps(str((site / "src/trail-post/lesson/texts.ts").resolve()))
    names = ", ".join(f"lesson{index}" for index in range(len(lessons)))
    ask = f"import {{ silentTexts }} from {walker};\n{imports}\nconsole.log(JSON.stringify([{names}].flatMap(silentTexts)));"
    bundle = [
        str(site / "node_modules/.bin/esbuild"),
        "--bundle",
        "--format=esm",
        "--log-level=error",
        # Only Vite knows `import.meta.glob`, which the art register uses; here every drawing gets a stand-in address.
        '--banner:js=import.meta.glob = () => new Proxy({}, { get: () => "drawing" });',
        *(f"--loader:.{kind}=empty" for kind in ("webp", "png", "jpg", "svg")),
    ]
    code = subprocess.run(bundle, input=ask, capture_output=True, check=True, timeout=60, text=True).stdout
    node = ["node", "--input-type=module", "-"]
    printed = subprocess.run(node, input=code, capture_output=True, check=True, timeout=60, text=True).stdout
    texts: list[dict[str, str | int | None]] = json.loads(printed)
    return texts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.a1_course.aloud\n"
        "  .venv/bin/python -m scripts.a1_course.aloud 3 7\n"
        "  .venv/bin/python -m scripts.a1_course.aloud 3 --json\n"
        "Outputs: one line for each text on stdout (lesson, section, exercise, place, text), then the number of texts;\n"
        "with --json a list of objects with these five fields. It writes no file.\n"
        "Exit codes: 0 the list is complete, also when it names texts; 2 wrong use, or the lesson data cannot be read.\n"
        "Related: plans/a1-course/README.md, site/src/trail-post/lesson/texts.ts, issue #14872",
    )
    parser.add_argument("lesson", nargs="*", type=int, help="lesson numbers, such as 3 7 (default: every lesson)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of lines (default: lines)")
    parser.add_argument("--data", type=Path, default=LESSONS, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    lessons = find_lessons(args.data)
    if unknown := set(args.lesson) - lessons.keys():
        print(f"aloud: no lesson {', '.join(map(str, sorted(unknown)))} in {args.data}", file=sys.stderr)
        return 2
    chosen = [path for number, path in lessons.items() if not args.lesson or number in args.lesson]
    if not chosen:
        print(f"aloud: no lessons in {args.data}", file=sys.stderr)
        return 2
    try:
        texts = silent_texts(chosen)
    except FileNotFoundError as missing:
        print(f"aloud: {missing.filename} is missing; run `npm ci` in site/ first", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as failed:
        print(f"aloud: the lesson data cannot be read:\n{failed.stderr}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(texts, ensure_ascii=False, indent=2))
        return 0
    for item in texts:
        exercise = f", exercise {item['exercise']}" if item["exercise"] else ""
        print(f"Lesson {item['lesson']}, {item['section']}{exercise}, {item['place']}: {item['text']}")
    print(f"{len(texts)} text(s) without a recording in {len(chosen)} lesson(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
