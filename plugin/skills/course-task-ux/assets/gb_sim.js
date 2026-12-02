/* gb_sim.js - the engine of a simulator task page (course-factory/compile/scripts/sim_tasks.py builds the markup).
   Plain ES5, no network. Copied into each module's assets/ by design_system.py, never edited there.

   The page is four screens, one on show:
     #simBrief  the briefing - scenario, start state, goal, safety limits, roles; nothing to answer
     #simRun    the checklist of actions on the simulator, each marked Done or Could not do it, with the clock
     #simRep    the report: numbers with their unit, one or several choices, times taken from the clock
     #simDone   handed in
   The big button at the foot moves forward; Back steps back until the report is handed in.

   The clock starts with its button or with the first step marked, and can be paused. data-run on <body> is the run's
   seconds: past it the clock says Over time (a glyph and a word, never a colour alone). The classroom's timer
   ({type: 'gb-timer', remaining | endsAt}) is heard: at 0 the report is handed in as it stands, with timeout: true.

   Grading without a human reading prose: a choice's buttons carry data-key = gbKey(field id, its text, 1 right | 0 wrong),
   a number field data-keys = one key per accepted value (gbKey(field id, '', value)), a time field data-within = seconds.
   The page shows no right or wrong - the class checks the run at the debrief. The classroom gets it once:
     parent.postMessage({type: 'gb-task-done', kind: 'simulator', code, title, ok, total, head, items, answered, of, timeout,
                         sim: {sim, elapsed, steps: [{n, state: 'done'|'not'|'', t}], report: {field id: value}}})
   ok / total count the fields the tablet can grade; items are {t, ok, a} (ok null for a field graded on the sheet).
   Words come from window.GB_SIM_TEXT, written into the page by the compiler. */
