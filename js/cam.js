// An authored camera: every stretch of path has its angle; fights and bosses bend it.
import { v, clamp, lerp, damp, smooth, angd, rnd } from './mathx.js';
import { U } from './gfx.js';
export class Cam {
  constructor(G) {
    this.G = G;
    this.yaw = 0;
    this.off = 0;
    this.poff = 0;
    this.t = [0, 1, 0];
    this.d = 7;
    this.pit = 0.3;
    this.f = 50;
    this.p = [0, 3, -7];
    this.a = [0, 1, 0];
    this.over = null;
    this.ow = 0;
    this.idle = 9;
    this.sh = 0;
    this.zi = 0;
    this.first = true;
    this.kx = [0, 0, 0];
    this.kv = [0, 0, 0];
    this.pz = 0;
    this.pv = 0;
  }
  /** a blow jolts the lens along d; k is how hard */
  kick(d, k) {
    for (let i = 0; i < 3; i++) this.kv[i] += d[i] * k * 4.4;
    this.pv -= Math.abs(k) * 36;
  }
  zone(z) {
    const Z = this.G.stage.L.zones;
    let i = 0;
    while (i < Z.length - 1 && Z[i + 1][0] <= z) i++;
    const a = Z[i],
      n = Z[i + 1];
    if (!n) return a;
    const k = smooth(n[0] - 7, n[0] + 1, z);
    if (k <= 0) return a;
    return a.map((x, j) => (j === 1 ? x + angd(x, n[1]) * k : lerp(x, n[j], k)));
  }
  snap() {
    this.first = true;
  }
  get fwd() {
    return [Math.sin(this.yaw), 0, Math.cos(this.yaw)];
  }
  basis() {
    const s = Math.sin(this.yaw),
      c = Math.cos(this.yaw);
    return { f: [s, 0, c], r: [-c, 0, s] };
  }
  update(dt, I) {
    const G = this.G,
      h = G.hero,
      g = G.gfx,
      asp = g.cam.aspect,
      port = asp < 0.85;
    const key = G.stage.pathZ ? G.stage.pathZ(h.p) : h.p[2],
      Z = this.zone(key);
    let yaw = Z[1],
      pit = (Z[3] * Math.PI) / 180,
      dist = Z[4],
      fov = Z[5];
    const k = this.first ? 1 : 0,
      dm = (a, b, r) => (k ? b : damp(a, b, r, dt));
    let tgt = [h.p[0], h.p[1], h.p[2]],
      ah = 1.15;
    if (I) {
      this.off -= I.lookX;
      this.poff += I.lookY;
      if (Math.abs(I.lookX) + Math.abs(I.lookY) > 0.0004) this.idle = 0;
      I.lookX = I.lookY = 0;
    }
    this.idle += dt;
    if (this.idle > 1.1 && Math.hypot(h.vel[0], h.vel[2]) > 1) {
      this.off = damp(this.off, 0, 1.6, dt);
      this.poff = damp(this.poff, 0, 1.6, dt);
    }
    this.poff = clamp(this.poff, -0.35, 0.55);
    const B = G.bossE,
      live = G.foes.filter(e => !e.gone);
    let want = yaw,
      rate = 2.2;
    if (B && !B.gone && G.state !== 'scene') {
      const dx = B.p[0] - h.p[0],
        dz = B.p[2] - h.p[2],
        l = Math.hypot(dx, dz);
      if (l > 1.2) {
        const a = Math.atan2(dx, dz),
          e = angd(this.yaw, a);
        want = this.yaw + (Math.abs(e) > 0.22 ? e - Math.sign(e) * 0.22 : 0);
      } else want = this.yaw;
      rate = 2.4;
      const kk = clamp(l / 14);
      tgt = v.lerp(h.p, [B.p[0], h.p[1], B.p[2]], Math.min(0.3, 2.7 / Math.max(l, 0.1)));
      dist = (port ? 9.8 : 8.3) + kk * 3.4;
      const H = Math.max(0, B.m.h * B.a.scale - 4.9);
      dist += H * 1.5;
      pit = lerp(0.34, 0.43, kk) - H * 0.03;
      ah = lerp(1.6, 1.9, kk) + H * 0.35;
      fov = 52;
    } else if (G.arena && live.length) {
      let x = 0,
        z = 0;
      for (const e of live) {
        x += e.p[0];
        z += e.p[2];
      }
      x /= live.length;
      z /= live.length;
      const a = Math.atan2(x - h.p[0], z - h.p[2]),
        e = angd(this.yaw, a),
        dz = 0.75;
      want = this.yaw + (Math.abs(e) > dz ? e - Math.sign(e) * dz : 0);
      rate = 0.95;
      tgt = v.lerp(h.p, [x, h.p[1], z], 0.22);
      // as close as it can be while the nearest three stay in the picture
      const tn = Math.tan((g.cam.fov * Math.PI) / 360) * asp,
        F = this.fwd,
        need = live
          .map(e => {
            const ex = e.p[0] - tgt[0],
              ez = e.p[2] - tgt[2];
            return [Math.hypot(ex, ez), (Math.abs(ex * F[2] - ez * F[0]) + e.r + 0.35) / tn - (ex * F[0] + ez * F[2]) * 0.9];
          })
          .sort((a, b) => a[0] - b[0])
          .slice(0, 3);
      let w = 0;
      for (const n of need) w = Math.max(w, n[1] * 0.86);
      dist = clamp(w, port ? 6.6 : 6.4, port ? 9.7 : 9.2) / (port ? 1.02 : 1);
      pit = Math.min(pit, (port ? 0.4 : 0.345) + (dist - 6.7) * 0.018);
    } else if (G.arena) want = this.yaw;
    want += (B && !B.gone) || G.arena ? 0 : 0;
    this.base = k ? want : (this.base ?? want);
    this.base += angd(this.base, want) * (k ? 1 : 1 - Math.exp(-rate * dt));
    if (G.arena || (B && !B.gone)) {
      this.base += this.off;
      this.off = 0;
    }
    this.yaw = this.base + this.off;
    pit = clamp(pit + this.poff + (port ? 0.03 : 0), 0.06, 1.2);
    // with nothing to fight the lens keeps closer company with her
    const calm = I && !h.dead && !G.arena && !(B && !B.gone) && h.glide < 0.2 && !live.some(e => Math.hypot(e.p[0] - h.p[0], e.p[2] - h.p[2]) < 12.5);
    this.near = k ? (calm ? 1 : 0) : damp(this.near ?? 0, calm ? 1 : 0, calm ? 0.8 : 3.2, dt);
    dist *= 1 - this.near * lerp(0.3, 0.2, clamp((h.sp || 0) / 3));
    pit -= this.near * 0.035;
    ah += this.near * 0.1;
    if (port) dist *= G.arena && live.length ? 1.02 : 1.04;
    else if (!(B && !B.gone)) dist *= G.arena && live.length ? 1 : 0.94;
    const lead = h.glide > 0.5 ? 0.12 : 0.2;
    tgt[0] += h.vel[0] * lead;
    tgt[2] += h.vel[2] * lead;
    if (!h.gr) tgt[1] = lerp(tgt[1], h.p[1], 0.5);
    this.t[0] = dm(this.t[0], tgt[0], 6);
    this.t[2] = dm(this.t[2], tgt[2], 6);
    this.t[1] = dm(this.t[1], tgt[1], h.gr ? 5 : h.vel[1] < -9 ? 7 : 2.6);
    this.d = dm(this.d, dist * (h.reqT > 0 ? 0.92 : 1), 2.4);
    this.pit = dm(this.pit, pit, 3);
    this.f = dm(this.f, fov + (h.glide > 0.5 ? 5 : 0) + (h.st === 'dodge' ? 3 : 0), 4);
    this.ah = dm(this.ah ?? ah, ah, 3);
    const c = Math.cos(this.pit),
      a = [this.t[0], this.t[1] + this.ah, this.t[2]],
      fw = 1.5;
    let p = [a[0] - Math.sin(this.yaw) * c * this.d, a[1] + Math.sin(this.pit) * this.d, a[2] - Math.cos(this.yaw) * c * this.d],
      at = [a[0] + Math.sin(this.yaw) * fw, a[1] + (port ? -0.12 : 0.35), a[2] + Math.cos(this.yaw) * fw],
      fv = this.f;
    {
      // and when she has been standing a while and looks round, it comes to meet her
      const b = h.back,
        q0 = b && I && !this.over && this.idle > 2.5 ? smooth(3.9, 7.4, h.still) : 0;
      {
        const x = this.bq || 0,
          w = q0 >= x ? 2.8 : 8.5,
          n = Math.max(1, Math.ceil(dt / 0.017)),
          h_ = dt / n;
        let X = x,
          V = this.bqv || 0;
        for (let i = 0; i < n; i++) {
          V += (w * w * (q0 - X) - 2 * w * V) * h_;
          X += V * h_;
        }
        if (X < 0.0005 && q0 === 0) {
          X = 0;
          V = 0;
        }
        this.bq = clamp(X);
        this.bqv = V;
      }
      if (b && !b.th) {
        b.th = 0;
        for (const s_ of [b.s, -b.s]) {
          const y_ = this.yaw - s_ * 0.66,
            P_ = [h.p[0] - Math.sin(y_) * 2.6, h.p[1], h.p[2] - Math.cos(y_) * 2.6],
            Q_ = P_.slice();
          G.ground.push(Q_, 0.3);
          if (Math.hypot(Q_[0] - P_[0], Q_[2] - P_[2]) < 0.1) {
            b.th = -s_ * 0.66;
            if (Math.abs(b.r) >= 2.1) b.s = s_;
            break;
          }
        }
      }
      if (b) this.bth = b.th || 0;
      if (this.bq > 0.002) {
        const q = this.bq,
          y_ = this.yaw + (this.bth || 0) * q,
          D = port ? 2.55 : 2.35,
          e_ = 0.1,
          A_ = [h.p[0], h.p[1] + 1.36, h.p[2]],
          P_ = [A_[0] - Math.sin(y_) * Math.cos(e_) * D, A_[1] + Math.sin(e_) * D + 0.02, A_[2] - Math.cos(y_) * Math.cos(e_) * D],
          T_ = [A_[0], A_[1] - (port ? 0.06 : -0.02), A_[2]];
        p = v.lerp(p, P_, q);
        at = v.lerp(at, T_, q);
        fv = lerp(fv, port ? 50 : 42, q);
      }
    }
    if (this.over) {
      this.ow = Math.min(1, this.ow + dt / (this.over.tin ?? 0.001));
    } else this.ow = Math.max(0, this.ow - dt / (this.tout || 1));
    if (this.over?.v) this.over.p = v.add(this.over.p, v.mul(this.over.v, dt));
    if (this.over) this.last = this.over;
    if (this.ow > 0 && this.last) {
      const w = smooth(0, 1, this.ow),
        o = this.last;
      p = v.lerp(p, o.p, w);
      at = v.lerp(at, o.a, w);
      fv = lerp(fv, o.f, w);
    }
    const s = G.fx.shake * (G.opt.shake === false ? 0.25 : 1);
    if (s > 0) {
      const q = s * s * 0.16 + s * 0.03,
        T = G.time * 38;
      at = [at[0] + Math.sin(T * 1.1) * q, at[1] + Math.sin(T * 1.37 + 2) * q, at[2] + Math.cos(T * 0.93 + 1) * q];
      p = [p[0] + Math.sin(T * 0.9 + 4) * q * 0.5, p[1] + Math.cos(T * 1.2) * q * 0.5, p[2]];
    }
    let roll = 0;
    {
      const X = this.kx,
        V = this.kv,
        n = Math.max(1, Math.ceil(dt / 0.012)),
        h_ = dt / n,
        w = G.opt.shake === false ? 0.25 : 1;
      for (let s_ = 0; s_ < n; s_++) {
        for (let i = 0; i < 3; i++) {
          V[i] += (-430 * X[i] - 17 * V[i]) * h_;
          X[i] += V[i] * h_;
        }
        this.pv += (-260 * this.pz - 19 * this.pv) * h_;
        this.pz += this.pv * h_;
      }
      p = v.add(p, v.mul(X, w));
      at = v.add(at, v.mul(X, w * 0.35));
      fv += clamp(this.pz, -4, 4) * w;
      const r = this.basis().r;
      roll = clamp(v.dot(X, r) * 0.16, -0.05, 0.05) * w;
    }
    {
      // where the lens is focused, and how wide open: only in scenes and close looks, never while she fights
      const L = g.lens.value,
        sc = this.over && this.ow > 0.02,
        D = (x, y) => Math.hypot(x[0] - p[0], x[1] - p[1], x[2] - p[2]) * 1;
      let w = 0,
        d = L.x;
      if (sc) {
        w = (this.over.lens ?? 0.85) * smooth(0, 1, this.ow);
        d = this.over.title || !(B && G.state === 'scene') ? D([h.p[0], h.p[1] + 1.35, h.p[2]]) : D(at);
        if (this.over.at) d = D(this.over.at);
      } else if (this.bq > 0.02) {
        w = this.bq;
        d = D([h.p[0], h.p[1] + 1.4, h.p[2]]);
      }
      L.w = k ? w : damp(L.w, w, 6, dt);
      if (L.w < 0.01) L.w = 0;
      L.x = k || L.w < 0.05 ? d : damp(L.x, d, 5, dt);
      L.y = 0.28 + L.x * 0.1;
      L.z = 1.2 + L.x * 1.5;
    }
    this.p = p;
    this.a = at;
    const m = g.cam;
    m.position.set(...p);
    m.up.set(Math.cos(this.yaw) * -Math.sin(roll), Math.cos(roll), Math.sin(this.yaw) * Math.sin(roll));
    m.lookAt(...at);
    if (Math.abs((g.baseFov || 0) - fv) > 0.02 || k) g.fov(fv);
    this.first = false;
    G.au.ear = { p: h.p, r: this.basis().r };
  }
}
