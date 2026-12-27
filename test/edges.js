/* From the rim of every floor in the three places, she is sent outward: walking, running, at a slant, dodging, striking,
   struck and shoved, and never jumping. She must not fall. Then she is dropped on purpose, and that must cost nothing.

     npm run edges       about two minutes without a graphics card */
'use strict';
const { open, checklist } = require('./page.js');
const PLACES = ['the garden', 'the house', 'the choir'];
const HOW = ['walk', 'run', 'slant', 'dodge', 'cut', 'struck', 'shoved'];

/* nobody else about, no diary pages to stop and read, and every gate open. Runs inside the page */
const clearPlace = () => {
  for (const wave of G.stage.waves) wave.on = true;
  for (const arena of G.stage.arenas) arena.st = 2;
  for (const foe of G.foes) foe.dispose();
  G.foes = [];
  G.stage.pages.forEach(page => (page.got = true));
  G.stage.bossDone = true;
  G.haz.clear();
};

/* one point every few steps along every rim, and all seven ways from each. Runs inside the page */
const sendOutward = ([step, ways]) => {
  const { ground, hero, stage } = G;
  const keys = G.in;
  const clamp = (n, most) => Math.min(most, Math.max(-most, n));

  let falls = 0;
  G.fell = () => {
    falls++;
    G.falling = false;
    Object.assign(hero, { p: hero.safe.slice(), vel: [0, 0, 0], gr: true, st: 'move' });
  };

  /* where to stand, a stride inside the rim, and which way is out */
  const rim = floor => {
    if (floor.t === 'd') {
      const count = Math.max(4, Math.round((2 * Math.PI * floor.r) / step));
      const inside = Math.max(0, floor.r - 0.7);
      return Array.from({ length: count }, (_, i) => {
        const a = (i / count) * 2 * Math.PI;
        const out = [Math.sin(a), Math.cos(a)];
        return { floor, out, x: floor.x + out[0] * inside, z: floor.z + out[1] * inside };
      });
    }
    // a rectangle, turned by an angle whose cosine and sine are c and s
    const turn = (x, z) => [x * floor.c + z * floor.s, z * floor.c - x * floor.s];
    const points = [];
    for (const [ax, az] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ]) {
      // prettier-ignore
      const [deep, long] = ax ? [floor.hx, floor.hz] : [floor.hz, floor.hx];
      const count = Math.max(1, Math.round((2 * long) / step));
      for (let i = 0; i < count; i++) {
        const along = clamp(((2 * i + 1) / count - 1) * long, long - Math.min(0.3, long));
        const inside = deep - Math.min(0.7, deep);
        const [dx, dz] = turn(ax ? ax * inside : along, az ? az * inside : along);
        points.push({ floor, out: turn(ax, az), x: floor.x + dx, z: floor.z + dz });
      }
    }
    return points;
  };

  /* what came of it: 'held', 'fell', or nothing where a wall stands in the way */
  const send = (how, { floor, out, x, z }) => {
    const y = ground.on(floor, x, z, 0.2) ?? floor.y;
    const here = [x, y, z];
    const pushed = here.slice();
    ground.push(pushed, 0.34);
    if (Math.hypot(pushed[0] - x, pushed[2] - z) > 0.25) return null;

    Object.assign(hero, {
      p: here.slice(),
      safe: here.slice(),
      vel: [0, 0, 0],
      yaw: Math.atan2(...out),
      hp: 10,
      inv: 0,
    });
    Object.assign(hero, { gr: true, st: 'move', cut: null, t: 0, cd: 0, jumps: 0, glide: 0 });
    Object.assign(hero, { stood: floor, at: null, haul: null, hauls: 0 });
    Object.assign(G, { falling: false, arena: null, boss: null, state: 'play' });
    const before = falls;

    let [dx, dz] = out;
    if (how === 'slant') [dx, dz] = [dx * Math.cos(0.9) - dz * Math.sin(0.9), dz * Math.cos(0.9) + dx * Math.sin(0.9)];
    if (how === 'dodge') hero.dodge([dx, dz]);
    if (how === 'struck') hero.struck(0.5, [x - dx, y, z - dz], {});
    if (how === 'cut') {
      hero.begin('a3', null);
      hero.yawT = hero.yaw;
      hero.vel = [dx * 3, 0, dz * 3];
    }
    const pace = { walk: 0.4, run: 1, slant: 1 }[how];
    for (let i = 0; i < 75 && falls === before; i++) {
      G.cam.yaw = 0;
      const view = G.cam.basis();
      keys.stick = pace ? { id: -1 } : null;
      keys.x = pace ? pace * (dx * view.r[0] + dz * view.r[2]) : 0;
      keys.y = pace ? pace * (dx * view.f[0] + dz * view.f[2]) : 0;
      if (how === 'shoved' && i < 40) {
        hero.p[0] += dx * 0.06;
        hero.p[2] += dz * 0.06;
      }
      hero.update(1 / 60, keys, view);
      stage.time += 1 / 60;
      G.time += 1 / 60;
    }
    keys.stick = null;
    keys.x = keys.y = 0;
    return falls > before ? 'fell' : 'held';
  };

  const points = [...ground.f, ...ground.dyn].filter(floor => !floor.off).flatMap(rim);
  const tally = { points: points.length, tries: 0, fell: 0, where: [] };
  for (const how of ways) {
    for (const point of points) {
      const end = send(how, point);
      if (end) tally.tries++;
      if (end !== 'fell') continue;
      tally.fell++;
      if (tally.where.length < 8) tally.where.push(`${how} at ${point.x.toFixed(1)}, ${point.z.toFixed(1)}`);
    }
  }
  delete G.fell;
  return tally;
};

