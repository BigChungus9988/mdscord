"""Painting the tagged widgets of the client window with the look in use.

`tag(widget, role, **values)` marks a widget; its paint events then go to the look instead
of the style sheet. The values are kept as widget properties ("lk_<name>").
"""

from __future__ import annotations

import re
from typing import ClassVar

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, QSize, QSizeF, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractScrollArea,
    QComboBox,
    QLabel,
    QListWidget,
    QPushButton,
    QScrollBar,
    QSlider,
    QWidget,
)

from . import current
from .kit import C, btext, btext_wrapped, cached, icon, text, text_wrapped, tw

_STEP_NUMBER = re.compile(r"^\s*(\d+)[.)]\s*")
TRANSPORT_ICONS = {"previous": "prev", "next": "next", "pause": "pause", "play": "play"}


class _Painter(QObject):
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.Paint:
            look = current()
            if look is None or not isinstance(watched, QWidget):
                return False
            role = watched.property("lk")
            paint = getattr(self, f"_{role}", None)
            if paint is None:
                return False
            look.origin = _origin(watched)
            p = QPainter(watched)
            p.setRenderHints(
                QPainter.RenderHint.Antialiasing
                | QPainter.RenderHint.TextAntialiasing
                | QPainter.RenderHint.SmoothPixmapTransform
            )
            try:
                paint(p, watched, look)
            finally:
                p.end()
            return True
        if (
            kind == QEvent.Type.Resize
            and isinstance(watched, QWidget)
            and watched.property("lk_bar_of")
        ):
            stretch_rows(watched.parentWidget())
        if kind in (QEvent.Type.Enter, QEvent.Type.Leave) and isinstance(watched, QWidget):
            if watched.property("lk_bar_of"):
                area = watched.parentWidget()
                if isinstance(area, QAbstractScrollArea):
                    area.verticalScrollBar().update()
            else:
                watched.update()
        return False

    # ----- the window -----

    def _root(self, p: QPainter, w: QWidget, look) -> None:
        W, H = w.width(), w.height()
        ratio = w.devicePixelRatioF()
        p.drawPixmap(0, 0, cached((look.name, "bg"), W, H, lambda q: look.bg(q, W, H), ratio))
        look.footer_bg(p, W, H)
        name, tagline = w.property("lk_name") or "", w.property("lk_tagline") or ""
        look.header(p, W, name, tagline)

    def _logo(self, p: QPainter, w: QWidget, look) -> None:
        scale = min(w.width(), w.height()) / 48
        p.translate(w.width() / 2, w.height() / 2)
        p.scale(scale, scale)
        look.logo(p, 0, 0)

    def _rootbg(self, p: QPainter, w: QWidget, look) -> None:
        W, H = w.width(), w.height()
        p.drawPixmap(
            0, 0, cached((look.name, "bg"), W, H, lambda q: look.bg(q, W, H), w.devicePixelRatioF())
        )

    def _page(self, p: QPainter, w: QWidget, look) -> None:
        for card in getattr(w, "_lk_cards", []):
            if not shiboken6.isValid(card) or not card.isVisible():
                continue
            panel = getattr(card, "_lk_panel", None)
            if panel is not None and not panel.wide_now:
                continue  # one column: the hero is art on the page, no card
            top = card.mapTo(w, card.rect().topLeft())
            look.card_shadow(
                p, top.x(), top.y(), card.width(), card.height(), card.property("lk_kind") or ""
            )

    def _card(self, p: QPainter, w: QWidget, look) -> None:
        kind = w.property("lk_kind") or ""
        W, H = w.width(), w.height()
        look.card_body(p, 0, 0, W, H, kind)
        extra = getattr(w, "_lk_extra", None)
        if extra is not None:
            extra(p, look)
        _child_shadows(p, w, look)

    def _hero(self, p: QPainter, w: QWidget, look) -> None:
        extra = getattr(w, "_lk_extra", None)
        if extra is not None:
            extra(p, look)
        _child_shadows(p, w, look)

    def _none(self, p: QPainter, w: QWidget, look) -> None:
        pass

    # ----- texts -----

    def _text(self, p: QPainter, w: QWidget, look) -> None:
        if not isinstance(w, QLabel | QAbstractButton):
            return
        role = w.property("lk_font") or "detail"
        font, color = look.font_for(role)
        if w.property("lk_color"):
            color = w.property("lk_color")
        s = full_text(w).replace("\n", " ")
        if w.property("lk_dots"):
            s = s.replace(" · ", look.DOTS)
        if not w.isEnabled():
            p.setOpacity(0.5)
        elif isinstance(w, QAbstractButton) and (w.underMouse() or w.isDown()):
            color = look.INK if role != "footLink" else look.FOOT_TEXT
        align = w.property("lk_align") or "l"
        base = look.BASELINES.get(role)
        if base is not None:
            if w.property("lk_wrap"):
                btext_wrapped(p, 0, base[0], s, font, color, w.width(), base[2])
            else:  # left: room for the last letter's stroke (its width is measured as it is placed)
                btext(p, 0, base[0], s, font, color, w.width() + (3 if align == "l" else 0), align)
            return
        if w.property("lk_wrap"):
            text_wrapped(p, 0, 0, s, font, color, w.width(), w.height())
            return
        text(p, 0, 0, s, font, color, w.width(), align, h=w.height())

    def _count(self, p: QPainter, w: QWidget, look) -> None:
        if isinstance(w, QLabel) and w.text():
            look.count_tag(p, 0, 0, w.text())

    def _rowtime(self, p: QPainter, w: QWidget, look) -> None:
        row = w.parentWidget()
        s = w.text() if isinstance(w, QLabel) else ""
        look.row_time(p, w.width(), w.height(), s, row is not None and row.underMouse())

    def _title(self, p: QPainter, w: QWidget, look) -> None:
        s = full_text(w)
        dx = look.TITLE_DX
        look.draw_title(p, 2 + dx, 0, s, int(w.property("lk_px") or 54), w.width() - 2 - dx)

    def _idle(self, p: QPainter, w: QWidget, look) -> None:
        look.idle_title(p, 0, 0, w.width(), full_text(w))

    def _eyebrow(self, p: QPainter, w: QWidget, look) -> None:
        look.eyebrow(p, 0, 0, look.eyebrow_text())

    def _chip(self, p: QPainter, w: QWidget, look) -> None:
        look.chip(p, 0, 0, w.property("lk_text") or "")

    def _step(self, p: QPainter, w: QWidget, look) -> None:
        s = w.text() if isinstance(w, QLabel) else ""
        found = _STEP_NUMBER.match(s)
        if found is None:
            look.step_row(p, w.width(), w.height(), None, s)
            return
        look.step_row(p, w.width(), w.height(), int(found.group(1)), s[found.end() :])

    def _verbadge(self, p: QPainter, w: QWidget, look) -> None:
        pad = float(w.property("lk_pad") or 0)
        look.ver_badge(p, pad, pad, w.property("lk_text") or "")

    def _overlay(self, p: QPainter, w: QWidget, look) -> None:
        draw = getattr(w, "_lk_draw", None)
        if draw is not None:
            draw(p, look)

    # ----- buttons -----

    def _feedback(self, p: QPainter, w: QWidget) -> None:
        if not w.isEnabled():
            look = current()
            p.setOpacity(look.DISABLED_OPACITY if look is not None else 0.4)
        elif isinstance(w, QAbstractButton) and w.isDown():
            p.translate(0, 1)

    def _btn(self, p: QPainter, w: QWidget, look) -> None:
        if not isinstance(w, QPushButton):
            return
        kind = btn_kind(w, look)
        self._feedback(p, w)
        pad = float(w.property("lk_pad") or 0)
        look.button(
            p,
            pad,
            pad,
            w.width() - 2 * pad,
            w.height() - 2 * pad,
            w.text(),
            kind,
            w.property("lk_icon") or None,
            float(w.property("lk_fs") or 14),
            hover=w.underMouse(),
        )

    GLYPHS: ClassVar[dict[str, str]] = {
        "⏮": "prev",
        "⏭": "next",
        "⏸": "pause",
        "▶": "play",
        "⏵": "play",
    }

    def _glyph(self, p: QPainter, w: QWidget, look) -> None:
        """A classic-view button whose text is a sign (the transport): a key with the icon."""
        if not isinstance(w, QPushButton):
            return
        self._feedback(p, w)
        pad = float(w.property("lk_pad") or 0)
        look.button(
            p,
            pad,
            pad,
            w.width() - 2 * pad,
            w.height() - 2 * pad,
            "",
            "plain",
            None,
            14,
            hover=w.underMouse(),
        )
        name = self.GLYPHS.get(w.text().strip(), "play")
        if not w.isEnabled():
            p.setOpacity(0.4)
        icon(p, name, w.width() / 2, w.height() / 2 - 2, 14, look.INK)

    def _round(self, p: QPainter, w: QWidget, look) -> None:
        name = w.property("lk_icon") or "play"
        name = TRANSPORT_ICONS.get(name, name)
        d = float(w.property("lk_d") or min(w.width(), w.height()))
        kind = w.property("lk_kind") or "plain"
        self._feedback(p, w)
        look.round_btn(p, w.width() / 2, w.height() / 2, d, name, kind, hover=w.underMouse())

    def _icon(self, p: QPainter, w: QWidget, look) -> None:
        """A bare icon button (the queue row's remove)."""
        row = w.parentWidget()
        if (
            look.REMOVE_ON_HOVER
            and not w.underMouse()
            and not (row is not None and row.underMouse())
        ):
            return
        color = look.INK if w.underMouse() else (look.REMOVE_COLOR or look.MUTED)

        icon(p, w.property("lk_icon") or "x", w.width() / 2, w.height() / 2, 12, color)

    def _lang(self, p: QPainter, w: QWidget, look) -> None:
        if not isinstance(w, QAbstractButton):
            return
        look.lang(p, 0, 0, w.text(), w.isChecked(), w.underMouse())

    def _tab(self, p: QPainter, w: QWidget, look) -> None:
        if not isinstance(w, QAbstractButton):
            return
        look.tab(p, 0, 0, w.width(), w.height(), w.text(), w.isChecked())

    def _combo(self, p: QPainter, w: QWidget, look) -> None:
        if not isinstance(w, QComboBox):
            return
        self._feedback(p, w)
        pad = float(w.property("lk_pad") or 0)
        look.combo(p, pad, pad, w.width() - 2 * pad, w.height() - 2 * pad, w.currentText())

    # ----- sliders, dots, covers -----

    def _slider(self, p: QPainter, w: QWidget, look) -> None:
        if not isinstance(w, QSlider):
            return
        inset = float(getattr(w, "inset", 0))
        span = max(1, w.maximum() - w.minimum())
        frac = (w.value() - w.minimum()) / span
        if not w.isEnabled():
            p.setOpacity(look.SLIDER_DISABLED_OPACITY)

        big = bool(w.property("lk_big"))
        knob = float(w.property("lk_knob") or 16)
        look.slider(p, inset, w.height() / 2, w.width() - 2 * inset, frac, knob, big)

    def _dot(self, p: QPainter, w: QWidget, look) -> None:
        get = getattr(w, "color", None)
        color = get() if callable(get) else ""
        on = color == w.property("lk_on")
        off = color == w.property("lk_off")
        look.dot(p, w.width() / 2, w.height() / 2, on, None if on or off else color)

    def _thumb(self, p: QPainter, w: QWidget, look) -> None:
        picture = w.pixmap() if isinstance(w, QLabel) else QPixmap()
        pad = float(w.property("lk_pad") or 0)
        look.thumb(p, picture, pad, pad, w.width() - 2 * pad, int(w.property("lk_i") or 0))

    def _qrow(self, p: QPainter, w: QWidget, look) -> None:
        number = int(w.property("lk_number") or 1)
        cover = getattr(w, "cover", None)
        picture = cover.pixmap() if isinstance(cover, QLabel) else QPixmap()
        title = getattr(w, "title", None)
        length = getattr(w, "length", None)
        title_end = time_x = 0.0
        if isinstance(title, QLabel) and isinstance(length, QWidget):
            s = full_text(title)
            title_end = title.x() + min(float(title.width()), tw(s, look.font_for("rowTitle")[0]))
            time_x = float(length.x())
        look.queue_row(
            p,
            w.width(),
            w.height(),
            number,
            w.underMouse(),
            picture,
            title_end=title_end,
            time_x=time_x,
        )

    def _scroll(self, p: QPainter, w: QWidget, look) -> None:
        if not isinstance(w, QScrollBar) or w.maximum() <= w.minimum():
            return
        # A list's bar shows only while the pointer is over the list (the mockup has none).
        area = w.property("lk_area")
        if (
            area
            and not (look.QUEUE_BAR_ALWAYS and w.property("lk_queue"))
            and not (w.isSliderDown() or w.underMouse() or _under_mouse(w.parentWidget()))
        ):
            return
        total = w.maximum() - w.minimum() + w.pageStep()
        f0 = (w.value() - w.minimum()) / total
        f1 = f0 + w.pageStep() / total
        top = float(w.property("lk_top") or 0)
        bottom = float(w.property("lk_bottom") or 0)
        draw = look.list_scrollbar if area else look.scrollbar
        draw(p, (w.width() - 6) / 2, top, w.height() - bottom, f0, f1)

    def _fade(self, p: QPainter, w: QWidget, look) -> None:
        look.footer_fade(p, w.width(), w.height())


