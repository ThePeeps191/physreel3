"""Offenbach, Infernal Galop. 48 kHz sample score and mechanical effects."""

import numpy as np
from scipy import signal
import subprocess
from pathlib import Path
from functools import lru_cache
from physics import DUR

R = 48000
n = round(DUR * R)
rng = np.random.default_rng(37)
music = np.zeros((n, 2))
fx = np.zeros_like(music)


def time(d):
    return np.arange(round(R * d)) / R


def gain(a):
    if a.ndim == 2:
        a = np.mean(a * a, axis=1)
    else:
        a = a * a
    return np.sqrt(
        signal.fftconvolve(a, np.ones(4800) / 4800, mode="same").max() + 1e-12
    )


def place(track, a, t, g=1, pan=0):
    a = np.asarray(a)
    if a.ndim == 1:
        a = np.stack([a, np.roll(a, 13)], axis=1)
    i = round(t * R)
    if i < 0:
        a = a[-i:]
        i = 0
    a = a[: n - i]
    track[i : i + len(a)] += a * g * np.sqrt([1 - pan, 1 + pan])


def norm(a):
    return a / gain(a)


@lru_cache(None)
def sample(pitch, note):
    path = Path(f"out/notes/{pitch}_{note}.raw")
    if path.exists():
        a = np.fromfile(path, np.float32).reshape(-1, 2).astype(float)
    else:
        near = min(
            [
                int(p.stem.split("_")[1])
                for p in Path("out/notes").glob(str(pitch) + "_*.raw")
            ],
            key=lambda m: abs(note - m),
        )
        a = sample(pitch, near)
        a = signal.resample(a, int(len(a) * 2 ** ((near - note) / 12)))
    return norm(a)


def play(at, pitch, note, level, pan=0, gate=0.45):
    a = sample(pitch, note)
    t = np.arange(len(a)) / R
    v = np.exp(-30 * np.maximum(0, t - gate))
    place(music, a * v[:, None], at, level, pan)


def noise(t, low, high):
    return signal.sosfilt(
        signal.butter(3, [low, high], btype="band", fs=R, output="sos"),
        rng.standard_normal(len(t)),
    )


def tone(f, t):
    return np.sin(2 * np.pi * np.cumsum(f * np.ones_like(t)) / R)


def drum(at, kind, vol=1, pan=0):
    t = time(0.6)
    if kind == "kick":
        a = tone(48 + 117 * np.exp(-t * 29) + 300 * np.exp(-t * 300), t)
        a = np.tanh(1.95 * a) * np.exp(-t * 11) + noise(t, 1200, 6800) * np.exp(
            -t * 232
        )
    if kind == "snare":
        a = 0.72 * tone(195 + 100 * np.exp(-t * 46), t) * np.exp(-t * 25) + noise(
            t, 890, 11640
        ) * np.exp(-t * 16)
        a += 0.4 * np.roll(a, 740) + 0.26 * np.roll(a, 1350)
    if kind == "hat":
        a = noise(t, 7200, 15300) * np.exp(-t * 35)
    if kind == "crash":
        a = noise(t, 4000, 15000) * np.exp(-t * 6)
    if kind == "wood":
        a = (tone(713, t) + 0.64 * tone(1046, t) + noise(t, 1340, 8800)) * np.exp(
            -t * 58
        )
    place(music, norm(a), at, vol, pan)


def bass(at, root, d, level):
    t = time(d)
    a = tone(440 * 2 ** ((root - 69) / 12) * (1 + 0.18 * np.exp(-t * 46)), t)
    a = np.tanh(2 * a + 1.6 * np.roll(a, 104) ** 2 - 0.8)
    a = signal.sosfilt(signal.butter(2, 38, fs=R, btype="high", output="sos"), a)
    place(
        music,
        norm(a) * np.minimum(1, t / 0.008) * np.minimum(1, (d - t) / 0.06),
        at,
        level,
    )


