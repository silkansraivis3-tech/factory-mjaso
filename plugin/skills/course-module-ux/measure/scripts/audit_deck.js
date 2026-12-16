/* ==========================================================================
   audit_deck.js — course-agnostic deck audit probe.

   WHAT IT DOES
     Walks every slide of an HTML deck, reveals every progressive-reveal
     element, waits for the slide transition to settle, and measures:
       low       text contrast below the WCAG threshold for its size
       small     text below the minimum readable px
       spill     elements overhanging the slide box
       tap       controls below the minimum touch-target px
       strip     2.69.0 - a photograph its frame crops to a strip: under half of its height shows (a column: 40 % of its width)
                 (gas M01 s11 at 1280x720: a ship photo 1.9 : 1 in a 5.6 : 1 band showed a third of it - sky and a mast)
       svgSmall  SVG <text> whose EFFECTIVE px (declared x render scale) is small
       scroll    a slide body taller than the screen - the deck has no scrollbar,
                 so whatever is below the fold is simply never delivered
       collide   absolutely-positioned labels printing over each other
     plus per-slide weighted-median font px, content fill %, in-slide link
     count, and whether the document scrolls horizontally.

   HOW TO RUN
     Not an IIFE that measures on load — it only DEFINES the probe. It is
     async and MUST be awaited:

         await AuditDeck.all()          every slide
         await AuditDeck.slice(0, 9)    slides 1-9
         AuditDeck.spec()               the thresholds it applies

     (also registered as window.__audit.deck)

     It prints a single-line verdict and sets window.__auditExit to 0 or 1 so
     a wrapper can turn the run into a process exit code.

   TO PORT TO ANOTHER DECK
     Edit the CONFIG block below — nothing else in this file names a course, a
     module, a path or a port. You can also override CONFIG without editing
     the file by setting window.__auditConfig = {...} BEFORE loading it.

   TRAPS THIS FILE ALREADY HONOURS (do not "simplify" them away)
     * A slide that transitions opacity/visibility is still computing
       visibility:hidden 150 ms after activation. A probe that skips hidden
       elements then measures NOTHING and reports a clean sweep. So: wait
       CONFIG.settleMs (floored at CONFIG.minSettleMs = 520) and filter on
       `display` ONLY, never on `visibility`.
     * A hidden or collapsed browser pane lays out at 0x0 and every geometry
       number becomes garbage. Refused up front against a MINIMUM WIDTH, not
       merely against zero.
     * Geometry is read from offsetLeft/offsetTop/offsetWidth/offsetHeight
       where possible, because getBoundingClientRect() is post-transform and
       decks scale slides.
     * SVG <text> has no CSS background, so an ancestor walk returns ~1.09:1
       for every node. SVG text is reported by SIZE only. Composite its
       contrast by hand.
     * Contrast by walking ANCESTORS cannot see a background painted by a
       SIBLING. An element overlapping a painted sibling must be composited
       by hand; this probe will report it as passing.
     * Toggling the active class by hand skips the deck engine's own per-slide
       layout hook (pin placement, label nudging). A resize event is
       dispatched after activation because such hooks normally listen for it.
       If your deck's hook is not resize-bound, drive the deck instead —
       see audit_drive.js.
     * `spill` OVER-REPORTS by design: an element the engine has hidden with
       inline visibility:hidden still occupies a box. Each spill entry carries
       its computed `vis` so phantoms are identifiable; set
       CONFIG.countHiddenVisibilitySpills = false to drop them from the count.

   ES5-safe syntax (no arrow functions, no optional chaining, no ??). Requires
   a Promise implementation.
   ========================================================================== */
