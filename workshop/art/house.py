# Movement II - The House Unwound
from rooms import *
from bake import bake_export
from where import MADE
import sys

S = Scene()
q = np.random.default_rng(11)
X = {
    'spawn': [0, .2, 0., 0], 'notes': [], 'waves': [], 'pages': [], 'checks': [], 'gates': [], 'rays': [], 'mist': [],
    'arenas': []
}

def notes(P, n):
    P = np.array(P, float)
    C = catmull(P, n) if len(P) > 2 else np.array([lerp(P[0], P[1], t) for t in np.linspace(0, 1, n)])
    X['notes'] += [np.round(c, 2).tolist() for c in C]

def ray(x, y, z, tx, ty, tz, r0, r1, c, a, **k):
    S.shaft((x, y, z), (tx, ty, tz), r0, r1, c, a * 8, **k)

CO = (.50, .68, 1.)
# ---- A. the entrance hall, front torn off -------------------------------------------------
rect_floor(S, 0, 2, 0, 7.2, 8.0, 'check', uv=.30, seed=1, depth=9, edge='panel', rough=.10)
rug(S, 0, 1.6, .0, 2.3, 5.6)
walls(S, [(-7.2, -6.0), (-5.2, -6.0)], 2.2, 'paper', brk=[.8], seed=3)
walls(S, [(5.2, -6.0), (7.2, -6.0)], 2.4, 'paper', brk=[.8], seed=4)
walls(
    S, [(7.2, -6.0), (7.2, 10.0), (-7.2, 10.0), (-7.2, -6.0)], 6.4, 'paper', brk=[.9, 0, .9], seed=5,
    openings={1: [(5.3, 9.1, 4.3)], 0: [(5.6, 8.0, 3.6)]})
doorcase(S, 0, 9.98, 0, 1.9, 4.3, PI)
for sg in (-1, 1):
    tallwindow(S, sg * 4.9, 1.3, 9.93, PI, .85, 4.2, 1.8)
    portrait(S, (sg * 7.1, 3.5, -2.6), -sg * PI / 2, .72, .95, sg + 4, .05 * sg)
    portrait(S, (sg * 7.1, 3.6, .4), -sg * PI / 2, .55, .72, sg + 8, -.03)
    sconce(S, (sg * 7.12, 2.4, -1.1), -sg * PI / 2, 3.)
    clockcase(S, sg * 6.55, 7.6, 0, -sg * PI / 2 * 1.05, 3.2, 1.1)
    column(S, sg * 3.6, 8.9, 0, 6.2, .26, 'marble', (.55, .45, .45), kind=1)
    for i, (y, z) in enumerate(((1.0, -4.4), )):
        armchair(S, sg * 5.4, z, 0, -sg * .7, 1.05)
