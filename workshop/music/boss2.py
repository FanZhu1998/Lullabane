# The Governess
from lib import *

A = "Gm|Gm|Ab/C|Gm|Cm/Eb|Gm/D|Eb|D7"
Bq = "G|G|Cm/G|G|G|Eb/G|Cm|D7"
C_ = "C#dim7|D7|Ebdim7|E7b9|Fm|Fm/Ab|D7b9|D7"
Z = "Eb|F#dim7|D7|D7"
s = Song(164, 4, 52, seed=41)
pg = s.prog('|'.join(["Gm|Gm|Ab/C|D7", A, A, Bq, C_, "Gm|Ebm|Gm|D7", A, Z]))
S = lambda a, b: sec(pg, a, b, 4)
at = lambda t, bar: [(b + bar * 4, d, p) for b, d, p in mel(t)[0]]

# toccata
def toc(a, b, v, pat):
    arp(s, S(a, b), 'hpsi', 50, pat, .25, v, [1, .72, .8, .72], hum=.5)

toc(0, 4, .75, [3, 5, 4, 5, 2, 5, 4, 5])
toc(4, 12, .62, [3, 5, 4, 5, 2, 4, 3, 4])
toc(12, 20, .66, [5, 3, 4, 2, 3, 4, 5, 4])
toc(20, 28, .5, [2, 4, 3, 4, 2, 4, 3, 5])
toc(28, 36, .75, [6, 5, 4, 3, 5, 4, 3, 2])
toc(40, 52, .8, [3, 5, 4, 6, 5, 3, 4, 5])
for b, d, c in S(0, 36) + S(40, 52):
    r = bassnote(chord(c)[1], 38)
    s.n('hpsi', b, 2, r, .8)
    s.n('hpsi', b + 2, 2, r + 12, .6)
acc = [1, .55, .75, .6, .95, .55, .8, .65]
for a, b, v in ((4, 20, .76), (28, 36, .82), (40, 52, .88)):
    ost(s, S(a, b), 'vcspic', 38, [0, 0, 1, 0, -1, 0, 't', 0], .5, v, acc)
    ost(s, S(a, b), 'cbspic', 31, [0, None, 0, 0, None, 0, 0, None], .5, v, acc)
ost(s, S(4, 20), 'vaspic', 50, ['f', 'f', 's', 'f', 'o', 'f', 't', 'f'], .5, .6, acc)
ost(s, S(40, 52), 'vaspic', 50, ['f', 'o', 's', 'f', 'o', 'f', 't', 'f'], .5, .7, acc)
ost(s, S(28, 36), 'vaspic', 50, ['t', 'f', 'o', 'f'], .25, .55, [1, .6, .8, .6])
ost(s, S(12, 20), 'vnspic', 62, ['o', 'f', 't', 'f'], .25, .55, [1, .6, .8, .6])
ost(s, S(40, 52), 'vnspic', 62, ['o', 'f', 't', 'f'], .25, .66, [1, .6, .8, .6])
TH = "D5:1.5 Bb4:.5 Eb5:.5 D5:.5 Bb4:1|D5:1 Eb5:.5 D5:.5 Bb4:2|C5:1.5 Ab4:.5 Eb5:.5 C5:.5 Ab4:1|Bb4:1 C5:.5 D5:.5 G4:2|Eb5:1.5 C5:.5 F5:.5 Eb5:.5 C5:1|D5:1.5 Bb4:.5 Eb5:.5 D5:.5 Bb4:1|G5:1.5 Eb5:.5 Bb5:.5 G5:.5 Eb5:1|A4:1 C5:1 F#5:2"
s.line('hn', at(TH, 12), .82, tr=-12)
s.line('tb', at(TH, 12), .72, tr=-12)
s.line('hn', at(TH, 40), .92, tr=-12)
s.line('tb', at(TH, 40), .85, tr=-12)
s.line('chf', at(TH, 40), .85, tr=0)
s.line('vn', at(TH, 40), .8, tr=12)
s.line('xyl', at(TH, 40), .8, tr=12, leg=False)
s.line('xyl', at(TH, 4), .65, tr=12, leg=False)
# the lesson: a too-sweet nursery round
N = "D6:1 B5:1 E6:.5 D6:.5 B5:1|D6:1 B5:1 G5:2|Eb6:1 C6:1 G5:1 C6:1|B5:2 G5:2|D6:1 B5:1 E6:.5 D6:.5 B5:1|Bb5:1 G5:1 Eb5:2|C6:1 Eb6:1 G6:2|F#6:1 D6:1 A5:2"
s.line('fl', at(N, 20), .7, leg=False)
s.line('mbox', at(N, 20), .8, leg=False)
s.line('glock', at(N, 20), .5, leg=False)
bassline(s, S(20, 28), ['cbpizz', 'vcpizz'], 31, beats=(0, 2), vel=.7)
comp_(s, S(20, 28), ['vapizz', 'vnpizz', 'vnpizz'], 57, 74, 3, (1, 3), vel=.55)
s.line(
    'bnst',
    at(
        "G2:1 r:1 D3:1 r:1|G2:1 r:1 D3:1 r:1|G2:1 r:1 Eb3:1 r:1|G2:1 r:1 D3:1 r:1|G2:1 r:1 D3:1 r:1|G2:1 r:1 Eb3:1 r:1|C3:1 r:1 G2:1 r:1|D3:1 r:1 A2:1 r:1",
        20), .7, leg=False)
