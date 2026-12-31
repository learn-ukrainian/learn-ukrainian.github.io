/**
 * Joined Ukrainian handwriting, drawn for this site: width, then one path per pen stroke, in the order of writing.
 * Lines: capitals reach 8, small letters 36, the writing line is 60. Every letter ends
 * where the next one starts, so a word is one joined line.
 * Lessons 1–6 teach the forms of the Ukrainian school. Each plan in plans/a1-course/lessons names its source.
 */
const APOSTROPHE = [17, 'M9 18 C10 23 8 26 5 29'] as const;
const GLYPHS: Record<string, readonly [number, ...string[]]> = {
  '?': [32, 'M6 22 C6 3 30 4 28 21 C27 32 16 32 16 46', 'M16 59 h.1'],
  '!': [18, 'M9 10 V46', 'M9 59 h.1'],
  а: [38, 'M24 41 C23 37 20 36 17 36 C11 36 8 42 8 49 C8 56 11 60 15 60 C20 60 24 51 26 36 V53 C26 58 28 60 31 60 C34 60 36 57 38 53'],
  м: [48, 'M0 53 C0 58 2 60 6 60 C11 60 15 49 18 36 V53 C18 58 20 60 23 60 C28 60 31 49 34 36 V53 C34 58 36 60 39 60 C43 60 45 57 48 53'],
  т: [56, 'M10 36 V60 V50 C12 42 16 36 21 36 C25 36 26 39 26 43 V60 V50 C28 42 32 36 37 36 C41 36 42 39 42 43 V53 C42 58 44 60 47 60 C51 60 53 57 56 53'],
  о: [26, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C20 60 23 54 23 47 C23 45 22.6 43.5 22 42'],
  у: [33, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V72 C25 83 23 88 18 88 C14 88 12 85 12 81 C12 73 22 64 33 53'],
  к: [34, 'M10 36 V60', 'M26 41 C26 38 25 36 22 36 C17 36 17 46 10 47 C17 45 21 46 21 50 C21 53 20 54 20 56 C20 59 22 60 25 60 C29 60 31 57 34 53'],
  М: [68, 'M2 53 C2 58 5 60 10 60 C20 60 29 34 34 8 V53 C34 58 36 60 40 60 C46 60 51 34 54 8 V53 C54 58 56 60 60 60 C64 60 66 57 68 53'],
  А: [48, 'M2 53 C2 58 5 60 10 60 C20 60 29 34 34 8 V53 C34 58 36 60 40 60 C43 60 46 57 48 53', 'M18 37 H41'],
  Т: [59, 'M19 8 V44 C19 55 16 60 11 60 C6 60 3 58 3 53', 'M32 8 V60', 'M45 8 V53 C45 58 47 60 50 60 C54 60 57 57 59 53', 'M7 22 C3 14 5 8 14 8 H61'],
  О: [36, 'M29 20 C28 12 24 8 19 8 C10 8 5 22 5 39 C5 53 10 60 16 60 C25 60 30 46 30 29 C30 25 29.6 22 29 20'],
  У: [46, 'M4 18 C7 11 10 8 14 8 C18 8 20 11 20 16 C20 24 18 29 18 34 C18 39 20 41 24 41 C30 41 34 24 37 8 V46 C37 55 35 60 30 60 C25 60 21 58 21 53'],
  К: [52, 'M3 17 C9 17 15 13 20 8 V44 C20 55 17 60 11 60 C6 60 3 58 3 53', 'M47 16 C47 11 45 8 41 8 C33 8 31 29 20 30 C30 28 34 32 34 38 C34 44 33 48 33 53 C33 58 35 60 40 60 C45 60 49 57 52 53'],
  б: [30, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C20 60 23 55 23 48 C23 40 17 34 17 24 C17 14 22 8 31 10'],
  в: [30, 'M10 42 C16 34 23 22 23 14 C23 10 21 8 18 8 C12 8 10 16 10 24 V50 C10 57 12 60 16 60 C22 60 25 54 25 47 C25 40 22 36 18 36 C14 36 11 38 10 42'],
  г: [28, 'M8 41 C9 38 12 36 15 36 C19 36 21 38 21 41 C21 47 9 49 9 55 C9 58 11 60 15 60 C20 60 24 57 28 53'],
  ґ: [25, 'M10 36 V51 C10 57 8 60 5 60 C2 60 1 58 1 56 C5 63 17 60 25 53', 'M10 36 C14 38 20 38 24 33'],
  д: [34, 'M24 41 C23 37 20 36 17 36 C11 36 8 42 8 49 C8 56 11 60 15 60 C20 60 24 51 26 36 V72 C26 83 24 88 19 88 C15 88 13 85 13 81 C13 73 23 64 34 53'],
  е: [25, 'M8 51 C15 51 22 47 22 41 C22 38 20 36 17 36 C11 36 7 42 7 49 C7 56 10 60 14 60 C19 60 22 57 25 53'],
  є: [25, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C19 60 22 57 25 53', 'M7 48 H19'],
  ж: [56, 'M6 41 C11 32 18 36 18 47 C18 58 10 63 5 56', 'M27 36 V60', 'M17 52 L38 44', 'M49 41 C47 32 37 36 37 48 C37 62 49 63 56 53'],
  з: [30, 'M8 41 C9 38 12 36 15 36 C19 36 22 39 22 43 C22 50 17 55 11 57 C17 56 21 60 21 68 C21 80 18 88 13 88 C9 88 7 85 7 81 C7 73 18 63 30 53'],
  и: [37, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  і: [22, 'M10 36 V53 C10 58 12 60 15 60 C18 60 20 57 22 53', 'M10 26 h.1'],
  ї: [22, 'M10 36 V53 C10 58 12 60 15 60 C18 60 20 57 22 53', 'M5 26 h.1', 'M15 26 h.1'],
  й: [37, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53', 'M12 23 C13 30 22 30 23 23'],
  л: [32, 'M0 53 C0 58 2 60 6 60 C11 60 15 49 18 36 V53 C18 58 20 60 23 60 C27 60 29 57 32 53'],
  н: [37, 'M10 36 V60', 'M10 48 H25', 'M25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  п: [40, 'M10 36 V60 V50 C12 42 16 36 21 36 C25 36 26 39 26 43 V53 C26 58 28 60 31 60 C35 60 37 57 40 53'],
  р: [40, 'M10 36 V84 V50 C12 42 16 36 21 36 C25 36 26 39 26 43 V53 C26 58 28 60 31 60 C35 60 37 57 40 53'],
  с: [25, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C19 60 22 57 25 53'],
  ф: [46, 'M23 41 C20 31 7 36 7 48 C7 62 20 64 23 55 C24 50 24 46 23 41', 'M23 41 C26 31 39 36 39 48 C39 62 26 64 23 55 C22 50 22 46 23 41', 'M23 36 V88', 'M34 59 C39 58 43 56 46 53'],
  х: [35, 'M4 41 C6 37 8 36 10 36 C14 36 16 42 16 48 C16 56 14 60 10 60 C7 60 5 58 4 55', 'M29 41 C28 37 26 36 23 36 C18 36 16 42 16 48 C16 56 19 60 23 60 C28 60 32 57 35 53'],
  ц: [43, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 29 60 C32 60 33.5 57 34 53 V66 C34 70 32 72.5 29.5 72.5 C27 72.5 26 70 27 67.5 C29 63.5 37 61 43 53'],
  ч: [37, 'M10 36 V40 C10 46 12 48 16 48 C21 48 24 41 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  ш: [57, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C35 60 38 49 40 36 V53 C40 58 42 60 46 60 C50 60 54 57 57 53'],
  щ: [58, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C35 60 38 49 40 36 V53 C40 58 42 60 44 60 C47 60 48.5 57 49 53 V71 C49 76 47 79 44.5 79 C42 79 41 76 42 73 C44 67 52 61 58 53'],
  ь: [23, 'M10 36 V53 C10 58 12 60 16 60 C21 60 23 57 23 53 C23 49 20 47 17 47 C14 47 12 48 10 50'],
  ю: [41, 'M10 36 V60', 'M10 48 H22', 'M37 42 C36 38 34 36 31 36 C25 36 22 42 22 49 C22 56 26 60 30 60 C36 60 38 54 38 47 C38 45 38 43 37 42'],
  я: [36, 'M0 53 C0 58 2 60 5 60 C11 60 19 47 24 36 C21 36 19 36 17 36 C11 36 8 39 8 42 C8 46 11 48 15 48 C19 48 22 44 24 36 V53 C24 58 26 60 29 60 C32 60 34 57 36 53'],
  Б: [47, 'M19 8 V44 C19 55 16 60 11 60 C6 60 3 58 3 53', 'M7 21 C3 14 5 8 14 8 H42', 'M19 36 C22 32 26 31 30 31 C39 31 43 37 43 44 C43 54 36 60 29 60 C25 60 23 58 22 55'],
  В: [47, 'M19 8 V44 C19 55 16 60 11 60 C6 60 3 58 3 53', 'M7 22 C7 13 14 8 25 8 C35 8 40 12 40 19 C40 27 33 31 25 32 C36 32 43 37 43 46 C43 55 36 60 29 60 C25 60 23 58 22 55'],
  Г: [42, 'M19 8 V44 C19 55 16 60 11 60 C6 60 3 58 3 53', 'M7 21 C3 14 5 8 14 8 H42'],
  Ґ: [38, 'M20 8 V44 C20 55 17 60 11 60 C6 60 3 58 3 53', 'M20 8 C25 10 32 10 37 5'],
  Д: [52, 'M21 8 V42 C21 52 17 60 10 60 C5 60 5 54 10 54 C17 54 22 60 34 60 C43 60 48 50 48 34 C48 18 40 8 25 8 C16 8 8 12 5 20'],
  Е: [36, 'M31 18 C31 11 27 8 22 8 C15 8 11 14 11 21 C11 28 16 32 23 32 C12 32 5 40 5 48 C5 56 10 60 18 60 C26 60 32 57 36 53'],
  Є: [36, 'M31 18 C31 11 28 8 23 8 C12 8 5 24 5 40 C5 53 10 60 18 60 C26 60 32 57 36 53', 'M6 34 H26'],
  Ж: [73, 'M5 17 C9 5 25 4 25 30 C25 55 12 67 4 54', 'M35 8 V60', 'M24 40 L46 28', 'M65 17 C62 3 45 5 45 34 C45 60 60 66 73 53'],
  З: [42, 'M7 17 C9 11 14 8 20 8 C28 8 32 13 32 19 C32 27 25 32 16 33 C27 33 34 38 34 46 C34 55 27 60 18 60 C11 60 7 57 6 52'],
  И: [57, 'M4 17 C7 11 9 8 13 8 C16 8 17 11 17 15 V48 C17 56 20 60 25 60 C33 60 40 40 43 8 V53 C43 58 45 60 49 60 C53 60 55 57 57 53'],
  І: [26, 'M3 17 C9 17 15 13 20 8 V44 C20 55 17 60 11 60 C6 60 3 58 3 53'],
  Ї: [30, 'M3 17 C9 17 15 13 20 8 V44 C20 55 17 60 11 60 C6 60 3 58 3 53', 'M14 4 h.1', 'M26 4 h.1'],
  Й: [57, 'M4 17 C7 11 9 8 13 8 C16 8 17 11 17 15 V48 C17 56 20 60 25 60 C33 60 40 40 43 8 V53 C43 58 45 60 49 60 C53 60 55 57 57 53', 'M25 4 C26 9 35 9 36 4'],
  Л: [48, 'M2 53 C2 58 5 60 10 60 C20 60 29 34 34 8 V53 C34 58 36 60 40 60 C43 60 46 57 48 53'],
  Н: [52, 'M3 17 C9 17 15 13 20 8 V44 C20 55 17 60 11 60 C6 60 3 58 3 53', 'M20 34 C32 33 43 22 45 13 C46 10 44 8 42 8 C39 8 37 12 37 18 V53 C37 58 39 60 43 60 C47 60 50 57 52 53'],
  П: [54, 'M19 8 V44 C19 55 16 60 11 60 C6 60 3 58 3 53', 'M40 8 V53 C40 58 42 60 45 60 C49 60 52 57 54 53', 'M7 22 C3 14 5 8 14 8 H54'],
  Р: [46, 'M19 8 V44 C19 55 16 60 11 60 C6 60 3 58 3 53', 'M7 22 C7 13 14 8 25 8 C36 8 42 13 42 20 C42 27 36 32 29 31'],
  С: [36, 'M31 18 C31 11 28 8 23 8 C12 8 5 24 5 40 C5 53 10 60 18 60 C26 60 32 57 36 53'],
  Ф: [59, 'M29 15 C23 0 7 9 7 26 C7 45 23 48 29 34 C32 25 30 18 29 15', 'M29 15 C35 0 51 9 51 26 C51 45 35 48 29 34 C26 25 28 18 29 15', 'M29 9 V48 C29 60 16 65 12 54 C23 64 41 57 59 53'],
  Х: [50, 'M4 17 C7 11 10 8 14 8 C22 8 25 20 25 34 C25 50 21 60 13 60 C8 60 5 57 4 53', 'M47 17 C45 11 42 8 37 8 C29 8 25 20 25 34 C25 50 30 60 38 60 C43 60 47 57 50 53'],
  Ц: [63, 'M4 17 C7 11 9 8 13 8 C16 8 17 11 17 15 V48 C17 56 20 60 25 60 C33 60 40 40 43 8 V53 C43 58 45 60 48 60 C51 60 52.5 57 53 53 V68.5 C53 73 51 75.5 48.5 75.5 C46 75.5 45 73 46 70 C48 65.5 57 61 63 53'],
  Ч: [53, 'M4 17 C7 11 9 8 13 8 C16 8 17 11 17 15 V27 C17 34 20 37 25 37 C33 37 36 19 36 8 V53 C36 58 38 60 42 60 C46 60 50 57 53 53'],
  Ш: [78, 'M4 17 C7 11 9 8 13 8 C16 8 17 11 17 15 V48 C17 56 20 60 25 60 C33 60 37 40 37 8 V48 C37 56 40 60 45 60 C53 60 59 40 59 8 V53 C59 58 61 60 66 60 C70 60 75 57 78 53'],
  Щ: [83, 'M4 17 C7 11 9 8 13 8 C16 8 17 11 17 15 V48 C17 56 20 60 25 60 C33 60 37 40 37 8 V48 C37 56 40 60 45 60 C53 60 59 40 59 8 V53 C59 58 61 60 65 60 C68 60 72 57 74 53 V71 C74 76 72 79 69.5 79 C67 79 66 76 67 73 C69 67 77 61 83 53'],
  Ь: [40, 'M4 18 C7 7 15 7 15 18 V44 C15 64 36 63 35 47 C34 34 20 33 15 42'],
  Ю: [70, 'M3 17 C9 17 15 13 20 8 V44 C20 55 17 60 11 60 C6 60 3 58 3 53', 'M20 34 H34', 'M50 8 C40 8 34 21 34 36 C34 52 39 60 49 60 C58 60 64 48 64 32 C64 17 59 8 50 8'],
  Я: [52, 'M2 53 C2 58 5 60 9 60 C19 60 34 34 38 10 C34 8 31 8 28 8 C18 8 13 14 13 21 C13 29 18 33 24 33 C32 33 37 22 38 10 V53 C38 58 40 60 44 60 C47 60 50 57 52 53'],
  '—': [46, 'M2 47 H44'],
  '-': [24, 'M3 47 H21'],
  ':': [18, 'M9 40 h.1', 'M9 59 h.1'],
  "'": APOSTROPHE,
  '’': APOSTROPHE,
  'ʼ': APOSTROPHE,
};

/**
 * The former drawings of letters that a later lesson has redrawn. The pictures of lesson 1 were approved with them and
 * stay as they are until that lesson has a new edition; then this table and handwritingImage go.
 */
const FORMER_GLYPHS: typeof GLYPHS = {
  ґ: [26, 'M0 53 C3 49 4 42 6 39 C9 34 15 35 15 40 C15 45 7 48 7 54 C7 62 18 62 26 53', 'M13 36 C17 38 20 36 21 29'],
  Ґ: [40, 'M20 17 C19 33 19 46 14 55 C10 62 3 60 3 53', 'M7 22 C12 11 24 19 35 14 V5'],
  ф: [44, 'M0 53 C2 52 4 50 4 48 C4 34 18 33 20 44 C20 36 5 33 4 48 C4 62 18 63 20 51', 'M20 22 V82', 'M20 45 C22 33 37 33 37 47 C37 63 22 62 20 51 C24 62 38 61 44 53'],
  Ф: [56, 'M27 8 V60', 'M27 19 C18 9 5 15 5 29 C5 44 20 47 27 38', 'M27 19 C36 9 49 15 49 29 C49 44 34 47 27 38', 'M18 60 H36'],
  щ: [51, 'M0 53 C3 49 6 42 7 36 V51 C7 62 20 62 22 48 V36 V51 C22 62 35 62 37 48 V36 V57 C39 61 43 60 43 66 C43 74 36 74 37 67 C38 61 46 58 51 53'],
  Щ: [76, 'M4 18 C7 7 15 7 15 18 V44 C15 63 34 62 37 42 V8 V44 C37 63 56 62 60 42 V8 V56 C62 61 67 60 67 66 C67 75 59 75 60 67 C61 61 70 58 76 53'],
  ш: [51, 'M0 53 C3 49 6 42 7 36 V51 C7 62 20 62 22 48 V36 V51 C22 62 35 62 37 48 V36 V54 C37 61 44 61 51 53'],
  Ш: [76, 'M4 18 C7 7 15 7 15 18 V44 C15 63 34 62 37 42 V8 V44 C37 63 56 62 60 42 V8 V52 C60 61 69 61 76 53'],
  ч: [33, 'M0 53 C3 49 6 42 7 36 C5 45 7 50 12 50 C17 50 19 45 20 36 V54 C20 61 27 61 33 53'],
  Ч: [48, 'M4 17 C7 7 15 7 14 18 C12 36 27 41 35 26 V8 V52 C35 61 42 61 48 53'],
  ж: [50, 'M3 41 C6 34 15 35 15 46 C15 57 7 63 2 57', 'M24 36 V60', 'M15 48 H33', 'M43 41 C40 34 33 36 33 47 C33 62 43 62 50 53'],
  Ж: [70, 'M5 17 C9 6 24 9 24 33 C24 54 11 65 4 54', 'M34 9 V60', 'M24 34 H44', 'M62 17 C58 6 44 9 44 34 C44 61 60 65 68 52'],
  ї: [21, 'M0 53 C3 49 6 42 7 36 V54 C7 61 14 61 21 53', 'M3 26 h.1', 'M12 26 h.1'],
  Ї: [32, 'M5 25 C5 15 15 13 27 13 C22 28 23 44 17 54 C12 62 3 60 4 52', 'M14 4 h.1', 'M25 4 h.1'],
  є: [25, 'M0 53 C2 52 4 50 4 48 C4 35 16 34 19 40 C15 34 4 35 4 48 C4 62 18 62 25 53', 'M5 48 C9 45 12 50 16 47'],
  Є: [40, 'M35 17 C31 5 6 7 5 35 C5 62 29 66 38 50', 'M6 34 C12 30 18 38 26 33'],
  ю: [44, 'M0 53 C3 49 6 42 7 36 V60 V48 H18', 'M28 36 C21 36 18 42 18 48 C18 55 22 60 28 60 C34 60 38 54 38 48 C38 41 34 36 28 36'],
  Ю: [62, 'M6 17 C9 7 15 7 15 17 C15 32 14 46 11 60', 'M14 35 H27', 'M42 8 C31 8 27 22 27 34 C27 48 32 60 42 60 C52 60 57 47 57 34 C57 21 52 8 42 8'],
  в: [28, 'M0 53 C9 46 17 28 16 17 C15 9 8 11 8 22 V49 C8 56 11 60 15 60 C21 60 23 54 23 50 C23 43 17 40 12 43 C15 49 21 53 28 53'],
  д: [31, 'M0 53 C2 52 3 51 3 48 C4 35 16 35 20 40 C16 35 3 35 3 49 C3 62 17 63 20 48 V37 V69 C20 83 6 83 6 75 C6 68 18 64 31 53'],
  е: [24, 'M0 53 C8 52 18 47 17 41 C16 34 4 35 4 49 C4 62 17 62 24 53'],
  и: [36, 'M0 53 C3 49 6 42 7 36 V51 C7 62 20 62 22 48 V36 V54 C22 61 29 61 36 53'],
  і: [21, 'M0 53 C3 49 6 42 7 36 V54 C7 61 14 61 21 53', 'M7 26 h.1'],
  л: [33, 'M0 53 C1 61 7 62 10 53 L19 36 V54 C19 61 26 61 33 53'],
  н: [36, 'M0 53 C3 49 6 42 7 36 V60 V50 C11 46 17 47 22 49 V36 V54 C22 61 29 61 36 53'],
  п: [36, 'M0 53 C3 49 6 42 7 36 V60 V47 C8 39 12 36 16 36 C21 36 22 40 22 45 V54 C22 61 29 61 36 53'],
  р: [36, 'M0 53 C3 49 6 42 7 36 V82 V47 C8 39 12 36 16 36 C21 36 22 40 22 45 V54 C22 61 29 61 36 53'],
  с: [25, 'M0 53 C2 52 4 50 4 48 C4 35 16 34 19 40 C15 34 4 35 4 48 C4 62 18 62 25 53'],
  х: [36, 'M3 40 C7 34 15 35 15 47 C15 60 8 63 3 57', 'M28 40 C24 34 17 35 17 47 C17 62 28 62 36 53'],
  ц: [36, 'M0 53 C3 49 6 42 7 36 V51 C7 62 20 62 22 48 V36 V57 C24 61 28 60 28 66 C28 74 21 74 22 67 C23 61 31 58 36 53'],
  В: [42, 'M13 12 C13 30 12 46 9 60', 'M4 19 C8 7 33 3 32 19 C31 29 21 32 14 33 C26 32 37 36 36 47 C34 61 15 63 5 55'],
  Д: [50, 'M20 11 C20 28 19 46 11 57', 'M11 57 C4 62 1 54 8 54 C18 55 42 68 44 35 C45 12 24 4 11 12 C7 15 5 18 5 22'],
  Е: [36, 'M31 15 C28 5 11 6 11 19 C11 28 19 31 24 31 C13 31 5 38 5 47 C6 63 26 64 34 51'],
  И: [54, 'M4 18 C7 7 15 7 15 18 V44 C15 63 34 62 39 42 V8 V52 C39 61 47 61 54 53'],
  І: [32, 'M5 21 C5 10 15 8 27 8 C22 24 23 44 17 54 C12 62 3 60 4 52'],
  Л: [46, 'M2 55 C5 63 11 61 15 50 L32 8 V52 C32 61 40 61 46 53'],
  Н: [54, 'M6 17 C9 7 15 7 15 17 C15 32 14 46 11 60', 'M40 8 V52 C40 61 48 61 54 53', 'M14 37 C22 29 31 41 40 34'],
  П: [56, 'M15 14 C14 28 13 42 12 51 C11 60 4 61 3 55', 'M42 13 V52 C42 61 50 61 56 53', 'M6 19 C10 7 20 10 28 13 C36 16 45 14 50 7'],
  Р: [40, 'M15 14 C15 32 15 46 11 55 C8 62 1 60 2 54', 'M4 20 C8 6 37 2 36 20 C35 35 22 38 14 34'],
  С: [40, 'M35 17 C31 5 6 7 5 35 C5 62 29 66 38 50'],
  Х: [50, 'M4 17 C8 6 23 9 23 33 C23 55 11 65 4 54', 'M43 16 C38 5 25 10 25 34 C25 61 41 65 48 51'],
  Ц: [54, 'M4 18 C7 7 15 7 15 18 V44 C15 63 34 62 39 42 V8 V56 C41 61 46 60 46 66 C46 75 38 75 39 67 C40 61 48 58 54 53'],
  б: [30, 'M0 53 C2 52 3 51 3 48 C4 40 9 37 14 37 C21 37 24 43 23 49 C22 57 17 60 12 60 C5 60 3 54 3 47 C3 34 5 23 13 18 C18 15 23 16 27 12'],
  г: [26, 'M0 53 C3 49 4 42 6 39 C9 34 15 35 15 40 C15 45 7 48 7 54 C7 62 18 62 26 53'],
  з: [28, 'M3 41 C6 34 18 34 18 41 C18 46 12 48 8 48 C15 47 19 51 18 60 C17 77 4 83 4 75 C4 67 16 64 28 53'],
  й: [36, 'M0 53 C3 49 6 42 7 36 V51 C7 62 20 62 22 48 V36 V54 C22 61 29 61 36 53', 'M9 23 C10 30 19 30 20 23'],
  ь: [27, 'M0 53 C3 49 6 42 7 36 V51 C7 62 21 62 21 52 C21 44 12 44 7 50'],
  я: [34, 'M0 56 C3 62 8 60 14 48 C7 49 3 46 4 41 C5 35 14 35 21 36 V54 C21 61 28 61 34 53', 'M13 48 C16 48 19 48 21 47'],
  Б: [42, 'M17 14 C17 30 17 44 13 54 C10 62 2 60 3 53', 'M17 38 C23 29 38 32 37 45 C36 59 21 63 13 55', 'M7 17 C13 7 25 17 38 9'],
  Г: [40, 'M20 14 C19 32 19 46 14 55 C10 62 3 60 3 53', 'M7 19 C12 7 24 17 37 9'],
  З: [38, 'M6 17 C10 5 31 5 30 19 C29 29 20 32 14 32 C26 32 35 37 33 48 C31 63 8 64 4 51'],
  Й: [54, 'M4 22 C7 12 15 12 15 22 V44 C15 63 34 62 39 42 V13 V52 C39 61 47 61 54 53', 'M20 3 C21 10 31 10 32 3'],
  Я: [50, 'M36 36 C20 40 10 34 11 22 C12 8 26 6 36 10 V52 C36 61 44 61 50 53', 'M23 37 C19 47 12 63 3 55'],
};

/** How a letter that has no stroke of its own at the front is reached from the letter before it, up to its first point. */
const UP_TO_STEM = 'M0 53 C4 49 7 43 10 36';
const UP_TO_CURVE = 'M0 53 C4 50 7 45 9 41 C11 37 13 36 16 36 C19 36 21 38 22 42';
const UP_TO_OVAL = 'M0 53 C5 50 8 45 10 41 C12 37 14 36 17 36 C20 36 23 37 24 41';
const UP_TO_WAVE = 'M0 53 C3 50 6 45 8 41';
const LEADS: Record<string, string> = {
  щ: UP_TO_STEM, ґ: UP_TO_STEM, ф: 'M0 53 C6 50 6 36 15 36 C19 36 22 38 23 41',
  ю: UP_TO_STEM, ї: UP_TO_STEM, ш: UP_TO_STEM, ч: UP_TO_STEM, є: UP_TO_CURVE,
  ж: 'M0 53 C3 50 4 44 6 41',
  а: UP_TO_OVAL, д: UP_TO_OVAL,
  о: UP_TO_CURVE, с: UP_TO_CURVE,
  е: 'M0 53 C3 53 5 52 8 51',
  в: 'M0 53 C4 51 8 46 10 42',
  х: 'M0 53 C3 50 1 45 4 41',
  т: UP_TO_STEM, у: UP_TO_STEM, к: UP_TO_STEM, і: UP_TO_STEM, н: UP_TO_STEM, ц: UP_TO_STEM, п: UP_TO_STEM, р: UP_TO_STEM, и: UP_TO_STEM,
  й: UP_TO_STEM, ь: UP_TO_STEM,
  б: UP_TO_CURVE,
  г: UP_TO_WAVE, з: UP_TO_WAVE,
};
/**
 * в and ь close their oval at the end of a word and before л, м, я and ґ. Before other letters the oval stays open, and
 * the pen turns to the right before it reaches the stem (Yanko, pp. 46, 47 and 67).
 */
const OPEN: typeof GLYPHS = {
  в: [30, 'M10 42 C16 34 23 22 23 14 C23 10 21 8 18 8 C12 8 10 16 10 24 V50 C10 57 12 60 15 60 C20 60 23 55 23 50 C23 46 20 43 16 43 C19 45 23 43 26 42'],
  ь: [30, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 55 23 50 C23 46 20 43 16 43 C19 45 23 43 26 42'],
};
/** о, ю and an open в or ь end near the middle line, so the next letter is reached from there. */
const HIGH_END = /[овью]/;
const ACROSS_TO_STEM = 'M-4 42 C-1 46 5 43 10 36';
const ACROSS_TO_OVAL = 'M-4 42 C1 45 7 42 10 39 C12 37 14 36 17 36 C20 36 23 37 24 41';
const ACROSS_TO_CURVE = 'M-4 42 C1 45 6 42 9 39 C11 37 13 36 16 36 C19 36 21 38 22 42';
const ACROSS_TO_WAVE = 'M-4 42 C0 46 5 45 8 41';
const LEADS_AFTER_HIGH: Record<string, string> = {
  щ: ACROSS_TO_STEM, ґ: ACROSS_TO_STEM, ф: ACROSS_TO_CURVE,
  ю: ACROSS_TO_STEM, ї: ACROSS_TO_STEM, ш: ACROSS_TO_STEM, ч: ACROSS_TO_STEM, є: ACROSS_TO_CURVE,
  ж: 'M-4 42 C0 46 4 44 6 41',
  а: ACROSS_TO_OVAL, д: ACROSS_TO_OVAL,
  о: ACROSS_TO_CURVE, с: ACROSS_TO_CURVE,
  е: 'M-4 42 C-2 47 3 51 8 51',
  в: 'M-4 42 C0 46 6 46 10 42',
  х: 'M-4 42 C-1 45 1 44 4 41',
  т: ACROSS_TO_STEM, у: ACROSS_TO_STEM, к: ACROSS_TO_STEM, і: ACROSS_TO_STEM, н: ACROSS_TO_STEM, ц: ACROSS_TO_STEM, п: ACROSS_TO_STEM, р: ACROSS_TO_STEM, и: ACROSS_TO_STEM,
  й: ACROSS_TO_STEM, ь: ACROSS_TO_STEM,
  б: ACROSS_TO_CURVE,
  г: ACROSS_TO_WAVE, з: ACROSS_TO_WAVE,
};
/**
 * Letters that end with no stroke to the right. The pen is lifted, and a stroke from their foot on the writing line leads
 * to the next letter: how far from the left the foot is and how wide the letter is before a small one.
 * After: N. O. Yanko, handbook of handwriting methods (2021), pp. 66–67, and the copybook of I. Husielnikova, part 1, p. 62.
 */
const FEET: Record<string, readonly [foot: number, width: number]> = {
  Б: [29, 47], В: [29, 47], Г: [11, 37], Д: [34, 52], З: [18, 38], І: [11, 26], О: [16, 36], Р: [11, 38], У: [30, 46],
  Ґ: [11, 37], Ї: [11, 26], Ю: [49, 70],
  б: [14, 30],
};
/**
 * л, м, я and ґ start low, so о, ю, в and ь are joined to them from the foot too, and в and ь stay closed. Between the oval and
 * the hook of the next letter is a little room; when they touch, о looks like а.
 */
const LOW_START = /[лмяґ]/;
const LOW_FEET: typeof FEET = { о: [14, 31], в: [16, 33], ь: [16, 29], ю: [30, 47] };

/** These begin on the right of an oval. After о, ю, в, ь, б and a capital the pen stops at the oval and is lifted. */
const OVAL = /[адосбєф]/;

/** Printed letters: width, then for each stroke its path and the place of its number. */
const PRINT: Record<string, readonly [number, ...(readonly [string, number, number])[]]> = {
  М: [58, ['M8 8 V60', 2, 14], ['M8 8 L27 46 L46 8 V60', 15, 11]],
  м: [42, ['M6 36 V60', 0, 42], ['M6 36 L18 55 L30 36 V60', 12, 36]],
  А: [58, ['M27 8 L7 60', 14, 14], ['M27 8 L47 60', 35, 14], ['M14 42 H40', 24, 39]],
  а: [38, ['M25 41 C20 34 5 34 5 48 C5 62 20 62 25 55', 13, 33], ['M25 36 V60', 28, 36]],
  Т: [56, ['M6 8 H46', 0, 11], ['M26 8 V60', 29, 18]],
  т: [38, ['M4 36 H30', 4, 33], ['M17 36 V60', 20, 46]],
  О: [58, ['M27 8 C14 8 6 19 6 34 C6 49 14 60 27 60 C40 60 48 49 48 34 C48 19 40 8 27 8', 25, 19]],
  о: [38, ['M17 36 C10 36 5 41 5 48 C5 55 10 60 17 60 C24 60 29 55 29 48 C29 41 24 36 17 36', 15, 33]],
  У: [56, ['M6 8 L26 40', 2, 16], ['M46 8 L25 52 C21 60 14 62 8 58', 46, 18]],
  у: [38, ['M5 36 L17 58', 0, 44], ['M29 36 L15 66 C12 73 8 74 4 72', 29, 44]],
  К: [56, ['M8 8 V60', 2, 14], ['M42 8 L8 38', 31, 13], ['M18 30 L44 60', 29, 37]],
  к: [38, ['M6 36 V60', 0, 42], ['M27 36 L6 51', 17, 38], ['M13 46 L28 60', 23, 50]],
};

export const HANDWRITING_HEIGHT = 92;
/** Ukrainian school handwriting leans 25 degrees from the upright. */
export const HANDWRITING_SLANT = 'skewX(-25)';

/** The ids of the teaching part and of the practice after it; each links to the other. */
export const GUIDE_ID = 'handwriting-guide';
export const PRACTICE_ID = 'handwriting-practice';

export interface Stroke { d: string; x: number; number?: { text: string; x: number; y: number } }

/** The place where a stroke starts. */
export const strokeStart = (d: string) => (/^M(-?[\d.]+) (-?[\d.]+)/.exec(d) ?? []).slice(1).map(Number) as [number, number];

/** When each stroke starts and how long it takes, in seconds: a pen that a learner can follow, with a short lift between strokes. */
export function strokeTimes(strokes: Stroke[]) {
  let start = 0;
  return strokes.map(({ d }) => {
    let at = [0, 0], length = 0;
    for (const [, command, values] of d.matchAll(/([MLCVHh])([^MLCVHh]*)/g)) {
      const numbers = values.trim().split(/[ ,]+/).map(Number);
      const points = command === 'V' ? [[at[0], numbers[0]]] : command === 'H' ? [[numbers[0], at[1]]] : command === 'h' ? [[at[0] + numbers[0], at[1]]]
        : numbers.flatMap((value, index) => (index % (command === 'C' ? 6 : 2) === (command === 'C' ? 4 : 0) ? [[value, numbers[index + 1]]] : []));
      for (const point of points) {
        if (command !== 'M') length += Math.hypot(point[0] - at[0], point[1] - at[1]);
        at = point;
      }
    }
    const time = { start: Number(start.toFixed(2)), seconds: Number(Math.max(0.3, length / 32).toFixed(2)) };
    start += time.seconds + 0.4;
    return time;
  });
}

/** The stroke that leads from one letter to the next one, whose own first stroke is known, and the width of the first. */
function join(before: string, char: string, own: string, width: number): [lead: string, width: number] {
  // Leave the two dots of ї clear of the bowl of Р.
  const foot = before === 'Р' && char === 'ї' ? [11, 42] : FEET[before] ?? (LOW_START.test(char) ? LOW_FEET[before] : undefined);
  if (!foot) {
    const lead = (HIGH_END.test(before) ? LEADS_AFTER_HIGH : LEADS)[char] ?? '';
    // The curve of an open в or ь already rises there; the lead to е still goes down to its middle.
    return [/[вь]/.test(before) ? lead.replace(/C\S+ \S+ (\S+) 4\d/, 'C0 41 $1 41').replace('C-2 47', 'C0 41') : lead, width];
  }
  if (!LEADS[char] && !own.startsWith('M0 53')) return ['', width]; // a capital, which nothing leads to
  const start = foot[0] - foot[1];
  return [`M${start} 60 C${start / 2} 60 -4 57 0 53${(LEADS[char] ?? '').replace('M0 53', '')}`, foot[1]];
}

/** Add accents after the word so they neither break a join nor touch the dots of і and ї. */
export function stressStrokes(text: string): Stroke[] {
  return Array.from(text.matchAll(/.\u0301/gu), match => {
    const prefix = text.slice(0, match.index).replaceAll('\u0301', '');
    const dotted = /[ії]/.test(match[0]);
    const x = layoutHandwriting(prefix).width + (dotted ? 1 : 7);
    return { x, d: dotted ? 'M0 19 L6 10' : 'M0 29 L6 20' };
  });
}

/** Only adjacent Ukrainian letters can share a stroke. */
export const joinsLetters = (left: string, right: string) => /\p{Script=Cyrillic}/u.test(left) && /\p{Script=Cyrillic}/u.test(right);

export function layoutHandwriting(text: string, print = false, glyphs = GLYPHS) {
  const accents = print ? [] : stressStrokes(text);
  if (accents.length) text = text.replaceAll('\u0301', '');
  let x = print ? 10 : 30;
  let before = ' ';
  let last = 0;
  const strokes: Stroke[] = [];
  for (const [index, char] of [...text].entries()) {
    if (char === ' ') x += 22;
    else if (char === '.') {
      strokes.push({ d: 'M4 59 h.1', x });
      x += 8;
    } else if (print) {
      const glyph = PRINT[char];
      if (!glyph) throw new Error(`No printed letter for "${char}".`);
      const [width, ...parts] = glyph;
      const left = x;
      strokes.push(...parts.map(([d, nx, ny], index) => ({ d, x: left, number: { text: `${index + 1}`, x: left + nx, y: ny } })));
      x += width;
    } else {
      const next = text[index + 1] ?? '';
      const glyph = (glyphs === GLYPHS && /[а-яґєії]/.test(next) && !LOW_START.test(next) && OPEN[char]) || glyphs[char];
      if (!glyph) throw new Error(`No handwriting for "${char}".`);
      const [width, own, ...rest] = glyph;
      const [lead, taken] = joinsLetters(before, char) ? join(before, char, own, last) : ['', last];
      x += taken - last;
      const lifted = OVAL.test(char) && (HIGH_END.test(before) || before in FEET);
      // The last two curves of a lead to an oval go over its top and back; a lifted pen does not write them.
      const front = lifted ? [lead.split(' C').slice(0, -2).join(' C'), own] : [lead ? lead + own.replace(/^M[-\d.]+ [-\d.]+/, '') : own];
      strokes.push(...[...front, ...rest].map((d) => ({ d, x })));
      x += width;
      last = width;
    }
    before = char;
  }
  strokes.push(...accents);
  return { strokes, width: x + (print ? 14 : 4) };
}

/** The same writing as a still picture, for exercises that show an image. */
export function letterImage(text: string, glyphs = GLYPHS): string {
  const { strokes, width } = layoutHandwriting(text, false, glyphs);
  const paths = strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('');
  return `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${HANDWRITING_HEIGHT}" width="${width * 2}" height="${HANDWRITING_HEIGHT * 2}"><rect width="100%" height="100%" rx="6" fill="#fff"/><path d="M0 60H${width}" stroke="#9bc3e6"/><g transform="${HANDWRITING_SLANT}" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">${paths}</g></svg>`,
  )}`;
}

/** The pictures of lesson 1, which keep the former drawings. Every other lesson uses letterImage. */
export const handwritingImage = (text: string) => letterImage(text, { ...GLYPHS, ...FORMER_GLYPHS });
