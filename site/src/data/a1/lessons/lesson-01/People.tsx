import type { ReactNode } from 'react';
import { NarratorSign } from '../../../../trail-post/lesson/Speech';

// The colours and stitched diamonds follow the course street illustration.
const looks = {
  Marta: ['#bf4027', '#713021', 'long'],
  Oleh: ['#176756', '#362325', 'short'],
  Pharmacist: ['#fbf5dc', '#4b4c4a', 'glasses'],
  Friend: ['#245d94', '#853d21', 'cap'],
  Bookseller: ['#7a3d66', '#312328', 'bun'],
  Visitor: ['#be571c', '#512821', 'glasses'],
  Daughter: ['#375895', '#43252b', 'long'],
  Son: ['#a93932', '#b3662c', 'short'],
  Mom: ['#12675c', '#6c3324', 'bun'],
  Dad: ['#814058', '#50403b', 'beard'],
} as const;
export type Person = keyof typeof looks;
type Pose = 'wave' | 'point' | 'across' | 'hug' | 'nod' | 'stand';
const ink = '#39272a', skin = '#f6bc89', gold = '#ffbe49';

export function Figure({ person, pose = 'stand' }: { person: Person; pose?: Pose }) {
  const [coat, hair, style] = looks[person];
  const glasses = style === 'glasses' || person === 'Bookseller';
  const arm = { wave: 'M26 94Q49 95 59 55', point: 'M25 92L64 134', across: 'M25 92L82 94', hug: 'M25 94L91 97', nod: 'M25 92L37 139', stand: 'M25 92L37 139' }[pose];
  const [x,y] = { wave: [59,55], point: [64,134], across: [82,94], hug: [91,97], nod: [37,139], stand: [37,139] }[pose];
  return <g strokeLinejoin="round" strokeLinecap="round">
    <path d="M-15 148L-19 215M15 148L18 215" stroke="#213e4c" strokeWidth="19" />
    <path d="M-29 225q0 -22 31 -7v7Zm37 0q0 -22 32 -7v7Z" fill={ink} />
    {style === 'long' && <path d="M-31 34Q0 -8 31 34L36 91H-36Z" fill={hair} />}
    {style === 'bun' && <circle cy="15" r="15" fill={hair} />}
    <path d="M-24 98Q-41 111 -36 145" fill="none" stroke={coat} strokeWidth="18" />
    <circle cx="-36" cy="147" r="9" fill={skin} />
    <path d="M-26 80Q0 66 26 80L36 162Q0 171 -36 162Z" fill={coat} stroke={ink} strokeWidth="3" />
    <path d="M0 79V130" stroke="#fff1cf" strokeWidth="16" />
    {[88,104,120].map(cy => <path key={cy} transform={`translate(0 ${cy})`} d="M0 -7L6 0L0 7L-6 0Z" fill="#b23726" />)}
    <path d="M-31 153Q0 160 31 153" fill="none" stroke={gold} strokeWidth="5" strokeDasharray="5 6" />
    <path d="M0 63V77" stroke={skin} strokeWidth="17" />
    <g transform={pose === 'nod' ? 'rotate(15 0 54)' : undefined}>
      <ellipse cy="41" rx="31" ry="33" fill={hair} />
      <ellipse cy="46" rx="25" ry="28" fill={skin} />
      <path d="M-25 46Q-31 9 2 12Q29 9 26 40Q13 37 8 24Q0 37 -25 46Z" fill={hair} />
      {style === 'beard' && <path d="M-25 44Q0 70 25 46Q24 78 0 78Q-25 78 -25 44Z" fill={hair} />}
      {style === 'cap' && <path d="M-31 30Q-21 -12 23 17L45 28Z" fill={gold} stroke={ink} strokeWidth="3" />}
      {style === 'long' && <g transform="translate(-23 26)" fill={gold}>
        {[0,60,120].map(a => <ellipse key={a} rx="4" ry="12" transform={`rotate(${a})`} />)}<circle r="4" fill="#8d3527" />
      </g>}
      {[-9,14].map(cx => <g key={cx}>
        <circle cx={cx} cy="45" r="3" fill={ink} />
        {glasses && <circle cx={cx} cy="45" r="10" fill="none" stroke={ink} strokeWidth="3" />}
        <ellipse cx={cx} cy="55" rx="5" ry="3" fill="#e38c68" />
      </g>)}
      <path d="M-4 60Q3 67 11 59" stroke={style === 'beard' ? '#fff1cf' : '#983125'} strokeWidth="3" fill="none" />
    </g>
    <path d={arm} fill="none" stroke={ink} strokeWidth="21" />
    <path d={arm} fill="none" stroke={coat} strokeWidth="17" />
    <circle cx={x} cy={y} r="9" fill={skin} />
    {pose === 'wave' && <path d="M54 55L50 40M59 55L60 37M64 55L70 41" stroke={skin} strokeWidth="5" />}
    {pose === 'point' && <path d="M64 134l15 13" stroke={skin} strokeWidth="8" />}
    {pose === 'across' && <path d="M82 94h19" stroke={skin} strokeWidth="8" />}
    {pose === 'nod' && <path d="M50 4Q81 39 55 77L51 53M55 77L79 71" fill="none" stroke="#812715" strokeWidth="9" strokeLinecap="round" />}
  </g>;
}

