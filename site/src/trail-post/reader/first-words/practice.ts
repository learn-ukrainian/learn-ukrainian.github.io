import { words } from './lesson';

let playing: HTMLAudioElement | undefined;
for (const box of document.querySelectorAll<HTMLElement>('[data-listen]')) {
  const voice = box.querySelector('audio')!;
  const status = box.querySelector<HTMLElement>('.audio-status')!;
  for (const button of box.querySelectorAll<HTMLButtonElement>('[data-speed]')) {
    button.addEventListener('click', async () => {
      playing?.pause();
      playing = voice;
      voice.currentTime = 0;
      voice.playbackRate = Number(button.dataset.speed);
      try {
        await voice.play();
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return;
        const alternate = voice.dataset.alternate;
        if (alternate && playing === voice) {
          const rate = voice.playbackRate;
          voice.src = alternate;
          delete voice.dataset.alternate;
          voice.playbackRate = rate;
          status.textContent = 'Backup voice · Halia Raptova, Shtooka.';
          try {
            await voice.play();
            return;
          } catch (backupError) {
            if (backupError instanceof DOMException && backupError.name === 'AbortError') return;
          }
        }
        status.textContent = 'Audio unavailable. The written version is here too.';
      }
    });
  }
}

for (const button of document.querySelectorAll<HTMLButtonElement>('[data-strokes]')) {
  button.onclick = () => {
    const model = button.parentElement!.querySelector('svg')!;
    model.classList.remove('drawing');
    model.getBoundingClientRect();
    model.classList.add('drawing');
  };
}

for (const question of document.querySelectorAll<HTMLElement>('[data-choice]')) {
  for (const button of question.querySelectorAll<HTMLButtonElement>('[data-answer]')) {
    button.onclick = () => {
      const match = question.dataset.choice === button.dataset.answer;
      const explanation = question.querySelector(match ? '[data-right]' : '[data-hint]')!;
      question.querySelector('[data-result]')!.replaceChildren(...Array.from(explanation.childNodes, node => node.cloneNode(true)));
    };
  }
}

const input = document.querySelector<HTMLInputElement>('#practice')!;
const change = document.querySelector<HTMLButtonElement>('[data-change]')!;
let target: 'here' | 'there' = 'here';
change.onclick = () => {
  target = target === 'here' ? 'there' : 'here';
  document.querySelector('label[for=practice]')!.textContent = 'Can you type “' + target + '” from memory?';
  input.value = '';
  resetCopy();
  input.focus();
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
document.querySelector<HTMLButtonElement>('[data-check]')!.onclick = () => {
  const value = input.value.trim().toLowerCase();
  change.hidden = value !== words[target].print;
  if (/[a-z]/i.test(value)) {
    feedback.textContent = 'A Latin letter slipped in. The six keys above give you Ukrainian letters.';
  } else if (value === words[target].print) {
    feedback.textContent = target === 'here'
      ? 'All three match. тут — here. The middle vowel sounds like the one in “food”.'
      : 'All three match. там — there. The last letter gives you the hum.';
  } else if (value[0] !== 'т') {
    feedback.textContent = 'The first letter needs a roof. Which key has one straight leg?';
  } else if (value[1] !== words[target].print[1]) {
    feedback.textContent = target === 'here'
      ? 'Your first letter is right. The middle vowel needs a tail. In тут — here, the last letter repeats the first.'
      : 'The first letter matches. The middle vowel is а, as in мама — mom.';
  } else if (value[2] !== words[target].print[2]) {
    const erase = value.length > 2 ? ' Backspace can take you back to two.' : '';
    feedback.textContent = 'Two letters match.' + erase + (target === 'here'
      ? ' Which key repeats the first letter?'
      : ' Which key adds the hum at the end?');
  } else {
    feedback.textContent = 'The first three letters match. Is there anything extra at the end?';
  }
};

const example = document.querySelector<HTMLElement>('[data-worked]')!;
const tiles = example.querySelector('.options')!;
const result = example.querySelector('[data-result]')!;
const swap = example.querySelector<HTMLButtonElement>('[data-swap]')!;
for (const tile of tiles.querySelectorAll<HTMLButtonElement>('button')) {
  tile.onclick = () => {
    const match = tile.dataset.answer === 'here';
    for (const choice of tiles.children) choice.classList.remove('correct');
    tile.classList.toggle('correct', match);
    result.textContent = match
      ? 'Yes. The same sound starts and ends тут — here. Your finger points to the striped circle.'
      : 'That word ends with a hum. In the recording, the first and last sounds match. Another listen?';
    swap.hidden = !match;
  };
}
swap.onclick = () => {
  tiles.append(tiles.firstElementChild!);
  example.querySelector('details')!.open = false;
  for (const tile of tiles.children) tile.classList.remove('correct');
  result.textContent = '';
  swap.hidden = true;
  const replay = example.querySelector<HTMLButtonElement>('[data-speed]')!;
  replay.focus();
  replay.click();
};

const attempt = document.querySelector<HTMLButtonElement>('[data-attempt]')!;
const follow = document.querySelector<HTMLElement>('[data-follow]')!;
const cue = document.querySelector<HTMLElement>('[data-cue]')!;
const cueHint = document.querySelector<HTMLElement>('[data-cue-hint]')!;
cue.querySelector<HTMLButtonElement>('[data-retry]')!.onclick = () => {
  cueHint.textContent = 'That word points to the circle beside you. Which word ends in a hum?';
};
attempt.onclick = () => {
  cue.hidden = true;
  cueHint.textContent = '';
  follow.hidden = false;
  follow.querySelector('h3')!.focus();
};
follow.querySelector<HTMLButtonElement>('[data-again]')!.onclick = () => {
  follow.hidden = true;
  for (const note of follow.querySelectorAll('details')) note.open = false;
  cue.hidden = false;
  (cue as HTMLDetailsElement).open = false;
  cue.querySelector('summary')!.focus();
};

for (const group of document.querySelectorAll('[data-transfer]')) {
  const rounds = group.querySelectorAll<HTMLElement>('[data-round]');
  rounds.forEach((round, index) => {
    const solution = round.querySelector<HTMLElement>('[data-solution]');
    const status = round.querySelector('[data-result]');
    for (const button of round.querySelectorAll<HTMLButtonElement>('[data-place]')) {
      button.onclick = () => {
        const match = button.dataset.match === 'yes';
        solution!.hidden = !match;
        status!.textContent = match
          ? (button.dataset.place === 'here' ? 'Yes, the plain circle beside you.' : 'Yes, the striped circle across the table.')
          : 'Another listen? “Here” starts and ends with the same sound. “There” ends with a hum.';
      };
    }
    round.querySelector<HTMLButtonElement>('[data-next]')!.onclick = () => {
      if (solution) solution.hidden = true;
      if (status) status.textContent = '';
      for (const note of round.querySelectorAll('details')) note.open = false;
      round.hidden = true;
      const next = rounds[1 - index];
      next.hidden = false;
      next.querySelector('button')!.focus();
    };
  });
}
