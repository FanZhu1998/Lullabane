# Ottilie, put together: head, dress, hair, and what she carries
import sys, time
from where import GAME

t0 = time.time()
from hero_base import *
import hero_head, hero_dress, hero_hair, hero_gear

def main(which='all', out=GAME):
    K = Kit('hero', 1024, 8, base=(.1, .1, .1))
    al = which == 'all'
    for n, (p, par) in B.items():
        K.bone(n, p, par)
    hero_head.build(K)
    hero_head.lashes(K)
    hero_dress.lacetex(K)
    hero_dress.swatches(K)
    hero_dress.torso(K)
    hero_dress.sleeves(K)
    if al:
        hero_dress.skirts(K)
    hero_hair.atlas(K)
    hero_hair.comb(K)
    if al:
        hero_gear.gear(K)
    print('built', round(time.time() - t0, 1))
    [K.bone(n, p, q) for n, (p, q) in B.items()]
    K.bake(True)
    K.export(out, EXTRA(), G_=G)
    print(round(time.time() - t0, 1), 's')
    print(sorted(K.stats.items(), key=lambda q: -q[1])[:40])
    return K

if __name__ == '__main__':
    main(*sys.argv[1:])
