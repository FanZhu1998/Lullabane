# sculpting table: cloth that really falls, texture-space baking from fine to coarse, and packing for the game
import numpy as np, ctypes as ct, cv2, json, base64, zlib, os, sys, time
from geo import *
from pack import vnormals, ao, q16
from texlib import normal, fbm, norm01, cells, blur, mixc, canvas, arr, bevel, damask, leaf, scroll, flower, wrapdraw
from scipy.spatial import cKDTree
from where import MADE

CL = ct.CDLL(MADE + '/cloth.so')
P_ = lambda a: a.ctypes.data_as(ct.c_void_p)
KIND = dict(
    plain=0, skin=1, cloth=2, silk=3, hair=4, metal=5, eye=6, lace=7, wing=8, blade=9, porcelain=10, wax=11, leaf=12,
    paper=13, ember=14, gaze=15)
pi = np.pi

def tris(F):
    return np.array([(f[0], f[k], f[k + 1]) for f in F for k in range(1, len(f) - 1)], np.int64)

def unit(v, ax=-1):
    return v / np.maximum(np.linalg.norm(v, axis=ax, keepdims=True), 1e-12)

# ------------------------------------------------------------------ distance fields for collision
class Field:
    def __init__(s, lo, hi, h=.02):
        s.h = h
        s.o = np.array(lo, np.float32)
        s.n = np.maximum(2,
                         np.ceil((np.array(hi) - lo) / h).astype(np.int32) + 1)
        g = np.stack(np.meshgrid(*[s.o[k] + np.arange(s.n[k]) * h for k in range(3)], indexing='ij'), -1)
        s.G = g.reshape(-1, 3).astype(np.float32)
        s.d = np.full(len(s.G), 9., np.float32)

    def join(s, d, k=0.):
        d = d.astype(np.float32)
        if k > 0:
            q = np.clip(.5 + .5 * (d - s.d) / k, 0, 1)
            s.d = d * (1 - q) + s.d * q - k * q * (1 - q)
        else:
            s.d = np.minimum(s.d, d)
        return s

    def cone(s, a, b, ra, rb, k=0.):
        a, b = np.asarray(a, float), np.asarray(b, float)
        ab = b - a
        t = np.clip(((s.G - a) @ ab) / (ab @ ab), 0, 1)
        return s.join(np.linalg.norm(s.G - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t), k)

    def ell(s, c, r, k=0.):
        r = np.asarray(r, float)
        q = (s.G - c) / r
        l = np.linalg.norm(q, axis=1)
        return s.join(l * (l - 1) / np.maximum(np.linalg.norm(q / r, axis=1), 1e-6), k)

    def body(s, V, N, k=0., grow=0.):
        d, i = cKDTree(V).query(s.G, workers=2)
        sg = np.sign(((s.G - V[i]) * N[i]).sum(1))
        return s.join(d * sg - grow, k)

    def floor(s, y):
        return s.join(s.G[:, 1] - y)

def drape(
        V, E, w, field=None, skin=.006, fric=.25, self_r=0., grav=(0, -9.8, 0), damp=.996, frames=120, sub=14,
        dt=1 / 60, target=None, pull=None, wind=None):
    """E: list of (pairs, rest length or None, compliance). negative compliance resists only squashing"""
    x = np.asarray(V, np.float32).copy()
    e = []
    L = []
    A = []
    for q, l, c in E:
        q = np.asarray(q, np.int32)
        e.append(q)
        L.append(np.linalg.norm(x[q[:, 0]] - x[q[:, 1]], axis=1) if l is None else np.broadcast_to(l, len(q)))
        A.append(np.full(len(q), c))
    e = np.vstack(e).astype(np.int32).copy()
    L = np.concatenate(L).astype(np.float32).copy()
    A = np.concatenate(A).astype(np.float32).copy()
    w = np.asarray(w, np.float32).copy()
    g = np.array(grav, np.float32)
    f = field
    tg = None if target is None else np.asarray(target, np.float32).copy()
    tk = None if pull is None else np.asarray(pull, np.float32).copy()
    wd = None if wind is None else np.array(wind, np.float32)
    CL.cloth(
        len(x), P_(x), P_(w), len(e), P_(e), P_(L), P_(A),
        P_(f.d) if f else None,
        P_(f.n) if f else None,
        P_(f.o) if f else None, ct.c_float(f.h if f else 1), ct.c_float(skin), ct.c_float(fric), ct.c_float(self_r),
        P_(g), ct.c_float(damp), frames, sub, ct.c_float(dt),
        P_(tg) if tg is not None else None,
        P_(tk) if tk is not None else None,
        P_(wd) if wd is not None else None)
    return x.astype(float)

