import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Play, Speech, Turn, type AudioFiles } from '../../../../trail-post/lesson/Speech';
import { Attempt } from '../../../../trail-post/lesson/Practice';
import { Joined, Trace } from '../../../../trail-post/lesson/LetterPractice';
import {
  Breaks,
  JoinClub,
  Labels,
  MatchCards,
  MatchPhotos,
  MissingWord,
  ReadJoins,
  Respond,
  Signs,
  Sizes,
  Stress,
} from './Exercises';
import { Caption, Practice, Sheet, WriteHere } from './Pen';
import { Club, Compare, Photo } from './Photos';
import { clip, Cue, exchange, mic, Reader, Repeat, Say, Talk, vocabulary } from './sounds';
import { Credits, WordList } from './WordList';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './album.css';

function Welcome() {
  return (
    <>
      <header id="club">
        <div>
          <h1>8. <Say text="Я і моє́ мі́сто" /></h1>
          <p>Make a handwritten card for a photo exhibition. Introduce yourself, name your city and say something about it.</p>
          <p>You’ll need a pen, lined paper and a photo of your city. Allow about 45 minutes.</p>
        </div>
        <Club scene="club" />
      </header>
      <h2>1. <Say text="Що писа́ти?" /></h2>
      <p>Марі́я and Рома́н are meeting for the first time at an informal photography club. They’re about the same age and use <b><Say text="ти" /></b>.</p>
      <p><b><Cue action="listen" /></b></p>
      <div className="beside" id="main-text">
        <Talk scene="club" />
        <table>
          <tbody>
            <tr><td><Say text="писа́ти" /></td><td>to write</td></tr>
            <tr><td><Say text="Що писа́ти?" /></td><td>What should I write?</td></tr>
            <tr><td><Say text="мі́сто" /></td><td>city or town</td></tr>
            <tr><td><Say text="ім’я́ і мі́сто" /></td><td>name and city</td></tr>
          </tbody>
        </table>
      </div>
      <p><b><Say text="Писа́ти" /></b> names the activity. You already know the instruction <b><Cue action="write" /></b> — Write.</p>
      <Repeat /> <Reader lines={['Писа́ти.', 'Пиші́ть.', 'Що писа́ти?', 'Ім’я́ і мі́сто.']} pause />
      <h3><Say text="Ім’я́ чи мі́сто?" /></h3>
      <p><b><Cue action="read" /></b> <b><Say text="Ви́беріть." /></b> — Read and choose.</p>
      <p>Sort the handwritten labels into two groups.</p>
      <Labels />
    </>
  );
}

function MyCity() {
  return (
    <section id="mine">
      <h2>2. <Say text="Мій друг і моє́ мі́сто" /></h2>
      <div className="beside">
        <figure>
          <Club scene="friend" />
        </figure>
        <div>
          <p><b><Cue action="listen" /></b> <b><Cue action="read" /></b></p>
          <Talk scene="friend" />
        </div>
      </div>
      <table>
        <tbody>
          <tr><th><Say text="Мій" /></th><th><Say text="Моє́" /></th></tr>
          <tr><td><Say text="мій друг" /> — my friend</td><td><Say text="моє́ мі́сто" /> — my city</td></tr>
          <tr><td><Say text="мій кіт" /> — my cat</td><td><Say text="моє́ ім’я́" /> — my name</td></tr>
          <tr><td><Say text="мій телефо́н" /> — my phone</td><td><Say text="моє́ фо́то" /> — my photo</td></tr>
        </tbody>
      </table>
      <p>
        <b><Say text="Мій" /></b>{' '}
        and{' '}
        <b><Say text="моє́" /></b>{' '}
        are two forms of <i>my</i>. The choice depends on what you’re talking about. Learn the combinations together.
      </p>
      <Repeat /> <Reader lines={['Мій друг. Моє́ мі́сто.', 'Мій кіт. Моє́ ім’я́.', 'Мій телефо́н. Моє́ фо́то.']} pause />
      <h3><Say text="Моє́ мі́сто — Ки́їв." /></h3>
      <div className="beside">
        <div className="locations">
          <Photo name="map" />
          <div>
            <Club scene="cities" />
            <div className="location-labels">
              <Joined quiz text="Ки́їв" />
              <Joined quiz text="Оде́са" />
            </div>
          </div>
        </div>
        <Talk scene="cities" />
      </div>
      <table>
        <tbody>
          <tr><td><Say text="Моє́ мі́сто — Ки́їв." /></td><td>My city is Kyiv.</td></tr>
          <tr><td><Say text="столи́ця" /></td><td>capital city</td></tr>
          <tr><td><Say text="Ки́їв — столи́ця." /></td><td>Kyiv is the capital.</td></tr>
          <tr><td><Say text="мо́ре" /></td><td>sea</td></tr>
          <tr><td><Say text="Тут мо́ре." /></td><td>The sea is here.</td></tr>
          <tr><td><Say text="Чо́рне мо́ре" /></td><td>the Black Sea</td></tr>
        </tbody>
      </table>
      <p>The long dash <b>—</b> separates the two parts of <b><Say text="Моє́ мі́сто — Ки́їв." /></b> No word for <i>is</i> is needed.</p>
      <p>Now compare these two ways of talking about your city.</p>
      <div className="beside">
        <Talk scene="live" />
        <table>
          <tbody>
            <tr><th>Where I live</th><th>My city</th></tr>
            <tr><td><Say text="Я живу́ в Ки́єві." /></td><td><Say text="Моє́ мі́сто — Ки́їв." /></td></tr>
            <tr><td><Say text="Я живу́ в Оде́сі." /></td><td><Say text="Моє́ мі́сто — Оде́са." /></td></tr>
          </tbody>
        </table>
      </div>
      <p>After <b>Моє́ мі́сто —</b> use the name as it appears on a map: <b><Say text="Ки́їв" /></b>, <b><Say text="Оде́са" /></b>.</p>
      <h3><Say text="Мій чи моє́?" /></h3>
      <p><b><Say text="Ви́беріть." /></b> Choose the missing word.</p>
      <MissingWord />
      <h3><Say text="Хто це? Що це?" /></h3>
      <p><b><Say text="Відповіда́йте." /></b> — Answer.</p>
      <p>Practise with Рома́н’s recorded questions. Imagine these are your photos. Say <i>my</i> in each answer.</p>
      <p>Ukrainian uses <b><Say text="хто" /></b> for animals as well as people.</p>
      <p><b><Say text="А це хто?" /></b> — And who’s this?</p>
      <p><b><Say text="А це що?" /></b> — And what’s this?</p>
      <Respond
        photos={['friend', 'cat', 'kyiv']}
        prompts={['club-friend-1', 'album-198', 'album-202']}
        gaps={['👤', '🐈', '🏙️']}
      />
      <Attempt>
        <ol>
          <li><Say text="Це мій друг." /></li>
          <li><Say text="Це мій кіт." /></li>
          <li><Say text="Це моє́ мі́сто." /></li>
        </ol>
        <p>Check: <b><Say text="мій друг" /></b>, <b><Say text="мій кіт" /></b>, but <b><Say text="моє́ мі́сто" /></b>.</p>
      </Attempt>
    </section>
  );
}

