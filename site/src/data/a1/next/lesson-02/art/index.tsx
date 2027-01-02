import type { ReactNode } from 'react';
import { pictures as first } from '../../lesson-01/art';
import { Arrival, Introductions, Steps, Portrait, OldPhoto } from './Meetings';
import { Corner, Car, DinnerDoor, Kiosk, Conversation, Mystery, Traveller, Tickets, CinemaSign, Shelf } from './Town';
import { Glass, Iryna, Pair, Pot, Service, Tray } from './Drinks';
import { SleepyCat, Village, Screen, Moose, Forest, Dream, Cent, Llama, Milk, Salad, Space, Pineapple } from './Words';
import { Garden, Vase, Window, Boots, HiddenGlass, Gate, Jug, GardenPhoto, Jar } from './Home';
import { Showing, Drawing, Magnets } from './Drawing';

// Keep the same sizing and colour scope as the first set, even inside a button.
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

function tile(line: number, alt: string, scene: ReactNode) {
  return picture(
    [line],
    alt,
    <>
      <rect width="230" height="195" fill="var(--sky)" />
      <path d="M0 138Q110 116 230 142V195H0Z" fill="var(--wall)" />
      {scene}
    </>,
    '0 0 230 195',
  );
}

// Page supplies the two letterImage URLs and accessible reading text, as for kitchenNote.
const jar = (top?: string, bottom?: string) =>
  picture(
    [1159],
    'An open fridge. A wide label covers an orange-filled jar on the middle shelf. A carton stands in the door.',
    <Jar top={top} bottom={bottom} />,
  );

