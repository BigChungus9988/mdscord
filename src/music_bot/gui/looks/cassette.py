"""«Кассета»: a mixtape — pastel plastic, a handwritten label, deck keys and turning reels."""

from __future__ import annotations

from typing import ClassVar

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QRadialGradient

from ...core.i18n import t
from .base import Look
from .kit import C, F, btext, draw_img, icon, rr, shadow, text, tw

HAND = "Steve"
MINT = "#93d8c4"
LILAC = "#b7aaf0"
PEACH = "#f8b49b"
BUTTER = "#f5c84c"
CORAL = "#f0765a"
CORAL_D = "#cf5a40"


def lighter(c, f=115) -> QColor:
    return QColor(c).lighter(f)


def darker(c, f=120) -> QColor:
    return QColor(c).darker(f)


def reel(p, cx, cy, r, angle, tape_r, col="#fffdf8") -> None:
    """A cassette hub: tape wound to tape_r, then the white toothed hub."""
    if tape_r > r:
        g = QRadialGradient(QPointF(cx, cy), tape_r)
        g.setColorAt(0, C("#5b3a2a"))
        g.setColorAt(0.9, C("#3d261b"))
        g.setColorAt(1, C("#2b1a12"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(cx, cy), tape_r, tape_r)
        p.setPen(QPen(C("#ffffff", 0.07), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for k in range(int(r) + 3, int(tape_r), 3):
            p.drawEllipse(QPointF(cx, cy), k, k)
    p.setPen(QPen(C("#2a2640", 0.35), 1))
    p.setBrush(C(col))
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.save()
    p.translate(cx, cy)
    p.rotate(angle)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C("#2a2640"))
    p.drawEllipse(QPointF(0, 0), r * 0.42, r * 0.42)
    p.setBrush(C(col))
    for k in range(6):
        p.save()
        p.rotate(k * 60)
        p.drawRoundedRect(QRectF(-r * 0.09, -r * 0.46, r * 0.18, r * 0.2), 1, 1)
        p.restore()
    p.restore()


def cassette(p, x, y, CW, body=MINT, label_fn=None, progress=0.4, angle=0.0, shade=True) -> float:
    """A compact cassette, CW wide (height 0.635*CW).

    label_fn(p, lx, ly, lw, lh, s) draws the label.
    """
    CH = CW * 0.635
    s = CW / 372
    if shade:
        shadow(p, rr(x, y, CW, CH, 14 * s), C("#2a2640", 0.28), 12 * s, 0, 8 * s)
    g = QLinearGradient(0, y, 0, y + CH)
    g.setColorAt(0, lighter(body, 108))
    g.setColorAt(1, darker(body, 108))
    p.setPen(QPen(C("#2a2640", 0.55), 1.6 * s))
    p.setBrush(g)
    p.drawPath(rr(x, y, CW, CH, 14 * s))
    p.setPen(QPen(darker(body, 118), 1.2 * s))
    for k in range(5):
        yy = y + CH - 14 * s - k * 4 * s
        p.drawLine(QPointF(x + 18 * s, yy), QPointF(x + 52 * s, yy))
        p.drawLine(QPointF(x + CW - 52 * s, yy), QPointF(x + CW - 18 * s, yy))
    for sx_, sy_ in (
        (10, 10),
        (CW / s - 10, 10),
        (10, CH / s - 10),
        (CW / s - 10, CH / s - 10),
        (CW / s / 2, CH / s - 10),
    ):
        cx, cy = x + sx_ * s, y + sy_ * s
        p.setPen(QPen(C("#2a2640", 0.4), 1))
        p.setBrush(C("#d9d4e4"))
        p.drawEllipse(QPointF(cx, cy), 4.2 * s, 4.2 * s)
        p.setPen(QPen(C("#2a2640", 0.5), 1))
        p.drawLine(QPointF(cx - 2.5 * s, cy), QPointF(cx + 2.5 * s, cy))
    lx, ly, lw, lh = x + 16 * s, y + 14 * s, CW - 32 * s, 150 * s
    p.setPen(QPen(C("#2a2640", 0.25), 1))
    p.setBrush(C("#fffaf0"))
    p.drawPath(rr(lx, ly, lw, lh, 8 * s))
    p.save()
    p.setClipPath(rr(lx, ly, lw, lh, 8 * s))
    p.fillRect(QRectF(lx, ly + lh - 64 * s, lw, 22 * s), C(CORAL))
    p.fillRect(QRectF(lx, ly + lh - 42 * s, lw, 42 * s), C(BUTTER))
    p.restore()
    wx, wy, ww, wh = x + CW / 2 - 104 * s, ly + lh - 58 * s, 208 * s, 48 * s
    win = rr(wx, wy, ww, wh, wh / 2)
    p.setPen(QPen(C("#2a2640", 0.6), 1.4 * s))
    p.setBrush(C("#3b3550"))
    p.drawPath(win)
    p.save()
    p.setClipPath(win)
    lr = 14 * s
    left_tape = (16 + 30 * (1 - progress)) * s
    right_tape = (16 + 30 * progress) * s
    reel(p, wx + 38 * s, wy + wh / 2, lr, angle, left_tape)
    reel(p, wx + ww - 38 * s, wy + wh / 2, lr, angle + 23, right_tape)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C("#ffffff", 0.08))
    p.drawRect(QRectF(wx, wy, ww, wh * 0.38))
    p.restore()
    p.setPen(QPen(C("#ffffff", 0.35), 1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(rr(wx + 2, wy + 2, ww - 4, wh - 4, wh / 2 - 2))
    path = QPainterPath()
    bx = x + CW / 2
    path.moveTo(bx - 120 * s, y + CH)
    path.lineTo(bx - 100 * s, y + CH - 40 * s)
    path.lineTo(bx + 100 * s, y + CH - 40 * s)
    path.lineTo(bx + 120 * s, y + CH)
    path.closeSubpath()
    p.setPen(QPen(C("#2a2640", 0.45), 1.2 * s))
    p.setBrush(darker(body, 112))
    p.drawPath(path)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C("#2a2640", 0.75))
    for dx in (-64, 64):
        p.drawEllipse(QPointF(bx + dx * s, y + CH - 18 * s), 7 * s, 7 * s)
    for dx in (-24, 0, 24):
        p.drawRoundedRect(QRectF(bx + dx * s - 5 * s, y + CH - 26 * s, 10 * s, 12 * s), 2, 2)
    if label_fn:
        label_fn(p, lx, ly, lw, lh, s)
    return CH


# the spines of the tapes beside the playing one (top to bottom): their colors and labels
_SPINES = {
    LILAC: "night tape",
    CORAL: "for Petya",
    MINT: "road trip",
    BUTTER: "winter mix",
    PEACH: "side B",
}


class Cassette(Look):
    name = "cassette"
    BG = "#f2eadf"
    CARD = "#fffdf8"
    INK = "#2a2640"
    MUTED = "#6c6680"
    REMOVE_COLOR = "#2a2640"  # the queue row's cross is ink in the mockup
    SPINS = True

    DIM = "#a59fb4"
    ACC = CORAL
    ACC2 = "#2f9a80"
    ACC3 = BUTTER
    ON_ACC = "#fffdf8"
    HEAD = "Montserrat Alternates"
    BODY = "Manrope"
    MONO = "JetBrains Mono"
    TAG = "mixtape · discord"
    FOOT_TEXT = "#fffdf8"
    COUNT_GAP = 12
    LANG_H = 30
    TAB_H = 29
    TAB_GAP = 0
    TAB_PAD = 4
    TAB_Y = 3
    TAB_BOX_H = 34
    CLEAR_DX = -6

    def eyebrow_text(self) -> str:
        return t("NOW PLAYING · SIDE A")

    def font_for(self, role):
        if role == "cardTitle":
            return self.hf(19, 800), self.INK
        if role == "clear":
            return self.bf(13.5, 600), CORAL
        return super().font_for(role)

    def bg(self, p, W, H) -> None:
        p.fillRect(QRectF(0, 0, W, H), C(self.BG))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C("#2a2640", 0.045))
        for yy in range(10, int(H), 22):
            for xx in range(10 + (11 if (yy // 22) % 2 else 0), int(W), 22):
                p.drawEllipse(QPointF(xx, yy), 1.3, 1.3)

    def card_shadow(self, p, x, y, w, h, kind="") -> None:
        shadow(p, rr(x, y, w, h, 20), C("#2a2640", 0.10), 10, 0, 5)

    def card_body(self, p, x, y, w, h, kind="") -> None:
        p.setPen(QPen(C(self.INK, 0.08), 1))
        p.setBrush(C(self.CARD))
        p.drawPath(rr(x + 0.5, y + 0.5, w - 1, h - 1, 20))

    def key(self, p, x, y, w, h, fill, edge, hover=False) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(edge))
        p.drawPath(rr(x, y + 3, w, h, min(12, h / 2)))
        g = QLinearGradient(0, y, 0, y + h)
        g.setColorAt(0, lighter(fill, 112 if hover else 106))
        g.setColorAt(1, lighter(fill, 104) if hover else C(fill))
        p.setPen(QPen(C(self.INK, 0.14), 1))
        p.setBrush(g)
        p.drawPath(rr(x, y, w, h, min(12, h / 2)))

    KEYS: ClassVar[dict[str, tuple[str, str, str]]] = {
        "accent": (CORAL, CORAL_D, "#fffdf8"),
        "soft": (BUTTER, "#d9a92c", "#2a2640"),
        "plain": ("#ffffff", "#d8d1e2", "#2a2640"),
    }

    def button(self, p, x, y, w, h, label, kind="plain", ic=None, fs=14, hover=False) -> None:
        fill, edge, col = self.KEYS.get(kind, self.KEYS["plain"])
        self.key(p, x, y, w, h - 3, fill, edge, hover)
        self.label(p, x, y, w, h - 3, label, col, ic, fs)

    def round_btn(self, p, cx, cy, d, ic, kind="plain", hover=False) -> None:
        if kind == "bare":
            icon(p, ic, cx, cy, 18, self.INK)
            return
        fill, edge, col = self.KEYS["accent" if kind == "accent" else "plain"]
        w = d * 1.14
        h = d * 0.86
        self.key(p, cx - w / 2, cy - h / 2 - 2, w, h, fill, edge, hover)
        icon(p, ic, cx + (2 if ic == "play" else 0), cy - 1, d * 0.38, col)

    def round_extent(self, d):
        return d * 1.14 + 2, d * 0.86 + 10

    def slider(self, p, x, y, w, frac, knob=16, big=True) -> None:
        th = 8 if big else 6
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.INK, 0.1))
        p.drawRoundedRect(QRectF(x, y - th / 2, w, th), th / 2, th / 2)
        g = QLinearGradient(x, 0, x + max(1, w * frac), 0)
        g.setColorAt(0, C(BUTTER))
        g.setColorAt(1, C(CORAL))
        p.setBrush(g)
        p.drawRoundedRect(QRectF(x, y - th / 2, w * frac, th), th / 2, th / 2)
        p.setPen(QPen(C(CORAL), 2.5))
        p.setBrush(C("#ffffff"))
        p.drawEllipse(QPointF(x + w * frac, y), knob / 2, knob / 2)

    def dot(self, p, cx, cy, on, color=None) -> None:
        if color:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(color, 0.2))
            p.drawEllipse(QPointF(cx, cy), 12, 12)
            p.setBrush(C(color))
            p.drawEllipse(QPointF(cx, cy), 6.5, 6.5)
        elif on:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(self.ACC2, 0.2))
            p.drawEllipse(QPointF(cx, cy), 12, 12)
            p.setBrush(C(self.ACC2))
            p.drawEllipse(QPointF(cx, cy), 6.5, 6.5)
        else:
            p.setPen(QPen(C(self.DIM), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(cx, cy), 6, 6)

    def thumb(self, p, img, x, y, s, i=0) -> None:
        if img is None or img.isNull():
            self.thumb_blank(p, x, y, s, i)
        else:
            draw_img(p, img, x, y, s, s, 8)
        p.setPen(QPen(C(self.INK, 0.12), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(rr(x, y, s, s, 8))

    def thumb_blank(self, p, x, y, s, i=0) -> None:
        cols = (MINT, LILAC, PEACH, BUTTER)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(cols[i % 4], 0.6))
        p.drawPath(rr(x, y, s, s, 8))
        icon(p, "note", x + s / 2, y + s / 2, s * 0.42, C(self.INK, 0.5))

    def count_tag(self, p, x, y, s) -> float:
        ew = self.count_width(s)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(MINT, 0.45))
        p.drawPath(rr(x, y + 3, ew, 22, 11))
        text(p, x, y + 3, s, self.mf(12, 600), "#22735f", ew, "c", h=22)
        return ew

    def count_width(self, s) -> float:
        return tw(s, self.mf(12, 600)) + 18 if s else 0

    def chip(self, p, x, y, label) -> float:
        w = self.chip_width(label)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(MINT, 0.5))
        p.drawPath(rr(x, y, w, 26, 13))
        icon(p, "volume", x + 17, y + 13, 13, "#22735f")
        text(p, x + 30, y, label, self.bf(13, 700), "#22735f", h=26)
        return w

    def chip_width(self, label) -> float:
        return 98 + tw(label, self.bf(13, 700)) - tw("Музыка", self.bf(13, 700))

    def eyebrow(self, p, x, y, s) -> float:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(CORAL))
        p.drawEllipse(QPointF(x + 5, y + 9), 5, 5)
        return 16 + text(p, x + 16, y, s, self.mf(12, 700), CORAL)

    def eyebrow_width(self, s) -> float:
        return 16 + tw(s, self.mf(12, 700))

    def row_index(self, p, x, y, i, h=48) -> None:
        btext(p, x + 4, y + 32, str(i + 1), F(HAND, 22), C(self.INK, 0.45), 22, "c")

    def row_highlight(self, p, x, y, w, h) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(BUTTER, 0.32))
        p.drawPath(rr(x, y, w, h, 12))

    def tab_strip(self, p, x, y, w, widths) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.INK, 0.06))
        p.drawPath(rr(x, y, sum(widths) + 8, 34, 17))

    def tab(self, p, x, y, w, h, label, active) -> None:
        f = self.bf(13.5, 700)
        if active:
            self.key(p, x, y, w, h - 3, "#ffffff", "#d8d1e2")
        text(p, x, y, label, f, self.INK if active else self.MUTED, w, "c", h=h - 3)

    def tab_width(self, label) -> float:
        return tw(label, self.bf(13.5, 700)) + 30

    def num_badge(self, p, x, y, n) -> None:
        cols = (CORAL, BUTTER, MINT)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(cols[(n - 1) % 3]))
        p.drawPath(rr(x, y, 20, 20, 6))
        text(p, x, y, str(n), self.mf(12, 800), self.INK, 20, "c", h=20)

    def version_text(self, number: str) -> str:
        return f"v {number}"

    def ver_badge(self, p, x, y, version) -> None:
        p.setPen(QPen(C(self.INK, 0.3), 1))
        p.setBrush(C(LILAC))
        p.drawPath(rr(x + 0.5, y + 0.5, 150, 30, 6))
        p.setBrush(C("#fffaf0"))
        p.drawRect(QRectF(x + 26, y + 6, 98, 18))
        btext(p, x + 26, y + 20, version, F(HAND, 17), self.INK, 98, "c")

    def ver_badge_size(self):
        return 152, 32

    def logo(self, p, cx, cy) -> None:
        cassette(p, cx - 24, cy - 15, 48, CORAL, None, 0.5, 0, False)

    def lang(self, p, x, y, code, active, hover=False) -> None:
        if active:
            self.key(p, x, y, 40, 26, "#ffffff", "#d8d1e2")
        color = self.INK if active or hover else self.MUTED
        text(p, x, y, code, self.mf(12, 700), color, 40, "c", h=26)

    def footer_bg(self, p, W, H) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C(self.INK))
        p.drawRect(QRectF(0, H - 46, W, 46))
        for k, col in enumerate((CORAL, BUTTER, MINT, LILAC)):
            p.fillRect(QRectF(k * W / 4, H - 46, W / 4, 3), C(col))

    def scroll_colors(self):
        return C(self.INK, 0.07), C(LILAC)

    def title_font(self, size=56):
        return self.hf(size, 800)

    # ----- art -----

    def _track_label(self, state):
        def label(p, lx, ly, lw, lh, s):
            draw_img(
                p, state.cover, lx + 12 * s, ly + 12 * s, 62 * s, 62 * s, 6
            ) if state.cover is not None and not state.cover.isNull() else self.thumb_blank(
                p, lx + 12 * s, ly + 12 * s, 62 * s
            )
            btext(p, lx + 88 * s, ly + 44 * s, state.title, F(HAND, 30 * s), self.INK, lw - 110 * s)
            line = " · ".join(
                part
                for part in (
                    state.artist,
                    t("90 min"),
                    f"{t('for')} {state.by}" if state.by else "",
                )
                if part
            )
            text(
                p,
                lx + 90 * s,
                ly + 56 * s,
                line,
                self.mf(11 * s, 600),
                C(self.INK, 0.55),
                lw - 100 * s,
            )
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(CORAL))
            p.drawEllipse(QPointF(lx + lw - 20 * s, ly + 20 * s), 13 * s, 13 * s)
            text(
                p,
                lx + lw - 33 * s,
                ly + 7 * s,
                "A",
                self.hf(15 * s, 800),
                "#fffdf8",
                26 * s,
                "c",
                h=26 * s,
            )

        return label

    def _blank_label(self):
        def label(p, lx, ly, lw, lh, s):
            p.setPen(QPen(C(self.INK, 0.18), 1))
            for k in range(2):
                p.drawLine(
                    QPointF(lx + 16, ly + 40 + k * 24), QPointF(lx + lw - 50, ly + 40 + k * 24)
                )
            btext(p, lx + 18, ly + 36, t("an empty tape…"), F(HAND, 24), C(self.INK, 0.8))
            btext(
                p, lx + 20, ly + 60, t("shall we record something?"), F(HAND, 18), C(self.INK, 0.5)
            )
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(C(self.INK, 0.15))
            p.drawEllipse(QPointF(lx + lw - 20, ly + 20), 12, 12)
            text(p, lx + lw - 32, ly + 8, "A", self.hf(13, 800), C(self.INK, 0.5), 24, "c", h=24)

        return label

    def hero_text_x(self, w, h) -> float:
        return 26 + 372 + 36

    def hero_left(self, p, x, y, w, h, img, state) -> float:
        CW = 372
        cx0, cy0 = x + 26, y + 16
        if state.title:
            cassette(p, cx0, cy0, CW, MINT, self._track_label(state), state.progress, state.angle)
        else:
            cassette(p, cx0, cy0, CW, MINT, self._blank_label(), 0.0, 0)
        return cx0 + CW + 36

    def hero_right_width(self, w, h) -> float:
        return 214

    def hero_right(self, p, x, y, w, h, state) -> float:
        rx = x + w - 196
        ry = y + 30
        for k, col in enumerate(_SPINES):
            off = (8, -4, 12, 0, 6)[k]
            yy = ry + k * 42
            if yy + 34 > y + h - 8:
                break
            p.setPen(QPen(C(self.INK, 0.35), 1))
            p.setBrush(C(col))
            p.drawPath(rr(rx + off, yy, 166, 34, 5))
            p.setBrush(C("#fffaf0"))
            p.drawRect(QRectF(rx + off + 22, yy + 6, 122, 22))
            btext(p, rx + off + 22, yy + 22, t(_SPINES[col]), F(HAND, 17), self.INK, 122, "c")
        return 214

    def compact_art(self, p, W, y0, y1, img, state) -> None:
        CW = 330
        x = (W - CW) / 2
        if state.title:
            cassette(p, x, y0 + 8, CW, MINT, self._track_label(state), state.progress, state.angle)
            return
        cassette(p, x, y0 + 8, CW, LILAC, self._blank_label(), 0.0, 0)
        p.save()
        p.translate(x + CW - 6, y0 + 178)
        p.rotate(-28)
        p.setPen(QPen(C(self.INK, 0.5), 1))
        p.setBrush(C(BUTTER))
        p.drawRect(QRectF(0, -6, 96, 12))
        p.setBrush(C(PEACH))
        p.drawRect(QRectF(96, -6, 14, 12))
        path = QPainterPath()
        path.moveTo(0, -6)
        path.lineTo(-18, 0)
        path.lineTo(0, 6)
        path.closeSubpath()
        p.setBrush(C("#f3d9b3"))
        p.drawPath(path)
        p.setBrush(C(self.INK))
        path = QPainterPath()
        path.moveTo(-12, -2)
        path.lineTo(-18, 0)
        path.lineTo(-12, 2)
        path.closeSubpath()
        p.drawPath(path)
        p.restore()

    def queue_empty(self, p, x, y, w, h) -> None:
        text(p, x + 24, y + 60, t("The queue is empty."), self.bf(15, 700), self.INK, w - 160)
        text(
            p,
            x + 24,
            y + 84,
            t("Add a link or a song name, and it will play after this one."),
            self.bf(13, 500),
            self.MUTED,
            w - 48,
        )
        p.setPen(QPen(C(self.INK, 0.22), 1.2, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(x + 56, y + 134), QPointF(x + w - 90, y + 134))
        btext(p, x + 26, y + 134, "1.", F(HAND, 20), C(self.INK, 0.35))
        btext(p, x + 62, y + 130, t("the next song goes here"), F(HAND, 18), C(self.INK, 0.35))
        text(p, x + w - 80, y + 118, "–:––", self.mf(13, 600), C(self.INK, 0.3), 56, "r", h=22)
        cassette(p, x + w - 112, y + 20, 86, PEACH, None, 0.0, 0, False)

    def listen_deco(self, p, x, y, w, h) -> None:
        p.save()
        p.setClipRect(QRectF(x, y, w, h))
        cassette(p, x + w - 190, y + h - 118, 150, PEACH, None, 0.7, 40)
        cassette(p, x + w - 150, y + h - 76, 122, LILAC, None, 0.2, 10)
        p.restore()
