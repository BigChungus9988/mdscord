"""Drawing helpers of the painted skins: the same ones the mockups were drawn with.

Sizes are in pixels. Text is placed by its box (`text`) or by its baseline (`btext`, for the
handwritten font, whose box is taller than its letters).
"""

from __future__ import annotations

import itertools
import math
import random
from collections import OrderedDict
from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QGraphicsBlurEffect, QGraphicsPixmapItem, QGraphicsScene

ColorLike = str | QColor


class Kept[V: (QImage, QPixmap, tuple[QImage, float, float])](OrderedDict[tuple, V]):
    """Pictures kept for reuse, the least recently used let go past a size in bytes.

    A window being resized asks for a new size on every step: a count alone would keep a
    hundred window-sized pictures (gigabytes) before letting any go.
    """

    def __init__(self, budget: int) -> None:
        super().__init__()
        self.budget = budget
        self.used = 0

    def find(self, key: tuple) -> V | None:
        found = self.get(key)
        if found is not None:
            self.move_to_end(key)
        return found

    def keep(self, key: tuple, value: V) -> None:
        if key in self:
            self.used -= _bytes(self.pop(key))
        self[key] = value
        self.used += _bytes(value)
        while self.used > self.budget and len(self) > 1:
            _, old = self.popitem(last=False)
            self.used -= _bytes(old)

    def clear(self) -> None:
        super().clear()
        self.used = 0


def _bytes(value: QImage | QPixmap | tuple[QImage, float, float]) -> int:
    picture = value[0] if isinstance(value, tuple) else value
    return picture.width() * picture.height() * 4


# What the kept pictures may take: room for a few window-sized ones at 2x on 4K screens.
CACHE_BYTES = 160 * 2**20
SHADOW_BYTES = 48 * 2**20


def C(color: ColorLike, alpha: float | None = None) -> QColor:
    made = QColor(color)
    if alpha is not None:
        made.setAlphaF(alpha)
    return made


_FONTS: dict[tuple, QFont] = {}


def F(
    family: str,
    px: float,
    weight: int = 400,
    italic: bool = False,
    spacing: float = 0.0,
) -> QFont:
    key = (family, px, weight, italic, spacing)
    font = _FONTS.get(key)
    if font is None:
        font = QFont(family)
        font.setPixelSize(int(px))
        font.setWeight(QFont.Weight(weight))
        font.setItalic(italic)
        if spacing:
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
        font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        _FONTS[key] = font
    return font


def metrics(font: QFont) -> QFontMetricsF:
    return QFontMetricsF(font)


def wrapped_height(s: str, font: QFont, w: float) -> float:
    """The height of s broken into lines at word ends to fit w."""
    m = QFontMetricsF(font)
    box = m.boundingRect(QRectF(0, 0, max(1.0, w), 10000), int(Qt.TextFlag.TextWordWrap), s)
    return max(m.height(), box.height())


def wrap_lines(s: str, font: QFont, w: float) -> list[str]:
    """s broken into lines at word ends to fit w."""
    m = QFontMetricsF(font)
    lines: list[str] = []
    line = ""
    for word in s.split():
        attempt = f"{line} {word}" if line else word
        if line and m.horizontalAdvance(attempt) > w:
            lines.append(line)
            line = word
        else:
            line = attempt
    lines.append(line)
    return lines


def btext_wrapped(
    p: QPainter, x: float, base: float, s: str, font: QFont, color: ColorLike, w: float, line: float
) -> None:
    """s broken into lines to fit w, each placed by its baseline (base, base + line, ...)."""
    for k, part in enumerate(wrap_lines(s, font, w)):
        btext(p, x, base + k * line, part, font, color, w)


def text_wrapped(
    p: QPainter, x: float, y: float, s: str, font: QFont, color: ColorLike, w: float, h: float
) -> None:
    """Draw s from x,y, broken into lines at word ends to fit w."""
    p.save()
    p.setFont(font)
    p.setPen(C(color))
    p.drawText(
        QRectF(x, y, w, h),
        int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap),
        s,
    )
    p.restore()


