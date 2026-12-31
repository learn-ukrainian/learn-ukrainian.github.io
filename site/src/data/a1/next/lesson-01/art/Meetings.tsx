import { Figure, gold, ink, type Person } from './People';
import { Cross } from './Street';

function Room() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M0 162H350V218H0Z" fill="var(--wood)" />
      <path d="M0 162H350" stroke="#783521" strokeWidth="5" />
    </>
  );
}

function Clock({ hour }: { hour: number }) {
  return (
    <g transform="translate(292 51)" stroke={ink}>
      <circle r="37" fill="#fff8d8" strokeWidth="4" />
      {Array.from({ length: 12 }, (_, i) => (
        <path key={i} d="M0 -31V-27" transform={`rotate(${i * 30})`} strokeWidth="2" />
      ))}
      <path d="M0 0V-22" strokeWidth="3" />
      <path d="M0 0V-15" transform={`rotate(${hour * 30})`} strokeWidth="5" />
      <circle r="3" fill="#c4462b" />
    </g>
  );
}

export function Pharmacy({ leaving = false }: { leaving?: boolean }) {
  return (
    <>
      <Room />
      <g transform={leaving ? 'translate(85 49) scale(2)' : 'translate(52 48) scale(1.7)'}>
        <Cross />
      </g>
      {!leaving && (
        <>
          <Clock hour={12} />
          <Figure who="Visitor" x={99} y={35} scale={0.76} />
        </>
      )}
      <Figure who="Pharmacist" x={leaving ? 199 : 212} y={20} scale={1.06} flip />
      <path d="M137 142H350V218H137Z" fill="#256858" />
      <path d="M136 142H350" stroke={ink} strokeWidth="6" />
      {[244, 269, 294].map((x) => (
        <g key={x} transform={`translate(${x} 108)`}>
          <rect width="21" height="31" fill="#fff3cf" stroke={ink} strokeWidth="2" />
          <rect width="21" height="9" y="7" fill="#da562e" />
        </g>
      ))}
      {leaving && <path d="M0 0H35V218H0ZM315 0H350V218H315Z" fill="#35626a" />}
    </>
  );
}

export function Door({ child = false }: { child?: boolean }) {
  return (
    <>
      <Room />
      <path d="M68 196V9H292V196Z" fill="var(--window)" stroke="#743922" strokeWidth="9" />
      <path d="M73 151H290V192H73Z" fill="#df9c50" />
      <path d="M90 164H268L284 187H79Z" fill="#8d3527" />
      <path d="M106 173H260" stroke={gold} strokeWidth="6" strokeDasharray="8 7" />
      {child ? <Figure who="Child" x={172} y={71} scale={0.5} pose="wave" /> : <Figure who="Grandmother" x={164} y={16} scale={0.74} />}
      <path d="M287 11L340 -13V220L287 192Z" fill="#a75628" stroke="#743922" strokeWidth="4" />
      <path d="M299 29L330 15V86L299 89ZM299 133L330 135V197L299 181Z" fill="#d87936" stroke="#743922" strokeWidth="2" />
      <path d="M303 112H326" stroke={gold} strokeWidth="8" />
      <rect x="28" y="84" width="17" height="27" rx="4" fill="#fff1cf" stroke={ink} strokeWidth="2" />
      <circle cx="36" cy="99" r="5" fill={ink} />
    </>
  );
}

export function Library() {
  return (
    <>
      <Room />
      <path d="M10 8H135V183H10Z" fill="#6d3423" />
      {[12, 58, 104].map((y) => (
        <g key={y} transform={`translate(15 ${y})`}>
          {Array.from({ length: 8 }, (_, i) => (
            <g key={i} transform={`translate(${i * 14} 40) scale(1 -1)`}>
              <rect width="12" height={28 + (i % 3) * 5} fill={['#9b3422', '#296264', '#224c7c', '#db7f22'][i % 4]} />
              <path d="M2 7h8M2 12h8" stroke="#ffd588" strokeWidth="2" />
            </g>
          ))}
          <path d="M-4 43H119" stroke="#cd7e3a" strokeWidth="5" />
        </g>
      ))}
      <Clock hour={2} />
      <Figure who="Librarian" x={199} y={24} pose="table" scale={1.02} />
      <path d="M48 162H350V218H48Z" fill="#b4572b" stroke="#743922" strokeWidth="6" />
      <path d="M68 132H141V159H68Z" fill="#ffefc9" stroke="#235b5e" strokeWidth="4" />
      <path d="M62 145H143" stroke="#982d28" strokeWidth="5" />
      <path d="M157 144Q185 140 200 150Q217 140 242 144L251 163H147Z" fill="#fff1cf" stroke={ink} strokeWidth="2" />
    </>
  );
}

