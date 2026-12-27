# The Weeping Garden: a waltz in D minor, with a second layer for the fights
from lib import *

A = "Dm|Dm|C#dim7|A7/C#|Bb/D|Gm|E7b9/G#|A7| Dm|Dm/C|Gm/Bb|Eb|Dm/A|A7|Bb|A7sus A7"
Bs = "Bbm|Bbm|Dm/A|Dm/A|Gm|Gm|Ebm/Gb|Ebm/Gb|Dm/F|Em7b5/G|Gm/Bb|C#dim7|Dm/A|Bb7/Ab|A7|A7"
TH = "A5:2 F5:1|Bb5:1 A5:1 F5:1|G5:2 E5:1|A5:1 G5:1 E5:1|F5:2 D5:1|G5:1 F5:1 D5:1|E5:1 F5:1 G#5:1|A5:3|A5:2 F5:1|Bb5:1 A5:1 F5:1|D6:2 Bb5:1|Eb6:1 D6:1 Bb5:1|A5:1 G5:1 F5:1|E5:2 C#5:1|r:3|r:3"
BM = "F5:2 Db5:1|Gb5:1 F5:1 Db5:1|A5:2 F5:1|Bb5:1 A5:1 F5:1|Bb5:2 G5:1|C6:1 Bb5:1 G5:1|Bb5:2 Gb5:1|B5:1 Bb5:1 Gb5:1|A5:2 F5:1|G5:1 Bb5:1 E6:1|D6:2 Bb5:1|E6:1 C#6:1 Bb5:1|A5:1.5 D6:.5 F6:1|G#5:2 F5:1|A5:1 G5:1 E5:1|C#5:3"
s = Song(120, 3, 64, lilt=.075, seed=11)
pg = s.prog('|'.join([A, A, Bs, A]))
th, _ = mel(TH)
bm, _ = mel(BM)
at = lambda n, bar: [(b + bar * 3, d, p) for b, d, p in n]
S = lambda a, b: sec(pg, a, b, 3)
s.stem = 'a'
# --- harp all through, breathing
arp(s, S(0, 16), 'harp', 38, [0, 2, 3, 4, 5, 4], .5, .50, [1, .7, .8, .75, .85, .7])
arp(s, S(16, 32), 'harp', 38, [0, 2, 4, 5, 4, 2], .5, .48, [1, .7, .8, .75, .85, .7])
arp(s, S(32, 48), 'harp', 38, [0, 3, 4, 6, 5, 4], .5, .62, [1, .7, .8, .8, .85, .7])
arp(s, S(48, 62), 'harp', 38, [0, 2, 3, 4, 5, 4], .5, .56, [1, .7, .8, .75, .85, .7])
arp(s, S(62, 64), 'harp', 38, [0, 2, 3, 4, 5, 6], .5, .42)
# --- A: music box alone, then solo violin answers
s.line('mbox', [q for q in at(th, 0) if q[0] < 24], .72, leg=False)
s.line('svn', [q for q in at(th, 0) if q[0] >= 24], .55, arc=.12)
for b, p in ((42, 'D6'), (43, 'A5'), (44, 'F5'), (45, 'E6'), (46, 'C#6'), (47, 'G5')):
    s.n('mbox', b, 1, n2m(p), .45)
