import { gold, ink, skin } from '../../lesson-01/art/People';
import { Cat } from '../../lesson-01/art/Tiles';
import { cream } from './Meetings';
import { Glass } from './Drinks';

export function SleepyCat() {
  return (
    <>
      <rect width="350" height="218" fill="var(--wall)" />
      <path d="M0 164H350V218H0Z" fill="var(--wood)" />
      <g stroke={ink} strokeWidth="4">
        <path d="M78 217V38Q173 -4 272 38V217M116 31V151M174 31V151M232 31V151" stroke="#743922" strokeWidth="15" fill="none" />
        <rect x="51" y="146" width="247" height="31" rx="9" fill="#914729" />
        <rect x="56" y="134" width="237" height="28" rx="14" fill="#34796b" />
        <ellipse cx="187" cy="111" rx="84" ry="43" fill="#dc842c" />
        <path d="M169 73L176 90M193 69L197 84M217 76L219 88" stroke="#aa4924" strokeWidth="7" />
        <path d="M258 118Q245 145 171 142" strokeWidth="22" fill="none" />
        <path d="M258 118Q245 145 171 142" stroke="#dc842c" strokeWidth="15" fill="none" />
        <ellipse cx="117" cy="144" rx="24" ry="9" fill={cream} />
      </g>
      <g transform="translate(121 49) rotate(-8 0 56) scale(.91)">
        <svg x="-73" y="20" width="146" height="87" viewBox="-73 20 146 87" overflow="hidden">
          <Cat />
        </svg>
        {[-21, 21].map((x) => (
          <g key={x} transform={`translate(${x} 74)`}>
            <circle r="8" fill="#dc842c" />
            <path d="M-9 0Q0 9 9 0" stroke={ink} strokeWidth="4" fill="none" />
          </g>
        ))}
      </g>
    </>
  );
}

function Cottage() {
  return (
    <g stroke={ink} strokeWidth="3">
      <path d="M0 0H82V48H0Z" fill="#fffae7" />
      <path d="M8 16H27V36H8ZM56 16H74V36H56ZM34 14H49V48H34Z" fill="#327777" />
      <path d="M17 16V35M65 16V35" stroke={cream} />
      <path d="M-7 6L10 -22H70L89 6Z" fill="#bb422a" />
    </g>
  );
}

export function Village() {
  return (
    <>
      <rect width="350" height="218" fill="var(--sky)" />
      <circle cx="280" cy="30" r="20" fill="#ffda79" />
      <path d="M0 61Q72 23 162 65Q300 29 350 63V218H0Z" fill="var(--hill)" />
      <path d="M0 52L350 85V213H0Z" fill="#87a43c" />
      <path d="M0 56L151 84L350 59V78L177 96L0 76Z" fill="#ffc14a" />
      <path d="M173 94C267 130 159 137 123 218H245C203 177 306 123 182 94Z" fill="var(--wall)" />
      <g transform="translate(128 46)" stroke={ink} strokeWidth="2.5">
        <path d="M0 54V13H53V54Z" fill={cream} />
        <path d="M-5 15L11 -6H42L58 15Z" fill="#20615f" />
        <path d="M16 -5Q7 -18 26 -28Q45 -18 36 -5Z" fill={gold} />
        <path d="M26 -28V-42M20 -37H32" />
        <path d="M18 54V36A8 8 0 0 1 34 36V54Z" fill="#24535b" />
      </g>
      <g transform="translate(49 94) scale(.7)">
        <Cottage />
      </g>
      <g transform="translate(238 97) scale(.7)">
        <Cottage />
      </g>
      <g transform="translate(11 120) scale(1.2)">
        <Cottage />
      </g>
      <g transform="translate(253 137) scale(1.12)">
        <Cottage />
      </g>
      <path d="M0 196L115 186M250 199L350 207" stroke="#21524c" strokeWidth="17" strokeDasharray="4 7" strokeLinecap="butt" />
    </>
  );
}

function Seats({ y, offset }: { y: number; offset: number }) {
  return (
    <g transform={`translate(${offset} ${y})`}>
      {[0, 1, 2, 3, 4, 5, 6].map((i) => (
        <rect key={i} x={i * 55} width="52" height="52" rx="13" fill="#ac372a" stroke={ink} strokeWidth="4" />
      ))}
    </g>
  );
}

