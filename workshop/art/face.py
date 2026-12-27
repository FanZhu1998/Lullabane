# her face, drawn from a table of proportions: a grown woman's. eyes of a natural size, set deep under a low brow; high cheekbones over lean cheeks,
# a long straight nose, a wide full mouth held shut, a firm jaw and a narrow chin
# everything is in millimetres measured from the line of the eyes: x to her left, y forward, z up
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.interpolate import PchipInterpolator as PC
from scipy.spatial import cKDTree

YZ = 1.5560  # height of her eyes above the ground (m)
TIP, BASE, LTOP, SEAM, LBOT, SULC, POG, MENT = -33.4, -43.2, -54.2, -61.6, -71.0, -76.0, -86.0, -99.6  # nose, its foot, top of the lips, where they meet, their foot, the dip below, chin, underside
KS = MENT / -104.7
lerp = lambda a, b, t: a + (b - a) * t
CL = [
    881, 882, 1013, 5554, 1015, 983, 5243, 251, 5192, 244, 3750, 5320, 237, 234, 227, 220, 169, 136, 132, 133, 134, 135,
    131, 5063, 164, 201, 291, 5134, 294, 5054, 297, 302, 307, 312, 317, 343, 5072, 5342, 362, 455, 466, 467, 509, 468,
    474, 493, 494, 513, 495, 496, 492, 5337, 491, 724, 733, 5162, 5211, 5171, 5225, 5296, 732, 747, 780, 991, 783, 787
]
_P0 = np.array([(117, 47), (115.5, 72), (111, 93), (106, 106), (95.5, 120), (84.5, 131), (74.5, 137.5), (67.5, 141),
                (61, 143.8), (55, 145.8), (49.5, 147.2), (43, 148), (36, 148.2), (29.5, 147.9), (22.5, 147.1),
                (16, 145.4), (11, 143.6), (6.5, 142.2), (3, 141.5), (0, 141.5), (-3, 142.2), (-6, 143.6), (-9.5, 145.8),
                (-13.5, 148.9), (-17, 151.9), (-20.3, 154.8), (-23, 157.), (-25.5, 159.), (-27.4, 160.3),
                (-29.2, 160.9), (-31., 160.7), (-33., 159.5), (-35.1, 157.), (-37.1, 153.3), (-38.7, 150.7),
                (-40.2, 149.7), (-42., 149.4), (-43.8, 149.7), (-46., 150.7), (-47.6, 151.7), (-48.9, 152.4),
                (-50.5, 152.5), (-52., 151.7), (-53.1, 150.1), (-54.2, 147.8), (-54.7, 147.8), (-55.5, 149.4),
                (-57.1, 151.2), (-58.9, 151.8), (-60.9, 151.), (-62.8, 149.), (-64., 146.8), (-65.5, 145.4),
                (-67.4, 144.6), (-71.4, 144.7), (-75.9, 145.), (-81.1, 143.9), (-84.8, 141.4), (-87.5, 138.2),
                (-89.6, 134.3), (-91., 129.8), (-91.9, 124), (-92.1, 115), (-91.6, 104), (-91.3, 92), (-96, 84)], float)
_ZM = np.array([(117, 112.5), (95.5, 91.8), (74.5, 71.5), (55, 53), (36, 35.5), (22.5, 22.5), (11, 11.5), (3, 3.5),
                (0, .4), (-3, -3), (-9.5, TIP * .33), (-17, TIP * .6), (-23, TIP * .795), (-29.2, TIP),
                (-33, lerp(TIP, BASE, .40)),
                (-37.1, lerp(TIP, BASE, .73)), (-40.2, BASE), (-43.8, lerp(BASE, LTOP, .40)), (-48.9, LTOP),
                (-54.2, SEAM + .25), (-54.7, SEAM - .25), (-58.9, lerp(SEAM, LBOT, .55)), (-62.8, LBOT), (-67.4, SULC),
                (-75.9, POG), (-84.8, lerp(POG, MENT, .60)), (-89.6, lerp(POG, MENT, .87)), (-91.9, MENT),
                (-92.1, MENT - .3)], float)
