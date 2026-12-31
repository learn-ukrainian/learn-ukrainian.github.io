import type { ReactNode } from 'react';
import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import { At } from '../lesson-01/People';
import { lines as l } from './sounds';
import { sign } from './Practice';

const ink = '#39272a', paper = '#fff3d4', green = '#17574d', gold = '#ffbe49', brick = '#b43d26';
const wall = 'var(--art-wall)', ground = 'var(--art-ground)';

function View({ alt, children, box = '0 0 640 290' }: { alt: string; children: ReactNode; box?: string }) {
  return <svg className="picture" viewBox={box} role="img" aria-label={alt} strokeLinecap="round" strokeLinejoin="round">
    {children}
  </svg>;
}

function Street() {
  return <>
    <path d="M0 0H640V222H0Z" fill={wall} />
    <path d="M0 220H640V290H0Z" fill={ground} />
    <path d="M0 213H640" stroke="var(--art-roof)" strokeWidth="13" />
    <path d="M0 260H640M142 220L60 290M500 220L573 290M320 220V290" stroke={paper} strokeWidth="4" opacity=".6" />
  </>;
}

function Plate({ x, y, text, width = 168 }: { x: number; y: number; text: string; width?: number }) {
  return <g transform={`translate(${x} ${y})`}>
    <rect x={-width / 2} width={width} height="48" rx="6" fill={green} stroke={paper} strokeWidth="4" />
    <text textAnchor="middle" y="34" fill={paper} fontSize="30" fontWeight="800" lang="uk">{text}</text>
  </g>;
}

function Door({ x, dark, open }: { x: number; dark?: boolean; open?: boolean }) {
  return <g transform={`translate(${x} 55)`}>
    <path d="M-78 167V3H78V167Z" fill={dark ? '#263641' : '#ab562e'} stroke={ink} strokeWidth="7" />
    <path d="M-62 152V18H62V152Z" fill={dark ? '#1e2735' : open ? '#ffdb91' : '#c57539'} stroke={ink} strokeWidth="4" />
    {open && <path d="M-71 4L-23 23V155L-71 166Z" fill="#28736c" stroke={ink} strokeWidth="5" />}
    <circle cx={open ? -34 : 50} cy="91" r="8" fill={gold} stroke={ink} strokeWidth="3" />
  </g>;
}

export function Doors({ kind }: { kind: 'two' | 'fronts' | 'restaurant' | 'last' }) {
  const printed = (text: string) => kind === 'two' ? text : text.replaceAll('\u0301', '');
  const fronts = kind === 'fronts', last = kind === 'last', notice = kind === 'restaurant';
  const signs = fronts ? [l.shop, l.restaurant, l.cafe] : last ? [l.restroom, l.exit, l.entrance] : [l.exit, l.entrance];
  const numbers = notice ? '④⑤' : '①②③';
  const hours = [l.closed, l.open, l.closed];
  return <figure><View alt={signs.map((clip, i) => numbers[i] + ' ' + printed(sign(clip)) + (fronts ? ' ' + printed(sign(hours[i])) : '')).join(', ')
    + (notice ? '. ' + printed(l.warning.uk.toUpperCase()) : '')} box={last ? '0 0 880 290' : undefined}>
    <Street />
    <g transform={last ? 'translate(240 0)' : undefined}>
      {last && <Street />}
      {signs.map((clip, i) => {
        const x = signs.length === 3 ? 110 + 210 * i : notice ? 118 + 404 * i : 200 + 240 * i;
        return <g key={clip.id}>
          <Door x={x} /><Plate x={x} y={5} text={printed(sign(clip))} width={205} />
          {fronts && <Plate x={x} y={106} text={printed(sign(hours[i]))} width={204} />}
          <text x={x} y="276" textAnchor="middle" fill={ink} fontSize="54">{numbers[i]}</text>
        </g>;
      })}
      {notice && <g fontSize="29" fontWeight="800" textAnchor="middle" fill={ink}>
        <rect x="216" y="67" width="208" height="90" rx="8" fill={paper} stroke={brick} strokeWidth="5" />
        <text x="320" y="104">{printed(l.attention.uk.toUpperCase())}</text>
        <text x="320" y="141">{printed(l.noSmoking.uk.toUpperCase())}</text>
      </g>}
    </g>
    {last && <><Door x={112} /><Plate x={112} y={5} text={sign(l.entrance)} />
      <At who="Friend" x={70} y={280} scale={.88} /><At who="Marta" x={168} y={280} scale={.88} /></>}
  </View></figure>;
}

