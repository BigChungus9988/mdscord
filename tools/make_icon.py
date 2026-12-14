"""Draws the application icon and writes icon.png and icon.ico into the package assets.

Run it after changing the drawing:  uv run python tools/make_icon.py
"""

import os
import struct
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPen,
    QPolygonF,
)

ASSETS = Path(__file__).resolve().parent.parent / "src" / "music_bot" / "assets"
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 256)


def draw(size: int) -> QImage:
    """A violet rounded square with two white beamed notes, drawn on a 256-unit canvas."""
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 256, size / 256)
    painter.setPen(Qt.PenStyle.NoPen)

    background = QLinearGradient(0, 0, 256, 256)
    background.setColorAt(0, QColor("#9a86ff"))
    background.setColorAt(1, QColor("#5a63ec"))
    painter.setBrush(background)
    painter.drawRoundedRect(QRectF(8, 8, 240, 240), 58, 58)

    painter.setBrush(QColor("#ffffff"))
    for center_x, center_y in ((94, 178), (174, 160)):  # the note heads
        painter.save()
        painter.translate(center_x, center_y)
        painter.rotate(-20)
        painter.drawEllipse(QPointF(0, 0), 27, 20)
        painter.restore()
    painter.drawRect(QRectF(108, 80, 12, 96))  # the stems
    painter.drawRect(QRectF(188, 62, 12, 96))
    beam = [QPointF(108, 72), QPointF(200, 52), QPointF(200, 80), QPointF(108, 100)]
    painter.drawPolygon(QPolygonF(beam))
    painter.end()
    return image


def draw_check(size: int) -> QImage:
    """The white tick shown inside a checked check box."""
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 14, size / 14)
    pen = QPen(QColor("#ffffff"), 2.1)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(QPolygonF([QPointF(3, 7.4), QPointF(5.9, 10.2), QPointF(11, 4.2)]))
    painter.end()
    return image


def png_bytes(image: QImage) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    buffer.close()
    return bytes(data.data())


def bmp_entry(image: QImage) -> bytes:
    """An icon image the classic way: a 32-bit bitmap, bottom row first, plus an empty mask."""
    size = image.width()
    pixels = bytes(image.constBits())
    row = size * 4
    rows = [pixels[y * row : (y + 1) * row] for y in range(size)]
    xor = b"".join(reversed(rows))
    mask = bytes(((size + 31) // 32) * 4) * size
    header = struct.pack(
        "<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, len(xor) + len(mask), 0, 0, 0, 0
    )
    return header + xor + mask


def ico_bytes(sizes: tuple[int, ...]) -> bytes:
    images = [draw(size) for size in sizes]
    # Small sizes as bitmaps (understood by everything), 256 as PNG (the convention).
    blobs = [png_bytes(image) if image.width() >= 256 else bmp_entry(image) for image in images]
    header = struct.pack("<HHH", 0, 1, len(blobs))
    offset = len(header) + 16 * len(blobs)
    entries = b""
    for size, blob in zip(sizes, blobs, strict=True):
        dimension = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dimension, dimension, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    return header + entries + b"".join(blobs)


def main() -> None:
    app = QGuiApplication([])
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "icon.png").write_bytes(png_bytes(draw(256)))
    (ASSETS / "icon.ico").write_bytes(ico_bytes(ICO_SIZES))
    # Qt picks the @2x file by itself on high-resolution screens.
    (ASSETS / "check.png").write_bytes(png_bytes(draw_check(14)))
    (ASSETS / "check@2x.png").write_bytes(png_bytes(draw_check(28)))
    print(f"Written to {ASSETS}: icon.png, icon.ico, check.png, check@2x.png")
    del app


if __name__ == "__main__":
    main()
