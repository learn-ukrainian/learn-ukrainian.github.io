import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Speech, type AudioFiles } from '../../../../trail-post/lesson/Speech';
import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { Arrival, Directions, International, OpenClosed } from './Street';
import { Dictation, OpeningHours, SevenSigns } from './Writing';
import { Intonation, Punctuation, WordStress, Warnings, Facades } from './Signs';
import { LunchCall, Restaurant, Leaving } from './Lunch';
import { Scene, Tile } from './Pictures';
import { vocabulary, recordings } from './sounds';
import list from './words-7.json';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './lesson-07.css';

const parts = {
  start: 'Where’s the entrance?', friends: 'At the shop', dictation: 'Write the signs', international: 'What’s this?',
  directions: 'Directions', open: 'Open or closed?', 'write-hours': 'Write open and closed', intonation: 'Three voices',
  punctuation: 'Punctuation', stress: 'Word stress', warnings: 'Notices', facades: 'Read the signs', seven: 'Seven signs',
  lunch: 'Lunch plans', food: 'At the restaurant', leaving: 'Find the exit', words: 'My words',
};

const pictures = {
  'The door at the end of the hall': <Scene name="hall" />,
  'Marta looking relieved': <Tile subject="relieved" />,
  'The person going into the building': <Tile subject="enter" />,
  'The person leaving the building': <Tile subject="leave" />,
  'The train at the underground platform': <Tile subject="metro" />,
  'The door with the restroom symbols': <Tile subject="restroom" />,
  'The tables and the waiter': <Tile subject="restaurant" />,
  'The shop serving customers': <Tile subject="shop" />,
  'The shop with the shutters down': <Tile subject="shutters" />,
  'The crossed-out cigarette': <Scene name="warning" />,
  'The same crossed-out cigarette': <Scene name="secondWarning" />,
};

export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning street-signs">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="7">
        <Progress lesson={7} parts={parts} night={night} toggle={() => setNight(!night)} />
        <article>
          <Arrival /><Dictation /><International /><Directions /><OpenClosed /><OpeningHours />
          <Intonation /><Punctuation /><WordStress /><Warnings /><Facades /><SevenSigns />
          <LunchCall /><Restaurant /><Leaving />
          <MyWords list={list} recordings={recordings} pictures={pictures} />
          <footer>
            <a href="#start">↑ Back to the start</a>
            <details>
              <summary>Recordings</summary>
              <p>Recordings by Anna Ohoiko, © <a href="https://www.ukrainianlessons.com/">Ukrainian Lessons</a>.
                {' '}<a href="https://www.ukrainianlessons.com/terms-and-conditions/">Terms of use</a></p>
              <p>Tohaomg recorded <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav">Marta</a> for Lingua Libre.
                Converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
              <p>Computer voices Achernar, Puck and Leda from <a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
            </details>
          </footer>
        </article>
      </main>
    </Speech>
  </div>;
}
