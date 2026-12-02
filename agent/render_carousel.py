"""Render Instagram carousel slides (1080x1350) and Story frames (1080x1920) as PNGs."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import BRAND, FONTS
from .schemas import InstagramPackage, Slide, StoryFrame

W, H_POST, H_STORY = 1080, 1350, 1920
MARGIN = 80
CONTENT_W = W - 2 * MARGIN

_font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    files = {"regular": "Inter-Regular.otf", "medium": "Inter-Medium.otf",
             "semibold": "Inter-SemiBold.otf", "bold": "Inter-Bold.otf",
             "extrabold": "Inter-ExtraBold.otf", "mono": "DejaVuSansMono.ttf",
             "monobold": "DejaVuSansMono-Bold.ttf"}
    key = (weight, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(str(FONTS / files[weight]), size)
    return _font_cache[key]


def hex_rgb(h: str, alpha: int | None = None):
    h = h.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return rgb + (alpha,) if alpha is not None else rgb


def wrap(text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    """Greedy word wrap that respects explicit newlines and breaks over-long words."""
    out: list[str] = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            while f.getlength(word) > width:  # hard-break very long tokens
                cut = len(word)
                while cut > 1 and f.getlength(word[:cut]) > width:
                    cut -= 1
                if line:
                    out.append(line)
                    line = ""
                out.append(word[:cut])
                word = word[cut:]
            trial = f"{line} {word}".strip()
            if f.getlength(trial) <= width:
                line = trial
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


# ------------------------------------------------------------------ backdrop
def backdrop(h: int, seed: int) -> Image.Image:
    base = Image.new("RGB", (W, h), hex_rgb(BRAND["bg"]))
    glow = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    # Two soft glows whose position shifts slightly per slide for a sense of motion.
    dx = (seed % 4) * 60
    g.ellipse((W - 520 + dx, -300, W + 380 + dx, 480), fill=hex_rgb(BRAND["accent2"], 95))
    g.ellipse((-420 + dx, h - 460, 380 + dx, h + 300), fill=hex_rgb(BRAND["accent"], 70))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    base.paste(glow, (0, 0), glow)
    # Fine dot grid, a nod to engineering paper.
    d = ImageDraw.Draw(base)
    for y in range(40, h, 54):
        for x in range(40, W, 54):
            d.point((x, y), fill=(36, 42, 74))
    return base


def brand_mark(d: ImageDraw.ImageDraw, x: int, y: int, s: int = 30):
    for i, col in enumerate((BRAND["accent"], BRAND["accent2"])):
        ox = x + i * int(s * 0.62)
        d.polygon([(ox, y), (ox + s * 0.55, y + s / 2), (ox, y + s),
                   (ox + s * 0.28, y + s), (ox + s * 0.83, y + s / 2), (ox + s * 0.28, y)],
                  fill=hex_rgb(col))


def header(d: ImageDraw.ImageDraw, index: int, total: int):
    brand_mark(d, MARGIN, 66, 32)
    d.text((MARGIN + 62, 64), BRAND["name"], font=font("bold", 32), fill=hex_rgb(BRAND["ink"]))
    if total:
        label = f"{index}/{total}"
        f = font("semibold", 26)
        tw = f.getlength(label)
        d.rounded_rectangle((W - MARGIN - tw - 36, 60, W - MARGIN, 104), radius=22,
                            fill=hex_rgb(BRAND["panel"]), outline=(52, 60, 100), width=2)
        d.text((W - MARGIN - tw - 18, 68), label, font=f, fill=hex_rgb(BRAND["muted"]))


def pill(d, x, y, text, color) -> int:
    f = font("bold", 24)
    tw = f.getlength(text)
    d.rounded_rectangle((x, y, x + tw + 40, y + 48), radius=24, fill=hex_rgb(color))
    d.text((x + 20, y + 10), text, font=f, fill=hex_rgb(BRAND["bg"]))
    return y + 48


TAGS = {
    "hook": ("THE FAILURE", "accent"),
    "question": ("YOUR CALL", "accent2"),
    "clue": ("CLUE", "warn"),
    "reveal": ("THE ANSWER", "good"),
    "insight": ("THE PRINCIPLE", "accent2"),
    "code": ("IN CODE", "accent2"),
    "challenge": ("YOUR TURN", "accent"),
    "cta": ("KEEP GOING", "good"),
}


# ------------------------------------------------------------- slide layout
def _layout(slide: Slide, scale: float, top: int, clue_no: int, series: str = ""):
    """Return (ops, bottom_y). ops are callables that draw onto an ImageDraw."""
    ops = []
    y = top
    if slide.kind == "hook" and series:
        sf = font("bold", int(28 * scale))

        def draw_series(d, y=y, sf=sf):
            d.text((MARGIN, y), series.upper(), font=sf, fill=hex_rgb(BRAND["warn"]))
            d.line((MARGIN, y + int(44 * scale), MARGIN + 120, y + int(44 * scale)),
                   fill=hex_rgb(BRAND["warn"]), width=4)
        ops.append(draw_series)
        y += int(90 * scale)
    tag, color_key = TAGS[slide.kind]
    if slide.kind == "clue":
        tag = f"{tag} {clue_no}"
    ops.append(lambda d, y=y: pill(d, MARGIN, y, tag, BRAND[color_key]))
    y += 48 + int(44 * scale)

    title_size = int((92 if slide.kind in ("hook", "cta") else 74) * scale)
    tf = font("extrabold", title_size)
    for line in wrap(slide.title, tf, CONTENT_W):
        ops.append(lambda d, y=y, line=line, tf=tf: d.text((MARGIN, y), line, font=tf,
                                                            fill=hex_rgb(BRAND["ink"])))
        y += int(title_size * 1.14)
    y += int(30 * scale)

    if slide.body:
        bf = font("regular", int(40 * scale))
        for line in wrap(slide.body, bf, CONTENT_W):
            ops.append(lambda d, y=y, line=line, bf=bf: d.text((MARGIN, y), line, font=bf,
                                                                fill=hex_rgb(BRAND["muted"])))
            y += int(40 * scale * 1.42)
        y += int(30 * scale)

    if slide.options:
        of = font("semibold", int(36 * scale))
        for opt in slide.options:
            label, _, text = opt.partition(". ")
            if not text:
                label, text = "", opt
            correct = slide.kind == "reveal" and slide.correct_option and \
                label.strip().upper() == slide.correct_option.strip().upper()
            dim = slide.kind == "reveal" and not correct
            lines = wrap(text, of, CONTENT_W - 150)
            box_h = int(len(lines) * 36 * scale * 1.3 + 56 * scale)

            def draw_opt(d, y=y, label=label, lines=lines, box_h=box_h, correct=correct, dim=dim):
                border = hex_rgb(BRAND["good"]) if correct else (58, 66, 110)
                d.rounded_rectangle((MARGIN, y, W - MARGIN, y + box_h), radius=26,
                                    fill=hex_rgb("#1B2448" if correct else BRAND["panel"]),
                                    outline=border, width=4 if correct else 2)
                cx, cy = MARGIN + 52, y + box_h // 2
                circle = hex_rgb(BRAND["good"]) if correct else (
                    (60, 66, 98) if dim else hex_rgb(BRAND["accent2"]))
                d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=circle)
                lf = font("extrabold", 30)
                mark = "✓" if correct else label
                mf = font("bold", 32) if correct else lf
                d.text((cx, cy), mark, font=mf, fill=hex_rgb(BRAND["bg"] if correct else BRAND["ink"]),
                       anchor="mm")
                ty = y + int(28 * scale)
                txt_col = hex_rgb(BRAND["muted"]) if dim else hex_rgb(BRAND["ink"])
                for ln in lines:
                    d.text((MARGIN + 110, ty), ln, font=of, fill=txt_col)
                    ty += int(36 * scale * 1.3)
            ops.append(draw_opt)
            y += box_h + int(20 * scale)
        y += int(10 * scale)

    if slide.code:
        cf = font("mono", int(28 * scale))
        lines: list[str] = []
        for raw in slide.code.rstrip().split("\n"):
            if cf.getlength(raw) <= CONTENT_W - 70:  # fits: keep spacing exactly
                lines.append(raw)
                continue
            indent = raw[:len(raw) - len(raw.lstrip(" "))]
            wrapped = wrap(raw.lstrip(" "), cf, CONTENT_W - 70 - int(cf.getlength(indent))) or [""]
            lines += [indent + w for w in wrapped]
        lh = int(28 * scale * 1.5)
        box_h = len(lines) * lh + 90

        def draw_code(d, y=y, lines=lines, lh=lh, box_h=box_h, cf=cf):
            d.rounded_rectangle((MARGIN, y, W - MARGIN, y + box_h), radius=24,
                                fill=(8, 11, 26), outline=(52, 60, 100), width=2)
            for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
                d.ellipse((MARGIN + 28 + i * 30, y + 24, MARGIN + 44 + i * 30, y + 40), fill=hex_rgb(c))
            ty = y + 62
            for ln in lines:
                stripped = ln.lstrip()
                col = BRAND["muted"] if stripped.startswith(("#", "//")) else BRAND["ink"]
                d.text((MARGIN + 34, ty), ln, font=cf, fill=hex_rgb(col))
                ty += lh
        ops.append(draw_code)
        y += box_h + int(20 * scale)
    return ops, y


def render_slide(slide: Slide, index: int, total: int, clue_no: int = 1,
                 series: str = "") -> Image.Image:
    img = backdrop(H_POST, index)
    d = ImageDraw.Draw(img)
    header(d, index, total)

    top, bottom_limit = 180, H_POST - 140
    # Use the largest scale that fits, then centre the block vertically.
    for scale in (1.3, 1.2, 1.1, 1.0, 0.92, 0.84, 0.76, 0.68, 0.6, 0.52):
        ops, bottom = _layout(slide, scale, top, clue_no, series)
        if bottom <= bottom_limit:
            break
    shift = max(0, (bottom_limit - bottom) // 2)
    if shift:
        ops, _ = _layout(slide, scale, top + shift, clue_no, series)
    for op in ops:
        op(d)

    # Footer
    ff = font("semibold", 28)
    d.text((MARGIN, H_POST - 88), BRAND["handle"], font=ff, fill=hex_rgb(BRAND["muted"]))
    right = "Save this for later" if index == total else "Swipe  →"
    d.text((W - MARGIN, H_POST - 88), right, font=ff, fill=hex_rgb(BRAND["ink"]), anchor="ra")
    if index < total:  # progress bar
        d.rounded_rectangle((MARGIN, H_POST - 30, W - MARGIN, H_POST - 24), radius=3, fill=(40, 46, 80))
        d.rounded_rectangle((MARGIN, H_POST - 30, MARGIN + int(CONTENT_W * index / total), H_POST - 24),
                            radius=3, fill=hex_rgb(BRAND["accent"]))
    return img


# ----------------------------------------------------------------- stories
STORY_TAGS = {"poll": ("POLL", "accent2"), "quiz": ("QUIZ", "accent"),
              "slider": ("HOW SURE ARE YOU?", "warn"), "question_box": ("ASK ME", "good"),
              "reveal": ("THE ANSWER", "good")}


def render_story(frame: StoryFrame, index: int) -> Image.Image:
    img = backdrop(H_STORY, index + 2)
    d = ImageDraw.Draw(img)
    # Keep clear of Instagram's top/bottom UI (approx. 250px each).
    brand_mark(d, MARGIN, 270, 30)
    d.text((MARGIN + 60, 268), BRAND["name"], font=font("bold", 30), fill=hex_rgb(BRAND["ink"]))
    tag, ck = STORY_TAGS[frame.kind]
    y = pill(d, MARGIN, 380, tag, BRAND[ck]) + 50
    tf = font("extrabold", 76)
    for ln in wrap(frame.text, tf, CONTENT_W):
        d.text((MARGIN, y), ln, font=tf, fill=hex_rgb(BRAND["ink"]))
        y += 88
    if frame.kind in ("poll", "quiz", "slider", "question_box"):
        y += 60
        box_h = 420
        # Dashed placeholder where the interactive sticker goes.
        for x in range(MARGIN, W - MARGIN, 36):
            d.line((x, y, min(x + 18, W - MARGIN), y), fill=hex_rgb(BRAND["muted"]), width=3)
            d.line((x, y + box_h, min(x + 18, W - MARGIN), y + box_h), fill=hex_rgb(BRAND["muted"]), width=3)
        for yy in range(y, y + box_h, 36):
            d.line((MARGIN, yy, MARGIN, min(yy + 18, y + box_h)), fill=hex_rgb(BRAND["muted"]), width=3)
            d.line((W - MARGIN, yy, W - MARGIN, min(yy + 18, y + box_h)), fill=hex_rgb(BRAND["muted"]), width=3)
        d.text((W // 2, y + 70), f"Place the {frame.kind.replace('_', ' ')} sticker here",
               font=font("semibold", 30), fill=hex_rgb(BRAND["muted"]), anchor="mm")
        oy = y + 140
        for opt in frame.sticker_options or []:
            d.text((W // 2, oy), opt, font=font("bold", 38), fill=hex_rgb(BRAND["ink"]), anchor="mm")
            oy += 64
    d.text((W // 2, H_STORY - 300), "Full lesson: link in bio", font=font("semibold", 32),
           fill=hex_rgb(BRAND["muted"]), anchor="mm")
    return img


def render_instagram(pkg: InstagramPackage, series: str, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths, clue_no = [], 0
    total = len(pkg.slides)
    for i, slide in enumerate(pkg.slides, start=1):
        if slide.kind == "clue":
            clue_no += 1
        p = out_dir / f"slide_{i:02d}_{slide.kind}.png"
        render_slide(slide, i, total, clue_no or 1, series).save(p, optimize=True)
        paths.append(p)
    for i, frame in enumerate(pkg.story_frames, start=1):
        p = out_dir / f"story_{i:02d}_{frame.kind}.png"
        render_story(frame, i).save(p, optimize=True)
        paths.append(p)
    return paths
