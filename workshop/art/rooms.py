# the furniture of a house that has come undone
from kit import *

GOLD = (1.0, .98, .88)
DARK = (.55, .45, .42)

def face(S, P, lay, uv, tint=(1, 1, 1), glow=0., xf=ID, flip=False, cut=False, out=None):
    """one grid of points -> surface whose uv runs in metres along it"""
    P = np.asarray(P, float)
    n, m = P.shape[:2]
    V = P.reshape(-1, 3)
    a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))])
    b = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
    UV = np.stack([np.tile(a, n), np.repeat(b, m)], 1) * uv
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    if out is not None:
        flip = sum(float(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ np.array(out, float)) for f in F) < 0
    F = [f[::-1] for f in F] if flip else F
    S.add(V, F, UV, lay, tint, glow, xf, fix=False, cut=cut)

def jag(n, seed, amt):
    q = np.random.default_rng(abs(int(seed)))
    r = q.uniform(-1, 1, n)
    r = np.where(q.random(n) < .35, r * 1.9, r * .6)
    return r * amt

def wallrun(
        S, L, h, X, lay='paper', pan=1.05, crown=True, brk=0., seed=1, seg=.85, back='panel', th=.14, y0=0.,
        tint=(1, 1, 1), ends=True, uv=.40):
    """a length of wall along local x (0..L), inside facing +z: panelling, rail, paper, cornice, and a torn top where brk>0"""
    n = max(2, int(round(L / seg)) + 1)
    x = np.linspace(0, L, n)
    top = np.full(n, h) + (jag(n, seed, brk) if brk else 0)
    ny = max(2,
             int((h - pan - y0) / seg) + 1)
    if pan > y0:
        face(S, [[(a, b, .05) for a in x] for b in np.linspace(pan, y0, 2)], 'panel', uv, tint, xf=X, out=(0, 0, 1))
        box(
            S, L / 2, pan + .04, .05, L / 2, .045, .055, 'panel', X,
            np.array(tint) * 1.25, uv=uv, seg=1.7, skip=((0, -1), (0, 1), (2, -1)))
        box(
            S, L / 2, y0 + .10, .05, L / 2, .10, .05, 'panel', X,
            np.array(tint) * .9, uv=uv, seg=1.7, skip=((0, -1), (0, 1), (2, -1)))
    P = np.zeros((ny, n, 3))
    P[..., 0] = x
    t = np.linspace(1, 0, ny)[:, None]
    P[..., 1] = max(pan, y0) + (top - max(pan, y0)) * t
    face(S, P, lay, uv, tint, xf=X, out=(0, 0, 1))
    Q = np.zeros((ny + 1, n, 3))
    Q[..., 0] = x
    t = np.linspace(1, 0, ny + 1)[:, None]
    Q[..., 1] = y0 + (top - y0) * t
    Q[..., 2] = -th
    (face(S, Q, back, uv,
          np.array(tint) * .55, xf=X, out=(0, 0, -1)) if back else None)
    back = back or 'panel'
    R = np.zeros((2, n, 3))
    R[..., 0] = x
    R[..., 1] = top
    R[1, :, 2] = -th
    R[0, :, 2] = 0
    face(S, R, back, .6,
         np.array(tint) * .9, xf=X, out=(0, 1, 0))
    if ends:
        for s, a, tp in ((0, 0., top[0]), (1, L, top[-1])):
            face(
                S, [[(a, b, 0), (a, b, -th)] for b in np.linspace(tp, y0, 4)], back, uv,
                np.array(tint) * .7, xf=X, out=(-1 if s == 0 else 1, 0, 0))
    if crown and not brk:
        pr = [(0, -.42), (.05, -.42), (.06, -.32), (.16, -.20), (.20, -.10), (.26, -.08), (.26, 0), (0, 0)]
        face(
            S, [[(a, h + b, d) for a in x] for d, b in pr[::-1]], 'panel', uv,
            np.array(tint) * 1.35, xf=X, out=(0, -.4, 1))

