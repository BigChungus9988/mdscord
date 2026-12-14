from kit import Canvas, icon


def titlebar(c: Canvas, w: int, bg, fg, title="Music Bot", h=32, logo_bg=None):
    if bg is not None:
        c.rect(0, 0, w, h, 0, fill=bg)
    if logo_bg:
        c.rect(12, 9, 14, 14, 4, fill=logo_bg)
        icon(c, "logo", 19, 16, 9, "#ffffff")
        c.text(34, 20.5, title, 11.5, 400, fg)
    else:
        c.text(14, 20.5, title, 11.5, 400, fg)
    # Windows caption buttons
    x = w - 138
    c.line([(x + 18, 16), (x + 28, 16)], fg, 1)
    c.rect(x + 64, 11, 10, 10, 1.5, outline=fg, width=1)
    c.line([(x + 110, 11), (x + 120, 21)], fg, 1)
    c.line([(x + 110, 21), (x + 120, 11)], fg, 1)


def slider(c: Canvas, x, y, w, value, fill, track, handle="#ffffff", h=4, knob=12, shadow=True):
    c.rect(x, y - h / 2, w, h, h / 2, fill=track)
    c.rect(x, y - h / 2, max(h, w * value), h, h / 2, fill=fill)
    if knob:
        if shadow:
            c.shadow(x + w * value - knob / 2, y - knob / 2, knob, knob, knob / 2, blur=4, alpha=0.4, dy=1)
        c.circle(x + w * value, y, knob / 2, fill=handle)


def frame(c: Canvas, w, h, color, radius=0):
    """A thin window outline."""
    c.rect(0, 0, w, h, radius, outline=color, width=1)
