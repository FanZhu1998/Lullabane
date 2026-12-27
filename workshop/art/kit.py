# gothic construction kit. game space: x left/right, y up, z forward. everything returns nothing and adds to a Scene.
from geo import *
import json, base64
from pack import vnormals, Pack, q16
from where import MADE

PI = np.pi

def G(V):
    V = np.asarray(V, float)
    return np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)

def rotY(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

class T:
    """placement: scale, yaw, (optional tilt), then move"""
    def __init__(s, x=0, y=0, z=0, yaw=0, sc=1., pitch=0, roll=0):
        cp, sp = np.cos(pitch), np.sin(pitch)
        cr, sr = np.cos(roll), np.sin(roll)
        s.M = rotY(yaw) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, -sr, 0], [sr, cr, 0],
                                                                                       [0, 0, 1]])
        s.sc = np.broadcast_to(np.asarray(sc, float), (3, ))
        s.t = np.array([x, y, z], float)
        s.yaw = yaw

    def __call__(s, V):
        return (np.asarray(V, float) * s.sc) @ s.M.T + s.t

    def at(s, *p):
        return s(np.array([p]))[0]

ID = T()

class Scene:
    def __init__(s):
        s.beams = []
        s.parts = []
        s.lights = []
        s.flames = []
        s.floors = []
        s.walls = []
        s.extra = {}
        s.cur = None

    def add(
            s, V, F, UV, lay, tint=(1, 1, 1), glow=0., xf=ID, cut=False, fix=True, sway=0., name='', up=False,
            nobake=False, group=None):
        V = xf(V)
        F = [tuple(int(i) for i in f) for f in F]
        if fix and not cut:
            c = V.mean(0)
            vol = 0
            for f in F:
                a, b, d = V[f[0]] - c, V[f[1]] - c, V[f[2]] - c
                vol += a @ np.cross(b, d)
                if len(f) > 3:
                    e = V[f[3]] - c
                    vol += a @ np.cross(d, e)
            if up:
                a = [np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[1] for f in F]
                vol = sum(a)
            if vol < 0:
                F = [f[::-1] for f in F]
        p = Part(name, V, F, UV, lay, tint, two=cut, glow=glow)
        p.cut = cut
        p.sway = np.broadcast_to(np.asarray(sway, float), (len(V), )).copy()
        p.group = group or s.cur
        p.nobake = nobake
        s.parts.append(p)
        return p

    def light(s, p, col, power, rad=9., flame=None):
        s.lights.append((np.asarray(p, float), np.asarray(col, float) * power, rad))

    def shaft(s, p, t, r0, r1, col, k=1., side=None, asp=1., lay=-1, floor=1.):
        """light with an edge to it, from p toward t. lay: the layer whose picture it carries, -1 for leaves, -2 for light through moving water. k: how strong in the air; floor: how strong where it lands"""
        p, t = np.array(p, float), np.array(t, float)
        d = t - p
        L = np.linalg.norm(d)
        d /= L
        if side is None:
            side = np.cross(d, (0, 1, 0) if abs(d[1]) < .98 else (0, 0, 1))
        side = np.array(side, float)
        side -= d * (side @ d)
        side /= np.linalg.norm(side)
        s.beams.append([
            *np.round(p, 3).tolist(), *np.round(d, 4).tolist(),
            round(float(L) * 1.06, 3), *np.round(side, 4).tolist(), r0, r1,
            round(float(asp), 3), *[round(float(c), 3) for c in col], k, floor, lay
        ])

    def window(s, x, y, z, yaw, w, h, col, k=1., pitch=.62, ln=11., grow=1.45, lay='glass', floor=1.):
        """moonlight through a glazed window, leaning into the room (local +z)"""
        M = rotY(yaw)
        d = M @ np.array([0, -np.sin(pitch), np.cos(pitch)])
        c = np.array([x, y + h * .5, z], float)
        s.shaft(
            c, c + d * ln / 1.06, w * .96, w * grow, col, k, M @ np.array([1., 0, 0]), h * .5 / w * np.cos(pitch), lay,
            floor)

    def flame(s, p, size=.16, kind=0):
        s.flames.append([*np.round(p, 3).tolist(), round(size, 3), kind])

    # colliders -------------------------------------------------------------
    def disc(s, x, z, y, r, **k):
        s.floors.append(dict(t='d', x=x, z=z, y=y, r=r, **k))

    def rect(s, x, z, y, hx, hz, yaw=0., y1=None, **k):
        s.floors.append(dict(t='r', x=x, z=z, y=y, hx=hx, hz=hz, yaw=yaw, **({} if y1 is None else {'y1': y1}), **k))

    def post(s, x, z, r, y=0., h=4.):
        s.walls.append(dict(t='c', x=round(x, 3), z=round(z, 3), r=r, y=y, h=h))

    def wall(s, x, z, hx, hz, yaw=0., y=0., h=6.):
        s.walls.append(dict(t='b', x=round(x, 3), z=round(z, 3), hx=hx, hz=hz, yaw=yaw, y=y, h=h))

WARM = (1., .50, .18)
GREEN = (.45, 1., .62)
COLD = (.45, .62, 1.)
RED = (1., .10, .12)

