// The cab, cat, whale, eye and poppy use the existing lesson-01 outlines.
import { Figure, gold, ink, skin } from './People';
import { Mug } from './Rooms';

export function Taxi() {
  return (
    <g transform="translate(-150 -23) scale(1.5)">
      <path d="M34 102V86Q34 80 44 79L60 62H122L142 79Q166 81 166 90V102Z" fill="#efab32" stroke={ink} strokeWidth="2" />
      <path d="M64 79L74 68H92V79ZM98 79V68H117L130 79Z" fill="#fff1cf" stroke={ink} strokeWidth="1.5" />
      <circle cx="64" cy="102" r="9" fill="#472a23" />
      <circle cx="138" cy="102" r="9" fill="#472a23" />
      <circle cx="64" cy="102" r="3.500" fill="#fff1cf" />
      <circle cx="138" cy="102" r="3.500" fill="#fff1cf" />
      <path d="M92 62L95 55H109L112 62Z" fill={gold} stroke={ink} strokeWidth="2" />
      <path d="M80 86H115M85 91H120" stroke={ink} strokeWidth="5" strokeDasharray="5 5" strokeLinecap="butt" />
    </g>
  );
}

export function Cat() {
  return (
    <g transform="translate(-88 9) scale(1.76)">
      <path d="M69 82C94 84 94 60 86 55" fill="none" stroke={ink} strokeWidth="11" />
      <path d="M69 82C94 84 94 60 86 55" fill="none" stroke="#dc842c" strokeWidth="6" strokeLinecap="round" />
      <path d="M28 91Q24 62 40 54H60Q76 62 72 91Z" fill="#dc842c" stroke={ink} strokeWidth="2.6" />
      <path d="M39 91Q37 68 50 64Q63 68 61 91Z" fill="#fff1cf" />
      <path d="M50 91V81" stroke={ink} strokeWidth="2" />
      <path d="M24 11L39 21Q50 18 61 21L76 11L77 38Q75 58 50 58T23 38Z" fill="#dc842c" stroke={ink} strokeWidth="2.6" />
      <path d="M29 20L36 25L30 31ZM71 20L64 25L70 31Z" fill="#fce098" />
      <path d="M50 22V29M43 23L44 28M57 23L56 28" stroke={ink} strokeWidth="2" />
      <path d="M50 42Q62 41 61 49Q50 59 39 49Q38 41 50 42Z" fill="#fff1cf" />
      <circle cx="38" cy="37" r="3.200" fill="#472a23" />
      <circle cx="62" cy="37" r="3.200" fill="#472a23" />
      <path d="M46.500 43H53.500L50 47Z" fill="#c02341" stroke={ink} strokeWidth="1.2" />
      <path d="M50 47V50M50 50Q46 54 43 50M50 50Q54 54 57 50" fill="none" stroke={ink} strokeWidth="1.6" />
      <path d="M31 45L15 42M31 49L16 52M69 45L85 42M69 49L84 52" stroke={ink} strokeWidth="1.6" />
    </g>
  );
}

export function Whale() {
  return (
    <g transform="translate(-88 9) scale(1.76)">
      <path d="M36 32Q36 19 27 19Q20 20 21 27M36 32Q36 19 45 19Q52 20 51 27" fill="none" stroke="var(--spray)" strokeWidth="4" strokeLinecap="round" />
      <path
        d="M7 60Q7 36 36 36Q62 37 72 56Q79 58 80 45Q67 42 66 28Q78 27 84 36Q87 26 97 26Q99 41 89 46Q93 82 54 83H28Q7 82 7 60Z"
        fill="#6ca4b9"
        stroke={ink}
        strokeWidth="2.6"
      />
      <path d="M7 63Q24 71 50 66Q58 74 52 83H28Q8 82 7 63Z" fill="#fff1cf" stroke={ink} strokeWidth="2" />
      <path d="M17 69V79M27 70V82M37 70V82" stroke={ink} strokeWidth="1.6" />
      <path d="M50 62Q64 62 68 74Q56 77 48 68Z" fill="#2265a2" stroke={ink} strokeWidth="2" />
      <circle cx="23" cy="56" r="3" fill="#472a23" />
      <path d="M4 90Q12 84 20 90T36 90T52 90T68 90T84 90T97 89" fill="none" stroke="#2265a2" strokeWidth="3.600" strokeLinecap="round" />
    </g>
  );
}

