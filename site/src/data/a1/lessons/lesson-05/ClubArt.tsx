import type { ComponentProps, ReactNode } from 'react';
import { Figure, Portrait, type Person } from '../lesson-01/People';
import europe from '../../../../../public/a1/lesson-05/europe.svg';
import ukraine from '../../../../../public/a1/lesson-05/ukraine.svg';

const actors = {
  Marta: 'Marta', Roman: 'Oleh', Oleh: 'Oleh', Andrii: 'Visitor', Olena: 'Daughter',
  Yeva: 'Mom', Cashier: 'Bookseller', Woman: 'Mom', Yulia: 'Marta',
} satisfies Record<string, Person>;
type Actor = keyof typeof actors;
export type Role = Actor | 'Narrator';
type Pose = ComponentProps<typeof Figure>['pose'];

function PersonInScene({ who, x = 0, y = 0, size = 1, left, pose }: {
  who: Actor; x?: number; y?: number; size?: number; left?: boolean; pose?: Pose;
}) {
  return <g className={'club-' + who} transform={`translate(${x} ${y}) scale(${left ? -size : size} ${size})`}>
    <Figure person={actors[who]} pose={pose} />
    {who === 'Oleh' && <g stroke="#312533" strokeWidth="3" fill="none">
      <circle cx="-9" cy="45" r="10" /><circle cx="14" cy="45" r="10" /><path d="M1 43H4" />
    </g>}
    {who === 'Andrii' && <g fill="#512821">{[-25,-12,1,14,25].map(x =>
      <circle key={x} cx={x} cy={15 + Math.abs(x) / 3} r="10" />)}</g>}
  </g>;
}

export function Figurehead({ role }: { role: Role }) {
  return role === 'Narrator' ? <Portrait person="Narrator" /> :
    <svg className="portrait" viewBox="-48 -2 96 96" aria-hidden="true"><PersonInScene who={role} /></svg>;
}

function Frame({ label, children, width = 360, height = 172 }: {
  label: string; children: ReactNode; width?: number; height?: number;
}) {
  return <svg className="picture" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}
    strokeLinejoin="round" strokeLinecap="round">
    <circle cx={width - 40} cy="33" r="19" fill="var(--art-glow)" />
    <path d={`M0 ${height * .65} Q80 78 175 114T360 83V240H0Z`} fill="var(--art-hill)" />
    {children}
  </svg>;
}

function Tram() {
  return <g transform="translate(189 28)" stroke="#482925" strokeWidth="2">
    <path d="M36 21L66 8 49 -5M-5 -5H173" fill="none" />
    <rect y="20" width="147" height="62" rx="13" fill="#c64027" />
    <path d="M0 64H147" stroke="#ffd99b" strokeWidth="7" />
    {[9,36,63,90,117].map(x => <rect key={x} x={x} y="28" width="21" height="25" rx="3" fill="#275359" />)}
    <circle cx="27" cy="83" r="7" /><circle cx="114" cy="83" r="7" />
  </g>;
}

export function Call({ pair, tram, wave, card }: { pair: [Actor, Actor]; tram?: boolean; wave?: boolean; card?: string }) {
  return <Frame label={tram ? 'A passing tram behind one of two people on a video call' :
    wave ? 'The club members wave goodbye' : 'Two club members on a video call'}>
    <rect width="180" height="172" fill="var(--art-wall)" />
    {tram && <Tram />}
    <PersonInScene who={pair[0]} x={77} y={12} size={1.18} pose={wave ? 'wave' : 'stand'} />
    <PersonInScene who={pair[1]} x={tram ? 226 : 274} y={11} size={1.18} left pose={wave ? 'wave' : card ? 'across' : 'stand'} />
    {card && <g transform="translate(186 88) rotate(-6)">
      <rect width="98" height="48" rx="6" fill="#ffefbb" stroke="#6b402d" strokeWidth="3" />
      <text x="49" y="31" fontSize="22" fontWeight="bold" textAnchor="middle" fill="#30221b" lang="uk">{card}</text>
    </g>}
    <path d="M180 0V172" stroke="#234651" strokeWidth="5" />
    <rect width="360" height="172" rx="15" fill="none" stroke="#234651" strokeWidth="13" />
    <rect x="138" y="147" width="84" height="28" rx="13" fill="#234651" />
    <path d="M150 161h10m20 -6v12m-5 -6h10m17 0h8" stroke="#fff1cd" strokeWidth="3" />
  </Frame>;
}

