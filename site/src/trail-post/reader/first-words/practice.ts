import { words } from './lesson';

document.querySelector<HTMLAnchorElement>('a[href="#books"]')!.onclick = () => {
  document.querySelector<HTMLDetailsElement>('#books')!.open = true;
};
document.querySelector<HTMLButtonElement>('[data-print]')!.onclick = () => window.print();

let playing: HTMLAudioElement | undefined;
for (const box of document.querySelectorAll<HTMLElement>('[data-listen]')) {
  const clips = box.querySelectorAll('audio');
  const status = box.querySelector<HTMLElement>('.audio-status')!;
  for (const button of box.querySelectorAll<HTMLButtonElement>('[data-speed]')) {
    button.addEventListener('click', () => {
      status.textContent = '';
      if (playing) {
        playing.onended = null;
        playing.pause();
      }
      function playClip(index: number) {
        const voice = clips[index];
        playing = voice;
        voice.currentTime = 0;
        voice.playbackRate = Number(button.dataset.speed);
        voice.onended = index + 1 < clips.length ? () => playClip(index + 1) : null;
        voice.play().catch(error => {
          if (playing !== voice || error.name === 'AbortError') return;
          status.textContent = 'Audio unavailable. Use the written clues.';
          document.querySelector<HTMLDetailsElement>('#silent')!.open = true;
        });
      }
      playClip(0);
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
        round.querySelector<HTMLElement>('.silent-cue')!.hidden = match;
        status!.textContent = match
          ? (button.dataset.place === 'here' ? 'Yes, the striped circle beside you.' : 'Yes, the plain circle across the table.')
          : '“Here” starts and ends with т. “There” ends in м. Check the last sound and try again.';
      };
    }
    round.querySelector<HTMLButtonElement>('[data-next]')!.onclick = () => {
      if (solution) {
        solution.hidden = true;
        round.querySelector<HTMLElement>('.silent-cue')!.hidden = false;
      }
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
