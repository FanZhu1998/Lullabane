# tools for painting surfaces: noise that tiles, cells, bevels, damask, scrolls
import numpy as np, cv2, cairocffi as cairo, math
from scipy.spatial import cKDTree

def fbm(n, beta=2., seed=0, lo=1, hi=None, aniso=(1., 1.)):
    """tileable spectral noise, 0 mean, unit std"""
    r = np.random.default_rng(seed)
    fx = np.fft.fftfreq(n) * n * aniso[0]
    fy = np.fft.fftfreq(n) * n * aniso[1]
    k = np.hypot(*np.meshgrid(fx, fy))
    k[0, 0] = 1
    a = k**(-beta / 2)
    a[k < lo] = 0
    if hi:
        a *= np.exp(-(k / hi)**2)
    a[0, 0] = 0
    x = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * a).real
    return (x / x.std()).astype(np.float32)

def norm01(x, p=.5):
    a, b = np.percentile(x, [p, 100 - p])
    return np.clip((x - a) / (b - a + 1e-9), 0, 1)

def cells(n, m, seed=0, jit=1., k=2, grid=False):
    """tileable worley: returns d1,d2,id"""
    r = np.random.default_rng(seed)
    if grid:
        g = (
            np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + .5 +
            jit * r.uniform(-.5, .5, (m * m, 2))) / m
    else:
        g = r.random((m, 2))
    P = np.concatenate([g + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:n, 0:n]
    q = np.stack([(x + .5) / n, (y + .5) / n], -1).reshape(-1, 2)
    d, i = cKDTree(P).query(q, k=k, workers=2)
    return (d[:, 0].reshape(n, n) * n).astype(np.float32), (d[:, 1].reshape(n, n) * n).astype(
        np.float32), (i[:, 0] % len(g)).reshape(n, n)

def blur(x, s):
    if s <= 0:
        return x
    k = int(s * 3) | 1
    p = k
    y = cv2.copyMakeBorder(x.astype(np.float32), p, p, p, p, cv2.BORDER_WRAP)
    y = cv2.GaussianBlur(y, (0, 0), s)
    return y[p:-p, p:-p]

def normal(h, s=1.):
    """height (px units) -> tangent normal, tileable; returns 0..1 rg (y up)"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * s
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * s
    l = 1 / np.sqrt(dx * dx + dy * dy + 1)
    return np.stack([-dx * l, dy * l], -1) * .5 + .5

def cav(h, s=6):
    return h - blur(h, s)

def canvas(n, m=None):
    s = cairo.ImageSurface(cairo.FORMAT_A8, n, m or n)
    c = cairo.Context(s)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    return s, c

def arr(s):
    s.flush()
    w, h, st = s.get_width(), s.get_height(), s.get_stride()
    return np.frombuffer(s.get_data(), np.uint8).reshape(h, st)[:, :w].astype(np.float32) / 255

def wrapdraw(n, fn, m=None):
    """draw with wraparound so motifs crossing an edge tile"""
    m = m or n
    s, c = canvas(n, m)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            c.save()
            c.translate(i * n, j * m)
            c.set_source_rgba(0, 0, 0, 1)
            fn(c)
            c.restore()
    return arr(s)

def bevel(mask, w):
    """rounded relief from a mask: 0 outside, rising to 1 over w px inside"""
    n = mask.shape[0]
    p = int(w * 2 + 4)
    q = cv2.copyMakeBorder((mask > .5).astype(np.uint8), p, p, p, p, cv2.BORDER_WRAP)
    d = cv2.distanceTransform(q, cv2.DIST_L2, 5)[p:-p, p:-p]
    t = np.clip(d / w, 0, 1)
    return np.sqrt(1 - (1 - t)**2) * np.maximum(mask, 0)

def mixc(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) == 2 else t
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t

def leaf(c, x, y, a, l, w, curl=.0):
    c.save()
    c.translate(x, y)
    c.rotate(a)
    c.move_to(0, 0)
    c.curve_to(l * .25, -w, l * .7, -w * .9, l, curl * l)
    c.curve_to(l * .75, w * .35 + curl * l * .6, l * .3, w, 0, 0)
    c.close_path()
    c.fill()
    c.restore()

def scroll(c, x, y, a, r, turns=1.35, w0=.30, w1=.05, d=1, steps=40):
    """tapered volute"""
    c.save()
    c.translate(x, y)
    c.rotate(a)
    c.scale(1, d)
    P = []
    for i in range(steps + 1):
        t = i / steps
        th = t * turns * 2 * np.pi
        q = r * (1 - t)**1.15
        P.append((q * np.cos(th) - r, q * np.sin(th), (w0 * (1 - t) + w1) * r * .5))
    L = []
    R = []
    for i, (px, py, w) in enumerate(P):
        a0 = P[max(0, i - 1)]
        b0 = P[min(steps, i + 1)]
        dx, dy = b0[0] - a0[0], b0[1] - a0[1]
        l = np.hypot(dx, dy) + 1e-6
        L.append((px - dy / l * w, py + dx / l * w))
        R.append((px + dy / l * w, py - dx / l * w))
    for i, p in enumerate(L + R[::-1]):
        (c.move_to if i == 0 else c.line_to)(*p)
    c.close_path()
    c.fill()
    q = P[-1]
    c.arc(q[0], q[1], r * .13, 0, 2 * np.pi)
    c.fill()
    c.restore()

def flower(c, x, y, r, k=5, a=0., inner=True):
    for i in range(k):
        leaf(c, x, y, a + i * 2 * np.pi / k, r, r * .42)

def damask(c, s):
    """one ogee motif centred at 0,0, about s wide and 1.5 s tall"""
    for d in (-1, 1):
        c.save()
        c.scale(d, 1)
        leaf(c, 0, .30 * s, -np.pi / 2 + .18, .62 * s, .15 * s, .05)
        leaf(c, .02 * s, .18 * s, -.95, .40 * s, .085 * s, -.10)
        leaf(c, .02 * s, .26 * s, -.45, .38 * s, .075 * s, -.12)
        leaf(c, .03 * s, .34 * s, .10, .30 * s, .06 * s, -.1)
        scroll(c, .40 * s, .02 * s, -.5, .13 * s, 1.3, .30, .06)
        scroll(c, .33 * s, .40 * s, .9, .11 * s, 1.3, .30, .06, -1)
        scroll(c, .17 * s, -.44 * s, -1.2, .085 * s, 1.2, .32, .07)
        leaf(c, .0, .36 * s, np.pi / 2 - .42, .30 * s, .06 * s, .1)
        leaf(c, .0, .40 * s, np.pi / 2 - .10, .36 * s, .05 * s, .0)
        c.restore()
    flower(c, 0, -.44 * s, .12 * s, 6, .26)
    c.arc(0, -.44 * s, .03 * s, 0, 7)
    c.fill()

def save(name, rgb):
    cv2.imwrite(name, np.clip(rgb[..., ::-1] * 255 + .5, 0, 255).astype(np.uint8))
