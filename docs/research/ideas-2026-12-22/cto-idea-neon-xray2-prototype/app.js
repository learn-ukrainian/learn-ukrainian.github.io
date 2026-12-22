(function () {
  'use strict';

  const E = window.XRayEngine;
  const CUSTOM_SETS_KEY = 'learn_ukrainian_custom_sets_v1';

  const state = {
    bundle: null,
    loadMode: 'loading',
    screen: 'xray',
    layers: { stress: true, calques: true, shield: true, cefr: false },
    xrayText: '',
    lastAnalysis: null,
    // Exercise state
    role: 'solo',
    soloLevel: 'A2',
    teacherLevel: 'all',
    teacherFocus: 'all',
    exerciseId: null,
    selectedTargetIdx: null,
    solvedTargets: {}, // targetIdx -> { answer, ok, revealed }
    wrongTaps: new Set(),
    showHint: false,
    // Atlas state
    atlasSlug: 'відчиняти',
    // Practice state
    practiceMode: 'heritage',
    practiceIndex: 0,
    customSet: null,
    practiceAnswerState: null,
  };

  function el(id) {
    return document.getElementById(id);
  }

  function escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  async function loadProjectData() {
    if (window.location.protocol !== 'file:') {
      try {
        const [rules, exercises, forms, atlas] = await Promise.all([
          fetch('./data/xray-rules.v1.json').then((r) => { if (!r.ok) throw new Error('rules'); return r.json(); }),
          fetch('./data/ua-gec-exercises.v1.json').then((r) => { if (!r.ok) throw new Error('exercises'); return r.json(); }),
          fetch('./data/vesum-ulif-forms.v1.json').then((r) => { if (!r.ok) throw new Error('forms'); return r.json(); }),
          fetch('./data/atlas-cards.v1.json').then((r) => { if (!r.ok) throw new Error('atlas'); return r.json(); }),
        ]);
        state.loadMode = 'http-shards';
        return { rules, exercises, forms, atlas };
      } catch (err) {
        // Fall back cleanly if served without data directory
      }
    }
    if (window.__XRAY_OFFLINE_MIRROR__) {
      state.loadMode = 'offline-file';
      return window.__XRAY_OFFLINE_MIRROR__;
    }
    throw new Error('Не вдалося завантажити дані проєкту.');
  }

  function setScreen(screen) {
    state.screen = screen;
    document.querySelectorAll('.screen').forEach((s) => {
      s.classList.toggle('active', s.id === `screen-${screen}`);
    });
    document.querySelectorAll('.nav-tab').forEach((tab) => {
      tab.setAttribute('aria-selected', tab.dataset.screen === screen ? 'true' : 'false');
    });
    if (screen === 'atlas') renderAtlas();
    if (screen === 'practice') renderPractice();
    if (screen === 'exercise') renderExercise();
  }

  function openAtlasWord(slugOrWord) {
    const cards = state.bundle.atlas.cards;
    let slug = slugOrWord;
    if (!cards[slug]) {
      const f = state.bundle.forms.forms[E.normKey(slugOrWord)];
      if (f && f.atlasSlug && cards[f.atlasSlug]) slug = f.atlasSlug;
    }
    if (!cards[slug]) {
      const found = Object.values(cards).find((c) => E.normKey(c.lemma) === E.normKey(slugOrWord));
      if (found) slug = found.slug;
    }
    if (slug && cards[slug]) {
      state.atlasSlug = slug;
    }
    setScreen('atlas');
  }

  // ---------------- SCREEN 1: X-RAY ----------------

  function renderSampleButtons() {
    const host = el('sample-buttons');
    host.innerHTML = '';
    for (const s of state.bundle.exercises.samples) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn-sm';
      btn.dataset.sampleId = s.id;
      btn.textContent = s.badgeUk;
      btn.title = s.titleUk;
      btn.addEventListener('click', () => {
        state.xrayText = s.text;
        el('xray-input').value = s.text;
        renderXray();
      });
      host.appendChild(btn);
    }
  }

  function renderXray() {
    const analysis = E.analyzeText(state.xrayText, state.bundle);
    state.lastAnalysis = analysis;
    el('badge-xray').textContent = String(analysis.findings.length);

    // Render clickable token stage
    const stage = el('xray-stage');
    stage.innerHTML = '';
    for (const tok of analysis.tokens) {
      if (!tok.isWord) {
        stage.appendChild(document.createTextNode(tok.text));
        continue;
      }
      const span = document.createElement('span');
      const classes = ['tok'];
      if (state.layers.calques && tok.finding) {
        classes.push(tok.finding.severity === 'red' ? 'tok-calque-red' : 'tok-calque-yellow');
      } else if (state.layers.shield && tok.shield) {
        classes.push('tok-shield');
      }
      if (state.layers.stress && tok.stressStatus === 'homograph') {
        classes.push('tok-homograph');
      }
      if (state.layers.cefr && tok.cefr) {
        classes.push(`tok-cefr-${tok.cefr}`);
      }
      span.className = classes.join(' ');
      span.tabIndex = 0;
      span.setAttribute('role', 'button');
      span.textContent = state.layers.stress ? tok.stressedDisplay : tok.text;

      const hints = [];
      if (tok.finding) hints.push(`Калька → ${tok.finding.suggestedFix || tok.finding.nativeLemma}`);
      if (tok.shield) hints.push('Щит спадщини: питоме слово');
      if (tok.stressStatus === 'homograph') hints.push(`Омограф: ${tok.stressVariants.join(' / ')}`);
      if (tok.cefr) hints.push(`CEFR ${tok.cefr}`);
      span.title = hints.length ? hints.join(' · ') : 'Натисніть, щоб відкрити картку Атласу';

      const goAtlas = () => {
        if (tok.atlasSlug) openAtlasWord(tok.atlasSlug);
        else if (tok.finding && tok.finding.nativeSlug) openAtlasWord(tok.finding.nativeSlug);
        else openAtlasWord(tok.text);
      };
      span.addEventListener('click', goAtlas);
      span.addEventListener('keydown', (ev) => {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          goAtlas();
        }
      });
      stage.appendChild(span);
    }

    // Stats
    const wordTotal =
      analysis.attestationCounts.atlas_attested +
      analysis.attestationCounts.vesum_form +
      analysis.attestationCounts.unverified;
    el('xray-stats').innerHTML = `
      <div class="stat-box"><span class="stat-val">${analysis.findings.length}</span><span class="stat-lbl">Кальки</span></div>
      <div class="stat-box"><span class="stat-val">${analysis.shieldHits.length}</span><span class="stat-lbl">Щит 1907</span></div>
      <div class="stat-box"><span class="stat-val">${analysis.homographs.length}</span><span class="stat-lbl">Омографи</span></div>
      <div class="stat-box"><span class="stat-val">${analysis.attestationCounts.atlas_attested}/${wordTotal}</span><span class="stat-lbl">В Атласі</span></div>
    `;

    el('btn-fix-all').disabled = !analysis.findings.some((f) => f.canAutoFix);

    // Findings panel
    const fHost = el('xray-findings');
    if (analysis.findings.length === 0) {
      fHost.innerHTML = `<div class="finding-card sev-green"><strong>Кальок за спільними правилами не виявлено.</strong><p class="small muted" style="margin:0.25rem 0 0;">Питомі значення захищено — хибних попереджень немає.</p></div>`;
    } else {
      fHost.innerHTML = '';
      analysis.findings.forEach((f) => {
        const card = document.createElement('div');
        card.className = `finding-card ${f.severity === 'red' ? 'sev-red' : ''}`;
        const headLabel = f.suggestedFix
          ? `«${escapeHtml(f.matchedText)}» → «${escapeHtml(f.suggestedFix)}»`
          : `«${escapeHtml(f.matchedText)}» → варіанти: ${escapeHtml((f.replacements || [f.nativeLemma]).join(', '))}`;
        card.innerHTML = `
          <div class="finding-head">
            <strong>${headLabel}</strong>
            <span class="tag ${f.severity === 'red' ? 'tag-red' : 'tag-yellow'}">${escapeHtml(f.titleUk)}</span>
          </div>
          <p class="small" style="margin:0 0 0.35rem;">${escapeHtml(f.explanationUk)}</p>
          <p class="small muted" style="margin:0 0 0.5rem;">Джерело: <code>${escapeHtml(f.locator)}</code>${f.passageSha256 ? ` · SHA ${escapeHtml(f.passageSha256.slice(0, 10))}` : ''}</p>
        `;
        const row = document.createElement('div');
        row.className = 'pill-row';
        if (f.canAutoFix && f.suggestedFix) {
          const fixBtn = document.createElement('button');
          fixBtn.type = 'button';
          fixBtn.className = 'btn btn-sm btn-primary';
          fixBtn.textContent = `Виправити на «${f.suggestedFix}»`;
          fixBtn.addEventListener('click', () => {
            state.xrayText = E.applyFix(state.xrayText, f);
            el('xray-input').value = state.xrayText;
            renderXray();
          });
          row.appendChild(fixBtn);
        }
        const atlasBtn = document.createElement('button');
        atlasBtn.type = 'button';
        atlasBtn.className = 'btn btn-sm';
        atlasBtn.textContent = `Картка Атласу: ${f.nativeLemma}`;
        atlasBtn.addEventListener('click', () => openAtlasWord(f.nativeSlug || f.nativeLemma));
        row.appendChild(atlasBtn);
        card.appendChild(row);
        fHost.appendChild(card);
      });
    }

    // Shield + homographs panel
    const shHost = el('xray-shield-homographs');
    shHost.innerHTML = '';
    for (const sh of analysis.shieldHits) {
      const d = document.createElement('div');
      d.className = 'finding-card sev-green';
      d.innerHTML = `
        <div class="finding-head">
          <strong>${escapeHtml(sh.word)}</strong>
          <span class="tag tag-green">Щит спадщини</span>
        </div>
        <p class="small" style="margin:0;">${escapeHtml(sh.noteUk)}</p>
      `;
      shHost.appendChild(d);
    }
    for (const hg of analysis.homographs.slice(0, 5)) {
      const d = document.createElement('div');
      d.className = 'finding-card sev-blue';
      d.innerHTML = `
        <div class="finding-head">
          <strong>${escapeHtml(hg.word)} → ${escapeHtml(hg.variants.join(' / '))}</strong>
          <span class="tag tag-blue">Омограф ULIF</span>
        </div>
        <p class="small muted" style="margin:0;">УЛІФ фіксує кілька наголосів — рушій не вгадує без контексту.</p>
      `;
      shHost.appendChild(d);
    }
    if (!shHost.children.length) {
      shHost.innerHTML = '<p class="small muted" style="margin:0;">У цьому тексті немає слів Щита спадщини чи омографів наголосу.</p>';
    }
  }

  function exportXrayToPractice() {
    const analysis = state.lastAnalysis || E.analyzeText(state.xrayText, state.bundle);
    const slugs = [];
    const clozeContexts = [];
    const sentences = state.xrayText.split(/(?<=[.!?…])\s+/);

    for (const f of analysis.findings) {
      if (f.nativeSlug) {
        slugs.push(f.nativeSlug);
        const sent = sentences.find((s) => s.includes(f.matchedText)) || state.xrayText;
        clozeContexts.push({
          lemma: f.nativeLemma,
          slug: f.nativeSlug,
          sentenceWithBlank: sent.replace(f.matchedText, '___'),
          answer: f.suggestedFix,
        });
      }
    }
    for (const tok of analysis.tokens) {
      if (tok.isWord && tok.atlasSlug) {
        slugs.push(tok.atlasSlug);
      }
    }
    state.customSet = E.buildCustomSetPayload(
      {
        title: 'Колода з Мовного рентгена',
        description: `Створено з тексту (${analysis.findings.length} кальок, ${analysis.attestationCounts.atlas_attested} слів в Атласі).`,
        origin: 'xray',
        atlasSlugs: slugs,
        clozeContexts,
      },
      state.bundle,
    );
    state.practiceIndex = 0;
    state.practiceAnswerState = null;
    updatePracticeBadge();
    setScreen('practice');
  }

  // ---------------- SCREEN 2: UA-GEC CLASSIC EXERCISE ----------------

  function currentExercise() {
    const list = state.bundle.exercises.exercises;
    return list.find((x) => x.id === state.exerciseId) || list[0];
  }

  function selectExercise(id) {
    state.exerciseId = id;
    state.selectedTargetIdx = null;
    state.solvedTargets = {};
    state.wrongTaps = new Set();
    state.showHint = false;
    el('ex-feedback').innerHTML = '';
    renderExercise();
  }

  function filteredTeacherExercises() {
    return state.bundle.exercises.exercises.filter((ex) => {
      if (state.teacherLevel !== 'all' && ex.level !== state.teacherLevel) return false;
      if (state.teacherFocus !== 'all' && !ex.focusTags.includes(state.teacherFocus)) return false;
      return true;
    });
  }

  function updateTeacherControls() {
    const sel = el('teacher-test');
    const items = filteredTeacherExercises();
    sel.innerHTML = '';
    for (const ex of items) {
      const opt = document.createElement('option');
      opt.value = ex.id;
      opt.textContent = `[${ex.level}] ${ex.titleUk} (${ex.targets.length} пом.)`;
      sel.appendChild(opt);
    }
    if (items.length > 0 && !items.some((x) => x.id === state.exerciseId)) {
      state.exerciseId = items[0].id;
      state.selectedTargetIdx = null;
      state.solvedTargets = {};
      state.wrongTaps = new Set();
    }
    if (items.length > 0) sel.value = state.exerciseId;

    const ex = currentExercise();
    const base = window.location.href.split('?')[0];
    const params = new URLSearchParams({ screen: 'exercise', test: ex.id });
    if (state.teacherFocus !== 'all') params.set('focus', state.teacherFocus);
    el('teacher-share-url').textContent = `${base}?${params.toString()}`;
  }

  function renderExercise() {
    const ex = currentExercise();
    el('solo-picker').style.display = state.role === 'solo' ? 'block' : 'none';
    el('teacher-picker').style.display = state.role === 'teacher' ? 'block' : 'none';
    el('role-solo').classList.toggle('active', state.role === 'solo');
    el('role-solo').setAttribute('aria-pressed', state.role === 'solo' ? 'true' : 'false');
    el('role-teacher').classList.toggle('active', state.role === 'teacher');
    el('role-teacher').setAttribute('aria-pressed', state.role === 'teacher' ? 'true' : 'false');

    document.querySelectorAll('[data-solo-level]').forEach((b) => {
      b.classList.toggle('active', b.dataset.soloLevel === ex.level);
    });
    if (state.role === 'teacher') updateTeacherControls();

    const solvedCount = Object.keys(state.solvedTargets).length;
    el('ex-header').innerHTML = `
      <div class="pill-row">
        <span class="tag tag-blue">${escapeHtml(ex.level)}</span>
        <strong>${escapeHtml(ex.titleUk)}</strong>
      </div>
      <span class="tag ${solvedCount === ex.targets.length ? 'tag-green' : 'tag-yellow'}">
        Виправлено: ${solvedCount} / ${ex.targets.length}
      </span>
    `;

    // Render interactive passage from exact UA-GEC sourceText
    const stage = el('ex-stage');
    stage.innerHTML = '';
    const tokens = E.tokenizeUkrainian(ex.sourceText);

    let i = 0;
    while (i < tokens.length) {
      const tok = tokens[i];
      // Check if this token starts a solved target span
      const solvedIdx = ex.targets.findIndex(
        (t, idx) => state.solvedTargets[idx] && tok.start >= t.start && tok.end <= t.end,
      );
      if (solvedIdx >= 0) {
        const target = ex.targets[solvedIdx];
        const solved = state.solvedTargets[solvedIdx];
        const wrap = document.createElement('span');
        wrap.className = 'ex-fixed-span';
        wrap.innerHTML = `<s>${escapeHtml(target.errorText)}</s><strong>${escapeHtml(solved.answer)}</strong>`;
        stage.appendChild(wrap);
        while (i < tokens.length && tokens[i].end <= target.end) i += 1;
        continue;
      }

      if (!tok.isWord) {
        stage.appendChild(document.createTextNode(tok.text));
        i += 1;
        continue;
      }

      const targetIdx = ex.targets.findIndex((t) => tok.start >= t.start && tok.end <= t.end);
      const span = document.createElement('span');
      const classes = ['ex-tok'];
      if (targetIdx >= 0 && state.selectedTargetIdx === targetIdx) classes.push('ex-tok-selected');
      if (state.wrongTaps.has(tok.index)) classes.push('ex-tok-wrong-tap');
      span.className = classes.join(' ');
      span.tabIndex = 0;
      span.setAttribute('role', 'button');
      span.textContent = tok.text;

      const onPick = () => {
        if (targetIdx >= 0 && !state.solvedTargets[targetIdx]) {
          state.selectedTargetIdx = targetIdx;
          state.showHint = false;
          el('ex-feedback').innerHTML = '';
          renderExercise();
          const inp = el('ex-typed-input');
          if (inp) inp.focus();
        } else if (targetIdx < 0) {
          state.wrongTaps.add(tok.index);
          const form = state.bundle.forms.forms[tok.key];
          const atlasBtn = form && form.atlasSlug
            ? ` <button type="button" class="btn btn-sm" id="btn-inspect-clean-word">Картка Атласу: ${escapeHtml(tok.text)}</button>`
            : '';
          el('ex-feedback').innerHTML = `
            <div class="feedback-banner feedback-info">
              У слові «${escapeHtml(tok.text)}» в цьому завданні помилки немає.${atlasBtn}
            </div>
          `;
          const b = el('btn-inspect-clean-word');
          if (b && form && form.atlasSlug) b.addEventListener('click', () => openAtlasWord(form.atlasSlug));
          renderExercise();
        }
      };
      span.addEventListener('click', onPick);
      span.addEventListener('keydown', (ev) => {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          onPick();
        }
      });
      stage.appendChild(span);
      i += 1;
    }

    // Fix panel for currently spotted error
    const panel = el('ex-fix-panel');
    if (state.selectedTargetIdx !== null && !state.solvedTargets[state.selectedTargetIdx]) {
      const target = ex.targets[state.selectedTargetIdx];
      panel.style.display = 'block';
      panel.innerHTML = `
        <div class="pill-row" style="justify-content:space-between;">
          <strong>Ви знайшли помилку: «${escapeHtml(target.errorText)}»</strong>
          <span class="tag tag-yellow">${escapeHtml(target.categoryUk)}</span>
        </div>
        <form id="ex-fix-form" class="fix-form">
          <input id="ex-typed-input" class="text-input" type="text" lang="uk" autocomplete="off" spellcheck="false"
            placeholder="Напишіть правильну форму українською…" />
          <button type="submit" class="btn btn-primary">Перевірити</button>
          <button id="btn-ex-hint" type="button" class="btn btn-sm">Підказка</button>
          <button id="btn-ex-reveal" type="button" class="btn btn-sm">Показати відповідь</button>
        </form>
        ${state.showHint ? `<p class="small" style="margin:0.55rem 0 0;"><strong>Правило:</strong> ${escapeHtml(target.explanationUk)}</p>` : ''}
      `;
      el('ex-fix-form').addEventListener('submit', (ev) => {
        ev.preventDefault();
        const val = el('ex-typed-input').value;
        const result = E.gradeExerciseAttempt(ex, state.selectedTargetIdx, val, state.bundle);
        if (result.ok) {
          state.solvedTargets[state.selectedTargetIdx] = {
            answer: result.correctedDisplay,
            ok: true,
            revealed: false,
          };
          state.selectedTargetIdx = null;
          el('ex-feedback').innerHTML = `
            <div class="feedback-banner feedback-ok">
              ${escapeHtml(result.messageUk)}
              <div class="small" style="font-weight:500; margin-top:0.25rem;">${escapeHtml(result.explanationUk)}</div>
            </div>
          `;
          renderExercise();
        } else {
          el('ex-feedback').innerHTML = `
            <div class="feedback-banner feedback-err">
              ${escapeHtml(result.messageUk)}
            </div>
          `;
        }
      });
      el('btn-ex-hint').addEventListener('click', () => {
        state.showHint = true;
        renderExercise();
      });
      el('btn-ex-reveal').addEventListener('click', () => {
        state.solvedTargets[state.selectedTargetIdx] = {
          answer: target.primaryFix,
          ok: false,
          revealed: true,
        };
        state.selectedTargetIdx = null;
        el('ex-feedback').innerHTML = `
          <div class="feedback-banner feedback-info">
            Еталонне виправлення: «${escapeHtml(target.errorText)}» → «${escapeHtml(target.primaryFix)}».
            <div class="small" style="font-weight:500; margin-top:0.25rem;">${escapeHtml(target.explanationUk)}</div>
          </div>
        `;
        renderExercise();
      });
    } else {
      panel.style.display = 'none';
    }

    // Progress list
    const prog = el('ex-progress-list');
    prog.innerHTML = '';
    ex.targets.forEach((t, idx) => {
      const s = state.solvedTargets[idx];
      const box = document.createElement('div');
      box.className = `finding-card ${s ? 'sev-green' : ''}`;
      if (s) {
        box.innerHTML = `
          <div class="finding-head">
            <strong>«${escapeHtml(t.errorText)}» → «${escapeHtml(s.answer)}»</strong>
            <span class="tag ${s.ok ? 'tag-green' : 'tag-yellow'}">${s.ok ? 'Виправлено' : 'Показано'}</span>
          </div>
          <p class="small" style="margin:0 0 0.35rem;">${escapeHtml(t.explanationUk)}</p>
        `;
        const btnRow = document.createElement('div');
        btnRow.className = 'pill-row';
        for (const lem of t.practiceLemmas.slice(0, 2)) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'btn btn-sm';
          b.textContent = `Атлас: ${lem}`;
          b.addEventListener('click', () => openAtlasWord(lem));
          btnRow.appendChild(b);
        }
        box.appendChild(btnRow);
      } else {
        box.innerHTML = `
          <div class="finding-head">
            <strong>Помилка #${idx + 1} — ще не знайдено</strong>
            <span class="tag">${escapeHtml(t.uaGecTypes.join(' + '))}</span>
          </div>
          <p class="small muted" style="margin:0;">Знайдіть помилкове слово в тексті ліворуч і натисніть на нього.</p>
        `;
      }
      prog.appendChild(box);
    });

    // Provenance card
    const p = ex.provenance;
    el('ex-provenance').innerHTML = `
      <p style="margin:0 0 0.35rem;"><strong>Корпус:</strong> ${escapeHtml(p.corpus)}</p>
      <p style="margin:0 0 0.35rem;"><strong>Документ:</strong> <code>${escapeHtml(p.layer)}/${escapeHtml(p.partition)}/${escapeHtml(p.docId)}.${escapeHtml(p.annotatorId)}.ann</code> (абзац ${p.paraIndex + 1})</p>
      <p style="margin:0;"><strong>Підтвердження:</strong> ${p.dualAnnotatorConfirmed ? 'збіг двох редакторів (a1 + a2)' : 'редактор a1'} · SHA <code>${escapeHtml(p.sourceSha256)}</code></p>
    `;
  }

  function exportExerciseToPractice() {
    const ex = currentExercise();
    const slugs = [];
    const clozeContexts = [];
    for (const t of ex.targets) {
      for (const lem of t.practiceLemmas) {
        const f = state.bundle.forms.forms[E.normKey(lem)];
        const slug = (f && f.atlasSlug) || lem;
        slugs.push(slug);
      }
      const primarySlug = (state.bundle.forms.forms[E.normKey(t.practiceLemmas[0])] || {}).atlasSlug || t.practiceLemmas[0];
      clozeContexts.push({
        lemma: t.practiceLemmas[0],
        slug: primarySlug,
        sentenceWithBlank: ex.sourceText.slice(0, t.start) + '___' + ex.sourceText.slice(t.end),
        answer: t.primaryFix,
      });
    }
    state.customSet = E.buildCustomSetPayload(
      {
        title: `Вправа UA-GEC: ${ex.titleUk}`,
        description: `Слова й правила із завдання ${ex.level} (${ex.provenance.docId}.${ex.provenance.annotatorId}).`,
        origin: 'uagec-exercise',
        atlasSlugs: slugs,
        clozeContexts,
      },
      state.bundle,
    );
    state.practiceIndex = 0;
    state.practiceAnswerState = null;
    updatePracticeBadge();
    setScreen('practice');
  }

  // ---------------- SCREEN 3: WORD ATLAS CARD ----------------

  function renderAtlas() {
    const cards = state.bundle.atlas.cards;
    const query = E.normKey(el('atlas-search').value);
    const allCards = Object.values(cards);
    const featuredSlugs = ['відчиняти', 'ставлення', 'захід', 'правильний', 'розв-язання', 'увімкнути', 'надіятися', 'замок', 'дорога'];

    const matches = query
      ? allCards.filter((c) => E.normKey(c.lemma).includes(query) || E.normKey(c.slug).includes(query)).slice(0, 10)
      : featuredSlugs.map((s) => cards[s]).filter(Boolean);

    const qHost = el('atlas-quick-list');
    qHost.innerHTML = '';
    for (const c of matches) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = `chip ${c.slug === state.atlasSlug ? 'active' : ''}`;
      b.textContent = c.stressedHeads[0] || c.lemma;
      b.addEventListener('click', () => {
        state.atlasSlug = c.slug;
        renderAtlas();
      });
      qHost.appendChild(b);
    }

    const card = cards[state.atlasSlug] || allCards[0];
    if (!card) return;
    const headTitle = card.stressedHeads.length > 0 ? card.stressedHeads.join(' / ') : card.displayHead;

    let usageHtml = '';
    if (card.usageBox) {
      const alts = (card.usageBox.corrections || [])
        .map((w) => `<button type="button" class="btn btn-sm" data-jump-word="${escapeHtml(w)}">${escapeHtml(w)}</button>`)
        .join(' ');
      usageHtml = `
        <div class="finding-card ${card.usageBox.kind === 'lexical' ? 'sev-red' : ''}" style="margin-top:0.75rem;">
          <div class="finding-head">
            <strong>Застереження Атласу (#9603 · ${escapeHtml(card.usageBox.kind)})</strong>
            ${card.usageBox.locator ? `<span class="tag tag-yellow">${escapeHtml(card.usageBox.locator)}</span>` : ''}
          </div>
          ${card.usageBox.sense ? `<p class="small" style="margin:0 0 0.4rem;">Контекст: ${escapeHtml(card.usageBox.sense)}</p>` : ''}
          <div class="pill-row">${alts}</div>
        </div>
      `;
    }

    const shield = state.bundle.rules.heritageShield.find((s) => E.normKey(s.lemma) === E.normKey(card.lemma));
    const shieldHtml = shield
      ? `<div class="finding-card sev-green" style="margin-top:0.75rem;"><strong>Щит спадщини</strong><p class="small" style="margin:0.2rem 0 0;">${escapeHtml(shield.noteUk)}</p></div>`
      : '';

    el('atlas-card-view').innerHTML = `
      <div class="finding-card sev-blue">
        <div class="finding-head">
          <h2 style="margin:0;">${escapeHtml(headTitle)}</h2>
          <div class="pill-row">
            ${card.cefr ? `<span class="tag tag-blue">${escapeHtml(card.cefr)}</span>` : ''}
            ${card.pos ? `<span class="tag">${escapeHtml(card.pos)}</span>` : ''}
          </div>
        </div>
        <p style="margin:0.35rem 0;"><strong>Значення:</strong> ${escapeHtml(card.meaning || 'Словникова картка Атласу')}</p>
        <p class="small muted" style="margin:0;">Джерело значення: ${escapeHtml(card.meaningSource || 'Атлас слів')}</p>
        ${usageHtml}
        ${shieldHtml}
        <div class="atlas-meta-grid">
          <div>
            <div class="small muted" style="font-weight:700;">Форми у VESUM</div>
            <div class="small">${escapeHtml((card.sampleForms || []).join(', ') || '—')}</div>
          </div>
          <div>
            <div class="small muted" style="font-weight:700;">Синоніми / курси</div>
            <div class="small">${escapeHtml([...(card.synonyms || []), ...(card.courses || [])].slice(0, 5).join(', ') || '—')}</div>
          </div>
        </div>
        <div class="pill-row" style="margin-top:0.75rem;">
          <a class="btn btn-sm btn-primary" href="${escapeHtml(card.atlasUrl)}" target="_blank" rel="noopener">Повна картка /lexicon/${escapeHtml(card.slug)}/ →</a>
          <a class="btn btn-sm" href="${escapeHtml(card.practiceUrl)}" target="_blank" rel="noopener">Тренувати це слово →</a>
        </div>
      </div>
    `;

    el('atlas-card-view').querySelectorAll('[data-jump-word]').forEach((b) => {
      b.addEventListener('click', () => openAtlasWord(b.dataset.jumpWord));
    });

    const rel = state.bundle.rules.calqueRules.filter(
      (r) => E.normKey(r.nativeLemma) === E.normKey(card.lemma) || E.normKey(r.headword) === E.normKey(card.lemma),
    );
    el('atlas-related-rules').innerHTML = rel.length
      ? rel
          .map(
            (r) => `
          <div class="finding-card" style="margin-top:0.5rem;">
            <strong>Спільне правило: «${escapeHtml(r.headword)}» → «${escapeHtml(r.nativeLemma)}»</strong>
            <p class="small" style="margin:0.25rem 0 0;">${escapeHtml(r.explanationUk)}</p>
          </div>
        `,
          )
          .join('')
      : '<p class="small muted">Для цього слова діє стандартна картка Атласу (VESUM + ULIF).</p>';
  }

  // ---------------- SCREEN 4: PRACTICE HUB ----------------

  function updatePracticeBadge() {
    if (!state.customSet) return;
    const total =
      (state.customSet.heritage_items || []).length +
      (state.customSet.stress_items || []).length +
      (state.customSet.cloze_items || []).length;
    el('badge-practice').textContent = String(total);
  }

  function renderPractice() {
    if (!state.customSet) {
      exportXrayToPractice();
      return;
    }
    const cs = state.customSet;
    updatePracticeBadge();

    el('practice-attestation').innerHTML = `
      <span class="tag tag-green">Атлас (#6073): ${cs.lemma_keys.length} слів</span>
      <span class="tag tag-purple">Спадщина: ${cs.heritage_items.length}</span>
      <span class="tag tag-blue">Наголос: ${cs.stress_items.length}</span>
      <span class="tag tag-yellow">Контекст: ${cs.cloze_items.length}</span>
    `;
    el('practice-json').textContent = JSON.stringify(cs, null, 2);

    document.querySelectorAll('[data-pmode]').forEach((b) => {
      b.classList.toggle('active', b.dataset.pmode === state.practiceMode);
    });

    const stage = el('practice-stage');
    if (state.practiceMode === 'heritage') {
      const items = cs.heritage_items;
      if (!items.length) {
        stage.innerHTML = '<p class="muted">Для цієї колоди немає вправ на кальки. Спробуйте режим «Наголос» або «Речення з тексту».</p>';
        return;
      }
      const item = items[state.practiceIndex % items.length];
      const opts = [item.answerForm, item.calqueForm];
      if ((state.practiceIndex % 2) === 1) opts.reverse();
      stage.innerHTML = `
        <div class="finding-card sev-blue">
          <div class="small muted" style="margin-bottom:0.35rem;">Завдання ${(state.practiceIndex % items.length) + 1} із ${items.length} · джерело: ${escapeHtml(item.citation)}</div>
          <p style="font-size:1.1rem; font-weight:700; margin:0 0 0.7rem;">${escapeHtml(item.sentenceWithSlot)}</p>
          <div class="pill-row" id="heritage-opts"></div>
          <div id="heritage-fb"></div>
        </div>
      `;
      const optHost = el('heritage-opts');
      for (const opt of opts) {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'btn';
        b.textContent = opt;
        b.addEventListener('click', () => {
          const ok = opt === item.answerForm;
          el('heritage-fb').innerHTML = `
            <div class="feedback-banner ${ok ? 'feedback-ok' : 'feedback-err'}">
              ${ok ? `Правильно: «${escapeHtml(item.answerForm)}».` : `«${escapeHtml(item.calqueForm)}» — калька. Правильно: «${escapeHtml(item.answerForm)}».`}
              <div class="small" style="font-weight:500; margin-top:0.25rem;">${escapeHtml(item.rationaleUk)}</div>
            </div>
            <button type="button" class="btn btn-sm btn-primary" id="btn-p-next" style="margin-top:0.6rem;">Наступне →</button>
          `;
          el('btn-p-next').addEventListener('click', () => {
            state.practiceIndex += 1;
            renderPractice();
          });
        });
        optHost.appendChild(b);
      }
      return;
    }

    if (state.practiceMode === 'stress') {
      const items = cs.stress_items;
      if (!items.length) {
        stage.innerHTML = '<p class="muted">Немає однозначних слів для тренажера наголосу.</p>';
        return;
      }
      const item = items[state.practiceIndex % items.length];
      const vowels = 'аеєиіїоуюяАЕЄИІЇОУЮЯ';
      stage.innerHTML = `
        <div class="finding-card sev-blue">
          <div class="small muted">Натисніть на наголошену голосну (${(state.practiceIndex % items.length) + 1}/${items.length}) · джерело: ULIF</div>
          <div class="stress-word" id="stress-letters"></div>
          <div id="stress-fb"></div>
        </div>
      `;
      const host = el('stress-letters');
      let vIdx = -1;
      for (const ch of item.word) {
        if (vowels.includes(ch)) {
          vIdx += 1;
          const myIdx = vIdx;
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'stress-ch stress-vowel';
          b.textContent = ch;
          b.addEventListener('click', () => {
            const ok = myIdx === item.stressVowelIndex;
            b.classList.add(ok ? 'correct' : 'wrong');
            el('stress-fb').innerHTML = `
              <div class="feedback-banner ${ok ? 'feedback-ok' : 'feedback-err'}">
                ${ok ? 'Правильно!' : 'Спробуйте запам’ятати наголос:'} <strong>${escapeHtml(item.stressed)}</strong>
              </div>
              <button type="button" class="btn btn-sm btn-primary" id="btn-p-next" style="margin-top:0.6rem;">Наступне →</button>
            `;
            el('btn-p-next').addEventListener('click', () => {
              state.practiceIndex += 1;
              renderPractice();
            });
          });
          host.appendChild(b);
        } else {
          const s = document.createElement('span');
          s.className = 'stress-ch stress-consonant';
          s.textContent = ch;
          host.appendChild(s);
        }
      }
      return;
    }

    // Cloze mode
    const items = cs.cloze_items;
    if (!items.length) {
      stage.innerHTML = '<p class="muted">Немає контекстних речень. Перейдіть до «Кальки й відповідники» або «Наголос».</p>';
      return;
    }
    const item = items[state.practiceIndex % items.length];
    stage.innerHTML = `
      <div class="finding-card sev-blue">
        <div class="small muted">Контекстне речення ${(state.practiceIndex % items.length) + 1} із ${items.length}</div>
        <p style="font-size:1.05rem; margin:0.4rem 0 0.7rem;">${escapeHtml(item.sentence)}</p>
        <form id="cloze-form" class="fix-form">
          <input id="cloze-input" class="text-input" type="text" lang="uk" placeholder="Введіть пропущене слово…" />
          <button type="submit" class="btn btn-primary">Перевірити</button>
        </form>
        <div id="cloze-fb"></div>
      </div>
    `;
    el('cloze-form').addEventListener('submit', (ev) => {
      ev.preventDefault();
      const ok = E.normAnswer(el('cloze-input').value) === E.normAnswer(item.answer);
      el('cloze-fb').innerHTML = `
        <div class="feedback-banner ${ok ? 'feedback-ok' : 'feedback-err'}">
          ${ok ? `Правильно: «${escapeHtml(item.answer)}»!` : `Очікувана форма: «${escapeHtml(item.answer)}».`}
        </div>
        <button type="button" class="btn btn-sm btn-primary" id="btn-p-next" style="margin-top:0.6rem;">Наступне →</button>
      `;
      el('btn-p-next').addEventListener('click', () => {
        state.practiceIndex += 1;
        renderPractice();
      });
    });
  }

  // ---------------- BOOT ----------------

  async function init() {
    state.bundle = await loadProjectData();
    const { rules, exercises, forms, atlas } = state.bundle;

    el('badge-exercise').textContent = String(exercises.exercises.length);
    el('data-source-status').textContent =
      (state.loadMode === 'http-shards' ? 'Завантажено через fetch(./data/*.json): ' : 'Автономний режим (file://): ') +
      `${atlas.cardCount} карток Атласу (із ${atlas.atlasTotalArticles}), ${forms.formCount} форм VESUM/ULIF, ${rules.calqueRules.length}+${rules.heritageShield.length} спільних правил, ${exercises.exercises.length} текстів UA-GEC.`;

    // Default state
    state.xrayText = exercises.samples[0].text;
    el('xray-input').value = state.xrayText;
    state.exerciseId = exercises.exercises[0].id;

    renderSampleButtons();
    renderXray();

    // Pre-build initial Practice set so tab 4 is immediately playable
    const initSlugs = state.lastAnalysis.findings.map((f) => f.nativeSlug).filter(Boolean);
    state.customSet = E.buildCustomSetPayload(
      {
        title: 'Колода з Мовного рентгена',
        origin: 'xray',
        atlasSlugs: [...initSlugs, 'надіятися', 'листопад', 'замок'],
        clozeContexts: state.lastAnalysis.findings.slice(0, 3).map((f) => ({
          lemma: f.nativeLemma,
          slug: f.nativeSlug,
          sentenceWithBlank: state.xrayText.replace(f.matchedText, '___'),
          answer: f.suggestedFix,
        })),
      },
      state.bundle,
    );
    updatePracticeBadge();

    // Events
    document.querySelectorAll('.nav-tab').forEach((t) => {
      t.addEventListener('click', () => setScreen(t.dataset.screen));
    });

    el('theme-toggle').addEventListener('click', () => {
      const root = document.documentElement;
      const dark = root.getAttribute('data-theme') === 'dark';
      root.setAttribute('data-theme', dark ? 'light' : 'dark');
      el('theme-toggle').textContent = dark ? 'Темна тема' : 'Світла тема';
    });

    el('xray-input').addEventListener('input', (ev) => {
      state.xrayText = ev.target.value;
      renderXray();
    });

    document.querySelectorAll('[data-layer]').forEach((chip) => {
      chip.addEventListener('click', () => {
        const key = chip.dataset.layer;
        state.layers[key] = !state.layers[key];
        chip.setAttribute('aria-pressed', state.layers[key] ? 'true' : 'false');
        renderXray();
      });
    });

    el('btn-fix-all').addEventListener('click', () => {
      let txt = state.xrayText;
      let guard = 0;
      while (guard < 30) {
        const res = E.analyzeText(txt, state.bundle);
        const fixable = res.findings.find((f) => f.canAutoFix && f.suggestedFix);
        if (!fixable) break;
        txt = E.applyFix(txt, fixable);
        guard += 1;
      }
      state.xrayText = txt;
      el('xray-input').value = txt;
      renderXray();
    });

    el('btn-xray-to-practice').addEventListener('click', exportXrayToPractice);

    // Exercise events
    el('role-solo').addEventListener('click', () => {
      state.role = 'solo';
      renderExercise();
    });
    el('role-teacher').addEventListener('click', () => {
      state.role = 'teacher';
      renderExercise();
    });

    document.querySelectorAll('[data-solo-level]').forEach((b) => {
      b.addEventListener('click', () => {
        state.soloLevel = b.dataset.soloLevel;
        const match = state.bundle.exercises.exercises.find((x) => x.level === state.soloLevel);
        if (match) selectExercise(match.id);
      });
    });

    el('btn-next-level-ex').addEventListener('click', () => {
      const cur = currentExercise();
      const same = state.bundle.exercises.exercises.filter((x) => x.level === cur.level);
      if (same.length > 1) {
        const nextIdx = (same.findIndex((x) => x.id === cur.id) + 1) % same.length;
        selectExercise(same[nextIdx].id);
      }
    });

    el('teacher-level').addEventListener('change', (ev) => {
      state.teacherLevel = ev.target.value;
      updateTeacherControls();
      renderExercise();
    });
    el('teacher-focus').addEventListener('change', (ev) => {
      state.teacherFocus = ev.target.value;
      updateTeacherControls();
      renderExercise();
    });
    el('teacher-test').addEventListener('change', (ev) => {
      selectExercise(ev.target.value);
    });
    el('btn-copy-link').addEventListener('click', () => {
      const url = el('teacher-share-url').textContent;
      if (navigator.clipboard) navigator.clipboard.writeText(url).catch(() => {});
      el('btn-copy-link').textContent = 'Скопійовано ✓';
      setTimeout(() => { el('btn-copy-link').textContent = 'Скопіювати посилання'; }, 1500);
    });
    el('btn-preview-student').addEventListener('click', () => {
      state.role = 'solo';
      renderExercise();
    });
    el('btn-ex-reset').addEventListener('click', () => selectExercise(currentExercise().id));
    el('btn-ex-to-practice').addEventListener('click', exportExerciseToPractice);

    // Atlas search
    el('atlas-search').addEventListener('input', () => renderAtlas());

    // Practice events
    document.querySelectorAll('[data-pmode]').forEach((b) => {
      b.addEventListener('click', () => {
        state.practiceMode = b.dataset.pmode;
        state.practiceIndex = 0;
        renderPractice();
      });
    });
    el('btn-save-ls').addEventListener('click', () => {
      try {
        const existing = JSON.parse(localStorage.getItem(CUSTOM_SETS_KEY) || '[]');
        const arr = Array.isArray(existing) ? existing.filter((x) => x.id !== state.customSet.id) : [];
        arr.push(state.customSet);
        localStorage.setItem(CUSTOM_SETS_KEY, JSON.stringify(arr));
        el('ls-save-status').textContent = `Збережено в ${CUSTOM_SETS_KEY} (${arr.length} кол.) ✓`;
      } catch (err) {
        el('ls-save-status').textContent = 'localStorage недоступне у цьому режимі.';
      }
    });

    // Respect deep-link query params (e.g. teacher-shared ?screen=exercise&test=uagec-b1-office-1026)
    const params = new URLSearchParams(window.location.search);
    const testParam = params.get('test');
    if (testParam && exercises.exercises.some((x) => x.id === testParam)) {
      state.exerciseId = testParam;
    }
    const screenParam = params.get('screen');
    if (screenParam && ['xray', 'exercise', 'atlas', 'practice'].includes(screenParam)) {
      setScreen(screenParam);
    }
  }

  init().catch((err) => {
    el('data-source-status').textContent = `Помилка: ${err.message}`;
  });
})();
