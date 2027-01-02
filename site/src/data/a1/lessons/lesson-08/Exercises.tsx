import { useState, type ReactNode } from 'react';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Turn, type AudioFiles } from '../../../../trail-post/lesson/Speech';
import { Joined } from '../../../../trail-post/lesson/LetterPractice';
import { clip, Cue, exchange, mic, people, Reader, Repeat, Say } from './sounds';
import { Compare, Photo, type PhotoName } from './Photos';

export function Labels() {
  const names = ['Оде́са', 'Андрі́й', 'Марі́я', 'Ки́їв', 'Оле́на', 'Рома́н'];
  return <SetWithKey count={names.length} model={<>
    <p>Ім’я́: 2 — Андрі́й, 3 — Марі́я, 5 — Оле́на, 6 — Рома́н.</p>
    <p>Мі́сто: 1 — Оде́са, 4 — Ки́їв.</p>
    <Reader lines={names.map(name => name + '.')} />
  </>}>
    <div className="cards">{names.map((name, i) => <Question key={name} number={i + 1}
      handwritten={<Joined quiz text={name} />} options={['Ім’я́', 'Мі́сто']} answer={[1, 0, 0, 1, 0, 0][i]} />)}</div>
  </SetWithKey>;
}

export function MissingWord() {
  const prompts = ['Це … кіт.', 'Це … мі́сто.', 'Це … фо́то.', 'Де … телефо́н?', 'Це … друг.', 'Це … ім’я́.'];
  const options = ['мій', 'моє́'];
  const answers = [0, 1, 1, 0, 0, 1];
  const lines = prompts.map((prompt, i) => prompt.replace('…', options[answers[i]]));
  return <SetWithKey count={6} model={<><Repeat /><Reader lines={lines} pause /></>}>
    <div className="columns"><Say text="Ре́пліка" /><span>1</span><span>2</span></div>
    <div className="cards compact">{prompts.map((prompt, i) => <Question key={prompt} number={i + 1}
      prompt={prompt} options={options} answer={answers[i]} />)}</div>
  </SetWithKey>;
}

export function Sizes() {
  const pairs = [
    ['Це вели́кий рестора́н.', 'Це мале́нький рестора́н.'],
    ['Це вели́кий кіт.', 'Це мале́нький кіт.'],
    ['Це мале́нький магази́н.', 'Це вели́кий магази́н.'],
    ['Це мале́нький парк.', 'Це вели́кий парк.'],
  ];
  const answers = [1, 0, 1, 0];
  const photos = ['restaurant', 'cat', 'shop', 'park'] as const;
  return <SetWithKey count={4} model={<Reader lines={pairs.map((pair, i) => pair[answers[i]])} pause />}>
    <div className="cards paired">{pairs.map((pair, i) => <div key={i}>
      <Compare name={photos[i]} point={i === 0 || i === 3 ? 'small' : 'big'} />
      <Question number={i + 1} options={pair} answer={answers[i]} />
    </div>)}</div>
  </SetWithKey>;
}

export function Respond({ prompts, photos, gaps }: { prompts: string[]; photos: PhotoName[]; gaps?: string[] }) {
  return <ol className="responses">{prompts.map((id, i) => <li key={id}>
    <Photo name={photos[i]} />
    <Turn exchange={exchange(id)} help="repeat" reply={<>{mic} {gaps?.[i]} …</>} />
  </li>)}</ol>;
}

export function Stress() {
  const words = ['Столи́ця.', 'Писа́ти.', 'Вели́кий.', 'Мале́нький.', 'Мо́ре.', 'Мі́сто.'];
  return <SetWithKey count={6} model={<p>In <b>п<mark>и</mark>са́ти</b> and <b>в<mark>е</mark>ли́кий</b>, the first vowels are unstressed. Listen for their less distinct sound.</p>}>
    <div className="cards compact">{words.map((uk, i) => {
      const vowels = uk.toLowerCase().match(/[аеєиіїоуюя]\u0301?/gu)!;
      const answer = vowels.findIndex(vowel => vowel.includes('\u0301'));
      const options = vowels.map(vowel => vowel[0]);
      const text = uk.toLowerCase().slice(0, -1);
      return <Question key={uk} number={i + 1} prompt={text.replace('\u0301', '')}
        heard={{ speaker: people.Narrator, line: clip(uk) }} options={options} answer={answer}
        explanation={text + ' — ' + (i === 2 ? 'the first и, the second vowel.' : options[answer] + '.')} />;
    })}</div>
  </SetWithKey>;
}

export function ReadJoins() {
  const pairs = [['Оле́на', 'Оде́са'], ['Ма́рта', 'Марі́я'], ['Ки́їв', 'кіт'], ['Оде́са', 'Оле́на']];
  const answers = [1, 1, 0, 1];
  const lines = pairs.map((pair, i) => pair[answers[i]]);
  return <SetWithKey count={4} model={<Reader lines={lines.map(word => word + '.')} />}>
    <div className="cards">{pairs.map((pair, i) => <Question key={i} number={i + 1}
      handwritten={<Joined quiz text={lines[i]} />} options={pair} answer={answers[i]} />)}</div>
  </SetWithKey>;
}

