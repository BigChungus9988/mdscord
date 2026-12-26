"""«Пластинка»: a record shop on paper: a record slides out of its sleeve, a tonearm on it."""

from __future__ import annotations

import math
from typing import ClassVar

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QConicalGradient,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

from ...core.i18n import t
from .base import Hero, LibRow, Look, StatusPlaces
from .kit import C, F, cached, draw_img, icon, noise_tile, rr, shadow, text, tw

SER = "Vollkorn"
DISP = "Noto Serif Display"
SANS = "IBM Plex Sans"
MONO = "IBM Plex Mono"
PAPER = "#efe6d6"
CARD = "#fbf6ec"
INK = "#1d1b18"
MUTED = "#6f675b"
DIM = "#9a9183"
RED = "#e0452b"
MUST = "#e8aa2f"
TEAL = "#2e6f69"
CREAM = "#f6eedf"
ON_RED = "#fff7ea"
CATALOG = "MB · 0211"


def S(px: float, weight: int = 500) -> QFont:
    return F(SANS, px, weight)


def M(px: float, weight: int = 600, spacing: float = 0.0) -> QFont:
    return F(MONO, px, weight, spacing=spacing)


def D(px: float, spacing: float = 0.0) -> QFont:
    return F(DISP, px, 900, True, spacing=spacing)


# ----- the art -----


def _disc(p: QPainter, cx: float, cy: float, R: float) -> None:
    """A black record (its shadow, grooves and sheen), without the label."""
    shadow(p, rr(cx - R, cy - R, 2 * R, 2 * R, R), C("#000000", 0.45), 14, 6, 8)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C("#121212"))
    p.drawEllipse(QPointF(cx, cy), R, R)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(int(R * 0.42), int(R * 0.97), 3):
        p.setPen(QPen(C("#2a2a2a" if i % 2 else "#1a1a1a"), 1))
        p.drawEllipse(QPointF(cx, cy), i, i)
    for i in (int(R * 0.6), int(R * 0.78)):
        p.setPen(QPen(C("#050505"), 2.2))
        p.drawEllipse(QPointF(cx, cy), i, i)
    g = QConicalGradient(QPointF(cx, cy), 53)
    for at, a in (
        (0, 0.0),
        (0.06, 0.20),
        (0.12, 0.0),
        (0.5, 0.0),
        (0.56, 0.16),
        (0.62, 0.0),
        (1, 0.0),
    ):
        g.setColorAt(at, C("#ffffff", a))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawEllipse(QPointF(cx, cy), R * 0.98, R * 0.98)


