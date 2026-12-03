"""Teste rápido da interface (sem ecrã): abre a janela, mexe em tudo e falha se houver algum erro."""
import json
import os
import sys
import tempfile
import traceback

lang = sys.argv[1] if len(sys.argv) > 1 else "en"
os.environ["KOLORSYNC_LANG"] = lang
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["APPDATA"] = tempfile.mkdtemp()
os.environ["HOME"] = os.environ["APPDATA"]
cfg_dir = os.path.join(os.environ["APPDATA"], "Kolorsync")
os.makedirs(cfg_dir)
with open(os.path.join(cfg_dir, "config.json"), "w", encoding="utf-8") as f:
    json.dump({"check_updates": False, "notify": False, "profiles": {"cs2.exe": {"name": "CS2"}}}, f)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import Kolorsync as K  # noqa: E402

errors = []


def hook(*exc):
    traceback.print_exception(*exc)
    errors.append(exc)


sys.excepthook = hook
assert K.LANG == lang, (K.LANG, lang)

app = K.QApplication([])
fonts = K.load_fonts()
if os.path.isdir(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")):
    assert "Inter" in fonts and "Chakra Petch" in fonts, fonts
    assert K.FONT == "Inter" and K.DISPLAY == "Chakra Petch"
app.setStyleSheet(K.QSS)
ctrl = K.Controller(app)
app.setQuitOnLastWindowClosed(False)
win = ctrl.window
assert win is not None


def pump():
    for _ in range(5):
        app.processEvents()


def step(fn):
    try:
        fn()
    except Exception:
        hook(*sys.exc_info())
    pump()


pump()
for exe in (K.DESKTOP, "cs2.exe"):
    step(lambda e=exe: win.load_profile(e))
for name in K.PRESETS:
    step(lambda n=name: win.apply_preset(n))
step(lambda: win.sliders["gamma"][0].valueChanged.emit(1.4))
step(lambda: win.preview_sw.setChecked(True))
step(lambda: win.preview_sw.setChecked(False))
step(lambda: win.set_dirty(False))
step(ctrl.core.tick)
for size in ((1000, 650), (1600, 1000), (1120, 720)):
    step(lambda s=size: win.resize(*s))
step(lambda: win.open_add_dialog().close())

# Barra de topo: favoritos como separadores, «Mais», Pausar e Definições.
assert win.selected in win.profile_tabs and win.profile_tabs[win.selected].isChecked()
step(lambda: win.toggle_favorite("cs2.exe"))
step(lambda: win.toggle_favorite("cs2.exe"))
assert ("cs2.exe" in win.cfg["favorites"]) == ("cs2.exe" in K.load_config()["favorites"])
step(lambda: win.toggle_favorite(K.DESKTOP) if K.DESKTOP in win.cfg["favorites"] else None)
step(lambda: win.load_profile("cs2.exe"))
assert "cs2.exe" in win.profile_tabs and K.DESKTOP not in win.profile_tabs
step(lambda: win.toggle_favorite(K.DESKTOP))
assert K.DESKTOP in win.profile_tabs
# Fechar um separador: sai dos favoritos, volta ao Ambiente de trabalho e o perfil fica guardado.
_was_fav = "cs2.exe" in win.cfg["favorites"]
if not _was_fav:
    step(lambda: win.toggle_favorite("cs2.exe"))
step(lambda: win.set_dirty(False))
step(lambda: win.load_profile("cs2.exe"))
assert win.close_tab("cs2.exe")
assert win.selected == K.DESKTOP and "cs2.exe" not in win.cfg["favorites"] and "cs2.exe" not in win.profile_tabs
assert "cs2.exe" in win.cfg["profiles"] and "cs2.exe" not in K.load_config()["favorites"]
assert not win.close_tab(K.DESKTOP)
if _was_fav:
    step(lambda: win.toggle_favorite("cs2.exe"))
step(lambda: win.brand_btn.clicked.emit())
assert win.selected == K.DESKTOP and win.pages.currentIndex() == 0 and win.editor_tabs.currentIndex() == 0
step(win.open_profiles_panel)
step(lambda: win.profile_search.setText("cs"))
assert not win.list_items["cs2.exe"].parentWidget().isHidden()
step(win.profiles_panel.hide)
step(win.open_settings_panel)
step(win.settings_panel.hide)
step(lambda: win.pause_btn.setChecked(True))
assert win.pause_sw.isChecked() and win.cfg["paused"]
step(lambda: win.pause_sw.setChecked(False))
assert not win.pause_btn.isChecked()
# Só no monitor do jogo: ligado por defeito e guardado.
assert win.monitor_only_sw.isChecked() and win.cfg["game_monitor_only"]
step(lambda: win.monitor_only_sw.setChecked(False))
assert K.load_config()["game_monitor_only"] is False
step(lambda: win.monitor_only_sw.setChecked(True))
assert K.load_config()["game_monitor_only"] is True
step(lambda: K.foreground_display() if hasattr(K, "foreground_display") else None)
step(lambda: win.resize(990, 650))
assert win.presets_btn.text() == ""
assert win.editor_row.stacked() and win.editor_aside.maximumWidth() > 1000
step(lambda: win.resize(1400, 800))
assert win.presets_btn.text() == K.t("my_presets")
assert not win.editor_row.stacked() and win.editor_aside.maximumWidth() == 400
step(lambda: win.preview.grab())
step(lambda: win.sliders["gamma"][0].grab())
step(lambda: win.resize(1120, 720))
step(lambda: setattr(win, "_scan", win.open_scan_dialog()))
step(lambda: ctrl.core.toast("Teste", "Notificação de teste"))

# Curva e captura (com uma imagem falsa, sem ecrã real).
from PIL import Image  # noqa: E402
os.makedirs(K.CAPTURE_DIR, exist_ok=True)
Image.new("RGB", (640, 360), (40, 60, 80)).save(K.capture_path("cs2.exe"))
step(lambda: win.load_profile("cs2.exe"))
assert win.capture_view.has_image(), "a captura devia aparecer"
# Tudo grátis: curva e daltonismo disponíveis para todos.
assert not hasattr(win, "curve_lock") and not hasattr(win, "cb_lock") and win.cb_type.isEnabled()
assert not hasattr(K, "is_pro") and not hasattr(K, "FREE_USER_PRESETS")
step(lambda: win.curve_sw.setChecked(True))
for name in K.CURVE_PRESETS:
    step(lambda n=name: win.apply_curve_preset(n))
assert win.curve_title.text() == K.t("curve_preset_cinema") and win.curve_buttons[-1].isChecked()
step(lambda: win.curve_editor.grab())
step(lambda: win.curve_buttons[0].grab())
step(lambda: win.curve_editor.changed.emit([0.0, 0.4, 0.6, 0.8, 1.0]))
assert win.current_values()["curve"] == [0.0, 0.4, 0.6, 0.8, 1.0]
assert win.curve_title.text() == K.t("curve_custom") and not any(b.isChecked() for b in win.curve_buttons)
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
step(win.key_btn.click)
assert win.key_btn.waiting
step(lambda: K.QApplication.sendEvent(win.key_btn, QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier)))
assert not win.key_btn.waiting and win.cfg["capture_key"]["label"] == "F10"
step(win.key_btn.click)
step(lambda: K.QApplication.sendEvent(win.key_btn, QKeyEvent(QEvent.KeyPress, Qt.Key_F9, Qt.ControlModifier)))
assert win.cfg["capture_key"]["vk"] == 0x78 and win.cfg["capture_key"]["mods"] == ["ctrl"], win.cfg["capture_key"]
assert "Ctrl+" in win.cfg["capture_key"]["label"]
assert K.load_config()["capture_key"]["vk"] == 0x78
assert K.clean_capture_key("F12")["vk"] == 0x7B and K.clean_capture_key({"vk": "x"})["label"] == "F10"
step(lambda: ctrl.core.capture("cs2.exe"))
step(win.save)
step(lambda: win.curve_sw.setChecked(False))
step(win.delete_capture)
assert not win.capture_view.has_image()
step(lambda: win.set_dirty(False))

