# Peer worker parity check

The assigned worker ran these checks on 2026-12-19 UTC at product revision `29568d8c47df0d26b5789481078fd738a4ee1664`. The two browser checks could not start, and Sources did not verify store selection. The clean-index pre-commit hook ran successfully.

| Check | Exit | Result and final output |
| --- | ---: | --- |
| Hardened Chromium version | 1 | `Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'playwright'`. The output ended with `code: 'ERR_MODULE_NOT_FOUND'` and `Node.js v26.15.1`. No browser version was printed. |
| Playwright outside-origin navigation | 127 | `./node_modules/.bin/playwright: No such file or directory`. No test ran. |
| Sources `verify_word` | Included in area exit | `target: verify_word`, `ok: true`, `status: 200`. |
| Sources area | 1 | Receipt reported `ok: false`, `passed: 2`, and `failed: ["store_selection"]`. `/health` and `verify_word` passed. Store selection was unverified (`selector_missing`). |
| Product pre-commit hook | 0 | All 30 checks reported `(no files to check)Skipped` on the clean index. The last line was `package boundary ratchet (scripts/)....................(no files to check)Skipped`. |

## Commands

The Chromium probe ran from `site/`.

```bash
node --input-type=module -e 'import {launchHardenedChromium} from "./e2e/support/hardened-browser.mjs"; const b = await launchHardenedChromium(); try { console.log(b.version()); } finally { await b.close(); }'
```

The Playwright configuration in task scratch imported `./playwright.config` through a link to the product configuration. It pointed `testDir` at `site/e2e` and set `webServer: undefined`. The command also ran from `site/`, with `$proof_dir` pointing to task scratch.

```bash
./node_modules/.bin/playwright test e2e/origin-allowlist.spec.ts \
  --grep 'a navigation to an outside origin' --workers=1 --reporter=list \
  --config "$proof_dir/no-web-server.config.ts" --output "$proof_dir/results"
```

The Sources and hook commands ran from the repository root. The index was clean before the hook ran.

```bash
"$LU_PYTHON" -I -B -m lu_machinery.ops.verify_run --area sources
git hook run pre-commit
```
