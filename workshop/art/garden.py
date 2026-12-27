# Movement I - The Weeping Garden
from kit import *
from bake import bake_export
from where import MADE
import sys

S = Scene()
q = np.random.default_rng(5)
DET = 1.

def grass(*a, **k):
    pass  # the game grows its own now

X = {
    'spawn': [0, .2, -3., 0], 'notes': [], 'waves': [], 'cams': [], 'bells': [], 'pages': [], 'checks': [], 'gates': [],
    'rays': [], 'fog': [], 'mist': []
}

def notes(P, n):
    P = np.array(P, float)
    C = catmull(P, n) if len(P) > 2 else np.array([lerp(P[0], P[1], t) for t in np.linspace(0, 1, n)])
    X['notes'] += [np.round(c, 2).tolist() for c in C]

def ray(x, y, z, tx, ty, tz, r0, r1, c, a):
    S.shaft((x, y, z), (tx, ty, tz), r0, r1, c, a * 8, floor=1.)

# ---- A. the gate -------------------------------------------------------------------------
disc_floor(S, 0, 0, 0, 9.5, 'cobble', seed=2, rough=.05, depth=8)
for a in [2.3, 2.75, 3.2, 3.65, 4.1]:
    x, z = np.sin(a) * 8.7, np.cos(a) * 8.7
    plinth(S, x, z, .05, .95, .8, a + PI)
    statue(S, 'v_weep' if int(a * 10) % 2 else 'v_pray', x, z, .82, 1.9, a + PI)
for i in range(4):
    a0, a1 = 2.3 + .45 * i, 2.75 + .45 * i
    fence(S,
          np.sin(a0) * 8.7,
          np.cos(a0) * 8.7,
          np.sin(a1) * 8.7,
          np.cos(a1) * 8.7, .05, 1.6)
for sg in (-1, 1):
    lamppost(S, sg * 4.6, 4.6, .02, 3.8, PI * .5 * sg + PI, power=8)
    tree(S, sg * 7.6, 1.2, .05, 6.8, 3 + sg, (-sg * .18, .05), .30, lights=2)
    for i in range(5):
        grave(S, sg * (5.2 + q.uniform(-.6, 1.6)), -4.6 + i * 1.75, .03, 10 * sg + i, -sg * PI / 2 * .7)
    fence(S, sg * 8.7 * np.sin(2.3), 8.7 * np.cos(2.3), sg * 8.75, 2.6, .05, 1.6)
    fence(S, sg * 8.75, 2.6, sg * 3.4, 8.3, .05, 1.6)
grass(S, 0, 0, .03, 90, 9, 1, .6, ring_=(6.2, 9.2))
archway(S, 0, 8.7, 0, 2.55, 7.6, 0, .36, s=1.6, trac=(1.1, 1.1, 1.1), spring=.52)  # great gate, leaves standing open
for sg in (-1, 1):
    X_ = T(sg * 2.15, 0, 8.8, sg * 1.15)
    P = np.array([[(-sg * u * 1.95, h * 3.7 * (1 + .10 * u), 0) for u in np.linspace(0, 1, 3)] for h in (1., .5, 0)])
    V, F, _ = grid(P)
    S.add(V, F, np.stack([np.tile([0, .5, 1.], 3), np.repeat([0, .5, 1.], 3)], 1), 'fence', xf=X_, cut=True)
rose(S, (0, 8.2, 8.3), (0, .2, -1), 1.15, 4, glow=.5)
briar(
    S, [(-3.2, .2, 8.2), (-3.1, 3, 8.1), (-2.2, 5.8, 8.3), (-.5, 7.9, 8.3), (1.0, 7.8, 8.4), (2.4, 6.0, 8.2),
        (3.3, 3.2, 8.3), (3.2, .1, 8.5)], .13, .07, 3, roses=9, rs=.34)
