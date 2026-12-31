import type { ReactNode } from 'react';
import { Portrait } from '../lesson-01/People';

const ink = '#39272a', skin = '#f6bc89', gold = '#ffbe49', cream = '#fff1cf';
const coats = {
  Marta: '#197758', Roman: '#255eaa', Olena: '#ffc135', Friend: '#808990', Mom: '#12675c', Dad: '#814058',
  Vira: '#ab3152', Ivan: '#20566c', Pavlo: '#b95220', Dmytro: '#713d91', You: '#275e68',
};
type Person = keyof typeof coats;
export type Character = Person | 'Narrator' | 'Second';

function Head({ who }: { who: Person }) {
  if (who === 'You') return <g fill={cream} stroke={ink} strokeWidth="3">
    <rect x="-42" y="1" width="84" height="84" rx="14" fill="#226571" />
    <rect x="-10" y="13" width="20" height="37" rx="10" />
    <path d="M-21 34a21 24 0 0 0 42 0M0 58V70M-12 70H12" fill="none" stroke={cream} strokeWidth="5" />
  </g>;
  if (who === 'Mom' || who === 'Dad' || who === 'Marta' || who === 'Friend') {
    return <svg x="-48" y="-2" width="96" height="96" className={'cameo ' + who}><Portrait person={who} /></svg>;
  }
  const hair = { Roman: '#402122', Olena: '#a3411c', Vira: '#483024', Ivan: '#ab6136', Pavlo: '#633425', Dmytro: '#202333' }[who];
  return <g strokeLinecap="round">
    {who === 'Vira' && <circle cy="17" r="17" fill={hair} />}
    {who === 'Olena' && <path d="M-31 34Q-38 65 -46 76Q-34 91 -12 79L14 76Q35 90 43 71L30 32Z" fill={hair} />}
    <path d="M0 63V79" stroke={skin} strokeWidth="17" />
    <ellipse cy="41" rx="31" ry="33" fill={hair} />
    <ellipse cy="46" rx="25" ry="28" fill={skin} />
    <path d="M-27 44Q-35 15 -7 11Q16 6 29 30L26 48Q19 37 15 26Q3 39 -24 34Z" fill={hair} />
    {who === 'Roman' && <path d="M-27 32Q-43 4 -14 11Q3 -9 15 11Q34 7 28 30L6 23Z" fill={hair} />}
    {who === 'Pavlo' && <path d="M-24 47Q-2 72 25 46Q23 77 3 78Q-20 76 -24 47" fill={hair} />}
    {who === 'Olena' && <path d="M-24 32Q-5 5 20 21" fill="none" stroke="#1b7363" strokeWidth="5" />}
    {[-9,14].map(x => <g key={x}>
      <circle cx={x} cy="45" r="3" fill={ink} />
      <ellipse cx={x} cy="55" rx="5" ry="3" fill="#e38c68" />
      {(who === 'Dmytro' || who === 'Vira') && <circle cx={x} cy="45" r="10" stroke={ink} strokeWidth="3" fill="none" />}
    </g>)}
    <path d="M-4 60Q3 67 11 59" stroke={who === 'Pavlo' ? cream : '#983125'} strokeWidth="3" fill="none" />
  </g>;
}

export function Face({ who }: { who: Character }) {
  if (who === 'You') return <span aria-hidden="true" className="mic">🎙️</span>;
  if (who === 'Narrator' || who === 'Second') return <span className={who}><Portrait person="Narrator" /></span>;
  return <svg viewBox="-48 -2 96 96" className="portrait" aria-hidden="true">
    <path d="M-36 98Q-30 65 0 74Q30 65 36 98" fill={coats[who]} />
    <Head who={who} />
  </svg>;
}

