/* ==========================================================================
   audit_compose.js — is this screen COMPOSED, or does it just fit?

   WHY IT EXISTS
   audit_deck.js reports a `fill` percentage. That number is computed from the
   bounding box of the slide body's children, so a large empty container
   scores a high fill while the only thing a learner can read sits in its
   top-left corner. A module can pass every existing check — no spill, no
   collision, contrast fine, tap sizes fine, fill 90 % — and still look like a
   web page rather than a designed presentation screen.

   This probe measures MEANINGFUL CONTENT instead.

     MEANINGFUL   headings, body copy, list items, table cells, svg, img,
                  canvas, video, buttons, links, form controls, figcaption —
                  anything a learner reads, looks at or presses.
     NOT          the div, section, panel or card that holds them. A card with
                  a border and a shadow is furniture; the sentence inside it
                  is the content. Furniture inherits its right to the space
                  from what it contains.

   WHAT IT REPORTS, per screen

     ink          the union area of meaningful content, as a % of the stage
     centroid     where the weight of the content actually sits, 0..1 in x
                  and y. 0.5/0.5 is centred.
     deadHalf     a half of the screen (left/right/top/bottom) with under 8 %
                  of the ink in it. This is the corner-cluster detector.
     focal        the largest single meaningful element, as a % of the stage.
                  A teaching visual that is the point of the screen and covers
                  11 % of it is undersized.
     verdict      COMPOSED · REVIEW · WEAK

   WHAT IT IS NOT
   Not a percentage law. A deliberately sparse screen — one statement, one
   question, one activity code — is a strong composition and will score low
   ink on purpose. Declare it and the probe respects it:

       <section class="slide" data-compose="sparse">

   A sparse screen is still checked for the thing that is always wrong:
   content pushed into a corner. Sparse means FEW elements, deliberately
   placed. It never means "a small cluster top-left".

   Choosing a named composition counts as declaring intent. `opener`,
   `activity`, `checkbody`, `stage`, `sum` and `two-col` on the slide body are
   deliberate choices from a vocabulary, so the ink floor is not applied to
   them. `data-compose="sparse"` is the escape hatch for a default-flow screen
   that is thin on purpose. Everything else is measured.

   HOW TO RUN
     serve over http, then in the page:
       await AuditCompose.all()        every screen (.run() is the same call)
                                       sets window.__auditExit: 1 on a WEAK screen
                                       or an abort, 0 otherwise (REVIEW is not a fail)
       AuditCompose.one()              the screen you are looking at

   Requires the deck's own Next button (#btnNext) and start button, same as
   audit_drive.js. ES5-safe: no arrow functions, no optional chaining.
   ========================================================================== */
