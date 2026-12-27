// The score: looping stems that rise and fall with the fight, and a blade that plays in the current chord.
import { clamp, lerp } from './mathx.js';
const PC = { C: 0, 'C#': 1, Db: 1, D: 2, Eb: 3, 'D#': 3, E: 4, F: 5, 'F#': 6, Gb: 6, G: 7, 'G#': 8, Ab: 8, A: 9, Bb: 10, 'A#': 10, B: 11 };
const Q = {
  '': [0, 4, 7],
  m: [0, 3, 7],
  7: [0, 4, 7, 10],
  dim7: [0, 3, 6, 9],
  m7b5: [0, 3, 6, 10],
  '7b9': [0, 4, 7, 10],
  m7: [0, 3, 7, 10],
  '7sus': [0, 5, 7, 10],
  dim: [0, 3, 6],
};
export class AudioSys {
  constructor() {
    this.buf = {};
    this.load = {};
    this.meta = {};
    this.now = null;
    this.vol = { m: 0.8, s: 0.9 };
    this.inten = 0;
    this.ready = false;
    this.combo = 0;
    this.duckv = 1;
    this.reqOn = false;
  }
  init() {
    if (this.ctx) {
      this.resume();
      return;
    }
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return;
    try {
      if (navigator.audioSession) navigator.audioSession.type = 'playback';
    } catch (e) {}
    try {
      this.ctx = new C({ sampleRate: 44100, latencyHint: 'interactive' });
    } catch (e) {
      this.ctx = new C();
    }
    const c = this.ctx;
    this.master = c.createGain();
    const cp = c.createDynamicsCompressor();
    cp.threshold.value = -9;
    cp.ratio.value = 3.2;
    cp.attack.value = 0.004;
    cp.release.value = 0.18;
    cp.knee.value = 8;
    this.master.connect(cp);
    cp.connect(c.destination);
    this.mus = c.createGain();
    this.lp = c.createBiquadFilter();
    this.lp.type = 'lowpass';
    this.lp.frequency.value = 20000;
    this.lp.Q.value = 0.4;
    this.mus.connect(this.lp);
    this.lp.connect(this.master);
    this.over = c.createGain();
    this.over.connect(this.master);
    this.sfx = c.createGain();
    this.sfx.connect(this.master);
    this.amb = c.createGain();
    this.amb.connect(this.master);
    this.setVol();
    this.resume();
    for (const f of this.pending || []) f();
    this.pending = null;
  }
  resume() {
    if (this.ctx && this.ctx.state !== 'running') this.ctx.resume().catch(() => {});
  }
  setVol() {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    this.mus.gain.setTargetAtTime(this.vol.m * this.duckv, t, 0.15);
    this.over.gain.setTargetAtTime(this.vol.m, t, 0.1);
    this.sfx.gain.setTargetAtTime(this.vol.s, t, 0.05);
    this.amb.gain.setTargetAtTime(this.vol.s * 0.8, t, 0.2);
  }
  raw(n) {
    return (
      this.load[n] ||
      (this.load[n] = this.fetch('snd/' + n + '.mp3').catch(e => {
        delete this.load[n];
        throw e;
      }))
    );
  }
  async get(n) {
    if (this.buf[n]) return this.buf[n];
    const a = await this.raw(n);
    if (!this.ctx) await new Promise(r => (this.pending = this.pending || []).push(r));
    if (this.buf[n]) return this.buf[n];
    const b = await new Promise((ok, no) => {
      const p = this.ctx.decodeAudioData(a.slice(0), ok, no);
      if (p && p.then) p.then(ok, no);
    });
    this.buf[n] = b;
    return b;
  }
  drop(keep) {
    for (const k in this.buf) if (k !== 'sfx' && !keep.some(p => k.startsWith(p))) delete this.buf[k];
  }
  async sprite() {
    const b = await this.get('sfx');
    this.map = this.meta.sfx;
    const d = b.getChannelData(0),
      n = (b.sampleRate * 0.3) | 0;
    let k = 0;
    for (let i = 0; i < n; i++)
      if (Math.abs(d[i]) > 0.3) {
        k = i;
        break;
      }
    this.off = k / b.sampleRate - 0.1;
    if (Math.abs(this.off) > 0.12) this.off = 0;
    this.ready = true;
  }
  play(n, o = {}) {
    if (!this.ready || !this.map[n] || !this.ctx) return null;
    const c = this.ctx,
      [t, d] = this.map[n],
      s = c.createBufferSource(),
      g = c.createGain();
    s.buffer = this.buf.sfx;
    s.playbackRate.value = o.rate || 1;
    g.gain.value = o.vol ?? 1;
    let out = g;
    let pan = o.pan || 0;
    if (o.at && this.ear) {
      const dx = o.at[0] - this.ear.p[0],
        dy = o.at[1] - this.ear.p[1],
        dz = o.at[2] - this.ear.p[2],
        l = Math.hypot(dx, dy, dz);
      g.gain.value *= 1 / (1 + Math.pow(Math.max(0, l - 5) / 9, 1.6));
      pan = clamp((dx * this.ear.r[0] + dz * this.ear.r[2]) / (l + 3), -0.8, 0.8);
    }
    if (pan && c.createStereoPanner) {
      const p = c.createStereoPanner();
      p.pan.value = pan;
      g.connect(p);
      out = p;
    }
    s.connect(g);
    out.connect(o.bus || this.sfx);
    const w = c.currentTime + (o.delay || 0);
    s.start(w, Math.max(0, t + this.off - 0.002), o.dur ? Math.min(o.dur, d) : d);
    if (o.fade) {
      g.gain.setValueAtTime(g.gain.value, w + d * 0.5);
      g.gain.linearRampToValueAtTime(0, w + d);
    }
    return { s, g };
  }
  // ---- music
  async music(name, stems = ['a', 'b'], o = {}) {
    if (this.now && this.now.name === name) return;
    const tok = (this.tok = (this.tok || 0) + 1);
    const files = stems.map(s => (s ? name + '_' + s : name));
    const m = this.meta[name];
    try {
      await Promise.all(files.map(f => this.get(f)));
    } catch (e) {
      console.warn('music', e);
      return;
    }
    if (tok !== this.tok || !this.ctx) return;
    this.stop(o.fade ?? 1.4);
    const c = this.ctx,
      t = c.currentTime + 0.08,
      at = o.at || 0,
      T = { name, m, t0: t - at, g: [], s: [], stems };
    files.forEach((f, i) => {
      const s = c.createBufferSource(),
        g = c.createGain();
      s.buffer = this.buf[f];
      if (o.loop !== false) {
        s.loop = true;
        s.loopStart = m.pre;
        s.loopEnd = m.pre + m.len;
      }
      g.gain.value = 0;
      s.connect(g);
      g.connect(this.mus);
      s.start(t, o.loop === false ? 0 : m.pre + at);
      T.g.push(g);
      T.s.push(s);
    });
    this.now = T;
    this.levels(o.lv || (stems.length === 2 ? [1, 0] : stems.map(() => 1)), o.rise ?? 0.8);
  }
  levels(l, tc = 0.5) {
    if (!this.now) return;
    this.now.lv = l;
    const t = this.ctx.currentTime;
    l.forEach((v, i) => this.now.g[i] && this.now.g[i].gain.setTargetAtTime(v, t, tc));
  }
  intensity(x, tc = 0.55) {
    if (this.now && this.now.stems.length === 2 && this.now.stems[1] === 'b' && Math.abs((this.inten ?? 0) - x) > 0.01) {
      this.inten = x;
      this.levels([1 - 0.42 * x, x * 1.02], tc);
    }
  }
  stop(f = 1.2) {
    const n = this.now;
    if (!n) return;
    this.now = null;
    this.inten = 0;
    const t = this.ctx.currentTime;
    n.g.forEach(g => {
      g.gain.cancelScheduledValues(t);
      g.gain.setTargetAtTime(0, t, f / 4);
    });
    n.s.forEach(s => {
      try {
        s.stop(t + f * 1.4);
      } catch (e) {}
    });
  }
  duck(v, tc = 0.3) {
    this.duckv = v;
    if (this.ctx) this.mus.gain.setTargetAtTime(this.vol.m * v, this.ctx.currentTime, tc);
  }
  muffle(on, f = 420) {
    if (this.ctx) {
      this.lp.frequency.cancelScheduledValues(this.ctx.currentTime);
      this.lp.frequency.setTargetAtTime(on ? f : 20000, this.ctx.currentTime, on ? 0.1 : 0.25);
    }
  }
  async requiem(key, on) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    if (on) {
      this.reqOn = true;
      const b = await this.get('requiem_' + key[0]).catch(() => null);
      if (!b || !this.reqOn) return;
      const m = this.meta['requiem_' + key[0]];
      const s = this.ctx.createBufferSource(),
        g = this.ctx.createGain();
      s.buffer = b;
      s.loop = true;
      s.loopStart = m.pre;
      s.loopEnd = m.pre + m.len;
      g.gain.value = 0;
      g.gain.setTargetAtTime(1.05, this.ctx.currentTime, 0.05);
      s.connect(g);
      g.connect(this.over);
      s.start(this.ctx.currentTime + 0.02, m.pre);
      this.req = { s, g };
      this.duck(0.1, 0.08);
      this.muffle(true, 300);
    } else {
      this.reqOn = false;
      if (this.req) {
        this.req.g.gain.setTargetAtTime(0, t, 0.35);
        try {
          this.req.s.stop(t + 2);
        } catch (e) {}
        this.req = null;
      }
      this.duck(1, 0.5);
      this.muffle(false);
    }
  }
  async ambient(n) {
    if (this.an === n) return;
    this.an = n;
    if (this.as) {
      const o = this.as;
      o.g.gain.setTargetAtTime(0, this.ctx.currentTime, 0.6);
      try {
        o.s.stop(this.ctx.currentTime + 3);
      } catch (e) {}
      this.as = null;
    }
    if (!n) return;
    const b = await this.get(n).catch(() => null);
    if (!b || this.an !== n) return;
    const s = this.ctx.createBufferSource(),
      g = this.ctx.createGain();
    s.buffer = b;
    s.loop = true;
    s.loopStart = 0.4;
    s.loopEnd = b.duration - 0.45;
    g.gain.value = 0;
    g.gain.setTargetAtTime(0.55, this.ctx.currentTime, 1.2);
    s.connect(g);
    g.connect(this.amb);
    s.start(0, 0.4);
    this.as = { s, g };
  }
  /** the chord sounding right now, as pitch classes */
  chord() {
    const n = this.now;
    if (!n || !n.m.chords) return [2, 5, 9];
    const m = n.m,
      t = (((this.ctx.currentTime - n.t0) % m.len) + m.len) % m.len,
      b = (t * m.bpm) / 60;
    let c = m.chords[0][1];
    for (const [q, x] of m.chords) {
      if (q <= b + 0.12) c = x;
      else break;
    }
    const r = /^([A-G][#b]?)([^/]*)/.exec(c),
      root = PC[r[1]];
    return (Q[r[2]] || (r[2].includes('m') ? Q.m : Q[''])).map(x => (root + x) % 12);
  }
  beat() {
    const n = this.now;
    if (!n) return 0;
    return (Math.max(0, this.ctx.currentTime - n.t0) * n.m.bpm) / 60;
  }
  tone(step, lo = 57) {
    const c = this.chord(),
      out = [];
    for (let m = lo; m < lo + 40; m++) if (c.includes(m % 12)) out.push(m);
    return out[clamp(step, 0, out.length - 1)];
  }
  bow(step, vol = 0.6, lo = 57) {
    const m = this.tone(step, lo),
      b = clamp(50 + Math.round((m - 50) / 4) * 4, 50, 86);
    this.play('bow' + b, { rate: Math.pow(2, (m - b) / 12), vol });
  }
  box(step, vol = 0.5, lo = 74, delay = 0) {
    const m = this.tone(step, lo),
      b = clamp(62 + Math.round((m - 62) / 6) * 6, 62, 92);
    this.play('box' + b, { rate: Math.pow(2, (m - b) / 12), vol, delay });
  }
}
