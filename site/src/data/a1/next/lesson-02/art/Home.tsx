import { Bag, Figure, gold, ink } from '../../lesson-01/art/People';
import { Kitchen as FamilyKitchen } from '../../lesson-01/art/Rooms';
import { Cat, Poppy } from '../../lesson-01/art/Tiles';
import { Table, Glass, Kitchen } from './Drinks';
import { cream, Hand, Offering, Sleeve } from './Meetings';
import { Carton } from './Town';

function Orchard() {
  return (
    <>
      <rect width="350" height="218" fill="var(--sky)" />
      <circle cx="140" cy="33" r="25" fill="#ffda79" />
      <path d="M0 114Q50 63 174 95T350 78V218H0Z" fill="var(--hill)" />
      <path d="M0 141Q141 105 350 145V218H0Z" fill="#81a349" />
      <path d="M43 218L141 126H160L120 218" fill="#edbc75" />
      <path d="M282 169V55M282 111L240 81" stroke="#763c2a" strokeWidth="17" />
      <path d="M282 117C190 108 213 31 246 27Q291 -16 336 28Q391 78 323 113Z" fill="#15544a" />
      {[
        [244, 65],
        [280, 33],
        [321, 56],
        [294, 86],
      ].map(([x, y]) => (
        <circle key={x} cx={x} cy={y} r="10" fill="#ef5d36" />
      ))}
      {[19, 47, 290, 328].map((x, i) => (
        <g key={x} transform={`translate(${x} ${190 - (i % 2) * 13})`}>
          <path d="M0 7V-27M0 -7L-12 -14M0 -15L12 -24" stroke="#15544a" strokeWidth="6" />
          <circle cy="-33" r="12" fill={gold} />
          <circle cy="-33" r="6" fill={ink} />
        </g>
      ))}
    </>
  );
}

export function Garden() {
  return (
    <>
      <Orchard />
      <ellipse cx="151" cy="196" rx="120" ry="9" fill="#426d3f" />
      <Figure who="Tom" x={97} y={14} scale={0.8} />
      <Figure who="Dad" x={208} y={9} scale={0.83} flip />
    </>
  );
}

export function Vase() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M0 151H350V218H0Z" fill="var(--wood)" />
      <ellipse cx="108" cy="188" rx="79" ry="9" fill="#994e2c" />
      <ellipse cx="257" cy="189" rx="48" ry="7" fill="#994e2c" />
      <g transform="translate(95 17)">
        <Cat />
      </g>
      <g transform="translate(254 130) scale(.8)">
        <Poppy />
      </g>
      <path d="M231 120H277L272 135Q305 153 276 187Q253 196 231 187Q205 153 236 135Z" fill="#266b6c" stroke={ink} strokeWidth="4" />
      <path d="M226 156H282M227 171H281" stroke={cream} strokeWidth="6" strokeDasharray="6 7" />
      <path d="M233 128H275" stroke={gold} strokeWidth="4" />
    </>
  );
}

export function Window({ scene }: { scene: 'chair' | 'sofa' | 'mum' }) {
  return (
    <>
      <Kitchen />
      {scene === 'chair' ? (
        <>
          <svg x="147" width="203" height="218" viewBox="147 0 203 218" overflow="hidden">
            <FamilyKitchen />
          </svg>
          <rect x="14" y="52" width="131" height="135" rx="9" fill="#934528" stroke={ink} strokeWidth="4" />
          <rect x="23" y="67" width="113" height="94" fill="var(--wall)" />
          <path d="M16 164H143V182H16Z" fill="#b45931" stroke={ink} strokeWidth="4" />
          <g transform="translate(70 32) scale(.78)">
            <Cat />
          </g>
        </>
      ) : (
        <>
          <svg x="146" y="15" width="181" height="132" viewBox="0 0 299 218" overflow="hidden">
            <Orchard />
            {scene === 'mum' ? (
              <Figure who="Mum" x={170} y={6} scale={0.8} />
            ) : (
              <>
                <path d="M280 222V109L264 68M274 120L187 117" stroke="#652f23" strokeWidth="16" fill="none" />
                <g transform="translate(215 5) scale(.65)">
                  <Cat />
                </g>
              </>
            )}
          </svg>
          <path d="M146 15H327V147H146ZM198 15V147" stroke="#743922" strokeWidth="7" fill="none" />
          <path d="M138 148H336" stroke="#a9572c" strokeWidth="9" />
        </>
      )}
      {scene === 'sofa' ? (
        <>
          <path d="M0 0H142V177H0Z" fill="var(--wall)" />
          <path d="M0 96Q130 84 139 157H350V218H0Z" fill="#b44d30" stroke={ink} strokeWidth="4" />
          <path d="M159 199H350M253 158V218" stroke="#743922" strokeWidth="4" />
          <Figure who="Tom" x={85} y={9} pose="sit" scale={1.21} />
        </>
      ) : (
        <Table />
      )}
    </>
  );
}

