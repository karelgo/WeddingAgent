"""Generate the PWA / Apple home-screen icons (rose gradient + white heart).

    uv run --with pillow python frontend/scripts/generate_icons.py

Outputs (consumed automatically by the Next.js App Router + manifest):
  app/icon.png                 favicon
  app/apple-icon.png           apple-touch-icon (180x180)
  public/icon-192.png          manifest icon
  public/icon-512.png          manifest icon
  public/icon-maskable-512.png manifest maskable icon (extra safe-zone padding)
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
TOP = (251, 113, 133)  # rose-400
BOTTOM = (190, 18, 60)  # rose-700


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _heart_points(n=240):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x, -y))
    return pts


def _render(size: int, heart_scale: float) -> Image.Image:
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        d.line([(0, y), (size, y)], fill=_lerp(TOP, BOTTOM, y / max(size - 1, 1)))

    pts = _heart_points()
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    span = max(maxx - minx, maxy - miny)
    scale = size * heart_scale / span
    cx, cy = size / 2, size / 2
    poly = [
        (cx + (x - (minx + maxx) / 2) * scale, cy + (y - (miny + maxy) / 2) * scale)
        for x, y in pts
    ]
    d.polygon(poly, fill=(255, 255, 255))
    return img


def make(size: int, heart_scale: float = 0.6) -> Image.Image:
    # Render at 4x and downsample for smooth edges.
    return _render(size * 4, heart_scale).resize((size, size), Image.LANCZOS)


def main() -> None:
    (ROOT / "public").mkdir(exist_ok=True)
    make(512).save(ROOT / "app" / "icon.png")
    make(180).save(ROOT / "app" / "apple-icon.png")
    make(192).save(ROOT / "public" / "icon-192.png")
    make(512).save(ROOT / "public" / "icon-512.png")
    make(512, heart_scale=0.46).save(ROOT / "public" / "icon-maskable-512.png")
    print("icons written to app/ and public/")


if __name__ == "__main__":
    main()
