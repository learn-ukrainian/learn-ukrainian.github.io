// Map the shared drawings to one edition before layout, capture or scoring.
// Picture rows contain reference, Ukrainian and English seconds respectively.
export function timeEdition(film, script, timing) {
  const { picture } = timing;
  const col = film.language === 'uk' ? 1 : 2;
  const { speech } = timing[film.language];
  if (
    speech.length !== script.length ||
    picture.at(-1)[0] !== film.duration ||
    picture.some((row, i) =>
      [0, col].some(
        (j) => !Number.isFinite(row[j]) || (i ? row[j] <= picture[i - 1][j] : row[j] !== 0),
      ),
    )
  )
    throw Error('Invalid picture or speech timeline');
  function time(t) {
    const i = picture.findIndex(([ref]) => ref >= t);
    if (i < 0 || t < 0) throw Error('Picture cue outside the timeline');
    if (!i) return 0;
    const a = picture[i - 1],
      b = picture[i];
    return +(a[col] + ((t - a[0]) / (b[0] - a[0])) * (b[col] - a[col])).toFixed(4);
  }
  function move(layer) {
    for (const key of ['at', 'start', 'end', 'until'])
      if (layer[key] != null) layer[key] = time(layer[key]);
    for (const key of ['open', 'draw', 'rule']) if (layer[key]) layer[key] = layer[key].map(time);
    for (const key of ['pos', 'up', 'angle', 'alpha', 'cut'])
      if (Array.isArray(layer[key]?.[0])) for (const frame of layer[key]) frame[0] = time(frame[0]);
    layer.layers?.forEach(move);
  }
  [...film.shots, ...film.labels, ...film.cues, ...film.sound].forEach(move);
  for (const [id, spans] of Object.entries(film.lights))
    film.lights[id] = spans.map((span) => span.map(time));
  film.changes = film.changes.map(time);
  for (const cue of film.score) cue[0] = time(cue[0]);
  film.duration = time(film.duration);

  // A speech row is [source in, source out, film in]. Only the pauses change.
  let previous = 0,
    lastCut = 0;
  return script.map((row, i) => {
    const [from, to, start] = speech[i];
    const end = +(start + (to - from)).toFixed(4);
    if (
      ![from, to, start].every(Number.isFinite) ||
      !(from >= lastCut && to > from && start >= previous && end <= film.duration) ||
      film.cues.some((c) => start < c.end && end > c.start)
    )
      throw Error('Invalid or overlapping speech at line ' + (i + 1));
    previous = end;
    lastCut = to;
    return { ...row, start, end };
  });
}
