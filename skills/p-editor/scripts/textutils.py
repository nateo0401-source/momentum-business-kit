"""
Shared text-measurement helpers for P-editor's video and image builders.

Both build_video.py (which drives ffmpeg's drawtext filter) and
build_image_post.py (which draws directly with Pillow) need to know exactly
how wide a line of text will render and where to wrap it, so captions are
centered correctly and don't run off the edge of the frame. Pillow's font
metrics are the source of truth for both, even though the video path never
touches Pillow's image canvas directly.
"""
from PIL import ImageFont


def load_font(fontfile, size):
    return ImageFont.truetype(fontfile, size)


def measure(font, text):
    """Return (width, height) in pixels for a single line of text."""
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def wrap_text(font, text, max_width):
    """Greedy word-wrap so each line fits within max_width pixels."""
    words = text.split()
    if not words:
        return []
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        tw, _ = measure(font, trial)
        if tw <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def escape_drawtext(text):
    """Escape a line of text for safe use inside an ffmpeg drawtext value.

    Apostrophes are swapped for a typographic quote rather than escaped,
    since backslash-escaping a single quote inside an already-single-quoted
    ffmpeg filter argument is unreliable across ffmpeg versions. This keeps
    captions readable while avoiding filter-graph parse errors.
    """
    text = text.replace("\\", "\\\\")
    text = text.replace(":", "\\:")
    text = text.replace("'", "’")
    # NOTE: '%' is left as a literal character. drawtext filters are built with
    # expansion=none (see build_video.py), which disables ffmpeg's %{...} text
    # expansion — otherwise a bare '%' triggers a "Stray %" parse warning and
    # that drawtext instance silently renders no text at all.
    return text