def walls(
        S, pts, h, lay='paper', y=0., brk=None, seed=1, openings={}, col=True, crown=True, pan=1.05, tint=(1, 1, 1),
        seg=.85, back='panel'):
    """room outline walked with the inside on the left; openings {i:[(t0,t1,h)]}"""
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        a = np.array(a, float)
        b = np.array(b, float)
        d = b - a
        L = np.hypot(*d)
        yaw = np.arctan2(-d[1], d[0])
        X = T(a[0], y, a[1], yaw)
        bk = 0 if brk is None else brk[i]
        cur = 0
        for (s0, s1, oh) in sorted(openings.get(i, [])):
            if s0 - cur > .1:
                XX = T(*X.at(cur, 0, 0), yaw)
                wallrun(S, s0 - cur, h, XX, lay, pan, crown, bk, seed + i * 7, seg=seg, tint=tint, back=back)
            if col and s0 - cur > .1:
                c = X.at((cur + s0) / 2, 0, -.07)
                S.wall(c[0], c[2], (s0 - cur) / 2, .14, yaw, y - 1, h + 2)
            if oh < h - .2:
                XX = T(*X.at(s0, 0, 0), yaw)
                wallrun(S, s1 - s0, h, XX, lay, 0, crown, bk, seed + i * 7 + 3, y0=oh, seg=seg, tint=tint, back=back)
            cur = s1
        if L - cur > .1:
            XX = T(*X.at(cur, 0, 0), yaw)
            wallrun(S, L - cur, h, XX, lay, pan, crown, bk, seed + i * 7 + 5, seg=seg, tint=tint, back=back)
            if col:
                c = X.at((cur + L) / 2, 0, -.07)
                S.wall(c[0], c[2], (L - cur) / 2, .14, yaw, y - 1, h + 2)

def doorcase(S, x, z, y, w, h, yaw=0., lay='panel', tint=(1.3, 1.2, 1.15)):
    X = T(x, y, z, yaw)
    for s in (-1, 1):
        box(S, s * (w + .14), h / 2, 0, .14, h / 2, .20, lay, X, tint, bev=.03, seg=1.6)
        box(S, s * (w + .14), .20, 0, .18, .20, .24, lay, X, tint, bev=.03)
        box(S, s * (w + .14), h + .02, 0, .18, .10, .24, lay, X, tint, bev=.03)
    box(S, 0, h + .20, 0, w + .30, .14, .20, lay, X, tint, bev=.03, seg=1.6)
    box(S, 0, h + .40, 0, w + .42, .07, .28, lay, X, tint, bev=.02, seg=1.6)
    A = np.linspace(0, PI, 9)
    V = np.array([(0, h + .47, .12)] + [(np.cos(a) * w * .72, h + .47 + np.sin(a) * w * .42, .10) for a in A])
    S.add(V, [(0, i, i + 1) for i in range(1, 9)],
          np.stack([V[:, 0], -V[:, 1]], 1) * .5, lay, tint, xf=X, cut=True)
    lathe(
        S, [(.02, 0), (.14, .03), (.18, .12), (.10, .22), (.06, .24), (.11, .34), (0, .48)], 'brass',
        T(*X.at(0, h + .45 + w * .40, .08)), 8, GOLD)

