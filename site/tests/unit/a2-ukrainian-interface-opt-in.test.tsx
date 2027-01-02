// @vitest-environment node
/**
 * Opt-in Ukrainian-only interface tests for Trail Post lesson shell and
 * activity components (Trial A2 Lesson 67, #14771), verifying zero English
 * leaks when opted in while keeping all A1 defaults unchanged.
 *
 * Defect classes covered:
 * - activity_help_missing_order_or_english_aria_label_on_a2
 * - kit_activity_help_missing_order_or_english_aria_label
 * - error_correction_english_word_aria_label_on_a2
 * - fill_in_english_empty_choice_or_gap_audio_label_on_a2
 * - say_word_and_spoken_choice_english_audio_labels_or_css_error
 * - quiz_english_clip_numbering_or_choice_audio_label_in_ukrainian
 * - group_sort_english_choice_audio_label_in_ukrainian_only
 * - order_and_dialogue_box_whole_conversation_english_leak
 * - trail_post_frame_english_html_attrs_or_page_version_on_a2
 * - lesson_page_throws_or_leaks_english_on_a2_ukrainian_only
 * - lesson_block_and_exercise_english_chrome_or_missing_error_correction
 * - ssr_lesson_exercise_ukrainian_only_english_leak_or_english_order_help_regression
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { getContainerRenderer } from '@astrojs/react/container-renderer';
import { cleanup, fireEvent, render, within } from '@testing-library/react';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { loadRenderers } from 'astro:container';
import { Window } from 'happy-dom';
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, test, vi } from 'vitest';

import KitActivityHelp from '../../../packages/activity-kit/src/components/ActivityHelp';
import ActivityHelp from '@site/src/components/ActivityHelp';
import DialogueBox from '@site/src/components/DialogueBox';
import ErrorCorrection, { ErrorCorrectionItem } from '@site/src/components/ErrorCorrection';
import FillIn, { FillInQuestion } from '@site/src/components/FillIn';
import GroupSort from '@site/src/components/GroupSort';
import Order from '@site/src/components/Order';
import Quiz from '@site/src/components/Quiz';
import SayWord, { WholeConversation } from '@site/src/components/SayWord';
import TrailPostA1Frame from '@site/src/trail-post/frame/TrailPostA1Frame.astro';
import type { Lesson, LessonBlock as LessonBlockData, LessonExercise as LessonExerciseData } from '@site/src/trail-post/lesson/lesson';
import LessonBlock from '@site/src/trail-post/lesson/LessonBlock.astro';
import LessonExercise from '@site/src/trail-post/lesson/LessonExercise.astro';
import LessonPage from '@site/src/trail-post/lesson/LessonPage.astro';

vi.mock('@site/src/components/playSound', () => ({ playSound: vi.fn(() => 1) }));

const DOM_KEYS = [
  'window',
  'document',
  'HTMLElement',
  'Element',
  'Node',
  'DocumentFragment',
  'Event',
  'MouseEvent',
  'KeyboardEvent',
  'CustomEvent',
  'MutationObserver',
  'getComputedStyle',
  'navigator',
] as const;

let activeWindow: Window | null = null;
const savedGlobals = new Map<string, PropertyDescriptor | undefined>();

function installDom() {
  activeWindow = new Window({ url: 'http://localhost/' });
  for (const key of DOM_KEYS) {
    savedGlobals.set(key, Object.getOwnPropertyDescriptor(globalThis, key));
    Object.defineProperty(globalThis, key, {
      value: key === 'window' ? activeWindow : (activeWindow as any)[key],
      configurable: true,
      writable: true,
    });
  }
}

async function uninstallDom() {
  cleanup();
  for (const key of DOM_KEYS) {
    const desc = savedGlobals.get(key);
    if (desc) Object.defineProperty(globalThis, key, desc);
    else delete (globalThis as any)[key];
  }
  savedGlobals.clear();
  if (activeWindow) {
    await activeWindow.happyDOM.close();
    activeWindow = null;
  }
}

const setPath = (path: string) => {
  window.history.replaceState({}, '', path);
};

let containerPromise: Promise<AstroContainer> | undefined;
const getContainer = () => {
  containerPromise ??= loadRenderers([getContainerRenderer()]).then((renderers) =>
    AstroContainer.create({ renderers }),
  );
  return containerPromise;
};

describe('React activity components opt-in Ukrainian mode', () => {
  beforeAll(() => {
    installDom();
  });

  afterAll(async () => {
    await uninstallDom();
  });

  beforeEach(() => {
    document.documentElement.dataset.chromeLocale = 'en';
    setPath('/');
  });

  afterEach(() => {
    cleanup();
    document.documentElement.dataset.chromeLocale = 'en';
    setPath('/');
  });

describe('ActivityHelp (site & activity-kit)', () => {
  test('defect class: activity_help_missing_order_or_english_aria_label_on_a2', () => {
    setPath('/a2/lesson-67/');

    const view = render(<ActivityHelp activityType="order" isUkrainian={true} />);
    const orderHelpBtn = view.getByRole('button', { name: 'Як працює ця вправа?' });
    expect(orderHelpBtn).toHaveAttribute('aria-label', 'Як працює ця вправа?');
    fireEvent.click(orderHelpBtn);
    expect(view.getByText('Розставте по порядку')).toBeInTheDocument();
    expect(
      view.getByText('Розташуйте репліки або елементи у правильному порядку та натисніть «Перевірити».'),
    ).toBeInTheDocument();

    view.rerender(<ActivityHelp activityType="quiz" isUkrainian={true} />);
    expect(view.getByRole('button', { name: 'Як працює ця вправа?' })).toHaveAttribute(
      'aria-label',
      'Як працює ця вправа?',
    );

    // Unchanged A1 / non-Ukrainian default: English Order has no help button (returns null)
    cleanup();
    setPath('/');
    const enOrderView = render(<ActivityHelp activityType="order" isUkrainian={false} />);
    expect(enOrderView.container.innerHTML).toBe('');
    expect(enOrderView.queryByRole('button')).toBeNull();

    // Unchanged A1 / non-Ukrainian default for quiz outside /a1/
    enOrderView.rerender(<ActivityHelp activityType="quiz" isUkrainian={false} />);
    const enBtn = enOrderView.getByRole('button', { name: 'Activity help' });
    expect(enBtn).toHaveAttribute('aria-label', 'Activity help');
    fireEvent.click(enBtn);
    expect(enOrderView.getByText('Multiple Choice')).toBeInTheDocument();
  });

  test('defect class: kit_activity_help_missing_order_or_english_aria_label', () => {
    const view = render(<KitActivityHelp activityType="order" isUkrainian={true} />);
    const orderHelpBtn = view.getByRole('button', { name: 'Як працює ця вправа?' });
    expect(orderHelpBtn).toHaveAttribute('aria-label', 'Як працює ця вправа?');
    fireEvent.click(orderHelpBtn);
    expect(view.getByText('Розставте по порядку')).toBeInTheDocument();
    expect(
      view.getByText('Розташуйте репліки або елементи у правильному порядку та натисніть «Перевірити».'),
    ).toBeInTheDocument();

    view.rerender(<KitActivityHelp activityType="quiz" isUkrainian={true} />);
    expect(view.getByRole('button', { name: 'Як працює ця вправа?' })).toBeInTheDocument();

    // Unchanged English default: English Order has no help button (returns null)
    view.rerender(<KitActivityHelp activityType="order" isUkrainian={false} />);
    expect(view.container.innerHTML).toBe('');
    expect(view.queryByRole('button')).toBeNull();

    view.rerender(<KitActivityHelp activityType="quiz" isUkrainian={false} />);
    expect(view.getByRole('button', { name: 'Activity help' })).toHaveAttribute(
      'aria-label',
      'Activity help',
    );
  });
});

describe('ErrorCorrection & FillIn on /a2/', () => {
  test('defect class: error_correction_english_word_aria_label_on_a2', () => {
    setPath('/a2/lesson-67/');

    const view = render(
      <ErrorCorrectionItem
        sentence="Я пішов до школу вчора."
        errorWord="школу"
        correctForm="школи"
        options={['школи', 'школу']}
        explanation="Після «до» потрібен родовий відмінок."
        isUkrainian={true}
      />,
    );
    expect(
      view.getByRole('button', { name: 'Натисніть, щоб позначити «школу» як помилку' }),
    ).toBeInTheDocument();
    expect(view.queryByRole('button', { name: /Click to flag/i })).toBeNull();

    // Unchanged English default when isUkrainian is false
    view.rerender(
      <ErrorCorrectionItem
        sentence="Я пішов до школу вчора."
        errorWord="школу"
        correctForm="школи"
        options={['школи', 'школу']}
        explanation="After до use genitive."
        isUkrainian={false}
      />,
    );
    expect(
      view.getByRole('button', { name: 'Click to flag "школу" as the error' }),
    ).toBeInTheDocument();
  });

  test('defect class: fill_in_english_empty_choice_or_gap_audio_label_on_a2', () => {
    setPath('/a2/lesson-67/');

    const view = render(
      <FillInQuestion
        mode="form-choice"
        sentence="Я йду ___ додому."
        answer=""
        options={['', 'в']}
        sound={{ url: '/audio/gap.mp3', text: 'Я йду додому.' }}
        isUkrainian={true}
      />,
    );
    expect(view.getByRole('button', { name: 'Порожньо' })).toBeInTheDocument();
    expect(view.getByRole('button', { name: 'Послухати слово з пропуском' })).toBeInTheDocument();
    expect(view.queryByRole('button', { name: 'empty' })).toBeNull();
    expect(view.queryByRole('button', { name: 'Play the word with the gap' })).toBeNull();

    // Classic chip mode on /a2/ with isUkrainian={true}
    view.rerender(
      <FillInQuestion
        sentence="Я йду ___ додому."
        answer=""
        options={['', 'в']}
        isUkrainian={true}
      />,
    );
    expect(view.getByRole('button', { name: 'Порожньо' })).toBeInTheDocument();

    // Unchanged A1 English defaults when isUkrainian={false}
    view.rerender(
      <FillInQuestion
        mode="form-choice"
        sentence="Я йду ___ додому."
        answer=""
        options={['', 'в']}
        sound={{ url: '/audio/gap.mp3', text: 'Я йду додому.' }}
        isUkrainian={false}
      />,
    );
    expect(view.getByRole('button', { name: 'empty' })).toBeInTheDocument();
    expect(view.getByRole('button', { name: 'Play the word with the gap' })).toBeInTheDocument();
  });
});

describe('SayWord, WholeConversation, SayWord.module.css, Spoken Choice, Quiz, Order, DialogueBox', () => {
  test('defect class: say_word_and_spoken_choice_english_audio_labels_or_css_error', () => {
    const view = render(
      <>
        <SayWord url="/audio/default-uk.mp3" isUkrainian={true} />
        <SayWord url="/audio/labeled-uk.mp3" label="речення" isUkrainian={true} />
        <SayWord url="/audio/default-en.mp3" />
        <WholeConversation url="/audio/conv-uk.mp3" text="Привіт!" isUkrainian={true} />
        <WholeConversation url="/audio/conv-en.mp3" text="Привіт!" />
      </>,
    );

    expect(view.getByRole('button', { name: 'Послухати запис' })).toBeInTheDocument();
    expect(view.getByRole('button', { name: 'Послухати речення' })).toBeInTheDocument();
    expect(view.getByRole('button', { name: 'Play the recording' })).toBeInTheDocument();
    expect(view.getByRole('button', { name: 'Послухати діалог' })).toBeInTheDocument();
    expect(view.getByRole('button', { name: 'Play the conversation' })).toBeInTheDocument();

    const css = readFileSync(
      resolve(__dirname, '../../src/components/SayWord.module.css'),
      'utf8',
    );
    expect(css).toContain(".say[data-state='error']::after { content: 'no sound here';");
    expect(css).toMatch(
      /:global\(html\[lang=['"]uk['"]\]\)\s*\.say\[data-state=['"]error['"]\]::after\s*\{\s*content:\s*['"]звук недоступний['"];\s*\}/,
    );

    // Spoken <Choice> in FillIn forwards isUkrainian={true} to inline <SayWord>
    cleanup();
    document.documentElement.dataset.chromeLocale = 'uk';
    const fillInView = render(
      <FillIn
        isUkrainian={true}
        aloud={[{ text: 'сік', url: '/audio/sik.mp3' }]}
        items={[{ sentence: 'Це ___.', answer: 'сік', options: ['сік', 'чай'], mode: 'form-choice' }]}
      />,
    );
    fireEvent.click(fillInView.getByRole('button', { name: 'чай' }));
    expect(fillInView.getByRole('button', { name: 'Послухати сік' })).toBeInTheDocument();
    expect(fillInView.queryByRole('button', { name: 'Play сік' })).toBeNull();
  });

  test('defect class: quiz_english_clip_numbering_or_choice_audio_label_in_ukrainian', () => {
    document.documentElement.dataset.chromeLocale = 'uk';
    const audioQuestion = {
      question: 'Який запис правильний?',
      options: [
        { text: 'Запис 1', correct: true },
        { text: 'Запис 2', correct: false },
      ],
      option_media: [
        { kind: 'audio' as const, src: '/audio/a.mp3' },
        { kind: 'audio' as const, src: '/audio/b.mp3' },
      ],
    };
    const clipQuestion = {
      question: 'Який запис правильний?',
      options: [
        { text: 'Clip 1', correct: true },
        { text: 'Clip 2', correct: false },
      ],
      option_media: [
        { kind: 'audio' as const, src: '/audio/c.mp3' },
        { kind: 'audio' as const, src: '/audio/d.mp3' },
      ],
    };
    const spokenQuestion = {
      question: 'Оберіть слово.',
      options: [
        { text: 'сік', correct: true },
        { text: 'чай', correct: false },
      ],
    };

    const { container, rerender } = render(
      <Quiz
        isUkrainian={true}
        aloud={[{ text: 'сік', url: '/audio/sik.mp3' }]}
        questions={[audioQuestion, clipQuestion, spokenQuestion]}
      />,
    );

    const ukQuestions = container.querySelectorAll('[data-activity="quiz-question"]');
    expect(within(ukQuestions[0] as HTMLElement).getByRole('button', { name: 'Запис 1' })).toBeInTheDocument();
    expect(within(ukQuestions[0] as HTMLElement).getByRole('button', { name: 'Запис 2' })).toBeInTheDocument();
    expect(within(ukQuestions[1] as HTMLElement).getByRole('button', { name: 'Запис 1' })).toBeInTheDocument();
    expect(within(ukQuestions[1] as HTMLElement).getByRole('button', { name: 'Запис 2' })).toBeInTheDocument();
    expect(container.textContent).not.toContain('Clip 1');
    expect(container.textContent).not.toContain('Clip 2');

    fireEvent.click(within(ukQuestions[2] as HTMLElement).getByRole('button', { name: 'чай' }));
    expect(within(ukQuestions[2] as HTMLElement).getByRole('button', { name: 'Послухати сік' })).toBeInTheDocument();
    expect(within(ukQuestions[2] as HTMLElement).queryByRole('button', { name: 'Play сік' })).toBeNull();

    // Unchanged A1 englishOnly defaults even when chromeLocale is 'uk'
    rerender(
      <Quiz
        englishOnly
        aloud={[{ text: 'сік', url: '/audio/sik.mp3' }]}
        questions={[clipQuestion, spokenQuestion]}
      />,
    );
    const enQuestions = container.querySelectorAll('[data-activity="quiz-question"]');
    expect(within(enQuestions[0] as HTMLElement).getByRole('button', { name: 'Clip 1' })).toBeInTheDocument();
    expect(within(enQuestions[0] as HTMLElement).getByRole('button', { name: 'Clip 2' })).toBeInTheDocument();
    fireEvent.click(within(enQuestions[1] as HTMLElement).getByRole('button', { name: 'чай' }));
    expect(within(enQuestions[1] as HTMLElement).getByRole('button', { name: 'Play сік' })).toBeInTheDocument();
  });

  test('defect class: group_sort_english_choice_audio_label_in_ukrainian_only', () => {
    // Even with chromeLocale="en", ukrainianOnly={true} keeps GroupSort + Choice audio labels Ukrainian.
    document.documentElement.dataset.chromeLocale = 'en';
    const view = render(
      <GroupSort
        ukrainianOnly={true}
        aloud={[{ text: 'кіт', url: '/audio/kit.mp3' }]}
        groups={{ 'Однина': ['кіт'], 'Множина': ['коти'] }}
      />,
    );

    expect(view.getByText('Розподіліть за категоріями')).toBeInTheDocument();
    expect(view.queryByText('Group Sort')).toBeNull();
    expect(view.queryByText('Drop words here')).toBeNull();

    // Move both tiles into buckets via keyboard chooser, then check answers.
    fireEvent.click(view.getByRole('button', { name: 'кіт' }));
    fireEvent.click(view.getByRole('button', { name: 'Перемістити до групи «Однина»' }));
    fireEvent.click(view.getByRole('button', { name: 'коти' }));
    fireEvent.click(view.getByRole('button', { name: 'Перемістити до групи «Множина»' }));
    fireEvent.click(view.getByRole('button', { name: 'Перевірити' }));

    expect(view.getByRole('button', { name: 'Послухати кіт' })).toBeInTheDocument();
    expect(view.queryByRole('button', { name: 'Play кіт' })).toBeNull();

    // ErrorCorrection with ukrainianOnly={true} also overrides chromeLocale="en".
    cleanup();
    const ecView = render(
      <ErrorCorrection
        ukrainianOnly={true}
        instruction="Знайдіть помилку. — Find the error."
        items={[
          {
            sentence: 'Я пішов до школу.',
            errorWord: 'школу',
            correctForm: 'школи',
            options: ['школи', 'школу'],
            explanation: 'Родовий відмінок.',
          },
        ]}
      />,
    );
    expect(ecView.getByText('Знайдіть і виправте помилку')).toBeInTheDocument();
    expect(ecView.getByText('Знайдіть помилку.')).toBeInTheDocument();
    expect(ecView.queryByText('Find and Fix')).toBeNull();
    expect(ecView.queryByText('Find the error.')).toBeNull();
    expect(
      ecView.getByRole('button', { name: 'Натисніть, щоб позначити «школу» як помилку' }),
    ).toBeInTheDocument();
    expect(ecView.queryByRole('button', { name: /Click to flag/i })).toBeNull();
  });

  test('defect class: order_and_dialogue_box_whole_conversation_english_leak', () => {
    setPath('/a2/lesson-67/');
    const conversation = { url: '/audio/conv.mp3', text: 'Привіт! Як справи?' };

    const dialogueView = render(
      <DialogueBox
        isUkrainian={true}
        exchanges={[
          { speaker: 'Олена', text: 'Привіт!' },
          { speaker: 'Тарас', text: 'Як справи?' },
        ]}
        conversation={conversation}
      />,
    );
    expect(dialogueView.getByRole('button', { name: 'Послухати діалог' })).toBeInTheDocument();
    expect(dialogueView.queryByRole('button', { name: 'Play the conversation' })).toBeNull();

    dialogueView.rerender(
      <DialogueBox
        isUkrainian={false}
        exchanges={[{ speaker: 'Olena', text: 'Привіт!' }]}
        conversation={conversation}
      />,
    );
    expect(dialogueView.getByRole('button', { name: 'Play the conversation' })).toBeInTheDocument();

    cleanup();
    const orderUk = render(
      <Order
        isUkrainian={true}
        items={['Як справи?', 'Привіт!']}
        correct_order={[1, 0]}
        conversation={conversation}
      />,
    );
    const helpBtn = orderUk.getByRole('button', { name: 'Як працює ця вправа?' });
    fireEvent.click(helpBtn);
    expect(orderUk.getByText('Розставте по порядку')).toBeInTheDocument();

    fireEvent.click(orderUk.getByRole('button', { name: 'Привіт!' }));
    fireEvent.click(orderUk.getByRole('button', { name: 'Як справи?' }));
    fireEvent.click(orderUk.getByRole('button', { name: 'Перевірити' }));
    expect(orderUk.getByRole('button', { name: 'Послухати діалог' })).toBeInTheDocument();
    expect(orderUk.queryByRole('button', { name: 'Play the conversation' })).toBeNull();

    cleanup();
    const orderEn = render(
      <Order
        isUkrainian={false}
        items={['Second', 'First']}
        correct_order={[1, 0]}
        conversation={conversation}
      />,
    );
    fireEvent.click(orderEn.getByRole('button', { name: 'First' }));
    fireEvent.click(orderEn.getByRole('button', { name: 'Second' }));
    fireEvent.click(orderEn.getByRole('button', { name: 'Check' }));
    expect(orderEn.getByRole('button', { name: 'Play the conversation' })).toBeInTheDocument();
  });
});
});

describe('Trail Post lesson shell opt-in ukrainianOnly', () => {
  test('defect class: trail_post_frame_english_html_attrs_or_page_version_on_a2', async () => {
    const container = await getContainer();
    const ukHtml = await container.renderToString(TrailPostA1Frame as any, {
      props: {
        title: 'Урок 67',
        description: 'Опис уроку',
        currentPath: '/a2/lesson-67/',
        isCourse: true,
        ukrainianOnly: true,
      },
    });
    expect(ukHtml).toMatch(/<html[^>]*\blang="uk"/);
    expect(ukHtml).toMatch(/<html[^>]*\bdata-tp-ui-cue="uk"/);
    expect(ukHtml).toMatch(/<html[^>]*\bdata-chrome-locale="uk"/);
    expect(ukHtml).not.toContain('data-page-version');

    // Unchanged A1 default
    const a1Html = await container.renderToString(TrailPostA1Frame as any, {
      props: {
        title: 'Lesson 1',
        description: 'Description',
        currentPath: '/a1/lesson-01/',
        isCourse: true,
      },
    });
    expect(a1Html).toMatch(/<html[^>]*\blang="en"/);
    expect(a1Html).toMatch(/<html[^>]*\bdata-tp-ui-cue="en"/);
    expect(a1Html).toMatch(/<html[^>]*\bdata-chrome-locale="en"/);
  }, 30_000);

  test('defect class: lesson_page_throws_or_leaks_english_on_a2_ukrainian_only', async () => {
    const container = await getContainer();
    const a2Lesson: Lesson = {
      number: 67,
      title: 'Дієслова руху',
      description: 'Урок для перевірки інтерфейсу.',
      ukrainianOnly: true,
      cover: {
        scene: { svg: '<svg viewBox="0 0 4 3"></svg>', width: 4, height: 3, alt: 'Ілюстрація' },
        lead: 'Короткий вступ.',
        text: ['Основний абзац.'],
      },
      parts: [
        {
          id: 'part-1',
          title: 'Повторення',
          blocks: [
            { p: 'Текст уроку.' },
          ],
        },
      ],
      credits: { title: 'Джерела', text: ['Примітка.'] },
      sounds: {},
    };

    const html = await container.renderToString(LessonPage as any, {
      props: { lesson: a2Lesson, path: '/a2/lesson-67/' },
    });
    expect(html).toMatch(/<html[^>]*\blang="uk"/);
    expect(html).toMatch(/<html[^>]*\bdata-tp-ui-cue="uk"/);
    expect(html).toMatch(/<html[^>]*\bdata-chrome-locale="uk"/);
    expect(html).toContain('Урок 67');
    expect(html).not.toContain('Lesson 67');
    expect(html).toContain('aria-label="Частини уроку"');
    expect(html).not.toContain('Parts of this lesson');
    expect(html).toContain('href="/a2/"');
    expect(html).not.toContain('data-a1-lesson="67"');
    expect(html).not.toContain('data-page-version');

    // Unchanged A1 default
    const a1Lesson: Lesson = { ...a2Lesson, number: 4, ukrainianOnly: undefined };
    const a1Html = await container.renderToString(LessonPage as any, {
      props: { lesson: a1Lesson, path: '/a1/lesson-04/' },
    });
    expect(a1Html).toContain('Lesson 4');
    expect(a1Html).toContain('aria-label="Parts of this lesson"');
    expect(a1Html).toContain('data-a1-lesson="4"');
  }, 30_000);

  test('defect class: lesson_block_and_exercise_english_chrome_or_missing_error_correction', async () => {
    const container = await getContainer();
    const tableBlock: LessonBlockData = {
      table: [['Олена', 'Привіт!']],
      conversation: { url: '/audio/whole.mp3', text: 'Привіт!' },
    };
    const byHandBlock: LessonBlockData = {
      byHand: [{ letter: 'А', image: '/images/a.svg' }],
    };

    const ukTableHtml = await container.renderToString(LessonBlock as any, {
      props: { block: tableBlock, sounds: {}, ukrainianOnly: true },
    });
    expect(ukTableHtml).toContain('Послухати діалог');
    expect(ukTableHtml).not.toContain('Play the conversation');

    const enTableHtml = await container.renderToString(LessonBlock as any, {
      props: { block: tableBlock, sounds: {} },
    });
    expect(enTableHtml).toContain('Play the conversation');

    const ukHandHtml = await container.renderToString(LessonBlock as any, {
      props: { block: byHandBlock, sounds: {}, ukrainianOnly: true },
    });
    expect(ukHandHtml).toContain('alt="А прописом"');
    expect(ukHandHtml).not.toContain('by hand');

    const enHandHtml = await container.renderToString(LessonBlock as any, {
      props: { block: byHandBlock, sounds: {} },
    });
    expect(enHandHtml).toContain('alt="А by hand"');

    const errorTask = {
      kind: 'error-correction',
      name: 'Виправте помилку',
      items: [
        {
          sentence: 'Я пішов до школу.',
          errorWord: 'школу',
          correctForm: 'школи',
          options: ['школи', 'школу'],
          explanation: 'Родовий відмінок.',
        },
      ],
    } as LessonExerciseData;
    const ukErrorHtml = await container.renderToString(LessonExercise as any, {
      props: { exercise: errorTask, number: 1, ukrainianOnly: true },
    });
    expect(ukErrorHtml).toContain('Вправа 1.');
    expect(ukErrorHtml).not.toContain('Exercise 1.');
    expect(ukErrorHtml).toContain('data-activity="error-correction"');

    const quizTask: LessonExerciseData = {
      kind: 'quiz',
      name: 'Перевірка',
      questions: [{ question: 'Що це?', options: [{ text: 'сік', correct: true }] }],
    };
    const ukQuizHtml = await container.renderToString(LessonExercise as any, {
      props: { exercise: quizTask, number: 2, ukrainianOnly: true },
    });
    expect(ukQuizHtml).toContain('Вправа 2.');
    expect(ukQuizHtml).toContain('&quot;ukrainianOnly&quot;:[0,true]');
    expect(ukQuizHtml).not.toContain('&quot;englishOnly&quot;:[0,true]');

    const a1QuizHtml = await container.renderToString(LessonExercise as any, {
      props: { exercise: quizTask, number: 2 },
    });
    expect(a1QuizHtml).toContain('Exercise 2.');
    expect(a1QuizHtml).toContain('&quot;englishOnly&quot;:[0,true]');

    // Remaining LessonExercise kinds opted into Ukrainian mode vs A1 defaults
    const ukTasks: LessonExerciseData[] = [
      {
        kind: 'fill-in',
        name: 'Пропуски',
        items: [{ sentence: 'Я йду ___ дому.', answer: 'до', options: ['до', 'в'] }],
      },
      {
        kind: 'sort',
        name: 'Групи',
        groups: { 'Однина': ['кіт'], 'Множина': ['коти'] },
      },
      {
        kind: 'order',
        name: 'Порядок',
        items: ['Другий', 'Перший'],
        correct_order: [1, 0],
      },
      {
        kind: 'talk',
        name: 'Діалог',
        instruction: 'Прочитайте діалог.',
        exchanges: [{ speaker: 'Олена', text: 'Привіт!' }],
        conversation: { url: '/audio/talk.mp3', text: 'Привіт!' },
      },
      {
        kind: 'unjumble',
        name: 'Речення',
        instruction: 'Складіть речення.',
        items: [{ words: 'йде / Тарас / додому', answer: 'Тарас йде додому', sound: { url: '/audio/u.mp3', text: 'Тарас йде додому' } }],
      },
      {
        kind: 'find',
        name: 'Знайдіть слова',
        instruction: 'Позначте слова.',
        rows: [{ instruction: 'Дієслова', text: 'Він іде додому.', correctWords: ['іде'], unit: 'words' }],
      },
      {
        kind: 'true-false',
        name: 'Правда чи неправда',
        instruction: 'Оцініть твердження.',
        items: [
          {
            statement: 'Київ — столиця України.',
            isTrue: true,
            image: { src: '/images/kyiv.svg', alt: 'Київ' },
            sound: { url: '/audio/tf.mp3', text: 'Київ — столиця України.' },
          },
        ],
      },
    ];

    for (const [idx, task] of ukTasks.entries()) {
      const ukHtml = await container.renderToString(LessonExercise as any, {
        props: { exercise: task, number: idx + 3, ukrainianOnly: true },
      });
      expect(ukHtml, task.kind).toContain(`Вправа ${idx + 3}.`);
      if (task.kind === 'fill-in' || task.kind === 'sort') {
        expect(ukHtml, task.kind).toContain('&quot;ukrainianOnly&quot;:[0,true]');
      } else {
        expect(ukHtml, task.kind).toContain('&quot;isUkrainian&quot;:[0,true]');
      }
      expect(ukHtml, task.kind).not.toContain('&quot;englishOnly&quot;:[0,true]');

      const a1Html = await container.renderToString(LessonExercise as any, {
        props: { exercise: task, number: idx + 3 },
      });
      expect(a1Html, `${task.kind} A1`).toContain(`Exercise ${idx + 3}.`);
      if (task.kind === 'fill-in' || task.kind === 'sort') {
        expect(a1Html, `${task.kind} A1`).toContain('&quot;englishOnly&quot;:[0,true]');
      } else if (task.kind !== 'find') {
        expect(a1Html, `${task.kind} A1`).toContain('&quot;isUkrainian&quot;:[0,false]');
      }
    }
  }, 30_000);

  describe('SSR LessonExercise probes (no document)', () => {
    /** Rendered SSR markup inside `<astro-island>`, excluding serialized `props="..."`. */
    const islandInnerHtml = (html: string) => {
      const match = /<astro-island\b[^>]*>([\s\S]*?)<!--astro:end--><\/astro-island>/.exec(html);
      if (!match) throw new Error('Expected rendered <astro-island> in SSR HTML');
      return match[1];
    };

    test('defect class: ssr_quiz_ukrainian_only_leaks_english', async () => {
      expect(typeof document).toBe('undefined');
      const container = await getContainer();
      const quizHtml = islandInnerHtml(await container.renderToString(LessonExercise as any, {
        props: {
          number: 1,
          ukrainianOnly: true,
          exercise: {
            kind: 'quiz',
            name: 'Тест',
            instruction: 'Оберіть відповідь. — Choose the answer.',
            questions: [{ question: 'Що це?', options: [{ text: 'сік', correct: true }] }],
          } satisfies LessonExerciseData,
        },
      }));
      expect(quizHtml).toContain('>Тест<');
      expect(quizHtml).toContain('aria-label="Як працює ця вправа?"');
      expect(quizHtml).toContain('Оберіть відповідь.');
      expect(quizHtml).not.toContain('>Quiz<');
      expect(quizHtml).not.toContain('Activity help');
      expect(quizHtml).not.toContain('Choose the answer.');
    }, 30_000);

    test('defect class: ssr_fill_in_ukrainian_only_leaks_english', async () => {
      expect(typeof document).toBe('undefined');
      const container = await getContainer();
      const fillInHtml = islandInnerHtml(await container.renderToString(LessonExercise as any, {
        props: {
          number: 2,
          ukrainianOnly: true,
          exercise: {
            kind: 'fill-in',
            name: 'Пропуски',
            instruction: 'Заповніть пропуск. — Fill the blank.',
            items: [{ sentence: 'Я йду ___ дому.', answer: 'до', options: ['до', 'в'] }],
          } satisfies LessonExerciseData,
        },
      }));
      expect(fillInHtml).toContain('Заповніть пропуски');
      expect(fillInHtml).toContain('aria-label="Як працює ця вправа?"');
      expect(fillInHtml).toContain('aria-label="Пропуск 1 з 1"');
      expect(fillInHtml).toContain('— оберіть —');
      expect(fillInHtml).toContain('Перевірити');
      expect(fillInHtml).toContain('Заповніть пропуск.');
      expect(fillInHtml).not.toContain('Fill in the Blank');
      expect(fillInHtml).not.toContain('Blank 1 of 1');
      expect(fillInHtml).not.toContain('— choose —');
      expect(fillInHtml).not.toContain('Check Answers');
      expect(fillInHtml).not.toContain('Activity help');
      expect(fillInHtml).not.toContain('Fill the blank.');
    }, 30_000);

    test('defect class: ssr_group_sort_ukrainian_only_leaks_english', async () => {
      expect(typeof document).toBe('undefined');
      const container = await getContainer();
      const groupSortHtml = islandInnerHtml(await container.renderToString(LessonExercise as any, {
        props: {
          number: 3,
          ukrainianOnly: true,
          exercise: {
            kind: 'sort',
            name: 'Групи',
            instruction: 'Розподіліть слова. — Sort the words.',
            groups: { 'Однина': ['кіт'], 'Множина': ['коти'] },
          } satisfies LessonExerciseData,
        },
      }));
      expect(groupSortHtml).toContain('Розподіліть за категоріями');
      expect(groupSortHtml).toContain('aria-label="Як працює ця вправа?"');
      expect(groupSortHtml).toContain('Перетягніть слова сюди');
      expect(groupSortHtml).toContain('Розподіліть слова.');
      expect(groupSortHtml).not.toContain('Group Sort');
      expect(groupSortHtml).not.toContain('Drop words here');
      expect(groupSortHtml).not.toContain('Activity help');
      expect(groupSortHtml).not.toContain('Sort the words.');
    }, 30_000);

    test('defect class: ssr_error_correction_ukrainian_only_leaks_english', async () => {
      expect(typeof document).toBe('undefined');
      const container = await getContainer();
      const errorCorrectionHtml = islandInnerHtml(await container.renderToString(LessonExercise as any, {
        props: {
          number: 4,
          ukrainianOnly: true,
          exercise: {
            kind: 'error-correction',
            name: 'Помилка',
            instruction: 'Знайдіть помилку. — Find the error.',
            items: [
              {
                sentence: 'Я пішов до школу.',
                errorWord: 'школу',
                correctForm: 'школи',
                options: ['школи', 'школу'],
                explanation: 'Родовий відмінок.',
              },
            ],
          } satisfies LessonExerciseData,
        },
      }));
      expect(errorCorrectionHtml).toContain('Знайдіть і виправте помилку');
      expect(errorCorrectionHtml).toContain('aria-label="Як працює ця вправа?"');
      expect(errorCorrectionHtml).toContain('Крок 1: Знайдіть помилку');
      expect(errorCorrectionHtml).toContain('Натисніть, щоб позначити «школу» як помилку');
      expect(errorCorrectionHtml).toContain('Знайдіть помилку.');
      expect(errorCorrectionHtml).not.toContain('Find and Fix');
      expect(errorCorrectionHtml).not.toContain('Step 1: Find the error');
      expect(errorCorrectionHtml).not.toContain('Click to flag');
      expect(errorCorrectionHtml).not.toContain('Activity help');
      expect(errorCorrectionHtml).not.toContain('Find the error.');
    }, 30_000);

    test('defect class: ssr_english_order_renders_unexpected_help_button', async () => {
      expect(typeof document).toBe('undefined');
      const container = await getContainer();
      const enOrderHtml = islandInnerHtml(await container.renderToString(LessonExercise as any, {
        props: {
          number: 5,
          exercise: {
            kind: 'order',
            name: 'Order the lines',
            items: ['Second', 'First'],
            correct_order: [1, 0],
          } satisfies LessonExerciseData,
        },
      }));
      expect(enOrderHtml).toContain('Put in the Correct Order');
      expect(enOrderHtml).not.toContain('Activity help');
      expect(enOrderHtml).not.toContain('How does this activity work?');
      expect(enOrderHtml).not.toContain('Як працює ця вправа?');
      expect(enOrderHtml).not.toContain('helpButton');
    }, 30_000);

    test('defect class: ssr_ukrainian_order_missing_ukrainian_help_button', async () => {
      expect(typeof document).toBe('undefined');
      const container = await getContainer();
      const ukOrderHtml = islandInnerHtml(await container.renderToString(LessonExercise as any, {
        props: {
          number: 6,
          ukrainianOnly: true,
          exercise: {
            kind: 'order',
            name: 'Порядок',
            items: ['Другий', 'Перший'],
            correct_order: [1, 0],
          } satisfies LessonExerciseData,
        },
      }));
      expect(ukOrderHtml).toContain('Розставте в правильному порядку');
      expect(ukOrderHtml).toContain('aria-label="Як працює ця вправа?"');
      expect(ukOrderHtml).toContain('Перевірити');
      expect(ukOrderHtml).not.toContain('Activity help');
      expect(ukOrderHtml).not.toContain('Put in the Correct Order');
    }, 30_000);
  });
});
