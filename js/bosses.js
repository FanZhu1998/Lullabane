// The three who conduct: the Topiarist, the Governess, Mother Hush.
import { U } from './gfx.js';
import { Foe } from './foes.js';
import { Chains } from './actor.js';
import { T } from './fx.js';
import { v, q, clamp, lerp, smooth, damp, rnd, TAU, angd, pick, settle } from './mathx.js';
const E = (s, n, x, y, z) => s.setE(n, x, y, z);
/** the great ones carry weight: they go past where they meant to stop, and come back */
const ease = (o, t, k, dt) => settle(o, t, k * 1.35, dt, k > 14 ? 0.52 : 0.68);
export class Boss extends Foe {
  get boss() {
    return true;
  }
  get give() {
    return [
      ['chest', 0, 0.3],
      ['head', 1, 0.55],
    ];
  }
  init() {
    this.weight = 60;
    this.ghost = true;
    this.phase = 1;
    this.cur = {};
    this.want = {};
    this.rate = 6;
    this.bk = 0;
    this.born = 1.6;
    this.dieT = 3.4;
    this.bt = 2.1;
    this.a.u.uEdge.value.set(2.0, 1.1, 0.4);
    this.last = '';
    this.setup();
    this.pmax = this.poise = this.pmx;
    this.a.u.uRim.value = 1.55;
    this.key = this.G.fx.light(this.p, [0.5, 0.66, 1.15], 3.2, 13);
  }
  damage(n, d, heavy, h, light, sw) {
    if (this.gone || this.st === 'born' || this.immune) return;
    n *= this.weak || 1;
    if (this.bk > 0) n *= 1.6;
    this.hp -= n;
    this.reel(d, sw, heavy, light);
    this.fl *= 0.6;
    this.G.ui.bossHp(this.hp / this.max, this.poise / this.pmax, this.bk > 0);
    if (this.bk <= 0) this.poise -= n * (heavy ? 1.3 : 0.8) * (h.reqT > 0 ? 0.8 : 1);
    if (this.hp <= 0) {
      this.hp = 0;
      this.die(d);
      return 'dead';
    }
    if (this.phase < this.phases.length && this.hp / this.max < this.phases[this.phase]) {
      this.phase++;
      this.poise = this.pmax;
      this.bk = 0;
      this.co = this.turnPhase();
      this.co.next();
      return 'hit';
    }
    if (this.poise <= 0 && this.bk <= 0 && !this.nobreak) {
      this.break_();
    }
    return 'hit';
  }
  break_() {
    const G = this.G;
    this.bk = 5;
    this.tok = false;
    this.dy2 = 0;
    this.immune = false;
    this.pass = false;
    for (const e of G.haz.l) if (e.k === 'h') e.stop = true;
    G.stop(0.16);
    G.fx.shake = 1;
    G.slowmo(0.35, 0.7);
    this.snd('snap', { vol: 0.9 });
    this.snd('porc', { vol: 0.7, rate: 0.7 });
    G.fx.ring([this.p[0], this.p[1] + 0.2, this.p[2]], 0.5, 5, 2, 0.6, [2, 1.6, 0.9], 1.4);
    {
      const c = G.cam.fwd,
        p = [this.p[0] - c[0] * 1.3, this.p[1] + this.m.h * this.a.scale * 0.52, this.p[2] - c[2] * 1.3];
      G.fx.rose(p, 2.3, [0, 1.5, 0]);
      G.plate(p, 0.34);
      this.flex.kick(v.mul(c, 1), 8);
    }
    for (let i = 0; i < 24; i++) {
      const a = rnd(TAU);
      G.fx.add({
        ty: T.SPARK,
        p: [this.p[0], this.p[1] + rnd(1, 4), this.p[2]],
        v: [Math.cos(a) * rnd(3, 10), rnd(0, 8), Math.sin(a) * rnd(3, 10)],
        l: rnd(0.4, 0.9),
        s: 0.1,
        c: [2.8, 2.1, 1],
        g: 9,
      });
    }
    G.ui.tag('Dissonance');
    this.act = 'broken';
    this.at = 0;
    this.co = this.broken();
    this.co.next();
  }
  *broken() {
    while (this.bk > 0) {
      const dt = yield;
      this.bk -= dt;
      this.act = 'broken';
    }
    this.poise = this.pmax;
    this.G.ui.bossHp(this.hp / this.max, 1, false);
    yield* this.recover();
    this.act = '';
  }
  *recover() {
    yield* this.do('rise', 0.8);
  }
  *turnPhase() {
    yield* this.do('rage', 1.6);
    this.act = '';
  }
  stun() {}
  dispose() {
    this.G.fx.unlight(this.key);
    super.dispose();
  }
  die(d) {
    const G = this.G;
    this.dd = d;
    this.burst_ = false;
    this.crk = 0;
    this.gone = true;
    this.st = 'die';
    this.t = 0;
    this.act = 'broken';
    this.at = 0;
    this.co = null;
    G.haz.clear();
    G.fx.shake = 1.2;
    G.onBossDown(this);
  }
  update(dt) {
    const r = super.update(dt);
    const c = this.G.cam.fwd;
    this.key.p = [this.p[0] - c[0] * 2.4 + c[2] * 2.2, this.p[1] + this.m.h * 0.8 + 1.5, this.p[2] - c[2] * 2.4 - c[0] * 2.2];
    this.key.i = 3.2 * (1 - this.a.u.uDis.value);
    if (this.st === 'die') {
      const G = this.G,
        k = this.t / this.dieT;
      this.crk -= dt;
      if (this.crk < 0 && this.t < this.bt) {
        this.crk = lerp(0.42, 0.13, this.t / this.bt);
        const w = this.m.h * 0.16,
          p = [this.p[0] + rnd(-w, w) - c[0] * w, this.p[1] + rnd(0.25, 0.8) * this.m.h * this.a.scale, this.p[2] + rnd(-w, w) - c[2] * w];
        G.fx.rose(p, rnd(0.7, 1.3), [0, 1, 0]);
        G.fx.debris(this.mat, p, [rnd(-1, 1), 0.6, rnd(-1, 1)], [0, 0, 0], 0, this.p[1] + 0.05, this);
        G.fx.light(p, [1, 0.8, 0.5], 5, 9, 0.2);
        this.a.mark(p, v.norm([rnd(-1, 1), rnd(-1, 1), rnd(-0.4, 0.4)]), 1.6);
        this.flex.kick(v.norm([rnd(-1, 1), 0, rnd(-1, 1)]), 5);
        this.snd('porc', { vol: 0.5, rate: rnd(0.6, 1.1) });
        G.fx.shake = Math.max(G.fx.shake, 0.3);
      }
      if (Math.random() < dt * (this.burst_ ? 60 : 16)) {
        const p = [this.p[0] + rnd(-1.4, 1.4), this.p[1] + rnd(0.5, this.m.h), this.p[2] + rnd(-1.4, 1.4)];
        G.fx.add({ ty: T.MOTH, p, v: [rnd(-3, 3), rnd(1, 5), rnd(-3, 3)], l: rnd(1, 2.4), s: rnd(0.1, 0.24), c: [0.26, 0.19, 0.23], sw: 14 });
      }
    }
    return r;
  }
  scatter() {
    this.burst_ = true;
    const G = this.G,
      c = G.cam.fwd,
      p = [this.p[0] - c[0] * 1.2, this.p[1] + this.m.h * this.a.scale * 0.5, this.p[2] - c[2] * 1.2];
    G.fx.burst(p, this, [0, 1, 0], 4);
    G.fx.rose(p, 3.0, [0, 2, 0]);
    G.fx.chord([this.p[0], this.p[1] + 0.05, this.p[2]], this.yaw, false, 2.1);
    G.plate(p, 0.42);
    this.snd('burst', { vol: 1 });
    this.snd('porc', { vol: 0.8, rate: 0.6 });
    G.fx.shake = 1;
    G.P.flash.value = 0.3;
  }
  /** pick something other than last time */
  choose(l) {
    let k;
    for (let i = 0; i < 6; i++) {
      k = pick(l);
      if (k !== this.last) break;
    }
    this.last = k;
    return k;
  }
  step(dt, sp, a = this.ah(), k = 3) {
    const s = Math.sin(a) * sp,
      c = Math.cos(a) * sp;
    this.vel[0] = damp(this.vel[0], s, k, dt);
    this.vel[2] = damp(this.vel[2], c, k, dt);
  }
  brake(dt, k = 8) {
    const f = Math.exp(-k * dt);
    this.vel[0] *= f;
    this.vel[2] *= f;
  }
}
// ================================================================== I. The Topiarist
const upR = v.norm(v.cross([0, -0.2 / 1.0198, 1 / 1.0198], [1, 0, 0])),
  fwR = v.norm([0, -0.2, 1]),
  invShears = q.inv(q.frame(fwR, upR));