function Lock() {
  return <g stroke={ink} strokeWidth="6">
    <path d="M-22 0V-18a22 22 0 0 1 44 0V0" fill="none" stroke="#e1dfc4" strokeWidth="13" />
    <rect x="-36" y="-3" width="72" height="55" rx="7" fill={gold} />
    <circle cy="17" r="5" /><path d="M0 20V35" />
  </g>;
}

function Restroom() {
  return <g fill={paper}>
    {[-30, 30].map(x => <circle key={x} cx={x} cy="-30" r="10" />)}
    <path d="M-40 -15H-20L-8 17H-52ZM18 -15H42V14H18Z" />
    <path d="M-36 13V34M-24 13V34M24 13V34M36 13V34M0 -40V40" stroke={paper} strokeWidth="7" />
  </g>;
}

function Steps({ letter = false }: { letter?: boolean }) {
  return <>
    <path d="M-105 0H105L66 -103H-66Z" fill="#233849" stroke={ink} strokeWidth="5" />
    {[0, 1, 2, 3, 4].map(i =>
      <path key={i} d={`M${-91 + i * 7} ${-12 - i * 17}h${182 - i * 14}`} stroke="#a9c8bd" strokeWidth="10" />)}
    <path d="M-106 -4V-64L-66 -128V-102M106 -4V-64L66 -128V-102" fill="none" stroke={green} strokeWidth="10" />
    {letter && <path d="M-41 -126L-30 -194L0 -150L30 -194L41 -126" fill="none" stroke="#117445" strokeWidth="19" />}
  </>;
}

function Phone({ photo = false }: { photo?: boolean }) {
  return <>
    <rect x="-48" y="-85" width="96" height="170" rx="15" fill={ink} />
    <rect x="-40" y="-66" width="80" height="125" rx="6" fill="#7ad3d1" />
    {photo ? <At who="Friend" x={-1} y={54} scale={.49} /> :
      [0, 1, 2, 3, 4, 5].map(i => <rect key={i} x={-31 + i % 2 * 36} y={-56 + Math.floor(i / 2) * 38} width="26" height="26" rx="6"
        fill={[brick, green, gold, paper, '#345090', brick][i]} />)}
    <circle cy="72" r="7" fill={paper} /><path d="M-12 -75H12" stroke={paper} strokeWidth="4" />
  </>;
}

function Juice() {
  return <g stroke={ink} strokeWidth="5">
    <path d="M34 -23Q94 -46 78 -3Q73 25 36 29" fill="none" strokeWidth="12" />
    <path d="M-35 -74H44L32 -24Q64 31 39 61H-40Q-62 32 -33 -24L-62 -74Z" fill="#d4f7ed" />
    <path d="M-26 -21H25Q56 24 33 53H-33Q-50 30 -26 -21" fill="#ff9519" stroke="none" />
    <path d="M-20 -9L-30 20" stroke="#ffedb6" strokeWidth="8" />
  </g>;
}