(function (global) {
  "use strict";

  /* ======================= CONFIG — EDIT THIS BLOCK ======================= */
  var CONFIG = {
    /* --- structural selectors. These are the ones to change per deck. --- */
    slideSel: ".slide",            /* CHANGE: one deck page */
    fragSel: ".frag",              /* CHANGE: progressive-reveal element */
    activeClass: "active",         /* CHANGE: class marking the shown slide */
    fragOnClass: "on",             /* CHANGE: class marking a revealed frag */
    transientClasses: ["leaving", "leaving-back", "prev", "next"],
                                   /* CHANGE: classes stripped before activating
                                      a slide, so no outgoing-slide animation
                                      state is left behind */
    startBtnSel: "#startBtn, [data-audit-start], .deck-start",
                                   /* CHANGE: title-screen button that has to be
                                      pressed before slide 1 exists. Optional —
                                      no match is fine. */
    contentRegionSels: [".slide-body", ".slide-content", ".content"],
                                   /* CHANGE: the inner region that actually
                                      holds slide content, for the fill %.
                                      First match wins; the slide itself is the
                                      fallback. */
    labelSels: [".pin-lbl", ".pin-label", ".hlabel", "[data-label]"],
                                   /* CHANGE: absolutely-positioned callout
                                      labels, pairwise-tested for overlap.
                                      Empty array disables that check. */
    controlSel: "button, a, input, select, textarea, [role=button]",
                                   /* CHANGE: what counts as a touch target */
    markSel: "[data-i]",           /* a line a stepping figure marks .cur (the step it is on) */
    markCurClass: "cur",
    markStepSel: ".kit-tap, .mediabar, [data-act=next], [data-n2d]",
                                   /* a slide with one of these steps; only there is .cur ever set */

    /* --- timing --- */
    settleMs: 560,                 /* > your slide transition duration */
    minSettleMs: 520,              /* hard floor; do not lower */
    startSettleMs: 400,            /* after pressing the start button */
    dispatchResize: true,          /* re-run resize-bound per-slide layout */
    finishAnimations: true,        /* measure the end state: finish each slide's entrance animations first */

    /* --- refuse-to-run guards --- */
    /* A DEGENERACY guard, not a size preference. A hidden or collapsed pane lays out
       at 0x0 and every geometry number below becomes garbage - that is what this
       catches. It is deliberately NOT set to a landscape minimum: 900 wide rejected
       800x1280, a NOVIKONTAS tablet in portrait, which is a viewport the retrofit
       guide tells the operator to measure at. */
    /* a couple of px of overflow is sub-pixel rounding, not lost content */
    scrollTolPx: 8,

    minViewportWidth: 320,
    minViewportHeight: 320,

    /* --- measurement thresholds --- */
    minFontPx: 12.5,
    /* 2.72.7 - drawing words count as small only this far under the floor: audit_drawing.js's own tolerance, so the two
       audits judge a word alike (2.72.5 run: 27 builds failed only on words the kit grew to 12.45-12.49 px, the studio
       called them clean). 0.05 px is not visible */
    svgFloorTolPx: 0.05,
    minControlPx: 44,
    minPhotoShown: 0.5,            /* 2.69.0 strip: at least half of a cropped photograph's height shows */
    minPhotoShownCol: 0.4,         /* ... and in a photo column, 40 % of its width */
    contrastNormal: 4.5,
    contrastLarge: 3.0,
    largePx: 24,                   /* >= this px counts as large text */
    largeBoldPx: 18.66,            /* >= this px AND bold counts as large */
    boldWeight: 700,
    spillTolPx: 1,                 /* px of overhang before it counts */
    countHiddenVisibilitySpills: true,
    fillMax: 100,                  /* fill above this is overflow, even when the
                                      spill probe is silent -- a flex-centred body
                                      pushes residual content UPWARD into the
                                      header band instead of off the bottom */

    /* --- advisory only, never failed on (as in the original) --- */
    projectorMedianPx: 19,
    projectorMedianAtWidth: 1920,

    /* --- reporting --- */
    maxExamples: 4,
    maxTapExamples: 3,
    txtSample: 30,
    svgTxtSample: 22
  };
  /* ===================== END CONFIG — EDIT THIS BLOCK ===================== */

  if (global.__auditConfig) {
    for (var ck in global.__auditConfig) {
      if (Object.prototype.hasOwnProperty.call(global.__auditConfig, ck)) {
        CONFIG[ck] = global.__auditConfig[ck];
      }
    }
  }

  function simpleClass(sel) {
    return /^\.[A-Za-z0-9_-]+$/.test(sel) ? sel.slice(1) : "";
  }
  /* class names that are pure state and would only add noise to a selector
     label in the report */
  var NOISE = [CONFIG.activeClass, CONFIG.fragOnClass, simpleClass(CONFIG.fragSel)]
    .concat(CONFIG.transientClasses);

  function settleMs() { return Math.max(CONFIG.settleMs, CONFIG.minSettleMs); }
  function sleep(ms) {
    return new Promise(function (r) { setTimeout(r, ms); });
  }
  function q(sel) {
    if (!sel) { return null; }
    try { return document.querySelector(sel); } catch (e) { return null; }
  }
  function qa(root, sel) {
    if (!sel) { return []; }
    try { return Array.prototype.slice.call(root.querySelectorAll(sel)); }
    catch (e) { return []; }
  }
  /* the size of the invisible box a control lays round itself with ::before / ::after (a label drawn small, tapped wide) */
  function hitPseudo(e) {
    var w = 0, h = 0;
    ["::before", "::after"].forEach(function (which) {
      var ps = getComputedStyle(e, which);
      if (ps.content === "none" || ps.position !== "absolute" || ps.pointerEvents === "none") { return; }
      w = Math.max(w, parseFloat(ps.width) || 0);
      h = Math.max(h, parseFloat(ps.height) || 0);
    });
    return { w: w, h: h };
  }
  function fireResize() {
    if (!CONFIG.dispatchResize) { return; }
    var ev;
    try { ev = new Event("resize"); }
    catch (e) {
      ev = document.createEvent("Event");
      ev.initEvent("resize", true, true);
    }
    window.dispatchEvent(ev);
  }

  /* ---------------------------- colour maths ---------------------------- */
  function parse(c) {
    var m = /^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)/
      .exec((c || "").trim());
    return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null;
  }
  function lin(v) {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  }
  function lum(c) { return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]); }
  function over(f, b) {
    var a = f[3];
    return [f[0] * a + b[0] * (1 - a),
            f[1] * a + b[1] * (1 - a),
            f[2] * a + b[2] * (1 - a), 1];
  }
  /* NOTE: ancestor walk only. Cannot see a background painted by a SIBLING. */
  function bgOf(el) {
    var n = el;
    while (n && n !== document.documentElement) {
      var c = parse(getComputedStyle(n).backgroundColor);
      if (c && c[3] > 0) {
        return c[3] < 1 ? over(c, bgOf(n.parentElement || document.body)) : c;
      }
      n = n.parentElement;
    }
    return [255, 255, 255, 1];
  }
  function ratio(el) {
    var s = getComputedStyle(el), fg = parse(s.color);
    if (!fg) { return null; }
    var bg = bgOf(el);
    if (fg[3] < 1) { fg = over(fg, bg); }
    var a = lum(fg), b = lum(bg);
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  }
  function weightOf(st) {
    var w = parseInt(st.fontWeight, 10);
    if (!isNaN(w)) { return w; }
    var k = (st.fontWeight || "").toLowerCase();
    return (k === "bold" || k === "bolder") ? 700 : 400;
  }
  function needFor(fs, st) {
    return (fs >= CONFIG.largePx ||
            (fs >= CONFIG.largeBoldPx && weightOf(st) >= CONFIG.boldWeight))
      ? CONFIG.contrastLarge : CONFIG.contrastNormal;
  }

  /* ------------------------------ labelling ------------------------------ */
  function label(el) {
    var s = el.tagName.toLowerCase();
    if (typeof el.className === "string" && el.className.trim()) {
      var c = el.className.trim().split(/\s+/).filter(function (x) {
        return NOISE.indexOf(x) < 0;
      }).slice(0, 2).join(".");
      if (c) { s += "." + c; }
    }
    return s;
  }
  function ownText(el) {
    return Array.prototype.filter.call(el.childNodes, function (n) {
      return n.nodeType === 3 && n.textContent.trim();
    }).map(function (n) { return n.textContent.trim(); }).join(" ");
  }
  function isSvg(el) {
    return !!(el.namespaceURI && el.namespaceURI.indexOf("svg") >= 0);
  }

  /* ------------------------------- geometry -------------------------------
     Every box in this file is expressed in the ROOT'S LAYOUT SPACE — px
     relative to the slide's top-left, unscaled — so offset-derived and
     rect-derived boxes are mutually comparable and can be mixed freely.

     offset* is preferred, because a scaled or translated deck makes every
     getBoundingClientRect number a RENDERED number while the question here is
     whether an element overhangs its slide in LAYOUT terms.

     offsetBox returns null in the two cases where offsets are not merely
     imprecise but WRONG, and the caller then falls back to a normalised rect:

       a) the offsetParent chain escapes the root — fixed positioning, or a
          root that is not itself a positioned element;
       b) THE ELEMENT GENERATES MORE THAN ONE BOX — i.e. a wrapped inline.
          Measured live: a <b> wrapping across two lines reported
          offsetLeft 1627 (the left edge of its FIRST line box) with
          offsetWidth 1463 (the width of the UNION of all its boxes). Adding
          those gives right = 3090 on a 1920-wide slide and invents a 1170 px
          spill. Its true union box is left 273, right 1736 — inside the
          slide. Do not remove this test. */
  function offsetBox(el, root) {
    if (!el || typeof el.offsetWidth !== "number") { return null; }
    if (el.getClientRects && el.getClientRects().length > 1) { return null; }
    var l = 0, t = 0, n = el, guard = 0;
    while (n && n !== root && guard++ < 300) {
      l += n.offsetLeft || 0;
      t += n.offsetTop || 0;
      n = n.offsetParent;
    }
    if (n !== root) { return null; }
    return { left: l, top: t, width: el.offsetWidth, height: el.offsetHeight,
             right: l + el.offsetWidth, bottom: t + el.offsetHeight };
  }
  /* rendered rect, divided back out of any scale the deck applies to the
     slide, so the result is in the same layout space as offsetBox */
  function rectBox(el, root) {
    var a = el.getBoundingClientRect(), b = root.getBoundingClientRect();
    var sx = 1, sy = 1;
    if (root.offsetWidth && b.width) { sx = b.width / root.offsetWidth; }
    if (root.offsetHeight && b.height) { sy = b.height / root.offsetHeight; }
    if (!sx || isNaN(sx)) { sx = 1; }
    if (!sy || isNaN(sy)) { sy = 1; }
    return { left: (a.left - b.left) / sx, top: (a.top - b.top) / sy,
             width: a.width / sx, height: a.height / sy,
             right: (a.right - b.left) / sx, bottom: (a.bottom - b.top) / sy,
             scale: [sx, sy] };
  }
  /* how far the box's real content - its words and elements, never a pseudo-element - runs past its foot, in its own
     (unscaled) px; 0 or less when it all fits */
  function realOverflow(el) {
    var r = el.getBoundingClientRect(), sy = el.offsetHeight ? r.height / el.offsetHeight : 1;
    var range = document.createRange();
    range.selectNodeContents(el);
    var c = range.getBoundingClientRect();
    if (!c.height && !c.width) { return 0; }
    return (c.bottom - (r.top + (el.clientTop + el.clientHeight) * (sy || 1))) / (sy || 1);
  }
  function scaledPictureOnly(el) {
    var bottom = el.getBoundingClientRect().bottom + CONFIG.scrollTolPx, any = false, kids = el.children;
    for (var i = 0; i < kids.length; i++) {
      if (kids[i].getBoundingClientRect().bottom <= bottom) { continue; }
      any = true;
      /* a pins slide's photo-shaped box covering its column (deck.css .pinbox): cropped by the column on purpose */
      if (kids[i].classList && kids[i].classList.contains("pinbox")) { continue; }
      if (!/^(IMG|VIDEO|CANVAS|PICTURE|SVG)$/i.test(kids[i].tagName)) { return false; }
      if (getComputedStyle(kids[i]).transform === "none") { return false; }
    }
    return any;
  }
  /* A BOX CLIPPED INSIDE THE SLIDE DOES NOT SPILL. A photograph larger than its picture column (.pic clips it, the
     pin box of a pins slide) hangs past the slide's edge in layout terms, yet nothing of it is painted there: a box
     between it and the slide clips it, and that box lies inside the slide. "spills div.pinbox" was such a false alarm,
     and it pushed builders to drop the photograph. Words a clip cuts are fit_probe.js's "cut", not a spill. */
  function clippedInside(el, root, ext, tol) {
    for (var p = el.parentElement; p && p !== root; p = p.parentElement) {
      var st = getComputedStyle(p);
      if (/(hidden|clip)/.test(st.overflowX) && /(hidden|clip)/.test(st.overflowY)) {
        var q = boxIn(p, root);
        if (q.left >= -tol && q.right <= ext.w + tol && q.bottom <= ext.h + tol && q.top >= -tol) { return true; }
      }
    }
    return false;
  }
  function boxIn(el, root) {
    var o = offsetBox(el, root);
    if (o) { return o; }
    var r = rectBox(el, root);
    r.viaRect = true;
    return r;
  }
  function rootExtent(root) {
    if (typeof root.offsetWidth === "number" && root.offsetWidth) {
      return { w: root.offsetWidth, h: root.offsetHeight };
    }
    var r = root.getBoundingClientRect();
    return { w: r.width, h: r.height };
  }
  function overlaps(A, B) {
    if (A.right <= B.left || B.right <= A.left) { return false; }
    if (A.bottom <= B.top || B.bottom <= A.top) { return false; }
    return true;
  }

  /* ------------------------------ one slide ------------------------------ */
  /* A SELECTED LINE THAT DOES NOT LOOK SELECTED. A stepping figure sets .cur on the line it is on. Found in the room:
     the blue and amber boxes alternated, .cur was amber, and an amber box out-ranked it - the presenter pressed Next
     and the amber line did not change at all, while a blue one turning amber read as "now it is selected"
     (IGF M05, 2026-10-19). For every line on a stepping slide: its look with .cur must differ from its own look at
     rest AND from every other line's look at rest. Transitions are switched off while reading, so the computed
     value is the end state, not a frame of the fade. */
  function markLook(st) {
    return [st.backgroundColor, st.borderLeftColor, st.boxShadow, st.outlineStyle + " " + st.outlineColor].join(" | ");
  }
  function markCheck(s) {
    var bad = [];
    if (!qa(s, CONFIG.markStepSel).length) { return bad; }
    var lines = qa(s, CONFIG.markSel).filter(function (el) {
      return !isSvg(el) && getComputedStyle(el).display !== "none";
    });
    if (!lines.length) { return bad; }
    var cls = CONFIG.markCurClass, kept = lines.map(function (el) {
      var had = el.classList.contains(cls), tr = el.style.transition;
      el.style.transition = "none";
      el.classList.remove(cls);
      return { el: el, had: had, tr: tr };
    });
    var rest = kept.map(function (k) { return markLook(getComputedStyle(k.el)); });
    kept.forEach(function (k, i) {
      k.el.classList.add(cls);
      var on = markLook(getComputedStyle(k.el));
      k.el.classList.remove(cls);
      var same = on === rest[i] ? "itself" : null;
      for (var j = 0; !same && j < rest.length; j++) {
        if (j !== i && on === rest[j]) { same = label(kept[j].el) + " at rest"; }
      }
      if (same) { bad.push({ sel: label(k.el), looksLike: same, txt: (k.el.textContent || "").trim().slice(0, CONFIG.txtSample) }); }
    });
    /* A LINE THAT LOOKS SELECTED WITH NOTHING SELECTED. The procedure template carded its first step and filled its
       number whatever step the figure was on, so the highlight never moved (IT M01 s08). With no line .cur and none
       .lit, three or more lines of one kind side by side must look alike - the one that differs is marked by its place */
    var lit = kept.map(function (k) { var h = k.el.classList.contains("lit"); k.el.classList.remove("lit"); return h; });
    var groups = [];
    kept.forEach(function (k) {
      var kind = k.el.tagName + "." + k.el.className, g = null;
      for (var x = 0; x < groups.length && !g; x++) { if (groups[x].p === k.el.parentNode && groups[x].kind === kind) { g = groups[x]; } }
      if (!g) { g = { p: k.el.parentNode, kind: kind, els: [] }; groups.push(g); }
      g.els.push(k.el);
    });
    groups.forEach(function (g) {
      /* a line with no number badge among numbered lines is a note under the steps, not a step to compare */
      if (g.els.some(function (el) { return el.querySelector(".n"); })) {
        g.els = g.els.filter(function (el) { return el.querySelector(".n"); });
      }
      if (g.els.length < 3) { return; }
      var looks = g.els.map(function (el) {
        var n = el.querySelector(".n");
        return markLook(getComputedStyle(el)) + (n ? " | " + getComputedStyle(n).backgroundColor : "");
      });
      g.els.forEach(function (el, i) {
        var others = looks.filter(function (l, j) { return j !== i; });
        if (looks[i] !== others[0] && others.every(function (l) { return l === others[0]; })) {
          bad.push({ sel: label(el), looksLike: "selected at rest", txt: (el.textContent || "").trim().slice(0, CONFIG.txtSample) });
        }
      });
    });
    kept.forEach(function (k, i) { if (lit[i]) { k.el.classList.add("lit"); } });
    kept.forEach(function (k) {
      if (k.had) { k.el.classList.add(cls); }
    });
    /* read the restored look while transitions are still off, so giving them back starts no fade: the last line's
       .cur look was never re-read, and its background faded back over .2 s while its colour snapped - the contrast
       check below then measured a conclusion's dark text on the dark wash, 1.11:1 (M01 benchmark run 4, s07) */
    kept.forEach(function (k) { getComputedStyle(k.el).backgroundColor; });
    kept.forEach(function (k) { k.el.style.transition = k.tr; });
    return bad;
  }

  /* a word that the browser broke inside itself ("Readi" / "ng"): a Range over each word whose client rects sit on more
     than one line. A hyphenated compound, a path, an address or a number with a separator may break at its own mark, so
     a word holding one of - / . : @ _ is left alone (SCMA 3.1.1 tables: "Sourc/e", "Verdic/t") */
  function splitWords(s) {
    var bad = [], doc = s.ownerDocument, walker = doc.createTreeWalker(s, 4, null);
    var node;
    while ((node = walker.nextNode())) {
      var p = node.parentNode;
      if (!p || isSvg(p) || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(p.tagName)) { continue; }
      if (!node.textContent.trim() || getComputedStyle(p).display === "none") { continue; }
      var re = /[^\s­]+/g, m;
      while ((m = re.exec(node.textContent))) {
        var w = m[0];
        if (w.length < 4 || /[-‐-―\/.:@_]/.test(w)) { continue; }
        var rg = doc.createRange();
        rg.setStart(node, m.index);
        rg.setEnd(node, m.index + w.length);
        var rs = rg.getClientRects(), lo = Infinity, hi = -Infinity, h = 0;
        for (var i = 0; i < rs.length; i++) {
          if (!rs[i].width) { continue; }
          lo = Math.min(lo, rs[i].top); hi = Math.max(hi, rs[i].top); h = Math.max(h, rs[i].height);
        }
        if (h && hi - lo > h * 0.5) { bad.push({ sel: label(p), txt: w }); }
      }
    }
    return bad;
  }

  function auditSlide(s, n) {
    var ext = rootExtent(s);
    var out = { slide: n, id: s.id || "", low: [], small: [], spill: [], tap: [], strip: [],
                svgSmall: [], collide: [], scroll: [], mark: [], split: [] };
    out.mark = markCheck(s);
    out.split = splitWords(s);
    /* 2.73.0 - a picture slot's real size (a Phase A placeholder carries data-slot): the needs file says it in px */
    out.slots = [];
    qa(s, "[data-slot]").forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (r.width && r.height) {
        out.slots.push({ slot: el.getAttribute("data-slot"), w: Math.round(r.width), h: Math.round(r.height) });
      }
    });
    var sizes = [], chars = 0;

    qa(s, "*").forEach(function (el) {
      if (isSvg(el)) { return; }
      var st = getComputedStyle(el);
      if (st.display === "none") { return; }   /* NOT visibility — see the header */

      var t = ownText(el);
      if (t) {
        var fs = parseFloat(st.fontSize), r = ratio(el);
        sizes.push([fs, t.length]);
        chars += t.length;
        var need = needFor(fs, st);
        if (fs < CONFIG.minFontPx) {
          out.small.push({ sel: label(el), px: +fs.toFixed(1),
                           txt: t.slice(0, CONFIG.txtSample) });
        }
        if (r && r < need) {
          out.low.push({ sel: label(el), ratio: +r.toFixed(2), need: need,
                         px: +fs.toFixed(1), txt: t.slice(0, CONFIG.txtSample) });
        }
      }

      var b = boxIn(el, s), tol = CONFIG.spillTolPx;
      if (b.width && (b.right > ext.w + tol || b.bottom > ext.h + tol ||
                      b.left < -tol) && !clippedInside(el, s, ext, tol)) {
        if (CONFIG.countHiddenVisibilitySpills || st.visibility !== "hidden") {
          out.spill.push({ sel: label(el),
                           byPx: Math.round(Math.max(b.right - ext.w,
                                                     b.bottom - ext.h)),
                           vis: st.visibility,
                           viaRect: !!b.viaRect });
        }
      }
    });

    qa(s, CONFIG.controlSel).forEach(function (e) {
      var w = e.offsetWidth, h = e.offsetHeight;
      if (typeof w !== "number" || (!w && !h)) {
        var rr = e.getBoundingClientRect(); w = rr.width; h = rr.height;
      }
      var hit = hitPseudo(e);                              /* an invisible hit box of its own counts: a tap on it is a tap on the control */
      if (w > 0 && (Math.max(w, hit.w) < CONFIG.minControlPx || Math.max(h, hit.h) < CONFIG.minControlPx)) {
        out.tap.push({ sel: label(e), w: Math.round(Math.max(w, hit.w)), h: Math.round(Math.max(h, hit.h)) });
      }
    });

    qa(s, "img").forEach(function (im) {
      var st = getComputedStyle(im);
      if (st.display === "none" || st.objectFit !== "cover" || !im.naturalWidth || !im.naturalHeight) { return; }
      var bw = im.clientWidth, bh = im.clientHeight;
      if (bw < 160 || bh < 80) { return; }                 /* a card's or a thumbnail's picture: its crop is its design */
      var ia = im.naturalWidth / im.naturalHeight, ba = bw / bh, shows = Math.min(ia / ba, ba / ia);
      /* a band loses the photo's height (the sky and the sea are left - the ship cut through); a column its width - the
         layout of a photo column, judged more leniently */
      if (shows < (ba > ia ? CONFIG.minPhotoShown : CONFIG.minPhotoShownCol)) {
        out.strip.push({ sel: label(im) + " " + (im.getAttribute("src") || "").split("/").pop(), pct: Math.round(100 * shows),
                         side: ba > ia ? "height" : "width", box: Math.round(bw) + "x" + Math.round(bh) });
      }
    });

    /* SVG text: SIZE only. Effective px = declared font-size x
       (rendered width / viewBox width). Never the declared value on its own.
       getBoundingClientRect is used deliberately here: SVG elements expose no
       offsetWidth, and the RENDERED width is exactly what this formula wants. */
    qa(s, "svg").forEach(function (sv) {
      var vb = (sv.getAttribute("viewBox") || "").split(/[\s,]+/).map(Number);
      var w = sv.getBoundingClientRect().width;
      if (!vb[2] || !w) { return; }
      var sc = w / vb[2];
      /* 2.63.3 - a kit figure on a slide keeps its --kit-floor (16 px, kit.css); every other svg CONFIG.minFontPx */
      var floor = Math.max(CONFIG.minFontPx, parseFloat(getComputedStyle(sv).getPropertyValue("--kit-floor")) || 0);
      qa(sv, "text").forEach(function (t) {
        var f = parseFloat(getComputedStyle(t).fontSize);
        if (!f || isNaN(f)) { f = parseFloat(t.getAttribute("font-size")) || 0; }
        var eff = f * sc;
        if (eff && eff < floor - CONFIG.svgFloorTolPx) {
          out.svgSmall.push({ declaredPx: +f.toFixed(2), scale: +sc.toFixed(3),
                              effPx: +eff.toFixed(1),
                              txt: (t.textContent || "").trim()
                                     .slice(0, CONFIG.svgTxtSample) });
        }
      });
    });

    /* absolutely-positioned labels printing over each other. boxIn() puts
       offset- and rect-derived boxes in one layout space, so they mix. */
    var lbls = [];
    CONFIG.labelSels.forEach(function (sel) {
      qa(s, sel).forEach(function (l) {
        if (getComputedStyle(l).display === "none") { return; }
        if (lbls.indexOf(l) < 0) { lbls.push(l); }
      });
    });
    var boxes = lbls.map(function (l) { return boxIn(l, s); });
    for (var i = 0; i < lbls.length; i++) {
      for (var j = i + 1; j < lbls.length; j++) {
        var A = boxes[i], B = boxes[j];
        if (!A || !B || !A.width || !B.width) { continue; }
        if (!overlaps(A, B)) { continue; }
        out.collide.push({ a: label(lbls[i]), b: label(lbls[j]) });
      }
    }

    /* median font size, weighted by how much text sits at each size */
    sizes.sort(function (a, b) { return a[0] - b[0]; });
    var half = chars / 2, run = 0, med = null;
    for (var k = 0; k < sizes.length; k++) {
      run += sizes[k][1];
      if (med === null && run >= half) { med = sizes[k][0]; }
    }
    out.medianPx = med === null ? null : +med.toFixed(1);
    out.chars = chars;

    /* fill of whichever region actually holds the content */
    var body = null;
    for (var ri = 0; ri < CONFIG.contentRegionSels.length && !body; ri++) {
      var cand = qa(s, CONFIG.contentRegionSels[ri]);
      if (cand.length) { body = cand[0]; }
    }
    if (!body) { body = s; }
    var kids = Array.prototype.slice.call(body.children);
    var bext = rootExtent(body);
    var bot = 0;
    kids.forEach(function (k2) {
      var kb = boxIn(k2, body);
      if (kb && kb.bottom > bot) { bot = kb.bottom; }
    });
    out.fillPct = bext.h ? Math.round(100 * bot / bext.h) : null;

    /* A SCROLLING slide. The deck is Start, Next, Next - there is no scrollbar in an
       instructor's hand and no gesture for one in the run script, so whatever is below
       the fold is not delivered. It is also always the BOTTOM of the screen, which is
       where the takeaway, the source line and "pabeigts, kad" live.

       Found the hard way: a figure built without its --fig-max overflowed its screen by
       130px, putting its controls and its teaching note out of reach, and this file
       reported 0 low, 0 small, 0 spill, 0 tap, 0 collide. `spill` catches an element
       painted outside its box; this catches the box being taller than the screen. */
    [body].concat(kids).forEach(function (el) {
      if (!el) { return; }
      var over = el.scrollHeight - el.clientHeight;
      if (over > CONFIG.scrollTolPx) {
        /* A DESCENDANT that declares itself a scroll box - the .scroll wrapper a wide
           reference table sits in - is a design decision and is left alone. The slide
           BODY is not: the shell gives it overflow:auto so a stray pixel cannot break
           the layout, which means the body silently absorbs overflow instead of showing
           it. Exempting it on the same rule would make this check unable to fire at all,
           which is how it was very nearly shipped. */
        if (el !== body) {
          var st = getComputedStyle(el);
          if (/(auto|scroll)/.test(st.overflowY + st.overflow)) { return; }
          /* 2.62.0 - what runs past a box that shows its overflow is judged by its real content, its words and
             elements: a pseudo-element has none - the official logo's clear space hanging 35-40 px below the
             template's top line (IGF M04 s01, s08) is no part of the slide anyone needs to reach */
          if (st.overflowY === "visible" && realOverflow(el) <= CONFIG.scrollTolPx) { return; }
          /* 2.137.3 - a clipped box whose only overflow is a picture scaled by a transform (the photo-explain
             slow zoom, scale 1.0 to 1.07, IT course M03 s01: "scrolls div.photo-wrap by 19 px") hides nothing
             anyone needs to reach - the clip is the design */
          if (/(hidden|clip)/.test(st.overflowY) && scaledPictureOnly(el)) { return; }
        }
        out.scroll.push({ el: el.tagName.toLowerCase() +
                              (el.className && el.className.baseVal === undefined &&
                               el.className ? "." + String(el.className).split(" ")[0] : ""),
                          overflowPx: over,
                          clientPx: el.clientHeight });
      }
    });
    return out;
  }

  /* ------------------------------- the sweep ------------------------------ */
  var KINDS = ["low", "small", "spill", "tap", "strip", "svgSmall", "collide", "scroll", "mark", "split"];

  function spec() {
    return {
      minFontPx: CONFIG.minFontPx,
      minControlPx: CONFIG.minControlPx,
      contrast: CONFIG.contrastNormal + ":1 normal, " + CONFIG.contrastLarge +
                ":1 at >=" + CONFIG.largePx + "px or >=" + CONFIG.largeBoldPx +
                "px weight " + CONFIG.boldWeight,
      spillTolPx: CONFIG.spillTolPx,
      projectorMedianAdvisory: "median >=" + CONFIG.projectorMedianPx +
                               "px at " + CONFIG.projectorMedianAtWidth +
                               " wide (reported, never failed on)",
      settleMs: settleMs(),
      minViewport: [CONFIG.minViewportWidth, CONFIG.minViewportHeight]
    };
  }

  function guardViewport() {
    var w = window.innerWidth || 0, h = window.innerHeight || 0;
    if (w >= CONFIG.minViewportWidth && h >= CONFIG.minViewportHeight) {
      return null;
    }
    var msg = "!!! AUDIT ABORTED — VIEWPORT TOO SMALL: " + w + "x" + h +
      " (minimum " + CONFIG.minViewportWidth + "x" + CONFIG.minViewportHeight +
      "). A hidden, collapsed or unfocused browser pane lays out at 0x0 and " +
      "EVERY geometry number becomes garbage. Front the tab / widen the pane, " +
      "then re-run. This is a degeneracy guard, not a size preference - " +
      "a real portrait tablet passes it.";
    if (global.console) { console.error(msg); }
    return { ABORTED: msg, viewport: [w, h] };
  }

  function pressStart() {
    var sb = q(CONFIG.startBtnSel);
    if (sb && getComputedStyle(sb).display !== "none") {
      sb.click();
      return sleep(CONFIG.startSettleMs);
    }
    return Promise.resolve();
  }

  function activate(slides, i) {
    slides.forEach(function (x, j) {
      CONFIG.transientClasses.forEach(function (c) { x.classList.remove(c); });
      /* classList.toggle's second argument is ES5-era and widely present */
      if (j === i) { x.classList.add(CONFIG.activeClass); }
      else { x.classList.remove(CONFIG.activeClass); }
    });
  }
  /* Measure the FINAL state, not a frame of the entrance. A slide's rise-in / fade-in animation moves its content
     (a recap rising 23 px reads as "23 px scroll"); in a pane where animations do not advance (hidden, preview) the
     frame stays at the start, so the audit would report a defect that is gone a second later in the room. Finish
     every finite animation and transition under the slide (CSS and Web Animations) before measuring; an endless one
     (a spinner, a pulse) cannot finish and is left running. (IGF M04, 2026-10-16.) */
  function finishAnimations(slide) {
    if (!CONFIG.finishAnimations || !slide || typeof slide.getAnimations !== "function") { return 0; }
    var n = 0;
    slide.getAnimations({ subtree: true }).forEach(function (a) {
      try { a.finish(); n++; } catch (e) { /* an infinite animation has no end */ }
    });
    return n;
  }
  function revealFrags(slide) {
    qa(slide, CONFIG.fragSel).forEach(function (f) {
      f.classList.add(CONFIG.fragOnClass);
    });
  }

  function report(rows, slides, from, to) {
    var totals = { low: 0, small: 0, spill: 0, tap: 0, strip: 0, svgSmall: 0, collide: 0,
                   scroll: 0, mark: 0, split: 0 };
    rows.forEach(function (r) {
      KINDS.forEach(function (k) { totals[k] += r[k].length; });
    });
    var failing = rows.filter(function (r) {
      for (var i = 0; i < KINDS.length; i++) {
        if (r[KINDS[i]].length) { return true; }
      }
      return false;
    });
    var n = 0;
    KINDS.forEach(function (k) { n += totals[k]; });

    /* Three structural defects that this probe REPORTED but did not COUNT, so a
       deck whose only fault was one of them printed VERDICT: PASS. Verified: a
       single injected <a href> inside a slide left the verdict at PASS.

       Note what the defect WAS and WAS NOT: the printed numbers were already
       true. querySelectorAll(".slide a[href]").length is a correct count, so a
       reported 0 was genuine evidence -- it just could not make the verdict
       fail. A weak verdict, not wrong data. The fix is to enforce the field, not
       to distrust it.

       Under-fill is deliberately still NOT counted -- openers, summaries and the
       check screen are legitimately sparer, and only a human can say which. */
    var overfill = [];
    rows.forEach(function (r) {
      if (r.fillPct !== null && r.fillPct > CONFIG.fillMax) {
        overfill.push({ slide: r.slide, fillPct: r.fillPct });
      }
    });
    var linksInside = qa(document, CONFIG.slideSel + " a[href]").length;
    var hScroll = document.documentElement.scrollWidth >
                  document.documentElement.clientWidth;
    totals.overfill = overfill.length;
    totals.linkInSlide = linksInside;
    totals.docHScroll = hScroll ? 1 : 0;
    n += overfill.length + linksInside + (hScroll ? 1 : 0);

    var out = {
      page: CONFIG.deckLabel || window.location.href,
      viewport: [window.innerWidth, window.innerHeight],
      slidesChecked: (from + 1) + ".." + to,
      slidesTotal: slides.length,
      totals: totals,
      failures: n,
      medians: rows.map(function (r) { return r.medianPx; }),
      slots: [].concat.apply([], rows.map(function (r) { return r.slots || []; })),
      fills: rows.map(function (r) { return r.fillPct; }),
      overfilledSlides: overfill,
      linksInsideSlides: qa(document, CONFIG.slideSel + " a[href]").length,
      docHScroll: document.documentElement.scrollWidth >
                  document.documentElement.clientWidth,
      failingSlides: failing.map(function (r) {
        return { slide: r.slide, id: r.id,
                 low: r.low.slice(0, CONFIG.maxExamples),
                 small: r.small.slice(0, CONFIG.maxExamples),
                 spill: r.spill.slice(0, CONFIG.maxExamples),
                 tap: r.tap.slice(0, CONFIG.maxTapExamples),
                 strip: r.strip.slice(0, CONFIG.maxExamples),
                 svgSmall: r.svgSmall.slice(0, CONFIG.maxExamples),
                 scroll: r.scroll.slice(0, CONFIG.maxExamples),
                 collide: r.collide.slice(0, CONFIG.maxExamples),
                 mark: r.mark.slice(0, CONFIG.maxExamples),
                 split: r.split.slice(0, CONFIG.maxExamples) };
      })
    };
    return out;
  }

  function verdict(res) {
    var fail, n;
    if (res && res.ABORTED) { fail = true; n = 1; }
    else { n = res.failures; fail = n > 0; }
    global.__auditExit = fail ? 1 : 0;
    var line = fail ? ("VERDICT: FAIL n=" + n) : "VERDICT: PASS";
    if (global.console) { console.log(line); }
    res.verdict = line;
    return res;
  }

  /* only = [slide index from 0, ...]: measure just those slides, the whole deck loaded and its deck-wide checks as ever
     (run_audits.py 2.57.0 - the slides changed since their last clean audit) */
  function slice(from, to, only) {
    from = from || 0;
    var abort = guardViewport();
    if (abort) { return Promise.resolve(verdict(abort)); }

    return pressStart().then(function () {
      var slides = qa(document, CONFIG.slideSel);
      if (!slides.length) {
        var m = "!!! AUDIT ABORTED — no elements match CONFIG.slideSel (" +
                CONFIG.slideSel + "). Set it to this deck's slide selector.";
        if (global.console) { console.error(m); }
        return verdict({ ABORTED: m, viewport: [window.innerWidth, window.innerHeight] });
      }
      var hi = Math.min(to === undefined ? slides.length : to, slides.length);
      var rows = [];

      function step(i) {
        if (i >= hi) { return Promise.resolve(); }
        if (only && only.indexOf(i) < 0) { return step(i + 1); }
        activate(slides, i);
        revealFrags(slides[i]);
        fireResize();   /* re-run resize-bound per-slide layout hooks */
        return sleep(settleMs()).then(function () {
          finishAnimations(slides[i]);
          rows.push(auditSlide(slides[i], i + 1));
          return step(i + 1);
        });
      }
      return step(from).then(function () {
        var res = report(rows, slides, from, hi);
        if (global.console) {
          console.log("audit_deck " + res.page + "  viewport " +
                      res.viewport[0] + "x" + res.viewport[1] +
                      "  slides " + res.slidesChecked + "/" + res.slidesTotal);
          console.log(JSON.stringify(res.totals));
        }
        return verdict(res);
      });
    });
  }

  function all(only) { return slice(0, undefined, only); }

  var api = { all: all, slice: slice, spec: spec, auditSlide: auditSlide,
              CONFIG: CONFIG, settleMs: settleMs, sleep: sleep,
              guardViewport: guardViewport, pressStart: pressStart,
              activate: activate, revealFrags: revealFrags, finishAnimations: finishAnimations,
              fireResize: fireResize, label: label, boxIn: boxIn,
              KINDS: KINDS, verdict: verdict };

  global.__audit = global.__audit || {};
  global.__audit.deck = api;
  global.AuditDeck = api;   /* convenience alias for pasting into a console */
})(typeof window !== "undefined" ? window : this);
