import { Figure, gold, ink } from '../../lesson-01/art/People';
import { Hand, cream } from './Meetings';
import { Kitchen, Table } from './Drinks';

export function Showing() {
  return (
    <>
      <Kitchen />
      <g transform="translate(73 9) rotate(10 0 147)">
        <Figure who="Mum" x={0} y={0} pose="nod" scale={1.18} />
      </g>
      <Figure who="Child" x={267} y={49} scale={0.85} flip />
      <Table />
      <g transform="translate(191 120) rotate(-8)">
        <rect x="-57" y="-44" width="114" height="88" fill="#fffae7" stroke={ink} strokeWidth="3" />
        <path d="M37 -44L57 -24H37Z" fill="#f3d9b2" stroke="#ad8054" strokeWidth="2" />
        <Hand x={55} y={22} flip />
      </g>
      <Hand x={296} y={165} flip />
      {[
        [14, 186, 12],
        [72, 200, -28],
        [120, 180, 22],
        [177, 203, -9],
        [241, 179, 19],
        [285, 191, -16],
      ].map(([x, y, a], i) => (
        <g key={x} transform={`translate(${x} ${y}) rotate(${a})`} stroke={ink} strokeWidth="2">
          <path d="M0 -5H43L53 0L43 5H0Z" fill={['#185e52', gold, '#be462c', '#387db1', '#7f4081', '#afd745'][i]} />
          <path d="M9 -4V4M38 -4V4" stroke={cream} />
        </g>
      ))}
    </>
  );
}

// A single, slightly wobbly crayon drawing, shared with the caption exercise.
export function Drawing() {
  return (
    <g strokeWidth="3" fill="none">
      <rect width="350" height="218" fill="#fffbed" />
      <path d="M9 29L93 12L37 29L132 13L93 33L182 13L151 31L215 16L196 29L264 11" stroke="#57acdc" opacity=".66" strokeWidth="5" />
      <g stroke="#edaf1a">
        <path d="M310 17Q327 14 330 34Q326 54 304 49Q285 42 295 27L310 17" fill="#ffe763" />
        <path d="M296 17L288 8M286 33L273 36M295 50L285 62M314 55L317 68M331 47L344 56M335 29L345 24M324 15L328 6" />
        <path d="M304 29v2M319 28v2M304 39q6 7 15 -2" stroke="#c36726" />
      </g>
      <path d="M8 140L183 111L177 122L336 113M15 197L54 186M271 180l65 -18 -36 21 41 -7M306 200l34 -6" stroke="#6baf42" strokeWidth="5" />
      <path d="M179 210L208 167L193 151L212 118M285 208L224 166L209 151L221 117" stroke="#aa6733" />
      <path d="M221 196l31 2 -23 -12M210 180l26 7 -16 -12M208 163l-5 -14" stroke="#e6bc73" strokeWidth="5" />
      <g stroke="#336597">
        <path d="M136 94L137 123L181 119L179 94ZM145 103l7 -1 1 8 -8 1ZM163 120l-1 -16 9 -1 1 16" />
        <path d="M210 91L208 113L244 110L243 90ZM224 111l-1 -14 11 1 -2 12" />
        <path d="M253 89L251 137L330 131L328 83ZM260 103l19 -3 1 19 -21 1ZM297 133l-1 -30 16 -1 2 28M268 104v15M260 110h20" />
      </g>
      <path d="M131 96L158 70L187 95L131 97M205 93L225 74L248 91L208 92M243 92L282 64L338 86L244 92" fill="#f09b6d" stroke="#c94728" />
      <path d="M259 89L281 69L275 84L288 73L287 86L299 79L301 84L311 81M150 91l9 -12 4 11 4 -5" stroke="#c94728" />
      <g stroke="#643525" strokeWidth="2.6">
        <path d="M246 64L245 47L253 54L262 53L270 45L269 62Q262 71 246 64ZM252 66Q238 90 255 83L266 75L261 66" fill="#e79436" />
        <path d="M251 58h1M262 57h1M256 61h2M249 81Q230 80 239 65M253 76v7M258 73v6" />
      </g>
      <path d="M316 171l-4 -14 -6 15 -6 -10M251 154l-6 -15 -3 14M19 175l-10 -18 13 9 2 -15M168 194l-2 -13 8 9 3 -14" stroke="#529534" />
      <g stroke="#51302c" strokeWidth="4">
        <path d="M62 167L57 203L39 206M121 167L127 201L145 202" />
        <path d="M45 138L23 154L10 141M132 134L157 159L174 142" />
        <path d="M83 112C29 95 14 175 64 184Q158 202 142 140Q139 106 83 112" fill="#c47da3" stroke="#88385c" />
        <path d="M49 159l7 -24 -2 40 14 -33 -4 33 17 -38 -3 45 17 -43 -6 38 25 -45 -11 43 23 -35 -10 32 15 -19" stroke="#963865" strokeWidth="5" />
        <path d="M50 54L34 21L57 39L52 20L72 45M94 41L108 18L112 32L132 15L123 61" fill="#a96c3c" />
        <path d="M36 75C34 36 94 28 125 51C159 81 129 136 77 128Q25 124 36 75" fill="#ffdda9" />
        <path d="M57 64q7 -12 14 -1q1 10 -12 8ZM97 63q4 -15 13 -4q3 10 -11 9Z" fill="#51302c" />
        <path d="M71 111q17 13 37 -5M53 88L15 79M56 97L12 100M62 102L26 119M112 87l37 -15M117 94l40 -3M113 101l39 13" />
        <path d="M86 66Q109 69 113 86Q114 103 83 106Q49 102 65 80Q73 69 86 66" fill="#f17e56" stroke="#c63f22" />
        <path d="M70 87l11 -10 -3 19 13 -23 -1 25 12 -17 -2 13" stroke="#d64c32" />
      </g>
    </g>
  );
}

export function Magnets() {
  const pointers = 'M28 211L84 153L80 168M84 153L67 158M325 210L317 143L254 72L271 78M254 72L258 88';
  return (
    <>
      <rect width="350" height="218" fill="var(--metal)" />
      <path d="M9 11H341V218M18 146V64" fill="none" stroke="#284654" strokeWidth="6" />
      <g transform="translate(38 17) scale(.8)">
        <Drawing />
        <circle cx="13" cy="13" r="13" fill="#db472b" stroke={ink} strokeWidth="3" />
        <circle cx="335" cy="201" r="13" fill={gold} stroke={ink} strokeWidth="3" />
      </g>
      <g stroke={cream} strokeWidth="7" fill="none">
        <path d={pointers} />
      </g>
      <path d={pointers} stroke={ink} strokeWidth="3" fill="none" />
    </>
  );
}
