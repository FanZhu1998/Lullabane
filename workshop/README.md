# The workshop

Everything in the game that is not written by hand: the buildings, the figures, their surfaces, the story pictures, the name on the title screen and the score. The one exception is [Ottilie](#ottilie), whose head comes from another artist. The game does not need any of this to run. It is here to be read, and to be changed.

## Run it

You need Python 3.13, git, [ffmpeg](https://ffmpeg.org) and a C compiler.

```sh
pip install -r workshop/requirements.txt
sh workshop/fetch.sh     # what the scripts start from, about 3.5 GB, most of it recorded instruments
sh workshop/build.sh     # all of it, in about 11 minutes on two cores
```

`build.sh` can also make one part: `sh workshop/build.sh figures`, or `surfaces`, `places`, `marks`, `pictures`, `lettering`, `music`. To leave the game's own files alone, name another folder, and the new pieces go into a copy of the game there: `GAME=/tmp/try sh workshop/build.sh marks`.

On the Linux machine where they were made, with the listed versions, this gives exactly the files that are already here, byte for byte, apart from [Ottilie](#ottilie) and the two story pictures she is in. Elsewhere small things may differ: the last digit of a number on another processor, or the numerals on the clocks, which use the computer's own serif font.

## Where it starts

Two things were not made here, and `fetch.sh` gets them from their makers:

- the [MakeHuman](https://github.com/makehumancommunity/makehuman) base mesh (CC0), a plain human figure that every body and face is modelled over
- recordings of single notes: [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) and [VCSL](https://github.com/sgossner/VCSL) (CC0), and [Sonatina Symphonic Orchestra](https://github.com/peastman/sso) by Mattias Westlund ([CC Sampling Plus 1.0](https://creativecommons.org/licenses/sampling+/1.0/))

## The three places

| | makes |
| --- | --- |
| `art/surfaces.py`, `sheets.py` | What everything is made of: stone, bark, wallpaper, velvet, stained glass. Each is drawn as color, slope, roughness and height, then packed into `tex/` |
| `art/garden.py`, `house.py`, `choir.py` | The three places, piece by piece, with where to walk, who waits where and how the camera looks |
| `art/kit.py`, `rooms.py` | What they are built from: arches, tracery, fences, graves, candelabra; furniture for the house |
| `art/statues.py` | The hooded stone mourners |
| `art/bake.py` | Lamplight, worked out once for every corner, with shadows and one bounce |
| `art/shrink.py` | Smaller files, in `data/` |

## The figures

| | makes |
| --- | --- |
| `art/hero.py` | Ottilie, from `hero_head.py`, `hero_hair.py`, `hero_dress.py` and `hero_gear.py` |
| `art/face.py` | Her face, from a table of proportions in millimetres |
| `art/hero_base.py`, `skeleton.py`, `shape.py` | Her body, its bones, and how skin follows them |
| `art/foe_*.py` | The eight she fights. `foekit.py` holds what they share: porcelain, clay, jointed hands, robes, lace, roses and bark |
| `art/doll.py` | The head that all the porcelain faces are cast from |
| `art/sculpt.py`, `cloth.c` | The table they are made on: cloth that falls over a body, fine shapes turned into relief on coarse ones, and packing for the game |

### Ottilie

`hero.py` still makes her as she first was, with a face and long hair of her own. Since January 2027 she wears another head: "Isabelle" by David Marín ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), fitted to this body, with a shorter back and neck. The scripts that fitted it are not in this repository.

So these files are not what the workshop makes: `data/hero.js`, `tex/hero_col.webp`, `tex/hero_nrm.webp`, `img/plate2.webp` and `img/plate3.webp`. `build.sh`, and its parts `figures` and `pictures`, would write the first Ottilie over them. Name another folder with `GAME=` to keep them.

## The rest

| | makes |
| --- | --- |
| `art/marks.py` | The marks a blow leaves: pen strokes over a stave, a rose window, engraved rays, cracks, thrown ink |
| `art/plates.py` | The three story pictures. `art/plates/` holds views of Ottilie and the music box, drawn by the game itself, that are painted over and pasted in |
| `wordmark.py` | The name on the title screen, in `index.html` |
| `sizes.py` | `js/sizes.js`, for an honest loading line |

## The score

| | |
| --- | --- |
| `music/bank.py` | The orchestra: which recordings make up each instrument, where every note starts and how loud it is |
| `music/engine.py` | The players and the hall: notes, dynamics, echo and mastering, and two instruments made by calculation, the music box and the distant soprano |
| `music/lib.py` | Ways of writing for them: held chords, broken chords, basses, off-beats |
| `music/themes.py` | The lullaby itself. The whole score leaves out its last note until the ending |
| `music/title.py`, `garden.py`, `house.py`, `choir.py` | The title music and the three places. Each place has a second layer for its fights |
| `music/boss1.py`, `boss2.py`, `boss3.py`, `requiem.py`, `ending.py` | The Topiarist, the Governess, Mother Hush, the Requiem and the ending |
| `music/sfx.py` | Every sound effect, and the air of each place |
| `music/score.py` | `snd/score.json`: tempo, chords and length of each piece, so that the blade can play along |
