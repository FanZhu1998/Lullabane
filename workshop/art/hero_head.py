# her face, eyes and lashes: porcelain skin, wine-dark lids, amethyst eyes
from hero_base import *
from face import TIP, BASE, LTOP, SEAM, LBOT, SULC, POG, MENT, KS

LAY, DET = 0, 7  # her skin has a sheet of its own; eyes, lashes and small things share another
mm = lambda P: np.stack([P[:, 0] * 1000, -P[:, 1] * 1000, (P[:, 2] - YZ) * 1000], 1)
# ---- the finished surface, and the lines the paint has to follow
_in = FC.socket

def _isl(i):
    t = VT[FT[i]].mean(0)
    return 'mouth' if t[0] > .74 and t[1] < .145 else 'face'

KIND_ = {i: _isl(i) for i in body}
HF_ = [
    i for i in body if min(Z[j] for j in F0[i]) > 1.378 and max(
        ARM[j] for j in F0[i]) < .1 and KIND_[i] == 'face' and not any(j in _in for j in F0[i])
]

def _caps(F):
    """stop the ends of the nostrils"""
    e = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]):
            e[(a, b)] = 1
    nx = {b: a for (a, b) in e if (b, a) not in e}
    out = []
    seen = set()
    for s in list(nx):
        if s in seen:
            continue
        L = [s]
        seen.add(s)
        while nx.get(L[-1], s) not in seen:
            L.append(nx[L[-1]])
            seen.add(L[-1])
        q = W0[L]
        if len(L) < 40 and np.ptp(q[:, 0]) < .012 and np.abs(q[:, 0]).max() < .02 and q[:, 2].mean() > 1.49:
            out.append(tuple(L))
    return out

CAPS = _caps([tuple(F0[i]) for i in HF_])
print('  nostril ends', [len(c) for c in CAPS])
_u = np.array(sorted({j for i in HF_ for j in F0[i]}))
_mp = {j: n for n, j in enumerate(_u)}
LV = W0[_u].copy()
LF = [tuple(_mp[j] for j in F0[i]) for i in HF_] + [tuple(_mp[j] for j in c) for c in CAPS]
HV, HF = catclark(LV, LF, n=2)
at_ = lambda L: mm(HV[[_mp[j] for j in L]])
UPC = [7, 6, 5, 4, 3, 2, 1, 0, 27, 26, 25, 24, 23, 22]
LOC = [7] + list(range(8, 23))
E = FC.eye
UP = at_([E[2][c] for c in UPC])
LO = at_([E[2][c] for c in LOC])
LOI = at_([E[1][c] for c in LOC])
UPI = at_([E[1][c] for c in UPC])
LIPB = at_(FC.lip[5])
LIPM = at_(FC.lip[0])
XC = LIPM[11, 0]
ZM = (LIPM[0, 2] + LIPM[19, 2]) / 2

def dense(P, n=160):
    """a line through points, evenly spaced along its length"""
    P = np.asarray(P, float)[:, [0, 2]] if np.asarray(P).shape[1] == 3 else np.asarray(P, float)
    Q = catmull(P, n * 3)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, Q[:, k]) for k in range(2)], 1)

def off(P, d):
    """the same line moved sideways, to the left of its direction"""
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    return P + np.stack([-t[:, 1], t[:, 0]], 1) * np.broadcast_to(d, (len(P), ))[:, None]

UPD, LOD, LOID = dense(UP), dense(LO), dense(LOI)
ut = np.linspace(0, 1, 160)
# ---- a flat drawing seen from the front, 11 px to the millimetre
K = 11.
X0, Z1 = -86., 78.
CW, CH = int(172 * K), int(192 * K)

def cv_(fn):
    import cairocffi as ca
    s = ca.ImageSurface(ca.FORMAT_A8, CW, CH)
    c = ca.Context(s)
    c.set_source_rgba(0, 0, 0, 1)
    c.set_line_cap(1)
    c.set_line_join(1)
    c.scale(K, -K)
    c.translate(-X0, -Z1)
    fn(c)
    return arr(s)

def poly(c, P, close=False):
    P = np.asarray(P)
    c.move_to(*P[0])
    [c.line_to(*p) for p in P[1:]]
    close and c.close_path()

def both_(fn):
    """draw it on her left, and mirrored on her right"""
    def f(c):
        fn(c)
        c.save()
        c.scale(-1, 1)
        fn(c)
        c.restore()

    return cv_(f)

def fillp(P):
    return lambda c: (poly(c, P, True), c.fill())

def lineP(P, w):
    """a line whose width changes along the way"""
    w = np.broadcast_to(w, (len(P), ))
    return np.vstack([off(P, w / 2), off(P, -w / 2)[::-1]])