# Leveza: libertar memória e a tecla só vigiada com um jogo com perfil à frente.
step(K.trim_memory)
step(ctrl.core.tick)

# Os meus presets e códigos de partilha (sem diálogos).
assert not win.preset_copy_btn.isEnabled() and win.preset_cards == []
step(lambda: win.save_user_preset("donk cs2"))
assert [p["name"] for p in win.cfg["user_presets"]] == ["donk cs2"]
assert not hasattr(win, "share_lock") and not win.share_stack.isHidden()
code = win.copy_preset_code()
_sent, _got = win.cfg["user_presets"][0]["values"], K.decode_preset(code)[0]
assert all(abs(_sent[k] - _got[k]) <= 0.006 for k in K.LIMITS), (code, _sent, _got)
assert len(code) == len("KS2-XXXX-XXXX-XXXX") or _sent["curve"], code
assert win.cfg["user_presets"][0].get("exe") == win.selected
assert K.decode_preset("KS1-AEAEP-LUAAC-AABAA-AQAAI-AAH77-4DVE3-3CEBJ-HK3XT")[1] == "Rob Run"
assert K.decode_preset(code[:-1] + ("A" if code[-1] != "A" else "B")) is None
step(lambda: win.save_user_preset("Outro", {"gamma": 1.6}))
step(lambda: win.rename_user_preset(1, "DONK CS2", confirm=lambda n: True))
assert [p["name"] for p in win.cfg["user_presets"]] == ["DONK CS2"], win.cfg["user_presets"]
assert win.cfg["user_presets"][0]["values"]["gamma"] == 1.6
step(lambda: win.code_entry.setText(code))
assert win._code and win.code_apply_btn.isEnabled()
step(lambda: win.apply_code(K.DESKTOP))
step(lambda: win.code_entry.setText(K.encode_preset({"gamma": 1.4, "curve": [0, .3, .6, .85, 1]})))
assert win.code_entry.property("state") == "ok" and K.t("preset_code_ok") in win.code_info.text()
assert not win.code_result.isHidden() and win.share_title.text() in [p["name"] for p in win.cfg["user_presets"]]
win._ask_name = lambda default: "novo"
assert win.import_code()
assert [p["name"] for p in K.load_config()["user_presets"]] == ["DONK CS2", "novo"]
step(lambda: win.code_entry.setText("lixo"))
assert not win.code_save_btn.isEnabled() and win.code_entry.property("state") == "bad"
assert win.code_result.isHidden()
step(lambda: win.code_entry.clear())
assert win.code_info.text() == K.t("preset_paste_hint")
step(win.apply_selected_preset)
step(lambda: win.delete_user_preset(0))
step(lambda: win.delete_user_preset(0))
assert win.cfg["user_presets"] == [] and not win.preset_copy_btn.isEnabled()
# Até 20 presets para todos.
for i in range(K.MAX_USER_PRESETS):
    assert win.save_user_preset(f"p{i}")
