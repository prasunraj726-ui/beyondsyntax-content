"""'Bit', the BeyondSyntax mascot: an original robot drawn entirely in code.

Moods: curious, thinking, hint, shocked, aha, celebrate.
Drawn at 4x and downsampled for smooth edges.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

BRAND = dict(accent="#2563EB", accent2="#609CFF", warn="#FFB523")

SS = 4          # supersampling factor
BASE = 400      # design grid
EYE = (92, 242, 255)
VISOR = (11, 16, 35)
HEAD = (233, 235, 255)
HEAD_SHADE = (196, 200, 240)


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _s(*v):
    return [x * SS for x in v]


def _arc_eye(d, cx, cy, w=46, up=True, width=12):
    box = _s(cx - w / 2, cy - w / 2 + (8 if up else -8), cx + w / 2, cy + w / 2 + (8 if up else -8))
    d.arc(box, 200 if up else 20, 340 if up else 160, fill=EYE, width=width * SS)


def _star(d, cx, cy, r, color):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((SS * (cx + rr * math.cos(ang)), SS * (cy + rr * math.sin(ang))))
    d.polygon(pts, fill=color)


def _sparkle(d, cx, cy, r, color):
    d.polygon([(SS * cx, SS * (cy - r)), (SS * (cx + r * .28), SS * (cy - r * .28)),
               (SS * (cx + r), SS * cy), (SS * (cx + r * .28), SS * (cy + r * .28)),
               (SS * cx, SS * (cy + r)), (SS * (cx - r * .28), SS * (cy + r * .28)),
               (SS * (cx - r), SS * cy), (SS * (cx - r * .28), SS * (cy - r * .28))], fill=color)


from functools import lru_cache

@lru_cache(maxsize=16)
def draw_bit(mood: str = "curious", size: int = 240) -> Image.Image:
    W = BASE * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))

    # soft glow behind
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(_s(70, 70, 330, 360), fill=_rgb(BRAND["accent2"]) + (120,))
    glow = glow.filter(ImageFilter.GaussianBlur(40 * SS))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)

    accent, accent2 = _rgb(BRAND["accent"]), _rgb(BRAND["accent2"])
    celebrate = mood == "celebrate"
    head_dy = -6 if celebrate else 0

    # body
    d.rounded_rectangle(_s(138, 300, 262, 382), radius=34 * SS, fill=accent2)
    d.ellipse(_s(184, 322, 216, 354), fill=accent)
    d.ellipse(_s(192, 330, 208, 346), fill=(255, 220, 236))

    # antenna
    tip = accent if mood not in ("aha", "hint") else _rgb(BRAND["warn"])
    d.line(_s(200, 100 + head_dy, 200, 52 + head_dy), fill=HEAD_SHADE, width=10 * SS)
    d.ellipse(_s(184, 30 + head_dy, 216, 62 + head_dy), fill=tip)
    d.ellipse(_s(192, 37 + head_dy, 202, 47 + head_dy), fill=(255, 255, 255))

    # ears
    for x0 in (52, 324):
        d.rounded_rectangle(_s(x0, 168 + head_dy, x0 + 24, 232 + head_dy), radius=10 * SS, fill=accent)
    # head
    d.rounded_rectangle(_s(70, 96 + head_dy, 330, 304 + head_dy), radius=74 * SS, fill=HEAD)
    d.rounded_rectangle(_s(70, 250 + head_dy, 330, 304 + head_dy), radius=50 * SS, fill=HEAD_SHADE)
    d.rounded_rectangle(_s(70, 236 + head_dy, 330, 284 + head_dy), radius=10 * SS, fill=HEAD)
    # visor
    d.rounded_rectangle(_s(100, 134 + head_dy, 300, 262 + head_dy), radius=52 * SS, fill=VISOR)
    d.ellipse(_s(116, 144 + head_dy, 152, 160 + head_dy), fill=(40, 48, 90))  # glare

    ly, rx, lx = 196 + head_dy, 242, 158
    # eyes
    if mood in ("celebrate",):
        _arc_eye(d, lx, ly); _arc_eye(d, rx, ly)
    elif mood == "hint":
        _arc_eye(d, lx, ly)
        d.rounded_rectangle(_s(rx - 16, ly - 26, rx + 16, ly + 26), radius=16 * SS, fill=EYE)
    elif mood == "aha":
        _star(d, lx, ly, 28, EYE); _star(d, rx, ly, 28, EYE)
    elif mood == "shocked":
        for cx in (lx, rx):
            d.ellipse(_s(cx - 26, ly - 26, cx + 26, ly + 26), fill=EYE)
            d.ellipse(_s(cx - 9, ly - 9, cx + 9, ly + 9), fill=VISOR)
        d.line(_s(lx - 26, ly - 44, lx + 18, ly - 36), fill=EYE, width=8 * SS)
        d.line(_s(rx + 26, ly - 44, rx - 18, ly - 36), fill=EYE, width=8 * SS)
    elif mood == "thinking":
        for cx in (lx + 8, rx + 8):
            d.rounded_rectangle(_s(cx - 15, ly - 34, cx + 15, ly + 10), radius=15 * SS, fill=EYE)
    else:  # curious
        d.rounded_rectangle(_s(lx - 16, ly - 28, lx + 16, ly + 24), radius=16 * SS, fill=EYE)
        d.rounded_rectangle(_s(rx - 18, ly - 32, rx + 18, ly + 28), radius=18 * SS, fill=EYE)

    # mouth
    my = 240 + head_dy
    if mood in ("celebrate", "aha", "hint"):
        d.chord(_s(180, my - 18, 220, my + 10), 0, 180, fill=EYE)
    elif mood == "shocked":
        d.ellipse(_s(190, my - 12, 210, my + 10), outline=EYE, width=6 * SS)
    elif mood == "thinking":
        d.line(_s(186, my, 214, my - 4), fill=EYE, width=6 * SS)
    else:
        d.arc(_s(184, my - 14, 216, my + 4), 20, 160, fill=EYE, width=6 * SS)
    if mood in ("celebrate", "aha", "hint"):
        for cx in (124, 276):
            d.ellipse(_s(cx - 12, 222 + head_dy, cx + 12, 236 + head_dy), fill=accent + (255,))

    # props
    warn = _rgb(BRAND["warn"])
    if mood == "aha" or celebrate:
        _sparkle(d, 50, 90, 24, warn); _sparkle(d, 352, 70, 18, EYE); _sparkle(d, 360, 150, 12, accent)
    if mood == "hint":  # light bulb
        d.ellipse(_s(334, 40, 384, 90), fill=warn)
        d.rectangle(_s(349, 86, 369, 104), fill=HEAD_SHADE)
        for a in (-60, -20, 20):
            r = math.radians(a - 90)
            d.line(_s(359 + 34 * math.cos(r), 65 + 34 * math.sin(r),
                      359 + 46 * math.cos(r), 65 + 46 * math.sin(r)), fill=warn, width=5 * SS)
    if mood == "thinking":
        for i, (cx, cy, r) in enumerate(((326, 110, 8), (348, 80, 11), (366, 44, 15))):
            d.ellipse(_s(cx - r, cy - r, cx + r, cy + r), fill=HEAD_SHADE)
    if mood == "shocked":
        d.rounded_rectangle(_s(342, 40, 362, 98), radius=8 * SS, fill=accent)
        d.ellipse(_s(342, 106, 362, 126), fill=accent)
    if mood == "curious":
        d.text((SS * 330, SS * 40), "?", fill=warn,
               font=__import__("PIL.ImageFont", fromlist=["x"]).truetype(
                   str(__import__("agent.config", fromlist=["x"]).FONTS / "Inter-ExtraBold.otf"), 70 * SS))

    # arms
    if celebrate:
        for side in (-1, 1):
            x0 = 200 + side * 62
            d.line(_s(x0, 318, x0 + side * 92, 252), fill=accent2, width=18 * SS)
            d.ellipse(_s(x0 + side * 92 - 17, 235, x0 + side * 92 + 17, 269), fill=HEAD)
    elif mood == "thinking":
        d.line(_s(262, 320, 300, 300), fill=accent2, width=18 * SS)
        d.line(_s(300, 300, 290, 262), fill=accent2, width=18 * SS)
        d.ellipse(_s(274, 236, 306, 268), fill=HEAD)
        d.line(_s(138, 320, 112, 360), fill=accent2, width=18 * SS)
        d.ellipse(_s(96, 350, 128, 382), fill=HEAD)
    elif mood == "hint":
        d.line(_s(262, 318, 318, 278), fill=accent2, width=18 * SS)
        d.ellipse(_s(304, 260, 338, 294), fill=HEAD)
        d.line(_s(138, 320, 112, 360), fill=accent2, width=18 * SS)
        d.ellipse(_s(96, 350, 128, 382), fill=HEAD)
    else:
        for side in (-1, 1):
            x0 = 200 + side * 62
            d.line(_s(x0, 320, x0 + side * 26, 360), fill=accent2, width=18 * SS)
            d.ellipse(_s(x0 + side * 26 - 16, 350, x0 + side * 26 + 16, 382), fill=HEAD)

    return img.resize((size, size), Image.LANCZOS)


MOODS = ("curious", "thinking", "hint", "shocked", "aha", "celebrate")
