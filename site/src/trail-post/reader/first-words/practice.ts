import { words } from './lesson';

document.querySelector<HTMLAnchorElement>('a[href="#books"]')!.onclick = () => {
  document.querySelector<HTMLDetailsElement>('#sources')!.open = true;
  document.querySelector<HTMLDetailsElement>('#books')!.open = true;
};
document.querySelector<HTMLButtonElement>('[data-print]')!.onclick = () => window.print();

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
        if (line.length) {
          button.removeAttribute('data-playing');
          button.replaceChildren(...content);
          button.setAttribute('aria-label', label);
        }
        stopPlayback = undefined;
      };
      stopPlayback = stop;
      if (line.length) {
        button.setAttribute('data-playing', '');
        button.textContent = 'Stop';
        button.setAttribute('aria-label', 'Stop playback');
      }
      function playClip(index: number) {
        voice = clips[index];
        voice.currentTime = 0;
        voice.playbackRate = Number(button.dataset.speed);
        line[index]?.classList.add('speaking');
        voice.onended = () => {
          line[index]?.classList.remove('speaking');
          if (index + 1 === clips.length) stop();
          else timer = window.setTimeout(() => playClip(index + 1), 500);
        };
        voice.play().catch(() => {
          if (stopPlayback !== stop) return;
          stop();
          status.textContent = 'Audio unavailable. Use the written clues.';
          document.querySelector<HTMLDetailsElement>('#silent')!.open = true;
        });
      }
      playClip(0);
    });
  }
}

for (const study of document.querySelectorAll<HTMLElement>('.study')) {
  const model = study.querySelector('svg')!;
  study.querySelector<HTMLButtonElement>('[data-strokes]')!.onclick = () => {
    model.classList.remove('drawing');
    model.getBoundingClientRect();
    model.classList.add('drawing');
  };

  // Capture only the pale copy. Pan outside the SVG or pinch to zoom.
  const pad = model.querySelector<SVGRectElement>('[data-trace]')!;
  const ink = model.querySelector<SVGGElement>('.ink')!;
  const clear = study.querySelector<HTMLButtonElement>('[data-clear]')!;
  clear.onclick = () => {
    ink.replaceChildren();
    clear.hidden = true;
  };
  pad.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    pad.setPointerCapture(event.pointerId);
    const stroke = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
    ink.append(stroke);
    clear.hidden = false;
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
    const following = question.nextElementSibling as HTMLElement;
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
      const explanation = match ? question.querySelector('[data-right]')!
        : question.querySelector('[data-hint-for="' + button.dataset.answer + '"]') ?? question.querySelector('[data-hint]')!;
      question.querySelector('[data-result]')!.replaceChildren(...Array.from(explanation.childNodes, node => node.cloneNode(true)));
    };
  }
}

const input = document.querySelector<HTMLInputElement>('#practice')!;
const change = document.querySelector<HTMLButtonElement>('[data-change]')!;
const prompts = ['here', 'there', 'yes', 'mom', 'dad'] as const;
let current = 0;
change.onclick = () => {
  current = (current + 1) % prompts.length;
  const prompt = document.querySelector<HTMLLabelElement>('label[for=practice]')!;
  prompt.textContent = 'Type “' + words[prompts[current]].meaning + '” from memory.';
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
  const target = prompts[current];
  const word = words[target];
  const value = input.value.trim().toLowerCase();
  change.hidden = value !== word.print;
  if (/[a-z]/i.test(value)) {
    feedback.textContent = 'You used a letter from the English alphabet. Tap the Ukrainian keys above.';
  } else if (value === word.print) {
    change.textContent = current === 0 ? 'Now type “there”'
      : current === prompts.length - 1 ? 'Start again'
      : 'Optional · Try “' + words[prompts[current + 1]].meaning + '”';
    feedback.textContent = target !== 'here' && target !== 'there'
      ? 'All letters match. ' + word.print + ' — ' + word.meaning + '.'
      : target === 'here' ? 'All three match. тут — here. The first and last letters are т.'
      : 'All three match. там — there. The last letter is м.';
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
    const erase = value.length > 2 ? ' Use Backspace to leave the first two.' : '';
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
    player.src = 'https://www.youtube-nocookie.com/embed/' + button.dataset.video;
    player.title = 'Ukrainian Lessons · ' + button.dataset.letter;
    player.allowFullscreen = true;
    button.replaceWith(player);
    player.focus();
  };
}