function Basket() {
  return <g stroke={ink} strokeWidth="4">
    {[-46, 0, 46].map(x => <g key={x} transform={`translate(${x} 0) rotate(${x / 2})`}>
      <rect x="-24" y="-59" width="48" height="86" rx="24" fill="#e99f40" />
      <path d="M-14 -34L6 -46M-14 -15L8 -28" stroke={paper} strokeWidth="8" />
    </g>)}
    <path d="M-92 0H92L65 56H-65Z" fill="#a9562a" />
    <path d="M-78 16H78M-66 37H66" stroke={gold} strokeWidth="8" strokeDasharray="12 8" />
  </g>;
}

function Bowl({ herb = false }: { herb?: boolean }) {
  return <>
    <path d="M-80 0Q-66 90 66 44L80 0" fill={paper} stroke={ink} strokeWidth="5" />
    <ellipse rx="81" ry="37" fill={paper} stroke={ink} strokeWidth="4" />
    <ellipse rx="70" ry="28" fill={herb ? '#63943e' : '#bd3020'} />
    <path d="M-50 -4l18 -9M5 11l14 1M-24 15l-6 -5M44 -7l4 4" stroke={herb ? green : '#ff9870'} strokeWidth="8" />
    {herb ? <g transform="rotate(-16)"><ellipse rx="29" ry="19" fill="white" /><circle r="13" fill={gold} /></g>
      : <><ellipse rx="19" ry="10" fill={paper} /><path d="M-7 0L6 -6M3 -1L8 4" stroke={green} strokeWidth="5" /></>}
  </>;
}

function Dining({ serve = false }: { serve?: boolean }) {
  return <>
    <At who="Pharmacist" x={53} y={202} scale={.81} pose="across" />
    <g transform="translate(128 86) scale(.5)"><Bowl /></g>
    <path d="M79 111H171" stroke={ink} strokeWidth="7" />
    {serve && <At who="Mom" x={193} y={213} scale={.69} flip />}
    <path d="M80 143H240V207H65Z" fill={paper} stroke={ink} strokeWidth="5" />
    <path d="M72 183H240" stroke={brick} strokeWidth="18" strokeDasharray="12 10" />
    {[114, 198].map(x => <g key={x} transform={`translate(${x} 143)`}>
      <ellipse rx="27" ry="10" fill={paper} stroke={green} strokeWidth="4" />
      <path d="M-34 -12V7M-39 -13V-5H-29V-13M34 -8V8" stroke={ink} strokeWidth="4" fill="none" />
    </g>)}
  </>;
}

function Crossing({ enter }: { enter: boolean }) {
  return <>
    <path d="M0 0H240V166H0Z" fill={wall} />
    <path d="M87 176V13H215V176Z" fill={green} stroke={ink} strokeWidth="7" />
    <path d="M216 12L177 38V171L216 178Z" fill="#ac6228" stroke={ink} strokeWidth="4" />
    <circle cx="185" cy="106" r="6" fill={gold} />
    <g transform={enter ? 'translate(116 26)' : 'translate(90 45) scale(-1 1)'}>
      <path d="M-10 91L-39 140M6 97L29 137" stroke="#25314f" strokeWidth="16" />
      <path d="M-20 142H-40M30 139H45" stroke={ink} strokeWidth="10" />
      <path d="M0 46L-5 94" stroke={brick} strokeWidth="45" />
      <path d="M-6 55L-38 78M11 54L39 66" stroke={brick} strokeWidth="16" />
      <circle cy="19" r="23" fill={ink} />
      <path d="M14 4L29 20L19 22Q20 38 1 38V13Z" fill="#ffc791" />
      <path d="M-92 15H-43M-56 2L-43 15L-56 28" stroke={brick} fill="none" strokeWidth="10" />
    </g>
  </>;
}

