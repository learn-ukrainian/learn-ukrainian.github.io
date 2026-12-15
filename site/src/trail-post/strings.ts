/**
 * Trail Post A1 private preview interface strings.
 *
 * One typed table mapping each key to its reviewed Ukrainian text (`uk`),
 * English partner (`en`), and placement (`where`) across the three preview
 * surfaces: A1 course home, a lesson, and leaving and returning to the saved
 * place.
 *
 * Invariants:
 * - A missing `uk` or `en` partner is a compile-time TypeScript error.
 * - No Ukrainian sentence is built by gluing fragments together; counters and
 *   resume headers keep labels, numbers, and lesson titles in separate fields.
 * - No stress marks (U+0301 / U+0300) appear in interface strings.
 */

export type TrailPostPlacement =
  | 'all:brand'
  | 'all:skip-link'
  | 'all:nav'
  | 'all:theme-toggle'
  | 'all:preview-banner'
  | 'all:page-title-suffix'
  | 'all:footer'
  | 'course-home:action'
  | 'course-home:heading'
  | 'course-home:counter'
  | 'course-home:status'
  | 'lesson:tab'
  | 'lesson:nav'
  | 'lesson:action'
  | 'lesson:state'
  | 'progress:heading'
  | 'progress:notice'
  | 'progress:status'
  | 'progress:controls'
  | 'progress:dialog';

export interface TrailPostStringEntry<K extends string = string> {
  readonly key: K;
  readonly uk: string;
  readonly en: string;
  readonly where: TrailPostPlacement;
}

function defineTrailPostStrings<
  const T extends { readonly [K in keyof T]: TrailPostStringEntry<K & string> },
>(table: T): T {
  return table;
}

