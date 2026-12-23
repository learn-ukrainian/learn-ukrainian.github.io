import { convertPage } from '../../src/trail-post/history/convert';
import { lessonSchema } from '../../src/trail-post/history/lesson';

/** A small page of the kind that the authors of the lessons deliver. */
export const page = `<!doctype html><html lang="uk"><head><style>
:root{--red:#a00} .geo .dot{fill:var(--red)} .geo .on{fill:#000} @media(max-width:9px){.geo .dot{fill:#fff}}
</style></head><body><header><nav><a href="#s1">Початок</a><a href="#map">План</a></nav></header><main>
<div class="cover"><p class="label">Урок</p><h1>Стіна<br>з написом</h1><p class="period">Київ · 1018</p></div>
<section id="s1"><h2>Напис</h2>
<div class="row" id="p1" data-at="1" data-lab="Стіна"><p>На стіні є <a class="word" href="#w1">на́пис</a> і&nbsp;дата.</p>
<aside class="note" id="n1"><span class="ref">1</span> <a href="https://example.org/?a=1&amp;b=2">Джерело</a> і <b>літопис</b></aside></div>
<figure class="fig"><button type="button" class="photo"><img src="wall.jpg" width="900" height="600" alt="Стіна з літерами"></button><figcaption>Світлина</figcaption></figure>
</section>
<section id="map"><h2>План</h2><div><svg class="geo" viewBox="0 0 9 9"><g class="stop" data-stop="1"><circle class="dot" r="2"/><text>Вівтар</text></g></svg>
<ol class="key"><li data-stop="1"><span class="n">1</span><strong class="nm">Стіна</strong><span class="tx">Тут напис.</span><a class="jump" href="#p1">До розповіді</a></li></ol></div></section>
<section id="dates"><h2>Роки</h2><div class="tl-head"><span>Коли</span><span>Тут</span><span>У світі</span></div>
<ol><li><time>1018</time><div>Є напис.</div><div></div></li><li><time>1019</time><div></div><div>Є дата.</div></li></ol></section>
<section id="words"><h2>Слова</h2><dl><dt id="w1">на́пис</dt><dd>слова на стіні</dd></dl></section>
</main><script>var a='x';</script></body></html>`;

export const lessonFrom = (html: string) =>
  lessonSchema.parse({
    published: false,
    approved: { page: 'draft.html', sha256: '0'.repeat(64) },
    year: 1018,
    era: 'pine',
    ...convertPage(html),
  });
