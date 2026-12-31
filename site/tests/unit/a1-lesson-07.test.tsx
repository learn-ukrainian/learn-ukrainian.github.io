import { cleanup, fireEvent, render } from '@testing-library/react';
import { afterEach, describe, expect, test } from 'vitest';
import Trial from '@site/src/data/a1/lessons/lesson-07/Trial';
import { paths } from '@site/src/data/a1/lessons/lesson-07/sounds';
import list from '@site/src/data/a1/lessons/lesson-07/words-7.json';
import { typingReply } from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-07/lesson';
import { parseProse, soundsForEveryText, type LessonExercise } from '@site/src/trail-post/lesson/lesson';

function exercise<K extends LessonExercise['kind']>(number: number, kind: K) {
  const task = lesson.parts.flatMap(part => part.blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []))[number - 1];
  if (task?.kind !== kind) throw new Error(`Expected ${kind} at exercise ${number}`);
  return task as Extract<LessonExercise, { kind: K }>;
}

const correct = (options: { text: string; correct: boolean }[]) =>
  options.filter(option => option.correct).map(option => option.text);

test('a swapped door picture cannot send the learner through the exit or contradict the accessible labels', () => {
  const paths = new Set<string>();
  for (const item of exercise(3, 'quiz').questions!) {
    const svg = decodeURIComponent(item.image!.src.split(',')[1]);
    const labels = Array.from(new DOMParser().parseFromString(svg, 'image/svg+xml').querySelectorAll('text'), el => el.textContent);
    const signs = labels.filter(label => label?.startsWith('В'));
    expect(item.image!.alt.match(/ВИХІД|ВХІД/g)).toEqual(signs);
    const target = item.question.includes('go in') ? 'ВХІД' : 'ВИХІД';
    expect(item.host).toBeUndefined();
    const side = signs.indexOf(target);
    expect(labels.filter(label => label === 'A' || label === 'B')).toEqual(['A', 'B']);
    expect(correct(item.options)).toEqual([['Door A', 'Door B'][side]]);
    expect(item.sounds?.[0].text).toBe(target === 'ВХІД' ? 'Це вхід.' : 'Це ви́хід.');
    paths.add(`${target}-${side}`);
  }
  expect(paths.size).toBe(4);
});

test('moving the speaker around the corner reverses both location answers and their spoken hints', () => {
  const items = exercise(4, 'quiz').questions!;
  const sources = ['тут', 'там', 'там', 'тут'];
  expect(items.map(item => correct(item.options))).toEqual(sources.map(s => [s]));
  expect(items.map(item => Object.values(lesson.sounds).find(s => s.url === item.host?.url)?.text)).toEqual(sources);
  items.forEach((item, index) => {
    expect(item.question).toContain(`${index + 1} · ${index % 2 ? 'ВХІД' : 'ВИХІД'}`);
    const line = item.question.split(' · ')[1].replace('___', sources[index]);
    expect(item.sounds?.[0].text.replaceAll('́', '').replace(/\.$/, '').toLowerCase()).toBe(line.toLowerCase());
  });
});

test('the three contexts distinguish final marks without presenting isolated words as intonation models', () => {
  const items = exercise(6, 'quiz').questions!;
  const targets = ['Кафе́ відчи́нено?', 'Кафе́ відчи́нено!', 'Кафе́ відчи́нено.'];
  expect(items).toHaveLength(targets.length);
  expect(new Set(items.map(item => item.sounds?.[0].url)).size).toBe(3);
  for (const [index, item] of items.entries()) {
    expect(item.sounds?.[0].text).toBe(targets[index]);
    expect(item.host).toBeUndefined();
    expect(item.options.map(o => o.text).sort()).toEqual([...targets].sort());
    expect(correct(item.options)).toEqual([targets[index]]);
  }
});