function Describe() {
  return (
    <section id="size">
      <h2>3. <Say text="Вели́кий парк і вели́ке мі́сто" /></h2>
      <div className="beside">
        <figure>
          <Club scene="cats" />
        </figure>
        <Talk scene="cats" />
      </div>
      <table>
        <tbody>
          <tr><td><Say text="вели́кий кіт" /></td><td>a big cat</td></tr>
          <tr><td><Say text="мале́нький кіт" /></td><td>a little cat</td></tr>
          <tr><td><Say text="га́рний кіт" /></td><td>a good-looking cat</td></tr>
        </tbody>
      </table>
      <p><b><Say text="Га́рний" /></b> can also mean <i>nice</i> or <i>beautiful</i>.</p>
      <div className="beside">
        <div className="contact">
          <Compare name="shop" />
          <Compare name="restaurant" />
          <Compare name="park" />
          <Photo name="park" />
        </div>
        <div>
          <p><b><Say text="Парк" /></b> — park.</p>
          <p><b><Cue action="read" /></b> <b><Cue action="listen" /></b> <b><Cue action="repeat" /></b></p>
          <Reader
            lines={[
              'Вели́кий магази́н. Мале́нький магази́н.',
              'Вели́кий рестора́н. Мале́нький рестора́н.',
              'Вели́кий парк. Мале́нький парк.',
              'Га́рний парк! Ду́же га́рний парк!',
            ]}
            pause
          />
        </div>
      </div>
      <h3><Say text="А мі́сто?" /></h3>
      <div className="beside">
        <figure>
          <Club scene="skyline" />
        </figure>
        <Talk scene="skyline" />
      </div>
      <p><b><Say text="Вели́ке мі́сто!" /></b> — What a big city!</p>
      <p><b><Say text="І ду́же га́рне!" /></b> — And a very beautiful one!</p>
      <p>
        Just as{' '}
        <b><Say text="мій" /></b>{' '}
        becomes{' '}
        <b><Say text="моє́" /></b>{' '}
        with{' '}
        <b><Say text="мі́сто" /></b>
        , these three words have forms that go with{' '}
        <b><Say text="мі́сто" /></b>{' '}
        too.
      </p>
      <table>
        <tbody>
          <tr><td><Say text="вели́кий парк" /></td><td><Say text="вели́ке мі́сто" /> — a big city</td></tr>
          <tr><td><Say text="мале́нький магази́н" /></td><td><Say text="мале́ньке мі́сто" /> — a small town</td></tr>
          <tr><td><Say text="га́рний рестора́н" /></td><td><Say text="га́рне мі́сто" /> — a beautiful city</td></tr>
        </tbody>
      </table>
      <Repeat />{' '}
      <Reader
        lines={[
          'Вели́кий парк. Вели́ке мі́сто.',
          'Мале́нький магази́н. Мале́ньке мі́сто.',
          'Га́рний рестора́н. Га́рне мі́сто.',
          'Ки́їв — вели́ке мі́сто.',
          'Оде́са — га́рне мі́сто.',
          'Це мале́ньке мі́сто.',
        ]}
        pause
      />
      <h3><Say text="Вели́кий чи мале́нький?" /></h3>
      <p><b><Cue action="read" /></b> <b><Say text="Ви́беріть." /></b></p>
      <Sizes />
      <h3><Say text="А це?" /></h3>
      <p><b><Say text="Відповіда́йте." /></b></p>
      <p>Describe the size in 1, 2 and 4. Say something nice about 3.</p>
      <Respond
        photos={['chair', 'tiny', 'park', 'town']}
        prompts={['album-336', 'album-340', 'album-344', 'album-348']}
      />
      <Attempt>
        <ol>
          <li><Say text="Це вели́кий кіт." /> / <Say text="Ду́же вели́кий кіт!" /></li>
          <li><Say text="Це мале́нький магази́н." /></li>
          <li><Say text="Га́рний парк!" /> / <Say text="Це ду́же га́рний парк!" /></li>
          <li><Say text="Ні, це мале́ньке мі́сто." /></li>
        </ol>
        <p>
          Check the endings:{' '}
          <b><Say text="вели́кий кіт" /></b>
          ,{' '}
          <b><Say text="мале́нький магази́н" /></b>
          ,{' '}
          <b><Say text="га́рний парк" /></b>
          ,{' '}
          <b><Say text="мале́ньке мі́сто" /></b>
          .
        </p>
      </Attempt>
      <h3><Say text="Моє́ мі́сто" /></h3>
      <p>
        Find your city on a Ukrainian-language map (London —{' '}
        <b><Say text="Ло́ндон" /></b>
        , Toronto —{' '}
        <b><Say text="Торо́нто" /></b>
        ). Look at your photo. Say the Ukrainian name, then describe your city.
      </p>
      <p>{mic} <b>Моє́ мі́сто — …</b> …</p>
      <Attempt>
        <ul>
          <li><Say text="Моє́ мі́сто — Ки́їв. Це вели́ке мі́сто." /></li>
          <li><Say text="Моє́ мі́сто — Оде́са. Це ду́же га́рне мі́сто." /></li>
          <li><Say text="Моє́ мі́сто — Бі́ла Це́рква. Це га́рне мі́сто." /></li>
        </ul>
        <p><b><Say text="Бі́ла Це́рква" /></b> is a city in Ukraine.</p>
        <Reader
          lines={[
            'Моє́ мі́сто — Ки́їв. Це вели́ке мі́сто.',
            'Моє́ мі́сто — Оде́са. Це ду́же га́рне мі́сто.',
            'Моє́ мі́сто — Бі́ла Це́рква. Це га́рне мі́сто.',
          ]}
        />{' '}
        <p>Check that you used <b><Say text="моє́" /></b> and a description ending in <b>-е</b>.</p>
      </Attempt>
    </section>
  );
}

