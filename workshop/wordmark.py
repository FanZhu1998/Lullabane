# The name on the title screen: the tall letters are the teeth of a music-box comb, and one is broken off.
# Draws it from Grenze Gotisch and puts it into index.html
import math, os, re
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen

GAME = os.path.abspath(os.environ.get('GAME') or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def glyphs(path, text):
    f = TTFont(path)
    gs = f.getGlyphSet()
    cm = f.getBestCmap()
    hm = f['hmtx']
    out = []
    x = 0
    for ch in text:
        g = cm[ord(ch)]
        p = DecomposingRecordingPen(gs)
        gs[g].draw(p)
        out.append((ch, x, p.value, hm[g][0]))
        x += hm[g][0]
    return f, out, x

f, g, x = glyphs(GAME + '/fonts/grenze-600.woff2', 'Lullabane')
items = []

def poly(P, close=True):
    return [('moveTo', [P[0]])] + [('lineTo', [p]) if len(p) == 2 and not isinstance(p[0], tuple) else
                                   ('curveTo', list(p)) for p in P[1:]] + [('closePath', [])]

def off(ops, gx, gy=0):
    return [(op, [(px + gx, py + gy) for px, py in a]) for op, a in ops]

nl = 0
tr = [0, -6, 2, 6, 6, 10, 4, 6, 6]
ax = 0
for i, (ch, gx, v, ad) in enumerate(g):
    gx = gx + sum(tr[:i + 1])
    if ch == 'l':
        nl += 1
        base = [('moveTo', [(99, -10)]), ('qCurveTo', [(96, -10), (77, 5), (60, 23), (60, 26)]),
                ('lineTo', [(60, 560)]), ('lineTo', [(20, 580)]), ('lineTo', [(20, 622)]),
                ('qCurveTo', [(30, 626), (52, 632), (66, 652)])]
        if nl == 1:
            base += [('curveTo', [(74, 800), (92, 1010), (121, 1230)]),
                     ('curveTo', [(140, 1010), (168, 800), (177, 560)])]
        else:
            base += [('lineTo', [(70, 742)]), ('lineTo', [(88, 700)]), ('lineTo', [(104, 790)]),
                     ('lineTo', [(124, 728)]), ('lineTo', [(142, 812)]), ('lineTo', [(152, 752)]),
                     ('lineTo', [(168, 776)]), ('lineTo', [(177, 560)])]
        base += [('lineTo', [(177, 71)]), ('lineTo', [(214, 56)]), ('lineTo', [(214, 9)]),
                 ('qCurveTo', [(214, 9), (182, 3), (140, -4), (104, -10), (99, -10)]), ('closePath', [])]
        items.append(off(base, gx))
        if nl == 2:
            c, s = math.cos(-.30), math.sin(-.30)
            pts = [(-46, -150), (-26, -196), (-12, -112), (10, -172), (26, -96), (38, -158), (48, -126)]
            R = lambda p: (gx + 212 + p[0] * c - p[1] * s, 1010 + p[0] * s + p[1] * c)
            P = [('moveTo', [R(pts[0])])] + [('lineTo', [R(p)]) for p in pts[1:]] + [
                ('curveTo', [R((40, -20)), R((22, 130)), R((4, 262))]),
                ('curveTo', [R((-14, 130)), R((-38, -20)), R(pts[0])]), ('closePath', [])
            ]
            TINE = P
    elif ch == 'b':
        w = []
        skip = False
        for op, a in v:
            if op == 'lineTo' and tuple(map(round, a[0])) == (57, 572):
                w += [('lineTo', [(57, 560)]), ('lineTo', [(17, 580)]), ('lineTo', [(17, 622)]),
                      ('qCurveTo', [(27, 626), (49, 632), (63, 652)]), ('curveTo', [(70, 770), (88, 930), (114, 1100)]),
                      ('curveTo', [(134, 930), (160, 770), (170, 600)])]
                skip = True
                continue
            if skip:
                if op == 'lineTo' and tuple(map(round, a[0])) == (168, 398):
                    skip = False
                else:
                    continue
            w.append((op, a))
        items.append(off(w, gx))
    elif ch == 'L':
        w = []
        for op, a in v:  # the hairline of the L runs up as the longest tooth
            w.append((op, [(px, py) for px, py in a]))
        items.append(off(w, gx))
        items.append(
            off([('moveTo', [(249, 520)]), ('curveTo', [(252, 800), (262, 1090), (281, 1340)]),
                 ('curveTo', [(294, 1090), (302, 800), (302, 520)]), ('closePath', [])], gx))
    else:
        items.append(off(v, gx))
    ax = gx + ad
bar = [('moveTo', [(-10, -96)]), ('lineTo', [(ax - 6, -96)]), ('lineTo', [(ax + 22, -112)]),
       ('lineTo', [(ax - 6, -128)]), ('lineTo', [(-10, -128)]), ('lineTo', [(-38, -112)]), ('closePath', [])]

def d(ops):
    p = SVGPathPen(None)
    for op, a in ops:
        getattr(p, op)(*[(round(X, 1), round(-Y, 1)) for X, Y in a])
    return p.getCommands()

page = open(GAME + '/index.html').read()
mark = {'ink': ''.join(d(i) for i in items), 'bar': d(bar), 'tine': d(TINE)}
for name, path in mark.items():
    page, n = re.subn(r'(<path class="' + name + r'" d=")[^"]*', lambda m: m[1] + path, page)
    print(name, len(path), 'characters, in', n, 'places')
open(GAME + '/index.html', 'w').write(page)
