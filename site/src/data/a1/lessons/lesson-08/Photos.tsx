import { Figure } from '../lesson-01/People';
import { alphabetRows } from '../lesson-01/alphabet';
import { outline } from './outline';

const red = '#b84025', ink = '#39272a', cream = '#fff3d4', green = '#166154', gold = '#ffbe49';
const sky = 'var(--art-sky)';
function Tree({ x, y, scale = 1 }: { x: number; y: number; scale?: number }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`}>
    <path d="M0 0V-52" stroke={ink} strokeWidth="7" />
    <path d="M0 -16Q-36 -16 -22 -54Q0 -127 22 -54Q37 -16 0 -16" fill={green} />
    <path d="M0 0V-62M0 -34l-12 -11M0 -46l10 -9" fill="none" stroke="#90bc67" strokeWidth="3" />
  </g>;
}

function Park() {
  return <>
    <path d="M0 105Q85 79 240 91V150H0" fill="#91b759" />
    <path d="M78 150Q175 120 117 94Q205 122 149 150" fill={cream} />
    {[27, 73, 161, 206].map((x, i) => <Tree key={x} x={x} y={105} scale={i % 3 ? .8 : 1.16} />)}
    {[15, 48, 87, 181, 220].map((x, i) => <g key={x} transform={`translate(${x} ${i % 2 ? 110 : 130})`}>
      <path d="M0 18Q-19 18 -13 8L0 14L15 7Q18 19 0 18" fill={green} />
      {[0, 60, 120].map(a => <ellipse key={a} rx="5" ry="14" transform={`rotate(${a})`} fill={i % 2 ? cream : red} />)}
      <circle r="5" fill={gold} />
    </g>)}
  </>;
}

function City({ town = false, bila = false }: { town?: boolean; bila?: boolean }) {
  return <>
    <path d="M0 65Q52 21 117 54T240 34V150H0" fill="var(--art-far)" />
    {[4,39,74,109,144,179,214].map((x, i) => {
      const h = town ? 20 : [45, 70, 32, 63, 45, 77, 52][i];
      return <g key={x} transform={`translate(${x} ${92 - h})`}>
        <rect width="29" height={h} fill={i % 2 ? cream : '#f6bc73'} />
        <path d="M-3 1L14 -11L32 1Z" fill={red} />
        {Array.from({ length: Math.floor(h / 14) }, (_, n) =>
          <path key={n} d={`M5 ${n * 14 + 8}h7m5 0h7`} stroke={green} strokeWidth="7" />)}
      </g>;
    })}
    {bila && <g fill={cream} stroke={ink} strokeWidth="2">
      <path d="M71 100V51H152V100Z" /><path d="M67 52L111 29L157 52Z" fill={red} />
      {[80,100,120,140].map(x => <rect key={x} x={x} y="57" width="7" height="43" />)}
    </g>}
    <path d="M0 110Q61 80 135 99T240 84V150H0" fill="#91b759" />
    {[24,67,185,225].map(x => <Tree key={x} x={x} y={108} scale={town ? .66 : .45} />)}
    {town ? <path d="M0 110Q103 152 240 108V150H0" fill={green} /> : <>
      <path d="M75 150Q72 115 152 116T240 79V150" fill="#278aa5" />
      <path d="M25 108H232M30 108V139M213 108V149M121 108V144M30 109Q76 26 121 109Q167 26 213 109"
        fill="none" stroke={ink} strokeWidth="5" />
      <path d="M70 108V68M167 108V68M45 108V87M193 108V87" stroke={ink} strokeWidth="3" />
      <path d="M138 131h43m-92 6h21m79 5h14" stroke={cream} strokeWidth="3" />
    </>}
  </>;
}

function Coast() {
  return <>
    <rect y="53" width="240" height="97" fill="#2085a5" />
    <path d="M0 82Q9 73 18 82T36 82T54 82M140 112q12 -10 24 0t24 0t24 0M16 104h80M135 69h72"
      fill="none" stroke="#bbf0ec" strokeWidth="5" />
    <path d="M0 107Q120 139 240 126V150H0" fill="#f3cf86" stroke={cream} strokeWidth="6" />
    <path d="M100 18V76H68Z" fill={cream} /><path d="M105 36V76H133Z" fill={gold} />
    <path d="M57 81H142L127 94H69Z" fill={red} />
    <path d="M24 28q9 -5 16 6q6 -11 17 -8" fill="none" stroke={ink} strokeWidth="4" />
  </>;
}

function Cat() {
  return <g fill="#e88e34" stroke={ink} strokeWidth="3" strokeLinejoin="round">
    <path d="M149 119Q205 132 185 73" fill="none" stroke="#e88e34" strokeWidth="16" strokeLinecap="round" />
    <ellipse cx="123" cy="93" rx="43" ry="42" />
    <path d="M73 40L68 5L97 22Q118 16 133 22L161 5L155 43Q172 82 114 86Q58 82 73 40Z" />
    <path d="M97 118V132H115L117 104M145 118V132H127L125 104" fill={cream} />
    <path d="M106 58Q116 40 127 58L115 65Z" fill="#f39989" />
    <path d="M114 64q-10 14 -16 1m16 -1q8 14 16 1M92 58L50 51M92 64L51 70M138 58L181 51M138 64L181 70" fill="none" />
    {[91,137].map(cx => <ellipse key={cx} cx={cx} cy="42" rx="5" ry="7" fill={ink} />)}
  </g>;
}

function Building({ kind }: { kind: 'shop' | 'restaurant' | 'school' }) {
  const school = kind === 'school';
  return <>
    <rect x="28" y="41" width="184" height="91" fill="#f5cb83" stroke={ink} strokeWidth="4" />
    <path d="M18 45L40 19H201L222 45Z" fill={school ? red : cream} stroke={ink} strokeWidth="3" />
    {school ? <g stroke={ink} strokeWidth="3">
      <circle cx="120" cy="30" r="20" fill={cream} /><path d="M120 16V30L130 35" fill="none" />
    </g> : Array.from({ length: 5 }, (_, i) =>
      <path key={i} d={`M${40 + i * 36} 20l-19 25h20l17 -25Z`} fill={kind === 'shop' ? red : green} />)}
    <rect x="153" y="60" width="40" height="72" fill={green} />
    <rect x="46" y="60" width="89" height="55" fill="#84c7c7" stroke={ink} strokeWidth="4" />
    {school ? <path d="M75 60V114M107 60V114M46 86H135" stroke={cream} strokeWidth="6" /> :
      kind === 'shop' ? <g stroke={ink} strokeWidth="3">
        <path d="M78 81q0 -26 19 0" fill="none" />
        <path d="M67 82H109L113 110H63Z" fill={gold} />
      </g> : <g stroke={ink} strokeWidth="4">
        <circle cx="91" cy="87" r="17" fill={cream} />
        <path d="M55 68V80Q61 86 67 80V68M61 68V107M121 107V69Q112 90 121 91" fill="none" />
      </g>}
    <circle cx="164" cy="97" r="4" fill={gold} />
  </>;
}

function Atlas({ labels }: { labels: boolean }) {
  return <g transform="translate(11 1) scale(.3)">
    <path d={outline} fill="#f9da88" stroke={green} strokeWidth="6" />
    <path transform="translate(334 144)" d="M0 -32L8 -10H33L13 5L21 30L0 15L-21 30L-13 5L-33 -10H-8Z" fill={red} />
    {labels && <g fontSize="46" fontWeight="bold" fill="#182632" stroke="#fff0c8" strokeWidth="6" paintOrder="stroke" lang="uk">
      <text x="379" y="150">Ки́їв</text><text x="219" y="226">Украї́на</text>
      <circle cx="342" cy="373" r="14" fill={red} />
      <text x="350" y="321">Оде́са</text><text x="61" y="481">Чо́рне мо́ре</text>
    </g>}
  </g>;
}

function Sign({ door }: { door: 'in' | 'out' | 'toilet' }) {
  const open = door === 'in';
  return <g textAnchor="middle" lang="uk" fill={ink} fontWeight="bold">
    {door === 'toilet' ? <>
      <rect x="9" y="43" width="222" height="64" rx="6" fill={cream} />
      <text x="88" y="86" fontSize="30">ТУАЛЕ́Т</text>
      <path d="M164 75H214M197 61L214 75L197 89" stroke={ink} strokeWidth="8" fill="none" />
    </> : <>
      <rect x="28" y="4" width="184" height="146" fill={ink} />
      <path d={open ? 'M34 10L189 20V144L34 150Z' : 'M34 10H206V150H34Z'} fill={green} />
      <rect x="40" y="25" width="159" height="32" fill={cream} />
      <text x="120" y="50" fontSize="24">{open ? 'ВХІД' : 'ВИ́ХІД'}</text>
      <rect x="37" y="70" width="166" height="33" fill="#ffdd8f" />
      <text x="120" y="93" fontSize="21">{open ? 'ВІДЧИ́НЕНО' : 'ЗАЧИ́НЕНО'}</text>
      <circle cx="172" cy="120" r="8" fill={gold} />
    </>}
  </g>;
}

export type PhotoName = 'kyiv' | 'bila' | 'coast' | 'town' | 'park' | 'cat' | 'kitten' | 'chair' | 'friend' | 'mariia'
  | 'shop' | 'tiny' | 'school' | 'restaurant' | 'magazine' | 'alphabet' | 'in' | 'out' | 'toilet' | 'map' | 'capital' | 'blank';

function Subject({ name }: { name: PhotoName }) {
  switch (name) {
    case 'kyiv': case 'bila': case 'town': return <City town={name === 'town'} bila={name === 'bila'} />;
    case 'coast': return <Coast />;
    case 'park': return <Park />;
    case 'shop': case 'school': case 'restaurant': return <Building kind={name} />;
    case 'tiny': return <><Tree x={56} y={138} scale={1.6} /><g transform="translate(77 65) scale(.53)"><Building kind="shop" /></g></>;
    case 'cat': return <Cat />;
    case 'kitten': return <g transform="translate(53 61) scale(.55)"><Cat /></g>;
    case 'chair': return <>
      <path d="M159 68V94H217V68M162 94V135M215 94V135M159 75H217" fill="none" stroke={ink} strokeWidth="8" />
      <g transform="translate(-40 1)"><Cat /></g>
    </>;
    case 'friend': case 'mariia': return <g transform="translate(112 6) scale(1.38)"><Figure person={name === 'friend' ? 'Friend' : 'Daughter'} /></g>;
    case 'map': case 'capital': return <Atlas labels={name === 'map'} />;
    case 'in': case 'out': case 'toilet': return <Sign door={name} />;
    case 'alphabet': return <>
      <rect x="10" y="6" width="220" height="138" fill={cream} stroke={ink} strokeWidth="4" />
      {alphabetRows.map(([ch], i) => <text key={ch} lang="uk" fill={'АКМОРУЧ'.includes(ch) ? red : ink} fontWeight="bold" fontSize="22"
        x={24 + i % 7 * 29} y={32 + Math.floor(i / 7) * 25}>{ch}</text>)}
    </>;
    case 'magazine': return <>
      <path d="M7 16Q63 0 120 17Q178 0 233 16V139Q175 123 120 144Q63 123 7 139Z" fill={cream} stroke={ink} strokeWidth="4" />
      <path d="M120 17V144M22 96H103M22 108H91M139 96H220M139 108H211" stroke={ink} strokeWidth="5" />
      <Photo name="kyiv" x={16} y={25} width={94} /><Photo name="town" x={130} y={25} width={94} />
    </>;
    case 'blank': return <>
      <rect x="19" y="24" width="192" height="108" fill={cream} rx="5" />
      <path d="M36 58H189M36 86H189M36 114H189" stroke="#82aec9" strokeWidth="3" />
      <path d="M160 111L217 28" stroke={ink} strokeWidth="10" /><path d="M160 111l-7 12" stroke={gold} strokeWidth="6" />
    </>;
  }
}

export function Photo({ name, x, y, width }: { name: PhotoName; x?: number; y?: number; width?: number }) {
  const sign = name === 'in' || name === 'out';
  return <svg className={width ? undefined : 'picture'} viewBox={sign ? '26 0 188 150' : '0 0 240 150'} x={x} y={y} width={width}
    height={width && width * .625} aria-label={name} role="img">
    <rect width="240" height="150" fill={sky} />
    <circle cx="202" cy="28" r="19" fill="var(--art-glow)" />
    {name !== 'map' && name !== 'capital' && <path d="M0 118H240V150H0" fill="var(--art-ground)" />}
    <Subject name={name} />
    {width && <rect x="2" y="2" width="236" height="146" stroke={cream} strokeWidth="5" fill="none" />}
  </svg>;
}

type Pair = 'cat' | 'shop' | 'restaurant' | 'park';
export function Compare({ name, point }: { name: Pair; point?: 'big' | 'small' }) {
  const subject = name === 'cat' ? <Cat /> : name === 'park' ? <Park /> : <Building kind={name} />;
  return <svg className="picture" viewBox="0 0 400 170" role="img" aria-label="Compare the two sizes">
    <path d="M0 109H400V170H0" fill="#d8bf82" />
    <g transform="translate(0 18)">{subject}</g>
    <g transform="translate(255 87) scale(.51)">{subject}</g>
    {point && <path transform={`translate(${point === 'big' ? '68 5' : '315 29'})`}
      d="M-10 0H10V26H25L0 52L-25 26H-10Z" fill={red} stroke={cream} strokeWidth="4" />}
  </svg>;
}

export function Club({ scene }: { scene: 'club' | 'friend' | 'cats' | 'skyline' | 'join' | 'night' | 'cities' }) {
  const night = scene === 'night';
  const alone = scene === 'join' || scene === 'cities';
  return <svg className="picture" viewBox="0 0 510 262" role="img" aria-label="At the photography club">
    <rect width="510" height="262" fill={night ? '#213952' : 'var(--art-wall)'} />
    <rect x="142" y="12" width="228" height="121" fill={night ? '#13223f' : sky} stroke={ink} strokeWidth="6" />
    <circle cx="314" cy="41" r="21" fill={cream} />
    <path d="M251 12V128M142 73H370" stroke={ink} strokeWidth="5" />
    <g transform="translate(425 0) scale(-1.1 1.1)"><Figure person="Visitor" pose={night ? 'nod' : 'point'} /></g>
    {!alone && <g transform="translate(83 0) scale(1.1)"><Figure person="Daughter" pose={scene === 'club' ? 'stand' : 'point'} /></g>}
    <path d="M0 158H510V262H0" fill="var(--art-bark)" />
    <path d="M0 162H510" stroke={gold} strokeWidth="5" />
    {scene === 'cats' ? <g transform="translate(372 83) scale(-.58 .58)">
      <rect width="400" height="170" fill="#a2dcd6" /><Cat /><g transform="translate(224 68) scale(.67)"><Cat /></g>
    </g> : scene === 'friend' || scene === 'cities' ? <>
      <Photo name={scene === 'friend' ? 'friend' : 'kyiv'} x={133} y={119} width={126} />
      <Photo name={scene === 'friend' ? 'kyiv' : 'coast'} x={267} y={119} width={126} />
    </> : <>
      <Photo name={night ? 'park' : 'kyiv'} x={156} y={62} width={184} />
      {(scene === 'club' || scene === 'join') && <rect x="161" y="181" width="174" height="58" fill={cream} rx="4" />}
    </>}
    {scene === 'club' && <path d="M355 150L333 179L325 195" stroke="#f6bc89" strokeWidth="12" strokeLinecap="round" fill="none" />}
    {scene === 'cats' && <>
      <path d="M146 130l33 12" stroke="#f6bc89" strokeWidth="10" strokeLinecap="round" />
      <path d="M362 130l-25 8" stroke="#f6bc89" strokeWidth="10" strokeLinecap="round" />
    </>}
    {scene === 'cities' && <path d="M355 149l-21 22" stroke="#f6bc89" strokeWidth="10" strokeLinecap="round" />}
    {scene === 'skyline' && <path d="M144 140l33 -14" stroke="#f6bc89" strokeWidth="10" strokeLinecap="round" />}
    <path d="M63 238l51 -52M82 245l45 -50" stroke={gold} strokeWidth="10" strokeLinecap="round" />
    <path d="M72 228l42 -42M91 235l36 -40" stroke={ink} strokeWidth="9" />
    {scene === 'club' && <rect x="384" y="183" width="91" height="45" transform="rotate(6 430 206)" fill={cream} />}
  </svg>;
}