function Capitals() {
  return (
    <section id="capitals">
      <h2>4. <Say text="Чо́рне мо́ре і Бі́ла Це́рква" /></h2>
      <div className="prints">
        <figure>
          <Photo name="coast" />
          <figcaption>ЧО́РНЕ МО́РЕ</figcaption>
          <Joined text="Чо́рне мо́ре" quiz />
        </figure>
        <figure>
          <Photo name="bila" />
          <figcaption>БІ́ЛА ЦЕ́РКВА</figcaption>
          <Joined text="Бі́ла Це́рква" quiz />
        </figure>
      </div>
      <p><b><Cue action="read" /></b></p>
      <Reader lines={['Це Чо́рне мо́ре.', 'Це Бі́ла Це́рква. Це мі́сто.']} /> <p>Why does one name have two capitals?</p>
      <ul>
        <li>
          <b><Say text="Чо́рне мо́ре" /></b>{' '}
          — the Black Sea.{' '}
          <b><Say text="Мо́ре" /></b>{' '}
          tells you what kind of place it is: a sea. Write it with a lowercase <b>м</b>.
        </li>
        <li>
          <b><Say text="Бі́ла Це́рква" /></b>{' '}
          — the name of a city.{' '}
          <b><Say text="Це́рква" /></b>{' '}
          means <i>church</i>, but the place in the photo is a city, not a church. Both words belong to its name.
        </li>
      </ul>
      <h3><Say text="Вели́ка лі́тера чи мала́?" /></h3>
      <p>
        <b><Say text="Вели́ка лі́тера" /></b>{' '}
        — capital letter.{' '}
        <b><Say text="Мала́ лі́тера" /></b>{' '}
        — lowercase letter.{' '}
        <b><Say text="Вели́ка" /></b>{' '}
        is the form of{' '}
        <b><Say text="вели́кий" /></b>{' '}
        used with{' '}
        <b><Say text="лі́тера" /></b>
        .
      </p>
      <div className="prints">
        <Photo name="magazine" />
        <Photo name="alphabet" />
      </div>
      <div className="letter-strip">
        {['А а', 'К к', 'М м', 'О о', 'Р р', 'У у', 'Ч ч'].map((pair) => (
          <div key={pair}>
            {pair}
            <Joined text={pair} quiz />
          </div>
        ))}
      </div>
      <Reader
        lines={[
          'Журна́л. Алфа́віт.',
          'Вели́ка лі́тера. Мала́ лі́тера.',
          'Це Марі́я. Це Рома́н. Це мій друг Андрі́й.',
          'Це Украї́на. Це Ки́їв. Це Оде́са.',
          'Це мі́сто. Це столи́ця. Це мо́ре.',
        ]}
      />{' '}
      <p><b><Say text="Журна́л" /></b> — magazine. <b><Say text="Алфа́віт" /></b> — alphabet.</p>
      <p>People’s names and geographical names start with capitals, even in the middle of a sentence.</p>
      <table>
        <tbody>
          <tr><th><Say text="Вели́ка лі́тера" /></th><th><Say text="Мала́ лі́тера" /></th></tr>
          <tr>
            <td>Це <Play clip={clip('Ма́рта')} styleName="initial"><b>М</b>а́рта.</Play></td>
            <td>Це <Play clip={clip('ма́ма')} styleName="initial"><b>м</b>а́ма.</Play></td>
          </tr>
          <tr><td>Це <b>Р</b>ома́н.</td><td>Це <b>д</b>руг.</td></tr>
          <tr><td>Це <b>К</b>и́їв.</td><td>Це <b>м</b>і́сто.</td></tr>
          <tr><td>Це <b>У</b>краї́на.</td><td>Це <b>ш</b>ко́ла.</td></tr>
          <tr><td>Це <b>Ч</b>о́рне <b>м</b>о́ре.</td><td>Це <b>м</b>о́ре.</td></tr>
        </tbody>
      </table>
      <h3><Say text="Сло́во, ре́чення, текст" /></h3>
      <p>Three useful labels for working with your card:</p>
      <table>
        <tbody>
          <tr><td><Say text="сло́во" /> — word</td><td><Say text="Ки́їв" /></td></tr>
          <tr><td><Say text="ре́чення" /> — sentence</td><td><Say text="Ки́їв — столи́ця." /></td></tr>
          <tr><td><Say text="текст" /> — text</td><td>Мене́ зва́ти Марі́я. Моє́ мі́сто — Ки́їв. Ки́їв — столи́ця.</td></tr>
        </tbody>
      </table>
      <Reader
        lines={['Сло́во. Ки́їв.', 'Ре́чення. Ки́їв — столи́ця.', 'Текст. Мене́ зва́ти Марі́я. Моє́ мі́сто — Ки́їв. Ки́їв — столи́ця.']}
      />{' '}
      <p>Start each <b><Say text="ре́чення" /></b> with a capital.</p>
      <h3><Say text="Вели́ка лі́тера: де?" /></h3>
      <p>The exhibition labels arrived in block capitals. Rewrite the last two by hand, using capitals only where needed.</p>
      <Reader
        lines={['ЦЕ ОЛЕ́НА.', 'ЦЕ МІЙ ДРУГ.', 'ЦЕ УКРАЇ́НА.', 'ЦЕ ШКО́ЛА.', 'МОЄ́ МІ́СТО — ОДЕ́СА.', 'ЦЕ ЧО́РНЕ МО́РЕ.']}
        pause
      />{' '}
      <Reader lines={['МОЄ́ МІ́СТО — БІ́ЛА ЦЕ́РКВА.']} />
      <p><b><Cue action="write" /></b></p>
      <ol>
        <li>ЦЕ ЧО́РНЕ МО́РЕ.<Sheet /></li>
        <li>МОЄ́ МІ́СТО — БІ́ЛА ЦЕ́РКВА.<Sheet /></li>
      </ol>
      <Attempt answers>
        {['Це Чо́рне мо́ре.', 'Моє́ мі́сто — Бі́ла Це́рква.'].map((text, i) => (
          <div key={text}>
            {i + 1}. {text}
            <Caption text={text} capitals />
          </div>
        ))}
        <p>The other labels in ordinary handwriting:</p>
        {['Це Оле́на.', 'Це мій друг.', 'Це Украї́на.', 'Це шко́ла.', 'Моє́ мі́сто — Оде́са.'].map((text) => (
          <div key={text}>
            {text}
            <Caption text={text} capitals />
          </div>
        ))}
      </Attempt>
    </section>
  );
}

