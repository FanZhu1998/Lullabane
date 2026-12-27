# shared workshop for the congregation. y is up, z is forward, x is their left
from sculpt import *
import motifs as mo
from motifs import brush, at, drawn
import time, xatlas, fast_simplification as fs
from skimage.measure import marching_cubes
from where import GAME

Y = np.array([0, 1., 0])
X_ = np.array([1., 0, 0])
Z_ = np.array([0, 0, 1.])

def A(*p):
    return np.array(p, float)

def gridF(n, m, flip=False):
    i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
    q = np.stack([i, i + 1, i + m + 1, i + m], 1)
    q = q[:, ::-1] if flip else q
    return [tuple(x) for x in q.tolist()]

def gridN(P, closed=False):
    Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1) if closed else P
    n = unit(np.cross(np.gradient(Q, axis=1), np.gradient(Q, axis=0)))
    return n[:, 1:-1] if closed else n

def flipF(F):
    return [f[::-1] for f in F] if not isinstance(F, np.ndarray) else F[:, ::-1]

def one(b):
    return lambda V: {b: np.ones(len(V))}

def heights(st):
    def w(V):
        o = {}
        y = V[:, 1]
        for i, (yy, b) in enumerate(st):
            lo = st[i - 1][0] if i else -9
            hi = st[i + 1][0] if i < len(st) - 1 else 99
            q = np.where(
                y < yy,
                np.clip((y - lo) / (yy - lo), 0, 1) if i else 1,
                np.clip((hi - y) / (hi - yy), 0, 1) if i < len(st) - 1 else 1)
            o[b] = o.get(b, 0) + q * 1.
        return o

    return w

def gp(
        K, name, P, lay, rect, kind, W, u=None, v=None, paint=None, tint=(1, 1, 1), two=False, flip=None, hiP=None,
        closed=False, aok=1., glow=0., n_=None, ctr=None, mir=False, mb=None):
    """a grid as a piece. faces away from ctr unless told otherwise"""
    if flip is None:
        c = P.mean((0, 1)) if ctr is None else np.asarray(ctr)
        flip = ((P - c) * gridN(P, closed)).sum() < 0

    def pack(P):
        n, m = P.shape[:2]
        uu = np.linspace(0, 1, m) if u is None else np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(u)), u)
        vv = np.linspace(0, 1, n) if v is None else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(v)), v)
        return P.reshape(-1, 3), gridF(n, m, flip), np.stack(np.broadcast_arrays(uu[None, :], vv[:, None]),
                                                             2).reshape(-1, 2)

    lo = pack(P)
    hi = lo if hiP is None else pack(hiP)
    w = W(lo[0]) if callable(W) else W
    g = glow(lo[0]) if callable(glow) else glow
    p = K.add(name, hi, lo, lay, rect, kind, w, paint=paint, tint=tint, two=two, aok=aok, glow=g)
    p.ln0 = (gridN(P, closed) if n_ is None else n_).reshape(-1, 3) * (-1 if flip else 1)
    if mir:
        mirp(K, p, mb)
    return p

M_ = np.array([-1., 1, 1])

def mirb(b):
    return b[:-1] + ('R' if b[-1] == 'L' else 'L') if b[-1] in 'LR' else b

def mirp(K, p, mb=None):
    q = K.add(
        p.name + '_r', (np.asarray(p.hi[0]) * M_, flipF(p.hi[1]), p.hi[2]),
        (np.asarray(p.lo[0]) * M_, flipF(p.lo[1]), p.lo[2]), p.lay, p.rect, p.kind, {(mb or mirb)(b): w
                                                                                     for b, w in p.W.items()},
        paint=None, tint=p.tint, two=p.two, aok=p.aok, glow=p.glow)
    l = getattr(p, 'ln0', None)
    q.ln0 = None if l is None else l * M_
    q.floor = getattr(p, 'floor', 0)
    return q

def orient(V, F, c=None):
    n, _ = vnormals(V, F) if not isinstance(F, np.ndarray) else fastnormals(V, F)
    c = V.mean(0) if c is None else c
    return flipF(F) if (n * (V - c)).sum() < 0 else F

def tubeP(path, rad, m=8, flat=1., up=None, twist=0., caps=True):
    """a tube whose faces look outwards"""
    path = np.asarray(path, float)
    T = path[-1] - path[0]
    up = (np.array([0, 0, 1.]) if abs(unit(T)[2]) < .9 else np.array([0, 1., 0])) if up is None else up
    V, F, UV = tube(path, rad, m, 0, 0, flat, up, caps, twist)
    n = len(path)
    c = np.vstack([np.repeat(path, m + 1, 0)] + ([path[:1], path[-1:]] if caps else []))
    nn, _ = vnormals(V, F)
    F = flipF(F) if (nn * (V - c)).sum() < 0 else F
    L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    uv = np.stack([np.tile(np.linspace(0, 1, m + 1), n), np.repeat(L_, m + 1)], 1)
    uv = np.vstack([uv, np.array([[.5, 0], [.5, L_[-1]]])]) if caps else uv
    return V, F, uv

def lathe(prof, n=16, c=(0, 0, 0), M=None, cap=False, flute=None):
    """profile of (radius, height) turned about the y axis; M turns it afterwards"""
    p = np.asarray(prof, float)
    a = np.linspace(0, 2 * pi, n + 1)
    r = p[:, 0][:, None] * (1 if flute is None else flute(a)[None])
    P = np.stack(np.broadcast_arrays(np.sin(a) * r, p[:, 1][:, None],
                                     np.cos(a) * r), -1)
    P = P if M is None else P @ np.asarray(M).T
    return P + np.asarray(c)

def turn(d, up=(0, 0, 1)):
    """matrix that takes +y to d"""
    y = unit(np.asarray(d, float))
    x = np.cross(y, np.asarray(up, float))
    x = unit(x) if np.linalg.norm(x) > 1e-3 else unit(np.cross(y, (1., 0, 0)))
    z = np.cross(x, y)
    return np.stack([x, y, z], 1)

