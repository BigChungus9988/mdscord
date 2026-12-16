"""G: «Синтвейв» — 80s retro-future: neon grid, striped sun, chrome type, glowing outlines."""

import math
import random
import sys

from common import titlebar as plain_titlebar
from data import NOW
from kit import icon
from skins import TEXTS, Skin, client_window, main_window

PINK = "#ff2a6d"
CYAN = "#05d9e8"
VIOLET = "#b537f2"
SUN = [(0, "#ffe66d"), (0.45, "#ff9a3c"), (1, "#ff2a6d")]
CHROME = [(0, "#ffffff"), (0.48, "#bfe8ff"), (0.5, "#3a2a6b"), (0.62, "#ff7ad9"), (1, "#ffd1f3")]


def stars(c, x, y, w, h, n, seed):
    rnd = random.Random(seed)
    for _ in range(n):
        c.circle(x + rnd.random() * w, y + rnd.random() * h, rnd.choice([0.6, 0.8, 1.1]), fill="#ffffff" + rnd.choice(["55", "88", "cc"]))


def scanlines(c, x, y, w, h, a="12"):
    for yy in range(int(y), int(y + h), 4):
        c.line([(x, yy), (x + w, yy)], "#000000" + a, 1, round_caps=False)


def neon_rect(c, x, y, w, h, r, color, width=1.6, glow=0.55):
    c.glow(x + w / 2, y + h / 2, max(w, h) * 0.55, color, glow * 0.18)
    c.rect(x - 1.5, y - 1.5, w + 3, h + 3, r + 1.5, outline=color + "44", width=4)
    c.rect(x, y, w, h, r, outline=color, width=width)


def sunset(c, x, y, w, h, sun_r=None, horizon=0.62, sun_x=0.5, part="all"):
    """The whole sunset ("all"), or one of the two layers that the program draws its moving
    parts between: "back" (the sky and the sun, without stars or stripes) and "front" (the
    mountains and the floor, without the grid's lines across)."""
    back, front, whole = part in ("all", "back"), part in ("all", "front"), part == "all"
    hy = y + h * horizon
    r = sun_r or h * 0.42
    cx = x + w * sun_x
    gx = x + w * 0.5
    if back:
        c.gradient(x, y, w, h, 0, [(0, "#14052e"), (0.55, "#3b0b5c"), (0.62, "#7a1a6e"), (0.63, "#0d0221"), (1, "#0d0221")], angle=90)
    if whole:
        stars(c, x, y, w, h * horizon * 0.8, int(w * h / 900), int(x + y))
    if back:
        c.glow(cx, hy - r * 0.35, r * 1.8, "#ff2a6d", 0.45)
        c.ellipse(cx - r, hy - r * 1.25, 2 * r, 2 * r, fill=None)
        c.gradient(cx - r, hy - r * 1.25, 2 * r, 2 * r, r, SUN, angle=90)
    if whole:
        # stripes cut through the lower half of the sun
        for i in range(7):
            sy = hy - r * 0.62 + i * (r * 0.62 / 7) * 1.0
            c.rect(cx - r - 2, sy, 2 * r + 4, 1.5 + i * 1.3, 0, fill="#3b0b5c" if i < 3 else "#7a1a6e")
    if not front:
        return
    # mountains
    for k, (col, amp, seed) in enumerate((("#1d0b3f", 0.22, 3), ("#120628", 0.14, 8))):
        rnd = random.Random(seed)
        pts = [(x, hy)]
        steps = 14
        for i in range(steps + 1):
            px = x + w * i / steps
            ph = h * amp * (0.35 + rnd.random() * 0.65) * (0.4 if abs(px - cx) < r * 0.8 and k == 0 else 1)
            pts.append((px, hy - ph))
        pts.append((x + w, hy))
        c.poly(pts, fill=col)
        c.line(pts[1:-1], (CYAN if k == 0 else PINK) + "66", 1, round_caps=False)
    # perspective grid
    c.rect(x, hy, w, y + h - hy, 0, fill="#0d0221")
    gh = y + h - hy
    if whole:
        for i in range(1, 9):
            t = (i / 8) ** 2.1
            gy = hy + gh * t
            c.line([(x, gy), (x + w, gy)], PINK + ("cc" if i > 3 else "77"), 1.1, round_caps=False)
    for i in range(-9, 10):
        bx = gx + i * w / 18 * 1.0
        c.line([(gx + i * w / 40, hy), (bx, y + h)], PINK + "aa", 1.0, round_caps=False)
    c.line([(x, hy), (x + w, hy)], "#ff9ad0", 1.6, round_caps=False)
    c.glow(gx, hy, w * 0.4, PINK, 0.25)