export function Portrait({ person }: { person: Person | 'Narrator' }) {
  if (person === 'Narrator') return <NarratorSign />;
  return <svg className="portrait" viewBox="-48 -2 96 96" aria-hidden="true">
    <Figure person={person} />
  </svg>;
}

export function At({ who, x, y = 266, scale = 1, flip, pose }: { who: Person; x: number; y?: number; scale?: number; flip?: boolean; pose?: Pose }) {
  return <g transform={`translate(${x} ${y}) scale(${flip ? -scale : scale} ${scale}) translate(0 -225)`}><Figure person={who} pose={pose} /></g>;
}

function View({ alt, children, street = false }: { alt: string; children: ReactNode; street?: boolean }) {
  return <svg className={street ? 'picture street' : 'picture'} viewBox="0 0 640 290" role="img" aria-label={alt}>{children}</svg>;
}

export function Friends({ men = false }: { men?: boolean }) {
  return <View street alt={men ? "Two friends wave in the street." : "Marta waves and smiles on the street."}>
    <At who={men ? "Friend" : "Marta"} x={men ? 224 : 320} pose="wave" />
    {men && <At who="Oleh" x={412} flip pose="wave" />}
  </View>;
}

export function Indoors({ shop = false, solo = false }: { shop?: boolean; solo?: boolean }) {
  return <View alt={solo ? 'Oleh sits with a blank name card.' : shop ? 'A visitor greets a bookseller behind the counter.' : 'Marta and Oleh meet for the first time in class.'}>
    <path fill="var(--art-wall)" d="M0 0H640V290H0Z" />
    <path fill="var(--art-ground)" d="M0 229H640V290H0Z" />
    <path fill="var(--art-window)" stroke="#783521" strokeWidth="12" d="M40 232V44Q128 -4 218 44V232Z" />
    <path fill="none" stroke="#783521" strokeWidth="7" d="M130 28V229M42 96H218" />
    {shop ? [28,99,170].map(y => <g key={y} transform={`translate(352 ${y})`}>
      <path d="M-9 49H265" stroke="#783521" strokeWidth="11" />
      {Array.from({ length: 14 }, (_, i) => <g key={i} transform={`translate(${i * 19} 43) scale(1 -1)`}>
        <rect width="17" height={32 + i % 3 * 6} fill={['#9b3422','#296264','#224c7c','#db7f22'][i%4]} />
        <path d="M3 9h11M3 15h11" stroke="#ffd588" strokeWidth="3" />
      </g>)}
    </g>) : <rect x="290" y="28" width="302" height="143" fill="#275f54" stroke="#884727" strokeWidth="9" />}
    {!solo && <At who={shop ? 'Visitor' : 'Marta'} x={203} pose="wave" />}
    <At who={shop ? 'Bookseller' : 'Oleh'} x={solo ? 320 : 449} flip />
    {shop ? <path d="M343 187H640V265H343Z" fill="#b4572b" stroke="#743922" strokeWidth="10" /> :
      <g><path d="M48 174H598V290H48Z" fill="#ad5928" stroke="#743922" strokeWidth="10" />
        {(solo ? [239] : [122,368]).map(x => <rect key={x} x={x} y="187" width="162" height="65" fill="#fff3cf" />)}
      </g>}
  </View>;
}

