import base64
import json
import math
import os
import re
import struct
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
    "curve": None,
    "path": "",
}

ICON_DIR = os.path.join(CONFIG_DIR, "icons")
CAPTURE_DIR = os.path.join(CONFIG_DIR, "captures")
CAPTURE_MODS = ("ctrl", "shift", "alt")
DEFAULT_CAPTURE_KEY = {"vk": 0x79, "mods": [], "label": "F10"}


def clean_capture_key(v):
    """Tecla de captura escolhida pela pessoa: código de tecla do Windows, modificadores e nome."""
    if isinstance(v, str):
        m = re.fullmatch(r"F([1-9]|1[0-9]|2[0-4])", v)
        return {"vk": 0x6F + int(m.group(1)), "mods": [], "label": v} if m else dict(DEFAULT_CAPTURE_KEY)
    if not isinstance(v, dict):
        return dict(DEFAULT_CAPTURE_KEY)
    vk = v.get("vk")
    if isinstance(vk, bool) or not isinstance(vk, int) or not 1 < vk < 255 or vk in (0x10, 0x11, 0x12):
        return dict(DEFAULT_CAPTURE_KEY)
    mods = [m for m in CAPTURE_MODS if m in (v.get("mods") or [])]
    label = v.get("label") if isinstance(v.get("label"), str) else ""
    return {"vk": vk, "mods": mods, "label": label.strip()[:40] or f"#{vk}"}

# Curva de cor: cinco pontos fixos no eixo x, o utilizador mexe na altura de cada um.
CURVE_X = (0.0, 0.25, 0.5, 0.75, 1.0)
CURVE_PRESETS = {
    "linear": [0.0, 0.25, 0.5, 0.75, 1.0],
    "shadows": [0.0, 0.42, 0.64, 0.84, 1.0],
    "competitive": [0.0, 0.32, 0.56, 0.86, 1.0],
    "cinema": [0.02, 0.2, 0.5, 0.8, 0.98],
}


def curve_value(ys, x):
    """Curva suave (Catmull-Rom) que passa pelos cinco pontos."""
    n = len(CURVE_X)
    for i in range(n - 1):
        x1, x2 = CURVE_X[i], CURVE_X[i + 1]
        if x <= x2 or i == n - 2:
            y0, y1, y2, y3 = ys[max(i - 1, 0)], ys[i], ys[i + 1], ys[min(i + 2, n - 1)]
            t = min(max((x - x1) / (x2 - x1), 0.0), 1.0)
            t2, t3 = t * t, t * t * t
            y = 0.5 * (2 * y1 + (-y0 + y2) * t + (2 * y0 - 5 * y1 + 4 * y2 - y3) * t2
                       + (-y0 + 3 * y1 - 3 * y2 + y3) * t3)
            return min(max(y, 0.0), 1.0)
    return x


def tone(p, x):
    """Tom base de um valor 0-1: a curva, se estiver ligada, ou a gama."""
    ys = p.get("curve")
    if ys:
        return curve_value(ys, x)
    return x ** (1.0 / max(p["gamma"], 0.05))


def transfer(p, x):
    """Valor final (r, g, b) de um tom 0-1, com curva/gama, contraste, brilho e RGB."""
    v = (tone(p, x) - 0.5) * p["contrast"] + 0.5 + p["brightness"]
    return [min(max(v * m, 0.0), 1.0) for m in (p["red"], p["green"], p["blue"])]


