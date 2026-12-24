import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { buildPreview, type Control } from '../../tests/fixtures/word-card-preview/release-controls';

/**
 * One Astro build that renders the real preview route once for every control (#13671).
 *
 * The build holds the unchanged route file and this page. For each control the page sets the same three
 * variables a build of its own would set, asks the real route for its paths, and renders them with the real
 * page under `/<control>/lexicon-v2/`. The route reads its variables only in `getStaticPaths`.
 */
const PAGE = `---
import Preview, { getStaticPaths as previewPaths } from '../../lexicon-v2/[...path].astro';
export async function getStaticPaths() {
  const paths = [];
  for (const [control, { enabled, artifactPath, pin, examples }] of Object.entries(JSON.parse(process.env.WORD_CARD_CONTROLS))) {
    Object.assign(process.env, { ATLAS_WORD_CARD_PREVIEW: enabled ? '1' : '0',
      ATLAS_WORD_CARD_RELEASE_PATH: artifactPath || '', ATLAS_WORD_CARD_RELEASE_PIN: pin || '' });
    for (const { params, props } of await previewPaths()) {
      if (!examples && !/^(compare\\/)?(release|word)(\\/|$)/.test(params.path ?? 'release')) continue;
      paths.push({ params: { ...params, control }, props });
    }
  }
  process.env.ATLAS_WORD_CARD_PREVIEW = '0';
  return paths;
}
---
<Preview {...Astro.props} />
`;

/** `examples` also renders the example cards, which are the same for every control. */
export type SharedControl = Control & { examples?: boolean };

/** Builds every control at once and returns the folder that holds one folder per control. */
export function buildPreviews(root: string, controls: Record<string, SharedControl>): string {
  const pages = join(root, 'src/pages/[control]/lexicon-v2');
  mkdirSync(pages, { recursive: true });
  writeFileSync(join(pages, '[...path].astro'), PAGE);
  process.env.WORD_CARD_CONTROLS = JSON.stringify(controls);
  try {
    // The route's own pages stay empty: this build is configured off and only the page above turns controls on.
    return buildPreview(root, { enabled: false });
  } finally {
    delete process.env.WORD_CARD_CONTROLS;
  }
}