function Fence() {
  return (
    <g stroke={ink} strokeWidth="3" fill="#337a76">
      <path d="M0 125H350V138H0ZM0 167H350V180H0Z" fill="#794029" />
      {[3, 33, 63, 93, 123, 153, 183, 213, 243, 273, 303, 333].map((x) => (
        <path key={x} d={`M${x} 208v-94l11 -12 11 12v94Z`} />
      ))}
      <path d="M90 105H265V115H90ZM90 189H265V199H90Z" fill="#86b299" />
      <path d="M90 109V200M265 109V200" strokeWidth="6" />
      <circle cx="246" cy="144" r="6" fill={gold} />
    </g>
  );
}

export function Boots() {
  return (
    <>
      <Orchard />
      <path d="M0 10H94L175 46V155H0Z" fill="var(--wall)" stroke="#773825" strokeWidth="4" />
      <path d="M0 8H98L184 46H0Z" fill="#b0422a" />
      <path d="M95 60H153V112H95ZM124 60V112M95 83H153" fill="var(--window)" stroke="#773825" strokeWidth="4" />
      <g transform="translate(178 47)" stroke={ink} strokeWidth="3">
        <path d="M0 67V37L27 31L47 4H110L132 32L160 41V67Z" fill="#266592" />
        <path d="M37 31L53 11H78V31ZM85 11H106L123 31H85Z" fill={cream} />
        {[28, 131].map((cx) => (
          <g key={cx}>
            <circle cx={cx} cy="67" r="16" fill={ink} />
            <circle cx={cx} cy="67" r="7" fill="var(--metal)" />
          </g>
        ))}
        {[67, 94].map((x) => (
          <g key={x} transform={`translate(${x} 70)`}>
            <path d="M-6 0H9V22H-6Z" fill="#213e4c" />
            <path d="M-7 12H12V40H-11V26Q-11 20 -7 20Z" fill="#9c4a26" />
            <path d="M-10 38H12M-4 17H10" strokeWidth="5" />
            <path d="M-4 26H5M-4 31H5" stroke={gold} strokeWidth="2" />
          </g>
        ))}
      </g>
      <svg width="85" height="218" overflow="hidden">
        <Fence />
      </svg>
      <path d="M109 165V206M302 165V206M116 132V181M207 132V181" stroke={ink} strokeWidth="9" />
      <path d="M94 128H221V141H94ZM94 148H221V161H94ZM94 169H317L325 184H86Z" fill="#c56c32" stroke={ink} strokeWidth="3" />
    </>
  );
}

export function Gate() {
  return (
    <>
      <Orchard />
      <Fence />
      <path d="M271 111L162 124L171 207L281 190Z" fill="#34766e" stroke={ink} strokeWidth="4" />
      <path d="M185 128L193 198M213 123L221 194M240 118L248 190M263 115L270 186" stroke="#205453" strokeWidth="4" />
      <path d="M168 125L269 112M174 203L278 187" stroke="#86b299" strokeWidth="6" />
      <g transform="translate(218 29) rotate(13 0 93) scale(.76)">
        <Figure who="Child" x={0} y={0} pose="sit" />
        <Sleeve d="M-25 94L-39 141L-14 145" color="#bc4126" />
        <Sleeve d="M25 94L39 141L14 145" color="#bc4126" />
        <path d="M-61 155L76 105" stroke={ink} strokeWidth="15" />
        <path d="M-61 155L76 105" stroke="#86b299" strokeWidth="9" />
        <Hand x={-15} y={139} />
        <Hand x={18} y={125} flip />
      </g>
      <g transform="translate(68 3) scale(1.09)">
        <Figure who="Maksym" x={0} y={0} />
        <g transform="rotate(-12 48 124)">
          <rect x="19" y="80" width="58" height="84" rx="6" fill="#bb783a" stroke={ink} strokeWidth="3" />
          <path d="M22 84L48 106L75 84M48 107V161" fill="none" stroke="#743922" strokeWidth="3" />
        </g>
        <Sleeve d="M25 94L37 142L64 134" color="#20615f" />
        <Hand x={65} y={134} />
      </g>
    </>
  );
}

