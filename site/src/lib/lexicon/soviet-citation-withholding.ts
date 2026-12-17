/** Runtime reader projection for legacy Atlas payloads (#8990).
 * Both SQLite and HTTP apply this to EntryRecords. The exporter applies the
 * equivalent source-clause rule before writing shards.
 */
const CITATION = /(?:СУМ|SUM)[-_‐‑‒–— ]?11|sum\.in\.ua|slovnyk\.me\/dict\/sum\/|Словник української мови»?\s*(?:\(1970[–-]1980\)|(?::\s*)?[Вв]\s+11\s+томах(?:\s*\(1970\s*[—–-]\s*80\))?)/i;
const GATE_NOTE = /\s*\[gate: [^\]]*\]/g;
const CONTEXT = "soviet_colonization_context";
const MODERN_SOURCE = /^(?:СУМ-20|ВТС|Словник української мови у 20 томах|Великий тлумачний словник сучасної української мови)(?:\s*\([^()]*\))?$/iu;

function cites(value: unknown): boolean {
  return CITATION.test(JSON.stringify(value) ?? "");
}

function object(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : {};
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

export function isModernAtlasMeaning(value: unknown): boolean {
  const meaning = object(value);
  return text(meaning.source).split(" / ").every((source) => MODERN_SOURCE.test(source))
    && Array.isArray(meaning.definitions) && meaning.definitions.some(text) && !cites(meaning);
}

function sovietContrast(context: Record<string, unknown>) {
  const source = text(context.source);
  const excerpt = text(context.excerpt);
  const distortion_note = text(context.distortion_note);
  const risk = typeof context.sovietization_risk === "number" ? context.sovietization_risk : 0;
  const markers = context.keywords ?? context.sovietization_keywords;
  const words = excerpt.toLowerCase().replace(/\u0301/gu, "").match(/\p{L}+/gu) ?? [];
  const keywords = Array.isArray(markers) ? markers.map(text).filter(Boolean) : [];
  // The scan's ambiguous stem cannot establish an ideological use on its own.
  const marked = risk > 0 && keywords.some((keyword) => keyword.toLowerCase() !== "піонер" &&
    words.some((word) => word.startsWith(keyword.toLowerCase())));
  const definitions = Array.isArray(context.definitions) ? context.definitions : [context.definition];
  // Accept a named edition, never a mirror URL or mixed attribution.
  const label = source.replace(/ \(1970[–-]1980\)$/u, "");
  if (!label.startsWith("СУМ") || label.match(CITATION)?.[0] !== label || !excerpt || !distortion_note ||
      !definitions.some((value) => text(value).includes(excerpt)) ||
      (context.red_flag !== true && !marked)) return null;
  return { source, definition: excerpt, excerpt, distortion_note, red_flag: true as const, sovietization_risk: risk, keywords };
}

export type AtlasSovietContrast = NonNullable<ReturnType<typeof sovietContrast>>;

function key(item: unknown): string | null {
  if (item && typeof item === "object" && !Array.isArray(item)) {
    const record = item as Record<string, unknown>;
    item = ["word", "target", "lemma", "phrase", "text"].map((field) => record[field]).find((v) => typeof v === "string");
  }
  if (typeof item !== "string") return null;
  return item.replace(/\s+\([^)]*\)$/, "").trim().toLocaleLowerCase("uk-UA").replace(/’/g, "'").normalize("NFD").replace(/\u0301/g, "") || null;
}

function relationSection(value: Record<string, unknown>): { section: Record<string, unknown> | null; lost: boolean } {
  const source = value.source as string;
  const items = value.items as unknown[];
  const clauses = source.split(" + ").map((part) => part.trim()).filter(Boolean);
  const allowed: string[] = [];
  const targets = new Set<string>();
  let all = false;
  for (const clause of clauses) {
    const clean = clause.replace(GATE_NOTE, "").trim();
    if (CITATION.test(clean)) continue;
    allowed.push(clean);
    if (clean.includes(" → ")) {
      const target = key(clean.split(" → ").at(-1)?.replace(/ \(reciprocal\)$/, ""));
      if (target) targets.add(target);
    } else {
      all = true;
    }
  }
  const kept = items.filter((item) => all || (key(item) != null && targets.has(key(item)!)));
  return {
    section: kept.length ? { ...value, source: allowed.join(" + "), items: kept } : null,
    lost: kept.length !== items.length,
  };
}

