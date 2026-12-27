/* Serves this folder and opens the game in a browser nobody sees. It draws without a graphics card, which works
   everywhere but is slow. The three tests share it. */
'use strict';
const fs = require('fs');
const http = require('http');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.join(__dirname, '..');
const OUT = path.join(__dirname, 'out');
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2',
  '.mp3': 'audio/mpeg',
};

const serve = () =>
  new Promise(ready => {
    const server = http.createServer((request, response) => {
      const name = decodeURIComponent(request.url.split('?')[0]);
      const file = path.join(ROOT, name === '/' ? 'index.html' : name);
      fs.readFile(file, (missing, data) => {
        response.writeHead(missing ? 404 : 200, {
          'content-type': TYPES[path.extname(file)] || 'application/octet-stream',
        });
        response.end(data);
      });
    });
    server.listen(0, '127.0.0.1', () => ready(server));
  });

/* These run inside the page, for tests that move the game's clock by hand. */
const byHand = () => {
  // the same dice every time
  let seed = 7;
  Math.random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

  // the game sets window.G when it starts. From then on its own clock stands still
  let game;
  Object.defineProperty(window, 'G', {
    configurable: true,
    get: () => game,
    set: g => {
      game = g;
      g.hold = true;
    },
  });

  /* lets the game run for some seconds without drawing it. each() comes before every sixtieth, and ends it by returning true */
  window.run = (seconds, each) => {
    const draw = G.draw;
    G.draw = () => {};
    for (let i = Math.round(seconds * 60); i > 0; i--) {
      if (each && each()) break;
      G.tick(1 / 60);
    }
    G.draw = draw;
  };

  /* draws one picture and counts the points in it that are no number at all. They would show as black or white blocks */
  window.brokenPixels = () => {
    const gfx = G.gfx;
    gfx.scale = 1;
    G.draw();
    const { width, height } = gfx.main;
    const half = new Uint16Array(width * height * 4);
    gfx.r.readRenderTargetPixels(gfx.main, 0, 0, width, height, half);
    let broken = 0;
    for (let i = 0; i < half.length; i += 4) {
      if ((half[i] & 0x7c00) === 0x7c00 || (half[i + 1] & 0x7c00) === 0x7c00 || (half[i + 2] & 0x7c00) === 0x7c00)
        broken++;
    }
    return broken;
  };
};

/* opens the title screen. errors collects everything the page complains about */
exports.open = async ({ width = 480, height = 270, touch = false, hand = true, save } = {}) => {
  const server = await serve();
  const browser = await chromium.launch({
    args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'],
  });
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: touch, isMobile: touch });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  page.on('requestfailed', r => errors.push('did not arrive: ' + r.url()));
  if (hand) {
    await page.addInitScript(byHand);
    await page.addInitScript({ path: path.join(__dirname, 'player.js') });
  }
  if (save) await page.addInitScript(s => localStorage.setItem('lullabane.v1', s), JSON.stringify(save));
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  const until = (state, seconds = 120) =>
    page.waitForFunction(s => window.G && G.state === s && !G.busy, state, { timeout: seconds * 1000, polling: 100 });
  await until('title');
  return {
    page,
    errors,
    until,
    /* opens a place at one of its candles. ck -1 is its beginning, with the story before it */
    play: async (place, candle) => {
      await page.mouse.click(5, 5);
      await page.evaluate(([lv, ck]) => void G.play(lv, ck), [place, candle]);
      await until('play');
    },
    picture: async name => {
      fs.mkdirSync(OUT, { recursive: true });
      await page.screenshot({ path: path.join(OUT, name + '.jpg'), type: 'jpeg', quality: 88 });
    },
    close: async () => {
      await browser.close();
      server.close();
    },
  };
};

/* prints one line for every check, and knows at the end whether all of them held */
exports.checklist = () => {
  let failed = 0;
  return {
    check: (what, held) => {
      if (!held) failed++;
      console.log(held ? 'ok      ' : 'FAILED  ', what);
    },
    done: () => {
      console.log(failed ? `${failed} failed` : 'all good');
      process.exitCode = failed ? 1 : 0;
    },
  };
};
