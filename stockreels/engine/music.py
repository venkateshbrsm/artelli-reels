"""Original background music, synthesised here with numpy (no third-party recording, so no licence to clear).

Two moods: "calm" (soft piano-like plucks over warm pads, for SAY SkillUp) and "upbeat" (for Artelli Digital).
Each reel gets a different seed, so tracks don't repeat.
"""
import sys, wave
import numpy as np

SR = 48000


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def _pluck(f, n, bright=0.35):
    t = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * t) + bright * np.sin(4 * np.pi * f * t) * np.exp(-t * 6) + 0.12 * np.sin(6 * np.pi * f * t) * np.exp(-t * 9)
    return w * _env(n, 0.006, 0.55)


def _pad(freqs, n):
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.12):
            s += np.sin(2 * np.pi * f * (1 + det / 100) * t)
    s /= (len(freqs) * 3)
    a = int(0.6 * SR)
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-a:] = np.linspace(1, 0, a)
    return s * e


def make_track(dur, seed, path, mood="calm"):
    rng = np.random.default_rng(seed)
    key = int(rng.integers(0, 12))
    progs = [[0, 9, 5, 7], [0, 5, 9, 7], [9, 5, 0, 7], [0, 7, 9, 5]]
    prog = progs[int(rng.integers(0, len(progs)))]
    bpm = int(rng.integers(84, 96)) if mood == "calm" else int(rng.integers(108, 124))
    beat = 60.0 / bpm
    total = int((dur + 2) * SR)
    L = np.zeros(total)
    R = np.zeros(total)

    def put(sig, start, gl, gr):
        s = int(start * SR)
        e = min(total, s + len(sig))
        if s < total:
            L[s:e] += sig[: e - s] * gl
            R[s:e] += sig[: e - s] * gr

    nbars = int((dur + 2) / (4 * beat)) + 1
    for bar in range(nbars):
        t0 = bar * 4 * beat
        deg = prog[bar % 4]
        root = 48 + key + deg
        third = 3 if deg == 9 else 4
        chord = [root, root + third, root + 7]
        put(_pad([hz(n + 12) for n in chord], int(4 * beat * SR) + int(0.6 * SR)), t0, 0.22, 0.22)
        put(_pluck(hz(root - 12), int(2 * beat * SR), 0.1), t0, 0.35, 0.35)
        put(_pluck(hz(root - 12), int(2 * beat * SR), 0.1), t0 + 2 * beat, 0.28, 0.28)
        steps = 8 if mood == "calm" else 16
        for q in range(steps):
            if mood == "calm" and rng.random() < 0.25:
                continue
            note = chord[(q * 2 + bar) % 3] + 24 + (12 if q % 7 == 6 else 0)
            pan = 0.35 + 0.3 * ((q % 3) / 2)
            g = 0.16 if mood == "calm" else 0.12
            put(_pluck(hz(note), int(0.9 * SR)), t0 + q * 4 * beat / steps, g * (1 - pan) * 2, g * pan * 2)
        if mood == "upbeat":
            for b in range(4):
                tb = t0 + b * beat
                kn = int(0.18 * SR)
                tk = np.arange(kn) / SR
                put(np.sin(2 * np.pi * (48 + 80 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 14), tb, 0.6, 0.6)
                if b % 2 == 1:
                    sn = int(0.12 * SR)
                    put(rng.standard_normal(sn) * np.exp(-np.arange(sn) / SR * 30), tb, 0.12, 0.12)
                hn = int(0.03 * SR)
                put(np.diff(rng.standard_normal(hn + 1)) * np.exp(-np.arange(hn) / SR * 90), tb + beat / 2, 0.07, 0.09)
        else:
            # soft shaker on the off-beats keeps it moving without drums
            for b in range(4):
                hn = int(0.05 * SR)
                put(np.diff(rng.standard_normal(hn + 1)) * np.exp(-np.arange(hn) / SR * 60), t0 + b * beat + beat / 2, 0.035, 0.045)

    n = int(dur * SR)
    out = np.stack([L[:n], R[:n]])
    # simple room: a few short echoes
    for d, g in ((0.031, 0.18), (0.047, 0.14), (0.089, 0.1)):
        k = int(d * SR)
        out[:, k:] += out[:, :-k] * g
    fi, fo = int(0.4 * SR), int(2.2 * SR)
    out[:, :fi] *= np.linspace(0, 1, fi)
    out[:, -fo:] *= np.linspace(1, 0, fo)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.7
    pcm = (out.T * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    make_track(float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "calm")
