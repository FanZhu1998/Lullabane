#!/bin/sh
# Makes again everything in the game that is not written by hand. Needs python3 with workshop/requirements.txt, ffmpeg,
# a C compiler, and what workshop/fetch.sh fetches.
#   sh workshop/build.sh                      all of it
#   sh workshop/build.sh figures              or some of it: surfaces, places, marks, figures, pictures, lettering, music
#   GAME=/tmp/try sh workshop/build.sh marks  the same in a copy of the game in that folder, to leave this one alone
set -e
if [ -n "$GAME" ]; then
  mkdir -p "$GAME"
  GAME=$(cd "$GAME" && pwd)
  export GAME
fi
cd "$(dirname "$0")"
MADE=${MADE:-$PWD/made}
export MADE
mkdir -p "$MADE"
if [ -n "$GAME" ] && [ ! -f "$GAME/index.html" ]; then # the copy
  for piece in index.html js lib fonts data tex img snd; do cp -R "../$piece" "$GAME/"; done
fi

# cloth and texture work, too slow for Python
cloth() { [ "$MADE/cloth.so" -nt art/cloth.c ] || cc -O3 -march=native -ffast-math -shared -fPIC -o "$MADE/cloth.so" art/cloth.c -lm; }

for part in ${*:-surfaces places marks figures pictures lettering music}; do
  case $part in
    surfaces) # tex/garden_*, house_*, choir_* and fine
      python3 art/surfaces.py
      python3 art/sheets.py
      ;;
    places) # data/garden.js, house.js and choir.js. Needs the surfaces, for how much light each throws back
      [ -f "$MADE/surfaces/wall.npz" ] || python3 art/surfaces.py
      cloth
      python3 art/statues.py
      for place in garden house choir; do python3 art/$place.py; done
      python3 art/shrink.py
      ;;
    marks) python3 art/marks.py ;; # tex/fx
    figures) # data/ and tex/ for Ottilie and everyone she meets
      cloth
      python3 art/hero.py
      for foe in wick mourner raven dancer chorister topiarist governess hush; do python3 art/foe_$foe.py; done
      ;;
    pictures) python3 art/plates.py ;;  # img/
    lettering) python3 wordmark.py ;;   # the name, in index.html
    music) # snd/
      [ -f "$MADE/recordings.json" ] || python3 music/bank.py
      for piece in title garden house choir boss1 boss2 boss3 requiem ending sfx score; do python3 music/$piece.py; done
      ;;
    *) echo "Which part: surfaces, places, marks, figures, pictures, lettering or music?" && exit 1 ;;
  esac
done
python3 sizes.py
