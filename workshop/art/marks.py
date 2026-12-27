# the marks a blow leaves: one sheet of 2048x1024 with four grey planes stacked in a file
#   A line: what glows      B when: the moment each point appears, 0..1      C body: a soft field, .5 at the edge      D more: pane, shade or wet light
from motifs import *
import cv2, numpy as np, sys
from where import GAME
from scipy.ndimage import gaussian_filter as gf, map_coordinates

W, H = 2048, 1024
S = [np.zeros((H, W), np.float32) for _ in range(4)]
R = np.random.default_rng(7)

def put(x, y, line=None, when=None, body=None, more=None):
    for s, a in zip(S, (line, when, body, more)):
        if a is not None:
            h, w = a.shape
            s[y:y + h, x:x + w] = np.clip(a, 0, 1)

def noise(w, h, fx, fy, o=4, seed=0):
    r = np.random.default_rng(seed)
    s = 0
    a = 1
    t = 0
    for k in range(o):
        n = r.random((max(2, int(fy * 2**k)) + 3, max(2, int(fx * 2**k)) + 3)).astype(np.float32)
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        s = s + a * cv2.remap(
            n, x / w * fx * 2**k + 1, y / h * fy * 2**k + 1, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t += a
        a *= .5
    return s / t

def sdf(m, sp):
    m = (m > .5).astype(np.uint8)
    return .5 + (cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)) / (2 * sp)

def sd(w, h, fn, sp, k=3, **a):
    """drawn large, turned into a distance field, brought down"""
    m = drawn(w * k, h * k, fn, 1, k * a.get('s', 1), k * a.get('s', 1))
    return cv2.resize(sdf(m, sp * k).astype(np.float32), (w, h),
                      interpolation=cv2.INTER_AREA), cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)

sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# ---------------------------------------------------------------- two strokes of the pen over five strings
def stroke(k, seed, heavy):
    w, h = 1024, 256
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = x / w
    mid = lambda u: h * .5 + (34 if heavy else 26) * (1 - (2 * u - 1)**2) - 14
    env = lambda u: np.sin(pi * np.clip(u, 0, 1))**.75
    n = noise(w, h, 5, 60, 3, seed)
    n2 = noise(w, h, 14, 120, 3, seed + 1)
    n3 = noise(w, h, 9, 5, 4, seed + 2)
    prof = np.sin(pi * np.clip(u, 0, 1)**.62)**1.15 * (46 if heavy else 30) * (1 + .25 * (n3 - .5))
    d = np.abs(y - mid(u) - (n3 - .5) * 10) / np.maximum(prof, 1.)
    dry = sst(.30, 1., u) * .9 + .18
    body = 1.05 - d * .72 - dry * np.abs(n - .5) * 1.7 - dry * (n2 - .5) * .9
    body = np.where((u < .012) | (u > .985), 0,
                    body * sst(0, .05, u) * sst(1., .93, u))
    if heavy:  # what the brush throws off at the end of its travel
        for i in range(46):
            X = w * r.uniform(.55, .99)
            Y = mid(X / w) + r.normal(0, 40) * (X / w)
            q = r.uniform(1.5, 7) * (1.2 - X / w * .6)
            body = np.maximum(body, 1.0 - np.hypot((x - X) / 2.4, y - Y) / q * .5)
    sp = 19 if heavy else 16

    def lines(c):
        for i in range(-2, 3):
            t = np.linspace(.01, .99, 300)
            amp = (3.2 + 2.2 * abs(i)) * (1 if i % 2 else -1)
            yy = mid(t) + i * sp * env(t) + amp * np.sin(t * pi * (9 + abs(i))) * env(t)**1.5 * .55
            brush(
                c, np.stack([t * w, yy], 1),
                np.interp(t, [0, .12, .5, .85, 1], [.6, 2.0, 3.0, 2.0, .5]) * (1.15 if heavy else 1))
        P = [.20, .34, .46, .60, .71, .82] if heavy else [.30, .45, .62, .76]
        for j, t in enumerate(P):
            i = r.integers(-2, 3) * .5
            k = [1, 2, 0, 1, 2, 1][j % 6]
            e = env(np.array(t))
            at(
                c, t * w, float(mid(np.array(t)) + i * sp * e), sp * .92 * float(e)**.4, r.uniform(-.12, .12), 1, note,
                k, i > -.4)
        if heavy:
            at(c, .105 * w, float(mid(np.array(.105))) + 8, 15, -.06, 1, clef)
        if heavy:
            vine(
                c, [(w * .18, mid(.18) + 34), (w * .36, mid(.36) - 58), (w * .56, mid(.56) + 52),
                    (w * .78, mid(.78) - 34), (w * .95, mid(.95) + 8)], 4.4, 1., 1., 5, 44, 40)

    line = drawn(w, h, lines, 2)
    when = np.clip(u * .93 + .10 * (n - .5) + .05 * (n3 - .5) + .02, 0, 1)
    wet = sst(.55, .9, body) * sst(.52, .75, n) * .8
    put(0, 256 * k, line, when, body, wet)

