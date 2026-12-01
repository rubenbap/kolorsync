import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
SS = 8
GAP_START, GAP_END = 95.0, 128.0


def ring_color(deg):
    deg = np.asarray(deg, np.float32)
    span = 360 - (GAP_END - GAP_START)
    u = ((deg - GAP_END) % 360) / span
    mid_gap = (GAP_START + GAP_END) / 2
    in_gap = (deg > GAP_START) & (deg < GAP_END)
    u = np.where(in_gap, np.where(deg > mid_gap, 0.0, 1.0), np.clip(u, 0, 1))
    h = (0.76 - 0.98 * u) % 1.0
    k = lambda n: (n + h * 6) % 6
    f = lambda n: 1.0 - 0.72 * np.clip(np.minimum(k(n), 4 - k(n)), 0, 1)
    return np.stack([f(5), f(3), f(1)], -1)


def glyph(size):
    n = size * SS
    c = (n - 1) / 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = xx - c, c - yy
    rad = np.hypot(dx, dy)
    deg = (np.degrees(np.arctan2(dy, dx)) + 360) % 360
    outer = n * 0.47
    width = n * (0.19 if size <= 20 else 0.16 if size <= 32 else 0.14)
    mid = outer - width / 2
    in_gap = (deg > GAP_START) & (deg < GAP_END)
    ring = (rad <= outer) & (rad >= outer - width) & ~in_gap
    for a in (GAP_START, GAP_END):
        px = c + mid * math.cos(math.radians(a))
        py = c - mid * math.sin(math.radians(a))
        ring |= np.hypot(xx - px, yy - py) <= width / 2
    rgb = ring_color(deg)
    img = np.zeros((n, n, 4), np.float32)
    img[..., :3] = rgb
    img[..., 3] = ring
    dot_r = n * (0.15 if size <= 20 else 0.13)
    dot = rad <= dot_r
    img[dot, :3] = 1.0
    img[dot, 3] = 1.0
    if size >= 24:
        core = rad <= dot_r * 0.45
        img[core, :3] = (0.55, 0.38, 1.0)
    im = Image.fromarray((img * 255).astype(np.uint8), "RGBA")
    return im.resize((size, size), Image.LANCZOS)


def tile(size):
    return Image.open(os.path.join(ASSETS, "kolorsync_1024.png")).convert("RGBA").resize((size, size), Image.LANCZOS)


def icon_image(size):
    return glyph(size) if size <= 48 else tile(size)


def build_ico():
    sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
    frames = [icon_image(s) for s in sizes]
    frames[-1].save(os.path.join(ASSETS, "kolorsync.ico"), format="ICO",
                    sizes=[(s, s) for s in sizes], append_images=frames[:-1])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        sizes = [16, 20, 24, 32, 40, 48]
        sheet = Image.new("RGBA", (sum(s * 6 for s in sizes) + 20 * len(sizes), 48 * 6), (32, 32, 36, 255))
        x = 0
        for s in sizes:
            sheet.alpha_composite(glyph(s).resize((s * 6, s * 6), Image.NEAREST), (x, 0))
            x += s * 6 + 20
        sheet.save("/tmp/glyph_preview.png")
    else:
        build_ico()
