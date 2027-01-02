import type { ReactNode } from 'react';
import { At, Portrait as FamilyPortrait, Tile } from '../lesson-01/People';

const ink = '#39272a', skin = '#f6bc89', gold = '#ffbe49', ivory = '#fff2cd';
const looks = {
  Nina: ['#9a3e57', '#492831'],
  Maks: ['#23725c', '#683620'],
  Olena: ['#235da1', '#843c26'],
  Barista: ['#814329', '#39272a'],
  Partner: ['#68717e', '#3e2632'],
  You: ['#177d92', '#453138'],
} as const;
type Person = keyof typeof looks;
type Family = 'Mom' | 'Dad';
type Subject = Person | Family | 'Cat' | 'Juice' | 'Cocoa' | 'Here' | 'Poppy' | 'Village' | 'Cinema' | 'Summer' | 'Price' | 'No' | 'This' | 'Bow' | 'Hatch';

function Head({ who }: { who: Person }) {
  const [, hair] = looks[who];
  return <g>
    {who === 'Olena' && <path d="M-31 34Q0 -8 31 34L40 95H-38Z" fill={hair} />}
    <ellipse cy="41" rx="32" ry="34" fill={hair} />
    {who === 'Nina' && [-1, 1].map(side => <g key={side} fill={hair}>
      {[29, 47, 65].map(y => <circle key={y} cx={side * 27} cy={y} r="15" />)}
    </g>)}
    <ellipse cy="46" rx="25" ry="28" fill={skin} />
    <path d="M-25 46Q-31 9 2 12Q29 9 26 40Q13 37 8 24Q0 37 -25 46Z" fill={hair} />
    {(who === 'Nina' || who === 'Partner') && [-20, -7, 7, 20].map(x =>
      <circle key={x} cx={x} cy={11 + Math.abs(x) / 3} r="12" fill={hair} />)}
    {who === 'Olena' && <g transform="translate(-24 28)" fill="#94def1">
      {[0, 60, 120].map(a => <ellipse key={a} rx="4" ry="10" transform={`rotate(${a})`} />)}
      <circle r="4" fill={gold} />
    </g>}
    {who === 'Barista' && <path d="M-32 31Q-28 -4 18 10L45 26Z" fill={ivory} stroke={ink} strokeWidth="3" />}
    {[-9, 14].map(cx => <g key={cx}>
      <circle cx={cx} cy="45" r="3" fill={ink} />
      {who === 'You' && <circle cx={cx} cy="45" r="10" fill="none" stroke={ink} strokeWidth="3" />}
      <ellipse cx={cx} cy="55" rx="5" ry="3" fill="#e38c68" />
    </g>)}
    <path d="M-4 60Q3 67 11 59" stroke="#983125" strokeWidth="3" fill="none" />
  </g>;
}

export function Portrait({ person }: { person: Person | 'Narrator' }) {
  return person === 'Narrator' ? <FamilyPortrait person={person} /> :
    <svg className={person === 'You' ? 'portrait pupil' : 'portrait'} viewBox="-48 -2 96 96" aria-hidden="true">
      <path d="M-37 95Q-22 60 0 77Q22 60 37 95" fill={looks[person][0]} />
      <Head who={person} />
    </svg>;
}

