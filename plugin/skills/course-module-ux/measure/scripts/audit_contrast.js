/* ==========================================================================
   audit_contrast.js - can every word and every mark be seen against what is
   really behind it, on the light slides and on the dark ones?

   WHAT IT CHECKS, on every screen (WCAG 2.2, 1.4.3 and 1.4.11)
     text      a word on the slide            4.5 : 1
     large     text of 24 px, or 18.66 px bold  3 : 1
     label     a word in a drawing (svg text)   3 : 1
     mark      a line, an arrow, a shape in a drawing - by its stroke or its fill,
               whichever shows more               3 : 1

   THE GROUND is what the browser paints under the element's middle
   (document.elementsFromPoint): an svg panel, a card, a sibling painted behind
   it, the slide - not only its ancestors, which is all audit_deck.js sees. A
   word over a photograph or a picture is not judged (its ground is pixels);
   the count says how many.

   A PICTURE OF A THING ([data-picture]: a pictogram, a drawn device; groups with
   one key in one drawing are one picture) is judged as one object: the parts of it
   that stand out 3 : 1 against what is behind it must cover pictureBody of its
   box - its own details are not judged one against the next. A line is judged
   where it runs, an outline against what is outside it.

   NOT JUDGED: a figure-kit drawing (svg.kit - audit_drawing.js checks its parts
   against its panel), a part marked data-low-contrast (meant to be quiet: write
   why beside it), a shape that is itself a panel (over a quarter of its
   drawing, or a word of the drawing sits on it), a tint (a filled shape with no
   outline under 1.5 : 1 - a quiet area, not a mark), a sheen or a shade (white or
   black thinner than CONFIG.light), gradients and patterns, anything hidden or
   nearly transparent. A stepping slide is judged at its last step, its fades
   finished; a custom figure's part ([data-custom-fig]) at the brightest its step
   showed it - a spotlight step dims the parts it is not on.

   HOW TO RUN
     serve over http, then in the page:
       await AuditContrast.all()      every screen, Next by Next;
                                      window.__auditExit 1 when anything is low
       AuditContrast.one(slide)       one screen
   ES5-safe.
   ========================================================================== */
