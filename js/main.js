// Lullabane. The clock, the rules, the scenes.
import { THREE, Gfx, U, arrayTexture, surfaces, loadImg } from './gfx.js';
import { Actor, kitOf, dropKit } from './actor.js';
import { Surroundings } from './env.js';
import { v, clamp, lerp, damp, smooth, rnd, TAU, angd, pick } from './mathx.js';
import { FX, T } from './fx.js';
import { sheet } from './marks.js';
import { AudioSys } from './audio.js';
import { Input } from './input.js';
import { UI } from './ui.js';
import { Cam } from './cam.js';
import { Hero } from './hero.js';
import { Haz } from './haz.js';
import { Lights, KIND } from './foes.js';
import { BOSS } from './bosses.js';
import { Stage, LOOK } from './stage.js';
import { grains, worldU } from './level.js';
import { Loader } from './load.js';
import * as A from './heroanim.js';
import { MOVES, PROLOGUE, PAGES, LINES, AFTER, FINALE, LASTLINE, HINT } from './text.js';
const KEY = 'lullabane.v1';
/** who appears in each movement */
const CAST = {
  garden: ['wick', 'mourner', 'raven', 'topiarist'],
  house: ['wick', 'mourner', 'raven', 'dancer', 'governess'],
  choir: ['wick', 'mourner', 'raven', 'dancer', 'chorister', 'hush'],
};
const kitFiles = n => ['data/' + n + '.js', 'tex/' + n + '_col.webp', 'tex/' + n + '_nrm.webp'],
  placeFiles = n => ['data/' + n + '.js', ...['col', 'nx', 'ny', 'srf'].map(k => 'tex/' + n + '_' + k + '.webp')];