test('door spelling rejects a swapped door and plays the matching whole sentence for both doors', () => {
  const items = exercise(11, 'type').items;
  const [entry, exit] = items;
  expect(exit.sound?.text).toBe('Це ви́хід.');
  expect(typingReply('це вихід', exit.answers)).toBe('');
  for (const item of items) {
    expect(item.sound).toBeDefined();
    expect(typingReply(item.sound!.text.replaceAll('́', ''), item.answers)).toBe('');
  }
  expect(typingReply('це вихід', entry.answers)).not.toBe('');
  expect(typingReply(entry.sound!.text, exit.answers)).not.toBe('');
});

test('equivalent smoking notices have the same meaning and never compete as answers or enter dictation', () => {
  const items = exercise(7, 'quiz').questions!.filter(q => /КУРИТИ|ПАЛИТИ/.test(q.question));
  expect(new Set(items.map(item => item.question)).size).toBe(2);
  for (const item of items) expect(correct(item.options)).toEqual(['No smoking']);
  for (const block of lesson.parts.flatMap(p => p.blocks)) {
    if (!('exercise' in block)) continue;
    const task = block.exercise;
    if (task.kind === 'quiz') {
      for (const item of task.questions!) {
        expect(item.options.filter(o => /курити|палити/i.test(o.text.replaceAll('́', ''))).length).toBeLessThan(2);
      }
    }
    if (task.kind === 'type') expect(task.items.flatMap(item => item.answers).join(' ').replaceAll('́', '')).not.toMatch(/курити|палити/i);
  }
});

test('the opening signs agree in both directions, from sign to action and from action to sign', () => {
  const items = exercise(5, 'quiz').questions!;
  expect(items.map(q => correct(q.options))).toEqual([['No'], ['Yes'], ['ВІДЧИНЕНО'], ['ЗАЧИНЕНО']]);
  expect(items[0].question).toContain('ЗАЧИНЕНО');
  expect(items[1].question).toContain('ВІДЧИНЕНО');
});

