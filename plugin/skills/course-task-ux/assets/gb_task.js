/* gb_answer.js - the one shared engine of every compiled trainee task page (self-check, module check, final).
   Promoted from the IGF pilot's m01_tasks.js (2.34.0), so every module answers the same way (L38, L42).
   Plain ES5, no network. Copied into each module's assets/ by design_system.py, never edited there.

   A compiled page (course-factory/compile/scripts/compile_module.py) is only its questions as markup:
     <body data-code="SC1" data-title="..." data-pass="0">      data-pass: the pass mark in %, 0 = a self-check
     <section class="scr" data-script="q01" data-mech="hotspot" [data-multi="1"]> ... </section>
   One question per screen; choose, tap the picture, drag-and-drop with a tap-then-tap alternative, a dial.
   A question is one or more parts (.part - none: the whole screen is one part), each answered and checked once:
   a scenario's steps, the incident's order and then where it should have stopped. A part holds groups:
     choose  a .cg (or the screen's .opt / .hot): one, or all that are right (data-multi="1")
     place   .chip into .zone, back into .tray; data-need="slots": every slot filled, a card may stay in the tray
     dial    .dial: a value from data-lo to data-hi in data-step, set by dragging or with - and +
     stop    a part with data-kind="stop": tap one card of the part before it

   The answers are NOT in the page: every answer element carries data-key = gbKey(screen id, its text, value)
   and the page grades by working out the key of what the trainee did (classroom-system.json task_page.answer_keys).
   Value of a key:  choose / tap the picture / a gap / a reason / a step's action / a line of the document /
                    the faulty part / a card that belongs in the plan / the moment to stop: 1 right, 0 wrong
                    (a .cg's data-val instead of 1: operate the panel - the control's name)
                    put in order: the place, 1, 2, 3 ...  (a card that also says right or wrong - build the plan,
                    rebuild the incident - carries its place in data-place, the same key: 0 = stays out)
                    match: the partner's text (the left side the right side belongs to)
                    sort into groups: the group's name
                    label the drawing: the id of the place on the drawing
                    set the value: the unit, value - data-key lists one key per accepted step

   The classroom: the result is reported once - parent.postMessage({type: 'gb-task-done', code, title, ok, total,
   head, items, answered, of, timeout: true|false}), each item {t, ok, a, c, w, n, sure, q, p, s}; the instructor's timer {type: 'gb-timer'} is heard, and at 0
   what was done is marked and reported with timeout: true. "Start again" exists only outside the classroom frame
   (window.parent === window): inside it, one opening gives one result. Never under the debrief rule or on a blind final:
   those are answered once (2.74.2).
   The words on the controls are in the page's language (<html lang>: en, lv, ru - LANG below); a page may still
   override any of them with window.GB_ANSWER_TEXT.
   Groups (classroom-system.json task_page.groups): a set whose questions differ per group of trainees opens on #grpScr,
   one big button per group (data-pick). A question with data-group is for that group only, one without is for all;
   the trainee sees, is numbered and scored over theirs. The choice is kept on the tablet for the course, shown in the
   top bar (#grpLbl) and can be changed there until the first Check. The report carries group, groupName, and the
   group's name in its title. */
