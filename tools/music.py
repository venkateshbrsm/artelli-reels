"""Synthesised, royalty-free upbeat background music for reels (numpy + ffmpeg)."""
import os, subprocess, sys
import numpy as np

SR = 44100
PROGS = [[0, 7, 9, 5], [0, 9, 5, 7], [9, 5, 0, 7], [0, 5, 9, 7]]  # semitone roots (I V vi IV style)
MINOR = {9}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a=0.005, d=0.15):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def tone(f, n, kind="pluck"):
    t = np.arange(n) / SR
    if kind == "bass":
        w = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
        return w * env(n, 0.005, 0.25)
    w = (np.sign(np.sin(2 * np.pi * f * t)) * 0.25 + np.sin(2 * np.pi * f * t) * 0.75
         + 0.3 * np.sin(2 * np.pi * f * 2.003 * t))
    return w * env(n, 0.004, 0.18)


def make_track(dur, seed, path):
    rng = np.random.default_rng(seed)
    bpm = int(rng.integers(108, 126))
    key = int(rng.integers(0, 12))
    prog = PROGS[int(rng.integers(0, len(PROGS)))]
    beat = 60.0 / bpm
    total = int((dur + 1) * SR)
    out = np.zeros(total)

    def put(buf, start, sig, g):
        s = int(start * SR)
        e = min(total, s + len(sig))
        if s < total:
            buf[s:e] += sig[: e - s] * g

    nbeats = int((dur + 1) / beat) + 1
    for b in range(nbeats):
        t0 = b * beat
        bar = (b // 4) % 4
        root = 48 + key + prog[bar]
        third = 3 if prog[bar] in MINOR else 4
        chord = [root, root + third, root + 7]
        # kick
        kn = int(0.18 * SR)
        tk = np.arange(kn) / SR
        kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 14)
        put(out, t0, kick, 0.9)
        # snare/clap on 2 and 4
        if b % 2 == 1:
            sn = int(0.12 * SR)
            clap = rng.standard_normal(sn) * np.exp(-np.arange(sn) / SR * 28)
            put(out, t0, clap, 0.28)
        # hats on 8ths
        for h in (0, 0.5):
            hn = int(0.04 * SR)
            hat = np.diff(rng.standard_normal(hn + 1)) * np.exp(-np.arange(hn) / SR * 90)
            put(out, t0 + h * beat, hat, 0.22 if h == 0 else 0.14)
        # bass on 8ths
        for h in (0, 0.5):
            put(out, t0 + h * beat, tone(hz(root - 12), int(0.3 * beat * SR * 2), "bass"), 0.5 if h == 0 else 0.35)
        # arpeggio on 16ths
        for q in range(4):
            note = chord[(b * 4 + q) % 3] + (12 if (b * 4 + q) % 4 == 3 else 0) + 12
            put(out, t0 + q * beat / 4, tone(hz(note), int(0.25 * SR)), 0.22)
        # pad once per bar
        if b % 4 == 0:
            pn = int(4 * beat * SR)
            tt = np.arange(pn) / SR
            pad = sum(np.sin(2 * np.pi * hz(n + 12) * tt) for n in chord) / 3
            pad *= np.minimum(tt / 0.3, 1) * np.minimum((4 * beat - tt) / 0.3, 1)
            put(out, t0, pad, 0.18)
    out = out[: int(dur * SR)]
    fi, fo = int(0.3 * SR), int(1.8 * SR)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.8
    pcm = (out * 32767).astype("<i2")
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def add_music(video, seed):
    """Replace/attach audio on `video` in place with a synthesised track."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                         capture_output=True, text=True, check=True).stdout.strip()
    dur = float(out)
    wav = video[:-4] + ".music.wav"
    tmp = video[:-4] + ".part.mp4"
    make_track(dur, seed, wav)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.rename(tmp, video)
    os.remove(wav)


if __name__ == "__main__":
    add_music(sys.argv[1], int(sys.argv[2]))