def record(p: QPainter, cx: float, cy: float, R: float, label, angle: float = 0.0) -> None:
    """A vinyl record with a picture (the cover) printed on its label, turned by angle."""
    m = 48
    ratio = p.device().devicePixelRatioF() if p.device() is not None else 1.0
    disc = cached(
        ("vinyl", "disc", round(R, 1)),
        2 * R + 2 * m,
        2 * R + 2 * m,
        lambda q: _disc(q, R + m, R + m, R),
        ratio,
    )
    p.drawPixmap(QPointF(cx - R - m, cy - R - m), disc)
    lr = R * 0.36
    p.save()
    path = QPainterPath()
    path.addEllipse(QPointF(cx, cy), lr, lr)
    p.setClipPath(
        path, Qt.ClipOperation.IntersectClip if p.hasClipping() else Qt.ClipOperation.ReplaceClip
    )
    p.translate(cx, cy)
    p.rotate(angle)
    draw_img(p, label, -lr, -lr, 2 * lr, 2 * lr)
    p.restore()
    p.setPen(QPen(C("#000000", 0.4), 1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(cx, cy), lr, lr)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(PAPER))
    p.drawEllipse(QPointF(cx, cy), 5, 5)
    p.setPen(QPen(C("#555555"), 1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(cx, cy), 5, 5)


def swung(px: float, py: float, tip: QPointF, toward: QPointF) -> tuple[QPointF, QPointF, float]:
    """The mockup's arm from the pivot to tip, turned whole about the pivot to point toward a spot.

    The arm keeps its length and its bend (so its dark side stays as narrow as in the mockup);
    gives its tip, its elbow and the degrees it turned (for the head).
    """
    a0 = math.atan2(tip.y() - py, tip.x() - px)
    turn = math.atan2(toward.y() - py, toward.x() - px) - a0
    cos, sin = math.cos(turn), math.sin(turn)

    def turned(q: QPointF) -> QPointF:
        dx, dy = q.x() - px, q.y() - py
        return QPointF(px + dx * cos - dy * sin, py + dx * sin + dy * cos)

    return turned(tip), turned(_elbow(px, py, tip.y())), math.degrees(turn)


def _elbow(px: float, py: float, tip_y: float) -> QPointF:
    return QPointF(px - 10, py + (tip_y - py) * 0.62)


def tonearm(
    p: QPainter,
    px: float,
    py: float,
    tip_x: float,
    tip_y: float,
    elbow: QPointF | None = None,
    turn: float = 0.0,
) -> None:
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(INK))
    p.drawEllipse(QPointF(px + 3, py + 3), 17, 17)
    g = QRadialGradient(QPointF(px - 4, py - 4), 20)
    g.setColorAt(0, C("#f4f1ea"))
    g.setColorAt(1, C("#a9a294"))
    p.setPen(QPen(C(INK), 1.6))
    p.setBrush(g)
    p.drawEllipse(QPointF(px, py), 16, 16)
    p.setBrush(C(INK))
    p.drawEllipse(QPointF(px, py), 5, 5)
    if elbow is None:
        elbow = _elbow(px, py, tip_y)
    pen = QPen(C(INK), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)  # the path keeps the dot's ink fill: the arm's dark side, as in the mockup
    path = QPainterPath()

    path.moveTo(px, py)
    path.lineTo(elbow)
    r = math.radians(turn)  # the arm meets the head where the mockup's does, turned with it
    path.lineTo(
        QPointF(
            tip_x + 14 * math.cos(r) + 8 * math.sin(r), tip_y + 14 * math.sin(r) - 8 * math.cos(r)
        )
    )

    p.drawPath(path)
    pen.setColor(C("#d9d3c6"))
    pen.setWidth(4)
    p.setPen(pen)
    p.drawPath(path)
    p.translate(tip_x, tip_y)
    p.rotate(-38 + turn)
    p.setPen(QPen(C(INK), 1.6))
    p.setBrush(C(RED))
    p.drawRoundedRect(QRectF(-8, -10, 26, 16), 3, 3)
    p.restore()


def blank_label(size: int = 320) -> QImage:
    """The label of a record with nothing on it: the shop's own."""
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(C(RED))
    q = QPainter(img)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    q.setPen(QPen(C(CREAM, 0.8), size * 0.012))
    q.setBrush(Qt.BrushStyle.NoBrush)
    q.drawEllipse(QPointF(size / 2, size / 2), size * 0.42, size * 0.42)
    text(q, 0, size * 0.2, "MUSIC BOT", F(SER, size * 0.085, 800), CREAM, size, "c")
    text(q, 0, size * 0.66, t("SIDE A"), M(size * 0.07, 700, 2), CREAM, size, "c")
    q.end()
    return img


_BLANK_LABELS: dict[str, QImage] = {}


def _blank_label() -> QImage:
    key = t("SIDE A")
    if key not in _BLANK_LABELS:
        _BLANK_LABELS[key] = blank_label()
    return _BLANK_LABELS[key]