(function () {
  'use strict';
  var D = document, W = window;

  /* ---------------------------------------------------------------- words */
  var T = {
    tryFirst: 'Try your tablet first', startSelf: 'Start the self-check', moduleCheck: 'Module check',
    startCheck: 'Start the check', question: 'Question {n} of {of}', soFar: '{n} right so far',
    check: 'Check', next: 'Next', seeScore: 'See my score', result: 'Your result',
    correct: 'Correct.', notQuiteChoice: 'Not quite – the right answer is marked.',
    notQuitePlace: 'Not quite – the amber ones were moved to where they belong.',
    notQuiteGrid: 'Not quite – the amber cells show the right value.',
    notQuiteValue: 'Not quite – the green band shows the values that are right.',
    notQuiteMissed: 'Not quite – what you missed is outlined in green.', alsoRight: 'Also right', alsoWrong: 'Also wrong',
    goOn: 'Go on', decimal: '.',
    teamRole: 'You are the {role}', teamOne: 'One answer for the whole team', handedIn: 'Handed in by {by} for {team}',
    got: 'You got {ok} of {total} right.', timeUp: ' The time was up.',
    passNote: 'Pass mark {pass} % – {need} of {total} right. This shows what to review. It is not a grade.',
    passed: 'PASSED', notPassed: 'NOT PASSED',
    yourAns: 'Your answer', rightAns: 'Right answer', yourOrder: 'Your order', rightOrder: 'Right order',
    notPlaced: 'not placed', leftOut: 'does not belong here', onPic: 'its place is marked on the picture',
    somePlace: 'a place you chose', markNo: 'Not right', markYes: 'Right',
    trayEmpty: 'Cards not placed',                          /* 2.63.2: written on the empty dashed bank under a sort / match list */
    /* 2.74.0 - wrong is said briefly; the right answer waits for the debrief, where the class checks it together */
    notRight: 'Not right.', later: 'We will check this one together in the debrief.',
    sureAsk: 'How sure are you?', sure0: 'Guessing', sure1: 'Fairly sure', sure2: 'Certain',
    calib: 'Certain but wrong: {cw} · Certain and right: {cr} · Guessed: {g}'
  };
  /* the course language (L19) - the page's <html lang>; PROVISIONAL (2.40.0), written by Claude, to be checked by a
     native speaker: course-factory/compile/TRANSLATIONS_REVIEW.md. The message to the classroom keeps 'PASSED' /
     'NOT PASSED' - a code, not a word on the screen. */
  var LANG = {
    lv: {
      tryFirst: 'Vispirms izmēģini planšeti', startSelf: 'Sākt paškontroli', moduleCheck: 'Moduļa pārbaude',
      startCheck: 'Sākt pārbaudi', question: '{n}. jautājums no {of}', soFar: 'Pagaidām pareizi: {n}',
      check: 'Pārbaudīt', next: 'Tālāk', seeScore: 'Mans rezultāts', result: 'Tavs rezultāts',
      correct: 'Pareizi.', notQuiteChoice: 'Ne gluži – pareizā atbilde ir atzīmēta.',
      notQuitePlace: 'Ne gluži – dzeltenās kartītes ir pārliktas savās vietās.',
      notQuiteValue: 'Ne gluži – zaļā josla rāda pareizās vērtības.',
      notQuiteMissed: 'Ne gluži – tas, ko palaidi garām, ir apvilkts zaļā krāsā.', alsoRight: 'Arī pareizi', alsoWrong: 'Arī kļūdaini',
      goOn: 'Turpināt', decimal: ',',
      teamRole: 'Tava loma: {role}', teamOne: 'Viena atbilde visai komandai', handedIn: '{team} atbildi iesniedza: {by}',
      got: 'Pareizi: {ok} no {total}.', timeUp: ' Laiks beidzās.',
      passNote: 'Ieskaites slieksnis {pass} % – {need} no {total} pareizi. Tas rāda, ko atkārtot. Tā nav atzīme.',
      passed: 'IESKAITĪTS', notPassed: 'NAV IESKAITĪTS',
      yourAns: 'Tava atbilde', rightAns: 'Pareizā atbilde', yourOrder: 'Tava secība', rightOrder: 'Pareizā secība',
      notPlaced: 'nav novietots', leftOut: 'šeit nepieder', onPic: 'tā vieta ir atzīmēta attēlā',
      trayEmpty: 'Nenovietotās kartītes',
      notRight: 'Nav pareizi.', later: 'Šo kopā pārrunāsim atskaitē.',
      sureAsk: 'Cik pārliecināts tu esi?', sure0: 'Minu', sure1: 'Diezgan pārliecināts', sure2: 'Pilnīgi pārliecināts',
      calib: 'Pārliecināts, bet kļūdījies: {cw} · Pārliecināts un pareizi: {cr} · Minēts: {g}'
    },
    ru: {
      tryFirst: 'Сначала попробуй планшет', startSelf: 'Начать самопроверку', moduleCheck: 'Проверка по модулю',
      startCheck: 'Начать проверку', question: 'Вопрос {n} из {of}', soFar: 'Пока правильно: {n}',
      check: 'Проверить', next: 'Далее', seeScore: 'Мой результат', result: 'Твой результат',
      correct: 'Правильно.', notQuiteChoice: 'Не совсем – правильный ответ отмечен.',
      notQuitePlace: 'Не совсем – жёлтые карточки перенесены на свои места.',
      notQuiteValue: 'Не совсем – зелёная полоса показывает правильные значения.',
      notQuiteMissed: 'Не совсем – пропущенное обведено зелёным.', alsoRight: 'Тоже верно', alsoWrong: 'Тоже ошибка',
      goOn: 'Дальше', decimal: ',',
      teamRole: 'Твоя роль: {role}', teamOne: 'Один ответ на всю команду', handedIn: 'Ответ команды {team} сдал(а): {by}',
      got: 'Правильно: {ok} из {total}.', timeUp: ' Время вышло.',
      passNote: 'Проходной балл {pass} % – {need} из {total} правильно. Это показывает, что повторить. Это не оценка.',
      passed: 'ЗАЧТЕНО', notPassed: 'НЕ ЗАЧТЕНО',
      yourAns: 'Твой ответ', rightAns: 'Правильный ответ', yourOrder: 'Твой порядок', rightOrder: 'Правильный порядок',
      notPlaced: 'не размещено', leftOut: 'здесь лишнее', onPic: 'его место отмечено на рисунке',
      trayEmpty: 'Неразмещённые карточки',
      notRight: 'Неверно.', later: 'Разберём это вместе на разборе.',
      sureAsk: 'Насколько ты уверен?', sure0: 'Угадываю', sure1: 'Довольно уверен', sure2: 'Уверен',
      calib: 'Уверен, но ошибся: {cw} · Уверен и прав: {cr} · Угадал: {g}'
    }
  };
  (function () {
    var k, l = LANG[(D.documentElement.getAttribute('lang') || 'en').slice(0, 2).toLowerCase()] || {}, o = W.GB_ANSWER_TEXT || {};
    for (k in l) { if (l.hasOwnProperty(k)) { T[k] = l[k]; } }
    for (k in o) { if (o.hasOwnProperty(k)) { T[k] = o[k]; } }
  }());
  function say(k, v) {
    return String(T[k]).replace(/\{(\w+)\}/g, function (m, n) { return (v && v[n] !== undefined) ? v[n] : m; });
  }

  /* ---------------------------------------------------------------- the classroom */
  var CR = (function () {
    var sent = false;
    return {
      inFrame: !(window.parent === window),
      stop: function () { sent = true; },            /* the team's answer was handed in from another tablet */
      send: function (r) {
        if (sent) { return; }
        sent = true;
        var msg = { type: 'gb-task-done', code: r.code, title: r.title, ok: r.ok, total: r.total,
          head: r.head, items: r.items, answered: r.answered, of: r.of, timeout: r.timeout === true };
        if (r.detail) { msg.detail = r.detail; }     /* 2.67.0 - each item whole: asked, picked, right, why */
        if (r.group) { msg.group = r.group; msg.groupName = r.groupName; }     /* the trainee's group, on a page that has groups */
        if (TEAM.handsIn()) {                        /* one answer for the team: the classroom records it for every member */
          var t = { scope: 'team', team: TEAM.team.name, by: TEAM.team.me }, k;
          for (k in t) { if (t.hasOwnProperty(k)) { msg[k] = t[k]; } }
        }
        try { W.parent.postMessage(msg, '*'); } catch (e) { /* opened on its own - no classroom to tell */ }
      },
      onTimer: function (fn) {
        W.addEventListener('message', function (e) {
          var d = e && e.data;
          if (!d || typeof d !== 'object' || d.type !== 'gb-timer') { return; }
          var rem = d.remaining;
          if (typeof rem !== 'number' && d.endsAt) { rem = d.endsAt - new Date().getTime(); }
          if (typeof rem === 'number') { fn(rem); }
        }, false);
      }
    };
  }());
  /* ---------------------------------------------------------------- a team task (classroom-system.json team_task) */
  /* <meta name="task-mode" content="team">: the classroom sends the team shortly after the page opens -
     {type: 'gb-team', team: {name, colour, members, me, role}} - and it is shown at the top, as large as the question.
     No team within about 2 seconds: the class has no teams and the task runs as an individual one (it never waits).
     task-scope team: the first tablet of the team to finish hands in the one answer, with scope: 'team' (and team, by);
     when another member's tablet has handed in, the classroom says so - {type: 'gb-team-done', by, team} - and this
     page shows "Handed in by ... for Team A" and sends nothing. task-scope member: everyone answers and reports as
     usual. Any team size; a role never locks anyone out - every member reads and answers the whole task. */
  var TEAM = (function () {
    function meta(n) { var m = D.querySelector('meta[name="' + n + '"]'); return m ? m.getAttribute('content') || '' : ''; }
    var o = { on: meta('task-mode') === 'team', scope: meta('task-scope') === 'member' ? 'member' : 'team',
      team: null, alone: false, done: null, onDone: null };
    o.handsIn = function () { return !!(o.on && o.team && o.scope === 'team'); };
    function show() {
      var bar = D.getElementById('teamBar'), t = o.team;
      if (!bar) { return; }
      D.getElementById('teamName').textContent = String(t.name || '');
      D.getElementById('teamRole').textContent = t.role ? say('teamRole', { role: String(t.role) }) : '';
      D.getElementById('teamNote').textContent = o.scope === 'team' ? say('teamOne') : '';
      if (/^#[0-9a-f]{3,8}$/i.test(t.colour || '')) { bar.style.borderLeftColor = t.colour; }
      bar.removeAttribute('hidden');
    }
    if (o.on) {
      W.addEventListener('message', function (e) {
        var d = e && e.data;
        if (!d || typeof d !== 'object') { return; }
        if (d.type === 'gb-team' && d.team && typeof d.team === 'object') { o.team = d.team; show(); }
        if (d.type === 'gb-team-done' && o.scope === 'team' && !o.done) { o.done = d; if (o.onDone) { o.onDone(d); } }
      }, false);
      setTimeout(function () { if (!o.team) { o.alone = true; } }, 2000);     /* no teams in this class */
    }
    return o;
  }());

  /* the hidden Back link - the Android Back button clicks it; it only steps back, never to an instructor page */
  (function () {
    var back = D.querySelector('.gbt-topback');
    if (!back) { return; }
    back.addEventListener('click', function (e) {
      e.preventDefault();
      try { if (W.history.length > 1) { W.history.back(); } } catch (x) { /* nothing to go back to */ }
    }, false);
  }());

  /* ---------------------------------------------------------------- helpers */
  function $(s, r) { return (r || D).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || D).querySelectorAll(s)); }
  function norm(s) { return String(s).replace(/\s+/g, ' ').replace(/^ | $/g, ''); }
  function txt(el) { return norm(el.textContent); }
  /* through the class attribute, never .className - a drawing's SVG elements have a read-only className */
  function cls(el) { return (el && el.getAttribute && el.getAttribute('class')) || ''; }
  function has(el, c) { return (' ' + cls(el) + ' ').indexOf(' ' + c + ' ') >= 0; }
  function add(el, c) { if (el && !has(el, c)) { el.setAttribute('class', (cls(el) ? cls(el) + ' ' : '') + c); } }
  function del(el, c) {
    if (el && has(el, c)) { el.setAttribute('class', norm((' ' + cls(el) + ' ').replace(' ' + c + ' ', ' '))); }
  }
  function each(list, fn) { for (var i = 0; i < list.length; i++) { fn(list[i], i); } }

  /* FNV-1a over "<screen id>|<text>|<value>" - the same function as the factory's gb_key */
  function imul(a, b) {
    var ah = (a >>> 16) & 0xffff, al = a & 0xffff, bh = (b >>> 16) & 0xffff, bl = b & 0xffff;
    return ((al * bl) + (((ah * bl + al * bh) << 16) >>> 0) | 0);
  }
  function gbKey(id, text, value) {
    var s = unescape(encodeURIComponent(id + '|' + norm(text) + '|' + value)), h = 0x811c9dc5, i;
    for (i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = imul(h, 0x01000193) >>> 0; }
    return ('0000000' + h.toString(16)).slice(-8);
  }
  function keyOf(el) { return (el.getAttribute('data-key') || '').toLowerCase(); }

  /* ---------------------------------------------------------------- page */
  var body = D.body;
  var CODE = body.getAttribute('data-code') || '';
  var TITLE = body.getAttribute('data-title') || '';
  var PASS = parseInt(body.getAttribute('data-pass') || '0', 10);   /* % ; 0 = no pass mark */
  /* 2.60.0 - a graded final (FA, FB; task_pages.py writes data-blind): each answer is recorded and the next question
     opens - no right answer, no verdict, no why, no score so far; only the result screen at the end (L27/L45) */
  var BLIND = body.hasAttribute('data-blind');
  /* 2.74.0 (owner, 2026-10-28: "if it is wrong, it just tells that it is wrong, briefly explaining it, and then in the
     debrief it will be shown, and the instructor together with the students can check it") - data-reveal="debrief":
     a wrong answer is marked wrong with the question's brief reason; the right answer is never shown on the tablet.
     A right answer still shows why. task_pages.py writes it unless the build sheet says "feedback": "now". */
  var LATER = body.getAttribute('data-reveal') === 'debrief';
  var inFrame = CR.inFrame;
  var partEl = $('#partLbl'), gotEl = $('#gotLbl'), barEl = $('#barFill');
  var dock = $('#dock'), go = $('#go');
  var tryScr = $('#tryScr'), introScr = $('#introScr'), resScr = $('#resScr');
  var qs = [], cur = -1, started = false, ended = false, reported = false, okCount = 0;
  var shown = {}, lastTouch = 0;

  /* ---------------------------------------------------------------- the hand that shows a gesture once */
  var handEl = null, ghostEl = null, handTimers = [];
  function later(ms, fn) { handTimers.push(setTimeout(fn, ms)); }
  function killHand() {
    var i;
    for (i = 0; i < handTimers.length; i++) { clearTimeout(handTimers[i]); }
    handTimers = [];
    if (handEl && handEl.parentNode) { handEl.parentNode.removeChild(handEl); }
    if (ghostEl && ghostEl.parentNode) { ghostEl.parentNode.removeChild(ghostEl); }
    handEl = ghostEl = null;
  }
  function centre(el) { var r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height }; }
  function put(el, x, y) { el.style.transform = 'translate(' + Math.round(x) + 'px,' + Math.round(y) + 'px)'; }
  function makeHand() {
    var h = D.createElement('div');
    h.className = 'hand';
    h.innerHTML = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M18 24V10a3 3 0 0 1 6 0v12l11 3a4 4 0 0 1 3 4l-2 11a4 4 0 0 1-4 3H22a4 4 0 0 1-3-1L9 31a3 3 0 0 1 4-4l5 4z" fill="#fff" stroke="#0A2463" stroke-width="2.4" stroke-linejoin="round"/></svg>';
    D.body.appendChild(h);
    return h;
  }
  function ripple(x, y) {
    var r = D.createElement('i');
    r.className = 'rip';
    r.style.left = x + 'px';
    r.style.top = y + 'px';
    D.body.appendChild(r);
    setTimeout(function () { if (r.parentNode) { r.parentNode.removeChild(r); } }, 700);
  }
  /* the fingertip sits at (24, 8) of the 56 px hand */
  function demoTap(pt) {
    killHand();
    handEl = makeHand();
    put(handEl, pt.x - 26, pt.y - 9);
    handEl.style.opacity = '1';
    later(450, function () { add(handEl, 'press'); ripple(pt.x, pt.y); });
    later(850, function () { del(handEl, 'press'); });
    later(1250, function () { if (handEl) { handEl.style.opacity = '0'; } });
    later(1700, killHand);
  }
  function demoDrag(a, b) {
    killHand();
    handEl = makeHand();
    ghostEl = D.createElement('div');
    ghostEl.className = 'dghost';
    var gw = Math.min(a.w, 260), gh = Math.min(a.h, 62);
    ghostEl.style.width = gw + 'px';
    ghostEl.style.height = gh + 'px';
    D.body.appendChild(ghostEl);
    put(ghostEl, a.x - gw / 2, a.y - gh / 2);
    put(handEl, a.x - 26, a.y - 9);
    handEl.style.opacity = '1';
    later(450, function () { add(handEl, 'press'); ghostEl.style.opacity = '.9'; });
    later(800, function () {
      put(ghostEl, b.x - gw / 2, b.y - gh / 2);
      put(handEl, b.x - 26, b.y - 9);
    });
    later(1850, function () { del(handEl, 'press'); ghostEl.style.opacity = '0'; });
    later(2250, function () { if (handEl) { handEl.style.opacity = '0'; } });
    later(2700, killHand);
  }
  D.addEventListener('touchstart', killHand, false);
  D.addEventListener('mousedown', killHand, false);

  /* ---------------------------------------------------------------- drag and drop */
  function pop(el) {
    add(el, 'snap');
    setTimeout(function () { del(el, 'snap'); }, 320);
  }
  function select(q, chip) {
    each(q.chips, function (c) { del(c, 'sel'); });
    q.sel = chip || null;
    if (chip) { add(chip, 'sel'); add(q.sec, 'armed'); } else { del(q.sec, 'armed'); }
  }
  function moveChip(q, chip, zone) {
    if (zone === chip.parentNode) { return; }
    if (zone.getAttribute('data-cap') === '1') {
      var occ = $('.chip', zone);
      if (occ && occ !== chip) { q.tray.appendChild(occ); pop(occ); }
    }
    zone.appendChild(chip);
    pop(chip);
    if (q.onchange) { q.onchange(); }
  }
  function zoneAt(q, x, y) {
    var el = D.elementFromPoint(x, y), z = null;
    while (el && el !== q.sec && el !== D.body) {
      if (el.nodeType === 1 && (has(el, 'zone') || has(el, 'tray'))) { z = el; break; }
      el = el.parentNode;
    }
    return z;
  }
  function attachDrag(q, chip) {
    var st = null;
    function pos(e) {
      var t = (e.changedTouches && e.changedTouches[0]) || (e.touches && e.touches[0]) || e;
      return { x: t.clientX, y: t.clientY };
    }
    function clean() {
      if (st && st.ghost && st.ghost.parentNode) { st.ghost.parentNode.removeChild(st.ghost); }
      del(chip, 'lifted');
      each(q.zones, function (z) { del(z, 'over'); });
      if (q.tray) { del(q.tray, 'over'); }
      D.removeEventListener('mousemove', onMove, false);
      D.removeEventListener('mouseup', onUp, false);
      st = null;
    }
    function tap() {
      if (q.sel === chip) { select(q, null); return; }
      var par = chip.parentNode;
      if (q.sel && has(par, 'zone')) { moveChip(q, q.sel, par); select(q, null); return; }
      select(q, chip);
    }
    function onMove(e) {
      if (!st) { return; }
      var p = pos(e), dx = p.x - st.x, dy = p.y - st.y, z;
      if (!st.drag) {
        if (dx * dx + dy * dy < 64) { return; }
        st.drag = true;
        var r = chip.getBoundingClientRect();
        st.ox = st.x - r.left; st.oy = st.y - r.top;
        st.ghost = chip.cloneNode(true);
        st.ghost.removeAttribute('data-key');
        st.ghost.removeAttribute('data-script-field');
        st.ghost.className = 'chip ghost';
        st.ghost.style.width = r.width + 'px';
        D.body.appendChild(st.ghost);
        add(chip, 'lifted');
        select(q, null);
      }
      if (e.cancelable && e.type === 'mousemove') { e.preventDefault(); }
      st.ghost.style.left = (p.x - st.ox) + 'px';
      st.ghost.style.top = (p.y - st.oy) + 'px';
      z = zoneAt(q, p.x, p.y);
      each(q.zones, function (zz) { del(zz, 'over'); });
      del(q.tray, 'over');
      if (z) { add(z, 'over'); }
    }
    function onUp(e) {
      if (!st) { return; }
      var p = pos(e), z;
      if (!st.drag) { clean(); tap(); return; }
      z = zoneAt(q, p.x, p.y);
      clean();
      if (z) { moveChip(q, chip, z); }
    }
    function onTouchEnd(e) { if (e.cancelable) { e.preventDefault(); } onUp(e); }
    function begin(e, isTouch) {
      if (q.locked || st) { return; }
      var p = pos(e);
      st = { x: p.x, y: p.y, drag: false, ghost: null, ox: 0, oy: 0 };
      if (!isTouch) {
        D.addEventListener('mousemove', onMove, false);
        D.addEventListener('mouseup', onUp, false);
      }
    }
    chip.addEventListener('touchstart', function (e) {
      lastTouch = new Date().getTime();
      if (e.cancelable) { e.preventDefault(); }
      if (q.locked && q.tapLocked) { q.tapLocked(chip); return; }     /* a placed card tapped as an answer (stop) */
      begin(e, true);
    }, false);
    chip.addEventListener('touchmove', onMove, false);
    chip.addEventListener('touchend', onTouchEnd, false);
    chip.addEventListener('touchcancel', function () { clean(); }, false);
    chip.addEventListener('mousedown', function (e) {
      if (e.button !== 0 || new Date().getTime() - lastTouch < 700) { return; }
      if (q.locked && q.tapLocked) { q.tapLocked(chip); return; }
      begin(e, false);
      e.preventDefault();
    }, false);
    chip.addEventListener('click', function (e) { e.stopPropagation(); }, false);
  }
  function bindPlacement(q) {
    each(q.chips, function (c) { attachDrag(q, c); });
    each(q.zones.concat(q.tray ? [q.tray] : []), function (z) {
      z.addEventListener('click', function () {
        if (q.locked || !q.sel) { return; }
        moveChip(q, q.sel, z);
        select(q, null);
      }, false);
    });
  }
  function placed(g) { var n = 0; each(g.chips, function (c) { if (c.parentNode !== g.tray) { n++; } }); return n; }
  function slotsFull(g) { var n = 0; each(g.zones, function (z) { if ($('.chip', z)) { n++; } }); return n === g.zones.length; }
  function zoneValue(z) { return z ? norm(z.getAttribute('data-val') || '') : ''; }
  /* a card's place: data-place when the card also says right or wrong in data-key (build the plan, the incident) */
  function placeKey(c) { return (c.getAttribute('data-place') || c.getAttribute('data-key') || '').toLowerCase(); }
  function belongs(g, c) { return keyOf(c) === gbKey(g.id, txt(c), 1); }
  function chipGood(g, c) {
    var z = c.parentNode;
    if (z === g.tray) { return g.need === 'slots' && !belongs(g, c); }     /* a card that does not belong stays out */
    return has(z, 'zone') && gbKey(g.id, txt(c), zoneValue(z)) === placeKey(c);
  }
  function rightZone(g, c) {
    var i;
    for (i = 0; i < g.zones.length; i++) {
      if (gbKey(g.id, txt(c), zoneValue(g.zones[i])) === placeKey(c)) { return g.zones[i]; }
    }
    return null;
  }

  /* ---------------------------------------------------------------- questions */
  /* the element whose words and key an item stands for: itself, or (the faulty part's "This is the fault"
     button) the keyed element beside it */
  function keyEl(it) { return it.hasAttribute('data-key') ? it : ($('[data-key]', it.parentNode) || it); }
  function itemRight(g, it) { var k = keyEl(it); return keyOf(k) === gbKey(g.id, txt(k), g.val); }

  function mkChoose(q, box, multi, val, items) {
    var g = { type: 'choose', q: q, id: q.id, box: box, multi: multi, val: val, picked: [], locked: false,
      items: items || $$('.opt, .hot', box) };
    if (!items) { each(g.items, function (it) { it.addEventListener('click', function () { pick(g, it); }, false); }); }
    g.picked = g.items.filter(function (o) { return has(o, 'sel'); });      /* a panel control already in a position */
    return g;
  }
  /* operate the panel: the control's little figure-kit drawing follows the position chosen */
  function kitSet(box, v) {
    var s = $('svg.csym', box), f = s && s.__kit;
    del(box, 'unset');
    if (f && f.parts.c) { f.set(f.parts.c, parseFloat(v)); }
  }
  function pick(g, it) {
    if (g.locked) { return; }
    if (g.multi) {
      if (has(it, 'sel')) { del(it, 'sel'); } else { add(it, 'sel'); }
      g.picked = g.items.filter(function (o) { return has(o, 'sel'); });
    } else {
      each(g.items, function (o) { del(o, 'sel'); });
      add(it, 'sel');
      g.picked = [it];
    }
    g.q.touched = true;
    if (g.onpick) { g.onpick(it); }
    if (it.hasAttribute('data-kv')) { kitSet(g.box, it.getAttribute('data-kv')); }
    syncFor(g.q.sec);
    refresh();
  }
  /* compare: the figures of a column show what its name button shows - chosen, right, wrong */
  function syncFor(root) {
    each($$('.cmp [data-for]', root), function (c) {      /* only the compare table - a drawing may use data-for too */
      var it = D.getElementById(c.getAttribute('data-for'));
      each(['sel', 'right', 'wrong', 'dim'], function (k) { if (it && has(it, k)) { add(c, k); } else { del(c, k); } });
    });
  }
  function mkPlace(q, part) {
    var g = { type: 'place', q: q, id: q.id, sec: part, chips: $$('.chip', part), zones: $$('.zone', part),
      tray: $('.tray', part), need: part.getAttribute('data-need') || 'all', locked: false, sel: null };
    g.onchange = function () { q.touched = true; refresh(); };
    if (g.tray) { g.tray.setAttribute('data-empty', say('trayEmpty')); }       /* 2.63.2: the empty bank says what it is (CSS) */
    bindPlacement(g);
    return g;
  }

  /* fill the table (fill_matrix, 2.109.0): tap a value in the palette, then tap cells to put it there (tap a cell that already
     holds it to clear it); with no value held a tap on a cell steps it through the values and back to empty. Every cell
     is a .mxc with data-at="row | column" and data-key = gbKey(id, data-at, its right value) - the grid is never in the
     page, and a cell is right when the key of its words and what it holds is its own. The palette is .mxv buttons. */
  function cellVal(c) { return c.getAttribute('data-v') || ''; }
  function cellSet(c, v) {
    var t = $('.mxt', c);
    c.setAttribute('data-v', v);
    if (t) { t.textContent = v; }
    if (v) { add(c, 'filled'); } else { del(c, 'filled'); }
    c.setAttribute('aria-label', c.getAttribute('data-at').replace(' | ', ', ') + ': ' + (v || '-'));
  }
  function cellRight(g, c) { return !!cellVal(c) && keyOf(c) === gbKey(g.id, c.getAttribute('data-at'), cellVal(c)); }
  function cellRightVal(g, c) {
    var i;
    for (i = 0; i < g.names.length; i++) { if (gbKey(g.id, c.getAttribute('data-at'), g.names[i]) === keyOf(c)) { return g.names[i]; } }
    return '';
  }
  function mkMatrix(q, part) {
    var g = { type: 'matrix', q: q, id: q.id, sec: part, cells: $$('.mxc', part), vals: $$('.mxv', part), hold: null, locked: false };
    g.names = g.vals.map(txt);
    function hold(b) {
      each(g.vals, function (x) { del(x, 'sel'); });
      g.hold = b || null;
      if (b) { add(b, 'sel'); }
    }
    g.drop = function () { hold(null); };
    each(g.vals, function (b) {
      b.addEventListener('click', function () { if (!g.locked) { hold(g.hold === b ? null : b); } }, false);
    });
    each(g.cells, function (c) {
      cellSet(c, '');
      c.addEventListener('click', function () {
        if (g.locked) { return; }
        var cur = cellVal(c), i;
        if (g.hold) { cellSet(c, cur === txt(g.hold) ? '' : txt(g.hold)); }
        else { i = g.names.indexOf(cur); cellSet(c, i + 1 < g.names.length ? g.names[i + 1] : ''); }
        pop(c);
        q.touched = true;
        refresh();
      }, false);
    });
    return g;
  }

  /* set the value: drag along the track, tap it, or step with - and + ; the number is shown large */
  function mkDial(q, el) {
    var g = { type: 'dial', q: q, id: q.id, el: el, k: -1, locked: false };
    var lo = parseFloat(el.getAttribute('data-lo')), hi = parseFloat(el.getAttribute('data-hi'));
    var step = parseFloat(el.getAttribute('data-step')), dec = parseInt(el.getAttribute('data-dec') || '0', 10);
    var S = Math.pow(10, dec), LO = Math.round(lo * S), ST = Math.round(step * S), n = Math.round((hi - lo) / step);
    var track = $('.dial-track', el), thumb = $('.dial-thumb', el), fill = $('.dial-fill', el), out = $('.dial-val', el);
    var drag = false;
    g.unit = el.getAttribute('data-unit') || '';
    g.keys = keyOf(el).split(/\s+/);
    g.n = n;
    g.thumb = thumb;
    g.track = track;
    g.at = function (k) { return ((LO + k * ST) / S).toFixed(dec); };
    g.good = function (k) { return g.keys.indexOf(gbKey(g.id, g.unit, g.at(k))) >= 0; };
    g.shown = function (k) { return g.at(k).replace('-', '−').replace('.', T.decimal); };
    var knob = $('.dial-knob', el);
    g.paint = function () {
      var p = 100 * Math.max(g.k, 0) / n;
      thumb.style.left = p + '%';
      fill.style.width = p + '%';
      if (knob) { knob.style.setProperty('--turn', (-135 + 2.7 * p) + 'deg'); }     /* the knob turns with the value */
      out.textContent = g.k < 0 ? '–' : g.shown(g.k);
    };
    g.set = function (k) {
      if (g.locked) { return; }
      g.k = Math.max(0, Math.min(n, k));
      q.touched = true;
      g.paint();
      refresh();
    };
    function at(e) {
      var t = (e.changedTouches && e.changedTouches[0]) || (e.touches && e.touches[0]) || e, r = track.getBoundingClientRect();
      return Math.round((t.clientX - r.left) / r.width * n);
    }
    track.addEventListener('touchstart', function (e) {
      if (g.locked) { return; }
      lastTouch = new Date().getTime();
      if (e.cancelable) { e.preventDefault(); }
      drag = true;
      g.set(at(e));
    }, false);
    track.addEventListener('touchmove', function (e) { if (drag) { if (e.cancelable) { e.preventDefault(); } g.set(at(e)); } }, false);
    track.addEventListener('touchend', function () { drag = false; }, false);
    track.addEventListener('mousedown', function (e) {
      if (g.locked || e.button !== 0 || new Date().getTime() - lastTouch < 700) { return; }
      drag = true;
      g.set(at(e));
      e.preventDefault();
    }, false);
    D.addEventListener('mousemove', function (e) { if (drag) { g.set(at(e)); } }, false);
    D.addEventListener('mouseup', function () { drag = false; }, false);
    /* the knob: turned with a finger round its middle, from -135 to +135 degrees over the range */
    if (knob) {
      var turning = false;
      var turn = function (e) {
        var r = knob.getBoundingClientRect(), x = e.clientX - (r.left + r.width / 2), y = e.clientY - (r.top + r.height / 2);
        var deg = Math.atan2(x, -y) * 180 / Math.PI;
        g.set(Math.round((Math.max(-135, Math.min(135, deg)) + 135) / 270 * n));
      };
      knob.addEventListener('pointerdown', function (e) {
        if (g.locked) { return; }
        turning = true;
        if (knob.setPointerCapture) { knob.setPointerCapture(e.pointerId); }
        turn(e);
        e.preventDefault();
      }, false);
      knob.addEventListener('pointermove', function (e) { if (turning) { turn(e); } }, false);
      knob.addEventListener('pointerup', function () { turning = false; }, false);
      knob.addEventListener('pointercancel', function () { turning = false; }, false);
    }
    $('.dial-minus', el).addEventListener('click', function () { g.set(Math.max(g.k, 0) - 1); }, false);
    $('.dial-plus', el).addEventListener('click', function () { g.set(Math.max(g.k, 0) + 1); }, false);
    g.paint();
    return g;
  }

  /* complete the sentence: the gap tapped (or the first empty one) shows its choices; a choice fills the gap */
  function wireGaps(p) {
    var gaps = $$('.gap', p.el);
    if (!gaps.length) { return; }
    function act(i) {
      each(gaps, function (x, j) { if (j === i) { add(x, 'act'); } else { del(x, 'act'); } });
      each(p.groups, function (g, j) { if (j === i) { add(g.box, 'act'); } else { del(g.box, 'act'); } });
    }
    each(gaps, function (x, i) {
      x.addEventListener('click', function () { if (p.groups[i] && !p.groups[i].locked) { act(i); } }, false);
    });
    each(p.groups, function (g, i) {
      g.gap = gaps[i];
      g.onpick = function (it) {
        var j, nx = -1;
        gaps[i].textContent = txt(it);
        add(gaps[i], 'full');
        for (j = 1; j <= gaps.length && nx < 0; j++) { if (!p.groups[(i + j) % gaps.length].picked.length) { nx = (i + j) % gaps.length; } }
        if (nx >= 0) { act(nx); }
      };
    });
    act(0);
  }

  function mkPart(q, el, i) {
    var p = { q: q, el: el, i: i, kind: el.getAttribute('data-kind') || '', groups: [], done: false, ok: false };
    if (p.kind === 'stop') { return p; }                   /* its cards are the part's before it - made when it opens */
    var cgs = $$('.cg', el);
    if (cgs.length) {
      each(cgs, function (b) { p.groups.push(mkChoose(q, b, b.getAttribute('data-multi') === '1', b.getAttribute('data-val') || '1')); });
    } else if ($('.opt, .hot', el)) {
      p.groups.push(mkChoose(q, el, q.multi || el.getAttribute('data-multi') === '1', '1'));
    }
    if ($('.chip', el)) { p.groups.push(mkPlace(q, el)); }
    if ($('.mx', el)) { p.groups.push(mkMatrix(q, el)); }
    each($$('.dial', el), function (d) { p.groups.push(mkDial(q, d)); });
    each($$('.lab[data-lab]', el), function (l) { var g = mkLab(q, l, p); if (g) { p.groups.push(g); } });
    /* compare: a figure in a column chooses that column */
    each($$('.cmp [data-for]', el), function (c) {
      c.addEventListener('click', function () { var it = D.getElementById(c.getAttribute('data-for')); if (it) { it.click(); } }, false);
    });
    /* find the fault: tap a part to check it - it turns over and stays turned over; checking is never wrong */
    each($$('.ff-look', el), function (b) {
      b.addEventListener('click', function () { add(b.parentNode, 'seen'); q.touched = true; }, false);
    });
    wireGaps(p);
    return p;
  }
  /* 2.74.0 - an interactive task type of gb_interact.js (a 3D model, a line-up, a calculator, a swipe deck ...): the
     part's group is that type's own object, and it answers the engine's questions - answered(), touched(), right(),
     show(ok, later), said() {a, c}, lock(), word() (what the dock says for it). Its answers are keys, like every other. */
  function mkLab(q, el, p) {
    var make = W.GB_LAB && W.GB_LAB[el.getAttribute('data-lab')];
    if (!make) { return null; }
    var g = { type: 'lab', q: q, id: q.id, el: el, locked: false };
    g.impl = make(el, { id: q.id, key: gbKey, say: say, later: LATER, blind: BLIND,
      lang: (D.documentElement.getAttribute('lang') || 'en').slice(0, 2).toLowerCase(),
      changed: function () { q.touched = true; refresh(); },
      check: function () { if (qs[cur] === q && q.parts[q.k] === p && !p.done && hasAnswer(p)) { check(); } } });
    return g;
  }
  /* rebuild the incident, part two: the cards in their places are tapped to say where it should have stopped */
  function mkStop(q, before) {
    var place = null, g;
    each(before.groups, function (x) { if (x.type === 'place') { place = x; } });
    g = mkChoose(q, before.el, false, '1', place ? place.chips : []);
    g.rightCls = 'stopat';
    if (place) { place.tapLocked = function (chip) { pick(g, chip); }; }
    each(g.items, function (c) {
      c.addEventListener('click', function () { if (!place || place.locked) { pick(g, c); } }, false);
    });
    return g;
  }

  function mkQ(sec) {
    var q = { sec: sec, id: sec.getAttribute('data-script'), mech: sec.getAttribute('data-mech'),
      multi: sec.getAttribute('data-multi') === '1', done: false, ok: false, touched: false, k: 0, parts: [] };
    var ps = $$('.part', sec);
    q.text = txt($('[data-script-field="question"]', sec));
    q.why = $('.why', sec);
    q.vd = $('.vd', sec);
    q.brief = $('.why .brief', sec);
    q.sure = $('.sure', sec);              /* 2.74.0 - "how sure are you?" after the answer (the script's "confidence": true) */
    q.sureV = -1;
    if (q.sure) {
      each($$('button', q.sure), function (b) {
        b.addEventListener('click', function () {
          if (q.done || has(q.sure, 'locked')) { return; }
          each($$('button', q.sure), function (x) { del(x, 'sel'); });
          add(b, 'sel'); q.sureV = parseInt(b.getAttribute('data-v'), 10); q.touched = true; refresh();
        }, false);
      });
    }
    each(ps.length ? ps : [sec], function (el, i) { q.parts.push(mkPart(q, el, i)); });
    if (ps.length) { add(ps[0], 'on'); }
    return q;
  }
  function groupAnswered(g) {
    if (g.type === 'lab') { return !!g.impl.answered(); }
    if (g.type === 'choose') { return g.picked.length > 0; }
    if (g.type === 'dial') { return g.k >= 0; }
    if (g.type === 'matrix') { return g.cells.every(function (c) { return !!cellVal(c); }); }
    return g.need === 'slots' ? slotsFull(g) : placed(g) === g.chips.length;
  }
  function groupTouched(g) {
    if (g.type === 'lab') { return !!(g.impl.touched ? g.impl.touched() : g.impl.answered()); }
    if (g.type === 'choose') { return g.picked.length > 0; }
    if (g.type === 'dial') { return g.k >= 0; }
    if (g.type === 'matrix') { return g.cells.some(function (c) { return !!cellVal(c); }); }
    return placed(g) > 0;
  }
  function hasAnswer(p) {
    var ok = p.groups.length > 0;
    each(p.groups, function (g) { if (!groupAnswered(g)) { ok = false; } });
    if (p.q.sure && p === p.q.parts[p.q.parts.length - 1] && p.q.sureV < 0) { ok = false; }    /* how sure: on its last part */
    return ok;
  }
  function anyAnswer(p) {
    var any = false;
    each(p.groups, function (g) { if (groupTouched(g)) { any = true; } });
    return any;
  }
  function gradeGroup(g) {
    var ok = true;
    if (g.type === 'lab') { return !!g.impl.right(); }
    if (g.type === 'choose') {
      each(g.items, function (it) { if (has(it, 'sel') !== itemRight(g, it)) { ok = false; } });
      return ok && g.picked.length > 0;
    }
    if (g.type === 'dial') { return g.k >= 0 && g.good(g.k); }
    if (g.type === 'matrix') { return g.cells.every(function (c) { return cellRight(g, c); }); }
    each(g.chips, function (c) { if (!chipGood(g, c)) { ok = false; } });
    return ok;
  }
  function grade(p) {
    var ok = p.groups.length > 0;
    each(p.groups, function (g) { if (!gradeGroup(g)) { ok = false; } });
    return ok;
  }
  function lock(p) {
    add(p.el, 'locked');
    each(p.groups, function (g) { g.locked = true; if (g.type === 'place') { select(g, null); } if (g.type === 'matrix') { g.drop(); } if (g.type === 'lab' && g.impl.lock) { g.impl.lock(); } });
    if (p.q.sure && p === p.q.parts[p.q.parts.length - 1]) { add(p.q.sure, 'locked'); }
  }
  function revealGroup(g, ok) {
    var bad = [], lo = -1, hi = -1, k, band;
    if (g.type === 'lab') { g.impl.show(ok, LATER); return; }
    if (LATER && !ok) {                                  /* 2.74.0 - what was wrong is marked; the right answer is not shown */
      if (g.type === 'choose') {
        each(g.picked, function (it) { if (!itemRight(g, it)) { add(it, 'wrong'); add(it, 'shake'); } });
        if (g.gap) { add(g.gap, 'wrong'); del(g.gap, 'act'); del(g.box, 'act'); }
      } else if (g.type === 'dial') {
        add(g.el, 'wrong');
      } else if (g.type === 'matrix') {
        each(g.cells, function (c) { if (!cellRight(g, c)) { add(c, 'wrong'); } });
      } else {
        each(g.chips, function (c) { if (!chipGood(g, c)) { add(c, 'wrong'); } });
      }
      return;
    }
    if (g.type === 'choose') {
      each(g.items, function (it) {
        /* choose all that are right: a right one the trainee did not choose is shown as one ("Also right"), outlined -
           never ticked as if it had been chosen (2.46.0; course-task-ux §0.5: a tick is what the trainee did right) */
        if (itemRight(g, it) && g.multi && !has(it, 'sel')) {
          add(it, 'missed');
          it.setAttribute('data-miss', say(g.q.mech === 'spot_the_error' ? 'alsoWrong' : 'alsoRight'));
        }
        else if (itemRight(g, it)) { add(it, g.rightCls || 'right'); }
        else if (has(it, 'sel')) { add(it, 'wrong'); }
        else if (has(it, 'opt')) { add(it, 'dim'); }
      });
      if (!ok) { each(g.picked, function (it) { if (!itemRight(g, it)) { add(it, 'shake'); } }); }
      if (g.gap) {                                       /* the gap shows the right words: green, or amber when moved */
        each(g.items, function (it) { if (itemRight(g, it)) { g.gap.textContent = txt(it); } });
        add(g.gap, ok ? 'right' : 'fixed');
        del(g.gap, 'act');
        del(g.box, 'act');
      }
    } else if (g.type === 'dial') {
      for (k = 0; k <= g.n; k++) { if (g.good(k)) { if (lo < 0) { lo = k; } hi = k; } }
      band = $('.dial-band', g.el);
      if (band && lo >= 0) {
        band.style.left = (100 * Math.max(lo - 0.5, 0) / g.n) + '%';
        band.style.width = (100 * (Math.min(hi + 0.5, g.n) - Math.max(lo - 0.5, 0)) / g.n) + '%';
      }
      add(g.el, ok ? 'right' : 'wrong');
    } else if (g.type === 'matrix') {
      /* a right cell is locked green; a wrong one is marked (red edge, what was put there struck through) and shows the right value in amber */
      each(g.cells, function (c) {
        var was = cellVal(c), v;
        if (cellRight(g, c)) { add(c, 'right'); return; }
        v = cellRightVal(g, c);
        c.setAttribute('data-was', was || '–');
        add(c, 'wrong'); add(c, 'fixed'); add(c, 'shake');
        if (v) { cellSet(c, v); }
      });
    } else {
      each(g.chips, function (c) {
        if (chipGood(g, c)) { add(c, c.parentNode === g.tray ? 'out' : 'right'); } else { bad.push(c); }
      });
      each(bad, function (c) { g.tray.appendChild(c); });      /* lift the wrong ones out first */
      each(bad, function (c) {
        var z = rightZone(g, c);
        add(c, 'fixed');
        (z || g.tray).appendChild(c);
      });
    }
  }
  function reveal(p, ok) {
    /* a two-half answer (what you do + why): each half shows the trainee's own pick with its own verdict, right or wrong -
       never one half marked and the other blank (the right answer of a wrong half is still held for the debrief) */
    each(p.groups, function (g) { revealGroup(g, gradeGroup(g)); });
    each($$('.tray', p.el), function (t) { if (!$('.chip', t)) { add(t, 'spent'); } });    /* 2.63.2: an emptied bank goes (CSS) */
    each($$('.ffc', p.el), function (c) { add(c, 'seen'); });       /* every part's reading, once it is answered */
    add(p.el, 'checked');
    syncFor(p.el);
    if (p.q.parts.length > 1) { add(p.el, ok ? 'good' : 'bad'); }
  }
  /* 2.63.2 (Aleksis, 2026-10-22: "for the checks you should be able to see your wrong answers and the reordered to
     correct ones") - what a wrong part's trainee did and what was right, read at Check before the reveal moves the
     cards, for the result screen's list. Worked out from the keys after the answer, so the answers are still never
     readable in the page. A blind final takes none (L27). */
  function nameOf(el) { return el ? txt(el) || el.getAttribute('aria-label') || el.getAttribute('title') || '' : ''; }
  function zoneName(z) {
    var row = z && z.parentNode, n = row && ($('.name', row) || $('.gname', row));
    return n && n.parentNode === row ? txt(n) : '';
  }
  function snap(p) {
    var out = [];
    each(p.groups, function (g) {
      if (gradeGroup(g)) { return; }
      if (g.type === 'lab') {
        var s = g.impl.said ? g.impl.said() : { a: '', c: '' };
        out.push({ k: 'pick', mine: [s.a || '–'], right: [s.c || ''] });
      } else if (g.type === 'choose') {
        out.push({ k: 'pick', mine: g.picked.map(function (it) { return nameOf(keyEl(it)); }),
          right: g.items.filter(function (it) { return itemRight(g, it); }).map(function (it) { return nameOf(keyEl(it)); }) });
      } else if (g.type === 'dial') {
        var good = [], k;
        for (k = 0; k <= g.n; k++) { if (g.good(k)) { good.push(g.shown(k)); } }
        out.push({ k: 'pick', mine: [g.k >= 0 ? g.shown(g.k) + ' ' + g.unit : ''],
          right: [good.length > 1 ? good[0] + ' – ' + good[good.length - 1] + ' ' + g.unit : (good[0] || '') + ' ' + g.unit] });
      } else if (g.type === 'matrix') {
        /* fill the table: each cell not right - where (row, column), what the trainee put, what was right */
        var mx = [], rx = [];
        each(g.cells, function (c) {
          if (cellRight(g, c)) { return; }
          var at = c.getAttribute('data-at').replace(' | ', ' / ');
          mx.push(at + ': ' + cellVal(c)); rx.push(at + ': ' + cellRightVal(g, c));
        });
        out.push({ k: 'pick', mine: mx, right: rx });
      } else if (g.type === 'place' && $('.rows.order', g.sec)) {
        /* put in order: the trainee's order beside the right one, the cards that moved marked */
        var mine = g.zones.map(function (z) { var c = $('.chip', z); return c ? txt(c) : ''; }), right = [];
        each(g.chips, function (c) {
          var z = rightZone(g, c), i = z ? g.zones.indexOf(z) : -1;
          if (i >= 0) { right[i] = txt(c); }
        });
        out.push({ k: 'order', mine: mine, right: right });
      } else {
        /* match, sort, label: each card not where it belongs - where the trainee put it, where it goes */
        each(g.chips, function (c) {
          if (chipGood(g, c)) { return; }
          var z = rightZone(g, c), at = c.parentNode === g.tray ? say('notPlaced') : zoneName(c.parentNode) || say('somePlace');
          out.push({ k: 'pair', card: txt(c), mine: at, right: z ? zoneName(z) || say('onPic') : say('leftOut') });
        });
      }
    });
    return out;
  }
  /* elaborated feedback: under the answer, why each wrong choice the trainee made is wrong - an option or a tap area
     marked wrong, a card put in the wrong place - found by the words the choice shows (task_pages.py q_why) */
  function wrongWhy(q) {
    var box = $('.wfb', q.why), fb = {}, n = 0;
    if (!box) { return; }
    each($$('li[data-for]', box), function (li) { del(li, 'on'); fb[norm(li.getAttribute('data-for')).toLowerCase()] = li; });
    if (!q.ok) {
      each($$('.wrong, .fixed', q.sec), function (el) {
        if (q.why.contains(el)) { return; }
        var li = fb[txt(el).toLowerCase()];
        if (li && !has(li, 'on')) { add(li, 'on'); n++; }
      });
    }
    if (n) { add(box, 'on'); } else { del(box, 'on'); }
  }
  function verdict(q) {
    var kind = 'notQuiteChoice';
    each(q.parts, function (p) {
      each(p.groups, function (g) {
        if (g.type === 'place' && kind === 'notQuiteChoice') { kind = 'notQuitePlace'; }
        if (g.type === 'dial') { kind = 'notQuiteValue'; }
        if (g.type === 'matrix') { kind = 'notQuiteGrid'; }
      });
    });
    if (kind === 'notQuiteChoice' && $('.missed', q.sec)) { kind = 'notQuiteMissed'; }
    if (q.vd) { q.vd.textContent = q.ok ? say('correct') : say(LATER ? 'notRight' : kind); }
    if (LATER && q.why) {                                /* wrong: the brief reason and "in the debrief"; right: why */
      var fb = $('[data-script-field="feedback"]', q.why), lt = $('.later', q.why);
      if (fb) { fb.style.display = q.ok ? '' : 'none'; }
      if (q.brief) { q.brief.style.display = q.ok ? 'none' : 'block'; }
      if (!q.ok && !lt) { lt = D.createElement('p'); lt.className = 'later'; q.why.appendChild(lt); }
      if (lt) { lt.textContent = q.ok ? '' : say('later'); }
    }
    if (q.why) { wrongWhy(q); }
    if (q.why) {
      add(q.why, 'on'); add(q.why, q.ok ? 'good' : 'bad');
      /* above the dock, not under it - and a question of several parts keeps its last part's own label in view */
      /* 2.125.1 - spot the error: the verdict goes above the document, so the verdict and the first lines are seen
         together after Check (PM walk review: either the first line went under the heading or the verdict under the dock) */
      /* the same for sorting into bins: the board is taller than the screen once checked (PM M01 q05) */
      var cg = q.mech === 'spot_the_error' ? $('.cg', q.sec) : q.mech === 'categorise' ? $('.tray', q.sec) : null;
      if (cg && cg.parentNode === q.sec && q.why.parentNode === q.sec) { q.sec.insertBefore(q.why, cg); add(q.why, 'above'); }
      /* 2.134.1 - a sorting board's tray is empty once every card is placed: it folds away after Check, so its room goes
         to the groups (IT course walk: the last group sat under the Next bar on every sort-into-groups page) */
      var tray = q.mech === 'categorise' ? $('.tray', q.sec) : null;
      if (tray && !$('.chip', tray)) { add(tray, 'spent'); }
      if (q.parts.length > 1) { settle(q.why, q.parts[q.k].el); }
      else if (has(q.why, 'above')) {
        /* the verdict above the board: scroll down as far as keeps the verdict under the top bar, so as much of the board
           as fits - its last group or line too, where it fits - sits above the dock, not under it */
        var end = q.mech === 'categorise' ? $('.grps', q.sec) : cg;
        /* 2.138.0 - and when the question's heading too fits above the dock with the board, the heading stays in sight:
           the page was scrolled to the verdict and cut the heading under the top bar (IT course M02 check m02 / m06) */
        var hd = $('.q', q.sec), bd = band(), from = q.why;
        if (hd && end && end.getBoundingClientRect().bottom - hd.getBoundingClientRect().top <= bd.bot - bd.top) { from = hd; }
        bring(end || q.why, from);
      } else { bring(q.why, null); }
    }
  }
  /* bring an element into the band between the top bar and the dock (2.46.0). The top bar is sticky: scrollIntoView
     left a scenario's "Step 2 of 3" under it. Scrolled down only as far as keeps `from` (default: the element itself)
     below the top bar - when both do not fit, the top wins. */
  function band() {
    var top = 8, bot = (W.innerHeight || D.documentElement.clientHeight) - 8, bar = $('.state'), team = $('#teamBar');
    if (bar) { top = Math.max(top, bar.getBoundingClientRect().bottom + 8); }
    if (team && !team.hasAttribute('hidden')) { top = Math.max(top, team.getBoundingClientRect().bottom + 8); }
    /* 2.125.1 - a question heading that sticks under the bar (spot the error) covers what scrolls under it too (PM M02
       q06 / m06: after Check the first line sat under the heading) */
    each(D.querySelectorAll('.scr .q'), function (h) {
      if (!h.offsetParent || !W.getComputedStyle || W.getComputedStyle(h).position !== 'sticky') { return; }
      var r = h.getBoundingClientRect();
      if (r.bottom > 0 && r.top < bot) { top = Math.max(top, r.bottom + 8); }
    });
    if (dock && !has(dock, 'off')) { bot = Math.min(bot, dock.getBoundingClientRect().top - 8); }
    return { top: top, bot: bot };
  }
  function bring(el, from) {
    if (!el || !el.getBoundingClientRect) { return; }
    var r = el.getBoundingClientRect(), t = (from || el).getBoundingClientRect().top, d = 0, b = band();
    if (r.bottom > b.bot) { d = Math.min(r.bottom - b.bot, t - b.top); } else if (t < b.top) { d = t - b.top; }
    if (d) { try { W.scrollBy(0, d); } catch (x) { D.documentElement.scrollTop += d; } }
  }
  /* a question of several parts (2.50.1): once the earlier parts have folded, the question, the folded parts, the part
     in hand and its verdict usually fit the screen together - then the page goes back to the top, so nothing of it
     is left above the frame; when they do not, bring() keeps the part's own label under the top bar */
  function settle(el, from) {
    if (!el || !el.getBoundingClientRect) { return; }
    var y = W.pageYOffset || D.documentElement.scrollTop || 0;
    if (y > 0 && el.getBoundingClientRect().bottom + y <= band().bot) { toTop(); return; }
    bring(el, from);
  }
  function toTop() { try { W.scrollTo(0, 0); } catch (x) { /* an old WebView */ } D.documentElement.scrollTop = 0; body.scrollTop = 0; }
  function allOk(q) {
    var ok = true;
    each(q.parts, function (p) { if (!(p.done && p.ok)) { ok = false; } });
    return ok;
  }

  /* ---------------------------------------------------------------- a drawing shared by several questions */
  /* the drawing is in the page once (svg.taskfig[data-fig]) and moves into the question on screen */
  function moveFig(sec) {
    each($$('.ga[data-fig]', sec), function (holder) {
      var svg = $('svg.taskfig[data-fig="' + holder.getAttribute('data-fig') + '"]');
      if (svg && svg.parentNode !== holder) { holder.insertBefore(svg, holder.firstChild); }
    });
  }
  /* a figure-kit drawing in a task (2.43.0): its tappable areas and the ends of its leader lines are the drawn parts
     themselves - [data-part="<part id>"] is laid on the part's own box once kit.js has drawn it (it draws after this
     file starts, so wait for it), grown to a 56 px tap target (L42) */
  function placeParts(sec, tries) {
    var held = $$('[data-part]', sec), ga = $('.ga', sec), svg = ga && $('svg.taskfig[data-kit]', ga);
    if (!held.length || !svg) { return; }
    if (!svg.__kit) {
      if ((tries || 0) < 80) { setTimeout(function () { if (qs[cur] && qs[cur].sec === sec) { placeParts(sec, (tries || 0) + 1); } }, 50); }
      return;
    }
    var g = ga.getBoundingClientRect();
    if (!g.width || !g.height) { return; }
    each(held, function (h) {
      /* "G.funnel" (2.52.0): a named place drawn inside part G - its own shape (kit.js data-kit-place) */
      var pid = h.getAttribute('data-part') || '', dot = pid.indexOf('.'), part = svg.__kit.parts[dot > 0 ? pid.slice(0, dot) : pid];
      var node = part && (dot > 0 ? part.g.querySelector('[data-kit-place="' + pid.slice(dot + 1) + '"]') : part.g);
      var r = node && drawnRect(node);
      if (!r || !r.width) { return; }
      var cx = r.left + r.width / 2 - g.left, cy = r.top + r.height / 2 - g.top;
      if (h.tagName.toLowerCase() === 'line') {                    /* a leader line ends on the middle of its part */
        /* 2.50.1 - of what is DRAWN of it: a vent's tap area is the whole mast run (2.49.7) but unpainted, and the middle of
           the part's box was empty deck (IGF M01 m01, found by three reviews and now by review_sheets.mjs) */
        var pb = dot > 0 ? r : paintedBox(part.g);
        if (pb) { cx = (pb.left + pb.right) / 2 - g.left; cy = (pb.top + pb.bottom) / 2 - g.top; }
        /* 2.67.0 - it stops where it reaches the part: along its own line to the part's middle, where that line enters the
           part's box, then 12 px further in - onto what is drawn. Run to the middle it crossed the part's own words and its
           neighbours' (gas M15 m01: "isolating valve", "OPEN"); stopped at the box's nearest corner it could end in the blank
           corner of a round tank (review_sheets: "ends 11 px from anything drawn") */
        var lx = parseFloat(h.getAttribute('x1')), ly = parseFloat(h.getAttribute('y1'));
        if (pb && !isNaN(lx) && !isNaN(ly)) {
          var sx = g.left + lx * g.width / 100, sy = g.top + ly * g.height / 100, ex = cx + g.left, ey = cy + g.top;
          var dx = ex - sx, dy = ey - sy, t = 0;
          if (sx < pb.left && dx) { t = Math.max(t, (pb.left - sx) / dx); } else if (sx > pb.right && dx) { t = Math.max(t, (pb.right - sx) / dx); }
          if (sy < pb.top && dy) { t = Math.max(t, (pb.top - sy) / dy); } else if (sy > pb.bottom && dy) { t = Math.max(t, (pb.bottom - sy) / dy); }
          t = Math.min(Math.max(t, 0), 1);
          var px = sx + dx * t, py = sy + dy * t, rest = Math.sqrt((ex - px) * (ex - px) + (ey - py) * (ey - py));
          var k = rest > 0 ? Math.min(1, 12 / rest) : 0;
          cx = px + (ex - px) * k - g.left; cy = py + (ey - py) * k - g.top;
        }
        h.setAttribute('x2', (100 * cx / g.width).toFixed(2)); h.setAttribute('y2', (100 * cy / g.height).toFixed(2));
        return;
      }
      var w = Math.max(r.width + 16, 56), ht = Math.max(r.height + 16, 56);
      var x = Math.min(Math.max(cx - w / 2, 0), g.width - Math.min(w, g.width)), y = Math.min(Math.max(cy - ht / 2, 0), g.height - Math.min(ht, g.height));
      h.style.left = (100 * x / g.width).toFixed(2) + '%'; h.style.top = (100 * y / g.height).toFixed(2) + '%';
      h.style.width = (100 * Math.min(w, g.width) / g.width).toFixed(2) + '%'; h.style.height = (100 * Math.min(ht, g.height) / g.height).toFixed(2) + '%';
    });
  }
  /* 2.142.3 - the screen box of a kit part WITHOUT the picture of its baked shadow. In a drawing with anything that moves
     for ever kit.js swaps a piece's shadow for a picture of it (L65, a <g data-kit-shade> beside the piece), wider than
     the piece by the shadow's blur all round and made a moment AFTER the layout: the part's own box grew by about 50 px
     once it was in, so a tap area placed before it and one placed after it (a font arriving, the window turned) were
     not the same size - the larger ones reach over their neighbours - and a leader line ended in the shadow, short of
     the part. A part with no baked shadow is measured as it always was */
  function drawnRect(node) {
    var r = node.getBoundingClientRect();
    if (!node.querySelector || !node.querySelector('[data-kit-shade]')) { return r; }
    var box = null;
    each($$('*', node), function (e) {
      var tag = (e.tagName || '').toLowerCase();
      if (!e.getBoundingClientRect || tag === 'g' || tag === 'tspan' || (e.closest && e.closest('[data-kit-shade]'))) { return; }
      var b = e.getBoundingClientRect();
      if (!b.width && !b.height) { return; }
      box = box ? { left: Math.min(box.left, b.left), top: Math.min(box.top, b.top), right: Math.max(box.right, b.right),
                    bottom: Math.max(box.bottom, b.bottom) } : { left: b.left, top: b.top, right: b.right, bottom: b.bottom };
    });
    if (!box) { return r; }
    box.width = box.right - box.left; box.height = box.bottom - box.top;
    return box;
  }
  /* the screen box of what is painted of a kit part: its shapes and lines - not its words, not an unpainted tap area,
     not the picture of its baked shadow */
  function paintedBox(g) {
    var box = null;
    each($$('*', g), function (e) {
      var tag = (e.tagName || '').toLowerCase();
      if (!e.getBoundingClientRect || tag === 'g' || tag === 'text' || tag === 'tspan' || has(e, 'hit') ||
          (e.closest && e.closest('.kit-lbl, [data-kit-shade]'))) { return; }
      var cs = W.getComputedStyle(e);
      if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0 || (cs.fill === 'none' && cs.stroke === 'none')) { return; }
      var r = e.getBoundingClientRect();
      if (!r.width && !r.height) { return; }
      box = box ? { left: Math.min(box.left, r.left), top: Math.min(box.top, r.top), right: Math.max(box.right, r.right),
                    bottom: Math.max(box.bottom, r.bottom) } : { left: r.left, top: r.top, right: r.right, bottom: r.bottom };
    });
    return box;
  }
  /* a tap area on a picture is never smaller than a thumb (L42, 44 x 44 px): a small port or part is grown round its own
     centre, kept inside the picture. The area as the build sheet drew it (percent of the picture) is kept on the element
     and every fit starts from it, so a window that grows back gives the small area again. */
  function fitTaps(sec) {
    each($$('img', sec), function (im) {                        /* fitted again once the picture is in and has its size */
      if (!im.complete && !im.__fit) { im.__fit = 1; im.addEventListener('load', replace); }
    });
    each($$('.hot', sec), function (h) {
      var p = h.offsetParent;
      if (!p || (h.tagName || '').toLowerCase() === 'line') { return; }
      if (!h.hasAttribute('data-hx')) { h.setAttribute('data-hx', [h.style.left, h.style.top, h.style.width, h.style.height].join('|')); }
      var o = h.getAttribute('data-hx').split('|');
      h.style.left = o[0]; h.style.top = o[1]; h.style.width = o[2]; h.style.height = o[3];
      var pr = p.getBoundingClientRect(), r = h.getBoundingClientRect(), w = Math.max(r.width, 44), t = Math.max(r.height, 44), x, y;
      if (!r.width || !r.height || !pr.width || !pr.height || (w === r.width && t === r.height)) { return; }
      w = Math.min(w, pr.width); t = Math.min(t, pr.height);
      x = Math.min(Math.max(r.left - pr.left - (w - r.width) / 2, 0), pr.width - w);
      y = Math.min(Math.max(r.top - pr.top - (t - r.height) / 2, 0), pr.height - t);
      h.style.left = (100 * x / pr.width) + '%'; h.style.top = (100 * y / pr.height) + '%';
      h.style.width = (100 * w / pr.width) + '%'; h.style.height = (100 * t / pr.height) + '%';
    });
  }
  W.addEventListener('resize', function () { if (cur >= 0 && qs[cur]) { placeParts(qs[cur].sec); fitTaps(qs[cur].sec); } });
  /* 2.63.3 - placed again once the course font is in and kit.js has laid its words out with it (two frames later): under
     load the font came after the first placing, and the leaders were placed and judged on the fallback font's words (IGF
     M02 check m01 / m06 passed in the busy 2.63.2 build and failed on a quiet PC - the tablet is the quiet one) */
  function settled(fn) {
    var raf = W.requestAnimationFrame || function (f) { return setTimeout(f, 16); };
    (D.fonts && D.fonts.ready ? D.fonts.ready : { then: function (f) { f(); } }).then(function () { raf(function () { raf(fn); }); });
  }
  function replace() { if (cur >= 0 && qs[cur]) { placeParts(qs[cur].sec); fitTaps(qs[cur].sec); } }
  if (D.fonts && D.fonts.addEventListener) { D.fonts.addEventListener('loadingdone', function () { settled(replace); }); }
  function neutralSpot(sec) {
    var ga = $('.ga', sec), r = ga.getBoundingClientRect();
    return { x: r.left + r.width * 0.83, y: r.top + r.height * 0.88 };
  }

  /* ---------------------------------------------------------------- the flow */
  function setBar(n) {
    if (barEl) { barEl.style.width = Math.round(100 * n / Math.max(qs.length, 1)) + '%'; }
  }
  function setPart(label) { if (partEl) { partEl.textContent = label; } }
  function setGot() {
    if (!gotEl) { return; }
    var n = 0; each(qs, function (q) { if (q.done) { n++; } });
    gotEl.textContent = n && !BLIND ? say('soFar', { n: okCount }) : '';
  }
  function setBtn(label, state) {
    go.textContent = label;
    go.disabled = (state === 'off');
    if (state === 'next') { add(go, 'next'); } else { del(go, 'next'); }
  }
  function refresh() {
    if (cur < 0 || ended) { return; }
    var q = qs[cur], p = q.parts[q.k];
    if (q.done || p.done) { return; }
    go.disabled = !hasAnswer(p);
    var wd = checkWord(q);                               /* 2.74.0 - an interactive type's dock words follow it ("Hand in 0.84 % vol") */
    if (wd && go.textContent !== wd) { go.textContent = wd; }
  }
  function screensOff() { each($$('.scr'), function (s) { del(s, 'on'); }); }
  /* the hand shows a gesture once per way of answering: tap the picture, drag a card, slide the dial -
     a button that says what it does needs no hand */
  function hint(q) {
    var g = q.parts[q.k].groups[0];
    if (!g || shown[q.mech] || g.type === 'choose' && !$('.hot', q.sec)) { return; }
    shown[q.mech] = true;
    later(500, function () {
      if (qs[cur] !== q || q.touched || q.done || ended) { return; }
      if (g.type === 'lab') { return; }                  /* an interactive type shows its own way in (gb_interact.js) */
      if (g.type === 'choose') { demoTap(neutralSpot(q.sec)); return; }
      if (g.type === 'matrix') { if (g.vals[0]) { demoTap(centre(g.vals[0])); } return; }
      if (g.type === 'dial') {
        var r = g.track.getBoundingClientRect();
        demoDrag(centre(g.thumb), { x: r.left + r.width * 0.6, y: r.top + r.height / 2 });
        return;
      }
      var a = g.chips[0], b = g.zones[0];
      if (a && b) { demoDrag(centre(a), centre(b)); }
    });
  }
  function showQ(i) {
    killHand();
    cur = i;
    var q = qs[i];
    screensOff();
    moveFig(q.sec);
    add(q.sec, 'on');
    placeParts(q.sec);
    settled(replace);
    setPart(say('question', { n: i + 1, of: qs.length }));
    setGot();
    setBar(i);
    setBtn(checkWord(q), 'off');
    toTop();
    hint(q);
  }
  /* what the dock says while a part waits for its answer: Check - or, on a blind final, where the press goes next */
  function checkWord(q) {
    var lw = '';
    each(q.parts[q.k] ? q.parts[q.k].groups : [], function (g) { if (g.type === 'lab' && g.impl.word) { lw = g.impl.word() || lw; } });
    if (!BLIND) { return lw || say('check'); }
    if (q.k < q.parts.length - 1) { return say('goOn'); }
    return say(cur === qs.length - 1 ? 'seeScore' : 'next');
  }
  /* one Check per part; the question is right when every part is */
  function check() {
    var q = qs[cur], p = q.parts[q.k];
    if (q.done || p.done || !hasAnswer(p)) { return; }
    killHand();
    p.ok = grade(p);
    p.done = true;
    grpFix();
    if (!BLIND) { p.fix = snap(p); }                   /* before the reveal moves the cards (2.63.2) */
    lock(p);
    if (BLIND) {                                       /* recorded, never shown: straight on to the next part or question */
      if (q.k < q.parts.length - 1) { openPart(q, q.k + 1); return; }
      finish(q);
      return;
    }
    reveal(p, p.ok);
    if (q.k < q.parts.length - 1) { setBtn(say('goOn'), 'next'); return; }
    finish(q);
  }
  function finish(q) {
    q.done = true;
    q.ok = allOk(q);
    if (q.ok) { okCount++; }
    each(q.parts, function (p) { del(p.el, 'stopping'); });
    if (BLIND) {
      setBar(cur + 1);
      if (cur === qs.length - 1) { report(false); showResult(); } else { showQ(cur + 1); }
      return;
    }
    verdict(q);
    setGot();
    setBar(cur + 1);
    if (cur === qs.length - 1) {
      report(false);
      setBtn(say('seeScore'), 'next');
    } else {
      setBtn(say('next'), 'next');
    }
  }
  /* the next part: a scenario's next step (the step before folds up), or the incident's stop point (the cards stay) */
  function openPart(q, k) {
    var before = q.parts[k - 1], p = q.parts[k];
    q.k = k;
    if (p.kind === 'stop') { p.groups = [mkStop(q, before)]; add(before.el, 'stopping'); } else { add(before.el, 'past'); }
    add(p.el, 'on');
    setBtn(checkWord(q), 'off');
    settle(p.el);                                      /* the part's own label ("Step 2 of 3") stays under the top bar */
  }
  function next() {
    if (cur < qs.length - 1) { showQ(cur + 1); } else { showResult(); }
  }
  function onGo() {
    if (ended) { return; }
    if (!started) { started = true; showQ(0); return; }
    var q = qs[cur];
    if (q.done) { next(); } else if (!q.parts[q.k].done) { check(); } else { openPart(q, q.k + 1); }
  }

  /* ---------------------------------------------------------------- result and report */
  function totals() {
    var ok = 0, answered = 0;
    each(qs, function (q) { if (q.done) { answered++; if (q.ok) { ok++; } } });
    return { ok: ok, answered: answered, total: qs.length };
  }
  /* a check reports its head: 'PASSED' or 'NOT PASSED' against the pass mark on the page; a self-check none */
  function head(t) {
    if (!PASS) { return ''; }
    return (t.ok * 100 >= PASS * t.total) ? 'PASSED' : 'NOT PASSED';
  }
  /* the key of each choice the trainee made: an option picked, a card flicked true or false, a claim kept or corrected,
     a source pinned. The same key the factory works out from the script, so a choice is known across classes even when
     the trainee's words for it change language. Types with no single choice (order, value, 3D) give none - a says it */
  function pickedKeys(q) {
    var out = [];
    each(q.parts, function (p) {
      each(p.groups || [], function (g) {
        if (g.type === 'choose') { each(g.picked, function (it) { var k = keyOf(keyEl(it)); if (k) { out.push(k); } }); }
        else if (g.type === 'lab' && g.impl && g.impl.keys) { each(g.impl.keys() || [], function (k) { if (k) { out.push(k); } }); }
      });
    });
    return out;
  }
  function report(timeout) {
    if (reported) { return; }
    reported = true;
    var t = totals(), items = [];
    /* 2.67.0 - each question whole: asked (t), picked (a), right (c) and why (w), so the classroom's debrief, the instructor's
       list and the trainee's record say it exactly as this page does - it re-read the screens and split one question into
       several, the why always empty (the training app, gas M07: 4 questions became 11 items). Never on a blind final */
    each(qs, function (q, i) {
      var s = BLIND ? { a: '', c: '' } : said(q);
      /* 2.74.0 - whole, never cut (owner, 2026-10-28: the debrief showed "Why this is the proper way to com..."): the
         question, the answer, the right answer and why as the script has them; n the brief reason, sure how sure */
      var fbk = q.why && $('[data-script-field="feedback"]', q.why), it = { t: clean((i + 1) + '. ' + q.text), ok: !!(q.done && q.ok),
        a: clean(s.a), c: clean(s.c), w: BLIND || !fbk ? '' : clean(fbk.textContent) };
      if (!BLIND && q.brief) { it.n = clean(q.brief.textContent); }
      if (!BLIND && q.sure && q.sureV >= 0) { it.sure = say('sure' + q.sureV); it.s = q.sureV; }
      /* for counting across classes: q the question's id in the module's script, p the key of each choice made,
         s how sure as a number (0 guessing, 1 fairly sure, 2 sure) - the words above are for people to read */
      if (q.id) { it.q = q.id; }
      if (!BLIND) { var p = pickedKeys(q); if (p.length) { it.p = p; } }
      items.push(it);
    });
    buildResult(t, timeout);
    /* the group's name in the title too: the classroom keeps the title, so the instructor's list says the group */
    CR.send({ code: CODE, title: GROUP_NAME ? TITLE + ' (' + GROUP_NAME + ')' : TITLE, ok: t.ok, total: t.total, head: head(t),
      items: items, detail: 2, answered: t.answered, of: t.total, timeout: !!timeout, group: GROUP, groupName: GROUP_NAME });
  }
  function buildResult(t, timeout) {
    if (!resScr) { return; }
    var arc = $('#resArc'), ring = $('#resRing'), num = $('#resNum'), list = $('#resList');
    var badge = $('#resBadge'), line = $('#resLine'), note = $('#resNote'), h = head(t), C = 502.65, html = '';
    num.textContent = t.ok + ' / ' + t.total;
    if (arc) { arc.setAttribute('data-off', String(Math.round(C * (1 - (t.total ? t.ok / t.total : 0)) * 10) / 10)); }
    if (badge) {
      if (h) {
        badge.textContent = say(h === 'PASSED' ? 'passed' : 'notPassed');
        badge.style.display = 'inline-block';
        if (h === 'NOT PASSED') { add(badge, 'no'); }
      }
      else { badge.style.display = 'none'; }
    }
    if (h === 'PASSED') { add(ring, 'pass'); }
    line.textContent = say('got', { ok: t.ok, total: t.total }) + (timeout ? say('timeUp') : '');
    if (note && PASS) {
      note.textContent = say('passNote', { pass: PASS, need: Math.ceil(t.total * PASS / 100 - 0.000001), total: t.total });
    }
    each(qs, function (q, i) {
      var cls = q.done ? (q.ok ? 'yes' : 'no') : 'skip';
      html += '<li class="' + cls + '"><i>' + (q.done ? (q.ok ? '✓' : '✕') : '–') + '</i><span>' + (i + 1) + '. ' +
        esc(q.text) + (q.done && !q.ok ? fixes(q) : '') + '</span></li>';
    });
    list.innerHTML = html;
    var later = $('#resLater');                          /* the debrief line, said once for the whole result (never under each question) */
    if (!later) { later = D.createElement('p'); later.id = 'resLater'; later.className = 'res-later'; list.parentNode.insertBefore(later, list.nextSibling); }
    later.textContent = LATER && !BLIND && qs.some(function (q) { return q.done && !q.ok; }) ? say('later') : '';
    later.style.display = later.textContent ? '' : 'none';
    var sure = qs.filter(function (q) { return q.sure && q.done && q.sureV >= 0; });
    if (sure.length && !BLIND) {                         /* 2.74.0 - how sure: "certain but wrong" is where the debrief starts */
      var cal = $('#resCalib') || D.createElement('p');
      cal.id = 'resCalib'; cal.className = 'calib';
      cal.textContent = say('calib', { cw: sure.filter(function (q) { return q.sureV === 2 && !q.ok; }).length,
        cr: sure.filter(function (q) { return q.sureV === 2 && q.ok; }).length, g: sure.filter(function (q) { return q.sureV === 0; }).length });
      if (!cal.parentNode) { list.parentNode.insertBefore(cal, list); }
    }
  }
  /* 2.63.2 - under a wrong question, on the result screen itself: the trainee's answer (marked) and the right one; an
     order beside the right order, the moved cards marked; a card put in the wrong place and where it goes. Words only -
     nothing to press after the result (classroom-system.json result_is_last), never on a blind final */
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function clean(s) { return String(s || '').replace(/\s+/g, ' ').trim(); }
  /* what the trainee answered and the right answer, in words, from the marking each Check left (p.fix) */
  function said(q) {
    var a = [], c = [];
    each(q.parts, function (p) {
      each(p.fix || [], function (f) {
        if (f.k === 'pick') { a.push(f.mine.join('; ') || '–'); c.push(f.right.join('; ')); }
        else if (f.k === 'order') { a.push(f.mine.join(' → ')); c.push(f.right.join(' → ')); }
        else { a.push(f.card + ' → ' + f.mine); c.push(f.card + ' → ' + f.right); }
      });
    });
    return { a: a.join('; '), c: c.join('; ') };
  }
  function fixes(q) {
    var h = '';
    if (BLIND) { return ''; }
    if (LATER) {                                         /* what the trainee answered and the brief reason - not the right answer */
      /* the answer in readable sentences, each marked with a glyph and a word; the "in the debrief" line is said once, under the list */
      var br = q.brief ? clean(q.brief.textContent) : '', no = '<span class="mk no">✕ ' + esc(say('markNo')) + '</span> ';
      h = '<span class="fx"><b>' + esc(say('yourAns')) + '</b></span>';
      each(q.parts, function (p) {
        each(p.fix || [], function (f) {
          if (f.k === 'pick') { h += '<span class="fx ans">' + no + '<span class="mine">' + esc(f.mine.join('; ') || '–') + '</span></span>'; }
          else if (f.k === 'order') { h += '<span class="fx ans">' + no + '<span class="mine">' + esc(f.mine.join(' → ')) + '</span></span>'; }
          else { h += '<span class="fx ans">' + no + '<b>' + esc(f.card) + '</b> → <span class="mine">' + esc(f.mine) + '</span></span>'; }
        });
      });
      return '<span class="fix">' + h + (br ? '<span class="fx brief">' + esc(br) + '</span>' : '') + '</span>';
    }
    each(q.parts, function (p) {
      each(p.fix || [], function (f) {
        if (f.k === 'pick') {
          h += '<span class="fx"><span class="mk no">✕ ' + esc(say('markNo')) + '</span> <b>' + esc(say('yourAns')) + ':</b> <span class="mine">' +
            esc(f.mine.join('; ') || '–') + '</span></span>' +
            '<span class="fx"><span class="mk yes">✓ ' + esc(say('markYes')) + '</span> <b>' + esc(say('rightAns')) + ':</b> <span class="good">' +
            esc(f.right.join('; ')) + '</span></span>';
        } else if (f.k === 'order') {
          var a = '', b = '';
          each(f.right, function (t, n) {
            a += '<li' + (f.mine[n] !== t ? ' class="moved"' : '') + '>' + esc(f.mine[n] || '–') + '</li>';
            b += '<li>' + esc(t || '') + '</li>';
          });
          h += '<span class="fx ord"><span><b>' + esc(say('yourOrder')) + '</b><ol>' + a + '</ol></span>' +
            '<span><b>' + esc(say('rightOrder')) + '</b><ol class="good">' + b + '</ol></span></span>';
        } else {
          h += '<span class="fx"><b>' + esc(f.card) + '</b>: <span class="mk no">✕ ' + esc(say('markNo')) + '</span> <span class="mine">' + esc(f.mine) +
            '</span> · <span class="mk yes">✓ ' + esc(say('markYes')) + '</span> <span class="good">' + esc(f.right) + '</span></span>';
        }
      });
    });
    return h ? '<span class="fix">' + h + '</span>' : '';
  }
  function showResult() {
    killHand();
    screensOff();
    add(resScr, 'on');
    add(dock, 'off');
    toTop();                     /* the last question was scrolled: the ring opened half under the top bar (2.46.0) */
    setPart(say('result'));
    if (gotEl) { gotEl.textContent = ''; }
    setBar(qs.length);
    var arc = $('#resArc');
    if (arc) {
      arc.setAttribute('stroke-dasharray', '502.65');
      arc.style.strokeDashoffset = '502.65';
      void arc.getBoundingClientRect();
      setTimeout(function () { arc.style.strokeDashoffset = arc.getAttribute('data-off') || '0'; }, 60);
    }
    ended = true;
  }
  function timeUp() {
    if (ended && reported) { return; }
    var q = cur >= 0 ? qs[cur] : null, p = q ? q.parts[q.k] : null;
    if (q && !q.done) {                       /* what was done is marked; a question half done counts as answered, not right */
      if (!p.done && anyAnswer(p)) { p.ok = grade(p); p.done = true; if (!BLIND) { p.fix = snap(p); } lock(p); }
      if (q.k > 0 || p.done) {
        q.done = true; q.ok = allOk(q);
        if (q.ok) { okCount++; }
      }
    }
    report(true);
    showResult();
  }
  CR.onTimer(function (rem) { if (rem <= 0 && !reported) { timeUp(); } });
  /* a team's answer handed in from another member's tablet: this one says so, locks, and sends nothing */
  function handedElsewhere(d) {
    if (reported) { return; }                                 /* this tablet handed in first */
    reported = true;
    CR.stop();
    killHand();
    ended = true;
    var msg = D.getElementById('teamDone');
    if (msg) {
      msg.textContent = say('handedIn', { by: String(d.by || ''), team: String(d.team || (TEAM.team && TEAM.team.name) || '') });
    }
    add(body, 'handed');
    add(dock, 'off');
    each(qs, function (q) { each(q.parts, function (p) { lock(p); }); });
  }

  /* ---------------------------------------------------------------- first screen of the course: try the tablet */
  function initTry() {
    var tap = $('#tryTap'), s1 = $('#try1'), s2 = $('#try2'), hello = $('#tryHello');
    var chip = $('#tryChip'), zone = $('#tryZone'), tray = $('#tryTray');
    var done1 = false, done2 = false;
    var tq = { sec: tryScr, chips: [chip], zones: [zone], tray: tray, locked: false, sel: null, id: 'try' };
    function both() { if (done1 && done2) { add(hello, 'on'); } }
    tap.addEventListener('click', function () {
      if (done1) { return; }
      done1 = true; add(s1, 'done'); both();
      killHand();
      later(500, function () {
        if (!done2) { demoDrag(centre(chip), centre(zone)); }
      });
    }, false);
    tq.onchange = function () {
      if ($('.chip', zone) && !done2) { done2 = true; add(s2, 'done'); both(); }
    };
    bindPlacement(tq);
    later(600, function () { if (!done1) { demoTap(centre(tap)); } });
  }

  /* ---------------------------------------------------------------- start */
  /* every choice keeps the letter it was shown with (2.46.0): a CSS counter re-lettered a scenario's step once the
     choices that were not right had folded away - "C" became "A" after Check */
  function letterAll() {
    each($$('.opt'), function (o) {
      var c = o.parentNode;
      while (c && c !== body && !has(c, 'opts') && c.tagName !== 'TR') { c = c.parentNode; }
      if (!c || c === body) { return; }
      c.__gbn = (c.__gbn || 0) + 1;
      o.setAttribute('data-l', String.fromCharCode(64 + c.__gbn));
    });
  }
  /* ---------------------------------------------------------------- the trainee's group */
  var grpScr = $('#grpScr'), grpLbl = $('#grpLbl'), GROUP = '', GROUP_NAME = '', allQs = [], tryOn = false;
  function picks() { return grpScr ? $$('[data-pick]', grpScr) : []; }
  /* one choice per course on this tablet: the course folder (two up from the page, as ../assets is one up) and the ids */
  function grpKey() {
    var a = D.createElement('a'), ids = [];
    a.href = '../../';
    each(picks(), function (b) { ids.push(b.getAttribute('data-pick')); });
    return 'gb-group|' + a.href + '|' + ids.join(',');
  }
  function grpRead() { try { return W.localStorage.getItem(grpKey()) || ''; } catch (e) { return ''; } }
  function grpSave(g) { try { W.localStorage.setItem(grpKey(), g); } catch (e) { /* no storage: asked again on the next task */ } }
  function grpBtn(g) { var b = null; each(picks(), function (x) { if (x.getAttribute('data-pick') === g) { b = x; } }); return b; }
  function grpUse(g) {
    GROUP = g;
    GROUP_NAME = txt($('.grp-name', grpBtn(g)) || grpBtn(g));
    qs = allQs.filter(function (q) { return !q.group || q.group === g; });
    each(qs, function (q, i) { var n = $('.num', q.sec); if (n) { n.textContent = String(i + 1); } });
    each($$('[data-grp]'), function (el) { el.style.display = el.getAttribute('data-grp') === g ? '' : 'none'; });
    if (grpLbl) {
      $('#grpName').textContent = GROUP_NAME;
      grpLbl.removeAttribute('hidden');
    }
  }
  /* changed only before the first Check: after it, the label only says the group */
  function grpFix() { if (grpLbl && !grpLbl.disabled) { grpLbl.disabled = true; add(grpLbl, 'fixed'); } }
  function grpAsk() {
    killHand();
    screensOff();
    started = false; cur = -1;
    add(grpScr, 'on');
    add(dock, 'off');
    if (grpLbl) { grpLbl.setAttribute('hidden', ''); }
    setPart('');
    if (gotEl) { gotEl.textContent = ''; }
    setBar(0);
    toTop();
  }
  function initGroups() {
    each(allQs, function (q) { q.group = q.sec.getAttribute('data-group') || ''; });
    qs = allQs.filter(function (q) { return !q.group; });      /* until a group is chosen: the questions for everyone */
    each(picks(), function (b) {
      b.addEventListener('click', function () {
        var g = b.getAttribute('data-pick');
        grpSave(g);
        grpUse(g);
        del(grpScr, 'on');
        del(dock, 'off');
        begin();
      }, false);
    });
    if (grpLbl) {
      grpLbl.addEventListener('click', function () { if (!grpLbl.disabled && !ended) { grpAsk(); } }, false);
    }
    var kept = grpRead();
    if (kept && grpBtn(kept)) { grpUse(kept); begin(); } else { grpAsk(); }
  }
  /* the set's first screen: try the tablet, the check's start, or the first question */
  function begin() {
    if (tryScr) {
      screensOff();
      add(tryScr, 'on');
      setPart(say('tryFirst'));
      setBar(0);
      setBtn(say('startSelf'), 'go');
      if (!tryOn) { tryOn = true; initTry(); }
    } else if (introScr) {
      screensOff();
      add(introScr, 'on');
      setPart(say('moduleCheck'));
      setBar(0);
      setBtn(say('startCheck'), 'go');
    } else {
      started = true; showQ(0);
    }
  }
  function init() {
    letterAll();
    each($$('.scr[data-script]'), function (s) { qs.push(mkQ(s)); });
    allQs = qs;
    TEAM.onDone = handedElsewhere;
    if (TEAM.done) { handedElsewhere(TEAM.done); }
    go.addEventListener('click', onGo, false);
    var again = $('#again');
    if (again) {
      /* one opening, one result inside the classroom - and a set under the debrief rule (or a blind final) is answered
         once wherever it is opened: no Start again (2.74.2, owner 2026-10-28) */
      if (inFrame || LATER || BLIND) { again.parentNode.removeChild(again); }
      else { again.addEventListener('click', function () { W.location.reload(); }, false); }
    }
    if (grpScr && picks().length) { initGroups(); } else { begin(); }
  }
  init();
}());
