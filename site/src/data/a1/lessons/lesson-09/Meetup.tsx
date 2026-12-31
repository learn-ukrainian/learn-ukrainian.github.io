import type { ReactNode } from 'react';
import { At, Figure, Tile } from '../lesson-01/People';
import { BlankPad } from '../../../../trail-post/lesson/LetterPractice';
import { Photo, Screen, type Subject } from './Photos';
export { Gallery, Photo } from './Photos';

const ink = '#43272a', milk = '#fff5db', skin = '#f6bc89', blue = '#1c5073';
function Frame({ alt, children, width = 640, height = 290 }: { alt: string; children: ReactNode; width?: number; height?: number }) {
  return <svg className="picture" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={alt}
    strokeLinejoin="round" strokeLinecap="round">{children}</svg>;
}

function Print({ subject, x, y, scale }: { subject: Subject; x: number; y: number; scale: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`}>
    <rect x="-15" y="-15" width="330" height="250" fill={milk} stroke="#713920" strokeWidth="9" />
    <svg width="300" height="220" overflow="hidden"><rect width="300" height="220" fill="var(--art-sky)" /><Screen subject={subject} /></svg>
  </g>;
}

function Room({ bare = false }: { bare?: boolean }) {
  return <>
    <path d="M0 0H640V290H0Z" fill="var(--art-wall)" />
    <path d="M0 194H640V290H0Z" fill="var(--art-ground)" />
    <path d="M0 194H640" stroke="#984a2b" strokeWidth="8" />
    {!bare && (['poppy', 'sea', 'city', 'button'] as const).map((subject, i) =>
      <Print key={subject} subject={subject} x={24+i*156} y={28} scale={.4} />)}
  </>;
}

function Paper({ x, y, scale = 1 }: { x: number; y: number; scale?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`}>
    <rect width="150" height="76" rx="8" stroke={ink} strokeWidth="4" fill={milk} />
    <path d="M18 29H133M18 56H133" stroke="#63939f" strokeWidth="4" />
  </g>;
}

function Tag({ x, y }: { x: number; y: number }) {
  return <g transform={`translate(${x} ${y})`}>
    <rect width="61" height="34" rx="5" fill={milk} stroke={ink} strokeWidth="3" />
    <circle cx="13" cy="16" r="7" fill="#c13d22" /><path d="M26 13H52M26 21H44" stroke={blue} strokeWidth="3" />
  </g>;
}

function Counter() {
  return <>
    <path d="M16 196H624L640 272H0Z" fill="#d98744" stroke="#713921" strokeWidth="6" />
    <path d="M0 272H640V290H0Z" fill="#9b4c29" />
    <Paper x={144} y={204} scale={.79} />
    <path d="M278 251L350 214" stroke={blue} strokeWidth="14" /><path d="M266 257L278 245L284 256Z" fill={ink} />
    <path d="M334 216L340 225" stroke="#ffce76" strokeWidth="6" />
  </>;
}

function Door({ x, y, label, open, small = false }: { x: number; y: number; label: string; open?: string; small?: boolean }) {
  return <g transform={`translate(${x} ${y}) scale(${small ? .64 : 1})`}>
    <rect width="185" height="207" rx="5" fill="#206259" stroke="#663823" strokeWidth="8" />
    <rect x="10" y="12" width="165" height="46" fill={milk} />
    <text x="92" y="45" textAnchor="middle" fill={ink} fontSize={label.length > 7 ? 27 : 32} fontWeight="bold">{label}</text>
    {open && <g>
      <path d="M43 99L92 70L142 99" stroke="#fddc97" strokeWidth="3" fill="none" />
      <rect x="4" y="98" width="177" height="42" fill={milk} />
      <text x="92" y="127" textAnchor="middle" fill={ink} fontSize="24" fontWeight="bold">{open}</text>
    </g>}
    <circle cx="154" cy="164" r="9" fill="#ffc55d" />
  </g>;
}

