// Adapted from the lesson-01 figures. The origin is at the top of the head,
// with the soles at y=225. Keep the same faces for portraits and scenes.
export const ink = '#39272a',
  skin = '#f6bc89',
  gold = '#ffbe49';
const looks = {
  Iryna: ['#be462c', '#512821', 'bob'],
  Maksym: ['#20615f', '#40282a', 'quiff'],
  Mum: ['#12675c', '#6c3324', 'bun'],
  Dad: ['#814058', '#50403b', 'beard'],
  Tom: ['#245d94', '#853d21', 'cap'],
  Pharmacist: ['#fff8df', '#4b4c4a', 'glasses'],
  Librarian: ['#7a3d66', '#312328', 'bun'],
  Visitor: ['#be571c', '#512821', 'glasses'],
  Neighbour: ['#8c3047', '#cf8051', 'bob'],
  Grandmother: ['#955174', '#efe4cc', 'bun'],
  Child: ['#bc4126', '#a65326', 'short'],
  Sister: ['#375895', '#43252b', 'long'],
} as const;
export type Person = keyof typeof looks;
type Pose = 'stand' | 'plant' | 'shopping' | 'reading' | 'table' | 'chest' | 'wave' | 'sit' | 'nod' | 'robe';

export function Bag({ blue = false }: { blue?: boolean }) {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M-19 6Q-18 -35 0 -29Q19 -28 19 6" fill="none" strokeWidth="5" />
      <g transform="rotate(22 16 0)">
        <rect x="7" y="-40" width="17" height="61" rx="9" fill="#ee9a39" />
        <path d="M9 -31l7 3M9 -21l7 3M9 -11l7 3" stroke="#ffe0a0" />
      </g>
      <path d="M-13 12Q-44 -9 -34 -19Q-24 -20 -21 -7Q-25 -37 -14 -31Q-8 -29 -9 -8Q7 -26 6 -12L-7 12Z" fill="#569047" />
      <path d="M-32 -2H32L28 50Q0 56 -28 50Z" fill={blue ? '#347387' : '#f5bc50'} />
      <path d="M-28 9H28M-26 39H26" stroke="#fff1cf" />
      <path d="M0 13L11 24L0 35L-11 24Z" fill="#c44729" stroke="#fff1cf" />
    </g>
  );
}

function Plant() {
  return (
    <g transform="translate(50 110)" stroke={ink} strokeWidth="3">
      <path d="M0 7Q0 -53 39 -80M0 0Q-7 -15 -25 -20M4 -16Q17 -34 48 -32" fill="none" stroke="#205446" strokeWidth="5" />
      {[
        [15, -47, 30],
        [9, -29, 71],
        [-4, -13, -71],
        [25, -16, 108],
      ].map(([x, y, a], i) => (
        <g key={x} transform={`translate(${x} ${y}) rotate(${a})`}>
          <path d="M0 0Q-34 -21 0 -52Q35 -22 0 0Z" fill={i % 2 ? '#579149' : '#186556'} />
          <path d="M0 -3V-39M-10 -25L0 -16L11 -27" fill="none" stroke="#bed264" />
        </g>
      ))}
      <path d="M-30 4H30L22 47Q0 54 -22 47Z" fill="#c95b35" />
      <rect x="-34" y="-3" width="68" height="13" rx="3" fill="#ed9043" />
      <path d="M-24 23l8 9 10 -10 10 10 10 -10 9 8" stroke="#fff1cf" fill="none" strokeWidth="5" />
    </g>
  );
}

function Book() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M-52 97Q-20 91 0 105Q20 91 52 97V143H-52Z" fill="#fff5ce" />
      <path d="M-53 102L0 112L53 102V146L0 157L-53 146Z" fill="#b8412a" />
      <path d="M0 114V154" stroke={gold} strokeWidth="5" />
      <path d="M26 114L37 124L26 135L15 124Z" fill={gold} stroke="none" />
    </g>
  );
}

