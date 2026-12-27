# The Topiarist
from lib import *

A = "Dm|Dm|C#dim7|A7/C#|Bb/D|Gm|E7b9/G#|A7| Dm|Dm/C|Gm/Bb|Eb|Dm/A|A7|Bb|A7"
I_ = "Dm|Dm|Eb/G|Dm|Dm|Dm|Bb|A7"
B_ = "Fm|Fm|Dm|Dm|Bbm|Bbm|Gm|Gm|Ebm|Ebm|Cm|Cm|A7|A7|Bb7/Ab|A7"
K_ = "Dm|Dm|Bbm|Bbm|Dm|Dm|A7|A7"
T_ = "Eb|Eb|Dm|Dm|Gm|Em7b5/G|A7|A7"
TH = "A4:2 F4:1|Bb4:1 A4:1 F4:1|G4:2 E4:1|A4:1 G4:1 E4:1|F4:2 D4:1|G4:1 F4:1 D4:1|E4:1 F4:1 G#4:1|A4:3|A4:2 F4:1|Bb4:1 A4:1 F4:1|D5:2 Bb4:1|Eb5:1 D5:1 Bb4:1|A4:1 G4:1 F4:1|E4:2 C#4:1|D4:3|C#4:3"
BL = "C5:2 Ab4:1|Db5:1 C5:1 Ab4:1|A4:2 F4:1|Bb4:1 A4:1 F4:1|F5:2 Db5:1|Gb5:1 F5:1 Db5:1|D5:2 Bb4:1|Eb5:1 D5:1 Bb4:1|Bb4:2 Gb4:1|B4:1 Bb4:1 Gb4:1|G5:2 Eb5:1|Ab5:1 G5:1 Eb5:1|E5:2 C#5:1|G5:1 E5:1 C#5:1|D5:1 F5:1 G#5:1|A5:3"
s = Song(176, 3, 72, lilt=.02, seed=21)
pg = s.prog('|'.join([I_, A, B_, K_, A, T_]))
S = lambda a, b: sec(pg, a, b, 3)
at = lambda t, bar: [(b + bar * 3, d, p) for b, d, p in mel(t)[0]]
acc = [1, .6, .72, .92, .6, .72]
for a, b, v in ((0, 8, .72), (8, 24, .78), (24, 40, .8), (48, 72, .86)):
    ost(s, S(a, b), 'vcspic', 38, [0, 0, 1, 0, 'o', 'f'] if a == 0 else [0, 0, 'o', 0, 's', 'f'], .5, v, acc)
    ost(s, S(a, b), 'cbspic', 33, [0, None, 0, None, 0, 0], .5, v, [1, 1, .7, 1, .8, .5])
ost(s, S(4, 40), 'vaspic', 50, [0, 't', 'f', 0, 't', 'f'], .5, .62, acc)
ost(s, S(48, 72), 'vaspic', 50, [0, 't', 'f', 0, 't', 'f'], .5, .7, acc)
ost(s, S(8, 24), 'vnspic', 62, ['f', None, 'o', 'f', None, 'o'], .5, .55, acc)
ost(s, S(48, 72), 'vnspic', 62, ['f', 'o', 's', 'f', 'o', 't'], .5, .66, acc)
# solo violin fury: sixteenths over the wandering minors
for b, d, c in S(24, 40):
    v = voicing(chord(c)[0], None, 67, 84, 4)
    pat = [0, 1, 2, 3, 2, 1, 3, 2, 1, 2, 3, 1]
    for i in range(12):
        s.n('svnspic', b + i * .25, .2, v[pat[i]] + (0 if i < 8 else 0), .55 + .25 * (i % 4 == 0), hum=.6)