def squeak(at, note, d, vol):
    t = time(d)
    f = 440 * 2 ** ((note - 69) / 12)
    f = f * (
        1 + 0.014 * np.sin(t * 44) + 0.018 * np.sin(t * 79) - 0.125 * np.exp(-t * 58)
    )
    a = (
        tone(f, t)
        + 0.45 * tone(2 * f, t)
        + 0.22 * tone(3 * f, t)
        + noise(t, 1500, 6600) * 0.2
    )
    a *= np.minimum(1, t * 100) * np.minimum(1, (d - t) * 27)
    place(music, norm(a), at, vol, 0.15)


def effect(name, t, lev, skip=0, speed=1, dur=5, pan=0):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            "assets/sfx/" + name + ".wav",
            "-ac",
            "2",
            "-ar",
            "48000",
            "-f",
            "f32le",
            "-",
        ]
    )
    a = np.frombuffer(raw, np.float32).reshape(-1, 2)
    a = signal.resample(a, int(len(a) / speed))[: int(R * dur)]
    a = (
        norm(a)
        * np.clip(np.arange(len(a))[::-1] / (R * min(0.12, dur * 0.22)), 0, 1)[:, None]
    )
    place(fx, a, t - skip / speed, lev, pan)


# Can-can in G, two eight-bar statements at 160 bpm, then a 200 bpm chase.
# A rest within a held phrase lets the original GM note decay.
theme = [
    0,
    None,
    None,
    None,
    2,
    5,
    4,
    2,
    7,
    None,
    7,
    None,
    7,
    9,
    4,
    5,
    2,
    None,
    2,
    None,
    2,
    5,
    4,
    2,
    0,
    12,
    11,
    9,
    7,
    5,
    4,
    2,
]
alt = theme[:24] + [0, 7, 2, 4, 0, None, -5, None]
for i in range(112):
    big = i >= 64
    d = 0.15 if big else 0.1875
    at = (13.2 + (i - 64) * d) if big else 1.2 + i * d
    tune = alt if i // 32 == 1 else theme
    nt = tune[i % 32]
    g = 1 if i % 4 == 0 else 0.9 if i % 2 == 0 else 0.78
    k = i % 32
    dom = 4 <= k < 8 or 16 <= k < 24 or 28 <= k < 32
    if 56 <= i < 64:
        dom = i in (58, 59, 62, 63)
    root = 38 if dom else 43
    if k % 4 == 0:
        play(at, 58, root, 0.88, 0.04, d * 0.81)
        play(at, 45, root, 0.77, -0.23, d)
        if i > 27:
            play(at, 47, root, 0.34, 0.24)
        if big:
            bass(at, root - 12, 0.45, 0.87)
    if k % 4 == 2:
        for note in [57, 60, 66] if dom else [55, 59, 62]:
            play(at, 45, note, 0.38, -0.27, d * 0.68)
            if i >= 32:
                play(at, 71, note, 0.18, 0.32, 0.093)
        drum(at, "wood", 0.22, 0.27)
    if nt is not None:
        pitch = 67 + nt
        duration = (3.82 if k == 0 else 1.70 if k in [8, 10, 16, 18] else 0.82) * d
        play(at, 71, pitch, 1.01 * g, -0.19, duration)
        play(at + 0.003, 45, pitch, 0.61 * g, 0.26, duration)
        if i < 32:
            play(at, 70, pitch - 12, 0.76 * g, -0.22, duration)
        if i >= 16:
            play(at + 0.006, 13, pitch, 0.48 * g, 0.39, duration)
        if i >= 32:
            play(at - 0.014, 40, pitch, 0.55 * g, -0.31, duration)
        if i >= 48:
            play(at + 0.005, 72, pitch + 12, 0.41 * g, 0.13, duration)
        if big:
            play(at - 0.012, 61, pitch - 12, 0.65 * g, -0.08, duration)
            if i % 4 == 0:
                play(at, 61, pitch, 0.54, -0.31, 0.19)
    if k % 8 == 0 or (big and k % 8 in (3, 6)):
        drum(at, "kick", 1.09 if big else 0.8)
    if k % 8 == 4 and i >= 16:
        drum(at, "snare", 0.6 if big else 0.35)
    if i % 2 == 0:
        drum(at, "hat", 0.15 if big else 0.1, 0.32)
    if big and i % 8 == 7:
        for j in range(3):
            drum(at + j * d / 3, "hat", 0.21, 0.28)
    if i >= 96:
        for j in range(2):
            drum(at + j * d * 0.5, "snare", 0.13 + 0.016 * (i - 96), 0.21)
    if i >= 64 and k == 0:
        for j, off in enumerate([4, 5, 6]):
            play(at - 0.127 + j * 0.043, 72, 67 + off, 0.47, 0.34, 0.041)