stroke(0, 3, False)
stroke(1, 11, True)

# ---------------------------------------------------------------- the rose window: lead, panes, and the order in which they light
def window():
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    X, Y = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
    r = np.hypot(X, Y) / .93
    a = np.arctan2(Y, X)
    line = drawn(n, n, lambda c: at(c, n / 2, n / 2, n / 2 * .93, 0, 1, lambda c: rosewindow(c, 1., 12, .030)), 3)
    m = (line < .35).astype(np.uint8)
    cnt, lab = cv2.connectedComponents(m, connectivity=4)
    out = np.zeros((n, n), np.float32)
    w = np.zeros((n, n), np.float32)
    rr = np.random.default_rng(4)
    for i in range(1, cnt):
        q = lab == i
        c = q.sum()
        R_ = r[q].mean()
        if R_ > 1.0 or c < 12:
            continue
        A = a[q].mean()
        s = int(round(np.arctan2(np.sin(a[q]).mean(), np.cos(a[q]).mean()) / (pi / 12)))
        hue = [.9, .1, .5, .3, .7][(
            0 if R_ < .13 else 1 if R_ < .29 else 3 if R_ < .52 and c > 500 else
            (2 if s % 2 else 0) if R_ < .70 else 4 if c < 350 else (1 if s % 4 < 2 else 0))]
        out[q] = hue
        w[q] = np.clip(R_ * .72 + .10 * rr.random(), 0, 1)
    out = cv2.dilate(out, np.ones((7, 7)))
    w = np.where(m > 0, w, np.clip(r * .72, 0, 1))
    w = np.where(r > 1.0, 1, w)
    shade = noise(n, n, 9, 9, 4, 3)
    body = sst(1.02, .97, r)
    return line, cv2.dilate(w.astype(np.float32), np.ones((3, 3))), body * (.56 + .44 * shade), out

a, b, c, d = window()
put(1024, 0, a, b, c, d)

# ---------------------------------------------------------------- a glory of engraved rays with a rosette at its heart
def glory():
    n = 512
    r = np.random.default_rng(21)

    def f(c):
        c.translate(n / 2, n / 2)
        for i in range(112):
            a = i / 112 * 2 * pi + r.normal(0, .008)
            long = i % 8 == 0
            mid = i % 4 == 0
            r0 = .17 if mid else r.uniform(.24, .34)
            r1 = (.97 if long else .74 if mid else r.uniform(.42, .62))
            w = 3.6 if long else 2.4 if mid else 1.5
            t = np.linspace(0, 1, 14)
            wav = (np.sin(t * pi * 3) * .010 * (1 if i % 16 else 0) if mid else 0 * t)
            q = r0 + (r1 - r0) * t
            brush(
                c, np.stack([np.cos(a + wav) * q * n / 2, np.sin(a + wav) * q * n / 2], 1),
                w * np.array([.5, 1, .8, .55, .12]))
        for q, w in ((.155, 2.2), (.135, 1.2), (.36, 1.1)):
            c.set_line_width(w)
            c.arc(0, 0, q * n / 2, 0, 7)
            c.stroke()
        for i in range(24):
            a = i / 24 * 2 * pi
            c.arc(np.cos(a) * .36 * n / 2, np.sin(a) * .36 * n / 2, 3.2 if i % 2 else 1.8, 0, 7)
            c.fill()
        at(c, 0, 0, .12 * n / 2, 0, 1, rosehead)

    line = drawn(n, n, f, 3)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    q = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    return line, np.clip(q * .9 + .12 * (noise(n, n, 30, 30, 2, 9) - .5), 0, 1), gf(line, 3) * 1.6, line * 0

