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

def system_language():
    code = ""
    try:
        if IS_WIN:
            import ctypes
            lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "pt" if (lid & 0x3FF) == 0x16 else "en"
        if IS_MAC:
            import subprocess
            out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"],
                                 capture_output=True, text=True, timeout=2).stdout
            code = out.replace("(", "").replace('"', "").strip().split(",")[0].strip()
        if not code:
            import locale
            code = locale.getlocale()[0] or os.environ.get("LANG", "")
    except Exception:
        pass
    return "pt" if code.lower().startswith("pt") else "en"


LANG = os.environ.get("KOLORSYNC_LANG") if os.environ.get("KOLORSYNC_LANG") in ("pt", "en") else system_language()

STRINGS = {
    "missing_ctk": ("Falta o CustomTkinter. Instala com:  pip install customtkinter pillow",
                    "CustomTkinter is missing. Install it with:  pip install customtkinter pillow"),
    "unsupported_os": ("O Kolorsync funciona em Windows e macOS.", "Kolorsync runs on Windows and macOS."),
    "tagline": ("Cor por jogo", "Color per game"),
    "add_game": ("＋  Adicionar jogo", "＋  Add game"),
    "your_games": ("OS TEUS JOGOS", "YOUR GAMES"),
    "pause": ("Pausar Kolorsync", "Pause Kolorsync"),
    "notifications": ("Notificações", "Notifications"),
    "start_with": ("Iniciar com o {os}", "Start with {os}"),
    "monitor": ("Monitor", "Display"),
    "monitor_label": ("Monitor {n}{main} · {w}×{h}", "Display {n}{main} · {w}×{h}"),
    "main_display": (" (principal)", " (main)"),
    "unavailable": ("Indisponível", "Unavailable"),
    "hz_refused": ("O monitor não aceitou {hz} Hz.", "The display didn't accept {hz} Hz."),
    "hz_keep_title": ("Manter estes Hz?", "Keep this refresh rate?"),
    "hz_now": ("Monitor a {hz} Hz", "Display at {hz} Hz"),
    "hz_countdown": ("Volta a {hz} Hz dentro de {s} s se não confirmares.",
                     "Reverting to {hz} Hz in {s} s unless you confirm."),
    "keep": ("Manter", "Keep"),
    "revert_to": ("Voltar a {hz} Hz", "Revert to {hz} Hz"),
    "no_games": ("Ainda não tens jogos.\nCarrega em «Adicionar jogo».",
                 "No games yet.\nClick “Add game”."),
    "desktop": ("Ambiente de trabalho", "Desktop"),
    "outside_games": ("Fora dos jogos", "Outside games"),
    "live": ("● ao vivo", "● live"),
    "empty_title": ("Cria o teu primeiro perfil", "Create your first profile"),
    "empty_text": ("Escolhe um jogo e afina a cor só para ele.\nQuando sais do jogo, o ecrã volta ao normal.",
                   "Pick a game and tune its colors just for it.\nWhen you leave the game, your screen goes back to normal."),
    "profile_active": ("Perfil ativo", "Profile on"),
    "remove": ("Remover", "Remove"),
    "group_image": ("Imagem", "Image"),
    "group_color": ("Cor", "Color"),
    "gamma": ("Gama", "Gamma"),
    "brightness": ("Brilho", "Brightness"),
    "contrast": ("Contraste", "Contrast"),
    "red": ("Vermelho", "Red"),
    "green": ("Verde", "Green"),
    "blue": ("Azul", "Blue"),
    "vibrance": ("Saturação", "Saturation"),
    "preview": ("Pré-visualização", "Preview"),
    "test_now": ("Testar no ecrã agora", "Test on screen now"),
    "presets": ("Predefinições", "Presets"),
    "preset_default": ("Padrão", "Default"),
    "preset_vivid": ("Vívido", "Vivid"),
    "preset_visibility": ("Visibilidade", "Visibility"),
    "preset_cinema": ("Cinema", "Cinema"),
    "preset_night": ("Noite", "Night"),
    "preset_competitive": ("Competitivo", "Competitive"),
    "saturation_ok": ("Saturação: {vendor} ✓", "Saturation: {vendor} ✓"),
    "sat_no_gpu": ("Saturação: placa não suportada", "Saturation: GPU not supported"),
    "sat_no_mac": ("Saturação: indisponível no macOS", "Saturation: not available on macOS"),
    "reset": ("Repor", "Reset"),
    "save": ("Guardar", "Save"),
    "saved": ("✓ Guardado", "✓ Saved"),
    "tip_gamma": ("Dica: o Windows limita valores extremos de gama. Vê a secção Limitações do README para os desbloquear.",
                  "Tip: Windows limits extreme gamma values. See the Limitations section of the README to unlock them."),
    "applied_when": ("Aplicado quando não estás num jogo com perfil", "Applied when you're not in a game with a profile"),
    "unsaved_switch": ("Tens alterações por guardar neste perfil. Mudar mesmo assim?",
                       "This profile has unsaved changes. Switch anyway?"),
    "self_app": ("Essa é a própria app — escolhe a janela do jogo.", "That's Kolorsync itself — pick the game's window."),
    "remove_confirm": ("Remover o perfil de {exe}?", "Remove the profile for {exe}?"),
    "installed_games": ("Jogos instalados", "Installed games"),
    "searching": ("A procurar em {src}…", "Searching {src}…"),
    "add_selected": ("Adicionar selecionados", "Add selected"),
    "found_games": ("Encontrei {n} jogos. Escolhe os que queres adicionar.",
                    "Found {n} games. Pick the ones you want to add."),
    "no_games_found": ("Não encontrei jogos. Usa «Adicionar jogo» para os juntar à mão.",
                       "No games found. Use “Add game” to add them manually."),
    "already_added": ("já adicionado", "already added"),
    "add_game_title": ("Adicionar jogo", "Add game"),
    "add_game_hint": ("Abre o jogo e escolhe-o na lista, ou usa uma das opções abaixo.",
                      "Open the game and pick it from the list, or use one of the options below."),
    "detect_installed": ("🔍  Detetar jogos instalados ({src})", "🔍  Find installed games ({src})"),
    "detect_5s": ("⏱  Detetar em 5 s", "⏱  Detect in 5 s"),
    "browse_for": ("📁  Procurar {label}", "📁  Browse for {label}"),
    "detecting": ("Muda para o jogo… a detetar em {s} s", "Switch to the game… detecting in {s} s"),
    "choose_game": ("Escolher o jogo", "Choose the game"),
    "save_failed": ("Não foi possível guardar as definições (disco cheio ou sem permissão).",
                    "Couldn't save the settings (disk full or no permission)."),
    "notif_on": ("Notificações ligadas", "Notifications on"),
    "notif_on_sub": ("Vais ver um aviso quando um perfil for ativado", "You'll see a notice when a profile turns on"),
    "autostart_failed": ("Não foi possível alterar o arranque: {err}", "Couldn't change the startup setting: {err}"),
    "original": ("Original", "Original"),
    "with_profile": ("Com perfil", "With profile"),
    "profile_on_toast": ("Perfil de cor ativado", "Color profile on"),
    "paused_status": ("Pausado — o ecrã está com as cores normais", "Paused — your screen has its normal colors"),
    "testing_status": ("A testar o perfil no ecrã", "Testing the profile on screen"),
    "gamma_refused": ("O Windows recusou valores tão extremos — ver a dica em baixo",
                      "Windows refused such extreme values — see the tip below"),
    "applying": ("A aplicar: {name}", "Applying: {name}"),
    "waiting": ("À espera de um jogo · em foco: {exe}", "Waiting for a game · in focus: {exe}"),
    "unsaved_quit": ("Tens alterações por guardar. Sair mesmo assim?", "You have unsaved changes. Quit anyway?"),
    "already_open": ("O Kolorsync já está aberto.", "Kolorsync is already open."),
    "scan_win": ("Steam, Epic, GOG, Riot", "Steam, Epic, GOG, Riot"),
    "scan_mac": ("Steam e Aplicações", "Steam and Applications"),
    "executables": ("Executáveis", "Executables"),
    "applications": ("Aplicações", "Applications"),
    "all_files": ("Todos", "All files"),
    "version_line": ("Versão {v}", "Version {v}"),
    "updates": ("Atualizações", "Updates"),
    "update_available": ("Nova versão disponível", "New version available"),
    "update_card_sub": ("Toca para ver as novidades.", "Tap to see what's new."),
    "see_whats_new": ("Ver novidades", "See what's new"),
    "installed_version": ("Versão instalada", "Installed version"),
    "new_version": ("Nova versão", "New version"),
    "latest_version": ("Versão mais recente", "Latest version"),
    "whats_new": ("Novidades", "What's new"),
    "no_notes": ("Vê as novidades na página da versão.", "See what's new on the release page."),
    "all_versions": ("Ver todas as versões no GitHub", "See all versions on GitHub"),
    "checking": ("A procurar atualizações…", "Checking for updates…"),
    "check_failed": ("Não foi possível verificar agora. Tenta mais tarde.", "Couldn't check right now. Try again later."),
    "check_now": ("Procurar agora", "Check now"),
    "up_to_date": ("Estás na versão mais recente.", "You're on the latest version."),
    "download_install": ("Transferir e instalar", "Download and install"),
    "download_page": ("Abrir transferência", "Open download"),
    "later": ("Mais tarde", "Later"),
    "downloading": ("A transferir Kolorsync {v}…", "Downloading Kolorsync {v}…"),
    "download_hint": ("Podes continuar a usar a app durante a transferência.", "You can keep using the app while it downloads."),
    "download_failed": ("A transferência falhou. Tenta outra vez ou transfere pela página da versão.",
                        "The download failed. Try again or get it from the release page."),
    "ready_restart": ("Pronto. Reinicia para usar a {v}.", "Ready. Restart to use {v}."),
    "restart_now": ("Reiniciar agora", "Restart now"),
    "auto_check": ("Procurar atualizações ao abrir a app", "Check for updates when the app opens"),
    "auto_check_sub": ("Só consulta o GitHub para saber se há versão nova. Não envia nenhum dado teu.",
                       "It only asks GitHub whether there's a new version. None of your data is sent."),
    "store_updates": ("Esta cópia foi instalada pela Microsoft Store, que trata das atualizações sozinha.",
                      "This copy was installed from the Microsoft Store, which keeps it up to date."),
    "open_store": ("Abrir na Microsoft Store", "Open in Microsoft Store"),
    "close": ("Fechar", "Close"),
}


