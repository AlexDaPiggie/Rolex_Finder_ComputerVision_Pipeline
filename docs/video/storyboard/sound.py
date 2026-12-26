"""Clean and level the voice of each scene: python sound.py [N ...]  ->  media/sound/sceneNN.wav

Noise is learned from the pauses of each scene and followed over time, so a heater that
fades out is removed only where it is heard. Every scene then gets its own gain to TARGET.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d, minimum_filter1d, uniform_filter
from scipy.signal import istft, stft

HERE = Path(__file__).resolve().parent
OUT = HERE / "media/sound"
SR, N, HOP = 48000, 2048, 512
TARGET = -18.0  # LUFS of the mono voice = -15 LUFS once it plays on both speakers
# voice/sceneN.m4a of these scenes is another take than the one the picture was timed to
FROM_PREVIEW = {0, 1, 3, 5}


def ff(*a):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *map(str, a)], capture_output=True, text=True, check=True).stderr


def loudness(path):
    t = ff("-i", path, "-af", "ebur128=peak=true", "-f", "null", "-")
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", t)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", t)[-1])


def pauses(x, words, frames):
    """Mark the STFT frames that hold no speech, from loudness and word times."""
    t = np.arange(frames) * HOP / SR
    p = np.array([np.mean(x[max(0, int(s * SR) - N // 2):int(s * SR) + N // 2] ** 2) for s in t])
    db = 10 * np.log10(p + 1e-12)
    quiet = gaussian_filter1d(db, 2) < np.percentile(db, 90) - 19
    inside = np.zeros(frames, bool)
    for _, a, b in words:
        # after a silence the listed start is too early, so only the end of a long word is trusted
        inside |= (t > max(a + 0.08, b - 0.4)) & (t < b - 0.08)
    q = quiet & ~inside
    run = np.flatnonzero(np.diff(np.r_[0, q, 0]))
    out = np.zeros(frames, bool)
    for a, b in zip(run[::2], run[1::2]):
        if b - a >= 12:  # at least 0.13 s
            out[a + 2:b - 2] = True
    return out


def denoise(x, words):
    _, _, z = stft(x, SR, nperseg=N, noverlap=N - HOP)
    p = np.abs(z) ** 2 + 1e-14
    q = pauses(x, words, p.shape[1])
    edge = np.flatnonzero(np.diff(np.r_[0, q, 0]))
    at, prof = [], []
    for a, b in zip(edge[::2], edge[1::2]):
        for c in np.array_split(np.arange(a, b), max(1, (b - a) // 40)):
            at.append(c.mean())
            prof.append(np.log(np.median(p[:, c], 1) / 0.69))  # median: word tails do not count
    prof = gaussian_filter1d(np.array(prof), 1.0, axis=1)
    f = np.arange(p.shape[1])
    noise = np.exp(np.array([np.interp(f, at, prof[:, k]) for k in range(p.shape[0])])) * 1.6
    # decision-directed Wiener filter, down to -20 dB
    g, prev, floor = np.empty_like(p), np.ones(p.shape[0]), 0.1
    for i in range(p.shape[1]):
        post = p[:, i] / noise[:, i]
        prior = 0.96 * prev + 0.04 * np.maximum(post - 1, 0)
        g[:, i] = np.maximum(prior / (1 + prior), floor)
        prev = g[:, i] ** 2 * post
    g = uniform_filter(g, (3, 3))
    # clicks and breaths in the pauses: 14 dB lower, with soft edges
    quiet = minimum_filter1d(q.astype(float), 5)
    g = g * 10 ** (-14 * gaussian_filter1d(quiet, 3) / 20)
    _, y = istft(z * g, SR, nperseg=N, noverlap=N - HOP)
    y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
    return y, q


def scene(n):
    video = HERE / f"previews/scene{n:02d}.mp4"
    src = video if n in FROM_PREVIEW else HERE.parent / f"voice/scene{n}.m4a"
    raw, tmp, out = OUT / f"raw{n:02d}.wav", OUT / f"clean{n:02d}.wav", OUT / f"scene{n:02d}.wav"
    # the sound is made exactly as long as the picture
    length = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", str(video)], text=True).strip()
    ff("-i", src, "-af", f"highpass=f=75,apad,atrim=end={length}", "-ac", 1, "-ar", SR, "-c:a", "pcm_f32le", raw)
    x = wavfile.read(raw)[1].astype(np.float64)
    y, q = denoise(x, json.loads((HERE.parent / f"voice/timing/scene{n}.json").read_text()))
    wavfile.write(tmp, SR, y.astype(np.float32))
    before = loudness(tmp)[0]
    level, makeup = TARGET - before, 0.0
    for _ in range(4):
        ff("-i", tmp, "-af", f"volume={level}dB,acompressor=threshold=-20dB:ratio=2:attack=10:release=200:knee=6,volume={makeup}dB,"
           f"aresample=192000,alimiter=limit=-2dB:attack=3:release=60:level=0,aresample={SR}", "-c:a", "pcm_f32le", out)
        now, peak = loudness(out)
        if abs(now - TARGET) < 0.1:
            break
        makeup += TARGET - now
    gain = level + makeup
    # filters drop or add a little at the end: exact length again, or the scenes after it drift
    z = wavfile.read(out)[1]
    print(f"  length was off by {len(z) / SR - float(length):+.3f} s")
    size = round(float(length) * SR)
    z = np.pad(z[:size], (0, max(0, size - len(z))))
    wavfile.write(out, SR, z)
    lev = lambda s, m: 10 * np.log10(np.median([np.mean(s[i * HOP:(i + 1) * HOP] ** 2) for i in np.flatnonzero(m) if (i + 1) * HOP <= len(s)]) + 1e-12)
    snr = [lev(s, ~q) - lev(s, q) for s in (x, z)]
    return f"scene {n:2d}: gain {gain:5.1f} dB -> {now:.1f} LUFS, peak {peak:.1f} dB; voice over noise {snr[0]:.0f} -> {snr[1]:.0f} dB; {length} s"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(scene, [int(a) for a in sys.argv[1:]] or range(13)):
            print(line, flush=True)