function Vowels() {
  return (
    <section id="stress">
      <h2>5. <Say text="Слу́хайте: Е та И" /></h2>
      <p>Before you write your own card, listen again to some of the words you’ll use.</p>
      <Talk scene="vowels" />
      <p><b><Cue action="listen" /></b> Listen to the first vowel.</p>
      <Reader lines={['Жи́ти. Живу́.', 'Жи́ти. Живу́.', 'Се́ла. Село́.', 'Се́ла. Село́.']} />
      <table>
        <tbody>
          <tr><th>Stressed</th><th>Unstressed</th></tr>
          <tr><td>ж<b>и́</b>ти</td><td>ж<b>и</b>ву́</td></tr>
          <tr><td>с<b>е́</b>ла</td><td>с<b>е</b>ло́</td></tr>
        </tbody>
      </table>
      <p><b><Say text="Се́ла" /></b> means <i>villages</i>; <b><Say text="село́" /></b> means <i>village</i>.</p>
      <p>
        Stressed <b>е</b> and <b>и</b> sound distinct. Without stress, <b>е</b> can sound closer to <b>и</b>, and <b>и</b>{' '}
        closer to <b>е</b>. The spelling stays the same.
      </p>
      <p>Listen to how close the first vowels can sound here.</p>
      <Reader lines={['Мене́. Мине́.', 'Мене́. Мине́.', 'Мене́ зва́ти Марі́я.', 'Це мине́.']} />
      <p><b><Say text="Це мине́." /></b> — This will pass.</p>
      <p>The whole sentence helps you understand which word you heard. You don’t need to learn <b><Say text="мине́" /></b> for your card.</p>
      <h3><Say text="Де на́голос?" /></h3>
      <p><b><Say text="На́голос" /></b> — stress.</p>
      <p>
        <b><Cue action="listen" /></b>{' '}
        <b><Say text="Ви́беріть." /></b>{' '}
        Select the stressed vowel. Then listen again to the first vowel in 2 and 3. Does it sound as distinct as the
        stressed one?
      </p>
      <Stress />
      <h3><Say text="Слу́хайте. Повто́рюйте." /></h3>
      <p>Keep the stress where you hear it. Don’t exaggerate the unstressed vowel. Notice how the final <b>е</b> sounds in <b><Say text="мо́ре" /></b>.</p>
      <Reader
        lines={[
          'Жи́ти. Живу́. Я живу́ в Ки́єві.',
          'Писа́ти. Що писа́ти?',
          'Вели́кий. Це вели́кий магази́н.',
          'Мене́ зва́ти Оле́на. А як тебе́ зва́ти?',
          'Мо́ре. Це мо́ре. Чо́рне мо́ре.',
        ]}
        pause
      />
      <details>
        <summary>Ще? — Want another listen?</summary>
        <Play clip={clip('Ще?')} styleName="listen" label="Play Ще?" />
        <p>Compare the first vowels in these pairs. The bold vowels are unstressed.</p>
        <div className="reader">
          {['album-600', 'album-515', 'album-604', 'album-606', 'album-608'].map((id, i) => (
            <Turn key={id} exchange={exchange(id)} pause>
              <span lang="uk">
                {
                  [
                    <>
                      С<b>е</b>ло́. Се́ла.
                    </>,
                    <>
                      Жи́ти. Ж<b>и</b>ву́.
                    </>,
                    <>
                      Ви́хід. П<b>и</b>са́ти.
                    </>,
                    <>
                      М<b>е</b>не́. Ре́чення.
                    </>,
                    <>
                      В<b>е</b>ли́кий. <Say text="День." />
                    </>,
                  ][i]
                }
              </span>
            </Turn>
          ))}
        </div>
      </details>
    </section>
  );
}