var AuditCompose = (function (w, d) {
  "use strict";

  var CONFIG = {
    slideSel: ".slide",
    activeClass: "active",
    startBtnSel: "#startBtn, [data-audit-start], .deck-start",
    nextBtnSel: "#btnNext, [data-audit-next], .deck-next",
    settleMs: 420,

    /* an element is MEANINGFUL if it matches this and has painted content */
    /* 2.125.1: b, strong, em, span - the upgraded templates put their words in these inside a div (a key-number
       card's b / span, a worked example's li > div > b): only the h2 was counted, so a slide full of words read as 6 %
       of ink and failed WEAK (Project Management M01 s01b, M02 s05, M03 s08). ownsInk() still asks for the element's
       OWN text, and the grid union never counts an area twice */
    inkSel: "h1,h2,h3,h4,h5,h6,p,li,td,th,figcaption,blockquote,code,pre,b,strong,em,span," +
            "svg,img,canvas,video,button,a[href],input,select,textarea,label," +
            "[data-ink]",
    /* ...unless it is chrome, or the author excluded it */
    skipSel: "#chrome,#overview,#cue,#progress,#blockTag,#landing," +
             ".slide-kind,.credit,[data-ink='no'],[aria-hidden='true']",

    minPaintedPx: 6,        /* below this in either axis it is a hairline */
    deadHalfShare: 0.08,    /* under this share of ink, a half is dead */
    inkFloor: 0.14,         /* under this, a non-sparse screen is thin */
    focalFloor: 0.22,       /* a screen whose point is one visual wants this */
    centroidDrift: 0.20,    /* how far off centre the weight may sit */

    /* an empty band beside a picture: a photograph drawn whole ("contain") in a box wider than it leaves the rest of
       the box empty. WEAK when one side's band is at least bandShare of the slide body's width and bandMinPx and twice
       the other side's (pushed to one side), or a box across acrossShare of the body draws its photograph under
       acrossDrawn of the box's width */
    bandShare: 0.25,
    bandMinPx: 160,
    acrossShare: 0.80,
    acrossDrawn: 0.60,
    /* the photograph that is a slide's ground (not a framed one beside the words) leaves no band over this */
    groundSel: ".slide.photo:not(.split):not([data-variant='split']) > .photo-wrap > img",
    groundBandPx: 4,
    /* a teaching slide's content leaves no more than this share of its body empty (the box round all of it) */
    emptyBody: 0.40,
    /* a side layout (deck.css .side: a picture column beside the words): the words column's own content - title, words,
       a figure inside it - covers at least this share of the column's height. The photo half fills nothing of the
       words half */
    wordsColumn: 0.55,
    wordsColumnSection: 0.10,
    wordsColumnShort: 0.40,
    wordsShortLine: 6,
    wordsColumnFew: 0.45,
    wordsFewLines: 4
  };

  function each(a, f) { Array.prototype.forEach.call(a, f); }
  function round(n) { return Math.round(n * 1000) / 1000; }

  function visible(el) {
    var s = w.getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden") { return false; }
    if (parseFloat(s.opacity) < 0.06) { return false; }
    return true;
  }

  /* Does this element carry ink of its OWN, rather than only through
     descendants? A <p> wrapping a <svg> is not itself ink. */
  function ownsInk(el) {
    var tag = el.tagName.toLowerCase();
    if (tag === "svg" || tag === "img" || tag === "canvas" || tag === "video") { return true; }
    if (el.hasAttribute && el.hasAttribute("data-ink")) { return el.getAttribute("data-ink") !== "no"; }
    /* a text-bearing element: does it have a non-empty direct text node? */
    var n = el.childNodes, i;
    for (i = 0; i < n.length; i++) {
      if (n[i].nodeType === 3 && n[i].nodeValue && n[i].nodeValue.trim().length) { return true; }
    }
    return false;
  }

  function inkRects(slide) {
    var out = [];
    each(slide.querySelectorAll(CONFIG.inkSel), function (el) {
      if (el.closest && el.closest(CONFIG.skipSel)) { return; }
      if (!visible(el)) { return; }
      if (!ownsInk(el)) { return; }
      var r = el.getBoundingClientRect();
      if (r.width < CONFIG.minPaintedPx || r.height < CONFIG.minPaintedPx) { return; }
      out.push({ el: el, x: r.left, y: r.top, w: r.width, h: r.height,
                 tag: el.tagName.toLowerCase(), cls: (el.className && el.className.baseVal !== undefined
                        ? el.className.baseVal : el.className) || "" });
    });
    return out;
  }

  /* Union area by scan-grid. Exact polygon union is overkill here; a 64 x 40
     cell grid over the stage resolves to ~20 x 20 px, well under anything that
     matters, and it cannot double-count overlapping rects the way a naive sum
     of areas does. */
  function measure(slide) {
    var sr = slide.getBoundingClientRect();
    var COLS = 64, ROWS = 40;
    var cw = sr.width / COLS, ch = sr.height / ROWS;
    var grid = [], i;
    for (i = 0; i < COLS * ROWS; i++) { grid.push(0); }

    var rects = inkRects(slide);
    var biggest = null;
    each(rects, function (r) {
      var a = r.w * r.h;
      if (!biggest || a > biggest.w * biggest.h) { biggest = r; }
      var c0 = Math.max(0, Math.floor((r.x - sr.left) / cw));
      var c1 = Math.min(COLS - 1, Math.floor((r.x + r.w - sr.left) / cw));
      var r0 = Math.max(0, Math.floor((r.y - sr.top) / ch));
      var r1 = Math.min(ROWS - 1, Math.floor((r.y + r.h - sr.top) / ch));
      var cc, rr;
      for (rr = r0; rr <= r1; rr++) {
        for (cc = c0; cc <= c1; cc++) { grid[rr * COLS + cc] = 1; }
      }
    });

    var lit = 0, sx = 0, sy = 0;
    var left = 0, right = 0, top = 0, bottom = 0;
    var rr2, cc2;
    for (rr2 = 0; rr2 < ROWS; rr2++) {
      for (cc2 = 0; cc2 < COLS; cc2++) {
        if (!grid[rr2 * COLS + cc2]) { continue; }
        lit++;
        sx += (cc2 + 0.5) / COLS;
        sy += (rr2 + 0.5) / ROWS;
        if (cc2 < COLS / 2) { left++; } else { right++; }
        if (rr2 < ROWS / 2) { top++; } else { bottom++; }
      }
    }

    return {
      rects: rects.length,
      ink: lit / (COLS * ROWS),
      cx: lit ? sx / lit : 0.5,
      cy: lit ? sy / lit : 0.5,
      halves: { left: lit ? left / lit : 0, right: lit ? right / lit : 0,
                top: lit ? top / lit : 0, bottom: lit ? bottom / lit : 0 },
      focal: biggest ? (biggest.w * biggest.h) / (sr.width * sr.height) : 0,
      focalW: biggest ? biggest.w / sr.width : 0,
      focalOf: biggest ? (biggest.tag + (biggest.cls ? "." + String(biggest.cls).split(" ")[0] : "")) : null,
      stage: [Math.round(sr.width), Math.round(sr.height)]
    };
  }

  /* A screen that uses a NAMED composition from the vocabulary has already
     declared its intent - the author chose `opener` or `activity` from a list,
     which is a decision, not an accident. Those compositions are centred by
     construction and are meant to be spare: an activity announcement that
     tiled the screen with text would be the defect.

     The ink floor therefore applies to DEFAULT-FLOW screens, where nothing was
     chosen and content simply landed where it fell. Those are the ones that
     produce a cluster in a corner of a large empty box.

     Corner-cluster and centroid checks apply to every screen regardless. A
     declared composition still has to be composed. */
  var DECLARED = ["opener", "activity", "checkbody", "stage", "sum", "two-col"];

  /* a words-only variant the builder chose, with its reason written for the reviewer */
  function textOnlyChosen(slide) {
    return !!(slide.getAttribute("data-template") && slide.getAttribute("data-variant") === "text-only" &&
              String(slide.getAttribute("data-text-only-why") || "").trim());
  }

  function judge(slide, m) {
    var body = slide.querySelector(".slide-body");
    var bodyCls = body ? " " + ((body.className && body.className.baseVal !== undefined
                    ? body.className.baseVal : body.className) || "") + " " : " ";
    var declared = null, di;
    for (di = 0; di < DECLARED.length; di++) {
      if (bodyCls.indexOf(" " + DECLARED[di] + " ") >= 0) { declared = DECLARED[di]; break; }
    }
    /* a template's text-only variant is no decision by itself (gate 9: a slide about a thing shows it - SCMA's case slides
       all fell back to it and passed as deliberate). It counts as chosen only with the builder's written reason, the build
       sheet's text_only_why, carried on the slide as data-text-only-why; without one it is judged as a screen whose
       picture is missing. Its weight and halves are checked either way */
    if (!declared && textOnlyChosen(slide)) { declared = "text-only"; }
    var sparse = declared !== null ||
                 (slide.getAttribute("data-compose") || "").indexOf("sparse") >= 0;
    var kind = slide.getAttribute("data-kind") || "";
    var findings = [];

    /* the corner cluster. Checked on EVERY screen, sparse included: a
       deliberately sparse screen is still centred or deliberately offset, it
       is never a huddle in one corner. */
    var dead = [];
    ["left", "right", "top", "bottom"].forEach(function (k) {
      if (m.rects > 0 && m.halves[k] < CONFIG.deadHalfShare) { dead.push(k); }
    });
    if (dead.length) {
      findings.push("the " + dead.join(" and ") + " half of this screen holds under " +
        Math.round(CONFIG.deadHalfShare * 100) + "% of the content - it is a cluster, not a composition");
    }

    if (Math.abs(m.cx - 0.5) > CONFIG.centroidDrift && dead.length === 0) {
      findings.push("content weight sits at x=" + round(m.cx) +
        " - noticeably off centre without a composition that asks for it");
    }
    /* Vertical drift was missing from the first version of this probe, and it
       is the one the eye notices first: a screen whose content stops at 60%
       has an empty band along the bottom, which reads as unfinished even when
       every element is correct. Checked on declared compositions too - an
       `opener` is centred by construction, so if its weight has drifted the
       composition is not doing what it claims. */
    if (Math.abs(m.cy - 0.5) > CONFIG.centroidDrift && dead.length === 0) {
      findings.push("content weight sits at y=" + round(m.cy) +
        (m.cy < 0.5 ? " - the lower part of the screen is empty"
                    : " - the upper part of the screen is empty"));
    }

    if (!sparse) {
      if (m.ink < CONFIG.inkFloor) {
        findings.push("only " + Math.round(m.ink * 100) +
          "% of the screen carries content. Either compose it to use the screen, " +
          "or declare it: data-compose=\"sparse\"");
      }
      /* A screen whose point IS a visual: the visual has to be big.
         AREA alone is a landscape assumption. A 780 x 340 drawing at the full
         width of an 800 x 1280 portrait screen covers 20 % of its area and is
         using the screen exactly as well as it can - flagging it taught the
         author to do nothing useful. A figure is undersized only when it is
         small in its OWN dominant axis as well: under 60 % of the stage width
         and under the area floor. */
      if (m.focalOf && /^(svg|img|canvas)/.test(m.focalOf) &&
          m.focal < CONFIG.focalFloor && m.focalW < CONFIG.focalWidthFloor) {
        findings.push("the teaching visual covers " + Math.round(m.focal * 100) +
          "% of the screen and " + Math.round(m.focalW * 100) + "% of its width" +
          " - too small to read from the back of a room. " +
          "Use .slide-body.stage or a .two-col with .fill");
      }
    }

    var bands = emptyBands(slide, body);
    findings = findings.concat(bands);
    /* a teaching slide whose words leave much of its body empty (IT M01 s04, s08, s12, s17: everything in the top half at
       1920 x 1080) - a must-fix, judged when all of it shows (its last stop) */
    var hollow = emptyBody(slide, body);
    if (hollow) { bands.push(hollow); findings.push(hollow); }
    /* a side layout whose words column is mostly empty beside a full-height photo (SCMA M01 s24: a title and two 4-word
       points, about 70 % of the column navy) - the ink of the whole slide counted the photo and passed it */
    var col = wordsColumn(slide);
    if (col && col.finding) { bands.push(col.finding); findings.push(col.finding); }

    var verdict = findings.length === 0 ? "COMPOSED" : (dead.length || bands.length ? "WEAK" : "REVIEW");
    return { verdict: verdict, findings: findings, sparse: sparse,
             composition: declared || "flow", kind: kind };
  }

  /* where a picture is really drawn inside its <img> box: object-fit contain / scale-down draws it whole, smaller than
     the box on one axis, and object-position puts the rest of the box on one side or both */
  function drawnRect(img) {
    var r = img.getBoundingClientRect(), st = w.getComputedStyle(img);
    var fit = st.objectFit, nw = img.naturalWidth, nh = img.naturalHeight;
    if (!nw || !nh || (fit !== "contain" && fit !== "scale-down")) { return null; }
    var k = Math.min(r.width / nw, r.height / nh);
    if (fit === "scale-down") { k = Math.min(k, 1); }
    var dw = nw * k, dh = nh * k;
    var pos = (st.objectPosition || "50% 50%").split(/\s+/);
    var px = function (v, free) {
      if (/%$/.test(v)) { return free * parseFloat(v) / 100; }
      if (v === "left" || v === "top") { return 0; }
      if (v === "right" || v === "bottom") { return free; }
      if (v === "center") { return free / 2; }
      return parseFloat(v) || 0;
    };
    var x = r.left + px(pos[0] || "50%", r.width - dw), y = r.top + px(pos[1] || "50%", r.height - dh);
    return { x: x, y: y, w: dw, h: dh, box: r };
  }

  /* a picture that leaves a large empty band beside it in its own box (IT M01 s01, 2.146: a 1.5 : 1 photograph across
     the slide drawn 594 px wide in a 1152 px box and pushed right by its focus point, 390 px of nothing on its left) */
  function emptyBody(slide, body) {
    if (!body || (slide.getAttribute("data-kind") || "") !== "Theory" || /\bphoto\b/.test(slide.className || "")) { return null; }
    if (slide.hasAttribute("data-stops") && !slide.hasAttribute("data-last")) { return null; }
    var b = body.getBoundingClientRect(), x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    if (b.width < CONFIG.minPaintedPx || b.height < CONFIG.minPaintedPx) { return null; }
    inkRects(body).forEach(function (r) {
      x0 = Math.min(x0, Math.max(r.x, b.left)); y0 = Math.min(y0, Math.max(r.y, b.top));
      x1 = Math.max(x1, Math.min(r.x + r.w, b.right)); y1 = Math.max(y1, Math.min(r.y + r.h, b.bottom));
    });
    if (x1 <= x0 || y1 <= y0) { return null; }
    var empty = 1 - ((x1 - x0) * (y1 - y0)) / (b.width * b.height);
    return empty >= CONFIG.emptyBody ? "its content leaves " + Math.round(empty * 100) + "% of the slide body empty (" +
      Math.round(x1 - x0) + " x " + Math.round(y1 - y0) + " of " + Math.round(b.width) + " x " + Math.round(b.height) +
      ") - grow it into the body: larger type, the answer in the free space, or a picture" : null;
  }

  /* what the words column of this slide must cover: a section slide is a big photograph, a title and a few words, so it
     needs only wordsColumnSection; a slide whose lines are short on average (wordsShortLine words or fewer, a table's cells counted one by one) needs
     wordsColumnShort; any other, wordsColumn */
  function columnNeed(slide) {
    if (slide.getAttribute("data-layout") === "section") { return CONFIG.wordsColumnSection; }
    var lines = slide.querySelectorAll(".words li, .words td, .words th, .words p:not(.ask)");
    if (!lines.length) { return CONFIG.wordsColumn; }
    var total = 0, n = 0;
    each(lines, function (l) { var t = (l.textContent || "").trim(); if (t) { total += t.split(/\s+/).length; n++; } });
    if (n && total / n <= CONFIG.wordsShortLine) { return CONFIG.wordsColumnShort; }
    /* a handful of lines (the type is grown for them) leaves its column part empty by design; half empty is still found */
    return n && n <= CONFIG.wordsFewLines ? CONFIG.wordsColumnFew : CONFIG.wordsColumn;
  }

  /* {cover, finding}: the share of a side layout's words column (the slide's content box beside its .pic) that the
     column's own content spans top to bottom; finding when under CONFIG.wordsColumn. null for any other slide, and for a
     task slide (its code, time and group beside the tablet: an activity announcement, spare by design) */
  function wordsColumn(slide) {
    if (!/\bside\b/.test(slide.className || "") || slide.getAttribute("data-layout") === "task") { return null; }
    /* a stepping slide shows its words a step at a time: judged when all of it shows, as emptyBody is */
    if (slide.hasAttribute("data-stops") && !slide.hasAttribute("data-last")) { return null; }
    var pic = null;
    each(slide.children, function (c) { if (!pic && /\bpic\b/.test(c.className || "") && visible(c)) { pic = c; } });
    if (!pic) { return null; }
    var s = slide.getBoundingClientRect(), p = pic.getBoundingClientRect(), st = w.getComputedStyle(slide);
    var picLeft = p.left + p.width / 2 < s.left + s.width / 2;
    var x0 = picLeft ? p.right : s.left + parseFloat(st.paddingLeft);
    var x1 = picLeft ? s.right - parseFloat(st.paddingRight) : p.left;
    var top = s.top + parseFloat(st.paddingTop), bottom = s.bottom - parseFloat(st.paddingBottom);
    if (x1 - x0 < CONFIG.minPaintedPx || bottom - top < CONFIG.minPaintedPx) { return null; }
    var y0 = 1e9, y1 = -1e9;
    inkRects(slide).forEach(function (r) {
      if (r.el.closest && r.el.closest(".pic")) { return; }
      var cx = r.x + r.w / 2;
      if (cx < x0 || cx > x1) { return; }
      y0 = Math.min(y0, Math.max(r.y, top)); y1 = Math.max(y1, Math.min(r.y + r.h, bottom));
    });
    var cover = y1 > y0 ? (y1 - y0) / (bottom - top) : 0;
    var need = columnNeed(slide);
    return { cover: round(cover), need: need, finding: cover >= need ? null :
      "the words column is " + Math.round((1 - cover) * 100) + "% empty (its content " + Math.round(Math.max(0, y1 - y0)) +
      " px of " + Math.round(bottom - top) + " px, needs " + Math.round(need * 100) + "%) - say more on the " +
      "slide (a table of label | meaning rows), or use a layout without a words column" };
  }

  function emptyBands(slide, body) {
    var out = [], bw = body ? body.getBoundingClientRect().width : slide.getBoundingClientRect().width;
    /* a photograph that is the slide's ground fills it at every window shape: a 3 : 2 photo drawn whole in a slide
       taller than 16 : 9 left the slide's navy at both sides (IT M01 s01, 1916 x 1193). The zoom view shows it whole */
    each(slide.querySelectorAll(CONFIG.groundSel), function (img) {
      if (!visible(img)) { return; }
      if (img.closest && img.closest(".pic.contain")) { return; }        /* the build sheet's "fit": "contain" - shown whole on purpose */
      var d = drawnRect(img);
      if (!d || d.box.width < CONFIG.minPaintedPx) { return; }
      var band = Math.max(d.x - d.box.left, d.box.right - (d.x + d.w), d.y - d.box.top, d.box.bottom - (d.y + d.h));
      if (band > CONFIG.groundBandPx) {
        out.push("the ground photograph " + (img.getAttribute("src") || "").split("/").pop() + " is drawn whole (" +
          Math.round(d.w) + " x " + Math.round(d.h) + " in " + Math.round(d.box.width) + " x " + Math.round(d.box.height) +
          "): an empty band of " + Math.round(band) + " px - a ground photo covers the slide (object-fit: cover)");
      }
    });
    each(slide.querySelectorAll(".fill img, .fig img, .slide-body > img"), function (img) {
      if (img.closest && img.closest(CONFIG.skipSel + ",.inset,.aside,.lt-tile,.photo-strip,.pic.contain")) { return; }
      if (!visible(img)) { return; }
      var d = drawnRect(img);
      if (!d || d.box.width < CONFIG.minPaintedPx) { return; }
      var left = d.x - d.box.left, right = d.box.right - (d.x + d.w);
      var band = Math.max(left, right);
      var name = (img.getAttribute("src") || "").split("/").pop();
      /* pushed to one side: one band large, and at least twice the other (a drawing centred narrower is drawn so) */
      if (band >= CONFIG.bandMinPx && band >= CONFIG.bandShare * bw && band >= 2 * Math.min(left, right)) {
        out.push("the picture " + name + " is drawn " + Math.round(d.w) + " px wide in a " + Math.round(d.box.width) +
          " px box: an empty band of " + Math.round(band) + " px on its " + (left > right ? "left" : "right") +
          ". Fill the box (a photograph across the slide is cropped to it, .lt-across) or give it a box its shape fits");
      } else if (/\.(jpe?g|webp)$/i.test(name) && d.box.width >= CONFIG.acrossShare * bw &&
                 d.w < CONFIG.acrossDrawn * d.box.width) {   /* a photograph; a drawing centred narrower is drawn so */
        out.push("the picture " + name + " goes across the slide but is drawn " + Math.round(100 * d.w / d.box.width) +
          "% of its width - fill the width, or put it beside the words");
      }
    });
    return out;
  }

  function one(slide) {
    slide = slide || d.querySelector("." + CONFIG.activeClass + CONFIG.slideSel) ||
            d.querySelector(CONFIG.slideSel + "." + CONFIG.activeClass);
    if (!slide) { return { error: "no active slide" }; }
    /* the slide at rest: words still rising in read as missing (2.150.1, as audit_contrast.js) */
    if (slide.getAnimations) {
      each(slide.getAnimations({ subtree: true }), function (a) { try { a.finish(); } catch (e) { /* endless: left */ } });
    }
    var m = measure(slide);
    var j = judge(slide, m);
    return {
      title: slide.getAttribute("data-title") || "",
      kind: j.kind, composition: j.composition, sparse: j.sparse, verdict: j.verdict,
      ink: round(m.ink), focal: round(m.focal), focalW: round(m.focalW),
      focalOf: m.focalOf,
      centroid: [round(m.cx), round(m.cy)],
      halves: { l: round(m.halves.left), r: round(m.halves.right),
                t: round(m.halves.top), b: round(m.halves.bottom) },
      elements: m.rects, findings: j.findings, column: (wordsColumn(slide) || {}).cover
    };
  }

  function wait(ms) { return new Promise(function (r) { w.setTimeout(r, ms); }); }

  /* only = [slide index from 0, ...]: the walk is the same, every stop in turn with Next, but just those slides are
     measured (run_audits.py 2.57.0 - the slides changed since their last clean audit) */
  function run(only) {
    var slides = d.querySelectorAll(CONFIG.slideSel);
    var start = d.querySelector(CONFIG.startBtnSel);
    var next = d.querySelector(CONFIG.nextBtnSel);
    if (!next) {
      w.__auditExit = 1;
      if (w.console) { console.error("audit_compose aborted: no next button (" + CONFIG.nextBtnSel + ")"); console.log("VERDICT: FAIL n=1"); }
      return Promise.resolve({ ABORTED: "no next button (" + CONFIG.nextBtnSel + ")" });
    }

    var results = [];
    var chain = Promise.resolve();
    if (start && !d.querySelector("." + CONFIG.activeClass)) {
      chain = chain.then(function () { start.click(); return wait(CONFIG.settleMs); });
    }
    /* walk from wherever we are back to the first screen, then forward */
    chain = chain.then(function () {
      var prev = d.querySelector("#btnPrev");
      var back = Promise.resolve(), i;
      /* 2.148.0: Home first (the deck's own key: the first slide), then Back until the first slide shows - Back walks back
         through every stop of a stepping slide, so one Back a slide left the walk on the last slide after the probes before
         it, and the first slide was never measured (IT M01 s01) */
      d.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Home", keyCode: 36, bubbles: true }));
      for (i = 0; i < slides.length * 8; i++) {
        back = back.then(function () {
          if (prev && !slides[0].classList.contains(CONFIG.activeClass)) { prev.click(); return wait(120); }
        });
      }
      return back;
    }).then(function () { return wait(CONFIG.settleMs); });

    /* 2.150.1: Next until the last slide stops changing, and each slide judged at its last stop (everything on it shown -
       as audit_contrast.js does). One Next per slide stopped short in a deck of stepping slides: its last slides were
       never judged, and a stepping slide was judged at whatever stop the walk happened to be on */
    var per = [], lastSlide = slides[slides.length - 1], cap = slides.length * 12, steps = 0, prevSig = null;
    function step() {
      var cur = d.querySelector(CONFIG.slideSel + "." + CONFIG.activeClass), idx = Array.prototype.indexOf.call(slides, cur);
      if (idx < 0) { return null; }
      per[idx] = only && only.indexOf(idx) < 0 ? { verdict: "NOT MEASURED", title: cur.getAttribute("data-title") || "" } : one(cur);
      var sig = idx + ":" + (cur.getAttribute("data-at") || "");
      if ((cur === lastSlide && sig === prevSig) || ++steps >= cap) { return null; }
      prevSig = sig;
      next.click();
      return wait(CONFIG.settleMs).then(step);
    }
    chain = chain.then(step).then(function () {
      for (var i = 0; i < slides.length; i++) {
        results.push(per[i] || { verdict: "NOT MEASURED", title: slides[i].getAttribute("data-title") || "" });
      }
    });

    return chain.then(function () {
      var weak = results.filter(function (r) { return r.verdict === "WEAK"; });
      var review = results.filter(function (r) { return r.verdict === "REVIEW"; });
      /* the same contract as the other probes: window.__auditExit is 0 or 1. WEAK fails; REVIEW is a
         screen for a person to look at, not a failure, and an abort (no Next button) is always a failure */
      w.__auditExit = weak.length ? 1 : 0;
      if (w.console) {
        console.log(weak.length ? "VERDICT: FAIL n=" + weak.length :
                    (review.length ? "VERDICT: PASS (REVIEW n=" + review.length + ")" : "VERDICT: PASS"));
      }
      return {
        viewport: [w.innerWidth, w.innerHeight],
        screens: results.length,
        composed: results.length - weak.length - review.length,
        review: review.length,
        weak: weak.length,
        verdict: weak.length ? "WEAK n=" + weak.length
               : (review.length ? "REVIEW n=" + review.length : "COMPOSED"),
        problems: weak.concat(review).map(function (r, i) {
          return { n: results.indexOf(r) + 1, title: r.title, verdict: r.verdict,
                   ink: r.ink, focal: r.focal, centroid: r.centroid, findings: r.findings };
        }),
        all: results
      };
    });
  }

  /* .all() is the name audit_deck.js and audit_collide.js use; .run() is kept for what already calls it */
  function all(only) { return run(only); }

  var api = { all: all, run: run, one: one, measure: measure, emptyBands: emptyBands, emptyBody: emptyBody, wordsColumn: wordsColumn,
              textOnlyChosen: textOnlyChosen, CONFIG: CONFIG };
  w.__audit = w.__audit || {};
  w.__audit.compose = api;
  return api;
})(window, document);
