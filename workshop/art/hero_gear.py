# gloves, stockings, laced boots, the Tine, her winding key, the great bow, and the folded wings
from hero_base import *
from hero_dress import *
from hero_hair import ribbonloop, satin
import motifs as mo

GL = L['gear']

def limb(K, name, mask, off, rect, kind, uvf, paint, tint=(1, 1, 1), smoothit=0, sg=1):
    V, F, u, I = sub(mask)
    N, _ = vnormals(V, F)
    nb = [set() for _ in V]
    for q in F:
        for a, b in zip(q, q[1:] + q[:1]):
            nb[a].add(b)
            nb[b].add(a)
    for _ in range(smoothit):
        V = np.array([v * .5 + V[list(x)].mean(0) * .5 for v, x in zip(V, nb)])
    V = V + N * off
    hv, hf = catclark(V, F, n=1)
    w = {b: a[u] for b, a in BW.items() if a[u].max() > .01}
    uv = uvf(V, F, I, u)
    hu = catclark(V, F, (uv, ), n=1)[2]
    return K.add(name, (hv, hf, hu), (V, F, uv), GL, rect, kind, w, paint=paint, tint=tint)

def gear(K):
    t0 = time.time()
    hand = sum(BW[k + s] for k in ('fore', 'hand', 'fing', 'fin2', 'thumb') for s in 'LR')
    # ---- kid gloves to above the elbow, three points on the back, laced inside the wrist
    R1 = (512, 0, 890, 420)

    def guv(sg):
        def f(V, F, I, u):
            uv = np.zeros((len(V), 2))
            for f_, i in zip(F, I):
                uv[list(f_)] = VT[FT[i]]
            a, b, c = B['armL'][0], B['foreL'][0], B['handL'][0]
            P = V * (sg, 1, 1)
            t = (P - b) @ (c - b) / ((c - b) @ (c - b))
            x, y, _ = frame(c - b, (0, 0, 1))
            q = P - (b + np.clip(t, -.3, 1)[:, None] * (c - b))
            an = np.arctan2(q @ y, q @ x)
            L_ = np.clip((t + .35) / 1.95, 0, 1)
            return np.stack([.5 + np.sin(an / 2) * .49 * np.sign(np.cos(an / 2)), L_], 1)

        return f

    def gp_(c):
        n = tilefbm(c.H, c.W, 1.4, 41)
        wr = np.sin(c.v * c.H * .55 + np.sin(c.u * 9) * 2.2 + n * 1.3) * np.exp(-(
            (c.v - .70) / .09)**2) + .7 * np.sin(c.v * c.H * .5 + np.sin(c.u * 7 + 1) * 2 +
                                                 n) * np.exp(-((c.v - .17) / .08)**2)
        st = sum(np.exp(-((c.u - x) / .008)**2)
                 for x in (.40, .50, .60)) * smooth(.74, .77, c.v) * (1 - smooth(.86, .89, c.v))
        col = np.ones((c.H, c.W, 3)) * np.array([.066, .057, .072]) * (1 + .10 * n)[..., None]
        col = mixc(col, (.17, .15, .185), st * .9)
        e = np.exp(-((c.v - .022) / .012)**2)
        col = mixc(col, (.15, .13, .165), e * .8)
        return dict(
            col=col * (.5 + .5 * c.ao)[..., None], rough=.40 + .06 * n,
            h=wr * 3.2e-4 + n * 2e-5 + st * 3.5e-4 + e * 4e-4)

    for S, sg in (('L', 1), ('R', -1)):
        limb(
            K, 'glove' + S,
            lambda q, sg=sg: all(ARM[j] > .42 for j in q) and all(hand[j] > .15 for j in q) and W0[q[0], 0] * sg > 0,
            .0014, R1, 'silk', guv(sg), gp_ if sg > 0 else None)
    # ---- silk stockings with a seam and a clocked thorn
    R2 = (0, 520, 300, 1016)

    def suv(sg):
        def f(V, F, I, u):
            c = np.array([
                np.interp(V[:, 2], [.06, .50, .89], [.165, .138, .088]),
                np.interp(V[:, 2], [.06, .50, .89], [.0, -.030, -.016])
            ]).T
            P = V * (sg, 1, 1)
            a = np.arctan2(P[:, 0] - c[:, 0], -(P[:, 1] - c[:, 1]))
            return np.stack([.5 + np.sin(a / 2) * .49, np.clip((.86 - V[:, 2]) / .76, 0, 1)], 1)

        return f

    def sp(c):
        n = tilefbm(c.H, c.W, .8, 51)
        m = drawn(
            c.W, c.H, lambda g: (
                mo.vine(g, [(150, 496), (158, 420), (140, 350), (156, 280),
                            (148, 200)], 3.6, 1., 1.2, 3, 26, 22), at(g, 148, 188, 15, 0, 1, mo.rosehead, 2)), 2)
        sk = np.array([.42, .36, .37])
        k = np.clip(.58 + .42 * np.abs(c.u - .5) * 2, 0, 1)
        col = mixc(sk, (.040, .034, .046), np.clip(.74 + .2 * k + .04 * n, 0, 1))
        col = mixc(col, (.030, .026, .036), m * .95)
        e = np.exp(-(np.minimum(c.u, 1 - c.u) / .010)**2)
        col = mixc(col, (.02, .018, .024), e)
        return dict(col=col, rough=.42 + .2 * m, h=n * 1.2e-5 + m * 1.4e-4 + e * 3e-4)

    for S, sg in (('L', 1), ('R', -1)):
        limb(
            K, 'stock' + S,
            lambda q, sg=sg: all(.10 < Z[j] < .845
                                 for j in q) and max(ARM[j]
                                                     for j in q) < .05 and all(LEG[j] > .5
                                                                               for j in q) and W0[q[0], 0] * sg > 0,
            .0018, R2, 'silk', suv(sg), sp if sg > 0 else None)
    drawers(K)
    boots(K)
    tine(K)
    key(K)
    greatbow(K)
    wings(K)
    print('gear', round(time.time() - t0, 1))

