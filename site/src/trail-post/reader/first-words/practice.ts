// Only one recording plays at a time.
let stopPlayback: (() => void) | undefined;
for (const box of document.querySelectorAll<HTMLElement>('[data-listen]')) {
  const clips = box.querySelectorAll('audio');
  const line = box.querySelectorAll('[data-word]');
  const status = box.querySelector<HTMLElement>('.audio-status')!;
  for (const button of box.querySelectorAll<HTMLButtonElement>('[data-speed]')) {
    const text = button.textContent!;
    const label = button.getAttribute('aria-label')!;
    button.onclick = () => {
      const wasPlaying = button.hasAttribute('data-playing');
      stopPlayback?.();
      if (wasPlaying) return;
      status.textContent = '';
      let voice: HTMLAudioElement;
      const stop = () => {
        voice.onended = null;
        voice.pause();
        line.forEach(word => word.classList.remove('speaking'));
        button.removeAttribute('data-playing');
        button.textContent = text;
        button.setAttribute('aria-label', label);
        stopPlayback = undefined;
      };
      stopPlayback = stop;
      button.setAttribute('data-playing', '');
      button.textContent = 'Stop';
      button.setAttribute('aria-label', 'Stop playback');
      const playClip = (index: number) => {
        voice = clips[index];
        voice.currentTime = 0;
        voice.playbackRate = Number(button.dataset.speed);
        line[index]?.classList.add('speaking');
        voice.onended = () => {
          line[index]?.classList.remove('speaking');
          if (index + 1 === clips.length) stop();
          else playClip(index + 1);
        };
        voice.play().catch(() => {
          if (stopPlayback !== stop) return;
          stop();
          status.textContent = box.closest('[data-choice]')
            ? 'The recording didn’t play. Choose any answer for a written clue.'
            : 'The recording didn’t play. Try again.';
        });
      };
      playClip(0);
    };
  }
}

let finishTracing: (() => void) | undefined;
for (const study of document.querySelectorAll<HTMLElement>('.pad')) {
  const model = study.querySelector('svg')!;
  const ink = model.querySelector<SVGGElement>('.ink')!;
  const area = study.querySelector<HTMLElement>('[data-trace]')!;
  const trace = study.querySelector<HTMLButtonElement>('[data-draw]')!;
  const undo = study.querySelector<HTMLButtonElement>('[data-undo]')!;
  const clear = study.querySelector<HTMLButtonElement>('[data-clear]')!;
  const watch = study.querySelector<HTMLButtonElement>('[data-strokes]');
  const label = trace.getAttribute('aria-label')!;
  if (watch) watch.onclick = () => {
    model.classList.remove('drawing');
    model.getBoundingClientRect();
    model.classList.add('drawing');
  };
  const syncTools = () => { clear.disabled = undo.disabled = !ink.childElementCount; };
  // Only an explicit tap arms touch drawing, so a finger can still scroll past.
  const setTracing = (active: boolean) => {
    trace.setAttribute('aria-pressed', String(active));
    trace.textContent = active ? 'Done tracing' : 'Trace';
    trace.setAttribute('aria-label', active ? label.replace('Trace', 'Done tracing') : label);
    finishTracing = active ? () => setTracing(false) : undefined;
  };
  trace.onclick = () => {
    const enable = trace.getAttribute('aria-pressed') !== 'true';
    finishTracing?.();
    if (enable) setTracing(true);
  };
  area.onclick = () => { if (trace.getAttribute('aria-pressed') !== 'true') trace.click(); };
  clear.onclick = () => { ink.replaceChildren(); syncTools(); };
  undo.onclick = () => { ink.lastElementChild?.remove(); syncTools(); };
  area.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    if (trace.getAttribute('aria-pressed') !== 'true') {
      if (event.pointerType === 'touch') return;
      trace.click();
    }
    area.setPointerCapture(event.pointerId);
    const stroke = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
    ink.append(stroke);
    syncTools();
    const draw = (point: PointerEvent) => {
      if (point.pointerId !== event.pointerId) return;
      const screen = model.createSVGPoint();
      screen.x = point.clientX;
      screen.y = point.clientY;
      stroke.points.appendItem(screen.matrixTransform(model.getScreenCTM()!.inverse()));
    };
    draw(event);
    area.onpointermove = draw;
    area.onlostpointercapture = () => { area.onpointermove = null; };
  };
}

const reply = (question: Element, name: string) => {
  const text = [...question.querySelectorAll<HTMLElement>('[data-reply]')].find(node => node.dataset.reply === name)!;
  question.querySelector('[data-result]')!.replaceChildren(...[...text.childNodes].map(node => node.cloneNode(true)));
};

for (const question of document.querySelectorAll<HTMLElement>('[data-choice]')) {
  const after = question.querySelector('[data-after]');
  const answers = question.querySelectorAll<HTMLButtonElement>('[data-answer]');
  for (const button of answers) button.onclick = () => {
    const match = button.dataset.answer === question.dataset.choice;
    for (const other of answers) {
      other.classList.toggle('correct', match && other === button);
      other.classList.toggle('wrong', !match && other === button);
    }
    reply(question, button.dataset.answer!);
    if (match && after) question.querySelector('[data-result]')!.after(after);
  };
}

