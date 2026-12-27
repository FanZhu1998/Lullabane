// What grows, lies about and drifts. Each kind is one small shape, set out by rule over the floors and walls when a place opens and drawn many times in one go; every one takes the lamplight of the spot it stands on.
import { THREE, U, FAR, material, unpack } from './gfx.js';
import { worldMat, worldShadow, quad } from './level.js';
import { TAU, clamp, lerp, smooth } from './mathx.js';
const CELL = 8,
  FARTHER = 6; // metres of path to a batch; and how far off the plainer shape will do
const seeded = a => () => {
  a |= 0;
  a = (a + 0x6d2b79f5) | 0;
  let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const hash = (x, y) => {
  let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
};
const noise = (x, y) => {
  const i = Math.floor(x),
    j = Math.floor(y);
  let f = x - i,
    g = y - j;
  f = f * f * (3 - 2 * f);
  g = g * g * (3 - 2 * g);
  return lerp(lerp(hash(i, j), hash(i + 1, j), f), lerp(hash(i, j + 1), hash(i + 1, j + 1), f), g);
};
const cloud = (x, y) => noise(x, y) * 0.62 + noise(x * 2.3 + 7, y * 2.3 - 3) * 0.38;
const nrm = a => {
    const l = Math.hypot(a[0], a[1], a[2]) || 1;
    return [a[0] / l, a[1] / l, a[2] / l];
  },
  crs = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
// ---------------------------------------------------------------- shapes
const ELSE = { petal: 'velvet', bark: 'panel', leaf: 'panel', sheet: 'wax', paper: 'velvet' }; // where a place lacks a material, the nearest it has
/** gathers points: place, sway, facing, picture place, and which layer they are made of, how shaded, how bright, how far the tint of the single plant applies */
class Shape {
  constructor(lay) {
    this.lay = lay;
    this.p = [];
    this.n = [];
    this.t = [];
    this.s = [];
    this.i = [];
    this.cur = [0, 1, 0, 1];
  }
  skin(name, shade = 1, glow = 0, tint = 1) {
    let i = this.lay.indexOf(name);
    if (i < 0) i = this.lay.indexOf(ELSE[name]);
    this.cur = [Math.max(0, i), shade, glow, tint];
    return this;
  }
  v(p, n, u, w = 0, shade = 1) {
    this.p.push(p[0], p[1], p[2], w);
    this.n.push(...n);
    this.t.push(u[0], u[1]);
    const c = this.cur;
    this.s.push(c[0], c[1] * shade, c[2], c[3]);
    return this.p.length / 4 - 1;
  }
  tri(...a) {
    this.i.push(...a);
  }
  /** rows of points into a sheet, its facings from its own curve; up bends them toward the light, which makes thin things softer */
  sheet(R, uv, sway = () => 0, up = 0, shade = () => 1) {
    const m = R[0].length,
      o = this.p.length / 4;
    R.forEach((r, i) =>
      r.forEach((p, j) => {
        const a = R[Math.min(i + 1, R.length - 1)][j],
          b = R[Math.max(i - 1, 0)][j],
          c = r[Math.min(j + 1, m - 1)],
          d = r[Math.max(j - 1, 0)];
        let n = nrm(crs([c[0] - d[0], c[1] - d[1], c[2] - d[2]], [a[0] - b[0], a[1] - b[1], a[2] - b[2]]));
        if (up) n = nrm([n[0] * (1 - up), n[1] * (1 - up) + up, n[2] * (1 - up)]);
        this.v(p, n, uv(i / (R.length - 1), j / (m - 1)), sway(i / (R.length - 1)), shade(i / (R.length - 1), j / (m - 1)));
      }),
    );
    for (let i = 0; i < R.length - 1; i++)
      for (let j = 0; j < m - 1; j++) {
        const a = o + i * m + j;
        this.tri(a, a + 1, a + m + 1, a, a + m + 1, a + m);
      }
  }
  tube(P, rad, k = 5, sway = () => 0, uvs = 1) {
    const o = this.p.length / 4,
      n = P.length;
    let x = [1, 0, 0];
    for (let i = 0; i < n; i++) {
      const a = P[Math.min(i + 1, n - 1)],
        b = P[Math.max(i - 1, 0)],
        t = nrm([a[0] - b[0], a[1] - b[1], a[2] - b[2]]);
      const d = x[0] * t[0] + x[1] * t[1] + x[2] * t[2];
      x = [x[0] - t[0] * d, x[1] - t[1] * d, x[2] - t[2] * d];
      if (Math.hypot(...x) < 0.05) x = [0, 0.3, 1];
      x = nrm(x);
      const y = crs(t, x),
        r = typeof rad === 'function' ? rad(i / (n - 1)) : rad;
      for (let j = 0; j <= k; j++) {
        const q = (j / k) * TAU,
          c = Math.cos(q),
          s = Math.sin(q),
          N = [x[0] * c + y[0] * s, x[1] * c + y[1] * s, x[2] * c + y[2] * s];
        this.v([P[i][0] + N[0] * r, P[i][1] + N[1] * r, P[i][2] + N[2] * r], N, [(j / k) * uvs, (i / (n - 1)) * uvs], sway(i / (n - 1)));
      }
    }
    for (let i = 0; i < n - 1; i++)
      for (let j = 0; j < k; j++) {
        const a = o + i * (k + 1) + j;
        this.tri(a, a + 1, a + k + 2, a, a + k + 2, a + k + 1);
      }
  }
  /** a turned profile [[radius, height]...] */
  turned(prof, k = 10, uvs = 1, glow = null) {
    const o = this.p.length / 4,
      n = prof.length,
      g0 = this.cur[2];
    prof.forEach(([r, y], i) => {
      const a = prof[Math.min(i + 1, n - 1)],
        b = prof[Math.max(i - 1, 0)],
        d = [a[0] - b[0], a[1] - b[1]];
      if (glow) this.cur[2] = glow[i];
      for (let j = 0; j <= k; j++) {
        const q = (j / k) * TAU,
          c = Math.cos(q),
          s = Math.sin(q);
        this.v([c * r, y, s * r], nrm([c * d[1], -d[0], s * d[1]]), [(j / k) * uvs, -y * uvs * 2], 0);
      }
    });
    this.cur[2] = g0;
    for (let i = 0; i < n - 1; i++)
      for (let j = 0; j < k; j++) {
        const a = o + i * (k + 1) + j;
        this.tri(a, a + k + 1, a + k + 2, a, a + k + 2, a + 1);
      }
  }
  box(x, y, z, a, b, c, uvs = 1, inset = 0) {
    for (let ax = 0; ax < 3; ax++)
      for (const s of [-1, 1]) {
        const h = [a, b, c],
          u = (ax + 1) % 3,
          w = (ax + 2) % 3,
          n = [0, 0, 0];
        n[ax] = s;
        const q = [
          [-1, -1],
          [1, -1],
          [1, 1],
          [-1, 1],
        ].map(([i, j]) => {
          const p = [0, 0, 0];
          p[ax] = s * h[ax];
          p[u] = i * h[u];
          p[w] = j * h[w];
          return this.v(
            [p[0] + x, p[1] + y, p[2] + z],
            n,
            ax === 1 ? [(p[0] / a) * 0.5 * uvs + 0.5, (p[2] / c) * 0.5 * uvs + 0.5] : [(ax === 0 ? p[2] : p[0]) * uvs, -p[1] * uvs],
          );
        });
        if (s > 0) this.tri(q[0], q[1], q[2], q[0], q[2], q[3]);
        else this.tri(q[0], q[2], q[1], q[0], q[3], q[2]);
      }
  }
  done() {
    const g = {
        position: [new Float32Array(this.p), 4],
        normal: [new Float32Array(this.n), 3],
        uv: [new Float32Array(this.t), 2],
        skin: [new Float32Array(this.s), 4],
      },
      a = {};
    for (const k in g) a[k] = new THREE.BufferAttribute(g[k][0], g[k][1]);
    a.index = new THREE.BufferAttribute(new Uint16Array(this.i), 1);
    return a;
  }
}
const SHAPES = {
  /** a tuft of blades, thick at the foot, each with its own lean */
  tuft(s, r, far) {
    const blades = far ? 6 : 11,
      seg = far ? 1 : 3,
      fat = far ? 2.1 : 1;
    s.skin('leaf');
    for (let b = 0; b < blades; b++) {
      const a = r() * TAU,
        o = Math.sqrt(r()) * 0.075,
        h = lerp(0.45, 1.05, r()),
        w = lerp(0.011, 0.019, r()) * fat,
        le = lerp(0.1, 0.55, r()) * h,
        f = a + (r() - 0.5) * 1.6,
        d = [Math.cos(f), Math.sin(f)],
        sd = [-d[1], d[0]],
        R = [];
      for (let i = 0; i <= seg; i++) {
        const t = i / seg,
          k = w * (1 - t * t * 0.96),
          y = h * t * (1 - 0.22 * t * le),
          q = le * t * t;
        R.push([-1, 1].map(e => [Math.cos(a) * o + d[0] * q + sd[0] * k * e, y, Math.sin(a) * o + d[1] * q + sd[1] * k * e]));
      }
      s.sheet(
        R,
        (i, j) => [j * 0.06 + b * 0.13, i * 0.5],
        t => Math.pow(t, 1.5) * 0.55 * h,
        0.55,
        t => (far ? 0.72 : 0.45 + 0.55 * t),
      );
    }
  },
  /** a spray of ivy: five pointed leaves lying one over another, y is out from the wall */
  ivy(s, r, far) {
    const n = far ? 4 : 6;
    s.skin('leaf');
    const out = far
      ? [
          [0, 1.05],
          [0.55, 0.4],
          [0, -0.1],
          [-0.55, 0.4],
        ]
      : [
          [0, 1],
          [0.24, 0.6],
          [0.62, 0.56],
          [0.4, 0.2],
          [0.3, -0.1],
          [0, 0.06],
          [-0.3, -0.1],
          [-0.4, 0.2],
          [-0.62, 0.56],
          [-0.24, 0.6],
        ];
    for (let k = 0; k < n; k++) {
      const a = r() * TAU,
        d = Math.sqrt(r()) * 0.95,
        z = lerp(0.55, 1, r()) * (far ? 1.2 : 1),
        cx = Math.cos(a) * d,
        cz = Math.sin(a) * d,
        f = Math.PI + (r() - 0.5) * 2.2,
        c = Math.cos(f),
        q = Math.sin(f),
        l = 0.1 + r() * 0.22,
        tl = (r() - 0.3) * 0.5,
        sh = lerp(0.7, 1, r()),
        P = (x, y, h) => [cx + (c * x - q * y) * z, l + h + y * tl * 0.6, cz + (q * x + c * y) * z],
        N = nrm([q * tl, 1.4, -c * tl]),
        o = s.v(P(0, 0.34, 0.1), N, [0.5, 0.5], 0.05, sh);
      const O = out.map(([x, y]) =>
        s.v(
          P(x, y, -Math.abs(x) * 0.16 - (y > 0.8 ? 0.1 : 0)),
          nrm([N[0] + x * 0.5, N[1], N[2] + y * 0.2]),
          [0.5 + x * 0.5, 0.5 - y * 0.5],
          0.06,
          sh,
        ),
      );
      if (far) s.tri(O[0], O[2], O[1], O[0], O[3], O[2]);
      else O.forEach((v, i) => s.tri(o, O[(i + 1) % O.length], v));
    }
  },
  /** one fallen petal, cupped, lying as it fell */
  petal(s, r, far) {
    s.skin('petal');
    const R = (far ? [0, 1] : [0, 0.5, 1]).map(i =>
      (far ? [-1.2, 1.2] : [-1, 0, 1]).map(j => {
        const w = [0.3, 0.6, 0.42][i * 2];
        return [j * w, 0.02 + 0.16 * j * j + 0.2 * (i - 0.35) ** 2 + (j ? 0.03 : 0), (i - 0.5) * 1.25];
      }),
    );
    s.sheet(
      R,
      (i, j) => [0.2 + j * 0.3, i * 0.4],
      () => 0,
      0.3,
      i => 0.75 + 0.25 * i,
    );
  },
  leaf(s, r, far) {
    s.skin('bark');
    const R = (far ? [0, 1] : [0, 0.34, 0.68, 1]).map(i =>
      (far ? [-1, 1] : [-1, 0, 1]).map(j => {
        const w = far ? 0.3 : Math.sin(Math.PI * (0.12 + 0.82 * i)) * 0.42;
        return [j * w + 0.1 * Math.sin(i * 4), 0.04 + 0.2 * Math.abs(j) * (0.5 + i) + 0.26 * Math.sin(i * 2.6), (i - 0.5) * 1.5];
      }),
    );
    s.sheet(
      R,
      (i, j) => [j * 0.2, i * 0.4],
      () => 0,
      0.35,
      (i, j) => 0.7 + 0.3 * Math.abs(j - 0.5) * 2,
    );
  },
  stone(s, r, far) {
    s.skin('rock');
    const g = far ? new THREE.OctahedronGeometry(1.1, 0) : new THREE.IcosahedronGeometry(1, 0),
      p = g.attributes.position,
      m = new Map();
    for (let i = 0; i < p.count; i += 3) {
      const q = [0, 1, 2].map(k => {
          const a = [p.getX(i + k), p.getY(i + k), p.getZ(i + k)],
            id = a.map(x => x.toFixed(2)).join();
          if (!m.has(id)) m.set(id, 0.72 + r() * 0.5);
          const f = m.get(id);
          return [a[0] * f, a[1] * f * 0.62 + 0.22, a[2] * f];
        }),
        n = nrm(crs([q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2]], [q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2]])),
        o = q.map(a => s.v(a, n, [a[0] * 0.12 + a[1] * 0.1 + 0.3, a[2] * 0.12 + 0.3]));
      s.tri(...o);
    }
    g.dispose();
  },
  /** a small rose standing on its own thorned stem */
  rose(s, r, far) {
    const stems = 3,
      U3 = far ? [0, 1] : [0, 0.5, 1],
      J3 = far ? [-1, 1] : [-1, 0, 1],
      NP = far ? 6 : 12;
    for (let k = 0; k < stems; k++) {
      const a = (k / stems) * TAU + r(),
        h = lerp(0.55, 1.05, r()),
        le = lerp(0.1, 0.34, r()),
        d = [Math.cos(a), Math.sin(a)],
        pt = t => [d[0] * le * t * t + 0.03 * d[1] * Math.sin(t * 5), h * t, d[1] * le * t * t + 0.03 * d[0] * Math.sin(t * 4)],
        sw = t => t * t * 0.22 * h;
      s.skin('bark', 0.9, 0, 0);
      s.tube((far ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1]).map(pt), t => 0.014 * (1 - 0.45 * t), far ? 3 : 4, sw, 0.4);
      s.skin('leaf', 1, 0, 0);
      for (let i = 0; i < 4; i++) {
        const t = 0.22 + i * 0.19,
          p = pt(t),
          f = a + i * 2.4 + r(),
          e = [Math.cos(f), Math.sin(f)],
          q = [-e[1], e[0]],
          z = lerp(0.1, 0.17, r()),
          R = U3.map(u =>
            J3.map(j => {
              const w = (far ? 0.7 : Math.sin(Math.PI * (0.08 + 0.86 * u))) * z * 0.42;
              return [
                p[0] + e[0] * z * u * 1.2 + q[0] * w * j,
                p[1] + 0.05 * u - 0.1 * u * u + 0.02 * Math.abs(j),
                p[2] + e[1] * z * u * 1.2 + q[1] * w * j,
              ];
            }),
          );
        s.sheet(
          R,
          (u, j) => [j * 0.4, u * 0.5],
          () => sw(t),
          0.4,
        );
      }
      s.skin('petal', 1, 0, 1);
      const c = pt(1),
        sz = lerp(0.085, 0.135, r()),
        ax = nrm([d[0] * le * 1.2, h * 0.8, d[1] * le * 1.2]),
        X = nrm(crs(ax, [0, 0.2, 1])),
        Z = crs(X, ax);
      for (let i = 0; i < NP; i++) {
        const t = (i + 0.5) / NP,
          f = i * 2.39996,
          op = lerp(0.1, 1.3, Math.pow(t, 1.3)),
          wd = lerp(0.34, 0.74, t),
          ln = lerp(0.62, 1.15, t),
          R = U3.map(u =>
            J3.map(j => {
              const q = f + j * wd * (far ? 1.5 : 1) * (0.35 + 0.75 * Math.sin(Math.PI * (0.2 + 0.6 * u))),
                el = op * Math.pow(u, 1.1),
                rr = 0.05 + 0.16 * t + ln * Math.sin(el) * u * 0.9,
                hh = ln * Math.cos(el * 0.92) * u * (1 - 0.08 * j * j) - 0.1 * t - (u > 0.8 ? 0.13 * t : 0);
              return [
                c[0] + (X[0] * Math.cos(q) * rr + ax[0] * hh + Z[0] * Math.sin(q) * rr) * sz,
                c[1] + (X[1] * Math.cos(q) * rr + ax[1] * hh + Z[1] * Math.sin(q) * rr) * sz,
                c[2] + (X[2] * Math.cos(q) * rr + ax[2] * hh + Z[2] * Math.sin(q) * rr) * sz,
              ];
            }),
          );
        s.sheet(
          R,
          (u, j) => [0.1 + j * 0.22 + i * 0.11, u * 0.4],
          () => sw(1),
          0.12,
          u => (0.35 + 0.65 * u) * (0.7 + 0.3 * t),
        );
      }
    }
  },
  /** a pale flower that keeps a little of the moon */
  lily(s, r, far) {
    const n = 3;
    for (let k = 0; k < n; k++) {
      const a = (k / n) * TAU + r() * 2,
        h = lerp(0.3, 0.62, r()),
        le = lerp(0.08, 0.24, r()),
        d = [Math.cos(a), Math.sin(a)],
        pt = t => [d[0] * le * t * t, h * t * (1 - 0.12 * t), d[1] * le * t * t],
        sw = t => t * t * 0.3 * h;
      s.skin('leaf', 0.9, 0, 0);
      s.tube((far ? [0, 1] : [0, 0.5, 1]).map(pt), 0.006, 3, sw, 0.2);
      if (!far) {
        const R0 = [0, 0.5, 1].map(u =>
          [-1, 1].map(j => [
            d[1] * 0.018 * j * (1 - u * 0.9) + -d[0] * 0.22 * u * u,
            0.34 * u * (1 - 0.4 * u) * 1.2,
            -d[0] * 0.018 * j * (1 - u * 0.9) - d[1] * 0.22 * u * u,
          ]),
        );
        s.sheet(R0, (u, j) => [j * 0.1, u * 0.5], sw, 0.5);
      }
      s.skin('wax', 1, 0.38, 1);
      const c = pt(1);
      for (let i = 0; i < 6; i++) {
        const f = (i * TAU) / 6 + a,
          e = [Math.cos(f), Math.sin(f)],
          q = [-e[1], e[0]],
          R = (far ? [0, 1] : [0, 0.5, 1]).map(u =>
            [-1, 1].map(j => {
              const w = far ? 0.018 : [0.012, 0.024, 0.003][u * 2];
              return [c[0] + e[0] * 0.085 * u + q[0] * w * j, c[1] + 0.055 * Math.sin(u * 2.4), c[2] + e[1] * 0.085 * u + q[1] * w * j];
            }),
          );
        s.sheet(
          R,
          (u, j) => [j * 0.1, u * 0.2],
          () => sw(1),
          0.4,
          u => 0.7 + 0.3 * u,
        );
      }
    }
  },
  /** an end of candle, already half gone */
  candle(s, r, far) {
    s.skin('wax', 1, 0, 1);
    if (far)
      s.turned(
        [
          [0.075, 0],
          [0.06, 0.14],
          [0.056, 0.3],
          [0, 0.3],
        ],
        5,
        1,
        [0.02, 0.12, 0.8, 0.95],
      );
    else
      s.turned(
        [
          [0.085, 0],
          [0.066, 0.03],
          [0.058, 0.12],
          [0.062, 0.26],
          [0.052, 0.3],
          [0.02, 0.285],
          [0, 0.283],
        ],
        9,
        1,
        [0.02, 0.03, 0.1, 0.5, 0.85, 0.95, 0.95],
      );
  },
  /** a leaf of music, dog-eared */
  page(s, r, far) {
    s.skin('sheet');
    const R = (far ? [0, 1] : [0, 0.33, 0.66, 1]).map(i =>
      (far ? [0, 1] : [0, 0.5, 1]).map(j => [
        (j - 0.5) * 0.3,
        0.008 + 0.05 * Math.pow(Math.abs(j - 0.5) * 2, 3) * i + 0.045 * Math.pow(i, 4) * j + 0.012 * Math.sin(i * 5 + j * 3),
        (i - 0.5) * 0.42,
      ]),
    );
    s.sheet(
      R,
      (i, j) => [j * 0.5, i * 0.62],
      () => 0,
      0.2,
    );
  },
  book(s, r) {
    s.skin('paper', 1, 0, 1);
    s.box(0, 0.066, 0, 0.118, 0.007, 0.165, 0.46);
    s.box(0, 0.007, 0, 0.118, 0.007, 0.165, 0.46);
    s.box(-0.112, 0.037, 0, 0.007, 0.037, 0.165, 0.5);
    s.skin('sheet', 0.9, 0, 0);
    s.box(0.004, 0.037, 0, 0.106, 0.024, 0.155, 0.05);
  },
  shard(s, r) {
    s.skin('porcelain');
    const P = [
        [-0.5, 0, -0.3],
        [0.6, 0, -0.2],
        [0.1, 0, 0.55],
      ],
      q = P.map(p => [p[0] * 0.9, 0.1 + 0.1 * r(), p[2] * 0.9]),
      f = (a, b, c) => {
        const n = nrm(crs([b[0] - a[0], b[1] - a[1], b[2] - a[2]], [c[0] - a[0], c[1] - a[1], c[2] - a[2]]));
        s.tri(...[a, b, c].map(p => s.v(p, n, [p[0] * 0.1 + 0.3, p[2] * 0.1 + 0.3])));
      };
    f(q[0], q[2], q[1]);
    for (let i = 0; i < 3; i++) {
      const j = (i + 1) % 3;
      f(P[i], q[i], P[j]);
      f(q[i], q[j], P[j]);
    }
  },
  gear(s, r, far) {
    const n = far ? 8 : 12;
    s.skin('brass');
    const o = [];
    for (let i = 0; i < n; i++)
      for (const [k, q] of [
        [-0.28, 0.84],
        [-0.16, 1],
        [0.16, 1],
        [0.28, 0.84],
      ]) {
        const a = ((i + k) / n) * TAU;
        o.push([Math.cos(a) * q, Math.sin(a) * q, a]);
      }
    const m = o.length,
      h = 0.1;
    for (const y of [h, -h]) {
      const N = [0, Math.sign(y), 0],
        A = o.map(p => s.v([p[0], y, p[1]], N, [p[0] * 0.2, p[1] * 0.2])),
        B = o.map(p => s.v([Math.cos(p[2]) * 0.34, y, Math.sin(p[2]) * 0.34], N, [Math.cos(p[2]) * 0.07, Math.sin(p[2]) * 0.07]));
      for (let i = 0; i < m; i++) {
        const j = (i + 1) % m;
        if (y > 0) s.tri(A[i], B[i], B[j], A[i], B[j], A[j]);
        else s.tri(A[i], B[j], B[i], A[i], A[j], B[j]);
      }
    }
    for (let i = 0; i < m; i++) {
      const j = (i + 1) % m,
        a = o[i],
        b = o[j],
        N = nrm([a[0] + b[0], 0, a[1] + b[1]]),
        q = [
          [a, h],
          [b, h],
          [b, -h],
          [a, -h],
        ].map(([p, y]) => s.v([p[0], y, p[1]], N, [p[2] * 0.3, y]));
      s.tri(q[0], q[1], q[2], q[0], q[2], q[3]);
    }
  },
  cup(s, r) {
    s.skin('porcelain');
    s.turned(
      [
        [0.17, 0],
        [0.18, 0.012],
        [0.1, 0.016],
        [0.05, 0.022],
        [0.045, 0.035],
        [0.055, 0.042],
        [0.095, 0.075],
        [0.112, 0.125],
        [0.118, 0.135],
        [0.11, 0.132],
        [0.088, 0.08],
        [0.03, 0.055],
        [0, 0.054],
      ],
      12,
      0.5,
    );
  },
  /** a lily pad, and on some a flower */
  pad(s, r, far) {
    s.skin('leaf', 1, 0, 1);
    const o = s.v([0, 0.012, 0], [0, 1, 0], [0.5, 0.5]),
      n = far ? 7 : 13,
      A = [];
    for (let i = 0; i <= n; i++) {
      const a = 0.22 + (i / n) * (TAU - 0.44),
        q = 1 + 0.03 * Math.sin(i * 3);
      A.push(
        s.v([Math.cos(a) * q, 0.012 + 0.03 * Math.sin(i * 2.1) ** 2, Math.sin(a) * q], nrm([Math.cos(a) * 0.15, 1, Math.sin(a) * 0.15]), [
          0.5 + Math.cos(a) * 0.5,
          0.5 + Math.sin(a) * 0.5,
        ]),
      );
    }
    for (let i = 0; i < n; i++) s.tri(o, A[i + 1], A[i]);
  },
  lotus(s, r, far) {
    SHAPES.pad(s, r, far);
    s.skin('wax', 1, 0.34, 1);
    for (let i = far ? 5 : 0; i < (far ? 13 : 16); i++) {
      const g = i < 6 ? 0 : i < 11 ? 1 : 2,
        f = i * 2.39996,
        op = [0.25, 0.75, 1.15][g],
        ln = [0.34, 0.46, 0.52][g],
        e = [Math.cos(f), Math.sin(f)],
        q = [-e[1], e[0]],
        R = (far ? [0, 1] : [0, 0.5, 1]).map(u =>
          [-1, 1].map(j => {
            const w = far ? 0.06 : [0.03, 0.1, 0.012][u * 2];
            return [
              e[0] * (0.04 + ln * Math.sin(op) * u) + q[0] * w * j,
              0.03 + ln * Math.cos(op) * u + (u ? 0.02 : 0),
              e[1] * (0.04 + ln * Math.sin(op) * u) + q[1] * w * j,
            ];
          }),
        );
      s.sheet(
        R,
        (u, j) => [j * 0.1, u * 0.2],
        () => 0,
        0.25,
        u => 0.55 + 0.45 * u,
      );
    }
  },
  /** a moth at rest, wings opening and closing: x is across the wings */
  moth(s, r) {
    s.skin('marble');
    for (const d of [-1, 1]) {
      const P = [
          [0, 0, -0.3],
          [0.95 * d, 0, -0.62],
          [0.78 * d, 0, 0.18],
          [0.42 * d, 0, 0.7],
          [0, 0, 0.28],
        ],
        o = P.map(p => s.v([p[0], 0.05, p[2]], [0, 1, 0], [p[0] * 0.1 + 0.5, p[2] * 0.1 + 0.5], 0, 0.6 + 0.4 * Math.abs(p[0])));
      if (d > 0) s.tri(o[0], o[2], o[1], o[0], o[3], o[2], o[0], o[4], o[3]);
      else s.tri(o[0], o[1], o[2], o[0], o[2], o[3], o[0], o[3], o[4]);
    }
  },
  /** a key off a piano */
  key(s, r) {
    s.skin('porcelain');
    s.box(0, 0, 0, 0.11, 0.05, 0.62, 0.3);
  },
};
// ---------------------------------------------------------------- where things may stand
/** every triangle of the place, with what it is made of and how much of it there is */
class Field {
  constructor(L, data) {
    const a = unpack(L, data);
    this.t = [];
    for (const c of L.chunks) {
      if (c.far) continue;
      const P = a[c.k + 'p'],
        N = a[c.k + 'n'],
        I = a[c.k + 'i'],
        lo = c.lo,
        sp = [0, 1, 2].map(i => (c.hi[i] - c.lo[i]) / 65535),
        n = P.length / 4,
        X = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) X[i * 3 + k] = lo[k] + P[i * 4 + k] * sp[k];
      const m = I.length / 3,
        area = new Float32Array(m),
        ny = new Float32Array(m),
        lay = new Uint8Array(m);
      for (let i = 0; i < m; i++) {
        const p = I[i * 3] * 3,
          q = I[i * 3 + 1] * 3,
          r = I[i * 3 + 2] * 3,
          u = X[q] - X[p],
          v = X[q + 1] - X[p + 1],
          w = X[q + 2] - X[p + 2],
          x = X[r] - X[p],
          y = X[r + 1] - X[p + 1],
          z = X[r + 2] - X[p + 2],
          e = v * z - w * y,
          f = w * x - u * z,
          g = u * y - v * x,
          l = Math.hypot(e, f, g);
        area[i] = l / 2;
        ny[i] = l ? f / l : 0;
        lay[i] = N[(p / 3) * 4 + 3];
      }
      this.t.push({ X, N, I, L: a[c.k + 'l'], D: a[c.k + 'd'], area, ny, lay, m });
    }
  }
  /** about `per` places to the square metre over all that is made of `lay` and leans between lo and hi */
  each(lay, lo, hi, per, rnd, f) {
    const P = [0, 0, 0],
      N = [0, 0, 0],
      L = [0, 0, 0, 0];
    for (const c of this.t)
      for (let i = 0; i < c.m; i++) {
        if (!lay.has(c.lay[i]) || c.ny[i] < lo || c.ny[i] > hi) continue;
        let n = c.area[i] * per;
        n = Math.floor(n) + (rnd() < n % 1 ? 1 : 0);
        for (; n > 0; n--) {
          let u = rnd(),
            v = rnd();
          if (u + v > 1) {
            u = 1 - u;
            v = 1 - v;
          }
          const w = 1 - u - v,
            a = c.I[i * 3],
            b = c.I[i * 3 + 1],
            d = c.I[i * 3 + 2];
          for (let k = 0; k < 3; k++) {
            P[k] = c.X[a * 3 + k] * w + c.X[b * 3 + k] * u + c.X[d * 3 + k] * v;
            N[k] = c.N[a * 4 + k] * w + c.N[b * 4 + k] * u + c.N[d * 4 + k] * v;
          }
          for (let k = 0; k < 4; k++) L[k] = c.L[a * 4 + k] * w + c.L[b * 4 + k] * u + c.L[d * 4 + k] * v;
          const j = u > v ? (u > w ? b : a) : v > w ? d : a;
          f(P, nrm(N), L, c.D.subarray(j * 4, j * 4 + 4), c.lay[i]);
        }
      }
  }
}
/** turn y toward n, then about it by a */
function stand(n, a) {
  const c = Math.cos(a / 2),
    s = Math.sin(a / 2),
    w = 1 + n[1];
  let q = w < 1e-4 ? [1, 0, 0, 0] : [n[2], 0, -n[0], w];
  const l = Math.hypot(...q);
  q = q.map(x => x / l);
  return [q[0] * c - q[2] * s, q[1] * c + q[3] * s, q[2] * c + q[0] * s, q[3] * c - q[1] * s];
}
export class Grow {
  constructor(S, data) {
    this.S = S;
    this.L = S.L;
    this.k = S.G.gfx.tier.grow;
    this.all = [];
    this.f = new Field(S.L, data);
    this.flames = [];
    this.r = seeded(77);
    PLANT[S.id]?.(this);
    this.f = null;
    for (const k in this.pend) this.batch(k, this.pend[k]);
    this.pend = null;
  }
  set(...n) {
    return new Set(n.map(x => this.L.layers.indexOf(x)).filter(i => i >= 0));
  }
  /** a kind: its shape, how far off it is still drawn, how it moves */
  kind(name, o) {
    (this.pend = this.pend || {})[name] = { ...o, I: [] };
  }
  put(name, p, q, s, l, d, tint, glow = 0) {
    this.pend[name].I.push([p[0], p[1], p[2], s, q, l, d, tint, glow]);
  }
  /** distance to the nearest wall or post at that height, and whether the floor ends within r */
  near(p) {
    let m = 9;
    for (const w of this.S.ground.w) {
      if (p[1] > w.y + w.h || p[1] + 0.5 < w.y) continue;
      const dx = p[0] - w.x,
        dz = p[2] - w.z;
      let d;
      if (w.t === 'c') d = Math.hypot(dx, dz) - w.r;
      else {
        const lx = Math.abs(dx * w.c - dz * w.s) - w.hx,
          lz = Math.abs(dx * w.s + dz * w.c) - w.hz;
        d = Math.hypot(Math.max(lx, 0), Math.max(lz, 0)) + Math.min(Math.max(lx, lz), 0);
      }
      if (d < m) m = d;
    }
    return m;
  }
  /** on top of something that stands there, rather than on the ground beside it */
  atop(p) {
    for (const w of this.S.ground.w) {
      if (p[1] < w.y + 0.25) continue;
      const dx = p[0] - w.x,
        dz = p[2] - w.z;
      if (w.t === 'c' ? dx * dx + dz * dz < w.r * w.r : Math.abs(dx * w.c - dz * w.s) < w.hx && Math.abs(dx * w.s + dz * w.c) < w.hz) return true;
    }
    return false;
  }
  floor(x, z, y, step = 0.4) {
    return this.S.ground.height(x, z, y, step, 0);
  }
  rim(p, r) {
    for (let i = 0; i < 6; i++) {
      const a = (i * TAU) / 6;
      if (this.floor(p[0] + Math.cos(a) * r, p[2] + Math.sin(a) * r, p[1]) < p[1] - 0.5) return true;
    }
    return false;
  }
  /** lamplight at a place in the open, for things that hang there */
  at(p) {
    const E = [0, 0, 0],
      D = [0, 0, 0];
    for (const [x, y, z, r, g, b, R] of this.L.lights) {
      const d = [x - p[0], y - p[1], z - p[2]],
        l = Math.hypot(...d);
      if (l > R) continue;
      const w = ((1 - (l / R) ** 2) ** 2 / (1 + l * l * 0.35)) * 0.55,
        k = ((r * 0.3 + g * 0.59 + b * 0.11) * w) / Math.max(l, 0.1);
      E[0] += r * w;
      E[1] += g * w;
      E[2] += b * w;
      for (let i = 0; i < 3; i++) D[i] += d[i] * k;
    }
    const m = Math.hypot(...D),
      n = m > 1e-6 ? D.map(x => x / m) : [0, 1, 0],
      s = Math.abs(n[0]) + Math.abs(n[1]) + Math.abs(n[2]);
    let a = n[0] / s,
      c = n[2] / s;
    if (n[1] < 0) {
      const t = (1 - Math.abs(c)) * (a >= 0 ? 1 : -1);
      c = (1 - Math.abs(a)) * (c >= 0 ? 1 : -1);
      a = t;
    }
    return [
      [...E.map(e => Math.pow(Math.min(1, e / 8), 1 / 2.2) * 255), 225],
      [a * 127, c * 127, m > 1e-6 ? 80 : 0, 90],
    ];
  }
  batch(name, K) {
    if (!K.I.length) return;
    const form = far => {
        const s = new Shape(this.L.layers);
        SHAPES[K.shape || name](s, seeded(name.length * 131 + 7), far);
        return s.done();
      },
      bases = [form(false), form(true)],
      cells = new Map();
    for (const i of K.I) {
      const c = Math.floor(i[2] / CELL);
      if (!cells.has(c)) cells.set(c, []);
      cells.get(c).push(i);
    }
    const u = {
        uReach: { value: K.reach || 30 },
        uGrow: { value: new THREE.Vector4(K.wind || 0, K.push || 0, K.bob || 0, K.rate || 1) },
        uTurn: { value: new THREE.Vector4(K.spin || 0, K.flap || 0, K.close ?? 1, 0) },
      },
      mat = worldMat(u, '#define INST\n#define TWO\n', THREE.DoubleSide),
      sm = K.shadow ? worldShadow(u, '#define INST\n') : null;
    const small = !!K.wind || /petal|leaf|ivy|stone|shard/.test(name); // these can stand thinner where a phone is hard pressed
    for (const [c, L] of cells) {
      if (small)
        for (let i = L.length - 1; i > 0; i--) {
          const j = Math.floor(this.r() * (i + 1));
          [L[i], L[j]] = [L[j], L[i]];
        }
      const n = L.length,
        A = new Float32Array(n * 4),
        Q = new Int16Array(n * 4),
        E = new Uint8Array(n * 4),
        D = new Int8Array(n * 4),
        T = new Uint8Array(n * 4),
        lo = [1e9, 1e9, 1e9],
        hi = [-1e9, -1e9, -1e9];
      L.forEach((i, k) => {
        const o = k * 4;
        A.set([i[0], i[1], i[2], i[3]], o);
        for (let j = 0; j < 4; j++) {
          Q[o + j] = i[4][j] * 32767;
          E[o + j] = i[5][j];
          D[o + j] = i[6][j];
        }
        for (let j = 0; j < 3; j++) {
          T[o + j] = Math.sqrt(clamp(i[7][j] / 1.6)) * 255;
          lo[j] = Math.min(lo[j], i[j] - i[3]);
          hi[j] = Math.max(hi[j], i[j] + i[3]);
        }
        T[o + 3] = Math.sqrt(clamp(i[8] / 6)) * 255;
      });
      const at = (a, norm) => new THREE.InstancedBufferAttribute(a, 4, norm),
        I = { iA: at(A, false), iQ: at(Q, true), iL: at(E, true), iD: at(D, false), iT: at(T, true) },
        ball = new THREE.Sphere(
          new THREE.Vector3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2),
          Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2 + 1,
        );
      const G2 = bases.map(b => {
        const g = new THREE.InstancedBufferGeometry();
        for (const k of ['position', 'normal', 'uv', 'skin']) g.setAttribute(k, b[k]);
        g.setIndex(b.index);
        for (const k in I) g.setAttribute(k, I[k]);
        g.instanceCount = n;
        g.boundingSphere = ball;
        return g;
      });
      const m = new THREE.Mesh(G2[0], mat);
      if (sm) m.userData.sm = sm;
      m.matrixAutoUpdate = false;
      m.layers.set(FAR);
      this.S.grp.add(m);
      this.all.push({ m, name, near: G2[0], far: G2[1], z0: lo[2], z1: hi[2], reach: K.reach || 30, sm, mirror: K.mirror, n, small });
    }
  }
  update(z, eco = 0) {
    const thin = [1, 0.75, 0.5][eco],
      plain = FARTHER - eco * 1.5;
    for (const a of this.all) {
      const d = Math.max(a.z0 - z, z - a.z1, 0),
        m = a.m;
      m.visible = d < a.reach;
      if (!m.visible) continue;
      m.geometry = d < plain ? a.near : a.far;
      if (a.small) m.geometry.instanceCount = Math.ceil(a.n * thin);
      if (a.mirror) m.layers.set(d < 22 ? 0 : FAR);
      if (a.sm) m.userData.sm = d < 20 ? a.sm : null;
    }
  }
  dispose() {
    for (const a of this.all) {
      a.near.dispose();
      a.far.dispose();
    }
  }
}
// ---------------------------------------------------------------- the rules, place by place
const grey = (r, a, b) => {
    const k = lerp(a, b, r());
    return [k, k, k];
  },
  UP = [0, 1, 0];
