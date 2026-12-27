# The Drowned Choir, with a second layer for the fights
from lib import *

P = "Am|F|Dm/F|E|Am/C|Bb|E7sus|E7"
Q = "Cm|Ab|Fm/Ab|G|Am|Dm/F|Bb|E7"
s = Song(72, 4, 32, seed=51, tail=12)
pg = s.prog('|'.join([P, P, Q, P]))
S = lambda a, b: sec(pg, a, b, 4)
at = lambda t, bar: [(b + bar * 4, d, p) for b, d, p in mel(t)[0]]
T1 = "E5:3 C5:1|F5:1 E5:1 C5:2|D5:3 A4:1|B4:2 G#4:2|E5:3 C5:1|F5:1 D5:1 Bb4:2|A4:2 B4:2|G#4:4"
T2 = "G5:3 Eb5:1|Ab5:1 G5:1 Eb5:2|F5:3 C5:1|D5:2 B4:2|E5:3 C5:1|F5:1 E5:1 D5:2|F5:2 D5:2|E5:2 G#5:2"
s.stem = 'a'
pad(s, S(0, 16), 'orgq', 48, 67, 4, .5, sw=(1, 1, 1, .5))
bassline(s, S(0, 32), ['cb'], 33, dur=3.95, vel=.5)
bassline(s, S(8, 32), ['ped'], 33, dur=3.95, vel=.45)
for b, d, p in at(T1, 0):
    s.n('sop', b, d * .98, p[0], .7, off=0)
pad(s, S(8, 16), 'chf', 64, 79, 3, .5, sw=(.6, 1., .7, .5))
pad(s, S(8, 16), 'chm', 48, 64, 3, .5, sw=(.6, 1., .7, .5))
s.line('svc', at(T1, 8), .75, tr=-12, arc=.12)
pad(s, S(16, 24), 'chf', 65, 81, 3, .68, sw=(.6, 1., .75, .5))
pad(s, S(16, 24), 'chm', 48, 65, 3, .62, sw=(.6, 1., .75, .5))
s.line('vn', at(T2, 16), .62, arc=.15)
s.line('va', at(T2, 16), .55, tr=-12, arc=.15)
pad(s, S(16, 32), 'vc', 43, 60, 3, .5)
pad(s, S(16, 32), 'orgq', 48, 67, 4, .6, sw=(1, 1, 1, .5))
for b, d, p in at(T1, 24):
    s.n('sop', b, d * .98, p[0] + (0), .8, off=1)
pad(s, S(24, 32), 'chf', 64, 79, 3, .6, sw=(.6, 1., .7, .5))
pad(s, S(24, 32), 'chm', 48, 64, 3, .6, sw=(.6, 1., .7, .5))
s.line('svn', at(T1, 24), .5, tr=12, arc=.1)
# drowned bells and dripping glass
for br in range(0, 32, 4):
    c = [q for q in pg if q[0] == br * 4][0][2]
    r = near(chord(c)[0][0], 62 if br % 8 == 0 else 57)
    s.n('tub', br * 4, 8, r, .8 if br % 8 == 0 else .5)
    if br % 8 == 4:
        s.n('tub2', br * 4 + 2, 8, near(chord(c)[0][2], 69), .5)
rr = np.random.default_rng(4)
for br in range(32):
    c = [q for q in pg if q[0] <= br * 4 + .01][-1][2]
    v = voicing(chord(c)[0], None, 79, 96, 4)
    for k in range(3):
        s.n('cel', br * 4 + rr.choice([.5, 1, 1.5, 2, 2.5, 3, 3.5]), 2, int(rr.choice(v)), .32)
    if br % 2:
        s.n('harp', br * 4 + 3, 2, v[0] - 12, .4)
        s.n('harp', br * 4 + 3.5, 2, v[1] - 12, .4)
pad(s, S(0, 32), 'glass', 63, 76, 1, .5)
s.n('cbow', 32, 8, 60, .6)
s.n('cbow', 92, 8, 60, .6)
s.stem = 'b'
acc = [1, .5, .7, .55, .9, .5, .75, .6]
for a, b, v in ((0, 8, .7), (8, 16, .76), (16, 24, .8), (24, 32, .88)):
    ost(
        s, S(a, b), 'vcspic', 36,
        ['t', 2, 't', 0, 'o', 'f', 0, 0] if a in (0, 24) else [0, 0, 'o', 0, 's', 'f', 0, 'f'], .25, v, acc, hum=.6)
    ost(s, S(a, b), 'cbspic', 31, [0, None, 0, None, 0, None, 0, 0], .25, v, acc, hum=.6)