chandelier(S, (0, 5.5, 2.4), 1.5, 10, 8., 10., 2)
plinth(S, -5.6, 3.2, 0, .8, .9, 0, 'panel')
urn(S, -5.6, 3.2, .9, .9, 'porcelain')
chair(S, 5.6, 4.4, 0, -1.2, 1.2)
chair(S, 5.9, 2.9, 0, -1.9, 1.2)
# a page behind the missing door, on a ledge of the hall
rect_floor(S, 9.3, -.2, 0, 2.0, 1.6, 'parquet', seed=9, depth=4, edge='panel', rough=.12)
X['pages'].append([10.0, 1.0, -.2])
candles(S, 10.6, 0, .9, 4, .25, 7)
# ---- B. the corridor that turns over ---------------------------------------------------------
rect_floor(S, 0, 26.2, 0, 2.05, 16.2, 'parquet', seed=2, depth=3.5, edge='panel')
rug(S, 0, 26, .0, 1.05, 15.2)
for i in range(9):
    z = 11.6 + i * 3.45
    r = (i - 4) * .085 * (1 if i % 2 else .75) + .02 * i
    L = 3.05
    for sg in (-1, 1):
        if (i, sg) in ((3, 1), (6, -1)):
            continue  # gone
        X_ = T(sg * 2.25, 0, z + (0 if sg < 0 else L), PI / 2 if sg < 0 else -PI / 2, 1, 0, 0)
        M = T(0, 0, 0, 0, 1, 0, r)

        class Rol:  # tilt the whole bay about the runner
            yaw = X_.yaw
            sc = X_.sc
            t = X_.t

            def __init__(s, o=(0, 0, 0)):
                s.o = np.array(o, float)
                s.t = s(np.zeros((1, 3)))[0]

            def __call__(s, V):
                return (X_(np.asarray(V, float) + s.o) - (0, .0, 0)) @ M.M.T

            def at(s, *p):
                return s(np.array([p]))[0]

        R = Rol()
        wallrun(
            S, L, 4.6, R, 'paper' if i % 3 else 'paperg', crown=i % 2 == 0, brk=0 if i % 2 == 0 else .5,
            seed=20 + i * 2 + sg)
        S.wall(sg * 2.30, z + L / 2, .14, L / 2 + .1, 0, -1, 6)
        p = R.at(L / 2, 2.65, .10)
        if (i + (sg > 0)) % 2:
            portrait(S, p, X_.yaw, .50, .68, 30 + i * 2 + sg, -r * sg)
        else:
            sconce(S, R.at(L / 2, 2.3, .05), X_.yaw, 3.0)
    # ribs: door frames turning one after another
    if i % 2 == 0:
        M = T(0, 0, z - .1, 0, 1, 0, r * 1.45)
        for s in (-1, 1):
            box(S, s * 2.28, 2.45, 0, .14, 2.6, .17, 'panel', M, (1.35, 1.15, 1.1), bev=.03, seg=1.6)
        A = pointed(2.28, 1.5, 9)
        tub(S, [(a[0], 5.0 + a[1], 0) for a in A], .17, 'panel', M, 6, (1.35, 1.15, 1.1), flat=1.)
        finial(S, M, (0, 6.6, 0), .7, 'brass', GOLD)
        if i in (2, 6):
            lantern(S, M.at(0, 5.2, 0), .95, WARM, 5., 1.1, 9)
curtain(S, 2.5, -.6, 24.6, -PI / 2, 1.5, 4.8, (.8, .2, .22))
curtain(S, -2.5, -.6, 35.0, PI / 2, 1.5, 4.8, (.8, .2, .22))
notes([(0, .9, 14), (0, .9, 38)], 11)
X['waves'].append(dict(z=13.5, foes=[['wick', -1, 20], ['wick', 1, 21.5], ['raven', 0, 24]]))
X['waves'].append(dict(z=25, foes=[['dancer', 0, 33.5]], say='dancer'))
# ---- C. the practice piece: keys (the keys themselves are laid by the game) --------------------------
KZ = 43.4
KN = 24
KP = 1.03
rect_floor(S, 0, 42.55, 0, 2.3, .75, 'panel', seed=3, depth=2, edge='brass')
X['keys'] = dict(z=KZ, n=KN, p=KP, y=0.)
X['checks'].append([0, 0, 40.6, 0, 1.45])
for sg in (-1, 1):  # the piano's cheeks, floating
    for k in range(3):
        z = KZ + 4 + k * 8.6
        box(S, sg * 3.6, -.9, z, .22, .7, 3.7, 'panel', T(0, 0, 0), (1.4, 1.2, 1.15), bev=.08, seg=1.5)
        lathe(
            S, [(.30, -1.2), (.12, -1.9), (.20, -2.3), (.10, -3.2), (.02, -4.2)], 'panel', T(sg * 3.6, 0, z), 9,
            (1.3, 1.1, 1.1))
    for k in range(4):
        z = KZ + 2 + k * 7.2
        bigcandelabrum(S, sg * (4.6 + .4 * (k % 2)), z, -1.6 + .5 * k * .5, 3.2 + .4 * (k % 2), 4, 6.)
        disc_floor(
            S, sg * (4.6 + .4 * (k % 2)), z, -1.6 + .25 * k, .8, 'panel', 'brass', 70 + k, 0., 1.8, walk=False, step=.5,
            cw=.2)
for i, (x, y, z, a, b) in enumerate(((-8.5, 4, 50, .5, .3), (8.8, 5.5, 58, -.6, -.35), (-9, 2.0, 66, .8, .2))):
    wallrun(
        S, 4.2, 4.4, T(x, y, z, PI / 2 + a if x < 0 else -PI / 2 + a, 1, b * .3, b), 'paperg', brk=.7, seed=80 + i,
        seg=1.4)
