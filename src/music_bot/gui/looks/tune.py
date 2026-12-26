"""Turning the built client window into the look's drawing: every widget gets its place
(the mockup's) and is painted by the look.

The window is built as usual first; `client(window)` then re-lays it out. The layouts the
build made are replaced by placers (see place.py), so the code that fills the widgets with
the bot's state is the same for every skin.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from PySide6.QtCore import QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QWidget,
)

from ...core import version
from ...core.i18n import t
from ...host import desktop
from .. import theme
from . import current
from .base import Look
from .kit import tw
from .paint import PAINTER, stretch_rows, tag
from .place import Rects, adopt, place, relayout

# Russian texts the mockups were drawn with, for the widths of the buttons with text
RU_STOP, RU_START = "Выключить музыку", "Включить музыку"
RU_SAVE = "Сохранить как плейлист"
RU_COOKIES = "Cookies YouTube"
RU_CHECK = "Проверить обновления"


def fit(look: Look, label: str, mock_label: str, mock_width: float, fs: float = 14) -> float:
    """A button's width: the mockup's, longer or shorter by the text."""
    font = look.bf(fs, 700)
    return max(64.0, mock_width + tw(label, font) - tw(mock_label, font))


def font_height(look: Look, role: str) -> float:
    return look.text_height(role)


def labels(widget: QWidget, role: str) -> list[QLabel]:
    return [found for found in widget.findChildren(QLabel) if found.property("role") == role]


def attach(widget: QWidget, **values: object) -> None:
    """Keep values on a widget for the painter (read back with getattr)."""
    for name, value in values.items():
        setattr(widget, name, value)


def page_cards(page: QWidget) -> list[QWidget]:
    """The cards the painter draws on the page, under their widgets."""
    found = getattr(page, "_lk_cards", None)
    if not isinstance(found, list):
        found = []
        attach(page, _lk_cards=found)
    return found


def height_for(widget: QWidget, width: float) -> int:
    """How tall the widget's layout wants it at the width."""
    layout = widget.layout()
    return layout.heightForWidth(round(width)) if layout is not None else widget.height()


# ----- the window -----


CARDS_MAX = 1440  # the widest the cards get (a maximized window on a large screen)
BAR_ROOM = 12  # a list's own bar (6) and the style's gap after it (6), in the card's margin


def overlay_bar(area) -> None:
    """Keep the list's bar beside its rows, always the same width, shown only on hover."""
    bar = area.verticalScrollBar()
    bar.setFixedWidth(6)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
    tag(bar, "scroll", top=0, bottom=0, area=True)
    bar.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
    area.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
    area.viewport().installEventFilter(PAINTER)
    area.viewport().setProperty("lk_bar_of", True)