def dome(c, ax, r, h, m=10, k=3, sq=1.):
    c = np.asarray(c, float)
    x, y, d = frame(ax, (0, 1, 0))
    t = np.linspace(0, pi / 2, k + 1)[::-1]
    R = [ring(c + d * h * np.cos(a), x * r * np.sin(a),
              y * r * np.sin(a) * sq, m) for a in t[:-1]] + [np.repeat((c + d * h)[None], m, 0)]
    V, F, UV = grid(np.array(R), True, 1, 1)
    F = orient(V, F, c - d * r)
    return V, F, np.stack([(V - c) @ x, (V - c) @ y], 1) / r * .5 + .5

# ------------------------------------------------------------------ clay
class Clay(Field):
    """distance field to push, pull and carve"""
    def cut(s, d, k=0.):
        d = -d.astype(np.float32)
        if k > 0:
            q = np.clip(.5 - .5 * (d - s.d) / k, 0, 1)
            s.d = d * (1 - q) + s.d * q + k * q * (1 - q)
        else:
            s.d = np.maximum(s.d, d)
        return s

    def dcone(s, a, b, ra, rb):
        a, b = np.asarray(a, float), np.asarray(b, float)
        ab = b - a
        t = np.clip(((s.G - a) @ ab) / (ab @ ab), 0, 1)
        return np.linalg.norm(s.G - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)

    def dell(s, c, r, M=None):
        r = np.asarray(r, float)
        q = (s.G - np.asarray(c, float))
        q = (q if M is None else q @ M) / r
        l = np.linalg.norm(q, axis=1)
        return l * (l - 1) / np.maximum(np.linalg.norm(q / r, axis=1), 1e-6)

    def dpath(s, P, R):
        P = np.asarray(P, float)
        R = np.broadcast_to(R, (len(P), ))
        d = np.full(len(s.G), 9., np.float32)
        for i in range(len(P) - 1):
            d = np.minimum(d, s.dcone(P[i], P[i + 1], R[i], R[i + 1]))
        return d

    def noise(s, amp, freq, seed=0, oct_=3):
        r = np.random.default_rng(seed)
        from scipy.ndimage import map_coordinates
        n = 32
        d = np.zeros(len(s.G), np.float32)
        for o in range(oct_):
            g = r.normal(size=(n, n, n)).astype(np.float32)
            d += map_coordinates(g, (s.G * freq * 2**o).T % n, order=1, mode='grid-wrap') * .5**o
        s.d += d * amp
        return s

    def mesh(s, smooth=1):
        v = s.d.reshape(s.n)
        v = blur3(v, smooth) if smooth else v
        V, F, _, _ = marching_cubes(v, 0.)
        V = V * s.h + s.o
        F = F.astype(np.int64)
        n, _ = fastnormals(V, F)
        return V, (F if (n * (V - V.mean(0))).sum() > 0 else F[:, ::-1])

def blur3(v, s):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(v, s)

def coarse(V, F, n, agg=5):
    v, f = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=n, agg=agg)
    return v.astype(float), f.astype(np.int64)

def unwrap(V, F, pad=3, res=512, **k):
    """lay the skin out flat. returns the split mesh and its texture corners"""
    at_ = xatlas.Atlas()
    at_.add_mesh(V.astype(np.float32), F.astype(np.uint32))
    co = xatlas.ChartOptions()
    co.max_iterations = 2
    for a, b in k.items():
        setattr(co, a, b)
    po = xatlas.PackOptions()
    po.padding = pad
    po.resolution = res
    po.bilinear = True
    at_.generate(co, po)
    vm, ix, uv = at_[0]
    return V[vm], ix.astype(np.int64), np.asarray(uv, float), vm

def sculpted(
        K, name, cl, n, lay, rect, kind, W, paint, cast=.02, smooth_=1, glow=0., tint=(1, 1, 1), keep=None, mesh=None,
        **k):
    """clay -> fine mesh -> light mesh with the fine one baked into its texture"""
    V, F = cl.mesh(smooth_) if mesh is None else mesh
    v, f = coarse(V, F, n)
    v2, f2, uv, vm = unwrap(v, f, res=max(rect[2] - rect[0], rect[3] - rect[1]), **k)
    w = W(v2) if callable(W) else W
    g = glow(v2) if callable(glow) else glow
    p = K.add(name, (V, F, None), (v2, f2, uv), lay, rect, kind, w, paint=paint, cast=cast, glow=g, tint=tint)
    n0, _ = fastnormals(v, f)
    p.ln0 = n0[vm]
    return p