export function Screen() {
  return (
    <>
      <rect width="350" height="218" fill="#1e394c" />
      <rect x="34" y="11" width="282" height="115" rx="3" fill={cream} />
      <path d="M42 19H308V118H42Z" fill="#82c7c7" />
      <circle cx="112" cy="52" r="22" fill={gold} />
      <path d="M42 118L168 60L220 85L271 47L308 79V118" fill="#23594f" />
      <path d="M42 95Q131 111 195 99T308 98V118H42Z" fill="#3e8294" />
      <path d="M132 100L169 49V100ZM176 58V100H199ZM122 104H206L191 114H140Z" fill={cream} />
      <Seats y={136} offset={-14} />
      <Seats y={161} offset={-40} />
      <g stroke={ink} strokeWidth="3">
        <path d="M40 204Q39 166 75 166T112 204" fill="#266b6c" />
        <circle cx="75" cy="150" r="25" fill="#7d4028" />
        <path d="M236 203Q241 158 272 166T312 204" fill={gold} />
        <circle cx="272" cy="149" r="28" fill="#45282a" />
        <path d="M119 157L126 199H164L173 157Z" fill="#bd4124" />
        <path d="M132 162L135 196M146 162V196M160 162L157 196" stroke={cream} strokeWidth="6" />
        <path d="M120 159Q108 146 126 145Q122 129 139 133Q147 118 155 139Q172 129 169 145Q186 149 172 159Z" fill="#ffe38b" />
        <path d="M96 191L121 176M248 188L232 163" stroke="#246361" strokeWidth="16" />
        <circle cx="122" cy="174" r="9" fill={skin} />
        <circle cx="233" cy="156" r="10" fill={skin} />
        <circle cx="238" cy="146" r="7" fill="#ffe38b" />
      </g>
      <Seats y={188} offset={-14} />
    </>
  );
}

export function Moose() {
  return (
    <g stroke={ink} strokeWidth="3">
      <ellipse cx="123" cy="179" rx="85" ry="8" fill="#a4572a" stroke="none" />
      <path d="M91 117L84 180H97L110 124M159 118L155 179H169L179 122" fill="#734126" />
      <path d="M76 85Q109 62 138 77L185 85Q205 89 199 119L192 176H181L178 139L162 120Q131 133 119 125L113 178H101L96 124L68 113Z" fill="#95502c" />
      <path d="M194 82L209 92L199 102" fill="#663a29" />
      <path
        d="M69 68Q22 64 10 26Q8 10 23 29L33 38Q21 8 32 15L47 34Q48 6 55 27L57 43L68 35L65 56L79 59Q109 46 108 24Q114 9 118 33L130 16Q138 8 132 34L149 20Q164 14 150 40Q135 64 85 67Z"
        fill="#e69f52"
      />
      <path d="M48 75Q23 70 27 57Q45 57 53 67M77 72Q103 48 109 62Q105 80 82 79" fill="#a45e32" />
      <path d="M53 62Q76 52 86 76L73 108Q66 139 44 131Q17 134 16 113Q16 101 34 96Z" fill="#a25b33" />
      <path d="M65 102Q52 92 32 97Q8 101 16 122Q19 135 50 131Q66 127 65 102Z" fill="#cc8451" />
      <path d="M72 105L86 111L80 140L66 130Z" fill="#643528" />
      <circle cx="56" cy="81" r="4" fill={ink} />
      <ellipse cx="27" cy="109" rx="4" ry="3" fill={ink} />
      <ellipse cx="47" cy="109" rx="4" ry="3" fill={ink} />
      <path d="M29 122H47" fill="none" />
    </g>
  );
}

export function Forest() {
  return (
    <>
      <rect width="350" height="218" fill="var(--sky)" />
      <path d="M0 109L162 83L350 94V218H0Z" fill="var(--hill)" />
      <path d="M0 150Q135 95 350 138V218H0Z" fill="#8cae48" />
      <path d="M164 125Q231 132 166 154T225 218H307Q150 185 189 158T164 125" fill="var(--wall)" />
      {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
        <g key={i} transform={`translate(${i * 44} ${128 + Math.abs(i - 4) ** 2 * 4}) scale(${0.5 + Math.abs(i - 4) * 0.26})`}>
          <path d="M0 0V-80" stroke="#663125" strokeWidth="10" />
          <path
            d="M0 -155L-27 -95H-18L-38 -62H-24L-46 -28H46L24 -62H38L18 -95H27Z"
            fill={i % 2 ? '#2a7759' : '#155346'}
            stroke="#163b39"
            strokeWidth="2.5"
          />
          <path d="M-13 -87L0 -95L13 -87M-22 -51L0 -66L22 -51" stroke="#83a94c" strokeWidth="4" fill="none" />
        </g>
      ))}
    </>
  );
}