# ---------- basic solids ----------
def box(S, cx, cy, cz, hx, hy, hz, lay, xf=ID, tint=(1, 1, 1), uv=.42, bev=0., seg=None, glow=0., skip=()):
    """box with uv by metres; seg = max edge length for baked light"""
    seg = seg or 1.2
    c = np.array([cx, cy, cz], float)
    for ax in range(3):
        for sg in (-1, 1):
            if (ax, sg) in skip:
                continue
            u, v = [a for a in range(3) if a != ax]
            H = [hx, hy, hz]
            nu, nv = max(1, int(np.ceil(2 * H[u] / seg))), max(1, int(np.ceil(2 * H[v] / seg)))
            P = np.zeros((nv + 1, nu + 1, 3))
            a = np.linspace(-1, 1, nu + 1)
            b = np.linspace(-1, 1, nv + 1)
            P[..., ax] = sg * H[ax]
            bu = 1 - bev / max(H[u], 1e-6)
            bv = 1 - bev / max(H[v], 1e-6)
            P[..., u] = a[None, :] * H[u] * bu
            P[..., v] = b[:, None] * H[v] * bv
            V = (P + c).reshape(-1, 3)
            m = nu + 1
            F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(nv) for j in range(nu)]
            n = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
            F = [f[::-1] for f in F] if n[ax] * sg < 0 else F
            if ax == 1:
                UV = np.stack([V[:, 0], V[:, 2]], 1) * uv
            else:
                UV = np.stack([V[:, 2] if ax == 0 else V[:, 0], -V[:, 1]], 1) * uv
            S.add(V, F, UV, lay, tint, glow, xf, fix=False)
    if bev > 0:  # simple chamfer strips along vertical + top edges
        for sx in (-1, 1):
            for sz in (-1, 1):
                V = c + np.array([[sx * (hx), y * (hy - bev), sz * (hz - bev)]
                                  for y in (-1, 1)] + [[sx * (hx - bev), y * (hy - bev), sz * hz] for y in (-1, 1)])
                F = [(0, 1, 3, 2)]
                n = np.cross(V[1] - V[0], V[3] - V[0])
                F = [(0, 2, 3, 1)] if n[0] * sx + n[2] * sz < 0 else F
                S.add(
                    V, F,
                    np.stack([V[:, 0] + V[:, 2], -V[:, 1]], 1) * uv, lay,
                    np.array(tint) * 1.15, glow, xf, fix=False)
            for ax in (0, 2):
                s = sx
                if ax == 0:
                    V = c + np.array([[s * hx, hy - bev, -hz + bev], [s * hx, hy - bev, hz - bev],
                                      [s * (hx - bev), hy, hz - bev], [s * (hx - bev), hy, -hz + bev]])
                else:
                    V = c + np.array([[-hx + bev, hy - bev, s * hz], [hx - bev, hy - bev, s * hz],
                                      [hx - bev, hy, s * (hz - bev)], [-hx + bev, hy, s * (hz - bev)]])
                F = [(0, 1, 2, 3)]
                n = np.cross(V[1] - V[0], V[2] - V[0])
                F = [(3, 2, 1, 0)] if n[1] < 0 else F
                S.add(
                    V, F,
                    np.stack([V[:, 0] + V[:, 2], -V[:, 1]], 1) * uv, lay,
                    np.array(tint) * 1.15, glow, xf, fix=False)

def lathe(S, prof, lay, xf=ID, n=16, tint=(1, 1, 1), uv=1., flute=0., k=8, glow=0., arc=2 * PI, cap=True):
    """prof: [(r,y)] revolved"""
    a = np.linspace(0, arc, n, endpoint=arc < 2 * PI - 1e-6)
    P = np.array([[(r * (1 + flute * np.cos(k * t)) * np.cos(t), y, r * (1 + flute * np.cos(k * t)) * np.sin(t))
                   for t in a] for r, y in prof])
    V, F, UV = grid(P, arc >= 2 * PI - 1e-6, uv, uv)
    UV[:, 1] *= -1
    S.add(V, F, UV, lay, tint, glow, xf)

def tub(S, path, rad, lay, xf=ID, m=8, tint=(1, 1, 1), uv=1., flat=1., up=(0, 1, 0), glow=0., caps=True, sway=0.):
    V, F, UV = tube(path, rad, m, uv, uv, flat, up, caps)
    S.add(V, F, UV, lay, tint, glow, xf, sway=sway)

def polyprism(S, pts, y0, y1, lay, xf=ID, tint=(1, 1, 1), uv=.42, top=True, taper=1.):
    """extrude a convex-ish outline (x,z) upward"""
    P = np.asarray(pts, float)
    n = len(P)
    c = P.mean(0)
    Q = c + (P - c) * taper
    V = []
    F = []
    UV = []
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))])
    for i in range(n):
        j = (i + 1) % n
        b = len(V)
        V += [(P[i][0], y0, P[i][1]), (P[j][0], y0, P[j][1]), (Q[j][0], y1, Q[j][1]), (Q[i][0], y1, Q[i][1])]
        UV += [(L[i] * uv, -y0 * uv), (L[i + 1] * uv, -y0 * uv), (L[i + 1] * uv, -y1 * uv), (L[i] * uv, -y1 * uv)]
        F.append((b, b + 1, b + 2, b + 3))
    S.add(np.array(V), F, np.array(UV), lay, tint, 0., xf)
    if top:
        V = np.vstack([[c[0], y1, c[1]]] + [(q[0], y1, q[1]) for q in Q])
        F = [(0, i + 1, (i + 1) % n + 1) for i in range(n)]
        S.add(V, F, V[:, [0, 2]] * uv, lay, tint, 0., xf, up=True)

# ---------- ground ----------
def edge_noise(a, seed, amt):
    return amt * (
        .5 * np.sin(3 * a + seed) + .3 * np.sin(7 * a + 2.1 * seed) + .25 * np.sin(13 * a + .7 * seed) +
        .18 * np.sin(23 * a + seed * 3))

def underside(S, ring_, y, depth, seed, lay='rock', tint=(1, 1, 1)):
    n = len(ring_)
    c = ring_.mean(0)
    r = np.random.default_rng(abs(int(seed)))
    R = [ring_]
    K = 5
    for k in range(1, K + 1):
        t = k / K
        q = c + (ring_ - c) * (1 - t)**.75 * (
            1 + .16 * np.interp(np.arange(n), np.linspace(0, n, 9), np.append(r.normal(size=8), 0), period=n)[:, None])
        q = q.copy()
        q[:, 1] = y - depth * t**1.15 * (
            1 + .28 * np.interp(np.arange(n), np.linspace(0, n, 12), np.append(r.uniform(-1, 1, 11), 0), period=n) *
            (t < 1))
        R.append(q)
    V, F, UV = grid(np.array(R), True, .25, .25)
    S.add(V, F, UV, lay, tint)

def disc_floor(
        S, x, z, y, R, lay='cobble', curb='flag', seed=1, rough=0., depth=5., uv=.33, step=.75, walk=True,
        tint=(1, 1, 1), cw=.55, ch=.14, holes=None):
    """round terrace, optionally broken at the rim, with a kerb and a hanging root of rock"""
    na = int(max(18, 2 * PI * R / step))
    nr = int(max(2, R / step))
    a = np.linspace(0, 2 * PI, na, endpoint=False)
    rim = R + edge_noise(a, seed, rough * R) * 1.
    P = []
    for i in range(nr + 1):
        t = i / nr
        q = rim * t
        P.append(np.stack([x + np.cos(a) * q, np.full(na, y), z + np.sin(a) * q], 1))
    V, F, UV = grid(np.array(P), True)
    S.add(V, F, V[:, [0, 2]] * uv, lay, tint, up=True)
    if curb:
        r0 = rim - cw * .5
        r1 = rim + cw * .5
        ks = [(r0, y - .02), (r0 + .03, y + ch), (r1 - .03, y + ch), (r1, y + ch - .05), (r1, y - .45),
              (r1 - .12, y - .60)]
        P = [np.stack([x + np.cos(a) * q, np.full(na, h), z + np.sin(a) * q], 1) for q, h in ks]
        V, F, UV = grid(np.array(P), True, .42, .42)
        S.add(V, F, UV, curb, tint)
    else:
        r1 = rim
    ring_ = np.stack([x + np.cos(a) * (r1 - .1), np.full(na, y - .4), z + np.sin(a) * (r1 - .1)], 1)
    underside(S, ring_, y - .4, depth, seed)
    if walk:
        S.disc(x, z, y, R + cw * .3 - abs(rough) * R * .35)