const desks = {
  welcome: 'Olena, wearing a badge, welcomes Marta. A blank card and a pen lie on the desk. Roman looks at the photos.',
  card: 'Olena holds out a blank two-line card. Marta has left the desk.',
  man: 'A new visitor waits at your desk. The café is on the right, with two other doors across the room.',
  woman: 'A second visitor approaches your desk with her card facing her.',
  pointing: 'The visitor points to the café door on your right.',
  leaving: 'Olena is back at the desk. You hold a photo. Beyond the screens, the subway is across the road.',
};
export function Desk({ scene }: { scene: keyof typeof desks }) {
  const first = scene === 'welcome' || scene === 'card';
  return <Frame alt={desks[scene]}>
    <Room bare={!first} />
    {first ? <>
      <At who={scene === 'welcome' ? 'Friend' : 'Marta'} x={547} y={194} scale={.61} flip pose="point" />
      {scene === 'welcome' && <At who="Marta" x={149} y={279} scale={1.12} pose="wave" />}
      <At who="Bookseller" x={390} y={280} scale={1.16} flip pose={scene === 'card' ? 'across' : 'stand'} />
      <Tag x={347} y={122} />
      <Counter />
      {scene === 'card' && <><Paper x={162} y={88} /><circle cx="301" cy="128" r="10" fill={skin} /></>}
    </> : <>
      <Door x={12} y={52} label="ВИ́ХІД" small /><Door x={143} y={52} label="ТУАЛЕ́Т" small />
      {scene === 'leaving' ? <>
        <path d="M425 8H638V189H425Z" fill="var(--art-sky)" />
        <path d="M425 117H638V187H425Z" fill="#5e5853" /><path d="M430 152H631" stroke={milk} strokeWidth="6" strokeDasharray="28 18" />
        <rect x="452" y="36" width="165" height="66" fill={milk} stroke="#246054" strokeWidth="7" />
        <text x="534" y="81" fontSize="38" textAnchor="middle" fill={ink} fontWeight="bold">МЕТРО́</text>
        <rect x="0" y="114" width="227" height="119" fill="#ae633c" /><Print x={17} y={126} scale={.32} subject="poppy" />
        <At who="Bookseller" x={321} y={268} scale={1.08} pose="wave" /><Tag x={285} y={125} />
      </> : <>
        <Door x={444} y={18} label="КАФЕ́" open="ВІДЧИ́НЕНО" />
        <At who={scene === 'man' ? 'Visitor' : 'Mom'} x={scene === 'woman' ? 294 : 344} y={277}
          scale={scene === 'woman' ? .92 : 1.15} pose={scene === 'pointing' ? 'across' : 'stand'} />
        {scene !== 'man' && <rect x={scene === 'woman' ? 240 : 280} y="151" width="66" height="41" rx="6" fill={milk} stroke={ink} strokeWidth="3" />}
      </>}
      <Counter />
      {scene === 'leaving' ? <><Print subject="city" x={383} y={170} scale={.52} /><path d="M562 290L530 244" stroke={skin} strokeWidth="32" /></> :
        <><Paper x={414} y={210} scale={.68} /><path d="M540 251L593 215" stroke={blue} strokeWidth="11" /></>}
    </>}
  </Frame>;
}

export function BlankCard() {
  return <div className="paper-card blank">
    <div><svg viewBox="-50 0 100 90" aria-hidden="true"><Figure person="Daughter" /></svg><BlankPad /></div>
    <div><Photo subject="city" /><BlankPad /></div>
  </div>;
}

export function Visitor() {
  return <Frame alt="A visitor looks at you, then points to the photo in your hands.">
    <Room />
    {[0,320].map(x => <g key={x} transform={`translate(${x} 0)`}>
      <At who="Pharmacist" x={75} y={264} scale={1.04} pose={x ? 'point' : 'stand'} />
      <Tag x={44} y={135} /><Print subject="city" x={150} y={155} scale={.47} />
      <path d="M255 305L270 250M180 306L166 248" stroke={skin} strokeWidth="29" />
    </g>)}
    <path d="M320 0V290" stroke={milk} strokeWidth="9" />
  </Frame>;
}

