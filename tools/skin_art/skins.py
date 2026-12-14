"""One layout, many skins: the same window drawn by different Skin classes.

This is how the app could switch themes: the layout (what goes where) stays,
the skin decides backgrounds, panels, buttons, sliders, fonts and decorations.
"""

from common import slider as plain_slider
from common import titlebar as plain_titlebar
from data import (
    BOT_NAME, CHANNEL, HISTORY, HISTORY_COVERS, NOW, NOW_COVER, QUEUE, QUEUE_COVERS,
    QUEUE_TOTAL, SERVER, VOLUME,
)
from kit import Canvas, icon

TEXTS = {
    "tagline": "бот для Discord",
    "nav": ["Бот", "Настройки", "Клиент exe", "Перенос", "Журнал"],
    "library": "БИБЛИОТЕКА",
    "recent": "Недавние",
    "playlists": "Плейлисты",
    "status": "Бот работает",
    "status_detail": f"{BOT_NAME} · «{SERVER}»",
    "check": "Проверить",
    "stop": "Остановить бота",
    "now": "СЕЙЧАС ИГРАЕТ",
    "queue": "Далее в очереди",
    "queue_more": "и ещё 8 треков",
    "save": "Сохранить как плейлист",
    "add": "Добавить музыку",
    "field": "Ссылка или название песни",
    "enqueue": "В очередь",
    "play": "Играть",
    "setup": "Пошаговая настройка",
    "quit": "Выйти",
    "client_status": "Музыка включена",
    "client_detail": "Играет через твой компьютер",
    "client_stop": "Выключить",
    "client_next": "Далее",
    "footer": ["Выйти", "Журнал", "Вид", "Имя"],
}