def btn_kind(w: QWidget, look) -> str:
    """The kind a button is drawn as: its own, the accent of a primary button, the stop's."""
    kind = w.property("lk_kind") or ("accent" if w.property("kind") == "primary" else "plain")
    if kind == "plain" and w.property("lk_stop"):
        kind = look.STOP_KIND
    return kind


def _child_shadows(p: QPainter, card: QWidget, look) -> None:
    """The shadows of the card's buttons, drawn on the card (they reach past the buttons)."""
    for child in card.findChildren(QAbstractButton):
        role = child.property("lk")
        if role not in ("btn", "round") or not child.isVisible():
            continue
        if child.property("lk_ghost"):
            # a button that ran away (the experimental version): its shadow went with it
            continue
        top = child.mapTo(card, QPoint(0, 0))
        p.save()
        # a button in a list: its shadow stays in the list's view (and none once scrolled away)
        parent = child.parentWidget()
        hidden = False
        while parent is not None and parent is not card:
            if parent.objectName() == "qt_scrollarea_viewport":
                view = QRectF(QPointF(parent.mapTo(card, QPoint(0, 0))), QSizeF(parent.size()))
                if not view.intersects(QRectF(QPointF(top), QSizeF(child.size()))):
                    hidden = True
                    break
                p.setClipRect(
                    view,
                    Qt.ClipOperation.IntersectClip
                    if p.hasClipping()
                    else Qt.ClipOperation.ReplaceClip,
                )
            parent = parent.parentWidget()
        if hidden:
            p.restore()
            continue
        if not child.isEnabled():
            p.setOpacity(look.DISABLED_OPACITY)
        if role == "btn":
            pad = float(child.property("lk_pad") or 0)
            look.button_shadow(
                p,
                top.x() + pad,
                top.y() + pad,
                child.width() - 2 * pad,
                child.height() - 2 * pad,
                btn_kind(child, look),
            )
        else:
            d = float(child.property("lk_d") or min(child.width(), child.height()))
            look.round_shadow(
                p,
                top.x() + child.width() / 2,
                top.y() + child.height() / 2,
                d,
                child.property("lk_kind") or "plain",
            )
        p.restore()


