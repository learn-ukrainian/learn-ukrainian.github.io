import type { ReactNode } from 'react';
import { Figure, type Person } from '../lesson-01/People';
import { w } from './sounds';

const milk = '#fff3d4', red = '#b93827', ink = '#482921', gold = '#ffbd42', green = '#136453', skin = '#f6bc89';
const sky = 'var(--art-sky)', wall = 'var(--art-wall)';
const wood = '#c4763d';
const faces = { marta: 'Marta', roman: 'Friend', oleh: 'Oleh', hanna: 'Mom', andrii: 'Visitor',
  olena: 'Bookseller', yulia: 'Daughter', yeva: 'Pharmacist' } as const satisfies Record<string, Person>;
export type Name = keyof typeof faces;

function PersonAt({ name, x, y, size = 1, flip, pose, tag }: {
  name: Name; x: number; y: number; size?: number; flip?: boolean; pose?: 'point' | 'wave' | 'across'; tag?: boolean;
}) {
  return <g transform={`translate(${x} ${y}) scale(${size})`} stroke="none">
    <g transform={flip ? 'scale(-1 1)' : undefined}><Figure person={faces[name]} pose={pose} /></g>
    {tag && <g>
      <rect x="-32" y="80" rx="3" width="64" height="23" fill={milk} stroke={ink} />
      <text x="0" y="97" fontSize="16" fontWeight="bold" textAnchor="middle" fill={ink}>{w[name].uk}</text>
    </g>}
  </g>;
}

function Frame({ children, alt, square }: { children: ReactNode; alt: string; square?: boolean }) {
  return <svg className={square ? 'picture tile' : 'picture'} viewBox={square ? '0 0 120 104' : '0 0 320 158'}
    role="img" aria-label={alt} fill="none" stroke={ink} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
    {children}
  </svg>;
}

