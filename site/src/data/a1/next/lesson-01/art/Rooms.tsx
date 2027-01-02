import { Bag, Figure, gold, ink } from './People';

export function Lift({ solo }: { solo?: 'chest' | 'stand' }) {
  return (
    <>
      <path d="M0 0H350V218H0Z" fill="var(--metal)" />
      <path d="M0 0L45 22H305L350 0M45 22V190L0 218M305 22V190L350 218M175 22V189" fill="none" stroke="#416068" strokeWidth="2" />
      <path d="M0 218L45 190H305L350 218" fill="#54727c" />
      <path d="M0 132L45 122H305L350 132" fill="none" stroke="#30505a" strokeWidth="7" />
      <path d="M0 130L45 120H305L350 130" fill="none" stroke="#fff1cf" strokeWidth="2" />
      <path d="M60 4H290L276 14H74Z" fill="#fffadc" />
      <rect x="151" y="24" width="48" height="19" rx="4" fill="#1b3640" />
      <path d="M158 37l7 -8 7 8M179 29l7 8 7 -8" fill="none" stroke={gold} strokeWidth="3" />
      <rect x="311" y="48" width="32" height="96" rx="5" fill="#36525c" />
      {[60, 77, 94, 111, 128].map((cy) => (
        <g key={cy}>
          <circle cx="320" cy={cy} r="5" fill="#eef5ed" />
          <circle cx="334" cy={cy} r="5" fill={cy === 94 ? gold : '#eef5ed'} />
        </g>
      ))}
      {solo ? (
        <Figure who="Maksym" x={175} y={46} scale={1.1} pose={solo} />
      ) : (
        <>
          <ellipse cx="93" cy="204" rx="54" ry="6" fill="#304e59" />
          <ellipse cx="246" cy="204" rx="58" ry="6" fill="#304e59" />
          <Figure who="Iryna" pose="plant" x={88} y={31} scale={0.77} />
          <Figure who="Maksym" pose="shopping" x={233} y={20} scale={0.82} flip />
        </>
      )}
      <path d="M6 0V218M347 0V218" stroke="#233d48" strokeWidth="8" />
    </>
  );
}

function GardenWindow({ empty }: { empty: boolean }) {
  return (
    <g transform="translate(149 15)">
      <rect width="179" height="129" fill="var(--sky)" />
      <circle cx="67" cy="21" r="14" fill="#ffda79" />
      <path d="M0 77Q35 31 107 65T179 56V128H0Z" fill="var(--hill)" />
      <path d="M0 92Q72 71 179 89V128H0Z" fill="#81a349" />
      <path d="M10 128L90 88H105L58 128" fill="#edbc75" />
      <path d="M142 99V34" stroke="#763c2a" strokeWidth="9" />
      <path d="M143 72C85 62 110 16 131 15Q164 -4 179 32V62Q166 73 143 72Z" fill="#15544a" />
      {[
        [123, 40],
        [154, 26],
        [160, 53],
      ].map(([x, y]) => (
        <circle key={x} cx={x} cy={y} r="6" fill="#ef5d36" />
      ))}
      {!empty && <Figure who="Dad" x={93} y={10} scale={0.48} flip />}
      {[8, 26, 138, 156].map((x, i) => (
        <g key={x} transform={`translate(${x} ${126 - (i % 2) * 9})`}>
          <path d="M0 8V-22M0 -3L-9 -10M0 -8L9 -16" stroke="#15544a" strokeWidth="4" />
          <circle cy="-24" r="8" fill="#ffbd3e" />
          <circle cy="-24" r="4" fill="#63342b" />
        </g>
      ))}
      <path d="M0 0H179V129H0ZM47 0V129" fill="none" stroke="#743922" strokeWidth="7" />
      <path d="M-8 131H187" stroke="#a9572c" strokeWidth="9" />
    </g>
  );
}

function KitchenWall({ empty = false }: { empty?: boolean }) {
  return (
    <>
      <path d="M0 0H350V218H0Z" fill="var(--wall)" />
      <path d="M0 103H137V162H0ZM0 123H137M0 143H137M29 103V162M58 103V162M87 103V162M116 103V162" fill="#fff1cf" stroke="#d09c64" strokeWidth="2" />
      <path d="M0 0H121V81H0" fill="#438479" stroke="#194b46" strokeWidth="4" />
      <path d="M59 0V81" stroke="#194b46" strokeWidth="3" />
      <path d="M48 51V66M71 51V66" stroke={gold} strokeWidth="5" />
      <GardenWindow empty={empty} />
      <path d="M0 159H350V218H0Z" fill="#377368" />
      <path d="M0 159H350" stroke="#773825" strokeWidth="9" />
    </>
  );
}

function Table() {
  return (
    <>
      <path d="M0 181L350 166V218H0Z" fill="var(--wood)" stroke="#773825" strokeWidth="3" />
      <path d="M0 198L350 181M83 218L350 202" stroke="#a35532" strokeWidth="2" />
    </>
  );
}

export function Kitchen() {
  return (
    <>
      <KitchenWall />
      <path d="M17 188V126Q17 111 33 111H142V183" fill="#934528" stroke={ink} strokeWidth="4" />
      <Figure who="Mum" x={81} y={17} scale={1.18} pose="table" />
      <Table />
      <ellipse cx="233" cy="199" rx="54" ry="7" fill="#994e2c" />
      {[209, 232, 252].map((cx, i) => (
        <g key={cx}>
          <path d={`M${cx} 165l-4 -14`} stroke={ink} strokeWidth="3" />
          <circle cx={cx} cy="170" r="13" fill={i === 1 ? '#efb731' : '#cc3d22'} stroke={ink} strokeWidth="2" />
        </g>
      ))}
      <path d="M185 174H279Q270 201 231 199Q198 198 185 174Z" fill="#fff1cf" stroke={ink} strokeWidth="3" />
      <path d="M198 182H267" stroke="#266f66" strokeWidth="5" strokeDasharray="7 6" />
    </>
  );
}