export function Phone() {
  return <Frame alt="Roman, in a yellow cap, has a phone to his ear. Emma waves across the crowded gallery.">
    <Room />
    <At who="Friend" x={358} y={228} scale={.9} />
    <rect x="376" y="48" width="22" height="51" rx="6" fill="#19273b" transform="rotate(-13 387 74)" />
    <path d="M385 109L410 124L394 87" stroke="#245d94" strokeWidth="18" fill="none" />
    <circle cx="393" cy="85" r="10" fill={skin} />
    <At who="Visitor" x={203} y={309} scale={1.02} flip /><At who="Mom" x={536} y={342} scale={1.26} flip />
    <At who="Daughter" x={79} y={329} scale={1.28} pose="wave" />
  </Frame>;
}

function PhonePicture({ x, subject }: { x: number; subject: 'friends' | 'Mom' | 'Dad' | 'cat' }) {
  return <g transform={`translate(${x} 0)`}>
    <rect x="-97" y="14" width="194" height="263" rx="22" fill="#203549" stroke={ink} strokeWidth="5" />
    <rect x="-83" y="41" width="166" height="206" rx="10" fill="#a2d4c8" />
    <path d="M-19 28H19M-18 262H18" stroke={milk} strokeWidth="6" />
    {subject === 'friends' ? <>
      <At who="Friend" x={-39} y={235} scale={.77} /><At who="Oleh" x={40} y={235} scale={.77} flip />
    </> : subject === 'cat' ? <g transform="translate(0 136)">
      <path d="M-55 -13L-54 -68L-22 -43Q0 -49 22 -43L54 -68L55 -13Q75 57 0 62Q-75 57 -55 -13Z" fill="#e49142" stroke={ink} strokeWidth="5" />
      <path d="M-10 15H10L0 25Z" fill={ink} />
      {[-1,1].map(n => <g key={n} transform={`scale(${n} 1)`} fill={ink}><circle cx="23" cy="-2" r="6" />
        <path d="M18 25L71 18M18 33L71 44M0 25Q10 41 20 34" stroke={ink} strokeWidth="4" fill="none" /></g>)}
    </g> : <At who={subject} x={0} y={236} scale={.83} />}
  </g>;
}

export function Friends({ pointing = false }: { pointing?: boolean }) {
  return <Frame alt={pointing ? 'Marta points at the man in green in the photo.' : 'Roman shows Emma a photo. The man in green comes over to join them.'} width={pointing ? 425 : 640}>
    <Room />
    {!pointing && <>
      <At who="Friend" x={53} y={243} scale={.79} pose="across" />
      <At who="Daughter" x={279} y={241} scale={.79} flip />
      <g transform="translate(165 47) scale(.71)"><PhonePicture x={0} subject="friends" /></g>
      <path d="M336 0V290" stroke={milk} strokeWidth="9" />
      <At who="Friend" x={388} y={242} scale={.78} />
      <At who="Daughter" x={467} y={259} scale={.85} />
      <At who="Oleh" x={579} y={244} scale={.83} flip pose="wave" />
    </>}
    {pointing && <><PhonePicture x={122} subject="friends" /><At who="Marta" x={309} flip pose="across" />
      <path d="M224 135L175 135" stroke={skin} strokeWidth="14" /></>}
  </Frame>;
}