def _clean_curve(c):
    if not isinstance(c, (list, tuple)) or len(c) != len(CURVE_X):
        return None
    out = []
    for v in c:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or math.isnan(v):
            return None
        out.append(min(max(float(v), 0.0), 1.0))
    for i in range(1, len(out)):
        out[i] = max(out[i], out[i - 1])
    return out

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
    "missing_qt": ("Falta o PySide6. Instala com:  pip install PySide6-Essentials pillow",
                   "PySide6 is missing. Install it with:  pip install PySide6-Essentials pillow"),
    "unsupported_os": ("O Kolorsync funciona em Windows e macOS.", "Kolorsync runs on Windows and macOS."),
    "tagline": ("Cor por jogo", "Color per game"),
    "add_game": ("＋  Adicionar jogo", "＋  Add game"),
    "game_monitor_only": ("Só no monitor do jogo", "Only on the game's display"),
    "game_monitor_only_tip": ("Com vários monitores, as cores do jogo mudam só no ecrã onde ele está.",
                              "With several displays, the game's colors only change on the screen it's on."),
    "close_tab": ("Fechar separador (o perfil continua em «Mais»)", "Close tab (the profile stays in “More”)"),
    "go_home": ("Voltar ao início (Ambiente de trabalho)", "Back to start (Desktop)"),
    "your_games": ("PERFIS", "PROFILES"),
    "more_profiles": ("Mais", "More"),
    "search_profile": ("Procurar perfil", "Search profile"),
    "favorites_head": ("★ Favoritos · ficam no topo", "★ Favorites · shown at the top"),
    "other_profiles": ("Outros perfis", "Other profiles"),
    "fav_hint": ("Toca na estrela para pôr ou tirar dos favoritos.", "Tap the star to add or remove a favorite."),
    "fav_add": ("Pôr nos favoritos", "Add to favorites"),
    "fav_remove": ("Tirar dos favoritos", "Remove from favorites"),
    "settings": ("Definições", "Settings"),
    "pause_short": ("Pausar", "Pause"),
    "paused_short": ("Em pausa", "Paused"),
    "general": ("GERAL", "GENERAL"),
    "update_short": ("Nova versão", "New version"),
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
    "version_line": ("v{v}", "v{v}"),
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
    "tray_open": ("Abrir o Kolorsync", "Open Kolorsync"),
    "tray_quit": ("Sair", "Quit"),
    "tray_hint": ("O Kolorsync continua a funcionar", "Kolorsync keeps running"),
    "tray_hint_sub": ("Está no ícone junto ao relógio", "It's in the icon next to the clock"),
    "unsaved_close": ("Tens alterações por guardar. Fechar mesmo assim?", "You have unsaved changes. Close anyway?"),
    "curve_title": ("Curva", "Curve"),
    "curve_use": ("Usar curva em vez da gama", "Use a curve instead of gamma"),
    "curve_preset_linear": ("Normal", "Normal"),
    "curve_preset_shadows": ("Sombras visíveis", "Visible shadows"),
    "curve_preset_competitive": ("Contraste competitivo", "Competitive contrast"),
    "curve_preset_cinema": ("Cinema", "Cinema"),
    "curve_axis": ("sombras · tons médios · luzes", "shadows · midtones · highlights"),
    "gamma_by_curve": ("curva", "curve"),
    "curve_hint_title": ("Ainda sem imagem deste jogo", "No image of this game yet"),
    "curve_hint_text": ("Abre {game} e carrega em {key} para tirar uma captura. Depois afinas a curva aqui com a imagem do teu jogo.",
                        "Open {game} and press {key} to take a capture. Then tune the curve here on an image of your game."),
    "curve_hint_desktop": ("Carrega em {key} com o ambiente de trabalho à frente para tirar uma captura.",
                           "Press {key} with your desktop in front to take a capture."),
    "capture_local": ("As capturas ficam só no teu PC.", "Captures stay on your PC."),
    "capture_new": ("Nova captura", "New capture"),
    "capture_delete": ("Apagar", "Delete"),
    "capture_key": ("Tecla de captura", "Capture key"),
    "capture_key_note": ("Clica no botão e carrega na tecla, combinação (ex.: Ctrl+F10) ou botão lateral do rato que queres usar. Esc cancela. Escolhe uma que o jogo não use.",
                         "Click the button and press the key, combination (e.g. Ctrl+F10) or side mouse button you want to use. Esc cancels. Pick one the game doesn't use."),
    "my_presets": ("Os meus presets", "My presets"),
    "my_presets_empty": ("Ainda não guardaste nenhum preset", "No saved presets yet"),
    "my_presets_sub": ("Guardar e partilhar", "Save and share"),
    "my_presets_intro": ("Os teus looks guardados, vistos sobre a captura do jogo escolhido. Aplica num clique ou partilha com um código.",
                         "Your saved looks, shown on a capture of the chosen game. Apply in one click or share with a code."),
    "my_presets_empty_hint": ("Abre um jogo, ajusta as cores e carrega em «Guardar o atual como preset» nas Predefinições.",
                              "Open a game, adjust the colors and press “Save current as preset” under Presets."),
    "preset_apply_to": ("Aplicar em", "Apply to"),
    "preset_save_short": ("Guardar o atual", "Save current"),
    "preset_new": ("+ Novo preset", "+ New preset"),
    "preset_count": ("{n} de {max}", "{n} of {max}"),
    "preset_more": ("Mais opções", "More options"),
    "preset_apply_btn": ("Aplicar a {game}", "Apply to {game}"),
    "preset_share_title": ("Partilhar {name}", "Share {name}"),
    "preset_receive": ("IMPORTAR", "IMPORT"),
    "preset_receive_title": ("Tens um código de um amigo?", "Got a code from a friend?"),
    "preset_code_ok": ("✓ Código válido", "✓ Valid code"),
    "preset_try": ("Experimentar", "Try it"),
    "preset_paste_hint": ("Cola o código e vês logo como fica.", "Paste the code to see how it looks."),
    "preset_import_short": ("Guardar", "Save"),
    "curve_section": ("CURVA DE LUMINOSIDADE", "BRIGHTNESS CURVE"),
    "curve_custom": ("Personalizada", "Custom"),
    "curve_off": ("Desligada · usa a gama", "Off · uses gamma"),
    "curve_badge": ("Sombras {value}", "Shadows {value}"),
    "curve_chip_linear": ("Normal", "Normal"),
    "curve_chip_shadows": ("Sombras visíveis", "Visible shadows"),
    "curve_chip_competitive": ("Competitivo", "Competitive"),
    "curve_chip_cinema": ("Cinema", "Cinema"),
    "capture_section": ("ANTES E DEPOIS · A TUA CAPTURA", "BEFORE AND AFTER · YOUR CAPTURE"),
    "capture_key_sub": ("Carrega dentro do jogo para comparar", "Press it in the game to compare"),
    "capture_key_change_short": ("Mudar", "Change"),
    "swatch_caption": ("Faixa de cima: original · de baixo: com o preset", "Top strip: original · bottom: with the preset"),
    "thumb_hint": ("Carrega em F10 no jogo para veres aqui", "Press F10 in the game to see it here"),
    "capture_auto": ("Tirar uma captura sozinho na primeira vez que abro cada jogo",
                     "Take a capture automatically the first time I open each game"),
    "tab_adjust": ("Ajustes", "Adjustments"),
    "preview_section": ("PRÉ-VISUALIZAÇÃO", "PREVIEW"),
    "image_section": ("IMAGEM", "IMAGE"),
    "color_section": ("COR", "COLOR"),
    "preview_hint": ("Ainda sem captura. Carrega {key} no jogo e o antes e depois passa a usar a tua imagem.",
                     "No capture yet. Press {key} in the game and the before and after will use your own image."),
    "cb_short_deutan": ("Verde fraco", "Weak green"),
    "cb_short_protan": ("Vermelho fraco", "Weak red"),
    "cb_short_tritan": ("Azul fraco", "Weak blue"),
    "cb_level_label": ("Grau", "Level"),
    "cb_drag_hint": ("Arrasta para escolher o grau", "Drag to choose the level"),
    "tab_advanced": ("Avançado", "Advanced"),
    "cb_section": ("DALTONISMO", "COLOR BLINDNESS"),
    "cb_heading": ("Realçar as cores que custam a distinguir", "Boost the colors that are hard to tell apart"),
    "cb_title": ("Daltonismo", "Color blindness"),
    "cb_deutan": ("Verde fraco (deuteranomalia)", "Weak green (deuteranomaly)"),
    "cb_protan": ("Vermelho fraco (protanomalia)", "Weak red (protanomaly)"),
    "cb_tritan": ("Azul fraco (tritanomalia)", "Weak blue (tritanomaly)"),
    "cb_level_1": ("Ligeiro", "Mild"),
    "cb_level_2": ("Moderado", "Moderate"),
    "cb_level_3": ("Forte", "Strong"),
    "cb_note": ("Realça as diferenças entre cores; não é uma correção médica. Se o jogo tiver modo daltónico, usa-o também.",
                "Boosts the difference between colors; not a medical correction. If the game has a colorblind mode, use it too."),
    "preset_saved_btn": ("Guardado: {name}", "Saved: {name}"),
    "preset_apply": ("Aplicar", "Apply"),
    "preset_save_current": ("Guardar o atual como preset", "Save current as preset"),
    "preset_rename": ("Mudar nome", "Rename"),
    "preset_delete": ("Apagar", "Delete"),
    "preset_name_title": ("Nome do preset", "Preset name"),
    "preset_name_prompt": ("Dá um nome a este preset (ex.: donk cs2):", "Name this preset (e.g. donk cs2):"),
    "preset_overwrite": ("Já tens um preset chamado «{name}». Substituir?",
                         "You already have a preset called “{name}”. Replace it?"),
    "preset_delete_confirm": ("Apagar o preset «{name}»?", "Delete the preset “{name}”?"),
    "preset_limit": ("Já tens {n} presets, o máximo. Apaga um para guardar outro.",
                     "You already have {n} presets, the maximum. Delete one to save another."),
    "preset_share": ("Partilhar", "Share"),
    "preset_export": ("EXPORTAR", "EXPORT"),
    "preset_pick_target": ("Aplicar em…", "Apply to…"),
    "preset_copy_code": ("Copiar código", "Copy code"),
    "preset_copied": ("Código copiado", "Code copied"),
    "preset_paste": ("KS2-XXXX-XXXX-XXXX", "KS2-XXXX-XXXX-XXXX"),
    "preset_invalid": ("Código inválido", "Invalid code"),
    "preset_import": ("Guardar nos meus presets", "Save to my presets"),
    "preset_imported_name": ("Preset importado", "Imported preset"),
    "preset_share_note": ("O código só leva os valores de cor: nem o nome, nem o jogo, nem a captura.",
                          "The code only carries the color values. Not the name, the game or the capture."),
    "preset_summary": ("Gama {gamma} · brilho {brightness} · contraste {contrast} · saturação {vibrance}%",
                       "Gamma {gamma} · brightness {brightness} · contrast {contrast} · saturation {vibrance}%"),
    "preset_summary_curve": ("Curva · brilho {brightness} · contraste {contrast} · saturação {vibrance}%",
                             "Curve · brightness {brightness} · contrast {contrast} · saturation {vibrance}%"),
    "capture_key_wait": ("Carrega numa tecla…", "Press a key…"),
    "capture_key_change": ("Mudar a tecla de captura", "Change the capture key"),
    "mouse_back": ("Rato 4", "Mouse 4"),
    "mouse_forward": ("Rato 5", "Mouse 5"),
    "capture_how": ("Abre o jogo e carrega em {key}.", "Open the game and press {key}."),
    "capture_saved": ("Captura guardada", "Capture saved"),
    "capture_saved_sub": ("Para {game}", "For {game}"),
    "capture_black": ("A captura saiu preta", "The capture came out black"),
    "capture_black_sub": ("Usa o modo janela sem bordas no jogo", "Use borderless window mode in the game"),
    "original_short": ("Original", "Original"),
    "with_curve_short": ("Com o perfil", "With profile"),
}


