# what every human figure here shares: its bones, how the skin follows them, and smooth subdivision
from sculpt import *
from makehuman import D

def bones(J):
    """a skeleton hung on the joints of a body: name -> (where, parent)"""
    B = {}

    def bone(n, p, par):
        B[n] = (np.asarray(p, float), par)

    bone('hips', (0, -.012, .93), None)
    bone('spine', (0, -.014, 1.04), 'hips')
    bone('chest', (0, -.014, 1.17), 'spine')
    bone('neck', J['neck'] + (0, -.006, -.02), 'chest')
    bone('head', J['head'] + (0, .012, -.045), 'neck')
    for s, S in (('l', 'L'), ('r', 'R')):
        bone('clav' + S, J[s + '-clavicle'], 'chest')
        bone('arm' + S, J[s + '-shoulder'], 'clav' + S)
        bone('fore' + S, J[s + '-elbow'], 'arm' + S)
        bone('hand' + S, J[s + '-hand'], 'fore' + S)
        fj = np.mean([J[f'{s}-finger-{k}-1'] for k in (2, 3, 4, 5)], 0)
        bone('fing' + S, fj, 'hand' + S)
        bone('thumb' + S, J[f'{s}-finger-1-2'], 'hand' + S)
        bone('fin2' + S, np.mean([J[f'{s}-finger-{k}-2'] for k in (2, 3, 4, 5)], 0), 'fing' + S)
        bone('thigh' + S, J[s + '-upper-leg'], 'hips')
        bone('shin' + S, J[s + '-knee'], 'thigh' + S)
        bone('foot' + S, J[s + '-ankle'], 'shin' + S)
        bone('toe' + S, J[s + '-foot-1'] + (0, 0, .012), 'foot' + S)
    return B

def redu(b):
    s = b[-1] if b[-2:] in ('.L', '.R') else ''
    n = b[:-2] if s else b
    for k, r in (('root', 'hips'), ('pelvis', 'hips'), ('spine05', 'hips'), ('spine04', 'spine'), ('spine03', 'spine'),
                 ('spine02', 'chest'), ('spine01', 'chest'), ('breast', 'chest')):
        if n == k:
            return r
    for k, r in (('clavicle', 'clav'), ('shoulder01', 'clav'), ('upperarm', 'arm'), ('lowerarm', 'fore'),
                 ('wrist', 'hand'), ('metacarpal', 'hand'), ('finger1', 'thumb'), ('upperleg', 'thigh'),
                 ('lowerleg', 'shin'), ('foot', 'foot'), ('toe', 'toe')):
        if n.startswith(k):
            return r + s
    if n.startswith('finger'):
        return ('fing' if n.endswith('-1') else 'fin2') + s
    if n.startswith('neck'):
        return 'neck'
    if n in ('jaw', 'special04', 'oris01', 'oris07') or n.startswith('tongue'):
        return 'jaw'
    return 'head'

def weights(n):
    """how much each bone moves each of n points: by the bones above, and by MakeHuman's own finer ones"""
    BW = {}
    RAW = {}
    for b, l in json.load(open(D + 'rigs/default_weights.mhw'))['weights'].items():
        a = BW.setdefault(redu(b), np.zeros(n))
        r = RAW.setdefault(b, np.zeros(n))
        for i, w in l:
            a[i] += w
            r[i] += w
    tot = sum(BW.values())
    for b in BW:
        BW[b] = BW[b] / np.maximum(tot, 1e-6)
    return BW, RAW

def cutter(W0, F0, body):
    def sub(mask):
        """part of the body as its own mesh: V,F,index into the body, and its texture corners"""
        I = [i for i in body if mask(F0[i])]
        f = [F0[i] for i in I]
        u = np.array(sorted({j for q in f for j in q}))
        mp = {j: n
              for n, j in enumerate(u)}
        return W0[u].copy(), [tuple(mp[j] for j in q) for q in f], u, I

    return sub

def catclark(V, F, A=(), n=1, crease=None):
    """smooth subdivision; extra per-point channels travel along"""
    for _ in range(n):
        V = np.asarray(V, float)
        nv = len(V)
        E = {}
        ef = []
        for fi, f in enumerate(F):
            for a, b in zip(f, f[1:] + f[:1]):
                k = (a, b) if a < b else (b, a)
                if k not in E:
                    E[k] = len(E)
                    ef.append([])
                ef[E[k]].append(fi)
        ek = np.array(list(E.keys()))
        fc = np.array([V[list(f)].mean(0) for f in F])
        two = np.array([len(x) == 2 for x in ef])
        mid = (V[ek[:, 0]] + V[ek[:, 1]]) / 2
        ep = mid.copy()
        i2 = np.nonzero(two)[0]
        q = np.array([ef[i] for i in i2]) if len(i2) else np.zeros((0, 2), int)
        ep[i2] = (mid[i2] * 2 + fc[q[:, 0]] + fc[q[:, 1]]) / 4 if len(i2) else ep[i2]
        fs = np.zeros((nv, 3))
        fnn = np.zeros(nv)
        ms = np.zeros((nv, 3))
        mn = np.zeros(nv)
        bs = np.zeros((nv, 3))
        bn = np.zeros(nv)
        for fi, f in enumerate(F):
            for a in f:
                fs[a] += fc[fi]
                fnn[a] += 1
        for k in (0, 1):
            np.add.at(ms, ek[:, k], mid)
            np.add.at(mn, ek[:, k], 1)
            np.add.at(bs, ek[~two][:, k], mid[~two])
            np.add.at(bn, ek[~two][:, k], 1)
        inn = bn == 0
        nn_ = np.maximum(fnn, 1)[:, None]
        vp = (fs / nn_ + 2 * ms / np.maximum(mn, 1)[:, None] + (nn_ - 3) * V) / nn_
        vp[~inn] = (V * 2 + bs / np.maximum(bn, 1)[:, None] * 2)[~inn] / 4
        nF = []
        o1 = nv
        o2 = nv + len(fc)
        for fi, f in enumerate(F):
            m = len(f)
            for k in range(m):
                a, b, c = f[k - 1], f[k], f[(k + 1) % m]
                nF.append((b, o2 + E[(b, c) if b < c else (c, b)], o1 + fi, o2 + E[(a, b) if a < b else (b, a)]))
        A = [np.concatenate([a, np.array([a[list(f)].mean(0) for f in F]), (a[ek[:, 0]] + a[ek[:, 1]]) / 2]) for a in A]
        V = np.concatenate([vp, fc, ep])
        F = nF
    return (V, F, *A)

G = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)

def mirror(V):
    return np.asarray(V) * np.array([-1., 1, 1])

def flipF(F):
    return [f[::-1] for f in F]
