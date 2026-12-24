// The stage runs in the page that render.mjs opens. It shows the film at one exact moment: seek(12.4) always gives
// the same picture, so frames can be taken in any order and by several pages at once.
(() => {
  const EASE = {
    linear: (p) => p,
    in: (p) => p * p * p,
    out: (p) => 1 - (1 - p) ** 3,
    inOut: (p) => (p < 0.5 ? 4 * p ** 3 : 1 - (-2 * p + 2) ** 3 / 2),
    sine: (p) => (1 - Math.cos(Math.PI * p)) / 2,
  };

  // keys: [[seconds, value], ...]; before the first and after the last key the value stands still.
  function valueAt(keys, t, ease) {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) {
      const [t0, a] = keys[i - 1];
      const [t1, b] = keys[i];
      if (t < t1) {
        const p = (EASE[ease] ?? EASE.sine)((t - t0) / (t1 - t0));
        return Array.isArray(a) ? a.map((v, n) => v + (b[n] - v) * p) : a + (b - a) * p;
      }
    }
    return keys.at(-1)[1];
  }

  // Smooth noise between -1 and 1, the same on every run: a flame has no rhythm that the eye can learn.
  function noise(t, seed) {
    const at = (n) => {
      const s = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453;
      return 2 * (s - Math.floor(s)) - 1;
    };
    const i = Math.floor(t);
    return at(i) + (at(i + 1) - at(i)) * EASE.sine(t - i);
  }

  const strokes = (el) => {
    const shapes = 'path,line,polyline,polygon,circle,ellipse,rect';
    return el.matches(shapes) ? [el] : [...el.querySelectorAll(shapes)];
  };

  class Layer {
    constructor(el) {
      this.el = el;
      this.before = el.getAttribute('transform') ?? '';
      this.opacity = Number(el.getAttribute('opacity') ?? 1);
      this.full = this.opacity || 1; // a layer drawn hidden can still be brought to light
      const box = el.getBBox();
      this.centre = [box.x + box.width / 2, box.y + box.height / 2];
      this.now = {};
    }
    // A group of strokes draws itself one stroke after the other, each for as long as it is.
    draw(p) {
      this.lines ??= strokes(this.el).map((el) => ({ el, long: el.getTotalLength() }));
      let left = p * this.lines.reduce((sum, line) => sum + line.long, 0);
      for (const { el, long } of this.lines) {
        const shown = Math.max(0, Math.min(long, left));
        left -= long;
        el.style.visibility = shown > 0 ? 'visible' : 'hidden';
        el.style.strokeDasharray = `${shown} ${long + 10}`;
      }
    }
    apply() {
      const { x = 0, y = 0, scale = 1, scaleX = 1, rotate = 0, draw, fold, focus, origin } = this.now;
      let { scaleY = 1, opacity } = this.now;
      // fold: a wing seen from the side, 1 open, 0 edge on; below zero its other drawing takes over.
      if (fold !== undefined) {
        scaleY = Math.max(0.04, fold);
        opacity = (opacity ?? 1) * (fold > 0.05 ? 1 : 0);
      }
      const [ox, oy] = origin ?? this.centre;
      this.el.setAttribute(
        'transform',
        `translate(${x} ${y}) translate(${ox} ${oy}) rotate(${rotate}) scale(${scale * scaleX} ${scale * scaleY}) translate(${-ox} ${-oy}) ${this.before}`,
      );
      if (focus) {
        // focus: this point of the drawing stands at that place of the frame, enlarged 2^z times.
        const [px, py, sx, sy, z] = focus;
        const k = 2 ** z;
        this.el.setAttribute('transform', `translate(${sx + x} ${sy + y}) rotate(${rotate}) scale(${k}) translate(${-px} ${-py})`);
      }
      const seen = opacity === undefined ? this.opacity : this.full * opacity;
      this.el.setAttribute('opacity', Math.max(0, Math.min(1, seen)));
      this.el.style.display = seen > 0 ? '' : 'none';
      if (draw !== undefined) this.draw(draw);
    }
  }

  // <g data-include="art/wall.svg#trunk" data-as="near"/> takes in a drawing or one of its layers, with its definitions
  // once. data-as puts a word before every id, so that a drawing can stand on the stage twice.
  function include(svg, drawings) {
    const known = new Set();
    for (let slot; (slot = svg.querySelector('[data-include]')); ) {
      const [file, id] = slot.dataset.include.split('#');
      const word = slot.dataset.as;
      slot.removeAttribute('data-include');
      const other = new DOMParser().parseFromString(drawings[file], 'image/svg+xml').documentElement;
      for (const name of ['stroke-linecap', 'stroke-linejoin']) {
        if (other.hasAttribute(name)) slot.setAttribute(name, other.getAttribute(name));
      }
      const defs = other.querySelector('defs');
      defs?.remove();
      if (defs && !known.has(file)) svg.prepend(document.importNode(defs, true));
      known.add(file);
      const parts = id ? [other.querySelector(`[id="${id}"]`)] : [...other.children].filter((el) => !/^(title|desc)$/.test(el.tagName));
      if (!parts[0]) throw new Error(`${file} has no layer "${id}"`);
      for (const part of parts) {
        if (word) for (const el of [part, ...part.querySelectorAll('[id]')]) if (el.id) el.id = `${word}-${el.id}`;
        slot.append(document.importNode(part, true));
      }
    }
  }

  // <g data-still="2 0 0 1920 1080"> never changes inside: it becomes a bitmap once, twice as fine as its own units,
  // for that part of it. Drawing thousands of small shapes again in every frame is what makes a film slow.
  async function freeze(svg) {
    for (const el of svg.querySelectorAll('[data-still]')) {
      const [fine, x, y, w, h] = el.dataset.still.split(' ').map(Number);
      const alone = document.importNode(svg, false);
      alone.setAttribute('viewBox', `${x} ${y} ${w} ${h}`);
      alone.setAttribute('width', w * fine);
      alone.setAttribute('height', h * fine);
      for (const defs of svg.querySelectorAll('defs')) alone.append(defs.cloneNode(true));
      alone.append(...[...el.childNodes].map((node) => node.cloneNode(true)));
      const picture = new Image();
      picture.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(new XMLSerializer().serializeToString(alone))}`;
      await picture.decode();
      const canvas = Object.assign(document.createElement('canvas'), { width: w * fine, height: h * fine });
      canvas.getContext('2d').drawImage(picture, 0, 0);
      const image = document.createElementNS('http://www.w3.org/2000/svg', 'image');
      for (const [name, value] of Object.entries({ x, y, width: w, height: h, href: canvas.toDataURL() })) image.setAttribute(name, value);
      el.replaceChildren(image);
      await image.decode?.();
    }
  }

  const forFormat = (item, format) => !item.only || item.only === format;

  window.build = async (film, format) => {
    const stage = document.getElementById('stage');
    let start = 0;
    const shots = [];
    for (const shot of film.shots) {
      const box = document.createElement('section');
      box.innerHTML = shot.svg;
      box.style.zIndex = shots.length;
      stage.append(box);
      const svg = box.querySelector('svg');
      include(svg, film.drawings);
      if (shot.view) svg.setAttribute('viewBox', shot.view[format]);
      // Two drawings may use the same id for a gradient or a mask: each shot keeps its own.
      const own = (id) => `${shot.id}--${id}`;
      for (const el of svg.querySelectorAll('*')) {
        for (const { name, value } of [...el.attributes]) {
          if (value.includes('url(#')) el.setAttribute(name, value.replace(/url\(#([^)]+)\)/g, (_, id) => `url(#${own(id)})`));
          else if (name.endsWith('href') && value.startsWith('#')) el.setAttribute(name, `#${own(value.slice(1))}`);
        }
      }
      for (const el of svg.querySelectorAll('[id]')) el.id = own(el.id);
      await freeze(svg);
      const layers = new Map();
      const layer = (name) => {
        if (!layers.has(name)) {
          const el = svg.querySelector(`[id="${own(name)}"]`);
          if (!el) throw new Error(`shot ${shot.id}: the drawing has no layer "${name}"`);
          layers.set(name, new Layer(el));
        }
        return layers.get(name);
      };
      const moves = (shot.moves ?? [])
        .filter((m) => forFormat(m, format))
        .flatMap((m) => [m.layer].flat().map((name) => ({ ...m, layer: name, keys: m.keys ?? shot.curves[m.curve] })));
      const rows = shot.write?.rows ?? [];
      const flickers = (shot.flicker ?? []).filter((m) => forFormat(m, format));
      for (const m of [...moves, ...flickers]) layer(m.layer);
      for (const [name] of rows) layer(name);
      const lights = [shot.write?.light ?? []].flat().map(layer);
      const lines = (shot.text ?? [])
        .filter((line) => forFormat(line, format))
        .map((line) => {
          const el = document.createElement('p');
          el.className = line.style ?? 'say';
          el.textContent = line.say;
          Object.assign(el.style, line.place?.[format] ?? {});
          box.append(el);
          return { ...line, el };
        });
      const fade = shot.fade ?? 0;
      shots.push({ box, layer, layers, moves, flickers, rows, lights, lines, fade, from: start - fade, to: start + shot.seconds });
      start += shot.seconds;
    }
    await document.fonts.ready;
    await Promise.all([...document.images].map((img) => img.decode()));

    window.seek = (t) => {
      shots.forEach((shot, i) => {
        const next = shots[i + 1];
        const seen = t >= shot.from && (t < shot.to || !next);
        shot.box.style.display = seen ? 'block' : 'none';
        if (!seen) return;
        shot.box.style.opacity = shot.fade ? Math.min(1, (t - shot.from) / shot.fade) : 1;
        const own = t - shot.from - shot.fade; // the shot's own clock; it is below zero while the shot fades in
        for (const l of shot.layers.values()) l.now = {};
        for (const m of shot.moves) {
          const now = shot.layer(m.layer).now;
          const value = valueAt(m.keys, own - (m.delay ?? 0), m.ease);
          now[m.prop] = m.curve ? value * (m.times ?? 1) + (m.plus ?? 0) : value;
          if (m.origin) now.origin = m.origin;
        }
        // Rows write themselves, and the light goes with the pen: along a row, then back to the start of the next.
        shot.rows.forEach(([name, from, to], n) => {
          const row = shot.layer(name);
          row.now.draw = Math.max(0, Math.min(1, (own - from) / (to - from)));
          const until = shot.rows[n + 1]?.[1] ?? to;
          if (!shot.lights.length || own < from || own >= until) return;
          row.ends ??= [row.el.firstElementChild, row.el.lastElementChild].map((el) => el.getBBox());
          const middle = (b) => [b.x + b.width / 2, b.y + b.height / 2];
          const [a, b] = row.ends.map(middle);
          const p = row.now.draw;
          let place = [a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p];
          if (own > to) {
            const next = shot.layer(shot.rows[n + 1][0]);
            next.ends ??= [next.el.firstElementChild, next.el.lastElementChild].map((el) => el.getBBox());
            const start = middle(next.ends[0]);
            const q = EASE.sine((own - to) / (until - to));
            place = place.map((v, i) => v + (start[i] - v) * q);
          }
          for (const light of shot.lights) [light.now.x, light.now.y] = place;
        });
        for (const f of shot.flickers) {
          const now = shot.layer(f.layer).now;
          const n = noise(t * (f.speed ?? 6), f.seed ?? 1) * 0.65 + noise(t * (f.speed ?? 6) * 2.7, (f.seed ?? 1) + 9) * 0.35;
          const base = f.prop === 'opacity' || !f.prop || f.prop.startsWith('scale') ? 1 : 0;
          now[f.prop ?? 'opacity'] = (now[f.prop ?? 'opacity'] ?? base) + n * f.amount;
          if (f.origin) now.origin = f.origin;
        }
        for (const l of shot.layers.values()) l.apply();
        for (const line of shot.lines) {
          const p = Math.min(1, (own - line.at) / 0.4, (line.at + line.for - own) / 0.3);
          line.el.style.visibility = p > 0 ? 'visible' : 'hidden';
          line.el.style.opacity = Math.max(0, p);
        }
      });
    };

    // Every line of text with the room it takes: render.mjs refuses a line that leaves the frame or meets another.
    window.textBoxes = () => {
      const out = [];
      shots.forEach((shot, i) => {
        shot.box.style.display = 'block';
        for (const line of shot.lines) {
          const { left, top, right, bottom } = line.el.getBoundingClientRect();
          out.push({ shot: film.shots[i].id, say: line.say, left, top, right, bottom });
        }
      });
      return out;
    };
  };
})();
