from foekit import *
import doll as hb
# a music-box ballerina that broke her box: glazed limbs on brass joints, a skirt of torn scores hemmed with knives
UP = .34

def P_(b):
    return hb.G(hb.B[b][0][None])[0] + (0, UP, 0)

def dollskin():
    """points and normals of a smooth body, for cutting limbs out of"""
    V, F, u, I = hb.sub(lambda q: True)
    V, F = hb.catclark(V, F, n=1)
    n, _ = vnormals(V, F)
    return hb.G(V) + (0, UP, 0), hb.G(n)

def seg(sk, lo, hi, h, cuts, smooth_=.8, extra=None):
    """one limb: the body inside a box, trimmed by planes (point, outward normal) with softened rims"""
    c = Clay(lo, hi, h)
    V, N = sk
    m = ((V > np.array(lo) - .05) & (V < np.array(hi) + .05)).all(1)
    c.body(V[m], N[m])
    for p, n, k in cuts:
        n = unit(np.asarray(n, float))
        setattr(
            c, 'd',
            np.maximum(c.d, ((c.G - np.asarray(p, float)) @ n).astype(np.float32)) if k == 0 else smax(
                c.d, ((c.G - np.asarray(p, float)) @ n).astype(np.float32), k))
    if extra:
        extra(c)
    return c.mesh(smooth_)

def smax(a, b, k):
    q = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return a * (1 - q) + b * q + k * q * (1 - q)

