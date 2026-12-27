/* A simple player for the tests. It lives inside the page: it walks from stop to stop, fights whatever is alive on the
   way, jumps where the floor ends, and gets out of red ground.

   A stop is [x, z, how near is near enough]. [x, z, near, 'vent', height] is a column of rising air to float up in. */
window.player = way => {
  const hero = G.hero;
  const keys = G.in;
  const me = { way, at: 0, done: false, stuck: null };
  let rest = 0; // before the next blow
  let leapt = false; // off a brink, with the second jump still to come
  let mark = hero.p.slice(); // where she was when she last got anywhere
  let still = 0;

  const flat = p => Math.hypot(p[0] - hero.p[0], p[2] - hero.p[2]);
  const chance = share => Math.random() < share;

  /* the stick is read as seen from the camera, so a direction in the world has to be turned */
  const go = (dx, dz) => {
    const { f, r } = G.cam.basis();
    const far = Math.hypot(dx, dz) || 1;
    keys.stick = { id: -1 };
    keys.x = (dx * r[0] + dz * r[2]) / far;
    keys.y = (dx * f[0] + dz * f[2]) / far;
  };
  const slow = share => {
    keys.x *= share;
    keys.y *= share;
  };

  /* true when dodging took the whole of this step */
  const danger = () => {
    for (const red of G.haz.l) {
      const dx = hero.p[0] - red.p[0];
      const dz = hero.p[2] - red.p[2];
      if (!red.live && red.t < 0.22 && G.haz.hits(red, hero) && hero.cd <= 0) {
        if (Math.hypot(dx, dz) < 0.3) go(1, 0.3);
        else go(dx, dz);
        keys.press('dodge');
        return true;
      }
      if (red.k === 'r') {
        // a ring that travels outward: over it
        const gap = Math.hypot(dx, dz) - (red.t / red.l) * red.r1;
        if (hero.gr && gap > 0 && gap < 1.9) keys.press('jump');
        if (!hero.gr && hero.vel[1] > 0) keys.held.jump = 1;
      }
      if (red.k === 'h' && hero.gr) {
        // the hands of a clock, sweeping: over them
        for (let i = 0; i < red.n; i++) {
          const a = red.a + (i * Math.PI * 2) / red.n + red.w * 0.32;
          const along = dx * Math.sin(a) + dz * Math.cos(a);
          const beside = dx * Math.cos(a) - dz * Math.sin(a);
          if (along > 0 && Math.abs(beside) < 0.8) keys.press('jump');
        }
      }
    }
    const song = G.haz.orbs.some(o => !o.dead && flat(o.p) < 1.5 && Math.abs(o.p[1] - hero.p[1] - 1) < 1);
    if (song && hero.cd <= 0 && chance(0.5)) keys.press('dodge');
    return false;
  };

  const fight = (living, dt) => {
    if (hero.req >= 100 && chance(0.02)) keys.press('req');
    const height = e => e.p[1] - hero.p[1];
    const order = e => flat(e.p) + (e.fly && !e.boss && height(e) > 2.4 ? 6 : 0);
    const foe = living.sort((a, b) => order(a) - order(b))[0];
    const far = flat(foe.p);
    if (far > foe.r + 1.7) go(foe.p[0] - hero.p[0], foe.p[2] - hero.p[2]);
    else keys.x = keys.y = 0;
    rest -= dt;
    if (rest > 0) return;
    if (far < foe.r + 3) {
      keys.press(height(foe) > 2.2 && !foe.boss ? 'moth' : 'atk');
      rest = 0.14;
    } else if (foe.fly && chance(0.03)) {
      keys.press('moth');
      rest = 0.3;
    }
  };

  const walk = () => {
    const stop = way[me.at];
    const boss = G.bossE && !G.bossE.gone; // still there, but not to be touched just now
    if (boss || !stop) {
      keys.x = keys.y = 0;
      me.done = !boss;
      return;
    }
    const [x, z, near = 1.1, kind, height] = stop;
    const dx = x - hero.p[0];
    const dz = z - hero.p[2];
    const far = Math.hypot(dx, dz);
    if (kind !== 'vent' && far < near && hero.gr) {
      me.at++;
      return;
    }
    go(dx, dz);
    if (kind === 'vent' && !hero.gr) {
      keys.held.jump = 1;
      if (far < 1) slow(0.1);
      if (hero.p[1] > height) me.at++;
      if (hero.vel[1] < 1 && hero.jumps < 1 && far > 1.4) keys.press('jump');
      return;
    }
    if (hero.gr) {
      const ahead = G.ground.height(hero.p[0] + (dx / far) * 0.75, hero.p[2] + (dz / far) * 0.75, hero.p[1], 0.6);
      if (ahead < hero.p[1] - 1.2) {
        keys.press('jump');
        leapt = true;
      }
      return;
    }
    keys.held.jump = 1;
    const below = G.ground.height(hero.p[0], hero.p[2], hero.p[1], 0.3);
    if (leapt && hero.vel[1] < 1 && hero.jumps < 1 && below < hero.p[1] - 2.5) {
      keys.press('jump');
      leapt = false;
    }
    if (below > hero.p[1] - 4 && far < 2.2) {
      keys.held.jump = 0;
      if (far < 0.8) slow(0.2);
    }
  };

  const step = dt => {
    if (G.state !== 'play') {
      keys.stick = null;
      keys.x = keys.y = 0;
      if (G.ui.sd && G.co) G.ui.sd(); // turns the page of a story
      return;
    }
    keys.held.jump = 0;
    if (danger()) return;
    const living = G.foes.filter(e => !e.gone && e.st !== 'born' && !e.immune);
    if (living.length) fight(living, dt);
    else walk();
    if (flat(mark) > 1) {
      mark = hero.p.slice();
      still = 0;
    } else still += dt;
    if (still > 6 && !living.length) me.stuck = hero.p.map(n => +n.toFixed(1));
  };

  /* plays for some seconds, or until she arrives, is stuck, or enough() says so */
  me.play = (seconds, enough = () => false) => {
    run(seconds, () => {
      if (me.stuck || me.done || enough()) return true;
      step(1 / 60);
    });
    keys.stick = null;
    return { done: me.done, stuck: me.stuck, enough: enough(), state: G.state };
  };
  return me;
};
