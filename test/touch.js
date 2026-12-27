/* Two fingers on a phone-sized screen, with the game's own clock running: into the game from the title, then walking,
   striking, jumping, dodging, looking round and pausing.

     npm run touch       about three minutes without a graphics card. Pictures land in test/out */
'use strict';
const { open, checklist } = require('./page.js');

(async () => {
  const { page, errors, until, picture, close } = await open({ width: 360, height: 640, touch: true, hand: false });
  const { check, done } = checklist();
  const wait = seconds => page.waitForTimeout(seconds * 1000);
  const get = ask => page.evaluate(ask);
  const glass = await page.context().newCDPSession(page);
  /* where every finger is now. A finger left out of the list has been lifted */
  const fingers = (type, ...points) =>
    glass.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y], id) => ({ x, y, id })) });
  const tap = async (x, y) => {
    await fingers('touchStart', [x, y]);
    await wait(0.08);
    await fingers('touchEnd');
  };
  const middle = async what => {
    const box = await page.locator(what).first().boundingBox();
    return [box.x + box.width / 2, box.y + box.height / 2];
  };

  try {
    await wait(2);
    await tap(300, 300);
    await wait(2.5);
    check('a touch starts the music', await get(() => G.au.ctx.state === 'running' && G.au.now?.name === 'title'));
    await picture('phone-title');

    await tap(...(await middle('#menu button')));
    await until('scene');
    for (let i = 0; i < 40 && (await get(() => G.state)) !== 'play'; i++) {
      await tap(180, 320); // turns the pages of the story
      await wait(1.2);
    }
    check(
      'Begin tells the story, then the garden opens',
      await get(() => G.state === 'play' && G.stage.id === 'garden'),
    );

    const before = await get(() => G.hero.p.slice());
    await fingers('touchStart', [80, 480]);
    for (let y = 480; y >= 430; y -= 10) {
      await fingers('touchMove', [80, y]);
      await wait(0.05);
    }
    await wait(3);
    const after = await get(() => G.hero.p.slice());
    const metres = Math.hypot(after[0] - before[0], after[2] - before[2]);
    check(`a thumb on the left walks her forward, ${metres.toFixed(1)} m in three seconds`, metres > 2);
    await picture('phone-walking');

    await fingers('touchStart', [80, 430], await middle('#ta'));
    let struck = false;
    for (let i = 0; i < 12 && !struck; i++) {
      await wait(0.05);
      struck = await get(() => !!G.hero.cut && G.in.y > 0.5);
    }
    check('the other thumb strikes while she walks', struck);
    await fingers('touchEnd');
    await wait(0.8);
    check('lifting both stops her', await get(() => G.in.x === 0 && G.in.y === 0));

    const floor = await get(() => G.hero.p[1]);
    await fingers('touchStart', await middle('#tj'));
    let height = 0;
    for (let i = 0; i < 20; i++) {
      await wait(0.1);
      height = Math.max(height, (await get(() => G.hero.p[1])) - floor);
    }
    await fingers('touchEnd');
    check(`the wing jumps, ${height.toFixed(1)} m high`, height > 1);
    await wait(1);

    await fingers('touchStart', await middle('#td'));
    let dodged = false;
    for (let i = 0; i < 12 && !dodged; i++) {
      await wait(0.04);
      dodged = await get(() => G.hero.st === 'dodge');
    }
    await fingers('touchEnd');
    check('the pages dodge', dodged);

    const yaw = await get(() => G.cam.yaw);
    await fingers('touchStart', [260, 250]);
    for (let x = 260; x < 330; x += 9) {
      await fingers('touchMove', [x, 250]);
      await wait(0.05);
    }
    await fingers('touchEnd');
    await wait(0.5);
    check('a slide on the right turns the view', Math.abs((await get(() => G.cam.yaw)) - yaw) > 0.05);

    await tap(...(await middle('#pbtn')));
    await wait(0.8);
    check('the pause button pauses', await get(() => G.state === 'pause'));
    await picture('phone-pause');
  } catch (e) {
    check('it ran to the end: ' + e.message.split('\n')[0], false);
  }
  check('no errors', errors.length === 0);
  errors.slice(0, 20).forEach(e => console.log('          ', e.slice(0, 400)));
  await close();
  done();
})();
