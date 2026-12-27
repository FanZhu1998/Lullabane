// The congregation. Each one is a small script (a generator that yields every frame) and a hand-keyed puppet.
import { THREE, U, material } from './gfx.js';
import { Actor, Chains, Flex } from './actor.js';
import { quad } from './level.js';
import { T } from './fx.js';
import { v, q, clamp, lerp, smooth, damp, rnd, TAU, angd, pick, settle } from './mathx.js';
/** flames that walk about */
export class Lights {
  constructor(G, n = 64) {
    const g = quad();
    this.A = new Float32Array(n * 4);
    this.K = new Float32Array(n * 4);
    this.n = n;
    g.setAttribute('ip', new THREE.InstancedBufferAttribute(this.A, 4).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('ic', new THREE.InstancedBufferAttribute(this.K, 4).setUsage(THREE.DynamicDrawUsage));
    g.instanceCount = 0;
    this.g = g;
    this.c = 0;
    const m = new THREE.Mesh(
      g,
      material(
        `in vec4 ip,ic;out vec2 q;out float F,N;out vec4 C;uniform float uTime;void main(){q=uv*2.-1.;C=ic;float f=sin(uTime*11.+ip.x*3.)*.5+sin(uTime*23.+ip.z*5.)*.3+sin(uTime*5.+ip.y*9.)*.4;F=f;vec4 c=viewMatrix*vec4(ip.xyz,1.);c.xy+=position.xy*ip.w*3.2*(1.+.05*f);N=mix(.28,1.,smoothstep(1.2,5.,-c.z));c.z+=.10;gl_Position=projectionMatrix*c;}`,
        `in vec2 q;in float F,N;in vec4 C;void main(){float r=length(q);float halo=exp(-r*r*6.)*.10*smoothstep(1.,.6,r);vec3 c=C.rgb*halo*(1.+.18*F);vec2 p=q*3.2;p.x+=C.w*(p.y+.5)*.5+sin(p.y*3.+uTime*9.)*.05*(p.y+1.)*.8+F*.05*(p.y+.6);float h=p.y+.55;float w=.30*pow(max(0.,1.-h/1.75),.75)*smoothstep(-.05,.28,h);float f=smoothstep(w,w*.35,abs(p.x))*step(0.,h)*step(h,1.75);float core=smoothstep(w*.75,w*.1,abs(p.x))*smoothstep(1.25,.25,h)*step(0.,h);c+=mix(C.rgb*3.2,vec3(5.,4.1,2.7),core)*f;outC=vec4(c*(1.-uReq*.4)*N,1.);}`,
        {},
        { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending },
      ),
    );
    m.frustumCulled = false;
    m.renderOrder = 6;
    G.gfx.scene.add(m);
  }
  put(p, s, c, lean = 0) {
    if (this.c >= this.n) return;
    const o = this.c++ * 4;
    this.A[o] = p[0];
    this.A[o + 1] = p[1];
    this.A[o + 2] = p[2];
    this.A[o + 3] = s;
    this.K[o] = c[0];
    this.K[o + 1] = c[1];
    this.K[o + 2] = c[2];
    this.K[o + 3] = lean;
  }
  flush() {
    this.g.instanceCount = this.c;
    if (this.c) {
      this.g.attributes.ip.needsUpdate = true;
      this.g.attributes.ic.needsUpdate = true;
    }
    this.c = 0;
  }
}
export class Foe {
  constructor(G, kind, x, z, o = {}) {
    this.G = G;
    this.kind = kind;
    const K = G.kits[kind];
    this.a = new Actor(K, { rim: 0.8 });
    this.m = K.m;
    G.gfx.scene.add(this.a.mesh);
    const y = o.y ?? Math.max(-50, G.ground.height(x, z, 99));
    this.p = [x, y, z];
    this.home = [x, y, z];
    this.yaw = Math.atan2(G.hero.p[0] - x, G.hero.p[2] - z);
    this.vel = [0, 0, 0];
    this.r = 0.4;
    this.cy = 0.6;
    this.hh = 0.6;
    this.mat = 'flesh';
    this.st = 'born';
    this.t = 0;
    this.hp = this.max = 30;
    this.poise = this.pmax = 20;
    this.fl = 0;
    this.gone = false;
    this.ph = rnd(9);
    this.act = '';
    this.at = 0;
    this.sp = 0;
    this.al = 1;
    this.born = 0.95;
    this.hitT = 9;
    this.lean = 0;
    this.weight = 1;
    this.xp = 8;
    this.a.u.uDis.value = 1;
    this.jit = 0;
    this.fling = 0;
    this.init(o);
    this.flex = new Flex(this.give);
    if (o.hp) {
      this.hp = this.max = this.max * o.hp;
    }
    this.pose(0);
    this.finish(0);
    G.fx.sigil(1, this.p, 1.5, 1.5, 0.5, { c: [0.5, 0.35, 0.9] });
    for (let i = 0; i < 6; i++)
      G.fx.add({
        ty: T.SMOKE,
        p: [x + rnd(-0.4, 0.4), this.p[1] + 0.1, z + rnd(-0.4, 0.4)],
        v: [rnd(-0.5, 0.5), rnd(0.6, 1.8), rnd(-0.5, 0.5)],
        l: rnd(0.8, 1.5),
        s: 0.4,
        gr: 0.8,
        c: [0.03, 0.025, 0.04],
      });
  }
  init() {}
  brain() {
    return null;
  }
  pose() {}
  /** which bones give when it is struck, on which spring, and how far */
  get give() {
    return [
      ['chest', 1, 0.6],
      ['head', 2, 0.7],
    ];
  }
  get boss() {
    return false;
  }
  // ---- senses
  dh() {
    const h = this.G.hero.p;
    return Math.hypot(h[0] - this.p[0], h[2] - this.p[2]);
  }
  ah() {
    const h = this.G.hero.p;
    return Math.atan2(h[0] - this.p[0], h[2] - this.p[2]);
  }
  face(dt, k = 6, a = this.ah()) {
    this.yaw += angd(this.yaw, a) * (1 - Math.exp(-k * dt));
  }
  fwd(d = 1) {
    return [Math.sin(this.yaw) * d, 0, Math.cos(this.yaw) * d];
  }
  *wait(s, f) {
    let t = 0;
    while (t < s) {
      const dt = yield;
      t += dt;
      if (f) f(dt, t / s);
    }
  }
  *do(name, s, f) {
    this.act = name;
    this.at = 0;
    yield* this.wait(s, f);
  }
  /** take a turn: only a few may strike together */
  turn() {
    const G = this.G;
    if (G.foes.filter(e => e.tok && !e.gone).length >= (G.maxTok || 2)) return false;
    if (G.time - (G.lastTok || 0) < 0.35) return false;
    G.lastTok = G.time;
    this.tok = true;
    return true;
  }
  snd(n, o = {}) {
    this.G.au.play(n, { at: this.p, ...o });
  }
  damage(n, d, heavy, h, light, sw) {
    if (this.gone || this.st === 'born') return;
    if (this.guard && this.guard(d, heavy)) {
      this.reel(d, sw, false, true);
      return 'block';
    }
    n *= this.weak || 1;
    this.hp -= n;
    this.poise -= n * (heavy ? 1.6 : 1);
    this.reel(d, sw, heavy, light);
    const k = ((heavy ? 8.5 : 4) * (light ? 0.3 : 1)) / this.weight;
    this.vel[0] += d[0] * k;
    this.vel[2] += d[2] * k;
    this.G.hero.fight = 4;
    if (this.hp <= 0) {
      this.die(d);
      return 'dead';
    }
    if (heavy && !light && this.weight < 1 && !this.fly && this.fling <= 0) {
      this.throw_(d);
      return 'hit';
    }
    if (this.poise <= 0) {
      this.poise = this.pmax;
      this.stun(heavy ? 0.85 : 0.55);
    }
    return 'hit';
  }
  /** the body answers a blow: it gives along it, turns with the edge, and for an instant shivers. d: the push, sw: the way the edge went */
  reel(d, sw, heavy, light) {
    const Q = q.inv(q.axis([0, 1, 0], this.yaw + (this.dyaw || 0))),
      l = q.rot(Q, d),
      w = q.rot(Q, sw || d),
      k = ((heavy ? 13 : 7.6) * (light ? 0.4 : 1)) / Math.pow(this.weight, 0.45);
    this.flex.kick([l[0] * 0.7 + w[0] * 0.6, 0, l[2] * 0.7 + w[2] * 0.6], k, clamp((-l[2] * w[0] + l[0] * w[2]) * k * 0.75, -8, 8));
    this.fl = light ? 0.3 : 1;
    this.hitT = 0;
    this.jit = heavy ? 1 : light ? 0.2 : 0.6;
    this.jd = d;
  }
  /** small ones are knocked head over heels */
  throw_(d) {
    this.stun(1.1);
    this.fling = 0.52;
    this.vel[1] = 5.7;
    this.vel[0] = d[0] * 8.5;
    this.vel[2] = d[2] * 8.5;
    this.fr0 = this.fr;
    this.fr = 1.2;
    this.fd = d;
  }
  stun(s) {
    this.st = 'stun';
    this.t = 0;
    this.stT = s;
    this.tok = false;
    this.act = 'stun';
    this.at = 0;
    this.co = null;
  }
  /** first the body lets go, then, bt seconds later, it comes apart */
  die(d) {
    this.gone = true;
    this.tok = false;
    this.co = null;
    this.st = 'die';
    this.t = 0;
    this.act = 'die';
    this.at = 0;
    this.dd = d;
    this.burst_ = false;
    if (!this.boss) this.G.onKill(this);
    if (this.bt <= 0) this.scatter();
  }
  scatter() {
    this.burst_ = true;
    const G = this.G,
      c = [this.p[0], this.p[1] + (this.dy || 0) + this.cy, this.p[2]];
    G.fx.burst(c, this, this.dd || [0, 0, 0], this.boss ? 3 : 1);
    this.snd('burst', { vol: 0.8 });
    if (this.mat === 'porcelain') this.snd('porc', { vol: 0.6, rate: rnd(0.7, 0.9) });
    const hurt = G.hero.hp < G.hero.max;
    G.fx.drops(c, 3, (p, got) => {
      if (got) {
        G.hero.gain(2.2);
        G.au.box(4 + ((Math.random() * 4) | 0), 0.32);
      }
    });
    if (hurt && (Math.random() < 0.5 || G.hero.hp < 4))
      G.fx.drops(
        c,
        1,
        (p, got) => {
          if (got) {
            G.hero.heal(1);
            G.au.play('heal', { vol: 0.55 });
          }
        },
        [3, 0.5, 0.5],
      );
  }
  update(dt) {
    this.t += dt;
    this.at += dt;
    this.hitT += dt;
    this.fl = Math.max(0, this.fl - dt * 7);
    this.jit = Math.max(0, this.jit - dt * 5);
    this.flex.step(dt);
    if (this.fling > 0) {
      this.fling -= dt;
      if (this.fling <= 0) {
        this.fling = 0;
        this.fr = this.fr0;
        this.G.fx.puff(this.p, 5, 0.8);
        this.flex.kick([0, 0, 1], 5);
      }
    }
    const G = this.G,
      a = this.a;
    if (this.st === 'born') {
      const k = clamp(this.t / this.born);
      a.u.uDis.value = 1 - k;
      if (k >= 1) {
        a.u.uDis.value = 0;
        this.st = 'live';
        this.t = 0;
        this.co = this.brain();
        this.co && this.co.next();
      }
    } else if (this.st === 'stun') {
      if (this.t > this.stT) {
        this.st = 'live';
        this.t = 0;
        this.act = '';
        this.co = this.brain();
        this.co && this.co.next();
      }
    } else if (this.st === 'die') {
      if (!this.burst_ && this.t >= this.bt) this.scatter();
      a.u.uDis.value = clamp((this.t - this.bt) / (this.dieT - this.bt));
      if (this.t > this.dieT) {
        this.dispose();
        return false;
      }
    } else if (this.co) {
      const r = this.co.next(dt);
      if (r.done) {
        this.co = this.brain();
        this.co && this.co.next();
      }
    }
    this.move(dt);
    this.pose(dt);
    this.finish(dt);
    return true;
  }
  dieT = 0.55;
  bt = 0;
  move(dt) {
    const p = this.p,
      w = this.vel,
      ox = p[0],
      oz = p[2];
    p[0] += w[0] * dt;
    p[2] += w[2] * dt;
    const f = Math.exp(-(this.fr || 7) * dt);
    w[0] *= f;
    w[2] *= f;
    if (!this.fly) {
      p[1] += w[1] * dt;
      const h = this.G.ground.height(p[0], p[2], p[1] + 0.5, 0.6);
      if (h > -900) {
        if (p[1] <= h) {
          p[1] = h;
          w[1] = 0;
        } else w[1] -= 22 * dt;
      }
    }
    this.G.ground.push(p, this.r);
    this.G.bound(p, this.r + 0.2);
    if (
      !this.fly &&
      !this.boss &&
      !this.nofloor &&
      this.G.ground.height(p[0], p[2], p[1] + 0.3, 0.6) < p[1] - 1.3 &&
      this.G.ground.height(ox, oz, p[1] + 0.3, 0.6) > p[1] - 1.3
    ) {
      p[0] = ox;
      p[2] = oz;
      w[0] *= -0.2;
      w[2] *= -0.2;
    } // they know where the edge is
    if (!this.ghost)
      for (const e of this.G.foes)
        if (e !== this && !e.gone && !e.fly === !this.fly) {
          const dx = p[0] - e.p[0],
            dz = p[2] - e.p[2],
            R = this.r + e.r + 0.15,
            d = dx * dx + dz * dz;
          if (d < R * R && d > 1e-5) {
            const l = Math.sqrt(d),
              k = ((R - l) / l) * 0.5;
            p[0] += dx * k;
            p[2] += dz * k;
          }
        }
    const h = this.G.hero;
    if (!this.gone && !this.pass && h.st !== 'dodge' && !h.cut?.pass && Math.abs(h.p[1] - p[1]) < this.hh * 2) {
      const dx = h.p[0] - p[0],
        dz = h.p[2] - p[2],
        R = this.r + 0.3,
        d = dx * dx + dz * dz;
      if (d < R * R && d > 1e-5) {
        const l = Math.sqrt(d),
          k = (R - l) / l;
        h.p[0] += dx * k * 0.7;
        h.p[2] += dz * k * 0.7;
        this.G.ground.push(h.p, 0.34);
      }
    }
  }
  finish(dt) {
    const a = this.a,
      G = this.G,
      j = this.jit * this.jit * (G.stopT > 0 ? 1 : 0.5),
      J = j > 0.01 ? Math.sin((G.rt || 0) * 95) * j * 0.045 : 0,
      d = this.jd || [0, 0, 0];
    a.pos = [this.p[0] + d[0] * J, this.p[1] + (this.dy || 0), this.p[2] + d[2] * J];
    a.yaw = this.yaw + (this.dyaw || 0);
    a.place();
    this.flex.apply(a.sk);
    if (this.fling > 0) {
      const l = q.rot(q.inv(a.Q), this.fd),
        k = 1 - this.fling / 0.52,
        r = q.axis([l[2], 0, -l[0]], k * TAU),
        i = a.sk.ix.body ?? 1,
        c = [0, this.cy * 0.9, 0];
      a.sk.loc[0] = r;
      a.sk.root = v.add(a.sk.root, v.sub(c, q.rot(r, c)));
    }
    a.sk.fk();
    if (this.C) this.C.update(dt, [-this.vel[0] * 1.5 + G.wind[0] * 0.5, 0, -this.vel[2] * 1.5 + G.wind[2] * 0.5]);
    a.sk.upload();
    a.fadeMarks(dt, this.boss ? 0.6 : 0.45);
    const f = this.fl * this.fl * 0.2;
    a.u.uFlash.value.set(f * 0.8, f * 0.9, f);
    this.after(dt);
  }
  after() {}
  at_(bone, p) {
    const s = this.a.sk,
      i = s.ix[bone];
    return this.a.toWorld(v.add(s.P[i], q.rot(s.R[i], v.sub(p, s.rest[i]))));
  }
  dispose() {
    this.G.gfx.scene.remove(this.a.mesh);
    this.a.sk.tex.dispose();
    this.a.mesh.material.dispose?.();
    if (this.lt) this.G.fx.unlight(this.lt);
    this.dead = true;
  }
}
const E = (s, n, x, y, z) => s.setE(n, x, y, z);
// ------------------------------------------------------------------ Wick
export class Wick extends Foe {
  init() {
    this.hp = this.max = 27;
    this.poise = this.pmax = 15;
    this.r = 0.3;
    this.cy = 0.55;
    this.hh = 0.55;
    this.mat = 'wax';
    this.weight = 0.8;
    this.xp = 6;
    this.a.scale = 1.12;
    this.cur = {};
    this.dieT = 0.7;
    this.bt = 0.12;
    this.a.u.uEdge.value.set(2.4, 0.9, 0.25);
    this.rate = rnd(0.9, 1.1);
    this.lt = this.G.fx.light(this.p, [1, 0.45, 0.16], 1.1, 4.5);
  }
  *brain() {
    yield* this.wait(rnd(0.1, 0.5), dt => this.face(dt));
    let t = 0;
    while (true) {
      // skitter round, then jump
      const d = this.dh(),
        side = this.side || (this.side = rnd() < 0.5 ? -1 : 1);
      let dt = yield;
      t += dt;
      this.face(dt, 8);
      const w = d > 4.2 ? 1 : d < 2.2 ? -0.6 : 0,
        f = this.fwd(),
        s = [f[2], 0, -f[0]],
        sp = 3.4 * this.rate;
      const tx = (f[0] * w + s[0] * side * 0.55) * sp,
        tz = (f[2] * w + s[2] * side * 0.55) * sp;
      this.vel[0] = damp(this.vel[0], tx, 8, dt);
      this.vel[2] = damp(this.vel[2], tz, 8, dt);
      if (Math.random() < dt * 0.4) this.side = -side;
      if (t > 0.7 && d < 5.2 && this.turn()) {
        yield* this.leap();
        this.tok = false;
        t = -rnd(0.6, 1.6);
      } else if (t > 1.6 && d >= 5.2 && d < 13 && this.turn()) {
        yield* this.spit();
        this.tok = false;
        t = -rnd(0.6, 1.4);
      }
    }
  }
  *leap() {
    const G = this.G;
    this.snd('ignite', { vol: 0.55, rate: 1.3 });
    yield* this.do('crouch', 0.42, dt => {
      this.face(dt, 12);
      this.vel[0] *= 0.8;
      this.vel[2] *= 0.8;
    });
    const h = G.hero.p,
      d = Math.min(5.4, Math.max(0.8, this.dh() - 0.2)),
      to = v.add(this.p, this.fwd(d)),
      fr = this.p.slice();
    to[1] = Math.max(-50, G.ground.height(to[0], to[2], this.p[1] + 1));
    G.haz.circle([to[0], to[1], to[2]], 1.35, 0.46, 1, {
      from: this.p,
      fx: e => {
        G.fx.ring(e.p, 0.2, 1.7, 0.5, 0.35, [2.2, 0.8, 0.25], 1);
        G.fx.puff(e.p, 8, 0.9);
        this.snd('slam', { vol: 0.5, rate: 1.5 });
        G.fx.shake = Math.max(G.fx.shake, 0.15);
      },
    });
    this.ghost = true;
    yield* this.do('leap', 0.46, (dt, k) => {
      this.p[0] = lerp(fr[0], to[0], k);
      this.p[2] = lerp(fr[2], to[2], k);
      this.dy = Math.sin(Math.PI * k) * 1.9;
      this.vel = [0, 0, 0];
    });
    this.dy = 0;
    this.ghost = false;
    yield* this.do('land', 0.62);
    this.act = '';
  }
  *spit() {
    const G = this.G;
    yield* this.do('puff', 0.55, dt => {
      this.face(dt, 10);
      this.vel[0] *= 0.85;
      this.vel[2] *= 0.85;
    });
    const m = G.hero.mid,
      o = this.flame(),
      d = v.dist(o, m),
      tt = clamp(d / 10, 0.5, 1.2),
      g = 7;
    this.snd('ignite', { vol: 0.8 });
    G.haz.orb(o, [(m[0] - o[0]) / tt, (m[1] - 0.3 - o[1]) / tt + (g * tt) / 2, (m[2] - o[2]) / tt], {
      g,
      l: 3,
      dmg: 1,
      c: [2.6, 0.85, 0.22],
      s: 0.26,
      ty: T.STAR,
      spin: 6,
      floor: this.p[1] + 0.05,
      land: e => {
        G.fx.ring(e.p, 0.1, 0.9, 0.4, 0.3, [2, 0.7, 0.2], 0.8);
        G.fx.puff(e.p, 4, 0.5);
      },
    });
    yield* this.do('land', 0.5);
    this.act = '';
  }
  flame() {
    return this.at_('body', this.m.flame);
  }
  get give() {
    return [
      ['body', 1, 1.0],
      ['armL', 2, 0.9],
      ['armR', 2, 0.9],
    ];
  }
  pose(dt) {
    const s = this.a.sk,
      sp = Math.hypot(this.vel[0], this.vel[2]),
      A = this.act,
      u = this.at;
    this.ph += dt * (3 + sp * 2.6);
    const w = this.ph * 2.2,
      k = clamp(sp / 2.5),
      b = Math.abs(Math.sin(w));
    let W = 17,
      T_ = { y: 0, l: 0.1 * k, ar: 0.5, sw: 0, th: 0, sh: 0 },
      tr = 0;
    if (A === 'crouch') {
      T_ = { y: -0.15, l: 0.4, ar: -1.0, sw: 0, th: -0.75, sh: 1.25 };
      tr = smooth(0.1, 0.3, u);
      W = 15;
    } else if (A === 'leap') {
      const f = clamp(u / 0.46);
      T_ = { y: 0.07, l: lerp(-0.45, 0.6, f), ar: 2.3, sw: 0, th: lerp(0.9, -0.5, f), sh: lerp(0.2, 0.7, f) };
      W = 26;
    } else if (A === 'land') {
      const c = Math.exp(-u * 5);
      T_ = { y: -0.2 * c, l: 0.45 * c, ar: 0.5 + 0.9 * c, sw: 0, th: -0.55 * c, sh: 0.9 * c };
      W = 24;
    } else if (A === 'puff') {
      T_ = { y: 0.05, l: -0.48, ar: 1.7, sw: 0, th: 0, sh: 0 };
      tr = smooth(0.15, 0.45, u) * 0.7;
      W = 13;
    } else if (A === 'stun') {
      const c = Math.exp(-u * 2.4);
      T_ = { y: -0.03, l: -0.25 * c, ar: 2.3 * c + 0.3, sw: 0.32 * Math.sin(u * 15) * c, th: 0, sh: 0.2 };
      W = 20;
    } else if (A === 'die') {
      T_ = { y: -0.34, l: 0.35, ar: 1.9, sw: 0.25, th: -0.7, sh: 1.5 };
      W = 12;
    }
    const c = settle(this.cur, T_, W, dt, 0.5);
    s.reset();
    s.root = [0, c.y + b * 0.07 * k + 0.012 * Math.sin(this.ph * 2) + tr * 0.012 * Math.sin(u * 62), 0];
    E(s, 'body', c.l + tr * 0.02 * Math.sin(u * 47), 0.12 * Math.sin(w) * k, c.sw + 0.08 * Math.sin(w) * k + 0.03 * Math.sin(this.ph));
    const lg = (S, o) => {
      E(s, 'leg' + S, -0.75 * Math.sin(w + o) * k + c.th, 0, 0);
      E(s, 'shin' + S, Math.max(0, Math.cos(w + o)) * 0.9 * k + c.sh, 0, 0);
    };
    lg('L', 0);
    lg('R', Math.PI);
    E(s, 'armL', -c.ar * 0.5 - 0.4 * Math.sin(w) * k, 0, c.ar * 0.55 + 0.1 * Math.sin(this.ph * 3));
    E(s, 'armR', -c.ar * 0.5 + 0.4 * Math.sin(w) * k, 0, -c.ar * 0.55 - 0.1 * Math.sin(this.ph * 3));
    E(s, 'foreL', -0.3 - c.ar * 0.2, 0, 0);
    E(s, 'foreR', -0.3 - c.ar * 0.2, 0, 0);
  }
  after() {
    const f = this.flame(),
      k = this.gone ? 1 - this.t / this.dieT : this.st === 'born' ? this.t : 1,
      big = this.act === 'crouch' || this.act === 'puff' ? 1 + smooth(0, 0.4, this.at) * 0.8 : 1;
    this.G.lights.put(v.add(f, [0, 0.06, 0]), 0.115 * k * big, [1, 0.5, 0.18], clamp((this.vel[0] + this.vel[2]) * 0.05, -0.6, 0.6));
    this.lt.p = f;
    this.lt.i = 1.1 * k * big;
  }
}
// ------------------------------------------------------------------ Mourner
export class Mourner extends Foe {
  init() {
    this.hp = this.max = 76;
    this.poise = this.pmax = 38;
    this.r = 0.46;
    this.cy = 1.2;
    this.hh = 1.05;
    this.mat = 'porcelain';
    this.weight = 1.7;
    this.xp = 14;
    const n = 8;
    this.C = new Chains(
      this.a,
      [...Array(n).keys()].map(i => ({ b: [`r${i}_0`, `r${i}_1`], k: 0.09, kf: 0.55, w: 1, g: 6, drag: 0.955, ext: 0.9 })),
    );
    this.C.ring(
      [...Array(n).keys()].map(i => `r${i}_0`),
      0.3,
    );
    this.arm = 0;
    this.ghost = false;
    this.veer = rnd() < 0.5 ? -1 : 1;
    this.dieT = 1.15;
    this.bt = 0.42;
    this.bits = 'moth';
    this.a.u.uEdge.value.set(1.0, 1.3, 2.4);
  }
  get give() {
    return [
      ['hips', 0, 0.45],
      ['chest', 1, 0.7],
      ['neck', 2, 0.6],
      ['head', 2, 0.9],
      ['armL', 2, 0.8],
      ['armR', 2, 0.8],
    ];
  }
  *brain() {
    yield* this.wait(rnd(0.2, 0.8), dt => this.face(dt, 3));
    let t = 0;
    while (true) {
      const dt = yield;
      t += dt;
      const d = this.dh();
      this.face(dt, 3.6);
      const f = this.fwd(),
        s = [f[2], 0, -f[0]],
        w = d > 3 ? 1 : d < 1.7 ? -0.35 : 0.1,
        sp = 1.95;
      this.vel[0] = damp(this.vel[0], (f[0] * w + s[0] * this.veer * 0.35) * sp, 4, dt);
      this.vel[2] = damp(this.vel[2], (f[2] * w + s[2] * this.veer * 0.35) * sp, 4, dt);
      if (t > 0.55 && d < 3.5 && this.turn()) {
        yield* rnd() < 0.62 ? this.claw() : this.wail();
        this.tok = false;
        t = -rnd(0.5, 1.3);
      } else if (t > 1.8 && d > 4 && d < 9.5 && this.turn()) {
        yield* this.lunge();
        this.tok = false;
        t = -rnd(0.7, 1.5);
      }
    }
  }
  *claw() {
    const G = this.G;
    this.snd('scold', { vol: 0.45, rate: 1.1 });
    G.haz.cone(this.p, this.yaw + angd(this.yaw, this.ah()), 0.95, 3.3, 0.72, 1.5, {
      fx: e => {
        this.snd('claw', { vol: 0.75 });
        this.slash(e.yaw, 3.0);
      },
    });
    this.yaw = this.ah();
    yield* this.do('wind', 0.6, dt => {
      this.vel[0] *= 0.9;
      this.vel[2] *= 0.9;
    });
    const f = this.fwd(5.5);
    this.vel[0] += f[0];
    this.vel[2] += f[2];
    yield* this.do('claw', 0.3);
    yield* this.do('rest', 0.75);
    this.act = '';
  }
  slash(yaw, r) {
    for (const s of [1, -1])
      this.G.fx.arc({ p: this.p, a0: yaw + 1.1 * s, a1: yaw - 0.95 * s, r0: r * 0.42, r1: r * 0.98, y0: 1.95, y1: 0.45, t: 0.15 });
  }
  *lunge() {
    const G = this.G;
    this.snd('wail', { vol: 0.4, rate: 1.35 });
    yield* this.do('wind', 0.55, dt => this.face(dt, 8));
    const y = this.yaw;
    G.haz.line(this.p, y, 0.85, 7.5, 0.38, 0);
    yield* this.do('wind2', 0.38);
    this.ghost = true;
    const f = this.fwd(21);
    let hit = false;
    this.snd('claw', { vol: 0.8, rate: 0.9 });
    yield* this.do('claw', 0.34, () => {
      this.vel[0] = f[0];
      this.vel[2] = f[2];
      if (!hit && this.dh() < 1.25 && Math.abs(G.hero.p[1] - this.p[1]) < 1.6) hit = G.hero.struck(1.5, this.p);
      if (Math.random() < 0.5) G.fx.add({ ty: T.SMOKE, p: [this.p[0], this.p[1] + 1, this.p[2]], l: 0.5, s: 0.5, gr: 1, c: [0.05, 0.045, 0.07] });
    });
    this.ghost = false;
    this.vel[0] *= 0.2;
    this.vel[2] *= 0.2;
    yield* this.do('rest', 0.95);
    this.act = '';
  }
  *wail() {
    const G = this.G;
    yield* this.do('inhale', 0.65, dt => {
      this.face(dt, 3);
      this.vel[0] *= 0.9;
      this.vel[2] *= 0.9;
    });
    this.snd('wail', { vol: 0.8 });
    G.haz.ring(this.p, 7.5, 0.95, 1, { c: [1.1, 0.5, 1.5], h: 1.1 });
    G.fx.shake = Math.max(G.fx.shake, 0.25);
    yield* this.do('wail', 1.0);
    yield* this.do('rest', 0.5);
    this.act = '';
  }
  pose(dt) {
    const s = this.a.sk;
    this.ph += dt;
    const b = Math.sin(this.ph * 1.6),
      sp = Math.hypot(this.vel[0], this.vel[2]),
      u = this.at,
      A = this.act;
    let w = 11,
      z = 0.72;
    const T_ = {
        L: 0.16 + sp * 0.05,
        tw: 0.05 * b,
        hd: 0.3,
        hy: 0.1 * Math.sin(this.ph * 0.7),
        y: 0.04,
        aL: [-0.35, 0, 0.12],
        aR: [-0.35, 0, -0.12],
        fL: -0.5,
        fR: -0.5,
        hL: 0.15 * b,
        hR: -0.15 * b,
        gL: 0.35 + 0.15 * Math.sin(this.ph * 2.3),
        gR: 0.35 + 0.15 * Math.sin(this.ph * 2.9),
      },
      W = o => Object.assign(T_, o);
    let sh = 0;
    if (A === 'wind' || A === 'wind2') {
      w = A === 'wind' ? 10 : 14;
      W({
        L: -0.2,
        hd: -0.16,
        y: 0.12,
        tw: 0.1,
        aL: [-2.55, 0, 0.62],
        aR: [-2.55, 0, -0.62],
        fL: -0.55,
        fR: -0.55,
        hL: -0.7,
        hR: -0.7,
        gL: -0.5,
        gR: -0.5,
      });
      sh = smooth(0.2, 0.5, u) * 0.02;
    } else if (A === 'claw') {
      w = 27;
      z = 0.55;
      const o = smooth(0.02, 0.16, u);
      W({
        L: 0.62,
        hd: -0.25,
        y: -0.1,
        tw: -0.18,
        aL: [-0.4, 0, -0.3],
        aR: [lerp(-2.5, -0.35, o), 0, lerp(-0.6, 0.3, o)],
        fL: -0.12,
        fR: -0.12,
        hL: 0.5,
        hR: 0.5,
        gL: 0.95,
        gR: 0.95,
      });
    } else if (A === 'inhale') {
      w = 7;
      W({ L: -0.3, hd: -0.62, y: 0.16, aL: [-0.7, 0, 0.85], aR: [-0.7, 0, -0.85], fL: -0.9, fR: -0.9, gL: -0.3, gR: -0.3 });
    } else if (A === 'wail') {
      w = 22;
      const k = Math.exp(-u * 1.1);
      W({ L: 0.42 * k, hd: -0.42, y: 0.05, aL: [-1.1, 0, 1.2 * k + 0.2], aR: [-1.1, 0, -1.2 * k - 0.2], fL: -0.1, fR: -0.1, gL: -0.6, gR: -0.6 });
      sh = 0.05 * k;
    } else if (A === 'stun') {
      w = 17;
      const k = Math.exp(-u * 2.2);
      W({
        L: -0.18 * k + 0.1,
        hd: 0.3 - 0.5 * k,
        y: -0.05,
        tw: 0.3 * k,
        aL: [-0.9 * k, 0, 1.0 * k],
        aR: [-0.9 * k, 0, -1.0 * k],
        gL: -0.4 * k,
        gR: -0.4 * k,
      });
    } else if (A === 'rest') {
      w = 7;
      W({ L: 0.42, hd: 0.5, y: -0.08, aL: [-0.15, 0, 0.05], aR: [-0.15, 0, -0.05], fL: -0.25, fR: -0.25, gL: 0.7, gR: 0.7 });
    } else if (A === 'die') {
      w = u < 0.3 ? 15 : 9;
      const f = smooth(0.22, 0.75, u);
      W({
        L: lerp(-0.55, 0.5, f),
        hd: lerp(-0.9, 0.7, f),
        y: lerp(0.12, -1.05, f),
        tw: 0.35,
        aL: [lerp(-2.0, -0.2, f), 0, lerp(1.1, 0.2, f)],
        aR: [lerp(-1.6, -0.2, f), 0, -lerp(1.2, 0.2, f)],
        fL: -0.3,
        fR: -0.3,
        gL: -0.6,
        gR: -0.6,
      });
    }
    const o = settle(this.o || (this.o = {}), T_, w, dt, z),
      n = sh * Math.sin(u * 58);
    s.reset();
    s.root = [0, 0.05 * b + o.y, 0];
    E(s, 'hips', o.L * 0.35, o.tw * 0.6, 0);
    E(s, 'chest', o.L * 0.65 + n, o.tw, 0.03 * b);
    E(s, 'neck', o.hd * 0.5, 0, 0);
    E(s, 'head', o.hd * 0.5 - n, o.hy, 0.05 * Math.sin(this.ph));
    E(s, 'armL', ...o.aL);
    E(s, 'armR', ...o.aR);
    E(s, 'foreL', o.fL, 0, 0);
    E(s, 'foreR', o.fR, 0, 0);
    E(s, 'handL', o.hL, 0, 0);
    E(s, 'handR', o.hR, 0, 0);
    E(s, 'fingL', o.gL, 0, 0);
    E(s, 'fingR', o.gR, 0, 0);
  }
}
// ------------------------------------------------------------------ paper Raven
export class Raven extends Foe {
  init() {
    this.hp = this.max = 15;
    this.poise = this.pmax = 6;
    this.r = 0.45;
    this.cy = 0.05;
    this.hh = 0.55;
    this.mat = 'paper';
    this.weight = 0.45;
    this.fly = true;
    this.gy = this.p[1];
    this.p[1] += 3;
    this.xp = 5;
    this.a.scale = 1.15;
    this.oa = rnd(TAU);
    this.pass = true;
    this.flap = 9;
    this.pit = 0;
    this.rol = 0;
    this.fr = 2.5;
    this.dieT = 0.5;
    this.a.u.uEdge.value.set(2.2, 0.7, 0.2);
  }
  get give() {
    return [
      ['body', 1, 1.2],
      ['head', 2, 0.8],
      ['w1L', 2, 0.7],
      ['w1R', 2, 0.7],
    ];
  }
  *brain() {
    let t = rnd(0.8);
    while (true) {
      const dt = yield;
      t += dt;
      const h = this.G.hero.p;
      this.oa += dt * 0.55;
      const to = [h[0] + Math.sin(this.oa) * 5.5, h[1] + 3.1 + 0.4 * Math.sin(this.oa * 2.3), h[2] + Math.cos(this.oa) * 5.5];
      this.steer(to, 5.5, 2.4, dt);
      this.flap = 9;
      if (t > 2 && this.dh() < 9 && this.turn()) {
        yield* this.dive();
        this.tok = false;
        t = -rnd(0.2, 1.4);
      }
    }
  }
  steer(to, sp, k, dt) {
    const d = v.sub(to, this.p),
      l = v.len(d),
      w = v.mul(d, Math.min(sp, l * 2) / (l || 1));
    for (let i = 0; i < 3; i++) this.vel[i] = damp(this.vel[i], w[i], k, dt);
    const y = Math.atan2(this.vel[0], this.vel[2]),
      e = angd(this.yaw, y);
    this.yaw += e * (1 - Math.exp(-6 * dt));
    this.rol = damp(this.rol, clamp(-e * 1.4, -0.9, 0.9), 6, dt);
    this.pit = damp(this.pit, clamp(-this.vel[1] * 0.1, -0.7, 0.9), 6, dt);
  }
  *dive() {
    const G = this.G;
    this.snd('caw', { vol: 0.75, rate: rnd(0.9, 1.15) });
    this.gl = 1;
    yield* this.do('aim', 0.6, dt => {
      this.vel = v.mul(this.vel, Math.exp(-5 * dt));
      this.vel[1] = 1.0;
      this.face(dt, 10);
      this.flap = 20;
      this.pit = damp(this.pit, -0.4, 8, dt);
      this.rol = damp(this.rol, 0, 8, dt);
    });
    const m = G.hero.mid,
      d = v.norm(v.sub(v.sub(m, [0, 0.25, 0]), this.p));
    this.yaw = Math.atan2(d[0], d[2]);
    let hit = false;
    this.snd('wings', { vol: 0.6, rate: 1.3 });
    yield* this.do('dive', 0.72, (dt, k) => {
      this.vel = v.mul(d, 15 * (1 - k * 0.35));
      if (this.p[1] < this.gy + 0.55 && this.vel[1] < 0) {
        this.vel[1] = 0;
        d[1] = 0;
      }
      this.pit = damp(this.pit, k < 0.6 ? 0.5 : 0, 10, dt);
      this.flap = 0;
      if (!hit && v.dist(this.p, G.hero.mid) < 0.95) hit = G.hero.struck(1, this.p, { kb: 0.7 });
    });
    this.gl = 0;
    yield* this.do('low', 0.95, dt => {
      this.steer(v.add(this.p, [Math.sin(this.yaw) * 3, 0.15, Math.cos(this.yaw) * 3]), 2.0, 2, dt);
      this.flap = 12;
    });
    this.act = '';
  }
  move(dt) {
    if (this.st === 'stun') {
      this.vel[1] -= 12 * dt;
    } else if (this.gone) this.vel[1] -= 9 * dt;
    this.p[1] = Math.max(this.gy + 0.35, this.p[1] + this.vel[1] * dt);
    const y = this.vel[1];
    super.move(dt);
    this.vel[1] = y;
    if (Math.random() < dt * 1.2 && !this.gone)
      this.G.fx.add({ ty: T.PAGE, p: this.p, v: [rnd(-0.5, 0.5), -0.3, rnd(-0.5, 0.5)], l: 1.2, s: 0.06, c: [1, 1, 1], sw: 6, sp: 3 });
  }
  pose(dt) {
    const s = this.a.sk;
    this.ph += dt * (this.flap || 0);
    s.reset();
    const f = this.flap ? Math.sin(this.ph) * 0.75 + 0.1 : 0.25,
      g = this.flap ? Math.sin(this.ph - 0.9) * 0.65 : -0.35,
      st = this.act === 'stun' ? 1 : 0;
    E(s, 'body', this.pit + st * Math.sin(this.at * 14), 0, this.rol + st * this.at * 7);
    E(s, 'head', -this.pit * 0.5, 0, 0);
    E(s, 'w1L', 0, this.act === 'dive' ? 0.55 : 0, f);
    E(s, 'w1R', 0, this.act === 'dive' ? -0.55 : 0, -f);
    E(s, 'w2L', 0, this.act === 'dive' ? 0.35 : 0, g);
    E(s, 'w2R', 0, this.act === 'dive' ? -0.35 : 0, -g);
    this.dy = this.flap ? -f * 0.08 : 0;
    this.a.u.uGlowK.value = this.gl ? 2.2 : 1;
  }
}
// ------------------------------------------------------------------ Dancer: untouchable while she turns
export class Dancer extends Foe {
  init() {
    this.hp = this.max = 92;
    this.poise = this.pmax = 44;
    this.r = 0.46;
    this.cy = 1.15;
    this.hh = 1.05;
    this.mat = 'porcelain';
    this.weight = 1.3;
    this.xp = 15;
    this.sa = 0;
    this.sv = 0;
    this.k = { s: 0, a: 0, d: 0, x: 0 };
    this.bits = 'clock';
    this.dieT = 1.05;
    this.bt = 0.5;
    this.a.u.uEdge.value.set(1.2, 1.4, 2.2);
  }
  get give() {
    return [
      ['hips', 0, 0.4],
      ['chest', 1, 0.75],
      ['head', 2, 1.0],
      ['armL', 2, 0.6],
      ['armR', 2, 0.6],
    ];
  }
  guard(d, heavy) {
    if (this.act === 'spin' && !heavy && this.G.hero.reqT <= 0) {
      this.vel[0] += d[0] * 2;
      this.vel[2] += d[2] * 2;
      return true;
    }
    if (this.act === 'spin' && heavy) {
      this.stun(1.6);
    }
    return false;
  }
  *brain() {
    yield* this.wait(rnd(0.2, 0.7), dt => this.face(dt, 5));
    let t = 0;
    while (true) {
      const dt = yield;
      t += dt;
      const d = this.dh(),
        a = this.ah();
      this.face(dt, 5);
      this.sv = damp(this.sv, 1.2, 3, dt);
      const s = Math.sin(this.G.time * 0.9 + this.ph),
        f = this.fwd(),
        w = d > 4.2 ? 1 : d < 2.6 ? -0.7 : 0;
      this.vel[0] = damp(this.vel[0], (f[0] * w + f[2] * s * 0.7) * 2.4, 3.5, dt);
      this.vel[2] = damp(this.vel[2], (f[2] * w - f[0] * s * 0.7) * 2.4, 3.5, dt);
      if (t > 0.8 && d < 8 && this.turn()) {
        yield* d < 3.6 && rnd() < 0.55 ? this.kick() : this.spin();
        this.tok = false;
        t = -rnd(0.5, 1.2);
      }
    }
  }
  *spin() {
    const G = this.G;
    this.snd('spin', { vol: 0.7 });
    G.fx.sigil(0, this.p, 1.7, 1.7, 0.7);
    yield* this.do('up', 0.7, dt => {
      this.sv = damp(this.sv, 14, 3, dt);
      this.vel[0] *= 0.92;
      this.vel[2] *= 0.92;
    });
    let cd = 0;
    this.ghost = true;
    let ang = this.ah(),
      hits = 0;
    yield* this.do('spin', 2.5, (dt, k) => {
      ang += clamp(angd(ang, this.ah()), -1.7 * dt, 1.7 * dt);
      const sp = 6.6 * smooth(0, 0.15, k);
      this.vel[0] = damp(this.vel[0], Math.sin(ang) * sp, 5, dt);
      this.vel[2] = damp(this.vel[2], Math.cos(ang) * sp, 5, dt);
      this.sv = damp(this.sv, 24, 5, dt);
      cd -= dt;
      if (cd <= 0 && this.dh() < 1.45 && G.hero.p[1] - this.p[1] < 1.9) {
        if (G.hero.struck(1.5, this.p)) cd = 0.8;
      }
      if (Math.random() < dt * 40) {
        const a = rnd(TAU);
        G.fx.add({
          ty: T.SPARK,
          p: [this.p[0] + Math.sin(a) * 0.85, this.p[1] + 1.28, this.p[2] + Math.cos(a) * 0.85],
          v: [Math.cos(a) * 7, rnd(-1, 1), -Math.sin(a) * 7],
          l: 0.2,
          s: 0.08,
          c: [2.4, 2, 1.8],
        });
      }
    });
    this.ghost = false;
    this.weak = 1.5;
    yield* this.do('dizzy', 1.8, dt => {
      this.sv = damp(this.sv, 0, 2.2, dt);
    });
    this.weak = 1;
    this.act = '';
  }
  *kick() {
    const G = this.G;
    yield* this.do('chamber', 0.52, dt => {
      this.face(dt, 9);
      this.vel[0] *= 0.9;
      this.vel[2] *= 0.9;
      this.sv = damp(this.sv, 0, 9, dt);
      this.sa += angd(this.sa, 0) * (1 - Math.exp(-9 * dt));
    });
    G.haz.cone(this.p, this.yaw, 1.15, 2.9, 0.3, 1.5, {
      fx: () => {
        this.snd('cut3', { vol: 0.6, rate: 1.2 });
      },
    });
    yield* this.do('pre', 0.26);
    const f = this.fwd(6);
    this.vel[0] += f[0];
    this.vel[2] += f[2];
    yield* this.do('kick', 0.4, dt => {
      this.sv = 15;
    });
    yield* this.do('dizzy', 0.6, dt => {
      this.sv = damp(this.sv, 0, 5, dt);
    });
    this.act = '';
  }
  pose(dt) {
    const s = this.a.sk;
    this.ph += dt;
    const A = this.act,
      u = this.at,
      K = this.k;
    if (A === 'die') this.sv = damp(this.sv, 34, 7, dt);
    this.sa += this.sv * dt;
    const sp = A === 'up' || A === 'spin' ? 1 : 0;
    settle(K, { s: sp, d: A === 'dizzy' || A === 'stun' ? 1 : 0, x: A === 'die' ? 1 : 0 }, 9, dt, 0.6);
    settle(K, { a: A === 'chamber' || A === 'pre' ? 1 : A === 'kick' ? 2 : 0 }, A === 'kick' ? 24 : 12, dt, 0.55);
    s.reset();
    const b = Math.sin(this.ph * 1.8),
      d = K.d,
      x = K.x,
      w = d * 0.16 + x * 0.05;
    E(s, 'spin', w * Math.sin(this.ph * 5), this.sa, w * Math.cos(this.ph * 4.3));
    s.root = [0, 0.03 * b * (1 - K.s) + x * 0.1, 0];
    E(s, 'hips', d * 0.15 - x * 0.12, 0, 0);
    E(s, 'chest', -0.06 + d * 0.42 - K.s * 0.1 - x * 0.45, 0.1 * b, 0.04 * b);
    E(s, 'head', -0.06 + d * 0.5 - x * 0.6, 0.3 * Math.sin(this.ph * 0.8) * (1 - K.s), 0.1 * b + d * 0.3);
    const up = 1 - K.s,
      kk = Math.min(1, K.a),
      k2 = clamp(K.a - 1, -0.2, 1.2),
      az = lerp(lerp(lerp(1.95, 1.25, K.s), -0.2, d), 2.5, x),
      ax = lerp(-0.5 * up, 0, d) - kk * 0.6;
    E(s, 'armL', ax, 0, az);
    E(s, 'armR', ax, 0, -az);
    E(s, 'foreL', -0.15 - 0.35 * up, 0, lerp(0.75 * up, 0, d));
    E(s, 'foreR', -0.15 - 0.35 * up, 0, -lerp(0.75 * up, 0, d));
    E(s, 'thighL', lerp(lerp(-1.05, -0.3, K.s), -0.1, d) + kk * -0.55 + k2 * -0.2, 0, lerp(0.75, 1.05, K.s) * (1 - d * 0.8));
    E(s, 'shinL', lerp(1.75, 0.25, K.s) * (1 - d * 0.7) * (1 - k2 * 0.95) + kk * 0.3 * (1 - k2), 0, 0);
    E(s, 'footL', 0.7, 0, 0);
    E(s, 'thighR', d * -0.12, 0, 0.055);
    E(s, 'shinR', d * 0.2, 0, 0);
    E(s, 'footR', 0.62, 0, 0);
    this.a.u.uGlowK.value = 1 + K.s * 2 + x * 4;
  }
}
// ------------------------------------------------------------------ Chorister: an organ for a face
export class Chorister extends Foe {
  init() {
    this.hp = this.max = 64;
    this.poise = this.pmax = 26;
    this.r = 0.44;
    this.cy = 1.2;
    this.hh = 1.15;
    this.mat = 'flesh';
    this.weight = 1.5;
    this.xp = 14;
    const n = 6;
    this.C = new Chains(
      this.a,
      [...Array(n).keys()].map(i => ({ b: [`r${i}_0`, `r${i}_1`], k: 0.09, kf: 0.55, w: 1, g: 6, drag: 0.955 })),
    );
    this.C.ring(
      [...Array(n).keys()].map(i => `r${i}_0`),
      0.3,
    );
    this.k = {};
    this.bits = 'pipe';
    this.dieT = 1.1;
    this.bt = 0.4;
    this.a.u.uEdge.value.set(1.5, 1.0, 2.4);
  }
  get give() {
    return [
      ['hips', 0, 0.4],
      ['chest', 1, 0.65],
      ['neck', 2, 0.55],
      ['head', 2, 0.7],
      ['armL', 2, 0.8],
      ['armR', 2, 0.8],
    ];
  }
  *brain() {
    yield* this.wait(rnd(0.3, 1), dt => this.face(dt, 3));
    let t = 0;
    while (true) {
      const dt = yield;
      t += dt;
      const d = this.dh();
      this.face(dt, 3.5);
      const f = this.fwd(),
        w = d < 5 ? -1 : d > 9 ? 1 : 0;
      this.vel[0] = damp(this.vel[0], f[0] * w * 1.7, 3, dt);
      this.vel[2] = damp(this.vel[2], f[2] * w * 1.7, 3, dt);
      if (d < 2.4 && t > 0.4) {
        yield* this.blast();
        t = -0.8;
        continue;
      }
      if (t > 1 && this.turn()) {
        yield* pick([this.sing, this.sing, this.chord]).call(this);
        this.tok = false;
        t = -rnd(0.6, 1.6);
        if (rnd() < 0.5) yield* this.sink();
      }
    }
  }
  mouth(i) {
    return this.at_('head', this.m.mouths[i % this.m.mouths.length]);
  }
  *sing() {
    const G = this.G;
    yield* this.do('inhale', 0.6, dt => {
      this.face(dt, 5);
      this.vel[0] *= 0.9;
      this.vel[2] *= 0.9;
    });
    for (let i = 0; i < 4; i++) {
      this.act = 'sing';
      this.at = 0;
      const o = this.mouth(i),
        a = this.yaw + (i - 1.5) * 0.5;
      G.haz.orb(o, [Math.sin(a) * 4.6, 1.4, Math.cos(a) * 4.6], {
        home: 1.9,
        hd: 0.35,
        he: 3.4,
        l: 5,
        dmg: 1,
        c: [1.5, 0.5, 2.2],
        s: 0.26,
        wob: 0.5,
      });
      G.au.play('voice', { at: this.p, vol: 0.35, rate: Math.pow(2, (G.au.chord()[i % 3] - 2) / 12) });
      yield* this.wait(0.22);
    }
    yield* this.do('rest', 0.7);
    this.act = '';
  }
  *chord() {
    const G = this.G;
    yield* this.do('inhale', 0.75, dt => {
      this.vel[0] *= 0.9;
      this.vel[2] *= 0.9;
    });
    for (let k = 0; k < 2; k++) {
      this.act = 'sing';
      this.at = 0;
      this.snd('blast', { vol: 0.6 });
      G.haz.ring(this.p, 9, 1.25, 1, { c: [1.0, 0.35, 1.7], h: 1.2 });
      G.fx.shake = Math.max(G.fx.shake, 0.2);
      yield* this.wait(0.55);
    }
    yield* this.do('rest', 0.8);
    this.act = '';
  }
  *blast() {
    const G = this.G;
    G.haz.circle(this.p, 2.6, 0.55, 1, {
      c: [1.4, 0.3, 1.8],
      kb: 1.5,
      fx: e => {
        this.snd('blast', { vol: 0.75, rate: 1.2 });
        G.fx.ring(e.p, 0.4, 2.9, 1.6, 0.4, [1.2, 0.5, 2], 1.2);
      },
    });
    yield* this.do('inhale', 0.55);
    yield* this.do('sing', 0.5);
    this.act = '';
  }
  *sink() {
    const G = this.G;
    this.pass = true;
    G.fx.sigil(1, this.p, 1.6, 1.6, 0.5, { c: [0.4, 0.5, 1] });
    this.snd('wade1', { vol: 0.7 });
    yield* this.do('sink', 0.55, (dt, k) => {
      this.dy = -2.5 * k * k;
      this.a.u.uDis.value = k * 0.8;
    });
    const h = G.hero.p;
    for (let i = 0; i < 8; i++) {
      const a = rnd(TAU),
        r = rnd(5.5, 8.5),
        p = [h[0] + Math.sin(a) * r, 0, h[2] + Math.cos(a) * r],
        o = p.slice();
      G.bound(o, 0.8);
      if (Math.hypot(o[0] - p[0], o[2] - p[2]) < 0.1 && G.ground.height(p[0], p[2], this.p[1] + 0.6, 0.6) > -100) {
        this.p[0] = p[0];
        this.p[2] = p[2];
        break;
      }
    }
    G.fx.sigil(1, this.p, 1.6, 1.6, 0.5, { c: [0.4, 0.5, 1] });
    this.yaw = this.ah();
    this.C.first = true;
    yield* this.do('rise', 0.55, (dt, k) => {
      this.dy = -2.5 * (1 - k) * (1 - k);
      this.a.u.uDis.value = (1 - k) * 0.8;
    });
    this.dy = 0;
    this.a.u.uDis.value = 0;
    this.pass = false;
    this.act = '';
  }
  stun(s) {
    this.dy = 0;
    this.pass = false;
    this.a.u.uDis.value = 0;
    super.stun(s);
  }
  pose(dt) {
    const s = this.a.sk;
    this.ph += dt;
    const b = Math.sin(this.ph * 1.5),
      A = this.act,
      u = this.at;
    let T_ = { L: 0.05, ar: 0.15, hd: 0, y: 0 },
      w = 10,
      sh = 0;
    if (A === 'inhale') {
      T_ = { L: -0.38, ar: 0.7, hd: 0.1, y: 0.08 };
      w = 7;
    } else if (A === 'sing') {
      T_ = { L: 0.3 * Math.exp(-u * 3), ar: 1.35, hd: -0.12, y: 0.02 };
      sh = 0.025;
      w = 18;
    } else if (A === 'stun') {
      T_ = { L: -0.3 * Math.exp(-u * 3), ar: 0.9 * Math.exp(-u * 2), hd: 0.2, y: -0.05 };
      w = 15;
    } else if (A === 'die') {
      const f = smooth(0.35, 0.9, u);
      T_ = { L: lerp(-0.65, 0.3, f), ar: lerp(1.9, 0.3, f), hd: -0.2, y: -0.9 * f };
      sh = 0.05;
      w = 11;
    }
    const c = settle(this.k, T_, w, dt, 0.6),
      n = sh * Math.sin(u * 90);
    s.reset();
    s.root = [0, 0.03 * b + c.y, 0];
    E(s, 'hips', c.L * 0.3, 0, 0);
    E(s, 'chest', c.L + n, 0, 0.03 * b);
    E(s, 'neck', c.L * 0.4, 0, 0);
    E(s, 'head', -c.L * 0.5 + c.hd - n, 0, 0.06 * b);
    E(s, 'armL', -0.2 - c.ar * 0.5, 0, c.ar * 0.8);
    E(s, 'armR', -0.2 - c.ar * 0.5, 0, -c.ar * 0.8);
    E(s, 'foreL', -0.2 - c.ar * 0.15, 0, 0);
    E(s, 'foreR', -0.2 - c.ar * 0.15, 0, 0);
    this.a.u.uGlowK.value = 1 + (A === 'die' ? 4 : A === 'sing' ? 0.8 : 0);
  }
}
export const KIND = { wick: Wick, mourner: Mourner, raven: Raven, dancer: Dancer, chorister: Chorister };
