import { expect, test } from 'vitest';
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
      expect(credited.get(`conversation-${take}`)?.voice).toBe('computer-Achernar and computer-Puck');
      expect(found.has(take)).toBe(false);
      found.set(take, turns.map(turn => turn.url.slice(base.length, -'.mp3'.length)));
    }
  }
  expect(found).toEqual(expected);
});
