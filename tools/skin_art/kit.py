"""A tiny 2D mockup kit on Pillow: draws at 4x and saves at 2x for smooth edges."""

from __future__ import annotations

import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

S = 4  # working pixels per logical pixel
OUT = 2  # saved pixels per logical pixel
FONT_DIR = "/usr/share/fonts/opentype/inter/"
WEIGHTS = {
    300: "Light",
    400: "Regular",
    500: "Medium",
    600: "SemiBold",
    700: "Bold",
    800: "ExtraBold",
    900: "Black",
}
_fonts: dict[tuple[float, int, bool], ImageFont.FreeTypeFont] = {}


def font(size: float, weight: int = 400, display: bool = False) -> ImageFont.FreeTypeFont:
    key = (size, weight, display)
    if key not in _fonts and display == "mono":
        name = "DejaVuSansMono-Bold.ttf" if weight >= 600 else "DejaVuSansMono.ttf"
        _fonts[key] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, round(size * S))
    if key not in _fonts and display == "jp":
        _fonts[key] = ImageFont.truetype("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", round(size * S))
    if key not in _fonts and display == "italic":
        _fonts[key] = ImageFont.truetype(FONT_DIR + "InterDisplay-" + WEIGHTS[weight] + "Italic.otf", round(size * S))
    if key not in _fonts:
        fam = "InterDisplay-" if display else "Inter-"
        _fonts[key] = ImageFont.truetype(FONT_DIR + fam + WEIGHTS[weight] + ".otf", round(size * S))
    return _fonts[key]


def rgba(color, alpha: float | None = None) -> tuple[int, int, int, int]:
    if isinstance(color, tuple):
        c = color if len(color) == 4 else (*color, 255)
    else:
        h = color.lstrip("#")
        if len(h) == 6:
            c = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)
        else:
            c = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))
    if alpha is not None:
        c = (c[0], c[1], c[2], round(255 * alpha))
    return c


def mix(a, b, share: float):
    a, b = rgba(a), rgba(b)
    return tuple(round(a[i] * share + b[i] * (1 - share)) for i in range(4))