export function Family() {
  return <Frame alt="Marta shows three photos on her phone to Emma, one after another." height={415}>
    <Room /><At who="Daughter" x={233} y={230} scale={.94} /><At who="Marta" x={403} y={218} scale={.9} flip pose="across" />
    <rect x="300" y="92" width="38" height="62" rx="6" fill={ink} /><rect x="305" y="97" width="28" height="49" fill="#a2d4c8" />
    <rect y="158" width="640" height="257" fill="var(--art-ground)" />
    <g transform="translate(34 148) scale(.93)">
      <PhonePicture x={102} subject="Mom" /><PhonePicture x={308} subject="Dad" /><PhonePicture x={514} subject="cat" />
    </g>
  </Frame>;
}

export function Camera({ scene }: { scene: 'before' | 'hidden' | 'after' }) {
  const before = scene === 'before';
  return <Frame alt={scene === 'hidden' ? 'Emma moves behind the camera. The screen hides the parents.' :
    before ? 'Mom is near Emma and Dad is by the distant window.' : 'Dad is by the camera and Mom is by the window.'}>
    <Room bare />
    <rect x="443" y="16" width="175" height="157" fill="var(--art-window)" stroke="#783521" strokeWidth="10" />
    <path d="M531 19V170M447 79H612" stroke="#783521" strokeWidth="7" />
    {scene !== 'hidden' && <>
      <At who={before ? 'Dad' : 'Mom'} x={514} y={191} scale={.54} flip />
      <At who={before ? 'Mom' : 'Dad'} x={before ? 100 : 138} y={276} scale={1.14} />
      <g fontSize="32" fontWeight="bold" textAnchor="middle" fill={ink}>
        <rect x="22" y="235" width="155" height="46" rx="9" fill={milk} /><rect x="446" y="193" width="142" height="45" rx="9" fill={milk} />
        <text x="99" y="269">{before ? 'Ма́ма' : 'Та́то'}</text><text x="517" y="225">{before ? 'Та́то' : 'Ма́ма'}</text>
      </g>
    </>}
    <rect x={scene === 'hidden' ? 97 : 213} y="13" width={scene === 'hidden' ? 362 : 62} height="240" fill="#935035" stroke="#653524" strokeWidth="6" />
    {scene === 'hidden' && <Print subject="poppy" x={136} y={38} scale={.64} />}
    {!before && <At who="Daughter" x={scene === 'hidden' ? 322 : 248} y={270} scale={.94} pose="point" />}
    <At who="Marta" x={scene === 'hidden' ? 526 : 385} y={260} scale={.91} flip pose={before ? 'point' : 'wave'} />
    <g transform={`translate(${before ? 309 : scene === 'hidden' ? 330 : 206} ${before ? 141 : 178})`}>
      <path d="M0 17L-41 135M0 17L42 135M0 16V134" stroke="#263846" strokeWidth="8" />
      <rect x="-45" y="-26" width="90" height="58" rx="8" fill="#22364c" /><path d="M-21 -23V-36H15V-23" fill="#22364c" />
      <circle r="23" fill="#75b6be" stroke={ink} strokeWidth="6" /><circle r="12" fill="#172635" />
    </g>
  </Frame>;
}

function Jug({ x, y, tilt = false }: { x: number; y: number; tilt?: boolean }) {
  return <g transform={`translate(${x} ${y}) rotate(${tilt ? 32 : 0})`}>
    <path d="M-26 -45Q-78 -53 -42 6H-23" stroke={blue} strokeWidth="9" fill="none" />
    <path d="M-25 -65H46L25 -42Q55 21 29 32H-30Q-45 21 -25 -42Z" fill="#caece2" stroke={blue} strokeWidth="5" />
    <path d="M-26 -21Q0 -17 26 -21Q40 17 24 26H-24Q-40 17 -26 -21" fill="#ec8a16" />
    <path d="M-20 -7L-23 13" stroke="#fff4ba" strokeWidth="5" />
  </g>;
}

