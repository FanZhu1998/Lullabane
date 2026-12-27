# normals, ambient occlusion, quantised binary export
import numpy as np, json, base64

def vnormals(V, F, weld=1e-5):
    T = []
    own = []
    for f in F:
        for k in range(1, len(f) - 1):
            T.append((f[0], f[k], f[k + 1]))
    T = np.array(T, np.int64)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b - a, c - a)
    key = np.round(V / weld).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    N = np.zeros((inv.max() + 1, 3))
    for k in range(3):
        np.add.at(N, inv[T[:, k]], n)
    N = N[inv]
    l = np.linalg.norm(N, axis=1)
    N /= np.maximum(l, 1e-12)[:, None]
    N[l < 1e-12] = (0, 0, 1)
    return N, T

def ao(V, N, T, Vq=None, Nq=None, rays=72, dist=.4, bias=.0015, two=None, seed=1, scene=None):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    sc = scene
    if sc is None:
        sc = rs.EmbreeScene()
        TriangleMesh(sc, V[T].astype(np.float32))
    Vq = V if Vq is None else Vq
    Nq = N if Nq is None else Nq
    n = len(Vq)
    r = np.random.default_rng(seed)
    occ = np.zeros(n)
    occb = np.zeros(n)
    up = np.where(np.abs(Nq[:, 2:3]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]]))
    tx = np.cross(up, Nq)
    tx /= np.linalg.norm(tx, axis=1)[:, None]
    ty = np.cross(Nq, tx)
    for side, acc in ((1, occ), (-1, occb)):
        if side == -1 and two is None:
            break
        for k in range(rays):
            u1 = (k + r.random(n)) / rays
            u2 = (k * .61803398875 + r.random(n) * .2) % 1
            rr = np.sqrt(u1)
            ph = 2 * np.pi * u2
            d = tx * (rr * np.cos(ph))[:, None] + ty * (rr * np.sin(ph))[:, None] + Nq * (np.sqrt(1 - u1))[:,
                                                                                                           None] * side
            o = Vq + Nq * side * bias
            h = sc.run(o.astype(np.float32), d.astype(np.float32), query='DISTANCE')
            acc += np.where(h < dist, 1 - np.minimum(1, h / dist)**1.5 * .6, 0)
    a = 1 - occ / rays
    if two is not None:
        b = 1 - occb / rays
        a = np.where(two, np.maximum(a, b), a)
    return a

def q16(x, lo, hi):
    return np.round((x - lo) / (hi - lo) * 65535).astype(np.uint16)

class Pack:
    """sequence of named typed arrays -> one base64 blob"""
    def __init__(s):
        s.b = bytearray()
        s.m = {}

    def add(s, k, a):
        while len(s.b) % 4:
            s.b.append(0)
        s.m[k] = [len(s.b), a.size, str(a.dtype)]
        s.b += a.tobytes()

    def js(s, var, meta, path):
        d = dict(meta)
        d['arrays'] = s.m
        open(path, 'w').write(
            f'export const {var}={json.dumps(d,separators=(",",":"))};\nexport const {var}_data="{base64.b64encode(bytes(s.b)).decode()}";\n'
        )
        return len(s.b)