const objects = {
  soup: <g>
    <ellipse cy="28" rx="49" ry="9" stroke="none" fill="#613626" opacity=".22" />
    <path d="M-50 -9Q-41 32 0 32T50 -9" fill={milk} />
    <path d="M-43 9 Q0 32 43 9" stroke={green} strokeWidth="6" />
    <ellipse cy="-9" rx="50" ry="20" fill="#fffdf3" />
    <ellipse cy="-7" rx="45" ry="16" fill="#ba1632" />
    <path d="M-31 -3l8 -3m39 5l9 -3m-12 -12l9 1M-24 -14l6 1" stroke="#fe8353" strokeWidth="5" />
    <path d="M-16 -5Q-16 -14 -7 -12Q-2 -20 6 -13Q19 -12 12 -5Q2 2 -16 -5" fill="#fffbed" stroke="none" />
    <path d="M-7 -8l6 2 7 -5m-6 4v-6" stroke={green} />
  </g>,
  bread: <g>
    <path d="M-47 8C-46 -41 42 -48 47 7C48 34 -49 39 -47 8Z" fill="#dc8139" />
    <path d="M-32 -9Q-30 2 -18 6M-14 -20Q-11 -5 1 -2M6 -23Q9 -9 21 -5M26 -16Q30 -6 36 -4" stroke="#ffe0a2" strokeWidth="6" />
    <path d="M-39 14Q-14 32 39 13" stroke="#984b22" strokeWidth="5" />
  </g>,
  jug: <g>
    <path d="M22 -24C53 -33 46 12 28 17" stroke={ink} strokeWidth="10" />
    <path d="M22 -24C53 -33 46 12 28 17" stroke="#90d5d9" strokeWidth="5" />
    <path d="M-37 -36H23Q17 -16 29 8Q39 39 0 39T-29 8Q-15 -19 -37 -36Z" fill="#cfedef" />
    <path d="M-20 -9H18Q38 32 4 34Q-35 36 -20 -9Z" fill="#f6971c" stroke="none" />
    <path d="M-15 -5Q-28 25 -11 29" stroke="white" strokeWidth="4" />
    <ellipse cy="-36" cx="-7" rx="30" ry="5" fill="#86c8c6" />
  </g>,
  juice: <Glass full />,
  jam: <g>
    <path d="M1 -10L31 -41" stroke={ink} strokeWidth="8" /><path d="M1 -10L31 -41" stroke="#bacbca" strokeWidth="4" />
    <rect x="-30" y="-25" width="60" height="63" rx="11" fill="#bb2842" />
    <ellipse cy="-25" rx="29" ry="8" fill="#841535" stroke="#ffedc7" strokeWidth="4" />
    <rect x="-30" y="-9" width="60" height="34" fill={milk} />
    <path d="M-13 6Q-10 -1 0 3Q13 -2 14 6Q14 13 0 21Q-13 14 -13 6Z" fill="#d63436" />
    <path d="M-8 0L0 5L8 0M0 5V-5" stroke={green} strokeWidth="4" />
  </g>,
  bell: <g>
    <circle cy="-33" r="10" fill={gold} /><circle cy="31" r="12" fill="#9b5521" />
    <path d="M-41 26Q-26 13 -25 -6C-24 -39 24 -39 25 -6Q26 13 41 26Z" fill={gold} />
    <path d="M-30 13H30M-18 -14H19" stroke="#9e5323" strokeWidth="4" />
    <path d="M-14 -6L-16 5" stroke={milk} strokeWidth="5" />
    <rect x="-43" y="22" width="86" height="10" rx="5" fill="#dc8627" />
  </g>,
  ball: <g>
    <circle r="39" fill="#f64d32" />
    <path d="M-23 -31Q-22 -8 30 24M-35 -16Q-12 5 17 35" stroke={milk} strokeWidth="9" />
    <path d="M-38 8Q3 -20 37 -9M-34 19Q7 -9 36 4" stroke="#235e9f" strokeWidth="9" />
    <ellipse cx="9" cy="-26" rx="11" ry="5" fill={milk} stroke="none" />
  </g>,
  button: <g>
    <circle r="40" fill="#ef982d" /><circle r="32" fill={gold} />
    {[-10, 10].flatMap(x => [-10, 10].map(y => <circle key={x + '/' + y} cx={x} cy={y} r="5" fill={ink} />))}
  </g>,
  phone: <g transform="rotate(10)">
    <rect x="-25" y="-46" width="50" height="92" rx="8" fill="#18374e" />
    <rect x="-20" y="-37" width="40" height="70" rx="2" fill="#7bcad1" stroke="none" />
    <path d="M-18 -4L10 -33M-17 8L17 -26" stroke="white" opacity=".65" strokeWidth="5" />
    <path d="M-6 -41H6" stroke="#8eb7bc" /><circle cy="40" r="3" fill={milk} stroke="none" />
  </g>,
  photo: <g transform="rotate(-9)">
    <rect x="-47" y="-35" width="94" height="76" rx="2" fill="#fffdf3" />
    <path d="M-40 -28H40V26H-40Z" fill="#7bcad1" stroke="none" />
    <circle cx="21" cy="-14" r="10" fill={gold} stroke="none" />
    <path d="M-40 5L-17 -12L13 14L28 1L40 11V26H-40Z" fill={green} stroke="none" />
    <path d="M-40 16Q-19 2 40 22V26H-40Z" fill="#9eac4d" stroke="none" />
  </g>,
  cat: <g fill="#e88a39">
    <path d="M18 29Q56 38 43 -7" stroke={ink} strokeWidth="14" /><path d="M18 29Q56 38 43 -7" stroke="#e88a39" strokeWidth="9" />
    <ellipse cy="15" rx="24" ry="27" /><ellipse cy="22" rx="11" ry="17" fill={milk} stroke="none" />
    <path d="M-30 -8L-26 -43L-10 -29Q0 -32 10 -29L26 -43L30 -8C30 19 -30 19 -30 -8Z" />
    <path d="M-27 0L-41 -5M-26 4L-41 7M27 0L41 -5M26 4L41 7M-8 -29L-5 -20M7 -29L4 -20" />
    <circle cx="-11" cy="-9" r="3" fill={ink} /><circle cx="11" cy="-9" r="3" fill={ink} />
    <path d="M-4 -1H4L0 3Z" fill="#962636" />
  </g>,
  cafe: <Cafe />,
  school: <School />,
  porch: <Porch />,
};
type Item = keyof typeof objects;

