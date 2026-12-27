# her mourning dress: bodice, corset, sleeves, three crimson tiers and the black train with the stave sewn round its hem
from hero_base import *
import motifs as mo
from motifs import brush, at, drawn
import time

L = dict(face=0, torso=1, over=2, silk=3, hair=4, lace=5, gear=6, det=7)
BLACK = np.array([.052, .047, .060])

def gridF(n, m, flip=False):
    i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
    q = np.stack([i, i + 1, i + m + 1, i + m], 1)
    q = q[:, ::-1] if flip else q
    return [tuple(x) for x in q.tolist()]

def gridN(P, closed=False):
    """smooth normals of a grid; the seam of a closed one is joined"""
    Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1) if closed else P
    du = np.gradient(Q, axis=1)
    dv = np.gradient(Q, axis=0)
    n = unit(np.cross(du, dv))
    return n[:, 1:-1] if closed else n

def gp(
        K, name, P, lay, rect, kind, W, u=None, v=None, paint=None, tint=(1, 1, 1), two=False, flip=False, hiP=None,
        closed=False, mir=False, aok=1., glow=0., n_=None):
    """a grid of points as a piece; hiP is a finer version of the same grid. mir adds its reflection on the other side"""
    def pack(P):
        n, m = P.shape[:2]
        uu = np.linspace(0, 1, m) if u is None else np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(u)), u)
        vv = np.linspace(0, 1, n) if v is None else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(v)), v)
        return P.reshape(-1, 3), gridF(n, m, flip), np.stack(np.broadcast_arrays(uu[None, :], vv[:, None]),
                                                             2).reshape(-1, 2)

    lo = pack(P)
    hi = lo if hiP is None else pack(hiP)
    w = W(lo[0]) if callable(W) else W
    p = K.add(name, hi, lo, lay, rect, kind, w, paint=paint, tint=tint, two=two, aok=aok, glow=glow)
    s = -1 if flip else 1
    p.ln0 = (gridN(P, closed) if n_ is None else n_).reshape(-1, 3) * s
    if mir:
        V = mirror(lo[0])
        f = flipF(lo[1])
        h = (mirror(hi[0]), flipF(hi[1]), hi[2])
        w = W(V) if callable(W) else {mirb(b): q
                                      for b, q in W.items()}
        q = K.add(
            name + '_r', h, (V, f, lo[2]), lay, rect, kind, w, paint=None, tint=tint, two=two, aok=aok, glow=glow)
        q.ln0 = mirror(p.ln0)
    return p

def mirb(b):
    return b[:-1] + ('R' if b[-1] == 'L' else 'L') if b[-1] in 'LR' else b

def outward(P, c):
    """does the grid face away from c?"""
    n = gridN(P)
    return ((P - np.asarray(c)) * n).sum() > 0

class Cast:
    def __init__(s, V, F):
        from embreex import rtcore_scene as rs
        from embreex.mesh_construction import TriangleMesh
        s.sc = rs.EmbreeScene()
        TriangleMesh(s.sc, np.asarray(V)[tris(F)].astype(np.float32))

    def __call__(s, o, d):
        o, d = np.broadcast_arrays(np.asarray(o, np.float32), np.asarray(d, np.float32))
        t = s.sc.run(o.reshape(-1, 3).copy(),
                     d.reshape(-1, 3).copy(), query='DISTANCE').reshape(d.shape[:-1])
        return np.where(t > 1, np.nan, t)

AX = -.03

def around(cast, z, th):
    """radius of the body at height z and angle th (0 = front), looking out from its axis"""
    z, th = np.broadcast_arrays(np.asarray(z, float), np.asarray(th, float))
    o = np.stack([0 * z, 0 * z + AX, z], -1)
    d = np.stack([np.sin(th), -np.cos(th), 0 * z], -1)
    r = cast(o, d)
    r = np.where(np.isnan(r), np.nanmedian(r), r)
    return r

def pol(th, r, z):
    th, r, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(r, float), np.asarray(z, float))
    return np.stack([np.sin(th) * r, AX - np.cos(th) * r, z], -1)

TV, TF, _, _ = sub(lambda q: max(ARM[j] for j in q) < .45 and .7 < min(Z[j] for j in q) < 1.36)
TORSO = Cast(TV, TF)

# ================================================================== cloths
def weave(H, W, s=1.):
    y, x = np.mgrid[0:H, 0:W]
    return (np.sin((x + y) * pi / 2 * s) * .5 + np.sin((x - y) * pi / 3 * s) * .4).astype(np.float32)