def client(window) -> None:
    """Lay the client window out as the look's mockup (after ClientWindow._build)."""
    look = current()
    if look is None:
        return
    root = window.centralWidget()
    tag(root, "root", name=desktop.APP_NAME, tagline=look.tagline())
    compact = not window.playback.wide
    scroll: QScrollArea = window._scroll
    page = scroll.widget()
    assert page is not None  # the client window puts its page in the scroll area
    scroll.setStyleSheet(
        "QScrollArea { background: transparent; border: none; "
        f"margin-right: {look.SCROLL_INSET}px; }}"
    )
    scroll.viewport().setAutoFillBackground(False)
    page.setAutoFillBackground(False)
    tag(page, "page")
    cards = page_cards(page)
    cards.clear()
    bar = scroll.verticalScrollBar()
    bar.setFixedWidth(look.SCROLL_W)
    tag(bar, "scroll", top=20, bottom=8)
    bar.rangeChanged.connect(lambda *_: relayout(page))

    # the header: drawn by the window; the language buttons and the gift stay buttons
    for plate in root.findChildren(QWidget, "brand") + root.findChildren(QWidget, "brandPlate"):
        plate.hide()
    switch = window.language_switch
    switch.layout().setSpacing(look.LANG_STEP - look.LANG_W)
    for code in ("en", "uk", "ru"):
        choice = switch.button_for(code)
        choice.setFixedSize(look.LANG_W, look.LANG_H)
        tag(choice, "lang")
    lang_w = 3 * look.LANG_W + 2 * (look.LANG_STEP - look.LANG_W)

    # the footer
    links = [
        w
        for w in root.findChildren(QPushButton)
        if w.property("kind") == "link" and w.parentWidget() is root
    ]
    tag(window.name_label, "text", font="footName")
    for link in links:
        tag(link, "text", font="footLink")
        link.setCursor(Qt.CursorShape.PointingHandCursor)
    left, spacing = look.footer_places()
    fade = None
    if look.FOOT_FADE:  # the cards scroll under the footer, which fades them out
        fade = QWidget(root)
        fade.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        tag(fade, "fade")
        fade.raise_()
        for label in (window.name_label, *links):
            label.raise_()
        tag(bar, "scroll", top=20, bottom=8 + look.FOOT_H)
    foot_y = look.FOOT_TEXT_Y if look.FOOT_TEXT_Y is not None else look.FOOT_H
    foot_h = look.FOOT_TEXT_H if look.FOOT_TEXT_H is not None else look.FOOT_H

    def root_rects(W: float, H: float) -> Rects:
        scroll_bottom = H if fade is not None else H - look.FOOT_H
        rects: Rects = {
            switch: QRectF(W - look.LANG_RIGHT, look.LANG_Y, lang_w, look.LANG_H),
            window.gift: QRectF(W - look.LANG_RIGHT - 56, 18, 44, 44),
            scroll: QRectF(8, look.HEAD_H - 16, W - 8, scroll_bottom - look.HEAD_H + 16),
        }
        if fade is not None:
            rects[fade] = QRectF(0, H - look.FOOT_FADE, W, look.FOOT_FADE)
        fx = W - 24.0
        for link in reversed(links):
            width = tw(link.text(), look.font_for("footLink")[0])
            fx -= width
            rects[link] = QRectF(fx, H - foot_y, math.ceil(width) + 1, foot_h)
            fx -= spacing
        rects[window.name_label] = QRectF(left, H - foot_y, max(40, fx - left), foot_h)
        return rects

    widgets = [switch, window.gift, scroll, window.name_label, *links] + (
        [fade] if fade is not None else []
    )
    place(
        root,
        widgets,
        root_rects,
        lambda W: look.HEAD_H + 300 + look.FOOT_H,
        min_width=theme.window_sizes("client")[0][0],
    )

    # the cards
    status = _status_card(window, look, compact)
    cards.append(status)
    panel = window.playback
    player = _player(panel, look, page)
    help_card = _help_card(window, look)
    version_card = _version_card(window, look)
    cards += [help_card, version_card]
    # the experimental version's box, under the cards (painted by Qt, as in the usual look)
    box = window.experiment_box
    box_h = float(box.sizeHint().height())

    under_footer = look.FOOT_H if look.FOOT_FADE else 0  # the page's end clears the footer

    def margins(width: float) -> tuple[float, float, float, float]:
        if bar.isVisible():
            right = look.MARGIN_SCROLL - look.SCROLL_INSET
        else:  # the bar's inset still narrows the page: count from the window's edge
            right = look.MARGIN_RIGHT - max(0.0, scroll.width() - width)

        # a maximized window: the cards keep a comfortable width, in the middle
        spare = max(0.0, (width - 16 - right - CARDS_MAX) / 2)
        return 16 + spare, 16, right + spare, 14 + under_footer

    def page_height(width: float) -> float:
        L, T, R, B = margins(width)
        cw = width - L - R
        status_h = height_for(status, cw)
        panel_h = height_for(panel, cw)
        bottom = look.BOTTOM_H if panel.wide_now else 2 * look.BOTTOM_H + look.GAP
        return T + status_h + look.GAP + panel_h + look.GAP + bottom + look.GAP + box_h + B

    def page_rects(W: float, H: float) -> Rects:
        L, T, R, _ = margins(W)
        cw = W - L - R
        status_h = height_for(status, cw)
        panel_h = height_for(panel, cw)
        extra = max(0.0, H - page_height(W))
        panel._lk_extra_h = extra
        panel_h += extra
        y = T
        rects: Rects = {status: QRectF(L, y, cw, status_h)}
        y += status_h + look.GAP
        rects[panel] = QRectF(L, y, cw, panel_h)
        y += panel_h + look.GAP
        if panel.wide_now:
            cg = look.column_gap()
            rw = round((cw - cg) * look.RIGHT_SHARE)
            lw = cw - cg - rw
            rects[help_card] = QRectF(L, y, lw, look.BOTTOM_H)
            rects[version_card] = QRectF(L + lw + cg, y, rw, look.BOTTOM_H)
        else:
            rects[help_card] = QRectF(L, y, cw, look.BOTTOM_H)
            y += look.BOTTOM_H + look.GAP
            rects[version_card] = QRectF(L, y, cw, look.BOTTOM_H)
        y += look.BOTTOM_H + look.GAP
        rects[box] = QRectF(L + 4, y, cw - 4, box_h)
        return rects

    def page_height_final(width: float) -> float:
        panel._lk_extra_h = 0
        return page_height(width)

    # what the look draws over the cards (an arrow from the art to a button, ...)
    overlay = QWidget(page)
    overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    tag(overlay, "overlay")

    def over(p, lk) -> None:
        hero = panel.hero_frame
        lk.page_overlay(
            p,
            QRectF(hero.geometry()).translated(panel.pos()),
            QRectF(status.geometry()),
            not panel.wide_now,
            hero_state(panel),
        )

    attach(overlay, _lk_draw=over)

    def page_rects_all(W: float, H: float) -> Rects:
        rects = page_rects(W, H)
        rects[overlay] = QRectF(0, 0, W, H)
        return rects

    def page_min_width() -> int:
        """300, or wider while the starred way's card (a fixed-size game) would not fit."""
        way = panel.way_card
        if way.isHidden() or way.width() <= 0:
            return 300
        around = page.width() - way.width()  # the page's and the panel's margins
        return max(300, way.minimumSizeHint().width() + around)

    place(
        page,
        [status, panel, help_card, version_card, box, overlay],
        page_rects_all,
        page_height_final,
        min_width=page_min_width,
    )
    overlay.raise_()
    panel._lk_tuned = True
    arranged(panel)
    del player


# ----- the status card -----


def _card(widget: QWidget, kind: str) -> QWidget:
    tag(widget, "card", kind=kind)
    return widget