def t(_name, /, **kw):
    pt, en = STRINGS[_name]
    text = pt if LANG == "pt" else en
    return text.format(**kw) if kw else text


def is_frozen():
    """Verdadeiro na app compilada (PyInstaller ou Nuitka), falso a correr do código."""
    return bool(getattr(sys, "frozen", False) or "__compiled__" in globals())


def app_exe():
    """Caminho do Kolorsync.exe que a pessoa abriu (no Nuitka onefile, sys.executable fica na pasta temporária)."""
    if "__compiled__" in globals():
        return os.path.abspath(sys.argv[0])
    return sys.executable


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
    out["curve"] = _clean_curve(p.get("curve"))
    return out


# Daltonismo: ajudas por tipo e grau (1 ligeiro, 2 moderado, 3 forte). A rampa de cor só mexe em cada canal
# separado, por isso isto realça as diferenças (mais saturação e contraste, canal fraco reforçado); não é uma
# correção completa como os filtros de cor do Windows, que misturam canais.
COLORBLIND_TYPES = ("deutan", "protan", "tritan")
_CB_STEP = {
    "deutan": {"red": 0.05, "green": -0.04, "blue": 0.05, "contrast": 0.03},
    "protan": {"red": 0.08, "green": -0.02, "blue": 0.04, "contrast": 0.03, "brightness": 0.01},
    "tritan": {"red": 0.03, "green": -0.02, "blue": 0.08, "contrast": 0.03},
}


