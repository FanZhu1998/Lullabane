# The orchestra: which recordings make up each instrument, where every note in them starts and how loud it is.
# Run by itself it listens to all of them once and writes down what it finds.
import numpy as np, soundfile as sf, re, os, glob, json, sys

SR = 44100
WORKSHOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(os.environ.get('GAME') or os.path.dirname(WORKSHOP))
MADE = os.path.abspath(os.environ.get('MADE') or WORKSHOP + '/made')
ROOT = os.path.abspath(os.environ.get('DOWNLOADS') or WORKSHOP + '/downloads') + '/'
for d in (GAME + '/snd', MADE):
    os.makedirs(d, exist_ok=True)
VS = ROOT + 'vsco/'
VC = ROOT + 'vcsl/'
SO = ROOT + 'sso/Sonatina Symphonic Orchestra/Samples/'
AER = VC + 'Aerophones/Edge-blown Aerophones/'
IDS = VC + 'Idiophones/Struck Idiophones/'
MEM = VC + 'Membranophones/Struck Membranophones/'
PC = {'c': 0, 'c#': 1, 'd': 2, 'd#': 3, 'e': 4, 'f': 5, 'f#': 6, 'g': 7, 'g#': 8, 'a': 9, 'a#': 10, 'b': 11}
NRE = re.compile(r'(?:^|[_\- ])([A-Ga-g]#?)(-?\d)(?=[_\-. ]|$)')
# name: (glob, octave shift so that C4==60, kind, [layer tokens soft->loud], lead seconds)
SPEC = {
    'vc': (VS + 'Strings/Cello Section/susvib/*.wav', 1, 'sus', ['_v1', '_v3'], .06),
    'vcspic': (VS + 'Strings/Cello Section/spic/*.wav', 1, 'hit', ['_v1', '_v2'], .02),
    'vcpizz': (VS + 'Strings/Cello Section/pizzT/*.wav', 1, 'hit', ['_v1', '_v2'], .005),
    'vctrem': (VS + 'Strings/Cello Section/trem/*.wav', 1, 'sus', ['_v2'], .05),
    'va': (VS + 'Strings/Viola Section/susvib/*.wav', 1, 'sus', ['_v1', '_v2'], .07),
    'vaspic': (VS + 'Strings/Viola Section/spic/*.wav', 1, 'hit', ['_v1', '_v2'], .02),
    'vapizz': (VS + 'Strings/Viola Section/pizz/*.wav', 1, 'hit', ['_v1', '_v2'], .005),
    'vatrem': (VS + 'Strings/Viola Section/trem/*.wav', 1, 'sus', ['_v2'], .05),
    'vn': (VS + 'Strings/Violin Section/susVib/*.wav', 1, 'sus', ['_v1', '_v2'], .07),
    'vnspic': (VS + 'Strings/Violin Section/Spic/*.wav', 1, 'hit', ['_v1', '_v2'], .02),
    'vnpizz': (VS + 'Strings/Violin Section/Pizz/*.wav', 1, 'hit', ['_v1', '_v2'], .005),
    'vntrem': (VS + 'Strings/Violin Section/Trem/*.wav', 1, 'sus', ['_v2'], .05),
    'svn': (VS + 'Strings/Solo Violin/Arco Vib/*.wav', 0, 'sus', ['_p', '_f'], .05),
    'svnspic': (VS + 'Strings/Solo Violin/spic/*.wav', 1, 'hit', ['_v1', '_v2'], .01),
    'svc': (SO + 'Cello/cello-[a-g]*.*', 0, 'sus', [''], .05),
    'cb': (VS + 'Strings/Solo Contrabass/SusVib/*.wav', 1, 'sus', ['_v3'], .05),
    'cbspic': (VS + 'Strings/Solo Contrabass/Spic/*.wav', 1, 'hit', [''], .02),
    'cbpizz': (VS + 'Strings/Solo Contrabass/Pizz/*.wav', 1, 'hit', [''], .005),
    'harp': (VC + 'Chordophones/Composite Chordophones/Concert Harp/*.wav', 0, 'hit', ['_mf', '_f'], .005),
    'org': (AER + 'Pipe Organ/Loud/*.wav', 0, 'sus', [''], .05),
    'orgq': (AER + 'Pipe Organ/Quiet/*.wav', 0, 'sus', [''], .05),
    'ped': (AER + 'Pipe Organ/Loud Pedal/*.wav', 0, 'sus', [''], .06),
    'hpsi': (VC + 'Chordophones/Zithers/Harpsichord, Flemish/Sustains/Low/*.wav', 0, 'hit', [''], .0),
    'hpsih': (VC + 'Chordophones/Zithers/Harpsichord, Flemish/Sustains/High/*.wav', 0, 'hit', [''], .0),
    'tub': (IDS + 'Tubular Bells 1/*.wav', 0, 'hit', ['_p', '_f'], .0),
    'tub2': (IDS + 'Tubular Bells 2/*.wav', 0, 'hit', ['_v2', '_v4'], .0),
    'glock': (IDS + 'Glockenspiel/*.wav', 0, 'hit', ['_medium', '_loud'], .0),
    'cel': (SO + 'Celeste/celeste-[a-g]*.flac', 0, 'hit', ['soft', 'hard'], .0),
    'crot': (SO + 'Crotales/*.flac', 0, 'hit', ['pp', 'ff'], .0),
    'glass': (VC + 'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/*.wav', 0, 'sus', [''], .1),
    'xyl': (IDS + 'Xylophone/Hard Mallets/*.wav', 0, 'hit', ['_pp', '_ff'], .0),
    'cl': (VS + 'Woodwinds/Clarinet/susLong/*.wav', 1, 'sus', ['_v1', '_v2', '_v3'], .05),
    'clst': (VS + 'Woodwinds/Clarinet/stac/*.wav', 1, 'hit', ['_v1', '_v2', '_v3'], .01),
    'fl': (VS + 'Woodwinds/Flute/expvib/*.wav', 1, 'sus', [''], .06),
    'bn': (VS + 'Woodwinds/Bassoon/vib/*.wav', 1, 'sus', ['_v2'], .04),
    'bnst': (VS + 'Woodwinds/Bassoon/stac/*.wav', 1, 'hit', ['_v2'], .01),
    'hn': (VS + 'Brass/F Horn/sus/*.wav', 1, 'sus', ['_v2', '_v3'], .05),
    'hnst': (VS + 'Brass/F Horn/stac/*.wav', 1, 'hit', ['_v2', '_v3'], .015),
    'tb': (VS + 'Brass/Tenor Trombone/sus/*.wav', 1, 'sus', ['_v2', '_v3'], .05),
    'tbst': (VS + 'Brass/Tenor Trombone/stac/*.wav', 1, 'hit', ['_v2', '_v3', '_v4'], .015),
    'tu': (VS + 'Brass/Tuba/sus/*.wav', 1, 'sus', ['_v2', '_v3'], .05),
    'tust': (VS + 'Brass/Tuba/stac/*.wav', 1, 'hit', ['_v2'], .015),
    'tp': (VS + 'Brass/Trumpet/sus/*.wav', 1, 'sus', ['_v1', '_v3'], .04),
    'chf': (SO + 'Chorus/chorus-female-*.wav', 0, 'sus', [''], .09),
    'chm': (SO + 'Chorus/chorus-male-*.wav', 0, 'sus', [''], .09),
    'timp': (VS + 'Percussion/Timpani/*Hit*.wav', None, 'hit', ['_v1', '_v3', '_v4'], .0),
}
PERC = {
    'bd': [sorted(glob.glob(MEM + 'Bass Drum 1/*_v%d_*' % v)) for v in (2, 3, 5, 7)],
    'bdroll': [[MEM + 'Bass Drum 2/bassdrum_cresc_med.wav']],
    'bdrub': [[MEM + 'Bass Drum 2/bassdrum_rub10.wav', MEM + 'Bass Drum 2/bassdrum_rub7.wav']],
    'giant': [[VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_mf_1.wav'],
              [VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_f_1.wav'],
              [
                  VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_1.wav',
                  VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_2.wav'
              ]],
    'stick': [[VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_mp_1.wav'],
              [
                  VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_mf_1.wav',
                  VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_mf_2.wav'
              ],
              [
                  VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_f_1.wav',
                  VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_f_2.wav'
              ], [VS + 'VSCO 1 Percussion/drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_fff_1.wav']],
    'snr': [sorted(glob.glob(MEM + 'Snare Drum, Rope Tension/Low/*_low_sn_Main_vl%d*' % v)) for v in (1, 2, 3)],
    'clash': [
        sorted(glob.glob(IDS + 'Clash Cymbals 1/*mp*')),
        sorted(glob.glob(IDS + 'Clash Cymbals 1/*mf*')),
        sorted(glob.glob(IDS + 'Clash Cymbals 1/*_ff*'))
    ],
    'cres': [[IDS + 'Suspended Cymbal 1/susCymb1_cresc_1.5s.wav'], [IDS + 'Suspended Cymbal 1/susCymb1_cresc_2s.wav'],
             [IDS + 'Suspended Cymbal 1/susCymb1_cresc_4s.wav']],
    'susp': [[IDS + 'Suspended Cymbal 1/susCymb1_hit_pp1.wav'], [IDS + 'Suspended Cymbal 1/susCymb1_hit_mp1.wav'],
             [IDS + 'Suspended Cymbal 1/susCymb1_hit_f1.wav']],
    'cbow': [sorted(glob.glob(IDS + 'Suspended Cymbal 1/susCymb1_bow_*'))],
    'gong': [[IDS + 'Gong 1/gong_p.wav'], [IDS + 'Gong 1/gong_mf.wav'], [IDS + 'Gong 1/gong_f.wav'],
             [IDS + 'Gong 1/gong_fff.wav']],
    'anv': [
        sorted(glob.glob(IDS + 'Anvil/*_v1_*')),
        sorted(glob.glob(IDS + 'Anvil/*_v2_*')),
        sorted(glob.glob(IDS + 'Anvil/*_v3_*'))
    ],
    'wood': [[IDS + 'Woodblock/wood_click_pp_rr1.wav', IDS + 'Woodblock/wood_click_pp_rr2.wav'],
             [IDS + 'Woodblock/wood_click_mp.wav', IDS + 'Woodblock/wood_click2_mp.wav'],
             [IDS + 'Woodblock/wood_click_f_rr1.wav', IDS + 'Woodblock/wood_click_f_rr2.wav']],
    'wood3': [[IDS + 'Woodblock/wood_click3_vl1.wav'], [IDS + 'Woodblock/wood_click3_vl2.wav']],
    'ratch': [[IDS + 'Ratchet/Ratchet1_Slow_rr1_Mid.wav'], [IDS + 'Ratchet/Ratchet1_Crank_rr1_Mid.wav'],
              [IDS + 'Ratchet/Ratchet1_Fast_rr1_Mid.wav']],
    'tri': [
        sorted(glob.glob(IDS + 'Triangles/Triangle1_Hit_v1*')),
        sorted(glob.glob(IDS + 'Triangles/Triangle1_Hit_v2*'))
    ],
    'slap': [sorted(glob.glob(IDS + 'Slapstick/*'))],
}

def f0_near(x, exp_midi, rng=1.2):
    """refine pitch near an expected midi note; returns (midi, strength)"""
    n = len(x)
    if n < 4096:
        return exp_midi, 0
    w = np.hanning(n)
    X = np.fft.rfft(x * w, 4 * n)
    P = np.abs(X)**2
    ac = np.fft.irfft(P)[:2 * n]
    ac /= ac[0] + 1e-12
    f = 440 * 2**((exp_midi - 69) / 12)
    lo = SR / (f * 2**(rng / 12))
    hi = SR / (f * 2**(-rng / 12))
    # use several periods for precision
    best = None
    for k in ([8, 4, 2, 1] if f > 120 else [4, 2, 1]):
        a, b = int(lo * k), int(np.ceil(hi * k)) + 1
        if b < n * 0.8:
            if k > 1:
                # narrow around k=1 estimate
                a1, b1 = int(lo), int(np.ceil(hi)) + 1
                p = a1 + int(np.argmax(ac[a1:b1]))
                a, b = int((p - 1.5) * k), int((p + 1.5) * k) + 1
            i = a + int(np.argmax(ac[a:b]))
            y0, y1, y2 = ac[i - 1], ac[i], ac[i + 1]
            d = (y0 - y2) / (2 * (y0 - 2 * y1 + y2) + 1e-12)
            per = (i + np.clip(d, -1, 1)) / k
            return 69 + 12 * np.log2(SR / per / 440), float(ac[i])
    return exp_midi, 0

def specpitch(x, exp_midi):
    """for bells: strongest partial near expected"""
    n = len(x)
    X = np.abs(np.fft.rfft(x * np.hanning(n), 8 * n))
    fr = np.fft.rfftfreq(8 * n, 1 / SR)
    f = 440 * 2**((exp_midi - 69) / 12)
    m = (fr > f * 2**(-.8 / 12)) & (fr < f * 2**(.8 / 12))
    i = np.argmax(X * m)
    return 69 + 12 * np.log2(fr[i] / 440)

def load(fn):
    x, sr = sf.read(fn, always_2d=True, dtype='float32')
    if x.shape[1] == 1:
        x = np.repeat(x, 2, 1)
    x = x[:, :2]
    if sr != SR:
        n = int(len(x) * SR / sr)
        t = np.arange(n) * sr / SR
        i = np.minimum(t.astype(int), len(x) - 2)
        fr = (t - i)[:, None].astype('f4')
        x = x[i] * (1 - fr) + x[i + 1] * fr
    return x

def analyse(fn, kind, midi):
    x = load(fn)
    m = x.mean(1)
    pk = np.abs(m).max() + 1e-9
    env = np.sqrt(np.convolve(m**2, np.ones(441) / 441, 'same'))
    thr = env.max() * (.06 if kind == 'sus' else .03)
    on = int(np.argmax(env > thr))
    on = max(0, on - int(.004 * SR))
    # loudness: loudest 250ms (hit: first 250ms) with light low-cut
    y = m[on:]
    y = y - np.concatenate([[0], y[:-1]]) * 0.9
    w = int(.25 * SR)
    c = np.cumsum(np.concatenate([[0], y.astype('f8')**2]))
    if len(y) <= w:
        loud = np.sqrt(np.mean(y**2) + 1e-12)
    else:
        loud = np.sqrt(np.max(c[w:] - c[:-w]) / w + 1e-14)
    info = {'f': fn, 'on': on, 'n': len(x), 'g': float(1 / loud)}
    if kind == 'sus':
        # end of sustain = last time env>50% of median body
        body = np.median(env[on + int(.5 * SR):on + int(3 * SR)]) if len(env) > on + 3 * SR else env.max()
        idx = np.where(env > body * .55)[0]
        end = int(idx[-1]) if len(idx) else len(x)
        info['end'] = end
        ls = on + int(min(1.2 * SR, (end - on) * .35))
        le = on + int((end - on) * .86)
        info['ls'] = ls
        info['le'] = le
    if midi is not None:
        a = on + int(.25 * SR if kind == 'sus' else .06 * SR)
        seg = m[a:a + int(.5 * SR)]
        if len(seg) < 4096:
            seg = m[on:on + 8192]
        info['p'], info['ps'] = f0_near(seg, midi)
    return info

def build():
    idx = {}
    for name, (pat, osh, kind, layers, lead) in SPEC.items():
        files = sorted(glob.glob(pat))
        L = []
        for f in files:
            b = os.path.basename(f)
            lay = None
            for i, t in enumerate(layers):
                if t == '' or t in b:
                    lay = i
            if lay is None:
                continue
            if osh is None:
                midi = None
            else:
                m = NRE.search(os.path.splitext(b)[0]) or re.search(r'()', '')
                mm = NRE.findall(os.path.splitext(b)[0])
                if not mm:
                    print('noname', b)
                    continue
                nn, oc = mm[0]
                midi = PC[nn.lower()] + 12 * (int(oc) + 1 + osh)
            info = analyse(f, kind, midi)
            info['l'] = lay
            info['m'] = midi
            L.append(info)
        idx[name] = {'kind': kind, 'lead': lead, 'nl': len(layers), 's': L}
        ds = [s['p'] - s['m'] for s in L if s.get('m') is not None and s['ps'] > .5]
        if ds:
            print(
                f"{name:8s} n={len(L):3d} range {min(s['m'] for s in L)}-{max(s['m'] for s in L)} detune median {np.median(ds)*100:+.0f}c  spread {np.std(ds)*100:.0f}c weak {sum(s['ps']<=.5 for s in L)}"
            )
        else:
            print(name, len(L), '(unpitched map)')
        sys.stdout.flush()
    for name, lay in PERC.items():
        L = []
        for i, fs in enumerate(lay):
            for f in fs:
                if os.path.isfile(f):
                    info = analyse(f, 'hit', None)
                    info['l'] = i
                    L.append(info)
        print('perc', name, len(L), [sum(s['l'] == i for s in L) for i in range(len(lay))])
        idx[name] = {'kind': 'perc', 'lead': 0, 'nl': len(lay), 's': L}
    json.dump(idx, open(MADE + '/recordings.json', 'w'))

if __name__ == '__main__':
    build()
