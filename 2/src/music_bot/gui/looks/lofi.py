"""«Лоу-фай»: a cosy room at night: rain on the window, warm lamp light, a sleeping cat."""

from __future__ import annotations

import random
from typing import ClassVar

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

from ...core.i18n import t
from .base import Hero, LibRow, Look, StatusPlaces
from .kit import C, F, cached, draw_img, icon, noise_tile, rr, shadow, text, tw

FONT = "Ubuntu"
BG = "#1a1724"
CARD = "#25212f"
CARD2 = "#2d2839"
LINE = "#3a3347"
TEXT = "#f7eee6"
MUTED = "#b8abb9"
DIM = "#857a8c"
ORANGE = "#ffad5c"
PINK = "#f38ba0"
SAGE = "#8fc7a0"
CREAM = "#fff1c9"
ON_WARM = "#3a2232"


def U(px: float, weight: int = 500, spacing: float = 0.0) -> QFont:
    return F(FONT, px, weight, spacing=spacing)


# ----- the illustrations -----


def leaf(p, x, y, length, angle, width, col) -> None:
    p.save()
    p.translate(x, y)
    p.rotate(angle)
    path = QPainterPath()
    path.moveTo(0, 0)
    path.cubicTo(length * 0.3, -width, length * 0.7, -width, length, 0)
    path.cubicTo(length * 0.7, width, length * 0.3, width, 0, 0)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(col)
    p.drawPath(path)
    p.setPen(QPen(C("#000000", 0.18), 1))
    p.drawLine(QPointF(2, 0), QPointF(length * 0.85, 0))
    p.restore()


def plant(p, x, y, s=1.0, pot="#d0784c") -> None:
    """A potted plant standing with its pot's bottom middle at x,y."""
    rnd = random.Random(4)
    for i in range(9):
        a = -90 + (i - 4) * 19 + rnd.uniform(-6, 6)
        leaf(
            p,
            x,
            y - 30 * s,
            (34 + rnd.uniform(0, 16)) * s,
            a,
            (8 + rnd.uniform(0, 3)) * s,
            C("#7fb58f" if i % 2 else "#5f9a74"),
        )
    path = QPainterPath()
    path.moveTo(x - 20 * s, y - 32 * s)
    path.lineTo(x + 20 * s, y - 32 * s)
    path.lineTo(x + 15 * s, y)
    path.lineTo(x - 15 * s, y)
    path.closeSubpath()
    g = QLinearGradient(x - 20 * s, 0, x + 20 * s, 0)
    g.setColorAt(0, C(pot).lighter(115))
    g.setColorAt(1, C(pot).darker(125))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawPath(path)
    p.setBrush(C(pot).darker(110))
    p.drawRoundedRect(QRectF(x - 22 * s, y - 36 * s, 44 * s, 8 * s), 2, 2)