type Pose = 'wave' | 'point' | 'look' | 'rest';
function PersonAt({ who, x, y = 172, size = 1, flip, pose = 'rest', child }: {
  who: Person; x: number; y?: number; size?: number; flip?: boolean; pose?: Pose; child?: boolean;
}) {
  const coat = coats[who];
  const [dx,dy] = { wave: [60,52], point: [76,106], look: [32,34], rest: [39,145] }[pose];
  return <g transform={`translate(${x} ${y}) scale(${(flip ? -1 : 1) * size * .72} ${size * .72}) translate(0 -224)`}>
    <ellipse cy="221" rx="57" ry="7" fill="#261b22" opacity=".23" />
    <path d="M-16 154L-20 216M15 154L18 216" stroke="#203c51" strokeWidth="20" />
    <path fill={ink} d="M-30 225q0 -22 31 -7v7Zm37 0q0 -22 32 -7v7Z" />
    <path d="M-24 94Q-41 110 -36 145" stroke={coat} strokeWidth="18" fill="none" />
    <circle cx="-36" cy="147" r="9" fill={skin} />
    <path d="M-26 80Q0 66 26 80L36 162Q0 171 -36 162Z" transform={child ? 'translate(0 -7) scale(1.35 1.17)' : undefined}
      fill={coat} stroke={ink} strokeWidth="3" />
    <path d="M0 79V130" stroke={cream} strokeWidth="16" />
    {[88,104,120].map(cy => <path key={cy} transform={`translate(0 ${cy})`} d="M0 -7L6 0L0 7L-6 0Z" fill="#ae3326" />)}
    <path d="M-31 153Q0 160 31 153" fill="none" stroke={gold} strokeWidth="5" strokeDasharray="5 6" />
    <g transform={child ? 'translate(0 -28) scale(1.36)' : undefined}><Head who={who} /></g>
    <path d={`M26 94L${dx} ${dy}`} stroke={ink} strokeWidth="21" />
    <path d={`M26 94L${dx} ${dy}`} stroke={coat} strokeWidth="17" />
    <circle cx={dx} cy={dy} r="9" fill={skin} />
    {pose === 'wave' && <path d="M54 55L50 40M59 55L60 37M64 55L70 41" stroke={skin} strokeWidth="5" />}
    {pose === 'point' && <path d="M80 104h15" stroke={skin} strokeWidth="7" />}
  </g>;
}

function Camera({ x = 26, y = 166, scale = 1 }: { x?: number; y?: number; scale?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`} stroke={cream} strokeWidth="2">
    <path fill={ink} d="M-18 12V-10H-9L-6 -15H6L10 -10H18V12Z" />
    <circle r="7" fill="#467483" /><circle cx="2" cy="-2" r="2" fill={cream} />
  </g>;
}
function Cat({ x, y, size = 1, jump }: { x: number; y: number; size?: number; jump?: boolean }) {
  return <g transform={`translate(${x} ${y}) scale(${size}) rotate(${jump ? 58 : 0})`} fill="#e98232" stroke={ink} strokeWidth="2.8">
    <path d="M7 -6C53 5 21 -34 40 -42" fill="none" strokeWidth="10" />
    <path d="M7 -6C53 5 21 -34 40 -42" fill="none" stroke="#ec8a30" strokeWidth="5" />
    <path d="M-12 -2Q-8 -44 6 -37Q21 -34 21 -2Z" />
    <path d="M-9 -4L-6 -21L-1 -5L4 -21L7 -4" fill={cream} />
    <path d="M-21 -48L-22 -63L-10 -54Q-7 -56 1 -54L11 -63L12 -47C22 -24 -34 -24 -21 -48Z" />
    <path d="M-9 -41L-5 -37L-2 -41" fill={cream} />
    <path d="M-13 -45h.1M2 -45h.1" strokeWidth="5" />
    <path d="M-20 -41l-10 -3M-20 -37l-11 2M10 -41l12 -3M10 -37l10 2" strokeWidth="1.7" />
  </g>;
}
function Bench({ x, y, chair }: { x: number; y: number; chair?: boolean }) {
  const width = chair ? 74 : 135;
  return <g transform={`translate(${x} ${y})`} fill="#bc5934" stroke={ink} strokeWidth="3">
    {[9,width - 9].map(left => <path key={left} d={`M${left} 0v-83`} strokeWidth="7" />)}
    {[-80,-62,-41].map(top => <rect key={top} width={width} height="14" y={top} rx="3" />)}
  </g>;
}
function Glass({ x, y, water, size = 1 }: { x: number; y: number; water?: boolean; size?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${size})`} stroke={ink} strokeWidth="2.6">
    <path d="M-19 -48H19L14 0H-14Z" fill={cream} />
    <path d="M-16 -35H16L12 -2H-12Z" stroke="none" fill={water ? '#259ec4' : '#f6860e'} />
    <path d="M-10 -31L-8 -10" stroke="white" strokeWidth="3" />
    {!water && <><path d="M3 -15L10 -60L23 -66" stroke="#b23126" fill="none" strokeWidth="4" />
      <circle cx="-17" cy="-43" r="10" stroke="#cc5318" fill={gold} /><path d="M-17 -51v16M-25 -43h16" stroke={cream} /></>}
  </g>;
}

