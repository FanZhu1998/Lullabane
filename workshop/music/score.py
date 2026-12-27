# Gathers what the game has to know about each piece, its tempo, chords and length, into snd/score.json
import json
from bank import GAME, MADE

PIECES = 'boss3 garden requiem_D title boss2 requiem_A house ending choir requiem_G sfx boss1'.split()
score = {name: json.load(open(f'{MADE}/{name}.json')) for name in PIECES}
open(GAME + '/snd/score.json', 'w').write(json.dumps(score, separators=(',', ':')))
print(len(score), 'pieces')