function PersonAt({ who, x, y = 273, scale = 1, flip, point, hold, bend }: {
  who: Person | Family; x: number; y?: number; scale?: number; flip?: boolean; point?: boolean | 'far'; hold?: boolean; bend?: boolean;
}) {
  if (who === 'Mom' || who === 'Dad') return <At who={who} x={x} y={y} scale={scale} flip={flip} />;
  const [coat] = looks[who];
  const [handX, handY] = point === 'far' ? [103, 71] : point ? [76, 122] : hold ? [85, 105] : [37, 139];
  const arm = hold ? 'M25 92Q46 128 85 105' : `M25 92L${handX} ${handY}`;
  return <g transform={`translate(${x} ${y}) scale(${flip ? -scale : scale} ${scale}) translate(0 -225)`} strokeLinecap="round" strokeLinejoin="round">
    <path d="M-15 148L-19 215M15 148L18 215" stroke="#213e4c" strokeWidth="19" />
    <path d="M-29 225q0 -22 31 -7v7Zm37 0q0 -22 32 -7v7Z" fill={ink} />
    <g transform={bend ? 'rotate(72 0 154)' : undefined}>
      <path d="M-24 98Q-41 111 -36 145" fill="none" stroke={coat} strokeWidth="18" />
      <circle cx="-36" cy="147" r="9" fill={skin} />
      <path d={who === 'Olena' ? 'M-25 80Q0 66 25 80L50 181Q0 192 -50 181Z' : 'M-26 80Q0 66 26 80L36 162Q0 171 -36 162Z'}
        fill={coat} stroke={ink} strokeWidth="3" />
      <path d="M0 79V130" stroke={ivory} strokeWidth="16" />
      {[88, 104, 120].map(cy => <path key={cy} transform={`translate(0 ${cy})`} d="M0 -7L6 0L0 7L-6 0Z" fill="#b23726" />)}
      {who === 'Barista' && <g>
        <path d="M-25 81L-15 109H15L25 81" stroke={ivory} strokeWidth="6" fill="none" />
        <path d="M-17 98H17L28 159H-28Z" fill="#6c3727" stroke={ivory} strokeWidth="3" />
        <path d="M-12 126H12V141Q0 153 -12 141Z" fill="#ac5937" />
      </g>}
      <path d="M-31 153Q0 160 31 153" fill="none" stroke={gold} strokeWidth="5" strokeDasharray="5 6" />
      <path d="M0 63V77" stroke={skin} strokeWidth="17" />
      <Head who={who} />
      <path d={arm} fill="none" stroke={ink} strokeWidth="21" />
      <path d={arm} fill="none" stroke={coat} strokeWidth="17" />
      <circle cx={handX} cy={handY} r="9" fill={skin} />
      {point && <path d={`M${handX} ${handY}l16 ${point === 'far' ? -5 : 9}`} stroke={skin} strokeWidth="8" />}
    </g>
  </g>;
}

function Cat({ x = 0, y = 182, scale = 1 }: { x?: number; y?: number; scale?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`} fill="#ed8527" stroke="#82361e" strokeWidth="4" strokeLinejoin="round">
    <path d="M23 -11Q84 7 71 -47T53 -40Q66 -15 26 -31Z" />
    <path d="M-43 -6Q-57 -21 -16 -101H19Q51 -31 35 -7Z" />
    <path d="M-18 -81Q-43 -23 -12 -6H15Q35 -14 15 -81" fill={ivory} stroke="none" />
    <path d="M-27 -25Q-50 2 -19 -2H-4V-29M25 -25Q47 2 19 -2H4V-29" />
    <path d="M-42 -105L-44 -157L-11 -131Q0 -135 11 -131L44 -157L42 -105Q47 -70 0 -66Q-47 -70 -42 -105Z" />
    <path d="M-37 -141L-34 -118L-19 -128ZM37 -141L34 -118L19 -128Z" fill="#ed967a" stroke="none" />
    <path d="M-11 -130L-8 -119M0 -130V-112M11 -130L8 -119" />
    {[-18, 18].map(cx => <g key={cx}>
      <circle cx={cx} cy="-101" r="8" stroke="none" fill="#b7d974" />
      <ellipse cx={cx} cy="-101" rx="3" ry="7" stroke="none" fill={ink} />
      <ellipse cx={cx / 2} cy="-86" rx="12" ry="10" stroke="none" fill={ivory} />
    </g>)}
    <path d="M-5 -92H5L0 -87Z" fill={ink} />
    <path d="M-9 -81Q0 -78 0 -88Q0 -78 9 -81M-20 -88L-55 -95M-20 -82L-54 -79M20 -88L55 -95M20 -82L54 -79" fill="none" stroke={ink} strokeWidth="2.5" />
  </g>;
}

function Juice({ x = 0, y = 170, scale = 1, empty }: { x?: number; y?: number; scale?: number; empty?: boolean }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`} strokeLinejoin="round">
    <path d="M-52 -132H52L39 0H-39Z" fill="#dcffff" fillOpacity=".45" stroke="#175460" strokeWidth="6" />
    {!empty && <>
      <path d="M-44 -109H44L34 -9H-34Z" fill="#f98610" />
      <ellipse cy="-109" rx="44" ry="7" fill="#ffc840" />
      <path d="M9 -67L30 -151L60 -172" fill="none" stroke="#ad3225" strokeWidth="9" />
      <g transform="translate(-45 -127)" stroke={ivory} strokeWidth="3">
        <circle r="31" fill="#ffa120" stroke="#cf5c10" strokeWidth="6" />
        {[0, 45, 90, 135].map(a => <path key={a} transform={`rotate(${a})`} d="M0 -27V27" />)}
      </g>
    </>}
    <path d="M-32 -88L-26 -34" stroke="white" strokeWidth="8" strokeLinecap="round" />
  </g>;
}