def _status_card(window, look: Look, compact: bool) -> QWidget:
    card = window.status_title.parentWidget()
    while card is not None and card.objectName() != "card":
        card = card.parentWidget()
    assert card is not None  # the status texts sit in a card
    _card(card, "status")
    dot, title, detail, toggle = (
        window.dot,
        window.status_title,
        window.status_detail,
        window.toggle,
    )
    tag(dot, "dot", on=theme.GREEN, off=theme.GRAY)
    dot.setMinimumSize(0, 0)
    dot.setMaximumSize(10000, 10000)
    tag(title, "text", font="status")
    tag(detail, "text", font=look.COMPACT_ROLES.get("detail", "detail") if compact else "detail")
    tag(window.host_line, "text", font="host")
    tag(toggle, "btn", icon="power", fs=14, stop=True)
    tag(window.take_over, "btn", kind="plain", fs=13.5)
    title_h = font_height(look, "status")
    detail_h = font_height(look, "detail")
    base_h = look.STATUS_H_COMPACT if compact else look.STATUS_H

    def button_w() -> float:
        on = toggle.property("kind") != "primary"
        return fit(
            look, toggle.text(), RU_STOP if on else RU_START, look.STATUS_BUTTON[0 if on else 1]
        )

    def stacked(W: float) -> bool:
        """The texts don't fit beside the button (a narrow window): the button goes under them."""
        bw = button_w()
        if not window.take_over.isHidden():
            bw += 12 + fit(look, window.take_over.text(), RU_START, look.STATUS_BUTTON[1], 13.5)
        _, tx, _, _, _ = look.status_places(W, base_h, bw)
        text_w = W - tx - bw - 40
        return (
            tw(title.text(), look.font_for("status")[0]) > text_w
            or tw(detail.text(), look.font_for("detail")[0]) > text_w
        )

    def wrapped(W: float) -> tuple[float, float]:
        """The heights of the title and the detail broken into lines (when stacked)."""
        _, tx, _, _, _ = look.status_places(W, base_h, button_w())
        text_w = W - tx - 24
        th = look.wrap_height("status", title.text(), text_w)
        dh = look.wrap_height("detail", detail.text(), text_w) if detail.text() else detail_h
        return th, dh

    def height(width: float) -> float:
        extra = 22 if not window.host_line.isHidden() else 0
        if stacked(width):
            th, dh = wrapped(width)
            return base_h + 42 + 14 + extra + (th - title_h) + (dh - detail_h)
        return base_h + extra

    def rects(W: float, H: float) -> Rects:
        bw = button_w()
        h = base_h
        dx, tx, ty, dy, button = look.status_places(W, h, bw)
        wrap = stacked(W)
        title.setProperty("lk_wrap", wrap)
        detail.setProperty("lk_wrap", wrap)
        if wrap:
            text_w = W - tx - 24
            th, dh = wrapped(W)
            dy += th - title_h
            host_h = 22 if not window.host_line.isHidden() else 0
            by = dy + dh + 14 + host_h
            found: Rects = {
                dot: QRectF(dx - 14, ty + title_h / 2 - 14, 28, 28),
                title: QRectF(tx, ty, text_w, th),
                detail: QRectF(tx, dy, text_w, dh),
                window.host_line: QRectF(tx, dy + dh + 4, text_w, 20),
                toggle: QRectF(tx, by, bw, button.height()),
            }
            if not window.take_over.isHidden():
                tw_ = fit(look, window.take_over.text(), RU_START, look.STATUS_BUTTON[1], 13.5)
                found[window.take_over] = QRectF(tx + bw + 12, by, tw_, button.height())
            return found
        text_w = W - tx - bw - 40
        found = {
            dot: QRectF(dx - 14, h / 2 - 14, 28, 28),
            title: QRectF(tx, ty, text_w, title_h),
            detail: QRectF(tx, dy, text_w, detail_h),
            toggle: button,
            window.host_line: QRectF(tx, h - 8, text_w, 20),
        }
        if not window.take_over.isHidden():
            tw_ = fit(look, window.take_over.text(), RU_START, look.STATUS_BUTTON[1], 13.5)
            found[window.take_over] = QRectF(
                button.x() - 12 - tw_, button.y(), tw_, button.height()
            )
            found[title] = QRectF(tx, ty, text_w - tw_ - 12, title_h)
            found[detail] = QRectF(tx, dy, text_w - tw_ - 12, detail_h)
        return found

    place(card, [dot, title, detail, toggle, window.take_over, window.host_line], rects, height)
    return card


# ----- the player -----


def _player(panel, look: Look, page: QWidget) -> None:
    hero, queue, add, library = (
        panel.hero_frame,
        panel.queue_card,
        panel.add_card,
        panel.library_card,
    )
    way = panel.way_card  # the experimental version's starred way, when there is one
    for card, kind in ((queue, "queue"), (add, "add"), (library, "lib"), (way, "way")):
        _card(card, kind)
    layout = way.layout()
    if layout is not None:
        layout.setContentsMargins(16, 14, 16, 14)
    page_cards(page).extend([queue, add, library, hero, way])
    panel._lk_hero = hero
    _hero(panel, look, page)
    _spinner(panel, look)
    _queue_card(panel, look)
    _add_card(panel, look)
    _library_card(panel.library_card, panel, look)
    panel._lk_extra_h = 0

    def compact_queue_h() -> float:
        rows = len(panel._queue)
        if not rows:
            return look.QUEUE_EMPTY_H

        shown = min(rows, 5)
        return look.QUEUE_TOP - 2 + shown * look.QUEUE_ROW + 8

    def compact_lib_h() -> float:
        return max(look.LIB_MIN, panel.library_card.layout().heightForWidth(400))

    def hero_h() -> float:
        return hero.layout().heightForWidth(600)

    def way_h() -> float:
        """The starred way's card and the gap after it (none while it is hidden)."""
        return 0.0 if way.isHidden() else way.sizeHint().height() + look.GAP

    def height(width: float) -> float:
        if panel.wide_now:
            return look.HERO_H + look.GAP + way_h() + look.WIDE_COLUMNS_MIN

        return (
            hero_h()
            + look.GAP
            + way_h()
            + compact_queue_h()
            + look.GAP
            + look.ADD_H
            + look.GAP
            + compact_lib_h()
        )

    def rects(W: float, H: float) -> Rects:
        if panel.wide_now:
            cg = look.column_gap()
            rw = round((W - cg) * look.RIGHT_SHARE)
            lw = W - cg - rw
            wh = way_h()
            cols = H - look.HERO_H - look.GAP - wh
            y = look.HERO_H + look.GAP + wh
            add_h = add.layout().heightForWidth(rw)
            found = {
                hero: QRectF(0, 0, W, look.HERO_H),
                queue: QRectF(0, y, lw, cols),
                add: QRectF(lw + cg, y, rw, add_h),
                library: QRectF(lw + cg, y + add_h + look.GAP, rw, cols - add_h - look.GAP),
            }
            if wh:
                found[way] = QRectF(0, look.HERO_H + look.GAP, W, wh - look.GAP)
            return found
        y = 0.0
        found: Rects = {}
        hh = hero_h()
        found[hero] = QRectF(0, y, W, hh)
        y += hh + look.GAP
        wh = way_h()
        if wh:
            found[way] = QRectF(0, y, W, wh - look.GAP)
            y += wh
        qh = compact_queue_h() + getattr(panel, "_lk_extra_h", 0)
        found[queue] = QRectF(0, y, W, qh)
        y += qh + look.GAP
        add_h = add.layout().heightForWidth(round(W))
        found[add] = QRectF(0, y, W, add_h)
        y += add_h + look.GAP
        found[library] = QRectF(0, y, W, compact_lib_h())
        return found

    place(panel, [hero, way, queue, add, library], rects, height)


