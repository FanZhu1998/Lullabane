export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x),
  lerp = (a, b, t) => a + (b - a) * t,
  smooth = (a, b, x) => {
    const t = clamp((x - a) / (b - a));
    return t * t * (3 - 2 * t);
  };
export const TAU = Math.PI * 2,
  rnd = (a = 1, b) => (b === undefined ? Math.random() * a : a + Math.random() * (b - a)),
  damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt)),
  pick = a => a[(Math.random() * a.length) | 0];
export const angd = (a, b) => {
  let d = (b - a) % TAU;
  if (d > Math.PI) d -= TAU;
  if (d < -Math.PI) d += TAU;
  return d;
};
// tiny vector + quaternion helpers on plain arrays (no garbage-heavy classes in the hot path)
export const v = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: a => Math.hypot(a[0], a[1], a[2]),
  norm: a => {
    const l = Math.hypot(a[0], a[1], a[2]) || 1;
    return [a[0] / l, a[1] / l, a[2] / l];
  },
  lerp: (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)],
  dist: (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]),
};
export const q = {
  id: () => [0, 0, 0, 1],
  mul: (a, b) => [
    a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
    a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
    a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
    a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
  ],
  inv: a => [-a[0], -a[1], -a[2], a[3]],
  rot: (a, p) => {
    const x = a[0],
      y = a[1],
      z = a[2],
      w = a[3],
      tx = 2 * (y * p[2] - z * p[1]),
      ty = 2 * (z * p[0] - x * p[2]),
      tz = 2 * (x * p[1] - y * p[0]);
    return [p[0] + w * tx + y * tz - z * ty, p[1] + w * ty + z * tx - x * tz, p[2] + w * tz + x * ty - y * tx];
  },
  axis: (ax, a) => {
    const s = Math.sin(a / 2);
    return [ax[0] * s, ax[1] * s, ax[2] * s, Math.cos(a / 2)];
  },
  euler: (x, y, z) => q.mul(q.mul(q.axis([0, 1, 0], y), q.axis([1, 0, 0], x)), q.axis([0, 0, 1], z)), // yaw, pitch, roll
  slerp: (a, b, t) => {
    let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3],
      s = 1;
    if (d < 0) {
      d = -d;
      s = -1;
    }
    const r = [0, 0, 0, 0];
    let l = 0;
    for (let i = 0; i < 4; i++) {
      r[i] = a[i] * (1 - t) + b[i] * s * t;
      l += r[i] * r[i];
    }
    l = 1 / Math.sqrt(l);
    return [r[0] * l, r[1] * l, r[2] * l, r[3] * l];
  },
  to: (a, b) => {
    const c = v.cross(a, b),
      w = 1 + v.dot(a, b);
    if (w < 1e-5) {
      const o = Math.abs(a[0]) < 0.8 ? [1, 0, 0] : [0, 1, 0],
        k = v.norm(v.cross(a, o));
      return [k[0], k[1], k[2], 0];
    }
    const l = 1 / Math.hypot(c[0], c[1], c[2], w);
    return [c[0] * l, c[1] * l, c[2] * l, w * l];
  },
  basis: (x, y, z) => {
    const t = x[0] + y[1] + z[2];
    let r;
    if (t > 0) {
      const s = Math.sqrt(t + 1) * 2;
      r = [(y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4];
    } else if (x[0] > y[1] && x[0] > z[2]) {
      const s = Math.sqrt(1 + x[0] - y[1] - z[2]) * 2;
      r = [s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s];
    } else if (y[1] > z[2]) {
      const s = Math.sqrt(1 + y[1] - x[0] - z[2]) * 2;
      r = [(y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s];
    } else {
      const s = Math.sqrt(1 + z[2] - x[0] - y[1]) * 2;
      r = [(z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s];
    }
    return r;
  },
  frame: (d, p) => {
    const z = v.norm(d);
    let x = v.cross(p, z);
    if (v.len(x) < 1e-4) x = v.cross([0.123, 1, 0.31], z);
    x = v.norm(x);
    return q.basis(x, v.cross(z, x), z);
  }, // rotation whose +z is d and +y leans to p
};
export function hermite(keys, t, get) {
  // keys sorted by .t ; monotone-ish catmull on uneven times
  let i = 0;
  const n = keys.length;
  if (t <= keys[0].t) return get(keys[0]);
  if (t >= keys[n - 1].t) return get(keys[n - 1]);
  while (keys[i + 1].t < t) i++;
  const a = keys[i],
    b = keys[i + 1],
    h = b.t - a.t,
    u = (t - a.t) / h,
    A = get(a),
    B = get(b),
    p = keys[i - 1],
    s = keys[i + 2],
    out = new Array(A.length),
    u2 = u * u,
    u3 = u2 * u;
  for (let k = 0; k < A.length; k++) {
    const m0 = p ? ((B[k] - get(p)[k]) / (b.t - p.t)) * h : B[k] - A[k],
      m1 = s ? ((get(s)[k] - A[k]) / (s.t - a.t)) * h : (B[k] - A[k]) * 0.2;
    out[k] = (2 * u3 - 3 * u2 + 1) * A[k] + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * B[k] + (u3 - u2) * m1;
  }
  return out;
}
/** draw every number in o towards its twin in t the way a spring would: a little past it, and back. w: how quick, z: how soon it settles */
export function settle(o, t, w, dt, z = 0.62) {
  const V = o._v || (o._v = {}),
    n = Math.max(1, Math.ceil((dt * w) / 0.35)),
    h = dt / n,
    k1 = w * w,
    k2 = 2 * z * w;
  for (const k in t) {
    const b = t[k];
    if (o[k] === undefined) o[k] = Array.isArray(b) ? b.slice() : b;
    if (V[k] === undefined) V[k] = Array.isArray(b) ? b.map(() => 0) : 0;
    if (Array.isArray(b)) {
      const a = o[k],
        q_ = V[k];
      for (let i = 0; i < b.length; i++) {
        let x = a[i],
          y = q_[i];
        for (let s = 0; s < n; s++) {
          y += (k1 * (b[i] - x) - k2 * y) * h;
          x += y * h;
        }
        a[i] = x;
        q_[i] = y;
      }
    } else {
      let x = o[k],
        y = V[k];
      for (let s = 0; s < n; s++) {
        y += (k1 * (b - x) - k2 * y) * h;
        x += y * h;
      }
      o[k] = x;
      V[k] = y;
    }
  }
  return o;
}
