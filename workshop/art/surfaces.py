# What everything in the three places is made of: colour, slope, roughness, height, metal and shade, drawn at 1536 and brought down to 768.
from texlib import *
import sys, time
from where import MADE

N = 1536
S = N / 512
OUT = 768
T = {}
Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
y5, x5 = Y / S, X / S  # y5,x5: in the units of a 512 sheet

def n01(b=2., s=0, **k):
    return norm01(fbm(N, b, s, **k)).astype(np.float32)

def f(b=2., s=0, **k):
    return fbm(N, b, s, **k)

sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1))

def down(a):
    return cv2.resize(a.astype(np.float32), (OUT, OUT), interpolation=cv2.INTER_AREA)

def put(name, col, h=None, s=1., rough=.7, metal=0., ao=None, shade=1., hr=None, mask=None):
    """h in 512-sheet pixels. rough is replaced by the cut-out mask where there is one"""
    if h is None:
        h = np.zeros((N, N), np.float32)
    h = h.astype(np.float32)
    n = normal(h * S, s)
    n = np.dstack([down(n[..., 0]), down(n[..., 1])])
    if ao is None:  # shade gathers where the surface lies lower than what is round it, near and far
        ao = 1.
        for r, k in ((3, .10), (8, .055), (20, .03)):
            ao = ao * np.clip(1 + np.minimum(0, cav(h, r * S)) * k * shade * s * 1.6, .25, 1)
    ao = np.broadcast_to(np.asarray(ao, np.float32), (N, N))
    hh = norm01(h, .3) if h.std() > 1e-6 else np.ones((N, N), np.float32)
    m = np.broadcast_to(np.asarray(metal, np.float32), (N, N))
    mt = down(m) > .5
    a = down(ao)
    x = np.where(mt, .55 + .45 * a, .45 * a)
    r = np.broadcast_to(np.asarray(rough if mask is None else mask, np.float32), (N, N))
    T[name] = dict(
        c=np.clip(down(np.clip(col, 0, 1).astype(np.float32)), 0, 1), n=n, r=np.clip(down(r), 0, 1),
        h=np.clip(down(hh), 0, 1), x=np.clip(x, 0, 1))
    print(name, round(time.time() - t0, 1), flush=True)

t0 = time.time()

def blocks(rows, cols, seed, gap=5, bev=9, wob=2.2, tilt=1., rmin=.75):
    """coursed masonry. height 0..1, tone, joint, and each stone's own lean"""
    gap *= S
    bev *= S
    r = np.random.default_rng(seed)
    ys = np.cumsum(r.uniform(rmin, 2 - rmin, rows))
    ys = np.concatenate([[0], ys / ys[-1]]) * N
    d = np.full((N, N), 1e9, np.float32)
    tone = np.zeros((N, N), np.float32)
    hue = np.zeros((N, N), np.float32)
    lean = np.zeros((N, N), np.float32)
    w1 = f(2.2, seed + 1) * wob * S
    w2 = f(1.5, seed + 2) * .55 * S
    for i in range(rows):
        xs = np.cumsum(r.uniform(.6, 1.4, cols))
        xs = np.concatenate([[0], xs / xs[-1]]) * N
        off = r.uniform(0, N)
        m = (Y >= ys[i]) & (Y < ys[i + 1])
        xx = (X - off + w1) % N
        for j in range(cols):
            k = m & (xx >= xs[j]) & (xx < xs[j + 1])
            u = xx[k]
            yy = Y[k]
            dx = np.minimum(u - xs[j], xs[j + 1] - u)
            dy = np.minimum(yy - ys[i], ys[i + 1] - yy) + w1[k] * .35
            q = 8 * S
            dd = np.where((dx < q) & (dy < q), q - np.hypot(q - dx, q - dy), np.minimum(dx, dy))
            d[k] = dd + w2[k] * 2
            tone[k] = r.uniform()
            hue[k] = r.normal()
            lean[k] = ((u - xs[j]) / (xs[j + 1] - xs[j]) - .5) * r.normal() + (
                (yy - ys[i]) / (ys[i + 1] - ys[i]) - .5) * r.normal() + r.normal() * .6
    h = np.clip((d - gap * .5) / bev, 0, 1)
    return np.sqrt(1 - (1 - h)**2), tone, np.clip(1 - (d - gap * .25) / (3. * S), 0, 1), lean * tilt, hue

crk = lambda s, w=.035, a=1.: np.exp(-(np.abs(f(2.5, s)) / w)**2) * np.clip(n01(2.4, s + 9) * 2.2 - 1.1, 0, 1) * a

def pits(s, n=2600, r=.35):
    d1, _, _ = cells(N, n, s)
    return np.exp(-(d1 / (r * S * 3.2))**2) * np.clip(n01(1.6, s + 3) * 2.4 - 1., 0, 1)

def moss(c, k, s, lo=(.045, .066, .030), hi=(.130, .165, .070)):
    g = n01(1.3, s)
    return mixc(c, mixc(lo, hi, g), np.clip(k, 0, 1))

W = set(sys.argv[1:])
do = lambda *k: not W or bool(W & set(k))
# ------------------------------------------------------------------ stone
if do('wall'):
    h, t, m, ln, hu = blocks(6, 4, 3, 5, 8, tilt=1.5)
    g = n01(2, 1)
    a = n01(1.25, 2)
    st = n01(2.2, 5, aniso=(1., 7.))
    ck = crk(4)
    pt = pits(6)
    hh = h * 9 + ln * h + g * 2.6 + a * 1.5 - ck * 4.5 - pt * 2.6
    c = mixc((.165, .175, .200), (.375, .380, .395), t * .45 + g * .33 + a * .22)
    c = c * (1 + np.stack([hu * .030, hu * .006, -hu * .034], -1) * h[..., None])
    c = mixc(c, (.060, .066, .080),
             np.clip(st * 1.5 - .75, 0, 1) * .72)
    c = mixc(c, (.050, .053, .060), m * .9)
    ms = np.clip(n01(2.6, 7) * 2.1 - 1.2, 0, 1) * np.clip(.35 + m * .9 + .4 * (1 - h), 0, 1)
    c = moss(c, ms * .85, 8)
    c = c * (1 - .55 * ck - .35 * pt)[..., None]
    put('wall', c, hh, .85, .66 + .22 * a + .10 * m - .16 * np.clip(st * 1.4 - .7, 0, 1) + .1 * ms)