def _hero(panel, look: Look, page: QWidget) -> None:
    hero = panel.hero_frame
    tag(hero, "hero", kind="hero")
    hero.setObjectName("lookHero")
    leaves = [
        panel.playing_label,
        panel.channel_chip,
        panel.idle_title,
        panel.now_line,
        panel.title,
        panel.uploader,
        panel.seek,
        panel.elapsed,
        panel.total,
        panel.previous,
        panel.pause,
        panel.next,
        panel.speaker,
        panel.volume,
        panel.volume_label,
    ]
    groups = {panel.playing_label: panel.eyebrow, panel.channel_chip: panel.eyebrow}
    for leaf in (panel.title, panel.uploader, panel.seek, panel.elapsed, panel.total):
        groups[leaf] = panel.track_card
    tag(panel.playing_label, "eyebrow")
    tag(panel.channel_chip, "chip")
    panel.channel_chip.setStyleSheet("background: transparent; border: none;")  # the look draws it
    tag(panel.title, "title", px=54)
    tag(panel.idle_title, "title", px=54)
    tag(panel.now_line, "text", font="sub")
    tag(panel.uploader, "text", font="sub")
    tag(panel.elapsed, "text", font="time")
    tag(panel.total, "text", font="time", align="r")
    tag(panel.volume_label, "text", font="volume")
    tag(panel.speaker, "round", icon="volume", d=1, kind="bare")
    panel.speaker.setText("")
    for widget, d, kind in zip(
        (panel.previous, panel.pause, panel.next),
        (d for _, d in look.TRANSPORT),
        ("plain", "accent", "plain"),
        strict=True,
    ):
        tag(widget, "round", d=d, kind=kind)
        widget.setIcon(widget.icon().__class__())
    panel.seek.painted = "look"
    panel.seek.inset = look.SEEK_KNOB / 2 + 2
    tag(panel.seek, "slider", big=True, knob=look.SEEK_KNOB)
    panel.volume.painted = "look"
    panel.volume.inset = look.VOLUME_KNOB / 2 + 2
    panel.volume.setMinimumWidth(0)
    tag(panel.volume, "slider", big=False, knob=look.VOLUME_KNOB)
    panel._cover_size = 360
    hero._lk_panel = panel
    hero._lk_extra = lambda p, lk: _paint_hero(p, lk, panel)

    def title_h(px: int) -> float:
        return look.title_height(px)

    def height(width: float) -> float:
        if panel.wide_now:
            return look.HERO_H
        return look.COMPACT_HERO_TRACK if panel._has_track else look.COMPACT_HERO

    def rects(W: float, H: float) -> Rects:
        found: Rects = {}
        track = panel._has_track
        if panel.wide_now:
            g = look.hero_places(0, 0, W, H)
            avail = g.right - g.tx
            ew = look.eyebrow_width(look.eyebrow_text())
            found[panel.playing_label] = QRectF(g.tx, g.eyebrow_y, ew + 4, look.EYEBROW_H)
            chip = panel.channel_chip.text().replace("🔊", "").strip()
            panel.channel_chip.setProperty("lk_text", chip)
            found[panel.channel_chip] = QRectF(
                g.tx + ew + look.CHIP_GAP,
                g.eyebrow_y + look.CHIP_DY,
                look.chip_width(chip),
                look.CHIP_H,
            )
            # a long title gets smaller (down to 3/4) before it is cut short
            px = g.title_px
            wanted = tw(
                panel.title.full_text()
                if hasattr(panel.title, "full_text")
                else panel.title.text(),
                look.title_font(px),
            )
            if wanted > avail - 4:
                px = max(round(g.title_px * 0.75), int(g.title_px * (avail - 4) / wanted))
            dx = look.TITLE_DX
            found[panel.title] = QRectF(
                g.tx - dx,
                g.title_y + (title_h(g.title_px) - title_h(px)) / 2,
                avail + dx,
                title_h(px),
            )
            panel.title.setProperty("lk_px", px)
            idle_y = g.title_y if track else g.title_y - 16
            found[panel.idle_title] = QRectF(g.tx - dx, idle_y, avail + dx, title_h(g.title_px))
            panel.idle_title.setProperty("lk_px", g.title_px)
            found[panel.uploader] = QRectF(g.tx, g.sub_y, avail, font_height(look, "sub"))
            found[panel.now_line] = QRectF(
                g.tx, g.sub_y - (0 if track else 16), avail, font_height(look, "sub")
            )
            knob = look.SEEK_KNOB / 2 + 2
            found[panel.seek] = QRectF(g.tx - knob, g.seek_y - 12, avail + 2 * knob, 24)
            th = font_height(look, "time")
            found[panel.elapsed] = QRectF(g.tx, g.times_y, 80, th)
            found[panel.total] = QRectF(g.tx + avail - 80, g.times_y, 80, th)
            for widget, (dx, d) in zip(
                (panel.previous, panel.pause, panel.next), look.TRANSPORT, strict=True
            ):
                bw, bh = look.round_extent(d)
                found[widget] = QRectF(g.tx + dx - bw / 2, g.controls_y - bh / 2, bw, bh)
            vx = g.volume_x
            found[panel.speaker] = QRectF(vx - 12, g.controls_y - 12, 24, 24)
            knob = look.VOLUME_KNOB / 2 + 2
            found[panel.volume] = QRectF(
                vx + 22 - knob, g.controls_y - 12, look.VOLUME_W + 2 * knob, 24
            )
            found[panel.volume_label] = QRectF(
                vx + look.VOLUME_LABEL_DX, g.controls_y - 11, 60, font_height(look, "volume")
            )
            return found
        # one column: the art on top, then the track or the line about nothing playing
        g = look.compact_places(W, track)
        found[panel.idle_title] = QRectF(0, g["title"], W, title_h(look.IDLE_PX))
        panel.idle_title.setProperty("lk_px", look.IDLE_PX)
        found[panel.title] = QRectF(24, g["title"], W - 48, title_h(look.IDLE_PX))
        panel.title.setProperty("lk_px", look.IDLE_PX)
        found[panel.uploader] = QRectF(24, g["sub"], W - 48, font_height(look, "idleSub"))
        found[panel.now_line] = QRectF(24, g["sub"], W - 48, font_height(look, "idleSub"))
        if "seek" in g:
            knob = look.SEEK_KNOB / 2 + 2
            sw = min(W - 96, 420)
            sx = (W - sw) / 2
            found[panel.seek] = QRectF(sx - knob, g["seek"] - 12, sw + 2 * knob, 24)
            th = font_height(look, "time")
            found[panel.elapsed] = QRectF(sx, g["seek"] + 12, 80, th)
            found[panel.total] = QRectF(sx + sw - 80, g["seek"] + 12, 80, th)
        cx = W / 2
        for widget, (dx, d) in zip(
            (panel.previous, panel.pause, panel.next), look.TRANSPORT_COMPACT, strict=True
        ):
            bw, bh = look.round_extent(d)
            found[widget] = QRectF(cx + dx - bw / 2, g["controls"] - bh / 2, bw, bh)
        vy = g["volume"]
        sp, vl, vw, lb = look.COMPACT_VOLUME
        found[panel.speaker] = QRectF(cx + sp - 12, vy - 12, 24, 24)
        knob = look.VOLUME_KNOB / 2 + 2
        found[panel.volume] = QRectF(cx + vl - knob, vy - 12, vw + 2 * knob, 24)
        found[panel.volume_label] = QRectF(cx + lb, vy - 11, 60, font_height(look, "volume"))
        return found

    for leaf in (panel.now_line, panel.uploader):
        leaf.setProperty("lk_align", "l")
    place(hero, leaves, rects, height, groups=groups)
    panel.info.hide()
    panel.cover.hide()
    panel.meters.hide()
    panel.lcd_line.hide()


