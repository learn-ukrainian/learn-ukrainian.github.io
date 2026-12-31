import { At } from '../lesson-01/People';

const descriptions = {
  sea: 'Waves break on a sandy shore below a white lighthouse.',
  city: 'A bridge crosses a wide river beneath city towers and gold domes.',
  shop: 'Wide display windows, shelves of food and a stack of shopping baskets.',
  restaurant: 'Two tables set for dinner in a small room.',
  school: 'A woman and a man outside a building with children wearing backpacks.',
  poppy: 'A close-up of red petals around a dark centre.',
  button: 'Thread passes through four holes on a piece of blue fabric.',
  cinema: 'Rows of people watch a bright screen in a dark hall.',
  phone: 'A mobile phone on a table.',
};
export type Subject = keyof typeof descriptions;

function Landscape({ sea }: { sea: boolean }) {
  return <>
    <circle cx="245" cy="48" r="30" fill="#ffde7a" />
    <path d="M8 52Q10 30 35 36Q53 3 82 32Q110 25 120 52Z" fill="#fff5d5" />
    {sea ? <>
      <path d="M0 104Q59 68 111 111H0" fill="#457855" />
      <path d="M37 92L46 36H66L75 92" fill="#fff6da" stroke="#483331" strokeWidth="3" />
      <path d="M40 69L42 57H70L72 69ZM35 35L56 17L77 35Z" fill="#be3f23" />
      <path d="M47 36V46H65V36" fill="#ffca50" stroke="#483331" strokeWidth="3" />
      <path d="M0 106H300V220H0Z" fill="#226995" />
      <path d="M0 123Q44 147 91 129T195 133T300 121V220H0Z" fill="#159691" />
      <path d="M0 146Q60 171 127 158T300 148V220H0Z" fill="#72ceb3" />
      <path d="M0 175Q66 201 161 173T300 170V220H0Z" fill="#f3c275" />
      <path d="M0 170Q66 196 161 168T300 165M4 123Q54 140 102 124M181 137Q215 143 242 132"
        fill="none" stroke="#fff9df" strokeWidth="7" />
      <path d="M152 60q11 -8 19 2q8 -11 20 -5M117 77q8 -7 15 1q8 -7 13 -4" fill="none" stroke="#183856" strokeWidth="4" />
    </> : <>
      <path d="M0 110Q65 49 150 86T300 91V220H0Z" fill="var(--art-hill)" />
      {[4,34,65,112,185,223,256].map((x,i) => <g key={x} transform={`translate(${x} ${[64,42,69,67,48,62,81][i]})`}>
        <rect width="34" height="70" fill={i % 2 ? '#f0a458' : '#f9d99a'} />
        {[8,24,40].map(y => <path key={y} d={`M7 ${y}h7v8H7ZM21 ${y}h7v8h-7Z`} fill="#244f67" />)}
      </g>)}
      {[102,140,170].map((x,i) => <g key={x} transform={`translate(${x} ${i === 1 ? 14 : 35})`}>
        <rect x="-15" y="34" width="30" height="63" fill="#fff6d8" />
        <path d="M-15 35Q-20 21 0 8Q20 21 15 35Z" fill="#f5ba30" stroke="#9c5e1b" strokeWidth="2" />
        <path d="M0 12V0M-5 5H5" stroke="#7d421d" strokeWidth="3" /><path d="M-5 60V48Q0 40 5 48V60Z" fill="#145346" />
      </g>)}
      <path d="M0 121Q39 105 85 117T173 108T300 115V220H0Z" fill="#276f90" />
      <path d="M0 210Q49 181 110 192T241 184L300 171V220H0Z" fill="#519464" />
      <path d="M0 144H300M48 144V182M154 144V178M253 144V169" stroke="#643c36" strokeWidth="8" />
      <path d="M0 159Q25 123 48 164Q99 82 154 164Q205 88 253 164Q274 130 300 154" stroke="#e5b16a" fill="none" strokeWidth="6" />
      <path d="M68 174h44M203 161h29M130 186h34" stroke="#93d5c7" strokeWidth="4" />
    </>}
  </>;
}