export function Dream() {
  return (
    <>
      <rect width="350" height="218" fill="var(--sky)" />
      <path d="M0 141Q83 90 177 140V218H0Z" fill={cream} stroke={ink} strokeWidth="4" />
      <g transform="translate(82 140) rotate(25)" stroke={ink} strokeWidth="3">
        <circle r="48" fill="#853d21" />
        <ellipse cx="9" cy="8" rx="39" ry="42" fill={skin} />
        <path d="M-31 6Q-39 -37 0 -41Q31 -42 45 -11Q28 -13 14 -24Q-2 0 -31 6" fill="#853d21" stroke="none" />
        <path d="M-17 8q6 8 14 0M16 8q6 8 14 0M3 30q8 6 14 -1" fill="none" />
      </g>
      <path d="M17 218Q118 135 350 150V218Z" fill="#27786e" stroke={ink} strokeWidth="4" />
      <path d="M95 218Q191 165 350 177" fill="none" stroke={gold} strokeWidth="8" strokeDasharray="9 13" />
      <g fill="#fff9e6" stroke="#24455b" strokeWidth="3">
        <circle cx="126" cy="78" r="6" />
        <circle cx="149" cy="62" r="10" />
        <path d="M200 105C158 106 155 47 191 42Q200 3 240 19Q281 -8 294 31C343 29 349 91 311 97Q287 138 254 112Q219 136 200 105Z" />
      </g>
      <g stroke={ink} strokeWidth="3">
        <path d="M233 75V96M277 75V96" strokeWidth="7" />
        <path d="M222 70Q204 39 237 42Q254 21 268 40Q296 27 295 55Q308 76 286 81Q266 97 253 83Q228 96 222 70" fill={cream} />
        <path d="M216 53Q198 44 198 61L211 64Q210 89 225 85Q236 81 236 61Q257 62 248 51L234 53Z" fill="#684431" />
        <path d="M218 65h1M228 65h1" stroke="white" strokeWidth="4" />
      </g>
    </>
  );
}

export function Cent() {
  return (
    <g stroke="#713625" strokeWidth="4">
      <circle cx="114" cy="101" r="78" fill="#a45627" />
      <circle cx="114" cy="94" r="78" fill="#df8750" />
      <circle cx="114" cy="94" r="67" fill="none" strokeDasharray="1 9" />
      <path d="M78 74L111 47H132V125H151V143H80V125H106V78L89 90Z" fill="#ffc581" />
      <path d="M41 83Q48 42 94 24" fill="none" stroke="#ffd28c" strokeWidth="6" />
    </g>
  );
}

export function Llama() {
  return (
    <g stroke={ink} strokeWidth="3">
      <ellipse cx="119" cy="178" rx="85" ry="8" fill="#a4572a" stroke="none" />
      {[71, 92, 155, 174].map((x) => (
        <path key={x} d={`M${x} 119v55h-11v-55`} fill="#c5844f" />
      ))}
      <path d="M172 99Q182 74 203 89Q203 105 177 112" fill={cream} />
      <path
        d="M53 59L85 55L103 96Q121 81 135 94Q149 79 161 94Q189 85 186 109Q201 130 178 140Q164 157 149 141Q130 153 114 142Q92 154 84 139Q49 145 50 119Z"
        fill={cream}
      />
      <path d="M46 47Q19 27 42 9Q41 26 58 38M73 40Q88 26 84 8Q109 23 83 48" fill="#c5844f" />
      <path d="M41 41Q44 23 61 34Q82 20 86 45Q98 58 79 69Q61 82 44 64Z" fill={cream} />
      <ellipse cx="46" cy="65" rx="22" ry="14" fill="#e6ab71" />
      <path d="M33 62L41 63L37 67ZM38 68Q43 73 49 69" fill={ink} />
      <circle cx="64" cy="49" r="3" fill={ink} />
      <path d="M55 92L91 79M58 104L94 91" stroke="#c53d27" strokeWidth="6" />
      <path d="M116 113q6 9 13 0M148 125q6 9 14 0M159 103q6 8 11 0" stroke="#bd8650" fill="none" />
    </g>
  );
}