def setts(m, seed, jit):
    """rounded stones in rough rows: nearest and next distance, which stone, and where in it we are"""
    r = np.random.default_rng(seed)
    g = (
        np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + .5 +
        jit * r.uniform(-.5, .5, (m * m, 2))) / m
    P = np.concatenate([g + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    q = np.stack([(X + .5) / N, (Y + .5) / N], -1).reshape(-1, 2)
    d, i = cKDTree(P).query(q, k=2, workers=2)
    u = (q - P[i[:, 0]]) * 512
    return (d[:, 0] * 512).reshape(N, N).astype(np.float32), (d[:, 1] * 512).reshape(N, N).astype(
        np.float32), (i[:, 0] % len(g)).reshape(N, N), u[:, 0].reshape(N, N).astype(np.float32), u[:, 1].reshape(
            N, N).astype(np.float32)

if do('cobble'):
    d1, d2, i, ux, uy = setts(9, 11, .78)
    wb = f(1.7, 17) * 1.1
    e = np.clip((d2 - d1 - 1.7 + wb) / 13, 0, 1)
    q = np.random.default_rng(2)
    ton = q.random(200)[i]
    hu = q.normal(size=200)[i]
    g = n01(2.0, 12)
    a = n01(1.25, 14)
    ang = q.uniform(0, 6.28, 200)[i]
    ln = (np.cos(ang) * ux + np.sin(ang) * uy) * .055
    dome = 1 - (1 - np.clip(e * 1.1, 0, 1))**2.4
    crown = np.clip(1 - np.hypot(ux, uy) / 40, 0, 1)
    worn = sst(.45, 1., dome) * (.55 + .45 * g)
    pt = pits(15, 2400)
    hh = dome * (10.5 + ton * 2.0) + crown * 2.6 + ln * dome + g * 1.3 + a * .55 * (1 - .7 * worn) - pt * 1.3 * dome
    jo = 1 - sst(0, .20, e)
    c = mixc((.095, .101, .126), (.275, .280, .308), ton * .55 + g * .34 + a * .11)
    c = c * (1 + np.stack([hu * .050, hu * .008, -hu * .055], -1))
    c = mixc(c, (.034, .037, .044), jo)
    ms = np.clip(1 - e * 2.0, 0, 1) * np.clip(n01(2.3, 13) * 2.1 - .75, 0, 1)
    c = moss(c, ms, 16)
    put('cobble', c, hh, .80, np.clip(.70 - .34 * worn + .20 * a * (1 - worn) + .24 * jo, .2, 1), shade=1.2)
if do('flag'):
    h, t, m, ln, hu = blocks(4, 3, 21, 5, 6, tilt=1.2, rmin=.82)
    g = n01(2, 22)
    a = n01(1.15, 23)
    ck = crk(24, .030)
    worn = np.clip(n01(2.5, 26) * 1.8 - .5, 0, 1) * h
    ch = np.sin((x5 * .9 + y5 * .45 + f(2., 27) * 6) * .95) * .5 + .5
    pt = pits(28)
    lich = np.clip(n01(1.9, 29) * 3.2 - 2.35, 0, 1)
    hh = h * 6.2 + ln * h * .9 + g * 1.6 + a * .9 * (1 - .6 * worn) + ch * .45 * (1 - worn) - ck * 5.5 - pt * 1.8
    c = mixc((.160, .165, .190), (.345, .345, .365), t * .52 + g * .32 + a * .16)
    c = c * (1 + np.stack([hu * .035, hu * .006, -hu * .040], -1) * h[..., None])
    c = mixc(c, (.050, .054, .062), np.maximum(m, ck * .85))
    c = mixc(c, (.36, .38, .33), lich * .45)
    c = moss(c,
             np.clip(m * 1.1 + ck * .4, 0, 1) * np.clip(n01(2.4, 30) * 2 - .85, 0, 1), 25)
    put('flag', c, hh, .85, np.clip(.72 - .32 * worn + .18 * a * (1 - worn) + .18 * m, .2, 1))
if do('marble'):
    g = n01(2.2, 31)
    w = f(2.6, 37)
    v = np.exp(-(np.abs(f(2.8, 32) + .25 * w) / .045)**2) + .5 * np.exp(-(np.abs(f(2.5, 38)) / .025)**2)
    dr = n01(1.9, 33, aniso=(1., 9.))
    a = n01(1.1, 34)
    ck = crk(36, .025)
    dk = np.clip(dr * 2.1 - 1.25, 0, 1)
    c = mixc((.50, .505, .525), (.80, .795, .785), g * .7 + a * .3)
    c = mixc(c, (.36, .375, .42),
             np.clip(v, 0, 1) * .5)
    c = mixc(c, (.085, .090, .105), dk * .88)
    c = moss(c,
             np.clip(n01(2.4, 35) * 2.4 - 1.62, 0, 1) * .6, 39, (.14, .17, .13), (.27, .31, .24))
    put(
        'marble', c * (1 - .5 * ck[..., None]), g * 1.8 + a * 1.1 - ck * 4.5 - dk * .6, .8,
        .34 + .22 * a + .34 * dk + .2 * ck)
if do('iron'):
    g = n01(1.8, 41)
    p = n01(1.05, 42)
    d1, d2, _ = cells(N, 240, 43)
    d1 /= S
    ru = np.clip(n01(2.0, 44) * 2.5 - 1.6, 0, 1)
    ham = np.sqrt(np.clip(d1 / 22, 0, 1))
    c = mixc((.17, .172, .185), (.34, .34, .36), g * .5 + p * .3 + ham * .2)
    c = mixc(c, mixc((.10, .040, .022), (.27, .115, .050), p), np.clip(ru * 1.6, 0, 1))
    put(
        'iron', c, ham * 2.6 + p * .7 + ru * 1.2 * n01(1.1, 45), .9, np.clip(.38 + .24 * p + .5 * ru, 0, 1),
        metal=(ru < .30) * 1.)
if do('bark'):
    st = f(3.2, 51, aniso=(1., 2.5))
    w = np.sin((X / N * 8 + .42 * st + .4 * np.sin(Y / N * 2 * np.pi)) * 2 * np.pi)
    cord = np.abs(w)**.7
    a = n01(1.2, 52)
    fi = f(1.6, 53, aniso=(1., 9.))
    c = mixc((.030, .026, .030), (.185, .160, .160), cord * .62 + a * .38)
    c = moss(c,
             np.clip(n01(2.3, 54) * 2.2 - 1.35, 0, 1) * (1 - cord * .6) * .8, 55)
    put('bark', c, cord * 13 + a * 2.2 + fi * 1.4, .8, .80 + .15 * a - .12 * cord)
if do('petal'):
    v = np.abs(np.sin((X / N * 9 + .10 * f(2.4, 61)) * np.pi * 2))**1.6
    v2 = np.abs(np.sin((X / N * 27 + .22 * f(2.2, 64)) * np.pi * 2))**2
    g = n01(2.2, 62)
    a = n01(1., 63)
    c = mixc((.150, .003, .014), (.600, .018, .046), np.clip(g * .62 + .16 * v + .10 * v2 + .12 * a, 0, 1))
    put('petal', c, v * 1.1 + v2 * .5 + g * 1.3, .8, .52 + .20 * g + .1 * a)
if do('leaf'):
    g = n01(2., 71)
    a = n01(1., 72)
    vn_ = np.exp(-(np.abs(((x5 / 512 * 10 + y5 / 512 * 4) % 1) - .5) /
                   .07)**2) + np.exp(-(np.abs(((x5 / 512 * 10 - y5 / 512 * 4) % 1) - .5) / .07)**2)
    c = mixc((.020, .034, .026), (.090, .138, .078), g * .8 + a * .2)
    c = mixc(c, (.13, .17, .10),
             np.clip(vn_, 0, 1) * .45)
    put('leaf', c, g * 2.4 + a * .8 - vn_ * 1.1, .9, .36 + .28 * g)
if do('rock'):
    g = f(2.1, 81)
    r = 1 - np.abs(f(2.3, 82))
    st = f(2., 83, aniso=(.6, 3.))
    a = n01(1.2, 84)
    hh = (g + r * 1.4 + st * .5) * 5
    c = mixc((.055, .055, .066), (.215, .210, .225),
             norm01(g + .8 * r) * .65 + .35 * a)
    c = moss(c,
             np.clip(n01(2.4, 85) * 2.2 - 1.45, 0, 1) * .7, 86)
    put('rock', c, hh + a * 1.5, .9, .82 + .14 * a)
if do('slate'):
    h, t, m, ln, hu = blocks(9, 7, 171, 3, 14, tilt=1.)
    h = h * np.clip(((Y * 9 / N) % 1) * 1.1 + .2, 0, 1)
    g = n01(1.6, 172)
    c = mixc((.058, .064, .085),
             (.175, .182, .215), t * .6 + g * .4) * (1 + np.stack([hu * .05, hu * 0, -hu * .05], -1))
    put(
        'slate', moss(c * (1 - .7 * m[..., None]),
                      np.clip(n01(2.2, 173) * 2.2 - 1.5, 0, 1) * .7, 174), h * 7.5 + ln * h + g * 1.8, .85,
        .48 + .28 * g)
if do('tracery'):

    def tr(c, Q):
        c.set_line_width(26 * Q)
        for i in range(2):
            U = 1024 * Q
            x0 = i * U / 2
            w = U / 2
            c.move_to(x0, U)
            c.line_to(x0, U * .55)
            c.curve_to(x0, U * .35, x0 + w * .25, U * .22, x0 + w * .5, U * .12)
            c.curve_to(x0 + w * .75, U * .22, x0 + w, U * .35, x0 + w, U * .55)
            c.line_to(x0 + w, U)
            c.stroke()
            c.set_line_width(17 * Q)
            c.move_to(x0 + w * .5, U)
            c.line_to(x0 + w * .5, U * .62)
            c.stroke()
            for q in (0, .5):
                c.move_to(x0 + w * q, U * .72)
                c.curve_to(x0 + w * q, U * .60, x0 + w * (q + .12), U * .53, x0 + w * (q + .25), U * .48)
                c.curve_to(x0 + w * (q + .38), U * .53, x0 + w * (q + .5), U * .60, x0 + w * (q + .5), U * .72)
                c.stroke()
            c.arc(x0 + w * .5, U * .36, w * .19, 0, 7)
            c.stroke()
            c.set_line_width(13 * Q)
            for a in range(4):
                c.arc(
                    x0 + w * .5 + w * .085 * np.cos(a * np.pi / 2), U * .36 + w * .085 * np.sin(a * np.pi / 2),
                    w * .085, 0, 7)
                c.stroke()
            c.set_line_width(26 * Q)

    fm = wrapdraw(N, lambda c: tr(c, N / 1024))
    g = n01(1.6, 241)
    put('tracery', mixc((.200, .205, .230), (.43, .43, .45), g),
        bevel(fm, 9 * S) * 8 + g * .8, .9, mask=fm)
# ------------------------------------------------------------------ wood
if do('parquet'):
    n = 8
    w = 512 / n
    a = f(1.25, 91, aniso=(1., 15.))
    b = f(1.25, 92, aniso=(15., 1.))
    a2 = f(1., 97, aniso=(1., 40.))
    b2 = f(1., 98, aniso=(40., 1.))
    rr = np.random.default_rng(9).random((64, 64))
    r2 = np.random.default_rng(19).normal(size=(64, 64))
    ix = np.floor(x5 / w).astype(int)
    iy = np.floor(y5 / w).astype(int)
    fx = x5 / w - ix
    fy = y5 / w - iy
    q = (ix - iy) % 8
    hor = q < 4
    along = np.where(hor, q + fx, (q - 4) + 1 - fy)
    across = np.where(hor, fy, fx)
    A, B_ = np.where(hor, iy % 8, (ix % 8) + 8), np.where(hor, ((ix - q) // 1) % 8, ((iy + q - 4)) % 8 + 8)
    pid = rr[A, B_]
    ln = r2[A, B_] * (across - .5) + r2[B_, A] * (along / 4 - .5)
    d = np.minimum(np.minimum(across, 1 - across) * w,
                   np.minimum(along, 4 - along) * w)
    h = np.clip((d - .4) / 3.2, 0, 1)
    h = np.sqrt(1 - (1 - h)**2)
    gr = norm01(np.where(hor, b, a))
    fi = norm01(np.where(hor, b2, a2))
    ring = .5 + .5 * np.sin(gr * 46 + pid * 40)
    worn = np.clip(n01(2.5, 93) * 2 - .9, 0, 1)
    c = mixc((.088, .043, .026), (.330, .178, .098), np.clip(pid * .50 + gr * .30 + ring * .14 + fi * .10, 0, 1))
    c = mixc(c, (.045, .022, .014), (fi < .16) * .55)
    c = mixc(c, (.018, .011, .009), 1 - h)
    c = mixc(c, (.115, .080, .060), worn * .35)
    put(
        'parquet', c, h * 2.8 + ln * .8 + gr * .5 + fi * .35, .9,
        np.clip(.20 + .32 * worn + .10 * gr + .55 * (1 - h), .1, 1))
if do('panel'):
    g = n01(1.3, 111, aniso=(1., 14.))
    fi = n01(1., 113, aniso=(1., 40.))
    s_, c_ = canvas(N)
    c_.set_source_rgba(0, 0, 0, 1)
    for i in range(2):
        c_.rectangle((i * 256 + 34) * S, 40 * S, (256 - 68) * S, (512 - 80) * S)
        c_.fill()
    pn = arr(s_)
    d = cv2.distanceTransform((pn > .5).astype(np.uint8), cv2.DIST_L2, 5) / S
    pr = np.where(
        pn > .5,
        np.where(
            d < 5, 9 - d * .9,
            np.where(
                d < 10, 4.5 + (d - 5) * .55,
                np.where(d < 16, 7.2 - (d - 10) * 1.05, np.where(d < 30, .9 + (d - 16) * .40, 6.5)))), 9.)

    def orn(c):
        for i in range(2):
            c.save()
            c.translate((128 + i * 256) * S, 256 * S)
            damask(c, 132 * S)
            c.restore()

    o = wrapdraw(N, orn)
    be = bevel(o, 7 * S)
    hh = pr + be * 6.5 + g * .6 + fi * .35
    low = np.clip(-cav(hh, 8 * S) * .20, 0, 1)
    c = mixc((.055, .028, .022), (.195, .105, .070), g * .65 + fi * .2 + .15 * n01(2., 112))
    c = mixc(c, (.014, .009, .009), low)
    gild = (be > .50) * (n01(1.7, 114) > .36)
    rim = ((pn > .5) & (d > 4.2) & (d < 6.6)) * (n01(1.7, 115) > .30)
    gd = np.maximum(gild, rim)
    c = np.where(gd[..., None] > .5, mixc((.50, .30, .10), (.95, .70, .33),
                                          n01(1.4, 116) * .6 + be * .4), c)
    put('panel', c, hh, .95, np.where(gd > .5, .30 + .18 * n01(1.2, 117), .30 + .26 * g + .3 * low), metal=gd * 1.)
if do('books'):
    r = np.random.default_rng(8)
    c = np.zeros((N, N, 3), np.float32)
    h = np.zeros((N, N), np.float32)
    md = np.zeros((N, N), np.float32)
    x = 0
    pal = [(.27, .045, .050), (.06, .105, .100), (.21, .135, .062), (.072, .062, .110), (.17, .16, .135),
           (.31, .205, .10), (.050, .050, .056)]
    while x < N:
        w = int(r.uniform(20, 44) * S)
        w = min(w, N - x) if N - x - w > 12 * S else N - x
        top = int(r.uniform(6, 90) * S)
        p = np.array(pal[r.integers(len(pal))]) * r.uniform(.7, 1.2)
        u = (np.arange(w) + .5) / w
        b = np.sqrt(np.clip(1 - (2 * u - 1)**2, 0, 1))
        c[top:, x:x + w] = p
        h[top:, x:x + w] = b * 10
        for q in r.choice([.12, .2, .3, .7, .8, .88], 3, False):
            y = int(top + (N - top) * q)
            k = int(6 * S)
            c[y:y + k, x + 3:x + w - 3] = (.93, .68, .32)
            md[y:y + k, x + 3:x + w - 3] = 1
            h[y:y + k, x:x + w] += 2.2
        x += w
    g = n01(1.5, 191)
    a = n01(1., 192)
    md *= (a > .28)
    put(
        'books',
        np.where(md[..., None] > .5, c, np.where(c.sum(-1, keepdims=True) > 1.7, c * .35, c)) *
        (.65 + .6 * g[..., None]), h + g * 1.2 + a * .6, .85, np.where(md > .5, .34, .52 + .22 * a), metal=md)

# ------------------------------------------------------------------ cloth and paper
def wp(c):
    U = N
    for x, y in ((U * .25, U * .25), (U * .75, U * .75)):
        c.save()
        c.translate(x, y)
        damask(c, 215 * S)
        c.restore()
    c.set_line_width(3.4 * S)
    for x0 in (0, U / 2):
        for s in (-1, 1):
            c.move_to(x0, 0)
            for i in range(81):
                yy = U * i / 80
                c.line_to(
                    x0 + s * (U * .25 - U * .235 * np.cos(2 * np.pi * (yy / U) + (np.pi if x0 else 0))) * .98, yy)
            c.stroke()

if do('paper', 'paperg'):
    d = wrapdraw(N, wp)
    g = n01(2.2, 101)
    a = n01(1.05, 103)
    age = np.clip(n01(2.6, 102) * 2.2 - 1.2, 0, 1)
    be = bevel(d, 5 * S)
    leafy = (d > .5) * (n01(1.75, 104) + .25 * be > .42)
    fl = n01(1., 105, aniso=(1., 3.))
    for nm, lo, hi, gl0, gl1 in (('paper', (.075, .010, .018), (.215, .030, .045), (.52, .32, .12), (1., .76, .38)),
                                 ('paperg', (.012, .045, .050), (.040, .130, .128), (.46, .40, .24), (.93, .86, .60))):
        c = mixc(lo, hi, g * .55 + fl * .45)
        c = mixc(c, np.array(lo) * .5, ((d > .5) & (leafy < .5)) * .6)
        c = mixc(c, (.045, .034, .030), age * .72)
        gd = leafy * (age < .55)
        c = np.where(gd[..., None] > .5, mixc(gl0, gl1, a * .45 + be * .55), c)
        put(
            nm, c, be * 2.8 + g * .9 + fl * .5 * (1 - d) - age * .8, .9,
            np.where(gd > .5, .27 + .20 * a, .90 - .06 * a), metal=gd * 1.)
if do('velvet'):
    fl = np.sin((X / N * 10 + .25 * f(2.4, 141)) * 2 * np.pi)
    g = n01(1.2, 142)
    a = n01(1., 144)
    c = mixc((.120, .004, .012), (.480, .018, .034),
             norm01(fl) * .7 + g * .3)
    put('velvet', c, fl * 7 + g * 1.2 + a * .5, .65, .78 + .12 * g)
if do('rug'):

    def rug(c):
        c.save()
        c.scale(S, S)
        M = 512
        c.save()
        c.translate(M / 2, M / 2)
        damask(c, 190)
        c.rotate(np.pi)
        damask(c, 120)
        c.restore()
        for i in range(8):
            flower(c, M * (i + .5) / 8, 34, 20, 6)
            flower(c, M * (i + .5) / 8, M - 34, 20, 6)
        c.set_line_width(5)
        for y in (8, 64, M - 64, M - 8):
            c.move_to(0, y)
            c.line_to(M, y)
            c.stroke()
        c.restore()

    r_ = wrapdraw(N, rug)
    w = np.sin(y5 * np.pi / 1.5) * .5 + np.sin(x5 * np.pi / 1.5) * .5
    g = n01(2.2, 143)
    a = n01(1., 145)
    worn = np.clip(n01(2.5, 146) * 2 - 1.15, 0, 1)
    c = mixc((.215, .012, .022), (.60, .405, .165), r_ * .85) * (.70 + .38 * g[..., None] + .12 * a[..., None])
    c = mixc(c, (.17, .12, .10), worn * .4)
    put('rug', c,
        bevel(r_, 3 * S) * 2 + w * .55 + a * .7, .75, .90)
if do('sheet'):

    def sheet(c):
        r = np.random.default_rng(6)
        c.save()
        c.scale(S, S)
        M = 512
        for b in range(5):
            y0 = 36 + b * 98
            c.set_line_width(1.5)
            for k in range(5):
                c.move_to(20, y0 + k * 10)
                c.line_to(M - 20, y0 + k * 10)
                c.stroke()
            c.set_line_width(2.4)
            for x in (20, M * .27, M * .5, M * .74, M - 20):
                c.move_to(x, y0)
                c.line_to(x, y0 + 40)
                c.stroke()
            for i in range(17):
                x = 44 + i * 26.5 + r.uniform(-3, 3)
                k = r.integers(-1, 9)
                y = y0 + k * 5
                c.save()
                c.translate(x, y)
                c.rotate(-.35)
                c.scale(1.35, 1)
                c.arc(0, 0, 5., 0, 7)
                c.restore()
                c.fill()
                up = k > 4
                c.set_line_width(1.9)
                c.move_to(x + (6 if up else -6), y)
                c.line_to(x + (6 if up else -6), y - (32 if up else -32))
                c.stroke()
                if i % 4 < 3 and r.random() < .55:
                    c.set_line_width(4.5)
                    yy = y - (32 if up else -32)
                    c.move_to(x + (6 if up else -6), yy)
                    c.line_to(x + (6 if up else -6) + 26, yy + r.uniform(-4, 4))
                    c.stroke()
        c.restore()

    sm = wrapdraw(N, sheet)
    g = n01(2.3, 181)
    a = n01(1., 182)
    c = mixc((.70, .61, .46), (.92, .86, .73), g * .8 + a * .2)
    c = mixc(c, (.55, .40, .24),
             np.clip(n01(2.4, 183) * 2.4 - 1.7, 0, 1) * .6)
    c = mixc(c, (.045, .030, .034), sm * .92)
    put('sheet', c, g * 1.4 + a * .5, .6, .86)

def veil_():
    v = (np.minimum(np.abs((x5 / 8 % 1) - .5), np.abs((y5 / 8 % 1) - .5)) < .20) * 1.
    v = np.maximum(v, (y5 > 512 * .90) * 1.)
    return np.maximum(v, wrapdraw(N, lambda c: [flower(c,
                                                       N * (i + .5) / 6, N * .82, 34 * S, 6) for i in range(6)]))

if do('veil', 'silk'):
    v = veil_()
    g = n01(2., 261)
    put('veil', mixc((.050, .045, .055), (.175, .160, .185), g), v * 2, .8, mask=np.clip(v * .9, 0, 1))
    put(
        'silk', mixc((.50, .53, .55), (.82, .87, .90), g), v * 1.6 + n01(1.8, 262, aniso=(3., 1.)) * 3., .8,
        mask=np.clip(v * .9, 0, 1))
# ------------------------------------------------------------------ metal
if do('brass'):
    g = n01(2., 121)
    p = n01(1.1, 122)
    sc = np.exp(-(np.abs(f(1.8, 125, aniso=(1., 6.))) / .02)**2) * n01(2., 126)
    pat = np.clip(n01(2.3, 123) * 2.5 - 1.6, 0, 1)
    c = mixc((.52, .330, .115), (.95, .720, .360), g * .55 + p * .45)
    c = mixc(c, mixc((.045, .115, .095), (.13, .26, .21), p), np.clip(pat * 1.5, 0, 1))
    put(
        'brass', c, p * 1.0 - crk(124) * 1.5 - sc * .8 + pat * 1.4 * n01(1.1, 127), .9,
        np.clip(.20 + .26 * p + .12 * sc + .5 * pat, 0, 1), metal=(pat < .34) * 1.)
if do('pewter'):
    g = n01(1.6, 281, aniso=(1., 5.))
    p = n01(1.6, 282)
    sc = np.exp(-(np.abs(f(1.6, 285, aniso=(1., 12.))) / .02)**2)
    ox = np.clip(n01(2.4, 283) * 2 - 1.2, 0, 1)
    c = mixc((.40, .415, .445), (.78, .79, .82), g * .6 + p * .4) * (1 - .45 * ox[..., None])
    put('pewter', c, p * .9 - sc * .6, .9, np.clip(.20 + .22 * p + .10 * sc + .30 * ox, 0, 1), metal=1.)
if do('fence'):

    def fen(c):
        Q = N / 1024
        c.save()
        c.scale(Q, Q)
        M = 1024
        for x in (0, M / 4, M / 2, 3 * M / 4, M):
            c.rectangle(x - 11, M * .10, 22, M * .90)
            c.fill()
            c.move_to(x, 0)
            c.line_to(x + 26, M * .075)
            c.line_to(x + 9, M * .14)
            c.line_to(x - 9, M * .14)
            c.line_to(x - 26, M * .075)
            c.close_path()
            c.fill()
        for y in (M * .20, M * .34, M * .88):
            c.rectangle(0, y - 10, M, 20)
            c.fill()
        for x in (M / 8, 3 * M / 8, 5 * M / 8, 7 * M / 8):
            c.rectangle(x - 7, M * .27, 14, M * .62)
            c.fill()
            c.set_line_width(12)
            c.arc(x, M * .27, M * .052, 0, 7)
            c.stroke()
            flower(c, x, M * .27, M * .04, 4, .78)
            for d in (-1, 1):
                scroll(c, x + d * M * .055, M * .44, (-.2 if d > 0 else np.pi + .2), M * .052, 1.3, .26, .10, d)
                scroll(c, x + d * M * .055, M * .70, (.3 if d > 0 else np.pi - .3), M * .052, 1.3, .26, .10, -d)
                leaf(c, x, M * .57, np.pi / 2 + d * .6, M * .10, M * .018)
                leaf(c, x, M * .57, -np.pi / 2 + d * .6, M * .10, M * .018)
        c.restore()

    s_, c_ = canvas(N)
    c_.set_source_rgba(0, 0, 0, 1)
    fen(c_)
    fm = arr(s_).copy()
    g = n01(1.4, 231)
    put('fence', mixc((.15, .152, .165), (.34, .34, .36), g),
        bevel(fm, 5 * S) * 4 + g * .5, .9, mask=fm, metal=1.)
# ------------------------------------------------------------------ polished things
if do('check'):
    k = ((np.floor(X / N * 4) + np.floor(Y / N * 4)) % 2)[..., None]
    q = 128.
    fx = np.minimum(x5 % q, q - (x5 % q))
    fy = np.minimum(y5 % q, q - (y5 % q))
    j = np.clip(np.minimum(fx, fy) / 1.8, 0, 1)
    ti = np.random.default_rng(4).normal(size=(4, 4, 3))
    iy, ix = np.floor(Y / N * 4).astype(int) % 4, np.floor(X / N * 4).astype(int) % 4
    ln = ti[iy, ix, 0] * ((x5 % q) / q - .5) + ti[iy, ix, 1] * ((y5 % q) / q - .5)
    g = n01(2.2, 131)
    w = f(2.5, 135)
    v = np.clip(np.exp(-(np.abs(f(2.8, 132) + .3 * w) / .04)**2) + .6 * np.exp(-(np.abs(f(2.6, 136)) / .02)**2), 0, 1)
    ck = crk(133, .022)
    sc = np.exp(-(np.abs(f(1.5, 137, aniso=(2., 5.))) / .012)**2)
    worn = np.clip(n01(2.4, 138) * 2 - 1., 0, 1)
    c = np.where(k > .5, mixc((.66, .635, .60), (.86, .84, .80), g), mixc((.016, .014, .018), (.052, .046, .056), g))
    c = c * (1 + .10 * ti[iy, ix, 2][..., None])
    c = mixc(c, np.where(k > .5, np.array([.40, .375, .37]), np.array([.33, .30, .31])), v * .5)
    c = mixc(c, (.018, .017, .018), 1 - j)
    c = mixc(c, (.03, .028, .03), ck * .8)
    put(
        'check', c, j * 2.0 + ln * .7 - ck * 3.5 + g * .25 - sc * .15, .9,
        np.clip(.07 + .10 * g + .22 * worn + .06 * sc + .55 * (1 - j) + .3 * ck, 0, 1))
if do('porcelain'):
    d1, d2, _ = cells(N, 34, 151)
    d1 /= S
    d2 /= S
    cr = np.exp(-((d2 - d1) / 1.6)**2) * np.clip(n01(2.4, 152) * 2.2 - .5, 0, 1)
    d3, d4, _ = cells(N, 420, 154)
    c2 = np.exp(-((d4 - d3) / S / .7)**2) * np.clip(n01(2.2, 155) * 2.2 - 1., 0, 1) * .5
    g = n01(2.4, 153)
    c = mixc((.79, .77, .745), (.95, .935, .905), g)
    c = mixc(c, (.13, .095, .105), np.clip(cr * .85 + c2 * .5, 0, 1))
    put('porcelain', c, -cr * 1.8 - c2 * .6 + g * .4, .7, .07 + .08 * g + .4 * cr)
if do('ivory'):
    g = n01(2., 271)
    a = n01(1.4, 272, aniso=(1., 10.))
    put('ivory', mixc((.70, .63, .49), (.93, .89, .78), a), g * .8 + a * .4, .6, .13 + .12 * g)
if do('wax'):
    g = n01(2.2, 161, aniso=(3., 1.))
    a = n01(1.3, 162)
    dr = np.abs(np.sin((X / N * 7 + .22 * f(2.6, 163)) * np.pi * 2))**.8
    put('wax', mixc((.60, .50, .36), (.94, .87, .72), g * .6 + dr * .4), g * 3 + dr * 5, .6, .30 + .14 * a)
# ------------------------------------------------------------------ glass and dial: pictures with light behind them
if do('glass'):
    M = N
    pal = np.array([(.72, .02, .05), (.07, .09, .60), (.50, .07, .46), (.90, .52, .07), (.03, .34, .40),
                    (.82, .72, .55)], np.float32)
    y, x = Y, X
    u = np.abs(x / M - .5) * 2
    v = y / M
    r = np.random.default_rng(3)
    Q = M / 1024
    d1, d2, i = cells(M, 190, 201)
    ids = r.integers(0, len(pal), 400)
    col = pal[ids[i]]
    band = (u > .80) | (v < .055) | (v > .945)
    s1 = np.where(u > .80, v, x / M) * 22
    b_ = np.floor(s1).astype(int)
    col = np.where(
        band[..., None], np.where((b_ % 2 == 0)[..., None], np.array([.88, .46, .06]), np.array([.58, .012, .04])), col)
    lead = np.exp(-((d2 - d1) / (5. * Q))**2)
    fr = np.abs(s1 - np.round(s1))
    lead = np.where(band, np.exp(-(fr / .10)**2), lead)
    for q, w in ((np.abs(u - .80), .012), (np.abs(v - .055), .006), (np.abs(v - .945), .006)):
        lead = np.maximum(lead, np.exp(-(q / w)**2))
    s_, c = canvas(M)
    c.set_source_rgba(0, 0, 0, 1)
    c.move_to(M * .5, M * .30)
    c.curve_to(M * .58, M * .31, M * .60, M * .40, M * .60, M * .46)
    c.curve_to(M * .66, M * .60, M * .66, M * .76, M * .70, M * .90)
    c.line_to(M * .30, M * .90)
    c.curve_to(M * .34, M * .76, M * .34, M * .60, M * .40, M * .46)
    c.curve_to(M * .40, M * .40, M * .42, M * .31, M * .5, M * .30)
    c.close_path()
    c.fill()
    c.arc(M * .5, M * .265, M * .055, 0, 7)
    c.fill()
    fig = arr(s_).copy()
    s_, c = canvas(M)
    c.set_source_rgba(0, 0, 0, 1)
    for d in (-1, 1):
        c.move_to(M * (.5 + d * .08), M * .40)
        c.curve_to(M * (.5 + d * .42), M * .18, M * (.5 + d * .38), M * .55, M * (.5 + d * .20), M * .86)
        c.curve_to(M * (.5 + d * .22), M * .65, M * (.5 + d * .14), M * .52, M * (.5 + d * .08), M * .40)
        c.close_path()
        c.fill()
    wing = arr(s_).copy()
    hal = ((np.hypot(x - M * .5, y - M * .262) < M * .105)).astype(np.float32)
    col = mixc(col, (1., .72, .20), hal * .9)
    fold = .5 + .5 * np.sin((x / M - .5) * 90 * (1.2 - v))
    col = mixc(col, (.60, .58, .78), wing * .85)
    col = mixc(col, mixc((.03, .035, .20), (.15, .18, .66), fold), fig)
    hd = (np.hypot((x - M * .5) / .8, y - M * .272) < M * .036)
    col = np.where(hd[..., None], np.array([.92, .80, .68]), col)
    for m_ in (fig, wing, hal):
        e = cv2.morphologyEx((m_ > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((int(9 * Q), ) * 2, np.uint8))
        lead = np.maximum(lead, e)
    q = (np.abs(((x / M * 7 + v * 9) % 1) - .5) < .03) | (np.abs(((x / M * 7 - v * 9) % 1) - .5) < .03)
    lead = np.maximum(lead, (q * ((fig > .5) | (wing > .5))) * .9)
    gl = .55 + .62 * n01(1.7, 203)
    se = np.exp(-((d2 - d1) / (26 * Q))**2)
    col = col * (gl * (1 - .28 * se))[..., None]
    col = mixc(col, (.012, .010, .014), lead)
    put('glass', col, lead * 3.6 + n01(1.6, 204) * 1.2, .9, .10 + .40 * lead, metal=0.)
if do('rosewin'):
    M = N
    y, x = Y, X
    X_ = (x - M / 2) / (M / 2)
    Y_ = (y - M / 2) / (M / 2)
    r = np.hypot(X_, Y_)
    a = np.arctan2(Y_, X_)
    k = 12
    Q = M / 1024
    s_, c = canvas(M)
    c.set_source_rgba(0, 0, 0, 1)
    c.translate(M / 2, M / 2)
    R = M / 2 * .97
    c.arc(0, 0, R * .13, 0, 7)
    c.fill()
    for i in range(k):
        t = i * 2 * np.pi / k
        c.save()
        c.rotate(t)
        c.arc(R * .235, 0, R * .045, 0, 7)
        c.fill()
        c.move_to(R * .30, 0)
        c.curve_to(R * .36, -R * .085, R * .52, -R * .115, R * .60, -R * .085)
        c.curve_to(R * .665, -R * .05, R * .665, R * .05, R * .60, R * .085)
        c.curve_to(R * .52, R * .115, R * .36, R * .085, R * .30, 0)
        c.close_path()
        c.fill()
        c.rotate(np.pi / k)
        c.arc(R * .70, 0, R * .075, 0, 7)
        c.fill()
        c.rotate(-np.pi / k)
        c.arc(R * .815, 0, R * .105, 0, 7)
        c.fill()
        c.restore()
    op = arr(s_)
    pal = np.array([(.86, .02, .06), (.08, .12, .85), (.60, .06, .56), (1., .60, .08), (.03, .44, .56),
                    (.90, .09, .30)], np.float32)
    sec = np.floor((a / (2 * np.pi) * k * 2 + .5) % (k * 2)).astype(int)
    rg = np.digitize(r, [.13, .30, .46, .68, .76])
    col = pal[(sec + rg * 2) % 6]
    col = np.where((r < .13)[..., None], np.array([1., .82, .44]), col)
    d1, d2, _ = cells(M, 420, 211)
    ld = np.exp(-((d2 - d1) / (4. * Q))**2)
    gl = .55 + .60 * n01(1.6, 212)
    col = mixc(col * gl[..., None], (.02, .015, .02), ld * .85)
    st = np.array([.085, .080, .095]) * (.7 + .6 * n01(1.6, 213))[..., None]
    put(
        'rosewin', mixc(st, col, op),
        bevel(1 - op, 6 * S) * 6, .8, mask=np.where(r < .985, np.where(op > .5, .62, .80), .1))
if do('clock'):
    M = N
    s_, c = canvas(M)
    c.set_source_rgba(0, 0, 0, 1)
    c.translate(M / 2, M / 2)
    R = M / 2
    Q = M / 1024
    for q, w in ((.965, 14), (.90, 5), (.66, 5), (.62, 3)):
        c.set_line_width(w * Q)
        c.arc(0, 0, R * q, 0, 7)
        c.stroke()
    for i in range(60):
        c.save()
        c.rotate(i * np.pi / 30)
        c.rectangle((-3 if i % 5 else -7) * Q, -R * .955, (6 if i % 5 else 14) * Q, R * .05)
        c.fill()
        c.restore()
    nm = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
    c.select_font_face('serif', 0, 1)
    c.set_font_size(R * .17)
    for i, t in enumerate(nm):
        c.save()
        c.rotate(i * np.pi / 6)
        x0, y0, w, h, _, _ = c.text_extents(t)
        c.scale(.86, 1.25)
        c.move_to(-w / 2 - x0, -R * .695 / 1.25)
        c.show_text(t)
        c.restore()
    for d in range(4):
        c.save()
        c.rotate(d * np.pi / 2)
        damask(c, R * .27)
        c.restore()
    m = arr(s_)
    r = np.hypot(X - M / 2, Y - M / 2) / (M / 2)
    g = n01(2.3, 221)
    ck = np.exp(-(np.abs(f(2.6, 222)) / .022)**2) * np.clip(n01(2.2, 223) * 2 - 1, 0, 1)
    col = mixc((.60, .475, .30), (.95, .86, .65), g * .6 + .4 * (1 - r))
    col = mixc(col, (.10, .07, .06), ck * .6)
    col = mixc(col, (.030, .020, .024), m * .94)
    rim = (r > .945)
    col = np.where(rim[..., None] & (m[..., None] < .5), np.array([.90, .66, .30]), col)
    put('clock', col, m * 2.4 - ck * 2, .8, mask=np.where(r < .995, .7, .1), metal=(rim & (m < .5)) * 1.)
if do('grass'):
    r = np.random.default_rng(5)
    s_, c = canvas(N)
    c.set_source_rgba(0, 0, 0, 1)
    M = N
    for i in range(130):
        x = r.uniform(.03, .97) * M
        h = r.uniform(.25, .80) * M * (1 - .5 * abs(x / M - .5))
        b = r.uniform(-.22, .22) * M
        w = r.uniform(3, 8) * M / 1024
        c.move_to(x - w, M)
        c.curve_to(x - w, M - h * .5, x + b * .3, M - h * .8, x + b, M - h)
        c.curve_to(x + b * .3 + w, M - h * .75, x + w, M - h * .45, x + w, M)
        c.close_path()
        c.fill()
    for i in range(7):
        x = r.uniform(.1, .9) * M
        h = r.uniform(.6, .92) * M
        b = r.uniform(-.1, .1) * M
        c.set_line_width(5 * M / 1024)
        c.move_to(x, M)
        c.curve_to(x, M - h * .5, x + b, M - h * .7, x + b, M - h)
        c.stroke()
        flower(c, x + b, M - h, 30 * M / 1024, 9, r.random())
    put(
        'grass', mixc((.035, .045, .048), (.15, .165, .15),
                      np.clip(1 - Y / N, 0, 1) * .8 + .2 * n01(1.2, 251)), None, 1., mask=arr(s_))

# ------------------------------------------------------------------ the grain seen only close to: laid over the rest, many times to the metre. colour change goes where metal would
def fine(name, h, s, rough, tone):
    n = normal(h.astype(np.float32) * S, s)
    T[name] = dict(
        c=np.full((OUT, OUT, 3), .5, np.float32), n=np.dstack([down(n[..., 0]), down(n[..., 1])]),
        r=np.clip(down(rough), 0, 1), h=np.clip(down(norm01(h)), 0, 1), x=np.clip(down(tone), 0, 1))
    print(name, flush=True)

if do('fstone'):
    a = n01(1.15, 301)
    g = n01(1.7, 302)
    p = pits(303, 5200, .5)
    q = n01(.9, 305)
    fine(
        'fstone', a * 2.6 + g * 2.6 + q * 1.3 - p * 4.5, 1.05, .5 + .30 * (a - .5) + .25 * p,
        .5 + .42 * (a - .5) + .34 * (g - .5) - .30 * p)
if do('fwood'):
    a = n01(1., 311, aniso=(1., 34.))
    g = n01(1.5, 312, aniso=(1., 9.))
    fine('fwood', a * 2.4 + g * 1.6, .9, .5 + .30 * (a - .5), .5 + .55 * (a - .5) + .20 * (g - .5))
if do('fmetal'):
    a = n01(1.1, 321)
    sc = np.maximum(
        np.exp(-(np.abs(f(1.5, 322, aniso=(1., 9.))) / .016)**2),
        np.exp(-(np.abs(f(1.5, 323, aniso=(8., 1.))) / .012)**2) * .7)
    fine('fmetal', a * 1.3 - sc * 1.6, .8, .5 + .40 * (a - .5) + .35 * sc, .5 + .25 * (a - .5) - .2 * sc)
if do('fcloth'):
    w = np.sin(x5 * np.pi / 2.4) * np.sin(y5 * np.pi / 2.4 + np.pi * (np.floor(x5 / 2.4) % 2))
    a = n01(1., 331)
    fine('fcloth', w * 1.6 + a * 1.4, .9, .5 + .2 * (a - .5), .5 + .22 * w * .5 + .30 * (a - .5))
if __name__ == '__main__':
    P = MADE + '/surfaces'
    for k, t in T.items():
        np.savez(
            f'{P}/{k}.npz', c=(t['c'] * 255 + .5).astype(np.uint8), n=(t['n'] * 255 + .5).astype(np.uint8),
            r=(t['r'] * 255 + .5).astype(np.uint8), h=(t['h'] * 255 + .5).astype(np.uint8),
            x=(t['x'] * 255 + .5).astype(np.uint8))
    print(len(T), 'surfaces', round(time.time() - t0, 1), 's')
