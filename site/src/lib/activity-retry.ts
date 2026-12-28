import { CHROME_STRINGS } from './i18n/chrome';

type Labels = Record<'uk' | 'en', { message: string; loading: string; retry: string }>;

// Inline in the head so a failed module cannot prevent its own recovery.
// Keep this function self-contained. Only the site strings cross the build boundary.
function install(labels: Labels, importModule: (url: string) => Promise<unknown>) {
  const delays = [1000, 2000, 4000, 8000];
  const pending = new Map<Element, ReturnType<typeof setTimeout>>();
  const failed = new Set<Element>();
  const epoch = performance.timeOrigin;
  let notice: HTMLElement | undefined;

  function finish(target: Element) {
    clearTimeout(pending.get(target));
    pending.delete(target);
    failed.delete(target);
    if (!failed.size) {
      notice?.remove();
      notice = undefined;
    }
  }

  function show(target: Element, waiting = false) {
    if (!target.isConnected) return finish(target);
    failed.add(target);
    if (notice) {
      // A late rejection upgrades the existing loading message only once.
      const status = notice.querySelector('[role=status]')!;
      const message = labels[notice.lang === 'uk' ? 'uk' : 'en'].message;
      if (!waiting && status.textContent !== message) status.textContent = message;
      return;
    }
    const root = document.documentElement;
    const lang = target.closest('[lang]')?.getAttribute('lang') ?? root.lang;
    let uk = lang === 'uk' || (root.dataset.chromeLocale === 'uk' && !root.hasAttribute('data-trail-post'));
    // A course may have English navigation around Ukrainian exercises.
    const props = target.getAttribute('props');
    if (props) {
      try {
        const { isUkrainian, englishOnly } = JSON.parse(props);
        if (englishOnly?.[1]) uk = false;
        else if (isUkrainian?.[1]) uk = true;
      } catch {
        // Malformed props can themselves trigger hydration-error. Use the page language.
      }
    }
    const locale = uk ? 'uk' : 'en';
    notice = document.createElement('div');
    notice.dataset.activityRetry = '';
    notice.lang = locale;
    notice.style.cssText = 'position:fixed;bottom:1rem;left:50%;transform:translateX(-50%);z-index:1000;padding:1rem;background:Canvas;color:CanvasText;border:1px solid;border-radius:.5rem';
    const status = document.createElement('span');
    status.setAttribute('role', 'status');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = labels[locale].retry;
    button.addEventListener('click', () => window.location.reload());
    notice.append(status, ' ', button);
    document.body.append(notice);
    // Give assistive technology a chance to register the empty live region.
    setTimeout(() => {
      if (status.isConnected && !status.textContent) {
        status.textContent = waiting ? labels[locale].loading : labels[locale].message;
      }
    }, 0);
  }

  function watch(target: Element) {
    // A request that never settles emits no error. Offer reload without
    // starting another import that could execute the same script twice.
    if (!pending.has(target)) pending.set(target, setTimeout(() => show(target, true), 20000));
  }

  function pause(delay: number) {
    return new Promise<void>(resolve => {
      const resume = () => {
        // A known outage should not spend the remaining attempts. The
        // watchdog still offers reload while waiting for the online event.
        if (window.navigator.onLine === false) return;
        clearTimeout(timer);
        window.removeEventListener('online', resume);
        resolve();
      };
      const timer = setTimeout(resume, delay);
      window.addEventListener('online', resume);
    });
  }

  async function loadModule(target: Element, source: string, alreadyFailed = false) {
    watch(target);
    const url = new URL(source, document.baseURI);
    if (!alreadyFailed) {
      try {
        return await importModule(url.href);
      } catch (error) {
        if (!(error instanceof TypeError)) throw error;
      }
    }
    for (const [attempt, delay] of delays.entries()) {
      await pause(delay);
      if (!target.isConnected) return finish(target);
      // One URL per module and round, shared by every island on this page.
      url.searchParams.set('astro-retry', epoch + '-' + attempt);
      try {
        return await importModule(url.href);
      } catch (error) {
        if (!(error instanceof TypeError) || attempt === delays.length - 1) throw error;
      }
    }
  }

  // Astro 7 generates a fresh URL per island before hydration-error. Retrying
  // with start() would also re-arm client:visible after the learner scrolls past.
  // Keep the original import pending so Astro still owns hydration and props.
  window.customElements.whenDefined('astro-island').then(() => {
    const prototype = window.customElements.get('astro-island')!.prototype;
    const original = prototype.importWithRetry;
    if (typeof original !== 'function') return;
    prototype.importWithRetry = function (this: HTMLElement, source: string) {
      if (this.closest('[data-lexicon-practice-island]')) return original.call(this, source);
      return loadModule(this, source);
    };
  });

  document.addEventListener('astro:hydrate', event => finish(event.target as Element), true);
  document.addEventListener('astro:hydration-error', event => {
    const island = event.target as Element;
    if (island.localName === 'astro-island' && !island.closest('[data-lexicon-practice-island]')) show(island);
  });

  function isModule(node: Element): node is HTMLScriptElement {
    return node.matches('script[type=module][src]:not([integrity])')
      && (node as HTMLScriptElement).src.startsWith(window.location.origin + '/_astro/');
  }

  window.addEventListener('error', event => {
    const script = event.target as HTMLScriptElement;
    if (script?.localName === 'script' && isModule(script)) {
      loadModule(script, script.src, true).then(() => finish(script), () => show(script));
    }
  }, true);

  // The parser reaches interactive before deferred modules finish, even if
  // one of their requests hangs and DOMContentLoaded never fires.
  document.addEventListener('readystatechange', () => {
    for (const script of document.querySelectorAll('script[type=module][src]')) {
      if (isModule(script)) {
        watch(script);
        script.addEventListener('load', () => finish(script), { once: true });
      }
    }
  }, { once: true });
}

const labels: Labels = {
  en: { message: 'Couldn’t load.', loading: CHROME_STRINGS.en['practice.loading'], retry: CHROME_STRINGS.en['practice.retry'] },
  uk: { message: 'Не вдалося завантажити', loading: CHROME_STRINGS.uk['practice.loading'], retry: CHROME_STRINGS.uk['practice.retry'] },
};

export const activityRetryScript = '(' + install.toString() + ')(' + JSON.stringify(labels).replaceAll('<', '\\u003c') + ', url => import(url));';
