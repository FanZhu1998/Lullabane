# The players and the hall: notes, dynamics, two instruments made by calculation, mixing, echo and mastering.
import numpy as np, json, os, re, subprocess, soundfile as sf, numba as nb
from scipy import signal
from bank import SR, load, PC, GAME, MADE

IDX = json.load(open(MADE + '/recordings.json'))
_c = {}

def smp(s):
    f = s['f']
    if f not in _c:
        x = load(f)[s['on']:]
        n = min(len(x), int(9.5 * SR))
        _c[f] = np.ascontiguousarray(x[:n]).astype(np.float32)
    return _c[f]

# ---------- timpani: the drums as they were tuned that day ----------
DRUM = {1: 41.45, 2: 46.75, 3: 49.4, 4: 52.45, 5: 55.0}
for _s in IDX['timp']['s']:
    _d = int(re.search(r'Timpani(\d)', _s['f'])[1])
    _x = smp(_s).mean(1)[int(.05 * SR):int(.9 * SR)]
    _X = np.abs(np.fft.rfft(_x * np.hanning(len(_x)), 2**17))
    _fr = np.fft.rfftfreq(2**17, 1 / SR)
    _f = 440 * 2**((DRUM[_d] - 69) / 12)
    _m = (_fr > _f * 2**(-1.3 / 12)) & (_fr < _f * 2**(1.3 / 12))
    _p = 69 + 12 * np.log2(_fr[np.argmax(_X * _m)] / 440)
    _s['m'] = int(round(_p))
    _s['p'] = float(_p)
    _s['ps'] = 1.

# ---------- synthesised instruments ----------
def synth_mbox(midi, seed=0):
    """steel-comb music box tine: plucked cantilever, inharmonic overtones, tiny click, wooden case"""
    f = 440 * 2**((midi - 69) / 12)
    r = np.random.default_rng(int(midi * 7 + seed))
    n = int(SR * 3.6)
    t = np.arange(n) / SR
    d = 2.6 * 2**(-(midi - 72) / 26)
    y = np.zeros(n)
    for k, a, dk in ((1, 1, 1), (2.003, .16, .55), (3.01, .09, .38), (6.267, .20, .07), (9.9, .05, .045), (17.55, .05,
                                                                                                           .02)):
        if f * k < 17000:
            y += a * np.sin(2 * np.pi * f * k * t + r.uniform(0, .6)) * np.exp(-t / (d * dk * .42))
    y += .35 * np.sin(2 * np.pi * f * 1.0016 * t) * np.exp(-t / (d * .6))
    ck = r.normal(0, 1, n) * np.exp(-t / .0022)
    b, a = signal.butter(2, [2200 / (SR / 2), 9000 / (SR / 2)], 'band')
    y += .22 * signal.lfilter(b, a, ck)
    th = np.exp(-t / .018) * np.sin(2 * np.pi * 190 * t) * .05
    y += th
    y *= 1 - np.exp(-t / .0004)
    y /= np.abs(y).max()
    w = np.stack([y, np.roll(y, 9) * .96], 1).astype(np.float32)
    return w