def rect_floor(
        S, x, z, y, hx, hz, lay='flag', yaw=0., uv=.33, step=.8, rough=0., seed=1, depth=3., edge='flag', walk=True,
        tint=(1, 1, 1), y1=None, thick=.35, under=True):
    xf = T(x, 0, z, yaw)
    nx, nz = max(1, int(2 * hx / step)), max(1, int(2 * hz / step))
    r = np.random.default_rng(abs(int(seed)))
    X = np.linspace(-hx, hx, nx + 1)
    Z = np.linspace(-hz, hz, nz + 1)
    P = np.zeros((nz + 1, nx + 1, 3))
    P[..., 0] = X
    P[..., 2] = Z[:, None]
    P[..., 1] = y if y1 is None else lerp(y, y1, (Z[:, None] + hz) / (2 * hz))
    if rough:
        P[:, 0, 0] += r.uniform(-.2, 1, nz + 1) * rough
        P[:, -1, 0] -= r.uniform(-.2, 1, nz + 1) * rough
        P[0, :, 2] += r.uniform(-.2, 1, nx + 1) * rough
        P[-1, :, 2] -= r.uniform(-.2, 1, nx + 1) * rough
    V, F, UV = grid(P)
    S.add(V, F, xf(V)[:, [0, 2]] * uv if yaw == 0 else V[:, [0, 2]] * uv, lay, tint, xf=xf, up=True)
    ed = np.concatenate([P[0, :], P[1:, -1], P[-1, -2::-1], P[-2:0:-1, 0]])
    lo = ed.copy()
    lo[:, 1] -= thick
    V, F, UV = grid(np.array([ed, lo]), True, .42, .42)
    S.add(V, F, UV, edge, tint, xf=xf)
    if under:
        underside(S, xf(lo), lo[:, 1].mean(), depth, seed)
    if walk:
        S.rect(x, z, y, hx - (rough * .3), hz - (rough * .3), yaw, y1)

def stairs(S, x, z, y0, y1, w, ln, yaw=0., n=None, lay='flag', side='wall'):
    n = n or max(2, int(abs(y1 - y0) / .2))
    xf = T(x, 0, z, yaw)
    for i in range(n):
        zc = -ln / 2 + (i + .5) * ln / n
        yy = lerp(y0, y1, (i + 1) / n)
        box(S, 0, yy - .35, zc, w / 2, .35, ln / n / 2 + .02, lay, xf, uv=.42, bev=.02, seg=1.4, skip=((1, -1), ))
    S.rect(x, z, y0, w / 2, ln / 2, yaw, y1)

# ---------- gothic stonework ----------
def pointed(w, h, n=11, k=1.0):
    """half-width w, springing at y=0, apex at y=h: points left->apex->right (x,y)"""
    # circle through (-w,0) with vertical tangent and (0,h): centre on y=0
    cx = (h * h - w * w) / (2 * w)
    R = w + cx
    a1 = np.arctan2(h, -cx) if cx > 0 else np.arctan2(h, -cx)
    a = np.linspace(PI, a1, n)
    L = np.stack([cx + R * np.cos(a), R * np.sin(a)], 1)
    L = L if abs(L[-1, 0]) < 1e-3 else L
    Rr = L[::-1] * [-1, 1]
    return np.vstack([L, Rr[1:]])

MOLD = [(0, .30), (.05, .30), (.09, .22), (.15, .22), (.19, .12), (.25, .12), (.29, .0),
        (.33, .0)]  # (outward, depth) half profile

def archmold(S, w, h, lay, xf=ID, s=1., tint=(1, 1, 1), depth=1., crockets=True, uv=.8, seg=12):
    A = pointed(w, h, seg)
    T_ = np.gradient(A, axis=0)
    T_ /= np.linalg.norm(T_, axis=1)[:, None]
    N_ = np.stack([-T_[:, 1], T_[:, 0]], 1)
    mid = len(A) // 2
    N_[mid] = (0, 1.25)
    pr = [(o * s, d * depth * s) for o, d in MOLD]
    pr = pr + [(pr[-1][0], -pr[-1][1] - .0)] + [(o, -d) for o, d in pr[::-1]]
    P = np.array([[(a[0] + n_[0] * o, a[1] + n_[1] * o, d) for o, d in pr] for a, n_ in zip(A, N_)])
    V, F, UV = grid(P, False, uv, uv)
    S.add(V, F, UV, lay, tint, xf=xf)
    # back/inner closing face
    P = np.array([[(a[0] + n_[0] * o, a[1] + n_[1] * o, d) for o, d in (pr[0], pr[-1])] for a, n_ in zip(A, N_)])
    V, F, UV = grid(P, False, uv, uv)
    S.add(V, [f[::-1] for f in F], UV, lay,
          np.array(tint) * .9, xf=xf)
    if crockets:
        for i in range(2, len(A) - 2, 2):
            if i == mid:
                continue
            p = A[i] + N_[i] * .36 * s
            leafknob(S, xf, (p[0], p[1], 0), N_[i], .16 * s, lay, tint)
        p = (0, h + .42 * s, 0)
        finial(S, xf, p, .42 * s, lay, tint)

def leafknob(S, xf, p, n, s, lay, tint):
    p = np.array(p)
    n = np.array([n[0], n[1], 0.])
    t = np.array([-n[1], n[0], 0])
    pts = [p - n * s * .3, p + n * s * .5, p + n * s * .95 + t * s * .25, p + n * s * .8 + t * s * .7]
    tub(S, pts, [s * .30, s * .36, s * .42, s * .10], lay, xf, 6, tint, 3.)

