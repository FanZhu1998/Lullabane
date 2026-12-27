# sound effects: built from the same orchestra plus synthesis, packed into one sprite
from lib import *

OUT = {}
r = np.random.default_rng(9)

def st(x):
    return np.stack([x, x], 1).astype(np.float32) if x.ndim == 1 else x.astype(np.float32)

def noise(n):
    return r.normal(0, 1, n)

def bp(x, a, b, o=2):
    return signal.sosfilt(signal.butter(o, [a / (SR / 2), min(.99, b / (SR / 2))], 'band', output='sos'), x, axis=0)

def env(n, a, d, p=1.):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)**p

def sweep(n, f0, f1, bw=.6, k=1.):
    """noise through a moving band"""
    x = noise(n)
    o = np.zeros(n)
    z1 = z2 = 0.
    f = np.geomspace(f0, f1, n)**1.
    lp_ = np.zeros(n)
    return svf(x, f, bw)

@nb.njit(cache=True)
def svf(x, f, q):
    lo = 0.
    bd = 0.
    o = np.empty(len(x))
    for i in range(len(x)):
        g = 2 * np.sin(np.pi * min(f[i], 9000.) / 44100.)
        for _ in range(2):
            hi = x[i] - lo - q * bd
            bd += g * .5 * hi * 1.
            lo += g * .5 * bd
        o[i] = bd
    return o

def smpl(inst, midi, vel=.8, dur=2., det=0, rel=.2):
    s = Song(60, 4, 4, tail=4, loop=False)
    s.n(inst, .1, dur, midi, vel, rel=rel, hum=0, det=det)
    x = list(s.bus.values())[0]
    i = int(.07 * SR)
    y = x[i:i + int((dur + rel + 1.2) * SR)]
    return y / (np.abs(y).max() + 1e-9)

def perc(name, vel=.8, det=0, cut=None):
    x = smpl(name, 60, vel, 3.5, det)
    return x if cut is None else x[:int(cut * SR)] * fade(int(cut * SR))

def fade(n, k=.3):
    e = np.ones(n)
    m = int(n * k)
    e[-m:] = np.cos(np.linspace(0, np.pi / 2, m))**2
    return e[:, None]

def mixd(*xs, n=None):
    n = n or max(len(x) + int(d * SR) for x, g, d in xs)
    o = np.zeros((n, 2), np.float32)
    for x, g, d in xs:
        x = st(x)
        i = int(d * SR)
        m = min(len(x), n - i)
        o[i:i + m] += x[:m] * g
    return o

def verb(x, k=.25, name='hall', tail=1.2):
    I = ir(name)
    y = np.concatenate([st(x), np.zeros((int(tail * SR), 2), np.float32)])
    w = np.stack([signal.fftconvolve(y[:, c], I[:, c])[:len(y)] for c in (0, 1)], 1)
    return (y + w * k) * np.concatenate(
        [np.ones(len(y) - int(.4 * SR)),
         np.cos(np.linspace(0, np.pi / 2, int(.4 * SR)))**2])[:, None]

def put(name, x, db=-6.):
    x = st(x)
    m = np.abs(x).max() + 1e-9
    OUT[name] = (x / m * 10**(db / 20)).astype(np.float32)

def modal(fs, ds, gs, n, click=.2):
    t = np.arange(n) / SR
    y = sum(g * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / d) for f, d, g in zip(fs, ds, gs))
    return y + click * noise(n) * np.exp(-t / .002)

def shatter(n, k=26, lo=1800, hi=9000, span=.35):
    o = np.zeros(n)
    for i in range(k):
        d = int(abs(r.normal(0, span * .5)) * SR)
        m = min(n - d, int(.35 * SR))
        if m < 500:
            continue
        f = r.uniform(lo, hi)
        o[d:d + m] += modal([f, f * 1.47, f * 2.09], [.05 * r.uniform(.4, 2), .03, .02], [1, .6, .4], m,
                            .3) * r.uniform(.2, 1) * np.exp(-d / SR / .2)
    return o

def paper(n, rate=26, lo=1500, hi=8000):
    t = np.arange(n) / SR
    g = np.abs(signal.lfilter([.002], [1, -.998], noise(n) * (r.random(n) < rate / 2000) * 30))
    g /= g.max() + 1e-9
    return bp(noise(n), lo, hi) * (.15 + g) * (.5 + .5 * np.sin(2 * np.pi * rate * t + 3 * np.sin(2 * np.pi * 3 * t)))

