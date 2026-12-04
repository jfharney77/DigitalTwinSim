#!/usr/bin/env python3
"""Join PNG frames into one looping animated WebP, under a size limit.

    frames_to_webp.py <frames-dir> <out.webp> <ms-per-frame> <max-bytes>

Used by scripts/record_tour.mjs for a tour's signature loop. Quality steps
down until the file fits; if it cannot fit, the script fails and says so.
Needs Pillow with WebP support (see docs/IMAGE_PIPELINE.md for where it is).
"""
import pathlib
import sys

from PIL import Image

frames_dir, out, ms, limit = sys.argv[1], pathlib.Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
frames = [Image.open(p).convert("RGB") for p in sorted(pathlib.Path(frames_dir).glob("*.png"))]
if not frames:
    sys.exit("no frames")
for quality in (80, 65, 50, 35):
    frames[0].save(out, format="WEBP", save_all=True, append_images=frames[1:], duration=ms, loop=0,
                   quality=quality, method=4, minimize_size=True)
    if out.stat().st_size < limit:
        print(f"{len(frames)} frames, quality {quality}, {out.stat().st_size} bytes")
        sys.exit(0)
sys.exit(f"{out.name} is {out.stat().st_size} bytes at quality 35; over the {limit}-byte limit")
