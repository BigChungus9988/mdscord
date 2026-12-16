"""The painted look: what every part of the client window looks like, and where it sits.

A skin with a look (skins.Skin.look) draws the client window as its mockup does: the same
primitives (a card, a button, a slider, ...) at the same places. A look subclasses Look and
changes the colors, the fonts and the art; the places are the ones of the real window, the
same for every look unless a look moves something.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, NamedTuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen, QPixmap

from ...core.i18n import t
from .kit import C, F, draw_img, icon, rr, text, tw, wrap_lines, wrapped_height

LANGS = ("EN", "UA", "RU")

# (dot middle x, text x, title y, detail y, button rect) in the status card
StatusPlaces = tuple[float, float, float, float, QRectF]


class LibRow(NamedTuple):
    """Where a library row's parts go (row coordinates)."""

    thumb: tuple[float, float, float]
    title: tuple[float, float]
    sub: tuple[float, float]
    button_y: float
    button_right: float


@dataclass
class Hero:
    """Where the track's parts go in the wide hero card (card coordinates)."""

    tx: float  # left of the text
    right: float  # right of the text
    eyebrow_y: float
    title_y: float
    title_px: int
    sub_y: float
    seek_y: float  # the middle of the bar
    times_y: float
    controls_y: float  # the middle of the buttons
    volume_x: float  # the speaker's middle


