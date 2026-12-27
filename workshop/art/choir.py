# Movement III - The Drowned Choir. Everything stands in black water; the water is a mirror (drawn by the game).
from kit import *
import kit
from bake import bake_export
from where import MADE
import bake
import sys

_am = kit.archmold

def archmold(S, w, h, lay, xf=ID, s=1., tint=(1, 1, 1), depth=1., crockets=True, uv=.8):
    _am(S, w, h, lay, xf, s, tint, depth, crockets, uv, 7 if not crockets else 9)

kit.archmold = archmold
S = Scene()
q = np.random.default_rng(23)
COOL = (.42, .80, .92)
VIO = (.62, .50, 1.)
GOLD = (1., .98, .9)
ST = (1.05, 1.12, 1.16)
X = {
    'spawn': [0, .7, -1.5, 0], 'notes': [], 'waves': [], 'pages': [], 'checks': [], 'gates': [], 'rays': [], 'mist': [],
    'arenas': [], 'water': 0.0, 'vents': []
}

def notes(P, n):
    P = np.array(P, float)
    C = catmull(P, n) if len(P) > 2 else np.array([lerp(P[0], P[1], t) for t in np.linspace(0, 1, n)])
    X['notes'] += [np.round(c, 2).tolist() for c in C]

def ray(x, y, z, tx, ty, tz, r0, r1, c, a, **k):
    S.shaft((x, y, z), (tx, ty, tz), r0, r1, c, a * 8, **{'lay': -2, **k})

def mirror_rect(x, z, hx, hz, **k):
    S.rect(x, z, 0., hx, hz, 0., None, w='wade', **k)

def mirror_disc(x, z, r):
    S.disc(x, z, 0., r, w='wade')

def kerb(P, w=.34, h=.13, closed=False):
    """a line of worked stone just breaking the surface"""
    P = np.asarray(P, float)
    T_ = np.gradient(P, axis=0)
    T_ /= np.linalg.norm(T_, axis=1)[:, None]
    N = np.stack([T_[:, 1], -T_[:, 0]], 1)
    pr = [(-w / 2, -.4), (-w / 2, h - .03), (-w / 2 + .04, h), (w / 2 - .04, h), (w / 2, h - .03), (w / 2, -.4)]
    R = np.array([[(p[0] + n[0] * o, y, p[1] + n[1] * o) for o, y in pr] for p, n in zip(P, N)])
    V, F, UV = grid(R, False, .6, .6)
    S.add(V, F, UV, 'flag', ST, cut=False)

def ringkerb(x, z, r, a0=0, a1=2 * PI, w=.34, h=.13, n=None):
    n = n or int(max(12, (a1 - a0) * r / .9))
    kerb([(x + np.sin(a) * r, z + np.cos(a) * r) for a in np.linspace(a0, a1, n)], w, h)

def pier(x, z, h=9., r=.62, yaw=0., broken=False, col=True):
    """compound pier: a drum with eight shafts, rising out of the water"""
    X_ = T(x, 0, z, yaw)
    lathe(
        S, [(r * 1.9, -.6), (r * 1.9, .28), (r * 1.7, .34), (r * 1.62, .62), (r * 1.30, .70), (r * 1.36, .82),
            (r * 1.05, .92)], 'flag', X_, 12, ST, .6)
    n = max(3, int(h / 1.7))
    lathe(S, [(r * .86, .92 + (h - 2.0 - .92) * i / n) for i in range(n + 1)], 'wall', X_, 10, ST, .35)
    for i in range(8):
        a = i * PI / 4 + PI / 8
        lathe(
            S, [(r * .21, .9)] + [(r * .20, .9 + (h - 2. - .9) * k / 2) for k in range(1, 3)], 'flag',
            T(*X_.at(np.cos(a) * r * .93, 0,
                     np.sin(a) * r * .93)), 5, ST, 1.)
    if broken:
        lathe(
            S, [(r * 1.1, h - 2.0), (r * .9, h - 1.8), (r * .95, h - 1.3), (r * .5, h - 1.2), (0, h - 1.4)], 'wall', X_,
            9, ST, .5, .12, 3)
    else:
        lathe(
            S, [(r * 1.12, h - 2.0), (r * 1.22, h - 1.9), (r * 1.05, h - 1.8),
                (r * 1.15, h - 1.45), (r * 1.65, h - .75), (r * 1.85, h - .55), (r * 1.75, h - .45), (r * 2.0, h - .36),
                (r * 2.0, h)], 'flag', X_, 12, ST, .6, .06, 6)
        [
            leafknob(S, X_, (np.cos(a) * r * 1.42, h - 1.05, np.sin(a) * r * 1.42), (0, 1.), r * .6, 'flag', ST)
            for a in np.arange(6) * PI / 3
        ]
    if col:
        S.post(x, z, r * 1.7, -1, h + 1)

