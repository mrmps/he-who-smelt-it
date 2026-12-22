"""Original 16-bar, 120 bpm miniature for the two edits. Run from the study folder."""

from pathlib import Path

import numpy as np
from scipy import signal as sp
from scipy.io import wavfile

Path("tmp/film").mkdir(parents=True, exist_ok=True)
R = 48000
rng = np.random.default_rng(3042)
mix = np.zeros((R * 32, 2))
room = mix.copy()


def time(d):
    return np.arange(round(R * d)) / R


def freq(n):
    return 440 * 2 ** ((n - 69) / 12)


def s(x):
    return np.sin(2 * np.pi * x)


def noise(t, lo, hi):
    v = sp.sosfilt(
        sp.butter(3, [lo, hi], btype="bandpass", fs=R, output="sos"),
        rng.standard_normal(len(t)),
    )
    return v / v.std()


def shape(t, r=0.003, q=0.035):
    return np.minimum(1, t / r) * np.minimum(1, (t[-1] - t) / q)


def put(at, x, level, pan=0, send=0.17):
    j = round(at * R)
    v = (x * level)[:, None] * np.sqrt([1 - pan, 1 + pan])
    k = min(len(x), len(mix) - j)
    if k > 0:
        mix[j : j + k] += v[:k]
        room[j : j + k] += v[:k] * send


def key(at, n, d, vol=0.1, pan=0):
    t = time(d + 0.32)
    f = freq(n)
    a = np.exp(-1.25 * t) * np.exp(-16 * np.maximum(t - d, 0))
    p = f * t + 0.003 * s(4.8 * t) + 0.048 * s(f * 1.001 * t) * np.exp(-3 * t)
    u = (
        s(p)
        + 0.23 * s(2 * p + 0.065 * s(p))
        + 0.135 * s(3.003 * p) * np.exp(-1.9 * t)
        + 0.1 * s(5 * p) * np.exp(-27 * t)
    )
    u += 0.035 * noise(t, 900, 3200) * np.exp(-110 * t)
    put(at, u * shape(t, 0.005) * a, vol, pan, 0.31)


def bell(at, n, d=0.9, vol=0.115, pan=0, bright=False):
    t = time(d)
    f = freq(n)
    wave = (
        s(f * t)
        + 0.27 * s(2.008 * f * t) * np.exp(-6 * t)
        + 0.15 * s(3.983 * f * t) * np.exp(-8 * t)
    )
    if bright:
        wave += 0.34 * s(2.71 * f * t) * np.exp(-7 * t) + 0.15 * s(1.006 * f * t)
    wave *= 1 + 0.055 * s(5.6 * t)
    put(at, wave * shape(t, 0.002, 0.11) * np.exp(-2.4 * t / d), vol, pan, 0.43)


def bass(at, n, d, vol=0.24):
    t = time(d + 0.04)
    f = freq(n)
    u = f * t + 0.018 * (1 - np.exp(-32 * t))
    wave = (
        s(u)
        + 0.49 * s(2.001 * u) * np.exp(-2 * t)
        + 0.36 * s(3.0007 * u) * np.exp(-5 * t)
        + 0.2 * s(4.007 * u) * np.exp(-12 * t)
    )
    wave += 0.14 * noise(t, 180, 1300) * np.exp(-34 * t)
    put(at, wave * shape(t, 0.009, 0.07) * np.exp(-2.5 * t), vol, -0.04, 0.06)


def tap(at, vol=0.09, pan=0.22):
    t = time(0.14)
    u = s(537 * t) + 0.6 * s(804 * t) + 0.24 * s(1580 * t)
    put(
        at,
        (u + 0.38 * noise(t, 1700, 6000)) * shape(t, 0.0007) * np.exp(-66 * t),
        vol,
        pan,
        0.17,
    )


def kick(at, vol=0.18):
    t = time(0.31)
    u = 55 * t + 0.98 * (1 - np.exp(-45 * t))
    put(at, (s(u) + 0.19 * s(2 * u)) * np.exp(-14 * t) * shape(t, 0.002), vol, 0, 0.02)


def brush(at, d, vol, pan):
    t = time(d)
    put(
        at, noise(t, 3200, 10300) * np.exp(-3 * t / d) * shape(t, 0.003), vol, pan, 0.11
    )


def sweep(at, d, vol=0.055):
    t = time(d)
    put(at, noise(t, 220, 2600) * np.sin(np.pi * t / d) ** 2, vol, 0.23, 0.25)


def doors(at, d):
    t = time(d)
    u = np.sin(np.pi * t / d)
    v = (
        0.42 * noise(t, 95, 380)
        + 0.18 * noise(t, 1100, 4200)
        + s(95 * t + 8 * s(0.65 * t))
    )
    put(at, v * u**1.4, 0.071, 0, 0.1)
    for p in [-0.6, 0.6]:
        tap(at + d - 0.05, 0.055, p)


