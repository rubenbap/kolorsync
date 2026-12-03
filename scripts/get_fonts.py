"""Descarrega as fontes da app (Chakra Petch e Inter, licença OFL) do repositório do Google Fonts.

Corre na build do GitHub: as fontes não ficam guardadas no repositório, vêm sempre da fonte oficial.
"""
import os
import sys
import urllib.request

BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FILES = {
    "ChakraPetch-Medium.ttf": "chakrapetch/ChakraPetch-Medium.ttf",
    "ChakraPetch-SemiBold.ttf": "chakrapetch/ChakraPetch-SemiBold.ttf",
    "ChakraPetch-Bold.ttf": "chakrapetch/ChakraPetch-Bold.ttf",
    "ChakraPetch-OFL.txt": "chakrapetch/OFL.txt",
    "Inter.ttf": "inter/Inter%5Bopsz,wght%5D.ttf",
    "Inter-OFL.txt": "inter/OFL.txt",
}


def main():
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")
    os.makedirs(out, exist_ok=True)
    for name, path in FILES.items():
        target = os.path.join(out, name)
        if os.path.isfile(target) and os.path.getsize(target) > 0:
            continue
        with urllib.request.urlopen(BASE + path, timeout=60) as r:
            data = r.read()
        if not data:
            sys.exit(f"vazio: {path}")
        with open(target, "wb") as f:
            f.write(data)
        print(f"{name}: {len(data)} bytes")


if __name__ == "__main__":
    main()
