# the heroine's body: shape, bones and how skin follows them
from skeleton import *
from shape import heroine_base
from face import Face, YZ

W0, F0, FG, VT, FT, J = heroine_base(1.0, 0, {})
FC = Face(W0, F0, FG, VT, FT, J)
_Y = FC.build()
W0 = W0.copy()
W0[FC.ids] = FC.out(_Y)[FC.ids]
for _s, _k in (('l', 1), ('r', -1)):
    J[_s + '-eye'] = np.array([_k * FC.EX, -FC.BY, FC.EZ]) / 1000 + (0, 0, YZ)
J['head'] = np.array([0, -.046, YZ - .031])
J['jaw'] = np.array([0, -.1222, YZ - .0795])
body = [i for i in range(len(F0)) if FG[i] == 'body']
Z = W0[:, 2]
B = bones(J)
BW, RAW = weights(len(W0))

def bone(n, p, par):
    B[n] = (np.asarray(p, float), par)

bone('jaw', (0, -.022, J['jaw'][2] + .030) if 'jaw' in J else (0, -.02, 1.50), 'head')
for s, S in (('l', 'L'), ('r', 'R')):
    bone('eye' + S, J[s + '-eye'], 'head')
    bone('lid' + S, J[s + '-eye'] + (0, -.001, 0), 'head')
bv = np.array(sorted({j for i in body for j in F0[i]}))
TREE = cKDTree(W0[bv])

def bodyweights(V, k=6, only=None):
    d, i = TREE.query(V, k=k)
    w = 1 / (d + .004)**2
    w /= w.sum(1)[:, None]
    o = {}
    for b, a in BW.items():
        if only and b not in only:
            continue
        q = (a[bv][i] * w).sum(1)
        if q.max() > .01:
            o[b] = q
    t = sum(o.values())
    return {b: q / np.maximum(t, 1e-6) for b, q in o.items()}

ARM = sum(BW[k + s] for k in ('arm', 'fore', 'hand', 'fing', 'fin2', 'thumb') for s in 'LR')
LEG = sum(BW[k + s] for k in ('thigh', 'shin', 'foot', 'toe') for s in 'LR')
sub = cutter(W0, F0, body)

# ---- the sword hand, and everything that hangs, folds or turns
def axes(S):
    w, f, t = B['hand' + S][0], B['fing' + S][0], B['thumb' + S][0]
    fd = f - w
    fl = np.linalg.norm(fd)
    fd = fd / fl
    td = t - w
    td = td - fd * (td @ fd)
    td /= np.linalg.norm(td)
    pn = np.cross(fd, td)
    pn = pn if (pn @ (np.array([0, 0, 1.]) - w)) > 0 else -pn
    return w, fd, fl, td, pn

_w, FD, _fl, TD, PN = axes('R')
GRIP = _w + FD * _fl * .98 + PN * .022
LEN = 1.10
bone('blade', GRIP, 'handR')
CTR = np.array([0, .112, 1.045])
KC = CTR + np.array([0, .045, .004])
bone('key', KC, 'spine')
for S, s in (('L', 1), ('R', -1)):
    bone('wf' + S, (s * .030, .088, 1.245), 'chest')
    bone('wh' + S, (s * .028, .088, 1.215), 'chest')
HB = {}

def hchain(n, pts):
    HB[n] = [np.asarray(p, float) for p in pts]
    for k in range(len(pts) - 1):
        bone(f'{n}{k}', pts[k], 'head' if k == 0 else f'{n}{k-1}')

hchain('hc', [(0, .085, 1.50), (0, .108, 1.38), (0, .118, 1.24), (0, .122, 1.10), (0, .125, .95)])
hchain('hl', [(.060, .060, 1.49), (.085, .080, 1.38), (.098, .092, 1.24), (.102, .098, 1.10), (.10, .10, .97)])
hchain('hr', [(-.060, .060, 1.49), (-.085, .080, 1.38), (-.098, .092, 1.24), (-.102, .098, 1.10), (-.10, .10, .97)])
hchain('fl', [(.080, -.040, 1.50), (.090, -.090, 1.36), (.090, -.160, 1.22), (.086, -.172, 1.08)])
hchain('fr', [(-.080, -.040, 1.50), (-.090, -.090, 1.36), (-.090, -.160, 1.22), (-.086, -.172, 1.08)])
TP = {}
for s in (-1, 1):
    TP[s] = [
        CTR + (s * .012, .020, -.01), CTR + (s * .060, .110, -.15), CTR + (s * .100, .205, -.34),
        CTR + (s * .135, .285, -.54), CTR + (s * .150, .330, -.70)
    ]
    for k in range(3):
        bone(f'tail{"L" if s>0 else "R"}{k}', TP[s][k], 'hips' if k == 0 else f'tail{"L" if s>0 else "R"}{k-1}')
EXTRA = lambda: dict(grip=G(np.array([GRIP, FD, PN, TD])).round(5).tolist(), tine=LEN)