export function Hallway() {
  return (
    <>
      <path d="M0 0H350V218H0Z" fill="var(--wall)" />
      <path d="M0 147H350V218H0Z" fill="var(--wood)" />
      <path d="M0 152H350M0 193L350 182M102 147L68 218M266 147L304 218" stroke="#9b4b28" strokeWidth="3" />
      <path d="M142 169V8H321V169" fill="#19594a" stroke="#763c2a" strokeWidth="11" />
      <path d="M151 15H312V169H151Z" fill="var(--wall)" />
      <path d="M151 15H312V62H151ZM151 91H312V154H151Z" fill="#438479" />
      <path d="M151 91H312M151 62H312M195 15V62M267 15V62" stroke="#194b46" strokeWidth="5" />
      <Figure who="Sister" pose="reading" x={233} y={14} scale={0.94} />
      <path d="M151 159H312V218H151Z" fill="#904222" />
      <path d="M151 172H312" stroke="#663823" strokeWidth="6" />
      <path d="M316 0L350 0V218L316 175Z" fill="#b86632" stroke="#743922" strokeWidth="4" />
      <path d="M326 107h17" stroke={gold} strokeWidth="6" />
      <path d="M0 28H115" stroke="#763c2a" strokeWidth="12" />
      <path d="M35 28V46M90 28V46" stroke={ink} strokeWidth="6" />
      <path d="M35 37L10 53L0 126L24 122L57 125L65 67Z" fill="#b43b25" stroke={ink} strokeWidth="3" />
      <path d="M18 49L35 75L47 50M35 75V119" fill="none" stroke={gold} strokeWidth="3" />
      <circle cx="90" cy="52" r="9" stroke={ink} strokeWidth="3" fill="none" />
      <path d="M86 61L82 81M94 61L99 72" stroke="#8c492a" strokeWidth="6" />
      <ellipse cx="94" cy="197" rx="86" ry="12" fill="#964623" />
      <g transform="translate(62 139)">
        <Bag blue />
      </g>
      <g transform="translate(128 145) scale(1.08)">
        <Bag />
      </g>
    </>
  );
}

export function Mug() {
  return (
    <g stroke={ink} strokeWidth="5">
      <path d="M43 69Q120 66 61 128H42" fill="none" strokeWidth="19" />
      <path d="M-73 66H54L44 149Q-7 179 -63 149Z" fill="#fff3d4" />
      <ellipse cx="-9" cy="66" rx="64" ry="11" fill="#733d2c" />
      <path d="M-24 43q10 -12 0 -31M3 42q10 -16 0 -26" stroke="#fff5df" strokeWidth="7" fill="none" />
      <path d="M-65 99H47M-64 123H46" stroke="#b53b22" strokeWidth="6" />
      <path d="M-58 111H44" stroke="#b53b22" strokeWidth="9" strokeDasharray="10 8" />
    </g>
  );
}

export function Saturday() {
  return (
    <>
      <KitchenWall empty />
      <rect x="22" y="146" width="93" height="72" fill="#fff5df" stroke={ink} strokeWidth="3" />
      <path d="M23 148H114M35 165H106" stroke={ink} strokeWidth="6" strokeDasharray="8 12" />
      <path d="M38 116H91V144H38Z" fill="#20615f" stroke={ink} strokeWidth="3" />
      <path d="M32 116H96M60 111H70" stroke={ink} strokeWidth="6" />
      <path d="M26 192H313V218H26Z" fill="var(--wood)" />
      <Figure who="Dad" pose="robe" x={134} y={18} scale={0.84} flip />
      <path d="M183 178L350 165V218H160Z" fill="var(--wood)" stroke="#773825" strokeWidth="4" />
      <ellipse cx="244" cy="195" rx="47" ry="7" fill="#9b4b28" />
      <g transform="translate(246 113) scale(.5)">
        <Mug />
      </g>
      <path d="M0 218V0H350V218H315V12H25V218Z" fill="#733f32" />
      <path d="M319 218V8H20V218" stroke="#da8e43" fill="none" strokeWidth="5" />
      <path d="M327 126H349" stroke={gold} strokeWidth="9" />
    </>
  );
}

export function Note({ message, signature }: { message?: string; signature?: string }) {
  return (
    <>
      <path d="M0 0H350V218H0Z" fill="var(--wood)" />
      <path d="M0 42L350 16M0 105L350 79M0 168L350 142M0 231L350 205" stroke="#a35532" strokeWidth="3" />
      <ellipse cx="64" cy="158" rx="56" ry="9" fill="#994e2c" />
      <g transform="translate(58 48) scale(.65)">
        <Mug />
      </g>
      <path d="M130 48H342V190H130Z" fill="#984e2d" />
      <path d="M124 40H336V182H124Z" fill="#fff" stroke={ink} strokeWidth="2" />
      <path d="M133 103H327M133 160H327" stroke="#a6c1bf" strokeWidth="1.5" />
      {message && <image x="131" y="73" width="198" height="46" href={message} />}
      {signature && <image x="131" y="130" width="198" height="46" preserveAspectRatio="xMinYMid meet" href={signature} />}
    </>
  );
}