function Loaf({ x = 0, y = 0, size = 1 }) {
  return <g transform={`translate(${x} ${y}) scale(${size})`}>
    <path d="M2 36Q16 -3 60 2Q112 2 118 36Q120 55 60 55T2 36Z" fill="#d8822a" stroke="#54271c" strokeWidth="4" />
    <path d="M37 9Q27 21 29 30M64 7Q54 19 56 29M90 10Q81 22 82 32" stroke="#ffe0a4" strokeWidth="8" fill="none" />
  </g>;
}

function Plate({ x = 0, y = 0, size = 1 }) {
  return <g transform={`translate(${x} ${y}) scale(${size})`}>
    <ellipse rx="87" ry="56" fill="#fffae5" stroke="#2a5357" strokeWidth="4" />
    <ellipse rx="76" ry="46" fill="#bbded6" />
    {[-43,-16,11].map(cx => <ellipse key={cx} cx={cx} cy="-12" rx="16" ry="21" fill="#f3b93f" stroke="#8a5125" strokeWidth="2" />)}
    {[30,48,53,30].map((cx,i) => <circle key={i} cx={cx} cy={i * 13 - 21} r="14" fill="#498d49" />)}
    <path d="M-50 13Q-20 1 11 14Q16 36 -20 36T-50 13" fill="#ad4e29" stroke="#793b20" strokeWidth="2" />
    <circle cx="16" cy="22" r="14" fill="#d63622" /><path d="M10 19L16 11L23 16" stroke="#316139" strokeWidth="5" />
  </g>;
}

function StillLife() {
  return <>
    <rect width="240" height="172" fill="#ad6945" />
    {[22,94,159].map(y => <path key={y} d={`M0 ${y}h240`} stroke="#874931" strokeWidth="3" />)}
    <Loaf x={12} y={12} size={.98} />
    <path d="M12 114L80 82 93 141H12Z" stroke="#915325" strokeWidth="3" fill="#ffda59" />
    <path d="M12 114L85 108" stroke="#e19522" strokeWidth="4" />
    <circle cx="44" cy="126" r="7" fill="#e39929" /><circle cx="73" cy="118" r="5" fill="#e39929" />
    <Plate x={163} y={111} size={.82} />
    <path d="M164 23C116 1 148 81 165 66C191 77 207 4 164 23" fill="#d43224" stroke="#662920" strokeWidth="3" />
    <path d="M163 24Q141 23 146 5Q162 7 163 24L176 5" fill="#528838" stroke="#3b5625" strokeWidth="3" />
  </>;
}

function Shop({ x = 0, y = 0, size = 1 }) {
  return <g transform={`translate(${x} ${y}) scale(${size})`} stroke="#432623" strokeWidth="3">
    <path d="M19 24H212V163H19Z" fill="var(--art-wall)" />
    <rect x="34" y="65" width="115" height="76" fill="#234e52" />
    <path d="M159 162V65H198V162Z" fill="#267260" />
    <path d="M168 120h5" stroke="#ffd56c" />
    <Loaf x={42} y={104} size={.59} />
    <path d="M115 136V95H134V137Z" fill="#ffbd37" />
    {Array.from({ length: 9 }, (_,i) => <path key={i} transform={`translate(${8 + i * 24} 12)`}
      d="M6 0H30L24 42Q12 60 0 42Z" fill={i % 2 ? '#fff1cf' : '#bc3823'} />)}
  </g>;
}

