/**
 * Shared client-side engine for Text X-Ray, UA-GEC Find-and-Fix Exercises,
 * Word Atlas inspection, and Practice Hub CustomSet generation.
 *
 * One tokenizer, one VESUM/ULIF form resolver, one #9603-scoped rule set.
 * Runs identically in browser and Node.js (for automated verification).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.XRayEngine = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const WORD_RE = /[А-ЩЬЮЯЄІЇҐа-щьюяєіїґ]+(?:[-'’ʼ][А-ЩЬЮЯЄІЇҐа-щьюяєіїґ]+)*/gu;
  const TOKEN_RE = /([А-ЩЬЮЯЄІЇҐа-щьюяєіїґ]+(?:[-'’ʼ][А-ЩЬЮЯЄІЇҐа-щьюяєіїґ]+)*)|([^\sА-ЩЬЮЯЄІЇҐа-щьюяєіїґ]+)|(\s+)/gu;
  const ACUTE_RE = /[\u0301\u0300]/g;

  function normKey(value) {
    return String(value || '')
      .normalize('NFC')
      .replace(ACUTE_RE, '')
      .replace(/[’ʼ`‘]/g, "'")
      .replace(/\s+/g, ' ')
      .trim()
      .toLocaleLowerCase('uk');
  }

  function normAnswer(value) {
    return normKey(value)
      .replace(/\s*([,;:])\s*/g, '$1 ')
      .replace(/[\s.!?…,;:]+$/u, '')
      .trim();
  }

  function preserveCase(original, replacement) {
    if (!original || !replacement) return replacement;
    const first = original[0];
    if (first === first.toLocaleUpperCase('uk') && first !== first.toLocaleLowerCase('uk')) {
      return replacement[0].toLocaleUpperCase('uk') + replacement.slice(1);
    }
    return replacement;
  }

  function applyStressedCase(original, stressedLower) {
    if (!stressedLower) return original;
    if (!original) return stressedLower;
    const first = original[0];
    if (first === first.toLocaleUpperCase('uk') && first !== first.toLocaleLowerCase('uk')) {
      return stressedLower[0].toLocaleUpperCase('uk') + stressedLower.slice(1);
    }
    return stressedLower;
  }

  function tokenizeUkrainian(text) {
    const out = [];
    TOKEN_RE.lastIndex = 0;
    let m;
    let idx = 0;
    while ((m = TOKEN_RE.exec(text)) !== null) {
      const raw = m[0];
      const isWord = Boolean(m[1]);
      out.push({
        index: idx++,
        text: raw,
        isWord,
        key: isWord ? normKey(raw) : null,
        start: m.index,
        end: m.index + raw.length,
      });
    }
    return out;
  }

  function matchCalqueRules(text, rulesData) {
    const findings = [];
    const rules = (rulesData && rulesData.calqueRules) || [];
    for (const rule of rules) {
      const re = new RegExp(rule.pattern, 'giu');
      let m;
      while ((m = re.exec(text)) !== null) {
        const matched = m[0];
        const key = normKey(matched);
        const mappedFix = (rule.defaultFixByForm && rule.defaultFixByForm[key]) || null;
        findings.push({
          id: `${rule.id}@${m.index}`,
          ruleId: rule.id,
          scope: rule.scope,
          severity: rule.severity,
          headword: rule.headword,
          matchedText: matched,
          start: m.index,
          end: m.index + matched.length,
          suggestedFix: mappedFix ? preserveCase(matched, mappedFix) : null,
          canAutoFix: Boolean(mappedFix),
          replacements: rule.replacements || [],
          nativeLemma: rule.nativeLemma,
          nativeSlug: rule.nativeSlug,
          titleUk: rule.titleUk,
          explanationUk: rule.explanationUk,
          locator: rule.locator,
          passageSha256: rule.passageSha256 || null,
        });
      }
    }
    findings.sort((a, b) => a.start - b.start || b.end - a.end);
    // Keep non-overlapping highest-priority spans
    const clean = [];
    let lastEnd = -1;
    for (const f of findings) {
      if (f.start >= lastEnd) {
        clean.push(f);
        lastEnd = f.end;
      }
    }
    return clean;
  }

  function analyzeText(text, bundle) {
    const tokens = tokenizeUkrainian(text);
    const findings = matchCalqueRules(text, bundle.rules);
    const formsMap = (bundle.forms && bundle.forms.forms) || {};
    const shieldByLemma = new Map(
      ((bundle.rules && bundle.rules.heritageShield) || []).map((s) => [normKey(s.lemma), s]),
    );

    const cefrCounts = { A1: 0, A2: 0, B1: 0, B2: 0, C1: 0 };
    const attestationCounts = { atlas_attested: 0, vesum_form: 0, unverified: 0 };
    const homographs = [];
    const shieldHits = [];
    const seenHomographs = new Set();
    const seenShield = new Set();

    const annotatedTokens = tokens.map((tok) => {
      if (!tok.isWord) return tok;
      const form = formsMap[tok.key] || null;
      const finding = findings.find((f) => tok.start >= f.start && tok.end <= f.end) || null;
      let shield = null;
      if (!finding && form) {
        for (const lem of form.lemmas || []) {
          const hit = shieldByLemma.get(normKey(lem));
          if (hit) {
            shield = hit;
            break;
          }
        }
        if (!shield && shieldByLemma.has(tok.key)) {
          shield = shieldByLemma.get(tok.key);
        }
      }

      const attestation = form ? form.attestation : 'unverified';
      attestationCounts[attestation] = (attestationCounts[attestation] || 0) + 1;
      if (form && form.cefr && Object.prototype.hasOwnProperty.call(cefrCounts, form.cefr)) {
        cefrCounts[form.cefr] += 1;
      }
      if (form && form.stressStatus === 'homograph' && !seenHomographs.has(tok.key)) {
        seenHomographs.add(tok.key);
        homographs.push({
          word: tok.text,
          key: tok.key,
          variants: form.stressVariants,
          atlasSlug: form.atlasSlug,
        });
      }
      if (shield && !seenShield.has(shield.lemma)) {
        seenShield.add(shield.lemma);
        shieldHits.push({
          word: tok.text,
          lemma: shield.lemma,
          sources: shield.sources,
          noteUk: shield.noteUk,
          atlasSlug: form ? form.atlasSlug : null,
        });
      }

      return {
        ...tok,
        form,
        finding,
        shield,
        stressedDisplay:
          form && form.stressStatus === 'unambiguous' && form.stressed
            ? applyStressedCase(tok.text, form.stressed)
            : tok.text,
        stressStatus: form ? form.stressStatus : 'unknown',
        stressVariants: form ? form.stressVariants || [] : [],
        cefr: form ? form.cefr : null,
        atlasSlug: form ? form.atlasSlug : null,
        attestation,
      };
    });

    return {
      text,
      tokens: annotatedTokens,
      findings,
      homographs,
      shieldHits,
      cefrCounts,
      attestationCounts,
    };
  }

  function applyFix(text, finding, customReplacement) {
    const raw = customReplacement || finding.suggestedFix;
    if (!raw) return text;
    const rep = preserveCase(finding.matchedText, raw);
    return text.slice(0, finding.start) + rep + text.slice(finding.end);
  }

  /**
   * Grade one student attempt on a UA-GEC exercise using the SAME engine,
   * VESUM/ULIF forms, and shared calque rule source.
   */
  function gradeExerciseAttempt(exercise, targetIndex, userInput, bundle) {
    const target = exercise && exercise.targets ? exercise.targets[targetIndex] : null;
    if (!target) {
      return { ok: false, status: 'invalid_target', messageUk: 'Цільову ділянку не знайдено.' };
    }

    const cleaned = normAnswer(userInput);
    if (!cleaned) {
      return { ok: false, status: 'empty', messageUk: 'Введіть ваш варіант виправлення.' };
    }

    // 1. Collect all accepted answers: UA-GEC annotator corrections + linked shared rule replacements
    const accepted = new Set((target.acceptedFixes || []).map(normAnswer));
    let linkedRule = null;
    if (target.ruleId && bundle && bundle.rules) {
      linkedRule = (bundle.rules.calqueRules || []).find((r) => r.id === target.ruleId) || null;
      if (linkedRule) {
        const mapped = linkedRule.defaultFixByForm && linkedRule.defaultFixByForm[normKey(target.errorText)];
        if (mapped) accepted.add(normAnswer(mapped));
        // Only add inflection-compatible single-word rule replacements when primary is single-word
        if (!target.primaryFix.includes(' ')) {
          for (const rep of linkedRule.replacements || []) {
            if (normAnswer(rep) === normAnswer(target.primaryFix)) accepted.add(normAnswer(rep));
          }
        }
      }
    }

    if (accepted.has(cleaned)) {
      return {
        ok: true,
        status: 'correct',
        matchedText: target.errorText,
        correctedDisplay: preserveCase(target.errorText, userInput.trim()),
        primaryFix: target.primaryFix,
        linkedRule,
        messageUk: `Правильно! «${target.errorText}» → «${preserveCase(target.errorText, userInput.trim())}».`,
        explanationUk: target.explanationUk,
      };
    }

    if (cleaned === normAnswer(target.errorText)) {
      return {
        ok: false,
        status: 'unchanged',
        primaryFix: target.primaryFix,
        linkedRule,
        messageUk: `Ви залишили помилкову форму «${target.errorText}» без змін.`,
        explanationUk: target.explanationUk,
      };
    }

    // 2. Check student's typed tokens through the SAME VESUM lookup + calque rules
    const formsMap = (bundle && bundle.forms && bundle.forms.forms) || {};
    const typedWords = userInput.match(WORD_RE) || [];
    const calqueCheck = bundle ? matchCalqueRules(userInput, bundle.rules) : [];
    if (calqueCheck.length > 0) {
      return {
        ok: false,
        status: 'calque_in_answer',
        primaryFix: target.primaryFix,
        linkedRule,
        messageUk: `У вашому варіанті спрацювало правило кальок («${calqueCheck[0].matchedText}» → «${calqueCheck[0].suggestedFix}»). Очікуваний варіант: «${target.primaryFix}».`,
        explanationUk: target.explanationUk,
      };
    }

    const unknownWords = typedWords.filter((w) => {
      const f = formsMap[normKey(w)];
      return f && !f.vesum;
    });
    if (unknownWords.length > 0) {
      return {
        ok: false,
        status: 'not_in_vesum',
        primaryFix: target.primaryFix,
        linkedRule,
        messageUk: `Форма «${unknownWords[0]}» не засвідчена як нормативна у VESUM. Очікуване виправлення: «${target.primaryFix}».`,
        explanationUk: target.explanationUk,
      };
    }

    return {
      ok: false,
      status: 'different_fix',
      primaryFix: target.primaryFix,
      linkedRule,
      messageUk: `Ваш варіант («${userInput.trim()}») не збігається з еталонним виправленням «${target.primaryFix}».`,
      explanationUk: target.explanationUk,
    };
  }

  /**
   * Build a fail-closed (#6073) Practice Hub CustomSet matching
   * site/src/lib/lexicon/custom-decks.ts (learn_ukrainian_custom_sets_v1).
   */
  function buildCustomSetPayload(options, bundle) {
    const cards = (bundle && bundle.atlas && bundle.atlas.cards) || {};
    const slugs = [];
    const seenSlugs = new Set();
    const heritageItems = [];
    const seenHeritage = new Set();
    const stressItems = [];
    const seenStress = new Set();
    const clozeItems = [];

    for (const rawSlug of options.atlasSlugs || []) {
      if (!rawSlug || seenSlugs.has(rawSlug)) continue;
      const card = cards[rawSlug];
      if (!card) continue;
      // #6073 fail-closed: only persist Atlas-attested rows with CEFR or real meaning
      if (!card.cefr && !card.meaning) continue;
      seenSlugs.add(rawSlug);
      slugs.push(card.slug);

      for (const hd of card.heritageDrills || []) {
        if (!seenHeritage.has(hd.pairId)) {
          seenHeritage.add(hd.pairId);
          heritageItems.push({ ...hd, lemma: card.lemma, slug: card.slug });
        }
      }
      if (card.stressDrill && !seenStress.has(card.stressDrill.word)) {
        seenStress.add(card.stressDrill.word);
        stressItems.push({ ...card.stressDrill, slug: card.slug });
      }
    }

    for (const item of options.clozeContexts || []) {
      if (item.sentenceWithBlank && item.answer && item.slug && seenSlugs.has(item.slug)) {
        clozeItems.push({
          lemma: item.lemma || item.slug,
          slug: item.slug,
          sentence: item.sentenceWithBlank,
          answer: item.answer,
          caseRule: { code: 'document-context', labelUk: 'Із вашого тексту' },
        });
      }
    }

    const now = new Date().toISOString();
    return {
      id: options.id || `xray_${Date.now()}`,
      title: options.title || 'Колода з Мовного рентгена',
      description: options.description || 'Створено в Мовному рентгені на спільних правилах Атласу.',
      origin: options.origin || 'xray',
      lemma_keys: slugs,
      cloze_items: clozeItems,
      heritage_items: heritageItems,
      stress_items: stressItems,
      created_at: now,
      updated_at: now,
      device_id: 'prototype_local',
      revision: 1,
    };
  }

  return {
    normKey,
    normAnswer,
    preserveCase,
    tokenizeUkrainian,
    matchCalqueRules,
    analyzeText,
    applyFix,
    gradeExerciseAttempt,
    buildCustomSetPayload,
  };
});