function Cocoa({ x = 0, y = 165, scale = 1 }: { x?: number; y?: number; scale?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale}) translate(0 -165)`}>
    <path d="M43 69Q120 66 61 128H42" fill="none" stroke={ink} strokeWidth="19" />
    <path d="M-73 66H54L44 149Q-7 179 -63 149Z" fill={ivory} stroke={ink} strokeWidth="5" />
    <ellipse cx="-9" cy="66" rx="64" ry="11" fill="#733d2c" stroke={ink} strokeWidth="5" />
    <path d="M-24 46q10 -12 0 -31M3 45q10 -16 0 -26" stroke="white" fill="none" strokeWidth="7" />
    <path d="M-65 99H47M-64 123H46" stroke="#b53b22" strokeWidth="6" />
    <path d="M-58 111H44" stroke="#b53b22" strokeWidth="9" strokeDasharray="10 8" />
  </g>;
}

function Field({ village = false }: { village?: boolean }) {
  return <>
    <circle cx="49" cy="38" r="26" fill="#ffcd47" />
    <path d="M-115 91Q-38 49 24 83T115 63V195H-115Z" fill="var(--art-far)" />
    <path d="M-115 145Q42 63 115 131V195H-115Z" fill="var(--art-hill)" />
    {[-85, -11, 80].map((x, i) => <g key={x} transform={`translate(${x} ${115 + i % 2 * 53})`}>
      <path d="M0 0V-66" stroke="#743922" strokeWidth="9" />
      <ellipse cy="-63" rx="29" ry="40" fill="#176353" />
      <path d="M-16 -75L0 -56L18 -81" fill="none" stroke="#8ab448" strokeWidth="5" />
    </g>)}
    {village && [-63, 45].map((x, i) => <g key={x} transform={`translate(${x} ${95 + i * 31})`}>
      <path d="M-37 0H37V46H-37Z" fill={ivory} />
      <path d="M-47 0L-21 -31H23L47 0Z" fill="#a84024" />
      <path d="M-26 13H-9V31H-26ZM9 13H25V46H9Z" fill="#255363" />
    </g>)}
  </>;
}

export function Photo({ of, crossed, point }: { of: Subject; crossed?: boolean; point?: boolean }) {
  if (of === 'Poppy') return <Tile subject={of} />;
  return <svg className="picture tile" viewBox="-115 0 230 195" role="img" aria-label={(crossed ? 'Crossed out ' : '') + of}>
    <path d="M-115 128Q0 107 115 131V200H-115Z" fill="var(--art-ground)" />
    {(of in looks || of === 'Mom' || of === 'Dad') && <PersonAt who={of as Person | Family} x={0} y={190} scale={.8} />}
    {(of === 'Cat' || of === 'This') && <Cat />}
    {of === 'This' && <path d="M-98 45L-57 75M-80 80L-57 75L-61 52" stroke="#9c201b" strokeWidth="11" fill="none" />}
    {of === 'Here' && <path d="M0 25V156M-55 99L0 156L55 99" stroke="#154876" strokeWidth="19" strokeLinecap="round" fill="none" />}
    {of === 'No' && <g stroke="#ab261c" strokeWidth="18" fill="none"><circle cy="96" r="71" fill={ivory} /><path d="M-50 46L50 146" /></g>}
    {of === 'Juice' && <Juice y={183} scale={.93} />}
    {of === 'Cocoa' && <Cocoa />}
    {point && <g stroke={ink} strokeWidth="4" fill={skin}>
      <path d="M-120 150L-106 111L-94 95L-59 80Q-47 77 -51 90L-72 105L-60 111Q-48 141 -83 153L-97 171Z" />
      <path d="M-115 127L-76 163L-99 198H-116Z" fill="#22745b" />
    </g>}
    {of === 'Bow' && <g fill="none" strokeLinecap="round" strokeLinejoin="round">
      <path d="M-5 17Q119 97 -5 178" stroke="#763c1e" strokeWidth="13" />
      <path d="M-5 17L-76 97L-5 178" stroke={ink} strokeWidth="4" />
      <path d="M-91 97H86" stroke={ink} strokeWidth="7" />
      <path d="M64 77L105 97L64 117L70 97ZM-67 97L-90 80H-68L-45 97L-68 114H-90Z" fill="#b03421" />
    </g>}
    {of === 'Hatch' && <g stroke={ink} strokeWidth="6">
      <path d="M-115 38H115V195H-115Z" fill="#bcb7a5" stroke="none" />
      <ellipse cy="119" rx="94" ry="56" fill="#484c4e" />
      <ellipse cy="119" rx="75" ry="43" fill="#222338" />
      <ellipse cy="60" rx="74" ry="51" fill="#6a8280" />
      {[-1, 0, 1].map(n => <path key={n} d={`M${n * 32} 32v54`} />)}
      <path d="M-61 60H61M-24 115V155M24 115V155M-24 133H24M-24 150H24" stroke={ivory} />
    </g>}
    {of === 'Price' && <>
      <circle className="glass" cx="-48" cy="111" r="63" />
      <circle className="tag" cx="43" cy="130" r="64" />
      <Juice x={-43} scale={.8} />
      <path d="M-12 94H96V169H-12Z" fill={ivory} stroke={ink} strokeWidth="4" />
      <text x="42" y="146" textAnchor="middle" fill={ink} fontSize="48" fontWeight="bold">35</text>
    </>}
    {(of === 'Village' || of === 'Summer') && <Field village={of === 'Village'} />}
    {of === 'Cinema' && <>
      <path d="M-115 0H115V195H-115Z" fill="#302439" />
      <svg x="-90" y="15" width="180" height="100" viewBox="-115 0 230 195" preserveAspectRatio="none">
        <path d="M-115 0H115V195H-115Z" fill="#9ad7d8" /><Field village />
      </svg>
      {[0, 1].map(row => [-90, -30, 30, 90].map(x =>
        <rect key={x} x={x - 26 + row * 20} y={130 + row * 38} width="52" height="62" rx="12" fill="#ba422f" stroke={ink} strokeWidth="4" />))}
    </>}
    {crossed && <path d="M-91 15L91 180M91 15L-91 180" stroke="#a51a1e" strokeWidth="15" />}
  </svg>;
}

function Scene({ alt, children }: { alt: string; children: ReactNode }) {
  return <svg className="picture" viewBox="0 0 600 285" role="img" aria-label={alt}>{children}</svg>;
}

export function Memories() {
  return <Scene alt="Olena shows two album photos, a village and a summer landscape, beside a cinema screen.">
    <path d="M0 0H600V285H0Z" fill="var(--art-wall)" />
    <PersonAt who="Olena" x={55} point />
    <rect x="123" y="106" width="275" height="144" rx="8" fill={ivory} stroke="#833d2c" strokeWidth="6" />
    <path d="M260 108V248" stroke="#bc9762" strokeWidth="4" />
    {(['Village', 'Summer', 'Cinema'] as const).map((of, i) =>
      <g key={of} transform={i === 2 ? 'translate(503 28) scale(.8)' : `translate(${193 + i * 135} 128) scale(.53)`}>
        <svg x="-115" width="230" height="195" viewBox="0 0 230 195">
          <Photo of={of} />
        </svg>
      </g>)}
  </Scene>;
}

export function Chair({ reveal = false }: { reveal?: boolean }) {
  return <Scene alt={reveal ? 'A ginger cat peers out from behind the armchair.' : 'Nina and Maks spot two ginger ears behind an armchair.'}>
    <path d="M0 0H600V285H0Z" fill="var(--art-wall)" />
    <path d="M0 222H600V285H0Z" fill="#c37e4b" />
    <PersonAt who="Nina" x={70} point /><PersonAt who="Maks" x={524} flip />
    <Cat x={reveal ? 421 : 283} y={reveal ? 252 : 197} scale={reveal ? 1 : 1.15} />
    <g fill="#347570" stroke="#163c3b" strokeWidth="6">
      <rect x="194" y="54" width="176" height="200" rx="43" />
      <rect x="170" y="135" width="224" height="123" rx="28" />
      <rect x="205" y="162" width="154" height="53" rx="18" fill="#659585" />
    </g>
    <path d="M215 256V277M350 256V277" stroke={ink} strokeWidth="17" />
    {[236, 282, 328].map(x => <path key={x} d={`M${x} 80l11 15-11 15-11 -15Z`} fill={gold} />)}
  </Scene>;
}

interface YardProps {
  near?: 'Mom' | 'Dad' | 'Cat' | 'Olena';
  far: 'Mom' | 'Dad' | 'Cat' | 'Olena';
  arrows?: boolean;
  cat?: boolean;
  simple?: boolean;
  phone?: boolean;
}
export function Yard({ near, far, arrows, cat, simple, phone }: YardProps) {
  const searching = !simple && (!near || near === 'Cat');
  const subject = (who: NonNullable<YardProps['near']>, close: boolean) => who === 'Cat' ?
    <Cat x={close ? 339 : 523} y={close ? 270 : 159} scale={close ? (simple ? .73 : .54) : .55} /> :
    <PersonAt who={who} x={close ? 312 : 452} y={close ? 270 : 150} scale={close ? .97 : .52} flip />;
  const alt = searching ? (near ? 'Maks spots the cat under the bench. Dad is by the gate.' :
    'Nina looks under the empty bench. Maks points to the cat by the gate.') :
    `${phone ? 'Nina and Maks look at Olena and cocoa on a phone. ' : ''}${near ? near + ' nearby. ' : ''}${far}${cat ? ' and the cat' : ''} by the distant gate.`;
  return <Scene alt={alt}>
    <path d="M0 105Q130 43 244 89T600 60V285H0Z" fill="var(--art-hill)" />
    <path d="M0 180Q270 147 600 176V285H0Z" fill="#8ca54a" />
    <path d="M399 128H453L590 285H352Z" fill="#efbf78" />
    <path d="M348 137V46H568V137M350 81H566M350 129H566" stroke="#733b26" strokeWidth="12" fill="none" />
    {[370, 399, 428, 457, 486, 515, 544].map(x => <path key={x} d={`M${x} 58V132`} stroke="#b86033" strokeWidth="9" />)}
    {far === 'Mom' ? <At who="Mom" pose="wave" x={452} y={150} scale={.52} flip /> : subject(far, false)}
    {cat && subject('Cat', false)}
    {simple && <path d="M35 240L78 194M38 194H78V234" fill="none" stroke="#ffe190" strokeWidth="12" strokeLinecap="round" strokeLinejoin="round" />}
    {searching ? <>
      <g stroke="#733b26" strokeWidth="13">
        <path d="M262 173H434M278 179V268M417 179V268M278 173V121H417V173M278 140H417" fill="none" />
      </g>
      <PersonAt who="Nina" x={141} y={271} scale={.83} bend />
      <PersonAt who="Maks" x={60} point={near ? true : 'far'} />
    </> : <>
      <PersonAt who="Nina" x={simple ? 135 : 65} scale={.96} />
      {!simple && <PersonAt who="Maks" x={176} flip />}
    </>}
    {near && subject(near, true)}
    {arrows && <g stroke={ivory} strokeWidth="11" fill="none" strokeLinecap="round" strokeLinejoin="round">
      <path d="M245 117V204M224 179L245 204L266 179M520 222L550 169M526 174L550 169L556 193" />
    </g>}
    {phone && <g transform="translate(121 196) rotate(8) scale(1.05)">
      <rect x="-47" y="-70" width="94" height="140" rx="17" fill={ink} />
      <path d="M-39 -57H39V55H-39Z" fill={ivory} />
      <g transform="translate(0 -57) scale(.71)"><Head who="Olena" /></g>
      <path d="M-39 1H39" stroke={ink} strokeWidth="4" />
      <Cocoa y={50} scale={.33} />
    </g>}
  </Scene>;
}

export function Table({ window, cocoa, family, reverse }: {
  window?: boolean; cocoa?: boolean; family?: boolean; reverse?: boolean;
}) {
  const alt = family ? 'Mum and juice here, Dad and the cat in the garden.' :
    reverse ? 'A cat here, juice on the windowsill.' :
    window ? 'Juice on the table by the siblings, a cat on a distant windowsill.' : 'Nina points to the cocoa.';
  return <Scene alt={alt}>
    <path d="M0 0H600V285H0Z" fill="var(--art-wall)" />
    {!cocoa && <>
      <path d="M368 128V17H576V128ZM344 131H595" stroke="#85482c" strokeWidth="13" fill="var(--art-sky)" />
      {family && <>
        <path d="M375 94Q421 61 568 80V121H375Z" fill="var(--art-hill)" />
        <PersonAt who="Dad" x={421} y={121} scale={.43} />
        <PersonAt who="Mom" x={284} y={264} />
      </>}
      {reverse ? <Juice x={473} y={122} scale={.51} /> : <Cat x={family ? 512 : 473} y={122} scale={family ? .51 : .62} />}
    </>}
    <PersonAt who="Nina" x={cocoa ? 496 : 68} point={cocoa} flip={cocoa} />
    <PersonAt who="Maks" x={cocoa ? 106 : 173} flip={!cocoa} />
    <path d="M28 211H572V285H28Z" fill="#af542d" stroke="#783521" strokeWidth="8" />
    {cocoa && <rect x="162" y="115" width="265" height="143" rx="4" fill="var(--art-sky)" stroke={ivory} strokeWidth="12" />}
    {reverse ? <Cat x={293} y={244} /> : <Juice x={cocoa ? 224 : family ? 366 : 300} y={238} scale={.6} />}
    {cocoa && <>
      <Cocoa x={345} y={238} scale={.65} />
      <path d="M445 159L409 178" stroke={looks.Nina[0]} strokeWidth="18" strokeLinecap="round" />
      <circle cx="408" cy="179" r="10" fill={skin} />
      <path d="M408 179L382 191" stroke={skin} strokeWidth="8" strokeLinecap="round" />
    </>}
    {family && <path d="M231 127V194M209 171L231 194L253 171M462 222L520 150M488 151L520 150L523 184"
      fill="none" stroke="#115389" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />}
  </Scene>;
}

export function Surprise({ reveal }: { reveal: boolean }) {
  return <svg className="picture tile" viewBox="-115 0 230 195" role="img" aria-label={reveal ? 'A ginger cat behind the glass.' : 'An orange patch behind a glass.'}>
    <path d="M-115 145H115V195H-115Z" fill="var(--art-ground)" />
    {reveal ? <Cat x={36} y={163} scale={.95} /> : <ellipse cy="134" rx="31" ry="33" fill="#ed8527" />}
    <Juice empty y={183} scale={.84} />
  </svg>;
}

export function Album({ second, meeting, covered }: { second: boolean; meeting?: boolean; covered?: boolean }) {
  return <Scene alt={covered ? 'Mum beside a covered photo.' : meeting ? 'Olena points to Dad in the family album.' : 'Mum and Dad on facing pages of a family album.'}>
    {meeting && <><PersonAt who="Maks" x={81} /><PersonAt who="Olena" x={521} flip point /></>}
    <g transform={meeting ? 'translate(300 177) scale(.67)' : 'translate(300 129)'}>
      <rect x="-229" y="-118" width="458" height="236" rx="14" fill={ivory} stroke="#7b3923" strokeWidth="10" />
      <path d="M0 -116V116" stroke="#bc9762" strokeWidth="6" />
      {(['Mom', 'Dad'] as const).map((who, i) => <g key={who} transform={`translate(${i ? 112 : -112} 0)`}>
        <rect x="-89" y="-97" width="178" height="194" fill="var(--art-sky)" />
        {covered && i === 1 ? <rect x="-89" y="-97" width="178" height="194" fill="#247464" /> :
          <PersonAt who={who} x={0} y={91} scale={.8} />}
      </g>)}
      {!meeting && <g className="finger" transform={`translate(${second ? 112 : -112} 57)`} stroke={ink} strokeWidth="4">
        <path d="M-21 98L-38 50Q-42 30 -15 45V0Q-7 -16 1 0V30L29 37Q48 42 21 98Z" fill={skin} />
        <path d="M-22 87H21V99H-22Z" fill="#23725c" />
      </g>}
    </g>
    {meeting && <g stroke={skin} strokeLinecap="round">
      <path d="M443 171L424 180" strokeWidth="21" />
      <path d="M426 180L401 186" strokeWidth="9" />
    </g>}
  </Scene>;
}

export function Meet({ pupil }: { pupil?: boolean }) {
  return <Scene alt={pupil ? 'Olena turns to you.' : 'The man in green meets Olena in a blue dress.'}>
    <path d="M0 220H600V285H0Z" fill="var(--art-ground)" />
    {pupil && <rect className="pupil-frame" x="115" y="35" width="123" height="245" rx="17" stroke="#1b65c1" strokeWidth="9" fill="none" />}
    <PersonAt who={pupil ? 'You' : 'Maks'} x={177} hold /><PersonAt who="Olena" x={420} flip hold />
  </Scene>;
}

export function Cafe({ role, hand = false, two, served }: { served?: boolean; role?: 'customer' | 'server'; hand?: boolean; two?: boolean }) {
  const guest = role === 'customer' ? 'You' : 'Olena';
  const server = role === 'server' ? 'You' : 'Barista';
  return <Scene alt={`${guest} at the counter. ${server} ${served ? 'has handed over' : hand ? 'hands over' : 'shows'} a glass of juice.`}>
    <path d="M0 0H600V285H0Z" fill="var(--art-wall)" />
    <path d="M0 0H600V43H0Z" fill="#b53b22" />
    {Array.from({ length: 10 }, (_, i) => <path key={i} d={`M${i * 60} 0v41h30V0Z`} fill={ivory} />)}
    {role && <rect className="pupil-frame" x={role === 'customer' ? 100 : hand ? 254 : 332} y="49" width="120" height="219" rx="19" stroke="#1b65c1" strokeWidth="9" fill="none" />}
    <PersonAt who={guest} x={160} point={!hand && !served} hold={hand || served} scale={.94} />
    <PersonAt who={server} x={hand ? 314 : 392} flip hold={!served} scale={.94} />
    <path d="M231 191H600V285H231Z" fill="#af542d" stroke="#783521" strokeWidth="9" />
    <path d="M238 224H600" stroke={gold} strokeWidth="8" strokeDasharray="12 10" />
    {two && <Cocoa x={494} y={187} scale={.58} />}
    {!hand && !served && <path d="M243 181L276 158" stroke={skin} strokeLinecap="round" strokeWidth="9" />}
    <Juice x={hand || served ? 236 : 310} y={181} scale={.53} />
  </Scene>;
}

export function Bench({ focus }: { focus: number }) {
  const [x, y, radius] = focus === 0 ? [237, 93, 64] : focus === 1 ? [322, 138, 50] : [507, 77, 61];
  return <Scene alt={focus < 2 ? 'Two ginger ears behind a distant bench.' : 'Olena holds juice near you and the man in grey. A cat peeks out.'}>
    <path d="M0 140Q177 57 321 111T600 109V285H0Z" fill="var(--art-hill)" />
    <path d="M0 236Q264 152 600 248V285H0Z" fill="#8ca54a" />
    <Cat x={507} y={focus >= 2 ? 110 : 160} scale={.58} />
    <path d="M435 119H586M446 122V159M571 122V159" stroke="#793b22" strokeWidth="14" />
    <rect x="436" y="84" width="146" height="25" rx="6" fill="#8d4227" />
    {focus < 2 && <path d="M454 126H560V174H454Z" fill="var(--art-hill)" />}
    <PersonAt who="You" x={81} /><PersonAt who="Olena" x={237} hold />
    <Juice x={322} y={172} scale={.47} /><PersonAt who="Partner" x={406} flip />
    {focus === 4 && <>
      <rect x="24" y="31" width="112" height="248" rx="20" fill="none" stroke="#ffda43" strokeWidth="9" />
      <circle cx="237" cy="93" r="64" fill="none" stroke="#ffda43" strokeWidth="10" />
      <circle cx="371" cy="46" r="35" fill={ivory} />
      <text x="371" y="60" fontSize="55" fontWeight="bold" textAnchor="middle" fill={ink}>а</text>
    </>}
    {focus >= 0 && <circle cx={x} cy={y} r={radius} fill="none" stroke="#ffda43" strokeWidth="10" />}
  </Scene>;
}