export function Cinema() {
  return <View alt="Marta meets a friend outside the cinema in the evening.">
    <path d="M0 0H640V290H0Z" fill="#19264c" />
    <path d="M0 230L640 214V290H0Z" fill="#5c5770" />
    <path d="M56 19A38 38 0 1 0 97 71Q38 70 56 19" fill="#ffe2a0" />
    <path d="M381 62H600V249H381Z" fill="#9e3734" />
    <path d="M405 110H576V244H405Z" fill="#4a3041" stroke="#f8a149" strokeWidth="9" />
    <path d="M490 112V244" stroke="#f8a149" strokeWidth="7" />
    <path d="M358 23H623V97H358Z" fill="#fab94e" />
    {Array.from({ length: 10 }, (_, i) => <circle key={i} cx={369 + 27 * i} cy="84" r="6" fill="#fffadc" />)}
    <path d="M442 34h65v37h-65ZM512 50l27-15v35Z" fill="#513348" />
    <At who="Marta" x={144} pose="wave" />
    <At who="Friend" x={309} flip pose="wave" />
  </View>;
}

export function Pharmacy() {
  return <View alt="At noon a pharmacist greets a visitor.">
    <path d="M0 0H640V290H0Z" fill="var(--art-wall)" />
    <path d="M52 62H144M98 16V108" stroke="#097849" strokeWidth="34" />
    <circle cx="554" cy="68" r="48" stroke={ink} strokeWidth="6" fill="#fffadc" />
    <path d="M554 69V30" stroke={ink} strokeWidth="7" />
    <text x="554" y="95" fontSize="22" textAnchor="middle" fill={ink}>12:00</text>
    <At who="Visitor" x={204} />
    <At who="Pharmacist" x={404} flip pose="wave" />
    <path d="M315 186H640V290H315Z" fill="#256858" />
    {[464,506,552].map(x => <g key={x} transform={`translate(${x} 137)`}>
      <rect width="31" height="48" fill="#fff3cf" /><rect width="31" height="12" y="14" fill="#da562e" />
    </g>)}
  </View>;
}

export function Garden({ far = 'Dad', hug = false, poppy, siblings, tree, son, phone }: {
  far?: 'Mom' | 'Dad'; hug?: boolean; poppy?: 'near' | 'far'; siblings?: boolean; tree?: boolean; son?: boolean; phone?: boolean;
}) {
  const close = far === 'Dad' ? 'Mom' : 'Dad';
  return <View alt={phone ? 'The daughter calls her brother, who is beside both parents.' :
    son ? `${close} stands beside the son. ${far} is farther away.` : poppy ? `The daughter points to a poppy ${poppy === 'near' ? 'at her feet' : 'across the path'}.` :
    hug ? 'A daughter hugs her mom.' : `${close} stands beside the daughter. ${far} is farther away, by the tree.`}>
    <path d="M0 136Q111 42 310 116Q483 40 640 92V290H0Z" fill="var(--art-hill)" />
    <path d="M0 186Q209 148 368 182T640 164V290H0Z" fill="#74913f" />
    <path d="M200 290L446 121H488L397 290Z" fill="#edbc75" />
    <path d="M560 131V45" stroke="#763c2a" strokeWidth="17" />
    <path d="M560 102C405 71 540 -55 580 11Q689 87 560 102Z" fill="#19594a" />
    <path d="M521 44L547 73M604 46L578 73" fill="none" stroke="#84a149" strokeWidth="6" />
    {phone ? <>
      <At who="Daughter" x={98} />
      <path d="M131 115Q136 162 150 175" stroke="#375895" strokeWidth="20" />
      <rect x="121" y="72" width="18" height="47" rx="6" fill={ink} />
      <path d="M151 95H296" stroke={ink} strokeWidth="5" strokeDasharray="9 13" />
      <At who="Son" x={350} flip /><At who="Mom" x={455} flip /><At who="Dad" x={547} flip />
    </> : son ? <>
      <At who={far} x={438} y={134} scale={.49} flip /><At who={close} x={96} />
      <At who="Son" x={198} pose={poppy === 'near' ? 'point' : poppy === 'far' ? 'across' : 'stand'} />
      <path d="M225 77L243 49Q243 19 274 19H319Q348 19 348 44Q348 68 319 68H258Z"
        fill="#fffdf4" stroke={ink} strokeWidth="4" strokeLinejoin="round" />
      {[275, 295, 315].map(x => <circle key={x} cx={x} cy="44" r="5" fill={ink} />)}
      {poppy && <g transform={poppy === 'near' ? 'translate(295 252) scale(.6)' : 'translate(526 170) scale(.36)'}><Poppy /></g>}
    </> : poppy ? <>
      <At who="Daughter" x={155} pose={poppy === 'near' ? 'point' : 'across'} />
      <g transform={poppy === 'near' ? 'translate(255 249) scale(.6)' : 'translate(526 170) scale(.36)'}><Poppy /></g>
    </> : <>
      {!hug && <At who={far} x={485} y={134} scale={.49} flip />}
      <At who={close} x={hug ? 354 : 123} />
      <At who="Daughter" x={hug ? 281 : tree ? 308 : 234} scale={.92} flip={!hug} pose={hug ? 'hug' : 'stand'} />
      {siblings && <At who="Son" x={tree ? 52 : 323} scale={.96} />}
      {tree && <g>
        <path d="M217 285L211 52" stroke="#783521" strokeWidth="57" />
        <path d="M211 115Q100 111 126 36Q148 -10 179 3Q258 -33 298 30Q332 105 211 115" fill="#1a634f" />
      </g>}
    </>}
  </View>;
}

