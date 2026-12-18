export type TrackFamily = 'core' | 'seminar';

export interface TrackDefinition {
  readonly id: string;
  readonly family: TrackFamily;
}

export const TRACK_DEFINITIONS: readonly TrackDefinition[];
export const ALL_TRACK_IDS: readonly string[];
export const PUBLIC_TRACK_IDS: readonly string[];
export const PUBLIC_TRACK_SET: ReadonlySet<string>;
export const PUBLIC_CORE_TRACK_IDS: readonly string[];
export const PUBLIC_SEMINAR_TRACK_IDS: readonly string[];
export const HIDDEN_TRACK_IDS: readonly string[];
export const HIDDEN_TRACK_SET: ReadonlySet<string>;

export function getPublicTrackIdsByFamily(
  family: TrackFamily,
  publicIds?: readonly string[],
): string[];

export function getHiddenTrackIds(publicIds?: readonly string[]): string[];

export function isPublicTrack(
  id: string,
  publicIds?: ReadonlySet<string> | readonly string[],
): boolean;

export function getTrackFamily(id: string): TrackFamily | undefined;

export function isHiddenTrackPath(
  pageOrPath: string,
  hiddenIds?: ReadonlySet<string> | readonly string[],
): boolean;