def blurq(a, s):
    """wide blurs on a small copy"""
    if s < 10:
        return blurs(a, s)
    k = max(2, int(s // 5))
    h, w = a.shape
    b = cv2.resize(a.astype(np.float32), (w // k, h // k), interpolation=cv2.INTER_AREA)
    return cv2.resize(blurs(b, s / k), (w, h), interpolation=cv2.INTER_CUBIC)

BROW = np.array([(11.2, 12.2), (18, 13.7), (27, 16.4), (36, 19.0), (44.5, 20.2), (52, 18.5), (59.5, 13.8)])

def face_front():
    zz, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    x = X0 + (xx + .5) / K
    z = Z1 - (zz + .5) / K
    ax = np.abs(x)
    im = np.ones((CH, CW, 3), np.float32) * np.array([.925, .852, .822], np.float32)
    r = np.full((CH, CW), .44, np.float32)
    h = np.zeros((CH, CW), np.float32)
    e2 = lambda cx, cz, rx, rz, p=1.: np.exp(-(((ax - cx) / rx)**2 + ((z - cz) / rz)**2)**p)
    e1 = lambda cx, cz, rx, rz: np.exp(-(((x - cx) / rx)**2 + ((z - cz) / rz)**2))

    def tint(col, a):
        nonlocal im
        im = im + (np.array(col, np.float32) - im) * np.clip(a, 0, 1)[..., None]

    def band(p, q, w, soft=1.):
        """a soft stroke of the brush from p to q, w wide"""
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        L2 = d @ d
        t = np.clip(((ax - p[0]) * d[0] + (z - p[1]) * d[1]) / L2, 0, 1)
        e = np.hypot(ax - p[0] - t * d[0], z - p[1] - t * d[1])
        return np.exp(-(e / w)**2) * (1 - soft * np.abs(t * 2 - 1)**3)

    n1 = cv2.resize(fbm(512, 1.6, 3), (CW, CH))
    n2 = cv2.resize(fbm(1024, .8, 4), (CW, CH))
    n3 = cv2.resize(fbm(512, 2.4, 9), (CW, CH))
    im *= (1 + .013 * n1 + .009 * n2)[..., None]
    im[..., 0] *= 1 + .010 * n3
    im[..., 2] *= 1 - .008 * n3
    h += n2 * (2.2e-6 + 2.6e-6 * e2(0, -30, 24, 22) + 2.0e-6 * e2(34, -28, 18, 16))
    # the planes of the face, laid in as a painter would: light on brow, bridge and cheekbone, cool hollows at temple, cheek and jaw
    tint((.958, .902, .872), .42 * e2(0, 40, 26, 15) + .50 * e2(0, TIP * .40, 2.9, 18) + .46 * band(
        (30, -17), (52, -8), 6.5) + .34 * e2(0, POG - 1, 8, 6) + .30 * band((36, 13.2), (52, 11.5), 3.0))
    tint((.770, .695, .715), .44 * sm_(46, 68, ax) * sm_(-95, 30, z))
    tint((.745, .665, .695), .42 * sm_(MENT + 20, MENT - 6, z))
    tint((.800, .725, .745), .34 * e2(8.8, 6, 5, 12))
    tint((.80, .655, .625), .24 * e2(9.0, TIP * .5, 2.6, 16))
    tint((.690, .560, .570), .27 * band((64, -25), (31, -54 * KS), 10.))
    tint((.66, .53, .56), .12 * band((60, -33), (37, -52 * KS), 5.5))
    tint((.67, .55, .58), .30 * sm_(27, 54, z + .10 * ax))
    tint((.68, .56, .60), .26 * band((52, -62 * KS), (23, -99 * KS), 7.5))
    # blood under the skin: a little at the cheek, the wings of the nose, round the eyes and in the chin
    tint((.880, .590, .565), .24 * e2(37, -29, 16, 9))
    tint((.880, .560, .530), .30 * e2(9.3, TIP - 2.6, 7., 7) + .14 * e2(0, TIP + 1, 6, 5))
    tint((.890, .620, .590), .13 * e2(0, POG - 1, 9, 7))
    tint((.80, .50, .52), .24 * e2(17.5, -6, 6, 4))
    tint((.79, .52, .51), .34 * e2(0, SULC + .8, 9, 2.7))
    tint((.86, .68, .65), .20 * e2(0, (BASE + LTOP) / 2, 2.2, 4.6))
    # smoke round the eyes, rubbed in with a finger: deepest at the lashes and the outer corner, carried under the eye
    ex, ez = FC.EX, FC.EZ
    op = np.vstack([UPD, LOID[::-1]])
    m = both_(fillp(op))
    d = cv2.distanceTransform((m < .5).astype(np.uint8), cv2.DIST_L2, 5) / K
    mid = np.interp(
        ax, LOD[:, 0], (UPD[:, 1][np.argmin(np.abs(UPD[:, 0][:, None] - LOD[None, :, 0]), 0)] + LOD[:, 1]) / 2)
    wd_ = np.clip(ax - FC.XO + 3, 0, 12) * .55
    above = sm_(-1. - wd_, 1.5 + wd_, z - mid - np.clip(ax - FC.XO, 0, 30) * .16)
    out = sm_(ex - 9, ex + 16, ax)
    inn = sm_(ex - 6, FC.XI - 1, ax)
    rub = 1 + .16 * n1 + .10 * n3
    d_ = d * (1 + .09 * n1)
    tint((.470, .300, .345), .60 * rub * above * np.exp(-(d_ / (8.4 + 3.4 * out))**2.0) * (1 - .35 * inn))
    tint((.265, .130, .185),
         .70 * rub * above * np.exp(-(d_ / (5.3 + 3.6 * out))**2.0) * (.52 + .48 * out) * (1 - .45 * inn))
    tint((.085, .034, .058), .80 * above * np.exp(-(d_ / (2.7 + 2.9 * out))**1.7) * (.50 + .50 * out) * (1 - .25 * inn))
    tint((.560, .370, .415), .52 * rub * (1 - above) * np.exp(-(d_ / (6.6 + 1.2 * out))**1.9) * (.50 + .50 * out))
    tint((.275, .135, .190), .66 * rub * (1 - above) * np.exp(-(d_ / (3.0 + 1.3 * out))**1.6) * (.34 + .66 * out))
    tint((.070, .026, .046), .70 * (1 - above) * np.exp(-(d_ / 1.25)**1.5) * (.30 + .70 * out))
    tint((.935, .835, .815),
         .34 * e2(FC.XI - 1.2, -1.4, 1.9, 1.7) + .20 * above * np.exp(-((d - 2.0) / .9)**2) * e2(ex - 1, 7, 7, 7))
    r = r * (1 - .10 * above * np.exp(-(d / 6)**2))
    # the fold of the lid
    cr = np.interp(ut, [0, .12, .3, .5, .7, .9, 1], [.7, .95, 1., 1.05, 1.1, 1.1, 1.0])
    fold = off(UPD, 3.45 * cr)
    a_ = np.interp(ut, [0, .06, .2, .8, .97, 1], [0, .35, .95, 1., .8, .3])
    f = both_(
        lambda c: [(c.set_line_width(.66 * a_[i] + .06), c.move_to(*fold[i]), c.line_to(*fold[i + 1]), c.stroke())
                   for i in range(6, 158)])
    tint((.130, .050, .078), .70 * blurs(f, 3.4))
    tint((.76, .60, .60), .20 * blurs(both_(fillp(lineP(off(UPD, 5.3 * cr)[24:140], 1.3))), 9))
    # liner, close to the lashes, with a short sharp end; and the wet edge of the lower lid
    th = np.interp(ut, [0, .08, .3, .55, .8, 1.], [.35, .75, 1.05, 1.20, 1.55, 1.75])
    lp = np.vstack([off(UPD, th), off(UPD, -1.3)[::-1]])
    p = UPD[-1]
    q = off(UPD, th)[-8]
    wing = np.array([q, q + (1.9, .05), p + (5.0, 2.7), p + (2.2, .10), p + (-1.2, -.8)])
    w = both_(
        lambda c: (
            poly(c, lp, True), c.fill(), c.move_to(*wing[0]), c.curve_to(*(wing[1]), *(wing[1] + (.9, .6)), *wing[2]),
            c.curve_to(*(wing[3] + (.5, .4)), *wing[3], *wing[4]), c.close_path(), c.fill()))
    tint((.016, .008, .014),
         blurs(w, 2.8) * .985)
    r = r * (1 - w) + .50 * w
    lw = np.interp(ut, [0, .2, .6, .9, 1.], [.05, .25, .60, .95, 1.0])
    lo_ = both_(fillp(lineP(off(LOD, -.25 - lw / 2), lw)))
    tint((.040, .014, .026),
         blurs(lo_, 4.5) * .86)
    wl = both_(fillp(np.vstack([off(LOID, .4), LOD[::-1]])))
    tint((.690, .420, .430),
         blurs(wl, 2.) * .80 * (1 - .55 * out))
    r = r * (1 - wl) + .18 * wl
    tint((.70, .30, .32), .70 * e2(FC.XI + .6, -2.7, 1.2, 1.0))
    # brows, hair by hair: straight and low, lifting late
    rg = np.random.default_rng(7)
    ax_ = catmull(BROW, 80)

    def brows(c):
        for i in range(430):
            t = rg.random()**.95
            k = t * 78
            j = int(k)
            p = ax_[j] + (ax_[j + 1] - ax_[j]) * (k - j)
            dv = unit(ax_[j + 1] - ax_[j])
            n = np.array([-dv[1], dv[0]])
            w_ = np.interp(t, [0, .10, .38, .70, 1.], [1.05, 1.60, 1.62, .92, .16])
            o = rg.uniform(-1, 1)
            a = np.interp(t, [0, .10, .3, 1.], [1.05, .70, .34, .08]) - .32 * o * (1 - t * .6) + rg.normal(0, .07)
            d2 = dv * np.cos(a) + n * np.sin(a)
            L_ = np.interp(t, [0, .15, .6, 1.], [3.8, 5.2, 5.0, 3.4]) * rg.uniform(.72, 1.1)
            q_ = p + n * o * w_
            c.set_line_width(rg.uniform(.22, .38) * (1 - .35 * t))
            e_ = q_ + d2 * L_
            m_ = q_ + d2 * L_ * .55 + n * L_ * .05
            c.move_to(*q_)
            c.curve_to(*m_, *m_, *e_)
            c.stroke()

    b = both_(brows)
    tint((.360, .285, .315), .66 * np.clip(blurs(b, 15) * 2.0, 0, 1))
    tint((.120, .090, .108), .86 * np.clip(blurs(b, 1.2) * 1.08, 0, 1))
    h += blurs(b, 1.) * 2.8e-5
    # nose: shade beneath, a clean edge of light along the ridge
    tint((.52, .27, .27), .42 * e2(6.0, BASE + 3.3, 2.8, 1.1))
    tint((.66, .43, .42), .36 * e2(0, BASE + 2.1, 5.4, 2.1))
    tint((.72, .50, .48),
         .28 * np.exp(-((np.hypot(ax - 9.0, (z - TIP + 2.4)) - 4.4) / .9)**2) * (ax > 9.0) * (z > BASE + 2.8))
    tint((.985, .935, .905), .40 * e2(0, TIP + 3., 2.0, 2.2))
    r -= .09 * e2(0, TIP + 2, 3.5, 4) + .05 * e2(0, -10, 3, 18)
    # lips: dark rose, darker towards the seam, held shut
    half = np.vstack([LIPB[:12, [0, 2]], LIPB[12:, [0, 2]]])
    up = dense(LIPB[:12], 90)
    lo = dense(LIPB[11:], 90)
    out_ = np.vstack([up, lo[1:], (lo[::-1]) * (-1, 1), (up[::-1]) * (-1, 1)])
    L_ = cv_(lambda c: (poly(c, out_, True), c.fill()))
    ls = blurs(L_, 7.5)
    ml = np.interp(ax,
                   dense(LIPM[:12], 60)[:, 0],
                   dense(LIPM[:12], 60)[:, 1])
    dz = z - ml
    dd = cv2.distanceTransform((L_ > .5).astype(np.uint8), cv2.DIST_L2, 5) / K
    edge = np.clip(dd / 2.8, 0, 1)
    core = np.exp(-(np.where(dz > 0, dz / 2.9, dz / 4.0))**2)
    lip = mixc((.680, .345, .365), (.470, .105, .155), np.clip(core * 1.0 + .30 * (ax / XC)**2, 0, 1))
    lip = lip * (1 - .13 * sm_(-.3, .6, dz))[..., None]
    lip = mixc(lip, (.230, .026, .052), .80 * np.exp(-(dz / .95)**2))
    lip = mixc(
        lip, (.790, .455, .475), .46 * np.exp(-((dz + 5.2) / 1.8)**2 - (ax / 7.6)**2) +
        .18 * np.exp(-((dz - 4.8) / 1.2)**2 - ((ax - 4.2) / 3.4)**2))
    a = ls * (.62 + .36 * edge)
    im = im * (1 - a[..., None]) + lip * a[..., None]
    r = r * (1 - ls) + (.31 + .08 * (1 - edge)) * ls
    ln = np.sin(x * 2.5 + np.sin(z * .9) * .8 + n1 * 1.2) * .5 + np.sin(x * 4.3 + n1 * 2) * .35
    h += ln * ls * 1.0e-5 * (1 - .5 * core)
    im *= (1 - .075 * ls * np.clip(-ln, 0, 1))[..., None]
    tint((.075, .006, .018),
         blurs(
             cv_(
                 lambda c: (
                     c.set_line_width(.62),
                     poly(c,
                          np.vstack([dense(LIPM[:12], 60)[::-1] *
                                     (-1, 1), dense(LIPM[:12], 60)]) - (0, .12)), c.stroke())), 3.) * .94)
    tint((.30, .075, .10), .60 * e2(XC + .6, LIPM[11, 2] - .2, 1.5, 1.0))
    tint((.95, .88, .85), .26 * blurs(
        cv_(
            lambda c: (
                c.set_line_width(.8), poly(c, np.vstack([(up[:45] + (0, .95))[::-1] * (-1, 1), up[:45] +
                                                         (0, .95)])), c.stroke())), 7))
    # a beauty mark below her left eye
    s_ = blurs(cv_(lambda c: (c.arc(43.6, -20.4, .80, 0, 7), c.fill())), 1.8)
    tint((.120, .050, .055), s_ * .92)
    return im, np.clip(r, .1, .9), h

sm_ = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))

# ---- the sheet: the front of the face takes most of it
def gphi(p, pm=2.5, k=.62):
    return .5 + .5 * np.sin(np.clip(p, -pm, pm) * k) / np.sin(pm * k)

ZT = np.array([1.36, 1.43, 1.445, 1.462, 1.475, 1.592, 1.612, 1.72])
ZD = np.array([.06, .20, .9, 1.4, 1.9, 1.9, .5, .20])
zf = np.linspace(1.36, 1.72, 700)
zc = np.concatenate([[0], np.cumsum((np.interp(zf, ZT, ZD)[1:] + np.interp(zf, ZT, ZD)[:-1]) / 2)])
zc /= zc[-1]

def lift(V):
    """height on the sheet: what lies further forward counts as higher, so that the underside of the chin gets room of its own"""
    return V[:, 2] + .5 * np.clip(-.06 - V[:, 1], 0, .12) * (1 - sm_(1.44, 1.62, V[:, 2]))

def headuv(V):
    return np.stack([gphi(np.arctan2(V[:, 0], -(V[:, 1] + .040))), 1 - np.interp(lift(V), zf, zc)], 1)

def refine(V, F, HV_, limit=.0048):
    """the coarse skin, on the finished surface, with its larger panes cut finer so that no outline looks faceted"""
    nv = len(V)
    E_ = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]):
            k = (a, b) if a < b else (b, a)
            E_.setdefault(k, len(E_))
    P = HV_[:nv + len(F) + len(E_)]
    el = {k: np.linalg.norm(P[k[0]] - P[k[1]]) for k in E_}
    keep = {}
    T = []
    extra = []

    def idx(i):
        if i not in keep:
            keep[i] = nv + len(extra)
            extra.append(i)
        return keep[i]

    for fi, f in enumerate(F):
        c = P[list(f)].mean(0)
        fine = limit if c[1] < -.040 and c[2] > 1.435 and c[2] < YZ + .062 else .5
        r = []
        cut = False
        for a, b in zip(f, f[1:] + f[:1]):
            k = (a, b) if a < b else (b, a)
            r.append(a)
            m = P[nv + len(F) + E_[k]]
            big = el[k] > limit and m[1] < -.040 and m[2] > 1.435 and m[2] < YZ + .062
            if big:
                r.append(idx(nv + len(F) + E_[k]))
                cut = True
        if not cut:
            T.append(tuple(f))
        else:
            ce = idx(nv + fi)
            T += [(ce, r[i], r[(i + 1) % len(r)]) for i in range(len(r))]
    ex = np.array(extra, int)
    src = []
    ek = list(E_.keys())
    for i in extra:
        src.append(F[i - nv] if i < nv + len(F) else ek[i - nv - len(F)])
    return np.vstack([P[:nv], P[ex]]) if len(ex) else P[:nv], T, src