def synth_sop(midi, dur, vowel='oo', seed=0, vel=.7):
    """distant wordless soprano (glottal pulse + formants + vibrato)"""
    f = 440 * 2**((midi - 69) / 12)
    r = np.random.default_rng(int(midi * 13 + seed))
    n = int(SR * (dur + .5))
    t = np.arange(n) / SR
    vib = np.clip(
        (t - .25) / .7, 0, 1) * .0085 * np.sin(2 * np.pi * (5.3 + .25 * np.sin(t * 1.3)) * t + r.uniform(0, 6))
    dr = np.cumsum(r.normal(0, 1, n // 400 + 2))
    dr = np.interp(np.arange(n),
                   np.arange(len(dr)) * 400, signal.lfilter([.06], [1, -.94], dr - dr.mean())) * .0004
    sc = -.028 * np.exp(-t / .05)
    ph = 2 * np.pi * np.cumsum(f * (1 + vib + dr + sc)) / SR
    F = {
        'oo': ((390, 70, 1), (760, 90, .33), (2750, 160, .10), (3300, 200, .05)),
        'ah': ((760, 90, 1), (1180, 110, .55), (2850, 170, .22), (3500, 200, .10)),
        'mm': ((280, 60, 1), (1000, 220, .10), (2300, 250, .05), (3200, 300, .02))
    }[vowel]
    y = np.zeros(n)
    for k in range(1, 40):
        fk = f * k
        if fk > 12000:
            break
        g = sum(a / np.sqrt(((fk - c) / b)**2 + 1) for c, b, a in F) + .012
        y += g / k**.55 * np.sin(k * ph + .3 * k)
    br = r.normal(0, 1, n)
    b, a = signal.butter(2, [f * 1.2 / (SR / 2), min(.9, 5200 / (SR / 2))], 'band')
    y += .028 * signal.lfilter(b, a, br)
    env = np.minimum(1, t / .16)**1.3 * np.minimum(1, np.clip((dur + .42 - t) / .40, 0, 1))**1.2
    y *= env
    y /= np.abs(y).max() + 1e-9
    return np.stack([y, y], 1).astype(np.float32)

# ---------- voice ----------
@nb.njit(cache=True, fastmath=True)
def voice(out, start, x, rate, gl, gr, n, att, rel, off, ls, le, xf, g0, g1, g2, pk):
    N = out.shape[0]
    m = x.shape[0]
    pos = off
    looped = le > ls
    span = le - ls
    for i in range(n):
        j = start + i
        if j >= 0 and j < N:
            k = int(pos)
            fr = pos - k
            if k + 2 >= m:
                break
            km = k - 1 if k > 0 else 0
            for c in range(2):
                a, b, d, e = x[km, c], x[k, c], x[k + 1, c], x[k + 2, c]
                v = b + .5 * fr * (d - a + fr * (2 * a - 5 * b + 4 * d - e + fr * (3 * (b - d) + e - a)))
                if looped and pos > le - xf:
                    q = pos - span
                    kk = int(q)
                    ff = q - kk
                    w = (pos - (le - xf)) / xf
                    v2 = x[kk, c] * (1 - ff) + x[kk + 1, c] * ff
                    v = v * np.sqrt(1 - w) + v2 * np.sqrt(w)
                e_ = 1.0
                if i < att:
                    e_ = i / att
                    e_ = e_ * e_ * (3 - 2 * e_)
                r_ = n - i
                if r_ < rel:
                    q_ = r_ / rel
                    e_ *= q_ * q_ * (3 - 2 * q_)
                u = i / n
                s = (g0 + (g1 - g0) * (u / pk)) if u < pk else (g1 + (g2 - g1) * ((u - pk) / (1 - pk)))
                out[j, c] += v * e_ * s * (gl if c == 0 else gr)
        pos += rate
        if looped and pos >= le:
            pos -= span

# default mix: gain dB, pan -1..1, bus, attack s, release s
MIX = {
    'vc': (-7, .28, 'str', .09, .30),
    'vcspic': (-5, .28, 'str', .002, .12),
    'vcpizz': (-6, .28, 'str', .001, .3),
    'vctrem': (-9, .28, 'str', .06, .25),
    'va': (-8, .12, 'str', .10, .30),
    'vaspic': (-7, .12, 'str', .002, .12),
    'vapizz': (-8, .12, 'str', .001, .3),
    'vatrem': (-10, .12, 'str', .06, .25),
    'vn': (-7, -.30, 'str', .10, .32),
    'vnspic': (-7, -.30, 'str', .002, .12),
    'vnpizz': (-8, -.30, 'str', .001, .3),
    'vntrem': (-10, -.30, 'str', .06, .25),
    'svn': (-4, -.14, 'solo', .05, .22),
    'svnspic': (-6, -.14, 'solo', .001, .1),
    'svc': (-3, .16, 'solo', .05, .25),
    'cb': (-5, .40, 'low', .08, .3),
    'cbspic': (-3, .40, 'low', .002, .12),
    'cbpizz': (-2, .40, 'low', .001, .35),
    'harp': (-6, -.42, 'key', .001, .6),
    'org': (-11, 0, 'org', .04, .22),
    'orgq': (-11, 0, 'org', .05, .3),
    'ped': (-7, 0, 'org', .05, .25),
    'hpsi': (-8, -.20, 'key', .0005, .10),
    'hpsih': (-9, -.20, 'key', .0005, .10),
    'tub': (-7, .35, 'bell', .0005, 1.5),
    'tub2': (-8, .35, 'bell', .0005, 1.5),
    'glock': (-13, -.35, 'bell', .0005, .8),
    'cel': (-9, -.36, 'key', .0005, .7),
    'crot': (-15, .3, 'bell', .0005, 1.),
    'glass': (-10, .3, 'choir', .4, .8),
    'xyl': (-11, .30, 'perc', .0005, .4),
    'cl': (-7, .10, 'wind', .05, .15),
    'clst': (-8, .10, 'wind', .002, .1),
    'fl': (-8, -.08, 'wind', .06, .18),
    'bn': (-6, .18, 'wind', .04, .15),
    'bnst': (-6, .18, 'wind', .002, .1),
    'hn': (-7, -.38, 'brass', .06, .25),
    'hnst': (-5, -.38, 'brass', .003, .15),
    'tb': (-7, .34, 'brass', .05, .22),
    'tbst': (-5, .34, 'brass', .003, .15),
    'tu': (-6, .42, 'brass', .05, .22),
    'tust': (-4, .42, 'brass', .003, .15),
    'tp': (-10, .05, 'brass', .04, .18),
    'chf': (-8, -.12, 'choir', .14, .45),
    'chm': (-8, .14, 'choir', .14, .45),
    'timp': (-2, .22, 'perc', .0005, .8),
    'mbox': (-9, -.05, 'mbox', .0003, .6),
    'sop': (-10, .04, 'choir', .02, .1),
    'bd': (0, 0, 'perc', .0005, 1.5),
    'bdroll': (-5, 0, 'perc', .0005, .6),
    'bdrub': (-8, 0, 'perc', .0005, .6),
    'giant': (0, -.1, 'perc', .0005, 1.),
    'stick': (-4, .15, 'perc', .0005, .6),
    'snr': (-9, -.12, 'perc', .0005, .4),
    'clash': (-10, -.05, 'perc', .0005, 2.),
    'cres': (-10, .15, 'perc', .001, .3),
    'susp': (-12, .15, 'perc', .0005, 2.),
    'cbow': (-12, .2, 'choir', .2, 1.),
    'gong': (-5, .1, 'perc', .0005, 4.),
    'anv': (-13, .35, 'perc', .0005, .8),
    'wood': (-12, .25, 'perc', .0005, .2),
    'wood3': (-12, -.25, 'perc', .0005, .2),
    'ratch': (-13, .3, 'perc', .0005, .2),
    'tri': (-18, -.3, 'perc', .0005, 1.),
    'slap': (-9, .1, 'perc', .0005, .2),
}
SEND = {
    'str': .34, 'low': .16, 'solo': .40, 'key': .34, 'org': .42, 'bell': .50, 'wind': .38, 'brass': .36, 'choir': .58,
    'perc': .26, 'mbox': .42
}

def n2m(s):
    m = re.match(r'([A-Ga-g])([#b]*)(-?\d)$', s)
    return PC[m[1].lower()] + m[2].count('#') - m[2].count('b') + 12 * (int(m[3]) + 1)

def mel(txt, start=0.):
    """'A5:2 F5:1 | r:1' -> [(beat,dur,midi)]"""
    o = []
    b = start
    for tok in txt.replace('|', ' ').split():
        n, d = tok.split(':')
        d = float(d)
        if n != 'r':
            o.append((b, d, [n2m(q) for q in n.split('+')]))
        b += d
    return o, b

QUAL = {
    '': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'dim': (0, 3, 6), 'dim7': (0, 3, 6, 9),
    'm6': (0, 3, 7, 9), '6': (0, 4, 7, 9), 'maj7': (0, 4, 7, 11), 'm7b5': (0, 3, 6, 10), '7b9': (0, 4, 7, 10, 1),
    'sus': (0, 5, 7), '7sus': (0, 5, 7, 10), '5': (0, 7), 'aug': (0, 4, 8)
}

def chord(c):
    m = re.match(r'([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$', c)
    r = PC[m[1][0].lower()] + (m[1][1:] == '#') - (m[1][1:] == 'b')
    pcs = [(r + q) % 12 for q in QUAL[m[2]]]
    b = r if not m[3] else PC[m[3][0].lower()] + (m[3][1:] == '#') - (m[3][1:] == 'b')
    return pcs, b % 12

def near(pc, ref):
    d = (pc - ref) % 12
    return ref + (d if d <= 6 else d - 12)

def voicing(pcs, prev, lo, hi, k):
    """k voices in [lo,hi], smooth from prev"""
    import itertools
    cand = [p for p in range(lo, hi + 1) if p % 12 in pcs]
    best = None
    need = pcs[:3]
    gap = next(
        g for g in (3, 2, 1) if any(all(b - a >= g for a, b in zip(v, v[1:])) for v in itertools.combinations(cand, k)))
    for v in itertools.combinations(cand, k):
        if any(b - a < gap for a, b in zip(v, v[1:])):
            continue
        miss = sum(p not in [q % 12 for q in v] for p in need)
        sp = sum(max(0, (b - a) - 9) for a, b in zip(v, v[1:]))
        mv = sum(abs(a - b) for a, b in zip(v, prev)) if prev else abs(np.mean(v) - (lo + hi) / 2) * k
        s = miss * 14 + sp * 1.5 + mv
        if best is None or s < best[0]:
            best = (s, v)
    return list(best[1])

class Song:
    def __init__(s, bpm, bpb, bars, lilt=0., tail=9., seed=3, loop=True):
        s.bpm = bpm
        s.spb = 60 / bpm
        s.bpb = bpb
        s.bars = bars
        s.L = int(round(bars * bpb * s.spb * SR))
        s.N = s.L + int(tail * SR)
        s.lilt = lilt
        s.loop = loop
        s.bus = {}
        s.r = np.random.default_rng(seed)
        s.stem = 'a'
        s.g = 0.
        s.last = {}

    def t(s, beat):
        b = beat % s.bpb
        f = 0.
        if s.lilt and s.bpb == 3:  # Viennese lilt: second beat a hair early
            f = -s.lilt * np.interp(b, [0, 1, 2, 3], [0, 1, .28, 0])
        return (beat + f) * s.spb

    def B(s, bus):
        k = (s.stem, bus)
        if k not in s.bus:
            s.bus[k] = np.zeros((s.N, 2), np.float32)
        return s.bus[k]

    def pick(s, inst, midi, vel):
        I = IDX[inst]
        nl = I['nl']
        L = min(nl - 1, int(vel * nl * .999))
        c = I['s']
        lay = [q for q in c if q['l'] == L] or c
        if I['kind'] == 'perc':
            S = lay
        else:
            d = min(abs(q['m'] - midi) for q in lay)
            if d > 3:
                d2 = min(abs(q['m'] - midi) for q in c)
                if d2 < d:
                    lay = c
                    d = d2
            S = [q for q in lay if abs(q['m'] - midi) == d]
        k = (inst, L, S[0]['f'])
        i = s.last.get(k, -1) + 1
        s.last[k] = i
        return S[i % len(S)]

    def n(
            s, inst, beat, dur, midi=60, vel=.7, gain=0., pan=None, att=None, rel=None, leg=False, sw=None, hum=1.,
            det=0., ring=False, bus=None, off=0., tag=None):
        """one note; sw=(g0,g1,g2,peakpos) shapes the dynamic"""
        mg, mp, mb, ma, mr = MIX[inst]
        bus = (tag or inst, bus or mb)
        pan = mp if pan is None else pan
        att = ma if att is None else att
        rel = mr if rel is None else rel
        g = 10**((mg + gain + s.g) / 20) * (vel / .7)**1.5 * .052
        th = (pan + 1) * np.pi / 4
        gl, gr = np.cos(th) * 1.414 * g, np.sin(th) * 1.414 * g
        t0 = s.t(beat) + s.r.normal(0, .0045) * hum
        t1 = s.t(beat + dur)
        if inst == 'mbox':
            x = _c.setdefault(('mb', midi), synth_mbox(midi))
            wow = s.r.normal(0, 2.2)
            voice(
                s.B(bus or mb), int(t0 * SR), x, 2**((det + wow) / 1200), gl * 4.4, gr * 4.4, int(3.4 * SR), 12,
                int(.6 * SR), 0., 0., 0., 1., 1., 1., 1., .5)
            return
        if inst == 'sop':
            x = synth_sop(midi, t1 - t0, ('oo', 'ah', 'mm')[int(off)] if off else 'oo', seed=int(beat * 4))
            voice(
                s.B(bus or mb), int((t0 - .06) * SR), x, 1., gl * 5, gr * 5,
                len(x) - 4, 50, 2000, 0., 0., 0., 1., 1., 1., 1., .5)
            return
        q = s.pick(inst, midi, vel)
        I = IDX[inst]
        x = smp(q)
        g = q['g']
        if I['kind'] == 'perc':
            rate = 2**(det / 1200)
            lead = 0
        else:
            cor = (q['p'] - q['m']) if q.get('ps', 0) > .5 and abs(q['p'] - q['m']) < .45 and inst not in (
                'tub', 'tub2', 'glock', 'crot', 'xyl', 'cel') else 0.
            rate = 2**((midi - q['m'] - cor) / 12 + (det + s.r.normal(0, 1.5)) / 1200)
            lead = I['lead']
        sv = sw or (1., 1., 1., .5)
        if I['kind'] == 'sus':
            ls, le = q['ls'] - q['on'], min(q['le'] - q['on'], len(x) - 8)
            xf = min(.45 * SR, (le - ls) * .4)
            of = 0.
            if leg:
                of = .10 * SR
                att = max(att, .07)
            n = int((t1 - t0 + lead + (rel * .8 if not leg else rel)) * SR)
            voice(
                s.B(bus or mb), int((t0 - lead) * SR), x, rate, gl * g, gr * g, n, att * SR, rel * SR, of, float(ls),
                float(le), float(xf), *sv)
        else:
            nmax = int((len(x) - 4) / rate)
            n = nmax if (
                ring or I['kind'] == 'perc' or inst in (
                    'harp', 'tub', 'tub2', 'chime', 'glock', 'cel', 'crot', 'timp', 'xyl', 'cbpizz', 'vcpizz', 'vapizz',
                    'vnpizz', 'vcspic', 'vaspic', 'vnspic', 'cbspic')) else min(nmax, int((t1 - t0 + rel) * SR))
            voice(
                s.B(bus or mb), int((t0 - lead) * SR), x, rate, gl * g, gr * g, n, max(1., att * SR),
                min(rel * SR, n * .7), off * SR, 0., 0., 1., *sv)

    def line(s, inst, notes, vel=.7, leg=True, tr=0, arc=None, **k):
        """melodic line; notes from mel(); slurred, with a phrase arc over 4 bars"""
        prev = None
        for b, d, ps in notes:
            v = vel
            if arc:
                v = vel * (1 + arc * np.sin(np.pi * ((b / (s.bpb * 4)) % 1)))
            sw = k.get('sw') or ((.80, 1., .86, .45) if d >= 1.5 else (.95, 1., .92, .4))
            kk = {q: w
                  for q, w in k.items() if q != 'sw'}
            for p in ps:
                s.n(
                    inst, b, d * (1.02 if leg else .86), p + tr, min(1, v * s.r.uniform(.95, 1.05)), leg=leg and
                    prev is not None and abs(prev - b) < .02, sw=sw, **kk)
            prev = b + d

    def prog(s, ch, start=0, barsper=1):
        """'Dm|Gm Bb|...' -> [(beat,dur,name)]"""
        o = []
        b = start
        for bar in ch.replace('\n', ' ').split('|'):
            cs = bar.split()
            if not cs:
                continue
            for c in cs:
                o.append((b, s.bpb / len(cs), c))
                b += s.bpb / len(cs)
        return o

# ---------- mixing ----------
def make_ir(rt_lo, rt_mid, rt_hi, pre=.018, seed=5, er=.5, length=None):
    r = np.random.default_rng(seed)
    n = int((length or max(rt_lo, rt_mid) * 1.15) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    bands = ((40, 250, rt_lo), (250, 900, (rt_lo + rt_mid) / 2), (900, 2800, rt_mid),
             (2800, 6500, (rt_mid + rt_hi) / 2), (6500, 15000, rt_hi))
    w = (1., .95, .8, .5, .26)
    for (a, b, rt), g in zip(bands, w):
        sos = signal.butter(2, [a / (SR / 2), b / (SR / 2)], 'band', output='sos')
        x = signal.sosfilt(sos, r.normal(0, 1, (n, 2)), axis=0)
        x /= np.sqrt(np.mean(x[:SR // 4]**2))
        out += g * x * (10**(-3 * t / rt))[:, None] * (1 - np.exp(-t / .03))[:, None]
    e = np.zeros((n, 2))
    for i in range(22):
        d = int(r.uniform(.006, .085) * SR)
        c = i % 2
        e[d, c] += r.choice([-1, 1]) * .9 * np.exp(-d / SR / .05)
        e[d + int(r.uniform(5, 40)), 1 - c] += r.choice([-1, 1]) * .4 * np.exp(-d / SR / .05)
    out = out * .035 + e * er
    p = int(pre * SR)
    out = np.concatenate([np.zeros((p, 2)), out])[:n]
    return (out / np.sqrt((out**2).sum() / 2)).astype(np.float32)

IRS = {'hall': (3.2, 2.5, 1.1), 'cath': (6.8, 5.4, 1.9), 'room': (1.2, .9, .5)}
_ir = {}

def ir(name):
    if name not in _ir:
        _ir[name] = make_ir(
            *IRS[name], pre={'hall': .022, 'cath': .04, 'room': .006}[name],
            length={'hall': 3.6, 'cath': 7., 'room': 1.4}[name])
    return _ir[name]

@nb.njit(cache=True, fastmath=True)
def comp(x, thr, ratio, att, rel, knee=6.):
    n = x.shape[0]
    e = 0.
    g = np.empty(n, np.float32)
    for i in range(n):
        a = max(abs(x[i, 0]), abs(x[i, 1]))
        a = a * a
        c = att if a > e else rel
        e = c * e + (1 - c) * a
        db = 10 * np.log10(e + 1e-12)
        o = db - thr
        if o < -knee / 2:
            r = 0.
        elif o > knee / 2:
            r = o * (1 - 1 / ratio)
        else:
            r = (o + knee / 2)**2 / (2 * knee) * (1 - 1 / ratio)
        g[i] = 10**(-r / 20)
    return g

@nb.njit(cache=True, fastmath=True)
def limit(x, ceil, la, rel):
    n = x.shape[0]
    need = np.ones(n + la, np.float32)
    for i in range(n):
        a = max(abs(x[i, 0]), abs(x[i, 1]))
        if a > ceil:
            need[i] = ceil / a
    # min over lookahead then smooth
    g = 1.
    out = np.empty_like(x)
    cur = np.empty(n, np.float32)
    # sliding minimum
    dq = np.empty(n + la, np.int64)
    h = 0
    tq = 0
    for i in range(n + la):
        while tq > h and need[dq[tq - 1]] >= need[i]:
            tq -= 1
        dq[tq] = i
        tq += 1
        if dq[h] <= i - la:
            h += 1
        if i >= la - 1 and i - la + 1 < n:
            cur[i - la + 1] = need[dq[h]]
    att = np.exp(-1 / (la / 4.))
    for i in range(n):
        t = cur[i]
        if t < g:
            g = att * g + (1 - att) * t
        else:
            g = rel * g + (1 - rel) * t
        out[i, 0] = x[i, 0] * g
        out[i, 1] = x[i, 1] * g
    return out

def shelf(x, f, db, kind):
    A = 10**(db / 40)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / 2 * np.sqrt(2)
    c = np.cos(w)
    s = 2 * np.sqrt(A) * al
    if kind == 'hi':
        b = [A * ((A + 1) + (A - 1) * c + s), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - s)]
        a = [(A + 1) - (A - 1) * c + s, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - s]
    else:
        b = [A * ((A + 1) - (A - 1) * c + s), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - s)]
        a = [(A + 1) + (A - 1) * c + s, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - s]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0).astype(np.float32)

def bell(x, f, db, q):
    A = 10**(db / 40)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A])
    a = np.array([1 + al / A, -2 * c, 1 - al / A])
    return signal.lfilter(b / a[0], a / a[0], x, axis=0).astype(np.float32)

def hp(x, f):
    return signal.sosfilt(signal.butter(2, f / (SR / 2), 'high', output='sos'), x, axis=0).astype(np.float32)

def lp(x, f):
    return signal.sosfilt(signal.butter(2, f / (SR / 2), 'low', output='sos'), x, axis=0).astype(np.float32)

BUSEQ = {
    'str': lambda x: bell(hp(x, 60), 2600, -1.5, 1.), 'low': lambda x: shelf(hp(x, 30), 110, 1.5, 'lo'),
    'solo': lambda x: bell(hp(x, 120), 3200, -2., 1.2), 'key': lambda x: hp(x, 70), 'org': lambda x: hp(x, 28),
    'bell': lambda x: hp(x, 140), 'wind': lambda x: hp(x, 90), 'brass': lambda x: bell(hp(x, 45), 380, -1.5, 1.),
    'choir': lambda x: shelf(hp(x, 110), 5200, 1.5, 'hi'), 'perc': lambda x: hp(x, 28),
    'mbox': lambda x: bell(hp(x, 200), 900, 1.5, 1.)
}

def fastlufs(x):
    """K-weighted gated loudness, quick"""
    m = x[::1]
    y = signal.lfilter([1.53090959, -2.65116903, 1.16916686], [1, -1.66363794, .71238065], m, axis=0)
    y = signal.lfilter([1, -2, 1], [1, -1.98916967, .98919159], y, axis=0)
    h = int(.1 * SR)
    n = len(y) // h
    p = (y[:n * h]**2).reshape(n, h, 2).mean(1).sum(1)
    p = np.convolve(p,
                    np.ones(4) / 4, 'valid')
    L = -.691 + 10 * np.log10(p + 1e-12)
    g = L > -70
    if not g.any():
        return -99.
    r = -.691 + 10 * np.log10(p[g].mean()) - 10
    g2 = L > r
    return -.691 + 10 * np.log10(p[g2].mean())

def mixstem(s, stem, irn='hall', wet=1., send=None, bal=None):
    dry = np.zeros((s.N, 2), np.float32)
    rv = np.zeros((s.N, 2), np.float32)
    lv = {}
    for k in [k for k in s.bus if k[0] == stem]:
        (tag, b), x = k[1], s.bus.pop(k)
        y = BUSEQ[b](x)
        l = fastlufs(y[:s.L])
        tg = (bal or {}).get(tag, BAL.get(tag, BALB.get(b, -26)))
        y *= np.float32(10**((tg - l) / 20))
        lv[tag] = (round(l, 1), tg)
        dry += y
        rv += y * ((send or {}).get(tag, (send or {}).get(b, SEND[b])))
        del x
    I = ir(irn)
    L = np.stack([signal.fftconvolve(rv[:, 0], I[:, 0])[:s.N],
                  signal.fftconvolve(rv[:, 1], I[:, 1])[:s.N]], 1).astype(np.float32)
    L = hp(L, 130)
    out = dry + L * wet
    if s.loop:  # fold the ringing tail back onto the start: seamless loop
        o = out[:s.L].copy()
        tl = out[s.L:]
        k = 0
        while k < len(tl):
            m = min(s.L, len(tl) - k)
            o[:m] += tl[k:k + m]
            k += m
        out = o
    return out, lv

def lufs(x):
    import pyloudnorm as pl
    return pl.Meter(SR).integrated_loudness(x.astype(np.float64))

def master(x, target, ceil=-1.2, cthr=-19, ratio=1.7, hi=1.0, lo=.5):
    x = shelf(shelf(x, 7500, hi, 'hi'), 95, lo, 'lo')
    x = x * 10**((target - lufs(x)) / 20)
    # loop-safe: run dynamics on a doubled signal, keep the second half
    d = np.concatenate([x, x])
    g = comp(d, cthr, ratio, np.exp(-1 / (.012 * SR)), np.exp(-1 / (.22 * SR)))
    d = d * g[:, None]
    d = d[len(x):]
    d = d * 10**((target - lufs(d)) / 20)
    dd = np.concatenate([d, d])
    dd = limit(dd, 10**(ceil / 20), int(.004 * SR), np.exp(-1 / (.09 * SR)))
    return dd[len(x):]

# loudness targets (LUFS while playing) relative to a mix that sits near -18
BALB = {
    'str': -26, 'low': -26, 'solo': -20, 'key': -27, 'org': -26, 'bell': -28, 'wind': -26, 'brass': -24, 'choir': -25,
    'perc': -25, 'mbox': -22
}
BAL = {
    'cbpizz': -25, 'cb': -27, 'cbspic': -24, 'vcspic': -21.5, 'vaspic': -25, 'vnspic': -26, 'vnpizz': -29,
    'vapizz': -29, 'vcpizz': -27, 'vntrem': -27, 'vatrem': -28, 'vctrem': -26, 'harp': -26.5, 'cel': -29, 'svn': -20,
    'svc': -19.5, 'vn': -23, 'va': -27, 'vc': -26, 'bd': -22, 'giant': -23, 'timp': -23, 'snr': -28, 'gong': -28,
    'clash': -29, 'cres': -30, 'susp': -33, 'wood': -34, 'wood3': -34, 'tub': -26, 'tub2': -27, 'glock': -32,
    'crot': -34, 'tri': -37, 'anv': -29, 'xyl': -28, 'stick': -25, 'hpsi': -23, 'hpsih': -26, 'org': -25, 'ped': -26,
    'orgq': -26, 'chf': -25, 'chm': -26, 'sop': -23, 'hn': -23, 'tb': -24, 'hnst': -24, 'tbst': -24, 'tust': -26,
    'tu': -27, 'cl': -25, 'fl': -26, 'bn': -24, 'bnst': -25, 'mbox': -22, 'glass': -31, 'cbow': -34, 'side': -33
}
PRE = .4

def save(name, x, kbps=128, loop=True):
    p = int(PRE * SR)
    y = np.concatenate([x[-p:], x, x[:p]]) if loop else x
    w = f'{MADE}/{name}.wav'
    sf.write(w, np.clip(y, -1, 1), SR, subtype='PCM_16')
    m = f'{GAME}/snd/{name}.mp3'
    subprocess.run([
        'ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-joint_stereo', '1',
        '-ar', '44100', m
    ], check=True)
    print(
        f'{name:14s} {len(x)/SR:6.2f}s  {lufs(x):6.1f} LUFS  peak {20*np.log10(np.abs(x).max()+1e-9):5.1f}  {os.path.getsize(m)//1024} KB'
    )
    return m
