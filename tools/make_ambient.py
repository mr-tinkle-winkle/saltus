"""Synthesises the Rest sounds into saltus/sounds/rest (needs numpy).  Loops are cross-faded so they have no seam."""
import wave
from pathlib import Path

import numpy as np

RATE, OUT = 22050, Path(__file__).resolve().parent.parent / "saltus" / "sounds" / "rest"
rng = np.random.default_rng(5)


def save(name, x, peak, tail=0.0):
    x = x / np.abs(x).max() * peak
    x = np.concatenate([x, np.zeros(int(tail * RATE))])
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes((x * 32000).astype("<i2").tobytes())


def shaped(n, gain):
    """Noise with a given spectrum.  Made in the frequency domain, so it loops perfectly by itself."""
    f = np.fft.rfftfreq(n, 1 / RATE)
    s = np.fft.rfft(rng.standard_normal(n)) * gain(np.maximum(f, 1))
    s[0] = 0
    return np.fft.irfft(s, n)


def struck(f0, partials, secs):
    t = np.arange(int(secs * RATE)) / RATE
    x = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f0 * r * t) for r, a, d in partials)
    return x * np.minimum(1, t / .004) * np.minimum(1, (secs - t) / .4)


n = 12 * RATE
t = np.arange(n) / RATE
save("bell", struck(220, [(1, 1, 3.2), (1.003, .6, 3.0), (2.76, .5, 1.6), (5.4, .22, .8), (8.9, .1, .35)], 8), .6, .12)
save("chime", struck(660, [(1, 1, .7), (2.76, .3, .3), (5.4, .1, .12)], 2.2), .35, .12)
save("brown", shaped(n, lambda f: 1 / np.maximum(f, 30)), .5)
rain = shaped(n, lambda f: np.where(f < 400, f / 400, 1) / (1 + (f / 5000) ** 2))
rain /= np.abs(rain).max()
for _ in range(900):                                       # drops, wrapped round the loop's end
    k, m = rng.integers(0, n), int(RATE * .012)
    d = np.sin(2 * np.pi * rng.uniform(1500, 4500) * np.arange(m) / RATE) * np.exp(-np.arange(m) / (RATE * .003)) * rng.uniform(.05, .5)
    rain[(k + np.arange(m)) % n] += d
save("rain", rain, .45)
whole = lambda f: round(f * 12) / 12                        # noqa: E731  whole cycles in 12 s
drone = sum(a * np.sin(2 * np.pi * whole(f) * t + p) * (1 + .35 * np.sin(2 * np.pi * k / 12 * t + p)) for f, a, k, p in
            ((110, 1, 1, 0), (110.5, .7, 2, 1), (165, .55, 1, 2), (220, .35, 3, .5), (277.2, .14, 2, 3)))
save("drone", drone, .4)