def colorblind_values(kind, level):
    level = min(max(int(level), 1), 3)
    out = {k: DEFAULT_PROFILE[k] for k in LIMITS}
    for k, d in _CB_STEP.get(kind, {}).items():
        lo, hi = LIMITS[k]
        out[k] = round(min(max(out[k] + d * level, lo), hi), 2)
    out["vibrance"] = (65, 80, 95)[level - 1]
    return out


PRESET_KEYS = tuple(LIMITS) + ("curve",)
MAX_USER_PRESETS = 20


def preset_values(p):
    """Só os valores de cor de um perfil, limpos (o que um preset guarda e partilha)."""
    clean = _clean_profile(p)
    return {k: clean[k] for k in PRESET_KEYS}


def clean_preset_name(name):
    return " ".join(str(name or "").split())[:40]


def _clean_user_presets(raw):
    out, seen = [], set()
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        name = clean_preset_name(item.get("name"))
        if name and name.casefold() not in seen:
            seen.add(name.casefold())
            entry = {"name": name, "values": preset_values(item.get("values"))}
            exe = str(item.get("exe") or "").lower()[:260]
            if exe and "/" not in exe and "\\" not in exe:
                entry["exe"] = exe
            out.append(entry)
        if len(out) >= MAX_USER_PRESETS:
            break
    return out