def rib(p0, pk, p1, r=.17, n=9):  # pointed rib from springing to springing through a keystone
    for a, b in ((p0, pk), (p1, pk)):
        a = np.array(a, float)
        b = np.array(b, float)
        P = [
            np.array([
                lerp(a[0], b[0], 1 - np.cos(t * PI / 2)),
                lerp(a[1], b[1], np.sin(t * PI / 2)),
                lerp(a[2], b[2], 1 - np.cos(t * PI / 2))
            ]) for t in np.linspace(0, 1, n)
        ]
        tub(S, P, r, 'flag', m=6, tint=ST, caps=False)

def web(a, b, k, seed, gap=.35):  # a torn panel of vaulting between two springings and the keystone
    r = np.random.default_rng(seed)
    if r.random() < gap:
        return
    a, b, k = [np.array(p, float) for p in (a, b, k)]
    n = 6
    P = []
    for i in range(n + 1):
        t = i / n * r.uniform(.72, 1.)
        u = np.linspace(0, 1, 7)
        e0 = np.array([
            lerp(a[0], k[0], 1 - np.cos(t * PI / 2)),
            lerp(a[1], k[1], np.sin(t * PI / 2)),
            lerp(a[2], k[2], 1 - np.cos(t * PI / 2))
        ])
        e1 = np.array([
            lerp(b[0], k[0], 1 - np.cos(t * PI / 2)),
            lerp(b[1], k[1], np.sin(t * PI / 2)),
            lerp(b[2], k[2], 1 - np.cos(t * PI / 2))
        ])
        P.append([lerp(e0, e1, v) + np.array([0, .55 * np.sin(PI * v) * (1 - t * .6), 0]) for v in u])
    V, F, UV = grid(np.array(P), False, .35, .35)
    S.add(V, F, UV, 'wall', np.array(ST) * .8, cut=True)

def veil(p0, p1, drop, seed, n=16, tint=(1.0, 1.08, 1.12)):  # moth silk hung between stones
    r = np.random.default_rng(seed)
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    nn = np.array([-d[2], 0, d[0]]) / np.hypot(d[0], d[2])
    P = []
    for k in np.linspace(0, 1, 8):
        P.append([
            lerp(p0, p1, u) + np.array([
                0, -1.1 * np.sin(PI * u) * (1 - .4 * k) - drop * k *
                (1 - .45 * np.sin(PI * u + r.uniform(0, .2)) * .6), 0
            ]) + nn * (.16 * np.sin(u * 17 + seed) * (.4 + k)) for u in np.linspace(0, 1, n)
        ])
    P = np.array(P)
    V = P.reshape(-1, 3)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(7) for j in range(n - 1)]
    L = np.linalg.norm(d)
    UV = np.stack([np.tile(np.linspace(0, L * .35, n), 8),
                   np.repeat(np.linspace(0, drop * .35, 8), n)], 1)
    S.add(V, F, UV, 'silk', tint, cut=True, sway=np.repeat(np.linspace(.0, .12, 8), n))

def floatc(x, z, n, r, seed, power=2.4):
    candles(S, x, -.02, z, n, r, seed, .10, .34, power, 7.)

# ---- A. the porch ------------------------------------------------------------------------
rect_floor(S, 0, 0, .5, 4.6, 4.6, 'flag', seed=1, rough=.12, depth=2, tint=ST)
stairs(S, 0, 5.7, .5, -.02, 4.6, 2.6, 0, 3)
S.floors[-1]['y1'] = 0.
for sg in (-1, 1):
    statue(S, 'v_pray', sg * 3.6, 3.4, .5, 3.0, -sg * .5 + PI * 0, tint=(.8, .95, 1.), tris=2200)
    pier(sg * 5.4, 7.4, 10., .62)
    candelabrum(S, sg * 3.5, -1.6, .5, 2.2, 5, 6.)
    floatc(sg * 2.6, 9.6, 4, .4, sg + 3)
archmold(S, 4.8, 6.2, 'flag', T(0, 8.0, 7.4), 1.7, ST, 1.3)
archway(S, 0, -4.3, .5, 2.4, 6.6, 0, .34, tint=ST, s=1.3, trac=ST)
# ---- B. the nave ----------------------------------------------------------------------------
NZ0, NZ1 = 7.0, 41.0
mirror_rect(0, (NZ0 + NZ1) / 2, 3.45, (NZ1 - NZ0) / 2)
for sg in (-1, 1):
    kerb([(sg * 3.62, z) for z in np.linspace(NZ0 + .6, NZ1, 18)])
