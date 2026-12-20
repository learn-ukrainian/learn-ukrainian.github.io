// Remove this directory to withdraw all Yabluko recordings and credits.
import here from './yabluko-here.mp3?url&no-inline';
import yes from './yabluko-yes.mp3?url&no-inline';
import type { Clip } from '../lesson';

export const yabluko: Clip[] = [
  {
    word: 'here', clip: here, track: 'Introduction, track 6',
    source: 'https://soundcloud.com/ukrainian-school-ucu/6-1',
    speaker: 'Narrator', seconds: [23.000, 23.890],
  },
  {
    word: 'yes', clip: yes, track: 'Introduction, track 12',
    source: 'https://soundcloud.com/ukrainian-school-ucu/12-23-06',
    speaker: 'Nadiia in the dialogue', seconds: [22.087, 22.596],
  },
];
