// Lesson 1 only. Draw upright in copybook units, then lean the points (including
// the control points) before measuring the paths. The pen and ink share a path.
type Point = [x: number, y: number];
type Step = Point | [number, number, number, number, number, number];
type Arrow = [x: number, y: number, degrees: number];
interface Part {
  start: Point;
  steps: Step[];
  number: Point;
}
interface Letter {
  width: number;
  parts: Part[];
  arrows: Arrow[];
}

export function lean(x: number, y: number) {
  return x + (60 - y) * Math.tan(25 * Math.PI / 180);
}

const part = (start: Point, number: Point, ...steps: Step[]): Part => ({ start, number, steps });
const tail: Step[] = [[23,58,26,60,30,60], [34,60,36,57,38,53]];
// Янко pp. 41–42. Same closed oval, with an explicit contact at (7,48).
const oval: Step[] = [
  [23,39,20,36,16,36], [10,36,7,42,7,48],
  [7,55,10,60,14,60], [20,60,23,53,23,48], [23,46,23,44,23,43],
];
const hook: Step[] = [[2,58,4,60,10,60], [20,60,29,30,34,0], [34,53], [34,58,36,60,40,60]];
const curl: Step[] = [[19,44], [19,55,16,60,10,60], [5,60,3,57,3,52]];

const letters: Record<string, Letter> = {
  о: {
    width: 26, parts: [part([23,43], [18,23], ...oval)],
    arrows: [[13,37,158], [15,60,-10]],
  },
  а: {
    width: 38, parts: [part([23,43], [18,23], ...oval, [23,36], [23,53], ...tail)],
    arrows: [[13,37,158], [15,60,-10], [23,52,115]],
  },
  м: {
    width: 48, parts: [part([0,53], [5,74], [0,58,2,60,6,60], [11,60,15,49,18,36],
      [18,53], [18,58,20,60,23,60], [28,60,31,49,34,36], [34,53],
      [34,58,36,60,39,60], [43,60,45,57,48,53])],
    arrows: [[12,54,-49], [18,46,115], [34,46,115]],
  },
  // Янко p. 41. Each arch starts on the preceding leg, above its midpoint.
  т: {
    width: 56, parts: [
      part([10,36], [5,23], [10,60]),
      part([10,46], [19,23], [12,40,16,36,21,36], [25,36,26,39,26,43], [26,60]),
      part([26,46], [35,23], [28,40,32,36,37,36], [41,36,42,39,42,43], [42,53],
        [42,58,44,60,47,60], [51,60,53,57,56,53]),
    ],
    arrows: [[10,55,115], [21,36,0], [37,36,0]],
  },
  у: {
    width: 33, parts: [part([10,36], [6,23], [10,53], [10,58,12,60,15,60],
      [20,60,23,49,25,36], [25,72], [25,83,23,90,18,90], [14,90,12,87,12,83],
      [12,76,17,67,25,60], [33,53])],
    arrows: [[10,47,115], [25,72,115], [14,74,-46]],
  },
  к: {
    width: 34, parts: [part([10,36], [5,23], [10,60]),
      part([26,41], [23,23], [26,38,25,36,22,36], [17,36,17,47,10,48],
        [17,47,21,47,21,51], [21,53,20,54,20,56], [20,59,22,60,25,60], [29,60,31,57,34,53])],
    arrows: [[10,55,115], [18,40,143], [26,60,-6]],
  },
  О: {
    width: 38, parts: [part([31,16], [27,-13], [30,6,26,0,20,0], [10,0,5,16,5,35],
      [5,51,10,60,16,60], [26,60,32,44,32,24], [32,21,31.6,18,31,16])],
    arrows: [[14,2,149], [17,60,-8]],
  },
  М: {
    width: 68, parts: [part([2,53], [7,74], ...hook, [46,60,51,30,54,0],
      [54,53], [54,58,56,60,60,60], [64,60,66,57,68,53])],
    arrows: [[25,35,-51], [34,26,115], [54,26,115]],
  },
  А: {
    width: 48, parts: [part([2,53], [7,74], ...hook, [43,60,46,57,48,53]),
      part([17,36], [6,36], [41,36])],
    arrows: [[26,29,-54], [34,25,115], [38,36,0]],
  },
  // Янко pp. 54, 56. У turns on the middle line and just touches the base.
  У: {
    width: 46, parts: [part([4,12], [1,-13], [7,4,10,0,14,0], [18,0,20,3,20,9],
      [20,18,18,24,18,29], [18,34,20,36,24,36], [30,36,34,22,37,0],
      [37,46], [37,55,35,60,29,60], [24,60,21,57,21,52])],
    arrows: [[19,21,120], [34,16,-56], [37,42,115], [27,60,-160]],
  },
  Т: {
    width: 60, parts: [part([19,0], [13,-13], ...curl), part([33,0], [27,-13], [33,60]),
      part([47,0], [41,-13], [47,53], [47,58,49,60,53,60], [56,60,58,57,60,53]),
      part([7,18], [-5,18], [1,8,5,0,14,0], [62,0])],
    arrows: [[19,24,115], [33,24,115], [47,24,115], [57,0,0]],
  },
  К: {
    width: 52, parts: [part([3,12], [1,-13], [9,12,15,6,19,0], ...curl),
      part([47,10], [44,-13], [47,4,45,0,41,0], [33,0,31,29,19,30],
        [30,28,34,33,34,40], [34,46,33,48,33,53], [33,58,35,60,40,60], [45,60,49,57,52,53])],
    arrows: [[19,17,115], [34,10,131], [34,45,119]],
  },
  '.': { width: 13, parts: [part([8,59], [3,74], [8.6,59])], arrows: [] },
  ',': { width: 14, parts: [part([9,57], [8,79], [10,61,8,65,5,67])], arrows: [[7,65,143]] },
  '?': {
    width: 34, parts: [part([7,14], [2,-13], [7,6,12,0,19,0], [28,0,32,6,32,14],
      [32,27,19,28,19,41]), part([19,59], [13,74], [19.6,59])],
    arrows: [[29,23,145]],
  },
  '!': { width: 17, parts: [part([9,0], [3,-13], [9,42]), part([9,59], [3,74], [9.6,59])], arrows: [[9,28,115]] },
};

