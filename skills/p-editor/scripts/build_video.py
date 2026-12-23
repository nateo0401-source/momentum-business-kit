#!/usr/bin/env python3
"""
P-editor video builder.

Renders one finished vertical (or square) MP4 from a sequence of video clips
and/or still images, with optional burned-in captions and background music.
All the fiddly ffmpeg filter-graph and text-escaping work lives here so the
caller only needs to describe *what* the post should contain, not *how*
ffmpeg builds it.

Usage:
    python3 build_video.py spec.json

See ../SKILL.md ("Video spec format") for the full JSON schema. Minimal shape:

{
  "output": "/tmp/out.mp4",
  "width": 1080, "height": 1920,
  "items": [
    {"type": "video", "path": "/tmp/clip1.mp4", "trim_start": 1.0, "trim_end": 9.0,
     "keep_audio": true, "caption": {"text": "Fresh dough, every morning", "position": "bottom"}},
    {"type": "image", "path": "/tmp/photo.jpg", "duration": 2.5}
  ],
  "music": {"path": "/tmp/song.mp3", "volume": 0.35}
}
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import load_font, wrap_text, measure, escape_drawtext

DEFAULT_FONT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "DejaVuSans-Bold.ttf"
)


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.stderr.write("ffmpeg command failed:\n" + " ".join(cmd) + "\n")
        sys.stderr.write(result.stderr[-4000:] + "\n")
        raise SystemExit(1)


def caption_filters(caption, width, height, fontfile):
    """Build a list of ffmpeg drawtext (and optional drawbox) filter strings
    for one caption, pre-wrapped and pre-centered using real font metrics."""
    text = caption["text"].strip()
    if not text:
        return []
    fontsize = caption.get("fontsize", max(36, width // 16))
    position = caption.get("position", "bottom")
    style = caption.get("style", "outline")  # outline | yellow | blackbar

    font = load_font(fontfile, fontsize)
    max_w = width * 0.86
    lines = wrap_text(font, text, max_w)
    if not lines:
        return []
    line_height = fontsize * 1.3
    total_h = line_height * len(lines)

    if position == "top":
        y0 = height * 0.08
    elif position == "center":
        y0 = (height - total_h) / 2
    else:  # bottom
        y0 = height - height * 0.10 - total_h

    filters = []
    if style == "blackbar":
        max_line_w = max(measure(font, line)[0] for line in lines)
        pad_x, pad_y = fontsize * 0.7, fontsize * 0.4
        bar_w = min(width * 0.94, max_line_w + pad_x * 2)
        bar_h = total_h + pad_y * 2
        bar_x = (width - bar_w) / 2
        bar_y = y0 - pad_y
        filters.append(
            f"drawbox=x={bar_x}:y={bar_y}:w={bar_w}:h={bar_h}:color=black@0.55:t=fill"
        )

    for i, line in enumerate(lines):
        lw, _ = measure(font, line)
        x = (width - lw) / 2
        y = y0 + i * line_height
        safe = escape_drawtext(line)
        if style == "yellow":
            style_args = "fontcolor=0xFFD400:borderw=6:bordercolor=black@0.9"
        elif style == "blackbar":
            style_args = "fontcolor=white"
        else:  # outline (default) - readable on any background
            style_args = "fontcolor=white:borderw=6:bordercolor=black@0.9"
        filters.append(
            f"drawtext=fontfile='{fontfile}':text='{safe}':fontsize={fontsize}"
            f":x={x}:y={y}:expansion=none:{style_args}"
        )
    return filters


def build_segment(item, index, width, height, fps, fontfile, workdir):
    seg_out = os.path.join(workdir, f"seg{index:03d}.mp4")
    vf_parts = [
        f"scale={width}:{height}:force_original_aspect_ratio=increase",
        f"crop={width}:{height}",
        "setsar=1",
    ]
    cap = item.get("caption")
    if cap:
        vf_parts += caption_filters(cap, width, height, fontfile)
    vf = ",".join(vf_parts)

    keep_audio = item.get("keep_audio", True)

    if item["type"] == "video":
        start = float(item.get("trim_start", 0))
        end = item.get("trim_end")
        cmd = ["ffmpeg", "-y", "-ss", str(start), "-i", item["path"]]
        if end is not None:
            cmd += ["-t", str(max(0.1, float(end) - start))]
        cmd += ["-vf", vf, "-r", str(fps)]
        if keep_audio:
            cmd += ["-c:a", "aac", "-ar", "44100", "-ac", "2"]
        else:
            cmd += ["-an"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", seg_out]
    elif item["type"] == "image":
        duration = float(item.get("duration", 2.5))
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", str(duration), "-i", item["path"],
            "-f", "lavfi", "-t", str(duration), "-i", "anullsrc=r=44100:cl=stereo",
            "-vf", vf, "-r", str(fps),
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", seg_out,
        ]
    else:
        raise ValueError(f"Unknown item type: {item['type']!r} (expected 'video' or 'image')")

    run(cmd)
    return seg_out


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: build_video.py spec.json")
    with open(sys.argv[1]) as f:
        spec = json.load(f)

    width = spec.get("width", 1080)
    height = spec.get("height", 1920)
    fps = spec.get("fps", 30)
    fontfile = spec.get("fontfile", DEFAULT_FONT)
    items = spec["items"]
    output = spec["output"]
    music = spec.get("music")

    if not items:
        sys.exit("Spec has no items — nothing to build.")

    workdir = tempfile.mkdtemp(prefix="pedit_")
    try:
        segments = [
            build_segment(item, i, width, height, fps, fontfile, workdir)
            for i, item in enumerate(items)
        ]

        concat_list = os.path.join(workdir, "concat.txt")
        with open(concat_list, "w") as f:
            for p in segments:
                f.write(f"file '{p}'\n")

        concatenated = os.path.join(workdir, "concatenated.mp4")
        run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", concatenated,
        ])

        final = concatenated
        if music:
            mixed = os.path.join(workdir, "with_music.mp4")
            volume = music.get("volume", 0.35)
            run([
                "ffmpeg", "-y",
                "-i", concatenated,
                "-stream_loop", "-1", "-i", music["path"],
                "-filter_complex",
                f"[1:a]volume={volume}[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", mixed,
            ])
            final = mixed

        os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
        # +faststart makes the file start playing immediately when uploaded/previewed
        run(["ffmpeg", "-y", "-i", final, "-c", "copy", "-movflags", "+faststart", output])
        print(f"OK: wrote {output}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
