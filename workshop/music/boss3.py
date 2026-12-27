# Mother Hush
from lib import *

A = "Dm|Dm|C#dim7|A7/C#|Bb/D|Gm|E7b9/G#|A7|Dm|Dm/C|Gm/Bb|Eb|Dm/A|A7|Bb|A7"
I_ = "Dm|Dm|Bbm|Bbm|Gm|Gm|A7|A7"
D_ = "Dm|Dm|Bb|C|Dm|Gm|A7sus|A7|Dm|Dm|Bb|Eb|Gm|Em7b5|A7|A7"
W = "Bbm|Bbm|Dm/A|Dm/A|Gm|Gm|Ebm/Gb|Ebm/Gb|Dm/F|Em7b5/G|Gm/Bb|C#dim7|Dm/A|Bb7/Ab|A7|A7"
T_ = "Bb|Bb|Eb|Eb|Gm|E7b9/G#|A7|A7"
s = Song(186, 3, 96, lilt=.015, seed=61, tail=10)
pg = s.prog('|'.join([I_, A, D_, A, W, A, T_]))
S = lambda a, b: sec(pg, a, b, 3)
at = lambda t, bar: [(b + bar * 3, d, p) for b, d, p in mel(t)[0]]
from themes import TH as G1, BM as G2

acc = [1, .58, .72, .9, .58, .75]
loud = ((0, 8, .76), (8, 24, .82), (24, 40, .84), (56, 72, .86), (72, 96, .92))
for a, b, v in loud:
    ost(s, S(a, b), 'vcspic', 38, [0, 0, 'o', 0, 's', 'f'], .5, v, acc, hum=.6)
    ost(s, S(a, b), 'cbspic', 33, [0, None, 0, 0, None, 0], .5, v, acc, hum=.6)
for a, b in ((8, 40), (56, 96)):
    ost(s, S(a, b), 'vaspic', 50, [0, 't', 'f', 'o', 'f', 't'], .5, .66, acc)
for a, b in ((8, 24), (72, 96)):
    ost(s, S(a, b), 'vnspic', 62, ['f', 'o', 's', 'f', 'o', 't'], .5, .66, acc)
for b, d, c in S(56, 72):
    v = voicing(chord(c)[0], None, 69, 86, 4)
    pat = [0, 1, 2, 3, 2, 1, 3, 2, 1, 2, 3, 1]
    for i in range(12):
        s.n('svnspic', b + i * .25, .2, v[pat[i]], .55 + .25 * (i % 4 == 0), hum=.6)
s.line('hn', at(G1, 8), .88, tr=-12)
s.line('tb', at(G1, 8), .8, tr=-24)
s.line('chf', at(G1, 8), .75)
s.line('vn', at(G1, 8), .7)
# Dies irae, the old chant of the dead, in the low brass and the men
DI = "F3:1 E3:1 F3:1|D3:3|E3:1 C3:1 D3:1|D3:3|F3:1 F3:1 G3:1|F3:1 E3:1 D3:1|C3:1 E3:1 F3:1|E3:3|F3:1 E3:1 F3:1|D3:3|D3:1 F3:1 G3:1|Bb3:2 G3:1|G3:1 A3:1 Bb3:1|Bb3:1 A3:1 G3:1|A3:3|C#4:3"
s.line('tb', at(DI, 24), .9)
s.line('chm', at(DI, 24), .9, tr=12)
s.line('hn', at(DI, 24), .85, tr=12)
s.line('tu', at(DI, 24), .8, tr=0)
s.line(
    'tb',
    at(DI, 24),
    .8,
    tr=0,
)
pad(s, S(24, 40), 'chf', 65, 81, 3, .6, sw=(.6, 1, .8, .4))
# the storm's eye: the lullaby itself, nearly whole
mb = at(G1, 40)
s.line('mbox', mb, .9, leg=False)
arp(s, S(40, 56), 'harp', 38, [0, 2, 3, 4, 5, 4], .5, .5, [1, .7, .8, .75, .85, .7])
pad(s, S(40, 56), 'glass', 63, 76, 1, .6)
bassline(s, S(40, 56), ['cb'], 33, dur=2.9, vel=.6)
pad(s, S(40, 56), 'vatrem', 53, 69, 2, .7, sw=(.5, .8, .8, .5))
for b, d, p in mb:
    if b >= 48 * 3:
        s.n('sop', b, d * .98, p[0], .8, off=0)
