/* gb_deck.js - the NOVIKONTAS deck engine, one file. ES5, no dependencies, safe on an old Android WebView.
   GBZoom   every picture opens full screen and closes again (every page: deck, task pages, handout)
   fit      a drawing reaching past its frame is named in the console and data-fit-past (every page)
   steps    Next walks a slide's lines ([data-k]), its pins and its question (deck only)
   GBDeck   start, next / back, overview (G), instructor cue (N), fullscreen, keys, swipe, 3D full screen
   On a page with no .slide only the viewer and the fit run. */

/* ---------------------------------------------------------------- GBZoom */
var GBZoom = (function (w, d) {
  "use strict";

  var MIN = 64;
  var NEVER = "button,a,label,input,select,textarea,#landing,#overview,#chrome,.cbtn,.ov-item," +
              ".brand-chip,.logo,[data-no-zoom],[data-motion],.gbz";
  var L = {
    en: { close: "Close", zin: "Zoom in", zout: "Zoom out", open: "Show the picture full screen", photoOf: "Photo of {p}" },
    lv: { close: "Aizvērt", zin: "Tuvināt", zout: "Attālināt", open: "Rādīt attēlu pa visu ekrānu", photoOf: "Foto: {p}" },
    ru: { close: "Закрыть", zin: "Приблизить", zout: "Отдалить", open: "Показать на весь экран", photoOf: "Фото: {p}" }
  };
  var T = L[(d.documentElement.getAttribute("lang") || "en").slice(0, 2).toLowerCase()] || L.en;

  var box = null, stage = null, media = null, cap = null, lastFocus = null, watch = null;
  var scale = 1, px = 0, py = 0, pushed = false, ownBack = false;

  function closest(el, sel) {
    while (el && el.nodeType === 1) {
      if ((el.matches || el.msMatchesSelector || el.webkitMatchesSelector).call(el, sel)) { return el; }
      el = el.parentNode;
    }
    return null;
  }

  /* the viewer's look, written once into the page: it works on any page, with or without deck.css */
  var CSS = ".gbz-can{cursor:zoom-in}.gbz-part{cursor:pointer}html.gbz-open,html.gbz-open body{overflow:hidden}" +
    ".gbz{position:fixed;inset:0;z-index:2147483000;display:flex;flex-direction:column;align-items:center;justify-content:center;" +
    "gap:12px;padding:72px 24px 24px;background:var(--deep,#0A182E);touch-action:none;-webkit-user-select:none;user-select:none}" +
    ".gbz[hidden]{display:none}.gbz-stage{flex:1;min-height:0;width:100%;display:flex;align-items:center;justify-content:center;overflow:hidden}" +
    ".gbz-media{display:block;max-width:100%;max-height:100%;width:auto;height:auto;object-fit:contain;transform-origin:center center;" +
    "transition:transform .18s ease;cursor:zoom-in;background:var(--white,#fff)}img.gbz-media{background:none}" +
    "svg.gbz-media{max-width:none;max-height:none}.gbz.gbz-zoomed .gbz-media{cursor:grab;transition:none}" +
    ".gbz-cap{margin:0;max-width:min(1100px,92vw);color:var(--txt-d,#F3F8FD);text-align:center;font:500 clamp(16px,1.9vmin,22px)/1.45 var(--font,sans-serif)}" +
    ".gbz-cap[hidden]{display:none}.gbz-cap.gbz-record{text-align:left;max-height:26vh;overflow-y:auto;font-size:clamp(15px,1.75vmin,21px);touch-action:pan-y}" +
    ".gbz-cap .gbz-name{display:block;font-weight:700;font-size:1.12em;margin-bottom:.2em}.gbz-cap .gbz-about{display:block}" +
    ".gbz-cap .gbz-credit{display:block;margin-top:.45em;color:var(--dim-d,#A2B7CF);font-size:max(12.5px,.75em)}" +
    ".gbz-btn{display:inline-flex;align-items:center;justify-content:center;width:56px;height:56px;padding:0;border:0;border-radius:var(--r-s,8px);" +
    "cursor:pointer;background:var(--white,#fff);color:var(--navy,#0A2463)}.gbz-btn svg{width:28px;height:28px;fill:currentColor}" +
    ".gbz-btn:focus-visible{outline:3px solid var(--blue,#53A7DB)}.gbz-close{position:absolute;top:12px;right:12px}" +
    ".gbz-tools{position:absolute;top:12px;left:12px;display:flex;gap:10px}" +
    ".gbz-corner{position:absolute;top:8px;right:8px;z-index:5;width:44px;height:44px;background:var(--white,#fff);color:var(--navy,#0A2463);border:1px solid var(--navy,#0A2463)}" +
    ".gbz-corner svg{width:24px;height:24px}.gbz-btn.gbz-cam{position:absolute;z-index:4;width:44px;height:44px;background:var(--amber,#E9A51E)}" +
    ".gbz-btn.gbz-cam svg{width:20px;height:20px;fill:var(--navy,#0A2463)}" +
    "@media (prefers-reduced-motion:reduce){.gbz-media{transition:none}}";
  function styleOnce() {
    if (d.getElementById("gbz-css")) { return; }
    var st = d.createElement("style");
    st.id = "gbz-css";
    st.textContent = CSS;
    (d.head || d.documentElement).insertBefore(st, (d.head || d.documentElement).firstChild);
  }

  function pictureOf(t) {
    if (!t || t.nodeType !== 1) { return null; }

    if (t.tagName === "IMG" && closest(t, "foreignObject")) { return t; }
    var svg = closest(t, "svg"), outer = svg;
    while (svg) { outer = svg; svg = svg.parentNode && closest(svg.parentNode, "svg"); }
    if (outer) { return outer; }
    return t.tagName === "IMG" ? t : null;
  }

  function big(el) {
    var r = el.getBoundingClientRect();
    return r.width >= MIN && r.height >= MIN;
  }

  function frameOf(pic) {
    return closest(pic.parentNode, "figure,.fig,.fill,.stage,.cmp-card,.photo-frame,[data-zoom]") || pic.parentNode;
  }

  function answeredOn(pic) {
    var z = closest(pic, "[data-zoom]");
    if (z && z.getAttribute("data-zoom") === "button") { return true; }
    if (pic.querySelector && pic.querySelector("[data-key],[data-zone],[data-hotspot]")) { return true; }
    var f = frameOf(pic), keys, i, pos;
    if (!f || !f.querySelectorAll) { return false; }
    keys = f.querySelectorAll("[data-key],[data-zone],[data-hotspot]");
    for (i = 0; i < keys.length; i++) {
      pos = w.getComputedStyle(keys[i]).position;
      if (pos === "absolute" || pos === "fixed") { return true; }
    }
    return false;
  }

  function eligible(pic) {
    if (!pic || closest(pic, NEVER) || closest(pic, "[data-key]")) { return false; }
    var card = closest(pic, ".cmp-card");
    if (card && !card.classList.contains("zoom")) { return false; }
    return big(pic);
  }

  function btn(cls, label, svgPath) {
    var b = d.createElement("button");
    b.type = "button";
    b.className = "gbz-btn " + cls;
    b.setAttribute("aria-label", label);
    b.title = label;
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + svgPath + '"/></svg>';
    return b;
  }

  function build() {
    box = d.createElement("div");
    box.className = "gbz";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.hidden = true;
    stage = d.createElement("div");
    stage.className = "gbz-stage";
    cap = d.createElement("p");
    cap.className = "gbz-cap";
    var close = btn("gbz-close", T.close, "M19 6.4 17.6 5 12 10.6 6.4 5 5 6.4 10.6 12 5 17.6 6.4 19 12 13.4 17.6 19 19 17.6 13.4 12z");
    var zin = btn("gbz-in", T.zin, "M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z");
    var zout = btn("gbz-out", T.zout, "M19 13H5v-2h14z");
    var tools = d.createElement("div");
    tools.className = "gbz-tools";
    tools.appendChild(zout); tools.appendChild(zin);
    box.appendChild(stage); box.appendChild(cap); box.appendChild(tools); box.appendChild(close);
    d.body.appendChild(box);

    close.addEventListener("click", function (e) { e.stopPropagation(); hide(); });
    zin.addEventListener("click", function (e) { e.stopPropagation(); zoomTo(scale * 1.6); });
    zout.addEventListener("click", function (e) { e.stopPropagation(); zoomTo(scale / 1.6); });
    box.addEventListener("click", function (e) {
      if (e.target === box || e.target === stage) { hide(); }
    });
    gestures();
  }

  function apply() {
    if (media) { media.style.transform = "translate(" + px + "px," + py + "px) scale(" + scale + ")"; }
    box.classList.toggle("gbz-zoomed", scale > 1.01);
  }
  function zoomTo(s) {
    scale = Math.max(1, Math.min(5, s));
    if (scale === 1) { px = 0; py = 0; }
    apply();
  }

  function esc(s) { return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }

  function recordOf(pic) {
    if (!pic.getAttribute) { return ""; }
    var name = pic.getAttribute("data-name"), about = pic.getAttribute("data-about"),
        credit = pic.getAttribute("data-credit");
    if (!name && !about && !credit) { return ""; }
    return (name ? '<b class="gbz-name">' + esc(name) + "</b>" : "") +
           (about ? '<span class="gbz-about">' + esc(about) + "</span>" : "") +
           (credit ? '<span class="gbz-credit">' + esc(credit) + "</span>" : "");
  }

  function captionOf(pic) {
    var f = closest(pic, "figure");
    var fc = f && f.querySelector("figcaption");
    if (fc) { return fc.textContent; }
    var s = pic.getAttribute("alt") || pic.getAttribute("aria-label") || "";
    var t = pic.querySelector && pic.querySelector("title");
    return s || (t ? t.textContent : "");
  }

  function show(pic) {
    if (!box) { build(); }
    stage.innerHTML = "";
    if (pic.tagName === "IMG") {
      media = d.createElement("img");
      media.src = pic.currentSrc || pic.src;
      media.alt = pic.alt || "";
    } else {
      media = pic.cloneNode(true);
      if (!media.getAttribute("viewBox")) {
        var r = pic.getBoundingClientRect();
        media.setAttribute("viewBox", "0 0 " + Math.round(r.width) + " " + Math.round(r.height));
      }
      media.removeAttribute("width"); media.removeAttribute("height");
      media.removeAttribute("style"); media.removeAttribute("class");
      var bg = w.getComputedStyle(frameOf(pic) || pic).backgroundColor;
      media.style.background = (bg && bg !== "rgba(0, 0, 0, 0)" && bg !== "transparent") ? bg : "var(--gbz-paper, #FFFFFF)";
    }
    media.setAttribute("class", "gbz-media");
    media.setAttribute("draggable", "false");
    stage.appendChild(media);
    var rec = recordOf(pic), c = rec ? "" : captionOf(pic);
    if (rec) { cap.innerHTML = rec; } else { cap.textContent = c; }
    cap.classList.toggle("gbz-record", !!rec);
    cap.hidden = !rec && !c;
    scale = 1; px = 0; py = 0; apply();
    lastFocus = d.activeElement;
    box.hidden = false;
    d.documentElement.classList.add("gbz-open");
    fit();
    setTimeout(function () { box.classList.add("on"); box.querySelector(".gbz-close").focus(); }, 10);
    if (w.history && w.history.pushState) {
      try { w.history.pushState({ gbz: 1 }, ""); pushed = true; } catch (e) { pushed = false; }
    }
    watchSlides();
  }

  function hide(fromHistory) {
    if (!box || box.hidden) { return; }
    box.classList.remove("on");
    box.hidden = true;
    stage.innerHTML = "";
    media = null;
    d.documentElement.classList.remove("gbz-open");
    if (watch) { watch.disconnect(); watch = null; }
    if (pushed && !fromHistory) { pushed = false; ownBack = true; try { w.history.back(); } catch (e) { ownBack = false; } }
    pushed = false;
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
  }

  function fit() {
    if (!media || media.tagName.toLowerCase() !== "svg") { return; }
    var vb = (media.getAttribute("viewBox") || "").split(/[\s,]+/), vw = +vb[2], vh = +vb[3];
    var sw = stage.clientWidth, sh = stage.clientHeight, k;
    if (!(vw > 0 && vh > 0 && sw > 0 && sh > 0)) { return; }
    k = Math.min(sw / vw, sh / vh);
    media.style.width = Math.floor(vw * k) + "px";
    media.style.height = Math.floor(vh * k) + "px";
  }

  function watchSlides() {
    var on = d.querySelector(".slide.active");
    if (!w.MutationObserver || !on) { return; }
    var slides = d.querySelectorAll(".slide");
    watch = new w.MutationObserver(function () { if (!on.classList.contains("active")) { hide(); } });
    for (var i = 0; i < slides.length; i++) {
      watch.observe(slides[i], { attributes: true, attributeFilter: ["class"] });
    }
  }

  function gestures() {
    var start = null, pinch = null, lastTap = 0;
    function dist(t) { var x = t[0].clientX - t[1].clientX, y = t[0].clientY - t[1].clientY; return Math.sqrt(x * x + y * y); }
    box.addEventListener("touchstart", function (e) {
      e.stopPropagation();
      if (e.touches.length === 2) { pinch = { d: dist(e.touches), s: scale }; start = null; return; }
      var t = e.touches[0];
      start = { x: t.clientX, y: t.clientY, px: px, py: py, t: Date.now() };
    }, { passive: true });
    box.addEventListener("touchmove", function (e) {
      e.stopPropagation();
      if (pinch && e.touches.length === 2) { zoomTo(pinch.s * dist(e.touches) / pinch.d); e.preventDefault(); return; }
      if (start && scale > 1) {
        var t = e.touches[0];
        px = start.px + (t.clientX - start.x); py = start.py + (t.clientY - start.y);
        apply(); e.preventDefault();
      }
    }, { passive: false });
    box.addEventListener("touchend", function (e) {
      e.stopPropagation();
      if (pinch) { if (e.touches.length < 2) { pinch = null; } return; }
      if (!start) { return; }
      var t = e.changedTouches[0], dx = t.clientX - start.x, dy = t.clientY - start.y;
      if (scale === 1 && dy > 90 && Math.abs(dy) > 1.6 * Math.abs(dx)) { start = null; hide(); return; }
      if (Math.abs(dx) < 10 && Math.abs(dy) < 10 && closest(e.target, ".gbz-media")) {
        var now = Date.now();
        if (now - lastTap < 320) { zoomTo(scale > 1 ? 1 : 2.2); lastTap = 0; } else { lastTap = now; }
      }
      start = null;
    });
    box.addEventListener("dblclick", function (e) {
      if (closest(e.target, ".gbz-media")) { zoomTo(scale > 1 ? 1 : 2.2); }
    });
    box.addEventListener("wheel", function (e) {
      e.preventDefault();
      zoomTo(scale * (e.deltaY < 0 ? 1.15 : 1 / 1.15));
    }, { passive: false });
    var drag = null;
    box.addEventListener("mousedown", function (e) {
      if (scale > 1 && closest(e.target, ".gbz-media")) { drag = { x: e.clientX, y: e.clientY, px: px, py: py }; e.preventDefault(); }
    });
    d.addEventListener("mousemove", function (e) {
      if (drag) { px = drag.px + e.clientX - drag.x; py = drag.py + e.clientY - drag.y; apply(); }
    });
    d.addEventListener("mouseup", function () { drag = null; });
  }

  function corner(pic) {
    var f = frameOf(pic);
    if (!f || f.querySelector(".gbz-corner")) { return; }
    if (w.getComputedStyle(f).position === "static") { f.style.position = "relative"; }
    var b = btn("gbz-corner", T.open, "M5 5h6v2H8.4l3.3 3.3-1.4 1.4L7 8.4V11H5zm14 14h-6v-2h2.6l-3.3-3.3 1.4-1.4 3.3 3.3V13h2z");
    b.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); show(pic); });
    b.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
    b.addEventListener("touchstart", function (e) { e.stopPropagation(); }, { passive: true });
    b.setAttribute("data-overlay", "");
    f.appendChild(b);
    placeCorner(f, b);
    var again = function () { w.requestAnimationFrame(function () { placeCorner(f, b); }); };
    if (w.ResizeObserver) { new w.ResizeObserver(again).observe(f); }
    var scr = closest(f, ".scr") || closest(f, ".slide");
    if (scr && w.MutationObserver) { new w.MutationObserver(again).observe(scr, { attributes: true, attributeFilter: ["class"] }); }
    w.addEventListener("resize", again);
  }

  var TAPS = ".hot,.zone,.lbox,[data-zone],[data-key],.chip,.opt,.ff-part,.lbl,.kit-lbl,text,button,label";
  function placeCorner(f, b) {
    var R = f.getBoundingClientRect(), S = 48, best = null, things = [];
    var sc0 = closest(f, ".scr"), qh = sc0 && sc0.querySelector(".q");
    if (!R.width || !R.height) { return; }
    [].forEach.call(f.querySelectorAll(TAPS), function (x) {
      if (x === b || b.contains(x)) { return; }
      var r = x.getBoundingClientRect();
      if (r.width && r.height && !(r.width >= R.width * 0.9 && r.height >= R.height * 0.9)) { things.push(r); }
    });
    [[8, 8, "top", "right"], [8, 8, "top", "left"], [8, 8, "bottom", "right"], [8, 8, "bottom", "left"],
     [-S - 6, 0, "top", "right"], [-S - 6, 0, "bottom", "right"]].forEach(function (c, k) {
      var x = c[3] === "right" ? R.right - c[1] - S : R.left + c[1], y = c[2] === "top" ? R.top + c[0] : R.bottom - c[0] - S;
      var hit = 0, gap = 1e9;
      things.forEach(function (r) {
        var dx = Math.max(r.left - (x + S), x - r.right, 0), dy = Math.max(r.top - (y + S), y - r.bottom, 0);
        if (!dx && !dy) { hit++; }
        gap = Math.min(gap, Math.sqrt(dx * dx + dy * dy));
      });
      if (k >= 4) { hit += 0.5; }

      if (k >= 4 && qh) {
        var qr = qh.getBoundingClientRect();
        if (qr.width && x < qr.right && x + S > qr.left && y < qr.bottom && y + S > qr.top) { hit += 2; }
      }
      if (!best || hit < best.hit || (hit === best.hit && gap > best.gap + 0.5)) { best = { c: c, hit: hit, gap: gap }; }
    });
    b.style.top = b.style.bottom = b.style.left = b.style.right = "auto";
    b.style[best.c[2]] = best.c[0] + "px";
    b.style[best.c[3]] = best.c[1] + "px";
  }

  function scan() {
    var all = d.querySelectorAll("img,svg"), i, p;
    for (i = 0; i < all.length; i++) {
      p = pictureOf(all[i]);
      if (p !== all[i] || closest(p, NEVER) || closest(p, "[data-key]")) { continue; }
      if (answeredOn(p)) { corner(p); p.classList.add("gbz-answer"); }
      else { p.classList.add("gbz-can"); }
    }

    wireParts();
  }

  function norm(t) { return String(t || "").replace(/\s+/g, " ").trim().toLowerCase(); }
  function wireParts() {
    var ims = d.querySelectorAll(".photo-strip img[data-part], .photo-taps img[data-part]"), i, j;
    for (i = 0; i < ims.length; i++) {
      var im = ims[i], scope = closest(im, ".slide") || d.body, name = norm(im.getAttribute("data-part"));
      var lbls = scope.querySelectorAll("svg .kit-lbl");
      for (j = 0; j < lbls.length; j++) {
        var part = closest(lbls[j], ".kit-part");
        if (!part || part.__gbzPhoto || closest(part, "[data-key]") || norm(lbls[j].textContent) !== name) { continue; }
        part.__gbzPhoto = im;
        part.classList.add("gbz-part");
        part.setAttribute("data-photo", im.getAttribute("data-part"));
        badge(part, im, lbls[j]);
      }
    }
  }

  var CAM = "M9 4 7.2 6H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-3.2L15 4zm3 4.5a4.5 4.5 0 1 1 0 9 4.5 4.5 0 0 1 0-9zm0 2a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z";
  function badge(part, im, lbl) {
    var svg = closest(part, "svg"), host = svg && svg.parentNode;
    if (!host || closest(part, '[data-photo-badges="off"]')) { return; }
    var b = btn("gbz-cam", T.photoOf.replace("{p}", lbl.textContent.replace(/\s+/g, " ").trim()), CAM);
    b.setAttribute("data-script-ignore", "");
    b.setAttribute("data-no-zoom", "");
    b.setAttribute("data-overlay", "");
    b.__gbzPart = part;
    b.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); show(im); }, false);
    if (w.getComputedStyle && w.getComputedStyle(host).position === "static") { host.style.position = "relative"; }
    host.appendChild(b);
    placeBadges(host);
    if (!host.__gbzWatch) {
      host.__gbzWatch = true;
      var again = function () { w.requestAnimationFrame(function () { placeBadges(host); }); };
      if (w.ResizeObserver) { new w.ResizeObserver(again).observe(host); }
      if (w.MutationObserver) { new w.MutationObserver(again).observe(svg, { attributes: true, subtree: true, attributeFilter: ["viewBox", "transform"] }); }
      var sec = closest(host, ".slide");
      if (sec && w.MutationObserver) { new w.MutationObserver(again).observe(sec, { attributes: true, attributeFilter: ["class"] }); }
      w.addEventListener("resize", again);
    }
  }
  function hits(a, b) { return a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top; }
  function placeBadges(host) {
    var H = host.getBoundingClientRect(), svg = host.querySelector("svg");
    if (!H.width || !svg) { return; }
    var words = [], done = [];
    [].forEach.call(svg.querySelectorAll("text"), function (t) {
      var r = t.getBoundingClientRect();
      if (r.width && r.height && (!t.style || t.style.opacity !== "0")) { words.push(r); }
    });
    [].forEach.call(host.querySelectorAll(".gbz-cam"), function (b) {
      var r = (b.__gbzPart.querySelector("rect.kit-space") || b.__gbzPart).getBoundingClientRect(), S = 44, best = null;
      if (!r.width) { return; }

      var spots = [[r.right - S - 2, r.top + 2], [r.left + 2, r.top + 2], [r.right - S - 2, r.bottom - S - 2], [r.left + 2, r.bottom - S - 2],
                   [r.right + 2, r.top], [r.left - S - 2, r.top], [r.right + 2, r.bottom - S], [r.left - S - 2, r.bottom - S],
                   [r.left + r.width / 2 - S / 2, r.top - S - 2], [r.left + r.width / 2 - S / 2, r.bottom + 2]];
      spots.forEach(function (p) {
        var box = { left: p[0], top: p[1], right: p[0] + S, bottom: p[1] + S }, n = 0;
        if (box.left < H.left || box.top < H.top || box.right > H.right || box.bottom > H.bottom) { n += 100; }
        words.concat(done).forEach(function (q) { if (hits(box, q)) { n++; } });
        if (!best || n < best.n) { best = { n: n, box: box }; }
      });
      b.style.left = (best.box.left - H.left).toFixed(1) + "px";
      b.style.top = (best.box.top - H.top).toFixed(1) + "px";
      done.push(best.box);
    });
  }

  function onTap(e) {
    if (box && !box.hidden) { return; }
    var part = closest(e.target, ".gbz-part");
    if (part && part.__gbzPhoto) { e.preventDefault(); e.stopPropagation(); show(part.__gbzPhoto); return; }
    var p = pictureOf(e.target);
    if (!p || answeredOn(p) || !eligible(p)) { return; }
    e.preventDefault();
    e.stopPropagation();
    show(p);
  }

  function init() {
    if (w.GB_ZOOM === false || d.documentElement.getAttribute("data-zoom") === "off") { return; }
    styleOnce();
    d.addEventListener("click", onTap, false);

    d.addEventListener("keydown", function (e) {
      if (!box || box.hidden) { return; }
      var k = e.key || ({ 27: "Escape", 37: "ArrowLeft", 39: "ArrowRight" })[e.keyCode] || "";
      if (k === "Escape" || k === "Esc") { e.preventDefault(); e.stopPropagation(); hide(); return; }
      if (k === "+" || k === "=") { e.preventDefault(); e.stopPropagation(); zoomTo(scale * 1.6); return; }
      if (k === "-") { e.preventDefault(); e.stopPropagation(); zoomTo(scale / 1.6); return; }
      if (k === "Tab") { e.preventDefault(); return; }
      if (k === "ArrowLeft" || k === "ArrowRight" || k === "Left" || k === "Right" ||
          k === " " || k === "PageDown" || k === "PageUp") { hide(); }
    }, true);
    w.addEventListener("resize", fit);
    w.addEventListener("popstate", function () {
      if (ownBack) { ownBack = false; return; }
      if (box && !box.hidden) { pushed = false; hide(true); }
    });
    scan();
    w.addEventListener("load", scan);
    if (w.MutationObserver) {
      var t = null;
      new w.MutationObserver(function () { clearTimeout(t); t = setTimeout(scan, 250); })
        .observe(d.body, { childList: true, subtree: true });
    }
  }

  if (d.readyState === "loading") { d.addEventListener("DOMContentLoaded", init); } else { init(); }

  return { open: show, close: hide, scan: scan };
})(window, document);