function Bread({ x }: { x: number }) {
  return <g transform={`translate(${x} 223)`}>
    {[-25,3,28].map(a => <g key={a} transform={`translate(${a} 0) rotate(${a})`}>
      <rect x="-16" y="-49" width="32" height="56" rx="14" fill="#ffd176" stroke="#8f4927" strokeWidth="4" />
      <path d="M-9 -30L8 -37M-9 -16L8 -23" stroke="#ac5a29" strokeWidth="5" />
    </g>)}
    <path d="M-61 -8H61L44 33H-44Z" fill="#9c4927" stroke={ink} strokeWidth="5" />
    <path d="M-50 2H50M-45 17H45" stroke="#edb455" strokeWidth="7" strokeDasharray="9 5" />
  </g>;
}

export function Cafe({ scene }: { scene: 'meal' | 'empty' | 'full' | 'offer' }) {
  const close = scene === 'empty' || scene === 'full';
  const meal = scene === 'meal';
  const alt = {
    meal: 'Emma has a covered cup. Roman has soup and bread. A jug of juice and a phone are at the far end of the table.',
    empty: 'Roman holds a jug above your nearly empty glass.',
    full: 'Roman offers more, but your glass is almost full.',
    offer: 'You hold the jug. Roman’s glass is nearly empty. Bread is beside you and his phone is far away.',
  };
  return <Frame alt={alt[scene]} width={close ? 340 : 640}>
    <Room bare />
    {meal && <At who="Daughter" x={78} y={273} scale={1.12} />}
    <At who="Friend" x={close ? 81 : meal ? 277 : 403} y={272} scale={1.1} pose={close ? 'across' : 'stand'} />
    <path d="M0 168H640V290H0Z" fill="#c37840" stroke="#774429" strokeWidth="6" />
    <path d="M0 256H640V290H0Z" fill="#fff3cf" /><path d="M0 272H640" stroke="#ba3926" strokeWidth="13" strokeDasharray="12 10" />
    {meal && <>
      <path d="M115 189Q162 186 147 214Q142 226 111 222" stroke={ink} strokeWidth="6" fill="none" />
      <path d="M37 178H119L111 237Q79 249 46 237Z" fill={milk} stroke={ink} strokeWidth="5" />
      <path d="M44 195H115M45 218H113" stroke="#bc3521" strokeWidth="7" />
      <path d="M190 198Q208 285 316 232L333 198Z" fill="#f3e8b6" stroke={ink} strokeWidth="5" />
      <ellipse cx="261" cy="198" rx="71" ry="18" fill="#af3025" stroke={milk} strokeWidth="6" />
      <ellipse cx="265" cy="198" rx="23" ry="9" fill={milk} /><path d="M227 193l8 6M268 195l-9 7M290 195l8 6" stroke="#4a892d" strokeWidth="6" />
      <Bread x={396} /><Jug x={521} y={182} />
    </>}
    {!close && <g transform="translate(568 187) rotate(-17)">
      <rect width="43" height="76" rx="7" fill="#1e303e" /><rect x="5" y="8" width="33" height="55" rx="4" fill="#79b8c2" />
      <circle cx="21" cy="70" r="3" fill={milk} />
    </g>}
    {!meal && <>
      {close ? <path d="M106 126L149 112" stroke={skin} strokeWidth="20" /> : <>
        <Bread x={107} /><path d="M188 307L274 151" stroke={skin} strokeWidth="39" />
      </>}
      <Jug x={close ? 185 : 302} y={118} tilt />
      <g transform={`translate(${close ? 254 : 379} 164)`}>
        <path d="M-39 0H39L27 83H-27Z" fill="#d0ebe1" stroke={blue} strokeWidth="6" />
        <path d={scene === 'full' ? 'M-30 14H30L22 77H-22Z' : 'M-23 67H23L22 77H-22Z'} fill="#ec8a16" />
        <path d="M-21 17L-15 54" stroke={milk} strokeWidth="6" />
      </g>
    </>}
  </Frame>;
}