# ------------------------------------------------------------------ skins
def tile(a, H, W):
    return np.tile(a, (H // a.shape[0] + 1, W // a.shape[1] + 1))[:H, :W]

def tfbm(H, W, b, seed, n=512):
    return tile(fbm(n, b, seed), H, W)

def p3(P, freq, seed, oct_=3):
    """solid noise at surface points"""
    from scipy.ndimage import map_coordinates
    r = np.random.default_rng(seed)
    s = P.shape[:-1]
    q = P.reshape(-1, 3)
    d = np.zeros(len(q), np.float32)
    for o in range(oct_):
        g = r.normal(size=(24, 24, 24)).astype(np.float32)
        d += map_coordinates(g, (q * freq * 2**o).T % 24, order=1, mode='grid-wrap') * .5**o
    return d.reshape(s)

def crackle(H, W, m, seed, w=1.2):
    d1, d2, i = cells(512, m, seed)
    return tile(np.clip(1 - (d2 - d1) / w, 0, 1), H, W), tile(i.astype(np.float32), H, W)

def swatch(K, lay, rect, fn):
    """fill part of a sheet directly: fn(H,W)-> col, normal height (px), rough or alpha"""
    x0, y0, x1, y1 = rect
    H, W = y1 - y0, x1 - x0
    c, h, r = fn(H, W)
    K.C[lay][y0:y1, x0:x1] = np.clip(np.broadcast_to(c, (H, W, 3)), 0, 1)
    nx = np.clip(-np.gradient(h, axis=1), -1, 1) * .5 + .5
    ny = np.clip(np.gradient(h, axis=0), -1, 1) * .5 + .5
    K.M[lay][y0:y1, x0:x1] = np.dstack([nx, ny, np.broadcast_to(np.asarray(r, np.float32), (H, W))])
    K.used[lay][y0:y1, x0:x1] = True
    return rect

def iron(H, W):
    n = norm01(tfbm(H, W, 1.9, 3))
    m = norm01(tfbm(H, W, 1.1, 4))
    h = n * 2.2 + m * .6
    return mixc(
        (.055, .050, .056),
        (.30, .285, .31), np.clip(n * .8 + m * .3 - .15, 0, 1)) * (1 - .4 * (m < .2))[..., None], h, .42 + .25 * m

def brass(H, W):
    n = norm01(tfbm(H, W, 2.1, 5))
    m = norm01(tfbm(H, W, 1., 6))
    t = np.clip((.42 - n) * 3, 0, 1)
    return mixc(mixc((.36, .22, .07), (.90, .66, .28), np.clip(n * 1.1, 0, 1)),
                (.10, .13, .09), t * .6) * (1 - .12 * m)[..., None], n * 1.0 + m * .5, .24 + .22 * t + .12 * m

def silver(H, W):
    n = norm01(tfbm(H, W, 2.1, 7))
    m = norm01(tfbm(H, W, 1., 8))
    return mixc((.34, .34, .38), (.86, .86, .90), n) * (1 - .10 * m)[..., None], n * .8 + m * .5, .24 + .16 * m

def staves(H, W, scale=1., seed=1, ink=(.10, .07, .07), paper=(.86, .80, .66)):
    """a page of old music: five-line staves, notes, foxing and burnt edges are left to the caller"""
    r = np.random.default_rng(seed)

    def f(c):
        g = 3.4 * scale
        y = 9 * scale
        while y < H + 20:
            for k in range(5):
                c.set_line_width(.62 * scale)
                c.move_to(0, y + k * g)
                c.line_to(W, y + k * g)
                c.stroke()
            at(c, 7 * scale, y + 3 * g, g * .98, 0, 1, mo.clef)
            x = 22 * scale
            while x < W:
                p = r.integers(-1, 9)
                at(c, x, y + p * g * .5, g * .56, 0, 1, mo.note, int(r.integers(0, 4)), bool(p > 3))
                x += r.uniform(10, 22) * scale
            for x in np.arange(60 * scale, W, r.uniform(70, 95) * scale):
                c.set_line_width(.8 * scale)
                c.move_to(x, y)
                c.line_to(x, y + 4 * g)
                c.stroke()
            y += 30 * scale

    m = drawn(W, H, f, 3)
    n = norm01(tfbm(H, W, 2.2, seed + 20))
    sp = np.clip((norm01(tfbm(H, W, 1.6, seed + 21)) - .80) * 5, 0, 1)
    col = mixc(np.array(paper) * .80,
               np.array(paper) * 1.06, n)
    col = mixc(col, (.50, .33, .17), sp * .45)
    return mixc(col, ink, m * .88), m

def porcelain(c, tint=(.90, .88, .86), seed=1, crack=1., gold=0., grime=1., keep=1.):
    """glazed, crazed and unwashed"""
    k, _ = crackle(c.H, c.W, 34, seed, 1.5)
    k2, _ = crackle(c.H, c.W, 520, seed + 1, .9)
    n = p3(c.P, 9, seed)
    g = np.clip((.80 - c.ao) * 1.7, 0, 1) * grime
    m = np.clip(k * crack * smooth(-.4, .5, n), 0, 1) * keep
    col = np.ones((c.H, c.W, 3), np.float32) * np.array(tint) * (1 + .02 * n)[..., None]
    col = mixc(col, (.55, .47, .42), k2 * .16)
    col = mixc(col, (.34, .27, .25), g * .75)
    col = mixc(col, (.86, .62, .22) if gold else (.05, .035, .04), m * .92)
    return dict(col=col, rough=.20 + .30 * g + .2 * m - (.05 if gold else 0) * m, h=-m * 3.5e-4 + n * 2e-5)

def cloth(c, base=(.050, .045, .058), hi=(.11, .098, .125), seed=1, scale=1., rough=.80, worn=.35):
    y, x = np.mgrid[0:c.H, 0:c.W]
    w = (np.sin((x + y) * pi / 2) * .5 + np.sin((x - y) * pi / 3) * .4).astype(np.float32)
    n = tfbm(c.H, c.W, 1.8, seed)
    n2 = tfbm(c.H, c.W, 2.4, seed + 1)
    col = mixc(base, hi, np.clip(.30 + .22 * n2 + worn * np.clip(c.ao - .8, 0, .2) * 3, 0,
                                 1)) * (1 + .10 * w + .05 * n)[..., None]
    return dict(
        col=col * (.40 + .60 * c.ao**1.2)[..., None], rough=rough + .05 * n, h=w * 2.4e-5 * scale + n * 2.4e-5 * scale)

# ------------------------------------------------------------------ porcelain faces, all cast from one head
_H = {}

def headmesh():
    if not _H:
        import doll as hb
        V, F, u, I = hb.sub(lambda q: all(hb.BW['head'][j] + hb.BW['jaw'][j] > .9 for j in q))
        isl = [hb.VT[hb.FT[i]].mean(0) for i in I]
        keep = [k for k, t in enumerate(isl) if not (t[0] > .74 and t[1] < .145)]
        F = [F[k] for k in keep]
        P = hb.G(V)
        e = {s: hb.G(hb.J[s + '-eye'][None])[0]
             for s in 'lr'}
        _H.update(V=P, F=F, e=e, c=np.array([0, e['l'][1], 0]))
    return _H

def mask(
        K, name, c, fw, up, sc, lay, rect, W, paint, n=1500, back=.0, eyes=True, brow=0., kind='porcelain', cry=0.,
        carve=None, top=.115):
    """a face plate: c is the middle of the eyes, sc 1 is life size. the eyes are cut right through"""
    h = headmesh()
    V = h['V'] - h['c']
    F = [f for f in h['F'] if all(V[j][2] > back and V[j][1] > -.125 and V[j][1] < top for j in f)]
    u = np.array(sorted({j
                         for q in F
                         for j in q}))
    mp = {j: i
          for i, j in enumerate(u)}
    P = V[u]
    F = [tuple(mp[j] for j in q) for q in F]
    if carve is not None:
        P = carve(P)
    from skeleton import catclark
    hv, hf = catclark(P, F, n=2)
    fw, up = unit(np.asarray(fw, float)), np.asarray(up, float)
    up = unit(up - fw * (up @ fw))
    x = np.cross(up, fw)
    R = np.stack([x, up, fw], 1)
    go = lambda Q: np.asarray(c) + (Q * sc) @ R.T
    T = tris(F)
    v, f = (P, T) if n >= len(T) else coarse(P, T, n, 3)
    uv = lambda Q: np.stack([
        .5 + .5 * np.sin(np.arctan2(Q[:, 0], Q[:, 2] + .02) * .62) / np.sin(1.35 * .62) * .98, .5 -
        (Q[:, 1] - .0) / .245
    ], 1)
    K.loc = lambda Q: ((Q - np.asarray(c)) @ R) / sc
    p = K.add(
        name, (go(hv), tris(hf), None), (go(v), f, np.clip(uv(v), .004, .996)), lay, rect, kind,
        W(go(v)) if callable(W) else W, paint=paint, cast=.012 * sc, over=lambda Q: Q @ fw)
    n0, _ = fastnormals(v, f)
    p.ln0 = n0 @ R.T
    p.loc = (np.asarray(c), R, sc)
    return p

def facelines(c, loc):
    """position on the face in life-size metres, for painting"""
    o, R, sc = loc
    q = (c.P - o) @ R / sc
    return q[..., 0], q[..., 1], q[..., 2]

EYE = (.0322, .0)

def hollow(K, name, loc, bone, lay, rect, r=.017, glow=0., col=(1, .2, .1), deep=.010, sq=.62, kind='plain'):
    """what is behind the eyes: a small dark bowl, or a lit one"""
    o, R, sc = loc
    for s in (-1, 1):
        a = np.linspace(0, 2 * pi, 13)[:-1]
        e = np.array([s * EYE[0], -.0005, .1245])
        V = [e + (0, 0, -.020)]
        for q, z in ((.5, -.017), (1., -.007)):
            V += [e + np.array([np.cos(b) * r * q, np.sin(b) * r * q * sq, z]) for b in a]
        V = o + (np.array(V) * sc) @ R.T
        F = [(0, 1 + i, 1 + (i + 1) % 12) for i in range(12)] + [(1 + i, 13 + i, 13 + (i + 1) % 12, 1 + (i + 1) % 12)
                                                                 for i in range(12)]
        n, _ = vnormals(V, F)
        F = flipF(F) if (n @ R[:, 2]).sum() < 0 else F
        g = np.r_[1., np.full(12, .7), np.full(12, .15)] * glow
        K.add(
            f'{name}{s}', (V, F, None), (V, F, np.full((25, 2), .5)), lay, rect, kind, {bone: np.ones(25)},
            tint=np.asarray(col) * (1. if glow else .02), glow=g, aok=0)

# ------------------------------------------------------------------ jointed hands
def hand(
        K, name, wr, d, up, s, ln, bone, fbone, lay, rP, rT, tint=(1, 1, 1), r=.0105, spread=.36, curl=.30, claw=True,
        palm=.045, W2=None, kindT='metal', thumb=True, tw=0., mir=False):
    """a palm and five fingers of three links with ball joints; the last link is a needle"""
    d = unit(np.asarray(d, float))
    up = np.asarray(up, float)
    up = unit(up - d * (up @ d))
    x = unit(np.cross(up, d))
    wr = np.asarray(wr, float)
    L_ = []
    J_ = []
    cl = []
    n = 9
    P = []
    for t, w, h in ((0, .55, .62), (.12, .70, .66), (.35, .95, .62), (.65, 1.08, .54), (.90, 1.0, .46), (1.02, .72,
                                                                                                         .34)):
        a = np.linspace(0, 2 * pi, 15)
        P.append(
            wr + d * palm * 2.0 * t + np.outer(np.cos(a) * palm * w * .92, x) +
            np.outer(np.sin(a) * palm * h * .62, up))
    P = np.array(P)
    gp(K, name + 'palm', P, lay, rP, 'porcelain', {bone: np.ones(P.shape[0] * P.shape[1])}, closed=True, tint=tint)
    fing = [(k - 1.5) for k in range(4)]
    for k in fing:
        b = wr + d * palm * 1.98 + x * k * palm * .50
        dd = unit(d + x * k * spread * .42)
        l = ln * (1 - .10 * abs(k - .0)**1.2)
        q = dd.copy()
        p = b
        ax = unit(np.cross(up, dd))
        pts = [p]
        for j, (f, c) in enumerate(((.36, .10), (.30, .62), (.34, .85))):
            q = unit(q - up * curl * c)
            p = p + q * l * f
            pts.append(p)
        L_.append((pts, 1.))
    if thumb:
        b = wr + d * palm * .75 - x * s * palm * .92
        dd = unit(d * .62 - x * s * .74 - up * .18)
        pts = [b]
        p = b
        q = dd
        for f, c in ((.34, .1), (.26, .45), (.26, .6)):
            q = unit(q - up * curl * c + d * .10)
            p = p + q * ln * .72 * f
            pts.append(p)
        L_.append((pts, 1.05))
    for i, (pts, q) in enumerate(L_):
        w_ = {fbone: 1.}
        for j in range(3):
            a, b = pts[j], pts[j + 1]
            e = b - a
            l = np.linalg.norm(e)
            rr = r * q * (1., .88, .74)[j]
            ts = np.array([.04, .12, .30, .60, .86, .97]) if j < 2 else np.array([.04, .12, .30, .60, .85, 1.])
            rs = np.array([.60, .92, 1.0, .86, .84, .55]) if j < 2 else np.array([.60, .96, .90, .55, .22, .01])
            V, F, uv = tubeP([a + e * t for t in ts], rs * rr, 7, up=up)
            K.add(
                f'{name}{i}{j}', (V, F, None), (V, F, np.clip(uv * (1, 4) % 1, .03, .97)), lay,
                rP if j < 2 or not claw else rT, 'porcelain' if j < 2 or not claw else kindT,
                {fbone: np.ones(len(V))} if j or i < 4 else {bone: np.full(len(V), .5), fbone: np.full(len(V), .5)},
                tint=tint if j < 2 or not claw else (1, 1, 1))
            V, F, uv = ball(a, rr * 1.10, 7, 5)
            K.add(
                f'{name}b{i}{j}', (V, F, None), (V, F, uv * .4 + .3), lay, rT, kindT,
                {(bone if j == 0 else fbone): np.ones(len(V))})

def ball(c, r, m=10, k=7, sq=(1, 1, 1)):
    t = np.linspace(0, pi, k)
    a = np.linspace(0, 2 * pi, m + 1)
    P = np.stack([np.outer(np.sin(t), np.sin(a)),
                  np.outer(np.cos(t), np.ones(m + 1)),
                  np.outer(np.sin(t), np.cos(a))], -1) * r * np.asarray(sq) + np.asarray(c)
    V = P.reshape(-1, 3)
    F = orient(V, gridF(k, m + 1), np.asarray(c))
    return V, F, np.stack([np.tile(np.linspace(0, 1, m + 1), k),
                           np.repeat(np.linspace(0, 1, k), m + 1)], 1)

def flat(p):
    """hard edges: every face keeps its own normal"""
    V = np.asarray(p.lo[0], float)
    N = np.zeros_like(V)
    for f in p.lo[1]:
        N[list(f)] = unit(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]))
    p.ln0 = N
    return p

