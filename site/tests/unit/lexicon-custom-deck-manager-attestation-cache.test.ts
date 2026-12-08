import { afterEach, describe, expect, test, vi } from 'vitest';
import { loadAttestationIndex } from '@site/src/components/LexiconCustomDeckManager';
import type { AtlasAttestationRow } from '@site/src/lib/lexicon/paste-text-vocab';

const ROWS: AtlasAttestationRow[] = [{ l: 'привіт', s: 'pryvit', g: 'hello', c: 'A1' }];

function mockFetchOk() {
  return vi.fn(async () => ({
    ok: true,
    json: async () => ROWS,
  })) as unknown as typeof fetch;
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe('loadAttestationIndex cache keying (F001)', () => {
  test('fetches independently per distinct shardBaseUrl instead of sharing one global promise', async () => {
    const fetchMock = mockFetchOk();
    vi.stubGlobal('fetch', fetchMock);

    await loadAttestationIndex('/lexicon-cache-test-a', ['привіт']);
    await loadAttestationIndex('/lexicon-cache-test-b', ['привіт']);

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock).toHaveBeenNthCalledWith(1, '/lexicon-cache-test-a/browse/%D0%9F.json');
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/lexicon-cache-test-b/browse/%D0%9F.json');
  });

  test('reuses the cached promise for the same shardBaseUrl and letter', async () => {
    const fetchMock = mockFetchOk();
    vi.stubGlobal('fetch', fetchMock);

    const [first, second] = await Promise.all([
      loadAttestationIndex('/lexicon-cache-test-c', ['привіт']),
      loadAttestationIndex('/lexicon-cache-test-c', ['привіт']),
    ]);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(first.get('pryvit')).toEqual(second.get('pryvit'));
  });

  test('normalizes a trailing slash so it hits the same cache entry', async () => {
    const fetchMock = mockFetchOk();
    vi.stubGlobal('fetch', fetchMock);

    await loadAttestationIndex('/lexicon-cache-test-d', ['привіт']);
    await loadAttestationIndex('/lexicon-cache-test-d/', ['привіт']);

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  test('a failed fetch for one shardBaseUrl does not evict or block a different shardBaseUrl', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).startsWith('/lexicon-cache-test-fail')) {
        return { ok: false, status: 500, json: async () => [] } as Response;
      }
      return { ok: true, json: async () => ROWS } as unknown as Response;
    });
    vi.stubGlobal('fetch', fetchMock);

    await expect(loadAttestationIndex('/lexicon-cache-test-fail', ['привіт'])).rejects.toThrow();
    const ok = await loadAttestationIndex('/lexicon-cache-test-ok', ['привіт']);

    expect(ok.get('pryvit')).toEqual(ROWS[0]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  test('a failed fetch clears its own cache entry so a retry re-fetches', async () => {
    const fetchMock = vi.fn(async () => ({ ok: false, status: 500, json: async () => [] }) as Response);
    vi.stubGlobal('fetch', fetchMock);

    await expect(loadAttestationIndex('/lexicon-cache-test-retry', ['привіт'])).rejects.toThrow();
    await expect(loadAttestationIndex('/lexicon-cache-test-retry', ['привіт'])).rejects.toThrow();

    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