kerb([(x, NZ1) for x in np.linspace(-3.6, 3.6, 9)])
BAY = 6.6
bz = [7.4 + BAY * i for i in range(6)]
PX = 5.4
PH = 10.
for i, z in enumerate(bz):
    for sg in (-1, 1):
        if i:
            pier(sg * PX, z, PH if (i, sg) != (3, -1) else 5.6, .62, broken=(i, sg) == (3, -1))
        if i < 5:
            zc = z + BAY / 2
            if (i, sg) not in ((2, -1), (3, -1)):
                archmold(S, BAY / 2 - .75, 3.4, 'flag', T(sg * PX, 6.3, zc, PI / 2), 1.15, ST, 1., False)
                box(S, sg * PX, 10.3, zc, .42, .42, BAY / 2 - .2, 'wall', tint=ST, seg=2.2, uv=.35)
            # aisle windows, far across the water
            lancet_window(
                S, sg * 13.2, .6, zc, 1.45, 8.2, -sg * PI / 2, 1.45, 'glass', 'wall', (.92, .90, 1.06), 1.1, .62)
            S.light((sg * 11.4, 4.6, zc), VIO if (i + (sg > 0)) % 2 else COOL, 9., 11.)
            S.window(sg * 13.2, .6, zc, -sg * PI / 2, 1.45, 8.2, (.95, .92, 1.08), 1.15, .35, 14.5, 1.35, floor=1.5)
            box(S, sg * 13.6, 5.2, z, .55, 5.8, 1.5, 'wall', tint=np.array(ST) * .8, seg=2.4, uv=.3)
            box(S, sg * 13.6, .0, zc, .5, .6, BAY / 2, 'wall', tint=np.array(ST) * .8, seg=2.4, uv=.3)
    # the vault, what is left of it
    if i:
        archmold(S, 4.8, 5.8, 'flag', T(0, PH, z), 1.5, ST, 1.2, False) if i not in (3, ) else None
    if i < 5:
        z1 = z + BAY
        k = (0, PH + 5.4, z + BAY / 2)
        c = [(-4.9, PH, z), (4.9, PH, z), (4.9, PH, z1), (-4.9, PH, z1)]
        if i != 3:
            rib(c[0], k, c[2])
            rib(c[1], k, c[3])
            lathe(S, [(0, -.35), (.3, -.25), (.42, 0), (.3, .25)], 'flag', T(*k), 9, ST)
        S.light((0, PH + 1.2, z + BAY / 2), COOL if i % 2 else VIO, 9., 8.5)
        for j in range(4):
            web(c[j], c[(j + 1) % 4], k, 40 + i * 7 + j, .42 if i != 2 else .7)
for i, (sg, z, a) in enumerate(((1, 9.8, .3), (-1, 12.6, .2), (1, 16.8, .6), (-1, 21.0, .4), (1, 25.4, .2),
                                (-1, 29.4, .5), (1, 33.8, .4), (-1, 37.6, .3))):
    floatc(sg * (2.7 - a * .4), z, 4, .35, 10 + i, 2.8)
for i, (sg, z) in enumerate(((1, 13), (-1, 19.5), (1, 27), (-1, 34))):
    floatc(sg * 8.2, z, 7, .9, 30 + i, 3.2)
veil((-5.0, 8.6, 7.6), (-5.0, 8.2, 13.8), 4.2, 1)
veil((5.0, 8.4, 20.8), (5.0, 8.8, 27.), 4.6, 2)
veil((-4.6, 9.4, 27.2), (4.6, 9.2, 27.2), 2.2, 3, 22)
veil((5.0, 8.0, 34), (5.2, 8.4, 40.3), 4.4, 4)
notes([(0, .9, 12), (0, .9, 38)], 11)
X['checks'].append([0, .5, 2.8, 0, 1.6])
X['waves'].append(dict(z=12, foes=[['wick', -1.2, 19], ['wick', 1.2, 20.5], ['chorister', 0, 25]], say='chorister'))
X['waves'].append(dict(z=27, foes=[['chorister', -1.6, 36], ['chorister', 1.6, 36.5], ['wick', 0, 33]]))
# a slab in the north aisle, with a page
disc_floor(S, 7.9, 22.6, .42, 1.5, 'flag', seed=5, rough=.1, depth=1.4, step=.6, tint=ST)
X['pages'].append([7.9, 1.4, 22.6])
grave(S, 8.7, 23.2, .42, 4, -1.2, .9)
floatc(9.2, 21.6, 4, .3, 77)
# ---- C. pews adrift (the pews are moved by the game) ----------------------------------------------
X['pews'] = [
    dict(x=0., z=44.0, yaw=.10, a=.0, w=.6),
    dict(x=-.4, z=47.6, yaw=-.25, a=1.3, w=.55),
    dict(x=.6, z=51.4, yaw=.20, a=1.7, w=-.6),
    dict(x=-.2, z=55.2, yaw=-.12, a=2.0, w=.5),
    dict(x=.3, z=59.0, yaw=.28, a=1.6, w=-.7),
    dict(x=0., z=62.8, yaw=-.15, a=1.9, w=.65)
]
for i, p in enumerate(X['pews']):
    notes([(p['x'], 1.7, p['z']), (p['x'], 1.7, p['z'])], 1)
for sg in (-1, 1):
    for i, z in enumerate((47, 54.5, 62)):
        pier(sg * (7.4 + .5 * (i % 2)), z, 9.4 if (i + (sg > 0)) % 2 else 4.8, .62, broken=(i + (sg > 0)) % 2 == 0)
        floatc(sg * (5.6 + .7 * (i % 2)), z + 2.6, 6, .8, 50 + i * 2 + sg, 3.6)
    for i, z in enumerate((50.5, 58.)):
        lancet_window(S, sg * 14.4, .2, z, 1.7, 9., -sg * PI / 2, 1.45, 'glass', 'wall', (.92, .90, 1.06), 1.1, .62)
        S.light((sg * 12.4, 5, z), COOL if i else VIO, 10., 12.)
        S.window(sg * 14.4, .2, z, -sg * PI / 2, 1.7, 9., (.95, .92, 1.08), 1.1, .36, 15., 1.35, floor=1.5)