function WindowSign({ label }: { label?: string }) {
  const model = label?.replace(/[.\u0301]/g, '') ?? '';
  const { strokes, width } = layoutHandwriting(model);
  return <g>
    <path d="M27 67L120 12L211 67" stroke={ink} strokeWidth="5" fill="none" />
    <rect x="9" y="46" width="222" height="83" rx="7" fill="white" stroke={green} strokeWidth="6" />
    {label && <svg x="12" y="45" width="216" height="82" viewBox={`0 0 ${width} ${HANDWRITING_HEIGHT}`}>
      <g transform={HANDWRITING_SLANT} fill="none" stroke="#12305c" strokeWidth="3.3">
        {strokes.map(({ d, x }, i) => <path key={i} transform={`translate(${x} 0)`} d={d} />)}
      </g>
      {[...model].map((_, i) => <circle key={i} cx={layoutHandwriting(model.slice(0, i + 1)).width - 19} cy="84" r="4" fill={brick} />)}
    </svg>}
  </g>;
}

const descriptions = {
  phone: 'A smartphone', restaurant: 'Set tables and a waiter bringing lunch', metro: 'A train at an underground platform',
  photo: 'A framed photograph', restroom: 'Two doors with restroom symbols', cafe: 'Coffee cups and a pastry case',
  serve: 'A waiter serving a guest', locked: 'A padlock on a dark glass door', bread: 'A shopkeeper handing a customer bread',
  shop: 'Customers at a shop counter', shutters: 'Shutters down and a padlock', enter: 'A person going inside', leave: 'A person coming outside',
  calm: 'Marta reports calmly', unsure: 'Marta raises her eyebrows to ask about the sign behind the glare', relieved: 'Marta waves in delight',
  juice: 'Roman offers juice', basket: 'Roman offers the bread basket',
};
export type Subject = keyof typeof descriptions;