export function WaitingRoom() {
  const patients: Person[] = ['Visitor', 'Grandmother', 'Tom', 'Neighbour', 'Child', 'Librarian'];
  return (
    <>
      <Room />
      <g transform="translate(45 46) scale(1.7)">
        <Cross />
      </g>
      <g transform="translate(48 -2) scale(.8)">
        <Clock hour={11} />
      </g>
      <g transform="translate(20 0) scale(.7)">
        <path d="M124 13V36Q124 66 147 66Q170 66 170 36V13M147 66Q147 83 178 82T204 45" stroke="#20615f" strokeWidth="6" fill="none" />
        <circle cx="204" cy="43" r="10" fill="#fff1cf" stroke={ink} strokeWidth="4" />
      </g>
      {patients.map((who, i) => (
        <g key={who} transform={`translate(${30 + 58 * i} 165)`}>
          <path d="M-20 32V-35H20V32" fill="none" stroke={ink} strokeWidth="5" />
          <rect x="-26" y="-58" width="52" height="61" rx="6" fill="#378478" stroke={ink} strokeWidth="2" />
          <Figure who={who} x={0} y={who === 'Child' ? -77 : -99} scale={who === 'Child' ? 0.48 : 0.6} pose="sit" flip={i > 2} />
        </g>
      ))}
    </>
  );
}

export function Stairs() {
  return (
    <>
      <Room />
      <path d="M0 85H76V109H124V133H173V157H224V181H272V205H350V218H0Z" fill="#8b9b9d" stroke="#273d47" strokeWidth="3" />
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <path key={i} d={`M${26 + i * 49} ${85 + i * 24}h48`} stroke="#fff1cf" strokeWidth="6" />
      ))}
      <path d="M235 12V154M295 42V160" stroke="#4a5760" strokeWidth="5" />
      <path d="M212 0L350 69" stroke="#783521" strokeWidth="10" />
      <Figure who="Neighbour" x={198} y={11} scale={0.645} />
      <path d="M0 116L201 218" stroke="#58332a" strokeWidth="10" />
      <path d="M20 126V218M86 161V218M153 194V218" stroke="#58332a" strokeWidth="5" />
    </>
  );
}

export function Friend({ cafe = false }: { cafe?: boolean }) {
  return (
    <>
      <rect width="350" height="218" fill="var(--sky)" />
      <path d="M0 109L63 65L154 106L226 76L350 91V200H0Z" fill="var(--hill)" />
      <path d="M0 170H350V218H0Z" fill="var(--wood)" />
      <path d="M0 0H100V194L0 218Z" fill="var(--wall)" stroke="#854728" strokeWidth="4" />
      <path d="M100 0H141V169L100 194Z" fill="#bf6d35" />
      <path d="M8 32H74V132H8Z" fill="var(--window)" stroke="#853d21" strokeWidth="6" />
      <path d="M41 32V132M8 74H74" stroke="#fff1cf" strokeWidth="4" />
      {cafe && <path d="M0 0H350V26H0Z" fill="#ae402c" />}
      {cafe && <path d="M0 12H350" stroke="#fff1cf" strokeLinecap="butt" strokeWidth="26" strokeDasharray="22 38" />}
      <Figure who="Tom" x={cafe ? 173 : 161} y={cafe ? 32 : 12} scale={cafe ? 1.12 : 0.85} pose="wave" />
      {cafe && (
        <>
          <path d="M65 177H300L313 218H53Z" fill="#b55632" />

          <ellipse cx="184" cy="178" rx="129" ry="26" fill="#f3b35c" stroke="#753627" strokeWidth="4" />
          <path d="M217 147H259L254 175Q239 185 222 175ZM259 153Q284 150 256 169" fill="#fff5db" stroke={ink} strokeWidth="3" />
          <ellipse cx="238" cy="147" rx="21" ry="5" fill="#713021" />
        </>
      )}
    </>
  );
}
