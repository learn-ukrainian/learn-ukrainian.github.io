import { getPageClipPlayer, type ClipPlaybackState } from '../lib/audio/clip-playback';

/** Plays one recording through the page's shared player, so only one voice speaks at a time. */
export function playSound(url: string | undefined, onChange: (state: ClipPlaybackState) => void = () => {}): number | null {
  if (!url) return null;
  const result = getPageClipPlayer().play({ url }, { onStateChange: onChange });
  if (!result.ok) onChange('error');
  return result.ok ? result.token : null;
}