function Glass({ full = false }: { full?: boolean }) {
  return <g>
    <path d="M-26 -37H26L20 36Q0 41 -20 36Z" fill="#d8f6f7" />
    <path d={full ? 'M-21 -23H21L16 32H-16Z' : 'M-17 26H17L16 32H-16Z'} fill="#f28c17" stroke="none" />
    <path d="M-14 -27L-10 21" stroke="white" strokeWidth="5" />
    <ellipse cy="-37" rx="26" ry="5" fill="#97d1ce" />
  </g>;
}

function Cafe() {
  return <g>
    <path d="M-48 34V-32H48V34Z" fill={wall} />
    <path d="M-42 26V-12H13V26ZM22 34V-12H41V34Z" fill={green} />
    {[-40,-20,0,20,40].map((x,i) => <path key={x} transform={`translate(${x} 0)`}
      d="M-9 -37H9L10 -15Q0 -3 -10 -15Z" fill={i%2 ? milk : red} />)}
    {[-32,8].map(x => <g key={x} transform={`translate(${x} 0)`}>
      <path d="M0 17V40M-9 40H9" strokeWidth="4" /><rect x="-16" y="13" width="32" height="6" rx="3" fill={wood} />
      <path d="M-7 3H5V12H-6Z" stroke="none" fill="white" /><circle cx="6" cy="7" r="3" stroke="white" />
    </g>)}
  </g>;
}
function School() {
  return <g>
    <path d="M-50 37V-20H50V37Z" fill="#ecaa51" />
    <path d="M-56 -19L-29 -32H29L56 -19Z" fill={red} />
    {[-39,-22,22,39].flatMap(x => [-12,11].map(y => <rect key={x + '/' + y} x={x-5} y={y} width="10" height="15" fill={milk} />))}
    <path d="M-14 37V-28L0 -41L14 -28V37Z" fill={milk} />
    <circle cy="-17" r="9" fill="white" /><path d="M0 -23V-17L5 -14" />
    <path d="M-9 37V11H9V37Z" fill={green} />
  </g>;
}
function Porch() {
  return <g>
    <path d="M-54 25V-23H54V25Z" fill={wall} />
    <path d="M-57 -22L0 -48L57 -22Z" fill={red} />
    <path d="M-48 -11H-33V11H-48ZM33 -11H48V11H33Z" fill={sky} />
    <path d="M-12 17V-13H12V17Z" fill={green} />
    <path d="M-25 16V-21M25 16V-21" stroke={wood} strokeWidth="6" />
    <path d="M-34 -21L0 -34L34 -21Z" fill={gold} />
    <path d="M-30 16H30V24H36V32H42V41H-42V32H-36V24H-30ZM-30 24H30M-36 32H36" fill="#ffc352" />
  </g>;
}

function ObjectAt({ item, x, y, scale = 1, angle = 0 }: { item: Item; x: number; y: number; scale?: number; angle?: number }) {
  return <g transform={`translate(${x} ${y}) rotate(${angle}) scale(${scale})`}>{objects[item]}</g>;
}

export function Tile({ item }: { item: Item | Name }) {
  return <Frame square alt={item}>
    <rect width="120" height="104" fill={wall} stroke="none" />
    {item in faces ? <PersonAt name={item as Name} x={60} y={1} size={1.16} /> : <ObjectAt item={item as Item} x={60} y={52} />}
  </Frame>;
}

function Table({ y = 104 }: { y?: number }) {
  return <g transform={`translate(0 ${y})`}>
    <path d="M-12 0H332V160H-12Z" fill={wood} />
    <path d="M0 40H320" stroke={milk} strokeWidth="14" />
    {Array.from({ length: 16 }, (_,i) => <path key={i} transform={`translate(${i*20+10} 40)`} d="M-9 0L0 -5L9 0L0 5Z" fill={red} stroke="none" />)}
  </g>;
}
function Room() {
  return <>
    <path d="M0 0H320V158H0Z" fill={wall} stroke="none" />
    <path d="M93 97V24Q161 -8 227 24V97ZM157 9V97M93 37H227" fill={sky} stroke="#8a492c" strokeWidth="5" />
    <path d="M5 8H77M243 8H315" stroke={red} strokeWidth="7" strokeDasharray="9 5" />
  </>;
}