export function Tile({ subject, label, blank }: { subject: Subject; label?: string; blank?: boolean }) {
  return <View box="0 0 240 210" alt={descriptions[subject]}>
    <path d="M0 0H240V210H0Z" fill={wall} /><path d="M0 160H240V210H0Z" fill={ground} />
    {subject === 'phone' && <g transform="translate(120 106) rotate(9)"><Phone /></g>}
    {(subject === 'restaurant' || subject === 'serve') && <Dining serve={subject === 'serve'} />}
    {subject === 'metro' && <>
      <path d="M0 168V87A122 96 0 0 1 240 87V168Z" fill="#24404c" />
      <path d="M0 160L154 148L240 210H0Z" fill="#344b55" />
      <path d="M11 210L91 151M162 210L116 151" stroke="#b6cecc" strokeWidth="8" />
      <path d="M113 53L240 78V154L115 174Z" fill="#245d94" stroke={ink} strokeWidth="4" />
      <rect x="29" y="37" width="118" height="139" rx="28" fill="#2479ab" stroke={ink} strokeWidth="6" />
      <rect x="42" y="63" width="92" height="53" rx="8" fill="#c6ede6" />
      <path d="M87 63V116" stroke={ink} strokeWidth="5" />
      <path d="M30 131H146L240 121" fill="none" stroke={gold} strokeWidth="9" />
      {[55, 121].map(x => <circle key={x} cx={x} cy="152" r="10" fill={paper} />)}
      {[160, 195, 223].map(x => <rect key={x} x={x} y="83" width="21" height="30" fill="#c6ede6" />)}
      <path d="M171 158L240 147V210H204Z" fill={paper} /><path d="M182 158L216 210" stroke={gold} strokeWidth="8" />
    </>}
    {subject === 'photo' && <g transform="rotate(-6 120 103)">
      <rect x="24" y="36" width="192" height="144" fill={paper} stroke={ink} strokeWidth="11" />
      <rect x="40" y="51" width="160" height="106" fill="#75c5ca" />
      <circle cx="160" cy="79" r="19" fill={gold} />
      <path d="M40 143L93 70L130 125L157 103L200 151V157H40Z" fill={green} />
      <path d="M74 96L93 70L112 98L94 90L82 99Z" fill="white" />
    </g>}
    {subject === 'restroom' && <g transform="translate(120 101) scale(1.7)">
      <rect x="-62" y="-51" width="124" height="102" rx="6" fill={green} /><Restroom />
    </g>}
    {subject === 'cafe' && <>
      <rect x="18" y="30" width="204" height="109" fill="#9bd1cb" stroke={ink} strokeWidth="7" />
      {[58, 122, 185].map(x => <g key={x} transform={`translate(${x} 94)`}>
        <path d="M-26 20V-12Q0 -31 26 -12V20Z" fill="#c16a42" stroke={ink} strokeWidth="4" />
        <path d="M-23 2H23M-23 -12H23" stroke={paper} strokeWidth="7" />
        <circle cy="-24" r="8" fill={brick} />
      </g>)}
      {[65, 157].map(x => <g key={x} transform={`translate(${x} 136)`} fill={paper} stroke={ink} strokeWidth="5">
        <ellipse rx="17" ry="14" cx="30" cy="23" /><path d="M-31 0H31Q30 93 -31 42Z" />
        <ellipse rx="31" ry="10" fill="#75432e" /><path d="M-4 -18Q10 -30 0 -43" fill="none" stroke={paper} />
      </g>)}
    </>}
    {(subject === 'locked' || subject === 'shutters') && <>
      <rect x="20" y="8" width="200" height="192" fill="#253747" stroke={ink} strokeWidth="9" />
      {subject === 'shutters' ? <path d="M120 15V186" strokeLinecap="butt" stroke="#91aaa8" strokeWidth="187" strokeDasharray="14 5" /> :
        <path d="M33 95L105 20M63 126L168 17" stroke="#364d5d" strokeWidth="16" />}
      <path d="M119 118H185" stroke={paper} strokeWidth="12" />
      <g transform="translate(156 144) scale(.91)"><Lock /></g>
    </>}
    {(subject === 'shop' || subject === 'bread') && <>
      <At who="Bookseller" x={55} y={211} scale={.76} pose="across" />
      <path d="M0 130H147V210H0Z" fill={green} stroke={ink} strokeWidth="4" />
      <At who="Dad" x={176} y={205} scale={.73} flip pose="across" />
      {subject === 'shop' ? <>
        <At who="Daughter" x={209} y={216} scale={.55} flip />
        <path d="M92 106Q110 70 128 106" stroke={ink} strokeWidth="4" fill="none" />
        <path d="M87 102H134L131 135H90Z" fill={gold} stroke={ink} strokeWidth="4" />
      </> :
        <g transform="translate(115 99) rotate(-12) scale(.71)">
          <rect x="-55" y="-24" width="110" height="47" rx="23" fill="#d98929" stroke={ink} strokeWidth="5" />
          <path d="M-35 3L-23 -20M-7 3L6 -20M21 3L34 -20" stroke={paper} strokeWidth="7" />
        </g>}
    </>}
    {(blank || label) && <g transform={subject === 'shop' ? 'translate(0 79)' : undefined}>
      <WindowSign label={label} />
    </g>}
    {(subject === 'enter' || subject === 'leave') && <Crossing enter={subject === 'enter'} />}
    {['calm', 'unsure', 'relieved'].includes(subject) && <>
      <Door x={195} open />
      <At who="Marta" x={77} y={321} scale={1.31} pose={subject === 'relieved' ? 'wave' : 'stand'} />
      {subject === 'unsure' && <>
        <path d="M136 114L232 20M155 151L245 61" stroke="white" strokeWidth="22" opacity=".75" />
        <path d="M54 74Q62 63 72 69M85 69Q96 62 103 74" stroke={ink} strokeWidth="4" />
        <ellipse cx="81" cy="108" rx="16" ry="9" fill="#f6bc89" /><circle cx="80" cy="108" r="6" fill={ink} />
      </>}
      {subject === 'calm' && <At who="Friend" x={193} y={239} scale={.71} flip />}
      {subject === 'relieved' && <>
        <path d="M63 105H98Q85 135 63 105Z" fill={ink} />
        <path d="M69 108H92" stroke={paper} strokeWidth="5" />
        <path d="M129 47L149 20M148 68L182 63M47 29L36 10" stroke={brick} strokeWidth="7" />
      </>}
    </>}
    {(subject === 'juice' || subject === 'basket') && <>
      <At who="Friend" x={60} y={248} scale={.93} pose="across" />
      <g transform="translate(157 117) scale(.79)">{subject === 'juice' ? <Juice /> : <Basket />}</g>
    </>}
  </View>;
}