function Fridge() {
  return (
    <g stroke="#284654" strokeWidth="4">
      <rect x="206" y="9" width="132" height="191" rx="10" fill="var(--metal)" />
      <path d="M208 68H336M223 31V53M223 82V126" />
      <path d="M244 21H319M250 80H319" stroke={cream} strokeWidth="3" />
    </g>
  );
}

export function HiddenGlass() {
  return (
    <>
      <Kitchen />
      <path d="M0 0H144V193H0Z" fill="var(--wall)" stroke="#743922" strokeWidth="9" />
      <Fridge />
      <Figure who="Maksym" x={69} y={9} scale={0.83} pose="nod" />
      <Table />
      <g transform="translate(158 106) scale(1.58)">
        <Bag blue />
      </g>
      <ellipse cx="230" cy="198" rx="54" ry="7" fill="#994e2c" />
      <g transform="translate(153 86) scale(.66)">
        <Glass fruit />
      </g>
    </>
  );
}

export function Jug() {
  return (
    <>
      <Kitchen />
      <Fridge />
      <g transform="translate(84 5) scale(1.14)">
        <Offering who="Tom" sleeve="M25 94L46 131L65 118" />
        <path d="M88 96Q35 91 80 136H90" fill="none" stroke={ink} strokeWidth="10" />
        <path d="M79 78H147L127 99Q163 155 108 156Q64 156 85 102Z" fill="#24796a" stroke={ink} strokeWidth="3" />
        <path d="M90 116H132M89 133H133" stroke={gold} strokeWidth="5" strokeDasharray="6 6" />
        <Hand x={65} y={116} />
      </g>
    </>
  );
}

export function GardenPhoto() {
  return (
    <>
      <Orchard />
      <Figure who="Tom" x={194} y={29} scale={0.52} flip />
      <path d="M0 0H142V218H0Z" fill="var(--wall)" />
      <path d="M5 218V17H122V218" stroke="#743922" strokeWidth="9" fill="#205453" />
      <Figure who="Mum" x={64} y={29} scale={1.22} />
      <g transform="translate(241 195) scale(.14)">
        <Poppy />
      </g>
      <rect x="3" y="3" width="344" height="212" fill="none" stroke={cream} strokeWidth="7" />
    </>
  );
}

export function Jar({ top, bottom }: { top?: string; bottom?: string }) {
  return (
    <>
      <rect width="350" height="218" fill="var(--metal)" />
      <rect x="10" y="-10" width="216" height="250" fill="#d2e8df" stroke="#284654" strokeWidth="4" />
      <path d="M16 25H220M16 183H220M239 0V218" stroke="#598780" strokeWidth="7" />
      <path d="M30 74Q30 56 48 54V41H186V54Q204 56 204 74V168Q204 178 189 178H45Q30 178 30 168Z" fill="#faa328" stroke={ink} strokeWidth="3" />
      <rect x="42" y="33" width="151" height="20" rx="5" fill="#c44729" stroke={ink} strokeWidth="3" />
      <path d="M56 39H181" stroke={gold} strokeWidth="5" strokeDasharray="4 9" />
      <rect x="35" y="73" width="164" height="83" fill="white" stroke={ink} strokeWidth="2" />
      {!top && !bottom && <path d="M40 107H194M40 143H194" stroke="#a6c1bf" strokeWidth="1.5" />}
      {top && <image x="40" y="79" width="154" height="35" href={top} />}
      {bottom && <image x="40" y="115" width="154" height="35" href={bottom} />}
      <g transform="translate(258 174)">
        <Carton />
      </g>
      <path d="M246 144H344V183H246Z" fill="#71b3bc" stroke="#284654" strokeWidth="3" />
      <path d="M256 153H330" stroke="#d2e8df" strokeWidth="4" />
    </>
  );
}