export function Lunch() {
  return <Frame alt="Marta and Roman face you across the café table.">
    <Room /><PersonAt name="marta" x={79} y={3} /><PersonAt name="roman" x={237} y={3} flip />
    <Table y={100} /><ObjectAt item="soup" x={107} y={119} scale={.72} />
    <ObjectAt item="bread" x={182} y={115} scale={.62} /><ObjectAt item="jug" x={275} y={101} scale={.8} />
    <ObjectAt item="juice" x={32} y={102} scale={.6} /><ObjectAt item="juice" x={221} y={117} scale={.5} />
  </Frame>;
}
export function Menu() {
  return <Frame alt="Marta points at the soup, then the round loaf on a picture menu.">
    <Room /><PersonAt name="marta" x={43} y={10} pose="across" />
    <path d="M110 33Q160 13 212 32Q262 13 314 33V141Q264 124 212 141Q161 124 110 141Z" fill={milk} />
    <path d="M212 33V140" stroke={wood} />
    <ObjectAt item="soup" x={161} y={86} scale={.86} /><ObjectAt item="bread" x={261} y={86} scale={.86} />
    <path d="M185 54Q214 36 239 54L228 54M239 54L235 43" stroke={green} strokeWidth="4" />
    <path d="M117 103L141 102" stroke={skin} strokeWidth="8" />
  </Frame>;
}

type Pour = 'offer' | 'pour' | 'decline' | 'request' | 'youOffer' | 'accept' | 'refuse' | 'ask';
export function Juice({ scene }: { scene: Pour }) {
  const receive = scene === 'accept' || scene === 'refuse' || scene === 'ask';
  const covered = scene === 'decline' || scene === 'refuse';
  const pouring = scene === 'pour';
  return <Frame alt={{
    offer: 'Roman holds a jug above Marta’s almost empty glass.', pour: 'Roman pours juice as Marta takes the glass.',
    decline: 'Marta smiles and covers her glass.', request: 'Marta points to the jug beside her empty glass.',
    youOffer: 'You hold the jug. Roman has an empty glass.', accept: 'Marta offers juice. You hold out your glass.',
    refuse: 'Marta offers juice. You cover your glass.', ask: 'Roman holds a jug. Your glass is empty.',
  }[scene]}>
    <Room />
    {!receive && <PersonAt name={scene === 'youOffer' ? 'roman' : 'marta'} x={56} y={5} pose={scene === 'request' ? 'across' : undefined} />}
    {scene !== 'youOffer' && <PersonAt name={receive && scene !== 'ask' ? 'marta' : 'roman'} x={265} y={4} flip />}
    <Table y={110} />
    <g transform={`translate(125 102) scale(.8)`}><Glass full={covered || pouring} /></g>
    <path d={scene === 'youOffer' ? 'M252 165L210 88' : 'M240 98L211 77'} stroke={scene === 'youOffer' ? green : receive && scene !== 'ask' ? red : '#245d94'} strokeWidth="19" />
    {scene === 'request' && <path d="M92 101L107 74L132 60" stroke={skin} strokeWidth="9" />}
    {pouring && <path d="M146 54Q121 60 124 92" stroke="#f99b12" strokeWidth="7" />}
    <ObjectAt item="jug" x={180} y={63} scale={.85} angle={pouring ? -38 : -12} />
    <circle cx="211" cy="77" r="9" fill={skin} />
    {(receive || pouring || covered) && <g>
      <path d={receive ? 'M48 162L88 124' : 'M76 98L88 120'} stroke={receive ? green : red} strokeWidth="20" />
      <path d={covered ? 'M88 119L99 72L131 64' : 'M88 121L106 109L125 113'} stroke={skin} strokeWidth="15" />
      {covered && <path d="M107 67L149 65M114 60L144 58" stroke={skin} strokeWidth="6" />}
    </g>}
  </Frame>;
}