def portrait(S, p, yaw, w=.62, h=.82, seed=0, roll=0., pitch=.10, face_=True):
    X = T(*p, yaw, 1, pitch, roll)
    q = np.random.default_rng(abs(int(seed)))
    f = .10
    for s in (-1, 1):
        box(S, s * (w + f * .3), 0, .03, f, h + f * 1.2, .05, 'brass', X, GOLD, uv=1., bev=.03, seg=2)
        box(S, 0, s * (h + f * .3), .03, w, f, .05, 'brass', X, GOLD, uv=1., bev=.03, seg=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lathe(
                S, [(.17, 0), (.15, .05), (.07, .08), (0, .09)], 'brass',
                T(*X.at(sx * (w + .03), sy * (h + .03), .05), yaw, 1, PI / 2), 8, GOLD)
    S.add([(-w, h, .015), (w, h, .015), (w, -h, .015), (-w, -h, .015)], [(0, 3, 2, 1)],
          [(0, 0), (1, 0), (1, 1), (0, 1)], 'velvet', (.40, .27, .18), xf=X, fix=False)
    if face_:
        c = q.uniform(.7, 1.)
        sh = [(-.78 * w, -h), (-.70 * w, -.50 * h), (-.42 * w, -.26 * h), (-.13 * w, -.16 * h), (.13 * w, -.16 * h),
              (.42 * w, -.26 * h), (.70 * w, -.50 * h), (.78 * w, -h)]
        V = np.array([(0, -.6 * h, .022)] + [(a, b, .022) for a, b in sh])
        S.add(
            V, [(0, (i + 1) % 8 + 1, i + 1) for i in range(8)], V[:, :2] * 1.2, 'velvet', (.10, .08, .10), xf=X,
            fix=False)
        t = np.linspace(0, 2 * PI, 14, endpoint=False)
        r = .27 * w / .62
        V = np.array([(0, .12 * h, .028)] + [(np.cos(a) * r * .82, .14 * h + np.sin(a) * r * 1.12, .028) for a in t])
        S.add(
            V, [(0, i + 1, (i + 1) % 14 + 1) for i in range(14)], V[:, :2] * 2, 'porcelain',
            np.array((.62, .55, .48)) * c, xf=X, fix=False)
        V = np.array([(0, .22 * h, .025)] + [(np.cos(a) * r * 1.18, .24 * h + np.sin(a) * r * 1.12, .025) for a in t])
        S.add(
            V, [(0, i + 1, (i + 1) % 14 + 1) for i in range(14)], V[:, :2] * 2, 'velvet', (.07, .05, .06), xf=X,
            fix=False)
        for k in range(3):
            a = q.uniform(-.5, .5)
            b = q.uniform(-.1, .35) * h
            S.add([(-r * .9, b, .034), (r * .9, b + a * r, .034), (r * .9, b + a * r + .03, .034),
                   (-r * .9, b + .022, .034)], [(0, 1, 2, 3)],
                  np.zeros((4, 2)) + .2, 'velvet', (.05, .03, .04), xf=X, cut=True)

def sconce(S, p, yaw, power=3.4, col=WARM):
    X = T(*p, yaw)
    lathe(S, [(.12, 0), (.13, .03), (.08, .06), (0, .08)], 'brass', T(*p, yaw, 1, PI / 2), 10, GOLD)
    for s in (-1, 1):
        tub(
            S, catmull([(0, 0, .04), (s * .10, -.10, .16), (s * .24, -.06, .22), (s * .26, .06, .22)], 7), .013,
            'brass', X, 5, GOLD)
        q = X.at(s * .26, .06, .22)
        lathe(
            S, [(.05, 0), (.055, .02), (.02, .03), (.026, .035), (.024, .19), (0, .185)], 'wax', T(*q), 6, uv=1.,
            glow=.35)
        S.flame(q + (0, .26, 0), .19, 0)
    S.light(X.at(0, .35, .45), col, power, 8.)

def chandelier(S, p, r=1.1, k=8, chain=3., power=9., tiers=1, crystals=True, rad=13.):
    p = np.array(p, float)
    X = T(*p)
    lathe(
        S, [(0, -.55), (.06, -.5), (.12, -.36), (.05, -.22), (.17, -.06), (.20, .05), (.08, .20), (.05, .42),
            (.10, .50), (.03, .60), (.03, .75)], 'brass', X, 12, GOLD)
    tub(S, [p + (0, .7, 0), p + (0, .7 + chain, 0)], .022, 'iron', m=5, uv=2)
    for t in range(tiers):
        R = r * (1 - .38 * t)
        y = .45 * t
        for i in range(k - 2 * t):
            a = i * 2 * PI / (k - 2 * t) + t * .3
            c, s = np.cos(a), np.sin(a)
            tub(
                S,
                catmull([(c * .12, y - .02, s * .12), (c * R * .45, y - .30, s * R * .45),
                         (c * R * .86, y - .16, s * R * .86), (c * R, y + .10, s * R)], 8), .016, 'brass', X, 5, GOLD)
            q = X.at(c * R, y + .10, s * R)
            lathe(
                S, [(.02, -.03), (.07, 0), (.075, .02), (.02, .03), (.026, .035), (.024, .22), (0, .215)], 'wax', T(*q),
                7, uv=1., glow=.35)
            S.flame(q + (0, .29, 0), .20, 0)
            if crystals:
                lathe(
                    S, [(0, -.30), (.035, -.20), (.02, -.08), (0, -.05)], 'glass', T(*q), 4, (1.3, 1.35, 1.5), glow=.5)
        tub(
            S, [(np.cos(a) * R * .86, y - .16, np.sin(a) * R * .86) for a in np.linspace(0, 2 * PI, 25)], .012, 'brass',
            X, 4, GOLD, caps=False)
    S.light(p + (0, .2, 0), WARM, power, rad)
    S.light(p + (0, -1.2, 0), WARM, power * .5, rad * .8)

def rug(S, x, z, y, hx, hz, yaw=0., tint=(1, 1, 1), lay='rug', fr=True):
    X = T(x, y, z, yaw)
    n, m = max(2, int(hx / .55)), max(2, int(hz / .55))
    P = [[(a * hx, .022 + .008 * np.sin(a * 5 + b * 7), b * hz) for a in np.linspace(-1, 1, n)]
         for b in np.linspace(-1, 1, m)]
    V = np.array(P).reshape(-1, 3)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
    UV = np.stack([V[:, 0] / hx * .5 + .5, V[:, 2] / hz * .5 * (round(max(1, hz / hx))) + .5], 1)
    S.add(V, F, UV, lay, tint, xf=X, up=True)

def curtain(S, x, y, z, yaw, w, h, tint=(1, 1, 1), lay='velvet', tie=0., folds=9, power=1.):
    X = T(x, y, z, yaw)
    n = 26
    P = []
    for t in np.linspace(0, 1, 9):
        pin = 1 - tie * np.sin(PI * min(1, t * 1.25))**2
        P.append([((-1 + 2 * u) * w * pin - (1 - pin) * w * (1 if tie >= 0 else -1), h * (1 - t),
                   .09 * np.sin(folds * 2 * PI * u) * (.5 + .5 * t) + .05 * np.sin(5 * u + t * 3))
                  for u in np.linspace(0, 1, n)])
    face(S, P, lay, .95, tint, xf=X, cut=True)
    tub(S, [(-w - .2, h + .03, .0), (w + .2, h + .03, .0)], .035, 'brass', X, 6, GOLD)

def tallwindow(S, x, y, z, yaw, w=.9, h=4.2, glow=2.2, col=(.62, .78, 1.2), cur=True, power=5.):
    lancet_window(S, x, y, z, w, h, yaw, glow, 'glass', 'panel', col, .75, .62)
    X = T(x, y, z, yaw)
    S.light(X.at(0, h * .55, 1.1), (.55, .72, 1.), power, 9.)
    S.window(x, y, z, yaw, w, h, (.62, .78, 1.15), 1., .66, (y + h * .5) / np.sin(.66) * 1.1 if y + h * .5 > 1 else 6.)
    if cur:
        for s in (-1, 1):
            c = X.at(s * (w + .35), 0, .22)
            curtain(S, c[0], y - .2, c[2], yaw, .42, h + .4, (.75, .16, .18), folds=4)

def bookcase(S, x, z, y, yaw, w=1.3, h=3.6, d=.30, seed=0, col=True):
    X = T(x, y, z, yaw)
    q = np.random.default_rng(abs(int(seed)))
    for s in (-1, 1):
        box(S, s * w, h / 2, 0, .07, h / 2, d, 'panel', X, (1.1, 1, 1), bev=.02, seg=1.3)
    box(S, 0, h + .06, 0, w + .14, .08, d + .07, 'panel', X, (1.25, 1.1, 1.1), bev=.03)
    box(S, 0, .10, 0, w + .05, .12, d + .03, 'panel', X, (1., .9, .9), bev=.02)
    box(S, 0, h / 2, -d + .03, w, h / 2, .02, 'panel', X, (.4, .35, .35), skip=((2, -1), (0, 1), (0, -1)))
    n = int(h / .62)
    for i in range(n):
        y0 = .24 + i * (h - .24) / n
        hh = (h - .24) / n
        box(S, 0, y0, 0, w - .05, .025, d - .03, 'panel', X, (1.1, 1, 1), seg=1.5, skip=((0, 1), (0, -1)))
        w0 = -w + .09
        while w0 < w - .35:
            ww = q.uniform(.35, .9)
            ww = min(ww, w - .09 - w0)
            if q.random() < .85:
                bh = hh * q.uniform(.68, .86)
                u = q.random()
                V = [(w0, y0 + .025, d - .12), (w0 + ww, y0 + .025, d - .12), (w0 + ww, y0 + .025 + bh, d - .12),
                     (w0, y0 + .025 + bh, d - .12)]
                S.add(
                    V, [(0, 1, 2, 3)], [(u, 1), (u + ww * .9, 1), (u + ww * .9, .02), (u, .02)], 'books',
                    np.ones(3) * q.uniform(.7, 1.15), xf=X, fix=False)
            w0 += ww + q.uniform(.02, .12)
    if col:
        S.wall(x, z, w + .1, d + .05, yaw, y - 1, h + 2)

def clockcase(S, x, z, y, yaw, h=3.1, s=1., face_glow=.9, col=True):
    X = T(x, y, z, yaw, s)
    box(S, 0, .30, 0, .42, .30, .30, 'panel', X, (1.2, 1.05, 1.), bev=.04)
    box(S, 0, h * .47, 0, .30, h * .27, .22, 'panel', X, (1.05, .95, .95), bev=.03)
    box(S, 0, h * .82, 0, .40, h * .13, .28, 'panel', X, (1.2, 1.05, 1.), bev=.04)
    box(S, 0, h * .96, 0, .46, .05, .33, 'panel', X, (1.3, 1.1, 1.), bev=.02)
    t = np.linspace(0, 2 * PI, 20, endpoint=False)
    r = .30
    c = np.array([0, h * .82, .292])
    V = np.array([c] + [c + (np.cos(a) * r, np.sin(a) * r, 0) for a in t])
    S.add(
        V, [(0, i + 1, (i + 1) % 20 + 1) for i in range(20)],
        np.vstack([[.5, .5], [(.5 + .48 * np.cos(a), .5 - .48 * np.sin(a)) for a in t]]), 'clock', (1.1, 1.02, .85),
        face_glow, X, cut=True)
    lathe(S, [(.30, 0), (.34, .02), (.30, .04)], 'brass', T(*X.at(0, h * .82, .27), yaw, s, PI / 2), 18, GOLD)
    for a, l in ((.6, .16), (2.2, .23)):
        tub(S, [c + (0, 0, .012), c + (np.sin(a) * l, np.cos(a) * l, .012)], [.012, .004], 'iron', X, 4)
    V = [(-.2, h * .24, .225), (.2, h * .24, .225), (.2, h * .66, .225), (-.2, h * .66, .225)]
    S.add(V, [(0, 1, 2, 3)],
          np.array(V)[:, :2] * .3, 'velvet', (.10, .07, .08), xf=X, fix=False)
    tub(S, [(.0, h * .66, .235), (.05, h * .36, .235)], .008, 'brass', X, 4, GOLD)
    lathe(
        S, [(0, .03), (.09, .02), (.09, -.0), (0, -.01)], 'brass', T(*X.at(.055, h * .34, .24), yaw, s, PI / 2), 12,
        GOLD)
    for sx in (-.36, 0, .36):
        lathe(
            S, [(.05, 0), (.03, .05), (.07, .12), (.02, .20), (0, .30)], 'brass',
            T(*X.at(sx, h * .97 + .04 + (.12 if sx == 0 else 0), .1), 0, s), 7, GOLD)
    if col:
        S.wall(x, z, .42 * s, .32 * s, yaw, y - 1, h + 2)

def armchair(S, x, z, y, yaw, s=1., tint=(.8, .18, .2), col=True):
    X = T(x, y, z, yaw, s)
    box(S, 0, .42, .05, .46, .12, .42, 'velvet', X, tint, bev=.08)
    P = []
    for t in np.linspace(0, 1, 7):
        h = .5 + 1.05 * t
        b = -.36 - .22 * t
        P.append([(
            np.sin(a) * (.50 - .02 * t), h - .10 * (1 - np.cos(a)) * 0 + (.10 * np.cos(a * 1.0) if t > .9 else 0),
            b + .12 * (1 - np.cos(a))) for a in np.linspace(-1.5, 1.5, 11)])
    face(S, P, 'velvet', .8, tint, xf=X, flip=True, cut=True)
    P2 = [[(p[0] * 1.12, p[1] + .02, p[2] - .12) for p in r] for r in P]
    face(S, P2, 'panel', .6, (.9, .8, .8), xf=X, cut=True)
    tub(
        S, [tuple((np.array(a) + np.array(b)) / 2 + np.array([0, .03, 0])) for a, b in zip(P[-1], P2[-1])], .07,
        'panel', X, 6, (1.3, 1.1, 1.))
    for sx in (-1, 1):
        tub(
            S, catmull([(sx * .50, .52, .40), (sx * .52, .80, .34), (sx * .53, .84, -.05), (sx * .52, .95, -.34)], 8),
            [.04, .05, .055, .055, .05, .05, .045, .04], 'panel', X, 6, (1.3, 1.1, 1.))
        for sz in (-1, 1):
            lathe(
                S, [(.02, 0), (.045, .04), (.03, .12), (.055, .24), (.06, .32)], 'panel',
                T(*X.at(sx * .40, 0, .05 + sz * .36), yaw, s), 7, (1.2, 1., .95))
    if col:
        S.post(x, z, .55 * s, y, 1.4 * s)

def chair(S, x, z, y, yaw, s=1., tint=(1.1, .95, .9), seat=(.7, .15, .17), col=False):
    X = T(x, y, z, yaw, s)
    box(S, 0, .47, 0, .25, .035, .24, 'panel', X, tint, bev=.015)
    box(S, 0, .52, 0, .23, .03, .22, 'velvet', X, seat, bev=.02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            lathe(
                S, [(.016, 0), (.028, .03), (.020, .10), (.034, .24), (.024, .30), (.034, .45)], 'panel',
                T(*X.at(sx * .21, 0, sz * .20), yaw, s), 7, tint)
        tub(
            S, catmull([(sx * .22, .46, -.21), (sx * .225, .85, -.24), (sx * .20, 1.22, -.31)], 6),
            [.030, .028, .026, .024, .022, .020], 'panel', X, 6, tint)
    A = pointed(.20, .22, 7)
    tub(S, [(a[0], 1.20 + a[1], -.31 - .02 * a[1]) for a in A], .022, 'panel', X, 5, tint)
    for k in (-1, 0, 1):
        tub(
            S, [(k * .09, .52, -.22), (k * .08, 1.0, -.265), (k * .05, 1.33, -.32)], [.016, .022, .012], 'panel', X, 5,
            tint)
    for sx in (-.2, .2):
        lathe(S, [(.02, 0), (.035, .04), (.015, .09), (0, .14)], 'brass', T(*X.at(sx, 1.22, -.31), yaw, s), 6, GOLD)

def cup(S, x, y, z, s=1., yaw=0., tint=(1, 1, 1), tilt=0.):
    X = T(x, y, z, yaw, s, 0, tilt)
    lathe(
        S, [(0, .02), (.13, .02), (.30, .07), (.34, .10), (.33, .105), (.28, .085), (.10, .045), (0, .045)],
        'porcelain', X, 18, tint)
    lathe(
        S, [(.09, .045), (.10, .07), (.17, .16), (.20, .28), (.215, .33), (.20, .33), (.18, .27), (.14, .17), (0, .10)],
        'porcelain', X, 16, tint)
    tub(S, catmull([(.195, .28, 0), (.30, .29, 0), (.31, .20, 0), (.17, .15, 0)], 8), .016, 'porcelain', X, 5, tint)
    tub(
        S, [(np.cos(a) * .21, .33, np.sin(a) * .21) for a in np.linspace(0, 2 * PI, 17)], .006, 'brass', X, 4, GOLD,
        caps=False)

def plate(S, x, y, z, r=1., tint=(1, 1, 1)):
    lathe(
        S, [(0, .03), (r * .6, .03), (r * .68, .07), (r, .12), (r * 1.01, .13), (r * .99, .14), (r * .66, .095),
            (r * .58, .055), (0, .05)], 'porcelain', T(x, y, z), 24, tint)
    tub(
        S, [(x + np.cos(a) * r * .985, y + .135, z + np.sin(a) * r * .985) for a in np.linspace(0, 2 * PI, 25)], .012,
        'brass', ID, 4, GOLD, caps=False)

def cutlery(S, x, y, z, yaw, L=2.2, kind=0):
    X = T(x, y + .04, z, yaw)
    if kind == 0:
        tub(S, [(0, 0, -L / 2), (0, .03, -L * .1), (0, .03, L * .05)], [.055, .035, .03], 'brass', X, 6, (.9, .9, 1.))
        P = np.array([[(-.02, .0, 0), (.09 * np.sin(PI * (.25 + .75 * (1 - t))), .0, 0)] for t in np.linspace(0, 1, 8)])
        V = []
        [
            V.extend([(-.03, .03, L * .05 + t * L * .45), (.10 * (1 - t**3), .03, L * .05 + t * L * .45)])
            for t in np.linspace(0, 1, 8)
        ]
        S.add(
            V, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(7)],
            np.array(V)[:, [0, 2]], 'brass', (.9, .9, 1.), xf=X, cut=True)
    else:
        tub(S, [(0, 0, -L / 2), (0, .03, -L * .1), (0, .05, L * .2)], [.055, .03, .05], 'brass', X, 6, (.9, .9, 1.))
        [
            tub(
                S, [(k * .03, .05, L * .2), (k * .055, .09, L * .3), (k * .055, .05, L * .5)], [.03, .022, .006],
                'brass', X, 5, (.9, .9, 1.)) for k in (-1.5, -.5, .5, 1.5)
        ]

def bigcandelabrum(S, x, z, y, h=5., k=6, power=9., col=WARM, collide=True):
    X = T(x, y, z)
    s = h / 5
    lathe(
        S, [(.62 * s, 0), (.64 * s, .10 * s), (.40 * s, .22 * s), (.18 * s, .36 * s), (.26 * s, .60 * s),
            (.10 * s, .80 * s), (.09 * s, 1.6 * s), (.20 * s, 1.75 * s), (.09 * s, 1.95 * s), (.075 * s, 3.0 * s),
            (.18 * s, 3.15 * s), (.08 * s, 3.3 * s), (.07 * s, 3.7 * s), (.20 * s, 3.85 * s), (.24 * s, 3.9 * s),
            (.05 * s, 3.92 * s)], 'brass', X, 14, GOLD, 1.)
    for i in range(k):
        a = i * 2 * PI / k
        c, q = np.cos(a), np.sin(a)
        R = 1.15 * s
        tub(
            S,
            catmull([(c * .08, 3.15 * s, q * .08), (c * R * .4, 2.7 * s, q * R * .4),
                     (c * R * .9, 2.85 * s, q * R * .9), (c * R, 3.35 * s, q * R)], 10), [.05 * s] * 9 + [.04 * s],
            'brass', X, 6, GOLD)
        p = X.at(c * R, 3.35 * s, q * R)
        lathe(
            S, [(.04 * s, -.05 * s), (.17 * s, 0), (.18 * s, .04 * s), (.05 * s, .06 * s), (.085 * s, .07 * s),
                (.080 * s, .75 * s), (.06 * s, .80 * s), (0, .78 * s)], 'wax', T(*p), 9, uv=1., glow=.4)
        S.flame(p + (0, 1.0 * s, 0), .42 * s, 0)
    p = X.at(0, 3.92 * s, 0)
    lathe(S, [(.095 * s, 0), (.09 * s, 1.0 * s), (.07 * s, 1.06 * s), (0, 1.03 * s)], 'wax', T(*p), 9, uv=1., glow=.4)
    S.flame(p + (0, 1.27 * s, 0), .46 * s, 0)
    S.light(p + (0, 1.3 * s, 0), col, power, 14.)
    if collide:
        S.post(x, z, .55 * s, y, h)

def gear(S, x, y, z, r, th=.4, n=16, lay='brass', tint=GOLD, yaw=0., pitch=0., roll=0., holes=5, uv=.6):
    """a spoked cog lying flat unless tilted"""
    X = T(x, y, z, yaw, 1, pitch, roll)
    O = []
    for i in range(n):
        a = i * 2 * PI / n
        d = 2 * PI / n
        for k, rr in ((-.26, r * .90), (-.18, r * 1.03), (.18, r * 1.03), (.26, r * .90)):
            O.append((np.sin(a + k * d) * rr, np.cos(a + k * d) * rr))
    O = np.array(O)
    ri = r * .74
    I = O / np.linalg.norm(O, axis=1)[:, None] * ri
    m = len(O)
    for sg in (1, -1):
        V = np.vstack([np.insert(O, 1, sg * th / 2, 1), np.insert(I, 1, sg * th / 2, 1)])
        F = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
        S.add(V, F, V[:, [0, 2]] * uv, lay, tint, xf=X, cut=True)
    for R in (O, I):
        V = np.vstack([np.insert(R, 1, th / 2, 1), np.insert(R, 1, -th / 2, 1)])
        L = np.arange(m) * .2
        S.add(
            V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)],
            np.stack([np.tile(L, 2), np.repeat([0, th * uv], m)], 1), lay,
            np.array(tint) * .8, xf=X, cut=True)
    for i in range(holes):
        a = i * 2 * PI / holes
        tub(
            S,
            [(np.sin(a) * r * .12, 0, np.cos(a) * r * .12), (np.sin(a + .12) * r * .45, 0, np.cos(a + .12) * r * .45),
             (np.sin(a) * r * .80, 0, np.cos(a) * r * .80)], [th * .5, th * .34, th * .5], lay, X, 6, tint)
    lathe(
        S, [(0, th * .8), (r * .12, th * .75), (r * .20, th * .5), (r * .20, -th * .5), (r * .12, -th * .75),
            (0, -th * .8)], lay, X, 14, tint)

