import { strict as assert } from 'node:assert';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { checkSize, checkTime } from './budget.mjs';

test('a heavier page exceeds the transfer budget even when its script is inline', t => {
  const dir = mkdtempSync(join(tmpdir(), 'phone-'));
  t.after(() => rmSync(dir, { recursive: true }));
  const file = join(dir, 'index.html');
  writeFileSync(file, '<main><h1>Lesson</h1></main>');
  checkSize(file, 1);
  const items = Array.from({ length: 2000 }, (_, i) => i);
  writeFileSync(file, '<main><h1>Lesson</h1></main><script>window.items=' + JSON.stringify(items) + '</script>');
  assert.throws(() => checkSize(file, 1), /gzip bytes/);
});

test('one fast tap cannot hide a slow median or an incomplete sample', () => {
  assert.equal(checkTime('/', [3000, 800, 900, 999, 1100]), 999);
  assert.throws(() => checkTime('/', [1000, 900, 800, 1050, 1100]), /1000 ms/);
  assert.throws(() => checkTime('/', [400, 500, 600, 700]), /missing/);
});
