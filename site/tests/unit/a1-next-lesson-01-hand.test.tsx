import '@testing-library/jest-dom/vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Handwriting, LetterCard } from '../../src/data/a1/next/lesson-01/hand';
import { layout } from '../../src/data/a1/next/lesson-01/hand/strokes';

// Read the landings from the actual SVG commands, ignoring Bézier controls.
function landings(d: string) {
  return d.split(/[MLC]/).slice(1).map(segment => segment.split(' ').at(-1)!.split(',').map(Number));
}

describe('lesson 1 pen paths', () => {
  it('restarts each arch of т above halfway on the preceding leg', () => {
    const { strokes } = layout('т');
    expect(strokes).toHaveLength(3);
    const top = strokes[0].start[1];
    const base = landings(strokes[0].d).at(-1)![1];
    for (const i of [1, 2]) {
      const [x, y] = strokes[i].start;
      const [foot] = landings(strokes[i - 1].d).at(-1)!;
      expect(y).toBeGreaterThan(top);
      expect(y).toBeLessThan((top + base) / 2);
      expect(x - foot).toBeCloseTo((base - y) * Math.tan(25 * Math.PI / 180));
      expect(Math.min(...landings(strokes[i].d).map(p => p[1]))).toBe(top);
    }
  });

  it('lifts at the left edge of an oval and closes it from the upper right', () => {
    for (const pair of ['ма', 'та', 'то', 'ка', 'Ма', 'Ка', 'Та', 'ао']) {
      const { strokes } = layout(pair);
      expect(strokes, pair).toHaveLength(layout(pair[0]).strokes.length + 1);
      // The roof is written last but never leads into the next letter.
      const touch = landings(strokes.at(pair[0] === 'Т' ? -3 : -2)!.d).at(-1)!;
      const oval = landings(strokes.at(-1)!.d);
      expect(oval, pair).toContainEqual(touch);
      expect(oval[0][0]).toBeGreaterThan(touch[0]);
      expect(oval[0][1]).toBeLessThan(touch[1]);
      expect(oval.slice(1)).toContainEqual(oval[0]);
    }
  });

  it('joins capital Т from the third leg without drawing a slash from its roof', () => {
    const [, , leg, roof] = layout('Т').strokes;
    for (const pair of ['Та', 'То']) {
      const { strokes } = layout(pair);
      expect(landings(strokes[3].d), pair).toEqual(landings(roof.d));
      const joined = landings(strokes[2].d);
      const tail = landings(leg.d);
      expect(joined.slice(0, tail.length), pair).toEqual(tail);
      expect(joined.length, pair).toBeGreaterThan(tail.length);
    }
  });

  it('finishes the roof before starting a high join or low hook from the foot of Т', () => {
    const capital = layout('Т').strokes;
    const foot = landings(capital[2].d).at(-1);
    for (const word of ['Ту', 'Тм', 'Тк', 'Тт', 'Тут']) {
      const { strokes } = layout(word);
      expect(strokes.slice(0, 4), word).toEqual(capital);
      expect(strokes[4].start, word).toEqual(foot);
      expect(strokes.length, word).toBe(4 + layout(word.slice(1)).strokes.length);
    }
  });

  it('keeps joined tails moving through high entries and the low hook', () => {
    for (const pair of ['ту', 'ут', 'ак', 'ам', 'ат']) {
      const expected = layout(pair[0]).strokes.length + layout(pair[1]).strokes.length - 1;
      const { strokes } = layout(pair);
      expect(strokes, pair).toHaveLength(expected);
      for (const { d } of strokes) expect(d.match(/M/g)).toHaveLength(1);
    }
  });

  it('sets the pen down at the foot of о for a short rising stroke into м', () => {
    const { strokes } = layout('ом');
    expect(strokes).toHaveLength(2);
    const [foot, hook, turn] = landings(strokes[1].d);
    expect(landings(strokes[0].d)).toContainEqual(foot);
    expect(foot[1]).toBe(60);
    expect(hook[0]).toBeGreaterThan(foot[0]);
    expect(hook[1]).toBeLessThan(foot[1]);
    expect(turn[1]).toBe(foot[1]);
  });

  it('turns У on the middle and base lines, with the curl ending above the base', () => {
    const heights = landings(layout('У').strokes[0].d).map(p => p[1]);
    const middle = layout('т').strokes[0].start[1];
    const base = Math.max(...heights);
    expect(base - Math.min(...heights)).toBe(2.5 * (base - middle));
    expect(Math.max(...heights.slice(0, heights.lastIndexOf(Math.min(...heights))))).toBe(middle);
    expect(heights.at(-1)).toBeLessThan(base);
    expect(heights.at(-1)).toBeGreaterThan(middle);
  });

  it('takes the comma below the line and gives a question mark its own dot', () => {
    const count = layout('мак').strokes.length;
    expect(landings(layout('мак,').strokes[count].d).at(-1)![1]).toBeGreaterThan(60);
    const question = layout('мак?').strokes;
    expect(question).toHaveLength(count + 2);
    expect(question.at(-1)!.start[1]).toBe(layout('мак.').strokes.at(-1)!.start[1]);
  });

  it('offers the description on demand and a numbered still before playback', () => {
    render(<Handwriting text="т">Steps</Handwriting>);
    const still = screen.getByRole('img', { name: /stroke order/i });
    expect(Array.from(still.querySelectorAll('text'), el => el.textContent)).toEqual(['1', '2', '3']);
    const description = screen.getByText('Steps');
    expect(description).not.toHaveAttribute('open');
    fireEvent.click(screen.getByText('How to write it'));
    expect(description).toHaveAttribute('open');
  });

  it('provides handwriting alongside the name and hint for all 33 cards', () => {
    for (const upper of 'АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ') {
      const card = render(<LetterCard upper={upper} name="Name slot" sound="Sound" hint="Hint slot" video={null} />);
      expect(card.getByRole('img', { name: new RegExp(upper) })).toBeVisible();
      expect(card.getByText('Name slot')).toBeVisible();
      expect(card.getByText('Hint slot')).toBeVisible();
      card.unmount();
    }
  });
});