export class Topiarist extends Boss {
  setup() {
    this.hp = this.max = 2000;
    this.r = 1.0;
    this.cy = 1.3;
    this.hh = 1.9;
    this.mat = 'wood';
    const n = 6;
    this.C = new Chains(
      this.a,
      [...Array(n).keys()].map(i => ({ b: [`c${i}_0`, `c${i}_1`], k: 0.05, kf: 0.55, w: 1.2, g: 7, drag: 0.955 })),
    );
    this.a.scale = 1.0;
    this.wk = 0;
    this.lt = this.G.fx.light(this.p, [1, 0.42, 0.16], 3.4, 10);
    this.a.sk.poleHint = { thighL: [0.2, 0, 1], thighR: [-0.2, 0, 1], armL: [0.4, 0, -1], armR: [-0.4, 0, -1] };
  }
  *brain() {
    const G = this.G,
      P2 = this.phase > 1;
    while (true) {
      this.act = 'walk';
      const t0 = rnd(0.55, 1.1) * (P2 ? 0.7 : 1);
      let t = 0;
      while (t < t0 || this.dh() > 9.5) {
        const dt = yield;
        t += dt;
        const d = this.dh();
        this.face(dt, 2.6);
        this.step(dt, d > 3.6 ? (P2 ? 3.2 : 2.5) : 0, this.yaw);
        if (t > 3.4) break;
      }
      const d = this.dh(),
        k = this.choose(
          d < 4.4 ? ['snip', 'sweep', 'slam', P2 ? 'radial' : 'snip'] : d < 8 ? ['slam', 'lunge', 'thorns', 'sweep'] : ['thorns', 'lunge', 'storm'],
        );
      yield* this[k]();
      if (P2 && rnd() < 0.35) {
        yield* this[d < 5 ? 'snip' : 'thorns']();
      }
      if (++this.n % (P2 ? 4 : 5) === 0) yield* this.storm();
    }
  }
  *snip() {
    const G = this.G;
    this.act = 'snipW';
    this.at = 0;
    this.snd('shears', { vol: 0.7 });
    yield* this.wait(0.3, dt => {
      this.face(dt, 7);
      this.brake(dt);
    });
    const y = (this.yaw = this.yaw + clamp(angd(this.yaw, this.ah()), -0.5, 0.5));
    G.haz.cone(this.p, y, 0.42, 5.6, 0.52, 2, {
      fx: () => {
        this.snd('snap', { vol: 0.85 });
        G.fx.shake = Math.max(G.fx.shake, 0.4);
        const f = this.fwd(3.6),
          p = [this.p[0] + f[0], this.p[1] + 1, this.p[2] + f[2]];
        for (let i = 0; i < 16; i++) G.fx.add({ ty: T.SPARK, p, v: [rnd(-7, 7), rnd(0, 7), rnd(-7, 7)], l: 0.3, s: 0.1, c: [2.6, 2.4, 2.8], g: 8 });
      },
    });
    yield* this.wait(0.5);
    const f = this.fwd(4);
    this.vel[0] += f[0];
    this.vel[2] += f[2];
    yield* this.do('snip', 0.28);
    yield* this.do('hold', this.phase > 1 ? 0.45 : 0.75);
    this.act = '';
  }
  *sweep() {
    const G = this.G;
    this.act = 'sweepW';
    this.at = 0;
    yield* this.wait(0.42, dt => {
      this.face(dt, 6);
      this.brake(dt);
    });
    const y = this.yaw;
    G.haz.cone(this.p, y, 1.55, 5.0, 0.48, 1.5, {
      hi: 2.2,
      fx: () => {
        this.snd('cut4', { vol: 0.9, rate: 0.7 });
        this.arc(y, 4.6);
      },
    });
    yield* this.wait(0.42);
    yield* this.do('sweep', 0.34);
    yield* this.do('hold2', 0.7);
    this.act = '';
  }
  arc(y, r) {
    this.G.fx.arc({ p: this.p, a0: y - 1.55, a1: y + 1.55, r0: r * 0.46, r1: r * 1.04, y0: 1.5, y1: 0.75, t: 0.2, life: 0.36 });
  }
  *slam() {
    const G = this.G;
    this.act = 'slamW';
    this.at = 0;
    this.snd('roar', { vol: 0.45, rate: 1.2 });
    yield* this.wait(0.45, dt => {
      this.face(dt, 6);
      this.brake(dt);
    });
    const d = clamp(this.dh(), 2.2, 4.4),
      f = this.fwd(d),
      p = [this.p[0] + f[0], this.p[1], this.p[2] + f[2]];
    G.haz.circle(p, 2.2, 0.55, 2, {
      from: this.p,
      fx: e => {
        this.snd('slam', { vol: 1 });
        G.fx.shake = 0.9;
        G.fx.puff(e.p, 16, 1.6);
        G.haz.ring(e.p, 12, 1.35, 1, { h: 1 });
        for (let i = 0; i < 6; i++) {
          const a = (i / 6) * TAU;
          G.haz.thorn([e.p[0] + Math.cos(a) * 1.3, e.p[1], e.p[2] + Math.sin(a) * 1.3], 0.7, 1);
        }
      },
    });
    yield* this.wait(0.45);
    yield* this.do('slam', 0.3);
    yield* this.do('hold', 0.95);
    this.act = '';
  }
  *lunge() {
    const G = this.G;
    this.act = 'snipW';
    this.at = 0;
    this.snd('shears', { vol: 0.8, rate: 0.85 });
    yield* this.wait(0.45, dt => {
      this.face(dt, 7);
      this.brake(dt);
    });
    const y = this.yaw;
    G.haz.line(this.p, y, 1.05, 11.5, 0.5, 0);
    yield* this.wait(0.5);
    const f = this.fwd(19);
    let hit = false;
    this.pass = true;
    yield* this.do('charge', 0.48, () => {
      this.vel[0] = f[0];
      this.vel[2] = f[2];
      if (!hit && this.dh() < 1.9 && G.hero.p[1] - this.p[1] < 2.5) hit = G.hero.struck(2, this.p, { kb: 1.4 });
    });
    this.pass = false;
    this.snd('snap', { vol: 0.9 });
    yield* this.do('snip', 0.25, dt => this.brake(dt, 9));
    yield* this.do('hold', 0.8);
    this.act = '';
  }
  *thorns() {
    const G = this.G,
      P2 = this.phase > 1;
    this.act = 'plunge';
    this.at = 0;
    this.say(['Stand still.', 'Be still, and be lovely.', 'You are growing crooked.']);
    yield* this.wait(0.55, dt => {
      this.face(dt, 5);
      this.brake(dt);
    });
    this.snd('thorns', { vol: 0.8 });
    G.fx.shake = 0.4;
    const n = P2 ? 9 : 6;
    for (let i = 0; i < n; i++) {
      const h = G.hero,
        k = i % 3 === 2 ? 0.55 : 0.15,
        p = [h.p[0] + h.vel[0] * k, this.floor(), h.p[2] + h.vel[2] * k];
      G.haz.circle(p, 1.35, 0.66, 1.5, {
        fx: e => {
          G.haz.thorn(e.p, 0.95, 1.2);
          this.snd('thorns', { vol: 0.55, rate: rnd(0.95, 1.3) });
          G.fx.puff(e.p, 5, 0.8);
          G.fx.petals(e.p, 4, 0.8);
        },
      });
      yield* this.wait(P2 ? 0.24 : 0.32);
    }
    yield* this.wait(0.5);
    this.act = '';
  }
  *radial() {
    const G = this.G;
    this.act = 'plunge';
    this.at = 0;
    yield* this.wait(0.5, dt => this.brake(dt));
    const o = rnd(TAU);
    for (let w = 0; w < 2; w++) {
      for (let i = 0; i < 7; i++) {
        const a = o + ((i + w * 0.5) / 7) * TAU;
        for (let r = 2.4; r < 14; r += 2.1) {
          const p = [this.p[0] + Math.sin(a) * r, this.floor(), this.p[2] + Math.cos(a) * r];
          if (!G.inside(p, 0.5)) continue;
          G.haz.circle(p, 0.95, 0.75 + r * 0.035, 1.5, { fx: e => G.haz.thorn(e.p, 0.75, 1) });
        }
      }
      this.snd('thorns', { vol: 0.8 });
      yield* this.wait(1.05);
    }
    this.act = '';
  }
  *storm() {
    const G = this.G;
    this.act = 'kneel';
    this.at = 0;
    this.weak = 1.45;
    this.say(['Every rose is a mouth I closed.', 'Let me cut you a kinder shape.']);
    yield* this.wait(0.7, dt => this.brake(dt));
    const w = this.phase > 1 ? 5 : 4;
    for (let k = 0; k < w; k++) {
      const o = this.heart(),
        n = 13,
        a0 = k * 0.24;
      this.snd('blast', { vol: 0.5, rate: 1.3 });
      for (let i = 0; i < n; i++) {
        const a = a0 + (i / n) * TAU;
        G.haz.orb([o[0], this.p[1] + 1.25, o[2]], [Math.sin(a) * 5.2, 0, Math.cos(a) * 5.2], {
          l: 3.4,
          ty: T.PETAL,
          spin: 5,
          s: 0.3,
          c: [3.2, 0.22, 0.3],
          dmg: 1,
        });
      }
      G.fx.ring([this.p[0], this.p[1] + 0.8, this.p[2]], 0.5, 3.4, 0.8, 0.5, [2.4, 0.3, 0.35], 0.9);
      yield* this.wait(0.78);
    }
    yield* this.wait(0.7);
    this.weak = 1;
    this.act = '';
  }
  *turnPhase() {
    const G = this.G;
    this.immune = true;
    this.act = 'rage';
    this.at = 0;
    G.haz.clear();
    this.snd('roar', { vol: 1 });
    G.slowmo(0.3, 0.9);
    this.say(['LOUDER, then. LOUDER.'], 1);
    yield* this.wait(1.0, dt => this.brake(dt));
    G.fx.shake = 1.2;
    G.haz.ring(this.p, 15, 1.4, 1, { h: 1.6 });
    G.pulse = 1;
    this.a.u.uEdge.value.set(1.4, 0.2, 0.1);
    for (let i = 0; i < 14; i++) {
      const a = (i / 14) * TAU,
        r = 14.2,
        p = [G.boss.x + Math.sin(a) * r, this.floor(), G.boss.z + Math.cos(a) * r];
      G.haz.thorn(p, 1.5, 9999);
    }
    yield* this.wait(1.0);
    G.addFoe('wick', G.boss.x - 7, G.boss.z + 3);
    G.addFoe('wick', G.boss.x + 7, G.boss.z + 3);
    this.immune = false;
    this.act = '';
  }
  say(l, p) {
    if (p || rnd() < 0.5) this.G.ui.say(this.name, pick(l));
  }
  floor() {
    return this.G.boss.y;
  }
  heart() {
    return this.at_('chest', this.m.heart);
  }
  pose(dt) {
    const s = this.a.sk,
      G = this.G,
      A = this.act,
      u = this.at,
      R = this.REST,
      sp = Math.hypot(this.vel[0], this.vel[2]);
    this.ph += dt;
    this.wk += sp * dt * 0.42;
    const b = Math.sin(this.ph * 1.3);
    let w = { ...R, rh: R.rh, rd: R.rd },
      k = 5;
    const W = o => {
      w = { ...w, ...o };
    };
    if (A === 'snipW') {
      k = 6;
      W({
        hy: -0.45,
        sp: -0.05,
        ch: -0.1,
        cw: -0.55,
        hw: -0.25,
        hd: 0.1,
        rh: [-1.25, 3.75, -0.1],
        rd: [0.15, 0.25, 0.95],
        lh: [0.7, 3.1, 1.2],
        op: 0.62,
      });
    } else if (A === 'snip') {
      k = 26;
      W({
        hy: -0.75,
        hz: 0.3,
        sp: 0.42,
        ch: 0.28,
        cw: 0.25,
        hw: 0.1,
        hd: -0.35,
        rh: [-0.25, 2.35, 1.75],
        rd: [0.08, -0.42, 0.9],
        lh: [0.9, 2.4, 0.1],
        op: u < 0.06 ? 0.62 : -0.02,
      });
    } else if (A === 'charge') {
      k = 14;
      W({ hy: -0.65, hz: 0.3, sp: 0.5, ch: 0.3, cw: 0.15, hd: -0.4, rh: [-0.35, 2.4, 1.7], rd: [0.05, -0.38, 0.92], lh: [1.0, 2.6, -0.6], op: 0.7 });
    } else if (A === 'hold') {
      k = 7;
      W({ hy: -0.7, hz: 0.3, sp: 0.46, ch: 0.3, cw: 0.2, hd: -0.2, rh: [-0.3, 2.25, 1.7], rd: [0.08, -0.5, 0.86], lh: [0.95, 2.2, 0.3], op: 0.02 });
    } else if (A === 'sweepW') {
      k = 6;
      W({
        hy: -0.55,
        sp: 0.15,
        ch: 0.05,
        cw: -0.95,
        hw: -0.45,
        hd: 0.1,
        rh: [-1.9, 2.7, -0.35],
        rd: [-0.85, -0.12, -0.5],
        lh: [0.3, 2.6, 1.3],
        op: 0.06,
      });
    } else if (A === 'sweep') {
      k = 17;
      W({
        hy: -0.65,
        sp: 0.3,
        ch: 0.15,
        cw: 0.85,
        hw: 0.5,
        hd: -0.1,
        rh: [0.75, 2.15, 1.55],
        rd: [0.88, -0.34, 0.3],
        re: [-1, 0.3, 0.2],
        lh: [1.5, 2.5, -0.6],
        op: 0.05,
      });
    } else if (A === 'hold2') {
      k = 6;
      W({ hy: -0.6, sp: 0.3, cw: 0.75, hw: 0.4, rh: [0.7, 2.0, 1.4], rd: [0.85, -0.45, 0.25], re: [-1, 0.3, 0.2], lh: [1.4, 2.3, -0.4], op: 0.06 });
    } else if (A === 'slamW') {
      k = 6;
      W({ hy: 0.1, sp: -0.32, ch: -0.25, hd: 0.25, rh: [-0.35, 5.7, -0.1], rd: [0.05, 0.75, -0.65], lh: [0.55, 5.2, 0.1], op: 0.05 });
    } else if (A === 'slam') {
      k = 24;
      W({ hy: -0.95, hz: 0.35, sp: 0.75, ch: 0.42, hd: -0.5, rh: [-0.15, 1.75, 1.75], rd: [0.03, -0.62, 0.78], lh: [0.4, 1.9, 1.5], op: 0.0 });
    } else if (A === 'plunge') {
      k = 9;
      const i = u > 0.35 ? 1 : 0;
      W({
        hy: -1.15,
        sp: 0.55,
        ch: 0.38,
        cw: -0.35,
        hd: -0.55,
        lh: i ? [0.75, 0.55, 1.25] : [0.9, 3.6, 0.9],
        rh: [-1.5, 2.3, -0.4],
        rd: [-0.4, -0.5, -0.77],
        op: 0.15,
      });
    } else if (A === 'kneel') {
      k = 7;
      W({ hy: -1.25, sp: -0.3, ch: -0.32, hd: -0.35, rh: [-2.0, 2.6, 0.1], rd: [-0.5, -0.75, 0.4], lh: [2.0, 2.7, 0.1], op: 0.3 });
    } else if (A === 'broken') {
      k = 7;
      W({ hy: -1.45, hz: 0.2, sp: 0.62, ch: 0.4, hd: 0.55, hr: 0.2, rh: [-1.1, 0.75, 1.1], rd: [0.2, -0.35, 0.9], lh: [1.0, 0.65, 1.1], op: 0.5 });
    } else if (A === 'rage' || A === 'rise') {
      k = 5;
      W({ hy: 0, sp: -0.45, ch: -0.35, hd: -0.45, rh: [-2.1, 4.6, -0.2], rd: [-0.5, 0.8, 0.2], lh: [2.1, 4.6, -0.2], op: 0.75 });
    }
    const c = ease(
      this.cur,
      {
        hy: w.hy,
        hz: w.hz,
        hp: w.hp,
        hw: w.hw,
        sp: w.sp,
        ch: w.ch,
        cw: w.cw,
        hd: w.hd,
        hr: w.hr,
        rh: w.rh,
        rd: w.rd,
        re: w.re,
        lh: w.lh,
        le: w.le,
        op: w.op,
      },
      dt ? k : 60,
      dt || 1,
    );
    const wa = clamp(sp / 2.4),
      ph = this.wk * TAU,
      sn = Math.sin(ph),
      cs = Math.cos(ph * 2);
    s.reset();
    s.root = [0.1 * sn * wa, c.hy + 0.03 * b + 0.1 * cs * wa, c.hz];
    const shk = A === 'rage' ? 0.02 * Math.sin(u * 70) : 0;
    E(s, 'hips', c.hp, c.hw + 0.1 * sn * wa, 0.05 * sn * wa);
    E(s, 'spine', c.sp + 0.02 * b, c.cw * 0.4 - 0.08 * sn * wa, 0);
    E(s, 'chest', c.ch + shk, c.cw * 0.6, -0.04 * sn * wa);
    E(s, 'neck', c.hd * 0.4, -c.cw * 0.5, 0);
    E(s, 'head', c.hd * 0.6, -c.cw * 0.4, c.hr + 0.07 * Math.sin(this.ph * 0.9));
    s.fk();
    const ft = (o, x) => {
      const f = (((this.wk + o) % 1) + 1) % 1,
        sw = f > 0.55 ? (f - 0.55) / 0.45 : 0,
        z = f < 0.55 ? lerp(0.75, -0.75, f / 0.55) : lerp(-0.75, 0.75, sw * sw * (3 - 2 * sw));
      return [x, 0.16 + Math.sin(Math.PI * sw) * 0.55 * wa, z * wa * 0.9 + (x > 0 ? 0.1 : -0.12) - 0.02];
    };
    const kn = c.hy < -1 ? smooth(-1, -1.4, c.hy) : 0;
    const L = ft(0, 0.46),
      Rr = ft(0.5, -0.46);
    Rr[2] -= kn * 0.9;
    L[2] += kn * 0.35;
    s.ik('thighL', 'shinL', 'footL', L, [0.35, 0, 1]);
    s.ik('thighR', 'shinR', 'footR', Rr, [-0.35, 0, 1]);
    s.setWorld(s.ix.footL, q.euler(0, 0.2, 0));
    s.setWorld(s.ix.footR, q.euler(kn * 0.9, -0.2, 0));
    s.ik('armL', 'foreL', 'handL', c.lh, c.le);
    s.ik('armR', 'foreR', 'handR', c.rh, c.re);
    const D = v.norm(c.rd);
    s.setWorld(s.ix.handR, q.mul(q.frame(D, v.norm(v.add([0, 1, 0], v.mul(D, 0.2)))), invShears));
    s.loc[s.ix.shA] = q.axis(upR, c.op);
    s.loc[s.ix.shB] = q.axis(upR, -c.op);
    s.fk(s.ix.shA, s.ix.shB + 1);
    this.a.u.uGlowK.value = 1 + (A === 'kneel' ? 1.3 + 0.5 * Math.sin(u * 14) : 0) + (this.phase > 1 ? 0.5 : 0);
  }
  after() {
    const h = this.heart();
    this.lt.p = h;
    this.lt.i = (3.2 + 0.5 * Math.sin(this.ph * 9)) * (this.gone ? 1 - this.t / this.dieT : 1) * this.a.u.uGlowK.value * 0.8;
  }
}
// ================================================================== II. The Governess
export class Governess extends Boss {
  setup() {
    this.hp = this.max = 2450;
    this.r = 1.25;
    this.cy = 1.3;
    this.hh = 1.8;
    this.mat = 'porcelain';
    this.a.scale = 0.92;
    this.lt = this.G.fx.light(this.p, [1, 0.6, 0.3], 2.6, 10);
    this.fa = 0;
    this.fw = 0;
    this.lift = -0.35;
    const s = this.a.sk;
    this.tool = [0, 1, 2, 3].map(i => {
      const d = v.norm(v.sub(s.rest[s.ix['h' + i]], s.rest[s.ix['b' + i]]));
      return q.inv(q.frame(d, [0, 1, 0]));
    });
    s.poleHint = {};
    this.fly = true;
  }
  move(dt) {
    const y = this.G.boss.y;
    this.p[1] = y;
    const o = this.fly;
    this.fly = false;
    this.vel[1] = 0;
    super.move(dt);
    this.p[1] = y;
    this.fly = o;
  }
  say(l, p) {
    if (p || rnd() < 0.55) this.G.ui.say(this.name, pick(l));
  }
  *brain() {
    const G = this.G;
    this.fw = this.phase - 1;
    while (true) {
      this.act = '';
      const P = this.phase,
        t0 = [0.9, 0.65, 0.45][P - 1];
      let t = 0;
      while (t < t0 || this.dh() > 8) {
        const dt = yield;
        t += dt;
        this.face(dt, 3);
        this.step(dt, this.dh() > 3.4 ? 2.6 + P * 0.5 : 0, this.yaw);
        if (t > 2.6) break;
      }
      const d = this.dh(),
        k = this.choose(d < 4.6 ? ['ruler', 'shears', 'ruler', 'bell'] : ['needle', 'shears', 'bell', 'needle']);
      yield* this[k]();
      this.n = (this.n || 0) + 1;
      if (this.n % 4 === 0) yield* P > 1 && this.n % 8 === 4 ? this.pins() : this.clock();
    }
  }
  *ruler() {
    const G = this.G,
      P = this.phase;
    this.say(['Posture.', 'Shoulders back.', 'We do not slouch.']);
    this.act = 'rulW';
    this.at = 0;
    yield* this.wait(0.38, dt => {
      this.face(dt, 7);
      this.brake(dt);
    });
    for (let k = 0; k < (P > 1 ? 2 : 1); k++) {
      const y = this.yaw;
      G.haz.cone(this.p, y, 1.35, 5.1, k ? 0.5 : 0.5, 1.5, {
        fx: () => {
          this.snd('cut4', { vol: 0.8, rate: 0.85 });
          Topiarist.prototype.arc.call(this, y, 4.6);
        },
      });
      yield* this.wait(k ? 0.42 : 0.44);
      this.act = k ? 'rul2' : 'rul';
      this.at = 0;
      yield* this.wait(0.34);
      this.yaw += clamp(angd(this.yaw, this.ah()), -0.7, 0.7);
    }
    yield* this.do('rest', 0.7);
    this.act = '';
  }
  *needle() {
    const G = this.G,
      n = 2 + this.phase;
    this.say(['Pay attention.', 'Eyes forward.', 'Again.']);
    for (let i = 0; i < n; i++) {
      this.act = 'neeW';
      this.at = 0;
      yield* this.wait(i ? 0.16 : 0.35, dt => {
        this.face(dt, 12);
        this.brake(dt);
      });
      const y = this.yaw;
      G.haz.line(this.p, y, 0.55, 11, 0.42, 1.5, {
        hi: 2.6,
        fx: () => {
          this.snd('claw', { vol: 0.55, rate: 1.3 });
          const f = this.fwd();
          for (let j = 0; j < 22; j++)
            G.fx.add({
              ty: T.SPARK,
              p: [this.p[0] + f[0] * j * 0.5, this.p[1] + 1.1, this.p[2] + f[2] * j * 0.5],
              v: v.mul(f, 16),
              l: 0.16,
              s: 0.12,
              c: [2.4, 2.4, 3],
              st: 2,
            });
        },
      });
      yield* this.wait(0.38);
      yield* this.do('nee', 0.2);
    }
    yield* this.do('rest', 0.65);
    this.act = '';
  }
  *shears() {
    const G = this.G;
    this.say(['That will have to come off.', 'Such untidy hair.']);
    this.act = 'sheW';
    this.at = 0;
    this.snd('shears', { vol: 0.8 });
    yield* this.wait(0.35, dt => {
      this.face(dt, 8);
      this.step(dt, 7, this.ah());
    });
    const h = G.hero.p,
      d = Math.min(4.2, this.dh()),
      f = this.fwd(d);
    G.haz.circle([this.p[0] + f[0], this.p[1], this.p[2] + f[2]], 2.0, 0.56, 2, {
      from: this.p,
      fx: e => {
        this.snd('snap', { vol: 0.95 });
        G.fx.shake = Math.max(0.6, G.fx.shake);
        G.fx.puff(e.p, 10, 1.2);
        if (this.phase > 1) G.haz.ring(e.p, 8, 1, 1, { h: 0.8 });
      },
    });
    yield* this.wait(0.5, dt => this.brake(dt));
    yield* this.do('she', 0.26);
    yield* this.do('rest', 0.8);
    this.act = '';
  }
  *bell() {
    const G = this.G;
    this.say(['Lights out.', 'Time.']);
    this.act = 'belW';
    this.at = 0;
    yield* this.wait(0.6, dt => {
      this.face(dt, 3);
      this.brake(dt);
    });
    const n = 2 + this.phase,
      bt = (60 / 164) * 2;
    for (let i = 0; i < n; i++) {
      this.act = 'bel';
      this.at = 0;
      G.au.play(['bellD4', 'bellF4', 'bellA4', 'bellBb4'][i % 4], { vol: 0.8 });
      G.haz.ring(this.p, 13, 1.55, 1, { c: [2.0, 1.5, 0.5], h: 0.9 });
      G.fx.shake = Math.max(0.25, G.fx.shake);
      yield* this.wait(bt, dt => this.face(dt, 2));
    }
    yield* this.do('rest', 0.7);
    this.act = '';
  }
  *clock() {
    const G = this.G,
      P = this.phase,
      c = [G.boss.x, G.boss.z];
    this.say(['Your time is up.', 'Tick. Tock.'], 1);
    this.act = 'clkW';
    this.at = 0;
    this.pass = true;
    let t = 0;
    while (Math.hypot(this.p[0] - c[0], this.p[2] - c[1]) > 0.3 && t < 1.6) {
      const dt = yield;
      t += dt;
      this.p[0] = damp(this.p[0], c[0], 5, dt);
      this.p[2] = damp(this.p[2], c[1], 5, dt);
      this.vel = [0, 0, 0];
    }
    this.pass = false;
    this.weak = 1.3;
    this.act = 'clk';
    this.at = 0;
    this.snd('gate', { vol: 0.7 });
    const hd = (this.hand = G.haz.hand(
      [c[0], this.p[1], c[1]],
      G.boss.r + 0.6,
      this.ah() + 1.6,
      (rnd() < 0.5 ? 1 : -1) * [0.85, 1.0, 1.15][P - 1],
      P > 2 ? 9 : 7.5,
      1,
      { n: P > 1 ? 2 : 1, c: [2.1, 1.5, 0.5] },
    ));
    let k = 0,
      o = 0;
    yield* this.wait(P > 2 ? 9 : 7.5, dt => {
      k += dt;
      this.yaw += hd.w * dt * 0.5;
      if (P > 2 && k > 4.4 && !hd.rev) {
        hd.rev = 1;
        hd.w *= -1;
        this.snd('gateok', { vol: 0.5 });
      }
      if (k > o) {
        o = k + (60 / 164) * (P > 1 ? 2 : 4);
        const a = this.ah();
        this.snd('ui_tick', { vol: 0.9 });
        if (P > 1)
          for (const s of [-0.35, 0.35])
            G.haz.orb([this.p[0], this.p[1] + 1.5, this.p[2]], [Math.sin(a + s) * 5, -0.12, Math.cos(a + s) * 5], {
              l: 3,
              c: [2.4, 1.8, 0.8],
              s: 0.26,
            });
      }
    });
    this.weak = 1;
    this.act = '';
  }
  *pins() {
    const G = this.G;
    this.say(['Every pin in its place.'], 1);
    this.act = 'belW';
    this.at = 0;
    yield* this.wait(0.7, dt => this.brake(dt));
    const rows = 3 + this.phase,
      bt = (60 / 164) * 4,
      B = G.boss;
    for (let i = 0; i < rows; i++) {
      this.act = 'bel';
      this.at = 0;
      this.snd('porc', { vol: 0.5 });
      const a = i % 2 ? (Math.PI / 2) * (rnd() < 0.5 ? 1 : -1) : rnd() < 0.5 ? 0 : Math.PI,
        gap = rnd(-0.55, 0.55) * B.r,
        f = [Math.sin(a), Math.cos(a)],
        s = [f[1], -f[0]];
      for (let x = -B.r; x <= B.r; x += 1.15) {
        if (Math.abs(x - gap) < 1.75) continue;
        const w = Math.sqrt(Math.max(0, B.r * B.r - x * x)) + 0.5;
        const p = [B.x + s[0] * x - f[0] * w, this.p[1] + 1.0, B.z + s[1] * x - f[1] * w];
        G.haz.orb(p, [f[0] * 5.4, 0, f[1] * 5.4], { l: (2 * w) / 5.4, hard: true, c: [2.3, 1.7, 0.7], s: 0.26, ty: T.STAR, r: 0.3 });
      }
      yield* this.wait(bt, dt => this.face(dt, 2));
    }
    yield* this.wait(0.8);
    this.act = '';
  }
  *turnPhase() {
    const G = this.G;
    this.immune = true;
    G.haz.clear();
    this.act = 'rage';
    this.at = 0;
    this.snd('snap', { vol: 0.9 });
    this.snd('scold', { vol: 1 });
    G.slowmo(0.35, 0.8);
    this.fw = this.phase - 1;
    this.say([this.phase === 2 ? 'I am very disappointed.' : '. . .'], 1);
    yield* this.wait(1.2, dt => this.brake(dt));
    G.fx.shake = 1;
    G.haz.ring(this.p, 14, 1.3, 1, { h: 1.4, c: [2, 1.5, 0.6] });
    yield* this.wait(0.6);
    if (this.phase === 2) {
      G.addFoe('dancer', G.boss.x - 6, G.boss.z + 2, { hp: 0.6 });
    } else {
      G.addFoe('raven', G.boss.x - 6, G.boss.z);
      G.addFoe('raven', G.boss.x + 6, G.boss.z);
    }
    this.immune = false;
    this.act = '';
  }
  pose(dt) {
    const s = this.a.sk,
      A = this.act,
      u = this.at,
      R = this.R0;
    this.ph += dt;
    const b = Math.sin(this.ph * 1.5);
    let w = { ...R },
      k = 6;
    const W = o => Object.assign(w, o);
    if (A === 'rulW') {
      k = 8;
      W({ cw: 0.75, cp: -0.05, h0: [2.0, 3.6, -0.5], d0: [0.85, 0.1, -0.5] });
    } else if (A === 'rul') {
      k = 18;
      W({ y: -0.95, cw: -0.75, cp: 0.42, h0: [-0.7, 2.3, 1.5], d0: [-0.9, -0.3, 0.3] });
    } else if (A === 'rul2') {
      k = 18;
      W({ y: -0.95, cw: 0.75, cp: 0.42, h0: [1.5, 2.3, 1.2], d0: [0.9, -0.3, 0.3] });
    } else if (A === 'neeW') {
      k = 13;
      W({ cw: 0.45, cp: -0.02, y: -0.6, h2: [1.0, 2.9, -0.55], d2: [-0.1, -0.08, 1] });
    } else if (A === 'nee') {
      k = 34;
      W({ cw: -0.45, cp: 0.4, y: -0.95, h2: [0.25, 2.1, 1.9], d2: [0, -0.16, 1] });
    } else if (A === 'sheW') {
      k = 8;
      W({ cp: -0.28, y: 0, cw: -0.2, h1: [-0.9, 5.2, 0.3], d1: [0.1, 0.8, 0.4], h0: [1.6, 4.4, 0.2] });
    } else if (A === 'she') {
      k = 26;
      W({ cp: 0.62, y: -1.05, cw: 0.1, h1: [-0.2, 2.2, 1.65], d1: [0.05, -0.68, 0.72] });
    } else if (A === 'belW') {
      k = 8;
      W({ cp: -0.1, h3: [-1.0, 5.0, 0.5], d3: [-0.1, -1, 0.1], h1: [-1.7, 3.4, 0.3] });
    } else if (A === 'bel') {
      k = 16;
      const x = Math.sin(u * 16) * Math.exp(-u * 3);
      W({ cp: -0.05, h3: [-1.0 + x * 0.5, 4.7, 0.6], d3: [x * 0.9, -1, 0.1] });
    } else if (A === 'clkW' || A === 'clk') {
      k = 6;
      const t = this.ph * 1.0;
      W({
        y: 0.25,
        cp: 0,
        cw: 0,
        h0: [1.75, 4.3, 0.1],
        d0: [1, 0.15, 0],
        h1: [-1.75, 4.3, 0.1],
        d1: [-1, 0.15, 0],
        h2: [1.6, 2.6, 0.2],
        d2: [1, -0.35, 0],
        h3: [-1.6, 2.7, 0.2],
      });
    } else if (A === 'broken') {
      k = 8;
      W({
        y: -1.15,
        cp: 0.72,
        cw: 0.2,
        h0: [1.1, 1.9, 1.3],
        d0: [0.3, -0.9, 0.3],
        h1: [-1.1, 1.9, 1.3],
        d1: [-0.3, -0.9, 0.3],
        h2: [1.3, 1.6, 0.6],
        d2: [0.4, -0.9, 0.2],
        h3: [-1.3, 1.7, 0.6],
      });
    } else if (A === 'rage' || A === 'rise') {
      k = 6;
      W({
        y: 0.1,
        cp: -0.35,
        h0: [1.9, 5.0, 0],
        d0: [0.4, 0.9, 0],
        h1: [-1.9, 5.0, 0],
        d1: [-0.4, 0.9, 0],
        h2: [2.0, 3.6, 0],
        d2: [0.9, 0.3, 0.1],
        h3: [-2.0, 3.9, 0],
      });
    } else if (A === 'rest') {
      k = 5;
      W({ y: -0.75, cp: 0.34 });
    }
    const c = ease(this.cur, w, dt ? k : 60, dt || 1);
    s.reset();
    s.root = [0, c.y + 0.07 * b, 0];
    const v0 = clamp(this.vel[0] * Math.cos(this.yaw) - this.vel[2] * Math.sin(this.yaw), -4, 4),
      vz = this.vel[0] * Math.sin(this.yaw) + this.vel[2] * Math.cos(this.yaw);
    this.sx = damp(this.sx || 0, v0, 4, dt);
    this.sz = damp(this.sz || 0, vz, 4, dt);
    E(s, 'cage', -this.sz * 0.025 + 0.03 * Math.sin(this.ph * 1.1) + (A === 'broken' ? 0.12 : 0), 0, this.sx * 0.03 + 0.03 * Math.cos(this.ph * 0.9));
    E(s, 'chest', c.cp + this.sz * 0.02, c.cw, 0);
    this.fa = damp(this.fa, (this.fw * TAU) / 3, 9, dt);
    E(
      s,
      'head',
      -c.cp * 0.5 + (A === 'rage' ? 0.05 * Math.sin(u * 60) : 0),
      -this.fa - c.cw * 0.6,
      0.06 * Math.sin(this.ph * 0.7) + (A === 'broken' ? 0.35 : 0),
    );
    E(s, 'pend', this.sz * 0.03, 0, Math.sin(this.ph * 2.86) * 0.34);
    s.fk();
    for (let i = 0; i < 4; i++) {
      const h = c['h' + i].slice(),
        sd = i % 2 ? -1 : 1;
      h[1] += c.y * 0.9 + 0.05 * Math.sin(this.ph * 1.5 + i);
      s.ik('a' + i, 'b' + i, 'h' + i, h, [sd * 0.9, i < 2 ? 0.35 : -0.5, -0.7]);
      s.setWorld(s.ix['h' + i], q.mul(q.frame(v.norm(c['d' + i]), Math.abs(c['d' + i][1]) > 0.95 ? [0, 0, 1] : [0, 1, 0]), this.tool[i]));
    }
    this.a.u.uGlowK.value = 1 + (A === 'clk' ? 0.8 + 0.4 * Math.sin(this.ph * 8) : 0);
  }
  after() {
    this.lt.p = [this.p[0], this.p[1] + 1.7, this.p[2]];
    this.lt.i = 2.6 * (this.gone ? 1 - this.t / this.dieT : 1);
  }
}
// ================================================================== III. Mother Hush
export class Hush extends Boss {
  setup() {
    this.hp = this.max = 2900;
    this.r = 1.15;
    this.cy = 1.4;
    this.hh = 2.0;
    this.mat = 'paper';
    this.a.scale = 0.92;
    const n = 10;
    this.C = new Chains(
      this.a,
      [...Array(n).keys()].map(i => ({ b: [`r${i}_0`, `r${i}_1`], k: 0.045, kf: 0.55, w: 1.2, g: 5, drag: 0.962 })),
    );
    this.C.ring(
      [...Array(n).keys()].map(i => `r${i}_0`),
      0.3,
    );
    this.lt = this.G.fx.light(this.p, [1, 0.56, 0.24], 3, 13);
    this.fl_ = 0;
    this.fs = 2.4;
    this.fly = true;
    this.wo = 0;
    this.dy2 = 0;
  }
  move(dt) {
    const y = this.G.boss.y;
    this.p[1] = y;
    const o = this.fly;
    this.fly = false;
    super.move(dt);
    this.p[1] = y;
    this.fly = o;
  }
  say(l, p) {
    if (p || rnd() < 0.5) this.G.ui.say(this.name, pick(l));
  }
  *brain() {
    const G = this.G;
    while (true) {
      this.act = '';
      const P = this.phase,
        t0 = [1.0, 0.7, 0.5][P - 1];
      let t = 0;
      while (t < t0 || this.dh() > 10) {
        const dt = yield;
        t += dt;
        this.face(dt, 2.8);
        this.step(dt, this.dh() > 4 ? 2.8 + P * 0.5 : 0, this.yaw, 2);
        if (t > 2.6) break;
      }
      const d = this.dh(),
        k = this.choose(d < 4.8 ? ['claws', 'gust', 'claws', 'swarm'] : ['swarm', 'dive', 'gust', 'lull']);
      yield* this[k]();
      this.n = (this.n || 0) + 1;
      if (this.n % (P > 2 ? 4 : 5) === 0) yield* this.hush();
    }
  }
  *claws() {
    const G = this.G,
      n = this.phase > 1 ? 3 : 2;
    for (let i = 0; i < n; i++) {
      this.act = i % 2 ? 'clRW' : 'clLW';
      this.at = 0;
      yield* this.wait(i ? 0.12 : 0.34, dt => {
        this.face(dt, 8);
        this.brake(dt);
      });
      const y = this.yaw;
      G.haz.cone(this.p, y, 1.1, 4.9, 0.44, 1.5, {
        fx: () => {
          this.snd('claw', { vol: 0.85, rate: 0.8 });
          Topiarist.prototype.arc.call(this, y, 4.3);
        },
      });
      yield* this.wait(0.38);
      this.act = i % 2 ? 'clR' : 'clL';
      this.at = 0;
      const f = this.fwd(6);
      this.vel[0] += f[0];
      this.vel[2] += f[2];
      yield* this.wait(0.3);
    }
    yield* this.do('rest', 0.8);
    this.act = '';
  }
  *swarm() {
    const G = this.G;
    this.say(['They only want to be near you.', 'Sleep, sleep.']);
    this.act = 'open';
    this.at = 0;
    this.fs = 7;
    yield* this.wait(0.7, dt => {
      this.face(dt, 3);
      this.brake(dt);
    });
    const n = 8 + this.phase * 3;
    this.snd('moth', { vol: 1 });
    for (let i = 0; i < n; i++) {
      const s = i % 2 ? 1 : -1,
        a = this.yaw + s * (1.2 + rnd(0.8)),
        o = [this.p[0] + Math.cos(this.yaw) * s * rnd(1, 3.4), this.p[1] + rnd(2.4, 5.4), this.p[2] - Math.sin(this.yaw) * s * rnd(1, 3.4)];
      G.haz.orb(o, [Math.sin(a) * 3.4, rnd(1, 2.6), Math.cos(a) * 3.4], {
        home: 2.6,
        hd: 0.55 + i * 0.03,
        he: 2.9,
        acc: 2.2,
        max: 7.4,
        l: 5,
        ty: T.MOTH,
        s: 0.24,
        c: [2.2, 1.0, 0.7],
        wob: 1.6,
      });
      yield* this.wait(0.085);
    }
    this.fs = 2.4;
    yield* this.do('rest', 0.7);
    this.act = '';
  }
  *gust() {
    const G = this.G;
    this.act = 'gustW';
    this.at = 0;
    this.say(['Be blown out.', 'Little candle.']);
    yield* this.wait(0.55, dt => {
      this.face(dt, 4);
      this.brake(dt);
    });
    const n = 3 + this.phase * 2,
      y = this.yaw;
    for (let i = 0; i < n; i++) {
      const a = y + (i - (n - 1) / 2) * 0.42;
      G.haz.line(this.p, a, 0.62, 15, 0.62, 1.5, {
        c: [1.6, 0.8, 0.5],
        hi: 3,
        fx: e => {
          const f = [Math.sin(a), 0, Math.cos(a)];
          for (let j = 0; j < 14; j++)
            G.fx.add({
              ty: T.SPARK,
              p: v.add(this.p, [f[0] * j, 0.9 + rnd(-0.4, 0.6), f[2] * j]),
              v: v.mul(f, 20),
              l: 0.25,
              s: 0.12,
              c: [2, 1.2, 0.8],
              st: 2,
            });
        },
      });
    }
    yield* this.wait(0.6);
    this.snd('gust', { vol: 1 });
    this.act = 'gust';
    this.at = 0;
    G.fx.shake = 0.5;
    yield* this.wait(0.7, dt => {
      const h = G.hero;
      if (h.st !== 'dodge') {
        const f = this.fwd(9 * dt);
        h.p[0] += f[0];
        h.p[2] += f[2];
      }
      G.wind = v.mul(this.fwd(), 26);
    });
    G.wind = [1, 0, -1];
    yield* this.do('rest', 0.7);
    this.act = '';
  }
  *dive() {
    const G = this.G,
      B = G.boss,
      n = this.phase > 1 ? 3 : 2;
    this.immune = true;
    this.pass = true;
    this.fs = 9;
    yield* this.do('up', 0.8, (dt, k) => {
      this.dy2 = 9 * k * k;
      this.brake(dt);
      this.a.u.uDis.value = smooth(0.5, 1, k);
    });
    for (let i = 0; i < n; i++) {
      const a = rnd(TAU),
        h = G.hero.p,
        R = B.r + 7;
      let o = [B.x - Math.sin(a) * R, B.y, B.z - Math.cos(a) * R];
      const y = Math.atan2(h[0] - o[0], h[2] - o[2]);
      this.p = o.slice();
      this.C.first = true;
      this.yaw = y;
      G.haz.line([o[0], B.y, o[2]], y, 1.75, R * 2, 0.85, 0, { c: [1.8, 0.3, 0.3] });
      this.snd('wail', { vol: 0.6, rate: 0.8 });
      yield* this.wait(0.72);
      this.a.u.uDis.value = 0;
      this.dy2 = -0.3;
      this.act = 'dive';
      this.at = 0;
      this.snd('gust', { vol: 0.8, rate: 1.2 });
      let hit = false;
      const f = this.fwd();
      this.nob = true;
      yield* this.wait(0.75, (dt, k) => {
        this.p[0] = o[0] + f[0] * R * 2 * k;
        this.p[2] = o[2] + f[2] * R * 2 * k;
        this.vel = v.mul(f, 12);
        if (!hit && this.dh() < 2.0 && h[1] - B.y < 3.2) hit = G.hero.struck(2, this.p, { kb: 1.3 });
        if (Math.random() < 0.8)
          G.fx.add({
            ty: T.MOTH,
            p: v.add(this.p, [rnd(-3, 3), rnd(0.4, 4), rnd(-3, 3)]),
            v: [rnd(-2, 2), rnd(0, 2), rnd(-2, 2)],
            l: 1.2,
            s: 0.14,
            c: [0.3, 0.2, 0.22],
            sw: 10,
          });
      });
      this.a.u.uDis.value = 1;
    }
    this.nob = false;
    this.p = [B.x, B.y, B.z];
    this.vel = [0, 0, 0];
    this.C.first = true;
    this.immune = false;
    this.yaw = this.ah();
    yield* this.do('land', 0.9, (dt, k) => {
      this.dy2 = 7 * (1 - k) * (1 - k);
      this.a.u.uDis.value = 1 - smooth(0, 0.5, k);
    });
    this.dy2 = 0;
    this.pass = false;
    this.fs = 2.4;
    yield* this.do('rest', 0.9);
    this.act = '';
  }
  *lull() {
    const G = this.G,
      w = 4 + this.phase,
      bt = (60 / 186) * 3;
    this.say(['I will sing it for you.', 'Close your eyes.']);
    this.act = 'sing';
    this.at = 0;
    yield* this.wait(0.6, dt => this.brake(dt));
    for (let k = 0; k < w; k++) {
      const n = 11 + this.phase * 2;
      this.at = 0;
      G.au.box(5 - (k % 5), 0.5, 62);
      for (let i = 0; i < n; i++) {
        const a = (i / n) * TAU + k * 0.29;
        G.haz.orb([this.p[0], this.p[1] + 1.15, this.p[2]], [Math.sin(a) * 4.9, 0, Math.cos(a) * 4.9], {
          l: 3.6,
          s: 0.3,
          c: k % 2 ? [2.4, 1.2, 0.5] : [1.7, 0.5, 1.5],
        });
      }
      if (this.phase > 1 && k % 2) G.haz.ring(this.p, 13, 1.7, 1, { h: 0.7, c: [1.6, 0.7, 0.5] });
      yield* this.wait(bt, dt => this.face(dt, 2));
    }
    yield* this.do('rest', 0.8);
    this.act = '';
  }
  /** she lifts a finger, and the music goes out */
  *hush() {
    const G = this.G,
      B = G.boss,
      n = 4 - Math.min(2, this.phase - 1);
    this.immune = false;
    this.act = 'hush';
    this.at = 0;
    G.ui.say(this.name, 'Hush.');
    this.snd('hiss', { vol: 0.9 });
    G.quiet(true);
    this.nobreak = true;
    const S = [];
    let g = 0;
    while (S.length < n && g++ < 60) {
      const a = rnd(TAU),
        r = rnd(3.5, B.r - 1.6),
        p = [B.x + Math.sin(a) * r, B.y, B.z + Math.cos(a) * r];
      if (S.every(o => v.dist(o, p) > 5.5) && Math.hypot(p[0] - G.hero.p[0], p[2] - G.hero.p[2]) > 2.6) S.push(p);
    }
    const T_ = this.phase > 2 ? 2.7 : 3.2,
      L = S.map(p => {
        G.fx.sigil(0, p, 1.7, 1.7, T_, { c: [2.4, 1.5, 0.5] });
        return G.fx.light([p[0], p[1] + 1, p[2]], [1, 0.62, 0.26], 3.6, 6.5);
      });
    yield* this.wait(T_, (dt, k) => {
      this.brake(dt);
      this.face(dt, 2);
      for (const p of S) {
        G.lights.put([p[0], p[1] + 0.5, p[2]], 0.22, [1, 0.6, 0.22]);
        if (Math.random() < dt * 6)
          G.fx.add({ ty: T.GLOW, p: [p[0] + rnd(-1, 1), p[1], p[2] + rnd(-1, 1)], v: [0, 1.2, 0], l: 1, s: 0.05, c: [2, 1.2, 0.5] });
      }
    });
    const h = G.hero,
      safe = S.some(p => Math.hypot(p[0] - h.p[0], p[2] - h.p[2]) < 1.85) || h.reqT > 0;
    L.forEach(l => G.fx.unlight(l));
    G.quiet(false);
    this.snd('blast', { vol: 1 });
    G.fx.shake = 1;
    G.fx.ring([this.p[0], this.p[1] + 0.5, this.p[2]], 1, 20, 3, 0.8, [1.4, 0.9, 1.4], 1.2, true);
    G.P.flash.value = 0.22;
    if (!safe) h.struck(3, this.p, { kb: 1.2 });
    else {
      G.au.box(6, 0.6);
      h.gain(10);
    }
    this.nobreak = false;
    this.weak = 1.35;
    yield* this.do('spent', 2.0);
    this.weak = 1;
    this.act = '';
  }
  *turnPhase() {
    const G = this.G;
    this.immune = true;
    G.quiet(false);
    this.dy2 = 0;
    this.a.u.uDis.value = 0;
    this.nob = false;
    this.pass = false;
    G.haz.clear();
    this.act = 'rage';
    this.at = 0;
    this.fs = 10;
    this.snd('wail', { vol: 1, rate: 0.7 });
    G.slowmo(0.3, 0.9);
    this.say([this.phase === 2 ? 'I kept her so quiet. So safe.' : 'Then neither of you will sleep.'], 1);
    yield* this.wait(1.4, dt => this.brake(dt));
    G.fx.shake = 1.2;
    G.haz.ring(this.p, 15, 1.4, 1, { h: 1.6, c: [1.8, 0.7, 0.5] });
    this.a.u.uGlowK.value = 2;
    yield* this.wait(0.7);
    if (this.phase === 2) {
      G.addFoe('chorister', G.boss.x - 7, G.boss.z + 4, { hp: 0.7 });
    } else {
      G.addFoe('wick', G.boss.x - 7, G.boss.z);
      G.addFoe('wick', G.boss.x + 7, G.boss.z);
      G.addFoe('wick', G.boss.x, G.boss.z + 7);
    }
    this.fs = 2.4;
    this.immune = false;
    this.act = '';
  }
  *recover() {
    this.fs = 7;
    yield* this.do('rise', 0.9);
    this.fs = 2.4;
  }
  pose(dt) {
    const s = this.a.sk,
      A = this.act,
      u = this.at;
    this.ph += dt;
    this.fl_ += dt * this.fs;
    const b = Math.sin(this.ph * 1.3);
    let w = { ...this.R0 },
      k = 6;
    const W = o => Object.assign(w, o);
    if (A === 'clLW') {
      k = 9;
      W({ cp: -0.12, cw: 0.6, aL: [-2.5, 0, 0.5], fL: -0.2, w: 0.15 });
    } else if (A === 'clL') {
      k = 20;
      W({ y: -0.25, cp: 0.55, cw: -0.55, hd: -0.2, aL: [-0.9, 0, -0.5], fL: -0.15, w: -0.25 });
    } else if (A === 'clRW') {
      k = 11;
      W({ cp: -0.12, cw: -0.6, aR: [-2.5, 0, -0.5], fR: -0.2, w: 0.15 });
    } else if (A === 'clR') {
      k = 20;
      W({ y: -0.25, cp: 0.55, cw: 0.55, hd: -0.2, aR: [-0.9, 0, 0.5], fR: -0.15, w: -0.25 });
    } else if (A === 'open' || A === 'rise') {
      k = 6;
      W({ y: 0.5, cp: -0.3, hd: -0.35, aL: [-0.6, 0, 1.4], aR: [-0.6, 0, -1.4], fL: -0.3, fR: -0.3, w: 0.25, fan: 0.25 });
    } else if (A === 'gustW') {
      k = 6;
      W({ y: 0.3, cp: -0.35, w: 0.85, fan: 0.2, aL: [-0.3, 0, 1.0], aR: [-0.3, 0, -1.0] });
    } else if (A === 'gust') {
      k = 16;
      W({ y: -0.1, cp: 0.5, hd: -0.3, w: -0.85, aL: [-1.4, 0, 0.3], aR: [-1.4, 0, -0.3], fL: -0.2, fR: -0.2 });
    } else if (A === 'up') {
      k = 6;
      W({ cp: -0.2, hd: -0.4, w: 0.1, aL: [-0.2, 0, 0.5], aR: [-0.2, 0, -0.5] });
    } else if (A === 'dive') {
      k = 14;
      W({ cp: 0.95, hd: -0.8, w: -0.05, fan: 0.1, aL: [-1.7, 0, 0.6], aR: [-1.7, 0, -0.6], fL: -0.1, fR: -0.1 });
    } else if (A === 'sing') {
      k = 6;
      const x = Math.exp(-u * 3) * 0.3;
      W({ y: 0.4, cp: -0.2 - x, hd: -0.4 - x, aL: [-1.0, 0, 0.9 + x], aR: [-1.0, 0, -0.9 - x], fL: -0.4, fR: -0.4, w: 0.15 });
    } else if (A === 'hush') {
      k = 6;
      W({ y: 0.1, cp: 0.22, hd: 0.12, aL: [-0.4, 0, 0.15], fL: -1.2, aR: [-1.15, 0, 0.28], fR: -1.75, w: 0.75, fan: -0.15 });
    } else if (A === 'spent') {
      k = 5;
      W({ y: -0.35, cp: 0.45, hd: 0.5, aL: [-0.4, 0, 0.1], aR: [-0.4, 0, -0.1], w: 0.5, fan: -0.3 });
    } else if (A === 'broken') {
      k = 7;
      W({ y: -0.85, cp: 0.75, hd: 0.55, aL: [-1.3, 0, 0.15], aR: [-1.3, 0, -0.15], fL: -0.3, fR: -0.3, w: 0.6, fan: -0.45 });
    } else if (A === 'rage') {
      k = 6;
      W({ y: 0.7, cp: -0.45, hd: -0.6, aL: [-0.5, 0, 1.6], aR: [-0.5, 0, -1.6], fL: -0.2, fR: -0.2, w: 0.1, fan: 0.35 });
    } else if (A === 'rest') {
      k = 4;
      W({ y: -0.1, cp: 0.3, hd: 0.3 });
    }
    const c = ease(this.cur, w, dt ? k : 60, dt || 1),
      sp = Math.hypot(this.vel[0], this.vel[2]);
    this.sl = damp(this.sl || 0, sp, 4, dt);
    s.reset();
    s.root = [0, c.y + 0.12 * b, 0];
    const sh = A === 'rage' ? 0.02 * Math.sin(u * 70) : 0;
    E(s, 'hips', c.cp * 0.3 + this.sl * 0.012, c.cw * 0.3, 0);
    E(s, 'chest', c.cp * 0.7 + sh, c.cw * 0.7, 0.02 * b);
    E(s, 'neck', c.hd * 0.4, -c.cw * 0.4, 0);
    E(s, 'head', c.hd * 0.6, -c.cw * 0.4 + 0.08 * Math.sin(this.ph * 0.6), 0.06 * Math.sin(this.ph * 0.8));
    E(s, 'armL', ...c.aL);
    E(s, 'armR', ...c.aR);
    E(s, 'foreL', c.fL, 0, 0);
    E(s, 'foreR', c.fR, 0, 0);
    E(s, 'handL', 0.12 * b, 0, 0);
    E(s, 'handR', -0.12 * b, 0, 0);
    const f = Math.sin(this.fl_) * (0.2 + (this.fs > 4 ? 0.16 : 0)),
      g = Math.sin(this.fl_ - 0.7) * 0.16;
    E(s, 'wfL', 0, c.w + f, c.fan + 0.06);
    E(s, 'wfR', 0, -c.w - f, -c.fan - 0.06);
    E(s, 'whL', 0, c.w * 0.8 + g, c.fan * 0.5 + 0.05);
    E(s, 'whR', 0, -c.w * 0.8 - g, -c.fan * 0.5 - 0.05);
    this.dy = this.dy2;
    this.a.u.uGlowK.value = damp(this.a.u.uGlowK.value, A === 'open' || A === 'sing' ? 2.4 : A === 'hush' ? 0.15 : this.phase > 2 ? 1.6 : 1, 5, dt);
  }
  after() {
    const k = this.a.u.uDis.value > 0.5 ? 0 : this.act === 'hush' ? 0.12 : 1;
    for (let i = 0; i < this.m.flames.length; i += 2) {
      const p = this.at_('head', this.m.flames[i]);
      this.G.lights.put(
        p,
        0.125 * (this.gone ? Math.max(0, 1 - this.t / this.dieT) : 1) * Math.max(0.05, k),
        this.phase > 2 ? [1, 0.3, 0.16] : [1, 0.55, 0.2],
      );
    }
    this.lt.p = this.at_('head', [0, 6.6, 0.3]);
    this.lt.i = 3.4 * k * (this.gone ? Math.max(0, 1 - this.t / this.dieT) : 1);
  }
}
// kept on the prototypes: the base constructor already poses the figure
Object.assign(Topiarist.prototype, {
  name: 'The Topiarist',
  sub: 'who prunes what grows too loudly',
  pmx: 150,
  phases: [1, 0.5],
  REST: {
    hy: -0.2,
    hz: 0,
    hp: 0.06,
    hw: 0,
    sp: 0.22,
    ch: 0.16,
    cw: 0,
    hd: -0.1,
    hr: 0,
    rh: [-1.15, 2.35, 0.75],
    rd: [0.35, -0.35, 0.87],
    re: [-1, 0.1, -0.5],
    lh: [1.05, 2.1, 0.7],
    le: [1, 0.1, -0.5],
    op: 0.1,
    st: 0,
  },
  n: 0,
});
Object.assign(Governess.prototype, {
  name: 'The Governess',
  sub: 'who keeps the hours, and keeps them quiet',
  pmx: 165,
  phases: [1, 0.66, 0.33],
  R0: {
    y: -0.35,
    cp: 0.04,
    cw: 0,
    h0: [1.55, 3.7, 0.9],
    d0: [0.25, 0.7, 0.65],
    h1: [-1.55, 3.7, 0.9],
    d1: [-0.25, 0.7, 0.65],
    h2: [1.35, 2.75, 0.8],
    d2: [0.5, -0.3, 0.8],
    h3: [-1.35, 2.75, 0.8],
    d3: [-0.1, -1, 0.1],
    sh: 0,
  },
});
Object.assign(Hush.prototype, {
  name: 'Mother Hush',
  sub: 'the quiet that came after',
  pmx: 190,
  phases: [1, 0.68, 0.34],
  R0: { y: 0.15, cp: 0.08, cw: 0, hd: 0.1, aL: [-0.5, 0, 0.25], aR: [-0.5, 0, -0.25], fL: -0.7, fR: -0.7, w: 0, fan: 0, rh: 0 },
});
export const BOSS = { topiarist: Topiarist, governess: Governess, hush: Hush };
