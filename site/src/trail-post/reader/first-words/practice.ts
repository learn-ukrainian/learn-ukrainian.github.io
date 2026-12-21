import { typingWords, words } from './lesson';

document.querySelector<HTMLAnchorElement>('a[href="#books"]')!.onclick = () => {
  document.querySelector<HTMLDetailsElement>('#sources')!.open = true;
  document.querySelector<HTMLDetailsElement>('#books')!.open = true;
};
for (const link of document.querySelectorAll<HTMLAnchorElement>('a[href="#setup"], a[href="#song"]')) {
  link.onclick = () => { document.querySelector<HTMLDetailsElement>(link.hash)!.open = true; };
}
// Mark only a step the learner explicitly leaves via its Next link.
for (const link of document.querySelectorAll<HTMLAnchorElement>('.tp-reader section a[data-next-step]')) {
  link.onclick = () => {
    const step = document.querySelector<HTMLAnchorElement>('.steps a[href="#' + link.closest('section')!.id + '"]')!;
    step.classList.add('complete');
    step.setAttribute('aria-label', 'Step ' + step.textContent + ' completed');
  };
}
const paper = document.querySelector<HTMLDetailsElement>('#paper')!;
for (const link of document.querySelectorAll<HTMLAnchorElement>('a[href="#paper"]')) {
  link.onclick = () => { paper.open = true; };
}

// Browser print defaults to the practice sheet. Restore its previous state afterwards.
const teacher = document.querySelector<HTMLDetailsElement>('#teacher')!;
let openedForPrint = false;
for (const button of document.querySelectorAll<HTMLButtonElement>('[data-print]')) {
  button.onclick = () => {
    teacher.classList.toggle('print-teacher', button.dataset.print === 'teacher');
    window.print();
  };
}
window.addEventListener('beforeprint', () => {
  openedForPrint = !teacher.classList.contains('print-teacher') && !paper.open;
  if (openedForPrint) paper.open = true;
});
window.addEventListener('afterprint', () => {
  if (openedForPrint) paper.open = false;
  openedForPrint = false;
  teacher.classList.remove('print-teacher');
});

// Only one playback owns the current highlight and any pending inter-word pause.
let stopPlayback: (() => void) | undefined;
for (const box of document.querySelectorAll<HTMLElement>('[data-listen]')) {
  const clips = box.querySelectorAll('audio');
  const line = box.querySelectorAll('.new-print b');
  const status = box.querySelector<HTMLElement>('.audio-status')!;
  for (const button of box.querySelectorAll<HTMLButtonElement>('[data-speed]')) {
    const label = button.getAttribute('aria-label')!;
    const content = [...button.childNodes];
    button.addEventListener('click', () => {
      const wasPlaying = button.hasAttribute('data-playing');
      stopPlayback?.();
      if (wasPlaying) return;
      status.textContent = '';
      let timer: number | undefined;
      let voice: HTMLAudioElement;
      const stop = () => {
        clearTimeout(timer);
        voice.onended = null;
        voice.pause();
        line.forEach(word => word.classList.remove('speaking'));
        button.removeAttribute('data-playing');
        button.replaceChildren(...content);
        button.setAttribute('aria-label', label);
        stopPlayback = undefined;
      };
      stopPlayback = stop;
      button.setAttribute('data-playing', '');
      button.textContent = 'Stop';
      button.setAttribute('aria-label', 'Stop playback');
      function playClip(index: number) {
        voice = clips[index];
        voice.currentTime = 0;
        voice.playbackRate = Number(button.dataset.speed);
        if (box.hasAttribute('data-take')) line.forEach(word => word.classList.add('speaking'));
        else line[index]?.classList.add('speaking');
        voice.onended = () => {
          line[index]?.classList.remove('speaking');
          if (index + 1 === clips.length) stop();
          // The family clips already end with a short breath. Only the drill needs echo time.
          else if (box.hasAttribute('data-sentence')) playClip(index + 1);
          else timer = window.setTimeout(() => playClip(index + 1), voice.playbackRate < 1 ? 1100 : 500);
        };
        voice.play().catch(() => {
          if (stopPlayback !== stop) return;
          stop();
          status.textContent = 'Audio unavailable. Use the written clues.';
          const local = box.closest('[data-ear], [data-family]')?.querySelector('details');
          if (local) local.open = true;
          else document.querySelector<HTMLInputElement>('#silent')!.checked = true;
        });
      }
      playClip(0);
    });
  }
}