for (const question of document.querySelectorAll<HTMLElement>('[data-tiles]')) {
  const target = question.dataset.tiles!.split('|');
  const output = question.querySelector('output')!;
  const start = [...output.childNodes];
  const tiles = question.querySelectorAll<HTMLButtonElement>('[data-tile]');
  const again = question.querySelector<HTMLButtonElement>('[data-restart]')!;
  const result = question.querySelector('[data-result]')!;
  let placed = 0;
  for (const tile of tiles) tile.onclick = () => {
    if (tile.getAttribute('aria-disabled') || placed === target.length) return;
    if (tile.textContent !== target[placed]) {
      reply(question, 'wrong');
      return;
    }
    tile.setAttribute('aria-disabled', 'true');
    placed += 1;
    output.textContent = target.slice(0, placed).join(question.dataset.join);
    again.hidden = false;
    if (placed === target.length) {
      output.classList.add('correct');
      reply(question, 'right');
    } else result.replaceChildren();
  };
  again.onclick = () => {
    placed = 0;
    output.replaceChildren(...start);
    output.classList.remove('correct');
    result.replaceChildren();
    tiles.forEach(tile => tile.removeAttribute('aria-disabled'));
    tiles[0].focus();
    again.hidden = true;
  };
}

for (const hunt of document.querySelectorAll<HTMLElement>('[data-hunt]')) {
  const result = hunt.parentElement!.querySelector('[data-result]')!;
  const buttons = [...hunt.querySelectorAll('button')];
  const wanted = buttons.filter(button => button.textContent!.toLowerCase() === hunt.dataset.hunt);
  for (const button of buttons) button.onclick = () => {
    if (!wanted.includes(button)) {
      result.textContent = 'That one has a different sound. Look for two slanting lines and a bar, or an oval with a line on the right.';
      return;
    }
    button.classList.add('correct');
    button.setAttribute('aria-pressed', 'true');
    const found = wanted.filter(match => match.classList.contains('correct')).length;
    result.textContent = found === wanted.length ? 'You found all four.' : found + ' of ' + wanted.length + ' found.';
  };
}

const typing = document.querySelector<HTMLElement>('[data-typing]')!;
const fields = [...typing.querySelectorAll<HTMLInputElement>('[data-word]')];
const device = typing.querySelector<HTMLButtonElement>('[data-device]')!;
let field = fields[0];
const choose = (next: HTMLInputElement) => {
  field = next;
  fields.forEach(other => other.classList.toggle('active', other === next));
};
const checkField = (input: HTMLInputElement) => {
  const result = input.parentElement!.querySelector('[data-result]')!;
  const target = input.dataset.word!;
  const value = input.value.trim().toLowerCase();
  const done = value === target;
  input.classList.toggle('correct', done);
  const miss = [...value].findIndex((char, i) => char !== target[i]);
  if (done) result.textContent = 'Correct.';
  else if (/[a-z]/.test(value)) result.textContent = 'That is a letter from the English alphabet. Use the six keys or switch to Ukrainian.';
  else if (miss < 0) result.textContent = '';
  else if (miss >= target.length) result.textContent = 'You have an extra letter at the end.';
  else {
    const cue = typing.querySelector('[data-cue="' + target[miss] + '"]')!.textContent;
    result.textContent = 'Letter ' + (miss + 1) + ' should sound like ' + cue + '.';
  }
  return done;
};
for (const input of fields) {
  input.onfocus = () => choose(input);
  input.oninput = () => { checkField(input); };
}
choose(field);
for (const key of typing.querySelectorAll<HTMLButtonElement>('[data-key]')) key.onclick = () => {
  if (field.classList.contains('correct')) choose(fields.find(input => !input.classList.contains('correct')) ?? field);
  if (field.classList.contains('correct')) return;
  field.value += key.dataset.key;
  checkField(field);
};
typing.querySelector<HTMLButtonElement>('[data-erase]')!.onclick = () => {
  field.value = field.value.slice(0, -1);
  checkField(field);
};
device.onclick = () => {
  const own = field.inputMode === 'none';
  fields.forEach(input => { input.inputMode = own ? 'text' : 'none'; });
  device.setAttribute('aria-pressed', String(own));
  if (own) field.focus();
};

for (const button of document.querySelectorAll<HTMLButtonElement>('[data-video]')) button.onclick = () => {
  stopPlayback?.();
  const player = document.createElement('iframe');
  player.src = 'https://www.youtube-nocookie.com/embed/' + button.dataset.video + '?autoplay=1';
  player.allow = 'autoplay; fullscreen';
  player.allowFullscreen = true;
  player.tabIndex = 0;
  player.title = 'Anna Ohoiko, Ukrainian Lessons · ' + button.dataset.title;
  button.replaceWith(player);
  player.focus({ preventScroll: true });
};

document.querySelector<HTMLButtonElement>('[data-print]')!.onclick = () => window.print();