function Names() {
  return (
    <section id="names">
      <h2>6. <Say text="Письмо́ від руки́: Марі́я і Ки́їв" /></h2>
      <p>Now take your pen. Start with the names on Марі́я’s card, then write your own.</p>
      <p>Use the full height of the line for capitals. Keep the bodies of most lowercase letters between the middle guideand the baseline.</p>
      <div className="cards">
        <div>
          <h3><Say text="Марі́я" /></h3>
          <p><b>Ма → Марі́я</b></p>
          <ol>
            <li>Finish <b>М</b> at the baseline, curving right.</li>
            <li>Rise to the top of the lowercase <b>а</b>. Trace its oval, close it, come down the right side and curve into <b>р</b>.</li>
            <li>Take <b>р</b> below the baseline. Come back up along the stem, finish the curved part and join <b>і</b>.</li>
            <li>Continue into <b>я</b>. Finish the word, then dot <b>і</b>.</li>
          </ol>
          <p><b><Cue action="write" /></b></p>
          <Practice pairs={['Ма', 'ар', 'рі', 'ія']} words={['Марі́я']} />
          <Reader lines={['Марі́я. Мене́ зва́ти Марі́я.']} />
        </div>
        <div>
          <h3><Say text="Ки́їв" /></h3>
          <p><b>Ки → Ки́їв</b></p>
          <ol>
            <li>Curve the lower arm of <b>К</b> into the first upstroke of <b>и</b>.</li>
            <li>Make both downstrokes of <b>и</b>, rounding each turn at the baseline.</li>
            <li>Continue into <b>ї</b> with one downstroke. Rise into the upper loop of <b>в</b>.</li>
            <li>Finish the lower part of <b>в</b>. Add the two dots above <b>ї</b>.</li>
          </ol>
          <table className="stems">
            <tbody>
              <tr>
                {['и', 'і', 'ї'].map((letter) => (
                  <th key={letter}>
                    {letter}
                    <Joined text={letter} quiz />
                  </th>
                ))}
              </tr>
              <tr><td>two downstrokes</td><td>one downstroke, one dot</td><td>one downstroke, two dots</td></tr>
            </tbody>
          </table>
          <p><b><Cue action="write" /></b></p>
          <Practice pairs={['Ки', 'иї', 'їв']} words={['Ки́їв']} />
          <Reader lines={['Ки́їв. Моє́ мі́сто — Ки́їв.']} />
        </div>
      </div>
      <h3><Say text="Оле́на і Оде́са" /></h3>
      <p><b>Ол → Оле́на</b></p>
      <p><b>Од → Оде́са</b></p>
      <p>The same capital <b>О</b> leads into two different joins.</p>
      <ul>
        <li><b>Ол</b> — come down to the small turn at the foot of <b>л</b>, then rise.</li>
        <li><b>Од</b> — move into the oval of <b>д</b>, then take its loop below the baseline.</li>
      </ul>
      <p><b><Cue action="write" /></b></p>
      <Practice pairs={['Ол', 'Од', 'Ол', 'Од']} words={['Оле́на', 'Оде́са']} />
      <Reader lines={['Оле́на. Оде́са.', 'Оде́са. Оле́на.']} />
      <h3><Say text="Чита́йте. Ви́беріть." /></h3>
      <p>Match the handwriting to the printed words.</p>
      <ReadJoins />
      <h3><Say text="Моє́ ім’я́ і моє́ мі́сто" /></h3>
      <p>Use the city name from your map. For your first name, look for a Ukrainian-language entry about someone who sharesyour name and pronunciation.</p>
      <table>
        <tbody>
          <tr><th></th><th><Say text="Ім’я́" /></th><th></th><th><Say text="Мі́сто" /></th></tr>
          <tr><td>Emma</td><td><Say text="Е́мма" /></td><td>London</td><td><Say text="Ло́ндон" /></td></tr>
          <tr><td>Jack</td><td><Say text="Джек" /></td><td>Toronto</td><td><Say text="Торо́нто" /></td></tr>
        </tbody>
      </table>
      <p>Use the spelling that matches how <b>you</b> say your name. Don’t automatically replace each English letter with aUkrainian one.</p>
      <Reader lines={['Е́мма. Джек. Ло́ндон. Торо́нто.']} />
      <p><b>Ем　мм　Ло　он</b></p>
      <div className="row">
        <Joined text="Е́мма" />
        <Joined text="Ло́ндон" />
      </div>
      <Trace lines={['Ем', 'мм', 'Ло', 'он']} />
      <ol>
        <li>Write your name and city in Ukrainian block letters.</li>
        <li>Practise the first two letters of each in joined handwriting.</li>
        <li>Join the remaining letters. Practise any difficult pair separately.</li>
        <li>Cover your model.</li>
      </ol>
      <p><b><Say text="Пиші́ть з па́м’яті." /></b> — Write from memory.</p>
      <div className="copy-line">
        Ім’я́: <WriteHere />
      </div>
      <div className="copy-line">
        Мі́сто: <WriteHere />
      </div>
      <p>Everyday handwriting needs no stress marks.</p>
      <Attempt>
        <p>Ім’я́: Е́мма</p> <p>Мі́сто: Ло́ндон</p> <p>Or:</p> <p>Ім’я́: Джек</p> <p>Мі́сто: Торо́нто</p>
        <p><b><Say text="Переві́рте." /></b> — Check.</p>
        <p>Compare your words with the original spellings. Check capitals, joins and dots. Can you read both words back?</p>
      </Attempt>
      <p>Keep this sheet to check your spelling after writing your card in part 9.</p>
    </section>
  );
}