def _paint_hero(p, look: Look, panel) -> None:
    hero = panel.hero_frame
    W, H = hero.width(), hero.height()
    state = hero_state(panel)
    compact = not panel.wide_now
    # the texts follow the view: centered in one column
    align = "c" if compact else "l"
    for leaf in (panel.now_line, panel.uploader):
        if leaf.property("lk_align") != align:
            leaf.setProperty("lk_align", align)
            leaf.setProperty("lk_font", "idleSub" if compact else "sub")
        leaf.setProperty("lk_dots", not compact)  # "M83  ·  by anya" under the big title
    for leaf in (panel.title, panel.idle_title):  # one column: centered, as the mockup
        role = "idle" if compact else "title"
        if leaf.property("lk") != role:
            leaf.setProperty("lk", role)
            leaf.update()
    if compact:
        look.compact_art(p, W, 2, 224, state.cover, state)
        return
    look.card_body(p, 0, 0, W, H, "hero")  # its shadow: drawn by the page
    look.hero_left(p, 0, 0, W, H, state.cover, state)
    if look.hero_right_shown(W, H):
        look.hero_right(p, 0, 0, W, H, state)


# ----- the turning art -----

SPIN_MS = 40  # 25 frames a second, only while music plays and the window is seen


def _spinner(panel, look: Look) -> None:
    """A timer that redraws the hero's art while it turns.

    The poll alone would move it only twice a second.
    """
    panel._lk_spin = None
    if not look.SPINS:
        return
    timer = QTimer(panel)
    timer.setInterval(SPIN_MS)

    def tick() -> None:
        if not spinning(panel):
            timer.stop()
            return
        hero = panel.hero_frame
        if panel.wide_now:  # only the art: the record or the tape, left of the texts
            art = QRect(
                0, 0, math.ceil(look.hero_text_x(hero.width(), hero.height())), hero.height()
            )
        else:
            art = QRect(0, 0, hero.width(), 232)
        hero.update(art)

    timer.timeout.connect(tick)
    panel._lk_spin = timer


def spinning(panel) -> bool:
    """Whether the hero's art turns now: a track plays (not paused) in a window on the screen."""
    state = panel._state
    window = panel.window()
    return bool(
        panel._has_track
        and state is not None
        and state.current is not None
        and not state.paused
        and state.moving
        and panel.isVisible()
        and not window.isMinimized()
    )


def spin(panel) -> None:
    """Start or stop the turning (from the panel's progress update, on every poll)."""
    timer = getattr(panel, "_lk_spin", None)
    if timer is None:
        return
    if spinning(panel):
        if not timer.isActive():
            timer.start()
    else:
        timer.stop()


# ----- the queue, the search, the library -----


