# Lullabane

A dark gothic fairytale action game that runs in a phone or desktop browser.

**[Play it in your browser](https://fan-zhu.com/Lullabane/)**, on a phone or a computer. Nothing to install, and better with headphones.

The winter Wren went quiet, the house of Marrow stopped its clocks and forbade all music. Her sister Ottilie kept one thing back: a music box with a broken tooth. On the longest night she winds it anyway. The tune plays downward, and she goes with it, through three nightmares, to bring back the voices the lullaby has lost.

![Ottilie on the path into the Weeping Garden, under a full moon](docs/garden.jpg)

| | |
| --- | --- |
| ![The title screen](docs/title.jpg) | ![A road of piano keys through the House Unwound](docs/house.jpg) |
| ![The rose window over the black water of the Drowned Choir](docs/choir.jpg) | ![Fighting the Topiarist](docs/topiarist.jpg) |
| ![Fighting the Governess on her clock](docs/governess.jpg) | ![Fighting Mother Hush under the rose window](docs/mother-hush.jpg) |

## What's in it

- **Three movements:** the Weeping Garden, the House Unwound and the Drowned Choir. Each has its own creatures, puzzles and music, and someone waiting at the end of it.
- **A blade that plays along.** It is the broken tooth of the music box. Every cut sounds a note of the chord the music is on, and leaves a stave in the air. Five in a row make a phrase.
- **Dodge at the last moment** and time holds its breath, just long enough to cut back.
- **Moths** go after what the blade can't reach. The **Requiem** fills up as Ottilie fights, and turns the whole picture into an engraving in black, bone and red.
- **An orchestral score** in layers. A second one comes in when a fight starts and leaves when it's over, and every voice she brings back joins the music on the title screen. You can also just listen, under The score.
- **Light like a film.** Wet stone and black water mirror what stands over them, moonlight falls through the mist in shafts, lamps and candles glow, and each place has its own film colors.
- **Edges hold her.** Walking, running and fighting never carry her over the edge. Only a jump does, and a fall costs nothing.
- **Things to find:** 110 notes, and nine pages from Wren's diary.

![Mother Hush during the Requiem, drawn as an engraving](docs/requiem.jpg)

## Run your own copy

There is nothing to build. The game loads its music, pictures and models as separate files, so it needs a small web server rather than a double click:

```sh
git clone https://github.com/FanZhu1998/Lullabane.git
cd Lullabane
python3 -m http.server 8000
```

Then open <http://localhost:8000>. To play on a phone, connect it to the same Wi-Fi and open `http://` followed by your computer's network address and `:8000`.

Everything it needs is in the repository, so it also works offline. It needs WebGL 2, and it's better with headphones. How far you got stays in your own browser.

When a phone can't keep up, the game gives up a little sharpness first, then the mirrors. If it still stutters, choose Settings, Picture, Light.

## Controls

<p align="center">
  <img src="docs/phone-garden.jpg" width="30%" alt="The Weeping Garden on a phone">
  <img src="docs/phone-house.jpg" width="30%" alt="The House Unwound on a phone">
  <img src="docs/phone-choir.jpg" width="30%" alt="The Drowned Choir on a phone">
</p>

| | Touch | Keyboard and mouse | Gamepad |
| --- | --- | --- | --- |
| Walk | Slide on the left half | <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> or arrow keys | Left stick |
| Look around | Slide on the right half | Drag with the middle button | Right stick |
| Cut | The blade | Click or <kbd>J</kbd> | X |
| Jump, and again in the air | The wing | <kbd>Space</kbd> | A |
| Glide | Hold the wing while falling | Hold <kbd>Space</kbd> while falling | Hold A while falling |
| Dodge | The pages | <kbd>Shift</kbd> | B or right bumper |
| Send moths | The moth | <kbd>K</kbd> or right click | Y or left trigger |
| Requiem, once it is full | The key | <kbd>Q</kbd> | Right trigger or left bumper |
| Pause | Top right corner | <kbd>Esc</kbd> | Start |

Settings has three kinds of nightmare: Gentle, Faithful and Cruel.

## What is where

| | |
| --- | --- |
| `index.html` | The page: titles, menus, captions and buttons |
| `js/main.js` | The clock, the rules and the scenes |
| `js/text.js` | Every word in the game |
| `js/hero.js`, `heroanim.js` | Ottilie: what she can do, and how she moves |
| `js/foes.js`, `bosses.js`, `haz.js` | Everyone she meets, and everything that can hurt her |
| `js/stage.js`, `level.js`, `special.js`, `props.js`, `blocks.js` | The three places: floors and walls, triggers, puzzles, things that move |
| `js/grow.js` | Grass, ivy, roses, petals, books and floating candles, set out by rule and drawn many at a time |
| `js/gfx.js`, `air.js`, `env.js`, `grade.js` | The picture: light, mirrors, mist and moonbeams, reflections, film colors |
| `js/fx.js`, `marks.js` | What a blow leaves behind |
| `js/actor.js` | Skinned figures, with cloth and hair that swing |
| `js/cam.js` | The camera |
| `js/audio.js` | The score, and the blade that plays along with it |
| `js/input.js`, `ui.js`, `load.js` | Touch, keys and gamepad; what is written over the picture; loading |
| `data/`, `tex/`, `img/` | Buildings and figures, what they are made of, and the story pictures |
| `snd/` | Music and sounds |
| `test/` | Tests that play the game |
| `workshop/` | The scripts that made the art and the music |

`js/` is plain JavaScript modules: edit a file and reload.

## The workshop

The art and the score are made by scripts too. The ones in [`workshop/`](workshop) build the three places and light them, drape Ottilie's dress, sculpt the enemies, paint every surface and play the score. [`workshop/README.md`](workshop/README.md) says which script makes what, and how to run them.

## Test

```sh
npm install
npx playwright install chromium
npm test
```

It has three parts, and draws without a graphics card, so together they take about ten minutes:

- `npm run touch` plays with two fingers on a phone-sized screen, from the title into the garden.
- `npm run edges` sends her outward from the rim of every floor, in seven ways, and makes sure she never falls. Then it drops her on purpose, and makes sure that costs nothing.
- `npm run play` plays the whole game by itself, from Begin to Fine.

## Credits

- **Music:** composed for this game and rendered from recorded instruments: [Versilian Studios Chamber Orchestra 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) and the [Versilian Community Sample Library](https://github.com/sgossner/VCSL) (both CC0), and [Sonatina Symphonic Orchestra](https://github.com/peastman/sso) by Mattias Westlund ([CC Sampling Plus 1.0](https://creativecommons.org/licenses/sampling+/1.0/)).
- **Ottilie's head:** ["Isabelle"](https://sketchfab.com/3d-models/isabelle-58e7fb2bc54846d2bc5a44763f511adf) by [David Marín](https://sketchfab.com/louten), under the [Creative Commons Attribution 4.0 licence](https://creativecommons.org/licenses/by/4.0/). Changed for this game: it was set on her shoulders, its hair was dyed, its pointed ears were swapped for human ones, and it was made lighter and given joints so that she can blink and her hair can swing.
- **Figures:** everyone else, and the rest of Ottilie, sculpted from the [MakeHuman](https://github.com/makehumancommunity/makehuman) base mesh (CC0).
- **Letters:** [Grenze Gotisch](https://fonts.google.com/specimen/Grenze+Gotisch) by Omnibus-Type, and [IM Fell DW Pica](https://fonts.google.com/specimen/IM+Fell+DW+Pica) from the Fell Types digitised by Igino Marini (both SIL Open Font License).
- **3D engine:** [three.js](https://threejs.org) (MIT License).

Everything else was made for this game, nearly all of it by the code in this repository. [The workshop](workshop#ottilie) says what isn't.
