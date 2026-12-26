"""Small line icons drawn in code, so that they take any color and stay sharp at any scale.

Each icon is drawn on a 24 x 24 grid with round 2-unit strokes, like the mockups' icons.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

SHAPES = (
    "power",
    "gear",
    "box",
    "swap",
    "terminal",
    "clock",
    "list",
    "sparkle",
    "check",
    "search",
    "plus",
    "heart",
    "speaker",
    "play",
    "shuffle",
    "repeat",
    "repeat1",
    "trash",
)


def pixmap(shape: str, color: str | QColor, size: int, ratio: float = 2.0) -> QPixmap:
    """The icon `shape` in `color`, `size` logical pixels square."""
    picture = QPixmap(round(size * ratio), round(size * ratio))
    picture.fill(Qt.GlobalColor.transparent)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    scale = size * ratio / 24
    painter.scale(scale, scale)
    pen = QPen(QColor(color), 2.0)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    _draw(painter, shape, QColor(color))
    painter.end()
    picture.setDevicePixelRatio(ratio)
    return picture


def icon(
    shape: str, color: str | QColor, size: int = 16, checked: str | QColor | None = None
) -> QIcon:
    """A QIcon of `shape`; with `checked`, the checked (On) state has that color."""
    result = QIcon()
    result.addPixmap(pixmap(shape, color, size), QIcon.Mode.Normal, QIcon.State.Off)
    result.addPixmap(pixmap(shape, checked or color, size), QIcon.Mode.Normal, QIcon.State.On)
    result.addPixmap(pixmap(shape, checked or color, size), QIcon.Mode.Active, QIcon.State.On)
    result.addPixmap(pixmap(shape, color, size), QIcon.Mode.Active, QIcon.State.Off)
    return result


def _draw(p: QPainter, shape: str, color: QColor) -> None:
    match shape:
        case "power":
            p.drawArc(QRectF(4.5, 5, 15, 15), 60 * 16, -300 * 16)
            p.drawLine(QPointF(12, 3), QPointF(12, 11))
        case "gear":
            p.drawEllipse(QPointF(12, 12), 3, 3)
            path = QPainterPath()
            teeth = 8
            for i in range(teeth * 2):
                angle = math.pi * 2 * i / (teeth * 2)
                radius = 9.2 if i % 2 == 0 else 6.8
                for side in (-0.16, 0.16):
                    a = angle + side
                    point = QPointF(12 + math.cos(a) * radius, 12 + math.sin(a) * radius)
                    if path.elementCount() == 0:
                        path.moveTo(point)
                    else:
                        path.lineTo(point)
            path.closeSubpath()
            p.drawPath(path)
        case "box":
            p.drawRoundedRect(QRectF(3, 4, 18, 5), 1.5, 1.5)
            p.drawRoundedRect(QRectF(4.5, 9, 15, 11), 1.5, 1.5)
            p.drawLine(QPointF(10, 13), QPointF(14, 13))
        case "swap":
            p.drawLine(QPointF(4, 8), QPointF(20, 8))
            p.drawPolyline([QPointF(16, 4), QPointF(20, 8), QPointF(16, 12)])
            p.drawLine(QPointF(20, 16), QPointF(4, 16))
            p.drawPolyline([QPointF(8, 12), QPointF(4, 16), QPointF(8, 20)])
        case "terminal":
            p.drawRoundedRect(QRectF(3, 4, 18, 16), 2, 2)
            p.drawPolyline([QPointF(7, 9), QPointF(10, 12), QPointF(7, 15)])
            p.drawLine(QPointF(12, 15), QPointF(16, 15))
        case "clock":
            p.drawArc(QRectF(3.5, 3.5, 17, 17), 200 * 16, -310 * 16)
            p.drawPolyline([QPointF(3, 5), QPointF(4, 9.5), QPointF(8.5, 9)])
            p.drawPolyline([QPointF(12, 8), QPointF(12, 12), QPointF(15, 14)])
        case "list":
            for y in (6.0, 12.0, 18.0):
                p.drawLine(QPointF(9, y), QPointF(20, y))
                p.drawPoint(QPointF(4.5, y))
        case "sparkle":
            # A four-pointed star with curved sides.
            path = QPainterPath(QPointF(12, 3))
            for x, y in ((21, 12), (12, 21), (3, 12), (12, 3)):
                path.quadTo(QPointF(12, 12), QPointF(x, y))
            path.closeSubpath()
            p.setBrush(color)
            p.drawPath(path)
        case "check":
            p.drawPolyline([QPointF(5, 12.5), QPointF(10, 17.5), QPointF(19, 7)])
        case "search":
            p.drawEllipse(QPointF(10.5, 10.5), 6.5, 6.5)
            p.drawLine(QPointF(15.5, 15.5), QPointF(20, 20))
        case "plus":
            p.drawLine(QPointF(12, 5), QPointF(12, 19))
            p.drawLine(QPointF(5, 12), QPointF(19, 12))
        case "heart":
            path = QPainterPath(QPointF(12, 20))
            path.cubicTo(QPointF(2, 13), QPointF(3, 4), QPointF(12, 8))
            path.cubicTo(QPointF(21, 4), QPointF(22, 13), QPointF(12, 20))
            p.setBrush(color)
            p.drawPath(path)
        case "speaker":
            path = QPainterPath(QPointF(4, 9.5))
            for x, y in ((8, 9.5), (13, 5), (13, 19), (8, 14.5), (4, 14.5)):
                path.lineTo(QPointF(x, y))
            path.closeSubpath()
            p.setBrush(color)
            p.drawPath(path)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(11, 8, 8, 8), 60 * 16, -120 * 16)
            p.drawArc(QRectF(10, 5, 13, 14), 55 * 16, -110 * 16)
        case "shuffle":
            # Two crossing paths with arrow heads on the right, as on a music player.
            first = QPainterPath(QPointF(3, 7))
            first.cubicTo(QPointF(10, 7), QPointF(12, 17), QPointF(20, 17))
            second = QPainterPath(QPointF(3, 17))
            second.cubicTo(QPointF(10, 17), QPointF(12, 7), QPointF(20, 7))
            p.drawPath(first)
            p.drawPath(second)
            p.drawPolyline([QPointF(17, 4), QPointF(20, 7), QPointF(17, 10)])
            p.drawPolyline([QPointF(17, 14), QPointF(20, 17), QPointF(17, 20)])
        case "repeat":
            # A loop of two arrows, as on a music player.
            p.drawPolyline([QPointF(4, 11), QPointF(4, 8), QPointF(19, 8)])
            p.drawPolyline([QPointF(16, 5), QPointF(19, 8), QPointF(16, 11)])
            p.drawPolyline([QPointF(20, 13), QPointF(20, 16), QPointF(5, 16)])
            p.drawPolyline([QPointF(8, 13), QPointF(5, 16), QPointF(8, 19)])
        case "repeat1":
            # A narrower loop and a big 1 beside it: one track repeats.
            p.drawPolyline([QPointF(2, 11), QPointF(2, 8), QPointF(13, 8)])
            p.drawPolyline([QPointF(10.5, 5.5), QPointF(13, 8), QPointF(10.5, 10.5)])
            p.drawPolyline([QPointF(14, 13), QPointF(14, 16), QPointF(3, 16)])
            p.drawPolyline([QPointF(5.5, 13.5), QPointF(3, 16), QPointF(5.5, 18.5)])
            p.drawPolyline([QPointF(17, 8), QPointF(20, 5), QPointF(20, 19)])
        case "trash":
            p.drawLine(QPointF(4, 7), QPointF(20, 7))
            p.drawPolyline([QPointF(9, 7), QPointF(10, 4), QPointF(14, 4), QPointF(15, 7)])
            p.drawPolyline([QPointF(6, 7), QPointF(7, 20), QPointF(17, 20), QPointF(18, 7)])
            p.drawLine(QPointF(10, 11), QPointF(10, 16))
            p.drawLine(QPointF(14, 11), QPointF(14, 16))
        case "play":
            path = QPainterPath(QPointF(7, 4.5))
            path.lineTo(QPointF(19, 12))
            path.lineTo(QPointF(7, 19.5))
            path.closeSubpath()
            p.setBrush(color)
            p.drawPath(path)
        case _:
            raise ValueError(f"unknown icon {shape!r}")
