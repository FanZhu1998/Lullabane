from foekit import *

# the gardener: briar for bones, a lantern for a heart
def build():
    K = Kit('topiarist', 1024, 2, base=(.06, .05, .05))
    q = np.random.default_rng(8)
    t0 = time.time()
    b = K.bone
    b('root', (0, 0, 0))
    b('hips', (0, 2.45, 0), 'root')
    b('spine', (0, 3.0, .02), 'hips')
    b('chest', (0, 3.75, .08), 'spine')
    b('neck', (0, 4.42, .16), 'chest')
    b('head', (0, 4.68, .24), 'neck')
    BK = swatch(K, 0, (2, 2, 510, 510), barkskin)
    PT = swatch(K, 0, (522, 2, 762, 242), petalskin)
    LF = leafcards(K, 0, (774, 2, 1014, 242))
    IR = swatch(K, 0, (522, 254, 762, 494), iron)
    SI = swatch(K, 0, (774, 254, 1014, 494), silver)
    BR = swatch(K, 0, (774, 506, 1014, 640), brass)
    GL = swatch(
        K, 0, (522, 506, 762, 640), lambda H, W: (
            mixc((1., .42, .10),
                 (1., .86, .52), np.clip(np.sin(np.mgrid[0:H, 0:W][1] * .19) * .35 + .5 + .2 * tfbm(H, W, 2., 3), 0, 1
                                         )), np.sin(np.mgrid[0:H, 0:W][1] * .19) * 1., .15))
    LB = dict(lay=0, rect=BK)
    # ---- pelvis, backbone and a basket of ribs
    H_ = one('hips')
    for i, (P, r) in enumerate((([(-.36, 2.44, .02), (-.16, 2.30, .12), (.16, 2.30, .12), (.36, 2.44, .02)], .085), ([
        (-.34, 2.52, -.02), (-.14, 2.68, -.16), (.14, 2.68, -.16), (.34, 2.52, -.02)
    ], .080), ([(-.30, 2.36, .05), (0, 2.52, .18),
                (.30, 2.36, .05)], .055), ([(-.36, 2.46, .0), (-.20, 2.62, .10), (0, 2.44, .20),
                                            (.24, 2.60, .08)], .040))):
        V, F, uv = tubeP(catmull(P, 14), r * (1 + .15 * np.sin(np.arange(14) * 1.3 + i)), 7)
        part(
            K, f'pel{i}', (V, F, uv), 0, BK, 'plain', H_,
            uv=np.stack([uv[:, 0] * .8 + .1, np.abs((uv[:, 1] * 1.2) % 2 - 1)], 1))
    SPW = heights([(2.5, 'hips'), (3.05, 'spine'), (3.75, 'chest'), (4.4, 'neck')])
    limb(K, 'spn', (0, 2.36, -.06), (0, 4.44, .04), .155, .105, 0, BK, SPW, 4, 7, 26, 1.6, 3, (0, 0, -.13), thorn=.18)
    for i in range(7):
        y = 3.06 + i * .185
        w = [.32, .40, .46, .49, .48, .42, .32][i]
        W = one('spine' if i < 2 else 'chest')
        for s in (-1, 1):
            P = catmull([(s * .03, y, -.16), (s * w * .72, y + .075, -.17), (s * w * 1.02, y + .01, .08),
                         (s * w * .80, y - .10, .34), (s * w * .34, y - .17, .46), (s * .10, y - .15, .47)], 14)
            V, F, uv = tubeP(P,
                             np.linspace(.050, .016, 14) * (1 + .18 * np.sin(np.arange(14) * 1.7 + i)), 6)
            part(
                K, f'rib{i}{s}', (V, F, uv), 0, BK, 'plain', W,
                q.uniform(.85, 1.2) * np.ones(3),
                uv=np.stack([uv[:, 0] * .7 + .1, np.abs((uv[:, 1] * 1.3 + i * .2) % 2 - 1)], 1))
    V, F, uv = tubeP(
        catmull([(0, 2.98, .43), (0, 3.4, .52), (0, 3.85, .49), (0, 4.20, .32)], 12), np.linspace(.034, .050, 12), 7)
    part(
        K, 'sternum', (V, F, uv), 0, BK, 'plain', one('chest'),
        uv=np.stack([uv[:, 0] * .7 + .1, np.abs((uv[:, 1] * 1.2) % 2 - 1)], 1))
    # ---- the lantern he keeps where a heart was
    hc = A(0, 3.55, .12)
    C_ = one('chest')
    a8 = lambda n: np.linspace(0, 2 * pi, n + 1)
    part(
        K, 'glass', lathe([(.0, -.205), (.105, -.200), (.135, -.10), (.142, .05), (.118, .180), (.0, .190)], 8, c=hc),
        0, GL, 'plain', C_, (1.2, 1.0, .8), glow=3.4, aok=0)
    for pr, nm in (([(.0, -.345), (.018, -.335), (.030, -.310), (.016, -.290), (.055, -.272), (.130, -.246),
                     (.170, -.222), (.174, -.206), (.150, -.198)], 'lb'), ([
                         (.150, .182), (.176, .190), (.178, .206), (.150, .222), (.112, .262), (.090, .318),
                         (.060, .340), (.066, .352), (.030, .372), (.022, .402), (.0, .408)
                     ], 'lt'), ([(.150, -.010), (.160, -.004), (.160, .012), (.150, .018)], 'lm')):
        part(K, nm, lathe(pr, 8, c=hc), 0, IR, 'metal', C_)
    for i in range(8):
        a = i * pi / 4
        e = A(np.sin(a), 0, np.cos(a))
        part(
            K, f'lbar{i}',
            tubeP([hc + e * .160 + (0, -.21, 0), hc + e * .166 + (0, 0, 0), hc + e * .160 + (0, .19, 0)], .0105, 5), 0,
            IR, 'metal', C_)
        part(
            K, f'lfin{i}',
            tubeP(
                catmull([hc + e * .172 + (0, .200, 0), hc + e * .205 + (0, .225, 0), hc + e * .200 + (0, .272, 0)], 6),
                np.linspace(.0105, .002, 6), 5), 0, IR, 'metal', C_)
    part(
        K, 'lring',
        tubeP([hc + A(.040 * np.sin(a), .442 + .040 * np.cos(a), 0) for a in np.linspace(0, 2 * pi, 13)], .0085, 6,
              caps=False, up=Z_), 0, IR, 'metal', C_)
    for k in range(5):
        part(
            K, f'chn{k}',
            tubeP([
                hc + A((.018 if k % 2 else 0) * np.sin(a), .490 + .046 * k + .026 * np.cos(a),
                       (0 if k % 2 else .018) * np.sin(a)) for a in np.linspace(0, 2 * pi, 9)
            ], .0062, 5, caps=False, up=Z_ if k % 2 else X_), 0, IR, 'metal', C_)
    # ---- a yoke of roses across the shoulders
    for s in (-1, 1):
        limb(
            K, f'yk{s}', (s * .04, 4.30, -.06), (s * .70, 4.22, .06), .105, .090, 0, BK, C_, 3, 6, 12, .9, 5 + s,
            (0, .10, 0), thorn=.6)
    RO, LV = Bouquet(), Bouquet()

    def rose(p, n, s_, sd, B=RO, L=LV, lv=3, gl=1.):
        r = np.random.default_rng(sd)
        V, F, U, S = rosemesh(p, n, s_ * .5, sd)
        B.add(V, F, U,
              S * r.uniform(.70, 1.12) * gl)
        n = unit(np.asarray(n, float))
        x, y, _ = frame(n, (0, 1, .1))
        for k in range(lv):
            a = r.uniform(0, 2 * pi)
            d = x * np.cos(a) + y * np.sin(a) - n * .15
            L.add(
                *leafat(
                    np.asarray(p) + d * s_ * .18 - n * s_ * .05, d + n * .15, n, s_ * r.uniform(.62, .90), None,
                    int(r.integers(0, 2))), r.uniform(.75, 1.25))

    for s in (-1, 1):
        for (x, y, z, n, sz) in ((.55, 4.47, .12, (.5, 1, .5), .44), (.80, 4.33, .00, (1, .7, .15), .36),
                                 (.31, 4.50, .21, (.2, .8, .9), .30), (.72, 4.38, .24, (.6, .5, 1), .30),
                                 (.44, 4.52, -.10, (.3, 1, -.6), .34), (.66, 4.44, -.16, (.6, .8, -.8), .28),
                                 (.90, 4.20, .16, (1, .2, .6), .22), (.16, 4.46, -.16, (.1, 1, -.9), .26)):
            rose((s * x, y, z), (s * n[0], n[1], n[2]), sz, int(q.integers(0, 999)))
    for i in range(46):
        s = q.choice((-1, 1))
        x = q.uniform(.08, .92)
        p = A(s * x, 4.47 - .24 * x**2.2 + q.normal(0, .02), q.uniform(-.20, .24))
        LV.add(
            *leafat(
                p, A(s * q.uniform(-.2, 1), q.uniform(-.5, .4), q.normal(0, .7)), A(s * .3, 1, q.normal(0, .3)),
                q.uniform(.16, .27), None, int(q.integers(0, 2))), q.uniform(.7, 1.2))
    RO.put(K, 'roses', 0, PT, 'leaf', C_, floor=.30, glow=.10)
    LV.put(K, 'leaves', 0, LF, 'lace', C_, floor=.30)
    # ---- limbs
    for s, S in ((1, 'L'), (-1, 'R')):
        th = b('thigh' + S, (s * .30, 2.42, 0), 'hips')
        sh = b('shin' + S, (s * .44, 1.26, .26), 'thigh' + S)
        ft = b('foot' + S, (s * .40, .16, -.06), 'shin' + S)
        ar = b('arm' + S, (s * .68, 4.18, .06), 'chest')
        fo = b('fore' + S, (s * 1.02, 3.12, .12), 'arm' + S)
        hd = b('hand' + S, (s * 1.00, 2.16, .42), 'fore' + S)
        limb(
            K, 'th' + S, th, sh, .150, .112, 0, BK, one('thigh' + S), 4, 6, 14, 1.0, 40 + s, (s * .06, 0, .05),
            thorn=.45)
        limb(
            K, 'sn' + S, sh + (0, .03, .0), ft, .118, .078, 0, BK, one('shin' + S), 4, 6, 14, 1.0, 50 + s, (0, 0, -.05),
            thorn=.45)
        limb(
            K, 'ua' + S, ar, fo, .118, .092, 0, BK, one('arm' + S), 4, 6, 14, 1.2, 60 + s, (s * .06, 0, -.04),
            thorn=.45)
        limb(
            K, 'fa' + S, fo + (0, .02, 0), hd, .096, .066, 0, BK, one('fore' + S), 4, 6, 14, 1.2, 70 + s,
            (s * .03, 0, -.05), thorn=.55)
        for n, c, r, bn in (('kn', sh, .135, 'shin'), ('eb', fo, .112, 'fore')):
            V, F, uv = ball(c, r, 10, 8)
            nn, _ = vnormals(V, F)
            V = V + nn * (.20 * r * np.sin(V @ A(31, 23, 17)) + .14 * r * np.sin(V @ A(-47, 38, 29)))[:, None]
            part(K, n + S, (V, F, uv), 0, BK, 'plain', one(bn + S))
        for k in range(6):
            a = -1.15 + k * .46 + (pi - 1.15 if k == 5 else 0)
            e = A(np.sin(a), 0, np.cos(a))
            l = .52 if k < 5 else .34
            V, F, uv = tubeP(
                catmull([
                    ft + (0, .10, 0), ft + e * l * .30 + (0, .035, 0), ft + e * l * .68 +
                    (0, -.065, 0), ft + e * l * .90 + (0, -.115, 0), ft + e * l * 1.06 + (0, -.152, 0)
                ], 12),
                np.interp(np.linspace(0, 1, 12), [0, .3, .6, 1.], [.062, .050, .036, .004]) *
                (1 + .16 * np.sin(np.arange(12) * 2. + k)), 6)
            part(
                K, f'to{S}{k}', (V, F, uv), 0, BK, 'plain', one('foot' + S),
                uv=np.stack([uv[:, 0] * .6 + .1, np.abs((uv[:, 1] * 1.6 + k * .2) % 2 - 1)], 1))
    # ---- left hand: six long twigs, jointed like fingers
    h = K.B['handL'][0]
    b('fingL', h + (0, -.12, .05), 'handL')
    V, F, uv = ball(h + (0, -.06, .03), .105, 9, 7, (1.05, 1.25, .7))
    part(K, 'palmL', (V, F, uv), 0, BK, 'plain', one('handL'))
    for k in range(6):
        a = -.85 + k * .34
        l = (.80, .98, 1.05, 1.0, .88, .62)[k]
        P = [
            h + (np.sin(a) * .06, -.11, .04), h + (np.sin(a) * .17, -.11 - .30 * l, .10 + .05 * np.cos(a)),
            h + (np.sin(a) * .25, -.13 - .62 * l, .17 + .08 * np.cos(a)), h + (np.sin(a) * .20, -.13 - .98 * l, .40)
        ]
        V, F, uv = tubeP(
            catmull(P, 15),
            np.interp(
                np.linspace(0, 1, 15), [0, .30, .34, .38, .62, .66, .70, 1.],
                [.036, .024, .035, .025, .019, .027, .018, .0015]), 6)
        part(
            K, f'tw{k}', (V, F, uv), 0, BK, 'plain', one('fingL'),
            uv=np.stack([uv[:, 0] * .6 + .1, np.abs((uv[:, 1] * 1.6 + k * .2) % 2 - 1)], 1))
    # ---- right hand: garden shears taller than she is
    h = K.B['handR'][0]
    pv = h + A(0, -.12, .34)
    b('shA', pv, 'handR')
    b('shB', pv, 'handR')
    fw = unit(A(0, -.20, 1.))
    up = np.cross(fw, (1., 0, 0))
    up = up if up[1] > 0 else -up

    def engr(H, W):
        m = drawn(
            W, H, lambda c: (
                mo.vine(
                    c, [(8, H * .62), (W * .25, H * .40), (W * .5, H * .60), (W * .78, H * .42),
                        (W * .97, H * .52)], 4., 1., 1.1, 4, 30, 30), [
                            at(c, W * x, H * y, s_, x, 1, mo.rosehead, k) for k, (x, y, s_) in enumerate(
                                ((.12, .42, 17), (.37, .62, 20), (.63, .40, 17), (.86, .60, 13)))
                        ]), 2)
        n = norm01(tfbm(H, W, 1.9, 5))
        y = np.mgrid[0:H, 0:W][0] / H
        e = np.clip((y - .80) / .10, 0, 1)
        rs = np.clip((norm01(tfbm(H, W, 1.8, 6)) - .70) * 5, 0, 1) * (1 - e)
        col = mixc((.30, .30, .34), (.72, .72, .78), n)
        col = mixc(col, (.96, .97, 1.), e)
        col = mixc(col, (.30, .13, .06), rs * .75)
        col = mixc(col, (.03, .025, .03), m * .9)
        return col, -blurs(m, .8) * 2., .26 - .12 * e + .4 * rs + .3 * m

    EN = swatch(K, 1, (2, 2, 602, 142), engr)
    for bn, s in (('shA', 1), ('shB', -1)):
        side = A(1., 0, 0) * s
        P = []
        n = 15
        for i in range(n):
            t = i / (n - 1)
            c = pv + fw * (2.05 * t - .06) + side * (.215 * np.sin(pi * t * .90) + .030)
            w = .165 * (1 - t)**.62 * (1 + .10 * np.sin(t * 5)) + .005
            th = .030 * (1 - t * .75)
            P.append([
                c + side * w, c + side * w * .55 + up * th, c + side * w * .10 + up * th * .8, c - side * w * .80,
                c + side * w * .10 - up * th * .8, c + side * w * .55 - up * th, c + side * w
            ])
        P = np.array(P)
        gp(
            K, 'bld' + bn, np.swapaxes(P, 0, 1), 1, EN, 'metal', one(bn), u=np.linspace(.01, .99, n),
            v=np.array([0, .25, .5, 1., .5, .25, 0]), ctr=pv + fw * 1. + side * .15, two=True)
        hp = catmull([pv - fw * .02 + side * .02, pv - fw * .18 - side * .10, pv - fw * .36 - side * .17], 8)
        part(K, 'hsk' + bn, tubeP(hp, np.linspace(.050, .034, 8), 8, flat=.7, up=up), 0, IR, 'metal', one(bn))
        L = [
            pv - fw * (.55 + .19 * np.cos(a)) - side * (.19 + .125 * np.sin(a) + .02)
            for a in np.linspace(.0, 2 * pi, 25)
        ]
        part(
            K, 'hlp' + bn, tubeP(L, .030 * (1 + .12 * np.sin(np.linspace(0, 2 * pi, 25) * 9)), 8, caps=False, up=up), 0,
            IR, 'metal', one(bn))
        part(
            K, 'hvl' + bn,
            tubeP([
                pv - fw * .36 - side * .17 + (-fw * np.cos(a) - side * np.sin(a)) * (.075 * (1 - t)) + side * .02
                for t, a in zip(np.linspace(0, 1, 16), np.linspace(2.6, 9., 16))
            ], np.linspace(.018, .006, 16), 6, up=up), 0, BR, 'metal', one(bn))
    part(
        K, 'pivot',
        lathe([(.0, -.055), (.060, -.052), (.085, -.036), (.085, .036), (.060, .052), (.030, .066), (.0, .070)], 14,
              c=pv, M=turn(up)), 0, BR, 'metal', one('handR'))
    V, F, uv = ball(h + (0, -.07, .05), .100, 9, 7, (1., 1.2, .8))
    part(K, 'palmR', (V, F, uv), 0, BK, 'plain', one('handR'))
    for k in range(4):
        g = pv - fw * (.36 + .10 * k)
        P = [
            h + (-.03 + .02 * k, -.10, .06 - .02 * k), h + (-.17, -.12, .10 - .05 * k), h + (-.10, -.24, .14 - .06 * k),
            h + (.05, -.22, .12 - .06 * k)
        ]
        V, F, uv = tubeP(catmull(P, 10), np.linspace(.032, .012, 10), 6)
        part(
            K, f'gr{k}', (V, F, uv), 0, BK, 'plain', one('handR'),
            uv=np.stack([uv[:, 0] * .6 + .1, np.abs((uv[:, 1] * 1.6) % 2 - 1)], 1))
    # ---- a frock coat gone to rags
    robechains(K, 'c', 6, 3.2, .9, (.42, .86), 'hips')
    iq = lambda v, y_: np.interp(v, [0, .10, .24, .42, .60, 1.], y_)

    def coat(v, a):
        op = iq(v, [.80, .66, .62, .74, .86, 1.16])
        aa = op + (2 * pi - 2 * op) * a / (2 * pi)
        r = iq(v, [.22, .50, .60, .50, .60, .88])
        rz = r * iq(v, [.86, .80, .74, .80, .86, .92])
        y = iq(v, [4.42, 4.30, 3.75, 3.02, 2.35, 1.00])
        return np.stack(
            [np.sin(aa) * r,
             np.full_like(a, y),
             np.cos(aa) * rz - .04 - .10 * max(0, v - .42) * (1 - np.cos(aa))], 1)

    f = Field((-1.35, .60, -1.35), (1.35, 4.80, 1.0), .05)
    y = f.G[:, 1]
    r = np.interp(y, [1., 2.35, 3.02, 3.75, 4.30, 4.42], [.84, .57, .46, .55, .46, .18])
    zz = np.interp(y, [1., 2.35, 3.02, 3.75, 4.30, 4.42], [.92, .86, .80, .74, .80, .86])
    f.d = ((np.hypot(f.G[:, 0], (f.G[:, 2] + .04) / zz) - r) * .85).astype(np.float32)
    f.d = np.maximum(f.d, y - 4.40)
    for s in (-1, 1):
        f.cone((s * .60, 4.18, .04), (s * 1.0, 3.15, .10), .19, .17, .08)
    Cq, a = robe(
        coat, 60, 190, (1.02, 1.04, 1.10, 1.20, 1.32), 12, .050, f, seed=21, frames=90, closed=False, pinrows=3,
        skin=.02, self_r=.018, grav=-9., be=3e-6, far=((3, 5e-6), (6, 1.5e-5)),
        jag=lambda a: .02 + .20 * np.abs(np.sin(a * 3.4 + .6))**1.5 + .06 * np.sin(a * 13))
    lq, Nq, C2, _, cc = lowgrid(Cq, 24, 66, False)
    CW = robew('c', 6, 3.2, .9, 'hips', heights([(2.9, 'hips'), (3.3, 'spine'), (3.8, 'chest')]))

    def velvet(c):
        d = cloth(c, (.040, .030, .036), (.125, .100, .110), 23, 1.)
        dm = drawn(
            c.W, c.H, lambda g: [
                at(g, (i + .5 * (j % 2)) * 86, j * 74, 40, 0, 1, mo.rosehead, j) or [
                    at(
                        g, (i + .5 *
                            (j % 2)) * 86 + np.cos(b_) * 40, j * 74 + np.sin(b_) * 40, 26, b_, 1, mo.rleaf, 1., .34)
                    for b_ in (.6, 2.5, -.6, -2.5)
                ] for i in range(-1, 8) for j in range(-1, 8)
            ], 2)
        col = mixc(d['col'], (.155, .120, .135), dm * .55)
        w = np.clip((c.v - .70) / .30 + .25 * tfbm(c.H, c.W, 2., 24), 0, 1)
        col = mixc(col, (.17, .135, .095), w * .55)
        e = np.clip((.030 - np.minimum(c.u, 1 - c.u)) / .012, 0, 1)
        col = mixc(col, (.34, .24, .10), e * .8 * (np.sin(c.v * c.H * .8) > -.5))
        return dict(col=col, rough=d['rough'] - .22 * dm, h=d['h'] * 2 + dm * 6e-4)

    gp(K, 'coat', lq, 1, (2, 154, 602, 754), 'cloth', CW, paint=velvet, two=True, n_=Nq, ctr=(0, 3., 0.1))
    for s, S in ((1, 'L'), (-1, 'R')):
        ar, fo = K.B['arm' + S][0], K.B['fore' + S][0]
        d = fo - ar
        x, y, _ = frame(d, (0, 0, 1))
        P = []
        for t, r in ((-.14, .13), (-.02, .205), (.18, .235), (.45, .205), (.72, .215), (.92, .265), (1.02, .285)):
            a = np.linspace(0, 2 * pi, 31)
            m = 1 + .07 * np.sin(7 * a + t * 5) + .05 * np.sin(12 * a - t * 4)
            P.append(
                ar + d * t + np.outer(np.cos(a) * r * m, x) + np.outer(np.sin(a) * r * m, y) +
                (np.abs(np.sin(a * 2.5 + s))**1.5)[:, None] * d * (.17 if t > 1 else 0))
        gp(
            K, 'slv' + S, np.array(P), 1, (614, 154, 1014, 444), 'cloth', one('arm' + S),
            paint=velvet if s > 0 else None, two=True, closed=True)
    # ---- the head: bark that split into a grin
    c = A(0, 4.86, .26)
    cl = Clay(c - A(.36, .50, .34), c + A(.36, .42, .40), .0125)
    P = cl.G - c
    cl.ell(c + (0, .06, -.02), (.235, .265, .235))
    cl.ell(c + (0, -.16, .02), (.165, .215, .175), .10)
    cl.cone(c + (0, -.30, .05), c + (0, -.38, .06), .075, .040, .06)
    for s in (-1, 1):
        cl.join(
            cl.dpath([c + (s * .03, .085, .225), c + (s * .10, .135, .215), c + (s * .185, .095, .150)],
                     [.030, .042, .026]), .04)
        cl.join(cl.dell(c + (s * .125, -.055, .150), (.062, .045, .050)), .05)
        cl.cut(cl.dell(c + (s * .098, .045, .215), (.062, .038, .090)), .018)
        cl.cut(cl.dcone(c + (s * .055, .032, .24), c + (s * .150, .072, .20), .016, .020), .015)
    cl.join(cl.dpath([c + (0, .10, .225), c + (.006, .0, .270), c + (0, -.055, .262)], [.022, .032, .038]), .035)
    gm = [(-.150, -.095), (-.105, -.152), (-.05, -.178), (0, -.184), (.05, -.178), (.105, -.152), (.150, -.095)]
    cl.cut(
        cl.dpath([c + (x, y_, .235 - 1.9 * x * x) for x, y_ in gm], [.014, .030, .040, .044, .040, .030, .014]), .012)
    cl.cut(cl.dell(c + (0, -.12, .03), (.115, .080, .12)), .03)
    for i in range(9):
        x = -.128 + .032 * i
        y_ = np.interp(x, [p[0] for p in gm], [p[1] for p in gm])
        cl.join(
            cl.dcone(
                c + (x - .004, y_ + .055, .236 - 1.9 * x * x), c + (x + .004, y_ - .058, .230 - 1.9 * x * x), .0110,
                .0085), .008)
    a = np.arctan2(P[:, 0], P[:, 2])
    fur = np.sin(a * 17 + 3 * np.sin(P[:, 1] * 7) + P[:, 1] * 5) * .5 + np.sin(a * 31 - P[:, 1] * 9) * .3
    cl.d += (.0085 * fur * np.clip(np.abs(P[:, 1] + .05) * 3 + .35, 0, 1)).astype(np.float32)
    cl.noise(.007, 9, 3, 3)
    ins = lambda Q: np.clip(
        np.maximum(
            np.exp(-(((np.abs(Q[..., 0]) - .098) / .070)**2 + ((Q[..., 1] - c[1] - .045) / .046)**2)**2),
            np.exp(
                -((Q[..., 0] / .165)**2 +
                  ((Q[..., 1] - c[1] + .176 - 3.95 * np.minimum(Q[..., 0]**2, .0225)) / .040)**2)**2)) * np.clip(
                      (.205 - 1.6 * Q[..., 0]**2 + c[2] - Q[..., 2]) / .035, 0, 1) * (Q[..., 2] > c[2] + .02), 0, 1)

    def bark(k):
        g = ins(k.P)
        cu = np.clip(k.curv * 1.8, -1, 1)
        n = p3(k.P, 6, 7)
        n2 = p3(k.P, 28, 8, 2)
        col = mixc((.050, .036, .036), (.27, .215, .19), np.clip(.42 + .55 * cu + .16 * n + .10 * n2, 0, 1))
        col = mixc(col, (.42, .36, .32),
                   np.clip(cu - .35, 0, 1) * .9)
        col = mixc(col, (.012, .008, .010), np.clip((.66 - k.ao) * 1.8, 0, 1))
        col = mixc(col, (.09, .11, .055),
                   np.clip(n - .5, 0, 1) * .6)
        col = mixc(col, (1., .40, .09), g)
        col = mixc(col, (1., .80, .40), np.clip(g * 1.7 - .9, 0, 1))
        return dict(col=col, rough=.68 - .15 * cu, h=n2 * 1.2e-3)

    sculpted(
        K, 'face', cl, 3000, 1, (614, 456, 1014, 856), 'plain', one('head'), bark, cast=.05, smooth_=.6,
        glow=lambda V: ins(V) * 3.8)
    # ---- a stove-pipe hat, roses round the band, antlers through the crown
    M = turn(A(.02, 1, -.10))
    W = one('head')
    hatw = lambda a: 1 + .035 * np.sin(a * 3 + 1) + .015 * np.sin(a * 7)

    def felt(k):
        d = cloth(k, (.045, .036, .044), (.13, .108, .122), 27, 1., .85)
        v = k.v
        bd = np.exp(-((v - .50) / .055)**6)
        col = mixc(d['col'], (.30, .014, .030), bd * .85)
        rg = np.clip((np.abs(v - .735) - .0) / .02, 0, 1)
        col = mixc(col, (.17, .14, .11),
                   np.clip(tfbm(k.H, k.W, 1.8, 28) - .8, 0, 1) * .6)
        return dict(col=col, rough=d['rough'] - .25 * bd, h=d['h'] * 2 + bd * .004)

    P = lathe([(.0, .715), (.09, .712), (.165, .700), (.196, .672), (.200, .640), (.188, .560), (.186, .470),
               (.196, .360), (.212, .285), (.232, .235), (.262, .212), (.36, .196), (.52, .166),
               (.68, .142), (.79, .138), (.822, .128), (.800, .112), (.68, .114), (.52, .136), (.36, .166), (.27, .178),
               (.22, .160)], 34, c=c, M=M, flute=hatw)
    a = np.linspace(0, 2 * pi, 35)
    P = P + (np.sin(a * 2 + .6) * .050 + np.sin(a * 3) * .018)[None, :, None] * np.array([0, 1., 0]) * np.clip(
        (np.linalg.norm((P - c)[..., [0, 2]], axis=-1) - .26) / .5, 0, 1)[..., None]
    gp(K, 'hat', P, 1, (2, 766, 602, 1016), 'cloth', W, paint=felt, closed=True, two=True, ctr=c + (0, .35, 0))
    HR, HL = Bouquet(), Bouquet()
    for i in range(11):
        a = i * 2 * pi / 11 + .2
        r_ = .235
        rose(
            c + (M @ A(np.sin(a) * r_, .262 + .012 * (i % 2),
                       np.cos(a) * r_)), M @ A(np.sin(a), .55, np.cos(a)), .19 + .05 * (i % 3), 90 + i, HR, HL, 2)
    for i in range(26):
        a = q.uniform(0, 2 * pi)
        HL.add(
            *leafat(
                c + M @ A(np.sin(a) * .235, .245,
                          np.cos(a) * .235),
                M @ A(np.sin(a) + q.normal(0, .5), q.uniform(-.1, .5),
                      np.cos(a) + q.normal(0, .5)), M @ A(np.sin(a) * .3, 1,
                                                          np.cos(a) * .3), q.uniform(.12, .21), None,
                int(q.integers(0, 2))), q.uniform(.7, 1.2))
    HR.put(K, 'hroses', 0, PT, 'leaf', W, floor=.3, glow=.12)
    HL.put(K, 'hleaves', 0, LF, 'lace', W, floor=.3)

    def horn(n, P, r0, r1, k=6):
        V, F, uv = tubeP(catmull(P, 14), np.linspace(r0, r1, 14) * (1 + .12 * np.sin(np.arange(14) * 1.9)), k)
        part(
            K, n, (V, F, uv), 0, BK, 'plain', W, (1.35, 1.2, 1.1),
            uv=np.stack([uv[:, 0] * .6 + .1, np.abs((uv[:, 1] * 1.3) % 2 - 1)], 1))

    for s in (-1, 1):
        for i, (P, r0, r1) in enumerate(
            (([(.13, .60, -.06), (.40, .92, -.12), (.50, 1.28, -.02),
               (.80, 1.58, -.06)], .052, .006), ([(.42, .98, -.10), (.66, 1.06, .08), (.86, 1.26, .18)], .034, .004), ([
                   (.50, 1.24, -.02), (.36, 1.46, .10), (.40, 1.74, .14)
               ], .030, .004), ([(.60, 1.40, -.02), (.62, 1.62, -.14), (.74, 1.80, -.20)], .024, .003), ([
                   (.30, .80, -.10), (.22, .96, -.24), (.30, 1.14, -.32)
               ], .026, .003), ([(.70, 1.10, .10), (.74, .98, .24), (.90, .98, .34)], .018, .003))):
            horn(f'ht{s}{i}', [c + A(s * x, y_, z) for x, y_, z in P], r0, r1)
    finish(K, dict(h=5.4, heart=[0, 3.55, .12]), rays=40, dist=.7)
    print('topiarist', round(time.time() - t0, 1))
    return K

if __name__ == '__main__':
    build()
