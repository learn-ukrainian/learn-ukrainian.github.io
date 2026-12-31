import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Photo, type PhotoName } from './Photos';
import { clip } from './sounds';
import words from './words.json';

const subjects: Record<string, PhotoName> = {
  'The blank card at the photo club': 'blank',
  'The two spaces on the practice sheet': 'blank',
  'The photo of a friend': 'friend',
  'The photo of Kyiv': 'kyiv',
  'The star on the map of Ukraine': 'capital',
  'The cat in the photo': 'cat',
  'The city panorama': 'kyiv',
  'The big cat': 'cat',
  'Kyiv from above': 'kyiv',
  'The town seen from a hill': 'town',
  'The shore with waves': 'coast',
  'The pen and blank card': 'blank',
  'The little cat': 'kitten',
  'The photo of Odesa': 'coast',
  'The capital letters on the alphabet poster': 'alphabet',
  'The lowercase letters on the alphabet poster': 'alphabet',
  'The handwritten exhibition card': 'blank',
  'The narrow card with a hyphen': 'blank',
  'The blank lines for your name and city': 'blank',
};
const pictures = Object.fromEntries(Object.entries(subjects).map(([label, name]) => [label, <Photo name={name} />]));
const recordings = words.groups.flatMap(group => group.items.filter(item => item.line).map(item => clip(item.line)));

export function WordList() {
  return <MyWords list={words} recordings={recordings} pictures={pictures} />;
}

export function Credits() {
  return <footer>
    <a href="#club">↑ Back to the start</a>
    <details>
      <summary>Recordings</summary>
      <p>Recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko, Ukrainian Lessons</a>.
        <a href="https://www.ukrainianlessons.com/terms-and-conditions/"> Terms of use</a></p>
      <p>Shtooka Project recordings from Wikimedia Commons, converted to MP3 under
        <a href="https://creativecommons.org/licenses/by/3.0/us/"> CC BY 3.0 US</a>.
        Halia Raptova and Nicolas Vion recorded
        <a href="https://commons.wikimedia.org/wiki/File:Uk-ґудзик.ogg"> button</a>,
        <a href="https://commons.wikimedia.org/wiki/File:Uk-журнал.ogg"> magazine</a>,
        <a href="https://commons.wikimedia.org/wiki/File:Uk-слово.ogg"> word</a> and
        <a href="https://commons.wikimedia.org/wiki/File:Uk-і.ogg"> і</a>.
        Zhenia Muzyka and Nicolas Vion recorded
        <a href="https://commons.wikimedia.org/wiki/File:Uk-Андрій.ogg"> Andrii</a> and
        <a href="https://commons.wikimedia.org/wiki/File:Uk-Олена.ogg"> Olena</a>.</p>
      <p>Tohaomg recorded <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Київ.wav">Kyiv</a> and
        <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav"> Marta</a> for Lingua Libre.
        Converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
      <p>Computer voices by <a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.
        Mariia speaks with Achernar, Roman with Puck and the reader with Leda.</p>
    </details>
  </footer>;
}