statue(S, 'v_weep', -10.5, 56, -3.2, 8.5, 1.5, tint=(.7, .85, .9), tris=4200, uv=2, col=False)
disc_floor(S, 5.6, 56.6, .5, 1.35, 'flag', seed=6, rough=.1, depth=1.4, step=.6, tint=ST)
X['pages'].append([5.6, 1.5, 56.6])
floatc(6.6, 57.6, 4, .3, 78)
veil((-7.4, 8, 47), (7.4, 8.6, 47.2), 3.2, 5, 26)
veil((7.6, 8.2, 54.5), (7.8, 8.0, 62), 4.4, 6)
# ---- D. the crossing, with the bell that fell ---------------------------------------------------------
CZ = 80.
CR = 12.
mirror_disc(0, CZ, CR)
mirror_rect(0, CZ - CR - .6, 2.3, 1.9)
mirror_rect(0, CZ + CR + .6, 2.3, 1.9)
ringkerb(0, CZ, CR + .1, .22, PI - .22)
ringkerb(0, CZ, CR + .1, PI + .22, 2 * PI - .22)
ringkerb(0, CZ, 5.4, 0, 2 * PI, .22, .05)
for i in range(8):
    a = i * PI / 4 + PI / 8
    x, z = np.sin(a) * (CR + 1.4), CZ + np.cos(a) * (CR + 1.4)
    br = i in (2, 5)
    pier(x, z, 11. if not br else 5.2, .74, a, br)
    floatc(np.sin(a + .38) * (CR - .7), CZ + np.cos(a + .38) * (CR - .7), 6, .5, 90 + i, 3.4)
    if i in (0, 3, 6, 7, 1):
        p = np.array([np.sin(a) * (CR + 1.4), 11., CZ + np.cos(a) * (CR + 1.4)])
        P = [
            np.array([
                lerp(p[0], 0, 1 - np.cos(t * PI / 2)),
                lerp(11., 19., np.sin(t * PI / 2)),
                lerp(p[2], CZ, 1 - np.cos(t * PI / 2))
            ]) for t in np.linspace(0, 1., 12)
        ]
        tub(S, P, .24, 'flag', m=7, tint=ST, caps=False)
for i in (0, 3, 4, 7):
    a0, a1 = i * PI / 4 + PI / 8, (i + 1) * PI / 4 + PI / 8
    am = (a0 + a1) / 2
    w = (CR + 1.4) * np.sin(PI / 8) - .5
    archmold(
        S, w, 4.2, 'flag',
        T(np.sin(am) * (CR + 1.4) * np.cos(PI / 8), 6.8, CZ + np.cos(am) * (CR + 1.4) * np.cos(PI / 8), am), 1.3, ST,
        1.1, True)
B = T(.4, .55, CZ + .3, .6, 1., .30, .62)
lathe(
    S, [(0, 2.7), (.5, 2.66), (.85, 2.4), (.98, 1.9), (1.05, 1.2), (1.25, .45), (1.62, -.10), (1.86, -.42),
        (1.84, -.56), (1.66, -.52), (1.35, -.05), (1.0, .6)], 'brass', B, 26, (.72, .78, .72), .6)
[
    tub(
        S, [(np.cos(t) * r * 1.01, y, np.sin(t) * r * 1.01)
            for t in np.linspace(0, 2 * PI, 33)], .045, 'brass', B, 5, (.85, .9, .8), caps=False)
    for r, y in ((1.03, 1.35), (1.30, .32), (1.0, 1.75))
]
lathe(S, [(.28, 2.6), (.30, 2.95), (.12, 3.1), (0, 3.1)], 'iron', B, 8)
S.post(.4, CZ + .3, 1.9, -1, 4)
S.light((0, 9, CZ), COOL, 14., 17.)
X['checks'].append([0, 0, CZ - CR - .9, 0, 1.5])
X['arenas'].append(
    dict(
        x=0, z=CZ, r=CR - .4, in_=[0, CZ - CR + .2], out=[0, CZ + CR - .2],
        waves=[[['chorister', -5, 4], ['chorister', 5, 4], ['wick', 0, 7]],
               [['mourner', -6, 2], ['mourner', 6, 2], ['raven', 0, 7], ['raven', -4, 6]],
               [['chorister', -6, 3], ['chorister', 6, 3], ['dancer', 0, 7], ['wick', -3, 8], ['wick', 3, 8]]]))
