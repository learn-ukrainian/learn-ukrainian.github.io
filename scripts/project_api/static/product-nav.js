// Shared chrome for learn-ukrainian Monitor pages: product switcher,
// machinery-compatible theme toggle, and UTC/plain-age time formatters.
(() => {
  const THEME_KEY = 'machinery-theme';
  const THEMES = { auto: 'System', light: 'Light', dark: 'Dark' };

  function readStoredTheme() {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      return { mode: Object.hasOwn(THEMES, saved) ? saved : 'auto', saved: true };
    } catch {
      return { mode: 'auto', saved: false };
    }
  }

  function writeStoredTheme(mode) {
    try {
      if (mode === 'auto') localStorage.removeItem(THEME_KEY);
      else localStorage.setItem(THEME_KEY, mode);
      return true;
    } catch {
      return false;
    }
  }

  function applyTheme(mode) {
    if (mode === 'auto') delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = mode;
  }

  function formatUtc(value) {
    const moment = value instanceof Date ? value : (value ? new Date(value) : null);
    if (!(moment instanceof Date) || Number.isNaN(moment.getTime())) return null;
    return `${moment.toISOString().slice(0, 16).replace('T', ' ')} UTC`;
  }

  function plainAge(seconds) {
    if (typeof seconds !== 'number' || !Number.isFinite(seconds) || seconds < 0) return null;
    const s = Math.floor(seconds);
    if (s < 60) return '< 1 min old';
    const m = Math.floor(s / 60);
    if (m < 60) return `${m} min old`;
    const h = Math.floor(m / 60);
    const remM = m % 60;
    if (h < 24) return remM ? `${h} hr ${remM} min old` : `${h} hr old`;
    const d = Math.floor(h / 24);
    const remH = h % 24;
    return remH ? `${d} d ${remH} hr old` : `${d} d old`;
  }

  window.ProductChrome = { formatUtc, plainAge };

  const preference = readStoredTheme();
  applyTheme(preference.mode);

  const toggle = document.getElementById('theme-toggle');
  if (toggle) {
    toggle.innerHTML = '<div class="theme-options" role="group" aria-label="Color theme">'
      + Object.entries(THEMES)
        .map(([mode, label]) => `<button type="button" data-mode="${mode}">${label}</button>`)
        .join('')
      + '</div><span class="theme-memory" role="status"></span>';
    const buttons = toggle.querySelectorAll('button');
    const memory = toggle.querySelector('.theme-memory');
    const paint = () => {
      for (const btn of buttons) btn.setAttribute('aria-pressed', String(btn.dataset.mode === preference.mode));
      const note = preference.saved ? '' : 'Storage unavailable. Theme applies to this page.';
      if (memory.textContent !== note) memory.textContent = note;
    };
    for (const btn of buttons) {
      btn.addEventListener('click', () => {
        preference.mode = btn.dataset.mode;
        preference.saved = writeStoredTheme(preference.mode);
        applyTheme(preference.mode);
        paint();
      });
    }
    paint();
  }

  const nav = document.getElementById('product-nav');
  if (!nav) return;
  const origin = (port) => `${location.protocol}//${location.hostname}:${port}/`;
  const links = [
    { label: 'Machinery overview', href: '/machinery' },
    { label: 'Fleet & comms', href: '/fleet' },
    { label: 'Subscriptions', href: '/subscriptions' },
    { label: 'Pull requests', href: '/pull-requests' },
    { label: 'Milestones', href: '/milestones' },
    { label: 'Model statistics', href: '/model-stats' },
    { label: 'Learn Ukrainian', href: '/', active: true },
    { label: 'Learner site', href: origin(4321) },
    { label: 'KubeDojo', href: origin(8768) },
  ];
  nav.replaceChildren(...links.map(({ label, href, active }) => {
    const link = document.createElement('a');
    link.href = href;
    link.textContent = label;
    if (active) link.className = 'active';
    return link;
  }));
})();
