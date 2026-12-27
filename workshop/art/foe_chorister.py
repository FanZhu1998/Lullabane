from foekit import *

# a chorister with a chamber organ where the face should be
def build():
    K = Kit('chorister', 1024, 1, base=(.05, .045, .055))
    h = 1.08
    Yy = lambda q: q * h
    n = 6
    t0 = time.time()
    K.bone('root', (0, 0, 0))
    K.bone('hips', (0, Yy(.96), 0), 'root')
    K.bone('chest', (0, Yy(1.22), .01), 'hips')
    K.bone('neck', (0, Yy(1.42), .03), 'chest')
    K.bone('head', (0, Yy(1.50), .05), 'neck')
    robechains(K, 'r', n, Yy(1.02), .02, (.16 * h, .46 * h), 'hips')
    H = heights([(Yy(.98), 'hips'), (Yy(1.24), 'chest')])
    RW = robew('r', n, Yy(1.02), .02, 'hips', H)
    W = one('head')
    SI = swatch(K, 0, (904, 904, 1020, 1020), silver)
    BR = swatch(K, 0, (784, 904, 900, 1020), brass)
    PO = swatch(
        K, 0, (664, 904, 780, 1020), lambda H, W: (
            mixc((.84, .80, .77), (.95, .92, .89), norm01(tfbm(H, W, 2., 3))), np.zeros(
                (H, W)), .22 + .1 * norm01(tfbm(H, W, 1.6, 4))))
    LC = lacestrip(K, 0, (2, 300, 506, 410), 6, .6)
    DK = swatch(K, 0, (600, 904, 660, 1020), lambda H, W: (np.array([.018, .014, .018]), np.zeros((H, W)), .7))

    def oak(H, W):
        y, x = np.mgrid[0:H, 0:W]
        g = np.sin(x * .55 + tfbm(H, W, 2.6, 5) * 5) * .5 + .5
        g2 = np.sin(x * 2.1 + tfbm(H, W, 2.2, 6) * 3) * .5 + .5
        return mixc((.035, .018, .014), (.20, .105, .065), np.clip(g * .55 + g2 * .25, 0,
                                                                   1)), g * .5 + g2 * .25, .42 + .15 * g2

    OK = swatch(K, 0, (2, 816, 300, 1020), oak)

    # ---- crimson cassock
    def bell(v, a):
        b = .5 - .5 * np.cos(a)
        r = lerp(.132, .44 + .06 * b, 1 - (1 - v)**1.55) * h
        y = Yy(1.05) - (Yy(1.05) - .03) * v
        return np.stack([np.sin(a) * r * 1.02,
                         np.full_like(a, y), np.cos(a) * r - .02 * h * b * v], 1)

    f = Field((-.70, -.06, -.75), (.70, 1.30, .70), .022)
    v = np.clip((Yy(1.05) - f.G[:, 1]) / (Yy(1.05) - .03), 0, 1)
    a = np.arctan2(f.G[:, 0] / 1.02, f.G[:, 2] + .01 * v)
    b = .5 - .5 * np.cos(a)
    R = lerp(.132, .44 + .06 * b, 1 - (1 - v)**1.55) * h
    f.d = ((np.hypot(f.G[:, 0] / 1.02, f.G[:, 2] + .02 * h * b * v) - R + .016) * .82).astype(np.float32)
    f.floor(.004)
    Y_, a = robe(
        bell, 48, 280, (1.06, 1.22, 1.36, 1.45), 14, .028, f, seed=11, frames=90,
        jag=lambda a: .02 * np.abs(np.sin(a * 7)))
    lo, N, Y2, rr, cc = lowgrid(Y_, 16, 113)
    u = np.append(a, 2 * pi)[cc] / (2 * pi)

    def cass(c):
        d = cloth(c, (.23, .010, .024), (.47, .022, .046), 15, 1., .62)
        y = c.v * c.H
        m = drawn(
            c.W, c.H, lambda g: ([brush(g, [(-5, c.H * q), (c.W + 5, c.H * q)], [2.2]) for q in (.835, .965)], [
                at(g, x, c.H * .90, 13, 0, 1, mo.rosehead, k)
                if k % 2 else at(g, x, c.H * .90, 13, 0, 1, mo.trefoil, 1., .22)
                for k, x in enumerate(range(18, c.W + 20, 36))
            ], [at(g, x + 18, c.H * .90, 9, -pi / 2, 1, mo.rleaf, 1., .34) for x in range(18, c.W + 20, 36)]), 2)
        col = mixc(d['col'], (.66, .44, .16), m * .9)
        col = mixc(col, (.09, .02, .025),
                   np.clip((c.v - .93) / .07, 0, 1) * .6)
        return dict(col=col, rough=d['rough'] - .32 * m, h=d['h'] + m * 4e-4)

    gp(
        K, 'cassock', lo, 0, (522, 2, 1014, 430), 'cloth', RW, u=1 - np.abs(2 * ((u * 2) % 1) - 1), paint=cass,
        two=True, n_=N, closed=True, ctr=(0, .6, 0))
    for i, y in enumerate(np.linspace(.35, 1.02, 9)):
        vv = (Yy(1.05) - y) / (Yy(1.05) - .03)
        z = np.max(Y2[:, [0, 1, -2]][np.abs(Y2[:, 0, 1] - y).argmin(), :, 2])
        part(K, f'bt{i}', dome((0, y, z - .004), (0, .1, 1), .011, .007, 8, 2), 0, BR, 'metal', RW)
    # ---- a starched surplice, pleated like bellows, lace at the hem
    q = lambda v, y_: np.interp(v, [0, .08, .20, .36, .55, .78, 1.], y_)

    def sur(v, a):
        r = q(v, [.060, .105, .172, .222, .248, .285, .330]) * h
        rz = q(v, [.060, .090, .124, .156, .186, .222, .268]) * h
        y = Yy(q(v, [1.425, 1.385, 1.335, 1.250, 1.120, .955, .780]))
        return np.stack([np.sin(a) * r, np.full_like(a, y), np.cos(a) * rz], 1)

    g = Field((-.50, .55, -.45), (.50, 1.62, .45), .016)
    g.cone((0, Yy(1.30), 0), (0, Yy(1.46), 0), .060, .052)
    g.cone((-.150 * h, Yy(1.275), 0), (.150 * h, Yy(1.275), 0), .066, .066, .04)
    g.ell((0, Yy(1.14), 0), (.150 * h, .20, .125 * h), .05)
    for s in (-1, 1):
        g.cone((s * .16 * h, Yy(1.265), 0), (s * .240 * h, Yy(1.02), .055), .084, .112, .03)
    v = np.clip((Yy(1.05) - g.G[:, 1]) / (Yy(1.05) - .03), 0, 1)
    g.join((np.hypot(g.G[:, 0], g.G[:, 2]) - lerp(.132, .46, 1 - (1 - v)**1.55) * h - .010) * .85 +
           np.where(g.G[:, 1] > Yy(1.05), 9, 0), .02)
    S_, a = robe(
        sur, 40, 320, (1.25, 1.45, 1.55, 1.6), 30, .010, g, seed=12, frames=60, skin=.008, pinrows=2, be=2.2e-5,
        far=((3, 3e-5), ))
    ls, Ns, S2, _, cs = lowgrid(S_, 13, 145)
    us = np.append(a, 2 * pi)[cs] / (2 * pi)
    pg, _ = staves(300, 504, 1.3, 9)

    def surp(c):
        p = cv2.resize(pg, (c.W, c.H), interpolation=cv2.INTER_AREA)
        w = (np.sin(np.mgrid[0:c.H, 0:c.W].sum(0) * pi / 2) * .5).astype(np.float32)
        return dict(
            col=p * 1.04 * (.42 + .58 * c.ao**1.2)[..., None] * (1 + .03 * w)[..., None], rough=.78, h=w * 2.2e-5)

    def HS(V):
        o = heights([(Yy(.95), 'hips'), (Yy(1.20), 'chest'), (Yy(1.42), 'neck')])(V)
        tt = sum(o.values())
        y = V[:, 1]
        k = smooth(.10, .23, np.abs(V[:, 0])) * smooth(Yy(1.36), Yy(1.24), y) * smooth(Yy(.80), Yy(1.02), y) * .85
        o = {b: w / tt * (1 - k)
             for b, w in o.items()}
        o['armL'] = k * (V[:, 0] > 0)
        o['armR'] = k * (V[:, 0] <= 0)
        return o

    gp(
        K, 'surplice', ls, 0, (2, 2, 506, 292), 'paper', HS, u=1 - np.abs(2 * ((us * 2) % 1) - 1), paint=surp, two=True,
        n_=Ns, closed=True, ctr=(0, Yy(1.1), 0))
    hemlace(K, 'slace', S2, Ns, cs, us * 6, 0, LC, HS, .105, (.86, .83, .79), .2)
    part(
        K, 'coll', lathe([(.060, Yy(1.405)), (.056, Yy(1.43)), (.058, Yy(1.465)), (.062, Yy(1.472))], 20), 0, DK,
        'cloth', one('neck'), (1.6, 1.6, 1.8))
    # ---- the organ: carved case, gothic gables, pipes in ranks
    y0 = Yy(1.470)

    def box_(name, c, hx, hy, hz, rect=OK, kind='silk', tint=(1, 1, 1), bev=.004):
        c = np.asarray(c, float)
        P = np.array([[
            c + A(x * (hx - (bev if abs(y) == 1 and 0 else 0)), y, z * hz)
            for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))
        ] for y in (-hy, hy)])
        V = []
        F = []
        U = []
        for i in range(4):
            o = len(V)
            V += [P[0, i], P[0, i + 1], P[1, i + 1], P[1, i]]
            F.append((o, o + 1, o + 2, o + 3))
            w_ = np.linalg.norm(P[0, i + 1] - P[0, i])
            U += [(.05, .95), (.05 + min(.9, w_ * 2.6), .95), (.05 + min(.9, w_ * 2.6), .95 - min(.9, hy * 2 * 3.4)),
                  (.05, .95 - min(.9, hy * 2 * 3.4))]
        for y, k in ((1, 0), (-1, 1)):
            o = len(V)
            V += [c + A(x * hx, y * hy, z * hz) for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            F.append((o, o + 1, o + 2, o + 3))
            U += [(.1, .9), (.6, .9), (.6, .5), (.1, .5)]
        V = np.array(V)
        F = orient(V, F, c)
        part(K, name, (V, F, np.array(U)), 0, rect, kind, W, tint)
        flat(K.P[-1])

    part(
        K, 'corbel',
        lathe([(.058, 0), (.066, .010), (.070, .022), (.104, .044), (.128, .060), (.150, .066), (.150, .080),
               (.140, .086)], 8, c=(0, y0, .0)), 0, OK, 'silk', W)
    box_('sill', (0, y0 + .098, .0), .196, .014, .118)
    box_('sil2', (0, y0 + .120, .0), .182, .008, .106, BR, 'metal')
    base = y0 + .128
    box_('back', (0, base + .17, -.082), .172, .17, .010)
    CU = []

    # carved screens with tracery, cut out of a drawing
    def screen(H, W):
        def f(c):
            c.scale(W / 2., H / 2.)
            c.translate(1, 2)
            c.set_line_width(.07)
            for (x0, w, t) in ((-.66, .62, 1.25), (0, .66, 1.75), (.66, .62, 1.25)):
                c.move_to(x0 - w / 2, .0)
                c.line_to(x0 - w / 2, -t * .55)
                c.curve_to(x0 - w / 2, -t * .80, x0 - w * .18, -t * .92, x0, -t)
                c.curve_to(x0 + w * .18, -t * .92, x0 + w / 2, -t * .80, x0 + w / 2, -t * .55)
                c.line_to(x0 + w / 2, 0)
                c.stroke()
                at(c, x0, -t * .70, w * .27, 0, 1, mo.trefoil, 1., .20)
                at(c, x0, -t * .70, w * .36, 0, 1, lambda c: (c.set_line_width(.13), c.arc(0, 0, 1, 0, 7), c.stroke()))
                for s in (-1, 1):
                    c.move_to(x0, -t * .50)
                    c.curve_to(x0 + s * w * .20, -t * .44, x0 + s * w * .42, -t * .34, x0 + s * w * .45, -t * .12)
                    c.stroke()
                for k in range(5):
                    q = .15 + k * .17
                    [
                        at(
                            c, x0 + s * w * .5 * (1 - q)**.55, -t * (.52 + .48 * q), .050, 0, 1, lambda c:
                            (c.arc(0, 0, 1, 0, 7), c.fill())) for s in (-1, 1)
                    ]
                at(c, x0, -t - .085, .085, 0, 1, mo.trefoil, 1., .45)
            c.set_line_width(.12)
            c.move_to(-1, -.03)
            c.line_to(1, -.03)
            c.stroke()

        m = drawn(W, H, f, 3)
        return m

    m = screen(200, 284)
    x0_, y0_ = (310, 816)
    hh = blurs(bevel(m, 4), .6) * 3.2
    o_, _, _ = oak(200, 284)
    K.C[0][816:1016,
           310:594] = np.clip(mixc(o_ * 1.5, (.62, .43, .17),
                                   np.clip(bevel(m, 5) * 1.2 - .45, 0, 1) * .75), 0, 1)
    K.M[0][816:1016, 310:594] = np.dstack([
        np.clip(-np.gradient(hh, axis=1), -1, 1) * .5 + .5,
        np.clip(np.gradient(hh, axis=0), -1, 1) * .5 + .5,
        np.clip(m * 1.2, 0, 1)
    ])
    K.used[0][816:1016, 310:594] = True
    SC = (310, 816, 594, 1016)

    def flatp(name, P, rect, kind, tint=(1, 1, 1), two=True):
        P = np.array(P, float)
        gp(
            K, name, P, 0, rect, kind, W, tint=tint, two=two,
            flip=gridN(P)[..., 2].mean() < 0 if abs(gridN(P)[..., 2].mean()) > .2 else None)

    flatp(
        'scr', [[(x, base + y, .090 + .012 * np.cos(x * 9)) for x in np.linspace(-.182, .182, 9)] for y in (.245, .0)],
        SC, 'lace', (1, 1, 1))
    flatp(
        'scrb', [[(x, base + y, -.096) for x in np.linspace(.172, -.172, 5)] for y in (.330, .0)], SC, 'lace',
        (1, 1, 1))
    for s in (-1, 1):
        flatp(
            f'scs{s}', [[(s * .182, base + y, lerp(.085, -.085, t)) for t in (0, .5, 1)] for y in (.190, .0)],
            (310, 816, 452, 1016), 'lace')
    for s in (-1, 1):  # corner posts with pinnacles
        for z in (.092, -.086):
            p = A(s * .186, 0, z)
            part(
                K, f'post{s}{z}',
                lathe([(.013, 0), (.013, .012), (.0085, .018), (.0085, .150), (.014, .156), (.014, .170), (.009, .176),
                       (.0095, .235), (.016, .241), (.017, .250), (.010, .262), (.0055, .310), (.010, .316),
                       (.004, .326), (.0, .345)], 8, c=(p[0], base, p[2])), 0, OK, 'silk', W)

    def pipe(name, x, z, r, l, lip=True, tint=(1, 1, 1), b=0.):
        prof = [(.0045, b), (r * .55, b + .035), (r * .98, b + .074), (r * 1.10, b + .080), (r * 1.10, b + .088),
                (r, b + .092), (r, l - .012), (r * 1.12, l - .008), (r * 1.14, l), (r * .90, l + .003),
                (r * .86, l - .05)]
        part(K, name, lathe(prof, 12, c=(x, base, z)), 0, SI, 'metal', W, tint)
        if lip:
            a_ = np.linspace(-.82, .82, 6)
            f_ = lambda y, k: [(
                x + np.sin(t) * r * 1.03, base + b + y + k * np.cos(t / .82 * pi / 2), z + np.cos(t) * r * 1.03 + .0012)
                               for t in a_]
            P = np.array([f_(.122, .030), f_(.122, -.0)])
            gp(
                K, name + 'm', P, 0, DK, 'plain', W, (.0 + np.linspace(0, 1, 6)), tint=(.6, .4, .4),
                flip=gridN(P)[..., 2].mean() < 0, aok=0)
            q_ = np.array([f_(.118, 0), f_(.1235, .0)])
            q_ = q_ + A(0, 0, .006) * np.array([1, .4])[:, None, None]
            gp(K, name + 'l', q_, 0, SI, 'metal', W, flip=gridN(q_)[..., 2].mean() < 0, tint=(1.1, 1.1, 1.1))

    for i, (x, r, l) in enumerate(((0, .030, .640), (-.062, .0265, .560), (.062, .0265, .545), (-.116, .0225, .450),
                                   (.116, .0225, .470), (-.159, .0170, .350), (.159, .0170, .335))):
        pipe(f'pf{i}', x, .048 - .10 * abs(x), r, l, tint=(1.05, 1.05, 1.12) if i % 3 else (1., .86, .60))
    for i, (x, r, l) in enumerate(((-.031, .0220, .700), (.031, .0220, .680), (-.090, .0195, .600), (.090, .0195, .620),
                                   (-.140, .0160, .500), (.140, .0160, .480))):
        pipe(f'pb{i}', x, -.012 - .06 * abs(x), r, l, False, (.80, .80, .86))
    for i, (x, r, l) in enumerate(
        ((0, .017, .745), (-.055, .0155, .650), (.055, .0155, .665), (-.108, .0140, .565), (.108, .0140, .548))):
        pipe(f'pc{i}', x, -.056, r, l, False, (.62, .60, .66))
    for i in range(9):
        x = (i - 4) * .0125
        part(
            K, f'key{i}', ball(A(x, base + .012, .116), .0052, 6, 5, (1, .8, 2.2)), 0, PO if i % 2 == 0 else DK,
            'porcelain', W)
    box_('keyb', (0, base + .004, .112), .060, .006, .016, OK)
    # ---- wide crimson sleeves, small folded hands and an open book
    for S, s in (('L', 1), ('R', -1)):
        sh = K.bone('arm' + S, (s * .17 * h, Yy(1.26), .02), 'chest')
        el = K.bone('fore' + S, (s * .24 * h, Yy(1.02), .07), 'arm' + S)
        wr = A(s * .060 * h, Yy(.985), .27 * h)
        if s > 0:
            pth = catmull([sh + (-.03 * h, .03 * h, 0), lerp(sh, el, .5), el, lerp(el, wr, .5), lerp(el, wr, .94)], 30)
            T = unit(np.gradient(pth, axis=0))

            def slv(v, a):
                i = v * 29
                j = int(min(i, 28))
                c = lerp(pth[j], pth[j + 1], i - j)
                t = unit(lerp(T[j], T[j + 1], i - j))
                x, y, _ = frame(t, (0, .4, 1.))
                r = np.interp(v, [0, .12, .4, .62, 1.], [.040, .044, .052, .074, .120]) * h
                o = np.outer(np.cos(a), x) * r + np.outer(np.sin(a), y) * r
                o[:, 1] = np.where(
                    o[:, 1] > 0, o[:, 1] * np.interp(v, [.5, 1], [1, .40]), o[:, 1] * np.interp(v, [.5, 1], [1, 1.9]))
                return c + o

            af = Field((-.02, .62, -.22), (.44, 1.55, .50), .014)
            af.cone(sh, el, .054, .042, .01)
            af.cone(el, wr, .042, .030, .01)
            Q, aa = robe(
                slv, 32, 130, (1.1, 1.08, 1.2, 1.3), 8, .008, af, seed=4, frames=60, pinrows=2, skin=.006, grav=-6.)
            sl = (*lowgrid(Q, 12, 29)[:3], lowgrid(Q, 12, 29)[4], aa)
        lq, Nq, Q2, cq, aa = sl
        mm = M_ if s < 0 else 1.
        wt = lambda V, sh=sh, el=el, wr=wr, S=S: (lambda t, q_: {'arm' + S: 1 - q_, 'fore' + S: q_})(
            0, np.clip(.5 + ((V - el) @ unit(wr - el)) / np.linalg.norm(wr - el) * 3, 0, 1))
        gp(
            K, 'sleeve' + S, lq * mm, 0, (522, 438, 780, 680), 'cloth', wt,
            paint=(lambda c: cloth(c, (.22, .010, .022), (.44, .022, .044), 17, 1., .62)) if s > 0 else None, two=True,
            n_=Nq * mm * (1 if s > 0 else -1), closed=True)
        hemlace(
            K, 'sll' + S, Q2 * mm, Nq * mm, cq,
            np.append(aa, 2 * pi)[cq] / (2 * pi) * 3, 0, LC, wt, .055, (.82, .79, .75))
        hand(
            K, 'hd' + S, wr + (s * .004, .004, -.012), unit(A(-s * .55, .12, .85)), (0, 1, 0), s, .125, 'fore' + S,
            'fore' + S, 0, PO, PO, (1, 1, 1), .0088, .20, .42, False, palm=.030, kindT='porcelain')
    bk = A(0, Yy(1.065), .335)
    n_ = 9
    pgr = (790, 438, 1014, 680)
    swatch(K, 0, pgr, lambda H, W: (staves(H, W, 1.15, 12)[0], np.zeros((H, W)), .7))
    for s in (-1, 1):
        P = np.array([[
            bk + A(s * (.004 + x), .010 + .030 * np.sin(np.clip(x / .115, 0, 1) * pi * .55) - .05 * x + z * .18, z)
            for x in np.linspace(0, .118, n_)
        ] for z in (-.078, .078)])
        gp(
            K, f'pg{s}', P, 0, pgr, 'paper', one('foreL'),
            u=np.linspace(.0, .98, n_) if s > 0 else np.linspace(.98, 0, n_), two=True, flip=gridN(P)[...,
                                                                                                      1].mean() < 0)
        P2 = P - A(0, .014, 0)
        P2[:, :, 0] *= 1.05
        gp(
            K, f'cv{s}', P2, 0, DK, 'silk', one('foreL'), two=True, flip=gridN(P2)[..., 1].mean() > 0,
            tint=(1.2, .5, .5))
    finish(K, dict(h=2.35, mouths=[[x, float(base + .135), .06] for x in (0, -.062, .062, -.116, .116)]), rays=40)
    print('chorister', round(time.time() - t0, 1))
    return K

if __name__ == '__main__':
    build()