def part(K, name, m, lay, rect, kind, W, tint=(1, 1, 1), glow=0., s=None, aok=1., uv=None, two=False):
    """a small plain piece using a swatch; m is (V,F,uv) or a grid"""
    if isinstance(m, np.ndarray):
        P = m
        n, k = P.shape[:2]
        V = P.reshape(-1, 3)
        fl = ((V - V.mean(0)) * gridN(P, True).reshape(-1, 3)).sum() < 0
        F = gridF(n, k, fl)
        q = np.stack(
            [np.tile(np.linspace(0, 1, k), n), np.repeat(np.linspace(0, 1, n), k)], 1)
        N = gridN(P, True).reshape(-1, 3) * (-1 if fl else 1)
    else:
        V, F, q = m
        N = None
    if s:
        q = np.stack([V[:, 0] * s + V[:, 2] * s * .7, V[:, 1] * s], 1)
        q = np.abs((q + 1) % 2 - 1)
    q = np.clip(q if uv is None else uv, .02, .98)
    p = K.add(
        name, (V, F, None), (V, F, q), lay, rect, kind,
        W(V) if callable(W) else W, tint=tint, glow=glow, aok=aok, two=two)
    p.ln0 = N
    return p

# ------------------------------------------------------------------ cloth that hangs from shoulders
def robe(
        R, n, m, full, folds, amp, field, seed=1, frames=90, grav=-7., self_r=.006, be=1e-5, far=((3, 2e-5), (6, 6e-5)),
        jag=None, closed=True, pinrows=1, skin=.006, wind=None, fric=.3, a0=0., a1=2 * pi, sub=12, target=None,
        pull=None, st=2e-8):
    """R(v,a)-> points of the ideal shape; the cloth is wider than that and finds its own folds"""
    a = np.linspace(a0, a1, m, endpoint=not closed)
    s = np.linspace(0, 1, n)
    rg = np.random.default_rng(seed)
    q = int(folds) + 5
    ja = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, q), rg.uniform(
        -1, 1, q)) * (np.clip(np.minimum(np.arange(m), m - np.arange(m)) / (m / 14), 0, 1) if closed else 1)
    ph = folds * (a - a0) / (a1 - a0) * 2 * pi + ja * 1.1
    B_ = np.array([R(t, a) for t in s])
    ax = B_.mean(1, keepdims=True)
    o = B_ - ax
    o = o * (1, 0, 1)
    o = unit(o)
    w = amp * (.15 + s**.8)[:, None]
    P = B_ + o * (w * (np.sin(ph) * .9 + .35 * np.sin(2.3 * ph + 1) + .45)[None])[..., None]
    E = sheet(n, m, closed, st, 8e-7, be, far)
    nx = np.roll(B_, -1, 1) if closed else np.concatenate([B_[:, 1:], 2 * B_[:, -1:] - B_[:, -2:-1]], 1)
    lh = np.linalg.norm(nx - B_, axis=2) * np.interp(s, np.linspace(0, 1, len(full)), full)[:, None]
    dv = np.linalg.norm(np.diff(B_, axis=0), axis=2)
    cs = np.concatenate([np.zeros((1, m)), np.cumsum(dv, 0)])
    if jag is not None:
        cs = cs * (1 + jag(a)[None] * s[:, None]**2)
    E2 = []
    for e, l, c in E:
        i0, j0, i1, j1 = e[:, 0] // m, e[:, 0] % m, e[:, 1] // m, e[:, 1] % m
        dj = (j1 - j0)
        dj = np.where(np.abs(dj) > m / 2, dj - np.sign(dj) * m, dj)
        k = (i0 + i1) // 2
        E2.append((e, np.hypot(np.abs(dj) * lh[k, np.minimum(j0, j1)], cs[i1, j0] - cs[i0, j0]), c))
    w = np.ones(n * m)
    w[:m * pinrows] = 0
    return drape(
        P.reshape(-1, 3), E2, w, field, skin=skin, fric=fric, self_r=self_r, grav=(0, grav, 0), frames=frames, sub=sub,
        damp=.992, wind=wind, target=target, pull=pull).reshape(n, m, 3), a