assert K.MAX_USER_PRESETS == 20 and not win.save_user_preset("a mais")
assert win.preset_info.text() == K.t("preset_limit", n=20)
assert win.save_user_preset("p0", {"gamma": 1.2}), "substituir com a lista cheia deve dar"
while win.cfg["user_presets"]:
    step(lambda: win.delete_user_preset(0))
step(lambda: win.set_dirty(False))

# Página própria dos presets no menu lateral.
step(win.show_presets_page)
assert win.pages.currentIndex() == 1 and win.preset_empty.isVisible() is not None
step(lambda: win.save_user_preset("menu"))
menu = win._target_menu()
assert [a.data() for a in menu.actions() if a.data()] == win._target_order() and win._target_order()[0] == K.DESKTOP
assert win.apply_selected_preset(K.DESKTOP)
assert win.pages.currentIndex() == 0 and win.selected == K.DESKTOP and win.dirty
step(lambda: win.set_dirty(False))
step(lambda: win.select_profile("cs2.exe"))
step(win.show_presets_page)
step(lambda: win.select_profile("cs2.exe"))
# Cartões com a captura do jogo por cima e o gráfico; sem captura, o gráfico em grande.
step(win.show_presets_page)
assert len(win.preset_cards) == 1 and not win.preset_cards[0].thumb.has_image()
assert win.preset_cards[0].graph.height() == 150 or win.preset_cards[0].graph.minimumHeight() == 150
Image.new("RGB", (640, 360), (90, 60, 40)).save(K.capture_path("cs2.exe"))
win.cfg["user_presets"][0]["exe"] = "cs2.exe"
step(win._refresh_presets)
assert win.preset_cards[0].thumb.has_image() and win.preset_cards[0].graph.minimumHeight() == 76
step(lambda: win.preset_cards[0].thumb.grab())
step(lambda: win.preset_cards[0].graph.grab())
step(lambda: win.select_preset(0))
assert win.share_code.text().startswith("KS2-")
assert all(c.minimumWidth() == c.maximumWidth() == win.card_grid.card_width for c in win.preset_cards)
os.remove(K.capture_path("cs2.exe"))
step(lambda: win.select_profile("cs2.exe"))
step(lambda: win.auto_capture_sw.setChecked(True))
assert K.load_config()["auto_capture"] is True
step(lambda: ctrl.core._auto_capture("cs2.exe"))
step(lambda: win.auto_capture_sw.setChecked(False))
assert win.pages.currentIndex() == 0 and win.selected == "cs2.exe"
step(lambda: win.delete_user_preset(0))