def finial(S, xf, p, s, lay, tint):
    p = np.array(p, float)
    x = T(*xf(p[None])[0], xf.yaw, xf.sc)
    lathe(
        S, [(.0, 1.0 * s), (.10 * s, .86 * s), (.05 * s, .72 * s), (.22 * s, .60 * s), (.30 * s, .50 * s),
            (.12 * s, .40 * s), (.08 * s, .15 * s), (.16 * s, .06 * s), (.16 * s, -.1 * s)][::-1], lay, x, 8, tint, 2.)

def column(S, x, z, y, h, r, lay='flag', tint=(1, 1, 1), yaw=0., kind=0, broken=False, n=16, col=True):
    xf = T(x, y, z, yaw)
    fl = .13 if kind == 0 else .0
    k = 4 if kind == 0 else 8
    base = [(r * 1.9, 0), (r * 1.9, .16), (r * 1.72, .20), (r * 1.72, .42), (r * 1.5, .46), (r * 1.62, .54),
            (r * 1.5, .62), (r * 1.18, .68), (r * 1.28, .76), (r * 1.12, .84)]
    lathe(S, base, lay, xf, n if kind == 0 else 8, tint, .7, 0 if kind else .06, 4)
    nseg = max(2, int(h / 1.3))
    top = h if broken else h - r * 2.4
    prof = [(r, lerp(.84, top, i / nseg)) for i in range(nseg + 1)]
    lathe(S, prof, lay, xf, n, tint, .6, fl, k)
    if broken:
        a = np.linspace(0, 2 * PI, n, endpoint=False)
        rr = r * (1 + fl * np.cos(k * a))
        yy = h + .35 * np.sin(a * 2 + x) + .18 * np.sin(a * 5 + z)
        V = np.vstack([[0, h - .12, 0]] + [(q * np.cos(t), v, q * np.sin(t)) for q, t, v in zip(rr, a, yy)])
        S.add(
            V, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], V[:, [0, 2]], lay,
            np.array(tint) * .9, xf=xf, up=True)
        P = np.array([[(q * np.cos(t), h, q * np.sin(t)) for q, t in zip(rr, a)],
                      [(q * np.cos(t), v, q * np.sin(t)) for q, t, v in zip(rr, a, yy)]])
        V, F, UV = grid(P, True, .6, .6)
        S.add(V, F, UV, lay, tint, xf=xf)
    else:
        lathe(
            S, [(r * 1.02, h - r * 2.4), (r * 1.22, h - r * 2.3), (r * 1.05, h - r * 2.15), (r * 1.12, h - r * 1.7),
                (r * 1.5, h - r * 1.0), (r * 1.95, h - r * .62), (r * 1.75, h - r * .5), (r * 2.05, h - r * .42),
                (r * 2.05, h)], lay, xf, n, tint, .7, .05, 8)
        for i in range(8):
            a = i * PI / 4
            leafknob(
                S, xf, (np.cos(a) * r * 1.42, h - r * 1.05, np.sin(a) * r * 1.42),
                (np.cos(a) * .0, 1.), r * .55, lay, tint) if kind == 1 else None
    if col:
        S.post(x, z, r * 1.55, y, h)

def archway(
        S, x, z, y, w, h, yaw=0., r=.34, lay='flag', tint=(1, 1, 1), spring=.55, trac=None, tlay='tracery',
        crockets=True, s=1.35, col=True):
    """free-standing pointed arch on two clustered piers, optional tracery in the head"""
    xf = T(x, y, z, yaw)
    sp = h * spring
    for sg in (-1, 1):
        p = xf.at(sg * w, 0, 0)
        column(S, p[0], p[2], y, sp, r, lay, tint, yaw, col=col)
    archmold(S, w - r * .4, h - sp, lay, T(x, y + sp, z, yaw), s, tint, 1.2, crockets)
    if trac:
        A = pointed(w - r * .3, h - sp, 12)
        V = [(0, -.0, 0)] + [(a[0], a[1], 0) for a in A]
        V = np.array(V)
        UV = np.stack([
            .5 + V[:, 0] / (2 * w) * 1.0, 1 - (V[:, 1] / (h - sp)) * .88 * .0 - (.45 + .0) * 0 - V[:, 1] /
            (h - sp) * .80
        ], 1)
        UV[:, 1] = .86 - V[:, 1] / (h - sp) * .74
        UV[:, 0] *= .5
        S.add(V, [(0, i, i + 1) for i in range(1, len(A))], UV, tlay, trac, xf=T(x, y + sp, z, yaw), cut=True)

def lancet_window(S, x, y, z, w, h, yaw, glow=2., lay='glass', frame='flag', tint=(1, 1, 1), s=.8, spring=.6):
    """glazed pointed window (glowing) with stone surround"""
    xf = T(x, y, z, yaw)
    sp = h * spring
    A = pointed(w, h - sp, 10)
    ny = 6
    P = []
    V = []
    UV = []
    F = []
    for i in range(ny + 1):
        yy = sp * i / ny
        V += [(-w, yy, 0), (0, yy, 0), (w, yy, 0)]
        UV += [(0, 1 - yy / h * .98), (.5, 1 - yy / h * .98), (1, 1 - yy / h * .98)]
    for i in range(ny):
        b = i * 3
        F += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
    c = ny * 3 + 1
    o = len(V)
    V += [(a[0], sp + a[1], 0) for a in A]
    UV += [(.5 + a[0] / (2 * w), 1 - (sp + a[1]) / h * .98) for a in A]
    F += [(c, o + i + 1, o + i) for i in range(len(A) - 1)]
    S.add(np.array(V, float), F, np.array(UV), lay, tint, glow, xf, cut=True)
    archmold(S, w, h - sp, frame, T(*xf.at(0, sp, 0), yaw), s, (1, 1, 1), .8, False)
    for sg in (-1, 1):
        box(S, sg * (w + .16 * s), sp / 2, 0, .17 * s, sp / 2, .24 * s, frame, xf, seg=1.4)
    box(S, 0, -.12, .05, w + .45 * s, .12, .36 * s, frame, xf)

