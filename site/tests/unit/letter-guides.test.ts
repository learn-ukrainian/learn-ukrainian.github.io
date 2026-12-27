import { expect, test } from 'vitest';
import { LETTER_DRAWINGS, letterGuides } from '../../src/components/letterGuides';
import { layoutHandwriting, strokeStart } from '../../src/components/letterStrokes';

test('a capital or small letter loses its arrows, example join or correction', () => {
  for (const guide of letterGuides(...'ЮЄЇЧШЖЩФҐ')) {
    const drawing = LETTER_DRAWINGS[guide.capital];
    expect(drawing.capital?.length).toBeGreaterThan(0);
    expect(drawing.small.length).toBeGreaterThan(0);
    expect(drawing.mistake.slice(1)).not.toEqual(layoutHandwriting(guide.small).strokes.map(s => s.d));
    expect(guide.next).toBeTruthy();
  }
});

test('both dots of Ї and ї fit inside the tracing pad without clipping', () => {
  for (const letter of 'Її') {
    const [body, ...dots] = layoutHandwriting(letter).strokes;
    const points = dots.map(({ d }) => strokeStart(d));
    expect(points).toHaveLength(2);
    expect(points[0][0]).toBeLessThan(points[1][0]);
    expect(points[0][1]).toBe(points[1][1]);
    // The tracing pen has a round tip three units across. Keep the ink inside the frame.
    expect(points[0][1] - 1.5, letter).toBeGreaterThan(0);
    expect(points[0][1]).toBeLessThan(strokeStart(body.d)[1]);
    expect(strokeStart(body.d)[0]).toBeGreaterThan(0);
  }
});

test('a broken join leaves a gap in a model word or in the guide', () => {
  const joins = letterGuides(...'ЮЄЇЧШЖЩФҐ').map(g => g.small + g.next);
  for (const word of ['їжа', 'школа', 'дякую', 'що', 'фото', 'ґудзик', ...joins]) {
    const { strokes } = layoutHandwriting(word);
    for (let i = 1; i < word.length; i++) {
      const prefix = layoutHandwriting(word.slice(0, i)).strokes;
      const next = strokes[prefix.length];
      const [x, y] = strokeStart(next.d);
      const connected = prefix.filter(s => s.x === prefix.at(-1)!.x).some(s => {
        // The lead can leave a closed oval at the foot of a curve, before the stroke ends.
        return s.d.match(/[CLM][^CLMVHh]+/g)!.some(part => {
          const [endX, endY] = part.match(/-?[\d.]+/g)!.slice(-2).map(Number);
          return x + next.x === endX + s.x && y === endY;
        });
      });
      expect(connected, word.slice(i - 1, i + 1)).toBe(true);
    }
  }
});

test('the oval of ю closes up against the hook of л, м or я', () => {
  const count = layoutHandwriting('ю').strokes.length;
  for (const next of 'лмят') {
    const { strokes } = layoutHandwriting('ю' + next);
    const [x, y] = strokeStart(strokes[count].d);
    const [endX, endY] = strokeStart(strokes[count - 1].d);
    if (next === 'т') expect([x + strokes[count].x, y]).toEqual([endX + strokes[0].x, endY]);
    else {
      expect(y).toBeGreaterThan(endY);
      expect(strokes[count].x - strokes[0].x).toBeGreaterThan(endX + 6);
    }
  }
});