X['waves'].append(dict(z=-99, n=0))
# ---- B. avenue of mourners ------------------------------------------------------------------
rect_floor(S, 0, 24.5, 0, 2.9, 15.6, 'flag', rough=.12, seed=4, depth=5)
for i, z in enumerate((12.5, 18.5, 24.5, 30.5, 36.5)):
    for sg in (-1, 1):
        plinth(S, sg * 3.35, z, -.1, 1.0, 1.0, 0)
        rect_floor(S, sg * 3.5, z, -.1, 1.0, 1.1, 'flag', walk=False, depth=2.5, seed=i * 2 + sg)
        statue(S, 'v_pray' if (i + (sg > 0)) % 2 else 'v_weep', sg * 3.35, z, .87, 2.25, -sg * PI / 2)
        if i < 4:
            fence(S, sg * 2.85, z + .8, sg * 2.85, z + 5.2, 0, 1.25)
        if i in (0, 2, 4):
            lamppost(S, sg * 2.55, z + 1.0, 0, 3.3, (-sg) * PI / 2, power=5.5, rad=8.5)
    if i % 2 == 1:
        archway(S, 0, z, 0, 2.75, 6.4, 0, .24, s=1.15, spring=.56, col=False)
for k, (z0, z1) in enumerate(((13, 26), (24, 38))):
    sg = 1 if k else -1
    briar(
        S, [(sg * 4.6, -1.5, z0), (sg * 3.6, 2.2, z0 + 2.), (sg * 1.4, 5.2, z0 + 4.6), (-sg * 1.6, 5.6, z0 + 7.4),
            (-sg * 3.7, 2.6, z0 + 10), (-sg * 4.8, -1.2, z1)], .24, .13, 7 + k, roses=10, rs=.55, lod=1)
notes([(0, .9, 13), (0, .9, 34)], 11)
X['waves'].append(dict(z=17, gate=None, foes=[['wick', -1, 24], ['wick', 1.2, 26], ['wick', 0, 29]]))
# ---- C. the broken terraces ---------------------------------------------------------------------
isl = [(0, 0, 44.2, 3.3), (3.2, .9, 51.2, 2.6), (-2.6, 1.9, 57.4, 2.7), (2.2, 3.0, 63.6, 2.6), (-.6, 4.3, 70.6, 3.6)]
for i, (x, y, z, r) in enumerate(isl):
    disc_floor(S, x, z, y, r, 'cobble' if i % 2 else 'flag', seed=20 + i, rough=.16, depth=4 + r, step=.62)
    if i in (1, 3):
        tree(
            S, x + (1.7 if x > 0 else -1.7), z + .6, y, 4.6, 40 + i, ((.25 if x > 0 else -.25), .1), .20, lights=1,
            depth=3)
    if i == 2:
        grave(S, x - 1.5, z + .8, y, 3, .9)
        candles(S, x - 1.2, y, z + .2, 5, .35, 3, power=2.2)
    grass(S, x, z, y, 14, r, 50 + i, .5, ring_=(r * .7, r * .98))
archway(S, isl[4][0], isl[4][2] + 1.2, isl[4][1], 1.75, 4.9, 0, .20, s=.95, spring=.55)
lantern(S, (isl[4][0], isl[4][1] + 3.6, isl[4][2] + 1.2), 1., WARM, 6, .8)
for a, b in zip(isl[:-1], isl[1:]):
    notes([(a[0], a[1] + 1.0, a[2] + 1.2), ((a[0] + b[0]) / 2, max(a[1], b[1]) + 2.4, (a[2] + b[2]) / 2),
           (b[0], b[1] + 1.0, b[2] - 1.)], 5)
X['checks'].append([isl[0][0], isl[0][1], isl[0][2], 0])
X['checks'].append([isl[4][0], isl[4][1], isl[4][2] - 1.0, 0])
briar(
    S, [(-9, -7, 46), (-7, 0, 52), (-3.8, 6.2, 58), (1.5, 8.6, 64), (7, 5.0, 69), (9.5, -6, 74)], .42, .26, 21,
    roses=11, rs=1.0, lod=1, leaves=.6)