bassline(s, S(4, 16), ['cbpizz'], 33, vel=.55)
comp_(s, S(4, 16), ['vapizz', 'vapizz', 'vnpizz'], 55, 72, 3, (1, 2), vel=.42, acc=(1, .8))
pad(s, S(8, 16), 'va', 53, 70, 3, .34)
# --- A': cello sings, clarinet shadows
s.line('svc', at(th, 16), .72, tr=-24, arc=.12)
s.line('svc', mel("A3:1 Bb3:1 D4:1|C#4:2 E4:1")[0] and at(mel("r:42|F3:1 G3:1 Bb3:1|A3:3")[0], 16), .6)
cl = "r:3|F5:1.5 E5:.5 D5:1|C#5:3|r:3|r:3|Bb4:1.5 C5:.5 D5:1|B4:3|C#5:1 D5:1 E5:1|F5:3|r:1 D5:1 E5:1|F5:1 G5:2|G5:3|F5:3|G5:2 E5:1|D5:1.5 E5:.5 F5:1|E5:3"
s.line('cl', at(mel(cl)[0], 16), .42)
bassline(s, S(16, 32), ['cbpizz', 'vcpizz'], 33, vel=.55)
comp_(s, S(16, 32), ['vapizz', 'vnpizz', 'vnpizz'], 55, 74, 3, (1, 2), vel=.46, acc=(1, .8))
pad(s, S(16, 32), 'vn', 60, 77, 3, .36)
pad(s, S(20, 32), 'va', 50, 65, 2, .36)
for b, p in ((48 + 5, 'A6'), (48 + 11, 'E6'), (48 + 17, 'D6'), (48 + 23, 'E6'), (48 + 29, 'A6'), (48 + 35, 'G6')):
    s.n('cel', b, 1, n2m(p), .4)
    s.n('cel', b + .5, 1, n2m(p) - 3 if p != 'A6' else n2m(p) - 4, .32)
# --- B: the chant wanders through foreign minors; full strings and far voices
s.line('vn', at(bm, 32), .72, arc=.15)
s.line('va', at(bm, 32), .6, tr=-12, arc=.15)
s.line('fl',
       at(bm, 36)[12:] and [q for q in at(bm, 32) if q[0] >= 120], .45)
pad(s, S(32, 48), 'vc', 43, 62, 3, .5)
bassline(s, S(32, 48), ['cb'], 33, dur=2.9, vel=.55)
bassline(s, S(32, 48), ['cbpizz'], 33, vel=.5)
pad(s, S(32, 48), 'chf', 67, 81, 2, .42, sw=(.5, 1., .6, .6))
comp_(s, S(32, 48), ['vapizz', 'vnpizz', 'vnpizz'], 57, 76, 3, (1, 2), vel=.5, acc=(1, .8))
for i, b in enumerate(range(96, 144, 6)):
    p = voicing(chord([q for q in pg if q[0] == b][0][2])[0], None, 81, 96, 3)
    for j in range(3):
        s.n('cel', b + 3 + j * .5, 1, p[2 - j], .42)
s.n('cres', 132, 3, 60, .9, gain=-2)
s.n('susp', 135, 3, 60, .7)
# --- A'': everyone, then it empties again
last = at(th, 48)
s.line('vn', last, .74, arc=.12)
s.line('svn', last, .62, tr=0, arc=.12)
s.line('va', last, .55, tr=-12)
s.line('mbox', last, .6, leg=False)
s.line('cl', last, .4, tr=-12)
ct = "D4:3|C4:1 Bb3:1 A3:1|Bb3:3|A3:2 C#4:1|D4:3|Bb3:1 A3:1 G3:1|G#3:2 B3:1|C#4:1 B3:1 A3:1|D4:3|C4:2 D4:1|Bb3:1 A3:1 G3:1|G3:2 Bb3:1|A3:3|G3:2 A3:1"
s.line('vc', at(mel(ct)[0], 48), .62, arc=.1)
bassline(s, S(48, 62), ['cbpizz', 'vcpizz'], 33, vel=.62)
comp_(s, S(48, 62), ['vapizz', 'vnpizz', 'vnpizz'], 55, 74, 3, (1, 2), vel=.5, acc=(1, .8))
pad(s, S(48, 62), 'chf', 65, 79, 2, .30)
for b, p in ((186, 'D6'), (187, 'A5'), (188, 'F5'), (189, 'E6'), (190, 'C#6'), (191, 'A5')):
    s.n('mbox', b, 1, n2m(p), .5)
for k in range(6):
    s.n('wood', 186 + k, .2, 60, .35 if k % 3 else .5)
# ================= fight layer =================
s.stem = 'b'
acc = [1, .55, .72, .6, .92, .62]
for a, b, o, v in ((0, 16, ['o'], .66), (16, 32, ['o'], .7), (32, 48, ['o'], .76), (48, 64, ['o'], .8)):
    ost(s, S(a, b), 'vcspic', 38, [0, 0, 'o', 0, 's', 'f'], .5, v, acc)
    ost(s, S(a, b), 'cbspic', 33, [0, None, 0, None, 0, None], .5, v, [1, .6, .8])
