// Small moving objects made in code: bells, a gate, candles that remember, piano keys, drifting floors.
import { THREE, U, material } from './gfx.js';
import { v, clamp, lerp, TAU, smooth } from './mathx.js';
export function propMat(o = {}) {
  const u = {
    uAlb: { value: new THREE.Vector3(...(o.alb || [0.5, 0.5, 0.5])) },
    uMR: { value: new THREE.Vector4(o.metal || 0, o.rough ?? 0.5, o.uv || 1, o.nrm ?? 1) },
    uGl: { value: new THREE.Vector3(0, 0, 0) },
    uLay: { value: o.lay ?? -1 },
    uAo: { value: o.ao ?? 1 },
  };
  const vs = `in vec3 col;out vec3 w,n,C;out vec2 vUv;void main(){C=col;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;n=normalize(mat3(modelMatrix)*normal);vUv=uv;gl_Position=projectionMatrix*viewMatrix*p;}`;
  const m = material(
    vs,
    `in vec3 w,n,C;in vec2 vUv;uniform vec3 uAlb,uGl;uniform vec4 uMR;uniform float uLay,uAo;void main(){vec3 g=normalize(n);if(!gl_FrontFacing)g=-g;Surf s=surf(uAlb*C,g,uMR.y,uMR.x,uAo);if(uLay>=0.){vec3 t=texture(uTexC,vec3(vUv*uMR.z,uLay)).rgb;vec4 m=texture(uTexN,vec3(vUv*uMR.z,uLay));s.alb*=t;s.n=perturb(g,w,vUv*uMR.z,m.rg,uMR.w);s.rough=m.b;s.metal=smoothstep(.46,.54,m.a);s.ao*=clamp(m.a>.5?(m.a-.55)/.45:m.a/.45,0.,1.);}s.keen=-1.;float sh;vec3 c=lightit(s,w,g,sh);vec3 V=normalize(cameraPosition-w);c+=uRimC*pow(clamp(1.-dot(s.n,V),0.,1.),3.)*.45;c+=uGl*C*(.35+.65*pow(max(0.,dot(s.n,V)),.6));outC=vec4(fogit(c,w),1.);}`,
    u,
    { side: THREE.DoubleSide },
  );
  m.u = u;
  return m;
}
const SH = material(
  `void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}`,
  `void main(){outC=vec4(1.);}`,
  {},
  { side: THREE.DoubleSide },
);
export function prop(geo, o) {
  if (!geo.attributes.col) {
    const n = geo.attributes.position.count,
      a = new Float32Array(n * 3).fill(1);
    geo.setAttribute('col', new THREE.BufferAttribute(a, 3));
  }
  const m = new THREE.Mesh(geo, propMat(o));
  m.userData.sm = SH;
  m.matrixAutoUpdate = true;
  return m;
}
/** join simple geometries, each with a colour */
export function join(list) {
  const P = [],
    N = [],
    T = [],
    C = [],
    I = [];
  let o = 0;
  for (const [g, c] of list) {
    const p = g.attributes.position,
      n = g.attributes.normal,
      t = g.attributes.uv,
      x = g.index;
    for (let i = 0; i < p.count; i++) {
      P.push(p.getX(i), p.getY(i), p.getZ(i));
      N.push(n.getX(i), n.getY(i), n.getZ(i));
      T.push(t.getX(i), t.getY(i));
      C.push(...c);
    }
    if (x) for (let i = 0; i < x.count; i++) I.push(x.getX(i) + o);
    else for (let i = 0; i < p.count; i++) I.push(i + o);
    o += p.count;
    g.dispose();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(T, 2));
  g.setAttribute('col', new THREE.Float32BufferAttribute(C, 3));
  g.setIndex(I);
  return g;
}
const cyl = (r0, r1, h, x = 0, y = 0, z = 0, s = 12, o = false) => {
    const g = new THREE.CylinderGeometry(r1, r0, h, s, 1, o);
    g.translate(x, y + h / 2, z);
    return g;
  },
  box = (w, h, d, x = 0, y = 0, z = 0) => {
    const g = new THREE.BoxGeometry(w, h, d);
    g.translate(x, y, z);
    return g;
  };