(function () {
  'use strict';
  var D = document, W = window;
  var T = W.GB_SIM_TEXT || {};
  function say(k, v) {
    return String(T[k] || k).replace(/\{(\w+)\}/g, function (m, n) { return (v && v[n] !== undefined) ? v[n] : m; });
  }
  function $(s, r) { return (r || D).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || D).querySelectorAll(s)); }
  function norm(s) { return String(s).replace(/\s+/g, ' ').replace(/^ | $/g, ''); }
  function has(el, c) { return (' ' + (el.getAttribute('class') || '') + ' ').indexOf(' ' + c + ' ') >= 0; }
  function tog(el, c, on) {
    var l = (el.getAttribute('class') || '').split(/\s+/).filter(function (x) { return x && x !== c; });
    if (on) { l.push(c); }
    el.setAttribute('class', l.join(' '));
  }
  function imul(a, b) {
    var ah = (a >>> 16) & 0xffff, al = a & 0xffff, bh = (b >>> 16) & 0xffff, bl = b & 0xffff;
    return ((al * bl) + (((ah * bl + al * bh) << 16) >>> 0) | 0);
  }
  function gbKey(id, text, value) {
    var s = unescape(encodeURIComponent(id + '|' + norm(text) + '|' + value)), h = 0x811c9dc5, i;
    for (i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = imul(h, 0x01000193) >>> 0; }
    return ('0000000' + h.toString(16)).slice(-8);
  }
  /* a typed number as the compiler writes it: "20,0" -> "20", "20.50" -> "20.5"; '' when it is not a number */
  function num(v) {
    var s = String(v || '').replace(/\s+/g, '').replace(',', '.');
    if (!/^[-+]?(\d+\.?\d*|\.\d+)$/.test(s)) { return ''; }
    var x = Math.round(parseFloat(s) * 100) / 100, t = x.toFixed(2).replace(/0+$/, '').replace(/\.$/, '');
    return t === '-0' ? '0' : t;
  }
  function clock(sec) {
    sec = Math.max(0, Math.floor(sec));
    return ('0' + Math.floor(sec / 60)).slice(-2) + ':' + ('0' + (sec % 60)).slice(-2);
  }

  var body = D.body, CODE = body.getAttribute('data-code') || '', TITLE = body.getAttribute('data-title') || '';
  var RUN = parseInt(body.getAttribute('data-run') || '0', 10);
  var ORDER = ['simBrief', 'simRun', 'simRep', 'simDone'], at = 0, sent = false;
  var go = $('#simGo'), back = $('#simBack');

  /* ---------------------------------------------------------------- the clock */
  var C = { t: 0, since: null, tick: null };
  function elapsed() { return C.t + (C.since === null ? 0 : (new Date().getTime() - C.since) / 1000); }
  function paint() {
    var s = elapsed(), tv = $('#simTime'), ov = $('#simOver');
    if (tv) { tv.textContent = clock(s); }
    if (ov && RUN > 0) {
      var over = s > RUN;
      if (over) { ov.removeAttribute('hidden'); } else { ov.setAttribute('hidden', ''); }
      tog($('#simClock'), 'is-over', over);
    }
  }
  function startClock() {
    if (C.since !== null) { return; }
    C.since = new Date().getTime();
    C.tick = setInterval(paint, 250);
    btnWord(say('clock_pause'), '❚❚');
    tog($('#simClock'), 'is-on', true);
  }
  function pauseClock() {
    if (C.since === null) { return; }
    C.t = elapsed(); C.since = null;
    clearInterval(C.tick);
    btnWord(say('clock_go_on'), '▶');
    tog($('#simClock'), 'is-on', false);
    paint();
  }
  function btnWord(word, glyph) {
    var b = $('#simStart');
    if (b) { b.innerHTML = '<span aria-hidden="true">' + glyph + '</span> <span></span>'; b.lastChild.textContent = word; }
  }
  if ($('#simStart')) {
    $('#simStart').addEventListener('click', function () { if (C.since === null) { startClock(); } else { pauseClock(); } }, false);
  }

  /* ---------------------------------------------------------------- the checklist */
  var steps = $$('.sim-step');
  function mark(li, state) {
    var cur = li.getAttribute('data-state') || '';
    if (cur === state) { state = ''; }                 /* the same button again takes the mark back */
    if (state) { startClock(); }
    li.setAttribute('data-state', state);
    li.setAttribute('data-t', state ? String(Math.floor(elapsed())) : '');
    tog(li, 'is-done', state === 'done');
    tog(li, 'is-not', state === 'not');
    var g = $('.sim-state .g', li), t = $('.sim-state .t', li);
    g.textContent = state === 'done' ? '✓' : state === 'not' ? '✕' : '○';
    t.textContent = state === 'done' ? say('state_done', { t: clock(elapsed()) }) : state === 'not' ? say('state_not') : say('state_open');
    $('.sim-yes', li).setAttribute('aria-pressed', state === 'done' ? 'true' : 'false');
    $('.sim-no', li).setAttribute('aria-pressed', state === 'not' ? 'true' : 'false');
    counts();
  }
  steps.forEach(function (li) {
    $('.sim-yes', li).addEventListener('click', function () { mark(li, 'done'); }, false);
    $('.sim-no', li).addEventListener('click', function () { mark(li, 'not'); }, false);
  });

  /* ---------------------------------------------------------------- the report */
  var fields = $$('.sim-f');
  function value(f) {
    var k = f.getAttribute('data-kind');
    if (k === 'number') { return num($('input', f).value); }
    if (k === 'time') { return f.getAttribute('data-sec') || ''; }
    return $$('.sim-opt', f).filter(function (b) { return has(b, 'sel'); }).map(function (b) { return norm($('.t', b).textContent); });
  }
  function answered(f) { var v = value(f); return typeof v === 'string' ? v !== '' : v.length > 0; }
  function grade(f) {
    var k = f.getAttribute('data-kind'), id = f.getAttribute('data-f');
    if (k === 'number') {
      var keys = (f.getAttribute('data-keys') || '').split(',').filter(Boolean);
      return keys.length ? keys.indexOf(gbKey(id, '', value(f))) >= 0 : null;
    }
    if (k === 'time') {
      var w = parseInt(f.getAttribute('data-within') || '0', 10);
      return w ? (value(f) !== '' && parseInt(value(f), 10) <= w) : null;
    }
    var ok = true, any = false;
    $$('.sim-opt', f).forEach(function (b) {
      var right = (b.getAttribute('data-key') || '') === gbKey(id, $('.t', b).textContent, 1);
      any = any || right;
      if (right !== has(b, 'sel')) { ok = false; }
    });
    return any ? ok : null;
  }
  fields.forEach(function (f) {
    var k = f.getAttribute('data-kind');
    if (k === 'number') {
      $('input', f).addEventListener('input', function () { tog(f, 'is-set', answered(f)); counts(); }, false);
    } else if (k === 'time') {
      $('.sim-stamp', f).addEventListener('click', function () {
        var s = Math.floor(elapsed());
        f.setAttribute('data-sec', String(s));
        $('.sim-tv', f).textContent = clock(s);
        tog(f, 'is-set', true);
        counts();
      }, false);
    } else {
      var multi = k === 'multi';
      $$('.sim-opt', f).forEach(function (b) {
        b.setAttribute('aria-pressed', 'false');
        b.addEventListener('click', function () {
          var on = !has(b, 'sel');
          if (!multi) { $$('.sim-opt', f).forEach(function (x) { tog(x, 'sel', false); x.setAttribute('aria-pressed', 'false'); $('.g', x).textContent = ''; }); }
          tog(b, 'sel', on);
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
          $('.g', b).textContent = on ? '✓' : '';
          tog(f, 'is-set', answered(f));
          counts();
        }, false);
      });
    }
  });

  /* ---------------------------------------------------------------- moving through the page */
  function counts() {
    var marked = steps.filter(function (li) { return li.getAttribute('data-state'); }).length;
    var done = fields.filter(answered).length;
    if ($('#simSteps')) { $('#simSteps').textContent = say('steps_left', { n: marked, of: steps.length }); }
    if ($('#simFields')) { $('#simFields').textContent = say('fields_left', { n: done, of: fields.length }); }
    if (ORDER[at] === 'simRep') { go.disabled = done < fields.length; }
  }
  function show(i) {
    at = i;
    ORDER.forEach(function (id, j) { var s = D.getElementById(id); if (s) { tog(s, 'on', j === i); } });
    $$('.sim-path li').forEach(function (li) {
      var j = ORDER.indexOf(li.getAttribute('data-for'));
      tog(li, 'on', j === i);
      tog(li, 'past', j < i);
      if (j === i) { li.setAttribute('aria-current', 'step'); } else { li.removeAttribute('aria-current'); }
    });
    var id = ORDER[i];
    go.textContent = id === 'simBrief' ? say('go_run') : id === 'simRun' ? say('go_report') : say('hand_in');
    go.disabled = false;
    if (id === 'simDone') { go.parentNode.setAttribute('hidden', ''); }
    if (i > 0 && id !== 'simDone') { back.removeAttribute('hidden'); } else { back.setAttribute('hidden', ''); }
    counts();
    try { W.scrollTo(0, 0); } catch (e) { /* no window to scroll */ }
  }
  go.addEventListener('click', function () {
    if (ORDER[at] === 'simRep') { handIn(false); return; }
    show(at + 1);
  }, false);
  back.addEventListener('click', function () { if (at > 0 && !sent) { show(at - 1); } }, false);
  (function () {                                       /* the Android Back button clicks the hidden link: one screen back, from the first one back in history */
    var b = $('.gbt-topback');
    if (b) {
      b.addEventListener('click', function (e) {
        e.preventDefault();
        if (at > 0 && !sent) { show(at - 1); return; }
        try { if (W.history.length > 1) { W.history.back(); } } catch (x) { /* nothing to go back to */ }
      }, false);
    }
  }());

  /* ---------------------------------------------------------------- handing in */
  function handIn(timeout) {
    if (sent) { return; }
    sent = true;
    pauseClock();
    var items = [], ok = 0, total = 0, rep = {};
    fields.forEach(function (f) {
      var g = grade(f), v = value(f), k = f.getAttribute('data-kind');
      if (g !== null) { total++; if (g) { ok++; } }
      var shown = k === 'time' ? (v === '' ? '' : clock(parseInt(v, 10))) : typeof v === 'string' ? v : v.join('; ');
      rep[f.getAttribute('data-f')] = v;
      items.push({ t: norm($('legend', f).textContent).replace(/^\d+ /, ''), ok: g, a: shown });
    });
    var st = steps.map(function (li) {
      var t = li.getAttribute('data-t');
      return { n: parseInt(li.getAttribute('data-n'), 10), state: li.getAttribute('data-state') || '', t: t ? parseInt(t, 10) : null };
    });
    var done = st.filter(function (x) { return x.state === 'done'; }).length;
    var msg = { type: 'gb-task-done', kind: 'simulator', code: CODE, title: TITLE, ok: ok, total: total, head: TITLE, items: items,
      answered: fields.filter(answered).length, of: fields.length, timeout: timeout === true,
      sim: { sim: body.getAttribute('data-sim') || '', elapsed: Math.floor(elapsed()), steps: st, report: rep } };
    if ($('#simDoneLine')) { $('#simDoneLine').textContent = say('done_line', { d: done, of: steps.length, t: clock(elapsed()) }); }
    show(ORDER.indexOf('simDone'));
    W.GB_SIM_LAST = msg;                               /* what was sent, for a check that opens the page on its own */
    try { if (W.parent !== W) { W.parent.postMessage(msg, '*'); } else { W.postMessage(msg, '*'); } } catch (e) { /* no classroom */ }
  }
  W.addEventListener('message', function (e) {
    var d = e && e.data;
    if (!d || typeof d !== 'object' || d.type !== 'gb-timer') { return; }
    var rem = typeof d.remaining === 'number' ? d.remaining : d.endsAt ? d.endsAt - new Date().getTime() : null;
    if (rem !== null && rem <= 0) { handIn(true); }
  }, false);

  show(0);
  paint();
}());