# ---- blade: air, steel, and a bowed stroke that the game pitches into the current chord
for i, (d, f0, f1) in enumerate(((.26, 500, 3400), (.24, 900, 4200), (.36, 350, 3000), (.42, 260, 2300))):
    n = int(d * SR)
    w = sweep(n, f0, f1, .5) * np.sin(np.pi * np.linspace(0, 1, n)**.7)**2
    ring = modal([2350 + i * 140, 3890, 6120], [.30, .2, .12], [.10, .07, .05], int(.6 * SR), 0.)
    put(f'cut{i+1}', mixd((w / np.abs(w).max(), 1., 0), (ring, .35, d * .45)), -9)
for m in range(50, 87, 4):
    put(
        f'bow{m}',
        mixd((smpl('svnspic' if m >= 60 else 'vaspic', m, .9, .5), .8, 0), (smpl('vcspic', m - 12, .9, .5), .7, .004),
             (smpl('vntrem' if m >= 57 else 'vatrem', m, .8, .28, rel=.22), .35, .0))[:int(.62 * SR)] *
        fade(int(.62 * SR), .55), -8)
for m in (62, 68, 74, 80, 86, 92):
    x = synth_mbox(m)[:int(1.5 * SR)]
    put(f'box{m}', x * fade(len(x), .4), -9)
# ---- impacts
n = int(.5 * SR)
thud = modal([62, 94, 151], [.12, .08, .05], [1, .6, .3], n, .5)
cl = bp(noise(n), 300, 2600) * env(n, .001, .05)
put('hit1', mixd((thud, .8, 0), (cl, .5, 0), (shatter(n, 8, 1500, 5000, .05), .25, 0)), -7)
put(
    'hit2',
    mixd((thud, .9, 0), (bp(noise(n), 500, 4200) * env(n, .001, .035), .6, 0),
         (shatter(n, 14, 2600, 9000, .08), .35, 0)), -7)
n = int(1.1 * SR)
put(
    'hitbig',
    verb(
        mixd((perc('giant', .95, -200, 1.), 1., 0), (modal([48, 73, 118], [.3, .2, .1], [1, .6, .4], n, .6), .8, 0),
             (shatter(n, 20, 1200, 7000, .2), .35, .01), (perc('anv', .7, 0, .6), .10, 0)), .25), -4)
put('porc', verb(shatter(int(.9 * SR), 44, 2400, 10000, .3), .2), -8)
wax = bp(noise(int(.4 * SR)), 180, 1400) * env(int(.4 * SR), .002, .06)
put('wax', mixd((wax, 1., 0), (modal([180, 310], [.05, .03], [1, .5], int(.4 * SR), .1), .6, 0)), -8)
n = int(1.6 * SR)
t = np.arange(n) / SR
fl = paper(n, 31, 900, 6000) * np.exp(-t / .5)
put(
    'burst',
    verb(
        mixd((fl, 1., 0), (shatter(n, 16, 1800, 6000, .25), .3, 0),
             (sweep(int(.7 * SR), 2600, 300, .5) * env(int(.7 * SR), .02, .25), .6, 0),
             (smpl('chf', 74, .6, .5, det=30, rel=.5), .16, 0)), .3), -8)
put(
    'hurt',
    verb(
        mixd((perc('bd', .95, 0, .8), .9, 0), (smpl('tbst', 50, .95, .4), .35, 0), (smpl('tbst', 51, .95, .4), .35, 0),
             (bp(noise(int(.3 * SR)), 400, 3000) * env(int(.3 * SR), .001, .06), .4, 0)), .2), -6)
# ---- body and cloth
for i in range(4):
    n = int(.16 * SR)
    put(
        f'step{i+1}',
        mixd((modal([190 + 20 * i, 420, 880], [.018, .012, .008], [1, .5, .3], n, .5), .7, 0),
             (bp(noise(n), 1200, 5200) * env(n, .0005, .014), .6, .002),
             (bp(noise(n), 500, 1800) * env(n, .004, .03), .25, .03)), -16)