function School({ pupils = false }: { pupils?: boolean }) {
  return <g stroke="#502d22" strokeWidth="2.5">
    <path d="M15 54H225V147H15Z" fill="var(--art-wall)" />
    <path d="M6 55L22 33H218L234 55Z" fill="var(--art-roof)" />
    {[26,56,158,188].map(x => <path key={x} d={`M${x} 67h23v28h-23ZM${x} 106h23v27h-23Z`} fill="var(--art-window)" />)}
    <path d="M87 148V43H153V148Z" fill="#eea549" />
    <path d="M77 46L120 12L163 46Z" fill="#b13d24" />
    <circle cx="120" cy="68" r="16" fill="#fff9dc" /><path d="M120 56v12l9 5" fill="none" />
    <path d="M99 147V95H141V147ZM120 95V147" fill="#1e5d58" />
    <path d="M80 159H160L150 146H90Z" fill="#faf0d1" />
    {pupils && <g stroke="none">
      <PersonInScene who="Andrii" x={75} y={87} size={.34} pose="wave" />
      <PersonInScene who="Olena" x={158} y={80} size={.38} left />
      <path d="M63 115v20M170 112v21" stroke="#2857a1" strokeWidth="12" />
    </g>}
  </g>;
}

function Village() {
  return <>
    <path d="M0 58Q80 -12 240 65V180H0Z" fill="var(--art-far)" />
    <path d="M0 102Q110 70 240 108V180H0Z" fill="var(--art-hill)" />
    <path d="M146 172Q181 135 118 102T130 54" fill="none" stroke="#f8d182" strokeWidth="14" />
    {[[4,72],[162,32],[172,117],[70,112],[4,25]].map(([x,y]) =>
      <g key={y} transform={`translate(${x} ${y})`}>
        <rect x="4" y="18" width="37" height="25" fill="#fff2cd" />
        <path d="M0 18L21 1L45 18Z" fill="#a83722" />
        <path d="M11 25h8v8h-8ZM26 25h9v18h-9Z" fill="#275459" />
        <path d="M53 32v15" stroke="#653e2b" strokeWidth="4" /><ellipse cx="53" cy="20" rx="11" ry="17" fill="#26664b" />
      </g>)}
    <g transform="translate(68 15) scale(.38)"><School /></g>
    <Shop x={12} y={109} size={.33} />
    <path className="school-pointer" d="M104 79L128 89L116 91L111 102Z" stroke="#54271c" strokeWidth="2" fill="#ffed83" />
  </>;
}

function Magazine({ menu = false }) {
  return <>
    <path d="M0 0H240V172H0Z" fill="#95593d" />
    <path d="M7 36Q56 12 118 36Q173 12 232 36V150Q174 126 118 150Q56 126 7 150Z" fill="#fff1d2" stroke="#402525" strokeWidth="4" />
    <path d="M118 36V150" stroke="#c6a378" strokeWidth="3" />
    {menu ? <><Plate x={60} y={68} size={.5} /><Loaf x={139} y={48} size={.6} /></> :
      <><svg x="20" y="40" width="88" height="66" viewBox="0 0 240 172"><Village /></svg>
        <svg x="130" y="40" width="88" height="66" viewBox="0 0 240 172"><StillLife /></svg></>}
    {[22,134].map(x => <g key={x} transform={`translate(${x} 109)`} fill="none" stroke="#986345" strokeWidth="4">
      <path d="M0 0H51M0 10H51M66 0H77M66 10H77" />
    </g>)}
  </>;
}

export function Store({ checkout = false }: { checkout?: boolean }) {
  return <Frame label={checkout ? 'Roman waves to the cashier with his shopping while Oleh waits' : 'Oleh points to bread nearby. The juice is on the far shelf.'}>
    <rect width="360" height="172" fill="var(--art-wall)" />
    <path d="M0 58h360M0 121h360" stroke="#773820" strokeWidth="10" />
    {[19,47,75].map(x => <g key={x} transform={`translate(${x} 12)`}>
      <path d="M0 9L7 0H16L22 9V41H0Z" fill="#f89727" stroke="#874525" strokeWidth="2" />
      <circle cx="11" cy="24" r="8" fill="#ffdd47" /><path d="M10 17l6 -4" stroke="green" strokeWidth="3" />
    </g>)}
    <Loaf x={165} y={80} size={.67} />
    <PersonInScene who="Roman" x={checkout ? 141 : 74} y={30} pose={checkout ? 'wave' : 'stand'} />
    <PersonInScene who="Oleh" x={checkout ? 45 : 320} y={19} left={!checkout} pose={checkout ? 'stand' : 'across'} />
    {checkout && <>
      <PersonInScene who="Cashier" x={295} y={7} left />
      <path d="M209 120H360V172H209Z" fill="var(--art-green)" />
      <path d="M236 115L219 73H260L267 115Z" fill="#24324a" />
      <Loaf x={70} y={105} size={.75} /><path d="M61 122H163L153 180H76Z" fill="#b65c24" />
    </>}
  </Frame>;
}