var AuditContrast = (function (w, d) {
  "use strict";

  var CONFIG = {
    slideSel: ".slide",
    activeClass: "active",
    startBtnSel: "#startBtn, [data-audit-start], .deck-start",
    nextBtnSel: "#btnNext, [data-audit-next], .deck-next",
    settleMs: 420,
    text: 4.5,
    large: 3,
    label: 3,
    mark: 3,
    largePx: 24,
    largeBoldPx: 18.66,
    boldWeight: 700,
    panelShare: 0.25,
    groundTimes: 4,     /* a shape under an element is its ground when at least this many times its area */
    tint: 1.5,         /* a filled shape with no outline under this is a tint (a quiet area), not a mark */
    light: 0.5,        /* white or black painted thinner than this is a sheen or a shade, not a mark */
    minPx: 4,
    skipSel: "#chrome,#overview,#cue,#progress,#blockTag,#landing,.slide-kind,[data-low-contrast],svg.kit",
    marks: "line,path,polyline,polygon,rect,circle,ellipse",
    pictureSel: "[data-picture]",
    customSel: "[data-custom-fig]",
    pictureBody: 0.12,   /* a picture shows its shape when parts covering this share of its box stand out */
    txtSample: 40
  };

  function each(a, f) { Array.prototype.forEach.call(a, f); }
  function parse(c) {
    var m = /^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)/.exec((c || "").trim());
    if (m) { return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]]; }
    m = /^#([0-9a-f]{6})$/i.exec((c || "").trim());
    return m ? [parseInt(m[1].slice(0, 2), 16), parseInt(m[1].slice(2, 4), 16), parseInt(m[1].slice(4), 16), 1] : null;
  }
  function lin(v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
  function lum(c) { return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]); }
  function over(f, b) { var a = f[3]; return [f[0] * a + b[0] * (1 - a), f[1] * a + b[1] * (1 - a), f[2] * a + b[2] * (1 - a), 1]; }
  function ratio(f, b) { var x = lum(f), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function hex(c) {
    return c ? "#" + c.slice(0, 3).map(function (v) { return ("0" + Math.round(v).toString(16)).slice(-2); }).join("") : "";
  }
  /* a filled shape with no stroke that a word of the drawing sits on is that word's panel - its ground, not a mark */
  function underLabel(el, r) {
    var svg = el.ownerSVGElement, hit = false;
    if (!svg) { return false; }
    each(svg.querySelectorAll("text"), function (t) {
      if (hit) { return; }
      var q = t.getBoundingClientRect(), x = q.left + q.width / 2, y = q.top + q.height / 2;
      hit = q.width > 0 && x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
    });
    return hit;
  }
  function isSvg(el) { return el.namespaceURI === "http://www.w3.org/2000/svg"; }
  function rawAlpha(el) {
    var a = 1, n = el;
    while (n && n.nodeType === 1) { a *= parseFloat(w.getComputedStyle(n).opacity) || 0; n = n.parentNode; }
    return a;
  }
  /* a custom figure's step dims the parts it is not on (a spotlight): a part is judged as it is when its step lights it -
     the brightest it has been at the slide's stops so far - the way a kit or n2d figure is judged at its last step */
  function alphaOf(el) {
    var a = rawAlpha(el);
    if (el.__acShown && el.closest && el.closest(CONFIG.customSel)) { a = Math.max(a, el.__acShown); }
    return a;
  }
  function remember(slide) {
    each(slide.querySelectorAll(CONFIG.customSel + " *"), function (el) {
      el.__acShown = Math.max(el.__acShown || 0, rawAlpha(el));
    });
  }

  /* the colour painted under (x, y) below `el`: {c: colour} or {pic: true} over a picture, {unknown: true}.
     Only what is painted below it counts: a card drawn over a line is not that line's ground. */
  function groundAt(el, x, y, own) {
    var stack = d.elementsFromPoint(x, y), layers = [], i, n, st, c, at = stack.indexOf(el), done = false;
    /* pointer-events:none keeps a word and its pill out of the hit test (a 3D label): their own boxes paint its ground */
    if (at < 0 && !isSvg(el)) {
      for (n = el; n && n.nodeType === 1 && n !== d.documentElement && stack.indexOf(n) < 0; n = n.parentNode) {
        if (own && own(n)) { continue; }
        st = w.getComputedStyle(n);
        if (st.backgroundImage && st.backgroundImage !== "none") { break; }
        c = parse(st.backgroundColor);
        if (!c || c[3] === 0) { continue; }
        c[3] *= alphaOf(n);
        if (c[3] < 0.02) { continue; }
        layers.push(c);
        if (c[3] >= 0.99) { done = true; break; }
      }
    }
    for (i = done ? stack.length : at > 0 && isSvg(el) ? at : 0; i < stack.length; i++) {
      n = stack[i];
      if ((n === el && isSvg(el)) || (n !== el && el.contains(n)) || n === d.documentElement || n.id === "landing" || (own && own(n)) || (at >= 0 && i < at && n.contains(el))) { continue; }   /* a word's own box paints its ground; a box holding it is listed first but paints below it; the start card is no slide's ground (a one-slide deck is measured inside its 0.4 s fade) */
      if (/^(img|video|canvas|picture|iframe)$/i.test(n.tagName)) { return { pic: true }; }
      st = w.getComputedStyle(n);
      if (isSvg(n)) {
        if (n.tagName.toLowerCase() === "svg" || !/^(rect|circle|ellipse|path|polygon)$/i.test(n.tagName)) { continue; }
        /* a shape no bigger than a few times the element is a mark beside it (an arrowhead on its line), not its ground -
           unless it lies under the whole of it (a bar under its own shading) */
        var q = n.getBoundingClientRect(), e = el.getBoundingClientRect();
        var under = q.left <= e.left + 1 && q.top <= e.top + 1 && q.right >= e.right - 1 && q.bottom >= e.bottom - 1;
        if (!/^(text|tspan)$/i.test(el.tagName) && !under && q.width * q.height < CONFIG.groundTimes * Math.max(e.width * e.height, 1)) {
          continue;                                   /* a word's pill, however small, is its ground */
        }
        if (/url\(/.test(st.fill)) { return { unknown: true }; }
        c = parse(st.fill);
        if (!c || c[3] === 0) { continue; }
        c[3] *= (parseFloat(st.fillOpacity) || 0) * alphaOf(n);
      } else {
        if (st.backgroundImage && st.backgroundImage !== "none") {
          return /gradient/.test(st.backgroundImage) && !layers.length ? { unknown: true } : { pic: true };
        }
        c = parse(st.backgroundColor);
        if (!c || c[3] === 0) { continue; }
        c[3] *= alphaOf(n);
      }
      if (c[3] < 0.02) { continue; }
      layers.push(c);
      if (c[3] >= 0.99) { break; }
    }
    var g = [255, 255, 255, 1];
    for (i = layers.length - 1; i >= 0; i--) { g = layers[i][3] >= 0.99 ? layers[i] : over(layers[i], g); }
    return { c: g };
  }

  function label(el) {
    var t = el.tagName.toLowerCase(), c = el.getAttribute("class");
    return t + (el.id ? "#" + el.id : "") + (c ? "." + c.trim().split(/\s+/)[0] : "");
  }
  function ownText(el) {
    var s = "", k = el.childNodes, i;
    for (i = 0; i < k.length; i++) { if (k[i].nodeType === 3) { s += k[i].nodeValue; } }
    return s.trim();
  }
  function centre(r) { return [r.left + r.width / 2, r.top + r.height / 2]; }
  /* where a drawn line really runs: half way along it (the middle of its box can be off a bent or curved line) */
  function onLine(el, r) {
    try {
      var L = el.getTotalLength(), p = el.getPointAtLength(L / 2), m = el.getScreenCTM();
      if (L > 0 && m) { return [m.a * p.x + m.c * p.y + m.e, m.b * p.x + m.d * p.y + m.f]; }
    } catch (e) { /* not a shape with a length */ }
    return centre(r);
  }
  function paints(el) {
    var st = w.getComputedStyle(el), out = [], c;
    if (st.fill !== "none" && !/url\(/.test(st.fill) && el.tagName.toLowerCase() !== "line") {
      c = parse(st.fill); if (c) { c[3] *= parseFloat(st.fillOpacity) || 0; out.push(c); }
    }
    if (st.stroke !== "none" && parseFloat(st.strokeWidth) >= 1 && !/url\(/.test(st.stroke)) {
      c = parse(st.stroke); if (c) { c[3] *= parseFloat(st.strokeOpacity) || 0; out.push(c); }
    }
    return out;
  }
  /* a picture of a thing (a pictogram, a drawn device: [data-picture]) is seen as one object, as an icon is: it passes
     when the parts of it that stand out 3 : 1 against what is behind the picture cover enough of it to show its shape -
     its own details are not judged one against the next */
  function picture(ps, out) {      /* ps: the groups of one picture (a drawn part may lie in several layers) */
    var p = ps[0], key = p.getAttribute("data-picture"), best = 0, shown = null, stood = 0, big = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    ps.forEach(function (q) {
      var b = q.getBoundingClientRect();
      if (b.width || b.height) { x0 = Math.min(x0, b.left); y0 = Math.min(y0, b.top); x1 = Math.max(x1, b.right); y1 = Math.max(y1, b.bottom); }
    });
    var r = { left: x0, top: y0, width: x1 - x0, height: y1 - y0 };
    if (!(r.width >= CONFIG.minPx && r.height >= CONFIG.minPx)) { return; }
    var mine = function (n) { return ps.some(function (q) { return q === n || q.contains(n); }); };
    var g = groundAt(p, r.left + r.width / 2, r.top + r.height / 2, mine);
    if (g.pic) { out.onPicture++; return; }
    if (g.unknown) { return; }
    var parts = [];
    ps.forEach(function (q) {
      if (q.matches(CONFIG.marks)) { parts.push(q); }
      each(q.querySelectorAll(CONFIG.marks), function (el) { parts.push(el); });
    });
    parts.forEach(function (el) {
      var q = el.getBoundingClientRect(), A = q.width * q.height, top = 0, col = null;
      if (!seen(el) || !A) { return; }
      var a = alphaOf(el);
      paints(el).forEach(function (c) {
        c[3] *= a;
        var x = ratio(c[3] < 1 ? over(c, g.c) : c, g.c);
        if (x > top) { top = x; col = c; }
      });
      if (top >= CONFIG.mark) { stood += A; }
      if (A > big && col) { big = A; best = top; shown = col; }   /* what a finding names: its biggest part */
    });
    out.checked++;
    if (stood < CONFIG.pictureBody * r.width * r.height) {
      out.low.push({ sel: label(p) + "[data-picture]", what: "picture", ratio: Math.round(best * 100) / 100, need: CONFIG.mark,
                     colour: hex(shown), ground: hex(g.c), txt: key || "" });
    }
  }
  function seen(el) {
    var st = w.getComputedStyle(el);
    return st.display !== "none" && st.visibility !== "hidden" && alphaOf(el) >= 0.06;
  }

  function one(slide) {
    slide = slide || d.querySelector(CONFIG.slideSel + "." + CONFIG.activeClass);
    if (!slide) { return { error: "no active slide" }; }
    /* the slide at rest: its entrance and its fades finished (a word measured half faded in reads 2 : 1) */
    if (slide.getAnimations) {
      each(slide.getAnimations({ subtree: true }), function (a) { try { a.finish(); } catch (e) { /* endless: left */ } });
    }
    remember(slide);
    var cls = " " + (slide.getAttribute("class") || "") + " ";
    var out = { id: slide.id, title: slide.getAttribute("data-title") || "",
                ground: /\s(dark|photo)\s/.test(cls) ? "dark" : "light", low: [], checked: 0, onPicture: 0, tints: 0 };
    var free = d.createElement("style");          /* elementsFromPoint skips pointer-events:none - a drawing's panel too */
    free.textContent = "*{pointer-events:auto!important}";
    d.head.appendChild(free);
    try {
      var pics = [], byKey = {};
      each(slide.querySelectorAll(CONFIG.pictureSel), function (p) {
        if (p.closest(CONFIG.skipSel) || (p.parentNode.closest && p.parentNode.closest(CONFIG.pictureSel)) || !seen(p)) { return; }
        var k = p.getAttribute("data-picture"), s = p.ownerSVGElement;
        var key = k ? k : null, hit = key && byKey[key] ? byKey[key].filter(function (x) { return x.s === s; })[0] : null;
        if (hit) { hit.ps.push(p); return; }
        hit = { s: s, ps: [p] }; pics.push(hit);
        if (key) { (byKey[key] = byKey[key] || []).push(hit); }
      });
      pics.forEach(function (x) { picture(x.ps, out); });
      each(slide.querySelectorAll("*"), function (el) {
        if (el.closest(CONFIG.skipSel) || !seen(el)) { return; }
        /* in a picture its marks are judged with it; its words too when the picture is hidden from a reader (a pictogram's
           own digits), otherwise a word is a word */
        var inPic = el.closest(CONFIG.pictureSel);
        if (inPic && (!/^(text|tspan)$/i.test(el.tagName) || inPic.closest("[aria-hidden='true']"))) { return; }
        var r = el.getBoundingClientRect();
        if (r.width < CONFIG.minPx && r.height < CONFIG.minPx) { return; }
        var st = w.getComputedStyle(el), what, need, fg = [], t = "", fillOnly = false;
        if (isSvg(el)) {
          var tag = el.tagName.toLowerCase();
          if (tag === "text" || tag === "tspan") {
            t = (el.textContent || "").trim();
            if (!t || (tag === "text" && el.querySelector("tspan"))) { return; }
            what = "label"; need = CONFIG.label;
            fg.push(parse(st.fill));
          } else if (CONFIG.marks.split(",").indexOf(tag) >= 0) {
            var svg = el.ownerSVGElement, sr = svg ? svg.getBoundingClientRect() : r;
            if (r.width * r.height > CONFIG.panelShare * sr.width * sr.height) { return; }   /* a panel, the ground itself */
            what = "mark"; need = CONFIG.mark;
            if (st.stroke !== "none" && parseFloat(st.strokeWidth) >= 1 && !/url\(/.test(st.stroke)) {
              var s = parse(st.stroke); if (s) { s[3] *= parseFloat(st.strokeOpacity) || 0; fg.push(s); }
            }
            fillOnly = fg.length === 0;
            if (tag !== "line" && tag !== "polyline" && st.fill !== "none"     /* a line has no inside to fill */ && !/url\(/.test(st.fill) && !(fillOnly && underLabel(el, r))) {
              var f = parse(st.fill); if (f) { f[3] *= parseFloat(st.fillOpacity) || 0; fg.push(f); }
            }
          } else { return; }
        } else {
          t = ownText(el);
          if (!t) { return; }
          var fs = parseFloat(st.fontSize), wt = parseInt(st.fontWeight, 10) || 400;
          what = fs >= CONFIG.largePx || (fs >= CONFIG.largeBoldPx && wt >= CONFIG.boldWeight) ? "large" : "text";
          need = what === "large" ? CONFIG.large : CONFIG.text;
          fg.push(parse(st.color));
        }
        fg = fg.filter(function (c) { return c && c[3] > 0.02; });
        if (!fg.length) { return; }
        var tg = el.tagName.toLowerCase(), hollow = what === "mark" && st.fill === "none", g;
        /* an outline (a ring, a frame round a tank) is seen against what is outside it - on the side it shows best, a
           pipe may run along another; a line where it runs */
        if (hollow && (/^(rect|circle|ellipse|polygon)$/.test(tg) || (tg === "path" && /z\s*$/i.test(el.getAttribute("d") || "")))) {
          var cx = r.left + r.width / 2, cy = r.top + r.height / 2, fgc = fg[0], top = -1;
          [[cx, r.top - 2], [cx, r.bottom + 2], [r.left - 2, cy], [r.right + 2, cy]].forEach(function (q) {
            if (q[0] < 0 || q[1] < 0 || q[0] > w.innerWidth || q[1] > w.innerHeight) { return; }
            var gq = groundAt(el, q[0], q[1]);
            if (!gq.c) { if (top < 0) { g = gq; } return; }
            var x = ratio(fgc && fgc[3] < 1 ? over(fgc, gq.c) : fgc || gq.c, gq.c);
            if (x > top) { top = x; g = gq; }
          });
          g = g || groundAt(el, cx, cy);
        } else {
          var p = hollow && /^(path|line|polyline)$/.test(tg) ? onLine(el, r) : centre(r);
          g = groundAt(el, p[0], p[1]);
        }
        if (g.pic) { out.onPicture++; return; }
        if (g.unknown) { return; }
        out.checked++;
        var a = alphaOf(el), best = 0, shown = null;
        fg.forEach(function (c) {
          c = c.slice(); c[3] *= a;
          var x = ratio(c[3] < 1 ? over(c, g.c) : c, g.c);
          if (x > best) { best = x; shown = c; }
        });
        if (what === "mark" && fillOnly && best < CONFIG.tint) { out.tints++; return; }   /* a tint: a quiet area, no mark */
        if (what === "mark" && best < 1.05) { out.tints++; return; }   /* the ground's own colour: a part of that shape */
        /* a sheen or a shade: white or black laid thinly over a part (a lit edge, a glint, a done-shading) is light on
           that part, not a mark */
        if (what === "mark" && fg.every(function (c) {
          var grey = Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]) < 16 && (c[0] > 235 || c[0] < 20);
          return grey && c[3] * a < CONFIG.light;
        })) { out.tints++; return; }
        if (best < need) {
          out.low.push({ sel: label(el), what: what, ratio: Math.round(best * 100) / 100, need: need,
                         colour: hex(shown), ground: hex(g.c), txt: t.slice(0, CONFIG.txtSample) });
        }
      });
    } finally { free.remove(); }
    return out;
  }

  function wait(ms) { return new Promise(function (r) { w.setTimeout(r, ms); }); }

  function run(only) {
    var slides = d.querySelectorAll(CONFIG.slideSel);
    var start = d.querySelector(CONFIG.startBtnSel), next = d.querySelector(CONFIG.nextBtnSel);
    if (!next) {
      w.__auditExit = 1;
      return Promise.resolve({ ABORTED: "no next button (" + CONFIG.nextBtnSel + ")" });
    }
    var results = [], chain = Promise.resolve();
    if (start && !d.querySelector("." + CONFIG.activeClass)) {
      chain = chain.then(function () { start.click(); return wait(CONFIG.settleMs); });
    }
    chain = chain.then(function () {
      var prev = d.querySelector("#btnPrev"), back = Promise.resolve(), i;
      /* Home (the deck's key for the first slide), then Back until it shows: Back walks every stop of a stepping slide */
      d.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Home", keyCode: 36, bubbles: true }));
      for (i = 0; i < slides.length * 8; i++) {
        back = back.then(function () {
          if (prev && !slides[0].classList.contains(CONFIG.activeClass)) { prev.click(); return wait(120); }
        });
      }
      return back;
    }).then(function () { return wait(CONFIG.settleMs); });
    /* Next until the last slide stops changing: a stepping slide takes several Nexts, so one per slide stops short */
    var lastSlide = slides[slides.length - 1], cap = slides.length * 12;
    function step() {
      var cur = d.querySelector(CONFIG.slideSel + "." + CONFIG.activeClass);
      var idx = Array.prototype.indexOf.call(slides, cur);
      var r = only && only.indexOf(idx) < 0 ? { id: cur && cur.id, low: [], skipped: true } : one(cur);
      var sig = JSON.stringify([r.id, r.low, r.checked]);
      var done = cur === lastSlide && results.length && sig === results[results.length - 1].sig;
      r.sig = sig;
      r.slide = idx + 1;
      results.push(r);
      if (done || results.length >= cap) { return null; }
      next.click();
      return wait(CONFIG.settleMs).then(step);
    }
    chain = chain.then(step);
    return chain.then(function () {
      /* a stepping slide is seen at each Next; it is judged at its last step, every line shown - the lines still to come
         are dimmed on purpose until then */
      var last = {}, order = [], bad = [];
      results.forEach(function (r, k) {
        var key = r.id || "#" + k;
        if (!(key in last)) { order.push(key); }
        last[key] = { n: k + 1, r: r };
      });
      order.forEach(function (key) {
        var x = last[key];
        if (x.r.low && x.r.low.length) { bad.push({ n: x.r.slide, id: x.r.id, ground: x.r.ground, low: x.r.low }); }
      });
      w.__auditExit = bad.length ? 1 : 0;
      if (w.console) { console.log(bad.length ? "VERDICT: FAIL n=" + bad.length : "VERDICT: PASS"); }
      return {
        viewport: [w.innerWidth, w.innerHeight], slidesTotal: slides.length, steps: results.length,
        verdict: bad.length ? "FAIL n=" + bad.length : "PASS",
        need: "text " + CONFIG.text + ":1, large text " + CONFIG.large + ":1, drawing labels and marks " + CONFIG.mark + ":1",
        onPicture: results.reduce(function (s, r) { return s + (r.onPicture || 0); }, 0),
        problems: bad, all: results
      };
    });
  }

  function all(only) { return run(only); }
  var api = { all: all, run: run, one: one, groundAt: groundAt, CONFIG: CONFIG };
  w.__audit = w.__audit || {};
  w.__audit.contrast = api;
  return api;
})(window, document);