export function Breaks() {
  const prompts = ['шко́ла', 'моє́', 'мі́сто', 'ім’я́', 'Рома́н'];
  const solutions = ['Так — шко́-ла.', 'Ні — моє́.', 'Так — мі́-сто / мі́с-то.', 'Ні — ім’я́.', 'Так — Ро-ма́н.'];
  return <div className="cards compact">{prompts.map((prompt, i) => <Question key={prompt} number={i + 1}
    prompt={prompt} options={['Так', 'Ні']} answer={[0, 1, 0, 1, 0][i]} explanation={solutions[i]} />)}</div>;
}

export function Signs() {
  const pairs = [
    ['Тут вхід. Відчи́нено.', 'Тут ви́хід. Відчи́нено.'],
    ['Тут ви́хід. Зачи́нено.', 'Тут вхід. Зачи́нено.'],
    ['Туале́т там.', 'Магази́н там.'],
  ];
  const photos = ['in', 'out', 'toilet'] as const;
  return <SetWithKey count={3} model={<Reader lines={pairs.map(pair => pair[0])} />}>
    <div className="cards paired signs">{pairs.map((pair, i) => <div key={i}>
      <Photo name={photos[i]} /><Question number={i + 1} options={pair} answer={0} />
    </div>)}</div>
  </SetWithKey>;
}

function ListenBack({ files }: { files: AudioFiles }) {
  const cards = ['album-1001', 'album-1005'];
  const [played, mark] = useState(new Set<string>());
  return <>
    <p><Cue action="listen" /> <Say text="Переві́рте." /></p>
    <div className="row">{cards.map((id, i) =>
      <Turn key={id} exchange={exchange(id)} hidden listenLabel={`Play card ${i + 1}`}
        onEnd={() => mark(previous => new Set(previous).add(id))} />)}</div>
    {cards.every(id => !files[id] || played.has(id)) &&
      <Attempt label="Show the printed cards">{cards.map(id => <Turn key={id} exchange={exchange(id)} first help="repeat" />)}</Attempt>}
  </>;
}

export function MatchCards({ files }: { files: AudioFiles }) {
  const lines = ['Моє́ мі́сто — Оде́са.', 'Це мій друг Андрі́й.', 'Ки́їв — столи́ця.', 'Це Чо́рне мо́ре.',
    'Там вели́кий магази́н.', 'А це мале́нький рестора́н.'];
  const answers = [1, 0, 0, 1, 0, 1];
  return <SetWithKey count={6} model={<>
    <ol>{answers.map((answer, i) => <li key={i}>{answer ? '2 — Рома́н.' : '1 — Марі́я.'}</li>)}</ol>
    <ListenBack files={files} />
  </>}>
    <div className="columns"><span>Ре́чення</span><span>1</span><span>2</span></div>
    <div className="cards compact">{lines.map((line, i) =>
      <Question key={line} number={i + 1} prompt={line} options={['1', '2']} answer={answers[i]} solution={clip(line)} />)}</div>
  </SetWithKey>;
}

export function MatchPhotos() {
  const subjects = ['magazine', 'school', 'alphabet', 'shop'] as const;
  const labels = ['Магази́н', 'алфа́віт', 'шко́ла', 'журна́л'];
  return <SetWithKey count={4} model={<>
    <ol><li>Журна́л — magazine.</li><li>Шко́ла — school.</li><li>Алфа́віт — alphabet.</li><li>Магази́н — shop.</li></ol>
    <Reader lines={['Журна́л. Шко́ла. Алфа́віт. Магази́н.', 'Журна́л і алфа́віт.']} />
  </>}>
    <div className="cards paired">{subjects.map((name, i) => <div key={name}>
      <Photo name={name} />
      <Question number={i + 1} options={labels} answer={[3, 2, 1, 0][i]} />
    </div>)}</div>
  </SetWithKey>;
}

/** Each pause lasts until the learner has said their reply. */
export function JoinClub({ files, children }: { files: AudioFiles; children: ReactNode }) {
  const prompts = ['album-1088', 'album-1092', 'club-club-3', 'album-1100'];
  const [step, advance] = useState(0);
  const [heard, setHeard] = useState(false);
  const current = prompts[step];
  if (!current) return <>
    <button type="button" onClick={() => advance(0)}>Start again</button>
    <Attempt>{children}</Attempt>
  </>;
  return <div className="dialogue">
    <Turn key={step} exchange={exchange(current)} help="repeat" reply={<>{mic} …</>}
      onPress={() => setHeard(false)} onEnd={() => setHeard(true)} />
    <button className="action" disabled={!!files[current] && !heard} type="button"
      onClick={() => { advance(step + 1); setHeard(false); }}>
      {step === prompts.length - 1 ? 'Finish conversation' : 'Next turn'}
    </button>
  </div>;
}
