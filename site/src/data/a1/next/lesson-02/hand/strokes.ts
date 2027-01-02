// Lesson 1 exposes finished, slanted paths. Keep them intact and draw new
// strokes in the same units (top 0, middle 36, base 60).
import { layout as firstLesson, lean } from '../../lesson-01/hand/strokes';

type Model = ReturnType<typeof firstLesson>;
type Stroke = Model['strokes'][number];
type Point = Stroke['start'];
type Step = Point | [number, number, number, number, number, number];
type Arrow = Model['arrows'][number];

const point = (x: number, y: number): Point => [lean(x, y), y];
function draw(...steps: Step[]) {
  return steps.map(s => s.length === 2 ? 'L' + point(...s)
    : 'C' + [point(s[0],s[1]), point(s[2],s[3]), point(s[4],s[5])].join(' ')).join('');
}
function part(start: Point, number: Point, ...steps: Step[]): Stroke {
  return { start: point(...start), number: point(...number), d: 'M' + point(...start) + draw(...steps) };
}
function letter(width: number, strokes: Stroke[], arrows: Arrow[]) {
  return { width, strokes, arrows: arrows.map(([x,y,a]): Arrow => [...point(x,y), a]) };
}

// Янко pp. 37, 50. Turn on the base, rise, then double back through
// the base at the crossing. The loop stays short even on the capital.
function loop(x: number): Step[] {
  return [
    [x,58,x+2,60,x+4,60], [x+7,60,x+8,57,x+9,53], [x+9,60], [x+9,67],
    [x+9,71,x+7,74,x+4,74], [x+1,74,x+1,70,x+3,67],
    [x+4,64,x+6,62,x+9,60], [x+12,58,x+15,56,x+18,53],
  ];
}

const capitalI = firstLesson('К').strokes[0];
const letters: Record<string, Model> = {
  // Янко pp. 35, 38, 43, 45. The dot is a separate touch, 1/4 of
  // the distance from the middle to the top line above the stem.
  і: letter(22, [
    part([10,36], [-5,23], [10,53], [10,58,12,60,15,60], [18,60,20,57,22,53]),
    part([10,27], [13,13], [10.5,27]),
  ], [[10,48,115], [18,59,-31]]),
  ц: letter(43, [part([10,36], [5,23], [10,53], [10,58,12,60,15,60],
    [20,60,23,49,25,36], [25,53], ...loop(25))],
  [[10,48,115], [25,48,115], [34,66,115], [40,56,-31]]),
  с: letter(25, [part([23,43], [18,23], [23,39,20,36,16,36], [10,36,7,42,7,48],
    [7,55,10,60,14,60], [19,60,22,57,25,53])],
  [[13,37,158], [17,60,-12]]),
  е: letter(25, [part([7,48], [-6,31], [14,48,22,46,22,41],
    [22,38,20,36,17,36], [11,36,7,42,7,48], [7,55,10,60,14,60], [19,60,22,57,25,53])],
  [[18,46,-22], [13,37,158], [17,60,-12]]),
  л: letter(32, [part([0,53], [5,74], [0,58,2,60,6,60], [11,60,15,49,18,36],
    [18,53], [18,58,20,60,23,60], [27,60,29,57,32,53])],
  [[12,54,-49], [18,46,115]]),
  н: letter(37, [
    part([10,36], [5,23], [10,60]),
    part([10,48], [12,74], [25,48]),
    part([25,36], [23,23], [25,48], [25,53], [25,58,27,60,30,60], [33,60,35,57,37,53]),
  ], [[10,56,115], [18,48,0], [25,43,115]]),

  // Янко pp. 52–53, 57, 61–62. Л is А without its bar. І and Н
  // start with the first stroke of К, including the curl at the foot.
  Л: letter(48, [firstLesson('А').strokes[0]], [[26,29,-54], [34,25,115], [42,60,-12]]),
  І: letter(26, [capitalI], [[14,6,-36], [19,30,115], [7,59,-154]]),
  Н: letter(52, [capitalI, part([19,36], [4,35], [31,34,43,18,45,7],
    [46,3,44,0,42,0], [39,0,37,5,37,12], [37,53],
    [37,58,39,60,43,60], [47,60,50,57,52,53])],
  [[19,20,115], [7,59,-154], [31,30,-32], [37,39,115]]),
  Ц: letter(61, [part([4,12], [1,-13], [7,4,10,0,14,0], [18,0,20,3,20,9],
    [20,49], [20,56,22,60,27,60], [35,60,40,37,43,0], [43,53], ...loop(43))],
  [[20,25,115], [38,37,-56], [43,25,115], [52,66,115], [58,56,-31]]),
  С: letter(36, [part([31,12], [27,-13], [31,4,28,0,23,0], [12,0,5,17,5,37],
    [5,52,10,60,18,60], [26,60,32,57,36,53])],
  [[16,2,151], [6,27,122], [21,60,-6]]),
  Е: letter(36, [part([31,12], [27,-13], [31,4,27,0,22,0], [15,0,11,7,11,15],
    [11,22,16,28,23,28], [12,28,5,37,5,46], [5,55,10,60,18,60], [26,60,32,57,36,53])],
  [[15,3,146], [17,27,30], [8,36,134], [21,60,-6]]),
};

