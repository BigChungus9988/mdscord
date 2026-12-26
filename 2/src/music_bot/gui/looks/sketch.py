"""«Скетчбук»: a notebook page — pencil lines, washi tape, a highlighter and handwriting."""

from __future__ import annotations

import math
import random
from typing import ClassVar

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from ...core.i18n import t
from .base import Hero, Look
from .kit import (
    C,
    F,
    btext,
    draw_img,
    icon,
    noise_tile,
    rr,
    shadow,
    text,
    tw,
    wobble_circle,
    wobble_path,
    wobble_rect,
)

HAND = "Steve"
PEN = "#2d2d35"
BLUE = "#2f5bd3"
CORALM = "#ff6b5b"
YEL = "#ffd84a"
PINK = "#ff92ad"
MINTT = "#7fd8b5"
SKY = "#93bcff"
TAPES = (YEL, PINK, MINTT, SKY)
SEEDS = {"status": 2, "hero": 3, "queue": 4, "add": 5, "lib": 6, "listen": 7, "ver": 8}


def pencil(
    p: QPainter, path: QPainterPath, col: str | QColor = PEN, w: float = 1.7, double: bool = True
) -> None:
    p.setBrush(Qt.BrushStyle.NoBrush)
    pen = QPen(C(col) if isinstance(col, str) else QColor(col), w)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.drawPath(path)
    if double:
        c2 = C(col) if isinstance(col, str) else QColor(col)
        c2.setAlphaF(c2.alphaF() * 0.35)
        pen.setColor(c2)
        pen.setWidthF(w * 0.8)
        p.setPen(pen)
        p.save()
        p.translate(0.9, 0.7)
        p.drawPath(path)
        p.restore()


def tape(p, cx, cy, w, h, angle, col, seed=1) -> None:
    p.save()
    p.translate(cx, cy)
    p.rotate(angle)
    path = QPainterPath()
    path.moveTo(-w / 2, -h / 2)
    path.lineTo(w / 2, -h / 2)
    for k in range(7):
        path.lineTo(w / 2 + (2.5 if k % 2 else -1), -h / 2 + h * (k + 1) / 7)
    path.lineTo(-w / 2, h / 2)
    for k in range(7):
        path.lineTo(-w / 2 + (-2.5 if k % 2 else 1), h / 2 - h * (k + 1) / 7)
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(col, 0.72))
    p.drawPath(path)
    p.setPen(QPen(C("#ffffff", 0.35), 1))
    for k in range(-int(w / 2) + 4, int(w / 2), 7):
        p.drawLine(QPointF(k, -h / 2 + 2), QPointF(k + 4, h / 2 - 2))
    p.restore()


def highlight(p, x, y, w, h, col=YEL, a=0.55, seed=3) -> None:
    rnd = random.Random(seed)
    path = QPainterPath()
    path.moveTo(x + rnd.uniform(0, 4), y + rnd.uniform(0, 3))
    path.lineTo(x + w - rnd.uniform(0, 4), y + rnd.uniform(-1, 2))
    path.lineTo(x + w + rnd.uniform(-2, 3), y + h - rnd.uniform(-1, 2))
    path.lineTo(x + rnd.uniform(-2, 3), y + h + rnd.uniform(-1, 2))
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(col, a))
    p.drawPath(path)


def star(p, cx, cy, r, col=BLUE, seed=1) -> None:
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr_ = r if k % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr_, cy + math.sin(a) * rr_))
    pencil(p, wobble_path(pts, seed, 0.6, 5, True), col, 1.5, False)


def note_doodle(p, cx, cy, s, col=BLUE, seed=1) -> None:
    pencil(p, wobble_circle(cx, cy, s * 0.32, seed, 0.4), col, 1.6, False)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(col, 0.6))
    p.drawEllipse(QPointF(cx, cy), s * 0.25, s * 0.22)
    pts = [(cx + s * 0.3, cy), (cx + s * 0.3, cy - s * 1.1), (cx + s * 0.75, cy - s * 0.85)]
    pencil(p, wobble_path(pts, seed, 0.5, 6), col, 1.6, False)