def drawers(K):
    """black cambric drawers, gathered above the knee, for when the skirts fly up"""
    lo, hi = .610, 1.015
    V, F, u, I = sub(lambda q: all(lo < Z[j] < hi for j in q) and max(ARM[j] for j in q) < .05)
    nb = [set() for _ in V]
    for q in F:
        for a, b in zip(q, q[1:] + q[:1]):
            nb[a].add(b)
            nb[b].add(a)
    for _ in range(9):
        V = V * .35 + np.array([V[list(x)].mean(0) for x in nb]) * .65
    N, _ = vnormals(V, F)
    z = V[:, 2]
    cx = np.interp(z, [.60, .80, .90, 1.02], [.128, .104, .05, 0.]) * np.sign(V[:, 0])
    a = np.arctan2(V[:, 0] - cx, -(V[:, 1] + .01))
    p = smooth(lo, .70, z) * (1 - smooth(.86, .99, z))
    V = V + N * (.0105 + .021 * p + .0035 * np.sin(a * 11) * p)[:, None]
    hv, hf = catclark(V, F, n=1)
    w = {
        b: A_[u]
        for b, A_ in BW.items() if A_[u].max() > .01 and b in ('hips', 'spine', 'thighL', 'thighR', 'shinL', 'shinR')
    }
    uv = np.stack([a / (2 * pi) * 3, (1.02 - z) / .42 * .72], 1)
    hu = catclark(V, F, (uv, ), n=1)[2]
    s = np.abs(np.stack([hu[:, 0]]) if hu.ndim == 2 else 0)
    fold = lambda t: np.stack([np.abs((t[:, 0] + 1) % 2 - 1), np.clip(t[:, 1], .02, .76)], 1)
    K.add('drawers', (hv, hf, fold(hu)), (V, F, fold(uv)), L['silk'], K.PET, 'cloth', w, paint=None)
    for S, sg in (('L', 1), ('R', -1)):  # a double frill of lace at the knee
        c = np.array([.128 * sg, -.018])
        q = np.linspace(-pi, pi, 41)
        P = W0
        m = (np.abs(P[:, 2] - lo - .012) < .02) & (P[:, 0] * sg > 0) & (np.abs(P[:, 0]) < .26)
        d = P[m][:, :2] - c
        an = np.arctan2(d[:, 0], -d[:, 1])
        r = np.hypot(d[:, 0], d[:, 1])
        o = np.argsort(an)
        r = np.interp(q, np.concatenate([an[o] - 2 * pi, an[o], an[o] + 2 * pi]), np.tile(r[o], 3))
        r = (r + np.roll(r[:-1], 1).tolist().__getitem__(0) * 0)
        rows = []
        ns = []
        for z_, e in ((lo + .030, .006), (lo + .012, .0145), (lo - .020, .030)):
            k = r + e + .0040 * np.sin(q * 9) * (z_ < lo + .02)
            rows.append(np.stack([c[0] + np.sin(q) * k, c[1] - np.cos(q) * k,
                                  np.full(41, z_)], 1))
            ns.append(np.stack([np.sin(q), -np.cos(q), 0 * q], 1))
        R = np.array(rows)
        fl = not outward(R, R.mean((0, 1)))
        gp(
            K, 'kneelace' + S, R, L['lace'], K.LCR, 'lace', (lambda S: lambda V: {'thigh' + S: np.ones(len(V))})(S),
            u=(q + pi) / (2 * pi) * 3, v=np.array([.12, .50, 1.]), tint=(.16, .145, .175), two=True, flip=fl,
            n_=np.array(ns), closed=True)