def _queue_card(panel, look: Look) -> None:
    card = panel.queue_card
    head = [
        w
        for w in card.findChildren(QLabel)
        if w.property("role") == "cardTitle" and w.parentWidget() is not None
    ]
    title = head[0]
    tag(title, "text", font="cardTitle")
    tag(panel.queue_count, "count")
    tag(panel.shuffle_button, "round", icon="shuffle", d=36, kind="plain")
    tag(panel.loop_button, "round", icon="repeat", d=36, kind="plain")
    tag(panel.clear_button, "round", icon="trash", d=36, kind="plain")
    panel._show_loop(panel._state.loop if panel._state is not None else "off")
    tag(panel.save_link, "btn", icon="heart", fs=13, kind="plain")
    panel.save_link.setIcon(panel.save_link.icon().__class__())
    tag(panel.queue_empty, "none")
    tag(panel.queue_more, "text", font="rowSub")
    lst = panel.queue_list
    lst.setStyleSheet(
        "QListWidget { background: transparent; border: none; padding: 0; outline: none; }"
        "QListWidget::item { background: transparent; border: none; padding: 0; margin: 0; }"
    )
    lst.setSpacing(0)
    overlay_bar(lst)
    lst.verticalScrollBar().setProperty("lk_queue", True)

    card._lk_extra = lambda p, lk: lk.queue_card(
        p, card.width(), card.height(), not panel.queue_empty.isHidden()
    )
    title_h = font_height(look, "cardTitle")

    def rects(W: float, H: float) -> Rects:
        title_w = tw(title.text(), look.font_for("cardTitle")[0])
        save_w = fit(look, panel.save_link.text(), RU_SAVE, 214, 13)
        save = look.save_button(W)
        save = QRectF(save.right() - save_w, save.y(), save_w, save.height())
        sx, sy, sd = look.shuffle_center(W, save_w)
        bw, bh = look.round_extent(sd)
        count_w = look.count_width(panel.queue_count.text())
        ty = look.queue_title_y()
        more = 0 if panel.queue_more.isHidden() else 26
        # the round buttons stand in a row from the shuffle's place leftwards, the hidden ones
        # leaving no gap
        rounds: Rects = {}
        x = sx
        left_edge = save.left()
        for widget in (panel.shuffle_button, panel.loop_button, panel.clear_button):
            rounds[widget] = QRectF(x - bw / 2, sy - bh / 2, bw, bh)
            if not widget.isHidden():
                left_edge = x - bw / 2
                x -= bw + 6
        count_x = 24 + title_w + look.COUNT_GAP
        if count_x + count_w > left_edge - 8:
            count_w = 0.0  # no room beside the buttons: left out rather than cut or covered
        return {
            **rounds,
            title: QRectF(
                24, ty, title_w + 4, title_h
            ),  # + 4: a rounded width cuts the last letter
            panel.queue_count: QRectF(count_x, ty, count_w, title_h + 6),
            panel.save_link: save,
            panel.queue_list: look.queue_list_rect(W, H, more),
            panel.queue_more: QRectF(24, H - 30, W - 48, 20),
        }

    place(
        card,
        [
            title,
            panel.queue_count,
            panel.save_link,
            panel.shuffle_button,
            panel.loop_button,
            panel.clear_button,
            panel.queue_list,
            panel.queue_empty,
            panel.queue_more,
        ],
        rects,
        lambda w: 160,
    )


def queue_row(row) -> None:
    """A row of the queue in the look (from QueueRow.__init__)."""
    look = current()
    if look is None or not row.player:
        return
    number = row.number.text().strip(".")
    tag(row, "qrow", number=int(number) if number.isdigit() else 1)
    tag(row.title, "text", font="rowTitle")
    if row.under is not None:
        tag(row.under, "text", font="rowSub")
    tag(row.length, "rowtime")
    tag(row.remove, "icon", icon="x")
    row.remove.setText("")
    row.remove.setCursor(Qt.CursorShape.PointingHandCursor)
    row.setFixedHeight(look.QUEUE_ROW)
    title_h, sub_h = font_height(look, "rowTitle"), font_height(look, "rowSub")
    widgets = [row.number, row.grip, row.cover, row.title, row.length, row.remove]
    if row.under is not None:
        widgets.append(row.under)

    def rects(W: float, H: float) -> Rects:
        places = look.queue_row_rects(W, title_h, sub_h)
        found: Rects = {
            row.title: places["title"],
            row.length: places["length"],
            row.remove: places["remove"],
        }
        if row.under is not None:
            found[row.under] = places["sub"]
        return found

    place(row, widgets, rects, lambda w: look.QUEUE_ROW, min_width=200)


def _add_card(panel, look: Look) -> None:
    card = panel.add_card
    title = next(w for w in card.findChildren(QLabel) if w.property("role") == "cardTitle")
    tag(title, "text", font="cardTitle")
    query: QLineEdit = panel.query
    query.setStyleSheet(look.field_style())
    if look.PLACEHOLDER:
        palette = query.palette()
        palette.setColor(palette.ColorRole.PlaceholderText, QColor(look.PLACEHOLDER))
        query.setPalette(palette)

    query.setTextMargins(look.FIELD_TEXT_X - 2, 0, 0, 0)
    query.removeAction(panel.search_action)
    tag(panel.channel, "combo")
    tag(panel.enqueue, "btn", kind="plain", fs=14)
    tag(panel.play_now, "btn", kind="accent", icon="play", fs=14)
    panel.play_now.setIcon(panel.play_now.icon().__class__())
    tag(panel.result, "text", font="result")
    title_h = font_height(look, "cardTitle")
    card._lk_extra = lambda p, lk: lk.field(
        p, query.x(), query.y(), query.width(), query.height(), query.placeholderText()
    )
    # the magnifier in the field still shows matches: a click on it
    attach(query, _lk_search=panel.search_action)

    def extra_h() -> float:
        h = 0.0
        if not panel.result.isHidden() and panel.result.text():
            h += 28
        if not panel.results_box.isHidden():
            h += panel.results_box.sizeHint().height() + 12
        return h

    def rects(W: float, H: float) -> Rects:
        g = look.add_places(W)
        widths = list(g["widths"])  # the mockup's thirds
        # a longer word (English "To the queue") takes room from the channel's box
        font = look.bf(14, 700)
        needs = [0.0, tw(panel.enqueue.text(), font) + 30, tw(panel.play_now.text(), font) + 52]
        for index in (1, 2):
            short = needs[index] - widths[index]
            if short > 0:
                widths[index] += short
                widths[0] -= short
        left, ry, rh = g["left"], g["row_y"], g["row_h"]
        gaps = (g["right"] - left - sum(widths)) / 2
        x1 = left + widths[0] + gaps
        tx, ty = g["title"]
        found: Rects = {
            title: QRectF(tx, ty, W - 2 * tx, title_h),
            query: g["field"],
            panel.channel: QRectF(left, ry, widths[0], rh),
            panel.enqueue: QRectF(x1, ry, widths[1], rh),
            panel.play_now: QRectF(x1 + widths[1] + gaps, ry, widths[2], rh),
        }
        y = look.ADD_H - 8
        if not panel.result.isHidden() and panel.result.text():
            found[panel.result] = QRectF(24, y - 6, W - 48, 22)
            y += 28
        if not panel.results_box.isHidden():
            found[panel.results_box] = QRectF(22, y, W - 44, panel.results_box.sizeHint().height())
        return found

    place(
        card,
        [
            title,
            query,
            panel.channel,
            panel.enqueue,
            panel.play_now,
            panel.result,
            panel.results_box,
        ],
        rects,
        lambda w: look.ADD_H + extra_h(),
    )


