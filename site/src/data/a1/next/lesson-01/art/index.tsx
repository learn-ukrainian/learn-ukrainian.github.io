import type { ReactNode } from 'react';
import { Figure } from './People';
import { Atom, Badge, Castle, Cat, Drinks, Eye, Here, Lock, Nod, Poppy, RoomCorner, Taxi, Whale } from './Tiles';
import { Door, Friend, Library, Pharmacy, Stairs, WaitingRoom } from './Meetings';
import { Hallway, Kitchen, Lift, Note, Saturday } from './Rooms';
import { Dinner, Gallery, RestaurantSign, Street } from './Street';
import './art.css';

function picture(lines: number[], alt: string, scene: ReactNode, viewBox = '0 0 350 218') {
  return {
    lines,
    alt,
    image: (
      <svg className="lesson-one-art" viewBox={viewBox} role="img" aria-label={alt} strokeLinejoin="round" strokeLinecap="round">
        {scene}
      </svg>
    ),
  };
}

function tile(lines: number[], alt: string, subject: ReactNode) {
  return picture(
    lines,
    alt,
    <>
      <path d="M-115 0H115V195H-115Z" fill="var(--sky)" />
      <path d="M-115 138Q-5 116 115 142V195H-115Z" fill="var(--wall)" />
      {subject}
    </>,
    '-115 0 230 195',
  );
}

// The page supplies the two letterImage URLs and its accessible reading text.
const kitchenNote = (message?: string, signature?: string) =>
  picture([960], 'A mug and a note lie side by side on the kitchen table.', <Note message={message} signature={signature} />);

// Lines point into the selected manuscript, including repeated uses.
export const pictures = {
  streetFar: picture([3], 'A tram passes a sunny Kyiv corner with a green cross and a striped kiosk. The signs are indistinct.', <Street />),
  cab: tile([31], 'A yellow car with a roof light and a chequered stripe.', <Taxi />),
  dinner: picture([32], 'Tables set with plates, cutlery, glasses and candles.', <Dinner />),
  gallery: picture([33], 'Framed paintings hang above a bench in a large hall.', <Gallery />),
  chemist: picture([34], 'A green cross hangs above a shop door.', <Street />, '0 77 143 111'),
  coffee: tile([35], 'Steam rises from a small cup on a saucer beside two brown beans.', <Drinks coffee />),
  friendAtCorner: picture([72], 'A friend in a yellow cap rounds a corner with a grin.', <Friend />),
  lift: picture([82, 355, 413], 'A woman cradles a large potted plant in a lift. A man with a shopping bag smiles at the plant.', <Lift />),
  pharmacistAtNoon: picture([135], 'At noon a pharmacist looks up at a visitor across the counter.', <Pharmacy />),
  grandmotherAtDoor: picture([141], 'An older woman in glasses opens the door.', <Door />),
  friendAtCafe: picture([147], 'A friend in a yellow cap waves from a café table.', <Friend cafe />),
  library: picture([155], 'At two in the afternoon a librarian looks up from an open book.', <Library />),
  childAtDoor: picture([158], 'A child of about eight waves from the open doorway.', <Door child />),
  waitingRoom: picture([161], 'Six people sit on chairs in a doctor’s waiting room late in the morning.', <WaitingRoom />),
  stairs: picture([166], 'A neighbour on the stairs smiles at you.', <Stairs />),
  nameBadge: tile([204], 'An empty name badge on a red lanyard.', <Badge />),
  maksymIntroducing: picture([305, 327], 'The man in the lift puts a hand to his chest.', <Lift solo="chest" />),
  pharmacyExit: picture([346], 'As you leave, the pharmacist looks up from behind the counter.', <Pharmacy leaving />),
  maksymAlone: picture([374], 'The man in the green shirt stands alone in the lift.', <Lift solo="stand" />),
  restaurantSign: picture([417], 'A sign reads РЕСТОРАН.', <RestaurantSign />, '0 0 350 160'),
  poppy: tile(
    [556, 563],
    'A red flower with four broad petals and a dark centre.',
    <g transform="translate(0 154)">
      <Poppy />
    </g>,
  ),
  eye: tile([557, 563], 'A green iris and dark pupil under an eyebrow.', <Eye />),
  atom: tile([563], 'Three small spheres orbit a central red sphere.', <Atom />),
  cocoa: tile([563], 'A large striped mug of steaming brown liquid.', <Drinks />),
  cat: tile([597], 'A ginger animal with whiskers, pointed ears and a curling tail.', <Cat />),
  whale: tile([598], 'A large sea mammal spouts water above the waves.', <Whale />),
  roomCorner: tile([599], 'An arrow points to where two walls and the floor meet.', <RoomCorner />),
  castle: tile([618, 649], 'A fortified building with three towers on a hill.', <Castle />),
  padlock: tile([619, 649], 'A metal loop fastened into a brass block with a keyhole.', <Lock />),
  mum: tile([663], 'A woman in a green shirt with her hair in a bun.', <Figure who="Mum" x={0} y={12} scale={1.44} />),
  dad: tile([663], 'A bearded man in a plum shirt.', <Figure who="Dad" x={0} y={12} scale={1.44} />),
  here: tile([663], 'A finger points at the floor beside a pair of shoes.', <Here />),
  nod: tile([663], 'A young woman dips her head in a nod.', <Nod />),
  kitchenGarden: picture(
    [685, 688, 741, 746],
    'A woman sits beside you at the kitchen table. Through the window a bearded man stands in the garden.',
    <Kitchen />,
  ),
  fallingPitch: picture(
    [696],
    'The line falls gently at the end.',
    <path d="M8 23Q51 10 92 22T155 26C182 26 186 45 222 45" stroke="currentColor" strokeWidth="5" fill="none" />,
    '0 0 230 54',
  ),
  risingPitch: picture(
    [697],
    'The line jumps up over the second word.',
    <path d="M8 23Q51 10 92 22T155 26C182 26 186 6 222 6" stroke="currentColor" strokeWidth="5" fill="none" />,
    '0 0 230 54',
  ),
  hallway: picture([720], 'Two bags of shopping stand in the hall. A young woman looks up from an open book through the kitchen doorway.', <Hallway />),
  saturdayKitchen: picture([806], 'Through the doorway a man in a dressing gown stands at the stove. A mug steams on the table.', <Saturday />),
  streetNear: picture([841], 'The same corner up close. The signs read АПТЕКА and КАВА.', <Street near />, '0 60 247 153.85'),
  kitchenNote: { ...kitchenNote(), withHandwriting: kitchenNote },
};
