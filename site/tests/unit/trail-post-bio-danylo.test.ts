// @vitest-environment node
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { Window } from 'happy-dom';
import { describe, expect, it, vi } from 'vitest';
import { htmlToMarkdown, renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
import { initExercises } from '../../src/trail-post/shell/exercises';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const ENTRY_PATH = join(process.cwd(), 'src/data/bio/entries/danylo-romanovych/entry.json');
const rawEntry = JSON.parse(readFileSync(ENTRY_PATH, 'utf8')) as Record<string, unknown>;
const story = storySchema.parse(rawEntry);
const markdown = renderBiographyMarkdown(story, 'danylo-romanovych');

describe('Danylo Romanovych biography series-reference regressions', () => {
  it('omits raw morphology-check tables from «Мовні джерела» while keeping explanatory language notes in HTML and Markdown (defect class: danylo_language_sources_leaks_morphology_table_or_drops_notes)', () => {
    validateReferences(story);
    const ev8 = story.sources.find((source) => source.id === 'ev8');
    expect(ev8).toBeDefined();
    expect(ev8!.title).toBe('Мовні джерела');

    const html = ev8!.body.join('\n');
    expect(html).not.toMatch(/<table\b/i);
    expect(html).not.toContain('Назва особи');
    expect(html).not.toContain('Орудний відмінок слова');

    const mdSectionStart = markdown.indexOf('### Мовні джерела');
    expect(mdSectionStart).toBeGreaterThan(-1);
    const mdAfterStart = markdown.slice(mdSectionStart + '### Мовні джерела'.length);
    const nextHeadingOffset = mdAfterStart.search(/\n### |\n## /);
    const mdSection =
      nextHeadingOffset === -1 ? mdAfterStart : mdAfterStart.slice(0, nextHeadingOffset);

    expect(mdSection).not.toContain('| Форма | Пояснення |');
    expect(mdSection).not.toContain('Назва особи');

    for (const requiredNote of [
      'Керування дієслова «зрадіти»',
      'Другий та інший',
      'Хоругва й тисяцький',
      'Ім’я святого і єпископа',
      'На ранок',
    ]) {
      expect(html).toContain(requiredNote);
      expect(mdSection).toContain(requiredNote);
    }
  });

  it('gives every family tree node including Данило a non-empty note in HTML and Markdown (defect class: danylo_family_tree_has_empty_note_or_blank_markdown_bullet)', () => {
    const groups = [story.family.before, story.family.beside, story.family.after];
    const allMembers = groups.flat();
    expect(allMembers.length).toBeGreaterThan(0);

    for (const member of allMembers) {
      expect(
        htmlToMarkdown(member.note, 3).trim().length,
        `family note for ${member.name}`,
      ).toBeGreaterThan(0);
    }

    const danylo = story.family.beside.find((member) => member.name === 'Данило');
    expect(danylo).toBeDefined();
    expect(htmlToMarkdown(danylo!.note, 3)).toContain('Данило Романович.');

    const familyStart = markdown.indexOf('## Рідні\n');
    expect(familyStart).toBeGreaterThan(-1);
    const familyAfter = markdown.slice(familyStart + '## Рідні\n'.length);
    const nextSectionOffset = familyAfter.indexOf('\n## ');
    const familySection =
      nextSectionOffset === -1 ? familyAfter : familyAfter.slice(0, nextSectionOffset);

    expect(familySection).not.toMatch(/^- \*\*Данило\*\*\s*$/m);
    expect(familySection).toContain('- **Данило Романович.**');
  });

  it('uses typographic apostrophes in portal captions and contains no straight apostrophes in Cyrillic text (defect class: danylo_entry_contains_straight_apostrophe_in_ukrainian)', () => {
    const portal = story.pictures.find((pic) => pic.file === 'portal');
    expect(portal).toBeDefined();
    expect(portal!.alt).toContain('білокам’яні');
    expect(portal!.caption).toContain('білокам’яні');
    expect(portal!.credit).toContain('білокам’яні');
    expect(portal!.alt).not.toContain("білокам'яні");
    expect(portal!.caption).not.toContain("білокам'яні");
    expect(portal!.credit).not.toContain("білокам'яні");

    expect(markdown).not.toMatch(/\p{Script=Cyrillic}'\p{Script=Cyrillic}/u);
  });

  it('quotes the exact accusative bishop name form from Paragraph 74 in «Ім’я святого і єпископа» rather than instrumental (defect class: danylo_language_note_misquotes_paragraph_74_case_form)', () => {
    const paragraph74 = story.chapters
      .flatMap((chapter) => chapter.paragraphs)
      .find((paragraph) => paragraph.n === 74);
    expect(paragraph74).toBeDefined();

    const paragraph74Text = paragraph74!.text
      .map((part) => (typeof part === 'string' ? part : part.label))
      .join('');
    const bishopNameMatch = paragraph74Text.match(
      /холмського єпископа (Іоанн\p{Script=Cyrillic}*)/u,
    );
    expect(bishopNameMatch?.[1]).toBe('Іоанна');

    const ev8 = story.sources.find((source) => source.id === 'ev8');
    expect(ev8).toBeDefined();
    const bishopNote = ev8!.body.find((block) => block.includes('Ім’я святого і єпископа'));
    expect(bishopNote).toBeDefined();
    expect(bishopNote).toContain(`<em>${bishopNameMatch![1]}</em>`);
    expect(bishopNote).not.toContain('Іоанном');

    const mdNote = htmlToMarkdown(bishopNote!, 3);
    expect(mdNote).toContain(`*${bishopNameMatch![1]}*`);
    expect(mdNote).not.toContain('Іоанном');
  });

  it('wires #lean choice buttons via data-choices="end" and preserves all three response labels in Markdown (defect class: bio_danylo_inert_choice_buttons)', async () => {
    const win = new Window();
    const doc = win.document;
    doc.body.innerHTML = `<section id="practice">${(story.exercises ?? []).join('\n')}</section>`;
    const practice = doc.getElementById('practice');
    expect(practice).not.toBeNull();

    const lean = doc.getElementById('lean');
    expect(lean).not.toBeNull();
    expect(lean!.getAttribute('data-choices')).toBe('end');

    const expectedChoices = [
      { id: 'l-h', label: 'До Грушевського', excerpt: 'Тоді найважче пояснити корону й Холм.' },
      { id: 'l-d', label: 'До Дорошенка', excerpt: 'Тоді найважче пояснити Болохівську землю.' },
      { id: 'l-n', label: 'Не можу вибрати', excerpt: 'І не треба.' },
    ] as const;

    const buttons = Array.from(lean!.querySelectorAll('button[data-for]'));
    expect(buttons.map((button) => button.getAttribute('data-for'))).toEqual(
      expectedChoices.map((choice) => choice.id),
    );
    expect(buttons.map((button) => button.textContent?.trim())).toEqual(
      expectedChoices.map((choice) => choice.label),
    );

    const end = doc.getElementById('end');
    expect(end).not.toBeNull();
    const answers = expectedChoices.map(({ id }) => {
      const answer = doc.getElementById(id);
      expect(answer, `#${id}`).not.toBeNull();
      return answer!;
    });

    vi.stubGlobal('document', doc);
    try {
      initExercises(practice as unknown as HTMLElement);

      expect(end!.hidden).toBe(true);
      for (const answer of answers) {
        expect(answer.hidden).toBe(true);
      }
      for (const button of buttons) {
        expect(button.getAttribute('aria-pressed')).toBe('false');
      }

      for (const [activeIndex, activeButton] of buttons.entries()) {
        activeButton.click();
        expect(end!.hidden).toBe(false);
        for (const [index, button] of buttons.entries()) {
          expect(button.getAttribute('aria-pressed')).toBe(String(index === activeIndex));
          expect(answers[index].hidden).toBe(index !== activeIndex);
        }
      }
    } finally {
      vi.unstubAllGlobals();
      await win.happyDOM.abort();
    }

    const dvoieSection = markdown.split('### Двоє про одного\n\n')[1]?.split('\n\n## ')[0] ?? '';
    for (const { label, excerpt } of expectedChoices) {
      expect(dvoieSection).toContain(`#### ${label}\n\n${excerpt}`);
    }
  });

  it('binds every #practice button including #more via [data-reveal] and renders #vasylko cleanly in Markdown (defect class: bio_danylo_inert_reveal_button)', async () => {
    const win = new Window();
    const doc = win.document;
    doc.body.innerHTML = `<section id="practice">${(story.exercises ?? []).join('\n')}</section>`;
    const practice = doc.getElementById('practice');
    expect(practice).not.toBeNull();

    const allButtons = Array.from(practice!.querySelectorAll('button'));
    expect(allButtons.length).toBeGreaterThan(0);

    for (const button of allButtons) {
      const ariaControls = button.getAttribute('aria-controls');
      const dataFor = button.getAttribute('data-for');
      const pickGroup = button.closest('[data-pick]');
      const choicesGroup = button.closest('[data-choices]');

      const isBoundTab =
        button.getAttribute('role') === 'tab' &&
        button.closest('[data-tabs]') !== null &&
        Boolean(ariaControls && doc.getElementById(ariaControls));
      const isBoundCard =
        button.classList.contains('card') &&
        pickGroup !== null &&
        Boolean(ariaControls && doc.getElementById(ariaControls)) &&
        Boolean(doc.getElementById(`${pickGroup.getAttribute('data-pick')}-after`));
      const isBoundReveal =
        button.hasAttribute('data-reveal') &&
        Boolean(ariaControls && doc.getElementById(ariaControls));
      const isBoundChoice =
        Boolean(dataFor && doc.getElementById(dataFor)) &&
        choicesGroup !== null &&
        Boolean(doc.getElementById(choicesGroup.getAttribute('data-choices') ?? ''));

      expect(
        isBoundTab || isBoundCard || isBoundReveal || isBoundChoice,
        `inert #practice button: ${button.outerHTML}`,
      ).toBe(true);
    }

    const more = doc.getElementById('more');
    const vasylko = doc.getElementById('vasylko');
    expect(more).not.toBeNull();
    expect(vasylko).not.toBeNull();
    expect(more!.hasAttribute('data-reveal')).toBe(true);
    expect(more!.getAttribute('aria-controls')).toBe('vasylko');
    expect(more!.getAttribute('aria-expanded')).toBe('false');

    vi.stubGlobal('document', doc);
    try {
      initExercises(practice as unknown as HTMLElement);

      for (const button of allButtons) {
        expect(typeof button.onclick, `missing onclick handler: ${button.outerHTML}`).toBe(
          'function',
        );
      }

      expect(vasylko!.hidden).toBe(true);
      expect(more!.getAttribute('aria-expanded')).toBe('false');

      more!.click();
      expect(vasylko!.hidden).toBe(false);
      expect(more!.getAttribute('aria-expanded')).toBe('true');

      more!.click();
      expect(vasylko!.hidden).toBe(true);
      expect(more!.getAttribute('aria-expanded')).toBe('false');
    } finally {
      vi.unstubAllGlobals();
      await win.happyDOM.abort();
    }

    const svidokSection =
      markdown.split('### Хто це розповідає\n\n')[1]?.split('\n\n### Двоє про одного')[0] ?? '';
    const revealQuestion = 'А хто того разу поїхав до Бурундая замість нього?';
    const revealAnswer = 'Брат Василько, син Лев і холмський владика Іоанн.';
    expect(svidokSection).toContain(revealQuestion);
    expect(svidokSection).toContain(revealAnswer);
    expect(svidokSection).toContain(`#### ${revealQuestion}\n\n${revealAnswer}`);
    expect(svidokSection.indexOf(revealQuestion)).toBeLessThan(svidokSection.indexOf(revealAnswer));
    expect(svidokSection).toContain('Василько «узяв собі в руку каміння».');
    expect(svidokSection).not.toMatch(/<\/?[a-zA-Z][a-zA-Z0-9-]*(?:\s[^>]*)?>/);
    expect(svidokSection).not.toMatch(/data-reveal|aria-controls|aria-expanded|only-js/);
  });
});
