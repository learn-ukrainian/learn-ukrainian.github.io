import { Figure, gold, ink, skin } from '../../lesson-01/art/People';
import { Dinner, Street } from '../../lesson-01/art/Street';
import { Taxi } from '../../lesson-01/art/Tiles';
import { cream, Local, Hand, Sleeve } from './Meetings';

function StreetBase() {
  return (
    <>
      <rect width="350" height="218" fill="var(--sky)" />
      <circle cx="269" cy="33" r="21" fill="#ffdd81" />
      <path d="M22 30Q29 18 42 21Q61 -6 81 20Q97 16 104 30Z" fill="var(--cloud)" />
      <path d="M0 164V76H43V46H87V89H202V64H239V83H300V58H350V168Z" fill="var(--hill)" />
      <path d="M0 138H350V218H0Z" fill="var(--wall)" />
      <path d="M0 138H350M0 177H350M0 208H350M123 138L86 218M273 138L334 218" stroke="#ba703c" strokeWidth="2" />
    </>
  );
}

function Colonnade() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M10 146V53H150V146Z" fill="#bd7045" />
      <path d="M56 146V87A24 24 0 0 1 104 87V146Z" fill="#205453" />
      <path d="M80 89V143M58 91H102M72 112V121M88 112V121" stroke={gold} />
      {[16, 49, 111, 144].map((x) => (
        <g key={x} transform={`translate(${x} 60)`}>
          <path d="M-7 0H7L9 80H-9Z" fill={cream} />
          <path d="M-11 0H11V7H-11ZM-11 76H11V82H-11Z" fill={gold} />
        </g>
      ))}
      <path d="M-1 48L80 4L161 48V59H-1ZM0 141H160V149H0Z" fill={cream} />
      <path d="M19 43L80 13L141 43Z" fill="#e69d4b" />
      <circle cx="80" cy="32" r="7" fill="#c44729" />
    </g>
  );
}

function Terrace() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M0 9H150V137H0Z" fill="#da8342" />
      <path d="M15 133V49H135V133Z" fill="#245b60" />
      <path d="M54 52V130M96 52V130M17 76H134" stroke={cream} strokeWidth="4" />
      <path d="M0 22H150L157 60H-7Z" fill="#bd3d26" />
      <path d="M12 24L6 58M37 24L34 58M62 24L61 58M87 24L88 58M112 24L115 58M137 24L143 58" stroke={cream} strokeWidth="12" strokeLinecap="butt" />
      {[35, 114].map((x) => (
        <g key={x} transform={`translate(${x} 111)`}>
          <path d="M-32 34V-11H-19V15H19V-11H32V34" fill="#873c28" />
          <path d="M0 0V37M-15 37H15" strokeWidth="6" />
          <path d="M-29 -1H29L35 24H-35Z" fill={cream} />
          <path d="M-30 16H30" stroke="#bc4126" strokeWidth="5" />
          <path d="M-18 -14H-6Q-6 -5 -12 -5T-18 -14ZM9 -1V-19" fill={cream} />
          <circle cx="9" cy="-19" r="6" fill={gold} />
        </g>
      ))}
    </g>
  );
}

function Shop() {
  return (
    <svg width="142" height="182" overflow="hidden">
      <Street />
    </svg>
  );
}

function Caller() {
  return (
    <Local role="caller">
      <Sleeve d="M-25 94L-39 146" color="#8b3850" />
      <ellipse cx="-39" cy="146" rx="11" ry="9" fill={skin} stroke={ink} strokeWidth="2" />
      <Sleeve d="M25 94L46 121L64 95" color="#8b3850" />
      <g transform="translate(66 81) rotate(12)">
        <rect x="-12" y="-25" width="24" height="43" rx="5" fill="#344958" stroke={ink} strokeWidth="3" />
        <circle cx="5" cy="-17" r="4" fill="var(--metal)" />
      </g>
      <Hand x={60} y={97} />
    </Local>
  );
}