a, b, c, d = glory()
put(1536, 0, a, b, c, d)

# ---------------------------------------------------------------- a score written in a circle
def circle():
    n = 512
    r = np.random.default_rng(5)
    R0, sp = .62, .052

    def f(c):
        c.translate(n / 2, n / 2)
        c.scale(n / 2, n / 2)
        for i in range(5):
            c.set_line_width(.0085)
            c.arc(0, 0, R0 + i * sp, 0, 7)
            c.stroke()
        for q, w in ((.965, .016), (.935, .006), (.52, .010), (.495, .005)):
            c.set_line_width(w)
            c.arc(0, 0, q, 0, 7)
            c.stroke()
        N = 26
        for i in range(N):
            a = i / N * 2 * pi
            k = i % 13
            if k == 0:
                at(c, np.cos(a) * (R0 + sp * 1.2), np.sin(a) * (R0 + sp * 1.2), sp * .95, a + pi / 2, 1, clef)
            elif k in (5, 9):
                c.set_line_width(.008)
                c.move_to(np.cos(a) * R0, np.sin(a) * R0)
                c.line_to(np.cos(a) * (R0 + 4 * sp),
                          np.sin(a) * (R0 + 4 * sp))
                c.stroke()
            else:
                p = r.integers(0, 8) * .5
                at(
                    c,
                    np.cos(a) * (R0 + p * sp),
                    np.sin(a) * (R0 + p * sp), sp * .92, a + pi / 2, 1, note,
                    [0, 1, 3, 1, 0, 2][r.integers(0, 6)] if k not in (4, 8, 12) else 1, p < 2)
        for i in range(12):
            a = i / 12 * 2 * pi
            c.save()
            c.rotate(a)
            c.set_line_width(.010)
            c.move_to(.10, 0)
            c.curve_to(.22, .10, .36, .10, .49, 0)
            c.curve_to(.36, -.10, .22, -.10, .10, 0)
            c.stroke()
            c.arc(.31, 0, .022, 0, 7)
            c.fill()
            c.restore()
        at(c, 0, 0, .105, 0, 1, rosehead)

    line = drawn(n, n, f, 3)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    X, Y = x - n / 2, y - n / 2
    q = np.hypot(X, Y) / (n / 2)
    a = (np.arctan2(Y, X) / (2 * pi)) % 1
    return line, np.where(q > .5, .18 + .80 * a, q * .36), gf(line, 4) * 1.5, line * 0

a, b, c, d = circle()
put(0, 512, a, b, c, d)