# ================================================================== boots
def boots(K):
    kn, an = B['shinL'][0], B['footL'][0]
    RS = (0, 0, 512, 300)
    RF = (0, 306, 512, 512)
    m = 40
    ts = np.array([.255, .270, .30, .36, .44, .53, .62, .71, .79, .86, .92, .97, 1.01])
    rs = np.array([.0505, .0530, .0532, .0545, .0540, .0510, .0470, .0425, .0385, .0360, .0352, .0365, .0375])
    q = np.linspace(-pi, pi, m + 1)
    R = []
    for t, r in zip(ts, rs):
        c = kn + (an - kn) * t + np.array([0, .014 * np.sin(pi * min(t, 1.)), 0])
        top = .014 * np.cos(q) * (t < .265) + .007 * np.cos(q) * (.265 < t < .28)
        R.append(np.stack([c[0] + np.sin(q) * r * .97, c[1] - np.cos(q) * r * 1.06,
                           np.full(m + 1, c[2]) + top], 1))
    R = np.array(R)

    def shaft(c):
        n = tilefbm(c.H, c.W, 1.7, 61)
        d1, d2, _ = cells(256, 900, 5)
        g = np.tile(np.clip((d2 - d1) / 4, 0, 1), (3, 4))[:c.H, :c.W]
        a = (c.u - .5) * 2 * pi
        x = a * .046
        y = (c.v) * .36
        col = mixc((.036, .030, .038), (.078, .066, .080), .5 * g + .25 * norm01(n))
        r = .34 + .12 * (1 - g)
        h = g * 4e-5
        wr = np.sin(y * 330 + np.sin(a * 1.3 + 1) * 2.4 + n) * np.exp(-((c.v - .83) / .085)**2) * .9
        h = h + wr * 4.5e-4
        w = .0088 + .003 * (1 - c.v)
        tg = np.abs(x) < w
        ed = np.exp(-((np.abs(x) - w - .0012) / .0011)**2)
        ey = np.hypot(np.abs(x) - w - .0062, ((y * 1000) % 22. - 11) / 1000.)
        ring_ = np.exp(-((ey - .0023) / .0008)**2)
        lp = (y * 1000) % 22. / 22.
        lac = np.zeros_like(x)
        for s in (-1, 1):
            q_ = np.abs(x * s - (lp - .5) * 2 * (w + .0062))
            lac = np.maximum(lac,
                             np.exp(-(q_ / .0015)**4) * (np.abs(x) < w + .0062))
        col = mixc(col, (.022, .019, .025), tg * .8)
        h = h - .0011 * tg + .0011 * ed
        col = mixc(col, (.60, .60, .66), ring_ * .95)
        r = np.where(ring_ > .4, .22, r)
        col = mixc(col, (.013, .010, .014), ey < .0015)
        col = mixc(col, (.50, .040, .070), lac)
        h = h + lac * .0013
        r = np.where(lac > .4, .45, r)
        sm = np.exp(-((np.abs(np.abs(a) - 1.75)) * .046 / .0011)**2)
        h = h - sm * 5e-4 + np.exp(-((np.abs(np.abs(a) - 1.75)) * .046 / .0035)**2) * 3e-4
        st = np.exp(-((np.abs(np.abs(a) - 1.75) * .046 - .0032) / .0005)**2) * (np.sin(y * 2600) > -.2)
        col = mixc(col, (.15, .13, .155), st)
        top = np.exp(-((c.v - .030) / .020)**2)
        col = mixc(col, (.10, .088, .108), top * .8)
        h = h + top * .0010
        return dict(col=col * (.45 + .55 * c.ao)[..., None], rough=r, h=h)

    W = lambda S: lambda V: bodyweights(V, only=('shin' + S, 'foot' + S))
    mirp(K, 'shaftL', 'shaftR', R, GL, RS, 'silk', W, shaft)
    # foot: rounded toe, arched sole, stitched cap
    sec = np.array([(.050, .012, .050, .026), (.042, .026, .046, .038), (.020, .0325, .054, .047),
                    (-.012, .0330, .058, .0465), (-.050, .0330, .047, .0340), (-.090, .0365, .0350, .0265),
                    (-.125, .0385, .0275, .0210), (-.160, .0345, .0225, .0170), (-.188, .0255, .0195, .0140),
                    (-.206, .0135, .0175, .0105), (-.213, .0030, .0170, .0050)])
    n = 22
    ks = np.linspace(0,
                     len(sec) - 1, n)
    S_ = np.stack([catm1(sec[:, k], ks) for k in range(4)], 1)
    mm = 28
    q = np.linspace(-pi, pi, mm + 1)
    R = []
    for y, w, zc, h in S_:
        zz = np.cos(q)
        zz = np.where(zz < 0, np.maximum(zz * .80, -.62 - .10 * np.abs(np.sin(q))), zz)
        xx = np.sin(q) * (1 - .10 * np.clip(np.cos(q), 0, 1))
        R.append(np.stack(
            [an[0] + .06 * (-y) + xx * w, np.full(mm + 1, an[1] + y), zc + zz * h], 1))
    R = np.array(R)

    def foot(c):
        n = tilefbm(c.H, c.W, 1.7, 62)
        d1, d2, _ = cells(256, 900, 5)
        g = np.tile(np.clip((d2 - d1) / 4, 0, 1), (2, 4))[:c.H, :c.W]
        a = np.abs(c.u - .5) * 2
        col = mixc((.036, .030, .038), (.080, .068, .082), .5 * g + .25 * norm01(n))
        r = .30 + .12 * (1 - g)
        h = g * 4e-5
        cap = .72 + .05 * np.cos(a * pi * 1.0)
        e = np.exp(-((c.v - cap) / .0045)**2)
        ins = (c.v > cap)
        h = h + ins * 3e-4 - e * 5e-4
        st = sum(np.exp(-((c.v - cap - d) / .0028)**2) for d in (.014, .026)) * (np.sin(c.u * 420) > -.1)
        col = mixc(col, (.16, .14, .17), st * .9)
        r = np.where(ins, r - .10, r)
        wr = np.sin(c.v * 150 + n * 2 + np.cos(a * 3) * 1.5) * np.exp(-(
            (c.v - .56) / .06)**2) * np.clip(1 - a * 1.4, 0, 1)
        h = h + wr * 3.5e-4
        sole = smooth(.70, .735, a)
        col = mixc(col, (.020, .016, .020), sole)
        wl = np.exp(-((a - .70) / .018)**2)
        h = h + wl * 8e-4
        col = mixc(col, (.10, .085, .10), wl * .7)
        r = np.where(sole > .5, .7, r)
        return dict(col=col * (.45 + .55 * c.ao)[..., None], rough=r, h=h)

    def wf(S):
        def f(V):
            w = smooth(-.085, -.130, V[:, 1] - an[1])
            return {'foot' + S: 1 - w, 'toe' + S: w}

        return f

    mirp(K, 'shoeL', 'shoeR', R, GL, RF, 'silk', wf, foot)
    for S, s in (('L', 1), ('R', -1)):  # waisted heel and a jet button at the ankle strap
        hc = np.array([an[0] - .0008, an[1] + .026, 0])
        V, F, _ = tube([
            hc + (0, .000, .044), hc + (0, .001, .032), hc + (0, .003, .020), hc + (0, .004, .010), hc +
            (0, .004, .001)
        ], [.0235, .0190, .0135, .0122, .0138], 14, 1, 1)
        V = V * (s, 1, 1)
        F = orient(V, F, V.mean(0))
        K.add(
            'heel' + S, (V, F, None), (V, F, V[:, :2] * 0 + .5), L['silk'], K.SWR, 'silk',
            {'foot' + S: np.ones(len(V))}, tint=(.055, .046, .056))