doors(0.08, 1.05)
doors(31.34, 0.63)
bell(0.016, 81, 1.12, 0.19, -0.23, True)
bell(0.334, 76, 1.3, 0.18, 0.27, True)
bass(1.05, 29, 0.65)
key(1.07, 60, 0.9)
key(1.09, 64, 0.8)
key(1.115, 69, 0.72)
tap(1.78)
# A short flutter with falling pitch at the release.
t = time(0.49)
flutter = 80 + 8 * s(t * 11) + 4 * noise(t, 4, 65) + 39 * np.exp(-40 * t) - 57 * t
p = np.cumsum(flutter) / R
v = np.tanh(2.7 * (s(p) + 0.35 * s(2 * p) + 0.33 * s(3 * p))) * (0.62 + 0.38 * s(2 * p))
v += 0.17 * noise(t, 200, 1450)
put(2.25, v * shape(t, 0.014, 0.165) * np.exp(-1.4 * t), 0.204, 0, 0.13)
tap(3.52, 0.095)
tap(3.79, 0.065)
# The bass walks below Rhodes voicings. The melody leaves space for the probe bells.
bars = [
    ([29, 36, 40], [57, 60, 64, 67], [(0, 76), (0.78, 72), (1.05, 69), (1.56, 67)]),
    ([26, 33, 30], [54, 60, 64, 71], [(0.27, 69), (0.76, 72), (1, 74), (1.51, 78)]),
    ([31, 38, 43], [53, 58, 62, 69], [(0, 77), (0.49, 74), (0.78, 70), (1.27, 69)]),
    ([24, 31, 40], [52, 58, 62, 69], [(0.01, 67), (0.78, 64), (1.28, 67), (1.54, 70)]),
    ([29, 36, 33], [57, 60, 64, 67], [(0.01, 69), (0.28, 72), (0.54, 76), (1.05, 79)]),
    ([32, 39, 32], [54, 60, 65, 70], [(0.02, 77), (0.5, 75), (0.78, 72), (1.52, 70)]),
    ([31, 38, 29], [53, 58, 62, 69], [(0, 69), (0.76, 70), (1.27, 74)]),
    ([28, 35, 32], [55, 59, 62, 65], [(0.01, 77), (0.28, 76), (0.82, 74)]),
    ([33, 40, 37], [55, 61, 64, 70], []),
    ([26, 33, 38], [53, 60, 64, 69], []),
    ([31, 38, 37], [53, 59, 64, 69], [(0.01, 74), (0.5, 71)]),
    ([24, 31, 28], [52, 58, 62, 69], [(0.26, 72), (1.02, 70), (1.54, 67)]),
    (
        [29, 36, 40],
        [57, 60, 64, 67],
        [(0, 69), (0.52, 72), (0.78, 76), (1.25, 79), (1.72, 76)],
    ),
    ([29, 36, 29], [57, 62, 64, 67], [(0.02, 77), (0.53, 76), (0.78, 72)]),
]
for b, (roots, chord, melody) in enumerate(bars):
    start = 4 + 2 * b
    vol = 0.72 if b in (8, 9, 10) else 1
    for ofs, d, amp in [
        (0, 0.71, 1),
        (0.78, 0.17, 0.52),
        (1, 0.45, 0.93),
        (1.54, 0.32, 0.77),
    ]:
        a = start + ofs
        if 22.86 < a < 24.22 or a > 31:
            continue
        bass(a, roots[0 if ofs < 1 else 1 if ofs == 1 else 2], d, 0.235 * amp * vol)
        if ofs != 1.54:
            kick(a, 0.171 * amp * vol)
    for j in range(8):
        a = start + j * 0.25 + 0.026 * (j % 2)
        if 22.84 < a < 24.25 or a > 31.1:
            continue
        brush(
            a, 0.13 if j % 4 != 2 else 0.235, (0.019 if j % 2 else 0.044) * vol, -0.34
        )
        if j in ([2, 5, 7] if b % 2 == 0 else [1, 4, 6]):
            tap(a, 0.085 * vol if j != 7 else 0.042, 0.39)
        if j in [1, 5]:
            brush(a + 0.064, 0.22, 0.024 * vol, 0.46)
    for ofs, d, amp in [(0, 0.46, 0.83), (0.775, 0.24, 1), (1.5, 0.27, 0.65)]:
        if 22.86 < start + ofs < 24.2 or start + ofs > 31:
            continue
        for j, n in enumerate(chord):
            key(start + ofs + 0.008 * j, n, d, 0.094 * amp * vol, (j - 1.5) * 0.23)
    for ofs, n in melody:
        bell(start + ofs, n, 0.53, 0.117 * vol, 0.21)
for stamp, n, pan in [
    (6.2, 76, 0.1),
    (16 + 14.2 * 6.65 / 30, 71, 0.55),
    (16 + 18.2 * 6.65 / 30, 71, -0.56),
    (16 + 18.4 * 6.65 / 30, 69, -0.48),
    (16 + 20 * 6.65 / 30, 69, 0.47),
    (16 + 20.6 * 6.65 / 30, 72, 0.55),
    (16 + 27 * 6.65 / 30, 72, -0.55),
]:
    bell(stamp, n + 12, 0.49, 0.126, pan)
for i in range(13):
    tap(12 + 0.088 * i, 0.043, 0.6 - i / 10)
for a in [3.7, 7.72, 11.74, 15.75, 25.65]:
    sweep(a, 0.42, 0.049)
bell(23, 81, 1.2, 0.14, -0.23, True)
bell(23.32, 76, 1.23, 0.147, 0.27, True)
for j, n in enumerate([53, 57, 62, 67, 72]):
    key(31 + 0.014 * j, n, 0.52, 0.114, (j - 2) * 0.18)
bass(31, 29, 0.69)
# Small-room reflections and a soft master bus.
for j in range(2):
    t = time(0.76)
    ir = rng.normal(size=len(t)) * np.exp(-8 * t) * np.minimum(1, t / 0.055)
    ir[:630] = 0
    ir = sp.sosfilt(sp.butter(2, 5600, fs=R, output="sos"), ir)
    ir /= np.linalg.norm(ir)
    mix[:, j] += sp.fftconvolve(room[:, j], ir)[: len(mix)] * 0.71
mix = sp.sosfilt(sp.butter(2, 38, fs=R, output="sos", btype="highpass"), mix, axis=0)
mix = 0.91 * np.tanh(mix * 1.83) * shape(time(32), 0.002, 0.07)[:, None]
wavfile.write("tmp/film/music.wav", R, np.array(mix * 32767, dtype=np.int16))