# ---------- ironwork and light ----------
def fence(S, x0, z0, x1, z1, y=0., h=1.7, bay=1.9, wall=True, y1=None, posts=True):
    d = np.hypot(x1 - x0, z1 - z0)
    n = max(1, round(d / bay))
    y1 = y if y1 is None else y1
    P = np.zeros((3, n * 2 + 1, 3))
    t = np.linspace(0, 1, n * 2 + 1)
    P[..., 0] = lerp(x0, x1, t)
    P[..., 2] = lerp(z0, z1, t)
    for i, k in enumerate((1., .5, 0.)):
        P[i, :, 1] = lerp(y, y1, t) + h * k
    V, F, _ = grid(P)
    UV = np.stack([np.tile(t * n, 3), np.repeat([0, .5, 1.], n * 2 + 1)], 1)
    S.add(V, F, UV, 'fence', cut=True)
    if posts:
        for i in range(n + 1):
            if i % 2 and i < n:
                continue
            q = i / n
            p = (lerp(x0, x1, q), lerp(y, y1, q), lerp(z0, z1, q))
            xf = T(*p, np.arctan2(x1 - x0, z1 - z0))
            lathe(
                S, [(.075, 0), (.075, .12), (.045, .16), (.040, h * .98), (.075, h), (.085, h + .05), (.04, h + .09),
                    (.075, h + .17), (.0, h + .32)], 'iron', xf, 6, uv=1.)
    if wall:
        S.wall((x0 + x1) / 2, (z0 + z1) / 2, .10, d / 2, np.arctan2(x1 - x0, z1 - z0), min(y, y1) - 1, h + 4)

def lantern(S, p, s=1., col=WARM, power=5., chain=0., rad=9., glow=5.):
    p = np.array(p, float)
    xf = T(*p, .4, s)
    n = 6
    if chain:
        tub(S, [p + (0, .42 * s, 0), p + (0, .42 * s + chain, 0)], .012, 'iron', m=4, uv=2)
    lathe(S, [(.0, .42), (.05, .40), (.03, .36), (.13, .30), (.20, .22), (.21, .20), (.155, .19)], 'iron', xf, n, uv=1)
    lathe(S, [(.13, -.20), (.185, -.19), (.185, -.23), (.10, -.29), (.03, -.36), (0, -.40)], 'iron', xf, n, uv=1)
    for i in range(n):
        a = i * 2 * PI / n
        tub(
            S, [(np.cos(a) * .165, -.20, np.sin(a) * .165), (np.cos(a) * .175, .20, np.sin(a) * .175)], .012, 'iron',
            xf, 4, uv=1)
    lathe(S, [(.115, -.17), (.135, 0), (.115, .17)], 'wax', xf, 8, np.array(col) * .9, 1., glow=glow)
    S.light(p, col, power, rad)
    S.flame(p, .55 * s, 1)

def lamppost(S, x, z, y=0., h=3.6, yaw=0., col=WARM, power=7., arms=1, rad=10.):
    xf = T(x, y, z, yaw)
    lathe(
        S, [(.26, 0), (.26, .10), (.19, .16), (.21, .30), (.12, .42), (.075, .55), (.10, .62), (.060, .70),
            (.048, h * .55), (.075, h * .56), (.075, h * .585), (.045, h * .60), (.040, h)], 'iron', xf, 10, uv=1.)
    for i in range(arms):
        a = yaw + i * 2 * PI / arms
        X = T(x, y, z, a)
        P = [(0, h - .1, 0)] + [(0, h + .40 * np.sin(t) - .02, .40 - .40 * np.cos(t))
                                for t in np.linspace(.3, PI * .98, 10)]
        tub(S, P, np.linspace(.034, .020, 11), 'iron', X, 6, uv=1.)
        sc = [(0, h - .62 + .26 * np.sin(t) * (1 - t / 9), .02 + .20 * (1 - np.cos(t)) * (1 - t / 9))
              for t in np.linspace(0, 5.2, 18)]
        tub(S, sc, np.linspace(.022, .010, 18), 'iron', X, 5, uv=1.)
        p = X.at(0, h - .48, .80)
        lantern(S, p, .95, col, power, .06, rad)
    S.post(x, z, .24, y, h)

def candles(S, x, y, z, n=5, r=.25, seed=0, hmin=.10, hmax=.42, power=1.6, rad=6., col=WARM, light=True):
    q = np.random.default_rng(abs(int(seed)))
    for i in range(n):
        a = q.uniform(0, 2 * PI)
        d = r * np.sqrt(q.uniform(0, 1))
        h = q.uniform(hmin, hmax)
        w = q.uniform(.028, .05)
        X = T(x + np.cos(a) * d, y, z + np.sin(a) * d)
        lathe(
            S, [(w * 1.5, 0), (w * 1.1, .03), (w, h * .5), (w * 1.06, h * .92), (w * .8, h), (0, h - .012)], 'wax', X,
            7, uv=2., glow=np.repeat([.02, .03, .12, .65, .9, .9], 8))
        S.flame((X.t[0], y + h + .065, X.t[2]), .17 + .05 * q.random(), 0)
    if light:
        S.light((x, y + hmax + .15, z), col, power * n**.5, rad)

def candelabrum(S, x, z, y=0., h=1.9, k=5, power=4.):
    xf = T(x, y, z)
    lathe(
        S, [(.24, 0), (.24, .05), (.12, .12), (.05, .2), (.08, .28), (.03, .36), (.028, h * .7), (.06, h * .72),
            (.03, h * .75)], 'iron', xf, 8, uv=1.)
    for i in range(k):
        a = i * 2 * PI / k
        e = np.array([np.cos(a) * .38, h * .95 + .0, np.sin(a) * .38])
        P = [(0, h * .72, 0), (np.cos(a) * .16, h * .66, np.sin(a) * .16), (np.cos(a) * .34, h * .74, np.sin(a) * .34),
             tuple(e)]
        tub(S, catmull(P, 9), .013, 'iron', xf, 5, uv=1.)
        c = xf(e[None])[0]
        lathe(
            S, [(.05, 0), (.055, .02), (.02, .03), (.024, .03), (.022, .22), (0, .215)], 'wax', T(*c), 6, uv=1.,
            glow=.3)
        S.flame(c + (0, .29, 0), .19, 0)
    c = xf.at(0, h * .95, 0)
    lathe(S, [(.05, 0), (.055, .02), (.02, .03), (.026, .03), (.024, .30), (0, .295)], 'wax', T(*c), 6, uv=1., glow=.3)
    S.flame(c + (0, .38, 0), .2, 0)
    S.light(c + (0, .35, 0), WARM, power, 8.)
    S.post(x, z, .25, y, h)

