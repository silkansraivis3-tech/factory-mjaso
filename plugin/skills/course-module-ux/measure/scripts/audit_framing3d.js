/* ==========================================================================
   audit_framing3d.js - is every 3D scene drawn whole and large enough in its panel?

   A 3D-kit scene (course-visuals/kit3d, [data-kit3d]) is walked step by step at the size the page is. At the end of each
   step the scene's own api.framing() is read: the model's box (or the step's focus, its "frame" parts) projected to the
   panel in px, and the shown labels. A step FAILS when

     - the model, or the step's focus, crosses the panel edge (1 px of room), or
     - it fills less than the kit's FRAMING_MIN_SHARE of the panel (its longer side against that side of the panel;
       0.45, one constant, in kit3d.js), or
     - a shown label's pill crosses the panel edge.

   The sizes come from the run: run_audits.py measures the deck at 1280x800, 1024x768, 1280x720 and 1920x1080, each
   page its own size, so each size is judged on its own. Each finding names the slide, the step, the panel and the numbers.

     AuditFraming3d.all([slide indexes])   the deck -> {verdict, problems: [{n, id, findings: [text]}], scenes, steps}
     AuditFraming3d.scene(api, where)      one scene, every step, now -> findings [{where, step, detail}]
   window.__auditExit: 0 every step framed, 1 at least one not.
   ========================================================================== */
var AuditFraming3d = (function (w, d) {
  "use strict";

  var CONFIG = { slideSel: ".slide", activeClass: "active", startBtnSel: "#startBtn, [data-audit-start], .deck-start", settleMs: 420 };

  function sleep(ms) { return new Promise(function (r) { w.setTimeout(r, ms); }); }
  function qa(root, sel) { return Array.prototype.slice.call((root || d).querySelectorAll(sel)); }
  function px(r) { return "[" + r.map(function (x) { return Math.round(x); }).join(", ") + "]"; }

  /* one scene, every step: the step's own camera run out, then read */
  function scene(api, where) {
    var out = [], n = api.steps ? api.steps() : 1, k, f, last = api.step();
    if (api.show) { api.show(); }
    for (k = 0; k < n; k++) {
      api.step(k); api.hold(1);
      f = api.framing();
      f.problems.forEach(function (p) {
        out.push({ where: where + " step " + k, step: k, panel: f.size, share: f.share, box: f.box,
                   detail: "step " + k + ", panel " + f.size[0] + " x " + f.size[1] + ": " + p + " - box " + px(f.box) + ", share " + Math.round(f.share * 100) + " %" });
      });
    }
    api.step(last || 0); api.hold(1);
    out.steps = n;
    return out;
  }

  function all(only) {
    var sb = d.querySelector(CONFIG.startBtnSel), go = sb && w.getComputedStyle(sb).display !== "none" ? (sb.click(), sleep(400)) : Promise.resolve();
    return go.then(function () {
      var slides = qa(d, CONFIG.slideSel), problems = [], scenes = 0, steps = 0, i = 0;
      function next() {
        if (i >= slides.length) { return Promise.resolve(); }
        var s = slides[i], idx = i++;
        if (only && only.indexOf(idx) < 0) { return next(); }
        slides.forEach(function (x, j) { x.classList.toggle(CONFIG.activeClass, j === idx); });
        try { w.dispatchEvent(new Event("resize")); } catch (e) { /* an old engine */ }
        return sleep(CONFIG.settleMs).then(function () {
          var found = [];
          qa(s, "[data-kit3d]").forEach(function (h) {
            var a = h.__k3;
            if (!a || !a.scene || !a.framing) { return; }
            var f = scene(a, "slide " + (idx + 1));
            scenes++; steps += f.steps || 0; found = found.concat(f);
          });
          if (found.length) { problems.push({ n: idx + 1, id: s.id, findings: found.map(function (x) { return x.detail; }) }); }
          return next();
        });
      }
      return next().then(function () {
        var res = { verdict: problems.length ? "FAIL n=" + problems.length : "PASS", problems: problems, scenes: scenes, steps: steps, slidesTotal: slides.length,
                    need: "each 3D step whole inside its panel, filling at least the kit's minimum share" };
        w.__auditExit = problems.length ? 1 : 0;
        return res;
      });
    });
  }

  var api = { all: all, scene: scene, CONFIG: CONFIG };
  w.__audit = w.__audit || {};
  w.__audit.framing3d = api;
  return api;
})(window, document);