notes([(-.6, 5.6, 74), (-.3, 6.0, 79), (0, 3.6, 85.5)], 7)
X['pages'].append([-5.6, 2.6, 63.6])
disc_floor(S, -5.8, 63.6, 1.4, 1.5, 'flag', seed=77, rough=.1, depth=3, step=.6)
candles(S, -6.4, 1.4, 64.2, 4, .3, 8)
# ---- D. the rotunda: first arena -------------------------------------------------------------------
AZ = 97.
AR = 12.5
disc_floor(S, 0, AZ, 0, AR, 'cobble', seed=31, rough=.03, depth=10)
for i in range(12):
    a = i * 2 * PI / 12 + PI / 12
    x, z = np.sin(a) * (AR - 1.0), AZ + np.cos(a) * (AR - 1.0)
    br = i in (1, 4, 6, 9)
    column(S, x, z, 0, (3.2 if i == 4 else 4.4 if br else 6.4), .36, 'flag', yaw=a, broken=br)
for i in (2, 7, 10, 11, 0):
    a0, a1 = i * 2 * PI / 12 + PI / 12, (i + 1) * 2 * PI / 12 + PI / 12
    if i in (7, 10, 2):
        am = (a0 + a1) / 2
        x, z = np.sin(am) * (AR - 1.05), AZ + np.cos(am) * (AR - 1.05)
        archmold(S, (AR - 1) * np.sin(PI / 12) - .30, 2.7, 'flag', T(x, 6.4, z, am), 1.1)
lathe(
    S, [(2.5, 0), (2.5, .42), (2.25, .55), (2.1, .55), (2.05, .18), (.9, .16), (.55, .3), (.42, 1.0), (.6, 1.2),
        (1.25, 1.45), (1.3, 1.55), (1.1, 1.52), (.3, 1.45), (.24, 1.9), (.35, 2.0)], 'flag', T(0, 0, AZ), 20, uv=.6)
statue(S, 'v_weep', 0, AZ, 1.95, 1.8, PI, col=False)
S.post(0, AZ, 2.5, 0, 1.0)
S.extra['pool'] = [[0, .40, AZ, 2.1]]
for i in (1, 4, 7, 10):
    a = i * 2 * PI / 12
    lamppost(S,
             np.sin(a) * (AR - 2.6), AZ + np.cos(a) * (AR - 2.6), 0, 3.6, a + PI, power=7.5, rad=10)
for i in range(6):
    a = .5 + i * 1.05
    candles(S, np.sin(a) * 2.95, 0, AZ + np.cos(a) * 2.95, 4, .3, 60 + i, power=1.6)
grass(S, 0, AZ, 0, 70, AR, 71, .6, ring_=(AR - 1.6, AR))
X['checks'].append([0, 0, AZ - 10.2, 0])
X['arenas'] = [
    dict(
        x=0, z=AZ, r=AR - .4, in_=[0, AZ - AR], out=[0, AZ + AR], waves=[[['wick', -5, 3], ['wick', 5, 3],
                                                                          ['wick', 0, 6], ['wick', -3, 7]],
                                                                         [['mourner', -4, 4], ['mourner', 4, 4],
                                                                          ['wick', 0, 7], ['wick', 6, -2]],
                                                                         [['raven', -5, 2], ['raven', 5, 2],
                                                                          ['raven', 0, 6], ['mourner', 0, 7]]])
]
# ---- E. briar walk and the four bells --------------------------------------------------------------
rect_floor(S, 0, 120.5, 0, 3.4, 11.6, 'cobble', rough=.18, seed=41, depth=5)
for i in range(6):
    z = 111.5 + i * 3.7
    sg = -1 if i % 2 else 1
    briar(
        S, [(sg * 4.8, -1.2, z - .8), (sg * 3.9, 2.0, z), (sg * 2.0, 4.6, z + .8), (-sg * 1.0, 5.2, z + 1.4),
            (-sg * 3.4, 3.2, z + 2.2), (-sg * 4.4, .2, z + 2.8), (-sg * 4.8, -1.6, z + 3)], .26, .15, 80 + i, roses=7,
        rs=.62, lod=1, leaves=.8)
    if i % 2 == 0:
        lantern(S, (sg * 1.3, 3.5, z + 1.), .9, WARM, 5, 1.1)
    grave(S, sg * 2.7, z, 0, 90 + i, -sg * .7)
    candles(S, sg * 2.4, 0, z - .9, 3, .25, 95 + i, power=1.6)
