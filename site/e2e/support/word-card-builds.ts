import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { buildPreview, type Control } from '../../tests/fixtures/word-card-preview/release-controls';

/**
 * One Astro build that renders the real preview route once for every control (#13671).
 *
 * The build holds the unchanged route file and this page. For each control the page sets the same three
 * variables a build of its own would set, asks the real route for its paths, and renders them with the real
 * page under `/<control>/lexicon-v2/`. The route reads its variables only in `getStaticPaths`, so the page
 * puts them back afterwards for the route's own paths.
 */
const PAGE = `---
import { readFileSync } from 'node:fs';
import Preview, { getStaticPaths as previewPaths } from '../../lexicon-v2/[...path].astro';
export async function getStaticPaths() {
  const paths = [];
  const { ATLAS_WORD_CARD_PREVIEW, ATLAS_WORD_CARD_RELEASE_PATH, ATLAS_WORD_CARD_RELEASE_PIN } = process.env;
  const controls = JSON.parse(readFileSync(process.env.WORD_CARD_CONTROLS, 'utf8'));
  for (const [control, { enabled, artifactPath, pin, examples }] of Object.entries(controls)) {
    Object.assign(process.env, { ATLAS_WORD_CARD_PREVIEW: enabled ? '1' : '0',
      ATLAS_WORD_CARD_RELEASE_PATH: artifactPath || '', ATLAS_WORD_CARD_RELEASE_PIN: pin || '' });
    for (const { params, props } of await previewPaths()) {
      if (!examples && !/^(compare\\/)?(release|word)(\\/|$)/.test(params.path ?? 'release')) continue;
      paths.push({ params: { ...params, control }, props });
    }
  }
  Object.assign(process.env, { ATLAS_WORD_CARD_PREVIEW, ATLAS_WORD_CARD_RELEASE_PATH, ATLAS_WORD_CARD_RELEASE_PIN });
  return paths;
}
---
<Preview {...Astro.props} />
`;

/** `examples` also renders the example cards, which are the same for every control. */
export type SharedControl = Control & { examples?: boolean };

/**
 * Builds every control at once and returns the folder that holds one folder per control.
 *
 * `own` is what the real route renders at `/lexicon-v2/`. The build proof looks for previews in the sitemap
 * only there, so a test of public builds must give it an enabled control.
 */
export function buildPreviews(root: string, controls: Record<string, SharedControl>, own: Control = { enabled: false }): string {
  const pages = join(root, 'src/pages/[control]/lexicon-v2');
  mkdirSync(pages, { recursive: true });
  writeFileSync(join(pages, '[...path].astro'), PAGE);
  // A file, because hundreds of absolute paths can exceed the size limit of one environment variable.
  const manifest = join(root, 'controls.json');
  writeFileSync(manifest, JSON.stringify(controls));
  process.env.WORD_CARD_CONTROLS = manifest;
  try {
    return buildPreview(root, own);
  } finally {
    delete process.env.WORD_CARD_CONTROLS;
  }
}
