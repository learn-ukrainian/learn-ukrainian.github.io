import '@testing-library/jest-dom/vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Handwriting, LetterCard } from '../../src/data/a1/next/lesson-02/hand';
import { layout } from '../../src/data/a1/next/lesson-02/hand/strokes';
import { layout as firstLesson } from '../../src/data/a1/next/lesson-01/hand/strokes';

// Read the actual ink, excluding the Bézier control points.
function points(d: string) {
  return d.split(/[MLC]/).slice(1).map(s => s.split(' ').at(-1)!.split(',').map(Number));
}
const middle = firstLesson('т').strokes[0].start[1];
const base = points(firstLesson('т').strokes[0].d).at(-1)![1];

describe('lesson 2 copybook', () => {
  it('keeps the previous models and the separate roof of Т intact', () => {
    for (const word of ['мама', 'тут', 'так', 'Том', 'тато', 'мак', 'там']) {
      const paths = (model: ReturnType<typeof layout>) => model.strokes.map(({ d }) =>
        d.replace(/[\d.]+/g, n => Number(n).toFixed(5)));
      expect(paths(layout(word)), word).toEqual(paths(firstLesson(word)));
    }
  });

  it('reaches the top line at 2½ small letters and gives only small і a low dot', () => {
    for (const upper of 'НІЕСЦЛ') {
      const heights = (letter: string) => points(layout(letter).strokes[0].d).map(p => p[1]);
      const lower = heights(upper.toLowerCase());
      expect(Math.min(...lower)).toBe(middle);
      expect(Math.max(...lower)).toBeGreaterThanOrEqual(base);
      expect(base - Math.min(...heights(upper))).toBe(2.5 * (base - middle));
    }
    const [stem, dot] = layout('і').strokes;
    expect(dot.start[1]).toBe(middle - (middle - Math.min(...points(layout('І').strokes[0].d).map(p => p[1]))) / 4);
    expect(dot.start[0]).toBeGreaterThan(stem.start[0]);
    expect(layout('І').strokes).toHaveLength(1);
  });

  it('sets the н bar halfway up and starts the Н loop on the first stem at the middle line', () => {
    const [left, bar, right] = layout('н').strokes;
    const foot = points(left.d).at(-1)!;
    expect(bar.start).toEqual([(left.start[0] + foot[0]) / 2, (middle + base) / 2]);
    expect(points(right.d)).toContainEqual(points(bar.d).at(-1));
    const [stem, loop] = layout('Н').strokes;
    expect(stem.d).toBe(layout('І').strokes[0].d);
    const [, top, leg] = points(stem.d);
    expect(loop.start[1]).toBe(middle);
    expect(loop.start[0]).toBeCloseTo(top[0] + (leg[0] - top[0]) * middle / leg[1]);
    expect(Math.min(...points(loop.d).map(p => p[1]))).toBe(top[1]);
  });

  it('rounds both legs on the base and rises before the short crossing loop of ц and Ц', () => {
    for (const letter of 'цЦ') {
      const path = points(layout(letter).strokes[0].d);
      const dip = path.findIndex(([, y]) => y > base);
      const turns = path.slice(0, dip - 1).filter(([, y]) => y === base);
      expect(turns).toHaveLength(2);
      expect(path[dip - 2][1]).toBeLessThan(base);
      expect(path[dip - 2][0]).toBeGreaterThan(turns[1][0]);
      expect(path.slice(dip)).toContainEqual(path[dip - 1]);
      expect(Math.max(...path.map(p => p[1]))).toBeLessThan(2 * base - middle);
      expect(path.at(-1)![1]).toBeLessThan(base);
    }
  });

  it('runs continuously up to a stem, through middle е or into the low hook', () => {
    const e = points(layout('е').strokes[0].d);
    expect(e[0][1]).toBe((middle + base) / 2);
    expect(e.slice(1)).toContainEqual(e[0]);
    for (const pair of ['ні', 'кі', 'ін', 'ік', 'не', 'це', 'се', 'ел', 'лі', 'іт', 'сі', 'Ні', 'Це', 'Ем', 'Лі', 'Се']) {
      const { strokes } = layout(pair);
      const first = layout(pair[0]).strokes;
      const second = layout(pair[1]).strokes;
      expect(strokes, pair).toHaveLength(first.length + second.length - 1);
      const tail = first[pair[0] === 'і' ? 0 : first.length - 1];
      const joined = strokes.find(s => s.d.startsWith(tail.d))!;
      expect(joined.d.match(/M/g), pair).toHaveLength(1);
      const entry = points(joined.d).slice(-points(second[0].d).length);
      expect(entry.map(p => p[1]), pair).toEqual(points(second[0].d).map(p => p[1]));
    }
  });

  it('lifts after reaching the left edge of an oval, including after dotted і', () => {
    for (const pair of ['іс', 'но', 'ло', 'на', 'кіно', 'ніс', 'ліс', 'село', 'Інна']) {
      const { strokes } = layout(pair);
      const oval = points(strokes.at(-1)!.d);
      const tip = points(strokes.at(pair.endsWith('іс') ? -3 : -2)!.d).at(-1)!;
      expect(oval, pair).toContainEqual(tip);
      expect(oval[0][0]).toBeGreaterThan(tip[0]);
      expect(oval[0][1]).toBeLessThan(tip[1]);
    }
  });

  it('dips from the closed о into high stems but lifts to bridge from the foot of о or І', () => {
    for (const pair of ['ок', 'он', 'от']) {
      const first = points(layout(pair).strokes[0].d);
      const closing = first.findLastIndex(([x,y]) => x === first[0][0] && y === first[0][1]);
      expect(closing).toBeGreaterThan(0);
      expect(first[closing + 1][1]).toBe(middle);
      expect(first[closing + 2][1]).toBe(base);
      expect(layout(pair).strokes).toHaveLength(layout(pair[1]).strokes.length);
    }
    for (const word of ['ом', 'ол', 'Інна']) {
      const [letter, bridge] = layout(word).strokes;
      expect(points(letter.d), word).toContainEqual(bridge.start);
      expect(bridge.start[1]).toBe(base);
      const [, entry, turn] = points(bridge.d);
      expect(entry[0]).toBeGreaterThan(bridge.start[0]);
      expect(entry[1]).toBe(word.startsWith('І') ? middle : layout('л').strokes[0].start[1]);
      expect(turn[1]).toBe(base);
    }
  });

  it('keeps one-character words and ellipses at the same guide scale as their neighbours', () => {
    render(<Handwriting text="ліс і …" />);
    const [, word, single, dots] = screen.getAllByRole('img');
    const scale = (svg: Element) => Number(svg.getAttribute('width')) / Number(svg.getAttribute('viewBox')!.split(' ')[2]);
    expect(scale(single)).toBeCloseTo(scale(word));
    expect(scale(dots)).toBeCloseTo(scale(word));
  });

  it('uses the same ink on the reference cards, numbered still and replay, with details on request', () => {
    for (const upper of 'НІЕСЦЛ') {
      const view = render(<LetterCard upper={upper} name="Name" sound="Sound" hint="Hint" video={null} />);
      const sample = screen.getByRole('img');
      const pair = layout(upper + ' ' + upper.toLowerCase());
      for (const { d } of pair.strokes) expect(sample.querySelector(`path[d="${d}"]`)).toBeVisible();
      view.unmount();
    }
    render(<Handwriting text="Це …">Steps</Handwriting>);
    const [player, first, second] = screen.getAllByRole('img');
    for (const { d } of layout('Це').strokes) {
      expect(first.querySelector(`path[d="${d}"]`)).toBeVisible();
      expect(player.querySelector(`path[d="${d}"]`)).toBeVisible();
    }
    expect(Array.from(second.querySelectorAll('text'), el => el.textContent)).toEqual(['2', '3', '4']);
    expect(screen.getByRole('button', { name: /slowly again/i })).toBeEnabled();
    const details = screen.getByText('Steps');
    expect(details).not.toHaveAttribute('open');
    fireEvent.click(screen.getByText('How to write it'));
    expect(details).toHaveAttribute('open');
  });
});