# ---------- growing things ----------
def tree(
        S, x, z, y=0., h=6., seed=0, lean=(0, 0), r=.34, lay='bark', depth=4, lights=0, tint=(1, 1, 1), collide=True,
        spread=.62):
    q = np.random.default_rng(abs(int(seed)))
    tips = []

    def limb(p, d, ln, r0, lv):
        n = max(4, int(ln / .42))
        P = [p]
        D = d / np.linalg.norm(d)
        w = q.normal(size=3) * .5
        for i in range(n):
            w = w * .7 + q.normal(size=3) * .42
            D = D + w * .26 * (1 if lv else .55) + np.array([0, (.05 if lv < 2 else -.05), 0])
            D /= np.linalg.norm(D)
            P.append(P[-1] + D * ln / n)
        r1 = r0 * (.52 if lv < depth else .1)
        rad = np.linspace(r0, r1, n + 1) * (1 + .10 * q.normal(size=n + 1))
        if lv == 0:
            rad[0] *= 1.9
            rad[1] *= 1.25
        tub(
            S, P, rad, lay, m=max(4, 8 - lv * 2) if lv < 3 else 3, uv=1. if lv < 2 else 1.4, tint=tint, caps=lv
            >= depth, sway=np.repeat(
                np.linspace(max(0, lv - 1.2) * .02,
                            max(0, lv - .2) * .02, n + 1),
                (max(4, 8 - lv * 2) if lv < 3 else 3) + 1) if lv < depth else 0.)
        if lv >= depth:
            tips.append(P[-1])
            return
        kids = 2 + (q.random() < .65) + (lv == 0)
        for k in range(kids):
            u = 1. if k == 0 else q.uniform(.45, .95)
            i = min(n, int(u * n))
            b = P[i]
            ax = q.normal(size=3)
            ax -= D * (ax @ D)
            ax /= np.linalg.norm(ax) + 1e-6
            nd = (P[i] - P[i - 1])
            nd /= np.linalg.norm(nd)
            a = q.uniform(.35, .95) * spread * 1.4 if k else q.uniform(.1, .35)
            nd = nd * np.cos(a) + ax * np.sin(a)
            nd[1] += .12
            limb(b, nd, ln * q.uniform(.58, .82), rad[i] * (.78 if k == 0 else .55), lv + 1)

    limb(np.array([x, y - .15, z], float), np.array([lean[0], 1., lean[1]]), h * .42, r, 0)
    for i in range(5):
        a = q.uniform(0, 2 * PI)
        tub(
            S,
            catmull([(x, y + .45, z), (x + np.cos(a) * r * 2, y + .12, z + np.sin(a) * r * 2),
                     (x + np.cos(a + .3) * r * 4.2, y - .06, z + np.sin(a + .3) * r * 4.2)], 6),
            np.linspace(r * .6, r * .10, 6), lay, m=6, uv=1., tint=tint)
    if collide:
        S.post(x, z, r * 1.5, y, h)
    q.shuffle(tips)
    for t in tips[:lights]:
        lantern(S, t + np.array([0, -.55 - .4 * q.random(), 0]), .62, WARM, 2.6, .5, 6.5)
    return tips

def rose(S, p, nrm, s=1., seed=0, lay='petal', tint=(1, 1, 1), glow=.25, leafs=True, lod=0, tag=None):
    """a real rose: petals in a golden spiral, cupped at the heart, thrown back at the rim"""
    q = np.random.default_rng(abs(int(seed)))
    n = np.array(nrm, float)
    n /= np.linalg.norm(n)
    X, Y_, _ = frame(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))
    M = np.stack([X, n, np.cross(X, n)], 1)
    m = [26, 15, 9][lod]
    gu = [5, 4, 3][lod]
    V = []
    F = []
    UV = []
    TT = []
    GL = []
    for i in range(m):
        t = (i + .5) / m
        a = i * 2.39996 + q.normal(0, .12)
        r0 = .04 + .10 * t
        op = lerp(.10, 1.35, t**1.35)
        wd = lerp(.16, .62, t**.8)
        ln = lerp(.42, .78, t)
        b = len(V)
        for j in range(gu):
            v = j / (gu - 1)
            for k in range(gu):
                u = (k / (gu - 1) * 2 - 1)
                th = a + u * wd * 1.25 * np.sin(PI * (.18 + .74 * v))
                el = op * (v**1.15) * (1 + .0 * u)
                rr = r0 + ln * np.sin(el) * v * .95 + .03 * np.cos(3 * u + i) * v * t
                hh = ln * np.cos(
                    el * .92) * v * (1 - .10 * u * u) - .05 * t - (.20 * t * max(0, v - .72) / .28)**1.0 * .55
                V.append((np.cos(th) * rr, hh, np.sin(th) * rr))
                UV.append((u * .35 + .5 + i * .13, v * .6))
                sh = (.34 + .66 * v) * (.72 + .38 * t)
                TT.append(sh)
                GL.append(glow * (.25 + .75 * v) * (1 - .45 * t))
        F += [(b + j * gu + k, b + j * gu + k + 1, b + (j + 1) * gu + k + 1, b + (j + 1) * gu + k)
              for j in range(gu - 1) for k in range(gu - 1)]
    V = np.array(V) * s @ M.T + np.asarray(p, float)
    S.add(V, F,
          np.array(UV) * max(1, s * .8), lay, np.outer(TT, tint), np.array(GL), cut=True)
    if leafs:
        for i in range(4):
            leafcard(S, p, X * np.cos(i * 1.6 + seed) + np.cross(X, n) * np.sin(i * 1.6 + seed) - n * .25, n, s * .75)

def leafcard(S, p, d, up, s, lay='leaf', tint=(1, 1, 1)):
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    x = np.cross(up, d)
    x /= np.linalg.norm(x) + 1e-6
    w = [0, .24, .30, .20, 0]
    P = []
    for i, q in enumerate(w):
        t = i / 4
        c = np.asarray(p) + d * s * (.15 + t) + np.asarray(up) * s * (-.10 * t * t)
        P.append([c - x * q * s + np.asarray(up) * q * s * .25, c, c + x * q * s + np.asarray(up) * q * s * .25])
    V, F, UV = grid(np.array(P), False, .8, .8)
    S.add(V, F, UV, lay, tint, cut=True)