# ---- E. up the organ -------------------------------------------------------------------------------------
OZ = CZ + CR + 2.6
X['checks'].append([0, 0, OZ - 1.2, 0, 1.5])
X['pipes'] = []
H = [.9, 1.7, 2.6, 3.4, 4.3, 5.0]
for i, h in enumerate(H):
    X['pipes'].append(
        dict(
            x=[.0, 1.9, -.4, -2.2, .2, 2.0][i], z=OZ + 2.8 + i * 3.35, h=h, r=1.05, m=[0, 0, .55, 0, .7, 0][i],
            ph=i * .5))
    notes([(X['pipes'][-1]['x'], h + 1.2, X['pipes'][-1]['z'])] * 2, 1)

def ranks(x, z, yaw, n, hmax, seed, r=.30):  # façade pipes, mouths and all
    rr = np.random.default_rng(seed)
    for i in range(n):
        t = (i - (n - 1) / 2) / (n / 2)
        h = hmax * (1 - .45 * abs(t)) + rr.uniform(-.2, .2)
        X_ = T(*T(x, 0, z, yaw).at((i - (n - 1) / 2) * r * 2.15, 0, 0), yaw)
        lathe(
            S, [(.05, -.4), (r * .55, .6), (r * .96, 1.3), (r, 1.5), (r, 1.62),
                (r * .98, 1.7)] + [(r * .98, 1.7 + (h - 1.7) * k / 3) for k in range(1, 4)] + [(r * 1.06, h + .02),
                                                                                               (r * 1.04, h + .12),
                                                                                               (r * .8, h + .1),
                                                                                               (r * .75, h - .8)],
            'pewter', X_, 9, (1.15, 1.2, 1.25), .6)
        a = np.linspace(-.85, .85, 6)
        M = np.array(
            [(np.sin(b) * r * 1.02, 1.85 + (.5 * np.cos(b / .85 * PI / 2) if k else -.06), np.cos(b) * r * 1.02)
             for k in (0, 1) for b in a])
        S.add(
            M, [(j, j + 1, j + 7, j + 6) for j in range(5)],
            np.zeros((12, 2)) + .2, 'iron', (.15, .15, .15), xf=X_, cut=True)

for sg in (-1, 1):
    ranks(sg * 6.6, OZ + 6, -sg * PI / 2, 13, 11.5, 3 + sg)
    ranks(sg * 6.9, OZ + 15.5, -sg * PI / 2, 13, 13., 5 + sg)
    floatc(sg * 4.4, OZ + 5, 7, .9, 100 + sg, 3.6)
    floatc(sg * 4.6, OZ + 13, 7, .9, 110 + sg, 3.6)
    S.light((sg * 4.2, 5., OZ + 10), WARM, 7., 11.)
    S.light((sg * 4.4, 9., OZ + 18), COOL, 8., 12.)
ranks(-1.2, OZ + 26.5, PI, 9, 6.6, 9, .34)
ranks(0, OZ + 27.6, PI, 17, 5.2, 10, .40)
X['vents'].append(dict(x=0., z=OZ + 23.0, r=2.1, y0=0., y1=10.4))
X['vents'].append(dict(x=-4.4, z=OZ + 8., r=1.2, y0=0., y1=6.5))
# ---- F. the gallery ----------------------------------------------------------------------------------------
GY = 7.4
GZ = OZ + 29.

def gal(z0, z1, hx=1.9, x=0, br=0):
    rect_floor(S, x, (z0 + z1) / 2, GY, hx, (z1 - z0) / 2, 'flag', seed=int(z0), rough=.10, depth=1.6, tint=ST)

gal(GZ - 1.4, GZ + 4.4)
gal(GZ + 6.8, GZ + 10.6, 1.7, .5)
gal(GZ + 13.0, GZ + 18.6)
X['checks'].append([0, GY, GZ + .4, 0, 1.3])
for i, z in enumerate((GZ - .6, GZ + 3.6, GZ + 9.6, GZ + 14., GZ + 18.)):
    for sg in (-1, 1):
        pier(sg * 4.6, z, 14.5, .55) if (i + (sg > 0)) % 3 else pier(sg * 4.6, z, 6., .55, 0, True)
    if i < 4 and i != 1:
        archmold(S, 3.9, 4.2, 'flag', T(0, 13.4, z), 1.1, ST, 1., False)
for sg in (-1, 1):
    balustrade(S, sg * 1.9, GZ - .9, sg * 1.9, GZ + 3.6, GY, 1.0)
    lantern(S, (sg * 1.7, GY + 2.9, GZ + 14.6), .95, WARM, 5., 1.4)
disc_floor(S, -5.6, GZ + 9., GY - .6, 1.5, 'flag', seed=8, rough=.1, depth=2., step=.6, tint=ST)
X['pages'].append([-5.6, GY + .4, GZ + 9.])
candles(S, -6.4, GY - .6, GZ + 9.6, 4, .3, 79)
notes([(0, GY + .9, GZ + 2), (.5, GY + 1.8, GZ + 5.6), (.5, GY + .9, GZ + 8.6), (.2, GY + 1.8, GZ + 12),
       (0, GY + .9, GZ + 17)], 7)
