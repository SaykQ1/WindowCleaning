"""Sound effects for WindowCleaning, synthesised (no samples, so no licence questions: ours, CC0).
Run: python Tools/audio/make_sfx.py   (needs numpy)  ->  Tools/audio/out/*.wav, 48 kHz mono 16-bit.
Imported by Tools/build/09_audio.py. Cartoon / toy look, so the sounds are clean and a little bouncy, not realistic.

S_Scrub         1.0 s loop  wet rubber on glass: band-passed swish strokes + small squeaks (played while scrubbing)
S_GondolaMotor  2.0 s loop  electric hoist hum + gear whine (pitch follows the lift speed)
S_GondolaStop   one-shot    soft clunk when the lift stops
S_ZoneClear     one-shot    bright four-note bell fanfare (a zone is finished)
S_Note          one-shot    paper flick + soft two-note chime (the owner's note card)
S_Find          one-shot    magic sparkle glissando (a mystery window is found)
S_WindGust      3.0 s       whoosh that swells and fades (wind gust starts)
S_Locked        one-shot    low double boop (the gondola is locked above this zone)
"""
import os
import wave

import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
rng = np.random.default_rng(11)


def t_(sec):
    return np.arange(int(sec * SR)) / SR


def onepole_lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):            # short files: a plain loop is fine here
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def bandpass(x, lo, hi):
    return onepole_lp(x, hi) - onepole_lp(x, lo)


def env_adsr(n, a, d, s, r):
    e = np.ones(n) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na, endpoint=False)
    e[na:na + nd] = np.linspace(1, s, nd, endpoint=False)
    e[n - nr:] *= np.linspace(1, 0, nr)
    return e


def bell(freq, dur, decay=2.5, partials=((1, 1), (2.76, 0.35), (5.4, 0.15), (8.9, 0.06))):
    t = t_(dur)
    y = sum(amp * np.sin(2 * np.pi * freq * k * t) * np.exp(-decay * k ** 0.5 * t) for k, amp in partials)
    return y * np.minimum(1, t * 400)


def place(buf, x, at):
    i = int(at * SR)
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n]


def loopify(y, fade=0.08):
    """Crossfade the tail into the head so the loop has no click."""
    n = int(fade * SR)
    head, tail = y[:n].copy(), y[-n:].copy()
    w = np.linspace(0, 1, n)
    y = y[:-n].copy()
    y[:n] = head * w + tail * (1 - w)
    return y


def norm(y, peak_db=-3.0):
    return y / (np.max(np.abs(y)) + 1e-9) * 10 ** (peak_db / 20)


def save(name, y):
    os.makedirs(OUT, exist_ok=True)
    pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(name, f"{len(y) / SR:.2f}s", "rms", round(float(np.sqrt(np.mean(y ** 2))), 3))


def scrub():
    dur = 1.08
    t = t_(dur)
    noise = bandpass(rng.standard_normal(len(t)), 900, 5200)
    strokes = 0.55 + 0.45 * np.sin(2 * np.pi * 2.0 * t) ** 2          # two wipes a second
    y = noise * strokes * 0.6
    for at, f0, f1 in ((0.18, 950, 1350), (0.66, 1100, 1500)):          # rubber squeaks
        tt = t_(0.09)
        f = np.linspace(f0, f1, len(tt))
        sq = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.hanning(len(tt))
        place(y, sq * 0.35, at)
    return norm(loopify(y), -8)


def motor():
    dur = 2.08
    t = t_(dur)
    hum = sum(a * np.sin(2 * np.pi * 100 * k * t) for k, a in ((1, 1), (2, 0.5), (3, 0.25), (4, 0.12)))
    whine = 0.25 * np.sin(2 * np.pi * 620 * t + 2 * np.sin(2 * np.pi * 3 * t))
    rattle = bandpass(rng.standard_normal(len(t)), 200, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 12 * t) ** 8) * 0.4
    return norm(loopify(hum * 0.6 + whine + rattle), -9)


def stop():
    t = t_(0.5)
    thump = np.sin(2 * np.pi * 70 * t * (1 - 0.3 * t)) * np.exp(-14 * t)
    clank = bell(410, 0.5, decay=9, partials=((1, 1), (2.3, 0.6), (3.9, 0.4))) * 0.5
    return norm(thump + clank, -6)


def fanfare():
    y = np.zeros(int(2.2 * SR))
    for at, f in ((0.0, 523.25), (0.12, 659.25), (0.24, 783.99), (0.40, 1046.5)):
        place(y, bell(f, 1.8, decay=2.2), at)
    place(y, bell(1567.98, 1.4, decay=3.0) * 0.4, 0.40)
    shimmer = bandpass(rng.standard_normal(len(y)), 4000, 9000) * np.exp(-3 * np.arange(len(y)) / SR) * 0.08
    return norm(y + shimmer, -3)


def note():
    y = np.zeros(int(1.4 * SR))
    flick = bandpass(rng.standard_normal(int(0.12 * SR)), 1500, 7000) * np.hanning(int(0.12 * SR))
    place(y, flick * 0.6, 0.0)
    place(y, bell(880.0, 1.2, decay=3.5) * 0.7, 0.10)
    place(y, bell(1318.5, 1.1, decay=3.5) * 0.6, 0.28)
    return norm(y, -6)


def find():
    y = np.zeros(int(1.8 * SR))
    for i, f in enumerate(np.geomspace(700, 2800, 9)):
        place(y, bell(f, 0.9, decay=5) * (0.5 + 0.05 * i), 0.055 * i)
    sparkle = bandpass(rng.standard_normal(len(y)), 5000, 11000) * np.exp(-2.5 * np.arange(len(y)) / SR) * 0.12
    return norm(y + sparkle, -4)


def gust():
    dur = 3.0
    t = t_(dur)
    sweep = 300 + 900 * np.sin(np.pi * t / dur) ** 2
    raw = rng.standard_normal(len(t))
    lo = onepole_lp(raw, 1200)
    y = lo - onepole_lp(lo, 150)
    y = y * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t + 1.0)) * np.sin(np.pi * t / dur) ** 1.5
    whistle = 0.06 * np.sin(2 * np.pi * np.cumsum(sweep) / SR) * np.sin(np.pi * t / dur) ** 3
    return norm(y + whistle, -5)


def locked():
    y = np.zeros(int(0.6 * SR))
    for at, f in ((0.0, 220), (0.2, 165)):
        tt = t_(0.16)
        b = (np.sign(np.sin(2 * np.pi * f * tt)) * 0.3 + np.sin(2 * np.pi * f * tt)) * env_adsr(len(tt), 0.005, 0.05, 0.6, 0.06)
        place(y, onepole_lp(b, 1800), at)
    return norm(y, -8)


if __name__ == "__main__":
    for name, fn in (("S_Scrub", scrub), ("S_GondolaMotor", motor), ("S_GondolaStop", stop), ("S_ZoneClear", fanfare),
                     ("S_Note", note), ("S_Find", find), ("S_WindGust", gust), ("S_Locked", locked)):
        save(name, fn())