function Reference() {
  return (
    <details className="reference">
      <summary>Ще? Перено́с</summary>
      <Say text="Ще? Перено́с" />
      <p><b>A reference for your own writing.</b> Open this when you meet one of these letter combinations. You don’t needto memorise the example words.</p>
      <Reader lines={['Ча́йка. Мале́нький. Лук’я́н.', 'Ґу́дзик. Ходжу́.', 'Райо́н. Сього́дні.']} pause />
      <table>
        <tbody>
          <tr><th>Keep together</th><th><Say text="Сло́во" /></th><th><Say text="Перено́с" /></th></tr>
          <tr><td>й with the preceding letter, except in йо</td><td><Say text="ча́йка" /> — gull</td><td>ча́й-ка</td></tr>
          <tr><td>ь with the preceding letter</td><td><Say text="мале́нький" /></td><td>ма-ле́нький / мале́нь-кий</td></tr>
          <tr><td>’ with the preceding letter</td><td><Say text="Лук’я́н" /> — a name</td><td>Лук’-я́н</td></tr>
          <tr><td>дз representing one sound</td><td><Say text="ґу́дзик" /> — button</td><td>ґу́-дзик</td></tr>
          <tr><td>дж representing one sound</td><td><Say text="ходжу́" /> — I walk</td><td>хо-джу́</td></tr>
          <tr><td>йо</td><td><Say text="райо́н" /> — district</td><td>ра-йо́н</td></tr>
          <tr><td>ьо</td><td><Say text="сього́дні" /> — today</td><td>сього́-дні</td></tr>
        </tbody>
      </table>
      <p>Treat <b>йо</b> and <b>ьо</b> as pairs. In <b><Say text="райо́н" /></b>, for example, <b>й</b> goes with <b>о</b>, not with <b>а</b>.</p>
      <p>These words also have more than one possible break.</p>
      <table>
        <tbody>
          <tr><th><Say text="Сло́во" /></th><th><Say text="Перено́с" /></th></tr>
          <tr><td><Say text="мі́сто" /></td><td>мі́-сто / мі́с-то</td></tr>
          <tr><td><Say text="Дніпро́" /></td><td>Дні-про́ / Дніп-ро́</td></tr>
          <tr><td><Say text="ре́чення" /></td><td>ре́чен-ня / ре́че-ння</td></tr>
        </tbody>
      </table>
      <p><b><Say text="Дніпро́" /></b> is the name of a Ukrainian city and a river.</p>
      <p>In <b><Say text="ре́чення" /></b>, you can separate the two <b>н</b> or take both to the next line.</p>
      <Reader lines={['Мі́сто. Дніпро́. Ре́чення.']} />
    </details>
  );
}

function Hyphens() {
  const starts = ['Мене́ зва́ти Ро-', 'Це мо́-', 'Ки́їв — сто-', 'Це мале́нь-'];
  const ends = ['ма́н.', 'ре.', 'ли́ця.', 'кий кіт.'];
  return (
    <section id="hyphens">
      <h2>7. <Say text="Перено́с: коли́ сло́во не вміща́ється" /></h2>
      <p><b><Say text="Коли́ сло́во не вміща́ється" /></b> — when a word won’t fit.</p>
      <div className="prints two-widths">
        <div>
          <Photo name="mariia" />
          <Caption text="Мене́ зва́ти Марі́я." />
        </div>
        <div>
          <Photo name="mariia" />
          <Caption text="Мене́ зва́ти Ма-" />
          <Caption text="рі́я." />
        </div>
      </div>
      <table>
        <tbody>
          <tr><td><Say text="Мене́ зва́ти Марі́я." /></td><td>Мене́ зва́ти Ма-<br />рі́я.</td></tr>
        </tbody>
      </table>
      <Reader lines={['Мене́ зва́ти Марі́я.']} />
      <p><b><Say text="Перено́с" /></b> means carrying part of a word onto the next line. Read the word without a pause.</p>
      <p><b>If you’re unsure, move the whole word to the next line.</b> That’s always an option, especially with a name.</p>
      <h3><Say text="Склад і перено́с" /></h3>
      <p><b><Say text="Склад" /></b> — syllable. Start by counting vowels. Each syllable has one vowel sound.</p>
      <Reader lines={['Кіт.', 'Мо́ре.', 'Столи́ця.', 'Марі́я.']} />
      <table>
        <tbody>
          <tr><th><Say text="Сло́во" /></th><th>Syllables</th><th><Say text="Перено́с" /></th></tr>
          <tr><td><Say text="кіт" /></td><td>1</td><td>—</td></tr>
          <tr><td><Say text="мо́ре" /></td><td>2</td><td>мо́-ре</td></tr>
          <tr><td><Say text="столи́ця" /></td><td>3</td><td>сто-ли́ця / столи́-ця</td></tr>
          <tr><td><Say text="Марі́я" /></td><td>3</td><td>Ма-рі́я</td></tr>
        </tbody>
      </table>
      <p>The short hyphen <b>-</b> goes at the end of the first line only. Here it marks a possible break.</p>
      <p><b>One syllable?</b> Keep the word together: <b>кіт, друг, вхід, мій, текст</b>.</p>
      <p><b>Never leave a single letter alone</b> on either line.</p>
      <table>
        <tbody>
          <tr><th><Say text="Сло́во" /></th><th><Say text="Перено́с" /></th></tr>
          <tr><td><Say text="Оле́на" /></td><td>Оле́-на</td></tr>
          <tr><td><Say text="Оде́са" /></td><td>Оде́-са</td></tr>
          <tr><td><Say text="Марі́я" /></td><td>Ма-рі́я</td></tr>
          <tr><td><Say text="моє́" /></td><td>—</td></tr>
          <tr><td><Say text="ім’я́" /></td><td>—</td></tr>
        </tbody>
      </table>
      <p>Even a word with two syllables may have no possible break.</p>
      <h3><Say text="Пиші́ть: моє́ мі́сто" /></h3>
      <div className="row">
        <div>
          <Caption text="Моє́ мі́сто — Оде́-" />
          <Caption text="са." />
        </div>
        <div>
          Моє́ мі́сто — Оде́-
          <br />
          са.
        </div>
      </div>
      <Trace lines={['Моє́ мі́сто — Оде́-', 'са.']} />
      <Sheet lines={2} />
      <Reader lines={['Моє́ мі́сто — Оде́са.']} />
      <p>Notice the difference: <b>—</b> separates parts of the sentence; <b>-</b> splits a word across lines.</p>
      <h3><Say text="Перено́с: так чи ні?" /></h3>
      <p><b><Say text="Ви́беріть." /></b> Which words can be split across two lines?</p>
      <Breaks />
      <p>Sometimes more than one break is correct.</p>
      <h3><Say text="Пиші́ть: два рядки́" /></h3>
      <p><b><Say text="Два рядки́" /></b> — two lines.</p>
      <p>Write each caption on two short lines. Split the bold word where it fits. Keep <b>ь</b> with the letter before it.</p>
      <Reader lines={['Мене́ зва́ти Рома́н.', 'Це мо́ре.', 'Ки́їв — столи́ця.', 'Це мале́нький кіт.']} pause />
      <ol className="cards">
        {starts.map((start, i) => (
          <li key={start}>
            {
              [
                <>
                  Мене́ зва́ти <b>Рома́н</b>.
                </>,
                <>
                  Це <b>мо́ре</b>.
                </>,
                <>
                  Ки́їв — <b>столи́ця</b>.
                </>,
                <>
                  Це <b>мале́нький</b> кіт.
                </>,
              ][i]
            }
            <Sheet lines={2} fit={start} />
          </li>
        ))}
      </ol>
      <Attempt>
        <ol className="cards">
          {starts.map((text, i) => (
            <li key={text}>
              {text}
              <br />
              {ends[i]}
              <Caption text={text} />
              <Caption text={ends[i]} />
            </li>
          ))}
        </ol>
        <p>You can also write <b>Ки́їв — столи́- / ця.</b> or <b>Це ма- / ле́нький кіт.</b> if both lines fit.</p>
        <p>Check: no single letter stands alone, and the short hyphen appears only on the first line.</p>
      </Attempt>
      <Reference />
    </section>
  );
}