def clockface(S, x, y, z, r, yaw=0., pitch=0., roll=0., glow=1., tint=(1.1, 1.0, .8), hands=(.7, 2.4), ring=True):
    X = T(x, y, z, yaw, 1, pitch, roll)
    t = np.linspace(0, 2 * PI, 40, endpoint=False)
    V = np.array([(0, 0, 0)] + [(np.cos(a) * r, np.sin(a) * r, 0) for a in t])
    S.add(
        V, [(0, i + 1, (i + 1) % 40 + 1) for i in range(40)],
        np.vstack([[.5, .5], [(.5 + .485 * np.cos(a), .5 - .485 * np.sin(a)) for a in t]]), 'clock', tint, glow, X,
        cut=True)
    if ring:
        for rr, w in ((1.0, .05), (.66, .022)):
            tub(
                S, [(np.cos(a) * r * rr, np.sin(a) * r * rr, 0) for a in np.linspace(0, 2 * PI, 49)], r * w, 'brass', X,
                6, GOLD, caps=False, up=(0, 0, 1))
    for a, l, w in ((hands[0], .52, .04), (hands[1], .80, .026)):
        c = np.array([np.sin(a), np.cos(a), 0])
        d = np.array([c[1], -c[0], 0])
        P = [c * -.14 * r, c * l * .72 * r + d * w * r * 1.6, c * l * r, c * l * .72 * r - d * w * r * 1.6]
        S.add(
            np.array(P) + (0, 0, .03 * r), [(0, 1, 2, 3)],
            np.array(P)[:, :2] * .3, 'iron', (1, 1, 1), xf=X, cut=True)

