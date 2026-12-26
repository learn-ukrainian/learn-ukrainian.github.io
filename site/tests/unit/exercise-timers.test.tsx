import { fireEvent, render, screen } from '@testing-library/react';
import { expect, test, vi } from 'vitest';
import Classify from '@site/src/components/Classify';
import ImageToLetter from '@site/src/components/ImageToLetter';
import Transcription from '@site/src/components/Transcription';

test('unmount cancels pending exercise feedback and cursor timers, even after rapid clicks', () => {
  vi.useFakeTimers();
  try {
    const lesson = render(
      <>
        <ImageToLetter items={[{ emoji: '🍎', answer: 'A', distractors: ['B', 'C'] }]} />
        <Classify categories={[{ label: 'Odd', items: ['1', '3'] }, { label: 'Even', items: ['2'] }]} />
        <Transcription title="Copy" original="abc" answer="abc" />
      </>,
    );
    fireEvent.click(screen.getByRole('button', { name: 'B' }));
    fireEvent.click(screen.getByRole('button', { name: 'C' }));
    for (const item of ['1', '3']) {
      fireEvent.click(screen.getByText(item));
      fireEvent.click(screen.getByText('Even'));
    }
    fireEvent.click(screen.getByTitle('yat'));
    fireEvent.click(screen.getByTitle('big yus'));

    expect(vi.getTimerCount()).toBeGreaterThan(0);
    lesson.unmount();
    expect(vi.getTimerCount()).toBe(0);
  } finally {
    vi.useRealTimers();
  }
});
