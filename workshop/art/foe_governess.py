from foekit import *
import doll as hb

# the governess: three faces on one neck, four lessons in four hands, a birdcage where a lap should be
def build():
    K = Kit('governess', 1024, 2, base=(.06, .055, .065))
    q = np.random.default_rng(9)
    t0 = time.time()
    k = 2.35
    y0 = 1.15
    b = K.bone
    g = lambda n: hb.G(hb.B[n][0][None])[0] * k + (0, y0, 0)
    b('root', (0, 0, 0))
    b('cage', (0, g('hips')[1], 0), 'root')
    b('chest', g('chest'), 'cage')
    b('head', g('head'), 'chest')
    b('pend', (0, g('hips')[1] - .15, 0), 'cage')
    hy = g('hips')[1]
    C_, H_, G_ = one('chest'), one('head'), one('cage')
    IR = swatch(K, 0, (2, 904, 122, 1020), iron)
    BR = swatch(K, 0, (130, 904, 250, 1020), brass)
    SI = swatch(K, 0, (258, 904, 378, 1020), silver)
    BK = swatch(
        K, 0, (386, 904, 506, 1020), lambda H, W:
        (mixc((.018, .014, .020), (.060, .050, .066), norm01(tfbm(H, W, 2., 3))), np.zeros((H, W)), .20))
    LC = lacestrip(K, 0, (2, 780, 506, 896), 7, .6)
    GL = swatch(K, 0, (514, 980, 554, 1020), lambda H, W: (np.array([1., .62, .24]), np.zeros((H, W)), .2))
    PO = (566, 904, 680, 1020)
    # ---- three masks: composure, displeasure, and nothing at all
    hc = g('head') + A(0, .0, 0)
    ec = A(0, hb.J['l-eye'][2] * k + y0, -.02)
    F3 = ((0, 0), (2 * pi / 3, 1), (4 * pi / 3, 2))
    RC = ((2, 2, 342, 386), (350, 2, 690, 386), (2, 394, 342, 772))
    for i, (an, m) in enumerate(F3):
        d = A(np.sin(an), -.05, np.cos(an))

        def carve(V, m=m):
            V = V.copy()
            x, y, z = V[:, 0], V[:, 1], V[:, 2]
            ax = np.abs(x)
            if m == 1:
                br = np.exp(-((ax - .026) / .020)**2 - ((y - .026) / .012)**2)
                V[:, 1] -= .0085 * br * np.exp(-((ax - .012) / .018)**2)
                V[:, 2] += .0045 * br
                c = np.exp(-((ax - .021) / .010)**2 - ((y + .070) / .012)**2)
                V[:, 1] -= .0085 * c
            if m == 2:
                e = np.exp(-((ax - EYE[0]) / .026)**2 - (y / .019)**2)
                V[:, 2] -= .018 * e
                mo_ = np.exp(-(x / .022)**2 - ((y + .070) / .012)**2)
                V[:, 2] -= .010 * mo_
            return V

        def face(c, m=m, i=i):
            x, y, z = facelines(c, ps[i].loc)
            d = porcelain(
                c, ((.93, .90, .87), (.90, .84, .80), (.80, .76, .75))[m], 31 + m, (.35, 1., 1.35)[m],
                grime=(.6, .9, 1.2)[m], keep=1 - (np.exp(-((x / .030)**2 + ((y + .068) / .018)**2)**2) if m < 2 else 0))
            col, r, h = d['col'], d['rough'], d['h']
            ax = np.abs(x)
            ex = ax - EYE[0]
            if m < 2:
                col = mixc(
                    col, (.86, .36, .36),
                    (.38 if m == 0 else .25) * np.exp(-(((ax - .043) / .016)**2 + ((y + .034) / .014)**2)))
                col = mixc(
                    col, (.16, .10, .14) if m == 0 else (.34, .03, .05),
                    (.50 if m == 0 else .75) * np.exp(-((ex / .025)**2 + ((y - .001) / .015)**2)))
                lid = np.exp(-((y - .0092 + .3 * np.maximum(ex - .010, 0)) / .0016)**2) * (np.abs(ex) < .021)
                col = mixc(col, (.02, .014, .02),
                           np.clip(lid, 0, 1) * .95)
                bt = .0275 - .0045 * (((ax - .036) / .016)**2) if m == 0 else .0215 + .24 * (ax - .020)
                br = np.exp(-((y - bt) / .0015)**2) * (ax > .014) * (ax < .052)
                col = mixc(col, (.07, .05, .06), br * .9)
                lp = np.exp(-((x / .0125)**2 + ((y + .0692 + (.0 if m == 0 else .10 * ax)) / .0066)**2)**2)
                col = mixc(col, (.46, .020, .045) if m == 0 else (.30, .012, .03), lp * .92)
                col = mixc(
                    col, (.08, .004, .012),
                    np.exp(-((y + .0690 + (0 if m == 0 else .12 * ax)) / .0008)**2) * (ax < .0145) * .9)
                r = np.where(lp > .5, .14, r)
                if m == 0:
                    col = mixc(col, (.03, .02, .03), np.exp(-(((x - .0165)**2 + (y + .0560)**2) / .0014**2)))
                else:
                    for s in (-1, 1):
                        for j in range(3):
                            col = mixc(
                                col, (.34, .012, .03),
                                np.exp(-((x - s *
                                          (EYE[0] - .006 + .006 * j) - .001 * np.sin(y * 230 + j)) / .0011)**4) *
                                (y < -.010) * (y > -.022 - .016 * ((j * 7 + s) % 3)) * .85)
            else:  # sewn shut
                for j in range(9):
                    xs = -.0185 + .0046 * j
                    col = mixc(
                        col, (.05, .02, .03),
                        np.exp(-((x - xs - .10 * (y + .070)) / .0008)**2) * (np.abs(y + .070) < .0078) * .95)
                    h = h + np.exp(-((x - xs - .10 * (y + .070)) / .0010)**2) * (np.abs(y + .070) < .0078) * .003
                col = mixc(col, (.06, .03, .04), np.exp(-((y + .070) / .0012)**2) * (ax < .0205) * .9)
                col = mixc(col, (.05, .035, .045),
                           np.exp(-(((ex / .027)**2 + (y / .020)**2)**2)) * .9)
            return dict(col=col, rough=r, h=h)

        ps = locals().get('ps', {})
        p = mask(
            K, f'mask{i}', ec + d * A(1, 0, 1) * (.012 if i else .02) * k, d, (0, 1, 0),
            k * (1.02, .97, .97)[i], 0, RC[i], H_, None, 1700, back=.030, carve=carve if m else None)
        ps[i] = p
        p.paint = face
        if m < 2:
            for s in (-1, 1):
                o, R, sc = p.loc
                V, F, uv = ball(A(s * (EYE[0] + .0003), -.0002, .1080), .0172, 14, 10, (1.02, 1., .9))
                r_ = np.hypot(V[:, 0] - s * EYE[0], V[:, 1])
                fr = V[:, 2] > .112
                G2 = np.where(fr, np.exp(-((r_ - .0062) / .0026)**2), 0) * (0 if m == 0 else 4.)
                tn = np.where((r_ < .0085)[:, None] & fr[:, None], (.10, .13, .16) if m == 0 else (1.2, .05, .03),
                              (.80, .76, .72))
                tn = np.where((r_ < .0036)[:, None] & fr[:, None], (.01, .01, .01), tn)
                K.add(
                    f'ey{i}{s}', (o + (V * sc) @ R.T, F, None),
                    (o + (V * sc) @ R.T, F if np.linalg.det(R) > 0 else flipF(F), np.full(
                        (len(V), 2), .5)), 0, GL, 'porcelain', H_, tint=tn * np.array([1., 1.6, 4.]), glow=G2, aok=0)
        else:
            hollow(K, f'ey{i}', p.loc, 'head', 0, BK, .0195)
    # ---- iron-grey hair in rolled curls, hatpins, a very small mortarboard of a comb
    c = ec + A(0, .055 * k, .0)
    cl = Clay(c - A(.36, .42, .36), c + A(.36, .56, .36), .0135)
    cl.ell(c + (0, .015, 0), (.262, .215, .262))
    for i, (an, m) in enumerate(F3):
        d = A(np.sin(an), 0, np.cos(an))
        cl.cut(cl.dell(ec + d * .255 + (0, -.045, 0), (.215, .290, .215), turn((0, 1, 0))), .03)
    cl.cut(-(cl.G[:, 1] - (ec[1] - .16)), .03)
    cl.ell(c + (0, .300, 0), (.135, .100, .135), .05)
    cl.ell(c + (0, .405, 0), (.075, .050, .075), .04)
    for r_, y_, n_, rr in ((.235, .120, 12, .052), (.185, .205, 10, .046), (.128, .275, 9, .036)):
        for i in range(n_):
            a = i * 2 * pi / n_ + y_ * 9
            o = c + A(np.sin(a) * r_, y_, np.cos(a) * r_)
            t = A(np.cos(a), 0, -np.sin(a))
            cl.join(cl.dcone(o - t * rr * .95, o + t * rr * .95, rr, rr * .92), .012)
            cl.cut(cl.dcone(o - t * rr * 2.4, o - t * rr * .80, rr * .42, rr * .42), .008)
            cl.cut(cl.dcone(o + t * rr * .80, o + t * rr * 2.4, rr * .42, rr * .42), .008)
    for s in range(3):
        a = pi / 3 + s * 2 * pi / 3
        P = [
            c + A(np.sin(a) * .235, .03,
                  np.cos(a) * .235), c + A(np.sin(a) * .268, -.12,
                                           np.cos(a) * .268), c + A(np.sin(a) * .250, -.27,
                                                                    np.cos(a) * .250),
            c + A(np.sin(a) * .272, -.40,
                  np.cos(a) * .272)
        ]
        X = catmull(P, 16)
        cl.join(cl.dpath(X, .040 * (1 + .22 * np.sin(np.arange(16) * 1.7))), .015)

    def hair(kk):
        st = np.sin(np.arctan2(kk.P[..., 0], kk.P[..., 2]) * 34 + kk.P[..., 1] * 95 + 3 * p3(kk.P, 7, 4)) * .5 + .5
        cu = np.clip(kk.curv * 1.6, -1, 1)
        return dict(
            col=mixc((.060, .055, .066),
                     (.34, .32, .36), np.clip(.25 + .45 * st + .5 * cu, 0, 1)) * (.35 + .65 * kk.ao)[..., None],
            rough=.34 + .12 * (1 - st), h=st * 7e-4)

    sculpted(K, 'hair', cl, 2600, 0, (698, 2, 1020, 386), 'silk', H_, hair, cast=.05, smooth_=.6)
    for i, (a, e, l) in enumerate(((.7, .35, .34), (-.6, .30, .36), (2.4, .25, .34), (-2.3, .40, .32))):
        d = unit(A(np.sin(a), e, np.cos(a)))
        o = c + A(0, .30, 0)
        part(K, f'pin{i}', tubeP([o - d * .20, o + d * l], [.0085, .0110], 6), 0, BR, 'metal', H_)
        part(
            K, f'pnb{i}', ball(o + d * (l + .012), .026, 9, 7), 0, SI if i % 2 else GL, 'porcelain', H_,
            (.5, .03, .06) if i % 2 == 0 else (1, 1, 1))
    # ---- silk bodice, clock at the breast, a collar like a page-turner's ruff
    V, F, u, I = hb.sub(
        lambda q: max(hb.ARM[j] for j in q) < .62 and max(hb.LEG[j] for j in q) < .5 and min(hb.Z[j] for j in q) <= 1.42
        and min(hb.Z[j] for j in q) > .915)
    nb = [set() for _ in V]
    for f in F:
        for x, y in zip(f, f[1:] + f[:1]):
            nb[x].add(y)
            nb[y].add(x)
    N, _ = vnormals(V, F)
    for _ in range(5):
        V = np.array([v * .5 + V[list(x)].mean(0) * .5 for v, x in zip(V, nb)])
    V = V + N * .012
    T = tris(F)
    v, f = coarse(V, T, 1900, 3)
    gv = lambda P: hb.G(P) * k + (0, y0, 0)
    w = {
        'cage': sum(hb.BW[n][u] for n in ('hips', 'spine')),
        'chest': sum(hb.BW[n][u] for n in ('chest', 'clavL', 'clavR', 'neck'))
    }
    ix = cKDTree(V).query(v)[1]
    tt = np.maximum(sum(w.values()), 1e-3)
    w = {a: np.maximum(x / tt, 1e-3)[ix]
         for a, x in w.items()}
    hv, hf = hb.catclark(V, F, n=1)
    uvb = lambda P: np.stack([
        .5 + .5 * np.sin(np.arctan2(P[:, 0], -(P[:, 1] + .03)) / 2) * .98,
        np.clip((1.43 - P[:, 2]) / .53, .004, .996)
    ], 1)

    def bod(c):
        x, y, z = c.P[..., 0] / k, (c.P[..., 1] - y0) / k, c.P[..., 2] / k
        d = cloth(c, (.034, .030, .042), (.105, .092, .125), 33, 1., .55)
        a = np.arctan2(x, z + .0)
        st = drawn(c.W, c.H, lambda g: [brush(g, [(X, -5), (X, c.H + 5)], [1.1]) for X in np.arange(4, c.W, 9)], 2)
        col = mixc(d['col'], (.17, .15, .195), st * .5)
        r = d['rough'] - .2 * st
        h = d['h'] * 2
        for s0 in (.075, .115):
            e = np.exp(-((np.abs(x) - s0 + .25 * np.maximum(1.06 - y, -.1) * 0 - .12 * (y - 1.1)) / .0014)**2) * (z > 0)
            h = h - e * .0025
            col = col * (1 - .45 * e)[..., None]
        pl = np.exp(-((np.abs(x) - .0135) / .0016)**2) * (z > 0)
        h = h + pl * .003 + .002 * (np.abs(x) < .0135) * (z > 0)
        by = ((y * k) % .105) / .105
        bt = np.sqrt(np.clip(1 - ((x * k) / .017)**2 -
                             (((by - .5) * .105) / .017)**2, 0, 1)) * (z > 0) * (np.abs(y - 1.262) > .030)
        col = mixc(col, (.62, .45, .18), bt > .05)
        r = np.where(bt > .05, .24, r)
        h = h + bt * .012
        wb = np.exp(-((y - 1.052) / .012)**6)
        col = mixc(col, (.26, .012, .030), wb * .9)
        h = h + wb * .004
        return dict(col=col, rough=r, h=h)

    p = K.add(
        'bodice', (gv(hv), tris(hf), None), (gv(v), f, uvb(v)), 0, (350, 394, 690, 772), 'silk', w, paint=bod, cast=.05,
        over=lambda Q: np.hypot(Q[:, 0], Q[:, 2]))
    n0, _ = fastnormals(v, f)
    p.ln0 = hb.G(n0)
    nk = g('neck')
    part(
        K, 'neck', lathe([(.225, -.10), (.165, -.03), (.142, .05), (.140, .15), (.150, .24)], 20, c=nk), 0, BK, 'silk',
        C_, (2.2, 2., 2.4))
    q0 = np.linspace(0, 2 * pi, 97)
    for j, (y_, r0, r1, kk_) in enumerate(((.175, .150, .310, 15), (.135, .150, .340, 16))):
        a = q0
        P = np.array([
            np.stack([
                np.sin(a) * (lerp(r0, r1, t)), nk[1] + y_ + .045 * t + .030 * t * np.sin(kk_ * a + j),
                np.cos(a) * (lerp(r0, r1, t)) + nk[2]
            ], 1) for t in (0, .4, .8, 1.)
        ])
        N = gridN(P, True)
        trim(K, f'ruff{j}', P, N, np.linspace(0, 5, 97), 0, LC, C_, (.92, .90, .86), (.0, .45, .85, 1.))
    cy = g('chest')[1] + .225
    cz = .425

    def dial(H, W):
        def f(c):
            c.translate(W / 2, H / 2)
            R = W / 2 * .98
            c.set_line_width(R * .03)
            [(c.arc(0, 0, R * r, 0, 7), c.stroke()) for r in (.95, .88, .62)]
            for i in range(60):
                a = i * pi / 30
                c.set_line_width(R * (.045 if i % 5 == 0 else .012))
                c.move_to(np.sin(a) * R * .88, -np.cos(a) * R * .88)
                c.line_to(np.sin(a) * R * (.72 if i % 5 == 0 else .82), -np.cos(a) * R * (.72 if i % 5 == 0 else .82))
                c.stroke()
            at(c, 0, 0, R * .44, 0, 1, mo.rosehead, 4)
            for a, l, w in ((-.5, .50, .06), (1.05, .72, .04)):
                brush(
                    c, [(0, 0), (np.sin(a) * R * l * .6, -np.cos(a) * R * l * .6),
                        (np.sin(a) * R * l, -np.cos(a) * R * l)], [R * w, R * w * 1.5, R * .01])

        m = drawn(W, H, f, 3)
        n = norm01(tfbm(H, W, 2.2, 8))
        return mixc(mixc((.70, .60, .42), (.95, .89, .74), n), (.03, .02, .03), m * .95), -m * 1., .22

    DI = swatch(K, 0, (698, 394, 858, 554), dial)
    V = np.vstack([[(0, cy, cz)]] + [[(np.sin(a) * .128, cy + np.cos(a) * .128, cz - .012)
                                      for a in np.linspace(0, 2 * pi, 25)[:-1]]])
    part(
        K, 'dial', (
            V, orient(V, [(0, i + 1, (i + 1) % 24 + 1) for i in range(24)], A(
                0, cy, cz - .3)), np.stack([.5 + (V[:, 0]) / .128 * .49, .5 - (V[:, 1] - cy) / .128 * .49], 1)), 0, DI,
        'porcelain', C_, glow=.7)
    part(
        K, 'bezel',
        lathe([(.120, -.03), (.152, -.022), (.158, .0), (.146, .016), (.126, .012)], 26, c=(0, cy, cz - .012),
              M=turn(Z_)), 0, BR, 'metal', C_)
    # ---- crinoline: hoops, ribs, finials, bells
    ys = [hy + .08, hy - .35, hy - .80, hy - 1.30, hy - 1.85, hy - 2.35]
    rs = [.345, .62, .86, 1.06, 1.22, 1.34]
    rib = catmull(np.stack([rs, ys], 1), 22)
    an = np.linspace(0, 2 * pi, 41)
    for i, (y, r) in enumerate(zip(ys, rs)):
        part(
            K, f'hoop{i}',
            tubeP([(np.sin(a) * r, y, np.cos(a) * r) for a in an], .026 if i in (0, 5) else .019, 6,
                  flat=1.5 if i == 5 else 1., caps=False, up=Y), 1, (2, 2, 122, 122), 'metal', G_)
    swatch(K, 1, (2, 2, 122, 122), iron)
    for i in range(16):
        a = i * 2 * pi / 16
        e = A(np.sin(a), 0, np.cos(a))
        part(
            K, f'cr{i}', tubeP([e * r + A(0, y, 0) for r, y in rib[::2]], .0155, 5, caps=False), 1, (2, 2, 122, 122),
            'metal', G_)
        for j in (1, 2, 3, 4):
            part(K, f'ck{i}{j}', ball(e * rs[j] + A(0, ys[j], 0), .030, 7, 5), 0, BR, 'metal', G_)
        a2 = (i + .5) * 2 * pi / 16
        e2 = A(np.sin(a2), 0, np.cos(a2))
        l = .16 + .13 * (i % 3)
        r = rs[-1]
        part(
            K, f'st{i}', tubeP([e2 * r + A(0, ys[-1], 0), e2 * r + A(0, ys[-1] - l, 0)], .006, 4), 1, (2, 2, 122, 122),
            'metal', G_)
        part(
            K, f'bl{i}',
            lathe([(.0, .030), (.012, .026), (.020, .006), (.026, -.030), (.044, -.056), (.040, -.058), (.0, -.030)], 9,
                  c=e2 * r + A(0, ys[-1] - l - .02, 0)), 0, BR, 'metal', G_)
        for j in (2, 4):  # little scrolls between the hoops
            m = (i + .5) * 2 * pi / 16
            e3 = A(np.sin(m), 0, np.cos(m))
            t3 = A(np.cos(m), 0, -np.sin(m))
            rr = rs[j] * np.cos(pi / 16)
            for s in (-1, 1):
                part(
                    K, f'sc{i}{j}{s}',
                    tubeP([
                        e3 * rr + A(0, ys[j] + .02, 0) + t3 * s *
                        (.075 - .075 * np.cos(b_) * (1 - w_) * 1.) + A(0, .075 + .075 * np.sin(b_) * (1 - w_), 0)
                        for w_, b_ in zip(np.linspace(0, .85, 11), np.linspace(-pi / 2, 2.0 * pi, 11))
                    ], np.linspace(.0095, .004, 11), 4, up=e3), 1, (2, 2, 122, 122), 'metal', G_)
    # ---- what is left of the skirt
    iq = lambda v, y_: np.interp(v, [0, .10, .30, .55, .78, 1.], y_)

    def sk(v, a):
        op = iq(v, [.75, .85, .95, 1.0, 1.05, 1.15])
        aa = op + (2 * pi - 2 * op) * a / (2 * pi)
        r = iq(v, [.350, .500, .790, 1.010, 1.150, 1.275]) + .035
        return np.stack([
            np.sin(aa) * r,
            np.full_like(a, iq(v, [hy + .14, hy - .12, hy - .60, hy - 1.12, hy - 1.58, hy - 2.05])),
            np.cos(aa) * r
        ], 1)

    f = Field((-1.75, hy - 3.0, -1.75), (1.75, hy + .35, 1.2), .055)
    yy = f.G[:, 1]
    R = np.interp(yy, ys[::-1], rs[::-1]) + .02
    f.d = ((np.hypot(f.G[:, 0], f.G[:, 2]) - R) * .86).astype(np.float32)
    Sq, a = robe(
        sk, 54, 230, (1.05, 1.15, 1.25, 1.35), 15, .055, f, seed=14, frames=80, closed=False, pinrows=2, skin=.012,
        self_r=.018, grav=-9., be=3e-6, far=((3, 6e-6), (6, 2e-5)),
        jag=lambda a: .04 + .22 * np.abs(np.sin(a * 3.1 + .4))**1.4 + .05 * np.sin(a * 11))
    lq, Nq, S2, _, cc = lowgrid(Sq, 20, 82, False)

    def silk(c):
        d = cloth(c, (.034, .029, .041), (.12, .104, .14), 35, 1., .5)
        st = drawn(
            c.W, c.H, lambda g: [brush(g, [(X, -5), (X + 3, c.H + 5)], [1.3]) for X in np.arange(4, c.W, 11)] + [
                at(g, X, c.H * .80, 15, 0, 1, mo.rosehead,
                   int(X) % 7) for X in np.arange(20, c.W + 20, 46)
            ] + [at(g, X + 23, c.H * .80, 20, -pi / 2, 1, mo.rleaf, 1., .34) for X in np.arange(20, c.W, 46)], 2)
        col = mixc(d['col'], (.19, .165, .215), st * .6)
        w = np.clip((c.v - .80) / .2 + .3 * tfbm(c.H, c.W, 2., 36), 0, 1)
        col = mixc(col, (.15, .12, .11), w * .6)
        return dict(col=col, rough=d['rough'] - .25 * st, h=d['h'] * 2 + st * 5e-4)

    gp(K, 'skirt', lq, 1, (2, 130, 602, 630), 'cloth', G_, paint=silk, two=True, n_=Nq, ctr=(0, hy - 1., .3))
    hemlace(K, 'sklace', S2, Nq, cc, np.linspace(0, 9, len(cc)), 0, LC, G_, .16, (.12, .105, .135))
    # ---- in the cage: a pendulum with a small light in it, and three pupils
    P_ = one('pend')
    part(K, 'rod', tubeP([(0, hy - .15, 0), (0, hy - 1.75, 0)], .015, 8), 0, BR, 'metal', P_)
    part(
        K, 'bob',
        lathe([(.0, .050), (.05, .046), (.20, .032), (.255, .018), (.275, .0), (.255, -.018), (.20, -.032),
               (.05, -.046), (.0, -.050)], 28, c=(0, hy - 1.92, 0), M=turn(Z_)), 0, BR, 'metal', P_)
    part(
        K, 'bobg', dome((0, hy - 1.92, .045), (0, 0, 1), .095, .050, 16, 4), 0, GL, 'plain', P_, (1.2, .9, .8),
        glow=3.2, aok=0)
    for i in range(3):
        an = .9 + i * 2 * pi / 3
        d = A(np.sin(an), -.10, np.cos(an))
        p = mask(
            K, f'pup{i}', A(np.sin(an) * .52, hy - 1.75 - .18 * i,
                            np.cos(an) * .52), d, (.12 * (i - 1), 1, 0), 1.25, 0, RC[2], G_, None, 520, back=.045)
        hollow(K, f'pe{i}', p.loc, 'cage', 0, GL, .0185, 2.2, (1., .5, .2))
        o, R, sc = p.loc
        part(
            K, f'rb{i}',
            tubeP([o + R @ A(0, .100, .06) * sc,
                   A(o[0] * .9, hy - .9, o[2] * .9),
                   A(o[0] * .75, hy - .35, o[2] * .75)], .009, 4), 0, BK, 'silk', G_, (9., .5, .9))

    # ---- four arms
    def armor(c, seed):
        return porcelain(c, (.92, .89, .865), seed, 1.05)

    for j, rc in enumerate(((566, 904, 620, 1020), )):
        pass
    AR = (698, 562, 858, 896)
    sp = g('chest')
    cnt = 0

    def segment(n, a, b_, r0, r1, W, mid=1.1):
        nonlocal cnt
        a, b_ = A(*a), A(*b_)
        d = b_ - a
        ts = np.array([.07, .10, .16, .30, .46, .64, .80, .90, .935])
        rr = np.array([
            r0 * .55, r0 * .88, r0 * 1.02, r0 * mid,
            lerp(r0, r1, .35) * mid,
            lerp(r0, r1, .7), r1 * 1.0, r1 * 1.02, r1 * .6
        ])
        x, y, _ = frame(d, (0, 1, 0))
        th = np.linspace(0, 2 * pi, 15)
        P = np.array([a + d * t + np.outer(np.cos(th) * r, x) + np.outer(np.sin(th) * r, y) for t, r in zip(ts, rr)])

        def pt(c):
            D = armor(c, 41)
            v = c.v
            g_ = np.exp(-((np.minimum(v, 1 - v) - .10) / .018)**4) + np.exp(-((np.minimum(v, 1 - v) - .155) / .006)**4)
            m = drawn(
                c.W, c.H, lambda g: [
                    mo.vine(
                        g, [(c.W * .5, c.H * .80), (c.W * .3, c.H * .62), (c.W * .7, c.H * .46),
                            (c.W * .42, c.H * .28)], 2.2, .6, 1.2, 6, 20, 20),
                    at(g, c.W * .42, c.H * .26, 13, 0, 1, mo.rosehead, 2),
                    at(g, c.W * .72, c.H * .46, 10, 0, 1, mo.rosehead, 3)
                ], 2)
            col = mixc(D['col'], (.12, .16, .34), m * .75)
            col = mixc(col, (.80, .57, .22),
                       np.clip(g_, 0, 1) * .95)
            return dict(col=col, rough=np.where(g_ > .4, .24, D['rough']), h=D['h'] * 3 + np.clip(g_, 0, 1) * .002)

        gp(K, n, P, 0, AR, 'porcelain', W, paint=pt if cnt == 0 else None, closed=True)
        cnt += 1

    tools = ['ruler', 'shears', 'needle', 'bell']
    for i, (s, yy, ax, ay, az, fx, fy, fz) in enumerate(
        ((1, .34, .95, .35, .10, 1.45, -.25, .75), (-1, .34, -.95, .35, .10, -1.45, -.25, .75),
         (1, .02, 1.00, -.40, -.15, 1.55, -1.15, .40), (-1, .02, -1.00, -.40, -.15, -1.55, -1.15, .40))):
        a = b(f'a{i}', sp + (s * (.38 if i < 2 else .33), yy, 0), 'chest')
        e = b(f'b{i}', sp + (ax, ay + .1, az), f'a{i}')
        h = b(f'h{i}', sp + (fx, fy, fz), f'b{i}')
        d = unit(h - e)
        Wa, Wb, Wh = one(f'a{i}'), one(f'b{i}'), one(f'h{i}')
        part(K, f'sb{i}', ball(a, .118, 14, 10), 0, BR, 'metal', Wa)
        segment(f'ua{i}', a, e, .098, .080, Wa)
        part(K, f'eb{i}', ball(e, .086, 12, 9), 0, BR, 'metal', Wb)
        segment(f'fa{i}', e, h, .084, .052, Wb, 1.06)
        part(K, f'wb{i}', ball(h, .054, 11, 8), 0, BR, 'metal', Wh)
        if i < 2:  # puffed caps on the upper pair
            x, y, dd = frame(e - a, (0, 1, 0))
            P = []
            for t, r in ((-.18, .09), (-.10, .165), (.04, .215), (.18, .220), (.30, .185), (.38, .125), (.41, .112)):
                th = np.linspace(0, 2 * pi, 41)
                r2 = r * (1 + .055 * np.sin(11 * th + t * 9))
                P.append(a + (e - a) * t + np.outer(np.cos(th) * r2, x) + np.outer(np.sin(th) * r2, y))
            gp(
                K, f'puff{i}', np.array(P), 1, (2, 638, 302, 838), 'cloth', Wa,
                paint=(lambda c: silk(c)) if i == 0 else None, closed=True, two=True)
        x, y, dd = frame(d, (0, 1, 0))
        q_ = np.linspace(0, 2 * pi, 61)
        for j, (t0_, l, r1) in enumerate(((.80, .15, .175), (.84, .10, .140))):
            c0 = lerp(e, h, t0_)
            P = np.array([
                c0 + d * l * t + np.outer(np.cos(q_) * lerp(.062, r1, t), x) +
                np.outer(np.sin(q_) * lerp(.062, r1, t), y) + np.outer(np.sin(10 * q_ + j) * .020 * t, d)
                for t in (0, .4, .8, 1.)
            ])
            trim(
                K, f'cf{i}{j}', P, gridN(P, True), np.linspace(0, 3, 61), 0, LC, Wb, (.90, .88, .84), (0, .45, .85, 1.))
        w = h + d * .10
        gd = unit(np.cross(d, A(s * .2, 1, .1)))
        PM = PO
        hand(
            K, f'hd{i}', h + d * .015, d,
            np.cross(gd, d) if i != 3 else A(0, 1, 0), s, .30, f'h{i}', f'h{i}', 0, PO, PO, (1, 1, 1), .0195, .16, .95,
            False, palm=.062, kindT='porcelain')
        x, y, _ = frame(d, (0, 1, 0))
        ho = h + d * .16 - np.cross(gd, d) * .055 * 0
        if i == 0:  # brass ruler

            def rul(H, W):
                m = drawn(
                    W, H, lambda c: [
                        brush(
                            c, [(X, H * .98), (X, H * (.98 - (.55 if j % 10 == 0 else .38
                                                              if j % 5 == 0 else .24)))], [1.6])
                        for j, X in enumerate(np.arange(8, W, 7.6))
                    ] + [at(c, W * .5, H * .30, H * .20, 0, 1, mo.rosehead, 2)], 3)
                n = norm01(tfbm(H, W, 2., 9))
                return mixc(mixc((.42, .28, .10), (.86, .64, .28), n), (.05, .03, .02), m * .92), -m * 1., .26 + .2 * m

            RL = swatch(K, 1, (310, 638, 1010, 702), rul)
            P = np.array([[
                ho + d * t + x * (.062 * u) + y * (.0095 * v_)
                for u, v_ in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))
            ] for t in np.linspace(-.22, 1.80, 3)])
            gp(K, 'ruler', np.swapaxes(P, 0, 1), 1, RL, 'metal', Wh, v=np.array([.0, .02, .98, 1., .02]), two=True)
            part(K, 'rtip', ball(ho + d * 1.80, .035, 9, 7, (1, 1, 1)), 0, BR, 'metal', Wh)
            part(K, 'rend', ball(ho - d * .22, .045, 9, 7), 0, BR, 'metal', Wh)
        if i == 1:  # dressmaking shears
            for z in (-1, 1):
                P = []
                n = 11
                for m_ in range(n):
                    t = m_ / (n - 1)
                    c_ = ho + d * (1.42 * t + .02) + x * z * (.105 * np.sin(pi * t) * (1 - .3 * t) + .028 * (1 - t))
                    w_ = .070 * (1 - t)**.65 + .003
                    th = .016 * (1 - t * .7)
                    P.append([
                        c_ + x * z * w_, c_ + x * z * w_ * .4 + y * th, c_ - x * z * w_ * .8,
                        c_ + x * z * w_ * .4 - y * th, c_ + x * z * w_
                    ])
                part(K, f'sh{z}', np.array(P), 0, SI, 'metal', Wh, (1.15, 1.15, 1.2))
                part(
                    K, f'sl{z}',
                    tubeP([
                        ho - d * (.13 + .105 * np.cos(b_)) + x * z * (.075 + .070 * np.sin(b_))
                        for b_ in np.linspace(0, 2 * pi, 19)
                    ], .0175, 7, caps=False, up=y), 0, BR, 'metal', Wh)
            part(K, 'shp', ball(ho + d * .03, .034, 10, 7, (1, 1, 1)), 0, BR, 'metal', Wh)
        if i == 2:  # a needle, still threaded
            part(
                K, 'ndl',
                tubeP([ho - d * .30, ho - d * .24, ho + d * .4, ho + d * 1.3, ho + d * 1.92],
                      [.006, .021, .0225, .0150, .0006], 9), 0, SI, 'metal', Wh, (1.15, 1.15, 1.2))
            P = [
                ho - d * .25 + A(0, 0, .0), ho - d * .34 + A(.05, -.22, .02), ho - d * .20 + A(.10, -.55, -.05),
                ho - d * .30 + A(.02, -.90, .05), ho - d * .24 + A(.12, -1.20, .0), ho - d * .30 + A(.06, -1.45, .04)
            ]
            part(K, 'thr', tubeP(catmull(P, 26), .0060, 5), 0, BK, 'silk', Wh, (9., .5, .9))
        if i == 3:  # a school bell
            c_ = h + d * .16
            part(
                K, 'bell',
                lathe([(.0, -.035), (.045, -.040), (.085, -.070), (.108, -.14), (.122, -.24), (.150, -.315),
                       (.196, -.365), (.204, -.385), (.190, -.390), (.150, -.355), (.10, -.24), (.0, -.10)], 24, c=c_),
                0, BR, 'metal', Wh)
            part(
                K, 'blh',
                tubeP([c_ + (0, .16, 0), c_ + (0, .13, 0), c_ + (0, .06, 0), c_ + (0, .01, 0), c_ + (0, -.045, 0)],
                      [.014, .030, .022, .028, .036], 10), 0, BK, 'silk', Wh, (3.2, 1.2, .9))
            part(K, 'clp', ball(c_ + (0, -.375, 0), .036, 9, 7), 0, IR, 'metal', Wh)
    swatch(
        K, 0, PO, lambda H, W: (
            mixc((.84, .80, .77), (.95, .92, .89), norm01(tfbm(H, W, 2., 3))), np.zeros(
                (H, W)), .20 + .1 * norm01(tfbm(H, W, 1.6, 4))))
    finish(K, dict(h=5.0, face=[0, float(ec[1] - .05), .30], arms=4), rays=36, dist=.7)
    print('governess', round(time.time() - t0, 1))
    return K

if __name__ == '__main__':
    build()
