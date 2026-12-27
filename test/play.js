/* Plays the whole game by itself, from Begin to Fine, with the clock running fast. It finds places she can't get past,
   falls, bosses who can't be beaten, errors, and pictures with broken points in them.

     npm run play        about five minutes without a graphics card. Pictures of the way land in test/out */
'use strict';
const { open, checklist } = require('./page.js');

/* the stops along the three places. player.js says how to read them */
// prettier-ignore
const GARDEN = [[0, 10], [0, 38], [0, 44.2], [3.2, 51.2], [-2.6, 57.4], [2.2, 63.6], [-0.6, 70.6], [-0.6, 73.6, 0.9], [0, 87],
  [0, 92], [4, 97], [0, 104], [0, 111], [0, 130], [0, 133.4]];
// prettier-ignore
const BELLS = [[0, 137, 0.6], [-2.6, 139.5, 0.9], [0, 143, 0.7], [0, 150], [0, 156], [3, 162], [0, 170], [0, 174], [0, 181],
  [0, 186], [0, 190]];
// prettier-ignore
const HOUSE = [[0, 9.4, 0.6], [0, 14], [0, 25], [0, 41, 0.7], [1, 44.5], [1, 60], [1, 66], [0, 69.4, 0.7], [-1.3, 75.3, 0.7],
  [2.3, 82.1, 0.7], [-1.2, 88.9, 0.7], [0, 94.6, 0.8], [0, 99], [3, 106], [0, 113], [0, 117.5, 0.7], [-1, 121], [-1, 128],
  [1, 136], [0, 144], [0, 147, 0.8], [0, 152], [3, 159], [0, 166], [0, 171, 0.8], [0, 176], [0, 181], [0, 186], [0, 190]];
/* where the choir's pews and organ pipes stand is asked of the game when she gets there */
// prettier-ignore
const choir = ({ pews, pipes }) => [[0, 4], [0, 9], [0, 24], [0, 40.2, 0.8], ...pews.map(p => [p.x, p.z, 1]), [0, 68.4, 1.2],
  [0, 74], [4, 80], [0, 90], [0, 93.6, 0.8], ...pipes.map(p => [p.x, p.z, 0.7]), [0, 117.6, 1, 'vent', 9.4], [0, 124.5, 0.8],
  [0, 127], [0.5, 132], [0, 138], [0, 141.6, 0.6], [0, 152], [3, 160], [0, 171], [0, 176], [0, 185], [0, 190], [0, 193],
  [0, 197]];

(async () => {
  const { page, errors, until, picture, close } = await open();
  const { check, done } = checklist();
  const get = (ask, arg) => page.evaluate(ask, arg);
  let broken = 0;
  let seconds = 0;

  /* plays on a second or two at a time, looking at one picture in between */
  const play = async (way, enough, longest = 400) => {
    await get(
      ([way, enough]) => {
        window.me = player(way);
        window.enough = new Function('return ' + enough);
      },
      [way, enough || 'false'],
    );
    let now = {};
    for (let t = 0; t < longest; t += 1.5) {
      now = await get(() => me.play(1.5, enough));
      broken += await get(() => brokenPixels());
      seconds += 1.5;
      if (now.state === 'dead') {
        // the candle she comes back to can lie before the last few stops
        await get(() => {
          run(5);
          while (me.at && me.way[me.at - 1][1] > G.hero.p[2]) me.at--;
        });
      }
      if (now.done || now.stuck || now.enough) break;
      await page.waitForTimeout(20); // the music and the next place arrive in their own time
    }
    return now;
  };
  /* the scene before a boss, the fight, and the scene after it. Every boss beaten gives one voice back to the lullaby */
  const boss = async (name, voices, next) => {
    await play([], "G.state === 'play'", 90);
    await picture(name);
    await play([], "G.state !== 'play'");
    await play([], next, 120);
    check(`${name} is beaten, and a voice comes back`, (await get(() => G.save.voices)) === voices);
  };
  const report = async place => {
    const s = await get(() => ({ got: G.stage.got, all: G.stage.total, ...tally }));
    console.log(`          ${place}: ${s.got} of ${s.all} notes, ${s.falls} falls and ${s.deaths} deaths so far`);
  };

  try {
    await page.mouse.click(5, 5);
    await page.waitForTimeout(800);
    check('the title is up, with Begin at the top', (await page.textContent('#menu button')) === 'Begin');
    await get(() => {
      window.tally = { falls: 0, deaths: 0 };
      const fell = G.fell.bind(G);
      const died = G.onDeath.bind(G);
      G.fell = () => {
        if (!G.falling && G.state === 'play') tally.falls++;
        fell();
      };
      G.onDeath = () => {
        tally.deaths++;
        died();
      };
    });
    await page.click('#menu button');
    await until('scene');
    await play([], "G.state === 'play'", 90);
    check('the story is told, and the garden opens', await get(() => G.stage.id === 'garden'));

    let now = await play(GARDEN);
    check('she gets to the four bells' + (now.stuck ? `, but stops at ${now.stuck}` : ''), now.done);
    await get(() => run(6));
    for (const n of [2, 1, 3, 2]) {
      // the tune, one bell at a time
      const [x, z] = await get(n => [G.stage.L.bells[n].x, G.stage.L.bells[n].z], n);
      await play([[x * 0.8, z - 1.45, 0.35]], null, 6);
      await get(() => {
        G.hero.yaw = 0;
        G.hero.vel = [0, 0, 0];
        run(0.35);
        G.in.press('atk');
        run(0.5);
      });
    }
    await get(() => run(3));
    check('the bells open the gate', await get(() => G.stage.bs.done));
    now = await play(BELLS, 'G.bossE');
    check('she gets to the Topiarist' + (now.stuck ? `, but stops at ${now.stuck}` : ''), now.enough);
    await report('the garden');
    await boss('the Topiarist', 1, "G.state === 'play' && G.stage.id === 'house'");

    now = await play(HOUSE, 'G.bossE');
    check('she gets to the Governess' + (now.stuck ? `, but stops at ${now.stuck}` : ''), now.enough);
    await report('the house');
    await boss('the Governess', 2, "G.state === 'play' && G.stage.id === 'choir'");

    now = await play(choir(await get(() => ({ pews: G.stage.L.pews, pipes: G.stage.L.pipes }))), 'G.bossE');
    check('she gets to Mother Hush' + (now.stuck ? `, but stops at ${now.stuck}` : ''), now.enough);
    await report('the choir');
    await boss('Mother Hush', 3, "document.body.classList.contains('paper')");
    await page.waitForTimeout(1000);
    check('the lullaby ends: Fine', (await page.textContent('#ptitle')) === 'Fine');
    await picture('fine');

    const { falls, deaths } = await get(() => tally);
    check(`no falls on the way (${falls})`, falls === 0);
    check(`she can be kept alive (${deaths} deaths)`, deaths < 4);
    check(`no broken points in any picture (${broken})`, broken === 0);
    check('no errors', errors.length === 0);
    console.log(`          ${Math.round(seconds / 6) / 10} minutes of the game`);
  } catch (e) {
    check('it ran to the end: ' + e.message.split('\n')[0], false);
  }
  errors.slice(0, 20).forEach(e => console.log('          ', e.slice(0, 400)));
  await close();
  done();
})();
