import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Tile } from '../lesson-01/People';
import { Album, Cafe, Chair, Photo, Yard } from './Illustrations';
import { lines, talks, words } from './sounds';
import list from './words-2.json';

// Search the standalone recordings before borrowing a line from a conversation.
const recordings = [
  ...Object.values(words), ...Object.values(lines),
  ...Object.values(talks).flatMap(talk => talk.lines.map(turn => turn.line)),
];
const pictures = {
  'The ears behind the chair': <Chair />,
  'The cat peeking out': <Chair reveal />,
  'The glass on the counter': <Cafe two />,
  'The cup of cocoa': <Photo of="Cocoa" />,
  'The customer receiving the juice': <Cafe hand />,
  'The café worker smiling': <Photo of="Barista" />,
  'The second family photo': <Album second />,
  'The arrow pointing down': <Photo of="Here" />,
  'Dad by the gate in the distance': <Yard far="Dad" simple />,
  'The person nodding': <Tile subject="Yes" />,
  'The ginger cat': <Photo of="Cat" />,
  'The sign for no': <Photo of="No" />,
  'The empty space under the bench': <Yard far="Cat" />,
  'The glass of orange juice': <Photo of="Juice" />,
  'The hand pointing at the cat': <Photo of="Cat" point />,
  'The two family portraits': <Album second={false} />,
  'Mom nearby and Dad by the gate': <Yard near="Mom" far="Dad" simple />,
  'The juice crossed out beside the cocoa': <span className="drink-pair"><Photo of="Juice" crossed /><Photo of="Cocoa" /></span>,
  'The customer ordering juice': <Cafe />,
  'The café worker handing over the glass': <Cafe hand />,
  'The price tag beside the juice': <Photo of="Price" />,
  'The houses and gardens': <Photo of="Village" />,
  'The sunshine and green trees': <Photo of="Summer" />,
  'The film on the big screen': <Photo of="Cinema" />,
};

export function WordList() {
  return <MyWords list={list} recordings={recordings} pictures={pictures} />;
}