export function Milk() {
  return (
    <>
      <g stroke={ink} strokeWidth="4">
        <path d="M47 29H91V53Q114 74 114 87V164Q61 179 24 164V87Q24 74 47 53Z" fill="#d0eddf" />
        <path d="M51 46H87V57Q109 76 109 88V159Q70 172 29 159V88Q29 76 51 57Z" fill="#fffdf1" stroke="none" />
        <rect x="42" y="16" width="54" height="17" rx="4" fill="#235589" />
        <path d="M25 92H113V137H25Z" fill="#337ab1" />
        <path d="M69 96Q43 124 69 132Q95 124 69 96" fill="white" stroke="none" />
      </g>
      <g transform="translate(67 47) scale(.77)">
        <Glass milk />
      </g>
    </>
  );
}

export function Salad() {
  return (
    <g stroke={ink} strokeWidth="3">
      <ellipse cx="115" cy="168" rx="79" ry="9" fill="#a4572a" stroke="none" />
      {[35, 71, 107, 143, 179].map((x, i) => (
        <g key={x} transform={`translate(${x} ${78 - (i % 2) * 18}) rotate(${(i - 2) * 14})`}>
          <path d="M0 39Q-32 19 -20 -6Q-25 -37 0 -29Q20 -43 25 -15Q33 27 0 39" fill={i % 2 ? '#378448' : '#9bbc3d'} />
          <path d="M0 39V-16M-12 -5L0 6L14 -7" stroke="#28603d" fill="none" />
        </g>
      ))}
      {[53, 123, 167].map((cx, i) => (
        <circle key={cx} cx={cx} cy={i === 2 ? 65 : 85} r="18" fill="#da4724" />
      ))}
      {[84, 185].map((cx) => (
        <circle key={cx} cx={cx} cy="91" r="20" fill="#d3e772" stroke="#246144" strokeWidth="7" />
      ))}
      <path d="M15 99H215Q202 170 115 170Q28 170 15 99Z" fill={cream} />
      <path d="M27 120H203M49 142H181" stroke="#27786e" strokeWidth="6" />
      <path d="M41 131H188" stroke="#b53b22" strokeDasharray="9 10" strokeWidth="8" />
    </g>
  );
}

export function Space() {
  return (
    <>
      <rect width="350" height="218" fill="#20354b" />
      {[
        [27, 55],
        [88, 73],
        [38, 173],
        [146, 36],
        [229, 28],
        [309, 64],
        [279, 171],
        [185, 190],
        [319, 198],
        [103, 152],
      ].map(([x, y]) => (
        <path key={x} transform={`translate(${x} ${y})`} d="M0 -10L2 -2L9 0L2 2L0 11L-2 2L-9 0L-2 -2Z" fill={cream} />
      ))}
      <path d="M76 11Q53 49 99 48Q74 73 48 45Q37 19 76 11Z" fill="#ffdf75" />
      <g transform="translate(186 111) rotate(-23)">
        <ellipse rx="128" ry="28" fill="none" stroke="var(--metal)" strokeWidth="13" />
        <circle r="65" fill={gold} />
        <path d="M-50 -40Q-11 -28 50 -40M-62 -11Q-19 0 62 -11M-49 41Q0 53 49 41" stroke="#d76429" strokeWidth="9" fill="none" />
        <path d="M-128 0C-128 37 128 37 128 0" fill="none" stroke="var(--metal)" strokeWidth="13" />
      </g>
    </>
  );
}

export function Pineapple() {
  return (
    <g stroke={ink} strokeWidth="3">
      <ellipse cx="115" cy="174" rx="62" ry="8" fill="#a4572a" stroke="none" />
      <path d="M98 82L58 34Q82 35 94 49L84 13L107 39L118 5L128 38L151 16L137 53L168 36L136 80Z" fill="#397f54" />
      <path d="M107 67L90 47L114 59L118 34L123 61L143 51L132 75" fill="#9abb3f" stroke="#144d3e" />
      <rect x="68" y="65" width="94" height="113" rx="44" fill={gold} />
      <path
        d="M76 89L153 157M98 69L159 125M70 128L123 176M151 83L72 148M128 68L70 115M161 112L94 173M158 143L122 175"
        fill="none"
        stroke="#aa5422"
        strokeWidth="4"
      />
    </g>
  );
}
