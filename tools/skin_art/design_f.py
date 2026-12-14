"""F: «Hi-Fi дека» — an 80s stereo deck: wood, brushed metal, amber LCD, VU meters, a knob."""

import math
import random
import sys

from common import titlebar as plain_titlebar
from data import NOW
from kit import Canvas, icon
from skins import TEXTS, Skin, client_window, main_window

AMBER = "#ffb43c"
AMBER_DIM = "#5a3d12"
LCD = "#160e04"
CREAM = "#efe6cf"
METAL_TOP, METAL_BOT = "#e4e6e9", "#a9aeb5"
FACE = "#232325"


def brushed(c, x, y, w, h, r, top=METAL_TOP, bot=METAL_BOT, seed=1):
    c.gradient(x, y, w, h, r, [(0, top), (0.5, bot), (1, top)], angle=90)
    rnd = random.Random(seed)
    for _ in range(int(h * 1.2)):
        yy = y + 2 + rnd.random() * (h - 4)
        c.line([(x + r, yy), (x + w - r, yy)], "#ffffff" + rnd.choice(["10", "18", "08"]), 0.5, round_caps=False)


def screw(c, x, y):
    c.circle(x, y, 4, fill="#8b8f96")
    c.circle(x, y, 3.2, fill="#c9cdd3")
    c.line([(x - 2.4, y + 1), (x + 2.4, y - 1)], "#5d6168", 0.9, round_caps=False)


def lcd(c, x, y, w, h):
    c.rect(x - 3, y - 3, w + 6, h + 6, 8, fill="#0b0b0c")
    c.gradient(x, y, w, h, 6, [(0, "#22160a"), (1, LCD)], angle=90)
    for yy in range(int(y) + 1, int(y + h), 3):
        c.line([(x + 2, yy), (x + w - 2, yy)], "#00000040", 0.6, round_caps=False)
    c.rect(x, y, w, h * 0.35, 6, fill="#ffffff06")


def lcd_text(c, x, y, s, size, color=AMBER, anchor="ls", weight=700):
    c.text_fx(x, y, s, size, weight, "mono", anchor=anchor, fill=color, glow=color, glow_r=size / 3.2, glow_a=0.45)


def vu(c, x, y, w, h, level, label):
    c.rect(x, y, w, h, 6, fill="#0c0c0d")
    c.gradient(x + 3, y + 3, w - 6, h - 6, 4, [(0, "#fff3d2"), (1, "#e9d6a6")], angle=90)
    c.glow(x + w / 2, y + h * 0.6, w * 0.45, "#ffcf6e", 0.35)
    cx, cy, r = x + w / 2, y + h - 10, h * 0.78
    for i in range(11):
        a = math.radians(-140 + i * 10)
        red = i >= 8
        c.line([(cx + math.cos(a) * r * 0.86, cy + math.sin(a) * r * 0.86),
                (cx + math.cos(a) * r * (0.97 if i % 2 == 0 else 0.93), cy + math.sin(a) * r * (0.97 if i % 2 == 0 else 0.93))],
               "#c0392b" if red else "#3a2f1d", 1.1, round_caps=False)
    c.arc(cx, cy, r * 0.9, 220, 302, "#3a2f1d", 0.9)
    c.arc(cx, cy, r * 0.9, 302, 320, "#c0392b", 1.6)
    a = math.radians(-140 + level * 100)
    c.line([(cx, cy), (cx + math.cos(a) * r * 0.98, cy + math.sin(a) * r * 0.98)], "#1b1b1b", 1.3)
    c.circle(cx, cy, 5, fill="#1b1b1b")
    c.text(x + 10, y + h - 9, "VU", 9, 800, "#3a2f1d")
    c.text(x + w - 10, y + h - 9, label, 9, 800, "#3a2f1d", anchor="rs")


def knob(c, cx, cy, r, val):
    for i in range(21):
        a = math.radians(135 + i * 13.5)
        on = i / 20 <= val
        c.circle(cx + math.cos(a) * (r + 9), cy + math.sin(a) * (r + 9), 1.8, fill=AMBER if on else "#4a4a4d")
    c.shadow(cx - r, cy - r, 2 * r, 2 * r, r, blur=6, alpha=0.6, dy=3)
    c.gradient(cx - r, cy - r, 2 * r, 2 * r, r, [(0, "#f2f3f5"), (1, "#8d9299")], angle=60)
    c.circle(cx, cy, r * 0.74, fill="#c3c7cd")
    c.gradient(cx - r * 0.7, cy - r * 0.7, r * 1.4, r * 1.4, r * 0.7, [(0, "#e9ebee"), (1, "#a4a9b0")], angle=240)
    a = math.radians(135 + val * 270)
    c.line([(cx + math.cos(a) * r * 0.25, cy + math.sin(a) * r * 0.25), (cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62)], "#ff8a1c", 2.2)


