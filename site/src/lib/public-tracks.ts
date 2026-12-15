import {
  ALL_TRACK_IDS as RAW_ALL_TRACK_IDS,
  HIDDEN_TRACK_IDS as RAW_HIDDEN_TRACK_IDS,
  HIDDEN_TRACK_SET as RAW_HIDDEN_TRACK_SET,
  PUBLIC_CORE_TRACK_IDS as RAW_PUBLIC_CORE_TRACK_IDS,
  PUBLIC_SEMINAR_TRACK_IDS as RAW_PUBLIC_SEMINAR_TRACK_IDS,
  PUBLIC_TRACK_IDS as RAW_PUBLIC_TRACK_IDS,
  PUBLIC_TRACK_SET as RAW_PUBLIC_TRACK_SET,
  TRACK_DEFINITIONS as RAW_TRACK_DEFINITIONS,
  buildHiddenTrackRedirects as rawBuildHiddenTrackRedirects,
  getHiddenTrackIds as rawGetHiddenTrackIds,
  getPublicTrackIdsByFamily as rawGetPublicTrackIdsByFamily,
  getTrackFamily as rawGetTrackFamily,
  isHiddenTrackPath as rawIsHiddenTrackPath,
  isPublicTrack as rawIsPublicTrack,
} from './public-tracks.mjs';

export type TrackFamily = 'core' | 'seminar';

export interface TrackDefinition {
  readonly id: string;
  readonly family: TrackFamily;
}

export const TRACK_DEFINITIONS: readonly TrackDefinition[] = RAW_TRACK_DEFINITIONS;
export const ALL_TRACK_IDS: readonly string[] = RAW_ALL_TRACK_IDS;
export const PUBLIC_TRACK_IDS: readonly string[] = RAW_PUBLIC_TRACK_IDS;
export const PUBLIC_TRACK_SET: ReadonlySet<string> = RAW_PUBLIC_TRACK_SET;
export const PUBLIC_CORE_TRACK_IDS: readonly string[] = RAW_PUBLIC_CORE_TRACK_IDS;
export const PUBLIC_SEMINAR_TRACK_IDS: readonly string[] = RAW_PUBLIC_SEMINAR_TRACK_IDS;
export const HIDDEN_TRACK_IDS: readonly string[] = RAW_HIDDEN_TRACK_IDS;
export const HIDDEN_TRACK_SET: ReadonlySet<string> = RAW_HIDDEN_TRACK_SET;

export function getPublicTrackIdsByFamily(
  family: TrackFamily,
  publicIds: readonly string[] = PUBLIC_TRACK_IDS,
): string[] {
  return rawGetPublicTrackIdsByFamily(family, publicIds);
}

export function getHiddenTrackIds(publicIds: readonly string[] = PUBLIC_TRACK_IDS): string[] {
  return rawGetHiddenTrackIds(publicIds);
}

export function isPublicTrack(
  id: string,
  publicIds: ReadonlySet<string> | readonly string[] = PUBLIC_TRACK_SET,
): boolean {
  return rawIsPublicTrack(id, publicIds);
}

export function getTrackFamily(id: string): TrackFamily | undefined {
  return rawGetTrackFamily(id);
}

export function isHiddenTrackPath(
  pageOrPath: string,
  hiddenIds: ReadonlySet<string> | readonly string[] = HIDDEN_TRACK_SET,
): boolean {
  return rawIsHiddenTrackPath(pageOrPath, hiddenIds);
}

export function buildHiddenTrackRedirects(
  docsRoot?: string,
  publicIds: readonly string[] = PUBLIC_TRACK_IDS,
): Record<string, string> {
  return rawBuildHiddenTrackRedirects(docsRoot, publicIds);
}
