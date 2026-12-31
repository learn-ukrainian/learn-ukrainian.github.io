import { Figure, gold, ink, skin } from '../../lesson-01/art/People';
import { Drinks } from '../../lesson-01/art/Tiles';
import { Mug } from '../../lesson-01/art/Rooms';
import { cream, Local, Hand, Sleeve, Offering } from './Meetings';

export function Kitchen() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M0 73H350V145H0Z" fill={cream} />
      <path d="M0 82H350M0 111H350M0 140H350" stroke="#d09c64" strokeWidth="2" />
      {Array.from({ length: 12 }, (_, i) => (
        <path key={i} d={`M${i * 30} 73V145`} stroke="#d09c64" strokeWidth="2" />
      ))}
      <path d="M0 0H350V67H0ZM0 143H350V218H0Z" fill="#438479" stroke="#194b46" strokeWidth="4" />
      <path d="M72 0V66M178 0V66M284 0V66" stroke="#194b46" strokeWidth="3" />
      <path d="M60 39V52M84 39V52M166 39V52M190 39V52M272 39V52M296 39V52" stroke={gold} strokeWidth="5" />
      <path d="M0 143H350" stroke="#773825" strokeWidth="8" />
    </>
  );
}

export function Table() {
  return (
    <>
      <path d="M-5 167L355 153V223H-5Z" fill="var(--wood)" stroke="#773825" strokeWidth="4" />
      <path d="M0 194L350 179M71 218L350 204" stroke="#a35532" strokeWidth="2" />
    </>
  );
}

function Coffee() {
  return (
    <>
      <ellipse cy="145" rx="86" ry="18" fill={cream} stroke={ink} strokeWidth="4" />
      <ellipse cy="145" rx="69" ry="11" fill="none" stroke="#247369" strokeWidth="3" />
      <svg x="-57" width="134" height="144" viewBox="-57 0 134 144" overflow="hidden">
        <Drinks coffee />
      </svg>
    </>
  );
}

function Paper() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M-41 -105H41L30 -4Q0 5 -30 -4Z" fill={cream} />
      <path d="M-37 -72H37L33 -30H-33Z" fill="#c44729" />
      <path d="M-34 -51H34" stroke="white" strokeDasharray="6 8" strokeWidth="8" strokeLinecap="butt" />
      <path d="M-46 -99V-109H-41L-38 -118H38L41 -109H46V-99ZM-41 -109H41" fill="#234549" />
    </g>
  );
}

export function Pair() {
  return (
    <>
      <Kitchen />
      <Table />
      {[92, 258].map((x) => (
        <g key={x} transform={`translate(${x} 187)`}>
          <ellipse rx="55" ry="8" fill="#994e2c" />
          <Paper />
        </g>
      ))}
    </>
  );
}

function Bottle() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M-13 -121H13V-94Q13 -86 27 -79Q34 -74 34 -61V-7Q33 4 0 4T-34 -7V-61Q-34 -74 -27 -79Q-13 -86 -13 -94Z" fill="#d0eddf" />
      <path d="M-29 -64Q-17 -69 1 -64T29 -64V-7Q0 2 -29 -7Z" stroke="none" fill="#7ee21c" />
      <path d="M-18 -125H18V-111H-18Z" fill="#be462c" />
      <path d="M-22 -63V-22M-6 -101V-94" stroke="white" strokeWidth="6" />
      <path d="M22 -61V-12" stroke="#37923f" strokeWidth="5" />
    </g>
  );
}

function Wood() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M-20 1L-14 -64H7L12 1Q0 13 -20 1Z" fill="#c27339" />
      <path d="M-62 -54L-69 -94L-10 -119L49 -88L44 -49Z" fill="#eeac57" />
      <path d="M-55 -89L-8 -110L20 -94M-51 -62L-10 -60M-6 -37V-14" stroke="#ab5e2e" fill="none" />
      {[-43, -14, 15].map((cx) => (
        <circle key={cx} cx={cx} cy="-78" r="8" fill="#572e24" />
      ))}
      <circle cx="48" cy="-47" r="27" fill="#b55b2a" />
      <circle cx="48" cy="-47" r="20" fill="#ebaa58" />
      <path d="M48 -66V-27M29 -47H67" stroke="#a45627" strokeWidth="6" />
      <circle cx="48" cy="-47" r="6" fill={gold} />
    </g>
  );
}

