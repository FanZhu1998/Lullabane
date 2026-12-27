# three paper-theatre plates for the prologue
import cairocffi as cairo, numpy as np, cv2, math, os
from where import GAME, ART
from clockface import clock

S = 1400
OUT = GAME + '/img/'
SH = ART + '/plates/'
rng = np.random.default_rng(4)

def surf():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
    return s, cairo.Context(s)

def mask(draw):
    s, c = surf()
    c.set_source_rgba(1, 1, 1, 1)
    draw(c)
    s.flush()
    return np.ndarray((S, S, 4), np.uint8, s.get_data()).copy()[..., 3]

def blur(m, r):
    k = 4 if r > 12 else 1
    q = cv2.resize(m, (S // k, S // k), interpolation=cv2.INTER_AREA) if k > 1 else m
    q = cv2.GaussianBlur(q, (0, 0), r / k)
    return cv2.resize(q, (S, S), interpolation=cv2.INTER_LINEAR) if k > 1 else q

g = rng.normal(0, 1, (S, S)).astype(np.float32)
PAPER = cv2.GaussianBlur(g, (0, 0), 1.1) * .9 + cv2.GaussianBlur(g, (0, 0), 5) * 3.2
FIB = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), sigmaX=9, sigmaY=.8) * 2.0

def layer(img, m, col, light=(700, 500), rim=(.5, .6, .9), rs=2.2, sh=.7, shr=16, shd=(0, 10), tex=.02, fall=None):
    """lay a sheet of cut paper: soft shadow under it, a lit edge towards the light"""
    a = m.astype(np.float32) / 255.
    M = np.float32([[1, 0, shd[0]], [0, 1, shd[1]]])
    d = blur(cv2.warpAffine(a, M, (S, S)), shr)
    img *= (1 - sh * d * (1 - a))[..., None]
    c = np.array(col, np.float32)[None, None] * (1 + tex * (PAPER + FIB))[..., None]
    if fall is not None:
        c = c * fall[..., None]
    e = np.clip(a - np.roll(blur(m, rs).astype(np.float32) / 255., (0, 0), (0, 1)), 0, 1)
    gy, gx = np.gradient(blur(m, 1.6).astype(np.float32) / 255.)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dx, dy = light[0] - xx, light[1] - yy
    l = np.sqrt(dx * dx + dy * dy) + 1
    dirl = np.clip(-(gx * dx + gy * dy) / l * 9, 0, 1)
    c = c + (dirl * a * np.exp(-l / 900))[..., None] * np.array(rim, np.float32)
    img[:] = img * (1 - a[..., None]) + c * a[..., None]

def glow(img, cx, cy, r, col, k=1., p=2.):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    d = np.sqrt((xx - cx)**2 + (yy - cy)**2) / r
    img += np.exp(-d**p)[..., None] * np.array(col, np.float32) * k

def branch(c, x, y, a, l, w, d, q):
    if d == 0 or w < .5:
        return
    n = 5
    P = [(x, y)]
    for i in range(n):
        a += q.normal(0, .13)
        x += math.cos(a) * l / n
        y += math.sin(a) * l / n
        P.append((x, y))
    for i in range(n):
        c.set_line_width(w * (1 - .45 * i / n))
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(*P[i])
        c.line_to(*P[i + 1])
        c.stroke()
    for k in range(2 + (q.random() < .5)):
        s = (-1)**k
        branch(c, *P[q.integers(2, n + 1)], a + s * q.uniform(.25, .75), l * q.uniform(.6, .8), w * .55, d - 1, q)

def note(c, x, y, s, r=0, flag=True):
    c.save()
    c.translate(x, y)
    c.rotate(r)
    c.save()
    c.rotate(-.35)
    c.scale(1.35, 1)
    c.arc(0, 0, s * .33, 0, 7)
    c.restore()
    c.fill()
    c.rectangle(s * .33, -s * 1.5, s * .10, s * 1.5)
    c.fill()
    (
        c.move_to(s * .43, -s * 1.5), c.curve_to(s * .5, -s * 1.1, s * .95, -s * 1.0, s * .80, -s * .45),
        c.curve_to(s * .82, -s * .85, s * .6, -s * .95, s * .43, -s * 1.05), c.fill()) if flag else None
    c.restore()

