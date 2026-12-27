from foekit import *

# Mother Hush: moth, widow, conductor. she keeps every voice she has put to bed
def wingart(W, H):
    S = 2
    D = lambda f: drawn(W, H, f, S)

    def fore(g):
        g.move_to(14, 440)
        g.curve_to(60, 290, 200, 50, 452, 8)
        g.curve_to(534, 2, 560, 40, 548, 116)
        g.curve_to(536, 206, 528, 306, 476, 408)
        g.curve_to(424, 506, 300, 600, 180, 566)
        g.curve_to(108, 544, 44, 502, 14, 440)
        g.close_path()

    def hind(g):
        g.move_to(596, 258)
        g.curve_to(700, 112, 856, 70, 958, 126)
        g.curve_to(1018, 168, 1020, 274, 992, 366)
        g.curve_to(962, 452, 902, 502, 882, 542)
        g.curve_to(894, 612, 906, 700, 872, 780)
        g.curve_to(848, 700, 818, 622, 790, 562)
        g.curve_to(700, 502, 626, 380, 596, 258)
        g.close_path()

    body = D(lambda g: (fore(g), g.fill(), hind(g), g.fill()))
    d = cv2.distanceTransform((body > .5).astype(np.uint8), cv2.DIST_L2, 5)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    F = x < 575
    rx, ry = np.where(F, 14, 596), np.where(F, 440, 258)
    an = np.arctan2(ry - y, x - rx)
    rr = np.hypot(x - rx, y - ry) / np.where(F, 650., 570.)
    n = tfbm(H, W, 2.2, 81)
    n2 = tfbm(H, W, 1., 82)
    fan = np.sin(an * 70 + n * 1.5) * .5 + .5
    col = mixc((.15, .105, .165), (.47, .40, .50), np.clip(.30 + .28 * n + .45 * rr + .12 * (fan - .5), 0, 1))
    for r0, w, c, k, m in ((.60, .050, (.80, .73, .80), .70, 9), (.44, .022, (.09, .05, .10), .7, 11),
                           (.80, .030, (.55, .075, .14), .75, 13), (.90, .018, (.86, .80, .84), .55, 17)):
        col = mixc(col, c, np.exp(-((rr - r0 - .022 * np.sin(an * m)) / w)**2) * k)
    col = mixc(col, (.045, .025, .055), np.exp(-(d / 15)**2) * .9)
    col = mixc(col, (.10, .06, .12),
               np.exp(-(rr / .20)**2) * .75)

    def lead(g):
        for (x0, y0, L_, A_) in ((14, 440, 660, np.linspace(-.20, 1.38, 12)), (596, 258, 570, np.linspace(-1.36, .54,
                                                                                                          12))):
            for a in A_:
                brush(
                    g, [(x0, y0), (x0 + np.cos(a) * L_ * .35, y0 - np.sin(a) * L_ * .35 - 6 * np.sin(a * 4)),
                        (x0 + np.cos(a) * L_ * .7, y0 - np.sin(a) * L_ * .7),
                        (x0 + np.cos(a * 1.02) * L_ * 1.1, y0 - np.sin(a * 1.02) * L_ * 1.1)], [5., 3.4, 2.6, 1.6], 30)
            for r_ in (.26, .38, .50, .62, .73, .83, .92):  # pointed arches between the veins
                for i in range(len(A_) - 1):
                    a0, a1 = A_[i], A_[i + 1]
                    am = (a0 + a1) / 2
                    brush(
                        g, [(x0 + np.cos(a0) * L_ * r_, y0 - np.sin(a0) * L_ * r_),
                            (
                                x0 + np.cos(a0 * .75 + am * .25) * L_ *
                                (r_ + .035), y0 - np.sin(a0 * .75 + am * .25) * L_ * (r_ + .035)),
                            (x0 + np.cos(am) * L_ * (r_ + .058), y0 - np.sin(am) * L_ * (r_ + .058)),
                            (
                                x0 + np.cos(a1 * .75 + am * .25) * L_ *
                                (r_ + .035), y0 - np.sin(a1 * .75 + am * .25) * L_ * (r_ + .035)),
                            (x0 + np.cos(a1) * L_ * r_, y0 - np.sin(a1) * L_ * r_)], [2.0], 14)

    ld = D(lead)
    for cx, cy, r_, rot in ((356, 190, 86, 0.), (866, 296, 80, .2), (224, 372, 34, .4), (770, 220, 28, .1)):
        q = np.hypot(x - cx, y - cy) / r_
        th = np.arctan2(y - cy, x - cx)
        m = smooth(1.02, .98, q)
        big = r_ > 50
        rose = D(lambda g: at(g, cx, cy, r_ * .99, rot, 1, mo.rosewindow, 1., 12 if big else 8, .045 if big else .07))
        pane = np.sin(th * 6 + np.floor(q * 4) * 1.3) * .5 + .5
        c2 = mixc((.34, .012, .05), (.93, .12, .12),
                  np.clip(1.15 - q, 0, 1) * (.55 + .45 * pane))
        c2 = mixc(c2, (.22, .10, .42),
                  smooth(.62, .70, q) * (.5 + .5 * pane) * .75)
        c2 = mixc(c2, (.96, .84, .62),
                  np.exp(-((q - .46) / .09)**2) * .85)
        c2 = mixc(c2, (.008, .004, .012), smooth(.30, .24, q))
        c2 = mixc(
            c2, (1., .97, .95),
            smooth(.09, .06,
                   np.hypot(x - cx + r_ * .09, y - cy + r_ * .09) / r_) * (1 if big else .6))
        c2 = mixc(c2, (.015, .008, .018), rose * .92 * (q > .29))
        col = mixc(col, c2, m)
        ld = ld * (1 - m * (q < .96))
        col = mixc(col, (.80, .72, .78),
                   np.exp(-((q - 1.10) / .045)**2) * .55)
    col = mixc(col, (.030, .016, .036), ld * .88)
    col = col * (1 + .08 * n2)[..., None]
    fr = np.sin(an * 170 + n * 2) * .5 + .5
    al = body * np.clip((d - 2 - 5 * fr * (1 - np.clip(d / 10, 0, 1))) / 2 + .5, 0, 1)
    h = blurs(ld, 1.) * 1.2
    c3, _ = spread(np.clip(col, 0, 1).astype(np.float32), body > .5, 14)
    return c3, np.dstack(
        [np.clip(-np.gradient(h, axis=1), -1, 1) * .5 + .5,
         np.clip(np.gradient(h, axis=0), -1, 1) * .5 + .5, al])