export function Passing({ bag = false }: { bag?: boolean }) {
  return <Frame label={bag ? 'A woman returns a bag to you' : 'One person offers bread and the other smiles in thanks'}>
    <PersonInScene who={bag ? 'Woman' : 'Roman'} x={66} y={2} size={1.2} pose="across" />
    {bag ? <>
      <path d="M174 134Q180 56 217 134" stroke="#48251c" strokeWidth="8" fill="none" />
      <path d="M154 115H233L245 170H146Z" fill="#b83d25" stroke="#48251c" strokeWidth="3" />
      <rect x="186" y="129" width="19" height="11" fill="#ffbf3e" />
      <path d="M360 165L277 126L252 130L247 142L276 153L327 172Z" fill="#f6bc89" />
    </> : <>
      <PersonInScene who="Marta" x={294} y={9} size={1.1} pose="across" left />
      <Loaf x={129} y={62} size={.97} />
    </>}
  </Frame>;
}

function City({ odesa }: { odesa: boolean }) {
  return odesa ? <>
    <rect y="92" width="240" height="80" fill="#24769b" />
    <path d="M0 46H62V109H0Z" fill="var(--art-wall)" /><path d="M0 47L33 18L71 47Z" fill="#a43a25" />
    <path d="M0 90H56V105H73V120H90V135H107V150H124V172H0Z" fill="#e3c697" stroke="#8b644f" strokeWidth="3" />
    <path d="M125 131H220L202 146H141ZM172 126V46L133 126ZM178 58L213 126H178Z" fill="#fff9eb" stroke="#315361" strokeWidth="2" />
  </> : <>
    <path d="M0 106Q127 64 240 134V172H0Z" fill="#24769b" />
    {[24,76,125].map((x,i) => <g key={x} transform={`translate(${x} ${i === 1 ? 12 : 32})`}>
      <rect y="54" width="46" height="62" fill="#fff2ce" />
      <path d="M-5 55Q-2 30 23 29Q49 30 51 55Z" fill="#1c694c" />
      <path d="M22 30C-5 20 24 11 22 3C25 12 50 21 22 30" fill="#ffc536" stroke="#77491b" strokeWidth="2" />
      <path d="M18 105V77Q23 68 28 77V105Z" fill="#244451" />
    </g>)}
    <path d="M0 144H240M28 144V172M108 144V172M191 144V172" stroke="#eac497" strokeWidth="8" />
  </>;
}

const descriptions = {
  man: 'A man', woman: 'A woman', yeva: 'Yeva', yulia: 'Yulia', blue: 'A blue swatch', menu: 'An open restaurant menu',
  outside: 'Roman and Oleh meet outside a shop', friends: 'Roman and Oleh', bread: 'A loaf of bread',
  shop: 'Shop window', school: 'Schoolchildren at the entrance', village: 'Homes and gardens in a village',
  magazine: 'A magazine open to a photo spread', food: 'Bread, cheese, an apple and a plate of food', plate: 'A plate of food',
  embers: 'Glowing embers in the fireplace', layer: 'A thick layer of snow on a roof',
  kyiv: 'Kyiv above the river', odesa: 'Odesa by the sea', buildings: 'A school close by and a shop far away',
  her: 'A woman outside the school', him: 'A man outside the school', pair: 'Two adults by a school',
  cover: 'The food photograph on the cover of a magazine',
};
export type Subject = keyof typeof descriptions;