for i in range(3):
    n = int(.16 * SR)
    put(
        f'wood{i+1}',
        mixd((modal([112 + 9 * i, 236, 418], [.05, .03, .02], [1, .6, .3], n, .3), .9, 0),
             (bp(noise(n), 900, 3200) * env(n, .0005, .012), .4, .002)), -15)
for i in range(3):
    n = int(.34 * SR)
    put(
        f'wade{i+1}',
        mixd((sweep(n, 500, 1900, .7) * env(n, .02, .09), 1., 0),
             (modal([640 + 90 * i, 910], [.05, .04], [.4, .3], n, 0.), .4, .05)), -15)
n = int(.4 * SR)
put(
    'cloth',
    bp(noise(n), 250, 2400) * np.sin(np.pi * np.linspace(0, 1, n)**.5)**2 * (.6 + .4 * np.sin(np.linspace(0, 60, n))),
    -15)
put(
    'land',
    mixd((bp(noise(n), 200, 1800) * env(n, .002, .07), .7, 0), (modal([88, 140], [.06, .04], [1, .5], n, .3), 1., 0)),
    -11)
n = int(.7 * SR)
t = np.arange(n) / SR
put(
    'dodge',
    mixd((paper(n, 34, 1400, 9000) * np.sin(np.pi * np.minimum(1, t / .6))**.8, 1., 0),
         (sweep(int(.4 * SR), 700, 3800, .5) * env(int(.4 * SR), .05, .12), .5, 0)), -9)
n = int(1.2 * SR)
t = np.arange(n) / SR
put('wings',
    paper(n, 11, 300, 2600) * (.5 + .5 * np.sin(2 * np.pi * 8.3 * t)), -15)
n = int(.9 * SR)
put(
    'moth',
    mixd((paper(n, 40, 2200, 9000) * np.exp(-np.arange(n) / SR / .25), .7, 0), (synth_mbox(86)[:n], .35, .0),
         (synth_mbox(93)[:n], .25, .07), (synth_mbox(98)[:n], .2, .13)), -12)
n = int(.3 * SR)
put('mothhit', mixd((synth_mbox(98)[:n] * fade(n), .5, 0), (bp(noise(n), 1500, 7000) * env(n, .001, .03), .4, 0)), -13)
# ---- time, requiem, reward
rv = perc('susp', .8, 0, 1.4)[::-1] * np.linspace(0, 1, int(1.4 * SR))[:, None]**2
put(
    'fermata',
    verb(
        mixd((rv[-int(.35 * SR):], .6, 0), (smpl('glass', 74, .8, 1.4, rel=.6), .7, .3),
             (smpl('tub2', 74, .7, 2.), .5, .35), (smpl('cb', 38, .9, 1.2, rel=.5), .5, .35)), .5, 'cath', 1.5), -7)
put(
    'req_ready',
    verb(
        mixd((perc('ratch', .6, 0, .5), .10, 0), (synth_mbox(81), .6, .35), (synth_mbox(77), .6, .55),
             (synth_mbox(82), .6, .75), (synth_mbox(81), .6, .95)), .35), -9)
rv = perc('clash', .95, -300, 1.6)[::-1] * np.linspace(0, 1, int(1.6 * SR))[:, None]**2.5
put(
    'req_on',
    verb(
        mixd((rv[-int(.55 * SR):], .5, 0), (perc('gong', .98, -200), .9, .55), (perc('giant', .98, -300), 1., .55),
             (smpl('org', 50, .95, 1.2, rel=.6), .5, .55), (smpl('org', 57, .95, 1.2, rel=.6), .4, .55),
             (smpl('chm', 62, .95, 1.4, rel=.7), .6, .55), (smpl('chf', 74, .95, 1.4, rel=.7), .6, .55),
             (smpl('chf', 69, .95, 1.4, rel=.7), .5, .55)), .4, 'cath', 2.), -3)
n = int(.6 * SR)
mt = bp(noise(n), 1800, 7500) * env(n, .03, .10) + bp(noise(n), 200, 900) * env(n, .12, .22) * .7
put(
    'heal',
    verb(mixd((mt, .7, 0), (synth_mbox(86)[:int(1.4 * SR)], .4, .05), (synth_mbox(90)[:int(1.4 * SR)], .4, .13)), .3),
    -11)
