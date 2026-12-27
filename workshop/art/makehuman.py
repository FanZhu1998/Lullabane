# MakeHuman (CC0) base mesh loader + shape targets
import numpy as np, json, os, re
from where import DOWNLOADS

D = DOWNLOADS + '/makehuman/makehuman/data/'

def load_base():
    V = []
    F = []
    FG = []
    VT = []
    FT = []
    g = ''
    for l in open(D + '3dobjs/base.obj'):
        if l.startswith('v '):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '):
            VT.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '):
            g = l.split()[1]
        elif l.startswith('f '):
            p = [q.split('/') for q in l.split()[1:]]
            F.append([int(q[0]) - 1 for q in p])
            FT.append([int(q[1]) - 1 for q in p])
            FG.append(g)
    return np.array(V), F, np.array(FG), np.array(VT), FT

def target(name):
    idx = []
    d = []
    for l in open(D + 'targets/' + name + '.target'):
        if l.startswith('#') or not l.strip():
            continue
        a = l.split()
        idx.append(int(a[0]))
        d.append([float(x) for x in a[1:4]])
    return np.array(idx, int), np.array(d)

def shape(V, mix):
    V = V.copy()
    for n, w in mix.items():
        i, d = target(n)
        if len(i):
            V[i] += d * w
    return V
