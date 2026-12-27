# the face of a stopped clock, for the moon in the first story picture
from texlib import *

N = 512

def clock():
    S = 1024
    s, c = canvas(S)
    c.set_source_rgba(0, 0, 0, 1)
    c.translate(S / 2, S / 2)
    R = S / 2
    for q, w in ((.965, 14), (.90, 5), (.66, 5), (.62, 3)):
        c.set_line_width(w)
        c.arc(0, 0, R * q, 0, 7)
        c.stroke()
    for i in range(60):
        c.save()
        c.rotate(i * np.pi / 30)
        c.rectangle(-3 if i % 5 else -7, -R * .955, 6 if i % 5 else 14, R * .05)
        c.fill()
        c.restore()
    nm = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
    c.select_font_face('serif', 0, 1)
    c.set_font_size(R * .17)
    for i, t in enumerate(nm):
        c.save()
        c.rotate(i * np.pi / 6)
        x0, y0, w, h, _, _ = c.text_extents(t)
        c.scale(.86, 1.25)
        c.move_to(-w / 2 - x0, -R * .695 / 1.25)
        c.show_text(t)
        c.restore()
    for d in range(4):
        c.save()
        c.rotate(d * np.pi / 2)
        damask(c, R * .27)
        c.restore()
    m = arr(s)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    r = np.hypot(x - S / 2, y - S / 2) / (S / 2)
    g = norm01(fbm(S, 2.3, 221))
    col = mixc((.62, .50, .33), (.93, .84, .64), g * .6 + .4 * (1 - r))
    col = mixc(col, (.03, .02, .025), m * .94)
    col = mixc(col, (.10, .07, .06),
               np.exp(-(np.abs(fbm(S, 2.6, 222)) / .03)**2) * .5 * (g < .6))
    return cv2.resize(col, (N, N), interpolation=cv2.INTER_AREA), cv2.resize(
        np.where(r < .995, .7, .1).astype(np.float32), (N, N),
        interpolation=cv2.INTER_AREA), cv2.resize(m, (N, N), interpolation=cv2.INTER_AREA)
