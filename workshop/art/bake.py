# lamplight, worked out once: what every lamp, candle and window throws on every corner of a place, with shadows and one bounce
import numpy as np, json, time, cv2
from pack import *
from where import MADE
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh

def tex():
    """mean colour a layer throws back (metal throws back almost none of it as plain light)"""
    import glob, os
    o = {}
    for p in glob.glob(MADE + '/surfaces/*.npz'):
        d = np.load(p)
        c = lin(d['c'].reshape(-1, 3) / 255.)
        m = (d['x'].reshape(-1, 1) > 127)
        o[os.path.basename(p)[:-4]] = (c * np.where(m, .25, 1)).mean(0)
    return o

def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055)**2.4)

def octa(d, k, s):
    """a direction folded into two numbers, how keen it is, and how much sky"""
    p = d / np.maximum(np.abs(d).sum(1, keepdims=True), 1e-9)
    f = p[:, 1] < 0
    x, z = p[:, 0].copy(), p[:, 2].copy()
    x[f] = (1 - np.abs(p[f, 2])) * np.where(p[f, 0] >= 0, 1, -1)
    z[f] = (1 - np.abs(p[f, 0])) * np.where(p[f, 2] >= 0, 1, -1)
    return np.stack([
        np.round(np.clip(x, -1, 1) * 127),
        np.round(np.clip(z, -1, 1) * 127),
        np.round(np.clip(k, 0, 1) * 127),
        np.round(np.clip(s, 0, 1) * 127)
    ], 1).astype(np.int8)

