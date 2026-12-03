import os
import re
import shutil
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from make_icon import icon_image  # noqa: E402

SCALES = {100: 1.0, 125: 1.25, 150: 1.5, 200: 2.0, 400: 4.0}
TARGET_SIZES = [16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256]


def logo(src, size, path, canvas=None):
    img = Image.open(src).convert("RGBA")
    w, h = canvas or (size, size)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    icon = img.resize((size, size), Image.LANCZOS)
    out.paste(icon, ((w - size) // 2, (h - size) // 2), icon)
    out.save(path)


def main(dist_dir, stage_dir):
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        version = f.read().strip()
    # "2.0.0-beta.1" -> "2.0.0.0": a Store só aceita quatro números.
    parts = (re.findall(r"\d+", version.split("-")[0]) + ["0", "0", "0"])[:3]
    msix_version = ".".join(str(int(p)) for p in parts) + ".0"

    if os.path.exists(stage_dir):
        shutil.rmtree(stage_dir)
    shutil.copytree(dist_dir, os.path.join(stage_dir, "Kolorsync"))

    assets = os.path.join(stage_dir, "Assets")
    os.makedirs(assets)
    src = os.path.join(ROOT, "assets", "kolorsync_1024.png")
    logo(src, 50, os.path.join(assets, "StoreLogo.png"))
    logo(src, 44, os.path.join(assets, "Square44x44Logo.png"))
    logo(src, 150, os.path.join(assets, "Square150x150Logo.png"))
    logo(src, 140, os.path.join(assets, "Wide310x150Logo.png"), canvas=(310, 150))
    for scale, k in SCALES.items():
        logo(src, round(50 * k), os.path.join(assets, f"StoreLogo.scale-{scale}.png"))
        logo(src, round(44 * k), os.path.join(assets, f"Square44x44Logo.scale-{scale}.png"))
        logo(src, round(150 * k), os.path.join(assets, f"Square150x150Logo.scale-{scale}.png"))
        logo(src, round(140 * k), os.path.join(assets, f"Wide310x150Logo.scale-{scale}.png"),
             canvas=(round(310 * k), round(150 * k)))
    for size in TARGET_SIZES:
        img = icon_image(size)
        img.save(os.path.join(assets, f"Square44x44Logo.targetsize-{size}.png"))
        img.save(os.path.join(assets, f"Square44x44Logo.targetsize-{size}_altform-unplated.png"))

    with open(os.path.join(ROOT, "packaging", "AppxManifest.xml"), encoding="utf-8") as f:
        manifest = f.read().replace("{VERSION}", msix_version)
    with open(os.path.join(stage_dir, "AppxManifest.xml"), "w", encoding="utf-8") as f:
        f.write(manifest)
    print(f"MSIX {msix_version} preparado em {stage_dir}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
