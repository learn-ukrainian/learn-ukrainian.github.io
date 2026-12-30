import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import DialogueBox from '@site/src/components/DialogueBox';
import Order from '@site/src/components/Order';
import { resetPageClipPlayerForTest } from '@site/src/lib/audio/clip-playback';

const conversation = { url: '/audio/whole.mp3', text: 'Це сік? Так, це сік.' };
const lines = ['Так, це сік.', 'Це сік?'];
const whole = () => screen.queryByRole('button', { name: 'Play the conversation' });
let heard: string[];

beforeEach(() => {
  heard = [];
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(function (this: HTMLMediaElement) {
    heard.push(new URL(this.src, 'http://localhost').pathname);
    return Promise.resolve();
  });
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {});
});
afterEach(() => { cleanup(); resetPageClipPlayerForTest(); vi.restoreAllMocks(); });

test('defect class: a dialogue has two buttons for the whole of it, or a line and the whole play on together', () => {
  const exchanges = [{ speaker: 'Nina', text: 'Це сік?', audioUrl: '/audio/line.mp3' }, { speaker: 'Olena', text: 'Так, це сік.' }];
  render(<DialogueBox isUkrainian={false} exchanges={exchanges} conversation={conversation} />);
  expect(screen.queryByRole('button', { name: 'Play dialogue' })).toBeNull();
  fireEvent.click(whole()!);
  expect(whole()!.getAttribute('aria-pressed')).toBe('true');
  fireEvent.click(screen.getByRole('button', { name: /^Play line 1/ }));
  expect(whole()!.getAttribute('aria-pressed')).toBe('false');
  fireEvent.click(whole()!);
  expect(screen.queryByRole('button', { name: /^Stop line 1/ })).toBeNull();
  fireEvent.click(whole()!);
  expect(whole()!.getAttribute('aria-pressed')).toBe('false');
  expect(heard).toEqual(['/audio/whole.mp3', '/audio/line.mp3', '/audio/whole.mp3']);
});

test('defect class: a role-play offers sequence playback or plays a line after its recording ends', () => {
  const exchanges = [
    { speaker: 'Anna', text: 'First prompt', audioUrl: '/audio/first.mp3' },
    { speaker: 'You', text: 'My response' },
    { speaker: 'Anna', text: 'Second prompt', audioUrl: '/audio/second.mp3' },
  ];
  render(<DialogueBox isUkrainian={false} exchanges={exchanges} conversation={false} />);
  expect(screen.getAllByRole('button')).toHaveLength(2);
  expect(screen.getByText('My response')).toBeVisible();
  fireEvent.click(screen.getByRole('button', { name: /^Play line 1/ }));
  const player = vi.mocked(HTMLMediaElement.prototype.play).mock.contexts[0] as HTMLAudioElement;
  fireEvent.ended(player);
  expect(heard).toEqual(['/audio/first.mp3']);
  fireEvent.click(screen.getByRole('button', { name: /^Play line 3/ }));
  expect(heard).toEqual(['/audio/first.mp3', '/audio/second.mp3']);
});

test('defect class: the whole conversation tells the right order before the learner has it, or plays on without its button', () => {
  render(<Order isUkrainian={false} items={lines} correct_order={[1, 0]} conversation={conversation} />);
  const put = (...order: string[]) => {
    order.forEach((line) => fireEvent.click(screen.getByRole('button', { name: line })));
    expect(whole()).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
  };
  put('Так, це сік.', 'Це сік?');
  expect(whole()).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Try Again' }));
  put('Це сік?', 'Так, це сік.');
  const pause = vi.mocked(HTMLMediaElement.prototype.pause);
  fireEvent.click(whole()!);
  expect(heard).toEqual(['/audio/whole.mp3']);
  pause.mockClear();
  fireEvent.click(screen.getByRole('button', { name: 'Try Again' }));
  expect(pause).toHaveBeenCalled();
});