export function layout(text: string) {
  if (!text.replaceAll('\u0301', '').trim()) throw new RangeError('Handwriting needs a model');
  const strokes: { d: string; start: Point; number: Point }[] = [];
  const arrows: Arrow[] = [];
  let x = 0;
  let previous = '';
  let right = 0;
  for (const char of text.replaceAll('\u0301', '')) {
    if (char === ' ') {
      x += 24;
      previous = '';
      continue;
    }
    const letter = letters[char];
    if (!letter) throw new RangeError(`No lesson 1 handwriting for ${char}`);
    const point = (px: number, py: number): Point => {
      const sx = lean(px + x, py);
      right = Math.max(right, sx);
      return [sx, py];
    };
    const draw = (steps: Step[]) => steps.map(step => step.length === 2
      ? 'L' + point(...step)
      : 'C' + [point(step[0], step[1]), point(step[2], step[3]), point(step[4], step[5])].join(' ')).join('');

    // One SVG path per touchdown, even across a letter boundary (Янко pp. 65–66).
    const hasTail = /[амтукМК]/.test(previous);
    const afterRoof = previous === 'Т';
    const high = (hasTail || afterRoof) && /[тук]/.test(char);
    const low = hasTail && char === 'м';
    const foot = previous === 'о' && char === 'м';
    // Before an oval the third leg's own tail reaches the oval, then the
    // pen lifts for the roof. Never attach a following letter to the roof.
    if ((hasTail || afterRoof) && /[ао]/.test(char)) {
      strokes.at(afterRoof ? -2 : -1)!.d += draw([[2,51,4,49,7,48]]);
    } else if (high) {
      // After writing the roof, return to the tail tip. Low м already
      // starts at this point, so only high entries need an extra lead.
      if (afterRoof) {
        const tip = point(0,53);
        strokes.push({ start: tip, number: point(3,74), d: 'M' + tip });
      }
      strokes.at(-1)!.d += draw([[4,47,7,40,10,36]]);
      arrows.push([...point(2,50), -45]);
    }
    letter.parts.forEach(({ start, steps, number }, i) => {
      if (i === 0 && (high || low)) {
        // The hook starts exactly at the tail tip.
        strokes.at(-1)!.d += draw(steps);
      } else if (foot && i === 0) {
        const base = point(-12,60);
        strokes.push({ start: base, number: point(-6,74), d: 'M' + base + draw([[0,53], ...steps]) });
      } else {
        const at = point(...start);
        strokes.push({ start: at, number: point(...number), d: 'M' + at + draw(steps) });
      }
    });
    for (const [ax, ay, angle] of letter.arrows) arrows.push([...point(ax, ay), angle]);
    x += letter.width;
    previous = char;
  }
  return { strokes, arrows, width: Math.ceil(right) + 28 };
}
