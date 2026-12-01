/* ==========================================================================
   gb_fit.js — no drawing is ever cut off at its edges.

   WHY (owner, 2026-10-15, IGF pilot Modules 1-2): a vent mast's top, a fuel
   tank's side and a caption's end were cut off where their drawing's frame
   (the <svg> viewBox) stopped. On a projector a half-drawn tank reads as a
   different shape. audit_drawing.js finds it before a deck is shown; this is
   the safety net for whatever still slips through - a step of an animation
   that only appears later, a label longer on the tablet's font.

   WHAT IT DOES
     When a slide comes up (and when a stepping figure changes step), every
     <svg> on it that has a viewBox is measured: if its drawing reaches past
     the frame, the frame is NOT widened (widening shrinks every label of the
     drawing). The shape that stands furthest past is named in a console
     warning and in data-fit-past, and the drawing check fails the build, so
     the drawing itself is fixed at the source. A page with no slides (a task
     page, a figure) is measured once on load.

     data-fit="off" on an <svg> leaves it alone (a drawing that crops on purpose);
     data-fit="grow" asks for the old behaviour: the frame widened just enough.

   Loaded by every compiled deck (course-factory compile/). ES5, no dependencies.
   ========================================================================== */
(function (w, d) {
  "use strict";
  var MARGIN = 0.012;          /* of the frame's larger side, at least 3 units */
  var SHAPES = "rect, circle, ellipse, path, polygon, polyline, line, text, image";
  var NOT_DRAWN = "defs, symbol, clipPath, mask, marker, pattern";

  /* what the drawing really paints, in its own units: every shape's box PLUS half its line - getBBox() leaves
     the line out, and getBBox({stroke:true}) is not in Chrome. A shape faded out for a later step counts;
     one inside a clip-path does not (it is cut to its clip). */
  function extent(svg, frame) {
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, worst = null, over = 0;
    Array.prototype.forEach.call(svg.querySelectorAll(SHAPES), function (el) {
      if (el.closest(NOT_DRAWN) || el.closest("[clip-path]")) { return; }
      /* 2.135.1 - a passing effect (the 2D kit's ring where something just changed) is never part of the drawing: counted,
         it widened the frame while it grew and the whole drawing shrank and sprang back */
      if (el.closest(".k2-pulse, [data-fit-skip]")) { return; }
      var bb, m, r;
      try { bb = el.getBBox(); m = el.getScreenCTM(); r = svg.getScreenCTM(); } catch (e) { return; }
      if (!bb || (!bb.width && !bb.height) || !m || !r) { return; }
      var to = r.inverse().multiply(m);           /* the shape's own units -> the drawing's units */
      var cs = w.getComputedStyle(el);
      var h = cs.stroke && cs.stroke !== "none" ? (parseFloat(cs.strokeWidth) || 0) / 2 : 0;
      /* a straight line with flat ends paints no line past its ends: a waterline drawn edge to edge is inside */
      var butt = cs.strokeLinecap === "butt", hx = h, hy = h;
      if (butt && bb.width < 0.5) { hy = 0; }
      if (butt && bb.height < 0.5) { hx = 0; }
      [[bb.x, bb.y], [bb.x + bb.width, bb.y], [bb.x, bb.y + bb.height], [bb.x + bb.width, bb.y + bb.height]].forEach(function (c) {
        var px = to.a * c[0] + to.c * c[1] + to.e, py = to.b * c[0] + to.d * c[1] + to.f;
        x0 = Math.min(x0, px - hx); y0 = Math.min(y0, py - hy); x1 = Math.max(x1, px + hx); y1 = Math.max(y1, py + hy);
        if (frame) {            /* the shape that stands furthest past the frame, to name it */
          var o = Math.max(frame[0] - (px - hx), frame[1] - (py - hy), (px + hx) - (frame[0] + frame[2]), (py + hy) - (frame[1] + frame[3]));
          if (o > over) { over = o; worst = el; }
        }
      });
    });
    return x1 > x0 ? { x: x0, y: y0, width: x1 - x0, height: y1 - y0, worst: worst, over: over } : null;
  }

  function fit(svg) {
    if (svg.ownerSVGElement || svg.getAttribute("data-fit") === "off" || !svg.viewBox || !svg.viewBox.baseVal) { return; }
    var vb = svg.viewBox.baseVal;
    if (!vb.width || !vb.height) { return; }
    var cs = w.getComputedStyle(svg);
    if (cs.display === "none") { return; }
    var orig = svg.getAttribute("data-fit-orig");
    if (!orig) { orig = vb.x + " " + vb.y + " " + vb.width + " " + vb.height; }
    var o = orig.split(/[\s,]+/).map(parseFloat);
    var b = extent(svg, o);
    if (!b) { return; }
    /* an authored drawing's frame is its own: widened, every label of it shrinks with the whole drawing (IGF Basic M01,
       labels drawn at 18 px shown at 12). What stands past the frame is named instead, and the drawing check fails it. */
    if (svg.getAttribute("data-fit") !== "grow") {
      var past = b.worst && b.over > 0.25;
      if (past) {
        var nm = b.worst.id ? "#" + b.worst.id : b.worst.tagName + (b.worst.textContent && b.worst.tagName === "text" ? " '" + b.worst.textContent.trim().slice(0, 24) + "'" : "");
        svg.setAttribute("data-fit-past", nm + " by " + Math.round(b.over * 10) / 10);
        if (w.console && console.warn) {
          console.warn("gb_fit: " + nm + " stands " + Math.round(b.over * 10) / 10 + " units past the frame of " +
                       (svg.id ? "#" + svg.id : (svg.getAttribute("class") || "svg")) + " (" + orig + ") - move it into the frame; the frame is not widened");
        }
      } else { svg.removeAttribute("data-fit-past"); }
      return;
    }
    var m = Math.max(3, MARGIN * Math.max(o[2], o[3])), p = 0.25;
    /* room is added only on the side that overflows - the other sides keep the drawing's own frame */
    var x0 = b.x < o[0] - p ? b.x - m : o[0], y0 = b.y < o[1] - p ? b.y - m : o[1];
    var x1 = b.x + b.width > o[0] + o[2] + p ? b.x + b.width + m : o[0] + o[2];
    var y1 = b.y + b.height > o[1] + o[3] + p ? b.y + b.height + m : o[1] + o[3];
    /* everything painted is inside the original frame (a background drawn edge to edge is fine): keep it */
    if (b.x >= o[0] - p && b.y >= o[1] - p && b.x + b.width <= o[0] + o[2] + p && b.y + b.height <= o[1] + o[3] + p) {
      if (svg.getAttribute("data-fit-orig")) { svg.setAttribute("viewBox", orig); }
      return;
    }
    svg.setAttribute("data-fit-orig", orig);
    svg.setAttribute("viewBox", [x0, y0, x1 - x0, y1 - y0].map(function (v) { return Math.round(v * 10) / 10; }).join(" "));
    if (w.console && console.warn) {
      console.warn("gb_fit: a drawing reached past its frame and the frame was widened - fix the drawing: " +
                   (svg.id ? "#" + svg.id : (svg.getAttribute("class") || "svg")) + " " + orig + " -> " + svg.getAttribute("viewBox"));
    }
  }
  function fitIn(root) {
    Array.prototype.forEach.call((root || d).querySelectorAll("svg[viewBox]"), fit);
  }
  /* a teaching slide fills its body by construction: its type grows, up to the template's own largest size (its
     --lt-fs-max, else the top of --lt-fs and --lt-fs-lead), while every word of its last stop - the answer included -
     still fits; a slide of words only that is still short then spreads its blocks over the body (.lt-spread). A short
     worked example stood in the top half of an empty screen at 1920 x 1080 (IT M01 s04, the owner). Once per window size. */
  function maxOf(v) { var m = /,\s*([\d.]+)px\s*\)\s*$/.exec(v || ""); return m ? parseFloat(m[1]) : 0; }
  function sizeOf(slide, v) {
    var p = d.createElement("span");
    p.style.cssText = "position:absolute;visibility:hidden;font-size:var(" + v + ")";
    slide.appendChild(p);
    var px = parseFloat(w.getComputedStyle(p).fontSize);
    slide.removeChild(p);
    return px;
  }
  var SPREAD_BELOW = 0.7;      /* a words-only slide whose blocks cover less of its body height than this spreads them */
  function filled(body) {      /* the share of the body's height its blocks span */
    var b = body.getBoundingClientRect(), y0 = 1e9, y1 = -1e9;
    Array.prototype.forEach.call(body.querySelectorAll(".copy > *, .copy > * > li"), function (el) {
      var r = el.getBoundingClientRect();
      if (r.height) { y0 = Math.min(y0, r.top); y1 = Math.max(y1, r.bottom); }
    });
    return y1 > y0 && b.height ? (y1 - y0) / b.height : 1;
  }
  function grow(slide) {
    if (!slide || !slide.matches || !slide.matches(".slide[data-template][data-kind='Theory']:not(.photo):not([data-template^='figure-stage.'])")) { return; }   /* a stage's words share a column with its picture: grown, they would shrink it */
    var key = w.innerWidth + "x" + w.innerHeight, body = slide.querySelector(".slide-body");
    if (!body || slide.getAttribute("data-grown-at") === key) { return; }
    slide.setAttribute("data-grown-at", key);
    slide.classList.remove("lt-spread");
    slide.style.removeProperty("--lt-fs");
    slide.style.removeProperty("--lt-fs-lead");
    var root = w.getComputedStyle(d.documentElement), own = w.getComputedStyle(slide), fs = sizeOf(slide, "--lt-fs"), lead = sizeOf(slide, "--lt-fs-lead");
    /* the template's largest size: its own --lt-fs-max / --lt-fs-lead-max (gb_upgrade.css), else the clamp's top */
    var top = Math.min((parseFloat(own.getPropertyValue("--lt-fs-max")) || maxOf(root.getPropertyValue("--lt-fs"))) / fs,
                       (parseFloat(own.getPropertyValue("--lt-fs-lead-max")) || maxOf(root.getPropertyValue("--lt-fs-lead"))) / lead);
    var last = slide.hasAttribute("data-last"), best = 1, k;
    if (!last) { slide.setAttribute("data-last", ""); }
    /* the last stop is measured with its own lines showing (a reveal, an answer): data-last alone leaves a reveal hidden,
       and the type grew until the reveal was cut (IGF M01 s03) */
    var shown = [], top_k = -1;
    Array.prototype.forEach.call(slide.querySelectorAll("[data-k]"), function (x) { top_k = Math.max(top_k, +x.getAttribute("data-k")); });
    Array.prototype.forEach.call(slide.querySelectorAll("[data-k]"), function (x) {
      if (+x.getAttribute("data-k") === top_k && !x.classList.contains("cur")) { x.classList.add("cur"); shown.push(x); }
    });
    function set(f) {
      slide.style.setProperty("--lt-fs", (fs * f).toFixed(2) + "px");
      slide.style.setProperty("--lt-fs-lead", (lead * f).toFixed(2) + "px");
    }
    /* every block inside the body's box, with a little air (a centred column that overflows hides half of it above the
       top, where scrollHeight does not see it) */
    function fits() {
      var b = body.getBoundingClientRect(), air = b.height * 0.03, c = body.querySelectorAll(".copy > *, .copy > * > li"), i, r;
      if (body.scrollHeight > body.clientHeight + 1) { return false; }
      for (i = 0; i < c.length; i++) {
        r = c[i].getBoundingClientRect();
        if (r.height && (r.top < b.top + air - 1 || r.bottom > b.bottom - air + 1)) { return false; }
      }
      return true;
    }
    for (k = 1.05; k <= top + 1e-6; k += 0.05) { set(k); if (fits()) { best = k; } else { break; } }
    if (best > top) { best = top; }
    if (best > 1) { set(best); } else { slide.style.removeProperty("--lt-fs"); slide.style.removeProperty("--lt-fs-lead"); }
    if (slide.getAttribute("data-variant") === "text-only" && filled(body) < SPREAD_BELOW) {
      slide.classList.add("lt-spread");
      if (!fits()) { slide.classList.remove("lt-spread"); }
    }
    shown.forEach(function (x) { x.classList.remove("cur"); });
    if (!last) { slide.removeAttribute("data-last"); }
  }
  var queued = false;
  function soon(root) {
    if (queued) { return; }
    queued = true;
    /* the next frame - or a short timer, whichever comes first: a browser pauses frames on a hidden page,
       and the fit must still happen. Called through window: a bare requestAnimationFrame throws. */
    var done = false;
    function run() {
      if (done) { return; }
      done = true;
      queued = false;
      var active = d.querySelector(".slide.active");
      grow(active);
      fitIn(active || d);
    }
    if (w.requestAnimationFrame) { w.requestAnimationFrame(run); }
    w.setTimeout(run, 60);
  }

  function start() {
    var slides = d.querySelectorAll(".slide");
    if (!slides.length) { fitIn(d); return; }
    if (!w.MutationObserver) { return; }
    new MutationObserver(function (list) {
      for (var i = 0; i < list.length; i++) {
        var t = list[i].target;
        if (t.classList && (t.classList.contains("active") || (t.closest && t.closest(".slide.active")))) { soon(); return; }
      }
    }).observe(d.body, { attributes: true, subtree: true, attributeFilter: ["class", "data-step", "hidden", "style"] });
    w.addEventListener("resize", function () { soon(); });
    soon();
  }
  if (d.readyState === "loading") { d.addEventListener("DOMContentLoaded", start); } else { start(); }
  w.GBFit = { fit: fit, fitIn: fitIn, grow: grow };
})(window, document);
