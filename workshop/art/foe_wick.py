from foekit import *

def build():
    K = Kit('wick', 1024, 1, base=(.3, .25, .2))
    q = np.random.default_rng(3)
    K.bone('root', (0, 0, 0))
    K.bone('body', (0, .40, 0), 'root')
    IR = swatch(K, 0, (772, 520, 1020, 768), iron)
    BR = swatch(K, 0, (772, 772, 1020, 1020), brass)
    # ---- a candle that has burned for years: slumped, ribbed with runs, hollowed from inside
    c = Clay((-.30, .27, -.29), (.30, 1.07, .31), .0052)
    a = np.arctan2(c.G[:, 0], c.G[:, 2])
    y = c.G[:, 1]
    r = np.hypot(c.G[:, 0], c.G[:, 2] * 1.04)
    lean = .030 * np.sin(y * 4)
    x = c.G[:, 0] - lean * .5
    r = np.hypot(x, c.G[:, 2] * 1.04)
    R = np.interp(
        y, [.30, .335, .38, .46, .58, .70, .80, .88, .93, .965, .985],
        [.150, .196, .205, .184, .172, .163, .158, .163, .166, .150, .120
         ]) * (1 + .045 * np.sin(3 * a + y * 6) + .030 * np.sin(7 * a - y * 9))
    top = .955 + .028 * np.sin(2 * a + 1) + .014 * np.sin(5 * a)
    c.d = np.maximum((r - R) * .86, np.maximum(y - top, .305 - y)).astype(np.float32)
    c.d = blur3(c.d.reshape(c.n), 1.2).ravel()
    c.cut(c.dell((.012, 1.00, 0), (.118, .075, .112)), .02)  # the melted well
    for i in range(26):  # runs of tallow
        t = q.uniform(0, 2 * pi)
        fr = abs(((t + pi) % (2 * pi)) - pi)
        y0 = q.uniform(.80, .95) if fr > .9 else q.uniform(.90, .96)
        l = q.uniform(.12, .52) if fr > .9 else q.uniform(.05, .12)
        w = q.uniform(.011, .021)
        P = []
        tt = t
        for k in range(7):
            s = k / 6
            yy = y0 - l * s
            rr = np.interp(yy, [.30, .38, .58, .80, .93], [.196, .203, .171, .158, .164]) * (
                1 + .045 * np.sin(3 * tt + yy * 6) + .03 * np.sin(7 * tt - yy * 9))
            tt += q.normal(0, .05)
            P.append((np.sin(tt) * rr + .030 * np.sin(yy * 4) * .5, yy, np.cos(tt) * rr / 1.04))
        c.join(c.dpath(P, np.interp(np.linspace(0, 1, 7), [0, .2, .8, 1.], [w * .7, w * .75, w * .9, w * 1.5])), .016)
    for i in range(9):
        t = i * 2 * pi / 9 + q.normal(0, .2)
        c.join(
            c.dcone((np.sin(t) * .17, .36, np.cos(t) * .17),
                    (np.sin(t) * .205, .292 - .0 * q.random(), np.cos(t) * .205), .030, .016), .03)
    # brow, cheeks, sockets
    for s in (-1, 1):
        c.join(
            c.dpath([(s * .022, .800, .170), (s * .070, .838, .168), (s * .122, .808, .130), (s * .140, .755, .108)],
                    [.018, .026, .024, .014]), .022)
        c.join(c.dell((s * .088, .655, .140), (.042, .034, .030)), .03)
        c.cut(c.dell((s * .066, .752, .175), (.040 if s < 0 else .046, .052 if s < 0 else .062, .085)), .012)
        c.join(
            c.dpath([(s * .052, .812, .172), (s * .050, .775, .186), (s * .056, .728 + .012 * s, .180)],
                    [.010, .0075, .0105]), .008)
    c.join(c.dpath([(0, .790, .172), (.004, .725, .196), (.0, .690, .200)], [.014, .017, .021]), .022)
    # a mouth that tore open, webbed with wax
    mo_ = [(-.098, .628), (-.060, .598), (-.02, .612), (.02, .600), (.062, .612), (.100, .640)]
    c.cut(
        c.dpath([(x, y_ - .012, .185 - 1.0 * x * x) for x, y_ in mo_], [.016, .036, .046, .047, .036, .016]) * .9, .012)
    c.cut(c.dell((0, .60, .09), (.095, .055, .095)), .02)
    c.cut(c.dell((0, .74, .05), (.105, .105, .085)), .03)
    for i in range(11):
        x = -.086 + .0175 * i + q.normal(0, .003)
        yt = np.interp(x, [p[0] for p in mo_], [p[1] for p in mo_]) + .026
        yb = yt - .082 + .10 * abs(x)
        z = .181 - 1.0 * x * x
        m = q.random() < .35
        c.join(
            c.dpath([(x, yt + .01, z), (x + q.normal(0, .003), lerp(yt, yb, .45), z + .003),
                     (x + q.normal(0, .004), lerp(yt, yb, .62) if m else yb - .012, z)],
                    [.0095, .0042, .0030 if m else .0085]), .007)
    c.noise(.0011, 38, 2, 2)

    def inside(P):
        x, y_, z = P[..., 0], P[..., 1], P[..., 2]
        e = np.maximum(
            np.exp(-(((np.abs(x) - .066) / .050)**2 + ((y_ - .752) / .062)**2)**2),
            np.exp(-((x / .105)**2 + ((y_ - .600) / .052)**2)**2))
        rr = np.hypot(x, z * 1.04)
        R_ = np.interp(y_, [.30, .38, .58, .80, .93], [.196, .203, .171, .158, .164])
        return e * np.clip((R_ - .018 - rr) / .030, 0, 1)

    def paint(k):
        d = inside(k.P)
        n = p3(k.P, 14, 3)
        n2 = p3(k.P, 60, 4, 2)
        y_ = k.P[..., 1]
        cu = np.clip(k.curv * 2.2, -1, 1)
        col = mixc((.60, .43, .235), (.90, .83, .665), np.clip(.60 + .22 * n + .6 * cu, 0, 1))
        col = mixc(col, (.965, .925, .80),
                   np.clip(cu * 1.2 - .1, 0, 1) * .7)
        col = mixc(col, (.34, .17, .065),
                   np.clip((.72 - k.ao) * 1.9, 0, 1) * .85)
        so = np.clip((y_ - .86) / .10, 0, 1) * np.clip(.5 + .5 * n, 0, 1)
        col = mixc(col, (.085, .06, .045), so * .62)
        col = mixc(col, (.16, .12, .09),
                   np.clip((.36 - y_) / .06, 0, 1) * .6)
        col = mixc(col, (1., .56, .17), d)
        col = mixc(col, (1., .86, .52), np.clip(d * 1.6 - .8, 0, 1))
        w = np.exp(-((np.hypot(k.P[..., 0] - .012, k.P[..., 2]) / .10)**2)) * np.clip((y_ - .90) / .02, 0, 1)
        col = mixc(col, (.98, .72, .32), w * .8)
        return dict(col=col, rough=np.clip(.34 + .10 * n - .10 * cu + .25 * so, .16, .9), h=n2 * 9e-5)

    sculpted(
        K, 'body', c, 3400, 0, (4, 4, 1020, 512), 'wax', one('body'), paint, cast=.02, smooth_=.7,
        glow=lambda V: np.clip(inside(V) * 3.3, 0, 3.2) + np.interp(V[:, 1], [.5, .85, .96], [.02, .10, .55]))
    P = catmull([(.012, .925, 0), (.014, .985, .0), (.022, 1.025, .003), (.040, 1.060, .0)], 9)
    part(
        K, 'wick', tubeP(P, np.linspace(.0105, .0065, 9), 6, twist=5.), 0, (772, 520, 800, 560), 'cloth', one('body'),
        (.20, .15, .12), glow=np.concatenate([np.repeat([0, 0, 0, 0, 0, .6, 2., 4., 6.], 7), [0, 6.]]))
    # ---- the chamberstick he wears for a skirt
    B = one('body')
    prof = [(.150, .330), (.168, .322), (.172, .306), (.120, .292), (.118, .286), (.215, .284), (.262, .300),
            (.272, .316), (.281, .318), (.284, .309), (.272, .292), (.220, .270), (.120, .262), (.05, .262), (.0, .262)]
    part(K, 'dish', lathe(prof, 30, flute=lambda a: 1 + .012 * np.cos(a * 15)), 0, BR, 'metal', B)
    a_ = np.linspace(-.6, 2 * pi - 2.2, 22)
    part(
        K, 'loop',
        tubeP([(.0, .300 + np.sin(b) * .058 - .02, -.330 - np.cos(b) * .058) for b in np.linspace(-2.6, 2.6, 22)],
              np.linspace(.0105, .0085, 22), 8, flat=.7, up=A(1, 0, 0)), 0, BR, 'metal', B)
    part(
        K, 'thumb',
        tubeP([(0, .330, -.262), (0, .345, -.300), (0, .338, -.345)], [.020, .022, .013], 8, flat=.35, up=A(1, 0, 0)),
        0, BR, 'metal', B)
    # ---- wrought limbs
    for S, s in (('L', 1), ('R', -1)):
        hip = K.bone('leg' + S, (s * .075, .30, 0), 'body')
        kn = K.bone('shin' + S, (s * .140, .185, .055), 'leg' + S)
        ft = A(s * .105, .030, -.005)
        sh = K.bone('arm' + S, (s * .170, .66, .02), 'body')
        el = K.bone('fore' + S, (s * .305, .545, .06), 'arm' + S)
        hd = A(s * .335, .450, .205)

        def rod(n, a, b, r, bo, bend=(0, 0, 0)):
            P = catmull([a, (a + b) / 2 + A(*bend), b], 12)
            part(K, n + S, tubeP(P, r, 4, twist=7.), 0, IR, 'metal', one(bo), s=6.)

        rod('th', hip, kn, .0165, 'leg' + S, (s * .018, 0, .008))
        rod('sh', kn, ft, .0155, 'shin' + S, (s * .006, 0, -.016))
        rod('ua', sh, el, .0145, 'arm' + S, (0, -.022, 0))
        rod('fa', el, hd, .0140, 'fore' + S, (s * .012, -.010, .0))
        for n, p, r, b in (('k', kn, .024, 'shin' + S), ('h', hip, .026, 'leg' + S), ('e', el, .021, 'fore' + S),
                           ('s', sh, .027, 'arm' + S)):
            part(K, 'j' + n + S, ball(p, r, 10, 7), 0, BR, 'metal', one(b))
        # clawed foot, like the foot of a church candlestick
        for k in range(4):
            b = (-.75 + .75 * k) if k < 3 else pi
            b = b + s * .12
            d = A(np.sin(b), 0, np.cos(b))
            l = .105 if k < 3 else .062
            part(
                K, f'toe{S}{k}',
                tubeP(
                    catmull([
                        ft + (0, .012, 0), ft + d * l * .45 + (0, .018, 0), ft + d * l * .85 +
                        (0, -.004, 0), ft + d * l * 1.05 + (0, -.026, 0)
                    ], 8), [.0135, .0140, .0145, .0140, .0125, .0100, .0065, .001], 6), 0, IR, 'metal', one('shin' + S),
                s=6.)
        part(
            K, 'an' + S,
            lathe([(.0, .050), (.018, .046), (.023, .036), (.018, .026), (.0, .020)], 10, c=(ft[0], 0, ft[2])), 0, BR,
            'metal', one('shin' + S))
        V, F, uv = ball(hd, .043, 12, 9, (1.05, 1.15, .9))
        n, _ = vnormals(V, F)
        V = V + n * (.006 * np.sin(V @ A(60, 40, 50)) + .004 * np.sin(V @ A(-90, 70, 30)))[:, None]
        part(
            K, 'palm' + S, (V, F, np.stack([uv[:, 0] * .20 + .40, uv[:, 1] * .30 + .3], 1)), 0, (4, 4, 1020, 512),
            'wax', one('fore' + S), (1., .96, .88), glow=.05)
        for k in (-1, 0, 1):
            b = k * .55
            d = A(np.sin(b) * 1., -.10, np.cos(b))
            p = hd + d * .034 + A(0, .0, .0)
            part(
                K, f'cl{S}{k}',
                tubeP(
                    catmull([p, p + d * .070 + (0, .018, 0), p + d * .125 + (0, .002, 0), p + d * .150 + (0, -.048, 0)],
                            9), [.0115, .0120, .0125, .0118, .0105, .0088, .0065, .004, .0006], 6), 0, IR, 'metal',
                one('fore' + S), s=6.)
        k = 1
        b = s * -1.75
        d = A(np.sin(b), -.05, np.cos(b))
        p = hd + d * .030
        part(
            K, f'clt{S}',
            tubeP(
                catmull([p, p + d * .040 + (0, .012, .012), p + d * .060 + (0, -.012, .045)], 7),
                [.0105, .0110, .0105, .0090, .0068, .004, .0006], 6), 0, IR, 'metal', one('fore' + S), s=6.)
    finish(K, dict(flame=[.040, 1.105, 0], h=1.05))
    return K

if __name__ == '__main__':
    build()
