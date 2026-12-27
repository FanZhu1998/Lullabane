# the ornament shared by her dress, her enemies and the marks a blow leaves: staves, clefs, notes, thorned roses, moths, tracery
from texlib import *
import numpy as np, cairocffi as ca

pi = np.pi

def catm(P, n):
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0,
                    len(P) - 1 - 1e-9, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f**3)

def brush(c, P, w, n=0):
    """a pen stroke whose width follows w along the path"""
    P = np.asarray(P, float)
    w = np.asarray(w, float)
    if n:
        k = np.linspace(0, 1, len(P))
        P = catm(P, n)
        w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w) if len(w) != n else w
    elif len(w) != len(P):
        w = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(w)), w)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    L, R = P + N * w[:, None] / 2, P - N * w[:, None] / 2
    for k in range(len(P) - 1):
        c.move_to(*L[k])
        c.line_to(*L[k + 1])
        c.line_to(*R[k + 1])
        c.line_to(*R[k])
        c.close_path()
    c.set_fill_rule(0)
    c.fill()
    for q, r in ((P[0], w[0] / 2), (P[-1], w[-1] / 2)):
        c.arc(*q, max(r, 1e-6), 0, 7)
        c.fill()

def at(c, x, y, s=1., a=0., fx=1, fn=None, *A, **K):
    c.save()
    c.translate(x, y)
    c.rotate(a)
    c.scale(s * fx, s)
    fn(c, *A, **K)
    c.restore()

def clef(c):
    """treble clef; one unit is a stave space, origin on the G line, y down"""
    P = np.array([(.02, .34), (-.34, .16), (-.36, -.36), (.06, -.66), (.60, -.44), (.76, .16), (.40, .80), (-.36, .92),
                  (-1.02, .42), (-1.12, -.52), (-.62, -1.42), (.06, -2.18), (.48, -3.02), (.38, -3.92), (.10, -4.22),
                  (-.18, -3.60), (-.12, -2.40), (.10, -.8), (.34, .9), (.42, 1.78), (.12, 2.42), (-.42, 2.36)])
    w = [.10, .14, .20, .26, .30, .32, .30, .26, .26, .34, .40, .36, .30, .18, .10, .20, .17, .14, .14, .14, .13, .12]
    brush(c, P, w, 160)
    c.arc(-.44, 2.06, .36, 0, 7)
    c.fill()

def note(c, kind=0, up=True):
    """kind 0 crotchet, 1 quaver, 2 pair of quavers, 3 minim"""
    def head(x, y):
        c.save()
        c.translate(x, y)
        c.rotate(-.42)
        c.scale(1., .66)
        c.arc(0, 0, .62, 0, 7)
        c.restore()
        c.fill() if kind != 3 else (c.set_line_width(.20), c.stroke())

    s = -1 if up else 1
    sx = .53 if up else -.53
    head(0, 0)
    c.set_line_width(.14)
    c.move_to(sx, -.12 * (-s))
    c.line_to(sx, s * 3.4)
    c.stroke()
    if kind == 1:
        brush(
            c, [(sx, s * 3.4), (sx + .12, s * 2.7), (sx + .85, s * 2.05), (sx + .62, s * 1.2)], [.30, .26, .16, .04],
            24)
    if kind == 2:
        head(2.4, .55)
        c.set_line_width(.14)
        c.move_to(2.4 + sx, .4)
        c.line_to(2.4 + sx, s * 2.9)
        c.stroke()
        c.move_to(sx - .07, s * 3.4)
        c.line_to(2.47 + sx, s * 2.9)
        c.line_to(2.47 + sx, s * 2.9 + .50)
        c.line_to(sx - .07, s * 3.4 + .50)
        c.close_path()
        c.fill()