function NoSmoking() {
  return <g>
    <circle r="68" fill={paper} stroke={brick} strokeWidth="12" />
    <path d="M-46 12H46" stroke={ink} strokeWidth="16" /><path d="M-45 12H-22" stroke={gold} strokeWidth="12" />
    <path d="M36 -4Q21 -14 34 -24T31 -45" stroke="#647875" strokeWidth="7" fill="none" />
    <path d="M-49 -49L49 49" stroke={brick} strokeWidth="12" />
  </g>;
}

function Lunch({ menu, refill }: { menu?: boolean; refill?: boolean }) {
  return <>
    <path d="M0 0H640V290H0Z" fill={wall} />
    <path d="M227 136V17H410V136Z" fill="var(--art-window)" stroke={ink} strokeWidth="8" />
    <path d="M318 18V130M227 61H410" stroke={ink} strokeWidth="6" />
    <At who="Marta" x={93} y={293} scale={1.24} pose={menu || refill ? 'stand' : 'across'} />
    <At who="Friend" x={543} y={293} scale={1.24} flip pose={menu ? 'point' : 'across'} />
    <path d="M0 176H640V290H0Z" fill={paper} />
    <path d="M0 278H640" stroke={brick} strokeWidth="15" strokeDasharray="12 9" />
    {menu ? <>
      <path d="M89 141L310 152L541 141L560 264L310 269L65 264Z" fill={green} stroke={ink} strokeWidth="5" />
      {[199, 426].map((x, i) => <g key={x} transform={`translate(${x} 199)`}>
        <rect x="-98" y="-39" width="196" height="95" rx="8" fill={wall} />
        <Bowl herb={!!i} />
      </g>)}
      <path d="M507 130L470 163" stroke="#245d94" strokeWidth="21" />
      <path d="M469 163L446 176" stroke="#f6bc89" strokeWidth="11" />
      <circle cx="470" cy="163" r="11" fill="#f6bc89" />
      <path d="M225 164Q302 104 393 163M367 162L393 163L385 140" stroke={brick} fill="none" strokeWidth="6" />
    </> : <>
      {[98, 535].map(x => <g key={x} transform={`translate(${x} 208) scale(.87)`}><Bowl /></g>)}
      <g transform="translate(347 229) scale(.6)"><Basket /></g>
      <g transform={refill ? 'translate(368 105) rotate(-17)' : 'translate(295 147)'}><Juice /></g>
      <path d="M171 163H227L219 249H179Z" fill="#b9e8ed" stroke={ink} strokeWidth="5" />
      <path d={refill ? 'M181 233H217L216 244H182Z' : 'M177 185H221L216 244H182Z'} fill="#fa9618" />
    </>}
  </>;
}

