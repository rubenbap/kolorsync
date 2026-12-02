"""Protótipo da interface do Kolorsync em PySide6 (Qt).

Serve para comparar fluidez e memória com a interface atual (CustomTkinter).
Usa os perfis reais e a mesma lógica de cor; o botão "Testar no ecrã" aplica a gama a sério.
"""
import colorsys
import ctypes
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QListWidget, QListWidgetItem, QMainWindow, QPushButton, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget)

import kolorsync_common as K

IS_WIN = sys.platform == "win32"
if IS_WIN:
    import platform_win as P
else:
    P = None

C = {"bg": "#0e0f13", "side": "#14161b", "card": "#1b1e25", "card2": "#22262f", "line": "#2a2f3a",
     "text": "#eceef2", "muted": "#8b90a0", "accent": "#7c5cff", "accent_h": "#6847f5", "ok": "#34d399"}
FONT = "Segoe UI"

PT = K.LANG == "pt"
S = {
    "subtitle": ("Cor por jogo", "Color per game"),
    "add": ("+  Adicionar jogo", "+  Add game"),
    "games": ("OS TEUS JOGOS", "YOUR GAMES"),
    "desktop": ("Ambiente de trabalho", "Desktop"),
    "outside": ("Fora dos jogos", "Outside games"),
    "desktop_sub": ("Aplicado quando não estás num jogo com perfil", "Applied when you're not in a game with a profile"),
    "game_sub": ("Aplicado quando este jogo está em primeiro plano", "Applied when this game is in the foreground"),
    "image": ("Imagem", "Image"), "color": ("Cor", "Color"),
    "gamma": ("Gama", "Gamma"), "brightness": ("Brilho", "Brightness"), "contrast": ("Contraste", "Contrast"),
    "red": ("Vermelho", "Red"), "green": ("Verde", "Green"), "blue": ("Azul", "Blue"),
    "vibrance": ("Saturação", "Saturation"),
    "preview": ("Pré-visualização", "Preview"), "original": ("Original", "Original"),
    "with": ("Com perfil", "With profile"), "test": ("Testar no ecrã agora", "Test on screen now"),
    "presets": ("Predefinições", "Presets"),
    "default": ("Padrão", "Default"), "vivid": ("Vívido", "Vivid"), "visibility": ("Visibilidade", "Visibility"),
    "cinema": ("Cinema", "Cinema"), "night": ("Noite", "Night"), "competitive": ("Competitivo", "Competitive"),
    "monitor": ("Monitor", "Display"), "pause": ("Pausar Kolorsync", "Pause Kolorsync"),
    "notify": ("Notificações", "Notifications"), "reset": ("Repor", "Reset"), "save": ("Guardar", "Save"),
    "saved": ("✓ Guardado", "✓ Saved"), "proto": ("Protótipo PySide6", "PySide6 prototype"),
    "ram": ("memória", "memory"),
}


def tr(key):
    return S[key][0 if PT else 1]


PRESETS = {
    "default": {},
    "vivid": {"contrast": 1.12, "vibrance": 80, "gamma": 1.05},
    "visibility": {"gamma": 1.5, "brightness": 0.04, "contrast": 1.05, "vibrance": 70},
    "cinema": {"gamma": 0.92, "contrast": 1.15, "red": 1.04, "blue": 0.94, "vibrance": 55},
    "night": {"gamma": 0.95, "brightness": -0.05, "blue": 0.8, "green": 0.92},
    "competitive": {"gamma": 1.35, "contrast": 1.1, "vibrance": 100},
}

SLIDERS = {
    "gamma": ("#7c5cff", "#b9a8ff", "{:.2f}"), "brightness": ("#f59e0b", "#fcd34d", "{:+.2f}"),
    "contrast": ("#06b6d4", "#67e8f9", "{:.2f}"), "red": ("#dc2626", "#f87171", "{:.2f}"),
    "green": ("#16a34a", "#a3e635", "{:.2f}"), "blue": ("#2563eb", "#38bdf8", "{:.2f}"),
    "vibrance": ("#7c5cff", "#f472b6", "{:.0f}%"),
}


def curve(p, x):
    out = []
    for mult in (p["red"], p["green"], p["blue"]):
        v = x ** (1.0 / max(p["gamma"], 0.05))
        v = (v - 0.5) * p["contrast"] + 0.5 + p["brightness"]
        out.append(min(max(v * mult, 0.0), 1.0))
    return out


