# The House Unwound: a clockwork gavotte in G minor, with a second layer for the fights
from lib import *

L = "Gm|D/F#|Gm7/F|C7/E|Eb|Am7b5/Eb|D7sus D7|D7"
C_ = "Bbm|F/A|Ebm/Gb|Bb7/F|Gb|Cm7b5/Gb|F7|D7"
M = "Gm|Gm|Ebm|Ebm|Gm|Gm|Am7b5|D7"
s = Song(116, 4, 48, seed=31)
pg = s.prog('|'.join([L, L, L, C_, M, L]))
S = lambda a, b: sec(pg, a, b, 4)
at = lambda t, bar: [(b + bar * 4, d, p) for b, d, p in mel(t)[0]]
TH = "D5:1.5 Bb4:.5 Eb5:.5 D5:.5 Bb4:1|C5:1.5 A4:.5 D5:.5 C5:.5 A4:1|Bb4:1.5 G4:.5 C5:.5 Bb4:.5 G4:1|G4:.5 Bb4:.5 E5:1 C5:1 r:1|Eb5:1.5 D5:.5 Eb5:.5 G5:.5 Bb4:1|C5:1 Eb5:1 A4:1 C5:1|D5:1 C5:.5 Bb4:.5 A4:1 F#4:1|A4:1.5 C5:.5 F#5:2"
TC = "F5:1.5 Db5:.5 Gb5:.5 F5:.5 Db5:1|Eb5:1.5 C5:.5 F5:.5 Eb5:.5 C5:1|Db5:1.5 Bb4:.5 Eb5:.5 Db5:.5 Bb4:1|D5:.5 F5:.5 Ab5:1 F5:1 r:1|Bb5:1.5 Ab5:.5 Bb5:.5 Db6:.5 Gb5:1|Gb5:1 Eb5:1 C5:1 Eb5:1|A5:1 G5:.5 F5:.5 Eb5:1 C5:1|C5:1.5 D5:.5 F#5:2"
s.stem = 'a'
H = [0, 2, 3, 4, 3, 2, 3, 4]

def hp_(a, b, v, pat=H, lo=43):
    arp(s, S(a, b), 'hpsi', lo, pat, .25, v, [1, .7, .75, .8, .72, .7, .75, .8])

hp_(0, 8, .55)
hp_(8, 16, .5)
hp_(16, 24, .5, [0, 3, 2, 4, 3, 5, 2, 4])
hp_(24, 32, .6, [0, 2, 4, 5, 4, 2, 3, 4])
hp_(40, 48, .62, [0, 2, 3, 5, 4, 3, 2, 4])
for b, d, c in S(0, 32) + S(40, 48):
    r = bassnote(chord(c)[1], 38)
    s.n('hpsi', b, d, r - 0, .7)
    s.n('hpsi', b + min(2, d / 2), d / 2, r + 12 if d > 2 else r, .5)
s.line('hpsih', at(TH, 0), .6, leg=False)
s.line('bn', at(TH, 8), .72, tr=-12)
s.line('clst', [q for q in at(TH, 8) if q[1] < 1], .4)
s.line('cl', at(TH, 16), .62)
s.line('cel', [(b + .0, d, p) for b, d, p in at(TH, 16)], .5, tr=12, leg=False)
s.line('fl', at(TC, 24), .6, tr=0)
s.line('vn', at(TC, 24), .5, tr=-12, arc=.1)
s.line('cl', at(TH, 40), .6)
s.line('fl', at(TH, 40), .5, tr=12)
s.line('hpsih', at(TH, 40), .6, leg=False)
s.line('vn', at(TH, 40), .55)
bassline(s, S(8, 32), ['cbpizz', 'vcpizz'], 31, beats=(0, 2), vel=.62)
bassline(s, S(40, 48), ['cbpizz', 'vcpizz'], 31, beats=(0, 1, 2, 3), vel=.62)
comp_(s, S(8, 32), ['vapizz', 'vnpizz', 'vnpizz'], 55, 74, 3, (1, 3), vel=.5)
comp_(s, S(40, 48), ['vapizz', 'vnpizz', 'vnpizz'], 55, 74, 3, (.5, 1.5, 2.5, 3.5), vel=.5)
ct = "Bb4:3 A4:1|A4:4|G4:3 F4:1|G4:2 E4:2|G4:3 F4:1|Eb4:2 G4:2|F#4:2 G4:2|F#4:4"
s.line('va', at(ct, 16), .5, arc=.1)
pad(s, S(16, 24), 'vc', 43, 58, 2, .45)
pad(s, S(24, 32), 'va', 52, 68, 3, .45)
pad(s, S(24, 32), 'vc', 40, 56, 2, .45)
pad(s, S(40, 48), 'va', 53, 69, 2, .45)
s.line('vc', [(b, d, [p - 12 for p in ps]) for b, d, ps in at(ct, 40)], .55)
# the stopped nursery: a warped little box in an empty house
mb = "D6:2 Bb5:2|Eb6:1 D6:1 Bb5:2|Bb5:2 Gb5:2|B5:1 Bb5:1 Gb5:2|D6:2 Bb5:2|Eb6:1 D6:1 Bb5:2|C6:2 A5:2|F#5:1 A5:1 C6:2"
for b, d, p in at(mb, 32):
    s.n('mbox', b, d, p[0], .75, det=-18 * np.sin(b * .7))
for b, d, p in at(mb, 32):
    s.n('glock', b + .01, d, p[0], .3)
pad(s, S(32, 40), 'vatrem', 55, 70, 2, .7, sw=(.3, .6, .9, .8))
bassline(s, S(32, 40), ['cb'], 31, dur=3.9, vel=.6)
pad(s, S(32, 40), 'glass', 63, 75, 1, .6)
pad(s, S(32, 40), 'chf', 67, 79, 2, .35, sw=(.3, .8, .4, .6))
for b in (130, 146):
    s.n('ratch', b, 1, 60, .2)
