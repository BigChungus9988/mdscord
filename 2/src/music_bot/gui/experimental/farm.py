"""The volume farm: plant the volume as seeds, water it and harvest decibels.

The beds live as long as the program runs (not only while the window is open), so a crop keeps
growing when the window is closed: with no water it dries out and stops, and a ripe crop left
too long rots.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QVBoxLayout

from ...core.i18n import t
from .. import theme
from .gadget import GADGET_W, Gadget, pixel_font, tint

FARM_BEDS = 4
FARM_GROW_SECONDS = 40.0  # from a seed to a ripe crop, watered all the way (about a song)
FARM_WET_SECONDS = 15.0  # one watering lasts this long; dry soil stops the growth
FARM_ROT_SECONDS = 60.0  # a ripe crop left this long rots
FARM_TICK_MS = 250
# seed: its icon and the harvest it gives, in %
FARM_SEEDS: dict[str, tuple[str, int, int]] = {
    "radish": ("🌱", 10, 30),
    "carrot": ("🥕", 40, 60),
    "pumpkin": ("🎃", 70, 100),
}


def seed_title(seed: str) -> str:
    titles = {
        "radish": t("Quiet radish"),
        "carrot": t("Middle carrot"),
        "pumpkin": t("Loud pumpkin"),
    }
    return titles[seed]


@dataclass
class Bed:
    seed: str = ""  # "" while empty
    grown: float = 0.0  # 0 just planted … 1 ripe
    wet_until: float = 0.0  # the clock's time when the soil dries
    ripe_at: float = 0.0  # when it ripened (0: not yet)
    harvest: int = 0  # % it will give

    @property
    def empty(self) -> bool:
        return not self.seed

    @property
    def ripe(self) -> bool:
        return bool(self.seed) and self.grown >= 1.0


@dataclass
class _Field:
    beds: list[Bed]
    checked: float  # when the beds last grew


_field: _Field | None = None


def field(clock: Callable[[], float] = time.monotonic) -> list[Bed]:
    """The beds (one field while the program runs)."""
    global _field
    if _field is None:
        _field = _Field([Bed() for _ in range(FARM_BEDS)], clock())
    return _field.beds


def reset_field() -> None:
    global _field
    _field = None


def grow(beds: list[Bed], since: float, now: float) -> list[int]:
    """Let the beds grow from `since` to `now`; the indexes of beds whose crop rotted."""
    rotted: list[int] = []
    for index, bed in enumerate(beds):
        if bed.empty:
            continue
        if not bed.ripe:
            watered = max(0.0, min(now, bed.wet_until) - since)
            bed.grown = min(1.0, bed.grown + watered / FARM_GROW_SECONDS)
            if bed.ripe:
                # it ripened somewhere in between: when the growth reached the end
                bed.ripe_at = now
        elif not bed.ripe_at:
            bed.ripe_at = now
        elif now - bed.ripe_at >= FARM_ROT_SECONDS:
            beds[index] = Bed()
            rotted.append(index)
    return rotted


class Farm(Gadget):
    """Four beds: plant a seed, water it, harvest the decibels."""

    NAME = "farm"
    BED_W = 104.0
    BED_TOP = 28.0
    BED_H = 140.0

    def __init__(
        self, seed: int | None = None, clock: Callable[[], float] = time.monotonic
    ) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.clock = clock
        self.seed = "carrot"
        self._timer = QTimer(self)
        self._timer.setInterval(FARM_TICK_MS)
        self._timer.timeout.connect(self.tick)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 186, 8, 4)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.seed_buttons = QButtonGroup(self)
        self.seed_buttons.setExclusive(True)
        for name, (icon, low, high) in FARM_SEEDS.items():
            button = QPushButton(f"{icon} {low}–{high}%")
            button.setObjectName("labPlain")
            button.setCheckable(True)
            button.setChecked(name == self.seed)
            button.setToolTip(seed_title(name))
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, name=name: self.choose(name))
            self.seed_buttons.addButton(button)
            row.addWidget(button, stretch=1)
        layout.addLayout(row)

    @property
    def beds(self) -> list[Bed]:
        return field(self.clock)

    def hint(self) -> str:
        return t(
            "Pick seeds and plant them in a bed, water them and harvest the volume once ripe. "
            "It grows even when this window is closed."
        )

    def choose(self, seed: str) -> None:
        self.seed = seed
        self.said.emit(t("Seeds: {name}", name=seed_title(seed)))

    def started(self) -> None:
        self.tick()
        self._timer.start()

    def stopped(self) -> None:
        self._timer.stop()

    def tick(self) -> None:
        state = _field
        if state is None:
            field(self.clock)
            return
        now = self.clock()
        for _index in grow(state.beds, state.checked, now):
            self.said.emit(t("A crop rotted in its bed: harvest them in time"))
        state.checked = now
        self.update()

    # the beds

    def bed_rect(self, index: int) -> QRectF:
        gap = (GADGET_W - FARM_BEDS * self.BED_W) / (FARM_BEDS + 1)
        return QRectF(gap + index * (self.BED_W + gap), self.BED_TOP, self.BED_W, self.BED_H)

    def bed_at(self, point: QPointF) -> int | None:
        for index in range(FARM_BEDS):
            if self.bed_rect(index).contains(point):
                return index
        return None

    def work(self, index: int) -> None:
        """A click on a bed: plant, water or harvest, whatever it needs."""
        self.tick()
        bed = self.beds[index]
        now = self.clock()
        if bed.empty:
            _icon, low, high = FARM_SEEDS[self.seed]
            self.beds[index] = Bed(
                seed=self.seed, harvest=self.random.randint(low, high), wet_until=now
            )
            self.said.emit(t("Planted: {name}. Now water it", name=seed_title(self.seed)))
        elif bed.ripe:
            self.beds[index] = Bed()
            self.said.emit(t("Harvest: {value}%!", value=bed.harvest))
            self._want(bed.harvest)
        elif now < bed.wet_until:
            self.said.emit(t("The soil is still wet"))
        else:
            bed.wet_until = now + FARM_WET_SECONDS
            self.said.emit(t("Watered. It grows while the soil is wet"))
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        index = self.bed_at(event.position())
        if index is not None:
            self.work(index)

    # drawing

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        now = self.clock()
        for index, bed in enumerate(self.beds):
            self._paint_bed(p, self.bed_rect(index), bed, now)
        p.end()

    def _paint_bed(self, p: QPainter, rect: QRectF, bed: Bed, now: float) -> None:
        wet = not bed.empty and not bed.ripe and now < bed.wet_until
        soil = QRectF(rect.left(), rect.bottom() - 46, rect.width(), 46)
        p.setPen(QPen(QColor("#4e342e"), 2))
        p.setBrush(QColor("#5d4037" if wet else "#8d6e63"))
        p.drawRoundedRect(soil, 10, 10)
        p.setPen(QPen(tint("#3e2723", 120), 2))
        for row in range(1, 3):
            y = soil.top() + row * soil.height() / 3
            p.drawLine(QPointF(soil.left() + 8, y), QPointF(soil.right() - 8, y))
        base = QPointF(soil.center().x(), soil.top() + 6)
        p.setFont(pixel_font(self, 12, QFont.Weight.DemiBold))
        label = QRectF(rect.left(), rect.top(), rect.width(), 18)
        if bed.empty:
            p.setPen(QColor(theme.MUTED))
            p.drawText(label, Qt.AlignmentFlag.AlignCenter, t("Empty: plant"))
            return
        if bed.ripe:
            self._paint_crop(p, bed.seed, base)
            p.setPen(QColor(theme.GREEN))
            p.setFont(pixel_font(self, 15, QFont.Weight.Black))
            p.drawText(label, Qt.AlignmentFlag.AlignCenter, f"{bed.harvest}% ✂")
            return
        self._paint_sprout(p, base, bed.grown)
        p.setPen(QColor(theme.TEXT))
        p.drawText(
            label,
            Qt.AlignmentFlag.AlignCenter,
            f"{round(bed.grown * 100)}%" + (" 💧" if wet else " " + t("dry")),
        )
        # how far it has grown
        bar = QRectF(rect.left() + 10, rect.top() + 22, rect.width() - 20, 5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(tint(theme.BORDER, 200))
        p.drawRoundedRect(bar, 2.5, 2.5)
        p.setBrush(QColor(theme.GREEN if wet else theme.AMBER))
        p.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * bed.grown, 5), 2.5, 2.5)

    def _paint_sprout(self, p: QPainter, base: QPointF, grown: float) -> None:
        height = 12 + 60 * grown
        top = QPointF(base.x(), base.y() - height)
        p.setPen(QPen(QColor("#2e7d32"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(base, top)
        size = 6 + 14 * grown
        p.setBrush(QColor("#43a047"))
        p.setPen(QPen(QColor("#1b5e20"), 1.2))
        for way in (-1, 1):
            leaf = QPainterPath(top)
            tip = QPointF(top.x() + way * size * 1.6, top.y() - size * 0.4)
            leaf.quadTo(QPointF(top.x() + way * size, top.y() - size * 1.2), tip)
            leaf.quadTo(QPointF(top.x() + way * size * 0.8, top.y() + size * 0.3), top)
            p.drawPath(leaf)

    def _paint_crop(self, p: QPainter, seed: str, base: QPointF) -> None:
        if seed == "radish":
            p.setBrush(QColor("#e53950"))
            p.setPen(QPen(QColor("#8e1630"), 1.5))
            p.drawEllipse(QPointF(base.x(), base.y() - 22), 20, 22)
            self._leaves(p, QPointF(base.x(), base.y() - 42), 12)
        elif seed == "carrot":
            p.setBrush(QColor("#fb8c00"))
            p.setPen(QPen(QColor("#a65100"), 1.5))
            p.drawPolygon(
                QPolygonF(
                    [
                        QPointF(base.x() - 18, base.y() - 70),
                        QPointF(base.x() + 18, base.y() - 70),
                        QPointF(base.x(), base.y() + 4),
                    ]
                )
            )
            self._leaves(p, QPointF(base.x(), base.y() - 70), 14)
        else:
            p.setBrush(QColor("#f57c00"))
            p.setPen(QPen(QColor("#8d3f00"), 1.5))
            for dx, w in ((-16, 22), (16, 22), (0, 24)):
                p.drawEllipse(QPointF(base.x() + dx, base.y() - 30), w, 32)
            p.setPen(QPen(QColor("#33691e"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(base.x(), base.y() - 60), QPointF(base.x() + 6, base.y() - 74))

    def _leaves(self, p: QPainter, top: QPointF, size: float) -> None:
        p.setPen(QPen(QColor("#2e7d32"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for dx in (-size * 0.6, 0.0, size * 0.6):
            p.drawLine(top, QPointF(top.x() + dx, top.y() - size))