def sheet(n, m, closed=False, st=1e-8, sh=3e-7, be=4e-6, far=()):
    """edges of an n x m grid of cloth (m wraps when closed)"""
    I = np.arange(n * m).reshape(n, m)
    q = lambda a, b: np.stack([a.ravel(), b.ravel()], 1)
    R = lambda k: np.roll(I, -k, 1) if closed else None
    h = lambda k: (I, R(k)) if closed else (I[:, :-k], I[:, k:])
    S = [q(*h(1)), q(I[:-1], I[1:])]
    D = [q(I[:-1],
           R(1)[1:]), q(R(1)[:-1], I[1:])] if closed else [q(I[:-1, :-1], I[1:, 1:]),
                                                           q(I[:-1, 1:], I[1:, :-1])]
    B = [q(*h(2)), q(I[:-2], I[2:])]
    return [(np.vstack(S), None, st), (np.vstack(D), None, sh),
            (np.vstack(B), None, be)] + [(np.vstack([q(*h(k)), q(I[:-k], I[k:])]), None, c) for k, c in far]

def rest(E, X):
    """measure rest lengths on another shape, e.g. the flat pattern"""
    return [(q, np.linalg.norm(X[q[:, 0]] - X[q[:, 1]], axis=1) if l is None else l, c) for q, l, c in E]

def seam(P):
    return np.concatenate([P, P[:, :1]], 1)

# ------------------------------------------------------------------ texture space
def raster(UV, T, W, H):
    uv = np.ascontiguousarray(UV, np.float32)
    t = np.ascontiguousarray(T, np.int32)
    o = np.empty(W * H, np.int32)
    b = np.zeros((W * H, 2), np.float32)
    CL.raster(len(t), P_(uv), P_(t), W, H, P_(o), P_(b))
    return o.reshape(H, W), b.reshape(H, W, 2)

def pick(A, T, o, b):
    m = o >= 0
    t = T[o[m]]
    u, v = b[m][:, 0:1], b[m][:, 1:2]
    A = A if A.ndim == 2 else A[:, None]
    r = np.zeros(o.shape + (A.shape[1], ), np.float32)
    r[m] = A[t[:, 0]] * (1 - u - v) + A[t[:, 1]] * u + A[t[:, 2]] * v
    return r