def full_text(w: QWidget) -> str:
    """A label's or button's whole text (an elided one keeps it in full_text())."""
    full = getattr(w, "full_text", None)
    if callable(full):
        return str(full())
    return w.text() if isinstance(w, QLabel | QAbstractButton) else ""


def stretch_rows(area) -> None:
    """A list's rows as wide as the list (a QListWidget keeps each row at its own width)."""
    if not isinstance(area, QListWidget):
        return
    width = area.viewport().width()
    for index in range(area.count()):
        item = area.item(index)
        hint = item.sizeHint()
        if hint.width() != width:
            item.setSizeHint(QSize(width, hint.height()))


def _origin(widget: QWidget) -> tuple[float, float]:
    """Where the widget's top-left is in the window, as in the mockup (a page not scrolled):
    a look with hand-drawn lines draws the same lines wherever the page is scrolled to."""
    page = widget
    while page is not None and page.objectName() != "page":
        page = page.parentWidget()
    if page is None:
        top = widget.mapTo(widget.window(), QPoint(0, 0))
        return float(top.x()), float(top.y())
    inside = widget.mapTo(page, QPoint(0, 0)) if widget is not page else QPoint(0, 0)
    holder = page.parentWidget()
    area = holder.parentWidget() if holder is not None else None
    at = area.mapTo(area.window(), QPoint(0, 0)) if area is not None else QPoint(0, 0)
    return float(inside.x() + at.x()), float(inside.y() + at.y())


def _under_mouse(widget) -> bool:
    while widget is not None:
        if isinstance(widget, QAbstractScrollArea):
            return widget.underMouse() or widget.viewport().underMouse()
        widget = widget.parentWidget()
    return False


PAINTER = _Painter()


def tag(widget: QWidget, role: str, **values: object) -> QWidget:
    """Paint `widget` as `role` with the look in use."""
    widget.setProperty("lk", role)
    look = current()
    if look is not None and look.PADS.get(role):
        widget.setProperty("lk_pad", look.PADS[role])
    for name, value in values.items():
        widget.setProperty(f"lk_{name}", value)
    widget.installEventFilter(PAINTER)
    if isinstance(widget, QAbstractButton | QComboBox | QSlider) or role in ("qrow",):
        widget.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
    return widget


def text_width(look, role: str, s: str) -> float:
    font, _color = look.font_for(role)
    return tw(s, font)


__all__ = ["PAINTER", "C", "QPointF", "QRectF", "tag", "text_width"]
