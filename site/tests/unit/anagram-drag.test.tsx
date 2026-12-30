import { fireEvent, render, within } from '@testing-library/react';
import { renderToString } from 'react-dom/server';
import { expect, test } from 'vitest';
import { AnagramQuestion } from '@site/src/components/Anagram';
import { FillInQuestion } from '@site/src/components/FillIn';
import MatchUp from '@site/src/components/MatchUp';
import { UnjumbleQuestion } from '@site/src/components/Unjumble';
import { FillInQuestion as KitFillInQuestion } from '../../../packages/activity-kit/src/components/FillIn';

function cancelDrag(tile: HTMLElement) {
  // Escape ends the source drag without dispatching a drop.
  const cancelled = { dropEffect: 'none' };
  fireEvent.dragStart(tile, { dataTransfer: cancelled });
  fireEvent.dragEnd(tile, { dataTransfer: cancelled });
}

function drag(tile: HTMLElement, target: HTMLElement) {
  const dataTransfer = {};
  fireEvent.dragStart(tile, { dataTransfer });
  fireEvent.dragOver(target, { dataTransfer });
  fireEvent.drop(target, { dataTransfer });
  fireEvent.dragEnd(tile, { dataTransfer });
}

test.each([
  ['Anagram', <AnagramQuestion scrambled="a b c" answer="cab" />, 'letter-bank', 'answer-zone'],
  ['Unjumble', <UnjumbleQuestion words="a / b / c" answer="a b c" />, 'word-bank', 'sentence-builder'],
] as const)('%s ignores foreign drops after cancelling in either direction', (_, question, bank, answer) => {
  const { container, getByRole } = render(
    <>
      {question}
      <AnagramQuestion scrambled="x y z" answer="xyz" />
    </>,
  );
  const zone = (name: string) => container.querySelector<HTMLElement>(`[data-activity="${name}"]`)!;
  const tile = () => getByRole('button', { name: 'a' });
  const other = getByRole('button', { name: 'x' });

  cancelDrag(tile());
  drag(other, zone(answer));
  expect(zone(bank)).toContainElement(tile());

  drag(tile(), zone(answer));
  cancelDrag(tile());
  drag(other, zone(bank));
  expect(zone(answer)).toContainElement(tile());
  drag(tile(), zone(bank));
  expect(zone(bank)).toContainElement(tile());
});

test.each([
  ['site', FillInQuestion],
  ['kit', KitFillInQuestion],
] as const)('%s FillIn does not submit a cancelled choice on a foreign drop', (_, Question) => {
  const { container, getByRole } = render(
    <>
      <Question sentence="Pick ___" answer="a" options={['a', 'b']} />
      <AnagramQuestion scrambled="x y z" answer="xyz" />
    </>,
  );
  const blank = container.querySelector<HTMLElement>('[data-activity="fillin-blank"]')!;
  const choice = getByRole('button', { name: 'a' });
  cancelDrag(choice);
  drag(getByRole('button', { name: 'x' }), blank);
  expect(choice).toBeInTheDocument();
  drag(choice, blank);
  expect(blank).toHaveTextContent('a');
});

test('MatchUp keeps server live region IDs through hydration and a match', () => {
  const board = (
    <MatchUp instruction="Connect" matchedPairCoding="semantic-four" pairs={[{ left: 'one', right: '1' }]} />
  );
  const container = document.body.appendChild(document.createElement('div'));
  container.innerHTML = renderToString(board);
  const ids = () => Array.from(container.querySelectorAll('[aria-live="polite"][id]'), el => el.id);
  const serverIds = ids();
  expect(new Set(serverIds).size).toBe(2);

  render(board, { container, hydrate: true });
  fireEvent.click(within(container).getByText('one'));
  fireEvent.click(within(container).getByText('1'));
  expect(ids()).toEqual(serverIds);
});