function Frame({ alt, children, view = '0 0 400 190' }: { alt: string; children: ReactNode; view?: string }) {
  return <svg className="picture" viewBox={view} role="img" aria-label={alt} strokeLinecap="round" strokeLinejoin="round">{children}</svg>;
}
function Tree({ x, y = 90, scale = 1 }: { x: number; y?: number; scale?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`}>
    <path d="M-8 0L-3 -94L7 -91L9 0Z" fill="#64352c" />
    <path d="M0 -41C-83 -28 -55 -110 -25 -101Q9 -155 33 -94C79 -75 55 -32 0 -41Z" fill="var(--art-deep)" />
    <path d="M0 -25V-86M0 -58L-29 -76M0 -43L33 -65" stroke="#cf9540" strokeWidth="4" fill="none" />
    {[-30,17,35,-14].map((cx,i) => <circle key={cx} cx={cx} cy={i%2 ? -87 : -54} r="5" fill="#ec8142" />)}
  </g>;
}
function Park({ gate }: { gate?: boolean }) {
  return <>
    <circle cx="74" cy="33" r="23" fill="var(--art-glow)" />
    <path d="M0 64Q78 33 181 62T400 44V190H0Z" fill="var(--art-far)" />
    <path d="M0 79Q171 36 400 95V194H0Z" fill="var(--art-hill)" />
    <path d="M213 63Q290 71 203 93Q54 113 20 190H355Q111 130 245 94Q306 66 213 63Z" fill="var(--art-ground)" />
    <Tree x={15} scale={.88} /><Tree x={355} y={112} scale={1.15} />
    <path d="M4 127l6 8 7 -13M324 146l5 8 7 -12M381 155l4 10 8 -13" stroke="#f6bd61" strokeWidth="4" fill="none" />
    {gate && <g fill="none" stroke={ink} strokeWidth="6">
      <path d="M141 100V31Q218 -13 295 31V100M141 44Q219 0 295 44" />
      <path d="M174 35v-8M218 29V16M262 35v-8" stroke={gold} />
      <path d="M141 44L91 56V119L141 99M295 44L340 56V119L295 99" />
    </g>}
  </>;
}

function Arrow({ x, y, flip }: { x: number; y: number; flip?: boolean }) {
  return <g transform={`translate(${x} ${y}) scale(${flip ? -1 : 1} 1)`} fill="#c2331b" stroke={cream} strokeWidth="2">
    <path d="M-62 -6H-23V-15L0 0L-23 15V6H-62Z" />
  </g>;
}

export function Photo({ closeUp = false, point = true }: { closeUp?: boolean; point?: boolean }) {
  return <Frame view={closeUp ? '218 92 141 98' : undefined} alt="Olena in yellow and Marta in green by the camera. A man in blue is under the tree. A cat peeks out from under the bench.">
    <Park /><PersonAt who="Roman" x={304} y={91} size={.46} />
    <PersonAt who="Olena" x={78} /><PersonAt who="Marta" x={172} flip />
    <Bench x={226} y={185} /><Cat x={279} y={185} size={.63} /><Camera />
    {point && !closeUp && <Arrow x={280} y={39} />}
  </Frame>;
}

type ObjectName = Person | 'cat' | 'juice';
function Subject({ subject, far }: { subject: ObjectName; far?: boolean }) {
  const x = far ? 304 : 113, y = far ? 102 : 174;
  if (subject === 'cat') return <Cat x={x} y={y} size={far ? .77 : 2.15} />;
  if (subject === 'juice') return <>
    <path d={far ? 'M268 76H340M278 80V103M330 80V103' : 'M53 146H180M68 148V190M164 148V190'}
      stroke={ink} strokeWidth={far ? 6 : 10} fill="none" />
    <Glass x={x} y={y-31} size={far ? .85 : 1.9} />
  </>;
  return <PersonAt x={x} who={subject} y={y} size={far ? .5 : 1} flip={far} />;
}
export function Distance({ near, far, juice, family, point, gate }: {
  near?: ObjectName; far?: ObjectName; juice?: boolean; family?: boolean; point?: 'near' | 'far'; gate?: boolean;
}) {
  return <Frame alt={`By the camera: ${near === 'Friend' ? 'a friend with a cat' : near ?? 'a path'}${juice || family ? ' and juice' : ''}. In the distance: ${far ?? 'trees'}${family ? ' and a cat' : ''}.`}>
    <Park gate={gate} />
    {far && <Subject subject={far} far />}{near && <Subject subject={near} />}
    {juice && <Glass x={147} y={119} size={.75} />}
    {family && <><Cat x={356} y={108} size={.7} /><Glass x={198} y={175} size={1.2} /></>}
    {point === 'far' && <Arrow x={282} y={45} />}{point === 'near' && <Arrow x={148} y={56} flip />}
    {family && point && <text x="219" y="71" fontSize="40" fontWeight="bold" fill={cream} stroke={ink}>?</text>}
    {near === 'Friend' && <Cat x={169} y={179} size={.94} />}
    <Camera />
  </Frame>;
}

export function PortraitCard({ who, distant, call, observers, blurred, vintage }: { who: Person; blurred?: boolean; vintage?: boolean; observers?: boolean; distant?: boolean; call?: boolean }) {
  return <Frame view="0 0 124 120" alt={call ? 'A video call with a friend' : 'Portrait'}>
    {call && <rect x="34" y="3" width="82" height="114" rx="9" fill="var(--art-ground)" />}
    {vintage && <rect x="3" y="3" width="118" height="114" fill="#cfa872" stroke={cream} strokeWidth="6" />}
    <g style={{ filter: blurred ? 'blur(3px)' : vintage ? 'sepia(1)' : undefined }}>
      <PersonAt who={who} x={call ? 77 : 60} y={distant ? 92 : 216} size={distant ? .4 : 1.24} />
    </g>
    {observers && <g>
      <rect x="2" y="70" width="65" height="49" rx="7" stroke={cream} strokeWidth="2" fill={ink} />
      <PersonAt who="Marta" x={17} y={117} size={.28} pose="point" />
      <PersonAt who="Friend" x={51} y={117} size={.26} flip />
    </g>}
    {call && <rect x="34" y="3" width="82" height="114" rx="9" stroke={ink} strokeWidth="6" fill="none" />}
  </Frame>;
}

export function Animal({ whale = false }: { whale?: boolean }) {
  return <Frame view="0 0 152 114" alt={whale ? 'Whale' : 'Cat'}>
    {whale ? <>
      <path d="M0 71q23 -16 53 0t48 0t51 0V120H0Z" fill="#227198" />
      <path d="M10 72Q7 24 48 31Q79 34 92 59Q109 76 123 50Q99 51 98 29Q116 26 126 41Q133 21 148 24Q150 48 134 50C131 110 17 111 10 72Z"
        fill="#346790" stroke={ink} strokeWidth="3" />
      <path d="M13 73Q38 86 65 74Q83 99 108 80Q56 116 13 73Z" fill="#b5ecf1" />
      <circle cx="36" cy="58" r="4" fill={ink} />
      <path d="M46 28Q45 7 28 14M47 29Q51 2 65 13" fill="none" stroke="#fff5d5" strokeWidth="5" />
    </> : <><path d="M0 85H152V114H0Z" fill="var(--art-ground)" /><Cat x={68} y={106} size={1.5} /></>}
  </Frame>;
}

export function Meeting({ phone, first, formal, direct }: { direct?: 'here' | 'there'; phone?: boolean; first?: boolean; formal?: boolean }) {
  if (direct) return <Frame alt={direct === 'here' ? 'Marta addresses Roman at the gate' : 'Marta calls to Roman by the far bench'}>
    <Park gate /><PersonAt who="Marta" x={95} pose="wave" />
    {direct === 'there' && <g transform="translate(248 122) scale(.63)"><Bench x={0} y={0} /></g>}
    <PersonAt who="Roman" x={303} flip size={direct === 'here' ? .92 : .5} y={direct === 'here' ? 170 : 126} />
    <Arrow x={direct === 'here' ? 263 : 275} y={direct === 'here' ? 58 : 76} />
  </Frame>;
  return <Frame alt={formal ? 'A formal introduction across a desk' : phone ? 'Two friends on a split screen at the park gate' : 'Friends meeting at the park gate'}>
    {formal ? <path d="M0 0H400V190H0Z" fill="var(--art-wall)" /> : phone ? <>
      <svg width="200" height="190" viewBox="0 0 400 190" preserveAspectRatio="xMidYMid slice"><Park gate /></svg>
      <svg x="200" width="200" height="190" viewBox="0 0 400 190" preserveAspectRatio="xMidYMid slice">
        <g transform="translate(400 0) scale(-1 1)"><Park gate /></g>
      </svg>
    </> : <Park gate />}
    <PersonAt who={first ? 'Olena' : 'Marta'} x={95} pose={phone ? 'look' : 'wave'} />
    {first && <PersonAt who="Marta" x={201} y={143} size={.8} />}
    <PersonAt who={formal ? 'Dad' : 'Roman'} x={309} flip pose={formal ? 'rest' : phone ? 'look' : 'wave'} />
    {formal && <><path d="M26 126H374V191H26Z" fill="#8f462b" /><path d="M124 126L141 101H260L275 126Z" fill={cream} /></>}
    {phone && <>
      <rect x="112" y="22" width="13" height="28" rx="3" fill={ink} />
      <rect x="279" y="22" width="13" height="28" rx="3" fill={ink} />
      <path d="M200 0V190" stroke={ink} strokeWidth="6" />
      <rect x="5" y="5" width="390" height="180" rx="15" fill="none" stroke={ink} strokeWidth="10" />
      <circle cx="200" cy="153" r="23" fill="#bd4021" />
      <path d="M185 156Q200 143 215 156" stroke={cream} strokeWidth="7" fill="none" />
    </>}
  </Frame>;
}

export function Mystery({ kind, reveal = false }: { kind: 'child' | 'cat' | 'door' | 'who' | 'where' | 'photo'; reveal?: boolean }) {
  if (kind === 'who') return <Frame view="0 0 124 120" alt="A silhouette">
    <circle cx="62" cy="41" r="32" fill={ink} /><path d="M6 121Q62 14 118 121" fill={ink} />
    <text x="46" y="64" fontSize="63" fontWeight="bold" fill={cream}>?</text>
  </Frame>;
  if (kind === 'door') return <Frame alt={reveal ? 'The door opens to the woman in yellow.' : 'Someone knocks. Only the man by the window can see outside.'}>
    <path d="M0 0H400V190H0Z" fill="var(--art-wall)" />
    <path d="M137 182V16H244V182Z" fill={reveal ? 'var(--art-sky)' : '#984128'} stroke={ink} strokeWidth="8" />
    <rect x="266" y="25" width="92" height="82" fill="var(--art-sky)" stroke="#743a29" strokeWidth="8" />
    {reveal ? <><PersonAt who="Olena" x={190} y={178} size={.91} /><path d="M245 15L300 2V190L245 181Z" fill="#934822" /></> :
      <><PersonAt who="Olena" x={312} y={141} size={.65} />
        <path d="M258 104H365V150H258Z" fill="var(--art-wall)" />
        <circle cx="222" cy="107" r="6" fill={gold} />
        <path d="M155 51L173 76M168 43L181 63M150 76L166 84" stroke={gold} strokeWidth="5" /></>}
    <PersonAt who="Marta" x={73} /><PersonAt who="Roman" x={348} flip size={.79} />
  </Frame>;
  if (kind === 'cat' || kind === 'where') return <Frame alt={kind === 'where' ? 'An empty bench' : reveal ? 'A cat comes out from behind the bench' : 'Two ears and a tail behind the bench'}>
    <Park />
    {kind === 'cat' && !reveal && <><path d="M142 60V31L165 46H186L202 31V60" fill="#e98232" stroke={ink} strokeWidth="3" /><path d="M224 121Q264 109 268 59" stroke="#d57228" strokeWidth="13" fill="none" /></>}
    <Bench x={114} y={134} />
    {reveal && <Cat x={278} y={179} size={1.48} />}
    {kind === 'where' && <text x="262" y="92" fill={cream} stroke={ink} strokeWidth="2" fontSize="82" fontWeight="bold">?</text>}
  </Frame>;
  return <Frame alt={kind === 'photo' ? 'A friend shows a photograph.' : 'An old picture of a boy in an oversized blue shirt'}>
    <Park /><PersonAt who={kind === 'photo' ? 'Friend' : 'Marta'} x={62} pose="point" />
    <rect x="127" y="8" width="117" height="175" rx="10" stroke={ink} fill={cream} strokeWidth="8" />
    {kind === 'child' && <path d="M167 14h34" stroke={ink} strokeWidth="6" />}
    <PersonAt who={kind === 'photo' ? 'Dad' : 'Roman'} x={184} y={165} size={.81} child={kind === 'child'} />
    {kind === 'child' && <PersonAt who={reveal ? 'Roman' : 'Olena'} x={324} flip />}
  </Frame>;
}

export function Search({ guest }: { guest?: 'Marta' | 'You' }) {
  return <Frame alt={guest ? 'Olena looks for juice. A glass is beside her partner.' : 'Roman looks by the bench. Marta points towards the distant cat.'}>
    <Park />
    {!guest && <><Bench x={8} y={175} /><Cat x={341} y={103} size={.8} /></>}
    <PersonAt who={guest ? 'Olena' : 'Roman'} x={guest ? 85 : 130} pose="look" />
    <PersonAt who={guest ?? 'Marta'} x={guest ? 300 : 230} pose="point" flip={!!guest} />
    {guest === 'You' && <rect x="248" y="6" width="100" height="174" rx="14" fill="none" stroke="#ea701f" strokeWidth="6" />}
    <Glass x={guest ? 217 : 193} y={140} />
    {!guest && <path d="M248 52L319 76" stroke={cream} strokeWidth="3" strokeDasharray="5 6" />}
  </Frame>;
}

export function Snapshot({ stage }: { stage: 0 | 1 | 2 | 3 }) {
  return <Frame view="0 0 268 190" alt={['Roman sets the camera', 'A camera aimed at a cat', 'The cat jumps', 'Only the tail is in the photo'][stage]}>
    <Park />
    <PersonAt who={stage === 3 ? 'Marta' : 'Roman'} x={48} pose="point" />
    {stage !== 3 && <Camera x={96} y={71} scale={1.3} />}
    {stage > 0 && <Bench chair x={137} y={172} />}
    {stage === 0 ? <path d="M96 98L60 188M96 98L133 188M96 98V188" stroke={ink} strokeWidth="6" /> : stage === 3 ? <><path d="M280 143Q217 134 247 103" fill="none" stroke="#ce5a1d" strokeWidth="12" />
      <path d="M111 90L224 119" stroke={cream} strokeDasharray="5 6" strokeWidth="4" /></> :
      <Cat x={stage === 1 ? 171 : 218} y={stage === 1 ? 131 : 116} jump={stage === 2} />}
  </Frame>;
}

type Food = 'water' | 'coffee' | 'cheese' | 'soup';
function FoodItem({ item }: { item: Food }) {
  if (item === 'water') return <Glass water x={50} y={84} size={1.38} />;
  if (item === 'cheese') return <g fill="#e69920" stroke={ink} strokeWidth="2">
    <ellipse cx="50" cy="73" rx="48" ry="19" fill={cream} />
    <path d="M9 49L52 20L91 42V77L9 85Z" /><path d="M9 49L52 20L91 42Z" fill="#ffe18b" />
    <g fill="#c06521" stroke="none"><circle cx="30" cy="67" r="7" /><circle cx="55" cy="55" r="5" /><circle cx="71" cy="67" r="6" /></g>
  </g>;
  const soup = item === 'soup';
  return <g stroke={ink} strokeWidth="2.5">
    {soup ? <path d="M7 47Q19 130 93 47Z" fill="#dc4931" /> :
      <><circle cx="76" cy="54" r="14" fill="none" strokeWidth="6" /><path d="M16 40H74L67 78Q45 86 24 78Z" fill={cream} /></>}
    <ellipse cx={soup ? 50 : 45} cy={soup ? 47 : 40} rx={soup ? 43 : 29} ry="9" fill={soup ? gold : '#6e3720'} />
    {soup && <path d="M48 50L83 17M28 42L35 48M61 49H68" strokeWidth="5" stroke="#336351" />}
    <path d="M36 29q8 -7 0 -18M50 29q8 -7 0 -18" stroke={cream} strokeWidth="4" fill="none" />
  </g>;
}
function Building({ metro }: { metro?: boolean }) {
  return metro ? <>
    <path d="M0 24Q49 -19 100 24V91H0Z" fill="#415560" />
    <path d="M0 99L24 74H72L95 99" stroke={ink} fill="#687c81" strokeWidth="5" />
    <rect x="11" y="9" width="74" height="73" rx="15" fill="#2265a2" stroke={ink} strokeWidth="3" />
    <path d="M20 24H75V51H20Z" fill={cream} /><path d="M48 22V54" stroke={ink} strokeWidth="4" />
    <circle cx="28" cy="66" r="6" fill={gold} /><circle cx="68" cy="66" r="6" fill={gold} />
  </> : <>
    <path d="M6 29H94V94H6Z" fill="#fbe1af" stroke={ink} strokeWidth="3" />
    <path d="M10 33V90M90 33V90" stroke={cream} strokeWidth="9" /><path d="M5 8H95L99 33H1Z" fill="#b73028" />
    <path d="M24 9L21 33M50 9V33M76 9L79 33" stroke={cream} strokeWidth="10" />
    <PersonAt who="Ivan" x={68} size={.35} y={92} flip pose="point" />
    <path d="M61 62H77L80 78H59Z" fill={cream} />
    <path d="M8 67H54M30 68V93M17 93H44" stroke={ink} strokeWidth="4" fill="none" />
    <path d="M16 58H38Q34 73 16 58" fill="#b33029" />
  </>;
}

export function Tile({ item }: { item: Food | 'metro' | 'theatre' | 'restaurant' | 'park' }) {
  if (item === 'park') return <Frame view="0 0 190 190" alt="Park"><Park /><Tree x={153} y={92} scale={.7} /><Bench x={28} y={173} /></Frame>;
  return <Frame view="0 0 100 100" alt={item}>
    {item === 'theatre' ? <>
      <path d="M0 0H100V100H0Z" fill={ink} /><path d="M0 0H100V100L74 92L85 52Q64 41 50 16Q36 41 15 52L26 92L0 100Z" fill="#be392d" />
      <path d="M0 52H16M84 52H100M0 94H100" stroke={gold} strokeWidth="6" />
    </> : item === 'metro' || item === 'restaurant' ? <Building metro={item === 'metro'} /> : <FoodItem item={item} />}
  </Frame>;
}
export function TableScene({ square = false }: { square?: boolean }) {
  return <Frame alt={square ? 'A restaurant nearby, a metro station across the square' : 'Water, coffee, cheese and soup on a table'}>
    {square ? <><Park /><g transform="translate(40 14) scale(1.7)"><Building /></g>
      <g transform="translate(275 10) scale(.8)"><Building metro /></g><Camera /></> :
      <><path d="M0 88H400V190H0Z" fill="#a45731" />
        {(['water','coffee','cheese','soup'] as const).map((item,i) => <g key={item} transform={`translate(${i * 98} 22)`}><FoodItem item={item} /></g>)}</>}
  </Frame>;
}

export function Drinks({ waterFirst }: { waterFirst: boolean }) {
  return <Frame alt={waterFirst ? 'Water nearby, coffee far away' : 'Coffee nearby, water far away'}>
    <Park />
    <path d="M25 129H194V190H25Z M251 70H355V109H251Z" fill="#aa5329" stroke={ink} strokeWidth="4" />
    <g transform="translate(46 22) scale(1.38)"><FoodItem item={waterFirst ? 'water' : 'coffee'} /></g>
    <g transform="translate(261 6) scale(.8)"><FoodItem item={waterFirst ? 'coffee' : 'water'} /></g>
    <Camera />
  </Frame>;
}

export function Crowd() {
  return <Frame alt="Marta calls. Roman waves from behind a crowd in the square.">
    <Park /><PersonAt who="Roman" x={302} y={111} size={.65} flip pose="wave" />
    <PersonAt who="Vira" x={196} y={133} size={.6} /><PersonAt who="Ivan" x={248} y={162} size={.64} />
    <PersonAt who="Pavlo" x={332} y={176} size={.56} />
    <PersonAt who="Marta" x={86} pose="look" />
    <rect x="104" y="12" width="13" height="27" rx="4" fill={ink} />
  </Frame>;
}

export function Town({ view = 'metro' }: { view?: 'metro' | 'friend' | 'olena' | 'group' }) {
  const away = view === 'metro';
  const group = view === 'group';
  return <Frame alt={away ? 'The metro exit nearby. A friend waves across the square by a restaurant.' :
    group ? 'Roman and a friend by the restaurant. Olena and the metro are across the square.' :
    view === 'friend' ? 'A friend waving beside the restaurant' : 'A woman in yellow across the square'}>
    <path d="M0 53H400V190H0Z" fill="#dfb880" />
    <path d="M0 91H400M0 130H400M220 53L64 190M260 53L355 190" stroke="#fbe0ad" strokeWidth="4" />
    <Tree x={210} y={72} scale={.65} />
    <g transform="translate(268 6) scale(.8)"><Building metro={!away} /></g>
    <g transform="translate(8 7) scale(1.46)"><Building metro={away} /></g>
    <PersonAt who="Olena" x={251} y={94} size={.5} flip />
    {away ? <PersonAt who="Friend" x={335} y={105} size={.45} pose="wave" /> :
      <PersonAt who="Friend" x={166} y={177} size={.84} pose={group ? 'rest' : 'wave'} />}
    {group && <PersonAt who="Roman" x={340} y={184} size={.87} flip />}
    {view === 'olena' && <Arrow x={232} y={24} />}
    <Camera />
  </Frame>;
}
