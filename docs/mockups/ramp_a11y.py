"""Colour-accessibility check of the proposed indicator ramps (2026-12-25): every ramp in light and dark, normal vision and
simulated protanopia, deuteranopia and tritanopia (Machado, Oliveira & Fernandes 2009, severity 1.0). Reports the smallest
CIEDE2000 difference between neighbouring classes, whether lightness runs one way (sequential) or out from the middle
(diverging), the difference between a diverging ramp's two ends, and the nearest class to the no-data grey.
usage: python3 docs/mockups/ramp_a11y.py"""
import numpy as np
N = 7; BG = '#111417'; NODATA = {'light': '#b4b3ab', 'dark': '#5a5953'}
def h2r(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def unlin(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
WP = np.array([0.95047, 1.0, 1.08883])
def lab(rgb):
    x = M @ lin(rgb) / WP; f = np.where(x > (6 / 29) ** 3, np.cbrt(x), x / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])
def unlab(L):
    fy = (L[0] + 16) / 116; fx = fy + L[1] / 500; fz = fy - L[2] / 200
    f = np.array([fx, fy, fz]); x = np.where(f > 6 / 29, f ** 3, 3 * (6 / 29) ** 2 * (f - 4 / 29)) * WP
    return unlin(np.linalg.solve(M, x))
def ilab(a, b, t): return unlab(lab(h2r(a)) * (1 - t) + lab(h2r(b)) * t)
def hexs(c): return '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in np.clip(c, 0, 1))
CVD = {'protan': [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
       'deutan': [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
       'tritan': [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]}
def sim(rgb, k): return rgb if k == 'normal' else unlin(np.array(CVD[k]) @ lin(rgb))
def de00(l1, l2):
    L1, a1, b1 = l1; L2, a2, b2 = l2
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2); Cb = (C1 + C2) / 2; G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2; C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p; dh = h2p - h1p
    dh = dh - 360 if dh > 180 else dh + 360 if dh < -180 else dh
    if C1p * C2p == 0: dh = 0
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2)); Lbp = (L1 + L2) / 2; Cbp = (C1p + C2p) / 2
    hs = h1p + h2p; Hbp = hs / 2 if abs(h1p - h2p) <= 180 else (hs + 360) / 2 if hs < 360 else (hs - 360) / 2
    if C1p * C2p == 0: Hbp = hs
    T = 1 - 0.17 * np.cos(np.radians(Hbp - 30)) + 0.24 * np.cos(np.radians(2 * Hbp)) + 0.32 * np.cos(np.radians(3 * Hbp + 6)) - 0.20 * np.cos(np.radians(4 * Hbp - 63))
    SL = 1 + 0.015 * (Lbp - 50) ** 2 / np.sqrt(20 + (Lbp - 50) ** 2); SC = 1 + 0.045 * Cbp; SH = 1 + 0.015 * Cbp * T
    RT = -2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) * np.sin(np.radians(60 * np.exp(-((Hbp - 275) / 25) ** 2)))
    return np.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH))
def seq(a, b, theme):
    if theme == 'dark': a, b = hexs(ilab(b, BG, 0.45)), a
    return [hexs(ilab(a, b, i / (N - 1))) for i in range(N)]
SEQ = {'size': ('#dbe8f8', '#104281'), 'good': ('#dcf1ea', '#00564c'), 'hard': ('#fde6d2', '#8a1c14'), 'ineq': ('#ebe4f4', '#46267a'),
       'housing': ('#fbefcc', '#8a5800'), 'people': ('#f6e2ee', '#6c1d59'), 'parks': ('#e3f1d8', '#2b5d1c'), 'inst': ('#e5e9ee', '#2e3c4c'),
       'commute': ('#e2e6f6', '#24317a'), 'industry': ('#e1eef0', '#174a52'), 'relig': ('#f6e3d8', '#783216')}
DIV = {'change BrBG (proposed)': ['#7a4a1c', '#b4834c', '#e3cfae', '#cfe6df', '#87c3b4', '#3a8f80', '#0f5a50'],
       'change PRGn': ['#6a2c7a', '#9a6aae', '#d2bfdc', '#e3ecd9', '#9dce95', '#4d9a4f', '#1c5e2b'],
       'jobs/resident (jobs-housing)': ['#5a1f0a', '#7b2d10', '#c46a2a', '#e9d9a8', '#7fb3c9', '#1f5f86', '#123e5c'],
       'outcomes B orange-teal (proposed)': ['#8a3b12', '#c8733a', '#efc39a', '#e7e3d9', '#9fd0c4', '#3f9a8a', '#0b5a50'],
       'outcomes B PRGn': ['#6a2c7a', '#9a6aae', '#d2bfdc', '#ecebe6', '#9dce95', '#4d9a4f', '#1c5e2b'],
       'vote (today)': ['#8f1d1d', '#c8483e', '#eaa199', '#ddd7ca', '#9cbfe0', '#4f8ac2', '#1d4f8f']}
def check(name, cols, kind, theme):
    out = {}
    for k in ('normal', 'protan', 'deutan', 'tritan'):
        L = [lab(sim(h2r(c), k)) for c in cols]
        adj = min(de00(L[i], L[i + 1]) for i in range(N - 1))
        out[k] = adj
        if kind == 'div': out[k + '_ends'] = de00(L[0], L[-1])
    Ls = [lab(h2r(c))[0] for c in cols]
    mono = all(Ls[i] > Ls[i + 1] for i in range(N - 1)) or all(Ls[i] < Ls[i + 1] for i in range(N - 1))
    if kind == 'div': mono = Ls[3] >= max(Ls) - 1e-6 or Ls[3] >= max(Ls[2], Ls[4])
    nd = min(de00(lab(h2r(c)), lab(h2r(NODATA[theme]))) for c in cols)
    worst = min(out[k] for k in ('protan', 'deutan', 'tritan'))
    flag = []
    if out['normal'] < 5: flag.append('neighbours close')
    if worst < 4: flag.append('neighbours close under CVD')
    if kind == 'div' and min(out[k + '_ends'] for k in ('protan', 'deutan', 'tritan')) < 15: flag.append('ends close under CVD')
    if not mono: flag.append('lightness not ordered')
    if nd < 6: flag.append(f'class near no-data grey ({nd:.1f})')
    ends = '' if kind != 'div' else '  ends ' + '/'.join(f"{out[k + '_ends']:.0f}" for k in ('normal', 'protan', 'deutan', 'tritan'))
    print(f"{name:34s} {theme:5s} adj ΔE00 normal {out['normal']:4.1f} p {out['protan']:4.1f} d {out['deutan']:4.1f} t {out['tritan']:4.1f}{ends}  {'; '.join(flag) or 'ok'}")
for k, (a, b) in SEQ.items():
    for th in ('light', 'dark'): check(k, seq(a, b, th), 'seq', th)
for k, c in DIV.items(): check(k, c, 'div', 'light')
# good vs hard and good vs industry: can the two hues be told apart at the same class, under CVD?
for pair in (('good', 'hard'), ('good', 'industry'), ('ineq', 'people'), ('housing', 'relig')):
    A, B = seq(*SEQ[pair[0]], 'light'), seq(*SEQ[pair[1]], 'light')
    d = {k: np.mean([de00(lab(sim(h2r(x), k)), lab(sim(h2r(y), k))) for x, y in zip(A[2:], B[2:])]) for k in ('normal', 'protan', 'deutan', 'tritan')}
    print(f"hue pair {pair[0]} vs {pair[1]}: mean ΔE00 at classes 3-7 " + ' '.join(f'{k} {v:.0f}' for k, v in d.items()))