def spread(img, mask, r=10):
    """bleed colours past the edge of an island"""
    d, l = cv2.distanceTransformWithLabels((~mask).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(mask)
    lut = np.zeros(l.max() + 1, np.int64)
    lut[l[ys, xs]] = np.arange(len(ys))
    i = lut[l]
    out = img[ys[i], xs[i]]
    k = d <= r
    o = img.copy()
    o[k & ~mask] = out[k & ~mask]
    return o, k | mask

class Ctx:
    pass

class Piece:
    def __init__(
            s, name, hi, lo, lay, rect, kind, W, tint=(1, 1, 1), paint=None, two=False, glow=0., cast=None, aok=1.,
            group=0, over=None):
        s.name = name
        s.hi = hi
        s.lo = lo
        s.lay = lay
        s.rect = rect
        s.kind = kind
        s.W = W
        s.tint = np.broadcast_to(np.asarray(tint, float), (len(lo[0]), 3)).copy()
        s.paint = paint
        s.two = two
        s.glow = np.broadcast_to(np.asarray(glow, float), (len(lo[0]), )).copy()
        s.cast = cast
        s.aok = aok
        s.group = group
        s.over = over

class Kit:
    """one character: pieces, bones and a stack of square textures"""
    def __init__(s, name, res=1024, layers=1, base=(.5, .5, .5)):
        s.name = name
        s.S = res
        s.L = layers
        s.P = []
        s.B = {}
        s.C = np.zeros((layers, res, res, 3), np.float32) + np.array(base, np.float32)
        s.M = np.zeros((layers, res, res, 3), np.float32) + np.array([.5, .5, .6], np.float32)
        s.used = np.zeros((layers, res, res), bool)
        s.done = set()

    def bone(s, n, p, par=None):
        s.B[n] = (np.asarray(p, float), par)
        return s.B[n][0]

    def add(s, name, hi, lo, lay, rect, kind, W, **k):
        p = Piece(name, hi, lo, lay, rect, kind, W(np.asarray(lo[0], float)) if callable(W) else W, **k)
        s.P.append(p)
        return p

    def bake(s, verbose=False, rays=56, dist=.30, scene_pieces=None):
        from embreex import rtcore_scene as rs
        from embreex.mesh_construction import TriangleMesh
        t0 = time.time()
        V = []
        T = []
        N = []
        o = 0
        own = []
        for p in s.P:
            hv, hf = p.hi[0], p.hi[1]
            n, t = vnormals(np.asarray(hv, float), hf) if not isinstance(hf, np.ndarray) else vnormals(
                np.asarray(hv, float), [tuple(q)
                                        for q in hf]) if len(hf) < 60000 else fastnormals(np.asarray(hv, float), hf)
            p.hn, p.ht = n, t
            V.append(hv)
            T.append(t + o)
            N.append(n)
            own.append(np.arange(o, o + len(hv)))
            o += len(hv)
        Va, Ta, Na = np.vstack(V), np.vstack(T), np.vstack(N)
        solid = np.concatenate([np.full(len(p.ht), p.aok > 0) for p in s.P])
        sc = rs.EmbreeScene()
        TriangleMesh(sc, Va[Ta[solid]].astype(np.float32))
        s.scene = sc
        two = np.concatenate([np.full(len(p.hi[0]), p.two) for p in s.P])
        A = ao(Va, Na, Ta, rays=rays, dist=dist, two=two if two.any() else None, scene=sc)
        bare = [
            p for p in s.P if getattr(p, 'bare', False)
        ]  # skin is shaded as if the hair were not there: cards make hard little shadows
        if bare:
            keep = np.concatenate([np.full(len(p.ht), p.aok > 0 and p.kind != 'hair') for p in s.P])
            s2 = rs.EmbreeScene()
            TriangleMesh(s2, Va[Ta[keep]].astype(np.float32))
            for p, i in zip(s.P, own):
                if p in bare:
                    A[i] = ao(Va, Na, Ta, Vq=Va[i], Nq=Na[i], rays=rays * 2, dist=p.bare, scene=s2)
        for p, i in zip(s.P, own):
            p.ha = np.clip(A[i], 0, 1) if p.aok > 0 else np.ones(len(i))
        if verbose:
            print(f'{s.name}: occlusion on {len(Va)} points {time.time()-t0:.1f}s')
        for p in s.P:
            s._one(p)
        if verbose:
            print(f'{s.name}: baked {len(s.P)} pieces {time.time()-t0:.1f}s')

    def _one(s, p):
        S = s.S
        lv, lf, luv = np.asarray(p.lo[0], float), p.lo[1], np.asarray(p.lo[2], float)
        ln, lt = vnormals(lv, lf) if not isinstance(lf, np.ndarray) else fastnormals(lv, lf)
        ln = p.ln0 if getattr(p, 'ln0', None) is not None else ln
        p.ln, p.lt = ln, lt
        hv, huv = np.asarray(p.hi[0], float), p.hi[2]
        p.la = np.maximum(p.ha[cKDTree(hv).query(lv, workers=2)[1]], getattr(p, 'floor', 0)) * getattr(p, 'shade', 1.)
        if p.rect is None:
            p.UV = luv
            return
        x0, y0, x1, y1 = p.rect
        p.UV = np.stack([(x0 + luv[:, 0] * (x1 - x0)) / S, (y0 + luv[:, 1] * (y1 - y0)) / S], 1)
        if p.paint is None:
            return
        X0, Y0, X1, Y1 = int(np.floor(x0)) - 6, int(np.floor(y0)) - 6, int(np.ceil(x1)) + 6, int(np.ceil(y1)) + 6
        X0, Y0, X1, Y1 = max(0, X0), max(0, Y0), min(S, X1), min(S, Y1)
        W, H = X1 - X0, Y1 - Y0
        off = np.array([X0, Y0])
        q = p.UV * S - off
        srt = (lambda A, t: t[np.argsort(p.over(A[t].mean(1)), kind='stable')]) if p.over else (lambda A, t: t)
        lt = srt(lv, lt)
        ht = srt(hv, p.ht)
        o, b = raster(q, lt, W, H)
        m = o >= 0
        c = Ctx()
        c.o, c.b = o, b
        P, Nl = pick(lv, lt, o, b), unit(pick(ln, lt, o, b))
        e1 = lv[lt[:, 1]] - lv[lt[:, 0]]
        e2 = lv[lt[:, 2]] - lv[lt[:, 0]]
        g = p.UV
        a1 = g[lt[:, 1]] - g[lt[:, 0]]
        a2 = g[lt[:, 2]] - g[lt[:, 0]]
        nn = np.cross(e1, e2)
        ar = (nn * nn).sum(1) + 1e-18
        gu = (np.cross(nn, e2) * -a1[:, 0:1] + np.cross(nn, e1) * a2[:, 0:1]) / ar[:, None]
        gv = (np.cross(nn, e2) * -a1[:, 1:2] + np.cross(nn, e1) * a2[:, 1:2]) / ar[:, None]
        GU, GV = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32)
        GU[m] = gu[o[m]]
        GV[m] = gv[o[m]]
        GU -= Nl * (GU * Nl).sum(-1, keepdims=True)
        GV -= Nl * (GV * Nl).sum(-1, keepdims=True)
        kk = 1 / np.maximum(np.sqrt(np.maximum((GU**2).sum(-1), (GV**2).sum(-1))), 1e-6)
        Tn, Bn = GU * kk[..., None], GV * kk[..., None]
        if huv is not None:  # the fine shape shares the layout
            hq = np.stack([x0 + huv[:, 0] * (x1 - x0), y0 + huv[:, 1] * (y1 - y0)], 1) - off
            ho, hb = raster(hq, ht, W, H)
            hm = ho >= 0
            Ph, Nh, Ah = pick(hv, ht, ho, hb), unit(pick(p.hn, ht, ho, hb)), pick(p.ha, ht, ho, hb)[..., 0]
            ex = [pick(np.asarray(a, float), ht, ho, hb) for a in p.hi[3:]]
        else:  # or is found by looking inwards from the coarse one
            d = p.cast or .03
            O = (P + Nl * d)[m]
            D = -Nl[m]
            from_ = p.hscene if hasattr(p, 'hscene') else None
            from embreex import rtcore_scene as rs
            from embreex.mesh_construction import TriangleMesh
            sc = rs.EmbreeScene()
            TriangleMesh(sc, hv[p.ht].astype(np.float32))
            r = sc.run(O.astype(np.float32), D.astype(np.float32), query='INTERSECT', output=1)
            pr, tu, tv, tf = r['primID'], r['u'], r['v'], r['tfar']
            ok = (pr >= 0) & (tf < 2 * d)
            pr = np.where(ok, pr, 0)
            t = p.ht[pr]
            f = lambda A: (A[t[:, 0]] * (1 - tu - tv)[:, None] + A[t[:, 1]] * tu[:, None] + A[t[:, 2]] * tv[:, None])
            hm = np.zeros((H, W), bool)
            hm[m] = ok
            Ph, Nh, Ah = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32), np.ones((H, W), np.float32)
            Ph[m] = f(hv)
            Nh[m] = unit(f(p.hn))
            Ah[m] = f(p.ha[:, None])[:, 0]
            ex = []
            for a in p.hi[3:]:
                a = np.asarray(a, float)
                a = a if a.ndim == 2 else a[:, None]
                z = np.zeros((H, W, a.shape[1]), np.float32)
                z[m] = f(a)
                ex.append(z)
            Nh[~hm] = Nl[~hm]
            Ph[~hm] = P[~hm]
        yy, xx = np.mgrid[0:H, 0:W]
        c.u = ((xx + .5 + X0) - x0) / (x1 - x0)
        c.v = ((yy + .5 + Y0) - y0) / (y1 - y0)
        c.P, c.N, c.ao, c.m, c.ex = Ph, Nh, Ah, m, ex
        c.S = S
        c.px = float(np.median(1 / (np.sqrt((GU[m]**2).sum(-1)) * S + 1e-9)))
        c.py = float(np.median(1 / (np.sqrt((GV[m]**2).sum(-1)) * S + 1e-9)))
        c.W, c.H = W, H
        good = m & hm
        dn = np.maximum((Nh * Nl).sum(-1), .18)
        t = Nh / dn[..., None] - Nl
        t -= Nl * (t * Nl).sum(-1, keepdims=True)
        tt, bb, tb = (Tn * Tn).sum(-1), (Bn * Bn).sum(-1), (Tn * Bn).sum(-1)
        rt, rb = (t * Tn).sum(-1), (t * Bn).sum(-1)
        dt = np.maximum(tt * bb - tb * tb, 1e-9)
        a = (rt * bb - rb * tb) / dt
        be = -(rb * tt - rt * tb) / dt
        a, be = np.where(good, a, 0), np.where(good, be, 0)
        c.curv = np.clip(
            -(blurs(a, 1.2) - np.roll(blurs(a, 1.2), 1, 1)) + (blurs(be, 1.2) - np.roll(blurs(be, 1.2), 1, 0)), -1,
            1)  # >0 on ridges
        r = p.paint(c)
        col, rough = np.broadcast_to(np.asarray(r['col'], np.float32),
                                     (H, W, 3)), np.broadcast_to(np.asarray(r.get('rough', .6), np.float32), (H, W))
        h = r.get('h')
        nk = r.get('nk', 1.)
        a = a * nk
        be = be * nk
        if h is not None:
            h = np.asarray(h, np.float32)
            hu = np.gradient(h, axis=1) * S
            hv_ = np.gradient(h, axis=0) * S
            a = ((a))
            ku = np.where(m, 1 / np.maximum(kk, 1e-9), 0)
            a = a - hu * ku
            be = be + hv_ * ku
        nr = np.stack([
            np.clip(a, -1, 1) * .5 + .5,
            np.clip(be, -1, 1) * .5 + .5,
            np.broadcast_to(np.asarray(r['alpha'], np.float32), (H, W)) if 'alpha' in r else rough
        ], -1)
        hard = 'alpha' in r
        col2, k = spread(np.asarray(col, np.float32).copy(), m, 8)
        nr2, _ = spread(nr.astype(np.float32), m, 8)
        if hard:
            nr2[..., 2] = np.where(m, nr[..., 2], 0) if r.get('trim', True) else nr[..., 2]
        w = k & ~s.used[p.lay][Y0:Y1, X0:X1] | m
        s.C[p.lay][Y0:Y1, X0:X1][w] = col2[w]
        s.M[p.lay][Y0:Y1, X0:X1][w] = nr2[w]
        s.used[p.lay][Y0:Y1, X0:X1] |= m

    def shadowfirst(s, T, V, share=.94):
        """the pieces that make the silhouette come first in the index, so that a shadow can be drawn from a short stretch of it"""
        q = []
        for p in s.P:
            o, n = s.where[p.name]
            t = np.asarray(p.lt) + o
            ar = np.linalg.norm(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]), axis=1).sum() / 2
            ar *= .3 if p.kind == 'lace' else .7 if p.kind == 'hair' else 1.
            q.append((ar / len(t), ar, t))
        q.sort(key=lambda x: -x[0])
        tot = sum(a for _, a, _ in q)
        acc = 0
        A, B = [], []
        for e, a, t in q:
            (A if acc < share * tot else B).append(t)
            acc += a
        A = order(np.vstack(A), len(V))
        B = order(np.vstack(B), len(V)) if B else np.zeros((0, 3), int)
        return np.vstack([A, B]), len(A)

    def export(s, out, extra=None, q=(88, 86), G_=lambda v: v, verbose=True):
        """G_: turns model space into game space (x right, y up, z forward)"""
        bn = list(s.B)
        bi = {b: i for i, b in enumerate(bn)}
        V = []
        N = []
        T = []
        UV = []
        MA = []
        TI = []
        WI = []
        WW = []
        o = 0
        s.where = {}
        for p in s.P:
            lv = np.asarray(p.lo[0], float)
            n = len(lv)
            M = np.zeros((n, len(bn)))
            for b, w in p.W.items():
                M[:, bi[b]] += w
            sm = M.sum(1)
            assert sm.min() > .01, (s.name, p.name, sm.min())
            M /= sm[:, None]
            i = np.argsort(-M, 1)[:, :4]
            i = np.pad(i, ((0, 0), (0, 4 - i.shape[1]))) if i.shape[1] < 4 else i
            w = np.take_along_axis(M, i, 1)
            w[:, len(bn):] = 0
            w /= w.sum(1)[:, None]
            qz = np.floor(w * 255).astype(int)
            qz[:, 0] += 255 - qz.sum(1)
            V.append(lv)
            N.append(p.ln)
            T.append(p.lt + o)
            UV.append(p.UV)
            MA.append(
                np.stack([
                    np.full(n, p.lay),
                    np.round(np.clip(p.la, 0, 1) * 255),
                    np.clip(p.glow / 8, 0, 1) * 255,
                    np.full(n, KIND[p.kind])
                ], 1))
            TI.append(p.tint)
            WI.append(i)
            WW.append(qz)
            s.where[p.name] = (o, n)
            o += n
        V, N, T, UV, MA, TI, WI, WW = [np.vstack(a) for a in (V, N, T, UV, MA, TI, WI, WW)]
        V, N = G_(V), G_(N)
        lo, hi = V.min(0) - .001, V.max(0) + .001
        b = bytearray()
        m = {}

        def put(k, a):
            while len(b) % 4:
                b.append(0)
            m[k] = [len(b), int(a.size), str(a.dtype)]
            b.extend(np.ascontiguousarray(a).tobytes())

        put('pos', q16(V, lo, hi))
        put('nrm', np.round(np.clip(N, -1, 1) * 127).astype(np.int8))
        put('uv', UV.astype(np.float16))
        put('mat', MA.astype(np.uint8))
        put('tint',
            np.round(np.sqrt(np.clip(TI / 1.2, 0, 1)) * 255).astype(np.uint8))
        put('si', WI.astype(np.uint8))
        put('sw', WW.astype(np.uint8))
        T, shn = s.shadowfirst(T, V)
        put('idx',
            T.astype(np.uint16) if len(V) < 65536 else T.astype(np.uint32))
        g1 = lambda p: [round(float(x), 5) for x in G_(np.array([p], float))[0]]
        meta = dict(
            name=s.name, lo=lo.tolist(), hi=hi.tolist(), n=len(V), sh=int(shn) * 3,
            bones=[[k, bi[s.B[k][1]] if s.B[k][1] else -1, *g1(s.B[k][0])] for k in bn], **(extra or {}))
        meta['arrays'] = m
        packed(meta, bytes(b), f'{out}/data/{s.name}.js')
        cv2.imwrite(
            f'{out}/tex/{s.name}_col.webp', (np.clip(np.vstack(s.C)[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8),
            [cv2.IMWRITE_WEBP_QUALITY, q[0]])
        cv2.imwrite(
            f'{out}/tex/{s.name}_nrm.webp', (np.clip(np.vstack(s.M)[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8),
            [cv2.IMWRITE_WEBP_QUALITY, q[1]])
        s.stats = {}
        for p in s.P:
            k = ''.join(c for c in p.name if not c.isdigit() and c not in '-.')[:9]
            s.stats[k] = s.stats.get(k, 0) + len(p.lt)
        if verbose:
            print(
                f'{s.name}: {len(V)} points {len(T)} triangles ({shn} in shadow) {len(bn)} bones; mesh {os.path.getsize(f"{out}/data/{s.name}.js")//1024} KB, colour {os.path.getsize(f"{out}/tex/{s.name}_col.webp")//1024} KB, relief {os.path.getsize(f"{out}/tex/{s.name}_nrm.webp")//1024} KB'
            )
        return meta

def blurs(x, s):
    return cv2.GaussianBlur(np.asarray(x, np.float32), (0, 0), s)

def fastnormals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        for j in range(3):
            N[:, j] += np.bincount(T[:, k], n[:, j], len(V))
    return unit(N), T

def order(T, n):
    """keep triangles that share corners together: kinder to the graphics chip and to compression"""
    c = T.min(1)
    return T[np.argsort(c, kind='stable')]

def packed(meta, raw, path):
    TY = dict(
        uint16=np.uint16, int16=np.int16, uint8=np.uint8, int8=np.int8, float32=np.float32, float16=np.uint16,
        uint32=np.uint32)
    out = bytearray(raw)
    meta['z'] = {}

    def enc(a, st):
        w = a.dtype.itemsize
        U = {1: np.uint8, 2: np.uint16, 4: np.uint32}[w]
        S = {1: np.int8, 2: np.int16, 4: np.int32}[w]
        x = a.view(U).reshape(-1, st)
        d = np.empty_like(x)
        d[0] = x[0]
        d[1:] = x[1:] - x[:-1]
        q = d.view(S).astype(np.int64)
        z = ((q << 1) ^ (q >> (8 * w - 1))) & ((1 << 8 * w) - 1)
        return np.frombuffer(z.astype(U).T.copy().tobytes(), np.uint8).reshape(-1, w).T.tobytes()

    for k, (o, c, t) in meta['arrays'].items():
        a = np.frombuffer(raw, TY[t], c, o)
        best = (len(zlib.compress(a.tobytes(), 6)), 0, None)
        for st in (1, 2, 3, 4):
            if c % st == 0:
                e = enc(a, st)
                z = len(zlib.compress(e, 6))
                best = min(best, (z, st, e), key=lambda q: q[0])
        if best[1]:
            meta['z'][k] = best[1]
            out[o:o + a.nbytes] = best[2]
    meta['size'] = len(raw)
    open(path, 'w').write(
        f'export const KIT={json.dumps(meta,separators=(",",":"))};\nexport const KIT_data="{base64.b64encode(zlib.compress(bytes(out),9)).decode()}";\n'
    )
