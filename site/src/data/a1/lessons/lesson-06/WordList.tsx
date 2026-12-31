import { LessonEnd } from '../../../../trail-post/lesson/Progress';
import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Joined } from '../../../../trail-post/lesson/LetterPractice';
import { Juice, Night, Photo, Tile } from './CafeArt';
import { recordings, w } from './sounds';
import list from './words.json';

const pictures = {
  'The bowl of soup in the menu': <Tile item="soup" />,
  'The bowl of red borshch': <Tile item="soup" />,
  'The portrait and the cat': <span className="thumb-pair"><Tile item="marta" /><Tile item="cat" /></span>,
  'The jug above the nearly empty glass': <Juice scene="offer" />,
  'The outstretched glass': <Juice scene="accept" />,
  'The hand covering the glass': <Juice scene="refuse" />,
  'The empty glass and the jug': <Juice scene="ask" />,
  'The paper photo': <Tile item="photo" />,
  'The mobile phone': <Tile item="phone" />,
  'The café in the street photo': <Photo scene="buildings" />,
  'The friends ending their bedtime video call': <Night />,
  'The bowl of red soup with sour cream': <Tile item="soup" />,
  'The jug of juice': <Tile item="jug" />,
  'The café with tables and cups': <Tile item="cafe" />,
  'The name card': <Photo scene="card" />,
  'The porch of the house': <Tile item="porch" />,
  'The chart of all 33 letters': <span lang="uk">А…Я</span>,
  'One box in the alphabet chart': <span lang="uk">Щ щ</span>,
  'The contact list on the phone': <span className="thumb-pair"><Tile item="roman" /><Tile item="olena" /></span>,
  'The open jar of fruit jam': <Tile item="jam" />,
  'The large metal bell': <Tile item="bell" />,
  'The four-hole button on the coat sleeve': <Photo scene="sleeve" />,
  'The ball beside the cat': <Photo scene="ballDetail" />,
  'The handwritten photo captions': <Joined text={w.photo.uk} quiz />,
};

export function WordList() {
  return <>
    <MyWords list={list} recordings={recordings} pictures={pictures} />
    <footer>
      <a href="#start">↑ Back to the start</a>
      <details>
        <summary>Recordings and videos</summary>
        <p>Letter videos and recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko, Ukrainian Lessons</a>.
          {' '}<a href="https://www.ukrainianlessons.com/episode5/">Episode 5</a> (246.425–246.920 s).
          {' '}<a href="https://www.ukrainianlessons.com/terms-and-conditions/">Terms of use</a></p>
        <p>Recordings from the Shtooka Project, converted to MP3 for the course. Halia Raptova and Nicolas Vion recorded
          {' '}<a href="https://commons.wikimedia.org/wiki/File:Uk-і.ogg">{w.plus.uk}</a>,
          {' '}<a href="https://commons.wikimedia.org/wiki/File:Uk-ґудзик.ogg">button</a>,
          {' '}<a href="https://commons.wikimedia.org/wiki/File:Uk-кафе.ogg">café</a>,
          {' '}<a href="https://commons.wikimedia.org/wiki/File:Uk-ще.ogg">more</a> and
          {' '}<a href="https://commons.wikimedia.org/wiki/File:Uk-слово.ogg">word</a>. Zhenia Muzyka and Nicolas Vion recorded
          {' '}<a href="https://commons.wikimedia.org/wiki/File:Uk-Андрій.ogg">Andrii</a> and
          {' '}<a href="https://commons.wikimedia.org/wiki/File:Uk-Олена.ogg">Olena</a>.
          {' '}<a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
        <p>Tohaomg recorded <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Київ.wav">Kyiv</a> and
          {' '}<a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav">Marta</a> for Lingua Libre.
          Converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
        <p>The computer-made voices are Achernar, Achird, Puck and Leda from
          {' '}<a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
      </details>
      <LessonEnd message="End of lesson 6." nextLesson={7} nextLabel="Lesson 7 — Read the signs →" />
    </footer>
  </>;
}