def t(key, **kw):
    pt, en = STRINGS[key]
    text = pt if LANG == "pt" else en
    return text.format(**kw) if kw else text


def resource_path(name):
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


DESKTOP = "__desktop__"


LIMITS = {"gamma": (0.3, 2.8), "brightness": (-0.5, 0.5), "contrast": (0.5, 1.5),
          "red": (0.5, 1.5), "green": (0.5, 1.5), "blue": (0.5, 1.5), "vibrance": (50, 100)}


def _clean_profile(p, default_name=""):
    out = dict(DEFAULT_PROFILE, name=default_name)
    if not isinstance(p, dict):
        return out
    for k, (lo, hi) in LIMITS.items():
        v = p.get(k, DEFAULT_PROFILE[k])
        if isinstance(v, bool) or not isinstance(v, (int, float)) or math.isnan(v):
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
            raise ValueError("invalid format")
    except FileNotFoundError:
        cfg = {}
    except (OSError, ValueError):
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
    profiles[DESKTOP] = _clean_profile(desk, t("desktop"))
    profiles[DESKTOP]["name"] = t("desktop")
    return {"profiles": profiles,
            "paused": bool(cfg.get("paused", False)),
            "notify": bool(cfg.get("notify", True)),
            "check_updates": bool(cfg.get("check_updates", True))}


def save_config(cfg):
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
    except Exception:
        pass
    return None