for k in range(9):
    S.add([(-.9, 0, .6), (.9, 0, .6), (.9, .02, -.6), (-.9, .02, -.6)], [(0, 1, 2, 3)],
          [(0, 1), (1, 1), (1, 0), (0, 0)], 'sheet', (1, .97, .9), xf=T(
              q.uniform(-7, 7), q.uniform(2.5, 7), KZ + q.uniform(0, 26), q.uniform(0, 6), q.uniform(.6, 1.4),
              q.uniform(-1, 1), q.uniform(-1, 1)), cut=True)
# ---- D. the works -----------------------------------------------------------------------------------
E0 = KZ + KN * KP + .55
rect_floor(S, 0, E0 + .9, 0, 1.9, 1.3, 'panel', seed=4, depth=2.5, edge='brass')
candelabrum(S, 1.4, E0 + 1.4, 0, 2.0)
X['checks'].append([0, 0, E0 + .8, 0, -1.4])
X['gears'] = [
    dict(x=-1.3, y=.9, z=E0 + 6.6, r=3.0, w=.32),
    dict(x=2.3, y=1.9, z=E0 + 13.4, r=2.8, w=-.36),
    dict(x=-1.2, y=2.9, z=E0 + 20.2, r=3.0, w=.32)
]
for i, g in enumerate(X['gears']):
    lathe(
        S, [(.34, g['y'] - .2), (.30, g['y'] - 1.2), (.42, g['y'] - 1.4), (.26, g['y'] - 1.7), (.22, g['y'] - 7),
            (.05, g['y'] - 9)], 'brass', T(g['x'], 0, g['z']), 12, GOLD)
    s = 1 if g['x'] < 0 else -1
    gear(S, g['x'] + s * 5.6, g['y'] + 1.4, g['z'] + 1.0, 3.2, .5, 18, 'brass', (.9, .75, .6), 0, PI / 2 * .96, .2 * s)
    gear(S, g['x'] - s * 4.6, g['y'] - 2.4, g['z'] + 2.4, 2.2, .4, 14, 'iron', (1.6, 1.5, 1.5), 0, .5, .4 * s)
    lantern(S, (g['x'] + s * 2.7, g['y'] + 2.6, g['z'] - 1.4), 1., WARM, 6., 3., 10)
    notes([(g['x'], g['y'] + 1, g['z'] - 1.8), (g['x'], g['y'] + 1.4, g['z'] + 1.8)], 3)
clockface(S, 0, 25, E0 + 53, 11., PI, .10, 0, .55, (1.0, .95, .85), (.4, 2.0))
S.light((0, 20, E0 + 48), (1., .82, .55), 16, 30)
EZ = E0 + 27.0
EY = 3.6
X['pages'].append([6.6, 3.6, E0 + 20.2])
disc_floor(S, 6.4, E0 + 20.2, 2.6, 1.5, 'parquet', 'panel', 15, .08, 3., step=.6)
chair(S, 6.9, E0 + 20.9, 2.6, -2.4, 1.1)
candles(S, 5.8, 2.6, E0 + 21, 4, .25, 12)
# ---- E. the drawing room ---------------------------------------------------------------------------------
DZ = EZ + 10.6
R = 9.6
rect_floor(S, 0, EZ - .6, EY, 2.0, 1.9, 'parquet', seed=5, depth=3, edge='panel')
X['checks'].append([0, EY, EZ - .6, 0, 1.4])
rect_floor(S, 0, DZ, EY, R, R, 'parquet', seed=6, depth=10, edge='panel', rough=.08)
rug(S, 0, DZ, EY, 4.4, 4.4, PI / 4, (1, 1, 1))
walls(S, [(-R, DZ - R), (-4.6, DZ - R)], 2.6, 'paperg', EY, [.9], 30, back=None)
walls(
    S, [(R, DZ - R), (R, DZ + R), (-R, DZ + R), (-R, DZ - R)], 6.2, 'paperg', EY, [.7, 0, .7], 31,
    {1: [(R - 1.9, R + 1.9, 4.2)]}, seg=1.0, back=None)
