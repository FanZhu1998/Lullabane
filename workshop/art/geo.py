# small tools for shapes: grids, tubes, rings, curves
import numpy as np

rng = np.random.default_rng(7)

def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

class Part:
    """a named piece of geometry: V (n,3) F quads/tris UV per-vertex, layer (texture), tint, weights {bone:(n,)}"""
    def __init__(s, name, V, F, UV, lay=0, tint=(1, 1, 1), W=None, two=False, glow=0.):
        s.name = name
        s.V = np.asarray(V, float)
        s.F = [tuple(int(i) for i in f) for f in F]
        s.UV = np.asarray(UV, float)
        s.lay = lay
        s.tint = np.broadcast_to(np.asarray(tint, float), (len(s.V), 3)).copy()
        s.W = W or {}
        s.two = two
        s.glow = np.broadcast_to(np.asarray(glow, float), (len(s.V), )).copy()

def grid(P, closed=False, uscale=1., vscale=1., flip=False):
    """P[n,m,3] -> V,F,UV. closed: wraps in m (duplicated seam for uv)"""
    if closed:
        P = np.concatenate([P, P[:, :1]], 1)
    n, m, _ = P.shape
    V = P.reshape(-1, 3)
    F = []
    for i in range(n - 1):
        for j in range(m - 1):
            a = i * m + j
            q = (a, a + 1, a + m + 1, a + m)
            F.append(q[::-1] if flip else q)
    du = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)
    dv = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)
    u = np.concatenate([[0], np.cumsum(du)]) * uscale
    v = np.concatenate([[0], np.cumsum(dv)]) * vscale
    if closed and uscale:
        k = max(1, round(u[-1]))
        u = u / u[-1] * k
    UV = np.stack(np.broadcast_arrays(u[None, :], v[:, None]), 2).reshape(-1, 2)
    return V, F, UV

def ring(c, ax, ay, m, ph=0.):
    t = np.linspace(0, 2 * np.pi, m, endpoint=False) + ph
    return np.asarray(c) + np.outer(np.cos(t), ax) + np.outer(np.sin(t), ay)

def frame(d, up=(0, 0, 1)):
    d = np.array(d, float)
    d = d / np.linalg.norm(d)
    u = np.array(up, float)
    if abs(d @ u) > .97:
        u = np.array([0, 1., 0]) if abs(d[1]) < .9 else np.array([1., 0, 0])
    x = np.cross(u, d)
    x /= np.linalg.norm(x)
    y = np.cross(d, x)
    return x, y, d

def tube(path, rad, m=8, uscale=1., vscale=1., flat=1., up=(0, 0, 1), caps=True, twist=0.):
    path = np.asarray(path, float)
    n = len(path)
    rad = np.broadcast_to(rad, (n, ))
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    x, y, _ = frame(T[0], up)
    R = []
    for i in range(n):
        x = x - T[i] * (x @ T[i])
        x /= np.linalg.norm(x) + 1e-9
        y = np.cross(T[i], x)
        a = twist * i / max(1, n - 1)
        xx = x * np.cos(a) + y * np.sin(a)
        yy = -x * np.sin(a) + y * np.cos(a)
        R.append(ring(path[i], xx * rad[i], yy * rad[i] * flat, m))
    V, F, UV = grid(np.array(R), True, uscale, vscale, flip=True)
    if caps:
        for k, i in ((0, 0), (n - 1, 1)):
            c = len(V)
            V = np.vstack([V, path[k]])
            UV = np.vstack([UV, UV[k * (m + 1)]])
            b = k * (m + 1)
            for j in range(m):
                F.append((c, b + j, b + j + 1) if i == 0 else (c, b + j + 1, b + j))
    return V, F, UV

def catmull(P, n):
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0,
                    len(P) - 1 - 1e-9, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f**3)

def noise1(x, seed=0):
    r = np.random.default_rng(seed)
    t = r.uniform(-1, 1, 4096)
    x = np.asarray(x, float)
    i = np.floor(x).astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return t[i % 4096] * (1 - f) + t[(i + 1) % 4096] * f

def join(parts):
    V = []
    F = []
    o = 0
    for p in parts:
        V.append(p.V)
        F += [tuple(i + o for i in f) for f in p.F]
        o += len(p.V)
    return np.vstack(V), F