def _library_card(card, panel, look: Look) -> None:
    tag(card.history_tab, "tab")
    tag(card.saved_tab, "tab")
    tag(card.clear_history, "text", font="clear", align="r")
    tag(card.result, "text", font="result")
    for note in (card.history_empty, card.saved_empty):
        tag(note, "text", font="rowSub", align="c")
    tag(card.save_queue, "btn", kind="plain", icon="heart", fs=13)
    for lst in (card.history_list, card.saved_list):
        lst.rows.setSpacing(0)
        lst.rows.setContentsMargins(0, 4, 0, 0)
        overlay_bar(lst)

    def strip(p, lk) -> None:
        widths = [card.history_tab.width(), card.saved_tab.width()]
        lk.tab_strip(
            p,
            card.history_tab.x() - lk.TAB_PAD,
            card.history_tab.y() - lk.TAB_Y,
            card.width() - 40,
            widths,
        )

    card._lk_extra = strip

    def rects(W: float, H: float) -> Rects:
        tw1 = look.tab_width(card.history_tab.text())
        tw2 = look.tab_width(card.saved_tab.text())
        x = 20 + look.TAB_PAD
        ty = 16 + look.TAB_Y
        found: Rects = {
            card.history_tab: QRectF(x, ty, tw1, look.TAB_H),
            card.saved_tab: QRectF(x + tw1 + look.TAB_GAP, ty, tw2, look.TAB_H),
            card.clear_history: QRectF(W - 20 - 120 + look.CLEAR_DX, 16, 120, look.TAB_BOX_H),
        }
        bottom = 6
        if not card.result.isHidden() and card.result.text():
            found[card.result] = QRectF(20, H - 28, W - 40, 22)
            bottom = 30
        inset = look.PADS.get("thumb", 0)  # room for a cover's drawing left of the rows
        found[card.pages] = QRectF(
            20 - inset, look.LIB_TOP - 4, W - 40 + BAR_ROOM + inset, H - look.LIB_TOP + 4 - bottom
        )
        return found

    def height(width: float) -> float:
        rows = len(card.history_list.widgets()) - 0
        return max(look.LIB_MIN, look.LIB_TOP + min(rows, 4) * look.LIB_ROW + 10)

    place(
        card,
        [card.history_tab, card.saved_tab, card.clear_history, card.pages, card.result],
        rects,
        height,
    )


def library_row(row: QWidget, actions: Sequence[QAbstractButton]) -> None:
    """A row of the library in the look (from LibraryCard._row)."""
    look = current()
    if look is None:
        return
    tag(row, "none")
    row.setFixedHeight(look.LIB_ROW)
    cover = row.findChild(QLabel, "smallCover")
    names = [w for w in row.findChildren(QLabel) if w is not cover]
    if cover is not None:
        tag(cover, "thumb")
    if names:
        tag(names[0], "text", font="rowTitle")
    if len(names) > 1:
        tag(names[1], "text", font="rowSub")
    for action in actions:
        tag(action, "round", d=32, kind="plain")
        action.setIcon(action.icon().__class__())
    title_h, sub_h = font_height(look, "rowTitle"), font_height(look, "rowSub")
    bw, bh = look.round_extent(32)
    g = look.LIB_ROW_PLACES

    inset = look.PADS.get("thumb", 0)  # the list starts this far left of the rows' drawing

    def rects(W: float, H: float) -> Rects:
        found: Rects = {}
        cx_, cy_, cs = g.thumb
        if cover is not None:
            found[cover] = QRectF(inset + cx_, cy_, cs, cs)  # widened by its lk_pad when placed
        right = W - 96 - 40 * max(0, len(actions) - 2)
        (nx, ny), (sx, sy) = g.title, g.sub
        if names:
            found[names[0]] = QRectF(inset + nx, ny, right - nx - inset, title_h)
        if len(names) > 1:
            found[names[1]] = QRectF(inset + sx, sy, right - sx - inset, sub_h)
        for index, action in enumerate(reversed(actions)):
            cx = W - g.button_right - 40 * index

            found[action] = QRectF(cx - bw / 2, g.button_y - bh / 2, bw, bh)
        return found

    place(
        row,
        ([cover] if cover is not None else []) + names + list(actions),
        rects,
        lambda w: look.LIB_ROW,
        min_width=200,
    )


# ----- under the player -----


def _help_card(window, look: Look) -> QWidget:
    card = window._help_card
    _card(card, "listen")
    title = labels(card, "cardTitle")[0]
    tag(title, "text", font="cardTitle")
    steps = labels(card, "step")
    for step in steps:
        tag(step, "step")
    cookies = window.cookies_link
    tag(cookies, "btn", kind="soft", icon="spark", fs=13.5)
    card._lk_extra = lambda p, lk: lk.listen_deco(p, 0, 0, card.width(), card.height())
    title_h = font_height(look, "cardTitle")

    def rects(W: float, H: float) -> Rects:
        found: Rects = {title: QRectF(24, look.CARD_TITLE_Y, W - 48, title_h)}
        y = look.STEPS_TOP
        for step in steps:
            found[step] = QRectF(24, y, W - 48, look.STEP_H)
            y += look.STEP_SPACING
        found[cookies] = QRectF(
            24, y + 6, fit(look, cookies.text(), RU_COOKIES, look.COOKIES_W, 13.5), look.COOKIES_H
        )

        return found

    place(card, [title, *steps, cookies], rects, lambda w: look.BOTTOM_H)
    return card


