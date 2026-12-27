// A movement in play: scenery, its triggers, its puzzles, its arenas.
import { THREE, U, FAR } from './gfx.js';
import * as Lv from './level.js';
import { T } from './fx.js';
import { v, clamp, lerp, damp, smooth, rnd, TAU, angd } from './mathx.js';
import { bell, gate, candle, musicBox } from './props.js';
import { LINES, HINT, PAGES } from './text.js';
import { SPECIAL } from './special.js';
import { Grow, flock } from './grow.js';
/** each place's light, air and film. air: haze everywhere, mist by the ground, how fast it thins upward. gain: moonlight, lamps and beams in the air, and how much the mist hides */
export const LOOK = {
  garden: {
    step: 'step',
    wind: [1, 0, -0.8],
    lamp: [1, 0.5, 0.18],
    amb: 'amb_garden',
    moss: 0.85,
    emit: 2.2,
    birds: [
      [26, [0, 30, 70], 34, 16, 0.9, 5],
      [18, [-30, 34, 190], 30, 14, 0.9, 8],
    ],
    sky: { kind: 'moon', uMoon: [-0.1, 0.3, 1], uMoonR: 0.15 },
    drift: [
      [
        150,
        1,
        [
          [0.55, 0.02, 0.05],
          [0.3, 0.01, 0.03],
        ],
      ],
      [
        70,
        0,
        [
          [0.5, 0.6, 0.9],
          [0.9, 0.7, 0.5],
        ],
      ],
    ],
    u: {
      uSun: [0.42, 0.6, 0.62],
      uSunC: [0.56, 0.72, 1.08],
      uAmbT: [0.03, 0.048, 0.094],
      uAmbB: [0.011, 0.015, 0.026],
      uRimC: [0.5, 0.7, 1.2],
      uFogC: [0.0075, 0.0145, 0.031],
      uFogM: [0.04, 0.064, 0.118],
      uFogP: [0.0125, 0.115, -3, 0.965],
      uWet: 0.92,
    },
    p: { bloom: 0.55, streak: 0.1, expo: 1.32, vig: 0.5, grain: 0.04 },
    air: { a: [0.0011, 0.024, 0.95], gain: [0.6, 0.005, 0.2, 0.6], mist: [0.0028, 0.005, 0.01], reach: 46 },
    film: {
      cross: 0.34,
      contrast: 1.2,
      pivot: 0.34,
      shade: [-0.016, 0.008, 0.046],
      tint: [0.024, 0.006, -0.022],
      sat: 1.06,
      red: 1.3,
      cool: 0.86,
      warm: 1.1,
      black: [0.002, 0.006, 0.014],
    },
  },
  house: {
    step: 'wood',
    wind: [0.3, 0, -0.3],
    lamp: [1, 0.56, 0.24],
    amb: 'amb_house',
    moss: 0,
    emit: 2.0,
    sky: { kind: 'void' },
    drift: [
      [
        90,
        2,
        [
          [1, 1, 1],
          [1, 1, 1],
        ],
      ],
      [
        130,
        0,
        [
          [1, 0.7, 0.4],
          [0.9, 0.5, 0.3],
        ],
      ],
    ],
    u: {
      uSun: [-0.55, 0.62, 0.45],
      uSunC: [0.44, 0.52, 0.76],
      uAmbT: [0.052, 0.044, 0.054],
      uAmbB: [0.024, 0.017, 0.019],
      uRimC: [0.6, 0.56, 0.74],
      uFogC: [0.006, 0.0036, 0.0062],
      uFogM: [0.026, 0.0135, 0.015],
      uFogP: [0.012, 0.1, -4, 0.96],
      uWet: 0,
    },
    p: { bloom: 0.5, streak: 0.11, expo: 1.18, vig: 0.54, grain: 0.04 },
    air: { a: [0.0012, 0.012, 0.8], gain: [0.55, 0.0025, 0.11, 0.5], mist: [0.002, 0.002, 0.004], reach: 40 },
    film: {
      cross: 0.36,
      contrast: 1.26,
      pivot: 0.36,
      shade: [-0.014, 0.006, 0.05],
      tint: [0.026, 0.006, -0.026],
      sat: 1.0,
      red: 1.26,
      cool: 1.0,
      warm: 1.02,
      black: [0.003, 0.003, 0.009],
    },
  },
  choir: {
    step: 'step',
    water: [0.0015, 0.006, 0.009],
    wind: [0.4, 0, -0.3],
    lamp: [1, 0.62, 0.28],
    amb: 'amb_choir',
    moss: 0.7,
    emit: 2.05,
    sky: { kind: 'deep' },
    drift: [
      [
        60,
        3,
        [
          [1, 0.6, 0.25],
          [1, 0.45, 0.2],
        ],
      ],
      [
        120,
        0,
        [
          [0.4, 0.8, 0.8],
          [0.9, 0.75, 0.5],
        ],
      ],
    ],
    u: {
      uSun: [0.3, 0.66, 0.58],
      uSunC: [0.4, 0.62, 0.74],
      uAmbT: [0.021, 0.04, 0.052],
      uAmbB: [0.009, 0.015, 0.021],
      uRimC: [0.55, 1.0, 1.2],
      uFogC: [0.0022, 0.0074, 0.0112],
      uFogM: [0.013, 0.034, 0.042],
      uFogP: [0.0135, 0.1, -2, 0.965],
      uWet: 0.9,
    },
    p: { bloom: 0.55, streak: 0.11, expo: 1.32, vig: 0.54, grain: 0.04 },
    air: { a: [0.0014, 0.024, 1.1], gain: [0.6, 0.0046, 0.17, 0.55], mist: [0.0016, 0.0042, 0.0056], reach: 46 },
    dawn: {
      wb: [1.1, 1, 0.84],
      cross: 0.4,
      contrast: 1.04,
      pivot: 0.42,
      shade: [0.034, 0.014, -0.004],
      tint: [0.04, 0.024, -0.01],
      sat: 1.04,
      red: 1.1,
      warm: 1.05,
      black: [0.03, 0.02, 0.014],
      white: [1, 0.985, 0.94],
    },
    film: {
      cross: 0.34,
      contrast: 1.2,
      pivot: 0.34,
      shade: [-0.012, 0.012, 0.026],
      tint: [0.036, 0.014, -0.024],
      sat: 1.06,
      red: 1.22,
      cool: 0.92,
      warm: 1.12,
      black: [0.002, 0.006, 0.01],
    },
  },
};
/** a lamp is told from the light of a window by its colour */
const isLamp = l => l[4] / l[3] < 0.68 && l[5] / l[3] < 0.4;
export class Stage {
  constructor(G, id, L, data, tex) {
    this.G = G;
    this.id = id;
    this.L = L;
    const g = (this.grp = new THREE.Group());
    G.gfx.scene.add(g);
    const K = (this.look = LOOK[id]);
    [U.uTexC.value, U.uTexN.value] = this.tex = tex;
    Lv.made(L.layers);
    Lv.worldU.uMoss.value = K.moss;
    Lv.worldU.uEmit.value = K.emit;
    this.chunks = Lv.buildChunks(L, data, g);
    for (const m of this.chunks) {
      const c = m.userData.chunk;
      m.userData.zz = [c.lo[2], c.hi[2]];
    }
    this.sky = Lv.skyDome(K.sky.kind);
    for (const k in K.sky)
      if (k !== 'kind') {
        const t = this.sky.material.uniforms[k].value;
        if (t && t.set) t.set(...K.sky[k]);
        else this.sky.material.uniforms[k].value = K.sky[k];
      }
    g.add(this.sky);
    g.add(
      Lv.moths(
        L.flames.filter(f => f[4] === 1),
        2,
      ),
    );
    this.drift = K.drift.map(d => {
      const m = Lv.drift(...d);
      g.add(m);
      return m;
    });
    if (L.water !== undefined) this.water = new Lv.Water(g, L.water, K.water);
    for (const p of L.pool || []) new Lv.Water(g, p[1], [0.001, 0.0024, 0.004], [p[0], p[2], p[3]]);
    this.glow = L.lights.filter(isLamp).map(l => ({ l, p: [l[0], l[1], l[2]], w: 0 }));
    this.beam = L.beams.map(b => ({
      b,
      lay: typeof b[18] === 'string' ? L.layers.indexOf(b[18]) : b[18],
      mid: [b[0] + b[3] * b[6] * 0.62, b[1] + b[4] * b[6] * 0.62, b[2] + b[5] * b[6] * 0.62],
      on: 0,
    }));
    this.ground = new Lv.Ground(L);
    G.ground = this.ground;
    this.grow = new Grow(this, data);
    g.add(Lv.flames(L.flames.concat(this.grow.flames), K.lamp));
    for (const f of K.birds || []) g.add(flock(...f));
    this.apply(K);
    G.wind = K.wind.slice();
    G.stepKind = K.step;
    this.lamps = L.flames.filter(f => f[4] === 1 || f[3] > 0.2);
    this.notes = (L.notes || []).map(p => ({ p }));
    this.pages = (L.pages || []).map((p, i) => ({ p, i }));
    this.checks = (L.checks || []).map(c => {
      const m = candle();
      const y = this.ground.height(c[0] + 1.6, c[2], c[1] + 1);
      const x = c[4] ?? 1.55,
        gy = this.ground.height(c[0] + x, c[2], c[1] + 1, 0.6);
      m.position.set(c[0] + (gy > -900 ? x : 0), gy > -900 ? gy : c[1], c[2]);
      g.add(m);
      return { c, m, lit: false, p: m.position.toArray() };
    });
    this.arenas = (L.arenas || []).map(a => ({ ...a, st: 0, w: -1, t: 0, y: this.ground.height(a.x + 2, a.z + 2, 99) }));
    this.waves = (L.waves || []).filter(w => w.foes).map(w => ({ ...w }));
    this.gates = {};
    for (const e of L.gates || []) {
      const m = gate(e.w, e.h);
      m.position.set(e.x, e.y, e.z);
      if (e.yaw) m.rotation.y = e.yaw;
      g.add(m);
      const w = { t: 'b', x: e.x, z: e.z, hx: e.w + 0.3, hz: 0.22, y: e.y - 1, h: e.h + 2, c: Math.cos(e.yaw || 0), s: Math.sin(e.yaw || 0) };
      this.ground.gates.push(w);
      this.gates[e.id] = { e, m, w, open: 0, k: 0 };
    }
    this.bells = (L.bells || []).map(b => {
      const m = bell(1.25);
      m.position.set(b.x, b.y, b.z);
      g.add(m);
      return { ...b, m, a: 0, w: 0, gl: 0 };
    });
    if (this.bells.length) {
      this.bs = { st: 0, seq: [2, 1, 3, 2], i: 0, t: 0, done: false };
      if (L.box) {
        this.mb = musicBox();
        this.mb.position.set(L.box[0], 0.95, L.box[2]);
        this.mb.rotation.y = Math.PI;
        g.add(this.mb);
      }
    }
    this.sp = (SPECIAL[id] || (() => null))(this);
    this.got = 0;
    this.total = this.notes.length;
    this.ck = -1;
    this.bossDone = false;
    this.ft = 0;
    this.seen = {};
    this.time = 0;
    this.tone = [1, 1, 1];
  }
  apply(K) {
    const g = this.G.gfx,
      put = (o, v) => {
        for (const k in v) {
          const t = o[k].value;
          if (t && t.set) t.set(...v[k]);
          else o[k].value = v[k];
        }
      };
    put(U, K.u);
    U.uSun.value.normalize();
    put(g.P, K.p);
    g.look(K.film);
    this.base = { expo: K.p.expo, bloom: K.p.bloom };
    const a = g.air.u,
      A = K.air;
    a.uAir.value.set(A.a[0], A.a[1], 0, A.a[2]);
    a.uGain.value.set(...A.gain);
    a.uMist.value.set(...A.mist);
    a.uReach.value = A.reach;
    this.fy = null;
  }
  /** hand the air the lamps and beams nearest to what is looked at; each comes and goes softly */
  light(dt) {
    const G = this.G,
      g = G.gfx,
      a = g.air.u,
      c = G.cam.t,
      e = G.cam.p,
      k = this.lit ? 1 - Math.exp(-dt * 4) : 1,
      n = a.uVL.value.length,
      L = this.glow;
    this.lit = true;
    for (const o of L) {
      const d = Math.min((o.p[0] - c[0]) ** 2 + (o.p[1] - c[1]) ** 2 + (o.p[2] - c[2] - 2) ** 2, 1.6 * ((o.p[0] - e[0]) ** 2 + (o.p[2] - e[2]) ** 2));
      o.d = d / (1 + o.l[3] * 0.12);
    }
    L.sort((x, y) => x.d - y.d);
    const lim = L[n] ? L[n].d : 1e9;
    for (let i = 0; i < L.length; i++) {
      const o = L[i];
      o.w += ((i < n ? smooth(lim, lim * 0.72, o.d) : 0) - o.w) * k;
    }
    for (let i = 0; i < n; i++) {
      const o = L[i],
        v = a.uVL.value[i],
        q = a.uVC.value[i];
      if (!o || o.w < 0.003) {
        v.set(0, -999, 0, 1);
        q.set(0, 0, 0);
        continue;
      }
      const f = o.w * Math.min(1, 6.5 / o.l[3]) * (0.92 + 0.08 * Math.sin(this.time * 9 + o.p[0] * 3 + o.p[2]));
      v.set(o.p[0], o.p[1], o.p[2], Math.min(9, 3 + o.l[6] * 0.5));
      q.set(o.l[3] * f, o.l[4] * f, o.l[5] * f);
    }
    const B = this.beam,
      m = U.uGA.value.length;
    for (const o of B) o.d = Math.hypot(o.mid[0] - c[0], (o.mid[1] - c[1]) * 0.5, o.mid[2] - c[2] - 3);
    B.sort((x, y) => x.d - y.d);
    const lb = B[m] ? B[m].d : 40;
    for (let i = 0; i < B.length; i++) {
      const o = B[i],
        w = i < m ? smooth(lb, lb * 0.8, o.d) * smooth(46, 34, o.d) : 0;
      o.on += (w - o.on) * (this.bl ? 1 - Math.exp(-dt * 2.6) : 1);
    }
    this.bl = true;
    const S = B.filter(o => o.on > 0.004).sort((x, y) => y.on - x.on);
    for (let i = 0; i < m; i++) {
      const o = S[i];
      if (!o) {
        U.uGE.value[i].y = 0;
        continue;
      }
      const b = o.b;
      let x = [b[7], b[8], b[9]];
      if (o.lay >= 0 && this.L.layers[o.lay] === 'clock') {
        const t = this.time * 0.05;
        x = v.add(v.mul(x, Math.cos(t)), v.mul(v.cross([b[3], b[4], b[5]], x), Math.sin(t)));
      } // the shadow of a dial goes round
      U.uGA.value[i].set(b[0], b[1], b[2], b[10]);
      U.uGD.value[i].set(b[3], b[4], b[5], b[6]);
      U.uGX.value[i].set(x[0], x[1], x[2], b[11]);
      const N = [b[3], b[4], b[5]],
        w = v.sub(e, [b[0], b[1], b[2]]),
        h = v.dot(w, N) / b[6],
        r = lerp(b[10], b[11], clamp(h)),
        q = Math.max(Math.abs(v.dot(w, x)) / r, Math.abs(v.dot(w, v.cross(N, x))) / b[12] / r),
        inside = smooth(1.2, 0.7, q) * smooth(-0.05, 0.12, h) * smooth(1.05, 0.85, h),
        T = this.tone; // a lens standing in the light itself would see little else
      U.uGC.value[i].set(b[13] * T[0], b[14] * T[1], b[15] * T[2], o.lay);
      U.uGE.value[i].set(b[12], o.on * (1 - 0.68 * inside), o.on * b[17], b[16]);
    }
  }
  /** place collectibles and the player; ck = checkpoint to continue from */
  begin(ck) {
    const G = this.G,
      fx = G.fx,
      h = G.hero;
    this.ck = ck;
    const c = ck >= 0 && this.checks[ck] ? this.checks[ck].c : null,
      s = this.L.spawn;
    h.reset(c ? [c[0], c[1], c[2]] : [s[0], s[1], s[2]], c ? c[3] || 0 : s[3] || 0);
    h.p[1] = this.ground.height(h.p[0], h.p[2], h.p[1] + 1, 1);
    h.safe = h.p.slice();
    this.checks.forEach((k, i) => {
      if (i <= ck) k.lit = true;
    });
    const z = h.p[2];
    for (const w of this.waves) w.on = w.z < z - 1;
    this.arenas.forEach(a => {
      a.st = a.z < z - 2 ? 2 : 0;
      a.w = -1;
    });
    for (const n of this.notes)
      if (!n.got && !n.f) {
        n.f = fx.add({ ty: T.NOTE, p: n.p, l: 1e9, s: 0.23, c: [1.9, 1.5, 0.75], r: 0 });
        n.g = fx.add({ ty: T.GLOW, p: n.p, l: 1e9, s: 0.5, c: [0.55, 0.36, 0.12] });
      }
    for (const p of this.pages)
      if (!p.got && !p.f) {
        p.f = fx.add({ ty: T.PAGE, p: p.p, l: 1e9, s: 0.3, c: [1.7, 1.6, 1.4] });
        p.g = fx.add({ ty: T.GLOW, p: p.p, l: 1e9, s: 1.2, c: [0.5, 0.55, 0.8] });
      }
    for (const id in this.gates) {
      const g = this.gates[id];
      if (g.e.z < z - 2 && !g.open) {
        g.open = 1;
        g.k = 1;
        g.w.off = true;
      }
    }
    if (this.bs && this.gates.bells?.open) this.bs.done = true;
    if (this.sp?.begin) this.sp.begin(ck);
    G.cam.snap();
  }
  open(id) {
    const g = this.gates[id];
    if (!g || g.open) return;
    g.open = 1;
    g.w.off = true;
    this.G.au.play('gate', { vol: 0.9 });
  }
  once(k, f) {
    if (this.seen[k]) return;
    this.seen[k] = 1;
    f();
  }
  tell(k, h = false) {
    this.once(k, () => {
      if (LINES[k]) this.G.ui.say(...LINES[k]);
    });
  }
  hint(k, s) {
    if (this.G.save.hints[k]) return;
    this.G.save.hints[k] = 1;
    this.G.ui.hint(HINT[k], this.G.in.touch, s);
  }
  wall(p, c, w = 3.4) {
    const d = v.norm([p[0] - c[0], 0, p[1] - c[1]]),
      t = [d[2], 0, -d[0]],
      H = this.G.haz,
      n = Math.round(w / 0.72),
      o = [];
    for (let i = 0; i <= n; i++) {
      const u = (i / n - 0.5) * w;
      const x = p[0] + t[0] * u,
        z = p[1] + t[2] * u,
        y = this.ground.height(x, z, 99, 0.6, 1);
      H.thorn([x, y > -900 ? y : 0, z], 1.05 + 0.3 * Math.sin(i * 2.3), 99999);
      o.push(H.th[H.th.length - 1]);
    }
    return o;
  }
  update(dt) {
    const G = this.G,
      h = G.hero,
      fx = G.fx,
      au = G.au,
      t = (this.time += dt),
      p = h.p;
    if (G.state === 'play') this.triggers(dt);
    // floating things
    for (let i = 0; i < this.notes.length; i++) {
      const n = this.notes[i];
      if (n.got || !n.f) continue;
      const y = n.p[1] + Math.sin(t * 2.2 + i) * 0.1;
      n.f.y = n.g.y = y;
      n.f.r = Math.sin(t * 1.6 + i * 0.7) * 0.22;
      const d = Math.hypot(n.p[0] - p[0], n.p[2] - p[2]),
        dy = Math.abs(y - p[1] - 0.95);
      if (d < 1.15 && dy < 1.35 && G.state === 'play') {
        n.got = true;
        n.f.t = n.f.l;
        n.g.t = n.g.l;
        this.got++;
        this.nc = t - (this.nl || -9) < 1.6 ? (this.nc || 0) + 1 : 0;
        this.nl = t;
        au.box(Math.min(12, 1 + this.nc), 0.5, 69);
        h.gain(1.5);
        G.ui.notes(this.got);
        for (let k = 0; k < 7; k++)
          fx.add({ ty: T.SPARK, p: n.p, v: [rnd(-3, 3), rnd(0, 4), rnd(-3, 3)], l: 0.4, s: 0.05, c: [2.4, 1.8, 0.8], g: 5 });
        fx.add({ ty: T.STAR, p: n.p, s: 0.4, l: 0.2, c: [2.4, 1.9, 0.9] });
      }
    }
    for (const q of this.pages) {
      if (q.got || !q.f) continue;
      const y = q.p[1] + Math.sin(t * 1.5) * 0.12;
      q.f.y = q.g.y = y;
      if (Math.random() < dt * 5)
        fx.add({ ty: T.GLOW, p: [q.p[0] + rnd(-0.5, 0.5), y, q.p[2] + rnd(-0.5, 0.5)], v: [0, 0.5, 0], l: 1.2, s: 0.05, c: [0.8, 0.85, 1.2] });
      if (Math.hypot(q.p[0] - p[0], q.p[2] - p[2]) < 1.3 && Math.abs(y - p[1] - 0.9) < 1.7 && G.state === 'play') {
        q.got = true;
        q.f.t = q.f.l;
        q.g.t = q.g.l;
        G.page(this.id, q.i);
      }
    }
    this.checks.forEach((k, i) => {
      if (!k.lit) {
        if (Math.hypot(k.c[0] - p[0], k.c[2] - p[2]) < 3.4 && Math.abs(k.c[1] - p[1]) < 2 && i > this.ck && G.state === 'play') {
          k.lit = true;
          k.t = 0;
          this.ck = i;
          G.checkpoint(i);
          au.play('ignite', { vol: 0.8 });
          h.heal(3);
          for (const q of k.m.userData.tips) {
            const o = v.add(k.p, q);
            for (let j = 0; j < 6; j++)
              fx.add({ ty: T.SPARK, p: o, v: [rnd(-1, 1), rnd(1, 4), rnd(-1, 1)], l: 0.6, s: 0.05, c: [3, 1.6, 0.5], g: 3 });
          }
          fx.ring(k.p, 0.2, 2, 0.7, 0.7, [2, 1.1, 0.4], 0.8);
        }
        return;
      }
      if (Math.abs(k.p[2] - p[2]) < 40) {
        k.t = Math.min(1, (k.t ?? 1) + dt * 1.6);
        k.m.userData.tips.forEach((q, j) => {
          const s = clamp(k.t * 1.6 - j * 0.12);
          if (s > 0) G.lights.put([k.p[0] + q[0], k.p[1] + q[1] + 0.02, k.p[2] + q[2]], q[3] * s * 0.72, this.look.lamp);
        });
      }
    });
    for (const id in this.gates) {
      const g = this.gates[id];
      if (g.open && g.k < 1) {
        g.k = Math.min(1, g.k + dt * 0.45);
        g.m.position.y = g.e.y - smooth(0, 1, g.k) * (g.e.h + 0.6);
        if (Math.random() < dt * 20) fx.puff([g.e.x + rnd(-1, 1) * g.e.w, g.e.y, g.e.z], 1, 0.6);
      }
      g.m.visible = g.k < 1;
    }
    if (this.bs) this.bellUpdate(dt);
    if (this.sp?.update) this.sp.update(dt);
    const bt = au.now && au.ctx ? Math.exp(-(au.beat() % 1) * 4.5) : 0;
    Lv.worldU.uPulse.value = Math.max(bt * (0.25 + 0.5 * (au.inten || (G.bossE ? 1 : 0))), G.pulse * 5, (G.dawn || 0) * 7);
    this.light(dt);
    {
      // the mirror lies in the floor she last stood on; on water it never moves
      const y =
        this.L.water !== undefined
          ? p[1] > 3.2 && !G.cam.over
            ? null
            : this.L.water
          : h.gr || this.fy === null
            ? (this.fy = Math.round(this.ground.height(p[0], p[2], p[1] + 0.3, 0.3) * 50) / 50)
            : this.fy;
      G.gfx.floor(y !== null && y < -900 ? null : y, dt);
      const q = G.gfx.air.u.uAir.value,
        t = Math.min(p[1], this.fy ?? p[1]);
      q.z += ((this.L.water ?? t) - 0.15 - q.z) * (this.lz ? 1 - Math.exp(-dt * 1.6) : 1);
      this.lz = true;
    }
    // the nearest lamps, for wet stone
    if ((this.lk = (this.lk || 0) - dt) < 0) {
      this.lk = 0.25;
      const a = G.cam.t;
      this.near = this.lamps
        .map(f => [f, (f[0] - a[0]) ** 2 + (f[1] - a[1]) ** 2 + (f[2] - a[2]) ** 2])
        .sort((x, y) => x[1] - y[1])
        .slice(0, 4);
    }
    this.near?.forEach(([f], i) => {
      U.uSL.value[i].set(f[0], f[1], f[2], 10);
      U.uSC.value[i].set(...this.look.lamp).multiplyScalar(f[4] ? 5 : 2.2);
    });
    const z = G.cam.p[2],
      far = G.gfx.q > 0 ? 95 : 70;
    this.grow.update(z, this.G.gfx.eco);
    for (const m of this.chunks) {
      const c = m.userData.chunk;
      if (!c.far) {
        const d = Math.max(m.userData.zz[0] - z, z - m.userData.zz[1], 0);
        m.visible = d < (c.cut ? far * 0.72 : far);
        m.layers.set(d < (c.cut ? 20 : 32) ? 0 : FAR);
        const nr =
          (z > c.lo[2] - 2.5 && z < c.hi[2] + 2.5) ||
          (G.hero.p[2] > c.lo[2] - 0.5 && G.hero.p[2] < c.hi[2] + 0.5) ||
          (c.lo[2] > Math.min(z, G.hero.p[2]) && c.hi[2] < Math.max(z, G.hero.p[2]));
        m.material = nr && !G.cam.over ? m.userData.near : m.userData.far;
      }
    }
  }
  triggers(dt) {
    const G = this.G,
      h = G.hero,
      p = h.p,
      ui = G.ui;
    for (const w of this.waves)
      if (!w.on && p[2] > w.z) {
        w.on = true;
        w.foes.forEach((f, i) => G.later(i * 0.28, () => G.addFoe(f[0], f[1], f[2])));
        if (w.say) this.tell(w.say);
        if (w.hint) G.later(0.7, () => this.hint(w.hint, 8));
      }
    for (const a of this.arenas) {
      if (a.st === 0) {
        const dx = p[0] - a.x,
          dz = p[2] - a.z;
        if (Math.abs(p[1] - a.y) < 3 && (a.sq ? Math.max(Math.abs(dx), Math.abs(dz)) < a.r - 1.7 : Math.hypot(dx, dz) < a.r - 2.6)) {
          a.st = 1;
          a.w = -1;
          a.t = 0.5;
          G.arena = a;
          a.walls = [...this.wall(a.in_, [a.x, a.z], a.iw), ...(a.out ? this.wall(a.out, [a.x, a.z], a.ow) : [])];
          G.au.play('thorns', { vol: 0.8 });
          G.fx.shake = Math.max(G.fx.shake, 0.4);
          G.haptic(20);
        }
      } else if (a.st === 1) {
        a.t -= dt;
        if (a.t < 0 && !G.foes.some(e => !e.gone) && !G.queue.length) {
          a.w++;
          if (a.w < a.waves.length) {
            a.t = 1.3;
            a.waves[a.w].forEach((f, i) => G.later(i * 0.22, () => G.addFoe(f[0], a.x + f[1], a.z + f[2])));
            if (a.say?.[a.w]) this.tell(a.say[a.w]);
            if (a.hint?.[a.w]) G.later(1.6, () => this.hint(a.hint[a.w], 8));
          } else {
            a.st = 2;
            G.arena = null;
            for (const w of a.walls) {
              w.sink = 0.8;
              w.l = w.t + 0.8;
            }
            G.au.play('gateok', { vol: 0.8 });
            G.ui.tag('fine', 'soft');
            h.heal(2);
            h.gain(8);
          }
        }
      }
    }
    const B = this.L.boss;
    if (B && !this.bossDone && !G.bossE && p[2] > B.in_[1] + 3.2) {
      G.boss = B;
      G.scene(G.bossScene(B));
    }
    const busy = G.foes.some(e => !e.gone) || (G.arena ? 1 : 0);
    this.ft = busy ? 2.2 : this.ft - dt;
    if (!G.bossE) G.au.intensity(this.ft > 0 ? 1 : 0, this.ft > 0 ? 0.45 : 1.4);
  }
  bellUpdate(dt) {
    const s = this.bs,
      G = this.G,
      p = G.hero.p;
    for (const b of this.bells) {
      b.w += (-b.a * 34 - b.w * 1.1) * dt;
      b.a += b.w * dt;
      b.m.rotation.set(b.a, Math.atan2(b.x, b.z - this.L.box[2]), 0);
      b.gl = Math.max(0, b.gl - dt * 1.4);
      const g = b.gl * b.gl;
      b.m.material.u.uGl.value.set(g * 2.2, g * 1.3, g * 0.45);
    }
    if (s.done) return;
    const d = Math.hypot(p[0] - this.L.box[0], p[2] - this.L.box[2]);
    s.t -= dt;
    if (d < 6.5 && s.st === 0 && G.state === 'play') {
      s.st = 1;
      s.i = 0;
      s.t = 0.7;
      this.tell('bells');
      this.hint('bells', 9);
    }
    if (s.st === 1 && s.t < 0) {
      if (s.i < s.seq.length) {
        const b = this.bells[s.seq[s.i]];
        b.gl = 1.15;
        G.au.play('box' + [68, 68, 74, 68][0], { vol: 0 });
        const n = [69, 65, 70, 69][s.i],
          k = clamp(62 + Math.round((n - 62) / 6) * 6, 62, 92);
        G.au.play('box' + k, { rate: Math.pow(2, (n - k) / 12), vol: 0.9 });
        G.fx.add({ ty: T.NOTE, p: [b.x, b.y - 0.2, b.z - 0.4], v: [0, 1.4, 0], l: 1.1, s: 0.3, c: [2.2, 1.5, 0.6] });
        s.i++;
        s.t = 0.62;
      } else {
        s.st = 2;
        s.i = 0;
        s.t = 11;
      }
    }
    if (s.st === 2 && s.t < 0 && d < 7.5) {
      s.st = 1;
      s.i = 0;
      s.t = 0.3;
    }
    if (d > 9 && s.st === 2) s.st = 0;
  }
  /** a blade passing through */
  /** one swing rings one bell, the nearest; and a bell still sounding does not count twice */
  smash(p, r) {
    if (this.bs && !this.bs.done && (this.bcd || 0) < this.time) {
      let n = -1,
        m = r + 0.55;
      this.bells.forEach((b, i) => {
        const d = Math.hypot(b.x - p[0], b.z - p[2]);
        if (d < m) {
          m = d;
          n = i;
        }
      });
      if (n >= 0 && !(n === this.bln && this.time < this.blt + 1.1)) {
        this.bcd = this.time + 0.3;
        this.bln = n;
        this.blt = this.time;
        this.ring(n, p);
      }
    }
    this.sp?.smash?.(p, r);
  }
  ring(i, p) {
    const G = this.G,
      b = this.bells[i],
      s = this.bs;
    b.w += 5.5 * (p[2] < b.z ? 1 : -1);
    b.gl = 1.3;
    G.au.play('bell' + b.n, { vol: 1 });
    G.fx.ring([b.x, b.y - 0.5, b.z], 0.2, 1.8, 0.5, 0.6, [2.2, 1.5, 0.6], 0.9);
    G.fx.add({ ty: T.STAR, p: [b.x, b.y - 0.5, b.z], s: 0.8, l: 0.2, c: [3, 2.2, 1] });
    if (s.st === 1) {
      s.st = 2;
      s.i = 0;
    }
    s.st = 2;
    s.t = 9;
    if (i === s.seq[s.i]) {
      s.i++;
      if (s.i === s.seq.length) {
        s.done = true;
        G.later(0.9, () => {
          G.au.play('bell_ok', { vol: 1 });
          this.open('bells');
          this.tell('bellok');
          G.hero.gain(15);
          for (const q of this.bells) q.gl = 1.6;
        });
      }
    } else {
      const f = i === s.seq[0] ? 1 : 0;
      s.i = f;
      if (!f) {
        G.later(0.35, () => G.au.play('bell_no', { vol: 0.6 }));
        s.t = 1.6;
      }
    }
  }
  dispose() {
    this.grow.dispose();
    for (const n of [...this.notes, ...this.pages]) for (const k of ['f', 'g']) if (n[k]) n[k].t = n[k].l;
    this.G.gfx.scene.remove(this.grp);
    this.grp.traverse(o => {
      if (o.geometry) o.geometry.dispose();
      if (o.material) o.material.dispose();
      o.userData.near?.dispose();
      o.userData.far?.dispose();
      if (o.userData.sm && o.userData.sm.uniforms?.uLo) o.userData.sm.dispose();
    });
    for (const t of this.tex) t.dispose();
    this.sp?.dispose?.();
  }
}