def build():
    K = Kit('hush', 1024, 2, base=(.06, .05, .065))
    h = 3.05
    lift = .9
    Yy = lambda q: q * h + lift
    n = 10
    q = np.random.default_rng(4)
    t0 = time.time()
    b = K.bone
    b('root', (0, 0, 0))
    b('hips', (0, Yy(.96), 0), 'root')
    b('chest', (0, Yy(1.22), .01), 'hips')
    b('neck', (0, Yy(1.42), .03), 'chest')
    b('head', (0, Yy(1.50), .05), 'neck')
    robechains(K, 'r', n, Yy(1.02), .25, (.16 * h, .46 * h), 'hips')
    RW = robew('r', n, Yy(1.02), .25, 'hips', heights([(Yy(.98), 'hips'), (Yy(1.24), 'chest')]))
    VW = heights([(Yy(.6), 'chest'), (Yy(1.36), 'chest'), (Yy(1.48), 'head')])
    C_, H_ = one('chest'), one('head')
    c3, m3 = wingart(1024, 790)
    K.C[1][0:790] = c3
    K.M[1][0:790] = m3
    K.used[1][0:790] = True
    WG = (0, 0, 1024, 790)
    IR = swatch(K, 1, (2, 800, 102, 900), iron)
    BR = swatch(K, 1, (2, 908, 102, 1008), brass)
    PO = swatch(
        K, 1, (110, 800, 210, 900), lambda H, W: (
            mixc((.84, .80, .80), (.96, .93, .92), norm01(tfbm(H, W, 2., 3))), np.zeros(
                (H, W)), .20 + .1 * norm01(tfbm(H, W, 1.6, 4))))
    SI = swatch(K, 1, (110, 908, 210, 1008), silver)
    BK = swatch(
        K, 1, (218, 908, 268, 1008), lambda H, W:
        (mixc((.020, .014, .024), (.075, .060, .085), norm01(tfbm(H, W, 2., 3))), np.zeros((H, W)), .6))
    WX = swatch(
        K, 1, (276, 908, 376, 1008), lambda H, W: (
            mixc((.62, .50, .34),
                 (.95, .90, .76), norm01(tfbm(H, W, 1.8, 6))), np.sin(np.mgrid[0:H, 0:W][1] * .5) * 1., .34))
    LC = lacestrip(K, 1, (384, 908, 1016, 1020), 9, .55)

    def fur(H, W):
        im = np.zeros((H * 3, W * 3, 2), np.uint8)
        r = np.random.default_rng(7)
        for i in range(230):
            u = np.clip(r.normal(.5, .19), .03, .97)
            l = r.uniform(.55, .97) * (1 - .5 * abs(u - .5) * 2)
            t = np.linspace(0, 1, 9)
            X = (u + (u - .5) * .35 * t + r.normal(0, .05) * t * t) * W * 3
            Y2 = t * l * H * 3
            g = int(r.uniform(90, 255))
            cv2.polylines(
                im, [np.round(np.stack([X, Y2], 1) * 16).astype(np.int32)], False, (g, 255), r.integers(1, 4),
                cv2.LINE_AA, 4)
        f = cv2.resize(im.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)
        y = np.linspace(0, 1, H)[:, None]
        a = np.clip(f[..., 1] * 1.6 + np.clip(1 - y * 2.6, 0, 1) * (np.abs(np.linspace(-1, 1, W))[None] < .7), 0, 1)
        g = np.where(f[..., 1] > .05, f[..., 0] / np.maximum(f[..., 1], .05), .5)
        return mixc((.17, .13, .18), (.80, .73, .78), np.clip(g * .65 + y * .45 - .15, 0, 1)), g * 1.2, a

    FU = swatch(K, 1, (218, 800, 376, 900), fur)

    # ---- the gown: black watered silk, the score of a lullaby running round its hem
    def bell(v, a):
        bb = .5 - .5 * np.cos(a)
        r = lerp(.128, .42 + .24 * bb, 1 - (1 - v)**1.6) * h
        y = Yy(1.045) - (Yy(1.045) - .16) * v
        return np.stack([np.sin(a) * r * 1.02,
                         np.full_like(a, y), np.cos(a) * r - .10 * h * bb * v], 1)

    f = Field((-2.3, -.10, -2.9), (2.3, 4.4, 2.0), .068)
    y_ = f.G[:, 1]
    v = np.clip((Yy(1.045) - y_) / (Yy(1.045) - .16), 0, 1)
    a = np.arctan2(f.G[:, 0] / 1.02, f.G[:, 2] + .10 * v)
    bb = .5 - .5 * np.cos(a)
    R = lerp(.128, .42 + .24 * bb, 1 - (1 - v)**1.6) * h
    r = np.hypot(f.G[:, 0] / 1.02, f.G[:, 2] + .10 * h * bb * v)
    f.d = ((r - R + .05) * .80).astype(np.float32)
    f.floor(.10)
    Y_, a = robe(
        bell, 60, 300, (1.06, 1.20, 1.34, 1.45), 16, .085, f, seed=33, frames=100, skin=.02, self_r=.02, grav=-9.,
        be=2e-6, far=((3, 4e-6), (6, 1.2e-5)), jag=lambda a: .03 + .07 * np.abs(np.sin(a * 4.5 + .3)))
    lo, N, Y2, rr, cc = lowgrid(Y_, 24, 141)
    u = np.append(a, 2 * pi)[cc] / (2 * pi)

    def gown(c):
        d = cloth(c, (.034, .027, .042), (.125, .102, .145), 43, 1.)
        wm = np.sin(c.v * c.H * .30 + tfbm(c.H, c.W, 2.6, 44) * 4 + c.u * 8) * .5 + .5
        g = 4.6
        Hh = c.H

        def ink(z):
            for kk in range(5):
                brush(z, [(-5, Hh * .765 + kk * g), (c.W + 5, Hh * .765 + kk * g)], [1.1])
            for kk in (-2, 6):
                brush(z, [(-5, Hh * .765 + kk * g), (c.W + 5, Hh * .765 + kk * g)], [1.8])
            at(z, 16, Hh * .765 + 3 * g, g * 1.05, 0, 1, mo.clef)
            x = 36
            r = np.random.default_rng(11)
            while x < c.W:
                p_ = r.integers(0, 9)
                at(z, x, Hh * .765 + p_ * g * .5, g * .60, 0, 1, mo.note, int(r.integers(0, 4)), bool(p_ > 3))
                x += r.uniform(16, 27)
            for j, x in enumerate(np.arange(20, c.W + 30, 64)):
                at(z, x, Hh * .915, 20, j, 1, mo.rosehead, j)
                mo.vine(z, [(x + 18, Hh * .93), (x + 32, Hh * .895), (x + 46, Hh * .93)], 2.4, 1., 1.2, j, 13, 15)
            for j, (x, yy) in enumerate(
                ((60, .60), (180, .52), (310, .62), (430, .50), (120, .30), (370, .34), (250, .40))):
                at(z, x, Hh * yy, 17 - 3 * (j > 3), .4 * np.sin(j * 2), 1, mo.moth)

        m = drawn(c.W, c.H, ink, 2)
        col = mixc(d['col'], (.105, .080, .120), wm * .5)
        col = mixc(col, (.52, .47, .56), m * .85)
        du = np.clip((c.v - .86) / .14 + .2 * tfbm(c.H, c.W, 2., 45), 0, 1)
        col = mixc(col, (.26, .22, .25), du * .5)
        return dict(col=col, rough=d['rough'] - .22 * wm - .2 * m, h=d['h'] * 3 + m * 1.2e-3)

    gp(
        K, 'gown', lo, 0, (2, 2, 546, 602), 'cloth', RW, u=1 - np.abs(2 * ((u * 2) % 1) - 1), paint=gown, two=True,
        n_=N, closed=True, ctr=(0, 1.8, -.3))
    hemlace(K, 'glace', Y2, N, cc, u * 8, 1, LC, RW, .24, (.16, .13, .18))
    # ---- bodice and the long throat
    P = []
    a2 = np.linspace(0, 2 * pi, 37)
    for y, rx, rz, z in ((1.050, .128, .104, 0), (1.085, .122, .100, 0), (1.13, .132, .106, .004),
                         (1.18, .142, .114, .008), (1.23, .150, .117, .010), (1.275, .154, .107, .008),
                         (1.310, .128, .086, .008), (1.335, .086, .066, .012), (1.36, .058, .054, .020),
                         (1.40, .050, .050, .026), (1.45, .048, .050, .028)):
        P.append(np.stack([np.sin(a2) * rx * h, np.full(37, Yy(y)), np.cos(a2) * rz * h + z * h], 1))

    def bod(c):
        d = cloth(c, (.032, .026, .040), (.105, .088, .125), 47)
        x = np.minimum(c.u, 1 - c.u) * c.W
        s_ = (x * c.W > 0) * np.exp(-(((x % 14) - 7) / 1.3)**2)
        col = mixc(d['col'], (.20, .17, .23), s_ * .5)
        b_ = np.sqrt(np.clip(1 - (x / 5.)**2 - (((c.v * c.H) % 17 - 8.5) / 5.)**2, 0, 1)) * (c.v > .15)
        col = mixc(col, (.80, .74, .76), b_ > .05)
        return dict(col=col, rough=np.where(b_ > .05, .2, d['rough']), h=d['h'] * 3 + b_ * .012 + s_ * .002)

    P = np.array(P)[::-1]
    gp(
        K, 'bodice', P, 0, (556, 2, 780, 222), 'cloth',
        heights([(Yy(.98), 'hips'), (Yy(1.2), 'chest'), (Yy(1.42), 'neck'), (Yy(1.52), 'head')]), paint=bod,
        closed=True, ctr=(0, Yy(1.2), 0))
    # ---- veil
    g = Field((-1.5, 2.2, -1.7), (1.5, 6.6, 1.2), .052)
    hc = A(0, Yy(1.60), -.012)
    g.ell(hc, (.118 * h / 1.12, .150 * h / 1.12, .142 * h / 1.12))
    g.cone((0, Yy(1.36), .0), (0, Yy(1.55), 0), .062 * h, .080 * h, .08)
    g.cone((-.150 * h, Yy(1.275), 0), (.150 * h, Yy(1.275), 0), .072 * h, .072 * h, .14)
    g.ell((0, Yy(1.18), 0), (.165 * h, .155 * h, .135 * h), .14)
    for s in (-1, 1):
        g.cone((s * .150 * h, Yy(1.275), 0), (s * .235 * h, Yy(1.05), .03 * h), .072 * h, .078 * h, .08)
    v = np.clip((Yy(1.045) - g.G[:, 1]) / (Yy(1.045) - .16), 0, 1)
    g.join(
        np.where(
            g.G[:, 1] < Yy(1.045),
            (np.hypot(g.G[:, 0], g.G[:, 2] + .1 * v) - lerp(.128, .52, 1 - (1 - v)**1.6) * h) * .8, 9.), .05)

    def hood(v, a):
        z = lambda y: np.interp(v, [0, .05, .12, .20, .30, .38, .47, .60, .78, 1.], y)
        op = z([.02, .55, .84, .96, .98, .92, .94, 1.05, 1.20, 1.45])
        aa = op + (2 * pi - 2 * op) * a / (2 * pi)
        r = z([.010, .070, .114, .134, .138, .136, .190, .262, .305, .350]) * h
        rz = z([.010, .080, .136, .154, .152, .136, .160, .215, .280, .360]) * h
        y = Yy(z([1.752, 1.744, 1.695, 1.61, 1.51, 1.42, 1.330, 1.16, .88, .46]))
        zc = z([.0, .006, .010, .012, .010, .0, -.012, -.02, -.05, -.12]) * h / 1.12
        return np.stack([np.sin(aa) * r, np.full_like(a, y), zc + np.cos(aa) * rz], 1)

    V_, a = robe(
        hood, 70, 250, (1.0, 1.0, 1.02, 1.18, 1.34, 1.4), 15, .045, g, seed=5, frames=90, closed=False, pinrows=16,
        skin=.045, self_r=.018, grav=-9., be=2e-6, far=((3, 4e-6), (6, 1.2e-5)),
        jag=lambda a: .06 + .14 * np.abs(np.sin(a * 3.7)))
    lv, Nv, V2, _, cv_ = lowgrid(V_, 30, 72, False)

    def veil(c):
        d = cloth(c, (.036, .028, .044), (.135, .112, .155), 51, 1.)
        m = drawn(
            c.W, c.H, lambda z: [
                at(z, (i + .5 * (j % 2)) * 64, j * 58, 15, .3 * np.sin(i * 3 + j), 1, mo.moth)
                if (i + j) % 3 == 0 else at(z, (i + .5 * (j % 2)) * 64, j * 58, 9, 0, 1, mo.rosehead, j % 5)
                for i in range(-1, 9) for j in range(0, 12)
            ], 2)
        col = mixc(d['col'], (.24, .20, .27), m * .75)
        return dict(col=col, rough=d['rough'] - .2 * m, h=d['h'] * 3 + m * 9e-4)

    gp(
        K, 'veil', lv, 0, (2, 612, 406, 1016), 'cloth', VW, u=1 - np.abs(np.linspace(-1, 1, 72)), paint=veil, two=True,
        n_=Nv, ctr=(0, Yy(1.2), .05))
    hemlace(K, 'vlace', V2, Nv, cv_, np.linspace(0, 8, len(cv_)), 1, LC, VW, .26, (.20, .165, .225))
    for s, j in ((1, -1), (-1, 0)):
        e = V2[3:, j]
        d = unit(V2[3:, j] - V2[3:, j - 3 if j else 3])
        i = np.round(np.linspace(0,
                                 len(e) - 1, 34)).astype(int)
        P = np.stack([e[i] - d[i] * .03, e[i] + d[i] * .05, e[i] + d[i] * .12])
        L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e[i], axis=0), axis=1))]) / .72
        trim(K, f'edge{s}', P, np.stack([gridN(V2)[3:, j][i]] * 3), L_, 1, LC, VW, (.23, .19, .255))

    # ---- the face that hushes: lids heavy, mouth sewn with gold
    def carve(V):
        V = V.copy()
        x, y = V[:, 0], V[:, 1]
        ax = np.abs(x)
        V[:, 1] += .0045 * np.exp(-((ax - .024) / .020)**2 - ((y - .026) / .012)**2) * np.exp(-((ax - .012) / .016)**2)
        return V

    def face(c):
        x, y, z = facelines(c, p.loc)
        d = porcelain(
            c, (.935, .905, .90), 57, .8, gold=1, grime=.9,
            keep=1 - np.exp(-((x / .032)**2 + ((y + .068) / .018)**2)**2))
        col, r, hh = d['col'], d['rough'], d['h']
        ax = np.abs(x)
        ex = ax - EYE[0]
        col = mixc(col, (.24, .13, .24), .75 * np.exp(-((ex / .029)**2 + ((y - .001) / .020)**2)))
        col = mixc(
            col, (.030, .016, .034),
            np.exp(-((y - .0092 + .3 * np.maximum(ex - .010, 0)) / .0018)**2) * (np.abs(ex) < .022) * .95)
        w_ = np.arctan2(y - .012, ex + .006)
        rr_ = np.hypot(ex + .006, y - .012)
        for kk in range(5):
            t = .35 + .38 * kk
            l = .034 + .010 * np.sin(kk * 1.4 + .6)
            hh = hh
            col = mixc(
                col, (.10, .05, .12),
                np.exp(-((w_ - t - .12 * np.sin(rr_ * 90)) * rr_ / .0010)**2) * (rr_ > .020) * (rr_ < l + .016) *
                .8)  # a moth painted over each eye
        for kk in range(4):
            col = mixc(
                col, (.10, .05, .12),
                np.exp(-((np.hypot(ax - .030 - .012 * kk, y - .048 + .007 * kk) - .0032 + .0004 * kk) / .0008)**2) *
                .75)
        br = np.exp(-((y - .0265 - .12 * (.034 - ax)) / .0013)**2) * (ax > .014) * (ax < .052)
        col = mixc(col, (.10, .06, .10), br * .8)
        lp = np.exp(-((x / .0165)**2 + ((y + .0692) / .0072)**2)**2)
        col = mixc(col, (.22, .030, .085), lp * .9)
        r = np.where(lp > .5, .2, r)
        col = mixc(col, (.02, .008, .016),
                   np.exp(-((y + .0692) / .0009)**2) * (ax < .0185) * .95)
        for kk in range(8):
            xs = -.0158 + .0045 * kk
            s_ = np.exp(-((x - xs - (.13 if kk % 2 else -.13) *
                           (y + .0692) * 2) / .00075)**2) * (np.abs(y + .0692) < .0085)
            col = mixc(col, (.90, .66, .24), s_ * .98)
            r = np.where(s_ > .4, .22, r)
            hh = hh + s_ * .004
        return dict(col=col, rough=r, h=hh)

    p = mask(
        K, 'mask', (0, Yy(1.505) + .103 * h / 1.12 * 1.0, .068), (0, -.10, 1), (0, 1, 0), 3.52, 0, (790, 2, 1020, 262),
        H_, face, 1900, back=.016, carve=carve)
    hollow(K, 'eye', p.loc, 'head', 1, WX, .0185, 1.9, (.62, .30, 1.), .010)
    V, F, uv = ball(A(0, Yy(1.60), -.03), .128 * h / 1.12, 14, 10, (.86, 1.12, .98))
    part(K, 'dark', (V, F, uv), 1, BK, 'cloth', H_, (.4, .35, .45))
    # ---- crown of tapers on a ring of thorns
    c = A(0, Yy(1.66), .02 * h)
    flames = []
    ring_ = lambda a, r=.128, y=0.: c + A(np.sin(a) * r * h, y,
                                          np.cos(a) * r * h - .03 * h)
    limb(K, 'cr', ring_(-2.6), ring_(2.6), .03, .03, 1, IR, H_, 0, 5, 2, core=False)
    for j in range(3):
        a = np.linspace(-2.65, 2.65, 56)
        part(
            K, f'th{j}',
            tubeP(
                np.array([ring_(t, .128 + .007 * np.cos(t * 9 + j * 2.1), .030 * np.sin(t * 9 + j * 2.1)) for t in a]),
                .0165, 5), 1, IR, 'metal', H_, s=2.)
    for j in range(38):
        t = q.uniform(-2.6, 2.6)
        o = ring_(t, .133)
        d = unit(A(np.sin(t) * q.uniform(.4, 1), q.uniform(-.6, 1),
                   np.cos(t) * q.uniform(.4, 1)))
        part(
            K, f'tn{j}', tubeP([o, o + d * .045, o + d * q.uniform(.08, .14)], [.012, .008, .0008], 4), 1, IR, 'metal',
            H_)
    for i in range(11):
        a = -2.2 + i * .44
        o = ring_(a, .125, .02)
        l = .24 + .18 * np.cos(a)
        part(
            K, f'cup{i}',
            lathe([(.0, -.03), (.020, -.02), (.030, .0), (.064, .016), (.072, .030), (.060, .036), (.036, .030),
                   (.0, .030)], 10, c=o), 1, BR, 'metal', H_)
        prof = [(.036, .026), (.034, .05), (.030, .10), (.031, l * .6), (.029, l - .02), (.024, l), (.012, l - .010),
                (.0, l - .012)]
        P = lathe(prof, 9, c=o, flute=lambda t: 1 + .10 * np.sin(t * 3 + i))
        gl = np.interp(np.repeat([p_[1] for p_ in prof], 10), [0, l * .4, l], [.05, .35, 1.9])
        part(K, f'tp{i}', P, 1, WX, 'wax', H_, glow=gl)
        for j in range(3):
            t = q.uniform(0, 6.28)
            ll = q.uniform(.05, l * .6)
            part(
                K, f'dr{i}{j}',
                tubeP([
                    o + A(np.cos(t) * .030, l - .012,
                          np.sin(t) * .030), o + A(np.cos(t) * .034, l - ll * .5,
                                                   np.sin(t) * .034), o + A(np.cos(t) * .035, l - ll,
                                                                            np.sin(t) * .035)
                ], [.008, .008, .013], 5), 1, WX, 'wax', H_, glow=.5)
        flames.append([*np.round(o + A(0, l + .08, 0), 3).tolist(), .24, 0])
    # ---- antennae like ferns
    for s in (-1, 1):
        P = catmull([
            c + (s * .045 * h, .02, .085 * h), c + (s * .12 * h, .20 * h, .15 * h), c +
            (s * .27 * h, .345 * h, .12 * h), c + (s * .42 * h, .345 * h, .03 * h), c +
            (s * .475 * h, .27 * h, -.03 * h)
        ], 26)
        part(K, f'an{s}', tubeP(P, np.linspace(.030, .006, 26), 6), 1, BK, 'silk', H_, (3., 2.6, 3.4))
        T = unit(np.gradient(P, axis=0))
        B_ = Bouquet()
        for i in range(2, 26):
            for z in (-1, 1):
                o = unit(np.cross(T[i], A(0, .2, 1.))) * z
                l = .40 * np.sin(pi * (i / 26)**.8) + .04
                d = unit(o + T[i] * .55)
                w = T[i] * .016
                e = P[i] + d * l * .55 - A(0, .02, 0)
                B_.add([P[i] - w, P[i] + w, e + w * .8, e - w * .8, P[i] + d * l - A(0, .07 * l, 0) + T[i] * l * .18],
                       [(0, 1, 2, 3), (3, 2, 4)], np.array([(.2, .2), (.8, .2), (.8, .6), (.2, .6), (.5, .9)]))
        B_.put(K, f'ab{s}', 1, BK, 'silk', H_, (3.4, 2.9, 3.8), floor=.5)
    # ---- a mantle of moth-down
    B_ = Bouquet()
    for row in range(5):
        m = 26 + row * 5
        t = row / 4
        for i in range(m):
            a = (i + .5 * (row % 2)) * 2 * pi / m + q.normal(0, .05)
            r = (.092 + .150 * t) * h * q.uniform(.96, 1.04)
            y = Yy(1.402 - .150 * t + .012 * np.sin(a * 3))
            o = A(np.sin(a) * r * 1.05, y,
                  np.cos(a) * r * .84 - .012 * h)
            d = unit(A(np.sin(a) * (.75 - .15 * t), -.62 - .45 * t,
                       np.cos(a) * (.75 - .15 * t)) + q.normal(0, .10, 3))
            up = unit(A(np.sin(a), .95, np.cos(a)))
            l = q.uniform(.40, .58) * (1. + .25 * t)
            w = q.uniform(.15, .21)
            up = unit(up - d * (up @ d))
            x = np.cross(up, d)
            V = []
            U = []
            for v_ in (0, .4, .75, 1.):
                V += [
                    o + d * l * v_ + x * w * u_ + up * (.07 * np.sin(v_ * pi * .8) - .10 * v_ * v_ - .03 * abs(u_))
                    for u_ in (-1, 0, 1)
                ]
                U += [(u_ * .48 + .5, v_) for u_ in (-1, 0, 1)]
            B_.add(
                V, [(j * 3 + k_, j * 3 + k_ + 1, j * 3 + k_ + 4, j * 3 + k_ + 3) for j in range(3) for k_ in range(2)],
                U, q.uniform(.60, 1.12))
    B_.put(K, 'down', 1, FU, 'lace', C_, (1., .96, 1.02), floor=.35)
    V, F, uv = dome(A(0, Yy(1.345), .115 * h), (0, .35, 1), .085, .050, 18, 4, 1.25)
    part(K, 'gem', (V, F, uv), 1, PO, 'porcelain', C_, (.45, .06, .80), glow=.5)
    x, y, _ = frame(A(0, .35, 1), (0, 1, 0))
    part(
        K, 'gemr',
        tubeP(
            np.vstack([ring(A(0, Yy(1.345), .115 * h), x * .098, y * .122, 24)] +
                      [ring(A(0, Yy(1.345), .115 * h), x * .098, y * .122, 24)[:1]]), .016, 7, caps=False,
            up=A(0, .35, 1)), 1, BR, 'metal', C_)
    # ---- wings
    for s, S in ((1, 'L'), (-1, 'R')):
        for nm, (ox, oy, oz), (rx, ry), (u0, v0, u1, v1), sc, k_ in (('wf', (.30, Yy(1.27), -.40), (.014, .557),
                                                                      (0., 0., .552, .765), 12.6, 0),
                                                                     ('wh', (.26, Yy(1.17), -.44), (.582, .327),
                                                                      (.545, .080, 1., 1.), 10.8, 1)):
            o = b(nm + S, (s * ox, oy, oz), 'chest')
            n_ = m_ = 18
            uu = np.linspace(u0, u1, m_)[None].repeat(n_, 0)
            vv = np.linspace(v0, v1, n_)[:, None].repeat(m_, 1)
            X = (uu - rx) * sc
            Z = -(vv - ry) * sc * 790 / 1024
            an_ = np.arctan2(Z, X)
            P = np.stack([
                o[0] + s * X, o[1] + Z, o[2] - .018 * X**2 - .10 * k_ + .11 * np.sin(X * 1.0 + k_) +
                .030 * np.sin(an_ * 24) * np.clip(np.hypot(X, Z) / 3, 0, 1)
            ], -1)
            gp(
                K, nm + S, P, 1, WG, 'wing', one(nm + S), u=np.linspace(u0, u1, m_), v=np.linspace(v0, v1, n_),
                two=True, aok=0, flip=gridN(P)[..., 2].mean() < 0)
        P = catmull([A(s * .24, Yy(1.27), -.34),
                     A(s * 1.8,
                       Yy(1.27) + 1.9, -.40),
                     A(s * 4.3,
                       Yy(1.27) + 4.4, -.72)], 12)
    # ---- sleeves and hands
    for S, s in (('L', 1), ('R', -1)):
        sh = b('arm' + S, (s * .150 * h, Yy(1.285), .0), 'chest')
        el = b('fore' + S, (s * .235 * h, Yy(1.05), .03 * h), 'arm' + S)
        wr = b('hand' + S, (s * .225 * h, Yy(.93), .24 * h), 'fore' + S)
        d = unit(A(0, -.35, 1))
        b('fing' + S, wr + (0, 0, .03 * h) + d * .24, 'hand' + S)
        if s > 0:
            pth = catmull([sh + (-.03 * h, .035 * h, 0),
                           lerp(sh, el, .45), el,
                           lerp(el, wr, .5), wr + (0, -.01, .12)], 30)
            T = unit(np.gradient(pth, axis=0))

            def slv(v, a):
                i = v * 29
                j = int(min(i, 28))
                c_ = lerp(pth[j], pth[j + 1], i - j)
                t = unit(lerp(T[j], T[j + 1], i - j))
                x, y, _ = frame(t, (0, .3, 1.))
                r = np.interp(v, [0, .12, .4, .62, 1.], [.066, .076, .064, .078, .165]) * h
                o = np.outer(np.cos(a), x) * r + np.outer(np.sin(a), y) * r
                o[:, 1] = np.where(
                    o[:, 1] > 0, o[:, 1] * np.interp(v, [.5, 1], [1, .35]), o[:, 1] * np.interp(v, [.5, 1], [1, 1.9]))
                return c_ + o

            af = Field((-.1, 2.6, -.7), (1.45, 5.4, 1.4), .042)
            af.cone(sh, el, .150, .118, .03)
            af.cone(el, wr, .118, .080, .03)
            Q, aa = robe(
                slv, 36, 150, (1.1, 1.08, 1.2, 1.35), 9, .024, af, seed=2, frames=60, pinrows=2, skin=.016, grav=-9.,
                self_r=.014, be=2e-6, far=((3, 4e-6), (6, 1.2e-5)))
            lg = lowgrid(Q, 14, 37)
            sl = (lg[0], lg[1], lg[2], lg[4], aa)
        lq, Nq, Q2, cq, aa = sl
        mm = M_ if s < 0 else 1.

        def wt(V, sh=sh, el=el, wr=wr, S=S):
            t = (V - el) @ unit(wr - el) / np.linalg.norm(wr - el)
            z = np.clip(.5 + t * 3, 0, 1)
            c_ = np.clip(1 - ((V - sh) @ unit(el - sh) + .05) / .25, 0, 1) * .6 * (z < .5)
            return {'arm' + S: (1 - z) * (1 - c_), 'fore' + S: z, 'chest': c_ * (1 - z)}

        gp(
            K, 'sleeve' + S, lq * mm, 0, (556, 232, 780, 502), 'cloth', wt,
            paint=(lambda c: cloth(c, (.034, .027, .042), (.125, .102, .145), 53)) if s > 0 else None, two=True,
            n_=Nq * mm * (1 if s > 0 else -1), closed=True)
        hemlace(
            K, 'slace' + S, Q2 * mm, Nq * mm, cq,
            np.append(aa, 2 * pi)[cq] / (2 * pi) * 4, 1, LC, wt, .17, (.20, .165, .225))
        hand(
            K, 'hd' + S, wr + (0, 0, .03 * h), d, (0, 1, 0), s, .36 * h, 'hand' + S, 'fing' + S, 1, PO, SI, (1, 1, 1),
            .0112 * h / 1.12, .36, .22, palm=.045 * h / 1.12)
    w = K.B['handR'][0]
    part(
        K, 'baton',
        tubeP([
            w + A(0, -.10, -.02), w + A(0, -.075, .05), w + A(0, -.05, .13), w + A(0, -.02, .20), w + A(0, .12, .60),
            w + A(0, .55, 1.95)
        ], [.020, .055, .058, .030, .026, .004], 9), 1, PO, 'porcelain', one('handR'), (1, .97, .94))
    part(K, 'batr', ball(w + A(0, -.02, .20), .040, 9, 7), 1, BR, 'metal', one('handR'))
    finish(K, dict(h=6.4, flames=flames, face=[0, float(Yy(1.505) + .28), .42]), rays=36, dist=.9)
    print('hush', round(time.time() - t0, 1))
    return K

if __name__ == '__main__':
    build()