export function Location({ scene }: { scene: 'find' | 'terrace' | 'seat' | 'search' | 'found' }) {
  const seat = scene === 'seat';
  const searching = scene === 'search' || scene === 'found';
  return <Frame alt={{
    find: 'Roman looks around. The phone is beside Marta. The paper photo is on a distant table.',
    terrace: 'Marta points at the terrace in Roman’s photo and outside the window.',
    seat: 'From your seat, a photo and soup are close. A phone is on a far table. A school is outside.',
    search: 'You look among the things on your table while Roman looks across the room.',
    found: 'Roman points towards the phone on the other table.',
  }[scene]}>
    <Room />
    {scene === 'terrace' ? <>
      <ObjectAt item="cafe" x={162} y={57} scale={.85} />
      <PersonAt name="marta" x={48} y={17} pose="across" size={.86} />
      <PersonAt name="roman" x={278} y={3} flip />
      <rect x="142" y="88" width="93" height="65" rx="8" fill="#24384b" />
      <rect x="149" y="93" width="77" height="55" rx="3" fill={sky} />
      <ObjectAt item="cafe" x={187} y={121} scale={.62} />
      <circle cx="233" cy="147" r="10" fill={skin} />
    </> : <>
      {seat && <ObjectAt item="school" x={161} y={52} scale={.81} />}
      <path d="M206 78H320V128H213Z" fill={wood} /><path d="M206 90H320" stroke={gold} strokeWidth="5" />
      {scene !== 'search' && <ObjectAt item={scene === 'find' ? 'photo' : 'phone'} x={262} y={64} scale={.52} angle={scene === 'find' ? 0 : 55} />}
      {!seat && <PersonAt name="roman" x={searching ? 99 : 143} y={8} pose={searching ? 'across' : undefined} size={.85} />}
      {scene === 'find' && <><PersonAt name="marta" x={44} y={8} size={.92} /><path d="M173 33l8 -6M177 43h10" stroke={red} strokeWidth="4" /></>}
      <Table y={109} />
      <ObjectAt item={scene === 'find' ? 'phone' : 'photo'} x={82} y={123} angle={scene === 'find' ? 50 : 2} scale={.79} />
      {seat && <ObjectAt item="soup" x={208} y={121} scale={.94} />}
      {searching && <>
        <ObjectAt item="bread" x={173} y={121} scale={.78} />
        <path d="M300 167L266 133L237 126M266 134L244 145" stroke={skin} strokeWidth="13" />
      </>}
    </>}
  </Frame>;
}