# ---------------------------------------------------------------- porcelain giving way: a web of cracks from the point of the blow
def crack():
    n = 512
    r = np.random.default_rng(31)
    L = np.zeros((n * 2, n * 2), np.uint8)
    T = np.ones((n * 2, n * 2), np.float32)
    C = n
    spokes = []
    for i in range(12):
        a = i / 12 * 2 * pi + r.normal(0, .10)
        p = np.array([C, C], float)
        q = [p.copy()]
        ln = r.uniform(.62, .97) * n
        s = 0
        while s < ln:
            st = r.uniform(22, 58)
            a += r.normal(0, .12) + (i / 12 * 2 * pi - a) * .25
            p = p + st * np.array([np.cos(a), np.sin(a)])
            s += st
            q.append(p.copy())
        spokes.append(q)
        for j in range(len(q) - 1):
            t = j / len(q)
            cv2.line(
                L, tuple(int(v) for v in q[j]), tuple(int(v) for v in q[j + 1]), 255, max(1, int(7 * (1 - t)**1.3 + 1)),
                cv2.LINE_AA)
            if r.random() < .45 and j > 0:
                b = a + r.choice([-1, 1]) * r.uniform(.5, 1.0)
                w = q[j]
                for k in range(r.integers(2, 4)):
                    v = w + r.uniform(18, 38) * np.array([np.cos(b), np.sin(b)])
                    cv2.line(L, tuple(int(z) for z in w), tuple(int(z) for z in v), 255, 2, cv2.LINE_AA)
                    w = v
                    b += r.normal(0, .3)
    for i in range(12):  # threads of the web between spokes
        A, B = spokes[i], spokes[(i + 1) % 12]
        for j in range(1, min(len(A), len(B)) - 1):
            if r.random() < .62:
                a, b = A[j], B[j]
                m = (a + b) / 2 * .94 + np.array([C, C]) * .06 + r.normal(0, 5, 2)
                [
                    cv2.line(L, tuple(int(v) for v in p), tuple(int(v) for v in q), 220, 2, cv2.LINE_AA)
                    for p, q in ((a, m), (m, b))
                ]
    line = cv2.resize(L, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    q = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    m = (cv2.resize(L, (n, n)) < 70).astype(np.uint8)
    cnt, lab = cv2.connectedComponents(m, connectivity=4)
    sh = np.zeros(cnt, np.float32)
    sh[1:] = r.random(cnt - 1)
    return np.clip(line * 1.3, 0, 1), np.clip(q + .05 * (noise(n, n, 20, 20, 2, 8) - .5), 0,
                                              1), gf(line, 2.5) * 1.7, sh[lab] * sst(1., .75, q)

a, b, c, d = crack()
put(512, 512, a, b, c, d)

# ---------------------------------------------------------------- ink thrown from the left edge
def ink(seed):
    n = 256
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    F = np.zeros((n, n), np.float32)
    T = np.ones((n, n), np.float32) * 9
    C = []
    for i in range(r.integers(9, 13)):
        a = r.normal(0, .40)
        L = r.uniform(110, 236) * np.exp(-abs(a) * .8)
        bend = r.normal(0, .16) + .10
        w0 = r.uniform(5, 12.5) * np.exp(-abs(a) * .8)
        m = int(L / 2.2)
        for k in range(m):
            t = k / m
            s = t * L
            th = a + bend * t * t * 1.6
            p = (12 + np.cos(th) * s, n / 2 + np.sin(th) * s)
            q = w0 * (.16 + .84 * sst(0, .20, t)) * (1 - t)**1.25 * (1 + .45 * np.sin(t * 17 + i)) + 1.1
            if t > .5 and np.sin(t * 40 + i * 2) > .55:
                continue
            C.append((*p, q, s / 232))
        C.append((12 + np.cos(a + bend * 1.6) * L, n / 2 + np.sin(a + bend * 1.6) * L, r.uniform(3, 7.5), L / 232))
    for i in range(34):
        a = r.normal(0, .55)
        s = r.uniform(60, 236)
        C.append((12 + np.cos(a) * s, n / 2 + np.sin(a) * s, r.uniform(1.1, 3.8), s / 232))
    for X, Y, q, t in C:
        g = np.exp(-((x - X)**2 + (y - Y)**2) / (q * q * 1.25))
        F += g
        near = g > .25
        T[near] = np.minimum(T[near], t)
    T = np.where(T > 5, np.hypot(x - 12, y - n / 2) / 232, T)
    T = cv2.blur(T, (5, 5))
    body = np.clip(F * .62, 0, 1)
    hgt = np.sqrt(np.clip(F, 0, 1.6))
    hgt = gf(hgt, 1.3)
    gy, gx = np.gradient(hgt)
    l = 1 / np.sqrt(1 + (gx**2 + gy**2) * 90)
    nx, ny = -gx * 9.5 * l, -gy * 9.5 * l
    wet = np.clip(nx * -.55 + ny * -.70 + l * .10, 0, 1)**2.2 * 1.6
    rim = np.clip(nx * .5 + ny * .6, 0, 1)**1.6
    e = np.minimum.reduce([x + 6, n - x, y, n - y])
    f = sst(0, 10, e)
    return np.clip(wet, 0, 1) * f, np.clip(T, 0, 1), body * f, np.clip(rim, 0, 1) * f

for i, (X, Y) in enumerate(((0, 0), (256, 0), (0, 256), (256, 256))):
    put(1024 + X, 512 + Y, *ink(60 + i))

# ---------------------------------------------------------------- sixteen small things
def small(i, line=None, when=None, body=None, more=None):
    put(1536 + (i % 4) * 128, 512 + (i // 4) * 128, line, when, body, more)

n = 128

def glyph(i, fn, sp=9):
    b, m = sd(n, n, fn, sp)
    small(i, m, np.zeros((n, n), np.float32), b, np.zeros((n, n), np.float32))

glyph(0, lambda c: at(c, 56, 94, 19, 0, 1, note, 0))
glyph(1, lambda c: at(c, 50, 94, 19, 0, 1, note, 1))
glyph(2, lambda c: at(c, 36, 92, 18, 0, 1, note, 2))
glyph(3, lambda c: at(c, 56, 94, 19, 0, 1, note, 3))
glyph(4, lambda c: at(c, 66, 76, 15.5, 0, 1, clef))

def sharp(c):
    c.set_line_width(5)
    for x in (52, 75):
        c.move_to(x, 24 + (75 - x) * .2)
        c.line_to(x, 104 - (x - 52) * .2)
        c.stroke()
    c.set_line_width(12)
    for yy in (52, 78):
        c.move_to(36, yy + 7)
        c.line_to(92, yy - 7)
        c.stroke()

glyph(5, sharp)

def flat(c):
    c.set_line_width(5)
    c.move_to(48, 18)
    c.line_to(48, 102)
    c.stroke()
    brush(c, [(48, 70), (66, 58), (80, 64), (78, 82), (48, 104)], [4, 8, 12, 8, 3], 40)

glyph(6, flat)

def fermata(c):
    brush(c, [(18, 86), (24, 52), (64, 30), (104, 52), (110, 86)], [2, 8, 17, 8, 2], 60)
    c.arc(64, 78, 9, 0, 7)
    c.fill()

glyph(7, fermata)
yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)

def solid(i, fn, shade, det=None, sp=6):
    b, m = sd(n, n, fn, sp)
    small(i, det if det is not None else np.zeros((n, n), np.float32), np.zeros((n, n), np.float32), b, shade)

def petal(c, k):
    if k == 0:
        c.move_to(64, 118)
        c.curve_to(20, 96, 8, 44, 34, 20)
        c.curve_to(46, 8, 58, 14, 64, 24)
        c.curve_to(72, 12, 86, 8, 96, 22)
        c.curve_to(120, 48, 106, 98, 64, 118)
        c.fill()
    else:
        c.move_to(30, 112)
        c.curve_to(2, 70, 30, 16, 84, 14)
        c.curve_to(112, 14, 122, 34, 112, 50)
        c.curve_to(98, 74, 84, 104, 30, 112)
        c.fill()

for k in (0, 1):
    ox, oy = ((64, 118), (30, 112))[k]
    d = np.hypot(xx - ox, yy - oy) / 105
    a = np.arctan2(yy - oy, xx - ox)
    ve = sst(.80, 1., np.sin(a * 26 + 3 * noise(n, n, 4, 4, 3, k))) * sst(.15, .4, d) * sst(1.05, .6, d)
    fold = np.sin(a * 3 + k) * .12
    sh = np.clip(.30 + .62 * d + fold + .12 * (noise(n, n, 8, 8, 3, 5 + k) - .5) - .16 * ve, 0, 1)
    solid(8 + k, lambda c, k=k: petal(c, k), sh, ve)

def leaf(c):
    at(c, 14, 104, 124, -.78, 1, rleaf, 1., .34)

b, m = sd(n, n, leaf, 6)
body = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7)))
small(
    10, np.clip(body - m, 0, 1), np.zeros((n, n), np.float32),
    cv2.resize(sdf(cv2.resize(body, (n * 3, n * 3)), 18).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA),
    np.clip(.45 + .35 * noise(n, n, 6, 6, 3, 4) + .2 * (1 - yy / n), 0, 1))