const captions = {
  friends: 'Marta and Roman by the shop. A shopper comes out with a bag. Others go in farther away.',
  opposite: 'Roman at the exit and Marta at the entrance.',
  square: 'Roman looks in the restaurant window. Marta points across the square to the subway steps.',
  hall: 'Marta points down the hall to the restroom.',
  findMetro: 'Marta looks around. Roman sees steps in the distance.',
  findRestaurant: 'Roman looks around. Marta sees tables across the street.',
  findRestroom: 'Marta searches. Roman sees a sign at the end of the hall.',
  bakery: 'The shop is dark. People sit in the bright café opposite.',
  warning: 'A no smoking sign by the door.', secondWarning: 'The same symbol with a different notice.',
  bench: 'Marta searches her bag. The phone on the bench shows Roman.',
  call: 'Marta calls from the steps. Roman waves from the restaurant entrance. The shop next door is locked.',
  menu: 'Roman points first at red borshch and then at green borshch with half an egg.',
  pitcher: 'Marta points at a pitcher of juice. There are two bowls of borshch and a bread basket.',
  refill: 'Marta’s glass is nearly empty. Roman lifts the pitcher.',
  far: 'Marta has spotted a door in the distance.', near: 'Marta and Roman stand together at the exit. Marta points to the door.',
};

