# The Requiem, in the key of each place
from lib import *
for key, tr in (('Dm', 0), ('Gm', 5), ('Am', -5)):
    ch = "Dm|Am Dm|Bb|C Am|Dm|Bb|Gm Edim|A7"
    s = Song(138, 4, 8, seed=91 + tr, tail=9)
    pg = s.prog(ch)
    at = lambda t: mel(t)[0]

    def T(pg):
        return pg

    M = "F4:1 E4:1 F4:1 D4:1|E4:1 C4:1 D4:2|F4:1 F4:1 G4:1 F4:1|E4:1 D4:1 C4:1 E4:1|F4:1 E4:1 D4:2|D5:1 C5:1 Bb4:1 F4:1|G4:1 Bb4:1 E4:1 G4:1|A4:2 C#5:2"
    m = at(M)
    up = 12 if tr <= 0 else 7 + 5 - 12 + 12
    s.line('chf', m, .95, tr=tr + 12 if tr <= 0 else tr + 12 - 0)
    s.line('chm', m, .95, tr=tr)
    s.line('tb', m, .95, tr=tr - 12)
    s.line('hn', m, .92, tr=tr)
    s.line('tu', m, .8, tr=tr - 12)

    def trs(pg):
        return [(b, d, (b, d, c)) for b, d, c in pg]

    for b, d, c in pg:
        pcs, bs = chord(c)
        pcs = [(p + tr) % 12 for p in pcs]
        bs = (bs + tr) % 12
        v = voicing(pcs, None, 50, 69, 4)
        for p in v:
            s.n('org', b, d * .98, p, .9, sw=(1, 1, 1, .5))
        s.n('ped', b, d * .98, near(bs, 36), .9)
        n = int(d / .25)
        r = near(bs, 41)
        for i in range(n):
            s.n('vcspic', b + i * .25, .2, r + (0, 0, 12, 0, 1, 0, 12, 0)[i % 8], .95 if i % 4 == 0 else .6, hum=.6)
            if i % 2 == 0:
                s.n('cbspic', b + i * .25, .2, r - 12 if r - 12 >= 28 else r, .9 if i % 4 == 0 else .6, hum=.6)
        w = voicing(pcs, None, 69, 86, 3)
        for p in w:
            s.n('vntrem', b, d * .98, p, .95, sw=(.7, 1, 1, .5))
    for k in range(32):
        s.n('bd', k, 1, 60, .95 if k % 2 == 0 else .7)
        s.n('giant', k + .5, .5, 60, .6 if k % 2 else .75)
        s.n('timp', k, 1, near((2 + tr) % 12, 48) if k % 4 < 2 else near((9 + tr) % 12, 48), .9 if k % 4 == 0 else .6)
        if k % 2:
            s.n('anv', k, 1, 60, .8)
    roll(s, 'snr', 28, 32, .125, 60, .3, 1.)
    s.n('clash', 0, 4, 60, .98)
    s.n('gong', 0, 4, 60, .98)
    s.n('clash', 16, 4, 60, .9)
    s.n('tub', 0, 6, near((2 + tr) % 12, 60), .99)
    s.n('tub', 16, 6, near((9 + tr) % 12, 60), .9)
    finish(
        s, 'requiem_' + key[0], {'a': ('', -14.5)}, {'key': key}, kbps=128, irn='cath', wet=.8,
        send={'low': .08, 'perc': .18, 'str': .22},
        bal={'a': {'chf': -19.5, 'chm': -20.5, 'org': -23, 'tb': -22, 'hn': -22.5, 'bd': -20.5, 'giant': -22}})