def lowgrid(Y_, n, m, closed=True, cols=None):
    Y2 = np.concatenate([Y_, Y_[:, :1]], 1) if closed else Y_
    r = np.round(np.linspace(0, Y2.shape[0] - 1, n)).astype(int)
    c = np.unique(np.round(np.linspace(0, Y2.shape[1] - 1, m)).astype(int)) if cols is None else cols
    N = gridN(Y2, closed)
    return Y2[r][:, c], N[r][:, c], Y2, r, c

def robew(pre, n, ytop, ybot, base, upper=None, z0=0.):
    def w(V):
        a = np.arctan2(V[:, 0], V[:, 2] - z0)
        u = (a / (2 * pi) * n) % n
        i0 = np.floor(u).astype(int) % n
        i1 = (i0 + 1) % n
        fr = u - np.floor(u)
        fr = fr * fr * (3 - 2 * fr)
        v = np.clip((ytop - V[:, 1]) / (ytop - ybot), 0, 1.05)
        o = {}
        w0 = np.clip(1 - v / .22, 0, 1)
        w2 = np.clip((v - .22) / .42, 0, 1)
        w1 = np.where(v < .22, v / .22, 1 - w2)
        up = upper(V) if upper else {base: np.ones(len(V))}
        for b, x in up.items():
            o[b] = x * w0
        for i in range(n):
            for k, x in ((0, w1), (1, w2)):
                o[f'{pre}{i}_{k}'] = x * (np.where(i0 == i, 1 - fr, 0) + np.where(i1 == i, fr, 0))
        return o

    return w

