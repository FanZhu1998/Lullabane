# Ways of writing for the players: held chords that move by the smallest steps, broken chords, basses, off-beats, rolls
from engine import *
import itertools

def bassnote(b, lo):
    return near(b, lo + 6) if near(b, lo + 6) >= lo else near(b, lo + 6) + 12

def pad(s, pg, inst, lo, hi, k, vel=.5, prev=None, sw=(.7, 1., .75, .5), ov=1.04, every=1, **kw):
    """voice-led sustained chords; ties common tones"""
    v = prev
    held = {}
    out = []
    for b, d, c in pg:
        v = voicing(chord(c)[0], v, lo, hi, k)
        out.append((b, d, v))
    # merge common tones per voice
    for i in range(k):
        j = 0
        while j < len(out):
            b, d, v = out[j]
            m = j + 1
            dd = d
            while m < len(out) and out[m][2][i] == v[i] and abs(out[m][0] - (b + dd)) < .01 and dd < s.bpb * 2 * every:
                dd += out[m][1]
                m += 1
            s.n(inst, b, dd * ov, v[i], vel * s.r.uniform(.94, 1.04), leg=j > 0, sw=sw, **kw)
            j = m
    return v

def arp(s, pg, inst, lo, pat, step, vel=.5, acc=None, **kw):
    """pat: chord-tone indices (octaves via +len) per step"""
    for b, d, c in pg:
        pcs, bs = chord(c)
        r = bassnote(bs, lo)
        tones = [r]
        p = r
        while len(tones) < 16:
            p += 1
            if p % 12 in pcs or p % 12 == bs:
                tones.append(p)
        n = int(round(d / step))
        for i in range(n):
            q = pat[i % len(pat)]
            if q is None:
                continue
            s.n(
                inst, b + i * step, step * 1.6, tones[q],
                vel * (acc[i % len(acc)] if acc else 1) * s.r.uniform(.92, 1.06), **kw)

def bassline(s, pg, insts, lo, beats=(0, ), dur=.9, vel=.7, fifth=None, **kw):
    for b, d, c in pg:
        bs = bassnote(chord(c)[1], lo)
        for q in beats:
            if q < d:
                for i in insts:
                    s.n(i, b + q, dur, bs, vel, **kw)
        if fifth is not None and fifth < d:
            f = near((chord(c)[0][2]) % 12, bs)
            for i in insts:
                s.n(i, b + fifth, dur, f if f >= lo - 2 else f + 12, vel * .8, **kw)

def comp_(s, pg, insts, lo, hi, k, beats, dur=.35, vel=.5, prev=None, acc=None, **kw):
    """off-beat chords"""
    v = prev
    for b, d, c in pg:
        v = voicing(chord(c)[0], v, lo, hi, k)
        for i, q in enumerate(beats):
            if q < d:
                for m, p in enumerate(v):
                    s.n(insts[m % len(insts)], b + q + m * .006, dur, p, vel * (acc[i] if acc else 1), **kw)
    return v

def ost(s, pg, inst, lo, pat, step, vel=.6, acc=None, dur=None, **kw):
    """pat: semitone offsets from the bass; 'f' fifth, 'o' octave, 't' third, 's' b6/6 above, None rest"""
    for b, d, c in pg:
        pcs, bs = chord(c)
        r = bassnote(bs, lo)
        n = int(round(d / step))

        def deg(q):
            if q is None:
                return None
            if q == 'o':
                return r + 12
            if q == 'f':
                return min([p for p in range(r + 5, r + 10) if p % 12 in pcs] or [r + 7],
                           key=lambda p: abs(p - (r + 7)))
            if q == 't':
                return min([p for p in range(r + 2, r + 6) if p % 12 in pcs] or [r + 3])
            if q == 's':
                return deg('f') + 1
            if q == 'l':
                return r + 11
            return r + q

        for i in range(n):
            q = deg(pat[i % len(pat)])
            if q is not None:
                s.n(
                    inst, b + i * step, dur or step * .8, q,
                    min(1,
                        vel * (acc[i % len(acc)] if acc else 1) * s.r.uniform(.93, 1.06)), **kw)

def hits(s, inst, bars, pat, vel=.7, **kw):
    """pat: list of (beat,vel) for every bar in bars"""
    for br in bars:
        for q, v in pat:
            s.n(inst, br * s.bpb + q, .5, 60, min(1, v * vel * s.r.uniform(.92, 1.05)), **kw)

def sec(pg, a, b, bpb):
    return [q for q in pg if a * bpb - .01 <= q[0] < b * bpb - .01]

def roll(s, inst, b0, b1, step, midi, v0, v1, **kw):
    n = int(round((b1 - b0) / step))
    for i in range(n):
        s.n(inst, b0 + i * step, step, midi, v0 + (v1 - v0) * i / max(1, n - 1), **kw)

def finish(s, name, stems, meta, kbps=128, irn='hall', wet=1., send=None, bal=None):
    """stems: {stem:(suffix,target LUFS)}; writes mp3s, returns metadata"""
    for st, (suf, tg) in stems.items():
        x, lv = mixstem(s, st, irn, wet, send, (bal or {}).get(st))
        y = master(x, tg)
        print('   ', st, ' '.join(f'{k}:{v[0]}>{v[1]}' for k, v in lv.items()))
        save(name + suf, y, kbps, s.loop)
    meta.update(bpm=s.bpm, bpb=s.bpb, bars=s.bars, len=s.L / SR, pre=PRE)
    json.dump(meta, open(f'{MADE}/{name}.json', 'w'))
    return meta