def catm1(v, k):
    k = np.asarray(k, float)
    p = np.concatenate([[2 * v[0] - v[1]], v, [2 * v[-1] - v[-2]]])
    i = np.clip(k.astype(int), 0,
                len(v) - 2)
    f = k - i
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f**3)

def mirp(K, a, b, R, lay, rect, kind, W, paint, **k):
    ctr = R.mean((0, 1))
    fl = not outward(R, ctr)
    p = gp(K, a, R, lay, rect, kind, W('L'), paint=paint, flip=fl, closed=True, **k)
    V = mirror(p.lo[0])
    q = K.add(b, (mirror(p.hi[0]), flipF(p.hi[1]), p.hi[2]), (V, flipF(p.lo[1]), p.lo[2]), lay, rect, kind,
              W('R')(V))
    q.ln0 = mirror(p.ln0)

# ================================================================== the Tine
def onb(P):
    P = np.asarray(P, float)
    return GRIP + np.outer(P[:, 0], FD) + np.outer(P[:, 1], PN) + np.outer(P[:, 2], TD)  # x across, y thin, z along

one_ = lambda b: (lambda V: {b: np.ones(len(V))})

def tine(K):
    RB = (900, 0, 1024, 1024)
    W = one_('blade')
    # a tooth of a music-box comb: broad at the root, waisted, with a clipped point and a fuller cut like a stave
    zs = np.concatenate([np.linspace(.118, .200, 6), np.linspace(.26, .94, 9), np.linspace(.965, LEN, 11)])
    t = (zs - .118) / (LEN - .118)
    wd = np.interp(
        zs, [.118, .140, .165, .20, .35, .70, .93, .965, 1.0, 1.04, 1.075, LEN],
        [.0190, .0270, .0300, .0265, .0232, .0215, .0222, .0218, .0192, .0130, .0062, .0004])
    th = np.interp(zs, [.118, .3, .9, LEN], [.0062, .0052, .0036, .0010])
    cx = .0190 * np.clip((zs - .955) / (LEN - .955), 0, 1)**1.35
    R = []
    for z, w, h, c_ in zip(zs, wd, th, cx):
        R.append(
            onb([(c_ - w, 0, z), (c_ - w * .62, h * .72, z), (c_ - w * .52, h, z), (c_ - w * .44, h * .70, z),
                 (c_, h * .62, z), (c_ + w * .44, h * .70, z), (c_ + w * .52, h, z), (c_ + w * .62, h * .72, z),
                 (c_ + w, 0, z), (c_ + w * .62, -h * .72, z), (c_ + w * .52, -h, z), (c_ + w * .44, -h * .70, z),
                 (c_, -h * .62, z), (c_ - w * .44, -h * .70, z), (c_ - w * .52, -h, z), (c_ - w * .62, -h * .72, z)]))
    R = np.array(R)
    P = np.concatenate([R, R[:, :1]], 1)
    ux = np.array([0, .19, .24, .28, .5, .72, .76, .81, 1., .81, .76, .72, .5, .28, .24, .19, 0])
    n, m = P.shape[:2]
    V = P.reshape(-1, 3)
    F = gridF(n, m)
    nn = np.cross(V[F[20][1]] - V[F[20][0]], V[F[20][2]] - V[F[20][0]])
    F = flipF(F) if nn @ (V[F[20][0]] - P[1].mean(0)) < 0 else F
    UV = np.stack([np.tile(ux, n), np.repeat(1 - t, m)], 1)
    # crisp facets: every strip keeps its own normals
    V2 = []
    F2 = []
    U2 = []
    for f in F:
        o = len(V2)
        V2 += [V[i] for i in f]
        U2 += [UV[i] for i in f]
        F2.append(tuple(range(o, o + 4)))
    V2, U2 = np.array(V2), np.array(U2)
    fi = np.arange(len(F2))
    N2 = np.repeat(unit(np.cross(V2[1::4] - V2[0::4], V2[2::4] - V2[0::4])), 4, 0)
    # soften along the length only
    key = np.round(V2 * 2e4).astype(np.int64)
    strip = np.repeat(np.array([(min(f) % m) for f in F]), 4)
    d = {}
    for i, (k, s) in enumerate(zip(map(tuple, key), strip)):
        d.setdefault((k, s), []).append(i)
    N3 = N2.copy()
    for ix in d.values():
        N3[ix] = unit(N2[ix].mean(0))

    def blade(c):
        H, W_ = c.H, c.W
        n = tilefbm(H, W_, 1.2, 71)
        br = np.random.default_rng(3).random((1, W_))
        y = c.v
        x = c.u
        st = np.zeros((H, W_))
        lines = [.5 + k * .045 for k in (-2, -1, 0, 1, 2)]

        def ink(g):
            g.scale(W_, H)
            for l in lines:
                g.set_line_width(.010)
                g.move_to(l, .05)
                g.line_to(l, .86)
                g.stroke()

        ln = drawn(W_, H, ink, 2)

        def notes(g):
            asp = W_ / H
            r = np.random.default_rng(4)
            at_ = lambda x_, y_, s, a, f, *k: (
                g.save(), g.translate(x_ * W_, y_ * H), g.rotate(a), g.scale(s, s), f(g, *k), g.restore())
            at_(.5 + .045, .835, W_ * .047, -pi / 2, mo.clef)
            y_ = .755
            i = 0
            while y_ > .08:
                at_(
                    .5 + (r.integers(0, 9) - 4) * .0225, y_, W_ * .033, -pi / 2, mo.note, int(r.integers(0, 4)),
                    bool(r.random() < .5))
                y_ -= r.uniform(.034, .052)

        nt = drawn(W_, H, notes, 2)
        vi = drawn(
            W_, H, lambda g: [
                mo.vine(
                    g, [(W_ * .5 + s * W_ * .05, H * .975), (W_ * .5 + s * W_ * .20, H * .950),
                        (W_ * .5 + s * W_ * .14, H * .925),
                        (W_ * .5 + s * W_ * .22, H * .900)], 1.8, 1., .0, 3 + s, 17, 12, tend=False) for s in (-1, 1)
            ], 2)
        e = np.minimum(x, 1 - x)
        edge = smooth(.19, .02, e)
        ful = smooth(.27, .29, x) * smooth(.73, .71, x)
        col = np.ones((H, W_, 3)) * np.array([.74, .77, .86]) * (1 + .05 * n + .05 * br)[..., None]
        col = mixc(col, (.40, .42, .52), ful * .72)
        col = mixc(col, (.95, .97, 1.), edge * .8)
        r = .16 + .05 * br + .10 * ful
        d_ = np.clip(ln * .9 + nt + vi, 0, 1)
        col = mixc(col, (.020, .016, .030), d_ * .96)
        r = r * (1 - d_) + .55 * d_
        h = -blurs(d_, .8) * 3.2e-4 + n * 1e-5
        col = mixc(col, (.40, .05, .08),
                   smooth(.93, 1.0, y) * .35)
        return dict(col=col, rough=r, h=h)

    p = K.add('blade', (V2, F2, U2), (V2, F2, U2), GL, RB, 'blade', W(V2), paint=blade, aok=0)
    p.ln0 = N3
    # grip bound in crimson cord, volutes for a guard, a rose for a pommel
    zz = np.linspace(-.088, .104, 40)
    V, F, _ = tube(
        onb([(0, 0, z) for z in zz]),
        .0122 + .0016 * np.abs(np.sin(zz * pi / .0098)) + .0016 * np.exp(-((zz - .01) / .05)**2), 12, 1, 1, flat=.80,
        up=PN)
    F = orient(V, F, V.mean(0))
    u = np.clip(np.arange(len(V)) // 13, 0, 39)
    K.add(
        'gripw', (V, F, None), (V, F, V[:, :2] * 0 + .5), L['silk'], K.SWR, 'silk', W(V),
        tint=np.array([.34, .020, .040]) * (.35 + .65 * np.abs(np.sin(zz * pi / .0098))[np.minimum(u, 39)])[:, None],
        aok=0)
    for s in (-1, 1):
        P = [(0, 0, .112), (s * .012, 0, .1135)]
        for t in np.linspace(0, 1, 26):
            a = t * 2.05 * pi
            r = .0315 * (1 - t)**.85 + .0045
            P.append((s * (.020 + .0315 - np.cos(a) * r), 0, .114 + .012 * t - np.sin(a) * r * .92 + .006))
        V, F, _ = tube(onb(P), np.concatenate([[.0098, .0095], np.linspace(.0090, .0034, 26)]), 9, 1, 1, up=PN)
        metal(K, 'guard%d' % s, V, orient_t(V, F, onb(P), 9), W)
        P = [(s * .010, 0, .120), (s * .030, 0, .136), (s * .046, 0, .160), (s * .050, 0, .186)]
        V, F, _ = tube(catmull(onb(P), 12), np.linspace(.0052, .0010, 12), 7, 1, 1, up=PN)
        metal(K, 'prong%d' % s, V, orient_t(V, F, catmull(onb(P), 12), 7), W)
        V, F, uv = dome(onb([(s * (.0515), .0045, .120)])[0], PN, .0052, .0042, 10, 3)
        metal(K, 'gst%d' % s, V, F, W, uv * .1 + .8, (.62, .012, .035), 'porcelain', glow=.12)
        V, F, uv = dome(onb([(s * (.0515), -.0045, .120)])[0], -PN, .0052, .0042, 10, 3)
        metal(K, 'gsu%d' % s, V, F, W, uv * .1 + .8, (.62, .012, .035), 'porcelain', glow=.12)
    V, F, _ = tube(
        onb([(0, 0, .100), (0, 0, .106), (0, 0, .114), (0, 0, .121), (0, 0, .126)]), [.0140, .0175, .0185, .0165, .010],
        14, 1, 1, flat=.86, up=PN)
    metal(K, 'collarb', V, orient(V, F, V.mean(0)), W)
    V, F, _ = tube(
        onb([(0, 0, -.082), (0, 0, -.090), (0, 0, -.098), (0, 0, -.108), (0, 0, -.118), (0, 0, -.125)]),
        [.0125, .0150, .0190, .0195, .0135, .002], 14, 1, 1, up=PN)
    metal(K, 'pommel', V, orient(V, F, V.mean(0)), W)
    for k in range(5):
        a = k * 2 * pi / 5
        pts = onb([(np.cos(a) * .010, np.sin(a) * .010, -.086), (np.cos(a) * .022, np.sin(a) * .022, -.096),
                   (np.cos(a) * .020, np.sin(a) * .020, -.112), (np.cos(a) * .008, np.sin(a) * .008, -.126)])
        V, F, _ = tube(
            catmull(pts, 8), [.0030, .0062, .0078, .0085, .0080, .0066, .0044, .0012], 7, 1, 1, flat=.35, up=TD)
        metal(K, f'petal{k}', V, orient_t(V, F, catmull(pts, 8), 7), W)

def orient_t(V, F, path, m):
    """outward faces for a tube: compare with its own spine"""
    n, _ = vnormals(V, F)
    P = np.asarray(path)
    i = np.minimum(np.arange(len(V)) // (m + 1), len(P) - 1)
    return flipF(F) if (n * (V - P[i])).sum() < 0 else F

# ================================================================== the key in her back
def key(K):
    W = one_('key')
    c = KC
    V, F, _ = tube([
        c - (0, .050, 0), c - (0, .020, 0), c - (0, .018, 0), c - (0, .012, 0), c - (0, .010, 0), c + (0, .020, 0), c +
        (0, .022, 0), c + (0, .030, 0), c + (0, .032, 0), c + (0, .060, 0)
    ], [.0062, .0062, .0095, .0095, .0066, .0066, .0098, .0098, .0066, .0060], 12, 1, 1)
    metal(
        K, 'kshaft', V,
        orient_t(V, F, [c + (0, y, 0) for y in (-.05, -.02, -.018, -.012, -.01, .02, .022, .03, .032, .06)], 12), W)
    for s in (-1, 1):
        a = np.linspace(-.35 * pi, 1.42 * pi, 44)
        t = np.linspace(0, 1, 44)
        r = .040 * (1 - .55 * t**1.6)
        P = np.stack([s * (.050 + np.cos(a) * r * 1.02 - .012 * t),
                      np.full(44, .060), .012 + np.sin(a) * r * .92], 1) + c
        P = np.vstack([c + (s * .004, .060, -.004), c + (s * .024, .060, -.022), P])
        V, F, _ = tube(
            P, np.concatenate([[.0085, .0078], np.interp(t, [0, .5, 1], [.0074, .0082, .0040])]), 9, 1, 1, up=(0, 1, 0))
        metal(K, 'kbow%d' % s, V, orient_t(V, F, P, 9), W)
        for (x, z, q) in ((.052, .012, .0068), (.090, .024, .0042), (.052, .054, .0042)):
            V, F, uv = dome(c + np.array([s * x, .061, z]), (0, 1, 0), q, q * .8, 10, 3)
            metal(
                K, f'kst{s}{x}{z}', V, F, W, uv * .1 + .8 if x == .052 and z < .02 else uv * .12 + .05,
                (.62, .012, .035) if x == .052 and z < .02 else (.80, .80, .88),
                'porcelain' if x == .052 and z < .02 else 'metal')
    V, F, _ = tube([c + (0, .052, 0), c + (0, .056, 0), c + (0, .064, 0), c + (0, .072, 0), c + (0, .077, 0)],
                   [.010, .0150, .0155, .0105, .002], 14, 1, 1)
    metal(K, 'khub', V, orient(V, F, V.mean(0)), W)
    V, F, _ = tube([c + (0, -.036, 0), c + (0, -.030, 0), c + (0, -.026, 0)], [.020, .0185, .010], 16, 1, 1)
    metal(K, 'kplate', V, orient(V, F, V.mean(0)), one_('spine'))

# ================================================================== the bow at the small of her back
def greatbow(K):
    W = lambda V: {'spine': np.full(len(V), .4), 'hips': np.full(len(V), .6)}
    ctr = CTR + np.array([0, .006, 0])
    for s in (-1, 1):
        for j, (rx, rz, wd, dr, bk) in enumerate(((.150, .046, .048, .030, .026), (.112, .034, .038, -.006, .020))):
            R = ribbonloop(ctr + np.array([0, .010 * j, .006 * j]), s, rx, rz, wd, 44, 11, dr, bk)
            gp(K, f'bow{s}{j}', R, L['silk'], K.BOWR, 'silk', W, two=True)
    P = [ctr + (-.026, .004, 0), ctr + (-.012, .020, 0), ctr + (.012, .020, 0), ctr + (.026, .004, 0)]
    V, F, _ = tube(P, [.018, .028, .028, .018], 14, 1, 1, flat=.62)
    F = orient(V, F, V.mean(0))
    K.add(
        'knot', (V, F, None), (
            V, F,
            np.stack([(V[:, 0] - V[:, 0].min()) / np.ptp(V[:, 0]) * .2,
                      (V[:, 2] - V[:, 2].min()) / np.ptp(V[:, 2])], 1)), L['silk'], K.BOWR, 'silk', W(V))
    for s in (-1, 1):
        pts = TP[s]
        P = catmull(pts, 30)
        t = np.linspace(0, 1, 30)
        w = np.interp(t, [0, .12, .4, 1], [.012, .030, .046, .056])
        T = unit(np.gradient(P, axis=0))
        q = np.linspace(-1, 1, 9)
        R = []
        for i in range(30):
            tw = .55 * np.sin(t[i] * 5 + s) * t[i]
            x = np.array([np.cos(tw), np.sin(tw), 0])
            o = unit(np.cross(T[i], x))
            pl = (1 - smooth(0, .35, t[i]))
            R.append(
                P[i] + np.outer(q * w[i], x) +
                np.outer(.010 * np.sin(q * 8) * pl + .012 * np.sin(q * 2.6 + t[i] * 9) * t[i], o) +
                (np.outer(-.052 * np.abs(q) + .0, [0, 0, 1.]) * (1) * (i == 29)))
        nm = 'tail' + ('L' if s > 0 else 'R')

        def wt(V, nm=nm, z=np.array([p[2] for p in pts])):
            u = np.interp(-V[:, 2], -z, np.arange(len(z))) * 3 / 4
            w = {
                f'{nm}{k}': np.clip(1 - np.abs(u - (k + .5)), 0, 1) + ((u < .5) & (k == 0)) * np.clip(.5 - u, 0, 1) +
                ((u > 2.5) & (k == 2)) * np.clip(u - 2.5, 0, 1)
                for k in range(3)
            }
            tt = sum(w.values())
            return {b: q / tt
                    for b, q in w.items()}

        gp(K, 'tail%d' % s, np.array(R), L['silk'], K.TLR, 'silk', wt, paint=tailp if s < 0 else None, two=True)

def tailp(c):
    d = satin(c)
    W, H = c.W, c.H
    f = lambda g: (
        mo.vine(
            g, [(W * .5, H * .98), (W * .34, H * .85), (W * .64, H * .70), (W * .42, H * .56),
                (W * .52, H * .46)], 2.4, 1., 1., 8, 20, 17), at(g, W * .52, H * .43, 13, 0, 1, mo.rosehead, 4),
        at(g, W * .30, H * .845, 8, 0, 1, mo.rosehead, 2))
    return d

# ================================================================== wings
def wings(K):
    lay = L['lace']
    R = (0, 236, 1024, 1020)
    W_, H_ = 1024, 784
    fw = wingart(W_, H_)
    K.C[lay][236:1020] = fw[0]
    K.M[lay][236:1020] = fw[1]
    K.used[lay][236:1020] = True
    for S, s in (('L', 1), ('R', -1)):
        for nm, ox, oz, (rx, ry), (u0, v0, u1, v1), sc, k in (('wf', .030, 1.245, (.020, .560), (0., 0., .545, .760),
                                                               1.36, 0), ('wh', .028, 1.215, (.585, .330),
                                                                          (.550, .085, 1., 1.), 1.36, 1)):
            o = np.array([s * ox, .088, oz])
            n = m = 13
            uu = np.linspace(u0, u1, m)[None].repeat(n, 0)
            vv = np.linspace(v0, v1, n)[:, None].repeat(m, 1)
            X_ = (uu - rx) * sc
            Z_ = -(vv - ry) * sc * H_ / W_
            P = np.stack([
                o[0] + s * X_, o[1] + .10 * X_**2 + .045 * np.sin(X_ * 3.2) + .030 * k + .012 * np.sin(Z_ * 5 + X_ * 4),
                o[2] + Z_
            ], -1)
            V = P.reshape(-1, 3)
            UV = np.stack([uu, vv], -1).reshape(-1, 2)
            K.add(
                nm + S, (V, gridF(n, m, s < 0), UV), (V, gridF(n, m, s < 0), UV), lay, R, 'wing',
                {nm + S: np.ones(len(V))}, two=True, aok=0)

def wingart(W, H):
    """moth wings whose veins are the lead of a church window"""
    S = 2
    D = lambda f: drawn(W, H, f, S)

    def fore(g):
        g.move_to(20, 440)
        g.curve_to(60, 300, 190, 60, 440, 14)
        g.curve_to(520, 6, 552, 40, 540, 110)
        g.curve_to(530, 200, 520, 300, 470, 400)
        g.curve_to(420, 500, 300, 590, 180, 560)
        g.curve_to(110, 540, 50, 500, 20, 440)
        g.close_path()

    def hind(g):
        g.move_to(600, 258)
        g.curve_to(700, 120, 850, 80, 950, 130)
        g.curve_to(1010, 170, 1016, 270, 990, 360)
        g.curve_to(960, 450, 900, 500, 880, 540)
        g.curve_to(890, 610, 900, 690, 872, 764)
        g.curve_to(850, 690, 820, 620, 790, 560)
        g.curve_to(700, 500, 630, 380, 600, 258)
        g.close_path()

    body = D(lambda g: (fore(g), g.fill(), hind(g), g.fill()))
    d = cv2.distanceTransform((body > .5).astype(np.uint8), cv2.DIST_L2, 5)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    F = x < 575
    rx, ry = np.where(F, 20, 600), np.where(F, 440, 258)
    an = np.arctan2(ry - y, x - rx)
    rr = np.hypot(x - rx, y - ry) / np.where(F, 640., 560.)
    n = tilefbm(H, W, 2.2, 81)
    n2 = tilefbm(H, W, 1., 82)
    col = mixc((.12, .075, .145), (.36, .29, .41), np.clip(.35 + .30 * n + .5 * rr, 0, 1))
    band = np.exp(-((rr - .60 - .03 * np.sin(an * 9)) / .045)**2)
    col = mixc(col, (.62, .55, .66), band * .6)
    band2 = np.exp(-((rr - .82 - .02 * np.sin(an * 13)) / .025)**2)
    col = mixc(col, (.52, .07, .12), band2 * .7)
    col = mixc(col, (.030, .018, .036),
               np.exp(-(d / 16)**2) * .92)
    col = mixc(col, (.10, .06, .11),
               np.exp(-(rr / .22)**2) * .7)
    pane = np.zeros((H, W), np.float32)

    def lead(g):
        g.set_line_width(3.4)
        for (x0, y0, L_, A) in ((20, 440, 650, np.linspace(-.18, 1.36, 9)), (600, 258, 560, np.linspace(-1.34, .52,
                                                                                                        9))):
            for a in A:
                brush(
                    g, [(x0, y0), (x0 + np.cos(a) * L_ * .35, y0 - np.sin(a) * L_ * .35 - 6 * np.sin(a * 4)),
                        (x0 + np.cos(a) * L_ * .7, y0 - np.sin(a) * L_ * .7),
                        (x0 + np.cos(a * 1.02) * L_ * 1.1, y0 - np.sin(a * 1.02) * L_ * 1.1)], [5.5, 4., 3., 2.], 30)
            for r_ in (.30, .46, .60, .74, .88):
                P = [(
                    x0 + np.cos(a) * L_ * r_ * (1 + .035 * np.cos(i * pi)),
                    y0 - np.sin(a) * L_ * r_ * (1 + .035 * np.cos(i * pi)))
                     for i, a in enumerate(np.linspace(A[0] - .1, A[-1] + .1, 33))]
                brush(g, P, [2.6])
        for cx, cy, r_ in ((352, 196, 62), (862, 300, 58)):
            g.set_line_width(4.)
            g.arc(cx, cy, r_, 0, 7)
            g.stroke()

    ld = D(lead)
    eye = [(352, 196, 62), (862, 300, 58)]
    for cx, cy, r_ in eye:
        q = np.hypot(x - cx, y - cy) / r_
        m = smooth(1.02, .98, q)
        rose = D(lambda g: at(g, cx, cy, r_, 0, 1, mo.rosewindow, 1., 8, .055))
        c2 = mixc((.50, .020, .045), (.86, .10, .10), np.clip(1 - q, 0, 1))
        c2 = mixc(c2, (.93, .80, .62),
                  np.exp(-((q - .50) / .10)**2) * .9)
        c2 = mixc(c2, (.010, .006, .014), smooth(.34, .28, q))
        c2 = mixc(c2, (1., .97, .95), smooth(.10, .07,
                                             np.hypot(x - cx + r_ * .10, y - cy + r_ * .10) / r_))
        c2 = mixc(c2, (.020, .010, .020), rose * .85 * (q > .33))
        col = mixc(col, c2, m)
        ld = ld * (1 - m * (q < .95))
    col = mixc(col, (.022, .014, .028), ld * .92)
    col = col * (1 + .10 * n2)[..., None]
    dust = (np.random.default_rng(5).random((H, W)) > .9965).astype(np.float32)
    col = col + cv2.GaussianBlur(dust, (0, 0), .9)[..., None] * np.array([.9, .85, 1.]) * .8
    fr = np.sin(an * 150 + n * 2) * .5 + .5
    al = body * np.clip((d - 2 - 4 * fr * (1 - np.clip(d / 9, 0, 1))) / 2 + .5, 0, 1)
    h = blurs(ld, 1.) * 1.2
    nx = np.clip(-np.gradient(h, axis=1), -1, 1) * .5 + .5
    ny = np.clip(np.gradient(h, axis=0), -1, 1) * .5 + .5
    c3, _ = spread(np.clip(col, 0, 1).astype(np.float32), body > .5, 14)
    return c3, np.dstack([nx, ny, al])