# Código de partilha KS2: só os valores, com o passo dos controlos (0,01; saturação de 1 em 1), em bits.
# Sem curva cabe em 12 letras (KS2-XXXX-XXXX-XXXX); com curva, 20. O nome não vai no código.
_CODE_ABC = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_CODE_BITS = {"gamma": 8, "brightness": 7, "contrast": 7, "red": 7, "green": 7, "blue": 7, "vibrance": 6}


def _code_step(k):
    return 1 if k == "vibrance" else 0.01


def encode_preset(values, name=""):
    """Código curto para partilhar um preset: só os valores de cor e a curva. Nada sobre o jogo nem o PC."""
    v = preset_values(values)
    curve = v["curve"]
    n, bits = (1 if curve else 0), 1
    for k, (lo, _hi) in LIMITS.items():
        n = (n << _CODE_BITS[k]) | int(round((v[k] - lo) / _code_step(k)))
        bits += _CODE_BITS[k]
    for y in curve or []:
        n = (n << 7) | int(round(y * 100))
        bits += 7
    total = 60 if not curve else 100
    n <<= total - 8 - bits
    n = (n << 8) | (sum(n.to_bytes(13, "big")) * 7 + 3) % 256
    text = "".join(_CODE_ABC[(n >> (total - 5 * (i + 1))) & 31] for i in range(total // 5))
    return "KS2-" + "-".join(text[i:i + 4] for i in range(0, len(text), 4))


def _decode_ks2(text):
    if len(text) not in (12, 20) or any(c not in _CODE_ABC for c in text):
        return None
    total = len(text) * 5
    n = 0
    for c in text:
        n = (n << 5) | _CODE_ABC.index(c)
    body = n >> 8
    if (sum(body.to_bytes(13, "big")) * 7 + 3) % 256 != n & 255:
        return None
    pos = total - 8
    def take(width):
        nonlocal pos
        pos -= width
        return (body >> pos) & ((1 << width) - 1)
    has_curve = take(1)
    if has_curve != (total == 100):
        return None
    values = {}
    for k, (lo, hi) in LIMITS.items():
        x = lo + take(_CODE_BITS[k]) * _code_step(k)
        if x > hi + 1e-6:
            return None
        values[k] = int(round(x)) if k == "vibrance" else round(x, 2)
    values["curve"] = [take(7) / 100 for _ in range(5)] if has_curve else None
    if has_curve and max(values["curve"]) > 1:
        return None
    return preset_values(values), ""


def _decode_ks1(text):
    raw = base64.b32decode(text + "=" * (-len(text) % 8))
    if len(raw) < 3 or raw[0] != 1 or sum(raw[:-1]) % 256 != raw[-1]:
        return None
    pos, values = 2, {}
    for k, (lo, hi) in LIMITS.items():
        (n,) = struct.unpack_from(">H", raw, pos)
        pos += 2
        values[k] = lo + n / 65535 * (hi - lo)
    values = {k: (int(round(x)) if k == "vibrance" else round(x, 2)) for k, x in values.items()}
    values["curve"] = None
    if raw[1] & 1:
        values["curve"] = [round(struct.unpack_from(">H", raw, pos + 2 * i)[0] / 65535, 3) for i in range(5)]
        pos += 10
    size = raw[pos]
    name = raw[pos + 1:pos + 1 + size].decode("utf-8", "ignore")
    if pos + 1 + size != len(raw) - 1:
        return None
    return preset_values(values), clean_preset_name(name)


def decode_preset(code):
    """Lê um código de partilha (KS2, ou o antigo KS1). Devolve (valores, nome) ou None se não for válido."""
    try:
        text = str(code)[:200].upper().strip()
        if text.startswith("KS1"):
            return _decode_ks1(re.sub(r"[^A-Z2-7]", "", text[3:]))
        return _decode_ks2(re.sub(r"[^A-Z2-9]", "", text.removeprefix("KS2")))
    except Exception:
        return None


MAX_FAVORITES = 12


def _clean_favorites(raw, profiles):
    """Perfis que ficam como separadores no topo. Sem lista guardada: o Ambiente de trabalho e o primeiro jogo."""
    if not isinstance(raw, list):
        games = sorted((e for e in profiles if e != DESKTOP), key=lambda e: profiles[e]["name"].lower())
        return [DESKTOP] + games[:1]
    out = []
    for exe in raw:
        exe = str(exe).lower()
        if exe in profiles and exe not in out:
            out.append(exe)
    return out[:MAX_FAVORITES]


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
            "game_monitor_only": bool(cfg.get("game_monitor_only", True)),
            "check_updates": bool(cfg.get("check_updates", True)),
            "tray_hint": bool(cfg.get("tray_hint", False)),
            "auto_capture": bool(cfg.get("auto_capture", False)),
            "user_presets": _clean_user_presets(cfg.get("user_presets")),
            "favorites": _clean_favorites(cfg.get("favorites"), profiles),
            "capture_key": clean_capture_key(cfg.get("capture_key", DEFAULT_CAPTURE_KEY))}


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