function Poppy() {
  return <>
    <path d="M0 24V-68" fill="none" stroke="#143f35" strokeWidth="9" />
    <path d="M0 11Q-65 -43 -40 -32L0 -12Q11 -48 43 -51L26 -19Z" fill="#195644" />
    <g transform="translate(0 -80)">
      {[0,90,180,270].map(a => <path key={a} d="M0 0Q-66 -49 -31 -58L-6 -54L11 -62Q62 -60 0 0Z" transform={`rotate(${a})`} fill="#d83b20" stroke="#9e281d" strokeWidth="3" />)}
      <circle r="19" fill={ink} /><circle r="10" fill={gold} />
    </g>
  </>;
}

export function Tile({ subject }: { subject: 'Mom' | 'Dad' | 'Yes' | 'Here' | 'Poppy' | 'Eye' | 'Cocoa' }) {
  if (subject === 'Eye') return <svg className="picture tile" viewBox="-115 0 230 195" role="img" lang="uk" aria-label="Людське око.">
    <path d="M-115 0H115V195H-115Z" fill={skin} />
    <path d="M-105 49Q-39 -8 75 29Q88 34 80 46Q75 52 63 47Q-18 17 -105 49Z" fill="#72392a" />
    <path d="M-88 110Q-15 24 87 108Q5 184 -88 110Z" fill="#fffdf3" stroke={ink} strokeWidth="5" />
    <circle cy="103" r="37" fill="#21887f" stroke={ink} strokeWidth="5" />
    <path d="M-29 111Q0 136 29 111Q1 158 -29 111Z" fill="#75cfb6" />
    <circle cy="102" r="21" fill={ink} />
    <circle cx="-10" cy="90" r="9" fill="#fffdf3" />
    <circle cx="10" cy="110" r="4" fill="#fffdf3" />
    <path d="M-88 110Q-15 24 87 108M-66 89L-81 73M-45 77L-54 57M-22 70L-26 52"
      stroke={ink} strokeWidth="8" fill="none" strokeLinecap="round" />
    <path d="M-51 152Q-16 171 19 161" stroke="#ca7753" fill="none" strokeWidth="6" strokeLinecap="round" />
  </svg>;
  return <svg className="picture tile" viewBox="-115 0 230 195" role="img" aria-label={subject}>
    <path d="M-115 127Q-5 104 115 131V200H-115Z" fill="var(--art-ground)" />
    {subject === 'Poppy' ? <g transform="translate(0 154)"><Poppy /></g> :
      subject === 'Cocoa' ? <>
        <path d="M43 69Q120 66 61 128H42" fill="none" stroke={ink} strokeWidth="19" />
        <path d="M-73 66H54L44 149Q-7 179 -63 149Z" fill="#fff3d4" stroke={ink} strokeWidth="5" />
        <ellipse cx="-9" cy="66" rx="64" ry="11" fill="#733d2c" stroke={ink} strokeWidth="5" />
        <path d="M-24 46q10 -12 0 -31M3 45q10 -16 0 -26" stroke="#fff5df" strokeWidth="7" fill="none" />
        <path d="M-65 99H47M-64 123H46" stroke="#b53b22" strokeWidth="6" />
        <path d="M-58 111H44" stroke="#b53b22" strokeWidth="9" strokeDasharray="10 8" />
      </> : <At who={subject === 'Mom' || subject === 'Dad' ? subject : 'Daughter'} x={-10} y={186} scale={.77} pose={subject === 'Yes' ? 'nod' : subject === 'Here' ? 'point' : 'stand'} />}
    {subject === 'Here' && <ellipse cx="65" cy="151" rx="23" ry="9" fill="#f3c147" stroke="#812715" strokeWidth="5" />}
  </svg>;
}