def adjust(p, rgb):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    s = min(s * (1 + (p["vibrance"] - 50) / 50 * 0.8), 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return [curve(p, r)[0], curve(p, g)[1], curve(p, b)[2]]


def memory_mb():
    if not IS_WIN:
        return 0.0

    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                    ("PrivateUsage", ctypes.c_size_t)]
    pmc = PMC()
    pmc.cb = ctypes.sizeof(pmc)
    k32 = ctypes.WinDLL("kernel32")
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi = ctypes.WinDLL("psapi")
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
        return pmc.PrivateUsage / 1048576
    return 0.0


class GradientSlider(QWidget):
    valueChanged = Signal(float)

    def __init__(self, lo, hi, c1, c2, step=0.01):
        super().__init__()
        self.lo, self.hi, self.step = lo, hi, step
        self.c1, self.c2 = QColor(c1), QColor(c2)
        self._value = lo
        self.setFixedHeight(30)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)

    def value(self):
        return self._value

    def setValue(self, v, emit=False):
        v = min(max(round(v / self.step) * self.step, self.lo), self.hi)
        if abs(v - self._value) > 1e-9:
            self._value = v
            self.update()
            if emit:
                self.valueChanged.emit(v)

    def _x(self):
        pad = 10
        span = self.width() - 2 * pad
        return pad + span * (self._value - self.lo) / (self.hi - self.lo), pad, span

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        x, pad, span = self._x()
        cy, th = self.height() / 2, 8
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(C["line"]))
        p.drawRoundedRect(QRectF(pad - th / 2, cy - th / 2, span + th, th), th / 2, th / 2)
        grad = QLinearGradient(pad, 0, pad + span, 0)
        grad.setColorAt(0, self.c1)
        grad.setColorAt(1, self.c2)
        glow = QColor(self.c2)
        glow.setAlpha(45)
        p.setBrush(glow)
        p.drawRoundedRect(QRectF(pad - th, cy - th, x - pad + 2 * th, 2 * th), th, th)
        p.setBrush(grad)
        p.drawRoundedRect(QRectF(pad - th / 2, cy - th / 2, x - pad + th, th), th / 2, th / 2)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawEllipse(QPointF(x, cy + 1.5), 10, 10)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(x, cy), 9, 9)
        f = (self._value - self.lo) / (self.hi - self.lo)
        dot = QColor(int(self.c1.red() + (self.c2.red() - self.c1.red()) * f),
                     int(self.c1.green() + (self.c2.green() - self.c1.green()) * f),
                     int(self.c1.blue() + (self.c2.blue() - self.c1.blue()) * f))
        p.setBrush(dot)
        p.drawEllipse(QPointF(x, cy), 3.5, 3.5)

    def _from_mouse(self, e):
        _x, pad, span = self._x()
        f = (e.position().x() - pad) / max(span, 1)
        self.setValue(self.lo + f * (self.hi - self.lo), emit=True)

    def mousePressEvent(self, e):
        self._from_mouse(e)

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self._from_mouse(e)

    def wheelEvent(self, e):
        steps = 1 if e.angleDelta().y() > 0 else -1
        self.setValue(self._value + steps * self.step * (5 if self.step < 1 else 1), emit=True)


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.profile = dict(K.DEFAULT_PROFILE)
        self.setMinimumHeight(150)

    def set_profile(self, p):
        self.profile = dict(p)
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, n = self.width(), 48
        rows = [("gray", False), ("gray", True), ("hue", False), ("hue", True)]
        h, gap = 30, 4
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, len(rows) * (h + gap) - gap), 6, 6)
        p.setClipPath(clip)
        for r, (kind, with_profile) in enumerate(rows):
            y = r * (h + gap)
            for i in range(n):
                x = i / (n - 1)
                rgb = [x, x, x] if kind == "gray" else list(colorsys.hsv_to_rgb(x * 0.92, 0.85, 0.95))
                if with_profile:
                    rgb = adjust(self.profile, rgb) if kind == "hue" else curve(self.profile, x)
                p.fillRect(QRectF(w * i / n, y, w / n + 1, h), QColor.fromRgbF(*rgb))
            if kind == "gray":
                label = tr("with") if with_profile else tr("original")
                p.fillRect(QRectF(0, y, 92, h), QColor(0, 0, 0, 200))
                p.setPen(QColor("#ffffff"))
                p.setFont(QFont(FONT, 9, QFont.Bold))
                p.drawText(QRectF(8, y, 84, h), Qt.AlignVCenter | Qt.AlignLeft, label)