# A one-second descending excerpt for the cold open.
for j, k in enumerate([12, 11, 9, 7, 5, 4, 2, 0]):
    at = 0.127 * j
    for p in (40, 61, 71):
        play(at, p, 67 + k, 0.66, 0, 0.121)
    if j % 2 == 0:
        drum(at, "kick", 1.1)
for at in [0, 1.2, 8.7, 11.7, 13.2, 16.8, 18.0]:
    drum(at, "crash", 0.31)
for at, level in [
    (0, 1.5),
    (4.2, 0.78),
    (7.2, 0.87),
    (8.7, 1.23),
    (11.7, 0.9),
    (13.2, 1.17),
    (16.8, 1.49),
    (18, 0.97),
    (19.40, 1.18),
]:
    effect("vine-boom", at, level, 0.05, 1.08, 0.82)
effect("record-scratch", 1.03, 1.5, 0.02, 1.56, 0.37)
effect("ding", 2.08, 0.73, 0.12, 1.41, 0.48)
effect("bruh", 9.04, 1.52, 0.01, 1.02, 0.93)
effect("windows-xp-error", 18.22, 0.83, 0.06, 1.11, 0.88)
effect("vine-boom", 18.61, 0.82, 0.05, 1.37, 0.56)

# Sliding wheels, a twang, then the onset of the jet.
for at in (2.7, 5.7, 7.2, 8.7, 13.2, 15.6, 18, 22.40):
    t = time(0.36)
    place(
        fx, norm(noise(t, 165, 5890) * np.sin(np.pi * t / 0.36) ** 3), at - 0.168, 0.49
    )
for at in [5.7, 7.2]:
    t = time(0.52)
    place(
        fx,
        norm(
            tone(362 + 152 * np.sin(78 * t) * np.exp(-4 * t) - 222 * t, t)
            * np.exp(-6 * t)
        ),
        at,
        0.71,
    )
t = time(2.61)
place(
    fx,
    norm(noise(t, 410, 6700) * np.minimum(1, t * 17) * np.exp(-t * 1.66)),
    10.2,
    0.73,
    -0.42,
)
for j in range(29):
    at = 11.7 + 0.11 * j
    t = time(0.115)
    place(
        fx, norm((noise(t, 130, 4400) + tone(468, t)) * np.exp(-69 * t)), at, 0.34, -0.3
    )
for at in [14.4, 15.6, 16.8]:
    t = time(0.41)
    place(
        fx, norm(tone(1790 * np.exp(-7 * t) + 193, t) * np.exp(-8 * t)), at, 0.76, 0.31
    )
# Paper rush, then four increasingly urgent clicks in a dry room.
t = time(1.41)
place(
    fx,
    norm(noise(t, 755, 7600) * np.sin(t * 27) ** 6 * np.sin(np.pi * t / 1.41)),
    18.04,
    0.42,
)
for j in range(4):
    at = 20.4 + 0.225 * j
    t = time(0.168)
    f = [449, 528, 673, 813][j]
    a = (
        noise(t, 380, 7000) * np.exp(-81 * t)
        + tone(f, t) * np.exp(-46 * t)
        + 0.5 * tone(2.42 * f, t) * np.exp(-34 * t)
    )
    place(fx, norm(a), at, 0.80 + 0.11 * j)