export function Photo({ item }: { item: Subject }) {
  const people = { man: 'Roman', woman: 'Woman', yeva: 'Yeva', yulia: 'Yulia' } as const;
  return <Frame label={descriptions[item]} width={240}>
    {item in people && <PersonInScene who={people[item as keyof typeof people]} x={120} y={5} size={1.45} />}
    {item === 'blue' && <rect width="240" height="172" fill="#225cbe" />}
    {item === 'menu' && <Magazine menu />}
    {item === 'shop' && <Shop />}
    {item === 'village' && <Village />}
    {item === 'school' && <School pupils />}
    {item === 'buildings' && <><Shop x={145} y={15} size={.38} /><g transform="translate(0 41) scale(.8)"><School /></g></>}
    {(item === 'outside' || item === 'friends') && <>
      {item === 'outside' && <Shop />}
      <PersonInScene who="Roman" x={50} y={26} pose="wave" />
      <PersonInScene who="Oleh" x={190} y={26} pose="wave" left />
    </>}
    {item === 'bread' && <><rect width="240" height="172" fill="#ffe2a9" /><Loaf x={20} y={40} size={1.65} /></>}
    {item === 'food' && <StillLife />}
    {item === 'magazine' && <Magazine />}
    {item === 'plate' && <><rect width="240" height="172" fill="#95593d" /><Plate x={120} y={85} size={1.22} /></>}
    {item === 'embers' && <>
      <rect width="240" height="172" fill="#351820" />
      {[20,75,138,201].map((x,i) => <g key={x} transform={`translate(${x} ${i%2 ? 99 : 114})`}>
        <path d="M-38 0L-15 -44L16 -29L47 10L0 30Z" fill="#752925" stroke="#f74b19" strokeWidth="10" />
        <path d="M-23 4L-6 -26L8 -10L31 -9" fill="none" stroke="#ffb434" strokeWidth="8" />
        <circle cy="-65" r="4" fill="#ffba46" />
      </g>)}
    </>}
    {item === 'layer' && <>
      <path d="M0 85H240V172H0Z" fill="#a16336" />
      <path d="M-8 81L124 48L249 83" fill="none" stroke="#733b30" strokeWidth="39" />
      <path d="M-8 50L124 17L249 52" fill="none" stroke="white" strokeWidth="33" />
      <path d="M202 24v35m-9 -35h18m-18 35h18" stroke="#b12518" strokeWidth="5" />
      <rect x="91" y="97" width="62" height="66" fill="#ffe2a9" stroke="#513834" strokeWidth="5" />
    </>}
    {(item === 'kyiv' || item === 'odesa') && <City odesa={item === 'odesa'} />}
    {(item === 'her' || item === 'him' || item === 'pair') && <>
      <g className="building" transform="translate(39 2) scale(.68)"><School /></g>
      {item !== 'him' && <g className="adult"><PersonInScene who="Woman" x={42} y={51} size={.98} /></g>}
      {item !== 'her' && <g className="adult"><PersonInScene who="Roman" x={198} y={52} size={.98} left /></g>}
      {item === 'pair' && <path d="M24 7L36 42L24 36M36 42L40 29M217 7L205 42L217 36M205 42L201 29M120 164V119L111 132M120 119L129 132" fill="none" stroke="#ffbd33" strokeWidth="6" />}
    </>}
    {item === 'cover' && <>
      <rect width="240" height="172" fill="#234b4c" /><rect x="54" y="8" width="132" height="156" fill="#fff1cf" />
      <rect x="63" y="17" width="114" height="18" fill="#bd4122" />
      <svg x="63" y="43" width="114" height="84" viewBox="0 0 240 172"><StillLife /></svg>
      <path d="M63 138H168M63 150H136" stroke="#63342b" strokeWidth="5" />
    </>}
  </Frame>;
}

export function MapCard({ city, host }: { city?: 'kyiv' | 'odesa' | 'both' | 'europe' | 'prompt'; host?: Actor }) {
  const map: string | { src: string } = city === "europe" ? europe : ukraine;
  return <span className="atlas">
    <img className="picture" src={typeof map === "string" ? map : map.src} alt={city === 'europe' ? 'Ukraine in Europe' : 'Ukraine'} />
    {host && <Figurehead role={host} />}
    {city && city !== 'europe' && city !== 'odesa' && <span className={'pin capital ' + city} aria-label="Kyiv" role="img" />}
    {(city === 'odesa' || city === 'both') && <span className="pin port" aria-label="Odesa" role="img" />}
  </span>;
}
