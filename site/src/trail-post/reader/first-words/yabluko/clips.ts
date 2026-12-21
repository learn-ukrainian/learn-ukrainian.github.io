// Remove this directory to withdraw all Yabluko recordings and credits.
import here from './yabluko-here.mp3?url&no-inline';
import yes from './yabluko-yes.mp3?url&no-inline';
import type { Clip } from '../lesson';

export const yabluko: Clip[] = [
  {
    word: 'here', clip: here, track: 'Track 6',
    source: 'https://soundcloud.com/ukrainian-school-ucu/6-1',
    seconds: [23.000, 23.890],
  },
  {
    word: 'yes', clip: yes, track: 'Track 12',
    source: 'https://soundcloud.com/ukrainian-school-ucu/12-23-06',
    seconds: [22.087, 22.596],
  },
];
