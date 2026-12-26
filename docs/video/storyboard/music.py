"""Original background music, soft piano over slow pads: python music.py  ->  media/sound/music.wav

Each scene gets a whole number of bars, so every new scene starts on a new chord.
"""
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, oaconvolve, sosfilt

HERE = Path(__file__).resolve().parent
SR, BAR = 48000, 4.6
rng = np.random.default_rng(7)

# chords as MIDI notes: bass, then the notes the piano may use
C = {"D": (38, [57, 62, 64, 66, 69, 74]), "Bm": (35, [54, 59, 62, 66, 69, 73]), "G": (43, [55, 59, 62, 66, 69, 74]),
     "A": (45, [57, 61, 64, 69, 71, 76]), "Em": (40, [55, 59, 64, 66, 71, 74]), "F#m": (42, [57, 61, 64, 66, 69, 73]),
     "Gm": (43, [55, 58, 62, 65, 70, 74]), "D/F#": (42, [57, 62, 64, 66, 69, 74]), "Asus": (45, [57, 62, 64, 69, 71, 74])}
WARM, SAD, OPEN, BUILD = ["D", "G", "Bm", "A"], ["Bm", "G", "Em", "F#m"], ["G", "D/F#", "Em", "Asus"], ["Bm", "G", "D", "Asus"]
# per scene: chords, notes per bar, loudness
PLAN = [(OPEN, 3, .8), (WARM, 6, 1), (WARM, 6, 1), (BUILD, 6, 1), (SAD, 3, .9), (SAD, 4, .9), (OPEN, 6, 1), (OPEN, 8, 1.05),
        (SAD, 4, .9), (BUILD, 8, 1.1), (WARM, 6, 1), (BUILD, 8, 1.1), (OPEN, 4, 1)]
SHAPES = {3: [0, 2, 4], 4: [0, 2, 4, 3], 6: [0, 2, 3, 5, 4, 2], 8: [0, 2, 3, 5, 4, 3, 2, 3]}


@lru_cache(None)
def piano(m):
    f, t = 440 * 2 ** ((m - 69) / 12), np.arange(int(SR * 6)) / SR
    y = np.zeros_like(t)
    for k in range(1, 9):
        fk = f * k * np.sqrt(1 + 4e-4 * k * k)
        if fk < 5000:
            for cents in (-1.2, 1.1):  # two strings, slightly apart: a slow shimmer
                y += np.exp(-1.05 * (k - 1)) * np.exp(-t * (0.55 + 0.35 * k) * (f / 260) ** 0.5) * np.sin(2 * np.pi * fk * 2 ** (cents / 1200) * t + rng.uniform(0, 6))
    y *= np.clip(t / 0.012, 0, 1) * np.clip((6 - t) / 0.5, 0, 1)
    return y * 0.25


def pad(m, dur):
    f, t = 440 * 2 ** ((m - 69) / 12), np.arange(int(SR * dur)) / SR
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.8
    out = []
    for side in (-1, 1):
        y = sum(np.sin(2 * np.pi * f * k * 2 ** (side * c / 1200) * t + rng.uniform(0, 6)) / k ** 2.2 for k in (1, 2, 3) for c in (2.5, 5))
        out.append(y * env * (1 + 0.15 * np.sin(2 * np.pi * 0.13 * t + side)))
    return np.array(out)


def put(buf, y, at, left=1.0, right=1.0):
    i = int(at * SR)
    y = np.atleast_2d(y)[:, :max(0, buf.shape[1] - i)]
    buf[0, i:i + y.shape[1]] += y[0] * left
    buf[1, i:i + y.shape[1]] += y[-1] * right


def lengths():
    return [float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", str(HERE / f"previews/scene{n:02d}.mp4")])) for n in range(13)]


def main():
    size = lengths()
    dry = np.zeros((2, int(sum(size) * SR)))
    start = 0.0
    for n, (length, (chords, notes, loud)) in enumerate(zip(size, PLAN)):
        bars = max(2, round(length / BAR))
        bar = length / bars
        for b in range(bars):
            last = n == 12 and b >= bars - 2
            bass, tones = C["D" if last else chords[b % 4]]
            at = start + b * bar
            for m, g in [(bass, .10), (bass + 12, .05), (tones[1], .035), (tones[2], .03), (tones[4], .02)]:
                put(dry, pad(m, bar * 1.7) * g * loud, max(0, at - bar * .25))
            put(dry, piano(bass + 12) * .5 * loud, at)
            if last and b == bars - 1:
                continue
            shape = SHAPES[notes]
            for i, s in enumerate(shape):
                if i and rng.random() < 0.16:  # leave some air
                    continue
                m = tones[s] + (12 if b % 4 == 3 and i == len(shape) - 1 else 0)
                pan = (m - 66) / 40
                put(dry, piano(m) * loud * (.55 if i else .7) * rng.uniform(.75, 1), at + i * bar / notes + rng.uniform(0, .018), 1 - pan, 1 + pan)
        start += length
    t = np.arange(int(SR * 4.5)) / SR
    low = butter(2, [120, 3200], "band", fs=SR, output="sos")
    wet = np.array([oaconvolve(dry[c], sosfilt(low, rng.standard_normal(len(t)) * np.exp(-t * 1.5) * np.clip(t / .02, 0, 1)))[:dry.shape[1]] for c in (0, 1)])
    y = dry + wet * 0.55 * np.sqrt(np.mean(dry ** 2) / np.mean(wet ** 2))
    y = sosfilt(butter(2, 45, "high", fs=SR, output="sos"), y)
    y = sosfilt(butter(1, 3500, "low", fs=SR, output="sos"), y)
    tt = np.arange(y.shape[1]) / SR
    y *= np.clip(tt / 2.5, 0, 1) * np.clip((tt[-1] - tt) / 4, 0, 1)
    wavfile.write(HERE / "media/sound/music.wav", SR, (y / np.abs(y).max() * .7).T.astype(np.float32))


main()