notes([(0, .9, 111), (0, .9, 121)], 6)
X['pages'].append([-3.0, 1.0, 117.6])
BZ = 138.
disc_floor(S, 0, BZ, 0, 6.8, 'flag', seed=51, rough=.04, depth=7)
for i, (x, z, h) in enumerate(
    ((-3.9, BZ + 1.2, 3.2), (-1.45, BZ + 2.9, 3.6), (1.45, BZ + 2.9, 3.6), (3.9, BZ + 1.2, 3.2))):
    a = np.arctan2(x, z - BZ)
    X_ = T(x, 0, z, a)
    for sg in (-1, 1):
        tub(S, [(sg * .62, 0, 0), (sg * .60, h * .5, 0), (sg * .46, h * .86, 0), (0, h, 0)], .055, 'iron', X_, 7)
        lathe(S, [(.16, 0), (.16, .06), (.07, .14)], 'iron', T(*X_.at(sg * .62, 0, 0)), 8)
    tub(S, [(-.52, h * .72, 0), (.52, h * .72, 0)], .04, 'iron', X_, 6)
    X['bells'].append(dict(x=x, y=h * .70, z=z, n=['D4', 'F4', 'A4', 'Bb4'][i]))
    S.post(x, z, .5, 0, 3)
for a in (-2.5, -1.9, 1.9, 2.5):
    x, z = np.sin(a) * 6.1, BZ + np.cos(a) * 6.1
    plinth(S, x, z, 0, .8, .7, a + PI)
    urn(S, x, z, .68, .8)
X['box'] = [0, 0, BZ - .6]
polyprism(S, [(-.42, -.3), (.42, -.3), (.42, .3), (-.42, .3)], 0, .95, 'flag', T(0, 0, BZ - .6), (1, 1, 1))
S.post(0, BZ - .6, .55, 0, 1.2)
candles(S, -1.4, 0, BZ - .4, 4, .25, 3)
candles(S, 1.4, 0, BZ - .4, 4, .25, 4)
archway(S, 0, BZ + 6.4, 0, 1.9, 5.6, 0, .26, s=1.2, spring=.56)
X['gates'].append(dict(id='bells', x=0, y=0, z=BZ + 6.4, w=1.65, h=4.4))
X['checks'].append([0, 0, BZ - 4.8, 0])
# ---- F. crypt court: second arena ------------------------------------------------------------------
CZ = 162.
rect_floor(S, 0, 147.6, 0, 2.0, 3.4, 'flag', depth=3, seed=61)
rect_floor(S, 0, CZ, 0, 11.5, 11.5, 'flag', rough=.05, seed=62, depth=9)
crypt(S, -9.2, CZ + 4.5, 0, PI / 2, 1.05, 1.5)
crypt(S, 9.2, CZ + 4.5, 0, -PI / 2, 1.05, 1.5)
crypt(S, -9.4, CZ - 5.2, 0, PI / 2, .9, 1.3, RED)
tree(S, 8.6, CZ - 5.0, 0, 8.6, 71, (-.12, .05), .46, lights=4)
for i in range(9):
    grave(S, 8.8 + q.uniform(-1.8, 1.4), CZ - 9.5 + i * 1.1, 0, 100 + i, -PI / 2 + .3)