_YD = np.array([(117, 0), (84.5, -1), (61, -2.3), (49.5, -2.6), (36, -2.2), (22.5, -1.1), (11, 1.1), (3, .4), (-3, .5),
                (-9.5, 1.4), (-17, 2.1), (-23, 2.5), (-29.2, 2.6), (-33, 2.3), (-37.1, 1.9), (-40.2, 1.3), (-43.8, 1.0),
                (-48.9, 1.0), (-54.5, .6), (-58.9, .6), (-62.8, .3), (-67.4, .6), (-75.9, 3.0), (-84.8, 3.9),
                (-89.6, 4.2), (-91.9, 3.6), (-92.1, 2.4)], float)

def _prof():
    o = []
    m = PC(_ZM[::-1, 0], _ZM[::-1, 1])
    d = PC(_YD[::-1, 0], _YD[::-1, 1])
    for i, (z, y) in enumerate(_P0):
        if i >= len(_P0) - 3:
            o.append(((MENT + .5, 105), (MENT + 2.1, 93), (MENT - 1.8,
                                                           84))[i - len(_P0) + 3])  # under the chin, back to the throat
        else:
            o.append((float(m(z)), y + float(d(z))))
    return np.array(o, float)

PROFILE = _prof()
# the outline of the head level by level: half width, how far the front reaches, where it is widest, how square it is. first as found, then as wanted
RAWW = [(103, 12), (100, 21), (90, 43), (80, 52.6), (60, 63.3), (40, 66.9), (20, 68.8), (0, 68.6), (-10, 68.2),
        (-20, 66.6), (-30, 65), (-40, 62.6), (-50, 59.6), (-60, 55.4), (-70, 50.6), (-80, 44.0), (-90, 33.), (-97, 22),
        (-101, 12)]
RAWF = [(103, 60), (100, 76), (90, 100), (80, 112), (60, 126.2), (40, 133.6), (20, 136.4), (10, 135.8), (0, 135.2),
        (-10, 136), (-20, 137), (-30, 138), (-44, 139), (-52, 138.4), (-60, 136), (-70, 132.6), (-80, 131.2),
        (-90, 129.6), (-97, 125), (-101, 118)]
RAWY = [(103, 46), (80, 46), (40, 48), (20, 50), (0, 55), (-20, 55), (-40, 56), (-50, 61), (-60, 70), (-70, 80),
        (-80, 88), (-90, 97), (-101, 103)]
RAWN = [(103, 2.), (60, 2.1), (40, 2.15), (20, 2.2), (0, 2.2), (-20, 2.2), (-40, 2.1), (-60, 2.0), (-80, 1.95),
        (-101, 2.)]
NEWW = [(112.5, 14), (107.5, 29), (100, 42), (91, 53), (82, 60.5), (72, 66), (58, 70.2), (44, 72.2), (30, 72.2),
        (15, 70.8), (5, 69.4), (-5, 68.2), (-15, 67.2), (-25, 65.4), (-35, 62.4), (-45, 58.8), (-55, 55.4), (-65, 51.2),
        (-74, 46.8), (-82, 41.2), (-89, 34.4), (-95, 26.8), (-100, 19.0), (-103.5, 12), (-105.5, 6.5)]
NEWF = [(112.5, 62), (107.5, 87), (100, 106), (87, 123.5), (73, 134.5), (60, 141), (47, 144.4), (35, 146), (22, 145.6),
        (11, 144.2), (0, 141.8), (-12, 141.8), (-24, 143.2), (-36, 145), (-48, 146.6), (-60, 147), (-72, 146.4),
        (-82, 145.4), (-90, 147.4), (-97, 146.4), (-102, 140), (-105.5, 129)]
NEWY = [(112.5, 50), (80, 50), (50, 51), (35, 52), (20, 55), (5, 60), (-15, 63), (-35, 64), (-50, 64), (-62, 65.5),
        (-72, 69), (-82, 76), (-90, 86), (-97, 98), (-105.5, 109)]
NEWN = [(112.5, 2.), (80, 2.1), (50, 2.2), (30, 2.32), (12, 2.5), (0, 2.58), (-14, 2.56), (-28, 2.38), (-44, 2.14),
        (-60, 2.04), (-76, 2.04), (-92, 2.14), (-105.5, 2.2)]
lerp_ = lambda a, b, t: a + (b - a) * t

def g(x, a, s):
    return np.exp(-((x - a) / s)**2)