export function Corner() {
  return (
    <>
      <StreetBase />
      <g transform="translate(250 12) scale(.71)">
        <Shop />
      </g>
      <g transform="translate(128 19) scale(.86)">
        <Terrace />
      </g>
      <g transform="translate(-3 10) scale(.9)">
        <Colonnade />
      </g>
      <path d="M0 157H350V200H0Z" fill="#677a82" />
      <path d="M0 157H350M0 200H350" stroke={cream} strokeWidth="4" />
      <path d="M0 173H350M0 186H350" stroke={ink} strokeWidth="2" />
      <g transform="translate(41 90) scale(.83)">
        <Caller />
      </g>
    </>
  );
}

export function Car() {
  return (
    <>
      <StreetBase />
      <path d="M0 126H350V171H0Z" fill="#65747a" />
      <path d="M0 172H350" stroke={cream} strokeWidth="5" />
      <g transform="translate(134 -27) scale(1.23)">
        <Taxi />
      </g>
      <g transform="translate(294 15) scale(1.23)">
        <Local role="traveller" flip />
      </g>
    </>
  );
}

export function DinnerDoor() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M0 141H350V218H0Z" fill="var(--wood)" />
      <path d="M142 141V9Q175 4 208 9V141Z" fill="#21514b" stroke="#743922" strokeWidth="7" />
      <g transform="translate(175 19) scale(.59)">
        <Local role="waiter" />
      </g>
      <svg width="142" height="218" viewBox="32 0 142 218" overflow="hidden">
        <Dinner />
      </svg>
      <svg x="208" width="142" height="218" viewBox="176 0 142 218" overflow="hidden">
        <Dinner />
      </svg>
    </>
  );
}

export function Carton({ sign = false }: { sign?: boolean }) {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M0 0V-97L12 -117H65V-20L53 0Z" fill={gold} />
      <path d="M0 -97H53V0H0Z" fill={cream} />
      <path d="M53 -97L65 -117V-20L53 0Z" fill="#db7532" />
      <path d="M11 -118H65" stroke="#26575d" strokeWidth="8" />
      <path d="M6 -3H47" stroke="#31846c" strokeWidth="4" />
      <circle cx="27" cy="-32" r="19" fill="#f78018" stroke="#a34220" />
      <path d="M28 -49Q4 -47 7 -65Q23 -65 28 -49Q35 -68 48 -59Q42 -47 28 -49" fill="#347948" stroke="none" />
      <path d="M15 -32Q15 -40 22 -41" fill="none" stroke={cream} />
      {sign && (
        <text x="27" y="-71" textAnchor="middle" fill="#154e48" stroke="none" fontWeight="700" fontSize="21" fontFamily="Arial, sans-serif">
          СІК
        </text>
      )}
    </g>
  );
}

export function Kiosk({ customer = false }: { customer?: boolean }) {
  return (
    <>
      <rect width="350" height="218" fill="#a24427" />
      <rect x="14" y="24" width="322" height="143" fill="#442d31" stroke={ink} strokeWidth="5" />
      <path d="M17 81H333" stroke="#bb6c3e" strokeWidth="7" />
      <g transform={customer ? 'translate(233 24) scale(-.97 .97)' : 'translate(238 22)'}>
        <Local role="seller" />
      </g>
      {[29, 78, 127].map((x) => (
        <g key={x} transform={`translate(${x} 155) scale(.68)`}>
          <Carton />
        </g>
      ))}
      <path d="M15 24H181V159H15Z" fill="#76bec2" opacity=".17" />
      <path d="M22 103L63 47M110 109L149 56M127 111L161 65" stroke={cream} strokeWidth="6" opacity=".5" />
      <path d="M181 27V160" stroke="#da7939" strokeWidth="8" />
      <path d="M0 0H350V32H0Z" fill="#e8572e" />
      <path d="M20 0L10 32M68 0L61 32M119 0L116 32M172 0V32M224 0L227 32M277 0L283 32M329 0L339 32" stroke={cream} strokeWidth="23" strokeLinecap="butt" />
      <path d="M0 33H350M0 155H350V174H0Z" fill={cream} stroke={ink} strokeWidth="4" />
      <rect y="176" width="350" height="42" fill="#a24427" />
      <path d="M0 195H350" stroke="#da7939" strokeDasharray="9 15" strokeWidth="27" strokeLinecap="butt" />
      {customer && <Figure who="Maksym" x={83} y={47} scale={1.44} />}
    </>
  );
}

