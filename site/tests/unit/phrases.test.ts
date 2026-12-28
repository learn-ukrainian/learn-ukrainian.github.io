import { describe, expect, test } from 'vitest';
import { cutAloud, findPhrases, recordingOf, touching } from '@site/src/components/phrases';

const sound = (text: string, url = `/${text}.mp3`) => ({ text, url });
/** The phrases of a text that get a button. */
const heard = (text: string, ...recordings: string[]) => (
  findPhrases(text, recordings.map((one) => sound(one))).filter((phrase) => phrase.sound).map((phrase) => phrase.text)
);

describe('which recording says a text', () => {
  test('defect class: a statement plays the recording of the question, or the other way round', () => {
    expect(heard('Це сік.', 'Це сік?')).toEqual([]);
    expect(heard('Це сік?', 'Це сік.')).toEqual([]);
    expect(recordingOf('Це сік?', [sound('Це сік.'), sound('Це сік?')])?.text).toBe('Це сік?');
  });

  test.each([
    ['КАФЕ́', 'кафе́'], ['кафе', 'кафе́'], ['«Кафе́»!', 'Кафе́.'], ["сім'я́", 'сім’я́'], ['Так, дя́кую!', 'Так дя́кую.'],
  ])('defect class: “%s” stays silent although “%s” has the same words', (text, recording) => {
    expect(recordingOf(text, [sound(recording)])).toBeDefined();
  });

  test('defect class: a word plays its twin with another stress', () => {
    expect(recordingOf('за́мок', [sound('замо́к')])).toBeUndefined();
  });

  test('defect class: of two recordings with the same words an accident decides', () => {
    const [calm, glad, again] = [sound('Відчи́нено.', '/1.mp3'), sound('Відчи́нено!', '/2.mp3'), sound('відчи́нено', '/3.mp3')];
    expect(recordingOf('Відчи́нено!', [calm, glad, again])).toBe(glad);
    expect(recordingOf('відчи́нено', [calm, glad, again])).toBe(calm);
    expect(recordingOf('Відчи́нено!', [again, calm])).toBe(again);
  });
});

describe('which words of a text are a phrase', () => {
  test('defect class: a phrase is glued together from recordings of its words', () => {
    expect(heard('Так, дя́кую!', 'так', 'дя́кую')).toEqual([]);
    expect(heard('Це мій кіт.', 'це', 'мій', 'кіт')).toEqual([]);
    expect(heard('мо · ло · ко́', 'мо', 'ло', 'ко́')).toEqual([]);
  });

  test('defect class: a part of a sentence plays instead of the longest phrase', () => {
    expect(heard('Say Приві́т! Як спра́ви? now.', 'Приві́т!', 'Як спра́ви?', 'Приві́т! Як спра́ви?')).toEqual(['Приві́т! Як спра́ви?']);
    expect(heard('Приві́т! Як спра́ви?', 'Приві́т!')).toEqual(['Приві́т!']);
  });

  test('defect class: a letter, an ending or a word with a gap gets the button of a whole word', () => {
    expect(heard('The letter а, the ending -ти, ліс___ and Це … сік.', 'а', 'ти', 'ліс', 'це', 'сік')).toEqual([]);
  });

  test('defect class: a phrase that the speaker leaves open stays silent, or a gap to fill plays the words around it', () => {
    expect(heard('Your name goes after Мене́ зва́ти …', 'Мене́ зва́ти …')).toEqual(['Мене́ зва́ти …']);
    expect(heard('Приві́т! Мене́ зва́ти …', 'Приві́т!', 'Мене́ зва́ти …')).toEqual(['Приві́т!', 'Мене́ зва́ти …']);
    expect(heard('Це … сік.', 'Це … сік.', 'Це сік.', 'Це …')).toEqual([]);
    expect(findPhrases('Це …', [sound('це')])).toEqual([]);
  });

  test('defect class: a word beside a gap is whole because a comma stands between them', () => {
    const cut = (text: string, touch: object) => findPhrases(text, [sound('Так'), sound('Це сік.')], touch).map((phrase) => phrase.text);
    expect(cut(', це сік.', { before: 'gap' })).toEqual([]);
    expect(cut('Так, ', { after: 'gap' })).toEqual([]);
    expect(cut('. Це сік.', { before: 'gap' })).toEqual(['Це сік.']);
  });

  test('defect class: a word between bold and plain print is cut out of its sentence', () => {
    const parts = ['Це ', 'сік', ' means “This is juice”.'];
    const recordings = [sound('це'), sound('сік')];
    const cut = parts.map((part, index) => cutAloud(part, recordings, touching(parts)[index]).filter((piece) => piece.sound));
    expect(cut).toEqual([[], [], []]);
  });

  test('defect class: a text loses or changes a letter when it is cut', () => {
    const text = 'Which word comes after кафе́? Say “Це кафе́.”, not Кафе́ — це.';
    const pieces = cutAloud(text, [sound('кафе́'), sound('Це кафе́.')]);
    expect(pieces.map((piece) => piece.text).join('')).toBe(text);
    expect(pieces.filter((piece) => piece.sound).map((piece) => piece.text)).toEqual(['кафе́', 'Це кафе́.']);
  });
});
