import { words } from './lesson';

for (const link of document.querySelectorAll<HTMLAnchorElement>('a[href="#books"], a[href="#cues"]')) {
  link.addEventListener('click', () => {
    document.querySelector<HTMLDetailsElement>(link.hash)!.open = true;
  });
}

let playing: HTMLAudioElement | undefined;
for (const box of document.querySelectorAll<HTMLElement>('[data-listen]')) {
  const voice = box.querySelector('audio')!;
  const status = box.querySelector<HTMLElement>('.audio-status')!;
  for (const button of box.querySelectorAll<HTMLButtonElement>('[data-speed]')) {
    button.addEventListener('click', async () => {
      status.textContent = '';
      playing?.pause();
      playing = voice;
      voice.currentTime = 0;
      voice.playbackRate = Number(button.dataset.speed);
      try {
        await voice.play();
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return;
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
      for (const choice of question.querySelectorAll('[data-answer]')) {
        choice.classList.toggle('correct', choice === button && match);
      }
      const explanation = match ? question.querySelector('[data-right]')!
        : question.querySelector('[data-hint-for="' + button.dataset.answer + '"]') ?? question.querySelector('[data-hint]')!;
      question.querySelector('[data-result]')!.replaceChildren(...Array.from(explanation.childNodes, node => node.cloneNode(true)));
      const confirm = question.querySelector<HTMLDetailsElement>('[data-confirm]');
      if (confirm) {
        confirm.hidden = !match;
        if (!match) confirm.open = false;
      }
    };
  }
}

const input = document.querySelector<HTMLInputElement>('#practice')!;
const change = document.querySelector<HTMLButtonElement>('[data-change]')!;
let target: 'here' | 'there' = 'here';
change.onclick = () => {
  target = target === 'here' ? 'there' : 'here';
  change.textContent = target === 'here' ? 'Now type “there”' : 'Try “here” again';
  const prompt = document.querySelector<HTMLLabelElement>('label[for=practice]')!;
  prompt.textContent = 'Type “' + target + '” from memory.';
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
document.querySelector<HTMLButtonElement>('[data-check]')!.onclick = () => {
  const value = input.value.trim().toLowerCase();
  change.hidden = value !== words[target].print;
  if (/[a-z]/i.test(value)) {
    feedback.textContent = 'You used a letter from the English alphabet. Tap the Ukrainian keys above.';
  } else if (value === words[target].print) {
    feedback.textContent = target === 'here'
      ? 'All three match. тут — here. The first and last letters are т.'
      : 'All three match. там — there. The last letter is м.';
  } else if (value[0] !== 'т') {
    feedback.textContent = 'The first letter is т. Look for a top bar and a vertical stem.';
  } else if (value[1] !== words[target].print[1]) {
    feedback.textContent = target === 'here'
      ? 'The first letter matches. The middle vowel is у, the one that extends below the line.'
      : 'The first letter matches. The middle vowel is а, as in мама — mom.';
  } else if (value[2] !== words[target].print[2]) {
    const erase = value.length > 2 ? ' Use Backspace to leave the first two.' : '';
    feedback.textContent = 'Two letters match.' + erase + (target === 'here'
      ? ' Which key repeats the first letter?'
      : ' Finish with м, as in мама — mom.');
  } else {
    feedback.textContent = 'The first three letters match. Remove the extra letters at the end.';
  }
};

const example = document.querySelector<HTMLElement>('[data-worked]')!;
const tiles = example.querySelector('.options')!;
const result = example.querySelector('[data-result]')!;
const swap = example.querySelector<HTMLButtonElement>('[data-swap]')!;
const newCue = document.querySelector<HTMLElement>('[data-new-cue]')!;
let reversed = false;
for (const tile of tiles.querySelectorAll<HTMLButtonElement>('button')) {
  tile.onclick = () => {
    const match = tile.dataset.answer === 'here';
    for (const choice of tiles.children) choice.classList.remove('correct');
    tile.classList.toggle('correct', match);
    result.textContent = match
      ? 'Yes. The same sound starts and ends тут — here. Point to the striped circle.'
      : 'That word ends in м. Listen for the same sound at the beginning and end.';
    swap.hidden = !match || reversed;
    if (match && reversed && newCue.hidden) {
      newCue.hidden = false;
      newCue.querySelector('h3')!.focus();
    }
  };
}
swap.onclick = () => {
  reversed = true;
  tiles.append(tiles.firstElementChild!);
  for (const note of example.querySelectorAll('details')) note.open = false;
  for (const tile of tiles.children) tile.classList.remove('correct');
  result.textContent = '';
  swap.hidden = true;
  const speed = example.querySelector('audio')!.playbackRate;
  const replay = example.querySelector<HTMLButtonElement>('[data-speed="' + speed + '"]')!;
  replay.focus();
  replay.click();
};

const attempt = document.querySelector<HTMLButtonElement>('[data-attempt]')!;
const follow = document.querySelector<HTMLElement>('[data-follow]')!;
const cue = document.querySelector<HTMLElement>('[data-cue]')!;
const cueHint = document.querySelector<HTMLElement>('[data-cue-hint]')!;
cue.querySelector<HTMLButtonElement>('[data-retry]')!.onclick = () => {
  cueHint.textContent = 'That word points to the circle beside you. For the seat across the table, choose the word ending in м.';
};
attempt.onclick = () => {
  cue.hidden = true;
  cueHint.textContent = '';
  follow.hidden = false;
  follow.querySelector('h3')!.focus();
};
follow.querySelector<HTMLButtonElement>('[data-again]')!.onclick = () => {
  follow.hidden = true;
  follow.querySelector<HTMLElement>('[data-confirm]')!.hidden = true;
  follow.querySelector('[data-result]')!.replaceChildren();
  follow.querySelector('.correct')?.classList.remove('correct');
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
        for (const seat of round.querySelectorAll('[data-place]')) {
          seat.classList.toggle('correct', seat === button && match);
        }
        solution!.hidden = !match;
        if (!match) {
          for (const note of solution!.querySelectorAll('details')) note.open = false;
        }
        if (match) round.querySelector('details')!.open = false;
        status!.textContent = match
          ? (button.dataset.place === 'here' ? 'Yes, the plain circle beside you.' : 'Yes, the striped circle across the table.')
          : 'The circles have moved. “Here” starts and ends with т. “There” ends in м. Check the last sound and try again.';
      };
    }
    round.querySelector<HTMLButtonElement>('[data-next]')!.onclick = () => {
      if (solution) solution.hidden = true;
      round.querySelector('.correct')?.classList.remove('correct');
      if (status) status.textContent = '';
      for (const note of round.querySelectorAll('details')) note.open = false;
      round.hidden = true;
      const next = rounds[1 - index];
      next.hidden = false;
      next.querySelector('button')!.focus();
    };
  });
}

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
