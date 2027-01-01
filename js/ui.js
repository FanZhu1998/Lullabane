// The page over the picture: candles, stave, captions, menus.
import { clamp } from './mathx.js';
import { MOVES, CREDITS } from './text.js';
const $ = id => document.getElementById(id);
const DYN = [
  [0, ''],
  [3, 'p'],
  [7, 'mp'],
  [13, 'mf'],
  [21, 'f'],
  [32, 'ff'],
  [48, 'fff'],
];
export class UI {
  constructor() {
    this.hpv = -1;
    this.el = {};
    for (const i of [
      'load',
      'bar',
      'title',
      'menu',
      'hud',
      'hp',
      'req',
      'fill',
      'key',
      'moths',
      'combo',
      'dyn',
      'cnt',
      'boss',
      'bname',
      'bsub',
      'bhp',
      'bpo',
      'say',
      'sayn',
      'sayt',
      'hint',
      'area',
      'arean',
      'areat',
      'tag',
      'story',
      'storyt',
      'panel',
      'ptitle',
      'pbody',
      'touch',
      'stick',
      'knob',
      'bossT',
      'bossTn',
      'bossTs',
      'notes',
      'pg',
      'veil',
      'go',
      'pbtn',
      'skip',
    ])
      this.el[i] = $(i);
    this.el.hp.innerHTML = '<i class="cd"><b></b></i>'.repeat(5);
    this.cd = [...this.el.hp.children];
    this.el.moths.innerHTML = '<svg><use href="#i-moth"/></svg>'.repeat(5);
    this.mo = [...this.el.moths.children];
    this.q = [];
    this.opts = null;
  }
  show(id, on = true) {
    this.el[id].classList.toggle('on', !!on);
  }
  progress(k) {
    this.el.bar.style.setProperty('--k', clamp(k));
  }
  hp(v, max, d) {
    const n = 5,
      per = max / n;
    this.cd.forEach((c, i) => {
      const k = clamp((v - i * per) / per);
      if (c._k === k) return;
      const was = c._k;
      c._k = k;
      c.style.setProperty('--h', k);
      c.classList.toggle('out', k <= 0);
      if (was !== undefined) {
        c.classList.remove('hit', 'mend');
        void c.offsetWidth;
        c.classList.add(k < was ? 'hit' : 'mend');
      }
    });
    this.el.hp.classList.toggle('low', v <= max * 0.3);
    this.el.hp.setAttribute('aria-label', 'Health ' + v + ' of ' + max);
  }
  req(v) {
    this.el.fill.style.setProperty('--k', v / 100);
  }
  reqReady(on) {
    this.el.req.classList.toggle('full', on);
    document.body.classList.toggle('reqon', on);
  }
  reqNope() {
    const r = this.el.req;
    r.classList.remove('nope');
    void r.offsetWidth;
    r.classList.add('nope');
  }
  moths(n, nope) {
    this.mo.forEach((m, i) => m.classList.toggle('gone', i >= n));
    if (nope) {
      const e = this.el.moths;
      e.classList.remove('nope');
      void e.offsetWidth;
      e.classList.add('nope');
    }
  }
  combo(n) {
    let d = '';
    for (const [k, s] of DYN) if (n >= k) d = s;
    const e = this.el;
    if (n < 3) {
      this.show('combo', false);
      this.dl = '';
      return;
    }
    this.show('combo');
    e.cnt.textContent = n;
    if (d !== this.dl) {
      this.dl = d;
      e.dyn.textContent = d;
      e.combo.classList.remove('up');
      void e.combo.offsetWidth;
      e.combo.classList.add('up');
    }
    e.combo.dataset.d = d;
  }
  boss(name, sub) {
    this.show('boss', !!name);
    if (name) {
      this.el.bname.textContent = name;
      this.bossHp(1, 1);
    }
  }
  bossHp(h, p, brk) {
    this.el.bhp.style.setProperty('--k', clamp(h));
    this.el.bpo.style.setProperty('--k', brk ? 0 : clamp(p));
    this.el.boss.classList.toggle('brk', !!brk);
  }
  bossTitle(n, s) {
    this.el.bossTn.textContent = n;
    this.el.bossTs.textContent = s;
    this.show('bossT', true);
    this.show('say', false);
    this.show('hint', false);
    clearTimeout(this.bt);
    this.bt = setTimeout(() => this.show('bossT', false), 3000);
  }
  say(n, t, s) {
    if (this.mute) return;
    this.el.sayn.textContent = n;
    this.el.sayt.textContent = t;
    this.show('say');
    clearTimeout(this.st);
    this.st = setTimeout(() => this.show('say', false), (s || 1.8 + t.length * 0.055) * 1000);
  }
  hint(h, touch, s = 6) {
    if (!h) {
      this.show('hint', false);
      return;
    }
    this.el.hint.innerHTML = h[touch ? 0 : 1];
    this.show('hint');
    clearTimeout(this.ht);
    this.ht = setTimeout(() => this.show('hint', false), s * 1000);
  }
  area(n, t) {
    this.el.arean.textContent = n;
    this.el.areat.textContent = t;
    this.show('area');
    this.show('say', false);
    clearTimeout(this.at);
    this.at = setTimeout(() => this.show('area', false), 4200);
  }
  tag(t, c) {
    const e = this.el.tag;
    e.textContent = t;
    e.dataset.c = c || '';
    e.classList.remove('on');
    void e.offsetWidth;
    e.classList.add('on');
  }
  notes(n, m) {
    this.el.notes.textContent = n;
  }
  stick(x, y, dx, dy, on) {
    const s = this.el.stick;
    s.classList.toggle('on', on);
    if (on) {
      s.style.transform = `translate(${x}px,${y}px)`;
      this.el.knob.style.transform = `translate(${dx}px,${dy}px)`;
    }
  }
  hud(on) {
    this.show('hud', on);
    this.show('touch', on);
  }
  /** a line of story; resolves when the reader moves on */
  story(t, o = {}) {
    const e = this.el;
    this.plate(o.plate);
    e.story.classList.remove('line', 'big');
    e.story.classList.toggle('page', !!o.page);
    e.story.classList.toggle('pl', !!o.plate);
    e.storyt.textContent = t;
    this.show('story');
    e.story.classList.remove('in');
    void e.story.offsetWidth;
    e.story.classList.add('in');
    return new Promise(ok => {
      const t0 = performance.now(),
        done = () => {
          if (performance.now() - t0 < 450) return;
          removeEventListener('pointerdown', done);
          removeEventListener('keydown', kd);
          this.show('story', false);
          this.sd = null;
          ok();
        },
        kd = ev => {
          if (['Space', 'Enter', 'KeyJ', 'KeyE', 'Escape'].includes(ev.code)) {
            ev.preventDefault();
            done();
          }
        };
      this.sd = () => {
        removeEventListener('pointerdown', done);
        removeEventListener('keydown', kd);
        this.show('story', false);
        this.sd = null;
        ok();
      };
      addEventListener('pointerdown', done);
      addEventListener('keydown', kd);
    });
  }
  plate(n) {
    const p = document.getElementById('plate');
    if (!n) {
      p.classList.remove('on');
      this.pl = 0;
      return;
    }
    if (this.pl === n) return;
    this.pl = n;
    p.classList.remove('on');
    clearTimeout(this.plt);
    this.plt = setTimeout(
      () => {
        p.style.backgroundImage = `url(img/plate${n}.webp)`;
        void p.offsetWidth;
        p.classList.add('on');
      },
      p.style.backgroundImage ? 420 : 30,
    );
  }
  /** a line that leaves by itself */
  line(t, big) {
    const s = this.el.story;
    s.classList.remove('page');
    s.classList.add('line');
    s.classList.toggle('big', !!big);
    if (!t) {
      this.show('story', false);
      return;
    }
    this.show('story', false);
    clearTimeout(this.lt);
    this.lt = setTimeout(
      () => {
        this.el.storyt.textContent = t;
        this.show('story');
      },
      big ? 0 : 420,
    );
  }
  // ---- menus
  menu(items) {
    const m = this.el.menu;
    m.textContent = '';
    for (const [t, f, s] of items) {
      const b = document.createElement('button');
      b.type = 'button';
      const a = document.createElement('span');
      a.textContent = t;
      b.append(a);
      if (s) {
        const i = document.createElement('small');
        i.textContent = s;
        b.append(i);
      }
      b.onclick = () => {
        this.tick?.(1);
        f();
      };
      b.onpointerenter = () => this.tick?.(0);
      m.append(b);
    }
  }
  panel(title, build) {
    const e = this.el;
    e.ptitle.textContent = title;
    e.pbody.textContent = '';
    build(e.pbody);
    this.show('panel');
    e.pbody.scrollTop = 0;
    const f = e.panel.querySelector('button');
    if (f && !document.body.classList.contains('touch')) f.focus({ preventScroll: true });
  }
  closePanel() {
    this.show('panel', false);
  }
  row(p, label, ...els) {
    const r = document.createElement('div');
    r.className = 'row';
    const l = document.createElement('span');
    l.textContent = label;
    r.append(l, ...els);
    p.append(r);
    return r;
  }
  button(p, t, f, c = '', s = '') {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'mb ' + c;
    const a = document.createElement('span');
    a.textContent = t;
    b.append(a);
    if (s) {
      const i = document.createElement('small');
      i.textContent = s;
      b.append(i);
    }
    b.onclick = () => {
      this.tick?.(1);
      f(b);
    };
    p.append(b);
    return b;
  }
  range(p, label, id, v, f) {
    const i = document.createElement('input');
    i.type = 'range';
    i.id = id;
    i.min = 0;
    i.max = 100;
    i.value = Math.round(v * 100);
    i.style.setProperty('--v', v);
    i.setAttribute('aria-label', label);
    i.oninput = () => {
      i.style.setProperty('--v', i.value / 100);
      f(i.value / 100);
    };
    return this.row(p, label, i);
  }
  choice(p, label, opts, v, f) {
    const g = document.createElement('div');
    g.className = 'seg';
    g.setAttribute('role', 'group');
    g.setAttribute('aria-label', label);
    for (const [k, t] of opts) {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = t;
      b.setAttribute('aria-pressed', k === v);
      b.onclick = () => {
        this.tick?.(1);
        for (const x of g.children) x.setAttribute('aria-pressed', x === b);
        f(k);
      };
      g.append(b);
    }
    this.row(p, label, g);
  }
  credits(p) {
    for (const [h, t, links = []] of CREDITS) {
      const a = document.createElement('h3'),
        b = document.createElement('p');
      a.textContent = h;
      b.textContent = t;
      p.append(a, b);
      for (const [n, url] of links) {
        const c = document.createElement('p'),
          l = document.createElement('a');
        l.href = url;
        l.target = '_blank';
        l.rel = 'noopener';
        l.style.cssText = 'color:inherit;overflow-wrap:anywhere';
        l.textContent = url.replace('https://', '').replace(/\/$/, '');
        c.append(n + ': ', l);
        p.append(c);
      }
    }
  }
}