walls(S, [(4.6, DZ - R), (R, DZ - R)], 2.9, 'paperg', EY, [1.], 33, back=None)
doorcase(S, 0, DZ + R - .02, EY, 1.9, 4.2, PI)
for sg in (-1, 1):
    bookcase(S, sg * (R - .42), DZ - 4.6, EY, -sg * PI / 2, 1.5, 4.0, seed=40 + sg)
    bookcase(S, sg * (R - .42), DZ - 1.2, EY, -sg * PI / 2, 1.5, 4.0, seed=44 + sg)
    tallwindow(S, sg * (R - .06), EY + 1.2, DZ + 3.2, -sg * PI / 2, .9, 4.2, 2.0)
    bookcase(S, sg * 5.2, DZ + R - .42, EY, PI, 1.5, 4.0, seed=48 + sg)
    clockcase(S, sg * 7.9, DZ + R - .45, EY, PI, 3.3, 1.15)
    armchair(S, sg * 6.6, DZ + 6.2, EY, PI - sg * .8, 1.1)
    armchair(S, sg * 7.0, DZ - 7.4, EY, -sg * .6, 1.1, (.2, .42, .38))
    sconce(S, (sg * 2.75, EY + 2.6, DZ + R - .08), PI, 3.2)
    candelabrum(S, sg * 7.6, DZ + 4.6, EY, 2.1)
    portrait(S, (sg * (R - .05), EY + 4.9, DZ - 2.9), -sg * PI / 2, .6, .5, 60 + sg, .06)
chandelier(S, (0, EY + 6.0, DZ), 1.9, 12, 9., 13., 3, rad=16)
X['arenas'].append(
    dict(
        x=0, z=DZ, r=R - 1.0, sq=1, in_=[0, DZ - R + .4], out=[0, DZ + R - .5],
        waves=[[['wick', -5, 3], ['wick', 5, 3], ['dancer', 0, 5]],
               [['raven', -6, 2], ['raven', 6, 2], ['raven', 0, 6], ['mourner', -4, 5]],
               [['dancer', -4, 4], ['dancer', 4, 4], ['wick', 0, 6]]]))
# ---- F. dinner is getting cold: along the table --------------------------------------------------------------
TZ0 = DZ + R + 2.2
TL = 27.
TY = EY
rect_floor(S, 0, DZ + R + .9, EY, 1.9, 1.4, 'parquet', seed=7, depth=2.5, edge='panel')
X['checks'].append([0, TY, TZ0 + 1.6, 0, 1.35])
V = []
n = int(TL / .7)
m = 9
P = np.zeros((n + 1, m, 3))
xs = np.linspace(-2.3, 2.3, m)
P[..., 0] = xs
P[..., 2] = np.linspace(TZ0, TZ0 + TL, n + 1)[:, None]
P[..., 1] = TY
face(S, P, 'velvet', 1.05, (1.15, 1.05, 1.0), out=(0, 1, 0))
for sg in (-1, 1):
    d = np.linspace(0, 1, 6)
    zz = np.linspace(TZ0, TZ0 + TL, 70)
    face(
        S, [[(
            sg * (2.3 + .05 + .16 * k * np.sin(z * 3.1 + sg) *
                  (.4 + k)), TY - 2.6 * k - .35 * k * abs(np.sin(z * .55 + sg)), z) for z in zz]
            for k in d], 'velvet', 1.05, (1.1, 1.0, .95), out=(sg, 0, 0), cut=True)
face(
    S, [[(x, TY - 2.6 * k - .2 * k * abs(np.sin(x * 2)), TZ0 - .05 - .1 * k) for x in np.linspace(-2.3, 2.3, 10)]
        for k in (0, .33, .66, 1)], 'velvet', 1.05, (1.1, 1.0, .95), cut=True)