def bake_export(S, name, layers, path, rays=40, chunk=15., far=(), aod=3.2, texq=(86, 80), ambient_bounce=.0):
    t0 = time.time()
    X = tex()
    li = {k: i for i, k in enumerate(layers)}
    alb = {k: X[k] for k in layers}
    V = []
    N = []
    T = []
    UV = []
    LA = []
    TI = []
    GL = []
    SW = []
    CUT = []
    GR = []
    A = []
    NB = []
    o = 0
    miss = set()
    for p in S.parts:
        if p.lay not in li:
            miss.add(p.lay)
            continue
        n, t = vnormals(p.V, p.F)
        V.append(p.V)
        N.append(n)
        T.append(t + o)
        UV.append(p.UV)
        LA.append(np.full(len(p.V), li[p.lay]))
        TI.append(p.tint)
        GL.append(p.glow)
        SW.append(p.sway)
        CUT.append(np.full(len(t), p.cut))
        c = p.V.mean(0)
        g = p.group if p.group else 'c%02d' % int(max(0, (c[2] + 20) // chunk))
        GR.append(np.full(len(t), g, dtype=object))
        A.append(np.broadcast_to(alb[p.lay], (len(p.V), 3)) * p.tint)
        NB.append(np.full(len(p.V), p.nobake))
        o += len(p.V)
    if miss:
        print('MISSING LAYERS', miss)
    V = np.vstack(V)
    N = np.vstack(N)
    T = np.vstack(T)
    UV = np.vstack(UV)
    LA = np.concatenate(LA)
    TI = np.vstack(TI)
    GL = np.concatenate(GL)
    SW = np.concatenate(SW)
    CUT = np.concatenate(CUT)
    GR = np.concatenate(GR)
    A = np.vstack(A)
    NB = np.concatenate(NB)
    n = len(V)
    isfar = np.isin(GR, list(far))
    solid = T[(~CUT) & (~isfar)]
    sc = rs.EmbreeScene()
    TriangleMesh(sc, V[solid].astype(np.float32))
    cutv = np.zeros(n, bool)
    cutv[T[CUT]] = True
    farv = np.zeros(n, bool)
    farv[T[isfar]] = True
    # direct light from every lamp, candle and window, with shadows
    E = np.zeros((n, 3))
    D = np.zeros((n, 3))
    LU = np.array([.3, .59, .11])
    off = V + N * .02

    def direct(P, Nn, two):
        E = np.zeros((len(P), 3))
        W = np.zeros((len(P), 3))
        for p, c, R in S.lights:
            d = p - P
            q = (d * d).sum(1)
            m = np.where(q < R * R)[0]
            if not len(m):
                continue
            dd = d[m]
            l = np.sqrt(q[m])
            L = dd / np.maximum(l, 1e-3)[:, None]
            nl = (Nn[m] * L).sum(1)
            nl = np.where(two[m],
                          np.abs(nl) * .7 + .2, nl)
            k = nl > 0
            m, L, l, nl = m[k], L[k], l[k], nl[k]
            if not len(m):
                continue
            w = (1 - (l / R)**2)**2 / (1 + l * l * .35)
            org = (P[m] + L * .03).astype(np.float32)
            h = sc.run(org, L.astype(np.float32), query='DISTANCE')
            vis = (h > l - .30)
            E[m] += (nl * w * vis)[:, None] * c
            W[m] += ((nl * w * vis) * (c @ LU))[:, None] * L
        return E, W

    todo = ~farv & ~NB
    E[todo], D[todo] = direct(off[todo], N[todo], cutv[todo])
    t1 = time.time()
    # occlusion + one coloured bounce
    triE = E[solid].mean(1)
    triA = A[solid].mean(1)
    idx = np.where(todo)[0]
    P, Nn = V[idx], N[idx].copy()
    m = len(idx)
    occ = np.zeros(m)
    sky = np.zeros(m)
    skn = np.zeros(m)
    B = np.zeros((m, 3))
    r = np.random.default_rng(1)
    up = np.where(np.abs(Nn[:, 1:2]) < .9, np.array([[0, 1., 0]]), np.array([[1., 0, 0]]))
    tx = np.cross(up, Nn)
    tx /= np.linalg.norm(tx, axis=1)[:, None] + 1e-9
    ty = np.cross(Nn, tx)
    two = cutv[idx]
    for k in range(rays):
        u1 = (k + r.random(m)) / rays
        u2 = (k * .61803398875 + r.random(m) * .25) % 1
        rr = np.sqrt(u1)
        ph = 2 * np.pi * u2
        sg = np.where(two & (k % 2 == 1), -1., 1.)[:, None]
        d = (tx * (rr * np.cos(ph))[:, None] + ty * (rr * np.sin(ph))[:, None] +
             Nn * np.sqrt(1 - u1)[:, None] * sg).astype(np.float32)
        org = (P + Nn * sg * .012).astype(np.float32)
        hit = sc.run(org, d)
        q = sc.run(org, d, query='DISTANCE')
        h = hit >= 0
        up_ = d[:, 1] > .12
        sky += up_ & (~h | (q > 45))
        skn += up_
        occ += np.where(h & (q < aod), (1 - np.minimum(1, q / aod))**.8, 0)
        g = h & (q < 11)
        B[g] += triE[hit[g]] * triA[hit[g]]
    AO = np.ones(n)
    AO[idx] = np.clip(1 - occ / rays, 0, 1)**1.15
    E[idx] += B / rays * 1.6
    SK = np.ones(n)
    SK[idx] = np.where(skn > 0, sky / np.maximum(skn, 1), .35)
    lu = E @ LU
    dl = np.linalg.norm(D, axis=1)
    KE = np.clip(dl / np.maximum(lu, 1e-6), 0, 1) * .97
    DN = np.where(dl[:, None] > 1e-7, D / np.maximum(dl, 1e-9)[:, None], N)
    KE[dl < 1e-7] = 0
    t2 = time.time()
    pk = Pack()
    ch = []
    tot = 0
    for g in sorted(set(GR.tolist())):
        for cut in (False, True):
            tr = T[(GR == g) & (CUT == cut)]
            if not len(tr):
                continue
            u, inv = np.unique(tr, return_inverse=True)
            inv = inv.reshape(-1, 3)
            v = V[u]
            lo, hi = v.min(0) - .01, v.max(0) + .01
            k = f'{g}{"x" if cut else ""}'
            m_ = len(u)
            tot += m_
            pk.add(
                k + 'p', np.hstack([q16(v, lo, hi),
                                    np.round(np.clip(SW[u], 0, 1) * 65535)[:, None].astype(np.uint16)]))
            pk.add(
                k + 'n',
                np.hstack([np.round(np.clip(N[u], -1, 1) * 127).astype(np.int8), LA[u][:, None].astype(np.int8)]))
            uv = UV[u].copy()
            pk.add(k + 'u', uv.astype(np.float16))
            pk.add(
                k + 'l',
                np.hstack([np.round(np.clip(E[u] / 8, 0, 1)**(1 / 2.2) * 255),
                           np.round(AO[u] * 255)[:, None]]).astype(np.uint8))
            pk.add(k + 'd', octa(DN[u], KE[u], SK[u]))
            pk.add(
                k + 't',
                np.hstack([
                    np.round(np.sqrt(np.clip(TI[u] / 1.6, 0, 1)) * 255),
                    np.round(np.clip(GL[u] / 6, 0, 1)**.5 * 255)[:, None]
                ]).astype(np.uint8))
            pk.add(k + 'i', inv.astype(np.uint16 if m_ < 65536 else np.uint32))
            ch.append(
                dict(
                    k=k, g=g, cut=int(cut), far=int(g in far), lo=np.round(lo, 4).tolist(), hi=np.round(hi, 4).tolist(),
                    n=m_, t=len(tr)))
    r3 = lambda q: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in q.items()}
    meta = dict(
        name=name, layers=layers, chunks=ch,
        flames=S.flames, lights=[[round(float(x), 3) for x in (*p, *c, R)] for p, c, R in S.lights], beams=getattr(
            S, 'beams', []), floors=[r3(f) for f in S.floors], walls=[r3(w) for w in S.walls], **S.extra)
    sz = pk.js('LEVEL', meta, path)
    print(
        f'{name}: {tot} verts {sum(c["t"] for c in ch)} tris {len(ch)} chunks {sz//1024} KB raw; lights {len(S.lights)}; direct {t1-t0:.1f}s bounce {t2-t1:.1f}s; E max {E.max():.2f} mean {E[idx].mean():.3f}'
    )
    return dict(V=V, T=T, E=E, AO=AO)
