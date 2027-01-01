// Ottilie: running, jumping, gliding, cutting, scattering into pages.
import { U } from './gfx.js';
import { Actor, Chains } from './actor.js';
import * as A from './heroanim.js';
import { T, Trail } from './fx.js';
import { v, q, clamp, lerp, smooth, damp, rnd, TAU, angd, pick } from './mathx.js';
export class Hero {
  constructor(G, kit) {
    this.G = G;
    const a = (this.a = new Actor(kit, { rim: 0.8 }));
    G.gfx.scene.add(a.mesh);
    this.rig = new A.Rig(a, kit.m);
    const s = a.sk,
      ix = s.ix;
    const ch = [];
    for (let i = 0; i < 10; i++)
      ch.push({ b: [0, 1, 2].map(k => `sk${i}_${k}`), k: 0.1, kf: 0.5, w: 1, g: 8, pad: 0.03, ext: 1, drag: 0.95, lim: [0, 0.2, 0.36, 0.52] });
    ch.push({
      b: [0, 1, 2, 3].map(k => 'hc' + k),
      k: 0.06,
      kf: 0.7,
      w: 1.5,
      g: 4,
      col: 2,
      pad: 0.015,
      drag: 0.95,
      lim: [0, 0.015, 0.035, 0.065, 0.095],
    });
    for (const n of ['hl', 'hr'])
      ch.push({ b: [0, 1, 2, 3].map(k => n + k), k: 0.1, kf: 0.75, w: 1.3, g: 0, col: false, drag: 0.94, lim: [0, 0.007, 0.016, 0.028, 0.042] });
    for (const n of ['fl', 'fr'])
      ch.push({ b: [0, 1, 2].map(k => n + k), k: 0.11, kf: 0.6, w: 1.1, g: 8, col: false, drag: 0.94, lim: [0, 0.01, 0.022, 0.036] });
    for (const n of ['tailL', 'tailR']) ch.push({ b: [0, 1, 2].map(k => n + k), k: 0.035, kf: 0.6, w: 1.6, g: 6, drag: 0.96 });
    const C = (this.C = new Chains(a, ch));
    C.ring(
      [...Array(10).keys()].map(i => `sk${i}_0`),
      0.35,
    );
    C.cols2.push(
      { a: () => s.P[ix.spine], b: () => s.P[ix.neck], r: 0.105 },
      { a: () => s.P[ix.armL], b: () => s.P[ix.armR], r: 0.075 },
      { a: () => s.P[ix.neck], b: () => s.P[ix.head], r: 0.06 },
    );
    for (const S of 'LR')
      C.cols.push(
        { a: () => s.P[ix['thigh' + S]], b: () => s.P[ix['shin' + S]], r: 0.095 },
        { a: () => s.P[ix['shin' + S]], b: () => s.P[ix['foot' + S]], r: 0.07 },
      );
    this.trail = new Trail(G.fx);
    this.glow = { p: [0, 1, 0], c: [0.55, 0.66, 1], i: 0.9, r: 6.5 };
    G.fx.lights.push(this.glow);
    this.voices = 0;
    this.reset([0, 0, 0], 0);
  }
  reset(p, yaw) {
    this.p = p.slice();
    this.vel = [0, 0, 0];
    this.yaw = yaw;
    this.gr = true;
    this.jumps = 0;
    this.glide = 0;
    this.st = 'move';
    this.t = 0;
    this.cut = null;
    this.next = 0;
    this.ph = 0;
    this.sp = 0;
    this.max = 10;
    this.hp = 10;
    this.inv = 0;
    this.req = this.req || 0;
    this.reqT = 0;
    this.moths = 5;
    this.mothT = 0;
    this.combo = 0;
    this.comboT = 0;
    this.pose = A.idle(0);
    this.safe = p.slice();
    this.stood = this.at = this.haul = null;
    this.trod = [];
    this.hauls = 0;
    this.brinkT = 0;
    this.mv = [0, 0];
    this.dis = 0;
    this.landT = 9;
    this.stepL = 0;
    this.fight = 0;
    this.dead = false;
    this.C.first = true;
    this.cd = 0;
    this.key = 0;
    this.keyV = 0;
    this.airCut = 0;
    this.lean = 0;
    this.lastHit = 9;
    this.grace = 0;
    this.spinA = 0;
    this.mercy = false;
    this.scenePose = this.look_ = null;
    this.sceneWing = this.sceneLid = 0;
    this.trail.pts = [];
    this.a.u.uDis.value = 0;
    this.healB = 0;
  }
  get mid() {
    return [this.p[0], this.p[1] + 0.95, this.p[2]];
  }
  heal(n) {
    if (this.dead) return;
    this.hp = Math.min(this.max, this.hp + n);
    this.G.ui.hp(this.hp, this.max, 1);
  }
  gain(n) {
    if (this.reqT > 0) return;
    const b = this.req;
    this.req = Math.min(100, this.req + n * (this.voices >= 3 ? 1.25 : 1));
    if (b < 100 && this.req >= 100) {
      this.G.au.play('req_ready', { vol: 0.8 });
      this.G.ui.reqReady(true);
      this.G.haptic(12);
    }
    this.G.ui.req(this.req);
  }
  /** an attack reaches her. returns true if it landed */
  struck(n, from, o = {}) {
    if (this.dead || this.G.state !== 'play') return false;
    const G = this.G;
    if (this.st === 'dodge' && this.t < 0.34) {
      if (this.t < 0.24 && !this.perf) {
        this.perf = true;
        this.riposted = false;
        G.fermata(this);
      }
      return false;
    }
    if (this.inv > 0 || this.reqT > 0) return false;
    const k = lerp(0.5, 1, clamp((this.hp / this.max) * 1.25)) * G.ease;
    n = Math.max(0.5, Math.round(n * k * 2) / 2);
    this.hp -= n;
    this.inv = 1.05;
    this.lastHit = 0;
    G.ui.hp(this.hp, this.max, -1);
    G.P.hurt.value = 1;
    G.fx.shake = Math.max(G.fx.shake, 0.55);
    G.stop(0.07);
    G.au.play('hurt', { vol: 0.9 });
    G.haptic(40);
    this.combo = 0;
    G.ui.combo(0);
    const d = v.norm([this.p[0] - from[0], 0, this.p[2] - from[2]]);
    this.vel[0] = d[0] * 7 * (o.kb ?? 1);
    this.vel[2] = d[2] * 7 * (o.kb ?? 1);
    if (!this.gr) this.vel[1] = 3;
    this.st = 'hurt';
    this.t = 0;
    this.cut = null;
    this.yaw = Math.atan2(-d[0], -d[2]);
    this.rig.flex.kick([0, 0, -1], 7, rnd(-4, 4));
    G.cam.kick(d, 0.9);
    G.fx.wound(this.mid, d);
    if (this.hp <= 0) {
      this.hp = 0;
      this.die();
    } else if (this.hp <= 3 && !this.mercy) {
      this.mercy = true;
      this.gain(60);
    }
    return true;
  }
  die() {
    this.dead = true;
    this.st = 'dead';
    this.t = 0;
    this.G.onDeath();
  }
  update(dt, I, basis) {
    const G = this.G,
      fx = G.fx,
      au = G.au,
      gnd = G.ground;
    this.t += dt;
    this.inv = Math.max(0, this.inv - dt);
    this.cd = Math.max(0, this.cd - dt);
    this.comboT -= dt;
    this.lastHit += dt;
    this.landT += dt;
    this.dodged = this.st === 'dodge' ? 0.22 : Math.max(0, (this.dodged || 0) - dt);
    if (this.comboT < 0 && this.combo) {
      this.combo = 0;
      G.ui.combo(0);
    }
    if (this.moths < 5) {
      this.mothT += dt * (this.voices >= 2 ? 1.6 : 1);
      if (this.mothT > 1.5) {
        this.mothT = 0;
        this.moths++;
        G.ui.moths(this.moths);
      }
    }
    let mx = 0,
      mz = 0,
      m = 0;
    if (I && !this.dead) {
      mx = basis.r[0] * I.x + basis.f[0] * I.y;
      mz = basis.r[2] * I.x + basis.f[2] * I.y;
      m = Math.min(1, Math.hypot(I.x, I.y));
      if (m > 0.01) {
        const l = Math.hypot(mx, mz) || 1;
        mx /= l;
        mz /= l;
      }
    }
    if (!this.gr && m > 0.2) [mx, mz] = this.aim(mx, mz);
    this.mv = [mx * m, mz * m];
    this.leap = Math.max(0, (this.leap || 0) - dt);
    if ((this.brinkT = Math.max(0, this.brinkT - dt)) <= 0) this.edgeT = 0;
    const want = Math.atan2(mx, mz);
    const free =
      this.st === 'move' ||
      (this.st === 'cut' && this.t > this.cut.link) ||
      (this.st === 'cast' && this.t > 0.22) ||
      (this.st === 'hurt' && this.t > 0.38);
    if (I && !this.dead) {
      if (I.take('req', 250)) {
        if (this.req >= 100 && this.reqT <= 0) this.requiem();
        else if (this.reqT <= 0) G.ui.reqNope();
      }
      if (I.take('dodge', 180) && this.cd <= 0 && this.st !== 'dodge' && !(this.st === 'cut' && this.cut.id === 'drop'))
        this.dodge(m > 0.15 ? [mx, mz] : null, m);
      else {
        const cancel = this.st === 'cut' && this.cut.id !== 'drop' && this.t > (this.cut.at?.[1] ?? 0) + 0.03; // a cut can be broken off by a jump
        if ((free || cancel) && I.take('jump', 150)) {
          if (this.gr || this.coy > 0) this.jump(8.7);
          else if (this.jumps < 1) {
            this.jumps++;
            this.jump(7.9, true);
          }
        } else if (free && I.take('moth', 170)) this.cast();
        else if (free && I.take('atk', 230)) this.swing(m > 0.15 ? want : null, this.dodged > 0 ? 'dodge' : null);
        else if (this.st === 'dodge' && this.t > 0.17 && I.take('atk', 230)) this.swing(m > 0.15 ? want : null, 'dodge');
      }
    }
    const S = this.st; // ---- velocities
    let run = 6.35 * (this.reqT > 0 ? 1.18 : 1);
    if (S === 'move' || S === 'cast') {
      const tgt = m * run * (S === 'cast' ? 0.45 : 1),
        ac = this.gr ? 13 : 5.5;
      if (this.glide > 0.5) {
        const gs = 7.4;
        this.vel[0] = damp(this.vel[0], mx * m * gs, 2.6, dt);
        this.vel[2] = damp(this.vel[2], mz * m * gs, 2.6, dt);
      } else {
        this.vel[0] = damp(this.vel[0], mx * tgt, ac, dt);
        this.vel[2] = damp(this.vel[2], mz * tgt, ac, dt);
      }
      if (m > 0.06) {
        const d = angd(this.yaw, want);
        this.yaw += d * (1 - Math.exp(-(this.gr ? 14 : 7) * dt));
        this.lean = damp(this.lean, clamp(d * 1.2, -1, 1) * m, 7, dt);
      } else this.lean = damp(this.lean, 0, 7, dt);
    } else if (S === 'cut') {
      const c = this.cut,
        k = c.dist ? ((A.stride(c, this.t) - A.stride(c, this.t - dt)) * c.dist) / dt : 0;
      if (this.yawT !== undefined) this.yaw += angd(this.yaw, this.yawT) * (1 - Math.exp(-26 * dt));
      if (c.id !== 'drop') {
        const y = this.yawT ?? this.yaw;
        this.vel[0] = Math.sin(y) * k;
        this.vel[2] = Math.cos(y) * k;
      } else {
        this.vel[0] *= 0.9;
        this.vel[2] *= 0.9;
      }
      if (m > 0.1 && this.t > c.link + 0.03) {
        this.st = 'move';
        this.cut = null;
      }
    } else if (S === 'dodge') {
      const k = this.t < 0.26 ? 15.5 * (1 - (this.t / 0.26) * 0.45) : 3;
      this.vel[0] = this.dd[0] * k;
      this.vel[2] = this.dd[1] * k;
      if (!this.gr) this.vel[1] = Math.max(this.vel[1], -1);
    } else {
      const f = Math.exp(-5 * dt);
      this.vel[0] *= f;
      this.vel[2] *= f;
    }
    // ---- vertical
    const hold = I && I.held.jump && !this.dead;
    if (!this.gr) {
      let g = 23;
      const gl = hold && this.vel[1] < 1.2 && S === 'move' && this.jumps >= 0 && this.airT > 0.16;
      if (gl) {
        if (this.glide < 0.5) {
          au.play('wings', { vol: 0.8 });
          G.fx.petals(this.mid, 5, 0.5);
        }
        this.glide = Math.min(1, this.glide + dt * 7);
        const up = G.updraft(this.p);
        this.glT = up ? 0 : (this.glT || 0) + dt;
        this.vel[1] = damp(this.vel[1], up ? 5.2 : this.glT > 2.5 ? -4.6 : -1.55, up ? 5 : this.glT > 2.5 ? 2.2 : 9, dt);
        this.wingT = (this.wingT || 0) + dt;
        if (this.wingT > 1.15) {
          this.wingT = 0;
          au.play('wings', { vol: 0.55 });
        }
      } else {
        this.glide = Math.max(0, this.glide - dt * 8);
        if (S === 'cut' && this.cut && this.cut.air && this.cut.id !== 'drop') {
          this.vel[1] = Math.max(this.vel[1] - g * dt * 0.25, -1.5);
        } else if (S === 'cut' && this.cut && this.cut.id === 'drop') {
          if (this.t > 0.16) this.vel[1] = -26;
          else this.vel[1] = 1.6;
        } else {
          if (this.vel[1] > 0 && !hold) g *= 1.75;
          this.vel[1] -= g * dt;
        }
        this.vel[1] = Math.max(this.vel[1], -27);
      }
      this.airT += dt;
    } else {
      this.glide = Math.max(0, this.glide - dt * 8);
      this.airT = 0;
    }
    this.coy = this.gr ? 0.18 : this.coy - dt;
    // ---- move and collide
    const p = this.p,
      py = p[1];
    if (this.haul) this.pull(dt);
    else {
      const foot = this.gr && S !== 'scene' && S !== 'dead',
        hs = Math.hypot(this.vel[0], this.vel[2]),
        n = Math.max(1, Math.ceil((hs * dt) / 0.3));
      if (foot && this.at && !this.holds(p[0], p[2], p[1]) && this.holds(this.at[0], this.at[1], p[1])) {
        p[0] = this.at[0];
        p[2] = this.at[1];
      } // shouldered over the brink by someone: no
      for (let i = 0; i < n; i++) {
        const x = p[0],
          z = p[2];
        p[0] += (this.vel[0] * dt) / n;
        p[2] += (this.vel[2] * dt) / n;
        gnd.push(p, 0.34);
        G.bound(p, 0.4);
        if (foot) this.brink(p, x, z, hs, m, dt / n);
      }
      p[1] += this.vel[1] * dt;
      const top = Math.max(py, p[1]),
        st = this.gr ? 0.55 : 0.25;
      let h = gnd.height(p[0], p[2], top, st),
        F = gnd.hit;
      if (h < p[1] - 7.9 && (this.gr || this.vel[1] <= 0)) {
        const w = gnd.height(p[0], p[2], top, st, 0.36);
        if (w > p[1] - 1) {
          h = w;
          F = gnd.hit;
        }
      } // half a foot on the rim is enough
      if (this.gr) {
        if (h > p[1] - 0.5 && h > -1e8) {
          p[1] = h;
          this.vel[1] = 0;
          if (F && F.vx !== undefined) {
            p[0] += F.vx * dt;
            p[2] += F.vz * dt;
          }
        } else {
          this.gr = false;
          this.airT = 0;
        }
      } else if (this.vel[1] <= 0 && p[1] <= h) {
        p[1] = h;
        this.land(-this.vel[1]);
      } else if (this.vel[1] < -1 && h < p[1] - 7.9) this.clutch();
      if (this.gr) {
        this.floor = F;
        if (F && F.touch) F.touch(this, dt);
        if (F) {
          this.safe = p.slice();
          const w = this.trod;
          if (this.stood !== F || !w.length) {
            this.stood = F;
            w.push({ f: F });
            if (w.length > 8) w.shift();
          }
          const e = w[w.length - 1];
          e.x = p[0];
          e.z = p[2];
        }
        this.hauls = 0;
        if (F && foot && this.leap <= 0 && !this.holds(p[0], p[2], p[1])) {
          const q = gnd.onto(F, p[0], p[2], 0.15),
            dx = q[0] - p[0],
            dz = q[2] - p[2],
            d = Math.hypot(dx, dz),
            k = Math.min(1, (4.5 * dt) / Math.max(d, 1e-6));
          p[0] += dx * k;
          p[2] += dz * k;
        }
        this.at = this.holds(p[0], p[2], p[1]) ? [p[0], p[2]] : null;
      } else {
        this.floor = null;
        this.at = null;
      }
      if (p[1] < G.killY(p)) {
        G.fell();
        return;
      }
    }
    this.anim(dt, m);
    if (S === 'cut') this.cutUpdate();
    if (S === 'dodge' && this.t > 0.36) {
      this.st = 'move';
      this.a.mesh.visible = true;
    }
    if (S === 'cast' && this.t > 0.42) this.st = 'move';
    if (S === 'hurt' && this.t > 0.5) this.st = 'move';
    if (this.reqT > 0) {
      this.reqT -= dt;
      this.req = Math.max(0, (this.reqT / this.reqL) * 100);
      G.ui.req(this.req);
      if (this.reqT <= 0) G.requiem(false);
      if (Math.random() < dt * 30)
        fx.add({
          ty: T.PETAL,
          p: [p[0] + rnd(-0.6, 0.6), p[1] + rnd(0, 1.8), p[2] + rnd(-0.6, 0.6)],
          v: [rnd(-1, 1), rnd(0.5, 2.5), rnd(-1, 1)],
          l: 1,
          s: 0.08,
          c: [2, 0.05, 0.08],
          sw: 6,
        });
    }
    if (this.trail.pts.length === 0 && this.glide > 0.5 && Math.random() < dt * 14)
      fx.add({
        ty: T.GLOW,
        p: [p[0] + rnd(-0.8, 0.8), p[1] + rnd(0.6, 1.6), p[2] + rnd(-0.3, 0.3)],
        v: [0, -0.4, 0],
        l: 0.9,
        s: 0.06,
        c: [0.7, 0.6, 0.9],
      });
  }
  // ---- her footing. On foot she never steps off into nothing: at a brink she stops, or goes along it, and only a jump takes her over
  /** something under a place that she can stand on, or come down to */
  holds(x, z, y) {
    return this.G.ground.height(x, z, y, 0.55) > y - 7.9;
  }
  /** she has moved from x,z to p: is that still over ground, with a little to spare in front of her toes? */
  brink(p, x, z, hs, m, dt) {
    const dx = p[0] - x,
      dz = p[2] - z,
      l = Math.hypot(dx, dz),
      y = p[1];
    if (l < 1e-5) return;
    const ux = dx / l,
      uz = dz / l;
    if (this.holds(p[0], p[2], y) && this.holds(p[0] + ux * 0.3, p[2] + uz * 0.3, y)) return;
    const gnd = this.G.ground;
    // a crack is walked over as if it were not there; a dodge carries her across a gap if there is firm ground at the end of it
    const T = 0.26,
      t = Math.min(this.t, T),
      dash = this.st === 'dodge',
      far = dash ? 15.5 * (T - t - (0.225 / T) * (T * T - t * t)) + 0.25 : 1.05;
    for (let r = 0.05, r0 = 0; r <= far; r += 0.05) {
      if (!this.holds(x + ux * r, z + uz * r, y)) r0 = r0 || r;
      else if (r0 && gnd.height(x + ux * r, z + uz * r, y, 0.3, 0) > y - 0.4) {
        if (!dash && r - r0 > 0.55) break;
        this.leap = 0.25;
        return;
      }
    }
    if (this.st === 'move' && m > 0.35 && this.skip(x, z, y, ux, uz, hs)) {
      p[0] = x;
      p[2] = z;
      return;
    }
    let nx = 0,
      nz = 0;
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * TAU,
        c = Math.sin(a),
        s = Math.cos(a);
      if (!this.holds(x + c * 0.42, z + s * 0.42, y)) {
        nx += c;
        nz += s;
      }
    } // which way the drop lies
    const nl = Math.hypot(nx, nz);
    this.brinkT = 0.3;
    if (nl > 0.3) {
      nx /= nl;
      nz /= nl;
      const k = Math.max(0, dx * nx + dz * nz),
        back = this.holds(x + nx * 0.14, z + nz * 0.14, y) ? 0 : l * 0.4,
        tx = dx - nx * k,
        tz = dz - nz * k;
      if (Math.hypot(tx, tz) > l * 0.12) {
        p[0] = x + tx - nx * back;
        p[2] = z + tz - nz * back;
        gnd.push(p, 0.34);
        if (this.holds(p[0], p[2], y)) {
          const q = Math.max(0, this.vel[0] * nx + this.vel[2] * nz);
          this.vel[0] -= nx * q;
          this.vel[2] -= nz * q;
          return;
        }
      }
    }
    p[0] = x;
    p[2] = z;
    this.vel[0] = this.vel[2] = 0;
    if (m > 0.5 && this.st === 'move' && (this.edgeT = (this.edgeT || 0) + dt) > 0.5) {
      let far = 99;
      for (const { f, d } of gnd.about(x, z, 14)) {
        const q = gnd.onto(f, x, z, 0.3),
          a = q[0] - x,
          b = q[2] - z;
        if (d > 0.3 && d < far && a * ux + b * uz > 0.5 * Math.hypot(a, b)) far = d;
      }
      if (far < 99) this.G.stage.hint(far > 4.2 ? 'glide' : 'jump', 7);
    } // she waits there: tell whoever plays how to get over
  }
  /** a small gap on her way, with floor beyond it no higher than a stair: she skips across by herself */
  skip(x, z, y, ux, uz, hs) {
    let best = 0,
      on = null,
      to;
    const gnd = this.G.ground;
    for (const { f, d, y: h } of gnd.about(x, z, 2.6)) {
      if (d < 0.15 || h > y + 0.35 || h < y - 1.4 || d > 1.7 + 0.6 * Math.max(0, y - h)) continue;
      const q = gnd.onto(f, x, z, 0.42),
        c = ((q[0] - x) * ux + (q[2] - z) * uz) / (Math.hypot(q[0] - x, q[2] - z) || 1);
      if (c < 0.3 + 0.35 * Math.min(1, d / 1.2)) continue;
      const k = c / (0.6 + d);
      if (k > best) {
        best = k;
        on = f;
        to = q;
      }
    }
    if (!on) return false;
    const L = Math.hypot(to[0] - x, to[2] - z),
      v = Math.max(hs, 4.4);
    for (let i = 1, N = Math.ceil(L / 0.3); i <= N; i++)
      if (!this.clear(lerp(x, to[0], i / N), y, lerp(z, to[2], i / N))) return false; /* not through a gate, nor out of a closed ring */
    this.haul = {
      f: on,
      a: [x, y, z],
      o: [to[0] - on.x, to[2] - on.z],
      t: 0,
      T: L / v,
      h: 0.16 + 0.12 * L,
      v: [((to[0] - x) / L) * v, ((to[2] - z) / L) * v],
    };
    this.gr = false;
    this.airT = 0;
    this.G.au.play('cloth', { vol: 0.55, rate: 1.15 });
    return true;
  }
  /** no wall there, and nothing that shuts her in */
  clear(x, y, z) {
    const c = [x, y, z];
    this.G.ground.push(c, 0.3);
    this.G.bound(c, 0.4);
    return Math.hypot(c[0] - x, c[2] - z) < 0.14;
  }
  /** in the air over nothing, her course bends a little toward the floor she is making for */
  aim(mx, mz) {
    const p = this.p,
      gnd = this.G.ground;
    if (this.G.state !== 'play' || this.holds(p[0], p[2], p[1])) return [mx, mz];
    let best = 1e9,
      to = null;
    for (const { f, d, y } of gnd.about(p[0], p[2], 6)) {
      if (y > p[1] + 1.7 || y < p[1] - 7) continue;
      const q = gnd.onto(f, p[0], p[2], 0.6),
        x = q[0] - p[0],
        z = q[2] - p[2],
        l = Math.hypot(x, z) || 1e-6,
        c = (x * mx + z * mz) / l;
      if (c < 0.62) continue;
      const k = d * (2 - c) + (f === this.stood ? 3 : 0);
      if (k < best) {
        best = k;
        to = [x / l, z / l];
      }
    }
    if (!to) return [mx, mz];
    const x = mx + to[0] * 0.9,
      z = mz + to[1] * 0.9,
      l = Math.hypot(x, z) || 1;
    return [x / l, z / l];
  }
  /** just short of a rim, or just past it, with nothing below: she catches it and swings herself up. Not if she is steering away */
  clutch() {
    if (this.hauls > 1 || this.G.state !== 'play' || (this.st === 'cut' && this.cut?.id === 'drop')) return;
    const p = this.p,
      gnd = this.G.ground,
      [mx, mz] = this.mv,
      m = Math.hypot(mx, mz);
    let best = 1.05,
      on = null,
      to;
    for (const { f, d, y } of gnd.about(p[0], p[2], 1.05)) {
      if (d > best || y > p[1] + 1.35 || y < p[1] - 0.1) continue;
      const q = gnd.onto(f, p[0], p[2], 0.45),
        x = q[0] - p[0],
        z = q[2] - p[2],
        c = (x * mx + z * mz) / (Math.hypot(x, z) || 1);
      if ((m > 0.3 && c < -0.25 * m) || (this.glide > 0.5 && c < 0.2)) continue;
      if (!this.clear(q[0], y, q[2])) continue;
      best = d;
      on = f;
      to = q;
    }
    if (!on) return;
    this.hauls++;
    this.haul = { f: on, a: p.slice(), o: [to[0] - on.x, to[2] - on.z], t: 0, T: 0.3, h: 0.24 };
    this.st = 'move';
    this.cut = null;
    this.glide = 0;
    this.G.au.play('cloth', { vol: 0.9, rate: 1.1 });
    this.G.fx.pages(p, 5, 0.4);
    this.G.haptic(12);
  }
  /** carried to where she is going: a skip over a gap (v: how fast she was running), or a swing up onto a rim */
  pull(dt) {
    const q = this.haul,
      p = this.p,
      f = q.f,
      v_ = q.v;
    q.t += dt;
    const k = clamp(q.t / q.T),
      bx = f.x + q.o[0],
      bz = f.z + q.o[1],
      by = this.G.ground.on(f, bx, bz, 0.05) ?? f.y,
      u = v_ ? k : k * k * (3 - 2 * k);
    p[0] = lerp(q.a[0], bx, u);
    p[2] = lerp(q.a[2], bz, u);
    p[1] = lerp(q.a[1], by, v_ ? k : 1 - (1 - k) * (1 - k)) + Math.sin(k * Math.PI) * q.h;
    this.vel = [v_ ? v_[0] : 0, k < 0.55 ? 3.5 : -2, v_ ? v_[1] : 0];
    if (f.off) this.haul = null;
    else if (k >= 1) {
      this.haul = null;
      p[1] = by;
      this.G.ground.push(p, 0.34);
      this.vel = [v_ ? v_[0] : 0, 0, v_ ? v_[1] : 0];
      this.land(v_ ? 2.6 : 3.2);
    }
  }
  /** where she comes back to after a fall: the last floor she stood on that is still there, well in from its rim */
  footing() {
    const gnd = this.G.ground,
      w = this.trod;
    for (let i = w.length - 1; i >= 0; i--) {
      const { f, x, z } = w[i];
      if (f.off) continue;
      const q = gnd.onto(f, x, z, 0.9);
      gnd.push(q, 0.34);
      return this.holds(q[0], q[2], q[1] + 0.1) ? q : gnd.onto(f, f.x, f.z, 0.9);
    }
    return this.safe.slice();
  }
  jump(vy, dbl) {
    const G = this.G;
    if (!dbl && this.brinkT > 0) {
      const k = 6.35 * (this.reqT > 0 ? 1.18 : 1);
      this.vel[0] = this.mv[0] * k;
      this.vel[2] = this.mv[1] * k;
    }
    /* from a standstill at the brink she leaps as far as from a run */ this.haul = null;
    this.vel[1] = vy;
    this.gr = false;
    this.coy = 0;
    this.airT = 0;
    this.st = 'move';
    this.cut = null;
    this.airCut = 0;
    if (!dbl) this.jumps = 0;
    G.au.play('cloth', { vol: 0.9, rate: dbl ? 1.2 : 1 });
    if (this.floor?.w === 'wade') G.stage.water?.ripple(this.p[0], this.p[2], 1.2);
    if (dbl) {
      G.fx.pages(this.p, 6, 0.4);
      G.fx.ring([this.p[0], this.p[1] + 0.1, this.p[2]], 0.2, 1.2, 0.35, 0.35, [0.5, 0.6, 1], 0.7);
      G.au.box(3, 0.22, 78);
    } else G.fx.puff(this.p, 5, 0.7);
    this.flip = dbl ? 1 : 0;
  }
  land(s) {
    const G = this.G;
    this.gr = true;
    this.glT = 0;
    this.jumps = 0;
    this.airCut = 0;
    this.vel[1] = 0;
    if (this.st === 'cut' && this.cut && this.cut.id === 'drop') {
      this.yawT = this.yaw;
      this.begin('dropland');
      G.fx.chord(this.p, this.yaw, this.reqT > 0, 1.5);
      G.fx.shake = 0.7;
      G.cam.kick([0, -1, 0], 1);
      G.stop(0.06);
      G.au.play('hitbig', { vol: 0.9 });
      G.haptic(30);
      for (const e of G.foes)
        if (!e.gone && v.dist([e.p[0], this.p[1], e.p[2]], this.p) < 3.6 + e.r && e.p[1] - this.p[1] < 2.6) this.land_(e, 26, true);
      G.smash(this.p, 3.2);
      return;
    }
    const wet = this.gr && G.ground.hit?.w === 'wade';
    if (wet) {
      G.stage.water?.ripple(this.p[0], this.p[2], 1.6);
      G.fx.splash(this.p, 12, 1);
      G.au.play('wade2', { vol: 0.7 });
    }
    if (s > 3) {
      G.au.play('land', { vol: clamp(s / 14, 0.3, 1) });
      G.fx.puff(this.p, 7, clamp(s / 14, 0.5, 1.1));
      this.landT = 0;
      this.landS = clamp(s / 16);
    }
  }
  dodge(d) {
    const G = this.G;
    if (!d) {
      d = [-Math.sin(this.yaw), -Math.cos(this.yaw)];
    } else this.yaw = Math.atan2(d[0], d[1]);
    if (G.foes.some(e => !e.gone) && (this.nd = (this.nd || 0) + 1) === 4) G.stage.hint('dash', 5);
    this.dd = d;
    this.st = 'dodge';
    this.t = 0;
    this.perf = false;
    this.cd = 0.42;
    this.cut = null;
    this.glide = 0;
    G.fx.pages(this.p, 15);
    G.fx.add({ ty: T.SMOKE, p: this.mid, l: 0.5, s: 0.7, gr: 1.4, c: [0.09, 0.09, 0.13] });
    G.au.play('dodge', { vol: 0.85, rate: rnd(0.94, 1.06) });
  }
  cast() {
    const G = this.G;
    if (this.moths < 1) {
      G.ui.moths(0, true);
      return;
    }
    const n = Math.min(this.moths, this.voices >= 2 ? 3 : 2);
    this.moths -= n;
    this.mothT = 0;
    G.ui.moths(this.moths);
    const t = G.nearest(this.p, 17, this.yaw, 1.5);
    if (t && this.gr) this.yaw = Math.atan2(t.p[0] - this.p[0], t.p[2] - this.p[2]);
    if (this.gr || this.st !== 'move') this.st = 'cast';
    this.t = 0;
    G.au.play('moth', { vol: 0.8 });
    for (let i = 0; i < n; i++) G.shootMoth(this, t, i, n);
  }
  // ---- the blade. Which cut comes next depends on where she is and what she was just doing
  swing(want, from) {
    const G = this.G,
      hot = G.ferm > 0 && !this.riposted;
    let id;
    if (this.gr) {
      const run = this.st === 'cut' && this.t < this.cut.d + 0.1;
      if (!run && this.idleT > 0.3) this.next = 0;
      id = SEQ[this.next];
    } else if (this.airCut < 2) id = this.airCut++ ? 'air2' : 'air';
    else {
      const h = this.p[1] - G.ground.height(this.p[0], this.p[2], this.p[1]);
      if (h < 1.1 || h > 30) return;
      /* never a plunge into nothing */ id = 'drop';
    }
    const wide = want === null || want === undefined,
      reach = hot ? 9 : from === 'dodge' ? 7 : id === 'a5' ? 6.4 : 5.6,
      t = G.nearest(this.p, reach, want ?? this.yaw, wide ? 2.8 : 1.4),
      d = t ? Math.hypot(t.p[0] - this.p[0], t.p[2] - this.p[2]) - t.r : 9;
    if (this.gr) {
      if (hot && t) {
        id = 'rip';
        this.riposted = true;
      } else if (from === 'dodge' || (this.next === 0 && this.runT > 0.55 && (t ? d > 2.3 : this.sp > 5))) id = 'dash';
    }
    if (id === 'dash' || id === 'rip') this.next = 1;
    else if (this.gr) this.next = (this.next + 1) % SEQ.length;
    this.yawT = t ? Math.atan2(t.p[0] - this.p[0], t.p[2] - this.p[2]) : (want ?? this.yaw);
    this.tgt = t;
    this.begin(id, t);
    if (t) this.fight = 4;
  }
  begin(id, t) {
    const c = A.CUTS[id];
    let adv = c.adv;
    if (t) {
      const d = Math.hypot(t.p[0] - this.p[0], t.p[2] - this.p[2]) - t.r;
      adv =
        c.pass && !t.boss
          ? clamp(d + t.r * 2 + 1.1, 2.6, 7.6)
          : clamp(d - (c.thrust ? 1.35 : 1.1), -0.25, id === 'rip' ? 8 : c.pass ? 6.5 : c.adv * 1.75);
    }
    this.cut = { ...c, id, dist: adv, hits: c.win.map(() => new Set()), snd: c.win.map(() => false), last: 0, cand: c.win.map(() => null) };
    const k0 = c.keys[0].p,
      f = this.pose;
    this.from = {};
    for (const n in k0) this.from[n] = f[n].map((x, j) => x - k0[n][j]);
    this.st = 'cut';
    this.t = 0;
    this.tPrev = null;
    this.trOn = false;
    this.shown = false;
  }
  /** put the figure where the cut has her at time t, so that the blade can be read off it */
  poseAt(t, p = this.p) {
    const c = this.cut,
      a = this.a;
    let P = A.cutPose(c, t);
    const w = 1 - smooth(0, 0.12, t);
    if (w > 0) {
      const o = {};
      for (const n in P) {
        const F = this.from[n];
        o[n] = P[n].map((x, j) => x + F[j] * w);
      }
      P = o;
    }
    const spin = c.spin ? smooth(c.spin[0], c.spin[1], t) * TAU * c.spin[2] : 0;
    let hop = 0;
    if (c.hop && t < c.hop[1]) hop = Math.sin(Math.PI * Math.pow(clamp((t - c.hop[0]) / (c.hop[1] - c.hop[0])), 0.85)) * c.hop[2];
    a.pos = [p[0], p[1] + hop, p[2]];
    a.yaw = this.yaw + spin;
    a.place();
    this.rig.apply(P);
    return [P, spin, hop];
  }
  cutUpdate() {
    const c = this.cut,
      G = this.G;
    if (!c) return;
    const t = this.t;
    c.win.forEach((w, i) => {
      if (!c.snd[i] && t > w[0] - 0.03) {
        c.snd[i] = true;
        const n = SND[c.id][i] || SND[c.id][0];
        G.au.play('cut' + n, { vol: 0.75, rate: rnd(0.95, 1.06) * (c.thrust ? 1.28 : c.pass ? 0.88 : 1) });
        G.au.bow([1, 3, 4, 0][n - 1] + i * 2 + (this.combo > 12 ? 3 : this.combo > 5 ? 1 : 0), 0.16, 57);
        if (c.id === 'a5') this.pend = c.win[0][1] - 0.02;
        if (this.gr) G.fx.gust(this.p, this.yaw, c.pass ? 1.5 : c.heavy ? 1.1 : 0.7);
        if (c.thrust) G.fx.lance(this.reach(1.25), [Math.sin(this.yaw), -0.06, Math.cos(this.yaw)], i ? 2.4 : 1.7, this.reqT > 0);
      }
    });
    if (this.pend && t > this.pend) {
      this.pend = 0;
      const f = [Math.sin(this.yaw), 0, Math.cos(this.yaw)],
        at = v.add(this.p, v.mul(f, 1.5));
      at[1] = Math.max(this.p[1] - 1, G.ground.height(at[0], at[2], this.p[1] + 0.5));
      if (at[1] < -900) at[1] = this.p[1];
      G.fx.chord(at, this.yaw, this.reqT > 0);
      G.fx.shake = Math.max(G.fx.shake, 0.42);
      G.cam.kick([0, -1, 0], 0.5);
      G.smash(at, 1.6);
      if (this.voices >= 1) G.wave(this, f);
    }
    if (t > c.d) {
      this.st = 'move';
      this.cut = null;
    }
  }
  reach(h) {
    return [this.p[0] + Math.sin(this.yaw) * 0.9, this.p[1] + h, this.p[2] + Math.cos(this.yaw) * 0.9];
  }
  /** follow the edge through the last frame in small steps: draw its ribbon, and find what it meets on the way */
  sweep() {
    const c = this.cut,
      G = this.G,
      t0 = this.tPrev ?? 0,
      t1 = this.t,
      n = Math.max(2, Math.ceil((t1 - t0) / 0.0042)),
      long = this.voices >= 1 ? 1.22 : 1.08,
      lp = c.lp;
    let B = c.pb;
    c.win.forEach((w, i) => {
      if (this.cut !== c || t1 < w[0] - 0.035 || t0 > w[1] + 0.045) return;
      if (!c.cand[i] && t1 >= w[0] - 0.02 && c.id !== 'dropland') c.cand[i] = this.near(c);
      for (let k = 1; k <= n; k++) {
        const t = lerp(t0, t1, k / n);
        if (t < w[0] - 0.035 || t > w[1] + 0.045) continue;
        this.poseAt(t, lp ? v.lerp(lp, this.p, k / n) : this.p);
        const a = this.a,
          r = this.rig,
          h = a.toWorld(r.tip(0.14)),
          e = a.toWorld(r.tip(long));
        this.trail.push(h, e, !this.trOn, i);
        this.trOn = true;
        if (B && t >= w[0] - 0.01 && c.cand[i])
          for (const f of c.cand[i])
            if (!f.gone && !c.hits[i].has(f)) {
              const at = meet(h, e, f);
              if (at || t > lerp(w[0], w[1], 0.72)) {
                c.hits[i].add(f);
                const mv = v.sub(e, B);
                this.land_(
                  f,
                  DMG[c.id],
                  !!c.heavy,
                  at || nearTo(h, e, f),
                  v.len(mv) > 0.02 && !c.thrust ? v.norm(mv) : [Math.sin(this.yaw), 0, Math.cos(this.yaw)],
                  v.norm(v.sub(e, h)),
                  i,
                );
              }
            }
        B = e;
        if (this.cut !== c) return; // that blow ended the fight
      }
      if (t1 > w[1] + 0.045) this.trOn = false;
      if (t1 >= w[0]) G.smash(v.add(this.p, [Math.sin(this.yaw) * 1.1, 0, Math.cos(this.yaw) * 1.1]), 1.5);
    });
    c.pb = B;
    c.lp = this.p.slice();
    return this.cut === c;
  }
  /** everyone this cut could reach */
  near(c) {
    const R = c.pass ? 2.1 : c.wide ? 2.8 : c.thrust ? 3.0 : 2.6,
      half = c.wide || c.pass ? Math.PI : c.thrust ? 0.75 : 1.45;
    return this.G.foes.filter(e => {
      if (e.gone || e.st === 'born') return false;
      const dx = e.p[0] - this.p[0],
        dz = e.p[2] - this.p[2],
        d = Math.hypot(dx, dz),
        dy = e.p[1] + e.cy - (this.p[1] + 1);
      if (Math.abs(dy) > 1.7 + e.hh) return false;
      if (c.pass) {
        const f = [Math.sin(this.yaw), Math.cos(this.yaw)],
          u = clamp(dx * f[0] + dz * f[1], 0, c.dist + 0.8);
        return Math.hypot(dx - f[0] * u, dz - f[1] * u) < 1.15 + e.r;
      }
      return d < R + e.r && Math.abs(angd(this.yaw, Math.atan2(dx, dz))) < half;
    });
  }
  /** at: where edge and body met, sw: the way the edge was going, bd: the way it was pointing */
  land_(e, dmg, heavy, at, sw, bd, i = 0) {
    const G = this.G,
      d = v.norm([e.p[0] - this.p[0], 0, e.p[2] - this.p[2]]),
      red = this.reqT > 0;
    if (red) dmg *= 2.1;
    dmg *= 1 + Math.min(0.35, this.combo * 0.012);
    if (G.ferm > 0) dmg *= 1.3;
    if (!at) {
      at = [e.p[0] - d[0] * e.r * 0.8, clamp(this.p[1] + 1.15, e.p[1] + 0.3, e.p[1] + e.cy + e.hh), e.p[2] - d[2] * e.r * 0.8];
      sw = d;
      bd = [0, -1, 0];
    }
    const push = v.norm([d[0] + sw[0] * 0.55, 0, d[2] + sw[2] * 0.55]),
      r = e.damage(dmg, push, heavy, this, false, sw);
    if (r === 'block') {
      G.fx.clash(at, d);
      G.au.play('claw', { vol: 0.5, rate: 1.4 });
      G.stop(0.05);
      G.cam.kick(d, -0.25);
      return;
    }
    if (!r) return;
    this.combo++;
    this.comboT = 2.6;
    G.ui.combo(this.combo);
    const dead = r === 'dead',
      big = heavy || dead,
      nrm = v.norm(v.cross(sw, bd));
    e.a.mark(at, v.len(nrm) > 0.1 ? nrm : [0, 1, 0], (heavy ? 1.1 : 0.66) * clamp(e.hh * 1.1, 0.55, 1.7));
    G.fx.contact({
      at: e.boss ? v.add(at, v.mul(v.norm(v.sub(G.cam.p, at)), 0.75)) : at,
      boss: e.boss,
      bits: e.bits,
      fl: e.fly && !e.boss ? undefined : e.p[1] + 0.02,
      d: push,
      sw,
      bd,
      mat: e.mat,
      k: heavy ? 1 : 0,
      n: this.combo,
      red,
      dead,
      col: e.col,
      thrust: this.cut?.thrust,
    });
    G.stop(heavy ? 0.115 : dead ? 0.085 : 0.052);
    G.fx.shake = Math.max(G.fx.shake, heavy ? 0.46 : 0.15);
    G.cam.kick(sw, heavy ? 1 : 0.42);
    if (big) G.plate(at, this.cut?.id === 'rip' ? 0.13 : heavy ? 0.19 : 0.14);
    if (big && !e.boss && G.foes.every(f => f.gone) && G.arena) G.slowmo(0.28, 0.75);
    G.au.play(heavy ? 'hitbig' : pick(['hit1', 'hit2']), { vol: heavy ? 0.8 : 0.6, rate: rnd(0.93, 1.08) });
    if (e.mat === 'porcelain' || e.mat === 'wax') G.au.play(e.mat === 'wax' ? 'wax' : 'porc', { vol: 0.45, rate: rnd(0.9, 1.15) });
    G.au.bow(Math.min(11, 2 + (this.combo % 9)), heavy ? 0.62 : 0.46, 57);
    G.au.play('strum' + (heavy ? 3 : this.combo % 2 ? 1 : 2), {
      vol: heavy ? 0.42 : 0.24,
      rate: Math.pow(2, ({ D: 0, G: 5, A: -5 }[G.key] || 0) / 12),
    });
    this.gain(heavy ? 5 : this.cut?.thrust ? 2.4 : 3.4);
    G.haptic(heavy ? 22 : 8);
    if (red) this.heal(0.25);
  }
  requiem() {
    const G = this.G;
    this.reqL = this.voices >= 3 ? 11 : 9;
    this.reqT = this.reqL;
    this.st = 'req';
    this.t = 0;
    this.vel = [0, 0, 0];
    this.inv = 2;
    G.requiem(true);
  }
  /** what she is looking at, in her own space */
  /** left standing with nothing near, she looks round for whoever is behind her. rel: how far round they are */
  linger(dt) {
    const G = this.G,
      live =
        this.st === 'move' &&
        this.gr &&
        this.sp < 0.3 &&
        this.fight <= 0 &&
        !this.dead &&
        G.state === 'play' &&
        !G.arena &&
        !(G.bossE && !G.bossE.gone) &&
        !G.nearest(this.p, 13);
    this.still = live ? (this.still || 0) + dt : 0;
    if (!live) {
      this.back = null;
      return;
    }
    if (this.still < 3.4) return;
    const c = G.gfx.cam.position,
      r = angd(this.yaw, Math.atan2(c.x - this.p[0], c.z - this.p[2]));
    if (Math.abs(r) > 1.2) {
      this.back = null;
      return;
    }
    if (!this.back) this.back = { s: Math.abs(r) > 2.8 ? 1 : Math.sign(r) || 1, w: 0 };
    const b = this.back;
    b.r = Math.abs(r) > 2.1 ? b.s * 2.1 : r;
    b.w = smooth(3.4, 5.0, this.still);
    const a = this.yaw + b.r;
    b.at = [this.p[0] + Math.sin(a) * 3, this.p[1] + 1.52 + (c.y - this.p[1] - 1.52) * 0.6, this.p[2] + Math.cos(a) * 3];
  }
  gaze() {
    const G = this.G,
      t = this.tgt && !this.tgt.gone ? this.tgt : G.bossE && !G.bossE.gone ? G.bossE : this.fight > 0 ? G.nearest(this.p, 9, this.yaw, 2.2) : null;
    if (this.look_) return [this.look_, 1];
    if (!t) return this.back && this.back.w > 0 ? [this.back.at, this.back.w] : [null, 0];
    return [[t.p[0], t.p[1] + Math.min(t.cy + t.hh * 0.7, 2.8), t.p[2]], this.st === 'cut' ? 1 : 0.85];
  }
  anim(dt, m) {
    const S = this.st,
      sp = Math.hypot(this.vel[0], this.vel[2]),
      G = this.G,
      a = this.a,
      r = this.rig,
      was = this.sp;
    this.sp = damp(this.sp, sp, 14, dt);
    this.surge = damp(this.surge || 0, clamp(((this.sp - was) / Math.max(dt, 0.004)) * 0.012, -0.22, 0.2), 9, dt);
    const k = clamp(this.sp / 6.35),
      A_ = lerp(0.42, 1.08, k),
      stride = lerp(1.5, 4.25, k);
    this.ph += (sp * dt) / stride;
    let P,
      rate = 16;
    this.fight = Math.max(0, this.fight - dt);
    this.idleT = S === 'cut' ? 0 : (this.idleT || 0) + dt;
    this.runT = k > 0.8 && S === 'move' && this.gr ? (this.runT || 0) + dt : S === 'cut' ? this.runT : 0;
    let spin = 0,
      hop = 0,
      hold = 0;
    this.linger(dt);
    if (this.rootT > 0) this.rootT -= dt;
    let cut = S === 'cut' && this.cut ? this.cut : null;
    if (cut && cut.id !== 'dropland' && !this.sweep()) cut = null;
    const body = p => p.hr[1] + p.sp[1] + p.ch[1];
    if (cut) {
      [P, spin, hop] = this.poseAt(this.t);
      this.shown = true;
      hold = cut.spin || cut.pass || hop > 0.01 ? 0 : 0.13;
    } else if (S === 'dodge') {
      P = A.SPINLOW;
      spin = smooth(0, 0.34, this.t) * TAU;
      rate = 40;
    } else if (S === 'cast') {
      P = A.CAST;
      rate = 26;
    } else if (S === 'hurt') {
      P = A.HURT;
      rate = 30;
    } else if (S === 'dead') {
      P = A.KNEEL;
      rate = 5;
    } else if (S === 'req') {
      P = A.RISEN;
      rate = 9;
      hop = smooth(0, 0.5, this.t) * 0.55;
      if (this.t > 1.05) {
        this.st = 'move';
      }
    } else if (S === 'scene') {
      P = this.scenePose ? this.scenePose(this.t) : A.idle(this.t);
      rate = 6;
    } else if (!this.gr) {
      const g = this.glide;
      P = A.mix(A.RISE, A.FALL, smooth(2.5, -5, this.vel[1]));
      if (g > 0) P = A.mix(P, A.GLIDE, smooth(0, 1, g));
      rate = 13;
      if (this.flip) {
        this.flip = Math.max(0, this.flip - dt * 2.6);
        spin = (1 - smooth(0, 1, this.flip)) * TAU;
      }
    } else {
      const I_ = this.fight > 0 ? A.guard(G.time) : A.idle(G.time),
        w = smooth(0.04, 0.26, k);
      if (this.back && this.back.w > 0) {
        const q = this.back.w * clamp(this.back.r / 2.1, -1, 1);
        I_.hr = v.add(I_.hr, [0, 0.1 * q, 0]);
        I_.sp = v.add(I_.sp, [0, 0.2 * q, 0]);
        I_.ch = v.add(I_.ch, [0, 0.24 * q, 0.03 * q]);
        I_.hd = v.add(I_.hd, [0.02, 0, 0.06 * q]);
      }
      P = w > 0 ? A.mix(I_, A.run(this.ph % 1, k, this.lean), w) : I_;
      hold = 0.16 * (1 - w);
      if (this.landT < 0.3) {
        P = A.mix(P, A.LAND, (1 - smooth(0.04, 0.3, this.landT)) * this.landS * (1 - k * 0.55));
      }
      rate = 17;
      const st = Math.floor(this.ph * 2 + 0.06);
      if (st !== this.stepL && k > 0.12) {
        this.stepL = st;
        const f = this.floor,
          kind = f && f.w ? f.w : G.stepKind;
        G.au.play(kind + (1 + ((Math.random() * (kind === 'step' ? 4 : 3)) | 0)), { vol: lerp(0.25, 0.75, k), rate: rnd(0.92, 1.08) });
        if (kind === 'wade') {
          G.stage.water?.ripple(this.p[0], this.p[2], 0.55 + 0.5 * k);
          G.fx.splash(this.p, (2 + 3 * k) | 0, 0.6);
        } else if (k > 0.6) G.fx.puff([this.p[0], this.p[1], this.p[2]], 1, 0.45, kind === 'wade' ? [0.3, 0.36, 0.5] : [0.14, 0.15, 0.19]);
        if (f && f.step) f.step(this);
      }
    }
    this.pose = cut ? P : A.mix(this.pose, P, 1 - Math.exp(-rate * dt));
    this.keyV = damp(this.keyV, this.reqT > 0 ? 14 : this.req >= 100 ? 3.2 : S === 'cut' ? 5 : 0.15, 4, dt);
    this.key += this.keyV * dt;
    r.keyA = this.key;
    const w = Math.max(this.glide, S === 'req' ? smooth(0, 0.35, this.t) : 0, this.sceneWing || 0);
    r.wing = w * w * (3 - 2 * w);
    r.flap = Math.sin(G.time * (this.glide > 0 ? 9 : 5)) * 0.2 + 0.05;
    if (this.reqT > 0 && S !== 'req') {
      r.wing = Math.max(r.wing, 0.82);
    }
    a.pos = [this.p[0], this.p[1] + hop, this.p[2]];
    a.yaw = this.yaw + spin;
    a.place();
    const [gz, gw] = this.gaze(),
      pose = this.surge && !cut && this.gr ? { ...this.pose, hr: [this.pose.hr[0] + this.surge, this.pose.hr[1], this.pose.hr[2]] } : this.pose;
    r.flex.step(dt);
    r.look(gz && a.toLocal(gz), gw, dt, body(pose));
    const on = cut && cut.win.some(x => this.t > x[0] - 0.04 && this.t < x[1] + 0.1);
    r.jaw = damp(r.jaw, S === 'hurt' ? 0.08 : on ? (cut.heavy ? 0.085 : 0.045) : 0, on || S === 'hurt' ? 30 : 9, dt);
    r.lid = damp(r.lid, S === 'hurt' ? 0.75 : S === 'dead' ? 1 : on ? 0.16 : S === 'req' ? 0.35 : S === 'scene' ? this.sceneLid || 0 : 0, 18, dt);
    r.apply(hold && !this.dead ? r.plant(pose, dt, hold) : pose);
    if (!hold) r.off = [null, null];
    this.tPrev = cut ? this.t : null;
    if (!cut) this.trOn = false;
    const W = G.wind;
    this.C.floor = this.gr && hop < 0.02 ? this.p[1] : null;
    this.C.update(dt, [W[0] - this.vel[0] * 1.1, W[1] - this.vel[1] * 0.8 + (this.reqT > 0 ? 4 : 0), W[2] - this.vel[2] * 1.1]);
    a.sk.upload();
    a.fadeMarks(dt);
    const vis =
      S === 'dodge'
        ? this.t < 0.05
          ? this.t * 12
          : this.t < 0.24
            ? 1
            : 1 - (this.t - 0.24) / 0.12
        : S === 'dead'
          ? smooth(1.0, 2.6, this.t)
          : this.dis;
    a.u.uDis.value = clamp(vis, 0, 1);
    a.mesh.visible = a.u.uDis.value < 0.97;
    if (S === 'dead' && this.t > 1 && Math.random() < dt * 40) G.fx.pages(this.p, 1, 1.5);
    const f = this.inv > 0 && this.inv < 3 && S !== 'req' && this.reqT <= 0 ? (Math.sin(G.time * 34) > 0.2 ? 0.16 : 0) : 0;
    const rq = G.reqK || 0;
    a.u.uGlow.value.set(f + rq * 0.85, f * (1 - rq), f * (1 - rq) + rq * 0.02);
    a.u.uRim.value = 0.62 + rq * 0.8;
    const B = a.u.uBlade.value,
      b = this.reqT > 0 ? 1 : 0,
      e = 1 + (on ? 2.4 : S === 'cut' ? 0.8 : 0) + (this.req >= 100 ? 0.8 + 0.5 * Math.sin(G.time * 6) : 0);
    this.bl = damp(this.bl ?? 1, e, 26, dt);
    B.set(lerp(0.42, 2.6, b) * this.bl, lerp(0.62, 0.12, b) * this.bl, lerp(1.05, 0.16, b) * this.bl);
    const g = this.glow;
    g.p = [this.p[0], this.p[1] + 1.5, this.p[2] - 0.2];
    if (b) {
      g.c = [1, 0.12, 0.14];
      g.i = 2.2;
    } else {
      g.c = [0.55, 0.66, 1];
      g.i = 0.75;
    }
    const tc = this.trail.u;
    tc.uC.value.set(lerp(1.3, 2.8, b), lerp(1.7, 0.25, b), lerp(2.7, 0.3, b));
  }
}
/** her phrase of five, what each cut is worth and which stroke of the bow it borrows */
const SEQ = ['a1', 'a2', 'a3', 'a4', 'a5'],
  DMG = { a1: 9, a2: 9, a3: 12, a4: 7, a5: 24, dash: 13, rip: 14, air: 11, air2: 10, drop: 14, dropland: 26 },
  SND = { a1: [1], a2: [2], a3: [3], a4: [2, 1], a5: [4], dash: [3], rip: [2, 4], air: [3], air2: [2], drop: [4], dropland: [4] };
