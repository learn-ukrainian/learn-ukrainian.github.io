import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Photo } from './Workshop';
import { c, samples, talks } from './sounds';
import list from './words.json';

const recordings = [
  ...Object.values(c),
  ...Object.values(samples).map((t) => t.line),
  ...Object.values(talks).flatMap((talk) => talk.lines.map((t) => t.line)),
];
const pictures = {
  'The visitor and the organiser at registration': <Photo scene="enter" />,
  'Marta pointing to herself': <Photo scene="self" />,
  'Roman raising his hand': <Photo scene="find" />,
  'The shop across the street': <Photo scene="shop" />,
  'The friend pointing across the street': <Photo scene="street" />,
  'The bread shelf': <Photo scene="bread" />,
  'The bread beside the speaker': <Photo scene="inside" />,
  'The two friends smiling': <Photo scene="outside" />,
  'The visitor waving to the organiser': <Photo scene="leave" />,
  'The two friends waving goodbye': <Photo scene="bye" />,
  'The arrow pointing to you in the group photo': <Photo scene="group" />,
  'The loaf of bread': <Photo scene="bread" />,
  'The carton of juice': <Photo scene="juice" />,
  'The sunny street': <Photo scene="daylight" />,
  'The person pointing to themselves': <Photo scene="self" />,
  'The friend in the checked shirt': <Photo scene="friend" />,
  'The shop sign across the street': <Photo scene="shop" />,
  'The two friends with their cameras': <Photo scene="duo" />,
  'The bread and juice together': <Photo scene="lunch" />,
  'The loaf and carton on the table': <Photo scene="lunch" />,
  'The clear salt shaker': <Photo scene="salt" />,
  'The speaker with a sound wave': <Photo scene="speaker" />,
  'The card with the printed letter Б': <b lang="uk">Б</b>,
  'The card with хліб': <b lang="uk">хліб</b>,
  'The letter card and the speaker': <span lang="uk">Б 🔊</span>,
  'The photo of Marta’s friend': <Photo scene="female" />,
  'The two photos of food and drink': <Photo scene="foodChoice" />,
  'The friends meeting outside the workshop': <Photo scene="outside" />,
};

export function WordList() {
  return <MyWords list={list} recordings={recordings} pictures={pictures} />;
}
