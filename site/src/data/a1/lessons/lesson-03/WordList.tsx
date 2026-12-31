import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Indoors } from '../lesson-01/People';
import { Crowd, Meeting, Mystery, Photo, PortraitCard, Snapshot, Tile } from './Park';
import { l, scenes, vocabulary } from './sounds';
import list from './words-3.json';

const recordings = [
  ...vocabulary, ...Object.values(l),
  scenes.arrival.lines[1].line, scenes.square.lines[0].line, scenes.square.lines[3].line,
];
const pictures = {
  'The arrow pointing to the man in the park': <Photo />,
  'The cat peeking out from under the bench': <Photo closeUp />,
  'The friends on the phone at the park entrance': <Meeting phone />,
  'The blank name card': <Indoors solo />,
  'The friends looking for each other in the square': <Crowd />,
  'The camera and the cat on the chair': <Snapshot stage={1} />,
  'The person with a question mark': <Mystery kind="who" />,
  'The empty bench with a question mark': <Mystery kind="where" />,
  'Marta speaking to her friend': <Meeting direct="here" />,
  'The man in the blue shirt': <PortraitCard who="Roman" />,
  'The woman in the green jacket': <PortraitCard who="Marta" />,
  'The park with paths, trees and benches': <Tile item="park" />,
  'The piece of cheese on a plate': <Tile item="cheese" />,
  'The glass of water': <Tile item="water" />,
  'The bowl of soup': <Tile item="soup" />,
  'The stage with a curtain': <Tile item="theatre" />,
  'The train at the metro station': <Tile item="metro" />,
  'The restaurant with tables and a waiter': <Tile item="restaurant" />,
};

export function WordList() {
  return <MyWords list={list} recordings={recordings} pictures={pictures} />;
}
