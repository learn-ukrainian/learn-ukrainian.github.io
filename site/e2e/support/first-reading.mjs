// Build the real reader in a disposable Astro project. No route or build flag in
// the shipping site can expose this lesson or its recordings.
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

export function buildFirstReading() {
  const project = mkdtempSync(join(process.env.LU_TASK_SCRATCH || tmpdir(), 'first-reading-'));
  const root = join(project, 'site');
  mkdirSync(root);
  symlinkSync(resolve('node_modules'), join(root, 'node_modules'), 'dir');
  mkdirSync(join(root, 'src/pages'), { recursive: true });
  cpSync('src/trail-post', join(root, 'src/trail-post'), { recursive: true });
  for (const dir of ['styles', 'css', 'lib', 'components', 'data']) {
    symlinkSync(resolve('src', dir), join(root, 'src', dir), 'dir');
  }
  cpSync('public/favicon.svg', join(root, 'public/favicon.svg'));
  cpSync('../scripts/curriculum/pedagogy_config.py', join(root, '../scripts/curriculum/pedagogy_config.py'));
  writeFileSync(join(root, 'astro.config.mjs'),
    "import react from '@astrojs/react'; export default { integrations: [react()] };");
  writeFileSync(join(root, 'src/pages/index.astro'),
    "---\nimport FirstReading from '../trail-post/reader/first-words/FirstReading.astro';\n---\n<FirstReading />");
  execFileSync(resolve('node_modules/.bin/astro'), ['build'], { cwd: root, stdio: 'pipe' });
  return project;
}

// Export only the disposable build. Relative references would break when the
// HTML is opened from disk, including font URLs inside the stylesheet.
export function standaloneReading(project) {
  const dist = join(project, 'site/dist');
  const read = path => readFileSync(join(dist, path));
  const data = (path, mime) => `data:${mime};base64,${read(path).toString('base64')}`;
  const clips = new Map();
  return read('/index.html').toString()
    .replace(/media-src [^;]+;/, 'media-src data:;')
    .replace('href="/favicon.svg"', () => `href="${data('/favicon.svg', 'image/svg+xml')}"`)
    .replace(/<link rel="stylesheet" href="([^"]+)">/g, (_, href) => {
      // The course frame imports every Noto Sans subset and a legacy WOFF
      // fallback. Preserve unicode-range so Ukrainian and Latin use the right face.
      const css = read(href).toString().replace(/@font-face\{[^}]+\}/g, face => {
        const path = face.match(/_astro\/noto-sans-(?:latin|cyrillic)-(?:400|700)-normal\.[\w-]+\.woff2/)?.[0];
        if (!path) return '';
        return face.replace(/src:[^;}]+/, () => `src:url(${data(path, 'font/woff2')}) format("woff2")`);
      });
      return `<style>${css}</style>`;
    })
    .replace(/<script type="module" src="([^"]+)"><\/script>/g,
      (_, src) => `<script type="module">${read(src).toString().replaceAll('</script', '<\\/script')}</script>`)
    .replace(/src="(\/_astro\/[^"]+\.mp3)"/g, (_, src) => {
      if (clips.has(src)) return `data-repeat="${clips.get(src)}"`;
      clips.set(src, clips.size);
      return `src="${data(src, 'audio/mpeg')}"`;
    })
    .replace('</body>', `<script>
      const originals = document.querySelectorAll('audio[src]');
      for (const clip of document.querySelectorAll('audio[data-repeat]')) {
        clip.src = originals[clip.dataset.repeat].src;
      }
    </script></body>`);
}