/* thrown well clear of the floor nearest to z, with no jumps left. Runs inside the page */
const dropHer = ([z, health]) => {
  const { ground, hero } = G;
  const floors = [...ground.f, ...ground.dyn].filter(floor => !floor.off);
  const floor = floors.reduce((a, b) => (Math.abs(b.z - z) < Math.abs(a.z - z) ? b : a));
  hero.reset([floor.x, ground.on(floor, floor.x, floor.z) ?? floor.y, floor.z], 0);
  hero.hp = health;
  run(0.3);
  Object.assign(hero, { vel: [0, 8.7, 0], gr: false, jumps: 2, hauls: 9 });
  hero.p[0] = floor.x + (floor.r || floor.hx) + 3.2;
  let seconds = 0;
  let fell = false;
  run(6, () => {
    if (G.falling) fell = true;
    if (fell && !G.falling) return true;
    seconds += 1 / 60;
  });
  run(0.6);
  return { fell, seconds: +seconds.toFixed(2), health: hero.hp, standing: hero.gr && G.state === 'play' };
};

(async () => {
  const { check, done } = checklist();
  for (const [place, name] of PLACES.entries()) {
    const game = await open({ width: 320, height: 200, save: { lv: place, ck: 0, top: 2, voices: 1, opt: { q: 0 } } });
    try {
      await game.play(place, 0);
      await game.page.evaluate(clearPlace);
      for (const [z, health, nightmare] of [
        [20, 10, 1],
        [60, 1, 1.5],
      ]) {
        const end = await game.page.evaluate(
          ([z, health, nightmare]) => {
            G.ease = nightmare;
            return [z, health];
          },
          [z, health, nightmare],
        );
        const fall = await game.page.evaluate(dropHer, end);
        const said = `${name}: a fall with ${health / 2} candles${nightmare > 1 ? ', on Cruel,' : ''}`;
        check(
          `${said} costs nothing, and she is back in ${fall.seconds} s`,
          fall.fell && fall.standing && fall.health === health,
        );
      }
      const { points, tries, fell, where } = await game.page.evaluate(sendOutward, [1.5, HOW]);
      check(`${name}: ${points} points along the rims, ${tries} tries, ${fell} falls`, tries > 500 && fell === 0);
      where.forEach(w => console.log('          ', w));
    } catch (e) {
      check(`${name}: ` + e.message.split('\n')[0], false);
    }
    check(`${name}: no errors`, game.errors.length === 0);
    game.errors.slice(0, 10).forEach(e => console.log('          ', e.slice(0, 400)));
    await game.close();
  }
  done();
})();
