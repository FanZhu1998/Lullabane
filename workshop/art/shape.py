# which of MakeHuman's many small changes go into a body and a first face
from makehuman import *

P = 'macrodetails/'

def both(n, w):
    return {'eyes/l-' + n: w, 'eyes/r-' + n: w}

FACE = {
    **both('eye-scale-incr', 1.0), **both('eye-height2-incr', .95), **both('eye-height1-incr', .45), **both(
        'eye-height3-incr', .55), **both('eye-corner2-down', .22), **both('eye-corner1-down', .12), **both(
        'eye-trans-down', .3), **both('eye-trans-out', .15), **both('eye-bag-decr', .6), 'chin/chin-triangle': .55,
    'chin/chin-width-decr': .75, 'chin/chin-height-decr': .45, 'chin/chin-bones-decr': .4,
    'chin/chin-prominent-decr': .2, 'head/head-fat-decr': .1, 'head/head-invertedtriangular': .45, 'head/head-oval': .3,
    'nose/nose-scale-horiz-decr': .75, 'nose/nose-scale-vert-decr': .4, 'nose/nose-scale-depth-decr': .45,
    'nose/nose-point-up': .35, 'nose/nose-nostrils-width-decr': .6, 'nose/nose-flaring-decr': .5,
    'nose/nose-point-width-decr': .5, 'mouth/mouth-scale-horiz-decr': .6, 'mouth/mouth-upperlip-volume-incr': .35,
    'mouth/mouth-lowerlip-volume-incr': .45, 'mouth/mouth-cupidsbow-incr': .4, 'mouth/mouth-trans-up': .15,
    'mouth/mouth-angles-down': .1, 'cheek/l-cheek-volume-incr': .3, 'cheek/r-cheek-volume-incr': .3,
    'cheek/l-cheek-bones-incr': .2, 'cheek/r-cheek-bones-incr': .2, 'forehead/forehead-scale-vert-decr': .15,
    'neck/neck-scale-horiz-decr': .95, 'neck/neck-scale-depth-decr': .8, 'neck/neck-scale-vert-incr': .08
}
BODY = {
    P + 'caucasian-female-young': .55, P + 'asian-female-young': .45,
    P + 'universal-female-young-averagemuscle-minweight': .62,
    P + 'proportions/female-young-averagemuscle-averageweight-idealproportions': .8,
    'torso/torso-scale-horiz-decr': .25, 'measure/measure-waist-circ-decr': .7,
    'measure/measure-upperarm-circ-decr': .5, 'measure/measure-shoulder-dist-decr': .45,
    'measure/measure-lowerleg-height-incr': .5, 'measure/measure-upperleg-height-incr': .35,
    'measure/measure-calf-circ-decr': .3
}

def toz(v):
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * .1

def heroine_base(headscale=1.10, sock=.36, face=FACE):
    V, F, FG, VT, FT = load_base()
    W = toz(shape(V, {**BODY, **face}))
    body = [i for i in range(len(F)) if FG[i] == 'body']
    W[:, 2] -= W[[j for i in body for j in F[i]], 2].min()
    J = {}
    for i in range(len(F)):
        if FG[i].startswith('joint-'):
            J.setdefault(FG[i][6:], set()).update(F[i])

    def jp():
        return {k: W[list(v)].mean(0) for k, v in J.items()}

    p = jp()
    # slightly larger head, eased in through the neck
    piv = p['neck'] if 'neck' in p else p['head']
    z0, z1 = p['neck'][2], p['head'][2]
    t = np.clip((W[:, 2] - z0) / (z1 - z0 + 1e-6), 0, 1)
    near = (np.abs(W[:, 0]) < .14) & (W[:, 2] > z0 - .01)
    s = 1 + (headscale - 1) * (t * t * (3 - 2 * t)) * near
    W = np.where(near[:, None], p['neck'] + (W - p['neck']) * s[:, None], W)
    p = {k: W[list(v)].mean(0) for k, v in J.items()}
    # storybook eyes: enlarge the sockets, lids and eyeballs together
    hd = W[:, 2] > p['neck'][2] + .03
    for s in 'lr':
        c = p[s + '-eye'].copy()
        c[2] -= .001
        d = W - c
        q = np.sqrt((d[:, 0] / 1.15)**2 + d[:, 2]**2)
        k = sock * np.exp(-(q / .030)**4) * hd * (W[:, 1] < c[1] + .035)
        W[:, 0] += d[:, 0] * k
        W[:, 2] += d[:, 2] * k * 1.05
    p = {k: W[list(v)].mean(0) for k, v in J.items()}
    return W, F, FG, VT, FT, p
