"""Kolorsync — partes comuns a Windows e macOS (configuração, perfis, ícones em cache)."""
import json
import math
import os
import sys

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

APP_NAME = "Kolorsync"
if IS_MAC:
    CONFIG_DIR = os.path.join(os.path.expanduser("~/Library/Application Support"), APP_NAME)
else:
    CONFIG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_NAME)
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

DEFAULT_PROFILE = {
    "name": "",
    "enabled": True,
    "gamma": 1.0,
    "brightness": 0.0,
    "contrast": 1.0,
    "red": 1.0,
    "green": 1.0,
    "blue": 1.0,
    "vibrance": 50,
    "path": "",
}

ICON_DIR = os.path.join(CONFIG_DIR, "icons")


def resource_path(name):
    """Caminho de um ficheiro incluído (funciona também dentro do .exe/.app do PyInstaller)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class NoSaturation:
    vendor, ok = "", False

    def set_percent(self, pct):
        pass

    def restore(self):
        pass

    def close(self):
        pass


# ---------------------------------------------------------------- config
DESKTOP = "__desktop__"


# limites de cada valor (iguais aos das barras). Valores fora disto num config.json
# editado à mão ou estragado são corrigidos, para nunca deixar o ecrã preto.
LIMITS = {"gamma": (0.3, 2.8), "brightness": (-0.5, 0.5), "contrast": (0.5, 1.5),
          "red": (0.5, 1.5), "green": (0.5, 1.5), "blue": (0.5, 1.5), "vibrance": (50, 100)}


def _clean_profile(p, default_name=""):
    out = dict(DEFAULT_PROFILE, name=default_name)
    if not isinstance(p, dict):
        return out
    for k, (lo, hi) in LIMITS.items():
        v = p.get(k, DEFAULT_PROFILE[k])
        if isinstance(v, bool) or not isinstance(v, (int, float)) or math.isnan(v):  # rejeita texto, bool e NaN
            v = DEFAULT_PROFILE[k]
        out[k] = min(max(v, lo), hi)
    out["vibrance"] = int(round(out["vibrance"]))
    out["enabled"] = bool(p.get("enabled", True))
    out["name"] = str(p.get("name") or default_name)[:80]
    out["path"] = str(p.get("path") or "")
    return out


def load_config():
    cfg = {}
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            cfg = json.load(f)
        if not isinstance(cfg, dict):
            raise ValueError("formato inválido")
    except FileNotFoundError:
        cfg = {}
    except (OSError, ValueError):
        # ficheiro estragado: guarda uma cópia em vez de apagar os perfis sem aviso
        try:
            os.replace(CONFIG_FILE, CONFIG_FILE + ".estragado")
        except OSError:
            pass
        cfg = {}
    raw = cfg.get("profiles") if isinstance(cfg.get("profiles"), dict) else {}
    profiles = {}
    for key, p in raw.items():
        key = str(key).lower()
        if key and "/" not in key and "\\" not in key:
            profiles[key] = _clean_profile(p, os.path.splitext(key)[0].title())
    desk = raw.get(DESKTOP, {"enabled": False})
    profiles[DESKTOP] = _clean_profile(desk, "Ambiente de trabalho")
    profiles[DESKTOP]["name"] = "Ambiente de trabalho"
    return {"profiles": profiles,
            "paused": bool(cfg.get("paused", False)),
            "notify": bool(cfg.get("notify", True))}


def save_config(cfg):
    """Escrita atómica: nunca deixa um config.json meio escrito. Devolve False se falhar."""
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        tmp = CONFIG_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        os.replace(tmp, CONFIG_FILE)
        return True
    except OSError:
        return False


def game_icon(exe, path, extractor):
    """Imagem PIL do ícone do jogo (cache em disco) ou None."""
    safe = "".join(ch for ch in exe if ch.isalnum() or ch in "._- ")[:120] or "icon"
    cached = os.path.join(ICON_DIR, safe + ".png")
    try:
        from PIL import Image
        if os.path.exists(cached):
            return Image.open(cached).copy()
        if path and os.path.exists(path):
            img = extractor(path)
            if img:
                os.makedirs(ICON_DIR, exist_ok=True)
                img.save(cached)
                return img
    except Exception:  # o ícone é só decorativo: nunca deixa a app falhar
        pass
    return None