function Street({ school }: { school: boolean }) {
  return <>
    <rect y="152" width="300" height="68" fill="#eac783" />
    <rect x="10" y="36" width="280" height="127" fill="#f8d592" stroke="#6b402c" strokeWidth="5" />
    {school ? <>
      <path d="M0 41L150 3L300 41Z" fill="#a93820" />
      <circle cx="150" cy="32" r="15" fill="#fff5d5" stroke="#4a2d23" strokeWidth="3" />
      <path d="M150 21V32L158 35" fill="none" stroke="#4a2d23" strokeWidth="3" />
      <path d="M120 159V95H180V159" fill="#704132" /><path d="M150 95V159" stroke="#f8d592" strokeWidth="3" />
      {[33,83,194,244].map(x => <path key={x} d={`M${x} 59h29v32h-29ZM${x} 103h29v32h-29Z`} fill="#236066" />)}
      <At who="Son" x={120} y={179} scale={.31} pose="wave" />
      <At who="Daughter" x={186} y={174} scale={.32} flip />
      <rect x="101" y="133" width="12" height="27" rx="4" fill="#285880" />
      <rect x="195" y="126" width="12" height="27" rx="4" fill="#c65520" />
      <At who="Mom" x={53} y={214} scale={.75} /><At who="Dad" x={246} y={214} scale={.78} flip />
    </> : <>
      <rect x="22" y="52" width="257" height="99" fill="#216269" />
      {[81,115,146].map(y => <g key={y}>
        {Array.from({ length: 10 }, (_, i) =>
          <rect key={i} x={29 + i*25} y={y-22} width="17" height="20" rx={i%3 ? 3 : 8}
            fill={['#ffd063','#e9844a','#96bc55','#ffefd2'][i%4]} />)}
        <path d={`M22 ${y}H279`} stroke="#fff1d2" strokeWidth="4" />
      </g>)}
      {[88,149,211].map(x => <path key={x} d={`M${x} 53V153`} stroke="#673b2d" strokeWidth="7" />)}
      {Array.from({length: 10}, (_,i) => <path key={i} d={`M${i*30} 27h30v25q-15 19 -30 0Z`} fill={i%2 ? '#fff1cb' : '#be4029'} />)}
      {[0,1,2].map(i => <g key={i} transform={`translate(${[36,131,207][i]} ${[160,174,151][i]})`}>
        <path d="M0 0H67L57 34H10Z" fill="#cc4528" stroke="#633226" strokeWidth="3" />
        <path d="M6 0Q33 -46 61 0" fill="none" stroke="#333237" strokeWidth="5" />
        <path d="M17 7l4 20m11 -20v20m15 -20l-4 20" stroke="#ffcc72" strokeWidth="5" />
      </g>)}
    </>}
  </>;
}

function Tables() {
  return <>
    <rect width="300" height="220" fill="var(--art-wall)" />
    <path d="M0 150H300V220H0Z" fill="#a7623c" />
    <path d="M106 113V57Q150 -12 194 57V113Z" fill="#286768" stroke="#693b24" strokeWidth="6" />
    <path d="M150 24V112M107 67H194" stroke="#f8d595" strokeWidth="5" />
    {[76,224].map(x => <g key={x} transform={`translate(${x} 135)`}>
      <path d="M0 -135V-89M-53 63V-16M53 63V-16M-28 63V9M28 63V9" stroke="#573526" strokeWidth="9" />
      <path d="M-23 -77Q0 -116 23 -77Z" fill="#b13d24" /><circle cy="-69" r="8" fill="#ffed9c" />
      <path d="M-54 0H54L60 35H-60Z" fill="#ffedc5" /><path d="M-55 22H55" stroke="#a13224" strokeWidth="7" strokeDasharray="9 5" />
      <ellipse rx="55" ry="12" fill="#fff8e4" /><ellipse cx="-24" rx="17" ry="5" fill="#87bcb7" />
      <path d="M8 1L4 -28H21L17 1Z" fill="#256858" /><circle cx="6" cy="-33" r="9" fill="#c9472c" /><circle cx="19" cy="-40" r="9" fill="#df9a22" />
    </g>)}
  </>;
}