export function MapPlan() {
  const labels = [
    [143, 57, 'ВИ́ХІД'], [492, 57, 'ТУАЛЕ́Т'], [117, 280, 'ВХІД'], [495, 252, 'КАФЕ́'],
    [154, 461, 'РЕСТОРА́Н'], [492, 461, 'МЕТРО́'],
  ] as const;
  return <Frame height={500} alt="The desk and entrance are beside the café. Across the hall are two doors. Two more places face the hall across the road.">
    <rect width="640" height="500" fill="var(--art-ground)" />
    <path d="M12 19H628V319H12Z" fill={milk} stroke={ink} strokeWidth="9" />
    <path d="M15 90H100M190 90H443M547 90H630M319 19V87M356 318V203H450M533 203H626" stroke={ink} strokeWidth="8" fill="none" />
    <path d="M67 319H167M100 90H190M443 90H547M450 203H533" stroke="#f4b44c" strokeWidth="10" />
    <rect x="200" y="224" width="126" height="50" rx="7" fill="#bd632f" stroke={ink} strokeWidth="4" />
    <Paper x={216} y={232} scale={.42} />
    <path d="M276 264L309 235" stroke={blue} strokeWidth="6" />
    <circle cx="262" cy="191" r="27" fill="#bd4021" /><circle cx="262" cy="191" r="11" fill={milk} />
    <path d="M243 209L262 228L281 209Z" fill="#bd4021" />
    <path d="M0 337H640V396H0Z" fill="#5c5b5e" />
    <path d="M0 366H640" stroke={milk} strokeWidth="6" strokeDasharray="38 24" />
    <path d="M10 410H307V490H10ZM342 410H630V490H342Z" fill={milk} stroke={ink} strokeWidth="6" />
    {labels.map(([x,y,text]) => <text key={text} x={x} y={y+6} fontSize="39" fontWeight="bold" textAnchor="middle" fill={ink}>{text}</text>)}
  </Frame>;
}

export function Signs() {
  return <Frame alt="A notice at the entrance and signs on the café and restaurant doors." height={240}>
    <Room bare />
    <Door x={226} y={16} label="КАФЕ́" open="ВІДЧИ́НЕНО" />
    <Door x={442} y={16} label="РЕСТОРА́Н" open="ЗАЧИ́НЕНО" />
    <Door x={11} y={16} label="ВХІД" />
    <rect x="9" y="95" width="189" height="78" fill="#ffe89a" stroke="#9c3520" strokeWidth="5" />
    <text x="104" y="127" fontSize="26" fill={ink} textAnchor="middle" fontWeight="bold">УВА́ГА!</text>
    <text x="104" y="158" fontSize="23" fill={ink} textAnchor="middle" fontWeight="bold">НЕ КУРИ́ТИ!</text>
  </Frame>;
}

const card = <Frame alt="A blank card" width={166} height={92}><Paper x={8} y={8} /></Frame>;
export const pictures = {
  'Olena at the welcome desk': <Desk scene="card" />,
  'The blank name card': card,
  'The first line of the card': card,
  'The city on the second line of the card': card,
  'The photo of Kyiv': <Photo subject="city" />,
  'The seaside photo': <Photo subject="sea" />,
  'Roman waving across the room': <Frame alt="Roman waving" width={175} height={240}><At who="Friend" x={64} y={231} pose="wave" /></Frame>,
  'The friends on Roman’s phone': <Frame alt="Two friends" width={205}><PhonePicture x={102} subject="friends" /></Frame>,
  'Roman showing you his friend': <Friends />,
  'Mom on Marta’s phone': <Tile subject="Mom" />,
  'Dad on Marta’s phone': <Tile subject="Dad" />,
  'Photo 1': <Photo subject="shop" />,
  'Photo 2': <Photo subject="restaurant" />,
  'Photo 3': <Photo subject="school" />,
  'The two friends together': <Frame alt="Roman and Oleh" width={250} height={240}>
    <At who="Friend" x={61} y={232} /><At who="Oleh" x={188} y={232} flip />
  </Frame>,
};
