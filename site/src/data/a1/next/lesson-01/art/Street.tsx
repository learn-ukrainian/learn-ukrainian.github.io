import { gold, ink } from './People';

export function Cross() {
  return <path d="M-5 -15H5V-5H15V5H5V15H-5V5H-15V-5H-5Z" fill="#008452" stroke="#fffbea" strokeWidth="2" />;
}

function Shops({ near }: { near: boolean }) {
  return (
    <>
      <path d="M0 27H141L167 43V173H0Z" fill="var(--wall)" stroke={ink} strokeWidth="2" />
      <path d="M141 28L167 43V173H141" fill="#ba6739" />
      <path d="M0 30H144L169 45" stroke="#773825" strokeWidth="8" fill="none" />
      <path d="M0 81H145" stroke="#bd5730" strokeWidth="5" />
      {[14, 57, 100].map((x) => (
        <g key={x} transform={`translate(${x} 40)`}>
          <path d="M0 32V0H26V32Z" fill="var(--window)" stroke="#773825" strokeWidth="2" />
          <path d="M13 0V32M0 10H26" stroke="#fff1cf" strokeWidth="2" />
          <path d="M-3 32H29" stroke="#773825" strokeWidth="4" />
        </g>
      ))}
      <path d="M14 173V119H49V173ZM58 119H126V159H58Z" fill="var(--window)" stroke="#17584b" strokeWidth="4" />
      <path d="M24 128L38 128M43 149V140M90 119V158" stroke="#fff3cf" strokeWidth="3" />
      <path d="M64 151L79 127M96 151L112 127M107 151L122 127" stroke="#fff3cf" opacity=".46" strokeWidth="4" />
      <path d="M7 175H55" stroke="#7b5340" strokeWidth="5" />
      <rect x="4" y="85" width="132" height="31" rx="3" fill="#15544a" />
      <g transform="translate(24 100) scale(.86)">
        <Cross />
      </g>
      <path d="M157 111H239V179H157Z" fill="#a24427" stroke={ink} strokeWidth="3" />
      <rect x="163" y="121" width="70" height="37" fill="#482c2a" />
      <rect x="157" y="87" width="82" height="25" rx="4" fill="#63342b" />
      <path d="M157 111H239L246 126H150Z" fill="#e8572e" stroke={ink} strokeWidth="2" />
      <path d="M170 112L166 125M189 112L188 125M207 112L208 125M226 112L230 125" strokeLinecap="butt" stroke="#fff1cf" strokeWidth="10" />
      <path d="M171 143H186V152Q178 158 171 152ZM186 145Q195 144 186 151" fill="#fff1cf" stroke="#fff1cf" strokeWidth="2" />
      <path d="M176 139q4 -3 0 -7M183 139q4 -3 0 -7" fill="none" stroke="#fff1cf" strokeWidth="2" />
      <path d="M204 154L201 135H222L219 154Z" fill="#efab32" />
      <path d="M201 135H222M154 157H242" stroke="#fff1cf" strokeWidth="4" />
      <path d="M167 164V174M179 164V174M191 164V174M203 164V174M215 164V174M227 164V174" stroke="#d9803c" strokeWidth="4" />
      {near ? (
        <g fontFamily="Arial, sans-serif" fontWeight="700" fontSize="19" textAnchor="middle" fill="#fffae7">
          <text x="86" y="107">
            АПТЕКА
          </text>
          <text x="198" y="106">
            КАВА
          </text>
        </g>
      ) : (
        <path d="M48 101H121M172 99H223" stroke="#ffedbf" strokeWidth="6" strokeDasharray="9 5 3 6" opacity=".62" />
      )}
    </>
  );
}

function Tram() {
  return (
    <g stroke={ink} strokeWidth="2.5">
      <path d="M182 65L350 87M300 111L282 95L306 81M294 79L317 82" fill="none" />
      <path d="M260 197H350" strokeWidth="10" />
      <path d="M272 111H350V196H249Q244 161 254 131Q260 111 272 111Z" fill="#c3382a" />
      <path d="M249 165Q252 126 269 121H350V165Z" fill="#224457" />
      <path d="M255 152L268 131M265 154L279 131" stroke="#94c6c5" strokeWidth="4" />
      <path d="M249 168H350V179H249Z" fill="#fff1cf" stroke="none" />
      <path d="M301 119V193H327V119ZM314 119V193" fill="#214457" stroke="#fbe8c8" />
      <path d="M289 121V165M336 121V165" strokeWidth="4" />
      <path d="M255 174H266M280 174H290" stroke={gold} strokeWidth="6" />
    </g>
  );
}

