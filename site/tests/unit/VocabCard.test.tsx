import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import VocabCard from '@site/src/components/VocabCard';

describe('VocabCard', () => {
  it('renders taught forms compactly under lemma when forms prop is provided', () => {
    const words = [
      {
        word: 'брат',
        forms: ['бра́та', 'бра́тові'],
        examples: [],
      },
    ];
    const { rerender } = render(<VocabCard words={words} />);

    expect(screen.getByText('брат')).toBeInTheDocument();
    expect(screen.getByText('бра́та, бра́тові')).toBeInTheDocument();
    // An untitled card can hold review words, so its heading must not call them new.
    expect(screen.getByRole('heading', { level: 3 }).textContent).toBe('Словник');
    // The English fallback matches the title baked into the published legacy A1 pages.
    rerender(<VocabCard words={words} isUkrainian={false} />);
    expect(screen.getByRole('heading', { level: 3 }).textContent).toBe('Vocabulary');
  });

  it('renders without forms line when forms prop is absent or empty', () => {
    const { container } = render(
      <VocabCard
        words={[
          {
            word: 'сестра',
            examples: ['Це моя сестра.'],
          },
        ]}
      />,
    );

    expect(screen.getByText('сестра')).toBeInTheDocument();
    expect(screen.getByText('Це моя сестра.')).toBeInTheDocument();
    expect(container.querySelector('.vocabCardForms')).toBeNull();
  });
});