class Skin:
    texts = TEXTS
    text = "#f2f2f7"
    muted = "#8d8da0"
    dim = "#5d5d70"
    accent = "#8b7bff"
    bg = "#0b0b10"
    side = "#0f0f15"
    panel_fill = "#15151d"
    line = "#ffffff14"
    title_font = (True, 700)  # display, weight
    hero_reserve = 0  # room the skin keeps free on the right of the hero

    # ----- big areas
    def titlebar(self, c, W):
        plain_titlebar(c, W, "#08080c", "#9a9aac")

    def window_bg(self, c, W, H):
        pass

    def sidebar_bg(self, c, H):
        c.rect(0, 32, 224, H - 32, 0, fill=self.side)

    def decorate(self, c, W, H, client=False):
        pass

    def sidebar_extra(self, c, H):
        pass

    # ----- pieces
    def write(self, c, x, y, s, size, role="text", weight=500, anchor="ls", max_w=None):
        color = {"text": self.text, "muted": self.muted, "dim": self.dim, "accent": self.accent}.get(role, role)
        return c.text(x, y, s, size, weight, color, anchor=anchor, max_w=max_w)

    def brand(self, c, x, y, small=False):
        s = 32 if small else 36
        c.rect(x, y, s, s, 10, fill=self.accent)
        icon(c, "logo", x + s / 2, y + s / 2, s / 2, "#ffffff")
        self.write(c, x + s + 12, y + s / 2 + (5 if small else 0), "Music Bot", 15, "text", 700)
        if not small:
            self.write(c, x + s + 12, y + s / 2 + 16, self.texts["tagline"], 11.5, "muted", 400)

    def nav(self, c, x, y, w, h, ic, label, active):
        if active:
            c.rect(x, y, w, h, 10, fill=self.accent + "26")
        icon(c, ic, x + 28, y + h / 2, 16, self.accent if active else self.muted)
        self.write(c, x + 48, y + h / 2 + 4.5, label, 13.5, "text" if active else "muted", 600 if active else 500)

    def section(self, c, x, y, s):
        c.text(x, y, s, 10.5, 600, self.dim, tracking=1.2)

    def panel(self, c, x, y, w, h, title=None, right=None):
        c.rect(x, y, w, h, 16, fill=self.panel_fill, outline=self.line)
        if title:
            self.write(c, x + 20, y + 34, title, 16, "text", 700)
        if right:
            self.write(c, x + w - 20, y + 33.5, right, 12, "muted", 500, anchor="rs")

    def chip(self, c, x, y, w, h, title, detail):
        c.rect(x, y, w, h, h / 2, fill="#ffffff0c", outline=self.line)
        c.circle(x + 18, y + h / 2, 4.5, fill="#3ddc97")
        tw = self.write(c, x + 32, y + h / 2 + 4.5, title, 13, "text", 600)
        self.write(c, x + 40 + tw, y + h / 2 + 4.5, detail, 12.5, "muted", 400)

    def button(self, c, x, y, w, h, label, kind="plain", ic=None):
        fill = self.accent if kind == "primary" else "#ffffff12"
        c.rect(x, y, w, h, 10, fill=fill)
        col = "#ffffff" if kind == "primary" else self.text
        self._label(c, x, y, w, h, label, col, ic)

    def _label(self, c, x, y, w, h, label, col, ic, size=12.5, weight=600, font_display=False):
        tw = c.measure(label, size, weight, font_display)
        total = tw + (20 if ic else 0)
        sx = x + (w - total) / 2
        if ic:
            icon(c, ic, sx + 7, y + h / 2, 12, col)
            sx += 20
        c.text(sx, y + h / 2 + size * 0.36, label, size, weight, col, display=font_display)

    def field(self, c, x, y, w, h, placeholder):
        c.rect(x, y, w, h, 12, fill="#00000055", outline=self.line)
        icon(c, "search", x + 22, y + h / 2, 15, self.muted)
        self.write(c, x + 40, y + h / 2 + 4.5, placeholder, 13, "dim", 400)

    def cover(self, c, img, x, y, s):
        c.shadow(x, y, s, s, 14, blur=24, alpha=0.5, dy=10)
        c.image(img, x, y, s, s, 14)

    def small_cover(self, c, img, x, y, s):
        c.image(img, x, y, s, s, 8)

    def hero_bg(self, c, x, y, w, h):
        self.panel(c, x, y, w, h)

    def now_label(self, c, x, y):
        c.text(x, y, self.texts["now"], 11, 700, self.accent, tracking=1.6)

    def track_title(self, c, x, y, s, size=40, anchor="ls"):
        c.text(x, y, s, size, 700, self.text, display=True, anchor=anchor)

    def seek(self, c, x, y, w, pos):
        plain_slider(c, x, y, w, pos, self.text, "#ffffff2a", h=5, knob=13)

    def times(self, c, x, y, w):
        self.write(c, x, y, NOW["elapsed"], 11.5, "muted", 500)
        self.write(c, x + w, y, NOW["total"], 11.5, "muted", 500, anchor="rs")

    def volume(self, c, x, y, w, val):
        icon(c, "volume", x, y, 16, self.muted)
        plain_slider(c, x + 22, y, w - 70, val, self.accent, "#ffffff22", h=4, knob=12)
        self.write(c, x + w, y + 4.5, f"{round(val * 100)}%", 12, "muted", 500, anchor="rs")

    def transport(self, c, cx, cy, big=26):
        icon(c, "prev", cx - big - 30, cy, 18, self.text)
        c.circle(cx, cy, big, fill=self.text)
        icon(c, "pause", cx, cy, big * 0.7, self.bg)
        icon(c, "next", cx + big + 30, cy, 18, self.text)

    def queue_row(self, c, x, y, w, i, title, artist, dur, img, hover):
        if hover:
            c.rect(x + 8, y, w - 16, 48, 10, fill="#ffffff0c")
        self.write(c, x + 24, y + 29, str(i + 1), 12.5, "dim", 600, anchor="ms")
        self.small_cover(c, img, x + 44, y + 6, 36)
        self.write(c, x + 92, y + 22, title, 13.5, "text", 600, max_w=w - 180)
        self.write(c, x + 92, y + 39, artist, 12, "muted", 400)
        self.write(c, x + w - 24, y + 29, dur, 12.5, "muted", 500, anchor="rs")

    def tabs(self, c, x, y, labels):
        c.rect(x, y, 170, 32, 10, fill="#ffffff0a")
        c.rect(x + 3, y + 3, 82, 26, 8, fill="#ffffff16")
        self.write(c, x + 44, y + 20.5, labels[0], 12, "text", 600, anchor="ms")
        self.write(c, x + 127, y + 20.5, labels[1], 12, "muted", 500, anchor="ms")

    def plus_button(self, c, x, y):
        c.rect(x, y, 30, 26, 8, fill="#ffffff0c")
        icon(c, "plus", x + 15, y + 13, 11, self.text)

    def lang(self, c, x, y):
        for code in ("UK", "RU", "EN"):
            active = code == "RU"
            c.rect(x, y, 40, 26, 8, fill="#ffffff14" if active else None)
            self.write(c, x + 20, y + 17.5, code, 11.5, "text" if active else "muted", 600, anchor="ms")
            x += 44

    def status_mark(self, c, cx, cy):
        c.circle(cx, cy, 6, fill="#3ddc97")