let finishTracing: (() => void) | undefined;
for (const study of document.querySelectorAll<HTMLElement>('.study')) {
  let model = study.querySelector('svg')!;
  const watch = study.querySelector<HTMLButtonElement>('[data-strokes]');
  if (watch) watch.onclick = () => {
    model.classList.remove('drawing');
    model.getBoundingClientRect();
    model.classList.add('drawing');
  };

  const trace = study.querySelector<HTMLButtonElement>('[data-draw]')!;
  const pad = study.querySelector<HTMLDivElement>('[data-trace]')!;
  const clear = study.querySelector<HTMLButtonElement>('[data-clear]')!;
  const undo = study.querySelector<HTMLButtonElement>('[data-undo]')!;
  const swap = study.querySelector<HTMLButtonElement>('[data-case-switch]');
  const { pronounce, capital, glyph } = study.dataset;
  let ink = model.querySelector<SVGGElement>('.ink')!;
  function syncTools() {
    clear.disabled = undo.disabled = !ink.childElementCount;
    const label = model.dataset.case === 'capital' ? capital : pronounce ?? glyph;
    for (const control of [trace, clear, undo, watch]) {
      if (control) control.setAttribute('aria-label', control.textContent + ' ' + label);
    }
  }
  if (swap && pronounce && capital) swap.onclick = () => {
    const upper = study.classList.toggle('capital');
    model = study.querySelector<SVGSVGElement>(upper ? '[data-case=capital]' : '[data-case=small]')!;
    ink = model.querySelector<SVGGElement>('.ink')!;
    swap.firstChild!.textContent = upper ? 'Try small ' : 'Try capital ';
    swap.querySelector('span')!.textContent = upper ? pronounce : capital;
    syncTools();
  };
  // Only an explicit tap arms touch drawing. A pan cancels the click.
  const setTracing = (active: boolean) => {
    trace.setAttribute('aria-pressed', String(active));
    trace.textContent = active ? 'Done tracing' : 'Trace';
    finishTracing = active ? () => setTracing(false) : undefined;
    syncTools();
  };
  trace.onclick = () => {
    const enable = trace.getAttribute('aria-pressed') !== 'true';
    finishTracing?.();
    if (enable) setTracing(true);
  };
  pad.onclick = () => {
    if (trace.getAttribute('aria-pressed') !== 'true') trace.click();
  };
  clear.onclick = () => { ink.replaceChildren(); syncTools(); };
  undo.onclick = () => { ink.lastElementChild?.remove(); syncTools(); };
  pad.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    if (trace.getAttribute('aria-pressed') !== 'true') {
      if (event.pointerType === 'touch') return;
      trace.click();
    }
    pad.setPointerCapture(event.pointerId);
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
    pad.onpointermove = draw;
    pad.onlostpointercapture = () => { pad.onpointermove = null; };
  };
}

for (const button of document.querySelectorAll<HTMLButtonElement>('[data-peek]')) {
  button.onclick = () => {
    const show = button.getAttribute('aria-expanded') !== 'true';
    button.setAttribute('aria-expanded', String(show));
    button.textContent = show ? 'Hide last letter' : 'Show last letter';
  };
}

for (const question of document.querySelectorAll<HTMLElement>('[data-choice]')) {
  const next = question.querySelector<HTMLButtonElement>('[data-next]');
  if (next) next.onclick = () => {
    stopPlayback?.();
    question.hidden = true;
    const following = question.nextElementSibling?.matches('[data-ear]')
      ? question.nextElementSibling as HTMLElement
      : document.querySelector<HTMLElement>('[data-ear]')!;
    following.querySelector('details')!.open = false;
    following.querySelector('[data-result]')!.replaceChildren();
    following.querySelectorAll('[data-answer]').forEach(choice => choice.classList.remove('correct', 'wrong'));
    following.querySelector<HTMLButtonElement>('[data-next]')!.hidden = true;
    following.querySelector('.audio-status')!.textContent = '';
    following.hidden = false;
    following.querySelector('button')!.focus();
  };
  for (const button of question.querySelectorAll<HTMLButtonElement>('[data-answer]')) {
    button.onclick = () => {
      const match = question.dataset.choice === button.dataset.answer;
      for (const choice of question.querySelectorAll('[data-answer]')) {
        choice.classList.toggle('correct', choice === button && match);
        choice.classList.toggle('wrong', choice === button && !match);
      }
      if (next) next.hidden = !match;
      const confirmation = question.querySelector<HTMLElement>('[data-confirm]');
      if (confirmation) confirmation.hidden = !match;
      if (match) question.querySelector<HTMLButtonElement>('[data-peek][aria-expanded="false"]')?.click();
      const explanation = match ? question.querySelector('[data-right]')!
        : question.querySelector('[data-hint-for="' + button.dataset.answer + '"]') ?? question.querySelector('[data-hint]')!;
      question.querySelector('[data-result]')!.replaceChildren(...Array.from(explanation.childNodes, node => node.cloneNode(true)));
    };
  }
}

