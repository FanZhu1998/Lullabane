# shrink the mesh files: components apart, neighbours as differences, low bytes first, then deflate. js/load.js undoes it.
import json, base64, zlib, numpy as np, sys, os
from where import GAME, MADE

T = dict(
    uint16=np.uint16, int16=np.int16, uint8=np.uint8, int8=np.int8, float32=np.float32, float16=np.uint16,
    uint32=np.uint32)

def split(t):
    a = t.index('=') + 1
    b = t.index(';\n', a)
    c = t.index('"', b) + 1
    d = t.rindex('"')
    return t[:a], json.loads(t[a:b]), t[b + 2:c], t[c:d], t[d:]

def enc(a, st):
    w = a.dtype.itemsize
    U = {1: np.uint8, 2: np.uint16, 4: np.uint32}[w]
    S = {1: np.int8, 2: np.int16, 4: np.int32}[w]
    x = a.view(U).reshape(-1, st)
    d = np.empty_like(x)
    d[0] = x[0]
    d[1:] = x[1:] - x[:-1]
    s = d.view(S)
    z = ((s.astype(np.int64) << 1) ^ (s.astype(np.int64) >> (8 * w - 1))) & ((1 << 8 * w) - 1)
    return np.frombuffer(z.astype(U).T.copy().tobytes(), np.uint8).reshape(-1, w).T.tobytes()

for n in sys.argv[1:] or ['garden', 'house', 'choir']:
    head, m, mid, data, tail = split(open(f'{MADE}/{n}.js').read())
    assert 'z' not in m
    raw = base64.b64decode(data)
    out = bytearray(raw)
    m['z'] = {}
    for k, (o, c, t) in m['arrays'].items():
        a = np.frombuffer(raw, T[t], c, o)
        if t == 'float32' or not c:
            continue
        best = (len(zlib.compress(a.tobytes(), 6)), 0, None)
        for st in (1, 2, 3, 4, 6, 8):
            if c % st == 0:
                e = enc(a, st)
                z = len(zlib.compress(e, 6))
                best = min(best, (z, st, e), key=lambda q: q[0])
        if best[1]:
            m['z'][k] = best[1]
            out[o:o + a.nbytes] = best[2]
    c = zlib.compress(bytes(out), 9)
    m['size'] = len(raw)
    s = head + json.dumps(m, separators=(',', ':')) + ';\n' + mid + base64.b64encode(c).decode() + tail
    open(f'{GAME}/data/{n}.js', 'w').write(s)
    print(
        n,
        len(raw) // 1024, 'KB ->',
        len(c) // 1024, 'KB, file',
        os.path.getsize(f'{MADE}/{n}.js') // 1024, '->',
        len(s) // 1024)