def sleeve(p: QPainter, x: float, y: float, s: float, img) -> None:
    """The record's sleeve: the cover, or a plain shop sleeve with nothing in it."""
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(INK))
    p.drawRect(QRectF(x + 6, y + 6, s, s))
    if img is not None and not img.isNull():
        draw_img(p, img, x, y, s, s)
    else:
        k = s / 196
        p.setBrush(C(CREAM))
        p.drawRect(QRectF(x, y, s, s))
        p.save()
        p.setClipRect(
            QRectF(x, y, s, s),
            Qt.ClipOperation.IntersectClip if p.hasClipping() else Qt.ClipOperation.ReplaceClip,
        )
        for n, col in enumerate((MUST, RED, TEAL)):
            p.setBrush(C(col, 0.85))
            p.drawRect(QRectF(x, y + (34 + n * 26) * k, s, 18 * k))
        p.restore()
        text(p, x, y + s - 64 * k, t("Empty"), D(30 * k), INK, s, "c")
        text(p, x, y + s - 26 * k, CATALOG, M(10.5 * k, 700, 1.4), MUTED, s, "c")
    p.setPen(QPen(C(INK), 1.6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRect(QRectF(x, y, s, s))


def stamp(p: QPainter, cx: float, cy: float) -> None:
    """The shop's round stamp: «side A» and the catalog number."""
    p.save()
    p.translate(cx, cy)
    p.rotate(-12)
    p.setPen(QPen(C(RED), 2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(0, 0), 58, 58)
    p.drawEllipse(QPointF(0, 0), 50, 50)
    text(p, -58, -24, t("SIDE"), M(11, 700, 2), RED, 116, "c")
    text(p, -58, -12, "A", D(34), RED, 116, "c")
    text(p, -58, 20, CATALOG, M(10, 700, 1), RED, 116, "c")
    p.restore()


def side(number: int) -> str:
    """A queue row's place on the record: A1..A4, then B1..B4, and so on."""
    n = max(0, number - 1)
    return f"{'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[(n // 4) % 26]}{n % 4 + 1}"


class Vinyl(Look):
    name = "vinyl"
    BG = PAPER
    CARD = CARD
    INK = INK
    MUTED = MUTED
    DIM = DIM
    ACC = RED
    ACC2 = TEAL
    ACC3 = MUST
    ON_ACC = ON_RED
    FIELD = "#ffffff"
    FOOT_TEXT = CREAM
    HEAD = SER
    BODY = SANS
    MONO = MONO
    TAG = "RECORDS · DISCORD"
    PLACEHOLDER = DIM

    # the cards draw a hard shadow 5 px right and down: in the right margin and under the card
    MARGIN_RIGHT = 30
    SCROLL_W = 12  # drawn 8 wide at its left
    SCROLL_INSET = 3  # the mockup's bar stands 7 px from the window's edge

    COLUMN_GAP = 18
    RIGHT_SHARE = 432 / 1128
    STATUS_H = 88
    STATUS_H_COMPACT = 100
    STATUS_BUTTON = (208, 186)
    HERO_H = 270
    WIDE_COLUMNS_MIN = 376
    QUEUE_ROW = 54
    LIB_ROW = 52
    ADD_H = 172
    BOTTOM_H = 222
    QUEUE_TOP = 70
    LIB_TOP = 60
    COUNT_GAP = 14
    CHIP_GAP = 16
    CHIP_DY = -4
    CHIP_H = 26
    EYEBROW_H = 20
    TITLE_DX = 8
    TAB_H = 24
    TAB_GAP = 4
    TAB_PAD = -2
    TAB_Y = -16
    TAB_BOX_H = 54
    CLEAR_DX = -6
    LANG_W, LANG_H, LANG_STEP, LANG_Y, LANG_RIGHT = 40, 28, 42, 26, 148
    SEEK_KNOB = 16
    VOLUME_KNOB = 13
    VOLUME_W = 118
    VOLUME_LABEL_DX = 150
    TRANSPORT = ((20, 40), (84, 56), (148, 40))
    TRANSPORT_COMPACT = ((-70, 40), (0, 56), (70, 40))
    COMPACT_VOLUME = (-116, -96, 170, 86)
    COMPACT_HERO = 408
    COMPACT_HERO_TRACK = 452
    QUEUE_EMPTY_H = 162
    CARD_TITLE_Y = 16
    STEPS_TOP, STEP_SPACING, STEP_H = 54, 22, 22
    COOKIES_W = 180
    COOKIES_H = 36
    VERSION_PLACES: ClassVar[dict[str, float]] = {
        "badge": 56,
        "line": 98,
        "sub": 121,
        "button": 62,
        "check_w": 214,
        "button_h": 36,
    }
    LIB_ROW_PLACES = LibRow(
        thumb=(0, 4, 40),
        title=(54, 3),
        sub=(54, 25),
        button_y=24,
        button_right=24,
    )
    DOTS = "  —  "
    IDLE_PX = 30

    TIME_HOVER_SHIFT = 32
    REMOVE_ON_HOVER = True
    REMOVE_COLOR = INK
    SPINS = True

    SLIDER_DISABLED_OPACITY = 1.0  # the mockup: the volume stays as it is while nothing plays
    STOP_KIND = "ink"
    COMPACT_ROLES: ClassVar[dict[str, str]] = {"detail": "detailCompact"}

    _compact = False  # the hero is drawn in one column (set as the hero is painted)

    def eyebrow_text(self) -> str:
        return f"{t('Now playing').upper()} · 33⅓"

    # ----- fonts -----

    def hf(self, px, w=800):
        return F(SER, px, 800)

    def bf(self, px: float, w: int = 500) -> QFont:
        return S(px, min(int(w), 600))

    def mf(self, px: float, w: int = 600) -> QFont:
        return M(px, 700 if w >= 700 else 600)

    def title_font(self, size: float = 56) -> QFont:
        return D(size, -1 if size > 40 else -0.5)

    def font_for(self, role):
        found = {
            "status": (F(SER, 22, 800), INK),
            "detail": (S(14), MUTED),
            "detailCompact": (S(13.5), MUTED),
            "host": (S(13), MUTED),
            "cardTitle": (F(SER, 21, 800), INK),
            "count": (M(12), MUTED),
            "sub": (S(17), MUTED),
            "time": (M(13), INK),
            "volume": (M(13, 700), INK),
            "rowTitle": (S(15, 600), INK),
            "rowSub": (S(13, 400), MUTED),
            "rowTime": (M(13.5), INK),
            "step": (S(14.5), INK),
            "note": (S(13.5, 400), MUTED),
            "verLine": (S(14.5), INK),
            "verSub": (S(13.5, 400), MUTED),
            "empty": (S(14.5, 600), INK),
            "emptySub": (S(13, 400), MUTED),
            "idleSub": (S(14.5), MUTED),
            "link": (S(13.5, 600), MUTED),
            "clear": (S(13.5), RED),
            "footName": (D(17), CREAM),
            "footLink": (S(14), C(CREAM, 0.75).name(C(CREAM).NameFormat.HexArgb)),
            "result": (S(13.5), MUTED),
            "appName": (F(SER, 22, 800), INK),
            "tagline": (M(10.5, 600, 1.4), MUTED),
        }
        return found.get(role) or super().font_for(role)

    def footer_name_font(self) -> QFont:
        return D(17)

    # ----- the window -----

    def bg(self, p, W, H) -> None:
        p.fillRect(QRectF(0, 0, W, H), C(PAPER))
        for seed, dark, a in ((11, False, 0.05), (12, True, 0.06)):
            tile = noise_tile(160, 160, a, seed, dark)
            for x in range(0, int(W), 160):
                for y in range(0, int(H), 160):
                    p.drawImage(x, y, tile)

    def header(self, p, W, name, tagline) -> None:
        self.logo(p, 46, 40)
        text(p, 80, 16, name, F(SER, 22, 800), INK)
        text(p, 81, 46, tagline, M(10.5, 600, 1.4), MUTED)

    def logo(self, p, cx, cy) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(RED))
        p.drawEllipse(QPointF(cx, cy), 22, 22)
        p.setPen(QPen(C(CREAM, 0.7), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), 16, 16)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(INK))
        p.drawEllipse(QPointF(cx, cy), 3.5, 3.5)

    def lang(self, p, x, y, code, active, hover=False) -> None:
        if active:
            p.setPen(QPen(C(INK), 1.4))
            p.setBrush(C(INK))
            p.drawRoundedRect(QRectF(x + 0.7, y + 0.7, 38.6, 26.6), 13.3, 13.3)
        color = CREAM if active else (INK if hover else MUTED)
        text(p, x, y, code, M(12, 700), color, 40, "c", h=28)

    def footer_bg(self, p, W, H) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(INK))
        p.drawRect(QRectF(0, H - self.FOOT_H, W, self.FOOT_H))

    def scrollbar(self, p, x, top, bottom, f0, f1) -> None:
        h = bottom - top
        p.setPen(QPen(C(INK), 1.2))
        p.setBrush(C(CREAM))
        x = 1.0  # at the widget's left, as in the mockup
        p.drawRoundedRect(QRectF(x, top, 8, h), 4, 4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(INK))
        p.drawRoundedRect(
            QRectF(x + 2, top + 2 + (h - 4) * f0, 4, max(10.0, (h - 4) * (f1 - f0))), 2, 2
        )

    # ----- cards -----

    @staticmethod
    def _body(x, y, w, h, kind) -> tuple[float, float, float, float, float]:
        """The card's paper in its widget (the rest is room for its shadow, or the tabs)."""
        if kind == "status":
            return x, y, w, h - 4, 12
        if kind == "hero":
            return x, y + 2, w, h - 4, 14
        if kind == "lib":
            return x, y + 20, w, h - 25, 12
        return x, y, w, h - 5, 12

    def card_shadow(self, p, x, y, w, h, kind="") -> None:
        bx, by, bw, bh, r = self._body(x, y, w, h, kind)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(INK))
        p.drawPath(rr(bx + 5, by + 5, bw, bh, r))

    def card_body(self, p, x, y, w, h, kind="") -> None:
        bx, by, bw, bh, r = self._body(x, y, w, h, kind)
        p.setPen(QPen(C(INK), 1.6))
        p.setBrush(C(CARD))
        p.drawPath(rr(bx + 0.8, by + 0.8, bw - 1.6, bh - 1.6, r))

    # ----- buttons -----

    KINDS: ClassVar[dict[str, tuple[str, str]]] = {
        "accent": (RED, ON_RED),
        "ink": (INK, CREAM),
        "plain": (CARD, INK),
        "soft": (MUST, INK),
    }

    def button(self, p, x, y, w, h, label, kind="plain", ic=None, fs=14, hover=False) -> None:
        fill, col = self.KINDS.get(kind, self.KINDS["plain"])
        body = C(fill).lighter(106) if hover and kind in ("plain", "soft", "accent") else C(fill)
        if hover and kind == "ink":
            body = C("#33302b")
        p.setPen(QPen(C(INK), 1.6))
        p.setBrush(body)
        p.drawPath(rr(x + 0.8, y + 0.8, w - 1.6, h - 1.6, h / 2))
        self.label(p, x, y, w, h, label, col, ic, fs, font=S(fs, 600))

    def button_shadow(self, p, x, y, w, h, kind) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(INK))
        p.drawPath(rr(x + 3, y + 3, w, h, h / 2))

    def round_btn(self, p, cx, cy, d, ic, kind="plain", hover=False) -> None:
        if kind == "bare":
            icon(p, ic, cx, cy, 16 if self._compact else 18, INK)
            return
        fill, col = (RED, ON_RED) if kind == "accent" else (CARD, INK)
        p.setPen(QPen(C(INK), 1.6))
        p.setBrush(C(fill).lighter(106) if hover else C(fill))
        p.drawEllipse(QPointF(cx, cy), d / 2 - 0.8, d / 2 - 0.8)
        icon(p, ic, cx + (2 if ic == "play" else 0), cy, d * 0.4, col)

    def round_shadow(self, p, cx, cy, d, kind) -> None:
        if kind == "bare":
            return
        off = 4 if kind == "accent" else 3
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(INK))
        p.drawEllipse(QPointF(cx + off, cy + off), d / 2, d / 2)

    def slider(self, p, x, y, w, frac, knob=16, big=True) -> None:
        p.setPen(QPen(C(INK), 1.6))
        p.drawLine(QPointF(x, y), QPointF(x + w, y))
        fw = w * frac
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(RED))
        p.drawRoundedRect(QRectF(x, y - 3, fw, 6), 3, 3)
        if big:
            p.setPen(QPen(C(INK, 0.5), 1))
            for i in range(21):
                tx = x + w * i / 20
                p.drawLine(QPointF(tx, y + 7), QPointF(tx, y + (12 if i % 5 == 0 else 9)))
        if knob:
            p.setPen(QPen(C(INK), 1.6))
            p.setBrush(C(CARD))
            p.drawEllipse(QPointF(x + fw, y), knob / 2, knob / 2)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(RED))
            p.drawEllipse(QPointF(x + fw, y), knob / 5, knob / 5)

    def dot(self, p, cx, cy, on, color=None) -> None:
        p.setPen(QPen(C(INK), 1.6))
        p.setBrush(C(color) if color else C(TEAL if on else CARD))
        p.drawEllipse(QPointF(cx, cy), 8, 8)

    def thumb(self, p, img, x, y, s, i=0) -> None:
        if img is None or img.isNull():
            self.thumb_blank(p, x, y, s, i)
        else:
            draw_img(p, img, x, y, s, s)
        p.setPen(QPen(C(INK), 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(x, y, s, s))

    def thumb_blank(self, p, x, y, s, i=0) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(CREAM))
        p.drawRect(QRectF(x, y, s, s))
        p.setBrush(C((MUST, RED, TEAL)[i % 3], 0.85))
        p.drawRect(QRectF(x, y + s * 0.3, s, s * 0.12))
        icon(p, "note", x + s / 2, y + s * 0.66, s * 0.32, MUTED)

    # ----- small parts -----

    def card_title(self, p, x, y, s) -> float:
        return text(p, x, y, s, F(SER, 21, 800), INK)

    def count_tag(self, p, x, y, s) -> float:
        return text(p, x, y + 5, s.upper(), M(12), MUTED)

    def count_width(self, s) -> float:
        return tw(s.upper(), M(12)) + 4 if s else 0

    def field(self, p, x, y, w, h, placeholder=None) -> None:
        p.setPen(QPen(C(INK), 1.6))
        p.setBrush(C("#ffffff"))
        p.drawPath(rr(x + 0.8, y + 0.8, w - 1.6, h - 1.6, 8))
        icon(p, "search", x + 22, y + h / 2, 16, MUTED)

    def field_font(self) -> QFont:
        return S(14.5, 400)

    def combo(self, p, x, y, w, h, label) -> None:
        p.setPen(QPen(C(INK), 1.6))
        p.setBrush(C(CREAM))
        p.drawPath(rr(x + 0.8, y + 0.8, w - 1.6, h - 1.6, h / 2 - 1))
        icon(p, "volume", x + 20, y + h / 2, 14, INK)
        text(p, x + 34, y, label, S(14, 600), INK, w - 34 - 30, h=h)
        icon(p, "chev", x + w - 15.6, y + h / 2, 12, INK)

    def chip(self, p, x, y, label) -> float:
        w = self.chip_width(label)
        p.setPen(QPen(C(INK), 1.4))
        p.setBrush(C(MUST))
        p.drawPath(rr(x + 0.7, y + 0.7, w - 1.4, 24.6, 12.3))
        icon(p, "volume", x + 17, y + 13, 13, INK)
        text(p, x + 30, y, label, S(13, 600), INK, h=26)
        return w

    def chip_width(self, label) -> float:
        return 96 + tw(label, S(13, 600)) - tw("Музыка", S(13, 600))

    def eyebrow(self, p, x, y, s) -> float:
        return text(p, x, y, s, M(12, 600, 1.6), RED)

    def eyebrow_width(self, s) -> float:
        return tw(s, M(12, 600, 1.6))

    # ----- the queue -----

    def queue_title_y(self) -> float:
        return 16

    def save_button(self, w) -> QRectF:
        return QRectF(w - 30 - 214, 16, 214, 34)

    def shuffle_center(self, w, save_w):
        return w - 30 - save_w - 30, 33, 34

    def queue_list_rect(self, W, H, more) -> QRectF:
        # the rows run from the card's x+12 to 12 before its right edge
        # (the list keeps 12 for its bar)
        return QRectF(12, self.QUEUE_TOP - 2, W - 12, H - self.QUEUE_TOP + 2 - 10 - more)

    def queue_row_rects(self, W, title_h, sub_h) -> dict:
        return {
            "title": QRectF(104, 5, W - 104 - 122, title_h),
            "sub": QRectF(104, 27, W - 104 - 122, sub_h),
            "length": QRectF(W - 112, 2, 80, 50),
            "remove": QRectF(W - 40 - 14, 26 - 14, 28, 28),
        }

    def queue_row(self, p, w, h, number, hover, picture, title_end=0.0, time_x=0.0) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        if hover:
            p.setBrush(C(MUST, 0.28))
            p.drawRect(QRectF(2, 0, w - 20, 52))
            icon(p, "drag", w - 62, 26, 14, MUTED)
        text(p, 10, 2, side(number), M(14, 700), RED, h=48)
        self.thumb(p, picture, 50, 6, 40, number - 1)
        if title_end and time_x:
            end = time_x + (0 if hover else self.TIME_HOVER_SHIFT) - 6
            if end > title_end + 20:
                p.setPen(QPen(C(INK, 0.45), 1.2, Qt.PenStyle.DotLine))
                p.drawLine(QPointF(title_end + 10, 20), QPointF(end, 20))

    def row_time(self, p, w, h, s, hover) -> None:
        text(p, 0 if hover else self.TIME_HOVER_SHIFT, 3, s, M(13.5), INK, 48)

    def queue_card(self, p, w, h, empty) -> None:
        p.setPen(QPen(C(INK), 1.6))
        y = 58 if empty else 62
        p.drawLine(QPointF(20, y), QPointF(w - 26, y))
        if empty:
            self.queue_empty(p, 0, 0, w, h)

    def queue_empty(self, p, x, y, w, h) -> None:
        for k in range(2):
            yy = y + 70 + k * 26
            text(p, x + 22, yy, side(k + 1), M(13, 700), C(RED, 0.45), h=22)
            p.setPen(QPen(C(INK, 0.25), 1.2, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(x + 60, yy + 14), QPointF(x + w - 70, yy + 14))
            text(p, x + w - 66, yy, "–:––", M(13), C(INK, 0.35), h=22)
        text(p, x + 24, y + 118, t("The queue is empty."), S(14.5, 600), INK, w - 48)
        text(
            p,
            x + 24,
            y + 136,
            t("Add a link or a song name, and it will play after this one."),
            S(13, 400),
            MUTED,
            w - 48,
        )

    # ----- the search, the library, the help, the version -----

    def add_places(self, W) -> dict:
        bw = (W - 70) / 3
        return {
            "title": (24, 16),
            "field": QRectF(20, 58, W - 44.4, 45.6),
            "row_y": 116,
            "row_h": 40,
            "left": 20,
            "right": W - 20,
            "widths": [bw + 27.6, bw - 8, bw - 12],
        }

    def tab(self, p, x, y, w, h, label, active) -> None:
        p.setPen(QPen(C(INK), 1.6))
        p.setBrush(C(CARD if active else "#e6dccb"))
        path = QPainterPath()
        path.moveTo(x, y + 22)
        path.lineTo(x + 6, y + 0.8)
        path.lineTo(x + w - 6, y + 0.8)
        path.lineTo(x + w, y + 22)
        p.drawPath(path)
        if active:
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(x + 1, y + 18, w - 2, 6))
        text(p, x, y + 1, label, S(13.5, 600), INK if active else MUTED, w, "c", h=22)

    def tab_width(self, label) -> float:
        return tw(label, S(13.5, 600)) + 30

    def num_badge(self, p, x, y, n) -> None:
        text(p, x, y, str(n), D(20), RED, 20, "l", h=24)

    def step_row(self, p, w, h, n, s) -> None:
        if n is None:
            text(p, 0, 0, s, S(13.5, 400), MUTED, w)
            return
        text(p, 0, -2, str(n), D(20), RED, 24, h=24)
        text(p, 24, 0, s, S(14.5), INK, w - 24)

    def version_text(self, number: str) -> str:
        return f"№ {number}"

    def ver_badge(self, p, x, y, version) -> None:
        p.setPen(QPen(C(INK), 1.4))
        p.setBrush(C(MUST))
        p.drawRect(QRectF(x + 0.7, y + 0.7, 102.6, 28.6))
        text(p, x, y, version, M(13, 700), INK, 104, "c", h=30)

    def ver_badge_size(self):
        return 104, 30

    # ----- places -----

    def status_places(self, w: float, h: float, button_w: float) -> StatusPlaces:
        cy = (h - 4) / 2
        return 30, 52, cy - 26, cy + 4, QRectF(w - 22 - button_w, cy - 20, button_w, 40)

    def hero_text_x(self, w, h) -> float:
        return 28 + (h - 4 - 56) * 1.62

    def hero_right_width(self, w, h) -> float:
        return 236

    def hero_places(self, x, y, w, h) -> Hero:
        hy, hh = y + 2, h - 4
        tx = x + self.hero_text_x(w, h)
        right = x + w - (self.hero_right_width(w, h) if self.hero_right_shown(w, h) else 28)
        ey = hy + 32
        seek = hy + hh - 96
        return Hero(
            tx=tx,
            right=right,
            eyebrow_y=ey,
            title_y=ey + 22,
            title_px=56,
            sub_y=ey + 96,
            seek_y=seek,
            times_y=seek + 14,
            controls_y=hy + hh - 40,
            volume_x=right - 190,
        )

    def compact_places(self, W, track) -> dict:
        if track:
            return {"title": 232, "sub": 276, "seek": 316, "controls": 378, "volume": 432}
        return {"title": 232, "sub": 278, "controls": 338, "volume": 392}

    # ----- titles -----

    def draw_title(self, p, x, y, s, size, avail, color=None) -> None:
        text(p, x - 5, y, s, self.title_font(size), color or INK, avail + 3)

    def idle_title(self, p, x, y, w, s) -> None:
        text(p, x, y, s, self.title_font(30), INK, w, "c")

    # ----- art -----

    @staticmethod
    def _cover(state):
        return (
            state.cover
            if state.title and state.cover is not None and not state.cover.isNull()
            else None
        )

    def hero_left(self, p, x, y, w, h, img, state) -> float:
        self._compact = False
        hy, hh = y + 2, h - 4
        cs = hh - 56
        sx, sy = x + 28, hy + 28
        cover = self._cover(state)
        record(p, sx + cs * 0.98, sy + cs / 2, cs * 0.47, cover or _blank_label(), 18 + state.angle)
        px, py = sx + cs * 1.42, sy + 10
        if state.title:
            tonearm(p, px, py, sx + cs * 1.16, sy + cs * 0.62)
        else:  # the playing arm turned off the record, to rest beside it
            tip, elbow, turn = swung(
                px, py, QPointF(sx + cs * 1.16, sy + cs * 0.62), QPointF(px + cs * 0.1, py + cs)
            )
            tonearm(p, px, py, tip.x(), tip.y(), elbow, turn)
        sleeve(p, sx, sy, cs, cover)
        return x + self.hero_text_x(w, h)

    def hero_right(self, p, x, y, w, h, state) -> float:
        hy, hh = y + 2, h - 4
        p.save()
        p.setClipPath(rr(x + 2, hy + 2, w - 4, hh - 4, 12), Qt.ClipOperation.IntersectClip)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(MUST, 0.22))
        p.drawRect(QRectF(x + w - 210, hy, 64, hh))
        p.setBrush(C(RED, 0.16))
        p.drawRect(QRectF(x + w - 146, hy, 64, hh))
        p.setBrush(C(TEAL, 0.14))
        p.drawRect(QRectF(x + w - 82, hy, 82, hh))
        p.restore()
        stamp(p, x + w - 110, hy + hh / 2)
        return self.hero_right_width(w, h)

    def compact_art(self, p, W, y0, y1, img, state) -> None:
        self._compact = True
        cs = 196
        sx, sy = W / 2 - 226, y0 + 6
        cover = self._cover(state)
        record(
            p,
            sx + cs * 0.98 + 28,
            sy + cs / 2,
            cs * 0.47,
            cover or _blank_label(),
            state.angle if state.title else 0.0,
        )
        px, py = sx + 366, sy + 14
        if (
            state.title
        ):  # the resting arm turned onto the record, where the playing one sits in the mockup
            tip, elbow, turn = swung(
                px,
                py,
                QPointF(sx + 354, sy + cs * 0.74),
                QPointF(sx + cs * 1.16 + 28, sy + cs * 0.62),
            )
            tonearm(p, px, py, tip.x(), tip.y(), elbow, turn)
        else:
            tonearm(p, px, py, sx + 354, sy + cs * 0.74)

        sleeve(p, sx, sy, cs, cover)