const input = document.querySelector<HTMLInputElement>('#practice')!;
const change = document.querySelector<HTMLButtonElement>('[data-change]')!;
const device = document.querySelector<HTMLButtonElement>('[data-device]')!;
device.onclick = () => {
  const own = input.inputMode === 'none';
  input.inputMode = own ? 'text' : 'none';
  input.placeholder = own ? 'Type with your keyboard' : 'Tap the keys below';
  device.textContent = own ? 'Use the six keys' : 'Use my own keyboard';
  if (own) input.focus();
  else input.blur();
};
let current = 0;
change.onclick = () => {
  current = (current + 1) % typingWords.length;
  stopPlayback?.();
  const target = typingWords[current];
  for (const part of document.querySelectorAll<HTMLElement>('[data-tip], [data-dictation]')) {
    part.hidden = (part.dataset.tip ?? part.dataset.dictation) !== target;
  }
  document.querySelector<HTMLDetailsElement>('.keyboard details')!.open = false;
  const prompt = document.querySelector<HTMLLabelElement>('label[for=practice]')!;
  prompt.textContent = 'Type “' + words[target].meaning + '” from memory.';
  document.querySelector('[data-count]')!.textContent = target === 'mom' ? 'Bonus' : (current + 1) + ' of 4';
  input.value = '';
  resetCopy();
  prompt.focus();
};
const feedback = document.querySelector<HTMLElement>('.keyboard [data-result]')!;
function resetCopy() {
  feedback.textContent = '';
  change.hidden = true;
}
for (const key of document.querySelectorAll<HTMLButtonElement>('[data-key]')) {
  key.onclick = () => {
    if (!document.querySelector<HTMLInputElement>('#silent')!.checked) {
      const play = document.querySelector<HTMLButtonElement>('[data-pronounce="' + key.dataset.key + '"] [data-speed="1"]')!;
      stopPlayback?.();
      play.click();
    }
    input.value += key.dataset.key;
    resetCopy();
  };
}
input.oninput = resetCopy;
document.querySelector<HTMLButtonElement>('[data-erase]')!.onclick = () => {
  input.value = input.value.slice(0, -1);
  resetCopy();
};
const check = document.querySelector<HTMLButtonElement>('[data-check]')!;
input.onkeydown = event => {
  if (event.key === 'Enter' && !event.isComposing) {
    input.blur();
    check.click();
  }
};
check.onclick = () => {
  const target = typingWords[current];
  const word = words[target];
  const value = input.value.trim().toLowerCase();
  change.hidden = value !== word.print;
  if (!value) {
    feedback.textContent = 'Type the word first, then check it.';
  } else if (/[a-z]/i.test(value)) {
    feedback.textContent = 'You used a letter from the English alphabet. Switch to Ukrainian or use the six keys.';
  } else if (value === word.print) {
    const next = typingWords[current + 1];
    change.textContent = !next ? 'Start again'
      : (next === 'mom' ? 'Optional · Try “' : 'Now type “') + words[next].meaning + '”';
    feedback.textContent = target !== 'here' && target !== 'there'
      ? (target === 'dad' ? 'All six keys! ' : 'All letters match. ') + word.print + ' — ' + word.meaning + '.'
      : target === 'here' ? 'You typed тут — here! The first and last letters match.'
      : 'там — there. The last letter is м.';
  } else if (target !== 'here' && target !== 'there') {
    const miss = [...word.print].findIndex((letter, i) => value[i] !== letter);
    feedback.textContent = miss < 0 ? 'Remove the extra letters at the end.'
      : 'Check letter ' + (miss + 1) + '. Look for ' + word.print[miss] + '.';
  } else if (value[0] !== 'т') {
    feedback.textContent = 'The first letter is т. Look for a top bar and a vertical stem.';
  } else if (value[1] !== word.print[1]) {
    feedback.textContent = target === 'here'
      ? 'The first letter matches. The middle vowel is у, the one that extends below the line.'
      : 'The first letter matches. The middle vowel is а, as in мама — mom.';
  } else if (value[2] !== word.print[2]) {
    const erase = value.length > 2 ? ' Remove everything after the first two.' : '';
    feedback.textContent = 'Two letters match.' + erase + (target === 'here'
      ? ' Which key repeats the first letter?'
      : ' Finish with м, as in мама — mom.');
  } else {
    feedback.textContent = 'The first three letters match. Remove the extra letters at the end.';
  }
};

for (const button of document.querySelectorAll<HTMLButtonElement>('[data-video]')) {
  button.onclick = () => {
    const player = document.createElement('iframe');
    stopPlayback?.();
    player.src = 'https://www.youtube-nocookie.com/embed/' + button.dataset.video + '?autoplay=1';
    player.allow = 'autoplay; fullscreen';
    player.tabIndex = 0;
    player.title = 'Ukrainian Lessons · ' + button.dataset.letter;
    player.allowFullscreen = true;
    button.replaceWith(player);
    player.focus({ preventScroll: true });
  };
}