export function Poppy() {
  return (
    <>
      <path d="M0 24V-68" fill="none" stroke="#143f35" strokeWidth="9" />
      <path d="M0 11Q-65 -43 -40 -32L0 -12Q11 -48 43 -51L26 -19Z" fill="#195644" />
      <g transform="translate(0 -80)">
        {[0, 90, 180, 270].map((a) => (
          <path key={a} d="M0 0Q-66 -49 -31 -58L-6 -54L11 -62Q62 -60 0 0Z" transform={`rotate(${a})`} fill="#d83b20" stroke="#9e281d" strokeWidth="3" />
        ))}
        <circle r="19" fill={ink} />
        <circle r="10" fill={gold} />
      </g>
    </>
  );
}

export function Eye() {
  return (
    <>
      <path d="M-115 0H115V195H-115Z" fill={skin} />
      <path d="M-105 49Q-39 -8 75 29Q88 34 80 46Q75 52 63 47Q-18 17 -105 49Z" fill="#72392a" />
      <path d="M-88 110Q-15 24 87 108Q5 184 -88 110Z" fill="#fffdf3" stroke={ink} strokeWidth="5" />
      <circle cy="103" r="37" fill="#21887f" stroke={ink} strokeWidth="5" />
      <path d="M-29 111Q0 136 29 111Q1 158 -29 111Z" fill="#75cfb6" />
      <circle cy="102" r="21" fill={ink} />
      <circle cx="-10" cy="90" r="9" fill="#fffdf3" />
      <circle cx="10" cy="110" r="4" fill="#fffdf3" />
      <path d="M-88 110Q-15 24 87 108M-66 89L-81 73M-45 77L-54 57M-22 70L-26 52" stroke={ink} strokeWidth="8" fill="none" strokeLinecap="round" />
      <path d="M-51 152Q-16 171 19 161" stroke="#ca7753" fill="none" strokeWidth="6" strokeLinecap="round" />
    </>
  );
}

export function Drinks({ coffee = false }: { coffee?: boolean }) {
  if (!coffee) return <Mug />;
  return (
    <g stroke={ink} strokeWidth="4">
      <ellipse cy="145" rx="86" ry="18" fill="#fff1cf" />
      <ellipse cy="145" rx="69" ry="11" fill="none" stroke="#247369" strokeWidth="3" />
      <path d="M32 91Q78 80 65 104Q60 119 27 121" fill="none" strokeWidth="12" />
      <path d="M-53 86Q-49 140 -22 141H17Q41 133 43 86Z" fill="#29766b" />
      <path d="M-46 108H36" stroke={gold} strokeWidth="6" />
      <ellipse cx="-5" cy="86" rx="48" ry="12" fill="#522e27" />
      <ellipse cx="-5" cy="85" rx="35" ry="7" stroke="#d58c45" fill="none" />
      <path d="M-23 59C-42 45 -16 39 -26 22M4 57C-11 38 14 35 6 14" stroke="#fff1cf" strokeWidth="7" fill="none" />
      {[55, 80].map((x) => (
        <g key={x} transform={`translate(${x} 165) rotate(${x})`}>
          <ellipse rx="13" ry="8" fill="#8f462e" />
          <path d="M-9 0Q0 4 9 0" fill="none" strokeWidth="2" />
        </g>
      ))}
    </g>
  );
}

export function Atom() {
  return (
    <>
      {[0, 60, 120].map((a) => (
        <g key={a} transform={`translate(0 96) rotate(${a})`} stroke={ink} strokeWidth="4">
          <ellipse rx="96" ry="35" fill="none" stroke="var(--orbit)" />
          <circle cx="92" cy="10" r="10" fill={gold} />
        </g>
      ))}
      <circle cy="96" r="22" fill="#d43b21" stroke={ink} strokeWidth="4" />
    </>
  );
}