put(
    'page',
    verb(
        mixd((paper(int(.6 * SR), 13, 900, 6000), .7, 0), (smpl('cel', 86, .6, 1.2), .4, .15),
             (smpl('cel', 81, .6, 1.2), .4, .32), (smpl('glass', 74, .6, 1.6, rel=.6), .4, .1)), .4, 'cath'), -10)
for k, m in (('D4', 62), ('F4', 65), ('A4', 69), ('Bb4', 70)):
    put(
        'bell' + k,
        mixd((smpl('tub2', m, .95, 3.2), 1., 0),
             (smpl('tub', m - 12 if m - 12 >= 48 else m, .6, 3.2), .35, 0))[:int(3.4 * SR)] * fade(int(3.4 * SR), .6),
        -6)
put('bell_no', mixd((perc('anv', .5, -900, .7), .7, 0), (perc('bdrub', .8, 0, .9), .7, 0)), -10)
put(
    'bell_ok',
    verb(
        mixd(
            *[(smpl('tub2', m, .8, 2.6), .6, i * .12) for i, m in enumerate((62, 69, 74, 77))],
            *[(smpl('harp', m, .7, 2.), .35, i * .05) for i, m in enumerate((62, 65, 69, 74, 77, 81, 86))]), .4, 'cath',
        2.), -6)
# ---- iron and thorns
n = int(1.5 * SR)
t = np.arange(n) / SR
cr = np.sin(
    2 * np.pi * np.cumsum(170 + 60 * np.sin(2 * np.pi * 1.1 * t) + 40 * signal.lfilter([.01], [1, -.99], noise(n))) /
    SR)
cr = np.sign(cr) * np.abs(cr)**.4 * (.4 + .6 * (signal.lfilter([.004], [1, -.996],
                                                               np.abs(noise(n)) * 4) > .8))
put(
    'gate',
    verb(
        mixd((bp(cr, 200, 3200) * np.sin(np.pi * t / 1.5)**.6, .6, 0), (perc('anv', .6, -1200, .8), .3, 1.25),
             (perc('bd', .7, 0, .8), .6, 1.25)), .35), -8)
put(
    'thorns',
    verb(
        mixd((
            bp(noise(int(.9 * SR)) *
               (r.random(int(.9 * SR)) < .02) * 9, 400, 5000) * env(int(.9 * SR), .05, .35), 1., 0),
             (perc('bd', .8, -200, .9), .6, .05)), .25), -9)
# ---- creatures
n = int(.55 * SR)
put('hiss',
    bp(noise(n), 2200, 8800) * env(n, .12, .16) * (.7 + .3 * np.sin(np.linspace(0, 140, n))), -13)
put(
    'ignite',
    mixd((sweep(int(.6 * SR), 300, 2600, .6) * env(int(.6 * SR), .03, .16), 1., 0),
         (modal([70], [.12], [1.], int(.6 * SR), .2), .5, 0)), -8)

def wail(m0, m1, d, k=0):
    x = synth_sop(m0, d, 'ah', k)
    n = len(x)
    rr = 2**(np.interp(np.arange(n), [0, n * .35, n], [0, (m1 - m0) / 12, (m1 - m0 - 5) / 12]))
    p = np.cumsum(rr)
    p = p[p < n - 2]
    i = p.astype(int)
    f = (p - i)[:, None]
    return x[i] * (1 - f) + x[i + 1] * f

put(
    'wail',
    verb(
        mixd((wail(76, 83, 1.1), .8, 0), (wail(75, 81, 1.15, 3), .6, .03),
             (paper(int(1. * SR), 19, 600, 3000), .12, 0)), .6, 'cath', 1.4), -10)
put(
    'claw',
    mixd((sweep(int(.34 * SR), 900, 5200, .35) * env(int(.34 * SR), .08, .07), 1., 0),
         (modal([3100, 4700, 7300], [.12, .09, .06], [.3, .2, .15], int(.4 * SR), 0.), .3, .1)), -9)
put(
    'caw',
    mixd((paper(int(.5 * SR), 55, 700, 5200) * env(int(.5 * SR), .01, .14), 1., 0), (
        bp(
            np.sign(np.sin(2 * np.pi * np.cumsum(np.linspace(560, 380, int(.28 * SR))) / SR)) *
            (.6 + .4 * noise(int(.28 * SR))), 700, 3600) * env(int(.28 * SR), .01, .08), .5, .02)), -12)