/* ---------------------------------------------------------------- fit */
(function (w, d) {
  "use strict";
  var MARGIN = 0.012;
  var SHAPES = "rect, circle, ellipse, path, polygon, polyline, line, text, image";
  var NOT_DRAWN = "defs, symbol, clipPath, mask, marker, pattern";

  function extent(svg, frame) {
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, worst = null, over = 0;
    Array.prototype.forEach.call(svg.querySelectorAll(SHAPES), function (el) {
      if (el.closest(NOT_DRAWN) || el.closest("[clip-path]")) { return; }

      if (el.closest(".k2-pulse, [data-fit-skip]")) { return; }
      var bb, m, r;
      try { bb = el.getBBox(); m = el.getScreenCTM(); r = svg.getScreenCTM(); } catch (e) { return; }
      if (!bb || (!bb.width && !bb.height) || !m || !r) { return; }
      var to = r.inverse().multiply(m);
      var cs = w.getComputedStyle(el);
      var h = cs.stroke && cs.stroke !== "none" ? (parseFloat(cs.strokeWidth) || 0) / 2 : 0;

      var butt = cs.strokeLinecap === "butt", hx = h, hy = h;
      if (butt && bb.width < 0.5) { hy = 0; }
      if (butt && bb.height < 0.5) { hx = 0; }
      [[bb.x, bb.y], [bb.x + bb.width, bb.y], [bb.x, bb.y + bb.height], [bb.x + bb.width, bb.y + bb.height]].forEach(function (c) {
        var px = to.a * c[0] + to.c * c[1] + to.e, py = to.b * c[0] + to.d * c[1] + to.f;
        x0 = Math.min(x0, px - hx); y0 = Math.min(y0, py - hy); x1 = Math.max(x1, px + hx); y1 = Math.max(y1, py + hy);
        if (frame) {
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

    var x0 = b.x < o[0] - p ? b.x - m : o[0], y0 = b.y < o[1] - p ? b.y - m : o[1];
    var x1 = b.x + b.width > o[0] + o[2] + p ? b.x + b.width + m : o[0] + o[2];
    var y1 = b.y + b.height > o[1] + o[3] + p ? b.y + b.height + m : o[1] + o[3];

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

  /* words that do not fit their slide step down a pixel at a time, never under 22 px (the tablet's floor); measured
     once per window size, every line counted whether or not Next has reached it */
  var FLOOR = 22;
  function grow(slide) {
    if (!slide || !slide.classList || !slide.classList.contains("slide")) { return; }
    var key = w.innerWidth + "x" + w.innerHeight;
    if (slide.getAttribute("data-fit-at") === key) { return; }
    slide.setAttribute("data-fit-at", key);
    each(["--fs", "--fs-lead", "--fs-h", "--rs"], function (v) { slide.style.removeProperty(v); });
    var box = slide.querySelector(".words") || slide;
    function px(v) { var p = d.createElement("span"); p.style.cssText = "position:absolute;visibility:hidden;font-size:var(" + v + ")";
      slide.appendChild(p); var n = parseFloat(w.getComputedStyle(p).fontSize); slide.removeChild(p); return n; }
    function over() {
      if (box.scrollHeight > box.clientHeight + 1 || slide.scrollHeight > slide.clientHeight + 1) { return true; }
      var b = slide.getBoundingClientRect(), all = box.children, i, r;
      for (i = 0; i < all.length; i++) { r = all[i].getBoundingClientRect(); if (r.height && r.bottom > b.bottom + 1) { return true; } }
      return false;
    }
    var fs = px("--fs"), lead = px("--fs-lead"), hd = px("--fs-h"), k = 1;
    /* the recap sets its list larger than the body (--rs, em of the body size): the largest size that leaves the list above
       the footer bar, never below the body size itself */
    var list = slide.classList.contains("L-recap") && slide.querySelector(".steps");
    if (list && over()) {
      var rs = parseFloat(w.getComputedStyle(list).fontSize) / fs;
      while (over() && rs > 1.001) {
        rs = Math.max(1, rs - 0.05);
        slide.style.setProperty("--rs", rs.toFixed(2) + "em");
      }
    }
    while (over() && fs * k > FLOOR + 0.5) {
      k -= 0.04;
      slide.style.setProperty("--fs", Math.max(FLOOR, fs * k).toFixed(1) + "px");
      slide.style.setProperty("--fs-lead", Math.max(FLOOR, lead * k).toFixed(1) + "px");
      slide.style.setProperty("--fs-h", Math.max(28, hd * k).toFixed(1) + "px");
    }
  }
  function each(l, f) { for (var i = 0; i < l.length; i++) { f(l[i], i); } }
  var queued = false;
  function soon(root) {
    if (queued) { return; }
    queued = true;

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


/* ---------------------------------------------------------------- steps */
(function (w, d) {
  'use strict';
  var H = w.GB_HOOKS = w.GB_HOOKS || {};
  function each(l, f) { for (var i = 0; i < l.length; i++) { f(l[i], i); } }
  function q(s, r) { return (r || d).querySelector(s); }
  function qa(s, r) { return (r || d).querySelectorAll(s); }

  function cover(img, px, py) {
    var box = img.parentNode, iw = img.naturalWidth || 1600, ih = img.naturalHeight || 1000, W = box.clientWidth, Hh = box.clientHeight;
    var whole = (w.getComputedStyle ? w.getComputedStyle(img).objectFit : '') === 'contain';
    var sc = whole ? Math.min(W / iw, Hh / ih) : Math.max(W / iw, Hh / ih);
    var k = iw / (+img.getAttribute('data-px-w') || iw); px *= k; py *= k;

    var op = ((w.getComputedStyle ? w.getComputedStyle(img).objectPosition : '') || '50% 50%').split(/\s+/);
    var fr = function (v) { return /%$/.test(v || '') ? parseFloat(v) / 100 : 0.5; };
    var ox = (W - iw * sc) * fr(op[0]), oy = (Hh - ih * sc) * fr(op[1]);
    return { x: ox + px * sc, y: oy + py * sc, ox: ox, oy: oy, dw: iw * sc, dh: ih * sc, W: W, H: Hh };
  }

  /* the stops that are not lines: the question, and its answer when there is one (an element with a data-k and no data-i).
     A slide with a question and no answer has one, not two - the last line then gets its own stop (Gas Basic M11 s05b) */
  function extraStops(s) {
    var seen = {}, n = 0;
    each(qa('[data-k]:not([data-i])', s), function (x) {
      var k = x.getAttribute('data-k');
      if (!seen[k]) { seen[k] = 1; n++; }
    });
    return Math.max(1, n);
  }

  /* what a slide's parts do at each stop */
  var PARTS = [
    /* pins: placed on the photograph's own pixels */
    function (s) {
      var img = q('.pic > img', s), spots = qa('.pin', s);
      if (!img || !spots.length) { return null; }
      var place = function () { each(spots, function (sp) { var c = cover(img, +sp.getAttribute('data-x'), +sp.getAttribute('data-y')); sp.style.left = c.x + 'px'; sp.style.top = c.y + 'px'; }); };
      if (img.complete) { place(); } else { img.addEventListener('load', place); }
      w.addEventListener('resize', place);

      if (w.ResizeObserver) { new w.ResizeObserver(place).observe(img.parentNode); }
      return place;
    },
    /* a figure that steps beside its lines: it plays the steps whose "line" is lit, the rest on the last stop */
    function (s) {
      var host = q('[data-kit]', s) || q('[data-kit2d]', s) || q('[data-n2d]', s) || q('[data-kit3d]', s);
      var ask = !!q('.ask[data-k]', s);
      if (!host) { return null; }
      var at = -1, total = 0;
      var fig = function () {
        if (host.__k3 && host.__k3 !== 'bad') { return host.__k3.scene || null; }
        if (host.__kit) { return host.__kit; }
        if (host.__n2 && host.__n2 !== 'bad') { host.__n2.onstep = null; return host.__n2; }
        var f2 = host.__k2;
        if (!f2 || f2 === 'bad') { return null; }
        f2.onStep = null;
        return f2;
      };
      var want = function (k, n) {
        var f = fig(), d3 = !!(f && f.goStep && f.steps), st = f ? (d3 ? f.steps() : f.spec && f.spec.steps) || [] : [];
        var seen = ask ? n - extraStops(s) : n, last = k >= n - 1, c = 0, i, top, named = false;
        if (!f) { return -1; }
        for (i = 0; i < st.length; i++) { if (st[i].line != null) { named = true; } }
        if (!named) { return -1; }
        for (i = 0; i < st.length && !last; i++) {
          top = st[i].line == null ? 0 : Math.max.apply(Math, [].concat(st[i].line).map(Number));
          if (st[i].reveal || top > Math.min(k + 1, seen)) { break; }
          c = d3 ? i : i + 1;
        }
        return last ? (d3 ? st.length - 1 : st.length) : c;
      };
      var run = function (k, n) {
        var c = want(k, n);
        at = k; total = n;
        var f = fig();
        if (c >= 0 && f) { if (f === host.__n2) { f.go(Math.max(0, c - 1)); } else if (f.goStep && f.steps) { f.goStep(c); } else if (f.go) { f.go(c); } else { f.goStep(c); } }
      };
      s.__figSync = function () { if (at >= 0) { run(at, total); } };
      return run;
    },
    /* a custom figure (its own GB_HOOKS step): Next walks the lines, so the figure is stepped to the step whose line is
       lit - by its declared steps' lines, else one step per stop - and to its end on the last stop */
    function (s) {
      var cf = q('[data-custom-fig]', s), hk = H[s.id], js = cf && q('script[data-custom-steps]', cf);
      if (!cf || !hk || !hk.step) { return null; }
      var st = [], pos = 0, at = -1, total = 0, ask = !!q('.ask[data-k]', s), named = false, i;
      try { st = JSON.parse(js ? js.textContent : '[]') || []; } catch (e) { st = []; }
      for (i = 0; i < st.length; i++) { if (st[i] && st[i].line != null) { named = true; } }
      var want = function (k, n) {
        var seen = ask ? n - extraStops(s) : n, c = 0, j, top;
        if (k >= n - 1) { return Infinity; }
        if (!named) { return k; }
        for (j = 0; j < st.length; j++) {
          top = st[j].line == null ? 0 : Math.max.apply(Math, [].concat(st[j].line).map(Number));
          if (st[j].reveal || top > Math.min(k + 1, seen)) { break; }
          c = j + 1;
        }
        return c;
      };
      var run = function (k, n) {
        var c = want(k, n), guard = 200;
        at = k; total = n;
        while (pos < c && guard-- && hk.step(1)) { pos++; }
        while (pos > c && guard-- && hk.step(-1)) { pos--; }
      };
      s.__figReset = function () { pos = 0; if (at >= 0) { run(at, total); } };
      return run;
    }
  ];

  /* a choice the room taps before the answer: one picked at a time */
  function pickers(s) {
    each(['.vote button', '.opt'], function (sel) {
      var l = qa(sel, s);
      each(l, function (b) { b.addEventListener('click', function () { each(l, function (x) { x.classList.toggle('picked', x === b); }); }); });
    });
  }

  /* a stop is every element sharing a data-k number ("0 2" = shown at both); the stop now gets .cur, the ones before
     .lit; the slide carries data-at and, on its last stop, data-last. A custom figure's own data-k parts are its steps,
     not the slide's stops: the figure lights them itself */
  function stops(s) { return [].filter.call(qa('[data-k]', s), function (x) { return !x.closest('[data-custom-fig]'); }); }
  function walker(s) {
    each(stops(s), function (x) { var ks = x.getAttribute('data-k').split(' '); if (ks.length > 1) { x.setAttribute('data-ks', ' ' + ks.join(' ') + ' '); x.setAttribute('data-k', ks[0]); } });
    var marks = stops(s), n = +s.getAttribute('data-stops') || 0, i = 0, fns = [];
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
      each(fns, function (f) { f(k, n); });
    }
    each(marks, function (x) { x.addEventListener('click', function () { go(+x.getAttribute('data-k')); }); });
    var old = H[s.id] || {};
    H[s.id] = {
      enter: function () { go(0); if (old.enter) { old.enter(); } if (s.__figReset) { s.__figReset(); } if (s.__figSync) { w.setTimeout(s.__figSync, 0); } },
      leave: function () { if (old.leave) { old.leave(); } },
      step: function (dir) { var k = i + dir; if (k < 0 || k >= n) { return false; } go(k); return true; }
    };
    go(0);
  }

  each(qa('.slide'), function (s) {
    if (!s.id || !(stops(s).length || s.hasAttribute('data-stops'))) { return; }
    walker(s);
  });
})(window, document);


/* ---------------------------------------------------------------- GBDeck */
var GBDeck = (function (w, d) {
  "use strict";

  function el(id) { return d.getElementById(id); }
  function each(list, fn) { Array.prototype.forEach.call(list, fn); }

  w.GB3D = w.GB3D || { wire: function (e, api) { if (e) { e.__gb3dApi = api || {}; } return true; },
                       sync: function () {}, full: function () { return null; }, leave: function () {} };

  var EN = {
    cue: "Instructor cue", noCue: "No cue for this screen.", start: "Start", screen: "Screen {n}", of: "of",
    next: "Next", back: "Back", grid: "All screens", full: "Fullscreen", leave: "Leave", close: "Close",
    fsIn: "Full screen", fsOut: "Exit full screen",
    ovHint: "Tap a screen to jump there · G closes this view",
    hint: "→ / Space next · ← back · F fullscreen · G all screens · N instructor cue",
    missing: "Navigation controls are missing from this page: compile the deck again before delivering this module."
  };
  var LANG = {
    lv: {
      cue: "Norāde instruktoram", noCue: "Šim ekrānam norādes nav.", start: "Sākt", screen: "{n}. ekrāns", of: "no",
      next: "Tālāk", back: "Atpakaļ", grid: "Visi ekrāni", full: "Pilnekrāns", leave: "Iziet", close: "Aizvērt",
      fsIn: "Pilnekrāns", fsOut: "Iziet no pilnekrāna",
      ovHint: "Pieskarieties ekrānam, lai uz to pārietu · G aizver šo skatu",
      hint: "→ / atstarpe – tālāk · ← atpakaļ · F pilnekrāns · G visi ekrāni · N norāde instruktoram"
    },
    ru: {
      cue: "Подсказка для инструктора", noCue: "Для этого экрана подсказки нет.", start: "Начать", screen: "Экран {n}",
      of: "из", next: "Далее", back: "Назад", grid: "Все экраны", full: "Полный экран", leave: "Выйти", close: "Закрыть",
      fsIn: "Полный экран", fsOut: "Выйти из полного экрана",
      ovHint: "Коснитесь экрана, чтобы перейти к нему · G закрывает этот вид",
      hint: "→ / пробел – далее · ← назад · F полный экран · G все экраны · N подсказка для инструктора"
    }
  };

  var LABELS = { btnGrid: ["grid", "G"], btnCue: ["cue", "N"], btnPrev: ["back", "←"], btnNext: ["next", "→"],
                 btnFull: ["full", "F"], btnExit: ["leave", ""] };

  function init(opts) {
    opts = opts || {};
    var TXT = opts.text || {}, T = {}, k;
    var L = LANG[(d.documentElement.getAttribute("lang") || "en").slice(0, 2).toLowerCase()];
    for (k in EN) { if (EN.hasOwnProperty(k)) { T[k] = TXT[k] || (L && L[k]) || EN[k]; } }
    function said(word) { return !!(L || TXT[word]); }

    var slides = Array.prototype.slice.call(d.querySelectorAll(".slide"));
    if (!slides.length) { return null; }

    var landing = el("landing"), progress = el("progress"), counter = el("counter");
    var chrome = el("chrome"), cue = el("cue"), overview = el("overview");
    var blockTag = el("blockTag");
    var btnNext = el("btnNext"), btnPrev = el("btnPrev");
    var cur = 0, started = false, cueOn = false;

    if (slides.length > 1 && (!btnNext || !btnPrev)) {
      var warn = d.createElement("div");
      warn.setAttribute("data-gbdeck-error", "no-touch-nav");
      warn.style.cssText = "position:fixed;left:0;right:0;bottom:0;z-index:99;" +
        "background:#B4453A;color:#fff;padding:14px 18px;font:700 15px/1.4 sans-serif";
      warn.textContent = T.missing;
      d.body.appendChild(warn);
    }

    each(Object.keys(LABELS), function (id) {
      var b = el(id), w = LABELS[id][0], key = LABELS[id][1];
      if (!b || !said(w)) { return; }
      b.setAttribute("aria-label", T[w]);
      b.setAttribute("title", T[w] + (key ? " (" + key + ")" : ""));
    });
    function relabel(node, word) {
      if (!node || !said(word)) { return; }
      var t = null;
      each(node.childNodes, function (c) { if (c.nodeType === 3 && /\S/.test(c.nodeValue)) { t = c; } });
      if (t) { t.nodeValue = t.nodeValue.replace(/\S(?:[\s\S]*\S)?/, T[word]); }
      else if (!node.children.length) { node.textContent = T[word]; }
    }
    var sb = el("startBtn");
    relabel(sb && sb.querySelector(".btn-label"), "start");
    relabel(el("ovClose"), "close");
    relabel(d.querySelector("#overview .ov-head b"), "grid");
    relabel(d.querySelector("#overview .ov-head span"), "ovHint");
    relabel(d.querySelector("#landing .landing-hint"), "hint");
    relabel(d.querySelector(".gbt-topback"), "back");

    var HOOKS = opts.hooks || {};

    function hookFor(i) {
      var s = slides[i];
      if (s && s.id && HOOKS[s.id]) { return HOOKS[s.id]; }
      if (HOOKS[i]) { return HOOKS[i]; }
      return null;
    }

    (function warnUnmatchedHooks() {
      var k, i, ok, keys = [];
      for (k in HOOKS) {
        if (!Object.prototype.hasOwnProperty.call(HOOKS, k)) { continue; }
        ok = false;
        for (i = 0; i < slides.length; i++) {
          if ((slides[i].id && slides[i].id === k) || String(i) === String(k)) {
            ok = true; break;
          }
        }
        if (!ok) { keys.push(k); }
      }
      if (keys.length && w.console && w.console.warn) {
        w.console.warn("GBDeck: " + keys.length + " hook key(s) match no slide id or " +
          "index and will never fire: " + keys.join(", ") +
          ". Key hooks by the slide's id attribute, or by its zero-based index.");
      }
    })();

    function show(idx) {
      idx = Math.max(0, Math.min(slides.length - 1, idx));
      var prevHook = hookFor(cur);
      if (prevHook && prevHook.leave) { prevHook.leave(); }
      each(slides, function (s, i) {
        if (i === idx) { s.classList.add("active"); } else { s.classList.remove("active"); }
      });
      cur = idx;
      var s = slides[idx];
      if (counter) { counter.innerHTML = "<b>" + (idx + 1) + "</b> / " + slides.length; }
      if (progress) { progress.style.width = (100 * (idx + 1) / slides.length) + "%"; }
      if (blockTag) { blockTag.textContent = s.getAttribute("data-block") || ""; }
      if (s.classList.contains("dark")) {
        d.body.classList.add("dark-active");
      } else {
        d.body.classList.remove("dark-active");
      }
      if (cue) {
        cue.innerHTML = '<span class="tag">' + T.cue + "</span>" +
          (s.getAttribute("data-cue") || T.noCue);
      }
      var h = hookFor(idx);
      navState();
      if (h && h.enter) { h.enter(); }
      var L0 = lockFor(idx);
      if (L0) { L0.pos = 0; lockLight(s, L0); }
      markOverview();
      s.scrollTop = 0;
      if (fsBox && fsBox !== boxes3d[idx]) { fsLeave(); }
      if (boxes3d[idx]) {
        var bx = boxes3d[idx];
        fsPlace(bx);
        w.requestAnimationFrame(function () { if (cur === idx) { fsPlace(bx); } });
        each([150, 700], function (ms) { setTimeout(function () { if (cur === idx) { fsPlace(bx); lblSync(bx); } }, ms); });
      }
    }

    /* Back is off on the first slide and Next on the last, unless the slide still has a step that way */
    function navState() {
      var h = hookFor(cur);
      if (btnPrev) { btnPrev.disabled = (cur === 0) && !(h && h.step); }
      if (btnNext) { btnNext.disabled = (cur === slides.length - 1) && !(h && h.step); }
    }

    /* one counter for a slide's figure steps and its lines: a hook that says which line(s) each step lights
       (lines: [[1], [2], [3, 4] ...], go(n, animate)) is driven here, one stop per Next */

    function lockFor(i) {
      var s = slides[i], h = hookFor(i);
      if (!s || !h || !h.lines || !h.go) { return null; }
      if (s.__lock && s.__lock.h === h) { return s.__lock; }
      var nums = [], named = {}, stops = [{ n: 0, line: [] }], k, j;
      each(s.querySelectorAll("[data-i]"), function (x) {
        var v = parseInt(x.getAttribute("data-i"), 10);
        if (!isNaN(v) && nums.indexOf(v) < 0 && !(x.closest && x.closest("svg"))) { nums.push(v); }
      });
      nums.sort(function (a, b) { return a - b; });
      each(h.lines, function (ls) { each(ls || [], function (v) { named[v] = 1; }); });
      var lone = nums.filter(function (v) { return !named[v]; }), at = 0;
      for (k = 0; k < h.lines.length; k++) {
        var ls = h.lines[k] || [], first = ls.length ? Math.min.apply(Math, ls) : null;
        while (first !== null && at < lone.length && lone[at] < first) { stops.push({ n: k, line: [lone[at]] }); at++; }
        stops.push({ n: k + 1, line: ls.slice() });
      }
      for (j = at; j < lone.length; j++) { stops.push({ n: h.lines.length, line: [lone[j]] }); }
      s.__lock = { h: h, stops: stops, pos: 0, busy: false };
      h.sync = function (n) {
        var L = s.__lock;
        if (!L || L.busy) { return; }
        if (L.stops[L.pos].n !== n) {
          for (k = 0; k < L.stops.length; k++) { if (L.stops[k].n === n) { L.pos = k; break; } }
        }
        lockLight(s, L);
      };
      return s.__lock;
    }
    function lockLight(s, L) {
      var lit = [], curL = [], q;
      for (q = 0; q <= L.pos; q++) {
        if (L.stops[q].line.length) { lit = lit.concat(curL); curL = L.stops[q].line; }
      }
      each(s.querySelectorAll("[data-i]"), function (x) { x.classList.remove("cur", "lit"); });
      each(lit, function (v) { each(s.querySelectorAll('[data-i="' + v + '"]'), function (x) { x.classList.add("lit"); }); });
      each(curL, function (v) { each(s.querySelectorAll('[data-i="' + v + '"]'), function (x) { x.classList.add("cur"); }); });
      s.setAttribute("data-at", L.pos);
    }
    function lockGo(s, L, p, animate) {
      L.pos = p;
      L.busy = true;
      try { L.h.go(L.stops[p].n, animate); } finally { L.busy = false; }
      lockLight(s, L);
    }

    function stepHere(dir) {
      var L = lockFor(cur);
      if (L) {
        var p = L.pos + dir;
        if (p < 0 || p >= L.stops.length) { return false; }
        lockGo(slides[cur], L, p, true);
        return true;
      }
      var h = hookFor(cur);
      return !!(h && h.step && h.step(dir));
    }
    function next() { if (stepHere(1)) { return; } if (cur < slides.length - 1) { show(cur + 1); } }
    function prev() {
      if (stepHere(-1)) { return; }
      if (cur > 0) {
        show(cur - 1);
        var L = lockFor(cur);
        if (L) { lockGo(slides[cur], L, L.stops.length - 1, false); }
      }
    }

    function start() {
      started = true;
      if (landing) { landing.classList.add("gone"); }
      show(0);
      requestFull();
    }
    function exitPresentation() {
      started = false;
      if (d.fullscreenElement && d.exitFullscreen) { d.exitFullscreen()["catch"](function () {}); }
      if (overview) { overview.classList.remove("on"); }
      if (landing) { landing.classList.remove("gone"); }
    }
    var startBtn = el("startBtn");
    if (startBtn) { startBtn.addEventListener("click", start); }
    var btnExit = el("btnExit");
    if (btnExit) { btnExit.addEventListener("click", exitPresentation); }

    function requestFull() {
      var root = d.documentElement;
      var rq = root.requestFullscreen || root.webkitRequestFullscreen || root.msRequestFullscreen;
      if (d.fullscreenElement || !rq) { return; }
      try {
        var pr = rq.call(root);
        if (pr && typeof pr["catch"] === "function") { pr["catch"](function () {}); }
      } catch (e) {}
    }
    function toggleFull() {
      if (d.fullscreenElement) {
        if (d.exitFullscreen) { d.exitFullscreen()["catch"](function () {}); }
      } else { requestFull(); }
    }
    var btnFull = el("btnFull");
    if (btnFull) { btnFull.addEventListener("click", toggleFull); }

    var fsBox = null, fsFaked = false, boxes3d = [];
    var ICON_IN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg>';
    var ICON_OUT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5"/></svg>';
    function fsNow() { return d.fullscreenElement || d.webkitFullscreenElement || null; }
    function is3d(s) {
      return /3d/i.test(s.getAttribute("data-visual") || "") || !!s.querySelector("canvas,[data-3d],[data-scene]");
    }
    function boxOf(s) {
      var b = s.querySelector("[data-3d-box]"), st = s.querySelector("[data-stage],[data-3d],[data-scene],canvas");
      if (b) { return b; }
      return st ? (st.closest(".fig") || st.parentNode) : null;
    }
    function fsWord(b, on) {
      b.setAttribute("aria-label", on ? T.fsOut : T.fsIn);
      b.setAttribute("title", on ? T.fsOut + " (Esc)" : T.fsIn);
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.innerHTML = on ? ICON_OUT : ICON_IN;
    }
    function kick(box) {
      w.requestAnimationFrame(function () {
        var e1, e2;
        try { e1 = new Event("resize"); e2 = new CustomEvent("gb3d-resize", { bubbles: true }); }
        catch (x) { e1 = d.createEvent("Event"); e1.initEvent("resize", true, true); e2 = d.createEvent("CustomEvent"); e2.initCustomEvent("gb3d-resize", true, true, null); }
        w.dispatchEvent(e1);
        if (box) { box.dispatchEvent(e2); }
      });
    }
    function fsSync() {
      var now = fsNow();
      if (!fsFaked) { fsBox = (now && now.classList && now.classList.contains("gb-fs3d")) ? now : null; }
      each(boxes3d, function (b) {
        var on = b === fsBox, btn = b.querySelector(".gb-fs3d-btn");
        b.classList[on ? "add" : "remove"]("gb-fs3d-on");
        if (btn) { fsWord(btn, on); }
      });
      d.documentElement.classList[fsFaked ? "add" : "remove"]("gb-fs3d-faked");
      kick(fsBox || boxes3d[cur] || null);
    }
    function fsFake(box) { fsFaked = true; fsBox = box; fsSync(); }
    function fsEnter(box) {
      var rq = box.requestFullscreen || box.webkitRequestFullscreen;
      if (!rq) { fsFake(box); return; }
      try {
        var pr = rq.call(box);
        if (pr && typeof pr["catch"] === "function") { pr["catch"](function () { fsFake(box); }); }
      } catch (x) { fsFake(box); }
    }
    function fsLeave() {
      if (fsFaked) { fsFaked = false; fsBox = null; fsSync(); return; }
      var ex = d.exitFullscreen || d.webkitExitFullscreen;
      if (fsNow() === fsBox && ex) {
        try { var pr = ex.call(d); if (pr && typeof pr["catch"] === "function") { pr["catch"](function () {}); } } catch (x) {}
      }
    }

    function fsPlace(box) {
      var btn = box.querySelector(".gb-fs3d-btn"), R = box.getBoundingClientRect(), best = null;
      if (!btn || !R.width) { return; }
      var words = [];
      each(box.querySelectorAll("button,a,[role=button],[data-3d-part],[data-hint],label,span,p,b,strong,div"), function (x) {
        if (x === btn || btn.contains(x) || x.contains(btn)) { return; }
        var own = false;
        each(x.childNodes, function (c) { if (c.nodeType === 3 && /\S/.test(c.nodeValue)) { own = true; } });
        if (!own && !/^(BUTTON|A)$/.test(x.tagName) && x.getAttribute("role") !== "button") { return; }
        var r = x.getBoundingClientRect();
        if (r.width && r.height) { words.push(r); }
      });

      each([[8, 8, "top", "right"], [8, 8, "top", "left"], [8, 8, "bottom", "right"], [8, 8, "bottom", "left"],
            [8, (R.width - 44) / 2, "top", "left"], [8, (R.width - 44) / 2, "bottom", "left"],
            [(R.height - 44) / 2, 8, "top", "right"], [(R.height - 44) / 2, 8, "top", "left"]], function (c) {
        var x = c[3] === "right" ? R.right - c[1] - 44 : R.left + c[1], y = c[2] === "top" ? R.top + c[0] : R.bottom - c[0] - 44;
        var gap = 1e9, hit = 0;
        each(words, function (r) {
          var dx = Math.max(r.left - (x + 44), x - r.right, 0), dy = Math.max(r.top - (y + 44), y - r.bottom, 0);
          if (!dx && !dy) { hit++; }
          gap = Math.min(gap, Math.sqrt(dx * dx + dy * dy));
        });
        if (!best || hit < best.hit || (hit === best.hit && gap > best.gap + 0.5)) { best = { c: c, gap: gap, hit: hit }; }
      });
      btn.style.top = btn.style.bottom = btn.style.left = btn.style.right = "auto";
      btn.style[best.c[2]] = best.c[0].toFixed(0) + "px";
      btn.style[best.c[3]] = best.c[1].toFixed(0) + "px";
    }

    function scene(box) {
      if (!box) { return null; }
      if (box.__gb3d) { return box.__gb3d; }
      var found = null;
      each(box.querySelectorAll("[data-stage],[data-3d],[data-scene],canvas"), function (x) { if (!found && x.__gb3dApi) { found = x.__gb3dApi; } });
      return found;
    }
    function lblSync(box) {
      var S = scene(box), now = S && S.current ? S.current() : null;
      each(box.querySelectorAll("[data-3d-part]"), function (lb) {
        if (!lb.hasAttribute("role")) {
          lb.setAttribute("role", "button");
          lb.setAttribute("tabindex", "0");
          lb.classList.add("gb3d-lbl");
          if (w.getComputedStyle && w.getComputedStyle(lb).position === "static") { lb.style.position = "relative"; }
        }
        var on = now != null && lb.getAttribute("data-3d-part") === String(now);
        lb.setAttribute("aria-pressed", on ? "true" : "false");
        lb.classList[on ? "add" : "remove"]("gb3d-on");
      });
    }
    function lblPick(box, lb) {
      var S = scene(box), name = lb.getAttribute("data-3d-part");
      if (!S || !S.select) { return; }
      S.select(S.current && String(S.current()) === name ? null : name);
      lblSync(box);
    }
    each(slides, function (s, i) {
      if (!is3d(s)) { return; }
      var box = boxOf(s);
      if (!box || boxes3d.indexOf(box) >= 0) { return; }
      boxes3d[i] = box;
      box.classList.add("gb-fs3d");
      var btn = d.createElement("button");
      btn.type = "button";
      btn.className = "gb-fs3d-btn";
      btn.setAttribute("data-no-zoom", "");
      btn.setAttribute("data-overlay", "");
      fsWord(btn, false);
      btn.addEventListener("click", function (e) {
        e.preventDefault(); e.stopPropagation();
        if (fsBox === box) { fsLeave(); } else { fsEnter(box); }
      });
      box.appendChild(btn);
      box.addEventListener("click", function (e) {
        var lb = e.target && e.target.closest ? e.target.closest("[data-3d-part]") : null;
        if (!lb || !box.contains(lb)) { return; }
        e.stopPropagation();
        lblPick(box, lb);
        if (e.detail) { lb.blur(); }
      });
      box.addEventListener("keydown", function (e) {
        var lb = e.target && e.target.closest ? e.target.closest("[data-3d-part]") : null, kk = e.key || KC3[e.keyCode] || "";
        if (!lb) { return; }
        if (kk === "Enter" || kk === " " || kk === "Spacebar") { e.preventDefault(); lblPick(box, lb); }
        if (DECK_KEYS[kk]) { e.stopPropagation(); }
      });
      each(["pointerdown", "mousedown", "touchstart"], function (ev) {
        box.addEventListener(ev, function (e) {
          if (e.target && e.target.closest && e.target.closest("[data-3d-part]")) { e.stopPropagation(); }
        }, ev === "touchstart" ? { passive: true } : false);
      });
      var again = 0;
      if (w.MutationObserver) {
        new w.MutationObserver(function (ms) {
          if (ms.every(function (m) { return m.target === btn || btn.contains(m.target); })) { return; }
          lblSync(box);
          if (!again) { again = w.requestAnimationFrame(function () { again = 0; if (boxes3d[cur] === box || shown(box)) { fsPlace(box); } }); }
        }).observe(box, { childList: true, subtree: true });
      }
    });
    var KC3 = { 39: "ArrowRight", 37: "ArrowLeft", 32: " ", 34: "PageDown", 33: "PageUp", 36: "Home", 35: "End", 13: "Enter" };
    var DECK_KEYS = { ArrowRight: 1, Right: 1, ArrowLeft: 1, Left: 1, " ": 1, Spacebar: 1, PageDown: 1, PageUp: 1,
                      Home: 1, End: 1, f: 1, F: 1, g: 1, G: 1, n: 1, N: 1, Enter: 1 };

    function shown(box) { var r = box.getBoundingClientRect(); return r.width > 2 && r.height > 2; }
    w.addEventListener("resize", function () {
      w.requestAnimationFrame(function () { boxes3d.forEach(function (bx) { if (bx && (bx === boxes3d[cur] || shown(bx))) { fsPlace(bx); } }); });
    });
    d.addEventListener("fullscreenchange", fsSync);
    d.addEventListener("webkitfullscreenchange", fsSync);
    w.GB3D = {
      wire: function (el, api) {
        var box = el && (el.classList && el.classList.contains("gb-fs3d") ? el : el.closest && el.closest(".gb-fs3d"));
        if (el) { el.__gb3dApi = api || {}; }
        if (!box) { return false; }
        box.__gb3d = api || {};
        lblSync(box);
        return true;
      },
      sync: function (el) { var box = el && el.closest && el.closest(".gb-fs3d"); if (box) { lblSync(box); } },
      full: function () { return fsBox; },
      leave: fsLeave
    };

    var ovGrid = el("ovGrid");
    if (ovGrid && !ovGrid.children.length) {
      each(slides, function (s, i) {
        var b = d.createElement("button");
        b.type = "button";
        b.className = "ov-item";
        b.innerHTML =
          '<span class="n">' + (i + 1) + "</span>" +
          '<span class="t">' + (s.getAttribute("data-title") ||
            (T.screen.indexOf("{n}") < 0 ? T.screen + " " + (i + 1) : T.screen.replace("{n}", i + 1))) + "</span>" +
          '<span class="k">' + (s.getAttribute("data-kind") || "") + "</span>";
        b.addEventListener("click", function () {
          if (overview) { overview.classList.remove("on"); }
          show(i);
        });
        ovGrid.appendChild(b);
      });
    }
    function markOverview() {
      if (!ovGrid) { return; }
      each(ovGrid.children, function (c, i) {
        if (i === cur) { c.classList.add("cur"); } else { c.classList.remove("cur"); }
      });
    }
    function toggleOverview() {
      if (!started || !overview) { return; }
      overview.classList.toggle("on");
      markOverview();
    }
    var btnGrid = el("btnGrid");
    if (btnGrid) { btnGrid.addEventListener("click", toggleOverview); }
    var ovClose = el("ovClose");
    if (ovClose) { ovClose.addEventListener("click", toggleOverview); }

    function toggleCue() {
      if (!cue) { return; }
      cueOn = !cueOn;
      if (cueOn) { cue.classList.add("on"); } else { cue.classList.remove("on"); }
    }
    var btnCue = el("btnCue");
    if (btnCue) { btnCue.addEventListener("click", toggleCue); }

    var KC = { 39: "ArrowRight", 37: "ArrowLeft", 32: " ", 34: "PageDown", 33: "PageUp",
               70: "f", 36: "Home", 35: "End", 13: "Enter", 71: "g", 78: "n", 27: "Escape" };
    d.addEventListener("keydown", function (e) {
      var k = e.key || KC[e.keyCode] || "";
      if (fsBox) {
        if (k === "Escape" && fsFaked) { e.preventDefault(); fsLeave(); }
        return;
      }
      if (!started) {
        if (k === "Enter" || k === " ") { e.preventDefault(); start(); }
        return;
      }
      if (overview && overview.classList.contains("on")) {
        if (k === "g" || k === "G" || k === "Escape") { e.preventDefault(); toggleOverview(); }
        return;
      }
      switch (k) {
        case "ArrowRight": case "Right": case " ": case "PageDown":
          e.preventDefault(); next(); break;
        case "ArrowLeft": case "Left": case "PageUp":
          e.preventDefault(); prev(); break;
        case "f": case "F": toggleFull(); break;
        case "g": case "G": e.preventDefault(); toggleOverview(); break;
        case "n": case "N": e.preventDefault(); toggleCue(); break;
        case "Home": show(0); break;
        case "End": show(slides.length - 1); break;
      }
    });

    if (btnNext) { btnNext.addEventListener("click", next); }
    if (btnPrev) { btnPrev.addEventListener("click", prev); }

    var tx = null, ty = null;
    var GUARD = "input,textarea,select,button,a,.cbtn,.ov-item,[data-motion],svg";
    d.addEventListener("touchstart", function (e) {
      if (!started || fsBox || e.touches.length !== 1) { tx = null; return; }
      var t = e.target;
      if (t && t.closest && t.closest(GUARD)) { tx = null; return; }
      tx = e.touches[0].clientX; ty = e.touches[0].clientY;
    }, { passive: true });
    d.addEventListener("touchend", function (e) {
      if (tx === null || !started) { return; }
      var dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty;
      if (Math.abs(dx) > 60 && Math.abs(dx) > 1.6 * Math.abs(dy)) {
        if (dx < 0) { next(); } else { prev(); }
      }
      tx = null;
    }, { passive: true });

    var idle = null;
    function poke() {
      if (!chrome) { return; }
      chrome.classList.remove("idle");
      if (blockTag) { blockTag.classList.remove("idle"); }
      clearTimeout(idle);
      idle = setTimeout(function () {
        chrome.classList.add("idle");
        if (blockTag) { blockTag.classList.add("idle"); }
      }, 4200);
    }
    each(["mousemove", "touchstart", "keydown", "click"], function (ev) {
      d.addEventListener(ev, poke, { passive: true });
    });
    poke();

    return {
      show: show, next: next, prev: prev, start: start, exit: exitPresentation,
      toggleCue: toggleCue, toggleOverview: toggleOverview,
      count: slides.length,
      current: function () { return cur; },
      started: function () { return started; }
    };
  }

  return { init: init };
})(window, document);

