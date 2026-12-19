// Build the real reader in a disposable Astro project. No route or build flag in
// the shipping site can expose this lesson or its recordings.
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, symlinkSync, writeFileSync } from 'node:fs';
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