class Game {
  constructor() {
    this.save = { lv: 0, ck: -1, top: 0, voices: 0, pages: {}, notes: {}, hints: {}, done: false, opt: {} };
    try {
      const s = JSON.parse(localStorage.getItem(KEY));
      if (s && typeof s === 'object') Object.assign(this.save, s);
    } catch (e) {}
    this.opt = { m: 0.8, s: 0.9, q: -1, ease: 1, shake: true, hap: true, ...this.save.opt };
    this.state = 'load';
    this.time = 0;
    this.foes = [];
    this.queue = [];
    this.wind = [1, 0, -0.8];
    this.stepKind = 'step';
    this.maxTok = 2;
    this.ease = this.opt.ease;
    this.stopT = 0;
    this.sm = null;
    this.ferm = 0;
    this.reqK = 0;
    this.quietK = 0;
    this.pulse = 0;
    this.kits = {};
    this.ld = new Loader();
    this.arena = null;
    this.bossE = null;
    this.co = null;
    this.fd = { v: 1, t: 1, k: 3 };
    this.ui = new UI();
    this.au = new AudioSys();
    this.au.fetch = u => this.ld.bytes(u);
    this.au.vol = { m: this.opt.m, s: this.opt.s };
  }
  store() {
    this.save.opt = { ...this.opt };
    try {
      localStorage.setItem(KEY, JSON.stringify(this.save));
    } catch (e) {}
  }
  // ------------------------------------------------------------------ loading
  files(id) {
    return [...placeFiles(id), ...CAST[id].filter(n => !this.kits[n]).flatMap(kitFiles)];
  }
  /** one figure: its mesh and its skins */
  async kit(n) {
    if (this.kits[n]) return this.kits[n];
    const [d, c, r] = kitFiles(n),
      max = this.gfx.q > 0 ? 2048 : 512,
      [[m, b], tc, tn] = await Promise.all([this.ld.module(d), this.img(c, true, max), this.img(r, false, max)]);
    return (this.kits[n] = kitOf(m, b, tc, tn));
  }
  async boot() {
    const ui = this.ui,
      first = MOVES[Math.min(this.save.lv, 2)].id,
      base = [...kitFiles('hero'), 'tex/fx.webp', 'tex/fine.webp', 'snd/score.json', ...this.files(first)];
    const tick = setInterval(() => ui.progress(this.ld.progress(base) * 0.94), 80);
    try {
      for (const n of ['title_m', 'sfx']) this.au.raw(n).catch(() => {});
      const c = document.getElementById('c');
      this.gfx = new Gfx(c);
      c.addEventListener('webglcontextlost', e => {
        e.preventDefault();
        this.lost();
      });
      this.P = this.gfx.P;
      this.setQ();
      const L = this.ld,
        img = async (u, s, max) => {
          const b = await L.image(u),
            t = await arrayTexture(b, s, 4, max);
          URL.revokeObjectURL(b.url);
          return t;
        };
      this.img = img;
      this.env = new Surroundings(this.gfx);
      const early = this.stageFiles(first),
        [hk, sc, fxt] = await Promise.all([
          this.kit('hero'),
          L.bytes('snd/score.json').then(b => JSON.parse(new TextDecoder().decode(b))),
          L.image('tex/fx.webp')
            .then(loadImg)
            .then(i => sheet(i, this.gfx.q < 1)),
          L.image('tex/fine.webp').then(grains),
        ]);
      this.au.meta = sc;
      this.fx = new FX(this.gfx, fxt);
      this.fx.snd = (n, o) => this.au.play(n, o);
      this.haz = new Haz(this);
      this.lights = new Lights(this, 90);
      this.cam = new Cam(this);
      this.ground = { height: () => 0, push() {}, hit: null };
      this.hero = new Hero(this, hk);
      this.hero.voices = this.save.voices;
      this.in = new Input(c, ui);
      for (const b of document.querySelectorAll('[data-b]')) this.in.bindButton(b, b.dataset.b);
      for (const i of [1, 2, 3]) {
        const p = new Image();
        p.src = `img/plate${i}.webp`;
        (this.pre = this.pre || []).push(p);
      }
      await this.stageLoad(first, early);
      clearInterval(tick);
      ui.progress(1);
      this.warm();
      this.title(true);
      const w = MOVES[Math.min(this.save.lv, 2)].music;
      setTimeout(() => {
        for (const n of ['s', 'b', 'c']
          .slice(0, this.save.voices)
          .map(x => 'title_' + x)
          .concat(w + '_a', w + '_b'))
          this.au.raw(n).catch(() => {});
      }, 1200);
    } catch (e) {
      clearInterval(tick);
      console.error(e);
      document.getElementById('lmsg').textContent = !this.gfx
        ? 'This needs WebGL 2, which this browser has switched off.'
        : 'Something did not arrive. Reload to try again.';
    }
  }
  /** the system took the graphics memory back, as phones do after a long pause: start over from the last candle */
  lost() {
    this.hold = true;
    this.au.ctx?.suspend?.();
    const ui = this.ui;
    ui.closePanel();
    ui.hud(false);
    ui.show('title', false);
    ui.show('load');
    ui.progress(1);
    document.getElementById('lmsg').textContent = 'The candles went out. Tap to light them again.';
    addEventListener('pointerup', () => location.reload(), { once: true });
  }
  /** draw once with everything visible, so that nothing compiles in the middle of a fight */
  warm() {
    const h = this.haz;
    h.thorn([0, -90, 0], 0.1, 0.1);
    this.cam.update(0.016, null);
    this.gfx.lens.value.w = 0.02;
    this.gfx.render(new THREE.Vector3(...this.hero.p), true);
    h.clear();
  }
  /** behind the curtain: compile every shader and upload every mesh, so that nothing stutters later on */
  async ready() {
    const g = this.gfx,
      S = this.stage,
      keep = [],
      nr = S.chunks.filter(m => m.userData.near),
      cast = CAST[S.id].map(n => {
        const a = new Actor(this.kits[n]);
        a.pos = v.add(this.hero.p, [0, 0, 3]);
        a.place();
        a.sk.fk();
        a.sk.upload();
        g.scene.add(a.mesh);
        return a;
      });
    this.cam.first = true;
    this.cam.update(0.016, null);
    g.scene.traverse(o => {
      keep.push([o, o.visible, o.frustumCulled]);
      o.visible = true;
      o.frustumCulled = false;
    });
    const all = async near => {
      for (const m of nr) m.material = near ? m.userData.near : m.userData.far;
      if (g.r.compileAsync) await Promise.race([g.r.compileAsync(g.scene, g.cam), new Promise(r => setTimeout(r, 6000))]);
    };
    try {
      await all(true);
      if (this.stage === S) await all(false);
      if (this.stage === S) {
        g.shadowPass(new THREE.Vector3(...this.hero.p));
        const t = g.bl[Math.min(2, g.bl.length - 1)];
        for (const near of [true, false]) {
          for (const m of nr) m.material = near ? m.userData.near : m.userData.far;
          g.r.setRenderTarget(t);
          g.r.render(g.scene, g.cam);
        }
      }
    } catch (e) {
      console.warn('warm', e);
    }
    for (const [o, v, f] of keep) {
      o.visible = v;
      o.frustumCulled = f;
    }
    for (const a of cast) {
      g.scene.remove(a.mesh);
      a.sk.tex.dispose();
    }
    g.r.setRenderTarget(null);
    this.env.reset(S, S.L.spawn);
  }
  /** a place: its shape, and its surfaces unpacked into two stacks */
  async stageFiles(id) {
    const [d, ...t] = placeFiles(id),
      L = this.ld,
      mod = L.module(d),
      im = t.map(u => L.image(u));
    const [[meta, data]] = await Promise.all([mod, ...im, ...CAST[id].map(k => this.kit(k))]),
      src = await Promise.all(im),
      tex = await surfaces(src, meta.layers.length, 4, this.gfx.tier.tex);
    for (const s of src) URL.revokeObjectURL(s.url);
    return [[meta, data], ...tex];
  }
  async stageLoad(id, early) {
    if (this.stage?.id === id && !this.stage.dirty) return;
    const [[L, data], tc, tn] = await (early || this.stageFiles(id));
    this.clear();
    if (this.stage) {
      this.stage.dispose();
      this.stage = null;
    }
    for (const k in this.kits)
      if (k !== 'hero' && !CAST[id].includes(k)) {
        dropKit(this.kits[k]);
        delete this.kits[k];
      }
    this.stage = new Stage(this, id, L, data, [tc, tn]);
    await this.ready();
  }
  clear() {
    for (const e of this.foes) e.dispose();
    this.foes = [];
    this.queue = [];
    this.falling = false;
    this.haz.clear();
    this.arena = null;
    this.bossE = null;
    this.boss = null;
    this.ui.boss(null);
    this.ferm = 0;
    this.sm = null;
    this.stopT = 0;
    this.quietK = 0;
    this.quietOn = false;
    this.fx.dec.length = 0;
    this.fx.mk.clear();
    if (this.hero) {
      if (this.hero.reqT > 0) {
        this.hero.reqT = 0;
        this.requiem(false);
      }
    }
  }
  setQ() {
    const m = /Mobi|Android|iPhone|iPad/.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && /Mac/.test(navigator.userAgent));
    this.gfx.setQuality(this.opt.q >= 0 ? this.opt.q : m ? 1 : 2);
    worldU.uDeep.value = this.gfx.q > 0 ? 1 : 0;
  }
  // ------------------------------------------------------------------ title
  title(first) {
    const ui = this.ui;
    this.state = 'title';
    this.co = null;
    ui.hud(false);
    this.in.on = false;
    const S = this.stage,
      s = S.L.spawn;
    this.clear();
    S.begin(-1);
    const h = this.hero;
    h.reset([s[0], this.ground.height(s[0], s[2], s[1] + 1, 1), s[2]], 0);
    h.fight = 0;
    this.poseTitle();
    if (first && this.gfx.q === 1 && this.gfx.scale === 1) {
      this.gfx.scale = 1.32; // she is close to the lens here: begin as sharp as it may get. adapt() takes it back where that is too much
      this.gfx.resize(true);
    }
    document.body.classList.add('attitle');
    ui.show('load', false);
    ui.show('title');
    this.fade(1, 0, 1.2);
    this.cam.over = this.shotTitle();
    this.cam.ow = 1;
    this.cam.snap();
    this.P.bars.value = 0;
    if (this.au.ctx) this.titleMusic();
    document.getElementById('go').textContent = (matchMedia('(pointer:coarse)').matches ? 'Touch' : 'Click') + ' anywhere for the music';
    ui.show('go', !this.au.ctx);
    this.mainMenu();
  }
  /** she waits by the way in, side on against the moon, her eyes on the garden; she never looks round at us */
  poseTitle() {
    const h = this.hero,
      t0 = this.time;
    h.p[0] -= 0.1;
    h.yaw = 1.75;
    h.st = 'scene';
    h.scenePose = () => {
      const t = this.time - t0,
        a = h.yaw + 0.06 * Math.sin(t * 0.23);
      h.look_ = this.state === 'title' ? [h.p[0] + Math.sin(a) * 6, h.p[1] + 1.38 + 0.12 * Math.sin(t * 0.17), h.p[2] + Math.cos(a) * 6] : null;
      return A.vigil(this.time, 0);
    };
    h.pose = A.vigil(this.time, 0);
  }
  shotTitle() {
    // the moon behind her head, the gate behind the moon
    const h = this.hero.p,
      A_ = this.gfx.cam.aspect,
      port = A_ < 0.85,
      m = this.stage.id === 'garden' ? -0.108 : 0,
      d = 1.5,
      p = [h[0] + (port ? 0.045 : 0.06) - Math.sin(m) * d, h[1] + (port ? 1.02 : 1.09), h[2] - Math.cos(m) * d],
      k = m + (port ? -0.033 : 0.32),
      e = port ? 0.167 : 0.115;
    return { p, a: [p[0] + Math.sin(k) * 5, p[1] + Math.tan(e) * 5, p[2] + Math.cos(k) * 5], f: port ? 48 : 46, tin: 0.001, title: true, lens: 0.55 };
  }
  titleMusic() {
    const n = this.save.voices,
      st = ['m', ...(n > 0 ? ['s'] : []), ...(n > 1 ? ['b'] : []), ...(n > 2 ? ['c'] : [])];
    this.au.ambient(this.stage.look.amb);
    this.au.music('title', st, { rise: 1.5, lv: st.map(() => 1) });
  }
  mainMenu() {
    const s = this.save,
      ui = this.ui,
      m = [];
    const begun = s.lv > 0 || s.ck >= 0;
    if (begun) m.push(['Continue', () => this.play(s.lv, s.ck), MOVES[s.lv].t]);
    m.push([
      begun ? 'Begin again' : 'Begin',
      () => {
        s.lv = 0;
        s.ck = -1;
        s.voices = s.done ? 3 : 0;
        this.hero.voices = s.voices;
        this.hero.req = 0;
        this.store();
        this.play(0, -1, true);
      },
    ]);
    if (s.top > 0) m.push(['Movements', () => this.pickMove()]);
    m.push(['The score', () => this.score()], ['Settings', () => this.settings()]);
    ui.menu(m);
  }
  credits(back) {
    this.ui.panel('Credits', p => {
      this.ui.credits(p);
      this.ui.button(p, 'Back', back, 'back');
    });
  }
  /** a seat in the hall: every piece on its own, and how much of the fight to let in */
  score() {
    const ui = this.ui,
      au = this.au,
      two = ['a', 'b'],
      L = [
        ['title', 'The Music Box', 'Title', ['m', 's', 'b', 'c']],
        ['garden', 'The Weeping Garden', 'First Movement', two],
        ['boss1', 'The Topiarist', 'First Movement', ['']],
        ['house', 'The House Unwound', 'Second Movement', two],
        ['boss2', 'The Governess', 'Second Movement', ['']],
        ['choir', 'The Drowned Choir', 'Third Movement', two],
        ['boss3', 'Mother Hush', 'Third Movement', ['']],
        ['requiem_D', 'Requiem', 'When the key is wound', ['']],
        ['ending', 'Goodnight, Wren', 'Finale', ['']],
      ];
    let on = null,
      k = 0;
    au.init();
    ui.panel('The score', p => {
      const B = L.map(([n, t, s, st]) =>
        ui.button(
          p,
          t,
          async b => {
            const was = on === n;
            on = was ? null : n;
            B.forEach(x => x.setAttribute('aria-pressed', x === b && !was));
            mix.style.visibility = !was && st === two ? 'visible' : 'hidden';
            if (was) {
              au.stop(1.2);
              return;
            }
            b.classList.add('wait');
            await au
              .music(n, st, { lv: st === two ? [1 - 0.42 * k, k * 1.02] : st.map(() => 1), rise: 0.35, fade: 0.9, loop: n !== 'ending' })
              .catch(() => {});
            b.classList.remove('wait');
          },
          'piece',
          s,
        ),
      );
      const mix = ui.range(p, 'Fight', 'v-f', 0, x => {
        k = x;
        if (au.now?.stems.length === 2) au.levels([1 - 0.42 * k, k * 1.02], 0.12);
      });
      mix.classList.add('mix');
      mix.style.visibility = 'hidden';
      ui.button(
        p,
        'Back',
        () => {
          ui.closePanel();
          if (this.state === 'title' && au.now?.name !== 'title') {
            au.stop(1.2);
            this.titleMusic();
          }
        },
        'back',
      );
    });
  }
  pickMove() {
    const ui = this.ui,
      s = this.save;
    ui.panel('Movements', p => {
      MOVES.forEach((m, i) => {
        const ok = i <= s.top,
          n = s.notes[m.id],
          g = (s.pages[m.id] || []).length;
        const b = ui.button(
          p,
          ok ? m.t : 'Not yet heard',
          () => {
            ui.closePanel();
            s.lv = i;
            s.ck = -1;
            s.voices = this.hero.voices = Math.max(i, s.done ? 3 : i);
            this.store();
            this.play(i, -1, i === 0);
          },
          'mv',
          m.n + (ok && n ? ' · ' + n[0] + ' of ' + n[1] + ' notes' : '') + (ok && g ? ' · ' + g + ' of 3 pages' : ''),
        );
        b.disabled = !ok;
      });
      ui.button(p, 'Back', () => ui.closePanel(), 'back');
    });
  }
  settings(back) {
    const ui = this.ui,
      o = this.opt;
    ui.panel('Settings', p => {
      ui.range(p, 'Music', 'v-m', o.m, x => {
        o.m = this.au.vol.m = x;
        this.au.setVol();
        this.store();
      });
      ui.range(p, 'Sounds', 'v-s', o.s, x => {
        o.s = this.au.vol.s = x;
        this.au.setVol();
        this.store();
        this.au.box(3, 0.4);
      });
      ui.choice(
        p,
        'Nightmare',
        [
          [0.5, 'Gentle'],
          [1, 'Faithful'],
          [1.5, 'Cruel'],
        ],
        o.ease,
        x => {
          o.ease = this.ease = x;
          this.store();
        },
      );
      ui.choice(
        p,
        'Picture',
        [
          [-1, 'Auto'],
          [0, 'Light'],
          [1, 'Fine'],
          [2, 'Finest'],
        ],
        o.q,
        x => {
          o.q = x;
          this.gfx.scale = 1;
          this.gfx.eco = 0;
          this.setQ();
          this.store();
        },
      );
      ui.choice(
        p,
        'Camera shake',
        [
          [true, 'On'],
          [false, 'Less'],
        ],
        o.shake,
        x => {
          o.shake = x;
          this.store();
        },
      );
      if (document.fullscreenEnabled && document.documentElement.requestFullscreen)
        ui.choice(
          p,
          'Full screen',
          [
            [true, 'On'],
            [false, 'Off'],
          ],
          !!document.fullscreenElement,
          x => {
            (x ? document.documentElement.requestFullscreen({ navigationUI: 'hide' }) : document.exitFullscreen()).catch(() => {});
          },
        );
      if (navigator.vibrate)
        ui.choice(
          p,
          'Vibration',
          [
            [true, 'On'],
            [false, 'Off'],
          ],
          o.hap,
          x => {
            o.hap = x;
            this.store();
            this.haptic(20);
          },
        );
      this.controls(p);
      ui.button(p, 'Credits', () => this.credits(() => this.settings(back)));
      ui.button(
        p,
        'Back',
        () => {
          back ? back() : ui.closePanel();
        },
        'back',
      );
    });
  }
  controls(p) {
    const d = document.createElement('div');
    d.className = 'keys';
    const t = document.body.classList.contains('touch');
    d.innerHTML = t
      ? '<p>Left side: walk. Right side: turn the view.</p><p>Hold jump in the air to open your wings.</p>'
      : [
          ['W A S D', 'Walk'],
          ['Click or J', 'Cut'],
          ['Space', 'Jump, jump again, hold to glide'],
          ['Shift', 'Dodge'],
          ['K or right click', 'Moths'],
          ['Q', 'Requiem'],
          ['Middle drag', 'Turn the view'],
          ['Esc', 'Pause'],
        ]
          .map(([a, b]) => `<p><kbd>${a}</kbd><span>${b}</span></p>`)
          .join('');
    p.append(d);
  }
  pause() {
    if (this.state !== 'play') return;
    this.state = 'pause';
    this.ui.show('area', false);
    this.in.on = false;
    this.au.muffle(true, 500);
    this.au.duck(0.55);
    this.pauseMenu();
  }
  pauseMenu() {
    const ui = this.ui,
      S = this.stage,
      s = this.save;
    ui.panel('Rest', p => {
      const m = MOVES[s.lv],
        i = document.createElement('p');
      i.className = 'stat';
      i.textContent = m.t + ' · ' + S.got + ' of ' + S.total + ' notes · ' + (s.pages[m.id] || []).length + ' of ' + S.pages.length + ' pages';
      p.append(i);
      ui.button(p, 'Go on', () => this.resume());
      ui.button(p, 'From the last candle', () => {
        ui.closePanel();
        this.au.muffle(false);
        this.au.duck(1);
        this.retry();
      });
      ui.button(p, 'Settings', () => this.settings(() => this.pauseMenu()));
      ui.button(
        p,
        'Leave',
        () => {
          ui.closePanel();
          this.au.muffle(false);
          this.au.duck(1);
          this.fade(0, 1, 0.4);
          setTimeout(() => this.title(), 450);
        },
        'back',
      );
    });
  }
  resume() {
    this.ui.closePanel();
    this.state = 'play';
    this.in.on = true;
    this.in.clear();
    this.au.muffle(false);
    this.au.duck(1);
    this.last = performance.now();
  }
  // ------------------------------------------------------------------ playing
  async play(i, ck = -1, fresh) {
    if (this.busy) return;
    this.busy = true;
    const ui = this.ui,
      m = MOVES[i];
    ui.closePanel();
    ui.show('title', false);
    document.body.classList.remove('attitle');
    this.fade(this.fd.v, 1, 0.5);
    this.state = 'wait';
    this.au.stop(1.6);
    await new Promise(r => setTimeout(r, 560));
    const list = [...this.files(m.id), 'snd/' + m.music + '_a.mp3', 'snd/' + m.music + '_b.mp3'];
    let tick = 0;
    const need = this.stage?.id !== m.id;
    if (need || !this.au.buf[m.music + '_a']) {
      ui.show('load');
      document.getElementById('lmsg').textContent = m.n + '. ' + m.t;
      tick = setInterval(() => ui.progress(need ? this.ld.progress(list) : this.ld.progress(list.slice(3))), 80);
    }
    try {
      this.au.drop([m.music, 'amb']);
      if (need) for (const f of this.files(m.id)) this.ld.done[f] = 0;
      await Promise.all([this.stageLoad(m.id), this.au.ctx ? Promise.all([this.au.get(m.music + '_a'), this.au.get(m.music + '_b')]) : 0]);
    } catch (e) {
      console.error(e);
      document.getElementById('lmsg').textContent = 'Something did not arrive. Reload to try again.';
      clearInterval(tick);
      this.busy = false;
      return;
    }
    clearInterval(tick);
    ui.show('load', false);
    const s = this.save;
    s.lv = i;
    s.ck = ck;
    s.top = Math.max(s.top, i);
    this.store();
    this.clear();
    this.stage.bossDone = false;
    this.stage.seen = {};
    this.hero.voices = s.voices;
    this.stage.begin(ck);
    ui.notes(this.stage.got);
    this.cam.over = null;
    this.cam.ow = 0;
    this.cam.snap();
    this.key = m.key;
    this.busy = false;
    this.au.ambient(this.stage.look.amb);
    this.preload(m);
    ui.hp(this.hero.hp, this.hero.max);
    ui.req(this.hero.req);
    ui.reqReady(this.hero.req >= 100);
    ui.moths(5);
    ui.combo(0);
    if (ck < 0) this.scene(this.arrive(i, fresh));
    else {
      this.au.music(m.music);
      this.begin();
      this.fade(1, 0, 0.8);
      ui.area(m.n, m.t);
    }
  }
  preload(m) {
    const a = this.au;
    for (const n of [
      m.boss,
      'requiem_' + m.key,
      ...(m.id === 'choir' ? ['requiem_D', 'ending'] : m.id === 'house' ? ['title_m', 'title_s', 'title_b'] : ['title_m', 'title_s']),
    ])
      a.raw(n).catch(() => {});
    a.get('requiem_' + m.key).catch(() => {});
    const nx = MOVES[MOVES.indexOf(m) + 1];
    this.nx = nx;
  }
  begin() {
    this.state = 'play';
    this.in.on = true;
    this.in.clear();
    this.ui.hud(true);
    this.ui.show('skip', false);
    this.P.bars.value > 0 && (this.barT = 0);
    this.cam.over = null;
    this.co = null;
  }
  /** from the last candle */
  retry() {
    const S = this.stage,
      h = this.hero,
      q = h.req;
    this.clear();
    S.bossDone = false;
    S.begin(S.ck);
    h.req = q;
    this.ui.hp(h.hp, h.max);
    this.ui.req(h.req);
    this.ui.reqReady(h.req >= 100);
    this.ui.combo(0);
    this.cam.over = null;
    this.cam.ow = 0;
    this.cam.snap();
    this.fade(1, 0, 0.9);
    this.au.music(MOVES[this.save.lv].music);
    this.begin();
  }
  checkpoint(i) {
    this.save.ck = i;
    this.save.notes[this.stage.id] = [Math.max(this.stage.got, this.save.notes[this.stage.id]?.[0] || 0), this.stage.total];
    this.store();
    this.ui.tag('remembered', 'soft');
  }
  page(id, i) {
    const s = this.save,
      l = (s.pages[id] = s.pages[id] || []);
    if (!l.includes(i)) l.push(i);
    this.store();
    this.scene(this.readPage(PAGES[id][i]));
  }
  *readPage(t) {
    this.au.play('page', { vol: 0.9 });
    this.au.duck(0.6);
    yield* this.tell(t, { page: true });
    this.au.duck(1);
    this.fx.pages(this.hero.p, 8);
    this.hero.heal(2);
    this.begin();
  }
  // ------------------------------------------------------------------ scenes are generators too
  scene(g) {
    this.state = 'scene';
    this.in.on = false;
    this.in.x = this.in.y = 0;
    this.ui.show('touch', false);
    this.co = g;
    this.co.next();
  }
  *sec(s, f) {
    let t = 0;
    while (t < s) {
      const dt = yield;
      t += dt;
      if (f) f(Math.min(1, t / s), dt);
    }
  }
  *tell(t, o) {
    let ok = false;
    this.ui.story(t, o).then(() => (ok = true));
    while (!ok) yield;
    yield* this.sec(0.18);
  }
  *pro(p) {
    let ok = false;
    p.then(
      () => (ok = true),
      () => (ok = true),
    );
    while (!ok) yield;
  }
  fade(a, b, s) {
    this.fd = { v: a, t: b, k: 1 / s };
    this.P.fade.value = a;
  }
  *arrive(i, fresh) {
    const h = this.hero,
      S = this.stage,
      m = MOVES[i],
      ui = this.ui,
      c = this.cam,
      s = S.L.spawn,
      ar = S.L.arrive || {},
      y0 = this.ground.height(s[0], s[2], s[1] + 1, 1);
    ui.hud(false);
    this.barT = 1;
    this.P.bars.value = 1;
    this.fade(1, 1, 1);
    if (fresh) {
      ui.show('skip');
      this.skip = false;
      this.au.play('start', { vol: 0.7 });
      for (let k = 0; k < PROLOGUE.length; k++) {
        if (this.skip) break;
        yield* this.tell(PROLOGUE[k], { plate: k + 1 });
      }
      ui.plate(0);
      ui.show('skip', false);
      yield* this.sec(0.5);
    }
    this.au.music(m.music, ['a', 'b'], { rise: 1.8 });
    h.st = 'scene';
    h.scenePose = () => A.GLIDE;
    h.sceneWing = 1;
    h.pose = A.GLIDE;
    const H = ar.h ?? 15,
      dz = ar.dz ?? 6,
      from = [s[0] + (ar.dx || 0), y0 + H, s[2] + dz];
    h.p = from.slice();
    h.yaw = s[3] || 0;
    h.C.first = true;
    const cp = ar.cam || [s[0] + 1.3, y0 + 0.55, s[2] - 4.7];
    const sh = (c.over = { p: cp, a: h.p.slice(), f: ar.f || 48, tin: 0.001 });
    c.ow = 1;
    this.fade(1, 0, 1.6);
    let fl = 0;
    const D = ar.t || 5.2;
    ui.area(m.n, m.t);
    yield* this.sec(D, (k, dt) => {
      const e = 1 - Math.pow(1 - k, 1.7);
      h.p = [lerp(from[0], s[0], e), lerp(from[1], y0, e), lerp(from[2], s[2], e)];
      h.vel = [0, -3, -1];
      sh.p = [cp[0], cp[1] + (h.p[1] - y0) * (ar.rise ?? 0.78), cp[2]];
      sh.a = [h.p[0], h.p[1] + 1.0, h.p[2]];
      fl -= dt;
      if (fl < 0) {
        fl = 1.05;
        this.au.play('wings', { vol: 0.6 });
      }
      if (k > 0.93) {
        h.sceneWing = (1 - k) / 0.07;
        h.scenePose = () => A.LAND;
      }
      if (Math.random() < dt * 16)
        this.fx.add({
          ty: T.PETAL,
          p: v.add(h.p, [rnd(-1, 1), rnd(0, 2), rnd(-1, 1)]),
          v: [rnd(-0.5, 0.5), -0.5, rnd(-0.5, 0.5)],
          l: 2,
          s: 0.07,
          c: [1.2, 0.05, 0.08],
          sw: 5,
        });
    });
    h.sceneWing = 0;
    h.p = [s[0], y0, s[2]];
    h.vel = [0, 0, 0];
    this.au.play('land', { vol: 0.7 });
    this.fx.puff(h.p, 12, 1.2);
    this.fx.petals(h.p, 14, 0.8);
    h.scenePose = () => A.LAND;
    yield* this.sec(0.55);
    h.scenePose = t => A.idle(t);
    yield* this.sec(0.45);
    h.st = 'move';
    h.scenePose = null;
    c.over = null;
    c.tout = 1.5;
    yield* this.sec(0.7);
    this.barT = 0;
    S.tell(i === 0 ? 'start' : m.id);
    this.begin();
    if (i === 0) this.later(1.6, () => S.hint('move', 7));
  }
  *bossScene(B) {
    const c = this.cam,
      h = this.hero,
      ui = this.ui,
      K = B.kind,
      m = MOVES[this.save.lv];
    ui.show('hint', false);
    ui.show('hud', false);
    this.barT = 1;
    this.haz.clear();
    this.au.stop(1.2);
    h.st = 'move';
    h.cut = null;
    const E = new BOSS[K](this, K, B.x, B.z + (B.dz ?? 4), { y: B.y });
    E.yaw = Math.PI;
    this.bossE = E;
    this.foes.push(E);
    E.a.u.uDis.value = 1;
    E.hold = true;
    const hh = E.m.h * E.a.scale;
    const sh = (c.over = { p: [B.x + 3.4, B.y + 1.1, B.z - 5.2], a: [B.x, B.y + hh * 0.4, B.z + 4], f: 50, tin: 0.9 });
    this.walls = [...this.stage.wall(B.in_, [B.x, B.z], B.iw)];
    this.au.play('thorns', { vol: 0.7 });
    yield* this.sec(1.0);
    E.hold = false;
    this.au.play('boss_in', { vol: 1 });
    this.au.music(m.boss, [''], { rise: 0.12, fade: 0.5 });
    this.fx.shake = 0.8;
    const p0 = sh.p.slice();
    yield* this.sec(1.3, k => {
      sh.p = [p0[0] - k * 1.6, p0[1] + k * 0.5, p0[2] - k * 0.8];
      sh.a = [B.x, B.y + lerp(hh * 0.4, hh * 0.62, smooth(0, 1, k)), B.z + 4];
    });
    ui.bossTitle(E.name, E.sub);
    this.au.play('roar', { vol: 0.8, rate: K === 'topiarist' ? 1 : K === 'governess' ? 1.5 : 0.8 });
    this.fx.shake = 0.7;
    E.act = 'rage';
    E.at = 0;
    yield* this.sec(2.1, k => {
      sh.p = [p0[0] - 1.6 - k * 0.8, p0[1] + 0.5 + k * 0.5, p0[2] - 0.8 - k * 1.6];
    });
    E.act = '';
    this.barT = 0;
    c.over = null;
    c.tout = 1.1;
    ui.boss(E.name, E.sub);
    this.stage.once('b' + K, () => this.later(1.2, () => ui.say(...LINES[m.boss])));
    if (K === 'hush') this.key = 'D';
    this.begin();
    if (K === 'topiarist') this.later(2, () => this.stage.hint('ring', 6));
  }
  onBossDown(E) {
    const h = this.hero;
    if (h.reqT > 0) {
      h.reqT = 0;
      h.req = 0;
      this.requiem(false);
    }
    for (const e of this.foes) if (e !== E && !e.gone) e.die([0, 0, 1]);
    this.quiet(false);
    this.slowmo(0.18, 1.7);
    this.au.stop(2.4);
    this.au.play('hitbig', { vol: 1 });
    this.au.play('boss_in', { vol: 0.7, rate: 0.7 });
    this.P.flash.value = 0.35;
    this.ui.boss(null);
    this.ui.combo(0);
    this.stage.bossDone = true;
    h.inv = 99;
    this.scene(this.bossDown(E));
  }
  *bossDown(E) {
    const h = this.hero,
      c = this.cam,
      i = this.save.lv,
      m = MOVES[i],
      s = this.save;
    this.ui.hud(false);
    this.barT = 1;
    h.st = 'move';
    h.cut = null;
    const o = [E.p[0], E.p[1] + 1.6, E.p[2]],
      d = v.norm([h.p[0] - E.p[0], 0, h.p[2] - E.p[2]]),
      sd = [d[2], 0, -d[0]];
    const sh = (c.over = {
      p: v.add(v.add(E.p, v.mul(d, 7.5)), v.add(v.mul(sd, 3.4), [0, 1.7, 0])),
      a: [E.p[0], E.p[1] + E.m.h * 0.45, E.p[2]],
      f: 48,
      tin: 0.5,
    });
    yield* this.sec(3.6, k => {
      sh.p[1] += 0.002;
      sh.a[1] = E.p[1] + E.m.h * lerp(0.45, 0.3, k);
    });
    this.bossE = null;
    if (this.walls)
      for (const w of this.walls) {
        w.sink = 1.4;
        w.l = w.t + 1.4;
      }
    if (i === 2) {
      yield* this.ending(E);
      return;
    }
    const g = this.fx.add({ ty: T.GLOW, p: o, l: 999, s: 0.9, c: [1.6, 1.2, 0.6] }),
      n = this.fx.add({ ty: T.NOTE, p: o, l: 999, s: 0.42, c: [3, 2.3, 1.1] }),
      L = this.fx.light(o, [1, 0.75, 0.4], 3, 9);
    this.au.play('req_ready', { vol: 0.7 });
    const VS = ['m', 's', 'b', 'c'].slice(0, i + 2);
    this.au.music('title', VS, { lv: VS.map((_, k) => (k <= i ? 1 : 0)), rise: 0.7, at: 13.3 });
    const q0 = o.slice();
    c.over = null;
    c.tout = 1.6;
    yield* this.sec(2.4, (k, dt) => {
      const e = smooth(0.25, 1, k),
        t = h.mid,
        p = [lerp(q0[0], t[0], e) + Math.sin(k * 9) * (1 - e) * 0.5, lerp(q0[1], t[1], e) + Math.sin(k * Math.PI) * 1.3, lerp(q0[2], t[2], e)];
      for (const x of [g, n]) {
        x.x = p[0];
        x.y = p[1];
        x.z = p[2];
      }
      L.p = p;
      if (Math.random() < dt * 40) this.fx.add({ ty: T.SPARK, p, v: [rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)], l: 0.7, s: 0.05, c: [2.6, 1.9, 0.9] });
      h.face?.(p);
    });
    g.t = g.l;
    n.t = n.l;
    this.fx.unlight(L);
    this.P.flash.value = 0.5;
    this.au.play('heal', { vol: 1 });
    this.fx.ring(h.p, 0.2, 5, 2, 1, [2.4, 1.8, 0.8], 1.3);
    for (let k = 0; k < 8; k++) this.later(k * 0.11, () => this.au.box(k + 1, 0.6, 62));
    h.st = 'scene';
    h.scenePose = () => A.RISEN;
    h.sceneWing = 1;
    h.t = 0;
    const F = this.room(3.6),
      pt = this.gfx.cam.aspect < 0.85,
      sx = pt ? 0 : 1.25;
    h.yaw = Math.atan2(F[0], F[2]);
    c.over = {
      p: [h.p[0] + F[0] * (pt ? 3.5 : 3.3), h.p[1] + 1.05, h.p[2] + F[2] * (pt ? 3.5 : 3.3)],
      a: [h.p[0] - F[2] * sx, h.p[1] + (pt ? 1.9 : 1.46), h.p[2] + F[0] * sx],
      f: pt ? 46 : 40,
      tin: 0.001,
      v: [-F[0] * 0.045, 0.012, -F[2] * 0.045],
    };
    yield* this.sec(1.2);
    this.au.levels(
      VS.map(() => 1),
      0.8,
    );
    yield* this.sec(0.4);
    this.ui.area(m.got, m.voice);
    h.scenePose = t => A.idle(t);
    h.sceneWing = 0;
    // the lens comes in to her face while the name of what she has won is on the page
    const O = c.over,
      P0 = O.p.slice(),
      A0 = O.a.slice(),
      d1 = 1.72,
      sy = (sx * d1) / 3.3,
      P1 = [h.p[0] + F[0] * d1, h.p[1] + 1.4, h.p[2] + F[2] * d1],
      A1 = [h.p[0] - F[2] * sy, h.p[1] + (pt ? 1.73 : 1.5), h.p[2] + F[0] * sy];
    O.v = null;
    h.look_ = [P1[0] - F[2] * 0.42, P1[1] + 0.28, P1[2] + F[0] * 0.42];
    yield* this.sec(3.9, k => {
      const e = smooth(0.03, 0.92, k);
      O.p = v.lerp(P0, P1, e);
      O.a = v.lerp(A0, A1, e);
    });
    this.ui.show('area', false);
    yield* this.sec(0.7);
    for (const l of [...(AFTER[m.id] || []), m.ability]) yield* this.tell(l);
    s.voices = Math.max(s.voices, i + 1);
    h.voices = s.voices;
    s.notes[m.id] = [Math.max(this.stage.got, s.notes[m.id]?.[0] || 0), this.stage.total];
    s.top = Math.max(s.top, i + 1);
    s.lv = i + 1;
    s.ck = -1;
    this.store();
    this.fade(0, 1, 1);
    yield* this.sec(1.1);
    h.st = 'move';
    h.scenePose = h.look_ = null;
    this.barT = 0;
    this.co = null;
    this.play(i + 1, -1);
  }
  *ending(E) {
    const h = this.hero,
      c = this.cam,
      s = this.save,
      ui = this.ui,
      S = this.stage,
      A3 = S.L.altar,
      AZ = A3[2];
    this.fade(this.P.fade.value, 1, 1.4);
    yield* this.pro(this.au.get('ending'));
    yield* this.sec(1.2);
    this.foes = [];
    this.fx.dec.length = 0;
    this.haz.th = [];
    this.haz.tg.instanceCount = 0;
    h.st = 'scene';
    h.t = 0;
    h.scenePose = () => A.VOW;
    h.sceneWing = 0;
    h.p = [0, 0, 0];
    S.sp.altar(h.p);
    S.tone = [0.1, 0.09, 0.09];
    h.yaw = 0;
    h.vel = [0, 0, 0];
    h.C.first = true;
    h.inv = 0;
    this.au.music('ending', [''], { loop: false, rise: 0.02 });
    const N = this.au.meta.ending.note,
      t0 = performance.now() / 1000,
      el = () =>
        this.au.ctx && this.au.ctx.state === 'running' && this.au.now ? this.au.ctx.currentTime - this.au.now.t0 : performance.now() / 1000 - t0;
    // four looks at one altar
    const wd = this.gfx.cam.aspect > 1 ? 0.46 : 0,
      V = [
        [[0, 1.5, AZ - 15], [0, 6.4, AZ], [0, 1.3, AZ - 10.5], [0, 5.2, AZ], 50],
        [[0.78, 2.72, AZ - 0.98], [0.0, 2.02, AZ + 0.02], [0.42, 2.6, AZ - 0.86], [0, 2.02, AZ + 0.02], 36],
        [[0.98, 1.27, AZ - 0.97], [0.01, 1.03, AZ - 1.8], [0.5, 1.21, AZ - 0.8], [0, 1.04, AZ - 1.82], 36],
        [[1.0, 1.95, AZ - 3.9], [-0.05, 1.62 - wd, AZ - 0.6], [0.62, 1.98, AZ - 3.35], [0, 1.78 - wd * 1.35, AZ - 0.4], 38 + wd * 12],
      ],
      at = [1.2, 8.6, 15.8, 23.2],
      sh = (c.over = { p: V[0][0].slice(), a: V[0][1].slice(), f: 50, tin: 0.001, lens: 0.06 });
    c.ow = 1;
    this.fade(1, 0, 3);
    const wl = this.fx.light([-0.7, 2.7, AZ - 0.7], [1, 0.62, 0.3], 3.4, 4.5),
      wl2 = this.fx.light([-1.4, 1.5, AZ - 1.4], [0.55, 0.72, 1.15], 2.2, 5);
    let li = -1,
      t = 0,
      md = 0;
    while (el() < N && t < N + 6) {
      const dt = yield;
      t += dt;
      const e = Math.max(el(), 0);
      let j = 0;
      for (let q = 0; q < 4; q++) if (e > at[q]) j = q;
      const a = V[j],
        k = smooth(0, 1, clamp((e - (j ? at[j] : 0)) / 7.4));
      sh.p = v.lerp(a[0], a[2], k);
      sh.a = v.lerp(a[1], a[3], k);
      sh.f = lerp(sh.f, a[4], j ? 1 : 0.02);
      sh.lens = [0.06, 0.5, 0.9, 0.55][j];
      {
        const q = [0.1, 0.16, 0.34, 0.2][j];
        S.tone = [q, q * 0.92, q * 0.92];
      }
      S.stop = [0.94, 0.6, 1, 0.9][j];
      wl.i = j === 1 ? 1.3 : 3.4;
      if (j !== li && e > at[0]) {
        li = j;
        ui.line(FINALE[j]);
      }
      if (e > at[3] + 5.4) ui.line('');
      h.sceneLid = 0.5 * smooth(0.6, 3, e) + 0.5 * smooth(at[2] + 4.2, at[2] + 6.4, e);
      if ((md -= dt) < 0 && j === 0) {
        md = 0.1;
        this.fx.add({
          ty: T.MOTH,
          p: [rnd(-5, 5), rnd(0.5, 3), AZ - rnd(2, 9)],
          v: [rnd(-0.6, 0.6), rnd(1.6, 3.4), rnd(1, 2.6)],
          l: rnd(4, 7),
          s: rnd(0.08, 0.16),
          c: [1.3, 1.3, 1.5],
          sw: 5,
          d: 0.1,
        });
      }
    }
    ui.line(LASTLINE, 1);
    this.P.flash.value = 0.6;
    const P0 = [A3[0], A3[1] + 0.3, A3[2]];
    this.fx.light(P0, [1, 0.85, 0.6], 9, 22, 7);
    this.fx.ring([0, 0.1, AZ - 1], 0.3, 17, 2.2, 4, [2.6, 2.1, 1.2], 0.9);
    this.fx.add({ ty: T.STAR, p: P0, s: 1.6, l: 1.2, c: [3, 2.6, 2], gr: 1.2 });
    this.fx.add({ ty: T.GLOW, p: P0, s: 2.2, l: 5, c: [1.6, 1.3, 0.8], gr: 0.6 });
    for (let i = 0; i < 60; i++)
      this.fx.add({
        ty: T.MOTH,
        p: [rnd(-1.6, 1.6), rnd(1.5, 3), AZ + rnd(-1, 1)],
        v: [rnd(-2, 2), rnd(1.5, 5), rnd(-1.5, 1.5)],
        l: rnd(4, 9),
        s: rnd(0.09, 0.17),
        c: [1.9, 1.8, 1.6],
        sw: 6,
        d: 0.25,
      });
    this.stage.water?.ripple(0, AZ - 5, 2.4);
    const u0 = U.uSunC.value.clone(),
      a0 = U.uAmbT.value.clone(),
      f0 = U.uFogM.value.clone();
    this.stage.dirty = true;
    this.dawn = 0;
    this.gfx.look(LOOK.choir.dawn, true);
    yield* this.sec(8.5, k => {
      const e = 1 - Math.pow(1 - k, 2.4);
      sh.p = [lerp(0.5, 0, e), lerp(2.2, 5.6, e), lerp(AZ - 4.5, AZ - 19, e)];
      sh.a = [0, lerp(2, 8.6, e), AZ + 2];
      sh.f = lerp(44, 54, e);
      const w = smooth(0, 1, k);
      this.dawn = w;
      S.tone = [lerp(0.1, 0.3, w), lerp(0.09, 0.23, w), lerp(0.09, 0.12, w)];
      sh.lens = lerp(0.3, 0.05, smooth(0, 0.3, k));
      S.stop = lerp(0.92, 1, w);
      S.sky.material.uniforms.uDawn.value.x = w;
      U.uSunC.value.set(lerp(u0.x, 2.7, w), lerp(u0.y, 2.1, w), lerp(u0.z, 1.5, w));
      U.uAmbT.value.set(lerp(a0.x, 0.24, w), lerp(a0.y, 0.2, w), lerp(a0.z, 0.2, w));
      U.uFogM.value.set(lerp(f0.x, 0.26, w), lerp(f0.y, 0.19, w), lerp(f0.z, 0.14, w));
      this.P.lutK.value = w;
      if (k > 0.62) ui.line('');
    });
    this.P.fadeC.value.set(0.9, 0.86, 0.77);
    this.fade(0, 1, 4.5);
    yield* this.sec(4.7);
    this.dawn = 0;
    h.sceneLid = 0;
    s.done = true;
    s.voices = 3;
    s.top = 2;
    s.lv = 0;
    s.ck = -1;
    s.notes.choir = [Math.max(S.got, s.notes.choir?.[0] || 0), S.total];
    this.store();
    h.voices = 3;
    this.au.ambient(null);
    document.body.classList.add('paper');
    let out = false;
    ui.panel('Fine', p => {
      const n = MOVES.reduce((a, m) => a + (s.pages[m.id] || []).length, 0),
        i = document.createElement('p');
      i.className = 'stat';
      i.textContent = n + ' of 9 pages found';
      p.append(i);
      ui.credits(p);
      ui.button(p, 'Wind the box again', () => {
        out = true;
      });
    });
    while (!out) yield;
    ui.closePanel();
    document.body.classList.remove('paper');
    this.au.stop(3);
    this.P.fadeC.value.set(0, 0, 0);
    this.P.fade.value = 1;
    h.st = 'move';
    h.scenePose = null;
    this.barT = 0;
    this.P.bars.value = 0;
    this.co = null;
    ui.show('load');
    document.getElementById('lmsg').textContent = '';
    ui.progress(0);
    this.state = 'wait';
    this.stageLoad('garden').then(() => {
      this.title();
    });
  }
  // ------------------------------------------------------------------ the rules others call on
  later(s, f) {
    this.queue.push([this.time + s, f]);
  }
  haptic(ms) {
    if (this.opt.hap && navigator.vibrate)
      try {
        navigator.vibrate(ms);
      } catch (e) {}
  }
  stop(s) {
    this.stopT = Math.max(this.stopT, s);
  }
  /** for an instant the picture round a blow is an engraving. r is a share of the screen's height */
  plate(p, r, k = 1) {
    const s = this.screen(p),
      a = this.P.plate.value;
    if (s[0] < -0.2 || s[0] > 1.2) return;
    a.set(s[0], s[1], r * Math.min(1, 0.55 + this.gfx.cam.aspect * 0.45), k);
    this.plT = 0.1;
  }
  slowmo(f, s) {
    this.sm = { f, t: s };
  }
  fermata(h) {
    this.ferm = 1.55;
    this.au.play('fermata', { vol: 0.9 });
    this.au.muffle(true, 900);
    this.ui.tag('fermata', 'cool');
    h.gain(9);
    h.cd = 0;
    this.haptic(15);
    this.stage.hint('rip', 4);
    this.fx.add({ ty: T.FERM, p: [h.p[0], h.p[1] + 2.45, h.p[2]], v: [0, 0.35, 0], l: 0.95, s: 0.3, c: [0.85, 1.1, 1.9], r: 0 });
    const p = this.screen(h.mid);
    this.P.shock.value.set(p[0], p[1], 0, 1);
  }
  screen(p) {
    const q = new THREE.Vector3(...p).project(this.gfx.cam);
    return [q.x * 0.5 + 0.5, q.y * 0.5 + 0.5];
  }
  /** a direction from which a lens at distance R has a clear view of her face */
  room(R) {
    const h = this.hero;
    let f = [Math.sin(h.yaw), 0, Math.cos(h.yaw)],
      best = -1;
    for (const o of [0.35, -0.35, 0.95, -0.95, 1.6, -1.6, 2.3, -2.3]) {
      const a = h.yaw + o,
        d = [Math.sin(a), 0, Math.cos(a)],
        p = [h.p[0] + d[0] * R, h.p[1], h.p[2] + d[2] * R],
        q = p.slice();
      this.ground.push(q, 0.3);
      this.bound(q, 0.1);
      let m = 3 - Math.hypot(q[0] - p[0], q[2] - p[2]) * 3;
      for (const e of this.foes) if (!e.gone) m = Math.min(m, Math.hypot(e.p[0] - p[0], e.p[2] - p[2]) - e.r - 0.5);
      if (m > best + 0.25) {
        best = m;
        f = d;
      }
    }
    return f;
  }
  requiem(on) {
    const h = this.hero,
      c = this.cam;
    this.reqW = on ? 1 : 0;
    this.au.requiem(this.key || 'D', on);
    this.ui.reqReady(false);
    if (on) {
      this.au.play('req_on', { vol: 1 });
      this.ui.tag('requiem', 'red');
      this.slowmo(0.25, 0.95);
      this.haptic(50);
      const f = this.room(2.7);
      c.over = { p: [h.p[0] + f[0] * 2.7, h.p[1] + 0.75, h.p[2] + f[2] * 2.7], a: [h.p[0], h.p[1] + 1.7, h.p[2]], f: 46, tin: 0.1, lens: 0 };
      this.reqC = 0.92;
      this.fx.ring(h.p, 0.4, 9, 3, 0.9, [3, 0.2, 0.25], 1.6);
      this.fx.petals(h.p, 36, 2.2);
      this.fx.shake = 0.8;
      const p = this.screen(h.mid);
      this.P.shock.value.set(p[0], p[1], 0, 1.4);
      for (const e of this.foes) if (!e.gone && !e.boss && e.dh() < 7) e.stun(1.6);
      this.haz.orbs.forEach(o => this.haz.kill(o));
    } else if (this.reqC > 0) {
      c.over = null;
      this.reqC = 0;
    }
  }
  quiet(on) {
    this.quietOn = on;
    this.au.muffle(on, 180);
    this.au.duck(on ? 0.22 : 1, on ? 0.15 : 0.4);
  }
  nearest(p, r, yaw, half = 9) {
    let b = null,
      s = 1e9;
    for (const e of this.foes) {
      if (e.gone || e.st === 'born' || e.immune) continue;
      const dx = e.p[0] - p[0],
        dz = e.p[2] - p[2],
        d = Math.hypot(dx, dz) - e.r;
      if (d > r) continue;
      if (half < 8 && e.p[1] - p[1] > 2.6) continue;
      const a = yaw === null || yaw === undefined ? 0 : Math.abs(angd(yaw, Math.atan2(dx, dz)));
      if (a > half) continue;
      const k = d + a * 1.6;
      if (k < s) {
        s = k;
        b = e;
      }
    }
    return b;
  }
  shootMoth(h, t, i, n) {
    this.haz.moth(h, t, i, n);
  }
  wave(h, f) {
    this.haz.wave(h, f);
  }
  smash(p, r) {
    this.haz.cut(p, r);
    this.stage.smash(p, r);
  }
  bound(p, pad) {
    const a = this.arena || (this.bossE && this.boss ? this.boss : null);
    if (!a) return;
    if (a.sq) {
      p[0] = clamp(p[0], a.x - a.r + pad, a.x + a.r - pad);
      p[2] = clamp(p[2], a.z - a.r + pad, a.z + a.r - pad);
    } else {
      const dx = p[0] - a.x,
        dz = p[2] - a.z,
        d = Math.hypot(dx, dz),
        R = a.r - pad;
      if (d > R && !(this.bossE && this.bossE.nob && p === this.bossE.p)) {
        p[0] = a.x + (dx / d) * R;
        p[2] = a.z + (dz / d) * R;
      }
    }
  }
  inside(p, pad) {
    const b = this.boss;
    return !b || Math.hypot(p[0] - b.x, p[2] - b.z) < b.r - pad;
  }
  updraft(p) {
    for (const u of this.stage.L.vents || []) if (Math.hypot(p[0] - u.x, p[2] - u.z) < u.r && p[1] > u.y0 - 1 && p[1] < u.y1) return true;
    return false;
  }
  /** below this there is nothing left to land on */
  killY(p) {
    const L = this.stage.L;
    if (L.water !== undefined) return L.water - 0.55;
    const s = this.hero.safe[1];
    let low = s;
    if (p) for (const o of this.ground.about(p[0], p[2], 9)) low = Math.min(low, o.y);
    return Math.max(s - (L.drop || 9.5), low - 3.6);
  }
  /** over the edge and gone. It costs nothing: a moment's dark, and she is back where she last stood */
  fell() {
    const h = this.hero;
    if (this.falling || h.dead || this.state === 'wait') return;
    this.falling = true;
    if (this.stage.water) {
      this.stage.water.ripple(h.p[0], h.p[2], 2.2);
      this.fx.splash([h.p[0], 0, h.p[2]], 26, 1.5);
      this.au.play('wade3', { vol: 1, rate: 0.8 });
    } else this.au.play('fall', { vol: 0.8 });
    this.fade(0, 1, 0.22);
    h.vel = [0, 0, 0];
    h.p[1] = this.killY(h.p) + 0.1;
    h.a.mesh.visible = false;
    h.dis = 1;
    this.later(0.28, () => {
      this.falling = false;
      h.dis = 0;
      h.p = h.footing();
      h.vel = [0, 0, 0];
      h.gr = true;
      h.at = h.haul = null;
      h.hauls = 0;
      h.jumps = 0;
      h.st = 'move';
      h.cut = null;
      h.glide = 0;
      h.C.first = true;
      h.inv = Math.max(h.inv, 1.4);
      this.cam.snap();
      this.fade(1, 0, 0.4);
      h.a.u.uDis.value = 0;
      this.fx.pages(h.p, 16);
      this.stage.hint('glide', 7);
    });
  }
  addFoe(k, x, z, o) {
    const e = new KIND[k](this, k, x, z, o);
    this.foes.push(e);
    if (k === 'raven') this.stage.tell('raven');
    if (k === 'dancer') this.stage.tell('dancer');
    if (k === 'chorister') this.stage.tell('chorister');
    return e;
  }
  onKill(e) {
    this.hero.gain(4);
    this.save.kills = (this.save.kills || 0) + 1;
  }
  onDeath() {
    this.state = 'dead';
    this.in.on = false;
    this.ui.show('touch', false);
    this.slowmo(0.3, 1.2);
    this.au.stop(1.8);
    this.au.muffle(true, 260);
    this.au.play('wail', { vol: 0.5, rate: 0.7 });
    this.later(1.9, () => {
      this.fade(0, 1, 0.8);
      this.ui.tag('da capo', 'slow');
    });
    this.later(3.4, () => {
      this.au.muffle(false);
      this.retry();
    });
  }
  // ------------------------------------------------------------------ frame
  frame(now) {
    requestAnimationFrame(t => this.frame(t));
    if (this.hold) return;
    const real = (now - (this.last || now)) / 1000,
      rdt = Math.min(0.05, Math.max(0.001, real));
    this.late = Math.min(0.3, Math.max(0, real - rdt));
    this.last = now;
    this.tick(rdt);
    if (this.state !== 'load') this.adapt(rdt);
  }
  /** trade sharpness for smoothness: fewer pixels when frames are late, more when there is room, and never twice the same mistake */
  /** hold the frame rate: sharpness goes first, but only so far; then the floor's mirror is drawn every other time, and at last not at all. When there is room again, all of it comes back.
   *  Where sixty pictures a second are out of reach even so, a good picture thirty times a second is the better one */
  adapt(dt) {
    if (document.hidden || this.state === 'wait') {
      this.fc = -2;
      return;
    }
    const g = this.gfx;
    if (this.aq !== g.q) {
      this.aq = g.q;
      this.goal = 1;
      this.least = 0;
      this.best = g.q === 1 ? 1.32 : 1;
      this.rose = '';
    }
    this.fa = lerp(this.fa || dt, dt, 0.04);
    this.fc = (this.fc || 0) + dt;
    const slow = this.fa > 0.0212 * this.goal,
      fast = this.fa < 0.0174 * this.goal;
    this.sl = slow ? (this.sl || 0) + dt : 0;
    if (this.fc < 1.6) return;
    if (slow) {
      if (this.sl < 0.6) return;
      if (this.rose === 'eco') this.least = ++g.eco;
      else if (this.rose === 'px')
        this.best = g.scale = Math.max(0.5, g.scale / 1.15); // the last step up was one too many
      else if (g.q > 0 && g.eco < 2 && g.scale < (g.eco ? 0.66 : 0.81)) g.eco++;
      else if (g.scale > 0.5) g.scale = Math.max(0.5, g.scale * (this.fa > 0.035 * this.goal ? 0.72 : this.fa > 0.028 * this.goal ? 0.8 : 0.87));
      else if (this.goal < 2) {
        this.goal = 2;
        this.least = 0;
        this.best = 1;
        g.scale = 0.76;
        g.eco = g.q > 0 ? 1 : 0;
      } else return;
      this.rose = '';
    } else if (fast) {
      this.up = (this.up || 0) + dt;
      if (this.up < (this.goal > 1 ? 4 : 8)) return;
      if (g.eco > this.least && g.scale >= (g.eco > 1 ? 0.66 : 0.8)) {
        g.eco--;
        this.rose = 'eco';
      } else if (g.scale < this.best - 0.01) {
        g.scale = Math.min(this.best, g.scale * 1.15);
        this.rose = 'px';
      } else return;
    } else return;
    g.resize(true);
    this.fc = 0;
    this.up = 0;
    this.sl = 0;
  }
  tick(rdt) {
    if (this.state === 'load' || !this.stage) return;
    const P = this.P,
      fx = this.fx,
      h = this.hero;
    if (this.state === 'pause') {
      this.draw();
      return;
    }
    if (this.in.take('pause', 400)) {
      if (this.state === 'play') {
        this.pause();
        return;
      }
    }
    let g = rdt;
    this.rt = (this.rt || 0) + rdt;
    if (this.stopT > 0) {
      this.stopT -= rdt;
      g *= 0.045;
    }
    let k = 1;
    if (this.sm) {
      this.sm.t -= rdt;
      k = this.sm.t > 0.25 ? this.sm.f : lerp(1, this.sm.f, Math.max(0, this.sm.t) / 0.25);
      if (this.sm.t <= 0) this.sm = null;
    }
    g *= k;
    this.time += g;
    U.uTime.value = this.time % 3600;
    if (this.reqC > 0) {
      this.reqC -= rdt;
      if (this.reqC <= 0) {
        this.cam.over = null;
        this.cam.tout = 0.35;
      }
    }
    if (this.ferm > 0) {
      this.ferm -= rdt;
      if (this.ferm <= 0 && h.reqT <= 0) this.au.muffle(false);
    }
    this.in.poll();
    for (let i = 0; i < this.queue.length; i++)
      if (this.queue[i][0] <= this.time) {
        const f = this.queue[i][1];
        this.queue.splice(i--, 1);
        f();
      }
    if (this.co) {
      const r = this.co.next(rdt);
      if (r.done && this.state === 'scene') this.co = null;
    }
    const ed = this.ferm > 0 ? g * 0.2 : g;
    this.edt = ed;
    if (g > 0) {
      const play = this.state === 'play' && !this.falling,
        n = g > 0.028 ? 2 : 1;
      for (let i = 0; i < n; i++) {
        h.update(g / n, play ? this.in : null, this.cam.basis());
        for (let j = this.foes.length - 1; j >= 0; j--) {
          const e = this.foes[j];
          if (e.hold) continue;
          if (!e.boss && !this.arena && !e.gone && Math.abs(e.p[2] - h.p[2]) > 32) {
            e.dispose();
            this.foes.splice(j, 1);
            continue;
          }
          if (e.update(ed / n) === false) this.foes.splice(j, 1);
        }
        this.haz.update(ed / n, g / n);
      }
      this.stage.update(g);
      fx.home = h.p;
      fx.update(g);
    }
    this.cam.update(rdt, this.state === 'play' ? this.in : null);
    this.wind[1] = 0;
    const W = this.stage.look.wind,
      w = 0.6 + 0.5 * Math.sin(this.time * 0.7) + 0.3 * Math.sin(this.time * 1.9);
    if (Math.abs(this.wind[0]) < 12) {
      this.wind[0] = W[0] * w * 1.6;
      this.wind[2] = W[2] * w * 1.6;
    }
    {
      const u = worldU.uWind.value,
        k = 1 - Math.exp(-rdt * 2.4);
      u.x += (clamp(this.wind[0] * 0.55, -2.4, 2.4) - u.x) * k;
      u.z += (clamp(this.wind[2] * 0.55, -2.4, 2.4) - u.z) * k;
    } // the grass leans with the same wind that moves her skirts
    const f = this.fd,
      fdt = rdt + (this.late || 0);
    if (f.v !== f.t) {
      f.v = f.v < f.t ? Math.min(f.t, f.v + fdt * f.k) : Math.max(f.t, f.v - fdt * f.k);
      P.fade.value = smooth(0, 1, f.v);
    }
    P.hurt.value = Math.max(
      this.state === 'dead' ? 0.7 : h.hp <= 3 && this.state === 'play' ? 0.26 + 0.1 * Math.sin(this.time * 5) : 0,
      P.hurt.value - rdt * 1.8,
    );
    P.flash.value = Math.max(0, P.flash.value - rdt * 1.3);
    if (P.plate.value.w > 0) {
      this.plT -= rdt;
      P.plate.value.z += rdt * 0.45;
      if (this.plT <= 0) P.plate.value.w = Math.max(0, P.plate.value.w - rdt * 9);
    }
    P.slow.value = damp(P.slow.value, this.ferm > 0 ? 1 : 0, 9, rdt);
    const s = P.shock.value;
    if (s.w > 0) {
      s.z += rdt * 1.5;
      s.w = Math.max(0, s.w - rdt * 1.5);
    }
    this.reqK = damp(this.reqK, this.reqW || 0, this.reqW ? 5 : 3, rdt);
    U.uReq.value = this.reqK < 0.01 ? 0 : this.reqK > 0.985 ? 1 : this.reqK;
    P.bars.value = damp(P.bars.value, this.barT || 0, 5, rdt);
    this.quietK = damp(this.quietK, this.quietOn ? 1 : 0, this.quietOn ? 6 : 4, rdt);
    const b = this.stage.base;
    P.expo.value = b.expo * (this.stage.stop ?? 1) * (1 - 0.74 * this.quietK);
    this.pulse = Math.max(0, this.pulse - rdt * 0.4);
    this.draw();
  }
  draw() {
    const h = this.hero,
      f = this.cam.t;
    U.uHero.value.set(...h.p);
    this.fx.bindLights(f);
    this.lights.flush();
    this.n = (this.n || 0) + 1;
    const c = this.cam.fwd;
    this.sv = this.sv || new THREE.Vector3();
    this.sv.set(f[0] + c[0] * 3.5, f[1], f[2] + c[2] * 3.5);
    this.env.update(h.p, this.edt || 0.016);
    this.gfx.render(this.sv, this.gfx.q > 0 || this.n % 2 === 0 || !this.gfx.sh);
  }
}
const G = new Game();
window.G = G;
G.ui.tick = k => G.au.play(k ? 'ui_ok' : 'ui_tick', { vol: k ? 0.6 : 0.25 });
const wake = () => {
  G.au.init();
  if (G.au.ctx && !G.au.ready && !G.au.sp) {
    G.au.sp = true;
    G.au.sprite().catch(e => {
      G.au.sp = false;
      console.warn(e);
    });
  }
  if (G.state === 'title' && !G.au.now && !G.woke) {
    G.woke = true;
    G.ui.show('go', false);
    G.titleMusic();
    setTimeout(() => G.au.play('start', { vol: 0.6 }), 500);
  }
};
for (const e of ['pointerup', 'touchend', 'keydown', 'click']) addEventListener(e, wake, { passive: true });
document.getElementById('pbtn').addEventListener('click', () => G.pause());
document.getElementById('skip').addEventListener('click', e => {
  e.stopPropagation();
  G.skip = true;
  G.ui.sd?.();
});
addEventListener('resize', () => {
  G.gfx?.resize();
  if (G.state === 'title') G.cam.over = G.shotTitle();
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    if (G.state === 'play') G.pause();
    G.au.ctx?.suspend?.();
  } else {
    G.au.resume();
    G.last = performance.now();
  }
});
if (matchMedia('(pointer:coarse)').matches) {
  document.body.classList.add('touch');
}
// a newer version of the page may take over in the middle of a game: hand it the candle to go on from
const hot = window.claude?.hot,
  start = d => {
    if (start.done) return;
    start.done = true;
    if (d && d.save) {
      Object.assign(G.save, d.save);
      G.opt = { ...G.opt, ...d.save.opt };
      G.au.vol = { m: G.opt.m, s: G.opt.s };
      G.ease = G.opt.ease;
    }
    G.boot().then(() => {
      if (matchMedia('(pointer:coarse)').matches && G.in) G.in.touch = true;
      if (!G.hold) requestAnimationFrame(t => G.frame(t));
      if (d && d.play && G.stage) {
        G.play(G.save.lv, G.save.ck);
      }
    });
  };
hot?.snapshot?.(() => ({ save: { ...G.save, opt: { ...G.opt } }, play: ['play', 'pause', 'scene', 'dead'].includes(G.state) }));
if (hot?.ready) {
  hot.ready(start);
  setTimeout(() => start(hot.data ?? {}), 4000);
} else start(hot?.data ?? {});