def fit(a, H, W):
    return np.tile(a, (H // a.shape[0] + 1, W // a.shape[1] + 1))[:H, :W]

def tilefbm(H, W, b, seed, n=1024):
    return np.tile(fbm(n, b, seed), (H // n + 1, W // n + 1))[:H, :W]

def roseweb(H, W, s, ss=2, seed=0):
    """damask of roses and scrolls; s = width of the repeat in pixels"""
    def f(c):
        nx, ny = int(W / s) + 2, int(H / s) + 2
        for j in range(-1, ny):
            for i in range(-1, nx):
                at(c, (i + .5 * (j % 2)) * s, j * s * .86, s * .5, 0, 1, motif)

    def motif(c):
        at(c, 0, -.06, .40, 0, 1, mo.rosehead, seed)
        for k in (-1, 1):
            c.save()
            c.scale(k, 1)
            brush(c, [(.0, .34), (.10, .62), (.40, .80), (.70, .66), (.80, .40)], [.060, .055, .045, .035, .012], 30)
            brush(c, [(.36, -.22), (.60, -.36), (.84, -.22), (.90, .02)], [.045, .05, .035, .012], 24)
            for x, y, a, l in ((.34, .20, .55, .40), (.38, -.34, -.75, .38), (.14, -.44, -1.35, .34),
                               (.44, .80, 1.25, .26), (.74, .62, -.35, .24), (.66, -.36, -1.3, .26), (.86, -.18, .2,
                                                                                                      .18)):
                c.save()
                c.translate(x, y)
                c.rotate(a)
                mo.rleaf(c, l, .40)
                c.restore()
            c.arc(.84, .32, .055, 0, 7)
            c.fill()
            c.arc(.92, .09, .045, 0, 7)
            c.fill()
            c.restore()

    return drawn(W, H, f, ss)

# ================================================================== torso
def torso(K):
    lay = L['torso']
    V, F, u, I = sub(
        lambda q: 1.165 < min(Z[j] for j in q) and max(Z[j] for j in q) < 1.402 and max(ARM[j] for j in q) < .62)
    nb = [set() for _ in V]
    for q in F:
        for a, b in zip(q, q[1:] + q[:1]):
            nb[a].add(b)
            nb[b].add(a)
    nb = [np.array(list(x)) for x in nb]
    N, _ = vnormals(V, F)
    for _ in range(4):
        V = np.array([v * .5 + V[x].mean(0) * .5 for v, x in zip(V, nb)])
    V = V + N * .0055
    N, _ = vnormals(V, F)
    fr = np.array([N[list(q), 1].mean() < .12 for q in F])
    yok = lambda x, back: np.where(
        back, 1.268 + .030 * np.clip(np.abs(x) / .12, 0, 1)**1.5, 1.246 + .026 * np.exp(
            -((np.abs(x) - .062) / .034)**2) - .012 * np.exp(-(x / .018)**2) + .020 * np.clip(
                (np.abs(x) - .09) / .05, 0, 1))
    lace = roseweb(420, 500, 166, 3, 1)
    net = None

    def paint(back):
        def f(c):
            x, z = c.P[..., 0], c.P[..., 2]
            H, W = c.H, c.W
            y = yok(x, back)
            d = z - y
            wv = weave(H, W)
            n = tilefbm(H, W, 1.7, 3)
            col = np.ones((H, W, 3), np.float32) * BLACK * (1 + .10 * wv + .05 * n)[..., None]
            r = np.full((H, W), .82, np.float32)
            h = wv * 2.2e-5 + n * 2.5e-5
            dm = blurs(fit(lace, H, W), .8)
            if not back:  # pin-tucks either side of the buttons
                p = (np.abs(x) - .0085) / .0062
                k = (p > 0) * (p < 8.0) * (d < -.004)
                t = p % 1
                h = h + k * (.0011 * np.clip(t * 1.15, 0, 1)**1.4 * (t < .92))
                col = col * (1 - .35 * k * np.exp(-((t - .96) / .09)**2))[..., None]
                e = np.exp(-((np.abs(x) - .0085) / .0010)**2)
                h = h + (np.abs(x) < .0088) * .0009
                col = col * (1 - .4 * e)[..., None]
            for s0 in ((.078, .012) if not back else (.055, .02)):
                pass
            sx = .080 + .030 * np.clip((1.24 - z) / .08, -.6, 1)**2 if not back else .060 - .018 * np.clip(
                (1.25 - z) / .08, 0, 1)
            e = np.abs(np.abs(x) - sx)
            h = h - .0009 * np.exp(-(e / .0011)**2) + .0004 * np.exp(-(e / .004)**2) * (d < 0)
            col = col * (1 - .3 * np.exp(-(e / .0014)**2) * (d < 0))[..., None]
            # above the heart-shaped edge: black rose lace over bare skin
            m = smooth(-.0004, .0004, d)
            g = c.v * c.H
            yy, xx = np.mgrid[0:H, 0:W]
            hx = np.minimum(
                np.abs(((xx * .18 + yy * .31) % 1) - .5),
                np.minimum(np.abs(((xx * .18 - yy * .31) % 1) - .5),
                           np.abs(((yy * .30) % 1) - .5) * 1.4))
            web = np.clip(np.maximum(dm * 1.1,
                                     smooth(.17, .09, hx) * .62), 0, 1)
            sk = np.array([.80, .70, .685]) * (.75 + .25 * c.ao)[..., None]
            lc = mixc(sk, BLACK * .9, web)
            col = mixc(col, lc, m)
            r = r * (1 - m) + m * (.52 + .3 * web)
            h = h * (1 - m) + m * web * .00022
            pi_ = np.exp(-((d - .0008) / .0026)**2)
            h = h + .0016 * np.sqrt(np.clip(1 - ((d - .0008) / .0030)**2, 0, 1))
            col = mixc(col, np.array([.10, .092, .115]), pi_ * .8)
            r = r * (1 - .55 * pi_)
            sc = np.exp(-(((d - .0065) / .0028)**2))
            q = x * 1.0 / .0105
            b = np.sqrt(np.clip(1 - ((q % 1 - .5) * 2.1)**2 - ((d - .0066) / .0024)**2, 0, 1))
            h = h + .0011 * b
            col = mixc(col, (.62, .62, .68), (b > .08) * .9)
            r = np.where(b > .08, .18, r)
            return dict(col=col * (.62 + .38 * c.ao)[..., None], rough=r, h=h)

        return f

    for back, mask in ((False, fr), (True, ~fr)):
        f = [q for q, k in zip(F, mask) if k]
        ids = np.array(sorted({j for q in f for j in q}))
        mp = {j: n
              for n, j in enumerate(ids)}
        v = V[ids]
        f = [tuple(mp[j] for j in q) for q in f]
        hv, hf = catclark(v, f, n=1)
        sg = -1 if back else 1
        uv = lambda v: np.stack([.5 + sg * v[:, 0] / .37, (1.405 - v[:, 2]) / .25], 1)
        w = {b: a[u][ids]
             for b, a in BW.items() if a[u][ids].max() > .01}
        p = K.add(
            'bodice' + 'FB'[back], (hv, hf, uv(hv)), (v, f, uv(v)), lay,
            (512 if back else 0, 0, 1012 if back else 500, 400), 'cloth', w, paint=paint(back),
            over=(lambda P: P[:, 1]) if back else (lambda P: -P[:, 1]))
        p.ln0 = N[ids]
    # ---- corset
    m = 72
    n = 22
    th = np.linspace(-pi, pi, m * 3 + 1)
    s = np.linspace(0, 1, n * 3 - 2)
    top = 1.186 + .012 * np.exp(-(th / .16)**2) - .016 * np.exp(-((np.abs(th) - .52) / .30)**2) + .006 * np.clip(
        (np.abs(th) - 1.6) / 1.2, 0, 1)
    bot = .957 - .050 * np.exp(-(th / .34)**2) + .012 * np.exp(-(
        (np.abs(th) - 1.35) / .5)**2) - .006 * np.exp(-((np.abs(th) - pi) / .3)**2)
    zz = top[None] * (1 - s[:, None]) + bot[None] * s[:, None]
    r = around(TORSO, np.clip(zz, .925, 1.235), th[None])
    r[:, -1] = r[:, 0]
    r = cv2.GaussianBlur(np.hstack([r[:, :-1]] * 3).astype(np.float32), (0, 0), 2.2)[:, m * 3:m * 6]
    r = np.hstack([r, r[:, :1]])
    r = r * (1 - .10 * np.exp(-((zz - 1.062) / .046)**2)
             ) + .0115 + .0030 * np.exp(-(s[:, None] / .03)**2) + .0024 * np.exp(-((1 - s[:, None]) / .03)**2)
    BN = [.24, .33, .66, .75, 1.12, 1.21, 1.60, 1.69, 2.08, 2.17, 2.54, 2.63, 2.90]
    dam = roseweb(330, 1024, 128, 3, 2)

    def bones(t, w=.0035, R=.105):
        a = np.abs(t)
        return sum(np.sqrt(np.clip(1 - ((a - b) * R / w)**2, 0, 1)) for b in BN)

    P = pol(th[None], r, zz)
    hi = P + (pol(th, 1, 0) - np.array([0, AX, 0]))[None] * (
        bones(th)[None] * .0010 * np.clip(np.minimum(s, 1 - s) / .05, 0, 1)[:, None])[..., None]
    lo = P[::3, ::3]

    def paint(c):
        H, W = c.H, c.W
        t = (c.u - .5) * 2 * pi
        a = np.abs(t)
        v = c.v
        wv = weave(H, W)
        dd = cv2.resize(dam, (W, H))
        n = tilefbm(H, W, 1.8, 5)
        hh = .262
        col = mixc(BLACK * .85, (.185, .155, .195), dd * .85) * (1 + .10 * wv + .05 * n)[..., None]
        r = .62 - .26 * dd
        h = dd * 1.6e-4 + wv * 1.5e-5
        bn = bones(t)
        ch = sum(np.exp(-(((a - b) * .105) / .0040)**4) for b in BN)
        col = mixc(col, (.082, .072, .092),
                   np.clip(ch, 0, 1) * .9)
        r = np.where(ch > .4, .42, r)
        for b in BN:  # two rows of stitches along every bone, and a fan of crimson floss at its ends
            for e in (-.0046, .0046):
                q = np.exp(-(((a - b) * .105 - e) / .00042)**2) * (np.sin(v * hh / .0032 * 2 * pi) > -.35)
                h = h + q * 1.8e-4
                col = mixc(col, (.20, .18, .22), q * .8)
            for v0, sg in ((.115, 1), (.885, -1)):
                dy = (v - v0) * hh * sg
                dx = (a - b) * .105
                an = np.arctan2(dx, np.maximum(dy, 1e-6))
                rr = np.hypot(dx, dy)
                f = sum(np.exp(-((dx - dy * q) / .00062)**2)
                        for q in (-.36, 0, .36)) * (dy > .001) * (dy < .0155) + np.exp(-((rr - .002) / .0012)**2)
                f = np.clip(f, 0, 1)
                col = mixc(col, (.56, .05, .08), f * .95)
                h = h + f * 3.5e-4
                r = np.where(f > .3, .40, r)
        bk = np.clip(1 - np.abs((a - .045) * .115 / .0042), 0, 1)**.5 * (a * .115 < .0095)
        col = mixc(col, (.11, .10, .125), (a * .115 < .0098) * .7)
        h = h + .0012 * bk
        r = np.where(a * .115 < .0098, .38, r)
        col = col * (1 - .7 * np.exp(-(a * .115 / .0008)**2))[..., None]
        for k in range(15):  # eyelets down the back
            vy = (k + .5) / 15
            q = np.hypot((a - (pi - .105)) * .10, (v - vy) * hh)
            g = np.exp(-((q - .0026) / .0009)**2)
            col = mixc(col, (.55, .55, .60), g)
            col = mixc(col, (.01, .008, .012), q < .0017)
            r = np.where(g > .4, .25, r)
            h = h + g * 4e-4
        ed = np.minimum(v, 1 - v) * hh
        bi = smooth(.0066, .0058, ed)
        col = mixc(col, (.105, .095, .118) * (1 + .12 * np.sin(c.u * 2600)[..., None]), bi)
        h = h * (1 - bi) + bi * .0016 * np.sqrt(np.clip(1 - ((ed - .0030) / .0036)**2, 0, 1))
        r = r * (1 - bi) + bi * .34
        col = col * (1 - .55 * np.exp(-((ed - .0069) / .0009)**2))[..., None]
        return dict(col=col * (.55 + .45 * c.ao)[..., None], rough=r, h=h)

    W = lambda V: bodyweights(V, only=('hips', 'spine', 'chest'))
    gp(K, 'corset', lo, lay, (0, 408, 1024, 738), 'silk', W, paint=paint, hiP=hi, closed=True)
    K.corset = (th, s, r, zz)
    surf = lambda t, v, o=0.: pol(
        t,
        np.interp(t, th, [np.interp(v, s, r[:, j]) for j in range(len(th))]) + o,
        np.interp(t, th, top) * (1 - v) + np.interp(t, th, bot) * v)
    K.surf = surf
    # clasps down the front, crossed laces down the back
    for k, v in enumerate(np.linspace(.10, .84, 6)):
        clasp(K, surf(0, v, .0030), f'clasp{k}', W)
    for k in range(14):
        for sg in (-1, 1):
            q = np.linspace(0, 1, 5)
            A = np.array([
                surf((pi - .105 * (1 - 2 * t)) * 1.0 if sg > 0 else -(pi - .105 * (1 - 2 * t)), ((k + .5) + t) / 15,
                     .0030 + .0028 * np.sin(pi * t) * (1 if (k + sg) % 2 else .5)) for t in q
            ])
            A = np.array([[sg * (1 - 2 * t) * .0100, p[1], p[2]] for t, p in zip(q, A)])
            v, f, _ = tube(A, .00155, 5, 1, 1, caps=False, up=(0, 1, 0))
            K.add(
                f'lac{k}{sg}', (v, f, None), (v, f, v[:, :2] * 0 + .5), L['silk'], K.SWR, 'silk', W(v),
                tint=(.60, .05, .08))
    # ---- collar, frill, jabot and brooch
    q = np.linspace(-pi, pi, 49)
    nr = lambda z, r, b=0: np.stack(
        [np.sin(q) * r * .98,
         np.interp(z, [1.33, 1.44], [-.006, -.020]) - np.cos(q) * r * 1.05, z + b * np.cos(q)], 1)
    R = np.array([
        nr(z, r, b) for z, r, b in ((1.350, .0665, -.004), (1.364, .0600, -.002), (1.382, .0570, 0), (1.400, .0560, 0),
                                    (1.418, .0565, 0), (1.430, .0580, .0))
    ][::-1])

    def cpaint(c):
        H, W = c.H, c.W
        wv = weave(H, W)
        d = np.zeros((H, W))
        col = np.ones((H, W, 3)) * BLACK * (1 + .12 * wv)[..., None]
        h = wv * 2e-5
        r = np.full((H, W), .6)
        for y in (.10, .90):
            e = np.exp(-((c.v - y) / .035)**2)
            col = mixc(col, (.14, .125, .155), e * .8)
            h = h + e * .0010
        k = (c.u * 46) % 1
        b = np.sqrt(np.clip(1 - ((k - .5) * 2.2)**2 - ((c.v - .5) / .055)**2, 0, 1))
        g = np.clip(1 - np.abs(np.abs(c.v - .5) - .14) / .02, 0, 1)
        col = mixc(col, (.58, .58, .64), b > .1)
        r = np.where(b > .1, .2, r)
        h = h + b * .0010 + g * .0004
        col = mixc(col, (.16, .145, .175), g)
        return dict(col=col * (.6 + .4 * c.ao)[..., None], rough=r, h=h)

    gp(
        K, 'collar', R, lay, (0, 746, 512, 826), 'silk',
        lambda V: bodyweights(V, only=('chest', 'neck', 'clavL', 'clavR')), paint=cpaint, closed=True)
    rf = ruffle(
        K, 'ruff', lambda t: np.stack([np.sin(t) * .0555, -.0190 - np.cos(t) * .0590, 1.4255 + 0 * t], 1),
        lambda t: np.stack([np.sin(t) * .62, -np.cos(t) * .62, .72 + 0 * t], 1), -pi, pi, .020, 36, .0027, 252,
        lambda V: bodyweights(V, only=('neck', 'chest')), (.88, .86, .86), .9, rows=5, lay=L['silk'], rect=K.SWR,
        kind='silk')
    rf.floor = .62  # plain pleated lawn: lace this small would only flicker
    for k, (z0, w0, ln) in enumerate(
        ((1.352, .030, .055), (1.330, .037, .060), (1.300, .041, .066))):  # three falls of lace at the throat
        n, m = 6, 30
        P = []
        y = lambda x, z: AX - around(TORSO, np.clip(z, .93, 1.335), np.arctan2(x, -(-.12 - AX) + 0 * x)) * np.cos(
            np.arctan2(x, .09 + 0 * x))
        for i in range(n):
            s_ = i / (n - 1)
            x = np.linspace(-1, 1, m)
            wd = w0 * (.45 + .62 * s_**.7)
            f = np.sin(x * 9.5 + k * 1.7) * .0062 * s_**.8 + np.sin(x * 17 + k) * .0020 * s_
            zz_ = z0 - ln * s_ * (1 - .16 * x * x) + .004 * np.cos(x * 9.5 + k * 1.7) * s_
            base = -.0665 - (.012 if k else .004) - .024 * (1.352 - z0) / .05 - .017 * s_ * (1 if k < 1 else 1.0)
            yy = np.minimum(
                base, -.074 - .62 * np.clip(1.335 - zz_, 0, .075)) + .10 * np.abs(x * wd)**1.2 - .0060 * (2 - k) * .6
            P.append(np.stack([x * wd, yy + f, zz_], 1))
        gp(
            K, f'jabot{k}', np.array(P), L['lace'], K.LCR, 'lace', lambda V: bodyweights(V, only=('chest', 'neck')),
            u=np.linspace(.12 + k * .21, .12 + k * .21 + .36, m), v=np.linspace(0, 1,
                                                                                n), tint=(.86, .84, .83), two=True)
    brooch(K, np.array([0, -.0815, 1.3575]), lambda V: bodyweights(V, only=('chest', 'neck')))
    yb = lambda z: V[(np.abs(V[:, 2] - z) < .012) & (np.abs(V[:, 0]) < .018), 1].min()
    for i, z in enumerate((1.196, 1.211, 1.226)):
        button(K, (0, yb(z) - .0012, z), .0056, f'fb{i}', lambda V: bodyweights(V))

# ------------------------------------------------------------------ small metal and stone things
def dome(c, ax, r, h, m=10, k=3, sq=1.):
    x, y, d = frame(ax, (0, 0, 1))
    t = np.linspace(0, pi / 2, k + 1)[::-1]
    R = [ring(np.asarray(c) + d * h * np.cos(a), x * r * np.sin(a),
              y * r * np.sin(a) * sq, m) for a in t[:-1]] + [np.repeat((np.asarray(c) + d * h)[None], m, 0)]
    V, F, UV = grid(np.array(R), True, 1, 1, flip=True)
    n = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
    F = flipF(F) if n @ (V[F[0][0]] - np.asarray(c) + d * .0) < 0 else F
    q = np.stack([(V - np.asarray(c)) @ x, (V - np.asarray(c)) @ y], 1) / r * .5 + .5
    return V, F, q

def orient(V, F, c):
    n, t = vnormals(V, F)
    return flipF(F) if (n * (V - np.asarray(c))).sum() < 0 else F

def metal(K, name, V, F, W, uv=None, tint=(.74, .74, .80), kind='metal', s=.06, off=(0, 0), glow=0.):
    uv = np.stack([V[:, 0] / s + .5 + off[0], V[:, 2] / s + .5 + off[1]], 1) % 1. if uv is None else uv
    return K.add(
        name, (V, F, None), (V, F, np.clip(uv, .02, .98)), L['gear'], K.MTR, kind,
        W(V) if callable(W) else W, tint=tint, glow=glow)

def button(K, c, r, name, W, ax=(0, -1, .12)):
    V, F, uv = dome(c, ax, r, r * .62, 10, 3)
    metal(K, name, V, F, W, uv * .12 + .05, (.30, .29, .34))

def clasp(K, c, name, W):
    for s in (-1, 1):  # two scrolled plates and the stud that joins them
        P = [(s * .0015, 0, 0), (s * .0065, -.0006, .0002), (s * .0118, -.0004, .0026), (s * .0150, 0, .0052),
             (s * .0168, .0004, .0026), (s * .0142, .0002, .0006)]
        V, F, _ = tube(np.array(P) + c, [.0026, .0024, .0020, .0017, .0014, .0010], 6, 1, 1, flat=.62, up=(0, 1, 0))
        metal(K, name + 'a%d' % s, V, orient(V, F, V.mean(0)), W)
        V, F, _ = tube(
            np.array(P) * (1, 1, -1) + c, [.0026, .0024, .0020, .0017, .0014, .0010], 6, 1, 1, flat=.62, up=(0, 1, 0))
        metal(K, name + 'b%d' % s, V, orient(V, F, V.mean(0)), W)
    V, F, uv = dome(c + (0, -.0006, 0), (0, -1, 0), .0044, .0032, 10, 3)
    metal(K, name + 's', V, F, W, uv * .12 + .05, (.85, .85, .92))

def brooch(K, c, W):
    V, F, uv = dome(c, (0, -1, .18), .0118, .0068, 20, 5, 1.28)
    metal(K, 'gem', V, F, W, uv * .1 + .86, (.62, .012, .035), 'porcelain', glow=.10)
    x, y, d = frame((0, -1, .18), (0, 0, 1))
    P = ring(c, x * .0132, y * .0168, 24)
    V, F, _ = tube(np.vstack([P, P[:1]]), .0021, 7, 1, 1, up=(0, 1, 0), caps=False)
    metal(K, 'gemr', V, F, W)
    for i in range(12):
        a = i * pi / 6
        p = c + x * .0166 * np.cos(a) + y * .0205 * np.sin(a)
        V, F, uv = dome(p, (0, -1, .18), .0025, .0022, 7, 2)
        metal(K, f'gemp{i}', V, F, W, uv * .12 + .05, (.92, .90, .90), 'porcelain')

def ruffle(
        K, name, edge, dirn, a, b, h, k, amp, m, W, tint, rep, rows=4, phase=0., mir=False, droop=0., lay=None,
        rect=None, kind='lace', seed=1):
    """gathered lace sewn to an edge: folds open towards the free side"""
    t = np.linspace(a, b, m)
    E = edge(t)
    D = dirn(t)
    D = unit(D)
    T = unit(np.gradient(E, axis=0))
    N = unit(np.cross(T, D))
    r = np.random.default_rng(seed)
    j = np.interp(np.linspace(0, 1, m), np.linspace(0, 1,
                                                    int(k) + 3), r.uniform(-1, 1,
                                                                           int(k) + 3))
    ph = 2 * pi * k * (t - a) / (b - a) + phase + j * .9
    P = []
    for i in range(rows):
        s = i / (rows - 1)
        w = s**.75
        P.append(
            E + D * (h * s)[..., None] if np.ndim(h) else E + D * h * s * (1 - .05 * np.cos(ph)[:, None] * w) + N *
            (np.sin(ph) * amp * w)[:, None] + T * (np.sin(2 * ph) * amp * .32 * w)[:, None] +
            np.array([0, 0, -droop * s * s]))
    P = np.array(P)
    return gp(
        K, name, P, L['lace'] if lay is None else lay, K.LCR if rect is None else rect, kind, W,
        u=np.linspace(0, rep, m), v=np.linspace(0, 1, rows), tint=tint, two=True, mir=mir)

# ================================================================== lace
def lacetex(K):
    """one repeating strip: beading, net with rose sprays, scalloped edge with picots"""
    x0, y0, x1, y1 = K.LCR = (0, 0, 1024, 230)
    W, H = x1 - x0, y1 - y0
    S = 256

    def one(c):
        for i in range(-1, 5):
            c.save()
            c.translate(i * S, 0)
            for k in (0, 1):  # scallops
                cx = (k + .5) * S / 2
                c.set_line_width(3.2)
                c.arc(cx, 158, 58, .10, pi - .10)
                c.stroke()
                c.set_line_width(2.)
                c.arc(cx, 158, 50, .12, pi - .12)
                c.stroke()
                for a in np.linspace(.10, pi - .10, 11):
                    c.arc(cx + np.cos(a) * 64.5, 158 + np.sin(a) * 64.5, 3.1, 0, 7)
                    c.fill()
                for a in np.linspace(.30, pi - .30, 7):
                    c.set_line_width(1.8)
                    c.arc(cx + np.cos(a) * 41, 158 + np.sin(a) * 41, 5.4, 0, 7)
                    c.stroke()
                at(c, cx, 164, 19, 0, 1, mo.rosehead, k)
                for a in (-2.55, -.6):
                    at(c, cx + np.cos(a) * 18, 164 + np.sin(a) * 18, 25, a, 1, mo.rleaf, 1., .30)
            at(c, S / 2, 92, 25, 0, 1, mo.rosehead, 3)
            for f in (-1, 1):
                c.save()
                c.translate(S / 2, 92)
                c.scale(f, 1)
                for a, l in ((-2.15 + pi, 30), (.35, 34), (1.05, 26)):
                    c.save()
                    c.rotate(a if a < 2 else a)
                    c.translate(23, 0)
                    c.scale(l, l)
                    mo.rleaf(c, 1., .32)
                    c.restore()
                brush(c, [(20, 14), (46, 28), (72, 14), (86, -10), (78, -26), (66, -20)], [4, 4, 3.4, 3, 2.4, 2], 40)
                brush(c, [(46, 28), (60, 40), (82, 42)], [3, 2.6, 1.4], 20)
                at(c, 96, 34, 11, 0, 1, mo.rosehead, 5)
                at(c, 104, -18, 9, 0, 1, mo.rosehead, 6)
                at(c, 88, -14, 15, -.5, 1, mo.rleaf, 1., .32)
                at(c, 86, 40, 15, .9, 1, mo.rleaf, 1., .32)
                c.restore()
            c.restore()
        for y, w in ((6, 5), (16, 2.2), (38, 2.2), (46, 4)):
            c.set_line_width(w)
            c.move_to(-9, y)
            c.line_to(W + 9, y)
            c.stroke()
        for i in range(-1, 65):
            c.set_line_width(2.)
            c.save()
            c.translate(i * 16 + 8, 27)
            c.scale(.62, 1)
            c.arc(0, 0, 8.6, 0, 7)
            c.restore()
            c.stroke()

    m = drawn(W, H, one, 3)
    yy, xx = np.mgrid[0:H * 3, 0:W * 3] / 3.
    q = 8.
    u = xx / q
    v = yy / (q * .866)
    a = np.minimum(np.abs((u + v * .5) % 1 - .5), np.minimum(np.abs((u - v * .5) % 1 - .5), np.abs(v % 1 - .5)))
    net = smooth(.115, .075, a)
    k = S / 2
    low = 158 + np.sqrt(np.maximum(0, 55.**2 - ((xx % k) - k / 2)**2)) - 2
    net = net * (yy < low) * (yy > 46) * .96
    net = cv2.resize(net.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    A = np.clip(np.maximum(m, net * .92), 0, 1)
    K.LA = A
    K.C[L['lace']][y0:y1, x0:x1] = (.95 + .05 * m)[..., None] * np.array([1, .99, .97])
    h = blurs(m, 1.1) * 1.6
    nx = np.clip(-np.gradient(h, axis=1), -1, 1) * .5 + .5
    ny = np.clip(np.gradient(h, axis=0), -1, 1) * .5 + .5
    K.M[L['lace']][y0:y1, x0:x1] = np.dstack([nx, ny, np.clip(A * 1.12, 0, 1)])
    K.used[L['lace']][y0:y1, x0:x1] = True

def swatches(K):
    """plain satin for cords and knots, engraved silver for small metal"""
    K.BOWR = (0, 840, 768, 972)
    K.TLR = (776, 712, 976, 1016)
    K.SWR = (1000, 1000, 1020, 1020)
    K.C[L['silk']][980:1024, 980:1024] = .95
    K.M[L['silk']][980:1024, 980:1024] = (.5, .5, .36)
    K.used[L['silk']][980:1024, 980:1024] = True
    x0, y0, x1, y1 = K.MTR = (560, 560, 880, 880)
    S = 320

    def f(c):
        for i in range(-1, 3):
            for j in range(-1, 3):
                c.save()
                c.translate(i * 160 + 80 * (j % 2), j * 140)
                c.scale(80, 80)
                at(c, 0, 0, .34, 0, 1, mo.rosehead, 1)
                for k in (-1, 1):
                    c.save()
                    c.scale(k, 1)
                    scroll(c, .92, .05, -.6, .26, 1.4, .24, .06)
                    scroll(c, .62, .72, .7, .22, 1.4, .24, .06, -1)
                    brush(c, [(.3, .2), (.5, .55), (.36, .95)], [.08, .06, .03], 20)
                    c.restore()
                c.restore()

    m = drawn(S, S, f, 2)
    n = fbm(S, 1.4, 9)
    g = norm01(fbm(S, 2.4, 10))
    h = bevel(m, 5) * 1.3 + n * .12
    nm = normal(h, .8)
    col = mixc((.52, .52, .56), (.92, .92, .95), np.clip(m * .7 + g * .4, 0, 1))
    col = col * (1 - .45 * np.clip(blurs(m, 3) - m, 0, 1))[..., None]
    K.C[6][y0:y1, x0:x1] = col
    K.M[6][y0:y1, x0:x1] = np.dstack([nm, .26 + .22 * (1 - m) + .08 * g])
    K.used[6][y0:y1, x0:x1] = True

# ================================================================== sleeves
def sleeves(K):
    lay = L['torso']
    a, b, c = B['armL'][0], B['foreL'][0], B['handL'][0]
    d = b - a
    ln = np.linalg.norm(d)
    dd = d / ln
    x, y, _ = frame(d, (0, 1, 0))
    n, m = 54, 200
    ph = np.linspace(0, 2 * pi, m, endpoint=False)
    up = np.array([0, 0, 1.])
    cen = lambda t: a + d * t + up * .024 * np.exp(-((t - .12) / .22)**2)
    T0, T1 = -.20, .70
    ts = T0 + (T1 - T0) * np.linspace(0, 1, n)
    Rm = lambda t: .077 * np.clip(1 - ((t - .235) / .50)**2, .0, 1)**.55
    f = Field((-.02, -.20, .95), (.40, .18, 1.48), .010)
    for t in np.linspace(-.13, .62, 13):
        f.join(np.linalg.norm(f.G - cen(t), axis=1) - Rm(t) * .985, .012)
    f.cone(a - dd * .03, b, .045, .036, .01)
    r = np.array([max(Rm(t), .040 if t > .3 else .052) for t in ts])
    r[0] = .056
    r[-1] = .0415
    fold = np.array([.0045 + .0085 * np.exp(-((t - T0) / .13)**2) + .010 * np.exp(-((t - T1) / .13)**2) for t in ts])
    rg = np.random.default_rng(2)
    jit = np.cumsum(rg.normal(0, .10, m))
    jit -= np.linspace(0, jit[-1], m)
    fr = np.sin(17 * ph + jit)
    X = np.stack([
        cen(t) + np.outer(np.cos(ph) * (R + .004 + q * fr * (.35 if 0 < i < n - 1 else .22)), x) +
        np.outer(np.sin(ph) * (R + .004 + q * fr * (.35 if 0 < i < n - 1 else .22)), y)
        for i, (t, R, q) in enumerate(zip(ts, r, fold))
    ])
    # the pattern: a wide flat panel gathered into the armhole and the band
    per = 2 * pi * .082 * 1.06
    S_ = np.concatenate(
        [[0],
         np.cumsum(np.linalg.norm(np.diff(np.stack([cen(t) + x * R for t, R in zip(ts, r)]), axis=0), axis=1))]) * 1.08
    E = sheet(n, m, True, 2e-8, 6e-7, 1.4e-5)
    I = np.arange(n * m).reshape(n, m)
    lh = per / m
    lv = np.diff(S_)
    E2 = []
    for q, l, cc in E:
        i0, j0, i1, j1 = q[:, 0] // m, q[:, 0] % m, q[:, 1] // m, q[:, 1] % m
        dj = np.minimum((j1 - j0) % m, (j0 - j1) % m)
        E2.append((q, np.hypot(dj * lh, S_[i1] - S_[i0]), cc))
    w = np.ones(n * m)
    w[:m] = 0
    w[-m:] = 0
    Y = drape(
        X.reshape(-1, 3), E2, w, f, skin=.003, fric=.35, self_r=.0022, grav=(.0, 0, -3.0), frames=110, sub=16,
        damp=.990).reshape(n, m, 3)
    K.sleeve = Y
    k0 = Y[0]
    ce = k0.mean(0)
    inner = ce + dd * .012 - np.array([.030, 0, .012]) + (k0 - ce) * .42
    Y = np.concatenate([inner[None], Y])
    n += 1
    Y = np.concatenate([Y, Y[:, :1]], 1)
    lo = Y[np.concatenate([[0], np.round(np.linspace(1, n - 1,
                                                     18)).astype(int)])][:,
                                                                         np.round(np.linspace(0, m, 57)).astype(int)]
    dam = roseweb(256, 506, 101.2, 3, 4)

    def paint(q):
        H, W = q.H, q.W
        wv = weave(H, W)
        dd = cv2.resize(dam, (W, H))
        n_ = tilefbm(H, W, 1.7, 8)
        col = mixc(BLACK, (.098, .084, .108), dd * .75) * (1 + .10 * wv + .06 * n_)[..., None]
        e = np.clip((q.v - .955) / .012, 0, 1)
        st = (np.sin(q.u * W * .7) > 0) * np.exp(-((q.v - .945) / .006)**2)
        return dict(
            col=mixc(col, (.14, .125, .155), e * .9) * (.42 + .58 * q.ao**1.3)[..., None],
            rough=.70 - .24 * dd - .2 * e, h=wv * 2.4e-5 + dd * 1.0e-4 + n_ * 2e-5 + st * 2e-4)

    W = lambda S: lambda V: bodyweights(V, k=8, only=('clav' + S, 'arm' + S, 'fore' + S, 'chest'))
    out = outward(lo, cen(.25))
    p = gp(K, 'puffL', lo, lay, (520, 746, 1020, 1016), 'cloth', W('L'), paint=paint, hiP=Y, flip=not out)
    V = mirror(p.lo[0])
    q = K.add(
        'puffR', (mirror(p.hi[0]), flipF(p.hi[1]), p.hi[2]), (V, flipF(p.lo[1]), p.lo[2]), lay, p.rect, 'cloth',
        W('R')(V))
    q.ln0 = mirror(p.ln0)
    # satin band with jet beads, then two falls of lace over the elbow
    R = []
    for t, r_ in ((.672, .0420), (.690, .0438), (.722, .0440), (.740, .0420)):
        R.append(cen(t) + np.outer(np.cos(ph[::10]), x) * r_ + np.outer(np.sin(ph[::10]), y) * r_)
    R = np.array(R)
    R = np.concatenate([R, R[:, :1]], 1)
    gp(
        K, 'bandL', R, lay, (0, 834, 512, 870), 'silk', W('L'), paint=lambda c: dict(
            col=mixc(
                np.ones((c.H, c.W, 3)) * (.11, .098, .122), (.60, .60, .66),
                np.sqrt(np.clip(1 - (((c.u * 30) % 1 - .5) * 2.3)**2 - ((c.v - .5) / .24)**2, 0, 1)) > .1), rough=np.
            where(np.sqrt(np.clip(1 - (((c.u * 30) % 1 - .5) * 2.3)**2 -
                                  ((c.v - .5) / .24)**2, 0, 1)) > .1, .2, .36), h=.0014 * np.sqrt(
                                      np.clip(1 - (((c.u * 30) % 1 - .5) * 2.3)**2 - ((c.v - .5) / .24)**2, 0, 1))),
        flip=not outward(R, cen(.70)), closed=True)
    V = K.P[-1]
    q = K.add(
        'bandR', (mirror(V.hi[0]), flipF(V.hi[1]), V.hi[2]), (mirror(V.lo[0]), flipF(V.lo[1]), V.lo[2]), lay, V.rect,
        'silk',
        W('R')(mirror(V.lo[0])))
    q.ln0 = mirror(V.ln0)
    fa = lambda S: lambda V: bodyweights(V, k=8, only=('arm' + S, 'fore' + S))
    for i, (t0, h, k, amp, sp) in enumerate(((.735, .100, 13, .0125, .60), (.725, .070, 14, .0100, .80))):
        for S, s in (('L', 1), ('R', -1)):
            e = lambda t: (cen(t0) + np.outer(np.cos(t), x) * .0415 + np.outer(np.sin(t), y) * .0415) * (s, 1, 1)
            D = lambda t: (np.outer(np.cos(t), x) * sp + np.outer(np.sin(t), y) * sp + dd * .95 - up * .12) * (s, 1, 1)
            ruffle(
                K, f'flounce{S}{i}', e, D, 0, 2 * pi, h, k, amp, 96, fa(S), (.88, .86, .85), 2., rows=5, phase=i * 1.3,
                droop=.012, seed=3 + i)
    d2 = c - b
    x2, y2, _ = frame(d2, (0, 0, 1))
    for S, s in (('L', 1), ('R', -1)):
        for i, (t0, h, sg) in enumerate(((.93, .034, 1), (.925, .018, -1))):
            e = lambda t: (b + d2 * t0 + np.outer(np.cos(t), x2) * .0222 + np.outer(np.sin(t), y2) * .0222) * (s, 1, 1)
            D = lambda t: (np.outer(np.cos(t), x2) * .72 + np.outer(np.sin(t), y2) * .72 + unit(d2) * sg * .8) * (
                s, 1, 1)
            ruffle(
                K, f'cuff{S}{i}', e, D, 0, 2 * pi, h, 9, .0052, 56,
                lambda V, S=S, t0=t0: {'fore' + S: np.full(len(V), .55), 'hand' + S: np.full(len(V), .45)},
                (.88, .86, .85), 1., rows=4, seed=7 + i)

# ================================================================== skirts
NC = 10
ZW = 1.035
SA0, SA1 = .20, .335

def hemz(a, front, back):
    return lerp(front, back, smooth(.18, .92, np.abs(a) / pi))

WR = None

def bell(v, a, A0, A1, bust=0.):
    """radius of the skirt at depth v (0 waist, 1 hem) and angle a"""
    global WR
    if WR is None:
        t = np.linspace(-pi, pi, 181)
        r = around(TORSO, ZW, t)[:-1]
        r = cv2.GaussianBlur(np.concatenate([r] * 3)[None].astype(np.float32), (0, 0), 6)[0][180:361]
        WR = (t, r)
    k = smooth(.1, .95, np.abs(a) / pi)
    return np.interp(a, *WR) * .95 + .014 + lerp(A0, A1, k) * (
        1 - (1 - np.clip(v, 0, 1))**1.75) + bust * np.exp(-((v - .15) / .13)**2) * smooth(.55, .95,
                                                                                          np.abs(a) / pi)

def chainpos(i, k):
    a = -pi + 2 * pi * (i + .5) / NC
    v = (.04, .38, .72, 1.05)[k]
    r = float(bell(min(v, 1.), np.array([a]), .20, .33, .05)[0])
    h = float(hemz(np.array([a]), .47, .16)[0])
    return np.array([np.sin(a) * r, AX - np.cos(a) * r, ZW + (h - ZW) * v])

for i in range(NC):
    for k in range(3):
        bone(f'sk{i}_{k}', chainpos(i, k), 'hips' if k == 0 else f'sk{i}_{k-1}')

def skirtw(V):
    a = np.arctan2(V[:, 0], -(V[:, 1] - AX))
    u = ((a + pi) / (2 * pi) * NC - .5) % NC
    i0 = np.floor(u).astype(int) % NC
    i1 = (i0 + 1) % NC
    f = smooth(0, 1, u - np.floor(u))
    H = hemz(a, .47, .16)
    v = np.clip((V[:, 2] - ZW) / (H - ZW), 0, 1.1)
    kn = np.array([.0, .16, .50, .86])
    wk = np.zeros((len(V), 4))
    for j in range(4):
        if j < 3:
            m = (v > kn[j]) & (v <= kn[j + 1])
            t = (v[m] - kn[j]) / (kn[j + 1] - kn[j])
            wk[m, j] = 1 - t
            wk[m, j + 1] = t
        else:
            wk[v > kn[3], 3] = 1
    wk[v <= 0, 0] = 1
    o = {'hips': wk[:, 0]}
    for i in range(NC):
        for k in range(3):
            w = wk[:, k + 1] * (np.where(i0 == i, 1 - f, 0) + np.where(i1 == i, f, 0))
            if w.max() > .005:
                o[f'sk{i}_{k}'] = w
    return o

def bellfield(A0, A1, bust, front, back, shrink, h=.014, env=None):
    f = Field((-.66, -.62, -.02), (.66, .70, 1.10), h)
    x, y, z = f.G[:, 0], f.G[:, 1] - AX, f.G[:, 2]
    a = np.arctan2(x, -y)
    r = np.hypot(x, y)
    H = hemz(a, front, back)
    v = np.clip((ZW - z) / (ZW - H), 0, 1.25)
    R = bell(np.minimum(v, 1.), a, A0, A1, bust) - shrink
    e = .01
    R2 = bell(np.minimum(v + e, 1.), a, A0, A1, bust) - shrink
    Rv = None if env is None else env(a, z)
    R, R2 = (R, R2) if env is None else (np.maximum(R, Rv), np.maximum(R, Rv) + (R2 - R))
    sl = (R2 - R) / (e * (ZW - H))
    f.d = ((r - R) / np.sqrt(1 + sl * sl)).astype(np.float32)
    return f

def tier(
    a0, a1, n, m, v0, front, back, A0, A1, bust, full, folds, amp, seed, shrink=.012, closed=True, jag=None, frames=110,
    skin=.004, selfr=.004, be=1.6e-5, grav=-6., v0full=None, off=0., wind=None, fric=.3, st=1.75, env=None, tuck=0.,
    far=((4, 2e-5), (8, 6e-5))):
    """a ring of cloth, wider than what it hangs on, left to fall"""
    a = np.linspace(a0, a1, m, endpoint=not closed)
    s = np.linspace(0, 1, n)
    H = hemz(a, front, back) + (0 if jag is None else jag(a))
    rg = np.random.default_rng(seed)
    q = int(folds) + 5
    ja = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, q), rg.uniform(-1, 1, q))
    if closed:
        ja = ja * np.clip(np.minimum(np.arange(m), m - np.arange(m)) / (m / 16), 0, 1)
    ph = folds * (a - a0) / (a1 - a0) * 2 * pi + ja * 1.15
    ph = np.where(True, ph, ph)
    P = []
    B_ = []
    for t in s:
        v = v0 + (1 - v0) * t
        vv = v * (ZW - H) / (ZW - hemz(a, front, back))
        r = bell(np.minimum(v, 1), a, A0, A1, bust) + off
        w = amp * (.22 + t**.8) if v0 == 0 else amp * (.35 + .9 * t**.6)
        B_.append(np.stack([np.sin(a) * r, AX - np.cos(a) * r, ZW + (H - ZW) * v], 1))
        r2 = r + w * (np.sin(ph) * .9 + .35 * np.sin(2.3 * ph + 1) + .5)
        P.append(np.stack([np.sin(a) * r2, AX - np.cos(a) * r2, ZW + (H - ZW) * v], 1))
    P, B_ = np.array(P), np.array(B_)
    I = np.arange(n * m).reshape(n, m)
    E = sheet(n, m, closed, 2e-8, 8e-7, be, far)
    nx = np.roll(B_, -1, 1) if closed else np.concatenate([B_[:, 1:], 2 * B_[:, -1:] - B_[:, -2:-1]], 1)
    lh = np.linalg.norm(nx - B_, axis=2)
    fu = np.interp(s, np.linspace(0, 1, len(full)), full)[:, None]
    lh = lh * fu
    dv = np.linalg.norm(np.diff(B_, axis=0), axis=2)
    cs = np.concatenate([np.zeros((1, m)), np.cumsum(dv, 0)])
    ch = np.concatenate([np.zeros((n, 1)), np.cumsum(lh, 1)], 1)
    X_ = ch[:, :m]
    E2 = []
    for e, l, c in E:
        i0, j0, i1, j1 = e[:, 0] // m, e[:, 0] % m, e[:, 1] // m, e[:, 1] % m
        dj = (j1 - j0)
        wr = np.abs(dj) > m / 2
        dj = np.where(wr, dj - np.sign(dj) * m, dj)
        k = (i0 + i1) // 2
        w_ = np.abs(dj) * lh[k, np.minimum(j0, j1)]
        E2.append((e, np.hypot(w_, cs[i1, j0] - cs[i0, j0]), c))
    w = np.ones(n * m)
    w[:m] = 0
    f = bellfield(A0, A1, bust, front, back, shrink, env=env)
    Y = drape(
        P.reshape(-1, 3), E2, w, f, skin=skin, fric=fric, self_r=selfr, grav=(0, 0, grav), frames=frames, sub=14,
        damp=.992, wind=wind).reshape(n, m, 3)
    return Y, a, H

def pickcols(a, density, k):
    d = density(a)
    c = np.concatenate([[0], np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(a))])
    return np.unique(np.round(np.interp(np.linspace(0, c[-1], k), c, np.arange(len(a)))).astype(int))

def skirts(K):
    si, ov = L['silk'], L['over']
    t0 = time.time()

    # crimson silk, watered, darkening to the hem like something dipped in ink
    def crim(seed, dip):
        dam = roseweb(232, 1024, 170, 2, seed)

        def f(c):
            H, W = c.H, c.W
            dd = cv2.resize(dam, (W, H))
            n = tilefbm(H, W, 2., seed)
            x = c.u * W
            y = c.v * H
            mo_ = np.sin(y * .55 + 4 * tilefbm(H, W, 3., seed + 3) + x * .012) * .5 + .5
            col = mixc((.36, .012, .030), (.66, .030, .058), np.clip(.35 + .35 * mo_ + .12 * n, 0, 1))
            col = mixc(col, (.80, .075, .10), dd * .30)
            col = mixc(col, (.085, .006, .020),
                       smooth(dip, 1.02, c.v + .05 * n) * .86)
            col = mixc(col, (.10, .006, .018),
                       np.exp(-((c.v - .90) / .006)**2) * .8)
            st = np.exp(-((c.v - .895) / .004)**2) * (np.sin(x * 1.4) > 0)
            return dict(
                col=col * (.36 + .64 * c.ao**1.25)[..., None], rough=.56 + .10 * mo_ - .14 * dd,
                h=mo_ * 2.0e-5 + dd * 7e-5 + st * 1.5e-4)

        return f

    w = lambda V: skirtw(V)
    fd = lambda a: 1 + 2.2 * np.exp(-(a / 1.05)**6)
    REP = 2
    T = (
        (.545, .40, .10, .20, .02, 0., (1.15, 1.35), 18, .012, 5, -.016, None),  # black petticoat under everything
        (.455, .27, .185, .285, .03, .52, (1.28, 1.48), 27, .014, 3, .0, (0, 464, 1024, 692)),
        (.565, .40, .165, .255, .03, .42, (1.26, 1.45), 24, .014, 4, .012, (0, 232, 1024, 460)),
        (.700, .55, .135, .215, .03, 0., (1.10, 1.38), 21, .014, 6, .016, (0, 0, 1024, 228)))
    ALL = []
    for i, (fr, bk, A0, A1, bu, v0, full, fo, am, sd, off, rect) in enumerate(T):
        n, m = (22, 320) if v0 else (30, 320)
        Y, a, H = tier(
            -pi, pi, n, m, v0, fr, bk, A0, A1, bu, full, fo, am, sd, shrink=.012 - off, off=off, frames=70, selfr=.0035)
        ra = np.hypot(Y[..., 0], Y[..., 1] - AX)
        an = np.arctan2(Y[..., 0], -(Y[..., 1] - AX))
        k = 1 - .17 * smooth(.62, 1.15, np.abs(an)) * np.clip((ZW - Y[..., 2]) / .12, 0, 1)
        Y = np.stack([Y[..., 0] * k, (Y[..., 1] - AX) * k + AX, Y[..., 2]], -1)
        ALL.append(Y.reshape(-1, 3))
        Y = np.concatenate([Y, Y[:, :1]], 1)
        a = np.append(a, pi)
        cc = pickcols(a, fd, 118 if i else 84)
        rr = np.round(np.linspace(0, n - 1, (6 if v0 else 9) if i else 7)).astype(int)
        lo = Y[rr][:, cc]
        N = gridN(Y, True)[rr][:, cc]
        u = (a[cc] + pi) / (2 * pi) * REP * 2
        u = np.abs((u + 1) % 2 - 1)  # mirrored repeats
        fl = not outward(lo, (0, AX, .7))
        if i == 0:
            K.PET = (0, 700, 768, 830)
            p = gp(
                K, 'petti', lo, si, K.PET, 'cloth', w, u=u, paint=lambda c: dict(
                    col=np.array([.045, .036, .050]) * (.4 + .6 * c.ao)[..., None] *
                    (1 + .25 * np.sin(c.v * c.H * .9) * (c.v < .8))[..., None], rough=.8, h=weave(c.H, c.W) * 2e-5),
                two=True, flip=fl, closed=True, n_=N)
        else:
            p = gp(
                K, f'tier{i}', lo, si, rect, 'silk', w, u=u, paint=crim(20 + i, .62 if i < 3 else .70), two=True,
                flip=fl, closed=True, n_=N)
        # black lace along each hem
        e = Y[-1][cc]
        d = unit(Y[-1] - Y[-2])[cc]
        h = .034 if i else .030
        tr = np.stack([e - d * .010, e + d * h * .45, e + d * h])
        ln = np.stack([N[-1]] * 3)
        gp(
            K, f'tier{i}lace', tr, L['lace'], K.LCR, 'lace', w, u=np.interp(
                np.linspace(0, 1, len(cc)), np.linspace(0, 1, len(cc)), (a[cc] + pi) / (2 * pi) * 6),
            v=np.array([.12, .55, 1.]), tint=(.105, .088, .105), two=True, flip=fl, n_=ln)
    print('tiers', round(time.time() - t0, 1))
    # the train: black velvet, open in front, dagged hem
    Q = np.vstack(ALL)
    na, nz = 90, 60
    qa = ((np.arctan2(Q[:, 0], -(Q[:, 1] - AX)) + pi) / (2 * pi) * na).astype(int) % na
    qz = np.clip((Q[:, 2] / 1.06 * nz).astype(int), 0, nz - 1)
    M = np.zeros((na, nz), np.float32)
    np.maximum.at(M, (qa, qz), np.hypot(Q[:, 0], Q[:, 1] - AX))
    M = np.concatenate([M] * 3)
    M = cv2.dilate(M, np.ones((5, 3)))
    M = cv2.GaussianBlur(M, (0, 0), 1.6)[na:2 * na + 1]
    from scipy.ndimage import map_coordinates
    env = lambda a, z: map_coordinates(
        M, [np.clip((a + pi) / (2 * pi) * na - .5, 0, na - 1),
            np.clip(z / 1.06 * nz - .5, 0, nz - 1)], order=1) + .010
    A = .70
    jag = lambda a: -.030 + .052 * np.abs(np.sin(a * 9.0 + .35))**.62
    n, m = 56, 330
    Y, a, H = tier(
        A, 2 * pi - A, n, m, 0., .62, .095, SA0, SA1, .060, (1.05, 1.16, 1.24, 1.32), 12.5, .030, 2, shrink=-.018,
        off=.034, closed=False, jag=lambda a: jag(a), frames=130, selfr=.006, be=8e-6, grav=-6.5, env=env,
        far=((3, 1.2e-5), (6, 3e-5), (10, 8e-5)))
    K.train = (Y, a)
    print('train', round(time.time() - t0, 1))
    cc = np.unique(np.round(np.linspace(0, m - 1, 176)).astype(int))
    rr = np.round((n - 1) * np.linspace(0, 1, 30)**.94).astype(int)
    lo = Y[rr][:, cc]
    N = gridN(Y)[rr][:, cc]
    s = (a - A) / (2 * pi - 2 * A)
    u = 1 - np.abs(2 * s - 1)
    fl = not outward(lo, (0, AX, .6))
    WM = 1.62
    HM = .90
    emb = embroidery(1024, 760, WM, HM)

    def velvet(c):
        H_, W_ = c.H, c.W
        f = lambda im: cv2.resize(im, (W_, H_), interpolation=cv2.INTER_AREA)
        sil, pea, cri, dam = [f(e) for e in emb]
        n = tilefbm(H_, W_, 1.9, 31)
        n2 = tilefbm(H_, W_, .9, 32)
        col = np.ones((H_, W_, 3), np.float32) * np.array([.040, .035, .048]) * (1 + .10 * n + .10 * n2)[..., None]
        col = mixc(col, (.092, .078, .104), dam * .8)
        r = .86 - .30 * dam
        h = n2 * 2.0e-5 + dam * .6e-4
        for m_, cc_, ro, hh in ((sil, (.60, .60, .67), .32, 3.4e-4), (cri, (.58, .045, .075), .40, 4.2e-4),
                                (pea, (.90, .88, .88), .16, 9e-4)):
            col = mixc(col, cc_, m_)
            r = r * (1 - m_) + ro * m_
            h = h + blurs(m_, .7) * hh * (1 + .35 * np.sin((c.u * W_ + c.v * H_) * 1.5) * (ro > .2))
        ed = np.clip((c.v - .985) / .008, 0, 1)
        fe = np.clip((.012 - c.u) / .004, 0, 1)
        bi = np.maximum(ed, fe)
        col = mixc(col, (.13, .115, .145), bi * .9)
        r = r * (1 - bi) + .36 * bi
        return dict(col=col * (.30 + .70 * c.ao**1.2)[..., None], rough=r, h=h)

    p = gp(
        K, 'over', lo, ov, (0, 0, 1024, 760), 'cloth', w, u=u[cc], v=rr / (n - 1), paint=velvet, two=True, flip=fl,
        n_=N)
    e = Y[-1][cc]
    d = unit(Y[-1] - Y[-3])[cc]
    tr = np.stack([e - d * .010, e + d * .024, e + d * .050])
    gp(
        K, 'overlace', tr, L['lace'], K.LCR, 'lace', w, u=s[cc] * 9, v=np.array([.10, .55, 1.]), tint=(.115, .10, .125),
        two=True, flip=fl, n_=np.stack([N[-1]] * 3))
    # waistband
    q = np.linspace(-pi, pi, 61)
    print('skirts', round(time.time() - t0, 1))

def embroidery(W, H, WM, HM):
    """half the train laid flat: x from the front edge to the middle of the back, y from waist to hem, in metres"""
    sx, sy = W / WM, H / HM
    wav = lambda x: .655 + .016 * np.sin(x * 5.2) + .008 * np.sin(x * 11 + 1)
    r = np.random.default_rng(9)

    def silver(c):
        c.scale(sx, sy)
        xs = np.linspace(-.02, WM + .02, 220)
        g = .0105
        for k in range(5):
            brush(c, np.stack([xs, wav(xs) + k * g], 1), [.0021, .0030, .0021, .0030, .0021] * 6)
        for k in (-1.7, 5.7):
            brush(c, np.stack([xs, wav(xs) + k * g], 1), [.0034] * 4)
        for x in (.10, .92):
            at(c, x, wav(x) + 3 * g, .0118, 0, 1, mo.clef)
        x = .19
        seq = [0, 1, 2, 0, 3, 1, 2, 0, 1, 0, 2, 1, 3, 0, 2, 1, 0, 1, 2, 0]
        i = 0
        while x < WM - .03:
            if not .86 < x < .985:
                p = r.integers(0, 9)
                at(c, x, wav(x) + p * g * .5, .0066, 0, 1, mo.note, seq[i % len(seq)], p > 3)
                i += 1
            x += .066 if seq[(i - 1) % len(seq)] != 2 else .082
        # thorned stems climbing from the hem
        for x0, h, b, sd in ((.06, .42, .10, 1), (.33, .30, -.05, 2), (.58, .46, .08, 3), (.86, .33, -.06, 4),
                             (1.12, .52, .09, 5), (1.38, .36, -.05, 6), (1.60, .56, -.04, 7)):
            P = [(x0, .90), (x0 + b * .8, .90 - h * .26), (x0 - b * .5, .90 - h * .55), (x0 + b * .6, .90 - h * .80),
                 (x0 + b * .25, .90 - h)]
            vine_(c, P, sd)
        for x, y, s, a in ((.22, .36, .030, -.4), (.74, .30, .036, .3), (1.27, .24, .032, -.2), (.48, .20, .024, .5),
                           (1.52, .13, .028, .1)):
            at(c, x, y, s, a, 1, mo.moth)

    def vine_(c, P, sd):
        mo.vine(c, P, .0062, 1., 1.1, sd, .034, .036)

    def crimson(c):
        c.scale(sx, sy)
        for x0, h, b, sd in ((.06, .42, .10, 1), (.33, .30, -.05, 2), (.58, .46, .08, 3), (.86, .33, -.06, 4),
                             (1.12, .52, .09, 5), (1.38, .36, -.05, 6), (1.60, .56, -.04, 7)):
            at(c, x0 + b * .25, .90 - h - .012, .027, sd, 1, mo.rosehead, sd)
            at(c, x0 - b * .5 - .02 * np.sign(b), .90 - h * .55, .017, sd, 1, mo.rosehead, sd + 3)
            at(c, x0 + b * .8 + .02 * np.sign(b), .90 - h * .27, .020, sd, 1, mo.rosehead, sd + 5)

    def pearls(c):
        c.scale(sx, sy)
        g = .0105
        for x in np.arange(.01, WM, .021):
            c.arc(x, wav(x) + 7.6 * g + .004 * np.sin(x * 60), .0028, 0, 7)
            c.fill()
        for x in np.arange(.02, WM, .042):
            c.arc(x, wav(x) - 2.9 * g, .0022, 0, 7)
            c.fill()

    sil = drawn(W, H, silver, 3)
    cri = drawn(W, H, crimson, 3)
    cri = cri
    sil = sil * (1 - np.clip(blurs(cri, 1.5) * 3, 0, 1) * (cri < .1))
    dam = roseweb(H, W, 150, 2, 11)
    yy = np.linspace(0, HM, H)[:, None]
    x_ = np.linspace(0, WM, W)[None]
    dam = dam * np.clip((wav(x_) - .03 - yy) / .05, 0, 1)
    return sil, drawn(W, H, pearls, 3), cri, dam