ost(s, S(4, 32), 'vaspic', 50, ['f', 'o', 'f', 't'], .25, .58, [1, .6, .8, .6])
ost(s, S(16, 32), 'vnspic', 62, ['o', 'f', 't', 'f'], .25, .58, [1, .6, .8, .6])
D = "C4:.5 B3:.5 C4:.5 A3:2.5|C4:.5 B3:.5 C4:.5 A3:2.5|D4:.5 C4:.5 D4:.5 A3:2.5|B3:1 A3:1 G#3:2|C4:.5 B3:.5 C4:.5 A3:2.5|D4:.5 C4:.5 D4:.5 Bb3:2.5|A3:1 B3:1 D4:2|G#3:2 B3:2"
s.line('tb', at(D, 0), .72)
s.line('tb', at(D, 8), .8)
s.line('hn', at(D, 8), .8, tr=0)
s.line('tb', at(D, 24), .9)
s.line('hn', at(D, 24), .9)
s.line('tp', at(D, 24), .6, tr=12)
s.line('hn', at(T2, 16), .88, tr=-12)
s.line('tb', at(T2, 16), .78, tr=-12)
pad(s, S(0, 32), 'chm', 48, 65, 3, .8, sw=(.8, 1.1, .8, .3))
pad(s, S(8, 32), 'chf', 65, 81, 3, .82, sw=(.8, 1.1, .8, .3))
for a, b, v in ((8, 16, .6), (16, 32, .78)):
    pad(s, S(a, b), 'org', 50, 69, 4, v, sw=(1, 1, 1, .5))
    bassline(s, S(a, b), ['ped'], 33, dur=3.95, vel=v)
for br in range(32):
    tp = near(chord([q for q in pg if q[0] <= br * 4 + .01][-1][2])[1], 45)
    hits(s, 'bd', [br], ((0, 1), (.75, .55), (2, .85), (2.75, .55)), .88)
    hits(s, 'giant', [br], ((0, .85), (1, .5), (1.5, .55), (2, .8), (3, .55), (3.5, .75)), .8)
    for q, v in ((0, .9), (1.5, .6), (2, .75), (3.5, .6)):
        s.n('timp', br * 4 + q, 1, tp, v)
    hits(s, 'stick', [br], [(k * .25, (.7 if k % 4 == 2 else .38)) for k in range(16)], .6)
    if br % 4 == 3:
        roll(s, 'timp', br * 4 + 3, br * 4 + 4, .125, tp, .4, 1.)
        roll(s, 'snr', br * 4 + 2, br * 4 + 4, .125, 60, .25, .9)
for b, d, c in pg:
    v = voicing(chord(c)[0], None, 72, 86, 2)
    for p in v:
        s.n('vntrem', b, 3.9, p, .8, sw=(.5, .8, 1., .6))
for br in (0, 8, 16, 24):
    s.n('clash', br * 4, 3, 60, .95)
    s.n('gong', br * 4, 3, 60, .75)
    s.n('tub', br * 4, 8, near(chord([q for q in pg if q[0] == br * 4][0][2])[0][0], 60), .95)
for br in (4, 12, 20, 28):
    s.n('susp', br * 4, 3, 60, .8)
for br in (7, 15, 23, 31):
    s.n('cres', br * 4, 4, 60, .7)
finish(
    s, 'choir', {'a': ('_a', -18.5), 'b': ('_b', -16.5)}, {'chords': [[q[0], q[2]] for q in pg], 'key': 'Am'},
    irn='cath', wet=.95, bal={
        'a': {'sop': -21.5, 'svc': -20.5, 'chf': -23.5, 'chm': -25, 'orgq': -26, 'tub': -24, 'svn': -25, 'vn': -23.5},
        'b': {'chf': -21.5, 'chm': -23, 'org': -24.5, 'tb': -22.5, 'hn': -22.5}
    }, send={'low': .08, 'perc': .14, 'str': .24})
