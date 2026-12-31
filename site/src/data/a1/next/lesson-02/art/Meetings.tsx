import type { ReactNode } from 'react';
import { Figure, gold, ink, skin } from '../../lesson-01/art/People';
import { Door, Stairs } from '../../lesson-01/art/Meetings';
import { Lift } from '../../lesson-01/art/Rooms';

export const cream = '#fff1cf';

export function Sleeve({ d, color }: { d: string; color: string }) {
  return (
    <>
      <path d={d} fill="none" stroke={ink} strokeWidth="24" />
      <path d={d} fill="none" stroke={color} strokeWidth="19" />
    </>
  );
}

export function Hand({ x, y, flip }: { x: number; y: number; flip?: boolean }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${flip ? -1 : 1} 1)`} fill={skin} stroke={ink} strokeWidth="2">
      <path d="M-11 5Q-14 -4 -6 -9L3 -15Q9 -16 7 -10L4 -7H11Q17 -7 15 0L12 7Q10 11 2 11Q-8 12 -11 5Z" />
      <path d="M15 -1H7M13 5H6" fill="none" />
    </g>
  );
}

// The original portrait, with one arm free for holding or offering a prop.
export function Offering({ who, sleeve }: { who: 'Iryna' | 'Maksym' | 'Tom'; sleeve: string }) {
  const coat = { Iryna: '#be462c', Maksym: '#20615f', Tom: '#245d94' }[who];
  return (
    <>
      <path d="M-25 81H25L37 162Q0 171 -37 162Z" fill={coat} stroke={ink} strokeWidth="3" />
      <path d="M-16 166L-17 225M16 166L17 225" stroke="#213e4c" strokeWidth="20" />
      <path d="M0 89V130" stroke={cream} strokeWidth="15" />
      <path d="M0 97l6 7 -6 7 -6 -7ZM0 113l6 7 -6 7 -6 -7Z" fill="#b23726" />
      <path d="M-31 153Q0 160 31 153" fill="none" stroke={gold} strokeWidth="5" strokeDasharray="5 6" />
      <svg x="-55" y="-7" width="110" height="101" viewBox="-55 -7 110 101" overflow="hidden">
        <Figure who={who} x={0} y={0} />
      </svg>
      <Sleeve d="M-25 94L-37 145" color={coat} />
      <ellipse cx="-37" cy="145" rx="11" ry="9" stroke={ink} strokeWidth="2" fill={skin} />
      <Sleeve d={sleeve} color={coat} />
    </>
  );
}

const coats = {
  neighbour: '#75446d',
  seller: '#236071',
  traveller: '#385596',
  walker: '#a53d2b',
  passer: '#295267',
  waiter: '#fff7df',
  caller: '#8b3850',
  mother: '#157262',
};

export function Local({ role, flip, children }: { role: keyof typeof coats; flip?: boolean; children?: ReactNode }) {
  const coat = coats[role];
  const grey = role === 'neighbour' || role === 'mother';
  const hair = grey ? '#eed8b9' : role === 'caller' ? '#923c21' : role === 'walker' ? '#534038' : '#382631';
  const bun = role === 'traveller' || role === 'seller';
  return (
    <g transform={flip ? 'scale(-1 1)' : undefined}>
      <path d="M-16 150L-20 216M16 150L20 216" stroke="#213e4c" strokeWidth="21" />
      <path d="M-31 225v-9q19 -8 34 9ZM9 225v-9q20 -8 36 9Z" fill={ink} />
      {bun && <circle cx="-24" cy={role === 'traveller' ? 45 : 17} r="17" fill={hair} />}
      {role === 'caller' && <path d="M-31 35L-42 92Q-29 102 9 83L28 46Z" fill={hair} />}
      <path d="M-26 82Q0 68 26 82L36 163Q0 170 -36 163Z" fill={coat} stroke={ink} strokeWidth="3" />
      <path d="M0 68V80" stroke={skin} strokeWidth="17" />
      <path d="M-18 77L0 99L18 77" fill={cream} stroke={ink} strokeWidth="2" />
      <path d="M0 99V155" stroke={ink} strokeWidth="2" />
      <path d="M6 113V144" stroke={gold} strokeDasharray="1 13" strokeWidth="4" />
      {role === 'waiter' && <path d="M-14 80L14 95V80L-14 95ZM-31 126H31L37 166H-37Z" fill={ink} />}
      {role === 'seller' && <path d="M-19 80V105M19 80V105M-21 107H21L28 155H-28Z" fill="#cc492d" stroke={gold} strokeWidth="5" />}
      {(role === 'traveller' || role === 'neighbour') && (
        <path d="M-22 79Q-6 101 22 80L12 96L22 126L5 121L0 97Z" fill={gold} stroke={ink} strokeWidth="2" />
      )}
      {role === 'walker' && <path d="M-26 82L0 103L26 82M-31 136H32" fill="none" stroke={gold} strokeWidth="6" />}
      <ellipse cy="41" rx="31" ry="33" fill={hair} stroke={ink} strokeWidth="2" />
      <ellipse cy="46" rx="25" ry="28" fill={skin} />
      <path d="M-26 48Q-33 10 -3 12Q30 8 26 40Q13 37 8 24Q0 37 -26 48Z" fill={hair} />
      {role === 'neighbour' && (
        <path d="M-30 37Q-40 24 -26 21Q-32 6 -16 10Q-9 -4 5 7Q17 0 23 14Q37 17 29 32L9 23Z" fill={hair} stroke={ink} strokeWidth="2" />
      )}
      {role === 'walker' && <path d="M-32 33Q-29 -6 6 6Q30 10 32 32Z" fill="#15544a" stroke={ink} strokeWidth="3" />}
      {role === 'walker' && <path d="M-30 29H30" stroke="#78afa0" strokeWidth="7" />}
      {role === 'passer' && <path d="M-24 32Q-35 5 -10 14Q0 -1 13 10Q32 0 27 26L11 21Z" fill={hair} />}
      {role === 'seller' && <path d="M-28 25Q-8 -3 25 21" fill="none" stroke={gold} strokeWidth="6" />}
      {[-9, 14].map((cx) => (
        <g key={cx}>
          <circle cx={cx} cy="45" r="3" fill={ink} />
          <ellipse cx={cx} cy="55" rx="5" ry="3" fill="#e38c68" />
          {(role === 'neighbour' || role === 'passer') && <circle cx={cx} cy="45" r="10" fill="none" stroke={ink} strokeWidth="2.5" />}
        </g>
      ))}
      {(role === 'neighbour' || role === 'passer') && <path d="M0 44H4" stroke={ink} strokeWidth="3" />}
      <path d="M-4 60Q3 67 11 59" stroke="#983125" strokeWidth="3" fill="none" />
      {children ??
        [-1, 1].map((side) => (
          <g key={side} transform={`scale(${side} 1)`}>
            <Sleeve d="M-25 94L-37 145" color={coat} />
            <ellipse cx="-37" cy="145" rx="11" ry="9" stroke={ink} strokeWidth="2" fill={skin} />
          </g>
        ))}
    </g>
  );
}

export function Arrival() {
  return (
    <>
      <Lift solo="stand" />
      <path d="M84 23H265V218H84Z" fill="var(--wall)" stroke="#30505a" strokeWidth="6" />
      <path d="M87 169H262V218H87Z" fill="var(--wood)" />
      <path d="M87 26H167L262 183V218H206Z" fill={cream} opacity=".53" />
      <circle cx="221" cy="63" r="27" fill={cream} stroke={ink} strokeWidth="3" />
      <path d="M221 63V42" stroke={ink} strokeWidth="4" />
      <path d="M199 63h3M240 63h3M221 85v-3" stroke={ink} strokeWidth="3" />
      <g transform="translate(152 29) scale(.9)">
        <Local role="neighbour" />
      </g>
    </>
  );
}

export function Introductions() {
  return (
    <>
      <Door />
      <rect x="121" y="15" width="87" height="135" fill="var(--window)" />
      <rect x="124" y="151" width="81" height="30" fill="#df9c50" />
      <Figure who="Tom" x={166} y={14} scale={1.16} />
      <Figure who="Iryna" x={271} y={31} scale={1.14} flip />
      <g transform="translate(62 17) scale(1.16)">
        <Offering who="Maksym" sleeve="M25 94L41 124L63 112" />
        <path
          d="M58 106L57 92Q60 87 64 92L68 99L83 89Q88 88 87 93Q95 90 93 98Q95 102 90 106L76 117Q65 123 58 115Z"
          fill={skin}
          stroke={ink}
          strokeWidth="2"
        />
        <path d="M87 93L77 101M93 98L82 106" stroke="#a95437" strokeWidth="1.7" />
      </g>
    </>
  );
}

export function Steps() {
  return (
    <>
      <Stairs />
      <path d="M167 7H220L231 12V153H174V129H167Z" fill="var(--wall)" />
      <g transform="translate(198 10) scale(.65)">
        <Local role="neighbour" />
      </g>
      <Figure who="Tom" x={285} y={23} scale={1.25} flip />
    </>
  );
}

export function Portrait({ subject }: { subject: 'garden' | 'smile' | 'fishing' }) {
  return (
    <>
      <rect width="350" height="218" fill="var(--wood)" />
      <path d="M0 62L350 14M0 139L350 91M0 216L350 168" stroke="#a4572a" strokeWidth="3" />
      <g transform="rotate(-5 175 109)">
        <path d="M49 246L32 122Q30 92 69 83L94 142H231L211 234" fill={skin} stroke={ink} strokeWidth="3" />
        <rect x="57" y="12" width="237" height="187" rx="21" fill="#203849" stroke={ink} strokeWidth="4" />
        <svg x="73" y="23" width="199" height="165" overflow="hidden">
          <rect width="199" height="165" fill="var(--sky)" />
          <circle cx="154" cy="37" r="21" fill={gold} />
          <path d="M0 97Q61 44 120 90T199 74V165H0Z" fill="var(--hill)" />
          <path d="M0 112Q106 95 199 108V165H0Z" fill={subject === 'fishing' ? '#4195ac' : '#8eac45'} />
          {subject === 'smile' ? (
            <g transform="translate(96 3) scale(1.59)">
              <Local role="mother" />
            </g>
          ) : subject === 'garden' ? (
            <>
              <Figure who="Mum" x={98} y={6} scale={1.29} />
              {[15, 46, 158, 186].map((x, i) => (
                <g key={x} transform={`translate(${x} ${122 + (i % 2) * 22})`}>
                  <path d="M0 0V47L14 20" fill="#18574a" stroke="#18574a" strokeWidth="4" />
                  <circle r="13" fill={i % 2 ? gold : '#d94721'} />
                  <circle r="5" fill={ink} />
                </g>
              ))}
            </>
          ) : (
            <>
              <Figure who="Dad" x={62} y={7} />
              <path d="M94 163Q107 40 170 22" fill="none" stroke={ink} strokeWidth="5" />
              <path d="M171 22V130M141 136h47M126 149h28" stroke={cream} strokeWidth="2" />
              <path d="M171 119V130" stroke="#cd3424" strokeWidth="7" />
              <circle cx="112" cy="129" r="9" fill={gold} stroke={ink} strokeWidth="3" />
              <Hand x={99} y={150} />
            </>
          )}
        </svg>
        <circle cx="283" cy="105" r="6" fill="var(--metal)" />
        <path d="M41 152Q27 123 48 109L84 86Q100 87 89 107L65 132Q83 151 71 177" fill={skin} stroke={ink} strokeWidth="3" />
      </g>
    </>
  );
}

export function OldPhoto() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M0 151H350V218H0Z" fill="var(--wood)" />
      <path d="M48 89Q30 -29 106 21Q137 39 134 99" stroke={ink} strokeWidth="13" fill="none" />
      <path d="M-6 56L119 38L164 85L147 194L-5 211Z" fill="#15645b" stroke={ink} strokeWidth="4" />
      <path d="M0 91L162 68L143 36L0 54Z" fill="#224557" stroke={ink} strokeWidth="4" />
      <path d="M0 80L149 58" stroke={gold} strokeWidth="5" strokeDasharray="5 6" />
      <path d="M95 117l35 4M96 143l42 -4" stroke={cream} strokeWidth="5" />
      <g transform="translate(225 110) rotate(12)">
        <rect x="-84" y="-96" width="168" height="189" fill={cream} stroke={ink} strokeWidth="3" />
        <svg x="-75" y="-87" width="150" height="161" overflow="hidden">
          <rect width="150" height="161" fill="var(--sky)" />
          <g transform="translate(73 1) scale(1.22)">
            <Figure who="Tom" x={0} y={0} />
            <path d="M-26 44Q0 68 25 44Q47 94 9 123L4 117L-5 129Q-47 104 -26 44Z" fill="#853d21" stroke={ink} strokeWidth="2" />
            <path d="M-7 58H13Q4 74 -7 58Z" fill={cream} />
            <path d="M-16 71Q-19 89 -9 100M12 80L7 106" stroke="#bc6536" strokeWidth="4" fill="none" />
          </g>
        </svg>
      </g>
    </>
  );
}