def feather(c):
    c.move_to(16, 116)
    c.curve_to(10, 70, 48, 18, 112, 12)
    c.curve_to(116, 54, 84, 96, 34, 104)
    c.line_to(20, 120)
    c.close_path()
    c.fill()
    c.set_operator(ca.OPERATOR_CLEAR)
    c.set_line_width(2.4)
    for x, y, a, l in ((92, 30, 2.5, 30), (52, 86, -.35, 34), (40, 58, .35, 20), (80, 74, 3.6, 24)):
        c.move_to(x, y)
        c.line_to(x + np.cos(a) * l, y + np.sin(a) * l)
        c.stroke()
    c.set_operator(ca.OPERATOR_OVER)

q = ((xx - 20) * .70 + (116 - yy) * .71)
s_ = ((xx - 20) * .71 - (116 - yy) * .70)
barb = .5 + .5 * np.sin((q - np.abs(s_) * 1.5) * 1.5)
rib = np.exp(-(s_ / 1.6)**2)
solid(
    11, feather, np.clip(.42 + .36 * barb * np.clip(np.abs(s_) / 14, .3, 1) + .12 * (s_ > 0), 0, 1), np.clip(rib, 0, 1))

def scrap(c):
    r = np.random.default_rng(2)
    P = [(14, 20), (40, 14), (70, 18), (112, 12), (116, 46), (110, 70), (117, 108), (84, 114), (58, 109), (16, 116),
         (20, 80), (12, 52)]
    Q = []
    for i in range(len(P)):
        a, b = np.array(P[i], float), np.array(P[(i + 1) % len(P)], float)
        [Q.append(a + (b - a) * t + r.normal(0, 1.5, 2)) for t in np.linspace(0, 1, 7)[:-1]]
    c.move_to(*Q[0])
    [c.line_to(*p) for p in Q]
    c.close_path()
    c.fill()