def rosehead(c, k=0, lines=True):
    """a full rose seen from the front, radius 1: petals as filled shapes with gaps cut between them"""
    r = np.random.default_rng(40 + k)
    for R, n, o in ((1., 5, 0.), (.76, 5, .6), (.52, 4, .3)):
        for i in range(n):
            a = o + i * 2 * pi / n + r.normal(0, .06)
            c.save()
            c.rotate(a)
            c.move_to(.10 * R, -.05 * R)
            c.curve_to(.30 * R, -.72 * R, .86 * R, -.72 * R, .97 * R, -.18 * R)
            c.curve_to(1.05 * R, .06 * R, .98 * R, .34 * R, .80 * R, .44 * R)
            c.curve_to(.55 * R, .50 * R, .25 * R, .30 * R, .10 * R, .05 * R)
            c.close_path()
            c.set_operator(ca.OPERATOR_CLEAR)
            c.set_line_width(.10)
            c.stroke_preserve()
            c.set_operator(ca.OPERATOR_OVER)
            c.fill()
            c.restore()
    c.set_operator(ca.OPERATOR_CLEAR)
    P = [(np.cos(t) * (.30 - .028 * t), np.sin(t) * (.30 - .028 * t)) for t in np.linspace(0, 9.5, 50)]
    brush(c, P, [.02, .07, .06, .05])
    c.set_operator(ca.OPERATOR_OVER)

def rleaf(c, L=1., W=.42):
    """toothed rose leaf along +x with its midrib cut out"""
    n = 9
    up = []
    for i in range(n + 1):
        t = i / n
        w = W * np.sin(pi * t**.8)**.9
        up += [(t * L, -w), (min(1, t + .55 / n) * L, -w * 1.12 - .02 * L * (0 < i < n))]
    c.move_to(0, 0)
    [c.line_to(*p) for p in up]
    c.line_to(L, 0)
    [c.line_to(x, -y) for x, y in up[::-1]]
    c.close_path()
    c.fill()
    c.set_operator(ca.OPERATOR_CLEAR)
    c.set_line_width(.045 * L)
    c.move_to(.06 * L, 0)
    c.line_to(.9 * L, 0)
    c.stroke()
    c.set_line_width(.022 * L)
    for i in range(1, 6):
        x = i / 6.5 * L
        w = W * np.sin(pi * (i / 6.5)**.8) * .75
        [(c.move_to(x, 0), c.line_to(x + .13 * L, q * w), c.stroke()) for q in (-1, 1)]
    c.set_operator(ca.OPERATOR_OVER)

def vine(c, P, w=.05, thorns=1., leaves=1., seed=0, step=.22, ls=.30, tend=True):
    """a thorned stem; returns points along it"""
    r = np.random.default_rng(seed)
    P = np.asarray(P, float)
    Q = catm(P, max(24, len(P) * 16))
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    brush(c, Q, [w * .6, w, w, w * .8, w * .35])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    s = step * .4
    side = 1
    while s < L[-1] * .97:
        i = np.searchsorted(L, s)
        i = min(i, len(Q) - 1)
        a = np.arctan2(T[i, 1], T[i, 0])
        x, y = Q[i]
        if r.random() < thorns:
            b = a + side * 1.15
            q = w * 2.4
            c.move_to(x - np.cos(a) * w * .9, y - np.sin(a) * w * .9)
            c.line_to(x + np.cos(b) * q, y + np.sin(b) * q)
            c.line_to(x + np.cos(a) * w * .9, y + np.sin(a) * w * .9)
            c.close_path()
            c.fill()
        if r.random() < leaves * .55:
            at(c, x, y, ls * r.uniform(.8, 1.15), a - side * r.uniform(.5, .95), 1, rleaf)
        elif tend and r.random() < .35:
            b = a - side * .5
            q = ls * .9
            brush(
                c, [(
                    x + np.cos(b + k * .55 * side) * q * (1 - abs(k - 1.2) * .28) * min(1, k / 1.2 + .02),
                    y + np.sin(b + k * .55 * side) * q * (1 - abs(k - 1.2) * .28) * min(1, k / 1.2 + .02))
                    for k in np.linspace(0, 2.6, 20)], [w * .6, w * .4, w * .2])
        s += step * r.uniform(.8, 1.25)
        side = -side
    return Q, T