S.rect(0, TZ0 + TL / 2, TY, 2.35, TL / 2 + .1)
rug(S, 0, TZ0 + TL / 2, TY, .85, TL / 2 - .6, 0, (.9, .8, .8))
for i in range(5):
    z = TZ0 + 3.4 + i * 5.2
    for sg in (-1, 1):
        plate(S, sg * 1.62, TY, z + .6, .55)
        cutlery(S, sg * 1.62, TY, z + 1.45, PI / 2, 1.0, 0)
        cup(S, sg * 1.75, TY, z - .7, .85, sg * 1.2 + i, tilt=.0 if (i + sg) % 3 else .9)
        chair(S, sg * 4.3, z + .4, TY - 5.2, -sg * PI / 2, 4.6, (1.0, .9, .88))
        S.wall(sg * 2.55, z, .05, .01)
    if i % 2 == 0:
        for sg in (-1, 1):
            bigcandelabrum(S, sg * 3.6, z - 1.6, TY - 3.4, 6.8, 6, 9.)
S.walls = [w for w in S.walls if w.get('hz') != .01]
for k in range(3):
    z = TZ0 + 6 + k * 8.
    plate(S, .0, TY, z, .80)
    lathe(
        S, [(.62, .10), (.60, .20), (.55, .42), (.38, .62), (.10, .72), (.05, .76), (.10, .84), (0, .92)], 'brass',
        T(0, TY, z), 18, (.95, .95, 1.05))
    S.post(0, z, .72, TY, 1.2)
# someone is still sitting at the far end of every place
notes([(-1.0, TY + .9, TZ0 + 3), (1.0, TY + .9, TZ0 + 10), (-1.0, TY + .9, TZ0 + 17), (0, TY + .9, TZ0 + 25)], 10)
X['waves'].append(
    dict(z=TZ0 + 3.5, foes=[['mourner', 0, TZ0 + 10.5], ['raven', -1, TZ0 + 13], ['raven', 1, TZ0 + 15]]))
X['waves'].append(dict(z=TZ0 + 15, foes=[['dancer', 0, TZ0 + 22.5], ['wick', -1, TZ0 + 20], ['wick', 1, TZ0 + 20]]))
# ---- G. the nursery --------------------------------------------------------------------------------------------
NZ = TZ0 + TL + 14.0
NY = 3.0
rect_floor(S, 0, TZ0 + TL + 1.7, NY + .3, 1.7, 1.5, 'parquet', seed=8, depth=2., edge='panel')
X['checks'].append([0, NY + .3, TZ0 + TL + 1.5, 0, 1.2])
disc_floor(S, 0, NZ, NY, 10.4, 'parquet', 'panel', 21, .02, 11, uv=.36)
t = np.linspace(0, 2 * PI, 48, endpoint=False)
V = np.array([(0, NY + .03, NZ)] + [(np.cos(a) * 5.2, NY + .03, NZ + np.sin(a) * 5.2) for a in t])
S.add(
    V, [(0, (i + 1) % 48 + 1, i + 1) for i in range(48)],
    np.vstack([[.5, .5], [(.5 - .485 * np.cos(a), .5 - .485 * np.sin(a)) for a in t]]), 'clock', (.75, .62, .50), 0.,
    cut=True)
for i in range(11):
    if i in (10, 4, 5, 6):
        continue
    a0, a1 = (i * 2 * PI / 11 + .29, (i + 1) * 2 * PI / 11 + .29)
    p0, p1 = [(np.sin(a) * 10.0, NZ + np.cos(a) * 10.0) for a in (a1, a0)]
    walls(
        S, [p0, p1], 5.2 + (i % 3) * .7, 'paper' if i % 2 else 'paperg', NY, [.8 if i % 2 else 0], 50 + i, seg=1.0,
        crown=i % 2 == 0, back=None)
    am = (a0 + a1) / 2
    c = (np.sin(am) * 9.85, np.cos(am) * 9.85)
    yw = am + PI
    if i % 3 == 0:
        portrait(S, (c[0], NY + 3.0, NZ + c[1]), yw, .8, 1.0, 90 + i, .04)
    elif i % 3 == 1:
        tallwindow(S, c[0], NY + 1.1, NZ + c[1], yw, .8, 3.6, 2.2)
    else:
        sconce(S, (c[0], NY + 2.5, NZ + c[1]), yw, 3.4)