def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def table(T, s=3.5):
    """a smooth curve through a table"""
    T = np.array(T, float)[::-1]
    q = np.arange(T[0, 0] - 12, T[-1, 0] + 12.1, .5)
    v = PC(T[:, 0], T[:, 1])(np.clip(q, T[0, 0], T[-1, 0]))
    k = np.exp(-.5 * (np.arange(-24, 25) * .5 / s)**2)
    k /= k.sum()
    v = np.convolve(np.pad(v, 24, mode='reflect', reflect_type='odd'), k, 'valid')
    return lambda z: np.interp(z, q, v)

_ks = lambda T: [(z * KS if z < 0 else z, v) for z, v in T]
NEWW, NEWF, NEWY, NEWN = map(_ks, (NEWW, NEWF, NEWY, NEWN))
RW, RF, RY, RN = (table(t, 2.5) for t in (RAWW, RAWF, RAWY, RAWN))
NW, NF, NY, NN = (table(t, 4.) for t in (NEWW, NEWF, NEWY, NEWN))
MW_ = 20.8

class Face:
    EX, EZ = 33.2, .4
    BALL = (22.7, 16.8, 18.4)
    BY = 118.5
    TURN = .24
    XI, XO = 15.7, 51.9
    MW = 20.8
    IR = 8.7
    UPU = [(0, -2.9), (.05, -.7), (.13, 1.6), (.26, 4.2), (.40, 5.7), (.54, 6.15), (.67, 5.95), (.79, 5.3), (.89, 4.3),
           (.955, 3.4), (1, 2.3)]
    LOU = [(0, -2.9), (.07, -3.9), (.18, -4.8), (.33, -5.6), (.49, -6.0), (.64, -5.6), (.77, -4.4), (.87, -2.6),
           (.945, -.4), (1, 2.3)]
    _u = LTOP - SEAM
    _l = LBOT - SEAM
    LIPUP = [(0, SEAM + _u), (.10, SEAM + _u * 1.06), (.215, SEAM + _u * 1.17), (.34, SEAM + _u * 1.08),
             (.48, SEAM + _u * .87), (.62, SEAM + _u * .62), (.74, SEAM + _u * .38), (.85, SEAM + _u * .16),
             (.93, SEAM), (1, SEAM - .7)]
    LIPLO = [(0, SEAM + _l), (.26, SEAM + _l * .95), (.50, SEAM + _l * .77), (.70, SEAM + _l * .50),
             (.85, SEAM + _l * .25), (.95, SEAM + _l * .12 - .2), (1, SEAM - .9)]
    LINEU = [(0, SEAM - .3), (.13, SEAM - .1), (.26, SEAM + .35), (.40, SEAM + .6), (.55, SEAM + .4), (.75, SEAM - .1),
             (.92, SEAM - .65), (1, SEAM - .8)]
    LINEL = [(0, SEAM + .3), (.26, SEAM + .85), (.45, SEAM + 1.), (.70, SEAM + .3), (.92, SEAM - .65), (1, SEAM - .8)]
    UC = {
        7: 0, 6: .022, 5: .055, 4: .115, 3: .225, 2: .355, 1: .49, 0: .62, 27: .74, 26: .84, 25: .91, 24: .955,
        23: .985, 22: 1
    }
    LC_ = {
        7: 0, 8: .02, 9: .05, 10: .10, 11: .16, 12: .25, 13: .37, 14: .49, 15: .61, 16: .73, 17: .83, 18: .90, 19: .945,
        20: .975, 21: .992, 22: 1
    }

    def __init__(s, W, F, FG, VT, FT, p):
        s.W = W
        s.F = F
        s.FG = FG
        s.p = p
        ez = p['l-eye'][2]
        s.ez = ez
        s.R = (W - (0, 0, ez)) * 1000 * np.array([1, -1, 1])
        s.body = [i for i in range(len(F)) if FG[i] == 'body']
        s.head = [i for i in s.body if W[F[i], 2].min() > 1.36 and np.abs(W[F[i], 0]).max() < .13]
        s.ids = np.array(sorted({j
                                 for i in s.head
                                 for j in F[i]}))
        s.ear = set()
        s.inmouth = {j
                     for i in s.head
                     for j in F[i] if (lambda t: t[0] > .74 and t[1] < .145)(VT[FT[i]].mean(0))}
        d, m = cKDTree(s.R).query(s.R * np.array([-1, 1, 1]))
        s.mir = m
        ids = s.ids
        mp = -np.ones(len(s.R), int)
        mp[ids] = np.arange(len(ids))
        Q = [F[i] for i in s.head]
        s.mp = mp
        s.T = np.array([(mp[q[0]], mp[q[k]], mp[q[k + 1]]) for q in Q
                        for k in (1, 2)] + [(mp[q[1]], mp[q[2]], mp[q[3]])
                                            for q in Q] + [(mp[q[0]], mp[q[1]], mp[q[3]]) for q in Q])
        s.rings()

    def rings(s):
        """the mesh is woven round the eyes and the mouth: follow the threads"""
        nb = {}
        fc = {}
        for i in s.head:
            q = s.F[i]
            for a, b in zip(q, q[1:] + q[:1]):
                nb.setdefault(a, set()).add(b)
                nb.setdefault(b, set()).add(a)
            for a in q:
                fc.setdefault(a, []).append(set(q))

        def on(b, a):
            c = [n for n in nb[b] if n != a and not any(a in f and n in f for f in fc[b])]
            return c[0] if len(c) == 1 else None

        def loop(a, b):
            L = [a, b]
            while True:
                c = on(L[-1], L[-2])
                assert c is not None and len(L) < 90
                if c == L[0]:
                    return L
                L.append(c)

        s.nb = nb
        E = [
            loop(a, b)
            for a, b in ((7747, 7748), (13353, 13352), (6784, 6785), (11466, 11465), (6786, 6787), (6788, 6789),
                         (11514, 11515), (6873, 6874), (6929, 6930), (6946, 6947), (6952, 6953))
        ]
        c0 = [7747, 13353]
        while len(c0) < 11:
            c0.append(on(c0[-1], c0[-2]))
        s.eye = [L[L.index(c):] + L[:L.index(c)] for L, c in zip(E, c0)]
        s.lip = [
            loop(a, b)[:12] + loop(c, d)[:8][::-1]
            for a, b, c, d in ((474, 7229, 493, 7242), (468, 7224, 494, 7243), (509, 7257, 513, 7260),
                               (467, 7223, 495, 7244), (466, 7222, 496, 7245), (455, 7214, 492, 7241),
                               (362, 7118, 5337, 11940), (5342, 11945, 491, 7240))
        ]
        # the inside of the sockets lies behind the first ring
        seen = set(s.eye[1])
        st = [j for j in s.eye[0]]
        s.socket = set(st)
        while st:
            a = st.pop()
            for b in nb[a]:
                if b not in seen and b not in s.socket:
                    s.socket.add(b)
                    st.append(b)
        seen = set(s.lip[1])
        st = [j for j in s.lip[0] if True] + [s.mir[j] for j in s.lip[0]]
        seen |= {s.mir[j]
                 for j in s.lip[1]}
        edge = set(st)
        s.inside = set()
        while st:
            a = st.pop()
            for b in nb[a]:
                if b not in seen and b not in s.inside and b not in edge:
                    s.inside.add(b)
                    st.append(b)
        s.socket |= {s.mir[j] for j in s.socket}
        s.inmouth |= s.inside

    def maps(s):
        """first the large proportions: every level of the head keeps its features, but takes a new outline"""
        R = s.R
        kn = [-190, -150, -125, -100, -88, -77.5, -61.5, -45, -30.5, -12, 0, 18, 40, 63, 82, 103.1]
        kt = [
            -209.7, -169.7, -138.5, MENT + 1.1,
            lerp(POG, MENT, .0) + .5,
            lerp(LBOT, SULC, .75), SEAM, BASE - .4, TIP - .4, -12.2, 0, 19.5, 42.5, 68, 88.5, 112.5
        ]
        z0 = R[:, 2]
        z = PC(kn, kt)(np.clip(z0, -190, 103.1))
        sup = lambda u, v, n: (np.maximum(u, 0)**n + np.maximum(v, 0)**n)**(1 / n)
        W0, F0, Y0, N0 = RW(z0), RF(z0), RY(z0), RN(z0)
        W1, F1, Y1, N1 = NW(z), NF(z), NY(z), NN(z)
        bk0 = np.interp(z0, [-100, -60, -30, 0, 30, 60, 80, 103], [-9, -9, -27, -39, -42, -32, -16, 20])
        bk1 = np.interp(z0, [-100, -60, -30, 0, 30, 60, 80, 103], [-9, -9, -28, -41, -45, -35, -19, 18])
        x = np.abs(R[:, 0])
        y = R[:, 1]
        fr = y >= Y0
        d0 = np.where(fr, F0 - Y0, Y0 - bk0)
        d1 = np.where(fr, F1 - Y1, Y1 - bk1)
        n0 = np.where(fr, N0, 2.)
        n1 = np.where(fr, N1, 2.)
        u = x / W0
        v = np.abs(y - Y0) / np.maximum(d0, 1)
        rho = sup(u, v, n0)
        un = u**(n0 / 2)
        vn = v**(n0 / 2)
        h = np.hypot(un, vn) + 1e-9
        sn, cs = un / h, vn / h
        X = W1 * rho * sn**(2 / n1) * np.sign(R[:, 0])
        Y = Y1 + np.where(fr, 1, -1) * d1 * rho * cs**(2 / n1)
        az = np.arctan2(x, y - 30)
        nk = sm(-52, -92, z0) * sm(.55, 1.05, az)
        nk = np.maximum(nk, sm(-99, -112, z0))
        nk = np.maximum(nk,
                        sm(-60, -84, z0) * (y < 40))
        nx = R[:, 0] * np.interp(z0, [-190, -150, -120, -60], [1, .97, .93, .93])
        X = X * (1 - nk) + nx * nk
        Y = Y * (1 - nk) + y * nk
        return np.stack([X, Y, z], 1)

    def solve(s, X, con, wt=1e3):
        """move the constrained points; everything between follows with as little bending as it can. con: point -> (where, weight for each axis)"""
        ids = s.ids
        T = s.T
        V = X[ids]
        n = len(ids)
        I = []
        J = []
        C = []
        if not hasattr(s, 'B'):
            for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
                u = V[T[:, a]] - V[T[:, c]]
                w = V[T[:, b]] - V[T[:, c]]
                ct = (u * w).sum(1) / np.maximum(np.linalg.norm(np.cross(u, w), axis=1), 1e-3)
                ct = np.clip(ct, .02, 12) * .25
                I += [T[:, a], T[:, b]]
                J += [T[:, b], T[:, a]]
                C += [ct, ct]
            A = sp.csr_matrix((np.concatenate(C), (np.concatenate(I), np.concatenate(J))), (n, n))
            L = sp.diags(np.asarray(A.sum(1)).ravel()) - A
            ar = np.zeros(n)
            q = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 12
            for k in range(3):
                ar += np.bincount(T[:, k], q, n)
            s.B = L @ sp.diags(1 / np.maximum(ar, 1e-3)) @ L
        W = np.zeros((n, 3))
        D = np.zeros((n, 3))
        for j, (t, w) in con.items():
            w = np.broadcast_to(np.asarray(w, float), (3, ))
            t = np.where(w > 0, np.asarray(t, float), 0)
            W[s.mp[j]] += w * wt
            D[s.mp[j]] += w * wt * (t - np.where(w > 0, X[j], 0))
        d = np.zeros((n, 3))
        for k in range(3):
            d[:, k] = sl.splu((s.B + sp.diags(W[:, k])).tocsc()).solve(D[:, k])
        Y = X.copy()
        Y[ids] += d
        return Y

    def sym(s, con):
        o = dict(con)
        for j, (t, w) in con.items():
            m = s.mir[j]
            if m != j:
                o[m] = (np.asarray(t) * (-1, 1, 1), w)
        return o

    # ---- the skin of the face as one smooth hill, without lids or lips
    def skin(s, x, z):
        """how far forward the skin of her face lies at a place seen from the front"""
        x = np.abs(np.asarray(x, float))
        z = np.asarray(z, float)
        w, F1, Y1, n = NW(z), NF(z), NY(z), NN(z)
        e = Y1 + (F1 - Y1) * np.maximum(1 - np.minimum(x / w, .9995)**n, 0)**(1 / n)
        nose = np.interp(z, PROFILE[::-1, 0], PROFILE[::-1, 1]) - NF(z)
        nose = nose * sm(BASE + 3.8, TIP + 2.2, z) * sm(20, 9, z)
        wn = np.interp(z, [BASE + 3.8, TIP + .2, TIP * .7, -12, 0, 10, 20], [10.4, 9.8, 8.4, 7.5, 7.4, 8.4, 10.5])
        q = e + nose * np.exp(-(x / wn)**2.3) + 2.7 * g(x, 42, 14) * g(z, -22, 11) - 1.4 * g(x, 45, 13) * g(
            z, -52 * KS, 14) - .8 * g(x, 21, 8) * g(z, -32 * KS, 12) - .8 * g(x, MW_ + 8, 8) * g(z, SEAM, 10) - .7 * g(
                x, 14, 8) * g(z, 10, 8) + .7 * g(x, 26, 16) * g(z, 17, 7) + 1.0 * g(x, 46, 9) * g(z, 14, 7) + .9 * g(
                    x, 21, 9) * g(z, -13, 8)
        zc, yc = PROFILE[::-1, 0], PROFILE[::-1, 1]
        k = (zc < SULC + 1.) | (zc > lerp(BASE, LTOP, .40) - .2)
        mz = np.interp(z, zc[k], yc[k]) - NF(z)
        mz = mz * sm(BASE + 2.2, BASE - 1.8, z) * sm(MENT + 5, POG + 5, z)
        q = q + mz * np.exp(-(x / np.interp(z, [POG + 1, LBOT + 2, LTOP + 2, BASE + 1], [15.5, 20.5, 18., 13.5]))**2.4)
        # round the eyes it leans in to meet the lids
        d, up = s.eyedist(x, z)
        b = s.ball(np.clip(x, s.XI - .5, s.XO + .5), np.clip(z, -9., 14.))
        c = sm(0, 7, np.minimum(x - s.XI + 1.5, s.XO - x + 2.))
        h = np.where(up, 2.1, 1.55) * c + .7 * (1 - c)
        reach = np.where(up, 11., 15. + 8. * g(x, 20, 11)) * c + (8. + 4. * g(x, 12, 8) * (1 - up)) * (1 - c)
        o = lerp_(b + h + .10 * np.minimum(d, 6), q, sm(2.0 * c - .6 * (1 - c), reach, d))
        b2 = s.ball(x, z) + 1.1
        inn = np.hypot((x - s.EX - .3) / 21.4, (z - s.EZ) / 18.2) < 1
        o2 = np.where(inn, b2, 0.)
        t = np.clip(o - o2, -2, 2)
        return np.where(o - o2 > 2, o, o2 + (t + 2)**2 / 8)

    def eyedist(s, x, z):
        """how far a place lies outside the opening of the eye, and whether it is above it"""
        if not hasattr(s, '_et'):
            u = np.linspace(0, 1, 200)
            a = np.stack(s.lidline(True, u), 1)
            b = np.stack(s.lidline(False, u), 1) - (0, 1.0)
            s._ea, s._eb = a, b
            s._et = cKDTree(np.vstack([a, b]))
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        d, i = s._et.query(np.stack([x, z], -1).reshape(-1, 2))
        d = d.reshape(x.shape)
        zu = np.interp(x, s._ea[:, 0], s._ea[:, 1])
        zl = np.interp(x, s._eb[:, 0], s._eb[:, 1])
        ins = (x > s.XI) & (x < s.XO) & (z < zu) & (z > zl)
        mid = np.interp(x, [s.XI, s.XO], [-2.9, 2.3])
        return np.where(ins, 0, d), z > mid

    # ---- the eyes
    def ball(s, x, z):
        """front of the eyeball: a little flattened, and turned outwards"""
        a, b, c = s.BALL
        t = s.TURN
        dx = np.asarray(x, float) - s.EX
        w = np.clip(1 - ((np.asarray(z, float) - s.EZ) / c)**2, .02, 1)
        ct, st = np.cos(t), np.sin(t)
        A = (st / a)**2 + (ct / b)**2
        B = -2 * dx * ct * st * (1 / a**2 - 1 / b**2)
        C = dx**2 * ((ct / a)**2 + (st / b)**2) - w
        return s.BY + (-B + np.sqrt(np.maximum(B * B - 4 * A * C, 1e-6))) / (2 * A)

    def lidline(s, up, u):
        T = np.array(s.UPU if up else s.LOU)
        return s.XI + (s.XO - s.XI) * np.asarray(u, float), PC(T[:, 0], T[:, 1])(u)

    def eyes(s, con):
        for up, cols in ((True, s.UC), (False, s.LC_)):
            for c, u in cols.items():
                if not up and c in (7, 22):
                    continue
                x, z = s.lidline(up, u)
                e = .012
                xa, za = s.lidline(up, min(1, u + e))
                xb, zb = s.lidline(up, max(0, u - e))
                t = np.array([xa - xb, za - zb])
                t /= np.linalg.norm(t) + 1e-9
                n = np.array([-t[1], t[0]]) * (1 if up else -1)
                k = np.clip(min(u, 1 - u) / .16, 0, 1)
                side = np.array([-1., -.12]) if u < .5 else np.array([1., .10])
                n = n * k + side * (1 - k)
                n /= np.linalg.norm(n)
                cr = np.interp(u, [0, .12, .3, .5, .7, .9, 1], [.50, .80, .95, 1, 1.05, 1.0, .75])
                w = np.interp(min(u, 1 - u), [0, .03, .22], [.25, .45, 1.])
                q = lambda d: (x + n[0] * d, z + n[1] * d)
                if up:
                    fr = [(1.4, .10), (.35 * w, .12), (0, 1.30), (.95 * w, 1.45), (2.0 * cr, 1.40), (3.0 * cr, .95),
                          (3.75 * cr, None), (5.0 * cr, None)]
                else:
                    fr = [(2.2 * w, .10), (0., .14), (1.0 * w, 1.25), (1.9 * w, 1.40), (3.0 * w, 1.5), (4.2 * w, None),
                          (5.6 * w, None), (7.2, None)]
                if c in (7, 22):
                    fr = [(1.2, -.3), (.3, .1), (0, .8), (.8, None), (1.6, None), (2.5, None), (3.5, None), (4.7, None)]
                for r, (d, h) in enumerate(fr):
                    a, b = q(d)
                    sk = float(s.skin(a, b))
                    bl = float(s.ball(np.clip(a, s.XI - .5, s.XO + .5), b)) + h if h is not None else sk
                    if r > 2:
                        bl = lerp_(sk, bl, k)
                    if r < 7:
                        con[s.eye[r][c]] = ((a, bl, b), (1, 1, 1) if r < 6 else (.004, .01, .004))
        return con

    # ---- the mouth
    def mouth(s, con):
        R = s.R
        f = lambda T, t: PC(np.array(T)[:, 0], np.array(T)[:, 1])(np.clip(t, 0, 1))
        cy = dict(zip(CL, PROFILE[:, 1]))
        yc = float(s.skin(s.MW, SEAM)) - 1.8
        for k, L in enumerate(s.lip[:6]):
            xc = lerp_(s.MW - .5, s.MW + .7, k / 5)
            for c, j in enumerate(L):
                up = c <= 11
                t = min(R[j, 0] / R[L[11], 0], 1.)
                fr = (0, .17, .35, .57, .80, 1.)[k] if up else (0, .10, .27, .50, .77, 1.)[k]
                z = f(s.LINEU if up else s.LINEL, t) * (1 - fr) + f(s.LIPUP if up else s.LIPLO, t) * fr
                y0 = cy[L[0] if up else L[19]]
                con[j] = ((xc * t, y0 - (y0 - yc) * t**1.95, z), (1, 1, 1))
        return con

    # ---- the nose: the one that was there, made smaller and set on the new ridge
    def nose(s, con):
        R = s.R
        zc = np.array([R[j, 2] for j in CL])
        o = np.argsort(zc)
        f = lambda k: PC(np.unique(zc[o]), np.array([PROFILE[o, k][zc[o] == q].mean() for q in np.unique(zc[o])]))
        fz, fy = f(0), f(1)
        yc = PC(np.unique(zc[o]), np.array([R[np.array(CL)[o], 1][zc[o] == q].mean() for q in np.unique(zc[o])]))
        s.noseset = set()
        for j in s.ids:
            x, y, z = R[j]
            if x <= .05 or x > 16.8 or not -45.5 < z < -3 or j in s.inmouth:
                continue
            b0 = RY(z) + (RF(z) - RY(z)) * (1 - (x / RW(z))**RN(z))**(1 / RN(z))
            if y < b0 - 3.5 and not (x < 14 and z < -24 and y > 112):
                continue
            k = np.interp(z, [-45, -38, -31, -20, -8, 0], [.92, .82, .77, .77, .84, .95])
            X = x * k
            Z = float(fz(z))
            drop = (float(yc(z)) - y)
            Y = float(fy(z)) - drop * np.interp(z, [-40, -30, -10, 0], [.92, .90, .95, 1.0])
            wt = .05 * (1 - sm(10., 16.5, x)) * sm(-14, -25, z)
            if wt > .001:
                con.setdefault(j, ((X, Y, Z), (wt, wt, wt)))
            if wt > .03:
                s.noseset.add(j)
        return con

    def build(s, n=4, verbose=False):
        X0 = s.maps()
        con = {}
        for j, (z, y) in zip(CL, PROFILE):
            con[j] = ((0, y, z), (1, 1, 1))
        s.mouth(con)
        s.eyes(con)
        s.nose(con)
        con = s.sym(con)
        hard = set(con)
        s.noseset |= {s.mir[j]
                      for j in s.noseset}
        for j in s.ids:
            if (X0[j, 2] < -134 or X0[j, 1] < 25) and j not in con:
                con[j] = (X0[j], (.05, .05, .05))
        # the hollow of the mouth is folded up small behind the lips
        for j in s.inmouth:
            if j in con:
                continue
            x, y, z = s.R[j]
            q = np.array([x * .60, 147 - (136.5 - y) * .55, SEAM - .4 + (z + 61.7) * .50])
            q[1] = min(q[1],
                       float(s.skin(q[0], q[2])) - 3.5)
            con[j] = (q, (.05, .05, .05))
        part = {
            j: (con[j][0], float(np.max(con[j][1])))
            for j in con
            if j not in s.noseset and 0 < np.max(con[j][1]) <= .03 and X0[j, 2] > SEAM - 6 and j not in s.inmouth
        }
        free = [
            j for j in s.ids if (j not in con or j in part) and j not in s.socket and j not in s.ear and
            j not in s.inmouth and X0[j, 2] < 60 and X0[j, 2] > MENT + 6 and X0[j, 1] > 60
        ]
        Y = X0
        for it in range(n):
            Y = s.solve(X0, con)
            for j in free:
                x, _, z = Y[j]
                u = abs(x) / NW(z)
                w = .03 * (1 - sm(.78, .93, u)) * sm(MENT + 6, MENT + 15, z) * (1 - sm(45, 60, z))
                if j in s.noseset:
                    continue
                if w > 1e-4:
                    if j in part:
                        t0_, w0_ = part[j]
                        con[j] = (
                            np.array([t0_[0], (t0_[1] * w0_ + float(s.skin(x, z)) * w) / (w0_ + w),
                                      t0_[2]]), (w0_, w0_ + w, w0_))
                    else:
                        con[j] = ((0, float(s.skin(x, z)), 0), (0, w, 0))
        for k in range(5):
            P = Y.copy()
            for j, w in s.softspots(Y):
                P[j] = Y[j] * (1 - w) + np.mean([Y[b] for b in s.nb[j]], 0) * w
            Y = P
        s.X = Y
        return Y

    def softspots(s, Y):
        """places where the skin should be quieter: beside the nose, and above the lip"""
        fix = {j for L in s.eye[:7] for j in L} | {j for L in s.lip[:6] for j in L} | set(CL)
        fix |= {s.mir[j]
                for j in fix}
        o = []
        canth = {L[c]
                 for L in s.eye[4:9]
                 for c in (6, 7, 8)}
        canth |= {s.mir[j]
                  for j in canth}
        for j in s.ids:
            x, y, z = Y[j]
            ax = abs(x)
            if j in canth:
                o.append((j, .55))
                continue
            if j in fix or j in s.inmouth or j in s.socket or y < 128 or not (LTOP < z < -8 and ax < 28):
                continue
            w = .5 * g(ax, 15.5, 4.4) * g(z, TIP + 6, 10) + .45 * g(ax, 9, 8) * g(z, lerp(BASE, LTOP, .62), 2.6)
            if w > .03:
                o.append((j, min(w, .6)))
        return o

    def out(s, X):
        Y = X / 1000 * np.array([1, -1, 1])
        Y[:, 2] += YZ
        return Y
