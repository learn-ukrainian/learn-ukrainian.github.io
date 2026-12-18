// The source comparisons are for reflection. No scoring or persistent answer state.
export function initExercises(root: HTMLElement) {
  const target = (id: string) => document.getElementById(id)!;
  const panel = (button: HTMLElement) => target(button.getAttribute('aria-controls')!);
  for (const group of root.querySelectorAll('[data-tabs]')) {
    const tabs = Array.from(group.querySelectorAll<HTMLButtonElement>('[role=tab]'));
    function select(active: HTMLButtonElement) {
      for (const tab of tabs) {
        tab.setAttribute('aria-selected', String(tab === active));
        tab.tabIndex = tab === active ? 0 : -1;
        panel(tab).hidden = tab !== active;
      }
    }
    tabs.forEach((tab, i) => {
      tab.onclick = () => select(tab);
      tab.onkeydown = (event) => {
        const offset = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
        if (!offset) return;
        event.preventDefault();
        const next = tabs[(i + offset + tabs.length) % tabs.length];
        select(next);
        next.focus();
      };
    });
    select(tabs[0]);
  }
  for (const pick of root.querySelectorAll<HTMLElement>('[data-pick]')) {
    const cards = pick.querySelectorAll<HTMLButtonElement>('.card');
    const after = target(pick.dataset.pick + '-after');
    after.hidden = true;
    for (const card of cards) {
      panel(card).hidden = true;
      card.onclick = () => {
        const expand = panel(card).hidden;
        for (const other of cards) {
          const open = card === other && expand;
          panel(other).hidden = !open;
          other.setAttribute('aria-expanded', String(open));
        }
        after.hidden = false;
      };
    }
  }
  for (const button of root.querySelectorAll<HTMLButtonElement>('[data-reveal]')) {
    const answer = panel(button);
    answer.hidden = true;
    button.onclick = () => {
      answer.hidden = !answer.hidden;
      button.setAttribute('aria-expanded', String(!answer.hidden));
    };
  }
  for (const group of root.querySelectorAll<HTMLElement>('[data-choices]')) {
    const end = target(group.dataset.choices!);
    end.hidden = true;
    const buttons = group.querySelectorAll<HTMLButtonElement>('[data-for]');
    for (const button of buttons) {
      target(button.dataset.for!).hidden = true;
      button.onclick = () => {
        for (const other of buttons) {
          other.setAttribute('aria-pressed', String(other === button));
          target(other.dataset.for!).hidden = other !== button;
        }
        end.hidden = false;
      };
    }
  }
}