const PLANT = {
  garden(g) {
    const r = g.r,
      k = g.k,
      F = g.f,
      floors = g.set('cobble', 'flag'),
      stone = g.set('flag', 'wall', 'marble'),
      P2 = p => [p[0], p[1], p[2]];
    g.kind('tuft', { reach: 34, wind: 1, push: 1, mirror: true, close: 1.4 });
    g.kind('ivy', { reach: 30, wind: 0.25, close: 0.9 });
    g.kind('petal', { reach: 26, close: 0.5 });
    g.kind('leaf', { reach: 24, close: 0.5 });
    g.kind('stone', { reach: 30, close: 0.8 });
    g.kind('rose', { reach: 38, wind: 0.6, push: 0.7, mirror: true, shadow: true, close: 1.4 });
    g.kind('lily', { reach: 34, wind: 0.8, push: 0.8, mirror: true, close: 1.2 });
    F.each(floors, 0.93, 1.01, 17 * k, r, (p, n, l, d) => {
      // grass where nobody walks: along the edges, at the foot of stones
      const c = cloud(p[0] * 0.33, p[2] * 0.33);
      if (c < 0.36 || p[1] < -8 || g.atop(p)) return;
      const wall = g.near(p);
      if (wall < -0.05) return;
      const e = wall < 0.4 || g.rim(p, 0.75);
      if (!e || r() > smooth(0.36, 0.62, c)) return;
      const s = lerp(0.26, 0.62, r()) * (0.7 + 0.6 * c),
        t = r();
      g.put('tuft', P2(p), stand(nrm([n[0] + (r() - 0.5) * 0.3, n[1], n[2] + (r() - 0.5) * 0.3]), r() * TAU), s, l, d, [
        lerp(0.72, 1.25, t),
        lerp(0.86, 1.1, t),
        lerp(0.8, 0.62, t),
      ]);
    });
    F.each(floors, 0.93, 1.01, 0.9 * k, r, (p, n, l, d) => {
      const w = g.near(p);
      if (w < 0 || p[1] < -8 || g.atop(p)) return;
      const c = cloud(p[0] * 0.21 + 40, p[2] * 0.21);
      if (!(w < 0.45 || g.rim(p, 0.8)) || c < 0.5) return;
      if (r() < 0.62) g.put('rose', P2(p), stand(UP, r() * TAU), lerp(0.75, 1.25, r()), l, d, r() < 0.8 ? [1.15, 1, 1] : [0.42, 0.35, 0.4]);
      else g.put('lily', P2(p), stand(UP, r() * TAU), lerp(0.8, 1.3, r()), l, d, [0.8, 0.95, 1.25], 1);
    });
    F.each(floors, 0.93, 1.01, 9 * k, r, (p, n, l, d) => {
      const c = cloud(p[0] * 0.28 - 9, p[2] * 0.28 + 5);
      if (r() > smooth(0.42, 0.8, c) * 0.9 + 0.03 || p[1] < -8) return;
      g.put(
        'petal',
        [p[0], p[1] + 0.004, p[2]],
        stand(nrm([n[0] + (r() - 0.5) * 0.5, n[1], n[2] + (r() - 0.5) * 0.5]), r() * TAU),
        lerp(0.04, 0.074, r()),
        l,
        d,
        r() < 0.85 ? [1.2, 1.1, 1.1] : [0.6, 0.5, 0.5],
      );
    });
    F.each(floors, 0.93, 1.01, 5 * k, r, (p, n, l, d) => {
      const a = l[3] / 255;
      if (r() > smooth(0.95, 0.62, a) * 0.9 + 0.04 || p[1] < -8) return;
      g.put(
        'leaf',
        [p[0], p[1] + 0.006, p[2]],
        stand(nrm([n[0] + (r() - 0.5) * 0.6, n[1], n[2] + (r() - 0.5) * 0.6]), r() * TAU),
        lerp(0.045, 0.085, r()),
        l,
        d,
        [lerp(1.2, 2.4, r()), lerp(0.9, 1.4, r()), 0.7],
      );
    });
    F.each(floors, 0.93, 1.01, 1.6 * k, r, (p, n, l, d) => {
      const w = g.near(p);
      if (w < -0.05 || p[1] < -8 || !(w < 0.5 || g.rim(p, 0.5)) || r() > 0.55) return;
      g.put(
        'stone',
        [p[0], p[1] - 0.01, p[2]],
        stand(nrm([r() - 0.5, 1, r() - 0.5]), r() * TAU),
        Math.pow(r(), 2.2) * 0.16 + 0.035,
        l,
        d,
        grey(r, 0.9, 1.5),
      );
    });
    F.each(stone, -0.35, 0.8, 26 * k, r, (p, n, l, d) => {
      // ivy climbs in patches, thickest low down
      const c = cloud(p[0] * 0.52 + p[2] * 0.31, p[1] * 0.38 + p[2] * 0.27);
      const fl = g.floor(p[0], p[2], p[1] + 0.2, 60),
        h = p[1] - (fl > -900 ? fl : p[1] - 2);
      if (c < 0.47 + h * 0.022 || h < -0.4 || p[1] < -3) return;
      if (r() > smooth(0.47, 0.66, c - h * 0.022)) return;
      const m = nrm([n[0] + (r() - 0.5) * 0.35, n[1] - 0.1 + (r() - 0.5) * 0.3, n[2] + (r() - 0.5) * 0.35]),
        t = r();
      g.put('ivy', P2(p), stand(m, r() * TAU), lerp(0.085, 0.165, r()), l, d, [lerp(0.7, 1.5, t * t), lerp(0.95, 1.05, t), lerp(0.75, 0.55, t)]);
    });
  },
  house(g) {
    const r = g.r,
      k = g.k,
      F = g.f,
      rug = g.L.layers.indexOf('rug'),
      lie = l => (l === rug ? 0.014 : 0.036),
      floors = g.set('parquet', 'check', 'rug', 'velvet'),
      Z = g.L.boss.z,
      P2 = p => [p[0], p[1], p[2]];
    g.kind('page', { reach: 34, close: 0.6 });
    g.kind('book', { reach: 36, mirror: true, shadow: true, close: 0.8 });
    g.kind('shard', { reach: 24, close: 0.5 });
    g.kind('petal', { reach: 24, close: 0.5 });
    g.kind('gear', { reach: 30, mirror: true, close: 0.8 });
    g.kind('candle', { reach: 44, mirror: true, close: 0.8 });
    g.kind('adrift', { shape: 'book', reach: 60, bob: 1.4, rate: 0.45, spin: 0.22, close: 2, mirror: true });
    g.kind('key', { reach: 60, bob: 1.1, rate: 0.5, spin: 0.18, close: 2 });
    g.kind('wheel', { shape: 'gear', reach: 80, spin: 1, close: 3 });
    g.kind('cup', { reach: 50, bob: 1.6, rate: 0.6, spin: 0.3, close: 2, mirror: true });
    const covers = [
        [1.1, 0.8, 0.8],
        [0.45, 0.7, 0.75],
        [0.8, 0.75, 0.55],
        [0.5, 0.45, 0.6],
        [0.35, 0.32, 0.34],
      ],
      cover = () => covers[Math.floor(r() * 5)];
    F.each(floors, 0.93, 1.01, 0.26 * k, r, (p, n, l, d, y) => {
      const w = g.near(p);
      if (w < 0.1 || p[1] < -0.5) return;
      const c = cloud(p[0] * 0.3, p[2] * 0.3 + 11);
      if (r() > smooth(0.35, 0.75, c)) return;
      g.put(
        'page',
        [p[0], p[1] + lie(y) + r() * 0.01, p[2]],
        stand(nrm([(r() - 0.5) * 0.08, 1, (r() - 0.5) * 0.08]), r() * TAU),
        lerp(0.72, 0.95, r()),
        l,
        d,
        grey(r, 0.62, 0.9),
      );
    });
    F.each(floors, 0.93, 1.01, 0.42 * k, r, (p, n, l, d) => {
      const w = g.near(p);
      if (w < 0.16 || w > 0.75 || p[1] < -0.5) return;
      const m = 1 + Math.floor(r() * r() * 6),
        a = r() * TAU;
      for (let i = 0; i < m; i++)
        g.put(
          'book',
          [p[0] + (r() - 0.5) * 0.05, p[1] + 0.012 + i * 0.075, p[2] + (r() - 0.5) * 0.05],
          stand(UP, a + (r() - 0.5) * 0.9),
          lerp(0.92, 1.12, r()),
          l,
          d,
          cover(),
        );
    });
    F.each(floors, 0.93, 1.01, 1.7 * k, r, (p, n, l, d, y) => {
      const c = cloud(p[0] * 0.45 + 20, p[2] * 0.45);
      if (c < 0.6 || p[1] < -0.5 || g.near(p) < 0.05) return;
      const t = r();
      if (t < 0.55)
        g.put(
          'shard',
          [p[0], p[1] + lie(y) - 0.014, p[2]],
          stand(nrm([(r() - 0.5) * 0.3, 1, (r() - 0.5) * 0.3]), r() * TAU),
          lerp(0.03, 0.11, r() * r()),
          l,
          d,
          [1, 1, 1],
        );
      else if (t < 0.8)
        g.put(
          'petal',
          [p[0], p[1] + lie(y) - 0.008, p[2]],
          stand(nrm([(r() - 0.5) * 0.5, 1, (r() - 0.5) * 0.5]), r() * TAU),
          lerp(0.04, 0.07, r()),
          l,
          d,
          [0.55, 0.42, 0.45],
        );
      else
        g.put(
          'gear',
          [p[0], p[1] + lie(y), p[2]],
          stand(nrm([(r() - 0.5) * 0.12, 1, (r() - 0.5) * 0.12]), r() * TAU),
          lerp(0.03, 0.1, r() * r()),
          l,
          d,
          [1.1, 1, 0.9],
        );
    });
    F.each(g.set('parquet', 'check'), 0.93, 1.01, 0.2 * k, r, (p, n, l, d) => {
      const w = g.near(p);
      if (w < 0.14 || w > 0.6 || p[1] < -0.5) return;
      for (let i = 0, m = 1 + Math.floor(r() * 4); i < m; i++) {
        const q = [p[0] + (r() - 0.5) * 0.34, p[1], p[2] + (r() - 0.5) * 0.34],
          s = lerp(0.55, 1.15, r());
        if (g.near(q) < 0.08) continue;
        g.put('candle', q, stand(UP, r() * TAU), s, [Math.max(l[0], 150), Math.max(l[1], 112), Math.max(l[2], 66), l[3]], d, [1, 0.96, 0.9], 1);
        g.flames.push([q[0], q[1] + 0.29 * s + 0.055, q[2], 0.15 + 0.05 * r(), 0]);
      }
    });
    // the void beside the path is full of the house's things
    const inside = (x, y, z) => {
      const f = g.floor(x, z, y + 5, 60);
      return f > -900 && y > f - 2.5 && y < f + 5.5;
    };
    for (let i = 0; i < 420 * k; i++) {
      const z = lerp(-6, Z + 10, r()),
        a = r() < 0.5 ? -1 : 1,
        x = a * lerp(3.4, 17, Math.pow(r(), 0.8)),
        y = lerp(-4, 9, r());
      if (inside(x, y, z)) continue;
      const [l, d] = g.at([x, y, z]),
        q = stand(nrm([r() - 0.5, r() - 0.5, r() - 0.5]), r() * TAU),
        t = r(),
        kz = g.L.keys.z;
      if (z > kz - 4 && z < kz + 30 && t < 0.75)
        g.put('key', [x, y, z], q, lerp(0.7, 1.3, r()), l, d, r() < 0.35 ? [0.05, 0.045, 0.05] : [1, 0.97, 0.9]);
      else if (t < 0.62) g.put('adrift', [x, y, z], q, lerp(1, 2.4, r()), l, d, cover());
      else if (t < 0.86) g.put('cup', [x, y, z], q, lerp(1, 1.9, r()), l, d, [1, 1, 1]);
      else g.put('key', [x, y, z], q, lerp(0.7, 1.3, r()), l, d, r() < 0.35 ? [0.05, 0.045, 0.05] : [1, 0.97, 0.9]);
    }
    for (let i = 0; i < 90 * k; i++) {
      const z = lerp(66, 98, r()),
        a = r() < 0.5 ? -1 : 1,
        x = a * lerp(6, 24, r()),
        y = lerp(-9, 12, r()),
        [l, d] = g.at([x * 0.6, y * 0.5 + 1, z]);
      g.put(
        'wheel',
        [x, y, z],
        stand(nrm([a * -1, (r() - 0.5) * 0.5, -0.35 + (r() - 0.5) * 0.5]), r() * TAU),
        lerp(0.5, 2.6, r() * r()),
        l.map((v, i) => (i < 3 ? Math.max(v, 40) : v)),
        d,
        [1, 0.92, 0.82],
      );
    }
  },
  choir(g) {
    const r = g.r,
      k = g.k,
      F = g.f,
      stone = g.set('flag', 'wall'),
      P2 = p => [p[0], p[1], p[2]],
      Zb = g.L.boss.z;
    g.kind('candle', { reach: 70, mirror: true, bob: 0.012, rate: 1.2, close: 0.8 });
    g.kind('pad', { reach: 40, mirror: true, bob: 0.01, close: 0.7 });
    g.kind('lotus', { reach: 46, mirror: true, bob: 0.01, close: 0.7 });
    g.kind('page', { reach: 34, bob: 0.006, close: 0.6 });
    g.kind('weed', { shape: 'ivy', reach: 28, wind: 0.3, close: 0.9 });
    g.kind('moth', { reach: 30, flap: 1, close: 0.7, mirror: true });
    g.kind('stone', { reach: 26, close: 0.8, mirror: true });
    g.kind('petal', { reach: 24, close: 0.5 });
    const open = (x, z, m) => {
      if (g.near([x, 0.1, z]) < 0.35) return false;
      const f = g.floor(x, z, 0.3, 0.4);
      if (f > 0.05) return false;
      if (f > -0.2) return m ? g.rim2(x, z, m) : false;
      return true;
    };
    g.rim2 = (x, z, m) => {
      for (let i = 0; i < 6; i++) {
        const a = (i * TAU) / 6;
        if (g.floor(x + Math.cos(a) * m, z + Math.sin(a) * m, 0.3, 0.4) < -900) return true;
      }
      return false;
    };
    // candles set on the black water, in drifts, farther than the eye can count
    for (let c = 0; c < 105 * k; c++) {
      const z = lerp(4, Zb + 22, r()),
        a = r() < 0.5 ? -1 : 1,
        x = a * lerp(3.9, 15.5, Math.pow(r(), 0.75)),
        m = 3 + Math.floor(r() * 7),
        R = lerp(0.5, 1.7, r());
      for (let i = 0; i < m; i++) {
        const f = r() * TAU,
          q = Math.sqrt(r()) * R,
          X = x + Math.cos(f) * q,
          Y = z + Math.sin(f) * q * 1.6;
        if (!open(X, Y, 0.5)) continue;
        const s = lerp(0.7, 1.35, r());
        g.put(
          'candle',
          [X, -0.02, Y],
          stand(nrm([(r() - 0.5) * 0.06, 1, (r() - 0.5) * 0.06]), r() * TAU),
          s,
          [150, 112, 70, 235],
          [0, 0, 0, 60],
          [1, 0.95, 0.88],
          1,
        );
        g.flames.push([X, 0.27 * s + 0.055, Y, 0.15 + 0.05 * r(), 0]);
      }
    }
    for (let c = 0; c < 120 * k; c++) {
      const z = lerp(4, Zb + 20, r()),
        a = r() < 0.5 ? -1 : 1,
        x = a * lerp(3.6, 14, Math.pow(r(), 0.8)),
        m = 2 + Math.floor(r() * 5);
      for (let i = 0; i < m; i++) {
        const X = x + (r() - 0.5) * 2.2,
          Y = z + (r() - 0.5) * 2.6;
        if (!open(X, Y, 0.6)) continue;
        const [l, d] = g.at([X, 0.3, Y]),
          f = r() < 0.3;
        g.put(
          f ? 'lotus' : 'pad',
          [X, 0.006, Y],
          stand(UP, r() * TAU),
          lerp(0.16, 0.36, r()) * (f ? 1.05 : 1),
          l,
          d,
          f ? [0.86, 0.92, 1.15] : [0.7, 0.95, 0.8],
          f ? 1 : 0,
        );
      }
    }
    for (let c = 0; c < 190 * k; c++) {
      const z = lerp(6, Zb + 12, r()),
        x = lerp(-9, 9, r()),
        f = g.floor(x, z, 0.3, 0.4);
      if (g.near([x, 0.1, z]) < 0.3 || f > 0.05) continue;
      const [l, d] = g.at([x, 0.3, z]);
      g.put('page', [x, 0.012, z], stand(nrm([(r() - 0.5) * 0.05, 1, (r() - 0.5) * 0.05]), r() * TAU), lerp(0.8, 1.1, r()), l, d, grey(r, 0.5, 0.8));
    }
    F.each(stone, -0.5, 0.8, 15 * k, r, (p, n, l, d) => {
      const c = cloud(p[0] * 0.6 + p[2] * 0.4, p[1] * 0.42 + p[2] * 0.2);
      if (p[1] < -0.1 || p[1] > 15 || c < 0.5 + Math.max(0, p[1] - 1) * 0.012) return;
      if (r() > smooth(0.5, 0.68, c)) return;
      const t = r();
      g.put('weed', P2(p), stand(nrm([n[0] + (r() - 0.5) * 0.3, n[1] - 0.2, n[2] + (r() - 0.5) * 0.3]), r() * TAU), lerp(0.09, 0.17, r()), l, d, [
        lerp(0.4, 0.9, t),
        lerp(0.85, 1.05, t),
        lerp(0.9, 0.8, t),
      ]);
    });
    F.each(stone, -0.7, 0.75, 0.55 * k, r, (p, n, l, d) => {
      if (p[1] < 0.6 || p[1] > 9) return;
      const c = cloud(p[0] * 0.4 - 8, p[2] * 0.4 + p[1] * 0.3);
      if (c < 0.52) return;
      g.put(
        'moth',
        [p[0] + n[0] * 0.02, p[1] + n[1] * 0.02, p[2] + n[2] * 0.02],
        stand(n, r() * TAU),
        lerp(0.05, 0.12, r()),
        l,
        d,
        [0.75, 0.78, 0.86],
        0.18,
      );
    });
    F.each(g.set('flag'), 0.93, 1.01, 1.2 * k, r, (p, n, l, d) => {
      if (p[1] < 0.2 || !(g.near(p) < 0.5 || g.rim(p, 0.5))) return;
      g.put(
        'stone',
        [p[0], p[1] - 0.01, p[2]],
        stand(nrm([r() - 0.5, 1, r() - 0.5]), r() * TAU),
        Math.pow(r(), 2.2) * 0.15 + 0.03,
        l,
        d,
        grey(r, 0.9, 1.4),
      );
    });
  },
};
// ---------------------------------------------------------------- birds about the towers
export function flock(n, c, R, H, size = 0.8, seed = 5) {
  const r = seeded(seed),
    g = new THREE.InstancedBufferGeometry();
  g.setAttribute(
    'position',
    new THREE.BufferAttribute(
      new Float32Array([
        0, 0, 0.5, 0.32, 0.02, 0.16, 0.95, 0.05, -0.1, 0.3, 0, -0.18, 0, 0, -0.62, -0.32, 0.02, 0.16, -0.95, 0.05, -0.1, -0.3, 0, -0.18,
      ]),
      3,
    ),
  );
  g.setIndex([0, 1, 4, 1, 3, 4, 1, 2, 3, 0, 4, 5, 5, 4, 7, 5, 7, 6]);
  const a = new Float32Array(n * 4);
  for (let i = 0; i < n * 4; i++) a[i] = r();
  g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4));
  g.instanceCount = n;
  const m = new THREE.Mesh(
    g,
    material(
      `in vec4 iA;uniform float uTime,uSize;uniform vec3 uC,uR;out vec3 w;void main(){float t=uTime*(.10+.05*iA.x)+iA.y*6.283;vec3 q=vec3(uR.x*(.35+.65*iA.z),uR.y,uR.z*(.35+.65*iA.z));vec3 c=uC+vec3(cos(t)*q.x,(iA.w-.5)*q.y+sin(t*2.3+iA.x*9.)*1.2,sin(t)*q.z),d=normalize(vec3(-sin(t)*q.x,cos(t*2.3+iA.x*9.)*1.5,cos(t)*q.z)),x=normalize(cross(vec3(0.,1.,0.),d)+vec3(0.,.35,0.)),y=cross(d,x);float f=sin(uTime*(5.+iA.x*3.)+iA.y*40.)*smoothstep(-.4,.5,sin(uTime*.6+iA.z*20.));vec3 p=position;p.y+=abs(p.x)*f*.62;p.x*=1.-.18*abs(f);w=c+(x*p.x+y*p.y+d*p.z)*uSize*(.7+.6*iA.x);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`,
      `in vec3 w;void main(){outC=vec4(fogit(uAmbT*.10,w),1.);}`,
      { uSize: { value: size }, uC: { value: new THREE.Vector3(...c) }, uR: { value: new THREE.Vector3(R, H, R) } },
      { side: THREE.DoubleSide },
    ),
  );
  m.frustumCulled = false;
  m.layers.set(FAR);
  return m;
}