class Look:
    name = "look"
    dark = False
    # colors
    BG = "#f4efe6"
    CARD = "#ffffff"
    INK = "#222222"
    MUTED = "#6a6a6a"
    DIM = "#9a9a9a"
    ACC = "#e8553b"
    ACC2 = "#2e6f69"
    ACC3 = "#e8aa2f"
    BG_INK: str | None = None
    BG_MUTED: str | None = None
    FOOT_TEXT = "#ffffff"
    ON_ACC = "#ffffff"
    FIELD = "#ffffff"
    # fonts
    HEAD = "Manrope"
    BODY = "Manrope"
    MONO = "JetBrains Mono"
    TAG = "discord"
    # sizes of the window's frame (the mockups' places)
    HEAD_H = 76  # the cards start here
    FOOT_H = 46
    SCROLL_W = 6
    SCROLL_RIGHT = 6  # from the window's right edge to the bar
    STATUS_H = 88
    STATUS_H_COMPACT = 96
    HERO_H = 266
    QUEUE_ROW = 54
    LIB_ROW = 52
    ADD_H = 172
    LIB_MIN = 192
    BOTTOM_H = 222
    GAP = 16
    WIDE_COLUMNS_MIN = 380  # the queue's column under the wide hero is at least this tall
    COLUMN_GAP: float | None = None  # between the two columns (None: GAP)

    def column_gap(self) -> float:
        return self.GAP if self.COLUMN_GAP is None else self.COLUMN_GAP

    RIGHT_SHARE = 436 / 1136  # the right column's share in the wide player

    origin: tuple[float, float] = (0.0, 0.0)  # the painted widget's top-left in the window

    # ----- strings -----

    def eyebrow_text(self) -> str:
        return t("Now playing").upper()

    def tagline(self) -> str:
        return self.TAG

    def on_bg(self) -> tuple[str, str]:
        return (self.BG_INK or self.INK), (self.BG_MUTED or self.MUTED)

    # ----- fonts -----

    def hf(self, px: float, w: int = 800) -> QFont:
        return F(self.HEAD, px, w)

    def bf(self, px: float, w: int = 500) -> QFont:
        return F(self.BODY, px, w)

    def mf(self, px: float, w: int = 600) -> QFont:
        return F(self.MONO, px, w)

    def title_font(self, size: float = 56) -> QFont:
        return self.hf(size, 900)

    # roles drawn by their baseline (a handwritten font, whose box is far taller than its
    # letters): role -> (baseline below the widget's top, the widget's height, line height)
    BASELINES: ClassVar[dict[str, tuple[float, float, float]]] = {}

    def text_height(self, role: str) -> float:
        """How tall a text of the role is placed."""
        if role in self.BASELINES:
            return self.BASELINES[role][1]
        return QFontMetricsF(self.font_for(role)[0]).height()

    def wrap_height(self, role: str, s: str, w: float) -> float:
        """How tall a text of the role is when broken into lines to fit w."""
        font = self.font_for(role)[0]
        if role in self.BASELINES:
            _, height, line = self.BASELINES[role]
            return height + line * (len(wrap_lines(s, font, w)) - 1)
        return wrapped_height(s, font, w)

    def title_height(self, px: float) -> float:
        """How tall the big title of px is placed."""
        return QFontMetricsF(self.title_font(px)).height()

    def classic_font_for(self, role: str) -> tuple[QFont, str]:
        """A role's font in the classic view (laid out by Qt, by the font's box)."""
        return self.font_for(role)

    # roles of the plain texts: (font, color)
    def font_for(self, role: str) -> tuple[QFont, str]:
        ink, muted = self.INK, self.MUTED
        return {
            "status": (self.hf(21, 800), ink),
            "detail": (self.bf(14, 500), muted),
            "host": (self.bf(13, 500), muted),
            "cardTitle": (self.hf(21), ink),
            "count": (self.bf(13, 500), muted),
            "sub": (self.bf(17, 500), muted),
            "time": (self.mf(13, 600), muted),
            "volume": (self.mf(13, 700), ink),
            "rowTitle": (self.bf(15, 700), ink),
            "rowSub": (self.bf(13, 500), muted),
            "rowTime": (self.mf(13.5, 600), muted),
            "step": (self.bf(14.5, 500), ink),
            "note": (self.bf(13.5, 500), muted),
            "verLine": (self.bf(14.5, 600), ink),
            "verSub": (self.bf(13.5, 500), muted),
            "empty": (self.bf(15, 700), ink),
            "emptySub": (self.bf(13, 500), muted),
            "idleSub": (self.bf(14.5, 500), self.on_bg()[1]),
            "link": (self.bf(13.5, 600), muted),
            "clear": (self.bf(13.5, 600), muted),
            "footName": (self.hf(16, 800), self.FOOT_TEXT),
            "footLink": (self.bf(14, 500), C(self.FOOT_TEXT, 0.78).name(QColor.NameFormat.HexArgb)),
            "result": (self.bf(13.5, 600), muted),
            "appName": (self.hf(21, 800), self.on_bg()[0]),
            "tagline": (self.bf(12, 500), self.on_bg()[1]),
        }[role]

    # ----- primitives (a look changes these) -----

    def bg(self, p: QPainter, W: float, H: float) -> None:
        p.fillRect(QRectF(0, 0, W, H), C(self.BG))

    def card(
        self, p: QPainter, x: float, y: float, w: float, h: float, kind: str = "", seed: int = 0
    ) -> None:
        self.card_shadow(p, x, y, w, h, kind)
        self.card_body(p, x, y, w, h, kind)

    def card_shadow(
        self, p: QPainter, x: float, y: float, w: float, h: float, kind: str = ""
    ) -> None:
        """What a card draws around itself (its shadow), under the card."""

    def card_body(
        self, p: QPainter, x: float, y: float, w: float, h: float, kind: str = ""
    ) -> None:
        p.setPen(QPen(C(self.INK, 0.12), 1))
        p.setBrush(C(self.CARD))
        p.drawPath(rr(x, y, w, h, 14))

    # a widget of the role reaches this far past its drawing (a sketchy line, a tilted badge)
    PADS: ClassVar[dict[str, float]] = {}
    CARD_PAD = 0  # how far a card's drawing (its shadow) reaches past its edges

    def button(self, p, x, y, w, h, label, kind="plain", ic=None, fs=14, hover=False) -> None:
        fill, col = (self.ACC, self.ON_ACC) if kind == "accent" else (self.CARD, self.INK)
        p.setPen(QPen(C(self.INK, 0.2), 1))
        p.setBrush(C(fill))
        p.drawPath(rr(x, y, w, h, h / 2))
        self.label(p, x, y, w, h, label, col, ic, fs)

    def label(self, p, x, y, w, h, label, col, ic, fs, font=None) -> None:
        f = font or self.bf(fs, 700)
        total = tw(label, f) + (22 if ic else 0)
        if total > w - 12:
            total = w - 12
        sx = x + (w - total) / 2
        if ic:
            icon(p, ic, sx + 7, y + h / 2, 14, col)
            sx += 22
        text(p, sx, y, label, f, col, w=max(4, x + w - 6 - sx), h=h)

    def round_btn(self, p, cx, cy, d, ic, kind="plain", hover=False) -> None:
        if kind == "bare":
            icon(p, ic, cx, cy, 18, self.INK)
            return
        fill, col = (self.ACC, self.ON_ACC) if kind == "accent" else (self.CARD, self.INK)
        p.setPen(QPen(C(self.INK, 0.2), 1))
        p.setBrush(C(fill))
        p.drawEllipse(QPointF(cx, cy), d / 2, d / 2)
        icon(p, ic, cx + (2 if ic == "play" else 0), cy, d * 0.4, col)

    def round_extent(self, d: float) -> tuple[float, float]:
        """How wide and tall a round button of diameter d is drawn (for its widget)."""
        return d + 2, d + 2

    def slider(self, p, x, y, w, frac, knob=16, big=True) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.INK, 0.12))
        p.drawRoundedRect(QRectF(x, y - 3, w, 6), 3, 3)
        p.setBrush(C(self.ACC))
        p.drawRoundedRect(QRectF(x, y - 3, w * frac, 6), 3, 3)
        p.setBrush(C("#ffffff"))
        p.setPen(QPen(C(self.ACC), 2))
        p.drawEllipse(QPointF(x + w * frac, y), knob / 2, knob / 2)

    def dot(self, p, cx, cy, on, color=None) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(color or (self.ACC2 if on else self.DIM)))
        p.drawEllipse(QPointF(cx, cy), 7, 7)

    def thumb(self, p, img, x, y, s, i=0) -> None:
        if img is None or img.isNull():
            self.thumb_blank(p, x, y, s, i)
            return
        draw_img(p, img, x, y, s, s, 6)

    def thumb_blank(self, p, x, y, s, i=0) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.INK, 0.08))
        p.drawPath(rr(x, y, s, s, 6))
        icon(p, "note", x + s / 2, y + s / 2, s * 0.42, C(self.INK, 0.35))

    def card_title(self, p, x, y, s) -> float:
        f = self.hf(21)
        return text(p, x, y, s, f, self.INK)

    def count_tag(self, p, x, y, s) -> float:
        """The count beside the queue's title; returns its width."""
        return text(p, x, y + 4, s, self.bf(13, 500), self.MUTED)

    COUNT_GAP = 14

    def count_width(self, s) -> float:
        return tw(s, self.bf(13, 500)) + 4 if s else 0

    def field_style(self) -> str:
        f = self.field_font()
        return (
            "QLineEdit { background: transparent; border: none; padding: 0; "
            f"color: {self.INK}; font-family: '{f.family()}'; font-size: {f.pixelSize()}px; "
            f"font-weight: {int(f.weight())}; selection-background-color: {self.ACC}; }}"
        )

    def version_text(self, number: str) -> str:
        return number

    def field(self, p, x, y, w, h, placeholder=None) -> None:
        p.setPen(QPen(C(self.INK, 0.25), 1.2))
        p.setBrush(C(self.FIELD))
        p.drawPath(rr(x, y, w, h, 10))
        icon(p, "search", x + 22, y + h / 2, 16, self.MUTED)

    FIELD_TEXT_X = 42
    PLACEHOLDER: str | None = None  # the field's placeholder color (None: the style's)

    def field_font(self) -> QFont:
        return self.bf(14.5, 400)

    def combo(self, p, x, y, w, h, label) -> None:
        p.setPen(QPen(C(self.INK, 0.25), 1.2))
        p.setBrush(C(self.CARD))
        p.drawPath(rr(x, y, w, h, h / 2))
        icon(p, "volume", x + 20, y + h / 2, 14, self.INK)
        text(p, x + 34, y, label, self.bf(14, 600), self.INK, w=w - 34 - 30, h=h)
        icon(p, "chev", x + w - 18, y + h / 2, 12, self.INK)

    def chip(self, p, x, y, label) -> float:
        w = self.chip_width(label)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.ACC2, 0.15))
        p.drawPath(rr(x, y, w, 26, 13))
        icon(p, "volume", x + 17, y + 13, 13, self.ACC2)
        text(p, x + 30, y, label, self.bf(13, 700), self.ACC2, h=26)
        return w

    def chip_width(self, label) -> float:
        return 96 + tw(label, self.bf(13, 700)) - tw("Музыка", self.bf(13, 700))

    CHIP_H = 26
    CHIP_GAP = 14
    CHIP_DY = -5

    def eyebrow(self, p, x, y, s) -> float:
        return text(p, x, y, s, self.mf(12, 700), self.ACC)

    def eyebrow_width(self, s) -> float:
        return tw(s, self.mf(12, 700))

    EYEBROW_H = 18

    def row_index(self, p, x, y, i, h=48) -> None:
        text(p, x, y, str(i + 1), self.mf(13, 700), self.DIM, 26, "c", h=h)

    def row_highlight(self, p, x, y, w, h) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.ACC, 0.1))
        p.drawRoundedRect(QRectF(x, y, w, h), 10, 10)

    def tab_strip(self, p, x, y, w, widths) -> None:
        """What is under the two tabs (widths: each tab's width)."""

    def tab(self, p, x, y, w, h, label, active) -> None:
        f = self.bf(13.5, 700)
        if active:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(self.ACC, 0.14))
            p.drawPath(rr(x, y, w, h, h / 2))
        text(p, x, y, label, f, self.ACC if active else self.MUTED, w, "c", h=h)

    def tab_width(self, label) -> float:
        return tw(label, self.bf(13.5, 700)) + 28

    TAB_H = 30
    TAB_GAP = 6
    TAB_PAD = 0  # the tabs start this far right of the strip
    TAB_Y = 0  # the tabs' top under the strip's top
    TAB_BOX_H = 30  # the strip's height (the Clear link is centered in it)
    CLEAR_DX = 0

    def num_badge(self, p, x, y, n) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.ACC, 0.16))
        p.drawEllipse(QPointF(x + 10, y + 10), 10, 10)
        text(p, x, y, str(n), self.bf(12, 800), self.ACC, 20, "c", h=20)

    def ver_badge(self, p, x, y, version) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.ACC2, 0.15))
        p.drawPath(rr(x, y, 96, 28, 14))
        text(p, x, y, version, self.mf(13, 700), self.ACC2, 96, "c", h=28)

    def ver_badge_size(self) -> tuple[float, float]:
        return 96, 28

    def logo(self, p, cx, cy) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.ACC))
        p.drawEllipse(QPointF(cx, cy), 22, 22)
        icon(p, "note", cx, cy, 20, "#ffffff")

    def lang(self, p, x, y, code, active, hover=False) -> None:
        if active:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(self.INK))
            p.drawPath(rr(x, y, 40, 28, 14))
        text(p, x, y, code, self.mf(12, 700), self.BG if active else self.MUTED, 40, "c", h=28)

    LANG_W, LANG_H, LANG_STEP, LANG_Y, LANG_RIGHT = 40, 28, 42, 26, 150

    def footer_bg(self, p, W, H) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.INK))
        p.drawRect(QRectF(0, H - self.FOOT_H, W, self.FOOT_H))

    def scroll_colors(self) -> tuple[QColor, QColor]:
        return C(self.INK, 0.08), C(self.INK, 0.35)

    def scrollbar(self, p, x, top, bottom, f0, f1) -> None:
        tr, th = self.scroll_colors()
        h = bottom - top
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(tr)
        p.drawRoundedRect(QRectF(x, top, 6, h), 3, 3)
        p.setBrush(th)
        p.drawRoundedRect(QRectF(x, top + h * f0, 6, max(12, h * (f1 - f0))), 3, 3)

    # ----- art -----

    def hero_left(self, p, x, y, w, h, img, state) -> float:
        cs = h - 56
        draw_img(p, img, x + 28, y + 28, cs, cs, 12)
        return x + 28 + cs + 34

    def hero_text_x(self, w, h) -> float:
        """Where the track's text starts in the hero card (without drawing)."""
        return 28 + (h - 56) + 34

    def hero_right(self, p, x, y, w, h, state) -> float:
        return 28

    def hero_right_width(self, w, h) -> float:
        return 28

    def compact_art(self, p, W, y0, y1, img, state) -> None:
        pass

    def page_overlay(self, p, hero: QRectF, status: QRectF, compact: bool, state) -> None:
        """What is drawn over the cards (page coordinates), such as an arrow between two."""

    def queue_card(self, p, w, h, empty) -> None:
        """What the queue's card draws over its body (empty: nothing is queued)."""
        if empty:
            self.queue_empty(p, 0, 0, w, h)

    def queue_empty(self, p, x, y, w, h) -> None:
        pass

    def listen_deco(self, p, x, y, w, h) -> None:
        pass

    def draw_title(self, p, x, y, s, size, avail, color=None) -> None:
        text(p, x - 2, y, s, self.title_font(size), color or self.INK, avail)

    def idle_title(self, p, x, y, w, s) -> None:
        text(p, x, y, s, self.title_font(30), self.on_bg()[0], w, "c")

    IDLE_PX = 30
    TITLE_DX = 0  # the big title's widget starts this far left of the text (room for a mark)

    def header(self, p, W, name, tagline) -> None:
        self.logo(p, 46, 40)
        bi, bm = self.on_bg()
        text(p, 80, 16, name, self.hf(21, 800), bi)
        text(p, 81, 44, tagline, self.bf(12, 500), bm)

    def footer_name_font(self) -> QFont:
        return self.hf(16, 800)

    FOOT_FADE = 0  # the footer is a fade this tall over the page (the cards scroll under it)
    FOOT_TEXT_Y: float | None = None  # the footer's texts: their top above the window's bottom
    FOOT_TEXT_H: float | None = None

    def footer_fade(self, p, W, H) -> None:
        """The fade over the page at the window's bottom (FOOT_FADE)."""

    # ----- shadows a look draws under a button, on its card (they reach past the button) -----

    def button_shadow(self, p, x, y, w, h, kind) -> None:
        pass

    def round_shadow(self, p, cx, cy, d, kind) -> None:
        pass

    DISABLED_OPACITY = 0.4
    SLIDER_DISABLED_OPACITY = 0.55

    STOP_KIND = "plain"  # the kind of the button that stops the music

    # ----- places -----

    # The track's column is at least this wide: in a narrower window the art at the right goes.
    HERO_TEXT_MIN = 440

    def hero_right_shown(self, w, h) -> bool:
        return w - self.hero_text_x(w, h) - self.hero_right_width(w, h) >= self.HERO_TEXT_MIN

    def hero_places(self, x, y, w, h) -> Hero:
        tx = x + self.hero_text_x(w, h)
        right = x + w - (self.hero_right_width(w, h) if self.hero_right_shown(w, h) else 28)
        ey = y + 32
        return Hero(
            tx=tx,
            right=right,
            eyebrow_y=ey,
            title_y=ey + 22,
            title_px=54,
            sub_y=ey + 92,
            seek_y=y + h - 98,
            times_y=y + h - 98 + 12,
            controls_y=y + h - 42,
            volume_x=right - 200,
        )

    # the transport in the wide hero: (offset from the text's left, diameter) of prev, play, next
    TRANSPORT = ((20, 40), (84, 58), (148, 40))
    TRANSPORT_COMPACT = ((-74, 40), (0, 58), (74, 40))
    SEEK_KNOB = 16
    VOLUME_KNOB = 13
    VOLUME_W = 120
    VOLUME_ICON = 18

    def status_places(self, w: float, h: float, button_w: float) -> StatusPlaces:
        """(dot middle x, text x, title y, detail y, button rect) in the status card."""
        cy = h / 2
        return 30, 52, cy - 27, cy + 3, QRectF(w - 24 - button_w, cy - 21, button_w, 42)

    STATUS_BUTTON = (214, 196)  # Russian widths of "Stop music" and "Start music"

    def queue_title_y(self) -> float:
        return 18

    CARD_TITLE_Y = 18  # the search's, the help's and the version's titles

    def queue_list_rect(self, W, H, more) -> QRectF:
        """The queue's list in its card (more: the room of the line under it)."""
        return QRectF(12, self.QUEUE_TOP - 2, W - 24 + 12, H - self.QUEUE_TOP + 2 - 8 - more)

    def queue_row_rects(self, W, title_h, sub_h) -> dict:
        """The texts and the remove button of a queue row W wide."""
        return {
            "title": QRectF(94, 6, W - 94 - 122, title_h),
            "sub": QRectF(94, 27, W - 94 - 122, sub_h),
            "length": QRectF(W - 34 - 100, 2, 100, 48),
            "remove": QRectF(W - 24 - 14, 26 - 14, 28, 28),
        }

    TIME_HOVER_SHIFT = 20  # the time moves left on a hovered row (room for the remove button)
    REMOVE_ON_HOVER = False  # the remove button shows only on a hovered row
    REMOVE_COLOR: str | None = (
        None  # the remove button's color while the pointer is off it (None: MUTED)
    )
    SPINS = False  # its art turns while music plays (a record, a tape's reels): redrawn smoothly

    QUEUE_BAR_ALWAYS = False  # the queue's bar shows also without the pointer over it

    def queue_row(self, p, w, h, number, hover, picture, title_end=0.0, time_x=0.0) -> None:
        """A queue row's number (or the grip on hover) and cover (title_end: where the title's
        text ends, time_x: where the length's widget starts, both in the row)."""
        if hover:
            self.row_highlight(p, 0, 0, w, self.QUEUE_ROW - 2)
            icon(p, "drag", 16, 26, 14, self.MUTED)
        else:
            self.row_index(p, 4, 2, number - 1)
        self.thumb(p, picture, 40, 6, 40, number - 1)

    def row_time(self, p, w, h, s, hover) -> None:
        """A queue row's length in its widget (w, h)."""
        font, color = self.font_for("rowTime")
        text(p, 0, 0, s, font, color, w - (self.TIME_HOVER_SHIFT if hover else 0), "r", h=h)

    def list_scrollbar(self, p, x, top, bottom, f0, f1) -> None:
        self.scrollbar(p, x, top, bottom, f0, f1)

    def add_places(self, W) -> dict:
        """The search card: its title, the field and the row of the box and two buttons."""
        bw = (W - 64) / 3
        return {
            "title": (24, 18),
            "field": QRectF(22, 60, W - 44, 44),
            "row_y": 118,
            "row_h": 40,
            "left": 22,
            "right": W - 22,
            "widths": [bw + 22, bw - 6, bw - 14],
        }

    # the help card: the first step's top, the steps' spacing, a step's height; the cookies' width
    STEPS_TOP, STEP_SPACING, STEP_H = 56, 23, 22
    COOKIES_W = 184
    COOKIES_H = 38
    DOTS = "  ·  "  # between the artist and who added it, under the big title
    MARGIN_RIGHT = 24  # the page's right margin without a scroll bar (room for the cards' shadow)
    MARGIN_SCROLL = 12  # the page's right margin beside the scroll bar
    SCROLL_INSET = 0  # how far the page's scroll bar stands from the window's right edge

    def step_row(self, p, w, h, n, s) -> None:
        """A step of the help (n: its number, None for a note under the steps)."""
        if n is None:
            font, color = self.font_for("note")
            text(p, 0, 0, s, font, color, w, h=h)
            return
        self.num_badge(p, 0, (h - 20) / 2, n)
        font, color = self.font_for("step")
        text(p, 28, 0, s, font, color, w - 28, h=h)

    # the version card: the badge's top, the lines' tops, the button's distance from the bottom
    VERSION_PLACES: ClassVar[dict[str, float]] = {
        "badge": 58,
        "line": 98,
        "sub": 121,
        "button": 60,
        "check_w": 218,
        "button_h": 38,
    }

    # a library row: (x, y, size) of the cover, (x, y) of the title and the line under it,
    # the middle of the buttons
    # a library row: the cover (x, y, size), the title and the line under it (x, y), and
    # the buttons (middle y, right edge of the last one's middle)
    LIB_ROW_PLACES: ClassVar[LibRow] = LibRow(
        thumb=(0, 4, 40),
        title=(54, 4),
        sub=(54, 25),
        button_y=24,
        button_right=24,
    )

    def save_button(self, w) -> QRectF:
        return QRectF(w - 24 - 214, 16, 214, 36)

    def shuffle_center(self, w, save_w) -> tuple[float, float, float]:
        return w - 24 - save_w - 28, 34, 36

    QUEUE_TOP = 66
    QUEUE_CLIP_TOP = 62
    QUEUE_CLIP_BOTTOM = 8
    LIB_TOP = 58
    LIB_CLIP_TOP = 54
    LIB_CLIP_BOTTOM = 6

    def queue_row_places(self, w):
        """Places in a queue row of width w (the row starts at the card's x+12, y-2)."""
        # mock: x, y are the card's; the row is (x+12, ry-2, w-24, 52)
        return {
            "index": (4, 2, 26, 48),
            "grip": (16, 26),
            "thumb": (40, 6, 40),
            "title": (94, 6),
            "sub": (94, 27),
            "time_right": (w + 24 - 106 - 12, 2),  # right edge of the time from the row's left
            "time_right_hover": (w + 24 - 126 - 12, 2),
            "remove": (w + 24 - 36 - 12, 26),
        }

    # one column (compact): where the parts go in the panel under the status
    COMPACT_HERO = 414
    COMPACT_HERO_TRACK = 446

    VOLUME_LABEL_DX = 152  # the volume's percent: from the speaker's middle
    # one column: (speaker, slider's left, slider's width, percent) from the middle
    COMPACT_VOLUME = (-116, -96, 170, 86)
    QUEUE_EMPTY_H = 160  # an empty queue's card in one column
    COMPACT_ROLES: ClassVar[dict[str, str]] = {}  # a text's role in one column, where it differs

    def compact_places(self, W, track) -> dict:

        if track:
            return {"title": 236, "sub": 276, "seek": 314, "controls": 376, "volume": 428}
        return {"title": 236, "sub": 280, "controls": 342, "volume": 400}

    def footer_places(self):
        return 24, 26  # left margin, spacing between links


class PaintState:
    """What the art draws from: the track's progress and cover."""

    def __init__(self) -> None:
        self.progress = 0.0
        self.playing = False
        self.cover: QPixmap | None = None
        self.title = ""
        self.artist = ""
        self.by = ""
        self.length = ""
        self.angle = 0.0
