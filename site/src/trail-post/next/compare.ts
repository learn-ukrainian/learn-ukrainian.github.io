// Take one snapshot per state (including wrong answers). Omit only the
// interface, not the contents of buttons, captions, feedback or headings.
export type Row = [number, string];
export function snapshot(root: HTMLElement): Row[] {
  const rows: Row[] = [];
  for (const node of root.querySelectorAll<HTMLElement>('[data-line]')) {
    const copy = node.cloneNode(true) as HTMLElement;
    copy.querySelectorAll('[data-ui]').forEach((n) => n.remove());
    const n = Number(node.dataset.line);
    // Read the accessible representations of the actual SVG drawings.
    if (copy.classList.contains('model')) {
      const print = copy.querySelector('b')?.textContent;
      const drawn = copy
        .querySelector('svg')
        ?.getAttribute('aria-label')
        ?.replace('Watch the pen write ', '');
      rows.push([n, print?.length === 1 ? print + ' → ' + drawn : (drawn ?? '')]);
      continue;
    }
    const ink = copy.querySelectorAll('svg[aria-label^="Handwriting for "]');
    ink.forEach((svg) =>
      svg.replaceWith(svg.getAttribute('aria-label')!.slice('Handwriting for '.length)),
    );
    if (n === 962) {
      rows.push([962, ink[0]?.getAttribute('aria-label')?.slice('Handwriting for '.length) ?? '']);
      rows.push([963, ink[1]?.getAttribute('aria-label')?.slice('Handwriting for '.length) ?? '']);
      continue;
    }
    const text = copy.textContent ?? '';
    if (n === 715 && rows.at(-1)?.[0] === 715) rows[rows.length - 1][1] += ' ' + text;
    else rows.push([n, text]);
  }
  return rows;
}

const normalize = (s: string) => s.replace(/\s+/g, ' ').trim();
function expected(source: string, n: number) {
  // Stage directions, speaker scripts and keys used only to score a choice.
  if ([364, 366, 368, 444, 446].includes(n) || (n >= 376 && n <= 389)) return '';
  if (/^Choices:/.test(source)) return ''; // checked separately, in shuffled order
  if ([137, 143, 149, 424, 429, 434, 821, 827, 833, 969, 975].includes(n)) return '';
  if (n === 952) return source.split('*')[3];
  if (n === 445) return source.replaceAll(', ', '').slice(0, -1);
  if (n === 715) source = source.replace('→', '');
  return normalize(
    source
      .replace(/^#+ /, '')
      .replace(/^(?:Answer|If (?:not|you (?:got|found|chose).*?)):\s*/, '')
      .replace(/\[(?:[A-Z]|and a gap|the learner)[^\]]*\]/g, '')
      .replace(/\(plays [^)]+\)/g, '')
      .replaceAll('*', '')
      .replaceAll('▶', ''),
  );
}

export function differences(source: string, screens: Row[][]) {
  const wanted = ['', ...source.split(/\r?\n/)].map((s, i) => (s === '---' ? '' : expected(s, i)));
  const seen = new Set<number>();
  const faults = new Set<string>();
  let heading = 0;
  for (const screen of screens) {
    let previous = heading;
    heading = screen[0]?.[0] ?? heading;
    for (const [n, words] of screen) {
      if (n < previous) faults.add('Line ' + n + ' appears after ' + previous);
      previous = n;
      seen.add(n);
      const actual = normalize(words.replaceAll('▶', ''));
      if (actual !== wanted[n])
        faults.add(
          'Line ' +
            n +
            ' expected ' +
            JSON.stringify(wanted[n]) +
            ', got ' +
            JSON.stringify(actual),
        );
    }
  }
  wanted.forEach((s, n) => {
    if (s && !seen.has(n)) faults.add('Line ' + n + ' missing ' + JSON.stringify(s));
  });
  return [...faults];
}
