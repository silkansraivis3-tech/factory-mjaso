#!/usr/bin/env node
/* review_sheets.mjs - the visual review's pictures, made by a script (compile GUIDE 2f, 2.50.0). Node 18+, no npm packages.
 *
 *   node review_sheets.mjs <module folder> <out folder> [--all] [--base=<last review folder>] [--w=1280 --h=800] [--chrome=PATH]
 *                          [--fixed-waits]   (2.61.0: the waits end when the page is still, not after fixed times - see TIMERS)
 *                          [--grade-only]    (2.73.0: Phase A - every question answered and graded, no deck walk, no sheets)
 *                          [--tasks-only]    (2.74.1: the task pages' sheets alone - a task redo - no deck walk)
 *                          [--walk-dir=<working_claude/_build/walk/MNN>]   the task pages walked for the walk review
 *
 * --walk-dir: the task pages are walked like a trainee for walk_review.py - no deck walk, no sheets. Every question of every
 * task page is answered and graded as always, and its states are saved at half size into <walk-dir>/tasks/<page>/: as asked
 * at 1280 x 800 and at 1024 x 768, answered wrong and checked (tap areas outlined), answered right and checked - and the
 * result screen after each run. A page whose questions differ per group of trainees is walked once a group. tasks.json
 * beside them says which picture is which and carries each page's fingerprint from tasks_stamp.json (written by
 * walk_review.stamp_tasks before this runs - the fingerprint the review signs). A page unchanged since it was walked clean
 * keeps its pictures and is not answered again.
 *
 * WHY (IGF M01 benchmark, 2026-10-19): the required look at every screen was done by browser-driving subagents - 100 model
 * calls and $2.42 for one module, a third of the build's cost. The looking is still required; driving a browser to see is
 * not. This opens the module once in headless Chrome and photographs, at 1280 x 800:
 *   the deck    every slide, and every step of a figure that steps, as the deck's own Next shows them (each step at its end)
 *   each task   every question three times: as asked - every tap area and drop zone outlined and named by the script (a
 *               review overlay, never in the page) - then answered WRONG and checked, then answered RIGHT and checked
 *               (a fresh load), so the screen's own words say which. A question is answered by its own keys (the same
 *               FNV-1a key as gb_answer.js), so the script needs no answer list: if the engine does not say "right" for
 *               the right answer and "not right" for a wrong one, that is a FAILURE printed here - item 4 of the review
 *               list is checked by the script, not by eye.
 * The photographs go two to a sheet (stacked, full width, each with its label) - sheet_01.png ... - and a manifest of each
 * screen's picture hash. A screen whose picture did not change since the last review (manifest.json in the out folder)
 * is left off the new sheets, unless --all: a re-review looks only at what changed.
 * 2.63.3 - --shots=<folder>: a screen is photographed only when it changed. Each slide (and each task page) is keyed on
 * its own source - the slide's markup in the deck, the page's file - with every file it loads (pictures, the module's
 * assets, this script); an unchanged one keeps its picture from the folder and is not settled, waited for or shot (a task
 * page that graded clean is not answered again either). Every part of a paged slide (.lt-part) gets its own picture, and
 * the parts count as changed together. The deck walk stops on a slide visited more often than its parts and steps (IGF
 * M11: a last slide whose Next stayed on looped 381 times - a 106 s sheet run). The 2.63.2 run: every screen was
 * photographed in every round - 3,406 shots, 3,334 s.
 * Exit 0 sheets made and every answer graded as expected; 1 an answer graded wrongly; 2 could not run.
 */
import { spawn } from 'node:child_process';
import { appendFileSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir, homedir } from 'node:os';
import { join, resolve, basename, dirname } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { takeSlot } from './browser_slots.mjs';

const args = process.argv.slice(2);
const opt = {}, pos = [];
for (const a of args) { const m = a.match(/^--([\w-]+)(?:=(.*))?$/); if (m) opt[m[1]] = m[2] ?? true; else pos.push(a); }
if (pos.length !== 2) { console.error('usage: node review_sheets.mjs <module folder> <out folder> [--all]'); process.exit(2); }
const MDIR = resolve(pos[0]), OUT = resolve(pos[1]);
const W = Number(opt.w || 1280), H = Number(opt.h || 800);
const sleep = ms => new Promise(r => setTimeout(r, ms));
/* 2.61.0 - CF_TIMING=<file.jsonl>: each slide, task page and the sheets write their real seconds there (cf_timing.py adds
   them up); `slept` is the fixed waits' milliseconds, `waited` the real ones they took */
let slept = 0, waited = 0, due = null;
/* 2.61.0 - a wait ends when the screen is what the fixed wait it replaces left: every timer of the page due by then has
   run, and two frames are drawn. The fixed waits (140-900 ms, ~25 s of a 36 s review) were most of the review's time and
   mostly waited for nothing - an animation that ends is finished by SETTLE, one that never ends is held by it. A wait
   counts from the last thing done to the page (a load, a click: mark()), adding up as the fixed sleeps did, so a timer the
   page set then (gb_fit's 60 ms, gb_zoom's 250 ms scan, gb_answer's checks) has run by the picture exactly as before. A
   wait never takes longer than the fixed one. --fixed-waits: the fixed sleeps, as before 2.61.0 */
const TIMERS = `(function(){ if (window.__rvq) return;
  var st=window.setTimeout, ct=window.clearTimeout, si=window.setInterval, ci=window.clearInterval, raf=window.requestAnimationFrame;
  var due=new Map(), now=function(){ return performance.now(); };
  function call(fn, a, self){ return typeof fn === 'function' ? fn.apply(self, a) : (0, eval)(String(fn)); }
  var zoom = new Set();               /* gb_zoom.js's scan, 250 ms after every change of the page - see wait() */
  window.setTimeout=function(fn, ms){ var a=[].slice.call(arguments, 2), id=st.call(window, function(){ due.delete(id); zoom.delete(id); return call(fn, a, this); }, ms);
    due.set(id, now() + Math.max(0, +ms || 0)); if (window.GBZoom && fn === window.GBZoom.scan) zoom.add(id); return id; };
  window.clearTimeout=function(id){ due.delete(id); zoom.delete(id); return ct.call(window, id); };
  window.setInterval=function(fn, ms){ var a=[].slice.call(arguments, 2), p=Math.max(0, +ms || 0), id=si.call(window, function(){ due.set(id, now() + p); return call(fn, a, this); }, ms);
    due.set(id, now() + p); return id; };
  window.clearInterval=function(id){ due.delete(id); return ci.call(window, id); };
  window.__rvq = { mark: now,
    wait: function(until){ return new Promise(function(res){ var frames=0, done=false;
      function end(){ if (!done) { done = true; res(1); } }
      st.call(window, end, Math.max(0, until - now()) + 20);            /* never past the fixed wait, frames or not */
      (function tick(){ raf.call(window, function(){ frames++; if (done) return; var busy=false;
        /* gb_zoom's scan only ADDS (a class on each picture, a corner button where there is none) from what the page
           is: run now, it leaves what it would leave at its time - its own button re-arms it, and the scan after
           that changes nothing. So a scan due before the end of the wait is run at once, not waited for (it was
           most of the new waits: 8 of 10 s on M01's task pages) */
        var early = []; zoom.forEach(function(id){ if (due.get(id) <= until) early.push(id); });
        for (var z = 0; early.length && z < 5; z++) { early.forEach(function(id){ due.delete(id); zoom.delete(id); });
          try { window.GBZoom.scan(); } catch (e) {}
          early = []; zoom.forEach(function(id){ if (due.get(id) <= until) early.push(id); }); }
        due.forEach(function(d){ if (d <= until) busy = true; });
        if (now() >= until || (frames >= 2 && !busy)) end(); else tick(); }); })(); }); } };
})()`;
async function mark() { due = opt['fixed-waits'] ? null : await evaluate('window.__rvq ? __rvq.mark() : null'); }
async function pause(ms) {
  const t = Date.now();
  slept += ms;
  if (due === null) await sleep(ms);
  else { due += ms; await evaluate(`__rvq.wait(${due})`); }
  waited += Date.now() - t;
}
function note(what, t0, extra) {
  if (!process.env.CF_TIMING) return;
  try { appendFileSync(process.env.CF_TIMING, JSON.stringify(Object.assign({ tool: 'review_sheets', what, wall: (Date.now() - t0) / 1000, at: Date.now() / 1000, pid: process.pid }, extra || {})) + '\n'); } catch {}
}

