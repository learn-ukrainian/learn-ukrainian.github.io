// @vitest-environment node
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { htmlToMarkdown, renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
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
});
