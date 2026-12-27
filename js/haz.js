// Things that can hurt: marked ground, travelling rings, sweeping hands, slow songs in the air. And what Ottilie sends back.
import { THREE, U, material } from './gfx.js';
import { v, clamp, lerp, rnd, TAU, angd, smooth, damp } from './mathx.js';
import { T } from './fx.js';
const RED = [1.7, 0.07, 0.1];
export class Haz {
  constructor(G) {
    this.G = G;
    this.l = [];
    this.orbs = [];
    this.shots = [];
    // thorns that burst from the floor
    const P = [],
      N = [],
      K = [],
      rng = s => {
        const x = Math.sin(s * 127.1) * 43758.5453;
        return x - Math.floor(x);
      };
    for (let i = 0; i < 9; i++) {
      // hooked canes, thick at the foot
      const a = (i / 9) * TAU + rng(i) * 0.6,
        r = i ? 0.22 + 0.42 * rng(i + 9) : 0,
        h = i ? 0.9 + 1.0 * rng(i + 20) : 2.3,
        w = i ? 0.085 + 0.05 * rng(i + 3) : 0.15,
        dir = [Math.sin(a), 0, Math.cos(a)],
        bend = i ? 0.3 + 0.25 * rng(i + 31) : 0.12,
        pt = t => [dir[0] * (r + h * bend * t * t), -0.15 + (h + 0.15) * t * (1 - 0.12 * t), dir[2] * (r + h * bend * t * t)],
        R = 5,
        S = [0, 0.3, 0.62, 1];
      for (let j = 0; j < R; j++)
        for (let k = 0; k < 3; k++) {
          const q = (t, m) => {
              const c = pt(t),
                rr = w * (1 - t) * (1 + 0.3 * (1 - t)),
                z = (m / R) * TAU;
              return [c[0] + Math.cos(z) * rr, c[1], c[2] + Math.sin(z) * rr];
            },
            A = q(S[k], j),
            B = q(S[k], j + 1),
            C = q(S[k + 1], j),
            D = q(S[k + 1], j + 1),
            T3 =
              k < 2
                ? [
                    [A, C, B, S[k], S[k + 1], S[k]],
                    [B, C, D, S[k], S[k + 1], S[k + 1]],
                  ]
                : [[A, C, B, S[k], 1, S[k]]];
          for (const [x, y, z, k0, k1, k2] of T3) {
            let nn = v.norm(v.cross(v.sub(y, x), v.sub(z, x)));
            const m = v.mul(v.add(v.add(x, y), z), 1 / 3),
              c = pt((k0 + k1 + k2) / 3);
            if (v.dot(nn, v.sub(m, c)) < 0) nn = v.mul(nn, -1);
            P.push(...x, ...y, ...z);
            for (let u = 0; u < 3; u++) N.push(...nn);
            K.push(k0, k1, k2);
          }
        }
    }
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(N), 3));
    g.setAttribute('k', new THREE.BufferAttribute(new Float32Array(K), 1));
    this.tN = 40;
    this.tA = new Float32Array(this.tN * 4);
    this.tB = new Float32Array(this.tN * 2);
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(this.tA, 4).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('iB', new THREE.InstancedBufferAttribute(this.tB, 2).setUsage(THREE.DynamicDrawUsage));
    g.instanceCount = 0;
    this.tg = g;
    this.th = [];
    const vs = `in float k;in vec4 iA;in vec2 iB;out vec3 w,n;out float K;void main(){K=k;float c=cos(iB.y),s=sin(iB.y);vec3 p=position*vec3(1.,iB.x,1.)*iA.w;p=vec3(c*p.x+s*p.z,p.y,-s*p.x+c*p.z);n=vec3(c*normal.x+s*normal.z,normal.y,-s*normal.x+c*normal.z);w=iA.xyz+p;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`;
    const m = new THREE.Mesh(
      g,
      material(
        vs,
        `in vec3 w,n;in float K;void main(){float k=clamp(K,0.,1.);Surf s=surf(mix(vec3(.075,.050,.052),vec3(.42,.015,.03),smoothstep(.45,1.,k)),normalize(n),.40,0.,.35+.65*k);s.wrap=.2;s.keen=-1.;float sh;vec3 c=lightit(s,w,s.n,sh);vec3 V=normalize(cameraPosition-w);c+=uRimC*pow(max(0.,1.-abs(dot(s.n,V))),3.)*.30*k+vec3(1.1,.03,.05)*pow(k,5.);outC=vec4(fogit(c,w),1.);}`,
        {},
        { side: THREE.DoubleSide },
      ),
    );
    m.frustumCulled = false;
    G.gfx.scene.add(m);
  }
  clear() {
    for (const e of this.l) if (e.k === 'h') for (const d of e.d) d.t = 999.01;
    for (const o of this.orbs) this.kill(o);
    for (const o of this.shots) this.end(o);
    this.l = [];
    this.orbs = [];
    this.shots = [];
    this.th = [];
    this.tg.instanceCount = 0;
  }
  thorn(p, s = 1, l = 0.9) {
    this.th.push({ p: p.slice(), s, l, t: 0, y: rnd(TAU) });
    if (this.th.length > this.tN) this.th.shift();
  }
  // ---- shapes on the ground. delay = warning time
  circle(p, r, delay, dmg, o = {}) {
    this.G.fx.sigil(0, p, r, r, delay, { c: o.c || RED });
    this.l.push({ k: 'c', p: p.slice(), r, t: delay, dmg, o });
  }
  line(p, yaw, w, len, delay, dmg, o = {}) {
    this.G.fx.sigil(2, p, w, len / 2, delay, { yaw, c: o.c || RED });
    this.l.push({ k: 'l', p: p.slice(), yaw, w, len, t: delay, dmg, o });
  }
  cone(p, yaw, ang, r, delay, dmg, o = {}) {
    this.G.fx.sigil(3, p, r, r, delay, { yaw, ang, c: o.c || RED });
    this.l.push({ k: 'v', p: p.slice(), yaw, ang, r, t: delay, dmg, o });
  }
  ring(p, r1, time, dmg, o = {}) {
    this.G.fx.sigil(1, p, r1, r1, time, { c: o.c || RED, o: 0.1 });
    if (o.wall !== false) this.G.fx.ring(p, 0.4, r1, o.h || 0.9, time, o.c || RED, 1, true);
    this.l.push({ k: 'r', p: p.slice(), r1, t: 0, l: time, dmg, o, live: true, hit: false });
  }
  /** arms of a clock: sweep round a centre, jump them */
  hand(p, len, a0, w, time, dmg, o = {}) {
    const e = { k: 'h', p: p.slice(), len, a: a0, w, t: 0, l: time, dmg, o, live: true, cd: 0, n: o.n || 1 };
    e.d = [];
    for (let i = 0; i < e.n; i++) e.d.push(this.G.fx.sigil(2, p, 0.34, len / 2, 999, { yaw: a0 + (i * TAU) / e.n, c: o.c || RED, o: 0.1 }));
    this.l.push(e);
    return e;
  }
  orb(p, vel, o = {}) {
    const fx = this.G.fx,
      c = o.c || [2.2, 0.3, 0.32];
    const e = { p: p.slice(), v: vel.slice(), t: 0, l: o.l || 6, r: o.r || 0.42, dmg: o.dmg ?? 1, home: o.home || 0, sp: v.len(vel), o, c };
    e.a = fx.add({ ty: T.GLOW, p, l: 99, s: (o.s || 0.3) * 2.5, c: v.mul(c, 0.55), a: 0.9 });
    e.b = fx.add({ ty: o.ty ?? T.NOTE, p, l: 99, s: o.s || 0.3, c, sp: o.spin || 0, r: o.ty === undefined ? rnd(-0.3, 0.3) : rnd(TAU) });
    this.orbs.push(e);
    return e;
  }
  kill(e) {
    for (const k of ['a', 'b'])
      if (e[k]) {
        e[k].t = e[k].l;
        e[k] = null;
      }
    e.dead = true;
  }
  /** the blade can cut a song out of the air */
  cut(p, r) {
    let n = 0;
    for (const e of this.orbs)
      if (!e.dead && !e.o.hard && Math.hypot(e.p[0] - p[0], e.p[2] - p[2]) < r + e.r && Math.abs(e.p[1] - p[1] - 1) < 1.7) {
        const G = this.G;
        n++;
        this.kill(e);
        G.fx.touch(e.p, [0.95, 0.75, 1.35], 0.42);
        for (let i = 0; i < 7; i++) G.fx.add({ ty: T.SPARK, p: e.p, v: [rnd(-5, 5), rnd(-1, 6), rnd(-5, 5)], l: 0.3, s: 0.07, c: e.c, g: 8 });
        G.au.box(3 + (this.cc = ((this.cc || 0) + 1) % 6), 0.5);
        G.hero.gain(1.6);
      }
    return n;
  }
  hits(e, h) {
    const p = h.p,
      dx = p[0] - e.p[0],
      dz = p[2] - e.p[2],
      hi = e.o.hi ?? 2.4;
    if (p[1] - e.p[1] > hi || p[1] - e.p[1] < -1.5) return false;
    if (e.k === 'c') return dx * dx + dz * dz < (e.r + 0.18) ** 2;
    if (e.k === 'l') {
      const s = Math.sin(e.yaw),
        c = Math.cos(e.yaw),
        f = dx * s + dz * c,
        l = dx * c - dz * s;
      return f > -0.3 && f < e.len + 0.2 && Math.abs(l) < e.w + 0.2;
    }
    if (e.k === 'v') {
      const d = Math.hypot(dx, dz);
      return d < e.r + 0.2 && (d < 0.7 || Math.abs(angd(e.yaw, Math.atan2(dx, dz))) < e.ang + 0.06);
    }
    return false;
  }
  update(dt, hdt) {
    const G = this.G,
      h = G.hero,
      fx = G.fx;
    for (const e of this.l.slice()) {
      if (!e.live) {
        e.t -= dt;
        if (e.t <= 0) {
          e.x = true;
          if (e.o.fx) e.o.fx(e);
          if (e.dmg && this.hits(e, h)) {
            if (h.struck(e.dmg, e.o.from || e.p, e.o) && e.o.hit) e.o.hit();
          }
        }
      } else if (e.k === 'r') {
        e.t += dt;
        const R = (e.t / e.l) * e.r1,
          d = Math.hypot(h.p[0] - e.p[0], h.p[2] - e.p[2]),
          dy = h.p[1] - e.p[1];
        if (!e.hit && Math.abs(d - R) < 0.42 && dy < (e.o.jh ?? 0.55) && dy > -1) {
          if (h.st === 'dodge') e.hit = true;
          if (h.struck(e.dmg, e.p, e.o)) e.hit = true;
        }
        if (e.t > e.l) e.x = true;
      } else if (e.k === 'h') {
        e.t += dt;
        e.a += e.w * dt * smooth(0, 0.8, e.t);
        e.cd -= dt;
        for (let k = 0; k < e.n; k++) {
          const a = e.a + (k * TAU) / e.n;
          e.d[k].yaw = a;
          e.d[k].t = Math.min(e.d[k].t, 990);
          const dx = h.p[0] - e.p[0],
            dz = h.p[2] - e.p[2],
            s = Math.sin(a),
            c = Math.cos(a),
            f = dx * s + dz * c,
            l = dx * c - dz * s;
          if (e.t > 0.7 && e.cd <= 0 && f > 0.5 && f < e.len && Math.abs(l) < 0.42 && h.p[1] - e.p[1] < 0.5)
            if (h.struck(e.dmg, [h.p[0] - c * Math.sign(l || 1), 0, h.p[2] + s * Math.sign(l || 1)], { kb: 0.7 })) e.cd = 0.8;
          if (Math.random() < dt * 26) {
            const r = rnd(1, e.len);
            fx.add({
              ty: T.SPARK,
              p: [e.p[0] + s * r, e.p[1] + 0.1, e.p[2] + c * r],
              v: [rnd(-1, 1), rnd(1, 3), rnd(-1, 1)],
              l: 0.35,
              s: 0.06,
              c: e.o.c || RED,
              g: 6,
            });
          }
        }
        if (e.t > e.l || e.stop) {
          for (const d of e.d) d.t = 999.01;
          e.x = true;
        }
      }
    }
    this.l = this.l.filter(e => !e.x);
    let i = 0;
    for (const e of this.orbs.slice()) {
      i++;
      if (e.dead) continue;
      e.t += dt;
      if (e.home && e.t > (e.o.hd || 0.4) && e.t < (e.o.he || 4)) {
        const d = v.norm(v.sub(h.mid, e.p)),
          k = 1 - Math.exp(-e.home * dt);
        e.v = v.mul(v.norm(v.lerp(v.mul(e.v, 1 / e.sp), d, k)), e.sp);
      }
      if (e.o.acc) {
        const s = v.len(e.v),
          n = Math.min(e.o.max || 14, s + e.o.acc * dt);
        e.v = v.mul(e.v, n / (s || 1));
        e.sp = n;
      }
      if (e.o.g) e.v[1] -= e.o.g * dt;
      e.p = v.add(e.p, v.mul(e.v, dt));
      if (e.o.wob) {
        e.p[0] += Math.sin(e.t * 6 + i) * dt * e.o.wob;
        e.p[1] += Math.cos(e.t * 7 + i) * dt * e.o.wob * 0.6;
      }
      for (const k of ['a', 'b']) {
        const q = e[k];
        if (q) {
          q.x = e.p[0];
          q.y = e.p[1];
          q.z = e.p[2];
          q.t = Math.min(q.t, 40);
        }
      }
      if (Math.random() < dt * 12) fx.add({ ty: T.GLOW, p: e.p, v: [0, 0.1, 0], l: 0.45, s: 0.12, c: v.mul(e.c, 0.4) });
      const m = h.mid,
        dd = Math.hypot(e.p[0] - m[0], e.p[2] - m[2]),
        dy = Math.abs(e.p[1] - m[1]);
      if (dd < e.r + 0.22 && dy < 0.95) {
        if (h.reqT > 0 || h.st === 'dodge') {
          if (h.st === 'dodge') h.struck(e.dmg, e.p);
          this.kill(e);
          fx.add({ ty: T.STAR, p: e.p, s: 0.5, l: 0.15, c: e.c });
        } else if (h.struck(e.dmg, e.p, { kb: 0.7 })) this.kill(e);
      }
      const gy = e.o.floor ?? -999;
      if (e.t > e.l || e.p[1] < gy) {
        if (e.o.land) e.o.land(e);
        this.kill(e);
      }
    }
    this.orbs = this.orbs.filter(e => !e.dead);
    for (let i = this.th.length - 1; i >= 0; i--) {
      const e = this.th[i];
      e.t += dt;
      if (e.t > e.l) this.th.splice(i, 1);
    }
    this.th.forEach((e, i) => {
      const L = Math.min(e.l, 1.4),
        k = e.t / L,
        sink = e.sink || 0.28 * L,
        left = (e.l - e.t) / sink,
        y = left < 1 ? left : k < 0.12 ? (k / 0.12) * 1.12 : k < 0.2 ? 1.12 - (k - 0.12) * 1.5 : 1;
      this.tA.set([e.p[0], e.p[1], e.p[2], e.s], i * 4);
      this.tB.set([Math.max(0.02, y), e.y], i * 2);
    });
    this.tg.instanceCount = this.th.length;
    if (this.th.length) {
      this.tg.attributes.iA.needsUpdate = true;
      this.tg.attributes.iB.needsUpdate = true;
    }
    // ---- hers
    i = 0;
    for (const s of this.shots.slice()) {
      i++;
      if (s.x) continue;
      s.t += hdt;
      let end = s.t > s.l;
      if (s.k === 'moth') {
        const t = s.tg && !s.tg.gone ? s.tg : (s.tg = G.nearest(s.p, 14, null, 9));
        if (t && s.t > 0.1) {
          const d = v.norm(v.sub([t.p[0], t.p[1] + t.cy, t.p[2]], s.p)),
            k = 1 - Math.exp(-(6 + s.t * 16) * hdt);
          s.v = v.mul(v.norm(v.lerp(v.norm(s.v), d, k)), 15 + s.t * 8);
        }
        s.p = v.add(s.p, v.mul(s.v, hdt));
        s.a.x = s.b.x = s.p[0];
        s.a.y = s.b.y = s.p[1];
        s.a.z = s.b.z = s.p[2];
        s.a.r = Math.sin(G.time * 9 + i) * 0.4;
        if (Math.random() < hdt * 40) fx.add({ ty: T.GLOW, p: s.p, l: 0.4, s: 0.11, c: [0.5, 0.62, 1.1] });
        for (const e of G.foes)
          if (!e.gone && Math.hypot(e.p[0] - s.p[0], e.p[2] - s.p[2]) < e.r + 0.35 && Math.abs(e.p[1] + e.cy - s.p[1]) < e.hh + 0.4) {
            const d = v.norm([s.v[0], 0, s.v[2]]);
            e.damage(h.voices >= 2 ? 8 : 6, d, false, h, true);
            fx.touch(s.p);
            e.a.mark(v.sub(s.p, v.mul(d, 0.1)), [0, 1, 0], 0.38 * clamp(e.hh, 0.55, 1.6));
            for (let j = 0; j < 5; j++)
              fx.add({ ty: T.MOTH, p: s.p, v: [rnd(-3, 3), rnd(0, 3), rnd(-3, 3)], l: 0.7, s: 0.06, c: [0.8, 0.85, 1.2], sw: 12 });
            G.au.play('mothhit', { vol: 0.6 });
            G.au.box(2 + (i % 5), 0.28);
            h.gain(1.6);
            h.combo++;
            h.comboT = 2.6;
            G.ui.combo(h.combo);
            end = true;
            break;
          }
        for (const o of this.orbs)
          if (!o.dead && !o.o.hard && v.dist(o.p, s.p) < 0.6) {
            this.cut(v.sub(s.p, [0, 1, 0]), 0.5);
            end = true;
            break;
          }
      } else if (s.k === 'wave') {
        s.p = v.add(s.p, v.mul(s.v, hdt));
        if (s.t >= s.next) {
          const R = 1.7 + 17 * s.t,
            w = 0.72 - s.t * 0.5,
            q_ = s.next % 0.2 > 0.05 ? 1 : -1,
            r_ = h.reqT > 0;
          s.next += 0.1;
          fx.arc({
            p: s.o,
            a0: s.yaw - w * q_,
            a1: s.yaw + w * q_,
            r0: R,
            r1: R + 1.05,
            y0: 0.5,
            y1: 0.5,
            t: 0.07,
            life: 0.22,
            c: r_ ? [2.4, 0.3, 0.35] : [0.8, 1.05, 1.7],
            c2: r_ ? [1.6, 0.05, 0.1] : [0.5, 0.55, 1.2],
          });
        }
        const c = v.cross([0, 1, 0], v.norm(s.v));
        const N = 9,
          k = s.t / s.l;
        for (let j = 0; j < N; j++)
          if (Math.random() < hdt * 9) {
            const u = (j / (N - 1)) * 2 - 1;
            fx.add({
              ty: j % 2 ? T.NOTE : T.SPARK,
              p: v.add(v.add(s.p, v.mul(c, u * 1.5)), [0, 0.25 + (1 - u * u) * 1.1, 0]),
              v: v.add(v.mul(s.v, 0.22), [0, rnd(0, 1.6), 0]),
              l: rnd(0.25, 0.6),
              s: j % 2 ? 0.13 : 0.08,
              c: h.reqT > 0 ? [3, 0.2, 0.3] : [1.2, 1.7, 3],
              st: 2,
            });
          }
        for (const e of G.foes)
          if (!e.gone && !s.hit.has(e) && Math.hypot(e.p[0] - s.p[0], e.p[2] - s.p[2]) < e.r + 1.35 && e.p[1] - s.p[1] < 2.2) {
            s.hit.add(e);
            h.land_(e, 9, false);
          }
        this.cut(s.p, 1.3);
      }
      if (end) {
        this.end(s);
        s.x = true;
      }
    }
    this.shots = this.shots.filter(s => !s.x);
  }
  end(s) {
    s.x = true;
    for (const k of ['a', 'b'])
      if (s[k]) {
        s[k].t = s[k].l;
      }
  }
  moth(h, tg, i, n) {
    const G = this.G,
      a = h.yaw + (i - (n - 1) / 2) * 0.9,
      p = v.add(h.p, [Math.sin(h.yaw) * 0.45, 1.4, Math.cos(h.yaw) * 0.45]);
    this.shots.push({
      k: 'moth',
      p,
      v: [Math.sin(a) * 9, 3.5 + rnd(2), Math.cos(a) * 9],
      t: 0,
      l: 2.1,
      tg,
      a: G.fx.add({ ty: T.MOTH, p, l: 99, s: 0.19, c: [1.3, 1.4, 1.9] }),
      b: G.fx.add({ ty: T.GLOW, p, l: 99, s: 0.42, c: [0.35, 0.42, 0.8] }),
    });
  }
  wave(h, f) {
    this.shots.push({
      k: 'wave',
      p: v.add(h.p, v.mul(f, 1.4)),
      v: v.mul(f, 17),
      t: 0,
      l: 0.55,
      hit: new Set(),
      o: h.p.slice(),
      yaw: Math.atan2(f[0], f[2]),
      next: 0,
    });
    this.G.fx.light(v.add(h.p, v.mul(f, 2)), [0.6, 0.8, 1.4], 5, 9, 0.3);
  }
}