s.line('hn', at(TH, 8), .8, sw=(.75, 1, .9, .4))
s.line('tb', at(TH, 8), .7, tr=-12)
s.line('hn', at(TH, 48), .9, sw=(.75, 1, .9, .4))
s.line('tb', at(TH, 48), .85, tr=-12)
s.line('tp', at(TH, 48), .6)
s.line('vn', at(TH, 48), .8, tr=12)
s.line('chf', at(TH, 48), .8, tr=12)
s.line('chm', at(TH, 48), .8, tr=0)
s.line('chm', [(b, d, [p - 12 for p in ps]) for b, d, ps in at(BL, 24)], .7)
s.line('hn', at(BL, 24), .7, tr=-12)
for a, b, v in ((0, 8, .7), (8, 24, .6), (48, 72, .75)):
    pad(s, S(a, b), 'org', 50, 69, 4, v, sw=(1, 1, 1, .5))
    bassline(s, S(a, b), ['ped'], 36, dur=2.95, vel=v)
bassline(s, S(24, 40), ['tu'], 29, dur=2.8, vel=.8)
# the clearing: ticks, tremolo, a scrap of the lullaby
pad(s, S(40, 48), 'vctrem', 43, 60, 3, .8, sw=(.5, .8, 1., .7))
pad(s, S(40, 48), 'vntrem', 68, 82, 2, .8, sw=(.4, .7, 1., .8))
bassline(s, S(40, 48), ['cb'], 33, dur=2.9, vel=.7)
s.line(
    'mbox',
    mel("A5:2 F5:1|Bb5:1 A5:1 F5:1|F5:2 Db5:1|Gb5:1 F5:1 Db5:1|A5:2 F5:1|Bb5:1 A5:1 F5:1|G5:1 E5:1 C#5:1|r:3", 120)[0],
    .8, leg=False)
for k in range(24):
    s.n('wood', 120 + k, .2, 60, .7 if k % 3 == 0 else .4)
for a, b, v in ((0, 8, .8), (8, 24, .85), (24, 40, .85), (48, 72, .95)):
    hits(s, 'bd', range(a, b), ((0, 1), ), v)
    hits(s, 'giant', range(a, b, 2), ((0, .9), (2, .6), (3, .8), (4.5, .6), (5, .8)), v)
hits(s, 'anv', range(8, 24), ((1, .6), (2, .8)), .8)
hits(s, 'anv', range(48, 72), ((1, .7), (2, .9)), .9)
for br in list(range(0, 40)) + list(range(48, 72)):
    tp = near(chord([q for q in pg if q[0] <= br * 3 + .01][-1][2])[1], 47)
    s.n('timp', br * 3, 1, tp, .9)
    if br % 4 == 3:
        roll(s, 'timp', br * 3 + 1, br * 3 + 3, .25, tp, .4, 1.)
    if br % 4 == 3:
        roll(s, 'snr', br * 3 + 1, br * 3 + 3, .25, 60, .3, .9)
    else:
        hits(s, 'snr', [br], ((1, .55), (1.5, .35), (2, .65)), .7)
roll(s, 'timp', 141, 144, .25, 45, .3, 1.)
s.n('cres', 138, 6, 60, .99)
s.n('bdroll', 138, 6, 60, .9)
for br in (0, 8, 24, 48, 64):
    s.n('clash', br * 3, 3, 60, .95)
    s.n('gong', br * 3, 3, 60, .8)
for br in (16, 32, 56, 68):
    s.n('susp', br * 3, 3, 60, .9)
for br in range(8, 24, 2):
    v = voicing(chord([q for q in pg if q[0] == br * 3][0][2])[0], None, 50, 66, 3)
    for i, p in enumerate(v):
        s.n(['tbst', 'hnst', 'tbst'][i], br * 3 + 4.5, .5, p, .8)
        s.n(['tbst', 'hnst', 'tbst'][i], br * 3 + 5, .5, p, .9)
finish(
    s, 'boss1', {'a': ('', -15.5)}, {'chords': [[q[0], q[2]] for q in pg], 'key': 'Dm'}, kbps=144,
    bal={'a': {'hn': -21.5, 'tb': -23.5, 'chm': -23, 'chf': -23, 'vn': -25, 'svnspic': -24, 'org': -25, 'mbox': -24}})