notes([(0, GY + 1.2, GZ + 20), (0, GY - .6, GZ + 24), (0, 2.6, GZ + 28.5)], 6)
X['waves'].append(dict(z=GZ + 1.0, foes=[['raven', 0, GZ + 8], ['raven', 1, GZ + 10]]))
X['waves'].append(dict(z=GZ + 12.6, foes=[['dancer', 0, GZ + 16.8]]))
statue(S, 'v_weep', 9.5, GZ + 13, -3., 17., -1.9, tint=(.62, .78, .84), tris=7000, uv=3, col=False)
# ---- G. the choir stalls -------------------------------------------------------------------------------------
SZ = GZ + 38.
SR = 11.
mirror_rect(0, SZ, SR, SR)
mirror_rect(0, SZ + SR + 4.0, 2.3, 4.4)
[kerb(P) for P in ([(sg * (SR + .1), z) for z in np.linspace(SZ - SR, SZ + SR, 16)] for sg in (-1, 1))]
kerb([(x, SZ - SR - .1) for x in np.linspace(-SR, SR, 16)])
[kerb([(x, SZ + SR + .1) for x in np.linspace(sg * 2.4, sg * SR, 8)]) for sg in (-1, 1)]

def stall(x, z, yaw, n=7):
    X_ = T(x, 0, z, yaw)
    W = n * .95
    box(S, 0, .22, .55, W / 2, .30, .75, 'panel', X_, (1.1, 1.1, 1.15), bev=.02, seg=1.6)
    box(S, 0, 1.9, -.22, W / 2, 1.6, .09, 'panel', X_, (1., 1., 1.05), seg=1.4)
    box(S, 0, 3.62, .12, W / 2 + .1, .10, .46, 'panel', X_, (1.3, 1.25, 1.2), bev=.03, seg=1.6)
    for i in range(n + 1):
        box(S, (i - n / 2) * .95, 1.1, .18, .05, .62, .42, 'panel', X_, (1.3, 1.2, 1.2), seg=2)
        lathe(
            S, [(.05, 1.7), (.035, 1.8), (.06, 2.6), (.035, 3.4), (.06, 3.55)], 'panel',
            T(*X_.at((i - n / 2) * .95, 0, .42)), 6, (1.3, 1.2, 1.2))
    for i in range(n):
        xc = (i - (n - 1) / 2) * .95
        box(S, xc, .92, .12, .40, .04, .28, 'panel', X_, (1.2, 1.1, 1.1), seg=2)
        archmold(S, .40, .42, 'panel', T(*X_.at(xc, 3.1, .40), yaw), .22, (1.3, 1.2, 1.2), 1., False)
        finial(S, X_, (xc, 3.75, .30), .55, 'panel', (1.3, 1.2, 1.2))
    S.wall(x, z, W / 2 + .1, .75, yaw, -1, 5)

for sg in (-1, 1):
    stall(sg * (SR - .75), SZ - 4.6, -sg * PI / 2)
    stall(sg * (SR - .75), SZ + 4.6, -sg * PI / 2)
    candelabrum(S, sg * (SR - 1.3), SZ, -.02, 2.4, 6, 7.)
    candelabrum(S, sg * 3.6, SZ + SR - 1.0, -.02, 2.4, 6, 7.)
    candelabrum(S, sg * 5.8, SZ - SR + 1., -.02, 2.4, 6, 7.)
for i in range(4):
    for sg in (-1, 1):
        z = SZ - SR + i * SR * 2 / 3
        pier(sg * (SR + 2.2), z, 12., .7)
        lancet_window(
            S, sg * (SR + 6.5), .4, z + SR / 3, 1.7, 9.6, -sg * PI / 2, 1.45, 'glass', 'wall',
            (.92, .90, 1.06), 1.2, .62) if i < 3 else None
        S.light((sg * (SR + 4.3), 5.5, z + SR / 3), VIO if i % 2 else COOL, 9., 12.) if i < 3 else None
        S.window(
            sg * (SR + 6.5), .4, z + SR / 3, -sg * PI / 2, 1.7, 9.6,
            (.95, .92, 1.08), 1.1, .36, 16., 1.35, floor=1.5) if i < 3 else None
    if i in (0, 1, 3):
        rib((-SR - 1.6, 12, SZ - SR + i * SR * 2 / 3), (0, 20, SZ - SR + i * SR * 2 / 3),
            (SR + 1.6, 12, SZ - SR + i * SR * 2 / 3), .26, 12)
X['checks'].append([0, 0, SZ - SR + 1.6, 0, 2.2])
veil((-12.6, 10, SZ - SR), (-12.6, 10.5, SZ - SR / 3), 5, 8)
veil((12.6, 10.6, SZ + SR / 3), (12.6, 10.2, SZ + SR), 5, 9)
veil((-11, 14., SZ + SR), (11, 14.4, SZ + SR), 3., 10, 30)
X['arenas'].append(
    dict(
        x=0, z=SZ, r=SR - .9, sq=1, in_=[0, SZ - SR + .3], out=[0, SZ + SR - .2], iw=5, waves=[[['mourner', -4, 3],
                                                                                                ['mourner', 4, 3],
                                                                                                ['chorister', 0, 8]],
                                                                                               [['dancer', -5, 0],
                                                                                                ['dancer', 5, 0],
                                                                                                ['wick', -2, 7],
                                                                                                ['wick', 2, 7],
                                                                                                ['raven', 0, 6]],
                                                                                               [['chorister', -6, 6],
                                                                                                ['chorister', 6, 6],
                                                                                                ['mourner', 0, 6],
                                                                                                ['dancer', 0, -6],
                                                                                                ['raven', -5, 2],
                                                                                                ['raven', 5, 2]]]))
