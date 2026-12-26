"""The pre-review text check: certain mistakes block, suspicions warn, untouched lines stay quiet (#14258)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.audit import check_lesson_text as check
from scripts.audit import check_no_internal_ids

ENTRY = Path("/repo/site/src/data/bio/entries/someone/entry.json")
DRAFT = Path("/repo/plans/history-drafts/someone/draft.md")
PLAN = Path("/repo/curriculum/l2-uk-en/plans/bio/someone.yaml")


@pytest.mark.parametrize(
    ("line", "problem", "repair"),
    [
        ("Гельсінських угод 1975 pоку", "Latin letters inside «pоку»", "року"),
        ("Прислів’я Аlіа", "Cyrillic letters inside «Аlіа»", "Alia"),
        ("Людовик V\u0406", "Cyrillic letters inside", "VI"),
        ("«Бои\u0306ко»", "«й» is stored as two characters", "single letter й"),
        ("за лю\u00adдину", "U+00AD", "check the word"),
        ("Джерело: 68ba0555_c0442", "68ba0555_c0442", "remove it"),
    ],
)
def test_mistakes_that_blocked_real_reviews_are_errors(line: str, problem: str, repair: str) -> None:
    """Fails when a certain mistake a reviewer had to find is missed or loses its repair."""
    [finding] = check.scan_text(line, DRAFT)
    assert finding.level == "error"
    assert problem in finding.problem
    assert repair in finding.repair


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ("Їй каже: «Можеш бути вояком!» А на запитання відповідає.", "no full stop"),
        ("Йоа- сафа і під- писанням", "looks cut"),
        ("слово вра\u0301зли\u0301вість", "two stress marks"),
        ("журнал «НейроNEWS», 2018", "mixes Latin and Cyrillic"),
        ("том\u00a01", "non-breaking space"),
        ("його арест", "possible Russianism"),
        ("За ВЕСУМ обидва слова правильні", "tool name"),
        ("PULS — «родич» і «приятель».", "tool name"),
        ("у виданні дослівно «[Z\u0406]», тобто 17", "Cyrillic letters inside"),
    ],
)
def test_suspicions_warn_and_never_block(line: str, problem: str) -> None:
    """Fails when a suspicion is missed, or is raised to an error that would block an author."""
    findings = check.scan_text(line, DRAFT)
    assert {f.level for f in findings} == {"warning"}
    assert any(problem in f.problem for f in findings)


@pytest.mark.parametrize(
    "line",
    [
        "Їй каже: «Можеш бути вояком!». А на запитання відповідає.",
        "Леонід Махновець 1989 «Де є друзі наші?» Ольга відповідає.",
        "X-променів, B1-помилки, XIX століття, одно- та двоскладові слова",
        "[посилання](https://example.org/cтаття) і `cлово`",
        "му\u0301зика",
    ],
)
def test_correct_text_is_not_reported(line: str) -> None:
    """Fails when a rule grows a false alarm on text that reviewers accepted."""
    assert check.scan_text(line, DRAFT) == []


def test_plan_may_name_source_identifiers() -> None:
    """Fails when working notes of a plan are blocked as if a learner read them."""
    assert check.scan_text("chunk 484d0ffb_c0578, за VESUM", PLAN) == []


def test_json_escapes_and_tags_do_not_hide_or_invent_mistakes() -> None:
    """Fails when an escape such as \\n is read as a Latin letter glued to a Ukrainian word."""
    line = r'"html": "<p class=\"a\">Перше\nДруге</p>\n<p>Гукав: «Василю, здоров!»</p>",'
    [finding] = check.scan_text(line, ENTRY)
    assert "no full stop" in finding.problem


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo, check=True, timeout=30
    )


def test_only_new_and_changed_lines_are_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Fails when accepted lines are reported, or a changed line or a new uncommitted draft is skipped."""
    monkeypatch.setattr(check, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(check_no_internal_ids, "PROJECT_ROOT", tmp_path)
    page = tmp_path / "site/src/content/docs/b1/page.mdx"
    page.parent.mkdir(parents=True)
    page.write_text("cтаре\nдруге\nтретє\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "accepted")

    page.write_text("cтаре\nдруге\nтретє, його арест\n", encoding="utf-8")
    assert check.main(["--changed-vs-base", "main"]) == 0
    out = capsys.readouterr().out
    assert "page.mdx:3: warning: possible Russianism" in out
    assert "page.mdx:1" not in out

    draft = tmp_path / "plans/history-drafts/new/draft.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("\nнoве\n", encoding="utf-8")
    assert check.main(["--changed-vs-base", "main"]) == 1
    assert "plans/history-drafts/new/draft.md:2: error: Latin letters inside «нoве»" in capsys.readouterr().out

    draft.unlink()
    (draft.parent / "fact-check.md").write_text("S001: chunk 6cadb199_c0192, за ВЕСУМ\n", encoding="utf-8")
    assert check.main(["--changed-vs-base", "main"]) == 0, "working papers beside a draft are not learner text"


@pytest.mark.parametrize("setting", ["diff.noprefix=true", "diff.mnemonicPrefix=true", "diff.interHunkContext=9"])
def test_diff_settings_and_plus_signs_do_not_hide_changed_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, setting: str
) -> None:
    """Fails when a personal git setting or an added line that starts with ++ hides a change or adds old lines."""
    monkeypatch.setattr(check, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(check_no_internal_ids, "PROJECT_ROOT", tmp_path)
    page = tmp_path / "site/src/content/docs/b1/page.mdx"
    page.parent.mkdir(parents=True)
    page.write_text("один\n-- два\nтри\nчотири\nп'ять\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", *setting.split("="))
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "accepted")

    page.write_text("один\n++ примітка\nтри\nчотири\nшість\n", encoding="utf-8")
    assert check.changed_lines("main") == {"site/src/content/docs/b1/page.mdx": {2, 5}}


def test_unreadable_base_is_not_reported_as_clean(capsys: pytest.CaptureFixture[str]) -> None:
    """Fails when git cannot answer and the check still reports success."""
    assert check.main(["--changed-vs-base", "no-such-ref-14258"]) == 2
    assert "no-such-ref-14258" in capsys.readouterr().err


# --- AC-01 (#14219): Four deterministic language checks ---


LESSON = Path("/repo/site/src/data/history/lessons/someone/lesson.json")
MDX = Path("/repo/site/src/content/docs/b1/someone.mdx")
ACTIVITIES = Path("/repo/curriculum/l2-uk-en/b2/someone/activities.yaml")


@pytest.mark.parametrize(
    ("line", "path", "problem"),
    [
        ("Це його ім'я та пам'ять.", DRAFT, "apostrophe"),
        ("Це його пʼять книжок.", DRAFT, "apostrophe"),
        ('Він сказав "добрий день" голосно.', DRAFT, "quotation"),
        ("Він сказав “добрий день” голосно.", DRAFT, "curly quotes"),
        ("«Скільки виявлено “базік”»", DRAFT, "curly quotes"),
        ("Бояри боялися Романа „як блискавицї“.", DRAFT, "inner quotes"),
        ('"title": "«Скільки виявлено “базік”»",', LESSON, "curly quotes"),
        ("prompt: 'Він сказав \"добрий день\" голосно.'", ACTIVITIES, "quotation"),
    ],
)
def test_bad_quotes_and_apostrophes_are_errors(line: str, path: Path, problem: str) -> None:
    """Fails when wrong Ukrainian quotation marks or apostrophe characters slip past the check."""
    findings = check.scan_text(line, path)
    assert any(f.level == "error" and problem in f.problem for f in findings), findings


@pytest.mark.parametrize(
    ("line", "path"),
    [
        ("Він сказав: «Це „своя“ земля» і назвав ім’я.", DRAFT),
        ('The English word "cat" means «кіт» in Ukrainian.', DRAFT),
        ("The Ukrainian word “ма́ма” means “mum”.", DRAFT),
        ('there." **Куди?** means "going there."', MDX),
        ('"html": "<p>Слово <q>роман „Дім“</q> і пам’ять.</p>",', ENTRY),
        ('"en": "The guards asked: “Why no protective clothing?”",', LESSON),
        ('"title": "Іван Франко",', ENTRY),
        ('options: ["брат", "брата", "братові"]', ACTIVITIES),
        ('" назвав книжку „Кобзар“ і пішов».",', ENTRY),
    ],
)
def test_correct_quotes_and_apostrophes_stay_quiet(line: str, path: Path) -> None:
    """Fails when valid Ukrainian «»/„“/’ typography, English quotes or JSON syntax trigger a false alarm."""
    assert check.scan_text(line, path) == []


@pytest.mark.parametrize(
    ("text", "path", "problem"),
    [
        ('{\n  "glossary": [\n    {"word": "кі\u0301т", "meaning": "тварина", "source": "УМІФ"}\n  ]\n}', ENTRY, "one-syllable"),
        ('{\n  "glossary": [\n    {"word": "кни\u0300га", "meaning": "видання", "source": "УМІФ"}\n  ]\n}', ENTRY, "stress format"),
        ('{\n  "glossary": [\n    {"word": "м\u0301ама", "meaning": "мати", "source": "УМІФ"}\n  ]\n}', ENTRY, "not on a vowel"),
        ('{\n  "glossary": [\n    {"word": "книга", "meaning": "видання", "source": "УМІФ"}\n  ]\n}', ENTRY, "missing stress"),
        ('{\n  "glossary": [\n    {"word": "молоко\u0301\u0301", "meaning": "напій", "source": "УМІФ"}\n  ]\n}', ENTRY, "multiple stress"),
        ('{\n  "sections": [{"blocks": [{"type": "words", "items": [{"word": "ді\u0301м", "meaning": "хата"}]}]}]\n}', LESSON, "one-syllable"),
        ("## Слова\n\n- **гетьман** {#w-h} — керівник.\n", DRAFT, "missing stress"),
        ('<VocabCard client:only="react" words={JSON.parse(`[{"word":"ді\u0301м","translation":"house"}]`)} />\n', MDX, "one-syllable"),
    ],
)
def test_word_list_stress_mistakes_are_errors(text: str, path: Path, problem: str) -> None:
    """Fails when word-list stress format, vowel placement, monosyllable or missing-stress rules miss a defect."""
    findings = check.scan_text(text, path)
    assert any(f.level == "error" and problem in f.problem for f in findings), findings


@pytest.mark.parametrize(
    ("text", "path"),
    [
        (
            '{\n  "glossary": [\n'
            '    {"word": "князь", "meaning": "правитель", "source": "УМІФ"},\n'
            '    {"word": "ге́тьман", "meaning": "очільник", "source": "УМІФ"},\n'
            '    {"word": "євша́н-зі́лля", "meaning": "трава", "source": "УМІФ"},\n'
            '    {"word": "На́кладом Ольги Франко", "meaning": "видання", "source": "УМІФ"}\n'
            "  ]\n}",
            ENTRY,
        ),
        (
            '{\n  "sections": [{"blocks": [{"type": "words", "items": [\n'
            '    {"word": "січ", "meaning": "укріплення"},\n'
            '    {"word": "сестра́-жалібни́ця", "meaning": "медсестра"}\n'
            "  ]}]}]\n}",
            LESSON,
        ),
        ("## Слова {#words}\n\n- **майда́н** {#w-m} — площа.\n- **дім** {#w-d} — хата.\n", DRAFT),
    ],
)
def test_valid_word_list_stress_stays_quiet(text: str, path: Path) -> None:
    """Fails when valid monosyllables, stressed polysyllables or hyphenated compounds trigger a false alarm."""
    assert check.scan_text(text, path) == []


@pytest.mark.parametrize(
    ("text", "path", "level", "problem"),
    [
        ('{\n  "glossary": [{"word": "ге́тьман", "meaning": "очільник", "source": "СУМ-11"}]\n}', ENTRY, "error", "СУМ-11"),
        ("Значення за https://sum.in.ua/s/hetman подано тут.", DRAFT, "error", "СУМ-11"),
        ("Значення взято зі Словника української мови в 11 томах (1970–1980).", DRAFT, "error", "СУМ-11"),
        ('{\n  "glossary": [{"word": "ге́тьман", "meaning": "очільник", "source": "Словарь Ожегова"}]\n}', ENTRY, "error", "Russian"),
        ('{\n  "glossary": [{"word": "ге́тьман", "meaning": "очільник", "source": "Толковый словарь русского языка"}]\n}', ENTRY, "error", "Russian"),
        ("Наголос перевірено на https://gramota.ru/slovari/.", DRAFT, "error", "Russian"),
        ('{\n  "glossary": [{"word": "ге́тьман", "meaning": "очільник", "source": "Словарь древнерусского языка"}]\n}', ENTRY, "error", "Russian"),
        ('"evidence": "<strong>32.</strong> <a href=\\"https://archive.org/details/aruzr-3-1\\">АЮЗР, ч. III, т. 1, с. 31</a>.",', ENTRY, "warning", "Russian"),
    ],
)
def test_forbidden_sources_are_detected(text: str, path: Path, level: str, problem: str) -> None:
    """Fails when СУМ-11 or a Russian-language source for meaning, form or stress is missed."""
    findings = check.scan_text(text, path)
    assert any(f.level == level and problem in f.problem for f in findings), findings


@pytest.mark.parametrize(
    ("text", "path"),
    [
        ('{\n  "glossary": [{"word": "ге́тьман", "meaning": "очільник", "source": "УМІФ · СУМ-20 (копія slovnyk.me)"}]\n}', ENTRY),
        ('"evidence": "<strong>121.</strong> Самовидець, с. 75: «множество народа, а найболше людей войсковых было».",', ENTRY),
        ('"html": "<p>Лист: <q>Прости, любезный, что солгал я</q> (<span class=\\"src-w\\">Переклад</span>).</p>",', ENTRY),
        ('"html": "<p>Переклад за рукописом. Перша публікація життєпису в журналі «Киевская старина», 1886.</p>",', ENTRY),
        ('"credit": "Фреска · Константинъ, 2024 · CC BY-SA 4.0",', ENTRY),
        ('"text": "Розшук вів начальник Таємної канцелярії генерал-майор Андрій Ушаков.",', ENTRY),
        ('"text": "Генерал Ушаков наголосив, що справу закрито.",', ENTRY),
        ('"text": "Ушаков прибув із тлумачем до Києва.",', ENTRY),
        ("Він наловив риб у ставку.", DRAFT),
    ],
)
def test_allowed_sources_and_quoted_historical_documents_stay_quiet(text: str, path: Path) -> None:
    """Fails when СУМ-20, quoted historical documents, first-print notes or photo credits trigger a false alarm."""
    assert check.scan_text(text, path) == []


def test_proper_name_spelling_variants_flagged_and_cases_ignored(tmp_path: Path) -> None:
    """Fails when two spellings of one proper name are missed, or different cases of one name are flagged."""
    bio_a = tmp_path / "site/src/data/bio/entries/alpha/entry.json"
    bio_b = tmp_path / "site/src/data/bio/entries/beta/entry.json"
    bio_a.parent.mkdir(parents=True)
    bio_b.parent.mkdir(parents=True)
    bio_a.write_text(
        '{"published": true, "chapters": [{"paragraphs": [{"text": ['
        '"У місті Києві та біля Києва стояв полковник Ґалаґан, писав літописець Граб’янка і згадував про Січ та Січчю, Поділля, Поділлю й Поділлям, Лозанна, а також про Галицько-Волинського князя."'
        "]}]}]}",
        encoding="utf-8",
    )
    bio_b.write_text(
        '{"published": true, "chapters": [{"paragraphs": [{"text": ['
        '"До Києва прибув полковник Галагана, згадав Грабянка про Січ, Поділлі, у Лозанні й Галицько Волинського князя."'
        "]}]}]}",
        encoding="utf-8",
    )
    index = check.collect_published_names(tmp_path)
    conflicts = check.proper_name_conflicts(index)
    joined = "\n".join(f"{c.forms}" for c in conflicts)
    assert "Ґалаґан" in joined and "Галагана" in joined, conflicts
    assert "Граб’янка" in joined and "Грабянка" in joined, conflicts
    assert "Галицько-Волинського" in joined and "Галицько Волинського" in joined, conflicts
    # Different cases of one spelling (Києві/Києва, Січ/Січчю, Поділля/Поділлі/Поділлям, Лозанна/Лозанні) must NOT be flagged.
    assert "Києві" not in joined and "Січчю" not in joined and "Поділлям" not in joined and "Лозанні" not in joined, conflicts

    # Scanning a new line with a conflicting spelling emits a warning (never blocks).
    findings = check.scan_text("Після цього полковник Галаган вирушив далі.\n", DRAFT, published_names=index)
    assert any(f.level == "warning" and "Ґалаґан" in f.problem for f in findings), findings
    assert all(f.level != "error" for f in findings)


def test_yaml_multiline_scalars_report_exact_source_lines_for_changed_lines() -> None:
    """Fails when block (|, >), plain, or quoted multi-line YAML scalars misreport line numbers to changed-line filtering."""
    act_yaml = Path("/repo/curriculum/l2-uk-en/b1/demo/activities.yaml")
    yml = (
        "items:\n"  # L1
        "  - type: cloze\n"  # L2
        "    text: >-\n"  # L3 (indicator)
        "      Перший чистий рядок.\n"  # L4
        '      У реченні "Якщо ти прийдеш" є помилка.\n'  # L5
        "    literal: |\n"  # L6 (indicator)
        "      Чистий рядок.\n"  # L7
        "      Тут є м'ясо з помилкою.\n"  # L8
        "    plain:\n"  # L9
        "      Чистий початок\n"  # L10
        '      і "помилкові" лапки.\n'  # L11
        '    dquoted: "Чистий рядок\n'  # L12
        '      і \\"помилкові\\" лапки."\n'  # L13
        "    squoted: 'Чистий рядок\n"  # L14
        "      і м''ясо з помилкою.'\n"  # L15
    )
    # Changing the error line catches it on that exact line.
    for error_line in (5, 8, 11, 13, 15):
        found = check.scan_text(yml, act_yaml, lines={error_line})
        assert [f.line for f in found] == [error_line], (error_line, found)
        assert all(f.level == "error" for f in found), found
    # Changing indicator lines or clean neighbouring lines must stay quiet (never blame untouched errors).
    assert check.scan_text(yml, act_yaml, lines={3, 4, 6, 7, 9, 10, 12, 14}) == []


def test_yaml_multiline_blank_lines_indent_and_trailing_comments() -> None:
    """Fails when blank lines, deeper indentation, block comments or trailing comments shift YAML line numbers."""
    act_yaml = Path("/repo/curriculum/l2-uk-en/b1/demo/activities.yaml")
    yml = (
        "items:\n"  # L1
        "  - folded: >-\n"  # L2
        "      Чистий початок.\n"  # L3
        "\n"  # L4 (blank line inside folded block)
        '        Відступлений рядок із "помилкою" тут.\n'  # L5
        "\n"  # L6
        "      Ще рядок із м'ячем.\n"  # L7
        "    literal: |2 # block comment\n"  # L8
        "      Чисто.\n"  # L9
        "\n"  # L10
        '      Тут "друга помилка".\n'  # L11
        "    # trailing comment with \"лапки\" on L12\n"  # L12
        "    keep: |+\n"  # L13
        "      Чисто.\n"  # L14
        "      Тут п'ять.\n"  # L15
        "\n"  # L16
        "  - next: ok\n"  # L17
    )
    findings = check.scan_text(yml, act_yaml)
    assert [(f.line, f.kind) for f in findings] == [
        (5, "quotes"),
        (7, "apostrophe"),
        (11, "quotes"),
        (15, "apostrophe"),
    ], findings


@pytest.mark.parametrize(
    ("line", "path"),
    [
        ('Keep the transport vocabulary clean. Use **зупинка**, not "остановка". Use', MDX),
        ('with **Добрий день**, not "Здрастуйте".', MDX),
        ('asks "кому?".', MDX),
        ('Перша - образна: **"вийти сухим із води" literally evokes leaving water dry**.', MDX),
        ('Можна написати: **The Ukrainian idiom "водити за ніс" literally means "to lead by the nose".**', MDX),
        ('- statement: In "Книга є на столі.", столі is a locative form.', ACTIVITIES),
        ("explanation: Сестра́ — жіно́чого ро́ду (вона́). — \"Сестра́\" is feminine (вона́).", ACTIVITIES),
    ],
)
def test_english_clauses_quoting_ukrainian_stay_quiet(line: str, path: Path) -> None:
    """Fails when an English sentence quoting a Ukrainian word is flagged as a Ukrainian quotation error."""
    assert check.scan_text(line, path) == []


@pytest.mark.parametrize(
    ("line", "path"),
    [
        ('Decision rule: не питаємо "яке слово красивіше?".', MDX),
        ('- question: Чому "двері" є pluralia tantum?', ACTIVITIES),
    ],
)
def test_ukrainian_clauses_with_latin_terms_still_flag_straight_quotes(line: str, path: Path) -> None:
    """Fails when sparing English clauses accidentally hides straight quotes in Ukrainian prose containing Latin terms."""
    findings = check.scan_text(line, path)
    assert any(f.level == "error" and f.kind == "quotes" for f in findings), findings


def test_inline_backticks_inside_straight_quotes_do_not_misalign_spans() -> None:
    """Fails when inline backticks at the end of a straight-quoted Ukrainian span cause cross-sentence quote pairing."""
    line = (
        'Не пиши тільки **"тут помилка"**; напиши **"після `від` потрібен родовий: `від двох заявок`"**. '
        'Не пиши тільки **"пасив невдалий"**.'
    )
    findings = check.scan_text(line, MDX)
    texts = [f.text for f in findings if f.kind == "quotes"]
    assert len(texts) == 3, texts
    assert not any("Не пиши тільки" in t for t in texts), texts


def test_markdown_frontmatter_and_jsx_tags_stay_quiet() -> None:
    """Fails when YAML frontmatter or JSX component tags in .md lessons trigger straight-quote errors."""
    mod_md = Path("/repo/curriculum/l2-uk-en/a2/demo/module.md")
    text = (
        "---\n"
        'title: "Академічне письмо"\n'
        "---\n\n"
        '<DialogueBox title="Фото в телефоні" exchanges={[\n'
        "  { speaker: 'Леся', text: 'Привіт!' },\n"
        "]} />\n"
    )
    assert check.scan_text(text, mod_md) == []


@pytest.mark.parametrize(
    "line",
    [
        '"text": "Перевірено по словарю Ушакова.",',
        '"text": "Значення взято из словаря Ожегова.",',
        '"text": "Етимологія в словаре Фасмера.",',
        '"text": "За кількома тлумачень Ушакова значення інше.",',
    ],
)
def test_oblique_dictionary_stems_with_lexicographer_surname_are_errors(line: str) -> None:
    """Fails when oblique Russian dictionary stems beside a banned lexicographer surname evade Check 3."""
    findings = check.scan_text(line, ENTRY)
    assert any(f.level == "error" and f.kind == "forbidden-source" for f in findings), findings


def test_short_three_letter_stems_do_not_merge_unrelated_names(tmp_path: Path) -> None:
    """Fails when unrelated proper names sharing only a 3-letter stem (Галле, Галлом, Галею) trigger a false conflict."""
    for slug, body in (
        ("a", "Книжку видали у місті Галле у 1866 році."),
        ("b", "Автора хроніки звуть Галлом Анонімом."),
        ("c", "Удома Олену кликали Галею з дитинства."),
    ):
        p = tmp_path / f"site/src/data/bio/entries/{slug}/entry.json"
        p.parent.mkdir(parents=True)
        p.write_text(f'{{"published": true, "chapters": [{{"paragraphs": [{{"text": ["{body}"]}}]}}]}}', encoding="utf-8")
    conflicts = check.proper_name_conflicts(check.collect_published_names(tmp_path))
    assert conflicts == [], conflicts


def test_known_findings_ratchet_refuses_new_entries_and_allows_shrinking(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Fails when known_text_findings.json is allowed to grow instead of only getting shorter."""
    monkeypatch.setattr(check, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(check_no_internal_ids, "PROJECT_ROOT", tmp_path)
    known = tmp_path / "scripts/audit/known_text_findings.json"
    known.parent.mkdir(parents=True)
    base_data = (
        '{"schema": "known-text-findings.v1", "findings": [\n'
        '  {"page": "site/src/data/bio/entries/a/entry.json", "line": 10, "kind": "quotes", "level": "error", "text": "“слово”"},\n'
        '  {"page": "site/src/data/bio/entries/b/entry.json", "line": 20, "kind": "quotes", "level": "error", "text": "“інше”"}\n'
        "]}\n"
    )
    known.write_text(base_data, encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")

    # Shrinking and line-number shifts of unchanged findings are allowed; warnings do not block shrinking.
    known.write_text(
        '{"schema": "known-text-findings.v1", "findings": [\n'
        '  {"page": "site/src/data/bio/entries/a/entry.json", "line": 14, "kind": "quotes", "level": "error", "text": "“слово”"},\n'
        '  {"page": "site/src/data/bio/entries/b/entry.json", "line": 25, "kind": "proper-name", "level": "warning", "text": "А / Б"}\n'
        "]}\n",
        encoding="utf-8",
    )
    assert check.main(["--changed-vs-base", "main"]) == 0

    # Growing is refused.
    known.write_text(
        '{"schema": "known-text-findings.v1", "findings": [\n'
        '  {"page": "site/src/data/bio/entries/a/entry.json", "line": 10, "kind": "quotes", "level": "error", "text": "“слово”"},\n'
        '  {"page": "site/src/data/bio/entries/c/entry.json", "line": 30, "kind": "quotes", "level": "error", "text": "“нове”"}\n'
        "]}\n",
        encoding="utf-8",
    )
    assert check.main(["--changed-vs-base", "main"]) == 1