def music(c):
    r = np.random.default_rng(8)
    for Y in (34, 80):
        for i in range(5):
            c.set_line_width(1.25)
            c.move_to(20, Y + i * 6 - 1)
            c.line_to(110, Y + i * 6 - 1)
            c.stroke()
        at(c, 28, Y + 17, 5.4, 0, 1, clef)
        for x in (46, 60, 76, 92):
            p = r.integers(0, 8) * 3
            at(c, x, Y + p, 5.6, 0, 1, note, int(r.integers(0, 3)), p > 10)

solid(12, scrap, np.clip(.62 + .38 * noise(n, n, 5, 5, 4, 6), 0, 1), drawn(n, n, music, 3))

def gear(c):
    c.translate(64, 64)
    N = 14
    for i in range(N):
        a = i / N * 2 * pi
        c.save()
        c.rotate(a)
        c.move_to(40, -7.5)
        c.line_to(56, -4.6)
        c.line_to(56, 4.6)
        c.line_to(40, 7.5)
        c.close_path()
        c.fill()
        c.restore()
    c.set_line_width(12)
    c.arc(0, 0, 38, 0, 7)
    c.stroke()
    c.arc(0, 0, 11, 0, 7)
    c.fill()
    c.set_line_width(7)
    for i in range(5):
        a = i / 5 * 2 * pi + .3
        c.move_to(0, 0)
        c.line_to(np.cos(a) * 36, np.sin(a) * 36)
        c.stroke()
    c.set_operator(ca.OPERATOR_CLEAR)
    c.arc(0, 0, 4.5, 0, 7)
    c.fill()
    c.set_operator(ca.OPERATOR_OVER)

b, m = sd(n, n, gear, 5)
gy, gx = np.gradient(gf(m, 1.6))
small(13, np.clip((-gx - gy) * 5, 0, 1), np.zeros((n, n), np.float32), b, np.clip(.5 - (gx + gy) * 3., 0, 1))

def spring(c):
    t = np.linspace(0, 1, 260)
    a = t * 2 * pi * 4.6
    brush(c, np.stack([64 + (8 + t * 46) * np.cos(a), 64 + (8 + t * 46) * np.sin(a)], 1), [5, 5.5, 5, 4, 3])

b, m = sd(n, n, spring, 5)
gy, gx = np.gradient(gf(m, 1.2))
small(14, np.clip((-gx - gy) * 5, 0, 1), np.zeros((n, n), np.float32), b, np.clip(.5 - (gx + gy) * 3., 0, 1))
b, m = sd(n, n, lambda c: at(c, 64, 60, 58, 0, 1, moth), 5)
body = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9)))
small(
    15, np.clip(body - m, 0, 1), np.zeros((n, n), np.float32),
    cv2.resize(sdf(cv2.resize(body, (n * 3, n * 3)), 15).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA),
    np.clip(.35 + .5 * noise(n, n, 10, 10, 3, 2) + .25 * np.hypot(xx - 64, yy - 60) / 64, 0, 1))
out = np.clip(np.vstack(S) * 255, 0, 255).astype(np.uint8)
dst = GAME + '/tex/fx.webp'
from PIL import Image

Image.fromarray(out, 'L').convert('RGB').save(dst, quality=88, method=6)
import os

print(out.shape, os.path.getsize(dst) / 1e3, 'KB')