def cat_back(p, x, y, s=1.0, col="#231d2c") -> None:
    """A cat sitting with its back to us, its bottom middle at x,y."""
    p.save()
    p.translate(x, y)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(col))
    body = QPainterPath()
    body.moveTo(-26, 0)
    body.cubicTo(-30, -30, -20, -52, 0, -54)
    body.cubicTo(20, -52, 30, -30, 26, 0)
    body.closeSubpath()
    p.drawPath(body)
    p.drawEllipse(QPointF(0, -62), 17, 15)
    for sx in (-1, 1):
        ear = QPainterPath()
        ear.moveTo(sx * 6, -72)
        ear.lineTo(sx * 15, -86)
        ear.lineTo(sx * 17, -66)
        ear.closeSubpath()
        p.drawPath(ear)
    tail = QPainterPath()
    tail.moveTo(20, -4)
    tail.cubicTo(44, -2, 48, -22, 38, -30)
    p.setPen(QPen(C(col), 8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(tail)
    p.setPen(QPen(C("#9fb4ff", 0.35), 1.5))  # the window's light on its head
    p.drawArc(QRectF(-17, -77, 34, 30), 30 * 16, 120 * 16)
    p.restore()


def cat_sleep(p, x, y, s=1.0, col="#e9a878") -> None:
    """A ginger cat curled up asleep, its bottom middle at x,y."""
    p.save()
    p.translate(x, y)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    g = QLinearGradient(0, -34, 0, 0)
    g.setColorAt(0, C(col).lighter(110))
    g.setColorAt(1, C(col).darker(120))
    p.setBrush(g)
    p.drawEllipse(QRectF(-38, -34, 76, 36))
    p.setBrush(C(col).darker(105))
    p.drawEllipse(QRectF(10, -40, 32, 28))
    for ex in (16, 34):
        ear = QPainterPath()
        ear.moveTo(ex - 6, -34)
        ear.lineTo(ex, -48)
        ear.lineTo(ex + 6, -34)
        ear.closeSubpath()
        p.drawPath(ear)
    p.setPen(QPen(C("#3a2a2a"), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(QRectF(16, -30, 7, 5), 200 * 16, 140 * 16)
    p.drawArc(QRectF(29, -30, 7, 5), 200 * 16, 140 * 16)
    p.setPen(QPen(C(col).darker(130), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    tail = QPainterPath()
    tail.moveTo(-34, -6)
    tail.cubicTo(-44, 6, -6, 10, 8, 0)
    p.drawPath(tail)
    p.setPen(QPen(C(col).darker(118), 2))
    for i in range(3):
        p.drawArc(QRectF(-26 + i * 12, -30, 10, 12), 60 * 16, 60 * 16)
    p.restore()
    text(p, x + 40 * s, y - 70 * s, "z", F("Comfortaa", 13 * s, 700), C(CREAM, 0.7))
    text(p, x + 50 * s, y - 86 * s, "z", F("Comfortaa", 10 * s, 700), C(CREAM, 0.5))


def mug(p, x, y, s=1.0) -> None:
    p.save()
    p.translate(x, y)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    g = QLinearGradient(-12, 0, 12, 0)
    g.setColorAt(0, C("#f3e6d8"))
    g.setColorAt(1, C("#c9b8a8"))
    p.setBrush(g)
    p.drawRoundedRect(QRectF(-12, -26, 24, 26), 4, 4)
    p.setPen(QPen(C("#d9c8b8"), 3.5))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QRectF(9, -20, 11, 12))
    icon(p, "heart", 0, -13, 9, "#f38ba0")
    p.setPen(QPen(C("#ffffff", 0.35), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for dx in (-4, 4):
        path = QPainterPath()
        path.moveTo(dx, -30)
        path.cubicTo(dx - 5, -38, dx + 5, -44, dx, -54)
        p.drawPath(path)
    p.restore()


def books(p, x, y, s=1.0) -> None:
    p.save()
    p.translate(x, y)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    for i, (w, h, col) in enumerate(
        ((60, 11, "#8fb3c9"), (54, 10, "#f38ba0"), (64, 12, "#e8c07a"))
    ):
        p.setBrush(C(col))
        p.drawRoundedRect(QRectF(-w / 2 + (i - 1) * 3, -(i + 1) * 12, w, h), 2, 2)
        p.setBrush(C("#ffffff", 0.25))
        p.drawRect(QRectF(-w / 2 + (i - 1) * 3 + 6, -(i + 1) * 12 + 3, 3, h - 6))
    p.restore()


def fairy_lights(p, x0, x1, y, sag, n=9, seed=2) -> None:
    path = QPainterPath()
    path.moveTo(x0, y)
    path.quadTo((x0 + x1) / 2, y + sag * 2, x1, y)
    p.setPen(QPen(C("#3b3247"), 1.4))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)
    cols = ["#ffcf7a", "#ffad5c", "#f38ba0", "#fff1c9"]
    for i in range(1, n):
        pt = path.pointAtPercent(i / n)
        col = C(cols[(i + seed) % 4])
        g = QRadialGradient(pt + QPointF(0, 5), 16)
        c = QColor(col)
        c.setAlphaF(0.55)
        g.setColorAt(0, c)
        c2 = QColor(col)
        c2.setAlphaF(0)
        g.setColorAt(1, c2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(pt + QPointF(0, 5), 16, 16)
        p.setBrush(col)
        p.drawEllipse(pt + QPointF(0, 5), 3.2, 4.2)


def night_window(p, x, y, w, h, seed=3) -> None:
    """The view through a rainy window at night, with its frame and sill."""
    rnd = random.Random(seed)
    p.save()
    frame = 12
    sill = 26
    gx, gy, gw, gh = x + frame, y + frame, w - frame * 2, h - frame - sill
    g = QLinearGradient(0, gy, 0, gy + gh)
    g.setColorAt(0, C("#15193a"))
    g.setColorAt(0.55, C("#33305e"))
    g.setColorAt(1, C("#7a4a78"))
    p.fillRect(QRectF(gx, gy, gw, gh), g)
    p.setClipRect(QRectF(gx, gy, gw, gh), Qt.ClipOperation.IntersectClip)
    for _ in range(28):
        p.setPen(C("#ffffff", rnd.uniform(0.2, 0.8)))
        p.drawPoint(QPointF(gx + rnd.random() * gw, gy + rnd.random() * gh * 0.5))
    mx, my = gx + gw * 0.72, gy + gh * 0.24
    mg = QRadialGradient(QPointF(mx, my), 70)
    mg.setColorAt(0, C(CREAM, 0.45))
    mg.setColorAt(1, C(CREAM, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(mg)
    p.drawEllipse(QPointF(mx, my), 70, 70)
    p.setBrush(C("#fff3d6"))
    p.drawEllipse(QPointF(mx, my), 19, 19)
    p.setBrush(C("#e9d9b6"))
    p.drawEllipse(QPointF(mx - 6, my - 4), 4, 4)
    p.drawEllipse(QPointF(mx + 6, my + 6), 3, 3)
    layers = (
        ("#2b2950", "#8b7fb8", 0.28, 0.55, 26, 50, 0.25),
        ("#191632", "#ffc47a", 0.18, 0.42, 22, 46, 0.65),
    )
    for layer, (col, lit, hmin, hmax, wmin, wmax, a) in enumerate(layers):
        xx = gx - 10
        while xx < gx + gw:
            bw = rnd.randint(wmin, wmax)
            bh = gh * rnd.uniform(hmin, hmax)
            top = gy + gh - bh
            p.setBrush(C(col))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(xx, top, bw - 3, bh))
            if layer == 1 and rnd.random() < 0.3:
                p.drawRect(QRectF(xx + bw * 0.3, top - 14, 4, 14))
                p.drawEllipse(QRectF(xx + bw * 0.2, top - 22, 14, 10))
            for wy in range(int(top + 8), int(gy + gh - 6), 10):
                for wx in range(int(xx + 5), int(xx + bw - 8), 8):
                    if rnd.random() < (0.22 if layer else 0.12):
                        p.fillRect(QRectF(wx, wy, 4, 5), C(lit, a * rnd.uniform(0.6, 1)))
            xx += bw
    for _ in range(70):  # rain on the glass
        rx, ry = gx + rnd.random() * gw, gy + rnd.random() * gh
        ln = rnd.uniform(10, 26)
        p.setPen(QPen(C("#cfd8ff", rnd.uniform(0.10, 0.28)), 1))
        p.drawLine(QPointF(rx, ry), QPointF(rx - ln * 0.18, ry + ln))
    for _ in range(26):
        rx, ry = gx + rnd.random() * gw, gy + rnd.random() * gh
        r = rnd.uniform(1.4, 3.4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#dfe6ff", 0.18))
        p.drawEllipse(QPointF(rx, ry), r, r * 1.15)
        p.setBrush(C("#ffffff", 0.5))
        p.drawEllipse(QPointF(rx - r * 0.3, ry - r * 0.35), r * 0.3, r * 0.3)
    rg = QRadialGradient(QPointF(gx, gy + gh), gw * 0.9)  # the room's warm light in the glass
    rg.setColorAt(0, C(ORANGE, 0.22))
    rg.setColorAt(1, C(ORANGE, 0))
    p.setBrush(rg)
    p.drawRect(QRectF(gx, gy, gw, gh))
    p.restore()
    p.save()
    wood = QLinearGradient(x, 0, x + w, 0)
    wood.setColorAt(0, C("#5b3c33"))
    wood.setColorAt(0.5, C("#74503f"))
    wood.setColorAt(1, C("#5b3c33"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(wood)
    outer = QPainterPath()
    outer.addRect(QRectF(x, y, w, h - sill + 4))
    inner = QPainterPath()
    inner.addRect(QRectF(gx, gy, gw, gh))
    p.drawPath(outer.subtracted(inner))
    p.drawRect(QRectF(gx + gw / 2 - 4, gy, 8, gh))
    p.drawRect(QRectF(gx, gy + gh * 0.46 - 4, gw, 8))
    p.setPen(QPen(C("#000000", 0.25), 1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRect(QRectF(gx, gy, gw, gh))
    p.setPen(QPen(C("#ffd9a8", 0.18), 1))
    p.drawLine(QPointF(x + 1, y + 1), QPointF(x + w - 1, y + 1))
    sg = QLinearGradient(0, y + h - sill, 0, y + h)
    sg.setColorAt(0, C("#8a5f49"))
    sg.setColorAt(0.2, C("#7a5341"))
    sg.setColorAt(1, C("#4e342a"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(sg)
    p.drawRoundedRect(QRectF(x - 8, y + h - sill, w + 16, sill), 4, 4)
    p.setBrush(C("#ffd9a8", 0.2))
    p.drawRect(QRectF(x - 6, y + h - sill, w + 12, 2))
    p.restore()


def curtain(p, x, y, w, h, flip=False) -> None:
    p.save()
    if flip:
        p.translate(2 * x + w, 0)
        p.scale(-1, 1)
    path = QPainterPath()
    path.moveTo(x, y)
    path.lineTo(x + w, y)
    path.cubicTo(x + w * 0.55, y + h * 0.35, x + w * 0.9, y + h * 0.7, x + w * 0.35, y + h)
    path.lineTo(x, y + h)
    path.closeSubpath()
    g = QLinearGradient(x, 0, x + w, 0)
    for i in range(7):
        g.setColorAt(i / 6, C("#c9716f") if i % 2 == 0 else C("#a85a5c"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawPath(path)
    p.setBrush(C("#000000", 0.12))
    p.drawRect(QRectF(x, y, w + 6, 6))
    p.restore()


def polaroid(p, cx, cy, size, img, angle=-3.5, caption="") -> None:
    p.save()
    p.translate(cx, cy)
    p.rotate(angle)
    W, H = size + 22, size + 58
    shadow(p, rr(-W / 2, -H / 2, W, H, 4), C("#000000", 0.6), 16, 4, 10)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C("#f4ece0"))
    p.drawRoundedRect(QRectF(-W / 2, -H / 2, W, H), 3, 3)
    if img is None or img.isNull():
        p.setBrush(C("#2a2340"))
        p.drawRoundedRect(QRectF(-size / 2, -H / 2 + 11, size, size), 2, 2)
    else:
        draw_img(p, img, -size / 2, -H / 2 + 11, size, size, 2)
    text(p, -W / 2, H / 2 - 44, caption, U(13, 700), "#6b5a6b", W, "c", h=36)
    p.rotate(4)  # the tape
    p.setBrush(C("#f3d9a0", 0.75))
    p.drawRect(QRectF(-34, -H / 2 - 12, 68, 22))
    p.restore()


_PHOTO: dict[int, QImage] = {}


def window_photo(size: int) -> QImage:
    """The night window with the cat and the mug: the polaroid's picture while nothing plays."""
    found = _PHOTO.get(size)
    if found is None:
        found = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
        found.fill(QColor("#2a2340"))
        q = QPainter(found)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        night_window(q, -10, 0, size + 20, size + 8, seed=9)
        cat_back(q, size * 0.38, size - 6, 0.75)
        mug(q, size * 0.66, size - 6, 0.8)
        q.end()
        _PHOTO[size] = found
    return found


def room(p, ax, y, art_w, h) -> None:
    """The right of the hero card: a window at night with curtains, the cat, a mug and a plant."""
    glow = QRadialGradient(QPointF(ax + art_w * 0.5, y + h * 0.55), art_w * 0.75)
    glow.setColorAt(0, C("#7a6bd6", 0.18))
    glow.setColorAt(1, C("#7a6bd6", 0))
    p.fillRect(QRectF(ax - 80, y, art_w + 80, h), glow)
    night_window(p, ax + 30, y + 26, art_w - 60, h - 26)
    curtain(p, ax + 14, y + 16, 50, h - 44)
    curtain(p, ax + art_w - 64, y + 16, 50, h - 44, flip=True)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C("#3b2a24"))
    p.drawRoundedRect(QRectF(ax + 8, y + 12, art_w - 16, 6), 3, 3)
    p.setBrush(C("#5b3c33"))
    p.drawEllipse(QPointF(ax + 10, y + 15), 6, 6)
    p.drawEllipse(QPointF(ax + art_w - 10, y + 15), 6, 6)
    cat_back(p, ax + art_w * 0.36, y + h - 26, 0.8)
    mug(p, ax + art_w * 0.56, y + h - 26, 0.9)
    plant(p, ax + art_w * 0.74, y + h - 26, 0.78)


ART_W = 360


class Lofi(Look):
    name = "lofi"
    dark = True
    BG = BG
    CARD = CARD
    INK = TEXT
    MUTED = MUTED
    DIM = DIM
    ACC = ORANGE
    ACC2 = SAGE
    ACC3 = PINK
    ON_ACC = ON_WARM
    FIELD = "#1c1926"
    FOOT_TEXT = TEXT
    HEAD = FONT
    BODY = FONT
    MONO = FONT
    TAG = "lo-fi radio · discord"
    PLACEHOLDER = DIM

    FOOT_H = 56
    FOOT_FADE = 58
    FOOT_TEXT_Y = 46
    FOOT_TEXT_H = 44
    HERO_H = 264
    WIDE_COLUMNS_MIN = 378
    QUEUE_ROW = 56
    LIB_ROW = 54
    BOTTOM_H = 216
    STATUS_BUTTON = (210, 190)
    COUNT_GAP = 12
    CHIP_GAP = 14
    CHIP_DY = -3
    CHIP_H = 26
    EYEBROW_H = 20
    TITLE_DX = 2
    TAB_H = 32
    TAB_GAP = 6
    TAB_PAD = 2
    TAB_Y = 2
    TAB_BOX_H = 36
    CLEAR_DX = -2
    LANG_W, LANG_H, LANG_STEP, LANG_Y, LANG_RIGHT = 38, 30, 40, 24, 142
    QUEUE_TOP = 66
    LIB_TOP = 62
    SEEK_KNOB = 18
    VOLUME_KNOB = 14
    VOLUME_W = 120
    VOLUME_LABEL_DX = 150
    TRANSPORT = ((20, 40), (84, 56), (148, 40))
    TRANSPORT_COMPACT = ((-70, 40), (0, 56), (70, 40))
    COMPACT_VOLUME = (-120, -100, 180, 92)
    COMPACT_HERO = 420
    COMPACT_HERO_TRACK = 470
    QUEUE_EMPTY_H = 154
    CARD_TITLE_Y = 20
    STEPS_TOP, STEP_SPACING, STEP_H = 54, 22, 22
    COOKIES_W = 180
    VERSION_PLACES: ClassVar[dict[str, float]] = {
        "badge": 56,
        "line": 96,
        "sub": 120,
        "button": 58,
        "check_w": 210,
        "button_h": 38,
    }
    LIB_ROW_PLACES = LibRow(
        thumb=(0, 4, 42),
        title=(56, 4),
        sub=(56, 26),
        button_y=25,
        button_right=18,
    )

    TIME_HOVER_SHIFT = 0
    REMOVE_ON_HOVER = True
    QUEUE_BAR_ALWAYS = True
    DISABLED_OPACITY = 0.45
    SLIDER_DISABLED_OPACITY = 1.0  # the mockup: the volume stays bright while nothing plays
    STOP_KIND = "rose"
    COMPACT_ROLES: ClassVar[dict[str, str]] = {"detail": "detailCompact"}
    PADS: ClassVar[dict[str, float]] = {"dot": 16}

    _compact = False  # the hero is drawn in one column (set as the hero is painted)

    def eyebrow_text(self) -> str:
        return t("Now playing").lower()

    # ----- fonts -----

    def hf(self, px, w=700):
        return U(px, w)

    def bf(self, px: float, w: int = 500) -> QFont:
        return U(px, w)

    def mf(self, px: float, w: int = 700) -> QFont:
        return U(px, w)

    def title_font(self, size: float = 44) -> QFont:
        return U(size, 700, -0.5 if size > 30 else 0.0)

    def font_for(self, role):
        found = {
            "status": (U(18, 700), TEXT),
            "detail": (U(15), MUTED),
            "detailCompact": (U(14), MUTED),
            "host": (U(13), MUTED),
            "cardTitle": (U(17, 700), TEXT),
            "count": (U(14), DIM),
            "sub": (U(18), MUTED),
            "time": (U(14, 700), MUTED),
            "volume": (U(14 if self._compact else 15, 700), TEXT),
            "rowTitle": (U(16, 700), TEXT),
            "rowSub": (U(14), MUTED),
            "rowTime": (U(15), MUTED),
            "step": (U(15), TEXT),
            "note": (U(14), MUTED),
            "verLine": (U(15), TEXT),
            "verSub": (U(14), MUTED),
            "empty": (U(16, 700), TEXT),
            "emptySub": (U(13.5), MUTED),
            "idleSub": (U(15), MUTED),
            "link": (U(15), MUTED),
            "clear": (U(15), MUTED),
            "footName": (U(14, 700), TEXT),
            "footLink": (U(15), MUTED),
            "result": (U(14), MUTED),
            "appName": (U(18, 700), TEXT),
            "tagline": (U(13), DIM),
        }
        return found.get(role) or super().font_for(role)

    # ----- the window -----

    def bg(self, p, W, H) -> None:
        p.fillRect(QRectF(0, 0, W, H), C(BG))
        g = QRadialGradient(QPointF(W * 0.08, H * 1.02), W * 0.55)
        g.setColorAt(0, C(ORANGE, 0.16))
        g.setColorAt(1, C(ORANGE, 0))
        p.fillRect(QRectF(0, 0, W, H), g)
        g = QRadialGradient(QPointF(W * 0.85, -40), W * 0.5)
        g.setColorAt(0, C("#6b6bd6", 0.13))
        g.setColorAt(1, C("#6b6bd6", 0))
        p.fillRect(QRectF(0, 0, W, H), g)
        tile = noise_tile(128, 128, 0.05, 7, dark=True)
        for x in range(0, int(W), 128):
            for y in range(0, int(H), 128):
                p.drawImage(x, y, tile)
        wide = W >= 800
        x0 = W / 2 - W / 4 + (0 if wide else 5)
        x1 = W / 2 + W / 4 + (0 if wide else 5)
        fairy_lights(p, x0, x1, 4, 14 if wide else 12, max(7, round((x1 - x0) / 60)))

    def header(self, p, W, name, tagline) -> None:
        self.logo(p, 45, 39)
        text(p, 78, 17, name, U(18, 700), TEXT)
        text(p, 78, 41, tagline, U(13), DIM)

    def logo(self, p, cx, cy) -> None:
        shadow(p, rr(cx - 21, cy - 21, 42, 42, 21), C(ORANGE, 0.6), 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(ORANGE))
        p.drawEllipse(QRectF(cx - 21, cy - 21, 42, 42))
        icon(p, "note", cx, cy, 21, ON_WARM)

    def lang(self, p, x, y, code, active, hover=False) -> None:
        if active:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(CARD2))
            p.drawRoundedRect(QRectF(x, y, 38, 30), 10, 10)
        color = ORANGE if active else (MUTED if hover else DIM)
        text(p, x, y, code, U(12, 700), color, 38, "c", h=30)

    def footer_bg(self, p, W, H) -> None:
        pass  # the footer is a fade over the page (footer_fade)

    def footer_fade(self, p, W, H) -> None:
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, C(BG, 0))
        g.setColorAt(0.35, C(BG, 0.92))
        g.setColorAt(1, C(BG, 1))
        p.fillRect(QRectF(0, 0, W, H), g)

    def footer_places(self):
        return 24, 26

    def scrollbar(self, p, x, top, bottom, f0, f1) -> None:
        h = bottom - top
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#2a2535"))
        p.drawRoundedRect(QRectF(x, top, 6, h), 3, 3)
        p.setBrush(C("#5a5068"))
        p.drawRoundedRect(QRectF(x, top + h * f0, 6, max(12, h * (f1 - f0))), 3, 3)

    def list_scrollbar(self, p, x, top, bottom, f0, f1) -> None:
        """A list's bar: a short pill beside the rows."""
        h = bottom - top - 6
        length = min(110, max(24, h * (f1 - f0)))
        room = max(1e-6, 1 - (f1 - f0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#4a4258"))
        p.drawRoundedRect(QRectF(x + 1, top + 6 + (h - length) * f0 / room, 4, length), 2, 2)

    # ----- cards -----

    @staticmethod
    def _radius(kind) -> float:
        return {"status": 22, "hero": 24}.get(kind, 20)

    def card_shadow(self, p, x, y, w, h, kind="") -> None:
        shadow(p, rr(x, y, w, h, self._radius(kind)), C("#05030a", 0.55), 16, 0, 8)

    def card_body(self, p, x, y, w, h, kind="") -> None:
        r = self._radius(kind)
        fill = "#221e2c" if kind == "hero" else CARD
        g = QLinearGradient(0, y, 0, y + h)
        g.setColorAt(0, C(fill).lighter(106))
        g.setColorAt(1, C(fill))
        p.setPen(QPen(C(LINE), 1))
        p.setBrush(g)
        p.drawPath(rr(x + 0.5, y + 0.5, w - 1, h - 1, r))
        p.setPen(QPen(C("#ffffff", 0.05), 1))
        p.drawLine(QPointF(x + r, y + 1.5), QPointF(x + w - r, y + 1.5))

    # ----- buttons -----

    def button(self, p, x, y, w, h, label, kind="plain", ic=None, fs=14, hover=False) -> None:
        if kind == "accent":
            g = QLinearGradient(0, y, 0, y + h)
            g.setColorAt(0, C("#ffc88a" if hover else "#ffbe78"))
            g.setColorAt(1, C("#ffb76a" if hover else ORANGE))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawPath(rr(x, y, w, h, 14))
            col = ON_WARM
        elif kind == "rose":
            p.setPen(QPen(C(PINK, 0.65 if hover else 0.5), 1))
            p.setBrush(C(PINK, 0.2 if hover else 0.14))
            p.drawPath(rr(x + 0.5, y + 0.5, w - 1, h - 1, 14))
            col = "#ffc2cd"
        else:
            p.setPen(QPen(C("#5a5068" if hover else "#4a4258"), 1))
            p.setBrush(C("#3a3348" if hover else "#342e41"))
            p.drawPath(rr(x + 0.5, y + 0.5, w - 1, h - 1, 14))
            col = TEXT
        self.label(p, x, y, w, h, label, col, ic, fs, font=U(15 if fs >= 14 else 14, 700))

    def button_shadow(self, p, x, y, w, h, kind) -> None:
        if kind == "accent":
            shadow(p, rr(x, y, w, h, 14), C(ORANGE, 0.45), 12, 0, 5)

    def round_btn(self, p, cx, cy, d, ic, kind="plain", hover=False) -> None:
        if kind == "bare":
            icon(p, ic, cx, cy, 16 if self._compact else 18, MUTED)
            return
        if kind == "accent":
            g = QLinearGradient(0, cy - d / 2, 0, cy + d / 2)
            g.setColorAt(0, C("#ffcf9a" if hover else "#ffc58a"))
            g.setColorAt(1, C(ORANGE))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawEllipse(QPointF(cx, cy), d / 2, d / 2)
            icon(p, ic, cx + (2 if ic == "play" else 0), cy, d * 0.4, ON_WARM)
            return
        p.setPen(QPen(C("#5a5068" if hover else "#4a4258"), 1))
        p.setBrush(C("#3a3348" if hover else "#342e41"))
        p.drawEllipse(QPointF(cx, cy), d / 2 - 0.5, d / 2 - 0.5)
        icon(p, ic, cx + (1 if ic == "play" else 0), cy, d * 0.42, TEXT)

    def round_shadow(self, p, cx, cy, d, kind) -> None:
        if kind == "accent":
            shadow(p, rr(cx - d / 2, cy - d / 2, d, d, d / 2), C(ORANGE, 0.6), 18, 0, 6)

    def slider(self, p, x, y, w, frac, knob=16, big=True) -> None:
        h = 8 if big else 6
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#3a3347"))
        p.drawRoundedRect(QRectF(x, y - h / 2, w, h), h / 2, h / 2)
        fw = w * frac
        g = QLinearGradient(x, 0, x + max(1.0, fw), 0)
        g.setColorAt(0, C(PINK))
        g.setColorAt(1, C(ORANGE))
        p.setBrush(g)
        p.drawRoundedRect(QRectF(x, y - h / 2, fw, h), h / 2, h / 2)
        if knob:
            shadow(
                p,
                rr(x + fw - knob / 2, y - knob / 2, knob, knob, knob / 2),
                C("#000000", 0.5),
                5,
                0,
                2,
            )
            p.setBrush(C(CREAM))
            p.drawEllipse(QPointF(x + fw, y), knob / 2, knob / 2)
            p.setBrush(C(ORANGE))
            p.drawEllipse(QPointF(x + fw, y), knob / 5, knob / 5)

    def dot(self, p, cx, cy, on, color=None) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        if color:
            p.setBrush(C(color))
        elif on:
            shadow(p, rr(cx - 7, cy - 7, 14, 14, 7), C(SAGE, 0.9), 10)
            p.setBrush(C(SAGE))
        else:
            p.setBrush(C(DIM))
        p.drawEllipse(QPointF(cx, cy), 6, 6)

    def thumb(self, p, img, x, y, s, i=0) -> None:
        if img is None or img.isNull():
            self.thumb_blank(p, x, y, s, i)
            return
        draw_img(p, img, x, y, s, s, 10)

    def thumb_blank(self, p, x, y, s, i=0) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(CARD2))
        p.drawPath(rr(x, y, s, s, 10))
        icon(p, "note", x + s / 2, y + s / 2, s * 0.42, DIM)

    # ----- small parts -----

    def count_tag(self, p, x, y, s) -> float:
        return text(p, x, y + 2, s, U(14), DIM)

    def count_width(self, s) -> float:
        return tw(s, U(14)) + 4 if s else 0

    def field(self, p, x, y, w, h, placeholder=None) -> None:
        p.setPen(QPen(C("#40384e"), 1))
        p.setBrush(C("#1c1926"))
        p.drawPath(rr(x + 0.5, y + 0.5, w - 1, h - 1, 14))
        icon(p, "search", x + 22, y + h / 2, 16, DIM)

    def field_font(self) -> QFont:
        return U(16)

    def combo(self, p, x, y, w, h, label) -> None:
        p.setPen(QPen(C(SAGE, 0.45), 1))
        p.setBrush(C(SAGE, 0.10))
        p.drawPath(rr(x + 0.5, y + 0.5, w - 1, h - 1, 14))
        icon(p, "volume", x + 20, y + h / 2, 14, SAGE)
        text(p, x + 34, y, label, U(15, 700), SAGE, w - 34 - 30, h=h)
        icon(p, "chev", x + w - 16, y + h / 2, 12, SAGE)

    def chip(self, p, x, y, label) -> float:
        w = self.chip_width(label)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(SAGE, 0.16))
        p.drawRoundedRect(QRectF(x, y, w, 26), 13, 13)
        icon(p, "volume", x + 17, y + 13, 13, SAGE)
        text(p, x + 30, y, label, U(14, 700), SAGE, h=26)
        return w

    def chip_width(self, label) -> float:
        return 96 + tw(label, U(14, 700)) - tw("Музыка", U(14, 700))

    def eyebrow(self, p, x, y, s) -> float:
        icon(p, "note", x + 6, y + 10, 14, ORANGE)
        return 20 + text(p, x + 20, y, s, U(13, 700), ORANGE, h=20)

    def eyebrow_width(self, s) -> float:
        return 20 + tw(s, U(13, 700))

    def queue_title_y(self) -> float:
        return 20

    def save_button(self, w) -> QRectF:
        return QRectF(w - 22 - 214, 15, 214, 36)

    def shuffle_center(self, w, save_w):
        return w - 22 - save_w - 28, 33, 36

    def queue_list_rect(self, W, H, more) -> QRectF:
        # the list's bar (its 6 px, drawn 4 wide) sits 14 px from the card's right edge
        return QRectF(12, self.QUEUE_TOP - 2, W - 15, H - self.QUEUE_TOP + 2 - 4 - more)

    def queue_row_rects(self, W, title_h, sub_h) -> dict:
        return {
            "title": QRectF(96, 6, W - 213, title_h),
            "sub": QRectF(96, 28, W - 213, sub_h),
            "length": QRectF(W - 45 - 100, 2, 100, 50),
            "remove": QRectF(W - 31 - 14, 27 - 14, 28, 28),
        }

    def queue_row(self, p, w, h, number, hover, picture, title_end=0.0, time_x=0.0) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        if hover:
            p.setBrush(C(CARD2))
            p.drawRoundedRect(QRectF(0, 0, w - 9, 54), 14, 14)
            icon(p, "drag", 16, 27, 14, DIM)
        else:
            p.setBrush(C("#302a3c"))
            p.drawEllipse(QPointF(16, 27), 12, 12)
            text(p, 4, 2, str(number), U(11.5, 700), MUTED, 24, "c", h=50)
        self.thumb(p, picture, 40, 6, 42, number - 1)

    def add_places(self, W) -> dict:
        bw = (W - 60) / 3
        return {
            "title": (24, 20),
            "field": QRectF(20, 58, W - 40, 46),
            "row_y": 116,
            "row_h": 40,
            "left": 20,
            "right": W - 20,
            "widths": [bw + 30, bw - 15, bw - 15],
        }

    def tab(self, p, x, y, w, h, label, active) -> None:
        if active:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(ORANGE, 0.16))
            p.drawRoundedRect(QRectF(x, y, w, h), 12, 12)
        text(p, x, y, label, U(13, 700), ORANGE if active else MUTED, w, "c", h=h)

    def tab_width(self, label) -> float:
        return tw(label, U(13, 700)) + 26

    def num_badge(self, p, x, y, n) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(ORANGE, 0.18))
        p.drawEllipse(QPointF(x + 10, y + 10), 10, 10)
        text(p, x, y, str(n), U(12, 700), ORANGE, 20, "c", h=20)

    def step_row(self, p, w, h, n, s) -> None:
        if n is None:
            text(p, 0, 0, s, U(14), MUTED, w)
            return
        self.num_badge(p, 0, 0, n)
        text(p, 28, 0, s, U(15), TEXT, w - 28)

    def ver_badge(self, p, x, y, version) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(SAGE, 0.16))
        p.drawRoundedRect(QRectF(x, y, 96, 28), 12, 12)
        text(p, x, y, version, U(14, 700), SAGE, 96, "c", h=28)

    # ----- places -----

    def status_places(self, w: float, h: float, button_w: float) -> StatusPlaces:
        cy = h / 2
        return 31, 52, cy - 25, cy + 3, QRectF(w - 18 - button_w, cy - 21, button_w, 42)

    def hero_text_x(self, w, h) -> float:
        return 270

    def hero_right_width(self, w, h) -> float:
        return ART_W + 34

    def hero_places(self, x, y, w, h) -> Hero:
        tx = x + self.hero_text_x(w, h)
        right = x + w - (self.hero_right_width(w, h) if self.hero_right_shown(w, h) else 28)
        ey = y + 30
        return Hero(
            tx=tx,
            right=right,
            eyebrow_y=ey,
            title_y=ey + 28,
            title_px=44,
            sub_y=ey + 88,
            seek_y=y + h - 92,
            times_y=y + h - 80,
            controls_y=y + h - 40,
            volume_x=right - 190,
        )

    IDLE_PX = 24

    def compact_places(self, W, track) -> dict:
        if track:
            return {"title": 258, "sub": 294, "seek": 334, "controls": 396, "volume": 448}
        return {"title": 258, "sub": 292, "controls": 352, "volume": 404}

    # ----- titles -----

    def draw_title(self, p, x, y, s, size, avail, color=None) -> None:
        text(p, x - 4, y, s, self.title_font(size), color or TEXT, avail + 2)

    def idle_title(self, p, x, y, w, s) -> None:
        text(p, x, y, s, U(24, 700), TEXT, w, "c")

    # ----- art -----

    def _caption(self, state) -> str:
        return f"{state.title.lower()} ♡" if state.title else t("quiet… turn the music on")

    def _picture(self, state):
        if state.title and state.cover is not None and not state.cover.isNull():
            return state.cover
        return window_photo(320)

    def hero_left(self, p, x, y, w, h, img, state) -> float:
        self._compact = False
        polaroid(p, x + 138, y + h / 2 + 4, 172, self._picture(state), -3.5, self._caption(state))
        return x + self.hero_text_x(w, h)

    def hero_right(self, p, x, y, w, h, state) -> float:
        ratio = p.device().devicePixelRatioF() if p.device() is not None else 1.0
        art = cached(("lofi", "room"), ART_W + 80, h, lambda q: room(q, 80, 0, ART_W, h), ratio)
        p.save()
        p.setClipPath(rr(x, y, w, h, 24), Qt.ClipOperation.IntersectClip)
        p.drawPixmap(QPointF(x + w - ART_W - 80, y), art)
        p.restore()
        return ART_W + 34

    def compact_art(self, p, W, y0, y1, img, state) -> None:
        self._compact = True  # the polaroid reaches above the hero: drawn by page_overlay

    def page_overlay(self, p, hero, status, compact, state) -> None:
        if not compact:
            return
        polaroid(
            p,
            hero.x() + hero.width() / 2,
            hero.y() + 116,
            172,
            self._picture(state),
            -3,
            self._caption(state),
        )

    def queue_empty(self, p, x, y, w, h) -> None:
        cx = x + w / 2
        p.save()
        p.setClipRect(QRectF(x, y, w, h), Qt.ClipOperation.IntersectClip)
        cat_sleep(p, cx + 4, y + 82, 0.95)
        p.restore()
        text(p, x, y + 96, t("The queue is empty."), U(16, 700), TEXT, w, "c")
        text(
            p,
            x,
            y + 120,
            t("Add a link or a song name, and it will play after this one."),
            U(13.5),
            MUTED,
            w,
            "c",
        )

    def listen_deco(self, p, x, y, w, h) -> None:
        p.save()
        p.setClipRect(QRectF(x, y, w, h), Qt.ClipOperation.IntersectClip)
        books(p, x + w - 150, y + h - 14, 1.0)
        cat_sleep(p, x + w - 66, y + h - 14, 0.9)
        p.restore()
