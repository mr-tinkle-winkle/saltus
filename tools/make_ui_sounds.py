"""Synthesises each theme's interface sounds into saltus/sounds/ui/<theme> (needs numpy).
All themes say the same things in the same shapes: right goes up or rings, wrong goes down or thuds, and every
set is levelled to the same loudness, so changing theme never changes how loud or how clear the feedback is."""
import wave
from pathlib import Path

import numpy as np

R, OUT = 44100, Path(__file__).resolve().parent.parent / "saltus" / "sounds" / "ui"
rng = np.random.default_rng(11)
LOUD = dict(tap=.056, page=.056, back=.056, on=.056, off=.050, go=.090, right=.100, wrong=.100, done=.112, pr=.130)


# ---- the workshop
def T(d): return np.arange(int(d * R)) / R
def edge(x, a=.002, r=.01):
    n = len(x); e = np.ones(n); i, o = max(1, min(n // 3, int(a * R))), max(1, min(n // 2, int(r * R)))
    e[:i] = np.linspace(0, 1, i); e[-o:] *= np.linspace(1, 0, o)
    return x * e
def glide(f0, f1, d, decay=None, bend=.35, harm=(1,)):
    t = T(d); f = f1 + (f0 - f1) * np.exp(-t / (d * bend)); ph = 2 * np.pi * np.cumsum(f) / R
    return edge(sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm)) * np.exp(-t / (decay or d * .4)))
def sine(f, d, decay, harm=(1,)): return glide(f, f, d, decay, harm=harm)
def ring(f, parts, d): return edge(sum(a * np.exp(-T(d) / k) * np.sin(2 * np.pi * f * r * T(d) + r) for r, a, k in parts), .001, .03)
def noise(d, lo, hi, decay=None, a=.001):
    n = int(d * R); s = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / R)
    x = np.fft.irfft(s * np.exp(-np.clip(np.log(np.maximum(f, 1) / hi), 0, 9) ** 2 * 6 - np.clip(np.log(lo / np.maximum(f, 1)), 0, 9) ** 2 * 6), n)
    x /= np.abs(x).max()
    return edge(x * (np.exp(-T(d) / decay) if decay else np.sin(np.pi * np.linspace(0, 1, n)) ** 1.2), a)
def pluck(f, d, bright=.5, damp=.996):
    n, p = int(d * R), R / f; k = int(p); buf = rng.uniform(-1, 1, k); buf = bright * buf + (1 - bright) * (buf + np.roll(buf, 1) + np.roll(buf, 2)) / 3
    out = np.empty(n)
    for i in range(0, n, k):
        m = min(k, n - i); out[i:i + m] = buf[:m]; buf = damp * (.5 * buf + .5 * np.roll(buf, 1))
    return edge(out - out.mean(), .001, min(.08, d / 3))
def mix(*parts):
    """(start, sound, gain), ..."""
    out = np.zeros(max(int(s * R) + len(x) for s, x, _ in parts))
    for s, x, g in parts:
        i = int(s * R); out[i:i + len(x)] += x / np.abs(x).max() * g
    return out
def run(make, notes, step, gains=None): return mix(*[(i * step, make(f), (gains or [1] * 9)[i]) for i, f in enumerate(notes)])