def finish(img, name, vig=.75, cy=.46):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    d = np.sqrt(((xx - .5) * 1.05)**2 + ((yy - cy) * .95)**2)
    img *= (1 - vig * np.clip((d - .26) / .42, 0, 1)**1.4)[..., None]
    b = np.clip(img - .55, 0, 3)
    img += np.stack([blur(b[..., i], 26) for i in range(3)], -1) * .5
    img = 1 - np.exp(-np.clip(img, 0, 9) * 1.35)
    img = np.clip(img + rng.normal(0, .010, (S, S, 1)), 0, 1)**(1 / 1.12)
    cv2.imwrite(OUT + name + '.webp', (img[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 84])
    print(name,
          os.path.getsize(OUT + name + '.webp') // 1024, 'KB')

def paint(a, m, r=6, q=9.):
    """brush the render into gouache: every pixel takes the calmest of eight wedges around it"""
    n = 2 * r + 1
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    R = np.hypot(xx, yy)
    T = np.arctan2(yy, xx)
    g = np.exp(-(R / (r * .55))**2)
    b = a * m[..., None]
    l = b @ np.array([.3, .59, .11], np.float32)
    O = 0
    W = 0
    for i in range(8):
        d = np.abs((T - i * np.pi / 4 + np.pi) % (2 * np.pi) - np.pi)
        k = g * np.clip(1 - d / .62, 0, 1)**.7
        k[r, r] = k.max() * .6
        k /= k.sum()
        w = np.maximum(cv2.filter2D(m, -1, k), 0) + 1e-4
        mu = np.clip(cv2.filter2D(b, -1, k) / w[..., None], 0, 4)
        v = np.maximum(cv2.filter2D(l * l, -1, k) / w - (cv2.filter2D(l, -1, k) / w)**2, 0)
        s = 1 / (1 + (255 * np.sqrt(v) / 6)**q)
        O = O + mu * s[..., None]
        W = W + s
    return O / (W[..., None] + 1e-12)

def paste(img, path, x, y, h, k=1., tint=(1, 1, 1), flip=False, rot=0, gain=1., green=False, crop=None, thr=8, brush=0):
    a = cv2.imread(SH + path + '_a.png')[..., ::-1].astype(np.float32) / 255.
    m = cv2.imread(SH + path + '_m.png').astype(np.float32)
    m = np.clip(1 - (m[..., 1] - np.maximum(m[..., 0], m[..., 2])) / 90., 0, 1) if green else np.clip(
        m.max(2) / 255. * 1.15, 0, 1)
    if crop:
        x0, y0, x1, y1 = crop
        a = a[y0:y1, x0:x1]
        m = m[y0:y1, x0:x1]
    if flip:
        a, m = a[:, ::-1], m[:, ::-1]
    if brush:
        a = paint(a, m, brush)
    s = h / a.shape[0]
    M = cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), rot, s)
    M[:, 2] += (x - a.shape[1] / 2, y - a.shape[0] / 2)
    A = cv2.warpAffine(a, M, (S, S), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    B = cv2.warpAffine(m, M, (S, S), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    return A**1.6 * gain * np.array(tint, np.float32), B

# ------------------------------------------------------------------ I. the house that stopped its clocks
def one():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    img = np.zeros((S, S, 3), np.float32)
    img += np.array([.020, .030, .066])[None, None] * (1.25 - yy / S * .6)[..., None]
    MX, MY, R = 720, 455, 330
    glow(img, MX, MY, 620, (.10, .16, .34), 1., 1.6)
    glow(img, MX, MY, 390, (.16, .23, .42), 1., 2.6)
    t = (clock()[0].clip(0, 1).astype(np.float32) * 255 + .5).astype(np.uint8).astype(np.float32) / 255.
    t = cv2.resize(t, (2 * R, 2 * R), interpolation=cv2.INTER_CUBIC)
    q = np.mgrid[-R:R, -R:R].astype(np.float32)
    rr = np.hypot(q[0], q[1]) / R
    m = np.clip((1 - rr) * 60, 0, 1)
    lum = t.mean(2)
    disc = np.stack([lum * .80, lum * .88, lum * 1.06], -1) * (.92 - .30 * rr**3)[..., None]
    x0, y0 = MX - R, MY - R
    img[y0:y0 + 2 * R,
        x0:x0 + 2 * R] = img[y0:y0 + 2 * R, x0:x0 + 2 * R] * (1 - m[..., None]) + disc * 1.05 * m[..., None]

    def hands(c):
        for a, l, w in ((-1.02, .50, 17), (.62, .78, 11)):
            c.save()
            c.translate(MX, MY)
            c.rotate(a)
            c.move_to(-w * .5, 30)
            c.line_to(-w * .35, -l * R * .55)
            c.curve_to(-w * 1.5, -l * R * .66, -w * 1.2, -l * R * .76, 0, -l * R)
            c.curve_to(w * 1.2, -l * R * .76, w * 1.5, -l * R * .66, w * .35, -l * R * .55)
            c.line_to(w * .5, 30)
            c.close_path()
            c.fill()
            c.restore()
        c.arc(MX, MY, 15, 0, 7)
        c.fill()

    layer(img, mask(hands), (.03, .035, .06), (MX, MY), (.2, .25, .4), sh=.5, shr=7, shd=(3, 6))

    def clouds(c, sd, y, h):
        q = np.random.default_rng(sd)
        x = -80
        while x < S + 100:
            r = q.uniform(.5, 1.1) * h
            c.save()
            c.translate(x, y + q.uniform(-.2, .2) * h)
            c.scale(2.2, 1)
            c.arc(0, 0, r * .55, 0, 7)
            c.restore()
            c.fill()
            x += r * 1.1
        c.rectangle(0, y, S, h * .30)
        c.fill()

    m = blur(mask(lambda c: clouds(c, 3, 640, 60)), 9)
    layer(img, m, (.085, .115, .20), (MX, MY), (.35, .45, .7), sh=.2)

    def hills(c, sd, y, a):
        q = np.random.default_rng(sd)
        p = q.uniform(0, 6, 4)
        c.move_to(0, S)
        [
            c.line_to(
                x, y + a * (math.sin(x / 210 + p[0]) + .5 * math.sin(x / 97 + p[1]) + .2 * math.sin(x / 41 + p[2])))
            for x in range(0, S + 10, 10)
        ]
        c.line_to(S, S)
        c.fill()

    layer(img, mask(lambda c: hills(c, 1, 900, 26)), (.052, .075, .135), (MX, MY), (.3, .4, .65), sh=.35)

    # the house of Marrow
    def house(c):
        def gable(x, w, y0, y1, p, dorm=0):
            c.move_to(x - w / 2, y0)
            c.line_to(x - w / 2, y1)
            c.line_to(x - w * .62, y1 + 6)
            c.line_to(x, y1 - p)
            c.line_to(x + w * .62, y1 + 6)
            c.line_to(x + w / 2, y1)
            c.line_to(x + w / 2, y0)
            c.close_path()
            c.fill()
            c.rectangle(x - 2.5, y1 - p - 46, 5, 50)
            c.fill()
            c.arc(x, y1 - p - 30, 7, 0, 7)
            c.fill()

        def chim(x, y0, h, w=22):
            c.rectangle(x - w / 2, y0 - h, w, h)
            c.rectangle(x - w * .72, y0 - h - 9, w * 1.44, 11)
            c.fill()
            [c.rectangle(x + k * w * .32 - 3.5, y0 - h - 26, 7, 18) for k in (-1, 0, 1)]
            c.fill()

        c.save()
        c.translate(690, 1010)
        c.scale(1.12, 1.12)
        c.rotate(-.012)
        gable(-150, 150, 0, -300, 120)
        gable(150, 170, 0, -330, 130)
        gable(0, 190, 0, -450, 190)
        gable(-55, 70, 0, -520, 120)
        gable(228, 74, 0, -236, 92)
        gable(-232, 78, 0, -214, 88)
        c.save()
        c.translate(96, -420)
        c.rotate(.045)
        c.rectangle(-32, -190, 64, 260)
        c.fill()
        c.move_to(-46, -186)
        c.line_to(0, -345)
        c.line_to(46, -186)
        c.close_path()
        c.fill()
        c.rectangle(-2, -392, 4, 50)
        c.fill()
        c.restore()
        chim(-190, -300, 86)
        chim(196, -370, 92)
        chim(-92, -410, 70, 18)
        chim(56, -520, 60, 18)
        for x in (-300, 300):
            c.rectangle(x - 60, -118, 120, 120)
            c.fill()
            [c.rectangle(x - 60 + k * 26, -134, 14, 18) for k in range(5)]
            c.fill()
        c.restore()

    H = mask(house)
    fall = np.clip(1.15 - (yy - 430) / 900, .35, 1.2)
    layer(img, H, (.022, .028, .050), (MX, MY), (.42, .54, .86), 2.4, .55, 22, (0, 14), fall=fall)

    def win(c, lit):
        c.save()
        c.translate(690, 1010)
        c.scale(1.12, 1.12)
        c.rotate(-.012)
        L = [(-150, -232, 30, 56), (-150, -120, 30, 56), (150, -250, 34, 60), (150, -128, 34, 60), (0, -250, 34, 66),
             (0, -120, 34, 66), (-55, -436, 22, 44), (228, -168, 20, 40), (-232, -150, 20, 40), (-44, -250, 22, 56),
             (44, -250, 22, 56), (-300, -70, 26, 38), (300, -70, 26, 38)]
        W = [(0, -372, 40, 78)] if lit else L
        for x, y, w, h in W:
            c.move_to(x - w / 2, y + h / 2)
            c.line_to(x - w / 2, y - h * .12)
            c.curve_to(x - w / 2, y - h * .42, x - w * .12, y - h * .56, x, y - h * .68)
            c.curve_to(x + w * .12, y - h * .56, x + w / 2, y - h * .42, x + w / 2, y - h * .12)
            c.line_to(x + w / 2, y + h / 2)
            c.close_path()
            c.fill()
        c.restore()

    layer(img, mask(lambda c: win(c, False)), (.050, .066, .115), (MX, MY), (.1, .1, .2), sh=0)
    wl = mask(lambda c: win(c, True))
    a = wl.astype(np.float32) / 255
    img[:] = img * (1 - a[..., None]) + np.array([1.5, .86, .32]) * a[..., None]
    img += blur(wl, 26)[..., None].astype(np.float32) / 255 * np.array([1.0, .50, .16]) * .9
    img += blur(wl, 80)[..., None].astype(np.float32) / 255 * np.array([.9, .42, .14]) * 1.4

    def wren(c):  # a small girl at the only lit window
        c.save()
        c.translate(690, 1010)
        c.scale(1.12, 1.12)
        c.rotate(-.012)
        c.translate(1, -340)
        c.arc(0, -16, 9.5, 0, 7)
        c.fill()
        c.move_to(-9, -20)
        c.curve_to(-13, -6, -13, 4, -11, 10)
        c.line_to(11, 10)
        c.curve_to(13, 4, 13, -6, 9, -20)
        c.fill()
        c.move_to(-16, 8)
        c.curve_to(-12, -6, 12, -6, 16, 8)
        c.fill()
        c.move_to(-2, -26)
        c.line_to(-10, -32)
        c.line_to(-9, -22)
        c.close_path()
        c.move_to(2, -26)
        c.line_to(10, -32)
        c.line_to(9, -22)
        c.close_path()
        c.fill()
        c.rectangle(-20, -14, 40, 2.6)
        c.rectangle(-1.3, -60, 2.6, 70)
        c.set_line_width(2.6)
        c.fill()
        c.restore()

    a = mask(wren).astype(np.float32)[..., None] / 255
    img[:] = img * (1 - a) + np.array([.05, .025, .03]) * a

    def snow(c):
        c.move_to(0, S)
        [c.line_to(x, 1016 + 20 * math.sin(x / 230 + 1) + 8 * math.sin(x / 83)) for x in range(0, S + 10, 10)]
        c.line_to(S, S)
        c.fill()

    layer(
        img, mask(snow), (.14, .19, .31), (MX, MY), (.35, .42, .6), sh=.4,
        fall=np.clip(1.25 - (yy - 1000) / 330, .12, 1.2))
    q = np.random.default_rng(12)
    m = mask(
        lambda c: [branch(c, 60 + k * 50, 1240, -1.25 + .1 * k, 330, 30, 7, q) for k in (0, )] + [
            branch(c, 1330, 1260, -1.95, 350, 32, 7, q),
            branch(c, 1210, 1130, -1.75, 190, 15, 6, q),
            branch(c, 196, 1110, -1.35, 190, 15, 6, q)
        ])
    layer(img, m, (.012, .015, .028), (MX, MY), (.30, .38, .60), 1.8, .5, 14, (0, 8))

    def gate(c):
        for x in list(range(0, 560, 34)) + list(range(850, 1420, 34)):
            h = 150 + 14 * math.sin(x * .7)
            c.rectangle(x - 3, 1290 - h, 6, h + 110)
            c.fill()
            c.move_to(x - 8, 1290 - h + 4)
            c.line_to(x, 1290 - h - 26)
            c.line_to(x + 8, 1290 - h + 4)
            c.close_path()
            c.fill()
        for y in (1172, 1262):
            c.rectangle(0, y, 556, 7)
            c.rectangle(848, y, S, 7)
            c.fill()
        for x in (566, 838):
            c.rectangle(x - 24, 1080, 48, 330)
            c.rectangle(x - 32, 1070, 64, 16)
            c.fill()
            c.arc(x, 1048, 22, 0, 7)
            c.fill()

    layer(img, mask(gate), (.010, .012, .022), (MX, MY), (.30, .38, .6), 1.8, .6, 18, (0, 10))
    f = np.zeros((S, S), np.uint8)
    [
        cv2.circle(
            f, (int(rng.uniform(0, S) * 16), int(rng.uniform(0, S) * 16)), int(rng.uniform(1.0, 3.6) * 16),
            int(rng.uniform(90, 255)), -1, cv2.LINE_AA, 4) for _ in range(620)
    ]
    img += (cv2.GaussianBlur(f, (0, 0), 1.0).astype(np.float32) / 255.)[..., None] * np.array([.42, .50, .66])
    f = np.zeros((S, S), np.uint8)
    [
        cv2.circle(
            f, (int(rng.uniform(0, S)), int(rng.uniform(0, S))), int(rng.uniform(5, 11)), int(rng.uniform(60, 140)), -1,
            cv2.LINE_AA) for _ in range(34)
    ]
    img += (cv2.GaussianBlur(f, (0, 0), 4.).astype(np.float32) / 255.)[..., None] * np.array([.30, .36, .5])
    finish(img, 'plate1')

# ------------------------------------------------------------------ II. the box
def two():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    img = np.zeros((S, S, 3), np.float32)
    img += np.array([.016, .018, .040])[None, None]
    BX, BY = 430, 905

    def wallp(c):
        for i in range(-1, 9):
            for j in range(-1, 9):
                x = i * 190 + (95 if j % 2 else 0)
                y = j * 170
                c.save()
                c.translate(x, y)
                [(
                    c.move_to(0, -52), c.curve_to(s * 34, -30, s * 40, 4, 0,
                                                  34), c.curve_to(s * 16, 2, s * 14, -22, 0, -52), c.move_to(0, 40),
                    c.curve_to(s * 54, 30, s * 66, -8, s * 44, -26), c.curve_to(s * 52, 2, s * 34, 22, 0, 40))
                 for s in (-1, 1)]
                c.fill()
                c.restore()

    layer(img, mask(wallp), (.024, .026, .054), (BX, BY), (.02, .02, .03), sh=0)
    # window, night and snow behind
    WX, WY = 250, 330

    def w(c, o=0):
        c.move_to(WX - 120 - o, WY + 250 + o)
        c.line_to(WX - 120 - o, WY - 60)
        c.curve_to(WX - 120 - o, WY - 190, WX - 50, WY - 250, WX, WY - 290 - o)
        c.curve_to(WX + 50, WY - 250, WX + 120 + o, WY - 190, WX + 120 + o, WY - 60)
        c.line_to(WX + 120 + o, WY + 250 + o)
        c.close_path()
        c.fill()

    layer(img, mask(lambda c: w(c, 20)), (.030, .026, .042), (WX, WY), (.12, .15, .24), sh=.5)
    layer(img, mask(w), (.085, .125, .235), (WX, WY), (.1, .1, .2), sh=0, fall=np.clip(1.4 - (yy - 60) / 620, .3, 1.4))
    f = np.zeros((S, S), np.uint8)
    [
        cv2.circle(
            f, (int(rng.uniform(WX - 115, WX + 115)), int(rng.uniform(WY - 230, WY + 245))), int(rng.integers(1, 4)),
            255, -1, cv2.LINE_AA) for _ in range(70)
    ]
    img += (f.astype(np.float32) / 255.)[..., None] * np.array([.26, .31, .42
                                                                ]) * (mask(w).astype(np.float32) / 255)[..., None]

    def bars(c):
        c.rectangle(WX - 4, WY - 290, 8, 545)
        c.rectangle(WX - 120, WY - 70, 240, 7)
        c.rectangle(WX - 120, WY + 95, 240, 7)
        c.fill()

    layer(img, mask(bars), (.020, .018, .030), (WX, WY), (.1, .12, .2), sh=.3, shr=5, shd=(2, 4))
    glow(img, BX, BY - 80, 560, (.42, .20, .065), .95, 1.35)
    glow(img, BX, BY - 60, 240, (.9, .46, .15), .55, 1.8)
    # table
    layer(
        img, mask(lambda c: (c.move_to(0, 1075), c.line_to(S, 1040), c.line_to(S, S), c.line_to(0, S), c.fill())),
        (.060, .026, .020), (BX, BY), (.5, .25, .08), sh=.3, fall=np.exp(-np.hypot(
            (xx - BX) * .75, yy - 1070) / 330) * 2.6 + .10)
    # her
    A, M = paste(img, 'bust', 985, 706, 1420, gain=1.45, tint=(1, .94, .90), brush=4)
    sh = blur((M * 255).astype(np.uint8), 24).astype(np.float32) / 255
    img *= (1 - .55 * sh * (1 - M))[..., None]
    lf = np.exp(-np.hypot(xx - BX, yy - BY) / 620)
    A = A * (.42 + 1.35 * lf)[..., None]
    img[:] = img * (1 - M[..., None]) + A * M[..., None]
    # the box
    A, M = paste(img, 'box', BX, BY, 620, gain=1.5, green=True, brush=4)
    sh = blur((M * 255).astype(np.uint8), 22).astype(np.float32) / 255
    img *= (1 - .6 * np.roll(sh, 16, 0) * (1 - M))[..., None]
    img[:] = img * (1 - M[..., None]) + A * M[..., None]
    glow(img, BX - 10, BY - 20, 150, (1.0, .58, .20), .40, 1.7)
    # the tune that rises out of it, five lines and no last note
    s_, c = surf()
    t = np.linspace(0, 1, 260)
    px = BX + 40 + 330 * np.sin(t * 4.1 + .1) * t**.7 * (1 - .18 * t) + 120 * t
    py = BY - 90 - 860 * t**.92 + 44 * np.sin(t * 7)
    for k in range(5):
        o = (k - 2) * (9 + 13 * t)
        nx = -np.gradient(py)
        ny = np.gradient(px)
        l = np.hypot(nx, ny)
        X = px + nx / l * o
        Y = py + ny / l * o
        e = int(260 * (.88 + .05 * math.sin(k * 2.3)))
        for i in range(e - 1):
            a = min(1, t[i] * 9) * (1 - max(0, (t[i] - .70) / .30)**1.5)
            c.set_source_rgba(1, 1, 1, a)
            c.set_line_width(2.4)
            c.move_to(X[i], Y[i])
            c.line_to(X[i + 1], Y[i + 1])
            c.stroke()
    c.set_source_rgba(1, 1, 1, 1)
    [
        note(c, px[i] + (-1)**j * 8, py[i] + 8 * (j % 3 - 1), 20 + 10 * t[i], .1 * math.sin(j))
        for j, i in enumerate(range(34, 205, 24))
    ]
    s_.flush()
    L = np.ndarray((S, S, 4), np.uint8, s_.get_data()).copy()[..., 3]
    img += (L.astype(np.float32) / 255)[..., None] * np.array([1.25, .84, .36])
    img += (blur(L, 9).astype(np.float32) / 255)[..., None] * np.array([1.0, .55, .18]) * .9
    # the tooth
    TX, TY = 706, 1000
    m = mask(
        lambda c: (
            c.save(), c.translate(TX, TY), c.rotate(.62), c.move_to(0, -86), c.curve_to(7, -40, 10, 0, 11, 44),
            c.line_to(6, 36), c.line_to(3, 50), c.line_to(-2, 38), c.line_to(-6, 54), c.line_to(-11, 42),
            c.curve_to(-10, 0, -7, -40, 0, -86), c.fill(), c.restore()))
    a = m.astype(np.float32)[..., None] / 255
    img[:] = img * (1 - a) + np.array([.75, .90, 1.35]) * a
    img += (blur(m, 14).astype(np.float32) / 255)[..., None] * np.array([.35, .52, 1.0]) * 1.5
    img += (blur(m, 46).astype(np.float32) / 255)[..., None] * np.array([.22, .36, .9]) * 2.2
    finish(img, 'plate2', .62, .52)

# ------------------------------------------------------------------ III. downward
def three():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    img = np.zeros((S, S, 3), np.float32)
    img += np.array([.008, .010, .024])[None, None]
    CX, CY = 700, 700
    glow(img, CX, CY, 300, (1.3, .80, .32), .9, 1.25)
    # a stair of keys, wound down a well
    N = 36
    turns = 5.2
    b = .235
    r0 = 1180.
    s_, c = surf()
    tot = int(N * turns)

    def P(th, k):
        r = r0 * math.exp(-b * th / 1.0 * .62) * k
        a = th - .9
        return CX + math.cos(a) * r, CY + math.sin(a) * r * .96

    dth = 2 * math.pi / N
    K = math.exp(-b * 2 * math.pi * .62)
    for i in range(tot):
        th = i * dth
        u = i / tot
        d = math.exp(-b * th * .62)
        lit = .10 + .95 * (1 - d)**1.8
        blk = (i % 7) in (1, 3, 4 + 1 - 0, 6) and i % 7 != 5
        p = [P(th, 1), P(th + dth * .94, 1), P(th + dth * .94, K * 1.05), P(th, K * 1.05)]
        g_ = cairo.LinearGradient(*P(th, 1), *P(th, K))
        w = np.array([.80, .80, .86]) * (1 - lit * .35) + np.array([1., .78, .46]) * lit * .55
        g_.add_color_stop_rgba(0, *(w * lit * .42), 1)
        g_.add_color_stop_rgba(1, *(w * lit * 1.0), 1)
        c.set_source(g_)
        c.move_to(*p[0])
        [c.line_to(*q) for q in p[1:]]
        c.close_path()
        c.fill()
        dr = [
            p[3], p[2], (lambda q: (CX + (q[0] - CX) * (1 - .055), CY + (q[1] - CY) * (1 - .055)))(p[2]),
            (lambda q: (CX + (q[0] - CX) * (1 - .055), CY + (q[1] - CY) * (1 - .055)))(p[3])
        ]
        c.set_source_rgba(*(w * lit * .30), 1)
        c.move_to(*dr[0])
        [c.line_to(*q) for q in dr[1:]]
        c.close_path()
        c.fill()
    for i in range(tot):
        th = i * dth
        d = math.exp(-b * th * .62)
        lit = .10 + .95 * (1 - d)**1.8
        if i % 7 in (0, 1, 3, 4, 5):
            a0, a1 = th + dth * .70, th + dth * 1.24
            p = [P(a0, .995), P(a1, .995), P(a1, K + (1 - K) * .36),
                 P(a0, K + (1 - K) * .36)]
            g_ = cairo.LinearGradient(*P(th, 1), *P(th, K))
            g_.add_color_stop_rgba(0, .006, .007, .014, 1)
            g_.add_color_stop_rgba(1, .05 * lit + .01, .034 * lit + .01, .03 * lit + .015, 1)
            c.set_source(g_)
            c.move_to(*p[0])
            [c.line_to(*q) for q in p[1:]]
            c.close_path()
            c.fill()
            c.set_source_rgba(1. * lit, .72 * lit, .40 * lit, .55)
            c.set_line_width(max(.8, 3.4 * d))
            c.move_to(*p[2])
            c.line_to(*p[3])
            c.stroke()
    s_.flush()
    k = np.ndarray((S, S, 4), np.uint8, s_.get_data()).copy()
    a = k[..., 3:].astype(np.float32) / 255
    kc = k[..., 2::-1].astype(np.float32) / 255
    r = np.hypot(xx - CX, yy - CY)
    img[:] = img * (1 - a) + kc * a * (1 + .03 * (PAPER + FIB))[..., None] * np.clip(r / 52 - .35, 0, 1)[..., None]
    glow(img, CX, CY, 120, (2.2, 1.5, .7), 1.0, 1.5)
    glow(img, CX, CY, 420, (.55, .28, .09), .55, 1.3)
    # pages, notes and moths falling with her
    s_, c = surf()
    q = np.random.default_rng(9)
    for i in range(26):
        a = q.uniform(0, 6.28)
        rr = q.uniform(230, 640)
        x, y = CX + math.cos(a) * rr, CY + math.sin(a) * rr
        s = q.uniform(20, 46) * rr / 420
        c.save()
        c.translate(x, y)
        c.rotate(q.uniform(0, 6))
        c.transform(cairo.Matrix(1, q.uniform(-.4, .4), q.uniform(-.5, .5), q.uniform(.4, 1), 0, 0))
        b_ = q.uniform(.35, .85)
        c.set_source_rgba(b_ * .95, b_ * .86, b_ * .70, 1)
        c.rectangle(-s * .7, -s, s * 1.4, s * 2)
        c.fill()
        c.set_source_rgba(.08, .06, .07, .9)
        c.set_line_width(max(.7, s * .035))
        [(c.move_to(-s * .55, y_ * s + l * s * .07), c.line_to(s * .55, y_ * s + l * s * .07), c.stroke())
         for y_ in (-.72, -.2, .32) for l in range(5)]
        [(c.arc(q.uniform(-.5, .5) * s, (y_ + q.uniform(0, .28)) * s, s * .05, 0, 7), c.fill())
         for y_ in (-.72, -.2, .32) for _ in range(5)]
        c.restore()
    s_.flush()
    k = np.ndarray((S, S, 4), np.uint8, s_.get_data()).copy()
    a = k[..., 3:].astype(np.float32) / 255
    sh = blur(k[..., 3], 10).astype(np.float32) / 255
    img *= (1 - .45 * np.roll(sh, 8, 0))[..., None]
    img[:] = img * (1 - a) + k[..., 2::-1].astype(np.float32) / 255 * a * .8
    A, M = paste(img, 'fall', 716, 640, 1210, gain=1.7, tint=(1, .96, .92), rot=-9, brush=4)
    sh = blur((M * 255).astype(np.uint8), 26).astype(np.float32) / 255
    img *= (1 - .75 * sh * (1 - M))[..., None]
    rim = np.clip(M - cv2.erode(M, np.ones((3, 3), np.uint8), iterations=2), 0, 1)
    img[:] = img * (1 - M[..., None]) + (A * 1.05 + rim[..., None] * np.array([.95, .55, .22]) * .55) * M[..., None]
    n = mask(
        lambda c: [
            note(c, CX + math.cos(a) * rr, CY + math.sin(a) * rr, q.uniform(16, 34), q.uniform(-.6, .6))
            for a, rr in zip(q.uniform(0, 6.28, 22), q.uniform(180, 600, 22))
        ])
    img += (n.astype(np.float32) / 255)[..., None] * np.array([1.2, .80, .34]) * .8
    img += (blur(n, 8).astype(np.float32) / 255)[..., None] * np.array([1., .55, .18]) * .8
    finish(img, 'plate3', .66, .5)

if __name__ == '__main__':
    start = rng.bit_generator.state
    one()
    rng.bit_generator.state = start
    two()
    three()  # the second starts with the same grain as the first
