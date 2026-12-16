"""Rebuilds saltus/fonts from a checkout of github.com/google/fonts:  python tools/make_fonts.py PATH

Fonts with a Reserved Font Name are copied untouched.  The rest are cut down to the characters the
app uses and, when variable, fixed at the weights it needs (Qt is unreliable with variable app fonts)."""
import shutil
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SRC, OUT = Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "saltus" / "fonts"
COPY = ["ofl/imfellenglish/IMFeENrm28P.ttf", "ofl/imfellenglish/IMFeENit28P.ttf", "ofl/sharetechmono/ShareTechMono-Regular.ttf",
        "ofl/cabinsketch/CabinSketch-Bold.ttf", "ofl/cabinsketch/CabinSketch-Regular.ttf", "apache/permanentmarker/PermanentMarker-Regular.ttf"]
CUT = [("ofl/b612/B612-Regular.ttf", None), ("ofl/b612/B612-Bold.ttf", None), ("ofl/b612mono/B612Mono-Regular.ttf", None),
       ("ofl/b612mono/B612Mono-Bold.ttf", None), ("ofl/archivoblack/ArchivoBlack-Regular.ttf", None), ("ofl/anton/Anton-Regular.ttf", None),
       ("ofl/shipporimincho/ShipporiMincho-Medium.ttf", None), ("ofl/shipporimincho/ShipporiMincho-Bold.ttf", None),
       ("ofl/zenantique/ZenAntique-Regular.ttf", None), ("ofl/azeretmono/AzeretMono[wght].ttf", (500, 700)), ("ofl/caveat/Caveat[wght].ttf", (700,)),
       ("ofl/cinzel/Cinzel[wght].ttf", (500, 700)), ("ofl/unbounded/Unbounded[wght].ttf", (500, 800))]
KEEP = list(range(0x20, 0x17F)) + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2190, 0x2192, 0x00B1, 0x2605, 0x25CF, 0x25CB]


def rename(f, family, bold):
    names = f["name"]
    for rec in list(names.names):
        if rec.nameID in (16, 17, 21, 22, 25):
            names.removeNames(nameID=rec.nameID)
    style = "Bold" if bold else "Regular"
    for i, v in ((1, family), (2, style), (4, f"{family} {style}"), (6, f"{family.replace(' ', '')}-{style}")):
        names.setName(v, i, 3, 1, 0x409)
        names.setName(v, i, 1, 0, 0)
    f["OS/2"].usWeightClass = 700 if bold else 400
    f["OS/2"].fsSelection = (f["OS/2"].fsSelection & ~0x61) | (0x20 if bold else 0x40)
    f["head"].macStyle = 1 if bold else 0


def cut(f, out):
    o = subset.Options()
    o.layout_features, o.name_IDs, o.notdef_outline = ["kern", "liga", "mark", "mkmk", "ccmp", "locl"], ["*"], True
    o.hinting = False
    s = subset.Subsetter(o)
    s.populate(unicodes=KEEP)
    s.subset(f)
    f.save(out)


OUT.mkdir(exist_ok=True)
for p in COPY:
    shutil.copy(SRC / p, OUT)
for p, weights in CUT:
    path = SRC / p
    fam = TTFont(path)["name"].getBestFamilyName()
    for w in weights or (None,):
        f = TTFont(path)
        if w:
            f = instancer.instantiateVariableFont(f, {"wght": w})
        bold = (w == weights[-1]) if weights and len(weights) > 1 else "Bold" in p if not w else True
        rename(f, fam.replace(" Medium", ""), bold)
        cut(f, OUT / (path.name.split("[")[0].split("-")[0] + ("-Bold" if bold else "-Regular") + ".ttf"))
for d in sorted({Path(p).parent for p in COPY} | {Path(p).parent for p, _ in CUT}):
    lic = next(x for x in (SRC / d).iterdir() if x.name in ("OFL.txt", "LICENSE.txt"))
    shutil.copy(lic, OUT / f"{d.name}-{lic.name}")