def bed(S, x, z, y, yaw, s=1., col=True):
    X = T(x, y, z, yaw, s)
    box(S, 0, .42, 0, .62, .10, 1.05, 'panel', X, (1.2, 1., 1.), bev=.03)
    P = [[(a, .62 + .10 * (1 - (a / .62)**4) + .02 * np.sin(a * 9 + b * 6), b) for a in np.linspace(-.62, .62, 9)]
         for b in np.linspace(-1.0, 1.02, 13)]
    V = np.array(P).reshape(-1, 3)
    S.add(
        V, [(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j) for i in range(12) for j in range(8)],
        V[:, [0, 2]] * .8, 'velvet', (1.9, 1.8, 1.75), xf=X, up=True)
    for sx in (-1, 1):
        face(
            S, [[(sx * (.63 + .03 * np.sin(b * 9) * (1 - k)), lerp(.15, .63, k), b) for b in np.linspace(-1., 1.02, 12)]
                for k in (1, .5, 0)], 'velvet', .8, (1.7, 1.6, 1.55), xf=X, cut=True)
    lathe(
        S, [(0, -.09), (.16, -.07), (.20, 0), (.16, .07), (0, .09)], 'velvet',
        T(*X.at(-.28, .80, -.78), yaw, (1.3 * s, 1 * s, .8 * s)), 12, (2, 1.95, 1.9))
    lathe(
        S, [(0, -.09), (.16, -.07), (.20, 0), (.16, .07), (0, .09)], 'velvet',
        T(*X.at(.28, .80, -.78), yaw, (1.3 * s, 1 * s, .8 * s)), 12, (2, 1.95, 1.9))
    for sx in (-1, 1):
        for sz in (-1, 1):
            lathe(
                S, [(.06, 0), (.075, .06), (.045, .16), (.07, .5), (.05, .62), (.04, 1.0), (.055, 1.06), (.032, 1.2),
                    (.028, 2.25), (.06, 2.32), (0, 2.5)], 'panel', T(*X.at(sx * .66, 0, sz * 1.08), yaw, s), 8,
                (1.3, 1.1, 1.05))
        face(
            S, [[(
                sx * (.68 + .05 * np.sin(b * 11 + k * 2) *
                      (1 - k)), lerp(.25, 2.24, k) - .12 * np.sin(PI * (b + 1.1) / 2.2) * (k > .9), b)
                 for b in np.linspace(-1.05, -.15, 12)]
                for k in np.linspace(1, 0, 7)], 'veil', .6, (1.1, 1.05, 1.), xf=X, cut=True)
    box(S, 0, 2.26, 0, .70, .03, 1.12, 'panel', X, (1.2, 1., 1.), bev=.01)
    face(
        S, [[(a, lerp(.5, 1.45, k) + .18 * np.cos(a * 2.4) * (k > .9), -1.09) for a in np.linspace(-.64, .64, 9)]
            for k in (1, .6, .3, 0)], 'panel', .8, (1.3, 1.1, 1.05), xf=X, cut=True)
    if col:
        S.wall(x, z, .72 * s, 1.15 * s, yaw, y - 1, 3)
