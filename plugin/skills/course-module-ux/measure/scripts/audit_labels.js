/* ==========================================================================
   audit_labels.js - can every label be read where it stands, at every step
   and part-way through it? (docs/FACTORY_LAWS.md, Law 5: no text may ever be
   blocked or hard to read)

   THREE GAPS THIS CLOSES (the other probes judge a label against shapes and
   text, never against the pixels behind it, and a stepped figure only at the
   end of its steps)

     1  LABEL ON A PHOTO   a label (HTML .pin-lbl / .hlabel / [data-label], an
                           absolutely placed word, or an svg <text>) over a real
                           photograph. The pixels of the photo behind the label's
                           words are read (the photo drawn into a canvas the way
                           the page fits it: object-fit, preserveAspectRatio) and
                           the words must keep 4.5 : 1 against at least
                           1 - CONFIG.badShare of them. A solid plate (its own
                           background, an svg <rect> behind it) or a halo (svg
                           stroke, text-shadow) is judged against its own colour.
                           A label box also may not cover the part it names: the
                           point of its [data-anchor="#sel"] / [data-anchor-at="x,y"]
                           (x, y: 0 to 1 over the photo), or any pin
                           (CONFIG.pinSels) on the photo, lying inside the box.
                           The fix the finding names: a solid or halo background,
                           or the label moved to clear space.

     2  PINS ON A 3D MODEL (kit3d, HTML pills over the WebGL canvas)
                           at every step, at the default orbit and turned +45 and
                           -45 degrees: no pill over another pill, dot or stem; none
                           over the deck's text or the scene's caption; each pill
                           readable (its words 4.5 : 1 against its plate, or against
                           the canvas pixels read back when the plate is see-through);
                           no pill over the point of a pin (the part it names). A
                           pin whose point lies behind the model is dimmed by the
                           kit (class k3-occ) and is not judged.

     3  EVERY STEP, MID-STEP  every stepped figure - n2d (host.__n2), a figure-kit
                           drawing (svg.__kit), a 3D scene (host.__k3), or anything
                           with element.__auditSteps = {count, n, go} - is walked
                           step by step, and each step is caught at 25, 50 and 75 %
                           of its animation (running CSS transitions and Web
                           Animations are held there) and at its end. Labels are
                           judged on each frame for text over text, text over a pin
                           and (on a photo) readability. A label covered for a
                           moment is a finding.

   HOW TO RUN (serve over http, then in the page)
     await AuditLabels.all()            every slide of a deck (Start is pressed)
     await AuditLabels.page()           the page as it is: photos, then every figure's steps
     AuditLabels.photo(root)            labels on photos, now -> findings
     AuditLabels.pins3d(api, where)     the pins of one 3D scene, now -> findings
     await AuditLabels.walk(root, fn)   every step and frame of every figure under root
   sets window.__auditExit to 0 or 1 (also window.__audit.labels).
   ES5-safe syntax.
   ========================================================================== */
