# silver hair. the long locks are hung as strands and left to fall over her neck, shoulders and back; ribbons painted with hair follow them.
# it is parted deep on her left. from there it sweeps over the brow and falls past her right cheek; the other side is drawn back under dark roses.
# two plaits and a black bow hold the rest
from hero_base import *
from hero_dress import Cast, gp, gridF, gridN, L, metal, dome, orient
import motifs as mo

HC = J['head'] + np.array([0, .012, .045])
LAY = L['hair']
TINT = np.array([.420, .025, .036])
_hv, _hf, _, _ = sub(
    lambda q: min(Z[j] for j in q) > 1.44 and max(ARM[j] for j in q) < .1 and not any(j in FC.socket for j in q))
SK = Cast(*catclark(_hv, _hf, n=1))

def sd(az, el):
    az, el = np.broadcast_arrays(np.asarray(az, float), np.asarray(el, float))
    return np.stack([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el),
                     np.sin(el)], -1)

_AZ = np.linspace(-pi, pi, 97)
_EL = np.linspace(-1.1, pi / 2, 61)
_R = SK(HC, sd(_AZ[None], _EL[:, None]))
_R = np.where(np.isnan(_R), .09, _R)
_R = np.minimum(_R, .126)
_R = cv2.GaussianBlur(np.hstack([_R[:, :-1]] * 3).astype(np.float32), (0, 0), 2.2)[:, 96:193]
from scipy.interpolate import RegularGridInterpolator as RGI

_RI = RGI((_EL, _AZ), _R, bounds_error=False, fill_value=None)

def skull(az, el, off):
    """a point just above the skin of the head; az 0 front, pi back"""
    a = (np.asarray(az, float) + pi) % (2 * pi) - pi
    e = np.clip(el, -1.1, pi / 2)
    e, a = np.broadcast_arrays(e, a)
    r = _RI(np.stack([e, a], -1).reshape(-1, 2)).reshape(e.shape) + off
    return HC + sd(az, el) * np.asarray(r)[..., None]

def hairline(a):
    """where her hair begins: height on the head for each direction"""
    return np.interp(
        np.abs(a), [0, .10, .30, .55, .76, .92, 1.06, 1.22, 1.65, 1.9, pi],
        [.375, .410, .445, .440, .375, .235, .02, -.18, -.40, -.62, -.66])

# ------------------------------------------------------------------ painted hair
NS = 8
RW = 126
RH = 900