def build():
    K = Kit('dancer', 1024, 1, base=(.5, .5, .5))
    t0 = time.time()
    sk = dollskin()
    q = np.random.default_rng(6)
    K.bone('root', (0, 0, 0))
    K.bone('spin', (0, .2, 0), 'root')
    K.bone('hips', P_('hips'), 'spin')
    K.bone('chest', P_('chest'), 'hips')
    K.bone('head', P_('head'), 'chest')
    for S in 'LR':
        K.bone('arm' + S, P_('arm' + S), 'chest')
        K.bone('fore' + S, P_('fore' + S), 'arm' + S)
        K.bone('thigh' + S, P_('thigh' + S), 'hips')
        K.bone('shin' + S, P_('shin' + S), 'thigh' + S)
        K.bone('foot' + S, P_('foot' + S), 'shin' + S)
    BR = swatch(K, 0, (904, 904, 1020, 1020), brass)
    SI = swatch(K, 0, (780, 904, 896, 1020), silver)
    BK = swatch(
        K, 0, (656, 904, 772, 1020), lambda H, W: (
            mixc((.018, .014, .020), (.060, .050, .066), norm01(tfbm(H, W, 2., 3))), np.sin(np.mgrid[0:H, 0:W][1] * .9)
            * .5, .16 + .10 * norm01(tfbm(H, W, 1.4, 5))))
    pg, _ = staves(200, 512, 1.15, 8)

    def pages(H, W):
        f = tfbm(H, W, 2.2, 9)
        y, x = np.mgrid[0:H, 0:W]
        pl = np.abs((x / 16.) % 2 - 1)
        c = pg[:H, :W] * (.62 + .42 * pl)[..., None]
        b = np.clip((y / H - .80) / .20 + .25 * f, 0, 1)
        c = mixc(c, (.10, .07, .06), b**2 * .9)
        return c, pl * 4., .76

    PG = swatch(K, 0, (2, 700, 514, 896), pages)
    LC = lacestrip(K, 0, (2, 904, 514, 1020), 5, .55)
    sh, el, hd = P_('armL'), P_('foreL'), P_('handL')
    hp, kn, an = P_('thighL'), P_('shinL'), P_('footL')
    ua, fa = unit(el - sh), unit(hd - el)
    th, ca = unit(kn - hp), unit(an - kn)
    GOLD = (.80, .56, .20)

    def limb(tint=(.90, .875, .86), rib=None, rims=(), seed=1):
        def f(c):
            d = porcelain(c, tint, seed, 1., grime=.8)
            col, r, h = d['col'], d['rough'], d['h']
            for p, n, w in rims:
                t = (c.P - p) @ unit(np.asarray(n, float))
                g = np.exp(-((t - w) / .0042)**4)
                g2 = np.exp(-((t - w * 2.6) / .0011)**2)
                col = mixc(col, GOLD,
                           np.clip(g + g2, 0, 1) * .95)
                r = np.where(g + g2 > .4, .24, r)
                h = h + g * 5e-4
            if rib is not None:
                m, cc = rib(c)
                col = mixc(col, cc, m)
                r = np.where(m > .5, .38, r)
                h = h + blurs(m, .8) * 8e-4
            return dict(col=col, rough=r, h=h)

        return f

    # ---- arms: painted with a black lace glove
    def glove(c):
        t = (c.P - el) @ fa
        x, y, _ = frame(fa, (0, 0, 1))
        o = c.P - el - t[..., None] * fa
        a = np.arctan2(o @ y, o @ x) / (2 * pi)
        z = drawn(
            256, 256, lambda g: [
                at(g, x_, y_, 26, 0, 1, mo.rosehead, k)
                for k, (x_, y_) in enumerate(((40, 40), (168, 40), (104, 120), (232, 120), (40, 200), (168, 200)))
            ] + [
                at(g, x_, y_, 30, b, 1, mo.rleaf, 1., .32)
                for x_, y_, b in ((70, 52, .6), (12, 58, 2.4), (200, 56, .6), (140, 60, 2.5), (134, 134, .5),
                                  (76, 138, 2.6), (70, 214, .6), (12, 216, 2.5), (198, 214, .5), (140, 218, 2.6))
            ], 2)
        u = ((a % 1) * 3 % 1 * 255).astype(np.float32)
        v = ((t * 7.5) % 1 * 255).astype(np.float32)
        m = cv2.remap(z, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        g = np.minimum(np.abs(((a * 40 + t * 170) % 1) - .5), np.abs(((a * 40 - t * 170) % 1) - .5))
        m = np.maximum(m,
                       smooth(.16, .08, g) * .75) * smooth(.052, .058, t)
        m = np.maximum(m, np.exp(-((t - .056) / .004)**4))
        return m, (.035, .028, .038)

    g = .022
    m1 = seg(
        sk, (.06, 1.28, -.12), (.36, 1.74, .10), .0052, [(sh + ua * .034, -ua, .012), (el - ua * .026, ua, .012)],
        extra=lambda c: setattr(c, 'd', np.maximum(c.d,
                                                   c.dcone(sh, el, .068, .060).astype(np.float32))))
    m2 = seg(
        sk, (.24, 1.08, -.09), (.56, 1.52, .36), .0044, [(el + fa * .024, -fa, .010)], .6,
        extra=lambda c: setattr(c, 'd', np.maximum(c.d,
                                                   c.dcone(el, hd + fa * .25, .060, .11).astype(np.float32))))
    p = sculpted(
        K, 'uarmL', None, 620, 0, (2, 2, 222, 222), 'porcelain', one('armL'),
        limb(rims=((sh + ua * .034, ua, .016), (el - ua * .026, -ua, .012)), seed=2), mesh=m1)
    mirp(K, p)
    p = sculpted(
        K, 'farmL', None, 1500, 0, (2, 230, 330, 470), 'porcelain', one('foreL'),
        limb(rib=glove, rims=((el + fa * .024, fa, .012), ), seed=3), mesh=m2)
    mirp(K, p)
    # ---- legs: satin shoes, ribbons crossed to the knee
    fd = unit(P_('toeL') - an)

    def ribbon(c):
        t = (c.P - an) @ -ca
        o = c.P - an + t[..., None] * ca
        x, y, _ = frame(ca, (0, 0, 1))
        a = np.arctan2(o @ y, o @ x)
        m = np.zeros(t.shape, np.float32)
        [m.__iadd__(np.exp(-((((t * 17 + s * a / (2 * pi) * 1.) % 1) - .5) / .155)**6)) for s in (-1, 1)]
        m = np.clip(m, 0, 1) * (t < .27) * (t > -.0)
        m = np.maximum(m, np.exp(-((t - .274) / .0085)**6))
        return m, (.42, .018, .040)

    def shoe(c):
        t = (c.P - an) @ -ca
        m = smooth(.012, .004, t + .10 * ((c.P - an) @ fd) * ((c.P - an) @ fd > 0) * 0)
        return m, mixc((.36, .012, .030), (.60, .040, .068), np.clip(.5 + .3 * tfbm(c.H, c.W, 2., 12), 0, 1))

    m3 = seg(sk, (-.02, .80, -.16), (.26, 1.32, .14), .0062, [(hp + th * .02, -th, .02), (kn - th * .036, th, .014)])
    m4 = seg(sk, (.04, .40, -.14), (.26, .88, .14), .0052, [(kn + ca * .034, -ca, .014), (an - ca * .014, ca, .010)])
    tp = P_('toeL') + fd * .070
    m5 = seg(
        sk, (.04, .24, -.14), (.32, .48, .26), .0044, [(an + ca * .012 + (0, .028, 0), -ca, .010)], 1.1, extra=lambda c:
        (
            c.cone(an + fd * .030 + (0, -.016, 0),
                   P_('toeL') + fd * .020 + (0, .004, 0), .031, .031, .016),
            c.cone(P_('toeL') + fd * .020 + (0, .004, 0), tp, .0315, .0225, .012)))
    p = sculpted(
        K, 'thighL', None, 700, 0, (230, 2, 450, 222), 'porcelain', one('thighL'),
        limb(rims=((kn - th * .036, -th, .014), ), seed=4), mesh=m3)
    mirp(K, p)
    p = sculpted(
        K, 'shinL', None, 760, 0, (338, 230, 560, 470), 'porcelain', one('shinL'),
        limb(rib=ribbon, rims=((kn + ca * .034, ca, .014), ), seed=5), mesh=m4)
    mirp(K, p)
    p = sculpted(
        K, 'footL', None, 560, 0, (458, 2, 640, 222), 'porcelain', one('footL'), limb(rib=shoe, seed=6), mesh=m5)
    mirp(K, p)
    for n, c, r, b in (('s', sh + ua * .012, .041, 'armL'), ('e', el, .0300, 'foreL'), ('h', hp + (.004, -.012, 0),
                                                                                        .066, 'thighL'),
                       ('k', kn + (0, 0, .004), .0440, 'shinL'), ('a', an + (0, .012, -.002), .0290, 'footL')):
        for s, mm in ((1, 1.), (-1, M_)):
            part(K, f'j{n}{s}', ball(c * mm, r, 14, 10), 0, BR, 'metal', one(b if s > 0 else mirb(b)))
    # ---- torso: a laced bodice in crimson over glazed shoulders
    wa = P_('spine') + (0, .045, 0)
    nk = P_('neck')

    def chest(c):
        x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]
        d = porcelain(c, (.90, .875, .86), 7, 1., grime=.7)
        col, r, h = d['col'], d['rough'], d['h']
        top = np.where(
            z > -.005, 1.245 + UP + .022 * np.exp(-((np.abs(x) - .066) / .036)**2) - .016 * np.exp(-(x / .016)**2),
            1.255 + UP - .03 * np.exp(-(x / .06)**2))
        m = smooth(.0008, -.0008, y - top)
        n = tfbm(c.H, c.W, 2.1, 13)
        dm = drawn(
            128, 128, lambda g: (
                at(g, 64, 60, 34, 0, 1, mo.rosehead, 2), [
                    at(g, 64 + np.cos(b) * 34, 60 + np.sin(b) * 34, 24, b, 1, mo.rleaf, 1., .34)
                    for b in (.5, 2.6, -.6, -2.5)
                ]), 2)
        D = cv2.remap(
            dm, ((np.arctan2(x, z) * 2.4) % 1 * 127).astype(np.float32), ((y * 11) % 1 * 127).astype(np.float32),
            cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        bod = mixc(mixc((.30, .008, .024), (.52, .022, .048), np.clip(.5 + .25 * n, 0, 1)), (.66, .09, .11), D * .45)
        a = np.arctan2(x, z + .02)
        bn = sum(np.exp(-(((np.abs(a) - b) * .10) / .0034)**4) for b in (.34, .72, 1.15, 1.6, 2.05, 2.5))
        bod = mixc(bod, (.24, .008, .020), bn * .75)
        col = mixc(col, bod, m)
        r = np.where(m > .5, .36 - .10 * D, r)
        h = h * (1 - m) + m * (bn * 7e-4 + D * 1e-4)
        e = np.exp(-((y - top) / .0036)**4)
        col = mixc(col, GOLD, e)
        r = np.where(e > .5, .24, r)
        h = h + e * 9e-4
        lc = (np.abs(x) < .017) * (z > 0) * m
        q_ = (y * 1000) % 19. / 19.
        X = np.zeros_like(x)
        for s in (-1, 1):
            X = np.maximum(X, np.exp(-((x * s - (q_ - .5) * .030) / .0016)**4))
        col = mixc(col, (.10, .006, .014), lc * .8)
        col = mixc(col, (.80, .58, .24), lc * X)
        h = h - lc * 6e-4 + lc * X * 1.4e-3
        return dict(col=col, rough=r, h=h)

    m6 = seg(
        sk, (-.18, 1.34, -.15), (.18, 1.80, .19), .0058, [
            (wa, (0, -1, 0), .020),
            (nk + (0, .012, .0), (0, 1, .12), .012),
        ], extra=lambda c: [
            setattr(
                c, 'd',
                smax(
                    c.d,
                    np.minimum(((c.G -
                                 (sh + ua * .010) * m_) @ (ua * m_)), c.G[:, 0] * s_ - .112).astype(np.float32), .014))
            for s_, m_ in ((1, 1.), (-1, M_))
        ])
    sculpted(K, 'torso', None, 1500, 0, (568, 230, 900, 560), 'porcelain', one('chest'), chest, mesh=m6)
    m7 = seg(
        sk, (-.20, 1.10, -.17), (.20, 1.42, .17), .0075, [(wa - (0, .030, 0), (0, 1, 0), .016),
                                                          (hp - (0, .045, 0), (.6, -1, 0), .02),
                                                          ((hp - (0, .045, 0)) * M_, (-.6, -1, 0), .02)])
    sculpted(
        K, 'pelvis', None, 520, 0, (648, 2, 860, 222), 'porcelain', one('hips'), limb((.40, .016, .036), seed=9),
        mesh=m7)
    part(K, 'waist', ball(wa - (0, .016, .012), .072, 16, 10, (1.05, .75, .82)), 0, BR, 'metal', one('hips'))
    part(K, 'nj', ball(nk + (0, .030, .002), .034, 14, 9), 0, BR, 'metal', one('chest'))
    # ---- the head: painted like a doll, lacquered hair
    HV, HF, u, I = hb.sub(
        lambda q: all(hb.BW['head'][j] + hb.BW['jaw'][j] > .30 for j in q) and min(hb.Z[j] for j in q) > 1.388)
    isl = [hb.VT[hb.FT[i]].mean(0) for i in I]
    HF = [f for f, t in zip(HF, isl) if not (t[0] > .74 and t[1] < .145)]
    uq = np.array(sorted({j
                          for f in HF
                          for j in f}))
    mp = {j: i
          for i, j in enumerate(uq)}
    HV = HV[uq]
    HF = [tuple(mp[j] for j in f) for f in HF]
    hv, hf = hb.catclark(HV, HF, n=1)
    gv = lambda V: hb.G(V) + (0, UP, 0)
    ey = hb.J['l-eye'][2] + UP
    T = tris(HF)
    v, f = coarse(gv(HV), T, 1700, 3)
    uvh = lambda Q: np.stack([
        .5 + .5 * np.sin(np.clip(np.arctan2(Q[:, 0], Q[:, 2] + .03), -2.1, 2.1) * .70) / np.sin(1.47),
        np.clip((ey + .115 - Q[:, 1]) / .27, .004, .996)
    ], 1)

    def face(c):
        x, y, z = c.P[..., 0], c.P[..., 1] - ey, c.P[..., 2]
        d = porcelain(
            c, (.93, .90, .88), 17, 1.15, grime=.7,
            keep=1 - np.exp(-((x / .030)**2 + ((y + .068) / .018)**2)**2) - 0 * x)
        col = d['col']
        ax = np.abs(x)
        ex = ax - EYE[0]
        col = mixc(col, (.90, .33, .34), .62 * np.exp(-(((ax - .044) / .0155)**2 + ((y + .036) / .0135)**2)))
        sh = np.exp(-((ex / .026)**2 + ((y - .002) / .016)**2))
        col = mixc(col, (.30, .055, .09), sh * .62)
        lid = np.exp(-((y - .0095 + .5 * np.maximum(ex - .010, 0) * .6) / .0017)**2) * (np.abs(ex) < .022)
        col = mixc(col, (.020, .012, .020),
                   np.clip(lid, 0, 1) * .95)
        for k in range(5):
            a = .25 + .42 * k
            bx, by = .0175 * np.cos(a), -.010 - .010 * np.sin(a)
        for k in range(6):
            x0 = -.013 + .0062 * k
            l = .0085 + .003 * np.sin(k)
            col = mixc(
                col, (.02, .012, .02),
                np.exp(-((ex - x0 - .25 * (-.0105 - y) * (k - 2.5) * .3) / .0008)**2) * (y < -.0095) *
                (y > -.0095 - l) * .92)
            col = mixc(
                col, (.02, .012, .02),
                np.exp(-((ex - x0 * 1.15 - .45 * (y - .010) * (k - 2.2) * .35) / .0009)**2) * (y > .0095) *
                (y < .012 + l * 1.1) * .92)
        br = np.exp(-((y - .0265 - .0045 * np.cos((ax - .036) * 80)) / .0014)**2) * (ax > .016) * (ax < .052)
        col = mixc(col, (.045, .026, .04), br * .9)
        lp = np.exp(-((x / .0112)**2 + ((y + .0692) / .0070)**2)**2)
        col = mixc(col, (.52, .018, .045), lp * .93)
        col = mixc(col, (.10, .004, .012),
                   np.exp(-((y + .0690) / .0008)**2) * (ax < .0125) * .9)
        for s, t0_ in ((1, 1.), (-1, .6)):
            xx = s * (EYE[0] + .003)
            tl = np.clip((-.012 - y) / (.040 * t0_), 0, 1)
            col = mixc(
                col, (.55, .02, .05),
                np.exp(-((x - xx - .0012 * np.sin(y * 220)) / .0012)**4) * (y < -.010) * (tl < 1) * .85)
        hr = smooth(.0, .012, (y - .066) + .9 * np.maximum(ax - .030, 0) * (ax < .075) - .010 * np.cos(ax * 70))
        hr = np.maximum(hr,
                        smooth(.02, .04, ax - .060 - .4 * (y - .0)) * (z < .045))
        hr = np.maximum(hr, (z < -.005) * 1. * (y > -.075))
        st = .5 + .5 * np.sin((np.arctan2(x, z - .01) * 46 + y * 60))
        col = mixc(col, mixc((.014, .010, .016), (.085, .068, .094), st**2), hr)
        r = np.where(hr > .5, .14 + .14 * st, np.where(lp > .5, .12, d['rough']))
        return dict(col=col, rough=r, h=d['h'] * (1 - hr) + hr * st * 4e-4)

    p = K.add(
        'head', (gv(hv), tris(hf), None), (v, f, uvh(v)), 0, (522, 568, 1020, 896), 'porcelain', one('head'),
        paint=face, cast=.012, over=lambda Q: np.hypot(Q[:, 0], Q[:, 2] + .03))
    n0, _ = fastnormals(v, f)
    p.ln0 = n0
    loc = (A(0, ey, 0), np.eye(3), 1.)
    e = hb.G(hb.J['l-eye'][None])[0] + (0, UP, 0)
    for s in (-1, 1):
        V, F, uv = ball(e * (s, 1, 1) + (0, 0, .002), .0182, 16, 11, (1.02, 1., .9))
        r_ = np.hypot(V[:, 0] - e[0] * s, V[:, 1] - e[1])
        fr = V[:, 2] > e[2] + .006
        g_ = np.where(fr,
                      np.exp(-(r_ / .0062)**4) * 0 + np.exp(-((r_ - .0058) / .0028)**2) * 5., 0)
        part(
            K, f'eye{s}', (V, F, np.full((len(V), 2), .45)), 0, PG, 'plain', one('head'),
            np.where((g_ > .6)[:, None], (1.2, .02, .03),
                     np.where((r_ < .0036)[:, None] & fr[:, None], (.02, .01, .02), (.62, .54, .52))), glow=g_, aok=.0)
    hc = P_('head')
    top = A(0, ey + .118, -.028)
    c_ = Clay((-.14, ey - .10, -.19), (.14, ey + .24, .16), .0055)
    c_.ell((0, ey + .030, -.012), (.094, .107, .108))
    c_.cut(c_.dell((0, ey - .030, .10), (.088, .098, .070)), .012)
    c_.cut(-(c_.G[:, 1] - (ey - .050 - .055 * np.clip((-.02 - c_.G[:, 2]) / .05, 0, 1))), .02)
    c_.ell(top + (0, .036, -.022), (.050, .046, .050), .018)
    for i in range(14):
        b = i * 2 * pi / 14
        P = [
            top + A(np.sin(b) * .012, .074,
                    np.cos(b) * .012 - .022), top + A(np.sin(b) * .047, .050,
                                                      np.cos(b) * .047 - .022),
            top + A(np.sin(b + .5) * .050, .020,
                    np.cos(b + .5) * .050 - .022)
        ]
        c_.join(c_.dpath(catmull(P, 7), .0075), .007)
    for i in range(22):
        b = lerp(-2.6, 2.6, i / 21)
        P = [
            A(np.sin(b) * .050, ey + .128,
              np.cos(b) * .046 - .022),
            A(np.sin(b) * .092, ey + .085,
              np.cos(b) * .098 - .016),
            A(np.sin(b * 1.05) * .100, ey + .030,
              np.cos(b * 1.05) * .108 - .014)
        ]
        c_.join(c_.dpath(catmull(P[::-1], 7), .0080), .007)
    m8 = c_.mesh(.7)
    v, f = coarse(*m8, 1300, 4)
    p = K.add(
        'hair', (v, f, None), (
            v, f,
            np.stack([np.abs((np.arctan2(v[:, 0], v[:, 2] + .02) * 1.6) % 2 - 1),
                      np.abs((v[:, 1] * 5) % 2 - 1)], 1)), 0, BK, 'porcelain', one('head'))
    n0, _ = fastnormals(v, f)
    p.ln0 = n0
    for i, b in enumerate(np.linspace(-1.25, 1.25, 9)):
        o = A(np.sin(b) * .080, ey + .098 - .010 * abs(b), np.cos(b) * .074 - .016)
        l = .052 + .030 * np.cos(b * 1.2)
        d = unit(A(np.sin(b) * .35, 1,
                   np.cos(b) * .18))
        x = unit(np.cross(d, A(np.sin(b), 0, np.cos(b))))
        P = np.array([[
            o + d * l * t + x * w * .5 * u + unit(A(np.sin(b), 0, np.cos(b))) * .0022 * z
            for u, z in ((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))
        ] for t, w in ((0, .0095), (.96, .0085), (1., .006))])
        part(K, f'comb{i}', P, 0, SI, 'metal', one('head'), (1.1, 1.1, 1.15))
    part(
        K, 'cband',
        tubeP([
            A(np.sin(b) * .083, ey + .096 - .010 * abs(b),
              np.cos(b) * .077 - .016) for b in np.linspace(-1.45, 1.45, 18)
        ], .0062, 7, flat=1.4, up=Y), 0, BR, 'metal', one('head'))
    # ---- the skirt
    hy = P_('hips')[1] + .03
    H = one('hips')

    def frill(name, r0, r1, dy, dr, n, m, k, am, u_, rect, kind, tint, paint=None, seed=1):
        a = np.linspace(0, 2 * pi, m + 1)
        rg = np.random.default_rng(seed)
        ja = np.cumsum(rg.normal(0, .05, m + 1))
        ja -= np.linspace(0, ja[-1], m + 1)
        P = []
        for t in np.linspace(0, 1, n):
            r = r0 + (r1 - r0) * t
            w = am * t**.8
            P.append(np.stack([np.sin(a) * r, hy + dy - dr * t**1.7 + w * np.sin(k * a + ja * 3),
                               np.cos(a) * r], 1))
        P = np.array(P)
        N = gridN(P, True)
        N = N if N[..., 1].mean() > 0 else -N
        trim(K, name, P, N, np.linspace(0, u_, m + 1), 0, rect, H, tint, np.linspace(0, 1, n), kind)

    frill('tu0', .085, .575, .018, .055, 5, 192, 30, .020, 6, PG, 'paper', (1.05, 1.02, .98), seed=1)
    frill('tu1', .085, .605, .004, .080, 5, 168, 24, .024, 5, LC, 'lace', (.92, .88, .86), seed=2)
    frill('tu2', .085, .530, -.030, .090, 5, 168, 26, .022, 5, PG, 'paper', (.62, .56, .52), seed=3)
    frill('tu3', .085, .560, -.050, .120, 5, 144, 22, .026, 5, LC, 'lace', (.42, .020, .045), seed=4)
    frill('tu4', .085, .460, -.085, .120, 4, 120, 18, .022, 4, LC, 'lace', (.16, .13, .16), seed=5)
    part(
        K, 'belt',
        lathe([(.098, hy + .012), (.106, hy + .020), (.106, hy + .036), (.100, hy + .044)], 28, c=(0, 0, -.010)), 0, BR,
        'metal', H)
    for i in range(12):  # knives sewn under the hem
        a = i * 2 * pi / 12 + .13
        d = A(np.sin(a), 0, np.cos(a))
        x = A(np.cos(a), 0, -np.sin(a))
        P = []
        for t in np.linspace(0, 1, 9):
            w = .030 * (1 - t)**.65 * (1 - .25 * np.cos(t * 3)) + .0008
            c = d * (.44 + .40 * t) + x * (.11 * t**2) + A(0, hy - .050 - .030 * t + .045 * t * t, 0)
            P.append(
                np.stack([
                    c - x * w, c - x * w * .2 + (0, .0045 * (1 - t), 0), c + x * w * .8,
                    c - x * w * .2 - (0, .0045 * (1 - t), 0), c - x * w
                ]))
        part(K, f'kn{i}', np.array(P), 0, SI, 'metal', H, (1.15, 1.15, 1.2))
        part(K, f'kr{i}', ball(d * .445 + (0, hy - .050, 0), .014, 8, 6), 0, BR, 'metal', H)
    # ---- her key, and the turntable she still stands on
    B_ = one('chest')
    kc = A(0, P_('chest')[1] + .055, -.105)
    part(
        K, 'ks',
        tubeP([kc + (0, 0, .03), kc - (0, 0, .050), kc - (0, 0, .052), kc - (0, 0, .070)], [.0075, .0075, .012, .012],
              10), 0, BR, 'metal', B_)
    for s in (-1, 1):
        part(
            K, f'kb{s}',
            tubeP([
                kc + A(s * (.034 + .030 * np.cos(b)), .024 * np.sin(b) + .004 * np.cos(b), -.064)
                for b in np.linspace(0, 2 * pi, 19)
            ], .0066, 7, caps=False, up=A(0, 0, 1)), 0, BR, 'metal', B_)
    S_ = one('spin')
    part(
        K, 'spd',
        tubeP([(0, .09, 0), (0, .20, 0), (0, .21, 0), (0, .235, 0), (0, .245, 0), (0, .36, 0)],
              [.017, .017, .030, .030, .015, .013], 12), 0, BR, 'metal', S_)
    R_ = one('root')
    gear = lambda a: 1 + .07 * np.clip(np.cos(a * 18) * 3, -1, 1)
    part(
        K, 'gear',
        lathe([(.0, .0), (.335, .0), (.350, .008), (.350, .040), (.335, .048), (.285, .048)], 144,
              flute=lambda a: np.where(True, gear(a), 1)), 0, BR, 'metal', R_)
    part(
        K, 'dsk',
        lathe([(.300, .046), (.292, .058), (.240, .064), (.225, .074), (.150, .082), (.135, .096), (.085, .102),
               (.070, .118), (.045, .132), (.040, .150), (.022, .158), (.0, .158)], 32), 0, BR, 'metal', R_)
    for i in range(9):
        a = i * 2 * pi / 9
        part(K, f'pn{i}', ball(A(np.sin(a) * .262, .066,
                                 np.cos(a) * .262), .013, 8, 6), 0, SI, 'metal', R_)
    finish(K, dict(h=2.05), rays=40)
    print('dancer', round(time.time() - t0, 1))
    return K

if __name__ == '__main__':
    build()