# ---- H. the apse: Mother Hush -----------------------------------------------------------------------------------
AZ = SZ + 45.
AR = 18.
mirror_rect(0, SZ + SR + 14., 2.6, 7.2)
mirror_disc(0, AZ, AR)
ringkerb(0, AZ, AR + .1, -PI + .17, PI - .17, .40, .16)
ringkerb(0, AZ, 11., 0, 2 * PI, .20, .05)
ringkerb(0, AZ, 5., 0, 2 * PI, .20, .05)
[kerb([(sg * 2.75, z) for z in np.linspace(SZ + SR + .3, AZ - AR + .3, 14)]) for sg in (-1, 1)]
for i in range(4):
    for sg in (-1, 1):
        z = SZ + SR + 3.4 + i * 3.6
        statue(S, 'v_weep' if i % 2 else 'v_pray', sg * 4.0, z, -.2, 3.2, -sg * PI / 2, tint=(.8, .95, 1.), tris=1700)
        lathe(S, [(.9, -.6), (.9, -.05), (.75, .02), (0, .02)], 'flag', T(sg * 4.0, 0, z), 10, ST)
    floatc((-1)**i * 2.2, SZ + SR + 3 + i * 3.6, 4, .3, 130 + i, 2.6)
X['checks'].append([0, 0, AZ - AR - 2.2, 0, 1.6])
for i in range(15):
    a = -PI + .42 + i * (2 * PI - .84) / 14
    x, z = np.sin(a) * (AR + 1.6), AZ + np.cos(a) * (AR + 1.6)
    pier(x, z, 14., .72, a, col=False) if i != 7 else None
    if i < 14:
        am = a + (2 * PI - .84) / 28
        w = (AR + 1.6) * np.sin((2 * PI - .84) / 28) - .75
        xm, zm = np.sin(am) * (AR + 3.4), AZ + np.cos(am) * (AR + 3.4)
        if abs(am) > .52:
            lancet_window(S, xm, .6, zm, 1.35, 11., am + PI, 1.15, 'glass', 'wall', (.80, .80, 1.08), 1.1, .62)
            S.light((np.sin(am) * (AR + 1.2), 6, AZ + np.cos(am) * (AR + 1.2)), VIO if i % 2 else COOL, 8., 12.)
            S.window(xm, .6, zm, am + PI, 1.35, 11., (.90, .88, 1.10), .9, .42, 15., 1.3, floor=1.2) if i % 2 else None
        if i not in (6, 7):
            archmold(
                S, w, 3.6, 'flag', T(np.sin(am) * (AR + 1.6) * .985, 9.8, AZ + np.cos(am) * (AR + 1.6) * .985, am), 1.2,
                ST, 1., False)
    floatc(np.sin(a + .12) * (AR - .8), AZ + np.cos(a + .12) * (AR - .8), 5, .5, 150 + i, 3.)
    if i % 2 == 0 and 1 < i < 13:
        P = [
            np.array([
                lerp(x, 0, 1 - np.cos(t * PI / 2)),
                lerp(14., 25., np.sin(t * PI / 2)),
                lerp(z, AZ + 3, 1 - np.cos(t * PI / 2))
            ]) for t in np.linspace(0, 1, 13)
        ]
        tub(S, P, .28, 'flag', m=7, tint=ST, caps=False)
# the rose window
RZ = AZ + AR + 5.
RY = 13.
RR = 8.6
t = np.linspace(0, 2 * PI, 56, endpoint=False)
V = np.array([(0, RY, RZ)] + [(np.cos(a) * RR, RY + np.sin(a) * RR, RZ) for a in t])
S.add(
    V, [(0, i + 1, (i + 1) % 56 + 1) for i in range(56)],
    np.vstack([[.5, .5], [(.5 - .49 * np.cos(a), .5 - .49 * np.sin(a)) for a in t]]), 'rosewin', (1., 1., 1.05), 2.6,
    cut=True)
for r, w in ((RR + .25, .50), (RR + 1.0, .34)):
    tub(
        S, [(np.cos(a) * r, RY + np.sin(a) * r, RZ - .1) for a in np.linspace(0, 2 * PI, 61)], w, 'flag', m=7, tint=ST,
        caps=False, up=(0, 0, 1))
for i in range(16):
    a = i * 2 * PI / 16
    leafknob(
        S, T(0, RY, RZ - .2), (np.cos(a) * (RR + 1.3), np.sin(a) * (RR + 1.3), 0), (np.cos(a), np.sin(a)), .9, 'flag',
        ST)