bed(S, 6.4, NZ + 4.2, NY, -2.1, 1.5)
X['pages'].append([5.0, NY + 1.0, NZ + 2.2])
chair(S, -7.6, NZ + 2.6, NY, 1.6, 1.0)
armchair(S, -6.4, NZ - 5.2, NY, .8, 1.0)
clockcase(S, -8.4, NZ - 1.2, NY, PI / 2, 3.2, 1.0)
candles(S, 7.8, NY, NZ - 2.4, 6, .4, 31)
candles(S, -7.9, NY, NZ + 4.4, 6, .4, 32)
candelabrum(S, 7.0, NZ - 4.8, NY, 2.1)
for i in range(9):
    a = .7 + i * .6
    blk = T(
        np.cos(a) * (7.3 + .6 * (i % 2)), NY + .22 + (.44 if i == 4 else 0), NZ + np.sin(a) * (7.3 + .6 * (i % 2)),
        i * 1.1)
    box(S, 0, 0, 0, .22, .22, .22, 'panel' if i % 2 else 'paper', blk, (1.6, 1.3, 1.2), uv=1.6, bev=.03)
chandelier(S, (0, NY + 6.4, NZ), 1.5, 9, 9., 11., 2, rad=15)
X['arenas'].append(
    dict(
        x=0, z=NZ, r=9.3, in_=[0, NZ - 10.0], out=[0, NZ + 10.0], waves=[[['mourner', -4, 4], ['mourner', 4, 4],
                                                                          ['wick', 0, 6]],
                                                                         [['dancer', -5, 0], ['dancer', 5, 0],
                                                                          ['raven', 0, 6]],
                                                                         [['dancer', 0, 6], ['mourner', -5, 3],
                                                                          ['mourner', 5, 3], ['raven', -3, 7],
                                                                          ['raven', 3, 7]]]))
# ---- H. the music-box ballroom: the Governess ---------------------------------------------------------------------
BZ = NZ + 38.
BY = 1.0
BR = 16.
rect_floor(S, 0, NZ + 12.0, NY, 1.9, 2.0, 'parquet', seed=9, depth=2., edge='panel')
X['checks'].append([0, NY, NZ + 12.2, 0, 1.4])
stairs(S, 0, NZ + 17.6, NY, BY, 3.6, 7.4, 0, None, 'panel')
rug(S, 0, NZ + 12, NY, .9, 1.9)
rect_floor(S, 0, NZ + 21.8, BY, 2.4, 1.2, 'panel', seed=10, depth=2., edge='brass', under=False)
disc_floor(S, 0, BZ, BY, BR, 'parquet', 'brass', 22, 0., 12, uv=.36, step=.95)
for r, w in ((14.6, .10), (9.6, .07), (4.4, .07)):
    tub(
        S, [(np.cos(a) * r, BY + .02, BZ + np.sin(a) * r) for a in np.linspace(0, 2 * PI, 73)], w, 'brass', ID, 5, GOLD,
        caps=False, flat=.4)
for i in range(12):
    a = i * PI / 6
    box(
        S, 0, BY + .02, 0, .10 if i % 3 else .22, .025, .9 if i % 3 else 1.3, 'brass',
        T(np.sin(a) * 12.4, 0, BZ + np.cos(a) * 12.4, a), GOLD)
V = np.array([(0, BY + .03, BZ)] + [(np.cos(a) * 4.3, BY + .03, BZ + np.sin(a) * 4.3) for a in t])
S.add(
    V, [(0, (i + 1) % 48 + 1, i + 1) for i in range(48)],
    np.vstack([[.5, .5], [(.5 - .485 * np.cos(a), .5 - .485 * np.sin(a)) for a in t]]), 'clock', (.85, .70, .52), .06,
    cut=True)
for i in range(29):  # the comb
    a = (i - 14) * .083
    h = 15.5 - abs(i - 19) * .32 - i * .16
    rr = 20.5
    x, z = np.sin(a) * rr, BZ + np.cos(a) * rr
    M = T(x, 0, z, a)
    brk = i == 20
    hh = h * .36 if brk else h
    box(
        S, 0, BY - 3 + hh / 2 + .0, 0, .50, hh / 2 + 1.5, .16, 'pewter', M, (1.55, 1.55, 1.75), bev=.05, seg=1.5, uv=.3)
    if brk:
        tub(
            S, [(0, BY - 1.6 + hh, 0), (.1, BY - 1. + hh, 0), (-.05, BY - .6 + hh, 0)], [.5, .3, .02], 'pewter', M, 4,
            (1.1, 1.1, 1.25), flat=.35)