for br in range(40, 56):
    s.n('bd', br * 3, 1, 60, .62)
    s.n('bd', br * 3 + .5, 1, 60, .45)
roll(s, 'timp', 54 * 3, 56 * 3, .25, 45, .2, 1.)
s.n('cres', 53 * 3, 8, 60, .99)
s.n('bdroll', 54 * 3 - 1, 8, 60, .95)
s.line('hn', at(G2, 56), .88, tr=-12)
s.line('chf', at(G2, 56), .85)
s.line('tb', at(G2, 56), .75, tr=-24)
s.line('chm', at(G2, 56), .8, tr=-12)
s.line('hn', at(G1, 72), .98, tr=-12)
s.line('tb', at(G1, 72), .92, tr=-24)
s.line('tp', at(G1, 72), .7, tr=-12)
s.line('chf', at(G1, 72), .92)
s.line('chm', at(G1, 72), .92, tr=-12)
s.line('vn', at(G1, 72), .85)
s.line('glock', at(G1, 72), .6, leg=False)
for a, b, v in ((0, 8, .85), (8, 24, .66), (24, 40, .75), (56, 72, .7), (72, 96, .85)):
    pad(s, S(a, b), 'org', 50, 69, 4, v, sw=(1, 1, 1, .5))
    bassline(s, S(a, b), ['ped'], 36, dur=2.95, vel=v)
pad(s, S(88, 96), 'chf', 67, 81, 3, .9, sw=(.8, 1, .9, .4))
pad(s, S(88, 96), 'chm', 50, 65, 3, .9, sw=(.8, 1, .9, .4))
s.line('hn', at("D4:3|F4:3|G4:3|Bb4:3|D5:3|D5:3|C#5:3|E5:3", 88), .95, tr=-12)
for br in list(range(0, 40)) + list(range(56, 96)):
    tp = near(chord([q for q in pg if q[0] <= br * 3 + .01][-1][2])[1], 47)
    s.n('timp', br * 3, 1, tp, .95)
    hits(s, 'bd', [br], ((0, 1), ), .95)
    if br % 4 == 3:
        roll(s, 'timp', br * 3 + 1, br * 3 + 3, .25, tp, .4, 1.)
        roll(s, 'snr', br * 3 + 1, br * 3 + 3, .25, 60, .3, .95)
    else:
        hits(s, 'snr', [br], ((1, .55), (1.5, .35), (2, .7), (2.5, .4)), .72)
hits(
    s, 'giant',
    list(range(0, 40, 2)) + list(range(56, 96, 2)), ((0, .95), (2, .6), (3, .85), (4.5, .65), (5, .85)), .95)
hits(s, 'anv',
     list(range(24, 40)) + list(range(72, 96)), ((1, .7), (2, .9)), .9)
for br in (0, 8, 24, 56, 72, 88):
    s.n('clash', br * 3, 3, 60, .98)
    s.n('gong', br * 3, 3, 60, .9)
    s.n('tub', br * 3, 6, 62, .98)
for br in (16, 32, 64, 80):
    s.n('susp', br * 3, 3, 60, .9)
    s.n('tub', br * 3, 6, 57, .9)
for br in (6, 22, 38, 70, 86, 94):
    s.n('cres', br * 3, 6, 60, .7)
finish(
    s, 'boss3', {'a': ('', -15)}, {'chords': [[q[0], q[2]] for q in pg], 'key': 'Dm'}, kbps=144, irn='cath', wet=.7,
    send={'low': .08, 'perc': .16, 'str': .22, 'brass': .26}, bal={
        'a': {
            'hn': -21.5, 'tb': -23, 'chf': -21.5, 'chm': -22.5, 'org': -24.5, 'vn': -24.5, 'svnspic': -25, 'mbox': -20,
            'sop': -23, 'harp': -26, 'glock': -32, 'tub': -26
        }
    })
