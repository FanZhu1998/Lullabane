# the body and the face that the porcelain ones are cast from: gentler than hers, and a little larger in the head
from skeleton import *
from shape import both, heroine_base

FACE = {
    **both('eye-scale-incr', .85), **both('eye-height1-incr', .15), **both('eye-height2-incr', .40), **both(
        'eye-height3-incr', .15), **both('eye-eyefold-down', .35), **both('eye-corner2-up', .10), **both(
        'eye-corner1-down', .12), **both('eye-trans-down', .25), **both('eye-trans-out', .06), **both(
        'eye-bag-decr', .6), 'chin/chin-triangle': .38, 'chin/chin-width-decr': .70, 'chin/chin-height-decr': .45,
    'chin/chin-bones-decr': .45, 'chin/chin-prominent-decr': .10, 'head/head-fat-decr': .12,
    'head/head-invertedtriangular': .35, 'head/head-oval': .45, 'nose/nose-scale-horiz-decr': .50,
    'nose/nose-scale-vert-decr': .18, 'nose/nose-scale-depth-decr': .02, 'nose/nose-point-up': .32,
    'nose/nose-nostrils-width-decr': .5, 'nose/nose-flaring-decr': .6, 'nose/nose-point-width-decr': .45,
    'nose/nose-greek-incr': .12, 'nose/nose-hump-decr': .3, 'nose/nose-trans-forward': .14,
    'mouth/mouth-scale-depth-decr': .25, 'mouth/mouth-scale-horiz-decr': .36, 'mouth/mouth-upperlip-volume-incr': .30,
    'mouth/mouth-lowerlip-volume-incr': .38, 'mouth/mouth-cupidsbow-incr': .55, 'mouth/mouth-trans-up': .10,
    'mouth/mouth-angles-up': .10, 'cheek/l-cheek-volume-incr': .22, 'cheek/r-cheek-volume-incr': .22,
    'cheek/l-cheek-bones-incr': .40, 'cheek/r-cheek-bones-incr': .40, 'forehead/forehead-scale-vert-decr': .25,
    'neck/neck-scale-horiz-decr': .95, 'neck/neck-scale-depth-decr': .8, 'neck/neck-scale-vert-incr': .10
}
W0, F0, FG, VT, FT, J = heroine_base(1.12, .27, FACE)
body = [i for i in range(len(F0)) if FG[i] == 'body']
Z = W0[:, 2]
B = bones(J)
BW, _ = weights(len(W0))
ARM = sum(BW[k + s] for k in ('arm', 'fore', 'hand', 'fing', 'fin2', 'thumb') for s in 'LR')
LEG = sum(BW[k + s] for k in ('thigh', 'shin', 'foot', 'toe') for s in 'LR')
sub = cutter(W0, F0, body)