S.add(
    *[(
        lambda P: (
            P, [(i, i + 1, i + 31, i + 30) for i in range(29)],
            np.stack([np.tile(np.arange(30) * .5, 2), np.repeat([0, 1.2], 30)], 1)))(
                np.array([(np.sin(a) * 20.4, BY - 1.2 + y, BZ + np.cos(a) * 20.4) for y in (1.4, -1.8)
                          for a in np.linspace(-1.25, 1.25, 30)]))][0], 'brass', GOLD, cut=True)
for i in range(18):
    a = i * 2 * PI / 18 + PI / 18
    if abs(((a + PI) % (2 * PI)) - PI) < 1.25 or abs(a - PI) < .62:
        continue
    x, z = np.sin(a) * (BR - .6), BZ + np.cos(a) * (BR - .6)
    column(S, x, z, BY, 5.4, .24, 'marble', (.6, .5, .5), kind=1)
    curtain(
        S,
        np.sin(a + PI / 18) * (BR + .2), BY, BZ + np.cos(a + PI / 18) * (BR + .2), a + PI / 18 + PI, 2.0, 5.2,
        (.8, .17, .19), tie=.25, folds=8) if i % 2 else None
    candelabrum(
        S,
        np.sin(a + PI / 18) * (BR - 1.2), BZ + np.cos(a + PI / 18) *
        (BR - 1.2), BY, 2.3, 5, 5.5) if i % 2 == 0 else None
for sg in (-1, 1):
    bigcandelabrum(S, sg * 11.6, BZ + 11.2, BY, 5.2, 7, 12.)
chandelier(S, (0, BY + 9.6, BZ), 2.8, 14, 12., 15., 3, rad=26)
S.light((0, BY + 7, BZ + 12), (1., .8, .55), 9, 24)
[S.light((x_, BY + 1.2, BZ + 17.2), (1., .72, .42), 7, 17) for x_ in (-9, 0, 9)]
[bigcandelabrum(S, sg * 5.2, BZ + 17.6, BY - 1.2, 4.2, 5, 9.) for sg in (-1, 1)]
X['boss'] = dict(x=0, z=BZ, y=BY, r=BR - 1.7, in_=[0, BZ - BR + .3], kind='governess')
X['cyl'] = dict(x=0, y=BY + 4.8, z=BZ + 27.5, r=6.4, l=30)
# ---- the rest of the house, adrift -----------------------------------------------------------------------------------
S.cur = 'far'

def adrift(x, y, z, seed, s=1.):
    r = np.random.default_rng(seed)
    M = T(x, y, z, r.uniform(0, 6), s, r.uniform(-.35, .35), r.uniform(-.35, .35))

    class Rot:
        def __init__(s, base):
            s.b = base
            s.yaw = M.yaw
            s.sc = M.sc
            s.t = s(np.zeros((1, 3)))[0]

        def __call__(s, V):
            return M(s.b(np.asarray(V, float)))

        def at(s, *p):
            return s(np.array([p]))[0]

    w, d, h = r.uniform(4, 7), r.uniform(4, 7), r.uniform(4, 6)
    lay = 'paper' if seed % 2 else 'paperg'
    for a, L, o in ((0, 2 * w, (-w, -d)), (PI / 2, 2 * d, (-w, d))):
        wallrun(S, L, h, Rot(T(o[0], 0, o[1], a)), lay, brk=.8, seed=seed, seg=2.2, crown=False, tint=(.9, .9, .95))
    box(S, 0, -.2, 0, w, .2, d, 'panel', M, (.9, .8, .8), seg=3)
    V = [(-.8, 1.2, -d + .12), (.8, 1.2, -d + .12), (.8, 3.6, -d + .12), (-.8, 3.6, -d + .12)]
    S.add(V, [(0, 1, 2, 3)],
          np.array(V)[:, :2] * .1, 'wax', (1., .62, .30), 1.6, M, cut=True)

