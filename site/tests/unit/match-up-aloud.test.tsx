import { beforeEach, expect, test, vi } from 'vitest';
import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import MatchUpAloud from '@site/src/components/MatchUpAloud';
import { playSound } from '@site/src/components/playSound';

vi.mock('@site/src/components/playSound', () => ({ playSound: vi.fn() }));

const pairs = [
  { left: 'Кана́да', right: 'з Кана́ди' },
  { left: 'По́льща', right: 'з По́льщі' },
];
const sounds = { 'Кана́да': '/kanada.mp3', 'По́льща': '/polshcha.mp3' };
const whole = { 'з Кана́ди': '/z-kanady.mp3', 'з По́льщі': '/z-polshchi.mp3' };

/** Taps the left tile of one pair and the right tile of another; returns what was played, in order. */
async function tap(container: HTMLElement, left: number, right: number): Promise<string[]> {
  vi.mocked(playSound).mockClear();
  for (const [side, index] of [['left', left], ['right', right]]) {
    await userEvent.click(container.querySelector(`[data-activity="match-${side}-tile"][data-original-index="${index}"]`)!);
  }
  return vi.mocked(playSound).mock.calls.map(([url]) => url).filter((url) => url !== undefined);
}

beforeEach(() => vi.mocked(playSound).mockClear());

// Defect class: the learner makes a right pair and hears only its left word, never the whole answer.
test('a right pair plays its whole answer after the left word', async () => {
  const { container } = render(<MatchUpAloud pairs={pairs} sounds={sounds} whole={whole} />);
  expect(await tap(container, 0, 0)).toEqual(['/kanada.mp3', '/z-kanady.mp3']);
});

// Defect class: the sound gives a wrong pair away, or passes it off as right.
test('a wrong pair plays no whole answer', async () => {
  const { container } = render(<MatchUpAloud pairs={pairs} sounds={sounds} whole={whole} />);
  expect(await tap(container, 0, 1)).toEqual(['/kanada.mp3']);
});

// Defect class: a lesson without whole answers breaks or plays something new.
test('a lesson without whole answers plays the left word only', async () => {
  const { container } = render(<MatchUpAloud pairs={pairs} sounds={sounds} />);
  expect(await tap(container, 1, 1)).toEqual(['/polshcha.mp3']);
});