def headphones(p, cx, cy, s, col=PEN, seed=5) -> None:
    path = QPainterPath()
    path.moveTo(cx - s, cy)
    path.cubicTo(cx - s, cy - s * 1.45, cx + s, cy - s * 1.45, cx + s, cy)
    pencil(p, path, col, 2.2)
    path = QPainterPath()
    path.moveTo(cx - s * 0.86, cy - s * 0.1)
    path.cubicTo(
        cx - s * 0.86, cy - s * 1.25, cx + s * 0.86, cy - s * 1.25, cx + s * 0.86, cy - s * 0.1
    )
    pencil(p, path, col, 1.2, False)
    for sg in (-1, 1):
        x0 = cx + sg * s - (s * 0.34 if sg > 0 else 0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(CORALM, 0.55))
        p.drawRoundedRect(QRectF(x0, cy - s * 0.12, s * 0.34, s * 0.62), 6, 6)
        pencil(
            p, wobble_rect(x0, cy - s * 0.12, s * 0.34, s * 0.62, seed + sg, 0.8), col, 1.8, False
        )


def arrow(p, pts, col=BLUE, seed=2) -> None:
    path = QPainterPath()
    path.moveTo(*pts[0])
    path.cubicTo(QPointF(*pts[1]), QPointF(*pts[2]), QPointF(*pts[3]))
    pencil(p, path, col, 1.8, False)
    (x2, y2), (x3, y3) = pts[2], pts[3]
    a = math.atan2(y3 - y2, x3 - x2)
    for d in (2.6, -2.6):
        p.drawLine(
            QPointF(x3, y3), QPointF(x3 - math.cos(a + d / 6) * 12, y3 - math.sin(a + d / 6) * 12)
        )


def hexagon(x, y, w, h, seed):
    """A button's outline: a long hexagon drawn by hand."""
    pts = [
        (x + h / 3, y),
        (x + w - h / 3, y),
        (x + w, y + h / 2),
        (x + w - h / 3, y + h),
        (x + h / 3, y + h),
        (x, y + h / 2),
    ]
    return wobble_path(pts, seed, 0.8, 8, True)