class HiFi(Skin):
    texts = {
        **TEXTS,
        "tagline": "STEREO MUSIC DECK",
        "nav": ["БОТ", "НАСТРОЙКИ", "КЛИЕНТ EXE", "ПЕРЕНОС", "ЖУРНАЛ"],
        "library": "БИБЛИОТЕКА",
        "recent": "НЕДАВНИЕ",
        "playlists": "ПЛЕЙЛИСТЫ",
        "status": "ON AIR",
        "status_detail": "БОТ РАБОТАЕТ · MusicBot#4821 · «Ламповая»",
        "check": "ТЕСТ",
        "stop": "POWER OFF",
        "now": "▶ PLAY  ·  TRACK 01",
        "queue": "ОЧЕРЕДЬ",
        "queue_more": "+8 ТРЕКОВ · ВСЕГО 14",
        "save": "SAVE · ПЛЕЙЛИСТ",
        "add": "ВХОД",
        "field": "ССЫЛКА ИЛИ НАЗВАНИЕ_",
        "enqueue": "В ОЧЕРЕДЬ",
        "play": "PLAY",
        "setup": "Пошаговая настройка",
        "quit": "Выйти",
        "client_status": "ON AIR",
        "client_detail": "Музыка играет через твой ПК",
        "client_stop": "POWER",
        "client_next": "ДАЛЕЕ",
        "footer": ["Выйти", "Журнал", "Вид", "Имя"],
    }
    text = "#ece6da"
    muted = "#b0a48e"
    dim = "#77705f"
    accent = AMBER
    bg = "#1b1b1d"

    def titlebar(self, c, W):
        plain_titlebar(c, W, "#0f0f10", "#8a857a")

    def window_bg(self, c, W, H):
        c.gradient(0, 32, W, H - 32, 0, [(0, "#2a2a2d"), (1, "#18181a")], angle=90)
        rnd = random.Random(2)
        for _ in range(H):
            y = 32 + rnd.random() * (H - 32)
            c.line([(0, y), (W, y)], "#ffffff05", 0.5, round_caps=False)

    def sidebar_bg(self, c, H):
        c.gradient(0, 32, 224, H - 32, 0, [(0, "#4a2c18"), (0.5, "#3a2112"), (1, "#2c180c")], angle=0)
        rnd = random.Random(7)
        for i in range(60):
            x0 = rnd.uniform(0, 224)
            pts = [(x0 + math.sin(y / rnd.uniform(40, 90) + i) * rnd.uniform(2, 9), y) for y in range(32, H + 20, 20)]
            c.line(pts, rnd.choice(["#00000030", "#6b432630", "#1e0f0640"]), rnd.uniform(0.6, 2.2), round_caps=False)
        c.line([(224, 32), (224, H)], "#00000080", 2, round_caps=False)

    def brand(self, c, x, y, small=False):
        w = 188 if not small else 150
        brushed(c, x - 4, y - 2, w, 42 if not small else 34, 6, seed=3)
        screw(c, x + 6, y + 8)
        screw(c, x + w - 14, y + 8)
        c.text(x + 18, y + (24 if not small else 21), "MUSIC BOT", 15 if not small else 13, 900, "#2a2a2c", display=True, tracking=1.5)
        if not small:
            c.text(x + 18, y + 35, "STEREO MUSIC DECK · MB-4821", 7.5, 700, "#5d6168", tracking=0.8)

    def nav(self, c, x, y, w, h, ic, label, active):
        x, w, h = x + 8, w - 16, h - 4
        if active:
            c.shadow(x, y, w, h, 5, blur=4, alpha=0.6, dy=2)
            brushed(c, x, y, w, h, 5, seed=int(y))
            c.circle(x + w - 18, y + h / 2, 4, fill="#ffb43c")
            c.glow(x + w - 18, y + h / 2, 12, "#ffb43c", 0.7)
            icon(c, ic, x + 20, y + h / 2, 13, "#2a2a2c")
            c.text(x + 38, y + h / 2 + 4.5, label, 12, 800, "#2a2a2c", tracking=0.8)
        else:
            c.rect(x, y, w, h, 5, fill="#00000040", outline="#00000060")
            c.circle(x + w - 18, y + h / 2, 3.5, fill="#3b2a1a")
            icon(c, ic, x + 20, y + h / 2, 13, "#d9c7a8")
            c.text(x + 38, y + h / 2 + 4.5, label, 12, 700, "#e8d8bd", tracking=0.8)

    def section(self, c, x, y, s):
        c.text(x + 8, y, s, 10, 800, "#c9a97a", tracking=2)

    def panel(self, c, x, y, w, h, title=None, right=None):
        c.shadow(x, y, w, h, 8, blur=10, alpha=0.6, dy=4)
        c.gradient(x, y, w, h, 8, [(0, "#343437"), (1, "#202022")], angle=90)
        c.rect(x, y, w, h, 8, outline="#ffffff14")
        for sx, sy in ((x + 10, y + 10), (x + w - 10, y + 10), (x + 10, y + h - 10), (x + w - 10, y + h - 10)):
            screw(c, sx, sy)
        if title:
            c.text(x + 24, y + 32, title, 11, 800, "#d8d2c6", tracking=2.2)
            c.line([(x + 30 + c.measure(title, 11, 800) + len(title) * 2.2, y + 28), (x + w - (180 if right else 24), y + 28)], "#ffffff1a", 1, round_caps=False)
        if right:
            c.text(x + w - 24, y + 32, right, 10.5, 800, AMBER, anchor="rs", tracking=1)
        if title and h > 200:
            lcd(c, x + 16, y + 46, w - 32, h - 84)

    def hero_bg(self, c, x, y, w, h):
        self.panel(c, x, y, w, h)
        lcd(c, x + 248, y + 20, w - 520, 116)
        vu(c, x + w - 252, y + 22, 112, 84, 0.72, "L")
        vu(c, x + w - 132, y + 22, 112, 84, 0.64, "R")
        c.text(x + w - 136, y + 124, "MB-4821  STEREO", 9, 800, "#77705f", tracking=1.5, anchor="ms")

    def chip(self, c, x, y, w, h, title, detail):
        c.rect(x, y, w, h, 6, fill="#111112", outline="#ffffff14")
        c.circle(x + 18, y + h / 2, 5, fill="#4cff7a")
        c.glow(x + 18, y + h / 2, 14, "#4cff7a", 0.6)
        tw = c.text(x + 32, y + h / 2 + 4.5, title, 12, 900, "#4cff7a", tracking=1.5)
        c.text(x + 44 + tw, y + h / 2 + 4.5, detail, 12, 600, "#cfc6b3")

    def button(self, c, x, y, w, h, label, kind="plain", ic=None):
        c.shadow(x, y, w, h, 5, blur=4, alpha=0.6, dy=2)
        if kind == "primary":
            c.gradient(x, y, w, h, 5, [(0, "#ffb04a"), (1, "#e0700f")], angle=90)
            col = "#2a1500"
        elif kind == "danger":
            c.gradient(x, y, w, h, 5, [(0, "#e35a4c"), (1, "#a32a22")], angle=90)
            col = "#fff1ec"
        else:
            brushed(c, x, y, w, h, 5, seed=int(x + y))
            col = "#2a2a2c"
        c.rect(x, y, w, h, 5, outline="#00000066")
        tw = c.measure(label, 11.5, 800) + len(label) * 1.0
        sx = x + (w - tw - (20 if ic else 0)) / 2
        if ic:
            icon(c, ic, sx + 7, y + h / 2, 12, col)
            sx += 20
        c.text(sx, y + h / 2 + 4.3, label, 11.5, 800, col, tracking=1.0)

    def field(self, c, x, y, w, h, placeholder):
        lcd(c, x, y, w, h)
        lcd_text(c, x + 14, y + h / 2 + 5, placeholder, 12.5, "#8a6320", weight=400)

    def cover(self, c, img, x, y, s):
        c.rect(x - 4, y - 4, s + 8, s + 8, 6, fill="#0d0d0e")
        c.image(img, x, y, s, s, 3)
        c.rect(x, y, s, s * 0.45, 3, fill="#ffffff0d")

    def small_cover(self, c, img, x, y, s):
        c.image(img, x, y, s, s, 2)

    def now_label(self, c, x, y):
        lcd_text(c, x + 4, y - 4, self.texts["now"], 11, "#d98f22")

    def track_title(self, c, x, y, s, size=40, anchor="ls"):
        lcd_text(c, x + 6, y - 6, s.upper(), size * 0.72, AMBER, anchor=anchor)

    def write(self, c, x, y, s, size, role="text", weight=500, anchor="ls", max_w=None):
        if "канал" in s and role == "muted":  # artist line sits on the LCD
            lcd_text(c, x + 4, y - 4, s.upper(), size * 0.8, "#d98f22", anchor=anchor, weight=400)
            return 0
        return super().write(c, x, y, s, size, role, weight, anchor, max_w)

    def seek(self, c, x, y, w, pos):
        n = 60
        step = w / n
        for i in range(n):
            on = i / n <= pos
            c.rect(x + i * step, y - 6, step - 2.4, 12, 1.5, fill=AMBER if on else "#3a2a12")
        c.glow(x + w * pos, y, 18, AMBER, 0.5)

    def times(self, c, x, y, w):
        lcd_text(c, x, y + 2, NOW["elapsed"], 13, AMBER)
        lcd_text(c, x + w - (70 if w > 500 else 0), y + 2, "-2:59", 13, "#d98f22", anchor="rs")

    def volume(self, c, x, y, w, val):
        c.text(x + w - 118, y - 2, "VOLUME", 10, 800, "#b0a48e", tracking=2, anchor="rs")
        lcd(c, x + w - 112, y - 18, 46, 30)
        lcd_text(c, x + w - 89, y + 4, f"{round(val * 100)}", 15, AMBER, anchor="ms")
        knob(c, x + w - 26, y, 22, val)

    def transport(self, c, cx, cy, big=26):
        keys = [("prev", False), ("pause", True), ("next", False)]
        kw, kh = 58, 42
        x0 = cx - 1.5 * kw - 8
        for i, (ic, pressed) in enumerate(keys):
            kx = x0 + i * (kw + 8)
            c.shadow(kx, cy - kh / 2, kw, kh, 5, blur=4, alpha=0.7, dy=1 if pressed else 3)
            brushed(c, kx, cy - kh / 2 + (2 if pressed else 0), kw, kh - (2 if pressed else 0), 5,
                    top="#d3d6da" if pressed else METAL_TOP, bot="#9196a0" if pressed else METAL_BOT, seed=i)
            icon(c, ic, kx + kw / 2, cy + (1 if pressed else 0) + 3, 14, "#2a2a2c")
            c.circle(kx + kw / 2, cy - kh / 2 - 7, 3, fill=AMBER if pressed else "#3a3a3c")
            if pressed:
                c.glow(kx + kw / 2, cy - kh / 2 - 7, 10, AMBER, 0.7)

    def queue_row(self, c, x, y, w, i, title, artist, dur, img, hover):
        y = y + 2
        if hover:
            c.rect(x + 22, y + 2, w - 44, 42, 3, fill="#ffb43c22")
        lcd_text(c, x + 32, y + 28, f"{i + 1:02d}", 12, AMBER if hover else "#b07a24")
        self.small_cover(c, img, x + 62, y + 6, 32)
        lcd_text(c, x + 106, y + 22, title.upper()[:24], 12.5, AMBER)
        lcd_text(c, x + 106, y + 38, artist.upper(), 10.5, "#9c6b1e", weight=400)
        lcd_text(c, x + w - 36, y + 28, dur, 12.5, AMBER, anchor="rs")

    def tabs(self, c, x, y, labels):
        self.button(c, x, y, 110, 30, labels[0], "primary")
        self.button(c, x + 116, y, 110, 30, labels[1], "plain")

    def plus_button(self, c, x, y):
        self.button(c, x, y, 30, 26, "+", "plain")

    def lang(self, c, x, y):
        for code in ("UK", "RU", "EN"):
            active = code == "RU"
            c.rect(x, y, 40, 26, 4, fill="#00000055", outline="#00000080")
            c.circle(x + 9, y + 13, 2.6, fill=AMBER if active else "#3b2a1a")
            c.text(x + 24, y + 17.5, code, 11, 800, "#f0e0c4" if active else "#b39a78", anchor="ms")
            x += 44

    def status_mark(self, c, cx, cy):
        c.circle(cx, cy, 6, fill="#4cff7a")
        c.glow(cx, cy, 16, "#4cff7a", 0.6)

    def sidebar_extra(self, c, H):
        brushed(c, 14, H - 214, 196, 112, 6, seed=9)
        for sx, sy in ((22, H - 206), (202, H - 206), (22, H - 110), (202, H - 110)):
            screw(c, sx, sy)
        c.text(30, H - 182, "ХОСТ", 9.5, 800, "#5d6168", tracking=2)
        c.text(30, H - 162, "РОМАН · ЭТОТ ПК", 12, 800, "#2a2a2c", tracking=0.6)
        lcd(c, 30, H - 150, 164, 34)
        lcd_text(c, 42, H - 127, "UP 02:14:07", 15, "#4cff7a")


class HiFiClient(HiFi):
    def track_title(self, c, x, y, s, size=40, anchor="ls"):
        lcd(c, 36, y - 38, 368, 70)
        super().track_title(c, x, y, s, size, anchor)

    def decorate(self, c, W, H, client=False):
        pass


if __name__ == "__main__":
    out = sys.argv[1]
    main_window(HiFi(), f"{out}/F1-hifi-bot.png")
    client_window(HiFiClient(), f"{out}/F2-hifi-client.png")