put(
    'spin',
    mixd((sum(synth_mbox(m)[:int(1.2 * SR)] * g for m, g in ((90, .4), (93, .4), (97, .3))), .6, 0), (
        sweep(int(1.1 * SR), 600, 2600, .35) * (.5 + .5 * np.sin(np.linspace(0, 75, int(1.1 * SR)))) *
        np.sin(np.pi * np.linspace(0, 1, int(1.1 * SR))), .6, 0)), -11)
put(
    'blast',
    verb(
        mixd((smpl('org', 57, .95, .55, rel=.3), .7, 0), (smpl('org', 58, .95, .55, rel=.3), .6, 0),
             (smpl('org', 63, .95, .55, rel=.3), .5, 0),
             (sweep(int(.5 * SR), 200, 1400, .6) * env(int(.5 * SR), .01, .15), .4, 0)), .5, 'cath'), -8)
# ---- bosses
n = int(2.4 * SR)
t = np.arange(n) / SR
growl = bp(
    np.sign(
        np.sin(
            2 * np.pi *
            np.cumsum(47 + 9 * np.sin(2 * np.pi * .9 * t) + 6 * signal.lfilter([.01], [1, -.99], noise(n))) / SR)) *
    (.5 + .5 * np.abs(noise(n))), 60, 900) * np.sin(np.pi * np.minimum(1, t / 2.3))**.7
put(
    'roar',
    verb(
        mixd((growl, .7, 0), (smpl('tb', 38, .95, 1.7, rel=.6), .6, .05), (smpl('tu', 37, .95, 1.7, rel=.6), .6, .05),
             (smpl('tb', 44, .95, 1.7, rel=.6), .5, .08),
             (bp(cr[:n] if len(cr) >= n else np.pad(cr, (0, n - len(cr))), 200, 2600), .3, 0)), .4, 'cath', 1.2), -4)
n = int(.7 * SR)
put(
    'shears',
    mixd((sweep(int(.22 * SR), 1800, 6400, .25) * env(int(.22 * SR), .12, .04), .8, 0),
         (modal([1480, 2210, 3570, 5230], [.22, .18, .12, .08], [.5, .4, .3, .2], n, .8), .8, .17)), -6)
put(
    'slam',
    verb(
        mixd((perc('giant', .98, -400), 1., 0), (perc('bd', .98, -300), .9, 0), (
            bp(noise(int(1.2 * SR)) *
               (r.random(int(1.2 * SR)) < .03) * 8, 150, 2600) * env(int(1.2 * SR), .02, .4), .5, .03)), .35), -2)
put(
    'snap',
    mixd((smpl('svnspic', 93, .95, .2), .5, 0),
         (modal([830, 1690, 2570], [.10, .06, .04], [.8, .5, .3], int(.5 * SR), 1.), .7, 0),
         (sweep(int(.3 * SR), 5200, 700, .3) * env(int(.3 * SR), .001, .09), .5, 0)), -7)
n = int(1.4 * SR)
t = np.arange(n) / SR
put('gust', sweep(n, 180, 1100, .7) * np.sin(np.pi * t / 1.4)**1.2, -7)
put(
    'scold',
    verb(
        mixd((perc('slap', .95, 0, .6), .8, 0), (smpl('hpsi', 55, .9, .8), .4, 0), (smpl('hpsi', 56, .9, .8), .4, 0),
             (smpl('hpsi', 61, .9, .8), .4, 0)), .25), -6)
put(
    'boss_in',
    verb(
        mixd((perc('gong', .98, -300), .9, 0), (smpl('tb', 38, .95, 2.2, rel=.6), .5, 0),
             (smpl('tb', 45, .95, 2.2, rel=.6), .4, 0), (smpl('hn', 50, .95, 2.2, rel=.6), .4, 0),
             (smpl('vctrem', 50, .95, 2.6, rel=.6), .35, 0), (smpl('vntrem', 75, .95, 2.6, rel=.6), .3, 0),
             (perc('giant', .98, -300), .9, 0), (perc('giant', .98, -300), .9, 1.6)), .4, 'cath', 2.), -3)
