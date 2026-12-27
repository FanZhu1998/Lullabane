# The ending
from lib import *
from themes import TH
# the whole score withholds the lullaby's last D. Here it finally sounds, and turns major.
A = "Dm|Dm|C#dim7|A7/C#|Bb/D|Gm|E7b9/G#|A7| Dm|Dm/C|Gm/Bb|Eb|Dm/A|A7"
D_ = "D|D|D|D/F#|G|Em/G|A7|A7/C#|Bm|G|Em7b5/G|A7sus A7|D|Gm/D|D|D|D"
s = Song(84, 3, 14 + 17, lilt=.05, seed=81, tail=14, loop=False)
pg = s.prog(A + '|' + D_)
S = lambda a, b: sec(pg, a, b, 3)
th = [q for q in mel(TH)[0] if q[0] < 42]
at = lambda t, bar: [(b + bar * 3, d, p) for b, d, p in mel(t)[0]]
s.line('mbox', th, .8, leg=False)
arp(s, S(0, 14), 'harp', 50, [0, 2, 3, 4, 3, 2], .5, .34)
s.line('svc', [q for q in th if q[0] >= 24], .6, tr=-24)
pad(s, S(8, 14), 'va', 52, 69, 3, .4)
pad(s, S(8, 14), 'orgq', 48, 65, 3, .4, sw=(1, 1, 1, .5))
bassline(s, S(8, 14), ['cb'], 33, dur=2.9, vel=.45)
b0 = 14 * 3
# the note
s.n('mbox', b0, 3, 74, 1.)
s.n('mbox', b0, 3, 86, .8)
s.n('tub', b0, 9, 62, .9)
s.n('tub2', b0, 9, 74, .6)
s.n('crot', b0, 6, 98, .5)
s.n('harp', b0, 3, 38, .8)
for i, p in enumerate((38, 45, 50, 54, 57, 62, 66, 69, 74, 78, 81, 86, 90, 93, 98)):
    s.n('harp', b0 + .02 + i * .11, 2, p, .5)
mj = "r:3|A5:2 F#5:1|B5:1 A5:1 F#5:1|r:3|G5:2 E5:1|A5:1 G5:1 E5:1|C#5:1 E5:1 G5:1|B5:1 A5:1 G5:1|F#5:2 D5:1|G5:1 A5:1 B5:1|Bb5:2 G5:1|E5:1.5 D5:.5 C#5:1|D5:3|r:3|r:3|r:3|r:3"
s.line('vn', at(mj, 14), .72, arc=.12)
s.line('svn', at(mj, 14), .6, tr=12, arc=.12)
s.line('mbox', at(mj, 14), .6, leg=False, tr=12)
s.line('vc', at(mj, 14), .6, tr=-24, arc=.12)
pad(s, S(14, 31), 'chf', 66, 81, 3, .6, sw=(.5, 1., .7, .5))
pad(s, S(14, 31), 'chm', 50, 66, 3, .58, sw=(.5, 1., .7, .5))
pad(s, S(14, 31), 'va', 54, 71, 3, .5)
pad(s, S(14, 31), 'orgq', 50, 69, 4, .55, sw=(1, 1, 1, .5))
bassline(s, S(14, 31), ['cb'], 33, dur=2.95, vel=.55)
bassline(s, S(14, 31), ['ped'], 36, dur=2.95, vel=.4)
arp(s, S(15, 29), 'harp', 50, [0, 2, 3, 4, 5, 4], .5, .46, [1, .7, .8, .75, .85, .7])
pad(s, S(14, 31), 'hn', 50, 62, 2, .45)
for br in (18, 22, 26):
    s.n('tub', br * 3, 8, near(chord([q for q in pg if q[0] == br * 3][0][2])[0][0], 62), .7)
for i, (b, p) in enumerate(((81, 86), (84, 81), (85, 78), (87, 83), (88, 81), (89, 78), (91, 74))):
    s.n('mbox', b, 1, p, .62 - .05 * i)
s.n('mbox', 93.6, 3, 74, .5)
s.n('mbox', 93.6, 3, 62, .4)
x, lv = mixstem(
    s, 'a', 'cath', .85, None,
    {'mbox': -21, 'vn': -22, 'svn': -25, 'svc': -22, 'chf': -23, 'chm': -24, 'harp': -25, 'tub': -25})
from engine import master, save

y = x
y = y * 10**((-18.5 - lufs(y)) / 20)
y = limit(y.astype(np.float32), 10**(-1.2 / 20), int(.004 * SR), np.exp(-1 / (.09 * SR)))
f = np.ones(len(y))
n = int(5 * SR)
f[-n:] = np.cos(np.linspace(0, np.pi / 2, n))**2
save('ending', y * f[:, None].astype(np.float32), 128, False)
json.dump({'note': s.t(b0), 'bpm': 84}, open(MADE + '/ending.json', 'w'))