export { cyl, box };
export function bell(s = 1) {
  const L = [
    [0.02, 0],
    [0.1, -0.01],
    [0.13, -0.05],
    [0.145, -0.14],
    [0.17, -0.3],
    [0.22, -0.44],
    [0.3, -0.55],
    [0.335, -0.6],
    [0.33, -0.63],
    [0.3, -0.62],
    [0.26, -0.55],
    [0.19, -0.44],
    [0.14, -0.3],
    [0.11, -0.12],
    [0, -0.08],
  ].map(p => new THREE.Vector2(p[0] * s, p[1] * s));
  const g = new THREE.LatheGeometry(L, 22);
  g.computeVertexNormals();
  const cl = new THREE.SphereGeometry(0.07 * s, 10, 8);
  cl.translate(0, -0.6 * s, 0);
  return prop(
    join([
      [g, [1, 1, 1]],
      [cl, [0.5, 0.5, 0.5]],
      [cyl(0.05 * s, 0.05 * s, 0.1 * s, 0, -0.02 * s, 0, 8), [0.7, 0.7, 0.7]],
    ]),
    { alb: [0.62, 0.42, 0.2], metal: 0.92, rough: 0.34 },
  );
}
export function gate(w, h) {
  const L = [],
    D = [1, 1, 1];
  for (let i = 0; i < 9; i++) {
    const x = lerp(-w, w, i / 8),
      t = h * (0.8 + 0.2 * Math.cos(((i - 4) / 4) * 1.3));
    L.push([cyl(0.032, 0.032, t, x, 0, 0, 7), D], [cyl(0.055, 0.001, 0.24, x, t, 0, 7), D]);
  }
  for (const y of [0.35, h * 0.42, h * 0.74]) L.push([box(w * 2, 0.07, 0.05, 0, y, 0), D]);
  for (let i = 0; i < 4; i++) {
    const g = new THREE.TorusGeometry(w * 0.22, 0.022, 6, 18);
    g.translate(lerp(-w * 0.72, w * 0.72, i / 3), h * 0.58, 0);
    L.push([g, D]);
  }
  return prop(join(L), { alb: [0.075, 0.07, 0.085], metal: 0.8, rough: 0.42 });
}
export function candle(n = 5) {
  const L = [],
    T = [];
  const R = i => {
    const x = Math.sin(i * 91.7) * 9871.3;
    return x - Math.floor(x);
  };
  for (let i = 0; i < n; i++) {
    const a = i * 2.4,
      r = i ? 0.16 + 0.08 * R(i) : 0,
      h = i ? 0.16 + 0.34 * R(i + 5) : 0.62,
      w = i ? 0.05 + 0.03 * R(i + 9) : 0.085,
      x = Math.cos(a) * r,
      z = Math.sin(a) * r;
    L.push([cyl(w * 1.25, w, h, x, 0, z, 10), [1, 0.93, 0.8]], [cyl(w * 1.8, w * 1.3, 0.03, x, 0, z, 10), [0.9, 0.82, 0.7]]);
    T.push([x, h + 0.07, z, i ? 0.16 : 0.24]);
  }
  const m = prop(join(L), { alb: [0.8, 0.7, 0.55], rough: 0.35 });
  m.userData.tips = T;
  return m;
}
/** Wren's music box: walnut, brass, and a comb with one tooth gone */
export function musicBox(wood = -1) {
  const g = new THREE.Group(),
    W = [],
    B = [],
    w = [1, 0.8, 0.72],
    w2 = [1.35, 1.05, 0.92],
    b = [1, 0.8, 0.46],
    st = [0.92, 0.95, 1.05],
    bx = (L, c, ...a) => L.push([box(...a), c]);
  bx(W, w, 0.64, 0.03, 0.44, 0, 0.055, 0);
  bx(W, w, 0.64, 0.17, 0.022, 0, 0.15, 0.209);
  bx(W, w, 0.64, 0.17, 0.022, 0, 0.15, -0.209);
  bx(W, w, 0.022, 0.17, 0.4, 0.309, 0.15, 0);
  bx(W, w, 0.022, 0.17, 0.4, -0.309, 0.15, 0);
  bx(W, w2, 0.7, 0.028, 0.5, 0, 0.03, 0);
  bx(W, w2, 0.675, 0.018, 0.475, 0, 0.058, 0);
  for (const [x, z, a, c] of [
    [0, 0.214, 0.67, 0.03],
    [0, -0.214, 0.67, 0.03],
  ])
    bx(W, w2, a, 0.016, c, x, 0.24, z);
  for (const s of [-1, 1]) bx(W, w2, 0.03, 0.016, 0.458, s * 0.32, 0.24, 0);
  const lid = (geo, c) => {
    geo.translate(0, 0, 0.225);
    geo.rotateX(-1.86);
    geo.translate(0, 0.25, -0.222);
    return [geo, c];
  };
  {
    const L = (...a) => box(...a);
    W.push(lid(L(0.67, 0.03, 0.455, 0, 0.018, 0), w), lid(L(0.7, 0.014, 0.485, 0, 0.038, 0), w2), lid(L(0.52, 0.01, 0.31, 0, 0.05, 0), w));
    B.push(lid(L(0.6, 0.004, 0.385, 0, 0.0015, 0), [0.52, 0.1, 0.13]));
    const m = new THREE.CylinderGeometry(0.115, 0.115, 0.006, 36);
    m.scale(1, 1, 1.25);
    m.translate(0, -0.001, 0);
    B.push(lid(m, [1.2, 1.25, 1.3]));
    const r = new THREE.TorusGeometry(0.118, 0.008, 8, 40);
    r.rotateX(Math.PI / 2);
    r.scale(1, 1, 1.25);
    r.translate(0, -0.002, 0);
    B.push(lid(r, b));
  }
  bx(B, [0.75, 0.6, 0.36], 0.59, 0.012, 0.37, 0, 0.1, 0);
  const cy = new THREE.CylinderGeometry(0.052, 0.052, 0.4, 28);
  cy.rotateZ(Math.PI / 2);
  cy.translate(-0.03, 0.185, -0.035);
  B.push([cy, b]);
  for (const x of [-0.235, 0.175]) {
    const e = new THREE.CylinderGeometry(0.066, 0.066, 0.012, 26);
    e.rotateZ(Math.PI / 2);
    e.translate(x, 0.185, -0.035);
    B.push([e, [1.15, 0.95, 0.58]]);
    bx(B, b, 0.02, 0.09, 0.05, x + (x < 0 ? -0.02 : 0.02), 0.145, -0.035);
  }
  const R = i => {
    const q = Math.sin(i * 91.7) * 9871.3;
    return q - Math.floor(q);
  };
  for (let i = 0; i < 110; i++) {
    const p = new THREE.ConeGeometry(0.003, 0.013, 4);
    p.translate(0, 0.056, 0);
    p.rotateX(R(i) * TAU);
    p.translate(-0.215 + Math.floor(R(i + 40) * 18) * 0.0215, 0.185, -0.035);
    B.push([p, [1.3, 1.1, 0.7]]);
  }
  for (let i = 0; i < 18; i++) {
    const l = 0.115 - i * 0.0026,
      x = -0.215 + i * 0.0215,
      y = 0.192;
    if (i === 12) {
      bx(B, st, 0.0165, 0.006, 0.022, x, y, 0.1);
      continue;
    }
    bx(B, st, 0.0165, 0.006, l, x, y, 0.111 - l / 2);
  }
  bx(B, b, 0.42, 0.022, 0.045, -0.03, 0.188, 0.13);
  bx(B, b, 0.42, 0.075, 0.03, -0.03, 0.14, 0.135);
  for (const x of [-0.18, -0.03, 0.12]) {
    const c = cyl(0.01, 0.01, 0.012, x, 0.197, 0.132, 10);
    B.push([c, [0.7, 0.55, 0.35]]);
  }
  for (const sx of [-1, 1])
    for (const sz of [-1, 1]) {
      const f = new THREE.SphereGeometry(0.026, 12, 8);
      f.translate(sx * 0.3, 0.012, sz * 0.2);
      B.push([f, b]);
      bx(B, b, 0.035, 0.05, 0.035, sx * 0.322, 0.215, sz * 0.222);
      bx(B, b, 0.035, 0.04, 0.035, sx * 0.322, 0.085, sz * 0.222);
    }
  {
    const e = new THREE.CylinderGeometry(0.038, 0.038, 0.01, 20);
    e.rotateX(Math.PI / 2);
    e.translate(0, 0.155, 0.224);
    B.push([e, b]);
    const h = new THREE.TorusGeometry(0.02, 0.005, 6, 18);
    h.translate(0, 0.155, 0.231);
    B.push([h, [1.3, 1.1, 0.7]]);
  }
  const k = [];
  {
    const s = new THREE.CylinderGeometry(0.008, 0.008, 0.09, 8);
    s.rotateZ(Math.PI / 2);
    s.translate(0.045, 0, 0);
    k.push([s, b]);
    for (const q of [-1, 1]) {
      const t = new THREE.TorusGeometry(0.024, 0.006, 6, 18);
      t.rotateY(Math.PI / 2);
      t.translate(0.092, q * 0.026, 0);
      k.push([t, b]);
    }
  }
  const M = { alb: [1, 0.86, 0.62], metal: 0.85, rough: 0.3 },
    wm = prop(join(W), { alb: wood >= 0 ? [2.1, 1.7, 1.55] : [0.2, 0.085, 0.06], rough: 0.42, lay: wood, uv: 1.4, nrm: 0.5 }),
    bm = prop(join(B), M),
    key = prop(join(k), M);
  key.position.set(0.322, 0.165, -0.035);
  g.add(wm, bm, key);
  g.userData.key = key;
  return g;
}