for i in range(26):
    sg = 1 if i % 2 else -1
    adrift(sg * q.uniform(19, 46), q.uniform(-16, 18), i * 8.8 + q.uniform(-4, 4), 200 + i, q.uniform(.9, 1.7))
for i, (x, y, z, r) in enumerate(
    ((-34, 16, 70, 11), (36, 22, 120, 14), (-40, 8, 165, 12), (30, -12, 40, 9), (0, 26, 300, 24))):
    clockface(
        S, x, y, z, r, PI + (-.5 if x > 0 else .5) * (x != 0), 0, .2 * i, .5, (.9, .85, .75), (i * 1.3, i * 2.1 + 1))
for i in range(9):
    sg = 1 if i % 2 else -1
    gear(
        S, sg * q.uniform(14, 34), q.uniform(-14, -4), 20 + i * 26, q.uniform(4, 8), .9, 20,
        'iron' if i % 3 else 'brass', (1.3, 1.2, 1.2), 0, q.uniform(-.6, .6), q.uniform(-.6, .6), uv=.2)
for i in range(12):  # stairs to nowhere
    sg = 1 if i % 2 else -1
    x, y, z = sg * q.uniform(12, 24), q.uniform(-8, 10), 12 + i * 21
    a = q.uniform(0, 6)
    for k in range(12):
        box(S, 0, k * .32, k * .5, 1.2, .10, .28, 'panel', T(x, y, z, a), (1.1, .95, .95), seg=3)
S.cur = None
X['zones'] = [[-20, 0, 0, 17, 7.8, 50], [11.5, 0, 0, 12.5, 6.6, 55], [41.5, .42, 0, 23, 9.6, 52],
              [E0 + 1, -.38, 0, 25, 10.2, 54], [EZ - 2.2, 0, 0, 17, 7.4, 52], [DZ - 7.5, 0, 0, 27, 10.4, 52],
              [DZ + R + .4, 0, 0, 14, 7.6, 54], [TZ0 + TL + .8, 0, 0, 22, 8.8, 52], [NZ - 7.5, 0, 0, 27, 10.6, 52],
              [NZ + 10.5, 0, 0, 20, 8.6, 54]]
for z in (2, 45, 60, E0 + 10, DZ, TZ0 + 13, NZ, BZ):
    X['mist'].append([
        0, -3.5 if 40 < z < E0 + 22 else
        (-1.8 if z > TZ0 and z < TZ0 + TL else -.3) + (EY if DZ - 1 < z < NZ + 1 else 0) * .9, z,
        9 if z < DZ - 3 else 12
    ])
ray(5, 26, BZ - 6, 0, BY, BZ, 1.2, 6.5, (.70, .80, 1.05), .11, lay='clock', floor=.55)
ray(-6, 22, NZ - 4, 0, NY, NZ, .9, 4.8, (.6, .72, 1.), .14)
ray(3.5, 17, -1.5, -.8, 0, 3.4, .7, 3.0, (.6, .72, 1.), .10)
ray(-5, 19, E0 + 4, 1., 1.5, E0 + 13, .8, 4.2, (.75, .82, 1.05), .11, lay='clock', floor=.8)
ray(2.5, 20, TZ0 + 10, 0, EY, TZ0 + 13, .8, 3.4, (.62, .72, 1.), .12)
X['drop'] = 11
X['arrive'] = dict(h=13, dz=5, dx=0, t=5, cam=[1.3, .55, -4.6])
X['box'] = None
S.extra.update({k: v for k, v in X.items() if v is not None})
print('layout', dict(E0=E0, EZ=EZ, DZ=DZ, TZ0=TZ0, NZ=NZ, BZ=BZ))
LAY = [
    'parquet', 'paper', 'paperg', 'panel', 'brass', 'check', 'velvet', 'rug', 'porcelain', 'books', 'glass', 'clock',
    'marble', 'iron', 'wax', 'veil', 'rock', 'sheet', 'pewter'
]
if __name__ == '__main__':
    bake_export(S, 'house', LAY, MADE + '/house.js', rays=int(sys.argv[1]) if len(sys.argv) > 1 else 96, far=('far', ))