def atlas(K):
    """eight locks, root at the top. every lock is a few smaller ones that draw together, each rounded by light, each ending in points of its own"""
    S = 4
    col = np.zeros((960, 1024, 3), np.float32)
    M = np.zeros((960, 1024, 3), np.float32)
    M[..., :2] = .5
    #       pieces, spread, piece width, strands, solid down to, gaps, how far the ends draw together
    spec = ((5, .33, .150, 70, .80, .06, .62), (4, .32, .180, 86, .78, .05, .70), (6, .35, .115, 44, .52, .12, .40),
            (5, .34, .120, 46, .48, .15, .55), (5, .36, .080, 24, .20, .25, .35), (3, .28, .085, 26, .26, .22, .55),
            (11, .36, .016, 2, .0, .6, .20), (7, .44, .140, 80, 2., .0, 0.))
    for k, (m, spr, hw, ns, sol, gap, conv) in enumerate(spec):
        r = np.random.default_rng(40 + k)
        W, H = RW * S, RH * S
        im = np.zeros((H, W, 3), np.uint8)
        mass = np.zeros((H // 4, W // 4), np.uint8)
        cs = np.linspace(-spr, spr, m) + r.normal(0, .02, m)
        order = np.argsort(-np.abs(cs) + r.normal(0, .08, m))
        ph = r.uniform(0, 7, 2)
        t = np.linspace(0, 1, 40)
        for j in order:
            c0 = cs[j]
            tj = np.clip(r.normal(.93 - .16 * abs(c0) / spr, .05), .62, .995) if k != 7 else 1.
            e = c0 * (1 - conv) + r.normal(0, .05)
            ln = np.clip(t / tj, 0, 1)
            cen = lambda q: .5 + c0 + (e - c0) * q**1.7 + .022 * np.sin(q * 5. + ph[0] + c0 * 4) * q + .010 * np.sin(
                q * 12. + ph[1] + j)
            hwj = hw * r.uniform(.85, 1.15)
            hh = lambda q: hwj * (1 - .86 * q**2.2) if k != 7 else hwj * np.ones_like(q)
            lum = r.normal(0, .10)
            if sol > 0:
                q = np.linspace(0, min(1, sol / tj + .12), 30)
                L_ = np.stack([(cen(q) - hh(q) * .86) * W / 4, q * tj * H / 4], 1)
                R_ = np.stack([(cen(q) + hh(q) * .86) * W / 4, q * tj * H / 4], 1)
                cv2.fillPoly(mass, [np.round(np.vstack([L_, R_[::-1]]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            for s in sorted(np.clip(r.normal(0, .50, ns), -1, 1), key=lambda s: -abs(s) + r.normal(0, .3)):
                l_ = tj * np.clip(1 - abs(r.normal(0, .10)) - .10 * abs(s), .4, 1) if k != 7 else 1.
                q = np.linspace(0, 1, 40)
                wob = .007 * np.sin(q * r.uniform(5, 11) + r.uniform(0, 6))
                x = cen(q * l_ / tj) + s * hh(q * l_ / tj) + wob * (1 if k != 7 else .4)
                b = np.clip(.44 + .30 * (1 - s * s) + lum + r.normal(0, .10), .10, 1.)
                w = r.uniform(1.0, 1.75)
                P = np.stack([x * W, q * l_ * H], 1)
                for (s0, s1, f) in ((0, .6, 1.), (.6, .86, .78), (.86, 1., .5)):
                    i0, i1 = int(s0 * 39), int(s1 * 39) + 1
                    cv2.polylines(
                        im, [np.round(P[i0:i1] * 16).astype(np.int32)], False, (int(b * 255), 255, 0),
                        max(1, int(round(w * f * S / 1.9))), cv2.LINE_AA, 4)
        f = cv2.resize(im.astype(np.float32) / 255, (RW, RH), interpolation=cv2.INTER_AREA)
        a = f[..., 1]
        g = f[..., 0] / np.maximum(a, .02)
        y = np.linspace(0, 1, RH)[:, None]
        ms = blurs(cv2.resize(mass.astype(np.float32) / 255, (RW, RH), interpolation=cv2.INTER_AREA), 1.2) * np.clip(
            (sol - y) / .22, 0, 1)
        al = np.maximum(np.clip(a * 1.2, 0, 1), ms)
        g = np.where(a > .04, g, .40)
        g = g * (1 - .38 * np.clip(1 - a, 0, 1) * (k != 7))
        g = g * (.70 + .30 * np.clip(y / .09, 0, 1)) if k != 7 else g
        hx = blurs(g, 1.1)
        nx = np.clip(-np.gradient(hx, axis=1) * 2.2 - np.gradient(blurs(g, 4.), axis=1) * 7., -1, 1)
        x0 = k * 128 + 1
        col[:RH, x0:x0 + RW] = np.clip(g, 0, 1)[..., None] * np.array([1., .988, 1.02])
        M[:RH, x0:x0 + RW] = np.dstack([nx * .5 + .5,
                                        np.full_like(nx, .5), al if k != 7 else np.ones_like(al)])
        col[:RH, x0 - 1] = col[:RH, x0]
        col[:RH, x0 + RW] = col[:RH, x0 + RW - 1]
    K.C[LAY][:960] = np.clip(col, 0, 1)
    K.M[LAY][:960] = M
    K.used[LAY][:960] = True

# ------------------------------------------------------------------ ribbons
CARDS = []

def lock(
        P, wd, k, W=None, n=12, arch=.24, tw=0., wave=None, shade=1., cols=2, tip=.5, nb=.60, root=.72, flipu=False,
        lift=0., v1=1., mid=1., out=None):
    """one lock: P control points from root to tip; k which painted lock; wave = (width, turns, phase): a loose spiral that grows towards the ends"""
    P = catmull(np.asarray(P, float), n * 4)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    q = np.linspace(0, s[-1], n)
    P = np.stack([np.interp(q, s, P[:, c]) for c in range(3)], 1)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0))
    o = P - np.stack([0 * t, 0 * t + HC[1] + .004, np.minimum(P[:, 2], HC[2])], 1) if out is None else np.broadcast_to(
        np.asarray(out, float), P.shape).copy()
    o = unit(o - T * (o * T).sum(1, keepdims=True))
    x = unit(np.cross(T, o))
    if wave:
        A, f, ph = wave
        e = A * smooth(.12, .85, t)
        P = P + x * (e * np.sin(2 * pi *
                                (t * f) + ph))[:, None] + o * (e * .62 * np.cos(2 * pi *
                                                                                (t * f) + ph) + e * .30)[:, None]
        T = unit(np.gradient(P, axis=0))
        o = unit(o - T * (o * T).sum(1, keepdims=True))
        x = unit(np.cross(T, o))
    a = tw * (t - .2) + (0 if not wave else .55 * smooth(.2, .9, t) * np.sin(2 * pi * (t * wave[1]) + wave[2] + .6))
    xx = x * np.cos(a)[:, None] + o * np.sin(a)[:, None]
    oo = -x * np.sin(a)[:, None] + o * np.cos(a)[:, None]
    w = wd * np.interp(t, [0, .10, .35, .70, 1.], [.66, .88, 1., .94 * mid, tip])
    q = np.linspace(-1, 1, cols + 1)
    R = P[:, None] + xx[:, None] * (q[None, :, None] * w[:, None, None]) + oo[:, None] * (
        (1 - q**2)[None, :, None] * w[:, None, None] * arch + lift)
    nn = unit(oo[:, None] + xx[:, None] * (q[None, :, None] * arch * 1.7))
    rad = R - (HC + np.array([0, .004, -.03]))
    rad[..., 2] = np.where(R[..., 2] < HC[2] - .03, 0, rad[..., 2])
    nn = unit(nn * (1 - nb) + unit(rad) * nb)
    u = (k * 128 + 1 + (q * .5 + .5) * (RW - 1) + .5) / 1024
    u = u[::-1] if flipu else u
    v = v1 * t * (RH - 1) / 1024
    UV = np.stack(np.broadcast_arrays(u[None], v[:, None]), -1)
    sh = np.interp(t, [0, .12, .4, 1.], [root, .88, 1., 1.04]) * shade
    CARDS.append((R, nn, UV, np.repeat(sh[:, None], cols + 1, 1), t, W, None))
    return P

sm_ = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
one = lambda V: np.ones(len(V))

def chainw(ch):
    def f(V):
        w = {'head': np.zeros(len(V))}
        for n, mix in ch:
            pts = HB[n]
            z = np.array([p[2] for p in pts])
            u = np.interp(-V[:, 2], -z, np.arange(len(z)))
            h = np.clip(1 - u / .55, 0, 1) * (V[:, 2] > z[0] - .10)
            w['head'] += h * mix(V)
            for k in range(len(pts) - 1):
                b = np.clip(1 - np.abs(u - (k + .5)), 0, 1)
                b = np.where((k == 0) & (u < .5), 1, b)
                b = np.where((k == len(pts) - 2) & (u > k + .5), 1, b)
                w[f'{n}{k}'] = w.get(f'{n}{k}', 0) + b * (1 - h) * mix(V)
        tt = sum(w.values())
        return {b: q / np.maximum(tt, 1e-6) for b, q in w.items() if np.max(q) > .004}

    return f

mc = lambda V: np.exp(-(V[:, 0] / .050)**2) + 1e-4
ml = lambda V: np.exp(-((V[:, 0] - .085) / .050)**2) + 1e-4
mr = lambda V: np.exp(-((V[:, 0] + .085) / .050)**2) + 1e-4
BACKW = chainw([('hc', mc), ('hl', ml), ('hr', mr)])
FL = chainw([('fl', one)])
FR = chainw([('fr', one)])
HEAD = lambda V: {'head': np.ones(len(V))}

# ------------------------------------------------------------------ hanging strands
def bodyfield(K):
    """what the hair rests on: her head, neck and bodice, and the two great puffs of the sleeves"""
    I = [
        i for i in body if min(Z[j] for j in F0[i]) > .97 and max(
            ARM[j] for j in F0[i]) < .55 and not any(j in FC.socket or j in FC.inmouth for j in F0[i])
    ]
    u = np.array(sorted({j
                         for i in I
                         for j in F0[i]}))
    mp = {j: n
          for n, j in enumerate(u)}
    V = W0[u]
    N, _ = vnormals(V, [tuple(mp[j] for j in F0[i]) for i in I])
    V = V + N * np.interp(V[:, 2], [1.0, 1.36, 1.43, 1.46], [.010, .010, .008, .0])[:, None]
    q = .0125
    A = np.vstack([V] + [V[[mp[a] for a in F0[i]]].mean(0)[None] for i in I])
    Nf = np.vstack([N] + [unit(N[[mp[a] for a in F0[i]]].mean(0))[None] for i in I])
    F = Field((-.30, -.27, 1.00), (.30, .25, 1.70), q)
    F.body(A, Nf)
    for S in 'LR':
        v = np.vstack([np.asarray(p.lo[0]) for p in K.P if p.name.startswith('puff' + S)])
        lo, hi = v.min(0), v.max(0)
        F.ell((lo + hi) / 2, (hi - lo) / 2 * (.98, .98, .98), k=.02)
    return F

def hang(roots, dirs, lens, F, skin, way, n=22, frames=110, stiff=2e-6):
    """strands fixed at the root, otherwise free: laid outside the body first, on the side given by way, then left to slide until they rest"""
    from scipy.ndimage import map_coordinates
    m = len(roots)
    s = np.linspace(0, 1, n)
    X = np.zeros((m, n, 3))
    g_ = F.d.reshape(F.n)
    at = lambda p: map_coordinates(g_, [[(p[k] - F.o[k]) / F.h] for k in range(3)], order=1, mode='nearest')[0]
    for i, (r, d, l) in enumerate(zip(roots, dirs, lens)):
        w = np.asarray(way(r), float)
        h = l / (n - 1)
        X[i, 0] = r
        X[i, 1] = r + d * h
        push = 0.
        for j in range(2, n):
            p = X[i, j - 1] + np.array([0, 0, -h])
            k = 0
            while at(p) < skin + .004 and k < 60:
                p = p + w * .004
                k += 1
            v_ = p - X[i, j - 1]
            X[i, j] = X[i, j - 1] + v_ / np.linalg.norm(v_) * h
    I = np.arange(m * n).reshape(m, n)
    e = lambda k: np.stack([I[:, :-k].ravel(), I[:, k:].ravel()], 1)
    sg = lambda k: np.repeat(np.asarray(lens) * k / (n - 1), n - k)
    w = np.ones((m, n))
    w[:, :2] = 0
    Y = drape(
        X.reshape(-1, 3), [(e(1), sg(1), 1e-9), (e(2), sg(2) * .995, stiff), (e(4), sg(4) * .985, stiff * 9)],
        w.ravel(), field=F, skin=skin, fric=.35, grav=(0, 0, -9.8), damp=.97, frames=frames, sub=10)
    return Y.reshape(m, n, 3)

PL = lambda f: (lerp(.98, pi, f), .60 - .17 * f)  # the line of the plaits: from the temple to the bow

def comb(K):
    r = np.random.default_rng(21)
    BOW = skull(pi, .42, .020)
    F = bodyfield(K)
    done = {}
    # dark undercoat so that no skin shows between the locks
    el = np.linspace(pi / 2 - .01, -.62, 17)
    az = np.linspace(-pi, pi, 49)
    lim = lambda a: hairline(a) + .10
    P = np.array([[skull(a, max(e, float(lim(a))), .0035) for a in az] for e in el])
    fl = (gridN(P) * (P - HC)).sum() < 0
    n, m = P.shape[:2]
    u = np.linspace(0, 6, m)
    uu = ((np.abs(u % 2 - 1)) * (RW - 3) + 7 * 128 + 2) / 1024
    vv = np.linspace(.12, .80, n) * (RH - 1) / 1024
    V = P.reshape(-1, 3)
    UV = np.stack(np.broadcast_arrays(uu[None], vv[:, None]), 2).reshape(-1, 2)
    p = K.add('scalp', (V, gridF(n, m, fl), UV), (V, gridF(n, m, fl), UV), LAY, None, 'hair', HEAD(V), tint=TINT * .66)
    p.floor = .50
    p.ln0 = (gridN(P) * (-1 if fl else 1)).reshape(-1, 3)
    # ---- the long hair below the plaits, four coats deep
    for c, (cnt, wd, sh, skin, zz) in enumerate(((14, .0200, .46, .008, 1.10), (17, .0175, .64, .014, 1.085),
                                                 (21, .0148, .84, .020, 1.07), (25, .0118, 1.02, .026, 1.05))):
        sp = (1.62, 1.60, 1.40, 1.26)[c]
        a = np.linspace(-sp, sp, cnt) + r.normal(0, .030, cnt)
        ak = pi - a
        f = (np.abs(ak) - .98) / (pi - .98)
        el0 = np.array([PL(q)[1] - .03 - .035 * c for q in f])
        R0 = skull(ak, el0, .006 + .004 * c)
        D = unit(skull(ak, el0 - .16, .010 + .005 * c) - R0)
        zt = zz + .055 * np.abs(np.sin(a))**2 + r.normal(0, .022, cnt)
        X = hang(R0, D, R0[:, 2] - zt + .045, F, skin, lambda r: unit(np.array([r[0] * 1.2, .085, 0])))
        done[c] = X
        for i in range(cnt):
            lock(
                X[i], wd * r.uniform(.88, 1.18),
                int(r.integers(0, 3)) if c < 2 else int(r.integers(1, 4)) if c < 3 else int(r.integers(2, 5)), BACKW,
                (17, 20, 26, 28)[c], .26, r.normal(0, .18),
                (r.uniform(.0085, .0140) * (1 + .22 * c), r.uniform(1.7, 2.3), r.uniform(0, 1.1) + (a[i] > 0) * pi),
                sh * r.uniform(.70, 1.14), 2, flipu=r.random() < .5, root=.46, tip=.46)
    # ---- the locks that fall forward over her shoulders
    for s, ch in ((1, FL), (-1, FR)):
        for c, (cnt, wd, sh, skin) in enumerate(((5, .0160, .50, .007), (7, .0115, .80, .013), (9, .0082, 1.03, .019))):
            q = np.linspace(0, 1, cnt)
            a = s * (lerp(1.10, 1.62, q) + r.normal(0, .03, cnt))
            el0 = np.array([PL((abs(x) - .98) / (pi - .98))[1] - .02 - .03 * c for x in a])
            R0 = skull(a, el0, .006 + .004 * c)
            D = unit(skull(a, el0 - .18, .010 + .005 * c) - R0)
            D = unit(D + np.array([s * .10, -.42, 0])[None] * (1 - .55 * q)[:, None])
            zt = lerp(1.13, 1.20, q) + r.normal(0, .018, cnt) - .012 * c
            X = hang(R0, D, R0[:, 2] - zt + .03, F, skin, lambda r, s=s: unit(np.array([s * .10, -1., 0])))
            for i in range(cnt):
                lock(
                    X[i], wd * r.uniform(.9, 1.15),
                    int(r.integers(0, 3)) if c < 1 else int(r.integers(2, 5)), ch, 30, .28, s * r.normal(.1, .15),
                    (r.uniform(.0085, .0130), r.uniform(1.7, 2.3), r.uniform(0, 1.3) + (s < 0) * pi),
                    sh * r.uniform(.70, 1.14), 2, flipu=r.random() < .5, root=.50, tip=.42)
            done[f'{s}{c}'] = X
    # ---- drawn back from the parting to the plaits
    part = .36

    def par(f, s):
        ph = lerp(.50, pi - .62, f)
        v = unit(np.array([part * np.cos(ph * .5)**2 + s * .014, -np.cos(ph), np.sin(ph)]))
        az_, el_ = np.arctan2(v[0], -v[1]), np.arcsin(v[2])
        return skull(az_, el_, .0125)

    for s in (-1, 1):
        for c in (0, 1):
            cnt = 19 if s < 0 else 15
            for i in range(cnt):
                f = np.clip((i + .5 * c + .2) / cnt + r.normal(0, .008), 0, 1)
                p0 = par(f**.95, s)
                ae, ee = PL(np.clip(f * 1.06 - .02, 0, 1))
                ae *= s
                end = skull(ae, ee - .015, .010 + .003 * c)
                d0 = unit(p0 - HC)
                d1 = unit(end - HC)
                p = [p0]
                low = sm_(.34, .0, f)
                for t in (.16, .34, .54, .78):
                    d = unit(
                        d0 * (1 - t) + d1 * t +
                        np.array([0, -.10 * (1 - f) + .02, .05 - .16 * low * (1 if s < 0 else .5)]) * np.sin(pi * t))
                    a = np.arctan2(d[0], -d[1])
                    e = np.arcsin(d[2])
                    p.append(
                        skull(
                            a, max(e,
                                   float(hairline(a)) + .035),
                            np.interp(t, [0, .16, .34, .54, .78, 1], [.0125, .0205, .0235, .0225, .0165, .010]) +
                            .0032 * c + .0040 * low * (t < .6)))
                p += [end, skull(ae + s * .05, ee - .13, .007)]
                lock(
                    p, .0168 * r.uniform(.88, 1.12),
                    int(r.integers(0, 3)) if c == 0 else int(r.integers(1, 4)), HEAD, 24 if s < 0 else 20, .22,
                    s * r.normal(.02, .08), None, (.74, 1.0)[c] * r.uniform(.80, 1.10), 2, flipu=r.random() < .5,
                    root=.62, tip=.74, nb=.72, v1=.62)
    # ---- the long sweep: out of the parting, slantwise over the brow, down past her right cheek and over the shoulder
    ARC = np.array([(.00, .36, .500, .0125), (.10, .20, .545, .0210), (.24, -.06, .500, .0255),
                    (.38, -.31, .375, .0265), (.52, -.53, .205, .0265), (.66, -.71, -.010, .0265),
                    (.80, -.835, -.250, .0265), (.92, -.905, -.480, .0255)])
    SW = ((0., .0140, 1, 1.03, 1.235, 0.), (.09, .0155, 0, .95, 1.195, .10), (.19, .0158, 2, 1.02, 1.160, .22),
          (.30, .0156, 1, .88, 1.130, .36), (.42, .0152, 0, 1.03, 1.175, .50), (.55, .0148, 2, .94, 1.140, .64),
          (.69, .0142, 3, 1.05, 1.190, .78), (.84, .0136, 3, .96, 1.150, .92), (.03, .0066, 4, 1.10, 1.300, -.05),
          (.15, .0060, 4, 1.12, 1.265, .06), (.36, .0058, 5, 1.12, 1.285, .30), (.60, .0060, 4, 1.08, 1.250, .60))
    for j, (b, wd, k, sh, zt, h_) in enumerate(SW):
        p = []
        thin = wd < .009
        for t, az_, el_, o_ in ARC:
            e0 = el_ + b * (.62 * (1 - t) + .30 * t)
            v = .36 * np.cos(min(e0, 1.3) * .5)**2
            a0 = np.arctan2(v, np.cos(min(e0, 1.3))) - .012
            w = smooth(0, .34, t)
            az2 = lerp(a0, az_ - .16 * b * t, w)
            p.append(
                skull(
                    az2, e0,
                    o_ + (.0035 if thin else 0) + .0030 * np.sin(pi * t) * (j % 3) * .6 + .004 * b * np.sin(pi * t)))
        x0, y0, z0 = p[-1]
        c_ = (-.0775 - .0070 * h_, -.0880 + .0320 * h_)  # beside the jaw it lets go of the head
        p += [
            np.array([lerp(x0, c_[0], .75), lerp(y0, c_[1], .75), 1.478]),
            np.array([c_[0] - .0005, c_[1] - .006, 1.430])
        ]
        f_ = lambda z: np.array([
            c_[0] - .0025 - .0110 * np.clip((1.40 - z) / .15, 0, 1), c_[1] - .0210 - .0250 * np.clip(
                (1.40 - z) / .15, 0, 1) - .0120 * np.clip((1.26 - z) / .1, 0, 1), z
        ])
        p += [f_(z) for z in (1.37, 1.30, 1.23, 1.17) if z > zt + .025] + [f_(zt)]
        lock(
            p, wd, k, FR, 58, .24, -.10 + r.normal(0, .05), (.0075, 1.45, 2.3 + .30 * j), sh, 2, flipu=j % 2 == 1,
            root=.70, tip=.32, nb=.60)
    # ---- on the other side a few locks escape before the ear
    for i, (e0, zt, wd, k, dx) in enumerate(((.10, 1.24, .0100, 3, 0.), (.02, 1.33, .0078, 4, .002),
                                             (.18, 1.19, .0092, 2, .006), (-.04, 1.40, .0050, 5, -.002))):
        p = [
            skull(.92, e0 + .30, .012),
            skull(1.00, e0 + .12, .0175),
            skull(1.06, e0 - .06, .0170), (.0745 + dx, -.074, 1.540), (.0730 + dx, -.082, 1.500),
            (.0690 + dx, -.088, 1.462), (.0665 + dx, -.094, 1.425)
        ]
        zs = [z for z in (1.36, 1.29, 1.22) if z > zt + .02]
        f_ = lambda z: (
            .0690 + dx + .012 * np.clip((1.42 - z) / .15, 0, 1), -.100 - .036 * np.clip(
                (1.40 - z) / .15, 0, 1) - .014 * np.clip((1.27 - z) / .1, 0, 1), z)
        lock([np.asarray(q, float) for q in p + [f_(z) for z in zs] + [f_(zt)]], wd, k, FL, 40, .26, .12,
             (.0060, 1.5, .5 + .6 * i), r.uniform(.98, 1.08), 2, flipu=False, root=.80, tip=.30, nb=.55)
    # ---- short fine hairs along the edge, so that the brow does not end in a line
    for i in range(30):
        s = 1 if i < 20 else -1
        q = (i % 20 + .5) / 20 if s > 0 else (i - 20 + .5) / 10
        a0 = (lerp(.38, 1.02, q) if s > 0 else lerp(.32, -.16, q)) + r.normal(0, .012)
        e0 = float(hairline(a0)) + r.uniform(-.004, .030)
        b1 = s * r.uniform(.16, .30)
        up_ = r.uniform(.12, .20) * (1 - .4 * q)
        lock([
            skull(a0, e0, .0030),
            skull(a0 + b1 * .35, e0 + up_ * .75, .0095 + r.uniform(0, .003)),
            skull(a0 + b1 * .75, e0 + up_ * 1.15, .0160),
            skull(a0 + b1 * 1.25, e0 + up_ * 1.1, .0185)
        ], r.uniform(.0075, .0110), 6, HEAD, 10, .12, r.normal(0, .2), None, r.uniform(.85, 1.08), 1, flipu=r.random()
             < .5, root=.80, tip=.75, nb=.7)
    # ---- loose hairs over the brow and temple
    for a0, e0, P_ in ((.34, .60, ((.16, .50, .030), (.02, .26, .030), (-.03, .02, .024))),
                       (.38, .72, ((.44, .56, .028), (.55, .28, .027), (.60, .02, .020), (.58, -.22, .014))),
                       (.30, .66, ((-.05, .58, .034), (-.30, .36, .036), (-.42, .08, .030), (-.46, -.16, .022)))):
        lock([skull(a0, e0, .0125)] + [skull(*q) for q in P_], .0052, 5, HEAD, 16, .1, r.normal(0, .2),
             (.0035, 1.1, r.uniform(0, 6)), 1.08, 1, root=.8, tip=.5)
    # ---- stray hairs
    for i in range(14):
        a = r.uniform(-2.8, 2.8)
        e = r.uniform(.5, 1.2)
        lock([
            skull(a, e, .012),
            skull(a * 1.03, e - .28, .027),
            skull(a * 1.06, e - .56, .034) + r.normal(0, .005, 3),
            skull(a * 1.10, e - .82, .036) + r.normal(0, .009, 3)
        ], .0085, 6, HEAD, 9, .1, r.normal(0, .4), None, 1.05, 1, tip=.5)
    top = done[3]
    for i in range(12):
        X = top[int(r.integers(4, len(top) - 4))]
        o = unit(np.stack([X[:, 0], X[:, 1] - .0, 0 * X[:, 0]], 1))
        lock(
            X + o * .012 + r.normal(0, .004, 3), .0110, int(r.integers(5, 7)), BACKW, 14, .1, r.normal(0, .5),
            (.012, 1.4, r.uniform(0, 6)), 1.06, 1, tip=.4)
    flush(K)
    plaits(K, BOW)
    bow(K, skull(pi, .42, .036))
    roses(K)

def flush(K):
    by = {}
    for c in CARDS:
        by.setdefault(id(c[5]), []).append(c)
    for q, cs in enumerate(by.values()):
        V = []
        F = []
        UV = []
        N = []
        S = []
        o = 0
        for R, nn, uv, sh, t, W, tint in cs:
            n, m = R.shape[:2]
            V.append(R.reshape(-1, 3))
            N.append(nn.reshape(-1, 3))
            UV.append(uv.reshape(-1, 2))
            S.append(sh.ravel())
            f = gridF(n, m, True)
            F += [tuple(i + o for i in x) for x in f]
            o += n * m
        V, N, UV, S = np.vstack(V), np.vstack(N), np.vstack(UV), np.concatenate(S)
        p = K.add(f'hair{q}', (V, F, UV), (V, F, UV), LAY, None, 'hair', cs[0][5](V), tint=TINT * S[:, None], two=True)
        p.ln0 = N
        p.floor = .30
    CARDS.clear()

def plaits(K, bow):
    """three strands that cross over one another, from each temple to the bow. each is flat where it lies on top and dives under the next"""
    for side in (-1, 1):
        n = 92
        C = catmull([
            skull(side * PL(f)[0],
                  PL(f)[1], o)
            for f, o in ((-.03, .015), (.08, .0235), (.26, .0270), (.48, .0285), (.70, .0285), (.90, .0265))
        ] + [bow + np.array([side * .012, .004, 0])], n * 3)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
        q = np.linspace(0, s[-1], n)
        C = np.stack([np.interp(q, s, C[:, k]) for k in range(3)], 1)
        s = q
        T = unit(np.gradient(C, axis=0))
        O = unit(C - HC)
        O = unit(O - T * (O * T).sum(1, keepdims=True))
        X = np.cross(T, O)
        w = s * 2 * pi / .0330
        q = s / s[-1]
        big = np.interp(q, [0, .08, .85, 1], [.55, 1., .92, .66])
        for k in range(3):
            p = w + k * 2 * pi / 3
            P = C + X * (np.sin(p) * .0078 * big)[:, None] + O * (np.sin(2 * p) * .0032 * big)[:, None]
            Tt = unit(np.gradient(P, axis=0))
            o = unit(O - Tt * (O * Tt).sum(1, keepdims=True))
            x = np.cross(Tt, o)
            m = 7
            an = np.linspace(0, 2 * pi, m)
            R = P[:, None] + x[:, None] * (np.cos(an)[None, :, None] * (.0061 * big)[:, None, None]) + o[:, None] * (
                np.sin(an)[None, :, None] * (.0044 * big)[:, None, None])
            N_ = unit(
                x[:, None] * (np.cos(an) / .0061)[None, :, None] + o[:, None] * (np.sin(an) / .0044)[None, :, None])
            V = R.reshape(-1, 3)
            g_ = gridN(R, True)
            fl = (g_ * N_).sum() < 0
            F = gridF(n, m, fl)
            u = np.tile(np.linspace(0, 1.7, m) % 1., n)
            u = np.tile(np.abs(np.linspace(0, 2, m) - 1), n)
            vv = np.repeat(s / .42 + k * .21, m)
            UV = np.stack([(7 * 128 + 10 + u * (RW - 20)) / 1024, (.08 + np.abs(vv % 2 - 1) * .8) * (RH - 1) / 1024], 1)
            top = np.sin(2 * p)
            pc = K.add(
                f'plait{side}{k}', (V, F, UV), (V, F, UV), LAY, None, 'hair', {'head': np.ones(len(V))},
                tint=TINT * np.interp(top, [-1, .2, 1], [.42, .92, 1.12]).repeat(m)[:, None])
            pc.ln0 = (unit(N_ * .8 + unit(R - HC) * .35)).reshape(-1, 3)
            pc.floor = .35

def ribbonloop(ctr, s, rx, rz, wd, n=40, m=9, droop=.01, back=.02, sag=0.):
    """half a bow: a band that swells out from the knot and is pinched into pleats where it returns"""
    t = np.linspace(0, 1, n)
    an = t * 2 * pi
    q = np.linspace(-1, 1, m)
    R = []
    for a in an:
        w = wd * (.30 + .70 * np.sin(a / 2)**.7)
        px = s * (.010 + rx * np.sin(a / 2)**1.05)
        pz = rz * np.sin(a) - droop * np.sin(a / 2)**2
        py = back * np.sin(a / 2) + .35 * rz * np.cos(a)
        pin = (1 - np.sin(a / 2)**.6)
        cr = .010 * pin * np.cos(q * 9) + .004 * np.sin(q * 5 + a * 2) * (1 - pin)
        R.append(
            np.stack([
                np.full(m, px) + .006 * np.abs(q) * np.sin(a / 2) * s, py + cr *
                (1 if np.cos(a) > 0 else -1) + .30 * q * w, pz + .95 * q * w
            ], 1) + ctr)
    return np.array(R)

def satin(c):
    n = np.tile(fbm(512, 2.2, 6), (2, 3))[:c.H, :c.W]
    m = np.sin(c.v * c.H * .35 + n * 2) * .5 + .5
    e = np.clip(1 - np.minimum(c.v, 1 - c.v) / .055, 0, 1)
    return dict(
        col=mixc((.060, .050, .070), (.115, .098, .128), m * .6) * (.5 + .5 * c.ao)[..., None] *
        (1 + .5 * e * (np.sin(c.u * c.W * .9) > 0))[..., None], rough=.40 + .10 * m, h=m * 1.5e-5 + e * 1e-4)

def bow(K, c):
    W = lambda V: {'head': np.ones(len(V))}
    K.BOWR
    for i, s in enumerate((-1, 1)):
        for j, (rx, rz, wd, dr) in enumerate(((.082, .026, .024, .006), (.060, .020, .018, -.004))):
            R = ribbonloop(c + np.array([0, .006 * j, .004 * j]), s, rx, rz, wd, 34, 7, dr, .012)
            gp(
                K, f'hbow{s}{j}', R, L['silk'], K.BOWR, 'silk', W, paint=satin if i == 0 and j == 0 else None, u=None,
                two=True)
    V, F, _ = tube([c + (-.013, .006, 0), c + (0, .016, 0), c + (.013, .006, 0)], [.010, .0155, .010], 12, 1, 1,
                   flat=.8)
    K.add(
        'hknot', (V, F, None),
        (V, F, np.stack([np.linspace(0, 1, len(V)),
                         (V[:, 2] - V[:, 2].min()) / np.ptp(V[:, 2])], 1)), L['silk'], K.BOWR, 'silk', W(V))
    for s in (-1, 1):  # short tails lost among the hair
        pts = [
            c + (s * .006, .010, -.008), c + (s * .024, .026, -.050), c + (s * .034, .034, -.105),
            c + (s * .046, .036, -.165)
        ]
        P = catmull(pts, 12)
        q = np.linspace(-1, 1, 5)
        R = np.array([
            p + np.stack([q * w, .006 * np.sin(q * 3 + i * .6),
                          np.where(i == 11, -.014 * np.abs(q), 0)], 1)
            for i, (p, w) in enumerate(zip(P, np.linspace(.009, .020, 12)))
        ])
        gp(K, f'htail{s}', R, L['silk'], K.BOWR, 'silk', W, two=True)

# ------------------------------------------------------------------ roses
def roses(K):
    """three dark roses and a bud above her left ear, with leaves of black silk"""
    r = np.random.default_rng(5)
    RR = (524, 4, 700, 180)
    X0, Y0, X1, Y1 = RR
    h, w = Y1 - Y0, X1 - X0
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    u, v = (xx + .5) / w, (yy + .5) / h
    n = fbm(256, 1.4, 9)[:h, :w]
    vein = np.exp(-(((u - .5) * np.cos(v * 1.2) * 7) % 1 - .5)**2 / .010) * .25
    c = mixc((.16, .008, .022), (.52, .030, .062), np.clip(1.1 * v**1.4 + .10 * n, 0, 1))
    c = mixc(c, (.72, .10, .14), .6 * smooth(.86, 1., v))
    c *= (1 - .16 * vein)[..., None]
    K.C[L['det']][Y0:Y1, X0:X1] = c
    K.M[L['det']][Y0:Y1, X0:X1] = np.dstack([np.full((h, w, 2), .5), .52 - .10 * v])
    K.used[L['det']][Y0:Y1, X0:X1] = True

    def petal(o, x, y, z, ang, R, H, wd, curl, m=6, k=5):
        """one petal: a cupped patch standing at angle ang round the heart, rolled outward at the rim"""
        a = ang + np.linspace(-wd, wd, m)
        q = np.linspace(0, 1, k)
        P = []
        for j in range(k):
            t = q[j]
            rim = 1 - .10 * (np.linspace(-1, 1, m)**2) * t
            rr = R * (.18 + .82 * np.sin(t * 1.35)**.9) + curl * t**4 * (1 + .25 * np.sin(a * 5))
            P.append(
                o + x * (np.cos(a) * rr)[:, None] + y * (np.sin(a) * rr)[:, None] + z *
                ((H * t - curl * .55 * t**5) * rim)[:, None])
        return np.array(P)

    def rose(o, z, S, nm, tint):
        z = unit(np.asarray(z, float))
        x = unit(np.cross(z, (0, 0, 1.)) + 1e-6)
        y = np.cross(z, x)
        V = []
        F = []
        U = []
        N = []
        b = 0
        for ring, (cnt, R, H, wd, cu) in enumerate(
            ((3, .18, .62, 1.35, .0), (4, .36, .66, 1.05, .05), (5, .60, .60, .86, .12), (5, .86, .44, .80, .20))):
            for i in range(cnt):
                P = petal(o, x, y, z, i * 2 * pi / cnt + ring * .7 + r.normal(0, .07), R * S, H * S, wd, cu * S)
                g_ = gridN(P)
                ax = (P - (o + z * S * .2))
                fl = (g_ * ax).sum() < 0
                V.append(P.reshape(-1, 3))
                N.append((g_ * (-1 if fl else 1)).reshape(-1, 3))
                F += [tuple(q + b for q in f) for f in gridF(P.shape[0], P.shape[1], fl)]
                b += P.shape[0] * P.shape[1]
                U.append(
                    np.stack(
                        np.broadcast_arrays(
                            np.linspace(.04, .96, P.shape[1])[None],
                            np.linspace(.04, .98, P.shape[0])[:, None]), 2).reshape(-1, 2))
        V, N, U = np.vstack(V), np.vstack(N), np.vstack(U)
        p = K.add(nm, (V, F, U), (V, F, U), L['det'], RR, 'silk', {'head': np.ones(len(V))}, tint=tint, two=True)
        p.ln0 = N

    for i, (f, e, off, S, tn) in enumerate(
        ((.130, .075, .041, .0240, (1, 1, 1)), (.262, .110, .039, .0195, (.74, .68, .72)),
         (.225, -.105, .038, .0170, (.90, .86, .90)), (.045, -.050, .033, .0115, (.95, .9, .9)))):
        a, el = PL(f)
        o = skull(a, el + e, off - .012)
        z = unit(o - HC) + np.array([.0, -.10, .10])
        rose(o, z, S, f'rose{i}', tn)
    # leaves
    LR = (704, 4, 768, 132)
    X0, Y0, X1, Y1 = LR
    h, w = Y1 - Y0, X1 - X0
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    u, v = (xx + .5) / w * 2 - 1, (yy + .5) / h
    ed = (1 - np.abs(2 * v - 1)**2.2)**.75 * (.92 + .08 * np.abs(np.sin(v * 28)))
    al = np.clip((ed - np.abs(u)) * 12, 0, 1)
    rib = np.exp(-(u / .05)**2) + .6 * np.exp(-(((
        (v * 7 - np.abs(u) * 2.2) % 1) - .5) / .09)**2) * (np.abs(u) < ed * .9)
    K.C[L['det']][Y0:Y1, X0:X1] = mixc((.040, .044, .050), (.20, .20, .24),
                                       np.clip(rib, 0, 1) * .6)
    K.M[L['det']][Y0:Y1, X0:X1] = np.dstack([np.full((h, w, 2), .5), al])
    K.used[L['det']][Y0:Y1, X0:X1] = True
    for i, (f, e, ang, l) in enumerate(((.02, .10, 2.3, .040), (.13, .20, 1.5, .042), (.31, .17, .8, .044),
                                        (.33, -.10, -.5, .042), (.13, -.20, -1.7, .040), (-.03, -.02, 3.2, .034))):
        a, el = PL(f)
        o = skull(a, el + e * .7, .030)
        z = unit(o - HC)
        x = unit(np.cross((0, 0, 1.), z))
        y = np.cross(z, x)
        d = x * np.cos(ang) + y * np.sin(ang)
        sd_ = np.cross(z, d)
        q = np.linspace(0, 1, 6)
        s = np.linspace(-1, 1, 4)
        P = np.array([
            o + d * (t * l) + z * (.012 * np.sin(t * 2.6) - .004) + sd_ * (s * l * .27)[:, None] + z *
            (np.abs(s) * .004 * np.sin(pi * t))[:, None] for t in q
        ])
        g_ = gridN(P)
        fl = (g_ * z).sum() < 0
        V = P.reshape(-1, 3)
        U = np.stack(np.broadcast_arrays(np.linspace(.02, .98, 4)[None],
                                         np.linspace(.02, .98, 6)[:, None]), 2).reshape(-1, 2)
        p = K.add(
            f'hleaf{i}', (V, gridF(6, 4, fl), U), (V, gridF(6, 4, fl), U), L['det'], LR, 'lace',
            {'head': np.ones(len(V))}, two=True)
        p.ln0 = (g_ * (-1 if fl else 1)).reshape(-1, 3)
