"""Block-based slide layout engine for DSA carousels (1080x1350).

A slide is a list of blocks + Bit's mood + a speech-bubble line. Each block can
measure itself at a scale and draw itself; the engine picks the largest scale
that fits and centres the content between the header and the mascot zone.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from PIL import Image, ImageDraw

from ..config import BRAND as BASE_BRAND
BRAND = dict(BASE_BRAND, bg="#F8FBFF", panel="#FFFFFF", ink="#0F172A",
             muted="#475569", accent="#2563EB", accent2="#1E40AF",
             good="#047857", warn="#995007")
from ..render_carousel import backdrop, brand_mark, font, hex_rgb, wrap
from .avatar import draw_bit

W, H = 1080, 1350
M = 76                      # side margin
CW = W - 2 * M              # content width
TOP = 150                   # content starts below header
MASCOT_TOP = 1085           # mascot zone starts here
INK, MUTED = hex_rgb(BRAND["ink"]), hex_rgb(BRAND["muted"])
PANEL, LINE = hex_rgb(BRAND["panel"]), (207,222,249)
COL = {k: hex_rgb(BRAND[k]) for k in ("accent", "accent2", "good", "warn")}
COL["cyan"] = (92, 242, 255)
COL["red"] = (185,28,28)


# --------------------------------------------------------------- blocks
class Block:
    gap = 26

    def height(self, s: float) -> int: ...
    def draw(self, d: ImageDraw.ImageDraw, img: Image.Image, y: int, s: float): ...


@dataclass
class Tag(Block):
    text: str
    color: str = "accent"
    right: Optional[str] = None   # optional second chip, e.g. "STEP 2 / 4"
    gap = 30

    def height(self, s): return 50

    def draw(self, d, img, y, s):
        f = font("bold", 24)
        tw = f.getlength(self.text)
        d.rounded_rectangle((M, y, M + tw + 40, y + 50), radius=25, fill=COL[self.color])
        d.text((M + 20, y + 11), self.text, font=f, fill=hex_rgb(BRAND["bg"]))
        if self.right:
            rw = f.getlength(self.right)
            x = M + tw + 56
            d.rounded_rectangle((x, y, x + rw + 40, y + 50), radius=25, outline=COL[self.color], width=3)
            d.text((x + 20, y + 11), self.right, font=f, fill=COL[self.color])


@dataclass
class Meter(Block):
    """Difficulty + pattern chips row."""
    difficulty: str
    pattern: str
    extra: Optional[str] = None
    gap = 34

    def height(self, s): return 56

    def draw(self, d, img, y, s):
        lvl = {"Easy": 1, "Medium": 2, "Hard": 3}.get(self.difficulty, 2)
        col = {1: COL["good"], 2: COL["warn"], 3: COL["red"]}[lvl]
        f = font("bold", 26)
        x = M
        d.rounded_rectangle((x, y, x + 250, y + 56), radius=28, fill=PANEL, outline=col, width=3)
        d.text((x + 22, y + 13), self.difficulty.upper(), font=f, fill=col)
        for i in range(3):
            cx = x + 172 + i * 26
            d.ellipse((cx, y + 18, cx + 20, y + 38), fill=col if i < lvl else (219,234,254))
        x += 270
        for chip in [self.pattern] + ([self.extra] if self.extra else []):
            tw = f.getlength(chip)
            if x + tw + 44 > W-M:
                if chip == self.extra: continue
                raise ValueError("Shorten the pattern name")
            d.rounded_rectangle((x, y, x + tw + 44, y + 56), radius=28, fill=PANEL, outline=LINE, width=2)
            d.text((x + 22, y + 13), chip, font=f, fill=INK)
            x += tw + 60


@dataclass
class PriceRow(Block):
    prices: list

    def height(self,s): return 118

    def draw(self,d,img,y,s):
        for i,price in enumerate(self.prices):
            x=M+i*236
            d.rounded_rectangle((x,y,x+218,y+116),22,fill=PANEL,outline=LINE,width=3)
            d.text((x+109,y+36),f"INDEX  {i}",font=font("bold",19),fill=MUTED,anchor="mm")
            d.text((x+109,y+79),f"₹{price}",font=font("extrabold",44),fill=COL["accent"],anchor="mm")


@dataclass
class Kicker(Block):
    text: str
    color: str = "accent"
    gap = 18

    def height(self, s): return int(36 * s) + 14

    def draw(self, d, img, y, s):
        d.text((M, y), self.text.upper(), font=font("bold", int(28 * s)), fill=COL[self.color])
        d.line((M, y + int(36 * s) + 6, M + 110, y + int(36 * s) + 6), fill=COL[self.color], width=4)


@dataclass
class Title(Block):
    text: str
    size: int = 80
    highlight: Optional[str] = None   # a word or phrase drawn in the accent colour
    gap = 28

    def _lines(self, s):
        f = font("extrabold", int(self.size * s))
        return f, wrap(self.text, f, CW)

    def height(self, s):
        f, lines = self._lines(s)
        return int(len(lines) * self.size * s * 1.12)

    def draw(self, d, img, y, s):
        f, lines = self._lines(s)
        hl = (self.highlight or "").lower()
        for ln in lines:
            x = M
            for word in ln.split(" "):
                clean = word.strip(".,?!:;'\"").lower()
                col = COL["accent"] if (hl and clean and clean in hl.split()) or (len(lines)>1 and ln==lines[-1]) else INK
                d.text((x, y), word, font=f, fill=col)
                x += f.getlength(word + " ")
            y += int(self.size * s * 1.12)


@dataclass
class Body(Block):
    text: str
    size: int = 38
    color: tuple = MUTED
    bold_lead: bool = True   # text before the first ':' is drawn bold white

    def _lines(self, s):
        f = font("regular", int(self.size * s))
        return f, wrap(self.text, f, CW)

    def height(self, s):
        f, lines = self._lines(s)
        return int(len(lines) * self.size * s * 1.42)

    def draw(self, d, img, y, s):
        f, lines = self._lines(s)
        fb = font("semibold", int(self.size * s))
        for ln in lines:
            if self.bold_lead and ":" in ln[:40] and ln == lines[0] or (self.bold_lead and ln.startswith("→")):
                head, sep, tail = ln.partition(":") if ":" in ln[:40] else (ln, "", "")
                d.text((M, y), head + sep, font=fb, fill=INK)
                d.text((M + fb.getlength(head + sep + " "), y), tail.lstrip(), font=f, fill=self.color)
            else:
                d.text((M, y), ln, font=f, fill=self.color)
            y += int(self.size * s * 1.42)


@dataclass
class Mono(Block):
    text: str
    size: int = 30
    label: Optional[str] = None   # e.g. "python" or "trace"
    highlight: list = field(default_factory=list)   # substrings coloured cyan

    def _lines(self, s):
        f = font("mono", int(self.size * s))
        out = []
        for raw in self.text.rstrip().split("\n"):
            if f.getlength(raw) <= CW - 64:
                out.append(raw)
                continue
            ind = raw[:len(raw) - len(raw.lstrip(" "))]
            out += [ind + w for w in wrap(raw.lstrip(" "), f, CW - 64 - int(f.getlength(ind)))]
        return f, out

    def height(self, s):
        f, lines = self._lines(s)
        return len(lines) * int(self.size * s * 1.5) + 92

    def draw(self, d, img, y, s):
        f, lines = self._lines(s)
        lh = int(self.size * s * 1.5)
        h = self.height(s)
        d.rounded_rectangle((M, y, W - M, y + h), radius=24, fill=(15,23,42), outline=LINE, width=2)
        for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
            d.ellipse((M + 26 + i * 28, y + 22, M + 42 + i * 28, y + 38), fill=hex_rgb(c))
        if self.label:
            d.text((W - M - 26, y + 18), self.label, font=font("semibold", 22), fill=(179,205,247), anchor="ra")
        ty = y + 60
        kw = ("def ", "return", "while ", "for ", "if ", "else", "in ", "break", "class ", "import ")
        for ln in lines:
            stripped = ln.lstrip()
            if stripped.startswith(("#", "//")):
                d.text((M + 32, ty), ln, font=f, fill=(179,205,247))
            elif "#" in ln and not ln.strip().startswith(("'", '"')):
                code, _, cm = ln.partition("#")
                d.text((M + 32, ty), code, font=f, fill=(248,251,255))
                d.text((M + 32 + f.getlength(code), ty), "#" + cm, font=f, fill=(179,205,247))
            else:
                col = COL["cyan"] if any(h in ln for h in self.highlight) else (248,251,255)
                if stripped.startswith(kw):
                    word = stripped.split(" ")[0] + " "
                    ind = ln[:len(ln) - len(stripped)]
                    d.text((M + 32, ty), ind + word, font=f, fill=(114,201,255))
                    d.text((M + 32 + f.getlength(ind + word), ty), stripped[len(word):], font=f, fill=col)
                else:
                    d.text((M + 32, ty), ln, font=f, fill=col)
            ty += lh


@dataclass
class Mapping(Block):
    """Two-column 'in code ↔ in real life' table."""
    pairs: list           # [(code, life), ...]
    left: str = "IN CODE"
    right: str = "IN REAL LIFE"

    def _rows(self, s):
        fl, fr = font("mono", int(28 * s)), font("medium", int(32 * s))
        lw = int(CW * 0.38)
        rows = []
        for a, b in self.pairs:
            la, lb = wrap(a, fl, lw - 40), wrap(b, fr, CW - lw - 90)
            rows.append((la, lb, max(len(la) * int(28 * s * 1.4), len(lb) * int(32 * s * 1.35)) + int(36 * s)))
        return fl, fr, lw, rows

    def height(self, s):
        return 50 + sum(r[2] + 12 for r in self._rows(s)[3])

    def draw(self, d, img, y, s):
        fl, fr, lw, rows = self._rows(s)
        fh = font("bold", 22)
        d.text((M + 22, y), self.left, font=fh, fill=COL["accent2"])
        d.text((M + lw + 70, y), self.right, font=fh, fill=COL["good"])
        y += 50
        for la, lb, h in rows:
            d.rounded_rectangle((M, y, M + lw, y + h), radius=18, fill=(15,23,42), outline=COL["accent2"], width=2)
            d.rounded_rectangle((M + lw + 50, y, W - M, y + h), radius=18, fill=PANEL, outline=LINE, width=2)
            cy = y + h // 2
            d.text((M + lw + 25, cy), "→", font=font("bold", 34), fill=COL["warn"], anchor="mm")
            ty = cy - len(la) * int(28 * s * 1.4) // 2
            for ln in la:
                d.text((M + 20, ty), ln, font=fl, fill=COL["cyan"]); ty += int(28 * s * 1.4)
            ty = cy - len(lb) * int(32 * s * 1.35) // 2
            for ln in lb:
                d.text((M + lw + 74, ty), ln, font=fr, fill=INK); ty += int(32 * s * 1.35)
            y += h + 12


@dataclass
class Cards(Block):
    """Stacked cards with a round badge: levels, follow-ups, winners, connections."""
    items: list                 # [(badge, title, subtitle or None, color), ...]
    gap = 26

    def _rows(self, s):
        ft, fs = font("bold", int(34 * s)), font("regular", int(28 * s))
        rows = []
        for badge, t, sub, col in self.items:
            lt = wrap(t, ft, CW - 140)
            ls = wrap(sub, fs, CW - 140) if sub else []
            h = len(lt) * int(34 * s * 1.3) + len(ls) * int(28 * s * 1.38) + int(44 * s) + (8 if ls else 0)
            rows.append((badge, lt, ls, col, max(h, int(96 * s))))
        return ft, fs, rows

    def height(self, s):
        return sum(r[4] + 16 for r in self._rows(s)[2]) - 16

    def draw(self, d, img, y, s):
        ft, fs, rows = self._rows(s)
        for badge, lt, ls, col, h in rows:
            c = COL[col]
            d.rounded_rectangle((M, y, W - M, y + h), radius=24, fill=PANEL, outline=LINE, width=2)
            d.rounded_rectangle((M, y, M + 12, y + h), radius=6, fill=c)
            cx, cy = M + 66, y + h // 2
            d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=c)
            bf = font("extrabold", 30 if len(badge) <= 2 else 22)
            d.text((cx, cy), badge, font=bf, fill=hex_rgb(BRAND["bg"]), anchor="mm")
            ty = y + int(22 * s)
            for ln in lt:
                d.text((M + 122, ty), ln, font=ft, fill=INK); ty += int(34 * s * 1.3)
            ty += 8 if ls else 0
            for ln in ls:
                d.text((M + 122, ty), ln, font=fs, fill=MUTED); ty += int(28 * s * 1.38)
            y += h + 16


@dataclass
class Callout(Block):
    text: str
    color: str = "good"
    label: Optional[str] = None

    def _lines(self, s):
        f = font("bold", int(36 * s))
        return f, wrap(self.text, f, CW - 70)

    def height(self, s):
        f, lines = self._lines(s)
        return len(lines) * int(36 * s * 1.35) + 56 + (40 if self.label else 0)

    def draw(self, d, img, y, s):
        f, lines = self._lines(s)
        h = self.height(s)
        c = COL[self.color]
        d.rounded_rectangle((M, y, W - M, y + h), radius=22, fill=tuple(232 + v//12 for v in c))
        d.rounded_rectangle((M, y, M + 10, y + h), radius=5, fill=c)
        ty = y + 28
        if self.label:
            d.text((M + 38, ty), self.label.upper(), font=font("bold", 22), fill=c); ty += 40
        for ln in lines:
            d.text((M + 38, ty), ln, font=f, fill=INK); ty += int(36 * s * 1.35)


@dataclass
class Options(Block):
    """A/B/C answer options; optionally mark the right one and dim the rest."""
    options: list            # ["A. text", ...]
    correct: Optional[str] = None

    def _rows(self, s):
        f = font("semibold", int(34 * s))
        out = []
        for o in self.options:
            lab, _, txt = o.partition(". ")
            if not txt:
                lab, txt = "", o
            lines = wrap(txt, f, CW - 140)
            out.append((lab, lines, len(lines) * int(34 * s * 1.3) + int(50 * s)))
        return f, out

    def height(self, s):
        return sum(r[2] + 14 for r in self._rows(s)[1])

    def draw(self, d, img, y, s):
        f, rows = self._rows(s)
        for lab, lines, h in rows:
            ok = self.correct and lab.upper() == self.correct.upper()
            dim = self.correct and not ok
            d.rounded_rectangle((M, y, W - M, y + h), radius=22, fill=(27, 36, 72) if ok else PANEL,
                                outline=COL["good"] if ok else LINE, width=4 if ok else 2)
            cx, cy = M + 50, y + h // 2
            d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26),
                      fill=COL["good"] if ok else ((60, 66, 98) if dim else COL["accent2"]))
            d.text((cx, cy), "✓" if ok else lab, font=font("bold", 28),
                   fill=hex_rgb(BRAND["bg"]) if ok else INK, anchor="mm")
            ty = y + int(25 * s)
            for ln in lines:
                d.text((M + 100, ty), ln, font=f, fill=MUTED if dim else INK); ty += int(34 * s * 1.3)
            y += h + 14


@dataclass
class Spacer(Block):
    h: int = 10
    gap = 0

    def height(self, s): return self.h

    def draw(self, d, img, y, s): pass


# --------------------------------------------------------------- slides
@dataclass
class SlideSpec:
    blocks: list
    mood: str = "curious"
    says: str = ""
    footer_cta: str = "Swipe  →"


def _header(d, idx, total, series):
    blue=COL["accent"]
    d.rounded_rectangle((M,50,M+58,108),15,blue)
    for pts in [[(20,18),(9,29),(20,40)],[(38,18),(49,29),(38,40)],[(33,13),(25,45)]]:
        d.line([(M+x,50+y) for x,y in pts],fill="white",width=4)
    face=font("bold",36)
    name=BRAND["name"]
    left=name[:-6] if name.lower().endswith("syntax") else name
    d.text((M+75,55),left,font=face,fill=INK)
    d.text((M+75+face.getlength(left),55),name[len(left):],font=face,fill=blue)
    d.line((M,137,W-M,137),fill=LINE,width=2)
    f = font("semibold", 24)
    label = f"{idx}/{total}"
    tw = f.getlength(label)
    d.rounded_rectangle((W - M - tw - 34, 54, W - M, 96), radius=21, fill=PANEL, outline=LINE, width=2)
    d.text((W - M - tw - 17, 62), label, font=f, fill=MUTED)
    if series:
        sf = font("semibold", 22)
        d.text((W - M - tw - 52, 64), series, font=sf, fill=MUTED, anchor="ra")


def _bubble(d, text, mood_x):
    """Speech bubble to the left of the mascot, tail pointing right."""
    f = font("bold", 32)
    max_w = mood_x - M - 60
    lines = wrap(text, f, max_w - 56)
    if len(lines)>2: raise ValueError("Shorten the mascot line")
    tw = max(f.getlength(l) for l in lines)
    bh = len(lines) * 44 + 40
    x1 = mood_x - 30
    x0 = x1 - tw - 56
    y0 = MASCOT_TOP + 60 + (2 - len(lines)) * 10
    d.rounded_rectangle((x0, y0, x1, y0 + bh), radius=30, fill=(219,234,254))
    d.polygon([(x1 - 4, y0 + bh // 2 - 16), (x1 + 26, y0 + bh // 2 + 4), (x1 - 4, y0 + bh // 2 + 18)],
              fill=(219,234,254))
    ty = y0 + 20
    for ln in lines:
        d.text((x0 + 28, ty), ln, font=f, fill=COL["accent2"]); ty += 44


def render(spec: SlideSpec, idx: int, total: int, series: str = "") -> Image.Image:
    img = Image.new("RGBA",(W,H),"white")
    brush = ImageDraw.Draw(img)
    for y in range(H):
        t=y/H
        brush.line((0,y,W,y),fill=(255-round(23*t),255-round(14*t),255))
    for x in range(805,1040,28):
        for y in range(169,300,28):
            brush.ellipse((x,y,x+4,y+4),fill=(211,226,251))
    d = ImageDraw.Draw(img)
    _header(d, idx, total, series)

    avail = MASCOT_TOP - 20 - TOP
    for s in (1.15, 1.08, 1.0, 0.93, 0.86, 0.8, 0.74, 0.68, 0.62, 0.56):
        total_h = sum(b.height(s) for b in spec.blocks) + sum(b.gap for b in spec.blocks[:-1])
        if total_h <= avail:
            break
    if total_h > avail: raise ValueError(f"Slide {idx} is too dense. Shorten the copy.")
    y = TOP + max(0, (avail - total_h) // 2)
    for b in spec.blocks:
        b.draw(d, img, y, s)
        y += b.height(s) + b.gap

    # mascot zone
    bit = draw_bit(spec.mood, 250)
    bx = W - M - 230
    img.alpha_composite(bit, (bx - 10, MASCOT_TOP - 20))
    if spec.says:
        _bubble(d, spec.says, bx)
    ff = font("semibold", 26 if len(spec.footer_cta)<24 else 23)
    d.text((M, H - 74), BRAND["handle"], font=ff, fill=MUTED)
    d.text((M + ff.getlength(BRAND["handle"]) + 24, H - 74), "·  " + spec.footer_cta, font=ff, fill=INK)
    # progress
    d.rounded_rectangle((M, H - 30, W - M, H - 24), radius=3, fill=LINE)
    d.rounded_rectangle((M, H - 30, M + int(CW * idx / total), H - 24), radius=3, fill=COL["accent"])
    return img.convert("RGB")
