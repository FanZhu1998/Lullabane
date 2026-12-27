// What only one movement has: keys that sing, wheels that turn, water that remembers.
import { THREE, U } from './gfx.js';
import { v, clamp, lerp, damp, smooth, rnd, TAU, angd } from './mathx.js';
import { T } from './fx.js';
import { Blocks } from './blocks.js';
import { prop, join, cyl, box, musicBox } from './props.js';
const lay = (S, n) => S.L.layers.indexOf(n);
/** a floor that moves: registers with the ground */
const deck = (S, o) => {
  const f = { t: 'r', yaw: 0, c: 1, s: 0, dyn: true, ...o };
  if (f.yaw) {
    f.c = Math.cos(f.yaw);
    f.s = Math.sin(f.yaw);
  }
  S.ground.dyn.push(f);
  return f;
};
function cog(r, th, n, layer) {
  // toothed wheel you can stand on
  const s = new THREE.Shape();
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU,
      d = TAU / n;
    [
      [-0.3, r * 0.93],
      [-0.2, r * 1.06],
      [0.2, r * 1.06],
      [0.3, r * 0.93],
    ].forEach(([k, q], j) => {
      const x = Math.sin(a + k * d) * q,
        y = Math.cos(a + k * d) * q;
      i + j === 0 ? s.moveTo(x, y) : s.lineTo(x, y);
    });
  }
  s.closePath();
  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * TAU + 0.3,
      h = new THREE.Path();
    h.absellipse(Math.sin(a) * r * 0.55, Math.cos(a) * r * 0.55, r * 0.15, r * 0.15, 0, TAU, true);
    s.holes.push(h);
  }
  const g = new THREE.ExtrudeGeometry(s, {
    depth: th,
    bevelEnabled: true,
    bevelSize: 0.05,
    bevelThickness: 0.05,
    bevelSegments: 1,
    curveSegments: 14,
  });
  g.rotateX(Math.PI / 2);
  const L = [
    [g, [1, 0.92, 0.8]],
    [cyl(r * 0.24, r * 0.2, 0.1, 0, 0, 0, 20), [0.85, 0.7, 0.5]],
  ];
  for (const q of [0.8, 0.34]) {
    const t = new THREE.TorusGeometry(r * q, 0.045, 6, 40);
    t.rotateX(Math.PI / 2);
    t.translate(0, 0.03, 0);
    L.push([t, [1.2, 1.05, 0.8]]);
  }
  return prop(join(L), { alb: [1, 0.92, 0.78], lay: layer, uv: 0.5, metal: 0.35, rough: 0.5 });
}
const CONTOUR = [4, 2, 5, 4, 2, 4, 2, 0, 2, 3, 4, 6, 5, 4, 2, 5, 4, 2, 1, 3, 2, 4, 7, 9];
function house(S) {
  const G = S.G,
    L = S.L,
    K = L.keys,
    B = new Blocks(S.grp, 96),
    iv = lay(S, 'porcelain'),
    pn = lay(S, 'panel'),
    keys = [],
    gone = new Set([7, 8, 15, 20]),
    sour = new Set([11, 12, 18]);
  for (let i = 0; i < K.n; i++) {
    const z = K.z + (i + 0.5) * K.p;
    if (gone.has(i)) continue;
    const s = sour.has(i),
      k = { i, z, y: K.y, v: 0, d: 0, sour: s, t: 0, gl: 0 };
    k.b = B.add({ p: [0, k.y - 0.22, z], h: [2.25, 0.22, K.p * 0.485], lay: iv, tint: s ? [0.42, 0.36, 0.34] : [1.05, 1, 0.9], uv: 0.16, glow: 0 });
    k.f = deck(S, {
      x: 0,
      z,
      y: k.y,
      hx: 2.25,
      hz: K.p * 0.5,
      w: 'wood',
      touch: (h, dt) => {
        k.on = 0.12;
        if (!k.dn) {
          k.dn = true;
          G.au.box(CONTOUR[i % 24], s ? 0.18 : 0.55, 62);
          if (s) G.au.play('claw', { vol: 0.25, rate: 0.7 });
          k.gl = 1;
          k.v = -1.6;
          G.fx.add({ ty: T.NOTE, p: [rnd(-1, 1), k.y + 0.5, z], v: [0, 1.8, 0], l: 0.9, s: 0.22, c: [2, 1.5, 0.8] });
        }
        if (s && !k.fall) {
          k.t += dt;
          if (k.t > 0.42) {
            k.fall = 0.001;
            G.au.play('porc', { vol: 0.5, rate: 0.7 });
          }
        }
      },
    });
    keys.push(k);
  }
  [0, 1, 3, 4, 5, 7, 8, 10, 11, 12, 14, 15, 17, 18, 19, 21, 22].forEach(i => {
    if (gone.has(i) && gone.has(i + 1)) return;
    const z = K.z + (i + 1) * K.p;
    B.add({ p: [-1.25, K.y + 0.13, z], h: [1.0, 0.17, 0.27], lay: pn, tint: [0.55, 0.5, 0.5], uv: 0.4 });
    deck(S, { x: -1.25, z, y: K.y + 0.3, hx: 1.0, hz: 0.27, w: 'wood' });
  });
  const gears = L.gears.map(g => {
    const m = cog(g.r, 0.34, 18, lay(S, 'brass'));
    m.position.set(g.x, g.y, g.z);
    S.grp.add(m);
    const e = { ...g, m, a: 0 };
    deck(S, {
      t: 'd',
      x: g.x,
      z: g.z,
      y: g.y + 0.02,
      r: g.r * 1.0,
      w: 'step',
      touch: (h, dt) => {
        const a = e.w * dt,
          c = Math.cos(a),
          s = Math.sin(a),
          x = h.p[0] - g.x,
          z = h.p[2] - g.z;
        h.p[0] = g.x + x * c + z * s;
        h.p[2] = g.z - x * s + z * c;
        h.yaw += a;
      },
    });
    return e;
  });
  // the pendulum between the second wheel and the third
  const pz = (gears[1].z + gears[2].z) / 2,
    py = gears[1].y + 1.0,
    H = 13,
    pm = prop(
      join([
        [cyl(0.05, 0.05, H - 0.6, 0, -H + 0.6, 0, 8), [1, 0.85, 0.6]],
        [
          (() => {
            const g = new THREE.SphereGeometry(0.85, 20, 12);
            g.scale(1, 1, 0.3);
            g.translate(0, -H, 0);
            return g;
          })(),
          [1.1, 0.95, 0.7],
        ],
        [
          (() => {
            const g = new THREE.TorusGeometry(0.92, 0.07, 6, 30);
            g.translate(0, -H, 0);
            return g;
          })(),
          [0.7, 0.6, 0.5],
        ],
      ]),
      { alb: [0.75, 0.52, 0.26], metal: 0.9, rough: 0.3 },
    );
  pm.position.set(0.5, py + H, pz);
  S.grp.add(pm);
  // the great cylinder behind the comb
  const C = L.cyl,
    cg = new THREE.CylinderGeometry(C.r, C.r, C.l, 44, 1, true);
  cg.rotateZ(Math.PI / 2);
  const pins = [[cg, [1, 0.85, 0.62]]];
  for (const s of [-1, 1]) {
    const e = new THREE.TorusGeometry(C.r, 0.35, 8, 44);
    e.rotateY(Math.PI / 2);
    e.translate((s * C.l) / 2, 0, 0);
    pins.push([e, [1.2, 1, 0.75]]);
  }
  for (let i = 0; i < 150; i++) {
    const p = new THREE.ConeGeometry(0.13, 0.75, 5);
    p.translate(0, C.r + 0.3, 0);
    p.rotateX(i * 2.39996 * 1.7);
    p.translate((((Math.floor(i * 7.31) % 29) - 14) * C.l) / 30, 0, 0);
    pins.push([p, [1.5, 1.35, 1.1]]);
  }
  const cy = prop(join(pins), { alb: [0.85, 0.62, 0.32], metal: 0.8, rough: 0.36, lay: lay(S, 'brass'), uv: 7 });
  cy.position.set(C.x, C.y, C.z);
  S.grp.add(cy);
  let ph = 0;
  return {
    begin(ck) {
      for (const k of keys) {
        k.fall = 0;
        k.t = 0;
        k.f.off = false;
      }
    },
    update(dt) {
      const t = S.time,
        near = Math.abs(G.hero.p[2] - (K.z + 12)) < 45;
      if (near)
        for (const k of keys) {
          k.on = (k.on || 0) - dt;
          if (k.on < 0) k.dn = false;
          const to = k.dn ? -0.12 : 0;
          k.v += ((to - k.d) * 190 - k.v * 16) * dt;
          k.d += k.v * dt;
          k.gl = Math.max(0, k.gl - dt * 1.6);
          if (k.fall) {
            k.fall += dt;
            if (k.fall > 0.15) {
              k.f.off = true;
              k.y -= dt * 9 * k.fall;
            }
            if (k.fall > 4) {
              k.fall = 0;
              k.t = 0;
              k.y = K.y;
              k.f.off = false;
            }
          }
          const y = k.y + k.d + (k.sour && k.t > 0 && !k.f.off ? rnd(-0.02, 0.02) : 0);
          k.f.y = y;
          B.set(k.b, { p: [0, y - 0.22, k.z], glow: k.gl * 0.9, roll: k.f.off ? k.fall * 0.5 : 0 });
        }
      B.flush();
      for (const g of gears) {
        g.a += g.w * dt;
        g.m.rotation.y = g.a;
      }
      const a = Math.sin(t * 1.55) * 0.52;
      pm.rotation.z = a;
      const bx = pm.position.x + Math.sin(a) * H,
        by = pm.position.y - Math.cos(a) * H,
        h = G.hero;
      if (Math.abs(h.p[2] - pz) < 0.75 && Math.abs(h.p[0] - bx) < 1.15 && Math.abs(h.p[1] + 1 - by) < 1.7 && G.state === 'play')
        h.struck(1, [bx - Math.sign(Math.cos(t * 1.55)) * 2, 0, pz], { kb: 1.1 });
      const s = Math.sign(a);
      if (s !== ph) {
        ph = s;
        if (Math.abs(h.p[2] - pz) < 18) G.au.play('gust', { at: [bx, by, pz], vol: 0.45, rate: 1.3 });
      }
      cy.rotation.x += dt * (G.bossE ? 0.16 : 0.06);
    },
    dispose() {
      S.ground.dyn.length = 0;
    },
  };
}
/** an organ pipe one can stand on: reeded, with a blind arcade under a rolled lip, and a rosette of brass let into its cap */
function organPipe(r, h, layer) {
  const L = [],
    pw = [1, 1, 1],
    br = [1.75, 1.1, 0.5],
    dk = [0.1, 0.11, 0.13],
    cap = [0.8, 0.84, 0.9],
    q = 1.1; // texture runs in metres
  const turn = (P, c, n = 40) => {
    const g = new THREE.LatheGeometry(
        P.map(a => new THREE.Vector2(a[0] * r, a[1])),
        n,
      ),
      t = g.attributes.uv,
      y = g.attributes.position;
    for (let i = 0; i < t.count; i++)
      t.setXY(
        i,
        (t.getX(i) * TAU * r * q) / 1.1,
        Math.hypot(y.getX(i), y.getZ(i)) < r * 0.97 && y.getY(i) > -0.01 ? Math.hypot(y.getX(i), y.getZ(i)) * q : y.getY(i) * q,
      );
    L.push([g, c]);
  };
  turn(
    [
      [0.5, -h - 2],
      [0.92, -h - 0.7],
      [0.95, -h - 0.6],
      [0.95, -1.36],
    ],
    pw,
  );
  turn(
    [
      [0.95, -1.37],
      [1.0, -1.33],
      [1.02, -1.27],
      [1.0, -1.21],
      [0.95, -1.17],
    ],
    br,
  );
  turn(
    [
      [0.95, -1.18],
      [0.95, -0.6],
    ],
    pw,
  );
  turn(
    [
      [0.95, -0.61],
      [1.0, -0.58],
      [1.01, -0.53],
      [0.98, -0.49],
    ],
    br,
  );
  turn(
    [
      [0.98, -0.5],
      [1.04, -0.44],
      [1.11, -0.36],
      [1.14, -0.26],
      [1.14, -0.14],
      [1.115, -0.075],
      [1.09, -0.06],
    ],
    pw,
  );
  turn(
    [
      [1.09, -0.062],
      [1.095, -0.03],
      [1.07, -0.004],
      [1.03, 0],
    ],
    br,
  );
  {
    const g = new THREE.CircleGeometry(r * 1.035, 40);
    g.rotateX(-Math.PI / 2);
    const t = g.attributes.uv;
    for (let i = 0; i < t.count; i++) t.setXY(i, t.getX(i) * r * 2 * q, t.getY(i) * r * 2 * q);
    L.push([g, cap]);
  }
  const flat = (g, y, c) => {
    g.rotateX(-Math.PI / 2);
    g.translate(0, y, 0);
    L.push([g, c]);
  };
  for (const [a, b] of [
    [0.86, 0.895],
    [0.4, 0.425],
    [0.1, 0.135],
  ])
    flat(new THREE.RingGeometry(r * a, r * b, 40), 0.004, br);
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * TAU,
      s = new THREE.Shape(),
      X = (d, w) => [Math.cos(a) * d * r - Math.sin(a) * w * r, Math.sin(a) * d * r + Math.cos(a) * w * r];
    s.moveTo(...X(0.44, 0));
    s.quadraticCurveTo(...X(0.6, 0.17), ...X(0.83, 0));
    s.quadraticCurveTo(...X(0.6, -0.17), ...X(0.44, 0));
    const o = new THREE.Path();
    o.moveTo(...X(0.5, 0));
    o.quadraticCurveTo(...X(0.61, 0.115), ...X(0.77, 0));
    o.quadraticCurveTo(...X(0.61, -0.115), ...X(0.5, 0));
    s.holes.push(o);
    flat(new THREE.ShapeGeometry(s, 8), 0.004, br);
  }
  const N = 14,
    w = ((r * TAU) / N) * 0.33,
    on = (x, y, a, d) => {
      const b = a + x / r;
      return new THREE.Vector3(Math.sin(b) * (r * 0.95 + d), y, Math.cos(b) * (r * 0.95 + d));
    };
  for (let i = 0; i < N; i++) {
    const a = ((i + 0.5) / N) * TAU,
      P = [
        [-1, -1.13],
        [-1, -0.98],
        [-1, -0.86],
        [-0.84, -0.77],
        [-0.46, -0.7],
        [0, -0.655],
        [0.46, -0.7],
        [0.84, -0.77],
        [1, -0.86],
        [1, -0.98],
        [1, -1.13],
      ];
    L.push([
      new THREE.TubeGeometry(
        new THREE.CatmullRomCurve3(
          P.map(([x, y]) => on(x * w, y, a, 0.012)),
          false,
          'centripetal',
        ),
        12,
        0.016,
        4,
      ),
      br,
    ]);
    const g = new THREE.BufferGeometry(),
      V = [],
      M = [],
      T = [],
      I = [];
    for (const [x, y] of P) {
      const c = on(x * w * 0.95, y, a, 0.004);
      V.push(c.x, c.y, c.z);
      M.push(Math.sin(a), 0, Math.cos(a));
      T.push(x, y);
    }
    for (let k = 1; k < P.length - 1; k++) I.push(0, k + 1, k);
    g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(M, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(T, 2));
    g.setIndex(I);
    L.push([g, dk]);
    const b = (i / N) * TAU,
      len = h + 1.4 - 1.4;
    {
      const c = new THREE.CylinderGeometry(0.052, 0.052, len, 6, 1, true);
      c.translate(Math.sin(b) * r * 0.95, -1.4 - len / 2, Math.cos(b) * r * 0.95);
      L.push([c, pw]);
    }
  }
  return prop(join(L), { alb: [0.74, 0.79, 0.86], metal: 0.55, rough: 0.34, lay: layer, uv: 1, nrm: 1.2 });
}
// ------------------------------------------------------------------ the choir
function choir(S) {
  const G = S.G,
    L = S.L,
    B = new Blocks(S.grp, 80),
    pn = lay(S, 'panel'),
    W = S.water;
  let beat = -1;
  const pews = L.pews.map((p, i) => {
    const e = { ...p, i, b: [], y: 0, v: 0, d: 0, t: i * 1.7 };
    const parts = [
      [0, 0.34, 0.05, 1.75, 0.05, 0.42],
      [0, 0.8, -0.46, 1.75, 0.5, 0.06],
      [-1.78, 0.52, -0.05, 0.07, 0.6, 0.56],
      [1.78, 0.52, -0.05, 0.07, 0.6, 0.56],
      [0, 0.02, 0.0, 1.6, 0.16, 0.34],
      [0, 1.32, -0.46, 1.82, 0.06, 0.11],
    ];
    e.parts = parts;
    for (const q of parts)
      e.b.push(B.add({ p: [p.x, 0, p.z], h: q.slice(3), lay: pn, tint: q === parts[0] ? [1.5, 1.35, 1.3] : [1.15, 1.05, 1.05], uv: 0.5 }));
    e.f = deck(S, {
      x: p.x,
      z: p.z,
      y: 0.4,
      hx: 1.85,
      hz: 0.85,
      yaw: p.yaw,
      w: 'wood',
      vx: 0,
      vz: 0,
      touch: h => {
        if (!e.on) {
          e.on = true;
          e.v -= 0.9;
          W?.ripple(e.f.x, e.f.z, 1.3);
          G.fx.splash([e.f.x, 0.1, e.f.z], 8, 1);
          G.au.play('wade1', { vol: 0.5 });
        }
        e.onT = 0.1;
      },
    });
    return e;
  });
  const pipes = L.pipes.map((p, i) => {
    const r = p.r,
      m = organPipe(r, p.h, lay(S, 'pewter'));
    S.grp.add(m);
    const e = { ...p, i, mo: m, y: p.h, k: 0 };
    e.f = deck(S, {
      t: 'd',
      x: p.x,
      z: p.z,
      y: p.h,
      r: r * 1.06,
      w: 'step',
      touch: h => {
        if (!e.on) {
          e.on = true;
          G.au.play('voice', { at: [p.x, p.h, p.z], vol: 0.5, rate: Math.pow(2, (G.au.chord()[i % 3] - 2) / 12) });
          e.k = 0.22;
          G.fx.ring([p.x, e.y, p.z], 0.4, 1.8, 0.7, 0.5, [0.6, 1.1, 1.5], 0.8);
        }
        e.onT = 0.12;
      },
    });
    return e;
  });
  const mb = musicBox(pn);
  mb.position.set(L.altar[0], L.altar[1], L.altar[2]);
  mb.rotation.y = Math.PI;
  mb.scale.setScalar(1.25);
  S.grp.add(mb);
  return {
    box: mb,
    update(dt) {
      const t = S.time,
        h = G.hero,
        near = z => Math.abs(z - h.p[2]) < 40;
      if (near(54))
        for (const e of pews) {
          e.onT = (e.onT || 0) - dt;
          if (e.onT < 0) e.on = false;
          const x = e.x + Math.sin(t * e.w + e.i) * e.a,
            z = e.z + Math.sin(t * 0.4 + e.i * 2) * 0.25,
            f = e.f;
          f.vx = dt > 0 ? (x - f.x) / dt : 0;
          f.vz = dt > 0 ? (z - f.z) / dt : 0;
          f.x = x;
          f.z = z;
          const to = 0.34 + 0.06 * Math.sin(t * 1.3 + e.i * 2.1) - (e.on ? 0.12 : 0);
          e.v += ((to - e.d) * 42 - e.v * 5) * dt;
          e.d += e.v * dt;
          f.y = e.d + 0.06;
          const ro = Math.sin(t * 0.9 + e.i) * 0.035,
            pi = Math.sin(t * 0.75 + e.i * 1.4) * 0.03,
            c = Math.cos(e.yaw),
            s = Math.sin(e.yaw);
          e.parts.forEach((q, j) =>
            B.set(e.b[j], { p: [x + c * q[0] + s * q[2], e.d - 0.34 + q[1] + q[0] * ro, z - s * q[0] + c * q[2]], yaw: e.yaw, roll: ro, pitch: pi }),
          );
        }
      B.flush();
      const b = Math.floor(G.au.beat());
      if (near(105))
        for (const e of pipes) {
          e.onT = (e.onT || 0) - dt;
          if (e.onT < 0) e.on = false;
          e.k = Math.max(0, e.k - dt * 0.5);
          const y = e.h + (e.m ? Math.sin(t * 0.85 + e.ph * 2) * e.m : 0) - e.k;
          e.y = y;
          e.f.y = y;
        }
      for (const e of pipes) e.mo.position.set(e.x, e.y, e.z);
      for (const u of L.vents)
        if (Math.abs(u.z - h.p[2]) < 30) {
          if (Math.random() < dt * 34) {
            const a = rnd(TAU),
              r = Math.sqrt(Math.random()) * u.r * 0.8;
            G.fx.add({
              ty: T.GLOW,
              p: [u.x + Math.cos(a) * r, u.y0 + rnd(0, 1), u.z + Math.sin(a) * r],
              v: [0, rnd(4, 7), 0],
              l: 1.3,
              s: rnd(0.05, 0.11),
              c: [0.5, 0.95, 1.2],
            });
          }
          if (Math.random() < dt * 5)
            G.fx.add({
              ty: T.SMOKE,
              p: [u.x + rnd(-0.6, 0.6), u.y0, u.z + rnd(-0.6, 0.6)],
              v: [0, 4, 0],
              l: 1.6,
              s: 0.7,
              gr: 0.5,
              c: [0.16, 0.26, 0.3],
              a: 0.5,
            });
          if (Math.hypot(u.x - h.p[0], u.z - h.p[2]) < 7) S.hint?.('vent');
        }
      if (this.box) {
        const p = this.box.position;
        if (Math.random() < dt * 5)
          G.fx.add({ ty: T.GLOW, p: [p.x + rnd(-0.4, 0.4), p.y + 0.3, p.z + rnd(-0.3, 0.3)], v: [0, 0.4, 0], l: 1.4, s: 0.05, c: [2, 1.5, 0.8] });
      }
      if (W && Math.random() < dt * 1.4) W.ripple(h.p[0] + rnd(-9, 9), h.p[2] + rnd(-4, 16), 0.5);
    },
    dispose() {
      S.ground.dyn.length = 0;
    },
    altar(p) {
      p[0] = 0;
      p[1] = 0;
      p[2] = L.altar[2] - 2.02;
    },
  };
}
export const SPECIAL = { house, choir };
