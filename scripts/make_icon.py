"""Gera o ícone "Color iris" do Kolorsync (rebrand 2.0) só com código.

Escreve em assets/: kolorsync.ico, kolorsync_256.png, kolorsync_1024.png e kolorsync.icns.
Corre no CI antes do build (precisa de numpy e Pillow).
Uso: python scripts/make_icon.py [preview]
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
SS = 8

BG = (0x0B, 0x0C, 0x0F)
EDGE = (0x26, 0x2A, 0x33)
PUPIL = (0xF1, 0xF3, 0xF6)
# Começa no topo e segue no sentido dos ponteiros do relógio.
WHEEL = [(0xFF, 0x3D, 0x6E), (0xFF, 0x8A, 0x3D), (0xFF, 0xD2, 0x3D),
         (0x3D, 0xFF, 0xA0), (0x3D, 0xC4, 0xFF), (0x8A, 0x5C, 0xFF)]


def render(size):
    small = size <= 24
    n = size * SS
    u = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) * (100.0 / n)
    y, x = u[0], u[1]
    img = np.zeros((n, n, 4), np.float32)

    # Quadrado com dois cantos cortados (estilo da app).
    d_edge = np.minimum.reduce([x, y, 100 - x, 100 - y,
                                (86 - (x - y)) / np.sqrt(2), (86 - (y - x)) / np.sqrt(2)])
    inside = d_edge >= 0
    img[inside, :3] = BG
    img[inside, 3] = 255
    stroke = 100.0 / size if small else 1.5
    img[inside & (d_edge < stroke), :3] = EDGE

    # Roda de cores com seis setores e intervalos de largura constante.
    r1, r0, pupil = (42, 14, 12) if small else (36, 13, 8)
    gap = max(2.6, 110.0 / size)
    dx, dy = x - 50, y - 50
    r = np.hypot(dx, dy)
    theta = (np.degrees(np.arctan2(dx, -dy)) + 360) % 360
    seg = (theta // 60).astype(int) % 6
    off = np.radians(theta - seg * 60)
    near = np.minimum(np.abs(r * np.sin(off)), np.abs(r * np.sin(np.radians(60) - off)))
    wheel = (r <= r1) & (r >= r0) & (near >= gap / 2) & inside
    for i, col in enumerate(WHEEL):
        img[wheel & (seg == i), :3] = col

    # Pupila quadrada (o "píxel").
    sq = (np.abs(dx) <= pupil / 2) & (np.abs(dy) <= pupil / 2)
    img[sq, :3] = PUPIL

    im = Image.fromarray(img.astype(np.uint8), "RGBA")
    return im.resize((size, size), Image.LANCZOS)


def icon_image(size):
    """Usado por packaging/make_msix.py."""
    return render(size)


def build():
    os.makedirs(ASSETS, exist_ok=True)
    big = render(1024)
    big.save(os.path.join(ASSETS, "kolorsync_1024.png"))
    render(256).save(os.path.join(ASSETS, "kolorsync_256.png"))
    sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
    frames = [render(s) for s in sizes]
    frames[-1].save(os.path.join(ASSETS, "kolorsync.ico"), format="ICO",
                    sizes=[(s, s) for s in sizes], append_images=frames[:-1])
    try:
        big.save(os.path.join(ASSETS, "kolorsync.icns"), format="ICNS")
    except Exception as e:  # o .icns só interessa ao macOS
        print("icns não gerado:", e)
    print("ícone gerado em", ASSETS)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        sizes = [16, 20, 24, 32, 48, 64, 128, 256]
        sheet = Image.new("RGBA", (sum(sizes) + 20 * len(sizes) + 20, 276), (32, 32, 36, 255))
        x = 20
        for s in sizes:
            sheet.alpha_composite(render(s), (x, 10))
            x += s + 20
        sheet.save("/tmp/icon_preview.png")
    else:
        build()
