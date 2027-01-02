// Runs in a blank Playwright page. Every pose is a pure sample of the clock.
// A track is either a constant vector, or [second, ...values] keyframes.
// Coordinates are screen pixels unless inside a camera (centre x/y, field width).
export async function makePlayer({ film, art, fonts, format }) {
  const { document, FontFace, Image, DOMParser, Path2D, XMLSerializer } = globalThis;
  const cream = '#fff1cf',
    gold = '#f5cc7e';
  const upright = format === 'upright';
  const [W, H] = upright ? [1080, 1920] : [1920, 1080];
  const box = (o) => (upright && o.up ? o.up : (o.pos?.[film.language] ?? o.pos));
  function canvas(w, h) {
    const el = document.createElement('canvas');
    el.width = w;
    el.height = h;
    return el.getContext('2d');
  }
  const screen = canvas(W, H),
    stage = canvas(W, H);
  for (const [range, file] of Object.entries(fonts)) {
    const face = new FontFace('Alegreya', 'url(' + file + ')', {
      weight: '500',
      unicodeRange: range,
      featureSettings: '"lnum"',
    });
    document.fonts.add(await face.load());
  }
  const ease = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
  const ramp = (t, a, b) => ease((t - a) / (b - a));
  function sample(track, t, zoom = false) {
    if (!Array.isArray(track[0])) return track;
    const i = track.findIndex((k) => k[0] > t);
    if (i <= 0) return track.at(i).slice(1);
    const a = track[i - 1],
      b = track[i];
    const f = ramp(t, a[0], b[0]);
    // Dolly at an eased logarithmic rate, keeping the focus on the same ray.
    const z = zoom && a[3] !== b[3] ? a[3] * (b[3] / a[3]) ** f : null;
    const d = z ? (z - a[3]) / (b[3] - a[3]) : f;
    return a.slice(1).map((v, j) => v + d * (b[j + 1] - v));
  }
  const opacity = (o, t) =>
    o.alpha == null ? 1 : typeof o.alpha === 'number' ? o.alpha : sample(o.alpha, t)[0];
  const highlight = (name, t) => film.lights?.[name]?.some(([a, b]) => a <= t && t < b);
  const font = (size, old) => (old ? size + 'px FreeSerif' : '500 ' + size + 'px Alegreya');

  function camera([x, y, w]) {
    const scale = W / w;
    return [scale, 0, 0, scale, W / 2 - x * scale, H / 2 - y * scale];
  }

  const fade = 0.2;
  function layout(c) {
    const lines = ((upright && c.linesUp) || c.lines || c.text).split('|');
    const [x, y, size] = box(c);
    const hold = c.end - c.start - Math.max(c.write ?? 0, fade) - fade;
    const fail = (why) => {
      throw Error(format + ' ' + c.start + 's ' + why + ' – ' + c.text);
    };
    if (!(c.start >= 0 && c.end <= film.duration && hold >= 2 - 1e-8))
      fail('under 2s at full opacity');
    if (!(size > 0) || !c.text.trim()) fail('empty text box');
    if ([...c.text].length > 10 * hold + 1e-8) fail('over 10 chars/s');
    if (
      lines.join(' ') !== c.text ||
      /(?:^|[ |])(у|в|на|з|до|та|і|не)\|/iu.test(lines.join('|')) ||
      lines.length > (upright ? 4 : 2)
    )
      fail('invalid line break');
    const [side, top, bottom] = upright ? [72, 220, 340] : [96, 64, 64];
    // Text on a moving page shares its camera. Projected bounds are monotone
    // between keys, so check both endpoints and every intervening key.
    const follow = c.follow && cameras.get(c.follow);
    if (c.follow && !follow) fail('unknown camera');
    const keys = follow && Array.isArray(follow[0]) ? follow.map(([t]) => t) : [];
    const views = follow
      ? [c.start, ...keys.filter((t) => t > c.start && t < c.end), c.end].map((t) =>
          camera(sample(follow, t, true)),
        )
      : [[1, 0, 0, 1, 0, 0]];
    screen.font = font(size, c.old);
    screen.letterSpacing = (c.tracking ?? 0) + 'px';
    const rows = lines.map((line, i) => {
      const m = screen.measureText(line);
      const left = c.center ? x - m.width / 2 : x;
      const baseline = y + size * (0.83 + i * 1.09) + (i ? (c.gap ?? 0) : 0);
      const pad = (c.jitter ?? 0) + (c.outline ? 2 : 0);
      if (
        !views.every(
          ([s, , , , dx, dy]) =>
            dx + s * (left - Math.max(0, m.actualBoundingBoxLeft) - pad) >= side &&
            dx + s * (left + Math.max(m.width, m.actualBoundingBoxRight) + pad) <= W - side &&
            dy + s * (baseline - Math.max(size * 0.83, m.actualBoundingBoxAscent) - pad) >= top &&
            dy + s * (baseline + Math.max(size * 0.24, m.actualBoundingBoxDescent) + 8 + pad) <=
              H - bottom,
        )
      )
        fail('outside safe area [' + [left, baseline, m.width].map(Math.round) + '] ' + line);
      return { line, left, baseline, width: m.width };
    });
    return { ...c, rows, y, size, follow };
  }
  const cameras = new Map();
  const assets = new Map();
  async function load(o) {
    if (typeof o.camera === 'string') cameras.set(o.camera, box(o));
    if (o.tool) await load(o.tool);
    if (o.layers) return Promise.all(o.layers.map(load));
    if (!o.art) return;
    const src = art[o.art];
    const img = new Image();
    const svg = src.startsWith('data:')
      ? null
      : new DOMParser().parseFromString(src, 'image/svg+xml').documentElement;
    let x, y, w, h;
    if (svg) {
      if (svg.localName !== 'svg') throw Error('Invalid SVG ' + o.art);
      [x, y, w, h] = svg.getAttribute('viewBox').split(/\s+/).map(Number);
      svg.setAttribute('overflow', 'visible');
      if (o.omit) svg.querySelectorAll(o.omit).forEach((n) => n.remove());
      if (o.only) {
        const nodes = [...svg.querySelectorAll(o.only)];
        svg.replaceChildren(...(o.single == null ? nodes : [nodes[o.single]]));
      }
      if (o.cut || o.trace) {
        // Chrome only computes SVG geometry in a live layout tree.
        document.body.append(svg);
        const paths = [...svg.querySelectorAll(o.trace || 'path')].map((n) => ({
          path: new Path2D(n.getAttribute('d')),
          guide: o.tool && o.pen ? n : null,
          length: n.getTotalLength(),
          bounds: n.getBBox(),
          tag: n.getAttribute('class'),
          color: n.getAttribute('stroke'),
          weight: +n.getAttribute('stroke-width'),
        }));
        svg.remove();
        assets.set(o, { paths, x, y, w, h });
        return;
      }
      const border = o.bleed ?? 0;
      svg.setAttribute(
        'viewBox',
        [x - border, y - border, w + border * 2, h + border * 2].join(' '),
      );
      svg.setAttribute('width', w + border * 2);
      svg.setAttribute('height', h + border * 2);
      img.src =
        'data:image/svg+xml;charset=utf-8,' +
        encodeURIComponent(new XMLSerializer().serializeToString(svg));
    } else img.src = src;
    await img.decode();
    // Keep the SVG source for deep zooms. Rasterizing at its intrinsic
    // width first would magnify pixels on the way through the doorway.
    if (o.vector) {
      assets.set(o, { image: img, w, h });
      return;
    }
    const scale = o.resolution ?? 1;
    const bitmap = canvas(img.width * scale, img.height * scale);
    bitmap.drawImage(img, 0, 0, bitmap.canvas.width, bitmap.canvas.height);
    if (o.feather) {
      bitmap.globalCompositeOperation = 'destination-in';
      const { width, height } = bitmap.canvas;
      for (const [dx, dy] of [
        [width, 0],
        [0, height],
      ]) {
        const mask = bitmap.createLinearGradient(0, 0, dx, dy);
        for (const [at, a] of [
          [0, 0],
          [0.2, 1],
          [0.8, 1],
          [1, 0],
        ])
          mask.addColorStop(at, 'rgba(0,0,0,' + a + ')');
        bitmap.fillStyle = mask;
        bitmap.fillRect(0, 0, width, height);
      }
    }
    if (o.tint) {
      bitmap.globalCompositeOperation = 'source-in';
      bitmap.fillStyle = o.tint;
      bitmap.fillRect(0, 0, bitmap.canvas.width, bitmap.canvas.height);
    }
    assets.set(o, { image: bitmap.canvas, w: w ?? img.width, h: h ?? img.height });
  }
  for (const shot of film.shots) await load(shot);
  const captions = [...film.cues, ...(film.labels ?? [])].map(layout);

  function paths(ctx, o, data, t) {
    ctx.translate(-data.x, -data.y);
    ctx.lineJoin = ctx.lineCap = 'round';
    if (o.trace) {
      const f = ramp(t, ...o.draw);
      if (o.downstream) {
        // The river extends far beyond both edges of the camera.
        const { a, e, f: y } = ctx.getTransform();
        ctx.beginPath();
        ctx.rect(-e / a, -y / a, W / a, (H * f) / a);
        ctx.clip();
      }
      for (const p of data.paths) {
        ctx.lineWidth = p.weight * (o.grow ? f : 1);
        ctx.strokeStyle = p.color;
        if (!f) continue;
        if (o.dots) {
          // Whole dots along the path, in the direction it was drawn.
          const [dot, gap] = o.dots;
          const count = Math.floor((p.length * f) / (dot + gap));
          if (!count) continue;
          const row = Array.from({ length: count }, () => [dot, gap]).flat();
          row[row.length - 1] = p.length;
          ctx.setLineDash(row);
        } else if (!o.grow && !o.downstream) ctx.setLineDash([p.length * f, p.length + 1]);
        ctx.stroke(p.path);
      }
      return;
    }
    const progress = o.pen
      ? ((t - o.cut[0][0]) / (o.cut[1][0] - o.cut[0][0])) * data.paths.length
      : sample(o.cut, t)[0];
    let tip;
    for (const [i, p] of data.paths.entries()) {
      const amount = progress - i;
      if (amount <= 0) break;
      const lit = highlight(p.tag, t);
      ctx.save();
      if (lit) {
        ctx.shadowBlur = 16;
        ctx.shadowColor = '#ffae36';
      }
      if (o.pen) {
        ctx.lineWidth = o.pen;
        // Lift the stylus between cuts. Sample the same arc length for the
        // tip and the visible stroke, including curves and the crossbars.
        const next = data.paths[i + 1];
        const cut = p.guide && next ? 0.75 : 1;
        const distance = p.length * ease(amount / cut);
        if (amount < cut) ctx.setLineDash([distance, p.length + 1]);
        if (p.guide) {
          const point = p.guide.getPointAtLength(distance);
          const lift = next ? ramp(amount, cut, 1) : 0;
          const to = next ? next.guide.getPointAtLength(0) : point;
          tip = [
            point.x + (to.x - point.x) * lift,
            point.y + (to.y - point.y) * lift - 32 * Math.sin(Math.PI * lift),
          ];
          ctx.save();
          ctx.translate(2, 4);
          ctx.strokeStyle = '#100e0b';
          ctx.stroke(p.path);
          ctx.restore();
        }
        ctx.strokeStyle = p.guide ? gold : cream;
        ctx.stroke(p.path);
      } else {
        if (amount <= 1) {
          const b = p.bounds;
          const x = b.x + b.width * amount;
          tip = [x, b.y + b.height * (0.55 + 0.35 * Math.sin(amount * 6))];
          ctx.beginPath();
          ctx.rect(b.x - 1, b.y - 1, x - b.x + 1, b.height + 2);
          ctx.clip();
        }
        ctx.translate(2, 3);
        ctx.fillStyle = '#141512';
        ctx.fill(p.path);
        ctx.translate(-2, -3);
        ctx.fillStyle = lit ? gold : (o.ink ?? cream);
        ctx.fill(p.path);
      }
      ctx.restore();
    }
    if (tip && o.tool && t < o.until) {
      ctx.globalAlpha *= 1 - ramp(t, o.until - 0.22, o.until);
      ctx.translate(...tip);
      ctx.fillStyle = '#f4d296';
      for (let i = 1; i <= 9; i++) {
        const d = (t * 5 + i * 0.31) % 1;
        ctx.fillRect(-d * i * 6, d * d * 42 - i * 3, 2, 2);
      }
      ctx.rotate(0.4);
      ctx.drawImage(assets.get(o.tool).image, -7, -616, 154, 630);
    }
  }

  function paint(ctx, o, t) {
    const a = opacity(o, t);
    if (!a) return;
    ctx.save();
    ctx.globalAlpha *= a;
    const pose = sample(box(o) ?? [0, 0, W, H], t, !!o.camera);
    const [x, y, w, h] = pose;
    if (o.camera) ctx.transform(...camera(pose));
    else ctx.translate(x, y);
    if (o.sway) {
      const [dx, dy, speed] = o.sway;
      ctx.translate(dx * Math.sin(t * speed), dy * Math.cos(t * speed));
    }
    if (o.layers) {
      for (const child of o.layers) paint(ctx, child, t);
    } else if (o.art) {
      const data = assets.get(o);
      ctx.scale(w / data.w, w / data.w);
      if (h != null) ctx.scale(1, (h * data.w) / (w * data.h));
      if (o.angle) {
        ctx.translate(data.w / 2, data.h / 2);
        ctx.rotate((sample(o.angle, t)[0] * Math.PI) / 180);
        ctx.translate(-data.w / 2, -data.h / 2);
      }
      if (o.open) {
        const f = ramp(t, ...o.open);
        ctx.translate(data.w / 2, 0);
        ctx.scale(0.035 + 0.965 * f, 1);
        ctx.translate(-data.w / 2, 0);
      }
      if (data.paths) paths(ctx, o, data, t);
      else {
        const b = o.bleed ?? 0;
        ctx.drawImage(data.image, -b, -b, data.w + 2 * b, data.h + 2 * b);
      }
    } else if (o.pool || o.wash) {
      const colors = o.pool ?? o.wash;
      const light = o.pool
        ? ctx.createRadialGradient(0, 0, 0, 0, 0, w)
        : ctx.createLinearGradient(0, 0, w, h);
      colors.forEach((color, i) => light.addColorStop(i / (colors.length - 1), color));
      ctx.fillStyle = light;
      const { a, d, e, f } = ctx.getTransform();
      ctx.fillRect(-e / a, -f / d, W / a, H / d);
    } else if (o.rule) {
      ctx.strokeStyle = gold;
      ctx.lineWidth = h ?? 3;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(w * ramp(t, ...o.rule), 0);
      ctx.stroke();
    } else if (o.ring) {
      ctx.strokeStyle = o.ring;
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.ellipse(0, 0, w, h, 0, 0, Math.PI * 2);
      ctx.stroke();
    } else if (o.portal) {
      ctx.fillStyle = '#100f11';
      ctx.beginPath();
      ctx.rect(-x, -y, W, H);
      ctx.moveTo(-w / 2, H - y + 2);
      ctx.arc(0, w / 2, w / 2, Math.PI, 0);
      ctx.lineTo(w / 2, H - y + 2);
      ctx.fill('evenodd');
    } else if (o.arch) {
      const g = ctx.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, o.arch);
      g.addColorStop(1, '#00000000');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(w / 2, w / 2, w / 2, Math.PI, 0);
      ctx.lineTo(w, h);
      ctx.lineTo(0, h);
      ctx.fill();
    } else {
      ctx.fillStyle = o.fill;
      ctx.fillRect(0, 0, w, h);
    }
    ctx.restore();
  }

  function caption(c, t) {
    if (t < c.start || t >= c.end) return;
    const ctx = screen;
    const rise = ramp(t, c.start, c.start + fade);
    ctx.save();
    if (c.follow) ctx.transform(...camera(sample(c.follow, t, true)));
    ctx.globalAlpha = c.end === film.duration ? rise : rise * (1 - ramp(t, c.end - fade, c.end));
    if (c.shade) {
      const g = ctx.createLinearGradient(0, c.y - 260, 0, upright ? H : c.y + 100);
      g.addColorStop(0, '#100e0b00');
      g.addColorStop(upright ? 260 / (H - c.y + 260) : 0.8, 'rgba(16,14,11,' + c.shade + ')');
      g.addColorStop(
        1,
        'rgba(16,14,11,' + (upright ? c.shade * 0.52 : Math.min(1, c.shade + 0.1)) + ')',
      );
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);
    }
    ctx.translate((c.jitter ?? 0) * Math.sin(25 * t), 8 * (1 - rise));
    ctx.font = font(c.size, c.old);
    ctx.letterSpacing = (c.tracking ?? 0) + 'px';
    ctx.fillStyle = ctx.strokeStyle = c.color ?? cream;
    ctx.lineWidth = 2;
    for (const { line, left, baseline, width } of c.rows) {
      if (c.write) {
        ctx.beginPath();
        ctx.rect(left - 5, 0, (width + 10) * ramp(t, c.start, c.start + c.write), H);
        ctx.clip();
      }
      const lit = Object.entries(c.gold ?? {}).find(
        ([word, key]) => line.includes(word) && highlight(key, t),
      );
      if (c.outline) ctx.strokeText(line, left, baseline);
      else if (lit) {
        const [word] = lit;
        const parts = line.split(word);
        ctx.fillText(parts[0], left, baseline);
        ctx.fillStyle = gold;
        ctx.fillText(word, left + ctx.measureText(parts[0]).width, baseline);
        ctx.fillStyle = c.color ?? cream;
        ctx.fillText(parts[1], left + ctx.measureText(parts[0] + word).width, baseline);
      } else ctx.fillText(line, left, baseline);
    }
    ctx.restore();
  }

  // A fixed paper texture, shared by every frame and every worker.
  const tile = canvas(256, 256),
    pixels = tile.createImageData(256, 256);
  let seed = 75;
  for (let i = 0; i < pixels.data.length; i += 4) {
    seed = (Math.imul(seed, 1664525) + 1013904223) | 0;
    pixels.data.fill(seed >>> 24, i, i + 3);
    pixels.data[i + 3] = 7;
  }
  tile.putImageData(pixels, 0, 0);
  const grain = screen.createPattern(tile.canvas, 'repeat');
  const vignette = screen.createRadialGradient(
    W / 2,
    H * 0.44,
    H * 0.12,
    W / 2,
    H * 0.44,
    Math.hypot(W, H) * 0.57,
  );
  vignette.addColorStop(0, '#100b0700');
  vignette.addColorStop(1, '#100b0766');
  function draw(t) {
    let i = film.shots.findLastIndex((s) => s.at <= t);
    const shot = film.shots[i];
    const f = shot.fade ? ramp(t, shot.at, shot.at + shot.fade) : 1;
    function expose(s, a) {
      stage.fillStyle = s.background ?? '#151311';
      stage.fillRect(0, 0, W, H);
      paint(stage, s, t);
      screen.globalAlpha = a;
      screen.drawImage(stage.canvas, 0, 0);
      screen.globalAlpha = 1;
    }
    if (f < 1) expose(film.shots[i - 1], 1);
    expose(shot, f);
    for (const fill of [vignette, grain]) {
      screen.fillStyle = fill;
      screen.fillRect(0, 0, W, H);
    }
    captions.forEach((c) => caption(c, t));
    return screen.canvas;
  }
  globalThis.frame = (t, type = 'jpeg') =>
    draw(t)
      .toDataURL('image/' + type, 0.95)
      .split(',')[1];
  globalThis.sheet = (times) => {
    const cols = upright ? 6 : 4;
    const w = upright ? 288 : 480,
      h = (w * H) / W;
    const out = canvas(cols * w, Math.ceil(times.length / cols) * (h + 32));
    out.fillStyle = '#141312';
    out.fillRect(0, 0, out.canvas.width, out.canvas.height);
    out.imageSmoothingQuality = 'high';
    out.font = '18px monospace';
    out.fillStyle = cream;
    times.forEach((t, i) => {
      const x = (i % cols) * w,
        y = Math.floor(i / cols) * (h + 32);
      out.drawImage(draw(t), x, y, w, h);
      out.fillText(t.toFixed(2) + ' s', x + 10, y + h + 22);
    });
    return out.canvas.toDataURL('image/jpeg', 0.95).split(',')[1];
  };
}
