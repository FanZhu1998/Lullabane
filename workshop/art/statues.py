# carved mourners: a posed figure under a hood, bell sleeves and a long folded robe
from geo import *
from skeleton import bones, weights
import shape
from where import MADE
import bpy
from mathutils import Vector, Quaternion, Euler, Matrix

W0, F0, FG, VT, FT, J = shape.heroine_base(1.12)
body = [i for i in range(len(F0)) if FG[i] == 'body']
B = bones(J)
BW, _ = weights(len(W0))
BW['head'] = BW['head'] + BW.pop('jaw')
KEEP = (
    'hips', 'spine', 'chest', 'neck', 'head', 'clavL', 'clavR', 'armL', 'armR', 'foreL', 'foreR', 'handL', 'handR',
    'fingL', 'fingR', 'fin2L', 'fin2R', 'thumbL', 'thumbR')

def ik(S, T, pole, l1, l2):
    d = T - S
    L = min(np.linalg.norm(d), (l1 + l2) * .985)
    D = d / np.linalg.norm(d)
    p = pole - D * (pole @ D)
    p /= np.linalg.norm(p)
    ca = np.clip((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1)
    E = S + D * ca * l1 + p * np.sqrt(1 - ca * ca) * l1
    W = S + D * L
    return E - S, W - E

def pose(rot, reach, hand={}):
    R = {}
    P = {}
    for b in KEEP:
        p, par = B[b]
        q = Euler(rot.get(b, (0, 0, 0)), 'XYZ').to_quaternion()
        if par is None or par not in R:
            R[b] = q
            P[b] = np.array(p)
        else:
            R[b] = R[par] @ q
            P[b] = P[par] + np.array(R[par] @ Vector(p - B[par][0]))
        S = b[-1]
        if b[:3] == 'arm' and S in reach:
            l1 = np.linalg.norm(B['fore' + S][0] - p)
            l2 = np.linalg.norm(B['hand' + S][0] - B['fore' + S][0])
            u, f = ik(P[b], np.array(reach[S][0]), np.array(reach[S][1]), l1, l2)
            R[b] = Vector(B['fore' + S][0] - p).rotation_difference(Vector(u))
            R['_' + S] = f
        if b[:4] == 'fore' and S in reach:
            R[b] = Vector(B['hand' + S][0] - p).rotation_difference(Vector(R['_' + S]))
        if b[:4] == 'hand' and S in hand:
            R[b] = Vector(B['fing' + S][0] - p).rotation_difference(Vector(hand[S]))
    V = np.zeros_like(W0)
    tot = np.zeros(len(W0))
    for b, w in BW.items():
        if b in R:
            V += ((W0 - B[b][0]) @ np.array(R[b].to_matrix()).T + P[b]) * w[:, None]
            tot += w
    return V / np.maximum(tot, 1e-6)[:, None], P, R, tot > .5

def loft(st, n, fold, k, seed, a0=-np.pi, a1=np.pi, closed=True, rows=30, power=1.4, us=2.):
    """st: rows of (cx,cy,cz,rx,ry,foldamount); angles from front(0)"""
    st = np.array(st, float)
    t = np.linspace(0, len(st) - 1, rows)
    from scipy.interpolate import PchipInterpolator as PI_
    I = np.stack([PI_(np.arange(len(st)), st[:, c])(t) for c in range(6)], 1)
    a = np.linspace(a0, a1, n, endpoint=not closed)
    P = []
    for i, (cx, cy, cz, rx, ry, f) in enumerate(I):
        w = (.5 + .5 * np.sin(k * a + seed + .9 * np.sin(2 * a + seed) + .35 * np.sin(t[i] * 1.7 + a * 2))
             )**power * .6 + (.5 + .5 * np.sin(k * 1.7 * a + 2 * seed - .5 * t[i]))**power * .4
        m = 1 + fold * f * (w - .40) * 2.
        P.append(
            np.stack([cx + np.sin(a) * rx * m, cy - np.cos(a) * ry * m, cz + 0 * a + .02 * f * np.sin(3 * a + seed)],
                     1))
    return grid(np.array(P), closed, us, us)

def build(kind, out):
    parts = []
    add = lambda V, F, turn=False: (
        parts.append(Part('p', V, F, np.zeros(
            (len(V), 2)))), setattr(parts[-1], 'turn', turn))  # turn: this piece came out inside out
    if kind == 'weep':
        rot = {'spine': (-.0, 0, 0), 'chest': (.20, 0, 0), 'neck': (.34, 0, 0), 'head': (.36, 0, 0)}
        V, P, R, ok = pose(rot, {})
        hc = P['head']
        f = np.array(R['head'] @ Vector((0, -1, 0)))
        up = np.array(R['head'] @ Vector((0, 0, 1)))
        face = hc + f * .125 + up * .045
        V, P, R, ok = pose(
            rot, {
                'L': (face + (.052, -.005, -.085),
                      (.75, -.35, -.75)), 'R': (face + (-.052, -.012, -.095), (-.75, -.35, -.75))
            }, {'L': tuple(up * .9 + np.array([-.30, .10, 0])), 'R': tuple(up * .9 + np.array([.30, .10, 0]))})
    if kind == 'pray':
        rot = {'chest': (.05, 0, 0), 'neck': (.20, 0, .05), 'head': (.30, 0, .10)}
        V, P, R, ok = pose(
            rot, {'L': ((.030, -.30, 1.13), (.8, .2, -.6)), 'R': ((-.030, -.30, 1.12), (-.8, .2, -.6))},
            {'L': (-.12, -.30, .95), 'R': (.12, -.30, .95)})
    Wt = lambda *b: sum(BW[q] for q in b)
    hf = [
        i for i in body if all(ok[j] for j in F0[i]) and (
            max(Wt('head', 'neck', 'clavL', 'clavR', 'chest')[j] for j in F0[i]) > .6 or max(
                Wt('handL', 'handR', 'fingL', 'fingR', 'fin2L', 'fin2R', 'thumbL', 'thumbR', 'foreL', 'foreR')[j]
                for j in F0[i]) > .35)
    ]
    u = np.array(sorted({j
                         for i in hf
                         for j in F0[i]}))
    mp = {j: n
          for n, j in enumerate(u)}
    add(V[u], [[mp[j] for j in F0[i]] for i in hf])
    # closed eyes: smooth lids over the sockets
    for s in (-1, 1):
        c = P['head'] + np.array(R['head'] @ Vector(J[('l' if s > 0 else 'r') + '-eye'] - B['head'][0]))
        t = np.linspace(0, np.pi, 7)
        add(
            *(lambda g: (g[0], g[1], True))(
                grid(
                    np.array([
                        ring(
                            c + np.array([0, 0, .0185 * np.cos(a)]), (.0185 * np.sin(a) + 1e-4, 0,
                                                                      0), (0, .0185 * np.sin(a) + 1e-4, 0), 12)
                        for a in t
                    ]), True)))
    ch, hd = P['chest'], P['head']
    f = np.array(R['head'] @ Vector((0, -1, 0)))
    up = np.array(R['head'] @ Vector((0, 0, 1)))
    top = hd + up * .175 - f * .0
    mid = hd + up * .07 - f * .012
    # robe
    add(
        *loft([(0, ch[1] - .028, 1.295, .105, .075, .1), (0, ch[1] - .030, 1.245, .158, .112, .25),
               (0, ch[1] - .018, 1.13, .150, .115, .35), (0, -.018, 1.02, .140, .112, .4),
               (0, -.01, .90, .190, .152, .7), (0, .0, .62, .245, .205, 1.), (0, .02, .30, .305, .270, 1.15),
               (0, .035, .06, .365, .345, 1.25), (0, .045, -.01, .430, .420, 1.3)], 84, .115, 11, 1.3, rows=34)[:2],
        True)
    # hood and mantle: open at the face, falling behind
    st = [(*(top), .010, .010, 0), (*(top - up * .018), .066, .070, .05), (*(lerp(top, mid, .40)), .108, .118, .1),
          (*mid, .122, .136, .15), (*(hd - up * .02 - f * .02), .122, .128, .25),
          (0, ch[1] + .012, 1.335, .165, .118, .45), (0, ch[1] + .012, 1.26, .222, .142, .6),
          (0, ch[1] + .030, 1.12, .232, .168, .8), (0, .055, .88, .238, .190, 1.), (0, .070, .56, .262, .225, 1.15),
          (0, .090, .30, .290, .262, 1.25)]
    st = np.array(st, float)
    rows = 40
    from scipy.interpolate import PchipInterpolator as PI_
    tt = np.linspace(0,
                     len(st) - 1, rows)**1.0
    I = np.stack([PI_(np.arange(len(st)), st[:, c])(tt) for c in range(6)], 1)
    n = 58
    P_ = []
    for i, (cx, cy, cz, rx, ry, fo) in enumerate(I):
        op = np.interp(tt[i], [0, 1.2, 2.0, 3.0, 4.0, 5., 6., 8., 10.], [0, .0, .50, .80, .88, .62, .95, 1.25, 1.42])
        a = np.linspace(op, 2 * np.pi - op, n)
        w = (.5 + .5 * np.sin(12 * a + .8 * np.sin(2 * a)))**1.4 * .6 + (.5 + .5 * np.sin(19 * a + 2.))**1.4 * .4
        m = 1 + .115 * fo * (w - .4) * 2
        ed = np.exp(-((a - op) / .16)**2) + np.exp(-((2 * np.pi - op - a) / .16)**2)
        m = m * (1 + .05 * ed * (tt[i] > 1.6))
        tilt = f if tt[i] < 4.5 else np.array([0, -1., 0])
        k = np.clip((4.8 - tt[i]) / 1.6, 0, 1)
        fw = (f * k + np.array([0, -1., 0]) * (1 - k))
        fw /= np.linalg.norm(fw)
        sd = np.array([1., 0, 0])
        P_.append(np.array([cx, cy, cz]) + np.outer(np.sin(a) * rx * m, sd) + np.outer(np.cos(a) * ry * m, fw))
    g = grid(np.array(P_), False)
    hood = sum(len(p.V) for p in parts)
    add(g[0], g[1], True)
    # bell sleeves
    for S in 'LR':
        a, b, c = P['arm' + S], P['fore' + S], P['hand' + S]
        d = c - b
        L_ = np.linalg.norm(d)
        d /= L_
        x, y, _ = frame(d, (0, 0, 1))
        R_ = []
        path = [a + (b - a) * t for t in (.0, .35, .7, .95)]
        rr = [.075, .082, .080, .076]
        dd = (b - a) / np.linalg.norm(b - a)
        xx, yy, _ = frame(dd, (0, 0, 1))
        for p, r in zip(path, rr):
            q = np.linspace(0, 2 * np.pi, 26, endpoint=False)
            R_.append(p + np.outer(np.cos(q) * r, xx) + np.outer(np.sin(q) * r, yy))
        for t, r in ((.10, .078), (.35, .088), (.60, .102), (.84, .120)):
            q = np.linspace(0, 2 * np.pi, 26, endpoint=False)
            o = np.outer(np.cos(q) * r * .62, x) + np.outer(np.sin(q) * r * .62, y)
            lo = np.clip(-(o[:, 2]) / (r * .62), 0, 1)
            o = o * (1 + .10 * np.sin(7 * q))[:, None]
            p = b + d * L_ * t + o
            p[:, 2] -= lo**1.5 * (.04 + .26 * t)
            R_.append(p)
        g = grid(np.array(R_), True)
        add(g[0], g[1])
    V = np.vstack([p.V for p in parts])
    F = []
    o = 0
    for p in parts:
        for q in p.F:
            F += [(q[0] + o, q[k] + o, q[k + 1] + o)[::-1 if p.turn else 1] for k in range(1, len(q) - 1)]
        o += len(p.V)
    # a lining for the hood, so that it is not see-through from behind
    F = np.array(F)
    n = rows * n
    T = F[((F >= hood) & (F < hood + n)).all(1)][:, ::-1]
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, T[:, k], c)
    N = N[hood:hood + n]
    F = np.vstack([F, T - hood + len(V)])
    V = np.vstack([V, V[hood:hood + n] + N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9) * .006])
    np.savez(f'{MADE}/{out}', V=V, F3=F)
    print(kind, len(V), len(F))

if __name__ == '__main__':
    build('weep', 'v_weep.npz')
    build('pray', 'v_pray.npz')
