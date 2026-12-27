# four pictures to a place, two tiles across: colour; slope across; slope along; roughness, height and metal-with-shade. The finest grain is left to fine.webp, which all places share
import numpy as np, cv2, sys, os
from where import GAME, MADE

LAY = dict(
    garden=[
        'wall', 'cobble', 'flag', 'marble', 'iron', 'bark', 'petal', 'leaf', 'rock', 'slate', 'wax', 'glass', 'fence',
        'tracery'
    ], house=[
        'parquet', 'paper', 'paperg', 'panel', 'brass', 'check', 'velvet', 'rug', 'porcelain', 'books', 'glass',
        'clock', 'marble', 'iron', 'wax', 'veil', 'rock', 'sheet', 'pewter'
    ], choir=[
        'flag', 'wall', 'marble', 'iron', 'brass', 'pewter', 'glass', 'rosewin', 'tracery', 'silk', 'wax', 'panel',
        'rock', 'slate', 'leaf', 'sheet'
    ])
CRISP = {
    'glass', 'panel', 'clock', 'tracery', 'fence', 'rosewin', 'sheet', 'books', 'paper', 'paperg', 'check', 'grass',
    'veil', 'silk'
}

def soft(a, s):
    p = 8
    b = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_WRAP)
    return cv2.GaussianBlur(b, (0, 0), s)[p:-p, p:-p]

def pack(name, q=(78, 58, 60)):
    L = LAY[name]
    D = [(k, np.load(f'{MADE}/surfaces/{k}.npz')) for k in L]
    n = len(L)
    W = 768
    H = (n + 1) // 2 * W

    def sheet(f):
        o = np.zeros((H, W * 2, 3), np.uint8)
        for i, (k, d) in enumerate(D):
            r, c = divmod(i, 2)
            a = f(k, d)
            o[r * W:r * W + W, c * W:c * W + W] = a if a.ndim == 3 else a[..., None]
        return o

    s = 0
    sg = lambda k: .45 if k in CRISP else 1.0
    for sf, im, ql in ((f'{name}_col', sheet(lambda k, d: d['c'][..., ::-1]),
                        q[0]), (f'{name}_nx', sheet(lambda k, d: soft(d['n'][..., 0], sg(k))),
                                q[1]), (f'{name}_ny', sheet(lambda k, d: soft(d['n'][..., 1], sg(k))), q[1]),
                       (f'{name}_srf',
                        sheet(lambda k, d: soft(np.dstack([d['x'], d['h'], d['r']]), .4 if k in CRISP else .8)), q[2])):
        p = f'{GAME}/tex/{sf}.webp'
        cv2.imwrite(p, im, [cv2.IMWRITE_WEBP_QUALITY, ql])
        z = os.path.getsize(p) // 1024
        s += z
        print(sf, im.shape, z, 'KB')
    print(name, s, 'KB')

def fine():
    """four grains, four greys each (slope across, slope along, roughness, tone), at 256: one row to a grain"""
    W = 256
    o = np.zeros((W * 4, W * 4, 3), np.uint8)
    for r, k in enumerate(('fstone', 'fwood', 'fmetal', 'fcloth')):
        d = np.load(f'{MADE}/surfaces/{k}.npz')
        for c, a in enumerate((d['n'][..., 0], d['n'][..., 1], d['r'], d['x'])):
            o[r * W:r * W + W, c * W:c * W + W] = tile(a)[..., None]
    cv2.imwrite(GAME + '/tex/fine.webp', o, [cv2.IMWRITE_WEBP_QUALITY, 66])
    print('fine',
          os.path.getsize(GAME + '/tex/fine.webp') // 1024, 'KB')

def tile(a):
    """a 256 tile cut from the middle of a 768 one, its edges blended so that it joins up"""
    W = 256
    b = 30
    a = a.astype(np.float32)
    t = a[200:200 + W + b, 200:200 + W + b].copy()
    u = np.linspace(0, 1, b)[None, :]
    w0 = np.sqrt(1 - u)
    w1 = np.sqrt(u)
    m = 127.5
    t[:, :b] = (t[:, :b] - m) * w1 + (t[:, W:W + b] - m) * w0 + m
    t = t[:, :W]
    t[:b] = (t[:b] - m) * w1.T + (t[W:W + b] - m) * w0.T + m
    return np.clip(t[:W] + .5, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    fine()
    for n in sys.argv[1:] or LAY:
        pack(n)