# Separador da curva, daltonismo e página dos presets a adaptar-se à largura.
step(lambda: win.show_editor_tab(1))
assert win.editor_tabs.currentIndex() == 1 and win.tab_btns[1].isChecked()
assert win.tab_btns[1].text().startswith(K.t("tab_advanced").upper()) and win.aside_tabs.widget(1).isAncestorOf(win.cb_type) and win.editor_tabs.widget(1).isAncestorOf(win.curve_editor)
assert win.aside_tabs.currentIndex() == 1
step(lambda: win.cb_type.setCurrentData("protan", emit=True))
assert win.cb_level_name.text() == K.t("cb_level_2") and win.dirty
step(lambda: win.cb_level.set_level(3, emit=True))
assert win.cb_level_name.text() == K.t("cb_level_3")
step(lambda: win.cb_level.grab())
step(lambda: win.set_dirty(False))
step(lambda: win.show_editor_tab(0))
for kind in K.COLORBLIND_TYPES:
    for level in (1, 2, 3):
        step(lambda k=kind, lv=level: win.apply_colorblind(k, lv))
assert win.vals["vibrance"] == 95 and win.vals["blue"] > 1
step(win.apply_colorblind)
step(lambda: win.set_dirty(False))
step(win.show_presets_page)
step(lambda: win.resize(980, 640))
for _ in range(5):
    app.processEvents()
assert win.presets_row.stacked(), win.presets_row.width()
assert win.presets_side.maximumWidth() > 1000 and not win.presets_head.stacked()
step(lambda: win.resize(1700, 900))
for _ in range(5):
    app.processEvents()
assert not win.presets_row.stacked(), win.presets_row.width()
assert win.presets_side.maximumWidth() == 320 and win.presets_side.stacked() and not win.presets_head.stacked()
step(lambda: win.resize(1120, 720))
step(lambda: win.select_profile("cs2.exe"))

# Botões de recuar/avançar do rato a navegar entre os menus.
from PySide6.QtCore import QPointF
from PySide6.QtGui import QMouseEvent
def side_button(btn):
    ev = QMouseEvent(QEvent.MouseButtonPress, QPointF(5, 5), QPointF(5, 5), btn, btn, Qt.NoModifier)
    K.QApplication.sendEvent(win.status, ev)
assert win.pages.currentIndex() == 0 and win.selected == "cs2.exe"
step(lambda: side_button(Qt.BackButton))
assert win.pages.currentIndex() == 1, win._nav
step(lambda: side_button(Qt.ForwardButton))
assert win.pages.currentIndex() == 0 and win.selected == "cs2.exe", win._nav
step(lambda: win.show_editor_tab(1))
step(lambda: win.nav_go(-1))
assert win.editor_tabs.currentIndex() == 0
step(lambda: win.nav_go(1))
assert win.editor_tabs.currentIndex() == 1
step(lambda: win.show_editor_tab(0))

# Zona de atualizações com dados falsos (sem rede).
ctrl.update_info = {"version": "99.0.0", "notes": ["Nova funcionalidade", "Correções"],
                    "page": "https://example.invalid", "download": None}
step(win._show_update_card)
step(win.open_updates_dialog)
for state in ("downloading", "ready", "failed", "idle"):
    win.update_state = state
    step(win._render_updates)
ctrl.update_info = {"version": win.version, "notes": [], "page": "", "download": None}
step(win._render_updates)
step(lambda: win._render_updates(failed=True))
win.packaged = True
step(win._render_updates)
win.packaged = False
step(lambda: win._upd_dlg.close())

# Fechar a janela deixa só o núcleo; voltar a abrir cria uma janela nova.
step(win.close)
assert ctrl.window is None, "a janela devia ter sido destruída"
step(ctrl.show_window)
assert ctrl.window is not None
step(ctrl.core.tick)

K.QTimer.singleShot(2500, ctrl.quit)
app.exec()

if errors:
    sys.exit(f"smoke test failed ({lang}): {len(errors)} error(s)")
print(f"smoke test ok ({lang})")
