/* ==========================================================================
   kit3d.js - the 3D KIT of the Course Factory (course-visuals/kit3d). "3D kit (to merge after 2.63.3)".

   A 3D scene is a SPEC - a short JSON: the parts and where they stand, the labels, the steps (camera,
   highlight, state) and the controls. The kit draws it and gives every scene, unasked:
     - the look of the hand-made IGF scenes (M01-M15, 2026-10): ACES tone mapping, a procedural studio
       environment, one soft sun shadow drawn once, the course palette, cut-aways that show the insides;
     - labels ON the parts - an amber dot on the part, a white stem, a pill - that never cover each other,
       a control, the Full screen button or the box edge (the hand-made settle pass, IGF slide review
       2026-10-22), and that select their part (data-3d-part + GB3D.wire, 2.63.2);
     - framing that fills its box: the scene's box is fitted to the canvas at every size, a step or a
       tapped part is framed from its own box;
     - a tap on a part: it glows blue, its pill lights, the camera frames it; again (or beside) lets go;
     - steps that the deck's Next / Back walk (GB_HOOKS step), each with its camera, highlight and state,
       and the slide's own lines lit (line: 2), as the 2D kit does;
     - full screen (the deck's button; its own outside a deck), the poster fallback ([data-poster]),
       no-WebGL message, context loss, prefers-reduced-motion;
     - tablet performance: draws only on demand, pixel ratio <= 2, shadows once, static meshes merged
       per part and material, built and shader-compiled on the slide BEFORE (window.__noPrepare),
       window.__scene3d for perf3d.mjs / smoke3d.py.
   SPEC.md is the format; PARTS.md the parts and how to add one (KIT3D.define).

   In a deck:  <div class="fill fig kit3d-fig" data-3d-box>
                 <div class="kit3d-stage" data-stage data-kit3d="#k3-s05"> <img data-poster ...> </div>
                 <script type="application/json" id="k3-s05">{ ...spec... }</script></div>
               after three.min.js:  <script src="../assets/kit3d.js"></script>   (kit3d.css in the head)
   Alone:      KIT3D.mount(element, spec) -> scene api {select, step, state, info, snapshot, dispose}

   Global THREE r128 (the factory's course-module-ui/templates/vendor/three.min.js). ES5 only - an old
   Android WebView: no arrow functions, let/const, classes or template strings.
   ========================================================================== */
(function (w, d) {
  'use strict';

  var T = null;                                   /* THREE, taken when the first scene is built */
  /* the colours that mean something are the brand's tokens, read from the page (the value after each is the token's
     own, for a scene shown alone): amber is "now", good is good, hazard is the one red. The palette below is what
     things are made of - steel, insulation, LNG - and stays the colour of the real material. */
  var ROOT = w.getComputedStyle && d.documentElement ? w.getComputedStyle(d.documentElement) : null;
  function tok(name, dflt) {
    var v = ROOT ? String(ROOT.getPropertyValue(name) || '').trim() : '';
    return /^#[0-9a-f]{6}$/i.test(v) ? v : dflt;
  }
  var NAVY = tok('--navy', '#0A2463'), BLUE = tok('--blue', '#53A7DB'), AMBER = tok('--amber', '#E9A51E');
  var GOOD = tok('--good', '#12805A'), HAZARD = tok('--fig-hazard', tok('--warn', '#B4453A'));
  var DEG = Math.PI / 180;
  var PIXEL_BUDGET = 2.4e6;           /* 2.70.0 - the most pixels a frame draws (P.size) */
  /* the camera is the kit's: it fits the box to the panel it is in. The builder's "fill" is only a margin hint, kept inside
     these limits; FRAMING_MIN_SHARE is the least a model may fill of the panel (its longer side against the panel's side),
     the one number the build's framing check (audit_framing3d.js, P.framing) judges by */
  var FILL_MIN = 0.6, FILL_MAX = 0.96, FRAMING_MIN_SHARE = 0.45;
  /* lite light: a device a scene juddered on is remembered, and every scene after builds lite there (P.goLite) */
  var LITE_KEY = 'kit3d.lite';
  function slowDevice(set) {
    try {
      if (set) { w.localStorage.setItem(LITE_KEY, '1'); }
      return w.localStorage.getItem(LITE_KEY) === '1';
    } catch (e) { return !!set; }
  }
  var PART = {};                                  /* part type -> builder(k, p) */
  var PART_INFO = {};                             /* part type -> {family, about} for check_kit3d / PARTS.md */
  var scenes = [];

  /* ---- the palette: [colour (sRGB), roughness, metalness] - taken from the hand-made scenes ---- */
  var PAL = {
    steel: ['#8f9ba6', 0.45, 0.6], steel_mid: ['#8c98a3', 0.4, 0.7], steel_dark: ['#5b6670', 0.5, 0.6],
    steel_black: ['#2c363f', 0.6, 0.4], flange: ['#74808b', 0.45, 0.65], pipe: ['#a8b3bd', 0.4, 0.6],
    hull: ['#33475c', 0.6, 0.35], deck: ['#566574', 0.78, 0.3], side: ['#6f7d8b', 0.7, 0.35],
    floor: ['#cfd9e2', 0.85, 0.0], floor_dark: ['#46535f', 0.7, 0.35], wall: ['#8493a1', 0.85, 0.05],
    frame: ['#6c7b89', 0.6, 0.35], trim: ['#e4e9ee', 0.6, 0.1],
    shell: ['#d6dce2', 0.36, 0.62], tank: ['#e2e7ec', 0.42, 0.38], ring: ['#c3cad1', 0.4, 0.6],
    saddle: ['#56616c', 0.7, 0.3], insulation: ['#e9dfc2', 0.92, 0.0], barrier: ['#b07a2e', 0.55, 0.3],
    membrane: ['#d3dae0', 0.3, 0.85], stainless: ['#d6dde3', 0.3, 0.8],
    gas: ['#e3b023', 0.45, 0.25], cold: ['#cfe8f4', 0.55, 0.05], vapour: ['#e3b023', 0.45, 0.25],
    red: [HAZARD, 0.5, 0.1], amber: [AMBER, 0.5, 0.0], yellow: ['#e3b023', 0.5, 0.2],
    green: [GOOD, 0.5, 0.1], rubber: ['#2b333c', 0.8, 0.1],
    engine: ['#3a6a94', 0.45, 0.35], engine_dark: ['#2c4f6f', 0.5, 0.4], cover: ['#c4ccd3', 0.5, 0.3],
    foundation: ['#4d5660', 0.7, 0.4], cabinet: ['#e6eaee', 0.5, 0.1], panel: ['#cdd5db', 0.5, 0.15],
    screen: ['#2f3a44', 0.3, 0.2], accommodation: ['#e8ecef', 0.7, 0.05], window: ['#2a3d52', 0.2, 0.3],
    skin: ['#e0b58f', 0.7, 0.0], overall: ['#e46b1f', 0.8, 0.0], helmet: ['#f2f2f2', 0.4, 0.0],
    lng: ['#5fb4ea', 0.15, 0.0], glass: ['#cfe6f4', 0.12, 0.0]
  };
  var TINT = { amber: '#f0c36a', green: '#7fcf9d', blue: '#86b8ee', grey: '#b8c6d4', red: '#f08f86', violet: '#b9a3e3' };
  var ZONE = ['#ff4040', '#ff9a1f', '#f4e04d'];   /* zone 0 red, 1 amber, 2 yellow (IGF M07) */

  function each(o, fn) { var k; for (k in o) { if (Object.prototype.hasOwnProperty.call(o, k)) { fn(o[k], k); } } }
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function num(v, dflt) { return typeof v === 'number' && isFinite(v) ? v : dflt; }
  function now() { return (w.performance && w.performance.now) ? w.performance.now() : new Date().getTime(); }
  function ease(u) { return u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2; }
  function v3(a, dflt) { return a && a.length === 3 ? a : (dflt || [0, 0, 0]); }
  function el(tag, cls, parent) { var e = d.createElement(tag); if (cls) { e.className = cls; } if (parent) { parent.appendChild(e); } return e; }
  function hasCls(e, c) { return (' ' + e.className + ' ').indexOf(' ' + c + ' ') >= 0; }
  function setCls(e, c, on) {
    if (on && !hasCls(e, c)) { e.className += ' ' + c; }
    if (!on && hasCls(e, c)) { e.className = (' ' + e.className + ' ').replace(' ' + c + ' ', ' ').replace(/^\s+|\s+$/g, ''); }
  }
  var reduce = false;
  try { reduce = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e0) { reduce = false; }

  /* "pipe.cut > 0.5", "!tcs.open", "gas.on" - a condition on the scene's states */
  function test(S, expr) {
    if (!expr) { return true; }
    var m = /^\s*(!?)\s*([\w.\-]+)\s*(?:(>=|<=|>|<|==)\s*([\d.]+))?\s*$/.exec(String(expr));
    if (!m) { return true; }
    var st = S.states[m[2]], v = st ? st.v : 0, r;
    if (m[3]) {
      var b = parseFloat(m[4]);
      r = m[3] === '>' ? v > b : m[3] === '<' ? v < b : m[3] === '>=' ? v >= b : m[3] === '<=' ? v <= b : Math.abs(v - b) < 1e-6;
    } else { r = v > 0.5; }
    return m[1] ? !r : r;
  }

  /* ======================================================================== the builder a part draws with */
  function Builder(S) {
    var k = this;
    k.S = S; k.T = T; k.cur = null; k.g = S.root; k.stack = [];
    k.PAL = PAL; k.TINT = TINT; k.ZONE = ZONE; k.AMBER = AMBER; k.BLUE = BLUE; k.NAVY = NAVY;
  }
  var B = Builder.prototype;
  B.col = function (hex) {
    var c = new T.Color(hex);
    if (c.convertSRGBToLinear) { c.convertSRGBToLinear(); }
    return c;
  };
  /* a part of its own while it is built: every mesh and material from here on belongs to it (glow, pick, frame) */
  B.part = function (id, info) {
    var S = this.S;
    if (!id) { this.cur = null; return null; }
    var p = S.parts[id];
    if (!p) {
      p = S.parts[id] = { id: id, items: [], mats: [], g: 0, g0: 0, g1: 0, anchors: {}, kids: [], parent: null,
                          pick: true, name: '' };
      S.order.push(id);
    }
    if (info) { each(info, function (v, n) { p[n] = v; }); }
    this.cur = p;
    return p;
  };
  /* a sub-part (a pipe's inner pipe, a hull's space): selectable alone; selecting the parent lights it too */
  B.sub = function (id, info) {
    var parent = this.cur, p = this.part(id, info);
    if (parent && parent !== p && !p.parent) { p.parent = parent.id; parent.kids.push(id); }
    return p;
  };
  B.track = function (g) { this.S.geos.push(g); return g; };
  /* a material: a palette name ("gas"), or {color, rough, metal}; extra: opacity, double, clip [planes], emissive,
     depthTest, flat. Each part has its own copy, so it can glow alone. */
  B.mat = function (name, extra) {
    var S = this.S, src = typeof name === 'string' ? (PAL[name] || [name, 0.5, 0.2]) : [name.color || '#8f9ba6',
      num(name.rough, 0.5), num(name.metal, 0.2)];
    var x = extra || {}, key = [src.join(','), this.cur ? this.cur.id : '', x.opacity, x.double, x.emissive, x.depthTest,
      x.flat, x.clip ? x.clip.map(function (c) { return c.id; }).join('+') : ''].join('|');
    if (S.matCache[key]) { return S.matCache[key]; }
    var p = { color: this.col(src[0]), roughness: src[1], metalness: src[2] };
    if (x.opacity != null && x.opacity < 1) { p.transparent = true; p.opacity = x.opacity; p.depthWrite = false; }
    if (x.double || p.transparent) { p.side = T.DoubleSide; }
    if (x.clip) { p.clippingPlanes = x.clip.map(function (c) { return c.plane; }); p.clipShadows = true; p.side = T.DoubleSide; }
    if (x.emissive) { p.emissive = this.col(x.emissive); p.emissiveIntensity = num(x.emissiveIntensity, 1); }
    if (x.depthTest === false) { p.depthTest = false; }
    if (x.flat) { p.flatShading = true; }
    var m;
    /* lite: lit once per corner, not per pixel - no roughness, no metal shine */
    if (S.lite) { delete p.roughness; delete p.metalness; m = new T.MeshLambertMaterial(p); }
    else { m = new T.MeshStandardMaterial(p); }
    this.reg(m);
    S.matCache[key] = m;
    return m;
  };
  /* a see-through panel or a ghost wall: unlit, double sided, no depth write */
  B.basic = function (hex, opacity, extra) {
    var p = { color: this.col(hex), transparent: opacity < 1, opacity: opacity, side: T.DoubleSide, depthWrite: false };
    if (extra) { each(extra, function (v, n) { p[n] = v; }); }
    var m = new T.MeshBasicMaterial(p);
    this.reg(m);
    return m;
  };
  B.reg = function (m) {
    this.S.mats.push(m);
    if (this.cur) {
      this.cur.mats.push(m);
      m.userData.part = this.cur.id;
      if (m.color) { m.userData.c0 = m.color.clone(); }
      m.userData.o0 = m.opacity;
      if (m.emissive) { m.userData.e0 = m.emissive.clone(); m.userData.ei0 = m.emissiveIntensity; }
    }
    return m;
  };
  /* placing: k.push([x,y,z], rotYdeg, scale) ... k.pop() */
  B.push = function (at, rot, scale, flip) {
    var g = new T.Group(), a = v3(at);
    g.position.set(a[0], a[1], a[2]);
    if (rot) { g.rotation.y = rot * DEG; }
    if (scale) { g.scale.set(scale, scale, scale); }
    if (flip === 'x') { g.scale.x *= -1; } else if (flip === 'z') { g.scale.z *= -1; }   /* a mirror image (an engine turned end for end) */
    this.g.add(g);
    this.stack.push(this.g);
    this.g = g;
    g.updateMatrixWorld(true);
    return g;
  };
  B.pop = function () { this.g = this.stack.pop() || this.S.root; };
  B.add = function (geo, mat, x, y, z, o) {
    o = o || {};
    var m = new T.Mesh(this.track(geo), mat);
    m.position.set(x || 0, y || 0, z || 0);
    var see = mat.transparent || mat.isMeshBasicMaterial;
    m.castShadow = o.cast != null ? !!o.cast : !see;
    m.receiveShadow = o.recv != null ? !!o.recv : !mat.isMeshBasicMaterial;
    if (o.order != null) { m.renderOrder = o.order; } else if (see) { m.renderOrder = 2; }
    if (o.keep) { m.userData.keep = true; }
    if (o.noPick) { m.userData.noPick = true; }
    if (o.rx) { m.rotation.x = o.rx; } if (o.ry) { m.rotation.y = o.ry; } if (o.rz) { m.rotation.z = o.rz; }
    this.claim(m);
    (o.parent || this.g).add(m);
    return m;
  };
  B.claim = function (m) {
    if (this.cur && m) { m.userData.part = this.cur.id; this.cur.items.push(m); }
    return m;
  };
  B.box = function (w0, h, d0, mat, x, y, z, o) { return this.add(new T.BoxGeometry(w0, h, d0), mat, x, y, z, o); };
  /* a cylinder along 'x', 'y' or 'z'; o.open, o.seg, o.r2 (other end radius), o.t0 / o.tl (part of the round) */
  B.cyl = function (axis, r, len, mat, x, y, z, o) {
    o = o || {};
    var g = new T.CylinderGeometry(o.r2 != null ? o.r2 : r, r, len, o.seg || 32, 1, !!o.open, o.t0 || 0, o.tl || Math.PI * 2);
    if (axis === 'x') { g.rotateZ(-Math.PI / 2); } else if (axis === 'z') { g.rotateX(Math.PI / 2); }
    return this.add(g, mat, x, y, z, o);
  };
  B.ball = function (r, mat, x, y, z, o) { return this.add(new T.SphereGeometry(r, (o && o.seg) || 20, 14), mat, x, y, z, o); };
  /* a ring round the axis (a handwheel, a stiffening ring) */
  B.ring = function (axis, R, r, mat, x, y, z, o) {
    var g = new T.TorusGeometry(R, r, 8, (o && o.seg) || 32);
    if (axis === 'x') { g.rotateY(Math.PI / 2); } else if (axis === 'y') { g.rotateX(Math.PI / 2); }
    return this.add(g, mat, x, y, z, o);
  };
  var UP = null;
  /* a thin cylinder from a to b */
  B.seg = function (a, b, r, mat, o) {
    if (!UP) { UP = new T.Vector3(0, 1, 0); }
    var dv = new T.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), len = dv.length();
    if (len < 1e-6) { return null; }
    var m = this.add(new T.CylinderGeometry(r, r, len, (o && o.seg) || 16, 1, !!(o && o.open)), mat,
      (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, o);
    m.quaternion.setFromUnitVectors(UP, dv.normalize());
    return m;
  };
  /* an arrow head with its tip at tip, pointing along dir */
  B.cone = function (tip, dir, r, h, mat, o) {
    if (!UP) { UP = new T.Vector3(0, 1, 0); }
    var dv = new T.Vector3(dir[0], dir[1], dir[2]).normalize();
    var m = this.add(new T.ConeGeometry(r, h, 16), mat, tip[0] - dv.x * h / 2, tip[1] - dv.y * h / 2, tip[2] - dv.z * h / 2, o);
    m.quaternion.setFromUnitVectors(UP, dv);
    return m;
  };
  /* a pipe run through points: straight legs and a ball at each bend */
  B.run = function (pts, r, mat, o) {
    var i, out = [];
    for (i = 0; i < pts.length - 1; i++) { out.push(this.seg(pts[i], pts[i + 1], r, mat, o)); }
    for (i = 1; i < pts.length - 1; i++) { out.push(this.ball(r * 1.02, mat, pts[i][0], pts[i][1], pts[i][2], o)); }
    return out;
  };
  /* a smooth tube through points (a hose) */
  B.tube = function (pts, r, mat, o) {
    var vs = pts.map(function (p) { return new T.Vector3(p[0], p[1], p[2]); });
    var c = new T.CatmullRomCurve3(vs, false, 'catmullrom', 0.5);
    return this.add(new T.TubeGeometry(c, Math.max(24, pts.length * 12), r, (o && o.seg) || 14, false), mat, 0, 0, 0, o);
  };
  B.lines = function (pts, hex, o) {
    var g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(pts, 3));
    var m = o && o.dash ? new T.LineDashedMaterial({ color: this.col(hex), dashSize: o.dash, gapSize: o.gap || o.dash * 0.7,
      transparent: true, opacity: num(o.opacity, 0.9) }) : new T.LineBasicMaterial({ color: this.col(hex),
      transparent: o && o.opacity != null, opacity: num(o && o.opacity, 1) });
    this.reg(m);
    var l = new T.LineSegments(this.track(g), m);
    if (o && o.dash) { l.computeLineDistances(); }
    if (o && o.order != null) { l.renderOrder = o.order; }
    l.userData.noPick = true;
    this.g.add(l);
    return l;
  };
  B.boxEdges = function (x0, x1, y0, y1, z0, z1) {
    var p = [], a, b, xs = [x0, x1], ys = [y0, y1], zs = [z0, z1];
    for (a = 0; a < 2; a++) {
      for (b = 0; b < 2; b++) {
        p.push(x0, ys[a], zs[b], x1, ys[a], zs[b]);
        p.push(xs[a], y0, zs[b], xs[a], y1, zs[b]);
        p.push(xs[a], ys[b], z0, xs[a], ys[b], z1);
      }
    }
    return p;
  };
  /* many copies of one shape as ONE draw call; list of [x, y, z] or {at, rx, ry, rz, s:[sx,sy,sz]} */
  B.many = function (geo, mat, list, o) {
    var im = new T.InstancedMesh(this.track(geo), mat, list.length), dm = new T.Object3D(), i, it, a;
    for (i = 0; i < list.length; i++) {
      it = list[i]; a = Array.isArray(it) ? it : it.at;     /* not it.at on an array: that is Array.prototype.at */
      dm.position.set(a[0], a[1], a[2]);
      dm.rotation.set(it.rx || 0, it.ry || 0, it.rz || 0);
      if (it.s) { dm.scale.set(it.s[0], it.s[1], it.s[2]); } else { dm.scale.set(1, 1, 1); }
      dm.updateMatrix();
      im.setMatrixAt(i, dm.matrix);
    }
    im.castShadow = !(o && o.cast === false); im.receiveShadow = true;
    this.claim(im);
    this.g.add(im);
    this.S.disposeLater.push(im);
    return im;
  };
  /* a clipping plane: what lies on the side the normal points AWAY from is cut off. Given in the part's own
     coordinates; c.set(constant) moves it (a state can open a cut). */
  B.clip = function (normal, constant) {
    var S = this.S, local = new T.Plane(new T.Vector3(normal[0], normal[1], normal[2]).normalize(), constant || 0);
    this.g.updateMatrixWorld(true);
    var mw = this.g.matrixWorld.clone(), c = { id: 'c' + (S.clipN++), local: local, plane: local.clone().applyMatrix4(mw) };
    c.set = function (k0) { c.local.constant = k0; c.plane.copy(c.local).applyMatrix4(mw); };
    return c;
  };
  /* a state of the scene ("pipe.cut"): a number a step or a control sets, tweened; fn(v) shows it */
  B.state = function (name, v0, fn) {
    var S = this.S, st = S.states[name];
    if (!st) { st = S.states[name] = { v: v0 || 0, v0: v0 || 0, fns: [] }; }
    st.fns.push(fn);
    fn(st.v);
    return st;
  };
  /* a point a label can stand on, in the part's own coordinates */
  B.anchor = function (name, at) {
    if (!this.cur) { return; }
    var v = new T.Vector3(at[0], at[1], at[2]);
    this.g.updateMatrixWorld(true);
    v.applyMatrix4(this.g.matrixWorld);
    this.cur.anchors[name] = [v.x, v.y, v.z];
  };
  /* a label the part makes itself (a dimension's value, the names of a hull's spaces); at in the part's coordinates */
  B.label = function (lb) {
    var v = new T.Vector3(lb.at[0], lb.at[1], lb.at[2]), x = {};
    this.g.updateMatrixWorld(true);
    v.applyMatrix4(this.g.matrixWorld);
    each(lb, function (val, n) { x[n] = val; });
    x.at = [v.x, v.y, v.z];
    if (!x.part && this.cur) { x.part = this.cur.id; }
    this.S.autoLabels.push(x);
  };
  /* something that moves by itself while it is on (gas, flow): fn(t seconds since on) -> true while it still moves */
  B.anim = function (name, fn) { this.S.anims.push({ name: name, fn: fn, t0: 0, on: false }); };

  /* ======================================================================== the scene */
  function Scene(spec, stage, opt) {
    var S = this;
    S.spec = spec; S.stage = stage; S.opt = opt || {};
    S.parts = {}; S.order = []; S.states = {}; S.anims = []; S.autoLabels = []; S.clipN = 0;
    S.geos = []; S.mats = []; S.matCache = {}; S.disposeLater = []; S.listeners = [];
    S.built = false; S.live = false; S.dead = false; S.frames = 0; S.step = 0; S.sel = null; S.lit = {};
    S.free = false;                     /* the presenter turned the view by hand since the last step / pick */
    S.raf = 0; S.tween = null; S.shadowsDone = false;
    /* "light": "full" | "lite" | "auto" (lite on a device a scene juddered on before, and lite from the moment one does) */
    S.lightMode = spec.light === 'full' || spec.light === 'lite' ? spec.light : 'auto';
    S.lite = S.lightMode === 'lite' || (S.lightMode === 'auto' && slowDevice());
    S.shadows = spec.shadows !== false && !S.lite;
  }
  var P = Scene.prototype;

  P.listen = function (t, type, fn, o) { t.addEventListener(type, fn, o || false); this.listeners.push([t, type, fn, o || false]); };

  /* ---- the DOM: a wrap in the stage, the canvas, the label layer, the controls ---- */
  P.dom = function () {
    var S = this, st = S.stage, spec = S.spec;
    if (w.getComputedStyle && w.getComputedStyle(st).position === 'static') { st.style.position = 'relative'; }
    S.wrap = el('div', 'k3', st);
    S.wrap.setAttribute('role', 'img');
    S.wrap.setAttribute('aria-label', spec.label || spec.title || '3D model');
    S.labelLayer = el('div', 'k3-labels', S.wrap);
    S.labelLayer.style.visibility = 'hidden';
    if (spec.pill_max) { S.wrap.style.setProperty('--k3-pill-max', spec.pill_max + 'px'); }   /* the widest a pill wraps at */
    S.ctl = el('div', 'k3-ctl' + (spec.controls_at === 'right' ? ' k3-ctl-col' : ''), S.wrap);
    /* captions: one line of words top left for the state the scene is in (IGF M04 "Warm natural gas: rises to the
       deckhead") - {"text", "when"}, the first whose state holds */
    if (spec.captions && spec.captions.length) { S.cap = el('div', 'k3-cap', S.wrap); S.cap.setAttribute('aria-live', 'polite'); }
    S.poster = st.querySelector('[data-poster]');
  };

  P.renderer = function () {
    var S = this, r;
    try {
      r = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: false, powerPreference: 'high-performance' });
    } catch (e1) { r = null; }
    if (!r) { return null; }
    r.setPixelRatio(Math.min(w.devicePixelRatio || 1, 2));
    r.outputEncoding = T.sRGBEncoding;
    r.toneMapping = T.ACESFilmicToneMapping;
    r.toneMappingExposure = num(S.spec.exposure, 1.05);
    r.localClippingEnabled = true;
    r.shadowMap.enabled = S.shadows;
    r.shadowMap.type = T.PCFSoftShadowMap;
    r.shadowMap.autoUpdate = false;               /* the scene stands still: shadows are worked out once */
    r.setClearColor(0x000000, 0);
    return r;
  };

  /* a soft studio light, made once from a gradient sphere and three bright panels (the hand-made scenes' makeEnv) */
  P.env = function () {
    var S = this, pm = new T.PMREMGenerator(S.r), es = new T.Scene(), R = 40;
    var sg = new T.SphereGeometry(R, 24, 12), pos = sg.attributes.position, cols = [], i, y, k;
    for (i = 0; i < pos.count; i++) {
      y = pos.getY(i) / R;
      if (y >= 0) { cols.push(0.88 - 0.30 * y, 0.92 - 0.20 * y, 0.95 - 0.02 * y); }
      else { k = 1 + y; cols.push(0.22 + 0.66 * k, 0.24 + 0.68 * k, 0.27 + 0.68 * k); }
    }
    sg.setAttribute('color', new T.Float32BufferAttribute(cols, 3));
    var sm = new T.MeshBasicMaterial({ vertexColors: true, side: T.BackSide });
    es.add(new T.Mesh(sg, sm));
    var pg = new T.PlaneGeometry(26, 12), specs = [[-22, 24, 18, 5.0], [26, 14, -8, 2.6], [0, 8, 30, 2.0]], pms = [];
    for (i = 0; i < specs.length; i++) {
      var pmat = new T.MeshBasicMaterial({ side: T.DoubleSide });
      pmat.color.setRGB(specs[i][3], specs[i][3], specs[i][3] * 1.04);
      var pmesh = new T.Mesh(pg, pmat);
      pmesh.position.set(specs[i][0], specs[i][1], specs[i][2]);
      pmesh.lookAt(0, 0, 0);
      es.add(pmesh);
      pms.push(pmat);
    }
    S.envRT = pm.fromScene(es, 0.03);
    S.scene.environment = S.envRT.texture;
    pm.dispose(); sg.dispose(); sm.dispose(); pg.dispose();
    for (i = 0; i < pms.length; i++) { pms[i].dispose(); }
  };

  /* ---- build: renderer, light, every part, labels, controls ---- */
  P.build = function () {
    var S = this, spec = S.spec, i;
    if (S.built || S.dead) { return S.ok; }
    S.built = true;
    T = T || w.THREE;
    if (!T) { S.fail('three.js is not loaded'); return false; }
    S.dom();
    S.r = S.renderer();
    if (!S.r) { S.fail('no WebGL'); return false; }
    S.wrap.insertBefore(S.r.domElement, S.labelLayer);
    S.scene = new T.Scene();
    S.root = new T.Group();
    S.scene.add(S.root);
    var envOk = !S.lite;
    if (envOk) { try { S.env(); } catch (e2) { envOk = false; S.scene.environment = null; } }
    S.hemi = new T.HemisphereLight(0xf2f7ff, 0x5a6672, envOk ? 0.30 : 0.95);
    S.scene.add(S.hemi);
    S.sun = new T.DirectionalLight(0xfff6e8, envOk ? 0.85 : 1.0);
    S.sun.castShadow = S.shadows;
    S.sun.shadow.mapSize.set(2048, 2048);
    S.sun.shadow.bias = -0.0006;
    S.sun.shadow.normalBias = 0.03;
    S.scene.add(S.sun); S.scene.add(S.sun.target);

    var k = new Builder(S), list = spec.parts || [], p, fn, ok = true;
    S.k = k;
    for (i = 0; i < list.length; i++) {
      p = deckRelation(list, list[i], S);
      fn = PART[p.type];
      if (!fn) { S.warn('part "' + (p.id || i) + '": the kit has no part type "' + p.type + '"'); continue; }
      k.g = S.root; k.stack = [];
      /* the same id again is more of the same part: a space's pipes and valves are that space (IGF M01 'tcs') */
      var info = { type: p.type, name: p.name || '', pick: p.pick !== false && !!p.id };
      if (p.az != null) { info.az = p.az; }           /* the angle a tap on it frames it from (IGF M03 PARTS[].az) */
      if (p.el != null) { info.el = p.el; }
      k.part(p.id || ('_' + p.type + i), info);
      k.push(p.at, p.rot, p.scale, p.flip);
      try { fn(k, p); } catch (e3) { ok = false; S.warn('part "' + (p.id || i) + '" (' + p.type + '): ' + e3.message); }
      k.pop();
      k.part(null);
    }
    if (!ok && S.opt.strict) { S.fail('a part failed to build'); return false; }
    /* "<id>.ghost": any part turns see-through steel (0..1) - the inside of a tank or a pipe shown without a cut (IGF M07:
       the red zone 0 inside the tank and the pipes). Made only for the parts a spec names it for. */
    var txt = JSON.stringify(spec.steps || []) + JSON.stringify(spec.controls || []) + JSON.stringify(spec.states || {});
    each(S.parts, function (p) {
      if (txt.indexOf('"' + p.id + '.ghost"') < 0) { return; }
      var ms = p.mats.filter(function (m) { return m.isMeshStandardMaterial || m.isMeshLambertMaterial; });
      k.cur = p;
      k.state(p.id + '.ghost', 0, function (v) {
        ms.forEach(function (m) {
          var o0 = m.userData.o0 == null ? 1 : m.userData.o0, see = v > 0.01;
          if (m.transparent !== (see || o0 < 1)) { m.transparent = see || o0 < 1; m.needsUpdate = true; }
          m.opacity = o0 + (0.22 - o0) * v;
          m.depthWrite = v < 0.5 && o0 >= 1;
        });
      });
      k.cur = null;
    });
    S.scene.updateMatrixWorld(true);
    S.measure();
    S.light();
    if (spec.merge !== false) { S.merge(); }
    S.camera = new T.PerspectiveCamera(num(spec.fov, 32), 1.6, 0.05, 2000);
    S.view = { az: 0, el: 0, zoom: 1, tx: 0, ty: 0, tz: 0 };
    S.labelsMake();
    S.controlsMake();
    S.events();
    S.ok = true;
    return true;
  };

  P.fail = function (why) {
    var S = this;
    S.ok = false;
    S.why = why;
    if (S.poster) { S.poster.removeAttribute('hidden'); S.poster.style.display = ''; }
    else if (S.stage && !S.stage.querySelector('.k3-msg')) {
      var m = el('div', 'k3-msg', S.stage);
      m.appendChild(d.createTextNode(S.spec.unavailable || 'The 3D view is not available on this device.'));
    }
    if (S.wrap && S.r === null && S.wrap.parentNode) { S.wrap.parentNode.removeChild(S.wrap); }
  };
  P.warn = function (m) { (this.warnings = this.warnings || []).push(m); if (w.console && w.console.warn) { w.console.warn('KIT3D: ' + m); } };

  /* the scene's box (the spec's "box", else every part) and each part's own */
  P.measure = function () {
    var S = this, bx = new T.Box3(), tmp = new T.Box3(), im = new T.Matrix4();
    each(S.parts, function (p) {
      p.box = new T.Box3();
      p.ibx = [];                                 /* each piece's own box, before the merge: what placement() tests touch with */
      p.items.forEach(function (m) {
        if (m.isLine || m.isLineSegments || m.userData.noFrame) { return; }
        if (m.isInstancedMesh) {                  /* r128 boxes an instanced mesh by its one shape: each copy instead */
          if (!m.geometry.boundingBox) { m.geometry.computeBoundingBox(); }
          for (var i = 0; i < m.count; i++) {
            m.getMatrixAt(i, im);
            tmp.copy(m.geometry.boundingBox).applyMatrix4(im).applyMatrix4(m.matrixWorld);
            p.box.union(tmp);
            p.ibx.push(tmp.clone());
          }
          return;
        }
        tmp.setFromObject(m);
        if (!tmp.isEmpty()) { p.box.union(tmp); p.ibx.push(tmp.clone()); }
      });
      if (!p.box.isEmpty() && !p.noFrame) { bx.union(p.box); }
    });
    each(S.parts, function (p) {            /* a parent's box holds its kids */
      if (p.parent && S.parts[p.parent] && !p.box.isEmpty()) { S.parts[p.parent].box.union(p.box); }
    });
    if (S.spec.box && S.spec.box.length === 6) {
      var b = S.spec.box;
      bx.set(new T.Vector3(b[0], b[1], b[2]), new T.Vector3(b[3], b[4], b[5]));
    }
    if (bx.isEmpty()) { bx.set(new T.Vector3(-1, -1, -1), new T.Vector3(1, 1, 1)); }
    S.box = bx;
  };

  /* the sun stands up and to the front-left of the scene; its shadow box covers the scene */
  P.light = function () {
    var S = this, c = new T.Vector3(), sz = new T.Vector3();
    S.box.getCenter(c); S.box.getSize(sz);
    var R = 0.5 * sz.length() + 0.5, sun = S.sun, dir = v3(S.spec.sun, [0.45, 0.75, 0.5]);
    var dv = new T.Vector3(dir[0], dir[1], dir[2]).normalize();
    sun.position.set(c.x + dv.x * R * 2.2, c.y + dv.y * R * 2.2, c.z + dv.z * R * 2.2);
    sun.target.position.copy(c);
    sun.shadow.camera.left = -R; sun.shadow.camera.right = R; sun.shadow.camera.top = R; sun.shadow.camera.bottom = -R;
    sun.shadow.camera.near = 0.1; sun.shadow.camera.far = R * 4.5;
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.normalBias = 0.03 * Math.max(0.3, Math.min(2, R / 20));
    /* 2.68.0 - the model stands on something: an unseen ground just under its lowest point that shows only the shadow the
       model throws on it (owner: "3D models so it looks better but not lagging"). The shadows are worked out once, so it
       costs nothing while the model turns; it is never framed, never tapped, never merged. "ground": false leaves it out */
    /* never under a scene that has a floor of its own (a deck, a bottom shell: a broad flat part at its foot) - there the
       ground only showed stray shadow beyond the deck's edge (the m15 venting and m03 station examples) */
    var floored = false;
    each(S.parts, function (p) {
      if (floored || !p.box || p.box.isEmpty()) { return; }
      var ps = new T.Vector3();
      p.box.getSize(ps);
      if (ps.x >= 0.6 * sz.x && ps.z >= 0.6 * sz.z && ps.y <= 0.2 * sz.y + 0.01 && p.box.min.y <= S.box.min.y + 0.1 * sz.y + 0.01) {
        floored = true;
      }
    });
    if (S.groundMesh) { S.groundMesh.visible = !floored; }
    if (S.shadows && S.spec.ground !== false && !floored) {
      if (!S.groundMesh) {
        var gm = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShadowMaterial({ opacity: num(S.spec.ground_shadow, 0.24) }));
        gm.rotation.x = -Math.PI / 2;
        gm.receiveShadow = true; gm.castShadow = false;
        gm.userData.keep = true; gm.userData.noFrame = true;
        gm.raycast = function () {};
        S.scene.add(gm);
        S.groundMesh = gm;
      }
      S.groundMesh.scale.set(R * 2.6, R * 2.6, 1);
      S.groundMesh.position.set(c.x, S.box.min.y - Math.max(0.002, sz.y * 0.002), c.z);
    }
    /* "ground": "grid" - the studio floor: a faint metre grid under the model, so its size reads (lite light keeps it) */
    if (S.spec.ground === 'grid' && !floored && !S.gridMesh && T.GridHelper) {
      var n = Math.max(8, Math.min(60, Math.round(R * 2.6))), gh = new T.GridHelper(R * 2.6, n, NAVY, NAVY);
      gh.material.transparent = true; gh.material.opacity = 0.12; gh.material.depthWrite = false;
      gh.userData.keep = true; gh.userData.noFrame = true; gh.raycast = function () {};
      gh.position.set(c.x, S.box.min.y - Math.max(0.001, sz.y * 0.001), c.z);
      S.scene.add(gh);
      S.gridMesh = gh;
    }
  };

  /* static meshes of one part and one material become ONE mesh (the hand-made M05's bake): fewer draw calls on a tablet */
  P.merge = function () {
    var S = this, groups = {};
    S.root.traverse(function (m) {
      if (!m.isMesh || m.isInstancedMesh || m.userData.keep || !m.geometry || !m.geometry.isBufferGeometry) { return; }
      if (m.material.transparent || Array.isArray(m.material) || m.geometry.morphAttributes.position) { return; }
      var key = (m.userData.part || '') + '|' + m.material.uuid + '|' + (m.castShadow ? 1 : 0) + (m.receiveShadow ? 1 : 0) + '|' +
        (m.renderOrder || 0) + '|' + (m.userData.noPick ? 1 : 0);
      (groups[key] = groups[key] || []).push(m);
    });
    var nm = new T.Matrix3();
    each(groups, function (ms) {
      if (ms.length < 2) { return; }
      var n = 0, i, j, gg = [], pos, nor, out, outN, o = 0, g, a, b, m0 = ms[0];
      for (i = 0; i < ms.length; i++) {
        g = ms[i].geometry.index ? ms[i].geometry.toNonIndexed() : ms[i].geometry;
        if (!g.attributes.normal) { g.computeVertexNormals(); }
        gg.push(g); n += g.attributes.position.count;
      }
      out = new Float32Array(n * 3); outN = new Float32Array(n * 3);
      var v = new T.Vector3();
      for (i = 0; i < ms.length; i++) {
        ms[i].updateMatrixWorld(true);
        nm.getNormalMatrix(ms[i].matrixWorld);
        pos = gg[i].attributes.position; nor = gg[i].attributes.normal;
        var flip = ms[i].matrixWorld.determinant() < 0;     /* a mirrored piece: each triangle turned back to face out */
        for (j = 0; j < pos.count; j++) {
          a = flip ? (j % 3 === 1 ? j + 1 : j % 3 === 2 ? j - 1 : j) : j;
          v.set(pos.getX(a), pos.getY(a), pos.getZ(a)).applyMatrix4(ms[i].matrixWorld);
          out[o] = v.x; out[o + 1] = v.y; out[o + 2] = v.z;
          v.set(nor.getX(a), nor.getY(a), nor.getZ(a)).applyMatrix3(nm).normalize();
          outN[o] = v.x; outN[o + 1] = v.y; outN[o + 2] = v.z;
          o += 3;
        }
        if (gg[i] !== ms[i].geometry) { gg[i].dispose(); }
      }
      g = new T.BufferGeometry();
      g.setAttribute('position', new T.BufferAttribute(out, 3));
      g.setAttribute('normal', new T.BufferAttribute(outN, 3));
      S.geos.push(g);
      var mm = new T.Mesh(g, m0.material);
      mm.castShadow = m0.castShadow; mm.receiveShadow = m0.receiveShadow; mm.renderOrder = m0.renderOrder;
      mm.userData.part = m0.userData.part; mm.userData.noPick = m0.userData.noPick; mm.userData.merged = ms.length;
      S.root.add(mm);
      var part = S.parts[m0.userData.part];
      for (i = 0; i < ms.length; i++) {
        if (ms[i].parent) { ms[i].parent.remove(ms[i]); }
        if (part) { a = part.items.indexOf(ms[i]); if (a >= 0) { part.items.splice(a, 1); } }
      }
      if (part) { part.items.push(mm); }
    });
  };

  /* ======================================================================== camera: fit a box to the canvas */
  P.basis = function (az, el0) {
    var dir = new T.Vector3(Math.sin(az) * Math.cos(el0), Math.sin(el0), Math.cos(az) * Math.cos(el0));
    var f = dir.clone().negate(), r = new T.Vector3().crossVectors(f, new T.Vector3(0, 1, 0)).normalize();
    var u = new T.Vector3().crossVectors(r, f).normalize();
    return { dir: dir, r: r, u: u };
  };
  /* the room the scene may use in the canvas: the labels above it, the controls below, the box edge */
  P.reserve = function () {
    var S = this, W = S.W || 640, H = S.H || 400, top = num(S.spec.frame && S.spec.frame.top, 56);
    var bot = 16, ch = S.ctl && S.ctl.offsetHeight ? S.ctl.offsetHeight + 20 : 0, cw = S.ctl && S.ctl.offsetWidth || 0, x0 = 16, x1 = W - 16;
    if (S.spec.controls_at === 'right' && cw) { x1 = W - Math.min(cw + 28, W * 0.3); }   /* a column of buttons takes the right */
    else if (ch && cw > W * 0.55) { bot = ch; }             /* a wide control bar takes the bottom; a small one sits in a corner */
    else if (ch) { bot = Math.max(bot, ch * 0.5); }
    if (S.cap && S.cap.offsetHeight) { top = Math.max(top, S.cap.offsetHeight + 24); }   /* the caption, top left */
    /* in a deck: the slide's caption card lies over one side of a picture that runs to the screen's edge - the model keeps to the
       free side (Gas Basic M04 s01: pills and the model's labels under the white card) */
    var sl = S.stage.closest ? S.stage.closest('.slide') : null, card = sl && sl.querySelector('.cap');
    S.offsetView = false;
    if (card && card.offsetWidth && S.stage.offsetWidth) {
      var sr = S.stage.getBoundingClientRect(), cr = card.getBoundingClientRect(), cl = cr.left - sr.left, cx2 = cr.right - sr.left;
      if (cr.top < sr.bottom && cr.bottom > sr.top && cl < W && cx2 > 0) {
        if (cl > W * 0.3 && cx2 > W - 8) { x1 = Math.min(x1, cl - 16); S.offsetView = true; }          /* the card on the right */
        else if (cx2 < W * 0.7 && cl < 8) { x0 = Math.max(x0, cx2 + 16); S.offsetView = true; }        /* the card on the left */
      }
    }
    top = Math.min(top, H * 0.2); bot = Math.min(bot, ch && cw > W * 0.55 ? H * 0.34 : H * 0.25);   /* a bar of buttons: never over the model */
    return { x0: x0, x1: x1, y0: top, y1: H - bot };
  };
  /* the distance and target that show box b from (az, el) as large as fill allows inside the reserve */
  P.fit = function (b, az, el0, fill) {
    var S = this, bs = S.basis(az, el0), c = new T.Vector3(), corners = [], i;
    b.getCenter(c);
    var mn = b.min, mx = b.max;
    for (i = 0; i < 8; i++) {
      var p = new T.Vector3(i & 1 ? mx.x : mn.x, i & 2 ? mx.y : mn.y, i & 4 ? mx.z : mn.z).sub(c);
      corners.push([p.dot(bs.r), p.dot(bs.u), p.dot(bs.dir)]);
    }
    var W = S.W || 640, H = S.H || 400, rs = S.reserve(), th = Math.tan(S.camera.fov * DEG / 2), asp = W / H;
    var nx0 = rs.x0 / W * 2 - 1, nx1 = rs.x1 / W * 2 - 1, ny0 = 1 - rs.y1 / H * 2, ny1 = 1 - rs.y0 / H * 2;
    var hw = (nx1 - nx0) / 2 * (fill || 0.94), hh = (ny1 - ny0) / 2 * (fill || 0.94), cx = (nx0 + nx1) / 2, cy = (ny0 + ny1) / 2;
    var sx = 0, sy = 0, D = 0, it, q, x, y, minx, maxx, miny, maxy, z, mid0 = null;
    if (S.offsetView) {                                  /* the room is off-centre: the size comes from the model's own width, not from how far the target has moved */
      var lo0 = 1e9, hi0 = -1e9;
      for (i = 0; i < 8; i++) { lo0 = Math.min(lo0, corners[i][0]); hi0 = Math.max(hi0, corners[i][0]); }
      mid0 = (lo0 + hi0) / 2;
    }
    for (it = 0; it < 6; it++) {
      D = 0;                                             /* the closest distance where every corner fits the half-sizes */
      for (i = 0; i < 8; i++) {
        q = corners[i];
        D = Math.max(D, q[2] + Math.abs(q[0] - (mid0 == null ? sx : mid0)) / (hw * th * asp), q[2] + Math.abs(q[1] - sy) / (hh * th));
      }
      minx = miny = 1e9; maxx = maxy = -1e9;
      for (i = 0; i < 8; i++) {
        q = corners[i]; z = Math.max(D - q[2], 1e-3);
        x = (q[0] - sx) / (z * th * asp); y = (q[1] - sy) / (z * th);
        minx = Math.min(minx, x); maxx = Math.max(maxx, x); miny = Math.min(miny, y); maxy = Math.max(maxy, y);
      }
      /* move the target so the picture sits in the middle of the room it has */
      sx += ((minx + maxx) / 2 - cx) * D * th * asp * 0.9;
      sy += ((miny + maxy) / 2 - cy) * D * th * 0.9;
    }
    var t = c.clone().addScaledVector(bs.r, sx).addScaledVector(bs.u, sy);
    return { d: Math.max(D, 0.01), tx: t.x, ty: t.y, tz: t.z };
  };
  /* a step's or the home view: angles in degrees, a box from "frame" (parts) or the whole scene */
  P.viewFor = function (vw) {
    var S = this, v = vw || {}, home = S.spec.view || {};
    var az = num(v.az, num(home.az, 30)) * DEG, el0 = num(v.el, num(home.el, 24)) * DEG;
    var b = S.box;
    if (v.frame && v.frame.length) { b = S.boxOf(v.frame) || S.box; }
    /* the distance and the centre come from the box and the panel alone: an old scene's step "zoom" and "target" (hand-set
       distances that cropped the picture or left it small) are read and left unused, "fill" is kept as a margin hint */
    var f = S.fit(b, az, el0, clamp(num(v.fill, num(home.fill, 0.94)), FILL_MIN, FILL_MAX));
    if (!v.frame || !v.frame.length) { S.fitDist = f.d; }
    var zoom = f.d / (S.fitDist || f.d);
    return { az: az, el: el0, zoom: zoom, tx: f.tx, ty: f.ty, tz: f.tz };
  };
  P.boxOf = function (keys) {
    var S = this, b = new T.Box3();
    keys.forEach(function (k0) {
      var p = S.parts[k0];
      if (p && p.box && !p.box.isEmpty()) { b.union(p.box); }
      else if (S.spec.groups && S.spec.groups[k0]) { var g = S.boxOf(S.spec.groups[k0]); if (g) { b.union(g); } }
    });
    return b.isEmpty() ? null : b;
  };
  P.homeFit = function () {
    var S = this, v = (S.spec.view || {});
    S.home = S.viewFor({ az: v.az, el: v.el });
  };
  P.applyCamera = function () {
    var S = this, v = S.view, bx = S.box, sz = new T.Vector3();
    bx.getSize(sz);
    var m = (S.offsetView ? 1.2 : 0.25) * Math.max(sz.x, sz.y, sz.z);     /* a card over one side: the model stands off-centre */
    v.el = clamp(v.el, num(S.spec.min_el, 2) * DEG, num(S.spec.max_el, 82) * DEG);
    v.zoom = clamp(v.zoom, num(S.spec.min_zoom, 0.06), num(S.spec.max_zoom, 1.5));
    v.tx = clamp(v.tx, bx.min.x - m, bx.max.x + m); v.ty = clamp(v.ty, bx.min.y - m, bx.max.y + m); v.tz = clamp(v.tz, bx.min.z - m, bx.max.z + m);
    var dd = S.fitDist * v.zoom, ce = Math.cos(v.el), cam = S.camera;
    cam.position.set(v.tx + dd * Math.sin(v.az) * ce, v.ty + dd * Math.sin(v.el), v.tz + dd * Math.cos(v.az) * ce);
    cam.near = Math.max(0.02, dd * 0.02); cam.far = dd * 6 + sz.length() * 3;
    cam.updateProjectionMatrix();
    cam.lookAt(v.tx, v.ty, v.tz);
    cam.updateMatrixWorld();
  };
  P.resize = function () {
    var S = this, W = S.wrap.clientWidth || 640, H = S.wrap.clientHeight || 400;
    if (W === S.W && H === S.H) { return false; }
    S.W = W; S.H = H;
    S.size(W, H);
    S.camera.aspect = W / H;
    S.camera.updateProjectionMatrix();
    S.dense = false;                                    /* judged again at the new size (settle) */
    /* 2.69.0 - a slide's column (gas M01 s26 at 1280x720: 640 x 440 with nine names and six buttons - the model hidden under
       them): under 720 x 460 the names and the buttons are the compact ones */
    var small = W < 720 || H < 460;
    if (small !== S.small) { S.small = small; setCls(S.wrap, 'k3-small', small); S.labels.forEach(function (l) { l.pw = 0; }); }
    S.homeFit();
    /* the view follows its box: a step's view is fitted again; a view the presenter turned keeps its turn */
    if (S.tween && !S.free) { S.tween.to = S.target(); }          /* a step on its way ends fitted to the new size */
    else if (!S.free) { S.setView(S.target()); }
    return true;
  };

  /* the drawing buffer, only when its size changes: a new antialiased buffer cost ~1 s with the CPU slowed 4x in software
     GL (perf3d, IGF M01 kit port) - so it is made at the box's size while the slide before is on screen */
  P.size = function (W, H) {
    var S = this;
    if (W === S.bufW && H === S.bufH) { return; }
    S.bufW = W; S.bufH = H;
    /* 2.70.0 - a pixel budget (owner: "better ... but not lagging"): at most ~2.4 million pixels a frame. A slide's box keeps
       twice the screen's pixels; full screen on a sharp tablet (2560 x 1600) is drawn at 1.5x, still smoothed - about half
       the work for the graphics chip, the part of the frame a slow tablet spends longest on. steady() may step it down further */
    var pr = Math.min(w.devicePixelRatio || 1, 2, S.dpr || 2, Math.sqrt(PIXEL_BUDGET / Math.max(1, W * H)));
    pr = Math.max(1, Math.round(pr * 4) / 4);
    if (S.r.getPixelRatio() !== pr) { S.r.setPixelRatio(pr); }
    S.r.setSize(W, H, false);
  };
  /* the size the stage will have when its slide shows: the slide laid out for a moment, unseen, as the one on screen is */
  P.measureHidden = function () {
    var S = this, slide = slideOf(S.stage), out = { w: S.stage.clientWidth, h: S.stage.clientHeight };
    if (out.w && out.h) { return out; }
    if (!slide || !slide.parentNode) { return out; }
    var shown = null, sib = slide.parentNode.children, i;
    for (i = 0; i < sib.length; i++) { if (sib[i] !== slide && sib[i].offsetWidth && /\bslide\b/.test(sib[i].className)) { shown = sib[i]; break; } }
    var old = slide.getAttribute('style');
    slide.style.visibility = 'hidden';
    slide.style.display = shown && w.getComputedStyle ? w.getComputedStyle(shown).display : 'block';
    out = { w: S.stage.clientWidth, h: S.stage.clientHeight };
    if (old == null) { slide.removeAttribute('style'); } else { slide.setAttribute('style', old); }
    return out;
  };

  /* what the camera should show now: the tapped part, else the step's view */
  P.target = function () {
    var S = this, st = S.steps()[S.step] || {};
    if (S.sel) { return S.frameSel(S.sel); }
    return st.view ? S.viewFor(st.view) : S.home;
  };
  P.frameSel = function (key) {
    var S = this, keys = S.keysOf(key), b = S.boxOf(keys), base = S.view, sz = new T.Vector3(), c = new T.Vector3();
    if (!b) { return S.home; }
    S.box.getSize(sz);
    var h = 0.07 * sz.length();                  /* never closer than a part 14 % of the scene across: a bolt is seen with its pipe */
    b = b.clone(); b.getCenter(c);
    b.expandByPoint(c.clone().addScalar(h)); b.expandByPoint(c.clone().addScalar(-h));
    var p = S.parts[key] || {}, az = p.az != null ? p.az * DEG : base.az, el0 = p.el != null ? p.el * DEG : clamp(base.el, 0.15, 0.9);
    var f = S.fit(b, az, el0, num(S.spec.pick_fill, 0.62));
    return { az: az, el: el0, zoom: clamp(f.d / S.fitDist, num(S.spec.min_zoom, 0.06), 1.2), tx: f.tx, ty: f.ty, tz: f.tz };
  };
  P.setView = function (to) { var v = this.view; v.az = to.az; v.el = to.el; v.zoom = to.zoom; v.tx = to.tx; v.ty = to.ty; v.tz = to.tz; };
  P.copyView = function () { var v = this.view; return { az: v.az, el: v.el, zoom: v.zoom, tx: v.tx, ty: v.ty, tz: v.tz }; };

  /* ======================================================================== states, glow, tween */
  P.setState = function (name, v) {
    var st = this.states[name];
    if (!st) { return; }
    st.v = v;
    st.fns.forEach(function (fn) { fn(v); });
  };
  var GLOW = null, GLOW_L = null;
  P.glow = function (p, a) {
    var i, m;
    if (!GLOW) { GLOW = Builder.prototype.col(BLUE); GLOW_L = Builder.prototype.col('#9fdcff'); }
    p.g = a;
    for (i = 0; i < p.mats.length; i++) {
      m = p.mats[i];
      if (m.userData.glow) { m.userData.glow(a); continue; }
      if (m.emissive && m.userData.c0) {
        /* a lit part keeps its own look under a blue sheen: a full glow washed it to a pale copy of itself (Gas Basic review) */
        m.emissive.copy(m.userData.e0 || GLOW).lerp(GLOW, a);
        m.emissiveIntensity = (m.userData.ei0 || 0) * (1 - a) + a * 0.2;
        m.color.copy(m.userData.c0).lerp(GLOW, a * 0.06);
      } else if (m.userData.c0) {
        m.color.copy(m.userData.c0).lerp(GLOW_L, a * 0.25);
        if (m.userData.o0 < 1) { m.opacity = Math.min(1, m.userData.o0 + a * 0.3); }
      }
    }
  };
  /* the parts a key lights: the part and its kids, or a group's parts */
  P.keysOf = function (key) {
    var S = this, out = [], g = S.spec.groups && S.spec.groups[key];
    (g ? g : [key]).forEach(function (k0) {
      if (out.indexOf(k0) < 0) { out.push(k0); }
      var p = S.parts[k0];
      if (p) { p.kids.forEach(function (c) { if (out.indexOf(c) < 0) { out.push(c); } }); }
    });
    return out;
  };
  /* go: to a camera view, state values and the lit parts, together in one tween (750 ms, ease in-out) */
  P.go = function (to, states, lit) {
    var S = this, from = S.copyView(), s0 = {}, s1 = {};
    each(states || {}, function (v, n) { if (S.states[n]) { s0[n] = S.states[n].v; s1[n] = v; } });
    S.lit = {};
    (lit || []).forEach(function (k0) { S.keysOf(k0).forEach(function (x) { S.lit[x] = true; }); });
    each(S.parts, function (p) { p.g0 = p.g; p.g1 = S.lit[p.id] ? 1 : 0; });
    S.pillsLit();
    if (reduce || !S.live) {
      if (to) { S.setView(to); }
      each(s1, function (v, n) { S.setState(n, v); });
      each(S.parts, function (p) { S.glow(p, p.g1); });
      S.tween = null;
    } else {
      S.tween = { t0: now(), dur: 750, from: from, to: to || from, s0: s0, s1: s1 };
    }
    S.schedule();
  };
  P.tweenStep = function () {
    var S = this, tw = S.tween;
    if (!tw) { return false; }
    var u = clamp((now() - tw.t0) / tw.dur, 0, 1), e = ease(u), f = tw.from, t = tw.to, v = S.view, da = t.az - f.az;
    if (da > Math.PI) { da -= 2 * Math.PI; } else if (da < -Math.PI) { da += 2 * Math.PI; }
    v.az = f.az + da * e; v.el = f.el + (t.el - f.el) * e; v.zoom = f.zoom + (t.zoom - f.zoom) * e;
    v.tx = f.tx + (t.tx - f.tx) * e; v.ty = f.ty + (t.ty - f.ty) * e; v.tz = f.tz + (t.tz - f.tz) * e;
    each(tw.s1, function (b, n) { S.setState(n, tw.s0[n] + (b - tw.s0[n]) * e); });
    each(S.parts, function (p) { if (p.g !== p.g1 || p.g0 !== p.g1) { S.glow(p, p.g0 + (p.g1 - p.g0) * e); } });
    if (u >= 1) { S.tween = null; return false; }
    return true;
  };
  P.endTween = function () {
    var S = this, tw = S.tween;
    if (!tw) { return; }
    each(tw.s1, function (b, n) { S.setState(n, b); });
    each(S.parts, function (p) { p.g0 = p.g1; S.glow(p, p.g1); });
    S.tween = null;
  };

  /* ======================================================================== steps, selection, controls */
  P.steps = function () { return this.spec.steps && this.spec.steps.length ? this.spec.steps : [{}]; };
  /* the states a step means: the spec's starting states, then every step's up to this one */
  P.stepStates = function (n) {
    var S = this, out = {}, i, st = S.steps();
    each(S.states, function (s, name) { out[name] = s.v0; });
    each(S.spec.states || {}, function (v, name) { out[name] = v; });
    for (i = 0; i <= n && i < st.length; i++) { each(st[i].state || {}, function (v, name) { out[name] = v; }); }
    each(S.toggled || {}, function (v, name) { out[name] = v; });
    return out;
  };
  P.goStep = function (n, instant) {
    var S = this, st = S.steps(), s;
    n = clamp(n, 0, st.length - 1);
    S.step = n; s = st[n];
    S.sel = null; S.free = false; S.toggled = {};
    var to = s.view ? S.viewFor(s.view) : S.home;
    if (instant) { var lv = S.live; S.live = false; S.go(to, S.stepStates(n), s.select ? [].concat(s.select) : []); S.live = lv; }
    else { S.go(to, S.stepStates(n), s.select ? [].concat(s.select) : []); }
    S.ctlSync();                                       /* a step that cuts the pipe open shows its button pressed */
    S.animsFor(n);
    if (S.onStep) { S.onStep(n); }
    S.syncDeck();
  };
  /* a tap on a part or on its label: it glows, its pill lights, the camera frames it; the same again lets it go */
  P.select = function (key) {
    var S = this;
    if (key && !(S.parts[key] || (S.spec.groups && S.spec.groups[key]))) { return; }
    if (!key || key === S.sel) {
      S.sel = null;
      var st = S.steps()[S.step] || {};
      S.go(S.opt.keepView ? null : st.view ? S.viewFor(st.view) : S.home, null, st.select ? [].concat(st.select) : []);
    } else {
      S.sel = key;
      S.go(S.opt.keepView ? null : S.frameSel(key), null, [key]);
    }
    S.free = false;
    S.ctlSync();
    S.pillsLit();
    S.syncDeck();
    /* 2.74.0 - a tablet task (gb_interact.js) is told what was tapped; keepView: the camera stays where the trainee put it */
    if (S.opt.onSelect) { try { S.opt.onSelect(S.sel); } catch (e9) { /* the task's own */ } }
  };
  P.current = function () { return this.sel; };
  P.syncDeck = function () { if (w.GB3D && w.GB3D.sync && this.wired) { try { w.GB3D.sync(this.stage); } catch (e4) { /* deck */ } } };

  /* the controls: toggles that set states (with a view), buttons that select a group, or go to a step */
  P.controlsMake = function () {
    var S = this, list = S.spec.controls || [];
    S.btns = [];
    list.forEach(function (c) {
      var b = el('button', 'k3-btn', S.ctl);
      b.type = 'button';
      b.setAttribute('aria-pressed', 'false');
      b.appendChild(d.createTextNode(c.text || ''));
      b.__c = c;
      S.btns.push(b);
      S.listen(b, 'click', function (e) {
        e.preventDefault(); e.stopPropagation();
        S.control(c);
        if (e.detail && b.blur) { b.blur(); }      /* a mouse or a finger: the deck keeps its keys */
      });
    });
    if (S.spec.reset) {
      var r = el('button', 'k3-btn', S.ctl);
      r.type = 'button';
      r.appendChild(d.createTextNode(S.spec.reset === true ? 'Reset view' : S.spec.reset));
      S.listen(r, 'click', function (e) { e.preventDefault(); e.stopPropagation(); S.goStep(S.step); if (e.detail) { r.blur(); } });
    }
    /* "Labels": the instructor hides the names to ask the class what each part is, and shows them again (the hand-made
       M03, M07, M09, M15 had it; the review of the kit ports missed it, 2026-10-23). "labels_button": false leaves it out */
    if (S.spec.labels_button !== false && (S.spec.labels || []).length + S.autoLabels.length > 0) {
      var lb = el('button', 'k3-btn', S.ctl);
      lb.type = 'button';
      lb.setAttribute('aria-pressed', 'true');
      lb.appendChild(d.createTextNode(typeof S.spec.labels_button === 'string' ? S.spec.labels_button : 'Labels'));
      S.labelsBtn = lb;
      S.listen(lb, 'click', function (e) {
        e.preventDefault(); e.stopPropagation();
        S.labelsOff = !S.labelsOff;
        lb.setAttribute('aria-pressed', S.labelsOff ? 'false' : 'true');
        S.schedule();
        if (e.detail) { lb.blur(); }
      });
    }
    if (!S.ctl.children.length) { S.ctl.style.display = 'none'; }
  };
  P.control = function (c) {
    var S = this, on;
    if (c.select) { S.select(c.select); return; }
    if (c.step != null) { S.goStep(c.step); return; }
    if (c.state) {
      S.toggled = S.toggled || {};
      on = !S.ctlOn(c);
      var states = {};
      /* off: the step's own value - or the control's "off" ({"z0.on": 0}) when the step itself set it on */
      each(c.state, function (v, n) { states[n] = on ? v : (c.off && c.off[n] != null ? c.off[n] : S.stepStatesNoToggle(n)); S.toggled[n] = states[n]; });
      var to = null;
      if (on) { S.saved = S.copyView(); to = c.view ? S.viewFor(c.view) : null; }
      else { to = S.saved || null; S.saved = null; }
      if (S.sel && !S.keyShown(S.sel, states)) { S.sel = null; }
      S.go(to, states, S.sel ? [S.sel] : (S.steps()[S.step].select ? [].concat(S.steps()[S.step].select) : []));
      S.ctlSync(states);
      S.syncDeck();
    }
  };
  P.stepStatesNoToggle = function (n) {
    var S = this, t = S.toggled; S.toggled = {};
    var v = S.stepStates(S.step)[n];
    S.toggled = t;
    return v;
  };
  P.ctlOn = function (c, pending) {
    var S = this, on = !!c.state;
    if (c.select) { return S.sel === c.select; }
    if (c.step != null) { return S.step === c.step; }
    each(c.state || {}, function (v, n) {
      var cur = pending && pending[n] != null ? pending[n] : (S.tween && S.tween.s1[n] != null ? S.tween.s1[n] : (S.states[n] ? S.states[n].v : 0));
      if (Math.abs(cur - v) > 1e-3) { on = false; }
    });
    return on;
  };
  P.ctlSync = function (pending) {
    var S = this;
    (S.btns || []).forEach(function (b) {
      var c = b.__c, on = S.ctlOn(c, pending);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      if (c.text_on) { b.firstChild.nodeValue = on ? c.text_on : c.text; }
    });
  };
  /* is a part's label shown in these states (a cut-open part has no label while closed) */
  P.keyShown = function (key, pending) {
    var S = this, i, l;
    for (i = 0; i < S.labels.length; i++) {
      l = S.labels[i];
      if (l.key === key && S.labelWhen(l, pending)) { return true; }
    }
    return !S.labels.some(function (x) { return x.key === key; });
  };
  P.labelWhen = function (l, pending) {
    var S = this;
    if (!l.when) { return true; }
    if (!pending) { return test(S, l.when); }
    var saved = {};
    each(pending, function (v, n) { if (S.states[n]) { saved[n] = S.states[n].v; S.states[n].v = v; } });
    var r = test(S, l.when);
    each(saved, function (v, n) { S.states[n].v = v; });
    return r;
  };

  /* ======================================================================== labels on the parts */
  P.labelsMake = function () {
    var S = this, defs = (S.spec.labels || []).concat(S.autoLabels), nSpec = (S.spec.labels || []).length;
    S.labels = [];
    defs.forEach(function (ld, li) {
      var key = ld.part || '', p = S.parts[key], at = ld.at;
      if (!at && p) {
        at = p.anchors[ld.anchor || 'label'];
        if (!at && p.box && !p.box.isEmpty()) {
          var c = new T.Vector3(); p.box.getCenter(c);
          at = [c.x, p.box.max.y, c.z];
        }
      }
      if (!at) { S.warn('label "' + ld.text + '": no part "' + key + '" and no "at"'); return; }
      var up = num(ld.up, 48), L = { key: key, text: ld.text, when: ld.when, steps: ld.steps, tag: !!ld.tag, small: !!ld.small,
        v: new T.Vector3(at[0], at[1], at[2]), base: Math.abs(up), isUp: up > 0, gap: Math.abs(up), dx: 0, ox: num(ld.ox, 0),
        side: ld.side === 1 || ld.side === -1 ? ld.side : 0, dx0: num(ld.dx, 0), ups: ld.up_steps || null,
        isUp0: up > 0, base0: Math.abs(up),
        oy: num(ld.oy, 0), pw: 0, ph: 0, tapOnly: !!ld.tap_only, auto: li >= nSpec };
      L.el = el('div', 'k3-lab k3-off', S.labelLayer);        /* not drawn until the first frame places it */
      if (!L.tag) { L.stem = el('div', 'k3-stem', L.el); L.dot = el('div', 'k3-dot', L.el); }
      L.pill = el('div', 'k3-pill' + (L.tag ? ' k3-tag' : '') + (L.tag && String(ld.text).length > 24 ? ' k3-wrap' : '') +
        (L.small ? ' k3-sm' : '') + (ld.tone ? ' k3-' + ld.tone : ''), L.el);     /* a long value tag wraps (IGF M15) */
      if (ld.n != null) { el('span', 'k3-n', L.pill).textContent = String(ld.n); }   /* a numbered stop on the path */
      L.pill.appendChild(d.createTextNode(ld.text));
      if (key && ((p && p.pick) || (S.spec.groups && S.spec.groups[key]))) {
        L.pill.setAttribute('data-3d-part', key);
        L.pick = true;
      }
      S.labels.push(L);
    });
  };
  P.pillsLit = function () {
    var S = this;
    S.labels.forEach(function (l) {
      var on = !!l.key && !!S.lit[l.key] && (!S.sel || S.keysOf(S.sel).indexOf(l.key) >= 0);
      setCls(l.pill, 'k3-hl', on);
      if (l.pick && !S.wired) { l.pill.setAttribute('aria-pressed', S.sel === l.key ? 'true' : 'false'); }
    });
  };
  P.labelShown = function (l) {
    var S = this, st = S.steps()[S.step] || {};
    if (S.labelsOff && !(S.sel && S.keysOf(S.sel).indexOf(l.key) >= 0)) { return false; }   /* hidden: a tapped part still says its name */
    if (!S.labelWhen(l)) { return false; }
    if (l.steps && l.steps.indexOf(S.step) < 0) { return false; }
    if (st.labels && st.labels.indexOf(l.key) < 0 && !(S.sel && S.keysOf(S.sel).indexOf(l.key) >= 0)) { return false; }
    if (l.tapOnly && !S.lit[l.key]) { return false; }      /* lit by a tap, a label, a control or the step's own select */
    return true;
  };
  /* A label's point behind the model: the ray from the camera to the point meets a solid thing of another part first.
     Its pill dims (CSS .k3-occ) instead of floating over the part in front. The label's own part, its kids and its
     group let the ray through, so does anything see-through or cut away (the same rule a tap uses). Judged again only
     when the camera or a state moved; while the model moves, every fourth frame. */
  P.occluded = function (l) {
    var S = this, v = S.view, sig = [v.az, v.el, v.zoom, v.tx, v.ty, v.tz, S.step, S.W, S.H, l.v.x, l.v.y, l.v.z].join(',');
    if (S.sel && S.keysOf(S.sel).indexOf(l.key) >= 0) { return false; }          /* a tapped part is named whatever lies before it */
    if (l.occSig === sig && !S.tween) { return !!l.occ; }
    if (S.tween && !S.exact && S.frames % 4 !== 0 && l.occSig) { return !!l.occ; }
    l.occSig = sig;
    var ray = S.ray || (S.ray = new T.Raycaster()), cam = S.camera.position, dir = new T.Vector3(), own = S.keysOf(l.key), hits, i, h, k0, p, dist;
    S.camera.updateMatrixWorld();
    dir.copy(l.v).sub(cam);
    dist = dir.length();
    if (!(dist > 0)) { return false; }
    for (p = S.parts[l.key]; p && p.parent; p = S.parts[p.parent]) { own.push(p.parent); }      /* the part it sits in is no cover */
    dir.normalize();
    ray.set(cam, dir);
    ray.near = 0; ray.far = dist;
    hits = ray.intersectObjects(S.root.children, true);
    ray.far = Infinity;
    for (i = 0; i < hits.length; i++) {
      h = hits[i];
      if (!h.object.isMesh || !S.live0(h.object, h.point) || h.object.material.transparent) { continue; }
      if (h.distance > dist - Math.max(dist * 0.02, 1e-3)) { break; }           /* on the point's own surface */
      k0 = h.object.userData.part;
      if (k0) {
        k0 = S.up(k0);
        for (p = S.parts[k0]; p; p = p.parent && S.parts[p.parent]) { if (own.indexOf(p.id) >= 0) { k0 = null; break; } }
        if (!k0) { continue; }
      }
      return true;
    }
    return false;
  };
  var tmpV = null;
  P.updateLabels = function () {
    var S = this, W = S.W, H = S.H;
    if (!tmpV) { tmpV = new T.Vector3(); }
    S.labels.forEach(function (l) {
      var s = S.labelShown(l);
      if (s) {
        tmpV.copy(l.v).project(S.camera);
        l.sx = (tmpV.x * 0.5 + 0.5) * W; l.sy = (-tmpV.y * 0.5 + 0.5) * H;
        /* behind the camera, or off the picture: a point past the edge has no place for its pill inside the picture, and
           the pill was cut (a step that frames one tank left its neighbour's point just above the top) */
        if (tmpV.z > 1 || l.sx < 0 || l.sx > W || l.sy < 0 || l.sy > H) { s = false; }
      }
      l.shown = s;
      l.occ = s ? S.occluded(l) : false;
      setCls(l.el, 'k3-occ', l.occ);
      setCls(l.el, 'k3-off', !s);
      if (s) { l.el.style.transform = l.el.style.webkitTransform = 'translate(' + l.sx.toFixed(1) + 'px,' + l.sy.toFixed(1) + 'px)'; }
    });
    if (S.cap) {
      var cap = '';
      S.spec.captions.some(function (c) { if (c.text && test(S, c.when)) { cap = c.text; return true; } return false; });
      if (S.cap.textContent !== cap) { S.cap.textContent = cap; }
      S.cap.style.display = cap ? '' : 'none';
    }
    S.settle();
    if (W && H) { S.labelLayer.style.visibility = 'visible'; }
  };
  /* Every label that touches another pill, stem or dot, a control, the Full screen button, the top-right corner
     or the box edge tries other stem lengths, the other side of its point and a sideways shift, and takes the place
     where the least touches and the stem changes least (the hand-made settleLabels, IGF slide review 2026-10-22). */
  P.settle = function () {
    var S = this, W = S.W, H = S.H, res = [], shown = [], lr = S.labelLayer.getBoundingClientRect(), i, k0, a, pass;
    function rectOf(e2, pad) {
      var r = e2.getBoundingClientRect();
      return { x1: r.left - lr.left - pad, y1: r.top - lr.top - pad, x2: r.right - lr.left + pad, y2: r.bottom - lr.top + pad };
    }
    if (S.ctl.offsetWidth) { res.push(rectOf(S.ctl, 8)); }
    if (S.cap && S.cap.offsetWidth) { res.push(rectOf(S.cap, 6)); }
    /* in a deck: the slide's own caption card and Back / Next lie over a picture that runs to the screen's edge (a pill or a
       button under them is white on white, or Navy on Navy: Gas Basic M04 s01, s37) */
    var sl = S.stage.closest ? S.stage.closest('.slide') : null;
    [sl && sl.querySelector('.cap'), sl && document.getElementById('chrome')].forEach(function (e3) {
      if (e3 && e3.offsetWidth) { res.push(rectOf(e3, 6)); }
    });
    var box = S.stage.closest ? S.stage.closest('.gb-fs3d') || S.stage.parentNode : S.stage.parentNode;
    var fb = box && box.querySelector ? box.querySelector('.gb-fs3d-btn') : null;
    if (fb && fb.offsetWidth) { res.push(rectOf(fb, 6)); } else { res.push({ x1: W - 60, y1: 0, x2: W, y2: 60 }); }
    S.labels.forEach(function (l) {
      if (!l.shown) { return; }
      var j, r0;
      for (j = 0; j < res.length; j++) {                /* its point is under a button: it names nothing the class sees */
        r0 = res[j];
        if (l.sx > r0.x1 && l.sx < r0.x2 && l.sy > r0.y1 && l.sy < r0.y2) { l.shown = false; setCls(l.el, 'k3-off', true); return; }
      }
      if (!l.pw) { l.pw = l.pill.offsetWidth; l.ph = l.pill.offsetHeight; }
      var u0 = l.ups && l.ups[S.step] != null ? l.ups[S.step] : null;     /* "up_steps": {"1": -40} - this step's stem */
      l.isUp = u0 != null ? u0 > 0 : l.isUp0; l.base = u0 != null ? Math.abs(u0) : l.base0;
      l.up = l.isUp; l.gap = l.base; l.dx = 0;
      shown.push(l);
    });
    /* 2.75.2 - nothing on the picture moved since the last settle (a gas flow or a pulse redraws the frame, the view stands):
       the pills keep their places, no search. While the view moves, one order is tried; every order once it is at rest (one
       more frame is asked for). Was every order on every frame of a turn the presenter did not drag: m01 23 ms a frame */
    var key = W + 'x' + H + '|' + S.step + '|' + (S.small ? 's' : '') + '|' + (S.cap ? S.cap.textContent : '') + '|' +
      shown.map(function (l) { return l.text + ':' + Math.round(l.sx) + ',' + Math.round(l.sy); }).join(';');
    var still = key === S.setKey;
    if (still && S.setFull) {
      shown.forEach(function (l) { if (l.f) { l.up = l.f[0]; l.gap = l.f[1]; l.dx = l.f[2]; l.oy = l.f[3]; } });
      return;
    }
    function pillR(l) {
      if (l.tag) { var tx = l.sx + l.ox + l.dx - l.pw / 2, ty = l.sy + l.oy - l.ph / 2; return { x1: tx, y1: ty, x2: tx + l.pw, y2: ty + l.ph }; }
      var x1 = l.sx - l.pw / 2 + l.dx, y1 = l.up ? l.sy - l.gap - l.ph : l.sy + l.gap;
      return { x1: x1, y1: y1, x2: x1 + l.pw, y2: y1 + l.ph };
    }
    function stemR(l) { return l.tag ? null : { x1: l.sx - 2, y1: Math.min(l.sy, l.up ? l.sy - l.gap : l.sy + l.gap), x2: l.sx + 2, y2: Math.max(l.sy, l.up ? l.sy - l.gap : l.sy + l.gap) }; }
    function dotR(l) { return l.tag ? null : { x1: l.sx - 8, y1: l.sy - 8, x2: l.sx + 8, y2: l.sy + 8 }; }
    function hit(p, q, pad) { return !!p && !!q && p.x1 < q.x2 + pad && q.x1 < p.x2 + pad && p.y1 < q.y2 + pad && q.y1 < p.y2 + pad; }
    /* the parts on the picture (their screen boxes, a large space or hull left out): a pill is placed off them where it
       can be - not stacked on the tank it is about (IGF M02 review, 2026-10-23) */
    var obst = [], pv = new T.Vector3();
    each(S.parts, function (p) {
      if (!p.pick || !p.box || p.box.isEmpty()) { return; }
      var b = p.box, q, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (q = 0; q < 8; q++) {
        pv.set(q & 1 ? b.max.x : b.min.x, q & 2 ? b.max.y : b.min.y, q & 4 ? b.max.z : b.min.z).project(S.camera);
        x0 = Math.min(x0, (pv.x * 0.5 + 0.5) * W); x1 = Math.max(x1, (pv.x * 0.5 + 0.5) * W);
        y0 = Math.min(y0, (-pv.y * 0.5 + 0.5) * H); y1 = Math.max(y1, (-pv.y * 0.5 + 0.5) * H);
      }
      if ((x1 - x0) * (y1 - y0) < 0.2 * W * H) { obst.push({ x1: x0, y1: y0, x2: x1, y2: y1 }); }
    });
    function cover(l) {                                 /* how many parts' pictures the pill sits a third or more on */
      var p = pillR(l), n = 0, j, o, ix, iy, area = l.pw * l.ph || 1;
      for (j = 0; j < obst.length; j++) {
        o = obst[j];
        ix = Math.min(p.x2, o.x2) - Math.max(p.x1, o.x1); iy = Math.min(p.y2, o.y2) - Math.max(p.y1, o.y1);
        if (ix > 0 && iy > 0 && ix * iy > area / 3) { n++; }
      }
      return n;
    }
    function confl(l) {
      var n = 0, p = pillR(l), s = stemR(l), j, b, bp;
      for (j = 0; j < res.length; j++) { if (hit(p, res[j], 4) || hit(s, res[j], 0)) { n++; } }
      /* a pill past the box's edge is cut, its name unread: worse than touching another pill (fit gate, 1024 x 768) */
      if (p.y1 < 4 || p.y2 > H - 4 || p.x1 < 4 || p.x2 > W - 4) { n += 3; }
      for (j = 0; j < shown.length; j++) {
        b = shown[j];
        if (b === l) { continue; }
        bp = pillR(b);
        if (hit(p, bp, 6)) { n++; }
        if (hit(s, bp, 2)) { n++; }
        if (hit(stemR(b), p, 2)) { n++; }
        if (hit(dotR(l), bp, 0)) { n++; }
        if (hit(dotR(b), p, 0)) { n++; }
      }
      return n;
    }
    /* the pill's sideways place: the one wanted, moved back inside the box; a pill on a stem never so far that the
       stem misses it (it meets the pill at least 12 px in from its corner) */
    function place(l, want) {
      l.dx = want;
      var r = pillR(l), t = want;
      if (r.x1 < 4) { t += 4 - r.x1; } else if (r.x2 > W - 4) { t += W - 4 - r.x2; }
      return l.tag ? t : clamp(t, -(l.pw / 2 - 12), l.pw / 2 - 12);
    }
    /* "side": 1 hangs the pill to the right of its stem, -1 to the left (IGF M03's labels), or "dx" in px */
    function pref(l) { return l.tag ? 0 : (l.side ? l.side * (l.pw / 2 - 12) : l.dx0); }
    /* a crowded box (the pills would cover more than 22 % of it - IGF M02: 11 labels in 690 x 418 covered 30 %) takes the
       compact pills a small box has, so every name can find a free place (independent review of the M02 port,
       2026-10-23). Compact words are smaller for the back of the class: better a second step than a crowded view */
    var sig = shown.map(function (l) { return l.text; }).join('|');
    if (S.dense && sig !== S.denseSig) {               /* other labels now (a step, a state): judged again at full size */
      S.dense = S.small = false;
      setCls(S.wrap, 'k3-small', false);
      S.labels.forEach(function (l) { l.pw = 0; });
      shown.forEach(function (l) { l.pw = l.pill.offsetWidth; l.ph = l.pill.offsetHeight; });
    }
    S.denseSig = sig;
    if (!S.small && W && H) {
      var area = 0;
      shown.forEach(function (l) { area += l.pw * l.ph; });
      if (area > 0.22 * W * H) {
        S.dense = S.small = true;
        setCls(S.wrap, 'k3-small', true);
        S.labels.forEach(function (l) { l.pw = 0; });
        shown.forEach(function (l) { l.pw = l.pill.offsetWidth; l.ph = l.pill.offsetHeight; });
      }
    }
    /* the greedy pass depends on the order the labels are moved in: when a touch is left, the other orders are tried and
       the arrangement with the fewest touches is kept (IGF M02 review, 2026-10-23: a fix in one place moved the clash) */
    function reset() {
      shown.forEach(function (l) { l.up = l.isUp; l.gap = l.base; if (l.tag && l.oy0 != null) { l.oy = l.oy0; } l.dx = place(l, pref(l)); });
    }
    function total() { var n = 0; shown.forEach(function (l) { n += confl(l); }); return n; }
    function snap() { return shown.map(function (l) { return [l.up, l.gap, l.dx, l.oy]; }); }
    var orders = [shown, shown.slice().reverse(), shown.slice().sort(function (p, q) { return p.sx - q.sx; }),
                  shown.slice().sort(function (p, q) { return p.sy - q.sy; })], oi, bestN = 1e9, bestS = null, nNow;
    var calm = still && !S.tween && !hasCls(S.wrap, 'k3-drag');   /* while the view moves, one order: a turn stays smooth */
    for (oi = 0; oi < (calm ? orders.length : 1); oi++) {
      reset();
      solve(orders[oi]);
      nNow = total();
      if (nNow < bestN) { bestN = nNow; bestS = snap(); }
      if (!nNow) { break; }
    }
    if (bestS && nNow !== bestN) {
      shown.forEach(function (l, i) { l.up = bestS[i][0]; l.gap = bestS[i][1]; l.dx = bestS[i][2]; l.oy = bestS[i][3]; });
    }
    function solve(order) {
    for (pass = 0; pass < 6; pass++) {                  /* until nothing moves: a label moved can free or block another */
      var changed = false;
      for (k0 = 0; k0 < order.length; k0++) {
        a = order[k0];
        if (confl(a) === 0 && (a.tag || cover(a) === 0)) { continue; }
        var best = null, dir, g, up, c, cands, ci;
        if (a.tag) {
          cands = [];                                   /* round its point, nearest first: up to 120 px across, 72 down / up */
          [0, 40, -40, 80, -80, 120, -120].forEach(function (cx) { [0, 26, -26, 48, -48, 72, -72].forEach(function (cy) { cands.push([cx, cy]); }); });
          for (ci = 0; ci < cands.length; ci++) {
            a.oy = a.oy0 != null ? a.oy0 : a.oy; a.oy0 = a.oy;
            a.oy = a.oy0 + cands[ci][1];
            a.dx = place(a, cands[ci][0]);
            c = confl(a) * 1000 + Math.abs(cands[ci][0]) + Math.abs(cands[ci][1]);
            if (!best || c < best.c) { best = { c: c, dx: a.dx, oy: a.oy }; }
          }
          a.dx = best.dx; a.oy = best.oy;
        } else {
          /* other stem lengths, the other side of the point, and the pill slid sideways along its stem's end -
             the wanted side first (the hand-made settleLabels tried the same) */
          var lim = a.pw / 2 - 12, p0 = pref(a), dxs = [p0, 0, -lim, lim, -lim / 2, lim / 2], di, gs = [], gi;
          /* 2.75.2 - stem lengths nearest the wanted one first: once no length left can cost less than the best place found
             (a length's own cost only grows with its distance), the rest are not tried - the same place, a fraction of the work */
          for (g = 14; g <= a.base + 260; g += 6) { gs.push(g); }
          gs.sort(function (p, q) { return Math.abs(p - a.base) - Math.abs(q - a.base) || p - q; });
          for (dir = 0; dir < 2; dir++) {
            if (best && dir * 160 >= best.c) { break; }
            up = dir === 0 ? a.isUp : !a.isUp;
            for (gi = 0; gi < gs.length; gi++) {
              g = gs[gi];
              if (best && Math.abs(g - a.base) + dir * 160 >= best.c) { break; }
              for (di = 0; di < dxs.length; di++) {
                a.up = up; a.gap = g;
                a.dx = place(a, dxs[di]);
                c = confl(a) * 1000 + cover(a) * 150 + Math.abs(g - a.base) + dir * 160 + Math.abs(a.dx - p0) * 0.4;
                if (!best || c < best.c) { best = { c: c, up: up, gap: g, dx: a.dx }; }
              }
            }
          }
          a.up = best.up; a.gap = best.gap; a.dx = best.dx;
        }
        changed = true;
      }
      if (!changed) { break; }
    }
    }
    shown.forEach(function (l) {
      if (l.tag) {
        l.pill.style.marginLeft = (l.ox + l.dx).toFixed(0) + 'px';
        l.pill.style.marginTop = l.oy.toFixed(0) + 'px';
        return;
      }
      var cls = l.up ? 'k3-up' : 'k3-down';
      if (l.cls !== cls) { setCls(l.pill, 'k3-up', l.up); setCls(l.pill, 'k3-down', !l.up); l.cls = cls; }
      l.stem.style.height = l.gap + 'px';
      l.stem.style.top = (l.up ? -l.gap : 0) + 'px';
      l.pill.style.top = (l.up ? -l.gap : l.gap) + 'px';
      l.pill.style.marginLeft = l.dx.toFixed(0) + 'px';
    });
    shown.forEach(function (l) { l.f = [l.up, l.gap, l.dx, l.oy]; });
    S.setKey = key; S.setFull = calm;
    if (!calm) { S.schedule(); }
  };

  /* ======================================================================== drawing on demand */
  P.schedule = function () {
    var S = this;
    if (S.raf || S.dead || !S.live) { return; }
    S.raf = w.requestAnimationFrame(function () { S.raf = 0; S.frame(); });
  };
  P.animsFor = function (n) {
    var S = this;
    S.anims.forEach(function (a) {
      var on = test(S, a.name + '.on') || test(S, a.name + '.play');
      if (on && !a.on) { a.t0 = now(); }
      a.on = on;
    });
  };
  P.frame = function () {
    var S = this;
    if (S.dead || !S.ok) { return; }
    var moving = S.tweenStep(), tnow = now(), first = S.frames === 0 || (w.__scene3d && w.__scene3d.__k3 === S && !w.__scene3d.firstFrameT);
    if (first) { S.mark('frame'); }
    S.anims.forEach(function (a) {
      var on = test(S, a.name + '.on');
      if (on && !a.on) { a.t0 = tnow; }
      a.on = on;
      if (a.fn((tnow - a.t0) / 1000, on)) { moving = true; }
    });
    S.resize();
    S.applyCamera();
    S.updateLabels();
    if (first) { S.mark('labels'); }
    if (!S.shadowsDone) { S.r.shadowMap.needsUpdate = true; S.shadowsDone = true; }
    S.r.render(S.scene, S.camera);
    if (first) { S.mark('rendered'); }
    S.frames++;
    var sc = w.__scene3d;
    if (sc && sc.__k3 === S) {
      sc.frames++;
      if (!sc.firstFrameT) { sc.firstFrameT = now(); S.ready(); }
    } else if (S.frames === 1) { S.ready(); }
    S.steady(moving || S.spin, tnow);
    if (moving || S.spin) { S.schedule(); }
  };
  /* 2.68.0 - steady on a slow tablet: while the model moves, its frames are timed; when 20 in a row take over 30 ms on average
     (under 33 a second - the turn judders; 2.75.2, was 45) it is drawn one step less sharp from then on: twice the screen's
     pixels, then 1.5, then lite light (P.goLite), then 1. Each step makes the drawing buffer once - the cost of a new buffer (perf3d: up to a second on a slowed CPU)
     is why it never goes back and forth; a fast screen never loses sharpness. window.__scene3d.dpr says where it is */
  P.steady = function (moving, tnow) {
    var S = this;
    if (!moving) { S.lastT = 0; S.dts = []; return; }
    if (S.lastT) {
      S.dts = S.dts || [];
      S.dts.push(tnow - S.lastT);
      if (S.dts.length > 20) { S.dts.shift(); }
    }
    S.lastT = tnow;
    if (!S.dts || S.dts.length < 20) { return; }
    var sum = 0;
    S.dts.forEach(function (d) { sum += d; });
    if (sum / 20 <= 30) { return; }
    var pr = S.r.getPixelRatio(), next = pr > 1.5 ? 1.5 : pr > 1 ? 1 : 0;
    S.dts = [];
    if (pr <= 1.5 && !S.lite && S.lightMode === 'auto') { S.goLite(); return; }    /* before the last sharpness step */
    if (!next) { return; }
    S.r.setPixelRatio(next);
    S.dpr = next;
    if (w.__scene3d && w.__scene3d.__k3 === S) { w.__scene3d.dpr = next; }
  };
  /* lite from now on: this scene drops its shadows and its studio light at once (its materials stay; their metal is turned
     down so it does not go black without the studio light - one shader rebuild), and the device is remembered as slow, so
     every scene after builds lite from the start. "light": "full" never comes here; window.__scene3d.light says where it is */
  P.goLite = function () {
    var S = this;
    S.lite = true; S.shadows = false;
    slowDevice(true);
    S.r.shadowMap.enabled = false;
    S.sun.castShadow = false;
    if (S.groundMesh) { S.groundMesh.visible = false; }
    if (S.scene.environment) { S.scene.environment = null; S.hemi.intensity = 0.95; S.sun.intensity = 1.0; }
    S.mats.forEach(function (m) {
      if (m.isMeshStandardMaterial) { m.metalness = Math.min(m.metalness, 0.2); }
      if (m.lights) { m.needsUpdate = true; }
    });
    if (w.__scene3d && w.__scene3d.__k3 === S) { w.__scene3d.light = 'lite'; }
  };
  P.ready = function () {
    var S = this;
    if (S.poster) { S.poster.setAttribute('hidden', ''); }
    setCls(S.stage, 'k3-ready', true);
  };

  /* ======================================================================== the presenter's hands: turn, zoom, tap */
  P.events = function () {
    var S = this, wrap = S.wrap, pts = {}, gs = { mode: '', lx: 0, ly: 0, dist: 0, mx: 0, my: 0, sx: 0, sy: 0, t0: 0, moved: 0, multi: false };
    function count() { var n = 0; each(pts, function () { n++; }); return n; }
    function list() { var a = []; each(pts, function (p) { a.push(p); }); return a; }
    function orbit(dx, dy) { S.view.az -= dx * 0.0062; S.view.el += dy * 0.0055; S.free = true; S.schedule(); }
    function pan(dx, dy) {
      var dd = S.fitDist * S.view.zoom, k0 = dd * Math.tan(S.camera.fov * DEG / 2) * 2 / (S.H || 400);
      var bs = S.basis(S.view.az, S.view.el);
      S.view.tx -= (dx * bs.r.x - dy * bs.u.x) * k0; S.view.ty -= (dx * bs.r.y - dy * bs.u.y) * k0; S.view.tz -= (dx * bs.r.z - dy * bs.u.z) * k0;
      S.free = true; S.schedule();
    }
    function start() {
      var n = count(), a;
      if (n === 1) { a = list()[0]; gs.mode = gs.pan ? 'pan' : 'orbit'; gs.lx = a.x; gs.ly = a.y; }
      else if (n >= 2) {
        a = list(); gs.mode = 'pinch';
        gs.dist = Math.sqrt(Math.pow(a[0].x - a[1].x, 2) + Math.pow(a[0].y - a[1].y, 2)) || 1;
        gs.mx = (a[0].x + a[1].x) / 2; gs.my = (a[0].y + a[1].y) / 2;
      } else { gs.mode = ''; }
    }
    function down(id, x, y, shift) {
      S.endTween();
      pts[id] = { x: x, y: y };
      if (count() === 1) { gs.sx = x; gs.sy = y; gs.t0 = now(); gs.moved = 0; gs.multi = false; gs.pan = !!shift; } else { gs.multi = true; }
      start();
      setCls(wrap, 'k3-drag', true);
    }
    function move(id, x, y) {
      if (!pts[id]) { return; }
      pts[id].x = x; pts[id].y = y;
      gs.moved = Math.max(gs.moved, Math.abs(x - gs.sx) + Math.abs(y - gs.sy));
      if (gs.mode === 'orbit') { orbit(x - gs.lx, y - gs.ly); gs.lx = x; gs.ly = y; }
      else if (gs.mode === 'pan') { pan(x - gs.lx, y - gs.ly); gs.lx = x; gs.ly = y; }
      else if (gs.mode === 'pinch' && count() >= 2) {
        var a = list(), dd = Math.sqrt(Math.pow(a[0].x - a[1].x, 2) + Math.pow(a[0].y - a[1].y, 2)) || 1;
        var mx = (a[0].x + a[1].x) / 2, my = (a[0].y + a[1].y) / 2;
        S.view.zoom *= gs.dist / dd; pan(mx - gs.mx, my - gs.my);
        gs.dist = dd; gs.mx = mx; gs.my = my;
      }
    }
    function upP(id, x, y, isUp) {
      var one = count() === 1 && !!pts[id];
      if (pts[id]) { delete pts[id]; }
      start();
      if (count() === 0) {
        setCls(wrap, 'k3-drag', false);
        S.schedule();                                   /* the labels settled once more, the view still */
        if (isUp && one && !gs.multi && gs.moved < 8 && now() - gs.t0 < 600) { S.tap(x, y); }
      }
    }
    function skip(t) {
      while (t && t !== wrap) {
        if (t.tagName === 'BUTTON' || (t.getAttribute && t.getAttribute('data-3d-part'))) { return true; }
        t = t.parentNode;
      }
      return false;
    }
    if (w.PointerEvent) {
      S.listen(wrap, 'pointerdown', function (e) {
        if (skip(e.target)) { return; }
        if (e.pointerType === 'mouse' && e.button !== 0 && e.button !== 2) { return; }
        down(e.pointerId, e.clientX, e.clientY, e.shiftKey || e.button === 2);
        try { wrap.setPointerCapture(e.pointerId); } catch (e5) { /* old */ }
      });
      S.listen(wrap, 'pointermove', function (e) { move(e.pointerId, e.clientX, e.clientY); });
      S.listen(wrap, 'pointerup', function (e) { upP(e.pointerId, e.clientX, e.clientY, e.button === 0 || e.pointerType !== 'mouse'); });
      S.listen(wrap, 'pointercancel', function (e) { upP(e.pointerId, 0, 0, false); });
      S.listen(wrap, 'lostpointercapture', function (e) { upP(e.pointerId, 0, 0, false); });
    } else {
      S.listen(wrap, 'touchstart', function (e) {
        if (skip(e.target)) { return; }
        var i;
        for (i = 0; i < e.changedTouches.length; i++) { down('t' + e.changedTouches[i].identifier, e.changedTouches[i].clientX, e.changedTouches[i].clientY, false); }
        e.preventDefault();
      });
      S.listen(wrap, 'touchmove', function (e) {
        var i;
        for (i = 0; i < e.changedTouches.length; i++) { move('t' + e.changedTouches[i].identifier, e.changedTouches[i].clientX, e.changedTouches[i].clientY); }
        e.preventDefault();
      });
      var tEnd = function (e) {
        var i;
        for (i = 0; i < e.changedTouches.length; i++) { upP('t' + e.changedTouches[i].identifier, e.changedTouches[i].clientX, e.changedTouches[i].clientY, e.type === 'touchend'); }
      };
      S.listen(wrap, 'touchend', tEnd); S.listen(wrap, 'touchcancel', tEnd);
      var mm = function (e) { move('m', e.clientX, e.clientY); }, mu = function (e) { upP('m', e.clientX, e.clientY, true); w.removeEventListener('mousemove', mm); w.removeEventListener('mouseup', mu); };
      S.listen(wrap, 'mousedown', function (e) {
        if (skip(e.target)) { return; }
        down('m', e.clientX, e.clientY, e.shiftKey);
        w.addEventListener('mousemove', mm); w.addEventListener('mouseup', mu);
      });
    }
    S.listen(wrap, 'wheel', function (e) {
      e.preventDefault();
      S.endTween();
      var dy = e.deltaY;
      if (e.deltaMode === 1) { dy *= 30; }
      S.view.zoom *= Math.exp(clamp(dy, -200, 200) * 0.0012);
      S.free = true;
      S.schedule();
    }, { passive: false });
    S.listen(wrap, 'contextmenu', function (e) { e.preventDefault(); });
    S.listen(wrap, 'dblclick', function (e) { if (skip(e.target)) { return; } S.goStep(S.step); });
    /* a label: the deck wires it (GB3D.wire); outside a deck the kit does - a tap, Enter or Space selects its part */
    S.listen(S.labelLayer, 'click', function (e) {
      if (S.wired) { return; }
      var t = e.target;
      while (t && t !== S.labelLayer && !(t.getAttribute && t.getAttribute('data-3d-part'))) { t = t.parentNode; }
      if (!t || t === S.labelLayer) { return; }
      e.preventDefault(); e.stopPropagation();
      S.select(t.getAttribute('data-3d-part'));
      if (e.detail && t.blur) { t.blur(); }
    });
    S.listen(S.labelLayer, 'keydown', function (e) {
      if (S.wired) { return; }
      var t = e.target, k0 = e.key || '';
      if (!t.getAttribute || !t.getAttribute('data-3d-part')) { return; }
      if (k0 === 'Enter' || k0 === ' ' || k0 === 'Spacebar') { e.preventDefault(); e.stopPropagation(); S.select(t.getAttribute('data-3d-part')); }
    });
    S.listen(w, 'resize', function () { S.schedule(); });
    S.listen(S.stage, 'gb3d-resize', function () { S.schedule(); });
    var box = S.stage.parentNode;
    if (box) { S.listen(box, 'gb3d-resize', function () { S.schedule(); }); }
    S.listen(S.r.domElement, 'webglcontextlost', function (e) { e.preventDefault(); });
    S.listen(S.r.domElement, 'webglcontextrestored', function () { S.shadowsDone = false; S.schedule(); });
    if (w.ResizeObserver) { S.ro = new w.ResizeObserver(function () { S.schedule(); }); S.ro.observe(S.wrap); }
  };
  /* a tap - not a drag - on a part picks it; a tap beside the parts lets go. A ring of 8 more rays 12 px round the
     point when the first finds nothing (IGF M04, M07). See-through and cut-away pieces let the ray through. */
  P.tap = function (cx, cy) {
    var S = this, r = S.wrap.getBoundingClientRect(), px = cx - r.left, py = cy - r.top, k0 = S.pickXY(px, py), a;
    for (a = 0; !k0 && a < 8; a++) { k0 = S.pickXY(px + 12 * Math.cos(a * 0.7854), py + 12 * Math.sin(a * 0.7854)); }
    if (k0) { S.select(k0 === S.sel ? null : k0); }
    else if (S.sel) { S.select(null); }
  };
  P.pickXY = function (px, py) {
    var S = this, ray = S.ray || (S.ray = new T.Raycaster()), ndc = new T.Vector2((px / (S.W || 1)) * 2 - 1, -(py / (S.H || 1)) * 2 + 1);
    S.camera.updateMatrixWorld();
    ray.setFromCamera(ndc, S.camera);
    var hits = ray.intersectObjects(S.root.children, true), i, h, k0, p, see = '';
    for (i = 0; i < hits.length; i++) {
      h = hits[i];
      if (!h.object.isMesh || !S.live0(h.object, h.point)) { continue; }
      k0 = h.object.userData.part;
      p = k0 && S.parts[k0];
      if (!p || !p.pick || h.object.userData.noPick) {
        if (h.object.material.transparent) { continue; }
        break;                                                   /* a solid thing that is not a part hides what is behind */
      }
      if (p.resolve) { k0 = p.resolve(h, ray); p = S.parts[k0] || p; }
      k0 = S.up(k0);
      if (!S.keyShown(k0)) { continue; }
      if (h.object.material.transparent) { if (!see) { see = k0; } continue; }
      return k0;
    }
    return see;
  };
  /* a kid that has no label in this state (a closed pipe's inner pipe) is its parent */
  P.up = function (k0) {
    var S = this, p = S.parts[k0];
    while (p && p.parent && p.need && !test(S, p.need)) { k0 = p.parent; p = S.parts[k0]; }
    return k0;
  };
  P.live0 = function (o, pt) {
    var p = o, m = o.material, i, pl;
    while (p) { if (p.visible === false) { return false; } p = p.parent; }
    if (m.visible === false || (m.transparent && m.opacity < 0.2)) { return false; }
    pl = m.clippingPlanes;
    if (pl && pl.length) { for (i = 0; i < pl.length; i++) { if (pl[i].distanceToPoint(pt) < 0) { return false; } } }
    return true;
  };

  /* ======================================================================== life: prepare, show, hide */
  /* built and its shaders compiled ahead, off screen (the slide before is on screen) */
  P.prepare = function () {
    var S = this;
    if (S.prepared || S.dead) { return; }
    if (!S.build()) { return; }
    S.prepared = true;
    try {
      var sz = S.measureHidden(), pw = sz.w || 64, ph = sz.h || 48;
      S.size(pw, ph);
      S.camera.aspect = pw / ph; S.camera.updateProjectionMatrix();
      S.W = pw; S.H = ph;
      S.homeFit();
      S.goStep(0, true);
      S.applyCamera();
      S.r.compile(S.scene, S.camera);
      S.r.shadowMap.needsUpdate = true;
      S.r.render(S.scene, S.camera);
      S.shadowsDone = true;
      S.W = S.H = 0;
    } catch (e6) { S.warn('prepare: ' + e6.message); }
  };
  P.mark = function (name) {
    var sc = w.__scene3d;
    if (sc && sc.__k3 === this) { (sc.marks = sc.marks || {})[name] = Math.round(now() - sc.enterT); }
  };
  P.show = function () {
    var S = this;
    S.mark('show');
    if (!S.build()) { return false; }
    if (!S.prepared) { S.prepare(); }
    if (!S.ok) { return false; }
    S.mark('built');
    S.live = true;
    S.W = S.H = 0;
    S.resize();
    S.mark('resized');
    S.goStep(0, true);
    if (w.GB3D && w.GB3D.wire && !S.ownWire) {
      try { S.wired = !!w.GB3D.wire(S.stage, { select: function (k0) { S.select(k0 || null); }, current: function () { return S.sel; } }); }
      catch (e7) { S.wired = false; }
      if (S.wired && !(S.stage.closest && S.stage.closest('.gb-fs3d'))) { S.wired = false; }
    }
    if (!S.wired) { S.ownLabels(); S.ownFull(); }
    S.schedule();
    return true;
  };
  P.hide = function () {
    var S = this;
    S.live = false;
    if (S.raf) { w.cancelAnimationFrame(S.raf); S.raf = 0; }
    S.endTween();
    S.anims.forEach(function (a) { a.on = false; });
  };
  /* outside a deck: the labels are buttons of the kit's own */
  P.ownLabels = function () {
    this.labels.forEach(function (l) {
      if (!l.pick) { return; }
      l.pill.setAttribute('role', 'button');
      l.pill.setAttribute('tabindex', '0');
      l.pill.setAttribute('aria-pressed', 'false');
    });
  };
  /* outside a deck: a Full screen button of the kit's own (the deck's gb_deck.js adds its own to a 3D slide) */
  P.ownFull = function () {
    var S = this, box = S.stage;
    if (S.fsBtn || S.spec.fullscreen === false || (box.closest && box.closest('.gb-fs3d'))) { return; }
    var b = el('button', 'gb-fs3d-btn k3-fs', S.wrap);
    b.type = 'button';
    function word(on) {
      b.setAttribute('aria-label', on ? 'Exit full screen' : 'Full screen');
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.innerHTML = on ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5"/></svg>'
        : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg>';
    }
    word(false);
    S.fsBtn = b;
    S.listen(b, 'click', function (e) {
      e.preventDefault(); e.stopPropagation();
      var fe = d.fullscreenElement || d.webkitFullscreenElement;
      if (fe === box || hasCls(box, 'k3-fake')) {
        if (hasCls(box, 'k3-fake')) { setCls(box, 'k3-fake', false); word(false); S.schedule(); }
        else { (d.exitFullscreen || d.webkitExitFullscreen).call(d); }
        return;
      }
      var rq = box.requestFullscreen || box.webkitRequestFullscreen, pr = null;
      try { pr = rq ? rq.call(box) : null; } catch (x) { pr = null; }
      if (!rq) { setCls(box, 'k3-fake', true); word(true); S.schedule(); }
      else if (pr && pr['catch']) { pr['catch'](function () { setCls(box, 'k3-fake', true); word(true); S.schedule(); }); }
    });
    function sync() { var fe = d.fullscreenElement || d.webkitFullscreenElement; word(fe === box); S.schedule(); }
    S.listen(d, 'fullscreenchange', sync); S.listen(d, 'webkitfullscreenchange', sync);
  };

  /* what a check or a test reads: what is drawn, where the labels are, how much of the box the picture fills */
  P.info = function () {
    var S = this;
    if (!S.ok) { return { ok: false, why: S.why || '', warnings: S.warnings || [] }; }
    var c = [], i, mn = S.box.min, mx = S.box.max, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, p = new T.Vector3();
    for (i = 0; i < 8; i++) {
      p.set(i & 1 ? mx.x : mn.x, i & 2 ? mx.y : mn.y, i & 4 ? mx.z : mn.z).project(S.camera);
      c.push(p.x, p.y);
      x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y);
    }
    var lr = S.labelLayer.getBoundingClientRect();
    return {
      ok: true, frames: S.frames, size: [S.W, S.H], pixelRatio: S.r.getPixelRatio(), light: S.lite ? 'lite' : 'full',
      step: S.step, steps: S.steps().length,
      selected: S.sel, lit: Object.keys(S.lit), wired: !!S.wired,
      calls: S.r.info.render.calls, triangles: S.r.info.render.triangles, geometries: S.r.info.memory.geometries,
      parts: S.order.filter(function (k0) { return S.parts[k0].pick; }),
      states: (function () { var o = {}; each(S.states, function (s, n) { o[n] = Math.round(s.v * 1000) / 1000; }); return o; }()),
      view: { az: S.view.az / DEG, el: S.view.el / DEG, zoom: S.view.zoom },
      fill: { w: (Math.min(x1, 1) - Math.max(x0, -1)) / 2, h: (Math.min(y1, 1) - Math.max(y0, -1)) / 2 },
      labels: S.labels.map(function (l) {
        var r = l.pill.getBoundingClientRect();
        return { part: l.key, text: l.text, shown: !!l.shown, occluded: !!l.occ, x: l.sx, y: l.sy, pick: !!l.pick, lit: hasCls(l.pill, 'k3-hl'),
                 pill: l.shown ? [r.left - lr.left, r.top - lr.top, r.width, r.height] : null };
      }),
      warnings: S.warnings || []
    };
  };
  P.snapshot = function () { this.frame(); return this.r.domElement.toDataURL('image/png'); };
  /* a box on the screen as it is drawn now: [x0, y0, x1, y1] in px of the panel (a corner behind the camera: infinite) */
  P.screenBox = function (b) {
    var S = this, p = new T.Vector3(), x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, i;
    S.camera.updateMatrixWorld();
    for (i = 0; i < 8; i++) {
      p.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(S.camera);
      if (p.z > 1) { return [-1e9, -1e9, 1e9, 1e9]; }
      x0 = Math.min(x0, (p.x * 0.5 + 0.5) * S.W); x1 = Math.max(x1, (p.x * 0.5 + 0.5) * S.W);
      y0 = Math.min(y0, (-p.y * 0.5 + 0.5) * S.H); y1 = Math.max(y1, (-p.y * 0.5 + 0.5) * S.H);
    }
    return [x0, y0, x1, y1];
  };
  /* does the picture of the step on screen sit inside its panel and fill a fair share of it? The step's focus (its "frame" parts)
     or, with none, the whole scene; the shown labels too. Read once the step's camera has arrived (api.hold(1)). */
  P.framing = function () {
    var S = this, W = S.W || 0, H = S.H || 0, st = S.steps()[S.step] || {}, fr = st.view && st.view.frame && st.view.frame.length ? st.view.frame : null;
    var b = (fr && S.boxOf(fr)) || S.box, r = S.screenBox(b), problems = [], share, edge = 1, lr = S.labelLayer.getBoundingClientRect();
    var rs = S.reserve(), room = S.offsetView ? Math.max(rs.x1 - rs.x0 + 32, 1) : W;     /* a card over one side: the free side is the room */
    share = Math.max((r[2] - r[0]) / room, (r[3] - r[1]) / H);
    if (r[0] < -edge || r[1] < -edge || r[2] > W + edge || r[3] > H + edge) {
      problems.push((fr ? 'the focus' : 'the model') + ' crosses the panel edge (' + Math.round(r[0]) + ',' + Math.round(r[1]) + ' to ' + Math.round(r[2]) + ',' + Math.round(r[3]) + ' in ' + W + ' x ' + H + ')');
    }
    if (share < FRAMING_MIN_SHARE) { problems.push((fr ? 'the focus' : 'the model') + ' fills only ' + Math.round(share * 100) + ' % of the panel (needs ' + Math.round(FRAMING_MIN_SHARE * 100) + ' %)'); }
    S.labels.forEach(function (l) {
      if (!l.shown) { return; }
      var q = l.pill.getBoundingClientRect();
      if (q.left < lr.left - edge || q.right > lr.right + edge || q.top < lr.top - edge || q.bottom > lr.bottom + edge) { problems.push('the label "' + l.text + '" crosses the panel edge'); }
    });
    return { size: [W, H], step: S.step, focus: !!fr, box: r, share: share, min: FRAMING_MIN_SHARE, problems: problems };
  };
  /* is everything where it says it is, in the picture of the step on screen? Read once the step's camera has arrived (api.hold(1)).
     labels: each shown label's dot must land on its own part as drawn - the ray through the dot's centre or its rim meets the
       part, solid (not a see-through copy of it) and with no other solid part in front. A fault says what the dot is on
       instead: "air", "ghost" (only a see-through copy), "over" (another part, named in "on").
     unsupported: a body (a part with its sub-parts) that stands on nothing - its pieces touch no other body's pieces, and its
       foot is above the scene's lowest point. A hose's two ends must each meet a body or the floor ("loose_end").
     effects: gas (any "effects" part) must sit inside a solid body or on a surface, never hang in the open. */
  P.placement = function () {
    var S = this, W = S.W || 0, H = S.H || 0, out = { step: S.step, checked: [], labels: [], unsupported: [], effects: [] };
    if (!S.ok || !W || !H) { return out; }
    var ray = S.ray || (S.ray = new T.Raycaster()), ndc = new T.Vector2(), sz = new T.Vector3(), R = 5, bodies = {}, floor = Infinity, hitPt = null;
    S.camera.updateMatrixWorld();
    function root(k0) { var p = S.parts[k0]; while (p && p.parent && S.parts[p.parent]) { p = S.parts[p.parent]; } return p; }
    function fam(p) { var c = p && CATALOG[p.type]; return c ? c.family : ''; }
    function mine(k0, own) { for (var p = S.parts[k0]; p; p = p.parent && S.parts[p.parent]) { if (own.indexOf(p.id) >= 0) { return true; } } return false; }
    function shown(o, pt) {
      var p = o, m = o.material, i, pl;
      for (; p; p = p.parent) { if (p.visible === false) { return false; } }
      if (m.visible === false || (m.transparent && m.opacity < 0.05)) { return false; }
      pl = m.clippingPlanes;
      if (pl && pl.length) { for (i = 0; i < pl.length; i++) { if (pl[i].distanceToPoint(pt) < 0) { return false; } } }
      return true;
    }
    /* what the ray through the pixel meets first: 'on', 'ghost', 'over:<part>' or 'air'; see-through things of other parts are looked through */
    function meet(x, y, own, soft, room) {
      ndc.set(x / W * 2 - 1, 1 - y / H * 2);
      ray.setFromCamera(ndc, S.camera);
      var hs = ray.intersectObjects(S.root.children, true), i, h, m, k0, see, ghost = false;
      for (i = 0; i < hs.length; i++) {
        h = hs[i]; m = h.object.material;
        if (!h.object.isMesh || Array.isArray(m) || !shown(h.object, h.point)) { continue; }
        k0 = h.object.userData.part || '';
        see = m.transparent && m.opacity < 0.6;
        if (k0 && mine(k0, own)) {
          /* a part turned see-through by a state is a ghost copy; a glass wall drawn see-through is the part itself */
          if (see && !soft && !room && !(m.userData.o0 != null && m.userData.o0 < 0.6)) { ghost = true; continue; }
          hitPt = h.point;
          return 'on';
        }
        if (see || /^(measures|effects)$/.test(fam(root(k0)))) { continue; }        /* zones, dimensions, gas: looked through */
        if (room && room.containsPoint(h.point)) { return 'on'; }        /* a space's dot on what stands in the space */
        return ghost ? 'ghost' : 'over:' + k0;
      }
      return ghost ? 'ghost' : 'air';
    }
    S.labels.forEach(function (l) {
      if (!l.shown || !l.key || l.auto || (!S.parts[l.key] && !(S.spec.groups && S.spec.groups[l.key]))) { return; }
      var f = fam(root(l.key)), own = S.keysOf(l.key), res = [], a, why, on = '', room = f === 'structures' ? S.boxOf([l.key]) : null;
      if (room && S.parts[l.key] && root(l.key) !== S.parts[l.key]) { room.max.y = Math.max(room.max.y, root(l.key).box.max.y); }   /* a hull's space: its floor up to the deck */
      if (room) { room.expandByVector(room.getSize(new T.Vector3()).multiplyScalar(0.03)); }
      if (f === 'measures') { return; }
      out.checked.push({ part: l.key, text: l.text });
      /* a cloud is not picked by a ray: its dot must lie in the space the cloud fills */
      var ep = f === 'effects' && S.parts[l.key], eb = ep && (ep.vol || (!ep.box.isEmpty() && ep.box));
      if (eb) {
        if (eb.clone().expandByScalar(0.05).containsPoint(l.v)) { return; }
        out.labels.push({ part: l.key, text: l.text, x: Math.round(l.sx), y: Math.round(l.sy), fault: 'air', on: '',
                          fix: eb.getCenter(new T.Vector3()).toArray().map(function (v) { return Math.round(v * 1000) / 1000; }) });
        return;
      }
      for (a = -1; a < 8; a++) { res.push(meet(l.sx + (a < 0 ? 0 : R * Math.cos(a * Math.PI / 4)), l.sy + (a < 0 ? 0 : R * Math.sin(a * Math.PI / 4)), own, f === 'effects', room)); }
      if (res.indexOf('on') >= 0) { return; }
      why = res.indexOf('ghost') >= 0 ? 'ghost' : 'air';
      res.some(function (r0) { if (r0.indexOf('over:') === 0) { why = 'over'; on = r0.slice(5); return true; } return false; });
      /* the fix: the point of the part's own drawn surface nearest the dot (a 16 x 16 search over the part's box on screen) */
      var bb = S.boxOf(own), fix = null, best = 1e9, sb, gx, gy, px, py, d2;
      if (bb) {
        sb = S.screenBox(bb);
        for (gx = 0; gx <= 16; gx++) {
          for (gy = 0; gy <= 16; gy++) {
            px = Math.max(1, Math.min(W - 1, sb[0] + (sb[2] - sb[0]) * gx / 16)); py = Math.max(1, Math.min(H - 1, sb[1] + (sb[3] - sb[1]) * gy / 16));
            d2 = (px - l.sx) * (px - l.sx) + (py - l.sy) * (py - l.sy);
            if (d2 < best && meet(px, py, own, f === 'effects', null) === 'on' && hitPt) { best = d2; fix = hitPt.toArray().map(function (v) { return Math.round(v * 1000) / 1000; }); }
          }
        }
      }
      out.labels.push({ part: l.key, text: l.text, x: Math.round(l.sx), y: Math.round(l.sy), fault: why, on: on, fix: fix });
    });
    if (S.spec.showcase) { return out; }          /* a contact sheet of separate parts: nothing has to stand on anything */
    /* bodies: a part with its sub-parts, the pieces' own boxes */
    each(S.parts, function (p) {
      var r = root(p.id), bx = (p.ibx || []).concat(p.vol ? [p.vol] : []);
      if (!r || r.noFrame || !bx.length) { return; }
      var b = bodies[r.id] || (bodies[r.id] = { id: r.id, type: r.type, fam: fam(r), boxes: [], box: new T.Box3(), anchors: r.anchors });
      bx.forEach(function (x) { b.boxes.push(x); b.box.union(x); });
    });
    var solid = Object.keys(bodies).map(function (k0) { return bodies[k0]; }).filter(function (b) { return b.fam !== 'measures' && b.fam !== 'effects'; });
    solid.forEach(function (b) { floor = Math.min(floor, b.box.min.y); });
    if (!solid.length) { return out; }
    var all = new T.Box3();
    solid.forEach(function (b) { all.union(b.box); });
    var tol = Math.max(0.01, all.getSize(sz).length() * 0.004);
    function touches(box, self) {
      var g = box.clone().expandByScalar(tol), i, j, b;
      for (i = 0; i < solid.length; i++) {
        b = solid[i];
        if (b === self || !g.intersectsBox(b.box)) { continue; }
        for (j = 0; j < b.boxes.length; j++) { if (g.intersectsBox(b.boxes[j])) { return b.id; } }
      }
      return '';
    }
    function r2(v) { return Math.round(v * 100) / 100; }
    function gap(a, c) { return Math.sqrt(['x', 'y', 'z'].reduce(function (s, k1) { var d0 = Math.max(0, a.min[k1] - c.max[k1], c.min[k1] - a.max[k1]); return s + d0 * d0; }, 0)); }
    solid.forEach(function (b) {
      var ok = b.box.min.y <= floor + tol, i;
      for (i = 0; !ok && i < b.boxes.length; i++) { if (touches(b.boxes[i], b)) { ok = true; } }
      if (!ok) {
        /* the fix: how far down it drops onto what lies under its foot (or the floor), and what is nearest to it */
        var drop = b.box.min.y - floor, onto = '', near = '', ng = 1e9;
        solid.forEach(function (s) {
          if (s === b) { return; }
          s.boxes.forEach(function (x) {
            var gg = gap(b.box, x);
            if (gg < ng) { ng = gg; near = s.id; }
            if (x.max.x > b.box.min.x && x.min.x < b.box.max.x && x.max.z > b.box.min.z && x.min.z < b.box.max.z && x.max.y <= b.box.min.y + tol &&
                b.box.min.y - x.max.y < drop) { drop = b.box.min.y - x.max.y; onto = s.id; }
          });
        });
        out.unsupported.push({ part: b.id, type: b.type, fault: 'floats', bottom: r2(b.box.min.y), drop: r2(drop), onto: onto || 'the floor', near: near, gap: r2(ng) });
        return;
      }
      /* a hose that is one piece of a hand-built assembly (more entries share its id) ends on its own instrument */
      if ((S.spec.parts || []).filter(function (q) { return q && q.id === b.id; }).length > 1) { return; }
      ['end0', 'end1'].forEach(function (e) {
        var at = b.anchors && b.anchors[e];
        if (!at || at[1] <= floor + tol) { return; }
        var pt = new T.Vector3(at[0], at[1], at[2]), best = 1e9, to = null, onto = '';
        if (touches(new T.Box3(pt, pt.clone()).expandByScalar(tol), b)) { return; }
        solid.forEach(function (s) {
          if (s === b) { return; }
          s.boxes.forEach(function (x) { var q = x.clampPoint(pt, new T.Vector3()), dd = q.distanceTo(pt); if (dd < best) { best = dd; to = q; onto = s.id; } });
        });
        out.unsupported.push({ part: b.id, type: b.type, fault: 'loose_end', end: e, at: at.map(r2), to: to ? to.toArray().map(r2) : null, onto: onto });
      });
    });
    /* gas: on a surface (straight down from its middle a solid thing within its own height), inside a container (down and
       at least two of the four sides meet something within reach), or coming out of a part (its foot touches one) */
    function cast(from, dir, far) {
      ray.set(from, dir); ray.near = 0; ray.far = far;
      var hs = ray.intersectObjects(S.root.children, true), i, h;
      ray.far = Infinity;
      for (i = 0; i < hs.length; i++) {
        h = hs[i];
        if (!h.object.isMesh || Array.isArray(h.object.material) || h.object.material.isShaderMaterial || !h.object.userData.part) { continue; }
        if (bodies[(root(h.object.userData.part) || {}).id] && bodies[root(h.object.userData.part).id].fam === 'effects') { continue; }
        if (shown(h.object, h.point)) { return h.distance; }
      }
      return -1;
    }
    Object.keys(bodies).forEach(function (k0) {
      var b = bodies[k0], c = new T.Vector3(), s3 = new T.Vector3(), reach, down, sides = 0, foot;
      if (b.fam !== 'effects') { return; }
      b.box.getCenter(c); b.box.getSize(s3);
      reach = 3 * Math.max(s3.x, s3.z, s3.y, tol);
      down = cast(c, new T.Vector3(0, -1, 0), reach + s3.y);
      [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]].forEach(function (d0) { if (cast(c, new T.Vector3(d0[0], d0[1], d0[2]), reach) >= 0) { sides++; } });
      foot = b.box.clone(); foot.max.y = foot.min.y + tol;
      if (down >= 0 && down <= s3.y / 2 + 2 * tol) { return; }
      if (down >= 0 && sides >= 2) { return; }
      if (touches(foot, b)) { return; }
      out.effects.push({ part: b.id, type: b.type, fault: 'in_the_open', near: touches(b.box, b) });
    });
    return out;
  };
  P.dispose = function () {
    var S = this;
    S.hide();
    S.dead = true;
    S.listeners.forEach(function (l) { l[0].removeEventListener(l[1], l[2], l[3]); });
    S.listeners = [];
    if (S.ro) { S.ro.disconnect(); }
    S.geos.forEach(function (g) { g.dispose(); });
    S.mats.forEach(function (m) { m.dispose(); });
    S.disposeLater.forEach(function (m) { if (m.dispose) { m.dispose(); } });
    if (S.envRT) { S.envRT.dispose(); }
    if (S.r) { S.r.dispose(); try { S.r.forceContextLoss(); } catch (e8) { /* gone */ } }
    if (S.wrap && S.wrap.parentNode) { S.wrap.parentNode.removeChild(S.wrap); }
    var i = scenes.indexOf(S);
    if (i >= 0) { scenes.splice(i, 1); }
  };

  /* the scene's api - what a test, the deck and a studio page use */
  function api(S) {
    return {
      scene: S,
      select: function (k0) { S.select(k0 || null); },
      current: function () { return S.sel; },
      step: function (n) { if (n == null) { return S.step; } S.goStep(n); return S.step; },
      steps: function () { return S.steps().length; },
      next: function () { if (S.step < S.steps().length - 1) { S.goStep(S.step + 1); return true; } return false; },
      prev: function () { if (S.step > 0) { S.goStep(S.step - 1); return true; } return false; },
      state: function (n, v) { if (v == null) { return S.states[n] ? S.states[n].v : undefined; } S.go(null, (function () { var o = {}; o[n] = v; return o; }()), Object.keys(S.lit)); return v; },
      control: function (i) { var b = (S.btns || [])[i]; if (b) { S.control(b.__c); } },
      tap: function (x, y) { S.tap(x, y); },
      info: function () { return S.info(); },
      framing: function () { return S.framing(); },
      placement: function () { return S.placement(); },
      render: function () { S.endTween(); S.frame(); },
      /* the step's tween held at u (0 to 1) and drawn once: what a trainee sees part-way through a step (a label audit) */
      hold: function (u) {
        if (S.tween) { S.tween.t0 = now() - clamp(u, 0, 1) * S.tween.dur; }
        S.exact = true; S.frame(); S.exact = false;
        return !!S.tween;
      },
      /* the camera turned by az / el degrees from where it stands, drawn once (the trainee's orbit); a step puts it back */
      orbit: function (az, el) {
        S.endTween(); S.view.az += (az || 0) * DEG; S.view.el += (el || 0) * DEG; S.free = true;
        S.exact = true; S.frame(); S.exact = false;
      },
      snapshot: function () { return S.snapshot(); },
      show: function () { return S.show(); },
      hide: function () { S.hide(); },
      dispose: function () { S.dispose(); }
    };
  }

  /* ======================================================================== in a deck: hooks, steps, lines */
  function slideOf(e) { return e && e.closest ? e.closest('.slide') : null; }
  function prevSlide(s) {
    var p = s && s.previousElementSibling;
    while (p && !(p.classList && p.classList.contains('slide'))) { p = p.previousElementSibling; }
    return p;
  }
  function hook(id, fns) {
    if (!id) { return; }
    var H = w.GB_HOOKS = w.GB_HOOKS || {}, old = H[id] || {}, cur = {};
    cur.enter = function () { if (old.enter) { old.enter.apply(this, arguments); } if (fns.enter) { fns.enter(); } };
    cur.leave = function () { if (old.leave) { old.leave.apply(this, arguments); } if (fns.leave) { fns.leave(); } };
    if (old.step || fns.step) {
      cur.step = function (dir) { if (old.step && old.step(dir)) { return true; } return !!(fns.step && fns.step(dir)); };
    }
    H[id] = cur;
  }
  function deck(S, slide) {
    var id = slide.id, before = prevSlide(slide), timer = 0;
    function lines(n) {
      var st = S.steps(), i;
      [].forEach.call(slide.querySelectorAll('[data-i]'), function (x) { x.classList.remove('cur', 'lit'); });
      for (i = 0; i <= n && i < st.length; i++) {      /* step 0 is the scene as the slide opens: its line too */
        [].concat(st[i].line == null ? [] : st[i].line).forEach(function (k0) {
          var line = slide.querySelector('[data-i="' + k0 + '"]');
          if (line) { line.classList.add(i === n ? 'cur' : 'lit'); }
        });
      }
    }
    S.onStep = lines;
    hook(before && before.id, {
      enter: function () {
        if (w.__noPrepare || S.prepared) { return; }
        clearTimeout(timer);
        timer = setTimeout(function () { S.prepare(); if (w.__scene3d && w.__scene3d.__k3 === S) { w.__scene3d.prepared = true; } }, 120);
      }
    });
    hook(id, {
      enter: function () {
        clearTimeout(timer);
        w.__scene3d = { __k3: S, enterT: now(), firstFrameT: 0, frames: 0, prepared: !!S.prepared, light: S.lite ? 'lite' : 'full',
          spin: function (ms, cb) {
            var t0 = now(), f0 = S.frames;
            S.spin = true; S.schedule();
            (function turn() {
              S.view.az += 0.01; S.schedule();
              if (now() - t0 < ms) { w.requestAnimationFrame(turn); } else { S.spin = false; cb({ frames: S.frames - f0, ms: now() - t0 }); }
            }());
          } };
        if (!S.show()) { return; }
      },
      leave: function () { S.hide(); },
      step: function (dir) {
        if (!S.live) { return false; }
        if (dir > 0 && S.step < S.steps().length - 1) { S.goStep(S.step + 1); return true; }
        if (dir < 0 && S.step > 0) { S.goStep(S.step - 1); return true; }
        return false;
      }
    });
    /* a line a step lights is also the way to that step (the 2D kit's rule) */
    S.steps().forEach(function (st, i) {
      [].concat(st.line == null ? [] : st.line).forEach(function (k0) {
        var line = slide.querySelector('[data-i="' + k0 + '"]');
        if (!line || line.__k3Step) { return; }
        line.__k3Step = i;
        line.classList.add('kit-tap');
        line.setAttribute('tabindex', '0');
        line.setAttribute('role', 'button');
        line.addEventListener('click', function () { if (S.live) { S.goStep(line.__k3Step); } });
        line.addEventListener('keydown', function (e) { if ((e.key || '') === 'Enter' && S.live) { e.preventDefault(); e.stopPropagation(); S.goStep(line.__k3Step); } });
      });
    });
  }

  function specOf(host) {
    var ref = host.getAttribute('data-kit3d') || '', node, txt;
    if (ref.charAt(0) === '#') {
      node = d.getElementById(ref.slice(1));
      txt = node ? node.textContent : '';
    } else if (KIT3D.specs[ref]) { return KIT3D.specs[ref]; }
    else { txt = ref; }
    try { return JSON.parse(txt); } catch (e9) { return null; }
  }
  function auto() {
    [].forEach.call(d.querySelectorAll('[data-kit3d]'), function (host) {
      if (host.__k3) { return; }
      var spec = specOf(host), slide = slideOf(host);
      if (!spec) { host.__k3 = 'bad'; if (w.console) { w.console.warn('KIT3D: no spec for ' + host.getAttribute('data-kit3d')); } return; }
      var S = new Scene(spec, host, {});
      scenes.push(S);
      host.__k3 = api(S);
      if (slide && slide.id) { deck(S, slide); }
      else {                               /* not in a deck: shown at once */
        if (d.readyState === 'loading') { d.addEventListener('DOMContentLoaded', function () { S.show(); }); } else { setTimeout(function () { S.show(); }, 0); }
      }
    });
  }

  var KIT3D = {
    version: '1.0.0',
    specs: {},
    PAL: PAL, TINT: TINT, ZONE: ZONE,
    /* a part type: KIT3D.define('valve', function (k, p) {...}, {family: 'piping', about: '...'}) */
    define: function (type, fn, info) { PART[type] = fn; PART_INFO[type] = info || {}; },
    types: function () { var o = {}; each(PART_INFO, function (v, n) { o[n] = v; }); return o; },
    /* a scene of its own in an element (a gallery, a test, a studio page); shown at once */
    mount: function (host, spec, opt) {
      var S = new Scene(spec, host, opt || {});
      scenes.push(S);
      host.__k3 = api(S);
      if (!(opt && opt.hidden)) { S.show(); }
      return host.__k3;
    },
    auto: auto,
    all: function () { return scenes.map(function (S) { return S.stage.__k3; }); },
    _test: test,
    light: true                       /* 2.75.2: this kit chooses its own light ("light"); a host's lite patch leaves it be */
  };
  w.KIT3D = KIT3D;

  /* ======================================================================== PARTS */
  /* The catalogue - strict JSON between the two markers: check_kit3d.py reads it (types, sub-parts, states, where
     "at" is). "subs": the sub-parts a part makes, id "<id>_<sub>" unless the spec names it ("subs": {"inner": "x"});
     "subs_from": a list in the spec whose items' "id" are sub-parts; "states": "<id>.<state>" numbers 0..1. */
  var CATALOG = /* @@CATALOG@@ */ {
    "box": {"family": "primitives", "at": "centre", "about": "a box: size [w,h,d]"},
    "cylinder": {"family": "primitives", "at": "centre", "about": "a cylinder: r, len, axis x|y|z"},
    "sphere": {"family": "primitives", "at": "centre", "about": "a ball: r"},
    "hull": {"family": "structures", "at": "the hull's own origin: x as given, y = bottom shell 0, z = centre line",
             "subs_from": ["spaces"], "about": "a hull section: double bottom, spaces between bulkheads, ghost walls, frames"},
    "deck_plate": {"family": "structures", "at": "deck top at the ship's side (z = 0 is the side, inboard is -z)",
                   "about": "a piece of steel deck and ship's side plating with seams"},
    "room": {"family": "structures", "at": "floor centre", "about": "a cut-open room: floor, back and side walls, frames, the front open"},
    "enclosure": {"family": "structures", "at": "floor centre", "states": ["open"], "about": "a gas-tight steel box (TCS) whose walls fade away"},
    "panel": {"family": "structures", "at": "centre", "about": "a see-through wall"},
    "accommodation": {"family": "structures", "at": "base centre", "about": "a deckhouse with window rows and a wheelhouse"},
    "ship_hull": {"family": "structures", "at": "the keel at the hull's middle: x along the ship (bow +x), y = keel 0, z = centre line",
                  "about": "a merchant-ship hull: raked bow with a bulb, transom stern, sheer, bilge radius, boot-top, main deck, accommodation aft"},
    "moss_tank": {"family": "tanks", "at": "the tank's axis on the deck line", "about": "a Moss spherical tank as seen on deck: the dome half sunk into the hull, skirt ring, dome on top"},
    "compressor_house": {"family": "equipment", "at": "base centre", "about": "the cargo compressor room on deck: a deckhouse with louvres, door, air intake and exhaust trunk"},
    "airlock": {"family": "structures", "at": "the floor's centre", "subs": ["outer_door", "inner_door", "panel_out", "panel_in"], "states": ["outer", "inner", "alarm"],
                "about": "a ship's air lock, cut open: two steel self-closing doors with closers and sills between the weather deck and a gas-safe space, a differential-pressure gauge and alarm panel outside each door"},
    "deckhouse_front": {"family": "structures", "at": "the base's centre", "subs": ["front", "doors", "intake", "vent"], "states": ["closed"],
                        "about": "a gas tanker's accommodation front (cargo area at +x): fixed windows and no doors on the forward bulkhead, side doors set back from it, an air intake with its closing flap, a vent outlet"},
    "tank_system": {"family": "tanks", "at": "the keel on the centre line", "subs": ["hull", "insulation", "barrier", "membrane", "tank", "supports", "liquid"],
                    "about": "a cross-section of a gas carrier's hold cut through hull and insulation: membrane, semi-membrane, independent or integral tank - what carries the load"},
    "pilot_relief_valve": {"family": "safety", "at": "the inlet flange's underside", "states": ["open"],
                           "about": "a pilot-operated tank relief valve, cut open: main valve, seat, piston under the dome, pilot with spring and setter cap, sensing and dome lines"},
    "fusible_plug": {"family": "safety", "at": "the plug's seat on the wall", "states": ["melt"],
                     "about": "a fusible plug of an ESD fire loop, cut open: hex head, taper thread, tapered fusible core, the loop's air line (true size: draw it with scale)"},
    "extinguisher": {"family": "safety", "at": "the foot", "states": ["use"],
                     "about": "a portable extinguisher (powder / co2 / foam), cut open: shell, fill, dip tube, valve head, lever and pin, hose, nozzle or horn, gauge"},
    "scupper_plug": {"family": "safety", "at": "the opening's centre in the deck's top", "states": ["shut"],
                     "about": "a deck scupper: the opening, the pipe led overboard, the spill coaming and the plug on its chain (seated or lifted)"},
    "tank_internals": {"family": "tanks", "at": "the dome's centre line on the tank's crown", "subs": ["dome", "column", "sample", "temp", "spray", "stripping", "puddle", "sump"],
                       "about": "a cargo tank's dome with its internals, cut open: pump column, sample and temperature tubes, spray line and header, stripping line, puddle-heat coil, pump sump"},
    "water_spray_system": {"family": "safety", "at": "the header's centre on the deck", "states": ["on"],
                           "about": "a fixed water spray: a header with nozzles over a manifold (line) or a tank dome (ring), the deluge valve and the spray"},
    "cargo_control_room": {"family": "equipment", "at": "the floor's centre", "subs": ["mimic", "console", "esd"], "states": ["alarm"],
                           "about": "the cargo control room: mimic panel, cargo and valve consoles with screens and chairs, the ESD panel, the fire and gas cabinet, door"},
    "inert_gas_generator": {"family": "equipment", "at": "the unit's base centre", "subs": ["scrubber", "burner", "seal", "blower", "cooler", "analyser", "compressor", "towers", "receiver", "dewpoint"], "states": ["on"],
                            "about": "the flue-gas inert gas generator, scrubber cut open: burner, combustion chamber, sprayers, demister, water seal, blower, cooler / dryer, check valves, oxygen analyser (kind dry_air: the dry-air plant)"},
    "esd_shore_link": {"family": "equipment", "at": "the ship box's foot", "subs": ["ship_box", "shore_box", "cable", "hose", "pendant"], "states": ["trip"],
                       "about": "the ship-shore ESD link: junction boxes on both sides, the electric umbilical, the pneumatic hose and the hand pendant"},
    "foam_system": {"family": "safety", "at": "the foam tank's base centre", "subs": ["tank", "pump", "proportioner", "monitor", "applicator"], "states": ["on"],
                    "about": "a deck foam system: concentrate tank (cut open), pump, proportioner (venturi cut open), deck foam monitor on its tower, applicator on a rack"},
    "deepwell_pump": {"family": "machinery", "at": "the tank top's centre, y = 0", "subs": ["motor", "head", "column", "shaft", "pump"], "states": ["on"],
                      "about": "a deepwell cargo pump in its tank, cut open: motor, gland head, discharge column with line shaft and bearings, three-stage pump and suction bell in the sump"},
    "eductor": {"family": "machinery", "at": "the driving inlet's axis, x along the flow", "subs": ["nozzle", "suction", "throat", "diffuser"],
                "about": "an eductor (jet pump) cut open: driving nozzle, suction chamber and branch, mixing throat, diffuser"},
    "shell_tube_heater": {"family": "machinery", "at": "the axis's centre, along x", "subs": ["shell", "channel", "return", "tubes", "baffles"],
                          "about": "a shell-and-tube cargo heater cut open: tube bundle between tube sheets, baffles, steam inlet and condensate outlet, channel head with cargo nozzles and pass partition"},
    "reliquefaction_plant": {"family": "machinery", "at": "the skid's centre on the floor", "subs": ["compressor", "cooler", "condenser", "receiver"],
                             "about": "a reliquefaction plant on its skid: boil-off compressor with motor, intercooler, lagged condenser, receiver, expansion valve, lines, platform and handrails"},
    "recip_compressor": {"family": "machinery", "at": "the crankcase's floor centre, shaft along x", "subs": ["crankcase", "pistons"], "states": ["on"],
                         "about": "a reciprocating oil-free boil-off compressor cut open: crankcase, crankshaft, crossheads, two stages with pistons, rods, rings and valves in the heads; runs when on"},
    "screw_compressor": {"family": "machinery", "at": "the casing's floor centre, rotors along x", "subs": ["casing", "male", "female", "drive", "oil"], "states": ["on"],
                         "about": "a twin-screw compressor cut open: male and female rotors meshing in the casing, suction and discharge ports, slide valve, motor, oil sump; turns when on"},
    "vacuum_relief_valve": {"family": "safety", "at": "the flange's underside", "states": ["open"],
                            "about": "a vacuum relief valve on a tank's vent line, cut open: flange, body and seat, spring-loaded disc that opens inward, flame screen and weather hood"},
    "level_switch_set": {"family": "safety", "at": "the tank top's centre", "subs": ["gauge", "high", "overfill"], "states": ["level"],
                         "about": "the tank level instruments in a cut-away tank: float gauge, independent high-level alarm switch and independent overfill sensor; the liquid rises with level"},
    "oxygen_meter": {"family": "instruments", "at": "the floor under the body's centre (drawn 10 times real size)", "subs": ["body", "display", "sensor", "hose"], "states": ["reading", "alarm"],
                     "about": "a portable oxygen analyser: rubber-booted body, sensor head, display with the % O2 reading, low-oxygen lamps, sample hose and probe on the deck"},
    "explosimeter": {"family": "instruments", "at": "the floor under the body's centre (drawn 10 times real size)", "subs": ["body", "head", "display", "bulb", "line"], "states": ["reading", "alarm", "squeeze"],
                     "about": "a portable catalytic explosimeter: face plate with the % LEL reading, sensor head with flame-arrester cap, aspirator bulb in the sample line, probe"},
    "multigas_detector": {"family": "instruments", "at": "the floor under the body's centre (drawn 10 times real size)", "subs": ["body", "display", "leds", "inlet", "clip"], "states": ["reading", "alarm"],
                          "about": "a personal four-gas detector: display with O2, LEL, H2S and CO, red alarm lamps, gas inlet slots, buttons and the clip on the back"},
    "tankscope": {"family": "instruments", "at": "the floor under the case's centre (drawn 10 times real size)", "subs": ["case", "display", "pump", "line"], "states": ["reading", "on"],
                  "about": "a portable infrared hydrocarbon meter for an inert atmosphere: display with % vol and bar, keys, handle, pump bay with the pump, long sample line with filter and weighted probe"},
    "gas_detection_panel": {"family": "instruments", "at": "the floor under the cabinet's centre (true size)", "subs": ["display", "lamps", "selector", "pump", "lines"], "states": ["point", "alarm"],
                            "about": "the fixed gas detection cabinet: display, sample-point lamps, ALARM and FAULT lamps, point selector, service bay with pump, sensor, solenoid valves and flame arresters, eight sample lines to their points"},
    "detector_tube_set": {"family": "instruments", "at": "the floor under the carton's centre (drawn 10 times real size)", "subs": ["box", "label", "tubes", "pump", "tube"], "states": ["squeeze", "stain"],
                          "about": "a box of gas detector tubes with its label and expiry date, ten glass tubes inside, and the hand bellows pump with one tube fitted, its printed scale and the stain along it"},
    "worker": {"family": "equipment", "at": "between the feet (true size, h 1.8)",
               "about": "a crew member: boiler suit with reflective tape, boots, gloves, hard hat; pose stand, reach or kneel; tool radio; gear scba"},
    "scba_wearer": {"family": "safety", "at": "between the feet (true size)", "subs": ["mask", "set", "gauge"],
                    "about": "a crew member in breathing apparatus: full-face mask with demand valve, back plate with the cylinder valve down, straps, belt, chest gauge"},
    "cargo_manifold": {"family": "piping", "at": "the deck under the middle line's flange, ship's side +z", "subs": ["liquid", "vapour", "valves", "gauges", "flanges", "tray"], "states": ["shut", "blank"],
                       "about": "a gas carrier's cargo manifold: liquid and vapour lines from their headers, manifold valves with actuators, gauges, ochre bands, reducer spools, presentation flanges with blanks, drip tray, rail"},
    "dew_point_meter": {"family": "instruments", "at": "the floor under the body's centre (drawn 10 times real size)", "subs": ["body", "display", "cell", "flowmeter", "hose"], "states": ["reading", "flow"],
                        "about": "a portable dew-point meter: display in degrees C, keys, stainless sample cell, flow meter with its float, sample hose with quick coupling"},
    "jet_flame": {"family": "effects", "at": "the deck under the open flange", "subs": ["line", "flame"], "states": ["on"],
                  "about": "a jet fire from the open flange of a pressurised line on its supports: a long teardrop, white-yellow core, orange body, red-orange tip; bends with bend"},
    "oxygen_resuscitator": {"family": "safety", "at": "the floor under the case's centre (true size)", "subs": ["case", "cylinder", "regulator", "bag", "mask", "airways"], "states": ["open", "flow"],
                            "about": "a ship's oxygen resuscitator open in its case: medical oxygen cylinder, regulator with contents gauge, bag-valve, mask, reservoir, airways"},
    "tank_c_section": {"family": "tanks", "at": "the floor under the tank's centre", "subs": ["shell", "insulation", "saddles", "dome", "liquid", "pump"], "states": ["level"],
                       "about": "an independent type C tank with a window cut in its side: shell thickness, insulation cut back, liquid at its level, pump column, dome, saddles with chocks; opaque"},
    "pressure_gauge": {"family": "instruments", "at": "the floor under the gauge (true size; scale it up)", "subs": ["dial", "valve", "line"], "states": ["reading"],
                       "about": "a Bourdon-tube pressure gauge: dial 0 to max bar with high and low set-point arcs, pointer, needle valve, siphon, on a supported line"},
    "loading_arm": {"family": "structures", "at": "the jetty deck under the riser; reach along +x", "subs": ["riser", "inboard", "outboard", "counterweight", "coupler"],
                    "about": "a marine loading arm: riser, base swivel, inboard arm with tail beam and counterweight, pantograph, outboard arm, triple swivel, ERC and QCDC coupler"},
    "sea_surface": {"family": "structures", "at": "the mean water level's centre", "subs": ["slick"],
                    "about": "open water with a low swell; slick lays an oil or chemical slick with its sheen"},
    "jetty": {"family": "structures", "at": "the deck's top at its centre; face +z", "subs": ["deck", "fenders", "hooks", "pipes"],
              "about": "a gas jetty head: concrete deck on piles, cone fenders with panels, quick-release hooks and bollards, pipe rack with cargo lines, rail"},
    "fire_monitor": {"family": "safety", "at": "the base's centre", "subs": ["base", "monitor", "jet"], "states": ["on"],
                     "about": "a fire monitor on a deck pedestal (kind post) or a jetty lattice tower (kind tower); throws a water jet when on"},
    "hydrant_station": {"family": "safety", "at": "the deck under the hydrant", "subs": ["main", "hydrant", "box", "hose", "nozzle"], "states": ["open"],
                        "about": "a deck fire hydrant on the fire main with handwheel and coupling, and the hose box with the flaked hose and the nozzle"},
    "eyewash_shower": {"family": "safety", "at": "the platform's centre", "subs": ["shower", "handle", "eyewash", "sign"], "states": ["on"],
                       "about": "an emergency shower and eyewash: platform, stanchion, rose with pull rod, eyewash bowl with sprays and push flag, green sign; water when on"},
    "rescue_tripod": {"family": "safety", "at": "the manhole's centre on the deck", "subs": ["hatch", "tripod", "winch", "line"],
                      "about": "a rescue tripod over an enclosed-space manhole: legs with feet and chain, head pulley, winch with crank, wire into the hole"},
    "flange_leak": {"family": "effects", "at": "the deck under the joint", "subs": ["line", "flange", "drips", "tray"], "states": ["on"],
                    "about": "a leaking flange joint: liquid drips into the drip tray and pools (kind liquid), or frost and white vapour (kind gas)"},
    "lifeboat": {"family": "safety", "at": "the deck under the boat's middle; ship's side +z", "subs": ["boat", "davit", "falls", "hooks"],
                 "about": "a totally enclosed lifeboat in its davit: orange canopy, hull with fendering, windows, hatch, release hooks, davit arms, falls, winch"},
    "boiler_gcu": {"family": "machinery", "at": "the base centre", "subs": ["chamber", "burner", "air", "drums", "tubes", "firing"], "states": ["on"],
                   "about": "a gas combustion unit (kind gcu) or an auxiliary boiler (kind boiler) that burns the boil-off, cut open: burner, lined chamber with flame, air, stack; boiler: drums, tube bank, firing front"},
    "spectacle_blind": {"family": "piping", "at": "the pipe axis at the plate's centre, pipe along x", "states": ["shut"],
                        "about": "a spectacle blind between two pipe flanges: the figure-eight plate with one ring end and one disc end, slid to open or blank the line"},
    "vent_snuffer": {"family": "safety", "at": "the riser's foot", "subs": ["riser", "ring", "valve", "bank"], "states": ["snuff"],
                     "about": "the nitrogen snuffer of a vent riser, cut open at the injection ring: riser and hood with flame, nozzle ring, supply line, quick-opening valve, nitrogen bottle bank"},
    "dcp_installation": {"family": "safety", "at": "the vessel's base centre", "subs": ["vessel", "bottles", "monitor", "hose"], "states": ["on"],
                         "about": "a fixed dry chemical powder installation: powder vessel cut open, nitrogen bottles, discharge line, deck monitor on its post and a hose station"},
    "tank_c": {"family": "tanks", "at": "axis centre", "subs": ["liquid"],
               "about": "IMO type C: cylinder, dished ends, rings, saddles; cut open, liquid level, insulation"},
    "tank_sphere": {"family": "tanks", "at": "centre", "subs": ["liquid"], "about": "a spherical (Moss) tank on its skirt; cut open, liquid, insulation"},
    "tank_prism": {"family": "tanks", "at": "centre", "subs": ["liquid"], "subs_from": ["layers"],
                   "about": "prismatic / membrane tank: chamfered section, the layers of insulation and barriers seen at the cut"},
    "pipe": {"family": "piping", "at": "the path's origin", "about": "a pipe run through points: bends, flanges, ID bands"},
    "pipe_dw": {"family": "piping", "at": "the pipe's middle", "subs": ["inner", "annulus", "outer"], "states": ["cut"],
                "about": "a double-walled gas pipe: yellow inner pipe, see-through outer pipe, the annulus; cut open"},
    "valve": {"family": "piping", "at": "on the pipe axis", "states": ["shut", "open"], "about": "a valve: body, flanges, bonnet, handwheel or actuator; or a relief valve whose bonnet lifts"},
    "arrow": {"family": "measures", "at": "origin of a and b", "states": ["on"], "about": "one arrow a -> b, shaft and head (the wind's way)"},
    "flange": {"family": "piping", "at": "on the pipe axis", "about": "a flange pair with a gasket and bolts"},
    "coupling": {"family": "piping", "at": "on the pipe axis", "about": "a dry-disconnect or breakaway coupling"},
    "hose": {"family": "piping", "at": "the path's origin", "about": "a hose through points"},
    "vent_mast": {"family": "piping", "at": "base", "about": "a vent mast with hood, flanges, bands and stays"},
    "vessel": {"family": "equipment", "at": "axis centre", "about": "a horizontal vessel on legs (vaporiser, heater)"},
    "cabinet": {"family": "equipment", "at": "base centre", "about": "a cabinet (gas valve unit, panel)"},
    "engine": {"family": "equipment", "at": "base centre", "about": "a dual-fuel engine: block, heads, turbocharger, exhaust"},
    "pump": {"family": "equipment", "at": "base centre", "about": "a pump: casing, motor, base"},
    "drip_tray": {"family": "equipment", "at": "base centre", "about": "a stainless drip tray on insulating pads"},
    "esd_button": {"family": "equipment", "at": "base", "about": "an emergency shutdown push button on a yellow post"},
    "detector": {"family": "equipment", "at": "where it is fixed", "states": ["alarm"], "about": "a gas detector head; its lamp lights in alarm"},
    "person": {"family": "equipment", "at": "between the feet", "about": "a person for scale"},
    "air_intake": {"family": "equipment", "at": "centre", "about": "an air intake with louvres"},
    "dimension": {"family": "measures", "at": "origin of a and b", "states": ["on"], "about": "a measured line with arrow heads and its value"},
    "limit_box": {"family": "measures", "at": "origin of min and max", "about": "a dashed amber box and faint planes: where a thing must stay"},
    "zone": {"family": "measures", "at": "centre", "states": ["on"], "about": "a hazardous zone volume (0 red, 1 amber, 2 yellow)"},
    "gas": {"family": "effects", "at": "the leak", "states": ["on"], "about": "a gas cloud that rises, sinks, spreads or vents as a plume"},
    "flow": {"family": "effects", "at": "the path's origin", "states": ["on"], "about": "arrows that run along a path"}
  } /* @@END@@ */;
  each(CATALOG, function (v, n) { PART_INFO[n] = v; });

  var define = KIT3D.define;
  /* the part's material: its own palette name, or the spec's "mat" / "color" */
  function M(k, p, dflt, extra) {
    var n = p.mat || dflt;
    if (!n && !p.color) { return null; }               /* the part's own material follows (M(...) || its own) */
    if (p.color) { var b = PAL[n] || ['#888888', 0.5, 0.2]; n = { color: p.color, rough: b[1], metal: b[2] }; }
    return k.mat(n, extra);
  }
  function tint(t, dflt) { return TINT[t] || t || dflt; }
  function mix(hex, to, a) { var c = new T.Color(hex); c.lerp(new T.Color(to), a); return '#' + c.getHexString(); }
  function seeded(s) { var seed = s || 1; return function () { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; }; }
  function hashId(id) { var h = 7, i; for (i = 0; i < String(id).length; i++) { h = (h * 31 + String(id).charCodeAt(i)) % 100003; } return h + 1; }
  /* the sub-part id a part makes: the spec's "subs": {"inner": "x"}, else "<id>_inner" */
  function subId(k, p, name) { return (p.subs && p.subs[name]) || (k.cur ? k.cur.id : p.id) + '_' + name; }
  function rectX(x, y0, y1, z0, z1) { return [x, y0, z0, x, y0, z1, x, y0, z1, x, y1, z1, x, y1, z1, x, y1, z0, x, y1, z0, x, y0, z0]; }

  /* -------------------------------------------------------------------- primitives */
  define('box', function (k, p) {
    var s = v3(p.size, [1, 1, 1]);
    k.box(s[0], s[1], s[2], M(k, p, 'steel', p.opacity != null ? { opacity: p.opacity } : null), 0, 0, 0);
    k.anchor('label', [0, s[1] / 2, 0]);
  });
  define('cylinder', function (k, p) {
    var r = num(p.r, 0.5), len = num(p.len, 1), ax = p.axis || 'y';
    k.cyl(ax, r, len, M(k, p, 'steel', p.opacity != null ? { opacity: p.opacity } : null), 0, 0, 0, { open: !!p.open, seg: 40 });
    k.anchor('label', [0, ax === 'y' ? len / 2 : r, 0]);
  });
  define('sphere', function (k, p) {
    var r = num(p.r, 0.5);
    k.ball(r, M(k, p, 'steel', p.opacity != null ? { opacity: p.opacity } : null), 0, 0, 0, { seg: 32 });
    k.anchor('label', [0, r, 0]);
  });

  /* -------------------------------------------------------------------- structures */
  /* a hull section (IGF M01, M02): the double bottom, spaces between bulkheads - each a sub-part with its tinted floor and
     far wall - see-through bulkheads (one may have a round opening for a tank), ghost side walls, frame lines.
     x: [from, to]; half (half breadth); bottom (0), floor (top of the double bottom), top (main deck);
     spaces [{id, x: [a, b], tint, floor, wall}]; bulkheads [{x, hole: [y, r], opacity}]; near / far / ends: wall
     opacities; ribs (spacing on the far side); bottom_id / side_id: the double bottom / far side as sub-parts */
  /* 2.72.0 - "on": "<hull>.deck" | ".floor" | ".bottom" (or "<deck_plate>.deck"): the part's height is that level's, as in the
     2D kit - a vent mast's foot, a drip tray, an ESD button, an air intake stand on the deck, never at a guessed y inside
     the hull. The part's x and z stay its own. check_kit3d.py fails a deck part below the deck (the same numbers) */
  function deckLevel(h, lvl) {
    var bot = num(h.bottom, 0), fl = num(h.floor, bot + 1.2), top = num(h.top, fl + 9), y0 = (h.at || [0, 0, 0])[1] || 0;
    if (h.type === 'deck_plate') return y0;
    if (h.type === 'ship_hull') { return y0 + (lvl === 'deck' ? shipDims(h).D : 0); }
    return y0 + (lvl === 'floor' ? fl : lvl === 'bottom' ? bot : top);
  }
  function deckRelation(list, p, S) {
    var m = typeof p.on === 'string' && /^([\w-]+)\.(deck|floor|bottom)$/.exec(p.on);
    if (!m) return p;
    var h = list.filter(function (q) { return q && q.id === m[1] && (q.type === 'hull' || q.type === 'deck_plate' || q.type === 'ship_hull'); })[0];
    if (!h) { S.warn('part "' + (p.id || p.type) + '" is "on" ' + p.on + ' - there is no hull or deck_plate ' + m[1]); return p; }
    var q = {}, a = (p.at || [0, 0, 0]).slice();
    for (var key in p) q[key] = p[key];
    a[1] = deckLevel(h, m[2]) + num(p.gap, 0);
    q.at = a;
    return q;
  }
  define('hull', function (k, p) {
    var x = p.x || [-10, 10], x0 = x[0], x1 = x[1], hz = num(p.half, num(p.breadth, 12) / 2), bot = num(p.bottom, 0);
    var fl = num(p.floor, bot + 1.2), top = num(p.top, fl + 9), self = k.cur, edge = '#41566b', i;
    function back() { k.cur = self; }
    if (p.bottom_id) { k.sub(p.bottom_id, { pick: true }); }
    k.box(x1 - x0, fl - bot, 2 * hz, k.mat('hull'), (x0 + x1) / 2, (bot + fl) / 2, 0, { cast: false });
    back();
    var sp = p.spaces && p.spaces.length ? p.spaces : [{ x: [x0, x1], tint: 'grey' }], bounds = [];
    sp.forEach(function (s) {
      var a = s.x[0], b = s.x[1], t = tint(s.tint, TINT.grey), mid = (a + b) / 2;
      if (s.id) { k.sub(s.id, { pick: true, name: s.name || '' }); } else { back(); }
      k.box(b - a, 0.1, 2 * hz, k.mat({ color: s.floor || mix(t, '#ffffff', 0.55), rough: 0.85, metal: 0 }), mid, fl + 0.05, 0, { cast: false });
      if (!p.side_id) { k.add(new T.PlaneGeometry(b - a, top - fl), k.basic(t, num(s.wall, 0.26)), mid, (top + fl) / 2, -hz, { order: 1 }); }
      k.anchor('label', [mid, top, 0]);
      back();
      if (a > x0 + 1e-3 && bounds.indexOf(a) < 0) { bounds.push(a); }
      if (b < x1 - 1e-3 && bounds.indexOf(b) < 0) { bounds.push(b); }
    });
    if (p.side_id) {
      k.sub(p.side_id, { pick: true });
      k.add(new T.PlaneGeometry(x1 - x0, top - fl), k.basic(TINT.grey, num(p.far, 0.24)), (x0 + x1) / 2, (top + fl) / 2, -hz, { order: 1 });
      k.anchor('label', [(x0 + x1) / 2, (fl + top) / 2, -hz]);
      back();
    }
    if (p.near) { k.add(new T.PlaneGeometry(x1 - x0, top - fl), k.basic(TINT.grey, p.near), (x0 + x1) / 2, (top + fl) / 2, hz, { order: 1, noPick: true }); }
    var bh = bounds.map(function (bx) { return { x: bx, opacity: 0.16 }; });
    bh.push({ x: x0, opacity: num(p.ends, 0.1) }, { x: x1, opacity: num(p.ends, 0.1) });
    (p.bulkheads || []).forEach(function (o) {
      var f = null;
      bh.forEach(function (b0) { if (Math.abs(b0.x - o.x) < 0.01) { f = b0; } });
      if (f) { each(o, function (v, n) { f[n] = v; }); } else { bh.push(o); }
    });
    bh.forEach(function (b0) {
      var sh = new T.Shape();
      sh.moveTo(-hz, fl); sh.lineTo(hz, fl); sh.lineTo(hz, top); sh.lineTo(-hz, top); sh.lineTo(-hz, fl);
      if (b0.hole) { var h = new T.Path(); h.absarc(0, b0.hole[0], b0.hole[1] + 0.02, 0, Math.PI * 2, true); sh.holes.push(h); }
      var g = new T.ShapeGeometry(sh, 48);
      g.rotateY(Math.PI / 2);
      k.add(g, k.basic('#c3ced9', num(b0.opacity, 0.16)), b0.x, 0, 0, { order: 1, noPick: true });
    });
    var ln = k.boxEdges(x0, x1, bot, top, -hz, hz);
    bounds.forEach(function (bx) { ln = ln.concat(rectX(bx, fl, top, -hz, hz)); });
    if (p.ribs) {
      for (i = x0 + p.ribs; i < x1 - 0.5; i += p.ribs) { ln.push(i, fl, -hz, i, top, -hz); }
      ln.push(x0, fl, -hz, x1, fl, -hz, x0, fl, hz, x1, fl, hz);
    }
    k.lines(ln, edge);
    k.anchor('label', [(x0 + x1) / 2, top, 0]);
  });

  /* a piece of steel deck at the ship's side (IGF M03): the deck top is y = 0, the ship's side is the plane z = 0,
     inboard is -z. size [along x, inboard depth]; side: how far the side plating goes down (3.2); seams (spacing) */
  define('deck_plate', function (k, p) {
    var s = p.size || [6, 5], w0 = s[0], dz = s[1], t = num(p.thick, 0.3), sd = num(p.side, 3.2), sm = num(p.seams, 2.2), lp = [], v;
    k.box(w0, t, dz, M(k, p, 'deck'), 0, -t / 2, -dz / 2, { cast: false });
    if (sd > 0) { k.box(w0, sd, 0.14, k.mat('side'), 0, -sd / 2, -0.07, { cast: false }); }
    for (v = -w0 / 2 + sm / 2; v < w0 / 2 - 0.3; v += sm) { lp.push(v, 0.002, -dz, v, 0.002, 0); if (sd > 0) { lp.push(v, 0, 0.002, v, -sd, 0.002); } }
    for (v = -sm * 0.8; v > -dz; v -= sm * 0.8) { lp.push(-w0 / 2, 0.002, v, w0 / 2, 0.002, v); }
    for (v = -1.5; sd > 0 && v > -sd + 0.3; v -= 1.5) { lp.push(-w0 / 2, v, 0.002, w0 / 2, v, 0.002); }
    k.lines(lp, '#33424f');
    k.cyl('x', 0.06, w0, k.mat({ color: '#4a5764', rough: 0.6, metal: 0.4 }), 0, 0.02, 0.02, { seg: 12, cast: false });
    if (p.rail) {
      var rm = k.mat({ color: '#d6b13a', rough: 0.5, metal: 0.3 });
      k.cyl('x', 0.03, w0, rm, 0, 1.0, -0.05, { seg: 8 }); k.cyl('x', 0.025, w0, rm, 0, 0.5, -0.05, { seg: 8 });
      for (v = -w0 / 2 + 0.2; v <= w0 / 2; v += 1.5) { k.cyl('y', 0.03, 1.0, rm, v, 0.5, -0.05, { seg: 8 }); }
    }
    k.anchor('label', [0, 0, -dz * 0.6]);
  });

  /* a cut-open room (IGF M04, M05, M09): floor plates, back and side walls with frames, the front left open with light
     cut-edge strips. size [w, h, d]; at = the floor's centre. roof: true; glass: ["right", "roof"] see-through sides;
     frames: spacing (0.6); open: "front" (default) or "front+right" ... */
  define('room', function (k, p) {
    var s = p.size || [6, 3, 4], W = s[0], H = s[1], D = s[2], t = 0.08, wall = M(k, p, 'wall'), glass = p.glass || [];
    var open = p.open || 'front', fr = num(p.frames, 0.6), x, lp = [];
    function see(side) { return glass.indexOf(side) >= 0; }
    function ghost() { return k.basic('#cfe2ee', 0.16); }
    var fm0 = k.mat('floor_dark'), ho = p.hole;          /* hole [x0, z0, x1, z1]: a bilge well's opening in the floor */
    if (ho) {
      k.box(ho[0] + W / 2, 0.06, D, fm0, (-W / 2 + ho[0]) / 2, -0.03, 0, { cast: false });
      k.box(W / 2 - ho[2], 0.06, D, fm0, (ho[2] + W / 2) / 2, -0.03, 0, { cast: false });
      k.box(ho[2] - ho[0], 0.06, ho[1] + D / 2, fm0, (ho[0] + ho[2]) / 2, -0.03, (-D / 2 + ho[1]) / 2, { cast: false });
      k.box(ho[2] - ho[0], 0.06, D / 2 - ho[3], fm0, (ho[0] + ho[2]) / 2, -0.03, (ho[3] + D / 2) / 2, { cast: false });
    } else { k.box(W, 0.06, D, fm0, 0, -0.03, 0, { cast: false }); }
    for (x = -W / 2 + 1.2; x < W / 2; x += 1.2) { lp.push(x, 0.002, -D / 2, x, 0.002, D / 2); }
    k.lines(lp, '#33424f');
    k.box(W, H, t, see('back') ? ghost() : wall, 0, H / 2, -D / 2 - t / 2, { cast: false });
    if (open.indexOf('left') < 0) { k.box(t, H, D, see('left') ? ghost() : wall, -W / 2 - t / 2, H / 2, 0, { cast: false }); }
    if (open.indexOf('right') < 0) { k.box(t, H, D, see('right') ? ghost() : wall, W / 2 + t / 2, H / 2, 0, { cast: false }); }
    if (p.roof) { k.box(W, t, D, see('roof') ? ghost() : wall, 0, H + t / 2, 0, { cast: false }); }
    if (fr > 0) {
      var fm = k.mat('frame'), list = [];
      for (x = -W / 2 + fr; x < W / 2 - 0.1; x += fr) { list.push([x, H / 2, -D / 2 + 0.06]); }
      if (list.length) { k.many(new T.BoxGeometry(0.06, H, 0.12), fm, list); }
    }
    var trim = k.mat('trim');
    k.box(W + 2 * t, 0.06, 0.06, trim, 0, 0, D / 2);
    if (open.indexOf('left') < 0) { k.box(0.06, H, 0.06, trim, -W / 2 - t / 2, H / 2, D / 2); }
    if (open.indexOf('right') < 0) { k.box(0.06, H, 0.06, trim, W / 2 + t / 2, H / 2, D / 2); }
    k.anchor('label', [0, H, -D / 2]);
  });

  /* a gas-tight steel box standing on what it covers (IGF M02's tank connection space): its five walls fade away with
     the state "<id>.open" (0..1) to show what is inside. size [w, h, d]; at = floor centre; wall (0.25); floor: true */
  define('enclosure', function (k, p) {
    var s = p.size || [4, 3, 4], W = s[0], H = s[1], D = s[2], t = num(p.wall, 0.25), walls = [];
    var m = M(k, p, null);
    if (!p.mat && !p.color) { m = k.mat({ color: '#d8b05a', rough: 0.5, metal: 0.3 }); }
    m.transparent = true; m.depthWrite = true; m.userData.o0 = 1;
    walls.push(k.box(t, H, D, m, -W / 2, H / 2, 0, { keep: true, cast: false }), k.box(t, H, D, m, W / 2, H / 2, 0, { keep: true, cast: false }),
      k.box(W, H, t, m, 0, H / 2, -D / 2, { keep: true, cast: false }), k.box(W, H, t, m, 0, H / 2, D / 2, { keep: true, cast: false }),
      k.box(W + t, t, D + t, m, 0, H, 0, { keep: true, cast: false }));
    if (p.floor) { walls.push(k.box(W, t, D, m, 0, 0, 0, { keep: true, cast: false })); }
    var e1 = k.lines(k.boxEdges(-W / 2, W / 2, 0, H, -D / 2, D / 2), '#7a5410');
    var e2 = k.lines(k.boxEdges(-W / 2 - 0.1, W / 2 + 0.1, 0, H + 0.1, -D / 2 - 0.1, D / 2 + 0.1), '#f7d58a', { order: 5 });
    var o1 = num(p.open_opacity, 0);                    /* open_opacity: open, the walls stay as glass (0.15) - still a space */
    k.state(k.cur.id + '.open', 0, function (a) {
      m.opacity = 1 - a * (1 - o1);
      m.depthWrite = a < 0.02;
      walls.forEach(function (x) { x.visible = o1 > 0 || a < 0.995; });
      e1.visible = a < 0.5;
      e2.visible = p.keep_frame || a < 0.98;           /* keep_frame: its light outline stays, so the space is still seen */
    });
    k.anchor('label', [0, H + t / 2, 0]);
  });

  /* a see-through wall, size [w, h] in the x-y plane (turn it with "rot") */
  define('panel', function (k, p) {
    var s = p.size || [4, 3];
    k.add(new T.PlaneGeometry(s[0], s[1]), k.basic(tint(p.tint, TINT.grey), num(p.opacity, 0.2)), 0, 0, 0, { order: 1 });
    k.anchor('label', [0, s[1] / 2, 0]);
  });

  /* a deckhouse (IGF M15): a block with rows of windows, a wheelhouse on top. size [w, h, d]; decks (rows) */
  define('accommodation', function (k, p) {
    var s = p.size || [10, 9, 8], W = s[0], H = s[1], D = s[2], n = num(p.decks, 3), i, j, win = [], dh = H / (n + 0.6);
    var body = M(k, p, 'accommodation');
    k.box(W, H, D, body, 0, H / 2, 0);
    k.box(W * 0.55, dh * 0.9, D * 0.7, body, -W * 0.1, H + dh * 0.45, 0);
    var lp = [];
    for (i = 1; i <= n; i++) { lp.push(-W / 2, i * dh, D / 2 + 0.01, W / 2, i * dh, D / 2 + 0.01); }
    k.lines(lp, '#9aa6b1');
    for (i = 0; i < n; i++) {
      for (j = -W / 2 + 0.9; j < W / 2 - 0.5; j += 1.4) { win.push([j, i * dh + dh * 0.55, D / 2 + 0.02]); }
    }
    for (j = -W * 0.32; j < W * 0.15; j += 0.9) { win.push([j, H + dh * 0.5, D * 0.35 + 0.02]); }
    if (win.length) { k.many(new T.BoxGeometry(0.8, dh * 0.38, 0.04), k.mat('window'), win, { cast: false }); }
    k.anchor('label', [0, H + dh * 0.9, 0]);
  });

  /* a merchant-ship hull seen from outside (the cargo ship slides): raked bow with a bulb, transom stern, sheer, flat bottom
     with a bilge radius, boot-top band, main deck, the accommodation block aft. at = the keel at the hull's middle: x along
     the ship (the bow at +x), y = 0 the keel, z = 0 the centre line. len (overall), beam (len / 6.5), depth (beam * 0.6, the
     deck at the side amidships - "on": "H.deck" stands a part there), draft (depth * 0.46), rake (the stem's lean, depth *
     0.5), sheer (bow rise, len * 0.012), bulb (true), bilge (radius, beam * 0.06); colours hull / boot / bottom / deck (a
     palette name or #hex); acc (false: none) with acc_x (the block's centre, default aft), acc_len / acc_beam / acc_h /
     acc_decks, funnel (true). The kit's proportions are those of the 125 000 m3 spherical-tank LNG carrier of the course's
     sources (PARTS.md). */
  function sstep(a, b, x) { var t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
  function shipDims(p) {
    var L = num(p.len, 200), B = num(p.beam, L / 6.5), D = num(p.depth, B * 0.6);
    return { L: L, B: B, D: D, T: num(p.draft, D * 0.46), rake: num(p.rake, D * 0.5), sheer: num(p.sheer, L * 0.012) };
  }
  function shipColor(v, dflt) { return typeof v === 'string' && v.charAt(0) === '#' ? { color: v, rough: 0.6, metal: 0.2 } : (v || dflt); }
  /* a surface through rows of points pts[row][station] (a 3-number array each), triangles as an indexed mesh */
  function loft(pts) {
    var nr = pts.length, ns = pts[0].length, pos = [], idx = [], i, j;
    for (j = 0; j < nr; j++) { for (i = 0; i < ns; i++) { pos.push(pts[j][i][0], pts[j][i][1], pts[j][i][2]); } }
    for (j = 0; j < nr - 1; j++) {
      for (i = 0; i < ns - 1; i++) {
        var a = j * ns + i, b = a + 1, c = a + ns + 1, d = a + ns;
        idx.push(a, b, c, a, c, d);
      }
    }
    var g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  }
  define('ship_hull', function (k, p) {
    var d = shipDims(p), L = d.L, B = d.B, D = d.D, Dr = d.T, rake = d.rake, sb = d.sheer;
    var bt = D * 0.045, R0 = num(p.bilge, B * 0.06), rise = D * 0.24, N = 30, i, j, s;
    var mH = k.mat(shipColor(p.hull, 'hull'), { double: true }), mB = k.mat(shipColor(p.boot, { color: '#b5483a', rough: 0.6, metal: 0.2 }), { double: true });
    var mU = k.mat(shipColor(p.bottom, { color: '#7d3a32', rough: 0.7, metal: 0.2 }), { double: true });
    var mD = k.mat(shipColor(p.deck, 'deck'), { double: true });
    function ytop(u) { return D + sb * Math.pow(sstep(0.58, 1, u), 1.5); }
    function plan(u) {                                           /* the half breadth at the deck, as a fraction of beam / 2 */
      var fa = 0.74 + 0.26 * sstep(0, 0.14, u), g = clamp((u - 0.74) / 0.26, 0, 1);
      return fa * Math.pow(1 - Math.pow(g, 2.2), 0.62);
    }
    function rows(u) {                                           /* the half section from the keel's centre up to the deck edge: [w, y] */
      var Wd = B / 2 * plan(u), yt = ytop(u), bf = sstep(0.62, 1, u), fl = 0.26 * bf + 0.04 * (1 - sstep(0, 0.2, u));
      var yk = rise * Math.pow(sstep(0.8, 1, u), 1.6) + rise * 0.35 * (1 - sstep(0, 0.16, u));
      function side(y) { return Wd * (1 - fl * (1 - y / yt)); }
      var R = Math.min(R0 * (0.4 + 0.6 * plan(u)), side(yk + R0) * 0.9), out = [], t, a, yb = Math.max(Dr, yk + R + 0.05 * D);
      var Wm = side(yk + R), Wb = Math.max(0, Wm - R);
      out.push([0, yk]);
      for (t = 0; t <= 3; t++) { a = t / 3 * Math.PI / 2; out.push([Wb + R * Math.sin(a), yk + R * (1 - Math.cos(a))]); }
      out.push([side(yb), yb], [side(yb + bt), yb + bt], [side(yt), yt]);
      return out;
    }
    var st = [], nrow = 0;
    for (i = 0; i <= N; i++) {
      var u = 0.5 - 0.5 * Math.cos(Math.PI * i / N), r = rows(u), yt = ytop(u), bf = sstep(0.55, 1, u), x0 = -L / 2 + (L - rake) * u;
      nrow = r.length;
      st.push(r.map(function (q) { return [x0 + rake * bf * Math.pow(q[1] / yt, 1.3), q[1], q[0]]; }));
    }
    function band(j0, j1, mat, side, o) {                        /* rows j0..j1 of both sides */
      [1, -1].forEach(function (sg) {
        var m = [];
        for (j = j0; j <= j1; j++) { m.push(st.map(function (sec) { return [sec[j][0], sec[j][1], sg * sec[j][2]]; })); }
        if (sg < 0) { m.reverse(); }
        k.add(loft(m), mat, 0, 0, 0, o);
      });
    }
    band(0, nrow - 4, mU);                                       /* keel, bottom, bilge, up to the waterline */
    band(nrow - 4, nrow - 3, mB);                                /* the boot-top band */
    band(nrow - 3, nrow - 1, mH);                                /* the topside to the sheer line */
    var deck = [-1, 0, 1].map(function (sg) { return st.map(function (sec) { var q = sec[nrow - 1]; return [q[0], q[1], sg * q[2]]; }); });
    deck.reverse();
    k.add(loft(deck), mD, 0, 0, 0);
    /* the transom: the stern section filled flat */
    var sh = new T.Shape(), s0 = st[0], x00 = s0[0][0];
    sh.moveTo(-s0[nrow - 1][2], s0[nrow - 1][1]);
    for (j = nrow - 1; j >= 0; j--) { sh.lineTo(-s0[j][2], s0[j][1]); }
    for (j = 0; j < nrow; j++) { sh.lineTo(s0[j][2], s0[j][1]); }
    var tg = new T.ShapeGeometry(sh);
    tg.rotateY(-Math.PI / 2);
    k.add(tg, mH, x00, 0, 0);
    /* the bulb: an egg under the water, forward of the stem's foot */
    if (p.bulb !== false) {
      var rb = B * 0.085, bg = new T.SphereGeometry(rb, 18, 12), yb0 = Math.max(rb * 0.95, Dr * 0.45);
      bg.scale(2.1, 0.9, 0.85);
      k.add(bg, mU, L / 2 - rake - rb * 0.25, yb0, 0);
    }
    /* the sheer line: the deck edge, drawn light */
    var ln = [];
    for (i = 0; i < N; i++) {
      [1, -1].forEach(function (sg) { var a = st[i][nrow - 1], b = st[i + 1][nrow - 1]; ln.push(a[0], a[1] + 0.02, sg * a[2], b[0], b[1] + 0.02, sg * b[2]); });
    }
    k.lines(ln, '#e4e9ee');
    if (p.acc !== false) {
      var AL = num(p.acc_len, L * 0.085), AW = num(p.acc_beam, B * 0.7), AH = num(p.acc_h, D * 1.0), ax = p.acc_x != null ? p.acc_x : -L / 2 + AL / 2 + L * 0.03;
      k.push([ax, D, 0], 0);
      PART.accommodation(k, { size: [AL, AH, AW], decks: num(p.acc_decks, 5) });
      if (p.funnel !== false) {
        k.cyl('y', B * 0.04, D * 0.22, k.mat('trim'), -AL * 0.3, AH + D * 0.35, 0, { seg: 20 });
        k.cyl('y', B * 0.042, D * 0.05, k.mat('red'), -AL * 0.3, AH + D * 0.47, 0, { seg: 20 });
      }
      k.pop();
    }
    k.anchor('label', [0, D + 1, 0]);
    k.anchor('bow', [L / 2, D, 0]);
    k.anchor('stern', [-L / 2, D, 0]);
  });

  /* a Moss spherical tank as seen from the deck: the upper part of the sphere stands out of the hull under its weather
     cover; the skirt ring where it meets the deck, a dome on top. at = where the tank's axis meets the deck line;
     r (17.5), sink (0: the sphere's equator at the deck - half sunk; more sinks it deeper), seg (48), full (the whole ball is
     drawn: a cut-away scene), cover / ring colours (palette name or #hex). */
  define('moss_tank', function (k, p) {
    var R = num(p.r, 17.5), sink = clamp(num(p.sink, 0), 0, 0.9), cy = -sink * R, th = Math.acos(sink), seg = num(p.seg, 48);
    var mC = M(k, p, 'cover'), mR = k.mat(shipColor(p.ring, 'steel_dark')), tall = 1.12;
    var g = new T.SphereGeometry(R, seg, Math.round(seg / 3), 0, Math.PI * 2, 0, p.full ? Math.PI : th);
    g.scale(1, tall, 1);                                         /* the weather cover stands a little taller than the sphere */
    k.add(g, mC, 0, cy, 0);
    var rd = R * Math.sin(th);
    k.cyl('y', rd * 1.012, R * 0.07, mR, 0, R * 0.035, 0, { seg: seg, open: true });
    k.ring('y', rd * 1.01, R * 0.022, mR, 0, R * 0.07, 0, { seg: seg });
    k.ring('y', R * Math.sin(Math.acos(0.55)), R * 0.014, mR, 0, cy + R * 0.55 * tall, 0, { seg: seg });     /* a stiffening band on the dome */
    k.cyl('y', R * 0.14, R * 0.12, k.mat('steel'), 0, cy + R * tall + R * 0.04, 0, { seg: 20 });             /* the dome on top */
    k.cyl('y', R * 0.1, R * 0.07, k.mat('steel_dark'), 0, cy + R * tall + R * 0.12, 0, { seg: 20 });
    k.anchor('label', [0, cy + R * tall + R * 0.2, 0]);
  });

  /* the cargo compressor room on the deck: a pale deckhouse with louvres, a door, an air intake and an exhaust trunk on
     its roof. at = base centre; size [w, h, d] (12, 5, 8): the door and louvres face +z. */
  define('compressor_house', function (k, p) {
    var s = p.size || [12, 5, 8], W = s[0], H = s[1], Dp = s[2], i, lv = [];
    var body = M(k, p, 'cabinet'), dark = k.mat('steel_dark'), win = k.mat('window');
    k.box(W, H, Dp, body, 0, H / 2, 0);
    k.box(W * 1.04, H * 0.05, Dp * 1.04, k.mat('steel'), 0, H + H * 0.025, 0);                       /* the roof edge */
    k.box(W * 0.16, H * 0.8, 0.12, k.mat('red'), -W * 0.34, H * 0.4, Dp / 2 + 0.06);                 /* the door */
    for (i = 0; i < 4; i++) { lv.push([W * (-0.06 + i * 0.18), H * 0.5, Dp / 2 + 0.05]); }
    k.many(new T.BoxGeometry(W * 0.14, H * 0.5, 0.1), win, lv, { cast: false });                     /* louvre panels */
    var sl = [];
    for (i = 0; i < 4; i++) { for (var q = 0; q < 5; q++) { sl.push(W * (-0.06 + i * 0.18), H * (0.3 + q * 0.1), Dp / 2 + 0.11, W * (-0.06 + i * 0.18) + W * 0.14, H * (0.3 + q * 0.1), Dp / 2 + 0.11); } }
    k.lines(sl, '#9aa6b1');
    k.box(W * 0.3, H * 0.28, Dp * 0.3, dark, W * 0.28, H + H * 0.17, 0);                              /* the air intake */
    k.cyl('y', Math.min(W, Dp) * 0.07, H * 0.55, k.mat('steel'), -W * 0.2, H + H * 0.3, -Dp * 0.2, { seg: 18 });   /* the exhaust trunk */
    k.cyl('y', Math.min(W, Dp) * 0.09, H * 0.06, dark, -W * 0.2, H + H * 0.6, -Dp * 0.2, { seg: 18 });
    k.anchor('label', [0, H + H * 0.35, 0]);
  });

  /* -------------------------------------------------------------------- gas-safe spaces and tank systems (kit parts, batch 1) */
  /* a ship's air lock, cut open: the small space between the weather deck (x < 0) and a gas-safe space (x > 0), two steel
     self-closing doors with their closers, ports and sills, and a differential-pressure gauge and alarm panel on the
     outside of each door. size [w, h, d] (3.6, 2.7, 2.4); at = the floor's centre. Sub-parts: outer_door, inner_door,
     panel_out, panel_in. States: "<id>.outer" and "<id>.inner" (0..1) swing a door open; "<id>.alarm" (0..1) turns the
     panels' lamps red and swings the gauges to the low-pressure end */
  define('airlock', function (k, p) {
    var self = k.cur, s = p.size || [3.6, 2.7, 2.4], W = s[0], H = s[1], D = s[2], t = 0.12, dw = 0.9, dh = 2.0, sill = 0.3, i;
    var wall = M(k, p, 'wall'), dm = k.mat('steel_mid'), blk = k.mat('steel_black'), cab = k.mat('cabinet'), trim = k.mat('trim');
    var lamp = k.mat('green', { emissive: '#0a3a22', emissiveIntensity: 0.8 }), nd = [];
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    k.box(W + 2.2, 0.06, D + 0.8, k.mat('floor_dark'), 0, -0.03, 0, { cast: false });
    k.box(2.2, 0.06, D + 0.8, k.mat('deck'), -W / 2 - 1.1, 0.0, 0, { cast: false });                    /* the weather deck outside */
    k.box(2.2, 0.06, D + 0.8, k.mat('floor'), W / 2 + 1.1, 0.0, 0, { cast: false });                    /* the gas-safe space's floor */
    k.box(W, H, t, wall, 0, H / 2, -D / 2 - t / 2);                                                     /* the back wall */
    [-1, 1].forEach(function (e) {
      var x = e * (W / 2 + t / 2), zs = (D / 2 - dw / 2);
      k.box(t, H, zs, wall, x, H / 2, dw / 2 + zs / 2); k.box(t, H, zs, wall, x, H / 2, -dw / 2 - zs / 2);   /* the end wall round the door */
      k.box(t, H - sill - dh, dw, wall, x, sill + dh + (H - sill - dh) / 2, 0);
      k.box(t + 0.04, sill, dw + 0.1, k.mat('steel'), x, sill / 2, 0);                                  /* the sill */
    });
    k.box(W + 0.2, 0.05, 0.05, k.mat('trim'), 0, H, -D / 2); k.box(0.05, 0.05, D, k.mat('trim'), -W / 2, H, 0); k.box(0.05, 0.05, D, k.mat('trim'), W / 2, H, 0);
    k.box(0.5, 0.05, 0.25, trim, 0, H - 0.05, -D / 2 + 0.2);                                           /* a lamp */
    function door(e, id, st, sg) {
      sub(id);
      var g = k.push([e * (W / 2 + t / 2), sill, -dw / 2 + 0.02]);
      k.box(0.07, dh, dw - 0.04, dm, 0, dh / 2, dw / 2, { keep: true });
      k.box(0.075, 0.5, dw - 0.04, k.mat('steel_dark'), 0, 0.25, dw / 2, { keep: true });                 /* the kick plate */
      k.cyl('x', 0.16, 0.09, k.mat('window'), 0, dh * 0.72, dw / 2, { seg: 20, keep: true });             /* the port */
      k.ring('x', 0.16, 0.025, k.mat('steel'), -0.0, dh * 0.72, dw / 2, { seg: 20, keep: true });
      k.box(0.1, 0.05, 0.16, blk, -e * 0.06, dh * 0.45, dw * 0.85, { keep: true });                      /* the handle */
      k.box(0.06, 0.06, 0.55, blk, e * 0.07, dh + 0.04, dw * 0.55, { keep: true });                      /* the closer */
      k.box(0.07, 0.2, 0.2, k.mat('green'), e * 0.04, dh * 0.62, dw * 0.8, { keep: true });
      k.pop();
      k.anchor('label', [e * (W / 2 + t / 2), sill + dh * 0.85, 0]);
      k.state(self.id + '.' + st, 0, function (v) { g.rotation.y = e * v * 1.45; });
    }
    door(-1, 'outer_door', 'outer'); door(1, 'inner_door', 'inner');
    var gauge = [];
    function panel(e, id) {
      sub(id);
      var x = e * (W / 2 + t + 0.06), z = D / 2 - 0.3, y = 1.45;
      k.box(0.1, 0.5, 0.34, cab, x, y, z);
      k.cyl('x', 0.085, 0.03, k.mat('steel_dark'), x + e * 0.06, y + 0.1, z, { seg: 22 });
      k.cyl('x', 0.07, 0.02, trim, x + e * 0.075, y + 0.1, z, { seg: 22 });
      var nl = k.push([x + e * 0.09, y + 0.1, z]);
      k.box(0.008, 0.005, 0.06, blk, 0, 0, 0.026, { keep: true });
      k.pop();
      gauge.push(nl);
      k.ball(0.028, lamp, x + e * 0.055, y - 0.07, z - 0.07, { seg: 8 }); k.ball(0.028, lamp, x + e * 0.055, y - 0.07, z + 0.07, { seg: 8 });
      k.cyl('x', 0.04, 0.05, blk, x + e * 0.06, y - 0.19, z, { seg: 12, r2: 0.065 });                  /* the alarm horn */
      k.anchor('label', [x, y + 0.34, z]);
    }
    panel(-1, 'panel_out'); panel(1, 'panel_in');
    k.cur = self;
    k.anchor('label', [0, H + 0.1, 0]);
    var l0 = lamp.color.clone(), l1 = k.col(HAZARD), e0 = lamp.emissive.clone();
    k.state(self.id + '.alarm', 0, function (v) {
      lamp.color.copy(l0).lerp(l1, v); lamp.emissive.copy(e0).lerp(l1, v);
      if (lamp.userData.c0) { lamp.userData.c0.copy(lamp.color); }
      gauge.forEach(function (g) { g.rotation.x = 0.55 - v * 1.4; });
    });
  });

  /* the front of a gas tanker's accommodation, the cargo area ahead of it (+x): five decks that step in, the forward
     bulkheads with fixed windows and no door or inlet, the wheelhouse with open bridge wings, the funnel behind it, a side
     door (frame, sill, canopy) set back from the forward end by "setback" (5 m), louvred air intakes on the sides set
     back further with their closing flaps, and a vent outlet. size [along, h, breadth] (16, 14, 24); decks (5); at = the
     base's centre. Sub-parts: front, doors, intake, vent. The state "<id>.closed" (0..1) swings the flaps shut (0 = open) */
  define('deckhouse_front', function (k, p) {
    var self = k.cur, s = p.size || [16, 14, 24], L = s[0], H = s[1], B = s[2], n = num(p.decks, 5), dh = H / n, i, j, sb = num(p.setback, 5);
    var body = M(k, p, 'accommodation'), win = k.mat('window'), dark = k.mat('steel_dark'), ste = k.mat('steel'), blk = k.mat('steel_black');
    function sub(nm) { k.cur = self; return k.sub(subId(k, p, nm), { pick: true }); }
    /* the decks step in: each is a little shorter forward and narrower than the one under it, the aft end stays square */
    var FL = [], BW = [], wsd = [], wfw = [], rail = [], lp = [];
    for (i = 0; i < n; i++) {
      var Li = L * (1 - 0.085 * i), Bi = B * (1 - 0.06 * i), xc = -L / 2 + Li / 2, y0 = i * dh;
      FL.push(-L / 2 + Li); BW.push(Bi);
      k.box(Li, dh, Bi, body, xc, y0 + dh / 2, 0);
      k.box(Li + 0.5, 0.12, Bi + 0.5, ste, xc + 0.1, y0 + dh + 0.06, 0);                               /* the deck's edge */
      rail.push(-L / 2, y0 + dh + 0.6, Bi / 2 + 0.2, -L / 2 + Li + 0.3, y0 + dh + 0.6, Bi / 2 + 0.2, -L / 2, y0 + dh + 0.6, -Bi / 2 - 0.2, -L / 2 + Li + 0.3, y0 + dh + 0.6, -Bi / 2 - 0.2,
        -L / 2 + Li + 0.3, y0 + dh + 0.6, -Bi / 2 - 0.2, -L / 2 + Li + 0.3, y0 + dh + 0.6, Bi / 2 + 0.2);
      for (j = -L / 2 + 1.2; j < -L / 2 + Li - 0.8; j += 1.7) {
        if (!(i === 0 && Math.abs(j - (L / 2 - sb)) < 1.6) && !(i === 1 && Math.abs(j - (L / 2 - sb - 3.4)) < 1.6)) { wsd.push([j, y0 + dh * 0.58, Bi / 2 + 0.02], [j, y0 + dh * 0.58, -Bi / 2 - 0.02]); }
      }
      for (j = -Bi / 2 + 1.4; j < Bi / 2 - 1.0; j += 2.2) { wfw.push([-L / 2 + Li + 0.06, y0 + dh * 0.58, j]); }
    }
    k.lines(rail, '#9aa6b1');
    k.many(new T.BoxGeometry(0.9, dh * 0.34, 0.04), win, wsd, { cast: false });
    sub('front');
    FL.forEach(function (x, q) { k.box(0.04, dh, BW[q], k.mat('accommodation'), x + 0.02, q * dh + dh / 2, 0, { cast: false }); });
    k.many(new T.BoxGeometry(0.04, dh * 0.34, 1.2), win, wfw, { cast: false });
    k.anchor('label', [FL[1], dh * 1.5, BW[1] * 0.25]);
    k.cur = self;
    var wh = dh * 1.1, wx = -L / 2 + (FL[n - 1] + L / 2) / 2, wl = FL[n - 1] + L / 2 + 0.8, wb = BW[n - 1];
    k.box(wl, wh, wb, body, wx + 0.3, H + wh / 2, 0);                                                   /* the wheelhouse */
    k.box(0.06, wh * 0.42, wb * 0.98, win, wx + 0.3 + wl / 2 + 0.02, H + wh * 0.6, 0, { cast: false });
    k.box(wl + 0.6, 0.14, wb + 0.6, ste, wx + 0.3, H + wh + 0.07, 0);
    [-1, 1].forEach(function (e) {                                                                      /* the bridge wings, open, with rails */
      k.box(wl * 0.5, 0.12, 3.0, ste, wx + 0.3 + wl * 0.2, H + 0.06, e * (wb / 2 + 1.5));
      k.box(wl * 0.5, 0.9, 0.05, ste, wx + 0.3 + wl * 0.2, H + 0.55, e * (wb / 2 + 3.0));
      k.box(wl * 0.5, 1.1, 0.05, win, wx + 0.3 + wl * 0.2, H + 0.7, e * (wb / 2 + 0.02), { cast: false });
    });
    var fx = -L / 2 + 3.2, fz = 0, fh = 4.2;                                                           /* the funnel, behind the wheelhouse */
    k.box(3.6, fh, 3.0, k.mat({ color: '#9a3a2f', rough: 0.6, metal: 0.2 }), fx, H + wh + fh / 2, fz);
    k.box(3.7, 0.5, 3.1, k.mat('steel_black'), fx, H + wh + fh + 0.25, fz);
    k.box(3.62, 0.5, 3.02, k.mat('yellow'), fx, H + wh + fh * 0.55, fz);
    sub('doors');
    [[1, 'a'], [-1, 'b']].forEach(function (c) {                                                          /* side doors, "setback" from the forward end */
      var z = BW[0] / 2 * c[0], dx = L / 2 - sb;
      k.box(1.9, 2.8, 0.1, k.mat('yellow'), dx, 1.4, z + c[0] * 0.05);                                   /* the frame, high sill and canopy */
      k.box(1.4, 2.3, 0.16, dark, dx, 1.45, z + c[0] * 0.1);
      k.box(1.7, 0.1, 0.8, ste, dx, 2.65, z + c[0] * 0.4);
      k.box(1.5, 0.35, 0.3, ste, dx, 0.18, z + c[0] * 0.15);
      k.box(0.1, 0.2, 0.1, k.mat('red'), dx + 0.4, 1.4, z + c[0] * 0.2);
    });
    k.box(0.12, 2.2, 1.2, dark, -L / 2 - 0.06, 1.2, 0);                                                    /* and one in the aft end */
    k.anchor('label', [L / 2 - sb, 2.9, BW[0] / 2 + 0.3]);
    sub('intake');
    var ix = FL[1] - 3.4, iy = dh + 0.8, ih = 2.0, iw = 3.2, flaps = [];                                  /* the louvred intakes on the sides, set back */
    [1, -1].forEach(function (e) {
      var zz = BW[1] / 2 * e, lv = [];
      k.box(iw, ih, 0.3, k.mat('steel_mid'), ix, iy + ih / 2, zz + e * 0.15);
      for (j = 0; j < 7; j++) { lv.push([ix, iy + 0.2 + j * 0.2, zz + e * 0.32]); }
      k.many(new T.BoxGeometry(iw * 0.9, 0.07, 0.08), blk, lv, { cast: false });
      var fl = k.push([ix, iy + ih + 0.05, zz + e * 0.4]);                                                /* the closing flap, hinged at its top edge */
      k.box(iw, ih, 0.07, k.mat('red'), 0, -ih / 2, 0, { keep: true });
      k.pop();
      flaps.push([fl, e]);
    });
    k.anchor('label', [ix, iy + ih + 0.4, BW[1] / 2 + 0.4]);
    sub('vent');
    var vx = -L / 2 + 7.0, vz = -BW[n - 1] * 0.3;
    k.cyl('y', 0.28, 1.8, ste, vx, H + 0.9, vz, { seg: 16 });
    k.add(new T.SphereGeometry(0.4, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), dark, vx, H + 1.8, vz);
    k.cyl('y', 0.4, 0.06, ste, vx, H + 1.8, vz, { seg: 16 });
    k.anchor('label', [vx, H + 2.3, vz]);
    k.cur = self;
    k.anchor('label', [0, H + wh + fh + 0.6, 0]);
    k.state(self.id + '.closed', 0, function (v) { flaps.forEach(function (f) { f[0].rotation.x = f[1] * (1 - v) * 1.25 * -1; }); });
  });

  /* a cross-section of a gas carrier's hold, cut through hull and insulation, showing what carries the cargo's load. kind
     "membrane" (thin membrane on insulation on the inner hull: the hull carries the load), "semi_membrane" (flat sides
     as the membrane, rounded self-supporting corners with a gap behind them), "independent" (a self-supporting tank
     with its own insulation, on chocks in the hold space) or "integral" (the cargo against the hull's own plating and
     stiffeners). size [breadth, depth, slice] (24, 16, 2.4); fill (0.55) the liquid's level. The layers are drawn
     several times thicker than true. at = the keel on the centre line. Sub-parts: hull, insulation, barrier, membrane,
     tank, supports, liquid; look from +x (az 90) */
  define('tank_system', function (k, p) {
    var self = k.cur, s = p.size || [24, 16, 2.4], B = s[0], H = s[1], X = s[2], kind = p.kind || 'membrane', fill = num(p.fill, 0.55);
    var wt = num(p.wing, 2.2), db = num(p.bottom, 2.4), top = 1.0, c0 = 3.0, tH = 0.3, i, j;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    function ch(hw, y0, y1, c) { return [[-hw + c, y0], [hw - c, y0], [hw, y0 + c], [hw, y1 - c], [hw - c, y1], [-hw + c, y1], [-hw, y1 - c], [-hw, y0 + c]]; }
    function insetCh(o, d) { return ch(o.hw - d, o.y0 + d, o.y1 - d, Math.max(0.05, o.c - d * 0.5858)); }
    function rr(hw, y0, y1, r) {
      var pts = [], a, cx = [[hw - r, y0 + r, -90], [hw - r, y1 - r, 0], [-hw + r, y1 - r, 90], [-hw + r, y0 + r, 180]];
      cx.forEach(function (c) { for (a = 0; a <= 8; a++) { var t = (c[2] + a * 90 / 8) * Math.PI / 180; pts.push([c[0] + r * Math.cos(t), c[1] + r * Math.sin(t)]); } });
      return pts;
    }
    function shp(pts, holes) {
      var sh = new T.Shape(); pts.forEach(function (q, n) { if (n) { sh.lineTo(q[0], q[1]); } else { sh.moveTo(q[0], q[1]); } });
      (holes || []).forEach(function (h) { var pa = new T.Path(); h.forEach(function (q, n) { if (n) { pa.lineTo(q[0], q[1]); } else { pa.moveTo(q[0], q[1]); } }); sh.holes.push(pa); });
      return sh;
    }
    function ext(sh, depth, m, x0, o) {
      var g = new T.ExtrudeGeometry(sh, { depth: depth, bevelEnabled: false, curveSegments: 12 });
      g.rotateY(Math.PI / 2); g.translate(x0 - depth / 2, 0, 0);
      return k.add(g, m, 0, 0, 0, o);
    }
    var outer = [[-B / 2 + 3, 0], [B / 2 - 3, 0], [B / 2, 3], [B / 2, H], [-B / 2, H], [-B / 2, 3]];
    var outerIn = ch(B / 2 - 0.35, 0.35, H - 0.35, 3); outerIn[4][1] = H - 0.35; outerIn[5][1] = H - 0.35;
    var inn = { hw: B / 2 - wt, y0: db, y1: H - top, c: c0 }, cavH = ch(inn.hw, inn.y0, inn.y1, inn.c), c1o = { hw: inn.hw - tH, y0: db + tH, y1: inn.y1 - tH, c: c0 - tH * 0.5858 };
    sub('hull');
    var hm = k.mat('hull');
    ext(shp(outer, [outerIn]), X, hm, 0);                                                               /* the outer shell and deck */
    ext(shp(cavH, [ch(c1o.hw, c1o.y0, c1o.y1, c1o.c)]), X, hm, 0);                                       /* the inner hull */
    ext(shp(outerIn, [cavH]), 0.05, k.mat('frame'), -X / 2 + 0.03);                                      /* a web frame behind, seen through the wings */
    k.anchor('label', [B / 2 - 0.3, H * 0.6, 0]);
    var cav = ch(c1o.hw, c1o.y0, c1o.y1, c1o.c);
    function layer(id, from, d, mat, sh0) {
      var o2 = { hw: from.hw - d, y0: from.y0 + d, y1: from.y1 - d, c: Math.max(0.05, from.c - d * 0.5858) };
      return o2;
    }
    var cur = c1o, liqPoly;
    function ringOf(o1, o2, m) { return ext(shp(ch(o1.hw, o1.y0, o1.y1, o1.c), [ch(o2.hw, o2.y0, o2.y1, o2.c)]), X, m, 0); }
    if (kind === 'membrane') {
      var spec = [['insulation', 0.35, 'insulation'], ['barrier', 0.07, 'barrier'], ['insulation', 0.3, 'insulation'], ['membrane', 0.09, 'membrane']], q;
      spec.forEach(function (l, n) {
        sub(l[0]);
        var nx = layer(l[0], cur, l[1]); ringOf(cur, nx, k.mat(l[2])); cur = nx;
        k.anchor('label', [cur.hw + l[1] / 2, (cur.y0 + cur.y1) / 2, 0]);
      });
      liqPoly = ch(cur.hw, cur.y0, cur.y1, cur.c);
    } else if (kind === 'semi_membrane') {
      sub('insulation');
      var ni =layer('i', cur, 1.0); ringOf(cur, ni, k.mat('insulation')); cur = ni;
      k.anchor('label', [cur.hw + 0.5, (cur.y0 + cur.y1) / 2, 0]);
      sub('membrane');
      var rt = 0.14, R0 = 5.2, ro = rr(cur.hw, cur.y0, cur.y1, R0), rin = rr(cur.hw - rt, cur.y0 + rt, cur.y1 - rt, R0 - rt);
      ext(shp(ro, [rin]), X, k.mat('membrane'), 0);
      k.anchor('label', [cur.hw * 0.7, cur.y1 * 0.97, 0]);
      liqPoly = rin;
    } else if (kind === 'independent') {
      var gap = { hw: cur.hw - 1.7, y0: cur.y0 + 1.5, y1: cur.y1 - 1.5, c: 3.0 };
      sub('insulation');
      var ti = layer('t', gap, 0.55); ringOf(gap, ti, k.mat('insulation'));
      k.anchor('label', [gap.hw - 0.2, (gap.y0 + gap.y1) / 2, 0]);
      sub('tank');
      var ts = layer('s', ti, 0.3); ringOf(ti, ts, k.mat('shell'));
      k.anchor('label', [ti.hw - 0.1, ti.y1 * 0.75, 0]);
      sub('supports');
      var sm = k.mat('saddle'), cx = [-3.6, 3.6];
      cx.forEach(function (x) {
        k.box(X * 0.55, gap.y0 - cur.y0, 1.7, sm, 0, (cur.y0 + gap.y0) / 2, x);                          /* the bottom chocks */
        k.box(X * 0.55, cur.y1 - gap.y1, 1.7, sm, 0, (cur.y1 + gap.y1) / 2, x * 0.7);                    /* the top keys */
      });
      k.box(X * 0.55, 1.7, cur.hw - gap.hw, sm, 0, (cur.y0 + cur.y1) / 2 - 1, (cur.hw + gap.hw) / 2);   /* the side chocks */
      k.box(X * 0.55, 1.7, cur.hw - gap.hw, sm, 0, (cur.y0 + cur.y1) / 2 - 1, -(cur.hw + gap.hw) / 2);
      k.anchor('label', [0, (cur.y0 + gap.y0) / 2, 3.6]);
      liqPoly = ch(ts.hw, ts.y0, ts.y1, ts.c);
    } else {
      sub('hull');
      var st = [];
      for (j = 0; j < 5; j++) { st.push([-cur.hw + 0.1, cur.y0 + cur.c + 0.5 + j * 1.9], [cur.hw - 0.1, cur.y0 + cur.c + 0.5 + j * 1.9]); }
      for (j = -3; j <= 3; j++) { st.push([j * 2.6, cur.y0 + 0.1]); }
      k.many(new T.BoxGeometry(0.5, 0.3, 0.2), k.mat('steel'), st.map(function (q2, n) {
        var side = Math.abs(q2[0]) > cur.hw - 0.2;
        return { at: [0, q2[1] + (side ? 0 : 0.15), q2[0] + (side ? (q2[0] < 0 ? 0.15 : -0.15) : 0)], s: side ? [1, 0.7, 1.1] : [1, 1, 1] };
      }));
      liqPoly = cav;
    }
    k.cur = self;
    sub('liquid');
    var lvl = liqPoly.reduce(function (a, q) { return Math.min(a, q[1]); }, 1e9) + fill * (liqPoly.reduce(function (a, q) { return Math.max(a, q[1]); }, -1e9) - liqPoly.reduce(function (a, q) { return Math.min(a, q[1]); }, 1e9));
    var out = [];
    liqPoly.forEach(function (a, n) {
      var b = liqPoly[(n + 1) % liqPoly.length], ina = a[1] <= lvl, inb = b[1] <= lvl;
      if (ina) { out.push(a); }
      if (ina !== inb) { var tt = (lvl - a[1]) / (b[1] - a[1]); out.push([a[0] + (b[0] - a[0]) * tt, lvl]); }
    });
    if (out.length > 2) { ext(shp(out), X * 0.98, k.mat('lng', { opacity: 0.85 }), 0, { cast: false }); }
    k.anchor('label', [0, lvl * 0.7, 0]);
    k.cur = self;
    k.anchor('label', [0, H + 0.3, 0]);
  });

  /* -------------------------------------------------------------------- safety and fire (kit parts, batch 1) */
  /* a pilot-operated relief valve, cut open (a tank relief valve): the main valve - inlet below, outlet to +x, a seat, a
     piston under a dome - and the pilot on top with its spring and setter cap, the sensing line from the inlet and the
     line to the dome. at = the inlet flange's underside; cut (default true) takes the front half away; the state
     "<id>.open" (0..1) lifts the piston, the pilot's stem and the setter */
  define('pilot_relief_valve', function (k, p) {
    var self = k.cur, clip = p.cut === false ? null : [k.clip([0, 0, -1], 0)], ex = clip ? { clip: clip } : null;
    var body = M(k, p, 'steel_mid', ex), fl = k.mat('flange', ex), dark = k.mat('steel_dark'), mid = k.mat('steel_mid');
    var ste = k.mat('steel'), tube = k.mat('pipe'), lift = num(p.lift, 0.07), i;
    k.cyl('y', 0.23, 0.04, fl, 0, 0.02, 0, { seg: 28 });                                        /* inlet flange */
    k.cyl('y', 0.15, 0.1, body, 0, 0.09, 0, { seg: 24, open: true });                           /* inlet neck */
    k.cyl('y', 0.21, 0.3, body, 0, 0.29, 0, { seg: 28, open: true });                           /* body */
    k.cyl('x', 0.17, 0.34, body, 0.3, 0.2, 0, { seg: 24, open: true });                         /* outlet branch */
    k.cyl('x', 0.25, 0.04, fl, 0.48, 0.2, 0, { seg: 28 });                                      /* outlet flange */
    k.cyl('y', 0.26, 0.04, fl, 0, 0.46, 0, { seg: 28 });                                        /* cover flange */
    var dg = new T.SphereGeometry(0.21, 28, 8, 0, Math.PI * 2, 0, Math.PI / 2); dg.scale(1, 0.4, 1);
    k.add(dg, body, 0, 0.46, 0);                                                                /* the dome cover */
    k.cyl('y', 0.13, 0.05, dark, 0, 0.17, 0, { seg: 24, open: true });                          /* the seat ring */
    for (i = 0; i < 12; i++) {
      var a = i / 12 * Math.PI * 2;
      k.ball(0.012, ste, Math.cos(a) * 0.235, 0.46, Math.sin(a) * 0.235, { seg: 6 });          /* cover bolts */
    }
    var mv = k.push([0, 0, 0]);                                                                 /* what lifts */
    k.cyl('y', 0.185, 0.03, dark, 0, 0.255, 0, { seg: 28, keep: true });                        /* piston / diaphragm */
    k.cyl('y', 0.14, 0.05, mid, 0, 0.215, 0, { seg: 24, keep: true });                          /* its seat disc */
    k.cyl('y', 0.025, 0.16, ste, 0, 0.33, 0, { seg: 10, keep: true });                          /* stem */
    k.pop();
    var pl = k.push([0, 0, 0]);                                                                 /* the pilot's moving end */
    k.cyl('y', 0.012, 0.2, ste, 0, 0.68, 0, { seg: 8, keep: true });
    k.cyl('y', 0.035, 0.012, dark, 0, 0.62, 0, { seg: 14, keep: true });
    k.pop();
    k.cyl('y', 0.075, 0.1, body, 0, 0.55, 0, { seg: 20, open: true });                          /* pilot body */
    k.cyl('y', 0.095, 0.03, fl, 0, 0.5, 0, { seg: 20 });
    k.cyl('y', 0.05, 0.24, body, 0, 0.72, 0, { seg: 16, open: true });                          /* the spring housing */
    for (i = 0; i < 8; i++) { k.ring('y', 0.032, 0.006, ste, 0, 0.62 + i * 0.026, 0, { seg: 10 }); }   /* the spring */
    var cap = k.push([0, 0, 0]);
    k.cyl('y', 0.04, 0.06, dark, 0, 0.87, 0, { seg: 8, keep: true });                           /* setter cap */
    k.cyl('y', 0.025, 0.03, mid, 0, 0.915, 0, { seg: 6, keep: true });
    k.pop();
    k.box(0.05, 0.012, 0.05, k.mat('amber'), 0.07, 0.79, 0.0);                                  /* the seal */
    k.run([[-0.2, 0.09, 0.1], [-0.34, 0.09, 0.1], [-0.34, 0.54, 0.1], [-0.07, 0.54, 0.1]], 0.012, tube);   /* sensing line */
    k.run([[0.07, 0.52, 0.1], [0.13, 0.52, 0.1], [0.13, 0.46, 0.1], [0.04, 0.46, 0.1], [0.04, 0.4, 0.05]], 0.011, tube);   /* line to the dome */
    k.cyl('y', 0.025, 0.07, dark, -0.34, 0.3, 0.1, { seg: 12 });                                /* the check valve */
    k.cone([-0.34, 0.275, 0.1], [0, -1, 0], 0.02, 0.04, k.mat('steel_black'));
    k.run([[0.07, 0.62, 0.09], [0.2, 0.62, 0.09], [0.2, 0.3, 0.09], [0.3, 0.3, 0.09]], 0.011, tube);       /* the pilot's exhaust to the outlet */
    if (clip) {                                                                                 /* the cut faces */
      k.lines([-0.21, 0.14, 0, -0.21, 0.44, 0, 0.21, 0.14, 0, 0.21, 0.44, 0, 0.14, 0.33, 0, 0.14, 0.2, 0, -0.14, 0.33, 0, -0.14, 0.2, 0], '#3f4a54');
    }
    k.anchor('label', [0, 0.95, 0]);
    k.anchor('main', [0.12, 0.3, 0]);
    k.anchor('pilot', [0, 0.72, 0]);
    k.state(self.id + '.open', 0, function (v) {
      mv.position.y = lift * v * 1.6; pl.position.y = lift * 0.6 * v; cap.position.y = 0;
    });
  });

  /* a fusible plug of an ESD fire loop, cut open: the hex head, the taper thread, the tapered core of fusible alloy and
     the air line it ends. True size (a plug is 6 cm long): draw it with "scale" ~ 14 (brass; "wall": true adds the plate). at = the plug's seat;
     the state "<id>.melt" (0..1) melts the core away and lets a drop fall */
  define('fusible_plug', function (k, p) {
    var self = k.cur, clip = p.cut === false ? null : [k.clip([0, 0, -1], 0)], ex = clip ? { clip: clip } : null;
    var brass = { color: '#b98f3a', rough: 0.4, metal: 0.8 };
    var body = M(k, p, brass, ex), dark = k.mat({ color: '#8f6d2a', rough: 0.45, metal: 0.8 }, ex), alloy = k.mat('membrane'), ste = k.mat({ color: '#a9812f', rough: 0.4, metal: 0.8 });
    if (p.wall) {
      k.box(0.16, 0.012, 0.16, k.mat('steel_dark', ex), 0, 0.006, 0);                           /* the plate it screws into */
      k.cyl('y', 0.019, 0.012, k.mat('floor_dark'), 0, 0.006, 0, { seg: 18, open: true });
    }
    var hx = new T.CylinderGeometry(0.02, 0.02, 0.014, 6);
    k.add(hx, body, 0, 0.019, 0);                                                               /* hex head */
    k.cyl('y', 0.0155, 0.026, dark, 0, -0.007, 0, { seg: 20, open: true, r2: 0.012 });          /* tapered threaded shank */
    for (var i = 0; i < 5; i++) { k.ring('y', 0.0143 - i * 0.0007, 0.0012, ste, 0, -0.018 + i * 0.0045, 0, { seg: 14 }); }
    k.cyl('y', 0.011, 0.012, body, 0, 0.028, 0, { seg: 14, open: true });                       /* the head's bore */
    k.cyl('y', 0.008, 0.01, dark, 0, 0.036, 0, { seg: 12 });                                    /* the cap over the bore */
    k.run([[0.012, 0.036, 0], [0.05, 0.036, 0], [0.07, 0.07, 0]], 0.003, k.mat('pipe'));        /* the loop's air line */
    var core = k.push([0, 0, 0]);
    k.cyl('y', 0.005, 0.044, alloy, 0, 0.002, 0, { seg: 12, r2: 0.0085, keep: true });          /* the fusible core */
    k.pop();
    var drop = k.ball(0.004, alloy, 0, -0.04, 0, { seg: 8, keep: true });
    if (clip) { k.lines([0.0155, -0.02, 0, 0.0155, 0.026, 0, -0.0155, -0.02, 0, -0.0155, 0.026, 0], '#3f4a54'); }
    k.anchor('label', [0, 0.07, 0]);
    k.anchor('core', [0, 0, 0]);
    k.state(self.id + '.melt', 0, function (v) {
      core.scale.y = Math.max(0.02, 1 - v); core.position.y = -0.021 * v;
      drop.visible = v > 0.05; drop.position.y = -0.03 - 0.12 * v;
    });
  });

  /* a portable extinguisher, cut open: shell, powder (or CO2 liquid / foam), dip tube, valve head with lever and pin, hose
     and nozzle (a horn for CO2), gauge. kind "powder" (default) / "co2" / "foam"; at = the foot; cut (default true) takes
     the front half away; the state "<id>.use" (0..1) squeezes the lever, pulls the pin and starts the discharge */
  define('extinguisher', function (k, p) {
    var self = k.cur, kind = p.kind || 'powder', co2 = kind === 'co2', R = co2 ? 0.07 : 0.085, Hh = co2 ? 0.5 : 0.46;
    var clip = p.cut === false ? null : [k.clip([0, 0, -1], 0)], ex = clip ? { clip: clip } : null;
    var shell = M(k, p, 'red', ex), band = k.mat(kind === 'foam' ? 'insulation' : co2 ? 'steel_black' : 'engine', ex);
    var dark = k.mat('steel_dark'), ste = k.mat('steel'), blk = k.mat('steel_black');
    var fillM = k.mat(kind === 'foam' ? 'lng' : co2 ? 'cold' : 'trim', ex), y0 = 0.02;
    k.cyl('y', R + 0.005, 0.025, dark, 0, y0 / 2 + 0.002, 0, { seg: 24 });                      /* foot ring */
    k.cyl('y', R, Hh, shell, 0, y0 + Hh / 2, 0, { seg: 28, open: true });
    k.cyl('y', R + 0.001, 0.06, band, 0, y0 + Hh * 0.68, 0, { seg: 28, open: true });           /* the colour band */
    var bg = new T.SphereGeometry(R, 24, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2); bg.scale(1, 0.32, 1);
    k.add(bg, shell, 0, y0, 0);
    var tg = new T.SphereGeometry(R, 24, 8, 0, Math.PI * 2, 0, Math.PI / 2); tg.scale(1, 0.5, 1);
    k.add(tg, shell, 0, y0 + Hh, 0);                                                            /* the shoulder */
    var top = y0 + Hh + R * 0.5, fh = Hh * (co2 ? 0.78 : 0.7);
    k.cyl('y', R - 0.007, fh, fillM, 0, y0 + fh / 2 + 0.004, 0, { seg: 24 });                   /* what is inside */
    if (clip) { k.box((R - 0.007) * 2, fh, 0.003, k.mat(kind === 'foam' ? 'lng' : co2 ? 'cold' : 'trim'), 0, y0 + fh / 2 + 0.004, 0); }
    k.cyl('y', 0.008, Hh * 0.9, ste, co2 ? 0 : -0.025, y0 + Hh * 0.46, -0.012, { seg: 8 });     /* the dip tube */
    k.cyl('y', 0.036, 0.06, dark, 0, top + 0.02, 0, { seg: 16 });                               /* the valve head */
    k.box(0.07, 0.05, 0.05, dark, 0.02, top + 0.075, 0);
    k.cyl('x', 0.012, 0.09, ste, 0, top + 0.07, 0, { seg: 8 });
    k.box(0.16, 0.014, 0.034, blk, -0.05, top + 0.115, 0);                                      /* the carrying handle */
    var lv = k.push([0.04, top + 0.075, 0]);                                                    /* the lever, turning at the head */
    k.box(0.15, 0.014, 0.034, blk, 0.055, -0.045, 0, { keep: true });
    k.pop();
    var pin = k.cyl('x', 0.003, 0.05, k.mat('amber'), 0.03, top + 0.075, 0, { seg: 6, keep: true });
    var gh = k.mat('trim');
    if (!co2) {
      k.cyl('z', 0.024, 0.016, dark, -0.045, top + 0.045, 0.04, { seg: 16 });                   /* the pressure gauge */
      k.cyl('z', 0.02, 0.004, gh, -0.045, top + 0.045, 0.049, { seg: 16 });
      k.box(0.003, 0.014, 0.003, k.mat('green'), -0.045, top + 0.045, 0.052);
    }
    var hp = co2 ? [[0.05, top + 0.05, 0.02], [0.11, top + 0.0, 0.06], [0.12, top - 0.2, 0.09], [0.1, y0 + 0.2, 0.1]]
      : [[0.05, top + 0.05, 0.02], [0.12, top + 0.02, 0.07], [0.135, top - 0.18, 0.1], [0.1, y0 + 0.16, 0.1]];
    k.tube(hp, co2 ? 0.014 : 0.01, blk, { seg: 8 });
    var ep = hp[hp.length - 1];
    if (co2) { k.cone([ep[0] - 0.015, ep[1] - 0.15, ep[2]], [0, -1, 0], 0.045, 0.16, blk); }  /* the horn */
    else { k.cyl('y', 0.014, 0.06, blk, ep[0], ep[1] - 0.03, ep[2], { seg: 10, r2: 0.022 }); }
    var spray = k.basic('#e4e9ee', 0.35), sg = new T.ConeGeometry(0.1, 0.55, 18, 1, true);
    var sp = k.add(sg, spray, ep[0], ep[1] - 0.2, ep[2] + 0.2, { cast: false, keep: true, noPick: true });
    sp.rotation.x = -Math.PI / 2 * 0.98; sp.visible = false;
    if (clip) { k.lines([R, y0, 0, R, y0 + Hh, 0, -R, y0, 0, -R, y0 + Hh, 0], '#3f4a54'); }
    k.anchor('label', [0, top + 0.22, 0]);
    k.anchor('head', [0.02, top + 0.075, 0]);
    k.anchor('fill', [0, y0 + fh * 0.5, 0.0]);
    k.state(self.id + '.use', 0, function (v) {
      lv.rotation.z = -0.35 * v; pin.visible = v < 0.2; sp.visible = v > 0.5;
    });
  });

  /* a deck scupper with its plug: the deck plate with the drain opening, the pipe led overboard, the spill coaming round
     the deck side, and the plug on its chain. at = the opening's centre in the deck's top. The state "<id>.shut" (0..1)
     seats the plug (1, the default) or lays it beside the opening on its chain; cut (default true) opens the pipe to show
     the tapered plug in it */
  define('scupper_plug', function (k, p) {
    var self = k.cur, W = num(p.w, 1.0), D = num(p.d, 0.9), r = num(p.r, 0.11), clip = p.cut === false ? null : [k.clip([0, 0, -1], 0)];
    var ex = clip ? { clip: clip } : null, pm = k.mat('steel_dark', ex), fl = k.mat('flange', ex);
    var sh = new T.Shape(); sh.moveTo(-W / 2, -D / 2); sh.lineTo(W / 2, -D / 2); sh.lineTo(W / 2, D / 2); sh.lineTo(-W / 2, D / 2); sh.lineTo(-W / 2, -D / 2);
    var hole = new T.Path(); hole.absarc(0, 0, r, 0, Math.PI * 2, true); sh.holes.push(hole);
    var dg = new T.ExtrudeGeometry(sh, { depth: 0.03, bevelEnabled: false, curveSegments: 24 });
    dg.rotateX(Math.PI / 2);
    k.add(dg, k.mat('deck'), 0, 0, 0);                                                          /* the deck, its top at y 0 */
    k.cyl('y', r + 0.015, 0.4, pm, 0, -0.2, 0, { seg: 24, open: true });                        /* the scupper pipe down */
    k.ball(r + 0.016, pm, 0, -0.4, 0, { seg: 16 });
    k.cyl('z', r + 0.015, 0.55, pm, 0, -0.4, -0.28, { seg: 24, open: true });                   /* and out through the side */
    k.cyl('z', r + 0.06, 0.03, fl, 0, -0.4, -0.55, { seg: 24 });
    k.cyl('y', r + 0.05, 0.03, fl, 0, 0.0, 0, { seg: 24, open: true });                         /* the rim on the deck */
    var cm = k.mat('steel_mid'), ch0 = 0.24, cz = -(D / 2 - 0.08);                              /* the spill coaming: three sides, with its toe */
    k.box(W, ch0, 0.025, cm, 0, ch0 / 2, cz); k.box(0.025, ch0, D - 0.1, cm, -W / 2 + 0.03, ch0 / 2, 0.05); k.box(0.025, ch0, D - 0.1, cm, W / 2 - 0.03, ch0 / 2, 0.05);
    k.box(W, 0.03, 0.08, cm, 0, 0.015, cz + 0.05);
    k.ring('x', 0.025, 0.007, k.mat('steel'), 0.3, 0.14, cz + 0.02, { seg: 12 });                 /* the pad eye the chain hangs from */
    var pg = k.push([0, 0, 0]);                                                                 /* the plug: a tapered rubber body, a steel cap and a T handle */
    k.cyl('y', r * 0.78, 0.2, k.mat('rubber'), 0, -0.07, 0, { seg: 24, r2: r * 0.97, keep: true });
    k.cyl('y', r * 1.12, 0.035, k.mat('steel_black'), 0, 0.045, 0, { seg: 24, keep: true });
    k.cyl('y', 0.014, 0.08, k.mat('steel'), 0, 0.1, 0, { seg: 8, keep: true });
    k.cyl('x', 0.014, 0.16, k.mat('steel'), 0, 0.145, 0, { seg: 8, keep: true });
    k.ring('y', 0.025, 0.007, k.mat('steel'), 0, 0.1, 0.0, { seg: 12, keep: true });
    k.pop();
    var cA = k.tube([[0.3, 0.14, cz + 0.02], [0.24, 0.03, -0.24], [0.14, 0.04, -0.1], [0.02, 0.1, 0.0]], 0.008, k.mat('steel'), { seg: 6, keep: true });
    var cB = k.tube([[0.3, 0.14, cz + 0.02], [0.36, 0.02, -0.3], [0.52, 0.03, -0.22], [0.5, 0.11, -0.14]], 0.008, k.mat('steel'), { seg: 6, keep: true });
    k.cyl('y', r + 0.02, 0.01, k.mat('steel'), 0, 0.004, 0, { seg: 28, open: true });
    if (clip) { k.lines([r + 0.015, -0.4, 0, r + 0.015, 0, 0, -r - 0.015, -0.4, 0, -r - 0.015, 0, 0], '#3f4a54'); }
    k.anchor('label', [0, 0.3, 0]);
    k.anchor('plug', [0, 0.0, 0]);
    k.anchor('coaming', [0, 0.24, cz]);
    k.state(self.id + '.shut', p.plugged === false ? 0 : 1, function (v) {
      var on = v > 0.5;                                                                         /* seated, or lying beside the opening on its chain */
      pg.position.set(on ? 0 : 0.42, on ? 0 : r * 0.97, on ? 0 : -0.14); pg.rotation.z = on ? 0 : -Math.PI / 2;
      cA.visible = on; cB.visible = !on;
    });
  });

  /* the dome of a cargo tank with what hangs inside it, cut open: the tank's crown and bottom with its pump sump, the dome
     and cover, the deep-well pump column down to the sump, the sample tube, the temperature tubes with their sensors, the
     spray line and its header, the stripping line from the sump and the puddle-heat coil. Sub-parts: dome, column, spray,
     sample, temp, stripping, puddle, sump. at = the dome's centre line on the tank's crown (y 0 = the crown); r the tank's
     radius (3.2), len the length of tank shown (3.6); the front half is away */
  define('tank_internals', function (k, p) {
    var self = k.cur, R = num(p.r, 3.2), L = num(p.len, 3.6), clip = [k.clip([0, 0, -1], 0)], ex = { clip: clip };
    var shell = M(k, p, 'shell', ex), fl = k.mat('flange', ex), ringM = k.mat('ring', ex), dark = k.mat('steel_dark'), ste = k.mat('steel');
    var pm = k.mat('pipe'), gm = k.mat('gas'), dm = k.mat('steel_mid'), blk = k.mat('steel_black'), i, y;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    var ybot = -2 * R, gap = 0.2, c1 = new T.CylinderGeometry(R, R, L, 56, 1, true, Math.PI / 2 + gap, Math.PI * 2 - 2 * gap);
    c1.rotateZ(Math.PI / 2); k.add(c1, shell, 0, -R, 0);                                        /* the tank's wall (a gap at the dome) */
    [-L / 2, L / 2].forEach(function (x) { k.ring('x', R, 0.035, ringM, x, -R, 0, { seg: 56 }); });
    k.lines([-L / 2, 0, 0, L / 2, 0, 0, -L / 2, ybot, 0, L / 2, ybot, 0], '#3f4a54');
    sub('dome');
    k.cyl('y', 0.62, 0.06, fl, 0, 0.03, 0, { seg: 32, open: true });                            /* the dome's foot ring */
    k.cyl('y', 0.55, 1.0, shell, 0, 0.5, 0, { seg: 32, open: true });
    k.cyl('y', 0.7, 0.07, fl, 0, 1.04, 0, { seg: 36 });                                         /* the cover */
    for (i = 0; i < 14; i++) { var a = i / 14 * Math.PI * 2; k.cyl('y', 0.018, 0.05, ste, Math.cos(a) * 0.64, 1.1, Math.sin(a) * 0.64, { seg: 6 }); }
    [[0.8, 1, gm], [0.45, 1, pm], [0.8, -1, pm], [0.45, -1, pm]].forEach(function (c) {         /* the nozzles: vapour, liquid out, spray, gauge */
      var x0 = c[1] * 0.45, x1 = c[1] * 1.0;
      k.cyl('x', 0.07, 0.6, c[2], (x0 + x1) / 2 + c[1] * 0.0, c[0], -0.3, { seg: 14 });
      k.cyl('x', 0.12, 0.04, fl, x1, c[0], -0.3, { seg: 16 });
    });
    k.anchor('label', [-0.5, 0.62, -0.23]);                                                     /* inside the dome's back wall (the front is cut), clear of the column */
    sub('column');
    var yp = ybot - 0.35;
    k.cyl('y', 0.2, 1.1 - yp, k.mat('yellow'), 0, (1.1 + yp) / 2, 0, { seg: 20 });
    k.cyl('y', 0.3, 0.6, k.mat('yellow'), 0, 1.45, 0, { seg: 20 });                             /* the motor on top */
    k.cyl('y', 0.34, 0.05, dark, 0, 1.2, 0, { seg: 20 });
    k.cone([0, yp - 0.02, 0], [0, -1, 0], 0.28, 0.16, dark);                                    /* the suction bell */
    k.anchor('label', [0, 1.8, 0]);
    sub('sample');
    k.cyl('y', 0.02, 1.0 - ybot * 0.55 + 0.4, ste, 0.32, (1.4 + ybot * 0.55) / 2 + 0.0, 0.25, { seg: 8 });   /* in front of the pump column */
    k.cyl('y', 0.05, 0.1, dark, 0.32, 1.15, 0.25, { seg: 10 });
    k.box(0.1, 0.07, 0.07, dm, 0.32, 1.2, 0.25);
    k.anchor('label', [0.32, 1.225, 0.25]);
    sub('temp');
    var ty = ybot * 0.78;
    k.cyl('y', 0.025, 1.3 - ty, ste, 0.42, (1.3 + ty) / 2, -0.12, { seg: 8 });
    k.box(0.12, 0.1, 0.1, k.mat('engine'), 0.42, 1.2, -0.12);
    [0.25, 0.55, 0.78].forEach(function (f) { k.ball(0.055, k.mat('engine'), 0.42, ybot * f, -0.12, { seg: 10 }); });
    k.ball(0.055, k.mat('engine'), 0.42, ty, -0.12, { seg: 10 });
    k.anchor('label', [0.42, ybot * 0.55, -0.12]);
    sub('spray');
    var hy = -0.55;
    k.run([[-0.45, 0.8, -0.3], [-0.25, 0.8, -0.4], [-0.25, hy, -0.4]], 0.05, pm);
    k.cyl('x', 0.045, L - 0.4, pm, 0, hy, -0.4, { seg: 12 });                                   /* the spray header along the crown */
    var nz = [];
    for (i = 0; i < 9; i++) { nz.push([-L / 2 + 0.4 + i * (L - 0.8) / 8, hy - 0.08, -0.4]); }
    k.many(new T.ConeGeometry(0.045, 0.12, 8), k.mat('steel_mid'), nz);
    k.anchor('label', [-L / 2 + 0.6, hy, -0.4]);
    sub('stripping');
    var sx = 0.3, sz = -0.35;
    k.run([[sx, ybot - 0.3, sz], [sx, 0.45, sz], [0.45, 0.45, sz]], 0.04, pm);
    k.cone([sx, ybot - 0.3, sz], [0, -1, 0], 0.09, 0.1, pm);                                    /* the bell mouth in the sump */
    k.anchor('label', [sx, ybot * 0.3, sz]);
    sub('puddle');
    k.ring('y', 0.34, 0.022, k.mat('red'), 0, ybot - 0.12, 0, { seg: 24 });                     /* the coil that heats the puddle */
    k.run([[0.34, ybot - 0.12, 0], [0.34, ybot * 0.5, -0.2], [0.34, 0.4, -0.55]], 0.022, k.mat('red'));
    k.anchor('label', [0.34, ybot - 0.12, 0]);
    sub('sump');
    k.cyl('y', 0.55, 0.55, shell, 0, ybot - 0.27, 0, { seg: 28, open: true });
    k.cyl('y', 0.55, 0.04, fl, 0, ybot - 0.56, 0, { seg: 28 });
    k.cyl('y', 0.52, 0.4, k.mat('lng', { opacity: 0.7, clip: clip }), 0, ybot - 0.3, 0, { seg: 24 });
    k.box(1.04, 0.4, 0.004, k.mat('lng', { opacity: 0.8 }), 0, ybot - 0.3, 0);
    k.lines([0.55, ybot, 0, 0.55, ybot - 0.55, 0, -0.55, ybot, 0, -0.55, ybot - 0.55, 0], '#3f4a54');
    k.anchor('label', [0.4, ybot - 0.3, 0]);
    k.cur = self;
    k.anchor('label', [0, 1.8, 0]);
  });

  /* a fixed water spray system: a header with nozzles over what it wets, and the spray itself. kind "line" (default, over
     a manifold: len 8, along x) or "ring" (round a tank dome: r 1.6). h = the header's height over the deck (2.6); n nozzles;
     at = the header's centre on the deck. The state "<id>.on" lets the spray run */
  define('water_spray_system', function (k, p) {
    var self = k.cur, ring = p.kind === 'ring', h = num(p.h, 2.6), pm = k.mat('pipe'), dk = k.mat('steel_dark'), i;
    var nz = [], posts = [], len = num(p.len, 8), R = num(p.r, 1.6), N, a;
    if (ring) {
      N = Math.max(4, Math.round(num(p.n, 8)));
      var pts = [];
      for (i = 0; i <= 28; i++) { a = i / 28 * Math.PI * 2; pts.push([Math.cos(a) * R, h, Math.sin(a) * R]); }
      k.run(pts, 0.05, pm, { seg: 10 });
      for (i = 0; i < N; i++) { a = i / N * Math.PI * 2; nz.push([Math.cos(a) * R, h - 0.14, Math.sin(a) * R]); }
      var pb = num(p.post_base, 0), fd = p.feed || [-R - 0.9, 0], fa = Math.atan2(fd[1], fd[0]);
      [0, 2.1, 4.2].forEach(function (b) { k.cyl('y', 0.03, h - pb, dk, Math.cos(b) * R, (h + pb) / 2, Math.sin(b) * R, { seg: 8 }); });
      k.run([[R * Math.cos(fa), h, R * Math.sin(fa)], [fd[0], h, fd[1]], [fd[0], 0, fd[1]]], 0.06, pm);
      k.cyl('y', 0.11, 0.4, dk, fd[0], 1.1, fd[1], { seg: 14 });                                /* the deluge valve at the foot of the riser */
      k.cyl('y', 0.05, 0.3, k.mat('red'), fd[0], 1.45, fd[1], { seg: 10 });
    } else {
      N = Math.max(2, Math.round(num(p.n, Math.round(len / 1.2) + 1)));
      k.cyl('x', 0.05, len, pm, 0, h, 0, { seg: 12 });
      k.cyl('x', 0.085, 0.04, k.mat('flange'), -len / 2, h, 0, { seg: 14 });
      for (i = 0; i < N; i++) { nz.push([-len / 2 + 0.3 + i * (len - 0.6) / (N - 1), h - 0.14, 0]); }
      [-len / 2 + 0.2, 0, len / 2 - 0.2].forEach(function (x) {
        k.cyl('y', 0.03, h, dk, x, h / 2, -0.1, { seg: 8 });
        k.box(0.3, 0.02, 0.3, dk, x, 0.01, -0.1);
        k.box(0.1, 0.03, 0.14, dk, x, h - 0.07, -0.05);
      });
      k.run([[-len / 2 - 0.9, 0, 0], [-len / 2 - 0.9, h, 0], [-len / 2, h, 0]], 0.06, pm);
      k.cyl('y', 0.11, 0.4, dk, -len / 2 - 0.9, 1.1, 0, { seg: 14 });                           /* the deluge valve */
      k.cyl('y', 0.05, 0.3, k.mat('red'), -len / 2 - 0.9, 1.45, 0, { seg: 10 });
    }
    var stubs = nz.map(function (q) { return [q[0], q[1] + 0.08, q[2]]; });
    k.many(new T.CylinderGeometry(0.018, 0.018, 0.16, 8), pm, stubs);
    k.many(new T.CylinderGeometry(0.03, 0.045, 0.06, 10), dk, nz);
    k.many(new T.ConeGeometry(0.05, 0.03, 10), k.mat('steel'), nz.map(function (q) { return [q[0], q[1] - 0.045, q[2]]; }));
    var drop = num(p.drop, h - 0.2), rb = Math.min(1.3, drop * 0.45);
    var cg = new T.ConeGeometry(rb, drop, 20, 1, true); cg.rotateX(Math.PI);
    var fan = k.many(cg, k.basic('#bfe0f2', 0.16), nz.map(function (q) { return [q[0], q[1] - drop / 2, q[2]]; }), { cast: false });
    fan.userData.noPick = true; fan.castShadow = false;
    var nd = 14, dm = new T.Object3D(), ph = [], seed = 7;
    for (i = 0; i < nz.length * nd; i++) { seed = (seed * 1664525 + 1013904223) % 4294967296; ph.push([seed / 4294967296, ((seed >>> 8) % 1000) / 1000 * 6.283, 0.35 + ((seed >>> 4) % 650) / 1000]); }
    var dp = new T.InstancedMesh(k.track(new T.SphereGeometry(0.035, 6, 4)), k.basic('#e8f4fb', 0.9), nz.length * nd);
    dp.userData.noPick = true; dp.renderOrder = 9; k.g.add(dp); k.S.disposeLater.push(dp);
    function place(t) {
      var j, q, s, f;
      for (j = 0; j < nz.length; j++) {
        for (q = 0; q < nd; q++) {
          f = ph[j * nd + q]; s = (f[0] + t * 0.8) % 1;
          dm.position.set(nz[j][0] + Math.cos(f[1]) * rb * f[2] * s, nz[j][1] - s * drop, nz[j][2] + Math.sin(f[1]) * rb * f[2] * s);
          dm.scale.set(1, 1 + s, 1); dm.updateMatrix(); dp.setMatrixAt(j * nd + q, dm.matrix);
        }
      }
      dp.instanceMatrix.needsUpdate = true;
    }
    place(0);
    k.state(self.id + '.on', 0, function (v) { fan.visible = v > 0.5; dp.visible = v > 0.5; });
    k.anim(self.id, function (t, on) {
      if (!on) { fan.visible = false; dp.visible = false; return false; }
      fan.visible = true; dp.visible = true; place(reduce ? 0 : t);
      return !reduce;
    });
    k.anchor('label', [ring ? R : len / 2 - 0.2, h + 0.1, 0]);
  });

  /* the cargo control room (CCR): a cut-open room with the mimic panel on the back wall, a cargo console and a valve /
     ballast console with their screens and chairs, the ESD panel, the fire and gas cabinet, a door. size [w, h, d]
     (9, 3, 6); at = the floor's centre. Sub-parts: mimic, console, esd. The state "<id>.alarm" (0..1) turns the lamps red */
  define('cargo_control_room', function (k, p) {
    var self = k.cur, s = p.size || [9, 3, 6], W = s[0], H = s[1], D = s[2], i, blk = k.mat('steel_black'), cab = k.mat('cabinet');
    PART.room(k, { size: s, open: 'front', glass: ['right'], frames: 0, mat: p.mat });
    var z0 = -D / 2;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('mimic');
    var mx = -W * 0.12, my = 1.85;
    k.box(4.2, 1.4, 0.05, k.mat('screen'), mx, my, z0 + 0.03);
    k.box(4.3, 0.04, 0.07, k.mat('steel'), mx, my + 0.72, z0 + 0.05); k.box(4.3, 0.04, 0.07, k.mat('steel'), mx, my - 0.72, z0 + 0.05);
    var ln = [], gl = [], zz = z0 + 0.06, tx;
    for (i = 0; i < 4; i++) {
      tx = mx - 1.5 + i * 1.0;
      ln.push(tx - 0.32, my - 0.18, zz, tx + 0.32, my - 0.18, zz, tx + 0.32, my - 0.18, zz, tx + 0.32, my + 0.22, zz, tx + 0.32, my + 0.22, zz, tx - 0.32, my + 0.22, zz, tx - 0.32, my + 0.22, zz, tx - 0.32, my - 0.18, zz);
      gl.push(tx, my + 0.22, zz, tx, my + 0.52, zz, tx, my - 0.18, zz, tx, my - 0.5, zz);
      k.ball(0.04, k.mat('green'), tx, my + 0.4, zz, { seg: 8 }); k.ball(0.04, k.mat('green'), tx, my - 0.36, zz, { seg: 8 });
      k.box(0.5, 0.14, 0.01, k.mat('lng', { opacity: 0.8 }), tx, my - 0.1, zz);                  /* the level in each tank */
    }
    gl.push(mx - 1.5, my + 0.52, zz, mx + 1.5, my + 0.52, zz);
    k.lines(ln, '#b7c4cf'); k.lines(gl, '#e3b023');
    k.lines([mx - 1.5, my - 0.5, zz, mx + 1.5, my - 0.5, zz], '#5fb4ea');
    k.anchor('label', [mx, my + 0.8, z0 + 0.06]);
    sub('console');
    var cz = z0 + 2.4;
    [-1.9, 1.5].forEach(function (cx, n) {
      var cw = n ? 2.2 : 2.8;
      k.box(cw, 0.72, 0.9, cab, cx, 0.36, cz);
      k.box(cw + 0.06, 0.04, 0.96, k.mat('steel'), cx, 0.74, cz);
      var mons = n ? 2 : 3;
      for (i = 0; i < mons; i++) {
        var mxx = cx + (i - (mons - 1) / 2) * 0.78;
        k.box(0.62, 0.4, 0.04, blk, mxx, 1.08, cz - 0.15, { ry: 0 });
        k.box(0.56, 0.34, 0.01, k.mat('screen', { emissive: '#1a5a86', emissiveIntensity: 0.7 }), mxx, 1.08, cz - 0.125, { cast: false });
        k.cyl('y', 0.025, 0.3, blk, mxx, 0.9, cz - 0.15, { seg: 6 });
        k.box(0.44, 0.02, 0.15, blk, mxx, 0.77, cz + 0.2);
      }
      for (i = 0; i < 2; i++) {                                                                  /* a chair for each console */
        var chx = cx + (i - 0.5) * 1.0;
        k.box(0.46, 0.07, 0.46, blk, chx, 0.5, cz + 1.0); k.box(0.46, 0.5, 0.06, blk, chx, 0.82, cz + 1.25);
        k.cyl('y', 0.035, 0.45, k.mat('steel'), chx, 0.25, cz + 1.0, { seg: 8 });
        k.cyl('y', 0.26, 0.04, blk, chx, 0.03, cz + 1.0, { seg: 5 });
      }
    });
    k.anchor('label', [-1.9, 1.5, cz - 0.1]);
    sub('esd');
    var ex0 = W / 2 - 0.9, lamp = k.mat('green', { emissive: '#0a3a22', emissiveIntensity: 0.8 });
    k.box(0.9, 1.9, 0.5, cab, ex0, 0.95, z0 + 0.3);
    k.box(0.9, 0.18, 0.51, k.mat('red'), ex0, 1.82, z0 + 0.3, { cast: false });
    k.box(0.8, 0.5, 0.02, k.mat('panel'), ex0, 1.4, z0 + 0.56);
    for (i = 0; i < 6; i++) { k.ball(0.028, lamp, ex0 - 0.3 + i * 0.12, 1.5, z0 + 0.575, { seg: 8 }); }
    for (i = 0; i < 3; i++) {
      k.cyl('z', 0.07, 0.05, k.mat('yellow'), ex0 - 0.25 + i * 0.25, 0.9, z0 + 0.57, { seg: 18 });
      k.cyl('z', 0.05, 0.08, k.mat('red'), ex0 - 0.25 + i * 0.25, 0.9, z0 + 0.6, { seg: 18 });
    }
    k.anchor('label', [ex0, 1.95, z0 + 0.3]);
    k.cur = self;
    k.box(0.85, 1.8, 0.4, cab, -W / 2 + 1.6, 0.9, z0 + 0.3);                                     /* the fire and gas cabinet */
    k.box(0.86, 0.1, 0.41, k.mat('amber'), -W / 2 + 1.6, 1.62, z0 + 0.3, { cast: false });
    k.box(0.06, 2.0, 0.9, k.mat('steel'), -W / 2 + 0.05, 1.0, D / 2 - 1.0);                      /* the door */
    k.box(0.07, 0.1, 0.08, blk, -W / 2 + 0.09, 1.0, D / 2 - 0.65);
    k.anchor('label', [0, H + 0.1, 0]);
    var l0 = lamp.color.clone(), l1 = k.col(HAZARD), e0 = lamp.emissive.clone(), e1 = k.col(HAZARD);
    k.state(self.id + '.alarm', 0, function (v) {
      lamp.color.copy(l0).lerp(l1, v); lamp.emissive.copy(e0).lerp(e1, v);
      if (lamp.userData.c0) { lamp.userData.c0.copy(lamp.color); }
    });
  });

  /* the flue-gas inert gas generator (IGG), the scrubber cut open: the burner on top, the combustion chamber with its
     flue, the sprayers, the demister, the water seal below; the gas goes through the blower, the cooler / dryer, two check
     valves and a flange; an oxygen analyser samples the line. Gas flows +x. Sub-parts: scrubber, burner, seal, blower,
     cooler, analyser. kind "dry_air": a dry-air plant instead (compressor, receiver, two desiccant towers, dew-point
     meter). at = the unit's base centre; the state "<id>.on" lights the flame and runs the sprayers */
  define('inert_gas_generator', function (k, p) {
    var self = k.cur, dry = p.kind === 'dry_air', dark = k.mat('steel_dark'), ste = k.mat('steel'), pm = k.mat('pipe'), cab = k.mat('cabinet');
    var blk = k.mat('steel_black'), found = k.mat('foundation'), i, mid = k.mat('steel_mid');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    function valve(x, y, z) {
      k.cyl('x', 0.13, 0.3, dark, x, y, z, { seg: 14 }); k.cyl('y', 0.03, 0.28, mid, x, y + 0.2, z, { seg: 6 });
      k.ring('y', 0.11, 0.015, k.mat('red'), x, y + 0.34, z, { seg: 14 });
    }
    function check(x, y, z) { k.cyl('x', 0.14, 0.34, dark, x, y, z, { seg: 14 }); k.cone([x + 0.1, y, z], [1, 0, 0], 0.07, 0.14, ste); }
    if (dry) {
      var tw = [[0, 0], [1.1, 0]];
      sub('compressor');
      k.box(1.8, 0.2, 1.1, found, -2.2, 0.1, 0); k.cyl('x', 0.38, 1.0, k.mat('engine'), -2.4, 0.65, 0, { seg: 24 });
      k.cyl('x', 0.3, 0.8, mid, -1.7, 0.6, 0, { seg: 20 }); k.box(0.6, 0.6, 0.6, k.mat('engine_dark'), -2.9, 0.5, 0);
      k.anchor('label', [-2.4, 0.98, 0]);
      sub('towers');
      tw.forEach(function (c) {
        k.cyl('y', 0.38, 2.2, cab, c[0], 1.3, c[1], { seg: 24 });
        k.cyl('y', 0.4, 0.06, ste, c[0], 2.43, c[1], { seg: 24 }); k.cyl('y', 0.4, 0.06, ste, c[0], 0.2, c[1], { seg: 24 });
        k.box(0.1, 0.4, 0.04, k.mat('window'), c[0], 1.5, c[1] + 0.38);
        for (i = 0; i < 3; i++) { k.cyl('y', 0.04, 0.5, ste, c[0] + (i - 1) * 0.1, 0.16, c[1] - 0.3, { seg: 6 }); }
      });
      k.anchor('label', [0, 1.9, 0.38]);                                                         /* on the first tower's face */
      sub('receiver');
      k.cyl('x', 0.3, 1.8, mid, -0.4, 0.5, 1.0, { seg: 22 });                                   /* the air receiver */
      k.cyl('y', 0.05, 0.2, mid, -1.0, 0.1, 1.0, { seg: 8 }); k.cyl('y', 0.05, 0.2, mid, 0.2, 0.1, 1.0, { seg: 8 });
      k.run([[0.5, 0.5, 1.0], [0.55, 0.5, 1.0], [0.55, 0.5, 0], [0.55, 0.2, 0]], 0.04, pm);
      k.anchor('label', [-0.4, 0.8, 1.0]);
      sub('towers');
      k.run([[-1.2, 0.6, 0], [-1.2, 2.7, 0], [1.1, 2.7, 0], [1.1, 2.43, 0]], 0.05, pm);
      k.run([[-1.2, 0.2, 0], [0, 0.2, 0], [1.1, 0.2, 0]], 0.05, pm);
      k.run([[0, 2.43, 0], [0, 2.7, 0]], 0.05, pm);
      k.run([[1.5, 0.2, 0], [3.2, 0.2, 0]], 0.07, pm);
      check(2.3, 0.2, 0); valve(2.8, 0.2, 0); k.cyl('x', 0.15, 0.04, k.mat('flange'), 3.2, 0.2, 0, { seg: 14 });
      sub('dewpoint');
      k.box(0.45, 0.6, 0.3, cab, 3.0, 1.1, 0.7); k.box(0.3, 0.14, 0.02, k.mat('screen'), 3.0, 1.25, 0.86);
      k.run([[2.9, 0.2, 0], [2.9, 0.8, 0.62]], 0.012, pm);
      k.cyl('y', 0.03, 0.8, mid, 3.1, 0.4, 0.7, { seg: 8 });                                    /* its post */
      k.anchor('label', [3.0, 1.36, 0.7]);
      k.cur = self; k.anchor('label', [0, 2.9, 0]);
      return;
    }
    var clip = [k.clip([0, 0, -1], 0)], ex = { clip: clip }, yb = 1.8, R = 0.8;
    var shell = M(k, p, 'shell', ex), fl = k.mat('flange', ex), lin = k.mat('insulation', ex);
    sub('scrubber');
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (c) {
      k.box(0.16, yb, 0.16, dark, c[0] * 0.62, yb / 2, c[1] * 0.62); k.box(0.34, 0.03, 0.34, found, c[0] * 0.62, 0.015, c[1] * 0.62);
    });
    k.cyl('y', R, 3.1, shell, 0, yb + 1.55, 0, { seg: 32, open: true });
    var bg = new T.SphereGeometry(R, 32, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2); bg.scale(1, 0.4, 1);
    k.add(bg, shell, 0, yb, 0);
    k.cyl('y', R + 0.03, 0.08, fl, 0, yb + 3.14, 0, { seg: 32 });
    k.cyl('y', 0.4, 2.05, lin, 0, yb + 2.05, 0, { seg: 24, open: true });                       /* the combustion chamber's lining */
    k.cyl('y', 0.4, 0.8, dark, 0, yb + 0.62, 0, { seg: 24, open: true, r2: 0.18 });             /* the flue narrowing to the water */
    var dsh = new T.Shape(); dsh.absarc(0, 0, R * 0.97, 0, Math.PI * 2, false);
    var dh = new T.Path(); dh.absarc(0, 0, 0.42, 0, Math.PI * 2, true); dsh.holes.push(dh);
    var dg = new T.ExtrudeGeometry(dsh, { depth: 0.18, bevelEnabled: false, curveSegments: 28 }); dg.rotateX(Math.PI / 2);
    k.add(dg, k.mat('steel', ex), 0, yb + 2.1, 0);                                              /* the demister */
    k.lines([-0.78, yb + 2.0, 0, -0.42, yb + 2.0, 0, 0.78, yb + 2.0, 0, 0.42, yb + 2.0, 0], '#3f4a54');
    k.ring('y', 0.6, 0.03, pm, 0, yb + 1.45, 0, { seg: 24 });                                   /* the sprayers' ring and heads */
    var sp = []; for (i = 0; i < 8; i++) { sp.push([Math.cos(i / 8 * 6.283) * 0.6, yb + 1.38, Math.sin(i / 8 * 6.283) * 0.6]); }
    k.many(new T.ConeGeometry(0.05, 0.1, 8), ste, sp);
    var sw = k.mat('lng', { opacity: 0.65, clip: clip });
    k.cyl('y', R * 0.98, 0.3, sw, 0, yb + 0.12, 0, { seg: 28 });                                 /* the water in the scrubber's bottom */
    k.box(R * 1.96, 0.3, 0.004, k.mat('lng', { opacity: 0.8 }), 0, yb + 0.12, 0);
    k.run([[-1.9, yb + 1.45, -0.2], [-R, yb + 1.45, -0.2]], 0.05, pm);                          /* sea water in */
    k.cyl('x', 0.13, 0.9, dark, R + 0.45, yb + 2.4, 0, { seg: 20 });                            /* the gas outlet */
    k.cyl('x', 0.22, 0.04, fl, R + 0.02, yb + 2.4, 0, { seg: 20 });
    k.lines([-R, yb, 0, -R, yb + 3.1, 0, R, yb, 0, R, yb + 3.1, 0], '#3f4a54');
    k.anchor('label', [0.0, yb + 1.7, R]);
    sub('burner');
    k.cyl('y', 0.2, 0.55, dark, 0, yb + 3.5, 0, { seg: 20 });
    k.cyl('y', 0.26, 0.05, fl, 0, yb + 3.2, 0, { seg: 20 });
    k.cyl('y', 0.14, 0.12, k.mat('engine'), 0.0, yb + 3.84, 0, { seg: 16 });
    k.run([[-1.9, yb + 3.5, 0], [-0.2, yb + 3.5, 0]], 0.07, k.mat('steel'));                    /* the air duct */
    k.run([[-1.9, yb + 3.85, 0], [-0.4, yb + 3.85, 0], [-0.4, yb + 3.7, 0]], 0.03, k.mat('amber'));   /* the oil line */
    k.cyl('z', 0.3, 0.3, k.mat('engine'), -2.1, yb + 3.5, 0, { seg: 20 }); k.cyl('x', 0.22, 0.5, k.mat('engine_dark'), -2.5, yb + 3.5, 0, { seg: 16 });
    var fg = new T.ConeGeometry(0.17, 0.95, 16, 1, true); fg.rotateX(Math.PI);
    var flame = k.add(fg, k.basic('#f08a24', 0.85), 0, yb + 2.55, 0, { cast: false, keep: true, noPick: true });
    var fin = k.add(new T.ConeGeometry(0.09, 0.6, 12, 1, true), k.basic('#ffd15c', 0.9), 0, yb + 2.7, 0, { cast: false, keep: true, noPick: true });
    fin.rotation.x = Math.PI;
    k.anchor('label', [0, yb + 4.05, 0]);
    sub('seal');
    k.cyl('y', 0.12, 0.7, dark, 0, 1.0, 0, { seg: 14 });
    k.cyl('y', 0.34, 0.6, shell, 0, 0.35, 0, { seg: 20, open: true });
    k.cyl('y', 0.34, 0.04, fl, 0, 0.05, 0, { seg: 20 });
    k.cyl('y', 0.32, 0.32, k.mat('lng', { opacity: 0.65, clip: clip }), 0, 0.2, 0, { seg: 18 });
    k.box(0.64, 0.32, 0.004, k.mat('lng', { opacity: 0.8 }), 0, 0.2, 0);
    k.run([[0.32, 0.4, 0], [0.8, 0.4, -0.6], [1.3, 0.4, -0.6]], 0.06, pm);
    k.anchor('label', [0.0, 0.6, 0.34]);
    sub('blower');
    var gy = yb + 2.4;
    k.run([[R + 0.9, gy, 0], [2.4, gy, 0], [2.4, 0.9, 0], [2.9, 0.9, 0]], 0.13, pm);
    k.cyl('z', 0.42, 0.34, k.mat('engine'), 3.2, 0.9, 0, { seg: 28 });
    k.cyl('y', 0.14, 0.5, pm, 3.2, 1.35, 0.0, { seg: 14 });
    k.cyl('x', 0.28, 1.0, k.mat('engine_dark'), 4.0, 0.8, 0, { seg: 22 });
    k.box(2.0, 0.12, 0.9, found, 3.6, 0.06, 0);
    k.anchor('label', [3.2, 1.35, 0]);
    sub('cooler');
    k.run([[3.2, 1.6, 0], [3.2, 2.0, 0], [4.6, 2.0, 0]], 0.13, pm);
    var cv = new T.CylinderGeometry(0.42, 0.42, 1.9, 28); cv.rotateZ(Math.PI / 2);
    k.add(cv, k.mat({ color: '#b8c3cc', rough: 0.38, metal: 0.55 }), 5.7, 2.0, 0);
    [5.0, 6.4].forEach(function (x) { k.box(0.1, 0.6, 0.9, mid, x, 1.45, 0); });
    k.cyl('x', 0.44, 0.1, mid, 4.75, 2.0, 0, { seg: 28 }); k.cyl('x', 0.44, 0.1, mid, 6.65, 2.0, 0, { seg: 28 });
    k.run([[6.7, 2.0, 0], [7.6, 2.0, 0]], 0.13, pm);
    check(7.9, 2.0, 0); check(8.4, 2.0, 0);
    k.cyl('x', 0.2, 0.05, k.mat('flange'), 9.0, 2.0, 0, { seg: 16 });
    k.run([[8.6, 2.0, 0], [9.0, 2.0, 0]], 0.13, pm);
    k.anchor('label', [5.7, 2.5, 0]);
    k.cur = self;
    sub('analyser');
    k.box(0.7, 0.9, 0.45, cab, 1.9, 3.8, 0.8); k.box(0.34, 0.18, 0.02, k.mat('screen'), 1.9, 3.95, 1.03);
    k.lines([R + 0.5, gy, 0, R + 0.5, gy + 0.4, 0.8, 1.9, gy + 0.4, 0.8, 1.9, 3.35, 0.8], '#8d98a3', { dash: 0.1 });
    k.anchor('label', [1.9, 4.4, 0.8]);
    k.cur = self;
    valve(3.0, gy, 0);
    k.run([[R + 1.3, gy, 0], [R + 1.3, gy + 1.0, 0]], 0.08, pm); k.cone([R + 1.3, gy + 1.5, 0], [0, 1, 0], 0.1, 0.3, k.mat('steel_black'));
    k.anchor('label', [3.5, 4.8, 0]);
    k.state(self.id + '.on', 0, function (v) { flame.visible = v > 0.5; fin.visible = v > 0.5; });
    k.anim(self.id, function (t, on) {
      flame.visible = !!on; fin.visible = !!on;
      if (!on) { return false; }
      var f = reduce ? 1 : 1 + 0.12 * Math.sin(t * 13) * Math.sin(t * 5.3);
      flame.scale.set(1 + (f - 1) * 0.5, f, 1 + (f - 1) * 0.5); fin.scale.set(1, 2 - f, 1);
      return !reduce;
    });
  });

  /* the ESD link between ship and shore: the ship's junction box on its post at the manifold, the shore's box across the
     gap, the electric umbilical and the pneumatic hose that hang between their sockets, and the hand pendant with its
     red button. span = the gap along x (6 m), drop = how much lower the shore box stands (0). at = the ship box's foot.
     Sub-parts: ship_box, shore_box, cable, hose, pendant. The state "<id>.trip" (0..1) turns the link lamps red */
  define('esd_shore_link', function (k, p) {
    var self = k.cur, span = num(p.span, 6), drop = num(p.drop, 0), cab = k.mat('cabinet'), dk = k.mat('steel_dark'), blk = k.mat('steel_black');
    var lamp = k.mat('green', { emissive: '#0a3a22', emissiveIntensity: 0.8 }), ste = k.mat('steel'), rub = k.mat('rubber'), i;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    function jbox(x, y0, n) {
      sub(n);
      k.box(0.5, 0.06, 0.4, k.mat('foundation'), x, y0 + 0.03, 0);
      k.cyl('y', 0.05, 0.95, dk, x, y0 + 0.5, 0, { seg: 10 });
      k.box(0.5, 0.6, 0.28, cab, x, y0 + 1.25, 0);
      k.box(0.46, 0.56, 0.02, k.mat('panel'), x, y0 + 1.25, 0.15);
      k.box(0.52, 0.06, 0.3, k.mat('yellow'), x, y0 + 1.58, 0, { cast: false });
      k.ball(0.03, lamp, x - 0.12, y0 + 1.38, 0.17, { seg: 8 }); k.ball(0.03, lamp, x - 0.04, y0 + 1.38, 0.17, { seg: 8 });
      k.box(0.16, 0.06, 0.01, k.mat('screen'), x + 0.12, y0 + 1.38, 0.162);
      [-0.1, 0.1].forEach(function (o) {
        k.cyl('y', 0.05, 0.08, blk, x + o, y0 + 0.91, 0.02, { seg: 18 });                        /* the sockets, facing down */
        k.cyl('y', 0.058, 0.02, ste, x + o, y0 + 0.945, 0.02, { seg: 18 });
      });
      k.anchor('label', [x, y0 + 1.75, 0]);
    }
    jbox(0, 0, 'ship_box');
    jbox(span, -drop, 'shore_box');
    function sag(x0, y0, x1, y1, d, z) {
      var pts = [];
      for (i = 0; i <= 10; i++) { var t = i / 10; pts.push([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 4 * d * t * (1 - t), z]); }
      return pts;
    }
    sub('cable');
    k.cyl('y', 0.04, 0.12, blk, 0.1, 0.82, 0.02, { seg: 14 }); k.cyl('y', 0.05, 0.03, ste, 0.1, 0.89, 0.02, { seg: 14 });
    k.cyl('y', 0.04, 0.12, blk, span + 0.1, 0.82 - drop, 0.02, { seg: 14 }); k.cyl('y', 0.05, 0.03, ste, span + 0.1, 0.89 - drop, 0.02, { seg: 14 });
    k.tube(sag(0.1, 0.76, span + 0.1, 0.76 - drop, 0.55, 0.02), 0.025, rub, { seg: 8 });
    k.anchor('label', [span / 2, 0.55 - drop / 2, 0.02]);
    sub('hose');
    k.cyl('y', 0.04, 0.1, k.mat('cold'), -0.1, 0.83, 0.02, { seg: 12 }); k.cyl('y', 0.04, 0.1, k.mat('cold'), span - 0.1, 0.83 - drop, 0.02, { seg: 12 });
    k.tube(sag(-0.1, 0.78, span - 0.1, 0.78 - drop, 0.7, 0.14), 0.03, k.mat('cold'), { seg: 8 });
    k.anchor('label', [span / 2, 0.4 - drop / 2, 0.14]);
    sub('pendant');
    k.tube([[0.2, 0.9, 0.12], [0.3, 0.55, 0.25], [0.45, 0.2, 0.4], [0.55, 0.09, 0.5]], 0.014, rub, { seg: 6 });
    k.box(0.1, 0.2, 0.08, k.mat('yellow'), 0.6, 0.1, 0.52);
    k.cyl('z', 0.034, 0.03, k.mat('red'), 0.6, 0.12, 0.575, { seg: 14 });
    k.anchor('label', [0.6, 0.26, 0.52]);
    k.cur = self;
    k.anchor('label', [span / 2, 1.9, 0]);
    var l0 = lamp.color.clone(), l1 = k.col(HAZARD), e0 = lamp.emissive.clone();
    k.state(self.id + '.trip', 0, function (v) {
      lamp.color.copy(l0).lerp(l1, v); lamp.emissive.copy(e0).lerp(l1, v);
      if (lamp.userData.c0) { lamp.userData.c0.copy(lamp.color); }
    });
  });

  /* a deck foam system: the foam concentrate tank (cut open) with its level glass, the foam pump, the proportioner (a
     venturi cut open: water in, concentrate drawn into the throat), the line to the deck foam monitor on its tower, and a
     foam applicator on a rack. Water and foam run +x. Sub-parts: tank, pump, proportioner, monitor, applicator. at = the
     tank's base centre; the state "<id>.on" throws the foam from the monitor and lays a blanket */
  define('foam_system', function (k, p) {
    var self = k.cur, clip = [k.clip([0, 0, -1], 0)], ex = { clip: clip }, shell = M(k, p, 'shell', ex), pm = k.mat('pipe'), dk = k.mat('steel_dark');
    var ste = k.mat('steel'), fc = k.mat('insulation'), i, yb = 0.15, red = k.mat('red'), mid = k.mat('steel_mid');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('tank');
    k.box(1.8, yb, 1.8, k.mat('foundation'), 0.2, yb / 2, 0);
    k.cyl('y', 0.62, 1.5, shell, 0, yb + 0.75, 0, { seg: 32, open: true });
    var hg = new T.SphereGeometry(0.62, 32, 8, 0, Math.PI * 2, 0, Math.PI / 2); hg.scale(1, 0.3, 1);
    k.add(hg, shell, 0, yb + 1.5, 0);
    k.cyl('y', 0.6, 0.04, k.mat('flange', ex), 0, yb + 0.02, 0, { seg: 32 });
    k.cyl('y', 0.6, 1.0, k.mat('insulation', ex), 0, yb + 0.52, 0, { seg: 28 });                /* the concentrate */
    k.box(1.2, 1.0, 0.004, fc, 0, yb + 0.52, 0);
    k.lines([0.62, yb, 0, 0.62, yb + 1.5, 0, -0.62, yb, 0, -0.62, yb + 1.5, 0], '#3f4a54');
    k.cyl('y', 0.1, 0.12, dk, 0, yb + 1.68, 0.0, { seg: 12 });                                  /* the filling cap */
    k.cyl('y', 0.02, 1.3, k.mat('glass', { opacity: 0.5 }), 0.78, yb + 0.7, 0.0, { seg: 8 });     /* the level glass */
    k.cyl('y', 0.012, 0.9, fc, 0.78, yb + 0.5, 0.0, { seg: 6 });
    k.run([[0.62, yb + 1.35, 0], [0.78, yb + 1.35, 0]], 0.02, pm); k.run([[0.62, yb + 0.15, 0], [0.78, yb + 0.15, 0]], 0.02, pm);
    k.anchor('label', [0, yb + 1.95, 0]);
    sub('pump');
    k.cur = self;
    var dec = new T.Shape(); dec.moveTo(-1.2, -2.2); dec.lineTo(8.6, -2.2); dec.lineTo(8.6, 2.6); dec.lineTo(-1.2, 2.6); dec.lineTo(-1.2, -2.2);
    var dg = new T.ExtrudeGeometry(dec, { depth: 0.12, bevelEnabled: false }); dg.rotateX(Math.PI / 2);
    k.add(dg, k.mat('deck'), 0, 0.0, 0, { cast: false });                                       /* the deck it all stands on */
    sub('pump');
    k.run([[0.62, yb + 0.25, 0], [1.0, yb + 0.25, 0], [1.0, yb + 0.25, 0.7], [1.25, yb + 0.25, 0.7]], 0.05, fc);   /* concentrate from the tank to the pump */
    k.box(1.3, 0.1, 0.8, k.mat('foundation'), 1.75, yb + 0.05, 0.7);
    k.cyl('z', 0.2, 0.3, k.mat('engine'), 1.45, yb + 0.3, 0.7, { seg: 28 });                    /* the pump's casing and motor */
    k.cyl('x', 0.17, 0.6, k.mat('engine_dark'), 1.95, yb + 0.3, 0.7, { seg: 22 });
    k.run([[1.45, yb + 0.5, 0.7], [1.45, 0.55, 0.7], [3.3, 0.55, 0.7], [3.3, 0.55, 0.0], [3.3, 0.92, 0.0]], 0.04, fc);   /* and from the pump up to the throat */
    k.anchor('label', [1.7, yb + 0.6, 0.7]);
    sub('proportioner');
    var wy = 1.0, vx = 3.2, cm = k.mat('steel_mid', ex);
    k.run([[-0.9, 0.12, -1.3], [2.0, 0.12, -1.3], [2.0, wy, -1.3], [2.0, wy, 0]], 0.1, pm);       /* the fire main, in */
    k.cyl('x', 0.1, 0.4, pm, 2.3, wy, 0, { seg: 20 }); k.cyl('x', 0.16, 0.04, k.mat('flange'), 2.1, wy, 0, { seg: 20 });
    k.cyl('x', 0.1, 0.3, cm, vx - 0.55, wy, 0, { seg: 20, open: true });
    k.cyl('x', 0.1, 0.4, cm, vx - 0.2, wy, 0, { seg: 20, open: true, r2: 0.04 });
    k.cyl('x', 0.04, 0.2, cm, vx + 0.1, wy, 0, { seg: 16, open: true });
    k.cyl('x', 0.04, 0.4, cm, vx + 0.4, wy, 0, { seg: 20, open: true, r2: 0.1 });
    k.cyl('x', 0.1, 0.3, cm, vx + 0.75, wy, 0, { seg: 20, open: true });
    k.cyl('y', 0.035, 0.12, fc, vx + 0.1, wy - 0.06, 0, { seg: 10 });
    k.lines([vx - 0.7, wy + 0.1, 0, vx - 0.4, wy + 0.1, 0, vx - 0.4, wy + 0.1, 0, vx - 0.0, wy + 0.04, 0, vx - 0.0, wy + 0.04, 0, vx + 0.2, wy + 0.04, 0, vx + 0.2, wy + 0.04, 0, vx + 0.6, wy + 0.1, 0, vx + 0.6, wy + 0.1, 0, vx + 0.9, wy + 0.1, 0], '#3f4a54');
    k.ring('y', 0.07, 0.012, red, 3.3, 0.7, 0, { seg: 12 });                                    /* the metering valve in the concentrate line */
    k.anchor('label', [vx + 0.1, wy + 0.25, 0]);
    sub('monitor');
    var tx = 5.3, ty = 2.2;
    k.run([[vx + 0.9, wy, 0], [tx, wy, 0], [tx, ty - 0.1, 0]], 0.09, pm);
    k.box(0.6, 0.06, 0.6, dk, tx, 0.03, 0); k.cyl('y', 0.14, 0.2, dk, tx, ty, 0, { seg: 16 });
    k.seg([tx, ty, 0], [tx + 0.75, ty + 0.35, 0], 0.07, ste);
    k.cone([tx + 0.95, ty + 0.44, 0], [0.86, 0.4, 0], 0.11, 0.25, dk);
    k.cyl('y', 0.025, 0.5, mid, tx - 0.2, ty + 0.3, 0.1, { seg: 6 }); k.box(0.3, 0.03, 0.03, red, tx - 0.2, ty + 0.55, 0.1);
    k.anchor('label', [tx + 0.5, ty + 0.7, 0]);
    sub('applicator');
    k.box(0.08, 0.7, 0.08, dk, 3.1, 0.35, 1.7); k.box(0.08, 0.7, 0.08, dk, 4.4, 0.35, 1.7); k.box(1.5, 0.05, 0.12, dk, 3.75, 0.7, 1.7);
    k.cyl('x', 0.04, 1.1, ste, 3.7, 0.78, 1.7, { seg: 12 });
    k.cyl('x', 0.07, 0.2, k.mat('trim'), 4.35, 0.8, 1.7, { seg: 12, r2: 0.055 });
    k.cyl('y', 0.02, 0.22, ste, 3.4, 0.9, 1.7, { seg: 6 });
    k.cyl('y', 0.06, 0.5, pm, 0.6, 0.35, -1.3, { seg: 10 });                                    /* a hydrant off the fire main */
    k.ring('y', 0.09, 0.012, red, 0.6, 0.62, -1.3, { seg: 12 });
    k.tube([[3.15, 0.8, 1.7], [2.7, 0.2, 1.7], [2.2, 0.03, 1.2], [1.0, 0.03, -0.4], [0.68, 0.3, -1.25]], 0.03, k.mat('rubber'), { seg: 8 });
    k.anchor('label', [3.7, 1.0, 1.7]);
    k.cur = self;
    var x0 = tx + 1.05, y0 = ty + 0.5, reach = num(p.reach, 10), rise = num(p.rise, 1.6), N = 70, dm = new T.Object3D(), ph = [], seed = 11;
    for (i = 0; i < N; i++) { seed = (seed * 1664525 + 1013904223) % 4294967296; ph.push([seed / 4294967296, ((seed >>> 8) % 1000) / 500 - 1, ((seed >>> 4) % 1000) / 500 - 1]); }
    var fm = new T.InstancedMesh(k.track(new T.SphereGeometry(0.07, 7, 5)), k.basic('#f4f7fa', 0.92), N);
    fm.userData.noPick = true; fm.renderOrder = 9; k.g.add(fm); k.S.disposeLater.push(fm);
    var bl = [];
    for (i = 0; i < 9; i++) { bl.push({ at: [x0 + reach * (0.9 + (i % 3) * 0.05), 0.12, (i % 3 - 1) * 0.9 + (i > 4 ? 0.3 : -0.3)], s: [1.2, 0.35, 1.2] }); }
    var blanket = k.many(new T.SphereGeometry(0.5, 10, 6), k.mat({ color: '#f4f7fa', rough: 0.95, metal: 0 }), bl, { cast: false });
    blanket.userData.noPick = true;
    function place(t) {
      var j, u, f, sc;
      for (j = 0; j < N; j++) {
        f = ph[j]; u = (f[0] + t * 0.7) % 1; sc = 0.5 + u * 1.3;
        dm.position.set(x0 + u * reach, y0 + rise * 4 * u * (1 - u) - (y0 - 0.1) * u * u, f[1] * 0.25 * u + f[2] * 0.1);
        dm.scale.set(sc, sc, sc); dm.updateMatrix(); fm.setMatrixAt(j, dm.matrix);
      }
      fm.instanceMatrix.needsUpdate = true;
    }
    place(0);
    k.state(self.id + '.on', 0, function (v) { fm.visible = v > 0.5; blanket.visible = v > 0.5; });
    k.anim(self.id, function (t, on) {
      fm.visible = !!on; blanket.visible = !!on;
      if (!on) { return false; }
      place(reduce ? 0 : t);
      return !reduce;
    });
    k.anchor('label', [3.0, 2.4, 0]);
  });

  /* -------------------------------------------------------------------- cargo machinery (batch 2) */
  /* a deepwell cargo pump in its tank, cut open: motor and gland on the tank top, the discharge column down to the
     bottom with its line shaft and bearing spiders, the three-stage pump and the suction bell in the sump. depth
     (5) is the drop from the tank top (draw shortened: a real one is 20 m or more); at = the tank top's centre, y = 0.
     the state "<id>.on" turns the shaft and the impellers */
  define('deepwell_pump', function (k, p) {
    var self = k.cur, D = num(p.depth, 5), cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)];
    var ex = cut ? { clip: cut, double: true } : { double: true }, i;
    var body = M(k, p, 'steel_mid', ex), dark = k.mat('steel_dark', ex), fl = k.mat('flange'), ste = k.mat('steel'), pm = k.mat('pipe');
    var mot = k.mat('engine'), blk = k.mat('steel_black'), liq = k.mat('lng', { opacity: 0.45, clip: cut || undefined });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    k.box(2.6, 0.06, 2.6, k.mat('deck', ex), 0, -0.03, 0);                                      /* the tank top */
    k.box(2.6, 0.08, 2.6, k.mat('deck', ex), 0, -D - 0.04, 0);                                   /* the tank bottom */
    k.box(0.02, D, 2.6, k.mat('glass', { opacity: 0.12 }), 1.3, -D / 2, 0, { cast: false });     /* the tank's walls, ghosted */
    k.box(2.6, D, 0.02, k.mat('glass', { opacity: 0.12 }), 0, -D / 2, -1.3, { cast: false });
    k.box(2.58, D * 0.62, 2.58, liq, 0, -D + D * 0.31, 0, { cast: false });                      /* the cargo */
    sub('motor');
    k.cyl('y', 0.34, 1.0, mot, 0, 1.6, 0, { seg: 28 });
    for (i = 0; i < 7; i++) { k.ring('y', 0.345, 0.012, k.mat('engine_dark'), 0, 1.15 + i * 0.14, 0, { seg: 24 }); }
    k.cyl('y', 0.3, 0.22, blk, 0, 2.21, 0, { seg: 24 });                                        /* the fan cover */
    k.box(0.3, 0.26, 0.26, k.mat('cabinet'), 0.42, 1.7, 0.08);                                  /* terminal box */
    k.ring('y', 0.07, 0.015, ste, 0, 2.36, 0, { seg: 12 });                                     /* lifting eye */
    k.anchor('label', [0, 2.4, 0]);
    sub('head');
    k.cyl('y', 0.58, 0.08, fl, 0, 0.04, 0, { seg: 32 });                                         /* the tank-top flange */
    k.cyl('y', 0.3, 0.8, body, 0, 0.5, 0, { seg: 28, open: true });                              /* the gland housing */
    k.cyl('y', 0.38, 0.06, fl, 0, 0.93, 0, { seg: 28 });
    k.cyl('y', 0.36, 0.1, dark, 0, 1.06, 0, { seg: 28 });
    k.cyl('y', 0.045, 0.7, ste, 0, 0.75, 0, { seg: 10 });                                       /* the shaft at the coupling */
    k.cyl('y', 0.12, 0.14, dark, 0, 0.7, 0, { seg: 16 });                                       /* coupling */
    k.cyl('y', 0.14, 0.1, k.mat('amber'), 0, 0.3, 0, { seg: 16 });                              /* the seal */
    k.run([[0.28, 0.52, 0], [1.0, 0.52, 0], [1.0, 0, 0.0]], 0.1, pm);                           /* the discharge line leaving the head */
    k.cyl('x', 0.15, 0.04, fl, 0.5, 0.52, 0, { seg: 18 });
    k.ball(0.06, k.mat('trim'), 0.65, 0.88, 0.0, { seg: 14 });                                  /* its pressure gauge */
    k.run([[0.65, 0.58, 0], [0.65, 0.84, 0]], 0.012, pm);
    k.anchor('label', [0.7, 0.55, 0]);
    sub('column');
    var L = D - 1.5;
    k.cyl('y', 0.22, L, body, 0, -L / 2, 0, { seg: 24, open: true });                            /* the discharge column */
    for (i = 0; i <= L; i += 1.5) { k.ring('y', 0.225, 0.02, fl, 0, -i, 0, { seg: 24 }); }       /* its joints */
    k.cyl('y', 0.24, 0.07, fl, 0, -0.02, 0, { seg: 24 });
    k.anchor('label', [0.22, -2.2, 0]);
    sub('shaft');
    k.cyl('y', 0.04, D - 0.4, ste, 0, -(D - 0.4) / 2 + 0.3, 0, { seg: 10 });                     /* the line shaft */
    for (i = 0.7; i < L; i += 1.5) { k.cyl('y', 0.075, 0.1, dark, 0, -i, 0, { seg: 12 }); k.ring('y', 0.14, 0.012, dark, 0, -i, 0, { seg: 12 }); }   /* bearing spiders */
    k.anchor('label', [0, -3.4, 0]);
    sub('pump');
    var yb = -D + 0.25, spin = k.push([0, 0, 0]);
    for (i = 0; i < 3; i++) {
      k.cyl('y', 0.2, 0.1, k.mat('stainless'), 0, yb + 0.6 + i * 0.36, 0, { seg: 18, keep: true });       /* an impeller */
      k.cyl('y', 0.08, 0.1, dark, 0, yb + 0.6 + i * 0.36, 0, { seg: 10, keep: true });
    }
    k.cone([0, yb + 0.14, 0], [0, -1, 0], 0.11, 0.22, k.mat('stainless'), { keep: true });         /* the inducer */
    k.pop();
    for (i = 0; i < 3; i++) {
      k.cyl('y', 0.31, 0.3, body, 0, yb + 0.6 + i * 0.36, 0, { seg: 24, open: true });           /* a stage casing */
      k.ring('y', 0.31, 0.014, fl, 0, yb + 0.76 + i * 0.36, 0, { seg: 24 });
    }
    k.cyl('y', 0.45, 0.28, dark, 0, yb + 0.1, 0, { seg: 24, open: true, r2: 0.3 });              /* the suction bell */
    k.cyl('y', 0.56, 0.95, dark, 0, yb + 0.15, 0, { seg: 24, open: true });                      /* the pump sump */
    k.cyl('y', 0.58, 0.05, fl, 0, yb - 0.3, 0, { seg: 24 });
    k.anchor('label', [0.3, yb + 0.85, 0]);
    k.cur = self;
    k.anchor('label', [0, 2.4, 0]);
    k.state(self.id + '.on', 0, function (v) { spin.visible = true; });
    k.anim(self.id, function (t, on) {
      if (!on) { return false; }
      spin.rotation.y = reduce ? 0 : t * 7; return !reduce;
    });
  });

  /* an eductor (jet pump) cut open along its axis: the driving nozzle, the suction chamber with its suction branch, the
     mixing throat and the diffuser. type "h" (suction branch at the side) as the maker's drawing; at = the nozzle's
     axis at the inlet flange's centre; the flow runs along +x. the driving water and the suction are drawn as arrows */
  define('eductor', function (k, p) {
    var self = k.cur, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)];
    var ex = cut ? { clip: cut, double: true } : { double: true }, i;
    var body = M(k, p, 'steel_mid', ex), dark = k.mat('steel_dark', ex), fl = k.mat('flange'), ste = k.mat('stainless', ex);
    var drv = k.mat('lng'), suc = k.mat('amber'), mix = k.mat({ color: '#9bd0e8', rough: 0.2, metal: 0 });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    function flange(x, y, z, r, axis) { k.cyl(axis, r, 0.04, fl, x, y, z, { seg: 22 }); for (i = 0; i < 8; i++) { var a = i / 8 * 6.283; k.ball(0.012, ste, x + (axis === 'x' ? 0 : Math.cos(a) * r * 0.82), y + (axis === 'y' ? 0 : Math.cos(a) * r * 0.82 * (axis === 'x' ? 1 : 0)), z + Math.sin(a) * r * 0.82 * (axis === 'y' ? 1 : (axis === 'x' ? 1 : 0)), { seg: 5 }); } }
    sub('nozzle');
    k.cyl('x', 0.08, 0.3, body, -0.95, 0, 0, { seg: 20, open: true });                          /* the driving inlet pipe */
    flange(-1.12, 0, 0, 0.17, 'x');
    k.cyl('x', 0.08, 0.4, dark, -0.55, 0, 0, { seg: 20, open: true, r2: 0.03 });                 /* the driving nozzle, narrowing */
    k.cyl('x', 0.2, 0.06, fl, -0.8, 0, 0, { seg: 24 });                                          /* the nozzle's flange into the chamber */
    k.cone([-0.62, 0, 0], [1, 0, 0], 0.05, 0.14, drv);                                           /* the driving water */
    k.cone([-0.92, 0, 0], [1, 0, 0], 0.05, 0.14, drv);
    k.anchor('label', [-0.9, 0.12, 0]);
    sub('suction');
    k.cyl('x', 0.21, 0.6, body, -0.45, 0, 0, { seg: 28, open: true });                           /* the suction chamber */
    k.cyl('y', 0.13, 0.55, body, -0.48, -0.4, 0, { seg: 22, open: true });                       /* the suction branch, down */
    flange(-0.48, -0.7, 0, 0.19, 'y');
    k.cone([-0.48, -0.1, 0], [0, 1, 0], 0.05, 0.14, suc);                                        /* what is sucked in */
    k.cone([-0.48, -0.45, 0], [0, 1, 0], 0.05, 0.14, suc);
    k.anchor('label', [-0.48, -0.7, 0]);
    sub('throat');
    k.cyl('x', 0.05, 0.55, body, 0.1, 0, 0, { seg: 20, open: true });                            /* the mixing throat */
    k.cyl('x', 0.07, 0.04, fl, -0.18, 0, 0, { seg: 20 });
    k.cone([0.2, 0, 0], [1, 0, 0], 0.035, 0.12, mix);
    k.anchor('label', [0.1, 0.1, 0]);
    sub('diffuser');
    k.cyl('x', 0.05, 0.95, body, 0.88, 0, 0, { seg: 24, open: true, r2: 0.15 });                 /* the diffuser widening to the discharge */
    flange(1.37, 0, 0, 0.23, 'x');
    k.cone([1.0, 0, 0], [1, 0, 0], 0.07, 0.16, mix);
    k.cone([0.62, 0, 0], [1, 0, 0], 0.045, 0.12, mix);
    k.anchor('label', [1.1, 0.16, 0]);
    k.cur = self;
    [0.25, 1.0].forEach(function (x) { k.box(0.16, 0.5, 0.3, k.mat('saddle'), x, -0.43, 0); });
    k.box(2.0, 0.04, 0.4, k.mat('foundation'), 0.15, -0.55 - 0.13, 0);
    k.anchor('label', [0.2, 0.3, 0]);
  });

  /* a shell-and-tube cargo heater cut open along its length: the tube bundle between two tube sheets, the baffles, the
     shell with its steam (hot water) inlet on top and outlet below, the channel head with the cargo inlet and outlet and
     its pass partition, the return head. at = the axis's centre; the axis runs along x, 0.95 m above the base */
  define('shell_tube_heater', function (k, p) {
    var self = k.cur, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)];
    var ex = cut ? { clip: cut, double: true } : { double: true }, i, j, ay = 0.95;
    var body = M(k, p, 'steel_mid', ex), fl = k.mat('flange'), ste = k.mat('stainless', ex), lag = k.mat('insulation', ex), dark = k.mat('steel_dark', ex);
    var cold = k.mat('cold'), hot = k.mat('red');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('shell');
    k.cyl('x', 0.5, 2.5, body, 0, ay, 0, { seg: 36, open: true });
    for (i = 0; i < 6; i++) { k.ring('x', 0.512, 0.012, k.mat('steel_dark'), -1.0 + i * 0.4, ay, 0, { seg: 36 }); }   /* the lagging's bands */
    k.cyl('x', 0.54, 2.3, lag, 0.0, ay, 0, { seg: 36, open: true });                            /* the lagging */
    [-0.8, 0.8].forEach(function (x) { k.box(0.2, 0.42, 0.7, k.mat('saddle'), x, 0.21, 0); k.box(0.34, 0.05, 0.8, k.mat('foundation'), x, 0.02, 0); });
    k.cyl('y', 0.11, 0.4, body, -0.7, ay + 0.65, 0, { seg: 20 }); k.cyl('y', 0.18, 0.04, fl, -0.7, ay + 0.85, 0, { seg: 20 });   /* the steam inlet */
    k.cyl('y', 0.08, 0.35, body, 0.8, 0.28 - 0.05, 0, { seg: 16 }); k.cyl('y', 0.14, 0.04, fl, 0.8, 0.0 + 0.05, 0, { seg: 16, keep: false });   /* condensate outlet */
    k.cone([-0.7, ay + 0.62, 0], [0, -1, 0], 0.07, 0.16, hot);
    k.anchor('label', [-0.7, ay + 0.9, 0]);
    sub('channel');
    k.cyl('x', 0.5, 0.5, body, -1.5, ay, 0, { seg: 36, open: true });
    k.cyl('x', 0.58, 0.06, fl, -1.24, ay, 0, { seg: 36 });
    k.cyl('x', 0.58, 0.06, fl, -1.78, ay, 0, { seg: 36 });
    k.cyl('x', 0.5, 0.03, dark, -1.8, ay, 0, { seg: 36 });                                       /* the channel cover */
    k.box(0.03, 0.02, 0.98, dark, -1.5, ay, 0);                                                  /* the pass partition */
    k.box(0.45, 0.02, 0.96, dark, -1.5, ay + 0.0, 0);
    k.cyl('y', 0.1, 0.35, body, -1.5, ay + 0.65, 0, { seg: 18 }); k.cyl('y', 0.17, 0.04, fl, -1.5, ay + 0.84, 0, { seg: 18 });     /* cargo in */
    k.cyl('y', 0.1, 0.35, body, -1.5, ay - 0.65, 0, { seg: 18 }); k.cyl('y', 0.17, 0.04, fl, -1.5, ay - 0.84, 0, { seg: 18 });     /* cargo out */
    k.cone([-1.5, ay + 0.64, 0], [0, -1, 0], 0.07, 0.16, cold);
    k.cone([-1.5, ay - 0.62, 0], [0, -1, 0], 0.07, 0.16, k.mat('lng'));
    k.anchor('label', [-1.5, ay + 0.9, 0]);
    sub('return');
    k.cyl('x', 0.5, 0.35, body, 1.55, ay, 0, { seg: 36, open: true });
    k.cyl('x', 0.58, 0.06, fl, 1.27, ay, 0, { seg: 36 });
    var hg = new T.SphereGeometry(0.5, 32, 8, 0, Math.PI * 2, 0, Math.PI / 2); hg.scale(1, 0.45, 1); hg.rotateZ(-Math.PI / 2);
    k.add(hg, body, 1.72, ay, 0);
    k.anchor('label', [1.7, ay + 0.5, 0]);
    sub('tubes');
    k.cyl('x', 0.5, 0.07, ste, -1.2, ay, 0, { seg: 36 });                                        /* the tube sheets */
    k.cyl('x', 0.5, 0.07, ste, 1.25, ay, 0, { seg: 36 });
    var pos = [];
    for (i = -4; i <= 4; i++) { for (j = -4; j <= 4; j++) { if (Math.sqrt(i * i + j * j) * 0.095 < 0.4 && Math.abs(j) > 0) { pos.push([0, ay + j * 0.095 - (j > 0 ? 0.0 : 0), i * 0.095]); } } }
    var tg = new T.CylinderGeometry(0.02, 0.02, 2.5, 8); tg.rotateZ(-Math.PI / 2);
    k.many(tg, ste, pos);                                                                         /* the tube bundle */
    sub('baffles');
    [-0.65, 0.0, 0.65].forEach(function (x, n) {                                                  /* each baffle leaves a window (top, bottom, top) */
      var g = new T.CylinderGeometry(0.47, 0.47, 0.02, 32, 1, false, 0, Math.PI * 2); g.rotateZ(-Math.PI / 2);
      var m = k.add(g, dark, x, ay + (n % 2 ? 0.0 : 0.0), 0);
    });
    k.cur = self;
    k.anchor('label', [0, ay + 0.9, 0]);
  });

  /* a reliquefaction plant on its skid: the boil-off gas compressor with its motor, the intercooler above, the
     horizontal condenser (cold, lagged), the receiver (separator) standing, the expansion valve and the lines that join
     them, in a frame with a platform and handrails. at = the skid's centre on the floor; 6.4 x 3.2 m; the gas
     comes in at the compressor (-x) and the liquid leaves the receiver (+x) */
  define('reliquefaction_plant', function (k, p) {
    var self = k.cur, i, dark = k.mat('steel_dark'), ste = k.mat('steel'), pm = k.mat('pipe'), found = k.mat('foundation'), fl = k.mat('flange');
    var body = M(k, p, 'steel_mid'), gas = k.mat('gas'), cold = k.mat('cold'), lag = k.mat('insulation'), mot = k.mat('engine'), red = k.mat('red');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    k.box(6.4, 0.18, 0.2, found, 0, 0.09, 1.5); k.box(6.4, 0.18, 0.2, found, 0, 0.09, -1.5);       /* the skid frame */
    for (i = 0; i < 5; i++) { k.box(0.16, 0.16, 3.2, found, -3.1 + i * 1.55, 0.09, 0); }
    [[-3.1, 1.5], [3.1, 1.5], [-3.1, -1.5], [3.1, -1.5], [0, 1.5], [0, -1.5]].forEach(function (c) { k.box(0.14, 3.0, 0.14, dark, c[0], 1.68, c[1]); });
    k.box(6.4, 0.12, 0.14, dark, 0, 3.12, 1.5); k.box(6.4, 0.12, 0.14, dark, 0, 3.12, -1.5);         /* the top frame */
    k.box(0.14, 0.12, 3.14, dark, -3.1, 3.12, 0); k.box(0.14, 0.12, 3.14, dark, 3.1, 3.12, 0);
    k.box(6.2, 0.04, 0.04, k.mat('yellow'), 0, 1.2, 1.5); k.box(6.2, 0.04, 0.04, k.mat('yellow'), 0, 1.65, 1.5);   /* handrails */
    k.box(2.2, 0.04, 1.4, k.mat('floor_dark'), -1.4, 2.0, -0.1);                                    /* the platform */
    sub('compressor');
    k.box(2.0, 0.1, 1.0, found, -2.0, 0.05, 0.1);                                                    /* the compressor's bedplate */
    k.box(1.0, 0.62, 0.8, body, -1.65, 0.45, 0.1); k.box(1.04, 0.08, 0.84, dark, -1.65, 0.8, 0.1);   /* the crankcase and its top plate */
    for (i = 0; i < 3; i++) { k.box(0.04, 0.5, 0.82, dark, -1.95 + i * 0.3, 0.45, 0.1); }              /* its stiffening ribs */
    k.box(0.4, 0.3, 0.05, k.mat('trim'), -1.65, 0.5, 0.52);                                         /* the inspection cover */
    [[-2.0, 0.17], [-1.4, 0.12]].forEach(function (c) {
      k.box(0.3, 0.3, 0.3, dark, c[0], 1.0, 0.1);                                                     /* the crosshead guide (distance piece) */
      k.cyl('y', c[1], 0.62, red, c[0], 1.4, 0.1, { seg: 20 });                                       /* a stage cylinder */
      k.ring('y', c[1] + 0.005, 0.012, ste, c[0], 1.18, 0.1, { seg: 20 }); k.ring('y', c[1] + 0.005, 0.012, ste, c[0], 1.62, 0.1, { seg: 20 });
      k.cyl('y', c[1] + 0.05, 0.16, ste, c[0], 1.78, 0.1, { seg: 20 });                               /* the cooler head ... */
      for (var f = 0; f < 5; f++) { k.ring('y', c[1] + 0.055, 0.012, ste, c[0], 1.72 + f * 0.03, 0.1, { seg: 20 }); }   /* ... with its fins */
      k.cyl('x', 0.06, 0.34, k.mat('engine'), c[0], 1.7, 0.1 + c[1] + 0.1, { seg: 12 });             /* the valve cover */
    });
    k.cyl('x', 0.45, 0.6, mot, -2.7, 0.62, 0.1, { seg: 28 });                                         /* the motor */
    for (i = 0; i < 4; i++) { k.ring('x', 0.455, 0.014, k.mat('engine_dark'), -2.9 + i * 0.13, 0.62, 0.1, { seg: 28 }); }
    k.box(0.5, 0.1, 0.7, dark, -2.7, 0.12, 0.1); k.box(0.26, 0.22, 0.24, k.mat('cabinet'), -2.65, 1.14, 0.1);   /* its feet and terminal box */
    k.cyl('x', 0.2, 0.28, k.mat('yellow'), -2.27, 0.62, 0.1, { seg: 18 });                            /* the coupling guard */
    k.cyl('x', 0.08, 0.5, ste, -2.3, 0.62, 0.1, { seg: 10 });                                         /* the shaft through the coupling */
    k.cyl('x', 0.38, 0.1, dark, -1.08, 0.62, 0.1, { seg: 24 });                                       /* the flywheel */
    k.anchor('label', [-1.7, 1.95, 0.1]);
    sub('cooler');
    k.cyl('x', 0.3, 1.5, k.mat('shell'), -1.4, 2.35, 0.2, { seg: 24 });                              /* the intercooler */
    k.cyl('x', 0.33, 0.06, fl, -2.12, 2.35, 0.2, { seg: 24 }); k.cyl('x', 0.33, 0.06, fl, -0.68, 2.35, 0.2, { seg: 24 });
    k.cyl('x', 0.36, 0.3, k.mat('shell'), -2.35, 2.35, 0.2, { seg: 24 });
    k.anchor('label', [-1.4, 2.8, 0.2]);
    sub('condenser');
    k.cyl('x', 0.52, 2.6, lag, 1.2, 0.85, 0.3, { seg: 30 });                                         /* the condenser, lagged */
    k.cyl('x', 0.54, 0.08, fl, -0.12, 0.85, 0.3, { seg: 30 }); k.cyl('x', 0.54, 0.08, fl, 2.52, 0.85, 0.3, { seg: 30 });
    for (i = 0; i < 4; i++) { k.ring('x', 0.525, 0.012, ste, 0.2 + i * 0.7, 0.85, 0.3, { seg: 30 }); }
    k.cyl('y', 0.1, 0.45, ste, 0.6, 1.5, 0.3, { seg: 14 }); k.cyl('y', 0.1, 0.45, ste, 1.9, 0.2, 0.3, { seg: 14 });   /* the cooling water nozzles */
    k.anchor('label', [1.3, 1.5, 0.3]);
    sub('receiver');
    k.cyl('y', 0.42, 1.9, k.mat('shell'), 2.6, 1.15, -0.8, { seg: 28 });                              /* the receiver (separator) */
    var rg = new T.SphereGeometry(0.42, 24, 8, 0, Math.PI * 2, 0, Math.PI / 2); rg.scale(1, 0.5, 1);
    k.add(rg, k.mat('shell'), 2.6, 2.1, -0.8);
    k.cyl('y', 0.05, 0.3, ste, 2.6, 0.12, -0.8, { seg: 8 });
    k.box(0.1, 0.5, 0.02, k.mat('glass'), 2.2, 1.2, -0.8);                                           /* its level glass */
    k.anchor('label', [2.6, 2.4, -0.8]);
    k.cur = self;
    k.run([[-1.4, 2.05, 0.2], [-1.4, 1.84, 0.1]], 0.05, gas);                                        /* the lines: gas stage to stage... */
    k.run([[-1.4, 1.84, 0.1], [-0.7, 1.84, 0.1], [-0.7, 2.35, 0.2]], 0.05, gas);
    k.run([[-2.35, 2.35, 0.2], [-2.35, 2.1, 0.2], [-2.0, 2.1, 0.1], [-2.0, 1.86, 0.1]], 0.05, gas);
    k.run([[-0.68, 2.35, 0.2], [0.6, 2.35, 0.3], [0.6, 1.5, 0.3]], 0.06, gas);                      /* ... then to the condenser */
    k.run([[1.9, 0.2, 0.3], [1.9, 0.12, 0.3], [2.6, 0.12, 0.3], [2.6, 0.12, -0.8]], 0.05, cold);    /* the liquid to the receiver */
    k.run([[-3.1, 0.3, 0.9], [-2.0, 0.3, 0.9], [-2.0, 0.5, 0.5]], 0.07, gas);                       /* the boil-off in */
    k.cyl('x', 0.22, 0.28, ste, 2.35, 0.12, 0.3, { seg: 14 });
    k.cone([2.35, 0.12, 0.3], [1, 0, 0], 0.17, 0.2, red);                                            /* the expansion valve */
    k.cyl('y', 0.03, 0.3, ste, 2.35, 0.32, 0.3, { seg: 6 }); k.ring('y', 0.1, 0.015, red, 2.35, 0.46, 0.3, { seg: 14 });
    k.run([[2.6, 2.1, -0.8], [2.6, 2.4, -0.8], [3.4, 2.4, -0.8], [3.4, 0.6, -0.8]], 0.05, gas);      /* the vapour back, and the liquid out */
    k.run([[2.6, 0.0, -0.8], [3.4, 0.0, -0.8]], 0.05, cold);
    k.anchor('label', [0, 3.3, 0]);
  });

  /* a reciprocating (oil-free) boil-off compressor cut open: the crankcase, the crankshaft with its crank webs, the
     crossheads, the first-stage (large) and second-stage (small) cylinders with piston, rod, rings and the suction and
     discharge valves in the head, the cooling jackets. at = the crankcase's floor centre; the shaft runs along x.
     the state "<id>.on" turns the crank and moves the pistons */
  define('recip_compressor', function (k, p) {
    var self = k.cur, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)], i;
    var ex = cut ? { clip: cut, double: true } : { double: true };
    var cas = M(k, p, 'steel', ex), dark = k.mat('steel_dark', ex), red = k.mat('red', ex), blue = k.mat('engine'), ste = k.mat('stainless'), fl = k.mat('flange');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('crankcase');
    k.box(1.7, 0.7, 0.8, cas, 0, 0.5, 0); k.box(1.9, 0.1, 1.0, k.mat('foundation'), 0, 0.05, 0);
    k.box(1.74, 0.04, 0.84, dark, 0, 0.87, 0);
    k.cyl('x', 0.06, 1.9, ste, 0, 0.5, 0, { seg: 12 });                                              /* the crankshaft */
    k.cyl('z', 0.34, 0.1, dark, 0.95, 0.5, 0, { seg: 24 }); k.cyl('x', 0.38, 0.16, dark, 1.05, 0.5, 0, { seg: 28 });   /* the flywheel */
    k.anchor('label', [0.5, 0.2, 0.4]);
    var cx = [-0.45, 0.45], cr = [0.18, 0.13], pins = [], rods = [], heads = [], crossy = 0.95;
    for (i = 0; i < 2; i++) {
      var x = cx[i];
      k.box(0.34, 0.28, 0.34, dark, x, 1.01, 0);                                                      /* the distance piece / crosshead guide */
      k.cyl('y', cr[i], 0.85, red, x, 1.55, 0, { seg: 28, open: true });                              /* the cylinder with its water jacket */
      k.cyl('y', cr[i] + 0.04, 0.06, red, x, 1.98, 0, { seg: 28 });
      k.cyl('y', cr[i] + 0.03, 0.05, fl, x, 1.12, 0, { seg: 28 });
      k.cyl('y', cr[i] + 0.03, 0.05, fl, x, 1.99 + 0.02, 0, { seg: 28 });
      k.cyl('y', cr[i] * 0.55, 0.12, blue, x + cr[i] * 0.9 * 0, 2.1, 0, { seg: 16 });                 /* the valve cover (suction and discharge valves) */
      k.cyl('y', cr[i] * 0.3, 0.1, ste, x - cr[i] * 0.4, 2.0, 0.0, { seg: 12 });
      k.cyl('y', cr[i] * 0.3, 0.1, ste, x + cr[i] * 0.4, 2.0, 0.0, { seg: 12 });                      /* the valve discs seen in the cut */
      k.cyl('x', 0.07, 0.34, blue, x + cr[i] + 0.15, 2.0, -cr[i] * 0.2, { seg: 14 });                 /* the gas nozzles */
    }
    sub('pistons');
    var mv = [];
    for (i = 0; i < 2; i++) {
      var g = k.push([cx[i], 0, 0]);
      k.cyl('y', cr[i] * 0.92, 0.2, ste, 0, 1.3, 0, { seg: 24, keep: true });                           /* the piston */
      for (var r = 0; r < 3; r++) { k.ring('y', cr[i] * 0.93, 0.008, dark, 0, 1.24 + r * 0.05, 0, { seg: 24, keep: true }); }
      k.cyl('y', 0.03, 0.6, ste, 0, 1.0, 0, { seg: 8, keep: true });                                    /* the piston rod */
      k.box(0.16, 0.1, 0.14, dark, 0, 0.72, 0, { keep: true });                                         /* the crosshead */
      k.pop(); mv.push(g);
      rods.push(k.add(new T.CylinderGeometry(0.018, 0.018, 1, 8), ste, 0, 0, 0, { keep: true }));
      pins.push(k.ball(0.04, dark, 0, 0, 0, { seg: 10, keep: true }));
      k.cyl('x', 0.14, 0.04, dark, cx[i] - 0.1, 0.5, 0, { seg: 20 });
    }
    k.anchor('label', [cx[1], 1.5, 0]);
    k.cur = self;
    var cr0 = 0.1, lr = 0.5;
    function turn(a) {
      for (var n = 0; n < 2; n++) {
        var th = a + n * 1.6, px = cx[n], py = 0.5 + cr0 * Math.cos(th), pz = cr0 * Math.sin(th);
        var yc = 0.5 + cr0 * Math.cos(th) + Math.sqrt(lr * lr - Math.pow(cr0 * Math.sin(th), 2));
        mv[n].position.y = yc - 0.62 - 0.0 + 0.0; pins[n].position.set(px, py, pz);
        var dx = new T.Vector3(0, yc - py, -pz), len = dx.length();
        rods[n].scale.set(1, len, 1); rods[n].position.set(px, (yc + py) / 2, pz / 2 * 0 + (-0)); rods[n].position.z = pz / 2 * 1;
        rods[n].quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), dx.normalize());
      }
    }
    turn(0.0);
    k.state(self.id + '.on', 0, function () {});
    k.anim(self.id, function (t, on) { if (!on) { return false; } turn(reduce ? 0 : t * 4); return !reduce; });
  });

  /* a twin-rotor screw compressor cut open: the casing with the male (4 lobes) and female (6 lobes) rotors meshing on
     the helix, the suction port at the motor end, the discharge port at the far end, the slide valve for capacity
     control, the motor and the oil sump below. at = the casing's floor centre; the rotors run along x; the state
     "<id>.on" turns them */
  define('screw_compressor', function (k, p) {
    var self = k.cur, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)], i, a;
    var ex = cut ? { clip: cut, double: true } : { double: true };
    var cas = M(k, p, 'steel_dark', ex), rot = k.mat('stainless', ex), fl = k.mat('flange'), mot = k.mat('engine'), dark = k.mat('steel_black');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    var y1 = 0.98, y2 = 0.7, L = 1.1, M_ = 30;
    sub('casing');
    k.box(3.4, 0.14, 0.9, k.mat('foundation'), 0.3, 0.07, 0);
    k.cyl('x', 0.28, L + 0.2, cas, 0.05, y1, 0, { seg: 28, open: true });                              /* the casing: two bores that meet */
    k.cyl('x', 0.24, L + 0.2, cas, 0.05, y2, 0, { seg: 28, open: true });
    k.cyl('x', 0.33, 0.08, fl, -0.58, y1, 0, { seg: 24 }); k.cyl('x', 0.33, 0.08, fl, 0.68, y1, 0, { seg: 24 });
    k.cyl('x', 0.29, 0.08, fl, -0.58, y2, 0, { seg: 24 }); k.cyl('x', 0.29, 0.08, fl, 0.68, y2, 0, { seg: 24 });
    k.cyl('y', 0.18, 0.5, k.mat('steel_mid'), -0.25, y1 + 0.5, 0, { seg: 18 });                           /* the suction port */
    k.cyl('y', 0.26, 0.05, fl, -0.25, y1 + 0.76, 0, { seg: 18 });
    k.cyl('x', 0.14, 0.5, k.mat('steel_mid'), 0.9, y1 - 0.05, 0, { seg: 18 });                             /* the discharge port, axial */
    k.cyl('x', 0.2, 0.05, fl, 1.16, y1 - 0.05, 0, { seg: 18 });
    k.cyl('x', 0.27, 0.34, cas, -0.9, (y1 + y2) / 2, 0, { seg: 20, open: true });                          /* the bearing and seal housing */
    k.cyl('x', 0.2, 0.5, k.mat('steel_mid'), 0.55, y2 - 0.55, 0, { seg: 20, open: true });                  /* the slide valve's cylinder */
    k.box(0.6, 0.12, 0.3, k.mat('steel_dark'), 0.1, (y1 + y2) / 2 - 0.3, 0.0);
    k.anchor('label', [-0.25, y1 + 0.85, 0]);
    var spin = [];
    function rotor(cy, R, lobes, sgn, lab) {
      sub(lab);
      var g = k.push([0, cy, 0]), pos = [], n, m, th, xx;
      k.cyl('x', R * 0.55, L, rot, 0.05, 0, 0, { seg: 20, keep: true });                                    /* the rotor's core */
      for (n = 0; n < lobes; n++) {
        for (m = 0; m < M_; m++) {
          xx = 0.05 - L / 2 + (m + 0.5) * L / M_;
          th = n / lobes * Math.PI * 2 + sgn * (m / M_) * Math.PI * (lobes === 4 ? 1.5 : 1.0);
          pos.push({ at: [xx, Math.cos(th) * R * 0.8, Math.sin(th) * R * 0.8], rx: th });
        }
      }
      var im = k.many(new T.BoxGeometry(L / M_ * 1.3, R * 0.55, R * (lobes === 4 ? 0.62 : 0.4)), rot, pos);
      im.userData.keep = true; k.pop(); spin.push(g); return g;
    }
    var gm = rotor(y1, 0.27, 4, 1, 'male'), gf = rotor(y2, 0.22, 6, -1, 'female');
    k.cyl('x', 0.06, 0.5, rot, -0.75, y1, 0, { seg: 12 }); k.cyl('x', 0.05, 0.4, rot, -0.75, y2, 0, { seg: 12 });
    sub('drive');
    k.cyl('x', 0.45, 1.1, mot, -1.8, y1 - 0.15, 0, { seg: 30 });
    for (i = 0; i < 8; i++) { k.ring('x', 0.455, 0.012, k.mat('engine_dark'), -2.25 + i * 0.13, y1 - 0.15, 0, { seg: 28 }); }
    k.cyl('x', 0.1, 0.5, k.mat('steel_mid'), -1.0, y1 - 0.15, 0, { seg: 14 });                              /* coupling */
    k.cyl('x', 0.36, 0.12, dark, -2.4, y1 - 0.15, 0, { seg: 24 });
    k.box(0.32, 0.26, 0.24, k.mat('cabinet'), -1.9, y1 + 0.45, 0.2);
    k.anchor('label', [-1.8, y1 + 0.7, 0]);
    sub('oil');
    k.cyl('x', 0.3, 1.6, k.mat('shell'), 0.5, 0.42, 0.0, { seg: 26 });
    k.cyl('y', 0.04, 0.3, k.mat('steel_mid'), 0.5, 0.62, 0.0, { seg: 8 });
    k.anchor('label', [0.9, 0.3, 0.25]);
    k.cur = self;
    k.state(self.id + '.on', 0, function () {});
    k.anim(self.id, function (t, on) {
      if (!on) { return false; }
      gm.rotation.x = reduce ? 0 : t * 2; gf.rotation.x = reduce ? 0 : -t * 2 * 4 / 6; return !reduce;
    });
  });

  /* a vacuum relief valve on a cargo tank's vent line, cut open: the flange to the tank, the body with its seat, the
     spring-loaded disc that opens INWARD when the tank pressure falls below the air outside, the guide stem, the
     flame screen and the weather hood on top. at = the flange's underside; the state "<id>.open" (0..1) draws the
     disc in and shows the air entering */
  define('vacuum_relief_valve', function (k, p) {
    var self = k.cur, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)], i;
    var ex = cut ? { clip: cut, double: true } : { double: true };
    var body = M(k, p, 'steel_mid', ex), fl = k.mat('flange'), dark = k.mat('steel_dark'), ste = k.mat('steel'), mid = k.mat('steel_mid');
    k.cyl('y', 0.32, 0.05, fl, 0, 0.025, 0, { seg: 30 });                                         /* the flange to the tank */
    for (i = 0; i < 12; i++) { var a = i / 12 * 6.283; k.ball(0.014, ste, Math.cos(a) * 0.27, 0.055, Math.sin(a) * 0.27, { seg: 5 }); }
    k.cyl('y', 0.2, 0.22, body, 0, 0.16, 0, { seg: 28, open: true });                              /* the neck */
    k.cyl('y', 0.3, 0.3, body, 0, 0.4, 0, { seg: 30, open: true });                                /* the valve body */
    k.cyl('y', 0.14, 0.06, dark, 0, 0.27, 0, { seg: 20, open: true });                             /* the seat ring */
    k.cyl('y', 0.31, 0.04, fl, 0, 0.57, 0, { seg: 30 });
    var mv = k.push([0, 0, 0]);
    k.cyl('y', 0.18, 0.03, dark, 0, 0.3, 0, { seg: 24, keep: true });                              /* the disc, seated from above */
    k.cyl('y', 0.2, 0.012, k.mat('rubber'), 0, 0.282, 0, { seg: 24, keep: true });                  /* its soft seal */
    k.cyl('y', 0.025, 0.46, ste, 0, 0.2, 0, { seg: 8, keep: true });                               /* the stem */
    for (i = 0; i < 7; i++) { k.ring('y', 0.075, 0.008, ste, 0, 0.1 + i * 0.026, 0, { seg: 10, keep: true }); }   /* the spring below it */
    k.pop();
    k.cyl('y', 0.06, 0.02, dark, 0, 0.06, 0, { seg: 10 });                                         /* the spring's seat, fixed */
    k.seg([-0.18, 0.06, 0], [0.18, 0.06, 0], 0.012, dark); k.seg([0, 0.06, -0.18], [0, 0.06, 0.18], 0.012, dark);   /* the guide spider */
    k.cyl('y', 0.26, 0.16, k.mat('steel_black', ex), 0, 0.66, 0, { seg: 28, open: true });         /* the flame screen */
    for (i = 0; i < 10; i++) { k.ring('y', 0.262, 0.005, ste, 0, 0.6 + i * 0.016, 0, { seg: 28 }); }
    k.cyl('y', 0.34, 0.03, k.mat('steel', ex), 0, 0.77, 0, { seg: 30, r2: 0.04 });                  /* the weather hood */
    k.cyl('y', 0.04, 0.07, ste, 0, 0.8, 0, { seg: 8 });
    var air = [];
    for (i = 0; i < 2; i++) { air.push(k.cone([0.4 - i * 0.05, 0.64 - i * 0.18, 0.1], [-1, -0.2, 0], 0.05, 0.14, k.mat('lng'), { keep: true })); }
    air.push(k.cone([0.0, 0.5, 0.0], [0, -1, 0], 0.05, 0.14, k.mat('lng'), { keep: true }));
    if (cut) { k.lines([-0.3, 0.25, 0, -0.3, 0.55, 0, 0.3, 0.25, 0, 0.3, 0.55, 0], '#3f4a54'); }
    k.anchor('label', [0, 0.85, 0]);
    k.anchor('disc', [0.1, 0.3, 0]);
    k.state(self.id + '.open', 0, function (v) { mv.position.y = -0.06 * v; air.forEach(function (c) { c.visible = v > 0.05; }); });
  });

  /* the tank level instruments on a cargo tank's top, with the liquid in a cut-away tank: the float level gauge
     (still pipe, float and head), the independent high-level alarm switch (float on a rod, amber lamp) and the
     independent overfill sensor (second float, red lamp, cuts the loading by ESD). at = the tank top's centre. the
     state "<id>.level" (0..1) raises the liquid; the floats rise with it and each switch's lamp lights at its level */
  define('level_switch_set', function (k, p) {
    var self = k.cur, H = num(p.h, 3.4), i, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)];
    var ex = cut ? { clip: cut, double: true } : { double: true };
    var ste = k.mat('steel'), dark = k.mat('steel_dark'), fl = k.mat('flange'), pm = k.mat('pipe'), blk = k.mat('steel_black');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    k.box(3.4, 0.06, 1.8, k.mat('deck', ex), 0, 0.03, 0);                                           /* the tank top */
    var sh = k.mat('steel', ex), ins = k.mat('insulation', ex);
    k.box(3.4, H, 0.1, sh, 0, -H / 2, -0.9);                                                         /* the tank's wall, cut: steel with its insulation */
    k.box(3.4, H, 0.16, ins, 0, -H / 2, -1.03);
    k.box(0.1, H, 1.8, sh, -1.7, -H / 2, 0); k.box(3.5, 0.1, 1.8, sh, 0, -H - 0.05, 0);              /* the end wall and the bottom */
    var liq = k.box(3.3, 1, 1.7, k.mat('lng', { opacity: 0.72, clip: cut || undefined }), 0, -H + 0.5, 0.0, { cast: false, keep: true });
    var top = k.box(3.3, 0.02, 1.7, k.mat('cold', { opacity: 0.9, clip: cut || undefined }), 0, -H + 1, 0, { cast: false, keep: true });
    k.box(3.3, 0.05, 0.02, k.mat('amber'), 0, -1.2, -0.83);                                           /* the alarm levels marked on the wall */
    k.box(3.3, 0.05, 0.02, k.mat('red'), 0, -0.7, -0.83);
    function housing(x, lamp, nm) {
      k.cyl('y', 0.3, 0.06, fl, x, 0.09, 0, { seg: 24 });                                             /* the flange on the tank top */
      k.cyl('y', 0.2, 0.26, k.mat('steel_mid'), x, 0.25, 0, { seg: 20 });                              /* the neck */
      k.box(0.5, 0.42, 0.36, k.mat('steel_mid'), x, 0.6, 0);                                           /* the switch housing */
      k.box(0.54, 0.05, 0.4, dark, x, 0.84, 0);
      k.cyl('z', 0.1, 0.06, lamp, x, 0.62, 0.2, { seg: 16 });                                          /* the lamp */
      k.cyl('y', 0.06, 0.14, dark, x + 0.18, 0.94, 0, { seg: 10 });                                    /* the cable gland */
    }
    function cage(x, y0, y1) {
      k.ring('y', 0.19, 0.02, dark, x, y1, 0, { seg: 20 }); k.ring('y', 0.19, 0.02, dark, x, y0, 0, { seg: 20 });
      for (i = 0; i < 6; i++) { var a = i / 6 * 6.283; k.cyl('y', 0.016, y1 - y0, dark, x + Math.cos(a) * 0.19, (y0 + y1) / 2, Math.sin(a) * 0.19, { seg: 5 }); }
      k.cyl('y', 0.035, 0.12 - y1, ste, x, (0.12 + y1) / 2, 0, { seg: 8 });                            /* the stem from the housing down to the cage */
    }
    sub('gauge');
    housing(-1.05, k.mat('green'), 'gauge');
    k.cyl('y', 0.13, H - 0.2, k.mat('stainless', ex), -1.05, -(H - 0.2) / 2 + 0.0, 0, { seg: 16, open: true });   /* the still pipe */
    var gf = k.cyl('y', 0.11, 0.28, k.mat('amber'), -1.05, -H + 0.5, 0, { seg: 16, keep: true });    /* the float inside it */
    k.anchor('label', [-1.05, 1.0, 0]);
    sub('high');
    housing(0.1, k.mat('amber', { emissive: '#e8a020', emissiveIntensity: 0.0 }), 'high');
    cage(0.1, -1.55, -0.9);
    var hf = k.cyl('y', 0.14, 0.26, k.mat('stainless'), 0.1, -1.4, 0, { seg: 18, keep: true });     /* the float rises on the stem */
    k.anchor('label', [0.1, 1.0, 0]);
    sub('overfill');
    housing(1.1, k.mat('red', { emissive: '#e03a2a', emissiveIntensity: 0.0 }), 'overfill');
    cage(1.1, -1.05, -0.4);
    var of = k.cyl('y', 0.14, 0.26, k.mat('stainless'), 1.1, -0.9, 0, { seg: 18, keep: true });
    k.anchor('label', [1.1, 1.0, 0]);
    var hl = hf, ol = of;
    k.cur = self;
    function lamp(c, on) { c.material = c.material; }
    var lh = k.cyl('z', 0.1, 0.06, k.mat('amber', { emissive: '#e8a020', emissiveIntensity: 1.5 }), 0.1, 0.62, 0.2, { seg: 16, keep: true });
    var lo = k.cyl('z', 0.1, 0.06, k.mat('red', { emissive: '#e03a2a', emissiveIntensity: 1.5 }), 1.1, 0.62, 0.2, { seg: 16, keep: true });
    k.run([[0.28, 0.94, 0.0], [0.28, 1.15, 0.0], [1.28, 1.15, 0.0], [1.28, 0.94, 0.0]], 0.02, k.mat('pipe'));    /* the cable to the alarm panel */
    function lvl(v) {
      var y = -H + 0.3 + v * (H - 0.5);
      liq.scale.y = Math.max(0.01, y + H); liq.position.y = -H + (y + H) / 2; top.position.y = y;
      gf.position.y = Math.min(y, -0.3); hf.position.y = Math.min(Math.max(y, -1.42), -0.98);
      of.position.y = Math.min(Math.max(y, -0.92), -0.52);
      lh.visible = y > -1.2; lo.visible = y > -0.7;
    }
    k.state(self.id + '.level', 0.3, lvl);
  });

  /* ---- the gas measuring instruments (batch 3): a rounded body, letters drawn as strokes, seven-segment readings ----
     The hand instruments are drawn ten times their real size (scale 0.1 is true size) so the display reads; the
     cabinet is true size. Facing +z. */
  var GL = {
    O: [[[0, 0], [0.6, 0], [0.6, 1], [0, 1], [0, 0]]], L: [[[0, 1], [0, 0], [0.6, 0]]],
    E: [[[0.6, 1], [0, 1], [0, 0], [0.6, 0]], [[0, 0.5], [0.45, 0.5]]],
    H: [[[0, 0], [0, 1]], [[0.6, 0], [0.6, 1]], [[0, 0.5], [0.6, 0.5]]],
    S: [[[0.6, 1], [0, 1], [0, 0.5], [0.6, 0.5], [0.6, 0], [0, 0]]], C: [[[0.6, 1], [0, 1], [0, 0], [0.6, 0]]],
    V: [[[0, 1], [0.3, 0], [0.6, 1]]], A: [[[0, 0], [0.3, 1], [0.6, 0]], [[0.12, 0.35], [0.48, 0.35]]],
    P: [[[0, 0], [0, 1], [0.6, 1], [0.6, 0.5], [0, 0.5]]], M: [[[0, 0], [0, 1], [0.3, 0.45], [0.6, 1], [0.6, 0]]],
    G: [[[0.6, 1], [0, 1], [0, 0], [0.6, 0], [0.6, 0.45], [0.3, 0.45]]], I: [[[0.3, 0], [0.3, 1]]],
    R: [[[0, 0], [0, 1], [0.6, 1], [0.6, 0.5], [0, 0.5]], [[0.25, 0.5], [0.6, 0]]],
    N: [[[0, 0], [0, 1], [0.6, 0], [0.6, 1]]], T: [[[0, 1], [0.6, 1]], [[0.3, 1], [0.3, 0]]],
    U: [[[0, 1], [0, 0], [0.6, 0], [0.6, 1]]], D: [[[0, 0], [0, 1], [0.4, 1], [0.6, 0.8], [0.6, 0.2], [0.4, 0], [0, 0]]],
    F: [[[0, 0], [0, 1], [0.6, 1]], [[0, 0.5], [0.45, 0.5]]], K: [[[0, 0], [0, 1]], [[0.6, 1], [0, 0.45]], [[0.15, 0.6], [0.6, 0]]],
    '%': [[[0, 0], [0.6, 1]], [[0, 1], [0.18, 1]], [[0.42, 0], [0.6, 0]]],
    B: [[[0, 0], [0, 1], [0.5, 1], [0.6, 0.85], [0.6, 0.65], [0.5, 0.5], [0, 0.5]], [[0.5, 0.5], [0.6, 0.35], [0.6, 0.15], [0.5, 0], [0, 0]]],
    X: [[[0, 0], [0.6, 1]], [[0, 1], [0.6, 0]]], Y: [[[0, 1], [0.3, 0.5], [0.6, 1]], [[0.3, 0.5], [0.3, 0]]],
    '-': [[[0.05, 0.5], [0.55, 0.5]]], '/': [[[0, 0], [0.6, 1]]]
  };
  var SEGS = [[[0, 1], [0.6, 1]], [[0.6, 1], [0.6, 0.5]], [[0.6, 0.5], [0.6, 0]], [[0, 0], [0.6, 0]], [[0, 0.5], [0, 0]], [[0, 1], [0, 0.5]], [[0, 0.5], [0.6, 0.5]]];
  var DIG = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg'];
  function glyphLines(ch) {
    if (GL[ch]) { return GL[ch]; }
    var d = ch >= '0' && ch <= '9' ? DIG[ch.charCodeAt(0) - 48] : '';
    return d.split('').map(function (c) { return SEGS[c.charCodeAt(0) - 97]; });
  }
  function stroke(k, mat, a, b, t, keep) {
    var dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1, e = t * 0.4 / l;
    return k.seg([a[0] - dx * e, a[1] - dy * e, a[2] - dz * e], [b[0] + dx * e, b[1] + dy * e, b[2] + dz * e], t / 2, mat, { seg: 5, cast: false, recv: false, keep: !!keep });
  }
  /* letters and figures drawn as strokes, centred on (x, y), h high; align "l" / "r" puts x at the left / right end */
  function text(k, s, x, y, z, h, mat, o) {
    var adv = h * 0.92, w = (s.length - 1) * adv + h * 0.6, t = h * 0.15, i;
    var x0 = o && o.align === 'l' ? x : (o && o.align === 'r' ? x - w : x - w / 2);
    function draw(pl) { for (var j = 0; j < pl.length - 1; j++) { stroke(k, mat, [x0 + i * adv + pl[j][0] * h, y + (pl[j][1] - 0.5) * h, z], [x0 + i * adv + pl[j + 1][0] * h, y + (pl[j + 1][1] - 0.5) * h, z], t); } }
    for (i = 0; i < s.length; i++) { glyphLines(s.charAt(i)).forEach(draw); }
  }
  /* n seven-segment digits whose segments are shown or hidden; returns set("20.9") - right-aligned, a "." lights the point after the figure before it */
  function readout(k, n, x, y, z, h, mat) {
    var adv = h * 0.95, x0 = x - (n - 1) * adv / 2, t = h * 0.15, slots = [], i, j, s, cx;
    for (i = 0; i < n; i++) {
      cx = x0 + i * adv; s = [];
      for (j = 0; j < 7; j++) { s.push(stroke(k, mat, [cx + (SEGS[j][0][0] - 0.3) * h, y + (SEGS[j][0][1] - 0.5) * h, z], [cx + (SEGS[j][1][0] - 0.3) * h, y + (SEGS[j][1][1] - 0.5) * h, z], t, true)); }
      slots.push({ sg: s, dot: k.ball(t * 0.8, mat, cx + 0.47 * h, y - h / 2, z, { seg: 6, cast: false, recv: false, keep: true }) });
    }
    return function (str) {
      var ch = [], dots = [], c, off, m;
      for (c = 0; c < str.length; c++) { if (str.charAt(c) === '.') { dots[ch.length - 1] = true; } else { ch.push(str.charAt(c)); } }
      off = n - ch.length;
      slots.forEach(function (sl, q) {
        var cc = ch[q - off], on = cc === '-' ? 'g' : (cc >= '0' && cc <= '9' ? DIG[cc.charCodeAt(0) - 48] : '');
        sl.sg.forEach(function (m0, g) { m0.visible = on.indexOf(String.fromCharCode(97 + g)) >= 0; });
        sl.dot.visible = !!dots[q - off];
      });
    };
  }
  /* a rounded block of w x h x d, corners r, centred */
  function rbox(k, w, h, d, r, mat, x, y, z, o) {
    var bt = Math.min(r * 0.3, d * 0.2), a = w / 2 - bt, b = h / 2 - bt, rr = Math.max(0.001, r - bt), sh = new T.Shape();
    sh.moveTo(-a + rr, -b); sh.lineTo(a - rr, -b); sh.quadraticCurveTo(a, -b, a, -b + rr); sh.lineTo(a, b - rr);
    sh.quadraticCurveTo(a, b, a - rr, b); sh.lineTo(-a + rr, b); sh.quadraticCurveTo(-a, b, -a, b - rr); sh.lineTo(-a, -b + rr); sh.quadraticCurveTo(-a, -b, -a + rr, -b);
    var g = new T.ExtrudeGeometry(sh, { depth: d - 2 * bt, bevelEnabled: true, bevelThickness: bt, bevelSize: bt, bevelSegments: 1, curveSegments: 4 });
    g.translate(0, 0, -(d - 2 * bt) / 2);
    return k.add(g, mat, x, y, z, o);
  }
  /* a lamp or a valve coil with a light of its own: the state sets its glow with glow() */
  function lampMat(k, color, glowHex, ei) {
    var m = k.S.lite ? new T.MeshLambertMaterial({ color: k.col(color), emissive: k.col(glowHex), emissiveIntensity: ei })
      : new T.MeshStandardMaterial({ color: k.col(color), roughness: 0.4, metalness: 0, emissive: k.col(glowHex), emissiveIntensity: ei });
    return k.reg(m);
  }
  function glow(m, ei, color, glowHex, k) {
    m.emissiveIntensity = ei;
    if (color) { m.color.copy(k.col(color)); m.emissive.copy(k.col(glowHex)); }
    if (m.userData.c0) { m.userData.c0.copy(m.color); }
    if (m.userData.e0) { m.userData.e0.copy(m.emissive); }
    if (m.userData.ei0 != null) { m.userData.ei0 = ei; }
  }
  function fix1(v) { return (Math.round(v * 10) / 10).toFixed(1); }

  /* a portable oxygen analyser (drawn 10 times real size): rubber-booted body, the sensor head, the display with the
     % O2 reading, a sample hose with its probe lying on the deck. States "<id>.reading" (0 = 20.9 % air, 1 = 5.0 % inerted
     atmosphere) and "<id>.alarm" (the red low-oxygen lamps). Sub-parts: body, display, sensor, hose */
  define('oxygen_meter', function (k, p) {
    var self = k.cur, W = 0.9, H = 1.5, D = 0.4, zf = D / 2 + 0.012, zs = zf + 0.034, ste = k.mat('stainless');
    var boot = k.mat({ color: '#303b46', rough: 0.78, metal: 0.05 }), grip = k.mat({ color: '#4a5662', rough: 0.85, metal: 0.05 }), blk = k.mat('steel_black');
    var ink = k.mat({ color: '#16221a', rough: 0.7, metal: 0 }), lcd = k.mat({ color: '#a9c18c', rough: 0.25, metal: 0 });
    var wht = k.mat({ color: '#eef2f5', rough: 0.5, metal: 0 }), blu = k.mat({ color: '#2a7fc0', rough: 0.5, metal: 0.05 });
    var led = lampMat(k, '#9c2a22', '#ff3a2a', 0);
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('body');
    rbox(k, W, H, D, 0.14, boot, 0, H / 2, 0);
    [-1, 1].forEach(function (e) { [0.2, H - 0.2].forEach(function (y) { rbox(k, 0.2, 0.34, D + 0.05, 0.07, grip, e * (W / 2 - 0.05), y, 0); }); });
    rbox(k, 0.7, 0.12, 0.02, 0.03, blu, 0, 0.97, zf);
    text(k, 'O2', 0, 0.97, zf + 0.022, 0.08, wht);
    [-1, 1].forEach(function (e) { rbox(k, 0.18, 0.08, 0.14, 0.04, led, e * 0.3, H + 0.02, 0.04, { cast: false }); });   /* the low-oxygen lamps */
    [-1, 1].forEach(function (e) { rbox(k, 0.12, 0.06, 0.04, 0.02, blk, e * 0.27, 0.2, zf + 0.0); k.cyl('z', 0.065, 0.03, k.mat('steel_dark'), e * 0.27, 0.2, zf + 0.025, { seg: 20 }); });
    k.cyl('z', 0.1, 0.04, k.mat('steel_dark'), 0, 0.2, zf + 0.025, { seg: 24 });                                     /* the buttons */
    k.ring('z', 0.075, 0.012, k.mat('green'), 0, 0.2, zf + 0.047, { seg: 20 });
    k.cyl('y', 0.05, 0.14, ste, -0.28, H + 0.07, 0, { seg: 12 });                                                      /* the sample inlet */
    k.ring('y', 0.055, 0.012, ste, -0.28, H + 0.1, 0, { seg: 12 }); k.ring('y', 0.055, 0.012, ste, -0.28, H + 0.05, 0, { seg: 12 });
    k.anchor('label', [0, H + 0.12, 0]);
    sub('sensor');
    k.cyl('z', 0.19, 0.04, blk, 0, 1.24, zf + 0.012, { seg: 28 });                                                     /* the sensor head: housing, ring, cap */
    k.ring('z', 0.17, 0.02, ste, 0, 1.24, zf + 0.034, { seg: 28 });
    k.cyl('z', 0.13, 0.03, k.mat('glass', { opacity: 0.55 }), 0, 1.24, zf + 0.04, { seg: 24, cast: false });
    k.cyl('z', 0.06, 0.04, k.mat('steel_dark'), 0, 1.24, zf + 0.04, { seg: 14 });
    k.anchor('label', [0, 1.24, zf + 0.06]);
    sub('display');
    rbox(k, 0.76, 0.5, 0.03, 0.05, blk, 0, 0.6, zf);
    rbox(k, 0.66, 0.4, 0.02, 0.03, lcd, 0, 0.6, zf + 0.012);
    var set = readout(k, 3, -0.07, 0.62, zs, 0.19, ink);
    text(k, '%', 0.26, 0.72, zs, 0.1, ink); text(k, 'O2', 0.26, 0.52, zs, 0.09, ink);
    k.anchor('label', [0.4, 0.6, zf + 0.03]);
    sub('hose');
    var rub = k.mat('rubber');
    k.tube([[-0.28, H + 0.12, 0], [-0.28, 1.75, 0], [-0.5, 1.82, 0.1], [-0.9, 1.3, 0.3], [-1.1, 0.7, 0.6], [-1.3, 0.08, 1.0], [-1.6, 0.06, 1.4]], 0.05, rub, { seg: 10 });
    k.seg([-1.6, 0.07, 1.4], [-1.9, 0.07, 1.7], 0.075, blk, { seg: 12 });                                              /* the probe's handle */
    k.seg([-1.9, 0.07, 1.7], [-2.5, 0.07, 2.3], 0.035, ste, { seg: 10 });                                               /* the probe tube */
    k.ball(0.055, k.mat('steel_dark'), -2.54, 0.07, 2.34, { seg: 10 });
    k.anchor('label', [-1.2, 0.7, 0.6]);
    k.cur = self; k.anchor('label', [0, H * 0.5, 0]);
    k.state(self.id + '.reading', 0, function (v) { set(fix1(20.9 - v * 15.9)); });
    k.state(self.id + '.alarm', 0, function (v) { glow(led, v * 1.8); });
  });

  /* a portable combustible gas indicator, the catalytic explosimeter (drawn 10 times real size): yellow face plate with
     the % LEL reading and the buttons, the sensor head with its flame-arrester cap on top, the sample line with the
     aspirator bulb in it and the probe. States "<id>.reading" (0..1 = 0..100 % LEL), "<id>.alarm" (red lamp),
     "<id>.squeeze" (the bulb pressed). Sub-parts: body, head, display, bulb, line */
  define('explosimeter', function (k, p) {
    var self = k.cur, W = 0.86, H = 1.9, D = 0.46, zf = D / 2 + 0.012, zs = zf + 0.056, ste = k.mat('stainless'), dk = k.mat('steel_dark');
    var boot = k.mat({ color: '#20272e', rough: 0.8, metal: 0.05 }), yel = k.mat({ color: '#f0c419', rough: 0.5, metal: 0 }), blk = k.mat('steel_black');
    var ink = k.mat({ color: '#16221a', rough: 0.7, metal: 0 }), lcd = k.mat({ color: '#a9c18c', rough: 0.25, metal: 0 }), wht = k.mat({ color: '#eef2f5', rough: 0.5, metal: 0 });
    var led = lampMat(k, '#9c2a22', '#ff3a2a', 0), rub = k.mat({ color: '#3a444e', rough: 0.85, metal: 0.05 });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('body');
    rbox(k, W, H, D, 0.16, boot, 0, H / 2, 0);
    rbox(k, 0.76, 1.1, 0.03, 0.22, yel, 0, 1.17, zf);
    rbox(k, 0.62, 0.2, 0.02, 0.03, wht, 0, 0.38, zf); text(k, 'CH4', 0, 0.38, zf + 0.022, 0.11, ink);   /* the gas it is set for */
    rbox(k, 0.3, 0.18, 0.2, 0.07, led, -0.26, H + 0.04, 0, { cast: false });                                       /* the alarm lamp */
    k.cyl('z', 0.12, 0.05, k.mat('red'), 0, 0.93, zf + 0.03, { seg: 28 });                                           /* the buttons */
    k.ring('z', 0.125, 0.012, wht, 0, 0.93, zf + 0.056, { seg: 28 });
    [-1, 1].forEach(function (e) { k.cyl('z', 0.075, 0.05, blk, e * 0.27, 0.9, zf + 0.03, { seg: 20 }); });
    k.anchor('label', [0, 0.38, zf + 0.04]);
    sub('head');
    k.cyl('y', 0.21, 0.26, blk, 0.12, H + 0.13, 0, { seg: 28 });                                                      /* the sensor head: threaded boss, cap, gauze */
    [0.06, 0.13, 0.2].forEach(function (dy) { k.ring('y', 0.21, 0.012, k.mat('steel_mid'), 0.12, H + dy, 0, { seg: 28 }); });
    k.cyl('y', 0.16, 0.04, ste, 0.12, H + 0.28, 0, { seg: 28 });
    [0.06, 0.11].forEach(function (r) { k.ring('y', r, 0.008, dk, 0.12, H + 0.305, 0, { seg: 20 }); });
    k.cyl('y', 0.06, 0.12, dk, 0.12, H + 0.36, 0, { seg: 12 });
    k.anchor('label', [0.12, H + 0.36, 0]);
    sub('display');
    rbox(k, 0.62, 0.46, 0.03, 0.05, blk, 0, 1.42, zf + 0.02);
    rbox(k, 0.54, 0.38, 0.02, 0.03, lcd, 0, 1.42, zf + 0.034);
    var set = readout(k, 3, 0.0, 1.46, zs, 0.19, ink);
    text(k, '% LEL', 0, 1.29, zs, 0.065, ink);
    k.anchor('label', [0.38, 1.42, zf + 0.03]);
    sub('bulb');
    var g = k.push([-2.0, 0.3, 1.4]);
    k.ball(0.3, rub, 0, 0, 0, { seg: 20, keep: true }).scale.set(1.5, 1, 1);                                          /* the aspirator bulb, ribbed, with a valve nipple each end */
    [-0.25, 0, 0.25].forEach(function (x) { var r = 0.3 * Math.sqrt(1 - Math.pow(x / 0.45, 2)); k.ring('x', r, 0.014, k.mat('steel_black'), x, 0, 0, { seg: 20, keep: true }); });
    k.cyl('x', 0.06, 0.2, dk, 0.52, 0, 0, { seg: 10, keep: true }); k.cyl('x', 0.06, 0.2, dk, -0.52, 0, 0, { seg: 10, keep: true });
    k.pop();
    k.anchor('label', [-2.0, 0.65, 1.4]);
    sub('line');
    var hose = k.mat('rubber');
    k.tube([[0.12, H + 0.4, 0], [0.12, 2.6, 0], [-0.35, 2.85, 0.2], [-0.95, 2.2, 0.5], [-1.2, 1.1, 0.9], [-1.2, 0.4, 1.3], [-1.45, 0.3, 1.4]], 0.05, hose, { seg: 10 });
    k.tube([[-2.55, 0.3, 1.4], [-2.85, 0.2, 1.65], [-3.0, 0.07, 2.0], [-3.1, 0.07, 2.4]], 0.05, hose, { seg: 10 });
    k.seg([-3.1, 0.07, 2.4], [-3.3, 0.07, 2.85], 0.075, blk, { seg: 12 });
    k.seg([-3.3, 0.07, 2.85], [-3.7, 0.07, 3.6], 0.035, ste, { seg: 10 });
    k.ball(0.055, dk, -3.74, 0.07, 3.67, { seg: 10 });
    k.anchor('label', [-3.3, 0.1, 2.85]);
    k.cur = self; k.anchor('label', [0, H * 0.5, 0]);       /* the instrument's own name: in its body */
    k.state(self.id + '.reading', 0, function (v) { set(String(Math.round(v * 100))); });
    k.state(self.id + '.alarm', 0, function (v) { glow(led, v * 1.8); });
    k.state(self.id + '.squeeze', 0, function (v) { g.scale.set(1 + 0.12 * v, 1 - 0.32 * v, 1 - 0.32 * v); });
  });

  /* a personal four-gas detector that clips to the overalls (drawn 10 times real size): the display with O2, LEL, H2S and
     CO in four fields, the red alarm lamps, the gas inlet slots on top, the buttons and the clip on the back. States
     "<id>.reading" (0 = clean air, 1 = a hazardous mix) and "<id>.alarm" (the lamps). Sub-parts: body, display, leds, inlet, clip */
  define('multigas_detector', function (k, p) {
    var self = k.cur, W = 0.9, H = 1.25, D = 0.38, zf = D / 2 + 0.012, zs = zf + 0.034, ste = k.mat('steel'), dk = k.mat('steel_dark');
    var yel = k.mat({ color: '#e8b923', rough: 0.55, metal: 0 }), bump = k.mat({ color: '#2c363f', rough: 0.8, metal: 0.05 }), blk = k.mat('steel_black');
    var ink = k.mat({ color: '#16221a', rough: 0.7, metal: 0 }), lcd = k.mat({ color: '#a9c18c', rough: 0.25, metal: 0 }), wht = k.mat({ color: '#eef2f5', rough: 0.5, metal: 0 });
    var led = lampMat(k, '#9c2a22', '#ff3a2a', 0), sets = {}, i;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('body');
    rbox(k, W, H, D, 0.14, yel, 0, H / 2, 0);
    [-1, 1].forEach(function (e) { rbox(k, 0.2, 0.3, D + 0.04, 0.07, bump, e * (W / 2 - 0.05), 0.17, 0); });
    k.cyl('z', 0.1, 0.04, blk, -0.17, 0.3, zf + 0.012, { seg: 24 }); k.ring('z', 0.075, 0.012, wht, -0.17, 0.3, zf + 0.034, { seg: 20 });
    k.cyl('z', 0.1, 0.04, blk, 0.17, 0.3, zf + 0.012, { seg: 24 }); k.ring('z', 0.075, 0.012, k.mat('amber'), 0.17, 0.3, zf + 0.034, { seg: 20 });
    text(k, '4 GAS', 0, 0.12, zf + 0.012, 0.06, blk);
    k.anchor('label', [0, 0.12, zf + 0.03]);
    sub('leds');
    [-1, 1].forEach(function (e) { rbox(k, 0.12, 0.1, 0.06, 0.04, led, e * 0.36, 0.1, zf + 0.01, { cast: false }); });
    k.anchor('label', [0.36, 0.1, zf + 0.04]);
    sub('inlet');
    [-1, 0, 1].forEach(function (e) { for (i = 0; i < 4; i++) { k.box(0.2, 0.02, 0.018, blk, e * 0.27, H + 0.004, -0.07 + i * 0.045, { ry: 0.5 }); } });
    k.anchor('label', [0, H + 0.03, 0]);
    sub('display');
    rbox(k, 0.78, 0.7, 0.03, 0.06, blk, 0, 0.8, zf);
    rbox(k, 0.7, 0.6, 0.02, 0.03, lcd, 0, 0.8, zf + 0.012);
    k.box(0.012, 0.52, 0.006, ink, 0, 0.8, zs - 0.01); k.box(0.62, 0.012, 0.006, ink, 0, 0.82, zs - 0.01);
    [['CO', -0.175, 1.04, 0.93], ['H2S', 0.175, 1.04, 0.93], ['O2', -0.175, 0.76, 0.64], ['LEL', 0.175, 0.76, 0.64]].forEach(function (q) {
      text(k, q[0], q[1] - 0.15, q[2], zs, 0.065, ink, { align: 'l' });
      sets[q[0]] = readout(k, 3, q[1], q[3], zs, 0.12, ink);
    });
    k.anchor('label', [0.43, 1.18, zf + 0.03]);
    sub('clip');
    rbox(k, 0.5, 1.5, 0.06, 0.04, ste, 0, 0.75, -D / 2 - 0.03);                                                      /* the back plate stands above the case */
    rbox(k, 0.3, 0.14, 0.1, 0.04, dk, 0, 1.43, -D / 2 - 0.06);                                                      /* the thumb tab that opens the clip */
    k.cyl('x', 0.04, 0.44, dk, 0, 0.42, -D / 2 - 0.1, { seg: 10 });                                                  /* the spring and the jaw */
    rbox(k, 0.44, 0.5, 0.03, 0.03, dk, 0, 0.3, -D / 2 - 0.15).rotation.x = 0.22;
    k.anchor('label', [0, 1.43, -D / 2 - 0.1]);
    k.cur = self; k.anchor('label', [0, H * 0.5, 0]);
    k.state(self.id + '.reading', 0, function (v) {
      sets.O2(fix1(20.9 - v * 1.9)); sets.LEL(String(Math.round(v * 15))); sets.H2S(String(Math.round(v * 12))); sets.CO(String(Math.round(v * 45)));
    });
    k.state(self.id + '.alarm', 0, function (v) { glow(led, v * 1.8); });
  });

  /* a portable infrared hydrocarbon meter for the inert atmosphere (the tankscope; drawn 10 times real size): the display
     with the % vol reading and its bar, the keys, a carry handle, a pump bay with a clear cover and the pump inside,
     and the long sample line with its filter and weighted probe coiled on the deck. States "<id>.reading" (0..1 =
     0.0..5.0 % vol) and "<id>.on" (the pump runs). Sub-parts: case, display, pump, line */
  define('tankscope', function (k, p) {
    var self = k.cur, W = 1.2, H = 2.2, D = 0.62, UB = 0.85, zf = D / 2 + 0.012, zs = zf + 0.034, ste = k.mat('stainless'), dk = k.mat('steel_dark'), i;
    var boot = k.mat({ color: '#2e3944', rough: 0.78, metal: 0.05 }), blk = k.mat('steel_black'), wht = k.mat({ color: '#eef2f5', rough: 0.5, metal: 0 });
    var blu = k.mat({ color: '#2a7fc0', rough: 0.5, metal: 0.05 }), ink = k.mat({ color: '#16221a', rough: 0.7, metal: 0 });
    var lcd = k.mat({ color: '#a9c18c', rough: 0.25, metal: 0 }, { emissive: '#7fa35a', emissiveIntensity: 0.25 }), off = k.mat({ color: '#8fa874', rough: 0.3, metal: 0 });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('case');
    rbox(k, W, H - UB, D, 0.14, boot, 0, UB + (H - UB) / 2, 0);
    [-1, 1].forEach(function (e) { k.cyl('y', 0.04, 0.3, dk, e * 0.38, H + 0.15, 0, { seg: 10 }); });                    /* the carry handle */
    k.cyl('x', 0.045, 0.84, dk, 0, H + 0.3, 0, { seg: 12 });
    rbox(k, 1.0, 0.12, 0.02, 0.03, blu, 0, 1.05, zf); text(k, 'IR HC METER', 0, 1.05, zf + 0.022, 0.07, wht);
    [-1, 0, 1].forEach(function (e) { k.cyl('z', 0.1, 0.05, dk, e * 0.32, 1.3, zf + 0.012, { seg: 20 }); k.ring('z', 0.1, 0.012, ste, e * 0.32, 1.3, zf + 0.04, { seg: 20 }); });          /* the keys */
    k.ring('z', 0.06, 0.012, k.mat('green'), 0, 1.3, zf + 0.04, { seg: 20 });
    k.anchor('label', [0.32, 1.3, zf + 0.05]);
    sub('display');
    rbox(k, 0.98, 0.62, 0.03, 0.06, blk, 0, 1.82, zf);
    rbox(k, 0.88, 0.52, 0.02, 0.03, lcd, 0, 1.82, zf + 0.012);
    var set = readout(k, 3, -0.16, 1.85, zs, 0.22, ink);
    text(k, 'HC', 0.31, 2.0, zs, 0.08, ink); text(k, '%', 0.31, 1.87, zs, 0.08, ink); text(k, 'VOL', 0.31, 1.74, zs, 0.07, ink);
    var bar = [];
    for (i = 0; i < 10; i++) { k.box(0.05, 0.04, 0.006, off, -0.34 + i * 0.075, 1.62, zs - 0.012, { cast: false }); bar.push(k.box(0.05, 0.04, 0.008, ink, -0.34 + i * 0.075, 1.62, zs - 0.008, { cast: false })); }
    k.anchor('label', [0.49, 1.82, zf + 0.03]);
    sub('pump');
    k.box(W, 0.06, D, boot, 0, 0.03, 0); k.box(W, 0.82, 0.04, boot, 0, 0.44, -D / 2 + 0.02);
    [-1, 1].forEach(function (e) { k.box(0.05, 0.82, D, boot, e * (W / 2 - 0.025), 0.44, 0); });
    k.cyl('x', 0.14, 0.4, k.mat('engine'), -0.25, 0.42, -0.05, { seg: 20 });                                              /* the pump: motor, head, rotor */
    k.cyl('z', 0.2, 0.12, ste, 0.2, 0.42, -0.05, { seg: 28 });
    k.ring('z', 0.2, 0.02, k.mat('steel_mid'), 0.2, 0.42, 0.02, { seg: 28 });
    var rotor = k.push([0.2, 0.42, 0.03]);
    for (i = 0; i < 3; i++) { k.box(0.3, 0.05, 0.02, dk, 0, 0, 0, { rz: i * 1.047, keep: true }); }
    k.cyl('z', 0.04, 0.04, blk, 0, 0, 0, { seg: 10, keep: true });
    k.pop();
    k.tube([[0.2, 0.6, -0.05], [0.35, 0.7, -0.05], [0.5, 0.7, -0.05], [0.65, 0.7, 0]], 0.03, k.mat('rubber'), { seg: 8 });   /* inlet and exhaust tubes */
    k.tube([[0.2, 0.24, -0.05], [0.2, 0.14, -0.05], [-0.55, 0.14, -0.05], [-0.68, 0.14, 0]], 0.03, k.mat('rubber'), { seg: 8 });
    k.box(W - 0.04, 0.8, 0.02, k.mat('glass', { opacity: 0.2 }), 0, 0.43, D / 2 - 0.01, { cast: false });                  /* the clear cover */
    k.cyl('x', 0.07, 0.2, ste, -W / 2 - 0.05, 0.14, 0, { seg: 12 });
    k.anchor('label', [0.2, 0.42, D / 2]);
    sub('line');
    var gl = k.mat('glass', { opacity: 0.3 });
    k.cyl('x', 0.07, 0.2, ste, W / 2 + 0.05, 0.7, 0, { seg: 12 });                                                        /* the inlet, the filter, the hose */
    k.cyl('x', 0.1, 0.3, gl, W / 2 + 0.3, 0.7, 0, { seg: 16, cast: false }); k.cyl('x', 0.06, 0.26, k.mat('insulation'), W / 2 + 0.3, 0.7, 0, { seg: 12 });
    var C = [1.9, 1.5], pts = [[1.1, 0.7, 0], [1.4, 0.55, 0.15], [1.6, 0.2, 0.45], [1.7, 0.07, 0.8]], a;
    for (i = 0; i < 14; i++) { a = -1.85 + i * 0.55; pts.push([C[0] + (0.73 - i * 0.028) * Math.cos(a), 0.07, C[1] + (0.73 - i * 0.028) * Math.sin(a)]); }
    k.tube(pts, 0.05, k.mat('rubber'), { seg: 10 });
    var e1 = pts[pts.length - 1], e0 = pts[pts.length - 2], dx = e1[0] - e0[0], dz = e1[2] - e0[2], dl = Math.sqrt(dx * dx + dz * dz);
    k.seg(e1, [e1[0] + dx / dl * 0.3, 0.07, e1[2] + dz / dl * 0.3], 0.085, ste, { seg: 12 });                           /* the weighted probe */
    k.anchor('label', [1.7, 0.1, 0.8]);
    k.cur = self; k.anchor('label', [0, H * 0.5, 0]);
    k.state(self.id + '.reading', 0, function (v) {
      set(fix1(v * 5)); bar.forEach(function (b, n) { b.visible = n < Math.round(v * 10); });
    });
    k.state(self.id + '.on', 0, function () { });
    k.anim(self.id, function (t, on) {
      if (!on) { return false; }
      rotor.rotation.z = reduce ? 0 : -t * 9;
      return !reduce;
    });
  });

  /* the fixed gas detection cabinet of the cargo control room (true size): the display with the selected point and its
     % LEL, the lamp of each sample point, ALARM and FAULT lamps, the point selector, test and acknowledge keys; below,
     the service bay open: sampling pump, sensor, solenoid valve and flame arrester of each line, and the eight sample
     lines running out along the deck to their points. States "<id>.point" (0..1 = point 1..8: the selector and the valve
     that is open) and "<id>.alarm" (gas at point 3: its lamp and the ALARM lamp red, the reading rises).
     Sub-parts: display, lamps, selector, pump, lines */
  define('gas_detection_panel', function (k, p) {
    var self = k.cur, W = 1.2, D = 0.5, UB = 0.85, UT = 1.9, zf = D / 2 + 0.012, zs = zf + 0.034, i;
    var cab = k.mat({ color: '#dfe4e8', rough: 0.5, metal: 0.1 }), blk = k.mat('steel_black'), dk = k.mat('steel_dark'), ste = k.mat('stainless'), pm = k.mat('pipe');
    var ink = k.mat({ color: '#16221a', rough: 0.7, metal: 0 }), lcd = k.mat({ color: '#a9c18c', rough: 0.25, metal: 0 }), wht = k.mat({ color: '#eef2f5', rough: 0.5, metal: 0 });
    var plate = k.mat({ color: '#24425e', rough: 0.5, metal: 0.1 }), lampOn = '#2bd68a', pointLamp = [], coil = [], xs = [];
    for (i = 0; i < 8; i++) { xs.push(-0.5 + i * 0.1); }
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    k.box(W, UB, 0.03, cab, 0, UB / 2, -D / 2 + 0.015);                                                                  /* the service bay, front open */
    [-1, 1].forEach(function (e) { k.box(0.03, UB, D, cab, e * (W / 2 - 0.015), UB / 2, 0); });
    k.box(W, 0.03, D, cab, 0, 0.015, 0);
    rbox(k, W, UT - UB, D, 0.03, cab, 0, UB + (UT - UB) / 2, 0);
    rbox(k, 1.0, 0.09, 0.015, 0.02, plate, 0, 1.845, zf); text(k, 'GAS DETECTION', 0, 1.845, zf + 0.012, 0.05, wht);
    k.anchor('label', [0, 1.9, zf]);
    sub('display');
    rbox(k, 0.62, 0.3, 0.03, 0.03, blk, -0.2, 1.6, zf);
    rbox(k, 0.56, 0.24, 0.02, 0.02, lcd, -0.2, 1.6, zf + 0.012);
    text(k, 'PT', -0.455, 1.67, zs, 0.05, ink, { align: 'l' });
    var setPt = readout(k, 1, -0.41, 1.58, zs, 0.1, ink), setVal = readout(k, 3, -0.12, 1.62, zs, 0.13, ink);
    text(k, '% LEL', -0.12, 1.51, zs, 0.04, ink);
    k.anchor('label', [-0.52, 1.6, zf + 0.03]);
    sub('lamps');
    for (i = 0; i < 8; i++) {
      var lm = lampMat(k, '#1f8a5a', lampOn, 0.55); pointLamp.push(lm);
      k.cyl('z', 0.035, 0.02, lm, xs[i], 1.32, zf + 0.01, { seg: 16, cast: false });
      k.ring('z', 0.037, 0.006, ste, xs[i], 1.32, zf + 0.02, { seg: 16 });
      text(k, String(i + 1), xs[i], 1.385, zs, 0.04, blk);
    }
    var alm = lampMat(k, '#7a2a24', '#ff3a2a', 0), flt = lampMat(k, '#a8741a', '#ffb02e', 0);
    k.cyl('z', 0.05, 0.02, alm, -0.4, 1.2, zf + 0.01, { seg: 18, cast: false }); text(k, 'ALARM', -0.4, 1.12, zs, 0.04, blk);
    k.cyl('z', 0.05, 0.02, flt, -0.15, 1.2, zf + 0.01, { seg: 18, cast: false }); text(k, 'FAULT', -0.15, 1.12, zs, 0.04, blk);
    k.cyl('z', 0.07, 0.02, blk, 0.07, 1.2, zf + 0.01, { seg: 18 });                                                      /* the sounder */
    [0.03, 0.05].forEach(function (r) { k.ring('z', r, 0.004, dk, 0.07, 1.2, zf + 0.022, { seg: 16 }); });
    k.anchor('label', [-0.56, 1.32, zf + 0.03]);
    sub('selector');
    var kz = zf + 0.01, kx = 0.42, ky = 1.5, pointer;
    k.cyl('z', 0.1, 0.05, blk, kx, ky, kz + 0.02, { seg: 28 });
    k.ring('z', 0.1, 0.008, ste, kx, ky, kz + 0.046, { seg: 28 });
    pointer = k.push([kx, ky, kz + 0.05]);
    k.box(0.016, 0.085, 0.012, wht, 0, 0.05, 0, { keep: true });
    k.pop();
    for (i = 0; i < 8; i++) {
      var an = (135 - i * 270 / 7) * Math.PI / 180;
      text(k, String(i + 1), kx - 0.17 * Math.sin(an), ky + 0.17 * Math.cos(an), zs, 0.04, blk);
      k.box(0.008, 0.03, 0.006, blk, kx - 0.125 * Math.sin(an), ky + 0.125 * Math.cos(an), zs, { rz: an });
    }
    text(k, 'POINT', kx, 1.33, zs, 0.04, blk);
    [0.3, 0.5].forEach(function (x) { k.cyl('z', 0.045, 0.03, dk, x, 1.15, zf + 0.012, { seg: 16 }); });                    /* the keys */
    text(k, 'TEST', 0.3, 1.07, zs, 0.04, blk); text(k, 'ACK', 0.5, 1.07, zs, 0.04, blk);
    k.anchor('label', [0.58, ky, zf + 0.03]);
    sub('pump');
    k.cyl('x', 0.1, 0.3, k.mat('engine'), 0.3, 0.2, -0.12, { seg: 18 });                                                  /* the diaphragm pump and its motor */
    k.cyl('x', 0.11, 0.1, ste, 0.5, 0.2, -0.12, { seg: 18 });
    k.box(0.2, 0.15, 0.12, dk, 0.37, 0.62, -0.12);                                                                       /* the sensor */
    k.cyl('z', 0.03, 0.02, k.mat('green'), 0.37, 0.62, -0.05, { seg: 10 });
    k.run([[-0.5, 0.78, -0.12], [0.37, 0.78, -0.12]], 0.022, pm);                                                         /* the manifold */
    k.run([[0.37, 0.78, -0.12], [0.37, 0.7, -0.12]], 0.022, pm);
    k.run([[0.37, 0.54, -0.12], [0.37, 0.4, -0.12], [0.5, 0.4, -0.12], [0.5, 0.31, -0.12]], 0.022, pm);                   /* sensor to the pump */
    k.run([[0.5, 0.09, -0.12], [0.5, 0.05, -0.12], [0.5, 0.05, 0.4], [0.95, 0.05, 0.4]], 0.022, pm);                       /* the pump's exhaust leaves the cabinet */
    k.cone([1.05, 0.05, 0.4], [1, 0, 0], 0.04, 0.1, k.mat('amber'));
    k.anchor('label', [0.4, 0.2, -0.05]);
    for (i = 0; i < 8; i++) {
      var cm = lampMat(k, '#2c363f', lampOn, 0); coil.push(cm);
      k.box(0.07, 0.14, 0.07, cm, xs[i], 0.6, -0.12);                                                                     /* the solenoid valve of line i */
      k.cyl('y', 0.025, 0.06, dk, xs[i], 0.68, -0.12, { seg: 10 });
      k.run([[xs[i], 0.71, -0.12], [xs[i], 0.78, -0.12]], 0.015, pm);
      k.cyl('y', 0.032, 0.1, ste, xs[i], 0.4, -0.12, { seg: 12 });                                                        /* its flame arrester */
      k.ring('y', 0.032, 0.006, dk, xs[i], 0.4, -0.12, { seg: 12 });
      k.run([[xs[i], 0.53, -0.12], [xs[i], 0.45, -0.12]], 0.015, pm);
    }
    sub('lines');
    for (i = 0; i < 8; i++) {
      var zi = 0.45 + i * 0.07;
      k.tube([[xs[i], 0.35, -0.12], [xs[i], 0.05, -0.12], [xs[i], 0.05, 0.1], [xs[i], 0.05, zi - 0.05], [xs[i] - 0.05, 0.05, zi], [-0.7, 0.05, zi], [-1.55, 0.05, zi]], 0.015, k.mat(i === 2 ? 'amber' : 'pipe'), { seg: 6 });
      k.cyl('x', 0.032, 0.1, ste, -1.6, 0.05, zi, { seg: 10 });
      k.cone([-1.72, 0.05, zi], [-1, 0, 0], 0.03, 0.08, k.mat('steel_dark'));
      var tg = k.push([-1.78, 0.01, zi]); tg.rotation.x = -Math.PI / 2;
      text(k, String(i + 1), 0, 0, 0, 0.045, wht, { align: 'r' });
      k.pop();
    }
    k.anchor('label', [-1.3, 0.05, 0.9]);
    k.cur = self;
    var st = { pt: 0, al: 0 };
    function show() {
      var idx = Math.round(st.pt * 7), a = st.al > 0.5;
      setPt(String(idx + 1)); setVal(a && idx === 2 ? '32' : '0');
      pointer.rotation.z = (135 - idx * 270 / 7) * Math.PI / 180;
      coil.forEach(function (m, n) { glow(m, n === idx ? 0.9 : 0); });
      glow(pointLamp[2], a ? 1.1 : 0.55, a ? '#c4352a' : '#1f8a5a', a ? '#ff3a2a' : lampOn, k);
      glow(alm, a ? 1.8 : 0);
    }
    k.state(self.id + '.point', 0, function (v) { st.pt = v; show(); });
    k.state(self.id + '.alarm', 0, function (v) { st.al = v; show(); });
  });

  /* a box of colorimetric gas detector tubes and the hand bellows pump (drawn 10 times real size): the carton with its lid
     open on ten glass tubes (white pre-layer, yellow reagent), the box label with the gas and the expiry date, and the
     bellows pump with one tube fitted - its printed scale and the stain that creeps along it. States "<id>.squeeze"
     (0..1, the bellows pressed in) and "<id>.stain" (0..1, the length of the stain). Sub-parts: box, label, tubes, pump, tube */
  define('detector_tube_set', function (k, p) {
    var self = k.cur, i, BW = 1.5, BD = 1.15, r = 0.05, TL = 1.1, ste = k.mat('stainless'), blk = k.mat('steel_black');
    var card = k.mat({ color: '#c9a46a', rough: 0.88, metal: 0 }), cardD = k.mat({ color: '#b08a52', rough: 0.88, metal: 0 });
    var wht = k.mat({ color: '#f4f6f7', rough: 0.6, metal: 0 }), ink = k.mat({ color: '#1d252c', rough: 0.7, metal: 0 }), red = k.mat({ color: '#b4453a', rough: 0.6, metal: 0 });
    var gl = k.mat('glass', { opacity: 0.38 }), pre = k.mat({ color: '#f0f0ea', rough: 0.8, metal: 0 }), yel = k.mat({ color: '#e8d046', rough: 0.8, metal: 0 });
    var brown = k.mat({ color: '#7b4a26', rough: 0.8, metal: 0 }), rub = k.mat({ color: '#3b4a58', rough: 0.85, metal: 0.05 });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    function dtube(x0, y, z, keep) {                                                              /* a glass tube along +x: pre-layer, reagent, sealed ends */
      k.cyl('x', r, TL, gl, x0 + TL / 2, y, z, { seg: 10, cast: false, keep: keep });
      k.cyl('x', r * 0.72, TL * 0.3, pre, x0 + TL * 0.2, y, z, { seg: 8, cast: false, keep: keep });
      k.cyl('x', r * 0.72, TL * 0.45, yel, x0 + TL * 0.57, y, z, { seg: 8, cast: false, keep: keep });
      k.cyl('x', r * 0.72, TL * 0.2, pre, x0 + TL * 0.9, y, z, { seg: 8, cast: false, keep: keep });
    }
    sub('box');
    k.box(BW, 0.04, BD, card, 0, 0.02, 0); k.box(BW, 0.34, 0.04, cardD, 0, 0.19, -BD / 2 + 0.02); k.box(BW, 0.34, 0.04, card, 0, 0.19, BD / 2 - 0.02);
    [-1, 1].forEach(function (e) { k.box(0.04, 0.34, BD, cardD, e * (BW / 2 - 0.02), 0.19, 0); });
    var lid = k.push([0, 0.36, -BD / 2]);
    k.box(BW, 0.03, BD, card, 0, 0, BD / 2, { keep: true }); k.box(BW, 0.2, 0.03, cardD, 0, -0.1, BD - 0.015, { keep: true });
    k.box(BW - 0.2, 0.005, BD - 0.2, wht, 0, -0.018, BD / 2, { keep: true });
    k.pop(); lid.rotation.x = -1.95;
    k.box(BW + 0.01, 0.07, 0.045, red, 0, 0.33, BD / 2 - 0.02);
    k.anchor('label', [0.5, 0.4, -BD / 2]);
    sub('label');
    rbox(k, 1.2, 0.3, 0.012, 0.02, wht, 0, 0.18, BD / 2 + 0.006);
    text(k, 'H2S TUBES', 0, 0.245, BD / 2 + 0.02, 0.075, ink);
    text(k, 'EXP 06 2027', 0, 0.105, BD / 2 + 0.02, 0.075, red);
    k.anchor('label', [-0.62, 0.18, BD / 2 + 0.03]);
    sub('tubes');
    for (i = 0; i < 10; i++) { dtube(-TL / 2 - 0.05, 0.09, -0.45 + i * 0.1); }
    k.anchor('label', [0, 0.15, -0.1]);
    sub('pump');
    var px = 1.0, py = 0.33, pz = 1.9, bell = k.push([px, py, pz]);                              /* the head on the left, the bellows run to +x */
    for (i = 0; i < 7; i++) { k.cyl('x', 0.33, 0.1, rub, 0.06 + i * 0.18, 0, 0, { seg: 20, keep: true }); k.cyl('x', 0.25, 0.09, rub, 0.15 + i * 0.18, 0, 0, { seg: 20, keep: true }); }
    k.cyl('x', 0.35, 0.07, blk, 1.28, 0, 0, { seg: 24, keep: true });
    k.pop();
    k.cyl('x', 0.34, 0.12, blk, px - 0.06, py, pz, { seg: 24 });                                   /* the pump head, the tube holder */
    k.ring('x', 0.34, 0.02, k.mat({ color: '#2a7fc0', rough: 0.5, metal: 0.05 }), px - 0.12, py, pz, { seg: 24 });
    k.cyl('x', 0.12, 0.22, ste, px - 0.22, py, pz, { seg: 16 });
    k.cyl('x', 0.07, 0.1, k.mat('steel_dark'), px - 0.37, py, pz, { seg: 12 });
    k.anchor('label', [px + 0.6, py + 0.34, pz]);
    sub('tube');
    var tx = px - 0.4 - TL;                                                                         /* the fitted tube points away from the head */
    dtube(tx, py, pz, false);
    var stn = k.push([tx + TL * 0.8, py, pz]);
    k.cyl('x', r * 0.74, 1, brown, -0.5, 0, 0, { seg: 8, cast: false, keep: true }); k.pop();
    for (i = 0; i < 5; i++) {
      k.box(0.008, 0.02, 0.01, ink, tx + TL - 0.2 - i * 0.2, py + r, pz + 0.01, { cast: false });
      text(k, String(i), tx + TL - 0.2 - i * 0.2, py + 0.01, pz + r + 0.004, 0.04, ink);
    }
    k.anchor('label', [tx + 0.5, py + 0.07, pz]);
    k.cur = self;
    k.state(self.id + '.squeeze', 0, function (v) { bell.scale.x = 1 - 0.5 * v; });
    k.state(self.id + '.stain', 0, function (v) { stn.scale.x = Math.max(0.001, v * TL * 0.45); });
  });

  /* -------------------------------------------------------------------- batch 4: people, deck equipment, effects */

  /* a rounded limb from a to b: a sphere-ended cylinder r0 at a, r1 at b (a lathe turned onto the line) */
  function capsule(k, a, b, r0, r1, mat, o) {
    var dv = new T.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), L = dv.length(), pts = [], i, t, n = 4;
    for (i = 0; i <= n; i++) { t = -Math.PI / 2 + i / n * Math.PI / 2; pts.push(new T.Vector2(Math.max(1e-4, r0 * Math.cos(t)), r0 * Math.sin(t))); }
    for (i = 0; i <= n; i++) { t = i / n * Math.PI / 2; pts.push(new T.Vector2(Math.max(1e-4, r1 * Math.cos(t)), L + r1 * Math.sin(t))); }
    var m = k.add(new T.LatheGeometry(pts, (o && o.seg) || 12), mat, a[0], a[1], a[2], o);
    if (L > 1e-6) { m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), dv.normalize()); }
    return m;
  }
  function lerp3(a, b, u) { return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u]; }
  /* ISO 14726 pipe identification: the main colour of what a pipe carries */
  var ISO14726 = { fire: '#a52019', sea: '#3d7f3a', fresh: '#2a5fa0', air: '#8fc3e0', steam: '#b9bec2', gas: '#b08a3e', oil: '#7a5230', foam: '#a52019' };
  /* soft round sprites as one draw: centres, colours, alphas and sizes per sprite; returns the buffers to fill */
  function sprites(k, N, opts) {
    var pg0 = new T.PlaneGeometry(1, 1), cg = new T.InstancedBufferGeometry();
    cg.index = pg0.index; cg.setAttribute('position', pg0.getAttribute('position')); cg.setAttribute('uv', pg0.getAttribute('uv'));
    var aC = new T.InstancedBufferAttribute(new Float32Array(N * 3), 3), aK = new T.InstancedBufferAttribute(new Float32Array(N * 3), 3),
      aA = new T.InstancedBufferAttribute(new Float32Array(N), 1), aS = new T.InstancedBufferAttribute(new Float32Array(N), 1);
    [aC, aK, aA, aS].forEach(function (a) { a.setUsage(T.DynamicDrawUsage); });
    cg.setAttribute('iCenter', aC); cg.setAttribute('iCol', aK); cg.setAttribute('iA', aA); cg.setAttribute('iSize', aS);
    cg.instanceCount = N;
    k.track(cg); k.track(pg0);
    var m = new T.ShaderMaterial({
      transparent: true, depthWrite: false, depthTest: true, side: T.DoubleSide,
      vertexShader: 'attribute vec3 iCenter; attribute vec3 iCol; attribute float iA; attribute float iSize; varying vec2 vUv; varying float vA; varying vec3 vC;\n' +
        'void main(){ vUv = uv; vA = iA; vC = iCol; vec4 mv = modelViewMatrix * vec4(iCenter, 1.0);\n  mv.xy += position.xy * iSize; gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'varying vec2 vUv; varying float vA; varying vec3 vC;\n' +
        'void main(){ vec2 d = vUv - 0.5; float r2 = dot(d, d) * 4.0; float a = exp(-r2 * ' + ((opts && opts.soft) || '2.6') + ') * (1.0 - smoothstep(0.7, 1.0, r2));\n  gl_FragColor = vec4(vC, vA * a); }'
    });
    k.S.mats.push(m);
    var mesh = new T.Mesh(cg, m);
    mesh.frustumCulled = false; mesh.renderOrder = (opts && opts.order) || 10; mesh.userData.noPick = true; mesh.userData.keep = true;
    k.g.add(mesh);
    return { mesh: mesh, c: aC, k: aK, a: aA, s: aS, done: function () { aC.needsUpdate = aK.needsUpdate = aA.needsUpdate = aS.needsUpdate = true; } };
  }

  /* a crew member (true size, h 1.8): boots, boiler suit with reflective tape, gloves, head and hard hat, facing +z.
     pose "stand" (default), "reach" (right hand forward, at work on something) or "kneel" (on the right knee). gear
     "scba": the breathing apparatus (see scba_wearer). color = the suit, helmet = the hard hat. at = between the feet */
  var WPOSE = {
    stand: { hip: 0.92, k: [[-0.1, 0.5, 0.03], [0.1, 0.5, 0.03]], a: [[-0.11, 0.1, 0], [0.11, 0.1, 0]], foot: ['flat', 'flat'],
             e: [[-0.26, 1.17, -0.02], [0.26, 1.17, -0.02]], w: [[-0.28, 0.91, 0.05], [0.28, 0.91, 0.05]] },
    reach: { hip: 0.92, k: [[-0.1, 0.5, 0.06], [0.1, 0.5, -0.02]], a: [[-0.11, 0.1, 0.12], [0.11, 0.1, -0.1]], foot: ['flat', 'flat'],
             e: [[-0.26, 1.17, -0.02], [0.3, 1.3, 0.2]], w: [[-0.28, 0.91, 0.05], [0.28, 1.4, 0.46]] },
    kneel: { hip: 0.52, k: [[-0.1, 0.5, 0.45], [0.11, 0.07, 0.04]], a: [[-0.11, 0.1, 0.44], [0.11, 0.11, -0.42]], foot: ['flat', 'toe'],
             e: [[-0.24, 0.8, 0.17], [0.24, 0.8, 0.17]], w: [[-0.16, 0.6, 0.4], [0.16, 0.6, 0.4]] }
  };
  function worker(k, p, gear) {
    var self = k.cur, f = num(p.h, 1.8) / 1.8, P = WPOSE[p.pose] || WPOSE.stand, s, x, H, K, A, E, W, Sh, dir;
    var cov = M(k, p, 'overall'), boot = k.mat({ color: '#25292d', rough: 0.75, metal: 0.05 }), skin = k.mat('skin');
    var glove = k.mat({ color: gear === 'scba' ? '#2b333c' : '#c9973a', rough: 0.85, metal: 0 });
    var tape = k.mat({ color: '#dfe4e8', rough: 0.3, metal: 0.45 }), hat = k.mat(p.helmet ? { color: p.helmet, rough: 0.4, metal: 0 } : 'helmet');
    var ink = k.mat({ color: '#2a2a2a', rough: 0.6, metal: 0 });
    k.push([0, 0, 0], 0, f);
    var hipY = P.hip, sh = hipY + 0.53, bot = hipY + 0.06, hy = sh + 0.2;
    for (s = 0; s < 2; s++) {
      x = s ? 0.1 : -0.1; H = [x, hipY, 0]; K = P.k[s]; A = P.a[s];
      capsule(k, H, K, 0.084, 0.06, cov); capsule(k, lerp3(K, A, 0.02), lerp3(K, A, 0.45), 0.058, 0.06, cov); capsule(k, lerp3(K, A, 0.45), A, 0.06, 0.045, cov);
      k.seg(lerp3(K, A, 0.6), lerp3(K, A, 0.7), 0.058, tape, { seg: 12, open: true });            /* the tape round the shin */
      if (P.foot[s] === 'toe') { rbox(k, 0.12, 0.12, 0.27, 0.035, boot, A[0], 0.08, A[2] - 0.08, { rx: -1.1 }); }
      else {
        k.cyl('y', 0.058, 0.15, boot, A[0], A[1] + 0.01, A[2], { seg: 12 });
        rbox(k, 0.115, 0.09, 0.28, 0.04, boot, A[0], 0.06, A[2] + 0.06);
        k.box(0.125, 0.025, 0.3, k.mat({ color: '#141618', rough: 0.9, metal: 0 }), A[0], 0.0125, A[2] + 0.06);   /* the sole */
      }
    }
    rbox(k, 0.36, 0.2, 0.25, 0.07, cov, 0, hipY + 0.03, 0);                                        /* the hips */
    var tg = new T.CylinderGeometry(0.2, 0.168, sh - bot, 16), tm = k.add(tg, cov, 0, (sh + bot) / 2, 0.005);
    tm.scale.z = 0.62;
    var dome = k.add(new T.SphereGeometry(0.2, 16, 6, 0, Math.PI * 2, 0, Math.PI / 2), cov, 0, sh, 0.005);
    dome.scale.set(1, 0.42, 0.62);
    [sh - 0.21, bot + 0.1].forEach(function (y) {                                                    /* the tape round chest and waist */
      var rr = 0.168 + 0.032 * (y - bot) / (sh - bot) + 0.006, b0 = k.add(new T.CylinderGeometry(rr, rr, 0.05, 16, 1, true), tape, 0, y, 0.005);
      b0.scale.z = 0.63;
    });
    for (s = 0; s < 2; s++) {
      x = s ? 1 : -1; Sh = [x * 0.2, sh - 0.04, 0]; E = P.e[s]; W = P.w[s];
      k.ball(0.072, cov, Sh[0], Sh[1], Sh[2], { seg: 12 });
      capsule(k, Sh, E, 0.064, 0.052, cov); capsule(k, E, W, 0.05, 0.043, cov);
      dir = new T.Vector3(W[0] - E[0], W[1] - E[1], W[2] - E[2]).normalize();
      k.cyl('y', 0.05, 0.05, glove, W[0] + dir.x * 0.01, W[1] + dir.y * 0.01, W[2] + dir.z * 0.01, { seg: 10 }).quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), dir);   /* cuff */
      var hc = [W[0] + dir.x * 0.08, W[1] + dir.y * 0.08, W[2] + dir.z * 0.08];
      var hd = k.ball(0.05, glove, hc[0], hc[1], hc[2], { seg: 10 });
      hd.scale.set(0.7, 1.35, 1.05); hd.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), dir);
      k.seg([hc[0] - x * 0.01, hc[1], hc[2] + 0.02], [hc[0] + dir.x * 0.03 - x * 0.03, hc[1] + dir.y * 0.03, hc[2] + dir.z * 0.03 + 0.05], 0.018, glove, { seg: 6 });   /* thumb */
      if (s === 1 && p.tool === 'radio') {                                                            /* a hand-held radio in the right hand */
        rbox(k, 0.06, 0.14, 0.035, 0.012, k.mat('steel_black'), hc[0], hc[1] + 0.04, hc[2] + 0.03);
        k.cyl('y', 0.007, 0.12, k.mat('steel_black'), hc[0] + 0.015, hc[1] + 0.17, hc[2] + 0.03, { seg: 6 });
      }
    }
    k.cyl('y', 0.052, 0.12, skin, 0, sh + 0.05, 0.01, { seg: 12 });
    var col0 = k.ring('y', 0.085, 0.025, cov, 0, sh + 0.04, 0.0, { seg: 16 }); col0.scale.z = 0.8;       /* collar */
    var head = k.ball(0.1, skin, 0, hy, 0.01, { seg: 18 }); head.scale.set(0.92, 1.12, 1.02);
    k.ball(0.022, skin, 0, hy - 0.015, 0.112, { seg: 8 });                                            /* nose, ears, eyes */
    [-1, 1].forEach(function (e) { k.ball(0.026, skin, e * 0.094, hy, 0.0, { seg: 8 }).scale.set(0.5, 1, 0.8); k.ball(0.011, ink, e * 0.036, hy + 0.025, 0.1, { seg: 6 }); });
    var hd0 = k.add(new T.SphereGeometry(0.122, 18, 7, 0, Math.PI * 2, 0, Math.PI / 2), hat, 0, hy + 0.055, 0.0);
    hd0.scale.set(1, 0.92, 1.12);
    k.cyl('y', 0.13, 0.014, hat, 0, hy + 0.05, 0.02, { seg: 22 }).scale.z = 1.18;                   /* brim */
    k.box(0.028, 0.02, 0.24, hat, 0, hy + 0.16, 0.0);                                                 /* ridge */
    k.anchor('label', [0, hy + 0.2, 0]);
    if (gear === 'scba') {
      var blk = k.mat('steel_black'), rub = k.mat('rubber'), ste = k.mat('steel'), cy = sh - 0.27;
      k.cur = self; k.sub(subId(k, p, 'set'), { pick: true });
      rbox(k, 0.3, 0.56, 0.04, 0.03, blk, 0, cy, -0.15);                                                /* back plate */
      var cm = k.mat({ color: p.cylinder || '#d9d4c3', rough: 0.4, metal: 0.25 });                        /* composite cylinder, valve down */
      k.cyl('y', 0.085, 0.46, cm, 0, cy + 0.03, -0.26, { seg: 18 });
      k.ball(0.085, cm, 0, cy + 0.26, -0.26, { seg: 14 }).scale.y = 0.6;
      k.ball(0.085, cm, 0, cy - 0.2, -0.26, { seg: 14 }).scale.y = 0.6;
      k.cyl('y', 0.087, 0.07, k.mat('amber'), 0, cy + 0.12, -0.26, { seg: 18, open: true });
      k.cyl('y', 0.03, 0.08, ste, 0, cy - 0.27, -0.26, { seg: 10 });
      k.ring('z', 0.045, 0.01, blk, 0, cy - 0.3, -0.21, { seg: 14 });                                   /* the cylinder valve's handwheel */
      k.box(0.08, 0.05, 0.06, blk, 0.05, cy - 0.31, -0.18);                                             /* the reducer */
      [-1, 1].forEach(function (e) {
        k.run([[e * 0.1, cy + 0.25, -0.15], [e * 0.11, sh + 0.03, -0.08], [e * 0.11, sh + 0.01, 0.07], [e * 0.1, sh - 0.22, 0.135], [e * 0.1, bot + 0.1, 0.12]], 0.02, rub, { seg: 6 });
      });
      var belt = k.ring('y', 0.18, 0.024, rub, 0, bot + 0.08, 0.005, { seg: 20 }); belt.scale.z = 0.66;
      k.box(0.1, 0.06, 0.03, blk, 0, bot + 0.08, 0.13);                                                 /* buckle */
      k.anchor('label', [0.11, sh + 0.05, -0.06]);                                                      /* on the shoulder strap: seen from the front and the back */
      k.cur = self; k.sub(subId(k, p, 'gauge'), { pick: true });
      var gy0 = sh - 0.17;
      k.tube([[-0.11, sh + 0.0, -0.05], [-0.15, sh - 0.06, 0.13], [-0.15, gy0 + 0.05, 0.18]], 0.013, rub, { seg: 6 });
      k.cyl('z', 0.048, 0.04, blk, -0.15, gy0, 0.18, { seg: 18 });
      k.cyl('z', 0.04, 0.006, k.mat('trim'), -0.15, gy0, 0.202, { seg: 18 });
      k.box(0.005, 0.03, 0.004, k.mat('red'), -0.15, gy0 + 0.006, 0.207, { rz: -0.6 });
      k.anchor('label', [-0.15, gy0, 0.21]);
      k.cur = self; k.sub(subId(k, p, 'mask'), { pick: true });
      var rim = k.ring('z', 0.085, 0.017, rub, 0, hy - 0.01, 0.085, { seg: 22 }); rim.scale.set(1, 1.28, 1);
      var vis = k.ball(0.088, k.mat('glass', { opacity: 0.45 }), 0, hy + 0.005, 0.07, { seg: 16, cast: false }); vis.scale.set(1, 1.25, 0.55);
      k.cyl('z', 0.042, 0.06, blk, 0, hy - 0.07, 0.14, { seg: 14 });                                     /* demand valve */
      k.cyl('z', 0.03, 0.02, k.mat('steel_dark'), 0, hy - 0.07, 0.175, { seg: 14 });
      var strap = k.ring('y', 0.105, 0.012, rub, 0, hy + 0.0, 0.0, { seg: 18 }); strap.scale.z = 1.05;
      k.tube([[0.03, hy - 0.08, 0.16], [0.09, sh - 0.06, 0.18], [0.16, sh - 0.3, 0.15], [0.15, bot + 0.12, 0.12]], 0.016, rub, { seg: 6 });
      k.anchor('label', [0, hy + 0.02, 0.12]);
      k.cur = self;
    }
    k.pop();
  }
  define('worker', function (k, p) { worker(k, p, p.gear || 'none'); });
  /* a crew member in self-contained breathing apparatus: full-face mask with demand valve and head harness, back plate
     with the cylinder (valve down), shoulder straps and belt, pressure gauge on the chest hose. Sub-parts: mask, set, gauge */
  define('scba_wearer', function (k, p) { worker(k, p, 'scba'); });

  /* a gas carrier's cargo manifold at the ship's side, true size: the lines across the deck from their headers (liquid
     header low, vapour header high), each with its manifold valve and hydraulic actuator (open / shut indicator), a
     pressure gauge, a drain cock, the ochre ISO 14726 band and a name plate, the reducer spool and the presentation
     flange with its blank, the stainless drip tray under the flanges, the deck and the side rail. lines "LVL" (L liquid,
     V vapour, left to right), spacing 2, h 1.1 (flange centre over the deck), rl / rv (pipe radii). The ship's side is
     at +z. at = the deck under the middle line's flange. Sub-parts: liquid, vapour, valves, gauges, flanges, tray.
     States "<id>.shut" (the valves' indicators), "<id>.blank" (1: blanks on, 0: off) */
  define('cargo_manifold', function (k, p) {
    var self = k.cur, kinds = String(p.lines || 'LVL').toUpperCase().replace(/[^LV]/g, '').split(''), sp = num(p.spacing, 2.0), h = num(p.h, 1.1);
    /* run: the flange-to-header depth (4.4; under 4 the short form for a small deck: no spool, the valve and the gauge
       closer in); headers false: the lines go down through the deck instead of into the headers */
    var n = kinds.length, ext = (n - 1) * sp, zf = 0, zr = 1.15, RUN = Math.max(2.2, num(p.run, 4.4)), short = RUN < 4, hd = p.headers !== false;
    var zi = -RUN, zm = short ? zf : -0.9, zv = short ? zi * 0.62 : zi + 1.9, zg = short ? zi * 0.3 : zv + 0.95;
    var grey = M(k, p, 'pipe'), ochre = k.mat({ color: ISO14726.gas, rough: 0.55, metal: 0.1 }), fl = k.mat('flange'), dk = k.mat('steel_dark');
    var blk = k.mat('steel_black'), ste = k.mat('stainless'), wht = k.mat('trim'), act = k.mat({ color: '#d9a62a', rough: 0.5, metal: 0.15 });
    var ind = lampMat(k, '#2f9e5b', '#2f9e5b', 0.4), bolts = [], posts = [], arms = [], blanks = [], i, x, r, c, ink = k.mat({ color: '#1d2730', rough: 0.6, metal: 0 });
    function R(cc) { return cc === 'V' ? num(p.rv, 0.14) : num(p.rl, 0.21); }
    function sub(nm) { k.cur = self; return k.sub(subId(k, p, nm), { pick: true }); }
    function flange(x0, y0, z0, rr, mat, th) {
      var j, nb = rr > 0.17 ? 16 : 12, a;
      k.cyl('z', rr * 1.7, th || 0.07, mat || fl, x0, y0, z0, { seg: 28 });
      for (j = 0; j < nb; j++) { a = (j + 0.5) / nb * Math.PI * 2; bolts.push([x0 + Math.cos(a) * rr * 1.45, y0 + Math.sin(a) * rr * 1.45, z0]); }
    }
    if (p.deck !== false) {
      k.box(ext + 6, 0.06, RUN + 2.9, k.mat('deck'), 0, -0.03, (0.5 - RUN) / 2);
      for (x = -ext / 2 - 2.9; x <= ext / 2 + 2.95; x += 1.2) { posts.push([x, 0.55, zr]); }
      k.many(new T.CylinderGeometry(0.028, 0.028, 1.1, 8), dk, posts);
      k.cyl('x', 0.032, ext + 6, dk, 0, 1.1, zr, { seg: 8 }); k.cyl('x', 0.022, ext + 6, dk, 0, 0.58, zr, { seg: 8 });
      k.box(ext + 6, 0.12, 0.012, dk, 0, 0.06, zr);
    }
    var Ls = [], Vs = [];
    for (i = 0; i < n; i++) { (kinds[i] === 'V' ? Vs : Ls).push(-ext / 2 + i * sp); }
    if (Ls.length && hd) {                                                                                 /* the liquid header, low */
      sub('liquid');
      var lx0 = Math.min.apply(null, Ls) - 1.6, lx1 = Math.max.apply(null, Ls) + 1.6, rh = R('L') * 1.05;
      k.cyl('x', rh, lx1 - lx0, grey, (lx0 + lx1) / 2, 0.55, zi, { seg: 20 });
      flange(lx0, 0.55, zi, rh, fl); flange(lx1, 0.55, zi, rh, fl);
      [lx0, lx1].forEach(function (xe) { k.cyl('x', rh * 1.7, 0.05, dk, xe + (xe < 0 ? -0.06 : 0.06), 0.55, zi, { seg: 28 }); });
      for (x = lx0 + 0.6; x < lx1; x += 2.2) { k.box(0.16, 0.55 - rh, 0.3, dk, x, (0.55 - rh) / 2, zi); }
    }
    if (Vs.length && hd) {                                                                                 /* the vapour header, high */
      sub('vapour');
      var vx0 = Math.min.apply(null, Vs) - 1.6, vx1 = Math.max.apply(null, Vs) + 1.6, rv = R('V') * 1.05, vy = h + 0.85;
      k.cyl('x', rv, vx1 - vx0, grey, (vx0 + vx1) / 2, vy, zi, { seg: 18 });
      flange(vx0, vy, zi, rv, fl); flange(vx1, vy, zi, rv, fl);
      [vx0, vx1].forEach(function (xe) { k.cyl('x', rv * 1.7, 0.05, dk, xe + (xe < 0 ? -0.06 : 0.06), vy, zi, { seg: 28 }); });
      [vx0 + 0.5, vx1 - 0.5].forEach(function (xp) { k.box(0.12, vy - rv, 0.12, dk, xp, (vy - rv) / 2, zi); k.box(0.4, 0.04, 0.3, dk, xp, vy - rv - 0.02, zi); });
    }
    for (i = 0; i < n; i++) {
      c = kinds[i]; x = -ext / 2 + i * sp; r = R(c);
      var rp = short ? r : r * 0.78, yh = !hd ? 0 : (c === 'V' ? h + 0.85 : 0.55), zend = short ? zf - 0.035 : zm;
      sub(c === 'V' ? 'vapour' : 'liquid');
      k.cyl('z', r, zend - zi, grey, x, h, (zi + zend) / 2, { seg: 22 });
      k.ball(r * 1.02, grey, x, h, zi, { seg: 18 });
      k.cyl('y', r, Math.abs(h - yh), grey, x, (h + yh) / 2, zi, { seg: 22 });
      if (!hd) { k.cyl('y', r * 1.6, 0.08, dk, x, 0.04, zi, { seg: 22 }); }                                  /* the deck penetration */
      k.cyl('z', r + 0.006, short ? 0.2 : 0.3, ochre, x, h, short ? zg + 0.41 : zg - 0.55, { seg: 22, open: true });   /* ISO 14726 band: liquefied gas */
      (short ? [(zi + zv - 0.33) / 2, -0.45] : [zi + 1.0, zm - 0.85]).forEach(function (zs) { k.box(0.14, h - r, 0.14, dk, x, (h - r) / 2, zs); k.box(r * 2.2, 0.05, 0.2, dk, x, h - r - 0.025, zs); });
      if ((c === 'L' && x === Ls[0]) || (c === 'V' && x === Vs[0])) { k.anchor('label', [x, h + r + 0.02, short ? (zv + 0.33 + zg) / 2 : zv - 0.75]); }
      sub('valves');                                                                                         /* manifold ball valve: flanged body, bonnet, actuator */
      flange(x, h, zv - 0.33, r, fl); flange(x, h, zv + 0.33, r, fl);
      k.cyl('z', r * 1.45, 0.56, dk, x, h, zv, { seg: 24 });
      var vb = k.ball(r * 1.55, dk, x, h, zv, { seg: 20 }); vb.scale.set(1, 1, 0.75);
      k.box(r * 1.6, r * 0.9, r * 1.6, dk, x, h + r * 1.2, zv);
      k.cyl('y', 0.05, 0.28, ste, x, h + r * 1.3 + 0.14, zv, { seg: 10 });
      rbox(k, 0.42, 0.3, 0.42, 0.06, act, x, h + r * 1.3 + 0.42, zv);
      k.cyl('x', 0.07, 0.62, act, x, h + r * 1.3 + 0.42, zv, { seg: 14 });                                 /* the cylinder pair */
      k.cyl('y', 0.11, 0.05, blk, x, h + r * 1.3 + 0.6, zv, { seg: 18 });
      arms.push(k.box(0.04, 0.025, 0.19, ind, x, h + r * 1.3 + 0.635, zv, { keep: true }));
      [-1, 1].forEach(function (e) { k.tube([[x + e * 0.31, h + r * 1.3 + 0.42, zv], [x + e * 0.4, h + r * 1.3 + 0.2, zv + 0.1], [x + e * 0.3, 0.05, zv + 0.25]], 0.014, blk, { seg: 6 }); });
      if (x === -ext / 2) { k.anchor('label', [x, h + r * 1.3 + 0.66, zv]); }
      sub('gauges');                                                                                        /* pressure gauge and drain cock */
      k.cyl('y', 0.018, 0.26, ste, x, h + r + 0.13, zg, { seg: 8 });
      k.box(0.06, 0.05, 0.06, dk, x, h + r + 0.12, zg);
      k.cyl('z', 0.075, 0.045, blk, x, h + r + 0.32, zg, { seg: 20 });
      k.cyl('z', 0.064, 0.006, wht, x, h + r + 0.32, zg + 0.025, { seg: 20 });
      k.box(0.006, 0.05, 0.004, k.mat('red'), x + 0.012, h + r + 0.335, zg + 0.03, { rz: -0.5 });
      var zd = short ? zg - 0.22 : zg + 0.45;                                                             /* the drain cock */
      k.cyl('y', 0.025, 0.22, grey, x, h - r - 0.1, zd, { seg: 8 });
      k.box(0.07, 0.07, 0.07, dk, x, h - r - 0.2, zd);
      k.box(0.16, 0.02, 0.03, k.mat('red'), x + 0.07, h - r - 0.2, zd);
      if (x === -ext / 2) { k.anchor('label', [x, h + r + 0.4, zg]); }
      sub('flanges');                                                                                       /* the spool: ship's flange pair, reducer, presentation flange, blank */
      if (!short) {
        flange(x, h, zm - 0.04, r, fl); flange(x, h, zm + 0.04, r, fl);
        k.cyl('z', r * 1.62, 0.012, k.mat({ color: '#30363b', rough: 0.8, metal: 0 }), x, h, zm, { seg: 24 });
        k.cyl('z', r, 0.25, grey, x, h, zm + 0.2, { seg: 22 });
        k.cyl('z', r, 0.35, grey, x, h, zm + 0.5, { seg: 22, r2: rp });
        k.cyl('z', rp, zf - zm - 0.7, grey, x, h, (zm + 0.68 + zf) / 2, { seg: 22 });
      }
      flange(x, h, zf, rp, fl);
      blanks.push(k.cyl('z', rp * 1.7, 0.05, k.mat({ color: '#b6402e', rough: 0.6, metal: 0.2 }), x, h, zf + 0.06, { seg: 28, keep: true }));
      sub(c === 'V' ? 'vapour' : 'liquid');
      rbox(k, 0.46, 0.3, 0.02, 0.03, wht, x, h + 0.62, zr + 0.03);                                          /* the name plate on the rail */
      k.box(0.025, 0.55, 0.025, k.mat('steel_dark'), x, h + 0.25, zr + 0.01);
      text(k, c === 'V' ? 'V' + (Vs.length > 1 ? Vs.indexOf(x) + 1 : '') : 'L' + (Ls.length > 1 ? Ls.indexOf(x) + 1 : ''), x, h + 0.62, zr + 0.045, 0.16, ink);   /* L1, V, L2 */
    }
    k.cur = self;
    sub('flanges'); k.anchor('label', [-ext / 2, h + R(kinds[0]) * 1.4, zf]);
    k.cur = self; k.anchor('label', [-ext / 2, h + R(kinds[0]), short ? zg - 0.2 : (zv + zg) / 2]);      /* the manifold as a whole: on its first line's pipe */
    k.cur = self;
    var bg = new T.CylinderGeometry(0.016, 0.016, 0.2, 6); bg.rotateX(Math.PI / 2);
    k.many(bg, k.mat('steel_dark'), bolts, { cast: false });
    sub('tray');                                                                                            /* the drip tray under the flanges */
    var tx0 = -ext / 2 - 0.9, tx1 = ext / 2 + 0.9, tz0 = short ? -0.7 : zm - 0.55, tz1 = zf + (short ? 0.7 : 0.5), tw = tx1 - tx0, td = tz1 - tz0, th = 0.22;
    k.box(tw, 0.02, td, ste, (tx0 + tx1) / 2, 0.03, (tz0 + tz1) / 2);
    k.box(tw, th, 0.02, ste, (tx0 + tx1) / 2, th / 2 + 0.02, tz0); k.box(tw, th, 0.02, ste, (tx0 + tx1) / 2, th / 2 + 0.02, tz1);
    k.box(0.02, th, td, ste, tx0, th / 2 + 0.02, (tz0 + tz1) / 2); k.box(0.02, th, td, ste, tx1, th / 2 + 0.02, (tz0 + tz1) / 2);
    [tz0, tz1].forEach(function (zz) { k.box(tw + 0.06, 0.03, 0.07, ste, (tx0 + tx1) / 2, th + 0.035, zz); });   /* the lip */
    [tx0, tx1].forEach(function (xx) { k.box(0.07, 0.03, td + 0.06, ste, xx, th + 0.035, (tz0 + tz1) / 2); });
    k.cyl('y', 0.035, 0.12, ste, tx1 - 0.3, 0.1, tz1 - 0.3, { seg: 10 });
    k.anchor('label', [tx1 - 0.2, th + 0.02, tz1]);
    k.cur = self;
    k.state(self.id + '.shut', 0, function (v) {
      glow(ind, 0.5, v > 0.5 ? '#c8382b' : '#2f9e5b', v > 0.5 ? '#c8382b' : '#2f9e5b', k);
      arms.forEach(function (a) { a.rotation.y = v * Math.PI / 2; });
    });
    k.state(self.id + '.blank', 1, function (v) { blanks.forEach(function (o) { o.visible = v > 0.5; }); });
  });

  /* a portable dew-point meter (drawn 10 times real size): the hand-held body with the display (dew point in degrees C),
     the keys, the stainless sample cell on top with inlet and outlet, the flow meter (glass tube and float) on its side,
     and the sample hose to its quick coupling on the deck. States "<id>.reading" (0 = +10 to 1 = -60 C), "<id>.flow"
     (the float rises). Sub-parts: body, display, cell, flowmeter, hose */
  define('dew_point_meter', function (k, p) {
    var self = k.cur, W = 1.1, H = 2.3, D = 0.55, zf = D / 2 + 0.01, ste = k.mat('stainless');
    var body = k.mat({ color: p.color || '#2f5f8a', rough: 0.55, metal: 0.05 }), boot = k.mat({ color: '#2a3138', rough: 0.85, metal: 0.03 });
    var blk = k.mat('steel_black'), lcd = k.mat({ color: '#b5c79a', rough: 0.25, metal: 0 }), ink = k.mat({ color: '#16221a', rough: 0.7, metal: 0 });
    var wht = k.mat({ color: '#eef2f5', rough: 0.5, metal: 0 }), rub = k.mat('rubber');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('body');
    rbox(k, W, H, D, 0.16, body, 0, H / 2 + 0.04, 0);
    rbox(k, W + 0.08, 0.3, D + 0.08, 0.12, boot, 0, 0.15, 0); rbox(k, W + 0.08, 0.26, D + 0.08, 0.12, boot, 0, H - 0.08, 0);
    text(k, 'HYGROMETER', 0, 0.5, zf + 0.02, 0.075, wht);
    var keys = [[-0.27, 0.86], [0, 0.86], [0.27, 0.86], [-0.27, 0.68], [0, 0.68], [0.27, 0.68]];
    keys.forEach(function (q, j) { rbox(k, 0.2, 0.11, 0.05, 0.03, j === 1 ? k.mat('green') : blk, q[0], q[1], zf + 0.01); });
    k.anchor('label', [0.45, 0.5, zf]);
    sub('display');
    rbox(k, 0.88, 0.66, 0.03, 0.05, blk, 0, 1.45, zf);
    rbox(k, 0.76, 0.54, 0.02, 0.03, lcd, 0, 1.45, zf + 0.012);
    var zs = zf + 0.03, set = readout(k, 4, -0.08, 1.5, zs, 0.145, ink);
    k.ring('z', 0.018, 0.006, ink, 0.22, 1.58, zs, { seg: 10 }); text(k, 'C', 0.28, 1.53, zs, 0.09, ink);
    text(k, 'TD', -0.25, 1.27, zs, 0.08, ink);
    k.anchor('label', [0.4, 1.45, zf + 0.03]);
    sub('cell');
    var cy = H + 0.04 + 0.12;
    k.cyl('x', 0.16, 0.56, ste, 0, cy, 0, { seg: 22 });
    [-0.3, 0.3].forEach(function (xx) { k.cyl('x', 0.13, 0.05, k.mat('steel_dark'), xx, cy, 0, { seg: 6 }); });
    k.cyl('x', 0.05, 0.22, ste, -0.42, cy, 0, { seg: 10 }); k.cyl('x', 0.04, 0.2, ste, 0.42, cy, 0, { seg: 10 });
    k.ring('x', 0.06, 0.014, k.mat('steel_dark'), -0.5, cy, 0, { seg: 12 });
    k.anchor('label', [0, cy + 0.17, 0]);
    sub('flowmeter');
    var fx = W / 2 + 0.2;
    k.box(0.06, 1.2, 0.2, k.mat('steel_dark'), W / 2 + 0.06, 1.55, 0);
    [0.95, 2.15].forEach(function (yb) { k.box(fx - W / 2, 0.08, 0.12, k.mat('steel_dark'), (fx + W / 2) / 2, yb, 0); });   /* the brackets */
    k.cyl('y', 0.08, 0.1, blk, fx, 2.15, 0, { seg: 14 }); k.cyl('y', 0.08, 0.1, blk, fx, 0.95, 0, { seg: 14 });
    k.cyl('y', 0.055, 1.1, k.mat('glass', { opacity: 0.4 }), fx, 1.55, 0, { seg: 16, cast: false });
    var ticks = []; for (var t0 = 0; t0 < 8; t0++) { ticks.push([fx, 1.1 + t0 * 0.12, 0.05]); }
    k.many(new T.BoxGeometry(0.06, 0.008, 0.008), ink, ticks, { cast: false });
    var flt = k.ball(0.045, k.mat('red'), fx, 1.08, 0, { seg: 10, keep: true });
    k.run([[0.42 + 0.1, cy, 0], [fx, cy, 0], [fx, 2.2, 0]], 0.03, ste, { seg: 8 });
    k.anchor('label', [fx + 0.06, 1.55, 0]);
    sub('hose');
    k.tube([[-0.52, cy, 0], [-0.9, cy - 0.05, 0.1], [-1.25, 1.4, 0.4], [-1.35, 0.5, 0.8], [-1.5, 0.08, 1.2], [-1.9, 0.07, 1.5]], 0.045, rub, { seg: 10 });
    k.seg([-1.9, 0.08, 1.5], [-2.15, 0.08, 1.7], 0.08, ste, { seg: 14 });
    k.ring('y', 0.085, 0.015, k.mat('steel_dark'), -2.0, 0.08, 1.58, { seg: 14 }).rotation.set(Math.PI / 2, 0, -0.66);
    k.anchor('label', [-1.3, 0.6, 0.8]);
    k.cur = self;
    k.state(self.id + '.reading', num(p.reading, 0.7), function (v) { var dp = 10 - v * 70; set((dp < 0 ? '-' : '') + fix1(Math.abs(dp))); });
    k.state(self.id + '.flow', 1, function (v) { flt.position.y = 1.08 + v * 0.55; });
  });

  /* a jet fire from a pressurised gas line, true size: the line on its pipe supports ends in an open flange (the failed
     joint), and the flame leaves it along dir as a long teardrop: a white-yellow core at the flange, an orange body,
     a red-orange tip. len 2.6 (flame length), h 1.2 (line height), dir [1, 0, 0] (level; an upward part leans the flame
     up), bend [x, y, z] (a push on
     the flame, a spray or the wind: the tip leans that way), smoke (true: soot off the tip). at = the deck under the flange. The
     state "<id>.on" (default 1) burns it; it flickers when the scene moves. Sub-parts: line, flame */
  define('jet_flame', function (k, p) {
    var self = k.cur, L = num(p.len, 2.6), h = num(p.h, 1.2), r = num(p.r, 0.15), dk = k.mat('steel_dark'), fl = k.mat('flange');
    var dir = new T.Vector3().fromArray(v3(p.dir, [1, 0, 0])).normalize(), bend = new T.Vector3().fromArray(v3(p.bend, [0, 0, 0]));
    if (Math.abs(dir.y) > 0.01) { bend.y += dir.y * 1.2; dir.y = 0; if (dir.lengthSq() < 1e-6) { dir.set(1, 0, 0); } dir.normalize(); }   /* the line lies level: an upward "dir" leans the flame up from the flange */
    var lite = k.S.lite, N = lite ? 40 : 80, NS = p.smoke === true ? (lite ? 14 : 26) : 0, i;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('line');
    var back = dir.clone().multiplyScalar(-1), yaw = Math.atan2(back.z, back.x), lineLen = num(p.line, 3.2);
    k.push([0, h, 0], -yaw / DEG);
    var gm = M(k, p, 'pipe');
    k.cyl('x', r, lineLen, gm, lineLen / 2 + 0.04, 0, 0, { seg: 20 });
    k.cyl('x', r * 1.7, 0.06, fl, 0.03, 0, 0, { seg: 26 });                                              /* the line's flange, its gasket blown, the spool gone */
    k.cyl('x', r * 1.6, 0.012, k.mat({ color: '#1e1e1e', rough: 0.9, metal: 0 }), -0.006, 0, 0, { seg: 24 });
    k.cyl('x', r * 0.92, 0.04, k.mat({ color: '#141414', rough: 0.95, metal: 0 }), -0.01, 0, 0, { seg: 20 });   /* the scorched mouth */
    var bl = [], j; for (j = 0; j < 12; j++) { bl.push({ at: [0.03, Math.sin(j / 12 * 6.283) * r * 1.45, Math.cos(j / 12 * 6.283) * r * 1.45], rz: Math.PI / 2 }); }
    k.many(new T.CylinderGeometry(0.016, 0.016, 0.2, 6), dk, bl);
    k.cyl('x', r + 0.006, 0.25, k.mat({ color: ISO14726.gas, rough: 0.55, metal: 0.1 }), 1.0, 0, 0, { seg: 20, open: true });
    [0.7, lineLen - 0.3].forEach(function (xs) { k.box(0.14, h - r, 0.14, dk, xs, -(h - r) / 2 - r, 0); k.box(0.2, 0.05, r * 2.4, dk, xs, -r - 0.025, 0); k.box(0.4, 0.03, 0.4, dk, xs, -h + 0.015, 0); });
    k.anchor('label', [lineLen * 0.6, r + 0.05, 0]);
    k.pop();
    sub('flame');
    var org = new T.Vector3(0, h, 0).addScaledVector(dir, 0.05), sp = sprites(k, N + NS, { soft: '2.2' });
    var ph = [], rnd = seeded(hashId(self.id) + 3), col = new T.Color(), cA = new T.Color('#fff6d8'), cB = new T.Color('#ffc23a'), cC = new T.Color('#f2721c'), cD = new T.Color('#e0521c'), cS = new T.Color('#3b3835');
    for (i = 0; i < N + NS; i++) { ph.push([rnd(), rnd() * 6.283, Math.sqrt(rnd()), rnd()]); }
    var side = new T.Vector3().crossVectors(dir, Math.abs(dir.y) > 0.9 ? new T.Vector3(1, 0, 0) : new T.Vector3(0, 1, 0)).normalize(), up2 = new T.Vector3().crossVectors(side, dir).normalize();
    function at(s) { return org.clone().addScaledVector(dir, s * L).addScaledVector(bend, s * s * L); }
    var tmp = new T.Vector3();
    function place(t) {
      for (i = 0; i < N + NS; i++) {
        /* the flame: a tight bright jet at the flange that widens and billows; smoke rolls off its tip */
        var f = ph[i], smoke = i >= N, s = smoke ? 0.75 + ((f[0] + t * 0.18) % 1) * 0.5 : Math.pow((f[0] + t * 0.55) % 1, 1.6) * 1.0;
        var wdt = smoke ? 0.2 * L : (0.01 + 0.1 * Math.pow(Math.sin(Math.PI * Math.min(1, s) * 0.82), 1.3)) * L, q = at(s), rr = wdt * Math.sqrt(f[2]) * 0.55;   /* a long teardrop */
        tmp.copy(q).addScaledVector(side, Math.cos(f[1]) * rr).addScaledVector(up2, Math.sin(f[1]) * rr + (smoke ? (s - 0.75) * L * 0.12 : 0));
        sp.c.setXYZ(i, tmp.x, tmp.y, tmp.z);
        if (smoke) { col.copy(cS); sp.a.setX(i, 0.3 * Math.min(1, (s - 0.75) * 6) * (1 - (s - 0.75) / 0.5)); sp.s.setX(i, wdt * 1.2); }
        else {
          if (s < 0.15) { col.copy(cA).lerp(cB, s / 0.15); } else if (s < 0.55) { col.copy(cB).lerp(cC, (s - 0.15) / 0.4); } else { col.copy(cC).lerp(cD, Math.min(1, (s - 0.55) / 0.45)); }
          var flick = 0.8 + 0.2 * Math.sin(t * 9 + f[3] * 20), edge = 1 - f[2] * 0.5;
          if (f[2] > 0.6 && s > 0.12) { col.lerp(cC, 0.5); }                                               /* the outer sheath runs more orange */
          sp.a.setX(i, 0.22 * (s > 0.8 ? (1 - s) * 5 : 1) * flick * edge); sp.s.setX(i, Math.max(0.04, wdt * (0.3 + f[3] * 0.25)));   /* licks over the layers */
        }
        sp.k.setXYZ(i, col.r, col.g, col.b);
      }
      sp.done();
    }
    place(0);
    /* the body: three nested teardrops along the jet (outer red-orange, body orange-yellow, core white-yellow), each
       fading at its edges and its tip, bent like the jet */
    var qd = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), dir), qi = qd.clone().invert(), bl0 = bend.clone().applyQuaternion(qi);
    function teardrop(len, rm, c0, c1, a0, order) {
      var pts = [], n = 22, u, rr;
      for (j = 0; j <= n; j++) {
        u = j / n;
        rr = (r * 0.75 + (rm - r * 0.75) * Math.sin(Math.min(u / 0.35, 1) * Math.PI / 2)) * (u < 0.35 ? 1 : Math.pow(Math.cos((u - 0.35) / 0.65 * Math.PI / 2), 0.8));
        pts.push(new T.Vector2(Math.max(0.002, rr), u * len));
      }
      var g = new T.LatheGeometry(pts, lite ? 14 : 22), pa = g.getAttribute('position'), q;
      for (q = 0; q < pa.count; q++) { u = pa.getY(q) / L; pa.setXYZ(q, pa.getX(q) + bl0.x * u * u * L, pa.getY(q) + bl0.y * u * u * L, pa.getZ(q) + bl0.z * u * u * L); }
      g.computeVertexNormals();
      var m = new T.ShaderMaterial({
        transparent: true, depthWrite: false, side: T.FrontSide,
        uniforms: { cA: { value: new T.Color(c0) }, cB: { value: new T.Color(c1) }, uA: { value: a0 }, uL: { value: len } },
        vertexShader: 'varying float vT; varying vec3 vN; varying vec3 vV; uniform float uL;\n' +
          'void main(){ vT = position.y / uL; vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
        fragmentShader: 'varying float vT; varying vec3 vN; varying vec3 vV; uniform vec3 cA; uniform vec3 cB; uniform float uA;\n' +
          'void main(){ float e = smoothstep(0.05, 0.45, abs(dot(vN, vV))); vec3 c = mix(cA, cB, smoothstep(0.0, 1.0, vT));\n' +
          '  gl_FragColor = vec4(c, uA * e * (1.0 - smoothstep(0.93, 1.0, vT)) * smoothstep(0.0, 0.04, vT)); }'
      });
      k.reg(m);
      var mesh = k.add(g, m, org.x, org.y, org.z, { cast: false, recv: false, keep: true, order: order });
      mesh.quaternion.copy(qd);
      return mesh;
    }
    var layers = [teardrop(L, 0.1 * L, '#ff8a24', '#c8361a', 0.92, 10), teardrop(L * 0.8, 0.065 * L, '#ffcf4a', '#f2761e', 0.95, 11),
      teardrop(L * 0.45, 0.032 * L, '#fffbe8', '#ffd86a', 1.0, 12)];
    var glowM = lampMat(k, '#ffd27a', '#ffb347', 1.4);                                                   /* the flange face lit by the fire */
    var sheath = k.add(new T.RingGeometry(r * 0.95, r * 1.6, 24), glowM, org.x - dir.x * 0.02, org.y, org.z - dir.z * 0.02, { cast: false, keep: true });
    sheath.lookAt(org.clone().add(dir));
    var hot = null;
    if (!lite) { hot = new T.PointLight(0xff8a3a, 0, L * 2.2, 2); hot.position.copy(at(0.4)); k.g.add(hot); }
    var mid = at(0.45); k.anchor('label', [mid.x, mid.y + L * 0.06, mid.z]);
    k.cur = self;
    k.state(self.id + '.on', num(p.on, 1), function (v) {
      sp.mesh.visible = sheath.visible = v > 0.5; layers.forEach(function (m) { m.visible = v > 0.5; });
      if (hot) { hot.intensity = v > 0.5 ? 2.2 : 0; }
    });
    k.anim(self.id, function (t, on) {
      if (!on) { return false; }
      place(reduce ? 0 : t);
      layers.forEach(function (m, n) { var w0 = 1 + 0.06 * Math.sin(t * (11 + n * 3) + n); m.scale.set(w0, 1 + 0.04 * Math.sin(t * 7 + n), w0); });
      return !reduce;
    });
  });

  /* a ship's oxygen resuscitator open in its case, true size: the case with its lid up, the medical oxygen cylinder
     (white), the regulator with its contents gauge and flow selector, the oxygen tube to the bag-valve-mask (self-
     inflating bag, valve, clear mask with its cushion), the reservoir bag and a row of airways. at = the floor under the
     case's centre. States "<id>.open" (the lid, default 1), "<id>.flow" (the gauge needle, 0..1). Sub-parts: case,
     cylinder, regulator, bag, mask, airways */
  define('oxygen_resuscitator', function (k, p) {
    var self = k.cur, W = 0.62, D = 0.46, Hc = 0.16, t = 0.012, cs = k.mat({ color: p.color || '#e2672a', rough: 0.55, metal: 0.05 });
    var foam = k.mat({ color: '#3a3f45', rough: 0.95, metal: 0 }), blk = k.mat('steel_black'), ste = k.mat('stainless'), wht = k.mat({ color: '#f1f3f4', rough: 0.4, metal: 0.1 });
    var grn = k.mat({ color: '#3f9e63', rough: 0.5, metal: 0 }), clear = k.mat('glass', { opacity: 0.5 }), rub = k.mat('rubber');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('case');
    rbox(k, W, 0.03, D, 0.03, cs, 0, 0.015, 0);
    k.box(W, Hc, t, cs, 0, Hc / 2, D / 2 - t / 2); k.box(W, Hc, t, cs, 0, Hc / 2, -D / 2 + t / 2);
    k.box(t, Hc, D, cs, W / 2 - t / 2, Hc / 2, 0); k.box(t, Hc, D, cs, -W / 2 + t / 2, Hc / 2, 0);
    k.box(W - 2 * t, 0.05, D - 2 * t, foam, 0, 0.055, 0);
    [-0.18, 0.18].forEach(function (x) { k.box(0.07, 0.03, 0.02, blk, x, Hc - 0.03, D / 2 + 0.008); });       /* the catches */
    k.box(0.16, 0.025, 0.025, blk, 0, Hc - 0.02, D / 2 + 0.03);                                            /* the handle */
    var lid = k.push([0, Hc, -D / 2]);
    k.box(W, t, D, cs, 0, 0, D / 2, { keep: true }); k.box(W, 0.05, t, cs, 0, -0.025, D - t / 2, { keep: true });
    k.box(W - 0.05, 0.03, D - 0.05, foam, 0, -0.02, D / 2, { keep: true });                               /* the lid's foam and its instruction card */
    k.box(0.3, 0.003, 0.2, k.mat({ color: '#f1f3f4', rough: 0.8, metal: 0 }), 0, -0.036, D * 0.55, { keep: true });
    var tg0 = k.push([0, -0.039, D * 0.62]); tg0.rotation.x = Math.PI / 2;
    text(k, 'OXYGEN', 0, 0, 0, 0.04, k.mat({ color: '#1f6b3e', rough: 0.6, metal: 0 }));
    k.pop();
    k.pop();
    k.anchor('label', [W / 2 - 0.05, Hc, D / 2]);
    sub('cylinder');
    var cyY = 0.08 + 0.055, cz = -0.14;
    k.cyl('x', 0.055, 0.34, wht, -0.08, cyY, cz, { seg: 20 });
    k.ball(0.055, wht, -0.25, cyY, cz, { seg: 14 }).scale.x = 0.6;
    var shd = k.ball(0.055, wht, 0.09, cyY, cz, { seg: 14 }); shd.scale.x = 0.75;                           /* white shoulder: medical oxygen */
    k.cyl('x', 0.02, 0.05, ste, 0.15, cyY, cz, { seg: 10 });
    text(k, 'O2', -0.1, cyY + 0.0, cz + 0.057, 0.04, k.mat({ color: '#2a2a2a', rough: 0.6, metal: 0 }));
    [-0.2, 0.0].forEach(function (xs) {                                                                    /* the cradle in the foam and the straps */
      k.box(0.05, 0.05, 0.14, foam, xs, 0.105, cz);
      k.add(new T.TorusGeometry(0.058, 0.007, 4, 16, Math.PI), k.mat({ color: '#2b3a4a', rough: 0.8, metal: 0 }), xs, cyY, cz, { ry: Math.PI / 2 });
    });
    k.anchor('label', [-0.12, cyY + 0.06, cz]);
    sub('regulator');
    rbox(k, 0.08, 0.07, 0.08, 0.015, k.mat('steel_mid'), 0.21, cyY, cz);
    k.cyl('y', 0.035, 0.025, blk, 0.21, cyY + 0.05, cz, { seg: 18 });                                     /* contents gauge, face up */
    k.cyl('y', 0.029, 0.004, wht, 0.21, cyY + 0.064, cz, { seg: 18 });
    var ndl = k.box(0.003, 0.002, 0.024, k.mat('red'), 0.21, cyY + 0.068, cz - 0.008, { keep: true });
    k.cyl('x', 0.026, 0.03, k.mat('green'), 0.265, cyY, cz, { seg: 16 });                                  /* flow selector */
    k.anchor('label', [0.21, cyY + 0.07, cz]);
    sub('bag');
    var by = 0.135, bz = 0.05;
    var bag = k.ball(0.06, grn, -0.08, by, bz, { seg: 18 }); bag.scale.set(1.9, 0.85, 1);                /* self-inflating bag */
    k.cyl('x', 0.024, 0.07, k.mat('steel_dark'), 0.075, by, bz, { seg: 12 });                             /* patient valve */
    k.cyl('x', 0.02, 0.05, blk, -0.2, by, bz, { seg: 12 });                                                /* intake valve */
    var res = k.ball(0.045, k.mat({ color: '#8fd0a4', rough: 0.4, metal: 0 }), -0.25, 0.1, -0.01, { seg: 12 }); res.scale.set(1.0, 0.45, 1.4);   /* reservoir bag */
    k.seg([-0.225, by, bz], [-0.25, 0.11, 0.02], 0.01, blk, { seg: 6 });
    k.tube([[0.27, cyY, cz], [0.28, 0.11, -0.02], [0.2, 0.09, 0.0], [-0.12, 0.092, -0.0], [-0.24, 0.1, -0.02]], 0.006, k.mat({ color: '#7fd39a', rough: 0.4, metal: 0 }), { seg: 6 });
    k.box(0.4, 0.02, 0.1, foam, -0.06, 0.085, bz);                                                         /* the cut-out it lies in */
    k.anchor('label', [-0.07, by + 0.05, bz]);
    sub('mask');
    var mx0 = 0.22, mz0 = 0.1, my0 = 0.095;                                                                 /* laid cushion down in its own recess */
    k.box(0.15, 0.02, 0.16, foam, mx0, 0.085, mz0);
    var cu = k.ring('y', 0.058, 0.014, k.mat({ color: '#2f3b46', rough: 0.7, metal: 0 }), mx0, my0 + 0.01, mz0, { seg: 18 }); cu.scale.z = 1.15;
    var mk = k.add(new T.SphereGeometry(0.058, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), clear, mx0, my0 + 0.012, mz0, { cast: false });
    mk.scale.set(1, 0.7, 1.15);
    k.cyl('y', 0.016, 0.03, k.mat('steel_dark'), mx0, my0 + 0.065, mz0, { seg: 10 });                     /* the connector to the valve */
    k.anchor('label', [mx0, my0 + 0.07, mz0]);
    sub('airways');
    var cols = ['#e3e3e3', '#3a8fd1', '#2b2b2b', '#4caf50', '#e0c330', '#d33b2f'];
    k.box(0.36, 0.02, 0.07, foam, -0.09, 0.085, 0.172);
    cols.forEach(function (c0, j) {
      var a = k.add(new T.TorusGeometry(0.016 + j * 0.0028, 0.0045, 6, 12, Math.PI * 1.1), k.mat({ color: c0, rough: 0.5, metal: 0 }), -0.23 + j * 0.055, 0.1, 0.172);
      a.rotation.x = -Math.PI / 2;
    });
    k.anchor('label', [-0.09, 0.11, 0.172]);
    k.cur = self;
    k.state(self.id + '.open', num(p.open, 1), function (v) { lid.rotation.x = -v * 1.75; });
    k.state(self.id + '.flow', 0.8, function (v) { ndl.rotation.y = 1.2 - v * 2.4; });
  });

  /* an independent type C cargo tank cut open, true size: the cylindrical pressure shell with dished heads on two
     saddles, a window cut in the near side that shows the shell plate's thickness, the insulation (option), the inside
     with the liquid at its level, the pump column to the sump and the dome on top. Opaque - it never reads as glass. r 3,
     len 14, insulation 0.2 (0: none), level 0.55 (of the diameter), cut 0.45 (window length, of len). at = the floor under
     the tank's centre. Sub-parts: shell, insulation, saddles, dome, liquid, pump. State "<id>.level" */
  define('tank_c_section', function (k, p) {
    var self = k.cur, r = num(p.r, 3), len = num(p.len, 14), ti = num(p.insulation, 0.2), tw = Math.max(0.03, r * 0.012), cl = num(p.cut, 0.45) * len;
    var yc = r + ti + 0.9, a0 = -0.17 * Math.PI, aL = 0.58 * Math.PI, seg = 48, ia = 0.06;                             /* the window: the near side, from under the middle to near the top */
    var shM = M(k, p, 'tank'), inM = k.reg(k.S.lite ? new T.MeshLambertMaterial({ color: k.col('#7f8b96'), side: T.BackSide })
      : new T.MeshStandardMaterial({ color: k.col('#7f8b96'), roughness: 0.7, metalness: 0.3, side: T.BackSide }));
    var cutM = k.mat({ color: '#4c5660', rough: 0.5, metal: 0.5 }), insM = k.mat('insulation'), cladM = k.mat({ color: '#c9d0d6', rough: 0.4, metal: 0.55 });
    var x0 = -cl / 2, x1 = cl / 2, full = Math.PI * 2;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    /* a cylinder band along x from xa to xb; with win, all round but the window from angle f0 over fl (angles in the
       y-z plane from +z towards +y: a point is y = r sin f, z = r cos f) */
    function band(rr, xa, xb, mat, win, o, f0, fl) {
      var g;
      if (!win) { g = new T.CylinderGeometry(rr, rr, xb - xa, seg, 1, true); }
      else { g = new T.CylinderGeometry(rr, rr, xb - xa, seg, 1, true, -f0, full - fl); }
      g.rotateZ(-Math.PI / 2);
      return k.add(g, mat, (xa + xb) / 2, yc, 0, o);
    }
    /* the cut faces of a layer from rIn to rOut: the two ends of the window and its two long edges */
    function edges(rIn, rOut, mat, xa, xb, f0, fl) {
      [xa, xb].forEach(function (xe) {
        var g = new T.RingGeometry(rIn, rOut, 32, 1, f0, fl); g.rotateY(-Math.PI / 2);
        k.add(g, mat, xe, yc, 0, { cast: false });
      });
      [f0, f0 + fl].forEach(function (a) {
        var rm = (rIn + rOut) / 2, t0 = 0.002 + (rOut - rIn);
        k.box(xb - xa, t0, t0, mat, (xa + xb) / 2, yc + Math.sin(a) * rm, Math.cos(a) * rm, { rx: -a });
      });
    }
    var ends = [-len / 2, x0, x1, len / 2];
    sub('shell');
    band(r, ends[0], ends[1], shM); band(r, ends[2], ends[3], shM); band(r, x0, x1, shM, true, null, a0, aL);
    band(r - tw, ends[0], ends[3], inM, false, { cast: false });
    [-1, 1].forEach(function (e) {
      var hg = new T.SphereGeometry(r + ti, seg, 16, 0, Math.PI * 2, 0, Math.PI / 2); hg.rotateZ(-e * Math.PI / 2); hg.scale(0.45, 1, 1);
      k.add(hg, ti > 0 ? cladM : shM, e * len / 2, yc, 0);
      var hi = new T.SphereGeometry(r - tw, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2); hi.rotateZ(-e * Math.PI / 2); hi.scale(0.43, 1, 1);
      k.add(hi, inM, e * len / 2, yc, 0, { cast: false });                                                  /* the heads seen from inside */
    });
    edges(r - tw, r, cutM, x0, x1, a0, aL);
    k.anchor('label', ti > 0 ? [x0 * 0.4, yc + Math.sin(a0) * (r - tw / 2), Math.cos(a0) * (r - tw / 2)] : [-len * 0.38, yc + r, 0]);   /* on the cut plate under the window */
    if (ti > 0) {
      sub('insulation');                                                                                    /* cladding and insulation cut back further than the shell */
      var cx0 = x0 - 0.6, cx1 = x1 + 0.6;
      band(r + ti, ends[0], cx0, cladM); band(r + ti, cx1, ends[3], cladM);
      band(r + ti, cx0, cx1, cladM, true, null, a0 - ia, aL + 2 * ia);
      edges(r + 0.004, r + ti, insM, cx0, cx1, a0 - ia, aL + 2 * ia);
      var fa = a0 + aL + ia;
      k.anchor('label', [x1 + 0.3, yc + Math.sin(fa) * (r + ti * 0.5), Math.cos(fa) * (r + ti * 0.5)]);
    }
    sub('saddles');
    [-len * 0.3, len * 0.3].forEach(function (xs) {
      var Rc = r + ti + 0.06, hw = Rc * 0.8, s0 = Math.sqrt(Rc * Rc - hw * hw), yE = yc - s0, sh = new T.Shape();
      sh.moveTo(-hw * 1.08, 0); sh.lineTo(hw * 1.08, 0); sh.lineTo(hw * 1.08, yE); sh.lineTo(hw, yE);
      sh.absarc(0, yc, Rc, Math.atan2(-s0, hw), Math.atan2(-s0, -hw), true); sh.lineTo(-hw * 1.08, yE); sh.lineTo(-hw * 1.08, 0);
      var sg = new T.ExtrudeGeometry(sh, { depth: 0.45, bevelEnabled: false, curveSegments: 24 }); sg.translate(0, 0, -0.225); sg.rotateY(Math.PI / 2);
      k.add(sg, k.mat('saddle'), xs, 0, 0);
      k.box(0.9, 0.08, hw * 2.4, k.mat('saddle'), xs, 0.04, 0);
      var cg = new T.CylinderGeometry(Rc - 0.03, Rc - 0.03, 0.47, 32, 1, true, Math.PI * 0.22, Math.PI * 0.56); cg.rotateZ(-Math.PI / 2);
      k.add(cg, k.mat({ color: '#8a6a3e', rough: 0.85, metal: 0 }, { double: true }), xs, yc, 0);   /* the hardwood chock */
      [-1, 1].forEach(function (e) { k.box(0.04, yE * 0.9, 0.3, k.mat('saddle'), xs + e * 0.25, yE * 0.45, 0); });   /* the web stiffeners */
    });
    k.anchor('label', [len * 0.3, (yc - r) * 0.5, r * 0.75]);
    sub('liquid');
    var lm = k.mat({ color: p.liquid_color || '#9ec9e3', rough: 0.2, metal: 0 }, { opacity: 0.72 }), ri = r - tw - 0.01;   /* see-through, so the column shows in it */
    var lc = k.clip([0, -1, 0], 0), lmC = k.mat({ color: p.liquid_color || '#9ec9e3', rough: 0.2, metal: 0 }, { clip: [lc], opacity: 0.72 });
    var lgeo = new T.CylinderGeometry(ri, ri, len - 0.02, seg, 1, false); lgeo.rotateZ(-Math.PI / 2);
    k.add(lgeo, lmC, 0, yc, 0, { cast: false });
    var surf = k.box(len - 0.05, 0.01, 1, lm, 0, yc, 0, { cast: false, keep: true });
    k.anchor('label', [x0 * 0.3, yc - r * 0.25, r * 0.55]);
    sub('pump');
    var px = x0 + cl * 0.62;                                                                                  /* the column hangs from the dome to the sump */
    k.cyl('y', 0.16, 2 * r - 0.6, k.mat('pipe'), px, yc + 0.25, 0, { seg: 16 });
    k.cyl('y', 0.3, 0.55, k.mat('steel_dark'), px, yc - r + 0.5, 0, { seg: 18 });
    k.cyl('y', 0.36, 0.14, k.mat('steel_dark'), px, yc - r + 0.17, 0, { seg: 18, r2: 0.3 });
    [-0.6, 0.6].forEach(function (dz) { k.seg([px, yc - r + 0.1, dz], [px, yc - r + 0.6, 0], 0.03, k.mat('steel_dark'), { seg: 6 }); });
    k.anchor('label', [px, yc + r * 0.55, 0.17]);                                                             /* on the column above the liquid */
    sub('dome');
    var dx = px, dy = yc + r + ti;
    k.cyl('y', 0.6, 0.8, ti > 0 ? cladM : shM, dx, dy + 0.2, 0, { seg: 28 });
    k.cyl('y', 0.7, 0.08, k.mat('flange'), dx, dy + 0.62, 0, { seg: 28 });
    [[-0.35, 0.18, 0.12], [0.3, -0.2, 0.1], [0.1, 0.35, 0.08]].forEach(function (q) { k.cyl('y', q[2], 0.4, k.mat('pipe'), dx + q[0], dy + 0.86, q[1], { seg: 12 }); k.cyl('y', q[2] * 1.7, 0.04, k.mat('flange'), dx + q[0], dy + 1.06, q[1], { seg: 16 }); });
    k.anchor('label', [dx, dy + 1.1, 0]);
    k.cur = self;
    k.state(self.id + '.level', num(p.level, 0.55), function (v) {
      var y = yc - ri + 2 * ri * clamp(v, 0, 1); lc.set(y);
      var w0 = 2 * Math.sqrt(Math.max(0, ri * ri - (y - yc) * (y - yc)));
      surf.position.y = y; surf.scale.z = Math.max(0.001, w0); surf.visible = v > 0.01 && v < 0.99;
    });
  });

  /* a marine loading arm on a jetty, true size: the riser on its base, the base swivel and trunnion, the inboard arm
     with its tail beam and main counterweight, the pantograph sheaves and rod to the apex, the outboard arm hanging to the
     triple swivel, the emergency release coupling (ERC, yellow) and the quick connect coupler (QCDC) at the end. The arm
     works in its x-y plane: reach [dx, dy] puts the coupler's face dx out along +x and dy above the base; h 6.5 (riser),
     l1 8, l2 8.5 (arm lengths). at = the jetty deck under the riser. Sub-parts: riser, inboard, outboard, counterweight,
     coupler */
  define('loading_arm', function (k, p) {
    var self = k.cur, h = num(p.h, 6.5), L1 = num(p.l1, 8), L2 = num(p.l2, 8.5), rch = v3(p.reach ? [p.reach[0], p.reach[1], 0] : null, [11, 3, 0]);
    var arm = M(k, p, 'cabinet'), dk = k.mat('steel_dark'), fl = k.mat('flange'), yel = k.mat({ color: '#e0b02a', rough: 0.5, metal: 0.15 }), r = 0.2;
    var blk = k.mat('steel_black');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    var P0 = new T.Vector3(0, h + 0.5, 0), Tc = new T.Vector3(rch[0] - 1.97, rch[1] + 1.0, 0);      /* the arm's foot (trunnion) and the swivel's top */
    var dv = Tc.clone().sub(P0), d = Math.min(dv.length(), L1 + L2 - 0.01);
    var base = Math.atan2(dv.y, dv.x), ca = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1), a1 = base + Math.acos(ca);
    var A = P0.clone().add(new T.Vector3(Math.cos(a1) * L1, Math.sin(a1) * L1, 0));                  /* the apex, elbow up */
    var T1 = A.clone().add(Tc.clone().sub(A).normalize().multiplyScalar(L2));
    function V(v) { return [v.x, v.y, v.z]; }
    sub('riser');
    k.box(1.6, 0.3, 1.6, k.mat('foundation'), 0, 0.15, 0);
    k.cyl('y', r * 1.15, h, arm, 0, h / 2 + 0.3, 0, { seg: 20 });
    k.cyl('y', r * 1.9, 0.08, fl, 0, 0.42, 0, { seg: 24 });
    k.cyl('x', r * 1.15, 1.6, arm, -0.8, 1.0, 0, { seg: 20 });                                         /* the product line in from the jetty */
    k.ball(r * 1.18, arm, 0, 1.0, 0, { seg: 16 });
    k.cyl('y', r * 2.2, 0.35, dk, 0, h + 0.15, 0, { seg: 28 });                                      /* the base swivel */
    [-1, 1].forEach(function (e) { k.box(0.12, 0.7, 0.12, dk, 0, h + 0.15, e * 0.42); });              /* the trunnion cheeks */
    k.anchor('label', [0, h * 0.55, 0]);
    sub('inboard');
    k.ball(r * 1.3, dk, P0.x, P0.y, 0, { seg: 16 });
    k.seg(V(P0), V(A), r, arm, { seg: 18 });
    k.ball(r * 1.35, dk, A.x, A.y, A.z, { seg: 16 });                                                   /* the apex swivel */
    k.cyl('z', r * 1.6, 0.1, fl, A.x, A.y, 0.18, { seg: 22 });
    k.anchor('label', V(lerp3(V(P0), V(A), 0.5)).map(function (q, i) { return i === 1 ? q + r * 1.6 : q; }));
    sub('counterweight');
    var u1 = A.clone().sub(P0).normalize(), back = P0.clone().addScaledVector(u1, -3.2), ang = Math.atan2(u1.y, u1.x);
    var tail = k.box(3.4, 0.32, 0.32, dk, (P0.x + back.x) / 2, (P0.y + back.y) / 2, 0); tail.rotation.z = ang;   /* the tail beam, one piece with the inboard arm */
    var cw = k.box(1.3, 1.1, 1.0, yel, back.x, back.y, 0); cw.rotation.z = ang;
    k.box(1.32, 0.12, 1.02, k.mat('steel_black'), back.x, back.y, 0).rotation.z = ang;                 /* its black band */
    var perp = new T.Vector3(-u1.y, u1.x, 0).multiplyScalar(-0.55);
    k.cyl('z', 0.55, 0.14, dk, P0.x, P0.y, -0.4, { seg: 22 });                                          /* the pantograph sheave on the trunnion */
    var zr0 = new T.Vector3(0, 0, -0.4);
    k.seg(V(P0.clone().add(perp).add(zr0)), V(A.clone().add(perp).add(zr0)), 0.07, dk, { seg: 8 });    /* the pantograph rod to the apex sheave */
    k.cyl('z', 0.5, 0.14, dk, A.x, A.y, -0.4, { seg: 22 });
    k.anchor('label', [back.x, back.y + 0.6, 0]);
    sub('outboard');
    k.seg(V(A), V(T1), r, arm, { seg: 18 });
    k.anchor('label', lerp3(V(A), V(T1), 0.5));
    sub('coupler');                                                                                      /* triple swivel, ERC, QCDC */
    var tx = T1.x, ty = T1.y;
    var cy = ty - 1.0;
    k.ball(r * 1.4, dk, tx, ty, 0, { seg: 14 });
    k.cyl('y', r, 0.9, arm, tx, ty - 0.5, 0, { seg: 16 });
    k.ball(r * 1.4, dk, tx, cy, 0, { seg: 14 });
    k.cyl('x', r, 0.4, arm, tx + 0.25, cy, 0, { seg: 16 });
    k.cyl('x', r * 1.8, 0.1, fl, tx + 0.48, cy, 0, { seg: 22 });
    k.cyl('x', r * 2.1, 0.32, yel, tx + 0.7, cy, 0, { seg: 24 });                                         /* ERC: two ball valves, the collar between */
    k.cyl('x', r * 2.25, 0.16, k.mat('steel_black'), tx + 0.94, cy, 0, { seg: 24 });
    k.cyl('x', r * 2.1, 0.32, yel, tx + 1.18, cy, 0, { seg: 24 });
    [-1, 1].forEach(function (e) { k.box(0.5, 0.1, 0.12, k.mat('steel_black'), tx + 0.94, cy + e * r * 2.2, 0); });   /* the collar's release cylinders */
    k.cyl('x', r * 1.8, 0.1, fl, tx + 1.4, cy, 0, { seg: 22 });
    k.cyl('x', r * 1.2, 0.45, k.mat('steel_mid'), tx + 1.68, cy, 0, { seg: 18 });                         /* QCDC body and its jaws */
    var jaws = []; for (var j = 0; j < 6; j++) { var ja = j / 6 * Math.PI * 2; jaws.push({ at: [tx + 1.85, cy + Math.sin(ja) * r * 1.75, Math.cos(ja) * r * 1.75], rx: ja }); }
    k.many(new T.BoxGeometry(0.34, 0.12, 0.18), blk, jaws);
    k.cyl('x', r * 1.7, 0.06, fl, tx + 1.94, cy, 0, { seg: 22 });
    k.anchor('label', [tx + 0.94, cy + r * 2.3, 0]);
    k.cur = self;
  });

  /* a sea surface, true size: a wide sheet with low swell, the colour of open water; slick [x, z, r] lays an oil or
     chemical slick on it (dark centre, a thin sheen round it). size [w, d] (60, 40), swell 0.25 (m), color. at = the
     mean water level's centre. Sub-parts: slick */
  define('sea_surface', function (k, p) {
    var self = k.cur, s = p.size || [60, 40], sw = num(p.swell, 0.25), nx = k.S.lite ? 48 : 80, nz = Math.round(nx * s[1] / s[0]), i, x, z;
    var g = new T.PlaneGeometry(s[0], s[1], nx, nz); g.rotateX(-Math.PI / 2);
    var pos = g.getAttribute('position');
    for (i = 0; i < pos.count; i++) {
      x = pos.getX(i); z = pos.getZ(i);
      pos.setY(i, sw * (0.55 * Math.sin(x * 0.42 + z * 0.17) + 0.3 * Math.sin(x * 0.9 - z * 0.62 + 1.3) + 0.15 * Math.sin(x * 2.1 + z * 1.7)));
    }
    g.computeVertexNormals();
    k.add(g, k.mat({ color: p.color || '#2c5d78', rough: 0.28, metal: 0.15 }), 0, 0, 0, { cast: false });
    k.anchor('label', [s[0] * 0.3, sw, s[1] * 0.3]);
    if (p.slick) {
      var sl = p.slick, rnd = seeded(hashId(self.id)), sh = new T.Shape(), n = 28, a, rr, ring = [];
      for (i = 0; i < n; i++) { a = i / n * Math.PI * 2; rr = sl[2] * (0.75 + rnd() * 0.45); ring.push([Math.cos(a) * rr * 1.3, Math.sin(a) * rr]); }
      sh.moveTo(ring[0][0], ring[0][1]); for (i = 1; i < n; i++) { sh.lineTo(ring[i][0], ring[i][1]); }
      k.cur = self; k.sub(subId(k, p, 'slick'), { pick: true });
      [[1.18, '#6d6a86', 0.35, 0.03], [1.0, '#1b1611', 0.88, 0.05]].forEach(function (q) {
        var sg = new T.ShapeGeometry(sh, 6); sg.scale(q[0], q[0], 1); sg.rotateX(-Math.PI / 2);
        k.add(sg, k.mat({ color: q[1], rough: 0.12, metal: 0.3 }, { opacity: q[2] }), sl[0], sw + q[3], sl[1], { cast: false });
      });
      k.anchor('label', [sl[0], sw + 0.1, sl[1]]);
      k.cur = self;
    }
  });

  /* a jetty head for gas carriers, true size: the concrete deck on steel piles down to the sea bed, the fender panels on
     rubber cone fenders along the face (+z), quick-release mooring hooks and bollards, the pipe rack with the cargo
     lines (ISO 14726 ochre bands) along the back, the hand rail. size [w, d] (30, 12), piles 8 (m below the deck).
     at = the deck's top at its centre. Sub-parts: deck, fenders, hooks, pipes */
  define('jetty', function (k, p) {
    var self = k.cur, s = p.size || [30, 12], W = s[0], D = s[1], pl = num(p.piles, 8), t = 0.9, i, x;
    var conc = k.mat({ color: '#b9b6ad', rough: 0.9, metal: 0 }), dk = k.mat('steel_dark'), blk = k.mat('rubber'), pm = k.mat('pipe');
    var yb = k.mat({ color: '#e0b02a', rough: 0.55, metal: 0.1 });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('deck');
    k.box(W, t, D, conc, 0, -t / 2, 0);
    k.box(W, 0.12, 0.5, yb, 0, 0.06, D / 2 - 0.25);                                                       /* the yellow edge line */
    var piles = [];
    for (x = -W / 2 + 1.5; x <= W / 2 - 1.4; x += 4) { [-D / 2 + 1.2, 0, D / 2 - 1.2].forEach(function (zz) { piles.push([x, -t - pl / 2, zz]); }); }
    k.many(new T.CylinderGeometry(0.45, 0.45, pl, 14), k.mat({ color: '#5a4a3a', rough: 0.8, metal: 0.3 }), piles);
    var posts = []; for (x = -W / 2 + 0.5; x <= W / 2; x += 2) { posts.push([x, 0.55, -D / 2 + 0.2]); }
    k.many(new T.CylinderGeometry(0.03, 0.03, 1.1, 8), dk, posts);
    k.cyl('x', 0.035, W, yb, 0, 1.1, -D / 2 + 0.2, { seg: 8 }); k.cyl('x', 0.025, W, yb, 0, 0.6, -D / 2 + 0.2, { seg: 8 });
    k.anchor('label', [-W * 0.3, 0, D * 0.1]);
    sub('fenders');
    var nf = Math.max(2, Math.round(W / 10)), fx = [];
    for (i = 0; i < nf; i++) { fx.push(-W / 2 + W * (i + 0.5) / nf); }
    fx.forEach(function (xf) {
      k.cyl('z', 0.9, 0.2, dk, xf, -1.6, D / 2 + 0.1, { seg: 18 });
      k.cyl('z', 0.85, 1.3, blk, xf, -1.6, D / 2 + 0.85, { seg: 18, r2: 0.55 });                         /* the rubber cone */
      rbox(k, 3.0, 3.4, 0.35, 0.1, yb, xf, -1.6, D / 2 + 1.65);                                          /* the frontal panel */
      k.box(2.9, 3.3, 0.06, k.mat({ color: '#2a2a2a', rough: 0.9, metal: 0 }), xf, -1.6, D / 2 + 1.85);  /* the UHMW face pads */
      [-1, 1].forEach(function (e) { k.seg([xf + e * 1.2, -0.1, D / 2 + 1.65], [xf + e * 1.2, 0.1, D / 2 - 0.3], 0.03, dk, { seg: 6 }); });
    });
    k.anchor('label', [fx[0], -0.2, D / 2 + 1.85]);
    sub('hooks');
    fx.slice(0, nf - 1).forEach(function (xf, j) {
      var xh = (xf + fx[j + 1]) / 2;
      k.box(1.0, 0.25, 0.8, dk, xh, 0.125, D / 2 - 0.9);
      [-0.25, 0.25].forEach(function (dx) { var hk = k.ring('x', 0.18, 0.06, k.mat('steel_mid'), xh + dx, 0.45, D / 2 - 0.75, { seg: 14 }); hk.scale.z = 1.3; });
      k.cyl('y', 0.25, 0.5, dk, xh, 0.25, D / 2 - 2.2, { seg: 16 }); k.cyl('y', 0.38, 0.1, dk, xh, 0.55, D / 2 - 2.2, { seg: 16 });   /* bollard */
    });
    k.anchor('label', [(fx[0] + fx[1]) / 2, 0.6, D / 2 - 0.75]);
    sub('pipes');
    var zp = -D / 2 + 1.6;
    for (x = -W / 2 + 1; x <= W / 2 - 0.9; x += 5) { k.box(0.15, 1.0, 0.15, dk, x, 0.5, zp); k.box(0.15, 0.1, 1.9, dk, x, 1.0, zp); }
    [[-0.6, 0.25], [0, 0.2], [0.6, 0.15]].forEach(function (q) {
      k.cyl('x', q[1], W, pm, 0, 1.05 + q[1], zp + q[0], { seg: 18 });
      for (x = -W / 2 + 3; x < W / 2; x += 9) { k.cyl('x', q[1] + 0.006, 0.4, k.mat({ color: ISO14726.gas, rough: 0.55, metal: 0.1 }), x, 1.05 + q[1], zp + q[0], { seg: 18, open: true }); }
    });
    k.anchor('label', [W * 0.3, 1.4, zp]);
    k.cur = self;
  });

  /* a fire monitor, true size: kind "post" (default: a red pedestal on the deck) or "tower" (a lattice tower with its
     platform and ladder, on a jetty, h 10); the monitor's swivel, elbows and barrel with the tiller and the two
     handwheels. aim [yaw, pitch] in degrees (0, 20; yaw from +x towards -z). State "<id>.on" throws the water jet.
     at = the base's centre. Sub-parts: base, monitor, jet */
  define('fire_monitor', function (k, p) {
    var self = k.cur, tower = p.kind === 'tower', H = tower ? num(p.h, 10) : num(p.h, 1.4), red = M(k, p, 'red'), dk = k.mat('steel_dark');
    var aim = p.aim || [0, 20], yaw = num(aim[0], 0) * DEG, pit = num(aim[1], 20) * DEG, lite = k.S.lite, i;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('base');
    if (tower) {
      var w = 1.6, legs = [[-1, -1], [1, -1], [1, 1], [-1, 1]], br = [];
      legs.forEach(function (q) { k.box(0.6, 0.3, 0.6, k.mat('foundation'), q[0] * w / 2, 0.15, q[1] * w / 2); k.cyl('y', 0.08, H, dk, q[0] * w / 2, H / 2, q[1] * w / 2, { seg: 8 }); });
      for (i = 0; i < 4; i++) {
        var a0 = legs[i], a1 = legs[(i + 1) % 4], yb;
        for (yb = 0.4; yb < H - 1; yb += 2) { k.seg([a0[0] * w / 2, yb, a0[1] * w / 2], [a1[0] * w / 2, yb + 2, a1[1] * w / 2], 0.035, dk, { seg: 5 }); br.push(yb); }
      }
      k.box(w + 1.2, 0.08, w + 1.2, dk, 0, H, 0);                                                         /* the platform with its rail */
      [-1, 1].forEach(function (e) { k.box(w + 1.2, 0.05, 0.05, k.mat('yellow'), 0, H + 1.0, e * (w / 2 + 0.6)); k.box(0.05, 0.05, w + 1.2, k.mat('yellow'), e * (w / 2 + 0.6), H + 1.0, 0); });
      var rp = []; [-1, 1].forEach(function (ex) { [-1, 1].forEach(function (ez) { rp.push([ex * (w / 2 + 0.6), H + 0.5, ez * (w / 2 + 0.6)]); }); });
      k.many(new T.CylinderGeometry(0.03, 0.03, 1.0, 6), k.mat('yellow'), rp);
      var rungs = []; for (var yr = 0.4; yr < H; yr += 0.3) { rungs.push([0, yr, w / 2 + 0.35]); }       /* the ladder */
      k.many(new T.CylinderGeometry(0.015, 0.015, 0.45, 5).rotateZ(Math.PI / 2), dk, rungs);
      [-0.22, 0.22].forEach(function (dx) { k.cyl('y', 0.025, H, dk, dx, H / 2, w / 2 + 0.35, { seg: 6 }); });
      k.cyl('y', 0.15, H + 0.6, red, 0.4, (H + 0.6) / 2, -0.4, { seg: 14 });                              /* the riser */
    } else {
      k.box(0.6, 0.04, 0.6, dk, 0, 0.02, 0);
      k.cyl('y', 0.13, H, red, 0, H / 2 + 0.04, 0, { seg: 18 });
      k.cyl('y', 0.22, 0.04, k.mat('flange'), 0, 0.08, 0, { seg: 20 });
      k.cyl('y', 0.08, 0.3, dk, 0.22, 0.7, 0, { seg: 12 }); k.ring('x', 0.14, 0.018, red, 0.3, 0.8, 0, { seg: 16 });   /* the isolating valve */
    }
    k.anchor('label', tower ? [0.8, H * 0.55, 0.8] : [0, H * 0.5, 0]);
    sub('monitor');
    var top = tower ? H + 0.6 : H + 0.04, mx = tower ? 0.4 : 0, mz = tower ? -0.4 : 0;
    k.push([mx, top, mz], yaw / DEG);
    k.cyl('y', 0.2, 0.12, k.mat('flange'), 0, 0.06, 0, { seg: 20 });
    k.cyl('y', 0.13, 0.35, red, 0, 0.28, 0, { seg: 16 });
    k.ring('y', 0.24, 0.02, k.mat('steel_mid'), 0, 0.2, 0, { seg: 18 });                                 /* the swivel's handwheel */
    k.ball(0.15, red, 0, 0.5, 0, { seg: 14 });
    var bg = k.push([0, 0.5, 0]); bg.rotation.z = pit;
    k.cyl('x', 0.11, 0.9, red, 0.45, 0, 0, { seg: 16 });
    k.cyl('x', 0.11, 0.45, k.mat('steel_mid'), 1.12, 0, 0, { seg: 16, r2: 0.06 });                     /* the nozzle */
    k.box(0.5, 0.04, 0.04, dk, 0.1, -0.25, 0); k.seg([0.3, 0, 0], [0.1, -0.25, 0], 0.02, dk, { seg: 5 });   /* the tiller */
    k.ring('z', 0.17, 0.02, k.mat('steel_mid'), 0.15, 0, 0.16, { seg: 18 });
    k.pop(); k.pop();
    k.anchor('label', [mx, top + 0.7, mz]);
    sub('jet');
    var N = lite ? 90 : 180, sp = sprites(k, N, { soft: '2.0', order: 11 }), v0 = num(p.throw, 10), g = 9.81, ph = [], rnd = seeded(hashId(self.id) + 9), SH = 0.7;
    var nz = new T.Vector3(1.35 * Math.cos(pit), 0.5 + 1.35 * Math.sin(pit), 0), dirH = new T.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    var o0 = new T.Vector3(mx, top, mz).addScaledVector(dirH, nz.x); o0.y += nz.y;
    for (i = 0; i < N; i++) { ph.push([rnd(), rnd() * 6.283, rnd()]); }
    var tf = (v0 * Math.sin(pit) + Math.sqrt(Math.pow(v0 * Math.sin(pit), 2) + 2 * g * o0.y)) / g, tmp = new T.Vector3();
    function jet(t) {
      for (i = 0; i < N; i++) {
        var f = ph[i], s = (f[0] + t * 0.45) % 1, tt = s * tf * SH, spread = 0.04 + s * 0.55;
        tmp.copy(o0).addScaledVector(dirH, v0 * Math.cos(pit) * tt); tmp.y += v0 * Math.sin(pit) * tt - g * tt * tt / 2;
        tmp.y += Math.sin(f[1]) * spread * f[2]; tmp.addScaledVector(new T.Vector3(-dirH.z, 0, dirH.x), Math.cos(f[1]) * spread * f[2]);
        sp.c.setXYZ(i, tmp.x, tmp.y, tmp.z); sp.k.setXYZ(i, 0.7, 0.85, 0.97); sp.a.setX(i, 0.75 * (1 - s * 0.6)); sp.s.setX(i, 0.18 + s * 0.9);
      }
      sp.done();
    }
    jet(0);
    function arcAt(u) { var tt = u * tf * SH, q = new T.Vector3().copy(o0).addScaledVector(dirH, v0 * Math.cos(pit) * tt); q.y += v0 * Math.sin(pit) * tt - g * tt * tt / 2; return q; }
    var apts = []; for (i = 0; i <= 16; i++) { apts.push(arcAt(i / 16)); }
    var line = k.add(new T.TubeGeometry(new T.CatmullRomCurve3(apts), 40, 0.06, 8, false), k.basic('#cfe7f8', 0.6), 0, 0, 0, { cast: false, keep: true, order: 10 });   /* the solid jet */
    var mid = arcAt(0.45);
    k.anchor('label', [mid.x, mid.y, mid.z]);
    k.cur = self;
    k.state(self.id + '.on', num(p.on, 0), function (v) { sp.mesh.visible = line.visible = v > 0.5; });
    k.anim(self.id, function (t, on) { if (!on) { return false; } jet(reduce ? 0 : t); return !reduce; });
  });

  /* a deck fire hydrant station, true size: the fire main (ISO 14726 red) on its supports, the hydrant valve on its
     riser with the handwheel and the instantaneous outlet, the hose box beside it with its door open on the flaked
     hose and the dual-purpose nozzle. at = the deck under the hydrant. State "<id>.open" (the box door, default 1).
     Sub-parts: main, hydrant, box, hose, nozzle */
  define('hydrant_station', function (k, p) {
    var self = k.cur, red = k.mat({ color: ISO14726.fire, rough: 0.5, metal: 0.15 }), dk = k.mat('steel_dark'), br = k.mat({ color: '#c9a24a', rough: 0.35, metal: 0.8 });
    var hoseM = k.mat({ color: '#e8e2cf', rough: 0.85, metal: 0 }), wht = k.mat({ color: '#f2f2f2', rough: 0.5, metal: 0 }), i;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('main');
    var my = 0.35, mz = -0.35;
    k.cyl('x', 0.065, 3.2, red, 0.4, my, mz, { seg: 18 });
    [-0.9, 1.6].forEach(function (x) { k.box(0.1, my - 0.065, 0.1, dk, x, (my - 0.065) / 2, mz); k.box(0.18, 0.03, 0.16, dk, x, my - 0.08, mz); });
    k.anchor('label', [1.85, my + 0.07, mz]);
    sub('hydrant');
    k.cyl('y', 0.05, 0.42, red, 0, my + 0.2, mz, { seg: 14 });
    k.ball(0.07, red, 0, my, mz, { seg: 12 });
    var hy = 0.88;
    k.cyl('z', 0.05, 0.3, red, 0, hy, mz + 0.1, { seg: 14 });
    k.ball(0.1, red, 0, hy, mz, { seg: 16 }).scale.set(1, 1.1, 1.2);                                         /* the globe valve body */
    k.cyl('y', 0.02, 0.18, dk, 0, hy + 0.17, mz, { seg: 8 });
    k.ring('y', 0.13, 0.016, red, 0, hy + 0.26, mz, { seg: 20 });                                         /* the handwheel and its spokes */
    k.box(0.26, 0.016, 0.016, red, 0, hy + 0.26, mz); k.box(0.016, 0.016, 0.26, red, 0, hy + 0.26, mz);
    var cp = k.push([0, hy, mz + 0.25]); cp.rotation.x = 0.7;
    k.cyl('y', 0.05, 0.12, br, 0, 0.06, 0, { seg: 14 });                                                  /* the instantaneous coupling, angled down */
    k.ring('y', 0.058, 0.012, br, 0, 0.11, 0, { seg: 14 });
    k.pop();
    k.anchor('label', [0, hy + 0.28, mz]);
    sub('box');
    var bx = 1.0, bw = 0.7, bh = 0.85, bd = 0.32, by0 = 0.35, bz = -0.98;                                 /* the box stands on its legs behind the main */
    [-1, 1].forEach(function (e) { k.box(0.05, by0, 0.05, dk, bx + e * (bw / 2 - 0.05), by0 / 2, bz); });
    k.box(bw, 0.02, bd, red, bx, by0, bz); k.box(bw, 0.02, bd, red, bx, by0 + bh, bz); k.box(bw, bh, 0.02, red, bx, by0 + bh / 2, bz - bd / 2);
    k.box(0.02, bh, bd, red, bx - bw / 2, by0 + bh / 2, bz); k.box(0.02, bh, bd, red, bx + bw / 2, by0 + bh / 2, bz);
    var door = k.push([bx - bw / 2, by0, bz + bd / 2]);
    k.box(bw, bh, 0.02, red, bw / 2, bh / 2, 0, { keep: true });
    k.push([bw / 2, bh * 0.62, 0.012]);
    text(k, 'FIRE', 0, 0.06, 0, 0.09, wht); text(k, 'HOSE', 0, -0.07, 0, 0.09, wht);
    k.pop();
    k.box(0.03, 0.12, 0.04, dk, bw - 0.06, bh / 2, 0.03, { keep: true });
    k.pop();
    k.anchor('label', [bx + bw / 2, by0 + bh * 0.35, bz]);
    sub('hose');
    for (i = 0; i < 5; i++) { k.box(bw - 0.12, 0.05, bd - 0.1, hoseM, bx, by0 + 0.05 + i * 0.065, bz); }   /* the flaked hose */
    [-1, 1].forEach(function (e) { for (i = 0; i < 5; i++) { k.cyl('z', 0.03, bd - 0.1, hoseM, bx + e * (bw / 2 - 0.06), by0 + 0.08 + i * 0.065 + (e > 0 ? 0.032 : 0), bz, { seg: 8, tl: Math.PI, t0: e > 0 ? 0 : Math.PI }); } });
    k.anchor('label', [bx - 0.1, by0 + 0.35, bz + bd / 2]);
    sub('nozzle');
    var ny = by0 + bh - 0.22;
    k.cyl('y', 0.04, 0.09, br, bx, ny + 0.14, bz, { seg: 12 });                                            /* on its hook */
    k.cyl('y', 0.05, 0.3, k.mat('steel_black'), bx, ny - 0.03, bz, { seg: 12, r2: 0.028 });
    k.ring('y', 0.055, 0.013, red, bx, ny + 0.07, bz, { seg: 12 });
    k.box(0.03, 0.04, 0.1, dk, bx, ny + 0.16, bz - 0.08);
    k.anchor('label', [bx, ny, bz + 0.05]);
    k.cur = self;
    k.state(self.id + '.open', num(p.open, 1), function (v) { door.rotation.y = -v * 1.9; });
  });

  /* an emergency shower with an eyewash, true size: the foot platform, the stanchion and its supply from the deck,
     the shower rose on its arm with the pull rod and triangle, the eyewash bowl with two sprays and the push flag, the
     green sign on top. State "<id>.on" runs the water. at = the platform's centre. Sub-parts: shower, handle (the pull rod), eyewash, sign */
  define('eyewash_shower', function (k, p) {
    var self = k.cur, yel = M(k, p, 'yellow'), grn = k.mat({ color: '#1f8a4c', rough: 0.5, metal: 0 }), ste = k.mat('stainless'), wht = k.mat({ color: '#f4f6f7', rough: 0.5, metal: 0 });
    var lite = k.S.lite, i;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('shower');
    k.box(0.7, 0.05, 0.7, k.mat({ color: '#3a4652', rough: 0.85, metal: 0.3 }), 0, 0.025, 0);
    k.cyl('y', 0.2, 0.012, k.mat('flange'), 0, 0.056, -0.25, { seg: 18 });
    k.cyl('y', 0.045, 2.3, yel, 0, 1.2, -0.25, { seg: 14 });
    k.ball(0.04, yel, 0, 2.35, -0.25, { seg: 10 });
    k.cyl('z', 0.03, 0.5, yel, 0, 2.35, 0.0, { seg: 12 });
    k.cyl('y', 0.03, 0.1, yel, 0, 2.3, 0.25, { seg: 12 });
    k.cyl('y', 0.13, 0.06, k.mat('steel_mid'), 0, 2.22, 0.25, { seg: 22, r2: 0.04 });                     /* the rose */
    k.box(0.09, 0.08, 0.08, k.mat('steel_dark'), 0, 2.35, 0.05);                                           /* the stay-open valve */
    sub('handle');                                                                                         /* the pull rod and its triangle, under the arm clear of the post */
    k.cyl('y', 0.014, 0.58, ste, 0, 2.02, 0.05, { seg: 8 });
    k.add(new T.TorusGeometry(0.12, 0.02, 6, 3), k.mat('stainless'), 0, 1.61, 0.05, { rz: Math.PI / 2, ry: Math.PI / 2 });
    k.anchor('label', [0, 1.55, 0.05]);
    sub('shower');
    k.anchor('label', [0, 2.25, 0.3]);
    sub('eyewash');
    var ey = 1.0;
    k.cyl('z', 0.025, 0.22, yel, 0, ey - 0.1, -0.14, { seg: 10 });
    k.cyl('y', 0.02, 0.1, yel, 0, ey - 0.06, -0.03, { seg: 10 });
    var bowl = k.add(new T.SphereGeometry(0.16, 22, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), k.mat('yellow', { double: true }), 0, ey + 0.04, 0.04);
    bowl.scale.y = 0.45;
    [-0.05, 0.05].forEach(function (dx) { k.cyl('y', 0.018, 0.06, k.mat('steel_mid'), dx, ey + 0.03, 0.05, { seg: 10 }); k.cyl('y', 0.022, 0.012, k.mat('green'), dx, ey + 0.065, 0.05, { seg: 10 }); });
    k.box(0.16, 0.12, 0.012, yel, 0, ey - 0.03, 0.22, { rx: 0.3 });                                       /* the push flag */
    k.anchor('label', [0.12, ey + 0.05, 0.12]);
    sub('sign');
    k.box(0.4, 0.4, 0.015, grn, 0, 2.62, -0.25);
    k.cyl('y', 0.012, 0.24, ste, 0, 2.47, -0.25, { seg: 6 });
    k.ball(0.045, wht, 0.07, 2.66, -0.236, { seg: 10 }).scale.z = 0.2;                                      /* a head with the water on it */
    k.box(0.12, 0.16, 0.004, wht, 0.07, 2.53, -0.24);
    for (i = 0; i < 4; i++) { k.box(0.012, 0.05, 0.004, wht, -0.1 + i * 0.03, 2.73 - (i % 2) * 0.04, -0.24, { rz: 0.3 }); }
    k.anchor('label', [0, 2.84, -0.25]);
    k.cur = self;
    var N = lite ? 60 : 120, sp = sprites(k, N, { soft: '2.4', order: 11 }), ph = [], rnd = seeded(hashId(self.id));
    for (i = 0; i < N; i++) { ph.push([rnd(), rnd() * 6.283, Math.sqrt(rnd())]); }
    function run(t) {
      for (i = 0; i < N; i++) {
        var f = ph[i], s = (f[0] + t * 0.9) % 1, eye = i % 4 === 0, x, y, z;
        if (eye) { x = (i % 8 === 0 ? -0.05 : 0.05); y = ey + 0.07 + Math.sin(s * Math.PI) * 0.14; z = 0.05 + s * 0.08; }
        else { var rr = 0.12 * f[2] + s * 0.2 * f[2]; x = Math.cos(f[1]) * rr; z = 0.25 + Math.sin(f[1]) * rr; y = 2.2 - s * 2.1; }
        sp.c.setXYZ(i, x, y, z); sp.k.setXYZ(i, 0.78, 0.9, 0.98); sp.a.setX(i, 0.6); sp.s.setX(i, eye ? 0.04 : 0.06);
      }
      sp.done();
    }
    run(0);
    k.state(self.id + '.on', num(p.on, 0), function (v) { sp.mesh.visible = v > 0.5; });
    k.anim(self.id, function (t, on) { if (!on) { return false; } run(reduce ? 0 : t); return !reduce; });
  });

  /* a rescue tripod over an enclosed-space manhole, true size: the raised manhole with its cover open, the three
     telescopic legs on their feet with the chain between them, the head with its pulley, the winch on one leg and its
     handle, and the wire down into the hole to the hook. h 2.3 (the head). at = the manhole's centre on the deck.
     Sub-parts: hatch, tripod, winch, line */
  define('rescue_tripod', function (k, p) {
    var self = k.cur, H = num(p.h, 2.3), alu = k.mat({ color: '#c3c9cf', rough: 0.35, metal: 0.75 }), yel = k.mat({ color: '#e0b02a', rough: 0.5, metal: 0.1 });
    var dk = k.mat('steel_dark'), blk = k.mat('steel_black'), i, Rf = 1.05, feet = [];
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('hatch');
    k.box(2.6, 0.04, 2.6, k.mat('deck'), 0, 0.02, 0);
    k.cyl('y', 0.34, 0.5, k.mat('tank'), 0, 0.29, 0, { seg: 28, open: true });                            /* the coaming of a 600 mm manhole */
    k.cyl('y', 0.32, 0.5, k.mat({ color: '#2b3139', rough: 0.9, metal: 0 }, { double: true }), 0, 0.29, 0, { seg: 28, open: true });
    k.cyl('y', 0.43, 0.05, k.mat('flange'), 0, 0.53, 0, { seg: 28, open: false });
    k.cyl('y', 0.3, 0.06, k.mat({ color: '#0c0f12', rough: 1, metal: 0 }), 0, 0.53, 0, { seg: 24 });     /* the dark hole */
    var bolts = []; for (i = 0; i < 16; i++) { bolts.push([Math.cos(i / 16 * 6.283) * 0.39, 0.565, Math.sin(i / 16 * 6.283) * 0.39]); }
    k.many(new T.CylinderGeometry(0.014, 0.014, 0.03, 6), dk, bolts);
    var cv = k.push([0, 0.56, -0.43]); cv.rotation.x = -1.9;                                               /* the cover, swung open on its davit hinge */
    k.cyl('y', 0.43, 0.04, k.mat('steel_dark'), 0, 0.02, 0.43, { seg: 28, keep: true });
    k.box(0.12, 0.08, 0.14, k.mat('steel_dark'), 0, 0.02, 0.0, { keep: true });                          /* the hinge lug */
    k.pop();
    k.anchor('label', [0.36, 0.56, 0.2]);
    sub('tripod');
    for (i = 0; i < 3; i++) { var a = (i / 3) * Math.PI * 2 + Math.PI / 2; feet.push([Math.cos(a) * Rf, 0.04, Math.sin(a) * Rf]); }
    var head = [0, H, 0];
    feet.forEach(function (f, j) {
      var up = lerp3(f, head, 0.55);
      k.seg(f, up, 0.04, alu, { seg: 10 }); k.seg(up, lerp3(f, head, 0.95), 0.032, alu, { seg: 10 });   /* the telescopic leg */
      k.cyl('y', 0.045, 0.05, yel, up[0], up[1], up[2], { seg: 10 });
      k.box(0.2, 0.03, 0.2, blk, f[0], 0.055, f[2]);                                                        /* the foot */
      var nx = feet[(j + 1) % 3]; if (j < 3) { k.seg([f[0], 0.08, f[2]], [nx ? nx[0] : f[0], 0.08, nx ? nx[2] : f[2]], 0.008, dk, { seg: 4 }); }
    });
    rbox(k, 0.3, 0.18, 0.3, 0.05, alu, 0, H, 0);
    k.cyl('z', 0.09, 0.05, yel, 0, H - 0.18, 0, { seg: 16 });                                              /* the head pulley */
    k.anchor('label', [0, H + 0.1, 0]);
    sub('winch');
    var wl = lerp3(feet[0], head, 0.4), wd = new T.Vector3(-feet[0][0], 0, -feet[0][2]).normalize();
    var wc = [wl[0] - wd.x * 0.12, wl[1], wl[2] - wd.z * 0.12];
    rbox(k, 0.2, 0.22, 0.26, 0.04, k.mat('red'), wc[0], wc[1], wc[2]);
    k.cyl('x', 0.08, 0.16, dk, wc[0], wc[1], wc[2] + 0.02, { seg: 16 });
    k.seg([wc[0] + 0.1, wc[1], wc[2]], [wc[0] + 0.18, wc[1] + 0.12, wc[2]], 0.012, blk, { seg: 6 });          /* the crank */
    k.cyl('x', 0.02, 0.1, blk, wc[0] + 0.23, wc[1] + 0.12, wc[2], { seg: 8 });
    k.anchor('label', [wc[0], wc[1] + 0.13, wc[2]]);
    sub('line');
    var wire = k.mat({ color: '#9aa3ab', rough: 0.4, metal: 0.8 });
    k.seg([wc[0], wc[1] + 0.08, wc[2]], [0, H - 0.1, 0], 0.006, wire, { seg: 4 });
    k.seg([0.0, H - 0.27, 0], [0.0, -0.4, 0], 0.006, wire, { seg: 4 });
    k.ring('x', 0.04, 0.01, k.mat('steel_mid'), 0, 0.15, 0, { seg: 10 });                                  /* the hook, at the hole's mouth */
    k.anchor('label', [0, 1.2, 0]);
    k.cur = self;
  });

  /* a leaking flange joint, true size: a line on its supports with a bolted flange pair whose gasket weeps; liquid
     runs down the flange and drips into the drip tray, where a pool grows. kind "liquid" (default; color) or "gas"
     (a cold leak: frost on the flange and a white vapour). h 1.0. at = the deck under the joint. State "<id>.on"
     (default 1). Sub-parts: line, flange, drips, tray */
  define('flange_leak', function (k, p) {
    var self = k.cur, h = num(p.h, 1.0), r = num(p.r, 0.12), dk = k.mat('steel_dark'), fl = k.mat('flange'), gas = p.kind === 'gas', lite = k.S.lite, i;
    var liq = p.color || (gas ? '#eef6fb' : '#3a2c1e'), gm = M(k, p, 'pipe');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('line');
    k.cyl('x', r, 3.4, gm, 0, h, 0, { seg: 20 });
    [-1.2, 1.2].forEach(function (x) { k.box(0.12, h - r, 0.12, dk, x, (h - r) / 2, 0); k.box(0.2, 0.04, r * 2.4, dk, x, h - r - 0.02, 0); k.box(0.3, 0.02, 0.3, dk, x, 0.01, 0); });
    k.anchor('label', [-1.0, h + r, 0]);
    sub('flange');
    var bolts = [];
    [-0.04, 0.04].forEach(function (dx) { k.cyl('x', r * 1.75, 0.06, fl, dx, h, 0, { seg: 26 }); });
    k.cyl('x', r * 1.6, 0.02, k.mat({ color: '#2b2f33', rough: 0.9, metal: 0 }), 0, h, 0, { seg: 24 });
    for (i = 0; i < 12; i++) { bolts.push({ at: [0, h + Math.sin(i / 12 * 6.283) * r * 1.45, Math.cos(i / 12 * 6.283) * r * 1.45], rz: Math.PI / 2 }); }
    k.many(new T.CylinderGeometry(0.014, 0.014, 0.22, 6), dk, bolts);
    if (gas) {
      var fr = k.mat({ color: '#f4f8fb', rough: 0.95, metal: 0 });
      k.cyl('x', r * 1.88, 0.2, fr, 0, h, 0, { seg: 28 }); k.cyl('x', r + 0.025, 0.7, fr, 0, h, 0, { seg: 20 });   /* the frost crust */
      k.cyl('y', 0.2, 0.012, fr, 0, 0.02, 0.02, { seg: 18 });                                                         /* frozen drips in the tray */
    } else {
      k.seg([0, h - r * 1.6, 0.0], [0, h - r * 1.85, 0.01], 0.012, k.mat({ color: liq, rough: 0.1, metal: 0.2 }), { seg: 6 });   /* the wet run under the joint */
    }
    k.anchor('label', [0, h + r * 1.8, 0]);
    sub('tray');
    var tw = 0.9, td = 0.7, th = 0.12, ste = k.mat('stainless');
    k.box(tw, 0.015, td, ste, 0, 0.0075, 0);
    k.box(tw, th, 0.015, ste, 0, th / 2, -td / 2); k.box(tw, th, 0.015, ste, 0, th / 2, td / 2);
    k.box(0.015, th, td, ste, -tw / 2, th / 2, 0); k.box(0.015, th, td, ste, tw / 2, th / 2, 0);
    var pool = k.add(new T.CircleGeometry(0.25, 20).rotateX(-Math.PI / 2), k.mat({ color: liq, rough: 0.08, metal: 0.25 }, { opacity: 0.9 }), 0, 0.018, 0.02, { cast: false, keep: true });
    pool.scale.set(1.3, 1, 1);
    k.anchor('label', [tw / 2, th, td / 2]);
    sub('drips');
    var N = lite ? 24 : 48, sp = sprites(k, N + (gas ? (lite ? 30 : 60) : 0), { soft: '2.8', order: 11 }), ph = [], rnd = seeded(hashId(self.id));
    var cl = new T.Color(liq);
    for (i = 0; i < sp.a.count; i++) { ph.push([rnd(), rnd() * 6.283, rnd()]); }
    function run(t) {
      for (i = 0; i < sp.a.count; i++) {
        var f = ph[i], s = (f[0] + t * (i < N ? 0.7 : 0.25)) % 1;
        if (i < N) { sp.c.setXYZ(i, (f[2] - 0.5) * 0.03, h - r * 1.85 - s * s * (h - r * 1.85 - 0.02), 0.01); sp.k.setXYZ(i, cl.r, cl.g, cl.b); sp.a.setX(i, gas ? 0 : 0.9); sp.s.setX(i, 0.03); }
        else { var rr = 0.05 + s * 0.5; sp.c.setXYZ(i, Math.cos(f[1]) * rr * 0.4, h + Math.sin(f[1]) * rr * 0.6 - s * 0.6, 0.15 + s * 0.6); sp.k.setXYZ(i, 0.9, 0.94, 0.97); sp.a.setX(i, 0.6 * (1 - s)); sp.s.setX(i, 0.18 + s * 0.6); }
      }
      sp.done();
    }
    run(0);
    var dr = k.add(new T.CylinderGeometry(0.01, 0.01, h - 0.3, 4), k.basic(liq, 0.01), 0, h / 2, 0.01, { cast: false, keep: true });   /* the drips' place (to frame and label) */
    k.anchor('label', [0.02, h * 0.45, 0.02]);
    k.cur = self;
    k.state(self.id + '.on', num(p.on, 1), function (v) { sp.mesh.visible = dr.visible = v > 0.5; pool.visible = v > 0.5 && !gas; });
    k.anim(self.id, function (t, on) { if (!on) { return false; } run(reduce ? 0 : t); return !reduce; });
  });

  /* a totally enclosed lifeboat in its davit, true size: the orange hull and canopy (fendering, windows, entrance
     hatch, release hooks fore and aft), resting in the davit's cradles; the two davit arms with the falls down to the
     hooks, the winch on the deck. len 7.5, beam 2.6. at = the deck under the boat's middle; the ship's side is +z.
     Sub-parts: boat, davit, falls, hooks */
  define('lifeboat', function (k, p) {
    var self = k.cur, L = num(p.len, 7.5), B = num(p.beam, 2.6), Dh = 1.1, Hc = 1.25, y0 = 1.0, nu = 28, nv = 18, i, j;
    var orange = M(k, p, 'overall'), wht = k.mat({ color: '#f2efe8', rough: 0.55, metal: 0.05 }), dk = k.mat('steel_dark'), blk = k.mat('rubber');
    var grey = k.mat({ color: '#c3cad1', rough: 0.5, metal: 0.4 });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    function half(u) { var t = 2 * u - 1; return B / 2 * (t > 0 ? Math.pow(Math.max(0, 1 - Math.pow(t, 2.2)), 0.55) : Math.pow(Math.max(0, 1 - Math.pow(-t, 4)), 0.5)); }
    function sheet(fn, mat) {                                                                          /* a surface over u (length) and v (round) */
      var pos = [], idx = [], a, b;
      for (a = 0; a <= nu; a++) { for (b = 0; b <= nv; b++) { var q = fn(a / nu, b / nv); pos.push(q[0], q[1], q[2]); } }
      for (a = 0; a < nu; a++) { for (b = 0; b < nv; b++) { var i0 = a * (nv + 1) + b, i1 = i0 + nv + 1; idx.push(i0, i1, i0 + 1, i1, i1 + 1, i0 + 1); } }
      var g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
      return k.add(g, mat, 0, 0, 0);
    }
    sub('boat');
    k.push([0, y0, 0]);
    sheet(function (u, v) {                                                                              /* the hull: keel to gunwale, both sides */
      var ph = v * Math.PI, b = half(u), t = Math.abs(2 * u - 1), c = Math.cos(ph), z = (c >= 0 ? 1 : -1) * b * Math.pow(Math.abs(c), 0.4);
      return [(u - 0.5) * L, Dh * Math.pow(1 - Math.sin(ph), 0.85) + Dh * 0.45 * Math.pow(t, 3), z];
    }, k.mat({ color: '#e8eef2', rough: 0.5, metal: 0.05 }, { double: true }));
    var can = sheet(function (u, v) {                                                                    /* the canopy over the top */
      var ph = v * Math.PI, b = half(u) * 0.96, t = Math.abs(2 * u - 1), roof = Math.pow(Math.max(0, 1 - Math.pow(t, 3)), 0.5);
      return [(u - 0.5) * L * 0.995, Dh + Hc * Math.pow(Math.sin(ph), 0.45) * roof, b * Math.cos(ph)];
    }, orange);
    can.material.side = T.DoubleSide;
    var fpts = []; for (i = 0; i <= 30; i++) { var u = i / 30; fpts.push([(u - 0.5) * L * 0.98, Dh - 0.02 + Dh * 0.45 * Math.pow(Math.abs(2 * u - 1), 3), half(u) + 0.03]); }
    k.tube(fpts, 0.06, blk, { seg: 6 });
    k.tube(fpts.map(function (q) { return [q[0], q[1], -q[2]]; }), 0.06, blk, { seg: 6 });                /* the fendering both sides */
    var wins = []; for (i = 0; i < 5; i++) { var xw = -L * 0.3 + i * L * 0.15; wins.push({ at: [xw, Dh + Hc * 0.55, half(xw / L + 0.5) * 0.9], rx: -0.5 }); wins.push({ at: [xw, Dh + Hc * 0.55, -half(xw / L + 0.5) * 0.9], rx: 0.5 }); }
    k.many(new T.BoxGeometry(0.4, 0.22, 0.04), k.mat('window'), wins);
    rbox(k, 1.0, 0.7, 0.06, 0.12, k.mat({ color: '#d35a14', rough: 0.55, metal: 0.05 }), L * 0.12, Dh + 0.55, B / 2 * 0.92, { rx: -0.35 });   /* the entrance hatch */
    rbox(k, 0.8, 0.12, 0.5, 0.05, k.mat({ color: '#d35a14', rough: 0.55, metal: 0.05 }), -L * 0.32, Dh + Hc * 0.98, 0);                       /* the steering position */
    k.box(0.5, 0.75, 0.06, k.mat({ color: '#e8eef2', rough: 0.5, metal: 0.05 }), -L / 2 - 0.1, 0.42, 0);                                       /* the rudder and the propeller's shroud */
    k.ring('x', 0.24, 0.05, dk, -L / 2 + 0.25, 0.32, 0, { seg: 18 });
    k.anchor('label', [L * 0.12, Dh + Hc * 0.75, B * 0.4]);
    k.pop();
    sub('hooks');
    var hk = [-L * 0.4, L * 0.4].map(function (x) { return [x, y0 + Dh + Hc * 0.75, 0]; });
    hk.forEach(function (q) { k.box(0.25, 0.3, 0.2, dk, q[0], q[1], 0); k.ring('z', 0.09, 0.025, k.mat('steel_mid'), q[0], q[1] + 0.25, 0, { seg: 12 }); });
    k.anchor('label', [hk[1][0], hk[1][1] + 0.35, 0]);
    sub('davit');
    var hx = [-L * 0.4, L * 0.4], top = y0 + Dh + Hc + 1.6;
    hx.forEach(function (x) {
      k.box(0.35, 0.3, 1.4, dk, x, 0.15, -1.8);                                                         /* the pedestal and cradle */
      k.seg([x, 0.3, -2.3], [x, top - 0.3, -1.3], 0.16, grey, { seg: 10 });                             /* the arm */
      k.seg([x, top - 0.3, -1.3], [x, top, 0], 0.14, grey, { seg: 10 });
      k.cyl('x', 0.18, 0.12, dk, x, top, 0, { seg: 16 });                                                 /* the sheave */
      k.box(0.25, y0 + 0.2, 0.25, dk, x * 0.75, (y0 + 0.2) / 2, 0);                                      /* the cradle post under the keel */
      k.box(0.35, 0.12, 1.0, dk, x * 0.75, y0 + 0.2, 0);
    });
    rbox(k, 0.9, 0.7, 0.6, 0.08, k.mat({ color: '#2f5f8a', rough: 0.5, metal: 0.1 }), 0, 0.35, -2.4);       /* the winch */
    k.cyl('x', 0.22, 0.8, dk, 0, 0.75, -2.4, { seg: 18 });
    k.anchor('label', [hx[0], top + 0.2, 0]);
    sub('falls');
    var wire = k.mat({ color: '#9aa3ab', rough: 0.4, metal: 0.8 });
    hx.forEach(function (x, n) { k.seg([x, top - 0.18, 0], [hk[n][0], hk[n][1] + 0.3, 0], 0.012, wire, { seg: 4 }); k.seg([x, top, -0.15], [0, 0.95, -2.4], 0.01, wire, { seg: 4 }); });
    k.anchor('label', [hx[1], (top + hk[1][1]) / 2, 0]);
    k.cur = self;
  });

  /* a Bourdon-tube pressure gauge on its line, true size scaled up by "scale": the dial (white, black figures 0 to
     max, the red pointer), the case and its glass, the isolating needle valve with its T handle, the siphon and the
     stub on a short line held by two supports. max 10 (bar), hi / lo (0..1: red / amber set-point marks), h 0.9 (line
     height). at = the floor under the gauge. State "<id>.reading" (0..1). Sub-parts: dial, valve, line */
  define('pressure_gauge', function (k, p) {
    var self = k.cur, h = num(p.h, 0.45), R = num(p.d, 0.15) / 2, mx = num(p.max, 10), dk = k.mat('steel_dark'), ste = k.mat('stainless');
    var wht = k.mat({ color: '#f4f6f7', rough: 0.45, metal: 0 }), ink = k.mat({ color: '#15191d', rough: 0.6, metal: 0 }), gm = M(k, p, 'pipe');
    var rl = 0.045, gy = h + rl + 0.27 + R, i;
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('line');
    k.cyl('x', rl, 1.2, gm, 0, h, 0, { seg: 18 });
    [-0.42, 0.42].forEach(function (x) { k.box(0.1, h - rl, 0.1, dk, x, (h - rl) / 2, 0); k.box(0.16, 0.025, 0.12, dk, x, h - rl - 0.012, 0); k.box(0.24, 0.02, 0.24, dk, x, 0.01, 0); });
    [-0.6, 0.6].forEach(function (x) { k.cyl('x', rl * 1.75, 0.035, k.mat('flange'), x, h, 0, { seg: 20 }); });
    k.cyl('y', 0.016, 0.07, ste, 0, h + rl + 0.03, 0, { seg: 10 });                                       /* the stub */
    k.anchor('label', [-0.3, h + rl, 0]);
    sub('valve');
    var vy = h + rl + 0.09;
    rbox(k, 0.06, 0.07, 0.06, 0.012, k.mat('steel_mid'), 0, vy, 0);                                     /* the needle valve, its spindle and T handle */
    k.cyl('z', 0.011, 0.07, ste, 0, vy, 0.06, { seg: 8 });
    k.box(0.1, 0.016, 0.016, k.mat('red'), 0, vy, 0.095);
    k.cyl('y', 0.011, 0.095, ste, 0, vy + 0.0825, 0, { seg: 8 });
    k.ring('z', 0.028, 0.008, ste, 0.028, vy + 0.13, 0, { seg: 14 });                                     /* the siphon loop */
    k.cyl('y', 0.011, gy - R - (vy + 0.13), ste, 0, (gy - R + vy + 0.13) / 2, 0, { seg: 8 });
    k.cyl('y', 0.02, 0.03, k.mat('steel_mid'), 0, gy - R - 0.012, 0, { seg: 6 });                        /* the gauge's socket nut */
    k.anchor('label', [0.05, vy, 0.1]);
    sub('dial');
    k.cyl('z', R, 0.05, ste, 0, gy, 0, { seg: 32 });
    k.cyl('z', R * 0.93, 0.004, wht, 0, gy, 0.026, { seg: 32 });
    var ticks = [], a, n = 40, b0 = 1.25 * Math.PI, sweep = 1.5 * Math.PI;
    for (i = 0; i <= n; i++) { a = b0 - i / n * sweep; ticks.push({ at: [Math.cos(a) * R * 0.78, gy + Math.sin(a) * R * 0.78, 0.03], rz: a, s: i % 5 ? [1, 1, 1] : [1.8, 1.4, 1] }); }
    k.many(new T.BoxGeometry(R * 0.09, R * 0.012, 0.002), ink, ticks, { cast: false });
    for (i = 0; i <= 5; i++) { a = b0 - i / 5 * sweep; text(k, String(Math.round(mx * i / 5)), Math.cos(a) * R * 0.55, gy + Math.sin(a) * R * 0.55, 0.031, R * 0.17, ink); }
    text(k, 'BAR', 0, gy - R * 0.45, 0.031, R * 0.12, ink);
    /* the set points as coloured arcs on the scale: red from hi to the top, amber from 0 to lo */
    function arc(f0, f1, c0) { var g = new T.TorusGeometry(R * 0.86, R * 0.035, 4, 24, (f1 - f0) * sweep); k.add(g, k.mat(c0), 0, gy, 0.03, { rz: b0 - f1 * sweep, cast: false }); }
    if (p.hi != null) { arc(clamp(num(p.hi, 0.8), 0, 1), 1, 'red'); }
    if (p.lo != null) { arc(0, clamp(num(p.lo, 0.2), 0, 1), 'amber'); }
    var piv = k.push([0, gy, 0.034]);
    k.box(R * 0.75, R * 0.035, 0.003, k.mat('red'), R * 0.3, 0, 0, { keep: true });
    k.pop();
    k.cyl('z', R * 0.07, 0.01, ink, 0, gy, 0.036, { seg: 12 });
    k.cyl('z', R, 0.008, k.mat('glass', { opacity: 0.25 }), 0, gy, 0.04, { seg: 32, cast: false });
    k.ring('z', R, R * 0.06, ste, 0, gy, 0.035, { seg: 32 });
    k.anchor('label', [0, gy + R, 0.03]);
    k.cur = self;
    k.state(self.id + '.reading', num(p.reading, 0.35), function (v) { piv.rotation.z = b0 - clamp(v, 0, 1) * sweep; });
  });

  /* the gas combustion unit (kind "gcu", default) or an auxiliary boiler (kind "boiler") that burns the boil-off cut
     open: the forced-draft fan, the gas burner on a skirt, the lined combustion chamber with the flame, the dilution
     air and the stack. kind "boiler": a firing front, the furnace, the steam drum over the water drum with the tube
     bank between. at = the base centre. the state "<id>.on" lights the flame */
  define('boiler_gcu', function (k, p) {
    var self = k.cur, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)], i, boiler = p.kind === 'boiler';
    var ex = cut ? { clip: cut, double: true } : { double: true };
    var sh = M(k, p, 'steel_dark', ex), lin = k.mat('insulation', ex), fl = k.mat('flange'), ste = k.mat('steel'), pm = k.mat('pipe'), mid = k.mat('steel_mid');
    var flame = k.mat({ color: '#ffb02e', rough: 0.9, metal: 0 }, { opacity: 0.8, emissive: '#ff7a10', emissiveIntensity: 1.1 }), gas = k.mat('gas');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    var fl1 = k.cone([0, 1.6, 0], [0, 1, 0], 0.28, 1.5, flame, { keep: true }), fl2 = k.cone([0, 1.1, 0], [0, 1, 0], 0.16, 1.0, k.mat('amber', { opacity: 0.9 }), { keep: true });
    if (!boiler) {
      sub('chamber');
      k.box(2.0, 0.2, 2.0, k.mat('foundation'), 0, 0.1, 0);
      k.cyl('y', 0.95, 4.2, sh, 0, 2.3, 0, { seg: 36, open: true });                                 /* the combustion chamber's shell */
      k.cyl('y', 0.82, 4.1, lin, 0, 2.3, 0, { seg: 36, open: true });                                /* the refractory lining */
      k.cyl('y', 0.98, 0.1, fl, 0, 0.3, 0, { seg: 36 });
      k.cyl('y', 0.98, 0.1, fl, 0, 4.3, 0, { seg: 36 });
      k.cyl('y', 0.95, 1.0, sh, 0, 4.9, 0, { seg: 36, open: true, r2: 0.55 });                       /* the cone to the stack */
      k.cyl('y', 0.55, 1.6, sh, 0, 6.2, 0, { seg: 30, open: true });                                 /* the stack */
      k.cyl('y', 0.6, 0.06, fl, 0, 7.0, 0, { seg: 30 });
      for (i = 0; i < 4; i++) { k.ring('y', 0.96, 0.02, fl, 0, 1.2 + i * 1.0, 0, { seg: 36 }); }
      k.anchor('label', [0, 7.1, 0]);
      sub('burner');
      k.cyl('y', 0.32, 0.5, k.mat('steel_mid'), 0, 0.5, 0, { seg: 24 });                              /* the burner and its windbox */
      k.cyl('y', 0.14, 0.4, k.mat('steel_black'), 0, 0.95, 0, { seg: 16 });
      for (i = 0; i < 6; i++) { var a = i / 6 * 6.283; k.cone([Math.cos(a) * 0.2, 1.18, Math.sin(a) * 0.2], [0, 1, 0], 0.03, 0.08, gas); }
      k.run([[0.5, 0.35, 0.4], [0.9, 0.35, 0.4], [0.9, 0.35, 1.6]], 0.05, gas);                        /* the gas train */
      k.cyl('x', 0.09, 0.3, mid, 0.9, 0.35, 0.9, { seg: 14 }); k.ring('x', 0.08, 0.012, k.mat('red'), 0.9, 0.5, 0.9, { seg: 14 });
      sub('air');
      var sc = new T.TorusGeometry(0.32, 0.13, 10, 24, Math.PI * 1.6); sc.rotateX(Math.PI / 2);
      k.cyl('y', 0.36, 0.34, mid, -1.5, 0.45, 0, { seg: 24 });                                          /* the forced-draft fan's scroll */
      k.cyl('y', 0.12, 0.3, k.mat('engine'), -1.5, 0.82, 0, { seg: 14 }); k.cyl('x', 0.3, 0.5, k.mat('engine'), -2.2, 0.45, 0, { seg: 20 });
      k.cyl('x', 0.12, 1.2, mid, -0.65, 0.45, 0, { seg: 14 });
      k.cyl('x', 0.2, 0.3, mid, 0.0, 3.3, 0.9, { seg: 16, r2: 0.2, keep: false });
      k.run([[-1.5, 0.75, 0], [-1.5, 3.3, 0.0], [-0.9, 3.3, 0.0]], 0.1, pm);                            /* the dilution air to the upper chamber */
      k.anchor('label', [-1.5, 0.9, 0]);
      k.cur = self;
      k.cyl('y', 0.04, 0.5, ste, 0.7, 3.4, 0.0, { seg: 6 });                                          /* the temperature probe */
      k.lines([-0.82, 0.3, 0, -0.82, 4.3, 0, 0.82, 0.3, 0, 0.82, 4.3, 0], '#3f4a54');
    } else {
      sub('drums');
      k.box(4.2, 0.15, 1.8, k.mat('foundation'), 0, 0.08, 0);
      k.cyl('x', 0.55, 3.2, sh, 0.3, 3.2, 0, { seg: 32, open: true });                                 /* the steam drum */
      k.cyl('x', 0.38, 3.2, sh, 0.3, 0.7, 0, { seg: 28, open: true });                                 /* the water drum */
      for (i = 0; i < 6; i++) {
        k.ring('x', 0.56, 0.015, fl, -1.0 + i * 0.5, 3.2, 0, { seg: 32 });
      }
      k.box(3.2, 0.45, 0.02, k.mat('lng', { opacity: 0.6 }), 0.3, 3.0, 0.0);                           /* the water level in the drum */
      k.cyl('x', 0.12, 0.7, ste, 0.9, 3.9, 0, { seg: 14 }); k.cyl('y', 0.08, 0.4, ste, 0.9, 3.85, 0, { seg: 12 });   /* the steam outlet and safety valve */
      k.cone([0.9, 4.1, 0], [0, 1, 0], 0.08, 0.14, k.mat('cold'));
      k.anchor('label', [0.3, 3.9, 0]);
      sub('tubes');
      var tp = [];
      for (i = 0; i < 9; i++) { tp.push([0.3 - 1.4 + i * 0.35, 2.0, -0.2]); tp.push([0.3 - 1.4 + i * 0.35, 2.0, 0.2]); }
      var tg = new T.CylinderGeometry(0.04, 0.04, 2.6, 8);
      k.many(tg, ste, tp.map(function (q) { return [q[0], q[1], q[2]]; }));
      k.cyl('x', 0.05, 3.2, k.mat('steel_dark'), 0.3, 1.5, 0.45, { seg: 8 });
      k.box(3.2, 2.6, 0.04, lin, 0.3, 2.0, -0.55);                                                      /* the casing's back wall */
      sub('firing');
      k.cyl('x', 0.3, 0.5, k.mat('steel_mid'), -1.9, 1.7, 0, { seg: 24 });                              /* the burner, firing front */
      k.cyl('x', 0.14, 0.4, k.mat('steel_black'), -1.6, 1.7, 0, { seg: 16 });
      k.cyl('x', 0.4, 1.0, lin, -0.9, 1.7, 0, { seg: 24, open: true });                                 /* the furnace */
      k.cyl('y', 0.35, 0.7, k.mat('steel_mid'), -1.9, 0.9, 0.4, { seg: 20 });
      k.cyl('y', 0.4, 0.9, sh, 2.0, 2.6, 0, { seg: 20, open: true, r2: 0.3 });                          /* the uptake */
      k.anchor('label', [-1.9, 2.2, 0]);
      fl1.visible = false; fl2.visible = false;
      k.cur = self;
      k.cone([-0.9, 1.7, 0.0], [1, 0, 0], 0.18, 1.0, flame, { keep: true });
    }
    k.cur = self;
    k.state(self.id + '.on', 1, function (v) { fl1.visible = !boiler && v > 0.5; fl2.visible = !boiler && v > 0.5; });
    k.anim(self.id, function (t, on) { if (!on || reduce) { return false; } fl1.scale.set(1 + 0.06 * Math.sin(t * 9), 1 + 0.08 * Math.sin(t * 13), 1); return true; });
  });

  /* a spectacle blind between two flanges of a gas pipe: the figure-eight plate with one open ring end and one solid
     disc end, the two flanges with their bolts and the gaps they open to take it, the plate's handle. state "<id>.shut"
     (0..1): 0 = the ring end in line (the pipe is open), 1 = the disc end in line (the pipe is blanked). at = the
     pipe axis at the plate's centre; the pipe runs along x */
  define('spectacle_blind', function (k, p) {
    var self = k.cur, i, R = num(p.r, 0.3), gas = M(k, p, 'gas', { double: true }), fl = k.mat('flange'), ste = k.mat('steel'), dark = k.mat('steel_dark'), plate = k.mat('stainless');
    var yl = R + 0.06;
    k.cyl('x', R, 1.4, gas, -0.8, 0, 0, { seg: 30, open: true });                                               /* the pipe each side */
    k.cyl('x', R, 1.4, gas, 0.8, 0, 0, { seg: 30, open: true });
    [[-0.1, -1], [0.1, 1]].forEach(function (f) {
      k.cyl('x', R + 0.14, 0.07, fl, f[0] + f[1] * 0.0, 0, 0, { seg: 36 });
      for (i = 0; i < 12; i++) { var a = i / 12 * 6.283; k.cyl('x', 0.016, 0.34, ste, 0, Math.cos(a) * (R + 0.09), Math.sin(a) * (R + 0.09), { seg: 6 }); }
    });
    k.cyl('x', R + 0.02, 0.04, k.mat('rubber'), -0.0, 0, 0, { seg: 30, open: true });
    for (i = 0; i < 12; i++) { var b = i / 12 * 6.283; k.cyl('x', 0.016, 0.34, ste, 0, Math.cos(b) * (R + 0.09), Math.sin(b) * (R + 0.09), { seg: 6 }); k.ring('x', 0.03, 0.012, dark, -0.17, Math.cos(b) * (R + 0.09), Math.sin(b) * (R + 0.09), { seg: 6 }); k.ring('x', 0.03, 0.012, dark, 0.17, Math.cos(b) * (R + 0.09), Math.sin(b) * (R + 0.09), { seg: 6 }); }
    var pg = k.push([0, 0, 0]);
    var ringg = new T.RingGeometry(R * 0.82, R + 0.1, 36); ringg.rotateY(Math.PI / 2);
    var disc = new T.CircleGeometry(R + 0.1, 36); disc.rotateY(Math.PI / 2);
    k.add(ringg, plate, 0, 0, 0, { keep: true });                                                    /* the open end */
    k.add(disc, plate, 0, -2 * yl, 0, { keep: true });                                               /* the solid end */
    k.cyl('x', R + 0.1, 0.03, plate, 0, -2 * yl, 0, { seg: 36, keep: true });
    k.cyl('x', R * 0.82 + 0.0, 0.0, plate, 0, 0, 0, { seg: 3, keep: true });
    k.box(0.03, 0.3, 0.2, plate, 0, -yl, 0, { keep: true });                                         /* the neck joining them */
    k.box(0.03, 0.28, 0.12, plate, 0, -2 * yl - R - 0.22, 0, { keep: true });                        /* the handle */
    k.cyl('x', 0.03, 0.03, dark, 0, -2 * yl - R - 0.3, 0, { seg: 10, keep: true });
    k.cyl('x', R + 0.1, 0.03, plate, 0, 0, 0, { seg: 36, open: true, keep: true });
    k.pop();
    k.box(0.4, 0.5, 0.4, k.mat('foundation'), 1.35, -0.4, 0); k.box(0.4, 0.5, 0.4, k.mat('foundation'), -1.35, -0.4, 0);
    k.anchor('label', [0, R + 0.35, 0]);
    k.anchor('plate', [0, -yl, 0]);
    k.state(self.id + '.shut', 0, function (v) { pg.position.y = 2 * yl * v; });
  });

  /* the nitrogen snuffer of a vent riser, cut open at the injection ring: the riser (vent mast) with its outlet hood
     and flame, the nitrogen bottle bank, the quick-opening valve on the supply, the check valve, the ring of nozzles that
     blows nitrogen into the riser below the outlet. at = the riser's foot; the state "<id>.snuff" (0..1) puts the
     flame out under a blanket of nitrogen */
  define('vent_snuffer', function (k, p) {
    var self = k.cur, H = num(p.h, 5), cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)], i;
    var ex = cut ? { clip: cut, double: true } : { double: true };
    var body = M(k, p, 'steel', ex), fl = k.mat('flange'), pm = k.mat('pipe'), dark = k.mat('steel_dark'), red = k.mat('red'), blue = k.mat('lng');
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    var yi = H * 0.62;
    sub('riser');
    k.box(1.0, 0.1, 1.0, k.mat('deck'), 0, 0.05, 0);
    k.cyl('y', 0.25, 0.1, fl, 0, 0.15, 0, { seg: 24 });
    k.cyl('y', 0.18, H, body, 0, H / 2 + 0.1, 0, { seg: 24, open: true });                           /* the vent riser */
    for (i = 1; i < 4; i++) { k.ring('y', 0.19, 0.012, fl, 0, i * H / 4, 0, { seg: 24 }); }
    k.cyl('y', 0.28, 0.05, fl, 0, H + 0.1, 0, { seg: 24 });
    k.cyl('y', 0.36, 0.3, body, 0, H + 0.28, 0, { seg: 24, open: true, r2: 0.22 });                   /* the outlet hood */
    var fl1 = k.cone([0, H + 0.4, 0], [0, 1, 0], 0.16, 1.1, k.mat({ color: '#ffb02e', rough: 0.9, metal: 0 }, { opacity: 0.8, emissive: '#ff7a10', emissiveIntensity: 1.1 }), { keep: true });
    k.anchor('label', [0, H + 1.3, 0]);
    sub('ring');
    k.ring('y', 0.27, 0.07, k.mat('steel_mid'), 0, yi, 0, { seg: 24 });                              /* the injection ring around the riser */
    for (i = 0; i < 8; i++) { var a = i / 8 * 6.283; k.cone([Math.cos(a) * 0.18, yi, Math.sin(a) * 0.18], [-Math.cos(a), 0.2, -Math.sin(a)], 0.03, 0.1, blue, { keep: true }); }
    k.run([[0.33, yi, 0], [1.4, yi, 0], [1.4, 1.35, 0]], 0.05, pm);                                  /* the nitrogen supply line */
    k.anchor('label', [0.3, yi + 0.2, 0]);
    sub('valve');
    k.cyl('x', 0.12, 0.32, dark, 1.4, 1.6, 0, { seg: 16 }); k.cyl('y', 0.03, 0.3, dark, 1.4, 1.8, 0, { seg: 8 });
    k.cyl('y', 0.14, 0.26, red, 1.4, 2.02, 0, { seg: 16 });                                           /* the quick-opening valve and its actuator */
    k.cyl('x', 0.1, 0.26, dark, 1.4, yi - 1.0, 0, { seg: 14 }); k.cone([1.52, yi - 1.0, 0], [1, 0, 0], 0.06, 0.1, k.mat('steel'));
    k.run([[1.4, 1.35, 0], [1.4, 0.9, 0], [2.0, 0.9, 0]], 0.05, pm);
    k.ball(0.07, k.mat('trim'), 1.7, 1.4, 0, { seg: 12 });
    k.anchor('label', [1.4, 2.3, 0]);
    sub('bank');
    for (i = 0; i < 4; i++) {                                                                         /* the nitrogen bottles */
      k.cyl('y', 0.115, 1.5, k.mat('steel_black'), 2.2 + i * 0.28, 0.85, 0.0, { seg: 16 });
      k.cyl('y', 0.115, 0.04, k.mat('steel_black'), 2.2 + i * 0.28, 1.62, 0, { seg: 16 });
      k.cyl('y', 0.04, 0.12, dark, 2.2 + i * 0.28, 1.7, 0, { seg: 8 });
    }
    k.box(1.2, 0.04, 0.4, k.mat('foundation'), 2.5, 0.1, 0);
    k.run([[2.2, 1.78, 0], [3.1, 1.78, 0]], 0.03, pm); k.run([[2.2, 1.78, 0], [2.0, 1.78, 0], [2.0, 0.9, 0]], 0.04, pm);
    k.anchor('label', [2.6, 1.95, 0]);
    k.cur = self;
    k.state(self.id + '.snuff', 0, function (v) { fl1.scale.set(1, Math.max(0.01, 1 - v), 1); fl1.visible = v < 0.95; });
  });

  /* a fixed dry chemical powder (DCP) installation: the powder vessel on its skirt cut open (powder, dip tube, the
     pressurising nitrogen feed), the nitrogen bottle rack with its pilot and release valve, the discharge line, the
     deck monitor on its post and the powder hose station. at = the vessel's base centre; the state "<id>.on"
     (0..1) runs the discharge: the powder level falls and the monitor sprays */
  define('dcp_installation', function (k, p) {
    var self = k.cur, cut = p.cut === false ? null : [k.clip([0, 0, -1], 0)], i;
    var ex = cut ? { clip: cut, double: true } : { double: true };
    var sh = M(k, p, 'red', ex), fl = k.mat('flange'), pm = k.mat('pipe'), dark = k.mat('steel_dark'), grn = k.mat('green');
    var pow = k.mat({ color: '#f2e6c8', rough: 0.95, metal: 0 }, { clip: cut || undefined });
    function sub(n) { k.cur = self; return k.sub(subId(k, p, n), { pick: true }); }
    sub('vessel');
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (c) { k.box(0.1, 0.6, 0.1, dark, c[0] * 0.5, 0.3, c[1] * 0.5); });
    k.cyl('y', 0.7, 1.7, sh, 0, 1.45, 0, { seg: 32, open: true });
    var tg = new T.SphereGeometry(0.7, 32, 8, 0, Math.PI * 2, 0, Math.PI / 2); tg.scale(1, 0.4, 1);
    k.add(tg, sh, 0, 2.3, 0);
    var bg = new T.SphereGeometry(0.7, 32, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2); bg.scale(1, 0.4, 1);
    k.add(bg, sh, 0, 0.6, 0);
    var pw = k.cyl('y', 0.68, 1, pow, 0, 1.2, 0, { seg: 30, keep: true });                            /* the powder */
    k.cyl('y', 0.06, 1.6, k.mat('stainless'), 0.2, 1.4, 0, { seg: 10 });                              /* the dip tube */
    k.cyl('y', 0.04, 0.4, k.mat('stainless'), -0.25, 0.8, 0, { seg: 8 });                             /* the fluidising feed */
    k.cyl('y', 0.2, 0.06, fl, 0, 2.62, 0, { seg: 20 });                                              /* the filling hatch */
    k.cyl('y', 0.05, 0.2, k.mat('steel'), 0.35, 2.7, 0, { seg: 8 });                                  /* the safety valve */
    k.cone([0.35, 2.82, 0], [0, 1, 0], 0.05, 0.1, k.mat('red'));
    k.anchor('label', [0, 2.9, 0]);
    sub('bottles');
    for (i = 0; i < 3; i++) {
      k.cyl('y', 0.11, 1.4, grn, 1.3 + i * 0.26, 0.8, 0, { seg: 18 }); k.cyl('y', 0.11, 0.03, grn, 1.3 + i * 0.26, 1.52, 0, { seg: 18 });
      k.cyl('y', 0.04, 0.1, dark, 1.3 + i * 0.26, 1.62, 0, { seg: 8 });
    }
    k.box(0.9, 0.04, 0.4, k.mat('foundation'), 1.56, 0.05, 0); k.box(0.9, 0.05, 0.05, dark, 1.56, 0.95, 0.15);
    k.run([[1.3, 1.7, 0], [2.0, 1.7, 0], [2.0, 1.2, 0]], 0.03, pm);
    k.cyl('y', 0.06, 0.12, k.mat('red'), 2.0, 1.1, 0, { seg: 12 }); k.ball(0.06, k.mat('trim'), 2.0, 1.42, 0.1, { seg: 10 });   /* the release valve and gauge */
    k.run([[2.0, 1.05, 0], [2.0, 0.5, 0], [0.5, 0.5, 0], [0.4, 0.8, 0]], 0.03, pm);               /* the nitrogen to the vessel */
    k.anchor('label', [1.6, 1.9, 0]);
    sub('monitor');
    k.run([[0.55, 1.35, 0], [1.0, 1.35, 0], [1.0, 1.5, 0]], 0.07, k.mat('red'));                     /* the discharge line to the deck */
    k.run([[-0.55, 0.9, 0], [-1.6, 0.9, 0], [-1.6, 0.25, 0], [-3.2, 0.25, 0]], 0.07, k.mat('red'));
    k.cyl('y', 0.09, 1.2, k.mat('red'), -3.2, 0.7, 0, { seg: 16 });                                    /* the monitor's post */
    k.cyl('y', 0.2, 0.05, fl, -3.2, 0.12, 0, { seg: 20 });
    k.cyl('x', 0.07, 0.5, k.mat('red'), -3.0, 1.35, 0, { seg: 14 });                                   /* the monitor's barrel */
    k.cyl('x', 0.1, 0.12, dark, -2.7, 1.35, 0, { seg: 14, r2: 0.07 });
    k.ring('y', 0.1, 0.02, k.mat('steel'), -3.2, 1.3, 0, { seg: 14 });
    var spray = k.cone([-2.65, 1.35, 0], [1, -0.1, 0], 0.55, 2.2, k.mat('cabinet', { opacity: 0.35 }), { keep: true, cast: false });
    k.anchor('label', [-3.0, 1.7, 0]);
    sub('hose');
    k.box(0.7, 0.9, 0.35, k.mat('red'), 0.0, 0.55, 2.3);                                               /* the hose station cabinet */
    k.cyl('z', 0.28, 0.2, dark, 0.0, 0.62, 2.45, { seg: 24 });                                         /* the reel */
    k.ring('z', 0.22, 0.04, k.mat('rubber'), 0.0, 0.62, 2.55, { seg: 24 });
    k.cyl('z', 0.04, 0.35, k.mat('steel'), 0.4, 0.3, 2.45, { seg: 8 });                                /* the nozzle gun */
    k.run([[-0.4, 0.3, 2.3], [-0.4, 0.6, 1.6], [-0.4, 0.85, 0.1]], 0.03, k.mat('red'));
    k.anchor('label', [0.0, 1.25, 2.3]);
    k.cur = self;
    k.state(self.id + '.on', 0, function (v) { pw.scale.y = Math.max(0.05, 1 - v * 0.8); pw.position.y = 0.7 + 0.5 * pw.scale.y; spray.visible = v > 0.05; });
  });

  /* -------------------------------------------------------------------- tanks */
  /* IMO type C (IGF M01, M02, M07): a cylinder with 2:1 dished ends, stiffening rings, two saddles. at = the axis's
     centre; the axis runs along x (turn it with "rot"). r, len (the cylindrical part), head (end depth, r/2), rings
     [x] or a count, saddles [x], base (the saddles' foot below the axis, in the tank's own coordinates: -r - 0.6; standing
     on a deck at world y = d it is d - at[1]); cut: true takes the front half (z > 0) away;
     fill (0..1 of the diameter) draws the liquid, sub-part "liquid"; insulation (thickness) its own layer, seen at
     the cut; dome: true a manway dome on top */
  define('tank_c', function (k, p) {
    var R = num(p.r, 3), L = num(p.len, 10), A = num(p.head, R / 2), X0 = -L / 2, X1 = L / 2, self = k.cur, i;
    var clip = p.cut ? [k.clip([0, 0, -1], 0)] : null, ex = clip ? { clip: clip } : null;
    var shell = M(k, p, p.cut ? 'shell' : 'tank', ex), ringM = k.mat('ring', ex);
    var SG = num(p.seg, 72), cyl = new T.CylinderGeometry(R, R, L, SG, 1, true);
    cyl.rotateZ(Math.PI / 2);
    k.add(cyl, shell, 0, 0, 0);
    function head(sign, x, r, m) {
      var g = new T.SphereGeometry(r, SG, Math.max(8, Math.round(SG / 3)), 0, Math.PI * 2, 0, Math.PI / 2);
      g.scale(1, (A + r - R) / r, 1);
      g.rotateZ(sign * Math.PI / 2);
      return k.add(g, m, x, 0, 0);
    }
    head(1, X0, R, shell); head(-1, X1, R, shell);
    var rings = p.rings != null ? p.rings : 4;
    if (typeof rings === 'number') { var rr = []; for (i = 0; i < rings; i++) { rr.push(X0 + L * (i + 0.5) / rings); } rings = rr; }
    var rt = num(p.ring_t, Math.max(0.05, R * 0.027));  /* ring_t: a thicker band (IGF M02's insulation bands) */
    rings.forEach(function (x) { k.ring('x', R + 0.04 + (rt > 0.1 ? rt * 0.5 : 0), rt, ringM, x, 0, 0, { seg: SG }); });
    var base = num(p.base, -R - 0.6), zw = num(p.saddle_w, R * 0.88);
    (p.saddles || [X0 + L * 0.2, X1 - L * 0.2]).forEach(function (sx) {
      var Rr = R + (p.insulation || 0) + 0.03, yt = -Math.sqrt(Math.max(0.01, Rr * Rr - zw * zw)), a0 = Math.atan2(yt, zw);
      var sh = new T.Shape();
      sh.moveTo(-zw, base); sh.lineTo(zw, base); sh.lineTo(zw, yt);
      sh.absarc(0, 0, Rr, a0, -Math.PI - a0, true);
      sh.lineTo(-zw, base);
      var dep = Math.max(0.5, R * 0.2), g = new T.ExtrudeGeometry(sh, { depth: dep, bevelEnabled: false, curveSegments: 24 });
      g.rotateY(Math.PI / 2);
      k.add(g, k.mat('saddle'), sx - dep / 2, 0, 0);
    });
    if (p.insulation) {
      var ti = p.insulation, im = k.mat('insulation', ex);
      var ic = new T.CylinderGeometry(R + ti, R + ti, L, 72, 1, true); ic.rotateZ(Math.PI / 2);
      k.add(ic, im, 0, 0, 0);
      head(1, X0, R + ti, im); head(-1, X1, R + ti, im);
      if (p.cut) {                                       /* the cut faces of the layer, top and bottom */
        k.box(L, ti, 0.02, k.mat('insulation'), 0, R + ti / 2, 0.005);
        k.box(L, ti, 0.02, k.mat('insulation'), 0, -R - ti / 2, 0.005);
      }
    }
    if (p.dome) {
      var dm = k.mat(p.cut ? 'shell' : 'tank');
      k.cyl('y', R * 0.18, R * 0.35, dm, X1 - L * 0.25, R + R * 0.12, -(p.cut ? R * 0.3 : 0), { seg: 32 });
    }
    if (p.cut) {                                        /* the cut rim: thin lines where the shell is cut */
      var lp = [X0, R, 0, X1, R, 0, X0, -R, 0, X1, -R, 0], n = 20, j, side, u, ra, rb;
      for (side = 0; side < 2; side++) {
        for (j = 0; j < n; j++) {
          u = j / n; ra = R * Math.sqrt(Math.max(0, 1 - u * u)); u = (j + 1) / n; rb = R * Math.sqrt(Math.max(0, 1 - u * u));
          var xa = side === 0 ? X0 - (j / n) * A : X1 + (j / n) * A, xb = side === 0 ? X0 - ((j + 1) / n) * A : X1 + ((j + 1) / n) * A;
          lp.push(xa, ra, 0, xb, rb, 0, xa, -ra, 0, xb, -rb, 0);
        }
      }
      k.lines(lp, '#3f4a54');
    }
    k.anchor('label', [0, R + (p.insulation || 0), 0]);
    if (p.fill > 0) {
      k.sub(subId(k, p, 'liquid'), { pick: true });
      liquidC(k, R * 0.985, A * 0.985, X0, X1, p.fill, clip, p.liquid_color);
      k.anchor('label', [X0 + L * 0.15, -R + p.fill * 2 * R - R * 0.38, 0]);
      k.cur = self;
    }
  });
  /* the liquid in a horizontal tank with dished ends: a real volume below the level, its surface, and its flat section
     where the tank is cut (IGF M01) */
  function liquidC(k, Rl, A, X0, X1, fill, clip, color) {
    var level = -Rl + fill * 2 * Rl, slices = [], i, j, nh = 14, nc = 8, Mn = 40, u;
    for (i = 0; i <= nh; i++) { u = -1 + i / nh; slices.push({ x: X0 + u * A, R: Rl * Math.sqrt(Math.max(0, 1 - u * u)) }); }
    for (i = 1; i < nc; i++) { slices.push({ x: X0 + (X1 - X0) * i / nc, R: Rl }); }
    for (i = 0; i <= nh; i++) { u = i / nh; slices.push({ x: X1 + u * A, R: Rl * Math.sqrt(Math.max(0, 1 - u * u)) }); }
    var pos = [], idx = [], spos = [], sidx = [], cpos = [], cidx = [], lvl = [], sl, y0, t0, t, a, b, c0, d0, base;
    for (i = 0; i < slices.length; i++) {
      sl = slices[i];
      y0 = Math.min(level, sl.R);
      t0 = sl.R > 1e-4 ? Math.acos(clamp(y0 / sl.R, -1, 1)) : 0;
      for (j = 0; j <= Mn; j++) { t = t0 + (2 * Math.PI - 2 * t0) * j / Mn; pos.push(sl.x, sl.R * Math.cos(t), sl.R * Math.sin(t)); }
      spos.push(sl.x, y0, sl.R * Math.sin(t0), sl.x, y0, -sl.R * Math.sin(t0));
      cpos.push(sl.x, -sl.R, 0, sl.x, y0, 0);
      if (i > 0) {
        lvl.push(slices[i - 1].x, Math.min(level, slices[i - 1].R), 0, sl.x, y0, 0);
        cidx.push(2 * (i - 1), 2 * i, 2 * (i - 1) + 1, 2 * (i - 1) + 1, 2 * i, 2 * i + 1);
      }
    }
    for (i = 0; i < slices.length - 1; i++) {
      for (j = 0; j < Mn; j++) { a = i * (Mn + 1) + j; b = a + 1; c0 = a + Mn + 1; d0 = c0 + 1; idx.push(a, c0, b, b, c0, d0); }
      base = i * 2; sidx.push(base, base + 2, base + 1, base + 1, base + 2, base + 3);
    }
    function geo(P0, I0) { var g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P0, 3)); g.setIndex(I0); g.computeVertexNormals(); return g; }
    var col = color || '#5fb4ea', cut = clip ? { clip: clip } : {};
    var ex1 = { opacity: 0.55, double: true }, ex2 = { opacity: 0.85, double: true };
    if (clip) { ex1.clip = clip; ex2.clip = clip; }
    k.add(geo(pos, idx), k.mat({ color: col, rough: 0.15, metal: 0 }, ex1), 0, 0, 0, { order: 2 });
    k.add(geo(spos, sidx), k.mat({ color: mix(col, '#ffffff', 0.4), rough: 0.1, metal: 0 }, ex2), 0, 0, 0, { order: 3 });
    if (clip) {
      k.add(geo(cpos, cidx), k.mat({ color: mix(col, '#2a8fd6', 0.3), rough: 0.2, metal: 0 }, { opacity: 0.78, double: true }), 0, 0, 0, { order: 3 });
      k.lines(lvl, '#2f86c0');
    }
    return cut;
  }

  /* a spherical (Moss) tank on its skirt (cut, fill, insulation as tank_c). at = the sphere's centre; r; base (floor y) */
  define('tank_sphere', function (k, p) {
    var R = num(p.r, 5), self = k.cur, clip = p.cut ? [k.clip([0, 0, -1], 0)] : null, ex = clip ? { clip: clip } : null;
    k.ball(R, M(k, p, p.cut ? 'shell' : 'tank', ex), 0, 0, 0, { seg: 72 });
    if (p.insulation) { k.ball(R + p.insulation, k.mat('insulation', ex), 0, 0, 0, { seg: 72 }); }
    var base = num(p.base, -R * 1.25), Rs = R + (p.insulation || 0);
    k.cyl('y', Rs, -base, k.mat('saddle', ex || { double: true }), 0, base / 2, 0, { open: true, seg: 72 });
    if (p.dome !== false) { k.cyl('y', R * 0.14, R * 0.2, k.mat('tank'), 0, Rs + R * 0.08, 0, { seg: 24 }); }
    if (p.cut) {
      var lp = [], n = 48, i, a0, a1;
      for (i = 0; i < n; i++) { a0 = i / n * Math.PI * 2; a1 = (i + 1) / n * Math.PI * 2; lp.push(R * Math.cos(a0), R * Math.sin(a0), 0, R * Math.cos(a1), R * Math.sin(a1), 0); }
      k.lines(lp, '#3f4a54');
    }
    k.anchor('label', [0, Rs, 0]);
    if (p.fill > 0) {
      k.sub(subId(k, p, 'liquid'), { pick: true });
      var Rl = R * 0.985, lv = -Rl + p.fill * 2 * Rl, prof = [], j, t0 = Math.acos(clamp(lv / Rl, -1, 1));
      for (j = 0; j <= 32; j++) { var t = Math.PI - (Math.PI - t0) * j / 32; prof.push(new T.Vector2(Rl * Math.sin(t), Rl * Math.cos(t))); }
      prof.push(new T.Vector2(0, lv));
      var g = new T.LatheGeometry(prof, 64), col = p.liquid_color || '#5fb4ea';
      k.add(g, k.mat({ color: col, rough: 0.15, metal: 0 }, clip ? { opacity: 0.6, clip: clip } : { opacity: 0.6 }), 0, 0, 0, { order: 2 });
      if (clip) {
        var sh = new T.Shape(), rl = Math.sqrt(Math.max(0, Rl * Rl - lv * lv));
        sh.moveTo(-rl, lv); sh.absarc(0, 0, Rl, Math.PI - Math.asin(clamp(lv / Rl, -1, 1)), 2 * Math.PI + Math.asin(clamp(lv / Rl, -1, 1)), false); sh.lineTo(-rl, lv);
        k.add(new T.ShapeGeometry(sh, 48), k.mat({ color: mix(col, '#2a8fd6', 0.3), rough: 0.2, metal: 0 }, { opacity: 0.78, double: true }), 0, 0, 0.005, { order: 3 });
      }
      k.anchor('label', [0, lv - R * 0.35, 0]);
      k.cur = self;
    }
  });

  /* a prismatic tank or a membrane tank (IGF course, containment systems): a chamfered section along x, the layers of
     insulation and barriers inside the inner hull seen where it is cut. size [L, H, B]; chamfer; kind "membrane"
     (default) | "type_b" | "type_a"; or layers [{id, name, t, mat}] from the inner hull inwards; cut "end" (x > 0 away,
     the section shows every layer) or "front" (z > 0 away); fill (0..1 of the height) */
  var LAYERS = {
    membrane: [{ t: 0.45, mat: 'insulation' }, { t: 0.03, mat: 'barrier' }, { t: 0.25, mat: 'insulation' }, { t: 0.03, mat: 'membrane' }],
    type_b: [{ t: 0.3, mat: 'insulation' }, { t: 0.04, mat: 'tank' }],
    type_a: [{ t: 0.08, mat: 'tank' }, { t: 0.0, mat: 'insulation' }]
  };
  function octo(hy, hz, c) {
    c = Math.max(0, Math.min(c, hy * 0.9, hz * 0.9));
    return [[-hz + c, -hy], [hz - c, -hy], [hz, -hy + c], [hz, hy - c], [hz - c, hy], [-hz + c, hy], [-hz, hy - c], [-hz, -hy + c]];
  }
  function shapeOf(pts, hole) {
    var s = new T.Shape(), i;
    s.moveTo(pts[0][0], pts[0][1]);
    for (i = 1; i < pts.length; i++) { s.lineTo(pts[i][0], pts[i][1]); }
    s.lineTo(pts[0][0], pts[0][1]);
    if (hole) { var h = new T.Path(); h.moveTo(hole[0][0], hole[0][1]); for (i = hole.length - 1; i >= 0; i--) { h.lineTo(hole[i][0], hole[i][1]); } s.holes.push(h); }
    return s;
  }
  function below(pts, lv) {                         /* the polygon cut at a level: what lies under it */
    var out = [], i, a, b, n = pts.length;
    for (i = 0; i < n; i++) {
      a = pts[i]; b = pts[(i + 1) % n];
      if (a[1] <= lv) { out.push(a); }
      if ((a[1] < lv) !== (b[1] < lv)) { var t = (lv - a[1]) / (b[1] - a[1]); out.push([a[0] + (b[0] - a[0]) * t, lv]); }
    }
    return out;
  }
  define('tank_prism', function (k, p) {
    var s = p.size || [20, 12, 14], L = s[0], hy = s[1] / 2, hz = s[2] / 2, c = num(p.chamfer, Math.min(hy, hz) * 0.3), self = k.cur;
    var layers = p.layers || LAYERS[p.kind || 'membrane'] || LAYERS.membrane;
    var cut = p.cut === undefined ? 'end' : p.cut, clip = null;
    if (cut === 'end') { clip = [k.clip([-1, 0, 0], 0)]; } else if (cut === 'front' || cut === true) { clip = [k.clip([0, 0, -1], 0)]; }
    var ex = clip ? { clip: clip } : null, hullT = num(p.hull, 0.2), off = 0, i;
    function extr(outer, inner, m, len) {
      var g = new T.ExtrudeGeometry(shapeOf(outer, inner), { depth: len, bevelEnabled: false, curveSegments: 4 });
      g.rotateY(-Math.PI / 2); g.translate(len / 2, 0, 0);
      return k.add(g, m, 0, 0, 0);
    }
    function cap(outer, inner, m, x) {                   /* the layer's face where it is cut, or the tank's end */
      var g = new T.ShapeGeometry(shapeOf(outer, inner));
      g.rotateY(Math.PI / 2);
      return k.add(g, m, x, 0, 0, { cast: false });
    }
    var outer = octo(hy, hz, c), inner = octo(hy - hullT, hz - hullT, c - hullT * 0.414);
    var hm = M(k, p, 'steel', ex);
    extr(outer, inner, hm, L);
    cap(outer, null, k.mat('steel'), -L / 2);
    if (cut === 'end') { cap(outer, inner, k.mat('steel_dark'), 0.003); }
    off = hullT;
    k.anchor('label', [0, hy, 0]);
    layers.forEach(function (ly, li) {
      if (!(ly.t > 0)) { return; }
      if (ly.id) { k.sub(ly.id, { pick: true, name: ly.name || '' }); }
      var o = octo(hy - off, hz - off, c - off * 0.414), n2 = octo(hy - off - ly.t, hz - off - ly.t, c - (off + ly.t) * 0.414);
      var lenL = L - 2 * off, m = k.mat(ly.mat || 'insulation', ex);
      extr(o, n2, m, lenL);
      cap(o, n2, k.mat(ly.mat || 'insulation'), -lenL / 2);
      if (cut === 'end') { cap(o, n2, k.mat(ly.mat || 'insulation'), 0.004 + li * 0.0005); }
      k.anchor('label', [cut === 'end' ? 0 : -lenL / 4, hy - off - ly.t / 2, cut === 'end' ? hz * 0.4 : 0]);
      off += ly.t;
      k.cur = self;
    });
    if (p.fill > 0) {
      k.sub(subId(k, p, 'liquid'), { pick: true });
      var inn = octo(hy - off, hz - off, c - off * 0.414), lv = -(hy - off) + p.fill * 2 * (hy - off), poly = below(inn, lv), lenQ = L - 2 * off - 0.02;
      var col = p.liquid_color || '#5fb4ea';
      extr(poly, null, k.mat({ color: col, rough: 0.15, metal: 0 }, clip ? { opacity: 0.6, clip: clip } : { opacity: 0.6 }), lenQ).renderOrder = 2;
      if (cut === 'end') { cap(poly, null, k.mat({ color: mix(col, '#2a8fd6', 0.3), rough: 0.2, metal: 0 }, { opacity: 0.8, double: true }), 0.01).renderOrder = 3; }
      k.anchor('label', [cut === 'end' ? 0 : -L / 4, lv - (hy - off) * 0.3, 0]);
      k.cur = self;
    }
    if (clip) {
      var lp = [], j;
      for (j = 0; j < outer.length; j++) {
        var a = outer[j], b = outer[(j + 1) % outer.length];
        if (cut === 'end') { lp.push(0, a[1], a[0], 0, b[1], b[0]); }
      }
      if (lp.length) { k.lines(lp, '#2a3640'); }
    }
  });

  /* -------------------------------------------------------------------- piping */
  /* a pipe run through points (in the part's coordinates): straight legs, a ball at each bend. r (0.15); mat "pipe" |
     "gas" | "cold" | "steel"; flanges: "ends" or [point index]; bands: spacing of yellow ID bands (m); supports: the
     deck's height in the part's coordinates - a post and shoe under each level leg about every 3 m (a run on deck stands) */
  define('pipe', function (k, p) {
    var pts = p.path || [[0, 0, 0], [2, 0, 0]], r = num(p.r, 0.15), m = M(k, p, 'pipe'), fm = k.mat('flange'), i;
    k.run(pts, r, m, { seg: 20 });
    if (typeof p.supports === 'number') {
      var sy = p.supports, sm = k.mat('steel_mid');
      for (i = 0; i < pts.length - 1; i++) {
        var a0 = pts[i], b0 = pts[i + 1], hh = a0[1] - r - sy, hl = Math.sqrt((b0[0] - a0[0]) * (b0[0] - a0[0]) + (b0[2] - a0[2]) * (b0[2] - a0[2]));
        if (Math.abs(a0[1] - b0[1]) > 1e-3 || hh < 0.05 || hl < 0.3) { continue; }
        for (var j = 0, ns = Math.max(1, Math.round(hl / 3)); j < ns; j++) {
          var f0 = (j + 0.5) / ns, sx = a0[0] + (b0[0] - a0[0]) * f0, sz = a0[2] + (b0[2] - a0[2]) * f0;
          k.box(Math.max(0.08, r * 0.7), hh, Math.max(0.08, r * 0.7), sm, sx, sy + hh / 2, sz);
          k.box(Math.max(0.2, r * 2.2), 0.03, Math.max(0.2, r * 2.2), sm, sx, sy + 0.015, sz);
        }
      }
    }
    var fl = p.flanges === 'ends' ? [0, pts.length - 1] : (p.flanges || []);
    fl.forEach(function (ix) {
      var a = pts[ix], b = pts[ix === 0 ? 1 : ix - 1], dv = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], L0 = Math.sqrt(dv[0] * dv[0] + dv[1] * dv[1] + dv[2] * dv[2]) || 1;
      var e = 0.06 / L0;
      k.seg([a[0] - dv[0] * e * 0.2, a[1] - dv[1] * e * 0.2, a[2] - dv[2] * e * 0.2], [a[0] + dv[0] * e, a[1] + dv[1] * e, a[2] + dv[2] * e], r * 1.7, fm, { seg: 24 });
    });
    if (p.bands) {
      var bm = k.mat('yellow');
      for (i = 0; i < pts.length - 1; i++) {
        var a2 = pts[i], b2 = pts[i + 1], dx = b2[0] - a2[0], dy = b2[1] - a2[1], dz = b2[2] - a2[2], L1 = Math.sqrt(dx * dx + dy * dy + dz * dz), sN;
        for (sN = p.bands / 2; sN < L1 - 0.1; sN += p.bands) {
          var f0 = (sN - 0.06) / L1, f1 = (sN + 0.06) / L1;
          k.seg([a2[0] + dx * f0, a2[1] + dy * f0, a2[2] + dz * f0], [a2[0] + dx * f1, a2[1] + dy * f1, a2[2] + dz * f1], r + 0.008, bm, { seg: 20 });
        }
      }
    }
    if (p.end_cone) {                                   /* "it goes on" - a cone at the last point (IGF M02: to the engine room) */
      var e0 = pts[pts.length - 1], e1 = pts[pts.length - 2], dd = [e0[0] - e1[0], e0[1] - e1[1], e0[2] - e1[2]];
      var Ld = Math.sqrt(dd[0] * dd[0] + dd[1] * dd[1] + dd[2] * dd[2]) || 1, h = r * 5;
      k.cone([e0[0] + dd[0] / Ld * h, e0[1] + dd[1] / Ld * h, e0[2] + dd[2] / Ld * h], dd, r * 2.1, h, m);
    }
    var mid = pts[Math.floor((pts.length - 1) / 2)], nx = pts[Math.floor((pts.length - 1) / 2) + 1] || mid;
    k.anchor('label', [(mid[0] + nx[0]) / 2, (mid[1] + nx[1]) / 2 + r, (mid[2] + nx[2]) / 2]);
  });

  /* a double-walled gas pipe (IGF M01): the yellow inner pipe, the see-through outer pipe (drawn thicker than true so
     the annulus shows), spacers in the annulus, collars, supports, a bulkhead gland. Along x; at = its middle.
     len, r_in, r_out; collars [x]; spacers [x]; supports [x] down to base (y); glands [x]. State "<id>.cut": the front
     half of the outer pipe is sliced away; while cut, the sub-parts "inner", "annulus", "outer" are tapped and
     labelled alone - closed, a tap on any of them is the whole pipe. */
  define('pipe_dw', function (k, p) {
    var L = num(p.len, 8), ri = num(p.r_in, 0.26), ro = num(p.r_out, 0.42), self = k.cur, id = self.id;
    var pl = k.clip([0, 0, -1], ro + 0.1), clip = [pl], need = id + '.cut > 0.5';
    k.sub(subId(k, p, 'inner'), { pick: true, need: need });
    k.cyl('x', ri, L, k.mat(p.gas || 'gas'), 0, 0, 0, { seg: 28 });
    k.anchor('label', [-L * 0.4, 0, 0]);
    k.cur = self;
    k.sub(subId(k, p, 'outer'), { pick: true, need: need });
    var om = k.mat('glass', { opacity: 0.30, clip: clip });
    k.cyl('x', ro, L, om, 0, 0, 0, { open: true, seg: 48, order: 4, recv: false });
    var em = k.mat({ color: '#1b2733', rough: 0.6, metal: 0.2 }), edges = [k.cyl('x', 0.03, L, em, 0, ro, 0, { seg: 6, keep: true, order: 5 }),
      k.cyl('x', 0.03, L, em, 0, -ro, 0, { seg: 6, keep: true, order: 5 })];
    k.anchor('label', [L * 0.25, -ro, 0]);
    var outerPart = k.cur, axisP = null, axisD = null;
    outerPart.resolve = function (hit, ray) {      /* the inner half of the band between the walls is the annulus */
      if (!axisP) {
        var g = hit.object.parent || k.S.root; g.updateMatrixWorld(true);
        axisP = new T.Vector3(); axisD = new T.Vector3(1, 0, 0);
        axisP.setFromMatrixPosition(outerG.matrixWorld); axisD.transformDirection(outerG.matrixWorld);
      }
      var n = new T.Vector3().crossVectors(ray.ray.direction, axisD);
      if (n.lengthSq() > 1e-9) {
        n.normalize();
        if (Math.abs(n.dot(ray.ray.origin.clone().sub(axisP))) < (ri + ro) / 2) { return subId(k, p, 'annulus'); }
      }
      return outerPart.id;
    };
    var outerG = k.g;
    k.cur = self;
    var cm = k.mat('flange', { clip: clip }), list = (p.collars || []).map(function (x) { return [x, 0, 0]; });
    var cg = new T.CylinderGeometry(ro + 0.07, ro + 0.07, 0.22, 36, 1, true); cg.rotateZ(Math.PI / 2);
    if (list.length) { k.many(cg, cm, list); }
    (p.glands || []).forEach(function (x) {
      k.cyl('x', ro + 0.34, 0.14, k.mat({ color: '#5f6b76', rough: 0.5, metal: 0.6 }, { clip: clip }), x, 0, 0, { seg: 40, order: 4 });
      k.cyl('x', ro + 0.07, 0.42, cm, x, 0, 0, { seg: 36, open: true, order: 4 });
    });
    k.sub(subId(k, p, 'annulus'), { pick: true, need: need });
    var sp = [], rm = (ro + ri) / 2, j, a;
    (p.spacers || []).forEach(function (x, si) {
      for (j = 0; j < 3; j++) { a = j * (2 * Math.PI / 3) + (si % 2) * 0.5; sp.push({ at: [x, rm * Math.cos(a), rm * Math.sin(a)], rx: a }); }
    });
    if (sp.length) { k.many(new T.BoxGeometry(0.14, ro - ri + 0.02, 0.14), k.mat({ color: '#445059', rough: 0.6, metal: 0.3 }, { clip: clip }), sp); }
    k.anchor('label', [-L * 0.1, -rm, 0]);
    k.cur = self;
    if (p.supports) {
      var base = num(p.base, -ro - 2), h = -ro - 0.12 - base, sm = k.mat({ color: '#6f7b86', rough: 0.6, metal: 0.4 });
      k.many(new T.BoxGeometry(0.26, h, 0.26), sm, p.supports.map(function (x) { return [x, base + h / 2, 0]; }));
      k.many(new T.BoxGeometry(0.5, 0.14, 0.9), sm, p.supports.map(function (x) { return [x, -ro - 0.07, 0]; }));
    }
    k.anchor('label', [-L * 0.25, ro, 0]);
    k.state(id + '.cut', 0, function (v) {
      pl.set((ro + 0.1) * (1 - v));
      om.opacity = 0.30 + 0.28 * v;
      edges.forEach(function (e) { e.visible = v > 0.97; });
    });
  });

  /* a valve (IGF M01-M03): body, flanges, bonnet, stem and a handwheel - or, "actuator": true, a remote-operated valve's
     actuator on a yoke with its solenoid box. at = on the pipe axis; axis "x" | "z"; wheel "red" | "grey"; body (r 0.34,
     drawn for a pipe of r ~0.25 - scale it); state "<id>.shut" turns a grey wheel red */
  define('valve', function (k, p) {
    var z = p.axis === 'z', dark = k.mat('steel_dark'), mid = k.mat('steel_mid'), self = k.cur;
    if (p.kind === 'relief') {                          /* a relief valve (IGF M15): inlet below, outlet to the side, a bonnet */
      var bm = M(k, p, 'steel_mid'), lift = num(p.lift, 0.16);    /* and spring housing that lift ("<id>.open") */
      k.cyl('y', 0.18, 0.5, bm, 0, 0.25, 0, { seg: 24 });
      k.cyl('y', 0.26, 0.08, k.mat('flange'), 0, 0.02, 0, { seg: 28 });
      k.cyl(z ? 'z' : 'x', 0.13, 0.5, bm, z ? 0 : 0.3, 0.32, z ? 0.3 : 0, { seg: 20 });
      k.cyl(z ? 'z' : 'x', 0.2, 0.06, k.mat('flange'), z ? 0 : 0.56, 0.32, z ? 0.56 : 0, { seg: 24 });
      var top = k.push([0, 0, 0]);
      k.cyl('y', 0.16, 0.18, dark, 0, 0.6, 0, { seg: 24, keep: true });
      k.cyl('y', 0.11, 0.55, k.mat('red'), 0, 0.96, 0, { seg: 20, keep: true });
      k.cyl('y', 0.05, 0.12, dark, 0, 1.3, 0, { seg: 12, keep: true });
      k.pop();
      k.anchor('label', [0, 1.36, 0]);
      k.state(self.id + '.open', 0, function (v) { top.position.y = lift * v; });
      return;
    }
    var bg = new T.CylinderGeometry(0.34, 0.34, 0.9, 20); bg.rotateZ(Math.PI / 2); if (z) { bg.rotateY(Math.PI / 2); }
    k.add(bg, M(k, p, 'steel_dark'), 0, 0, 0);
    [-0.5, 0.5].forEach(function (o) {
      var fg = new T.CylinderGeometry(0.44, 0.44, 0.1, 24); fg.rotateZ(Math.PI / 2); if (z) { fg.rotateY(Math.PI / 2); }
      k.add(fg, mid, z ? 0 : o, 0, z ? o : 0);
    });
    k.cyl('y', 0.2, 0.55, dark, 0, 0.45, 0, { seg: 16 });
    if (p.actuator) {
      k.cyl('y', 0.11, 0.5, mid, 0, 0.95, 0, { seg: 12 });
      k.box(0.7, 0.06, 0.5, mid, 0, 1.22, 0);
      var act = k.mat({ color: '#9aa6b1', rough: 0.45, metal: 0.5 });
      k.cyl('y', 0.3, 0.7, act, 0, 1.6, 0, { seg: 28 });
      k.add(new T.SphereGeometry(0.3, 24, 8, 0, Math.PI * 2, 0, Math.PI / 2), act, 0, 1.95, 0);
      k.box(0.3, 0.34, 0.24, k.mat({ color: '#7c8893', rough: 0.55, metal: 0.45 }), 0.5, 1.45, 0);
      k.anchor('label', [0, 2.25, 0]);
      var a0 = act.color.clone(), ar = k.col(HAZARD);      /* shut: the actuator shows red, as a shut valve's wheel */
      k.state(self.id + '.shut', 0, function (v) { act.color.copy(a0).lerp(ar, v * 0.8); if (act.userData.c0) { act.userData.c0.copy(act.color); } });
    } else {
      k.cyl('y', 0.05, 0.75, mid, 0, 0.95, 0, { seg: 8 });
      var grey = p.wheel === 'grey', wm = k.mat(grey ? { color: '#8d98a3', rough: 0.5, metal: 0.55 } : 'red');
      k.ring('y', 0.34, 0.05, wm, 0, 1.3, 0, { seg: 24 });
      k.box(0.68, 0.05, 0.05, wm, 0, 1.3, 0); k.box(0.05, 0.05, 0.68, wm, 0, 1.3, 0);
      k.anchor('label', [0, 1.36, 0]);
      if (grey) {
        var g0 = wm.color.clone(), rc = k.col(HAZARD);
        k.state(self.id + '.shut', 0, function (v) { wm.color.copy(g0).lerp(rc, v); if (wm.userData.c0) { wm.userData.c0.copy(wm.color); } });
      }
    }
  });

  /* a flange pair with a gasket and a ring of bolts. at = on the pipe axis; axis "x" | "y" | "z"; r (the pipe's) */
  define('flange', function (k, p) {
    var r = num(p.r, 0.15), ax = p.axis || 'x', fm = M(k, p, 'flange'), n = num(p.bolts, 8), i, a, list = [];
    var t = Math.max(0.04, r * 0.35), R = r * 1.9;
    function at(o, u, v) { return ax === 'x' ? [o, u, v] : ax === 'y' ? [u, o, v] : [u, v, o]; }
    var q1 = at(-t * 0.55, 0, 0), q2 = at(t * 0.55, 0, 0);
    k.cyl(ax, R, t, fm, q1[0], q1[1], q1[2], { seg: 32 });
    k.cyl(ax, R, t, fm, q2[0], q2[1], q2[2], { seg: 32 });
    k.cyl(ax, R * 0.96, t * 0.12, k.mat('steel_black'), 0, 0, 0, { seg: 32 });
    for (i = 0; i < n; i++) { a = i * Math.PI * 2 / n; list.push(at(0, Math.cos(a) * R * 0.78, Math.sin(a) * R * 0.78)); }
    var bg = new T.CylinderGeometry(r * 0.13, r * 0.13, t * 2.9, 8);
    if (ax === 'x') { bg.rotateZ(Math.PI / 2); } else if (ax === 'z') { bg.rotateX(Math.PI / 2); }
    k.many(bg, k.mat('steel_dark'), list);
    var top = at(0, R, 0); k.anchor('label', top);
  });

  /* a coupling at a bunker connection (IGF M03): "dry" - a dry-disconnect coupling with its clamp collar and locking
     lever; "breakaway" - two halves joined at a break ring with shear bolts. at = on the pipe axis; axis "z" (default)
     or "x"; r (the pipe's, 0.11) */
  define('coupling', function (k, p) {
    var f = num(p.r, 0.11) / 0.11, xax = p.axis === 'x', dark = k.mat('steel_dark'), fl = k.mat('flange');
    k.push([0, 0, 0], xax ? 90 : 0, f);
    if (p.kind === 'breakaway') {
      var bm = M(k, p, null);
      if (!p.mat && !p.color) { bm = k.mat({ color: '#a2adb7', rough: 0.4, metal: 0.65 }); }
      k.cyl('z', 0.17, 0.5, bm, 0, 0, 0, { seg: 28 });
      k.cyl('z', 0.19, 0.08, k.mat({ color: '#3b444d', rough: 0.55, metal: 0.5 }), 0, 0, 0, { seg: 32 });
      k.cyl('z', 0.215, 0.05, fl, 0, 0, -0.25, { seg: 32 }); k.cyl('z', 0.215, 0.05, fl, 0, 0, 0.25, { seg: 32 });
      var i, a, list = [];
      for (i = 0; i < 4; i++) { a = i * Math.PI / 2 + Math.PI / 4; list.push([Math.cos(a) * 0.19, Math.sin(a) * 0.19, 0]); }
      var g = new T.CylinderGeometry(0.016, 0.016, 0.16, 8); g.rotateX(Math.PI / 2);
      k.many(g, dark, list);
      k.anchor('label', [0, 0.19, 0]);
    } else {
      var dm = M(k, p, null);
      if (!p.mat && !p.color) { dm = k.mat({ color: '#7f8c98', rough: 0.4, metal: 0.7 }); }
      k.cyl('z', 0.165, 0.58, dm, 0, 0, 0, { seg: 28 });
      k.cyl('z', 0.225, 0.13, k.mat({ color: '#5b6670', rough: 0.45, metal: 0.65 }), 0, 0, 0.02, { seg: 32 });
      k.cyl('z', 0.2, 0.05, fl, 0, 0, 0.3, { seg: 32 });
      k.box(0.06, 0.2, 0.1, dark, 0, 0.3, 0.02);
      k.ball(0.05, dark, 0, 0.42, 0.02);
      k.box(0.1, 0.12, 0.08, dark, 0.22, 0.02, 0.02);
      k.anchor('label', [0, 0.45, 0.02]);
    }
    k.pop();
  });

  /* a hose through points (a bunker hose over the side): r (0.13); an end flange */
  define('hose', function (k, p) {
    var pts = p.path || [[0, 0, 0], [0, 0, 1], [0, -1, 1.3]], r = num(p.r, 0.13);
    k.tube(pts, r, M(k, p, 'rubber'), { seg: 14 });
    var a = pts[pts.length - 1], b = pts[pts.length - 2], dv = [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
    var L0 = Math.sqrt(dv[0] * dv[0] + dv[1] * dv[1] + dv[2] * dv[2]) || 1, e = 0.03 / L0;
    k.seg([a[0] - dv[0] * e, a[1] - dv[1] * e, a[2] - dv[2] * e], [a[0] + dv[0] * e, a[1] + dv[1] * e, a[2] + dv[2] * e], r * 1.55, k.mat('flange'), { seg: 28 });
    var m = pts[Math.floor(pts.length / 2)];
    k.anchor('label', [m[0], m[1] + r, m[2]]);
    k.anchor('end0', pts[0]); k.anchor('end1', a);          /* each end must meet a valve, a coupling or the deck (placement) */
  });

  /* a vent mast (IGF M07, M15): the mast, a hood at the outlet, flanges, yellow bands, stays. at = its foot; h (height
     above the foot), r (0.2) */
  define('vent_mast', function (k, p) {
    var h = num(p.h, 8), r = num(p.r, 0.2), m = M(k, p, 'pipe'), fm = k.mat('flange'), i;
    k.cyl('y', r, h, m, 0, h / 2, 0, { seg: 24 });
    k.cyl('y', r * 2.4, 0.14, fm, 0, 0.07, 0, { seg: 28 });
    for (i = 1; i < h / 3; i++) { k.cyl('y', r * 1.5, 0.06, fm, 0, i * 3, 0, { seg: 24 }); }
    k.cyl('y', r + 0.008, 0.25, k.mat('yellow'), 0, h * 0.35, 0, { seg: 24 });
    k.cyl('y', r * 1.2, 0.3, fm, 0, h + 0.15, 0, { seg: 24, open: false });
    k.add(new T.ConeGeometry(r * 2.2, r * 1.6, 24, 1, true), k.mat('steel_mid', { double: true }), 0, h + 0.55, 0);
    if (p.stays !== false) {
      var sm = k.mat('steel_dark'), R = h * 0.32;
      for (i = 0; i < 3; i++) { var a = i * Math.PI * 2 / 3 + 0.5; k.seg([0, h * 0.62, 0], [Math.cos(a) * R, 0.02, Math.sin(a) * R], 0.018, sm, { seg: 6 }); }
    }
    k.anchor('label', [0, h + 0.7, 0]);
  });

  /* -------------------------------------------------------------------- equipment */
  /* a horizontal vessel on two legs (a vaporiser, a heater; IGF M01): at = the axis's centre (along x); r, len; base
     (the floor's y, -r - 0.5) */
  define('vessel', function (k, p) {
    var r = num(p.r, 0.85), L = num(p.len, 3.4), base = num(p.base, -r - 0.5), fm = k.mat('steel_mid'), m = M(k, p, null);
    if (!p.mat && !p.color) { m = k.mat({ color: '#b8c3cc', rough: 0.38, metal: 0.55 }); }
    k.cyl('x', r, L, m, 0, 0, 0, { seg: 40 });
    k.cyl('x', r * 1.12, 0.14, fm, -L / 2, 0, 0, { seg: 40 }); k.cyl('x', r * 1.12, 0.14, fm, L / 2, 0, 0, { seg: 40 });
    var g = new T.SphereGeometry(r, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2); g.scale(1, 0.45, 1);
    var g2 = g.clone(); g.rotateZ(Math.PI / 2); g2.rotateZ(-Math.PI / 2);
    k.add(g, m, -L / 2 - 0.07, 0, 0); k.add(g2, m, L / 2 + 0.07, 0, 0);
    var lh = -r * 0.6 - base, dark = k.mat('steel_dark');
    k.box(0.4, lh, r * 1.6, dark, -L * 0.27, base + lh / 2, 0); k.box(0.4, lh, r * 1.6, dark, L * 0.27, base + lh / 2, 0);
    k.anchor('label', [0, r, 0]);
  });

  /* a cabinet (a gas valve unit, a control panel; IGF M01): size [w, h, d], at = the base's centre, its door facing +z;
     band: true an amber band near the top; screen: true a small display */
  define('cabinet', function (k, p) {
    var s = p.size || [1.6, 2.2, 1], W = s[0], H = s[1], D = s[2], m = M(k, p, 'cabinet');
    k.box(W, H, D, m, 0, H / 2, 0);
    if (p.band !== false) { k.box(W + 0.02, Math.min(0.3, H * 0.06), D + 0.02, k.mat('amber'), 0, H * 0.86, 0, { cast: false }); }
    k.box(W * 0.8, H * 0.55, 0.04, k.mat('panel'), 0, H * 0.43, D / 2 + 0.02, { cast: false });
    if (p.screen) { k.box(W * 0.3, W * 0.22, 0.04, k.mat('screen'), 0, H * 0.72, D / 2 + 0.03, { cast: false }); }
    k.anchor('label', [0, H, 0]);
  });

  /* a dual-fuel engine (IGF M01, M05, M09): foundation, crankcase, sump, flywheel housing, cylinder head covers, charge
     air receiver, turbocharger and its exhaust. at = the foundation's underside, centre; n cylinders (6); exhaust: the
     height the exhaust pipe goes up to above the foundation (0 = none); gas_rail: true the gas valve block with an amber
     band on the +z side */
  define('engine', function (k, p) {
    var n = num(p.n, 6), L = 1.25 * n + 0.5, x0 = -L / 2, i, heads = [], tops = [];
    var blue = M(k, p, 'engine');
    k.box(L + 1.6, 0.7, 4.0, k.mat('foundation'), 0.2, 0.35, 0);
    k.box(L, 2.2, 2.6, blue, 0, 1.9, 0);
    k.box(L, 0.35, 2.7, k.mat('engine_dark'), 0, 0.85, 0);
    k.box(1.1, 2.3, 2.5, k.mat({ color: '#2a4a68', rough: 0.5, metal: 0.4 }), x0 - 0.5, 2.05, 0);
    for (i = 0; i < n; i++) { heads.push([x0 + 0.8 + i * 1.25, 3.5, 0]); tops.push([x0 + 0.8 + i * 1.25, 4.12, 0]); }
    k.many(new T.BoxGeometry(0.95, 0.95, 1.5), k.mat('cover'), heads);
    k.many(new T.BoxGeometry(0.55, 0.3, 0.7), k.mat({ color: '#8fa0ae', rough: 0.5, metal: 0.5 }), tops);
    k.cyl('x', 0.42, L - 0.6, k.mat({ color: '#b0bac3', rough: 0.4, metal: 0.6 }), 0, 2.7, -1.7, { seg: 24 });
    k.cyl('x', 0.65, 1.5, k.mat({ color: '#9aa6b0', rough: 0.4, metal: 0.6 }), L / 2 + 0.7, 3.5, -0.2, { seg: 28 });
    k.box(1.2, 1.7, 2.4, blue, L / 2 + 0.7, 1.25, 0);
    var ex = num(p.exhaust, 0);
    if (ex > 4.1) { k.cyl('y', 0.4, ex - 4.1, k.mat({ color: '#a7b0b8', rough: 0.5, metal: 0.4 }), L / 2 + 1.2, (4.1 + ex) / 2, -0.2, { seg: 24 }); }
    if (p.gas_rail) {
      k.box(1.2, 2.8, 1.7, k.mat({ color: '#cfd5db', rough: 0.45, metal: 0.25 }), L / 2 - 1.3, 3.5, 2.15);
      k.box(1.22, 0.3, 1.72, k.mat('amber'), L / 2 - 1.3, 2.6, 2.15, { cast: false });
    }
    k.anchor('label', [0, 4.3, 0]);
  });

  /* a pump with its motor on a base (at = the base's centre on the floor); size (the volute's radius, 0.4) */
  define('pump', function (k, p) {
    var r = num(p.r, 0.4), m = M(k, p, 'engine');
    k.box(r * 6, 0.15, r * 2.6, k.mat('foundation'), r * 1.5, 0.075, 0);
    k.cyl('z', r, r * 0.9, m, 0, r + 0.25, 0, { seg: 32 });
    k.cyl('y', r * 0.32, r * 1.2, k.mat('pipe'), 0, r * 2 + 0.25 + r * 0.3, 0, { seg: 20 });
    k.cyl('x', r * 0.22, r * 1.2, k.mat('steel_dark'), r * 1.0, r + 0.25, 0, { seg: 16 });
    k.cyl('x', r * 0.85, r * 2.4, k.mat({ color: '#4f6f8f', rough: 0.5, metal: 0.4 }), r * 2.8, r * 0.85 + 0.15, 0, { seg: 32 });
    k.anchor('label', [0, r * 2.8 + 0.25, 0]);
  });

  /* a stainless drip tray on insulating pads (IGF M03): size [w, d], at = the base's centre on the deck; wall height */
  define('drip_tray', function (k, p) {
    var s = p.size || [2.2, 3.6], W = s[0], D = s[1], wh = num(p.wall, 0.2), y0 = 0.07, t = 0.04, tm = M(k, p, 'stainless');
    var pads = [], ix, iz;
    for (ix = -1; ix <= 1; ix += 2) { for (iz = -1; iz <= 1; iz++) { pads.push([ix * (W / 2 - 0.3), y0 / 2, iz * (D / 2 - 0.4)]); } }
    k.many(new T.BoxGeometry(0.32, y0, 0.32), k.mat({ color: '#d9cdb0', rough: 0.9, metal: 0 }), pads);
    k.box(W, 0.03, D, tm, 0, y0 + 0.015, 0);
    k.box(W, wh, t, tm, 0, y0 + wh / 2, -D / 2 + t / 2); k.box(W, wh, t, tm, 0, y0 + wh / 2, D / 2 - t / 2);
    k.box(t, wh, D, tm, -W / 2 + t / 2, y0 + wh / 2, 0); k.box(t, wh, D, tm, W / 2 - t / 2, y0 + wh / 2, 0);
    k.cyl('z', 0.035, 0.16, tm, W * 0.3, y0 + 0.07, D / 2 + 0.04, { seg: 10 });
    k.anchor('label', [-W * 0.25, y0 + wh, D * 0.2]);
  });

  /* an emergency shutdown push button (IGF M03): a red mushroom in a yellow housing on a post; at = its foot; facing +z */
  define('esd_button', function (k, p) {
    var h = num(p.h, 1.24), dark = k.mat('steel_dark'), yel = k.mat('yellow'), red = k.mat('red');
    k.box(0.34, 0.03, 0.34, dark, 0, 0.015, 0);
    k.cyl('y', 0.045, h - 0.14, yel, 0, (h - 0.14) / 2, 0, { seg: 16 });
    k.box(0.3, 0.26, 0.17, yel, 0, h, 0);
    k.cyl('z', 0.115, 0.04, dark, 0, h, 0.1, { seg: 24 });
    k.cyl('z', 0.085, 0.07, red, 0, h, 0.14, { seg: 24 });
    k.add(new T.SphereGeometry(0.085, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2), red, 0, h, 0.175, { rx: Math.PI / 2 });
    k.anchor('label', [0, h + 0.16, 0]);
  });

  /* a gas detector head (IGF M09): base plate, yellow body, cap and a lamp that lights in alarm ("<id>.alarm" 0..1,
     amber at half, red at 1). at = where it is fixed; face "down" (on a deckhead, default) or "up" */
  define('detector', function (k, p) {
    var s = p.face === 'up' ? 1 : -1, self = k.cur;
    k.cyl('y', 0.11, 0.03, k.mat('steel_dark'), 0, s * 0.015, 0, { seg: 20 });
    k.cyl('y', 0.07, 0.2, k.mat('yellow'), 0, s * 0.13, 0, { seg: 20 });
    k.cyl('y', 0.085, 0.05, k.mat('steel_black'), 0, s * 0.255, 0, { seg: 20 });
    var lm = k.basic('#3a2a20', 1, { toneMapped: false });
    k.ball(0.045, lm, 0.09, s * 0.16, 0.0, { seg: 12, cast: false });
    var off = k.col('#3a2a20'), amb = new T.Color('#ffb020'), red = new T.Color('#ff3030');
    k.state(self.id + '.alarm', 0, function (v) {
      var c = v < 0.5 ? off.clone().lerp(amb, v * 2) : amb.clone().lerp(red, (v - 0.5) * 2);
      lm.color.copy(c); lm.userData.c0 = c.clone();
    });
    k.anchor('label', [0, s * 0.3, 0]);
  });

  /* a person for scale (1.8 m): at = between the feet, facing +z; h; wear "helmet" */
  define('person', function (k, p) {
    var f = num(p.h, 1.8) / 1.8, o = M(k, p, 'overall'), skin = k.mat('skin');
    k.push([0, 0, 0], 0, f);
    k.box(0.15, 0.85, 0.18, o, -0.1, 0.425, 0); k.box(0.15, 0.85, 0.18, o, 0.1, 0.425, 0);
    k.box(0.44, 0.62, 0.26, o, 0, 1.16, 0);
    k.box(0.11, 0.6, 0.12, o, -0.29, 1.12, 0); k.box(0.11, 0.6, 0.12, o, 0.29, 1.12, 0);
    k.ball(0.115, skin, 0, 1.6, 0, { seg: 16 });
    if (p.wear !== 'none') { k.add(new T.SphereGeometry(0.13, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), k.mat('helmet'), 0, 1.63, 0); }
    k.pop();
    k.anchor('label', [0, 1.25 * f, 0]);                    /* in the chest: on the person from any side, never above the helmet */
  });

  /* an air intake with louvres (IGF M15): size [w, h, d], at = centre, louvres facing +z */
  define('air_intake', function (k, p) {
    var s = p.size || [1.6, 1.2, 0.5], W = s[0], H = s[1], D = s[2], m = M(k, p, 'steel'), list = [], y;
    k.box(W, H, D, m, 0, 0, 0);
    for (y = -H / 2 + 0.12; y < H / 2 - 0.05; y += 0.14) { list.push({ at: [0, y, D / 2 + 0.03], rx: -0.6 }); }
    k.many(new T.BoxGeometry(W * 0.9, 0.02, 0.12), k.mat('steel_dark'), list);
    k.anchor('label', [0, H / 2, 0]);
  });

  /* -------------------------------------------------------------------- measures */
  /* a measured line a -> b with arrow heads and end ticks (IGF M02), drawn over everything; text: its value, a tag on
     the line (the label comes by itself); tick: half a tick [x, y, z]; color (amber); white: true */
  define('dimension', function (k, p) {
    var a = v3(p.a), b = v3(p.b, [1, 0, 0]), dv = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    var len = Math.sqrt(dv[0] * dv[0] + dv[1] * dv[1] + dv[2] * dv[2]) || 1, r = num(p.r, Math.max(0.02, len * 0.02));
    var mt = k.basic(p.white ? '#ffffff' : (p.color || '#F5B52E'), 1, { transparent: true, depthTest: false });
    k.seg(a, b, r, mt, { order: 10, seg: 8 });
    var hh = Math.min(r * 5.5, len * 0.3);
    k.cone(a, [-dv[0], -dv[1], -dv[2]], hh * 0.42, hh, mt, { order: 10 });
    k.cone(b, dv, hh * 0.42, hh, mt, { order: 10 });
    var t = p.tick;
    if (t) {
      k.seg([a[0] - t[0], a[1] - t[1], a[2] - t[2]], [a[0] + t[0], a[1] + t[1], a[2] + t[2]], r * 0.8, mt, { order: 10, seg: 8 });
      k.seg([b[0] - t[0], b[1] - t[1], b[2] - t[2]], [b[0] + t[0], b[1] + t[1], b[2] + t[2]], r * 0.8, mt, { order: 10, seg: 8 });
    }
    var mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], self = k.cur, g = k.g;
    if (p.text) { k.label({ text: p.text, at: mid, tag: true, ox: num(p.ox, 0), oy: num(p.oy, 0), tone: p.white ? 'white' : '', when: self.id + '.on' }); }
    k.anchor('label', mid);
    k.state(self.id + '.on', 1, function (v) { g.visible = v > 0.5; });   /* shown and hidden with what it measures */
  });

  /* where a thing must stay (IGF M02): a dashed amber box min -> max and faint planes on the faces named in planes,
     {"z-": 0.07, "z+": 0.07, "y-": 0.16} */
  define('limit_box', function (k, p) {
    var a = v3(p.min), b = v3(p.max, [1, 1, 1]), col = p.color || AMBER;
    k.lines(k.boxEdges(a[0], b[0], a[1], b[1], a[2], b[2]), col, { dash: num(p.dash, 0.7), opacity: 0.85, order: 6 });
    var cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2, cz = (a[2] + b[2]) / 2, W = b[0] - a[0], H = b[1] - a[1], D = b[2] - a[2];
    each(p.planes || {}, function (op, face) {
      var g;
      if (face.charAt(0) === 'z') { g = new T.PlaneGeometry(W, H); k.add(g, k.basic(col, op), cx, cy, face === 'z-' ? a[2] : b[2], { order: 2, noPick: true }); }
      else if (face.charAt(0) === 'x') { g = new T.PlaneGeometry(D, H); g.rotateY(Math.PI / 2); k.add(g, k.basic(col, op), face === 'x-' ? a[0] : b[0], cy, cz, { order: 2, noPick: true }); }
      else { g = new T.PlaneGeometry(W, D); g.rotateX(-Math.PI / 2); k.add(g, k.basic(col, op), cx, face === 'y-' ? a[1] : b[1], cz, { order: 2, noPick: true }); }
    });
    k.anchor('label', [cx, b[1], cz]);
  });

  /* a hazardous zone (IGF M07): a soft shell with a glowing rim - faint inside, brighter where it turns away - zone 0
     red, 1 amber, 2 yellow. shape "sphere" (r) | "capsule" (r, half: half its straight length, along axis "x"|"z") |
     "box" (size); floor: nothing below this world height (the deck); "<id>.on" fades it in (starts 1 unless set) */
  define('zone', function (k, p) {
    var lvl = num(p.level, 1), c = new T.Color(p.color || ZONE[lvl] || ZONE[1]), self = k.cur;
    var pr = lvl === 0 ? [0.12, 0.6, 2.0] : lvl === 1 ? [0.05, 0.5, 2.6] : [0.022, 0.4, 2.8];
    if (p.base != null) { pr[0] = p.base; }             /* a flat fill (a box zone, a lamp's halo) */
    if (p.rim != null) { pr[1] = p.rim; }
    var u = { uColor: { value: new T.Vector3(c.r, c.g, c.b) }, uBase: { value: pr[0] }, uRim: { value: pr[1] }, uPow: { value: pr[2] },
      uFloor: { value: p.floor != null ? p.floor : -1e9 }, uOn: { value: 1 } };
    var m = new T.ShaderMaterial({
      transparent: true, depthWrite: false, depthTest: true, side: T.DoubleSide, uniforms: u,
      vertexShader: 'varying vec3 vN; varying vec3 vV; varying float vY;\n' +
        'void main(){ vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.0);\n' +
        '  vV = normalize(-mv.xyz); vY = (modelMatrix * vec4(position, 1.0)).y; gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform vec3 uColor; uniform float uBase; uniform float uRim; uniform float uPow; uniform float uFloor; uniform float uOn;\n' +
        'varying vec3 vN; varying vec3 vV; varying float vY;\n' +
        'void main(){ if (vY < uFloor) { discard; }\n' +
        '  float f = 1.0 - abs(dot(normalize(vN), normalize(vV))); f = pow(clamp(f, 0.0, 1.0), uPow);\n' +
        '  gl_FragColor = vec4(uColor, (uBase + uRim * f) * uOn); }'
    });
    k.reg(m);
    m.userData.glow = function (a) { u.uBase.value = pr[0] + a * 0.08; u.uRim.value = pr[1] + a * 0.3; };
    var g, shape = p.shape || 'sphere', r = num(p.r, 1.5);
    if (shape === 'box') { var s = p.size || [2, 2, 2]; g = new T.BoxGeometry(s[0], s[1], s[2]); }
    else {
      g = new T.SphereGeometry(r, 40, 26);
      var half = shape === 'capsule' ? num(p.half, 1) : 0, ps = g.attributes.position, i;
      for (i = 0; i < ps.count; i++) { ps.setY(i, ps.getY(i) + (ps.getY(i) >= 0 ? half : -half)); }
      if (shape === 'capsule') { if (p.axis === 'x') { g.rotateZ(Math.PI / 2); } else if (p.axis !== 'y') { g.rotateX(Math.PI / 2); } }
      g.computeVertexNormals();
    }
    var zm = k.add(g, m, 0, 0, 0, { order: 11 + (2 - lvl), cast: false, recv: false, keep: true });
    k.state(self.id + '.on', 1, function (v) { u.uOn.value = v; zm.visible = v > 0.01; });
    k.anchor('label', [0, shape === 'box' ? (p.size || [2, 2, 2])[1] / 2 : r + (shape === 'capsule' && p.axis === 'y' ? num(p.half, 1) : 0), 0]);
  });

  /* -------------------------------------------------------------------- effects: gas and flow */
  /* a gas cloud of soft puffs (IGF M04, M05, M09) or a vent plume (M15). at = the leak (or the outlet).
     kind: "rise" - up in a column to "to" (the deckhead's height above the leak), then spreads under it;
           "sink" - falls to "to" (the floor, negative) and spreads over it; "spread" - mixes round the leak;
           "plume" - leaves an outlet upwards and the wind (wind [x, y, z]) carries it, looping.
     area [x0, z0, x1, z1] - where it spreads (round the leak, 3 m); n (puffs, 240); color; dur (seconds to settle, 4);
     "<id>.on" plays it from the leak. Drawn by the GPU, no allocation per frame; reduced motion shows the end. */
  /* the hand-made M04's colour for each fuel's cloud - one colour, one fuel, across the course */
  var FUEL = { natural_gas: '#f2c230', cold_methane: '#c4f1ff', propane: '#f0653a', methanol: '#a98bff', ammonia: '#74d66f',
               hydrogen: '#ff6fb5', vented: '#f2f8ff' };
  define('gas', function (k, p) {
    var self = k.cur, id = self.id, kind = p.kind || 'rise', grp = k.g;
    var col = new T.Color(p.color || FUEL[p.fuel] || (kind === 'plume' ? FUEL.vented : kind === 'sink' ? FUEL.cold_methane : FUEL.natural_gas));
    self.pick = false;
    if (kind === 'plume') { plume(k, p, id, col); return; }
    var N = num(p.n, 240), rnd = seeded(hashId(id)), to = num(p.to, kind === 'sink' ? -1.5 : 3), dur = num(p.dur, 4);
    var ar = p.area || [-3, -2, 3, 2], al = num(p.opacity, 0.3), s0 = num(p.size0, 0.3), s1 = num(p.size, 1.2);
    var pg0 = new T.PlaneGeometry(1, 1), cg = new T.InstancedBufferGeometry();
    cg.index = pg0.index; cg.setAttribute('position', pg0.getAttribute('position')); cg.setAttribute('uv', pg0.getAttribute('uv'));
    var aC = new T.InstancedBufferAttribute(new Float32Array(N * 3), 3), aA = new T.InstancedBufferAttribute(new Float32Array(N), 1),
      aS = new T.InstancedBufferAttribute(new Float32Array(N), 1);
    aC.setUsage(T.DynamicDrawUsage); aA.setUsage(T.DynamicDrawUsage); aS.setUsage(T.DynamicDrawUsage);
    cg.setAttribute('iCenter', aC); cg.setAttribute('iA', aA); cg.setAttribute('iSize', aS);
    cg.instanceCount = N;
    k.track(cg); k.track(pg0);
    var m = new T.ShaderMaterial({
      transparent: true, depthWrite: false, depthTest: true, side: T.DoubleSide,
      uniforms: { uColor: { value: new T.Vector3(col.r, col.g, col.b) } },
      vertexShader: 'attribute vec3 iCenter; attribute float iA; attribute float iSize; varying vec2 vUv; varying float vA;\n' +
        'void main(){ vUv = uv; vA = iA; vec4 mv = modelViewMatrix * vec4(iCenter, 1.0);\n  mv.xy += position.xy * iSize; gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform vec3 uColor; varying vec2 vUv; varying float vA;\n' +
        'void main(){ vec2 d = vUv - 0.5; float r2 = dot(d, d) * 4.0; float a = exp(-r2 * 3.2) * (1.0 - smoothstep(0.6, 1.0, r2));\n  gl_FragColor = vec4(uColor, vA * a); }'
    });
    k.S.mats.push(m);
    var mesh = new T.Mesh(cg, m);
    mesh.frustumCulled = false; mesh.renderOrder = 10; mesh.visible = false; mesh.userData.noPick = true; mesh.userData.keep = true;
    grp.add(mesh);
    /* each puff: when it leaves, where it goes through, where it ends */
    var kt = new Float32Array(N * 3), kp = new Float32Array(N * 9), i, u, tb, x2, z2, y2;
    function inA(x, lo, hi) { return clamp(x, lo, hi); }
    for (i = 0; i < N; i++) {
      u = (i + 0.5) / N; tb = dur * 0.45 * u;
      var th = rnd() * 6.283, rho = (0.15 + 0.85 * u) * (0.5 + 0.5 * rnd());
      x2 = inA((ar[0] + ar[2]) / 2 + Math.cos(th) * rho * (ar[2] - ar[0]) / 2, ar[0], ar[2]);
      z2 = inA((ar[1] + ar[3]) / 2 + Math.sin(th) * rho * (ar[3] - ar[1]) / 2, ar[1], ar[3]);
      var thick = (0.15 + 0.6 * u) * Math.pow(rnd(), 1.2) * Math.abs(to) * 0.35;
      if (kind === 'rise') { y2 = to - 0.15 - thick; }
      else if (kind === 'sink') { y2 = to + 0.08 + thick * 0.6; }
      else { y2 = (rnd() - 0.5) * 1.6 * rho; x2 = (rnd() - 0.5) * 2.4 * rho; z2 = (rnd() - 0.5) * 2.4 * rho; }
      kt[i * 3] = tb; kt[i * 3 + 1] = tb + dur * 0.3; kt[i * 3 + 2] = tb + dur * (0.45 + 0.35 * rho);
      kp[i * 9] = (rnd() - 0.5) * 0.06; kp[i * 9 + 1] = 0; kp[i * 9 + 2] = (rnd() - 0.5) * 0.06;
      if (kind === 'spread') { kp[i * 9 + 3] = x2 * 0.4; kp[i * 9 + 4] = y2 * 0.5 + 0.2; kp[i * 9 + 5] = z2 * 0.4; }
      else { kp[i * 9 + 3] = (rnd() - 0.5) * 0.6; kp[i * 9 + 4] = (kind === 'rise' ? to * 0.62 : to * 0.85); kp[i * 9 + 5] = (rnd() - 0.5) * 0.6; }
      kp[i * 9 + 6] = x2; kp[i * 9 + 7] = y2; kp[i * 9 + 8] = z2;
    }
    var vb = new T.Box3(), vp = new T.Vector3();                  /* where the cloud goes: placement() asks what holds it */
    for (i = 0; i < N * 3; i++) { vb.expandByPoint(vp.set(kp[i * 3], kp[i * 3 + 1], kp[i * 3 + 2])); }
    vb.min.x -= s1 * 0.4; vb.min.z -= s1 * 0.4; vb.max.x += s1 * 0.4; vb.max.z += s1 * 0.4; vb.max.y += s1 * 0.4;
    grp.updateMatrixWorld(true); self.vol = vb.applyMatrix4(grp.matrixWorld);
    var tEnd = dur * 1.3, ph = new Float32Array(N);
    for (i = 0; i < N; i++) { ph[i] = rnd() * 6.283; }
    /* delay: it starts that many seconds after "on"; until: it fades away then (1 s) - two clouds in turn tell what one
       fuel does over time (IGF M04: cold methane sinks, then warms past -110 °C and rises) */
    var delay = num(p.delay, 0), until = p.until != null ? p.until : null;
    function put(t0) {
      var t = t0 - delay, fade = until == null ? 1 : clamp(1 - (t0 - until), 0, 1);
      var c = aC.array, a = aA.array, s = aS.array, j, q, f, e, o;
      for (j = 0; j < N; j++) {
        q = j * 3; o = j * 9;
        if (t <= kt[q]) { a[j] = 0; s[j] = 0.01; c[q] = 0; c[q + 1] = 0; c[q + 2] = 0; continue; }
        if (t < kt[q + 1]) { f = (t - kt[q]) / (kt[q + 1] - kt[q]); e = f * f * (3 - 2 * f); c[q] = kp[o] + (kp[o + 3] - kp[o]) * e; c[q + 1] = kp[o + 1] + (kp[o + 4] - kp[o + 1]) * e; c[q + 2] = kp[o + 2] + (kp[o + 5] - kp[o + 2]) * e; }
        else if (t < kt[q + 2]) { f = (t - kt[q + 1]) / (kt[q + 2] - kt[q + 1]); e = 1 - (1 - f) * (1 - f); c[q] = kp[o + 3] + (kp[o + 6] - kp[o + 3]) * e; c[q + 1] = kp[o + 4] + (kp[o + 7] - kp[o + 4]) * e; c[q + 2] = kp[o + 5] + (kp[o + 8] - kp[o + 5]) * e; }
        else { c[q] = kp[o + 6]; c[q + 1] = kp[o + 7]; c[q + 2] = kp[o + 8]; }
        var tt = Math.min(t, tEnd);
        c[q] += Math.sin(tt * 1.9 + ph[j]) * 0.045; c[q + 2] += Math.cos(tt * 1.6 + ph[j] * 1.7) * 0.045; c[q + 1] += Math.sin(tt * 1.3 + ph[j] * 2.3) * 0.03;
        f = Math.min(1, (t - kt[q]) / 0.5); a[j] = al * f * f * (3 - 2 * f) * fade;
        f = Math.min(1, (t - kt[q]) / (kt[q + 2] - kt[q] + 0.001)); s[j] = s0 + (s1 - s0) * f * f * (3 - 2 * f);
      }
      aC.needsUpdate = true; aA.needsUpdate = true; aS.needsUpdate = true;
    }
    k.state(id + '.on', 0, function (v) { mesh.visible = v > 0.5; });
    k.anim(id, function (t, on) {
      if (!on) { mesh.visible = false; return false; }
      var end = until != null ? until + 1 : tEnd + delay;
      mesh.visible = true;
      put(reduce ? (until != null ? until + 1 : tEnd + delay) : t);
      return !reduce && t < end;
    });
    k.anchor('label', [0, kind === 'sink' ? 0.5 : to * 0.5, 0]);
  });
  function plume(k, p, id, col) {
    var NP = num(p.n, 110), g = new T.BufferGeometry(), seed = new Float32Array(NP * 3), pos = new Float32Array(NP * 3), i;
    for (i = 0; i < NP; i++) {
      seed[i * 3] = (i + 0.5) / NP;
      seed[i * 3 + 1] = Math.abs((Math.sin(i * 12.9898) * 43758.5453) % 1);
      seed[i * 3 + 2] = Math.abs((Math.sin(i * 78.233) * 24634.6345) % 1);
    }
    g.setAttribute('position', new T.BufferAttribute(pos, 3));
    g.setAttribute('aSeed', new T.BufferAttribute(seed, 3));
    k.track(g);
    var wv = v3(p.wind, [-1, 0, 0]), rise = num(p.to, 5);
    var u = { uTime: { value: 0 }, uScale: { value: 400 }, uWind: { value: new T.Vector3(wv[0], wv[1], wv[2]) }, uRise: { value: rise },
      uColor: { value: new T.Vector3(col.r, col.g, col.b) }, uAlpha: { value: num(p.opacity, 0.5) } };
    var grow = num(p.size, 1);                          /* size: puffs this many times larger; opacity: their strongest alpha */
    var m = new T.ShaderMaterial({
      transparent: true, depthWrite: false, depthTest: true, uniforms: u,
      vertexShader: 'attribute vec3 aSeed; uniform float uTime; uniform float uScale; uniform vec3 uWind; uniform float uRise; uniform float uAlpha; varying float vA;\n' +
        'void main(){ float a = fract(uTime * 0.15 + aSeed.x); vec3 p = vec3(0.0);\n' +
        '  p.y += uRise * (1.0 - (1.0 - a) * (1.0 - a)); p += uWind * (a * a * 8.0 + a * 0.4);\n' +
        '  p += (aSeed.yzy - 0.5) * (0.3 + 2.8 * a) * vec3(1.0, 0.6, 1.2); float sz = 0.7 + 4.4 * a;\n' +
        '  vA = smoothstep(0.0, 0.05, a) * pow(1.0 - a, 1.35) * uAlpha; vec4 mv = modelViewMatrix * vec4(p, 1.0);\n' +
        '  gl_PointSize = sz * uScale * projectionMatrix[1][1] / max(-mv.z, 0.1); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform vec3 uColor; varying float vA;\n' +
        'void main(){ vec2 c = gl_PointCoord - 0.5; float d = length(c) * 2.0; float f = 1.0 - smoothstep(0.0, 1.0, d);\n  gl_FragColor = vec4(uColor, vA * f); }'
    });
    k.S.mats.push(m);
    var pts = new T.Points(g, m);
    pts.frustumCulled = false; pts.renderOrder = 13; pts.visible = false; pts.userData.noPick = true;
    k.g.add(pts);
    k.state(id + '.on', 0, function (v) { pts.visible = v > 0.5; });
    k.anim(id, function (t, on) {
      if (!on) { pts.visible = false; return false; }
      pts.visible = true;
      u.uScale.value = (k.S.H || 400) * 0.5 * (k.S.r ? k.S.r.getPixelRatio() : 1) / 1.2 * grow;
      u.uTime.value = reduce ? 4.2 : t;
      return !reduce;
    });
    k.anchor('label', [0, rise * 0.6, 0]);
    var dw = [wv[0] * 8.4, wv[1] * 8.4, wv[2] * 8.4];
    k.g.updateMatrixWorld(true);
    k.cur.vol = new T.Box3(new T.Vector3(Math.min(0, dw[0]) - 1.5, 0, Math.min(0, dw[2]) - 1.5),
      new T.Vector3(Math.max(0, dw[0]) + 1.5, rise + Math.max(0, dw[1]) + 1, Math.max(0, dw[2]) + 1.5)).applyMatrix4(k.g.matrixWorld);
  }

  /* one arrow a -> b, a shaft and a head (the wind's way, IGF M15); color; r (the shaft's, 0.08); "<id>.on" shows it */
  define('arrow', function (k, p) {
    var a = v3(p.a), b = v3(p.b, [2, 0, 0]), r = num(p.r, 0.08), m = k.basic(p.color || '#ffffff', 1, { toneMapped: false });
    var dv = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], L = Math.sqrt(dv[0] * dv[0] + dv[1] * dv[1] + dv[2] * dv[2]) || 1, h = Math.min(r * 5, L * 0.4);
    var e = [b[0] - dv[0] / L * h, b[1] - dv[1] / L * h, b[2] - dv[2] / L * h], g = k.g, self = k.cur;
    k.seg(a, e, r, m, { seg: 12, cast: false });
    k.cone(b, dv, r * 2.6, h, m, { cast: false });
    k.anchor('label', [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + r * 3, (a[2] + b[2]) / 2]);
    k.state(self.id + '.on', p.on != null ? p.on : 1, function (v) { g.visible = v > 0.5; });
  });

  /* arrows that run along a path while "<id>.on" (gas, LNG, air): path; color; spacing (1.2 m); speed (m/s, 0.8); r */
  define('flow', function (k, p) {
    var pts = p.path || [[0, 0, 0], [3, 0, 0]], sp = num(p.spacing, 1.2), v = num(p.speed, 0.8), r = num(p.r, 0.12), self = k.cur, i;
    self.pick = !!p.id && p.pick === true;
    var segs = [], total = 0;
    for (i = 0; i < pts.length - 1; i++) {
      var a = pts[i], b = pts[i + 1], dv = new T.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), L = dv.length();
      segs.push({ a: a, d: dv.clone().normalize(), L: L, s: total }); total += L;
    }
    var n = Math.max(1, Math.floor(total / sp)), g = new T.ConeGeometry(r, r * 2.6, 14);
    /* "what": "liquid" (LNG, the brand's blue) or "gas" (the figure gas colour, as n2d draws it); else Amber, "moving now" */
    var fc = p.what === 'liquid' ? BLUE : p.what === 'gas' ? tok('--fig-gas', '#3FB8A0') : p.color || AMBER;
    var m = k.basic(fc, 1, { toneMapped: false });
    var im = new T.InstancedMesh(k.track(g), m, n), dm = new T.Object3D(), up = new T.Vector3(0, 1, 0);
    im.userData.noPick = true; im.visible = false; im.renderOrder = 9;
    k.g.add(im); k.S.disposeLater.push(im);
    var vb = new T.Box3();                                         /* where the arrows run: placement() reads it */
    pts.forEach(function (q0) { vb.expandByPoint(new T.Vector3(q0[0], q0[1], q0[2])); });
    k.g.updateMatrixWorld(true); self.vol = vb.expandByScalar(r * 1.5).applyMatrix4(k.g.matrixWorld);
    function place(t) {
      var j, s, q, sg;
      for (j = 0; j < n; j++) {
        s = ((j * sp + t * v) % total + total) % total;
        sg = segs[0];
        for (q = 0; q < segs.length; q++) { if (s >= segs[q].s) { sg = segs[q]; } }
        var o = s - sg.s;
        dm.position.set(sg.a[0] + sg.d.x * o, sg.a[1] + sg.d.y * o, sg.a[2] + sg.d.z * o);
        dm.quaternion.setFromUnitVectors(up, sg.d);
        dm.updateMatrix();
        im.setMatrixAt(j, dm.matrix);
      }
      im.instanceMatrix.needsUpdate = true;
    }
    place(0);
    k.state(self.id + '.on', 0, function (x) { im.visible = x > 0.5; });
    k.anim(self.id, function (t, on) {
      if (!on) { im.visible = false; return false; }
      im.visible = true; place(reduce ? 0 : t);
      return !reduce;
    });
    k.anchor('label', pts[Math.floor(pts.length / 2)]);
  });

  /* at once - kit3d.js is loaded at the end of the deck, before GBDeck.init reads GB_HOOKS - and again when the
     page is complete, for a figure written after this script */
  auto();
  if (d.readyState === 'loading') { d.addEventListener('DOMContentLoaded', auto); }
}(window, document));