class Sketch(Look):
    name = "sketch"
    BG = "#faf7f0"
    CARD = "#fffefa"
    INK = PEN
    MUTED = "#6b6a73"
    REMOVE_COLOR = PEN  # the queue row's cross is ink in the mockup
    DIM = "#a3a2aa"
    ACC = BLUE
    ACC2 = "#22a06b"
    ACC3 = YEL
    ON_ACC = "#ffffff"
    FIELD = "#ffffff"
    HEAD = HAND
    BODY = "Alegreya Sans"
    MONO = "Alegreya Sans"
    FOOT_TEXT = "#fffefa"
    COUNT_GAP = 16
    CHIP_GAP = 14
    EYEBROW_H = 34
    LANG_Y = 20
    LANG_H = 40
    TAB_H = 36
    TAB_GAP = 14
    TAB_PAD = 0
    TAB_Y = 2
    TAB_BOX_H = 30
    CLEAR_DX = -6
    TITLE_DX = 8
    PADS: ClassVar[dict[str, float]] = {
        "btn": 3,
        "combo": 3,
        "glyph": 3,
        "thumb": 8,
        "verbadge": 10,
    }
    # the handwritten roles: (baseline under the widget's top, the widget's height, line height)
    BASELINES: ClassVar[dict[str, tuple[float, float, float]]] = {
        "status": (23, 40, 30),
        "cardTitle": (24, 40, 30),
        "footName": (30, 46, 30),
        "appName": (31, 40, 36),
    }

    # ----- strings and fonts -----

    def eyebrow_text(self) -> str:
        return t("Now playing").lower() + ":"

    def tagline(self) -> str:
        return t("my music notebook")

    def hf(self, px, w=400):
        return F(HAND, px, 400)

    def bf(self, px, w=500):
        return F(self.BODY, px * 1.08, w)

    def mf(self, px, w=600):
        return F(self.BODY, px * 1.2, 700)

    def hand(self, px):
        return F(HAND, px, 400)

    def font_for(self, role):
        found = {
            "status": (self.hand(25), PEN),
            "cardTitle": (self.hand(25), PEN),
            "detail": (self.bf(15.5, 500), self.MUTED),
            "count": (self.bf(14.5, 500), self.MUTED),
            "clear": (self.bf(15, 600), CORALM),
            "footName": (self.hand(22), self.FOOT_TEXT),
            "footLink": (
                self.bf(15.5, 500),
                C(self.FOOT_TEXT, 0.82).name(QColor.NameFormat.HexArgb),
            ),
            "appName": (self.hand(28), PEN),
            "tagline": (self.bf(13.5, 500), self.MUTED),
        }.get(role)
        return found or super().font_for(role)

    def classic_font_for(self, role):
        if role in ("status", "cardTitle"):
            return self.bf(19, 800), PEN
        return super().classic_font_for(role)

    def title_font(self, size=56):
        return self.hand(52 * size / 54)

    def title_height(self, px):
        return px * 84 / 54

    def _seed(self, x, y, mod) -> int:
        ox, oy = self.origin
        return int(ox + x + oy + y) % mod

    # ----- the page and the cards -----

    def bg(self, p, W, H) -> None:
        p.fillRect(QRectF(0, 0, W, H), C(self.BG))
        p.setPen(QPen(C("#8fb3e6", 0.28), 1))
        for xx in range(0, int(W), 24):
            p.drawLine(QPointF(xx + 0.5, 0), QPointF(xx + 0.5, H))
        for yy in range(0, int(H), 24):
            p.drawLine(QPointF(0, yy + 0.5), QPointF(W, yy + 0.5))
        tile = noise_tile(160, 160, 0.035, 5)
        for x in range(0, int(W), 160):
            for y in range(0, int(H), 160):
                p.drawImage(x, y, tile)

    def _decor(self, p, x, y, w, h, kind) -> None:
        """The card's pencil edge and its washi tape (drawn on the page and on the card)."""
        seed = SEEDS.get(kind, 0)
        pencil(p, wobble_rect(x, y, w, h, seed + 11, 1.0), PEN, 1.5)
        if kind in ("hero", "queue", "listen", "add"):
            tape(p, x + 46, y + 2, 78, 22, -6 + seed, TAPES[seed % 4], seed)
        if kind in ("hero", "ver"):
            tape(p, x + w - 42, y + 4, 70, 22, 8 - seed, TAPES[(seed + 1) % 4], seed + 9)

    def card_shadow(self, p, x, y, w, h, kind="") -> None:
        shadow(p, rr(x, y, w, h, 4), C("#3a3020", 0.13), 8, 2, 5)
        self._decor(p, x, y, w, h, kind)

    def card_body(self, p, x, y, w, h, kind="") -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.CARD))
        p.drawPath(rr(x, y, w, h, 4))
        self._decor(p, x, y, w, h, kind)

    # ----- controls -----

    def button(self, p, x, y, w, h, label, kind="plain", ic=None, fs=14, hover=False) -> None:
        seed = self._seed(x, y, 97)
        if kind == "accent":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(CORALM).lighter(106) if hover else C(CORALM))
            p.drawPath(rr(x + 2, y + 2, w - 4, h - 4, h / 2.4))
            col = "#ffffff"
        else:
            if kind == "soft":
                highlight(p, x + 4, y + 6, w - 8, h - 12, YEL, 0.9 if hover else 0.75, seed)
            elif hover:
                highlight(p, x + 4, y + 6, w - 8, h - 12, SKY, 0.35, seed)
            col = PEN
        pencil(p, hexagon(x, y, w, h, seed), PEN, 1.6)
        self.label(p, x, y, w, h, label, col, ic, fs, self.bf(fs + 1.5, 700))

    def round_btn(self, p, cx, cy, d, ic, kind="plain", hover=False) -> None:
        if kind == "bare":
            icon(p, ic, cx, cy, 18, PEN)
            return
        ox, oy = self.origin
        seed = int((ox + cx) * 3 + oy + cy) % 89
        p.setPen(Qt.PenStyle.NoPen)
        if kind == "accent":
            p.setBrush(C(CORALM).lighter(106) if hover else C(CORALM))
            col = "#ffffff"
        else:
            p.setBrush(C(YEL, 0.45) if hover else C(self.CARD))
            col = PEN
        p.drawEllipse(QPointF(cx, cy), d / 2 - 1, d / 2 - 1)
        pencil(p, wobble_circle(cx, cy, d / 2, seed, 0.9), PEN, 1.6)
        icon(p, ic, cx + (2 if ic == "play" else 0), cy, d * 0.4, col)

    def round_extent(self, d):
        return d + 8, d + 8

    def slider(self, p, x, y, w, frac, knob=16, big=True) -> None:
        pencil(p, wobble_path([(x, y), (x + w, y)], int(w) % 31, 0.7, 12), C(PEN, 0.55), 1.4, False)
        highlight(
            p,
            x - 2,
            y - (6 if big else 5),
            w * frac + 2,
            12 if big else 10,
            YEL if big else SKY,
            0.8,
            int(w) % 13,
        )
        kx = x + w * frac
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(BLUE))
        p.drawEllipse(QPointF(kx, y), knob / 2 - 1, knob / 2 - 1)
        pencil(
            p,
            wobble_circle(kx, y, knob / 2 + 1, int(self.origin[0] + kx) % 17, 0.6),
            PEN,
            1.4,
            False,
        )

    def dot(self, p, cx, cy, on, color=None) -> None:
        if color:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(color))
            p.drawEllipse(QPointF(cx, cy), 8, 8)
        elif on:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(MINTT))
            p.drawEllipse(QPointF(cx, cy), 8, 8)
        pencil(p, wobble_circle(cx, cy, 9, 7, 0.7), PEN, 1.5, False)
        if on:
            icon(p, "check", cx, cy, 11, PEN, 2)

    TILTS = (-2.5, 2, -1.5, 3, -3, 1.5, -2)
    TAPE_TILTS = (-8, 6, -4, 10, -6, 4, -10)

    def thumb(self, p, img, x, y, s, i=0) -> None:
        p.save()
        p.translate(x + s / 2, y + s / 2)
        p.rotate(self.TILTS[i % 7])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#ffffff"))
        p.drawRect(QRectF(-s / 2 - 3, -s / 2 - 3, s + 6, s + 6))
        if img is None or img.isNull():
            p.setBrush(C(TAPES[i % 4], 0.45))
            p.drawRect(QRectF(-s / 2, -s / 2, s, s))
            note_doodle(p, -s * 0.08, s * 0.18, s * 0.42, PEN, i + 1)
        else:
            draw_img(p, img, -s / 2, -s / 2, s, s)
        p.setPen(QPen(C(PEN, 0.35), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(-s / 2 - 3, -s / 2 - 3, s + 6, s + 6))
        p.restore()
        tape(p, x + s / 2, y - 1, 24, 9, self.TAPE_TILTS[i % 7], TAPES[i % 4], i + 3)

    def thumb_blank(self, p, x, y, s, i=0) -> None:
        self.thumb(p, None, x, y, s, i)

    def count_tag(self, p, x, y, s) -> float:
        return text(p, x, y + 4, s, self.bf(14.5, 500), self.MUTED)

    def count_width(self, s) -> float:
        return tw(s, self.bf(14.5, 500)) + 4 if s else 0

    def field(self, p, x, y, w, h, placeholder=None) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#ffffff"))
        p.drawRect(QRectF(x, y, w, h))
        pencil(p, wobble_rect(x, y, w, h, 41, 0.7), PEN, 1.4)
        icon(p, "search", x + 22, y + h / 2, 16, self.MUTED)

    def field_font(self):
        return self.bf(16, 400)

    def combo(self, p, x, y, w, h, label) -> None:
        pencil(p, hexagon(x, y, w, h, 51), PEN, 1.6)
        icon(p, "volume", x + 20, y + h / 2, 14, BLUE)
        text(p, x + 34, y, label, self.bf(15.5, 700), BLUE, w=w - 34 - 30, h=h)
        icon(p, "chev", x + w - 18, y + h / 2, 12, PEN)

    def chip(self, p, x, y, label) -> float:
        w = self.chip_width(label)
        highlight(p, x, y + 4, w, 20, MINTT, 0.6, 9)
        icon(p, "volume", x + 15, y + 13, 13, PEN)
        text(p, x + 28, y, label, self.bf(15, 700), PEN, h=26)
        return w

    def chip_width(self, label) -> float:
        return 92 + tw(label, self.bf(15, 700)) - tw("Музыка", self.bf(15, 700))

    def eyebrow(self, p, x, y, s) -> float:
        return btext(p, x, y + 20, s, self.hand(24), BLUE)

    def eyebrow_width(self, s) -> float:
        return tw(s, self.hand(24))

    def row_index(self, p, x, y, i, h=48) -> None:
        btext(p, x + 2, y + 31, str(i + 1), self.hand(21), PEN, 22, "c")
        pencil(p, wobble_circle(x + 13, y + 24, 11, i + 2, 0.7), C(PEN, 0.5), 1.1, False)

    def row_highlight(self, p, x, y, w, h) -> None:
        highlight(p, x, y + 4, w, h - 8, YEL, 0.45, 4)

    def tab(self, p, x, y, w, h, label, active) -> None:
        f = self.bf(16, 700)
        ww = tw(label, f)
        text(p, x + 4, y, label, f, PEN if active else self.MUTED, h=26)
        if active:
            cx = x + 4
            pencil(
                p,
                wobble_path([(cx - 2, y + 27), (cx + ww + 2, y + 29)], 3, 0.8, 8),
                BLUE,
                2.2,
                False,
            )
            pencil(
                p,
                wobble_path([(cx + 6, y + 31), (cx + ww - 6, y + 32)], 4, 0.8, 8),
                BLUE,
                1.4,
                False,
            )

    def tab_width(self, label) -> float:
        return tw(label, self.bf(16, 700)) + 8

    def num_badge(self, p, x, y, n) -> None:
        btext(p, x + 1, y + 17, str(n), self.hand(20), BLUE, 20, "c")
        pencil(p, wobble_circle(x + 10, y + 10, 9.5, n * 5, 0.6), BLUE, 1.3, False)

    def version_text(self, number: str) -> str:
        return f"v {number} ✓"

    def ver_badge(self, p, x, y, version) -> None:
        p.save()
        p.translate(x + 60, y + 20)
        p.rotate(-3)
        shadow(p, rr(-60, -16, 120, 32, 2), C("#000000", 0.15), 5, 1, 3)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(YEL))
        p.drawRect(QRectF(-60, -16, 120, 32))
        btext(p, -60, 7, version, self.hand(22), PEN, 120, "c")
        p.restore()

    def ver_badge_size(self):
        return 120, 40

    def logo(self, p, cx, cy) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(YEL, 0.8))
        p.drawEllipse(QPointF(cx, cy), 20, 20)
        pencil(p, wobble_circle(cx, cy, 21, 3, 1.0), PEN, 1.7)
        note_doodle(p, cx - 5, cy + 7, 18, PEN, 3)

    def header(self, p, W, name, tagline) -> None:
        self.logo(p, 46, 40)
        btext(p, 80, 34, name, self.hand(28), PEN)
        text(p, 81, 46, tagline, self.bf(13.5, 500), self.MUTED)

    def lang(self, p, x, y, code, active, hover=False) -> None:
        y += 6
        text(p, x, y, code, self.bf(15, 700), PEN if active or hover else self.MUTED, 40, "c", h=28)
        if active:
            pencil(p, wobble_circle(x + 20, y + 14, 17, 8, 0.8), BLUE, 1.6, False)

    def footer_bg(self, p, W, H) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#2b3756"))
        p.drawRect(QRectF(0, H - 46, W, 46))
        p.setPen(QPen(C("#ffffff", 0.25), 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(0, H - 40), QPointF(W, H - 40))

    def scrollbar(self, p, x, top, bottom, f0, f1) -> None:
        h = bottom - top
        pencil(
            p, wobble_path([(x + 3, top), (x + 3, bottom)], 6, 0.5, 14), C(PEN, 0.25), 1.2, False
        )
        highlight(p, x - 1, top + h * f0, 8, max(12, h * (f1 - f0)), SKY, 0.9, 7)

    def status_places(self, w, h, button_w):
        cy = h / 2
        return 30, 52, cy - 32, cy + 5, QRectF(w - 24 - button_w, cy - 21, button_w, 42)

    # ----- titles -----

    def draw_title(self, p, x, y, s, size, avail, color=None) -> None:
        font = self.title_font(size)
        base = y + 66 * size / 54
        ink = color or PEN
        width = btext(p, x - 2, base, s, font, ink, avail)
        highlight(p, x - 6, base - 12 * size / 54, width + 10, 16 * size / 54, YEL, 0.5, 21)
        btext(p, x - 2, base, s, font, ink, avail)

    def idle_title(self, p, x, y, w, s) -> None:
        btext(p, x, y + 32, s, self.hand(34), PEN, w, "c")

    def hero_places(self, x, y, w, h) -> Hero:
        g = super().hero_places(x, y, w, h)
        g.title_y = g.eyebrow_y + 14
        return g

    # ----- art -----

    def hero_text_x(self, w, h) -> float:
        return 44 + 200 + 52

    def _polaroid(self, p, cx0, cy0, cs, img, angle=-3) -> None:
        p.save()
        p.translate(cx0 + cs / 2, cy0 + cs / 2)
        p.rotate(angle)
        shadow(p, rr(-cs / 2 - 8, -cs / 2 - 8, cs + 16, cs + 30, 2), C("#000000", 0.2), 8, 2, 5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#ffffff"))
        p.drawRect(QRectF(-cs / 2 - 8, -cs / 2 - 8, cs + 16, cs + 30))
        if img is None or img.isNull():
            p.setBrush(C(SKY, 0.3))
            p.drawRect(QRectF(-cs / 2, -cs / 2, cs, cs))
            note_doodle(p, -cs * 0.06, cs * 0.16, cs * 0.36, BLUE, 4)
        else:
            draw_img(p, img, -cs / 2, -cs / 2, cs, cs)
        p.restore()

    def hero_left(self, p, x, y, w, h, img, state) -> float:
        cs = 200
        cx0, cy0 = x + 44, y + 34
        self._polaroid(p, cx0, cy0, cs, img)
        tape(p, cx0 + 8, cy0 - 2, 70, 22, -32, PINK, 1)
        tape(p, cx0 + cs - 4, cy0 + cs + 14, 70, 22, -30, MINTT, 2)
        btext(p, cx0 + 4, cy0 + cs + 26, t("favourite ♥"), self.hand(18), C(PEN, 0.65), cs, "c")
        star(p, cx0 + cs + 28, cy0 + 8, 11, CORALM, 3)
        star(p, cx0 - 22, cy0 + cs - 30, 8, BLUE, 4)
        return cx0 + cs + 52

    def hero_right_width(self, w, h) -> float:
        return 214

    def hero_right(self, p, x, y, w, h, state) -> float:
        rx = x + w - 190
        headphones(p, rx + 92, y + 118, 58)
        note_doodle(p, rx + 34, y + 70, 26, BLUE, 2)
        note_doodle(p, rx + 150, y + 56, 20, CORALM, 4)
        path = QPainterPath()
        path.moveTo(rx + 10, y + 200)
        for k in range(0, 160, 4):
            path.lineTo(rx + 10 + k, y + 200 + math.sin(k / 9) * (14 - abs(k - 80) / 7))
        pencil(p, path, BLUE, 1.6, False)
        btext(p, rx + 6, y + 240, t("louder!"), self.hand(20), C(PEN, 0.6), 170, "c")
        return 214

    def compact_art(self, p, W, y0, y1, img, state) -> None:
        cx = W / 2
        if state.title:
            cs = 160
            self._polaroid(p, cx - cs / 2, y0 + 22, cs, img)
            tape(p, cx - cs / 2 + 8, y0 + 20, 64, 20, -32, PINK, 1)
            tape(p, cx + cs / 2 - 4, y0 + 22 + cs + 14, 64, 20, -30, MINTT, 2)
            star(p, cx + cs / 2 + 34, y0 + 40, 10, CORALM, 3)
            star(p, cx - cs / 2 - 30, y0 + cs - 10, 8, BLUE, 4)
            return
        cy = y0 + 132
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(SKY, 0.35))
        p.drawEllipse(QPointF(cx, cy + 30), 120, 26)
        pencil(
            p,
            wobble_path([(cx - 118, cy + 30), (cx + 118, cy + 30)], 4, 0.8, 10),
            C(PEN, 0.4),
            1.2,
            False,
        )
        headphones(p, cx, cy + 6, 70)
        for dx, dy, s in ((78, -40, 26), (102, -62, 20), (122, -80, 15)):
            btext(p, cx + dx, cy + dy, "z", self.hand(s), BLUE)
        btext(p, cx - 170, y0 + 22, t("it's quiet here for now…"), self.hand(26), C(PEN, 0.75))
        star(p, cx - 150, cy - 30, 9, CORALM, 5)
        star(p, cx + 160, cy + 20, 7, BLUE, 6)

    def page_overlay(self, p, hero, status, compact, state) -> None:
        if not compact or state.title:
            return
        cx = hero.x() + hero.width() / 2
        y0 = hero.y() + 2
        # an arrow from the sleepy headphones up to the button that starts the music
        arrow(
            p,
            [(cx + 30, y0 + 14), (cx + 90, y0 + 14), (cx + 140, y0 + 4), (cx + 160, y0 - 24)],
            CORALM,
            7,
        )

    def queue_empty(self, p, x, y, w, h) -> None:
        text(p, x + 24, y + 58, t("The queue is empty."), self.bf(17, 700), PEN, w - 48)
        text(
            p,
            x + 24,
            y + 82,
            t("Add a link or a song name, and it will play after this one."),
            self.bf(15, 500),
            self.MUTED,
            w - 48,
        )
        yy = y + 128
        for _ in range(2):  # twice over, as a pencil goes
            btext(p, x + 26, yy, "1.", self.hand(22), C(PEN, 0.45))
            pencil(
                p,
                wobble_path([(x + 54, yy + 2), (x + w - 160, yy + 2)], 8, 0.5, 10),
                C(PEN, 0.3),
                1.2,
                False,
            )
        btext(p, x + w - 150, yy, t("add one ↓"), self.hand(24), CORALM)

    def listen_deco(self, p, x, y, w, h) -> None:
        headphones(p, x + w - 92, y + h - 50, 40, PEN, 9)
        note_doodle(p, x + w - 160, y + h - 96, 22, CORALM, 8)
        star(p, x + w - 40, y + 60, 9, BLUE, 9)