def build(K_):
    base = lambda q: min(Z[j] for j in q) > 1.378 and max(ARM[j] for j in q) < .1
    key = {(F0[i][0], F0[i][1], F0[i][2]): KIND_[i]
           for i in body}
    kind = lambda q: key[q[0], q[1], q[2]]
    V, F, u, I = sub(lambda q: base(q) and kind(q) == 'mouth' and not any(j in _in for j in q))
    R_ = (560, 560, 584, 584)
    K_.add(
        'mouth', (V, F, V[:, :2] * 0 + .5), (V, F, V[:, :2] * 0 + .5), DET, R_, 'skin',
        {b: a[u]
         for b, a in BW.items() if a[u].max() > .01}, tint=(.10, .018, .024), paint=None)
    K_.C[DET][548:596, 548:596] = .92
    K_.M[DET][548:596, 548:596, 2] = .4
    W = {b: a[_u].copy() for b, a in BW.items() if a[_u].max() > .01}
    lidweights(W)
    lv, lf, src = refine(LV, LF, HV)
    W = {b: np.concatenate([w, np.array([w[list(s)].mean() for s in src])]) if src else w
         for b, w in W.items()}
    front = face_front()
    print('  face: %d panes' % sum(len(f) - 2 for f in lf))
    from hero_hair import hairline, HC

    def roots(c):
        """fine hairs painted on the skin where the hair begins"""
        d = c.P - HC
        az = np.arctan2(d[..., 0], -d[..., 1])
        el = np.arcsin(np.clip(d[..., 2] / np.maximum(np.linalg.norm(d, axis=-1), 1e-6), -1, 1))
        n = np.random.default_rng(3).random(4096)
        q = (az * 150 + el * 24 * np.sign(az))
        i = np.floor(q).astype(int)
        f = q - i
        v = n[i % 4096] * (1 - f) + n[(i + 1) % 4096] * f
        v2 = n[(i // 3) % 4096]
        t = el - hairline(az)
        return np.clip(sm_(-.062, .125, t + .090 * (v - .5) + .05 * (v2 - .5)), 0, 1)**.8, v

    def paint(c):
        rt, rv = roots(c)
        px = ((c.P[..., 0] * 1000 - X0) * K - .5).astype(np.float32)
        py = ((Z1 - (c.P[..., 2] - YZ) * 1000) * K - .5).astype(np.float32)
        f = lambda a: cv2.remap(a, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        k = max(.5, K * 1000 * c.px * .42)
        g = [cv2.GaussianBlur(a, (0, 0), k) for a in front]
        bk = np.clip((c.P[..., 1] + .050) / .018, 0, 1)
        bk = np.maximum(bk, np.clip((1.446 - c.P[..., 2]) / .008, 0, 1))
        col = mixc(f(g[0]), (.845, .775, .765), bk) * (.80 + .20 * c.ao)[..., None]
        col = mixc(col, (.050, .044, .058), np.clip((1.418 - c.P[..., 2]) / .005, 0, 1))
        xm, zm = np.abs(c.P[..., 0]) * 1000, (c.P[..., 2] - YZ) * 1000
        no = np.clip((.62 - c.ao) * 2.4, 0, 1) * (xm < 14) * (zm < TIP + 1) * (zm > BASE - 4)
        col = mixc(col, (.20, .06, .06), no * .88)
        col = mixc(col,
                   np.array([.200, .055, .060]) * (.62 + .7 * rv)[..., None], rt * .92 * (c.P[..., 2] > 1.44))
        return dict(col=col, rough=f(g[1]), h=f(g[2]), nk=np.clip((c.P[..., 2] - 1.446) / .006, .12, 1))

    p = K_.add(
        'head', (HV, HF, headuv(HV)), (lv, lf, headuv(lv)), LAY, (0, 0, 1024, 1024), 'skin', W, paint=paint,
        over=lambda P: np.where(
            np.abs(np.arctan2(P[:, 0], -(P[:, 1] + .040))) > 2.35, -1, np.hypot(P[:, 0], P[:, 1] + .04)))
    p.bare = .12
    eyes(K_)  # over: panes that reach round the back of the head lie undermost

def lidweights(W):
    """the upper lids close along the line of the lower ones"""
    t0 = .80
    for s, S, mir in (('l', 'L', False), ('r', 'R', True)):
        w = np.zeros(len(_u))
        c = np.array([FC.EX, FC.BY, FC.EZ])
        ring = (1, 1, 1, 1, 1, .93, .78, .52, .26, .09, 0)
        for col, u in FC.UC.items():
            a = FC.ball(*FC.lidline(True, u))
            zu = float(FC.lidline(True, u)[1])
            zl = float(FC.lidline(False, u)[1]) + .4
            d = max(6.,
                    float(a) - FC.BY + 1.)
            f = np.clip(
                (np.arctan2(zu - FC.EZ, d) - np.arctan2(zl - FC.EZ, d)) / t0, 0, 1) * (0 if col in (7, 22) else 1)
            for r in range(11):
                j = E[r][col]
                j = FC.mir[j] if mir else j
                if j in _mp:
                    w[_mp[j]] = f * ring[r]
        W['lid' + S] = w
        for b in list(W):
            if b[:3] != 'lid':
                W[b] = W[b] * (1 - w)

LIDTURN = .80
# ---- eyes
ERECT = (4, 4, 508, 508)
TH = np.array([0, .10, .20, .30, .38, .44, .50, .60, .74, .88, 1.04, 1.22, 1.42, 1.62])
TI = float(np.arcsin(FC.IR / (FC.BALL[1] + .7)))
ERK = .40 * .64 / .60  # sheet per radian, near the middle

def er(t):
    return np.interp(t, [0, .60, 1.62], [0, .64, 1.]) * .40

def eyes(K_):
    a, b, c = FC.BALL
    ct, st = np.cos(FC.TURN), np.sin(FC.TURN)
    n = 40
    ph = np.linspace(0, 2 * pi, n + 1)
    gx, gz = -.045, .018  # the gaze rests a little inwards

    def surf(th, ph):
        d = np.stack([np.sin(th) * np.cos(ph), np.cos(th) * np.ones_like(ph), np.sin(th) * np.sin(ph)], -1)
        d = np.stack([d[..., 0] + gx * d[..., 1], d[..., 1] - gx * d[..., 0], d[..., 2] + gz * d[..., 1]], -1)
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        l = np.stack([d[..., 0] * ct - d[..., 1] * st, d[..., 0] * st + d[..., 1] * ct, d[..., 2]], -1)
        r = 1 / np.sqrt((l[..., 0] / a)**2 + (l[..., 1] / b)**2 + (l[..., 2] / c)**2)
        r = r + .8 * np.exp(-(th / .39)**4)
        r = r * (1 - .11 * np.clip((th - 1.02) / .40, 0, 1)**1.5)
        return d * r[..., None] + np.array([FC.EX, FC.BY, FC.EZ])

    P = np.stack([surf(np.full(n + 1, t), ph) for t in TH])
    uv = np.stack([np.stack([.5 + er(t) * np.cos(ph), .5 - er(t) * np.sin(ph)], 1) for t in TH]).reshape(-1, 2)
    m = n + 1
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(TH) - 1) for j in range(n)]
    for S, sg in (('L', 1), ('R', -1)):
        V = P.reshape(-1, 3) * (sg, 1, 1)
        V = np.stack([V[:, 0] / 1000, -V[:, 1] / 1000, V[:, 2] / 1000 + YZ], 1)
        q = [x if sg < 0 else x[::-1] for x in f]
        nn = np.cross(V[q[60][1]] - V[q[60][0]], V[q[60][2]] - V[q[60][0]])
        q = q if nn @ (V[q[60][0]] - V.mean(0)) > 0 else [x[::-1] for x in q]
        p = K_.add(
            'eye' + S, (V, q, uv), (V, q, uv), DET, ERECT, 'gaze',
            {'eye' + S: np.ones(len(V)), 'head': np.full(len(V), 1e-4)}, paint=iris if sg > 0 else None)
        z = (V[:, 2] - YZ) * 1000
        p.shade = 1 - .62 * sm_(.3, 6.4, z) - .24 * sm_(-2.6, -6.2, z)
        p.bare = .05

def iris(c):
    c.m[:] = True
    x, y = (c.u - .5) * 2, (.5 - c.v) * 2
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    R = er(TI) * 2
    q = r / R

    def an(f, rs, sd):
        v = np.random.default_rng(sd).random((10, f))
        aa = (a / (2 * pi) % 1) * f
        i = np.floor(aa).astype(int)
        t = aa - i
        t = t * t * (3 - 2 * t)
        k = np.clip(q * rs, 0, 8.99)
        k0 = k.astype(int)
        kt = k - k0
        g = lambda kk: v[kk, i % f] * (1 - t) + v[kk, (i + 1) % f] * t
        return g(k0) * (1 - kt) + g(np.minimum(k0 + 1, 9)) * kt

    fib = .42 * an(120, 2., 1) + .33 * an(210, 3., 2) + .25 * an(56, 1.4, 3)
    fib = np.clip((fib - .5) * 1.7 + .5, 0, 1)
    lo = sm_(.55, -.95, y / R)
    col = mixc((.225, .135, .420), (.560, .430, .850), np.clip(.25 + .85 * lo, 0, 1))
    col = mixc(
        col, (.86, .74, 1.),
        np.clip(fib * 1.3 - .45, 0, 1) * (.25 + .65 * lo) * sm_(.36, .55, q) * sm_(.98, .70, q))
    col *= (.74 + .52 * fib)[..., None]
    col = mixc(col, (.93, .62, .80), .42 * np.exp(-((q - .47) / .055)**2) * (.35 + .65 * fib))
    col = mixc(col, (1., .86, 1.), .55 * np.exp(-((q - .76) / .11)**2) * np.exp(-((a + 1.45) / .62)**2))
    col = mixc(col, (.050, .022, .105),
               sm_(.80, .985, q) * .96)
    col = mixc(col, (.10, .05, .17), .55 * sm_(.30, .92, y / R))
    col = mixc(col, (.012, .006, .020), sm_(.425, .385, q + .018 * (fib - .5)))
    scl = mixc((.865, .845, .862), (.78, .60, .63), sm_(.62, .86, r) * .7)
    scl = mixc(scl, (.70, .60, .66), .45 * np.exp(-((q - 1.02) / .07)**2))
    m = sm_(1.035, .965, q)
    return dict(col=mixc(scl, col, m), rough=np.full(c.u.shape, .08))

# ---- lashes
def lashes(K_, rect=(4, 520, 516, 720)):
    """each lash on its own, thick at the root and drawn to a point; on ribbons that curl away from the lids"""
    import cairocffi as ca
    x0, y0, x1, y1 = rect
    W, H = x1 - x0, y1 - y0
    HU = int(H * .62)

    def draw(up, w, h, seed):
        s = ca.ImageSurface(ca.FORMAT_A8, w * 4, h * 4)
        c = ca.Context(s)
        c.set_source_rgba(0, 0, 0, 1)
        c.scale(4, 4)
        rg = np.random.default_rng(seed)
        n = 52 if up else 30
        if up:
            c.rectangle(0, h * .955, w, h * .05)
            c.fill()
        for i in range(n):
            u = (i + .5) / n + rg.normal(0, .003)
            L_ = (
                np.interp(u, [0, .15, .45, .80, .94, 1.], [.42, .60, .80, .98, .96, .70]) if up else np.interp(
                    u, [0, .25, .6, .9, 1.], [.35, .55, .8, .95, .7])) * rg.uniform(.82, 1.02)
            L_ *= (1. if i % 3 else .80)
            X = u * w * .975 + w * .012
            dx = (u - .30) * w * (.085 if up else .05) * L_ + rg.normal(0, 2.2) + (((i % 4) - 1.5) * -2.2 if up else 0)
            y = h
            wd = (4.6 if up else 2.1) * rg.uniform(.85, 1.15)
            y_ = lambda k: y - L_ * h * k
            c.move_to(X - wd / 2, y)
            c.curve_to(X - wd * .45 + dx * .15, y_(.4), X - wd * .12 + dx * .60, y_(.8), X + dx, y_(.97))
            c.curve_to(X + wd * .25 + dx * .60, y_(.75), X + wd * .55 + dx * .18, y_(.35), X + wd / 2, y)
            c.close_path()
            c.fill()
        return cv2.resize(arr(s), (w, h), interpolation=cv2.INTER_AREA)

    A = np.zeros((H, W), np.float32)
    A[:HU] = draw(True, W, HU, 1)
    A[HU:] = draw(False, W, H - HU, 2)[::-1]
    K_.C[DET][y0:y1, x0:x1] = (.024, .013, .020)
    K_.M[DET][y0:y1, x0:x1] = np.dstack([np.full((H, W, 2), .5), np.clip(A * 1.3, 0, 1)])
    K_.used[DET][y0:y1, x0:x1] = True
    hu = HU / H
    for S, sg in (('L', 1), ('R', -1)):
        for up in (True, False):
            n = 28
            R = UP if up else LO
            Q = catmull(R, n * 4)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
            q = np.linspace(.0 if up else .06 * s[-1], s[-1], n)
            R = np.stack([np.interp(q, s, Q[:, k]) for k in range(3)], 1)
            t = np.linspace(0, 1, n)
            C_ = np.array([FC.EX, FC.BY, FC.EZ])
            o = R - C_
            o[:, 2] *= .25
            o = unit(o)
            side = np.stack([(t - .34) * 1.15, 0 * t, 0 * t], 1)
            L_ = (
                np.interp(t, [0, .15, .45, .8, 1.], [3.4, 5.2, 7.2, 9.2, 9.6]) if up else np.interp(
                    t, [0, .3, .7, 1.], [1.7, 2.4, 3.3, 3.6]))
            rows = ((0, 0, 0), (.26, -.03, .03), (.50, .06, .14), (.70, .27, .32),
                    (.80, .55, .52)) if up else ((0, 0, 0), (.30, -.10, .05), (.52, -.34, .16), (.62, -.66, .30))
            k_ = 1.
            P = np.array([
                R + (-o * .25 if i == 0 else 0) + (o * f + side * sd) * L_[:, None] + np.array([0, 0, 1.]) *
                (z_ * L_)[:, None] for i, (f, z_, sd) in enumerate(rows)
            ])
            v, F, _ = grid(P, False)
            v = v * (sg, 1, 1)
            v = np.stack([v[:, 0] / 1000, -v[:, 1] / 1000, v[:, 2] / 1000 + YZ], 1)
            r = np.linspace(0, 1, len(rows))
            vv = np.repeat(hu * (1 - r) if up else hu + (1 - hu) * r, n)
            vv = np.clip(vv, .004, .996)
            uv = np.stack([np.tile(t, len(rows)), vv], 1)
            nn = np.tile(unit(np.stack([o[:, 0] * sg, -o[:, 1], o[:, 2]], 1)), (len(rows), 1))
            p = K_.add(
                f'lash{S}{int(up)}', (v, F, uv), (v, F, uv), DET, rect, 'lace',
                {('lid' + S) if up else 'head': np.ones(len(v))} if not up else lashw(S, t, len(rows)), two=True, aok=0)
            p.ln0 = nn

def lashw(S, t, k):
    """the lashes follow the lid as far as the lid itself goes"""
    us = sorted((u, c) for c, u in FC.UC.items())
    W = {}
    lidweights_cache()
    w = np.interp(t, [u for u, _ in us], [_LW[c] for _, c in us])
    w = np.tile(w, k)
    return {'lid' + S: w, 'head': 1 - w}

_LW = {}

def lidweights_cache():
    if _LW:
        return
    for col, u in FC.UC.items():
        a = FC.ball(*FC.lidline(True, u))
        zu = float(FC.lidline(True, u)[1])
        zl = float(FC.lidline(False, u)[1]) + .4
        d = max(6.,
                float(a) - FC.BY + 1.)
        _LW[col] = float(
            np.clip((np.arctan2(zu - FC.EZ, d) - np.arctan2(zl - FC.EZ, d)) / .80, 0, 1) * (0 if col in (7, 22) else 1))