export function RoomCorner() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M-115 0H115V195H-115Z" fill="var(--wall)" />
      <path d="M0 0H115V195H0Z" fill="var(--wood)" />
      <path d="M0 0V119" fill="none" />
      <path d="M-115 151L0 108L115 151V183H-115Z" fill="#fff1cf" />
      <path d="M-115 166L0 123L115 166V195H-115Z" fill="#ae6338" />
      <path d="M-115 192L0 150L115 192M-65 198L47 142M-50 144L68 197" fill="none" stroke="#803e23" />
      <path d="M-66 37L-14 102M-44 97L-14 102L-12 73" fill="none" stroke="#b23726" strokeWidth="9" />
    </g>
  );
}

export function Castle() {
  return (
    <>
      <path d="M-115 179Q0 83 115 179V195H-115Z" fill="var(--hill)" />
      <path d="M-25 128V53H25V128" fill="var(--wood)" stroke={ink} strokeWidth="4" />
      <path d="M-34 54L0 12L34 54Z" fill="#c44227" stroke={ink} strokeWidth="4" />
      <path d="M0 71V85" stroke={ink} strokeWidth="10" />
      <path d="M-65 147V95H-38V105H-23V95H-8V105H8V95H23V105H38V95H65V147Z" fill="var(--wall)" stroke={ink} strokeWidth="4" />
      {[-59, 59].map((x) => (
        <g key={x} transform={`translate(${x} 0)`}>
          <path d="M-18 147V76H18V147Z" fill="var(--wall)" stroke={ink} strokeWidth="4" />
          <path d="M-25 78L0 36L25 78Z" fill="#ae3729" stroke={ink} strokeWidth="4" />
          <path d="M0 91V105" stroke={ink} strokeWidth="8" />
        </g>
      ))}
      <path d="M-15 148V132Q0 109 15 132V148Z" fill={ink} />
      <path d="M-15 148H15L55 195H-13Z" fill="#f2bc70" />
    </>
  );
}

export function Lock() {
  return (
    <g stroke={ink}>
      <path d="M-35 93V56A35 35 0 0 1 35 56V93" strokeWidth="22" fill="none" />
      <path d="M-35 93V56A35 35 0 0 1 35 56V93" strokeWidth="12" stroke="#e1e9e3" fill="none" />
      <rect x="-58" y="77" width="116" height="93" rx="13" fill={gold} strokeWidth="5" />
      <circle cy="114" r="14" fill={ink} />
      <path d="M-5 116L-10 146H10L5 116Z" fill={ink} />
    </g>
  );
}

export function Here() {
  return (
    <g stroke={ink} strokeWidth="4">
      <path d="M-82 0L-73 140H-39L-36 0M-25 0L-23 132H8L15 0" fill="#213e4c" />
      {[-73, -22].map((x) => (
        <path key={x} transform={`translate(${x} 129)`} d="M0 0H31Q58 9 54 28H0Z" fill="#b53b22" stroke="#fff1cf" />
      ))}
      <ellipse cx="70" cy="149" rx="29" ry="10" fill={gold} />
      <path d="M55 22H89V52Q107 81 83 88L79 120Q71 130 65 120V80Q57 99 44 87L37 70Q33 60 55 38Z" fill={skin} />
      <path d="M46 63L56 80M56 59L65 77" stroke="#ac5630" strokeWidth="3" />
      <path d="M43 0H99V35H43Z" fill="#375895" />
    </g>
  );
}

export function Nod() {
  return (
    <>
      <Figure who="Sister" pose="nod" x={-25} y={17} scale={1.8} />
      <path d="M52 22Q99 73 67 127L56 97M67 127L96 115" stroke="#fff1cf" strokeWidth="10" fill="none" />
    </>
  );
}

export function Badge() {
  return (
    <g stroke={ink} strokeWidth="4">
      <path d="M-39 0L0 70L39 0" fill="none" stroke="#ab3927" strokeWidth="17" />
      <rect x="-87" y="49" width="174" height="119" rx="14" fill="#176353" />
      <rect x="-78" y="78" width="156" height="78" rx="6" fill="#fffbea" stroke="none" />
      <rect x="-16" y="43" width="32" height="22" rx="5" fill="#ffbe49" />
    </g>
  );
}
