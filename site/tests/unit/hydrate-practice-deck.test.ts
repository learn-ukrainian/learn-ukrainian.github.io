import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';
import { afterEach, describe, expect, test, vi } from 'vitest';
import practicePointer from '../../src/data/lexicon-practice-deck.pointer.json';
import withdrawals from '../../src/data/lexicon-practice-withdrawals.json';
import {
  assertAllowedDownloadUrl,
  assertNotClobberingRicherLocal,
  assertPracticeWithdrawals,
  downloadGzip,
  fetchReleaseAsset,
  downloadUrl,
  parsePackage,
} from '../../scripts/hydrate-practice-deck.mjs';

describe('practice withdrawal release checks', () => {
  function publishedFiles() {
    return practicePointer.files.map(({ path }) => [path, readFileSync(join('public/lexicon', path))] as const);
  }

  test('the checked union covers every pinned cloze and rejects a missing identity', () => {
    const files = publishedFiles();
    const cloze = withdrawals.rows.filter(row => row.kind === 'cloze');
    expect(cloze).toHaveLength(3641);
    expect(withdrawals.rows).toHaveLength(4101);
    const missing = withdrawals.rows.filter(row => row !== cloze.at(-1));
    expect(() => assertPracticeWithdrawals(practicePointer, files, { ...withdrawals, rows: missing }))
      .toThrow('withdrawal inventory');
  });

  test('refuses a stale release or an index projection that drops a surviving mode', () => {
    const files = publishedFiles();
    expect(() => assertPracticeWithdrawals(practicePointer, files, withdrawals)).not.toThrow();
    expect(() => assertPracticeWithdrawals(practicePointer, files, { ...withdrawals, gzSha256: 'other' }))
      .toThrow('pinned release');
    const changed = structuredClone(withdrawals);
    changed.levels.B1.removeModes.paronym.push('additional-lemma');
    expect(() => assertPracticeWithdrawals(practicePointer, files, changed)).toThrow('index projection');
  });

  test.each([0, 2])('rejects a withdrawal matching %i published exercises within its level and kind', count => {
    const files = publishedFiles();
    const file = files.find(([name]) => name === 'practice-paronym.B1.json')!;
    const shard = JSON.parse(file[1].toString());
    const target = shard.paronym.find((row: { paronymId: string }) => row.paronymId === 'par_42a6a39064f8');
    shard.paronym.splice(shard.paronym.indexOf(target), 1, ...Array(count).fill(target));
    const altered = files.map(entry => entry === file ? [file[0], Buffer.from(JSON.stringify(shard))] : entry);
    expect(() => assertPracticeWithdrawals(practicePointer, altered, withdrawals))
      .toThrow(`B1/paronym/par_42a6a39064f8, found ${count}`);
  });
});

const ASSET_URL =
  'https://github.com/learn-ukrainian/learn-ukrainian.github.io/releases/download/atlas-practice-deck/lexicon-practice-deck.json.gz';
const VERSIONED_ASSET_URL =
  'https://github.com/learn-ukrainian/learn-ukrainian.github.io/releases/download/atlas-practice-deck/lexicon-practice-deck-atlas-practice-v1-0123456789ab.json.gz';

function sha256(data: Buffer): string {
  return createHash('sha256').update(data).digest('hex');
}

function packageFixture(
  path = 'practice-index.A1.json',
  content = '{"schema":"atlas-practice-index","schemaVersion":1,"deckVersion":"deck","level":"A1"}\n',
) {
  const fileBytes = Buffer.from(content, 'utf8');
  const packageBytes = Buffer.from(
    JSON.stringify({
      schema: 'atlas-practice-deck-package',
      schemaVersion: 1,
      deckVersion: 'deck',
      files: [{ path, content }],
    }),
    'utf8',
  );
  const gzBytes = gzipSync(packageBytes);
  const pointer = {
    asset_url: ASSET_URL,
    deck_version: 'deck',
    package_schema_version: 1,
    gz_sha256: sha256(gzBytes),
    package_sha256: sha256(packageBytes),
    gz_bytes: gzBytes.length,
    package_bytes: packageBytes.length,
    file_count: 1,
    files: [
      {
        path,
        level: path.split('.')[1],
        kind: path.split('.')[0].slice('practice-'.length),
        bytes: fileBytes.length,
        sha256: sha256(fileBytes),
      },
    ],
  };
  return { gzBytes, packageBytes, pointer };
}