S.light((0, RY - 2, RZ - 5), VIO, 26., 30.)
S.light((0, 7, AZ), COOL, 14., 22.)
[ranks(sg * 13., AZ + AR + 6., PI + sg * .35, 13, 17., 20 + sg, .42) for sg in (-1, 1)]
# altar
box(S, 0, .35, AZ + AR - 3.2, 2.6, .35, 1.5, 'flag', tint=ST, bev=.05, seg=1.3)
box(S, 0, 1.15, AZ + AR - 3.2, 1.7, .50, .8, 'marble', tint=(.85, .95, 1.), bev=.05, seg=1.2)
box(S, 0, 1.72, AZ + AR - 3.2, 1.95, .09, .98, 'marble', tint=(1, 1.05, 1.1), bev=.03)
S.wall(0, AZ + AR - 3.2, 2.7, 1.6, 0, -1, 4)
[candelabrum(S, sg * 2.9, AZ + AR - 3.0, -.02, 2.8, 6, 8.) for sg in (-1, 1)]
[candles(S, sg * 1.3, 1.8, AZ + AR - 3.2, 4, .3, 170 + sg, power=2.) for sg in (-1, 1)]
X['altar'] = [0, 1.81, AZ + AR - 3.2]
for i in (0, 4):
    a = -1.0 + i * .42
    veil((np.sin(a) * 19., 17., AZ + np.cos(a) * 19.), (np.sin(a + .42) * 19., 17.4, AZ + np.cos(a + .42) * 19.),
         5. + i % 2, 20 + i, 14)
X['boss'] = dict(x=0, z=AZ, y=0., r=AR - 1.4, in_=[0, AZ - AR + .3], kind='hush')
S.shaft((0, RY, RZ - .5), (0, 0, AZ - 2.), RR * .90, RR * 1.12, (1., .90, 1.12), 1.5, (-1, 0, 0), .86, 'rosewin', 1.7)
# ---- drowned city beyond ----------------------------------------------------------------------------------------------
S.cur = 'far'
for i in range(20):
    sg = 1 if i % 2 else -1
    spire(
        S, sg * q.uniform(30, 64), i * 14.5 + q.uniform(-5, 5), -8, q.uniform(26, 58), q.uniform(3.5, 6.5), 300 + i,
        tint=(.62, .82, .90), glow=1.3, col=(.50, .95, 1.) if i % 3 else (1., .62, .3), n=6)
for i, (x, z, h) in enumerate(((-30, 300, 96), (26, 308, 110), (2, 330, 128), (-54, 280, 70), (52, 286, 78))):
    spire(S, x, z, -10, h, h * .10, 340 + i, tint=(.55, .75, .85), glow=1.5, col=(.5, .95, 1.), n=6)
S.cur = None
X['zones'] = [[-20, 0, 0, 16, 7.8, 50], [8, 0, 0, 14, 7.4, 54], [42.5, .30, 0, 23, 9.2, 52], [66.5, 0, 0, 18, 8.4, 52],
              [CZ - 9.5, 0, 0, 26, 10.6, 52], [OZ - .6, -.34, 0, 20, 10.0, 54], [GZ - 2.2, 0, 0, 17, 8.0, 54],
              [GZ + 18.2, 0, 0, 24, 9.6, 56], [SZ - 9, 0, 0, 27, 10.6, 52], [SZ + SR + .6, 0, 0, 14, 8.0, 54]]
for z in (4, 18, 32, 54, CZ, OZ + 12, GZ + 10, SZ, SZ + SR + 12, AZ):
    X['mist'].append([0, -.12, z, 9 if z < CZ - 10 else 13])
ray(3, 22, 20, -.5, 0, 24, 1.0, 3.6, (.42, .82, .90), .12)
ray(-2, 26, GZ + 6, 0, GY, GZ + 9, 1.0, 3.8, (.42, .82, .90), .12)
ray(4, 26, OZ + 8, 0, 0, OZ + 13, 1.2, 5., (.42, .82, .90), .12)
ray(8, 26, CZ - 4, 0, 0, CZ, 1.4, 6.0, (.42, .82, .90), .14)
ray(-10, 28, SZ - 5, 0, 0, SZ, 1.4, 6.5, (.42, .82, .90), .13)
ray(3, 24, 54, 0, 0, 54, 1.2, 4.6, (.42, .82, .90), .13)
X['drop'] = 6
X['arrive'] = dict(h=17, dz=6, dx=0, t=5.4, cam=[1.4, .7, -4.7])
S.extra.update(X)
print('layout', dict(OZ=OZ, GZ=GZ, SZ=SZ, AZ=AZ))
LAY = [
    'flag', 'wall', 'marble', 'iron', 'brass', 'pewter', 'glass', 'rosewin', 'tracery', 'silk', 'wax', 'panel', 'rock',
    'slate', 'leaf', 'sheet'
]
if __name__ == '__main__':
    bake_export(S, 'choir', LAY, MADE + '/choir.js', rays=int(sys.argv[1]) if len(sys.argv) > 1 else 96, far=('far', ))