function Arrow({ x, y }: { x: number; y: number }) {
  return <g transform={`translate(${x} ${y})`}>
    <path d="M0 0L-26 -21V-10H-66V10H-26V21Z" fill={red} stroke="white" strokeWidth="3" />
  </g>;
}
function Sleeve({ x, y, scale = 1 }: { x: number; y: number; scale?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale}) rotate(-18)`}>
    <rect x="-12" y="-75" width="46" height="47" rx="20" fill={skin} />
    <rect x="-42" y="-44" width="84" height="144" rx="9" fill="#255585" />
    <path d="M-39 42H39M-39 -37H39" stroke="#92c4ca" strokeDasharray="4 7" />
    <ObjectAt item="button" x={0} y={0} scale={.67} />
  </g>;
}
export function Jam() {
  return <Frame alt="An open jar of jam and a spoon beside a slice of bread.">
    <Table y={74} />
    <path d="M151 127L158 89Q146 75 162 65Q185 50 231 63Q254 71 242 91L248 127Z" fill="#ffe5a7" stroke="#9e5429" strokeWidth="8" />
    <path d="M169 97Q158 77 191 80Q224 69 230 92Q235 115 207 107Q166 117 169 97Z" fill="#bd2641" stroke="none" />
    <ObjectAt item="jam" x={102} y={80} scale={1.6} />
  </Frame>;
}

const descriptions = {
  sleeve: 'A coat sleeve and a close-up of its four-hole button.',
  meal: 'Bread, jam and borshch on the table.', porch: 'A cat plays with a ball on the porch.',
  yeva: 'A woman wearing a name card.', group: 'Three friends with name cards, two in front and one behind.',
  buildings: 'A school close by and a café farther down the street.', buttonDetail: 'An arrow points to a detail on a sleeve.',
  ballDetail: 'An arrow points to the object beside the cat.', collage: 'Food with two other objects tucked in.',
  step: 'A ball on the porch and the photographer’s sleeve in the foreground.', silhouette: 'A photograph of a man in shadow.',
  covered: 'Roman shows part of a photograph of a red dish.', card: 'The empty field beside Roman’s name.',
  people: 'Two people in a photograph.', street: 'Unlabelled buildings on a street.',
  meet: 'Marta leans in to hear Oleh over the noise in the café.', framed: 'A framed print.',
  greet: 'Two adults greet each other outside a shop by day.', leave: 'A customer waves goodbye as he leaves the shop.',
};
export type Snapshot = keyof typeof descriptions;

export function Photo({ scene }: { scene: Snapshot }) {
  function contents() {
    switch (scene) {
      case 'sleeve': return <><Sleeve x={81} y={85} /><path d="M111 67L165 36M114 95L168 121" strokeDasharray="5 6" />
        <ObjectAt item="button" x={213} y={79} scale={1.58} /></>;
      case 'meal': case 'collage': return <>
        <Table y={57} /><ObjectAt item="bread" x={66} y={79} scale={1.08} />
        <ObjectAt item="jam" x={249} y={65} scale={1.24} /><ObjectAt item="soup" x={156} y={107} scale={1.3} />
        {scene === 'collage' && <><ObjectAt item="ball" x={52} y={130} scale={.61} /><ObjectAt item="button" x={263} y={128} scale={.5} /></>}
      </>;
      case 'porch': case 'step': return <>
        <ObjectAt item="porch" x={158} y={80} scale={1.68} />
        {scene === 'porch' ? <ObjectAt item="cat" x={119} y={106} scale={1.05} /> : <Sleeve x={52} y={130} scale={.94} />}
        <ObjectAt item="ball" x={185} y={120} scale={.64} />
      </>;
      case 'yeva': return <><PersonAt name="yeva" x={162} y={-3} size={1.44} tag /><Sleeve x={239} y={140} scale={.5} /></>;
      case 'group': return <><PersonAt name="andrii" x={161} y={0} size={.93} tag />
        <PersonAt name="oleh" x={73} y={36} size={1.12} tag /><PersonAt name="yulia" x={245} y={36} size={1.12} tag /></>;
      case 'people': return <><PersonAt name="andrii" x={223} y={5} size={.83} /><PersonAt name="yulia" x={100} y={18} size={1.31} /></>;
      case 'buildings': case 'street': return <>
        <path d="M0 125L320 69V158H0Z" fill="var(--art-ground)" stroke="none" />
        <ObjectAt item={scene === 'street' ? 'school' : 'cafe'} x={251} y={55} scale={1.02} />
        <ObjectAt item={scene === 'street' ? 'cafe' : 'school'} x={94} y={83} scale={1.62} />
        {scene === 'street' && <ObjectAt item="porch" x={219} y={118} scale={.86} />}
      </>;
      case 'buttonDetail': return <><Sleeve x={183} y={89} scale={1.44} /><Arrow x={130} y={86} /></>;
      case 'ballDetail': return <><ObjectAt item="cat" x={87} y={79} scale={1.47} /><ObjectAt item="ball" x={223} y={102} scale={1.14} /><Arrow x={184} y={98} /></>;
      case 'silhouette': return <path fill="#263741" d="M68 158Q70 115 137 101L137 86C93 10 204 -24 193 58Q191 76 181 87V101Q243 116 249 158Z" />;
      case 'covered': return <>
        <Room /><PersonAt name="roman" x={69} y={7} size={1.24} pose="across" />
        <g transform="translate(121 12) rotate(4 96 65)">
          <rect width="189" height="132" rx="4" fill="white" />
          <rect x="8" y="8" width="173" height="106" fill={wood} />
          <ObjectAt item="soup" x={94} y={62} scale={1.63} />
          <path d="M1 1H80L51 131H1ZM54 98L188 48V131H50Z" fill={milk} />
          <path d="M-5 103Q24 93 22 107T-5 120" fill={skin} />
        </g>
      </>;
      case 'framed': return <><rect x="46" y="8" width="228" height="142" rx="7" strokeWidth="8" fill={wall} stroke={wood} />
        <ObjectAt item="photo" x={159} y={74} scale={1.51} angle={9} /></>;
      case 'card': return <>
        <PersonAt name="marta" x={40} y={6} size={.86} pose="across" />
        <rect x="98" y="12" width="214" height="134" rx="9" fill={milk} />
        <path d="M114 66H199M114 120H199" /><Arrow x={184} y={44} />
        <text x="207" y="63" stroke="none" fill={ink} fontSize="25">{w.roman.uk}</text>
        <ObjectAt item="photo" x={246} y={105} scale={.48} />
      </>;
      case 'meet': return <><Room /><PersonAt name="marta" x={94} y={5} /><PersonAt name="oleh" x={213} y={2} flip pose="wave" />
        <path d="M143 39L133 44L148 52L136 60M164 39L154 44L169 52L157 60" stroke={red} strokeWidth="4" />
        <Table y={110} />{[73,158,243].map(x => <rect key={x} x={x-31} y="118" width="63" height="24" rx="3" fill={milk} />)}</>;
      case 'greet': case 'leave': return <>
        <circle cx="48" cy="33" r="22" fill={gold} stroke="none" />
        <path d="M80 0H320V145H80Z" fill={wall} /><path d="M126 145V31H222V145Z" fill={green} />
        {Array.from({ length: 8 },(_,i) => <rect key={i} x={80+i*30} width="30" height="27" rx="4" fill={i%2 ? red : milk} />)}
        <path d="M0 142H320V158H0Z" fill={wood} />
        <PersonAt name="olena" x={209} y={32} size={.5} flip pose={scene === 'greet' ? 'wave' : undefined} />
        <PersonAt name="andrii" x={scene === 'greet' ? 127 : 74} y={31} size={.54} flip={scene === 'leave'} pose="wave" />
        {scene === 'leave' && <><path d="M90 105H118V139H90ZM98 105V98Q105 90 111 98V105" fill={gold} />
          <path d="M42 107H10L21 96M10 107L21 118" stroke={green} strokeWidth="6" /></>}
      </>;
    }
  }
  return <Frame alt={descriptions[scene]}>{contents()}</Frame>;
}

function Bedroom({ name }: { name: 'marta' | 'roman' }) {
  return <g>
    <rect width="160" height="158" fill="#314266" />
    <rect x="6" y="7" width="53" height="61" fill="#132449" stroke="#d1a569" strokeWidth="4" />
    <path d="M30 17A14 14 0 1 0 45 34Q25 37 30 17" fill="#ffdd7d" stroke="none" />
    <path d="M8 49H57M34 42V67" stroke="#d1a569" />
    <rect x="48" y="53" width="104" height="97" rx="18" fill={wood} />
    <rect x="55" y="62" width="90" height="66" rx="14" fill={milk} />
    <PersonAt name={name} x={99} y={31} pose="wave" size={.86} flip />
    <path d="M43 121Q89 104 160 123V158H43Z" fill="#267771" /><path d="M46 134Q89 117 157 136" stroke={gold} strokeWidth="5" strokeDasharray="7 7" />
    <circle cx="26" cy="96" r="29" fill="#ffca54" opacity=".27" stroke="none" />
    <path d="M25 121V96M13 122H37" stroke={gold} strokeWidth="5" /><path d="M6 105L14 76H36L44 105Z" fill="#ffdc72" />
    <rect x="4" y="126" width="38" height="32" fill={wood} />
  </g>;
}

export function Night({ last = false }: { last?: boolean }) {
  return <Frame alt={last ? 'Marta on your phone, next to an open notebook with a blank last line.' : 'Marta and Roman end their video call by their bedside lamps.'}>
    {last ? <>
      <Table y={0} /><rect x="21" y="3" width="105" height="152" rx="11" fill="#1e2935" />
      <svg x="26" y="18" width="95" height="114" viewBox="0 0 160 158" preserveAspectRatio="none"><Bedroom name="marta" /></svg><circle cx="74" cy="143" r="6" fill={red} />
      <path d="M139 27Q181 15 224 31Q265 15 309 27V140Q265 127 224 143Q181 127 139 140Z" fill="#fffdf3" />
      <path d="M224 31V143" stroke={wood} />
      {Array.from({ length: 6 },(_,i) => <path key={i} transform={`translate(0 ${44+i*15})`} d="M147 0H216M231 0H301" stroke="#8abbdc" strokeWidth="1.5" />)}
      <path d="M232 119H301" stroke={red} /><path d="M241 110L291 44" stroke={gold} strokeWidth="8" />
    </> : <>
      <Bedroom name="marta" /><g transform="translate(320 0) scale(-1 1)"><Bedroom name="roman" /></g>
      <path d="M160 0V158" stroke={milk} strokeWidth="4" /><rect x="133" y="124" rx="13" width="54" height="25" fill={red} />
      <path d="M149 138Q160 129 171 138" stroke="white" strokeWidth="6" />
    </>}
  </Frame>;
}