# ---- interface
put('ui_tick', perc('wood', .7, 0, .12), -16)
put(
    'ui_ok',
    mixd((synth_mbox(81)[:int(1.2 * SR)] * fade(int(1.2 * SR), .5), .6, 0),
         (synth_mbox(86)[:int(1.2 * SR)] * fade(int(1.2 * SR), .5), .6, .09)), -11)
put(
    'start',
    verb(
        mixd((perc('gong', .8, -300), .8, 0), (smpl('chf', 74, .8, 2.2, rel=.9), .5, .1),
             (smpl('chm', 62, .8, 2.2, rel=.9), .5, .1), (smpl('vctrem', 50, .8, 2.4, rel=.8), .4, 0),
             (synth_mbox(81), .35, 1.0), (synth_mbox(77), .35, 1.3), (synth_mbox(82), .35, 1.6),
             (synth_mbox(81), .35, 1.9)), .5, 'cath', 1.5), -6)
put(
    'voice',
    verb(
        mixd(
            *[(smpl('harp', m, .8, 2.4), .35, i * .07)
              for i, m in enumerate((50, 57, 62, 65, 69, 74, 77, 81, 86, 89, 93))], *[
                  (smpl(i_, m, .85, 2.6, rel=1.2), g, .5)
                  for i_, m, g in (('vn', 74, .5), ('vn', 81, .45), ('va', 65, .4), ('vc', 50, .5), ('chf', 74, .55),
                                   ('chf', 81, .5), ('chm', 57, .45), ('chm', 62, .45))
              ], (smpl('tub', 62, .95, 3.), .5, .5), (smpl('crot', 98, .7, 2.), .15, .5),
            (perc('cres', .3, 0, 1.4), .12, 0)), .5, 'cath', 2.2), -4)
put(
    'fall',
    verb(
        mixd(
            *[(synth_mbox(m), .5, t_) for m, t_ in ((81, 0), (77, .42), (74, .98), (70, 1.75), (69, 2.8))],
            (smpl('cb', 38, .8, 3.2, rel=1.), .5, .3), (smpl('vctrem', 51, .6, 3., rel=1.), .25, .5)), .5, 'cath', 1.6),
    -6)
put(
    'gateok',
    verb(
        mixd(
            *[(smpl('cel', m, .7, 1.6), .5, i * .10) for i, m in enumerate((69, 73, 76, 81))],
            *[(smpl('harp', m, .7, 1.8), .4, i * .10) for i, m in enumerate((57, 61, 64, 69))],
            (smpl('tub2', 69, .7, 2.4), .35, .3)), .4), -8)
# ---- a stained window breaking, and a blade drawn across five strings
_s = r.bit_generator.state

def pane(n, f, d):
    t = np.arange(n) / SR
    return sum(
        g * np.sin(2 * np.pi * f * q * t + r.uniform(0, 6)) * np.exp(-t / (d * w))
        for q, g, w in ((1, 1, 1), (1.51, .6, .7), (2.31, .5, .5), (3.62, .35, .35)))

def window(k, spread, top):  # the lead gives, then every pane rings as it goes
    n = int(1.5 * SR)
    y = np.zeros((n, 2))
    b = modal([230, 410, 690], [.05, .04, .03], [1, .7, .5], int(.3 * SR), .6)
    y[:len(b)] += st(b) * .55
    for i in range(k):
        p = int(abs(r.normal(0, spread)) * SR)
        m = int(r.uniform(.12, .5) * SR)
        f = np.exp(r.uniform(np.log(1500), np.log(top)))
        x = pane(m, f, r.uniform(.02, .11)) * r.uniform(.25, 1) * (1 - p / n)**2
        m = min(m, n - p)
        pan = r.uniform(.15, .85)
        y[p:p + m] += x[:m, None] * np.array([[pan, 1 - pan]])
    s = shatter(int(.6 * SR), 40, 2600, 11000, .22)
    s = st(s)
    y[:len(s)] += s[:n] / (np.abs(s).max() + 1e-9) * 1.6
    return y

put('glass1', verb(window(46, .16, 6800), .30, 'hall', 1.3), -7)
put('glass2', verb(window(34, .12, 7600), .30, 'hall', 1.3), -7)
for j, (ms, dt) in enumerate(
    (((50, 57, 62, 64, 69), .011), ((69, 64, 62, 57, 50), .011), ((38, 50, 57, 62, 69, 74), .016))):
    q_ = verb(
        mixd(
            *[(smpl('harp', m, .95, .55 if j < 2 else 1.2, r.uniform(-4, 4)), .8 - .06 * i, i * dt)
              for i, m in enumerate(ms)]), .22, 'hall', .8)
    q_ = q_[:int((1.0 if j < 2 else 1.5) * SR)]
    put(f'strum{j+1}', q_ * fade(len(q_), .6), -9)