def briar(
        S, path, r0, r1, seed=0, thorns=1., roses=0, rs=.5, m=7, n=None, tint=(1, 1, 1), leaves=1., glow=.25, lod=1,
        twist=True):
    """a rope of thorned stem"""
    q = np.random.default_rng(abs(int(seed)))
    P = np.asarray(path, float)
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    n = n or int(L / max(.35, r0 * 1.1)) + 4
    C = catmull(P, n)
    if twist:
        T_ = np.gradient(C, axis=0)
        for k in range(2 if r0 > .20 else 1):
            D = []
            x, y, _ = frame(T_[0], (0, 1, 0))
            for i in range(n):
                t = T_[i] / np.linalg.norm(T_[i])
                x = x - t * (x @ t)
                x /= np.linalg.norm(x)
                y = np.cross(t, x)
                a = i * .55 + k * PI
                rr = lerp(r0, r1, i / (n - 1)) * .62
                D.append(C[i] + (x * np.cos(a) + y * np.sin(a)) * rr)
            tub(
                S, D,
                np.linspace(r0, r1, n) * (.66 if r0 > .16 else 1.), 'bark', m=m, uv=1.,
                tint=np.array(tint) * (.9 if k else 1.05))
    else:
        tub(S, C, np.linspace(r0, r1, n), 'bark', m=m, uv=1., tint=tint)
    T_ = np.gradient(C, axis=0)
    k = int(L / max(.30, r0 * 1.6) * thorns)
    for i in range(k):
        t = q.uniform(.02, .98) * (n - 1)
        j = int(t)
        c = lerp(C[j], C[min(n - 1, j + 1)], t - j)
        tg = T_[j] / np.linalg.norm(T_[j])
        d = q.normal(size=3)
        d -= tg * (d @ tg)
        d /= np.linalg.norm(d)
        r = lerp(r0, r1, t / (n - 1))
        h = r * 1.0 + .10
        b = c + d * r * (1.1 if twist else .8)
        tub(
            S, [b, b + d * h * .6 + tg * h * .18, b + d * h + tg * h * .62], [r * .42, r * .22, .004], 'bark', m=5,
            uv=1., tint=(1.5, 1.1, 1.15), caps=False)
    for i in range(int(L * 1.6 * leaves)):
        t = q.uniform(.02, .98) * (n - 1)
        j = int(t)
        c = C[j]
        d = q.normal(size=3)
        d /= np.linalg.norm(d)
        leafcard(S, c + d * r0, d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0),
                 q.uniform(.22, .42) * (1 + r0 * 2))
    for i in range(roses):
        t = (i + q.uniform(.2, .8)) / roses * (n - 1)
        j = min(n - 2, int(t))
        c = lerp(C[j], C[j + 1], t - j)
        tg = T_[j] / np.linalg.norm(T_[j])
        d = q.normal(size=3) + np.array([0, .5, -.55])
        d -= tg * (d @ tg)
        d /= np.linalg.norm(d)
        r = lerp(r0, r1, t / (n - 1))
        rose(S, c + d * r * 1.4, d, rs * q.uniform(.75, 1.3), seed * 31 + i, glow=glow, lod=lod)

def grass(S, x, z, y, n, r, seed=0, h=.7, ring_=None):
    q = np.random.default_rng(abs(int(seed)))
    for i in range(n):
        a = q.uniform(0, 2 * PI)
        d = r * np.sqrt(q.uniform(0, 1)) if ring_ is None else q.uniform(*ring_)
        w = q.uniform(.45, .9) * h * 1.3
        hh = h * q.uniform(.6, 1.3)
        X = T(x + np.cos(a) * d, y - .03, z + np.sin(a) * d, q.uniform(0, PI))
        for b in (0, PI / 2):
            c, s = np.cos(b) * w / 2, np.sin(b) * w / 2
            S.add([(-c, hh, -s), (c, hh, s), (c, 0, s), (-c, 0, -s)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)],
                  'grass', xf=X, cut=True, sway=[.09, .09, 0, 0])

# ---------- funerary ----------
_st = {}

def statue(S, kind, x, z, y=0., h=2.2, yaw=0., lay='marble', tint=(1, 1, 1), uv=1.2, tris=2700, col=True, glow=0.):
    k = (kind, tris)
    if k not in _st:
        import fast_simplification as fs
        d = np.load(f'{MADE}/{kind}.npz')
        V = G(d['V'])
        F = d['F3']
        if len(F) > tris:
            V2, F2 = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=tris)
            V, F = V2.astype(float), F2
        V[:, 1] -= V[:, 1].min()
        V /= V[:, 1].max()
        _st[k] = (V, F)
    V, F = _st[k]
    V = V * h
    UV = np.stack([(np.arctan2(V[:, 0], V[:, 2]) * h * .35), -V[:, 1]], 1) * uv / max(1, h / 3)
    S.add(V, F, UV, lay, tint, glow, T(x, y, z, yaw), fix=False, cut=False)
    S.parts[-1].two = True
    S.parts[-1].cut = False
    if col:
        S.post(x, z, .30 * h, y, h)

def plinth(S, x, z, y, w, h, yaw=0., lay='flag'):
    X = T(x, y, z, yaw)
    box(S, 0, .10, 0, w, .10, w, lay, X, bev=.03)
    box(S, 0, h / 2 + .05, 0, w * .80, h / 2 - .12, w * .80, lay, X, bev=.02)
    box(S, 0, h - .06, 0, w * .94, .08, w * .94, lay, X, bev=.03)

def grave(S, x, z, y, seed=0, yaw=0., s=1.):
    q = np.random.default_rng(abs(int(seed)))
    k = q.integers(4)
    X = T(x, y, z, yaw + q.normal(0, .12), s, q.normal(0, .05), q.normal(0, .07))
    w, h, d = q.uniform(.30, .42), q.uniform(.75, 1.15), .085
    tn = np.ones(3) * q.uniform(.75, 1.1)
    if k == 3:
        for b in ((0, h * .62, 0, .10, h * .62, .09), (0, h * .86, 0, .36, .10, .085)):
            box(S, *b, 'flag', X, tn, bev=.02)
        box(S, 0, .08, 0, .30, .10, .22, 'flag', X, tn, bev=.02)
        tub(
            S, [(np.cos(a) * .24, h * .86 + np.sin(a) * .24, 0) for a in np.linspace(0, 2 * PI, 17)], .035, 'flag', X,
            6, tn, 1., up=(0, 0, 1), caps=False)
    else:
        A = pointed(w, w * (1.5 if k == 0 else 1.0), 7) if k < 2 else np.stack(
            [-w * np.cos(np.linspace(0, PI, 11)), w * np.sin(np.linspace(0, PI, 11))], 1)
        out = [(-w, -.1)] + [(a[0], h * .62 + a[1]) for a in A] + [(w, -.1)]
        for sd in (1, -1):
            V = np.array([(0, h * .4, sd * d)] + [(a, b, sd * d) for a, b in out])
            n = len(out)
            F = [(0, i + 1, (i + 1) % n + 1) if sd < 0 else (0, (i + 1) % n + 1, i + 1) for i in range(n)]
            S.add(V, F,
                  np.stack([V[:, 0], -V[:, 1]], 1) * .9, 'flag', tn, xf=X, fix=False)
            nn = 0
        P = np.array([[(a, b, d) for a, b in out], [(a, b, -d) for a, b in out]])
        V, F, UV = grid(P, False, .9, .9)
        S.add(V, F, UV, 'flag', tn * 1.1, xf=X)