function Dog() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M58 37Q83 29 76 8Q94 39 61 47Z" fill="#dc842c" />
      <path d="M7 23Q14 15 26 24L57 29Q72 31 65 64H53L49 47H26L22 64H11Z" fill="#f2bc61" />
      <path d="M8 26L26 30" stroke="#b53b22" strokeWidth="7" />
      <path d="M-7 10Q-4 -5 16 0Q35 8 21 24Q4 35 -17 22L-18 11Z" fill="#f2bc61" />
      <path d="M14 4Q40 -2 31 22Q20 34 14 4Z" fill="#71382a" />
      <circle cx="1" cy="10" r="2" fill={ink} />
      <ellipse cx="-17" cy="12" rx="5" ry="4" fill={ink} />
    </g>
  );
}

export function Conversation() {
  return (
    <>
      <StreetBase />
      <path d="M0 0H93L181 19V139L94 156H0Z" fill="var(--wall)" />
      <path d="M94 0L181 19V139L94 156Z" fill="#c8773f" />
      <path d="M0 20H94L181 38M0 146H94L181 130" fill="none" stroke="#783521" strokeWidth="6" />
      <ellipse cx="191" cy="205" rx="148" ry="8" fill="#b77443" />
      <g transform="translate(69 13) scale(.84)">
        <Caller />
      </g>
      <g transform="translate(266 8) scale(.87)">
        <Local role="walker" flip />
      </g>
      <path d="M234 135Q181 121 158 166" fill="none" stroke={ink} strokeWidth="3" />
      <g transform="translate(142 139)">
        <Dog />
      </g>
    </>
  );
}

export function Mystery() {
  return (
    <>
      <StreetBase />
      <g transform="translate(-4 2) scale(1.15)">
        <Colonnade />
      </g>
      <g transform="translate(295 6) scale(.88)">
        <Local role="passer" flip />
      </g>
      <ellipse cx="179" cy="195" rx="77" ry="10" fill="#a4613e" />
      <g stroke={ink} strokeWidth="3">
        <path d="M197 174H214V192L229 196V202H197Z" fill="#7595a2" />
        <path d="M203 184V197H218" stroke="#e6faf8" fill="none" />
        <path
          d="M109 186L123 142L131 81Q136 57 160 60Q173 44 202 63L223 80L232 139L246 183Q225 193 207 182Q192 191 167 186Q146 180 136 190Z"
          fill="#adb1bc"
        />
        <path d="M143 91Q149 125 130 175M159 68Q184 89 206 73M214 94L227 169M162 118L158 173" stroke="#656471" strokeWidth="5" fill="none" />
        <path d="M153 75Q163 88 182 91M181 110L198 172" stroke="#e3e1df" strokeWidth="6" fill="none" />
      </g>
    </>
  );
}

export function Traveller() {
  return (
    <>
      <StreetBase />
      <g transform="translate(74 0) scale(.87)">
        <Shop />
      </g>
      <g transform="translate(199 9) scale(.96)">
        <Terrace />
      </g>
      <g transform="translate(60 16) scale(.84)">
        <Local role="traveller" />
      </g>
      <g stroke={ink} strokeWidth="3">
        <path d="M93 160V137H114V160" fill="none" strokeWidth="5" />
        <path d="M87 197V205M122 197V205" strokeWidth="9" />
        <rect x="77" y="151" width="56" height="49" rx="8" fill="#c0442b" />
        <path d="M91 159V191M104 159V191M117 159V191" stroke={gold} strokeWidth="4" />
      </g>
    </>
  );
}