for sg in (-1, 1):
    fence(S, sg * 2.4, CZ - 11.1, sg * 11, CZ - 11.1, 0, 1.7)
    fence(S, sg * 2.4, CZ + 11.1, sg * 11, CZ + 11.1, 0, 1.7)
    fence(S, sg * 11.1, CZ - 11, sg * 11.1, CZ + 11, 0, 1.7)
    lamppost(S, sg * 3.2, CZ - 9.8, 0, 3.6, -sg * .6, power=7)
    lamppost(S, sg * 3.2, CZ + 9.8, 0, 3.6, PI + sg * .6, power=7)
grass(S, 0, CZ, 0, 80, 11, 72, .6, ring_=(7.5, 11))
X['pages'].append([-9.4, 1.0, CZ - 8.6])
X['checks'].append([0, 0, CZ - 9.6, 0])
X['arenas'].append(
    dict(
        x=0, z=CZ, r=10.6, sq=1, in_=[0, CZ - 11.2], out=[0, CZ + 11.2], waves=[[['mourner', -5, 3], ['mourner', 5, 3],
                                                                                 ['raven', 0, 6]],
                                                                                [['wick', -6, 0], ['wick', 6, 0],
                                                                                 ['wick', -3, 7], ['wick', 3, 7],
                                                                                 ['mourner', 0, 8]],
                                                                                [['mourner', -6, -2],
                                                                                 ['mourner', 6, -2], ['mourner', 0, 8],
                                                                                 ['raven', -4, 6], ['raven', 4, 6]]]))
# ---- G. court of the rose: the Topiarist --------------------------------------------------------------
GZ = 198.
GR = 16.
stairs(S, 0, 177.6, 0, -1.6, 4.2, 8.2)
disc_floor(S, 0, GZ, -1.6, GR, 'cobble', seed=81, rough=.02, depth=13)
for i in range(16):
    a = i * 2 * PI / 16
    if i == 8:
        continue
    x, z = np.sin(a) * (GR - .9), GZ + np.cos(a) * (GR - .9)
    if i % 2:
        column(S, x, z, -1.6, 5.0 + .6 * (i % 3), .40, 'flag', yaw=a, broken=i % 3 == 0, kind=0)
    else:
        plinth(S, x, z, -1.6, 1.1, 1.0, a)
        statue(S, 'v_weep' if i % 4 else 'v_pray', x, z, -.62, 2.3, a + PI)
for i in range(16):
    if i in (7, 8):
        continue
    a0, a1 = i * 2 * PI / 16, (i + 1) * 2 * PI / 16
    fence(
        S,
        np.sin(a0) * (GR - .9), GZ + np.cos(a0) * (GR - .9),
        np.sin(a1) * (GR - .9), GZ + np.cos(a1) * (GR - .9), -1.6, 1.5, posts=False, wall=False)
for i in (1, 5, 11, 15, 3, 13):
    a = i * 2 * PI / 16
    lamppost(S,
             np.sin(a) * (GR - 2.4), GZ + np.cos(a) * (GR - 2.4), -1.6, 3.8, a + PI, power=8, rad=11)
for k in range(5):  # the mother rose, behind the court
    a = -.9 + k * .45
    briar(
        S, [(np.sin(a) * 21, -12, GZ + np.cos(a) * 21), (np.sin(a) * 20, 2, GZ + np.cos(a) * 20.5),
            (np.sin(a * .8) * 17, 10, GZ + 18), (np.sin(a * .5) * 9, 16 + k % 2 * 2, GZ + 17.5),
            (np.sin(a * .3) * 3, 17.5, GZ + 16.5)], 1.0, .5, 200 + k, roses=6, rs=1.7, lod=1, leaves=.25, m=10)
