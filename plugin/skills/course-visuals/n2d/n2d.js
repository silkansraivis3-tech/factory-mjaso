/* n2d.js - the 2D kit for new courses (SPEC.md). A figure is written as words and data only - things, links, steps -
   and lays itself out in the box it is shown in: no coordinates, no sizes, no states to tune. Each form holds a fixed
   amount; a spec that asks for more is refused by the check (scripts/n2d_check.py, check() here), never shrunk to fit.
   In a deck the slide's Next and Back walk the steps, each step lighting the slide's line it names. */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  /* a line or a ring is a mark (WCAG 1.4.11, 3 : 1 on the light figure ground and on a pale tone panel): line and ring
     are dark enough for that; amber stays the fill of a tag, under its dark words */
  /* every colour is a brand token read from the page (course-module-ui tokens), the value after it the token's own when
     the figure is shown alone. One meaning each: amber is "now", good is good, hazard is the one red. The real-world
     colours (sea, oil, a ship's red and green sidelights) are what the thing looks like, not the brand. */
  var ROOT = window.getComputedStyle ? getComputedStyle(document.documentElement) : null;
  function tok(name, dflt) {
    var v = ROOT ? String(ROOT.getPropertyValue(name) || '').trim() : '';
    return /^#[0-9a-f]{6}$/i.test(v) ? v : dflt;
  }
  var C = { navy: tok('--navy', '#0A2463'), ink: tok('--deep', '#0A182E'), sub: tok('--dim-l', '#41556A'), line: tok('--fig-line', '#66768F'),
    lineSoft: tok('--dim-d', '#A2B7CF'), steel: tok('--steel', '#415C8F'),
    ghost: tok('--grey', '#E7EBF0'), soft: tok('--lt-soft', '#F3F6FA'), amber: tok('--amber', '#E9A51E'), ring: tok('--fig-ring', '#A86B00'),
    amberInk: tok('--amber-ink', '#7A5300'), amberWash: tok('--amber-wash-l', '#FDF4DE'), good: tok('--good', '#12805A'),
    goodWash: tok('--good-wash-l', '#E9F5EF'), warn: tok('--fig-hazard', tok('--warn', '#B4453A')), warnWash: tok('--warn-wash-l', '#FBECEA'),
    white: tok('--white', '#FFFFFF'), meter: tok('--lt-meter-ink', '#7FD9B5'),
    sea: '#DCEFFA', seaLine: '#B9DDF2', oil: '#6E4420', oilHi: '#E0B27A', water: '#2F7FC0', waterHi: '#A9D6F5', brick: '#C2493A',
    port: '#E0312B', stbd: '#20B24A' };
  /* the tones that tell things apart: the brand's blues first, then the figure set that reads beside them */
  var TONES = { blue: tok('--fig-blue', '#1F78C8'), teal: tok('--fig-teal', '#0F8B7E'), violet: tok('--fig-violet', '#6A4FC4'),
    rose: tok('--fig-rose', '#C2386A'), slate: C.steel, orange: tok('--fig-orange', '#C46210'), green: C.good, red: C.warn, navy: C.navy };
  var ORDER = ['blue', 'teal', 'violet', 'orange', 'rose', 'slate'];
  var REDUCED = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  var FONT = 'Inter, "Segoe UI", Arial, sans-serif';
  var LIMIT = { name: 3, chars: 24, tag: 4, act: 4, read: 14, words: 2 };
  var pale = function (h, k) { return window.N2THINGS.pale(h, k); };

  function tone(t, i) { return TONES[t] || (t && t[0] === '#' ? t : TONES[ORDER[(i || 0) % ORDER.length]]); }
  /* words on a coloured band: white where white stands out 3 : 1, else navy (a light band: yellow-green, amber) */
  function inkOn(h) {
    var n = parseInt(String(h).slice(1), 16), L = [n >> 16, (n >> 8) & 255, n & 255].map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 1.05 / (0.2126 * L[0] + 0.7152 * L[1] + 0.0722 * L[2] + 0.05) >= 3 ? C.white : C.navy;
  }
  function E(tag, a, p) { var e = document.createElementNS(NS, tag); if (a) for (var k in a) if (a[k] != null) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  var cv = document.createElement('canvas').getContext('2d');
  function tw(s, size, wt) { cv.font = (wt || 700) + ' ' + size + 'px ' + FONT; return cv.measureText(String(s)).width; }
  function wrap(s, size, maxW, wt) {
    var ws = String(s).split(/\s+/), out = [], cur = '';
    ws.forEach(function (w) {
      if (tw(w, size, wt) > maxW && /-./.test(w)) {      /* a word wider than the line breaks after its hyphens */
        var parts = w.match(/[^-]+-?|-/g), glue = false;
        parts.forEach(function (pt) { var t = cur ? cur + (glue ? '' : ' ') + pt : pt; if (cur && tw(t, size, wt) > maxW) { out.push(cur); cur = pt; } else cur = t; glue = true; });
        return;
      }
      var t = cur ? cur + ' ' + w : w; if (cur && tw(t, size, wt) > maxW) { out.push(cur); cur = w; } else cur = t; });
    if (cur) out.push(cur);
    return out;
  }
  function fit(s, size, minSize, maxW, maxLines, wt) {
    minSize = Math.max(minSize, 18); size = Math.max(size, minSize);
    for (var z = size; z >= minSize; z -= 0.5) {
      var L = wrap(s, z, maxW, wt);
      if (L.length <= maxLines && L.every(function (l) { return tw(l, z, wt) <= maxW; })) return { lines: L, size: z };
    }
    return { lines: wrap(s, minSize, maxW, wt), size: minSize, over: true };
  }
  function text(p, x, y, s, size, o) {
    o = o || {};
    var lines = Array.isArray(s) ? s : [s];
    var t = E('text', { x: x, y: y, 'font-size': size.toFixed(1), 'font-weight': o.wt || 700, fill: o.fill || C.ink, 'text-anchor': o.anchor || 'middle' }, p);
    if (o.halo !== false) { t.setAttribute('paint-order', 'stroke'); t.setAttribute('stroke', o.halo || C.white); t.setAttribute('stroke-width', Math.max(3, size * 0.24).toFixed(1)); t.setAttribute('stroke-linejoin', 'round'); }
    if (o.cls) t.setAttribute('class', o.cls);
    lines.forEach(function (l, i) { var ts = E('tspan', { x: x, dy: i ? (size * 1.13).toFixed(1) : 0 }, t); ts.textContent = l; });
    return t;
  }
  function setText(t, s) { var ts = t.querySelector('tspan'); if (ts) ts.textContent = s; else t.textContent = s; }
  function pill(p, x, y, s, size, bg, fg, cls) {
    size = Math.max(size, 18);
    var w = tw(s, size, 800) + size * 1.2, h = size * 1.6;
    var pos = E('g', { transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')' }, p);
    var g = E('g', { 'class': cls || '', 'data-may-overlap': '' }, pos);     /* a pill's words sit on the pill by design */
    E('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: h / 2, fill: bg, 'data-no-contain': '' }, g);
    g.t = text(g, 0, size * 0.36, s, size, { fill: fg, wt: 800, halo: false });
    g.w = w; g.h = h; return g;
  }
  var pics = 0;
  function picture(p, is, t, size) {      /* a thing's picture: its own digits and marks are part of the picture */
    var g = E('g', { 'class': 'n2-pic', 'aria-hidden': 'true', 'data-picture': is + ' ' + (++pics), 'data-may-overlap': '', 'data-no-contain': '', 'data-may-cross': '',
      transform: 'translate(' + (-size / 2).toFixed(1) + ' ' + (-size / 2).toFixed(1) + ') scale(' + (size / 100).toFixed(4) + ')' }, p);
    g.innerHTML = window.N2THINGS.draw(is, t);
    return g;
  }
  /* the drawing check's blank count (audit_drawing.js): an n2d figure lays itself out across its box, so the area it
     shares out is content */
  function fills(p, x, y, w, h) { return E('rect', { x: x, y: y, width: w, height: h, fill: 'none', 'data-kit-fills': '', 'data-no-contain': '', 'aria-hidden': 'true' }, p); }
  var running = 0, settleAt = 0;
  function tween(ms, fn, done) {
    if (REDUCED || ms <= 0) { fn(1); if (done) done(); return { stop: function () {} }; }
    var t0 = performance.now(), live = true;
    running++;
    function end() { if (live) { live = false; running--; } }
    function f(now) { if (!live) return; var k = clamp((now - t0) / ms, 0, 1); fn(k); if (k < 1) requestAnimationFrame(f); else { end(); if (done) done(); } }
    requestAnimationFrame(f);
    return { stop: end };
  }
  function ease(k) { return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; }
  function nwords(s) { return String(s || '').trim().split(/\s+/).filter(Boolean).length; }
  function typeSize(W, H) { return clamp(Math.min(W * 0.036, H * 0.054), 19, 32); }
  function along(pts, d) {
    for (var i = 1; i < pts.length; i++) {
      var s = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      if (d <= s || i === pts.length - 1) { var k = s ? clamp(d / s, 0, 1) : 0; return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k]; }
      d -= s;
    }
    return pts[pts.length - 1];
  }
  function plen(pts) { var L = 0; for (var i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); return L; }
  function dPath(pts, r) {
    var f = function (q) { return q[0].toFixed(1) + ' ' + q[1].toFixed(1); };
    if (pts.length < 3 || !r) return 'M' + pts.map(f).join(' L');
    var d = 'M' + f(pts[0]);
    for (var i = 1; i < pts.length - 1; i++) {
      var a = pts[i - 1], b = pts[i], c = pts[i + 1];
      var l1 = Math.hypot(b[0] - a[0], b[1] - a[1]), l2 = Math.hypot(c[0] - b[0], c[1] - b[1]), rr = Math.min(r, l1 / 2, l2 / 2);
      d += ' L' + f([b[0] + (a[0] - b[0]) * rr / l1, b[1] + (a[1] - b[1]) * rr / l1]) + ' Q' + f(b) + ' ' + f([b[0] + (c[0] - b[0]) * rr / l2, b[1] + (c[1] - b[1]) * rr / l2]);
    }
    return d + ' L' + f(pts[pts.length - 1]);
  }
  function instant(el, fn) { el.style.transition = 'none'; fn(); el.getBoundingClientRect(); el.style.transition = ''; }
  // a highlight comes on with its motion and goes off at once - never shrinking or sliding away
  function ring(el, w) { if (w) el.setAttribute('stroke-width', w); else instant(el, function () { el.setAttribute('stroke-width', 0); }); }
  function scaleShow(g, on) { g.style.transform = on ? 'scale(1)' : 'scale(0)'; g.style.opacity = on ? 1 : 0; }
  function fade(el, on) { if (on) el.style.opacity = 1; else instant(el, function () { el.style.opacity = 0; }); }
  function overlap(a, b) { return a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1; }
  function area(a, b) { return overlap(a, b) ? (Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * (Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0)) : 0; }
  function box(x, y, w, h) { return { x0: x - w / 2, y0: y - h / 2, x1: x + w / 2, y1: y + h / 2 }; }
  // the first spot where a w x h box covers nothing taken, kept inside the figure; else the spot that covers least
  function placeBox(cands, w, h, occ, W, H) {
    var best = null, least = Infinity;
    for (var i = 0; i < cands.length; i++) {
      var x = clamp(cands[i][0], w / 2 + 16, W - w / 2 - 16), y = clamp(cands[i][1], h / 2 + 6, H - h / 2 - 6), b = box(x, y, w, h);
      var a = occ.reduce(function (s2, o) { return s2 + area(b, o); }, 0);
      if (a < least) { best = [x, y, b]; least = a; if (!a) break; }
    }
    return best;
  }
  // an arrowhead whose point touches `tip`, pointing along `ang`
  function head(p, tip, ang, ah, fill) {
    var z = [tip[0] - Math.cos(ang) * ah * 0.95, tip[1] - Math.sin(ang) * ah * 0.95], f = function (a) { return (z[0] + Math.cos(ang + a) * ah * 0.75).toFixed(1) + ' ' + (z[1] + Math.sin(ang + a) * ah * 0.75).toFixed(1); };
    return E('path', { d: 'M' + tip[0].toFixed(1) + ' ' + tip[1].toFixed(1) + ' L' + f(2.3) + ' L' + f(-2.3) + ' Z', fill: fill, 'class': 'tc n2-head', 'data-tip': tip[0].toFixed(1) + ' ' + tip[1].toFixed(1) }, p);
  }
  // words on a rounded card, wrapped to two lines when one is too long
  function chip(p, x, y, s, size, maxW, bg, fg, cls) {
    var f = fit(s, size, size * 0.78, Math.max(20, maxW - size), 2, 800);
    var w = Math.max.apply(null, f.lines.map(function (l) { return tw(l, f.size, 800); })) + f.size, h = f.lines.length * f.size * 1.13 + f.size * 0.55;
    var pos = E('g', { transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')' }, p);
    var g = E('g', { 'class': cls || '', 'data-may-overlap': '' }, pos);
    g.rect = E('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: Math.min(h / 2, size * 0.8), fill: bg, 'data-no-contain': '' }, g);
    g.t = text(g, 0, -(f.lines.length - 1) * f.size * 0.565 + f.size * 0.36, f.lines, f.size, { fill: fg, wt: 800, halo: false });
    g.w = w; g.h = h; g.pos = pos; return g;
  }
  function chipSize(s, size, maxW) {
    var f = fit(s, size, size * 0.78, Math.max(20, maxW - size), 2, 800);
    return { w: Math.max.apply(null, f.lines.map(function (l) { return tw(l, f.size, 800); })) + f.size, h: f.lines.length * f.size * 1.13 + f.size * 0.55 };
  }
  // an amber note for this step only: it comes on with its motion and goes with the step
  function note(p, x, y, s, size, maxW, fwd, timers) {
    var c = chip(p, x, y, s, size, maxW, C.amber, C.amberInk, 'tz');
    scaleShow(c, false);
    var t = setTimeout(function () { scaleShow(c, true); }, fwd ? 320 : 0);
    if (timers) timers.push(t);
    return c;
  }
  function textBox(x, y, lines, size, anchor) {
    var w = Math.max.apply(null, lines.map(function (l) { return tw(l, size, 800); })), h = lines.length * size * 1.13;
    var x0 = anchor === 'start' ? x : anchor === 'end' ? x - w : x - w / 2;
    return { x0: x0, y0: y - size * 0.85, x1: x0 + w, y1: y - size * 0.85 + h };
  }

  function checkName(P, where, s, max) {
    max = max || LIMIT.name;
    if (!s) return;
    if (nwords(s) > max) P.push(where + ': "' + s + '" is ' + nwords(s) + ' words; at most ' + max + ' - the picture says the rest');
    else if (String(s).length > LIMIT.chars + (max - LIMIT.name) * 6) P.push(where + ': "' + s + '" is too long for the back of the room');
  }
  function checkThing(P, where, is) { if (!window.N2THINGS.has(is)) P.push(where + ': no picture for "' + is + '" - pick a thing from the library, or add this one to it'); }

  function badge(p, x, y, r, kind) {
    /* a badge sits on its thing's corner by design */
    var pos = E('g', { transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')', 'data-may-overlap': '', 'data-may-cross': '', 'data-no-contain': '' }, p), b = E('g', { 'class': 'tz' }, pos);
    var col = { alarm: C.amber, fail: C.warn, ok: C.good, bug: C.white }[kind];
    E('circle', { r: r, fill: col, stroke: kind === 'bug' ? C.warn : kind === 'alarm' ? C.ring : C.white, 'stroke-width': (r * 0.2).toFixed(1) }, b);
    if (kind === 'bug') picture(b, 'malware', C.warn, r * 1.45);
    else if (kind === 'ok') E('path', { d: 'M' + (-r * 0.45) + ' 0 l' + (r * 0.3) + ' ' + (r * 0.32) + ' l' + (r * 0.6) + ' ' + (-r * 0.62), fill: 'none', stroke: C.white, 'stroke-width': r * 0.28, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, b);
    else if (kind === 'fail') E('path', { d: 'M' + (-r * 0.38) + ' ' + (-r * 0.38) + ' L' + (r * 0.38) + ' ' + (r * 0.38) + ' M' + (r * 0.38) + ' ' + (-r * 0.38) + ' L' + (-r * 0.38) + ' ' + (r * 0.38), stroke: C.white, 'stroke-width': r * 0.28, 'stroke-linecap': 'round' }, b);
    else { E('rect', { x: -r * 0.13, y: -r * 0.62, width: r * 0.26, height: r * 0.72, rx: r * 0.12, fill: C.navy }, b); E('circle', { cy: r * 0.42, r: r * 0.15, fill: C.navy }, b); }
    scaleShow(b, false);
    return b;
  }

  /* ---------- path: things in order, something travels between them ---------- */
  function parseLinks(arr) {
    var out = [];
    (arr || []).forEach(function (str) {
      var lab = null, m = String(str).split(':');
      if (m.length > 1) { lab = m.slice(1).join(':').trim(); str = m[0]; }
      var ids = str.split('>').map(function (x) { return x.trim(); });
      for (var i = 1; i < ids.length; i++) out.push({ a: ids[i - 1], b: ids[i], label: i === ids.length - 1 ? lab : null, key: ids[i - 1] + '>' + ids[i] });
    });
    return out;
  }
  /* a path written without "links": the chains its steps send something along, each link once */
  function goChains(s) {
    var seen = {}, out = [];
    (s.steps || []).forEach(function (x) { if (x.go) [].concat(x.go).forEach(function (c) { chainKeys(c).forEach(function (k) { if (!seen[k]) { seen[k] = 1; out.push(k); } }); }); });
    return out;
  }
  function chainKeys(str) { var ids = String(str).split('>').map(function (x) { return x.trim(); }), k = []; for (var i = 1; i < ids.length; i++) k.push(ids[i - 1] + '>' + ids[i]); return k; }
  function chainIds(str) { return String(str).split('>').map(function (x) { return x.trim(); }); }

  var PATH = {
    check: function (s) {
      var P = [], ids = {};
      var th = s.things || [];
      if (th.length < 2) P.push('a path needs at least two things');
      if (th.length > 7) P.push(th.length + ' things; a path holds at most 7 - show the part this slide teaches');
      th.forEach(function (t) { ids[t.id] = 1; checkName(P, 'thing ' + t.id, t.name); if (t.is !== 'decision') checkThing(P, 'thing ' + t.id, t.is); });
      var given = s.links && s.links.length, L = parseLinks(given ? s.links : goChains(s)), rank = {}, ins = {}, outs = {};
      L.forEach(function (l) { if (!ids[l.a] || !ids[l.b]) P.push('link ' + l.key + ' names a thing that is not drawn'); });
      var keys = {}; L.forEach(function (l) { keys[l.key] = 1; });
      if (given) (s.steps || []).forEach(function (x, i) { if (x.go) [].concat(x.go).forEach(function (c) { chainKeys(c).forEach(function (k) { if (!keys[k]) P.push('step ' + (i + 1) + ' go "' + k + '": no such link - add it to "links"'); }); }); });
      th.forEach(function (t) { rank[t.id] = 0; ins[t.id] = 0; outs[t.id] = 0; });
      L.forEach(function (l) { outs[l.a] = (outs[l.a] || 0) + 1; ins[l.b] = (ins[l.b] || 0) + 1; });
      th.forEach(function () { L.forEach(function (l) { if (l.a in rank && l.b in rank && rank[l.b] < rank[l.a] + 1) rank[l.b] = rank[l.a] + 1; }); });
      var cols = 1 + Math.max.apply(null, [0].concat(Object.keys(rank).map(function (k) { return rank[k]; })));
      var chain = cols === th.length && th.every(function (t) { return ins[t.id] <= 1 && outs[t.id] <= 1; });
      if (cols > 5 && !chain) P.push(cols + ' things in a row with branches; a path with branches is at most 5 long - show the part this slide teaches');
      (s.steps || []).forEach(function (x, i) {
        if (x.tag) Object.keys(x.tag).forEach(function (k) { checkName(P, 'step ' + (i + 1) + ' tag', x.tag[k], LIMIT.tag); });
        ['go', 'bug'].forEach(function (k) { if (x[k]) [].concat(x[k]).forEach(function (c) { chainIds(c).forEach(function (id) { if (!ids[id]) P.push('step ' + (i + 1) + ' ' + k + ' names "' + id + '", not drawn'); }); }); });
      });
      if ((s.steps || []).length > 7) P.push('more than 7 steps');
      return P;
    },
    state: function (s, n) {
      var st = { lit: {}, fail: {}, cut: {}, wrong: {}, shown: {}, mark: {}, at: {}, tag: {}, inf: {}, go: null, bug: null };
      (s.things || []).forEach(function (t) { if (!t.hidden) st.shown[t.id] = 1; });
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.clear) { st.lit = {}; st.fail = {}; st.cut = {}; st.inf = {}; st.wrong = {}; }
        if (x.wrong) [].concat(x.wrong).forEach(function (k) { st.wrong[k] = 1; });
        if (x.add) [].concat(x.add).forEach(function (id) { st.shown[id] = 1; });
        if (x.go) [].concat(x.go).forEach(function (c) { chainKeys(c).forEach(function (k) { st.lit[k] = 1; }); });
        if (x.fail) [].concat(x.fail).forEach(function (id) { st.fail[id] = 1; });
        if (x.cut) [].concat(x.cut).forEach(function (k) { st.cut[k] = 1; });
        if (x.bug) chainIds(x.bug).forEach(function (id) { st.inf[id] = 1; });
        if (i === n) {
          st.go = x.go ? [].concat(x.go) : null; st.bug = x.bug || null; st.tag = x.tag || {};
          if (x.go) [].concat(x.go).forEach(function (c) { var q = chainIds(c); st.at[q[q.length - 1]] = 1; });     /* where the step's send arrives */
          if (x.mark) [].concat(x.mark).forEach(function (id) { st.mark[id] = 1; });
        }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg;
      var th = s.things, L = parseLinks(s.links && s.links.length ? s.links : goChains(s)), ids = th.map(function (t) { return t.id; });
      var rank = {}, succ = {}, pred = {}, byId = {};
      th.forEach(function (t, i) { rank[t.id] = 0; succ[t.id] = []; pred[t.id] = []; byId[t.id] = t; t._i = i; });
      L.forEach(function (l) { succ[l.a].push(l.b); pred[l.b].push(l.a); });
      for (var it = 0; it < ids.length; it++) L.forEach(function (l) { if (rank[l.b] < rank[l.a] + 1) rank[l.b] = rank[l.a] + 1; });
      var nC = 0; ids.forEach(function (id) { nC = Math.max(nC, rank[id] + 1); });
      var cols = []; for (var c = 0; c < nC; c++) cols.push([]);
      ids.forEach(function (id) { cols[rank[id]].push(id); });
      for (var pass = 0; pass < 2; pass++) for (c = 1; c < nC; c++) {
        var prevIdx = {}; cols[c - 1].forEach(function (id, j) { prevIdx[id] = j; });
        cols[c].sort(function (a, b) {
          var fa = pred[a].filter(function (q) { return q in prevIdx; }), fb = pred[b].filter(function (q) { return q in prevIdx; });
          var ma = fa.length ? fa.reduce(function (s2, q) { return s2 + prevIdx[q]; }, 0) / fa.length : byId[a]._i;
          var mb = fb.length ? fb.reduce(function (s2, q) { return s2 + prevIdx[q]; }, 0) / fb.length : byId[b]._i;
          return ma - mb || byId[a]._i - byId[b]._i;
        });
      }
      var nR = 0; cols.forEach(function (cc) { nR = Math.max(nR, cc.length); });
      // a link that skips columns would run through the lone thing between: that thing steps down a row
      var down = {};
      L.forEach(function (l) {
        if (rank[l.b] - rank[l.a] < 2 || cols[rank[l.a]].length > 1 || cols[rank[l.b]].length > 1) return;
        for (var cc = rank[l.a] + 1; cc < rank[l.b]; cc++) if (cols[cc].length === 1) down[cols[cc][0]] = 1;
      });
      var hasDown = Object.keys(down).length > 0;
      if (hasDown) nR = Math.max(nR, 2);
      var pad = base * 0.9, lab = th.some(function (t) { return /\s/.test(t.name || ''); }) ? base * 3.05 : base * 2.5, tagRoom = base * 1.6;
      function sizeFor(nc, nr) { var cw = (W - 2 * pad) / nc, ch = (H - 2 * pad - tagRoom) / nr; return { cw: cw, ch: ch, g: Math.min(cw * 0.64, (ch - lab - base * 0.4) / (nr > 1 ? 1.3 : 1), H * 0.36, 190) }; }
      var crowded = function (cw) { var wd = cols.map(function (cc) { return Math.max.apply(null, cc.map(function (id) { var f = fit(byId[id].name || '', base, 18, cw * 0.9, 2, 800); return Math.max.apply(null, f.lines.map(function (q) { return tw(q, f.size, 800); })); })); }); return wd.some(function (w, i2) { return i2 && (w + wd[i2 - 1]) / 2 > cw - 4; }); };
      var one = sizeFor(nC, nR), use = one, snake = false, k = nC;
      if (nR === 1 && nC >= 5) { k = Math.ceil(nC / 2); var two = sizeFor(k, 2); if (two.g > one.g * 1.2 || (crowded(one.cw) && two.cw > one.cw)) { use = two; snake = true; } }
      // one column - things with no link, or a chain in a tall narrow box: top to bottom, each name beside its picture
      var order = nC === 1 ? cols[0] : (nR === 1 ? cols.map(function (cc) { return cc[0]; }) : null);
      var vert = !!order && order.length > 1 && (nC === 1 || (W < H * 0.75 && nC >= 3));
      if (vert) {
        var vch = (H - 2 * pad - tagRoom) / order.length;
        use = { cw: W - 2 * pad, ch: vch, g: Math.min(vch * 0.74, (W - 2 * pad) * 0.3, H * 0.36, 190) };
        snake = false;
      }
      var g, pos, ew, r, ah, stop, route, labSize = Math.max(base * 0.72, 18);
      // the things' size g: placed, then every link routed; a link that cannot be drawn clean at this size asks for a smaller one
      function place(gg) {
      g = gg; pos = {};
      if (vert) order.forEach(function (id, i) { pos[id] = { x: pad + g * 0.62 + base * 0.3, y: pad + tagRoom + vch * (i + 0.5), row: 0 }; });
      else cols.forEach(function (cc, ci) {
        cc.forEach(function (id, j) {
          var row = 0, col = ci, n = cc.length, ch = use.ch, top;
          if (snake) { row = ci < k ? 0 : 1; col = ci < k ? ci : ci - k; top = pad + tagRoom + row * ch; }
          else if (hasDown && n === 1 && nR === 2 && !snake) top = pad + tagRoom + (down[id] ? ch : 0) + (down[id] ? 0 : ch * 0.18);
          else top = pad + tagRoom + ((H - 2 * pad - tagRoom) - n * ch) / 2 + j * ch;
          pos[id] = { x: pad + use.cw * (col + 0.5), y: top + (ch - (g + lab)) / 2 + g / 2, row: row };
        });
      });
      ew = Math.max(5, g * 0.06); r = g * 0.6; ah = ew * 3; stop = r + ah * 0.95;      /* an arrowhead's point touches its target's circle */
      }
      // what a line must not cross: each thing's circle and name (as laid out, before the things are drawn)
      function blocks(skip) {
        var out = [];
        ids.forEach(function (id) {
          if (skip.indexOf(id) >= 0 || vert) return;
          var p = pos[id], f = fit(byId[id].name || '', base, base * 0.82, Math.min(use.cw * 0.86, g * 2.2), 2, 800);
          var w = Math.max.apply(null, f.lines.map(function (q) { return tw(q, f.size, 800); }));
          out.push({ x0: p.x - r, y0: p.y - r, x1: p.x + r, y1: p.y + r }, { x0: p.x - w / 2, y0: p.y + r, x1: p.x + w / 2, y1: p.y + r + f.lines.length * f.size * 1.13 + base * 0.3 + ew * 1.5 });
        });
        return out;
      }
      // the y for a horizontal run from xa to xb: the source's own row if nothing lies across it, else the nearest clear band
      function channel(l, y, xa, xb) {
        var bl = blocks([l.a, l.b]).filter(function (q) { return q.x0 < xb && q.x1 > xa; });
        function clear(yy) { return bl.every(function (q) { return yy + ew * 1.5 <= q.y0 || yy - ew * 1.5 >= q.y1; }) && yy > pad && yy < H - pad; }
        if (clear(y)) return y;
        var cand = [];
        bl.forEach(function (q) { cand.push(q.y0 - ew * 2, q.y1 + ew * 2); });
        cand.sort(function (m, n) { return Math.abs(m - y) - Math.abs(n - y); });
        for (var i = 0; i < cand.length; i++) if (clear(cand[i])) return cand[i];
        return y;
      }
      var srcIdx = {};
      cols.forEach(function (cc) { cc.forEach(function (id, j) { srcIdx[id] = { k: j, n: cc.length }; }); });
      // an elbow ends in a straight run at least this long, so its arrowhead points into the thing and never along the turn
      function routeAll() {
        var tight = 0; route = {};
        L.forEach(function (l) {
          var a = pos[l.a], b = pos[l.b], pts, xm, x0 = a.x + r, x1 = b.x - stop;
          if (snake && a.row === 0 && b.row === 1) {
            var yA = a.y + g / 2 + lab * 0.8, yM = (yA + b.y - r) / 2;
            pts = [[a.x, yA], [a.x, yM], [b.x, yM], [b.x, b.y - stop]];
          } else if (Math.abs(b.y - a.y) > g * 0.3 && b.x - a.x > g && (function () {
            // the turn runs down the gap between two columns, clear of every name: names stay within their column
            var si = srcIdx[l.a];
            xm = b.x - use.cw * 0.5 + (si.k - (si.n - 1) / 2) * Math.min(use.cw * 0.05, base * 0.5);
            if (xm > x1 - ah * 1.6) { tight = 1; xm = Math.max(x0 + ew * 2, x1 - ah * 1.6); }
            return x1 - xm >= ah;      /* no room for a run the head can point along: a straight line instead */
          })()) {
            pts = [[x0, a.y], [xm, a.y], [xm, b.y], [x1, b.y]];
            // the first leg runs along the source's row; a thing or name in a column between is passed by a channel clear of it
            var yc = channel(l, a.y, x0, xm);
            if (yc !== a.y) { var xa = a.x + use.cw * 0.5; pts = [[x0, a.y], [xa, a.y], [xa, yc], [xm, yc], [xm, b.y], [x1, b.y]]; }
          } else {
            var dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy), ux = dx / d, uy = dy / d;
            pts = [[a.x + ux * r, a.y + uy * r], [b.x - ux * stop, b.y - uy * stop]];
            if (l.label && plen(pts) < tw(l.label, labSize, 800) + labSize * 1.2 + ew * 2) tight = 1;      /* the label must fit between the two things */
          }
          route[l.key] = pts;
        });
        return tight;
      }
      g = vert ? use.g : Math.max(use.g, base * 2);
      for (var tries = 0; ; tries++) { place(g); if (!routeAll() || vert || tries >= 14 || g <= base * 2) break; g = Math.max(base * 2, g * 0.94); }
      var carry = tone(s.tone || 'blue');
      var gl = E('g', null, svg), gt = E('g', null, svg), gpill = E('g', null, svg), gtok = E('g', null, svg), gtag = E('g', null, svg);
      if (snake) [0, 1].forEach(function (row) { fills(gl, pad, pad + tagRoom + row * use.ch, W - 2 * pad, use.ch); });
      else if (vert) fills(gl, pad, pad, W - 2 * pad, H - 2 * pad);
      else cols.forEach(function (cc, ci) { fills(gl, pad + use.cw * ci, pad, use.cw, H - 2 * pad); });
      var LV = {};
      // links that arrive at one point of a thing join before it: one line on from the join, one arrowhead
      var joins = {};
      L.forEach(function (l) { var z = route[l.key][route[l.key].length - 1], k = l.b + '@' + Math.round(z[0]) + ',' + Math.round(z[1]); (joins[k] = joins[k] || []).push(l); });
      var trunks = [];
      Object.keys(joins).forEach(function (k) {
        var grp = joins[k]; if (grp.length < 2) return;
        var b = pos[grp[0].b], z = route[grp[0].key][route[grp[0].key].length - 1];
        if (Math.abs(z[1] - b.y) > 1) return;
        // the join sits in the gap before the thing, right of every source's circle and name; in a narrow box the shared line is short
        var lb = Math.max.apply(null, grp.map(function (l) {
          var f = fit(byId[l.a].name || '', base, base * 0.82, Math.min(use.cw * 0.86, g * 2.2), 2, 800);
          return pos[l.a].x + Math.max(r, Math.max.apply(null, f.lines.map(function (q) { return tw(q, f.size, 800); })) / 2) + ew + base * 0.6;
        }));
        var jx = Math.min(z[0], Math.max(lb, Math.min(b.x - use.cw * 0.5, z[0] - ew * 2.5)));
        grp.forEach(function (l) {
          var p0 = route[l.key];
          route[l.key] = p0.length >= 4 ? p0.slice(0, -3).concat([[jx, p0[p0.length - 3][1]], [jx, b.y], z]) : [p0[0], [jx, b.y], z];
          l.join = trunks.length;
        });
        trunks.push({ links: grp, pts: [[jx, b.y], z] });
      });
      L.forEach(function (l) {
        var pts = route[l.key], own = l.join == null ? pts : pts.slice(0, -1);
        var dd = dPath(pts, base), len = plen(pts);
        var v = { pts: pts, own: own, len: len };
        v.g = E('g', { 'class': 'tc' }, gl);
        v.base = E('path', { d: dPath(own, base), fill: 'none', stroke: C.line, 'stroke-width': ew, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'class': 'tc' }, v.g);
        v.lit = E('path', { d: dd, fill: 'none', stroke: carry, 'stroke-width': ew * 1.3, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-dasharray': len.toFixed(1) + ' ' + (len + 10).toFixed(1), 'stroke-dashoffset': len.toFixed(1), 'class': 'td' }, v.g);
        if (l.join == null) {
          var z = pts[pts.length - 1], y0 = pts[pts.length - 2], ang = Math.atan2(z[1] - y0[1], z[0] - y0[0]);
          v.head = head(v.g, [z[0] + Math.cos(ang) * ah * 0.95, z[1] + Math.sin(ang) * ah * 0.95], ang, ah, C.line);
        }
        v.cut = badge(gtag, 0, 0, Math.max(base * 0.62, ew * 2.4), 'fail');
        v.cut.setAttribute('class', 'tz n2-cut');
        LV[l.key] = v;
      });
      trunks.forEach(function (t) {
        t.g = E('g', { 'class': 'tc' }); gl.insertBefore(t.g, gl.firstChild);     /* under the lit lines that run along it */
        E('path', { d: dPath(t.pts, 0), fill: 'none', stroke: C.line, 'stroke-width': ew, 'stroke-linecap': 'round', 'class': 'tc' }, t.g);
        var z = t.pts[1];
        t.head = head(t.g, [z[0] + ah * 0.95, z[1]], 0, ah, C.line);
      });
      var TV = {};
      th.forEach(function (t, i) {
        var p = pos[t.id], tn = tone(t.tone, i);
        var outer = E('g', { transform: 'translate(' + p.x.toFixed(1) + ' ' + p.y.toFixed(1) + ')' }, gt);
        var v = { inner: E('g', { 'class': 'tz' }, outer), tone: tn };
        v.ring = E('circle', { r: r + ew * 0.9, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, v.inner);
        v.disc = E('circle', { r: r, fill: pale(tn, 0.86), 'class': 'tc' }, v.inner);
        if (t.is === 'decision') {
          v.pic = E('g', { 'class': 'tc' }, v.inner);
          var q = g * 0.54;
          E('path', { d: 'M0 ' + (-q) + ' L' + q + ' 0 L0 ' + q + ' L' + (-q) + ' 0 Z', fill: tn, stroke: C.white, 'stroke-width': ew }, v.pic);
          text(v.pic, 0, g * 0.11, '?', g * 0.32, { fill: C.white, wt: 900, halo: false });
        } else { v.pic = E('g', { 'class': 'tc' }, v.inner); picture(v.pic, t.is, tn, g * 0.86); }
        var f, lx = r + ew * 1.5 + base * 0.45;
        if (vert) {                       /* beside the ring, the lines centred on the picture, no taller than the row */
          f = fit(t.name || '', base, base * 0.82, W - pad - p.x - lx - base * 0.3, 2, 800);
          while (f.size > 18 && f.lines.length * f.size * 1.13 > use.ch * 0.92) f = fit(t.name || '', f.size - 1, 18, W - pad - p.x - lx - base * 0.3, 2, 800);
          text(v.inner, lx, f.size * 0.36 - (f.lines.length - 1) * f.size * 0.565, f.lines, f.size, { fill: C.ink, wt: 800, anchor: 'start' });
        } else {
          f = fit(t.name || '', base, base * 0.82, Math.min(use.cw * 0.86, g * 2.2), 2, 800);
          text(v.inner, 0, r + ew * 1.5 + f.size * 0.95, f.lines, f.size, { fill: C.ink, wt: 800 });      /* below the ring's outer edge */
        }
        var br = Math.max(base * 0.66, g * 0.15);
        v.b = { alarm: badge(v.inner, r * 0.92, -r * 0.3, br, 'alarm'), fail: badge(v.inner, r * 0.92, -r * 0.3, br, 'fail'), bug: badge(v.inner, -r * 0.92, -r * 0.3, br, 'bug') };
        v.p = p; v.labH = vert ? 0 : f.lines.length * f.size * 1.13 + base * 0.3 + ew * 1.5; v.labW = Math.max.apply(null, f.lines.map(function (l) { return tw(l, f.size, 800); }));
        var lh = f.lines.length * f.size * 1.13;
        v.labBox = vert ? { x0: p.x + lx, y0: p.y - lh / 2 - f.size * 0.2, x1: p.x + lx + v.labW, y1: p.y + lh / 2 }
          : { x0: p.x - v.labW / 2, y0: p.y + r, x1: p.x + v.labW / 2, y1: p.y + r + v.labH };
        TV[t.id] = v;
      });
      // a link's label sits on its line where it covers no thing and no name; else above the line, then above the row. It is drawn
      // in a layer over the things, so nothing paints across it
      L.forEach(function (l) {
        if (!l.label) return;
        var v = LV[l.key], len = plen(v.own), taken = [];
        v.pg = E('g', { 'class': 'tc' }, gpill);
        v.lab = pill(v.pg, 0, 0, l.label, labSize, C.white, C.navy);
        v.lab.querySelector('rect').setAttribute('stroke', C.line);
        ids.forEach(function (q) { var u = TV[q]; taken.push(box(u.p.x, u.p.y, 2 * r, 2 * r), u.labBox); });
        var cands = [], mids = [0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8].map(function (k) { return along(v.own, len * k); });
        mids.forEach(function (m) { cands.push([m[0], m[1] - base * 0.1]); });
        mids.forEach(function (m) { cands.push([m[0], m[1] - v.lab.h / 2 - ew * 2]); });
        mids.forEach(function (m) { cands.push([m[0], m[1] - r - v.lab.h / 2 - ew]); });
        var at = placeBox(cands, v.lab.w, v.lab.h, taken, W, H);
        v.lab.parentNode.setAttribute('transform', 'translate(' + at[0].toFixed(1) + ' ' + at[1].toFixed(1) + ')');
        v.labBox = at[2];
      });
      // a tag goes where it covers no thing, no name and no other tag: above, beside, then under the name
      function hits(a, b) { return a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1; }
      // a badge sits on its thing's edge where it touches no other thing's picture or name
      ids.forEach(function (id) {
        var v = TV[id], br = Math.max(base * 0.66, g * 0.15), others = [];
        ids.forEach(function (q) { if (q === id) return; var u = TV[q]; others.push({ x0: u.p.x - r, y0: u.p.y - r, x1: u.p.x + r, y1: u.p.y + r }, u.labBox); });
        var spots = [[r * 0.92, -r * 0.3], [r * 0.74, -r * 0.74], [r * 0.92, r * 0.3], [-r * 0.92, -r * 0.3], [-r * 0.74, -r * 0.74]];
        function cover(c) {
          var x = v.p.x + c[0], y = v.p.y + c[1], bx = { x0: x - br, y0: y - br, x1: x + br, y1: y + br };
          return others.reduce(function (s2, o) { return s2 + (hits(bx, o) ? (Math.min(bx.x1, o.x1) - Math.max(bx.x0, o.x0)) * (Math.min(bx.y1, o.y1) - Math.max(bx.y0, o.y0)) : 0); }, 0);
        }
        var ranked = spots.slice().sort(function (p1, p2) { return cover(p1) - cover(p2); });
        var a = ranked[0], b2 = ranked[1];
        v.b.alarm.parentNode.setAttribute('transform', 'translate(' + a[0].toFixed(1) + ' ' + a[1].toFixed(1) + ')');
        v.b.fail.parentNode.setAttribute('transform', 'translate(' + a[0].toFixed(1) + ' ' + a[1].toFixed(1) + ')');
        v.b.bug.parentNode.setAttribute('transform', 'translate(' + b2[0].toFixed(1) + ' ' + b2[1].toFixed(1) + ')');
      });
      // a cut mark sits on its own link, as near the middle as it can, clear of every thing, name and word
      var cutR = Math.max(base * 0.62, ew * 2.4), occCut = [];
      ids.forEach(function (q) { var u = TV[q]; occCut.push(box(u.p.x, u.p.y, 2 * r, 2 * r), { x0: u.labBox.x0 - 4, y0: u.labBox.y0, x1: u.labBox.x1 + 4, y1: u.labBox.y1 }); });
      L.forEach(function (l) { if (LV[l.key].labBox) occCut.push(LV[l.key].labBox); });
      L.forEach(function (l) {
        var v = LV[l.key], len = plen(v.own);
        var at = placeBox([0.5, 0.4, 0.6, 0.32, 0.68, 0.25, 0.75, 0.18, 0.82, 0.1, 0.9].map(function (k) { return along(v.own, len * k); }), cutR * 2.2, cutR * 2.2, occCut, W, H);
        v.cut.parentNode.setAttribute('transform', 'translate(' + at[0].toFixed(1) + ' ' + at[1].toFixed(1) + ')');
        occCut.push(at[2]);
      });
      function placeTag(id, s2, size, taken) {
        var v = TV[id], p = v.p, w = tw(s2, size, 800) + size * 1.2, h = size * 1.6;
        var cand = [[p.x, p.y - r - h * 0.7], [p.x + r + w / 2 + base * 0.2, p.y - r * 0.55], [p.x - r - w / 2 - base * 0.2, p.y - r * 0.55], [p.x, p.y + r + v.labH + h * 0.6], [p.x + r + w / 2 + base * 0.2, p.y + r * 0.6]];
        var occ = taken.slice();
        L.forEach(function (l) {                 /* the links too: a tag never lies on a line */
          var P2 = LV[l.key].pts;
          for (var k2 = 1; k2 < P2.length; k2++) occ.push({ x0: Math.min(P2[k2 - 1][0], P2[k2][0]) - ew, y0: Math.min(P2[k2 - 1][1], P2[k2][1]) - ew, x1: Math.max(P2[k2 - 1][0], P2[k2][0]) + ew, y1: Math.max(P2[k2 - 1][1], P2[k2][1]) + ew });
        });
        ids.forEach(function (q) { var u = TV[q]; occ.push({ x0: u.p.x - r, y0: u.p.y - r, x1: u.p.x + r, y1: u.p.y + r }, u.labBox); });
        var best = null;
        for (var i = 0; i < cand.length; i++) {
          var cx2 = clamp(cand[i][0], w / 2 + 4, W - w / 2 - 4), cy2 = clamp(cand[i][1], h / 2 + 2, H - h / 2 - 2);
          var rc = { x0: cx2 - w / 2, y0: cy2 - h / 2, x1: cx2 + w / 2, y1: cy2 + h / 2 };
          if (!occ.some(function (o) { return hits(rc, o); })) { best = [cx2, cy2, rc]; break; }
          if (!best) best = [cx2, cy2, rc];
        }
        if (occ.some(function (o) { return hits(best[2], o); })) {       /* none of the usual places is free: the free place nearest the thing */
          var near = null;
          for (var sy = h / 2 + 2; sy <= H - h / 2 - 2; sy += 6) for (var sx = w / 2 + 4; sx <= W - w / 2 - 4; sx += 6) {
            var rs = { x0: sx - w / 2, y0: sy - h / 2, x1: sx + w / 2, y1: sy + h / 2 };
            if (occ.some(function (o) { return hits(rs, o); })) continue;
            var dd = Math.hypot(sx - p.x, sy - p.y);
            if (!near || dd < near[3]) near = [sx, sy, rs, dd];
          }
          if (near) best = near;
        }
        taken.push(best[2]);
        return best;
      }
      var sinks = ids.filter(function (id) { return !succ[id].length; });
      function reach(from, cut) {
        var seen = {}, q = [from];
        while (q.length) { var x = q.shift(); if (seen[x]) continue; seen[x] = 1; succ[x].forEach(function (y) { if (!cut[x + '>' + y]) q.push(y); }); }
        return seen;
      }
      var run = [], tags = [];
      function stopRuns() { run.forEach(function (a) { a.stop(); }); run = []; gtok.innerHTML = ''; }
      function travel(chain, kind, onNode, done) {
        var keys = chainKeys(chain), nodes = chainIds(chain), pts = [], marks = [0];
        keys.forEach(function (kk) { var v = LV[kk]; if (!v) return; v.pts.forEach(function (q, j) { if (j || !pts.length) pts.push(q); else pts.push(q); }); marks.push(plen(pts)); });
        if (!pts.length) return;
        var tot = plen(pts), dur = clamp(tot / (Math.max(W, H) / 1500), 900, 3200);
        var tk = E('g', null, gtok), tkIn = E('g', null, tk);
        if (kind === 'bug') picture(tkIn, 'malware', C.warn, g * 0.34);
        else { E('circle', { r: g * 0.12, fill: carry, stroke: C.white, 'stroke-width': ew * 0.8 }, tkIn); }
        var reached = 0;
        run.push(tween(dur, function (kk) {
          var d = ease(kk) * tot, q = along(pts, d);
          tk.setAttribute('transform', 'translate(' + q[0].toFixed(1) + ' ' + q[1].toFixed(1) + ')');
          while (reached < keys.length && d >= marks[reached]) {
            var lv = LV[keys[reached]];
            if (lv && kind !== 'bug') { lv.lit.style.transitionDuration = ((marks[reached + 1] - marks[reached]) / tot * dur / 1000).toFixed(2) + 's'; lv.lit.style.strokeDashoffset = 0; }
            reached++;
            if (onNode) onNode(nodes[reached - 1]);
          }
        }, function () { if (onNode) onNode(nodes[nodes.length - 1]); tk.style.transition = 'opacity .6s'; tk.style.opacity = 0; if (done) done(); }));
      }
      return {
        show: function (st, fwd) {
          stopRuns();
          tags.forEach(function (t2) { t2.parentNode.parentNode.removeChild(t2.parentNode); }); tags = [];
          var lost = {}, byFail = {}, nearCut = {};
          Object.keys(st.fail).forEach(function (id) { var R = reach(id, {}); Object.keys(R).forEach(function (x) { if (x !== id) lost[x] = byFail[x] = 1; }); });
          if (Object.keys(st.cut).length) ids.forEach(function (id) { var R = reach(id, st.cut); if (!sinks.some(function (sk) { return R[sk]; })) lost[id] = 1; });
          /* a cut leaves every thing upstream of it unable to reach the end: all are washed amber, but only the one at the cut
             wears the "!" - a rung opened at Stop is not a fault at Supply (SCMA M12 s06) */
          Object.keys(st.cut).forEach(function (k) { nearCut[k.split('>')[0]] = 1; });
          var animInf = fwd && st.bug ? chainIds(st.bug) : [];
          ids.forEach(function (id) {
            var v = TV[id], on = !!st.shown[id], f = !!st.fail[id], ls = !!lost[id] && !f, inf = !!st.inf[id];
            v.inner.style.opacity = on ? 1 : 0; v.inner.style.transform = on ? 'scale(1)' : 'scale(.55)';
            v.pic.style.filter = f ? 'grayscale(1)' : 'none';     /* a failed thing greys out; its drawing keeps full strength, so it is still seen 3 : 1 */
            v.disc.setAttribute('fill', f ? C.ghost : inf ? C.warnWash : ls ? C.amberWash : pale(v.tone, 0.86));
            ring(v.ring, st.mark[id] ? ew * 1.2 : st.at[id] ? ew * 0.9 : 0);      /* a step always shows something new: the thing it reaches is ringed */
            scaleShow(v.b.fail, f); scaleShow(v.b.alarm, ls && (!!byFail[id] || !!nearCut[id])); scaleShow(v.b.bug, inf && animInf.indexOf(id) < 0);
          });
          L.forEach(function (l) {
            var v = LV[l.key], on = st.shown[l.a] && st.shown[l.b], lit = !!st.lit[l.key], wr = !!st.wrong[l.key], cut = !!st.cut[l.key] || wr;
            v.g.style.opacity = on ? 1 : 0;
            if (v.pg) v.pg.style.opacity = on ? 1 : 0;
            v.base.setAttribute('stroke', wr ? C.warn : C.line);
            v.base.setAttribute('stroke-dasharray', cut && !wr ? ew * 1.5 + ' ' + ew * 2 : 'none');
            if (v.head) v.head.setAttribute('fill', lit && !cut ? carry : C.line);
            v.lit.style.transitionDuration = '';
            if (lit && !cut) v.lit.style.strokeDashoffset = 0;
            else instant(v.lit, function () { v.lit.style.strokeDashoffset = v.len; });
            v.lit.style.opacity = cut ? 0 : 1;
            scaleShow(v.cut, cut);
          });
          trunks.forEach(function (t) {
            var on = t.links.some(function (l) { return st.shown[l.a] && st.shown[l.b]; });
            var lit = t.links.some(function (l) { return st.lit[l.key] && !st.cut[l.key] && !st.wrong[l.key]; });
            t.g.style.opacity = on ? 1 : 0;
            t.head.setAttribute('fill', lit ? carry : C.line);
          });
          if (fwd && st.go) {
            st.go.forEach(function (c2) { chainKeys(c2).forEach(function (kk) { var v = LV[kk]; if (v) instant(v.lit, function () { v.lit.style.strokeDashoffset = v.len; }); }); });
            st.go.forEach(function (c2) { travel(c2, 'data'); });
          }
          if (animInf.length) travel(st.bug, 'bug', function (id) { if (TV[id]) scaleShow(TV[id].b.bug, true); });
          var taken = [];
          Object.keys(st.tag).forEach(function (id) {
            var v = TV[id]; if (!v) return;
            var at = placeTag(id, st.tag[id], Math.max(18, base * 0.86), taken);
            var pg = pill(gtag, at[0], at[1], st.tag[id], base * 0.86, C.amber, C.amberInk, 'tz');
            scaleShow(pg, false); tags.push(pg);
            setTimeout(function () { scaleShow(pg, true); }, fwd ? 350 : 0);
          });
        },
        // where everything sits, for the tests: each thing's circle and name, each link's points, arrowhead length and label
        geo: function () {
          return { r: r, ah: ah, nodes: ids.map(function (id) { var u = TV[id]; return { id: id, ring: box(u.p.x, u.p.y, 2 * r, 2 * r), name: u.labBox }; }),
            links: L.map(function (l) { var v = LV[l.key]; return { key: l.key, pts: v.pts, head: !!v.head, label: v.labBox || null }; }) };
        },
        stop: stopRuns
      };
    }
  };

  /* ---------- zones: places kept apart, the things in them, what crosses ---------- */
  var ZONES = {
    check: function (s) {
      var P = [], z = s.zones || [];
      if (z.length < 2 || z.length > 4) P.push(z.length + ' zones; zones hold 2 to 4');
      z.forEach(function (q) { checkName(P, 'zone ' + q.id, q.name); if ((q.things || []).length > 3) P.push('zone ' + q.id + ' has ' + q.things.length + ' things; at most 3'); (q.things || []).forEach(function (t) { checkName(P, 'zone ' + q.id, t.name); checkThing(P, 'zone ' + q.id, t.is); }); });
      (s.steps || []).forEach(function (x, i) { if (x.tag) Object.keys(x.tag).forEach(function (k) { checkName(P, 'step ' + (i + 1) + ' tag', x.tag[k], LIMIT.tag); }); });
      return P;
    },
    state: function (s, n) {
      var st = { walls: !!s.walls, bug: null, mark: {}, tag: {} };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.walls != null) st.walls = !!x.walls;
        if (i === n) { st.bug = x.bug || null; st.tag = x.tag || {}; if (x.mark) [].concat(x.mark).forEach(function (id) { st.mark[id] = 1; }); }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, Z = s.zones, nz = Z.length;
      var pad = base * 0.8, x0 = pad, x1 = W - pad, y0 = pad + (s.wall ? base * 2.1 : base * 1.2), y1 = H - pad;
      var hull = !!s.hull, ww = Math.max(12, W * 0.016), bowW = hull ? (x1 - x0) * 0.11 : 0;
      var xi0 = hull ? x0 + (x1 - x0) * 0.03 : x0, xi1 = hull ? x1 - bowW * 1.05 : x1, gap = hull ? 0 : base * 1.1;
      var zw = (xi1 - xi0 - gap * (nz - 1)) / nz, yb = hull ? y1 - (y1 - y0) * 0.04 : y1;
      var gBack = E('g', null, svg);
      fills(gBack, pad, pad, W - 2 * pad, H - 2 * pad);
      if (hull) {
        var yw = y0 + (y1 - y0) * 0.5;
        E('rect', { x: 0, y: yw, width: W, height: H - yw, fill: C.sea }, gBack);
        E('path', { d: 'M0 ' + yw + ' L' + W + ' ' + yw, stroke: C.seaLine, 'stroke-width': 3 }, gBack);
        E('path', { d: 'M' + x0 + ' ' + y0 + ' L' + (x1 - bowW * 0.15) + ' ' + (y0 - base * 0.5) + ' Q' + x1 + ' ' + (y0 - base * 0.6) + ' ' + (x1 - bowW * 0.25) + ' ' + ((y0 + y1) / 2) + ' Q' + (x1 - bowW * 0.6) + ' ' + y1 + ' ' + (x1 - bowW) + ' ' + y1 + ' L' + (x0 + (x1 - x0) * 0.04) + ' ' + y1 + ' Q' + x0 + ' ' + y1 + ' ' + x0 + ' ' + (y1 - (y1 - y0) * 0.3) + ' Z', fill: C.white, stroke: C.navy, 'stroke-width': Math.max(4, base * 0.2), 'stroke-linejoin': 'round' }, gBack);
      }
      var ZV = {}, gW = E('g', null, svg), gTag = E('g', null, svg);
      Z.forEach(function (q, i) {
        var tn = tone(q.tone, i), zx = xi0 + i * (zw + gap), v = { tone: tn, x: zx, w: zw };
        v.panel = E('rect', { x: zx + (hull ? ww * 0.6 : 0), y: y0 + (hull ? base * 0.4 : 0), width: zw - (hull ? ww * 1.2 : 0), height: yb - y0 - (hull ? base * 0.4 : 0), rx: hull ? base * 0.3 : base * 0.6, fill: pale(tn, 0.86), stroke: hull ? 'none' : tn, 'stroke-width': hull ? 0 : 3, 'class': 'tc' }, gBack);
        v.ring = E('rect', { x: zx + ww * 0.6 - 4, y: y0 + base * 0.4 - 4, width: zw - ww * 1.2 + 8, height: yb - y0 - base * 0.4 + 8, rx: base * 0.4, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gBack);
        var nameY = y0 + base * 1.55;
        pill(gBack, zx + zw / 2, nameY, q.name, Math.min(base * 0.92, fit(q.name, base * 0.92, base * 0.7, zw * 0.8, 1, 800).size), tn, C.white);
        var T = q.things || [], nt = Math.max(1, T.length), lab = base * 2.4;
        var areaTop = nameY + base * 1.2, areaH = yb - areaTop - base * 2.0;
        // side by side, or one above the other when the zone is narrow: whichever gives the larger pictures and names that fit
        var inner = zw - ww * 1.6, across = { cw: inner / nt, ch: areaH }, down = { cw: inner, ch: areaH / nt };
        [across, down].forEach(function (o) {
          o.gz = Math.min(o.cw * 0.82, o.ch - lab, H * 0.36);
          o.fits = T.every(function (t) { return !fit(t.name || '', base * 0.9, base * 0.75, o.cw * 0.84, 2, 800).over; });
        });
        var lay = nt > 1 && (!across.fits || (down.fits && down.gz > across.gz * 1.15)) ? down : across, gz = Math.max(lay.gz, base * 1.6);
        T.forEach(function (t, j) {
          var row = lay === down ? j : 0, col = lay === down ? 0 : j;
          var tx = zx + ww * 0.8 + lay.cw * (col + 0.5), ty = areaTop + lay.ch * row + (lay.ch - (gz + lab)) / 2 + gz / 2;
          var pg = E('g', { transform: 'translate(' + tx.toFixed(1) + ' ' + ty.toFixed(1) + ')' }, gBack);
          picture(pg, t.is, tn, gz);
          var f = fit(t.name || '', base * 0.9, base * 0.75, lay.cw * 0.84, 2, 800);
          text(pg, 0, gz / 2 + f.size * 1.1, f.lines, f.size, { wt: 800 });
        });
        v.bugB = badge(gTag, zx + zw - ww - base * 0.9, y0 + base * 1.55, base * 0.85, 'bug');
        ZV[q.id] = v; v.i = i;
      });
      var walls = [];
      for (var i = 1; i < nz; i++) {
        var bx = xi0 + i * (zw + gap) - gap / 2, wg = E('g', null, gW);
        E('path', { d: 'M' + bx + ' ' + (y0 + base * 0.2) + ' V' + yb, fill: 'none', stroke: C.navy, 'stroke-width': 2, 'stroke-dasharray': '3 7', opacity: 0.45, 'data-low-contrast': 'where a wall can rise: a quiet guide' }, wg);
        var brick = E('g', { 'class': 'tb' }, wg), hb = ww * 0.9, yy = y0, row = 0;
        E('rect', { x: bx - ww / 2, y: y0, width: ww, height: yb - y0, fill: C.brick, rx: 2 }, brick);
        for (yy = y0 + hb; yy < yb; yy += hb, row++) E('path', { d: 'M' + (bx - ww / 2) + ' ' + yy.toFixed(1) + ' h' + ww + (row % 2 ? ' M' + bx + ' ' + yy.toFixed(1) + ' v' + hb.toFixed(1) : ''), fill: 'none', stroke: C.warnWash, 'stroke-width': 1.6, 'data-low-contrast': 'mortar: the brick texture' }, brick);
        walls.push({ g: brick, x: bx });
      }
      var wallTag = null;
      if (s.wall && walls.length) { wallTag = pill(gW, walls[0].x, y0 - base * 1.0, s.wall, base * 0.8, C.brick, C.white, 'tz'); }
      var timers = [], stopped = null;
      return {
        show: function (st, fwd) {
          timers.forEach(clearTimeout); timers = [];
          if (stopped) { stopped.parentNode.parentNode.removeChild(stopped.parentNode); stopped = null; }
          walls.forEach(function (w) { w.g.style.transform = st.walls ? 'scaleY(1)' : 'scaleY(0)'; });
          if (wallTag) scaleShow(wallTag, st.walls);
          gTag.querySelectorAll('.n2-ztag').forEach(function (e) { e.parentNode.parentNode.removeChild(e.parentNode); });
          var hit = {};
          if (st.bug && ZV[st.bug]) {
            var i0 = ZV[st.bug].i;
            Z.forEach(function (q) { var d = Math.abs(ZV[q.id].i - i0); if (!st.walls || d === 0) hit[q.id] = d; });
          }
          Z.forEach(function (q) {
            var v = ZV[q.id], h = q.id in hit;
            ring(v.ring, st.mark[q.id] ? 6 : 0);
            function on() { v.panel.setAttribute('fill', h ? C.warnWash : pale(v.tone, 0.86)); scaleShow(v.bugB, h); }
            if (h && fwd) { v.panel.setAttribute('fill', pale(v.tone, 0.86)); scaleShow(v.bugB, false); timers.push(setTimeout(on, 250 + hit[q.id] * 650)); } else on();
          });
          if (st.bug && st.walls && ZV[st.bug]) {
            var v0 = ZV[st.bug], wx = v0.i < walls.length ? walls[v0.i].x : walls[v0.i - 1].x;
            stopped = pill(gTag, wx, (y0 + yb) / 2, s.stopped || 'Stopped', base * 0.8, C.good, C.white, 'tz');
            scaleShow(stopped, false);
            timers.push(setTimeout(function () { if (stopped) scaleShow(stopped, true); }, fwd ? 900 : 0));
          }
          Object.keys(st.tag).forEach(function (id) {
            var v = ZV[id]; if (!v) return;
            var pg = pill(gTag, v.x + v.w / 2, yb - base * 1.25, st.tag[id], Math.min(base * 0.82, fit(st.tag[id], base * 0.82, base * 0.62, v.w * 0.86, 1, 800).size), C.amber, C.amberInk, 'tz n2-ztag');
            scaleShow(pg, false); timers.push(setTimeout(function () { scaleShow(pg, true); }, fwd ? 300 : 0));
          });
        },
        stop: function () { timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- steps: a procedure, one action at a time ---------- */
  var STEPS = {
    check: function (s) {
      var P = [], S = s.steps || [];
      if (S.length < 2 || S.length > 7) P.push(S.length + ' steps; a procedure shows 2 to 7 - group the rest');
      S.forEach(function (x, i) { checkThing(P, 'step ' + (i + 1), x.is); checkName(P, 'step ' + (i + 1), x['do'], LIMIT.act); if (x.read && String(x.read).length > LIMIT.read) P.push('step ' + (i + 1) + ' reading "' + x.read + '" is too long'); });
      return P;
    },
    state: function (s, n) { return { n: n }; },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, S = s.steps, n = S.length;
      var pad = base * 0.8, rr = Math.min((W - 2 * pad) / (n * 2.5), H * 0.085, 56), railY = H - pad - rr * 1.15;
      var heroTop = pad, heroBot = railY - rr * 1.15 - base * 0.9, heroH = heroBot - heroTop, wide = W / H > 1.1;
      var gs = wide ? Math.min(heroH * 0.9, W * 0.34) : Math.min(heroH * 0.5, W * 0.6);
      var gx = wide ? pad + gs / 2 + W * 0.03 : W / 2, gy = wide ? heroTop + heroH / 2 : heroTop + gs / 2 + base * 0.3;
      var txL = wide ? gx + gs / 2 + base * 1.4 : pad, txW = wide ? W - pad - txL : W - 2 * pad;
      var cntSz = Math.max(18, base * 0.8);
      // the words beside the picture must hold the longest word of any step and the counter: if they cannot, the words go below it
      var needW = Math.max(tw('Step ' + n + ' of ' + n, cntSz, 700), Math.max.apply(null, S.map(function (x) { return Math.max.apply(null, wrap(x['do'], 18, 1, 800).map(function (l) { return tw(l, 18, 800); })); }))) + 4;
      if (wide && txW < needW) { wide = false; gs = Math.min(heroH * 0.5, W * 0.6); gx = W / 2; gy = heroTop + gs / 2 + base * 0.3; txL = pad; txW = W - 2 * pad; }
      var nameFit = function (x) { var f = fit(x['do'], base * 2.1, base * 1.3, txW, 2, 800); return f.over ? fit(x['do'], base * 2.1, 18, txW, 3, 800) : f; };
      // a strip (a figure-stage slide gives a figure about 1170 x 120): no room for words above the rail, so the picture and
      // the words take the left, one row of words under the counter, and the rail the right
      var anyRead = S.some(function (x) { return x.read; }), readSz = base * 1.15;
      var flat = W / H > 3 && H - 2 * pad < cntSz * 1.3 + 18 * 1.3 + (anyRead ? base * 2.4 : 0) + 2 * rr * 1.15 + base * 0.9;
      var ns = 18, rx0 = pad + (W - 2 * pad) / n / 2, rx1 = W - pad - (W - 2 * pad) / n / 2;
      var pillW = function (x) { return tw(x.read, readSz, 800) + base * 1.4; };
      if (flat) {
        gs = H - 2 * pad; gx = pad + gs / 2; gy = H / 2; txL = pad + gs + base * 0.9; railY = H / 2; rr = Math.min(H * 0.2, 24);
        var need = function (z) { return Math.max.apply(null, S.map(function (x) { return Math.max(tw('Step ' + n + ' of ' + n, cntSz, 700), tw(x['do'], z, 800) + (x.read ? base * 0.8 + pillW(x) : 0)); })) + 4; };
        for (ns = Math.floor(base * 1.5); ns > 18 && need(ns) > W * 0.5 - txL; ns--);
        var railL = txL + need(ns) + base * 1.6, availW = W - pad - railL;
        rr = Math.min(rr, availW / (n * 2.6)); rx0 = railL + availW / n / 2; rx1 = W - pad - availW / n / 2;
      }
      if (!wide && !flat) {      /* the picture gives way to the longest words under it, so they stay above the rail */
        var below = Math.max.apply(null, S.map(function (x) { var f = nameFit(x); return base * 0.55 + f.size + (f.lines.length - 1) * f.size * 1.13 + (x.read ? base * 2.4 : 0) + base * 0.4; }));
        gs = Math.max(base * 3, Math.min(gs, heroH - base * 1.8 - below)); gy = heroTop + gs / 2 + base * 0.3;
      }
      var heroes = [], tn = tone(s.tone || 'blue');
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      S.forEach(function (x, i) {
        var hg = E('g', { 'class': 'tr' }, svg);
        var pg = E('g', { transform: 'translate(' + gx.toFixed(1) + ' ' + gy.toFixed(1) + ')' }, hg);
        E('circle', { r: gs * 0.5, fill: pale(tone(x.tone || s.tone || 'blue'), 0.86) }, pg);
        picture(pg, x.is, tone(x.tone || s.tone || 'blue'), gs * 0.74);
        if (flat) {
          var rowH = Math.max(ns * 1.2, x.read ? base * 1.75 : 0), top = H / 2 - (cntSz * 1.45 + rowH) / 2, mid = top + cntSz * 1.45 + rowH / 2;
          text(hg, txL, top + cntSz, 'Step ' + (i + 1) + ' of ' + n, cntSz, { fill: C.sub, anchor: 'start', wt: 700 });
          text(hg, txL, mid + ns * 0.35, x['do'], ns, { fill: C.navy, anchor: 'start', wt: 800 });
          if (x.read) {
            var fx = txL + tw(x['do'], ns, 800) + base * 0.8;
            E('rect', { x: fx, y: mid - base * 0.875, width: pillW(x), height: base * 1.75, rx: base * 0.35, fill: C.navy }, hg);
            text(hg, fx + pillW(x) / 2, mid + readSz * 0.35, x.read, readSz, { fill: C.meter, wt: 800, halo: false });
          }
          heroes.push(hg);
          return;
        }
        var f = nameFit(x);
        var blockH = base * 1.2 + f.lines.length * f.size * 1.13 + (x.read ? base * 2.4 : 0);
        var ty = wide ? gy - blockH / 2 + base * 0.9 : gy + gs / 2 + base * 1.5;
        var anchor = wide ? 'start' : 'middle', ax = wide ? txL : W / 2;
        text(hg, ax, ty, 'Step ' + (i + 1) + ' of ' + n, cntSz, { fill: C.sub, anchor: anchor, wt: 700 });
        text(hg, ax, ty + base * 0.55 + f.size, f.lines, f.size, { fill: C.navy, anchor: anchor, wt: 800 });
        if (x.read) {
          var ry = ty + base * 0.55 + f.size + (f.lines.length - 1) * f.size * 1.13 + base * 1.65;
          var rw = tw(x.read, base * 1.15, 800) + base * 1.4, rx0 = wide ? txL : W / 2 - rw / 2;
          E('rect', { x: rx0, y: ry - base * 1.05, width: rw, height: base * 1.75, rx: base * 0.35, fill: C.navy }, hg);
          text(hg, rx0 + rw / 2, ry + base * 0.15, x.read, base * 1.15, { fill: C.meter, wt: 800, halo: false });
        }
        heroes.push(hg);
      });
      var x0 = rx0, x1 = rx1;
      E('path', { d: 'M' + x0 + ' ' + railY + ' H' + x1, stroke: C.ghost, 'stroke-width': rr * 0.22, 'stroke-linecap': 'round' }, svg);
      var prog = E('path', { d: 'M' + x0 + ' ' + railY + ' H' + x1, stroke: C.good, 'stroke-width': rr * 0.22, 'stroke-linecap': 'round', 'stroke-dasharray': (x1 - x0) + ' ' + (x1 - x0 + 9), 'stroke-dashoffset': x1 - x0, 'class': 'td' }, svg);
      var dots = S.map(function (x, i) {
        var cxp = x0 + (x1 - x0) * (n > 1 ? i / (n - 1) : 0.5);
        var pos = E('g', { transform: 'translate(' + cxp.toFixed(1) + ' ' + railY.toFixed(1) + ')' }, svg), gd = E('g', { 'class': 'tz' }, pos);
        var c = E('circle', { r: rr, fill: C.white, stroke: C.line, 'stroke-width': rr * 0.12, 'class': 'tc' }, gd);
        var pic = E('g', { 'class': 'tc' }, gd); picture(pic, x.is, tone(x.tone || s.tone || 'blue'), rr * 1.3);
        var ok = badge(gd, rr * 0.72, -rr * 0.72, rr * 0.42, 'ok');
        return { c: c, g: gd, pic: pic, ok: ok, x: cxp };
      });
      return {
        show: function (st, fwd) {
          // the words fade, never slide: sliding 40 px, the step going out crossed the picture and the one coming in the
          // box's edge while the deck changed step (Gas Basic M01 s11: "Airlock" over the circle, "Step 2 of 4" cut off)
          // and the step going out is gone at once while the new one fades in: two steps' words never share the place
          heroes.forEach(function (hg, i) { hg.style.transition = i === st.n ? '' : 'none'; hg.style.opacity = i === st.n ? 1 : 0; hg.style.transform = ''; });
          prog.style.strokeDashoffset = (x1 - x0) * (1 - (n > 1 ? st.n / (n - 1) : 1));
          dots.forEach(function (d, i) {
            var done = i < st.n, cur = i === st.n;
            d.c.setAttribute('stroke', cur ? C.ring : done ? C.good : C.line);
            d.c.setAttribute('stroke-width', cur ? rr * 0.24 : rr * 0.12);
            d.c.setAttribute('fill', done ? C.goodWash : C.white);
            d.pic.style.opacity = i > st.n ? 0.4 : 1;
            d.g.style.transform = cur ? 'scale(1.14)' : 'scale(1)';
            scaleShow(d.ok, done);
          });
        }
      };
    }
  };

  /* ---------- options: two or three choices, rated, raced ---------- */
  var OPTIONS = {
    check: function (s) {
      var P = [], O = s.options || [], Q = s.qualities || [];
      if (O.length < 2 || O.length > 3) P.push(O.length + ' options; 2 or 3');
      if (Q.length < 1 || Q.length > 3) P.push(Q.length + ' qualities; 1 to 3');
      O.forEach(function (o, i) { checkName(P, 'option ' + (i + 1), o.name); checkThing(P, 'option ' + (i + 1), o.is); });
      Q.forEach(function (q, i) { checkName(P, 'quality ' + (i + 1), q.name, 2); (q.values || []).forEach(function (v) { if (v < 0 || v > 3) P.push('quality ' + q.name + ': a value is 0 to 3'); }); (q.words || []).forEach(function (w) { checkName(P, 'quality ' + q.name, w, LIMIT.words); }); });
      return P;
    },
    state: function (s, n) {
      var st = { show: s.qualities.length, race: null, pick: null, tag: {} }, any = s.steps.some(function (x) { return x.show != null; });
      if (any) st.show = 0;
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.show != null) st.show = Math.max(st.show, x.show);
        if (i === n) { st.race = x.race != null ? x.race : null; st.pick = x.pick != null ? x.pick : null; st.tag = x.tag || {}; }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, O = s.options, Q = s.qualities, nO = O.length, nQ = Q.length;
      var pad = base * 0.8, qs = base * 0.95, cs = Math.max(18, base * 0.62);   // "more is better" under each quality: the 18 px floor
      var better = function (q) { return q.low ? 'less is better' : 'more is better'; };
      var ws = Math.max(18, base * 0.86);      // a quality's word under the pips: never below the 18 px floor
      var Lw = Math.min(W * 0.3, Math.max.apply(null, Q.map(function (q) { return Math.min(Math.max(tw(q.name, qs, 800), tw(better(q), cs, 700)), W * 0.26); })) + base);
      // the widest piece of any option name or quality word must fit a column; if not, the quality names go above their rows
      var piece = function (w) { return Math.max.apply(null, wrap(w, 18, 1, 800).map(function (l) { return tw(l, 18, 800); })); };
      var needCol = Math.max.apply(null, O.map(function (o) { return piece(o.name); }).concat(Q.reduce(function (a, q) { return a.concat((q.words || []).map(function (w) { return tw(w, ws, 800); })); }, []))) + base * 0.5;
      var stacked = (W - 2 * pad - Lw) / nO < needCol;
      if (stacked) Lw = 0;
      var colW = (W - 2 * pad - Lw) / nO, gh = Math.min(colW * 0.5, H * 0.24);
      var nf = O.map(function (o) { return fit(o.name, base, base * 0.8, colW * 0.96, 2, 800); }), nl = Math.max.apply(null, nf.map(function (f) { return f.lines.length; })), nsz = Math.min.apply(null, nf.map(function (f) { return f.size; }));
      var labH = stacked ? base * 1.5 : 0, minRow = labH + base * 3.6 + (ws - 18);
      var avail = H - pad - (pad + gh + base * 1.15 + (nl - 1) * nsz * 1.13 + base * 1.1);
      if (avail < minRow * nQ) { gh = Math.max(base * 2.5, gh - (minRow * nQ - avail)); }
      var nameY = pad + gh + base * 1.15, rowsTop = nameY + (nl - 1) * nsz * 1.13 + base * 1.1, rowH = (H - pad - rowsTop) / nQ;
      var colX = O.map(function (o, i) { return pad + Lw + colW * (i + 0.5); });
      var PK = [];
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      O.forEach(function (o, i) {
        var tn = tone(o.tone, i), pos = E('g', { transform: 'translate(' + colX[i].toFixed(1) + ' ' + (pad + gh / 2).toFixed(1) + ')' }, svg);
        E('circle', { r: gh * 0.5, fill: pale(tn, 0.86) }, pos); picture(pos, o.is, tn, gh * 0.82);
        text(svg, colX[i], nameY, nf[i].lines, nf[i].size, { wt: 800 });
        PK.push(E('rect', { x: colX[i] - colW * 0.47, y: pad - base * 0.3, width: colW * 0.94, height: H - pad * 2 + base * 0.6, rx: base * 0.6, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, svg));
      });
      var rows = Q.map(function (q, qi) {
        var cy = rowsTop + rowH * (qi + 0.5) + labH / 2, rg = E('g', { 'class': 'tc' }, svg), rv = { g: rg, cells: [], cy: cy };
        E('path', { d: 'M' + pad + ' ' + (rowsTop + rowH * qi).toFixed(1) + ' H' + (W - pad), stroke: C.ghost, 'stroke-width': 2 }, rg);
        if (stacked) {
          var ly = rowsTop + rowH * qi + labH * 0.7;
          text(rg, pad, ly, fit(q.name, qs, 18, (W - 2 * pad) * 0.45, 1, 800).lines, fit(q.name, qs, 18, (W - 2 * pad) * 0.45, 1, 800).size, { anchor: 'start', wt: 800, fill: C.navy });
          text(rg, W - pad, ly, better(q), cs, { anchor: 'end', wt: 700, fill: C.sub });
        } else {
          var f = fit(q.name, qs, base * 0.75, Lw - base * 0.6, 2, 800);
          text(rg, pad, cy - base * 0.3 - (f.lines.length - 1) * f.size * 0.56, f.lines, f.size, { anchor: 'start', wt: 800, fill: C.navy });
          text(rg, pad, cy + base * 1.0 + (f.lines.length - 1) * f.size * 0.5, better(q), cs, { anchor: 'start', wt: 700, fill: C.sub });
        }
        // pips always mean "better": a quality where low is good is filled the other way round
        var good = q.values.map(function (v) { return q.low ? 4 - v : v; });
        var pw = Math.min(colW * 0.17, rowH * 0.42), ph = pw * 0.62, gp = pw * 0.22, hasW = q.words && q.words.length;
        O.forEach(function (o, i) {
          var tn = tone(o.tone, i), cg = E('g', { 'class': 'tc' }, rg), py = cy - (hasW ? base * 0.5 : 0) - ph / 2, cell = { g: cg, pips: [] };
          for (var k = 0; k < 3; k++) cell.pips.push(E('rect', { x: colX[i] - (3 * pw + 2 * gp) / 2 + k * (pw + gp), y: py, width: pw, height: ph, rx: ph * 0.3, fill: k < good[i] ? tn : C.ghost, 'class': 'tc' }, cg));
          if (hasW && q.words[i]) text(cg, colX[i], py + ph + base * 1.1, q.words[i], ws, { fill: C.ink, wt: 800 });
          var trk = E('g', { 'class': 'tc' }, rg), tx0 = colX[i] - colW * 0.38, tx1 = colX[i] + colW * 0.38;
          E('path', { d: 'M' + tx0 + ' ' + cy + ' H' + tx1, stroke: pale(tn, 0.5), 'stroke-width': base * 0.3, 'stroke-linecap': 'round' }, trk);
          E('path', { d: 'M' + tx1 + ' ' + (cy - base * 0.6) + ' V' + (cy + base * 0.6), stroke: C.navy, 'stroke-width': 3 }, trk);
          var dot = E('circle', { cx: tx0, cy: cy, r: base * 0.45, fill: tn, stroke: C.white, 'stroke-width': 3 }, trk);
          trk.style.opacity = 0;
          cell.trk = trk; cell.dot = dot; cell.tx0 = tx0; cell.tx1 = tx1;
          rv.cells.push(cell);
        });
        return rv;
      });
      var runs = [], tagG = E('g', null, svg);
      return {
        show: function (st, fwd) {
          runs.forEach(function (r2) { r2.stop(); }); runs = []; tagG.innerHTML = '';
          rows.forEach(function (rv, qi) {
            rv.g.style.opacity = qi < st.show ? 1 : 0.28;
            var racing = st.race === qi;
            rv.cells.forEach(function (c, i) {
              c.pips.forEach(function (p) { p.style.opacity = racing ? 0 : 1; });
              c.g.style.opacity = racing ? 0 : 1;
              c.trk.style.opacity = racing ? 1 : 0;
              c.dot.setAttribute('cx', c.tx0);
              if (racing) {
                var q = Q[qi], v = q.values[i], dur = 500 + 1100 * (q.low ? v : 3 - v + 1);
                (function (cc, d0) { runs.push(tween(fwd ? d0 : 0, function (k) { cc.dot.setAttribute('cx', (cc.tx0 + (cc.tx1 - cc.tx0) * ease(k)).toFixed(1)); })); })(c, dur);
              }
            });
          });
          PK.forEach(function (r2, i) { ring(r2, st.pick === i ? 6 : 0); });
          Object.keys(st.tag).forEach(function (k) {
            var i = +k; if (!(i >= 0 && i < nO)) return;
            var pg = pill(tagG, colX[i], H - pad - base * 0.2, st.tag[k], base * 0.82, C.amber, C.amberInk, 'tz');
            scaleShow(pg, false); setTimeout(function () { scaleShow(pg, true); }, fwd ? 300 : 0);
          });
        },
        stop: function () { runs.forEach(function (r2) { r2.stop(); }); }
      };
    }
  };

  /* ---------- amounts: numbers that change, the change measured by code ---------- */
  function whole(v) { return v.every(function (x) { return x === Math.round(x); }); }
  function nice(a, b, n, steady) {
    var span = b - a || 1, step = Math.pow(10, Math.floor(Math.log10(span / n))), m = span / n / step;
    step *= m > 5 ? 10 : m > 2 ? 5 : m > 1 ? 2 : 1;
    if (steady && step < 1) step = 1;
    var lo = Math.floor(a / step) * step, hi = Math.ceil(b / step) * step, t = [];
    for (var v = lo; v <= hi + step * 0.01; v += step) t.push(+v.toFixed(6));
    return { lo: lo, hi: hi, step: step, ticks: t };
  }
  /* decimals the ticks need: as many as the step does (a step of 0.5 is "0.5", never "1"), never fewer than the spec's own */
  function stepDec(step, given) {
    var d = 0;
    while (d < 4 && Math.abs(step * Math.pow(10, d) - Math.round(step * Math.pow(10, d))) > 1e-6) d++;
    return Math.max(given || 0, d);
  }
  /* decimals a reading needs: the ticks', and as many as the data's own values carry (to 3) */
  function readDec(vals, dec) {
    var d = dec;
    vals.forEach(function (v) { var k = dec; while (k < 3 && Math.abs(v * Math.pow(10, k) - Math.round(v * Math.pow(10, k))) > 1e-6) k++; d = Math.max(d, k); });
    return d;
  }
  /* a number as shown: a value that is not zero never reads as "0" (0.4 s with no decimals) - decimals are added until it does not */
  function fmtVal(v, dec) {
    var t = v.toFixed(dec);
    for (var k = dec + 1; +t === 0 && Math.abs(v) > 1e-9 && k <= 4; k++) t = v.toFixed(k);
    return t;
  }
  var AMOUNTS = {
    check: function (s) {
      var P = [], S = s.series || [];
      if (S.length < 1 || S.length > 3) P.push(S.length + ' series; 1 to 3');
      S.forEach(function (q) { checkName(P, 'series', q.name); if ((q.pts || []).length < 2 || q.pts.length > 24) P.push('series ' + q.name + ': 2 to 24 points'); });
      if (s.scale && s.scale.bands && s.scale.bands.length > 5) P.push('a scale has at most 5 bands');
      (s.steps || []).forEach(function (x, i) { if (x.tag) checkName(P, 'step ' + (i + 1) + ' tag', x.tag, LIMIT.tag); });
      return P;
    },
    state: function (s, n) {
      var xs = []; s.series.forEach(function (q) { q.pts.forEach(function (p) { xs.push(p[0]); }); });
      var st = { upto: Math.max.apply(null, xs), span: null, tag: null };
      for (var i = 0; i <= n && i < s.steps.length; i++) { var x = s.steps[i]; if (x.upto != null) st.upto = x.upto; if (i === n) { st.span = x.span || null; st.tag = x.tag || null; } }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, S = s.series;
      var xs = [], ys = []; S.forEach(function (q) { q.pts.forEach(function (p) { xs.push(p[0]); ys.push(p[1]); }); });
      if (s.limit) ys.push(s.limit.value);
      var wx = whole(xs), X = nice(Math.min.apply(null, xs), Math.max.apply(null, xs), 6, wx), Y = nice(Math.min.apply(null, ys), Math.max.apply(null, ys), 5, whole(ys));
      X.lo = Math.min.apply(null, xs); X.hi = Math.max.apply(null, xs);
      var pad = base * 0.8, tick = Math.max(18, base * 0.82), dec = stepDec(Y.step, s.y && s.y.decimals), rdec = readDec(ys, dec);
      var yl = Math.max.apply(null, Y.ticks.map(function (v) { return tw(v.toFixed(dec), tick, 700); }));
      var twoLines = W < 460, spanRoom = s.steps.some(function (x) { return x.span; }) ? (twoLines ? Math.max(tw('−00 ' + ((s.y && s.y.unit) || ''), base * 1.15, 900), tw('in 00 ' + ((s.x && s.x.unit) || ''), base * 1.15, 900)) : tw('−00 ' + ((s.y && s.y.unit) || '') + ' in 00 ' + ((s.x && s.x.unit) || ''), base * 1.15, 900)) + base * 1.2 : base * 0.6;
      var top = pad + base * 4.1, left = pad + yl + base * 1.3, right = W - pad - spanRoom, bottom = H - pad - base * 2.5;
      function px(x) { return left + (x - X.lo) / (X.hi - X.lo) * (right - left); }
      function py(y) { return bottom - (y - Y.lo) / (Y.hi - Y.lo) * (bottom - top); }
      var gGrid = E('g', null, svg);
      fills(gGrid, pad, pad, W - 2 * pad, H - 2 * pad);
      var pillUp = false, lsz = Math.max(18, base * 0.8), lw = s.limit ? tw(s.limit.name, lsz, 800) : 0, ly0 = s.limit ? py(s.limit.value) : 0, ltop = ly0 - base * 0.7 - lsz, lbot = ly0 - base * 0.3;
      var gridP = [];
      Y.ticks.forEach(function (v) { gridP.push([py(v), E('path', { d: 'M' + left + ' ' + py(v).toFixed(1) + ' H' + right, stroke: C.ghost, 'stroke-width': 2 }, gGrid)]); text(gGrid, left - base * 1.0, py(v) + tick * 0.35, v.toFixed(dec), tick, { anchor: 'end', fill: C.sub, wt: 700 }); });
      var xt = nice(X.lo, X.hi, 6, wx).ticks.filter(function (v) { return v >= X.lo && v <= X.hi; }), xEnd = -1e9;
      xt = xt.filter(function (v) { var w = tw(String(v), tick, 700), x0 = px(v) - w / 2; if (x0 < xEnd + tick * 0.6) return false; xEnd = px(v) + w / 2; return true; });
      xt.forEach(function (v) { text(gGrid, px(v), bottom + tick * 1.35, String(v), tick, { fill: C.sub, wt: 700 }); });
      E('path', { d: 'M' + left + ' ' + top + ' V' + bottom + ' H' + right, stroke: C.navy, 'stroke-width': 3, fill: 'none' }, gGrid);
      var xnTxt = s.x && s.x.name ? s.x.name + (s.x.unit ? ' (' + s.x.unit + ')' : '') : '', xnSz = Math.max(18, base * 0.82), xn = xnTxt ? text(gGrid, (left + right) / 2, H - pad, xnTxt, xnSz, { fill: C.sub, wt: 700 }) : null;
      if (s.limit) {
        E('path', { d: 'M' + left + ' ' + py(s.limit.value).toFixed(1) + ' H' + right, stroke: C.warn, 'stroke-width': 3, 'stroke-dasharray': '10 8' }, gGrid);
        var tagHit = function (x0, x1) {
          return s.steps.some(function (st) {
            if (!st.tag || st.upto == null) return false;
            var p = S[0].pts, yy = p[p.length - 1][1];
            for (var i = 1; i < p.length; i++) if (st.upto <= p[i][0]) { yy = p[i - 1][1] + (p[i][1] - p[i - 1][1]) * (st.upto - p[i - 1][0]) / (p[i][0] - p[i - 1][0] || 1); break; }
            var gw = tw(st.tag, Math.max(18, base * 0.86), 800) + base * 1.1, gx = clamp(px(st.upto) - (st.span ? gw * 0.5 + base * 0.4 : gw * 0.35), left + gw / 2, W - pad - gw / 2), gy = pillUp ? Math.max(py(yy) - base * 1.8, top + base * 0.9) : Math.min(py(yy) + base * 1.8, bottom - base * 0.9);
            return gx + gw / 2 > x0 - 8 && gx - gw / 2 < x1 + 8 && gy + base * 0.9 > ltop - 4 && gy - base * 0.9 < lbot + 4;
          });
        };
        var onLine = function (x0, x1) {
          if (tagHit(x0, x1)) return true;
          return S.some(function (q) {
            for (var i = 1; i < q.pts.length; i++) for (var k = 0; k <= 40; k++) {
              var a = q.pts[i - 1], b = q.pts[i], x = px(a[0] + (b[0] - a[0]) * k / 40), y = py(a[1] + (b[1] - a[1]) * k / 40);
              var mg = Math.max(8, base * 0.5);          /* the moving point's circle is as wide as this */
              if (x > x0 - mg && x < x1 + mg && y > ltop - mg && y < lbot + mg) return true;
            }
            return false;
          });
        };
        var room = right - left - base * 0.8 >= lw;
        var rightFree = function () { return room && !onLine(right - lw, right); }, leftFree = function () { return room && !onLine(left + base * 0.4, left + base * 0.4 + lw); };
        if (!rightFree() && !leftFree()) { pillUp = true; if (!rightFree() && !leftFree()) pillUp = false; }
        if (rightFree() || leftFree()) {
          var atRight = rightFree();
          gridP.forEach(function (g) { if (g[0] > ltop - 4 && g[0] < lbot + 4) g[1].remove(); });
          text(gGrid, atRight ? right : left + base * 0.4, ly0 - base * 0.7, s.limit.name, lsz, { anchor: atRight ? 'end' : 'start', fill: C.warn, wt: 800 });
        } else {
          /* no free place on the plot: the limit is named on the axis line below, in its own colour */
          var lgx = W - pad, lgy = H - pad;
          E('path', { d: 'M' + (lgx - lw - base * 2.1) + ' ' + (lgy - lsz * 0.3) + ' h' + base * 1.6, stroke: C.warn, 'stroke-width': 3, 'stroke-dasharray': '6 5' }, gGrid);
          text(gGrid, lgx, lgy, s.limit.name, lsz, { anchor: 'end', fill: C.warn, wt: 800 });
          if (xn && (left + right) / 2 + tw(xnTxt, xnSz, 700) / 2 > lgx - lw - base * 2.3) { xn.setAttribute('x', pad); xn.setAttribute('text-anchor', 'start'); xn.firstChild.setAttribute('x', pad); }
        }
      }
      var clipId = 'n2c' + Math.random().toString(36).slice(2, 8), defs = E('defs', null, svg), cp = E('clipPath', { id: clipId }, defs);
      var clipR = E('rect', { x: 0, y: 0, width: px(X.hi) + base, height: H }, cp);
      var gS = E('g', { 'clip-path': 'url(#' + clipId + ')' }, svg);
      S.forEach(function (q, i) { E('path', { d: dPath(q.pts.map(function (p) { return [px(p[0]), py(p[1])]; }), 0), fill: 'none', stroke: tone(q.tone, i), 'stroke-width': Math.max(5, base * 0.22), 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, gS); });
      var main = S[0], mt = tone(main.tone, 0);
      function yAt(x) { var p = main.pts; for (var i = 1; i < p.length; i++) if (x <= p[i][0]) { var k = (x - p[i - 1][0]) / (p[i][0] - p[i - 1][0] || 1); return p[i - 1][1] + (p[i][1] - p[i - 1][1]) * k; } return p[p.length - 1][1]; }
      var tip = E('circle', { r: base * 0.42, fill: mt, stroke: C.white, 'stroke-width': 4 }, svg);
      var unit = s.y && s.y.unit ? ' ' + s.y.unit : '';
      var readName = text(svg, pad, pad + base * 0.85, (s.y && s.y.name) || main.name, Math.max(18, base * 0.8), { anchor: 'start', fill: C.sub, wt: 700 });
      var read = text(svg, pad, pad + base * 2.75, '', base * 1.75, { anchor: 'start', fill: C.navy, wt: 900 });
      var sc = null;
      if (s.scale) {
        var B = s.scale.bands, sx0 = Math.max(W * 0.36, pad + tw('0000 hPa', base * 1.75, 900) + base), sx1 = W - pad, sy = pad + base * 1.45, sh = base * 1.45, segW = (sx1 - sx0) / B.length;
        sc = { g: E('g', null, svg), x0: sx0, segW: segW, B: B };
        text(sc.g, sx0, pad + base * 0.6, s.scale.name, Math.max(18, base * 0.75), { anchor: 'start', fill: C.sub, wt: 700 });
        var cols = [C.good, tok('--fig-scale-2', '#8DB33A'), C.amber, TONES.orange, C.warn];
        if (B.some(function (b) { return wrap(b.name, 18, segW - 8, 800).length > 1; })) sh = base * 2.3;
        B.forEach(function (b, i) {
          E('rect', { x: sx0 + i * segW + 1, y: sy, width: segW - 2, height: sh, rx: 4, fill: b.tone ? tone(b.tone) : cols[Math.round(i * (cols.length - 1) / Math.max(1, B.length - 1))] }, sc.g);
          var f = fit(b.name, base * 0.85, base * 0.62, segW - 8, sh > base * 2 ? 2 : 1, 800);
          text(sc.g, sx0 + (i + 0.5) * segW, sy + sh / 2 - (f.lines.length - 1) * f.size * 0.565 + f.size * 0.36, f.lines, f.size, { fill: inkOn(b.tone ? tone(b.tone) : cols[Math.round(i * (cols.length - 1) / Math.max(1, B.length - 1))]), wt: 800, halo: false });
        });
        sc.ptr = E('path', { d: 'M0 0 l-' + base * 0.5 + ' -' + base * 0.7 + ' h' + base + ' z', fill: C.navy, transform: 'translate(' + sx0 + ' ' + sy + ')' }, sc.g);
        sc.sy = sy; sc.g.style.opacity = 0.35; sc.g.setAttribute('class', 'tc');
      }
      var gSpan = E('g', null, svg), cur = null, run = null, tagT = null;
      function place(u) {
        clipR.setAttribute('width', Math.max(0, px(u) - 0 + base * 0.1).toFixed(1));
        var y = yAt(u); tip.setAttribute('cx', px(u).toFixed(1)); tip.setAttribute('cy', py(y).toFixed(1));
        setText(read, fmtVal(y, rdec) + unit);
      }
      return {
        show: function (st, fwd) {
          if (run) run.stop();
          gSpan.innerHTML = '';
          var from = cur == null ? st.upto : cur;
          cur = st.upto;
          run = tween(fwd && from < st.upto ? 1600 : 0, function (k) { place(from + (st.upto - from) * ease(k)); }, function () {
            var spanBox = null;
            if (st.span) {
              var a = st.span[0], b = st.span[1], ya = yAt(a), yb = yAt(b), d = yb - ya;
              var g2 = E('g', { 'class': 'tz' }, gSpan);
              E('path', { d: 'M' + px(a) + ' ' + py(ya) + ' H' + px(b), stroke: C.navy, 'stroke-width': 2.5, 'stroke-dasharray': '6 6' }, g2);
              E('path', { d: 'M' + px(b) + ' ' + py(ya) + ' V' + (py(yb) + (d < 0 ? -base * 0.5 : base * 0.5)), stroke: C.warn, 'stroke-width': base * 0.28, 'stroke-linecap': 'round' }, g2);
              var ah = base * 0.6, yy = py(yb), dir = d < 0 ? 1 : -1;
              E('path', { d: 'M' + (px(b) - ah) + ' ' + (yy - dir * ah * 1.1) + ' L' + px(b) + ' ' + yy + ' L' + (px(b) + ah) + ' ' + (yy - dir * ah * 1.1) + ' Z', fill: C.warn }, g2);
              var lb1 = (d > 0 ? '+' : '−') + fmtVal(Math.abs(d), rdec) + unit, lb2 = 'in ' + (b - a) + (s.x && s.x.unit ? ' ' + s.x.unit : ''), lbl = twoLines ? [lb1, lb2] : [lb1 + ' ' + lb2];
              text(g2, px(b) + base * 0.7, (py(ya) + py(yb)) / 2 + base * 0.4 - (lbl.length - 1) * base * 0.55, lbl, base * 1.15, { anchor: 'start', fill: C.warn, wt: 900 });
              spanBox = { x0: px(b) + base * 0.7, x1: px(b) + base * 0.7 + Math.max.apply(null, lbl.map(function (l) { return tw(l, base * 1.15, 900); })), y0: (py(ya) + py(yb)) / 2 + base * 0.4 - (lbl.length - 1) * base * 0.55 - base * 1.15, y1: (py(ya) + py(yb)) / 2 + base * 0.4 + (lbl.length - 1) * base * 0.6 + base * 0.3 };
              scaleShow(g2, false); setTimeout(function () { scaleShow(g2, true); }, 30);
              if (sc) {
                var m = Math.abs(d), idx = 0; while (idx < sc.B.length - 1 && m > sc.B[idx].to) idx++;
                var lo = idx ? sc.B[idx - 1].to : 0, hi = sc.B[idx].to, kk = hi > lo ? clamp((m - lo) / (hi - lo), 0.1, 0.9) : 0.5;
                sc.g.style.opacity = 1;
                sc.ptr.setAttribute('transform', 'translate(' + (sc.x0 + (idx + kk) * sc.segW).toFixed(1) + ' ' + sc.sy + ')');
              }
            } else if (sc) sc.g.style.opacity = 0.35;
            if (st.tag) {
              var tgw = tw(st.tag, Math.max(18, base * 0.86), 800) + base * 1.1, ty0 = py(yAt(st.upto));
              var tgx = Math.min(W - pad - tgw / 2, clamp(px(st.upto) - (st.span ? tgw * 0.5 + base * 0.4 : tgw * 0.35), left + tgw / 2, W - pad - tgw / 2)), tgy = [Math.min(ty0 + base * 1.8, bottom - base * 0.9), Math.max(ty0 - base * 1.8, top + base * 0.9)];
              if (pillUp) tgy.reverse();
              var tgh = Math.max(18, base * 0.86) * 0.8, clear = function (y) { return !spanBox || tgx + tgw / 2 < spanBox.x0 - 6 || tgx - tgw / 2 > spanBox.x1 + 6 || y + tgh < spanBox.y0 - 4 || y - tgh > spanBox.y1 + 4; };
              tgy.push(top + base * 0.9, (top + bottom) / 2);
              var pick = tgy.filter(clear)[0];
              var pg = pill(gSpan, tgx, pick == null ? tgy[0] : pick, st.tag, base * 0.86, C.amber, C.amberInk, 'tz');
              scaleShow(pg, false); setTimeout(function () { scaleShow(pg, true); }, 30);
            }
          });
        },
        stop: function () { if (run) run.stop(); }
      };
    }
  };

  /* ---------- scenes: one real system a module tells its story on ---------- */
  var SCENES = {};
  SCENES.pump_line = {
    check: function (s) {
      var P = [];
      checkName(P, 'from', s.from && s.from.name); checkName(P, 'to', s.to && s.to.name);
      (s.parts || []).forEach(function (p) { if (['filter', 'pump', 'gauge', 'valve'].indexOf(p) < 0) P.push('pump_line has no part "' + p + '" (filter, pump, gauge, valve)'); });
      (s.steps || []).forEach(function (x, i) { if (x.tag) Object.keys(x.tag).forEach(function (k) { checkName(P, 'step ' + (i + 1) + ' tag', x.tag[k], LIMIT.tag); }); });
      return P;
    },
    state: function (s, n) {
      var st = { pump: false, valve: false, a: s.from.level, b: s.to.level, tag: {} };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.pump != null) st.pump = x.pump === 'on' || x.pump === true;
        if (x.valve != null) st.valve = x.valve === 'open' || x.valve === true;
        var flow = st.pump && st.valve, mv = s.transfer || 0.25;
        if (flow && i > 0) { var d = Math.min(mv, st.a - 0.08); st.a -= d; st.b = Math.min(0.95, st.b + d); }
        if (i === n) st.tag = x.tag || {};
      }
      st.flow = st.pump && st.valve;
      st.p = !st.pump ? 0.04 : st.valve ? 0.55 : 0.93;
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg;
      var pad = base * 0.8, tankW = W * 0.14, pr = clamp(H * 0.042, 10, 26);
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var yLow = H - pad - (pr * 2.25 + base * 4.1), tankH = Math.min(H * 0.6, yLow - pad - base * 2.4), tB = yLow + tankH * 0.14, tT = tB - tankH;
      var Lx = pad, Rx = W - pad - tankW, yHigh = tT + tankH * 0.18, riseX = Rx - pr * 2.4;
      var oil = s.liquid === 'water' ? C.water : C.oil, oilHi = s.liquid === 'water' ? C.waterHi : C.oilHi;
      function tank(x, t) {
        var g = E('g', null, svg), clip = 'n2t' + Math.random().toString(36).slice(2, 7), defs = E('defs', null, g), cp = E('clipPath', { id: clip }, defs);
        E('rect', { x: x, y: tT, width: tankW, height: tankH, rx: base * 0.4 }, cp);
        E('rect', { x: x, y: tT, width: tankW, height: tankH, rx: base * 0.4, fill: C.soft }, g);
        var liq = E('rect', { x: x, y: tT, width: tankW, height: tankH, fill: oil, 'clip-path': 'url(#' + clip + ')', 'class': 'tb' }, g);
        for (var k = 1; k < 4; k++) E('path', { d: 'M' + (x + tankW - base * 0.7) + ' ' + (tT + tankH * k / 4) + ' h' + base * 0.5, fill: 'none', stroke: C.navy, 'stroke-width': 2, opacity: 0.5, 'data-low-contrast': 'level ticks: the liquid shows the level' }, g);
        E('rect', { x: x, y: tT, width: tankW, height: tankH, rx: base * 0.4, fill: 'none', stroke: C.navy, 'stroke-width': Math.max(4, base * 0.18) }, g);
        var f = fit(t.name, base * 0.95, base * 0.7, tankW + 2 * pad - 8, 2, 800);     /* never past the frame's edge */
        text(g, x + tankW / 2, tB + base * 1.3, f.lines, f.size, { wt: 800 });
        return liq;
      }
      var pts = [[Lx + tankW, yLow], [riseX, yLow], [riseX, yHigh], [Rx, yHigh]], dd = dPath(pts, pr * 1.4);
      var pipe = E('g', { 'data-picture': 'pipe' }, svg);     /* a pipe is seen by its navy wall; the oil and its flow are inside */
      E('path', { d: dd, fill: 'none', stroke: C.navy, 'stroke-width': pr + 9, 'stroke-linejoin': 'round' }, pipe);
      E('path', { d: dd, fill: 'none', stroke: oil, 'stroke-width': pr, 'stroke-linejoin': 'round' }, pipe);
      var per = pr * 2.6, streak = E('path', { d: dd, fill: 'none', stroke: oilHi, 'stroke-width': pr * 0.36, 'stroke-linecap': 'round', 'stroke-dasharray': (pr * 0.9).toFixed(1) + ' ' + (per - pr * 0.9).toFixed(1), 'class': 'tc' }, pipe);
      var flowA = streak.animate ? streak.animate([{ strokeDashoffset: 0 }, { strokeDashoffset: -per }], { duration: 380, iterations: Infinity }) : null;
      if (flowA) flowA.pause();
      var liqA = tank(Lx, s.from), liqB = tank(Rx, s.to);
      [[Lx + tankW, yLow], [Rx, yHigh]].forEach(function (q) { E('rect', { x: q[0] - 4, y: q[1] - pr * 0.95, width: 8, height: pr * 1.9, fill: C.navy, stroke: C.ghost, 'stroke-width': 1.5, rx: 2 }, svg); });   /* a flange: seen on the oil too */
      var parts = s.parts || ['pump', 'valve'], run0 = Lx + tankW + pr * 2, run1 = riseX - pr * 2.2, V = {};
      var labY = yLow + pr * 2.25 + base * 0.95, slot = (run1 - run0) / Math.max(1, parts.length), stateY = labY + base * 2.3;
      var stSize = Math.max(base * 0.7, 18), stW = tw('Stopped', stSize, 800) + stSize * 1.2, stN = 0;
      var stIdx = parts.map(function (p, i) { return p === 'pump' || p === 'valve' ? i : -1; }).filter(function (i) { return i >= 0; });
      var stGap = stIdx.length > 1 ? Math.max(0, stW + 8 - slot * (stIdx[1] - stIdx[0])) : 0;
      function stateX(x) { var d = stGap / 2 * (stN++ % 2 ? 1 : -1); return clamp(x + d, pad + stW / 2, W - pad - stW / 2); }     /* state words too wide for their slots are pushed apart */
      parts.forEach(function (p, i) {
        var x = run0 + (run1 - run0) * (parts.length > 1 ? (i + 0.5) / parts.length : 0.5), g = E('g', null, svg), nm;
        if (p === 'pump') {
          var rp = pr * 2.1, tn = tone(s.tone || 'slate');
          E('rect', { x: x - pr * 1.3, y: yLow - rp - pr * 2.6, width: pr * 2.6, height: pr * 2.2, rx: 4, fill: C.navy }, g);
          for (var k = 0; k < 4; k++) E('path', { d: 'M' + (x - pr * 1.1) + ' ' + (yLow - rp - pr * 2.2 + k * pr * 0.5) + ' h' + pr * 2.2, stroke: C.lineSoft, 'stroke-width': 2 }, g);
          E('rect', { x: x - pr * 0.25, y: yLow - rp - pr * 0.45, width: pr * 0.5, height: pr * 0.6, fill: C.navy }, g);
          E('circle', { cx: x, cy: yLow, r: rp, fill: tn, stroke: C.navy, 'stroke-width': 4 }, g);
          E('circle', { cx: x, cy: yLow, r: rp * 0.66, fill: C.white }, g);
          var imp = E('g', null, g);
          for (k = 0; k < 6; k++) E('path', { transform: 'rotate(' + k * 60 + ' ' + x + ' ' + yLow + ')', d: 'M' + x + ' ' + yLow + ' q' + rp * 0.3 + ' ' + (-rp * 0.2) + ' ' + rp * 0.18 + ' ' + (-rp * 0.6), fill: 'none', stroke: C.navy, 'stroke-width': Math.max(3, pr * 0.2), 'stroke-linecap': 'round' }, imp);
          E('circle', { cx: x, cy: yLow, r: rp * 0.12, fill: C.navy }, imp);
          imp.style.transformBox = 'view-box'; imp.style.transformOrigin = x + 'px ' + yLow + 'px';
          V.spin = imp.animate ? imp.animate([{ transform: 'rotate(0deg)' }, { transform: 'rotate(360deg)' }], { duration: 650, iterations: Infinity }) : null;
          if (V.spin) V.spin.pause();
          nm = s.names && s.names.pump || 'Pump';
          V.pumpState = pill(svg, stateX(x), stateY, 'Stopped', base * 0.7, C.ghost, C.navy);
          V.pumpAt = [x, yLow - rp - pr * 2.6 - base * 1.1];
        } else if (p === 'filter') {
          E('rect', { x: x - pr * 1.1, y: yLow - pr * 2.2, width: pr * 2.2, height: pr * 3.4, rx: pr * 0.5, fill: tone('slate'), stroke: C.navy, 'stroke-width': 3 }, g);
          E('rect', { x: x - pr * 1.3, y: yLow - pr * 2.6, width: pr * 2.6, height: pr * 0.6, rx: 3, fill: C.navy }, g);
          for (k = 0; k < 3; k++) E('path', { d: 'M' + (x - pr * 0.7) + ' ' + (yLow - pr * 1.4 + k * pr * 0.7) + ' h' + pr * 1.4, stroke: C.white, 'stroke-width': 2, opacity: 0.7 }, g);
          nm = s.names && s.names.filter || 'Filter';
        } else if (p === 'gauge') {
          var gr = pr * 1.55, gy = yLow - pr / 2 - pr * 1.3 - gr;
          E('path', { d: 'M' + x + ' ' + (yLow - pr / 2) + ' V' + (gy + gr), stroke: C.navy, 'stroke-width': 5 }, g);
          E('circle', { cx: x, cy: gy, r: gr, fill: C.white, stroke: C.navy, 'stroke-width': 4 }, g);
          function arc(a1, a2, col) { var r = gr * 0.78, f = function (a) { a = (a - 90) * Math.PI / 180; return (x + r * Math.cos(a)).toFixed(1) + ' ' + (gy + r * Math.sin(a)).toFixed(1); }; E('path', { d: 'M' + f(a1) + ' A' + r + ' ' + r + ' 0 0 1 ' + f(a2), fill: 'none', stroke: col, 'stroke-width': gr * 0.2 }, g); }
          arc(-120, 40, C.good); arc(40, 80, C.ring); arc(80, 120, C.warn);
          var nd = E('g', null, g); E('path', { d: 'M' + x + ' ' + gy + ' L' + x + ' ' + (gy - gr * 0.72), stroke: C.navy, 'stroke-width': 4, 'stroke-linecap': 'round' }, nd);
          E('circle', { cx: x, cy: gy, r: gr * 0.12, fill: C.navy }, g);
          nd.style.transformBox = 'view-box'; nd.style.transformOrigin = x + 'px ' + gy + 'px'; nd.style.transition = 'transform 1.4s cubic-bezier(.3,1.25,.5,1)';
          V.needle = nd; V.gaugeAt = [x, gy - gr - base * 1.3];
          text(g, x, gy - gr - base * 0.45, s.names && s.names.gauge || 'Pressure', base * 0.82, { wt: 800 });
          nm = '';
        } else if (p === 'valve') {
          var vw = pr * 1.6, vh = pr * 1.4;
          E('path', { d: 'M' + (x - vw) + ' ' + (yLow - vh) + ' L' + x + ' ' + yLow + ' L' + (x - vw) + ' ' + (yLow + vh) + ' Z M' + (x + vw) + ' ' + (yLow - vh) + ' L' + x + ' ' + yLow + ' L' + (x + vw) + ' ' + (yLow + vh) + ' Z', fill: tone(s.tone || 'slate'), stroke: C.navy, 'stroke-width': 3, 'stroke-linejoin': 'round' }, g);
          var gate = E('g', { 'class': 'tr' }, g);
          E('path', { d: 'M' + x + ' ' + (yLow - pr * 3.1) + ' V' + (yLow - pr * 0.6), stroke: C.navy, 'stroke-width': 5 }, gate);
          E('ellipse', { cx: x, cy: yLow - pr * 3.1, rx: pr * 1.3, ry: pr * 0.4, fill: 'none', stroke: C.warn, 'stroke-width': 6 }, gate);
          E('rect', { x: x - pr * 0.32, y: yLow - pr * 0.62, width: pr * 0.64, height: pr * 1.24, rx: 3, fill: C.ghost, stroke: C.navy, 'stroke-width': 2.5 }, gate);   /* seen in the oil and above it */
          V.gate = gate; V.gateUp = pr * 1.5;
          nm = s.names && s.names.valve || 'Valve';
          V.valveState = pill(svg, stateX(x), stateY, 'Shut', base * 0.7, C.ghost, C.navy);
          V.valveAt = [x, yLow - pr * 3.1 - base * 1.1];
        }
        if (nm) { var lf = fit(nm, base * 0.9, base * 0.72, slot * 0.94, 2, 800); text(svg, x, labY - (lf.lines.length - 1) * lf.size * 0.5, lf.lines, lf.size, { wt: 800 }); }
      });
      var tagG = E('g', null, svg);
      return {
        show: function (st, fwd) {
          tagG.innerHTML = '';
          liqA.style.transform = 'scaleY(' + st.a.toFixed(3) + ')'; liqB.style.transform = 'scaleY(' + st.b.toFixed(3) + ')';
          if (V.spin) { if (st.pump) V.spin.play(); else V.spin.pause(); }
          if (flowA) { if (st.flow) flowA.play(); else flowA.pause(); }
          streak.style.opacity = st.flow ? 1 : 0;
          if (V.needle) V.needle.style.transform = 'rotate(' + (-120 + 240 * st.p).toFixed(1) + 'deg)';
          if (V.gate) V.gate.style.transform = 'translateY(' + (st.valve ? -V.gateUp : 0) + 'px)';
          if (V.pumpState) { setText(V.pumpState.t.firstChild ? V.pumpState.t : V.pumpState.t, st.pump ? 'Running' : 'Stopped'); V.pumpState.querySelector('rect').setAttribute('fill', st.pump ? C.goodWash : C.ghost); }
          if (V.valveState) { setText(V.valveState.t, st.valve ? 'Open' : 'Shut'); V.valveState.querySelector('rect').setAttribute('fill', st.valve ? C.goodWash : C.warnWash); }
          var at = { pump: V.pumpAt, gauge: V.gaugeAt, valve: V.valveAt };
          Object.keys(st.tag).forEach(function (k) {
            if (!at[k]) return;
            var tsz = base * 0.84, tgw = tw(st.tag[k], tsz, 800) + tsz * 1.2, ty = pad + tsz * 0.9, tx = clamp(at[k][0], tgw / 2 + 4, W - tgw / 2 - 4);
            E('path', { d: 'M' + at[k][0].toFixed(1) + ' ' + (ty + tsz * 0.8).toFixed(1) + ' V' + at[k][1].toFixed(1), stroke: C.ring, 'stroke-width': 3, 'stroke-dasharray': '5 5' }, tagG);
            var pg = pill(tagG, tx, ty, st.tag[k], tsz, C.amber, C.amberInk, 'tz');
            scaleShow(pg, false); setTimeout(function () { scaleShow(pg, true); }, fwd ? 500 : 0);
          });
        },
        stop: function () { if (V.spin) V.spin.pause(); if (flowA) flowA.pause(); }
      };
    }
  };

  /* the fuel's path on a gas-fuelled ship: the LNG tank cut open, its tank connection space (tank valve, vaporiser),
     the gas valve unit (two block valves and the bleed between them), the engine, and the vent mast. Per step the
     writer says what happens - fuel to the engine or bunkering, a leak, the shutdown, the relief valve - and code works
     out what flows, what is open, whether the engine runs and which detector alarms. */
  var FG_PARTS = ['bunker', 'tank', 'tcs', 'gvu', 'engine', 'vent', 'detector'];
  SCENES.fuel_gas = {
    check: function (s) {
      var P = [];
      Object.keys(s.names || {}).forEach(function (k) {
        if (FG_PARTS.indexOf(k) < 0) P.push('fuel_gas has no part "' + k + '" (' + FG_PARTS.join(', ') + ')');
        checkName(P, 'name ' + k, s.names[k]);
      });
      (s.parts || []).forEach(function (p) { if (['bunker', 'vent', 'detector'].indexOf(p) < 0) P.push('fuel_gas adds only bunker, vent or detector (the tank, its space, the gas valve unit and the engine are always drawn)'); });
      (s.steps || []).forEach(function (x, i) {
        var w = 'step ' + (i + 1);
        if (x.flow != null && ['engine', 'bunker', 'none'].indexOf(x.flow) < 0) P.push(w + ': flow is engine, bunker or none');
        if (x.valve != null && ['open', 'shut'].indexOf(x.valve) < 0) P.push(w + ': valve is open or shut');
        if (x.leak != null && x.leak !== false && ['tcs', 'engine'].indexOf(x.leak) < 0) P.push(w + ': a leak is in the tcs or the engine room (or false)');
        if (x.tag) Object.keys(x.tag).forEach(function (k) {
          if (FG_PARTS.indexOf(k) < 0) P.push(w + ' tag names "' + k + '", not drawn');
          checkName(P, w + ' tag', x.tag[k], LIMIT.tag);
        });
      });
      return P;
    },
    state: function (s, n) {
      var st = { flow: 'none', valve: true, leak: false, esd: false, vent: false, level: s.level == null ? 0.6 : s.level, tag: {} };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.flow != null) st.flow = x.flow;
        if (x.valve != null) st.valve = x.valve === 'open';
        if (x.leak != null) st.leak = x.leak || false;
        if (x.esd != null) { st.esd = !!x.esd; if (st.esd) st.valve = false; }
        if (x.vent != null) st.vent = !!x.vent;
        if (i > 0 && st.flow === 'bunker') st.level = Math.min(0.9, st.level + 0.12);
        if (i > 0 && st.flow === 'engine' && st.valve) st.level = Math.max(0.15, st.level - 0.04);
        if (i === n) st.tag = x.tag || {};
      }
      st.run = st.flow === 'engine' && st.valve;            /* the engine burns gas only while the block valves are open */
      st.bleed = st.flow === 'engine' && !st.valve;         /* blocks shut: the gas between them bleeds to the mast */
      st.fill = st.flow === 'bunker';
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, pad = base * 0.8, Wd = W - 2 * pad;
      var has = function (p) { return (s.parts || ['vent', 'detector']).indexOf(p) >= 0; };
      var nm = function (k, d) { return s.names && s.names[k] || d; };
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var LNG = tok('--blue', '#53A7DB'), GAS = tok('--fig-gas', '#3FB8A0'), STREAK = C.white;
      var deckY = pad + H * 0.24, floor = H - pad - base * 3.4;
      var tx0 = pad + Wd * 0.05, tx1 = pad + Wd * 0.40;
      var r = Math.min((floor - deckY) * 0.34, (tx1 - tx0) * 0.3), cy = deckY + (floor - deckY) * 0.52;
      var pr = clamp(r * 0.14, 6, 16);                       /* the pipe's bore: a pipe is far smaller than the tank */
      var rx0 = tx1 - r * 0.25, rx1 = tx1 + Wd * 0.11, ry0 = cy - r * 1.25, ry1 = cy + r * 1.25;
      var gx0 = pad + Wd * 0.6, gx1 = gx0 + Wd * 0.1, gy0 = cy - r * 0.75, gy1 = cy + r * 0.75;
      var ex0 = pad + Wd * 0.8, ex1 = pad + Wd, ey0 = cy - r * 0.95, ey1 = cy + r * 0.85;
      var mx = tx0 + (tx1 - tx0) * 0.2, sx = tx0 + (tx1 - tx0) * 0.62, hy = pad + (deckY - pad) * 0.42;
      var V = {}, at = {};
      /* the hull: the deck, and the engine room's floor */
      E('path', { d: 'M' + pad + ' ' + deckY + ' H' + (W - pad), stroke: C.navy, 'stroke-width': 3 }, svg);
      E('path', { d: 'M' + pad + ' ' + (floor + base * 0.3) + ' H' + (W - pad), stroke: C.line, 'stroke-width': 2, 'stroke-dasharray': '8 6' }, svg);
      function pipe(pts, col, hi, cls) {             /* a pipe seen by its navy wall, what it carries inside, streaks when it moves */
        var g = E('g', { 'data-picture': 'pipe' }, svg), d = dPath(pts, pr * 1.2);
        E('path', { d: d, fill: 'none', stroke: C.navy, 'stroke-width': pr + 6, 'stroke-linejoin': 'round' }, g);
        var core = E('path', { d: d, fill: 'none', stroke: C.ghost, 'stroke-width': pr, 'stroke-linejoin': 'round' }, g);
        var per = pr * 3, sk = E('path', { d: d, fill: 'none', stroke: hi, 'stroke-width': pr * 0.38, 'stroke-linecap': 'round', 'stroke-dasharray': (pr * 1.1).toFixed(1) + ' ' + (per - pr * 1.1).toFixed(1), 'class': cls || 'tc' }, g);
        var a = sk.animate ? sk.animate([{ strokeDashoffset: 0 }, { strokeDashoffset: -per }], { duration: 420, iterations: Infinity }) : null;
        if (a) a.pause();
        return { set: function (full, moving) { core.setAttribute('stroke', full || C.ghost); sk.style.opacity = moving ? 1 : 0; if (a) { if (moving) a.play(); else a.pause(); } }, a: a };
      }
      function valve(x, y, col) {                    /* a valve on the line: open = filled with what flows, shut = a bar across */
        var g = E('g', null, svg), vw = pr * 1.5, vh = pr * 1.3;
        var body = E('path', { d: 'M' + (x - vw) + ' ' + (y - vh) + ' L' + x + ' ' + y + ' L' + (x - vw) + ' ' + (y + vh) + ' Z M' + (x + vw) + ' ' + (y - vh) + ' L' + x + ' ' + y + ' L' + (x + vw) + ' ' + (y + vh) + ' Z', fill: C.white, stroke: C.navy, 'stroke-width': 3, 'stroke-linejoin': 'round' }, g);
        var bar = E('path', { d: 'M' + x + ' ' + (y - vh * 1.25) + ' V' + (y + vh * 1.25), stroke: C.warn, 'stroke-width': 5, 'stroke-linecap': 'round' }, g);
        E('path', { d: 'M' + x + ' ' + (y - vh) + ' V' + (y - vh * 2.1) + ' M' + (x - vw * 0.7) + ' ' + (y - vh * 2.1) + ' H' + (x + vw * 0.7), stroke: C.navy, 'stroke-width': 3.5, 'stroke-linecap': 'round' }, g);
        return function (open, full) { body.setAttribute('fill', open ? (full || C.white) : C.white); bar.style.opacity = open ? 0 : 1; };
      }
      function detector(x, y) {
        var g = E('g', { 'data-picture': 'detector' }, svg), rr = base * 0.42;
        E('path', { d: 'M' + x + ' ' + (y - rr * 1.6) + ' V' + (y - rr), stroke: C.navy, 'stroke-width': 3 }, g);
        var c = E('circle', { cx: x, cy: y, r: rr, fill: C.good, stroke: C.navy, 'stroke-width': 3 }, g);
        var halo = E('circle', { cx: x, cy: y, r: rr * 1.9, fill: 'none', stroke: C.warn, 'stroke-width': 3, opacity: 0 }, g);
        return function (alarm) { c.setAttribute('fill', alarm ? C.warn : C.good); halo.setAttribute('opacity', alarm ? 1 : 0); };
      }
      function cloud(x, y, k) {                      /* leaked gas: a pale cloud with a dashed edge, never the hazard red filled */
        var g = E('g', { 'data-may-overlap': '' }, svg), d = '';
        [[-1, 0, 1], [-0.35, -0.55, 0.85], [0.45, -0.4, 0.9], [1, 0.05, 0.8], [0, 0.25, 1.05]].forEach(function (q) {
          var cr = k * q[2]; d += 'M' + (x + q[0] * k - cr) + ' ' + (y + q[1] * k) + ' a' + cr + ' ' + cr + ' 0 1 0 ' + 2 * cr + ' 0 a' + cr + ' ' + cr + ' 0 1 0 ' + -2 * cr + ' 0 ';
        });
        E('path', { d: d, fill: C.warnWash, stroke: C.warn, 'stroke-width': 2, 'stroke-dasharray': '5 4', opacity: 0.92, 'data-low-contrast': 'a gas cloud: its dashed edge is the mark' }, g);
        g.style.opacity = 0; return g;
      }
      /* the tank, cut open: shell, insulation, the liquid at its level, the vapour above */
      var tg = E('g', { 'data-picture': 'tank' }, svg), clip = 'n2fg' + Math.random().toString(36).slice(2, 7), cp = E('clipPath', { id: clip }, E('defs', null, tg));
      E('rect', { x: tx0, y: cy - r, width: tx1 - tx0, height: 2 * r, rx: r * 0.9 }, cp);
      E('rect', { x: tx0 - pr * 0.9, y: cy - r - pr * 0.9, width: tx1 - tx0 + pr * 1.8, height: 2 * r + pr * 1.8, rx: r, fill: tok('--fig-insulation', '#E8C96A'), stroke: C.navy, 'stroke-width': 3 }, tg);
      E('rect', { x: tx0, y: cy - r, width: tx1 - tx0, height: 2 * r, rx: r * 0.9, fill: C.soft }, tg);
      var liq = E('rect', { x: tx0, y: cy - r, width: tx1 - tx0, height: 2 * r, fill: LNG, 'clip-path': 'url(#' + clip + ')', 'class': 'tb' }, tg);
      liq.style.transformBox = 'view-box'; liq.style.transformOrigin = '0 ' + (cy + r) + 'px'; liq.style.transition = 'transform 1.2s ease';
      E('rect', { x: tx0, y: cy - r, width: tx1 - tx0, height: 2 * r, rx: r * 0.9, fill: 'none', stroke: C.navy, 'stroke-width': 3 }, tg);
      [tx0 + r * 0.7, tx1 - r * 0.7].forEach(function (x) { E('rect', { x: x - r * 0.18, y: cy + r + pr * 0.9, width: r * 0.36, height: floor + base * 0.3 - (cy + r + pr * 0.9), fill: C.navy }, tg); });
      var tf = fit(nm('tank', 'LNG fuel tank'), base * 0.95, base * 0.72, (tx1 - tx0) * 0.9, 1, 800);
      text(svg, (tx0 + tx1) / 2 - r * 0.15, cy + base * 0.35, tf.lines, tf.size, { wt: 800, halo: C.soft });
      at.tank = [tx0 + (tx1 - tx0) * 0.42, cy - r];        /* the tank itself, between the mast and the bunker line */
      /* the tank connection space round the tank's end */
      E('rect', { x: rx0, y: ry0, width: rx1 - rx0, height: ry1 - ry0, fill: 'none', stroke: C.navy, 'stroke-width': 3, 'stroke-dasharray': '10 5' }, svg);
      var cf = fit(nm('tcs', 'Tank connection space'), base * 0.8, base * 0.62, (rx1 - rx0) + Wd * 0.06, 2, 800);
      text(svg, (rx0 + rx1) / 2, ry0 - base * 0.4 - (cf.lines.length - 1) * cf.size * 1.13, cf.lines, cf.size, { wt: 800 });
      at.tcs = [(rx0 + rx1) / 2, ry0];
      /* the line: tank -> tank valve -> vaporiser -> out of the space -> gas valve unit -> engine */
      var vx = tx1 + (rx1 - tx1) * 0.32, px = tx1 + (rx1 - tx1) * 0.72, ly = cy + r * 0.55;
      var liqLine = pipe([[tx1 - r * 0.2, ly], [px - pr * 1.8, ly]]);
      var gasLine = pipe([[px + pr * 1.8, ly], [px + pr * 2.6, ly], [px + pr * 2.6, cy], [gx0 + (gx1 - gx0) * 0.5, cy]]);
      var gasLine2 = pipe([[gx0 + (gx1 - gx0) * 0.5, cy], [ex0, cy]]);
      var tankValve = valve(vx, ly);
      /* the vaporiser: a coil the liquid boils in */
      var vg = E('g', { 'data-picture': 'vaporiser' }, svg);
      E('rect', { x: px - pr * 1.8, y: ly - pr * 2.2, width: pr * 3.6, height: pr * 4.4, rx: pr * 0.6, fill: C.white, stroke: C.navy, 'stroke-width': 3 }, vg);
      E('path', { d: 'M' + (px - pr * 1.2) + ' ' + (ly - pr * 1.5) + ' q' + pr * 2.4 + ' ' + pr * 0.5 + ' 0 ' + pr * 1 + ' q' + pr * 2.4 + ' ' + pr * 0.5 + ' 0 ' + pr * 1 + ' q' + pr * 2.4 + ' ' + pr * 0.5 + ' 0 ' + pr * 1, fill: 'none', stroke: C.steel, 'stroke-width': 2.5 }, vg);
      /* the gas valve unit: two block valves, the bleed between them */
      E('rect', { x: gx0, y: gy0, width: gx1 - gx0, height: gy1 - gy0, rx: base * 0.3, fill: 'none', stroke: C.navy, 'stroke-width': 3 }, svg);
      var b1 = valve(gx0 + (gx1 - gx0) * 0.27, cy), b2 = valve(gx0 + (gx1 - gx0) * 0.73, cy);
      var gf = fit(nm('gvu', 'Gas valve unit'), base * 0.8, base * 0.62, (gx1 - gx0) + Wd * 0.08, 2, 800);
      text(svg, (gx0 + gx1) / 2, gy1 + base * 1.15, gf.lines, gf.size, { wt: 800 });
      V.valveState = pill(svg, (gx0 + gx1) / 2, gy1 + base * 1.3 + gf.lines.length * gf.size * 1.13 + base * 0.2, 'Open', base * 0.7, C.goodWash, C.navy);
      at.gvu = [(gx0 + gx1) / 2, gy0];
      /* the engine: a block with its cylinders, running or stopped */
      var eg = E('g', { 'data-picture': 'engine' }, svg);
      E('rect', { x: ex0, y: ey0 + (ey1 - ey0) * 0.3, width: ex1 - ex0, height: (ey1 - ey0) * 0.7, rx: base * 0.25, fill: C.steel, stroke: C.navy, 'stroke-width': 3 }, eg);
      var heads = E('g', null, eg);
      for (var k = 0; k < 4; k++) {
        var cxk = ex0 + (ex1 - ex0) * (0.14 + k * 0.24);
        E('rect', { x: cxk - (ex1 - ex0) * 0.08, y: ey0, width: (ex1 - ex0) * 0.16, height: (ey1 - ey0) * 0.32, rx: 3, fill: C.navy }, heads);
      }
      heads.style.transformBox = 'view-box'; heads.style.transformOrigin = ex0 + 'px ' + ey0 + 'px';
      V.shake = heads.animate ? heads.animate([{ transform: 'translateY(0)' }, { transform: 'translateY(-' + (base * 0.12).toFixed(1) + 'px)' }, { transform: 'translateY(0)' }], { duration: 260, iterations: Infinity }) : null;
      if (V.shake) V.shake.pause();
      var ef = fit(nm('engine', 'Engine'), base * 0.9, base * 0.7, (ex1 - ex0) * 1.1, 2, 800);
      text(svg, (ex0 + ex1) / 2, ey1 + base * 1.15, ef.lines, ef.size, { wt: 800 });
      V.engineState = pill(svg, (ex0 + ex1) / 2, ey1 + base * 1.3 + ef.lines.length * ef.size * 1.13 + base * 0.2, 'Stopped', base * 0.7, C.ghost, C.navy);
      at.engine = [(ex0 + ex1) / 2, ey0];
      /* the vent mast, the relief line from the tank top, the bleed line from the gas valve unit */
      var relief = null, bleed = null, puffs = null;
      if (has('vent')) {
        var mtop = pad + base * 2.6;                     /* below the row the step tags hang in */
        relief = pipe([[mx, cy - r], [mx, mtop]]);
        bleed = pipe([[gx0 + (gx1 - gx0) * 0.5, gy0], [gx0 + (gx1 - gx0) * 0.5, hy], [mx + pr * 0.4, hy]]);
        var rv = valve(mx, cy - r - (cy - r - deckY) * 0.5); rv(false);
        V.relief = rv;
        E('rect', { x: mx - pr * 1.2, y: mtop - pr * 0.6, width: pr * 2.4, height: pr * 1.2, rx: 3, fill: C.navy }, svg);
        puffs = E('g', { 'data-may-overlap': '', 'data-picture': 'vented gas' }, svg);
        [[0.9, -1.3, 0.9], [2.2, -2.2, 1.1], [3.8, -2.6, 1.3]].forEach(function (q) { E('circle', { cx: mx + q[0] * pr, cy: mtop + q[1] * pr, r: pr * q[2], fill: C.ghost, stroke: C.line, 'stroke-width': 2 }, puffs); });
        puffs.style.opacity = 0;
        var mf = fit(nm('vent', 'Vent mast'), base * 0.8, base * 0.62, mx - pad - base * 0.6, 2, 800);
        text(svg, mx - pr * 1.6 - base * 0.3, (mtop + deckY) * 0.5 - (mf.lines.length - 1) * mf.size * 0.55, mf.lines, mf.size, { wt: 800, anchor: 'end' });
        at.vent = [mx, mtop];
      }
      var fillLine = null;
      if (has('bunker')) {
        var sw = base * 1.6, sh = base * 0.9;
        fillLine = pipe([[sx, deckY - sh * 0.5], [sx, cy - r]]);
        E('rect', { x: sx - sw / 2, y: deckY - sh, width: sw, height: sh, rx: 3, fill: C.white, stroke: C.navy, 'stroke-width': 3 }, svg);
        var bf = fit(nm('bunker', 'Bunker station'), base * 0.8, base * 0.62, Wd * 0.2, 1, 800);
        text(svg, sx + sw / 2 + base * 0.35, deckY - sh * 0.3, bf.lines, bf.size, { wt: 800, anchor: 'start' });
        at.bunker = [sx, deckY - sh];
      }
      var det = {}, clouds = {};
      if (has('detector')) {
        det.tcs = detector(rx1 - base * 0.9, ry0 + base * 1.3);
        det.engine = detector((gx1 + ex0) / 2, ey0 - base * 0.2);
        at.detector = [rx1 - base * 0.9, ry0 + base * 0.6];
      }
      clouds.tcs = cloud(vx, ly - pr * 2.6, pr * 1.6);
      clouds.engine = cloud((gx1 + ex0) / 2, cy - pr * 2.2, pr * 1.6);
      var tagG = E('g', null, svg);
      return {
        show: function (st, fwd) {
          tagG.innerHTML = '';
          liq.style.transform = 'scaleY(' + st.level.toFixed(3) + ')';
          liqLine.set(st.run || st.bleed ? LNG : null, st.run);
          tankValve(!st.esd && st.flow === 'engine', LNG);
          gasLine.set(st.run || st.bleed ? GAS : null, st.run);
          b1(st.valve, GAS); b2(st.valve, GAS);
          gasLine2.set(st.run ? GAS : null, st.run);
          if (V.shake) { if (st.run) V.shake.play(); else V.shake.pause(); }
          setText(V.engineState.t, st.run ? 'Running' : 'Stopped');
          V.engineState.querySelector('rect').setAttribute('fill', st.run ? C.goodWash : C.ghost);
          setText(V.valveState.t, st.valve ? 'Open' : 'Shut');
          V.valveState.querySelector('rect').setAttribute('fill', st.valve ? C.goodWash : C.warnWash);
          if (relief) { relief.set(st.vent ? GAS : null, st.vent); V.relief(st.vent, GAS); }
          if (bleed) bleed.set(st.bleed ? GAS : null, st.bleed);
          if (puffs) puffs.style.opacity = st.vent || st.bleed ? 1 : 0;
          if (fillLine) fillLine.set(st.fill ? LNG : null, st.fill);
          Object.keys(clouds).forEach(function (k) { clouds[k].style.opacity = st.leak === k ? 1 : 0; });
          Object.keys(det).forEach(function (k) { det[k](st.leak === k); });
          Object.keys(st.tag).forEach(function (k) {
            if (!at[k]) return;
            var tsz = base * 0.8, tgw = tw(st.tag[k], tsz, 800) + tsz * 1.2, ty = pad + tsz * 0.9, tx = clamp(at[k][0], tgw / 2 + 4, W - tgw / 2 - 4);
            E('path', { d: 'M' + at[k][0].toFixed(1) + ' ' + (ty + tsz * 0.8).toFixed(1) + ' V' + at[k][1].toFixed(1), stroke: C.ring, 'stroke-width': 3, 'stroke-dasharray': '5 5' }, tagG);
            var pg = pill(tagG, tx, ty, st.tag[k], tsz, C.amber, C.amberInk, 'tz');
            scaleShow(pg, false); setTimeout(function () { scaleShow(pg, true); }, fwd ? 500 : 0);
          });
        },
        stop: function () {
          [liqLine, gasLine, gasLine2, relief, bleed, fillLine].forEach(function (p) { if (p && p.a) p.a.pause(); });
          if (V.shake) V.shake.pause();
        }
      };
    }
  };

  SCENES.crossing = {
    check: function (s) {
      var P = [];
      checkName(P, 'own', s.own && s.own.name); checkName(P, 'other', s.other && s.other.name);
      (s.steps || []).forEach(function (x, i) { if (['start', 'bearing', 'lights', 'alter'].indexOf(x.show || 'start') < 0) P.push('step ' + (i + 1) + ': crossing shows start, bearing, lights or alter'); });
      return P;
    },
    state: function (s, n) { var ph = { start: 0, bearing: 1, lights: 2, alter: 3 }, st = { ph: 0 }; for (var i = 0; i <= n && i < s.steps.length; i++) st.ph = Math.max(st.ph, ph[s.steps[i].show || 'start']); return st; },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, pad = base * 0.6;
      E('rect', { x: 0, y: 0, width: W, height: H, rx: base * 0.5, fill: C.sea, 'data-no-contain': '' }, svg);
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      for (var k = 1; k < 6; k++) E('path', { d: 'M' + (W * 0.05) + ' ' + (H * k / 6) + ' q' + W * 0.04 + ' -6 ' + W * 0.08 + ' 0', stroke: C.seaLine, 'stroke-width': 3, fill: 'none', 'data-low-contrast': 'ripples: the sea, not a mark' }, svg);
      var nx = W - pad - base * 1.2, ny = pad + base * 2;
      E('path', { d: 'M' + nx + ' ' + (ny - base * 1.3) + ' l' + base * 0.55 + ' ' + base * 1.5 + ' l-' + base * 0.55 + ' -' + base * 0.4 + ' l-' + base * 0.55 + ' ' + base * 0.4 + ' z', fill: C.navy }, svg);
      text(svg, nx, ny + base * 1.1, 'N', base * 0.85, { wt: 900, fill: C.navy });
      var Px = W * 0.4, Py = H * 0.32, D = Math.min(W * 0.42, H * 0.45), Ls = Math.min(W, H) * 0.135, bm = Ls * 0.36;
      function own(t) { return [Px, Py + D * (1 - t)]; }
      function oth(t) { return [Px + D * (1 - t), Py]; }
      var man = [], N2 = 140, u0 = 0.42, u1 = 1.22, hp = [Px, Py + D * (1 - u0)], hd = 0;
      for (var i = 0; i <= N2; i++) {
        var u = u0 + (u1 - u0) * i / N2;
        if (i) { var dt = (u1 - u0) / N2; hd = Math.min(70, hd + 70 * dt / 0.1); var a = hd * Math.PI / 180; hp = [hp[0] + Math.sin(a) * D * dt, hp[1] - Math.cos(a) * D * dt]; }
        man.push({ o: hp.slice(), h: hd, t: oth(u) });
      }
      var gTrail = E('g', null, svg), gSect = E('g', { 'class': 'tc' }, svg), gBear = E('g', null, svg), gShips = E('g', null, svg), gTag = E('g', null, svg);
      var trail = E('path', { d: '', fill: 'none', stroke: tone('blue'), 'stroke-width': 4, 'stroke-dasharray': '10 9', 'stroke-linecap': 'round' }, gTrail);
      function ship(tn, nm) {
        var g = E('g', null, gShips), body = E('g', null, g);
        E('path', { d: 'M0 ' + (-Ls / 2) + ' C' + bm * 0.75 + ' ' + (-Ls * 0.3) + ' ' + bm / 2 + ' ' + (-Ls * 0.1) + ' ' + bm / 2 + ' 0 V' + Ls / 2 + ' H' + (-bm / 2) + ' V0 C' + (-bm / 2) + ' ' + (-Ls * 0.1) + ' ' + (-bm * 0.75) + ' ' + (-Ls * 0.3) + ' 0 ' + (-Ls / 2) + ' Z', fill: tn, stroke: C.navy, 'stroke-width': 3 }, body);
        E('rect', { x: -bm * 0.32, y: Ls * 0.18, width: bm * 0.64, height: Ls * 0.22, rx: 2, fill: C.white }, body);
        E('circle', { cx: -bm / 2, cy: -Ls * 0.02, r: bm * 0.16, fill: C.port, stroke: C.white, 'stroke-width': 1.5 }, body);
        E('circle', { cx: bm / 2, cy: -Ls * 0.02, r: bm * 0.16, fill: C.stbd, stroke: C.white, 'stroke-width': 1.5 }, body);
        var lab = text(g, 0, 0, nm, base * 0.85, { wt: 800 });
        return { g: g, body: body, lab: lab };
      }
      var A = ship(tone('blue'), s.own.name), B = ship(tone('slate'), s.other.name);
      function put(sh, p, h, lx, ly) { sh.body.setAttribute('transform', 'translate(' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ') rotate(' + h.toFixed(1) + ')'); sh.lab.setAttribute('x', (p[0] + lx).toFixed(1)); sh.lab.setAttribute('y', (p[1] + ly).toFixed(1)); sh.lab.querySelector('tspan').setAttribute('x', (p[0] + lx).toFixed(1)); sh.p = p; }
      function wedge(c, h, a1, a2, r, col) { var f = function (a) { a = (h + a - 90) * Math.PI / 180; return (c[0] + r * Math.cos(a)).toFixed(1) + ' ' + (c[1] + r * Math.sin(a)).toFixed(1); }; return E('path', { d: 'M' + c[0].toFixed(1) + ' ' + c[1].toFixed(1) + ' L' + f(a1) + ' A' + r + ' ' + r + ' 0 0 1 ' + f(a2) + ' Z', fill: col, opacity: 0.3 }, gSect); }
      var tags = [], run = null, curPh = null;
      function pose(ph, k) {
        if (ph < 3) { var t = ph >= 1 ? u0 * (ph === 1 ? k : 1) : 0; put(A, own(t), 0, 0, Ls * 0.5 + base * 1.1); put(B, oth(t), 270, 0, -Ls * 0.5 - base * 0.4); trail.setAttribute('d', ''); return t; }
        var j = Math.round(k * N2), m = man[j]; put(A, m.o, m.h, 0, Ls * 0.5 + base * 1.1); put(B, m.t, 270, 0, -Ls * 0.5 - base * 0.4);
        trail.setAttribute('d', 'M' + own(u0).map(function (v) { return v.toFixed(1); }).join(' ') + man.slice(0, j + 1).filter(function (q, ii) { return ii % 4 === 0 || ii === j; }).map(function (q) { return ' L' + q.o[0].toFixed(1) + ' ' + q.o[1].toFixed(1); }).join(''));
      }
      function bearings(upto) {
        gBear.innerHTML = '';
        [0, 0.14, 0.28, 0.42].forEach(function (t, i) {
          if (t > upto + 1e-6) return;
          var a = own(t), b = oth(t), fade = 0.6 + 0.4 * (t / 0.42);     /* the oldest bearing still 3 : 1 on the sea */
          E('path', { d: 'M' + a[0] + ' ' + a[1] + ' L' + b[0] + ' ' + b[1], stroke: C.navy, 'stroke-width': 4.5, 'stroke-dasharray': '14 8', opacity: fade }, gBear);
          if (t < 0.42) { E('circle', { cx: a[0], cy: a[1], r: bm * 0.5, fill: 'none', stroke: tone('blue'), 'stroke-width': 3 }, gBear); E('circle', { cx: b[0], cy: b[1], r: bm * 0.5, fill: 'none', stroke: tone('slate'), 'stroke-width': 3 }, gBear); }
        });
      }
      function tag(x, y, s2, bg, fg, delay) { var pg = pill(gTag, clamp(x, base * 5, W - base * 5), clamp(y, base, H - base), s2, base * 0.86, bg, fg, 'tz'); scaleShow(pg, false); tags.push(setTimeout(function () { scaleShow(pg, true); }, delay)); }
      return {
        show: function (st, fwd) {
          if (run) run.stop(); tags.forEach(clearTimeout); tags = []; gTag.innerHTML = ''; gSect.innerHTML = '';
          var ph = st.ph, anim = fwd && curPh != null && ph === curPh + 1 && (ph === 1 || ph === 3);
          curPh = ph;
          if (ph < 1) bearings(-1);
          run = tween(anim ? (ph === 1 ? 2600 : 3200) : 0, function (k) { var t = pose(ph, k); if (ph === 1) bearings(t); }, function () {
            if (ph >= 1) bearings(0.42);
            if (ph === 1) { var a = own(0.28), b = oth(0.28); tag((a[0] + b[0]) / 2 + base * 5.5, (a[1] + b[1]) / 2 + base * 0.6, s.say_bearing || 'Bearing steady', C.amber, C.amberInk, 0); }
            if (ph === 2) {
              wedge(B.p, 270, -112.5, 0, Ls * 2.4, C.port); wedge(A.p, 0, 0, 112.5, Ls * 2.4, C.stbd);
              tag(A.p[0] - base * 0.4, A.p[1] + Ls * 0.5 + base * 2.7, s.say_own || 'Give way', C.amber, C.amberInk, fwd ? 400 : 0);
              tag(B.p[0], B.p[1] - Ls * 0.5 - base * 1.9, s.say_other || 'Stand on', C.navy, C.white, fwd ? 700 : 0);
            }
            if (ph === 3) {
              tag(A.p[0], A.p[1] + Ls * 0.5 + base * 2.7, s.say_alter || 'Pass astern', C.amber, C.amberInk, 0);
              tag(B.p[0], B.p[1] - Ls * 0.5 - base * 1.9, s.say_other || 'Stand on', C.navy, C.white, 0);
            }
          });
        },
        stop: function () { if (run) run.stop(); tags.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- shared by the forms below ---------- */
  function refs(x) { return x == null ? [] : [].concat(x); }
  function tagCheck(P, steps, ok) {
    (steps || []).forEach(function (x, i) {
      if (x.tag && typeof x.tag === 'object') Object.keys(x.tag).forEach(function (k) { checkName(P, 'step ' + (i + 1) + ' tag', x.tag[k], LIMIT.tag); if (ok && !ok[k]) P.push('step ' + (i + 1) + ' tag names "' + k + '", not drawn'); });
      else if (x.tag) checkName(P, 'step ' + (i + 1) + ' tag', x.tag, LIMIT.tag);
    });
  }
  function idCheck(P, steps, keys, ok) {
    (steps || []).forEach(function (x, i) { keys.forEach(function (k) { refs(x[k]).forEach(function (id) { if (!ok[id]) P.push('step ' + (i + 1) + ' ' + k + ' names "' + id + '", not drawn'); }); }); });
  }
  // a count a step sets ("show", "upto"): before the first step that sets it, the figure shows that first count
  function count(s, key, all) { for (var i = 0; i < s.steps.length; i++) if (s.steps[i][key] != null) return s.steps[i][key]; return all; }
  function midText(p, x, y, f, o) { return text(p, x, y - (f.lines.length - 1) * f.size * 0.565 + f.size * 0.36, f.lines, f.size, o); }
  function midBox(x, y, f, anchor) { return textBox(x, y - (f.lines.length - 1) * f.size * 0.565 + f.size * 0.36, f.lines, f.size, anchor); }
  function hideNow(el) { instant(el, function () { el.style.opacity = 0; }); }
  // a token travels along a list of drawn lines ({pts, lit, len}), lighting each as it reaches it
  function journey(gtok, views, size, col, ew, W, H, fwd, runs) {
    var pts = [], marks = [0];
    views.forEach(function (v) { v.pts.forEach(function (q) { pts.push(q); }); marks.push(plen(pts)); });
    if (!pts.length) return;
    var tot = plen(pts), dur = fwd ? clamp(tot / (Math.max(W, H) / 1500), 900, 3200) : 0, reached = 0;
    var tk = E('circle', { r: size, fill: col, stroke: C.white, 'stroke-width': ew * 0.8 }, gtok);
    runs.push(tween(dur, function (k) {
      var d = ease(k) * tot, q = along(pts, d);
      tk.setAttribute('cx', q[0].toFixed(1)); tk.setAttribute('cy', q[1].toFixed(1));
      while (reached < views.length && d >= marks[reached]) {
        var v = views[reached];
        v.lit.style.transitionDuration = dur ? ((marks[reached + 1] - marks[reached]) / tot * dur / 1000).toFixed(2) + 's' : '0s';
        v.lit.style.strokeDashoffset = 0; reached++;
      }
    }, function () { tk.style.transition = 'opacity .6s'; tk.style.opacity = 0; }));
  }
  /* a colour darkened until it stands out 3 : 1 from the colour it is laid on (a lit line over its own track) */
  function against(h, ground) {
    function lum(n) { return [n >> 16, (n >> 8) & 255, n & 255].map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }).reduce(function (a, v, i) { return a + v * [0.2126, 0.7152, 0.0722][i]; }, 0); }
    var n = parseInt(String(h).slice(1), 16), g = lum(parseInt(String(ground).slice(1), 16)), k = 1;
    if (isNaN(n) || String(h)[0] !== '#' || h.length !== 7) return h;
    for (var i = 0; i < 12; i++, k -= 0.08) {
      var m = (Math.round((n >> 16) * k) << 16) | (Math.round(((n >> 8) & 255) * k) << 8) | Math.round((n & 255) * k);
      if ((g + 0.05) / (lum(m) + 0.05) >= 3.2) return '#' + ('000000' + m.toString(16)).slice(-6);
    }
    return h;
  }
  function litLine(p, pts, ew, col) {
    col = against(col, C.line);
    var len = plen(pts), dd = dPath(pts, 0);
    var v = { pts: pts, len: len };
    v.base = E('path', { d: dd, fill: 'none', stroke: C.line, 'stroke-width': ew, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, p);
    v.lit = E('path', { d: dd, fill: 'none', stroke: col, 'stroke-width': ew * 1.3, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-dasharray': len.toFixed(1) + ' ' + (len + 10).toFixed(1), 'stroke-dashoffset': len.toFixed(1), 'class': 'td' }, p);
    v.off = function () { v.lit.style.transitionDuration = ''; instant(v.lit, function () { v.lit.style.strokeDashoffset = len; }); };
    v.on = function () { v.lit.style.transitionDuration = ''; v.lit.style.strokeDashoffset = 0; };
    return v;
  }

  /* ---------- layers: things stacked, each resting on the one below ---------- */
  var LAYERS = {
    check: function (s) {
      var P = [], Ls = s.layers || [], ok = {};
      if (Ls.length < 2 || Ls.length > 6) P.push(Ls.length + ' layers; a stack holds 2 to 6 - show the layers this slide teaches');
      Ls.forEach(function (q, i) { ok[q.id] = 1; checkName(P, 'layer ' + (q.id || i + 1), q.name); checkName(P, 'layer ' + (q.id || i + 1) + ' note', q.note, LIMIT.tag); if (q.is) checkThing(P, 'layer ' + (q.id || i + 1), q.is); });
      idCheck(P, s.steps, ['fail', 'mark'], ok); tagCheck(P, s.steps, ok);
      return P;
    },
    state: function (s, n) {
      var st = { show: count(s, 'show', s.layers.length), fail: {}, mark: {}, tag: {}, go: null };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.show != null) st.show = x.show;
        if (x.clear) st.fail = {};
        refs(x.fail).forEach(function (id) { st.fail[id] = 1; });
        if (i === n) { st.go = x.go || null; st.tag = x.tag || {}; refs(x.mark).forEach(function (id) { st.mark[id] = 1; }); }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, Ls = s.layers, n = Ls.length, pad = base * 0.8;
      var tags = []; s.steps.forEach(function (x) { if (x.tag) Object.keys(x.tag).forEach(function (k) { tags.push(x.tag[k]); }); });
      var tagW = tags.length ? Math.min(W * 0.28, Math.max.apply(null, tags.map(function (t) { return tw(t, base * 0.86, 800); })) + base * 1.2) : 0;
      var goes = s.steps.some(function (x) { return x.go; }), railW = goes ? base * 1.6 : 0;
      var x0 = pad + railW, x1 = W - pad - (tagW ? tagW + base * 0.5 : 0), bh = (H - 2 * pad) / n, gapB = Math.min(base * 0.4, bh * 0.12), hb = bh - gapB;
      var carry = tone(s.tone || 'blue'), gz = Math.min(hb * 0.8, (x1 - x0) * 0.18);
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var gRail = E('g', null, svg), gB = E('g', null, svg), gTop = E('g', null, svg), LV = {};
      Ls.forEach(function (q, i) {
        var tn = tone(q.tone, i), yT = H - pad - (i + 1) * bh + gapB / 2, yc = yT + hb / 2, v = { tone: tn, yc: yc, yT: yT };
        v.g = E('g', { 'class': 'tr' }, gB);
        v.band = E('rect', { x: x0, y: yT, width: x1 - x0, height: hb, rx: base * 0.45, fill: pale(tn, 0.86), stroke: tn, 'stroke-width': 3, 'class': 'tc' }, v.g);
        v.stripe = E('rect', { x: x0, y: yT, width: base * 0.42, height: hb, rx: base * 0.2, fill: carry, 'class': 'tc' }, v.g);
        v.stripe.style.opacity = 0;
        var px0 = x0 + base * 0.75, tx = px0;
        if (q.is) {
          v.pic = E('g', { transform: 'translate(' + (px0 + gz / 2).toFixed(1) + ' ' + yc.toFixed(1) + ')', 'class': 'tc' }, v.g);
          E('circle', { r: gz / 2, fill: C.white }, v.pic); picture(v.pic, q.is, tn, gz * 0.8); tx = px0 + gz + base * 0.6;
        }
        var avail = x1 - base * 0.6 - tx, f = fit(q.name, base * 1.05, base * 0.8, q.note ? avail * 0.55 : avail, 2, 800);
        midText(v.g, tx, yc, f, { anchor: 'start', fill: C.navy, wt: 800, halo: false });
        if (q.note) { var fn = fit(q.note, base * 0.82, base * 0.66, avail * 0.41, 2, 700); midText(v.g, x1 - base * 0.6, yc, fn, { anchor: 'end', fill: C.sub, wt: 700, halo: false }); }
        v.ring = E('rect', { x: x0 - 5, y: yT - 5, width: x1 - x0 + 10, height: hb + 10, rx: base * 0.55, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gTop);
        var br = Math.max(base * 0.5, Math.min(gz * 0.2, hb * 0.28)), bx = q.is ? px0 + gz * 0.86 : x0 + base * 0.15, by = q.is ? yc - gz * 0.36 : yT + base * 0.15;
        v.b = { fail: badge(gTop, bx, by, br, 'fail'), alarm: badge(gTop, bx, by, br, 'alarm') };
        LV[q.id] = v;
      });
      var rx = pad + railW * 0.4;
      if (goes) E('path', { d: 'M' + rx + ' ' + LV[Ls[n - 1].id].yc + ' V' + LV[Ls[0].id].yc, stroke: C.ghost, 'stroke-width': base * 0.3, 'stroke-linecap': 'round' }, gRail);
      var gTok = E('g', null, svg), gTag = E('g', null, svg), run = null, timers = [];
      return {
        show: function (st, fwd) {
          if (run) run.stop(); run = null; timers.forEach(clearTimeout); timers = []; gTok.innerHTML = ''; gTag.innerHTML = '';
          var low = Infinity;
          Ls.forEach(function (q, i) { if (st.fail[q.id]) low = Math.min(low, i); });
          Ls.forEach(function (q, i) {
            var v = LV[q.id], on = i < st.show, f = !!st.fail[q.id], lost = i > low && !f;
            if (on) { v.g.style.opacity = 1; v.g.style.transform = 'translateY(0px)'; }
            else instant(v.g, function () { v.g.style.opacity = 0; v.g.style.transform = 'translateY(-' + Math.round(Math.max(0, Math.min(base * 1.5, v.yT - 3))) + 'px)'; });
            v.band.setAttribute('fill', f ? C.ghost : lost ? C.amberWash : pale(v.tone, 0.86));
            if (v.pic) v.pic.style.filter = f ? 'grayscale(1)' : 'none';
            ring(v.ring, on && st.mark[q.id] ? 6 : 0);
            scaleShow(v.b.fail, on && f); scaleShow(v.b.alarm, on && lost);
            fade(v.stripe, false);
          });
          var vis = Ls.filter(function (q, i) { return i < st.show; });
          if (st.go && vis.length > 1) {
            var order = st.go === 'down' ? vis.slice().reverse() : vis, ys = order.map(function (q) { return LV[q.id].yc; }), lit = 0;
            var tk = E('circle', { cx: rx, cy: ys[0], r: base * 0.45, fill: carry, stroke: C.white, 'stroke-width': 3 }, gTok);
            run = tween(fwd ? 700 * order.length : 0, function (k) {
              var y = ys[0] + (ys[ys.length - 1] - ys[0]) * ease(k);
              tk.setAttribute('cy', y.toFixed(1));
              while (lit < order.length && Math.abs(y - ys[0]) >= Math.abs(ys[lit] - ys[0]) - 1) { fade(LV[order[lit].id].stripe, true); lit++; }
            });
          }
          Object.keys(st.tag).forEach(function (id) { var v = LV[id]; if (v && tagW) note(gTag, x1 + base * 0.5 + tagW / 2, v.yc, st.tag[id], base * 0.86, tagW, fwd, timers); });
        },
        stop: function () { if (run) run.stop(); timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- timeline: events on a time axis, the time between them measured by code ---------- */
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
  // a time as written - 14:20, 2026-03-02, Day 3, Week 2 or a number - read onto one scale; null for plain words
  function when(a) {
    if (typeof a === 'number') return { k: 'n', v: a };
    var s = String(a == null ? '' : a).trim(), m;
    if ((m = /^(\d{1,2}):(\d{2})$/.exec(s))) return { k: 'min', v: +m[1] * 60 + +m[2] };
    if ((m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s))) return { k: 'day', v: Date.UTC(+m[1], +m[2] - 1, +m[3]) / 864e5, date: true };
    if ((m = /^(day|week|month|year)\s+(\d+)$/i.exec(s))) return { k: m[1].toLowerCase(), v: +m[2] };
    if (/^-?\d+(\.\d+)?$/.test(s)) return { k: 'n', v: +s };
    return null;
  }
  function dateWords(v) { var d = new Date(Math.round(v) * 864e5); return d.getUTCDate() + ' ' + MON[d.getUTCMonth()]; }
  function spanWords(d, k, unit) {
    d = Math.abs(d);
    if (k === 'min') { var h = Math.floor(d / 60), m = Math.round(d % 60); return (h ? h + ' h' : '') + (h && m ? ' ' : '') + (m || !h ? m + ' min' : ''); }
    if (k === 'n') return +d.toFixed(2) + (unit ? ' ' + unit : '');
    return d + ' ' + k + (d === 1 ? '' : 's');
  }
  var TIMELINE = {
    check: function (s) {
      var P = [], Ev = s.events || [], ok = {}, ws = Ev.map(function (e) { return when(e.at); });
      if (Ev.length < 2 || Ev.length > 8) P.push(Ev.length + ' events; a timeline holds 2 to 8 - show the ones this slide teaches');
      Ev.forEach(function (e, i) {
        ok[e.id] = 1; checkName(P, 'event ' + (e.id || i + 1), e.name); if (e.is) checkThing(P, 'event ' + (e.id || i + 1), e.is);
        if (e.at == null || String(e.at).length > 12) P.push('event ' + (e.id || i + 1) + ': "at", when it happened, in 12 characters or less');
      });
      var same = ws.every(function (w) { return w && w.k === ws[0].k; });
      if (same) for (var i = 1; i < ws.length; i++) if (ws[i].v < ws[i - 1].v) { P.push('the events are written in the order they happened'); break; }
      idCheck(P, s.steps, ['mark', 'gap'], ok); tagCheck(P, s.steps, ok);
      (s.steps || []).forEach(function (x, j) { if (x.gap && (refs(x.gap).length !== 2 || !same)) P.push('step ' + (j + 1) + ' gap: two events, with times code can read (14:20, 2026-03-02, Day 3, a number)'); });
      return P;
    },
    state: function (s, n) {
      var st = { upto: count(s, 'upto', s.events.length), mark: {}, tag: {}, gap: null };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.upto != null) st.upto = x.upto;
        if (i === n) { st.tag = x.tag || {}; st.gap = x.gap || null; refs(x.mark).forEach(function (id) { st.mark[id] = 1; }); }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, Ev = s.events, n = Ev.length, pad = base * 0.8;
      var ws = Ev.map(function (e) { return when(e.at); }), kind = ws.every(function (w) { return w && w.k === ws[0].k; }) ? ws[0].k : null;
      // the last event leaves room for the axis's arrowhead after it
      var labW = Math.min((W - 2 * pad) / (n + 0.05) * 1.05, W * 0.3), ax0 = pad + labW / 2, ax1 = W - pad - labW / 2 - base * 1.2, avg = (ax1 - ax0) / (n - 1);
      var xs = Ev.map(function (e, i) { return ax0 + avg * i; }), idx = {};
      Ev.forEach(function (e, i) { idx[e.id] = i; });
      if (kind) {
        // to scale; events too close in time are spread apart so their words never meet
        var lo = ws[0].v, hi = ws[n - 1].v, dmin = avg * 0.8, i;
        if (hi > lo) xs = ws.map(function (w) { return ax0 + (w.v - lo) / (hi - lo) * (ax1 - ax0); });
        for (i = 1; i < n; i++) xs[i] = Math.max(xs[i], xs[i - 1] + dmin);
        xs[n - 1] = Math.min(xs[n - 1], ax1);
        for (i = n - 2; i >= 0; i--) xs[i] = Math.min(xs[i], xs[i + 1] - dmin);
      }
      var pics = Ev.some(function (e) { return e.is; }), gd = pics ? Math.min(avg * 0.66, H * 0.19, 130) : base * 0.84;
      var ay = H / 2, tsz = base * 0.8, nsz = base * 0.95, carry = tone(s.tone || 'blue');
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var gAx = E('g', null, svg), gGap = E('g', null, svg), gE = E('g', null, svg), gTag = E('g', null, svg);     /* a measured gap runs behind the pictures */
      E('path', { d: 'M' + pad + ' ' + ay + ' H' + (W - pad - base * 0.6), stroke: C.navy, 'stroke-width': 4, 'stroke-linecap': 'round' }, gAx);
      head(gAx, [W - pad, ay], 0, base * 0.6, C.navy);
      var plen0 = ax1 - ax0, prog = E('path', { d: 'M' + ax0 + ' ' + ay + ' H' + ax1, stroke: carry, 'stroke-width': base * 0.32, 'stroke-linecap': 'round', 'stroke-dasharray': plen0.toFixed(1) + ' ' + (plen0 + 10).toFixed(1), 'stroke-dashoffset': plen0.toFixed(1), 'class': 'td' }, gAx);
      var EV = Ev.map(function (e, i) {
        var tn = tone(e.tone, i), up = i % 2 === 0, x = xs[i], v = { x: x, boxes: [] };
        var pos = E('g', { transform: 'translate(' + x.toFixed(1) + ' ' + ay + ')' }, gE);
        v.dot = E('g', { 'class': 'tz' }, pos);
        if (e.is) { E('circle', { r: gd / 2, fill: pale(tn, 0.86), stroke: tn, 'stroke-width': 3 }, v.dot); picture(v.dot, e.is, tn, gd * 0.74); }
        else E('circle', { r: gd / 2, fill: tn, stroke: C.white, 'stroke-width': 3 }, v.dot);
        v.ring = E('circle', { r: gd / 2 + 7, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, pos);
        v.lab = E('g', { 'class': 'tc' }, gE);
        var at = typeof e.at === 'number' ? e.at + (s.unit ? ' ' + s.unit : '') : ws[i] && ws[i].date ? dateWords(ws[i].v) : String(e.at);
        var ft = fit(at, tsz, base * 0.62, labW * 0.96, 1, 800), ty = up ? ay - gd / 2 - base * 0.55 : ay + gd / 2 + base * 1.3;
        text(v.lab, x, ty, ft.lines, ft.size, { fill: C.sub, wt: 800 }); v.boxes.push(textBox(x, ty, ft.lines, ft.size, 'middle'));
        var fn = fit(e.name, nsz, base * 0.72, labW * 0.96, 3, 800), ny = up ? ay - gd / 2 - base * 1.8 - (fn.lines.length - 1) * fn.size * 1.13 : ay + gd / 2 + base * 2.6;
        text(v.lab, x, ny, fn.lines, fn.size, { fill: C.navy, wt: 800 }); v.boxes.push(textBox(x, ny, fn.lines, fn.size, 'middle'));
        v.out = up ? ny - fn.size * 0.85 : ny - fn.size * 0.85 + fn.lines.length * fn.size * 1.13;
        v.up = up; v.disc = box(x, ay, gd, gd);
        return v;
      });
      var timers = [];
      return {
        show: function (st, fwd) {
          timers.forEach(clearTimeout); timers = []; gGap.innerHTML = ''; gTag.innerHTML = '';
          var k = clamp(st.upto, 0, n);
          EV.forEach(function (v, i) {
            var on = i < k;
            if (on) { scaleShow(v.dot, true); v.lab.style.opacity = 1; } else { instant(v.dot, function () { scaleShow(v.dot, false); }); hideNow(v.lab); }
            ring(v.ring, on && st.mark[Ev[i].id] ? 5 : 0);
          });
          var off = k ? plen0 - (xs[k - 1] - ax0) : plen0;
          if (fwd) prog.style.strokeDashoffset = off; else instant(prog, function () { prog.style.strokeDashoffset = off; });
          var occ = [];
          EV.forEach(function (v, i) { if (i < k) occ = occ.concat(v.boxes, [v.disc]); });
          if (st.gap && kind) {
            var a = idx[st.gap[0]], b = idx[st.gap[1]];
            if (a != null && b != null) {
              // the time between two events: the axis between them turns red, and the time sits where it covers nothing
              var g2 = E('g', { 'class': 'tz' }, gGap), xa = Math.min(xs[a], xs[b]), xb = Math.max(xs[a], xs[b]), xm = (xa + xb) / 2;
              E('path', { d: 'M' + (xa + gd / 2) + ' ' + ay + ' H' + (xb - gd / 2), stroke: C.warn, 'stroke-width': base * 0.42, 'stroke-linecap': 'round' }, g2);
              var gw = spanWords(ws[b].v - ws[a].v, kind, s.unit), gsz = base * 0.86, pw = tw(gw, gsz, 800) + gsz * 1.2, ph = gsz * 1.6;
              var gat = placeBox([[xm, ay], [xm, ay - gd / 2 - ph * 0.8], [xm, ay + gd / 2 + ph * 0.8], [xm, ay - gd / 2 - ph * 2.2], [xm, ay + gd / 2 + ph * 2.2]], pw, ph, occ, W, H);
              occ.push(gat[2]);
              pill(g2, gat[0], gat[1], gw, gsz, C.warn, C.white);
              scaleShow(g2, false); timers.push(setTimeout(function () { scaleShow(g2, true); }, fwd ? 500 : 0));
            }
          }
          Object.keys(st.tag).forEach(function (id) {
            var v = EV[idx[id]]; if (!v) return;
            var sz = chipSize(st.tag[id], base * 0.86, labW * 1.3), dy = sz.h / 2 + base * 0.3;
            var at = placeBox([[v.x, v.up ? v.out - dy : v.out + dy], [v.x, v.up ? ay + gd / 2 + dy : ay - gd / 2 - dy]], sz.w, sz.h, occ, W, H);
            occ.push(at[2]); note(gTag, at[0], at[1], st.tag[id], base * 0.86, labW * 1.3, fwd, timers);
          });
        },
        stop: function () { timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- cycle: stages in a loop that repeats ---------- */
  var CYCLE = {
    check: function (s) {
      var P = [], S = s.stages || [], ok = {};
      if (S.length < 3 || S.length > 6) P.push(S.length + ' stages; a cycle holds 3 to 6 - group the rest');
      S.forEach(function (q, i) { ok[q.id] = 1; checkName(P, 'stage ' + (q.id || i + 1), q.name); checkThing(P, 'stage ' + (q.id || i + 1), q.is); });
      checkName(P, 'centre', s.centre);
      idCheck(P, s.steps, ['at', 'mark'], ok); tagCheck(P, s.steps, ok);
      return P;
    },
    state: function (s, n) {
      var st = { at: null, from: null, moved: false, round: false, mark: {}, tag: {} };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.at != null) { st.from = st.at; st.at = x.at; }
        if (i === n) { st.moved = x.at != null; st.round = !!x.round; st.tag = x.tag || {}; refs(x.mark).forEach(function (id) { st.mark[id] = 1; }); }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, S = s.stages, n = S.length, pad = base * 0.8;
      var labW = Math.min(W * 0.22, base * 7.5), labH = base * 3.1, k = Math.min(Math.sin(Math.PI / n) * 0.72, 0.3);
      // a narrow box: the side names keep their longest word whole inside the box - the ring grows smaller, never the type
      S.forEach(function (q, i) {
        if (Math.abs(Math.sin(2 * Math.PI * i / n)) < 0.35) return;
        String(q.name || '').split(/\s+/).forEach(function (w) { labW = Math.max(labW, Math.min(tw(w, Math.max(18, base * 0.8), 800) + 4, W * 0.34)); });
      });
      var R = Math.max(base * 1.8, Math.min(W / 2 - pad - labW - base * 0.5, H / 2 - pad - labH) / (1 + k)), r = R * k;
      var ccx = W / 2, ccy = H / 2, ew = Math.max(5, r * 0.1), ah = ew * 3, carry = tone(s.tone || 'teal'), idx = {};
      function P2(phi, rad) { return [ccx + (rad || R) * Math.sin(phi), ccy - (rad || R) * Math.cos(phi)]; }
      var ang = S.map(function (q, i) { idx[q.id] = i; return 2 * Math.PI * i / n; });
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var gA = E('g', null, svg), gS = E('g', null, svg), gTok = E('g', null, svg), gTag = E('g', null, svg), occ = [];
      if (s.centre) { var fc = fit(s.centre, base * 1.05, base * 0.8, (R - r) * 1.5, 2, 800); midText(svg, ccx, ccy, fc, { fill: C.sub, wt: 800 }); occ.push(midBox(ccx, ccy, fc, 'middle')); }
      var ARC = S.map(function (q, i) {
        var a0 = ang[i] + 2 * Math.asin(Math.min(1, (r + ew) / (2 * R))), tipA = ang[i] + 2 * Math.PI / n - 2 * Math.asin(Math.min(1, r / (2 * R))), a1 = tipA - ah * 0.95 / R, pts = [];
        for (var j = 0; j <= 24; j++) pts.push(P2(a0 + (a1 - a0) * j / 24));
        var v = litLine(gA, pts, ew, carry), tip = P2(tipA), z = pts[pts.length - 1];
        v.head = head(gA, tip, Math.atan2(tip[1] - z[1], tip[0] - z[0]), ah, C.line);
        return v;
      });
      var SV = S.map(function (q, i) {
        var tn = tone(q.tone, i), p = P2(ang[i]), v = { p: p };
        var pos = E('g', { transform: 'translate(' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ')' }, gS);
        v.ring = E('circle', { r: r + ew * 0.9, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, pos);
        E('circle', { r: r, fill: pale(tn, 0.86) }, pos); picture(pos, q.is, tn, r * 1.5);
        var sx = Math.sin(ang[i]), cy = -Math.cos(ang[i]), f, x, y, anchor;
        if (Math.abs(sx) < 0.35) {
          f = fit(q.name, base, base * 0.8, labW * 1.3, 2, 800); anchor = 'middle'; x = p[0];
          y = cy < 0 ? p[1] - r - ew * 1.5 - base * 0.4 - (f.lines.length - 1) * f.size * 1.13 : p[1] + r + ew * 1.5 + f.size * 1.05;
          text(svg, x, y, f.lines, f.size, { wt: 800 });
        } else {
          anchor = sx > 0 ? 'start' : 'end'; x = p[0] + (sx > 0 ? 1 : -1) * (r + ew * 1.5 + base * 0.4);
          f = fit(q.name, base, base * 0.8, Math.min(labW, sx > 0 ? W - pad - x : x - pad), 2, 800);
          y = p[1] - (f.lines.length - 1) * f.size * 0.565 + f.size * 0.36;
          text(svg, x, y, f.lines, f.size, { wt: 800, anchor: anchor });
        }
        v.lab = textBox(x, y, f.lines, f.size, anchor); v.out = [sx, cy];
        occ.push(box(p[0], p[1], 2 * r, 2 * r), v.lab);
        return v;
      });
      var runs = [], timers = [];
      return {
        show: function (st, fwd) {
          runs.forEach(function (q) { q.stop(); }); runs = []; timers.forEach(clearTimeout); timers = []; gTok.innerHTML = ''; gTag.innerHTML = '';
          S.forEach(function (q, i) { ring(SV[i].ring, st.at === q.id || st.mark[q.id] ? ew * 1.2 : 0); });
          var a = idx[st.at], f0 = st.from != null ? idx[st.from] : null, path = [];
          if (st.round && a != null) for (var j = 0; j < n; j++) path.push(ARC[(a + j) % n]);
          else if (st.round) path = ARC.slice();
          else if (st.moved && a != null && f0 != null && f0 !== a) for (j = f0; j !== a; j = (j + 1) % n) path.push(ARC[j]);
          ARC.forEach(function (v) { v.off(); v.head.setAttribute('fill', C.line); });
          if (path.length) {
            if (fwd) journey(gTok, path, r * 0.2, carry, ew, W, H, true, runs);
            else path.forEach(function (v) { instant(v.lit, function () { v.lit.style.strokeDashoffset = 0; }); });
            path.forEach(function (v) { v.head.setAttribute('fill', carry); });
          }
          var taken = occ.slice();
          Object.keys(st.tag).forEach(function (id) {
            var v = SV[idx[id]]; if (!v) return;
            var sz = chipSize(st.tag[id], base * 0.86, labW * 1.2), p = v.p, u = v.out, dIn = r + sz.h / 2 + base * 0.3;
            var at = placeBox([[p[0] - u[0] * dIn * 1.2, p[1] - u[1] * dIn], [p[0], p[1] + (u[1] < 0 ? -1 : 1) * (r + sz.h / 2 + base * 2.6)], [p[0] + (u[0] < 0 ? -1 : 1) * (r + sz.w / 2 + base * 0.4), p[1] + r]], sz.w, sz.h, taken, W, H);
            taken.push(at[2]); note(gTag, at[0], at[1], st.tag[id], base * 0.86, labW * 1.2, fwd, timers);
          });
        },
        stop: function () { runs.forEach(function (q) { q.stop(); }); timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- tree: a whole broken into its parts, and theirs ---------- */
  function treeNodes(s) {
    var out = [];
    (function walk(nd, lv, par) {
      var o = { nd: nd, id: nd.id || nd.name, lv: lv, par: par, kids: [] };
      out.push(o); if (par) par.kids.push(o);
      (nd.parts || []).forEach(function (c) { walk(c, lv + 1, o); });
    })(s.root || {}, 0, null);
    return out;
  }
  function total(o) { return o.kids.length ? o.kids.reduce(function (a, k) { return a + total(k); }, 0) : (+o.nd.value || 0); }
  var TREE = {
    check: function (s) {
      var P = [], N = treeNodes(s), ok = {}, top = N.filter(function (o) { return o.lv === 1; });
      if (!s.root || !s.root.name) P.push('"root": the whole, with its name and its "parts"');
      if (top.length < 2 || top.length > 5) P.push(top.length + ' parts under the whole; a tree shows 2 to 5 - group the rest');
      top.forEach(function (o) { if (o.kids.length > 4) P.push('"' + o.nd.name + '" has ' + o.kids.length + ' parts; at most 4 under one part'); });
      if (N.some(function (o) { return o.lv > 2; })) P.push('a tree is 3 levels at most: the whole, its parts and theirs');
      N.forEach(function (o) {
        if (ok[o.id]) P.push('two parts are called "' + o.id + '" - give one an "id"');
        ok[o.id] = 1; checkName(P, 'part ' + o.id, o.nd.name); if (o.nd.is) checkThing(P, 'part ' + o.id, o.nd.is);
        if (o.nd.value != null && !(typeof o.nd.value === 'number' && o.nd.value >= 0)) P.push('part ' + o.id + ': a value is a number from the source');
      });
      idCheck(P, s.steps, ['mark'], ok); tagCheck(P, s.steps, ok);
      return P;
    },
    state: function (s, n) {
      var st = { show: count(s, 'show', 3), sum: false, mark: {}, tag: {} };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.show != null) st.show = x.show;
        if (x.sum != null) st.sum = !!x.sum;
        if (i === n) { st.tag = x.tag || {}; refs(x.mark).forEach(function (id) { st.mark[id] = 1; }); }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, N = treeNodes(s), root = N[0], top = root.kids, n1 = top.length, pad = base * 0.8;
      var colW = (W - 2 * pad) / n1, maxK = Math.max.apply(null, [0].concat(top.map(function (o) { return o.kids.length; })));
      var hasVal = N.some(function (o) { return o.nd.value != null; }), NV = {}, lw = Math.max(3, base * 0.14);
      function amount(v) { var u = s.unit ? ' ' + s.unit : ''; return v + (v === 1 && /[^s]s$/.test(u) ? u.slice(0, -1) : u); }     /* 1 day, 3 days */
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var gL = E('g', null, svg), gN = E('g', null, svg), gTop = E('g', null, svg), gTag = E('g', null, svg);
      function lines(p, d) { return E('path', { d: d, fill: 'none', stroke: C.line, 'stroke-width': lw, 'stroke-linejoin': 'round' }, p); }
      // the whole: its picture with its name beside it, its total beside the name
      var gR = Math.min(H * 0.14, 100), ry = pad + gR / 2, rf = fit(root.nd.name, base * 1.15, base * 0.85, W * 0.42, 2, 800);
      var rW = Math.max.apply(null, rf.lines.map(function (l) { return tw(l, rf.size, 800); }));
      var rv = NV[root.id] = { g: E('g', { 'class': 'tr' }, gN), o: root }, rx = W / 2 - (gR + base * 0.5 + rW) / 2 + gR / 2;
      if (!root.nd.is) rx = W / 2 - rW / 2 - base * 0.6;
      if (root.nd.is) { var rp = E('g', { transform: 'translate(' + rx.toFixed(1) + ' ' + ry.toFixed(1) + ')' }, rv.g); E('circle', { r: gR / 2, fill: pale(tone('navy'), 0.86) }, rp); picture(rp, root.nd.is, C.navy, gR * 0.8); }
      var rnx = root.nd.is ? rx + gR / 2 + base * 0.5 : W / 2 - rW / 2;
      midText(rv.g, rnx, ry, rf, { anchor: 'start', fill: C.navy, wt: 900 });
      rv.box = root.nd.is ? { x0: rx - gR / 2, y0: ry - gR / 2, x1: rnx + rW, y1: ry + gR / 2 } : midBox(rnx, ry, rf, 'start');
      rv.ring = E('rect', { x: rv.box.x0 - 12, y: rv.box.y0 - 10, width: rv.box.x1 - rv.box.x0 + 24, height: rv.box.y1 - rv.box.y0 + 20, rx: base * 0.5, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gTop);
      rv.sumAt = [rnx + rW + base * 0.6, ry];
      // the parts: a row of pictures (or named cards) on a bus line under the whole
      var busY = pad + gR + base * 0.6, anyPic = top.some(function (o) { return o.nd.is; });
      var g1 = anyPic ? Math.min(colW * 0.5, H * 0.13, 110) : base * 2.2, y1 = busY + base * 0.6 + g1 / 2, nameH = 0;
      var fx = top.map(function (o) { return anyPic ? fit(o.nd.name, base * 0.95, base * 0.75, colW * 0.92, 2, 800) : null; });
      fx.forEach(function (f) { if (f) nameH = Math.max(nameH, f.lines.length * f.size * 1.13); });
      var sumY = y1 + g1 / 2 + nameH + base * 0.85, spineTop = sumY + (hasVal ? base * 1.0 : -base * 0.5) + base * 0.4;
      var busG = E('g', { 'class': 'tr' }, gL), x1s = top.map(function (o, i) { return pad + colW * (i + 0.5); });
      lines(busG, 'M' + W / 2 + ' ' + (pad + gR) + ' V' + busY + (n1 > 1 ? ' M' + x1s[0] + ' ' + busY + ' H' + x1s[n1 - 1] : '') + x1s.map(function (x) { return ' M' + x + ' ' + busY + ' V' + (y1 - g1 / 2); }).join(''));
      var cardTop = spineTop + base * 0.3, gapC = base * 0.3, ch = maxK ? Math.min(base * 2.7, (H - pad - cardTop) / maxK - gapC) : 0;
      top.forEach(function (o, i) {
        var x = x1s[i], tn = tone(o.nd.tone, i), v = NV[o.id] = { g: E('g', { 'class': 'tr' }, gN), o: o, tone: tn };
        if (anyPic) {
          var pp = E('g', { transform: 'translate(' + x.toFixed(1) + ' ' + y1.toFixed(1) + ')' }, v.g);
          E('circle', { r: g1 / 2, fill: pale(tn, 0.86) }, pp); if (o.nd.is) picture(pp, o.nd.is, tn, g1 * 0.8);
          text(v.g, x, y1 + g1 / 2 + fx[i].size * 1.05, fx[i].lines, fx[i].size, { wt: 800 });
          v.box = { x0: x - g1 / 2, y0: y1 - g1 / 2, x1: x + g1 / 2, y1: y1 + g1 / 2 + nameH + base * 0.2 };
          var nw = Math.max.apply(null, fx[i].lines.map(function (l) { return tw(l, fx[i].size, 800); }));
          v.box.x0 = Math.min(v.box.x0, x - nw / 2); v.box.x1 = Math.max(v.box.x1, x + nw / 2);
        } else {
          var c = chip(v.g, x, y1, o.nd.name, base * 0.95, colW * 0.92, tn, C.white);
          v.box = box(x, y1, c.w, c.h);
        }
        v.ring = E('rect', { x: v.box.x0 - 12, y: v.box.y0 - 12, width: v.box.x1 - v.box.x0 + 24, height: v.box.y1 - v.box.y0 + 24, rx: base * 0.6, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gTop);
        v.sumAt = [x, sumY];
        if (!o.kids.length && o.nd.value != null) text(v.g, x, sumY + base * 0.3, amount(o.nd.value), base * 0.85, { fill: C.sub, wt: 800 });
        // its own parts: cards down a spine on the left of the column
        if (!o.kids.length) return;
        var c0 = pad + colW * i, sx = c0 + colW * 0.07, kx0 = c0 + colW * 0.15, kx1 = c0 + colW * 0.96, kg = E('g', { 'class': 'tr' }, gL);
        var lastY = cardTop + (o.kids.length - 0.5) * (ch + gapC);
        lines(kg, 'M' + x + ' ' + (spineTop - base * 0.4) + ' V' + spineTop + ' H' + sx + ' V' + lastY + o.kids.map(function (k, j) { var yy = cardTop + (j + 0.5) * (ch + gapC); return ' M' + sx + ' ' + yy + ' H' + kx0; }).join(''));
        v.kidLines = kg;
        o.kids.forEach(function (k, j) {
          var yy = cardTop + (j + 0.5) * (ch + gapC), kv = NV[k.id] = { g: E('g', { 'class': 'tr' }, gN), o: k };
          E('rect', { x: kx0, y: yy - ch / 2, width: kx1 - kx0, height: ch, rx: base * 0.35, fill: pale(tn, 0.9), stroke: tn, 'stroke-width': 2 }, kv.g);
          var vw = k.nd.value != null ? tw(amount(k.nd.value), base * 0.8, 800) + base * 0.5 : 0, tx = kx0 + base * 0.4, gk = k.nd.is ? Math.min(ch * 0.8, base * 1.8) : 0;
          if (gk) { var kp = E('g', { transform: 'translate(' + (tx + gk / 2).toFixed(1) + ' ' + yy.toFixed(1) + ')' }, kv.g); picture(kp, k.nd.is, tn, gk); tx += gk + base * 0.3; }
          var kf = fit(k.nd.name, base * 0.86, base * 0.66, kx1 - tx - vw - base * 0.3, 2, 800);
          midText(kv.g, tx, yy, kf, { anchor: 'start', fill: C.ink, wt: 800, halo: false });
          if (vw) text(kv.g, kx1 - base * 0.35, yy + base * 0.28, amount(k.nd.value), base * 0.8, { anchor: 'end', fill: C.sub, wt: 800, halo: false });
          kv.box = { x0: kx0, y0: yy - ch / 2, x1: kx1, y1: yy + ch / 2 };
          kv.ring = E('rect', { x: kx0 - 5, y: yy - ch / 2 - 5, width: kx1 - kx0 + 10, height: ch + 10, rx: base * 0.45, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gTop);
          kv.right = [kx1, yy];
        });
      });
      var timers = [], gSum = E('g', null, svg);
      function showG(g, on) { if (on) { g.style.opacity = 1; g.style.transform = 'translateY(0px)'; } else instant(g, function () { g.style.opacity = 0; g.style.transform = 'translateY(-' + Math.round(base) + 'px)'; }); }
      return {
        show: function (st, fwd) {
          timers.forEach(clearTimeout); timers = []; gSum.innerHTML = ''; gTag.innerHTML = '';
          var occ = [];
          N.forEach(function (o) {
            var v = NV[o.id], on = o.lv < st.show;
            showG(v.g, on); if (v.kidLines) showG(v.kidLines, st.show > 2);
            ring(v.ring, on && st.mark[o.id] ? 5 : 0);
            if (on) occ.push(v.box);
          });
          showG(busG, st.show > 1);
          if (st.sum && hasVal) {
            [root].concat(top).forEach(function (o) {
              var v = NV[o.id]; if (!o.kids.length || o.lv >= st.show) return;
              var words = (o === root ? 'Total ' : '') + amount(total(o)), sz = base * 0.82, w = tw(words, sz, 800) + sz * 1.2;
              var pg = pill(gSum, o === root ? Math.min(v.sumAt[0] + w / 2, W - pad - w / 2) : v.sumAt[0], v.sumAt[1], words, sz, C.navy, C.white, 'tz');
              occ.push(box(o === root ? Math.min(v.sumAt[0] + w / 2, W - pad - w / 2) : v.sumAt[0], v.sumAt[1], w, sz * 1.6));
              scaleShow(pg, false); timers.push(setTimeout(function () { scaleShow(pg, true); }, fwd ? 300 : 0));
            });
          }
          Object.keys(st.tag).forEach(function (id) {
            var v = NV[id]; if (!v) return;
            var tmw = Math.max(colW * 0.5 - base * 0.3, base * 3.5), sz = chipSize(st.tag[id], base * 0.86, tmw), b = v.box, cyy = (b.y0 + b.y1) / 2, cxx = (b.x0 + b.x1) / 2;
            var at = placeBox([[b.x1 + sz.w / 2 + base * 0.3, cyy], [b.x0 - sz.w / 2 - base * 0.3, cyy], [cxx, b.y0 - sz.h / 2 - base * 0.3], [cxx, b.y1 + sz.h / 2 + base * 0.3],
              [b.x1 + sz.w / 2 + base * 0.3, b.y0 - sz.h / 2], [b.x0 - sz.w / 2 - base * 0.3, b.y0 - sz.h / 2]], sz.w, sz.h, occ, W, H);
            occ.push(at[2]); note(gTag, at[0], at[1], st.tag[id], base * 0.86, tmw, fwd, timers);
          });
        },
        stop: function () { timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- matrix: a grid of two scales, cells marked or things placed in them ---------- */
  function cellOf(at, rows, cols) {
    if (!at || at.length !== 2) return null;
    function one(v, list) { if (typeof v === 'number') return v >= 1 && v <= list.length ? v - 1 : -1; var k = list.map(function (q) { return String(q).toLowerCase(); }).indexOf(String(v).toLowerCase()); return k; }
    var c = one(at[0], cols), r = one(at[1], rows);
    return c < 0 || r < 0 ? null : [c, r];
  }
  var MATRIX = {
    check: function (s) {
      var P = [], R = s.rows || [], Cc = s.cols || [], I = s.items || [], ok = {}, cells = s.cells || [];
      if (R.length < 2 || R.length > 5) P.push(R.length + ' rows; a matrix has 2 to 5');
      if (Cc.length < 2 || Cc.length > 5) P.push(Cc.length + ' columns; a matrix has 2 to 5');
      R.forEach(function (q) { checkName(P, 'row', q); }); Cc.forEach(function (q) { checkName(P, 'column', q); });
      checkName(P, 'x', s.x); checkName(P, 'y', s.y);
      if (cells.length && cells.length !== R.length) P.push('"cells": one list for each row');
      cells.forEach(function (row, r) { if ((row || []).length !== Cc.length) P.push('cells row ' + (r + 1) + ': one entry for each column'); (row || []).forEach(function (w) { if (w && (nwords(w) > 2 || String(w).length > 12)) P.push('cell "' + w + '": at most 2 short words'); }); });
      if (I.length > 8) P.push(I.length + ' items; a matrix holds at most 8 - show the ones this slide teaches');
      var pos = {};
      I.forEach(function (it, i) {
        ok[it.id] = 1; checkName(P, 'item ' + (it.id || i + 1), it.name);
        var c = cellOf(it.at, R, Cc); if (!c) P.push('item ' + (it.id || i + 1) + ': "at" is [column, row], by name or by number from 1');
        else { pos[it.id] = c; if (cells[c[1]] && cells[c[1]][c[0]]) P.push('item ' + it.id + ' sits on the words of a cell'); }
      });
      (s.steps || []).forEach(function (x, j) {
        if (x.move) Object.keys(x.move).forEach(function (id) { var c = cellOf(x.move[id], R, Cc); if (!ok[id]) P.push('step ' + (j + 1) + ' move names "' + id + '", not drawn'); else if (!c) P.push('step ' + (j + 1) + ' move: [column, row] in the grid'); else pos[id] = c; });
        var per = {}; Object.keys(pos).forEach(function (id) { var k = pos[id].join(','); per[k] = (per[k] || 0) + 1; if (per[k] === 3) P.push('step ' + (j + 1) + ': three items in one cell; at most 2'); });
        if (x.row != null && !(x.row >= 1 && x.row <= R.length)) P.push('step ' + (j + 1) + ' row: a number from 1 to ' + R.length);
        if (x.col != null && !(x.col >= 1 && x.col <= Cc.length)) P.push('step ' + (j + 1) + ' col: a number from 1 to ' + Cc.length);
        if (x.cell != null && !cellOf(x.cell, R, Cc)) P.push('step ' + (j + 1) + ' cell: [column, row] in the grid');
      });
      idCheck(P, s.steps, ['show', 'mark'], ok); tagCheck(P, s.steps, ok);
      return P;
    },
    state: function (s, n) {
      var I = s.items || [], st = { shown: {}, at: {}, row: null, col: null, cell: null, mark: {}, tag: {} };
      var gated = (s.steps || []).some(function (x) { return x.show != null; });
      I.forEach(function (it) { st.at[it.id] = cellOf(it.at, s.rows, s.cols); if (!gated) st.shown[it.id] = 1; });
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        refs(x.show).forEach(function (id) { st.shown[id] = 1; });
        if (x.move) Object.keys(x.move).forEach(function (id) { st.at[id] = cellOf(x.move[id], s.rows, s.cols); });
        if (i === n) { st.row = x.row || null; st.col = x.col || null; st.cell = x.cell ? cellOf(x.cell, s.rows, s.cols) : null; st.tag = x.tag || {}; refs(x.mark).forEach(function (id) { st.mark[id] = 1; }); }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, R = s.rows, Cc = s.cols, nR = R.length, nC = Cc.length, I = s.items || [], pad = base * 0.8;
      var topY = pad + (s.x ? base * 1.3 : 0), hh = base * 2.5, hs = base * 0.86;
      var rw = Math.min(W * 0.26, Math.max.apply(null, R.concat(s.y ? [s.y] : []).map(function (q) { return Math.min(tw(q, hs, 800), W * 0.24); })) + base * 0.9);
      var gx0 = pad + rw, gx1 = W - pad, gy0 = topY + hh, gy1 = H - pad, cw = (gx1 - gx0) / nC, chh = (gy1 - gy0) / nR;
      // a tag goes in its own cell when it wraps to fit the cell's width and the cell has room for the items and the tag;
      // otherwise the grid gives up a strip below it and the tag stands there, joined to its item by a line
      var tagGap = base * 0.25, tagIn = true, stripH = 0, tagMax = 0;
      (s.steps || []).forEach(function (x, j) {
        if (!x.tag) return;
        var st0 = MATRIX.state(s, j), cellN = {}, cellH = {};
        I.forEach(function (it) { if (st0.shown[it.id] && st0.at[it.id]) { var k = st0.at[it.id].join(','); cellN[k] = (cellN[k] || 0) + 1; cellH[k] = (cellH[k] || 0) + chipSize(it.name, base * 0.8, cw * 0.92).h; } });
        Object.keys(x.tag).forEach(function (id) {
          if (!st0.shown[id] || !st0.at[id]) return;
          var k = st0.at[id].join(','), z = chipSize(x.tag[id], base * 0.86, cw - 12), zw = chipSize(x.tag[id], base * 0.86, W * 0.6);
          tagMax = Math.max(tagMax, zw.h);
          if (z.w > cw - 12 + 0.5 || cellH[k] + (cellN[k] - 1) * base * 0.2 + z.h + tagGap + base * 0.2 > chh - 4) tagIn = false;
        });
      });
      if (tagMax && !tagIn) { stripH = tagMax + base * 0.9; gy1 = H - pad - stripH; chh = (gy1 - gy0) / nR; }
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var gG = E('g', null, svg), gRing = E('g', null, svg), gLead = E('g', null, svg), gI = E('g', null, svg), gTag = E('g', null, svg), occ = [];
      if (s.x) { var fxn = fit(s.x, base * 0.86, base * 0.7, gx1 - gx0, 1, 800); text(gG, (gx0 + gx1) / 2, topY - base * 0.45, fxn.lines, fxn.size, { fill: C.sub }); occ.push(textBox((gx0 + gx1) / 2, topY - base * 0.45, fxn.lines, fxn.size, 'middle')); }
      if (s.y) { var fyn = fit(s.y, base * 0.86, base * 0.7, rw - base * 0.5, 2, 800); text(gG, gx0 - base * 0.4, gy0 - base * 0.45 - (fyn.lines.length - 1) * fyn.size * 1.13, fyn.lines, fyn.size, { fill: C.sub, anchor: 'end' }); }
      var heatC = [C.goodWash, C.amberWash, C.warnWash];
      for (var r = 0; r < nR; r++) for (var c = 0; c < nC; c++) {
        var score = (nR - r) * (c + 1) / (nR * nC), fill = s.heat ? heatC[score <= 0.25 ? 0 : score <= 0.5 ? 1 : 2] : C.soft;
        E('rect', { x: gx0 + c * cw + 2, y: gy0 + r * chh + 2, width: cw - 4, height: chh - 4, rx: base * 0.3, fill: fill }, gG);
        var w = s.cells && s.cells[r] && s.cells[r][c];
        if (w) { var fw = fit(w, base * 1.0, base * 0.7, cw * 0.86, 1, 800); midText(gG, gx0 + (c + 0.5) * cw, gy0 + (r + 0.5) * chh, fw, { fill: C.navy, wt: 900, halo: false }); }
      }
      R.forEach(function (q, i) { var f = fit(q, hs, base * 0.7, rw - base * 0.5, 2, 800); midText(gG, gx0 - base * 0.4, gy0 + (i + 0.5) * chh, f, { anchor: 'end', fill: C.navy }); occ.push(midBox(gx0 - base * 0.4, gy0 + (i + 0.5) * chh, f, 'end')); });
      Cc.forEach(function (q, i) { var f = fit(q, hs, base * 0.7, cw * 0.94, 2, 800), y = gy0 - base * 0.45 - (f.lines.length - 1) * f.size * 1.13; text(gG, gx0 + (i + 0.5) * cw, y, f.lines, f.size, { fill: C.navy }); occ.push(textBox(gx0 + (i + 0.5) * cw, y, f.lines, f.size, 'middle')); });
      var rowRing = E('rect', { x: pad, y: 0, width: gx1 - pad, height: chh, rx: base * 0.4, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gRing);
      var colRing = E('rect', { x: 0, y: topY - base * 0.2, width: cw, height: gy1 - topY + base * 0.2, rx: base * 0.4, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gRing);
      var cellRing = E('rect', { x: 0, y: 0, width: cw, height: chh, rx: base * 0.4, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gRing);
      var IV = {};
      I.forEach(function (it, i) {
        var v = IV[it.id] = { g: E('g', { 'class': 'tr' }, gI) };
        v.c = chip(v.g, 0, 0, it.name, base * 0.8, cw * 0.92, tone(it.tone, i), C.white);
        v.ring = E('rect', { x: -v.c.w / 2 - 5, y: -v.c.h / 2 - 5, width: v.c.w + 10, height: v.c.h + 10, rx: Math.min(v.c.h / 2 + 5, base), fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, v.g);
      });
      var timers = [];
      return {
        show: function (st, fwd) {
          timers.forEach(clearTimeout); timers = []; gTag.innerHTML = ''; gLead.innerHTML = '';
          if (st.row) rowRing.setAttribute('y', gy0 + (st.row - 1) * chh);
          if (st.col) colRing.setAttribute('x', gx0 + (st.col - 1) * cw);
          if (st.cell) { cellRing.setAttribute('x', gx0 + st.cell[0] * cw); cellRing.setAttribute('y', gy0 + st.cell[1] * chh); }
          ring(rowRing, st.row ? 5 : 0); ring(colRing, st.col ? 5 : 0); ring(cellRing, st.cell ? 5 : 0);
          var per = {}, boxes = occ.slice();
          I.forEach(function (it) { if (st.shown[it.id] && st.at[it.id]) { var k = st.at[it.id].join(','); (per[k] = per[k] || []).push(it.id); } });
          // a cell with a tag in it lifts its items by half the tag's height, so the items and the tag are centred together
          var lift = {}, tsz = {};
          Object.keys(st.tag).forEach(function (id) {
            if (!IV[id] || !st.shown[id] || !st.at[id]) return;
            tsz[id] = chipSize(st.tag[id], base * 0.86, tagIn ? cw - 12 : W * 0.6);
            if (tagIn) { var k = st.at[id].join(','); lift[k] = Math.max(lift[k] || 0, tsz[id].h + tagGap); }
          });
          I.forEach(function (it) {
            var v = IV[it.id], on = !!st.shown[it.id] && !!st.at[it.id];
            ring(v.ring, on && st.mark[it.id] ? 5 : 0);
            if (!on) { hideNow(v.g); return; }
            var a = st.at[it.id], grp = per[a.join(',')], j = grp.indexOf(it.id), y = gy0 + (a[1] + 0.5) * chh - (lift[a.join(',')] || 0) / 2, x = gx0 + (a[0] + 0.5) * cw;
            if (grp.length === 2) { var h0 = IV[grp[0]].c.h, h1 = IV[grp[1]].c.h, gap = base * 0.2; y += j ? (h0 + gap) / 2 : -(h1 + gap) / 2; }
            var was = v.g.style.opacity === '1';
            if (fwd && was) v.g.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
            else instant(v.g, function () { v.g.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)'; });
            v.g.style.opacity = 1; v.x = x; v.y = y;
            boxes.push(box(x, y, v.c.w, v.c.h));
          });
          Object.keys(st.tag).forEach(function (id) {
            var v = IV[id]; if (!v || !st.shown[id]) return;
            var a = st.at[id], sz = tsz[id], mw = tagIn ? cw - 12 : W * 0.6, cx0 = gx0 + a[0] * cw, cy0 = gy0 + a[1] * chh, at;
            if (tagIn) {
              var grp = per[a.join(',')], bot = Math.max.apply(null, grp.map(function (q) { return IV[q].y + IV[q].c.h / 2; }));
              at = placeBox([[cx0 + cw / 2, bot + tagGap + sz.h / 2]], sz.w, sz.h, boxes, W, H);
            } else {
              var tx = clamp(cx0 + cw / 2, gx0 + sz.w / 2, gx1 - sz.w / 2), ty = gy1 + base * 0.6 + sz.h / 2;
              at = [tx, ty, box(tx, ty, sz.w, sz.h)];
              var lead = E('g', { 'class': 'tz', 'data-leader': '' }, gLead);
              E('path', { d: 'M' + tx.toFixed(1) + ' ' + (ty - sz.h / 2).toFixed(1) + ' L' + (cx0 + cw / 2).toFixed(1) + ' ' + (v.y + v.c.h / 2 + 3).toFixed(1), stroke: C.amberInk, 'stroke-width': 3, 'stroke-linecap': 'round', fill: 'none', 'data-may-overlap': '', 'data-no-contain': '' }, lead);
              scaleShow(lead, false); timers.push(setTimeout(function () { scaleShow(lead, true); }, fwd ? 320 : 0));
            }
            boxes.push(at[2]); note(gTag, at[0], at[1], st.tag[id], base * 0.86, mw, fwd, timers);
          });
        },
        stop: function () { timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- gantt: tasks on a calendar; code works out the dates, the float and the critical path ---------- */
  function schedule(s, delay) {
    var T = s.tasks || [], by = {}, succ = {}, es = {}, lf = {}, busy = {}, out = {};
    T.forEach(function (t) { by[t.id] = t; succ[t.id] = []; });
    T.forEach(function (t) { refs(t.after).forEach(function (p) { if (succ[p]) succ[p].push(t.id); }); });
    function dur(t) { return t.milestone ? 0 : (+t.days || 0) + ((delay && delay[t.id]) || 0); }
    function ES(id) {
      if (id in es) return es[id]; if (busy[id]) return 0; busy[id] = 1;
      var v = +by[id].from || 0; refs(by[id].after).forEach(function (p) { if (by[p]) v = Math.max(v, ES(p) + dur(by[p])); });
      return (es[id] = v);
    }
    T.forEach(function (t) { ES(t.id); });
    var end = Math.max.apply(null, [0].concat(T.map(function (t) { return es[t.id] + dur(t); }))); busy = {};
    function LF(id) {
      if (id in lf) return lf[id]; if (busy[id]) return end; busy[id] = 1;
      var v = end; succ[id].forEach(function (q) { v = Math.min(v, LF(q) - dur(by[q])); });
      return (lf[id] = v);
    }
    T.forEach(function (t) { var d = dur(t), f = LF(t.id) - es[t.id] - d; out[t.id] = { s: es[t.id], d: d, f: Math.max(0, f), crit: f < 1e-9 }; });
    out._end = end;
    return out;
  }
  var GANTT = {
    check: function (s) {
      var P = [], T = s.tasks || [], ok = {};
      if (T.length < 2 || T.length > 8) P.push(T.length + ' tasks; a gantt shows 2 to 8 - group the rest');
      T.forEach(function (t, i) { ok[t.id] = 1; checkName(P, 'task ' + (t.id || i + 1), t.name); if (!t.milestone && !(t.days > 0)) P.push('task ' + (t.id || i + 1) + ': "days", how long it takes'); });
      T.forEach(function (t) { refs(t.after).forEach(function (p) { if (!ok[p]) P.push('task ' + t.id + ' comes after "' + p + '", not drawn'); }); });
      idCheck(P, s.steps, ['mark'], ok); tagCheck(P, s.steps, ok);
      return P;
    },
    state: function (s, n) {
      var st = { upto: count(s, 'upto', s.tasks.length), crit: false, delay: {}, mark: {}, tag: {} };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.upto != null) st.upto = x.upto;
        if (x.critical != null) st.crit = !!x.critical;
        if (x.delay) Object.keys(x.delay).forEach(function (id) { st.delay[id] = (st.delay[id] || 0) + x.delay[id]; });
        if (i === n) { st.tag = x.tag || {}; refs(x.mark).forEach(function (id) { st.mark[id] = 1; }); }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, T = s.tasks, n = T.length, pad = base * 0.8, week = s.unit === 'week', ab = week ? 'wk' : 'd';
      // the scale holds every step's plan, so it never jumps while the steps are walked
      var acc = {}, plan0 = schedule(s, {}), span = plan0._end;
      s.steps.forEach(function (x) { if (x.delay) { Object.keys(x.delay).forEach(function (k) { acc[k] = (acc[k] || 0) + x.delay[k]; }); span = Math.max(span, schedule(s, acc)._end); } });
      span = Math.max(1, span);
      var d0 = s.start ? when(s.start) : null; if (d0 && !d0.date) d0 = null;
      var hs = Math.max(18, base * 0.72), nameW = Math.min(W * 0.3, Math.max.apply(null, T.map(function (t) { return tw(t.name, base * 0.9, 800); })) + base * 1.1);
      // a milestone's diamond and the arrow into its side stay inside the box
      var gx0 = pad + nameW, gx1 = W - pad - (T.some(function (t) { return t.milestone; }) ? base * 2.2 : base * 0.3), dw = (gx1 - gx0) / span;
      var topY = pad, daily = d0 && !week, hh = daily ? base * 2.3 : base * 1.5, rowsY = topY + hh, endRoom = base * 2.3;
      var rh = Math.min((H - pad - rowsY - endRoom) / n, base * 2.9), bh = rh * 0.56, rowsEnd = rowsY + n * rh;
      function X(u) { return gx0 + u * dw; }
      function dayOf(u) { return d0 ? d0.v + u * (week ? 7 : 1) : 0; }
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      var gGrid = E('g', null, svg), gBars = E('g', null, svg), gLinks = E('g', null, svg), gTop = E('g', null, svg), gTag = E('g', null, svg), occ = [];
      // the calendar head: dates (and weekdays, weekends shaded) when a start date is given, else Day / Week numbers
      var lbl = function (u) { return d0 ? (daily ? String(new Date(dayOf(u) * 864e5).getUTCDate()) : dateWords(dayOf(u))) : String(u + 1); };
      var step = [1, 2, 3, 5, 7, 14, 28].filter(function (k) { return k * dw >= Math.max.apply(null, [0, 1, span - 1].map(function (u) { return tw(lbl(u), hs, 700); })) + 8; })[0] || 28;
      if (daily) for (var u = 0; u < span; u++) { var wd = new Date(dayOf(u) * 864e5).getUTCDay(); if (wd === 0 || wd === 6) E('rect', { x: X(u), y: rowsY - base * 0.2, width: dw, height: rowsEnd - rowsY + base * 0.2, fill: C.soft }, gGrid); }
      // the pale unit lines run behind the bars: a bar's own label sits on one wherever the bar is an even number long
      for (u = 0; u <= span; u++) if (dw >= 6 || u % step === 0) E('path', { d: 'M' + X(u).toFixed(1) + ' ' + (rowsY - base * 0.2) + ' V' + rowsEnd, stroke: C.ghost, 'stroke-width': 1.5, 'data-may-overlap': '' }, gGrid);
      for (u = 0; u < span; u += step) {
        text(gGrid, X(u + (step === 1 ? 0.5 : 0)), rowsY - base * 0.45, lbl(u), hs, { fill: C.sub, wt: 700, anchor: step === 1 ? 'middle' : 'start' });
        if (daily && step === 1 && dw >= tw('W', hs, 700) + 4) text(gGrid, X(u + 0.5), rowsY - base * 1.45, WD[new Date(dayOf(u) * 864e5).getUTCDay()], hs, { fill: C.sub, wt: 700 });
      }
      var headWord = d0 ? (daily ? MON[new Date(d0.v * 864e5).getUTCMonth()] + ' ' + new Date(d0.v * 864e5).getUTCFullYear() : 'Week of') : week ? 'Week' : 'Day';
      text(gGrid, pad, rowsY - base * 0.45, headWord, hs, { fill: C.sub, wt: 800, anchor: 'start' });
      occ.push({ x0: pad, y0: topY, x1: W - pad, y1: rowsY });
      var TV = {}, carry = tone(s.tone || 'blue');
      T.forEach(function (t, i) {
        var y = rowsY + (i + 0.5) * rh, v = TV[t.id] = { y: y, t: t };
        E('path', { d: 'M' + pad + ' ' + (rowsY + (i + 1) * rh).toFixed(1) + ' H' + gx1, stroke: C.ghost, 'stroke-width': 1.5 }, gGrid);
        var f = fit(t.name, base * 0.9, base * 0.7, nameW - base * 0.5, 2, 800);
        midText(gGrid, pad, y, f, { anchor: 'start', fill: C.ink, wt: 800 });
        occ.push(midBox(pad, y, f, 'start'));
        v.g = E('g', null, gBars);
        v.fl = E('rect', { y: y - bh * 0.42, height: bh * 0.84, rx: 3, fill: pale(carry, 0.82), stroke: C.sub, 'stroke-width': 2.5, 'stroke-dasharray': '6 4' }, v.g);
        if (t.milestone) v.bar = E('path', { fill: C.navy, 'class': 'tc' }, v.g);
        else { v.bar = E('rect', { y: y - bh / 2, height: bh, rx: Math.min(6, bh * 0.2), fill: carry, 'class': 'tc' }, v.g); v.txt = text(v.g, 0, y + hs * 0.36, '', hs, { fill: C.white, wt: 800, halo: false }); }
        v.ring = E('rect', { y: y - bh / 2 - 6, height: bh + 12, rx: base * 0.4, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gTop);
      });
      var endG = E('g', { 'class': 'tc' }, gTop), endLine = E('path', { stroke: C.navy, 'stroke-width': 3, 'stroke-dasharray': '8 6' }, endG), endT = text(endG, 0, rowsEnd + base * 1.35, '', Math.max(18, base * 0.82), { fill: C.navy, wt: 800 });
      var legend = E('g', { 'class': 'tc' }, gTop);
      E('rect', { x: pad, y: rowsEnd + base * 0.75, width: base * 0.9, height: base * 0.6, rx: 3, fill: C.warn }, legend);
      text(legend, pad + base * 1.2, rowsEnd + base * 1.3, 'Critical path', Math.max(18, base * 0.72), { anchor: 'start', fill: C.warn, wt: 800 });
      var cur = null, run = null, timers = [];
      function place(geo, st) {
        T.forEach(function (t, i) {
          var v = TV[t.id], p = geo[t.id], on = i < st.upto, x = X(p.s), w = p.d * dw * (p.grow == null ? 1 : p.grow);
          v.g.style.opacity = on ? 1 : 0;
          if (t.milestone) { var q = bh * 0.55; v.bar.setAttribute('d', 'M' + x + ' ' + (v.y - q) + ' l' + q + ' ' + q + ' l' + (-q) + ' ' + q + ' l' + (-q) + ' ' + (-q) + ' Z'); }
          else {
            v.bar.setAttribute('x', x.toFixed(1)); v.bar.setAttribute('width', Math.max(0, w).toFixed(1));
            var words = p.d + ' ' + ab, fits = tw(words, hs, 800) + 10 < w;
            v.txt.setAttribute('x', (x + w / 2).toFixed(1)); v.txt.querySelector('tspan').setAttribute('x', (x + w / 2).toFixed(1)); setText(v.txt, fits ? words : '');
          }
        });
      }
      function links(plan, st) {
        gLinks.innerHTML = '';
        var arrive = {}, lw = Math.max(2.5, base * 0.1), ah = Math.max(base * 0.42, 8);
        T.forEach(function (t, i) {
          if (i >= st.upto) return;
          refs(t.after).forEach(function (pid) {
            var pi = T.indexOf(TV[pid].t); if (pi >= st.upto) return;
            var a = plan[pid], b = plan[t.id], xe = X(a.s + a.d), y1 = TV[pid].y, y2 = TV[t.id].y, xb = X(b.s), xj = xe + Math.min(base * 0.5, dw * 0.45), down = y2 > y1 ? 1 : -1, pts, tip, ang;
            var q = bh * 0.55;
            if (t.milestone && xb - q < xj + base * 0.5) {
              // into a milestone just after its task: round the diamond and in at its right point
              var xr = xb + q + base * 0.8;
              pts = [[xe, y1], [xr, y1], [xr, y2], [xb + q + ah * 0.95, y2]]; tip = [xb + q, y2]; ang = Math.PI;
            } else if (t.milestone) { pts = [[xe, y1], [xj, y1], [xj, y2], [xb - q - ah * 0.95, y2]]; tip = [xb - q, y2]; ang = 0; }
            else if (xb >= xj + base * 0.5) { pts = [[xe, y1], [xj, y1], [xj, y2], [xb - ah * 0.95, y2]]; tip = [xb, y2]; ang = 0; }
            else { var yt = y2 - down * (t.milestone ? bh * 0.55 : bh / 2); pts = [[xe, y1], [xj, y1], [xj, yt - down * ah * 0.95]]; tip = [xj, yt]; ang = down > 0 ? Math.PI / 2 : -Math.PI / 2; }
            E('path', { d: dPath(pts, 0), fill: 'none', stroke: C.ink, 'stroke-width': lw, 'stroke-linejoin': 'round' }, gLinks);
            arrive[tip[0].toFixed(0) + ',' + tip[1].toFixed(0)] = [tip, ang];        /* two links into one point share one arrowhead */
          });
        });
        Object.keys(arrive).forEach(function (k) { head(gLinks, arrive[k][0], arrive[k][1], ah, C.ink); });
      }
      return {
        show: function (st, fwd) {
          if (run) run.stop(); run = null; timers.forEach(clearTimeout); timers = []; gTag.innerHTML = '';
          var plan = schedule(s, st.delay), from = cur || plan;
          var growing = T.filter(function (t, i) { return i < st.upto && (!cur || cur._upto <= i); });
          hideNow(gLinks);
          function frame(k) {
            var geo = {};
            T.forEach(function (t) { var a = from[t.id], b = plan[t.id]; geo[t.id] = { s: a.s + (b.s - a.s) * k, d: a.d + (b.d - a.d) * k, grow: fwd && growing.indexOf(t) >= 0 ? k : 1 }; });
            place(geo, st);
          }
          var done = function () {
            links(plan, st); gLinks.style.opacity = 1;
            var all = st.upto >= n, taken = occ.slice();
            T.forEach(function (t, i) {
              var v = TV[t.id], p = plan[t.id], on = i < st.upto, crit = st.crit && p.crit;
              v.bar.setAttribute('fill', crit ? C.warn : t.milestone ? C.navy : carry);
              v.fl.setAttribute('x', X(p.s + p.d).toFixed(1)); v.fl.setAttribute('width', (p.f * dw).toFixed(1));
              if (st.crit && on && p.f > 0) fade(v.fl, true); else hideNow(v.fl);
              var x0 = X(p.s) - (t.milestone ? bh * 0.55 : 0), x1 = X(p.s + p.d) + (t.milestone ? bh * 0.55 : 0);
              v.ring.setAttribute('x', (x0 - 6).toFixed(1)); v.ring.setAttribute('width', (x1 - x0 + 12).toFixed(1));
              ring(v.ring, on && st.mark[t.id] ? 5 : 0);
              if (on) taken.push({ x0: x0, y0: v.y - bh / 2, x1: x1 + (st.crit ? p.f * dw : 0), y1: v.y + bh / 2 });
            });
            if (all) {
              var ex = X(plan._end), late = plan._end - plan0._end;
              endLine.setAttribute('d', 'M' + ex.toFixed(1) + ' ' + (rowsY - base * 0.2) + ' V' + (rowsEnd + base * 0.3));
              var words = d0 ? 'Ends ' + (week ? 'week of ' + dateWords(dayOf(plan._end - 1)) : dateWords(dayOf(plan._end - 1))) : 'Ends ' + (week ? 'week ' : 'day ') + plan._end;
              if (late > 0) words += ' (+' + late + ' ' + ab + ')';
              var ew2 = tw(words, base * 0.82, 800), lx = clamp(ex, gx0 + ew2 / 2 + (st.crit ? base * 6 : 0), W - pad - ew2 / 2);
              endT.setAttribute('x', lx.toFixed(1)); endT.querySelector('tspan').setAttribute('x', lx.toFixed(1)); setText(endT, words);
              taken.push(box(lx, rowsEnd + base * 1.1, ew2, base));
            }
            fade(endG, all); fade(legend, st.crit);
            if (st.crit) taken.push({ x0: pad, y0: rowsEnd + base * 0.6, x1: pad + base * 6, y1: rowsEnd + base * 1.6 });
            Object.keys(st.tag).forEach(function (id) {
              var v = TV[id]; if (!v || T.indexOf(v.t) >= st.upto) return;
              var p = plan[id], sz = chipSize(st.tag[id], base * 0.82, W * 0.3), xr = X(p.s + p.d + (st.crit ? p.f : 0)), xl = X(p.s);
              var at = placeBox([[xr + sz.w / 2 + base * 0.4, v.y], [xl - sz.w / 2 - base * 0.4, v.y], [(xl + xr) / 2, v.y - rh / 2 - sz.h / 2 + bh * 0.2], [(xl + xr) / 2, v.y + rh / 2 + sz.h / 2 - bh * 0.2]], sz.w, sz.h, taken, W, H);
              taken.push(at[2]); note(gTag, at[0], at[1], st.tag[id], base * 0.82, W * 0.3, fwd, timers);
            });
          };
          run = tween(fwd ? 1100 : 0, function (k) { frame(ease(k)); }, done);
          cur = plan; cur._upto = st.upto;
        },
        stop: function () { if (run) run.stop(); timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- chart: 2 to 4 measured lines over time, a limit, a legend; the gap between two lines measured by code ---------- */
  var DASH = ['none', '14 9', '4 8', '18 7 4 7'], LINE_TONES = ['blue', 'orange', 'teal', 'rose'];
  function yOf(pts, x) { for (var i = 1; i < pts.length; i++) if (x <= pts[i][0]) { var k = (x - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0] || 1); return pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * clamp(k, 0, 1); } return pts[pts.length - 1][1]; }
  var CHART = {
    check: function (s) {
      var P = [], S = s.series || [], ok = {};
      if (S.length === 1) P.push('1 series: one measured line is the amounts form');
      else if (S.length < 2 || S.length > 4) P.push(S.length + ' series; a chart shows 2 to 4');
      S.forEach(function (q, i) { ok[q.id] = 1; checkName(P, 'series ' + (q.id || i + 1), q.name); if ((q.pts || []).length < 2 || q.pts.length > 24) P.push('series ' + q.name + ': 2 to 24 points'); });
      if (s.limit) checkName(P, 'limit', s.limit.name, LIMIT.tag);
      (s.steps || []).forEach(function (x, j) { if (x.gap && (x.gap.length !== 3 || !ok[x.gap[0]] || !ok[x.gap[1]])) P.push('step ' + (j + 1) + ' gap: [series, series, x]'); });
      tagCheck(P, s.steps);
      return P;
    },
    state: function (s, n) {
      var xs = []; s.series.forEach(function (q) { q.pts.forEach(function (p) { xs.push(p[0]); }); });
      var st = { show: count(s, 'show', s.series.length), upto: Math.max.apply(null, xs), gap: null, tag: null, rev: [] };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i], sh = x.show != null ? x.show : st.show, up = x.upto != null ? x.upto : st.upto;
        // a step that repeats the one before runs the line it is on to its end, so every stop shows something new
        if (i > 0 && sh === st.show && up === st.upto && !x.gap && !x.tag) {
          var cs = s.series[Math.max(0, Math.min(sh, s.series.length) - 1)], ce = Math.max.apply(null, cs.pts.map(function (p) { return p[0]; }));
          if (up < ce) up = ce;
        }
        st.show = sh; st.upto = up;
        for (var k = 0; k < sh && k < s.series.length; k++) st.rev[k] = Math.max(st.rev[k] == null ? -1e9 : st.rev[k], up);
        if (i === n) { st.gap = x.gap || null; st.tag = x.tag || null; }
      }
      if (!s.steps.length || n < 0) for (var k2 = 0; k2 < st.show && k2 < s.series.length; k2++) st.rev[k2] = st.upto;
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, S = s.series, pad = base * 0.8, unit = s.y && s.y.unit ? ' ' + s.y.unit : '';
      var xs = [], ys = []; S.forEach(function (q) { q.pts.forEach(function (p) { xs.push(p[0]); ys.push(p[1]); }); });
      if (s.limit) ys.push(s.limit.value);
      var X0 = Math.min.apply(null, xs), X1 = Math.max.apply(null, xs), Y = nice(Math.min.apply(null, ys), Math.max.apply(null, ys), 5, whole(ys)), tick = Math.max(18, base * 0.8);
      var dec = stepDec(Y.step, s.y && s.y.decimals), rdec = readDec(ys, dec);
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      // the legend: each line's colour and dash with its name, in rows across the top
      var f8 = Math.max(18, base * 0.8), f78 = Math.max(18, base * 0.78);
      var gLeg = E('g', null, svg), lx = pad, ly = pad + base * 0.7, sw = base * 1.6, LG = [], occ = [];
      S.forEach(function (q, i) {
        var nm = q.name, w = sw + base * 0.35 + tw(nm, f8, 800);
        if (lx + w > W - pad && lx > pad) { lx = pad; ly += base * 1.35; }
        var g = E('g', { 'class': 'tc' }, gLeg), col = tone(q.tone || LINE_TONES[i]);
        E('path', { d: 'M' + lx + ' ' + (ly - base * 0.28) + ' h' + sw, stroke: col, 'stroke-width': Math.max(4, base * 0.2), 'stroke-dasharray': DASH[i], 'stroke-linecap': 'butt' }, g);
        text(g, lx + sw + base * 0.35, ly, nm, f8, { anchor: 'start', wt: 800 });
        occ.push({ x0: lx, y0: ly - base * 0.8, x1: lx + w, y1: ly + base * 0.3 });
        LG.push(g); lx += w + base * 0.9;
      });
      var yl = Math.max.apply(null, Y.ticks.map(function (v) { return tw(v.toFixed(dec), tick, 700); }));
      // the limit's name stands past the line's right end, where no measured line runs; a long name goes on the line
      var lim0 = s.limit ? tw(s.limit.name, f78, 800) : 0, outside = s.limit && lim0 < W * 0.2;
      // the y axis's title sits above the top tick's number, clear of it (900 x 540: "(bar abs)" ran into the "15")
      var top = s.y && s.y.name ? Math.max(ly + base * 2.0, ly + base * 1.3 + f78 * 0.3 + tick * 0.72 + base * 0.3) : ly + base * 2.0, left = pad + yl + base * 0.9, right = W - pad - (outside ? lim0 + base * 0.7 : base * 1.3), bottom = H - pad - base * 2.5;
      function px(x) { return left + (x - X0) / (X1 - X0 || 1) * (right - left); }
      function py(y) { return bottom - (y - Y.lo) / (Y.hi - Y.lo || 1) * (bottom - top); }
      var gGrid = E('g', null, svg);
      if (s.y && s.y.name) { text(gGrid, pad, ly + base * 1.3, s.y.name + (s.y.unit ? ' (' + s.y.unit + ')' : ''), f78, { anchor: 'start', fill: C.sub }); occ.push(textBox(pad, ly + base * 1.3, [s.y.name + (s.y.unit ? ' (' + s.y.unit + ')' : '')], f78, 'start')); }
      Y.ticks.forEach(function (v) { E('path', { d: 'M' + left + ' ' + py(v).toFixed(1) + ' H' + right, stroke: C.ghost, 'stroke-width': 2 }, gGrid); text(gGrid, left - base * 0.65, py(v) + tick * 0.35, v.toFixed(dec), tick, { anchor: 'end', fill: C.sub, wt: 700 }); });
      var cEnd = -1e9;
      nice(X0, X1, 6, whole(xs)).ticks.filter(function (v) { return v >= X0 && v <= X1; }).filter(function (v) { var w = tw(String(v), tick, 700), x0 = px(v) - w / 2; if (x0 < cEnd + tick * 0.6) return false; cEnd = px(v) + w / 2; return true; }).forEach(function (v) { text(gGrid, px(v), bottom + tick * 1.35, String(v), tick, { fill: C.sub, wt: 700 }); });
      E('path', { d: 'M' + left + ' ' + top + ' V' + bottom + ' H' + right, stroke: C.navy, 'stroke-width': 3, fill: 'none' }, gGrid);
      if (s.x && s.x.name) text(gGrid, (left + right) / 2, H - pad, s.x.name + (s.x.unit ? ' (' + s.x.unit + ')' : ''), f8, { fill: C.sub, wt: 700 });
      occ.push({ x0: left - yl - base, y0: top - base, x1: left, y1: bottom + base * 0.5 }, { x0: left, y0: bottom, x1: right, y1: H - pad });
      // each line, sampled: words placed later (the limit's name, a measured gap, a note) never lie on a line
      var trace = [];
      S.forEach(function (q) {
        for (var k = 1; k < q.pts.length; k++) for (var j = 0; j <= 8; j++) {
          var x = q.pts[k - 1][0] + (q.pts[k][0] - q.pts[k - 1][0]) * j / 8, y = q.pts[k - 1][1] + (q.pts[k][1] - q.pts[k - 1][1]) * j / 8;
          trace.push(box(px(x), py(y), base * 0.4, base * 0.4));
        }
        // each point's circle is part of the line: a word never lies on one (the limit's name over the last point, M06 s10)
        q.pts.forEach(function (p) { trace.push(box(px(p[0]), py(p[1]), base * 0.9, base * 0.9)); });
      });
      if (s.limit) {
        var ly2 = py(s.limit.value);
        E('path', { d: 'M' + left + ' ' + ly2.toFixed(1) + ' H' + right, stroke: C.warn, 'stroke-width': 3, 'stroke-dasharray': '10 8' }, gGrid);
        var lw2 = tw(s.limit.name, f78, 800), lh2 = Math.max(base * 0.95, f78 * 1.2);
        var lat = outside ? [right + base * 0.4 + lw2 / 2, ly2, box(right + base * 0.4 + lw2 / 2, ly2 - base * 0.3, lw2, lh2)] : placeBox([[right - lw2 / 2, ly2 - base * 0.7], [left + lw2 / 2 + base * 0.5, ly2 - base * 0.7], [right - lw2 / 2, ly2 + base * 0.75], [left + lw2 / 2 + base * 0.5, ly2 + base * 0.75],
          [(left + right) / 2, ly2 - base * 0.7]], lw2, lh2, trace.concat(occ), W, H);
        text(gGrid, lat[0], lat[1] + base * 0.3, s.limit.name, f78, { fill: C.warn, wt: 800 });
        occ.push(lat[2]);
        // the dashed line itself is taken: a pill never lies on it
        occ.push({ x0: left, y0: ly2 - base * 0.4, x1: right, y1: ly2 + base * 0.4 });
      }
      // a pill stays inside the plot: the spots asked for first, then the free spot nearest to the thing it is about
      function inPlot(cands, w, h, taken, ax, ay) {
        var xa = left + w / 2 + 2, xb = right - w / 2 - 2, ya = top + h / 2 + 2, yb = bottom - h / 2 - 2;
        var list = cands.map(function (c) { return [clamp(c[0], xa, xb), clamp(c[1], ya, yb)]; }), grid = [];
        for (var gx = xa; gx <= xb; gx += base * 0.5) for (var gy = ya; gy <= yb; gy += base * 0.5) grid.push([gx, gy]);
        function near(p) { return Math.hypot(Math.max(Math.abs(p[0] - ax) - w / 2, 0), Math.max(Math.abs(p[1] - ay) - h / 2, 0)); }
        return placeBox(list.concat(grid).sort(function (p, q) { return near(p) - near(q); }), w, h, taken, W, H);
      }
      function around(x, y, w, h, g) {
        var dx = w / 2 + g, dy = h / 2 + g;
        return [[x + dx, y], [x - dx, y], [x, y - dy], [x, y + dy], [x + dx, y - dy], [x + dx, y + dy], [x - dx, y - dy], [x - dx, y + dy]];
      }
      occ = occ.concat(trace);
      var clipId = 'n2c' + Math.random().toString(36).slice(2, 8), defs = E('defs', null, svg), clipR = [];
      var SV = S.map(function (q, i) {
        var col = tone(q.tone || LINE_TONES[i]), cp = E('clipPath', { id: clipId + i }, defs);
        clipR.push(E('rect', { x: 0, y: 0, width: px(X1) + base, height: H }, cp));
        var g = E('g', { 'class': 'tc', 'clip-path': 'url(#' + clipId + i + ')' }, svg);
        E('path', { d: dPath(q.pts.map(function (p) { return [px(p[0]), py(p[1])]; }), 0), fill: 'none', stroke: col, 'stroke-width': Math.max(5, base * 0.22), 'stroke-dasharray': DASH[i], 'stroke-linejoin': 'round', 'stroke-linecap': DASH[i] === 'none' ? 'round' : 'butt' }, g);
        q.pts.forEach(function (p) { E('circle', { cx: px(p[0]), cy: py(p[1]), r: Math.max(3.5, base * 0.17), fill: col, stroke: C.white, 'stroke-width': 1.5 }, g); });
        return { g: g, col: col };
      });
      var gGap = E('g', null, svg), cur = null, run = null, timers = [];
      return {
        show: function (st, fwd) {
          if (run) run.stop(); timers.forEach(clearTimeout); timers = []; gGap.innerHTML = '';
          S.forEach(function (q, i) { var on = i < st.show; if (on) SV[i].g.style.opacity = 1; else hideNow(SV[i].g); LG[i].style.opacity = on ? 1 : 0.35; });
          var to = S.map(function (q, i) { return st.rev[i] == null ? st.upto : st.rev[i]; }), from = S.map(function (q, i) { return cur == null || !fwd ? to[i] : Math.min(cur[i], to[i]); }), moves = to.some(function (v, i) { return from[i] < v; });
          cur = to;
          run = tween(fwd && moves ? 1500 : 0, function (k) { clipR.forEach(function (r, i) { r.setAttribute('width', Math.max(0, px(from[i] + (to[i] - from[i]) * ease(k)) + base * 0.3).toFixed(1)); }); }, function () {
            var taken = occ.slice(), byId = {};
            S.forEach(function (q, i) { byId[q.id] = i; });
            if (st.gap) {
              var a = byId[st.gap[0]], b = byId[st.gap[1]], x = st.gap[2], va = yOf(S[a].pts, x), vb = yOf(S[b].pts, x), d = va - vb, xx = px(x);
              var g2 = E('g', { 'class': 'tz' }, gGap), y0 = py(va), y1 = py(vb);
              E('path', { d: 'M' + xx + ' ' + y0 + ' V' + y1 + ' M' + (xx - base * 0.4) + ' ' + y0 + ' h' + base * 0.8 + ' M' + (xx - base * 0.4) + ' ' + y1 + ' h' + base * 0.8, stroke: C.warn, 'stroke-width': base * 0.2, 'stroke-linecap': 'round' }, g2);
              var words = (S[a].short || S[a].name) + ' − ' + (S[b].short || S[b].name) + ' = ' + (d > 0 ? '+' : d < 0 ? '−' : '') + fmtVal(Math.abs(d), rdec) + unit;
              var sz = Math.max(base * 0.9, 18), w = tw(words, sz, 800) + sz * 1.2, h = sz * 1.6, ym = (y0 + y1) / 2;
              taken.push({ x0: xx - base * 0.4, y0: Math.min(y0, y1), x1: xx + base * 0.4, y1: Math.max(y0, y1) });
              var at = inPlot([[xx + w / 2 + base * 0.6, ym], [xx - w / 2 - base * 0.6, ym], [xx + w / 2 + base * 0.6, ym + h * 1.4], [xx - w / 2 - base * 0.6, ym + h * 1.4],
                [xx + w / 2 + base * 0.6, ym - h * 1.4], [xx - w / 2 - base * 0.6, ym - h * 1.4], [xx, Math.min(y0, y1) - h], [xx, Math.max(y0, y1) + h]], w, h, taken, xx, ym);
              taken.push(at[2]); pill(g2, at[0], at[1], words, sz, C.warn, C.white);
              scaleShow(g2, false); timers.push(setTimeout(function () { scaleShow(g2, true); }, 30));
            }
            if (st.tag) {
              var m = S[Math.max(0, Math.min(st.show, S.length) - 1)], mx = m.pts.map(function (p) { return p[0]; }), ux = clamp(st.upto, Math.min.apply(null, mx), Math.max.apply(null, mx)), tx = px(ux), ty = py(yOf(m.pts, ux));
              // the tag stands beside its point; where a long one finds no clear spot that near, it wraps narrower
              var sz2, at2, mw = W * 0.4;
              [W * 0.4, W * 0.22].some(function (w0) {
                mw = w0; sz2 = chipSize(st.tag, base * 0.86, w0); at2 = inPlot(around(tx, ty, sz2.w, sz2.h, base * 0.6), sz2.w, sz2.h, taken, tx, ty);
                var b2 = at2[2], dx = Math.max(b2.x0 - tx, 0, tx - b2.x1), dy = Math.max(b2.y0 - ty, 0, ty - b2.y1);
                return !taken.some(function (o) { return overlap(b2, o); }) && Math.hypot(dx, dy) <= 50;
              });
              note(gGap, at2[0], at2[1], st.tag, base * 0.86, mw, fwd, timers);
            }
          });
        },
        stop: function () { if (run) run.stop(); timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- screen: a real screenshot or screen photo, its parts numbered and lit one by one ---------- */
  var RATIO = {};
  var SCREEN = {
    check: function (s) {
      var P = [], K = s.callouts || [];
      if (!s.img) P.push('"img": the real screenshot or screen photo, a file in the module\'s assets');
      if (K.length < 1 || K.length > 6) P.push(K.length + ' callouts; a screen has 1 to 6 - one for each thing the slide names');
      K.forEach(function (k, i) {
        checkName(P, 'callout ' + (i + 1), k.name); checkName(P, 'callout ' + (i + 1) + ' note', k.note, LIMIT.tag);
        if (!k.at || !(k.at[0] >= 0 && k.at[0] <= 1 && k.at[1] >= 0 && k.at[1] <= 1)) P.push('callout ' + (i + 1) + ': "at" is [across, down] on the picture, each 0 to 1');
        for (var j = 0; j < i; j++) if (k.at && K[j].at && Math.abs(k.at[0] - K[j].at[0]) < 0.1 && Math.abs(k.at[1] - K[j].at[1]) < 0.1) P.push('callouts ' + (j + 1) + ' and ' + (i + 1) + ' are on one spot; one callout a place');
      });
      return P;
    },
    state: function (s, n) {
      var K = s.callouts, st = { show: count(s, 'show', K.length), cur: null, tag: null };
      for (var i = 0; i <= n && i < s.steps.length; i++) {
        var x = s.steps[i];
        if (x.show != null) st.show = x.show;
        if (i === n) { st.cur = x.mark != null ? x.mark - 1 : x.show != null && x.show > 0 ? x.show - 1 : null; st.tag = x.tag || null; }
      }
      return st;
    },
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, K = s.callouts, n = K.length, pad = base * 0.8, ratio = RATIO[s.img];
      if (!ratio) { var im = new Image(); im.onload = function () { RATIO[s.img] = im.naturalWidth / im.naturalHeight || 1.5; cx.relayout(); }; im.src = s.img; ratio = 1.5; }
      var rowH = K.some(function (k) { return k.note; }) ? base * 2.6 : base * 1.7, credH = s.credit ? base * 1.0 : 0, tagH = s.steps.some(function (x) { return x.tag; }) ? base * 2.4 : 0;
      var sideW = Math.min(W * 0.34, Math.max.apply(null, K.map(function (k) { return Math.max(tw(k.name, base * 0.9, 800), k.note ? tw(k.note, base * 0.72, 700) : 0); })) + base * 2.6);
      // the list beside the picture or under it (two columns): whichever leaves the larger picture
      function lay(side) {
        var lw = side ? sideW : (W - 2 * pad) / 2, lh = side ? H - 2 * pad : Math.ceil(n / 2) * rowH + tagH;
        var aw = side ? W - 2 * pad - lw - base * 0.6 : W - 2 * pad, ah = (side ? H - 2 * pad : H - 2 * pad - lh - base * 0.4) - credH;
        var iw = Math.min(aw, ah * ratio);
        return { side: side, lw: lw, lh: lh, aw: aw, ah: ah, iw: iw, ih: iw / ratio };
      }
      var A = lay(true), B = lay(false), Lb = A.iw * A.ih >= B.iw * B.ih ? A : B, side = Lb.side, lw = Lb.lw, lh = Lb.lh, aw = Lb.aw, ah = Lb.ah;
      var ax = pad, ay = pad, iw = Lb.iw, ih = Lb.ih, ix = ax + (aw - iw) / 2, iy = ay + (side ? (ah - ih) / 2 : 0);
      if (!side) lh = H - pad - (iy + ih + credH + base * 0.4);
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      E('image', { href: s.img, x: ix, y: iy, width: iw, height: ih, preserveAspectRatio: 'xMidYMid slice' }, svg);
      E('rect', { x: ix, y: iy, width: iw, height: ih, rx: 4, fill: 'none', stroke: C.ghost, 'stroke-width': 2 }, svg);
      if (s.credit) { var fc = fit(s.credit, base * 0.55, base * 0.45, iw, 1, 600); text(svg, ix, iy + ih + base * 0.75, fc.lines, fc.size, { anchor: 'start', fill: C.sub, wt: 600 }); }
      var pr = clamp(Math.min(iw, ih) * 0.045, base * 0.5, base * 0.78), gB = E('g', null, svg), gP = E('g', null, svg), gL = E('g', null, svg), gTag = E('g', null, svg);
      var listH = (side ? n : Math.ceil(n / 2)) * rowH, ly0 = side ? pad + (lh - listH - tagH) / 2 : H - pad - lh + (lh - listH - tagH) / 2, lx0 = side ? W - pad - lw : pad;
      var tagAt = [side ? lx0 + lw / 2 : W / 2, ly0 + listH + tagH / 2];
      var KV = K.map(function (k, i) {
        var v = {}, px2 = clamp(ix + k.at[0] * iw, ix + pr, ix + iw - pr), py2 = clamp(iy + k.at[1] * ih, iy + pr, iy + ih - pr);
        if (k.box) v.box = E('rect', { x: ix + k.box[0] * iw, y: iy + k.box[1] * ih, width: (k.box[2] - k.box[0]) * iw, height: (k.box[3] - k.box[1]) * ih, rx: base * 0.3, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, gB);
        var pos = E('g', { transform: 'translate(' + px2.toFixed(1) + ' ' + py2.toFixed(1) + ')' }, gP);
        v.ring = E('circle', { r: pr + 6, fill: 'none', stroke: C.ring, 'stroke-width': 0, 'class': 'tc' }, pos);
        v.pin = E('g', { 'class': 'tz' }, pos);
        v.dot = E('circle', { r: pr, fill: C.navy, stroke: C.white, 'stroke-width': 3, 'class': 'tc' }, v.pin);
        text(v.pin, 0, pr * 0.4, String(i + 1), pr * 1.15, { fill: C.white, wt: 900, halo: false });
        var col = side ? 0 : i % 2, row = side ? i : Math.floor(i / 2), rx2 = lx0 + col * lw, ry2 = ly0 + row * rowH;
        v.row = E('g', { 'class': 'tc' }, gL);
        v.bg = E('rect', { x: rx2, y: ry2 + 2, width: lw - base * 0.3, height: rowH - 4, rx: base * 0.4, fill: C.amberWash, 'class': 'tc' }, v.row);
        v.bg.style.opacity = 0;
        var dr = base * 0.6, dcx = rx2 + base * 0.3 + dr, dcy = ry2 + rowH / 2;
        v.num = E('circle', { cx: dcx, cy: dcy, r: dr, fill: C.navy, 'class': 'tc' }, v.row);
        text(v.row, dcx, dcy + dr * 0.42, String(i + 1), dr * 1.15, { fill: C.white, wt: 900, halo: false });
        var tx = dcx + dr + base * 0.4, tw2 = rx2 + lw - base * 0.5 - tx, fn = fit(k.name, base * 0.9, base * 0.7, tw2, 1, 800);
        if (k.note) {
          text(v.row, tx, dcy - base * 0.15, fn.lines, fn.size, { anchor: 'start', fill: C.navy, wt: 800, halo: false });
          var fo = fit(k.note, base * 0.72, base * 0.6, tw2, 1, 700); text(v.row, tx, dcy + base * 0.85, fo.lines, fo.size, { anchor: 'start', fill: C.sub, wt: 700, halo: false });
        } else text(v.row, tx, dcy + fn.size * 0.36, fn.lines, fn.size, { anchor: 'start', fill: C.navy, wt: 800, halo: false });
        v.p = [px2, py2];
        return v;
      });
      var timers = [];
      return {
        show: function (st, fwd) {
          timers.forEach(clearTimeout); timers = []; gTag.innerHTML = '';
          KV.forEach(function (v, i) {
            var on = i < st.show, cur = i === st.cur;
            if (on) { scaleShow(v.pin, true); v.row.style.opacity = 1; } else { instant(v.pin, function () { scaleShow(v.pin, false); }); hideNow(v.row); }
            v.dot.setAttribute('fill', cur ? C.ring : C.navy); v.num.setAttribute('fill', cur ? C.ring : C.navy);
            ring(v.ring, on && cur ? 5 : 0); if (v.box) ring(v.box, on && cur ? 4 : 0);
            fade(v.bg, on && cur);
          });
          // a note goes under the list, never over the screen it explains
          if (st.tag && tagH) note(gTag, tagAt[0], tagAt[1], st.tag, base * 0.86, side ? lw - base * 0.3 : W * 0.6, fwd, timers);
        },
        stop: function () { timers.forEach(clearTimeout); }
      };
    }
  };

  /* ---------- map: a ship drawn once as the map of where things are; each numbered spot opens its real photo beside it ---------- */
  /* a map is a side elevation in its own units: "view" is the part of it drawn [x0, y0, x1, y1], "ctx" the hull and decks,
     and each slot a part of the ship with "a", where its number's line starts, and "up" when the number stands above it */
  var MAPS = {
    lng_ferry: {
      view: [25, 100, 985, 372], water: 340,
      ctx: '<path d="M50 262 H930 L962 238 L918 370 H76 Z"/><path d="M70 300 H918" stroke-width="1"/>' +
        '<path d="M70 262 V204 H330 V262"/><path d="M70 226 H330 M70 244 H330" stroke-width="1"/>' +
        '<path d="M196 204 V160 H248 L252 204"/><path d="M196 172 H250" stroke-width="1"/>' +
        '<path d="M640 262 V192 H900 V262"/><path d="M640 214 H900 M640 238 H900" stroke-width="1"/>' +
        '<path d="M780 192 V160 H866 V192"/><path d="M792 172 H856" stroke-width="1"/>' +
        '<path d="M330 252 H640" stroke-width="1" stroke-dasharray="3 5"/>' +
        '<path d="M90 214 h40 M150 214 h40 M270 214 h40 M660 202 h44 M720 202 h44 M800 202 h44 M860 202 h30" stroke-width="3"/>' +
        '<rect x="70" y="300" width="230" height="70" stroke-width="1" stroke-dasharray="2 5"/>',
      slots: {
        bunker: { a: [615, 236], up: 1, d: '<rect x="586" y="236" width="58" height="26" fill="#fff"/><path d="M615 262 V300 H392 V336"/><path d="M608 248 H622 M608 252 H622"/>' },
        tank: { a: [520, 370], d: '<rect x="410" y="314" width="222" height="44" rx="22" fill="#fff"/><path d="M426 342 H616" stroke-width="1" stroke-dasharray="6 4"/><path d="M446 358 L440 370 M446 358 L452 370 M596 358 L590 370 M596 358 L602 370 M436 370 H456 M586 370 H606"/><path d="M510 314 V304 H536 V314"/>' },
        tcs: { a: [374, 370], d: '<rect x="352" y="302" width="44" height="68" stroke-dasharray="6 4"/><path d="M366 336 L382 348 V336 L366 348 Z" fill="#fff"/>' },
        prep: { a: [328, 370], d: '<rect x="304" y="318" width="48" height="52" stroke-dasharray="6 4"/><circle cx="338" cy="342" r="8" fill="#fff"/><circle cx="316" cy="342" r="8" fill="#fff"/>' },
        gvu: { a: [272, 364], d: '<rect x="248" y="318" width="48" height="46" fill="#fff"/><path d="M296 342 H304"/>' },
        pipe: { a: [224, 346], d: '<path d="M248 338 H200 M248 346 H200"/><path d="M304 342 H296 M352 342 H336 M322 342 H310 M396 342 H394"/>' },
        engine: { a: [152, 364], d: '<path d="M96 364 V328 H200 V364 Z" fill="#fff"/><path d="M108 328 V316 H124 V328 M134 328 V316 H150 V328 M160 328 V316 H176 V328"/><circle cx="112" cy="346" r="10"/><path d="M126 350 H190" stroke-width="1"/>' },
        vent: { a: [523, 112], up: 1, d: '<path d="M520 316 V130 M526 316 V130 M514 136 H532"/><path d="M514 262 H532"/><path d="M523 130 L523 112" stroke-dasharray="3 3"/>' }
      }
    },
    /* a motor ship, engine room and aft spaces: the main engine and its shaft aft, the machinery spaces forward of it, the accommodation above */
    motor_ship: {
      view: [25, 100, 985, 372], water: 340,
      ctx: '<path d="M50 262 H930 L962 238 L918 370 H76 Z"/>' +
        '<path d="M70 262 V204 H330 V262"/><path d="M70 226 H330" stroke-width="1"/>' +
        '<path d="M270 204 V168 H312 V204"/><path d="M270 180 H312" stroke-width="1"/>' +
        '<path d="M150 262 V370 M584 262 V370" stroke-width="1"/>' +
        '<path d="M76 352 L68 372 M76 352 L68 332"/>' +
        '<path d="M620 262 V246 H710 V262 M740 262 V246 H830 V262"/><path d="M584 330 H915" stroke-width="1" stroke-dasharray="3 5"/>' +
        '<path d="M90 214 h40 M150 214 h40 M270 214 h40" stroke-width="3"/>',
      slots: {
        bridge: { a: [222, 160], up: 1, d: '<path d="M196 204 V160 H248 L252 204" fill="#fff"/><path d="M196 172 H250" stroke-width="1"/><path d="M206 190 h34" stroke-width="3"/>' },
        emergency: { a: [128, 228], up: 1, d: '<rect x="100" y="228" width="56" height="32" stroke-dasharray="6 4"/><path d="M110 254 V238 H134 V254 Z" fill="#fff"/><circle cx="144" cy="246" r="7" fill="#fff"/>' },
        ecr: { a: [412, 268], up: 1, d: '<rect x="352" y="268" width="120" height="30" fill="#fff"/><path d="M366 280 H458" stroke-width="1"/><path d="M370 292 H394 M410 292 H434 M446 292 H462" stroke-width="3"/>' },
        steering: { a: [118, 370], d: '<rect x="86" y="296" width="64" height="48" stroke-dasharray="6 4"/><path d="M104 300 V344"/><path d="M104 322 L136 308 M104 322 L136 336"/><rect x="132" y="304" width="12" height="10" fill="#fff"/><rect x="132" y="330" width="12" height="10" fill="#fff"/>' },
        engine: { a: [245, 370], d: '<path d="M170 366 V338 H318 V366 Z" fill="#fff"/><path d="M184 338 V298 H212 V338 M226 338 V298 H254 V338 M268 338 V298 H296 V338"/><path d="M170 352 H76"/>' },
        purifier: { a: [375, 370], d: '<rect x="342" y="304" width="66" height="62" stroke-dasharray="6 4"/><circle cx="364" cy="340" r="10" fill="#fff"/><circle cx="388" cy="340" r="10" fill="#fff"/><path d="M364 330 V312 M388 330 V312"/>' },
        boiler: { a: [454, 370], d: '<rect x="418" y="304" width="72" height="62" stroke-dasharray="6 4"/><rect x="432" y="320" width="44" height="40" rx="10" fill="#fff"/><path d="M448 320 V310 H460 V320"/><path d="M432 340 H476" stroke-width="1"/>' },
        gensets: { a: [534, 370], d: '<rect x="498" y="304" width="76" height="62" stroke-dasharray="6 4"/><path d="M510 358 V334 H548 V358 Z" fill="#fff"/><circle cx="560" cy="346" r="10" fill="#fff"/>' }
      }
    }
  };
  var MAP = {
    check: function (s) {
      var P = [], M = MAPS[s.map], K = s.spots || [], seen = {};
      if (!M) { P.push('"map": one of ' + Object.keys(MAPS).join(', ') + ' - a ship the kit lacks is drawn once in n2d.js'); return P; }
      if (K.length < 2 || K.length > 8) P.push(K.length + ' spots; a map has 2 to 8');
      K.forEach(function (k, i) {
        var w = 'spot ' + (i + 1);
        if (!M.slots[k.at]) P.push(w + ': "at" is a part of the map - ' + Object.keys(M.slots).join(', '));
        else if (seen[k.at]) P.push(w + ': "' + k.at + '" has a number already; one number a place'); else seen[k.at] = 1;
        if (!k.name) P.push(w + ': "name" - what the trainee calls it'); else checkName(P, w, k.name);
        checkName(P, w + ' note', k.note, LIMIT.tag);
        if (!!k.img === !!k.take) P.push(w + ': a real photo ("img" with its "credit" and "box") or the photo still to take ("take"), one of them');
        if (k.img) {
          if (!/\.(jpe?g|png|webp)$/i.test(k.img)) P.push(w + ': "img" is a real photograph, a .jpg, .png or .webp in the module\'s assets');
          if (!k.credit || String(k.credit).length > 70) P.push(w + ': "credit": the photo\'s credit line in 70 characters or less');
          var b = k.box;
          if (!(b && b.length === 4 && b.every(function (v) { return v >= 0 && v <= 1; }) && b[0] < b[2] && b[1] < b[3]))
            P.push(w + ': "box" is [left, top, right, bottom] round the part on the photo, each 0 to 1');
        }
        if (k.take && nwords(k.take) > LIMIT.read) P.push(w + ': "take" is ' + nwords(k.take) + ' words; at most ' + LIMIT.read + ' - what the photo shows');
      });
      (s.steps || []).forEach(function (x, i) {
        if (x.mark != null && !(x.mark === Math.round(x.mark) && x.mark >= 1 && x.mark <= K.length)) P.push('step ' + (i + 1) + ' mark: a spot number, 1 to ' + K.length);
        if (x.tag) P.push('step ' + (i + 1) + ' "tag": a map says it in the spot\'s "note"');
      });
      return P;
    },
    state: function (s, n) {
      var x = s.steps[n] || {};
      function at(k) { return x[k] != null ? x[k] - 1 : null; }
      return { mark: at('mark'), miss: at('miss'), pick: at('pick') };
    },
    /* "tap": true - the trainee's task (task_pages.py, gb_task.js "map"): no numbers, the map alone until the right part is
       found; a tap on a part says which spot it is (the event "n2d-pick" on the figure) and the task, which holds the keys,
       sets the one step's "mark" (right: lit, its photo beside), "miss" (the wrong part tapped) or "pick" (a blind final) */
    build: function (cx, s) {
      var W = cx.W, H = cx.H, base = cx.base, svg = cx.svg, M = MAPS[s.map], K = s.spots, n = K.length, V = M.view;
      var pad = base * 0.8, gap = base * 0.8, z = Math.round(base * 1.2), lw = Math.max(1.6, base * 0.075), vw = V[2] - V[0], vh = V[3] - V[1];
      var tap = !!s.tap, alone = tap && (s.steps[0] || {}).mark == null;
      /* the panel's words: as the deck sizes them; on a task (a tablet held close) never under 22 px */
      function sz(f) { return tap ? Math.max(22, Math.max(base, 27.5) * f) : base * f; }
      K.forEach(function (k) {
        if (k.img && !RATIO[k.img]) { var im = new Image(); RATIO[k.img] = 4 / 3; im.onload = function () { RATIO[k.img] = im.naturalWidth / im.naturalHeight || 4 / 3; cx.relayout(); }; im.src = k.img; }
      });
      fills(svg, pad, pad, W - 2 * pad, H - 2 * pad);
      // the map first: the drawing as large as its share of the box lets it, its numbers above and under it; the panel
      // (the names on arrival, then the marked spot's photo) beside it in a wide box, under it in a tall one
      var ups = !tap && K.some(function (k) { return M.slots[k.at].up; }), topH = ups ? z + base * 0.7 : 0, botH = tap ? 0 : base * 1.0 + z;
      var wide = W / H >= 1.45, iw = W - 2 * pad, ih = H - 2 * pad, mw = wide && !alone ? iw * (tap ? 0.5 : 0.62) : iw, mh = wide || alone ? ih : ih * 0.5;
      var sc = Math.min(mw / vw, (mh - topH - botH) / vh), used = topH + vh * sc + botH;
      var L = { x: pad, w: mw, sc: sc, dh: vh * sc, y: pad + (wide || alone ? (ih - used) / 2 : 0) }, P;
      L.ox = pad + (mw - vw * sc) / 2 - V[0] * sc; L.oy = L.y + topH - V[1] * sc;
      P = wide ? { x: pad + mw + gap, y: pad, w: iw - mw - gap, h: ih, side: true } : { x: pad, y: L.y + used + gap, w: iw, h: ih - used - gap, side: false };
      function at(q) { return [L.ox + q[0] * L.sc, L.oy + q[1] * L.sc]; }
      var dTop = L.oy + V[1] * L.sc, dBot = dTop + L.dh, gMap = E('g', { 'class': 'n2-map' }, svg);
      E('path', { d: 'M' + at([V[0], M.water]).join(' ') + ' H' + at([V[2], 0])[0], 'data-low-contrast': '', stroke: C.seaLine, 'stroke-width': lw, 'stroke-dasharray': '10 6', fill: 'none' }, gMap);
      function shape(markup) {
        var g = E('g', { transform: 'translate(' + L.ox.toFixed(1) + ' ' + L.oy.toFixed(1) + ') scale(' + L.sc.toFixed(4) + ')', fill: 'none', stroke: C.navy, 'stroke-width': lw, 'stroke-linejoin': 'round' }, gMap);
        g.innerHTML = markup.replace(/<(path|rect|circle)/g, '<$1 vector-effect="non-scaling-stroke"');
        [].forEach.call(g.querySelectorAll('[stroke-width]'), function (e) { e.setAttribute('stroke-width', (+e.getAttribute('stroke-width')) * lw / 1.6); });
        return g;
      }
      shape(M.ctx);
      var bySlot = {};
      K.forEach(function (k, i) { bySlot[k.at] = i; });
      Object.keys(M.slots).forEach(function (k) { if (bySlot[k] == null) shape(M.slots[k].d); });
      // the numbers: in a row under the drawing (above it for the parts that stand up), each as near its part as the row lets it
      function row(list, y) {
        list.sort(function (a, b) { return a.ax - b.ax; });
        var lo = L.x + z / 2, hi = L.x + L.w - z / 2, x = lo - z;
        list.forEach(function (t) { x = Math.max(t.ax, x + z + base * 0.5); t.x = x; t.y = y; });
        var over = list.length ? list[list.length - 1].x - hi : 0;
        if (over > 0) list.forEach(function (t) { t.x -= over; });
      }
      var top = [], bot = [], KV = K.map(function (k, i) {
        var sl = M.slots[k.at], a = at(sl.a), v = { i: i, ax: a[0], ay: a[1], up: !!sl.up };
        v.g = E('g', { 'class': 'tc', 'data-spot': i + 1 }, gMap);
        v.part = shape(sl.d); v.g.appendChild(v.part);
        (sl.up ? top : bot).push(v);
        return v;
      });
      row(top, L.y); row(bot, dBot + base * 1.0);
      var gNums = E('g', null, svg), gPanel = E('g', null, svg);
      if (!tap) KV.forEach(function (v) {
        var d = v.up ? 'M' + v.ax + ' ' + v.ay + ' L' + v.x + ' ' + (v.y + z) : 'M' + v.ax + ' ' + v.ay + ' V' + (v.y - base * 0.45) + ' L' + v.x + ' ' + v.y;
        v.lead = E('path', { d: d, stroke: C.navy, 'stroke-width': Math.max(1.4, lw * 0.8), fill: 'none' }, v.g);
        v.dot = E('circle', { cx: v.ax, cy: v.ay, r: Math.max(3, base * 0.16), fill: C.navy }, v.g);
        v.num = E('g', { 'class': 'tc', 'data-spot': v.i + 1, style: 'cursor:pointer' }, gNums);
        E('rect', { x: v.x - z / 2 - 6, y: v.y - 6, width: z + 12, height: z + 12, fill: C.white, 'fill-opacity': 0 }, v.num);
        v.sq = E('rect', { x: v.x - z / 2, y: v.y, width: z, height: z, fill: C.navy }, v.num);
        text(v.num, v.x, v.y + z / 2 + z * 0.3, String(v.i + 1), z * 0.78, { fill: C.white, wt: 900, halo: false });
      });
      // the names, on arrival: one column where they fit the panel's height, else two
      function names() {
        function plan(cols) {
          var cw = P.w / cols, dz = base * 1.0, F = K.map(function (k) { return fit(k.name, base * 0.85, 18, cw - dz - base * 0.8, 2, 700); });
          var need = Math.max.apply(null, F.map(function (f) { return f.lines.length * f.size * 1.13 + f.size * 0.5; }));
          return { cols: cols, cw: cw, dz: dz, F: F, rh: Math.max(need, dz * 1.3), ok: F.every(function (f) { return !f.over; }) && Math.ceil(n / cols) * Math.max(need, dz * 1.3) <= P.h };
        }
        var p = plan(1);
        if (!p.ok) { var q = plan(2); if (q.ok) p = q; }
        var rows = Math.ceil(n / p.cols), rh = Math.min(p.rh * 1.3, P.h / rows), y0 = P.y + (P.h - rows * rh) / 2;
        K.forEach(function (k, i) {
          var f = p.F[i], rx = P.x + Math.floor(i / rows) * p.cw, cy = y0 + (i % rows) * rh + rh / 2, g = E('g', { 'data-spot': i + 1, style: 'cursor:pointer' }, gPanel);
          E('rect', { x: rx, y: cy - p.dz / 2, width: p.dz, height: p.dz, fill: C.navy }, g);
          text(g, rx + p.dz / 2, cy + p.dz * 0.28, String(i + 1), p.dz * 0.78, { fill: C.white, wt: 900, halo: false });
          text(g, rx + p.dz + base * 0.4, cy - (f.lines.length - 1) * f.size * 0.565 + f.size * 0.36, f.lines, f.size, { anchor: 'start', fill: C.ink, wt: 700, halo: false });
        });
      }
      // the panel: the marked spot's real photo with its box and number, or the honest "photo to take"
      function photo(k, num, x, y, w, h) {
        var r = RATIO[k.img] || 4 / 3, iw = Math.min(w, h * r), ih = iw / r, ix = x + (w - iw) / 2, iy = y;
        E('image', { href: k.img, x: ix, y: iy, width: iw, height: ih, preserveAspectRatio: 'xMidYMid slice' }, gPanel);
        E('rect', { x: ix, y: iy, width: iw, height: ih, fill: 'none', stroke: C.ghost, 'stroke-width': 2 }, gPanel);
        if (k.box) {
          var b = k.box, bx = ix + b[0] * iw, by = iy + b[1] * ih, bw = (b[2] - b[0]) * iw, bh = (b[3] - b[1]) * ih, q = Math.min(z, bw, bh);
          E('rect', { x: bx, y: by, width: bw, height: bh, fill: 'none', stroke: C.white, 'stroke-width': base * 0.36 }, gPanel);
          E('rect', { x: bx, y: by, width: bw, height: bh, fill: 'none', stroke: C.ring, 'stroke-width': base * 0.18 }, gPanel);
          if (num) {
            E('rect', { x: bx, y: by, width: q, height: q, fill: C.ring }, gPanel);
            text(gPanel, bx + q / 2, by + q / 2 + q * 0.3, String(num), q * 0.78, { fill: C.white, wt: 900, halo: false });
          }
        }
        return { x: ix, y: iy, w: iw, h: ih };
      }
      function toTake(k, x, y, w, h) {
        E('rect', { x: x, y: y, width: w, height: h, fill: C.soft }, gPanel);
        E('rect', { x: x + 8, y: y + 8, width: w - 16, height: h - 16, fill: 'none', stroke: C.line, 'stroke-width': 2, 'stroke-dasharray': '10 8' }, gPanel);
        var iw = w - base * 2, f1 = fit('Photo to take', sz(0.95), sz(0.8), iw, 1, 800), f2 = fit(k.take, sz(0.8), sz(0.7), iw, 4, 600);
        var f3 = fit('The map shows where it is.', sz(0.7), sz(0.6), iw, 2, 600), th = f1.size * 1.6 + f2.lines.length * f2.size * 1.13;
        var third = th + f3.size * 0.6 + f3.lines.length * f3.size * 1.13 <= h - base * 1.4;     /* the reminder only where it fits */
        if (third) th += f3.size * 0.6 + f3.lines.length * f3.size * 1.13;
        var ty = y + Math.max(base * 0.7, (h - th) / 2) + f1.size * 0.8;
        text(gPanel, x + base, ty, f1.lines, f1.size, { anchor: 'start', fill: C.navy, wt: 800, halo: false });
        ty += f1.size * 1.6;
        text(gPanel, x + base, ty, f2.lines, f2.size, { anchor: 'start', fill: C.ink, wt: 600, halo: false });
        ty += (f2.lines.length - 1) * f2.size * 1.13 + f3.size * 1.6;
        if (third) text(gPanel, x + base, ty, f3.lines, f3.size, { anchor: 'start', fill: C.sub, wt: 600, halo: false });
        return { x: x, y: y, w: w, h: h };
      }
      function words(k, num, x, y, w) {
        var dz = base * 1.1, nx = x;
        if (num) { E('rect', { x: x, y: y, width: dz, height: dz, fill: C.ring }, gPanel); text(gPanel, x + dz / 2, y + dz / 2 + dz * 0.3, String(num), dz * 0.78, { fill: C.white, wt: 900, halo: false }); nx = x + dz + base * 0.4; }
        var fn = fit(k.name || '', sz(1), sz(0.8), x + w - nx, 2, 800), yy = y + (tap ? Math.max(dz / 2, fn.size * 0.6) : dz / 2) + fn.size * 0.36;
        if (k.name) text(gPanel, nx, yy, fn.lines, fn.size, { anchor: 'start', fill: C.navy, wt: 800, halo: false });
        yy += (fn.lines.length - 1) * fn.size * 1.13;
        if (k.note) { var fo = fit(k.note, sz(0.8), sz(0.7), w, 2, 600); yy += fo.size * 1.5; text(gPanel, x, yy, fo.lines, fo.size, { anchor: 'start', fill: C.sub, wt: 600, halo: false }); yy += (fo.lines.length - 1) * fo.size * 1.13; }
        if (k.credit) { var fc = fit(k.credit, sz(0.6), sz(0.5), w, 3, 600); yy += fc.size * 1.6; text(gPanel, x, yy, fc.lines, fc.size, { anchor: 'start', fill: C.sub, wt: 600, halo: false }); }
      }
      var capH = base * 5.2;
      function panel(i) {
        gPanel.innerHTML = '';
        if (i == null) { if (!tap) names(); return; }
        var k = K[i], num = tap ? null : i + 1;
        if (P.side && !(tap && P.w > P.h * 1.3)) {          /* a task's wide, low panel: the photo, the words beside it */
          var ph = Math.min(P.h - capH, P.w * 0.75), r = k.img ? photo(k, num, P.x, P.y, P.w, ph) : toTake(k, P.x, P.y, P.w, ph);
          words(k, num, P.x, r.y + r.h + base * 0.6, P.w);
        } else {
          var pw = Math.min(P.w * 0.56, P.h * 4 / 3), r2 = k.img ? photo(k, num, P.x, P.y, pw, P.h) : toTake(k, P.x, P.y, pw, P.h);
          words(k, num, r2.x + r2.w + base * 0.7, P.y, P.w - (r2.x + r2.w - P.x) - base * 0.7);
        }
      }
      var cur = null;
      function paint(st) {
        var m = st.mark, still = m == null && st.miss == null;
        cur = m;
        KV.forEach(function (v, i) {
          // the marked part amber (green when a task's tap found it), a wrong tap red, a blind final's tap blue; the others
          // stepped back to the drawing's grey (still 3 : 1, never faded out)
          var on = m === i || st.miss === i || st.pick === i;
          var col = m === i ? (tap ? C.good : C.ring) : st.miss === i ? C.warn : st.pick === i ? C.steel : still ? C.navy : C.line;
          if (v.sq) { v.sq.setAttribute('fill', col); v.dot.setAttribute('fill', col); v.lead.setAttribute('stroke', col); }
          [].forEach.call(v.part.querySelectorAll('path, rect, circle'), function (e) {
            if (e.__w === undefined) e.__w = +e.getAttribute('stroke-width') || lw;
            e.setAttribute('stroke', col); e.setAttribute('stroke-width', on ? e.__w * 2 : e.__w);
          });
        });
        panel(m);
      }
      /* a task's tap: the spot whose part is nearest, within half a 56 px target of its outline */
      function nearest(e) {
        var p = svg.createSVGPoint(), best = null, bd = 28;
        p.x = e.clientX; p.y = e.clientY; p = p.matrixTransform(svg.getScreenCTM().inverse());
        KV.forEach(function (v, i) {
          var b = v.part.getBBox(), x0 = L.ox + b.x * L.sc, y0 = L.oy + b.y * L.sc, x1 = x0 + b.width * L.sc, y1 = y0 + b.height * L.sc;
          var d = Math.sqrt(Math.pow(Math.max(x0 - p.x, 0, p.x - x1), 2) + Math.pow(Math.max(y0 - p.y, 0, p.y - y1), 2));
          if (d < bd || (d === 0 && bd === 0 && (x1 - x0) * (y1 - y0) < best.area)) { bd = d; best = { i: i, area: (x1 - x0) * (y1 - y0) }; }
        });
        return best ? best.i : null;
      }
      if (tap) svg.style.cursor = 'pointer';
      /* a tap on a number or a name shows that spot now; the deck's Next still walks the steps */
      svg.addEventListener('click', function (e) {
        if (tap) {
          var k = nearest(e);
          if (k != null) svg.dispatchEvent(new CustomEvent('n2d-pick', { bubbles: true, detail: { spot: k + 1, name: K[k].name } }));
          return;
        }
        var t = e.target.closest && e.target.closest('[data-spot]');
        if (t) paint({ mark: +t.getAttribute('data-spot') - 1 === cur ? null : +t.getAttribute('data-spot') - 1 });
      });
      return { show: function (st) { paint(st); }, stop: function () {} };
    }
  };

  var FORMS = { path: PATH, zones: ZONES, steps: STEPS, options: OPTIONS, amounts: AMOUNTS, layers: LAYERS, timeline: TIMELINE, cycle: CYCLE,
    tree: TREE, matrix: MATRIX, gantt: GANTT, chart: CHART, screen: SCREEN, map: MAP };
  function formOf(spec) { return spec.form === 'scene' ? SCENES[spec.scene] : FORMS[spec.form]; }

  function check(spec) {
    var f = formOf(spec);
    if (!f) return ['no form "' + spec.form + (spec.scene ? ':' + spec.scene : '') + '"'];
    var P = [];
    if (!spec.say) P.push('"say": the one point this figure makes, in one sentence');
    if (!spec.steps || !spec.steps.length) P.push('a figure needs at least its arrival step');
    return P.concat(f.check(spec));
  }

  var figures = [];
  function darkGround(host) {
    for (var e = host; e && e.nodeType === 1; e = e.parentNode) {
      var m = /rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)(?:[, /]+([\d.]+))?/.exec(getComputedStyle(e).backgroundColor || '');
      if (m && (m[4] === undefined || +m[4] > 0.5)) { var L = [m[1], m[2], m[3]].map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * L[0] + 0.7152 * L[1] + 0.0722 * L[2] < 0.2; }
    }
    return false;
  }
  /* what lies over the figure's panel in a deck - a caption card on one side, the deck's buttons at the bottom - as the room
     the figure leaves: {l, r, b} in px */
  function covered(host, W, H) {
    var out = { l: 0, r: 0, b: 0 }, hr = host.getBoundingClientRect(), slide = host.closest ? host.closest('section, .slide') : null, gap = 12;
    if (!hr.width || !hr.height) return out;
    function over(r) { var w = Math.min(hr.right, r.right) - Math.max(hr.left, r.left), h = Math.min(hr.bottom, r.bottom) - Math.max(hr.top, r.top); return w > 4 && h > 4; }
    if (slide) [].forEach.call(slide.querySelectorAll('.cap'), function (c) {
      var r = c.getBoundingClientRect(); if (!over(r) || r.height < hr.height * 0.15) return;
      if ((r.left + r.right) / 2 < (hr.left + hr.right) / 2) out.l = Math.max(out.l, Math.ceil(r.right - hr.left + gap)); else out.r = Math.max(out.r, Math.ceil(hr.right - r.left + gap));
    });
    var ch = document.getElementById('chrome');
    if (ch && getComputedStyle(ch).display !== 'none') { var cr = ch.getBoundingClientRect(); if (over(cr)) out.b = Math.max(0, Math.ceil(hr.bottom - cr.top + gap)); }
    if (out.l + out.r > W * 0.7 || out.b > H * 0.3) return { l: 0, r: 0, b: 0 };
    return out;
  }
  function mount(host, spec) {
    var f = formOf(spec);
    if (!f) throw new Error('no form "' + spec.form + (spec.scene ? ':' + spec.scene : '') + '"');
    var fig = { n: 0, spec: spec, count: (spec.steps || []).length, host: host }, view = null, lastW = 0, lastH = 0, lastKey = '';
    figures.push(fig);
    host.classList.add('n2');
    function build() {
      var W = Math.round(host.clientWidth), H = Math.round(host.clientHeight);
      if (W < 40 || H < 40) return;
      var ins = covered(host, W, H), key = W + 'x' + H + ':' + ins.l + ',' + ins.r + ',' + ins.b;
      if (key === lastKey && view) return;
      lastKey = key; lastW = W; lastH = H;
      if (view && view.stop) view.stop();
      host.innerHTML = '';
      var svg = E('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, height: H, role: 'img', 'aria-label': spec.say || '' });
      host.appendChild(svg);
      if (darkGround(host)) E('rect', { x: 0, y: 0, width: W, height: H, rx: Math.min(18, H * 0.04), fill: C.white, 'data-no-contain': '', 'aria-hidden': 'true' }, svg);   /* the colours are made for a light ground: on a dark slide the figure brings its own */
      var w2 = W - ins.l - ins.r, h2 = H - ins.b;
      if (ins.l || ins.r || ins.b) { svg = E('svg', { x: ins.l, y: 0, width: w2, height: h2, viewBox: '0 0 ' + w2 + ' ' + h2 }, svg); W = w2; H = h2; }      /* the figure lives in the part of its panel that nothing lies over */
      view = f.build({ W: W, H: H, base: typeSize(W, H), svg: svg, relayout: function () { fig.relayout(); } }, spec);
      view.show(f.state(spec, fig.n), false);
    }
    fig.go = function (n, still) {
      n = clamp(n, 0, fig.count - 1);
      var fwd = n > fig.n && !still && !REDUCED; fig.n = n;
      settleAt = Math.max(settleAt, performance.now() + (still || REDUCED ? 0 : 1600));
      if (view) view.show(f.state(spec, n), fwd);
      if (fig.onstep) fig.onstep(n);
    };
    fig.next = function () { if (fig.n < fig.count - 1) { fig.go(fig.n + 1); return true; } return false; };
    fig.prev = function () { if (fig.n > 0) { fig.go(fig.n - 1); return true; } return false; };
    fig.relayout = function () { lastW = 0; lastKey = ''; build(); };
    fig.geo = function () { return view && view.geo ? view.geo() : null; };
    fig.idle = function () { return running === 0 && performance.now() >= settleAt; };
    if (window.ResizeObserver) new ResizeObserver(function () { build(); }).observe(host);
    build();
    return fig;
  }

  /* every word on the figure as it stands now: none over another, none cut by the figure's edge. The words inside a
     thing's picture (a gauge's digits) are part of the picture and left out. -> findings in plain words */
  function audit(fig) {
    var svg = fig.host.querySelector('svg'), found = [];
    if (!svg) return found;
    var sr = svg.getBoundingClientRect();
    function seen(e) { var o = 1; for (var x = e; x && x !== svg; x = x.parentNode) { var cs = getComputedStyle(x); if (cs.display === 'none' || cs.visibility === 'hidden') return 0; o *= +cs.opacity; if (/^matrix\(0,/.test(cs.transform)) return 0; } return o; }
    var T = [].filter.call(svg.querySelectorAll('text'), function (t) { return t.textContent.trim() && !t.closest('.n2-pic') && seen(t) > 0.5; })
      .map(function (t) { var r = t.getBoundingClientRect(), ih = r.height * 0.18; return { t: t, w: t.textContent.trim().slice(0, 30), x: r.left, y: r.top + ih, x2: r.right, y2: r.bottom - ih }; });
    T.forEach(function (a, i) {
      if (a.x < sr.left - 1 || a.y < sr.top - 1 || a.x2 > sr.right + 1 || a.y2 > sr.bottom + 1) found.push('words cut at the edge: "' + a.w + '"');
      for (var j = i + 1; j < T.length; j++) {
        var b = T[j], w = Math.min(a.x2, b.x2) - Math.max(a.x, b.x), h = Math.min(a.y2, b.y2) - Math.max(a.y, b.y);
        if (w > 2 && h > 2) found.push('words over words: "' + a.w + '" and "' + b.w + '"');
      }
    });
    return found;
  }

  /* in a deck: the slide's Next and Back walk the steps, and a step lights the slide's line it names */
  function hook(id, fns) {
    var H = window.GB_HOOKS = window.GB_HOOKS || {}, old = H[id] || {}, cur = {};
    cur.enter = function () { if (old.enter) old.enter.apply(this, arguments); fns.enter(); };
    cur.leave = function () { if (old.leave) old.leave.apply(this, arguments); if (fns.leave) fns.leave(); };
    cur.step = function (dir) {
      var mine = function () { return !!fns.step(dir); }, theirs = function () { return !!(old.step && old.step(dir)); };
      if (fns.first) return dir > 0 ? (mine() || theirs()) : (theirs() || mine());
      return theirs() || mine();
    };
    H[id] = cur;
  }
  function deck(fig, slide) {
    fig.onstep = function (n) {
      [].forEach.call(slide.querySelectorAll('[data-i]'), function (x) { x.classList.remove('cur', 'lit'); });
      for (var i = 0; i <= n; i++) {
        [].concat(fig.spec.steps[i].line == null ? [] : fig.spec.steps[i].line).forEach(function (k) {
          var line = slide.querySelector('[data-i="' + k + '"]'); if (line) line.classList.add(i === n ? 'cur' : 'lit');
        });
      }
    };
    hook(slide.id, {
      first: !!slide.querySelector('.lt-why, .lt-opts'),       /* a true / false or a scenario walks the drawing before its answer */
      enter: function () { fig.relayout(); fig.go(0, true); },
      step: function (dir) {
        if (dir > 0 && fig.n < fig.count - 1) { fig.next(); return true; }
        if (dir < 0 && fig.n > 0) { fig.prev(); return true; }
        return false;
      }
    });
    /* a slide in parts (.lt-part): the deck walks the text parts BEFORE the hook's steps, so the figure stepped to "On
       board" while part 2 showed another line (the figure marked a thing the words on show did not name).
       Giving the deck the line each step lights puts the parts, the lines and the figure on its one counter (gb_deck.js
       lockFor, as kit.js does): the stop for a step shows the part that holds its line. Stop 0 is the arrival, nothing lit;
       stop k is step k - 1, which lights its line. */
    if (slide.querySelector('.lt-part') && (fig.spec.steps || []).length) {
      var hk = window.GB_HOOKS[slide.id];
      hk.lines = fig.spec.steps.map(function (s) { return s.line == null ? [] : [].concat(s.line).map(Number); });
      hk.go = function (n, animate) {
        var t = Math.max(n - 1, 0);
        if (animate && t === fig.n + 1) fig.next();
        else if (animate && t === fig.n - 1) fig.prev();
        else if (t !== fig.n) fig.go(t, true);
      };
      var was = fig.onstep;
      fig.onstep = function (n) { was(n); if (hk.sync) hk.sync(n === 0 ? 0 : n + 1); };
    }
  }
  function auto() {
    [].forEach.call(document.querySelectorAll('[data-n2d]'), function (host) {
      if (host.__n2) return;
      var ref = host.getAttribute('data-n2d'), node = ref.charAt(0) === '#' ? document.getElementById(ref.slice(1)) : null, spec;
      try { spec = JSON.parse(node ? node.textContent : ref); } catch (e) { spec = null; }
      if (!spec) { host.__n2 = 'bad'; return; }
      try { host.__n2 = mount(host, spec); }
      catch (err) { host.__n2 = 'bad'; host.textContent = 'This figure could not be drawn: ' + (err.message || err); return; }
      if (host.hasAttribute('data-n2d-end')) host.__n2.go(host.__n2.count - 1, true);    /* a still, as the last Next leaves it (a task page) */
      var slide = host.closest('.slide');
      if (slide && slide.id) deck(host.__n2, slide);
    });
  }

  window.N2D = { mount: mount, check: check, audit: audit, figures: figures, forms: Object.keys(FORMS), scenes: Object.keys(SCENES), tones: TONES, limits: LIMIT };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', auto); else setTimeout(auto, 0);
})();
