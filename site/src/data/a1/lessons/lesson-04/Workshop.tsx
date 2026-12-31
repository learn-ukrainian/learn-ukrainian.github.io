import type { ComponentProps, ReactNode } from 'react';
import { Figure, type Person } from '../lesson-01/People';

const cast = {
  Marta: 'Marta',
  Oleh: 'Oleh',
  Roman: 'Friend',
  Andrii: 'Son',
  Olena: 'Mom',
  Participant: 'Daughter',
  Danylo: 'Visitor',
  You: 'Bookseller',
} satisfies Record<string, Person>;
export type Visitor = keyof typeof cast;
type Pose = ComponentProps<typeof Figure>['pose'];

function Camera({ purple = false }: { purple?: boolean }) {
  return (
    <g stroke="#39272a" strokeWidth="3" strokeLinejoin="round">
      <path d="M-23 -40L-13 0H13L23 -40" fill="none" stroke={purple ? '#703284' : '#c02e27'} strokeWidth="6" />
      <path d="M-28 -7H-12L-7 -14H8L12 -7H28V22H-28Z" fill={purple ? '#995cc9' : '#28495a'} />
      <circle r="13" cy="7" fill="#fff1cd" />
      <circle r="8" cy="7" fill="#227888" />
      <circle r="3" cx="3" cy="4" fill="white" stroke="none" />
      <path d="M-23 -2h8" stroke="#fdbe54" />
    </g>
  );
}

function PersonAt({
  who,
  x = 0,
  y = 0,
  size = 1,
  flip,
  pose,
  camera,
  pointSelf,
  bag,
}: {
  who: Visitor;
  x?: number;
  y?: number;
  size?: number;
  flip?: boolean;
  pose?: Pose;
  camera?: boolean;
  pointSelf?: boolean;
  bag?: boolean;
}) {
  return (
    <g className={'visitor-' + who} transform={`translate(${x} ${y}) scale(${flip ? -size : size} ${size})`}>
      <Figure person={cast[who]} pose={pose} />
      {who === 'Oleh' && (
        <path d="M-27 90H26M-27 109H26M-30 128H31M-19 83V149M19 83V149" stroke="#ffc962" strokeWidth="5" opacity=".8" fill="none" />
      )}
      {who === 'Andrii' && <path d="M-30 33Q-31 -5 -8 12Q-3 -2 10 11Q29 5 30 35L7 22L-7 32Z" fill="#a45032" />}
      {pointSelf && <path d="M40 143Q58 110 17 102L1 97" fill="none" stroke="#f6bc89" strokeWidth="12" strokeLinecap="round" />}
      {bag ? (
        <g stroke="#493137" strokeWidth="6">
          <path d="M26 80L-31 147" />
          <rect x="-60" y="130" width="70" height="48" rx="8" fill="#904b31" />
          <path d="M-58 150h67" />
        </g>
      ) : (
        (camera || who === 'Andrii' || who === 'Participant') && (
          <g transform="translate(0 120)">
            <Camera purple={who === 'Participant'} />
          </g>
        )
      )}
    </g>
  );
}
export function Face({ who }: { who: Visitor }) {
  return (
    <svg viewBox="-48 -2 96 96" className="portrait" aria-hidden="true">
      <PersonAt who={who} />
    </svg>
  );
}