export function withholdLegacySovietCitations<T>(entry: T): T {
  if (!entry || typeof entry !== "object") return entry;
  const serialized = JSON.stringify(entry);
  if (!CITATION.test(serialized) && !serialized.includes("[gate: ") && !serialized.includes(CONTEXT)) return entry;
  const original = entry as Record<string, unknown>;
  const projected: Record<string, unknown> = { ...original };
  const provenance = { ...((original.gate_provenance ?? {}) as Record<string, unknown>) };
  const cleanCards = (cards: unknown[]) => {
    const kept = cards.filter((card) => !cites(card));
    if (kept.length !== cards.length) provenance.definition_cards = "source-withdrawn-unverified";
    return kept;
  };

  for (const containerName of ["sections", "enrichment"]) {
    const container = original[containerName];
    if (!container || typeof container !== "object" || Array.isArray(container)) continue;
    const clean = { ...(container as Record<string, unknown>) };
    for (const [name, value] of Object.entries(clean)) {
      const source = object(value).source;
      if (name === CONTEXT) {
        delete clean[name];
        if (cites(value)) provenance[CONTEXT] = "source-withdrawn-unverified";
      } else if (name === "sources" && Array.isArray(value)) {
        if (value.some((source) => cites(source) &&
            (typeof source !== "string" || CITATION.test(source.replace(GATE_NOTE, ""))))) {
          provenance[`${containerName}.sources`] = "source-withdrawn-unverified";
        }
        clean[name] = value.flatMap((source) => {
          if (typeof source !== "string") return cites(source) ? [] : [source];
          const allowed = source.split(" + ").map((part) => part.replace(GATE_NOTE, "").trim()).filter((part) => part && !CITATION.test(part));
          return allowed.length ? [allowed.join(" + ")] : [];
        });
      } else if (containerName === "enrichment" && name === "definition_cards" && Array.isArray(value)) {
        clean[name] = cleanCards(value);
      } else if ((name === "synonyms" || name === "antonyms") && typeof source === "string"
                 && (CITATION.test(source) || source.includes("[gate: ")) && Array.isArray(object(value).items)) {
        const { section, lost } = relationSection(object(value));
        if (section) clean[name] = section;
        else delete clean[name];
        if (lost && cites(value)) provenance[name] = "source-withdrawn-unverified";
      } else if (containerName === "enrichment" && name === "literary_attestation" && value && typeof value === "object" && !Array.isArray(value)) {
        // A corpus quote may mention the dictionary without citing it as evidence.
        const attribution = { ...(value as Record<string, unknown>) };
        delete attribution.text;
        if (cites(attribution)) {
          delete clean[name];
          provenance[name] = "source-withdrawn-unverified";
        }
      } else if (cites(value)) {
        delete clean[name];
        provenance[name] = "source-withdrawn-unverified";
      }
    }
    projected[containerName] = clean;
  }
  for (const [name, value] of Object.entries(original)) {
    if (["sections", "enrichment", "gate_provenance"].includes(name)) continue;
    if (name === CONTEXT) {
      delete projected[name];
    } else if (name === "heteronyms" && Array.isArray(value)) {
      projected[name] = value.map(withholdLegacySovietCitations);
    } else if (name === "definition_cards" && Array.isArray(value)) {
      projected[name] = cleanCards(value);
    } else if (name === "heritage_status" && value && typeof value === "object" && CONTEXT in value) {
      const rest = { ...object(value) };
      if (cites(rest[CONTEXT])) provenance[CONTEXT] = "source-withdrawn-unverified";
      delete rest[CONTEXT];
      if (cites(rest)) {
        delete projected[name];
        provenance[name] = "source-withdrawn-unverified";
      }
      else projected[name] = rest;
    } else if (name === "source_provenance" && Array.isArray(value)) {
      const kept = value.filter((item) => !cites(item));
      if (kept.length !== value.length) provenance[name] = "source-withdrawn-unverified";
      projected[name] = kept;
    } else if (cites(value)) {
      delete projected[name];
      provenance[name] = "source-withdrawn-unverified";
    }
  }
  const enrichment = object(projected.enrichment);
  let contrast: AtlasSovietContrast | null | undefined;
  const cards = projected.definition_cards ?? enrichment.definition_cards;
  if (!projected.form_of && (isModernAtlasMeaning(projected.meaning ?? enrichment.meaning) ||
      (Array.isArray(cards) && cards.some(isModernAtlasMeaning)))) {
    const raw = object(original.enrichment);
    const rawCards = original.definition_cards ?? raw.definition_cards;
    contrast = original[CONTEXT] === undefined && Array.isArray(rawCards)
      ? rawCards.map((card) => sovietContrast(object(card))).find(Boolean)
      : sovietContrast(object(original[CONTEXT]));
  }
  if (contrast) projected[CONTEXT] = contrast;
  else if (cites(original[CONTEXT])) provenance[CONTEXT] = "source-withdrawn-unverified";
  if (Object.keys(provenance).length) projected.gate_provenance = provenance;
  return projected as T;
}