# the scolding
for i, (b, d, c) in enumerate(S(28, 36)):
    v = voicing(chord(c)[0], None, 60, 76, 3)
    for p in v:
        s.n('vntrem', b, 3.9, p, .8, sw=(.5, .8, 1.2, .7))
        s.n('chf', b, 3.7, p + 12 if p + 12 < 84 else p, .85, sw=(.5, 1.1, .9, .4))
    for j, p in enumerate(voicing(chord(c)[0], None, 48, 64, 3)):
        for q in (0, 1.5, 3):
            s.n(['tbst', 'hnst', 'tbst'][j], b + q, .5, p, .95)
    s.n('tust', b, .8, near(chord(c)[1], 36), .95)
for a, b, v in ((28, 36, .75), (40, 52, .8)):
    pad(s, S(a, b), 'org', 50, 69, 4, v, sw=(1, 1, 1, .5))
    bassline(s, S(a, b), ['ped'], 36, dur=3.9, vel=v)
pad(s, S(40, 52), 'chm', 50, 65, 3, .85, sw=(.7, 1, .9, .4))
# hush: only the clock
for k in range(16):
    s.n('wood' if k % 2 == 0 else 'wood3', 144 + k, .2, 60, .9, det=0 if k % 2 == 0 else -300, hum=.2)
s.line('mbox', at("D6:2 Bb5:2|Eb6:1 D6:1 Bb5:1 Gb5:1|D6:2 Bb5:2|F#5:1 A5:1 C6:2", 36), .85, leg=False)
pad(s, S(36, 40), 'vatrem', 55, 70, 2, .8, sw=(.3, .6, 1., .9))
s.n('bdrub', 144, 6, 60, .8)
roll(s, 'timp', 156, 160, .25, 50, .3, 1.)
s.n('cres', 152, 8, 60, .99)
s.n('bdroll', 154, 6, 60, .95)
bassline(s, S(36, 40), ['cb'], 31, dur=3.9, vel=.7)
for br in list(range(4, 20)) + list(range(28, 36)) + list(range(40, 52)):
    hits(s, 'bd', [br], ((0, 1), (1.5, .6), (2, .8)), .9)
    tp = near(chord([q for q in pg if q[0] <= br * 4 + .01][-1][2])[1], 47)
    s.n('timp', br * 4, 1, tp, .9)
    s.n('timp', br * 4 + 1.5, 1, tp, .6)
    f = [(1, .8), (1.75, .35), (2.5, .4), (3, .85), (3.5, .4),
         (3.75, .45)] if br % 4 != 3 else [(k * .25, .35 + .6 * k / 16) for k in range(16)]
    hits(s, 'snr', [br], f, .7)
    if br % 4 == 3:
        roll(s, 'timp', br * 4 + 2, br * 4 + 4, .25, tp, .4, 1.)
hits(
    s, 'giant',
    list(range(4, 20, 2)) + list(range(28, 36, 1)) + list(range(40, 52, 2)), ((0, .95), (6, .6), (7, .8)), .9)
hits(s, 'anv', range(12, 20), ((1, .6), (3, .8)), .9)
hits(s, 'anv', range(40, 52), ((1, .7), (3, .9)), .9)
for br in (4, 12, 28, 40, 48):
    s.n('clash', br * 4, 3, 60, .95)
    s.n('gong', br * 4, 3, 60, .75)
for br in (0, 20, 32):
    s.n('susp', br * 4, 3, 60, .8)
s.n('slap', 28 * 4, 1, 60, .9)
s.n('slap', 30 * 4, 1, 60, .9)
s.n('slap', 32 * 4, 1, 60, .9)
s.n('slap', 34 * 4, 1, 60, .9)
finish(
    s, 'boss2', {'a': ('', -15.5)}, {'chords': [[q[0], q[2]] for q in pg], 'key': 'Gm'}, kbps=144, wet=.85, bal={
        'a': {
            'hpsi': -22, 'hn': -22, 'tb': -23.5, 'chf': -23, 'fl': -22, 'mbox': -22, 'glock': -32, 'xyl': -26,
            'slap': -26, 'bnst': -25, 'wood': -28, 'wood3': -29
        }
    })