// Lesson 1's public width is padded for display. These are its pen advances.
const advances: Record<string, number> = {
  а: 38, м: 48, о: 26, т: 56, у: 33, к: 34, А: 48, М: 68, О: 38, Т: 60, У: 46, К: 52,
  '.': 13, ',': 14, '?': 34, '!': 17,
};

export function layout(text: string): Model {
  const clean = text.replaceAll('\u0301', '').replaceAll('…', '...').trim();
  if (!clean) throw new RangeError('Handwriting needs a model');
  const strokes: Stroke[] = [];
  const arrows: Arrow[] = [];
  const dots: Stroke[] = [];
  let x = 0;
  let right = 0;
  let previous = '';

  for (const char of clean) {
    if (char === ' ') {
      x += 24;
      previous = '';
      continue;
    }
    const glyph = letters[char] ?? firstLesson(char);
    const shift = ([px,py]: Point): Point => [x + px, py];
    // Both sets of paths use absolute x,y pairs. Translate control points
    // too, so a single path can run across a join at constant pen speed.
    const move = (path: string) => path.replace(/-?[\d.]+,/g, px => {
      const sx = x + Number.parseFloat(px);
      right = Math.max(right, sx);
      return sx + ',';
    });
    const parts = glyph.strokes.map(({ start, number, d }) => ({
      start: shift(start), number: shift(number), d: move(d),
    }));
    for (const [ax,ay,angle] of glyph.arrows) arrows.push([x + ax, ay, angle]);

    // Янко pp. 65–67. Extend the tail before leaving the paper for
    // a round letter. The roof of Т is written after its tail.
    const tail = /[амтукМКінесцлНЕСЦЛ]/.test(previous);
    const roof = previous === 'Т';
    const high = /[інцкут]/.test(char);
    const low = /[мл]/.test(char);
    const oval = /[аос]/.test(char);
    let join = false;
    if ((tail || roof) && oval) {
      strokes.at(roof ? -2 : -1)!.d += move(draw([2,51,4,49,7,48]));
    } else if (previous === 'о' && high) {
      strokes.at(-1)!.d += move(draw([0,47,5,43,10,36]));
      join = true;
    } else if ((previous === 'о' && low) || (previous === 'І' && high)) {
      const foot = shift(point(previous === 'о' ? -12 : -16,60));
      const bridge = low ? draw([0,53]) : draw([-6,60,4,45,10,36]);
      strokes.push({ start: foot, number: shift(point(-6,74)), d: 'M' + foot + move(bridge) });
      join = true;
    } else if ((tail || roof) && (high || low || char === 'е')) {
      if (roof) {
        const tip = shift(point(0,53));
        strokes.push({ start: tip, number: shift(point(3,74)), d: 'M' + tip });
      }
      if (high) strokes.at(-1)!.d += move(draw([4,47,7,40,10,36]));
      if (char === 'е') strokes.at(-1)!.d += move(draw([2,50,4,48,7,48]));
      join = true;
    }

    // Dot і at the next lift, never in the middle of a continuous join.
    const dot = char === 'і' ? parts.pop() : undefined;
    if (join) {
      const first = parts.shift()!;
      strokes.at(-1)!.d += first.d.slice(('M' + first.start).length);
    }
    if (parts.length) {
      strokes.push(...dots, ...parts);
      dots.length = 0;
    }
    if (dot) dots.push(dot);
    x += advances[char] ?? glyph.width;
    previous = char;
  }
  strokes.push(...dots);
  return { strokes, arrows, width: Math.ceil(right) + 28 };
}