def text(
    p: QPainter,
    x: float,
    y: float,
    s: str,
    font: QFont,
    color: ColorLike,
    w: float | None = None,
    align: str = "l",
    h: float | None = None,
    elide: bool = True,
) -> float:
    """Draw s with its box's top-left at x,y (centered in h); returns the text's width."""
    p.save()
    p.setFont(font)
    p.setPen(C(color))
    m = QFontMetricsF(font)
    if w is not None and elide:
        s = m.elidedText(s, Qt.TextElideMode.ElideRight, w)
    width = m.horizontalAdvance(s)
    hh = h if h is not None else m.height()
    ww = w if w is not None else width + 2
    flag = {
        "l": Qt.AlignmentFlag.AlignLeft,
        "c": Qt.AlignmentFlag.AlignHCenter,
        "r": Qt.AlignmentFlag.AlignRight,
    }[align]
    p.drawText(QRectF(x, y, ww, hh), int(flag | Qt.AlignmentFlag.AlignVCenter), s)
    p.restore()
    return width


def btext(
    p: QPainter,
    x: float,
    base: float,
    s: str,
    font: QFont,
    color: ColorLike,
    w: float | None = None,
    align: str = "l",
) -> float:
    """Text placed by its baseline (for fonts with odd vertical metrics)."""
    p.save()
    p.setFont(font)
    p.setPen(C(color))
    m = QFontMetricsF(font)
    if w is not None:
        s = m.elidedText(s, Qt.TextElideMode.ElideRight, w)
        width = m.horizontalAdvance(s)
        if align == "c":
            x = x + (w - width) / 2
        elif align == "r":
            x = x + w - width
    p.drawText(QPointF(x, base), s)
    p.restore()
    return m.horizontalAdvance(s)


def tw(s: str, font: QFont) -> float:
    return QFontMetricsF(font).horizontalAdvance(s)


def rr(x: float, y: float, w: float, h: float, r: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(QRectF(x, y, w, h), r, r)
    return path


def no_pen(p: QPainter, brush: ColorLike | object) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(brush) if isinstance(brush, str | QColor) else brush)


def blur(img: QImage, radius: float) -> QImage:
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(QPixmap.fromImage(img))
    effect = QGraphicsBlurEffect()
    effect.setBlurRadius(radius)
    effect.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
    item.setGraphicsEffect(effect)
    scene.addItem(item)
    out = QImage(img.size(), QImage.Format.Format_ARGB32_Premultiplied)
    out.fill(Qt.GlobalColor.transparent)
    q = QPainter(out)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    area = QRectF(0, 0, img.width(), img.height())
    scene.render(q, area, area)
    q.end()
    return out


_SHADOWS: Kept[tuple[QImage, float, float]] = Kept(SHADOW_BYTES)


def _path_key(path: QPainterPath) -> tuple:
    box = path.boundingRect()
    points = []
    for index in range(path.elementCount()):
        element = path.elementAt(index)
        points.append(
            (round(element.x - box.x(), 1), round(element.y - box.y(), 1), element.type.value)
        )
    return tuple(points)


def shadow(
    p: QPainter,
    path: QPainterPath,
    color: QColor,
    radius: float,
    dx: float = 0,
    dy: float = 0,
    spread: float = 0,
) -> None:
    """A soft shadow of a path (kept: the same shape is not blurred twice)."""
    box = path.boundingRect()
    pad = radius * 2 + spread
    key = (_path_key(path), C(color).rgba(), radius, spread)
    found = _SHADOWS.find(key)
    if found is None:
        area = box.adjusted(-pad, -pad, pad, pad)
        img = QImage(
            int(area.width()) + 2, int(area.height()) + 2, QImage.Format.Format_ARGB32_Premultiplied
        )
        img.fill(Qt.GlobalColor.transparent)
        q = QPainter(img)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        q.translate(-area.x(), -area.y())
        q.setPen(QPen(C(color), spread * 2) if spread else Qt.PenStyle.NoPen)
        q.setBrush(C(color))
        q.drawPath(path)
        q.end()
        found = (blur(img, radius), area.x() - box.x(), area.y() - box.y())
        _SHADOWS.keep(key, found)
    img, ox, oy = found
    p.drawImage(QPointF(box.x() + ox + dx, box.y() + oy + dy), img)