var AuditLabels = (function (w, d) {
  "use strict";

  var CONFIG = {
    slideSel: ".slide",
    activeClass: "active",
    startBtnSel: "#startBtn, [data-audit-start], .deck-start",
    settleMs: 420,
    need: 4.5,                  /* label words on what is behind them */
    badShare: 0.2,              /* at most this share of the sampled ground may fall under CONFIG.need */
    grid: [14, 5],              /* samples across, down, over the words' own boxes */
    labelSels: [".pin-lbl", ".pin-label", ".hlabel", "[data-label]", ".photo-label"],
    pinSels: [".pin", "[data-pin]"],
    phases: [0.25, 0.5, 0.75, 1],      /* of a step's animation time: where it is held */
    orbit: [0, -45, 45],               /* degrees from the step's own camera */
    overlapPx: 2,
    minPhotoPx: 24
  };
  var PHOTO_RX = /\.(jpe?g|png|webp|avif|gif)(\?|#|$)/i, DATA_RX = /^data:image\/(png|jpe?g|webp|gif|avif)/i;
  var FIX = "give the label a solid or halo background, or move it to clear space";

  function sleep(ms) { return new Promise(function (r) { w.setTimeout(r, ms); }); }
  function qa(root, sel) { return Array.prototype.slice.call((root || d).querySelectorAll(sel)); }
  function tag(el) { return (el.tagName || "").toLowerCase(); }
  function isSvgEl(el) { return !!el.ownerSVGElement || tag(el) === "svg"; }
  function r1(x) { return Math.round(x * 10) / 10; }

  /* ---------------------------------------------------------------- colour */
  function parse(s) {
    var m = /rgba?\(([^)]+)\)/.exec(s || ""), p;
    if (!m) { return null; }
    p = m[1].split(/[\s,\/]+/).filter(Boolean).map(parseFloat);
    if (p.length < 3 || p.some(isNaN)) { return null; }
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  }
  function over(top, under) {
    var a = top[3] == null ? 1 : top[3];
    return [top[0] * a + under[0] * (1 - a), top[1] * a + under[1] * (1 - a), top[2] * a + under[2] * (1 - a), 1];
  }
  function lum(c) {
    var v = [c[0], c[1], c[2]].map(function (x) { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function hex(c) { return "#" + [c[0], c[1], c[2]].map(function (x) { x = Math.round(x); return (x < 16 ? "0" : "") + x.toString(16); }).join(""); }

  /* ---------------------------------------------------------------- what is on screen */
  function seen(el) {
    var o = 1, x, cs;
    for (x = el; x && x.nodeType === 1; x = x.parentNode) {
      cs = getComputedStyle(x);
      if (cs.display === "none" || cs.visibility === "hidden") { return 0; }
      o *= parseFloat(cs.opacity);
    }
    return o;
  }
  function rectOf(r) { return { x: r.left, y: r.top, x2: r.right, y2: r.bottom }; }
  function inside(p, r) { return p.x >= r.x && p.x <= r.x2 && p.y >= r.y && p.y <= r.y2; }
  function overlap(a, b) { return Math.min(a.x2, b.x2) - Math.max(a.x, b.x) > CONFIG.overlapPx && Math.min(a.y2, b.y2) - Math.max(a.y, b.y) > CONFIG.overlapPx; }
  function centre(r) { return { x: (r.x + r.x2) / 2, y: (r.y + r.y2) / 2 }; }
  function name(el) {
    var s = tag(el);
    if (el.id) { return s + "#" + el.id; }
    if (el.classList && el.classList.length) { return s + "." + el.classList[0]; }
    return s;
  }
  function words(el) { return (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 40); }
  function ownText(el) {
    var i, n;
    for (i = 0; i < el.childNodes.length; i++) { n = el.childNodes[i]; if (n.nodeType === 3 && n.nodeValue.trim()) { return true; } }
    return false;
  }
  /* the rectangle of every line of an element's own words */
  function inkRects(el) {
    var out = [], i, n, rg, rs, j;
    if (isSvgEl(el) && tag(el) === "text") {
      var b = el.getBoundingClientRect(), pad = b.height * 0.18;       /* the box holds the line's air above and below the letters */
      return b.width > 0 && b.height > 0 ? [{ x: b.left, y: b.top + pad, x2: b.right, y2: b.bottom - pad }] : [];
    }
    for (i = 0; i < el.childNodes.length; i++) {
      n = el.childNodes[i];
      if (n.nodeType !== 3 || !n.nodeValue.trim()) { continue; }
      rg = d.createRange(); rg.selectNodeContents(n);
      rs = rg.getClientRects();
      for (j = 0; j < rs.length; j++) { if (rs[j].width > 1 && rs[j].height > 1) { out.push(rectOf(rs[j])); } }
    }
    return out;
  }

  /* ---------------------------------------------------------------- photographs and their pixels */
  var IMG = {};     /* url -> Image, loaded for the canvas */
  function urlOf(ph) { return tag(ph) === "img" ? (ph.currentSrc || ph.getAttribute("src") || "") : (ph.getAttribute("href") || ph.getAttribute("xlink:href") || ""); }
  function isPhotoUrl(u) { return DATA_RX.test(u) || PHOTO_RX.test(u); }
  function photos(root) {
    return qa(root, "img, image").filter(function (ph) {
      var r = ph.getBoundingClientRect();
      return isPhotoUrl(urlOf(ph)) && r.width >= CONFIG.minPhotoPx && r.height >= CONFIG.minPhotoPx && seen(ph) > 0.3 &&
             !ph.closest("[data-audit-ignore]");
    });
  }
  /* wait until every photograph under root can be read - a canvas read needs the picture decoded */
  function preload(root) {
    return Promise.all(photos(root).map(function (ph) {
      return new Promise(function (ok) {
        var u = urlOf(ph), im = IMG[u];
        if (!im) { im = IMG[u] = new Image(); im.src = u; }
        if (im.complete && im.naturalWidth) { ok(); return; }
        im.onload = im.onerror = function () { ok(); };
        w.setTimeout(ok, 2000);
      });
    }));
  }
  function posFrac(v, horizontal) {
    var parts = String(v || "50% 50%").split(/\s+/), s = parts[horizontal ? 0 : 1] || "50%";
    if (s === "left" || s === "top") { return 0; }
    if (s === "right" || s === "bottom") { return 1; }
    if (s === "center") { return 0.5; }
    return /%$/.test(s) ? parseFloat(s) / 100 : 0.5;
  }
  /* where the picture is drawn in the page: {x, y, w, h} in client px, and the picture itself */
  function drawn(ph) {
    var u = urlOf(ph), im = tag(ph) === "img" && ph.complete && ph.naturalWidth ? ph : IMG[u], b = ph.getBoundingClientRect(), nw, nh, mode = "fill", px = 0.5, py = 0.5, k, cs, par, m;
    if (!im || !im.naturalWidth) { return null; }
    nw = im.naturalWidth; nh = im.naturalHeight;
    if (tag(ph) === "img") {
      cs = getComputedStyle(ph); mode = cs.objectFit || "fill"; px = posFrac(cs.objectPosition, true); py = posFrac(cs.objectPosition, false);
    } else {
      par = (ph.getAttribute("preserveAspectRatio") || "xMidYMid meet").split(/\s+/);
      m = /x(Min|Mid|Max)Y(Min|Mid|Max)/.exec(par[0]);
      if (par[0] === "none") { mode = "fill"; }
      else { mode = par[1] === "slice" ? "cover" : "contain"; if (m) { px = m[1] === "Min" ? 0 : m[1] === "Max" ? 1 : 0.5; py = m[2] === "Min" ? 0 : m[2] === "Max" ? 1 : 0.5; } }
    }
    k = mode === "cover" ? Math.max(b.width / nw, b.height / nh) : mode === "contain" ? Math.min(b.width / nw, b.height / nh)
      : mode === "scale-down" ? Math.min(1, b.width / nw, b.height / nh) : mode === "none" ? 1 : 0;
    var dw = k ? nw * k : b.width, dh = k ? nh * k : b.height;
    return { im: im, x: b.left + (b.width - dw) * px, y: b.top + (b.height - dh) * py, w: dw, h: dh, nw: nw, nh: nh, box: rectOf(b) };
  }
  var cv = null;
  /* the photo's pixels under a client rectangle: [[r, g, b], ...] or null (not read: outside the picture, or the canvas is tainted) */
  function pixelsUnder(ph, r) {
    var D = drawn(ph), gx = CONFIG.grid[0], gy = CONFIG.grid[1], x0, y0, x1, y1, sx, sy, sw, sh, data, out = [], i;
    if (!D) { return null; }
    x0 = Math.max(r.x, D.x, D.box.x); y0 = Math.max(r.y, D.y, D.box.y); x1 = Math.min(r.x2, D.x + D.w, D.box.x2); y1 = Math.min(r.y2, D.y + D.h, D.box.y2);
    if (x1 - x0 < 1 || y1 - y0 < 1) { return null; }
    sx = (x0 - D.x) / D.w * D.nw; sy = (y0 - D.y) / D.h * D.nh; sw = (x1 - x0) / D.w * D.nw; sh = (y1 - y0) / D.h * D.nh;
    cv = cv || d.createElement("canvas");
    cv.width = gx; cv.height = gy;
    try {
      var g = cv.getContext("2d");
      g.clearRect(0, 0, gx, gy);
      g.drawImage(D.im, sx, sy, sw, sh, 0, 0, gx, gy);
      data = g.getImageData(0, 0, gx, gy).data;
    } catch (e) { return null; }
    for (i = 0; i < data.length; i += 4) { out.push(over([data[i], data[i + 1], data[i + 2], data[i + 3] / 255], [255, 255, 255, 1])); }
    return out;
  }

  /* ---------------------------------------------------------------- the labels on a photo */
  function labelBox(el) {
    var x;
    for (x = el; x && x.nodeType === 1; x = x.parentElement) { if (CONFIG.labelSels.some(function (s) { return x.matches(s); })) { return x; } }
    return el;
  }
  function positioned(el, stop) {
    var x, p;
    for (x = el; x && x !== stop && x !== d.body; x = x.parentElement) { p = getComputedStyle(x).position; if (p === "absolute" || p === "fixed") { return true; } }
    return false;
  }
  function labelsOver(root, ph, box) {
    var out = [], seenBox = [];
    qa(root, "*").forEach(function (el) {
      if (el === ph || ph.contains(el) || el.contains(ph) || /^(script|style|svg|g|defs|img|image)$/.test(tag(el)) || (tag(el) !== "text" && !ownText(el)) || seen(el) < 0.5) { return; }
      var ink = inkRects(el), c, bx, isSvg = isSvgEl(el);
      if (!ink.length) { return; }
      c = centre(ink[0]);
      if (!inside(c, box)) { return; }
      bx = isSvg ? el : labelBox(el);
      if (!isSvg && !(bx !== el || CONFIG.labelSels.some(function (s) { return el.matches(s); })) && !positioned(el, ph.parentElement)) { return; }
      if (isSvg && tag(el) !== "text") { return; }
      if (seenBox.indexOf(el) >= 0) { return; }
      seenBox.push(el);
      out.push({ el: el, box: bx, ink: ink });
    });
    return out;
  }
  /* the layers a label's words are painted on top of the photo, bottom first: ancestors' backgrounds, then its own */
  function layersOf(L, ph) {
    var out = [], x, c, cs;
    if (isSvgEl(L.el)) {
      var svg = L.el.ownerSVGElement, tr = L.ink[0], pa = ph.getBoundingClientRect(), found = null;
      qa(svg, "rect, path").forEach(function (sh) {
        if (!(sh.compareDocumentPosition(L.el) & 4) || sh === ph) { return; }
        var sr = sh.getBoundingClientRect(), css = getComputedStyle(sh), f = parse(css.fill), o = f ? f[3] * parseFloat(css.fillOpacity || 1) * parseFloat(css.opacity || 1) : 0;
        if (!f || o < 0.9 || sr.width * sr.height > pa.width * pa.height * 0.7) { return; }
        if (tr.x >= sr.left - 1 && tr.x2 <= sr.right + 1 && tr.y >= sr.top - 1 && tr.y2 <= sr.bottom + 1) { found = [f[0], f[1], f[2], 1]; }
      });
      if (found) { out.push(found); }
      return out;
    }
    for (x = L.el; x && x !== d.body && !x.contains(ph); x = x.parentElement) {
      cs = getComputedStyle(x); c = parse(cs.backgroundColor);
      if (c && c[3] > 0) { out.unshift(c); }
    }
    return out;
  }
  function textColour(el) {
    var cs = getComputedStyle(el), c = parse(isSvgEl(el) ? cs.fill : cs.color) || [0, 0, 0, 1], o = seen(el);
    return [c[0], c[1], c[2], c[3] * (o > 1 ? 1 : o) * (isSvgEl(el) ? parseFloat(cs.fillOpacity || 1) : 1)];
  }
  /* a halo: svg stroke round the words, or a text-shadow with a colour */
  function haloOf(el) {
    var cs = getComputedStyle(el), s, ts;
    if (isSvgEl(el)) {
      s = parse(cs.stroke);
      return s && s[3] > 0.5 && parseFloat(cs.strokeWidth) >= 1.5 ? [s[0], s[1], s[2], 1] : null;
    }
    ts = cs.textShadow && cs.textShadow !== "none" ? parse(cs.textShadow) : null;
    return ts && ts[3] >= 0.5 ? [ts[0], ts[1], ts[2], 1] : null;
  }
  function anchorsOf(root, L, ph) {
    var out = [], a = L.box.getAttribute && L.box.getAttribute("data-anchor"), at = L.box.getAttribute && L.box.getAttribute("data-anchor-at"), t, p, D, named = null;
    if (a) {
      t = root.querySelector(a) || d.querySelector(a);
      if (t) { var tr = t.getBoundingClientRect(); named = t; out.push({ x: tr.left + tr.width / 2, y: tr.top + tr.height / 2, own: true, what: "the part it names " + a }); }
    }
    if (at) {
      p = at.split(/[\s,]+/).map(parseFloat); D = ph.getBoundingClientRect();
      if (p.length === 2 && !isNaN(p[0]) && !isNaN(p[1])) { out.push({ x: D.left + p[0] * D.width, y: D.top + p[1] * D.height, own: true, what: "the part it names (" + at + ")" }); }
    }
    qa(root, CONFIG.pinSels.join(",")).forEach(function (pin) {
      if (L.box.contains(pin) || pin === named || seen(pin) < 0.3) { return; }
      var pr = pin.getBoundingClientRect(), pc = { x: pr.left + pr.width / 2, y: pr.top + pr.height / 2 };
      if (inside(pc, rectOf(ph.getBoundingClientRect()))) { out.push({ x: pc.x, y: pc.y, own: false, what: "pin " + (words(pin) || name(pin)) }); }
    });
    return out;
  }

  /* every label over a photo under root, now -> findings */
  function photo(root, where) {
    var out = [];
    root = root || d;
    photos(root).forEach(function (ph) {
      var box = rectOf(ph.getBoundingClientRect()), pn = name(ph);
      labelsOver(root, ph, box).forEach(function (L) {
        var txt = textColour(L.el), halo = haloOf(L.el), lay = layersOf(L, ph), key = name(L.el), px = null, ratios = [], solid = null, bad = 0, i, worst, c, rs, rect;
        /* a plate of its own, or a halo: the words are judged against that colour, not the photo */
        if (lay.length && lay[lay.length - 1][3] >= 0.95) { solid = lay[lay.length - 1]; }
        else if (halo) { solid = halo; }
        if (solid) {
          c = over(txt, solid); rs = ratio(c, solid);
          if (rs < CONFIG.need) { out.push({ check: "label on photo", where: where, sel: key, txt: words(L.el), ratio: r1(rs), need: CONFIG.need, ground: hex(solid) + (halo && solid === halo ? " (halo)" : " (plate)"), detail: "the label's words " + hex(c) + " on its own " + hex(solid) + " = " + r1(rs) + " : 1 - needs " + CONFIG.need + " : 1" }); }
        } else {
          L.ink.forEach(function (rect0) {
            var pxs = pixelsUnder(ph, rect0);
            if (pxs) { px = (px || []).concat(pxs); }
          });
          if (px) {
            px.forEach(function (p) {
              var g = lay.reduce(function (under, l) { return over(l, under); }, p), rr = ratio(over(txt, g), g);
              ratios.push(rr); if (rr < CONFIG.need) { bad++; }
            });
            if (bad / px.length > CONFIG.badShare) {
              ratios.sort(function (a, b) { return a - b; });
              worst = ratios[0];
              out.push({ check: "label on photo", where: where, sel: key, txt: words(L.el), ratio: r1(worst), median: r1(ratios[Math.floor(ratios.length / 2)]), need: CONFIG.need, photo: pn,
                         detail: "the label's words " + hex(txt) + " are under " + CONFIG.need + " : 1 on " + Math.round(100 * bad / px.length) + " % of the photo behind them (worst " + r1(worst) + " : 1, median " + r1(ratios[Math.floor(ratios.length / 2)]) + " : 1) - " + FIX });
            }
          } else { out.skipped = (out.skipped || 0) + 1; }
        }
        /* the label's box must not lie on the part it names */
        rect = rectOf(L.box.getBoundingClientRect());
        anchorsOf(root, L, ph).forEach(function (a) {
          if (inside(a, rect)) { out.push({ check: "label covers its part", where: where, sel: key, txt: words(L.el), at: [Math.round(a.x), Math.round(a.y)], detail: "the label's box covers " + a.what + " - " + FIX }); }
        });
      });
    });
    return out;
  }

  /* ---------------------------------------------------------------- label against label, on one frame */
  function labelEls(host) {
    var sel = CONFIG.labelSels.concat([".k3-pill"]).join(","), out = [];
    qa(host, "text, " + sel).forEach(function (el) {
      if (tag(el) !== "text" && !ownText(el) && !el.matches(sel)) { return; }
      if (seen(el) < 0.5 || el.closest(".n2-pic")) { return; }
      var ink = inkRects(el);
      if (tag(el) !== "text" && !ink.length) { return; }
      out.push({ el: el, ink: ink, box: rectOf(el.getBoundingClientRect()) });
    });
    return out.filter(function (a) { return !out.some(function (b) { return b !== a && b.el.contains(a.el) && b.el.matches(sel); }); });
  }
  function collide(host, where) {
    var out = [], L = labelEls(host), pins = qa(host, CONFIG.pinSels.join(",")).filter(function (p) { return seen(p) > 0.5; });
    function ov(a, b) { return a.ink.some(function (x) { return b.ink.some(function (y) { return overlap(x, y); }); }); }
    L.forEach(function (a, i) {
      var j, b;
      for (j = i + 1; j < L.length; j++) {
        b = L[j];
        if (a.el.contains(b.el) || b.el.contains(a.el) || !a.ink.length || !b.ink.length) { continue; }
        if (ov(a, b)) { out.push({ check: "label over label", where: where, sel: name(a.el), txt: words(a.el), other: name(b.el), otherTxt: words(b.el), detail: "\"" + words(a.el) + "\" is printed over \"" + words(b.el) + "\"" }); }
      }
      pins.forEach(function (p) {
        if (a.el.contains(p) || p.contains(a.el)) { return; }
        var pr = p.getBoundingClientRect(), pc = { x: pr.left + pr.width / 2, y: pr.top + pr.height / 2 };
        if (inside(pc, a.box) && a.ink.length) { out.push({ check: "label over pin", where: where, sel: name(a.el), txt: words(a.el), other: name(p), detail: "\"" + words(a.el) + "\" covers the pin " + (words(p) || name(p)) }); }
      });
    });
    return out;
  }

  /* ---------------------------------------------------------------- 3D pins */
  function pins3d(api, where) {
    var out = [], S = api && api.scene, wrap, lr, cvs, cr, labels = [], deck = [], scope, tw, n;
    if (!S || !S.ok) { out.skipped = 1; return out; }
    wrap = S.wrap; lr = S.labelLayer.getBoundingClientRect(); cvs = S.r.domElement; cr = cvs.getBoundingClientRect();
    S.labels.forEach(function (l) {
      if (!l.shown) { return; }
      var pr = rectOf(l.pill.getBoundingClientRect()), dot = l.dot ? rectOf(l.dot.getBoundingClientRect()) : null, st = l.stem ? rectOf(l.stem.getBoundingClientRect()) : null;
      labels.push({ l: l, text: l.text, occ: !!l.occ, pill: pr, dot: dot, stem: st, at: { x: lr.left + l.sx, y: lr.top + l.sy } });
    });
    labels = labels.filter(function (x) { return !x.occ; });                      /* a pin behind the model is dimmed by the kit, not judged */
    /* the deck's words: every text line of the slide outside the scene, and the scene's own caption */
    scope = wrap.closest(".slide") || d.body;
    tw = d.createTreeWalker(scope, NodeFilter.SHOW_TEXT, null, false);
    while ((n = tw.nextNode())) {
      if (!n.nodeValue.trim() || wrap.contains(n) || !n.parentElement || seen(n.parentElement) < 0.5 || /^(script|style)$/.test(tag(n.parentElement))) { continue; }
      var rg = d.createRange(), rs, j; rg.selectNodeContents(n); rs = rg.getClientRects();
      for (j = 0; j < rs.length; j++) { if (rs[j].width > 1 && rs[j].height > 1) { deck.push({ r: rectOf(rs[j]), t: n.nodeValue.trim().slice(0, 30) }); } }
    }
    if (S.cap && S.cap.style.display !== "none" && S.cap.textContent) { deck.push({ r: rectOf(S.cap.getBoundingClientRect()), t: S.cap.textContent.trim().slice(0, 30) }); }
    labels.forEach(function (a, i) {
      var j, b, cs = getComputedStyle(a.l.pill), bg = parse(cs.backgroundColor) || [0, 0, 0, 0], fg = parse(cs.color) || [0, 0, 0, 1], res;
      for (j = i + 1; j < labels.length; j++) {
        b = labels[j];
        if (overlap(a.pill, b.pill) || (b.dot && overlap(a.pill, b.dot)) || (a.dot && overlap(b.pill, a.dot)) || (b.stem && overlap(a.pill, b.stem)) || (a.stem && overlap(b.pill, a.stem))) {
          out.push({ check: "pin over pin", where: where, part: a.l.key, text: a.text, other: b.l.key, otherText: b.text, detail: "the 3D label \"" + a.text + "\" is over \"" + b.text + "\"" });
        }
      }
      deck.forEach(function (t) {
        if (overlap(a.pill, t.r)) { out.push({ check: "pin over text", where: where, part: a.l.key, text: a.text, other: t.t, detail: "the 3D label \"" + a.text + "\" is over the slide's words \"" + t.t + "\"" }); }
      });
      /* the point of any pin (the part it names) lies on no pill */
      labels.forEach(function (b) {
        if (inside(b.at, a.pill)) { out.push({ check: "pin covers its part", where: where, part: b.l.key, text: b.text, other: a.text, detail: "the 3D label \"" + a.text + "\" covers the point where \"" + b.text + "\" names its part" }); }
      });
      /* readable: against its plate, or against the pixels of the canvas when the plate lets them through */
      if (bg[3] >= 0.95) { res = ratio(over(fg, bg), bg); if (res < CONFIG.need) { out.push({ check: "pin unreadable", where: where, part: a.l.key, text: a.text, ratio: r1(res), need: CONFIG.need, detail: "the 3D label \"" + a.text + "\" is " + r1(res) + " : 1 on its own plate - needs " + CONFIG.need + " : 1" }); } }
      else {
        var px = canvasPixels(cvs, cr, a.pill, S);
        if (px) {
          var bad = 0, worst = 99;
          px.forEach(function (p) { var gd = over(bg, p), rr = ratio(over(fg, gd), gd); if (rr < CONFIG.need) { bad++; } worst = Math.min(worst, rr); });
          if (bad / px.length > CONFIG.badShare) { out.push({ check: "pin unreadable", where: where, part: a.l.key, text: a.text, ratio: r1(worst), need: CONFIG.need, detail: "the 3D label \"" + a.text + "\" is under " + CONFIG.need + " : 1 on " + Math.round(100 * bad / px.length) + " % of the model behind it (worst " + r1(worst) + " : 1) - give it a solid plate" }); }
        } else { out.skipped = (out.skipped || 0) + 1; }
      }
    });
    return out;
  }
  /* the WebGL canvas's pixels under a client rectangle - read in the same task as the frame was drawn */
  function canvasPixels(cvs, cr, r, S) {
    var gx = CONFIG.grid[0], gy = CONFIG.grid[1], kx = cvs.width / cr.width, ky = cvs.height / cr.height, x0 = Math.max(r.x, cr.left), y0 = Math.max(r.y, cr.top), x1 = Math.min(r.x2, cr.right), y1 = Math.min(r.y2, cr.bottom), data, out = [], i, back = [255, 255, 255, 1], x;
    if (x1 - x0 < 1 || y1 - y0 < 1) { return null; }
    for (x = cvs.parentElement; x; x = x.parentElement) { var c = parse(getComputedStyle(x).backgroundColor); if (c && c[3] > 0.9) { back = c; break; } }
    var cv2 = d.createElement("canvas"); cv2.width = gx; cv2.height = gy;
    try {
      var g = cv2.getContext("2d");
      g.drawImage(cvs, (x0 - cr.left) * kx, (y0 - cr.top) * ky, (x1 - x0) * kx, (y1 - y0) * ky, 0, 0, gx, gy);
      data = g.getImageData(0, 0, gx, gy).data;
    } catch (e) { return null; }
    for (i = 0; i < data.length; i += 4) { out.push(over([data[i], data[i + 1], data[i + 2], data[i + 3] / 255], back)); }
    return out;
  }

  /* ---------------------------------------------------------------- stepped figures */
  function steppers(root) {
    var out = [];
    qa(root, "[data-n2d]").forEach(function (h) {
      var f = h.__n2;
      if (f && typeof f === "object" && typeof f.go === "function" && f.count > 1) { out.push({ kind: "n2d", host: h, count: f.count, go: function (k, still) { f.go(k, still); } }); }
    });
    qa(root, "svg").forEach(function (v) {
      var f = v.__kit;
      if (f && f.steps && f.steps() && f.go) { out.push({ kind: "drawing", host: v, count: f.steps() + 1, go: function (k, still) { f.go(k, still); } }); }
    });
    qa(root, "[data-kit3d]").forEach(function (h) {
      var a = h.__k3;
      if (a && a.scene && a.steps && a.steps() > 0) {          /* one step still has its orbit to walk */ out.push({ kind: "3d", host: h, api: a, count: a.steps(), go: function (k) { a.step(k); } }); }
    });
    qa(root, "*").forEach(function (h) {
      var f = h.__auditSteps;
      if (f && typeof f.go === "function" && f.count > 1) { out.push({ kind: "steps", host: h, count: f.count, go: function (k, still) { f.go(k, still); } }); }
    });
    return out;
  }
  function animationsIn(host) {
    return (d.getAnimations ? d.getAnimations() : []).filter(function (a) {
      var t = a.effect && a.effect.target, e = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming().endTime : 0;
      return t && host.contains(t) && isFinite(e) && e > 0;
    });
  }
  function hold(anims, T, p) {
    anims.forEach(function (a) { try { a.pause(); a.currentTime = Math.min(p * T, a.effect.getComputedTiming().endTime); } catch (e) { /* gone */ } });
  }
  function release(anims) { anims.forEach(function (a) { try { a.finish(); } catch (e) { /* gone */ } }); }
  function flush(host) { host.getBoundingClientRect(); getComputedStyle(host).opacity; }

  /* walk root's figures: fn(frame) runs on every frame; frame = {kind, host, step, phase, orbit, api} */
  function walk(root, fn) {
    var list = steppers(root || d), count = 0;
    list.forEach(function (st) {
      var k, pi, oi, anims, T, p, o;
      if (st.kind === "3d") {
        var api = st.api, rest = function (n) { api.step(n); api.hold(1); };       /* the step's own camera, its tween run out */
        if (api.show) { api.show(); }
        for (k = 0; k < st.count; k++) {
          if (k > 0) { rest(k - 1); api.step(k); }
          else { rest(0); }
          if (k > 0) {
            for (pi = 0; pi < CONFIG.phases.length - 1; pi++) { api.hold(CONFIG.phases[pi]); count++; fn({ kind: "3d", host: st.host, api: api, step: k, phase: CONFIG.phases[pi], orbit: 0 }); }
          }
          rest(k);
          for (oi = 0; oi < CONFIG.orbit.length; oi++) {
            o = CONFIG.orbit[oi];
            if (o) { api.orbit(o, 0); }
            count++; fn({ kind: "3d", host: st.host, api: api, step: k, phase: 1, orbit: o });
            rest(k);
          }
        }
        rest(0);
        return;
      }
      st.go(0, true); flush(st.host);
      for (k = 0; k < st.count; k++) {
        if (k > 0) { st.go(k - 1, true); flush(st.host); release(animationsIn(st.host)); }
        st.go(k, k === 0); flush(st.host);
        anims = k === 0 ? [] : animationsIn(st.host);
        T = anims.reduce(function (m, a) { return Math.max(m, a.effect.getComputedTiming().endTime); }, 0);
        for (pi = 0; pi < CONFIG.phases.length; pi++) {
          p = CONFIG.phases[pi];
          if (!anims.length && p < 1) { continue; }
          if (anims.length) { hold(anims, T, p); }
          count++;
          fn({ kind: st.kind, host: st.host, step: k, phase: p, orbit: 0 });
        }
        release(anims);
      }
      st.go(0, true); flush(st.host);
    });
    return count;
  }
  function when(f) {
    return "step " + f.step + (f.orbit ? ", turned " + (f.orbit > 0 ? "+" : "") + f.orbit + " deg" : "") + (f.phase < 1 ? ", " + Math.round(f.phase * 100) + " % through" : "");
  }
  /* judge every frame of every figure under root -> findings (one per distinct finding, with the first frame it was seen on) */
  function figures(root, where) {
    var out = [], have = {}, frames = 0;
    function add(list, f) {
      list.forEach(function (x) {
        var key = [x.check, x.sel || x.part, x.other || "", x.txt || x.text || ""].join("|");
        if (have[key]) { return; }
        have[key] = 1; x.where = where + " " + when(f); x.step = f.step; x.phase = f.phase; x.orbit = f.orbit; out.push(x);
      });
    }
    frames = walk(root, function (f) {
      if (f.kind === "3d") { add(pins3d(f.api, where), f); return; }
      add(collide(f.host, where), f);
      add(photo(f.host.closest(CONFIG.slideSel) || f.host.parentElement || d.body, where), f);
    }) || 0;
    out.frames = frames;
    return out;
  }

  /* ---------------------------------------------------------------- the whole deck, or the page as it is */
  function verdict(findings, extra) {
    var res = { verdict: findings.length ? "FAIL n=" + findings.length : "PASS", findings: findings, need: "labels on photos " + CONFIG.need + " : 1; pins clear of pins, words and their parts" };
    Object.keys(extra || {}).forEach(function (k) { res[k] = extra[k]; });
    w.__auditExit = findings.length ? 1 : 0;
    if (w.console) { console.log(res.verdict); }
    return res;
  }
  function page(root) {
    root = root || d;
    return preload(root).then(function () {
      var out = photo(root, "page").concat(figures(root, "page"));
      return verdict(out, { frames: out.frames || 0 });
    });
  }
  function all(only) {
    var sb = d.querySelector(CONFIG.startBtnSel), go = sb && getComputedStyle(sb).display !== "none" ? (sb.click(), sleep(400)) : Promise.resolve();
    return go.then(function () {
      var slides = qa(d, CONFIG.slideSel), out = [], problems = [], frames = 0, skipped = 0;
      function step(i) {
        if (i >= slides.length) { return Promise.resolve(); }
        if (only && only.indexOf(i) < 0) { return step(i + 1); }
        slides.forEach(function (x, j) { x.classList.toggle(CONFIG.activeClass, j === i); });
        try { w.dispatchEvent(new Event("resize")); } catch (e) { /* an old engine */ }
        return sleep(CONFIG.settleMs).then(function () { return preload(slides[i]); }).then(function () {
          var s = slides[i], where = "slide " + (i + 1) + (s.id ? " (" + s.id + ")" : ""), ph = photo(s, where), fg = figures(s, where), f = ph.concat(fg);
          frames += fg.frames || 0; skipped += ph.skipped || 0;
          if (f.length) { problems.push({ n: i + 1, id: s.id, findings: f.map(function (x) { return x.check + ": " + x.detail + " [" + x.where + "]"; }) }); }
          out = out.concat(f);
          return step(i + 1);
        });
      }
      return step(0).then(function () { return verdict(out, { slidesTotal: slides.length, frames: frames, problems: problems, unread: skipped }); });
    });
  }

  var api = { all: all, page: page, photo: photo, pins3d: pins3d, collide: collide, walk: walk, figures: figures, preload: preload, steppers: steppers, CONFIG: CONFIG };
  w.__audit = w.__audit || {};
  w.__audit.labels = api;
  return api;
})(window, document);
