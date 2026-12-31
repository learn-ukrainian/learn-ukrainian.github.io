import { Joined, Trace } from '../../../../trail-post/lesson/LetterPractice';
import { layoutHandwriting } from '../../../../components/letterStrokes';
import { BlankPad } from '../../../../components/Handwriting';

export function Caption({ text, capitals = false }: { text: string; capitals?: boolean }) {
  return <div className="caption" style={{ width: layoutHandwriting(text).width * .74 }}>
    <Joined text={text} quiz highlightCapitals={capitals} highlight="-" />
  </div>;
}

export function WriteHere() {
  return <div className="write-here"><BlankPad /></div>;
}

export function Sheet({ lines = 1, fit }: { lines?: number; fit?: string }) {
  const width = fit ? layoutHandwriting(fit).width * .74 : undefined;
  return <div className="sheet" style={{ width }} aria-label="Writing guides">
    {Array.from({ length: lines }, (_, i) => <div key={i} />)}
  </div>;
}

export function Practice({ pairs, words }: { pairs: string[]; words: string[] }) {
  return <div className="pen">
    <div className="row">{pairs.map((text, i) => <Joined key={i} text={text} />)}</div>
    {words.map(text => <div key={text} className="copy-line">
      <Joined text={text} quiz /><Joined text={text} quiz /><Sheet />
    </div>)}
    <Trace lines={[...new Set([...words.map(word => word[0]), ...pairs, ...words])]} />
  </div>;
}