test('the times on the hanging sign agree with the questions about it, so no old opening time is left', () => {
  const scenes = lesson.parts.flatMap(part => part.blocks).flatMap(block => 'scene' in block && 'svg' in block.scene ? [block.scene] : []);
  const sign = scenes.find(scene => scene.alt.includes('hanging sign'))!;
  const drawn = Array.from(new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg">${sign.svg}</svg>`, 'image/svg+xml').querySelectorAll('text'), el => el.textContent);
  expect(drawn).toEqual(['ЗАЧИНЕНО', 'ВІДЧИНЕНО', '10:50', '11:00']);
  expect(sign.alt.match(/\d\d:\d\d/g)).toEqual(['10:50', '11:00']);
  const [before, after] = exercise(5, 'quiz').questions!;
  expect(before.question).toMatch(/10:50.*ЗАЧИНЕНО/);
  expect(after.question).toMatch(/eleven.*ВІДЧИНЕНО/);
});

test('the learner says the lines of the first visit, and every wrong choice explains itself', () => {
  const items = exercise(10, 'quiz').questions!;
  expect(items.map(item => correct(item.options))).toEqual([['вхід'], ['ви́хід'], ['зачи́нено'], ['Дя́кую!']]);
  const cafe = lesson.parts.flatMap(part => part.blocks).flatMap(block => 'table' in block && block.conversation?.url.endsWith('cafe.mp3') ? [block.conversation.text] : [])[0];
  for (const item of items) {
    expect(cafe.toLowerCase()).toContain(item.sounds![0].text.toLowerCase());
    expect(item.optionWhy).toHaveLength(item.options.length);
  }
});

test('each whole conversation and its printed turns link to cuts from the same take', () => {
  const expected = new Map([
    ['lesson-07-cafe', ['cafe-mariia-entrance', 'cafe-staff-directions', 'cafe-mariia-directions-thanks', 'cafe-staff-invite', 'cafe-mariia-door-thanks']],
    ['lesson-07-two-doors', ['two-doors-mariia-here', 'two-doors-staff-exit', 'two-doors-mariia-open', 'two-doors-staff-open', 'two-doors-mariia-thanks']],
  ]);
  const aloud = soundsForEveryText(lesson);
  expect(aloud).toBeTruthy();
  const found = new Map<string, string[]>();
  const credited = new Map(Object.entries(recordings));
  const base = '/audio/a1/lesson-07/';
  for (const { blocks } of lesson.parts) {
    for (const block of blocks) {
      if (!('table' in block) || !block.conversation) continue;
      const turns = block.table.filter(([speaker]) => speaker).map(([, line]) => {
        const tokens = parseProse(line, lesson.sounds, aloud || undefined);
        expect(tokens).toHaveLength(1);
        const [token] = tokens;
        if (token.type !== 'sound') throw new Error(`Turn has no recording: ${line}`);
        expect(token.sound.url).toMatch(/^\/audio\/a1\/lesson-07\/[^/]+\.mp3$/);
        return token.sound;
      });
      expect(block.conversation.text).toBe(turns.map(turn => turn.text).join(' '));
      const take = block.conversation.url.slice(`${base}conversation-`.length, -'.mp3'.length);
      expect(block.conversation.url).toBe(`${base}conversation-${take}.mp3`);
      expect(credited.get(`conversation-${take}`)?.voice).toBe('computer-Leda and computer-Puck');
      expect(found.has(take)).toBe(false);
      found.set(take, turns.map(turn => turn.url.slice(base.length, -'.mp3'.length)));
    }
  }
  expect(found).toEqual(expected);
});

describe('the spoken street-sign lesson', () => {
  afterEach(cleanup);
  const page = () => render(<Trial files={paths} sources={paths} />).container;

  test('every choice allows correction, including the two different vowels in the exit sign', () => {
    const questions = page().querySelectorAll('fieldset');
    // One-based positions in the author’s key, including the positions among vowels only.
    const key = [
      2, 1, 3, 4, 5, 1, 2, 6, 3, 2, 1, 1,
      2, 3, 1, 1, 2, 3, 3, 1, 2, 3, 2, 2,
      1, 2, 3, 2, 2, 1, 2, 1, 2, 2, 2,
    ];
    expect(questions).toHaveLength(key.length);
    questions.forEach((question, i) => {
      const choices = question.querySelectorAll('button.choice');
      expect(question.querySelector('[role=status]')).toBeNull();
      fireEvent.click(choices[key[i] % choices.length]);
      expect(question.querySelector('[role=status]')?.textContent, 'wrong choice ' + (i + 1)).toContain('Try again');
      fireEvent.click(question.querySelectorAll('button.choice')[key[i] - 1]);
      expect(question.querySelector('[role=status]')?.textContent, 'retry ' + (i + 1)).toContain('Correct');
      fireEvent.click(choices[key[i] % choices.length]);
      expect(choices[key[i] - 1].getAttribute('aria-pressed')).toBe('true');
    });
  });

  test('listening prompts conceal their text and replay key until attempted, reading choices have no sound hint', () => {
    const lesson = page();
    for (const id of ['international', 'warnings', 'facades']) {
      expect(lesson.querySelector('#' + id + ' fieldset [data-say]')).toBeNull();
    }
    const punctuation = lesson.querySelector('#punctuation')!;
    const items = punctuation.querySelectorAll('fieldset');
    expect(items).toHaveLength(6);
    items.forEach((item, index) => {
      expect(punctuation.textContent).not.toContain('Replay 3, 5 and 2');
      expect(item.querySelector('[lang=uk], [data-say]')).toBeNull();
      expect(item.querySelector('.face')?.getAttribute('aria-label')).toBe('Narrator. Play the prompt');
      fireEvent.click(item.querySelectorAll('button.choice')[[1, 2, 0, 0, 1, 2][index]]);
      expect(item.querySelector('.turn .visually-hidden')?.textContent).toBe('Narrator');
      expect(item.querySelector('.turn .who')).toBeNull();
      expect(item.querySelector('.turn .face')?.getAttribute('aria-label')?.at(-1)).toBe('?!..?!'[index]);
    });
    expect(punctuation.textContent).toContain('Replay 3, 5 and 2');
    for (const item of lesson.querySelectorAll('#stress fieldset')) {
      expect(item.textContent).not.toContain('\u0301');
      expect(item.querySelector('[data-say]')).toBeNull();
    }
  });

  test('a cover hides only the preceding models and keeps dictation and later lessons usable', () => {
    const lesson = page();
    const section = lesson.querySelector('#dictation')!;
    const cover = section.querySelector('button[aria-controls]')!;
    const models = document.getElementById(cover.getAttribute('aria-controls')!)!;
    expect(models.querySelector('.joined')).not.toBeNull();
    fireEvent.click(cover);
    expect(models.getAttribute('aria-hidden')).toBe('true');
    expect(section.querySelector('.face')?.closest('[inert]')).toBeNull();
    expect(lesson.querySelector('#lunch')?.closest('[inert]')).toBeNull();
    expect(section.querySelectorAll('[aria-label="Blank writing line"]')).toHaveLength(4);
    fireEvent.click(cover);
    expect(models.getAttribute('aria-hidden')).toBe('false');
    expect(section.querySelector('[role=img][aria-label*="Blank"]')?.querySelector('text')).toBeNull();
    expect(section.querySelector('.model')).toBeNull();
    fireEvent.click(section.querySelector('.attempt button')!);
    expect(section.querySelectorAll('.model .joined')).toHaveLength(4);
    expect(section.querySelectorAll('.model .turn [data-say].face')).toHaveLength(3);
  });

  test('the juice conversation and illustration stay hidden through a first miss', () => {
    const section = page().querySelector('#food')!;
    const choices = section.querySelectorAll('button.choice');
    const revealed = () => section.querySelector('[data-say$="more-juice-1.mp3"], [aria-label*="nearly empty"]');
    expect(revealed()).toBeNull();
    fireEvent.click(choices[0]);
    expect(revealed()).toBeNull();
    fireEvent.click(choices[1]);
    expect(section.querySelector('[data-say$="more-juice-1.mp3"]')).not.toBeNull();
    expect(section.querySelector('[aria-label*="nearly empty"]')).not.toBeNull();
  });

  test('each menu destination has the same number and title as its visible heading', () => {
    const lesson = page();
    for (const option of lesson.querySelectorAll<HTMLOptionElement>('nav option:not([disabled])')) {
      const heading = document.getElementById(option.value)?.querySelector('h1,h2');
      expect(heading?.textContent?.replace(/[▶🎧✍️📖]/gu, '').replace(/\s+/g, ' ').trim()).toBe(option.textContent);
    }
    expect(lesson.querySelector('footer a[href$="/lesson-08/"]')).not.toBeNull();
  });

  test('the final list plays each requested reading in context and keeps silent entries out of the tab order', () => {
    const rows = page().querySelectorAll('#words li');
    const entries = list.groups.flatMap(group => group.items);
    expect(rows).toHaveLength(entries.length);
    entries.forEach((entry, i) => {
      const button = rows[i].querySelector('button');
      if (!entry.line) {
        expect(button).toBeNull();
        expect(rows[i].textContent).toContain(entry.en);
      } else {
        expect(button?.getAttribute('data-say')).toMatch(/^\/audio\/a1\//);
      }
      if (entry.picture) expect(rows[i].querySelector('svg')).not.toBeNull();
    });
    const row = entries.findIndex(entry => entry.uk === 'де');
    expect(rows[row].querySelector('button')?.getAttribute('data-say')).toMatch(/where-entrance\.mp3$/);
  });
});