export function Scarf() {
  return <path d="M-26 77Q2 90 23 73L27 90L19 93L29 128L10 132L3 97Q-16 99 -28 91Z" fill={gold} stroke={ink} strokeWidth="3" />;
}

export function Iryna({ item }: { item: 'paper' | 'black' | 'mug' | 'full' | 'wood' | 'bottle' }) {
  const holding = item === 'paper' || item === 'wood' || item === 'bottle';
  return (
    <>
      <Kitchen />
      {holding ? (
        <g transform="translate(103 6) scale(1.17)">
          <Offering who="Iryna" sleeve="M25 94L57 125L90 106" />
        </g>
      ) : (
        <g transform="translate(98 9) scale(1.33)">
          <Figure who="Iryna" x={0} y={0} pose="nod" />
          {item === 'full' && <Scarf />}
        </g>
      )}
      <Table />
      {holding ? (
        <g transform="translate(237 159) scale(1.07)">
          {item === 'wood' ? <Wood /> : item === 'paper' ? <Paper /> : <Bottle />}
          <g transform={item === 'wood' ? 'translate(-11 -28)' : 'translate(-31 -30)'}>
            <Hand x={0} y={0} />
          </g>
        </g>
      ) : item === 'black' ? (
        <>
          <path d="M359 138L303 129Q280 125 270 146L219 173L248 184L298 167L353 183" fill={skin} stroke={ink} strokeWidth="3" />
          <g transform="translate(212 25) scale(1.08)">
            <Coffee />
          </g>
          <path
            d="M355 169Q301 155 280 171L224 185Q211 191 235 194L251 194L227 196Q221 204 243 206L289 206L356 220"
            fill={skin}
            stroke={ink}
            strokeWidth="3"
          />
        </>
      ) : (
        <>
          <ellipse cx="227" cy="193" rx="76" ry="10" fill="#994e2c" />
          <g transform="translate(233 45) scale(.91)">
            <Mug />
          </g>
          {item === 'full' && (
            <>
              <path d="M354 127L315 133V162L357 181" fill={skin} stroke={ink} strokeWidth="3" />
              <g transform="translate(308 142) scale(1.4)">
                <Hand x={0} y={0} flip />
              </g>
            </>
          )}
        </>
      )}
    </>
  );
}

export function Glass({ milk = false, fruit = false }: { milk?: boolean; fruit?: boolean }) {
  return (
    <g transform="translate(115 166)" stroke={ink} strokeWidth="4">
      <ellipse rx="61" ry="9" stroke="none" fill="#a4572a" />
      <path d="M-52 -126H52L41 -3Q0 11 -41 -3Z" fill="#bde3df" />
      <ellipse cy="-126" rx="52" ry="10" fill="#def2e5" />
      <path d="M-45 -99H45L37 -10Q0 0 -37 -10Z" fill={milk ? '#fffdf1' : '#f5911b'} stroke="none" />
      <ellipse cy="-99" rx="45" ry="8" fill={milk ? 'white' : '#ffc638'} stroke="none" />
      <path d="M-35 -102L-31 -39" stroke="white" strokeWidth="7" opacity=".8" />
      {fruit && (
        <g transform="translate(44 -114)">
          <circle r="33" fill="#ff9b18" stroke="#bb4c1a" />
          <circle r="26" fill="#ffc638" stroke={cream} />
          <path d="M-26 0H26M0 -26V26M-18 -18L18 18M-18 18L18 -18" stroke={cream} />
        </g>
      )}
    </g>
  );
}