class Synth(Skin):
    texts = {
        **TEXTS,
        "nav": ["Бот", "Настройки", "Клиент .exe", "Перенос", "Журнал"],
        "library": "БИБЛИОТЕКА",
        "status": "ONLINE",
        "status_detail": "MusicBot#4821 на сервере «Ламповая»",
        "check": "Проверить",
        "stop": "Выключить",
        "now": "NOW PLAYING",
        "queue": "ДАЛЕЕ",
        "save": "Сохранить как плейлист",
        "add": "ДОБАВИТЬ ТРЕК",
        "client_status": "ONLINE",
        "client_next": "ДАЛЕЕ",
    }
    text = "#f4ecff"
    muted = "#b9a6dd"
    dim = "#7d6aa6"
    accent = PINK
    bg = "#0d0221"

    def titlebar(self, c, W):
        plain_titlebar(c, W, "#07010f", "#9c87c9")

    def window_bg(self, c, W, H):
        c.gradient(0, 32, W, H - 32, 0, [(0, "#160634"), (0.6, "#0d0221"), (1, "#1a0530")], angle=90)
        stars(c, 0, 32, W, H, int(W * H / 2600), 11)
        # faint floor grid at the bottom of the window
        hy = H - 120
        for i in range(1, 6):
            gy = hy + 120 * (i / 5) ** 2
            c.line([(0, gy), (W, gy)], PINK + "22", 1, round_caps=False)
        for i in range(-20, 21):
            c.line([(W / 2 + i * 20, hy), (W / 2 + i * 90, H + 4)], PINK + "1c", 1, round_caps=False)

    def sidebar_bg(self, c, H):
        c.rect(0, 32, 224, H - 32, 0, fill="#0a011a")
        c.line([(224, 32), (224, H)], CYAN + "88", 1.2, round_caps=False)
        c.glow(224, H / 2, 300, CYAN, 0.06)

    def brand(self, c, x, y, small=False):
        size = 25 if not small else 20
        c.text_fx(x, y + size, "MUSIC", size, 900, "italic", fill=None, stops=CHROME, angle=90,
                  stroke=1, stroke_color="#ffffff55", glow=PINK, glow_r=8, glow_a=0.6)
        c.text_fx(x + (88 if not small else 70), y + size, "BOT", size, 900, "italic", fill=PINK,
                  glow=PINK, glow_r=10, glow_a=0.9)
        if not small:
            c.text(x + 2, y + 44, "R E T R O   W A V E   E D I T I O N", 8, 700, CYAN)

    def nav(self, c, x, y, w, h, ic, label, active):
        x, w, h = x + 10, w - 20, h - 6
        if active:
            c.gradient(x, y, w, h, 4, [(0, PINK + "55"), (1, VIOLET + "10")], angle=0)
            c.rect(x, y, 3, h, 1.5, fill=PINK)
            c.glow(x, y + h / 2, 26, PINK, 0.8)
            icon(c, ic, x + 22, y + h / 2, 15, "#ffffff")
            c.text_fx(x + 42, y + h / 2 + 5, label.upper(), 12.5, 800, False, fill="#ffffff", glow=PINK, glow_r=6, glow_a=0.6)
        else:
            icon(c, ic, x + 22, y + h / 2, 15, "#9f8fc6")
            c.text(x + 42, y + h / 2 + 5, label.upper(), 12.5, 700, "#b9a6dd", tracking=0.6)

    def section(self, c, x, y, s):
        c.text(x + 10, y, s, 10, 800, CYAN, tracking=2.5)

    def panel(self, c, x, y, w, h, title=None, right=None):
        c.rect(x, y, w, h, 6, fill="#12042acc")
        neon_rect(c, x, y, w, h, 6, VIOLET, 1.2, 0.35)
        c.line([(x + 18, y), (x + 70, y)], CYAN, 2.4)
        if title:
            c.text_fx(x + 20, y + 32, title, 13, 900, "italic", fill=CYAN, glow=CYAN, glow_r=6, glow_a=0.6)
        if right:
            c.text(x + w - 20, y + 32, right, 11.5, 700, PINK, anchor="rs")

    def hero_bg(self, c, x, y, w, h):
        c.rect(x, y, w, h, 6, fill="#0d0221")
        sunset(c, x + w - 430, y, 430, h, sun_r=78, horizon=0.6)
        c.gradient(x + w - 440, y, 220, h, 0, [(0, "#0d0221"), (1, "#0d022100")], angle=0)
        c.gradient(x, y, w - 410, h, 0, [(0, "#14052e"), (1, "#0d0221")], angle=0)
        scanlines(c, x, y, w, h, "18")
        neon_rect(c, x, y, w, h, 6, PINK, 1.4, 0.5)

    def chip(self, c, x, y, w, h, title, detail):
        c.rect(x, y, w, h, h / 2, fill="#12042a")
        neon_rect(c, x, y, w, h, h / 2, CYAN, 1.2, 0.3)
        c.circle(x + 18, y + h / 2, 4.5, fill=CYAN)
        c.glow(x + 18, y + h / 2, 12, CYAN, 0.9)
        tw = c.text_fx(x + 32, y + h / 2 + 4.5, title, 12, 900, False, fill=CYAN, glow=CYAN, glow_r=5, glow_a=0.6)
        c.text(x + 32 + (tw or 54) + 10, y + h / 2 + 4.5, detail, 12.5, 500, "#d9ccf5")

    def button(self, c, x, y, w, h, label, kind="plain", ic=None):
        if kind == "primary":
            c.glow(x + w / 2, y + h / 2, w * 0.6, PINK, 0.35)
            c.gradient(x, y, w, h, h / 2, [(0, PINK), (1, VIOLET)], angle=0)
            col, col2 = "#ffffff", "#ffffff"
        else:
            color = PINK if kind == "danger" else CYAN
            c.rect(x, y, w, h, h / 2, fill="#0d0221")
            neon_rect(c, x, y, w, h, h / 2, color, 1.5, 0.4)
            col, col2 = color, color
        label = label.upper()
        tw = c.measure(label, 11.5, 800) + len(label) * 1.2
        sx = x + (w - tw - (20 if ic else 0)) / 2
        if ic:
            icon(c, ic, sx + 7, y + h / 2, 13, col2)
            sx += 20
        c.text(sx, y + h / 2 + 4.3, label, 11.5, 800, col, tracking=1.2)

    def field(self, c, x, y, w, h, placeholder):
        c.rect(x, y, w, h, 4, fill="#07010f")
        c.line([(x, y + h), (x + w, y + h)], CYAN, 1.6)
        c.glow(x + w / 2, y + h, w * 0.4, CYAN, 0.12)
        icon(c, "search", x + 18, y + h / 2, 15, CYAN)
        c.text(x + 36, y + h / 2 + 5, placeholder, 13, 500, "#8f7fb8")
        c.rect(x + 36 + c.measure(placeholder, 13, 500) + 4, y + h / 2 - 8, 2, 16, 0, fill=PINK)

    def cover(self, c, img, x, y, s):
        c.glow(x + s / 2, y + s / 2, s * 0.75, PINK, 0.35)
        c.image(img, x, y, s, s, 4)
        scanlines(c, x, y, s, s, "22")
        c.rect(x, y, s, s, 4, outline="#ffffff66", width=1.2)
        c.rect(x + 8, y + 8, s, s, 4, outline=CYAN + "88", width=1.2)

    def small_cover(self, c, img, x, y, s):
        c.image(img, x, y, s, s, 3)
        c.rect(x, y, s, s, 3, outline=VIOLET + "aa", width=1)

    def now_label(self, c, x, y):
        c.text_fx(x, y, "▶ NOW PLAYING", 11, 800, False, fill=PINK, glow=PINK, glow_r=5, glow_a=0.7)

    def track_title(self, c, x, y, s, size=40, anchor="ls"):
        c.text_fx(x, y, s, size * 1.02, 900, "italic", anchor=anchor, fill=None, stops=CHROME, angle=90,
                  stroke=1.2, stroke_color="#ffffff66", glow=PINK, glow_r=14, glow_a=0.55)

    def seek(self, c, x, y, w, pos):
        c.rect(x, y - 2, w, 4, 2, fill="#2a1450")
        c.gradient(x, y - 2, w * pos, 4, 2, [(0, CYAN), (1, PINK)], angle=0)
        c.glow(x + w * pos, y, 22, PINK, 0.8)
        c.circle(x + w * pos, y, 6.5, fill="#ffffff")
        c.circle(x + w * pos, y, 3.5, fill=PINK)

    def times(self, c, x, y, w):
        c.text(x, y + 2, NOW["elapsed"], 12, 700, CYAN, display="mono")
        c.text(x + w, y + 2, NOW["total"], 12, 700, "#9f8fc6", display="mono", anchor="rs")

    def volume(self, c, x, y, w, val):
        icon(c, "volume", x + 40, y, 16, CYAN)
        bars = 18
        bx = x + 60
        for i in range(bars):
            on = i / bars < val
            hh = 6 + i * 1.1
            col = PINK if i > 12 else (VIOLET if i > 6 else CYAN)
            c.rect(bx + i * 8, y + 9 - hh, 5, hh, 1, fill=col if on else "#2a1450")
        c.text(x + w, y + 5, f"{round(val * 100)}", 13, 800, "#ffffff", display="mono", anchor="rs")

    def transport(self, c, cx, cy, big=26):
        icon(c, "prev", cx - 62, cy, 18, CYAN)
        c.glow(cx, cy, 52, PINK, 0.55)
        c.gradient(cx - big, cy - big, 2 * big, 2 * big, big, [(0, PINK), (1, VIOLET)], angle=135)
        c.circle(cx, cy, big + 4, outline="#ffffff55", width=1)
        icon(c, "pause", cx, cy, 18, "#ffffff")
        icon(c, "next", cx + 62, cy, 18, CYAN)

    def queue_row(self, c, x, y, w, i, title, artist, dur, img, hover):
        if hover:
            c.gradient(x + 12, y + 2, w - 24, 46, 4, [(0, PINK + "40"), (1, VIOLET + "08")], angle=0)
            c.rect(x + 12, y + 2, 2.5, 46, 1, fill=PINK)
        c.text(x + 34, y + 30, f"{i + 1:02d}", 11, 700, PINK if hover else "#7d6aa6", display="mono", anchor="ms")
        self.small_cover(c, img, x + 54, y + 7, 36)
        c.text(x + 102, y + 23, title, 13.5, 700, "#ffffff" if hover else "#efe6ff", max_w=w - 200)
        c.text(x + 102, y + 41, artist, 11.5, 500, "#9f8fc6")
        c.text(x + w - 26, y + 30, dur, 12, 600, CYAN if hover else "#b9a6dd", display="mono", anchor="rs")

    def tabs(self, c, x, y, labels):
        c.text_fx(x + 4, y + 20, labels[0].upper(), 12, 900, False, fill=PINK, glow=PINK, glow_r=6, glow_a=0.7)
        c.line([(x + 4, y + 28), (x + 4 + c.measure(labels[0].upper(), 12, 900), y + 28)], PINK, 2)
        c.text(x + 130, y + 20, labels[1].upper(), 12, 800, "#9f8fc6")

    def plus_button(self, c, x, y):
        c.circle(x + 15, y + 13, 13, outline=CYAN, width=1.3)
        icon(c, "plus", x + 15, y + 13, 12, CYAN)

    def lang(self, c, x, y):
        for code in ("UK", "RU", "EN"):
            active = code == "RU"
            if active:
                c.text_fx(x + 18, y + 18, code, 12, 900, False, anchor="ms", fill=PINK, glow=PINK, glow_r=5, glow_a=0.8)
                c.line([(x + 8, y + 24), (x + 28, y + 24)], PINK, 1.6)
            else:
                c.text(x + 18, y + 18, code, 12, 700, "#7d6aa6", anchor="ms")
            x += 40

    def status_mark(self, c, cx, cy):
        c.circle(cx, cy, 6, fill=CYAN)
        c.glow(cx, cy, 18, CYAN, 0.9)

    def sidebar_extra(self, c, H):
        sunset(c, 16, H - 236, 192, 128, sun_r=34, horizon=0.58)
        scanlines(c, 16, H - 236, 192, 128, "22")
        neon_rect(c, 16, H - 236, 192, 128, 4, CYAN, 1, 0.3)
        c.text_fx(112, H - 120, "STAY  TUNED", 11, 900, "italic", anchor="ms", fill="#ffffff", glow=PINK, glow_r=6, glow_a=0.9)


class SynthClient(Synth):
    texts = {**Synth.texts, "client_stop": "Стоп"}

    def cover(self, c, img, x, y, s):
        sunset(c, 20, y - 8, 400, s + 26, sun_r=70, horizon=0.64, sun_x=0.73)
        scanlines(c, 20, y - 8, 400, s + 26, "18")
        neon_rect(c, 20, y - 8, 400, s + 26, 6, PINK, 1.2, 0.3)
        super().cover(c, img, 44, y + 16, 168)

    def decorate(self, c, W, H, client=False):
        pass


if __name__ == "__main__":
    out = sys.argv[1]
    main_window(Synth(), f"{out}/G1-synthwave-bot.png")
    client_window(SynthClient(), f"{out}/G2-synthwave-client.png")