export function Scene({ name }: { name: keyof typeof captions }) {
  const opening = name === 'friends', opposite = name === 'opposite';
  const searching = name === 'findMetro' || name === 'findRestaurant' || name === 'findRestroom';
  const warning = name === 'warning' || name === 'secondWarning';
  return <View alt={captions[name]}>
    <Street />
    {(opening || opposite) && <>
      <Door x={120} open /><Plate x={120} y={4} text={sign(l.exit)} />
      <Door x={520} open /><Plate x={520} y={4} text={sign(l.entrance)} />
      {opening ? <>
        <At who="Mom" x={128} y={247} scale={.78} />
        <path d="M149 188Q171 142 184 188" fill="none" stroke={ink} strokeWidth="5" />
        <path d="M142 183H193L190 231H144Z" fill={gold} stroke={ink} strokeWidth="4" />
        {[0, 1].map(i => <g key={i} transform={i ? 'translate(477 142)' : 'translate(545 105)'}>
          <path d="M-9 56L-16 97M9 56L18 89" stroke={ink} strokeWidth="12" />
          <path d="M-15 28Q0 21 15 28L22 71H-22Z" fill={i ? brick : green} stroke={ink} strokeWidth="2" />
          <circle r="19" cy="11" fill={ink} /><path d="M-15 3H15" stroke={gold} strokeWidth="5" />
        </g>)}
        <At who="Marta" x={255} y={241} /><At who="Friend" x={380} y={241} flip />
        <Plate x={255} y={237} text={l.marta.uk} width={120} /><Plate x={383} y={237} text={l.roman.uk} width={121} />
      </> : <>
        <At who="Friend" x={166} pose="across" /><At who="Marta" x={474} flip pose="across" />
      </>}
    </>}
    {name === 'square' && <>
      <path d="M265 0H640V159H265Z" fill="var(--art-sky)" />
      <path d="M265 160H640V238H265Z" fill={ground} />
      <Door x={130} open /><Plate x={130} y={5} text={sign(l.restaurant)} width={234} />
      <g transform="translate(538 174) scale(.81)"><Steps letter /></g>
      <rect x="76" y="75" width="93" height="123" fill="#82c5be" stroke={ink} strokeWidth="6" />
      <g transform="translate(122 139) scale(.48)"><Bowl /></g>
      <At who="Friend" x={210} flip pose="across" /><At who="Marta" x={320} pose="across" />
    </>}
    {(name === 'hall' || searching) && <>
      <path d="M0 288L393 155H608L640 290Z" fill="#c58158" />
      <path d="M0 0L393 52V155L0 288Z" fill="var(--art-plaster)" />
      {name === 'findMetro' ? <g transform="translate(494 166) scale(.85)"><Steps /></g> :
        name === 'findRestaurant' ? <g transform="translate(408 0) scale(.8)"><Dining /></g> :
          <g transform="translate(500 25) scale(.67)"><Door x={0} dark />
            <g transform="translate(0 128)"><Restroom /></g>
            {!searching && <Plate x={0} y={0} width={182} text={sign(l.restroom)} />}
          </g>}
      {searching && <svg x="8" y="12" width="138" height="123">
        <Tile subject={name === 'findMetro' ? 'metro' : name === 'findRestaurant' ? 'restaurant' : 'restroom'} />
      </svg>}
      <At who={name === 'findMetro' || name === 'findRestroom' ? 'Marta' : 'Friend'} x={199} />
      <At who={name === 'findMetro' || name === 'findRestroom' ? 'Friend' : 'Marta'} x={310} pose="across" />
    </>}
    {name === 'bakery' && <>
      <Door x={139} dark /><Plate x={139} y={5} width={239} text={sign(l.closed)} />
      <path d="M382 0H640V230H382Z" fill="#ffe38d" stroke={ink} strokeWidth="6" />
      <g transform="translate(420 54) scale(.81)"><Dining serve /></g>
      <Plate x={510} y={5} width={239} text={sign(l.open)} />
      <At who="Marta" x={215} flip /><At who="Friend" x={315} flip />
    </>}
    {warning && <>
      <Door x={138} />
      <rect x="273" y="10" width="330" height="267" rx="14" fill={paper} stroke={brick} strokeWidth="6" />
      <g transform="translate(438 137)"><NoSmoking /></g>
      <g fill={ink} fontSize="38" fontWeight="800" textAnchor="middle">
        {name === 'warning' && <text x="438" y="51">{l.attention.uk.toUpperCase()}</text>}
        <text x="438" y="254">{(name === 'warning' ? l.noSmoking : l.secondWarning).uk.toUpperCase()}</text>
      </g>
    </>}
    {name === 'bench' && <>
      <path d="M0 0H640V184H0Z" fill="var(--art-sky)" />
      <path d="M156 186H585V233H156ZM187 231V273M552 231V273" fill="#a26233" stroke={ink} strokeWidth="15" />
      <At who="Marta" x={137} y={281} scale={1.23} pose="point" />
      <path d="M205 170Q250 54 304 170M179 155H349L332 217H196Z" fill="#256457" stroke={ink} strokeWidth="7" />
      <ellipse cx="264" cy="155" rx="83" ry="15" fill={ink} />
      <path d="M167 123L226 152" stroke="#bf4027" strokeWidth="21" />
      <circle cx="226" cy="154" r="13" fill="#f6bc89" />
      <g transform="translate(450 144) rotate(15) scale(.89)"><Phone photo /></g>
    </>}
    {name === 'call' && <>
      <g transform="translate(87 199) scale(.78)"><Steps letter /></g>
      <rect x="261" y="25" width="132" height="162" fill={paper} stroke={ink} strokeWidth="6" />
      <g transform="translate(262 71) scale(.54)"><Dining serve /></g>
      <g transform="translate(441 0) scale(.81)"><Door x={0} open /></g>
      <g transform="translate(575 0) scale(.77)"><Door x={0} dark /><g transform="translate(0 132)"><Lock /></g></g>
      <g transform="translate(565 6) scale(.70)"><Plate x={0} y={0} text="МАГАЗИН" width={188} /></g>
      <At who="Friend" x={448} y={215} scale={.77} flip pose="wave" />
      <At who="Marta" x={172} y={287} scale={1.12} />
      <path d="M207 157L211 93" stroke={brick} strokeWidth="19" />
      <rect x="197" y="70" width="18" height="48" rx="6" fill={ink} />
      <circle cx="209" cy="105" r="10" fill="#f6bc89" />
    </>}
    {(name === 'menu' || name === 'pitcher' || name === 'refill') &&
      <Lunch menu={name === 'menu'} refill={name === 'refill'} />}
    {(name === 'far' || name === 'near') && <>
      {name === 'far' ? <><Door x={105} /><g transform="translate(510 18) scale(.65)"><Door x={0} open /></g></> :
        <Door x={455} open />}
      <At who="Friend" x={name === 'far' ? 175 : 239} /><At who="Marta" x={name === 'far' ? 300 : 350} pose="across" />
    </>}
  </View>;
}