ost(s, S(8, 64), 'vaspic', 50, ['f', 'f', 'o', 'f', 's', 'f'], .5, .55, acc)
ost(s, S(16, 64), 'vnspic', 62, [None, 'o', 'o', None, 'o', 't'], .5, .5, [1, .7, .9, 1, .7, .7])
for a in range(0, 64, 2):  # bowed swells above
    c = [q for q in pg if q[0] == a * 3][0][2]
    v = voicing(chord(c)[0], None, 69, 84, 2)
    for p in v:
        s.n('vntrem', a * 3, 5.9 if a % 8 != 6 else 2.9, p, .8, gain=-3 if a < 32 else 0, sw=(.35, .7, 1., .6))
V = lambda a, b, v: hits(s, 'bd', range(a, b), ((0, 1), (1.5, .6)), v)
V(0, 16, .72)
V(16, 48, .82)
V(48, 64, .9)
hits(s, 'giant', range(0, 64, 2), ((0, .9), (4.5, .5), (5, .7)), .9)
for br in range(0, 64):
    f = [(1, .5), (1.5, .35), (2, .6), (2.5, .35)] if br % 4 != 3 else [(1, .5), (1.25, .3), (1.5, .5), (1.75, .4),
                                                                        (2, .7), (2.25, .5), (2.5, .8), (2.75, .8)]
    if br >= 8:
        hits(s, 'snr', [br], f, .62)
    tp = near(chord([q for q in pg if q[0] <= br * 3 + .01][-1][2])[1], 47)
    s.n('timp', br * 3, 1, tp, .85)
    if br % 4 == 3:
        for k in range(4):
            s.n('timp', br * 3 + 2 + k * .25, .3, tp, .5 + k * .12)
st = [0, 2, 4, 6, 8, 10, 12, 14]
for sec0 in (0, 16, 48):
    v = None
    for br in st:
        c = [q for q in pg if q[0] == (sec0 + br) * 3][0][2]
        v = voicing(chord(c)[0], v, 50, 67, 3)
        for i, p in enumerate(v):
            s.n(['tbst', 'hnst', 'hnst'][i], (sec0 + br) * 3, .6, p, .85)
            s.n(['tbst', 'hnst', 'hnst'][i], (sec0 + br) * 3 + 1.5, .4, p, .6)
        s.n('tust', (sec0 + br) * 3, .6, near(chord(c)[1], 38), .8)
br_ = "F4:3|Gb4:3|F4:3|D4:3|D4:3|Eb4:3|Eb4:3|Gb4:3|F4:3|E4:3|D4:3|E4:3|F4:2 D4:1|F4:3|E4:3|C#4:3"
s.line('hn', at(mel(br_)[0], 32), .82, sw=(.7, 1., .9, .5))
s.line('tb', at(mel(br_)[0], 32), .7, tr=-12)
s.line('hn', at(th, 48), .8, tr=-12)
s.line('tb', at(th, 48), .62, tr=-24)
pad(s, S(32, 64), 'chf', 67, 81, 3, .72, sw=(.6, 1., .8, .4))
pad(s, S(32, 64), 'chm', 50, 65, 3, .72, sw=(.6, 1., .8, .4))
for br in (0, 16, 32, 48):
    s.n('clash', br * 3, 3, 60, .8)
    s.n('gong', br * 3, 3, 60, .6, gain=-3)
for br in (8, 24, 40, 56):
    s.n('susp', br * 3, 3, 60, .7)
for br in (14, 30, 46, 62):
    s.n('cres', br * 3 + 2, 4, 60, .6)
ch = [[q[0], q[2]] for q in pg]
finish(
    s, 'garden', {'a': ('_a', -18.5), 'b': ('_b', -17.5)}, {'chords': ch, 'key': 'Dm'}, bal={
        'a': {'mbox': -21.5, 'svn': -20, 'svc': -19, 'vn': -21.5, 'va': -25, 'chf': -28, 'vc': -24, 'cl': -25.5},
        'b': {'hn': -22, 'tb': -24, 'chf': -23.5, 'chm': -25}
    })
