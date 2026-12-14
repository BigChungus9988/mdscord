"""Pictures for the window skins, saved at 2x into the app's assets/skins folder.

Run with Pillow and numpy:  python make_assets.py <assets/skins>
"""

import math
import random
import sys
from pathlib import Path

from PIL import Image

from design_f import screw, vu
from design_g import CYAN, PINK, neon_rect, scanlines, sunset
from kit import Canvas

OUT = 2  # pixels per logical pixel in the saved files


def save(c: Canvas, path: Path) -> None:
    c.im.resize((c.w * OUT, c.h * OUT), Image.LANCZOS).save(path, optimize=True)


def synthwave(out: Path) -> None:
    c = Canvas(182, 128, "#00000000")
    sunset(c, 2, 2, 178, 124, sun_r=36, horizon=0.58)
    scanlines(c, 2, 2, 178, 124, "22")
    neon_rect(c, 2, 2, 178, 124, 4, CYAN, 1, 0.3)
    c.text_fx(91, 116, "STAY  TUNED", 10, 900, "italic", anchor="ms", fill="#ffffff", glow=PINK, glow_r=6, glow_a=0.9)
    save(c, out / "synthwave-side.png")
    c = Canvas(40, 40, "#00000000")
    c.glow(20, 22, 26, PINK, 0.5)
    c.gradient(4, 4, 32, 32, 16, [(0, "#ffe66d"), (0.45, "#ff9a3c"), (1, "#ff2a6d")], angle=90)
    for i in range(4):
        c.rect(2, 22 + i * 3.6, 36, 1 + i * 0.6, 0, fill="#0d0221")
    save(c, out / "synthwave-head.png")
    c = Canvas(220, 220, "#00000000")
    rnd = random.Random(9)
    for _ in range(26):
        c.circle(rnd.uniform(2, 218), rnd.uniform(2, 218), rnd.choice([0.5, 0.7, 1.0]), fill="#ffffff" + rnd.choice(["44", "77", "aa"]))
    save(c, out / "synthwave-tile.png")
    # behind the track in the player look: drawn at the right edge, fading out to the left
    c = Canvas(430, 240, "#00000000")
    sunset(c, 0, 0, 430, 240, sun_r=78, horizon=0.6)
    fade = Canvas(430, 240, "#00000000")
    fade.gradient(0, 0, 430, 240, 0, [(0, "#000000ff"), (0.45, "#00000000")], angle=0)
    mask = fade.im.getchannel("A").point(lambda a: 255 - a)
    c.im.putalpha(Image.composite(c.im.getchannel("A"), Image.new("L", c.im.size, 0), mask))
    save(c, out / "synthwave-hero.png")


def hifi(out: Path) -> None:
    c = Canvas(182, 92, "#00000000")
    c.rect(0, 0, 182, 92, 8, fill="#1c1c1e")
    for sx, sy in ((7, 7), (175, 7), (7, 85), (175, 85)):
        screw(c, sx, sy)
    vu(c, 12, 8, 76, 64, 0.72, "L")
    vu(c, 94, 8, 76, 64, 0.62, "R")
    c.text(91, 85, "MB-4821  STEREO", 7.5, 800, "#8a836f", anchor="ms", tracking=1.4)
    save(c, out / "hifi-side.png")
    c = Canvas(56, 40, "#00000000")
    vu(c, 1, 1, 54, 38, 0.7, "")
    save(c, out / "hifi-head.png")
    # wood for the sidebar: the grain runs top to bottom and joins with itself
    w, h = 210, 400
    c = Canvas(w, h, "#3a2112")
    c.gradient(0, 0, w, h, 0, [(0, "#4a2c18"), (0.5, "#3a2112"), (1, "#2c180c")], angle=0)
    rnd = random.Random(7)
    for i in range(60):
        x0 = rnd.uniform(0, w)
        period = h / rnd.choice([1, 2, 4])
        amp = rnd.uniform(2, 8)
        phase = rnd.uniform(0, 6.28)
        pts = [(x0 + math.sin(y / period * 2 * math.pi + phase) * amp, y) for y in range(-10, h + 11, 8)]
        c.line(pts, rnd.choice(["#00000030", "#6b432630", "#1e0f0640"]), rnd.uniform(0.6, 2.2), round_caps=False)
    save(c, out / "hifi-wood.png")


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    synthwave(target)
    hifi(target)
    print(sorted(p.name for p in target.iterdir()))