for b in (128, 144):
    s.n('bdrub', b, 4, 60, .7)
# clockwork
for k in range(48 * 8):
    b = k * .5
    q = k % 8
    if 128 <= b < 160 and q % 2:
        continue
    s.n(
        'wood' if k % 2 == 0 else 'wood3', b, .2, 60, .62 if q == 0 else .42 if q % 2 == 0 else .3,
        det=0 if k % 2 == 0 else -300, hum=.3)
for b in range(0, 192, 16):
    s.n('tri', b, 2, 60, .5)
for b in (0, 64, 128, 160):
    s.n('tub2', b, 6, 67, .45)
s.stem = 'b'
acc = [1, .55, .75, .6, .9, .55, .75, .6]
for a, b, v in ((0, 16, .72), (16, 32, .76), (32, 40, .7), (40, 48, .84)):
    ost(s, S(a, b), 'vcspic', 38, [0, 0, 1, 0, 'o', 0, 'l', 0], .5, v, acc)
    ost(s, S(a, b), 'cbspic', 31, [0, None, 0, None, 0, None, 0, 0], .5, v, acc)
ost(s, S(8, 48), 'vaspic', 50, ['f', 'o', 'f', 't', 'f', 'o', 's', 'f'], .5, .58, acc)
ost(s, S(24, 32), 'vnspic', 62, ['f', 'o', 't', 'o'], .25, .55, [1, .6, .8, .6])
ost(s, S(40, 48), 'vnspic', 62, ['f', 'o', 't', 'o'], .25, .6, [1, .6, .8, .6])
s.line('xyl', at(TH, 0), .6, leg=False, tr=12)
s.line('xyl', at(TH, 16), .6, leg=False, tr=12)
s.line('xyl', at(TH, 40), .8, leg=False, tr=12)
s.line('xyl', at(TC, 24), .7, leg=False, tr=0)
for b, d, c in pg:
    r = near(chord(c)[1], 36)
    v = voicing(chord(c)[0], None, 50, 65, 3)
    for q in ((0, 2) if d > 2 else (0, )):
        s.n('tust', b + q, .7, r, .75)
    for q in ((1, 3) if d > 2 else (1, )):
        for i, p in enumerate(v):
            s.n(['tbst', 'hnst', 'hnst'][i], b + q, .35, p, .62)
s.line('tb', at("G3:4|F#3:4|F3:4|E3:4|Eb3:4|Eb3:2 C3:2|D3:4|D3:4", 16), .7)
s.line('hn', at(TC, 24), .75, tr=-12)
s.line('hn', at(TH, 40), .85, tr=-12)
s.line('tb', at(TH, 40), .75, tr=-12)
for a in range(0, 48, 2):
    c = [q for q in pg if q[0] == a * 4][0][2]
    v = voicing(chord(c)[0], None, 70, 84, 2)
    for p in v:
        s.n('vntrem', a * 4, 7.9, p, .8, sw=(.35, .7, 1., .6))
pad(s, S(24, 48), 'chf', 67, 81, 3, .7, sw=(.6, 1, .8, .4))
pad(s, S(24, 48), 'chm', 50, 65, 3, .7, sw=(.6, 1, .8, .4))
for br in range(48):
    hits(s, 'bd', [br], ((0, 1), (2, .8), (3.5, .55)), .85)
    tp = near(chord([q for q in pg if q[0] <= br * 4 + .01][-1][2])[1], 47)
    s.n('timp', br * 4, 1, tp, .85)
    s.n('timp', br * 4 + 2, 1, tp, .6)
    f = [(0, .6), (.5, .3), (.75, .3), (1, .7), (1.5, .3), (1.75, .3), (2, .55), (2.5, .35), (3, .75), (3.5, .35),
         (3.75, .4)] if br % 4 != 3 else [(k * .25, .3 + .6 * k / 16) for k in range(16)]
    hits(s, 'snr', [br], f, .62)
    if br % 4 == 3:
        roll(s, 'timp', br * 4 + 2, br * 4 + 4, .25, tp, .4, .95)
hits(s, 'giant', range(0, 48, 2), ((0, .9), (6, .6), (7, .75)), .9)
hits(s, 'anv', range(40, 48), ((1, .6), (3, .8)), .8)
hits(s, 'anv', range(24, 32), ((3, .7), ), .7)
for k in range(48 * 2):
    s.n('wood', k * 2, .2, 60, .6, hum=.3)
    s.n('wood3', k * 2 + 1, .2, 60, .5, det=-300, hum=.3)
for br in (0, 16, 24, 40):
    s.n('clash', br * 4, 3, 60, .9)
    s.n('gong', br * 4, 3, 60, .6)
for br in (8, 32):
    s.n('susp', br * 4, 3, 60, .8)
for br in (15, 23, 39, 47):
    s.n('cres', br * 4, 4, 60, .6)
finish(
    s, 'house', {'a': ('_a', -18.5), 'b': ('_b', -17)}, {'chords': [[q[0], q[2]] for q in pg], 'key': 'Gm'}, irn='hall',
    wet=.8, bal={
        'a': {
            'hpsi': -23, 'hpsih': -24, 'bn': -21.5, 'cl': -22.5, 'fl': -23.5, 'vn': -25, 'mbox': -21, 'glock': -33,
            'wood': -32, 'wood3': -33, 'va': -26, 'vc': -26
        }, 'b': {'xyl': -25, 'hn': -22.5, 'tb': -24, 'chf': -24, 'chm': -25, 'wood': -34}
    })