export const TRAIL_POST_STRINGS = defineTrailPostStrings({
  brand: {
    key: 'brand',
    uk: 'Українська',
    en: 'Ukrainian',
    where: 'all:brand',
  },
  content: {
    key: 'content',
    uk: 'Перейти до основного вмісту',
    en: 'Skip to main content',
    where: 'all:skip-link',
  },
  courses: {
    key: 'courses',
    uk: 'Курси',
    en: 'Courses',
    where: 'all:nav',
  },
  map: {
    key: 'map',
    uk: 'Карта курсу',
    en: 'Course map',
    where: 'all:nav',
  },
  day: {
    key: 'day',
    uk: 'День',
    en: 'Day',
    where: 'all:theme-toggle',
  },
  night: {
    key: 'night',
    uk: 'Ніч',
    en: 'Night',
    where: 'all:theme-toggle',
  },
  start: {
    key: 'start',
    uk: 'Почати',
    en: 'Start',
    where: 'course-home:action',
  },
  resume: {
    key: 'resume',
    uk: 'Продовжити',
    en: 'Resume',
    where: 'course-home:action',
  },
  lesson: {
    key: 'lesson',
    uk: 'Урок',
    en: 'Lesson',
    where: 'lesson:tab',
  },
  lessons: {
    key: 'lessons',
    uk: 'Уроки',
    en: 'Lessons',
    where: 'course-home:heading',
  },
  practice: {
    key: 'practice',
    uk: 'Вправи',
    en: 'Exercises',
    where: 'lesson:tab',
  },
  next: {
    key: 'next',
    uk: 'Далі',
    en: 'Next',
    where: 'lesson:nav',
  },
  back: {
    key: 'back',
    uk: 'Назад',
    en: 'Back',
    where: 'lesson:nav',
  },
  vocab: {
    key: 'vocab',
    uk: 'Словник',
    en: 'Vocabulary',
    where: 'lesson:tab',
  },
  resources: {
    key: 'resources',
    uk: 'Ресурси',
    en: 'Resources',
    where: 'lesson:tab',
  },
  finish: {
    key: 'finish',
    uk: 'Завершити',
    en: 'Finish',
    where: 'lesson:action',
  },
  completed: {
    key: 'completed',
    uk: 'завершено',
    en: 'completed',
    where: 'course-home:counter',
  },
  available: {
    key: 'available',
    uk: 'доступно',
    en: 'available',
    where: 'course-home:counter',
  },
  trail: {
    key: 'trail',
    uk: 'Ваш прогрес',
    en: 'Your Progress',
    where: 'progress:heading',
  },
  clear: {
    key: 'clear',
    uk: 'Видалити',
    en: 'Clear',
    where: 'progress:dialog',
  },
  noSave: {
    key: 'noSave',
    uk: 'Прогрес не зберігається',
    en: 'Progress is not being saved',
    where: 'progress:status',
  },
  local: {
    key: 'local',
    uk: 'Збереження в цьому браузері',
    en: 'Saving in this browser',
    where: 'progress:notice',
  },
  retrySave: {
    key: 'retrySave',
    uk: 'Спробувати зберегти ще раз',
    en: 'Try saving again',
    where: 'progress:controls',
  },
  missing: {
    key: 'missing',
    uk: 'Цей урок ще не готовий.',
    en: 'This lesson isn’t ready yet.',
    where: 'lesson:state',
  },
  exerciseNeedsScript: {
    key: 'exerciseNeedsScript',
    uk: 'Для цієї вправи потрібен JavaScript.',
    en: 'This exercise needs JavaScript.',
    where: 'lesson:state',
  },
  navPractice: {
    key: 'navPractice',
    uk: 'Практика',
    en: 'Practice',
    where: 'all:nav',
  },
  atlas: {
    key: 'atlas',
    uk: 'Атлас слів',
    en: 'Word Atlas',
    where: 'all:nav',
  },
  search: {
    key: 'search',
    uk: 'Пошук',
    en: 'Search',
    where: 'all:nav',
  },
  tools: {
    key: 'tools',
    uk: 'Меню',
    en: 'Menu',
    where: 'all:nav',
  },
  preview: {
    key: 'preview',
    uk: 'Попередній перегляд',
    en: 'Preview',
    where: 'course-home:status',
  },
  saveNotice: {
    key: 'saveNotice',
    uk: 'Цей браузер запам’ятає ваш урок і місце в ньому. На спільному комп’ютері це можуть побачити інші люди. Ви можете видалити ці дані будь-коли.',
    en: 'This browser will remember your lesson and your place in it. On a shared computer, other people can see this. You can clear it at any time.',
    where: 'progress:notice',
  },
  continueFromStopped: {
    key: 'continueFromStopped',
    uk: 'Продовжити з місця, де ви зупинилися',
    en: 'Continue from where you stopped',
    where: 'progress:heading',
  },
  stopSavingPlace: {
    key: 'stopSavingPlace',
    uk: 'Не зберігати моє місце',
    en: 'Do not save my place',
    where: 'progress:controls',
  },
  resumeSavingPlace: {
    key: 'resumeSavingPlace',
    uk: 'Знову зберігати моє місце',
    en: 'Save my place again',
    where: 'progress:controls',
  },
  clearPlace: {
    key: 'clearPlace',
    uk: 'Видалити збережене місце',
    en: 'Clear my place',
    where: 'progress:controls',
  },
  clearPlaceQuestion: {
    key: 'clearPlaceQuestion',
    uk: 'Видалити ваше збережене місце з цього браузера?',
    en: 'Clear your saved place in this browser?',
    where: 'progress:dialog',
  },
  clearPlaceCancel: {
    key: 'clearPlaceCancel',
    uk: 'Скасувати',
    en: 'Cancel',
    where: 'progress:dialog',
  },
  clearPlaceDone: {
    key: 'clearPlaceDone',
    uk: 'Ваше збережене місце видалено.',
    en: 'Your saved place has been cleared.',
    where: 'progress:status',
  },
  savedPlaceMissing: {
    key: 'savedPlaceMissing',
    uk: 'Збереженого місця вже немає. Ми відкрили початок уроку.',
    en: 'Your saved place no longer exists. We opened the start of the lesson.',
    where: 'progress:status',
  },
  courseTitleSuffix: {
    key: 'courseTitleSuffix',
    uk: 'Вивчайте українську',
    en: 'Learn Ukrainian',
    where: 'all:page-title-suffix',
  },
  courseFooter: {
    key: 'courseFooter',
    uk: 'Безкоштовний курс української мови. Навчайтеся самостійно або з викладачем.',
    en: 'Free Ukrainian language course. Study on your own or with a teacher.',
    where: 'all:footer',
  },
  privatePreview: {
    key: 'privatePreview',
    uk: 'Приватний попередній перегляд',
    en: 'Private preview',
    where: 'all:preview-banner',
  },
});

export type TrailPostStringKey = keyof typeof TRAIL_POST_STRINGS;

export type TrailPostCounterKey = 'completed' | 'available' | 'lesson' | 'lessons';

/** Counter data keeps its label key and numeric value in separate fields. */
export interface TrailPostCounter {
  readonly labelKey: TrailPostCounterKey;
  readonly value: number;
}

/** Resume card data keeps the prompt, lesson label, number, and title separate. */
export interface TrailPostResumePoint {
  readonly promptKey: 'continueFromStopped';
  readonly lessonLabelKey: 'lesson';
  readonly lessonNumber: number;
  readonly lessonTitle: string;
}
