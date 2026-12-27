// Colour grading. For each place a cube of colour is worked out once: scene light goes in, counted in stops, and the finished picture comes out.
import * as THREE from '../lib/three.module.min.js';
const N = 32;
export const STOPS = [-9.5, 6.5]; // the range the cube covers, either side of 1
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
  mix = (a, b, t) => a + (b - a) * t;
const step = (a, b, x) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
/** the film: a long toe, a straight middle, a slow shoulder */
const film = x => {
  x *= 0.62;
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14));
};
const luma = c => c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
export const NEUTRAL = {
  wb: [1, 1, 1], // the light the film was balanced for
  cross: 0.3, // how far strong colours run toward white as they burn
  toe: 1, // above 1: deeper blacks
  contrast: 1,
  pivot: 0.4,
  shade: [0, 0, 0],
  tint: [0, 0, 0],
  split: [0.05, 0.55], // colour laid into the shadows and into the lights
  sat: 1,
  red: 1,
  cool: 1,
  warm: 1, // colour strength overall, and of crimson, of blues, of ambers
  black: [0, 0, 0],
  white: [1, 1, 1],
};
/** one colour of scene light to one colour on screen */
export function develop(c, o) {
  c = c.map((x, i) => x * o.wb[i]);
  // each layer of the film burns out by itself, which bleaches; keeping the hue does not. The truth is in between
  const m = Math.max(c[0], c[1], c[2], 1e-6),
    fm = film(m),
    a = c.map(film),
    h = c.map(x => (x / m) * fm);
  c = a.map((x, i) => mix(h[i], x, clamp(o.cross + 0.5 * step(0.6, 6, m))));
  c = c.map(x => Math.pow(x, 1 / 2.2));
  let l = luma(c);
  if (o.toe !== 1) {
    const k = Math.pow(clamp(l / 0.32), o.toe - 1),
      q = l < 0.32 ? k : 1;
    c = c.map(x => x * q);
    l = luma(c);
  }
  const s = x => {
    const d = x - o.pivot,
      r = d > 0 ? 1 - o.pivot : o.pivot,
      u = clamp(Math.abs(d) / r),
      e = 1 - Math.pow(1 - u, o.contrast);
    return o.pivot + Math.sign(d) * r * mix(u * o.contrast, e, step(0.3, 1, u));
  };
  if (o.contrast !== 1) {
    const k = s(l) / Math.max(l, 1e-4);
    c = c.map(x => mix(x * k, s(x), 0.45));
    l = luma(c);
  }
  // colour strength, by hue
  const mx = Math.max(...c),
    mn = Math.min(...c),
    ch = mx - mn;
  let hue = 0;
  if (ch > 1e-5) hue = mx === c[0] ? ((c[1] - c[2]) / ch + 6) % 6 : mx === c[1] ? (c[2] - c[0]) / ch + 2 : (c[0] - c[1]) / ch + 4;
  const near = (h0, w) => {
    let d = Math.abs(hue - h0);
    d = Math.min(d, 6 - d);
    return step(w, w * 0.35, d);
  };
  const st = o.sat * mix(1, o.red, near(5.95, 0.65)) * mix(1, o.warm, near(0.75, 0.7)) * mix(1, o.cool, near(3.7, 1.2));
  c = c.map(x => l + (x - l) * st);
  const lo = (1 - step(o.split[0], o.split[1], l)) * (1 - 0.8 * near(5.95, 0.9) * step(0.12, 0.5, ch / Math.max(mx, 1e-4))),
    hi = step(o.split[0] + 0.15, 1, l); // the shadows go blue, but what is crimson stays crimson
  c = c.map((x, i) => x + o.shade[i] * lo * (0.25 + Math.sqrt(clamp(l))) + o.tint[i] * hi * (0.3 + 0.7 * l));
  return c.map((x, i) => clamp(o.black[i] + x * (o.white[i] - o.black[i])));
}
export function cube(look = {}) {
  const o = { ...NEUTRAL, ...look },
    d = new Uint8Array(N * N * N * 4),
    [a, b] = STOPS,
    v = Array.from({ length: N }, (_, i) => Math.pow(2, a + ((b - a) * i) / (N - 1)) - Math.pow(2, a));
  for (let z = 0, k = 0; z < N; z++)
    for (let y = 0; y < N; y++)
      for (let x = 0; x < N; x++, k += 4) {
        const c = develop([v[x], v[y], v[z]], o);
        d[k] = c[0] * 255 + 0.5;
        d[k + 1] = c[1] * 255 + 0.5;
        d[k + 2] = c[2] * 255 + 0.5;
        d[k + 3] = 255;
      }
  const t = new THREE.Data3DTexture(d, N, N, N);
  t.format = THREE.RGBAFormat;
  t.type = THREE.UnsignedByteType;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping;
  t.unpackAlignment = 1;
  t.needsUpdate = true;
  return t;
}
export const GL_CUBE = `vec3 cube(sampler3D t,vec3 c){vec3 s=(log2(max(c,0.)+${Math.pow(2, STOPS[0]).toFixed(8)})-(${STOPS[0].toFixed(1)}))/${(STOPS[1] - STOPS[0]).toFixed(1)};return texture(t,clamp(s,0.,1.)*${((N - 1) / N).toFixed(6)}+${(0.5 / N).toFixed(6)}).rgb;}`;
