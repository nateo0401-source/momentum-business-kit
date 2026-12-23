#!/usr/bin/env python3
"""
P-editor image builder.

Renders one finished still-image post (a single photo, a side-by-side pair,
a before/after, or a small grid) with an optional burned-in caption, using
Pillow. This is the still-image counterpart to build_video.py — use it when
the folder only has photos, or when the user asks for a graphic/feed-post rather
than a Reel.

Usage:
    python3 build_image_post.py spec.json

See ../SKILL.md ("Image spec format") for the full JSON schema. Minimal shape:

{
  "output": "/tmp/out.png",
  "width": 1080, "height": 1350,
  "layout": "single",
  "images": ["/tmp/photo1.jpg"],
  "caption": {"text": "Now booking spring classes", "position": "bottom", "style": "outline"}
}
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import load_font, wrap_text, measure

DEFAULT_FONT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "DejaVuSans-Bold.ttf"
)


def cover_fit(img, w, h):
    """Crop+scale an image to exactly fill a w x h box (center-cropped)."""
    return ImageOps.fit(img, (w, h), method=Image.LANCZOS, centering=(0.5, 0.5))


def load_rgb(path):
    return Image.open(path).convert("RGB")


def build_canvas(spec):
    width = spec.get("width", 1080)
    height = spec.get("height", 1350)
    layout = spec.get("layout", "single")
    images = [load_rgb(p) for p in spec["images"]]
    if not images:
        raise ValueError("Spec has no images — nothing to build.")

    canvas = Image.new("RGB", (width, height), (20, 20, 20))

    if layout == "single" or len(images) == 1:
        canvas.paste(cover_fit(images[0], width, height), (0, 0))

    elif layout == "side_by_side":
        half_w = width // 2
        canvas.paste(cover_fit(images[0], half_w, height), (0, 0))
        second = images[1] if len(images) > 1 else images[0]
        canvas.paste(cover_fit(second, width - half_w, height), (half_w, 0))

    elif layout == "before_after":
        half_h = height // 2
        gap = 6
        canvas.paste(cover_fit(images[0], width, half_h - gap // 2), (0, 0))
        second = images[1] if len(images) > 1 else images[0]
        canvas.paste(cover_fit(second, width, height - half_h - gap // 2), (0, half_h + gap // 2))
        draw = ImageDraw.Draw(canvas)
        label_font = load_font(DEFAULT_FONT, max(24, width // 24))
        _label(draw, "BEFORE", label_font, 24, 20)
        _label(draw, "AFTER", label_font, 24, half_h + gap // 2 + 20)

    elif layout == "grid":
        cells = images[:4]
        half_w, half_h = width // 2, height // 2
        positions = [(0, 0), (half_w, 0), (0, half_h), (half_w, half_h)]
        for img, (x, y) in zip(cells, positions):
            cw = width - half_w if x else half_w
            ch = height - half_h if y else half_h
            canvas.paste(cover_fit(img, cw, ch), (x, y))

    else:
        raise ValueError(f"Unknown layout: {layout!r}")

    return canvas, width, height


def _label(draw, text, font, x, y):
    draw.text((x, y), text, font=font, fill="white", stroke_width=4, stroke_fill="black")


def draw_caption(canvas, caption, width, height):
    text = caption.get("text", "").strip()
    if not text:
        return
    fontsize = caption.get("fontsize", max(36, width // 16))
    position = caption.get("position", "bottom")
    style = caption.get("style", "outline")  # outline | yellow | blackbar

    font = load_font(DEFAULT_FONT, fontsize)
    max_w = width * 0.86
    lines = wrap_text(font, text, max_w)
    if not lines:
        return
    line_height = fontsize * 1.3
    total_h = line_height * len(lines)

    if position == "top":
        y0 = height * 0.08
    elif position == "center":
        y0 = (height - total_h) / 2
    else:
        y0 = height - height * 0.10 - total_h

    draw = ImageDraw.Draw(canvas, "RGBA")

    if style == "blackbar":
        max_line_w = max(measure(font, line)[0] for line in lines)
        pad_x, pad_y = fontsize * 0.7, fontsize * 0.4
        bar_w = min(width * 0.94, max_line_w + pad_x * 2)
        bar_x = (width - bar_w) / 2
        draw.rectangle(
            [bar_x, y0 - pad_y, bar_x + bar_w, y0 + total_h + pad_y],
            fill=(0, 0, 0, 140),
        )

    for i, line in enumerate(lines):
        lw, _ = measure(font, line)
        x = (width - lw) / 2
        y = y0 + i * line_height
        if style == "yellow":
            draw.text((x, y), line, font=font, fill=(255, 212, 0, 255),
                       stroke_width=5, stroke_fill=(0, 0, 0, 230))
        elif style == "blackbar":
            draw.text((x, y), line, font=font, fill="white")
        else:  # outline default — readable on any background
            draw.text((x, y), line, font=font, fill="white",
                       stroke_width=5, stroke_fill=(0, 0, 0, 230))


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: build_image_post.py spec.json")
    with open(sys.argv[1]) as f:
        spec = json.load(f)

    canvas, width, height = build_canvas(spec)
    if spec.get("caption"):
        draw_caption(canvas, spec["caption"], width, height)

    output = spec["output"]
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    canvas.save(output, quality=95)
    print(f"OK: wrote {output}")


if __name__ == "__main__":
    main()