function okResponse(gzBytes: Buffer) {
  return {
    ok: true,
    arrayBuffer: async () =>
      gzBytes.buffer.slice(gzBytes.byteOffset, gzBytes.byteOffset + gzBytes.byteLength),
  };
}

function mockReleaseDownloads(binaryFetch: (url: string, options: RequestInit) => Promise<ReturnType<typeof okResponse>>) {
  vi.stubGlobal('fetch', (url: string, options: RequestInit) => {
    if (url.includes('/releases/tags/')) {
      return Promise.resolve({
        ok: true,
        json: async () => ({ assets: [ASSET_URL, VERSIONED_ASSET_URL].map((url, index) => ({
          name: url.split('/').at(-1), id: index + 1,
        })) }),
      });
    }
    return binaryFetch(url, options);
  });
}

describe('hydrate practice deck release download', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  test.each(['GH_TOKEN', 'GITHUB_TOKEN'])('uses %s only for the release API', async (tokenName) => {
    vi.stubEnv('GH_TOKEN', '');
    vi.stubEnv('GITHUB_TOKEN', '');
    vi.stubEnv(tokenName, 'test-token');
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ assets: [
        { id: 42, name: 'lexicon-practice-deck.json.gz' },
      ] }) })
      .mockResolvedValueOnce(okResponse(Buffer.from('asset')))
      .mockResolvedValueOnce(okResponse(Buffer.from('cdn')));
    vi.stubGlobal('fetch', fetchMock);

    await fetchReleaseAsset(ASSET_URL);
    expect(fetchMock).toHaveBeenNthCalledWith(1,
      'https://api.github.com/repos/learn-ukrainian/learn-ukrainian.github.io/releases/tags/atlas-practice-deck',
      expect.objectContaining({ headers: expect.objectContaining({
        Authorization: 'Bearer test-token', Accept: 'application/vnd.github+json',
      }) }),
    );
    expect(fetchMock).toHaveBeenNthCalledWith(2,
      'https://api.github.com/repos/learn-ukrainian/learn-ukrainian.github.io/releases/assets/42',
      expect.objectContaining({ headers: expect.objectContaining({
        Authorization: 'Bearer test-token', Accept: 'application/octet-stream',
      }) }),
    );
    await fetchReleaseAsset('https://objects.githubusercontent.com/pinned.gz');
    expect(fetchMock.mock.calls[2][1].headers).not.toHaveProperty('Authorization');
  });

  test('adds deterministic cache-busting query parameters after first attempt', () => {
    const { pointer } = packageFixture();

    expect(downloadUrl(pointer, 0)).toBe(ASSET_URL);
    expect(downloadUrl(pointer, 1)).toBe(
      `${ASSET_URL}?atlas_practice_deck_sha256=${pointer.gz_sha256}&atlas_practice_deck_attempt=1`,
    );
  });

  test('preserves the versioned filename when adding cache-busting query parameters', () => {
    const { pointer } = packageFixture();
    const pointerWithVersioned = { ...pointer, asset_url: VERSIONED_ASSET_URL };

    expect(downloadUrl(pointerWithVersioned, 0)).toBe(VERSIONED_ASSET_URL);
    expect(downloadUrl(pointerWithVersioned, 1)).toBe(
      `${VERSIONED_ASSET_URL}?atlas_practice_deck_sha256=${pointer.gz_sha256}&atlas_practice_deck_attempt=1`,
    );
  });

  test('retries stale gzip responses with cache-busting URL', async () => {
    const { gzBytes, pointer } = packageFixture();
    const staleGzBytes = gzipSync(Buffer.from('{"old":true}'));
    const fetchMock = vi.fn().mockResolvedValueOnce(okResponse(staleGzBytes)).mockResolvedValueOnce(okResponse(gzBytes));
    mockReleaseDownloads(fetchMock);

    await expect(downloadGzip(pointer)).resolves.toEqual(gzBytes);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      expect.stringContaining('atlas_practice_deck_attempt=1'),
      expect.objectContaining({ cache: 'no-store' }),
    );
  });

  test('explains that re-downloading cannot fix a stale pointer after repeated sha mismatch', async () => {
    const { pointer } = packageFixture();
    const staleGzBytes = gzipSync(Buffer.from('{"old":true}'));
    const fetchMock = vi.fn().mockResolvedValue(okResponse(staleGzBytes));
    mockReleaseDownloads(fetchMock);

    await expect(downloadGzip(pointer)).rejects.toThrow('Re-downloading cannot fix a stale pointer.');
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  test('verifies package and shard hashes before writing', () => {
    const { packageBytes, pointer } = packageFixture();

    const files = parsePackage(packageBytes, pointer);

    expect(files).toHaveLength(1);
    expect(files[0][0]).toBe('practice-index.A1.json');
    expect(files[0][1].toString('utf8')).toContain('"atlas-practice-index"');
  });

  test('accepts versioned github.com release-asset URLs unchanged', () => {
    expect(assertAllowedDownloadUrl(VERSIONED_ASSET_URL)).toBe(VERSIONED_ASSET_URL);
  });

  test.each([
    ['http://github.com/learn-ukrainian/learn-ukrainian.github.io/releases/download/t/f.gz', 'non-https scheme'],
    ['https://evil.test/lexicon-practice-deck.json.gz', 'off-allowlist host'],
    ['https://github.com.evil.test/file.gz', 'look-alike host'],
    ['https://fake-githubusercontent.com/x.gz', 'hyphen-spoof CDN host'],
    ['https://github.com/attacker/repo/releases/download/t/evil.gz', 'github.com different repo'],
  ])('rejects non-allowlisted asset URL: %s (%s)', (url) => {
    expect(() => assertAllowedDownloadUrl(url)).toThrow(/allowlisted|https/);
  });
});