export function Tickets() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <rect x="49" y="12" width="252" height="153" fill="var(--window)" stroke="#743922" strokeWidth="10" />
      <g transform="translate(193 21) scale(1.05)">
        <Local role="seller" flip />
      </g>
      <path d="M56 19H295V157H56Z" fill="var(--metal)" opacity=".16" />
      <path d="M68 81L104 32M78 99L124 37M258 102L283 67" stroke={cream} strokeWidth="6" opacity=".58" />
      <path d="M98 161V136Q99 114 125 114H214Q241 114 241 136V161" fill="#204343" stroke={cream} strokeWidth="4" />
      <path d="M0 160H350V218H0Z" fill="var(--wood)" stroke="#733f32" strokeWidth="5" />
      <path d="M185 123L149 143" stroke={skin} strokeWidth="22" />
      <g transform="translate(148 146) rotate(-23)" stroke={ink} strokeWidth="3">
        <path d="M-46 -19H46V19H-46Z" fill="#82bc8e" />
        <circle r="13" fill="#226b63" />
        <path d="M-36 -9V9M36 -9V9" stroke={cream} strokeWidth="5" />
      </g>
      <Hand x={189} y={132} flip />
      <path d="M10 222L85 167Q113 139 121 150L103 167L139 159Q151 162 145 171L94 196L66 221" fill={skin} stroke={ink} strokeWidth="3" />
      <path d="M0 196L50 173L82 218H0Z" fill="#205453" stroke={ink} strokeWidth="3" />
    </>
  );
}

export function CinemaSign() {
  return (
    <g fontFamily="Arial, sans-serif" fontWeight="700" textAnchor="middle">
      <rect width="350" height="218" fill="#233d56" />
      <path d="M328 9Q306 26 337 39Q298 43 309 13Z" fill={cream} />
      <path d="M0 181H350V218H0Z" fill="#557287" />
      <path d="M30 183V35H296V183Z" fill="#8d3527" stroke={ink} strokeWidth="4" />
      <path d="M54 183V66H274V183L346 218H4Z" fill="var(--wall)" />
      <path d="M69 84H143V182H69ZM106 84V182" fill="#255d62" stroke={ink} strokeWidth="4" />
      <path d="M94 132V144M118 132V144" stroke={cream} strokeWidth="5" />
      <rect x="168" y="115" width="87" height="50" fill="#234549" stroke={ink} strokeWidth="4" />
      <svg x="169" y="116" width="85" height="50" overflow="hidden">
        <g transform="translate(43 2) scale(.5)">
          <Local role="seller" />
        </g>
      </svg>
      <path d="M159 164H264" stroke="#743922" strokeWidth="8" />
      <rect x="17" y="9" width="285" height="62" rx="8" fill="#245653" stroke={gold} strokeWidth="5" />
      <path d="M26 17H294V63H26Z" stroke={cream} strokeWidth="4" strokeDasharray="1 9" fill="none" />
      <text x="160" y="54" fontSize="39" letterSpacing="4" fill="#fffbc5">
        КІНО
      </text>
      <text x="211" y="106" fontSize="27" fill={ink}>
        КАСА
      </text>
    </g>
  );
}

export function Shelf() {
  return (
    <>
      <rect width="350" height="218" fill="#2c5256" />
      <path d="M0 0H350M0 142H350" stroke="var(--metal)" strokeWidth="15" />
      {[28, 107, 186, 265].map((x) => (
        <g key={x} transform={`translate(${x} 135)`}>
          <Carton sign />
        </g>
      ))}
      <rect y="150" width="350" height="68" fill="var(--wall)" />
      <rect x="65" y="153" width="220" height="52" rx="6" fill={gold} stroke={ink} strokeWidth="3" />
      <text x="175" y="190" fontFamily="Arial, sans-serif" textAnchor="middle" fill={ink} fontWeight="700" fontSize="31">
        ЦІНА 49,90
      </text>
    </>
  );
}