function Exhibition({ files }: { files: AudioFiles }) {
  return (
    <section id="exhibition">
      <h2>8. <Say text="Фо́то і текст" /></h2>
      <h3><Say text="Де вхід? Де ви́хід?" /></h3>
      <p><b><Cue action="read" /></b> <b><Say text="Ви́беріть." /></b> Match each photo to the correct caption.</p>
      <Signs />
      <h3><Say text="Чита́йте: мій друг і моє́ мі́сто" /></h3>
      <p>The exhibition cards are ready. Read the handwriting first, without the recording.</p>
      <div className="cards">
        <div className="card">
          <b>1</b>
          <div className="strip">
            <Photo name="friend" />
            <Photo name="school" />
            <Photo name="tiny" />
          </div>
          <Caption text="Мене́ зва́ти Марі́я." />
          <Caption text="Моє́ мі́сто — Ки́їв." />
          <Caption text="Ки́їв — столи́ця." />
          <Caption text="Це мій друг Андрі́й." />
          <Caption text="А це шко́ла." />
          <Caption text="Там вели́кий магази́н." />
        </div>
        <div className="card">
          <b>2</b>
          <div className="strip">
            <Photo name="coast" />
            <Photo name="restaurant" />
          </div>
          <Caption text="Я Рома́н." />
          <Caption text="Моє́ мі́сто — Оде́са." />
          <Caption text="Це Чо́рне мо́ре." />
          <Caption text="А це мале́нький рестора́н." />
          <Caption text="Ду́же га́рний рестора́н!" />
        </div>
      </div>
      <p><b><Say text="Ви́беріть." /></b> Which card does each caption belong to?</p>
      <MatchCards files={files} />
      <h3><Say text="Що це? Ви́беріть." /></h3>
      <p>Match the labels to the photos.</p>
      <p><b>Магази́н • алфа́віт • шко́ла • журна́л</b></p>
      <MatchPhotos />
      <h3><Say text="Що це? Пиші́ть з па́м’яті." /></h3>
      <p>Write a sentence for each photo.</p>
      <ol className="responses">
        <li><Photo name="capital" /><div>Name Ukraine’s capital and say it’s the capital.<WriteHere /></div></li>
        <li><Photo name="coast" /><div>Name what you see.<WriteHere /></div></li>
        <li><Photo name="town" /><div>Describe the town.<WriteHere /></div></li>
      </ol>
      <Attempt>
        <ol>
          <li><Say text="Ки́їв — столи́ця." /></li>
          <li><Say text="Це мо́ре." /> / <Say text="Це Чо́рне мо́ре." /></li>
          <li><Say text="Це мале́ньке мі́сто." /> / <Say text="Це га́рне мі́сто." /></li>
        </ol>
        <Caption text="Ки́їв — столи́ця." />
        <Caption text="Це мо́ре." />
        <Caption text="Це Чо́рне мо́ре." />
        <Caption text="Це мале́ньке мі́сто." />
        <Caption text="Це га́рне мі́сто." />
        <Reader lines={['Ки́їв — столи́ця.', 'Це мо́ре. Це Чо́рне мо́ре.', 'Це мале́ньке мі́сто. Це га́рне мі́сто.']} />
        <p>
          <b><Say text="Переві́рте." /></b>{' '}
          Check the spelling of{' '}
          <b><Say text="столи́ця" /></b>{' '}
          and{' '}
          <b><Say text="мо́ре" /></b>
          . Did you start{' '}
          <b><Say text="Ки́їв" /></b>{' '}
          with a capital? Did you use <b>-е</b> with{' '}
          <b><Say text="мі́сто" /></b>
          ?
        </p>
      </Attempt>
    </section>
  );
}