class Canvas:
    def __init__(self, w: int, h: int, bg="#000000"):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * S, h * S), rgba(bg))

    # ----- helpers -----
    def _layer(self, x, y, w, h, pad=0):
        x0, y0 = math.floor((x - pad) * S), math.floor((y - pad) * S)
        x1, y1 = math.ceil((x + w + pad) * S), math.ceil((y + h + pad) * S)
        layer = Image.new("RGBA", (max(1, x1 - x0), max(1, y1 - y0)), (0, 0, 0, 0))
        return layer, x0, y0

    def _paste(self, layer, x0, y0):
        # clip to the canvas
        W, H = self.im.size
        if x0 >= W or y0 >= H or x0 + layer.width <= 0 or y0 + layer.height <= 0:
            return
        cx0, cy0 = max(0, -x0), max(0, -y0)
        cx1, cy1 = min(layer.width, W - x0), min(layer.height, H - y0)
        part = layer.crop((cx0, cy0, cx1, cy1))
        self.im.alpha_composite(part, dest=(x0 + cx0, y0 + cy0))

    def mask(self, w, h, r):
        m = Image.new("L", (round(w * S), round(h * S)), 0)
        ImageDraw.Draw(m).rounded_rectangle(
            (0, 0, m.width - 1, m.height - 1), radius=round(r * S), fill=255
        )
        return m

    # ----- shapes -----
    def rect(self, x, y, w, h, r=0, fill=None, outline=None, width=1.0):
        layer, x0, y0 = self._layer(x, y, w, h, pad=1)
        d = ImageDraw.Draw(layer)
        box = (x * S - x0, y * S - y0, (x + w) * S - x0 - 1, (y + h) * S - y0 - 1)
        if fill is not None:
            d.rounded_rectangle(box, radius=round(r * S), fill=rgba(fill))
        if outline is not None:
            d.rounded_rectangle(
                box, radius=round(r * S), outline=rgba(outline), width=max(1, round(width * S))
            )
        self._paste(layer, x0, y0)

    def gradient(self, x, y, w, h, r, stops, angle=90.0, radial=False, center=(0.5, 0.5)):
        """stops: list of (pos 0..1, color). angle 90 = top to bottom, 0 = left to right."""
        W, H = round(w * S), round(h * S)
        small_w, small_h = max(2, W // 8), max(2, H // 8)
        g = Image.new("RGBA", (small_w, small_h))
        px = g.load()
        cols = [(p, rgba(c)) for p, c in stops]
        a = math.radians(angle)
        dx, dy = math.cos(a), math.sin(a)
        for j in range(small_h):
            for i in range(small_w):
                u, v = i / (small_w - 1), j / (small_h - 1)
                if radial:
                    t = math.hypot((u - center[0]) * w / max(w, h), (v - center[1]) * h / max(w, h))
                    t = min(1.0, t * 2)
                else:
                    t = ((u - 0.5) * dx * w + (v - 0.5) * dy * h) / (abs(dx) * w + abs(dy) * h) + 0.5
                t = max(0.0, min(1.0, t))
                for k in range(len(cols) - 1):
                    p0, c0 = cols[k]
                    p1, c1 = cols[k + 1]
                    if t <= p1 or k == len(cols) - 2:
                        f = 0 if p1 == p0 else max(0.0, min(1.0, (t - p0) / (p1 - p0)))
                        px[i, j] = tuple(round(c0[q] * (1 - f) + c1[q] * f) for q in range(4))
                        break
        g = g.resize((W, H), Image.BICUBIC)
        if r:
            g.putalpha(ImageChops.multiply(g.getchannel("A"), self.mask(w, h, r)))
        self._paste(g, round(x * S), round(y * S))

    def shadow(self, x, y, w, h, r, blur=18, color="#000000", alpha=0.35, dy=6, spread=0):
        pad = blur * 2 + abs(dy) + spread
        layer, x0, y0 = self._layer(x, y, w, h, pad=pad)
        d = ImageDraw.Draw(layer)
        box = (
            (x - spread) * S - x0,
            (y - spread + dy) * S - y0,
            (x + w + spread) * S - x0,
            (y + h + spread + dy) * S - y0,
        )
        d.rounded_rectangle(box, radius=round((r + spread) * S), fill=rgba(color, alpha))
        small = layer.resize((max(1, layer.width // 4), max(1, layer.height // 4)), Image.BILINEAR)
        small = small.filter(ImageFilter.GaussianBlur(blur * S / 4 / 2))
        layer = small.resize(layer.size, Image.BICUBIC)
        self._paste(layer, x0, y0)

    def glow(self, cx, cy, radius, color, alpha=0.5):
        layer, x0, y0 = self._layer(cx - radius, cy - radius, radius * 2, radius * 2)
        small = Image.new("RGBA", (max(2, layer.width // 8), max(2, layer.height // 8)), (0, 0, 0, 0))
        d = ImageDraw.Draw(small)
        q = small.width / 4
        d.ellipse((q, q, small.width - q, small.height - q), fill=rgba(color, alpha))
        small = small.filter(ImageFilter.GaussianBlur(small.width / 7))
        self._paste(small.resize(layer.size, Image.BICUBIC), x0, y0)

    def circle(self, cx, cy, r, fill=None, outline=None, width=1.0):
        layer, x0, y0 = self._layer(cx - r, cy - r, 2 * r, 2 * r, pad=1)
        d = ImageDraw.Draw(layer)
        box = ((cx - r) * S - x0, (cy - r) * S - y0, (cx + r) * S - x0, (cy + r) * S - y0)
        if fill is not None:
            d.ellipse(box, fill=rgba(fill))
        if outline is not None:
            d.ellipse(box, outline=rgba(outline), width=max(1, round(width * S)))
        self._paste(layer, x0, y0)

    def arc(self, cx, cy, r, start, end, color, width=2.0):
        layer, x0, y0 = self._layer(cx - r, cy - r, 2 * r, 2 * r, pad=2)
        d = ImageDraw.Draw(layer)
        box = ((cx - r) * S - x0, (cy - r) * S - y0, (cx + r) * S - x0, (cy + r) * S - y0)
        d.arc(box, start, end, fill=rgba(color), width=max(1, round(width * S)))
        self._paste(layer, x0, y0)

    def line(self, pts, color, width=1.5, round_caps=True):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        layer, x0, y0 = self._layer(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), pad=width + 2)
        d = ImageDraw.Draw(layer)
        sp = [(px * S - x0, py * S - y0) for px, py in pts]
        wpx = max(1, round(width * S))
        d.line(sp, fill=rgba(color), width=wpx, joint="curve")
        if round_caps:
            for px, py in (sp[0], sp[-1]):
                d.ellipse((px - wpx / 2, py - wpx / 2, px + wpx / 2, py + wpx / 2), fill=rgba(color))
        self._paste(layer, x0, y0)

    def poly(self, pts, fill):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        layer, x0, y0 = self._layer(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), pad=2)
        ImageDraw.Draw(layer).polygon([(px * S - x0, py * S - y0) for px, py in pts], fill=rgba(fill))
        self._paste(layer, x0, y0)

    def image(self, img: Image.Image, x, y, w, h, r=0, alpha=1.0):
        W, H = round(w * S), round(h * S)
        # cover-crop
        ratio = max(W / img.width, H / img.height)
        im = img.convert("RGBA").resize(
            (math.ceil(img.width * ratio), math.ceil(img.height * ratio)), Image.LANCZOS
        )
        left, top = (im.width - W) // 2, (im.height - H) // 2
        im = im.crop((left, top, left + W, top + H))
        a = im.getchannel("A")
        if r:
            a = ImageChops.multiply(a, self.mask(w, h, r))
        if alpha < 1:
            a = a.point(lambda v: round(v * alpha))
        im.putalpha(a)
        self._paste(im, round(x * S), round(y * S))

    def blurred_backdrop(self, img, x, y, w, h, r=0, blur=60, darken=0.55, tint=None, alpha=1.0):
        small = img.convert("RGB").resize((64, 64), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10))
        big = small.resize((round(w), round(h)), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur / 4))
        big = Image.blend(big, Image.new("RGB", big.size, (0, 0, 0)), darken)
        if tint is not None:
            big = Image.blend(big, Image.new("RGB", big.size, rgba(tint)[:3]), 0.25)
        self.image(big, x, y, w, h, r, alpha)

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, width=1.0):
        layer, x0, y0 = self._layer(cx - rx, cy - ry, 2 * rx, 2 * ry, pad=2)
        d = ImageDraw.Draw(layer)
        box = ((cx - rx) * S - x0, (cy - ry) * S - y0, (cx + rx) * S - x0, (cy + ry) * S - y0)
        if fill is not None:
            d.ellipse(box, fill=rgba(fill))
        if outline is not None:
            d.ellipse(box, outline=rgba(outline), width=max(1, round(width * S)))
        self._paste(layer, x0, y0)

    def text_fx(self, x, y, s, size, weight=800, display=True, anchor="ls", fill=None, stops=None,
                angle=90, stroke=0, stroke_color="#ffffff", glow=None, glow_r=10, glow_a=0.8):
        """Text with gradient fill, outline and outer glow."""
        f = font(size, weight, display)
        sw = round(stroke * S)
        width = f.getlength(s) / S
        pad = size + glow_r * 2 + stroke + 4
        layer, x0, y0 = self._layer(x - width - pad, y - size * 1.4 - pad, 2 * width + 2 * pad, size * 2.4 + 2 * pad)
        pos = (x * S - x0, y * S - y0)
        mask = Image.new("L", layer.size, 0)
        ImageDraw.Draw(mask).text(pos, s, font=f, fill=255, anchor=anchor)
        if sw:
            outer = Image.new("L", layer.size, 0)
            ImageDraw.Draw(outer).text(pos, s, font=f, fill=255, anchor=anchor, stroke_width=sw, stroke_fill=255)
        else:
            outer = mask
        if glow:
            g = Image.new("RGBA", layer.size, rgba(glow))
            ga = outer.filter(ImageFilter.GaussianBlur(glow_r * S / 2)).point(lambda v: min(255, round(v * glow_a * 1.6)))
            g.putalpha(ga)
            layer.alpha_composite(g)
        if sw:
            st = Image.new("RGBA", layer.size, rgba(stroke_color))
            st.putalpha(outer)
            layer.alpha_composite(st)
        bb = mask.getbbox()
        if bb:
            if stops:
                gw, gh = bb[2] - bb[0], bb[3] - bb[1]
                tmp = Canvas.__new__(Canvas)
                tmp.im = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
                tmp.w, tmp.h = gw / S, gh / S
                tmp.gradient(0, 0, gw / S, gh / S, 0, stops, angle=angle)
                fillim = Image.new("RGBA", layer.size, (0, 0, 0, 0))
                fillim.paste(tmp.im, (bb[0], bb[1]))
            else:
                fillim = Image.new("RGBA", layer.size, rgba(fill or "#ffffff"))
            fillim.putalpha(ImageChops.multiply(fillim.getchannel("A"), mask))
            layer.alpha_composite(fillim)
        self._paste(layer, x0, y0)
        return width

    # ----- text -----
    def measure(self, s, size, weight=400, display=False):
        f = font(size, weight, display)
        return f.getlength(s) / S

    def text(
        self,
        x,
        y,
        s,
        size=13,
        weight=400,
        color="#ffffff",
        anchor="ls",
        max_w=None,
        display=False,
        tracking=0.0,
    ):
        """anchor like Pillow: l/m/r + a/m/s/d. y with 's' = baseline."""
        f = font(size, weight, display)
        if max_w is not None and f.getlength(s) / S > max_w:
            while s and f.getlength(s + "…") / S > max_w:
                s = s[:-1]
            s = s.rstrip() + "…"
        width = f.getlength(s) / S + tracking * max(0, len(s) - 1)
        pad = size * 1.2
        layer, x0, y0 = self._layer(x - width - pad, y - size * 1.6, 2 * width + 2 * pad, size * 3.2)
        d = ImageDraw.Draw(layer)
        if tracking:
            # draw char by char
            h_anchor = anchor[0]
            sx = x - (width if h_anchor == "r" else width / 2 if h_anchor == "m" else 0)
            for ch in s:
                d.text((sx * S - x0, y * S - y0), ch, font=f, fill=rgba(color), anchor="l" + anchor[1])
                sx += f.getlength(ch) / S + tracking
        else:
            d.text((x * S - x0, y * S - y0), s, font=f, fill=rgba(color), anchor=anchor)
        self._paste(layer, x0, y0)
        return width

    def para(self, x, y, s, size, weight, color, max_w, line_h=None):
        """Wraps words; y is the first baseline. Returns the next baseline."""
        f = font(size, weight)
        line_h = line_h or size * 1.45
        words = s.split()
        cur = ""
        for w in words:
            test = (cur + " " + w).strip()
            if f.getlength(test) / S > max_w and cur:
                self.text(x, y, cur, size, weight, color)
                y += line_h
                cur = w
            else:
                cur = test
        if cur:
            self.text(x, y, cur, size, weight, color)
            y += line_h
        return y

    JP_CHARS = set("♡☆★✧･・ミュージックボット♪ヽノ゜ω^≧▽≦｡♥‿すごいニャ")

    def mtext(self, x, y, s, size=13, weight=400, color="#ffffff", anchor="ls"):
        """Mixed text: symbols the main font lacks go to the Japanese font."""
        runs = []
        for ch in s:
            jp = ch in self.JP_CHARS
            if runs and runs[-1][0] == jp:
                runs[-1][1] += ch
            else:
                runs.append([jp, ch])
        widths = [font(size, weight if not jp else 400, "jp" if jp else False).getlength(t) / S for jp, t in runs]
        total = sum(widths)
        sx = x - (total if anchor[0] == "r" else total / 2 if anchor[0] == "m" else 0)
        for (jp, t), w in zip(runs, widths):
            self.text(sx, y, t, size, weight if not jp else 400, color, anchor="l" + anchor[1], display="jp" if jp else False)
            sx += w
        return total

    def save(self, path):
        out = self.im.resize((self.w * OUT, self.h * OUT), Image.LANCZOS).convert("RGB")
        out.save(path, optimize=True)


# ---------------------------------------------------------------- icons
def icon(c: Canvas, name: str, cx: float, cy: float, size: float, color, width: float | None = None):
    s = size / 2
    w = width or max(1.4, size / 11)
    if name == "play":
        c.poly([(cx - s * 0.55, cy - s * 0.8), (cx + s * 0.85, cy), (cx - s * 0.55, cy + s * 0.8)], color)
    elif name == "pause":
        bw = s * 0.42
        c.rect(cx - s * 0.62, cy - s * 0.75, bw, s * 1.5, bw * 0.3, fill=color)
        c.rect(cx + s * 0.2, cy - s * 0.75, bw, s * 1.5, bw * 0.3, fill=color)
    elif name in ("next", "prev"):
        k = 1 if name == "next" else -1
        c.poly(
            [(cx - k * s * 0.7, cy - s * 0.7), (cx + k * s * 0.45, cy), (cx - k * s * 0.7, cy + s * 0.7)],
            color,
        )
        bx = cx + k * s * 0.5 - (s * 0.24 if k == 1 else 0)
        c.rect(bx, cy - s * 0.7, s * 0.24, s * 1.4, s * 0.08, fill=color)
    elif name == "volume":
        c.poly(
            [
                (cx - s * 0.9, cy - s * 0.3),
                (cx - s * 0.45, cy - s * 0.3),
                (cx + s * 0.05, cy - s * 0.8),
                (cx + s * 0.05, cy + s * 0.8),
                (cx - s * 0.45, cy + s * 0.3),
                (cx - s * 0.9, cy + s * 0.3),
            ],
            color,
        )
        c.arc(cx + s * 0.1, cy, s * 0.45, -45, 45, color, w)
        c.arc(cx + s * 0.1, cy, s * 0.85, -45, 45, color, w)
    elif name == "search":
        c.circle(cx - s * 0.15, cy - s * 0.15, s * 0.58, outline=color, width=w)
        c.line([(cx + s * 0.3, cy + s * 0.3), (cx + s * 0.8, cy + s * 0.8)], color, w)
    elif name == "plus":
        c.line([(cx - s * 0.7, cy), (cx + s * 0.7, cy)], color, w)
        c.line([(cx, cy - s * 0.7), (cx, cy + s * 0.7)], color, w)
    elif name == "close":
        c.line([(cx - s * 0.55, cy - s * 0.55), (cx + s * 0.55, cy + s * 0.55)], color, w)
        c.line([(cx - s * 0.55, cy + s * 0.55), (cx + s * 0.55, cy - s * 0.55)], color, w)
    elif name == "grip":
        for i in (-1, 1):
            for j in (-1, 0, 1):
                c.circle(cx + i * s * 0.28, cy + j * s * 0.5, s * 0.13, fill=color)
    elif name == "home":  # bot / power
        c.arc(cx, cy + s * 0.1, s * 0.72, -60, 240, color, w)
        c.line([(cx, cy - s * 0.85), (cx, cy - s * 0.05)], color, w)
    elif name == "gear":
        for k in range(8):
            a = k * math.pi / 4
            c.line(
                [(cx + math.cos(a) * s * 0.55, cy + math.sin(a) * s * 0.55), (cx + math.cos(a) * s * 0.88, cy + math.sin(a) * s * 0.88)],
                color,
                w * 1.5,
                round_caps=False,
            )
        c.circle(cx, cy, s * 0.6, outline=color, width=w * 1.2)
        c.circle(cx, cy, s * 0.22, outline=color, width=w)
    elif name == "box":  # client exe / package
        c.rect(cx - s * 0.75, cy - s * 0.55, s * 1.5, s * 1.3, s * 0.18, outline=color, width=w)
        c.line([(cx - s * 0.75, cy - s * 0.12), (cx + s * 0.75, cy - s * 0.12)], color, w)
        c.line([(cx - s * 0.2, cy + s * 0.15), (cx + s * 0.2, cy + s * 0.15)], color, w)
    elif name == "transfer":
        c.line([(cx - s * 0.75, cy - s * 0.3), (cx + s * 0.7, cy - s * 0.3)], color, w)
        c.line([(cx + s * 0.35, cy - s * 0.65), (cx + s * 0.75, cy - s * 0.3), (cx + s * 0.35, cy + s * 0.05)], color, w)
        c.line([(cx + s * 0.75, cy + s * 0.4), (cx - s * 0.7, cy + s * 0.4)], color, w)
        c.line([(cx - s * 0.35, cy + s * 0.05), (cx - s * 0.75, cy + s * 0.4), (cx - s * 0.35, cy + s * 0.75)], color, w)
    elif name == "list":
        for j in (-0.55, 0, 0.55):
            c.circle(cx - s * 0.7, cy + j * s, s * 0.11, fill=color)
            c.line([(cx - s * 0.35, cy + j * s), (cx + s * 0.8, cy + j * s)], color, w)
    elif name == "history":
        c.arc(cx, cy, s * 0.78, -200, 140, color, w)
        c.line([(cx, cy - s * 0.4), (cx, cy), (cx + s * 0.35, cy + s * 0.22)], color, w)
        c.poly([(cx - s * 0.95, cy - s * 0.35), (cx - s * 0.55, cy - s * 0.1), (cx - s * 0.95, cy + s * 0.15)], color)
    elif name == "heart":
        c.circle(cx - s * 0.35, cy - s * 0.2, s * 0.42, fill=color)
        c.circle(cx + s * 0.35, cy - s * 0.2, s * 0.42, fill=color)
        c.poly([(cx - s * 0.75, cy - s * 0.05), (cx + s * 0.75, cy - s * 0.05), (cx, cy + s * 0.8)], color)
    elif name == "terminal":
        c.rect(cx - s * 0.85, cy - s * 0.7, s * 1.7, s * 1.4, s * 0.2, outline=color, width=w)
        c.line([(cx - s * 0.45, cy - s * 0.25), (cx - s * 0.12, cy + s * 0.02), (cx - s * 0.45, cy + s * 0.28)], color, w)
        c.line([(cx + s * 0.05, cy + s * 0.3), (cx + s * 0.45, cy + s * 0.3)], color, w)
    elif name == "link":
        c.rect(cx - s * 0.85, cy - s * 0.38, s * 0.95, s * 0.76, s * 0.38, outline=color, width=w)
        c.rect(cx - s * 0.1, cy - s * 0.38, s * 0.95, s * 0.76, s * 0.38, outline=color, width=w)
    elif name == "speaker":  # voice channel
        icon(c, "volume", cx, cy, size, color, w)
    elif name == "check":
        c.line([(cx - s * 0.6, cy), (cx - s * 0.15, cy + s * 0.45), (cx + s * 0.65, cy - s * 0.45)], color, w)
    elif name == "chevron":
        c.line([(cx - s * 0.45, cy - s * 0.25), (cx, cy + s * 0.25), (cx + s * 0.45, cy - s * 0.25)], color, w)
    elif name == "dots":
        for i in (-1, 0, 1):
            c.circle(cx + i * s * 0.55, cy, s * 0.14, fill=color)
    elif name == "folder":
        c.poly([(cx - s * 0.85, cy - s * 0.6), (cx - s * 0.25, cy - s * 0.6), (cx - s * 0.1, cy - s * 0.4), (cx + s * 0.85, cy - s * 0.4), (cx + s * 0.85, cy + s * 0.65), (cx - s * 0.85, cy + s * 0.65)], color)
    elif name == "user":
        c.circle(cx, cy - s * 0.35, s * 0.38, fill=color)
        c.rect(cx - s * 0.72, cy + s * 0.15, s * 1.44, s * 0.75, s * 0.4, fill=color)
    elif name == "sparkle":
        c.poly([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22), (cx + s, cy), (cx + s * 0.22, cy + s * 0.22), (cx, cy + s), (cx - s * 0.22, cy + s * 0.22), (cx - s, cy), (cx - s * 0.22, cy - s * 0.22)], color)
    elif name == "power":
        icon(c, "home", cx, cy, size, color, w)
    elif name == "logo":
        # a note in a rounded square is drawn by the caller; here a simple eighth-note
        c.circle(cx - s * 0.3, cy + s * 0.45, s * 0.32, fill=color)
        c.rect(cx - s * 0.02 , cy - s * 0.75, s * 0.16, s * 1.2, 0, fill=color)
        c.poly([(cx + s * 0.1, cy - s * 0.75), (cx + s * 0.7, cy - s * 0.45), (cx + s * 0.7, cy - s * 0.15), (cx + s * 0.1, cy - s * 0.42)], color)


# ---------------------------------------------------------------- covers
def cover(seed: int, size: int = 400) -> Image.Image:
    """Abstract album art: gradient field with soft shapes."""
    palettes = [
        ("#ff5f6d", "#ffc371", "#2b1055"),
        ("#00c9ff", "#92fe9d", "#0b132b"),
        ("#f857a6", "#ff5858", "#1a1a2e"),
        ("#7f00ff", "#e100ff", "#120c2b"),
        ("#f7971e", "#ffd200", "#3a1c71"),
        ("#11998e", "#38ef7d", "#0f2027"),
        ("#fc466b", "#3f5efb", "#0d0d1a"),
        ("#c33764", "#1d2671", "#05060f"),
        ("#ee9ca7", "#ffdde1", "#463a5c"),
        ("#4568dc", "#b06ab3", "#14142b"),
        ("#e65c00", "#f9d423", "#2c0e0e"),
        ("#76b852", "#8dc26f", "#163020"),
    ]
    a, b, dark = palettes[seed % len(palettes)]
    rnd = random.Random(seed * 7919)
    c = Canvas(size // S + 1, size // S + 1)  # not used for drawing; reuse rgba
    im = Image.new("RGBA", (size, size), rgba(dark))
    d = ImageDraw.Draw(im)
    for _ in range(5):
        r = rnd.uniform(0.25, 0.6) * size
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        col = rgba(mix(a, b, rnd.random()), rnd.uniform(0.55, 0.95))
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse((x - r, y - r, x + r, y + r), fill=col)
        layer = layer.filter(ImageFilter.GaussianBlur(size * 0.09))
        im.alpha_composite(layer)
    # a crisp shape
    kind = seed % 4
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    if kind == 0:
        r = size * 0.22
        dl.ellipse((size / 2 - r, size / 2 - r, size / 2 + r, size / 2 + r), outline=(255, 255, 255, 200), width=max(2, size // 70))
    elif kind == 1:
        for i in range(6):
            y = size * (0.3 + i * 0.08)
            dl.line((size * 0.15, y, size * 0.85, y), fill=(255, 255, 255, 60 + i * 25), width=max(2, size // 90))
    elif kind == 2:
        dl.polygon([(size * 0.5, size * 0.22), (size * 0.8, size * 0.75), (size * 0.2, size * 0.75)], outline=(255, 255, 255, 190), width=max(2, size // 80))
    else:
        dl.rectangle((size * 0.28, size * 0.28, size * 0.72, size * 0.72), outline=(255, 255, 255, 170), width=max(2, size // 80))
    im.alpha_composite(layer)
    # grain
    noise = Image.effect_noise((size, size), 18).convert("L")
    im = Image.blend(im, Image.merge("RGBA", (noise, noise, noise, Image.new("L", im.size, 255))), 0.05)
    _ = d, c
    return im