export function Figure({ who, x, y, scale = 1, flip, pose = 'stand' }: { who: Person; x: number; y: number; scale?: number; flip?: boolean; pose?: Pose }) {
  const [coat, hair, style] = looks[who];
  const carrying = pose === 'plant',
    reading = pose === 'reading';
  const glasses = style === 'glasses' || who === 'Librarian' || who === 'Grandmother';
  // Mirror the sleeve and its hand except where the gesture needs a different arm.
  const [arm, hx, hy]: [string, number, number] =
    pose === 'sit'
      ? ['M-25 94L-39 141L-14 145', -14, 145]
      : carrying
        ? ['M-25 94Q-49 153 21 148', 21, 148]
        : reading
          ? ['M-25 94L-39 141L-52 130', -52, 130]
          : pose === 'table'
            ? ['M-25 94L-42 133L-19 130', -19, 130]
            : ['M-25 94L-37 145', -37, 145];
  return (
    <g transform={`translate(${x} ${y}) scale(${flip ? -scale : scale} ${scale})`}>
      <path d={pose === 'sit' ? 'M-12 147L-24 172L-19 215M12 147L25 172L18 215' : 'M-15 148L-19 215M15 148L18 215'} stroke="#213e4c" strokeWidth="20" />
      <path d="M-30 225q0 -22 31 -7v7Zm37 0q0 -22 32 -7v7Z" fill={ink} />
      {style === 'long' && <path d="M-31 34Q0 -8 31 34L36 91H-36Z" fill={hair} />}
      {style === 'bun' && <circle cy="15" r="15" fill={hair} />}
      {style === 'bob' && <path d="M-31 33Q-35 61 -39 72Q0 90 33 67L30 32Z" fill={hair} />}
      <path d="M-26 80Q0 66 26 80L36 162Q0 171 -36 162Z" fill={coat} stroke={ink} strokeWidth="3" />
      {pose === 'robe' ? (
        <>
          <path d="M-32 146L-40 195Q0 201 40 195L32 146" fill={coat} stroke={ink} strokeWidth="3" />
          <path d="M-15 79L5 112M17 79L-12 135V192M-33 135H33" stroke="#f1ae93" strokeWidth="8" fill="none" />
        </>
      ) : (
        <>
          <path d="M0 79V130" stroke="#fff1cf" strokeWidth="15" />
          {[88, 104, 120].map((cy) => (
            <path key={cy} transform={`translate(0 ${cy})`} d="M0 -7L6 0L0 7L-6 0Z" fill="#b23726" />
          ))}
          <path d="M-31 153Q0 160 31 153" fill="none" stroke={gold} strokeWidth="5" strokeDasharray="5 6" />
        </>
      )}
      <path d="M0 63V77" stroke={skin} strokeWidth="17" />
      <g transform={pose === 'shopping' ? 'rotate(11 0 54)' : pose === 'nod' ? 'rotate(21 0 60)' : who === 'Child' ? 'translate(0 -14) scale(1.2)' : undefined}>
        <ellipse cy="41" rx="31" ry="33" fill={hair} stroke={ink} strokeWidth="2" />
        <ellipse cy="46" rx="25" ry="28" fill={skin} />
        <path d="M-25 46Q-31 9 2 12Q29 9 26 40Q13 37 8 24Q0 37 -25 46Z" fill={hair} />
        {style === 'cap' && <path d="M-31 30Q-21 -12 23 17L45 28Z" fill={gold} stroke={ink} strokeWidth="3" />}
        {style === 'quiff' && <path d="M-24 33Q-43 4 -11 9Q13 -6 30 16L18 24Z" fill={hair} />}
        {style === 'beard' && <path d="M-25 44Q0 70 25 46Q24 78 0 78Q-25 78 -25 44Z" fill={hair} />}
        {style === 'long' && (
          <g transform="translate(-23 26)" fill={gold}>
            {[0, 60, 120].map((a) => (
              <ellipse key={a} rx="4" ry="12" transform={`rotate(${a})`} />
            ))}
            <circle r="4" fill="#8d3527" />
          </g>
        )}
        {style === 'bob' && <path d="M-26 30L-14 20" stroke={gold} strokeWidth="5" />}
        {[-9, 14].map((cx) => (
          <g key={cx}>
            <circle cx={cx} cy="45" r="3" fill={ink} />
            {glasses && <circle cx={cx} cy="45" r="10" fill="none" stroke={ink} strokeWidth="2.5" />}
            <ellipse cx={cx} cy="55" rx="5" ry="3" fill="#e38c68" />
          </g>
        ))}
        {glasses && <path d="M0 44H4" stroke={ink} strokeWidth="3" />}
        {style === 'cap' ? (
          <path d="M-7 58H13Q4 74 -7 58Z" fill="#fff1cf" stroke="#983125" strokeWidth="2" />
        ) : (
          <path d="M-4 60Q3 67 11 59" stroke={style === 'beard' ? '#fff1cf' : '#983125'} strokeWidth="3" fill="none" />
        )}
      </g>
      {[-1, 1].map((side) => {
        const sleeve =
          side === 1 ? arm : pose === 'wave' ? 'M-25 94Q-49 95 -59 55' : pose === 'chest' ? 'M-25 94Q-48 141 0 105' : carrying ? 'M-25 94L-75 133' : arm;
        return (
          <g key={side} transform={`scale(${side} 1)`}>
            <path d={sleeve} fill="none" stroke={ink} strokeWidth="23" />
            <path d={sleeve} fill="none" stroke={coat} strokeWidth="18" />
          </g>
        );
      })}
      {carrying && <Plant />}
      {reading && <Book />}
      {pose === 'shopping' && (
        <g transform="translate(-48 171)">
          <Bag blue />
        </g>
      )}
      <g fill={skin} stroke={ink} strokeWidth="2">
        <ellipse cx={hx} cy={hy} rx="11" ry="9" />
        {pose === 'wave' ? (
          <path d="M50 58L42 46Q42 40 49 45L53 48L49 32Q51 26 55 31L59 42L59 26Q62 20 65 27V42L70 30Q76 27 76 34L70 55Q63 69 50 58Z" />
        ) : pose === 'chest' ? (
          <path d="M-7 113Q-12 108 -6 99L-1 88Q4 86 3 97L15 91Q24 91 19 98L7 110Q2 115 -7 113Z" />
        ) : (
          <ellipse cx={carrying ? 75 : -hx} cy={carrying ? 133 : hy} rx="11" ry="9" />
        )}
      </g>
    </g>
  );
}