/** the point where a blade from h to e enters a body, or nothing if it passes by */
function meet(h, e, f) {
  const R = f.r + 0.16,
    y0 = f.p[1] - 0.05,
    y1 = f.p[1] + f.cy + f.hh + 0.15;
  for (let i = 0; i <= 8; i++) {
    const p = v.lerp(h, e, i / 8),
      dx = p[0] - f.p[0],
      dz = p[2] - f.p[2];
    if (p[1] > y0 && p[1] < y1 && dx * dx + dz * dz < R * R) return outside(p, h, f);
  }
  return null;
}
function nearTo(h, e, f) {
  const c = [f.p[0], clamp((h[1] + e[1]) / 2, f.p[1] + 0.25, f.p[1] + f.cy + f.hh * 0.8), f.p[2]],
    ab = v.sub(e, h),
    t = clamp(v.dot(v.sub(c, h), ab) / (v.dot(ab, ab) || 1));
  const p = v.lerp(h, e, t);
  p[1] = clamp(p[1], f.p[1] + 0.2, f.p[1] + f.cy + f.hh);
  return outside(v.lerp(p, c, 0.75), h, f);
}
/** bring a point in a body out to the side that faces the hand, where it can be seen */
function outside(p, h, f) {
  let dx = p[0] - f.p[0],
    dz = p[2] - f.p[2],
    hx = h[0] - f.p[0],
    hz = h[2] - f.p[2];
  const l = Math.hypot(hx, hz) || 1,
    r = f.r * 0.85;
  hx /= l;
  hz /= l;
  dx = dx * 0.5 + hx * r;
  dz = dz * 0.5 + hz * r;
  const m = Math.hypot(dx, dz) || 1,
    k = r / m;
  return [f.p[0] + dx * k, p[1], f.p[2] + dz * k];
}