rose(S, (0, 17., GZ + 15.4), (0, -.25, -1), 6.2, 9, glow=.75, lod=0, leafs=False)
S.light((0, 12, GZ + 9), RED, 12, 24)
X['boss'] = dict(x=0, z=GZ, y=-1.6, r=GR - 1.6, in_=[0, GZ - GR], kind='topiarist')
X['checks'].append([0, 0, CZ + 9.4, 0])
# ---- the far garden -------------------------------------------------------------------------------------
S.cur = 'far'
statue(S, 'v_weep', -62, 236, -46, 104, 2.62, tris=9000, uv=5, tint=(.62, .66, .74), col=False)
for i, (x, z, h, w) in enumerate(
    ((44, 150, 70, 6.5), (60, 190, 92, 8), (33, 215, 60, 5.5), (-28, 236, 66, 6), (24, 262, 96, 8.5), (-62, 215, 84, 8),
     (70, 110, 64, 6), (-74, 120, 58, 6), (4, 292, 122, 10), (-40, 280, 90, 8))):
    spire(S, x, z, -38, h, w, i, tint=(.55, .60, .72), glow=1.5)
for i in range(16):
    a = q.uniform(-1, 1)
    d = q.uniform(24, 44)
    x = np.sign(a) * (16 + d * .6)
    z = q.uniform(20, 220)
    disc_floor(
        S, x, z, q.uniform(-14, 3), q.uniform(2.5, 6), 'cobble', 'flag', 300 + i, .2, q.uniform(6, 12), step=1.6,
        walk=False, tint=(.7, .75, .85))
for i in range(7):
    sg = -1 if i % 2 else 1
    z = 30 + i * 30
    tree(
        S, sg * (17 + 3 * (i % 3)), z, -5, 15, 400 + i, (-sg * .15, 0), .8, depth=3, collide=False, tint=(.7, .75, .9))
    disc_floor(S, sg * (17 + 3 * (i % 3)), z, -5.2, 4, 'cobble', 'flag', 500 + i, .2, 9, step=1.4, walk=False)
S.cur = None
X['zones'] = [[-20, 0, -.02, 18, 7.4, 50], [12, 0, 0, 17, 7.2, 50], [42, 0, 0, 21, 8.6, 52], [72, 0, 0, 24, 9.4, 54],
              [86, 0, 0, 27, 10.2, 52], [110, 0, 0, 17, 7.4, 50], [131, 0, 0, 22, 8.8, 50], [151, 0, 0, 27, 10.4, 52],
              [174, 0, 0, 24, 11.5, 54]]
for z in (24, 44, 97, 138, 162, 198):
    X['mist'].append([0, -.2, z, 11 if z > 90 else 7])
ray(7, 20, 15, -.4, 0, 1.6, .9, 4.0, (.62, .76, 1.), .10)
ray(9, 21, 36, -.6, 0, 24, .8, 3.6, (.62, .76, 1.), .10)
ray(9, 20, 132, .2, 0, 120, .8, 3.4, (.62, .76, 1.), .11)
ray(10, 24, 150, 0, 0, 138, .9, 4.4, (.62, .76, 1.), .11)
ray(-9, 22, 60, 2, 0, 66, .6, 3.2, (.55, .70, 1.), .10)
ray(10, 26, 90, 0, 0, 97, .8, 4.6, (.55, .70, 1.), .12)
ray(-12, 24, 156, -2, 0, 162, .8, 4.2, (.55, .70, 1.), .11)
ray(8, 30, 190, 1, -1.6, 198, 1., 5.5, (.65, .62, 1.), .12)
S.extra.update(X)
if __name__ == '__main__':
    bake_export(
        S, 'garden', [
            'wall', 'cobble', 'flag', 'marble', 'iron', 'bark', 'petal', 'leaf', 'rock', 'slate', 'wax', 'glass',
            'fence', 'tracery'
        ], MADE + '/garden.js', rays=int(sys.argv[1]) if len(sys.argv) > 1 else 96, far=('far', ))