def _version_card(window, look: Look) -> QWidget:
    card = window._version_card
    _card(card, "ver")
    title = labels(card, "cardTitle")[0]
    tag(title, "text", font="cardTitle")
    badge = QLabel(card)
    installed = version.installed(window.root_dir)
    number = getattr(installed, "version", "") or ""
    tag(badge, "verbadge", text=look.version_text(str(number)))
    tag(window.version_line, "text", font="verLine")
    tag(window.update_line, "text", font="verSub")
    tag(window.update_button, "btn", kind="accent", icon="check", fs=13.5)
    tag(window.check_update_button, "btn", kind="plain", icon="check", fs=13.5)
    title_h = font_height(look, "cardTitle")

    def rects(W: float, H: float) -> Rects:
        bw, bh = look.ver_badge_size()
        g = look.VERSION_PLACES
        check_w = fit(look, window.check_update_button.text(), RU_CHECK, g["check_w"], 13.5)
        found: Rects = {
            title: QRectF(24, look.CARD_TITLE_Y, W - 48, title_h),
            badge: QRectF(24, g["badge"], bw, bh),
            window.version_line: QRectF(24, g["line"], W - 48, font_height(look, "verLine")),
            window.update_line: QRectF(24, g["sub"], W - 48, font_height(look, "verSub")),
        }
        x = 24.0
        bh = g["button_h"]
        if not window.update_button.isHidden():
            up_w = fit(look, window.update_button.text(), RU_CHECK, g["check_w"], 13.5)
            found[window.update_button] = QRectF(x, H - g["button"], up_w, bh)
            x += up_w + 12
        found[window.check_update_button] = QRectF(x, H - g["button"], check_w, bh)
        return found

    place(
        card,
        [
            title,
            badge,
            window.version_line,
            window.update_line,
            window.update_button,
            window.check_update_button,
        ],
        rects,
        lambda w: look.BOTTOM_H,
    )
    return card


__all__ = ["adopt", "client", "library_row", "queue_row"]


def arranged(panel) -> None:
    """The panel changed between wide and one column, or its queue changed: place again."""
    if not panel.player:
        return
    panel.eyebrow.setVisible(panel.wide_now and panel._has_track)
    if panel.player:
        save = t("Save as playlist")
        panel.save_link.setText(save if panel.wide_now else "")
        panel.save_link.setToolTip("" if panel.wide_now else save)
    widget = panel
    while widget is not None:
        if widget.layout() is not None:
            widget.layout().invalidate()
        widget.updateGeometry()
        if widget.objectName() == "page":
            break
        widget = widget.parentWidget()
    stretch_rows(panel.queue_list)
    panel.hero_frame.update()


def hero_state(panel):
    """What the hero's art draws now."""
    from ..playback import track_length
    from .base import PaintState

    state = PaintState()
    current_state = panel._state
    track = current_state.current if current_state is not None and panel._has_track else None
    picture = panel.cover.pixmap()
    state.cover = picture if picture is not None and not picture.isNull() else None
    if track is not None and current_state is not None:
        state.title = track.title
        state.artist = track.uploader
        state.by = track.added_by or ""
        state.length = track_length(track)
        if track.duration:
            state.progress = max(0.0, min(1.0, panel.position() / track.duration))
        state.playing = not current_state.paused
        state.angle = (panel.position() * 40) % 360
    return state


# ----- the classic view (no mockup: the look's background, cards, buttons and fonts) -----


def _font_rule(selector: str, look: Look, role: str) -> str:
    font, color = look.classic_font_for(role)
    name = color if isinstance(color, str) else QColor(color).name()
    return (
        f"{selector} {{ font-family: '{font.family()}'; font-size: {font.pixelSize()}px; "
        f"font-weight: {int(font.weight())}; color: {name}; }}"
    )


def classic(window) -> None:
    """The classic view in the look: its background, cards and buttons; Qt lays it out."""
    look = current()
    if look is None:
        return
    root = window.centralWidget()
    tag(root, "rootbg")
    scroll: QScrollArea = window._scroll
    page = scroll.widget()
    assert page is not None  # the client window puts its page in the scroll area
    scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
    scroll.viewport().setAutoFillBackground(False)
    page.setAutoFillBackground(False)
    tag(page, "page")
    cards = page_cards(page)
    cards[:] = [w for w in page.findChildren(QFrame) if w.objectName() == "card"]
    for card in cards:
        tag(card, "card")
    for button in page.findChildren(QPushButton):
        if button.property("kind") not in (None, "", "primary", "plain"):
            continue
        if button.text().strip() in PAINTER.GLYPHS:
            tag(button, "glyph")
        elif button.text():
            tag(button, "btn", fs=13.5)
            # Qt sized it for its own font; the look writes the label in its own (often wider)
            button.setMinimumWidth(math.ceil(tw(button.text(), look.bf(13.5, 700))) + 36)

    for plate in root.findChildren(QWidget, "brand"):
        names = plate.findChildren(QLabel)
        for name in names:
            if name.objectName() == "appName":
                tag(name, "text", font="appName")
                name.setMinimumWidth(math.ceil(tw(name.text(), look.font_for("appName")[0])) + 4)
                if "appName" in look.BASELINES:
                    name.setMinimumHeight(round(look.text_height("appName")))
            elif not name.text():
                tag(name, "logo")
    for code in ("en", "uk", "ru"):
        choice = window.language_switch.button_for(code)
        choice.setFixedSize(look.LANG_W, look.LANG_H)
        tag(choice, "lang")
    window.language_switch.layout().setSpacing(look.LANG_STEP - look.LANG_W)
    body = look.font_for("detail")[0]
    root.setStyleSheet(
        f"QWidget {{ font-family: '{body.family()}'; }}"
        f"QSlider::handle:horizontal {{ background: {look.ACC}; border: 2px solid #ffffff; "
        "width: 12px; margin: -6px 0; border-radius: 8px; }"
        + _font_rule('QLabel[role="cardTitle"]', look, "cardTitle")
        + _font_rule('QLabel[role="statusTitle"]', look, "status")
        + _font_rule('QLabel[role="playerTitle"]', look, "rowTitle")
    )
