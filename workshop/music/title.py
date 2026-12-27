# The title: the lullaby in four layers, one for each voice. Every voice she brings back adds one
from lib import *
from themes import TH, BM

A = "Dm|Dm|C#dim7|A7/C#|Bb/D|Gm|E7b9/G#|A7| Dm|Dm/C|Gm/Bb|Eb|Dm/A|A7|Bb|A7sus A7"
B8 = "Bbm|Bbm|Dm/A|Dm/A|Gm|Gm|Ebm/Gb|A7"
s = Song(86, 3, 40, lilt=.05, seed=71, tail=11)
pg = s.prog('|'.join([A, B8, A]))
S = lambda a, b: sec(pg, a, b, 3)
th, _ = mel(TH)
bm = [q for q in mel(BM)[0] if q[0] < 21]
at = lambda n, bar: [(b + bar * 3, d, p) for b, d, p in n]
s.stem = 'm'  # the box itself: melody tines and low tines
s.line('mbox', at(th, 0), .8, leg=False)
s.line('mbox', at(bm, 16), .75, leg=False)
s.line('mbox', at(th, 24), .8, leg=False)
for b, d, c in pg:
    pcs, bs = chord(c)
    r = near(bs, 57)
    v = voicing(pcs, None, 62, 76, 3)
    s.n('mbox', b, 1, r, .55)
    if d >= 3:
        for i, p in enumerate((v[0], v[1])):
            s.n('mbox', b + 1 + i, 1, p, .40)
for br in (14, 15, 38, 39):
    for k in range(3):
        s.n('wood', br * 3 + k, .2, 60, .5 if k == 0 else .32)
for br in (0, 24):
    s.n('ratch', br * 3 - 1.5 if br else 118.4, 1, 60, .3)
s.stem = 's'  # strings: a cello that remembers, a violin that answers
s.line('svc', at([q for q in th if q[0] >= 24], 0), .6, tr=-24)
s.line('svc', at(bm, 16), .68, tr=-24, arc=.12)
s.line('svc', at(th, 24), .66, tr=-24, arc=.12)
pad(s, S(8, 40), 'va', 52, 69, 3, .42)
pad(s, S(16, 40), 'vn', 62, 79, 2, .42)
pad(s, S(8, 40), 'vc', 41, 58, 2, .40)
bassline(s, S(8, 40), ['cb'], 33, dur=2.9, vel=.45)
ct = "r:3|D6:3|Bb5:3|C#6:3|D6:3|Bb5:3|B5:3|C#6:3|D6:3|C6:3|Bb5:2 D6:1|G5:3|F5:3|G5:3|F5:3|E5:3"
s.line('svn', at(mel(ct)[0], 24), .45, arc=.15)
s.stem = 'b'  # bells
arp(s, S(0, 40), 'harp', 50, [0, 2, 3, 4, 3, 2], .5, .42, [1, .7, .8, .75, .8, .7])
for br in range(0, 40, 2):
    c = [q for q in pg if q[0] == br * 3][0][2]
    v = voicing(chord(c)[0], None, 82, 98, 3)
    s.n('cel', br * 3 + 2, 2, v[2], .4)
    s.n('cel', br * 3 + 2.5, 2, v[1], .34)
    s.n('glock', br * 3 + 3.5, 2, v[0], .3)
for br in range(0, 40, 8):
    s.n('tub', br * 3, 8, 62 if br != 16 else 58, .55)
s.stem = 'c'  # choir and organ far away
pad(s, S(0, 40), 'orgq', 50, 67, 3, .4, sw=(1, 1, 1, .5))
pad(s, S(4, 40), 'chf', 65, 81, 3, .5, sw=(.5, 1., .6, .5))
pad(s, S(12, 40), 'chm', 48, 64, 3, .5, sw=(.5, 1., .6, .5))
for b, d, p in at(th, 24):
    s.n('sop', b, d * .98, p[0], .7, off=0)
s2 = {'m': ('_m', -20), 's': ('_s', -21), 'b': ('_b', -25), 'c': ('_c', -23)}
finish(
    s, 'title', s2, {'chords': [[q[0], q[2]] for q in pg], 'key': 'Dm'}, kbps=112, irn='cath', wet=.8, bal={
        'm': {'mbox': -20, 'wood': -33, 'ratch': -36}, 's': {'svc': -20, 'svn': -24, 'va': -26, 'vn': -26, 'vc': -26},
        'b': {'harp': -25}, 'c': {'chf': -22, 'chm': -24, 'sop': -22, 'orgq': -27}
    })