def moth(c):
    """about two units across, wings spread"""
    for f in (-1, 1):
        c.save()
        c.scale(f, 1)
        c.move_to(.05, -.05)
        c.curve_to(.30, -.55, .85, -.82, 1.02, -.66)
        c.curve_to(1.06, -.40, .86, -.06, .55, .04)
        c.curve_to(.35, .08, .15, .06, .05, .02)
        c.close_path()
        c.fill()
        c.move_to(.05, .02)
        c.curve_to(.35, .06, .70, .16, .70, .36)
        c.curve_to(.68, .60, .42, .70, .30, .58)
        c.curve_to(.16, .42, .08, .22, .05, .10)
        c.close_path()
        c.fill()
        c.set_operator(ca.OPERATOR_CLEAR)
        c.arc(.70, -.42, .10, 0, 7)
        c.fill()
        c.arc(.45, .36, .08, 0, 7)
        c.fill()
        c.set_line_width(.028)
        for a in (-.95, -.62, -.32):
            c.move_to(.12, -.04)
            c.line_to(.12 + .72 * np.cos(a), -.04 + .72 * np.sin(a))
            c.stroke()
        c.set_operator(ca.OPERATOR_OVER)
        c.arc(.70, -.42, .045, 0, 7)
        c.fill()
        c.arc(.45, .36, .036, 0, 7)
        c.fill()
        brush(c, [(.03, -.16), (.10, -.36), (.26, -.46)], [.03, .025, .015], 12)
        c.restore()
    c.save()
    c.scale(.075, .26)
    c.arc(0, .15, 1, 0, 7)
    c.restore()
    c.fill()

def trefoil(c, R=1., lw=.12):
    c.set_line_width(lw * R)
    for i in range(3):
        a = -pi / 2 + i * 2 * pi / 3
        c.new_sub_path()
        c.arc(np.cos(a) * .48 * R,
              np.sin(a) * .48 * R, .46 * R, a - 2.1, a + 2.1)
    c.stroke()

def rosewindow(c, R=1., n=12, lw=.035, glass=False):
    """tracery of a gothic rose: rings, petals, trefoils"""
    c.set_line_width(lw * R)
    for r, k in ((.985, 1.5), (.90, .8), (.30, 1.2), (.12, 1.)):
        c.set_line_width(lw * R * k)
        c.arc(0, 0, r * R, 0, 7)
        c.stroke()
    for i in range(n):
        a = i * 2 * pi / n
        c.save()
        c.rotate(a)
        c.set_line_width(lw * R)
        c.move_to(.30 * R, 0)
        c.line_to(.62 * R, 0)
        c.stroke()
        h = pi / n
        c.move_to(.62 * R, 0)
        x, y = .90 * R * np.cos(h), .90 * R * np.sin(h)
        c.curve_to(.74 * R, .02 * R, .86 * R, y * .35, x, y)
        c.move_to(.62 * R, 0)
        c.curve_to(.74 * R, -.02 * R, .86 * R, -y * .35, x, -y)
        c.stroke()
        c.save()
        c.rotate(h)
        c.set_line_width(lw * R * .8)
        c.arc(.60 * R, 0, .125 * R * 12 / n * 1.05, 0, 7)
        c.stroke()
        c.save()
        c.translate(.60 * R, 0)
        c.rotate(pi / 2)
        trefoil(c, .10 * R * 12 / n, .16)
        c.restore()
        c.arc(.80 * R, 0, .035 * R, 0, 7)
        c.stroke()
        c.restore()
        c.arc(.21 * R, 0, .055 * R * 12 / n, 0, 7)
        c.stroke()
        c.restore()

def drawn(w, h, fn, ss=3, sx=None, sy=None):
    """draw at ss times the size in user units of pixels, then average down"""
    s = ca.ImageSurface(ca.FORMAT_A8, w * ss, h * ss)
    c = ca.Context(s)
    c.set_source_rgba(0, 0, 0, 1)
    c.set_line_cap(1)
    c.set_line_join(1)
    c.scale(ss * (sx or 1), ss * (sy or 1))
    fn(c)
    return cv2.resize(arr(s), (w, h), interpolation=cv2.INTER_AREA)
