# -*- coding: utf-8 -*-
"""task_driver - answer a built task page in a hidden browser, as a trainee does, and read what it reported.

    import task_driver
    r = task_driver.drive(exe, page, plan, tmp, size=(1280, 800), blind=False, pre="")

plan: [[question id, [step, ...]], ...] - each question answered, then Check and Next on the dock - or ["post", message]
(a message to the page, e.g. the classroom's gb-team) or ["eval", js] (run with `out`). A step is ["tap", selector,
words], ["card", words, slot number] (tap-then-tap), ["stop", words], ["plus", n] (the dial's +), ["look", part],
["fault", part], ["dock"] or ["eval", js] (run with `out` and `s`, the question's section).
Returns {steps, report (the gb-task-done message), reports, errors, ...whatever an eval put in out}.
"""
from __future__ import annotations

import html
import io
import json
import os
import re
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "course-factory", "scripts"))
import browser_slots  # noqa: E402

DRIVER = r"""
(function () {
  var PLAN = %s, out = {steps: [], report: null, reports: 0, errors: []};
  window.addEventListener('message', function (e) { if (e.data && e.data.type === 'gb-task-done') { out.report = e.data; out.reports++; } });
  window.addEventListener('error', function (e) { out.errors.push(String(e.message)); });
  function sec(id) { return document.querySelector('.scr[data-script="' + id + '"]'); }
  function byText(root, sel, t) {
    var l = root.querySelectorAll(sel), i;
    for (i = 0; i < l.length; i++) { if (l[i].textContent.replace(/\s+/g, ' ').trim() === t) { return l[i]; } }
    throw new Error('no "' + t + '" in ' + sel);
  }
  function press(el) {                     /* a tap on a card: the engine's tap-then-tap path */
    var r = el.getBoundingClientRect(), o = {bubbles: true, button: 0, clientX: r.left + 5, clientY: r.top + 5};
    el.dispatchEvent(new MouseEvent('mousedown', o));
    document.dispatchEvent(new MouseEvent('mouseup', o));
  }
  var go = document.getElementById('go');
  function dock() { var t = go.textContent; go.click(); return t; }
  function answer(q, a) {
    var s = sec(q);
    a.forEach(function (x) {
      if (x[0] === 'tap') { byText(s, x[1], x[2]).click(); }
      else if (x[0] === 'card') { press(byText(s, '.chip', x[1])); s.querySelectorAll('.zone')[x[2] - 1].click(); }
      else if (x[0] === 'stop') { press(byText(s, '.chip', x[1])); }
      else if (x[0] === 'plus') { for (var i = 0; i < x[1]; i++) { s.querySelector('.dial-plus').click(); } }
      else if (x[0] === 'look') { byText(s, '.ff-part', x[1]).parentNode.click(); }
      else if (x[0] === 'fault') { byText(s, '.ff-part', x[1]).parentNode.parentNode.querySelector('.ff-pick').click(); }
      else if (x[0] === 'dock') { out.steps.push(q + ':' + dock()); }
      else if (x[0] === 'eval') { (new Function('out', 's', x[1]))(out, s); }
    });
  }
  /* one step at a time, so a message to the page arrives between the taps, as in class */
  var queue = [];
  PLAN.forEach(function (p) {
    if (p[0] === 'post') { queue.push(function () { window.postMessage(p[1], '*'); }); return; }
    if (p[0] === 'eval') { queue.push(function () { (new Function('out', p[1]))(out); }); return; }
    queue.push(function () { answer(p[0], p[1]); });
    queue.push(function () { out.steps.push(p[0] + ':' + dock()); });     /* Check */
    if (!p[2]) { queue.push(function () { out.steps.push(p[0] + ':' + dock()); }); }    /* Next, or See my score */
  });
  function run() {
    var f = queue.shift();
    if (f) {
      try { f(); } catch (err) { out.errors.push(String(err && err.stack || err)); }
      setTimeout(run, 30);
      return;
    }
    setTimeout(function () {                               /* postMessage arrives as a task of its own */
      var pre = document.createElement('pre'); pre.id = 'gbtest'; pre.textContent = JSON.stringify(out);
      document.body.appendChild(pre);
    }, 300);
  }
  window.addEventListener('load', function () { setTimeout(run, 50); });
}());
"""


def drive(exe, page, plan, tmp, look=False, size=None, blind=False, pre=""):
    """size=(w, h): the page's viewport about that tablet's size; blind: the page as a final's; pre: a script run in the
    head, before the engine. look is ignored (kept for old callers)."""
    text = io.open(page, encoding="utf-8").read()
    if blind:
        text = text.replace("<body ", '<body data-blind="1" ', 1)
    text = re.sub(r"<head>", '<head><base href="%s/">%s' % (Path(os.path.dirname(page)).as_uri(), "<script>%s</script>" % pre if pre else ""),
                  text, count=1)
    i = text.rfind("</body>")
    text = text[:i] + "<script>%s</script>" % (DRIVER % json.dumps(plan, ensure_ascii=False)) + text[i:]
    w = os.path.join(tmp, "drive.html")
    io.open(w, "w", encoding="utf-8").write(text)
    win = ["--hide-scrollbars", "--window-size=%d,%d" % (size[0], size[1] + 95)] if size else ["--window-size=1280,800"]
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--mute-audio", "--user-data-dir=" + os.path.join(tmp, "prof"),
                           "--allow-file-access-from-files"] + win + ["--virtual-time-budget=15000", "--dump-dom", Path(w).as_uri()],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    m = re.search(r'<pre id="gbtest">(.*?)</pre>', p.stdout, re.S)
    return json.loads(html.unescape(m.group(1))) if m else {"errors": ["no result: " + p.stdout[-300:] + p.stderr[-300:]]}
