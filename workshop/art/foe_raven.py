from foekit import *

# a raven folded out of an unfinished score
def build():
    K = Kit('raven', 1024, 1, base=(.80, .74, .62))
    q = np.random.default_rng(5)
    t0 = time.time()
    K.bone('root', (0, 0, 0))
    K.bone('body', (0, 0, 0), 'root')
    K.bone('head', (0, .06, .20), 'body')
    # ---- pages cut into feathers: the outline lives in alpha, the music in colour. eight long quills, eight short
    page, ink = staves(1024, 1024, 1.55, 4)
    page = page.copy()

    def feather(x0, y0, w, h, k, short, soak=.0):
        r = np.random.default_rng(60 + k)
        H, W = h, w
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        t = y / H
        u = (x / W - .5) * 2
        wid = (.92 * np.clip(t / .10, 0, 1)**.6 * np.clip(
            (1 - t) / (.30 if short else .22), 0, 1)**(.55)) if short else (.30 + .62 * smooth(.06, .30, t)) * np.clip(
                (1 - t) / .20, 0, 1)**.55 * np.clip(t / .02, 0, 1)
        asym = .10 * (1 if short else -1.6) * (1 - t)
        u2 = u - asym * 0
        lim = np.where(u < 0, wid * (1. if short else .72), wid)
        no = np.interp(np.arange(H), np.arange(0, H + 8, 8),
                       r.normal(0, 1, H // 8 + 2)[:len(np.arange(0, H + 8, 8))])[:, None] * .05 * np.clip(t * 3, 0, 1)
        a = np.clip((lim + no - np.abs(u)) * W * .35 + .5, 0, 1)
        for s_ in (-1, 1):  # splits in the vane
            for _ in range(2 if short else 4):
                t_ = r.uniform(.3, .9)
                d = np.abs((t - t_) - np.abs(u) * .16 * W / H * 3)
                a = np.where((u * s_ > .12) & (d < .0035 * (1 + np.abs(u) * 1.6)), 0, a)
        sh = np.exp(-(u / .055)**2)
        P = page[y0:y0 + H, (x0 * 3) % 700:(x0 * 3) % 700 + W]
        col = P * (1.0 - .20 * np.clip(1 - (lim - np.abs(u)) / .18, 0, 1))[..., None]
        n1 = tfbm(H, W, 2.2, 70 + k)
        wet = np.clip((t + .10 * n1 + .16 * np.abs(u) - (1 - soak)) / .16, 0, 1)
        col = mixc(col, (.40, .31, .19),
                   np.clip((t + .10 * n1 + .16 * np.abs(u) - (1 - soak) + .13) / .10, 0, 1) * .6)
        col = mixc(col,
                   np.array([.030, .024, .034]) * (1 + .5 * P[..., :1]), wet * .97)
        col = mixc(col, (.30, .22, .13),
                   np.clip((np.abs(u) - lim + .13) / .13, 0, 1) * .65)
        col = mixc(col, (.42, .34, .24), sh * .75)
        hgt = sh * 3.2 + .6 * np.sin((y * .9 - np.abs(u) * W * .55) * .75) * (1 - sh) * .35
        nx = np.clip(-np.gradient(hgt, axis=1), -1, 1) * .5 + .5
        ny = np.clip(np.gradient(hgt, axis=0), -1, 1) * .5 + .5
        K.C[0][y0:y0 + H, x0:x0 + W] = np.clip(col, 0, 1)
        K.M[0][y0:y0 + H, x0:x0 + W] = np.dstack([nx, ny, a])
        K.used[0][y0:y0 + H, x0:x0 + W] = True

    LONG = [(8 + i * 78, 4, 70, 600) for i in range(8)]
    SHORT = [(8 + i * 78, 612, 70, 190) for i in range(8)]
    for i, r_ in enumerate(LONG):
        feather(*r_, i, False, (.62, .74, .55, .80, .66, .70, .85, .60)[i])
    for i, r_ in enumerate(SHORT):
        feather(*r_, 20 + i, True, (.35, .45, .30, .50, 1.4, 1.2, 1.4, .95)[i])
    PG = (640, 4, 1020, 384)
    K.C[0][4:384, 640:1020] = page[300:680, 300:680] * (.92 + .10 * tfbm(380, 380, 2.4, 7))[..., None]
    cr = blurs(np.abs(tfbm(380, 380, 2.0, 8)), 1.) * 2.2
    K.M[0][4:384, 640:1020] = np.dstack([
        np.clip(-np.gradient(cr, axis=1), -1, 1) * .5 + .5,
        np.clip(np.gradient(cr, axis=0), -1, 1) * .5 + .5,
        np.full((380, 380), .78)
    ])
    K.used[0][4:384, 640:1020] = True
    IK = swatch(
        K, 0, (640, 396, 820, 576), lambda H, W: (
            mixc((.020, .016, .022),
                 (.075, .060, .075), norm01(tfbm(H, W, 2., 3))), tfbm(H, W, 1.6, 4) * .5, .22 + .1 * norm01(
                     tfbm(H, W, 2., 5))))
    IR = swatch(K, 0, (832, 396, 1020, 576), iron)
    RB = swatch(
        K, 0, (640, 588, 820, 768), lambda H, W: (
            mixc((.36, .010, .028),
                 (.62, .030, .060), norm01(tfbm(H, W, 2., 6))), np.sin(np.mgrid[0:H, 0:W][0] * .7) * .3, .42))

    def quill(name, a, d, up, ln, wd, sh, bone, tint=1., bend=.06, cup=.10, k=None, dark=False):
        """one feather: a = root, d = where it points, up = its face"""
        k = (q.integers(4, 8) if dark else q.integers(0, 8)) if k is None else k
        R = (SHORT if sh else LONG)[k]
        d = unit(np.asarray(d, float))
        up = np.asarray(up, float)
        up = unit(up - d * (up @ d))
        x = np.cross(up, d)
        n = 4 if sh else 6
        P = []
        for i in range(n):
            t = i / (n - 1)
            c = a + d * ln * t - up * bend * ln * t * t
            P.append(np.stack([c + x * wd * u + up * (-cup * wd * (u * u)) for u in (-1, 0, 1)]))
        P = np.array(P)
        V = P.reshape(-1, 3)
        f = (gridN(P) * up).sum() < 0
        N = unit(gridN(P) * (-1 if f else 1) * .8 + up * .2).reshape(-1, 3)
        p = K.add(
            name, (V, gridF(n, 3, f), None),
            (V, gridF(n, 3, f), np.stack(np.meshgrid([0, .5, 1.], np.linspace(0, 1, n)), -1).reshape(-1, 2)), 0,
            (R[0], R[1], R[0] + R[2], R[1] + R[3]), 'lace', {bone: np.ones(len(V))},
            tint=np.full(3, tint) * np.array([1, .985, .96]), two=True, aok=.5)
        p.ln0 = N
        p.floor = .35

    # ---- a body of crumpled paper under rows of short feathers
    c = Clay((-.16, -.16, -.42), (.16, .30, .52), .0075)
    c.ell((0, .012, .02), (.086, .092, .190))
    c.ell((0, .030, -.17), (.055, .050, .17), .05)
    c.cone((0, .05, .13), (0, .105, .225), .074, .064, .05)
    c.ell((0, .126, .262), (.060, .064, .078), .03)
    V, F = c.mesh(1.2)
    v, f = coarse(V, F, 420)
    n_, _ = fastnormals(v, f)
    hb = np.clip((v[:, 2] - .12) / .08, 0, 1)
    v2, f2, uv, vm = v, f, None, None
    uv = np.stack([.5 + v[:, 0] * 2.2 + v[:, 1] * .9, .5 + v[:, 2] * 1.1], 1)
    p = K.add(
        'core', (v, f, None), (v, f, np.clip(uv, .02, .98)), 0, PG, 'paper', {'body': 1 - hb, 'head': hb},
        tint=np.where(hb[:, None] > .3, (.12, .10, .11), (.34, .30, .27)))
    surf = lambda x, z: (
        np.interp(z, [-.34, -.2, -.05, .06, .16, .22, .28, .33], [.018, .050, .080, .088, .078, .068, .066, .040]),
        np.interp(z, [-.34, -.2, -.05, .06, .16, .22, .28, .33], [.034, .030, .016, .012, .062, .100, .122, .122]),
        np.interp(z, [-.34, -.2, -.05, .06, .16, .22, .28, .33], [.020, .046, .084, .094, .080, .070, .068, .046]))
    zs = np.concatenate([np.linspace(.300, .165, 6), np.linspace(.125, -.270, 11)])
    for i, z in enumerate(zs):
        rx, cy, ry = surf(0, z)
        m = 7 if z > .14 else 9
        b = 'head' if z > .15 else 'body'
        for k in range(m):
            an = lerp(-2.75, 2.75, (k + .5 * (i % 2) + .25) / m)
            o = A(np.sin(an) * rx, cy + np.cos(an) * ry, z + .012)
            up = unit(A(np.sin(an) * 1.1, np.cos(an), .10))
            ln = (.075 if z > .14 else .125) * q.uniform(.9, 1.15)
            quill(
                f'c{i}_{k}', o + up * .004, A(np.sin(an) * .10, (-.55 if b == 'head' and z < .27 else -.04) + .0,
                                              -1.), up, ln, .022 if z > .14 else .032, True, b,
                q.uniform(.80, 1.05) * (.78 if abs(an) > 1.7 else 1.), .10, .30, None, z > .10 or
                (abs(an) < 1.2 and q.random() < .7))
    # hackles standing off the throat
    for k in range(9):
        an = lerp(1.6, 4.7, k / 8)
        o = A(np.sin(an) * .058, .082 + np.cos(an) * .052, .235)
        quill(
            f'hk{k}', o, A(np.sin(an) * .55,
                           np.cos(an) * .60 - .25, -.62), A(np.sin(an), np.cos(an), .5), .085, .013, True, 'head',
            q.uniform(.6, .85), .12, .1, None, True)
    # tail: seven long pages
    for k in range(7):
        s = (k - 3) / 3.
        quill(
            f't{k}', A(s * .030, .042 - .006 * abs(s) - .0015 * k, -.27), A(s * .46, -.02, -1.), A(s * .12, 1, 0),
            .40 * (1 - .10 * abs(s)), .050, False, 'body', .92 + .06 * (k % 2), .05, .12, k)
    part(
        K, 'rib',
        tubeP(
            catmull([(0, .02, -.30), (.03, -.03, -.42), (-.02, -.05, -.56), (.03, -.10, -.72)], 14),
            np.linspace(.013, .016, 14), 4, flat=.12, up=A(0, 1, 0)), 0, RB, 'silk', one('body'))
    # ---- wings: three ranks of feathers on an arm of wire
    for S, s in (('L', 1), ('R', -1)):
        a = K.bone('w1' + S, (s * .05, .05, .03), 'body')
        b = K.bone('w2' + S, (s * .42, .07, .05), 'w1' + S)
        tipp = A(s * .86, .075, .035)
        m = A(s, 1, 1)
        part(
            K, 'arm1' + S,
            tubeP(
                catmull(
                    [a + A(-s * .01, .01, .06), A(s * .22, .082, .135), b + A(0, .006, .055)], 8),
                np.linspace(.024, .016, 8), 7, flat=.7, up=Y), 0, PG, 'paper', one('w1' + S), (.72, .68, .60), s=2.)
        part(
            K, 'arm2' + S,
            tubeP(
                catmull([b + A(0, .006, .055), A(s * .64, .090, .088), tipp], 8), np.linspace(.017, .006, 8), 7,
                flat=.7, up=Y), 0, PG, 'paper', one('w2' + S), (.72, .68, .60), s=2.)
        part(K, 'jt' + S, ball(b + A(0, .008, .055), .021, 9, 7), 0, IR, 'metal', one('w2' + S))
        for k in range(7):
            t = (k + .5) / 7
            o = A(s * lerp(.10, .42, t), .058 + .004 * (k % 2), lerp(.055, .075, t))
            quill(
                f'se{S}{k}', o, A(s * lerp(.02, .20, t), -.03, -1.), A(0, 1, .03), lerp(.32, .40, t), .040, False,
                'w1' + S, q.uniform(.86, .98), .05, .10)
        for k in range(9):
            t = k / 8
            o = A(s * lerp(.46, .85, t), .066 + .003 * (k % 2) + .0012 * k, lerp(.080, .040, t))
            an = lerp(.26, 1.36, t**1.05)
            quill(
                f'pr{S}{k}', o, A(s * np.sin(an), -.02, -np.cos(an)), A(0, 1, .02),
                lerp(.44, .50, np.sin(t * pi * .8)) * lerp(1, .86, t), lerp(.036, .029, t), False, 'w2' + S,
                q.uniform(.88, 1.), .04, .10, k % 8)
        for j, (ln, z0) in enumerate(((.20, .082), (.135, .096))):
            for k in range(8):
                t = (k + .5 * (j % 2) + .25) / 8
                o = A(s * lerp(.08, .43, t), .074 + .010 * j, z0 + .035 * np.sin(t * pi))
                quill(
                    f'cv{S}{j}{k}', o, A(s * lerp(.05, .22, t), -.05, -1.), A(0, 1, .10), ln, .031, True, 'w1' + S,
                    q.uniform(.86, 1.05), .08, .20, None, j == 1 and q.random() < .8)
            for k in range(8):
                t = (k + .5 * (j % 2) + .25) / 8
                o = A(s * lerp(.44, .80, t), .078 + .010 * j, lerp(z0 + .020, z0 - .030, t))
                an = lerp(.25, 1.15, t)
                quill(
                    f'cw{S}{j}{k}', o, A(s * np.sin(an), -.05, -np.cos(an)), A(0, 1, .10), ln * .95, .027, True,
                    'w2' + S, q.uniform(.86, 1.05), .08, .20, None, j == 1 and q.random() < .8)
    # ---- lacquered beak, a red eye, feet of bent wire
    for u, (y0, y1, h_) in enumerate(((.130, .086, .034), (.108, .070, -.017))):
        P = []
        for t in np.linspace(0, 1, 9):
            z = lerp(.306, .525 if u == 0 else .475, t)
            w = .036 * (1 - t)**.72 + .0012
            yy = lerp(y0, y1, t**1.8) + (.012 * np.sin(t * pi * .8) if u == 0 else -.002 * np.sin(t * pi))
            g = np.linspace(0, pi, 9) if u == 0 else np.linspace(pi, 2 * pi, 9)
            P.append(np.stack(
                [np.cos(g) * w, yy + np.sin(g) * abs(h_) *
                 (1 - t)**.6 * 1., np.full(9, z)], 1))
        P = np.array(P)
        V = P.reshape(-1, 3)
        F = gridF(9, 9)
        nn, _ = vnormals(V, F)
        F = flipF(F) if (nn[:, 1] * (1 if u == 0 else -1)).sum() < 0 else F
        uv = np.stack([np.tile(np.linspace(.05, .95, 9), 9),
                       np.repeat(np.linspace(.05, .95, 9), 9)], 1)
        part(K, f'beak{u}', (V, F, uv), 0, IK, 'porcelain', one('head'), two=True)
    for s in (-1, 1):
        e = A(s * .0545, .140, .294)
        part(
            K, f'eye{s}', dome(e, (s, .12, .28), .0165, .0110, 12, 3), 0, PG, 'plain', one('head'), (1.2, .012, .03),
            glow=5., uv=np.full((len(dome(e, (s, .12, .28), .0165, .0110, 12, 3)[0]), 2), .5))
        x, y_, d = frame(A(s, .12, .28), (0, 1, 0))
        part(
            K, f'er{s}',
            tubeP(
                np.vstack([ring(e, x * .0190, y_ * .0190, 14)] + [ring(e, x * .0190, y_ * .0190, 14)[:1]]), .0050, 6,
                up=A(s, 0, 0), caps=False), 0, PG, 'paper', one('head'), (.50, .44, .36), s=2.)
        for b_, (x0) in enumerate((.034, )):
            hip = A(s * x0, -.070, -.02)
            an = A(s * .046, -.135, -.090)
            part(
                K, f'leg{s}', tubeP([hip, (hip + an) / 2 + (0, .004, -.008), an], [.0085, .0065, .0060], 5), 0, IR,
                'metal', one('body'))
            for k in range(4):
                g = (-.6 + .6 * k) if k < 3 else pi
                d = A(np.sin(g) * .8, -.35, np.cos(g))
                part(
                    K, f'tl{s}{k}',
                    tubeP(
                        catmull([
                            an, an + d * .036 + (0, .006, 0), an + d * .060 + (0, -.012, 0), an + d * .060 +
                            (0, -.034, -.006)
                        ], 7), [.0062, .0060, .0056, .0050, .0040, .0025, .0005], 5), 0, IR, 'metal', one('body'))
    finish(K, dict(h=.5), rays=32, dist=.12)
    print('raven', round(time.time() - t0, 1))
    return K

if __name__ == '__main__':
    build()