export function Street({ near = false }: { near?: boolean }) {
  return (
    <>
      <rect width="350" height="218" fill="var(--sky)" />
      <circle cx="260" cy="33" r="22" fill="#ffdd81" />
      <path d="M140 26Q143 11 158 17Q171 -4 190 16Q212 13 219 26Z" fill="var(--cloud)" />
      <path d="M165 87V60H193V39H216V57H233V74H283V46H315V31H350V171H165Z" fill="var(--hill)" />
      <path d="M190 170V75M218 168V69" stroke="#743922" strokeWidth="8" />
      <path d="M174 103Q144 73 176 57Q188 30 208 58Q244 47 240 86L212 112Z" fill="#1d6751" />
      <path d="M182 83l-9 -10M197 67l7 10M223 72l-6 10" stroke="#8db446" strokeWidth="4" />
      <path d="M0 171H350V218H0Z" fill="#e3b67d" />
      <path d="M0 191H350V218H0Z" fill="#65747a" />
      <path d="M0 191H350" stroke="#fff1cf" strokeWidth="4" />
      <path d="M0 202H350M0 212H350" stroke={ink} strokeWidth="2" />
      <Shops near={near} />
      {!near && <Tram />}
    </>
  );
}

export function RestaurantSign() {
  return (
    <>
      <rect width="350" height="160" fill="var(--sky)" />
      <path d="M75 160V77M275 160V77" stroke="#743922" strokeWidth="15" />
      <rect x="14" y="24" width="322" height="87" rx="9" fill="#176353" stroke={ink} strokeWidth="5" />
      <rect x="21" y="31" width="308" height="73" rx="5" fill="none" stroke={gold} strokeWidth="2" />
      <text x="175" y="83" fill="#fff1cf" fontFamily="Arial, sans-serif" fontSize="44" fontWeight="700" letterSpacing="2" textAnchor="middle">
        РЕСТОРАН
      </text>
    </>
  );
}

export function Gallery() {
  return (
    <>
      <path d="M0 0H350V218H0Z" fill="var(--wall)" />
      <path d="M0 141H350V218H0Z" fill="var(--wood)" />
      <path d="M0 141H350M14 218L100 141M335 218L250 141" stroke="#a4572a" strokeWidth="4" />
      {[16, 130, 244].map((x, i) => (
        <g key={x} transform={`translate(${x} 23)`}>
          <rect width="90" height="87" fill={i === 1 ? '#205453' : '#82bfbb'} stroke="#703a24" strokeWidth="9" />
          {i === 1 ? (
            <>
              <path d="M27 33L42 61M60 23L45 56" stroke="#9fc353" strokeWidth="4" />
              <circle cx="27" cy="27" r="13" fill="#ee5430" />
              <circle cx="59" cy="24" r="11" fill={gold} />
              <path d="M26 48H62L55 74H33Z" fill="#fff1cf" />
            </>
          ) : (
            <>
              <circle cx={i ? 63 : 27} cy="26" r="14" fill="#ffce6c" />
              <path d={i ? 'M4 57L21 23L65 67L86 46V83H4Z' : 'M4 61L63 21L86 53V83H4Z'} fill="#276f62" />
              <path d="M4 71Q51 49 86 74V83H4Z" fill="#85a143" />
            </>
          )}
          <rect width="90" height="87" stroke={gold} strokeWidth="2" fill="none" />
        </g>
      ))}
      <path d="M99 164V193M251 164V193" stroke={ink} strokeWidth="12" />
      <path d="M78 164L95 149H255L272 164V175H78Z" fill="#a83726" stroke={ink} strokeWidth="3" />
      <path d="M79 164H271" stroke="#f59148" strokeWidth="3" />
    </>
  );
}

export function Dinner() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M0 141H350V218H0Z" fill="var(--wood)" />
      <path d="M120 140V35Q177 -17 230 35V140Z" fill="var(--window)" stroke="#783521" strokeWidth="7" />
      <path d="M175 12V140M120 59H230" stroke="#783521" strokeWidth="4" />
      {[86, 264].map((x) => (
        <g key={x} transform={`translate(${x} 0)`}>
          <path d="M0 0V30" stroke={ink} strokeWidth="4" />
          <circle cy="47" r="12" fill="#fff6c1" />
          <path d="M-23 45Q0 -4 23 45Z" fill="#b63d26" stroke={ink} strokeWidth="3" />
          {[-45, 45].map((cx) => (
            <rect key={cx} x={cx - 24} y="78" width="48" height="120" rx="10" fill="#753526" stroke={ink} strokeWidth="3" />
          ))}
          <path d="M-69 114H69L79 145V189H-79V145Z" fill="#fff3d4" stroke={ink} strokeWidth="3" />
          <path d="M-77 152H77M-77 180H77" stroke="#b53b22" strokeWidth="5" />
          <path d="M-69 166H69" stroke="#b53b22" strokeWidth="9" strokeDasharray="9 10" />
          {[-39, 39].map((cx) => (
            <g key={cx} transform={`translate(${cx} 0)`}>
              <ellipse cy="133" rx="22" ry="9" fill="#fff" stroke="#226b63" strokeWidth="3" />
              <path d="M-27 122V142M27 122V142" stroke={ink} strokeWidth="3" />
              <path d="M-8 94H8Q9 109 0 109Q-9 109 -8 94M0 109V119M-6 119H6" fill="#fff3d4" stroke={ink} strokeWidth="2" />
            </g>
          ))}
          <path d="M-9 92H9V122H-9Z" fill="#df9429" stroke={ink} strokeWidth="2" />
          <path d="M0 86Q-13 81 0 64Q13 81 0 86" fill="#df4824" />
        </g>
      ))}
    </>
  );
}
