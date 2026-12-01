/* gb_steps.js - Next walks an upgraded slide's stops. Plain ES5, loaded before gb_deck.js (its hooks go into GB_HOOKS).
   A stop is every [data-stop] element in order, or the elements sharing a data-k number ("0 2" = shown at both). The stop
   now gets .cur, the ones before .lit; the slide carries data-at (the stop now) and data-last (on its last stop).
   data-stops on the slide sets how many stops there are when the marks do not say it. What a stop does to the picture
   comes from the slide's own parts: a live scene ([data-lt-scene], gb_scene.js), photo spots, a photo zoom, a question
   that opens, parts with tabs, a line that fills, a meter, a before / after slider, a drill's clock. */
(function (w, d) {
  'use strict';
  var H = w.GB_HOOKS = w.GB_HOOKS || {};
  var CALM = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  function each(l, f) { for (var i = 0; i < l.length; i++) { f(l[i], i); } }
  function q(s, r) { return (r || d).querySelector(s); }
  function qa(s, r) { return (r || d).querySelectorAll(s); }

  /* a point on a photograph (its own pixels; data-px-w: the width they were given in, before the photo was enlarged) to a
     point in its box, as the photo's object-fit draws it: contain (the whole picture) or cover (cropped to the box) */
  function cover(img, px, py) {
    var box = img.parentNode, iw = img.naturalWidth || 1600, ih = img.naturalHeight || 1000, W = box.clientWidth, Hh = box.clientHeight;
    var whole = (w.getComputedStyle ? w.getComputedStyle(img).objectFit : '') === 'contain';
    var sc = whole ? Math.min(W / iw, Hh / ih) : Math.max(W / iw, Hh / ih);
    var k = iw / (+img.getAttribute('data-px-w') || iw); px *= k; py *= k;
    /* 2.137.5 - where the picture sits in its box is its object-position (e.g. 40% 35%), not always the centre: rings and
       zooms landed 20-40 px off (IT course M02 s05, s09) */
    var op = ((w.getComputedStyle ? w.getComputedStyle(img).objectPosition : '') || '50% 50%').split(/\s+/);
    var fr = function (v) { return /%$/.test(v || '') ? parseFloat(v) / 100 : 0.5; };
    var ox = (W - iw * sc) * fr(op[0]), oy = (Hh - ih * sc) * fr(op[1]);
    return { x: ox + px * sc, y: oy + py * sc, ox: ox, oy: oy, dw: iw * sc, dh: ih * sc, W: W, H: Hh };
  }

  /* what each kind of part does at a stop */
  var PARTS = [
    /* photo spots: placed on the photograph's own pixels */
    function (s) {
      var img = q('.photo-wrap img, .lt-pic > img', s), spots = qa('.lt-spot', s);
      if (!img || !spots.length) { return null; }
      var place = function () { each(spots, function (sp) { var c = cover(img, +sp.getAttribute('data-x'), +sp.getAttribute('data-y')); sp.style.left = c.x + 'px'; sp.style.top = c.y + 'px'; }); };
      if (img.complete) { place(); } else { img.addEventListener('load', place); }
      w.addEventListener('resize', place);
      /* a slide that was not showing when the page loaded had no size, and put every number at 0,0: place again when its
         box gets one (a slide opened by Next, a window resized), and at every stop */
      if (w.ResizeObserver) { new w.ResizeObserver(place).observe(img.parentNode); }
      return place;
    },
    /* the photograph zooms to the part the line names, and a ring marks it */
    function (s) {
      if (!s.classList.contains('lt-zoom')) { return null; }
      var img = q('.photo-wrap img', s) || q('.photo-col img', s), ring = q('.lt-ring', s);   /* 2.137.2: a photo column too */
      if (!img) { return null; }
      var at = function (k) {
        var st = q('[data-k="' + k + '"]', s), z = +(st && st.getAttribute('data-z')) || 1;
        var c = cover(img, +(st && st.getAttribute('data-x')) || 800, +(st && st.getAttribute('data-y')) || 500);
        var tx = c.W / 2 - z * c.x, ty = c.H / 2 - z * c.y;
        /* 2.137.4 - a whole photo (contain) narrower or shorter than its frame at this scale stays centred on that side: the
           clamp below pulled it to the frame's edge, 105 px up on an unzoomed stop (IT course M01 s02), cutting its box */
        var keep = function (t, F, o, d) { return z * d <= F ? F / 2 - z * (o + d / 2) : Math.min(-z * o, Math.max(F - z * (o + d), t)); };
        tx = keep(tx, c.W, c.ox, c.dw); ty = keep(ty, c.H, c.oy, c.dh);
        img.style.transform = 'translate(' + tx.toFixed(1) + 'px,' + ty.toFixed(1) + 'px) scale(' + z + ')';
        if (ring) {
          ring.style.left = (z * c.x + tx) + 'px'; ring.style.top = (z * c.y + ty) + 'px'; ring.classList.toggle('on', z > 1);
          /* 2.137.2 - data-r: the ring's width in the photograph's pixels, so it holds the whole part; else its fixed size */
          /* data-rh too: a rounded box of the part's width and height (a row of sockets), not a circle */
          var r = +(st && st.getAttribute('data-r')) || 0, rh = +(st && st.getAttribute('data-rh')) || 0;
          var k = (c.dw / (img.naturalWidth || 1600)) * (img.naturalWidth / (+img.getAttribute('data-px-w') || img.naturalWidth || 1600));
          if (r) {
            var dw = Math.round(r * k * z), dh = Math.round((rh || r) * k * z);
            ring.style.width = dw + 'px'; ring.style.height = dh + 'px'; ring.style.margin = (-dh / 2) + 'px 0 0 ' + (-dw / 2) + 'px';
            ring.classList.toggle('box', !!rh);
          } else { ring.style.width = ring.style.height = ring.style.margin = ''; ring.classList.remove('box'); }
        }
      };
      w.addEventListener('resize', function () { if (s.classList.contains('active')) { at(+s.getAttribute('data-at') || 0); } });
      return at;
    },
    /* a carousel of photographs: each line may carry data-photo (its own photo, data-ph on the <img>); the photo shown is the
       one of the latest line up to this stop, the first photo (data-ph 0) before any - a line with none keeps the previous */
    function (s) {
      var imgs = qa('.photo-wrap img[data-ph], .photo-col img[data-ph]', s); if (imgs.length < 2) { return null; }   /* 2.137.2: a photo column too */
      return function (k) {
        var want = '0';
        for (var j = 1; j <= k; j++) { var st = q('[data-k="' + j + '"][data-photo]', s); if (st) { want = st.getAttribute('data-photo'); } }
        each(imgs, function (im) { im.classList.toggle('on', im.getAttribute('data-ph') === want); });
      };
    },
    /* a question first; the answer opens beside it */
    function (s) { var qa2 = q('.lt-qa', s); return qa2 ? function (k) { qa2.classList.toggle('open', k >= 1); } : null; },
    /* the reading slide: a spot moves to the part the line names, and a part is a way to its line */
    function (s) {
      var link = q('.lt-link', s) || q('.lt-cmp', s), spot = link && q('.spot', link);
      if (!spot) { return null; }
      each(qa('.hs', link), function (h, j) { h.addEventListener('click', function () { var st = qa('[data-k="' + j + '"]', s)[0]; if (st) { st.click(); } }); });
      return function (k) {
        var h = qa('.hs', link)[k]; if (!h) { return; }
        spot.setAttribute('transform', 'translate(' + h.getAttribute('data-x') + ' ' + h.getAttribute('data-y') + ')');
        spot.style.transform = 'translate(' + h.getAttribute('data-x') + 'px,' + h.getAttribute('data-y') + 'px)'; spot.classList.add('on');
      };
    },
    /* words in parts: the part holding the line now is the one shown, its tab lit */
    function (s) {
      var pts = qa('.lt-pt', s); if (!pts.length) { return null; }
      each(qa('.lt-ptabs button', s), function (b) { b.addEventListener('click', function () { var x = q('[data-k="' + b.getAttribute('data-go') + '"]', s); if (x) { x.click(); } }); });
      return function (k) {
        var cur = q('[data-k="' + k + '"]', s), part = cur && cur.closest('.lt-pt');
        each(pts, function (p) { p.classList.toggle('on', p === part); });
        each(qa('.lt-ptabs button', s), function (b) { b.classList.toggle('on', !!part && b.getAttribute('data-part') === part.getAttribute('data-part')); });
      };
    },
    /* steps as boxes: the line under them fills */
    function (s) { var t = q('.lt-track i', s); return t ? function (k, n) { t.style.width = (n > 1 ? k / (n - 1) * 100 : 100) + '%'; } : null; },
    /* numbers on a live scene: the one now lights */
    function (s) { var tags = qa('.lt-tag.num', s); return tags.length ? function (k) { each(tags, function (t) { t.classList.toggle('hot', +t.getAttribute('data-n') === k); }); } : null; },
    /* a meter that counts to each stop's reading: data-meter = [[value, shown or null, status, kind], ...] on .lt-meter, full scale data-max */
    function (s) {
      var m = q('.lt-meter[data-meter]', s); if (!m) { return null; }
      var V = JSON.parse(m.getAttribute('data-meter')), max = +m.getAttribute('data-max') || 5, vol = q('[data-v="vol"]', m), sh = q('[data-v="lel"]', m), st = q('[data-v="st"]', m), sc = q('.scale', m);
      var shown = 0, raf = 0;
      return function (k) {
        var v = V[Math.min(k, V.length - 1)], from = shown, t0 = 0;
        sc.style.setProperty('--f', (v[0] / max * 100) + '%'); st.textContent = v[2]; st.className = 'st ' + (v[3] || '');
        var draw = function (x) { vol.textContent = x.toFixed(1); sh.textContent = v[1] === null ? '?' : Math.round(x / max * 100); };
        if (raf) { w.cancelAnimationFrame(raf); }
        if (CALM) { shown = v[0]; draw(shown); return; }
        raf = w.requestAnimationFrame(function tick(now) {
          t0 = t0 || now; var e = Math.min(1, (now - t0) / 700); e = 1 - Math.pow(1 - e, 3);
          shown = from + (v[0] - from) * e; draw(shown); if (e < 1) { raf = w.requestAnimationFrame(tick); }
        });
      };
    },
    /* before / after: Next moves the line (data-x, one place a stop), a finger drags it */
    function (s) {
      var ba = q('.lt-ba', s); if (!ba) { return null; }
      var X = (ba.getAttribute('data-x') || '50').split(' ');
      var drag = function (e) { var r = ba.getBoundingClientRect(); ba.style.setProperty('--x', Math.max(0, Math.min(100, (e.clientX - r.left) / r.width * 100)) + '%'); };
      ba.addEventListener('pointerdown', function (e) { ba.classList.add('drag'); ba.setPointerCapture(e.pointerId); drag(e); });
      ba.addEventListener('pointermove', function (e) { if (ba.classList.contains('drag')) { drag(e); } });
      ba.addEventListener('pointerup', function () { ba.classList.remove('drag'); });
      return function (k) { ba.style.setProperty('--x', (X[Math.min(k, X.length - 1)] || 50) + '%'); };
    },
    /* a kit figure beside a question and its answer (worked example, points with an ask, predict / explain then reveal): the
       figure plays the steps whose "line" is a line now lit (line L = stop L - 1) and the ones before it; the steps that name
       a line past the visible ones, or are marked "reveal": true, play on the last stop, when the answer shows. Tapping a lit
       line (its stop) replays its step. Any slide whose figure has steps that name lines (points, worked example, a 3D scene),
       with or without a question: left to kit.js's own step hook the figure sat at step 0 through every line and only then
       walked its steps, so the lit line changed and the picture never did (IGF M01 s04, s10). Complete at the last stop,
       so kit.js's own step hook (which would step the figure on after the stops and light line 1 again) has nothing left to do. */
    function (s) {
      var host = q('[data-kit]', s) || q('[data-kit2d]', s) || q('[data-n2d]', s) || q('[data-kit3d]', s);   /* kit.js (host.__kit), the 2D kit (host.__k2), n2d (host.__n2) or the 3D scene (host.__k3) */
      var ask = !!q('li.you', s);       /* the last two stops are the question and the answer */
      if (!host) { return null; }
      var at = -1, total = 0;
      var fig = function () {
        if (host.__k3 && host.__k3 !== 'bad') { return host.__k3.scene || null; }
        if (host.__kit) { return host.__kit; }
        if (host.__n2 && host.__n2 !== 'bad') { host.__n2.onstep = null; return host.__n2; }
        var f2 = host.__k2;
        if (!f2 || f2 === 'bad') { return null; }
        f2.onStep = null;               /* the stops light the lines here, not the 2D kit's own deck hook */
        return f2;
      };
      var want = function (k, n) {
        var f = fig(), d3 = !!(f && f.goStep && f.steps), st = f ? (d3 ? f.steps() : f.spec && f.spec.steps) || [] : [];
        var seen = ask ? n - 2 : n, last = k >= n - 1, c = 0, i, top, named = false;
        if (!f) { return -1; }
        for (i = 0; i < st.length; i++) { if (st[i].line != null) { named = true; } }
        if (!named) { return -1; }     /* its steps name no line: the figure keeps its own Next */
        for (i = 0; i < st.length && !last; i++) {
          top = st[i].line == null ? 0 : Math.max.apply(Math, [].concat(st[i].line).map(Number));
          if (st[i].reveal || top > Math.min(k + 1, seen)) { break; }
          c = d3 ? i : i + 1;
        }
        return last ? (d3 ? st.length - 1 : st.length) : c;     /* a 3D scene counts its steps from 0, the 2D figures from 1 */
      };
      var run = function (k, n) {
        var c = want(k, n);
        at = k; total = n;
        var f = fig();
        if (c >= 0 && f) { if (f === host.__n2) { f.go(Math.max(0, c - 1)); } else if (f.goStep && f.steps) { f.goStep(c); } else if (f.go) { f.go(c); } else { f.goStep(c); } }   /* n2d: step k is the k-th step played */
      };
      s.__figSync = function () { if (at >= 0) { run(at, total); } };
      return run;
    }
  ];

  /* a choice the room taps before the answer: one picked at a time */
  function pickers(s) {
    each(['.lt-vote button', '.lt-opt'], function (sel) {
      var l = qa(sel, s);
      each(l, function (b) { b.addEventListener('click', function () { each(l, function (x) { x.classList.toggle('picked', x === b); }); }); });
    });
  }

  /* a drill's clock: data-run on .lt-timer names the stops it runs at; at zero it shakes and the next stop (the answer)
     shows by itself */
  function clock(s) {
    var box = q('.lt-timer', s); if (!box) { return null; }
    var secs = +box.getAttribute('data-secs'), b = q('b', box), run = (box.getAttribute('data-run') || '1').split(' '), id = 0;
    var stop = function () { if (id) { w.clearInterval(id); w.clearTimeout(id); id = 0; } };
    var show = function (left) { b.textContent = Math.ceil(left); box.style.setProperty('--left', left / secs); box.classList.toggle('low', left > 0 && left <= 10); };
    return {
      stop: stop,
      at: function (k, go) {
        stop(); box.classList.remove('low', 'done'); s.removeAttribute('data-running');
        var runs = run.indexOf(String(k)) >= 0, after = run.indexOf(String(k - 1)) >= 0;
        if (after) { s.setAttribute('data-reveal', ''); } else { s.removeAttribute('data-reveal'); }
        if (!runs) { show(secs); return; }
        s.setAttribute('data-running', '');
        if (CALM) { show(secs * 0.4); return; }
        var end = Date.now() + secs * 1000;
        id = w.setInterval(function () {
          var left = Math.max(0, (end - Date.now()) / 1000); show(left);
          if (left <= 0) { w.clearInterval(id); box.classList.add('done'); id = w.setTimeout(function () { id = 0; go(k + 1); }, 700); }
        }, 200);
        show(secs);
      }
    };
  }

  function walker(s) {
    each(qa('[data-stop]', s), function (x, j) { if (!x.hasAttribute('data-k')) { x.setAttribute('data-k', j); } });
    each(qa('[data-k]', s), function (x) { var ks = x.getAttribute('data-k').split(' '); if (ks.length > 1) { x.setAttribute('data-ks', ' ' + ks.join(' ') + ' '); x.setAttribute('data-k', ks[0]); } });
    var marks = qa('[data-k]', s), n = +s.getAttribute('data-stops') || 0, i = 0, box = q('[data-lt-scene]', s), fns = [], clk = clock(s);
    if (!n) { each(marks, function (x) { n = Math.max(n, +x.getAttribute('data-k') + 1); }); }
    each(PARTS, function (f) { var g = f(s); if (g) { fns.push(g); } });
    pickers(s);
    function go(k) {
      if (k < 0 || k >= n) { return; }
      i = k;
      each(marks, function (x) {
        var many = x.getAttribute('data-ks'), j = +x.getAttribute('data-k');
        if (many) { x.classList.toggle('cur', many.indexOf(' ' + k + ' ') >= 0); x.classList.remove('lit'); return; }
        x.classList.toggle('cur', j === k); x.classList.toggle('lit', j < k);
      });
      s.setAttribute('data-at', k);
      if (k === n - 1) { s.setAttribute('data-last', ''); } else { s.removeAttribute('data-last'); }
      if (box && box.__lt) { box.__lt.go(k); }
      each(fns, function (f) { f(k, n); });
      if (clk) { clk.at(k, go); }
    }
    each(marks, function (x) { x.addEventListener('click', function () { go(+x.getAttribute('data-k')); }); });
    var old = H[s.id] || {};
    H[s.id] = {
      enter: function () { go(0); if (old.enter) { old.enter(); } if (s.__figSync) { w.setTimeout(s.__figSync, 0); } },
      leave: function () { if (clk) { clk.stop(); } if (old.leave) { old.leave(); } },
      step: function (dir) { var k = i + dir; if (k < 0 || k >= n) { return false; } go(k); return true; }
    };
    go(0);
  }

  each(qa('.slide'), function (s) {
    if (!s.id || !(q('[data-k]', s) || q('[data-stop]', s) || s.hasAttribute('data-stops'))) { return; }
    walker(s);
  });
})(window, document);