def robechains(K, pre, n, ytop, ybot, rad, par, z0=0.):
    for i in range(n):
        a = 2 * pi * i / n
        for k, v in enumerate((.10, .52)):
            r = np.interp(v, [0, 1], rad)
            K.bone(
                f'{pre}{i}_{k}', (np.sin(a) * r, lerp(ytop, ybot, v), z0 + np.cos(a) * r),
                par if k == 0 else f'{pre}{i}_0')

def finish(K, extra, q=(88, 86), rays=48, dist=.35):
    t = time.time()
    K.bake(False, rays=rays, dist=dist)
    K.export(GAME, extra, q=q)
    print('   ',
          sorted(K.stats.items(), key=lambda q: -q[1])[:12], round(time.time() - t, 1), 's')

# ------------------------------------------------------------------ lace for veils and hems: one repeating strip, top to scallop
def lacestrip(K, lay, rect, seed=1, dense=.6, S=None, col=(.95, .95, .95), spray=True):
    x0, y0, x1, y1 = rect
    W, H = x1 - x0, y1 - y0
    S = S or W // 4
    k = H / 230.

    def one_(c):
        for i in range(-1, W // S + 1):
            c.save()
            c.translate(i * S, 0)
            w = S / 2
            for q in (0, 1):
                cx = (q + .5) * w
                R = w * .45
                cy = H - R - 8 * k
                c.set_line_width(3. * k)
                c.arc(cx, cy, R, .08, pi - .08)
                c.stroke()
                c.set_line_width(1.7 * k)
                c.arc(cx, cy, R * .84, .1, pi - .1)
                c.stroke()
                for a in np.linspace(.1, pi - .1, 10):
                    c.arc(cx + np.cos(a) * (R + 5.5 * k), cy + np.sin(a) * (R + 5.5 * k), 2.7 * k, 0, 7)
                    c.fill()
                at(c, cx, cy + R * .12, R * .36, 0, 1, mo.rosehead, q + seed)
                for a in (-2.6, -.55):
                    at(
                        c, cx + np.cos(a) * R * .34, cy + R * .12 + np.sin(a) * R * .34, R * .46, a, 1, mo.rleaf, 1.,
                        .32)
            if spray:
                y = H * .42
                at(c, S / 2, y, S * .10, 0, 1, mo.rosehead, seed + 3)
                for f in (-1, 1):
                    c.save()
                    c.translate(S / 2, y)
                    c.scale(f, 1)
                    brush(
                        c, [(S * .08, S * .05), (S * .2, S * .12), (S * .32, S * .04), (S * .38, -S * .08)],
                        [3.4 * k, 3 * k, 2.4 * k, 1.6 * k], 30)
                    at(c, S * .40, -S * .10, S * .045, 0, 1, mo.rosehead, seed + 5)
                    [
                        at(c, S * x, S * yy, S * .10, a, 1, mo.rleaf, 1., .32)
                        for x, yy, a in ((.10, -.02, -.5), (.16, .10, 1.0), (.27, .09, -.9), (.34, .02, .9))
                    ]
                    c.restore()
            c.restore()
        for y, w in ((4, 5), (13, 2.)):
            c.set_line_width(w * k)
            c.move_to(-9, y * k)
            c.line_to(W + 9, y * k)
            c.stroke()

    m = drawn(W, H, one_, 3)
    yy, xx = np.mgrid[0:H * 2, 0:W * 2] / 2.
    q = max(5., 8 * k)
    u = xx / q
    v = yy / (q * .866)
    a = np.minimum(np.abs((u + v * .5) % 1 - .5), np.minimum(np.abs((u - v * .5) % 1 - .5), np.abs(v % 1 - .5)))
    net = smooth(.13, .08, a)
    w = S / 2
    R = w * .45
    cy = H - R - 8 * k
    low = cy + np.sqrt(np.maximum(0, (R - 3 * k)**2 - ((xx % w) - w / 2)**2))
    net = cv2.resize((net * (yy < low) * dense).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    al = np.clip(np.maximum(m, net * 1.35), 0, 1)
    h = blurs(m, 1.) * 1.5
    nx = np.clip(-np.gradient(h, axis=1), -1, 1) * .5 + .5
    ny = np.clip(np.gradient(h, axis=0), -1, 1) * .5 + .5
    K.C[lay][y0:y1, x0:x1] = np.array(col) * (.92 + .08 * m)[..., None]
    K.M[lay][y0:y1, x0:x1] = np.dstack([nx, ny, np.clip(al * 1.1, 0, 1)])
    K.used[lay][y0:y1, x0:x1] = True
    return rect

def wrapu(P, N, u, name=None):
    """cut a strip wherever its repeating texture starts again, so that it can live inside a shared sheet"""
    out = []
    u = np.asarray(u, float)
    k0, k1 = int(np.floor(u.min() + 1e-9)), int(np.ceil(u.max() - 1e-9))
    for k in range(k0, k1):
        uu = np.unique(
            np.concatenate([[max(k, u.min())], u[(u > k + 1e-6) & (u < k + 1 - 1e-6)], [min(k + 1, u.max())]]))
        f = lambda A: np.stack(
            [np.stack([np.interp(uu, u, A[i, :, j]) for j in range(3)], 1) for i in range(A.shape[0])])
        out.append((f(P), unit(f(N)), uu - k))
    return out

def trim(K, name, P, N, u, lay, rect, W, tint, v=(0, .55, 1.), kind='lace', flip=None, aok=1.):
    for i, (p, n, uu) in enumerate(wrapu(P, N, u)):
        f = (gridN(p) * n).sum() < 0
        gp(
            K, f'{name}{i}', p, lay, rect, kind, W,
            u=np.interp(np.linspace(0, 1, p.shape[1]), np.linspace(0, 1, len(uu)),
                        uu), v=np.array(v), tint=tint, two=True, flip=f, n_=n * (-1 if f else 1), aok=aok)

def hemlace(K, name, Y_, N, cc, u, lay, rect, W, h, tint, over=.25):
    """lace sewn along the last row of a fallen cloth"""
    e = Y_[-1][cc]
    d = unit(Y_[-1] - Y_[-3])[cc]
    P = np.stack([e - d * h * over, e + d * h * .35, e + d * h * (1 - over)])
    trim(K, name, P, np.stack([N[-1]] * 3), u, lay, rect, W, tint)

# ------------------------------------------------------------------ growing things
def barkskin(H, W):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    a = tfbm(H, W, 2.2, 31)
    b = tile(fbm(512, 1.7, 32, aniso=(3.2, .75)), H, W)
    b2 = tile(fbm(512, 1.5, 33, aniso=(6., 1.1)), H, W)
    r = np.abs(b * .8 + .35 * a)
    r2 = np.abs(b2)
    hh = np.clip(r * 1.15, 0, 1) * .7 + np.clip(r2, 0, 1) * .3
    col = mixc((.030, .022, .024), (.235, .185, .165), np.clip(hh * 1.05 - .12, 0, 1))
    col = mixc(col, (.36, .31, .28),
               np.clip(hh - .72, 0, 1) * 1.6)
    mo_ = np.clip((norm01(tfbm(H, W, 2.4, 34)) - .62) * 4, 0, 1) * np.clip(1.1 - hh, 0, 1)
    col = mixc(col, (.085, .105, .055), mo_ * .55)
    return col, hh * 6.5, .62 + .22 * (1 - hh)

def limb(
        K, name, a, b, r0, r1, lay, rect, W, k=3, m=6, n=14, turns=1.1, seed=0, bow=(0, 0, 0), tint=(1, 1, 1), thorn=.5,
        s=1.1, core=True):
    """a limb of twisted stems"""
    q = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    P = catmull([a, lerp(a, b, .35) + np.asarray(bow, float) * .8,
                 lerp(a, b, .70) + np.asarray(bow, float) * .7, b], n)
    T = unit(np.gradient(P, axis=0))
    x, y, _ = frame(T[0])
    t = np.linspace(0, 1, n)
    R = lerp(r0, r1, t)
    if core:
        V, F, uv = tubeP(P, R * .62, m)
        part(
            K, name + 'c', (V, F, uv), lay, rect, 'plain', W,
            np.asarray(tint) * .6, uv=np.stack(
                [np.abs((uv[:, 0] * 1.0) % 2 - 1), np.abs((uv[:, 1] * s) % 2 - 1)], 1))
    for i in range(k):
        ph = i * 2 * pi / k + q.uniform(-.4, .4)
        tw = turns * 2 * pi * q.uniform(.7, 1.2) * (1 if seed % 2 else -1)
        X = np.empty_like(P)
        xx = x.copy()
        for j in range(n):
            xx = xx - T[j] * (xx @ T[j])
            xx = unit(xx)
            yy = np.cross(T[j], xx)
            g = ph + tw * t[j]
            X[j] = P[j] + (xx * np.cos(g) + yy * np.sin(g)) * R[j] * .58 * (1 + .12 * np.sin(j * 1.3 + i))
        rr = R * .50 * q.uniform(.75, 1.15) * (1 + .16 * np.sin(t * 17 + i * 2))
        V, F, uv = tubeP(X, rr, m)
        part(
            K, f'{name}{i}', (V, F, uv), lay, rect, 'plain', W,
            np.asarray(tint) * q.uniform(.85, 1.15),
            uv=np.stack([np.abs((uv[:, 0] * .8 + i * .3) % 2 - 1),
                         np.abs((uv[:, 1] * s + i * .37) % 2 - 1)], 1))
        for j in range(1, n - 1):
            if q.random() < thorn:
                g = q.uniform(0, 2 * pi)
                xx = unit(np.cross(T[j], A(np.cos(g), np.sin(g), .3)))
                o = X[j] + xx * rr[j] * .8
                l = R[j] * q.uniform(.55, .95) + .02
                d = unit(xx + T[j] * .45)
                w = rr[j] * .36
                z = np.cross(d, T[j])
                V = np.array([o - T[j] * w * 1.3, o + z * w * .7, o + T[j] * w * 1.3, o - z * w * .7, o + d * l])
                F = orient(V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
                part(
                    K, f'{name}t{i}{j}', (V, F, np.array([(.1, .1), (.3, .1), (.1, .1), (.3, .1), (.2, .6)])), lay,
                    rect, 'plain', W,
                    np.array([.62, .30, .28]) * 1.1)

def rosemesh(p, nrm, s, seed=0, rings=((5, 1., 1.15), (5, .74, .80), (4, .48, .45), (3, .26, .15))):
    """petals as cupped little sheets; returns V,F,uv,shade"""
    r = np.random.default_rng(seed)
    x, y, d = frame(np.asarray(nrm, float), (0, 1, .1))
    V = []
    F = []
    U = []
    S = []
    o = 0
    for k, (n, R, op) in enumerate(rings):
        for i in range(n):
            a = i * 2 * pi / n + k * .55 + r.normal(0, .10)
            c, z = np.cos(a), np.sin(a)
            e = x * c + y * z
            f = -x * z + y * c
            g = []
            for t in (0, .35, .70, 1.):
                for u in (-1, -.35, .35, 1):
                    w = .62 * R * np.sin(min(1., t * 1.15 + .12) * pi * .62) * (1 - .18 * (t > .9) * (abs(u) > .5))
                    th = op * t**.9
                    rr = R * (np.sin(th) * .82 + .06) * 1.0
                    h = R * (.50 * t * np.cos(th * .80)) - .10 * k * 0 + .16 * k
                    cup = .20 * R * (u * u) * (1 - .55 * t) * (1 if op > .5 else 1.)
                    g.append(
                        np.asarray(p) + s * (
                            e * (rr * t**.35 if t > 0 else .03) - e * cup * .8 + f * u * w * (1 if t > 0 else .25) + d *
                            (h + cup * .5 - .10 * R * (t > .9) * (1 - abs(u) * .6) * (op > .7))))
                    U.append(((u * .5 + .5), 1 - t))
                    S.append(.45 + .55 * t - .10 * k + r.uniform(-.05, .05))
            V += g
            F += [(o + j * 4 + q, o + j * 4 + q + 1, o + j * 4 + q + 5, o + j * 4 + q + 4) for j in range(3)
                  for q in range(3)]
            o += 16
    return np.array(V), F, np.array(U), np.array(S)

def petalskin(H, W):
    y, x = np.mgrid[0:H, 0:W] / float(H)
    n = tfbm(H, W, 2.2, 41)
    v = np.sin((x * W / H - .5) * 70 * (1.2 - y)) * .5 + .5
    return mixc((.40, .010, .026), (.80, .045, .075), np.clip(
        (1 - y) * .9 + .12 * n + .10 * v, 0, 1)) * (1 - .45 * np.clip((.07 - y) / .07, 0, 1))[..., None], v * .35, .46

def leafcards(K, lay, rect):
    """toothed rose leaves cut out in alpha, two to a sheet"""
    x0, y0, x1, y1 = rect
    H, W = y1 - y0, x1 - x0

    def f(c):
        c.save()
        c.translate(W * .25, H * .98)
        c.rotate(-pi / 2)
        c.scale(H * .95, H * .95)
        mo.rleaf(c, 1., .215)
        c.restore()
        c.save()
        c.translate(W * .75, H * .98)
        c.rotate(-pi / 2)
        c.scale(H * .95, H * .95)
        mo.rleaf(c, 1., .185)
        c.restore()

    def g(c):
        for q, w in ((.25, .215), (.75, .185)):
            c.save()
            c.translate(W * q, H * .98)
            c.rotate(-pi / 2)
            c.scale(H * .95, H * .95)
            n = 9
            up = []
            [
                up.extend([(i / n, -w * np.sin(pi * (i / n)**.8)**.9),
                           (min(1, i / n + .55 / n), -w * np.sin(pi * (i / n)**.8)**.9 * 1.12 - .02 * (0 < i < n))])
                for i in range(n + 1)
            ]
            c.move_to(0, 0)
            [c.line_to(*p) for p in up]
            c.line_to(1, 0)
            [c.line_to(a, -b) for a, b in up[::-1]]
            c.close_path()
            c.fill()
            c.restore()

    vein = drawn(W, H, f, 3)
    al = drawn(W, H, g, 3)
    n = tfbm(H, W, 2., 43)
    y = np.mgrid[0:H, 0:W][0] / float(H)
    col = mixc((.030, .045, .026), (.105, .140, .070), np.clip(.5 + .25 * n, 0, 1))
    col = mixc(col, (.17, .16, .09), (al - vein).clip(0, 1) * .8)
    col = mixc(col, (.22, .030, .035),
               np.clip((.40 - y) / .4 + .15 * n, 0, 1) * .55)
    h = blurs(vein, 1.2) * 1.6
    K.C[lay][y0:y1, x0:x1] = np.clip(col, 0, 1)
    K.M[lay][y0:y1, x0:x1] = np.dstack(
        [np.clip(-np.gradient(h, axis=1), -1, 1) * .5 + .5,
         np.clip(np.gradient(h, axis=0), -1, 1) * .5 + .5, al])
    K.used[lay][y0:y1, x0:x1] = True
    return rect

def leafat(p, d, up, l, w=None, k=0, fold=.25, droop=.25):
    """one leaf; root at p, pointing along d"""
    d = unit(np.asarray(d, float))
    up = np.asarray(up, float)
    up = unit(up - d * (up @ d))
    x = np.cross(up, d)
    w = w or l * .46
    P = []
    U = []
    for t in (0, .5, 1.):
        for u in (-1, 0, 1):
            P.append(np.asarray(p) + d * l * t + x * w * u + up * (fold * w * abs(u) - droop * l * t * t))
            U.append(((k * .5 + .25) + u * .235, 1 - t))
    return np.array(P), [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7)], np.array(U)

class Bouquet:
    """gathers many small meshes into one piece"""
    def __init__(s):
        s.V = []
        s.F = []
        s.U = []
        s.T = []
        s.o = 0

    def add(s, V, F, U, t=1.):
        V = np.asarray(V)
        s.V.append(V)
        s.F += [tuple(i + s.o for i in f) for f in F]
        s.U.append(np.asarray(U))
        s.T.append(
            np.broadcast_to(
                np.asarray(t, float).reshape(-1, 1) if np.ndim(t) < 2 else t,
                (len(V), 1 if np.ndim(t) < 2 else 3)) * np.ones((len(V), 3)))
        s.o += len(V)

    def put(s, K, name, lay, rect, kind, W, tint=(1, 1, 1), two=True, floor=.25, glow=0., **k):
        V = np.vstack(s.V)
        U = np.clip(np.vstack(s.U), .01, .99)
        p = K.add(
            name, (V, s.F, None), (V, s.F, U), lay, rect, kind, W, tint=np.vstack(s.T) * np.asarray(tint), two=two,
            glow=glow, **k)
        p.floor = floor
        return p