def crypt(S, x, z, y, yaw=0., s=1., glow=1.6, col=COLD):
    X = lambda *p: T(*T(x, y, z, yaw, s).at(*p), yaw, s)
    M = T(x, y, z, yaw, s)
    box(S, 0, 1.7, 0, 2.0, 1.7, 2.3, 'wall', M, seg=1.1)
    box(S, 0, .18, 0, 2.35, .18, 2.65, 'flag', M, bev=.04)
    box(S, 0, 3.46, 0, 2.3, .14, 2.6, 'flag', M, bev=.05)
    for sg in (-1, 1):
        V = np.array([(sg * 2.45, 3.5, -2.75), (sg * 2.45, 3.5, 2.75), (0, 5.4, 2.75), (0, 5.4, -2.75)])
        S.add(
            V, [(0, 1, 2, 3)] if sg < 0 else [(3, 2, 1, 0)],
            np.array([(0, 2.2), (4, 2.2), (4, 0), (0, 0)]) * .6, 'slate', xf=M, fix=False)
        V = np.array([(-2.3, 3.5, sg * 2.45), (2.3, 3.5, sg * 2.45), (0, 5.3, sg * 2.45)])
        S.add(
            V, [(0, 1, 2)] if sg > 0 else [(2, 1, 0)],
            np.stack([V[:, 0], -V[:, 1]], 1) * .42, 'wall', xf=M, fix=False)
        for sz in (-1, 1):
            p = M.at(sg * 2.0, .36, sz * 2.35)
            column(S, p[0], p[2], p[1], 3.0 * s, .20 * s, 'flag', col=False, n=12)
    lancet_window(S, *M.at(0, .36, 2.36), .72 * s, 2.7 * s, yaw, glow, 'glass', 'flag', (1, 1, 1), .7 * s)
    finial(S, M, (0, 5.4, 2.6), 1.1, 'flag', (1, 1, 1))
    finial(S, M, (0, 5.4, -2.6), .9, 'flag', (1, 1, 1))
    S.light(M.at(0, 1.8, 3.1), col, 3., 7.)
    S.wall(x, z, 2.3 * s, 2.6 * s, yaw, y, 6)

def urn(S, x, z, y, s=1., lay='marble'):
    lathe(
        S, [(.22, 0), (.22, .06), (.10, .12), (.08, .2), (.20, .32), (.34, .55), (.36, .72), (.28, .84), (.24, .9),
            (.36, .98), (.36, 1.02), (.28, 1.03), (.2, .95)], lay, T(x, y, z, 0, s), 14, uv=1.)
    S.post(x, z, .32 * s, y, 1.2 * s)

def balustrade(S, x0, z0, x1, z1, y=0., h=1.0, lay='flag'):
    d = np.hypot(x1 - x0, z1 - z0)
    a = np.arctan2(x1 - x0, z1 - z0)
    X = T((x0 + x1) / 2, y, (z0 + z1) / 2, a)
    box(S, 0, h - .07, 0, .15, .07, d / 2, lay, X, bev=.03)
    box(S, 0, .07, 0, .16, .07, d / 2, lay, X, bev=.02)
    n = max(1, int(d / .42))
    for i in range(n):
        lathe(
            S, [(.075, .13), (.045, .2), (.085, .36), (.095, .44), (.05, .62), (.045, .74), (.08, h - .14)], lay,
            T(*X.at(0, 0, -d / 2 + (i + .5) * d / n)), 7, uv=1.)
    S.wall(X.t[0], X.t[2], .16, d / 2, a, y - 1, h + 3)

# ---------- far silhouettes ----------
def spire(S, x, z, y, h, w, seed=0, lay='wall', glow=1.4, col=(1., .62, .30), tint=(1, 1, 1), n=8, detail=1):
    q = np.random.default_rng(abs(int(seed)))
    X = T(x, y, z, q.uniform(0, .7))
    lv = 3
    yy = 0
    ww = w
    for i in range(lv):
        hh = h * (.26, .20, .14)[i]
        a = np.linspace(0, 2 * PI, n, endpoint=False) + PI / n
        polyprism(S, np.stack([np.cos(a) * ww, np.sin(a) * ww], 1), yy, yy + hh, lay, X, tint, .12, True, .95)
        polyprism(
            S, np.stack([np.cos(a) * ww * 1.12, np.sin(a) * ww * 1.12], 1), yy + hh - .02 * h, yy + hh, lay, X,
            np.array(tint) * 1.2, .2)
        for k in range(n if detail else 0):
            t = 2 * PI * k / n + PI / n * 0
            ca, sa = np.cos(t + PI / n * 2 * 0), np.sin(t)
            rw = ww * np.cos(PI / n) * 1.0
            b = T(
                *X.at(np.cos(t) * rw * 1.004 * .985 + 0, yy + hh * .25,
                      np.sin(t) * rw * .985), PI / 2 - t - 0 + X.yaw)
            A = pointed(ww * .12, hh * .16, 5)
            V = np.array([(-ww * .12, 0, .03 * w), (ww * .12, 0, .03 * w)] + [(p[0], hh * .36 + p[1], .03 * w)
                                                                              for p in A[::-1]])
            S.add(
                V, [(0, i_, i_ + 1) for i_ in range(1,
                                                    len(V) - 1)],
                np.stack([V[:, 0], -V[:, 1]], 1) * .1, 'wax',
                np.array(col) * .8, glow * (q.random() < .75), b, cut=True)
            p = (np.cos(t + PI / n) * ww * 1.05, yy + hh, np.sin(t + PI / n) * ww * 1.05)
            lathe(
                S, [(ww * .10, -.02 * h), (ww * .10, .03 * h), (ww * .12, .035 * h), (0, .10 * h)], lay, T(*X.at(*p)),
                4, tint, .2)
        yy += hh
        ww *= .74
    lathe(
        S, [(ww * 1.02, yy), (ww * .60, yy + h * .16), (ww * .22, yy + h * .32), (0, yy + h * .42)], 'slate', X, n,
        tint, .1)
    return yy + h * .42