export function Tray() {
  return (
    <>
      <Kitchen />
      <Figure who="Iryna" x={83} y={7} pose="nod" scale={1.4} />
      <Table />
      <ellipse cx="218" cy="185" rx="122" ry="24" fill="#26726a" stroke={ink} strokeWidth="4" />
      <ellipse cx="218" cy="182" rx="111" ry="17" fill={cream} />
      <g transform="translate(89 74) scale(.66)">
        <Glass />
      </g>
      <g transform="translate(190 74) scale(.66)">
        <Glass milk />
      </g>
    </>
  );
}

function EmptyMug() {
  return (
    <>
      <svg x="-84" y="51" width="190" height="125" viewBox="-84 51 190 125" overflow="hidden">
        <Mug />
      </svg>
      <ellipse cx="-9" cy="66" rx="61" ry="9" fill="#efcf98" />
    </>
  );
}

export function Pot({ cocoa = false }: { cocoa?: boolean }) {
  return (
    <>
      <Kitchen />
      {cocoa ? (
        <g transform="translate(100 5) scale(1.21)">
          <Figure who="Iryna" x={0} y={0} />
          <Scarf />
        </g>
      ) : (
        <Figure who="Maksym" x={99} y={4} pose="nod" scale={1.13} />
      )}
      <Table />
      {cocoa ? (
        <>
          <g transform="translate(55 117) scale(.48)">
            <EmptyMug />
          </g>
          <g transform="translate(152 135) scale(.43)">
            <EmptyMug />
          </g>
          <path d="M360 105L313 82L312 115L353 148" fill={skin} stroke={ink} strokeWidth="3" />
          <path d="M270 114L334 86" stroke={ink} strokeWidth="16" />
          <Hand x={321} y={92} flip />
          <path d="M178 93H298L289 151Q237 169 188 151Z" fill="#c44c29" stroke={ink} strokeWidth="4" />
          <path d="M190 132H287" stroke={cream} strokeDasharray="7 9" strokeWidth="7" />
          <ellipse cx="238" cy="93" rx="60" ry="16" fill="#83452e" stroke={ink} strokeWidth="4" />
          <path d="M218 61q8 -11 0 -27M241 63q12 -10 3 -32" stroke="white" strokeWidth="6" fill="none" />
        </>
      ) : (
        <>
          <Sleeve d="M126 112L142 145L178 113" color="#20615f" />
          <g transform="translate(239 99) rotate(-13)" stroke={ink} strokeWidth="4">
            <path d="M-24 -21H-63V28H-27" fill="none" strokeWidth="11" />
            <path d="M-28 -27H28L40 50Q0 60 -40 50Z" fill="#214854" />
            <path d="M-31 -28L-43 -45H29V-28ZM-6 -54H7V-45H-6Z" fill="#36877a" />
            <path d="M-31 16H31" stroke={gold} strokeWidth="6" />
          </g>
          <Hand x={178} y={113} />
          <g transform="translate(92 104) scale(.58)">
            <Drinks coffee />
          </g>
        </>
      )}
    </>
  );
}

export function Service() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M154 147V50Q234 -13 314 50V147ZM234 20V147M154 77H314" fill="var(--window)" stroke="#773825" strokeWidth="6" />
      <g transform="translate(91 4) scale(1.15)">
        <Local role="waiter">
          <Sleeve d="M-25 94L-39 141" color="#fff7df" />
          <Sleeve d="M25 94L48 127L93 133" color="#fff7df" />
        </Local>
      </g>
      <Table />
      <ellipse cx="239" cy="195" rx="86" ry="11" fill="#9b4b28" />
      <Sleeve d="M143 147L180 159" color="#fff7df" />
      <g transform="translate(238 47) scale(.85)">
        <Coffee />
      </g>
      <path d="M172 150Q178 142 201 161L187 166L224 179Q206 195 170 171Q159 165 172 150Z" fill={skin} stroke={ink} strokeWidth="3" />
    </>
  );
}