def loudness(x):
    """A-weighted level of the loudest 60 ms."""
    w = int(.06 * R); x = np.pad(x, (0, max(0, w - len(x)))); f = np.maximum(np.fft.rfftfreq(w, 1 / R), 1) ** 2
    a = 1.2589 * 12194 ** 2 * f ** 2 / ((f + 20.6 ** 2) * np.sqrt((f + 107.7 ** 2) * (f + 737.9 ** 2)) * (f + 12194 ** 2))
    return max(np.sqrt(np.mean(np.fft.irfft(np.fft.rfft(x[i:i + w]) * a, w) ** 2)) for i in range(0, len(x) - w + 1, w // 4))


def save(theme, name, x):
    x = x * LOUD[name] / loudness(x)
    x = np.tanh(x / .8) * .8                                  # rounds off any spike instead of clipping it
    (OUT / theme).mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / theme / f"{name}.wav"), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", "")); w.writeframes((np.append(x, 0) * 32000).astype("<i2").tobytes())


THUD = lambda f=85, d=.22: glide(f * 2.2, f, d, d * .35, .12)
SETS = {}

# Plain: soft neutral tones
s = lambda f, d=.12, k=.04: sine(f, d, k, (1, .3, .12))
SETS["plain"] = dict(tap=s(620, .05, .012), page=run(lambda f: s(f, .06, .016), (520, 700), .045), back=run(lambda f: s(f, .06, .016), (700, 520), .045), on=s(820, .06, .018), off=s(520, .06, .018),
    go=run(s, (523, 784), .08), right=run(lambda f: s(f, .14, .05), (784, 1047), .055), wrong=run(lambda f: s(f, .18, .07), (262, 208), .08),
    done=run(lambda f: s(f, .4, .13), (659, 988), .1), pr=run(lambda f: s(f, .5, .16), (659, 831, 988, 1319), .09))

# Golgi: droplets under a microscope
d = lambda f, n=.09: glide(f * .62, f, n, n * .42, .25)
SETS["golgi"] = dict(tap=d(760, .06), page=run(d, (520, 780), .06), back=run(d, (780, 520), .06), on=d(980, .07), off=glide(700, 430, .08), go=run(d, (440, 620, 880), .07),
    right=run(lambda f: d(f, .13), (820, 1230), .07), wrong=glide(380, 170, .26, .11, .5), done=run(lambda f: d(f, .22), (520, 780, 1040), .1), pr=run(lambda f: d(f, .26), (520, 660, 780, 1040, 1560), .09))

# Strip chart: relays, a pen, a heart monitor
tick = mix((0, noise(.012, 1800, 5000, .004), 1), (0, sine(1700, .02, .005), .5)); beep = lambda f, n=.1: edge(np.sin(2 * np.pi * f * T(n)) + .15 * np.sin(6 * np.pi * f * T(n)), .004, .015)
SETS["strip"] = dict(tap=tick, page=noise(.16, 1500, 4200), back=noise(.13, 900, 2600), on=mix((0, tick, 1), (.035, tick, .8)), off=tick[::-1], go=mix((0, tick, .8), (.06, beep(880, .12), .8)),
    right=beep(988, .11), wrong=mix((0, beep(330, .09), 1), (.12, beep(330, .12), 1)), done=mix((0, beep(880), 1), (.16, beep(880), 1)), pr=mix((0, beep(784, .08), 1), (.11, beep(988, .08), 1), (.22, beep(1175, .08), 1), (.33, beep(1568, .22), 1)))

# Six pack: toggle switches and cabin chimes
clunk = lambda f=1: mix((0, noise(.02, 700 * f, 2600 * f, .006), 1), (.004, THUD(170 * f, .05), .9), (.03, noise(.01, 2500, 6000, .003), .35)); ding = lambda f, n=.5: ring(f, [(1, 1, n * .35), (2, .25, n * .2), (3.01, .1, n * .1)], n)
SETS["sixpack"] = dict(tap=clunk(), page=mix((0, clunk(1.2), .8), (.07, clunk(1.2), .8)), back=mix((0, clunk(.8), 1), (.06, clunk(.7), .7)), on=clunk(1.35), off=clunk(.75), go=mix((0, clunk(), 1), (.08, glide(110, 240, .42, .4, 1.2, (1, .5, .3)), .7)),
    right=ding(1175, .3), wrong=mix((0, edge(np.sign(np.sin(2 * np.pi * 250 * T(.09))) * .5, .004), 1), (.12, edge(np.sign(np.sin(2 * np.pi * 250 * T(.12))) * .5, .004), 1)), done=mix((0, ding(988, .7), 1), (.28, ding(784, .9), 1)), pr=mix((0, ding(784, .6), 1), (.17, ding(988, .6), 1), (.34, ding(1318, 1.0), 1)))

# Crag: carabiners, rope and chalk
clink = lambda f=2300, n=.16: ring(f, [(1, 1, n * .3), (1.47, .7, n * .22), (2.09, .5, n * .15), (2.9, .3, n * .08)], n); puff = noise(.14, 300, 1400, .04)
SETS["crag"] = dict(tap=clink(2500, .06), page=noise(.2, 500, 2000), back=noise(.16, 350, 1300), on=mix((0, clink(2100, .07), .8), (.05, clink(2800, .1), 1)), off=mix((0, clink(2800, .07), .8), (.05, clink(2000, .08), 1)), go=mix((0, clink(1900, .14), 1), (.09, clink(2500, .2), 1)),
    right=mix((0, clink(2093, .1), .7), (.06, clink(2794, .26), 1)), wrong=mix((0, puff, .8), (0, THUD(95, .24), 1)), done=mix((0, clink(1760, .25), 1), (.12, clink(2093, .25), 1), (.24, clink(2637, .4), 1)),
    pr=mix(*[(i * .13, ring(562, [(1, 1, .12), (1.504, .9, .1), (2.6, .2, .04)], .4), g) for i, g in enumerate((.8, .6, .8, 1))]))

# Iron: plates and a round bell
clank = lambda f=420, n=.25: ring(f, [(1, 1, n * .25), (1.58, .8, n * .22), (2.24, .7, n * .18), (3.51, .5, n * .1), (5.1, .3, n * .05)], n); bell = lambda n=.8: ring(1180, [(1, 1, n * .4), (2.4, .5, n * .2), (.51, .4, n * .5), (3.9, .25, n * .1)], n)
SETS["iron"] = dict(tap=clank(900, .06), page=mix((0, clank(620, .1), 1), (.07, clank(760, .1), .8)), back=mix((0, clank(760, .1), .8), (.07, clank(560, .12), 1)), on=clank(1100, .08), off=clank(560, .09), go=mix((0, clank(420, .3), 1), (0, THUD(80, .2), .7)),
    right=clank(1320, .24), wrong=mix((0, THUD(70, .28), 1), (0, noise(.05, 150, 700, .015), .4)), done=mix((0, clank(360, .5), 1), (0, THUD(65, .3), .9), (.16, clank(470, .4), .6)), pr=mix((0, bell(.35), 1), (.2, bell(.35), 1), (.4, bell(1.1), 1)))

# Dojo: wood blocks and drums
kon = lambda f=820, n=.1: mix((0, ring(f, [(1, 1, n * .2), (2.42, .4, n * .08)], n), 1), (0, noise(.008, 1500, 4000, .002), .35)); don = lambda f=88, n=.35: mix((0, THUD(f, n), 1), (0, noise(.03, 200, 900, .008), .5))
SETS["dojo"] = dict(tap=kon(760, .06), page=noise(.15, 250, 1100), back=noise(.13, 180, 800), on=kon(980, .07), off=kon(600, .07), go=don(), right=mix((0, kon(1050, .12), .8), (.07, kon(1400, .16), 1)), wrong=don(72, .28),
    done=mix((0, kon(1250, .12), 1), (.16, kon(1250, .12), 1), (.32, don(88, .5), 1)), pr=mix((0, don(88, .2), .7), (.2, don(88, .2), .8), (.35, don(88, .2), .9), (.46, don(88, .2), 1), (.56, don(70, .7), 1), (.56, kon(1400, .2), .8)))

# Raked sand: small bowls, stones and a rake
bowl = lambda f, n=.7: edge(ring(f, [(1, 1, n * .4), (1.004, .5, n * .4), (2.71, .3, n * .2), (5.1, .08, n * .1)], n), .006, n * .3); stone = lambda f=520: mix((0, ring(f, [(1, 1, .012), (1.9, .5, .008)], .06), 1), (0, noise(.02, 400, 1500, .005), .4))
SETS["sand"] = dict(tap=stone(), page=noise(.3, 900, 3200), back=noise(.24, 600, 2200), on=mix((0, stone(560), 1), (.05, stone(700), .8)), off=stone(400), go=bowl(440, .6), right=bowl(880, .42), wrong=mix((0, bowl(196, .4), 1), (0, stone(300), .6)),
    done=bowl(523, 1.4), pr=mix((0, bowl(523, 1.2), 1), (.22, bowl(659, 1.2), 1), (.44, bowl(784, 1.6), 1)))

# Answer sheet: pencil, paper and a desk bell
pen = lambda lo=1800, n=.06: noise(n, lo, lo * 2.4); knock = mix((0, noise(.01, 2000, 5000, .003), .8), (0, ring(1500, [(1, 1, .008), (1.7, .5, .005)], .04), 1)); desk = lambda n=.9: ring(2093, [(1, 1, n * .35), (2.76, .35, n * .15), (.5, .15, n * .3)], n)
SETS["answers"] = dict(tap=knock, page=mix((0, noise(.12, 1500, 6000), .8), (.09, noise(.09, 2500, 8000), 1)), back=mix((0, noise(.1, 2500, 7000), 1), (.07, noise(.1, 1200, 4500), .7)), on=mix((0, pen(1500, .05), .7), (.05, pen(2400, .09), 1)), off=pen(1200, .12), go=mix((0, noise(.14, 1500, 6000), .7), (.13, knock, 1)),
    right=mix((0, pen(1500, .05), .5), (.05, pen(2500, .1), .6), (.06, sine(1319, .16, .05), .8)), wrong=mix((0, pen(800, .08), .7), (.12, pen(700, .09), .7), (0, sine(220, .24, .09, (1, .6, .4)), .9)), done=desk(), pr=mix((0, desk(.4), 1), (.18, desk(.4), 1), (.36, desk(1.1), 1)))

# Halma: a lyre
SETS["halma"] = dict(tap=pluck(587, .07, .3, .93), page=mix((0, pluck(440, .16, .4, .98), .8), (.05, pluck(587, .2, .4, .98), 1)), back=mix((0, pluck(587, .16, .4, .98), .8), (.05, pluck(440, .2, .4, .98), 1)), on=pluck(880, .1, .4, .97), off=pluck(440, .1, .3, .95), go=mix((0, pluck(294, .4), 1), (.05, pluck(440, .4), 1), (.1, pluck(587, .5), 1)),
    right=mix((0, pluck(880, .2, .6), .8), (.06, pluck(1175, .3, .6), 1)), wrong=mix((0, pluck(185, .28, .3, .985), 1), (.02, pluck(196, .28, .3, .985), .9)), done=mix(*[(i * .09, pluck(f, .9), 1) for i, f in enumerate((294, 440, 587))]), pr=mix(*[(i * .075, pluck(f, 1.0, .7), 1) for i, f in enumerate((294, 370, 440, 587, 740, 880, 1175))]))

# Op art: hard-edged electronic shapes
def fm(f, n, i=2.0, r=2.0): return edge(np.sin(2 * np.pi * f * T(n) + i * np.exp(-T(n) / (n * .3)) * np.sin(2 * np.pi * f * r * T(n))) * np.exp(-T(n) / (n * .6)), .001, .008)
SETS["opart"] = dict(tap=fm(660, .035), page=run(lambda f: fm(f, .035), (330, 660, 330, 660), .032), back=run(lambda f: fm(f, .035), (660, 330, 660, 330), .032), on=fm(1320, .05), off=fm(330, .05), go=glide(220, 880, .22, .3, 1.4, (1, 0, .3)),
    right=run(lambda f: fm(f, .08), (660, 1320), .055), wrong=run(lambda f: fm(f, .11, 3, 1.41), (330, 165), .08), done=run(lambda f: fm(f, .16), (440, 880, 440, 880), .08), pr=run(lambda f: fm(f, .2), (440, 554, 659, 880, 1109, 1319), .07))

if __name__ == "__main__":
    for th, sounds in SETS.items():
        for k, x in sounds.items():
            save(th, k, x)
    print(len(SETS), "sets")
