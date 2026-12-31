import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Call, MapCard, Passing, Photo, Store } from './ClubArt';
import { c, card, meeting, single, store, tram, well } from './sounds';
import list from './words.json';

const recordings = [
  ...Object.values(c), ...Object.values(single).map(item => item.line),
  ...[tram, card, store, well, meeting].flatMap(scene => scene.lines.map(item => item.line)),
];
const shelf = <Store />;
const kyiv = <MapCard city="kyiv" />;
const odesa = <MapCard city="odesa" />;
const both = <MapCard city="both" />;
const call = <Call pair={['Marta','Roman']} tram />;
const name = <Call pair={['Marta','Roman']} card={c.roman.uk} />;
const pictures = {
  'The host greeting the new club member': call,
  'Roman showing his name card': name,
  'The passing tram during the club meeting': call,
  'The person receiving bread': <Passing />,
  'Roman replying to Marta’s thanks': name,
  'The club members waving goodbye': <Call pair={['Marta','Roman']} wave />,
  'The two friends meeting outside the shop': <Photo item="outside" />,
  'The two friends by the shop shelves': shelf,
  'The bread beside Oleh': shelf,
  'The juice on the far shelf': shelf,
  'The village photograph': <Photo item="village" />,
  'The pointer beside the school': <span className="pointed"><Photo item="village" /></span>,
  'Marta and Olena meeting for the first time': <Call pair={['Marta','Olena']} />,
  'Oleh in the photo album': <Photo item="friends" />,
  'Oleh pointing nearby': shelf,
  'Roman and Oleh together': <Photo item="friends" />,
  'The blue colour sample': <Photo item="blue" />,
  'The bread in the food photograph': <Photo item="food" />,
  'The bread on the shop shelf': shelf,
  'The far shelf': shelf,
  'The food and the magazine': <Photo item="cover" />,
  'The glowing embers in the fireplace': <Photo item="embers" />,
  'The layer of snow on the roof': <Photo item="layer" />,
  'The man by the school': <Photo item="him" />,
  'The map with a pin in Kyiv': kyiv,
  'The map with a pin in Odesa': odesa,
  'The map with both cities marked': both,
  'The open photo club magazine': <Photo item="magazine" />,
  'The open restaurant menu': <Photo item="menu" />,
  'The pin in Kyiv': kyiv,
  'The pin in Odesa': odesa,
  'The pin showing where someone lives': kyiv,
  'The plate of food': <Photo item="plate" />,
  'The school photograph': <Photo item="school" />,
  'The school with pupils by the entrance': <Photo item="school" />,
  'The shop with a display window': <Photo item="shop" />,
  'The speaker repeating a name': call,
  'The two city pins': both,
  'The village with houses and gardens': <Photo item="village" />,
  'The woman and man by the school': <Photo item="pair" />,
  'The woman by the school': <Photo item="her" />,
  'The woman handing back the lost bag': <Passing bag />,
  'The woman returning the lost bag': <Passing bag />,
  'Ukraine highlighted on the map of Europe': <MapCard city="europe" />,
};

export function WordList() {
  return <MyWords list={list} recordings={recordings} pictures={pictures} />;
}