_NOISE: dict[tuple, QImage] = {}


def noise_tile(w: int, h: int, alpha: float = 0.05, seed: int = 1, dark: bool = False) -> QImage:
    key = (w, h, alpha, seed, dark)
    if key in _NOISE:
        return _NOISE[key]
    rnd = random.Random(seed)
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    q = QPainter(img)
    for _ in range(w * h // 3):
        v = rnd.random()
        q.setPen(C("#000000" if (v < 0.5) != dark else "#ffffff", alpha * rnd.random() * 2))
        q.drawPoint(rnd.randrange(w), rnd.randrange(h))
    q.end()
    _NOISE[key] = img
    return img


def tile(p: QPainter, img: QImage, w: float, h: float) -> None:
    step_x, step_y = img.width(), img.height()
    y = 0
    while y < h:
        x = 0
        while x < w:
            p.drawImage(x, y, img)
            x += step_x
        y += step_y


def draw_img(
    p: QPainter,
    img: QImage | QPixmap | None,
    x: float,
    y: float,
    w: float,
    h: float,
    radius: float = 0,
    clip_path: QPainterPath | None = None,
) -> None:
    if img is None or img.isNull():
        return
    p.save()
    op = Qt.ClipOperation.IntersectClip if p.hasClipping() else Qt.ClipOperation.ReplaceClip
    if clip_path is not None:
        p.setClipPath(clip_path, op)
    elif radius:
        p.setClipPath(rr(x, y, w, h, radius), op)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if isinstance(img, QPixmap):
        p.drawPixmap(QRectF(x, y, w, h), img, QRectF(img.rect()))
    else:
        p.drawImage(QRectF(x, y, w, h), img)
    p.restore()


_CACHE: Kept[QPixmap] = Kept(CACHE_BYTES)


def cached(
    key: tuple, w: float, h: float, draw: Callable[[QPainter], None], ratio: float = 1.0
) -> QPixmap:
    """A picture drawn once for its key and size (art that does not change)."""
    full = (*key, round(w), round(h), ratio)
    found = _CACHE.find(full)
    if found is None:
        found = QPixmap(max(1, round(w * ratio)), max(1, round(h * ratio)))
        found.setDevicePixelRatio(ratio)
        found.fill(Qt.GlobalColor.transparent)
        q = QPainter(found)
        q.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        draw(q)
        q.end()
        _CACHE.keep(full, found)
    return found


# ----- hand-drawn shapes -----


def wobble_path(
    pts, seed: int = 1, amp: float = 1.2, step: float = 10, closed: bool = False
) -> QPainterPath:
    rnd = random.Random(seed)
    path = QPainterPath()
    seq = list(pts) + ([pts[0]] if closed else [])
    first = True
    for (x0, y0), (x1, y1) in itertools.pairwise(seq):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n + 1):
            if not first and i == 0:
                continue
            t = i / n
            xx = x0 + (x1 - x0) * t + rnd.uniform(-amp, amp)
            yy = y0 + (y1 - y0) * t + rnd.uniform(-amp, amp)
            if first:
                path.moveTo(xx, yy)
                first = False
            else:
                path.lineTo(xx, yy)
    return path


def wobble_rect(
    x: float, y: float, w: float, h: float, seed: int = 1, amp: float = 1.2
) -> QPainterPath:
    return wobble_path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], seed, amp, 14, True)


def wobble_circle(
    cx: float, cy: float, r: float, seed: int = 1, amp: float = 1.0, turns: float = 1.04
) -> QPainterPath:
    rnd = random.Random(seed)
    path = QPainterPath()
    n = max(24, int(r))
    a0 = rnd.uniform(0, 6.28)
    for i in range(int(n * turns) + 1):
        a = a0 + i / n * 6.283
        radius = r + rnd.uniform(-amp, amp) + (i / n) * amp * 1.5
        point = QPointF(cx + math.cos(a) * radius, cy + math.sin(a) * radius)
        if i == 0:
            path.moveTo(point)
        else:
            path.lineTo(point)
    return path


# ----- icons -----