# ============================================================ layouts
def main_window(skin: Skin, path):
    T = skin.texts
    W, H = 1200, 800
    c = Canvas(W, H, skin.bg)
    skin.window_bg(c, W, H)
    skin.sidebar_bg(c, H)
    skin.titlebar(c, W)
    skin.brand(c, 22, 52)
    icons = ["power", "gear", "box", "transfer", "terminal"]
    for i, (ic, name) in enumerate(zip(icons, T["nav"])):
        skin.nav(c, 12, 124 + i * 44, 200, 40, ic, name, i == 0)
    skin.section(c, 24, 368, T["library"])
    skin.nav(c, 12, 380, 200, 40, "history", T["recent"], False)
    skin.nav(c, 12, 424, 200, 40, "list", T["playlists"], False)
    skin.sidebar_extra(c, H)
    icon(c, "sparkle", 32, H - 78, 13, skin.muted)
    skin.write(c, 48, H - 73.5, T["setup"], 12.5, "muted", 500)
    skin.lang(c, 18, H - 52)
    skin.write(c, 204, H - 34.5, T["quit"], 12, "muted", 500, anchor="rs")

    # top line
    skin.chip(c, 248, 50, 440, 36, T["status"], T["status_detail"])
    skin.button(c, W - 334, 50, 140, 36, T["check"], "plain", "check")
    skin.button(c, W - 186, 50, 162, 36, T["stop"], "danger", "power")

    # hero
    hx, hy, hw, hh = 248, 104, W - 272, 256
    skin.hero_bg(c, hx, hy, hw, hh)
    cs = 216
    skin.cover(c, NOW_COVER, hx + 20, hy + 20, cs)
    tx = hx + 20 + cs + 28
    skin.now_label(c, tx, hy + 46)
    skin.track_title(c, tx - 2, hy + 98, NOW["title"])
    skin.write(c, tx, hy + 128, f"{NOW['artist']}  ·  канал {CHANNEL}", 15, "muted", 500)
    sw = hx + hw - 24 - tx - skin.hero_reserve
    skin.seek(c, tx, hy + 166, sw, NOW["pos"])
    skin.times(c, tx, hy + 190, sw)
    skin.transport(c, tx + 74, hy + 222)
    skin.volume(c, hx + hw - 24 - 230, hy + 222, 230, VOLUME / 100)

    # queue
    qx, qy, qw, qh = 248, 376, 548, 400
    skin.panel(c, qx, qy, qw, qh, T["queue"], T["save"])
    ry = qy + 54
    for i, (title, artist, dur, seed) in enumerate(QUEUE[:6]):
        skin.queue_row(c, qx, ry, qw, i, title, artist, dur, QUEUE_COVERS[seed], i == 1)
        ry += 48
    skin.write(c, qx + 20, qy + qh - 16, T["queue_more"], 12, "dim", 500)

    # add
    ax, ay, aw = 812, 376, W - 24 - 812
    skin.panel(c, ax, ay, aw, 160, T["add"])
    skin.field(c, ax + 16, ay + 52, aw - 32, 42, T["field"])
    skin.button(c, ax + 16, ay + 106, 128, 40, CHANNEL, "plain", "volume")
    skin.button(c, ax + 152, ay + 106, 96, 40, T["enqueue"], "plain")
    skin.button(c, ax + 256, ay + 106, aw - 272, 40, T["play"], "primary", "play")

    # library
    lx, ly, lh = ax, ay + 176, 400 - 176
    skin.panel(c, lx, ly, aw, lh)
    skin.tabs(c, lx + 16, ly + 16, [T["recent"], T["playlists"]])
    ry = ly + 60
    for title, artist, seed in HISTORY[:4]:
        skin.small_cover(c, HISTORY_COVERS[seed], lx + 16, ry, 34)
        skin.write(c, lx + 62, ry + 15, title, 12.5, "text", 600, max_w=aw - 130)
        skin.write(c, lx + 62, ry + 31, artist, 11.5, "muted", 400)
        skin.plus_button(c, lx + aw - 50, ry + 4)
        ry += 40
    skin.decorate(c, W, H)
    c.save(path)


def client_window(skin: Skin, path):
    T = skin.texts
    W, H = 440, 780
    c = Canvas(W, H, skin.bg)
    skin.window_bg(c, W, H)
    skin.titlebar(c, W)
    skin.brand(c, 20, 48, small=True)
    skin.lang(c, W - 150, 51)

    skin.panel(c, 20, 96, W - 40, 76)
    skin.status_mark(c, 46, 134)
    skin.write(c, 66, 129, T["client_status"], 14, "text", 700, max_w=W - 210)
    skin.write(c, 66, 149, T["client_detail"], 12, "muted", 400, max_w=W - 210)
    skin.button(c, W - 140, 115, 104, 38, T["client_stop"], "danger", "power")

    cs = 208
    skin.cover(c, NOW_COVER, (W - cs) / 2, 192, cs)
    skin.track_title(c, W / 2, 446, NOW["title"], 26, anchor="ms")
    skin.write(c, W / 2, 470, f"{NOW['artist']}  ·  канал {CHANNEL}", 13, "muted", 500, anchor="ms")
    skin.seek(c, 36, 500, W - 72, NOW["pos"])
    skin.times(c, 36, 522, W - 72)
    skin.transport(c, W / 2, 556, 26)

    skin.panel(c, 20, 596, W - 40, 136, T["client_next"], f"ещё {QUEUE_TOTAL}")
    ry = 644
    for title, artist, dur, seed in QUEUE[:2]:
        skin.small_cover(c, QUEUE_COVERS[seed], 36, ry - 6, 34)
        skin.write(c, 82, ry + 9, title, 12.5, "text", 600)
        skin.write(c, 82, ry + 25, artist, 11.5, "muted", 400)
        skin.write(c, W - 36, ry + 16, dur, 12, "muted", 500, anchor="rs")
        ry += 40
    skin.write(c, 20, 766, "Роман", 12, "text", 600)
    x = W - 20
    for label in T["footer"]:
        wdt = skin.write(c, x, 766, label, 12, "muted", 500, anchor="rs")
        x -= wdt + 18
    skin.decorate(c, W, H, client=True)
    c.save(path)