function Bread() {
  return (
    <g stroke="#803e23" strokeWidth="5">
      <ellipse rx="87" ry="15" cy="24" fill="#573e32" opacity=".22" stroke="none" />
      <path d="M-81 9C-80 -52 63 -66 82 0Q91 32 19 34Q-78 44 -81 9Z" fill="#da782a" />
      <path d="M-79 4C-68 -53 62 -60 80 -2Q34 17 -79 4Z" fill="#ffbf54" stroke="none" />
      <path
        d="M-53 -24q17 1 23 25M-12 -37q17 4 22 29M26 -36q16 4 20 24"
        fill="none"
        stroke="#fff1ba"
        strokeWidth="10"
        strokeLinecap="round"
      />
    </g>
  );
}
function Juice() {
  return (
    <g stroke="#28493c" strokeWidth="4" strokeLinejoin="round">
      <path d="M-34 -58L-17 -86H28L40 -61V49L23 62H-34Z" fill="#ffae32" />
      <path d="M-34 -58H23L40 -61M23 -58V62M-17 -86H28L23 -58Z" fill="#fff7d1" />
      <path d="M-17 -90H29" strokeWidth="9" stroke="#1b6d5f" />
      <circle cy="9" cx="-5" r="21" fill="#e24f26" stroke="#fff5c3" />
      <path d="M-6 -12q-19 -5 -15 -19q17 -2 15 19" fill="#126956" />
    </g>
  );
}
function Salt() {
  return (
    <g stroke="#2f5663" strokeWidth="4">
      <path d="M-23 -36H23L34 44Q0 57 -34 44Z" fill="#ade3e5" />
      <path d="M-21 -10L19 0L25 39H-25Z" fill="white" stroke="none" />
      <rect x="-26" y="-55" width="52" height="22" rx="7" fill="#6d9097" />
      {[-14, 0, 14].map((x) => (
        <circle key={x} cx={x} cy="-46" r="2" />
      ))}
    </g>
  );
}
function Counter({ y = 190 }: { y?: number }) {
  return (
    <g transform={`translate(0 ${y})`}>
      <path d="M0 0H560V120H0Z" fill="#ab552d" />
      <path d="M0 0H560V44H0Z" fill="#edb36f" />
      <path d="M0 47H560" stroke="#6b3726" strokeWidth="6" />
    </g>
  );
}
function Room() {
  return (
    <>
      <path fill="var(--art-wall)" d="M0 0H560V280H0Z" />
      <path fill="var(--art-ground)" d="M0 225H560V280H0Z" />
      <path d="M35 221V55Q106 -7 179 55V221Z" fill="var(--art-window)" stroke="#783521" strokeWidth="9" />
      <path d="M106 27V221M35 98H179" stroke="#783521" strokeWidth="7" />
      <path d="M230 22H524V152H230Z" fill="#29594f" stroke="#783521" strokeWidth="8" />
      {[274, 377, 472].map((x, i) => (
        <g key={x} transform={`translate(${x} 80) rotate(${i === 1 ? 6 : -5})`}>
          <path d="M-32 -36H32V42H-32Z" fill="#fff7d8" />
          <path d="M-27 -30H27V29H-27Z" fill="#7bc9ca" />
          <circle cx="11" cy="-16" r="8" fill="#fc5" />
          <path d="M-27 28V4L-8 -7L9 16L27 0V28Z" fill="#307452" />
        </g>
      ))}
    </>
  );
}
function Shop({ sign = true }: { sign?: boolean }) {
  return (
    <>
      <path d="M-157 0H157V166H-157Z" fill="#e2a04b" stroke="#773b2a" strokeWidth="7" />
      <path d="M-137 48H46V144H-137ZM69 48H135V166H69Z" fill="#266760" stroke="#fff1cd" strokeWidth="7" />
      <path d="M-166 44H165" stroke="#bc3527" strokeWidth="21" />
      <path d="M-166 44H165" stroke="#fff2ca" strokeWidth="21" strokeDasharray="21 21" />
      {sign && (
        <text y="25" textAnchor="middle" fill="#39272a" fontSize="29" fontWeight="bold">
          МАГАЗИН
        </text>
      )}
      <g transform="translate(-79 118) scale(.6)">
        <Bread />
      </g>
      <g transform="translate(4 104) scale(.5)">
        <Juice />
      </g>
    </>
  );
}
const arrow = <path d="M0 0v42m-16 -17 16 17 16 -17" fill="none" stroke="#ae2e1d" strokeWidth="10" strokeLinecap="round" />;
const pictures = {
  greetings: 'Two friends greet each other at the photography workshop.',
  cat: 'A cat sits on the windowsill.',
  Olena: 'A woman with a camera in a green shirt.',
  Roman: 'A man by a tree in a blue shirt.',
  Andrii: 'A red camera strap.',
  daylight: 'The sun high above the street.',
  speaker: 'Sound waves from a speaker.',
  bread: 'A loaf of bread.',
  juice: 'A carton of juice.',
  salt: 'A glass salt shaker.',
  lunch: 'Bread and juice together.',
  split: 'Bread nearby and juice on a distant table.',
  towel: 'A loaf and salt on an embroidered cloth.',
  door: 'A visitor approaches the workshop door.',
  covered: 'The first word is covered.',
  enter: 'A visitor greets the organiser.',
  badges: 'The visitor and organiser show their name cards.',
  self: 'A woman points to herself.',
  table: 'Two people meet at a table.',
  find: 'A man raises his hand in the crowd.',
  register: 'The organiser at the desk.',
  participant: 'Another participant with a purple camera.',
  both: 'Two different women with the same name.',
  duo: 'Two friends with cameras.',
  friend: 'A man with a checked shirt.',
  point: 'An arrow points to the man on the right.',
  shop: 'A small shop across the street.',
  photos: 'Two people look at photos on a phone.',
  female: 'A woman holds a photo of a friend.',
  parents: 'Parents outside a house.',
  near: 'Both friends are nearby.',
  far: 'One friend has walked away.',
  choices: 'One friend chooses a portrait.',
  foodChoice: 'One friend chooses a photo of food.',
  outside: 'Two friends meet at the door.',
  wave: 'A friend greets you.',
  leave: 'A visitor waves to the organiser.',
  bye: 'Two friends wave as they part.',
  group: 'An arrow points to you.',
  street: 'A friend points across the street.',
  inside: 'A friend points to the near and far shelves.',
  view: 'The view from the entrance.',
  ask: 'You and a friend look across the street.',
  event: 'The organiser greets you at registration.',
  again: 'The organiser recognises you.',
  after: 'The organiser points through the window.',
  farewell: 'You are at the exit. The organiser is still at the desk.',
};
export type Scene = keyof typeof pictures;
const closeup = ['cat', 'Olena', 'Roman', 'Andrii', 'daylight', 'speaker', 'bread', 'salt', 'juice', 'friend', 'self', 'wave'];