/* ------------------------------------------------------------------ 2.63.3: the shot cache (--shots) */
const SHOTS = opt.shots ? resolve(String(opt.shots)) : null;
const sha = s => createHash('sha1').update(s).digest('hex').slice(0, 20);
const fileHash = new Map();
function bytesOf(p) {
  if (!fileHash.has(p)) { let h = '-'; try { h = sha(readFileSync(p)); } catch {} fileHash.set(p, h); }
  return fileHash.get(p);
}
/* every local file a piece of markup loads (src, href, data-src, url(...)), read from `base` - hashed with the markup */
function loads(markup, base) {
  const refs = new Set();
  for (const m of markup.matchAll(/\b(?:src|href|data-src|data-photo|poster)\s*=\s*["']([^"'#?]+)/gi)) refs.add(m[1]);
  for (const m of markup.matchAll(/url\(\s*["']?([^"')#?]+)/gi)) refs.add(m[1]);
  return [...refs].filter(r => !/^(?:https?:|data:|mailto:|javascript:|#)/i.test(r)).sort()
    .map(r => { let p; try { p = r.startsWith('file:') ? fileURLToPath(r) : resolve(base, decodeURIComponent(r)); } catch { p = resolve(base, r); } return r + '=' + bytesOf(p); }).join('|');
}
/* what every screen of the module loads: the module's own assets (css, js, fonts - not the pictures, which a screen names
   itself), this script, the window */
const ENGINE = (() => {
  const a = join(MDIR, 'assets'), parts = [W + 'x' + H, bytesOf(fileURLToPath(import.meta.url))];
  try { for (const f of readdirSync(a).sort()) if (/\.(css|js|mjs|woff2?|ttf|otf)$/i.test(f)) parts.push(f + '=' + bytesOf(join(a, f))); } catch {}
  return sha(parts.join('|'));
})();
const shotIndex = (() => {
  if (!SHOTS) return { slides: {}, pages: {}, tiles: {} };
  try { return Object.assign({ slides: {}, pages: {}, tiles: {} }, JSON.parse(readFileSync(join(SHOTS, 'index.json'), 'utf8'))); }
  catch { return { slides: {}, pages: {}, tiles: {} }; }
})();
const kept = { slides: {}, pages: {}, tiles: {} };       // what this run keeps (its screens only)
let reused = 0;
const tileFile = id => id.replace(/[^\w.-]+/g, '_') + '.png';
function cachedTile(id) {
  const t = shotIndex.tiles[id];
  if (!SHOTS || !t) return null;
  try { return Object.assign({}, t, { png: readFileSync(join(SHOTS, tileFile(id))) }); } catch { return null; }
}

/* ------------------------------------------------------------------ the walk of the task pages (--walk-dir) */
const WALK = opt['walk-dir'] && !opt['grade-only'] ? resolve(String(opt['walk-dir'])) : null;
const readPages = f => { try { return JSON.parse(readFileSync(join(WALK, f), 'utf8')).pages || {}; } catch { return {}; } };
const stamp = WALK ? readPages('tasks_stamp.json') : {}, walkedBefore = WALK ? readPages('tasks.json') : {}, walked = {};
const safe = s => String(s).replace(/[^\w-]+/g, '_');
const pageId = rel => Object.keys(stamp).find(k => stamp[k].file === rel) || safe(basename(rel).replace(/\.html$/i, ''));
const picturesOf = p => [...(p.questions || []).flatMap(q => (q.states || []).map(s => s.file)), ...(p.result || []).map(s => s.file)];
function keep(pid, file, png) {
  mkdirSync(join(WALK, 'tasks', pid), { recursive: true });
  writeFileSync(join(WALK, 'tasks', pid, file), png);
  return `tasks/${pid}/${file}`;
}
const STATES = [['asked', 'as asked, 1280 x 800'], ['asked_1024', 'as asked, 1024 x 768'],
  ['wrong', 'answered WRONG and checked (pink dashes: every tap area / drop zone - the review\'s overlay, not the page\'s)'],
  ['right', 'answered RIGHT and checked']];
/* a blind page records an answer and goes straight on, with no verdict: its answer is photographed in place, before
   the press that records it (after it the screen is the next question's) */
const STATES_BLIND = {
  wrong: 'answered WRONG, before the press that records it (pink dashes: every tap area / drop zone - the review\'s overlay, not the page\'s)',
  right: 'answered RIGHT, before the press that records it' };

function findChrome(explicit) {
  const c = [explicit, process.env.CF_BROWSER, process.env.CHROME_PATH].filter(Boolean);
  if (process.platform === 'win32') {
    for (const b of [process.env.ProgramFiles, process.env['ProgramFiles(x86)'], process.env.LOCALAPPDATA].filter(Boolean)) {
      c.push(join(b, 'Google', 'Chrome', 'Application', 'chrome.exe'), join(b, 'Microsoft', 'Edge', 'Application', 'msedge.exe'));
    }
  } else if (process.platform === 'darwin') {
    c.push('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', join(homedir(), 'Applications/Google Chrome.app/Contents/MacOS/Google Chrome'));
  } else {
    for (const n of ['google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge']) for (const d of ['/usr/bin', '/usr/local/bin', '/snap/bin']) c.push(join(d, n));
  }
  return c.find(p => p && existsSync(p)) || null;
}

/* ------------------------------------------------------------------ the browser */
const chromePath = findChrome(opt.chrome);
if (!chromePath) { console.error('review_sheets: no Chrome or Edge (set CF_BROWSER)'); process.exit(2); }
await takeSlot();             // 2.57.0: one slot of the computer's pool of hidden browsers, held until the process exits
const profile = mkdtempSync(join(tmpdir(), 'cf-review-'));
const chrome = spawn(chromePath, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, `--window-size=${W},${H}`,
  '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--mute-audio', '--allow-file-access-from-files',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
let ws, nextId = 1;
const waiting = new Map(), handlers = [];
const send = (method, params = {}) => new Promise((res, rej) => { const id = nextId++; waiting.set(id, { res, rej, method }); ws.send(JSON.stringify({ id, method, params })); });
async function evaluate(expr) {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error('page: ' + (r.exceptionDetails.exception?.description || r.exceptionDetails.text));
  return r.result.value;
}
async function connect() {
  for (let i = 0; i < 120; i++) {
    try {
      const port = Number(readFileSync(join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0]);
      const pg = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page');
      if (pg) return pg.webSocketDebuggerUrl;
    } catch {}
    await sleep(250);
  }
  throw new Error('Chrome did not start');
}
async function load(url) {
  const loaded = new Promise(res => handlers.push(m => { if (m.method === 'Page.loadEventFired') res(); }));
  await send('Page.navigate', { url });
  await Promise.race([loaded, sleep(20000)]);
  await evaluate('document.fonts ? document.fonts.ready.then(() => 1) : 1');
  /* 2.130.0 --app-css=<task-view.css> (or CF_APP_TASK_CSS): the page as the LND classroom presents it - html.nc-task and the
     stylesheet the app injects into the task frame - so the contrast check judges what the trainee sees, not the bare page */
  const appCss = opt['app-css'] || process.env.CF_APP_TASK_CSS;
  if (appCss && url.startsWith('file:')) await evaluate(`document.documentElement.classList.add('nc-task');
    var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = ${JSON.stringify(pathToFileURL(resolve(String(appCss))).href)};
    document.head.appendChild(l); new Promise(function(r){ l.onload = l.onerror = function(){ r(1); }; setTimeout(r, 3000); })`);
  await mark();
  await pause(250);
}
const click = async js => { await evaluate(js); await mark(); };       // something done to the page: the waits count from here
async function shot(height) {
  const r = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: W, height: height || H, scale: 1 }, captureBeyondViewport: false });
  return Buffer.from(r.data, 'base64');
}
async function small(w, h) {              // the window at half size: a state of a walked question, wherever the page is scrolled to
  const at = await evaluate('[window.pageXOffset || 0, window.pageYOffset || 0]').catch(() => [0, 0]);
  const r = await send('Page.captureScreenshot', { format: 'png', clip: { x: at[0], y: at[1], width: w, height: h, scale: 0.5 }, captureBeyondViewport: false });
  return Buffer.from(r.data, 'base64');
}
async function size(w, h) {               // the window resized, and the page left to lay itself out again
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await mark();
  await pause(250); await evaluate(SETTLE); await pause(80);
}
/* every animation at its end, every kit figure at the end of its step and held still - a flow that never ends is set to
   its start, so the same screen gives the same picture (the re-review compares pictures) */
const SETTLE = `(function(){
  document.querySelectorAll('svg[data-kit]').forEach(function(s){ var f=s.__kit; if(f&&f.go&&!s.closest('.slide:not(.active)')){ try{ f.go(f.n, true); if(f.layout) f.layout(); if(f.stop) f.stop(); }catch(e){} } });
  if (document.getAnimations) document.getAnimations().forEach(function(a){ try{ var t=a.effect&&a.effect.getTiming?a.effect.getTiming():{}; if(t.iterations===Infinity){ a.pause(); a.currentTime=0; } else a.finish(); }catch(e){} });
  return 1; })()`;

/* ------------------------------------------------------------------ the deck */
async function deck(tiles, failures) {
  const page = join(MDIR, 'presentation', 'index.html');
  if (!existsSync(page)) return;
  await load(pathToFileURL(page).href);
  await click(`(function(){ var b=document.getElementById('startBtn'); if(b) b.click(); return 1; })()`);
  await pause(500);
  /* one picture per slide - per PART of a paged slide (2.63.3) - a stepping figure at its LAST step, its fullest state, as
     the round-1 review looked at it; the drawing check (L54) already judges every step by measurement */
  const html = readFileSync(page, 'utf8');
  const shell = html.replace(/<section\b[^>]*>[\s\S]*?<\/section>/gi, '');
  const keyOf = {};                             // 2.63.3: each slide's key - its markup, what it loads, the deck around it
  for (const m of html.matchAll(/<section\b[^>]*\bid="([^"]+)"[^>]*>[\s\S]*?<\/section>/gi))
    keyOf[m[1]] = sha(ENGINE + '|' + sha(shell) + '|' + m[0] + '|' + loads(m[0], join(MDIR, 'presentation')));
  const seen = new Set(), visits = {};
  let ts = Date.now(), first = true, passing = false;
  for (let n = 0; n < 400; n++) {
    await pause(passing ? 20 : 160);            // past a kept slide only its id is read (the next one is settled as before)
    passing = false;
    const st = await evaluate(`(function(){ var s=document.querySelector('.slide.active'); if(!s) return null;
      var k=s.querySelector('svg[data-kit]'), f=k&&k.__kit; var all=[].slice.call(document.querySelectorAll('.slide'));
      if (f && f.steps && f.steps()) { try { f.go(f.steps(), true); } catch(e){} }
      var ps=s.querySelectorAll('.lt-part'), on=0; for (var j=0;j<ps.length;j++) if (ps[j].classList.contains('on')) on=j;
      var src=[].map.call(s.querySelectorAll('script[type="application/json"],img'),function(e){return e.tagName==='IMG'?e.getAttribute('src'):e.textContent;}).join('|');
      var stops=+s.getAttribute('data-stops')||0;       // the slide's own stops, counted as gb_steps.js counts them (walker)
      if (!stops) [].forEach.call(s.querySelectorAll('[data-k]'),function(x){ if (!x.closest('[data-custom-fig]')) stops=Math.max(stops,(+x.getAttribute('data-k')||0)+1); });
      return { id: s.id, i: all.indexOf(s)+1, of: all.length, title: s.getAttribute('data-title')||'', steps: f&&f.steps?f.steps():0, stops: stops,
               parts: ps.length, part: on + 1, lines: f && f.steps && f.steps() ? s.querySelectorAll('[data-i]').length : 0,
               last: !!(document.getElementById('btnNext')||{}).disabled, src: src }; })()`);
    if (!st) break;
    visits[st.id] = (visits[st.id] || 0) + 1;
    // a Next that never moves on (IGF M11 s11: 381 times); a figure's steps, its lines and its parts are one counter (2.63.3)
    // 2.142.3: and the slide's own stops (gb_steps.js: lines that walk one by one on Next since 2.125.1, a claim then its
    // why, a worked example's steps). Without them a slide of three walked lines was "a Next that never moves on" at its
    // third line, and the review ended there: every slide after it was missing from the sheets, with nothing said
    if (visits[st.id] > st.parts + st.steps + st.lines + st.stops + 2) {
      // on the last slide this is how the walk ends when its Next never turns off; on any other it is said, never
      // silent: the slides after this one are not on the sheets
      if (st.i < st.of) failures.push(`deck: Next did not leave slide ${st.i}/${st.of} (${st.id}) after ${visits[st.id] - 1} presses - the slides after it were not photographed`);
      break;
    }
    const id = 'deck/' + st.id + (st.part > 1 ? '#' + st.part : '');
    const key = keyOf[st.id] ? sha(keyOf[st.id] + '|' + st.i + '/' + st.of) : '';    // its place too: the deck shows "5 / 20"
    const label = `Deck slide ${st.i}/${st.of} (${st.id}) ${st.title}` + (st.parts > 1 ? ` - part ${st.part} of ${st.parts}` : '')
      + (st.steps ? ` - figure at its last step (${st.steps})` : '');
    const old = SHOTS && key && shotIndex.slides[st.id] === key ? cachedTile(id) : null;
    if (seen.has(id)) {                         // still on it (a step was taken): its picture is retaken at this later state
      const t = tiles.find(x => x.id === id);
      if (t && !t.reused) { await evaluate(SETTLE); await pause(140); await evaluate(SETTLE); t.png = await shot(); }
      note('deck ' + st.id + ' (step)', ts); ts = Date.now();
    } else {
      seen.add(id);
      if (old) {                                // unchanged since its picture was taken: the picture is kept (2.63.3)
        tiles.push(Object.assign(old, { id, label, reused: true, key }));
        reused++;
        passing = true;
      } else {
        if (first) await pause(900);            // the first slide fades in after Start
        first = false;
        await evaluate(`Promise.all([].slice.call(document.images).map(function(i){ return i.complete ? 1 : new Promise(function(r){ i.onload = i.onerror = r; setTimeout(r, 3000); }); })).then(function(){ return 1; })`);
        await evaluate(SETTLE); await pause(140); await evaluate(SETTLE);
        tiles.push({ id, key, label, png: await shot(),
                     src: st.src ? createHash('sha1').update(st.src).digest('hex').slice(0, 16) : '' });
      }
      first = false;
      if (key) kept.slides[st.id] = key;
      note('deck ' + st.id + (st.part > 1 ? ' part ' + st.part : '') + (old ? ' (kept)' : ''), ts); ts = Date.now();
    }
    if (st.last) break;
    await click(`(function(){ var b=document.getElementById('btnNext'); if(b && !b.disabled) b.click(); return 1; })()`);
  }
}

/* ------------------------------------------------------------------ a task page, answered by its own keys */
const DRIVER = `
window.__rv = (function(){
  /* 2.63.0 - a blind final (data-blind, 2.60.0) shows no verdict on a question: what it graded is its report to the
     classroom (gb-task-done, one ok per question), kept here as it is sent (IGF full build: all 90 questions of
     final_a / final_b read as graded wrongly, and the final passed only with --no-review) */
  window.__rvDone = null;
  window.addEventListener('message', function(e){ if (e.data && e.data.type === 'gb-task-done') window.__rvDone = e.data; });
  function norm(s){ return String(s).replace(/\\s+/g,' ').replace(/^ | $/g,''); }
  function txt(el){ return norm(el.textContent); }
  function imul(a,b){ var ah=(a>>>16)&0xffff, al=a&0xffff, bh=(b>>>16)&0xffff, bl=b&0xffff; return ((al*bl)+(((ah*bl+al*bh)<<16)>>>0)|0); }
  function key(id,text,value){ var s=unescape(encodeURIComponent(id+'|'+norm(text)+'|'+value)), h=0x811c9dc5, i; for(i=0;i<s.length;i++){ h^=s.charCodeAt(i); h=imul(h,0x01000193)>>>0; } return ('0000000'+h.toString(16)).slice(-8); }
  function k(el){ return (el.getAttribute('data-key')||'').toLowerCase(); }
  function keyEl(it){ return it.hasAttribute('data-key') ? it : (it.parentNode.querySelector('[data-key]') || it); }
  function $$(s,r){ return [].slice.call((r||document).querySelectorAll(s)); }
  /* the words an element draws and their contrast against what is behind them, as painted: the computed colour blended over
     every layer behind it (the page's ground too) and every ancestor's opacity. null when nothing is drawn */
  function cparse(s){ var m = (s || '').match(/[\\d.]+/g); if (!m) return null; m = m.map(Number); return { c: m.slice(0, 3), a: m.length > 3 ? m[3] : 1 }; }
  function clum(c){ var v = c.map(function(x){ x /= 255; return x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; }
  function cground(el){ var layers = [];
    for (var e = el; e && e.nodeType === 1; e = e.parentElement) { var p = cparse(getComputedStyle(e).backgroundColor);
      if (p && p.a > 0) layers.push(p); if (p && p.a >= 1) break; }
    var base = [255, 255, 255];
    layers.reverse().forEach(function(l){ base = base.map(function(b, i){ return b * (1 - l.a) + l.c[i] * l.a; }); });
    return base; }
  function cseen(el){ var o = 1; for (var e = el; e && e.nodeType === 1; e = e.parentElement) { var cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return 0; o *= +cs.opacity; } return o; }
  function inkOf(el){
    var words = (el.textContent || '').replace(/\\s+/g, ' ').trim(); if (!words) return null;
    var r = el.getBoundingClientRect(); if (r.width < 4 || r.height < 4) return null;
    var o = cseen(el); if (!o) return null;
    var fg = cparse(getComputedStyle(el).color); if (!fg) return null;
    var bg = cground(el), a = fg.a * o, mix = fg.c.map(function(x, i){ return x * a + bg[i] * (1 - a); });
    var l1 = clum(mix), l2 = clum(bg);
    return { words: words, ratio: (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05) };
  }
  function go(g){
    /* 2.116.1 (PM FINAL): a page whose questions differ per group opens on #grpScr - pick the first group, as a trainee
       would (the walk picks each group in turn: g) */
    var gs=document.getElementById('grpScr'), gp=gs && gs.classList.contains('on') && ((g && gs.querySelector('[data-pick="'+g+'"]')) || gs.querySelector('.grp-pick'));
    if(gp){ gp.click(); return true; }
    /* a team task opens on its roles: Start is off until a member taps one - take the first, as a member would */
    var is=document.getElementById('introScr'), role=is && is.classList.contains('on') && !is.querySelector('.roles [data-role].mine') && is.querySelector('.roles [data-role]');
    if(role){ role.click(); }
    var g=document.getElementById('go'); if(g && !g.disabled){ g.click(); return true; } return false; }
  function press(el){ var r=el.getBoundingClientRect(), o={bubbles:true,button:0,clientX:r.left+5,clientY:r.top+5};
    el.dispatchEvent(new MouseEvent('mousedown',o)); document.dispatchEvent(new MouseEvent('mouseup',o)); }
  function zv(z){ return norm(z.getAttribute('data-val')||''); }
  function place(c){ return (c.getAttribute('data-place')||c.getAttribute('data-key')||'').toLowerCase(); }
  function rightItems(id, box, val){
    return $$('.opt, .hot', box).filter(function(it){ var e=keyEl(it); return k(e)===key(id, txt(e), val); });
  }
  /* one part answered right (good=true) or wrong; returns false when it cannot be */
  function part(sec, el, prev, good){
    var id = sec.getAttribute('data-script');
    if (el.getAttribute('data-kind') === 'stop') {
      var chips = $$('.chip', prev || sec), r = chips.filter(function(c){ return k(c)===key(id, txt(c), '1'); });
      var pick = good ? r[0] : chips.filter(function(c){ return r.indexOf(c) < 0; })[0];
      if (!pick) return false; pick.click(); return true;
    }
    var did = false, cgs = $$('.cg', el), boxes = cgs.length ? cgs : ($$('.opt, .hot', el).length ? [el] : []);
    boxes.forEach(function(b, bi){
      var val = b.getAttribute('data-val') || '1', multi = b.getAttribute('data-multi')==='1' || sec.getAttribute('data-multi')==='1';
      var items = $$('.opt, .hot', b), r = rightItems(id, b, val);
      if (!items.length) return;
      if (good || bi > 0) { (multi ? r : r.slice(0,1)).forEach(function(it){ it.click(); }); }
      else { var w = items.filter(function(it){ return r.indexOf(it) < 0; })[0]; if (w) w.click(); else if (r.length > 1) r.slice(1).forEach(function(it){ it.click(); }); else r.forEach(function(it){ it.click(); }); }
      did = true;
    });
    var chips = $$('.chip', el), zones = $$('.zone', el);
    if (chips.length && zones.length) {
      var to = chips.map(function(c){ return zones.filter(function(z){ return key(id, txt(c), zv(z)) === place(c); })[0] || null; });
      if (!good) {                       /* wrong: the first two cards that belong in different places swap places */
        var a = -1, b = -1;
        to.forEach(function(z, i){ if (z && a < 0) a = i; else if (z && b < 0 && z !== to[a]) b = i; });
        if (a >= 0 && b >= 0) { var t = to[a]; to[a] = to[b]; to[b] = t; }
        else if (a >= 0) { to[a] = zones.filter(function(z){ return z !== to[a]; })[0] || to[a]; }
      }
      chips.forEach(function(c, ci){ if (to[ci]) { press(c); to[ci].click(); } });
      did = true;
    }
    $$('.dial', el).forEach(function(d){
      var lo=parseFloat(d.getAttribute('data-lo')), hi=parseFloat(d.getAttribute('data-hi')), st=parseFloat(d.getAttribute('data-step')), dec=parseInt(d.getAttribute('data-dec')||'0',10);
      var S=Math.pow(10,dec), n=Math.round((hi-lo)/st), unit=d.getAttribute('data-unit')||'', keys=k(d).split(/\\s+/), target=-1, wrong=-1, i;
      for (i=0;i<=n;i++){ var at=((Math.round(lo*S)+i*Math.round(st*S))/S).toFixed(dec); if(keys.indexOf(key(id,unit,at))>=0){ if(target<0) target=i; } else if(wrong<0) wrong=i; }
      /* as gb_answer.js steps an untouched dial: its first + lands on step 1 and its first - on step 0 (2.51.0 - clicking +
         want+1 times landed one past, so a right answer with no tolerance graded wrong: IGF M02 m07, 11.5 m +/- 0) */
      var want = good ? target : wrong, plus = d.querySelector('.dial-plus'), minus = d.querySelector('.dial-minus');
      if (want === 0 && minus) minus.click();
      for (i=0; i<want && plus; i++) plus.click();
      did = true;
    });
    /* 2.116.1 (PM M01 q11T) - fill the table (fill_matrix): hold a palette value (.mxv), tap the cell (.mxc); a cell is right
       when key(id, its data-at, its value) is its data-key. Wrong: the first cell gets another value */
    var mxc = $$('.mxc', el), mxv = $$('.mxv', el);
    if (mxc.length && mxv.length) {
      var names = mxv.map(txt);
      mxc.forEach(function(c, ci){
        var at = c.getAttribute('data-at'), right = names.filter(function(n){ return key(id, at, n) === k(c); })[0];
        var want = right;
        if (!good && ci === 0) want = names.filter(function(n){ return n !== right; })[0] || right;
        if (!want) return;
        var b = mxv[names.indexOf(want)];
        if (!b.classList.contains('sel')) b.click();
        if ((c.getAttribute('data-v') || '') !== want) c.click();
      });
      did = true;
    }
    return did;
  }
  /* 2.74.1 - the ten interactive types (gb_interact.js, .lab[data-lab]): each answered right or wrong from its own keys, as
     the trainee would - flick, tap, type on the keypad, drag, set the model, lower the hose and wait. A line-up is not keyed:
     its world is searched for a line-up that does the job. Resolves true, 'checked' (the type pressed Check itself), or false. */
  function sleep(ms){ return new Promise(function(r){ setTimeout(r, ms); }); }
  function ks(e, n){ return (e.getAttribute(n || 'data-keys') || '').toLowerCase().split(/\\s+/).filter(Boolean); }
  function world(e){ try { return JSON.parse(decodeURIComponent(escape(atob(e.getAttribute('data-world') || '')))); } catch (x) { return {}; } }
  function byText(sel, t, r){ return $$(sel, r).filter(function(b){ return txt(b) === t; })[0]; }
  function grid(lo, hi, dec){ var S = Math.pow(10, dec), out = [], a = Math.round(lo * S), b = Math.round(hi * S), i; for (i = a; i <= b && out.length < 2000001; i++) out.push((i / S).toFixed(dec)); return out; }
  function rightKey(it, id, t){ return k(it) === key(id, t, 1); }
  async function lab(sec, el, good){
    var id = sec.getAttribute('data-script'), out = false, L = $$('.lab[data-lab]', el);
    for (var li = 0; li < L.length; li++) {
      var root = L[li], type = root.getAttribute('data-lab');
      if (type === 'swipe') {
        var cards = $$('.sw-card', root), checked = false;
        for (var c = 0; c < cards.length; c++) {
          var st = txt(cards[c].querySelector('.sw-st')), tv = k(cards[c]) === key(id, st, 'true');
          if (!good && c === 0) tv = !tv;
          root.querySelector(tv ? '.sw-side.t' : '.sw-side.f').click(); await sleep(40);
          if (c < cards.length - 1) { root.querySelector('.sw-next').click(); await sleep(40); } else checked = true;
        }
        out = checked ? 'checked' : true;
      } else if (type === 'critique') {
        var claims = $$('.cr-claim', root);
        for (var q = 0; q < claims.length; q++) {
          var ct = txt(claims[q].querySelector('.cr-text')), os = $$('.cr-o', claims[q]), ri = -1, wi = -1;
          os.forEach(function(o, oi){ if (rightKey(o, id, ct + ' => ' + o.getAttribute('data-o'))) { if (ri < 0) ri = oi; } else if (wi < 0) wi = oi; });
          var pick = (!good && q === 0 && wi >= 0) ? wi : ri;
          if (pick < 0) return false;
          claims[q].click(); await sleep(40);
          var sh = $$('.gi-sh-o', root); if (!sh[pick]) return false; sh[pick].click(); await sleep(40);
        }
        out = true;
      } else if (type === 'calc') {
        var K = ks(root), unit = root.getAttribute('data-unit') || '', dec = parseInt(root.getAttribute('data-dec') || '2', 10), v = null, S = Math.pow(10, dec), n0 = -1, sg = 1;
        function has(n){ return K.indexOf(key(id, unit, (n / S).toFixed(dec))) >= 0; }
        for (var nn = 0; nn < 3000000 && n0 < 0; nn++) {                    /* outward from 0, both signs */
          if (has(nn)) n0 = nn; else if (nn && has(-nn)) { n0 = nn; sg = -1; }
        }
        if (n0 < 0) return false;
        /* the middle of the accepted values: the answer itself, not the edge of its tolerance (a reviewer read 329 for 330 as a wrong key) */
        var n1 = n0; while (n1 - n0 < K.length && has(sg * (n1 + 1))) n1++;
        v = (sg * Math.floor((n0 + n1) / 2) / S).toFixed(dec);
        if (!good) v = (parseFloat(v) * 3 + 7).toFixed(dec);
        var s = String(parseFloat(v)), keysB = $$('.cl-k', root);
        for (var ci = 0; ci < s.length; ci++) {
          var ch = s.charAt(ci), kb = ch === '-' ? byText('.cl-k', '−', root) : ch === '.' ? keysB.filter(function(b){ return !/[0-9÷×−+=C⌫]/.test(txt(b)); })[0] : byText('.cl-k', ch, root);
          if (!kb) return false; kb.click();
        }
        out = true;
      } else if (type === 'map') {
        /* tap where it sits: a tap in the middle of the right spot's part (or of another spot's, for the wrong answer);
           the first tap presses Check itself */
        var li = $$('.mp-keys li', root), want = -1, other = -1;
        li.forEach(function(x){ var s = +x.getAttribute('data-spot'); if (rightKey(x, id, txt(x))) { if (want < 0) want = s; } else if (other < 0) other = s; });
        var spot = good ? want : other, svgM = root.querySelector('.mp-stage svg');
        for (var wt = 0; wt < 50 && !svgM; wt++) { await sleep(40); svgM = root.querySelector('.mp-stage svg'); }
        var partM = svgM && svgM.querySelector('.n2-map [data-spot="' + spot + '"]');
        if (spot < 0 || !partM) return false;
        var pr = partM.getBoundingClientRect();
        partM.ownerSVGElement.dispatchEvent(new MouseEvent('click', {bubbles:true, clientX:pr.left + pr.width / 2, clientY:pr.top + pr.height / 2}));
        await sleep(60);
        out = 'checked';
      } else if (type === 'predict') {
        var w = world(root), Y = w.y || ['', '', 0, 1], pd = w.dec || 1, PK = ks(root);
        /* right: the middle of the accepted values, so a pixel either way still lands inside; wrong: the far end from them */
        var acc = grid(Y[2], Y[3], pd).filter(function(g){ return PK.indexOf(key(id, Y[1] || 'y', g)) >= 0; });
        if (!acc.length) return false;
        var mid = parseFloat(acc[Math.floor(acc.length / 2)]), pv = good ? mid : (mid - Y[2] > Y[3] - mid ? Y[2] : Y[3]);
        var svg = root.querySelector('.pr-box svg'), r = svg.getBoundingClientRect(), y = 462 - (pv - Y[2]) / (Y[3] - Y[2]) * 434;
        var o = {bubbles:true, pointerId:7, isPrimary:true, clientX:r.left + r.width * 0.5, clientY:r.top + y / 520 * r.height};
        svg.dispatchEvent(new PointerEvent('pointerdown', o)); svg.dispatchEvent(new PointerEvent('pointerup', o));
        out = true;
      } else if (type === 'explore') {
        await sleep(60);                      /* the part's model wakes when the part opens (a MutationObserver) */
        var host = sec.querySelector('.gi-model'), mw = world(host), V = mw['var'] || {min: 0, max: 10, step: 0.1}, items = mw.choice ? Object.keys(mw.choice.items || {}) : [''];
        var only = root.getAttribute('data-only'), EK = ks(root), n = root.getAttribute('data-n') || '1', md = Math.max(0, Math.ceil(-Math.log(V.step || 0.1) / Math.LN10 - 1e-9)), hit = null;
        if (only) items = [only];
        items.forEach(function(it){ if (hit) return; var g = grid(V.min, V.max, md); for (var gi = 0; gi < g.length; gi++) {
          if ((EK.indexOf(key(id, 'find' + n, it + '|' + g[gi])) >= 0) === good) { hit = [it, g[gi]]; break; } } });
        if (!hit) return false;
        var chip = byText('.ex-chip', hit[0], host); if (chip && !chip.disabled) chip.click();
        var rng = host.querySelector('.ex-range'); rng.value = hit[1]; rng.dispatchEvent(new Event('input')); await sleep(40);
        out = true;
      } else if (type === 'evidence') {
        var srcs = $$('.iv-src', root), noise = srcs.filter(function(x){ return !rightKey(x, id, txt(x.querySelector('.iv-tl'))); });
        var pins = srcs.filter(function(x){ return rightKey(x, id, txt(x.querySelector('.iv-tl'))); }).concat(good ? [] : noise.slice(0, 1));
        for (var pi = 0; pi < pins.length; pi++) { pins[pi].click(); await sleep(30); var pb = root.querySelector('.iv-pin'); if (!pb) return false; pb.click(); await sleep(30); }
        out = true;
      } else if (type === 'lineup') {
        var lw = world(root), tags = Object.keys(lw.valves || {}), sol = null;
        function reach(stt){ var seen = {}, qq = [lw.source], segs = 0; seen[lw.source] = true;
          while (qq.length) { var nd = qq.shift(); (lw.pipes || []).forEach(function(p){ if (p.valve && !stt[p.valve]) return; var ot = p.a === nd ? p.b : p.b === nd ? p.a : null; if (ot && !seen[ot]) { seen[ot] = true; qq.push(ot); segs++; } }); }
          return segs && seen[lw.goal] && !(lw.out || []).some(function(x){ return seen[x]; }); }
        for (var m = 0; m < (1 << tags.length) && !sol; m++) { var stt = {}; tags.forEach(function(t, ti){ stt[t] = !!(m & (1 << ti)); }); if (reach(stt)) sol = stt; }
        if (!sol) return false;
        if (!good) tags.forEach(function(t){ sol[t] = false; });          /* everything shut: the pump runs against nothing */
        for (var vi = 0; vi < tags.length; vi++) {
          var vb = $$('.lu-v', root).filter(function(b){ var bb = b.querySelector('b'); return bb && txt(bb) === tags[vi]; })[0]; if (!vb) return false;
          vb.click(); await sleep(30); root.querySelector(sol[tags[vi]] ? '.lu-o' : '.lu-s').click(); await sleep(30);
        }
        out = true;
      } else if (type === 'inspect') {
        var th = $$('.in-thing', root);
        if (!root.__look) return false;
        for (var ti2 = 0; ti2 < th.length; ti2++) {
          var nm = txt(th[ti2].querySelector('b')), rep = k(th[ti2]) === key(id, nm, 'report');
          if (!good && ti2 === 0) rep = !rep;
          root.__look(nm); await sleep(30);
          var bt = root.querySelector(rep ? '.in-rep' : '.in-fine'); if (!bt) return false; bt.click(); await sleep(30);
        }
        out = true;
      } else if (type === 'takeapart') {
        await sleep(60);
        var h3 = sec.querySelector('.gi-model3d'), tw = world(h3), step = root.getAttribute('data-step'), ask = root.getAttribute('data-ask'), tk = k(root);
        if (step === 'find') {
          var stage = h3.querySelector('.ta-stage'), k3 = stage && stage.__k3, names = tw.names || {};
          var pid = Object.keys(names).filter(function(p){ return (key(id, ask, names[p]) === tk) === good; })[0];
          if (!k3 || !pid) return false; k3.select(pid); await sleep(60);
        } else {
          /* the model's position carries over from step to step: the driver keeps it as it turns the handle */
          var sts = Object.keys((tw.operate && tw.operate.states) || {}), ob = $$('.ta-t', h3)[1], TA = window.__rvTa = window.__rvTa || {}, clicks = -1;
          var word = TA[id] != null ? TA[id] : ((tw.operate && tw.operate.start) || ''), wd = word, z;
          for (var cc = 0; cc <= sts.length; cc++) { wd = word; for (z = 0; z < cc; z++) wd = sts[(sts.indexOf(wd) + 1) % sts.length]; if ((key(id, ask, wd) === tk) === good) { clicks = cc; break; } }
          if (clicks < 0 || (clicks && !ob)) return false;
          for (z = 0; z < clicks; z++) { ob.click(); await sleep(40); }
          TA[id] = wd;
        }
        out = true;
      } else if (type === 'atmosphere') {
        var aw = world(root), nL = parseInt(root.getAttribute('data-levels') || '0', 10), keysA = root.querySelector('.at-keys'), lv = $$('.at-lv button', root), depth = 0;
        var at = $$('button', keysA); at[0].click(); await sleep(40);                        /* zero in fresh air, at the hatch */
        for (var lvl = 0; lvl < nL; lvl++) {
          var LK = ks(root, 'data-keys-' + lvl), dd = null;
          for (var d = 0; d < (aw.depth || 16); d++) if (LK.indexOf(key(id, 'L' + lvl, d.toFixed(1))) >= 0) { dd = d; break; }
          if (dd == null) return false;
          while (depth < dd) { lv[1].click(); depth++; await sleep(15); }
          while (depth > dd) { lv[0].click(); depth--; await sleep(15); }
          if (good) { for (var wt = 0; wt < 300 && root.querySelector('.at-bar i').style.width !== '100%'; wt++) await sleep(100); await sleep(150); }
          at[1].click(); await sleep(40);
          if (!good) break;                     /* recorded before the sample came up: a stale reading that does not count */
        }
        out = true;
      } else return false;
    }
    return out;
  }
  return {
    start: function(g){ for (var t = 0; t < 2 && !document.querySelector('.scr.on[data-script]'); t++) go(g); return 1; },   /* group pick, then the intro */     /* the try / intro screen's own button */
    groups: function(){ var gs = document.getElementById('grpScr'); return gs ? $$('[data-pick]', gs).map(function(x){ return x.getAttribute('data-pick'); }) : []; },
    what: function(){ var sec = document.querySelector('.scr.on[data-script]'); if (!sec) return {};
      return { ask: txt(sec.querySelector('h1, h2, h3') || sec).slice(0, 160), mech: sec.getAttribute('data-mech') || '', group: sec.getAttribute('data-group') || '' }; },
    current: function(){ var s = document.querySelector('.scr.on[data-script]') || $$('.scr[data-script]').filter(function(x){ return x.offsetParent; })[0]; return s ? s.getAttribute('data-script') : null; },
    ids: function(){ return $$('.scr[data-script]').map(function(s){ return s.getAttribute('data-script'); }); },
    overlay: function(on){
      var old = document.getElementById('__rvov'); if (old) old.remove();
      if (!on) return 1;
      var sec = document.querySelector('.scr.on[data-script]'); if (!sec) return 0;
      var ov = document.createElement('div'); ov.id='__rvov'; ov.style.cssText='position:absolute;left:0;top:0;width:0;height:0;z-index:99999;pointer-events:none';
      /* what the trainee taps or drops on - never a leader line, which carries data-part too */
      $$('.hot, .zone', sec).filter(function(h){ return h.tagName.toLowerCase() !== 'line'; }).forEach(function(h, i){
        var r = h.getBoundingClientRect(); if (!r.width || !r.height) return;
        var b = document.createElement('div');
        b.style.cssText = 'position:absolute;box-sizing:border-box;border:2px dashed #ff2bd6;left:'+(r.left+scrollX)+'px;top:'+(r.top+scrollY)+'px;width:'+r.width+'px;height:'+r.height+'px';
        var t = document.createElement('span'); t.textContent = (h.classList.contains('zone') ? 'zone ' : 'tap ') + (i+1);
        t.style.cssText = 'position:absolute;left:0;top:-15px;font:700 11px sans-serif;color:#fff;background:#ff2bd6;padding:0 3px';
        b.appendChild(t); ov.appendChild(b);
      });
      document.body.appendChild(ov); return 1;
    },
    /* hold: the last part is answered and its Check not pressed - next() presses it (the walk of a blind page) */
    answer: async function(good, hold){
      var sec = document.querySelector('.scr.on[data-script]'); if (!sec) return {error:'no question on screen'};
      var parts = $$('.part', sec); if (!parts.length) parts = [sec];
      var prev = null, i;
      for (i = 0; i < parts.length; i++) {
        var did = part(sec, parts[i], prev, good), lb = $$('.lab[data-lab]', parts[i]).length ? await lab(sec, parts[i], good) : false;
        if (!did && !lb) return {error:'could not answer part '+(i+1)};
        /* 2.74.1 - "how sure are you?" is answered with the last part (the script's "confidence": true) */
        var sure = $$('.sure button', sec); if (sure.length && i === parts.length - 1) sure[Math.min(1, sure.length - 1)].click();
        if (hold && i === parts.length - 1 && lb !== 'checked') {
          var cb = document.getElementById('go');
          return cb && !cb.disabled ? { held: true, vd: '' } : {error:'Check stayed off after answering part '+(i+1)};
        }
        if (lb !== 'checked' && !go()) return {error:'Check stayed off after answering part '+(i+1)};
        await sleep(60);
        if (i < parts.length - 1) { go(); await sleep(120); }                     /* "Go on": the next part opens */
        prev = parts[i];
      }
      var w = sec.querySelector('.why');
      return { ok: !!(w && w.classList.contains('good')), bad: !!(w && w.classList.contains('bad')), vd: txt(sec.querySelector('.vd')||document.body).slice(0,90) };
    },
    next: function(){ return go(); },
    /* the screen scrolled to its end, wherever it scrolls; true when anything moved (the last screen is longer than the window) */
    end: function(){
      var moved = false, els = [document.scrollingElement || document.documentElement].concat($$('body *').filter(function(e){
        return e.scrollHeight > e.clientHeight + 4 && e.offsetParent && /auto|scroll/.test(getComputedStyle(e).overflowY); }));
      els.forEach(function(e){ var b = e.scrollTop; e.scrollTop = e.scrollHeight; if (e.scrollTop > b + 4) moved = true; });
      return moved; },
    blind: function(){ return document.body.hasAttribute('data-blind'); },
    /* 2.130.0 (PM SC1, the LND preview: white words on a white card - the app's task-view.css forced a light ground under a
       Navy-theme screen) - the contrast of the words a trainee must read on the question on show, as drawn: the stem, each
       answer, the progress label, the hint. The colour is the computed one blended over every painted layer behind it (page
       ground included) and every ancestor's opacity; below 4.5:1 is a finding. Waits out the ground's own fade first
       (body transition .35 s), so a half-faded ground is never judged. */
    contrast: function(){
      return new Promise(function(done){ setTimeout(function(){
        var sec = document.querySelector('.scr.on[data-script]'), out = [];
        if (!sec) return done(out);
        var list = [].slice.call(sec.querySelectorAll('.stem, .opt, .hint, .opts-say'));
        var pill = document.querySelector('.state .part'); if (pill) list.push(pill);
        list.forEach(function(el){
          var c = inkOf(el); if (!c || c.ratio >= 4.5) return;
          out.push('"' + c.words.slice(0, 40) + '" (' + (el.className || el.tagName).toString().slice(0, 24) + ') is hard to read: contrast '
            + c.ratio.toFixed(2) + ':1 (needs 4.5:1)');
        });
        done(out);
      }, 450); });
    },
    /* the feedback after an answer (right, wrong, a hint): every line of it at least the body's size - and never under 17 px -
       and 4.5:1 against its own card, as drawn (the same blending as contrast()). Called with the answer on screen, once the
       card has stopped moving: small dark words on a dark card, a small orange hint on a pink bar are findings */
    feedback: function(state){
      return new Promise(function(done){ setTimeout(function(){
        var out = [], seenText = {}, body = parseFloat(getComputedStyle(document.body).fontSize) || 16, least = Math.max(17, body);
        var list = [].slice.call(document.querySelectorAll('.why.on p, .why.on li, .why.on .vd, .why.on b, .why.on .later, .why.on .brief, .scr.on .hint'));
        list.forEach(function(el){
          var c = inkOf(el); if (!c || seenText[c.words + el.className]) return; seenText[c.words + el.className] = 1;
          var size = parseFloat(getComputedStyle(el).fontSize) || 0, label = '"' + c.words.slice(0, 40) + '" (' + (el.className || el.tagName).toString().slice(0, 24) + ')';
          if (c.ratio < 4.5) out.push('the feedback ' + label + ' is hard to read after a ' + state + ' answer: contrast ' + c.ratio.toFixed(2) + ':1 (needs 4.5:1)');
          if (size < least - .01) out.push('the feedback ' + label + ' is small after a ' + state + ' answer: ' + size + ' px (needs ' + least + ' px, the body\\'s size)');
        });
        done(out);
      }, 450); });
    },
    /* the right answer, marked where it is, after a wrong answer: a choice, a card on its place, a tap area. The page's own
       keys say which are right; what the screen then shows of them is its mark (a class the engine puts on a right item, or
       a card moved to its place and amber). Nothing is asked of a page that keeps the right answer for the debrief. */
    marked: function(){
      var sec = document.querySelector('.scr.on[data-script]'); if (!sec) return { debrief: false, wrong: 0, right: 0 };
      var rightMark = '.right, .missed, .fixed, .ok, .out, .mark-right, .hot.show, .shown';
      var br = $$('.why.on .brief', sec).concat($$('.why.on .brief', document)).filter(function(e){ return e.getClientRects().length; })[0];
      return { debrief: document.body.getAttribute('data-reveal') === 'debrief',
        brief: br ? (br.textContent || '').replace(/\\s+/g, ' ').trim() : '',
        wrong: $$('.wrong, .no', sec).length,
        /* a mark of the right answer on something the trainee did not choose, or a card moved to its place */
        leaked: $$('.opt.right, .hot.right', sec).filter(function(e){ return !e.classList.contains('sel'); }).concat($$('.missed, .fixed', sec))
          .filter(function(e){ return e.getClientRects().length; }).length,
        right: $$(rightMark, sec).filter(function(e){ return e.getClientRects().length; }).length };
    },
    /* on a question with a picture: every choice and the question's own words above the Check bar, at the window's size
       (nothing is scrolled to find them) - the picture is what has to give way. A list that scrolls by design (a document to
       check, a long order, the claims of a critique) is not judged here: beside a picture the question is not answered on
       (.instrument), what is under the bar with the picture taken away too is the list's own length, not the picture's
       (SCMA M05 q10: seven long cards to build a plan ran under the bar at 1024 x 768 with no picture at all) */
    reach: function(){
      var sec = document.querySelector('.scr.on[data-script]'), dock = document.getElementById('dock'), out = [];
      if (!sec || !dock || dock.classList.contains('off') || getComputedStyle(dock).display === 'none') return out;
      if (!sec.querySelector('.instrument, .ga, img')) return out;
      var top = dock.getBoundingClientRect().top, vh = window.innerHeight;
      window.scrollTo(0, 0);
      var vis = function(e){ var r = e.getBoundingClientRect(); return !!(e.getClientRects().length && r.width > 4 && r.height > 4 && getComputedStyle(e).visibility !== 'hidden'); };
      var low = function(e){ var r = e.getBoundingClientRect(); return r.bottom > top + 1; };
      var under = $$('.stem, .opt, .chip, .zone, .row, .hot', sec).filter(function(e){
        return vis(e) && !e.closest('.why') && !e.closest('.part:not(.on)') && !(e.classList.contains('hot') && e.tagName.toLowerCase() === 'line') && low(e);
      });
      var pic = [].slice.call(sec.children).filter(function(c){ return c.classList.contains('instrument'); })[0];
      if (pic && under.length) {             /* the question as it is laid out with no picture: taken out, its layout too */
        var nx = pic.nextSibling, dp = sec.getAttribute('data-pic');
        sec.removeChild(pic); sec.removeAttribute('data-pic');
        var own = under.filter(low);
        sec.insertBefore(pic, nx); if (dp !== null) sec.setAttribute('data-pic', dp);
        under = under.filter(function(e){ return own.indexOf(e) < 0; });
      }
      under.forEach(function(e){
        var r = e.getBoundingClientRect(), t = (e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 30) || e.className;
        if (r.top < vh) out.push('"' + t + '" is under the Check bar at ' + window.innerWidth + ' x ' + vh + ' (its foot ' + Math.round(r.bottom) + ' px, the bar starts at ' + Math.round(top) + ' px)');
        else out.push('"' + t + '" is below the screen at ' + window.innerWidth + ' x ' + vh + ' (starts at ' + Math.round(r.top) + ' px)');
      });
      return out;
    },
    /* the question's own title, after the answer is checked and the page has settled: not under the sticky top bar, not scrolled
       off the screen (a tall drawing pushed the title up to bring the verdict into view) */
    titleClear: function(){
      var sec = document.querySelector('.scr.on[data-script]'), bar = document.querySelector('.state'), out = [];
      /* a full-width tap-the-place drawing is sized to leave room for its verdict; other tall pages scroll by design */
      if (!sec || sec.getAttribute('data-mech') !== 'hotspot' || sec.hasAttribute('data-pic')) return out;
      var h = sec.querySelector('.q'); if (!h || !h.getClientRects().length) return out;
      var r = h.getBoundingClientRect(), under = bar ? bar.getBoundingClientRect().bottom : 0;
      if (r.top < under - 1) out.push('the question title is under the top bar after Check at ' + window.innerWidth + ' x ' + window.innerHeight + ' (its top ' + Math.round(r.top) + ' px, the bar ends at ' + Math.round(under) + ' px)');
      return out;
    },
    /* a choice or card marked right, wrong or moved says so with a glyph AND a word after it (not colour alone); a label box on a
       drawing is too small for the word and is left to the verdict under it */
    words: function(){
      var out = [], seen = {}, sec = document.querySelector('.scr.on[data-script]'); if (!sec) return out;
      /* the letter in front of a choice is a plain letter: not a filled disc, however the choice is marked */
      var o1 = $$('.opt', sec).filter(function(e){ return e.getClientRects().length; })[0];
      if (o1) {
        var b = getComputedStyle(o1, '::before'), bg = cparse(b.backgroundColor), rad = parseFloat(b.borderTopLeftRadius) || 0, w = parseFloat(b.width) || 0;
        if (bg && bg.a > 0.05 && w > 0 && w <= 60 && (b.borderTopLeftRadius.indexOf('%') > 0 ? rad >= 40 : rad >= w / 2 - 1))
          out.push('the letter in front of a choice is a filled circle (' + b.backgroundColor + ') - use a plain bold letter');
      }
      $$('.opt.right, .opt.wrong, .opt.ok, .opt.no, .chip.right, .chip.wrong, .chip.fixed', sec).forEach(function(e){
        if (e.closest('.lbox') || !e.getClientRects().length) return;
        var c = getComputedStyle(e, '::after').content || '';
        if (/[A-Za-z]{3,}/.test(c) && /[\\u2713\\u2715\\u21BB]/.test(c)) return;
        var k = e.className; if (seen[k]) return; seen[k] = 1;
        out.push('"' + (e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 30) + '" (' + k + ') is marked by colour without a glyph and a word');
      });
      return out;
    },
    /* no stripe down the left side of a card: a left border of 3 px or more that is wider than the element's other sides or
       another colour than they are, or an inset shadow that is a bar from the left edge. A stripe is how generated interfaces
       say "this is a callout"; here right and wrong are the whole choice - its fill and outline - with a glyph and a word. */
    stripes: function(){
      var out = [], seen = {};
      function px(v){ return parseFloat(v) || 0; }
      $$('body *').forEach(function(e){
        var r = e.getBoundingClientRect(); if (r.width < 20 || r.height < 10 || !e.getClientRects().length) return;
        var cs = getComputedStyle(e); if (cs.visibility === 'hidden' || cs.display === 'none') return;
        var l = px(cs.borderLeftWidth), t = px(cs.borderTopWidth), rt = px(cs.borderRightWidth), b = px(cs.borderBottomWidth);
        var why = '';
        if (l >= 3 && cs.borderLeftStyle !== 'none' && (l - Math.max(t, rt, b) >= 2 || (cs.borderLeftColor !== cs.borderTopColor && t >= 1)))
          why = 'a ' + l + ' px left border ' + cs.borderLeftColor + ' against ' + t + ' px ' + cs.borderTopColor + ' on its other sides';
        if (!why && cs.boxShadow && cs.boxShadow !== 'none') {
          cs.boxShadow.split(/,(?![^(]*\\))/).forEach(function(s){
            var m = s.match(/inset/) && s.replace(/rgba?\\([^)]*\\)/, '').match(/(-?[\\d.]+)px\\s+(-?[\\d.]+)px\\s+([\\d.]+)px(?:\\s+([\\d.]+)px)?/);
            if (m && parseFloat(m[1]) >= 3 && parseFloat(m[2]) === 0 && parseFloat(m[3]) === 0 && !parseFloat(m[4] || 0)) why = 'an inset shadow ' + m[1] + ' px wide down its left edge';
          });
        }
        if (!why) return;
        var tag = (e.tagName + '.' + (e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className)).slice(0, 40);
        if (!seen[tag + why]) { seen[tag + why] = 1; out.push('a stripe down the left side of ' + tag + ' (' + why + ') - show it by the whole choice, a glyph and a word'); }
      });
      return out;
    },
    /* no pill badge and no glyph on a filled disc: a status is a plain glyph and a word in the page's own type. Looks at every
       element and its ::before / ::after; a button, a progress bar, a dial and a pin are controls or drawn marks, not badges */
    badges: function(){
      var out = [], seen = {};
      function lit(v){ var c = cparse(v); return !!c && c.a > 0.05; }
      function px(v){ return parseFloat(v) || 0; }
      $$('body *').forEach(function(e){
        if (e.closest('svg, .bar, .dial, .lo-tok, .dw-mark, .grp-dot, .rip, .try-tap, .tl-ghost, #dock, .state .bar')) return;
        if (!e.getClientRects().length) return;
        var control = e.matches('button, [role=button], input, select');      // a control's own shape is its button; what it holds counts
        ['', '::before', '::after'].forEach(function(ps){
          if (control && !ps) return;
          var cs = getComputedStyle(e, ps);
          if (cs.display === 'none' || cs.visibility === 'hidden') return;
          var words = '', w, h;
          if (ps) {
            var c = cs.content; if (!c || c === 'none' || c === 'normal') return;
            words = c.replace(/^["']|["']$/g, ''); if (!words) return;
            w = px(cs.width); h = px(cs.height);
            if (!w || !h) { w = words.length * px(cs.fontSize) * .6 + px(cs.paddingLeft) + px(cs.paddingRight); h = px(cs.fontSize) * 1.3 + px(cs.paddingTop) + px(cs.paddingBottom); }
          } else {
            var r = e.getBoundingClientRect(); w = r.width; h = r.height;
            words = Array.prototype.filter.call(e.childNodes, function(n){ return n.nodeType === 3; }).map(function(n){ return n.textContent; }).join('').trim();
          }
          if (!words || w < 10 || h < 10 || h > 64) return;
          var rad = Math.min.apply(null, ['borderTopLeftRadius', 'borderTopRightRadius', 'borderBottomLeftRadius', 'borderBottomRightRadius'].map(function(k){
            var v = cs[k]; return v.indexOf('%') > 0 ? parseFloat(v) / 100 * Math.min(w, h) : px(v); }));
          if (rad < Math.min(w, h) / 2 - 1.5) return;
          var painted = lit(cs.backgroundColor), outlined = px(cs.borderTopWidth) >= 1 && cs.borderTopStyle !== 'none' && lit(cs.borderTopColor);
          if (!painted && !outlined) return;
          var round = Math.abs(w - h) <= 4, tag = (e.tagName + '.' + (typeof e.className === 'string' ? e.className : '') + ps).slice(0, 40);
          if (seen[tag]) return; seen[tag] = 1;
          out.push((round ? 'a glyph or number on a filled circle: ' : 'a pill badge: ') + tag + ' "' + words.slice(0, 20) + '" - a plain glyph and a word in the type, no disc or pill');
        });
      });
      return out;
    },
    /* the feedback box never covers or clips a choice: no choice, card or row of the question overlaps it, and none sits flush
       against it (under 6 px) with the box below */
    clipped: function(){
      var sec = document.querySelector('.scr.on[data-script]'), out = [];
      if (!sec) return out;
      function vis(e){ var r = e.getBoundingClientRect(); return !!(e.getClientRects().length && r.width > 4 && r.height > 4 && getComputedStyle(e).visibility !== 'hidden'); }
      var fb = $$('.why.on', document).filter(vis)[0]; if (!fb) return out;
      var f = fb.getBoundingClientRect();
      $$('.opt, .chip, .row, .zone', sec).forEach(function(e){
        if (!vis(e) || e.closest('.why') || e.closest('.part:not(.on):not(.past)') || e.closest('.tray.spent')) return;
        var r = e.getBoundingClientRect(), t = (e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 30) || e.className;
        var ox = Math.min(r.right, f.right) - Math.max(r.left, f.left), oy = Math.min(r.bottom, f.bottom) - Math.max(r.top, f.top);
        if (ox > 4 && oy > 1) out.push('"' + t + '" is covered by the feedback box (' + Math.round(oy) + ' px of it)');
        else if (ox > 4 && r.top < f.top && f.top - r.bottom < 6) out.push('"' + t + '" sits flush against the feedback box (' + Math.round(f.top - r.bottom) + ' px apart)');
      });
      return out;
    },
    /* every tap area at least 44 x 44 px as drawn (L42) - a port on a photograph included. A tap area is what the trainee taps:
       a choice, a card, a drop zone, a hot spot of a picture (never a leader line) */
    taps: function(){
      var sec = document.querySelector('.scr.on[data-script]'), out = [];
      if (!sec) return out;
      $$('.opt, .chip, .zone, .hot, .sw-side, .lu-v, .in-thing', sec).forEach(function(e){
        if (e.tagName.toLowerCase() === 'line' || e.closest('.why') || !e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') return;
        var r = e.getBoundingClientRect(); if (r.width < 1 && r.height < 1) return;
        if (r.width < 43.5 || r.height < 43.5) out.push('a tap area (' + (e.className.baseVal !== undefined ? e.className.baseVal : e.className).toString().slice(0, 20) + ' "' + ((e.getAttribute('data-name') || e.getAttribute('data-val') || e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 24)) + '") is ' + Math.round(r.width) + ' x ' + Math.round(r.height) + ' px - under 44 x 44 (L42)');
      });
      return out;
    },
    done: function(){ return window.__rvDone; },
    /* 2.50.1 (M01 benchmark: three re-reviews were spent on these) - every leader line of the question on screen, as the
       engine placed it: it must end ON something drawn of the part it names, and cross no words but its own box's */
    leaders: function(){
      var sec = document.querySelector('.scr.on[data-script]'); if (!sec) return [];
      var svg = sec.querySelector('svg.taskfig'), f = svg && svg.__kit, out = [];
      function pt(line, which){ var p = line.ownerSVGElement.createSVGPoint(); p.x = +line.getAttribute(which==1?'x1':'x2'); p.y = +line.getAttribute(which==1?'y1':'y2');
        return p.matrixTransform(line.getScreenCTM()); }
      function shown(el){ for (var e = el; e && e.nodeType === 1; e = e.parentNode) { var cs = getComputedStyle(e);
        if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return false; } return true; }
      function crosses(a, b, r){            /* segment a-b through rectangle r (1 px inside its edges) */
        var x0 = r.left + 1, x1 = r.right - 1, y0 = r.top + 1, y1 = r.bottom - 1, t0 = 0, t1 = 1, dx = b.x - a.x, dy = b.y - a.y;
        var ps = [-dx, dx, -dy, dy], qs = [a.x - x0, x1 - a.x, a.y - y0, y1 - a.y];
        if (x1 <= x0 || y1 <= y0) return false;
        for (var i = 0; i < 4; i++) { if (ps[i] === 0) { if (qs[i] < 0) return false; } else { var t = qs[i] / ps[i];
          if (ps[i] < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; } } }
        return t1 - t0 > 0.02;
      }
      function name(id){ var b = sec.querySelector('.lbox[data-val="' + id + '"]'); return b ? (b.getAttribute('data-name') || id) : id; }
      $$('line[data-part]', sec).forEach(function(ln){
        if (!shown(ln)) return;
        var id = ln.getAttribute('data-part'), a = pt(ln, 1), b = pt(ln, 2), own = f && f.parts && f.parts[id] && f.parts[id].g;
        $$('svg.taskfig text, .lbox', sec).forEach(function(t){
          if (!shown(t) || (t.classList.contains('lbox') && t.getAttribute('data-val') === id)) return;
          if (own && own.contains(t)) return;              /* its own part's words: the leader is meant to reach them */
          if (t.closest && t.closest('.lbox[data-val="' + id + '"]')) return;
          var words = (t.textContent || '').replace(/\\s+/g, ' ').trim();
          if (!words && !t.classList.contains('lbox')) return;
          if (crosses(a, b, t.getBoundingClientRect())) out.push('the leader to "' + name(id) + '" crosses ' + (t.classList.contains('lbox') ? 'the label box of "' + (t.getAttribute('data-name') || t.getAttribute('data-val')) + '"' : 'the words "' + words.slice(0, 30) + '"'));
        });
        var part = f && f.parts && f.parts[id];
        if (part && part.g) {                /* its end on something painted of its part, within 8 px */
          var best = 1e9;
          $$('*', part.g).forEach(function(e){
            if (!e.getBBox || e.tagName === 'g' || !shown(e)) return;
            var cs = getComputedStyle(e); if (e.classList.contains('hit') || (cs.fill === 'none' && cs.stroke === 'none')) return;
            var r = e.getBoundingClientRect(); if (!r.width && !r.height) return;
            var ddx = Math.max(r.left - b.x, 0, b.x - r.right), ddy = Math.max(r.top - b.y, 0, b.y - r.bottom);
            best = Math.min(best, Math.sqrt(ddx * ddx + ddy * ddy));
          });
          if (best > 8 && best < 1e9) out.push('the leader to "' + name(id) + '" ends ' + Math.round(best) + ' px from anything drawn of its part');
        }
      });
      return out;
    }
  };
})();`;

async function tasks(tiles, failures) {
  const pages = [];
  for (const d of ['tasks', 'assessment']) {
    const dir = join(MDIR, d);
    if (!existsSync(dir)) continue;
    // a simulator task (sim1_*.html, sim_tasks.py) has no questions to answer and grade here: test_sim_tasks.py drives it
    for (const f of readdirSync(dir).sort()) if (f.endsWith('.html') && !/answer_key/i.test(f) && !/^sim\d+_/i.test(f)) pages.push(join(dir, f));
  }
  for (const page of pages) {
    const url = pathToFileURL(page).href, name = basename(page), tp = Date.now(), sp = slept, wp = waited;
    const rel = basename(dirname(page)) + '/' + name, pid = WALK ? pageId(rel) : '', fp = (stamp[pid] || {}).fingerprint || '';
    /* 2.63.3 - a page unchanged in everything it loads since it graded clean keeps its pictures and is not answered again */
    let pkey = '';
    try { const src = readFileSync(page, 'utf8'); pkey = sha(ENGINE + '|' + src + '|' + loads(src, dirname(page)) + '|' + !!opt.asked); } catch {}
    const was = shotIndex.pages[name];
    if (WALK) {                 // the walk keeps its own pictures: a page walked clean, the same in this script's eyes and the review's
      const old = walkedBefore[pid];
      /* 2.125.0 - only a walk that says which questions the page has (ids): an older one could have left some out unseen */
      if (old && pkey && fp && old.key === pkey && old.fingerprint === fp && Array.isArray(old.ids) && picturesOf(old).length
          && picturesOf(old).every(f => existsSync(join(WALK, f)))) {
        walked[pid] = old;
        reused += picturesOf(old).length;
        note('task ' + name + ' (kept)', tp);
        continue;
      }
      rmSync(join(WALK, 'tasks', pid), { recursive: true, force: true });
    } else if (SHOTS && pkey && was && was.key === pkey) {
      const olds = (was.tiles || []).map(cachedTile);
      if (olds.length && olds.every(Boolean)) {
        olds.forEach((t, i) => tiles.push(Object.assign(t, { id: was.tiles[i], reused: true })));
        reused += olds.length;
        kept.pages[name] = was;
        note('task ' + name + ' (kept)', tp);
        continue;
      }
    }
    const before = tiles.length, nf = failures.length;
    await load(url);
    await evaluate(DRIVER);
    const ids = await evaluate('__rv.ids()');
    const blind = await evaluate('__rv.blind()');
    /* the walk goes through every group of a page whose questions differ per group; a question shared by the groups is
       photographed and judged in the first one that shows it */
    const groups = WALK ? await evaluate('__rv.groups()') : [];
    const qs = {}, order = [], result = [];
    let first = true;
    for (const g of (groups.length ? groups : [null])) {
      // pass 1: asked (with the overlay), then wrong; pass 2 (a fresh load): right
      for (const good of [false, true]) {
        if (g !== null && !good) await evaluate('try { localStorage.clear(); } catch (e) {}');     // the group kept from the run before
        if (!first || g !== null) { await load(url); await evaluate(DRIVER); }
        first = false;
        await click(`__rv.start(${JSON.stringify(g)})`);
        await pause(200);
        for (let n = 0; n < ids.length; n++) {
          const q = await evaluate('__rv.current()');
          if (!q) break;
          await evaluate(SETTLE); await pause(150); await evaluate(SETTLE);
          if (WALK && !qs[q]) { qs[q] = Object.assign({ of: g, shots: {}, said: {} }, await evaluate('__rv.what()')); order.push(q); }
          const mine = !WALK || qs[q].of === g;
          if (!good && mine) {  // 2.63.3: judged once the course font is in and laid out (two frames) - as on the quiet tablet
            await evaluate(`(document.fonts ? document.fonts.ready : Promise.resolve()).then(function(){ return new Promise(function(r){
              requestAnimationFrame(function(){ requestAnimationFrame(function(){ r(1); }); }); }); })`);
            await evaluate(SETTLE);
            for (const x of await evaluate('__rv.leaders()')) failures.push(`${name} ${q}: ${x}`);
            for (const x of await evaluate('__rv.contrast()')) failures.push(`${name} ${q}: ${x}`);   // 2.130.0: words a trainee cannot read
            /* the question whole above the Check bar at both tablet sizes, and a tap area a thumb can hit */
            for (const [w, h] of [[W, H], [1024, 768]]) {
              if (w !== W || h !== H) await size(w, h);
              for (const x of await evaluate('__rv.reach()')) failures.push(`${name} ${q}: ${x}`);
              if (w === W && h === H) for (const x of await evaluate('__rv.taps()')) failures.push(`${name} ${q}: ${x}`);
            }
            await size(W, H);
            for (const x of await evaluate('__rv.stripes()')) failures.push(`${name} ${q}: as asked, ${x}`);
            for (const x of await evaluate('__rv.badges()')) failures.push(`${name} ${q}: as asked, ${x}`);
          }
          if (!WALK && opt.asked && good) tiles.push({ id: `${name}/${q}/asked`, label: `${name} ${q} - as asked`, png: await shot() });
          if (WALK && mine && good) {          // as asked, at both sizes a tablet in the room may have
            qs[q].shots.asked = keep(pid, `${safe(q)}_1_asked.png`, await small(W, H));
            await size(1024, 768);
            qs[q].shots.asked_1024 = keep(pid, `${safe(q)}_2_asked_1024x768.png`, await small(1024, 768));
            await size(W, H);
          }
          const r = await evaluate(`__rv.answer(${good}${WALK && blind ? ', true' : ''})`);   // a blind page: next() records it
          await mark();
          await pause(220); await evaluate(SETTLE); await pause(80);
          if (!good) await evaluate('__rv.overlay(true)');      // the tap areas and drop zones, outlined on the wrong-answer screen
          if (mine && !r.error && !blind) {
            for (const x of await evaluate(`__rv.feedback(${JSON.stringify(good ? 'right' : 'wrong')})`)) failures.push(`${name} ${q}: ${x}`);
            for (const x of await evaluate('__rv.titleClear()')) failures.push(`${name} ${q}: after a ${good ? 'right' : 'wrong'} answer, ${x}`);
            for (const x of await evaluate('__rv.stripes()')) failures.push(`${name} ${q}: after a ${good ? 'right' : 'wrong'} answer, ${x}`);
            for (const x of await evaluate('__rv.words()')) failures.push(`${name} ${q}: after a ${good ? 'right' : 'wrong'} answer, ${x}`);
            for (const x of await evaluate('__rv.badges()')) failures.push(`${name} ${q}: after a ${good ? 'right' : 'wrong'} answer, ${x}`);
            for (const x of await evaluate('__rv.clipped()')) failures.push(`${name} ${q}: after a ${good ? 'right' : 'wrong'} answer, ${x}`);
            if (!good) {             // a wrong answer: the right one is marked on its place - unless the page keeps it for the debrief
              const m = await evaluate('__rv.marked()');
              if (!m.debrief && m.right === 0) failures.push(`${name} ${q}: after a WRONG answer the right answer is not marked on its place`);
              /* a page under the debrief rule keeps the right answer off the tablet: its wrong-answer feedback must still say what
                 to look at again - the question's brief reason, shown and more than a word or two (its colour and size are judged above) */
              if (m.debrief && m.leaked > 0)
                failures.push(`${name} ${q}: after a WRONG answer the page keeps the right answer for the debrief, but marks ${m.leaked} thing(s) the trainee did not choose as right (only the trainee's own choices may be marked)`);
              if (m.debrief && m.brief.split(' ').filter(Boolean).length < 4)
                failures.push(`${name} ${q}: after a WRONG answer the page keeps the right answer for the debrief, but shows no reason saying what to look at again (the brief reason is ${m.brief ? 'only "' + m.brief + '"' : 'missing'})`);
            }
          }
          if (r.error) {
            failures.push(`${name} ${q}: answered ${good ? 'right' : 'wrong'} by the script - ${r.error}`);
            if (!WALK) tiles.push({ id: `${name}/${q}/${good ? 'right' : 'wrong'}`, label: `${name} ${q} - could not be answered ${good ? 'right' : 'wrong'}: ${r.error}`, png: await shot() });
            break;
          } else if (!mine) { /* graded with the group that showed it first */ }
          else if (!blind && good && !r.ok) failures.push(`${name} ${q}: the RIGHT answer (by its own keys) was graded not right - "${r.vd}"`);
          else if (!blind && !good && !r.bad) failures.push(`${name} ${q}: a WRONG answer was graded right - "${r.vd}"`);
          if (!WALK && !opt.asked) tiles.push({ id: `${name}/${q}/${good ? 'right' : 'wrong'}`, label: `${name} ${q} - answered ${good ? 'RIGHT' : 'WRONG'} and checked: "${r.vd || ''}"`
                       + (good ? '' : ' (pink: every tap area / drop zone, review overlay only)'), png: await shot() });
          if (WALK && mine) {
            const k = good ? 'right' : 'wrong';
            qs[q].shots[k] = keep(pid, `${safe(q)}_${good ? 4 : 3}_${k}.png`, await small(W, H));
            qs[q].said[k] = r.vd || '';
          }
          if (!good) await evaluate('__rv.overlay(false)');
          await click('__rv.next()');
          await pause(180);
        }
        if (blind) {                     // what a blind page graded is in its report to the classroom, one item a question
          let rep = null;
          for (let k = 0; k < 20 && !rep; k++) { rep = await evaluate('__rv.done()'); if (!rep) await pause(100); }
          if (!rep) failures.push(`${name}: a blind page never reported its result (gb-task-done) after the ${good ? 'right' : 'wrong'} answers`);
          else (rep.items || []).forEach((it, i) => {
            if (good && !it.ok) failures.push(`${name} ${ids[i] || i + 1}: the RIGHT answer (by its own keys) was graded not right - its report says ok: false`);
            if (!good && it.ok) failures.push(`${name} ${ids[i] || i + 1}: a WRONG answer was graded right - its report says ok: true`);
          });
        }
        if (WALK) {                      // the screen the set ends on, after this run's answers
          await evaluate(SETTLE); await pause(250); await evaluate(SETTLE);
          const what = (g !== null ? `group ${g}: ` : '') + `the last screen, after every answer ${good ? 'RIGHT' : 'WRONG'}`;
          const stem = `result_${g !== null ? safe(g) + '_' : ''}${good ? 'right' : 'wrong'}`;
          result.push({ state: what, file: keep(pid, `${stem}.png`, await small(W, H)) });
          if (await evaluate('__rv.end()')) {       // longer than the window: its end too, where a way onward would be
            await pause(150); await evaluate(SETTLE);
            result.push({ state: what.replace('the last screen', 'the end of the last screen'), file: keep(pid, `${stem}_end.png`, await small(W, H)) });
          }
        }
      }
    }
    /* 2.125.0 - a question the walk did not show whole (never reached: the walk broke off before it; a picture short;
       an id that names the same picture files as another's) is named in tasks.json. The review has no picture of it,
       so no reviewer can pass it, and this run fails */
    const missed = [];
    if (WALK) {
      const names = ids.map(safe);
      for (const q of [...new Set(ids)]) {
        const lost = !qs[q] ? ['never shown'] : STATES.filter(([k]) => !qs[q].shots[k]).map(([k]) => 'no picture ' + k);
        if (names.filter(x => x === safe(q)).length > 1) lost.push('its id names the same pictures as another question\'s');
        if (lost.length) missed.push({ id: q, why: lost.join(', ') });
      }
      if (missed.length) failures.push(`${name}: the walk did not show every question whole - ${missed.map(m => `${m.id} (${m.why})`).join('; ')}`);
    }
    note('task ' + name, tp, { questions: ids.length, slept: (slept - sp) / 1000, waited: (waited - wp) / 1000 });
    if (WALK) {
      walked[pid] = { file: rel, fingerprint: fp, key: failures.length === nf ? pkey : '', blind, groups, ids, missed,
        questions: order.map(q => ({ id: q, ask: qs[q].ask || '', mech: qs[q].mech || '', group: qs[q].group || '',
          states: STATES.filter(([k]) => qs[q].shots[k]).map(([k, state]) => ({ state: (blind && STATES_BLIND[k]) || state, file: qs[q].shots[k], said: qs[q].said[k] || '' })) })),
        result };
    } else if (pkey && failures.length === nf) kept.pages[name] = { key: pkey, tiles: tiles.slice(before).map(t => t.id) };
  }
}

/* ------------------------------------------------------------------ the sheets */
async function sheets(tiles) {
  mkdirSync(OUT, { recursive: true });
  const manPath = join(OUT, 'manifest.json');
  const basePath = join(opt.base ? resolve(opt.base) : OUT, 'manifest.json');     // --base: compare with the last review's folder
  const before = existsSync(basePath) ? JSON.parse(readFileSync(basePath, 'utf8')) : {};
  /* "changed" is judged on a fingerprint - the screen's mean grey in 16 x 16 px cells - not on the bytes: a pipe's flow or a
     gas cloud's drift is never caught at the same phase twice, and the fingerprint does not see it; a word, a moved part,
     a label or a colour changes the cells it is in */
  await load('about:blank');
  const fps = await evaluate(`(async function(){ var out=[], data=${JSON.stringify(tiles.map(t => t.png.toString('base64')))};
    var c=document.createElement('canvas'); c.width=${Math.ceil(W / 16)}; c.height=${Math.ceil(H / 16)}; var x=c.getContext('2d');
    for (var i=0;i<data.length;i++){ var im=new Image(); im.src='data:image/png;base64,'+data[i]; await im.decode();
      x.drawImage(im,0,0,c.width,c.height); var d=x.getImageData(0,0,c.width,c.height).data, g=[];
      for (var j=0;j<d.length;j+=4) g.push(Math.round((d[j]+d[j+1]+d[j+2])/3));
      out.push(g); }
    return out; })()`);
  const now = {};
  tiles.forEach((t, i) => { t.fp = fps[i]; now[t.id] = Buffer.from(t.fp).toString('base64'); });
  /* 2.63.2 - and on the slide's source: its figure's spec and its pictures. figure_fit re-fits a drawing after the review by
     a few px - under the fingerprint's 8 grey levels - and QA asked whether the changed figure was re-reviewed (IGF M12 s02,
     M14 s05: "no screen changed since the last review"). A changed spec or picture is a changed screen */
  const srcPath = join(OUT, 'manifest_src.json'), srcBase = join(opt.base ? resolve(opt.base) : OUT, 'manifest_src.json');
  const srcBefore = existsSync(srcBase) ? JSON.parse(readFileSync(srcBase, 'utf8')) : {}, srcNow = {};
  tiles.forEach(t => { if (t.src) srcNow[t.id] = t.src; });
  const differs = t => {
    if (!before[t.id]) return true;
    if (t.src && srcBefore[t.id] && srcBefore[t.id] !== t.src) return true;
    const a = Buffer.from(before[t.id], 'base64');
    if (a.length !== t.fp.length) return true;
    let worst = 0;
    for (let i = 0; i < a.length; i++) worst = Math.max(worst, Math.abs(a[i] - t.fp[i]));
    return worst > 8;
  };
  /* 2.63.3 - the parts of a paged slide are changed together: one part changed puts every part of it on the sheets */
  const slideOf = t => t.id.replace(/#\d+$/, '');
  const changedSlides = new Set(tiles.filter(differs).map(slideOf));
  const show = opt.all ? tiles : tiles.filter(t => changedSlides.has(slideOf(t)));
  if (SHOTS) {                  // the pictures kept for the next run: this run's screens only
    mkdirSync(SHOTS, { recursive: true });
    for (const t of tiles) {
      if (!t.reused) writeFileSync(join(SHOTS, tileFile(t.id)), t.png);
      kept.tiles[t.id] = { label: t.label, src: t.src || '' };
    }
    const want = new Set(Object.keys(kept.tiles).map(tileFile));
    for (const f of readdirSync(SHOTS)) if (f.endsWith('.png') && !want.has(f)) rmSync(join(SHOTS, f), { force: true });
    writeFileSync(join(SHOTS, 'index.json'), JSON.stringify(kept, null, 1));
  }
  for (const f of readdirSync(OUT)) if (/^sheet_\d+\.png$/.test(f)) rmSync(join(OUT, f));
  const LBL = 30, out = [];
  /* the sheet is a page of files, never a data: URL - one with a photo slide passed Chrome's 2 MB limit and came out black */
  const tmpDir = join(profile, 'sheet');
  mkdirSync(tmpDir, { recursive: true });
  for (let i = 0; i < show.length; i += 2) {
    const pair = show.slice(i, i + 2);
    pair.forEach((t, k) => writeFileSync(join(tmpDir, `t${i + k}.png`), t.png));
    const html = '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body style="margin:0;background:#111">' + pair.map((t, k) =>
      `<div style="height:${LBL}px;font:700 16px/30px sans-serif;color:#fff;background:#333;padding:0 10px;white-space:nowrap;overflow:hidden">${t.label.replace(/</g, '&lt;')}</div>` +
      `<img style="display:block;width:${W}px;height:${H}px" src="t${i + k}.png">`).join('') + '</body></html>';
    const hh = pair.length * (H + LBL);
    writeFileSync(join(tmpDir, `s${i}.html`), html);
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: hh, deviceScaleFactor: 1, mobile: false });
    await load(pathToFileURL(join(tmpDir, `s${i}.html`)).href);
    const png = await shot(hh);
    const f = join(OUT, `sheet_${String(out.length + 1).padStart(2, '0')}.png`);
    writeFileSync(f, png);
    out.push({ file: basename(f), screens: pair.map(t => t.label) });
  }
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  writeFileSync(manPath, JSON.stringify(now, null, 1));
  writeFileSync(srcPath, JSON.stringify(srcNow, null, 1));
  return { out, total: tiles.length, shown: show.length };
}

/* ------------------------------------------------------------------ run */
let code = 2;
try {
  ws = new WebSocket(await connect());
  await new Promise((res, rej) => { ws.addEventListener('open', res); ws.addEventListener('error', () => rej(new Error('websocket'))); });
  ws.addEventListener('message', ev => {
    const m = JSON.parse(typeof ev.data === 'string' ? ev.data : Buffer.from(ev.data).toString());
    if (m.id && waiting.has(m.id)) { const w = waiting.get(m.id); waiting.delete(m.id); m.error ? w.rej(new Error(w.method + ': ' + m.error.message)) : w.res(m.result); }
    else if (m.method) handlers.forEach(h => h(m));
  });
  await send('Page.enable'); await send('Runtime.enable');
  if (!opt['fixed-waits']) await send('Page.addScriptToEvaluateOnNewDocument', { source: TIMERS });   // before the page's own scripts
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  /* 2.63.3 - --cpu-throttle=N: the page runs N times slower, as on a busy computer (the test of item 9: leader lines placed
     under load the way they are on a quiet one) */
  if (Number(opt['cpu-throttle']) > 1) await send('Emulation.setCPUThrottlingRate', { rate: Number(opt['cpu-throttle']) });
  const tiles = [], failures = [];
  let t0 = Date.now(), s0 = slept, w0 = waited;
  const lap = (what, extra) => { note(what, t0, Object.assign({ slept: (slept - s0) / 1000, waited: (waited - w0) / 1000 }, extra || {}));
    t0 = Date.now(); s0 = slept; w0 = waited; };
  /* 2.73.0 - --grade-only (Phase A, where the pictures are placeholders still, and a check build that leaves the walk's
     pictures alone): the questions are answered and graded, nothing is photographed */
  if (opt['grade-only']) {
    await tasks(tiles, failures);
    lap('tasks (graded only)');
    failures.forEach(f => console.log('  FAIL ' + f));
    console.log(failures.length ? `${failures.length} task-page problem(s)` : 'Graded only: every question graded as expected - '
                + 'wrong answers not right, right answers right. Nothing photographed.');
    code = failures.length ? 1 : 0;
    throw null;
  }
  if (WALK) {                                 // the task pages walked for the walk review: their states, no deck, no sheets
    await tasks(tiles, failures);
    mkdirSync(WALK, { recursive: true });
    writeFileSync(join(WALK, 'tasks.json'), JSON.stringify({ window: W + 'x' + H, pages: walked }, null, 1));
    try { for (const d of readdirSync(join(WALK, 'tasks'))) if (!walked[d]) rmSync(join(WALK, 'tasks', d), { recursive: true, force: true }); } catch {}
    lap('tasks (walked)');
    const all = Object.values(walked), shots = all.reduce((n, p) => n + picturesOf(p).length, 0);
    console.log(`Task pages walked: ${all.length} page(s), ${all.reduce((n, p) => n + p.questions.length, 0)} question(s) - ${shots} picture(s) in `
                + `${join(WALK, 'tasks')}${reused ? ` (${shots - reused} taken now, ${reused} of unchanged pages kept)` : ''}`);
    failures.forEach(f => console.log('  FAIL ' + f));
    console.log(failures.length ? `${failures.length} task-page problem(s)` : 'Every question graded as expected: wrong answers not right, right answers right; every leader line ends on its part and crosses no words.');
    code = failures.length ? 1 : 0;
    throw null;
  }
  if (!opt['tasks-only']) {                   // 2.74.1 - a task redo looks at the task pages alone: no deck walk
    await deck(tiles, failures);
    lap('deck (all slides)');
  }
  await tasks(tiles, failures);
  lap('tasks (all pages)');
  const r = await sheets(tiles);
  lap('sheets', { tiles: tiles.length });
  const list = r.out.map(s => `  ${s.file}\n${s.screens.map(x => '      ' + x).join('\n')}`).join('\n');
  writeFileSync(join(OUT, 'sheets.json'), JSON.stringify({ sheets: r.out, failures, total: r.total, shown: r.shown }, null, 1));
  console.log(`Review sheets: ${r.shown} of ${r.total} screens ${opt.all ? '' : '(changed since the last review) '}on ${r.out.length} sheet(s) in ${OUT}`
              + (SHOTS ? ` - ${tiles.length - reused} photographed, ${reused} unchanged kept` : ''));
  if (opt.list) console.log(list);
  failures.forEach(f => console.log('  FAIL ' + f));
  console.log(failures.length ? `${failures.length} task-page problem(s)` : 'Every question graded as expected: wrong answers not right, right answers right; every leader line ends on its part and crosses no words.');
  code = failures.length ? 1 : 0;
} catch (e) {
  if (e !== null) {                           // null: --grade-only or --walk-dir ended on purpose, its code is set
    console.error('review_sheets: ' + (e && e.message || e));
    code = 2;
  }
} finally {
  try { chrome.kill(); } catch {}
  await sleep(300);
  try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {}
  process.exit(code);
}