def card(title=None):
    frame = QFrame()
    frame.setObjectName("card")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(4)
    if title:
        lab = QLabel(title)
        lab.setObjectName("cardTitle")
        lay.addWidget(lab)
    return frame, lay


class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kolorsync — " + tr("proto"))
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)
        self.cfg = K.load_config()
        self.current = K.DESKTOP
        self.profile = dict(self.cfg["profiles"].get(K.DESKTOP, K.DEFAULT_PROFILE))
        self.sliders, self.values = {}, {}
        self.apply_timer = QTimer(self)
        self.apply_timer.setSingleShot(True)
        self.apply_timer.setInterval(30)
        self.apply_timer.timeout.connect(self._apply_screen)

        root = QWidget()
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self._sidebar())
        h.addWidget(self._main(), 1)
        self._load(K.DESKTOP)

        self.mem_timer = QTimer(self)
        self.mem_timer.timeout.connect(self._update_mem)
        self.mem_timer.start(1000)
        self._update_mem()

    # ---------- sidebar ----------
    def _sidebar(self):
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(290)
        v = QVBoxLayout(side)
        v.setContentsMargins(18, 22, 18, 16)
        v.setSpacing(10)
        title = QLabel("Kolorsync")
        title.setObjectName("logo")
        sub = QLabel(tr("subtitle"))
        sub.setObjectName("muted")
        v.addWidget(title)
        v.addWidget(sub)
        v.addSpacing(8)
        add = QPushButton(tr("add"))
        add.setObjectName("primary")
        add.setFixedHeight(42)
        add.setEnabled(False)
        add.setToolTip("Protótipo: ainda não disponível" if PT else "Prototype: not available yet")
        v.addWidget(add)
        v.addSpacing(6)
        lab = QLabel(tr("games"))
        lab.setObjectName("section")
        v.addWidget(lab)
        self.list = QListWidget()
        self.list.setObjectName("games")
        self._fill_list()
        self.list.currentItemChanged.connect(lambda cur, _prev: cur and self._load(cur.data(Qt.UserRole)))
        v.addWidget(self.list, 1)

        mon, ml = card()
        row = QHBoxLayout()
        t = QLabel(tr("monitor"))
        t.setObjectName("cardTitle")
        row.addWidget(t)
        row.addStretch()
        hzl = QLabel("—")
        hzl.setObjectName("hz")
        row.addWidget(hzl)
        ml.addLayout(row)
        if P:
            try:
                mons = P.list_monitors()
            except Exception:
                mons = []
            if mons:
                hzl.setText(f"{mons[0]['hz']} Hz")
                info = QLabel(mons[0]["label"])
                info.setObjectName("muted")
                ml.addWidget(info)
        v.addWidget(mon)

        sw, sl = card()
        for key, on in (("pause", self.cfg.get("paused", False)), ("notify", self.cfg.get("notify", True))):
            cb = QCheckBox(tr(key))
            cb.setChecked(bool(on))
            sl.addWidget(cb)
        ver = QLabel(f"{tr('proto')} · v{self._version()}")
        ver.setObjectName("muted")
        sl.addWidget(ver)
        v.addWidget(sw)
        return side

    def _version(self):
        for name in (os.path.join("assets", "VERSION"), "VERSION"):
            try:
                with open(K.resource_path(name), encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                pass
        return "?"

    def _fill_list(self):
        self.list.clear()
        entries = [(K.DESKTOP, tr("desktop"), tr("outside"))]
        games = sorted((e for e in self.cfg["profiles"] if e != K.DESKTOP),
                       key=lambda x: self.cfg["profiles"][x]["name"].lower())
        entries += [(e, self.cfg["profiles"][e]["name"] or e, e) for e in games]
        for exe, name, sub in entries:
            it = QListWidgetItem(f"{name}\n{sub}")
            it.setData(Qt.UserRole, exe)
            self.list.addItem(it)
        self.list.setCurrentRow(0)

    # ---------- main ----------
    def _main(self):
        main = QWidget()
        main.setObjectName("main")
        v = QVBoxLayout(main)
        v.setContentsMargins(26, 24, 26, 14)
        v.setSpacing(14)

        head = QHBoxLayout()
        tv = QVBoxLayout()
        self.title = QLabel()
        self.title.setObjectName("title")
        self.subtitle = QLabel()
        self.subtitle.setObjectName("muted")
        tv.addWidget(self.title)
        tv.addWidget(self.subtitle)
        head.addLayout(tv)
        head.addStretch()
        self.enabled = QCheckBox("Perfil ativo" if PT else "Profile on")
        self.enabled.toggled.connect(self._changed)
        head.addWidget(self.enabled)
        v.addLayout(head)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("main")
        grid = QGridLayout(body)
        grid.setContentsMargins(0, 0, 6, 0)
        grid.setSpacing(14)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)

        img, il = card(tr("image"))
        for k in ("gamma", "brightness", "contrast"):
            self._slider_row(il, k)
        grid.addWidget(img, 0, 0)

        col, cl = card(tr("color"))
        for k in ("red", "green", "blue", "vibrance"):
            self._slider_row(cl, k)
        grid.addWidget(col, 1, 0)

        prev, pl = card(tr("preview"))
        self.preview = Preview()
        pl.addWidget(self.preview)
        self.test = QCheckBox(tr("test"))
        self.test.toggled.connect(self._test_toggled)
        pl.addWidget(self.test)
        pl.addStretch()
        grid.addWidget(prev, 0, 1)

        pre, prl = card(tr("presets"))
        pg = QGridLayout()
        pg.setSpacing(8)
        for i, name in enumerate(PRESETS):
            b = QPushButton(tr(name))
            b.setObjectName("preset")
            b.setFixedHeight(36)
            b.clicked.connect(lambda _=False, n=name: self._preset(n))
            pg.addWidget(b, i // 2, i % 2)
        prl.addLayout(pg)
        prl.addStretch()
        grid.addWidget(pre, 1, 1)
        grid.setRowStretch(2, 1)
        scroll.setWidget(body)
        v.addWidget(scroll, 1)

        foot = QFrame()
        foot.setObjectName("card")
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(18, 10, 12, 10)
        self.status = QLabel()
        self.status.setObjectName("muted")
        fl.addWidget(self.status, 1)
        reset = QPushButton(tr("reset"))
        reset.setObjectName("secondary")
        reset.clicked.connect(lambda: self._preset("default"))
        self.save_btn = QPushButton(tr("save"))
        self.save_btn.setObjectName("primary")
        self.save_btn.clicked.connect(self._save)
        for b in (reset, self.save_btn):
            b.setFixedHeight(38)
            b.setMinimumWidth(110)
            fl.addWidget(b)
        v.addWidget(foot)
        return main

    def _slider_row(self, lay, key):
        c1, c2, fmt = SLIDERS[key]
        lo, hi = K.LIMITS[key]
        row = QHBoxLayout()
        name = QLabel(tr(key))
        name.setObjectName("muted")
        val = QLabel()
        val.setObjectName("value")
        row.addWidget(name)
        row.addStretch()
        row.addWidget(val)
        lay.addSpacing(6)
        lay.addLayout(row)
        s = GradientSlider(lo, hi, c1, c2, step=1 if key == "vibrance" else 0.01)
        s.valueChanged.connect(lambda v, k=key: self._slider_moved(k, v))
        lay.addWidget(s)
        self.sliders[key], self.values[key] = s, (val, fmt)

    # ---------- behaviour ----------
    def _load(self, exe):
        self.current = exe
        self.profile = dict(self.cfg["profiles"].get(exe) or dict(K.DEFAULT_PROFILE))
        desktop = exe == K.DESKTOP
        self.title.setText(tr("desktop") if desktop else (self.profile.get("name") or exe))
        self.subtitle.setText(tr("desktop_sub") if desktop else tr("game_sub"))
        self.enabled.blockSignals(True)
        self.enabled.setChecked(bool(self.profile.get("enabled", True)))
        self.enabled.blockSignals(False)
        self._sync()
        self._set_dirty(False)

    def _sync(self):
        for k, s in self.sliders.items():
            s.setValue(self.profile[k])
            lab, fmt = self.values[k]
            lab.setText(fmt.format(self.profile[k]))
        self.preview.set_profile(self.profile)

    def _slider_moved(self, key, v):
        self.profile[key] = int(round(v)) if key == "vibrance" else v
        lab, fmt = self.values[key]
        lab.setText(fmt.format(self.profile[key]))
        self.preview.set_profile(self.profile)
        self._changed()

    def _preset(self, name):
        self.profile.update({k: K.DEFAULT_PROFILE[k] for k in K.LIMITS})
        self.profile.update(PRESETS[name])
        self._sync()
        self._changed()

    def _changed(self, *_):
        self.profile["enabled"] = self.enabled.isChecked()
        self._set_dirty(True)
        if self.test.isChecked():
            self.apply_timer.start()

    def _set_dirty(self, dirty):
        self.dirty = dirty
        self.save_btn.setText(tr("save") if dirty else tr("saved"))

    def _save(self):
        self.cfg["profiles"][self.current] = dict(self.profile)
        K.save_config(self.cfg)
        self._set_dirty(False)

    def _test_toggled(self, on):
        if not P:
            return
        if on:
            self._apply_screen()
        else:
            P.reset_gamma()

    def _apply_screen(self):
        if P and self.test.isChecked():
            P.apply_gamma(self.profile)

    def _update_mem(self):
        mb = memory_mb()
        self.status.setText(f"● {tr('proto')} · {tr('ram')}: {mb:.0f} MB" if mb else f"● {tr('proto')}")

    def closeEvent(self, e):
        if P:
            P.reset_gamma()
        super().closeEvent(e)


QSS = f"""
* {{ font-family: "{FONT}"; color: {C['text']}; }}
QMainWindow, #main {{ background: {C['bg']}; }}
#side {{ background: {C['side']}; }}
#card {{ background: {C['card']}; border-radius: 14px; }}
#cardTitle {{ font-size: 15px; font-weight: 700; }}
#logo {{ font-size: 22px; font-weight: 800; }}
#title {{ font-size: 26px; font-weight: 800; }}
#muted {{ color: {C['muted']}; font-size: 12px; }}
#section {{ color: {C['muted']}; font-size: 11px; font-weight: 700; }}
#value {{ font-size: 13px; font-weight: 700; }}
#hz {{ color: {C['accent']}; font-size: 18px; font-weight: 800; }}
QPushButton {{ border: none; border-radius: 10px; font-size: 13px; font-weight: 700; padding: 0 14px; }}
#primary {{ background: {C['accent']}; color: white; }}
#primary:hover {{ background: {C['accent_h']}; }}
#primary:disabled {{ background: #3b2f73; color: #b9b2d9; }}
#secondary, #preset {{ background: {C['card2']}; font-weight: 600; }}
#secondary:hover, #preset:hover {{ background: {C['line']}; }}
QListWidget#games {{ background: transparent; border: none; outline: none; font-size: 13px; }}
QListWidget#games::item {{ background: {C['card']}; border-radius: 10px; padding: 10px; margin-bottom: 6px; }}
QListWidget#games::item:selected {{ background: {C['card2']}; border: 1px solid {C['line']}; color: {C['text']}; }}
QCheckBox {{ font-size: 13px; spacing: 10px; padding: 4px 0; }}
QCheckBox::indicator {{ width: 34px; height: 18px; border-radius: 9px; background: {C['line']}; }}
QCheckBox::indicator:checked {{ background: {C['accent']}; }}
QScrollArea {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {C['line']}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {C['card2']}; border: 1px solid {C['line']}; padding: 6px; }}
"""


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(QSS)
    win = Main()
    win.show()
    if "--smoke" in sys.argv:
        def smoke():
            for w, hgt in ((1000, 650), (1400, 900), (1100, 700)):
                win.resize(w, hgt)
                app.processEvents()
            for name in PRESETS:
                win._preset(name)
            win.list.setCurrentRow(0)
            win.sliders["gamma"].setValue(1.4, emit=True)
            app.processEvents()
            print("smoke ok", f"{memory_mb():.0f} MB")
            app.quit()
        QTimer.singleShot(1500, smoke)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