function Drawing({ scene: s }: { scene: Scene }) {
  switch (s) {
    case 'greetings':
      return (
        <>
          <Room />
          <PersonAt who="Marta" x={135} y={35} size={1.22} pose="wave" />
          <PersonAt who="Roman" x={421} y={35} size={1.22} flip camera pose="wave" />
        </>
      );
    case 'cat':
      return (
        <>
          <Room />
          <path d="M163 220V5H394V220Z" fill="var(--art-sky)" stroke="#783521" strokeWidth="13" />
          <path d="M162 230h235" stroke="#783521" strokeWidth="19" />
          <g transform="translate(280 145)" fill="#dd7d2c" stroke="#5b3325" strokeWidth="6">
            <path d="M30 69q94 5 59 -73" strokeWidth="22" fill="none" strokeLinecap="round" />
            <ellipse cy="28" rx="45" ry="51" />
            <path d="M-51 -31L-49 -101L-15 -74H19L50 -101L51 -37Q40 16 0 11Q-42 14 -51 -31Z" />
            <path
              d="M-31 -39q10 -12 19 0M11 -39q10 -12 19 0M-6 -26h12l-6 7ZM-22 -20l-54 -6M-22 -10l-52 8M22 -20l54 -6M22 -10l52 8"
              fill="none"
            />
          </g>
        </>
      );
    case 'Roman':
      return (
        <>
          <path d="M200 45v240" stroke="#784431" strokeWidth="32" />
          <circle cx="180" cy="41" r="95" fill="#367548" />
          <PersonAt who="Roman" x={295} y={28} size={1.6} />
        </>
      );
    case 'Olena':
    case 'Andrii':
    case 'friend':
    case 'self':
    case 'wave':
      return (
        <PersonAt
          who={s === 'friend' ? 'Oleh' : s === 'self' || s === 'wave' ? 'Marta' : s}
          x={280}
          y={4}
          size={1.85}
          pose={s === 'wave' ? 'wave' : 'stand'}
          camera={s === 'Olena'}
          pointSelf={s === 'self'}
        />
      );
    case 'speaker':
      return (
        <g fill="#205058">
          <path d="M166 107H209L266 56V224L209 174H166Z" />
          {[42, 74, 108].map((r) => (
            <path key={r} d={`M290 ${140 - r}q${r} ${r} 0 ${2 * r}`} stroke="#205058" strokeWidth="14" fill="none" strokeLinecap="round" />
          ))}
        </g>
      );
    case 'daylight':
      return (
        <g transform="translate(280 102)" fill="#ffd357">
          <circle r="60" />
          {Array.from({ length: 12 }, (_, i) => (
            <path key={i} transform={`rotate(${i * 30})`} d="M0 69v23" stroke="#ffd357" strokeWidth="9" />
          ))}
        </g>
      );
    case 'lunch':
    case 'bread':
    case 'salt':
    case 'juice':
    case 'split':
    case 'towel':
      return (
        <>
          <Room />
          {s === 'split' && (
            <g transform="translate(344 0) scale(.38)">
              <Counter y={247} />
              <g transform="translate(260 195)">
                <Juice />
              </g>
            </g>
          )}
          <Counter />
          {s === 'towel' && (
            <>
              <path d="M148 201h266v79H148Z" fill="#fff4e6" />
              <path d="M148 253h266" stroke="#c23726" strokeWidth="13" strokeDasharray="12 7" />
            </>
          )}
          {!['juice', 'salt'].includes(s) && (
            <g transform={`translate(${s === 'lunch' || s === 'split' ? 190 : 280} 162) scale(1.42)`}>
              <Bread />
            </g>
          )}
          {(s === 'lunch' || s === 'juice') && (
            <g transform={`translate(${s === 'juice' ? 280 : 390} 131) scale(1.34)`}>
              <Juice />
            </g>
          )}
          {(s === 'salt' || s === 'towel') && (
            <g transform={s === 'salt' ? 'translate(280 129) scale(1.6)' : 'translate(280 79) scale(.68)'}>
              <Salt />
            </g>
          )}
        </>
      );
    case 'door':
    case 'covered':
    case 'enter':
    case 'leave':
    case 'farewell':
      return (
        <>
          <path d="M280 0H560V280H280Z" fill="var(--art-wall)" />
          <path d="M65 280V18H293V280" stroke="#713523" strokeWidth="14" fill="#26726b" />
          {(s === 'door' || s === 'enter' || s === 'covered') && (
            <text x="179" y="60" fontWeight="bold" fill="#fff3cd" textAnchor="middle" fontSize="31">
              {s === 'door' ? 'До́брий …!' : s === 'covered' ? '… день!' : 'До́брий день!'}
            </text>
          )}
          <path d="M290 16L363 0V280L290 262Z" fill="#a64424" stroke="#713523" strokeWidth="7" />
          <circle cx="346" cy="141" r="8" fill="#fd5" />
          {s !== 'covered' && s !== 'farewell' && (
            <PersonAt who="Andrii" x={164} y={72} size={0.91} bag={s === 'leave'} pose={s === 'leave' ? 'wave' : 'stand'} />
          )}
          {s === 'door' && (
            <g>
              <rect x="182" y="144" width="112" height="34" fill="#fff3cd" />
              <text x="191" y="169" fill="#302b28" fontSize="25">
                Андрі́й
              </text>
            </g>
          )}
          {s !== 'door' && s !== 'covered' && (
            <>
              <PersonAt who="Olena" x={462} y={52} size={1.2} flip pose="wave" />
              <g transform="translate(363 0)">
                <Counter />
              </g>
            </>
          )}
        </>
      );
    case 'shop':
    case 'street':
    case 'ask':
    case 'after':
      return (
        <>
          <g transform={s === 'shop' ? 'translate(280 48) scale(1.2)' : 'translate(413 26) scale(.83)'}>
            <Shop />
          </g>
          {s !== 'shop' && (
            <>
              <PersonAt who={s === 'street' ? 'Roman' : 'You'} x={67} y={80} size={1.2} />
              <PersonAt who={s === 'ask' ? 'Marta' : s === 'after' ? 'Danylo' : 'Oleh'} x={206} y={60} size={1.27} pose="across" />
              {s === 'street' && (
                <g transform="translate(45 202) scale(.4)">
                  <path fill="white" d="M-97 -68h228v139H-97Z" />
                  <Bread />
                  <g transform="translate(89 8) scale(.6)">
                    <Juice />
                  </g>
                </g>
              )}
            </>
          )}
          {(s === 'shop' || s === 'after') && <path d="M0 0H560V280H0Z" fill="none" stroke="#6c3723" strokeWidth="28" />}
        </>
      );
    case 'point':
    case 'duo':
    case 'outside':
    case 'bye':
    case 'parents':
    case 'near':
    case 'far':
      return (
        <>
          {s === 'duo' && (
            <g transform="translate(268 12) scale(.72)">
              <Shop />
            </g>
          )}
          {s === 'far' && (
            <>
              <Room />
              <path d="M331 32H460V225H331Z" fill="#815035" stroke="#663823" strokeWidth="8" />
            </>
          )}
          {s === 'parents' ? (
            <>
              <g transform="translate(168 20) scale(1.25)">
                <Figure person="Mom" />
              </g>
              <g transform="translate(384 20) scale(-1.25 1.25)">
                <Figure person="Dad" />
              </g>
            </>
          ) : (
            <>
              <PersonAt
                who="Roman"
                x={s === 'bye' ? 85 : 170}
                y={40}
                size={1.35}
                pose={s === 'bye' || s === 'outside' ? 'wave' : 'stand'}
                camera={s === 'duo'}
              />
              <PersonAt
                who="Oleh"
                x={s === 'bye' ? 475 : 395}
                y={s === 'point' ? 72 : 38}
                size={s === 'far' ? 0.8 : 1.35}
                flip
                pose={s === 'bye' ? 'wave' : 'stand'}
                camera={s === 'duo' || s === 'outside'}
              />
            </>
          )}
          {s === 'point' && <g transform="translate(395 14)">{arrow}</g>}
        </>
      );
    case 'view':
    case 'inside':
      return (
        <>
          <Room />
          <g transform={s === 'inside' ? 'translate(330 12) scale(.59)' : 'translate(0 0)'}>
            {s === 'view' ? (
              <PersonAt who="Roman" x={426} y={34} size={0.84} />
            ) : (
              <path d="M75 236H305" stroke="#ad5928" strokeWidth="17" />
            )}
            <g transform={s === 'inside' ? 'translate(190 170)' : 'translate(426 130) scale(.48)'}>
              {s === 'inside' ? <Juice /> : <Bread />}
            </g>
          </g>
          <PersonAt who={s === 'view' ? 'Marta' : 'Roman'} x={96} y={69} size={1.56} />
          <PersonAt who="Oleh" x={274} y={71} size={1.56} pose="stand" />
          <Counter y={250} />
          {s === 'inside' && (
            <g strokeLinecap="round" fill="none">
              {['M237 211 Q212 216 185 178', 'M318 210 Q343 205 423 116'].map((d) => (
                <g key={d}>
                  <path d={d} stroke="#235047" strokeWidth="26" />
                  <path d={d} stroke="#fac396" strokeWidth="13" pathLength="100" strokeDasharray="0 75 25" />
                </g>
              ))}
            </g>
          )}
          <g transform="translate(180 224) scale(.78)">{s === 'inside' ? <Bread /> : <Juice />}</g>
          {s === 'view' &&
            [
              ['Ма́рта', 92, 60],
              ['Оле́г', 265, 60],
              ['Рома́н', 425, 28],
            ].map(([name, x, y]) => (
              <g key={name}>
                <rect x={Number(x) - 60} y={Number(y) - 25} width="120" height="33" fill="#fff2cc" />
                <text x={x} y={y} fill="#302b28" fontSize="27" textAnchor="middle">
                  {name}
                </text>
              </g>
            ))}
        </>
      );
    case 'group':
    case 'find':
      return (
        <>
          <Room />
          {(['Olena', 'Andrii', 'Participant', 'Marta'] as const).map((who, i) => (
            <PersonAt key={who} who={who} x={[58, 166, 400, 504][i]} y={42 + (i % 2) * 37} size={1.2} />
          ))}
          <PersonAt who={s === 'find' ? 'Roman' : 'You'} x={280} y={66} size={1.35} pose={s === 'find' ? 'wave' : 'stand'} />
          {s === 'group' && <g transform="translate(280 12)">{arrow}</g>}
        </>
      );
    default: {
      const pair = s === 'badges' || s === 'both' || s === 'table';
      const choose = ['choices', 'foodChoice', 'photos', 'female'].includes(s);
      return (
        <>
          <Room />
          {(pair || choose) && (
            <PersonAt
              who={s === 'badges' ? 'Andrii' : s === 'both' ? 'Olena' : 'Marta'}
              x={124}
              y={18}
              size={1.35}
              pointSelf={s === 'table'}
              pose={s === 'photos' ? 'point' : 'stand'}
            />
          )}
          <PersonAt
            who={
              s === 'both' || s === 'participant'
                ? 'Participant'
                : s === 'register' || s === 'badges'
                  ? 'Olena'
                  : s === 'event' || s === 'again'
                    ? 'Danylo'
                    : s === 'female'
                      ? 'Participant'
                      : 'Roman'
            }
            x={pair || choose ? 432 : 270}
            y={22}
            flip
            size={1.35}
            pose={s === 'again' ? 'wave' : choose ? 'point' : 'stand'}
          />
          <Counter y={201} />
          {s === 'register' &&
            [190, 294, 398].map((x, i) => (
              <g key={x} transform={`translate(${x} 225) rotate(${8 * i - 9})`}>
                <rect x="-45" y="-19" width="90" height="38" rx="4" fill="#fff5db" />
                <circle cx="-24" cy="0" r="11" fill="#297366" />
                <path d="M-5 -6H30M-5 5H18" stroke="#996741" strokeWidth="5" />
              </g>
            ))}
          {pair &&
            [123, 432].map((x, i) => (
              <g key={x}>
                <rect x={x - 76} y="188" width="152" height="56" rx="6" fill="#fff1ce" />
                <text x={x} y="225" textAnchor="middle" fill="#39272a" fontSize="30">
                  {s === 'both' ? 'Оле́на' : s === 'badges' ? (i ? 'Оле́на' : 'Андрі́й') : i ? 'Рома́н' : 'Ма́рта'}
                </text>
              </g>
            ))}
          {(s === 'event' || s === 'again') && (
            <g transform="translate(78 135) scale(1.3)">
              <PersonAt who="You" />
            </g>
          )}
          {s === 'participant' && <rect x="200" y="204" width="146" height="43" rx="6" fill="#eed9a4" />}
          {choose && (
            <g transform="translate(278 171)">
              <rect x="-104" y="-76" width="208" height="142" rx="10" fill="#fff8d8" stroke="#342e38" strokeWidth="11" />
              {s === 'foodChoice' ? (
                <>
                  <g transform="translate(-50 0) scale(.55)">
                    <Bread />
                  </g>
                  <g transform="translate(48 4) scale(.65)">
                    <Juice />
                  </g>
                </>
              ) : (
                <>
                  <PersonAt
                    who={s === 'female' ? 'Participant' : 'Oleh'}
                    x={s === 'female' ? 0 : -45}
                    y={-59}
                    size={0.5}
                    camera={s === 'photos'}
                  />
                  {s !== 'female' && <PersonAt who="Roman" x={46} y={-59} size={0.5} camera={s === 'photos'} />}
                </>
              )}
              {s !== 'female' && (
                <path d={s === 'photos' ? 'M-144 65L-80 25' : 'M154 55L71 18'} stroke="#f6bc89" strokeWidth="17" strokeLinecap="round" />
              )}
            </g>
          )}
        </>
      );
    }
  }
}
export function Photo({ scene, children }: { scene: Scene; children?: ReactNode }) {
  const outdoors = [
    'daylight',
    'cat',
    'Olena',
    'Roman',
    'Andrii',
    'point',
    'duo',
    'friend',
    'shop',
    'wave',
    'near',
    'bye',
    'parents',
    'street',
    'ask',
    'after',
    'outside',
  ];
  return (
    <figure className={closeup.includes(scene) ? 'snapshot' : ''}>
      <svg
        role="img"
        aria-label={pictures[scene]}
        className={outdoors.includes(scene) ? 'picture street' : 'picture'}
        viewBox={closeup.includes(scene) ? '140 0 280 280' : '0 0 560 280'}
      >
        <Drawing scene={scene} />
      </svg>
      {children && <figcaption>{children}</figcaption>}
    </figure>
  );
}