function YourTurn({ files }: { files: AudioFiles }) {
  return (
    <section id="card">
      <h2>9. <Say text="Я і моє́ мі́сто" /></h2>
      <h3><Say text="Запита́йте. Відповіда́йте." /></h3>
      <p><b><Say text="Запита́йте." /></b> — Ask.</p>
      <p>Now you’re joining the photography club yourself. You and Рома́н are meeting for the first time. Use <b><Say text="ти" /></b>.</p>
      <div className="beside">
        <figure>
          <Club scene="join" />
        </figure>
        <div>
          <p>Speak during each pause.</p>
          <ol>
            <li>Return the greeting and ask his name.</li>
            <li>Answer his question with your name.</li>
            <li>Point to the blank card and ask what to write.</li>
            <li>Thank him.</li>
          </ol>
        </div>
      </div>
      <JoinClub files={files}>
        <ol>
          <li><Say text="Приві́т! Як тебе́ зва́ти?" /></li>
          <li><Say text="Мене́ зва́ти Е́мма." /> / <Say text="Я Джек." /></li>
          <li><Say text="Що писа́ти?" /> / <Say text="Що тут писа́ти?" /></li>
          <li><Say text="Дя́кую!" /> / <Say text="Ду́же дя́кую!" /></li>
        </ol>
        <p><b><Say text="Що тут писа́ти?" /></b> — What should I write here?</p>
        <Reader
          lines={[
            'Приві́т! Як тебе́ зва́ти?',
            'Мене́ зва́ти Е́мма. Я Джек.',
            'Що писа́ти? Що тут писа́ти?',
            'Дя́кую! Ду́же дя́кую!',
          ]}
        />{' '}
        <p><b><Say text="Переві́рте." /></b> Did you ask both questions yourself? Did you say your own name?</p>
      </JoinClub>
      <h3><Say text="Пиші́ть з па́м’яті." /></h3>
      <p>Make your exhibition card without looking back.</p>
      <ul>
        <li>Introduce yourself.</li>
        <li>Name your city.</li>
        <li>Describe your city or something in your photo.</li>
      </ul>
      <p>Use joined handwriting. If a word won’t fit, break it correctly or move it to the next line.</p>
      <div className="blank-card">
        <div className="mount" aria-label="Your photo" />
        <Sheet lines={3} />
        <Sheet lines={3} />
      </div>
      <Reference />
      <Attempt>
        <div className="cards">
          <div>
            1 <Caption text="Мене́ зва́ти Е́мма." />
            <Caption text="Моє́ мі́сто — Ло́ндон." />
            <Caption text="Це ду́же га́рне мі́сто." />
          </div>
          <div>
            2 <Caption text="Я Джек." />
            <Caption text="Моє́ мі́сто — Торо́нто." />
            <Caption text="Торо́нто — вели́ке мі́сто." />
          </div>
          <div>
            3 <Caption text="Мене́ зва́ти Марі́я." />
            <Caption text="Моє́ мі́сто — Ки́їв." />
            <Caption text="Ки́їв — столи́ця." />
          </div>
          <div>
            4 <Caption text="Мене́ зва́ти Рома́н." />
            <Caption text="Моє́ мі́сто — Оде́са." />
            <Caption text="Це Чо́рне мо́ре." />
          </div>
        </div>
        <p>If your photo shows a particular place or a favourite animal, you can caption that instead:</p>
        <ul>
          <li><Say text="Це вели́кий магази́н." /></li>
          <li><Say text="Це мій кіт." /></li>
          <li><Say text="Це ду́же га́рний парк!" /></li>
        </ul>
        {['album-1181', 'album-1183', 'club-cities-1', 'album-1187', 'album-1189'].map((id) => (
          <Turn key={id} exchange={exchange(id)} help="repeat" />
        ))}
        <p><b><Say text="Переві́рте." /></b></p>
        <ul>
          <li><b>Ім’я́ і мі́сто:</b> both names begin with capitals.</li>
          <li><b>Мій / моє́:</b> you wrote <b><Say text="моє́ мі́сто" /></b>.</li>
          <li><b>Вели́ке, мале́ньке, га́рне:</b> if you described your city, the ending matches <b><Say text="мі́сто" /></b>.</li>
          <li><b><Say text="Письмо́ від руки́:" /></b> the joins are clear and different words have spaces between them.</li>
          <li><b>Перено́с:</b> no single letter is stranded on a line.</li>
          <li><b>Текст:</b> you can read your own card without the model.</li>
        </ul>
      </Attempt>
      <p><b><Cue action="read" /></b> Now hold up your photo and read your own card aloud.</p>
      <h3><Say text="Добра́ніч!" /></h3>
      <div className="beside">
        <figure>
          <Club scene="night" />
        </figure>
        <Talk scene="night" />
      </div>
    </section>
  );
}

const parts = {
  club: 'Photography club',
  mine: 'My city',
  size: 'Big and small',
  capitals: 'Capital letters',
  stress: 'Word stress',
  names: 'Handwriting',
  hyphens: 'Two lines',
  exhibition: 'Exhibition cards',
  card: 'Your turn',
  words: 'My words',
};

export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return (
    <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning album">
      <Speech files={files} sources={sources} words={vocabulary}>
        <main data-a1-lesson="8">
          <Progress lesson={8} parts={parts} night={night} toggle={() => setNight(!night)} />
          <article>
            <Welcome />
            <MyCity />
            <Describe />
            <Capitals />
            <Vowels />
            <Names />
            <Hyphens />
            <Exhibition files={files} />
            <YourTurn files={files} />
            <WordList />
            <Credits />
          </article>
        </main>
      </Speech>
    </div>
  );
}
