import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Friends, Garden, Indoors, Tile } from './People';
import { commands, family, lines, read, words } from './sounds';
import list from './words-1.json';

const recordings = [
  ...Object.values(words), ...Object.values(lines), ...Object.values(commands),
  family.lines[2].line, read.lines[2].line,
];
const pictures = {
  'ма́ма　● ○': <span className="syllable-picture">ма́ма<br />● ○</span>,
  'Marta waving': <Friends />,
  'The customer and the bookseller': <Indoors shop />,
  'The blank name card': <Indoors solo />,
  'Mom from the family picture': <Tile subject="Mom" />,
  'Dad from the family picture': <Tile subject="Dad" />,
  'The person pointing nearby': <Tile subject="Here" />,
  'The person nodding': <Tile subject="Yes" />,
  'Dad by the tree in the distance': <Garden />,
  'The red poppy': <Tile subject="Poppy" />,
  'The cup of cocoa': <Tile subject="Cocoa" />,
  'Людське око.': <Tile subject="Eye" />,
  'The coffee cup on the café sign': '☕',
};

export function WordList() {
  return <MyWords list={list} recordings={recordings} pictures={pictures} />;
}