describe('practice deck imperative package contract', () => {
  // Test the transport boundary with opaque content, not synthetic certified cards.
  test.each(['A1', 'A2', 'B1', 'B2', 'C1'])('accepts a pinned imperative shard at %s byte-for-byte', (level) => {
    const path = `practice-imperative.${level}.json`;
    const content = `{"schema":"atlas-practice-imperative","schemaVersion":1,"deckVersion":"deck","level":"${level}","imperative":[]}\n`;
    const { packageBytes, pointer } = packageFixture(path, content);

    expect(parsePackage(packageBytes, pointer)).toEqual([[path, Buffer.from(content, 'utf8')]]);
  });

  test.each([
    '../practice-imperative.A1.json',
    '/practice-imperative.A1.json',
    'nested/practice-imperative.A1.json',
    'nested\\practice-imperative.A1.json',
    'practice-imperative.C2.json',
    'practice-imperative.a1.json',
    'practice-imperative.A1.json.tmp',
    'practice-unknown.A1.json',
    'practice-imperative.A1.json\n',
    'practice-imperative.\u202eA1.json',
  ])('rejects unsafe or unsupported pointer shard %j', (path) => {
    const { packageBytes, pointer } = packageFixture(path);
    expect(() => parsePackage(packageBytes, pointer)).toThrow('unsafe Atlas practice deck shard path');
  });

  test.each<[string, string | number]>([
    ['bytes', 0],
    ['sha256', '0'.repeat(64)],
  ])('rejects an imperative shard whose pinned %s differs', (key, value) => {
    const { packageBytes, pointer } = packageFixture('practice-imperative.A1.json');
    const corrupted = { ...pointer, files: [{ ...pointer.files[0], [key]: value }] };
    expect(() => parsePackage(packageBytes, corrupted)).toThrow('shard hash mismatch');
  });

  test.each(['package_bytes', 'package_sha256'])('rejects altered imperative package %s', (key) => {
    const { packageBytes, pointer } = packageFixture('practice-imperative.A1.json');
    const corrupted = { ...pointer, [key]: key === 'package_bytes' ? 0 : '0'.repeat(64) };
    expect(() => parsePackage(packageBytes, corrupted)).toThrow(/package (size|sha) mismatch/);
  });

  test.each(['sha256', 'bytes', 'level', 'kind'])('rejects missing imperative pointer metadata %s', (key) => {
    const { packageBytes, pointer } = packageFixture('practice-imperative.A1.json');
    const file = { ...pointer.files[0] };
    delete (file as Record<string, unknown>)[key];
    expect(() => parsePackage(packageBytes, { ...pointer, files: [file] })).toThrow(`missing ${key}`);
  });

  test.each<[string, unknown, string]>([
    ['schema', 'other', 'schema mismatch'],
    ['schemaVersion', 2, 'schemaVersion mismatch'],
    ['deckVersion', 'other', 'deckVersion mismatch'],
    ['files', [], 'file count mismatch'],
    ['files', [{ path: '../practice-imperative.A1.json', content: '{}' }], 'unsafe Atlas practice deck shard path'],
    ['files', [{ path: 'practice-imperative.A2.json', content: '{}' }], 'not pinned by pointer'],
    ['files', [{ path: 'practice-imperative.A1.json', content: null }], 'missing string content'],
    ['files', [{ path: 'practice-imperative.A1.json', content: '{}' }], 'shard hash mismatch'],
  ])('rejects invalid imperative package %s (%s)', (key, value, message) => {
    const { packageBytes, pointer } = packageFixture('practice-imperative.A1.json');
    const altered = Buffer.from(JSON.stringify({ ...JSON.parse(packageBytes.toString('utf8')), [key]: value }));
    // Re-pin the outer envelope so the inner guard must catch the defect.
    expect(() => parsePackage(altered, {
      ...pointer, package_bytes: altered.length, package_sha256: sha256(altered),
    })).toThrow(message);
  });

  test.each(['pointer', 'package'])('rejects duplicate imperative shards in the %s', (where) => {
    const { packageBytes, pointer } = packageFixture('practice-imperative.A1.json');
    const payload = JSON.parse(packageBytes.toString('utf8'));
    payload.files.push(payload.files[0]);
    const duplicated = Buffer.from(JSON.stringify(payload));
    const files = where === 'pointer'
      ? [pointer.files[0], pointer.files[0]]
      : [pointer.files[0], { ...pointer.files[0], path: 'practice-imperative.A2.json', level: 'A2' }];
    expect(() => parsePackage(duplicated, {
      ...pointer, files, file_count: 2,
      package_bytes: duplicated.length, package_sha256: sha256(duplicated),
    })).toThrow(`duplicate Atlas practice deck ${where} shard`);
  });
});

describe('practice deck local-work guard', () => {
  let dir: string | undefined;

  afterEach(() => {
    vi.unstubAllEnvs();
    if (dir) rmSync(dir, { recursive: true, force: true });
  });

  function richerLocalIndex(lexemes: number): string {
    dir = mkdtempSync(join(tmpdir(), 'practice-deck-guard-'));
    writeFileSync(join(dir, 'practice-index.A1.json'), JSON.stringify({ counts: { lexemes } }));
    return dir;
  }

  function pointerWithIndexCount(lexemes: number) {
    const { pointer } = packageFixture();
    (pointer.files[0] as any).counts = { lexemes };
    return pointer;
  }

  test('refuses to overwrite a richer local practice deck', async () => {
    await expect(assertNotClobberingRicherLocal(pointerWithIndexCount(3), richerLocalIndex(5))).rejects.toThrow(
      /local practice deck with 5 lexemes.*published release with only 3/,
    );
  });

  test('force escape hatch permits an intentional practice deck restore', async () => {
    vi.stubEnv('ATLAS_MANIFEST_FORCE_HYDRATE', '1');
    await expect(assertNotClobberingRicherLocal(pointerWithIndexCount(3), richerLocalIndex(5))).resolves.toBeUndefined();
  });
});