def icon(
    p: QPainter,
    name: str,
    cx: float,
    cy: float,
    s: float,
    color: ColorLike,
    width: float | None = None,
) -> None:
    """Line icons centered at cx,cy within an s-sized box."""
    p.save()
    col = C(color)
    pen = QPen(col, width or max(1.5, s / 11))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    h = s / 2

    def poly(pts, fill: bool = True) -> None:
        path = QPainterPath()
        path.moveTo(*pts[0])
        for pt in pts[1:]:
            path.lineTo(*pt)
        path.closeSubpath()
        if fill:
            p.setBrush(col)
            p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(path)

    P = QPointF
    if name == "play":
        poly([(cx - h * 0.55, cy - h * 0.75), (cx + h * 0.8, cy), (cx - h * 0.55, cy + h * 0.75)])
    elif name == "pause":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col)
        p.drawRoundedRect(QRectF(cx - h * 0.6, cy - h * 0.7, h * 0.42, h * 1.4), 2, 2)
        p.drawRoundedRect(QRectF(cx + h * 0.18, cy - h * 0.7, h * 0.42, h * 1.4), 2, 2)
    elif name in ("prev", "next"):
        sgn = 1 if name == "next" else -1
        poly(
            [
                (cx - sgn * h * 0.6, cy - h * 0.62),
                (cx + sgn * h * 0.35, cy),
                (cx - sgn * h * 0.6, cy + h * 0.62),
            ]
        )
        p.setBrush(col)
        p.drawRoundedRect(
            QRectF(cx + sgn * h * 0.42 - h * 0.11, cy - h * 0.62, h * 0.22, h * 1.24), 1.5, 1.5
        )
    elif name == "shuffle":
        for a, b in ((-0.5, 0.5), (0.5, -0.5)):
            path = QPainterPath()
            path.moveTo(cx - h * 0.8, cy + h * a)
            path.cubicTo(
                cx - h * 0.1, cy + h * a, cx + h * 0.1, cy + h * b, cx + h * 0.8, cy + h * b
            )
            p.drawPath(path)
        for yy in (-0.5, 0.5):
            p.drawLine(P(cx + h * 0.8, cy + h * yy), P(cx + h * 0.55, cy + h * (yy - 0.22)))
            p.drawLine(P(cx + h * 0.8, cy + h * yy), P(cx + h * 0.55, cy + h * (yy + 0.22)))
    elif name in ("repeat", "repeat1"):
        one = name == "repeat1"
        # "repeat1": a narrower loop and a big 1 beside it (one track repeats)
        left, right = (cx - h * 0.9, cx + h * 0.2) if one else (cx - h * 0.75, cx + h * 0.75)
        top, bottom, tip = cy - h * 0.35, cy + h * 0.35, h * 0.22
        p.drawPolyline([P(left, cy), P(left, top), P(right, top)])
        p.drawLine(P(right, top), P(right - tip, top - tip))
        p.drawLine(P(right, top), P(right - tip, top + tip))
        p.drawPolyline([P(right, cy), P(right, bottom), P(left, bottom)])
        p.drawLine(P(left, bottom), P(left + tip, bottom - tip))
        p.drawLine(P(left, bottom), P(left + tip, bottom + tip))
        if one:
            x = cx + h * 0.75
            p.drawPolyline([P(x - h * 0.28, cy - h * 0.42), P(x, cy - h * 0.7), P(x, cy + h * 0.7)])
    elif name == "heart":
        path = QPainterPath()
        path.moveTo(cx, cy + h * 0.75)
        path.cubicTo(cx - h * 1.1, cy, cx - h * 0.6, cy - h * 0.95, cx, cy - h * 0.35)
        path.cubicTo(cx + h * 0.6, cy - h * 0.95, cx + h * 1.1, cy, cx, cy + h * 0.75)
        p.setBrush(col)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(path)
    elif name == "search":
        p.drawEllipse(P(cx - h * 0.15, cy - h * 0.15), h * 0.55, h * 0.55)
        p.drawLine(P(cx + h * 0.25, cy + h * 0.25), P(cx + h * 0.75, cy + h * 0.75))
    elif name == "plus":
        p.drawLine(P(cx - h * 0.6, cy), P(cx + h * 0.6, cy))
        p.drawLine(P(cx, cy - h * 0.6), P(cx, cy + h * 0.6))
    elif name == "volume":
        poly(
            [
                (cx - h * 0.8, cy - h * 0.28),
                (cx - h * 0.4, cy - h * 0.28),
                (cx + h * 0.05, cy - h * 0.7),
                (cx + h * 0.05, cy + h * 0.7),
                (cx - h * 0.4, cy + h * 0.28),
                (cx - h * 0.8, cy + h * 0.28),
            ]
        )
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(cx - h * 0.3, cy - h * 0.45, h * 0.9, h * 0.9), -50 * 16, 100 * 16)
        p.drawArc(QRectF(cx - h * 0.45, cy - h * 0.8, h * 1.4, h * 1.6), -50 * 16, 100 * 16)
    elif name == "power":
        p.drawArc(QRectF(cx - h * 0.7, cy - h * 0.62, h * 1.4, h * 1.4), 120 * 16, -240 * 16)
        p.drawLine(P(cx, cy - h * 0.8), P(cx, cy - h * 0.1))
    elif name == "spark":
        path = QPainterPath()
        path.moveTo(cx, cy - h * 0.85)
        path.quadTo(cx, cy, cx + h * 0.85, cy)
        path.quadTo(cx, cy, cx, cy + h * 0.85)
        path.quadTo(cx, cy, cx - h * 0.85, cy)
        path.quadTo(cx, cy, cx, cy - h * 0.85)
        p.setBrush(col)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(path)
    elif name == "check":
        p.drawLine(P(cx - h * 0.6, cy), P(cx - h * 0.15, cy + h * 0.45))
        p.drawLine(P(cx - h * 0.15, cy + h * 0.45), P(cx + h * 0.65, cy - h * 0.5))
    elif name == "note":
        p.setBrush(col)
        p.drawEllipse(P(cx - h * 0.3, cy + h * 0.45), h * 0.3, h * 0.24)
        p.drawLine(P(cx - h * 0.02, cy + h * 0.45), P(cx - h * 0.02, cy - h * 0.7))
        p.drawLine(P(cx - h * 0.02, cy - h * 0.7), P(cx + h * 0.55, cy - h * 0.45))
    elif name == "x":
        p.drawLine(P(cx - h * 0.5, cy - h * 0.5), P(cx + h * 0.5, cy + h * 0.5))
        p.drawLine(P(cx + h * 0.5, cy - h * 0.5), P(cx - h * 0.5, cy + h * 0.5))
    elif name == "chev":
        p.drawLine(P(cx - h * 0.4, cy - h * 0.2), P(cx, cy + h * 0.2))
        p.drawLine(P(cx, cy + h * 0.2), P(cx + h * 0.4, cy - h * 0.2))
    elif name == "drag":
        p.setBrush(col)
        p.setPen(Qt.PenStyle.NoPen)
        for i in (-1, 0, 1):
            for j in (-1, 1):
                p.drawEllipse(P(cx + j * h * 0.25, cy + i * h * 0.4), 1.3, 1.3)
    elif name == "gift":
        p.drawRoundedRect(QRectF(cx - h * 0.75, cy - h * 0.2, h * 1.5, h * 0.95), 2, 2)
        p.drawRect(QRectF(cx - h * 0.85, cy - h * 0.5, h * 1.7, h * 0.3))
        p.drawLine(P(cx, cy - h * 0.5), P(cx, cy + h * 0.75))
        p.drawArc(QRectF(cx - h * 0.55, cy - h * 0.95, h * 0.55, h * 0.5), 0, 180 * 16)
        p.drawArc(QRectF(cx, cy - h * 0.95, h * 0.55, h * 0.5), 0, 180 * 16)
    elif name == "trash":
        p.drawLine(P(cx - h * 0.7, cy - h * 0.5), P(cx + h * 0.7, cy - h * 0.5))
        p.drawRoundedRect(QRectF(cx - h * 0.5, cy - h * 0.5, h, h * 1.3), 2, 2)
        p.drawLine(P(cx - h * 0.2, cy - h * 0.75), P(cx + h * 0.2, cy - h * 0.75))
    p.restore()
