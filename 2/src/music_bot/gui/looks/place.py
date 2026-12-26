"""Putting widgets where a look's drawing has them: a layout that places by formulas."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import shiboken6
from PySide6.QtCore import QEvent, QObject, QRect, QRectF, QSize
from PySide6.QtWidgets import QLayout, QLayoutItem, QWidget, QWidgetItem

Rects = dict[QWidget, QRectF | QRect | None]


class Placer(QLayout):
    """Places its widgets at the rects `place(width, height)` gives (in the parent's
    coordinates, without the layout's own offset). A widget without a rect, or whose
    group is hidden, gets no room. `height(width)` is how tall the parent wants to be."""

    def __init__(
        self,
        parent: QWidget,
        place: Callable[[float, float], Rects],
        height: Callable[[float], float],
        *,
        min_width: int | Callable[[], int] = 0,
        groups: dict[QWidget, QWidget] | None = None,
    ) -> None:
        super().__init__()
        self._items: list[QLayoutItem] = []
        self._place = place
        self._height = height
        self._min_width = min_width
        self.groups = dict(groups or {})
        self.setContentsMargins(0, 0, 0, 0)
        self._watch = _GroupWatch(self)
        for group in set(self.groups.values()):
            group.installEventFilter(self._watch)
        parent.setLayout(self)

    # what QLayout wants
    def addItem(self, item: QLayoutItem) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QLayoutItem | None:
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return round(self._height(width))

    @property
    def min_width(self) -> int:
        least = self._min_width
        return least() if callable(least) else least

    def sizeHint(self) -> QSize:
        least = self.min_width
        return QSize(least, round(self._height(max(least, self._width(least)))))

    def minimumSize(self) -> QSize:
        return self.sizeHint()

    def _width(self, least: int) -> int:
        parent = self.parentWidget()
        return parent.width() if parent is not None else least

    def shown(self, widget: QWidget) -> bool:
        """Whether the widget is meant to be seen (by itself and by its group)."""
        if widget.isHidden():
            return False
        group = self.groups.get(widget)
        return group is None or not group.isHidden()

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        rects = self._place(rect.width(), rect.height())
        for item in self._items:
            widget = item.widget()
            if widget is None:
                continue
            place = rects.get(widget)
            if place is None or not self.shown(widget):
                widget.setGeometry(QRect(rect.x() - 4000, rect.y(), 0, 0))
                continue
            pad = widget.property("lk_pad")
            if pad:
                place = QRectF(place).adjusted(-pad, -pad, pad, pad)
            if isinstance(place, QRectF):
                place = QRect(
                    round(place.x()), round(place.y()), round(place.width()), round(place.height())
                )
            widget.setGeometry(place.translated(rect.topLeft()))


class _GroupWatch(QObject):
    """Lays the parent out again when a group of placed widgets is shown or hidden."""

    def __init__(self, placer: Placer) -> None:
        super().__init__(placer)
        self._placer = placer

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (
            QEvent.Type.ShowToParent,
            QEvent.Type.HideToParent,
        ) and shiboken6.isValid(self._placer):
            self._placer.invalidate()
            parent = self._placer.parentWidget()
            if parent is not None:
                parent.updateGeometry()
                parent.update()
        return False


def clear_layout(widget: QWidget) -> None:
    """Remove the widget's layout (its widgets stay where they are, as its children)."""
    old = widget.layout()
    if old is not None:
        shiboken6.delete(old)


def adopt(parent: QWidget, widgets: Sequence[QWidget]) -> None:
    """Make the widgets direct children of `parent`, each as visible as it was."""
    for widget in widgets:
        if widget.parentWidget() is parent:
            continue
        hidden = widget.isHidden()
        widget.setParent(parent)
        widget.setVisible(not hidden)


def place(
    parent: QWidget,
    widgets: Sequence[QWidget],
    rects: Callable[[float, float], Rects],
    height: Callable[[float], float],
    *,
    min_width: int | Callable[[], int] = 0,
    groups: dict[QWidget, QWidget] | None = None,
) -> Placer:
    """Lay `widgets` out in `parent` by formulas (they become its direct children)."""
    clear_layout(parent)
    adopt(parent, widgets)
    placer = Placer(parent, rects, height, min_width=min_width, groups=groups)
    for widget in widgets:
        # the formulas decide the size: a fixed size from the usual layout would clamp it
        widget.setMinimumSize(0, 0)
        widget.setMaximumSize(16777215, 16777215)
        placer.addItem(QWidgetItem(widget))
    return placer


def relayout(widget: QWidget) -> None:
    layout = widget.layout()
    if layout is not None:
        layout.invalidate()
        layout.activate()
    widget.updateGeometry()
    widget.update()