// Manuscript lines include repeat appearances. Keep the two drawing reveals separate.
export const pictures = {
  oppositeCorner: picture([3], 'Across the road a woman with a phone surveys columns, outdoor tables and a distant green cross.', <Corner />),
  neighbourInLift: picture([28], 'In the open lift a neighbour looks up at you in the midday light.', <Arrival />),
  frontDoor: picture([50], 'At the door Maksym turns an open palm towards the man in a yellow cap. Iryna smiles.', <Introductions />),
  gardenPhone: picture([76], 'Your phone shows a woman with a bun and a green blouse among the flowers.', <Portrait subject="garden" />),
  tomOnStairs: picture([84], 'An older neighbour on the stairs smiles at the visitor in the yellow cap beside you.', <Steps />),
  blackCup: picture([88], 'Iryna eyes a small green cup of steaming black liquid in your hand.', <Iryna item="black" />),
  irynasPhone: picture([129], 'On Iryna’s phone an older woman smiles just like her.', <Portrait subject="smile" />),
  yellowCar: picture([133], 'A yellow car pulls up beside you and a woman at the kerb.', <Car />),
  orangeGlass: tile(141, 'A glass of orange liquid with a slice of fruit on the rim.', <Glass fruit />),
  stripedMug: picture([195], 'Iryna peers into a big striped mug of warm brown liquid.', <Iryna item="mug" />),
  chemist: { ...first.chemist, lines: [203] },
  waiterInDoor: picture([208], 'A waiter stands in a doorway between tables set for dinner.', <DinnerDoor />),
  greenBottle: picture([247], 'Iryna holds up a clear bottle filled with something bright green.', <Iryna item="bottle" />),
  oldPhoto: picture([255], 'A photo slips from a bag. The man in it has a vast beard.', <OldPhoto />),
  woodenPuzzle: picture([260], 'Iryna looks at you over a wooden object with a handle, three holes and a wheel.', <Iryna item="wood" />),
  fishingPhoto: picture([281], 'A man in a plum shirt holds a fishing rod by the water.', <Portrait subject="fishing" />),
  paperCups: picture([288], 'Two identical lidded paper cups stand side by side.', <Pair />),
  offeredCup: picture([312, 345], 'Iryna holds a lidded paper cup out to you.', <Iryna item="paper" />),
  coffeePot: picture([355], 'Maksym looks down at your cup, pot in hand.', <Pot />),
  waiterServing: picture([396], 'A waiter lowers a cup and saucer onto your table.', <Service />),
  atKiosk: picture([403], 'Maksym faces a woman at a kiosk window.', <Kiosk customer />),
  kioskWindow: picture([418], 'A woman looks at you from a kiosk window. Cartons decorated with oranges stand behind glass.', <Kiosk />),
  cocoaPot: picture([428], 'You hold a pot of steaming brown liquid by two mugs. Iryna is still in her scarf.', <Pot cocoa />),
  fullMug: picture([431], 'Your hand sets a full striped mug in front of Iryna.', <Iryna item="full" />),
  onStreet: picture([443], 'A woman with a phone stops beside a man walking his dog at a street corner.', <Conversation />),
  underSheet: picture([485], 'A passer-by, a grand building and a grey sheet with one metal foot sticking out.', <Mystery />),
  suitcase: picture([496], 'A woman with a suitcase looks towards a green cross. Outdoor tables stand next door.', <Traveller />),
  sleepingCat: picture([615], 'A ginger animal with whiskers and pointed ears sleeps on a chair.', <SleepyCat />),
  village: picture([622], 'White houses and a church line a road. Fields stretch behind them.', <Village />),
  bigScreen: picture([626], 'People sit in rows facing a big screen, popcorn in hand.', <Screen />),
  poppy: { ...first.poppy, lines: [630] },
  moose: tile(661, 'A long-faced brown animal with broad, flat antlers and long legs.', <Moose />),
  forest: picture([662], 'A path winds among tall trees.', <Forest />),
  dream: picture([696], 'A sheep floats in a cloud above a sleeper.', <Dream />),
  cent: tile(701, 'A small copper coin stamped with a one.', <Cent />),
  llama: tile(706, 'A woolly animal with a long neck and curved ears.', <Llama />),
  milk: tile(723, 'A bottle and a glass of white liquid.', <Milk />),
  salad: tile(731, 'A bowl of green leaves, tomatoes and cucumber.', <Salad />),
  space: picture([736], 'A ringed planet and a crescent among stars.', <Space />),
  pineapple: tile(741, 'An oval golden fruit with a spiky crown of leaves.', <Pineapple />),
  ticketWindow: picture([756], 'A hand passes money through a small window to a seated clerk.', <Tickets />),
  cinemaSigns: picture([760], 'At dusk, КІНО glows over a doorway and КАСА above a little window inside.', <CinemaSign />),
  supermarket: picture([775], 'Cartons marked СІК stand above a shelf label reading ЦІНА and a number.', <Shelf />),
  kitchenGarden: { ...first.kitchenGarden, lines: [814] },
  togetherOutside: picture([846], 'Tom and Dad stand together in the garden.', <Garden />),
  catAndVase: picture([852], 'A ginger cat sits beside a vase holding a single red flower.', <Vase />),
  chairAndGarden: picture([859], 'Beside you a ginger cat sits on a kitchen chair. Dad is visible through the window.', <Window scene="chair" />),
  twoGlasses: picture([865], 'Iryna considers two glasses on a tray. The left drink is orange, the right one white.', <Tray />),
  sofaAndTree: picture([869], 'Tom sits beside you on the sofa. Through the window a cat perches in a tree.', <Window scene="sofa" />),
  emptyBench: picture([875], 'An empty bench by the garden gate. Two boots stick out from under a car behind the house.', <Boots />),
  mumOutside: picture([893], 'From the kitchen you see Mum among the flowers outside.', <Window scene="mum" />),
  behindBag: picture([900], 'Maksym nods towards the fridge. An orange drink is on your side of a bag on the table.', <HiddenGlass />),
  atGate: picture([908], 'A child swings on the gate. Maksym approaches with a bundle under his arm.', <Gate />),
  jug: picture([949], 'Tom holds an opaque jug by the fridge.', <Jug />),
  backOfPaper: picture([964], 'Crayons cover the table. A child shows Mum a sheet of paper, its back towards us. Mum leans in.', <Showing />),
  drawing: picture(
    [998],
    'A crayon street of little houses. A round man has whiskers, two tufts of hair and an enormous nose. A tiny cat sits on a distant roof.',
    <Drawing />,
  ),
  doorwayPhoto: picture(
    [1010],
    'A woman stands in a doorway. At the far end of the garden is a man in a yellow cap. A red speck shows in the grass.',
    <GardenPhoto />,
  ),
  jarLabel: { ...jar(), withHandwriting: jar },
  drawingOnFridge: picture(
    [1213],
    'Two magnets hold the drawing on a fridge. One line points to the man, the other to the small animal on a roof.',
    <Magnets />,
  ),
};