t = time(0.34)
place(
    fx,
    norm(
        (noise(t, 2000, 9000) + 0.22 * tone(1109 - 125 * np.sin(t * 26), t))
        * np.sin(np.pi * t / 0.34) ** 0.5
    ),
    21.20,
    0.71,
)
# Rubber stamp. Pause on the ban before the match cut to the tray.
t = time(0.31)
place(
    fx,
    norm((noise(t, 110, 2700) + tone(177 - 212 * t, t)) * np.exp(-24 * t)),
    21.733,
    1.53,
)
effect("vine-boom", 21.733, 1.62, 0.05, 1.19, 0.73)
t = time(0.32)
place(fx, norm(noise(t, 800, 9400) * np.sin(np.pi * t / 0.32) ** 2), 22.29, 0.82)
# Launch and detonation on source frames 16 and 21.
t = time(0.32)
place(
    fx,
    norm(
        (noise(t, 180, 6200) + 0.17 * tone(658 + 841 * t, t))
        * np.sin(np.pi * t / 0.32) ** 3
    ),
    23.108,
    1.23,
    -0.36,
)
effect("fah", 23.35, 0.90, 0.13, 1.13, 1.05)
blast = 23.45
effect("vine-boom", blast, 1.87, 0.05, 1.02, 1.54)
for pan in [-0.86, 0.86]:
    t = time(1.55)
    air = (
        noise(t, 1000, 13600) * np.exp(-t * 14)
        + noise(t, 160, 1700) * np.exp(-t * 3.45) * 1.6
    )
    rumble = noise(t, 48, 177) * np.exp(-t * 1.9)
    impact = (
        air + 6 * rumble + 0.19 * tone(102 + 131 * np.exp(-67 * t), t) * np.exp(-8 * t)
    )
    place(fx, norm(impact), blast, 1.69, pan)
    for i in range(11):
        t = time(0.14)
        crack = (tone(rng.uniform(1400, 3800), t) + 3 * noise(t, 1011, 9390)) * np.exp(
            -t * 77
        )
        place(fx, norm(crack), blast + rng.uniform(0.09, 1.17), 0.32, pan)
# Rejoin the opening descending Can-Can figure after the bass decay.
for i, k in enumerate([0, 4, 7, 9]):
    at = 24.49 + i * 0.127
    squeak(at, 67 + k, 0.126, 0.65)
    play(at, 58, 43 + k, 0.46)
    drum(at, "wood", 0.34)
for ch in range(2):
    t = time(0.48)
    h = rng.standard_normal(len(t)) * np.exp(-t * 9) * np.minimum(t * 60, 1)
    music[:, ch] += signal.fftconvolve(music[:, ch], h / np.linalg.norm(h))[:n] * 0.146
clock = time(DUR)
music *= np.interp(
    clock,
    [
        0,
        1.18,
        1.2,
        8.94,
        9.06,
        9.8,
        10.2,
        13.19,
        13.2,
        17.99,
        18.17,
        18.87,
        19.38,
        20.33,
        20.399,
        24.43,
        24.49,
        25.0,
    ],
    [
        0.81,
        0.81,
        1,
        1,
        0.37,
        0.45,
        1,
        1,
        0.82,
        0.76,
        0.46,
        0.51,
        0.77,
        0.88,
        0,
        0,
        1.0,
        1.0,
    ],
)[:, None]
mix = music + 0.96 * fx
mix = signal.sosfilt(
    signal.butter(2, 34, fs=R, btype="high", output="sos"), mix, axis=0
)
mix = np.tanh(0.194 * mix) * 0.726
mix *= (np.clip(clock / 0.006, 0, 1) * np.clip((DUR - clock) / 0.058, 0, 1))[:, None]
subprocess.run(
    [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "f32le",
        "-ac",
        "2",
        "-ar",
        str(R),
        "-i",
        "-",
        "-c:a",
        "pcm_s24le",
        "out/mix.wav",
    ],
    input=mix.astype(np.float32).tobytes(),
    check=True,
)