r.bit_generator.state = _s

# ---- ambience beds (seamless loops)
def bed(name, f, sec=14, db=-22):
    n = int(sec * SR)
    x = f(int((sec + 2) * SR))
    x = st(x) if x.ndim == 1 else x
    k = int(2 * SR)
    w = np.linspace(0, 1, k)[:, None]
    y = x[:n].copy()
    y[:k] = x[:k] * np.sqrt(w) + x[n:n + k] * np.sqrt(1 - w)
    y = y / np.abs(y).max() * 10**(db / 20) * 4
    save(name, y.astype(np.float32), 80, True)

def wind(n):
    o = []
    for c in (0, 1):
        f = 320 + 190 * signal.lfilter([.00004], [1, -.99996], noise(n) * 140)
        f = np.clip(np.abs(f), 120, 900)
        o.append(svf(noise(n), f, .35) + .4 * bp(noise(n), 60, 200))
    return np.stack(o, 1)

def garden(n):
    x = wind(n)
    t = np.arange(n) / SR
    x = x / np.abs(x).max()
    return x

def house(n):
    x = .35 * np.stack([bp(noise(n), 50, 240), bp(noise(n), 50, 240)], 1)
    t = np.arange(n) / SR
    for i in range(int(n / SR)):
        p = int(i * SR)
        c = perc('wood', .4, -500, .15)
        m = min(len(c), n - p)
        x[p:p + m] += c[:m] * .10 * (1 if i % 2 else .7)
    for i in range(4):
        p = int(r.uniform(0, n - 2 * SR))
        c = st(bp(cr, 150, 1400)) * np.array([[.6, .4]])
        x[p:p + len(c)] += c * .05
    return x

def church(n):
    x = .5 * np.stack([bp(noise(n), 70, 420), bp(noise(n), 70, 420)], 1)
    t = np.arange(n) / SR
    x += .05 * np.sin(2 * np.pi * 55 * t)[:, None] * (1 + .3 * np.sin(2 * np.pi * .2 * t))[:, None]
    for i in range(16):
        p = int(r.uniform(0, n - 2.5 * SR))
        f = r.uniform(900, 2100)
        m = int(.12 * SR)
        tt = np.arange(m) / SR
        d = np.sin(2 * np.pi * np.cumsum(f * (1 + .9 * tt / .12)) / SR) * np.exp(-tt / .025)
        d = verb(d, 1.2, 'cath', 2.)
        pan = r.uniform(.2, .8)
        m = min(len(d), n - p)
        x[p:p + m] += d[:m] * np.array([[pan, 1 - pan]]) * .55
    return x

if __name__ == '__main__':
    for nm, f in (('amb_garden', garden), ('amb_house', house), ('amb_choir', church)):
        bed(nm, f)
    pos = .25
    seg = []
    J = {}
    ck = np.zeros((int(.25 * SR), 2), np.float32)
    ck[int(.1 * SR):int(.1 * SR) + 6] = .9
    seg.append(ck)
    for k, x in OUT.items():
        e = np.where(np.abs(x).max(1) > 10**(-44 / 20))[0]
        x = x[:e[-1] + 1] if len(e) else x
        J[k] = [round(pos, 4), round(len(x) / SR, 4)]
        gap = np.zeros((int(.06 * SR), 2), np.float32)
        seg += [x, gap]
        pos += len(x) / SR + len(gap) / SR
    y = np.concatenate(seg)
    y = y.mean(1, keepdims=True) * 1.15
    y = np.repeat(np.clip(y, -1, 1), 2, 1)
    save('sfx', y, 96, False)
    subprocess.run([
        'ffmpeg', '-y', '-loglevel', 'error', '-i', MADE + '/sfx.wav', '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '72k',
        GAME + '/snd/sfx.mp3'
    ], check=True)
    json.dump(J, open(MADE + '/sfx.json', 'w'))
    print(len(J), 'sounds', round(pos, 1), 's')
