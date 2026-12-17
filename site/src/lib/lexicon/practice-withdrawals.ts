import manifest from '../../data/lexicon-practice-withdrawals.json';
import type { PracticeDeckData, PracticeIndexItem, PracticeIndexShard } from './srs';

type Projection = (typeof manifest.levels)[keyof typeof manifest.levels];
type AffectedKind = keyof Projection['exerciseCounts'];
const levels: Readonly<Record<string, Projection>> = manifest.levels;
const kinds = Object.keys(manifest.levels.A1.exerciseCounts) as AffectedKind[];

// Compile once. The lightweight index must work without fetching any drill shard.
const withdrawals = new Map<string, Set<string>>();
for (const { level, kind, id } of manifest.rows) {
  const key = level + ':' + kind;
  if (!withdrawals.has(key)) withdrawals.set(key, new Set());
  withdrawals.get(key)!.add(id);
}

export function dictionaryExerciseCounts(level: string, version = manifest.deckVersion) {
  return version === manifest.deckVersion ? levels[level]?.exerciseCounts : undefined;
}

function projectItems(items: PracticeIndexItem[], level: string): PracticeIndexItem[] {
  const removals = levels[level].removeModes;
  const lost = new Map(kinds.map(kind => [kind, new Set<string>(removals[kind])]));
  const cloze = withdrawals.get(level + ':cloze');
  return items.map(item => {
    const modes = item.modes.filter(mode => !lost.get(mode as AffectedKind)?.has(item.lemmaId));
    const clozeIds = item.clozeIds.filter(id => !cloze?.has(id));
    if (clozeIds.length !== item.clozeIds.length) {
      return { ...item, modes, clozeIds, hasCloze: clozeIds.length > 0 };
    }
    return modes.length === item.modes.length ? item : { ...item, modes };
  });
}

/** Index positions never change, so the projected rows can be bound at their original offsets. */
export function projectPracticeIndex(shard: PracticeIndexShard): PracticeIndexShard {
  if (shard.deckVersion !== manifest.deckVersion) return shard;
  const projection = levels[shard.level];
  if (!projection) return shard;
  const items = projectItems(shard.items, shard.level);
  const counts = shard.counts as PracticeIndexShard['counts'] & {
    modeCounts: Record<string, number>;
    modeCoverage: Record<string, number>;
  };
  const modeCoverage = { ...counts.modeCoverage };
  for (const kind of kinds) {
    const eligible = items.filter(item => item.modes.includes(kind)).length;
    modeCoverage[kind] = Number((eligible / items.length).toFixed(4));
  }
  const updatedCounts = {
    ...counts,
    modeCounts: { ...counts.modeCounts, ...projection.exerciseCounts },
    modeCoverage,
    cloze: projection.exerciseCounts.cloze,
    clozeCoverage: modeCoverage.cloze,
    clozeEligibleLexemes: items.filter(item => item.hasCloze).length,
  };
  return { ...shard, items, counts: updatedCounts };
}

/** Keep original drill objects (including their report bindings) and their published order. */
export function filterPracticeExercises<T>(payload: T): T {
  const data = payload as Partial<PracticeDeckData> & Record<string, unknown>;
  if (data?.deckVersion !== manifest.deckVersion || !data.level || !levels[data.level]) return payload;
  const changes: Record<string, unknown> = {};
  if (data.index) changes.index = projectItems(data.index, data.level);
  for (const kind of kinds) {
    const rows = data[kind];
    const ids = withdrawals.get(data.level + ':' + kind);
    if (!ids || !Array.isArray(rows)) continue;
    changes[kind] = rows.filter(row => !ids.has(row[kind + 'Id']));
  }
  return Object.keys(changes).length ? { ...payload, ...changes } : payload;
}
