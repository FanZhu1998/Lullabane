from foekit import *

def build():
    K = Kit('mourner', 1024, 1, base=(.05, .045, .055))
    h = 1.12
    lift = .16
    Yy = lambda q: q * h + lift
    n = 8
    t0 = time.time()
    K.bone('root', (0, 0, 0))
    K.bone('hips', (0, Yy(.96), 0), 'root')
    K.bone('chest', (0, Yy(1.22), .01), 'hips')
    K.bone('neck', (0, Yy(1.42), .03), 'chest')
    K.bone('head', (0, Yy(1.50), .05), 'neck')
    robechains(K, 'r', n, Yy(1.02), 0, (.16 * h, .46 * h), 'hips')
    H = heights([(Yy(.98), 'hips'), (Yy(1.24), 'chest')])
    RW = robew('r', n, Yy(1.02), 0, 'hips', H)
    CH = heights([(Yy(1.16), 'chest'), (Yy(1.40), 'chest'), (Yy(1.50), 'head')])
    UP = heights([(Yy(.98), 'hips'), (Yy(1.2), 'chest'), (Yy(1.42), 'neck'), (Yy(1.52), 'head')])
    PO = (2, 2, 298, 292)
    SI = swatch(K, 0, (904, 904, 1020, 1020), silver)
    IR = swatch(K, 0, (784, 904, 900, 1020), iron)
    LC = lacestrip(K, 0, (0, 300, 512, 420), 2, .55)

    # ---- the gown falls from the waist and trails behind
    def bell(v, a):
        b = (.5 - .5 * np.cos(a))
        r = lerp(.128, .40 + .16 * b, 1 - (1 - v)**1.6) * h
        y = Yy(1.045) - (Yy(1.045) - .02) * v
        return np.stack(
            [np.sin(a) * r * 1.04, np.full_like(a, y) + 0 * a,
             np.cos(a) * r - .05 * h * b * v], 1)

    f = Field((-.85, -.06, -.95), (.85, 1.42, .75), .024)
    for v in np.linspace(0, 1, 24):
        p = bell(v, np.array([0, pi / 2, pi, -pi / 2]))
        c = p.mean(0)
    y_ = f.G[:, 1]
    v = np.clip((Yy(1.045) - y_) / (Yy(1.045) - .02), 0, 1)
    a = np.arctan2(f.G[:, 0] / 1.04, f.G[:, 2] + .03 * v)
    b = (.5 - .5 * np.cos(a))
    R = lerp(.128, .40 + .16 * b, 1 - (1 - v)**1.6) * h
    r = np.hypot(f.G[:, 0] / 1.04, f.G[:, 2] + .05 * h * b * v)
    f.d = ((r - R + .016) * .80).astype(np.float32)
    f.floor(.004)
    Y_, a = robe(
        bell, 52, 300, (1.08, 1.25, 1.4, 1.5), 15, .030, f, seed=3, frames=100,
        jag=lambda a: .05 + .05 * np.abs(np.sin(a * 5.5 + .4)))
    rag = .030 * np.abs(np.sin(a * 13))**.5
    lo, N, Y2, rr, cc = lowgrid(Y_, 18, 121)
    u = np.append(a, 2 * pi)[cc] / (2 * pi)
    uu = 1 - np.abs(2 * ((u * 2) % 1) - 1)

    def gown(c):
        d = cloth(c, (.040, .036, .047), (.105, .092, .120), 5, 1.)
        y = c.v * c.H
        m = drawn(
            c.W, c.H, lambda g: ([
                brush(g, [(-5, c.H * q + 1.5 * np.sin(1.)), (c.W + 5, c.H * q)], [1.6])
                for q in (.80, .815, .83, .845, .86)
            ], [
                at(g, x, c.H * (.80 + .0075 * p), 5.0, 0, 1, mo.note, k % 4, p > 4) for k, (x, p) in enumerate(
                    zip(np.arange(14, c.W, 27), (1, 5, 3, 7, 2, 6, 4, 8, 0, 5, 3, 6, 2, 7, 4, 1, 5, 3, 7)))
            ], [
                at(g, x, c.H * q, s, a_, 1, mo.rosehead, k)
                for k, (x, q, s, a_) in enumerate(((40, .93, 13, .3), (120, .94, 15, 1.), (200, .93, 13, .7),
                                                   (280, .94, 15, .1), (360, .93, 13, .5), (440, .94, 15, .2)))
            ], [
                mo.vine(g, [(x, c.H * .95), (x + 40, c.H * .925), (x + 80, c.H * .95)], 2.4, 1., 1., k, 15, 13)
                for k, x in enumerate(range(40, 420, 80))
            ]), 2)
        col = mixc(d['col'], (.24, .215, .265), m * .8)
        du = np.clip((c.v - .86) / .14, 0, 1) * np.clip(.55 + .5 * tfbm(c.H, c.W, 2., 9), 0, 1)
        col = mixc(col, (.17, .15, .145), du * .55)
        return dict(col=col, rough=d['rough'] - .3 * m, h=d['h'] + m * 2.4e-4)

    gp(
        K, 'gown', lo, 0, (522, 2, 1014, 506), 'cloth', RW, u=uu, paint=gown, two=True, n_=N, closed=True,
        ctr=(0, .6, 0))
    hemlace(K, 'glace', Y2, N, cc, u * 7, 0, LC, RW, .070, (.10, .088, .105))
    # ---- bodice: jet buttons, tucks, a high neck
    P = []
    a2 = np.linspace(0, 2 * pi, 33)
    for y, rx, rz, z in ((1.050, .128, .104, 0), (1.085, .124, .102, 0), (1.13, .134, .108, .004),
                         (1.18, .143, .116, .008), (1.23, .150, .118, .010), (1.275, .152, .108, .008),
                         (1.310, .130, .088, .008), (1.335, .092, .070, .010), (1.352, .066, .060, .016),
                         (1.375, .058, .056, .022), (1.405, .056, .055, .026)):
        P.append(np.stack([np.sin(a2) * rx * h, np.full(33, Yy(y)), np.cos(a2) * rz * h + z], 1))
    P = np.array(P)[::-1]

    def bod(c):
        d = cloth(c, (.044, .040, .052), (.10, .088, .115), 7)
        x = (np.minimum(c.u, 1 - c.u))
        k = (x * c.W) / 7.
        t = k % 1
        tk = (x * c.W > 8) * (x * c.W < 52) * (c.v > .30)
        h_ = d['h'] + tk * (.0012 * np.clip(t * 1.2, 0, 1)**1.4 * (t < .9))
        col = d['col'] * (1 - .35 * tk * np.exp(-((t - .95) / .1)**2))[..., None]
        b = np.sqrt(np.clip(1 - ((x * c.W) / 3.4)**2 - (((c.v * c.H) % 11 - 5.5) / 3.4)**2, 0, 1)) * (c.v > .12)
        col = mixc(col, (.32, .31, .36), b > .1)
        return dict(col=col, rough=np.where(b > .1, .16, d['rough']), h=h_ + b * .003)

    gp(K, 'bodice', P, 0, (308, 2, 504, 292), 'cloth', UP, paint=bod, closed=True, ctr=(0, Yy(1.2), 0))
    # ---- shoulders, head and what the veil lies on
    g = Field((-.52, .70, -.55), (.52, 2.25, .42), .018)
    hc = A(0, Yy(1.60), -.004)
    g.ell(hc, (.118, .150, .142))
    g.cone((0, Yy(1.36), .0), (0, Yy(1.55), 0), .075, .09, .03)
    g.cone((-.150 * h, Yy(1.275), 0), (.150 * h, Yy(1.275), 0), .074, .074, .05)
    g.ell((0, Yy(1.18), 0), (.165 * h, .17, .135 * h), .05)
    for s in (-1, 1):
        g.cone((s * .150 * h, Yy(1.275), 0), (s * .235 * h, Yy(1.05), .03 * h), .075, .080, .03)

    # a mantle with a lace edge
    def man(v, a):
        r = np.interp(v, [0, .12, .35, .62, 1.], [.062, .115, .205, .245, .262]) * h
        rz = np.interp(v, [0, .12, .35, .62, 1.], [.060, .095, .140, .175, .200]) * h
        y = Yy(np.interp(v, [0, .12, .35, .62, 1.], [1.372, 1.352, 1.300, 1.19, 1.03]))
        return np.stack([np.sin(a) * r, np.full_like(a, y), np.cos(a) * rz + .010], 1)

    M, a = robe(
        man, 26, 220, (1.05, 1.15, 1.35, 1.45), 13, .016, g, seed=8, frames=70, skin=.010,
        jag=lambda a: .10 * np.exp(-((np.abs(np.abs((a + pi) % (2 * pi) - pi)) / .5)**2)))
    lm, Nm, M2, _, cm = lowgrid(M, 9, 85)
    um = np.append(a, 2 * pi)[cm] / (2 * pi)
    gp(
        K, 'mantle', lm, 0, (308, 430, 508, 640), 'cloth', CH, u=1 - np.abs(2 * ((um * 2) % 1) - 1),
        paint=lambda c: cloth(c, (.040, .036, .046),
                              (.115, .10, .13), 11), two=True, n_=Nm, closed=True, ctr=(0, Yy(1.15), 0))
    hemlace(K, 'mlace', M2, Nm, cm, um * 5, 0, LC, CH, .085, (.115, .10, .12), .2)
    # ---- the veil: pinned at the crown, open at the face, down to the knees
    g.join(np.full(len(g.G), 9.))

    def hood(v, a):
        q = lambda y: np.interp(v, [0, .05, .12, .20, .30, .38, .47, .60, .78, 1.], y)
        op = q([.02, .55, .82, .92, .92, .84, .80, .85, 1.05, 1.30])
        aa = op + (2 * pi - 2 * op) * a / (2 * pi)
        r = q([.010, .070, .118, .139, .142, .140, .190, .262, .300, .330]) * h
        rz = q([.010, .080, .140, .158, .156, .140, .160, .215, .270, .330]) * h
        y = Yy(q([1.752, 1.744, 1.695, 1.61, 1.51, 1.42, 1.330, 1.16, .92, .58]))
        zc = q([.0, .006, .010, .012, .010, .0, -.012, -.02, -.05, -.10])
        return np.stack([np.sin(aa) * r, np.full_like(a, y), zc + np.cos(aa) * rz], 1)

    V_, a = robe(
        hood, 60, 230, (1.0, 1.0, 1.02, 1.18, 1.34, 1.4), 14, .016, g, seed=5, frames=90, closed=False, pinrows=14,
        skin=.016, self_r=.006, jag=lambda a: .10 * np.abs(np.sin(a * 4.2)))
    lv, Nv, V2, _, cv_ = lowgrid(V_, 26, 64, False)
    gp(
        K, 'veil', lv, 0, (0, 430, 296, 900), 'cloth', lambda V: heights([(Yy(.6), 'chest'), (Yy(1.36), 'chest'),
                                                                          (Yy(1.48), 'head')])(V),
        u=1 - np.abs(np.linspace(-1, 1, 64)), paint=veilp, two=True, n_=Nv, ctr=(0, Yy(1.2), .05))
    uv = np.linspace(0, 5, len(cv_))
    hemlace(
        K, 'vlace', V2, Nv, cv_, uv, 0, LC, heights([(Yy(.6), 'chest'), (Yy(1.36), 'chest'), (Yy(1.48), 'head')]), .095,
        (.13, .115, .14), .2)
    for s, j in ((1, -1), (-1, 0)):  # lace along the front edges, framing the face
        e = V2[2:, j]
        d = unit(V2[2:, j] - V2[2:, j - 3 if j else 3])
        i = np.round(np.linspace(0,
                                 len(e) - 1, 26)).astype(int)
        P = np.stack([e[i] - d[i] * .010, e[i] + d[i] * .018, e[i] + d[i] * .040])
        L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e[i], axis=0), axis=1))]) / .34
        trim(K, f'edge{s}', P, np.stack([gridN(V2)[2:, j][i]] * 3), L_, 0, LC, CHv(Yy), (.15, .135, .16))
    # ---- the face
    W = one('head')

    def face(c):
        x, y, z = facelines(c, p.loc)
        d = porcelain(c, (.90, .875, .85), 3, 1.)
        col = d['col']
        ex = np.abs(x) - EYE[0]
        sh = np.exp(-((ex / .027)**2 + ((y + .002) / .018)**2))
        col = mixc(col, (.10, .075, .085),
                   np.clip(sh * 1.1, 0, 1) * .85)
        r = np.random.default_rng(3)
        for s in (-1, 1):  # she has wept ink for a long time
            for k in range(4):
                x0 = s * (EYE[0] - .010 + .0065 * k)
                l = (.036, .066, .050, .026)[k]
                w = (.0012, .0017, .0014, .0010)[k]
                xx = x0 + .0014 * np.sin(y * 190 + k)
                t = np.clip((-.012 - y) / l, 0, 1)
                col = mixc(col, (.030, .020, .028),
                           np.exp(-((x - xx) / w)**4) * (y < -.010) * (t < 1) * .92)
                col = mixc(
                    col, (.030, .020, .028),
                    np.exp(-(((x - xx) / (w * 1.7))**2 + ((y + .012 + l) / .0030)**2)**2) * .92)
        lp = np.exp(-((x / .0165)**2 + ((y + .0695) / .0075)**2)**2)
        col = mixc(col, (.17, .030, .045), lp * .82)
        col = mixc(col, (.02, .01, .015),
                   np.exp(-((y + .0692) / .0011)**2) * (np.abs(x) < .0175) * .9)
        br = np.exp(
            -((y - .0245 + .55 * np.maximum(np.abs(x) - .03, 0) - .25 * np.maximum(.03 - np.abs(x), 0)) / .0017)**2) * (
                np.abs(x) > .013) * (np.abs(x) < .052)
        col = mixc(col, (.13, .10, .12), br * .75)
        return dict(col=col, rough=d['rough'], h=d['h'])

    p = mask(K, 'mask', (0, Yy(1.505) + .103, .026), (0, -.09, 1), (0, 1, 0), 1.30, 0, PO, W, None, 1500, back=.018)
    p.paint = face
    hollow(K, 'eye', p.loc, 'head', 0, IR, .0185)
    V, F, uv = ball(A(0, Yy(1.60), -.010), .128, 14, 10, (.86, 1.12, .98))
    part(K, 'dark', (V, F, uv), 0, IR, 'cloth', W, (.10, .09, .10))
    # ---- a circlet of thorns and jet over the veil
    c = A(0, Yy(1.665), .006)
    q = np.linspace(-2.2, 2.2, 30)
    P = np.stack(
        [np.sin(q) * .142, c[1] + .016 * np.cos(q * 1.0) - .020 * (1 - np.cos(q)) * .4, c[2] + np.cos(q) * .158], 1)
    part(K, 'circ', tubeP(P, .0062, 6), 0, IR, 'metal', W, s=5.)
    for i, b in enumerate(np.linspace(-1.35, 1.35, 9)):
        o = A(np.sin(b) * .142, c[1] + .016 * np.cos(b) - .008 * (1 - np.cos(b)), c[2] + np.cos(b) * .158)
        d = unit(A(np.sin(b) * .45, 1.2,
                   np.cos(b) * .40))
        l = .050 + .075 * np.cos(b)**2
        part(
            K, f'spk{i}', tubeP([o, o + d * l * .4, o + d * l * .8, o + d * l], [.0060, .0045, .0024, .0004], 5), 0, IR,
            'metal', W)
        V, F, uv = ball(o + d * .004, .0098, 8, 6)
        part(K, f'jet{i}', (V, F, uv * .3 + .3), 0, SI, 'metal', W, (.22, .20, .26) if i % 2 else (.55, .02, .04))
    # ---- bell sleeves and long jointed hands
    for S, s in (('L', 1), ('R', -1)):
        sh = K.bone('arm' + S, (s * .150 * h, Yy(1.285), .0), 'chest')
        el = K.bone('fore' + S, (s * .235 * h, Yy(1.05), .03 * h), 'arm' + S)
        wr = K.bone('hand' + S, (s * .225 * h, Yy(.93), .24 * h), 'fore' + S)
        d = unit(A(0, -.35, 1))
        K.bone('fing' + S, wr + (0, 0, .03 * h) + d * .088, 'hand' + S)
        if s > 0:
            pth = catmull(
                [sh + (-.03 * h, .035 * h, 0),
                 lerp(sh, el, .45), el,
                 lerp(el, wr, .5), wr + (0, -.005, .045)], 30)
            T = unit(np.gradient(pth, axis=0))
            q = np.linspace(0, 2 * pi, 97)[:-1]

            def slv(v, a):
                i = v * 29
                j = int(min(i, 28))
                fr = i - j
                c = lerp(pth[j], pth[j + 1], fr)
                t = unit(lerp(T[j], T[j + 1], fr))
                x, y, _ = frame(t, (0, .3, 1.))
                r = np.interp(v, [0, .12, .4, .62, 1.], [.070, .078, .066, .078, .155]) * h
                o = np.outer(np.cos(a), x) * r + np.outer(np.sin(a), y) * r
                o[:, 1] = np.where(
                    o[:, 1] > 0, o[:, 1] * np.interp(v, [.5, 1], [1, .35]), o[:, 1] * np.interp(v, [.5, 1], [1, 1.55]))
                return c + o

            af = Field((-.02, .70, -.25), (.52, 1.75, .52), .014)
            af.cone(sh, el, .052, .040, .01)
            af.cone(el, wr, .040, .028, .01)
            Q, aa = robe(
                slv, 34, 150, (1.1, 1.08, 1.2, 1.35), 9, .008, af, seed=2, frames=60, pinrows=2, skin=.006, grav=-6.)
            lq, Nq, Q2, _, cq = lowgrid(Q, 12, 33)
            W1 = lambda S: lambda V: sw(V, sh, el, wr, s_, S)
            sl = (lq, Nq, Q2, cq, aa)
        lq, Nq, Q2, cq, aa = sl
        mm = M_ if s < 0 else 1.
        wt = lambda V, sh=sh, el=el, wr=wr, S=S: swt(V, sh, el, wr, S)
        gp(
            K, 'sleeve' + S, lq * mm, 0, (522, 520, 780, 760), 'cloth', wt,
            paint=(lambda c: cloth(c, (.042, .038, .049), (.11, .096, .125), 13)) if s > 0 else None, two=True,
            n_=Nq * mm * (1 if s > 0 else -1), closed=True)
        hemlace(
            K, 'slace' + S, Q2 * mm, Nq * mm, cq,
            np.append(aa, 2 * pi)[cq] / (2 * pi) * 3, 0, LC, wt, .060, (.125, .11, .135))
        hand(
            K, 'hd' + S, wr + (0, 0, .03 * h), d, (0, 1, 0), s, .36 * h, 'hand' + S, 'fing' + S, 0, PO, SI, (1, 1, 1),
            .0112, .36, .22)
    finish(K, dict(h=2.1))
    print('mourner', round(time.time() - t0, 1))
    return K

def CHv(Yy):
    return heights([(Yy(.6), 'chest'), (Yy(1.36), 'chest'), (Yy(1.48), 'head')])

def swt(V, sh, el, wr, S):
    t = (V - el) @ unit(wr - el) / np.linalg.norm(wr - el)
    q = np.clip(.5 + t * 3, 0, 1)
    c = np.clip(1 - ((V - sh) @ unit(el - sh) + .02) / .09, 0, 1) * .6 * (q < .5)
    return {'arm' + S: (1 - q) * (1 - c), 'fore' + S: q, 'chest': c * (1 - q)}

def veilp(c):
    d = cloth(c, (.036, .032, .042), (.12, .105, .135), 21, 1.)
    m = np.clip(1 - np.abs(c.u - .04) / .02, 0, 1)
    return dict(col=mixc(d['col'], (.16, .14, .175), m * .6), rough=d['rough'], h=d['h'])

if __name__ == '__main__':
    build()