export function Screen({ subject }: { subject: Subject }) {
  switch (subject) {
    case 'city': case 'sea': return <Landscape sea={subject === 'sea'} />;
    case 'shop': case 'school': return <Street school={subject === 'school'} />;
    case 'restaurant': return <Tables />;
    case 'phone': return <>
      <path d="M0 0H300V220H0Z" fill="#d78a4c" /><path d="M0 72H300M0 155H300" stroke="#ab643b" strokeWidth="4" />
      <g transform="rotate(18 150 110)">
        <rect x="95" y="10" width="110" height="200" rx="17" fill="#1e303e" />
        <rect x="104" y="30" width="92" height="152" rx="6" fill="#82c5be" />
        <path d="M137 20H163M141 195H159" stroke="#fff4cd" strokeWidth="5" strokeLinecap="round" />
        {[0,1,2].map(i => <rect key={i} x={112+26*i} y="149" width="20" height="20" rx="5" fill={['#bf4326','#21596e','#f2ac33'][i]} />)}
        <path d="M129 62Q113 71 145 105T179 105L164 92L157 99L137 79L144 72Z" fill="#186344" />
      </g>
    </>;
    case 'button': return <>
      <rect width="300" height="220" fill="#25658b" />
      {Array.from({length:18},(_,i) => <path key={i} d={`M${i*30-220} 0l220 220`} stroke="#4588ab" strokeWidth="4" />)}
      <path d="M37 0V220M50 0V220" stroke="#ffdfae" strokeWidth="4" strokeDasharray="12 8" />
      <circle cx="158" cy="110" r="94" fill="#f9b348" stroke="#633020" strokeWidth="6" />
      <circle cx="158" cy="110" r="75" fill="#d8802c" stroke="#ffe494" strokeWidth="6" />
      {[130,186].map(x => [83,137].map(y => <circle key={x+y} cx={x} cy={y} r="14" fill="#273242" />))}
      <path d="M130 83L186 137M130 137L186 83Q238 69 262 132T301 143" stroke="#fff9d8" strokeWidth="8" fill="none" />
    </>;
    case 'poppy': return <g transform="translate(150 110)">
      <rect x="-150" y="-110" width="300" height="220" fill="#316749" />
      {[0,90,180,270].map(a => <g key={a} transform={`rotate(${a})`}>
        <path d="M0 0Q-142 -53 -89 -95Q-63 -118 -17 -100Q74 -127 90 -70Q91 -26 0 0Z" fill="#e34423" stroke="#a52b23" strokeWidth="5" />
        <path d="M0 0L-54 -81M0 0L27 -76M0 0L-21 -87" stroke="#f6743a" strokeWidth="4" />
      </g>)}
      <circle r="42" fill="#43232a" /><circle r="23" fill="#ebad2e" />
      {Array.from({length:12},(_,i) => <circle key={i} transform={`rotate(${i*30})`} cy="-33" r="4" fill="#ffd972" />)}
    </g>;
    case 'cinema': return <>
      <rect width="300" height="220" fill="#302441" />
      <path d="M0 0H300V142H0Z" fill="#792e3a" /><path d="M26 17H274V133H26Z" fill="#fef2c0" />
      <path d="M26 17L103 213H204L274 17Z" fill="#fff9dc" opacity=".23" />
      {[0,1,2].map(row => <g key={row} transform={`translate(${row%2?-18:0} ${148+row*34})`}>
        {Array.from({length:8},(_,i) => <g key={i} transform={`translate(${18+i*42} 0)`}>
          <circle r="15" fill="#14182b" /><path d="M-19 35V19Q0 -5 19 19V35Z" fill="#14182b" />
          <rect x="-19" y="21" width="38" height="24" rx="7" fill="#86303c" />
        </g>)}
      </g>)}
    </>;
  }
}

export function Photo({ subject }: { subject: Subject }) {
  return <svg className="picture print" viewBox="0 0 300 220" role="img" aria-label={descriptions[subject]}>
    <Screen subject={subject} />
  </svg>;
}

export function Gallery({ subjects }: { subjects: Subject[] }) {
  return <ol className="prints">{subjects.map((s, i) => <li key={s}><Photo subject={s} /><b>{i + 1}</b></li>)}</ol>;
}
