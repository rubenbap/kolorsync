import colorsys
import os
import sys
import threading
import webbrowser

from kolorsync_common import t
import kolorsync_update as updater

try:
    from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal, QObject
    from PySide6.QtGui import (QAction, QColor, QCursor, QFont, QFontDatabase, QIcon, QImage, QKeySequence, QLinearGradient,
                               QPainter, QPainterPath, QPalette, QPen, QPixmap)
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import (QAbstractButton, QApplication, QBoxLayout, QCheckBox, QComboBox, QDialog, QFileDialog,
                                   QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMainWindow,
                                   QMenu, QMessageBox, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
                                   QSystemTrayIcon, QToolButton, QVBoxLayout, QWidget)
except ImportError:
    sys.exit(t("missing_qt"))

if sys.platform == "win32":
    from platform_win import *
elif sys.platform == "darwin":
    from platform_mac import *
else:
    sys.exit(t("unsupported_os"))

# Paleta neutra (versão 3): grafite, branco nos destaques e dourado só na estrela dos presets.
C = {
    "bg": "#07080a", "side": "#0a0b0e", "card": "#0f1115", "card2": "#171a20",
    "line": "#232833", "text": "#f1f3f6", "muted": "#8d94a3",
    "accent": "#e8eaee", "accent_h": "#ffffff", "on_accent": "#0a0b0e", "star": "#f5b544",
    "ok": "#22c55e", "warn": "#fbbf24", "bad": "#f87171",
}
FONT = "Segoe UI" if sys.platform == "win32" else ""
DISPLAY = ""  # fonte dos títulos (Chakra Petch), quando vem com a app


def load_fonts():
    """Carrega as fontes que vêm com a app (assets/fonts). Sem elas, fica a fonte do sistema."""
    global FONT, DISPLAY
    folder = resource_path(os.path.join("assets", "fonts"))
    families = set()
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        names = []
    for name in names:
        if name.lower().endswith((".ttf", ".otf")):
            fid = QFontDatabase.addApplicationFont(os.path.join(folder, name))
            if fid >= 0:
                families.update(QFontDatabase.applicationFontFamilies(fid))
    if "Inter" in families:
        FONT = "Inter"
    if "Chakra Petch" in families:
        DISPLAY = "Chakra Petch"
    return sorted(families)

SLIDER_COLORS = {
    "gamma": ["#6b7280", "#e5e7eb"],
    "brightness": ["#6b7280", "#e5e7eb"],
    "contrast": ["#6b7280", "#e5e7eb"],
    "red": ["#dc2626", "#fb7185"],
    "green": ["#16a34a", "#bef264"],
    "blue": ["#2563eb", "#38bdf8"],
    "vibrance": ["#a855f7", "#ec4899", "#fb923c", "#facc15"],
}

GROUPS = [
    (t("group_image"), [("gamma", t("gamma"), 0.3, 2.8, 0.01),
                        ("brightness", t("brightness"), -0.5, 0.5, 0.01),
                        ("contrast", t("contrast"), 0.5, 1.5, 0.01)]),
    (t("group_color"), [("red", t("red"), 0.5, 1.5, 0.01),
                        ("green", t("green"), 0.5, 1.5, 0.01),
                        ("blue", t("blue"), 0.5, 1.5, 0.01),
                        ("vibrance", t("vibrance"), 50, 100, 1)]),
]
STEPS = {k: s for _, rows in GROUPS for k, _l, _a, _b, s in rows}

PRESETS = {
    "default": {},
    "vivid": {"contrast": 1.12, "vibrance": 80, "gamma": 1.05},
    "visibility": {"gamma": 1.5, "brightness": 0.04, "contrast": 1.05, "vibrance": 70},
    "cinema": {"gamma": 0.92, "contrast": 1.15, "red": 1.04, "blue": 0.94, "vibrance": 55},
    "night": {"gamma": 0.95, "brightness": -0.05, "blue": 0.8, "green": 0.92},
    "competitive": {"gamma": 1.35, "contrast": 1.1, "vibrance": 100},
}

SELF_NAMES = {"python.exe", "pythonw.exe", "kolorsync.exe", "kolorsync.app", "python.app", "python", "python3"}


def adjust_rgb(p, rgb):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    s = min(s * (1 + (p["vibrance"] - 50) / 50 * 0.8), 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return [transfer(p, val)[ch] for ch, val in enumerate((r, g, b))]


def capture_path(exe):
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in exe)
    return os.path.join(CAPTURE_DIR, safe + ".png")


def font(size, bold=False, underline=False, display=False):
    """display=True: a fonte dos títulos, em maiúsculas (se a app a trouxer)."""
    if display and DISPLAY:
        f = QFont(DISPLAY)
        f.setCapitalization(QFont.AllUppercase)
        f.setLetterSpacing(QFont.PercentageSpacing, 104)
    else:
        f = QFont(FONT) if FONT else QFont()
    f.setPixelSize(int(size * 1.34))
    f.setBold(bold)
    f.setUnderline(underline)
    return f


def pil_pixmap(img, size):
    if img is None:
        return None
    try:
        img = img.convert("RGBA")
        data = img.tobytes("raw", "RGBA")
        qimg = QImage(data, img.width, img.height, QImage.Format_RGBA8888).copy()
        return QPixmap.fromImage(qimg).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    except Exception:
        return None


def run_bg(parent, fn, done, interval=150):
    """Corre fn numa thread e chama done(resultado) na thread da interface."""
    result = {}

    def work():
        try:
            result["value"] = fn()
        except Exception as e:  # noqa: BLE001
            result["error"] = e

    threading.Thread(target=work, daemon=True).start()
    timer = QTimer(parent)

    def poll():
        if result:
            timer.stop()
            timer.deleteLater()
            done(result)

    timer.timeout.connect(poll)
    timer.start(interval)


def ask(parent, text):
    return QMessageBox.question(parent, APP_NAME, text) == QMessageBox.Yes


def label(text="", size=12, color="text", bold=False, wrap=False, display=False):
    lab = QLabel(text)
    lab.setFont(font(size, bold, display=display))
    lab.setStyleSheet(f"color: {C.get(color, color)}; background: transparent;")
    lab.setWordWrap(wrap)
    return lab


def button(text, kind="primary", height=36, size=13, bold=True, command=None):
    b = QPushButton(text)
    b.setObjectName(kind)
    b.setFixedHeight(height)
    b.setFont(font(size, bold))
    b.setCursor(Qt.PointingHandCursor)
    if command:
        b.clicked.connect(lambda _=False: command())
    return b


class Card(QFrame):
    def __init__(self, title=None, radius=18, color=None, border=None):
        super().__init__()
        self.setObjectName("card")
        css = f"QFrame#card {{ background: {color or C['card']}; border-radius: {radius}px;"
        if border:
            css += f" border: 1px solid {border};"
        self.setStyleSheet(css + " }")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(18, 12, 18, 14)
        self.lay.setSpacing(6)
        if title:
            self.lay.addWidget(label(title, 15, bold=True))


class ClickFrame(QFrame):
    """Área clicável simples (logótipo do topo)."""
    clicked = Signal()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)


class Panel(QFrame):
    """Painel com dois cantos cortados na diagonal (o estilo da versão 3)."""

    CUT = 16

    def __init__(self, margins=(20, 18, 20, 18), spacing=12):
        super().__init__()
        self.setObjectName("panel")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(*margins)
        self.lay.setSpacing(spacing)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h, c = self.width() - 1, self.height() - 1, self.CUT
        path = QPainterPath(QPointF(0.5, 0.5))
        for x, y in ((w - c, 0.5), (w, c), (w, h), (c, h), (0.5, h - c)):
            path.lineTo(QPointF(x, y))
        path.closeSubpath()
        p.setPen(QColor(C["line"]))
        p.setBrush(QColor(C["card"]))
        p.drawPath(path)


def kicker(text, color="muted"):
    return label(text, 11, color, bold=True, display=True)


class ColorChoice(QWidget):
    """Botões de escolha com a cor de cada opção (o escolhido fica tingido dessa cor)."""
    changed = Signal(object)

    def __init__(self, options):
        super().__init__()
        self.setObjectName("transparent")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.buttons = []
        for data, text, color in options:
            b = QPushButton(text)
            b.setCheckable(True)
            b.setFixedHeight(42)
            b.setFont(font(12, True))
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(QIcon(square_pixmap(color, 10)))
            b.setProperty("data", data)
            b.setProperty("tint", color)
            b.clicked.connect(lambda _c=False, d=data: self.setCurrentData(d, emit=True))
            lay.addWidget(b, 1)
            self.buttons.append(b)
        self.setCurrentData(options[0][0])

    def currentData(self):
        return self._data

    def setCurrentData(self, data, emit=False):
        self._data = data
        for b in self.buttons:
            on = b.property("data") == data
            b.setChecked(on)
            c = QColor(b.property("tint"))
            bg = f"rgba({c.red()},{c.green()},{c.blue()},40)" if on else C["card2"]
            border = c.name() if on else f"rgba({c.red()},{c.green()},{c.blue()},70)"
            b.setStyleSheet(f"QPushButton {{ background: {bg}; color: {C['text']}; border: 1px solid {border};"
                            " border-radius: 0; padding: 0 8px; }")
        if emit:
            self.changed.emit(data)


class GradeSlider(QWidget):
    """Barra de arrastar com 3 graus (Ligeiro, Moderado, Forte)."""
    changed = Signal(int)

    def __init__(self, color):
        super().__init__()
        self.color = QColor(color)
        self.level = 2
        self.setFixedHeight(30)
        self.setCursor(Qt.SizeHorCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def currentData(self):
        return self.level

    def setCurrentIndex(self, i):
        self.set_level(i + 1)

    def set_color(self, color):
        self.color = QColor(color)
        self.update()

    def set_level(self, level, emit=False):
        level = min(max(int(level), 1), 3)
        changed = level != self.level
        self.level = level
        self.update()
        if emit and changed:
            self.changed.emit(level)

    def _x(self, level):
        pad = 14
        return pad + (level - 1) / 2 * (self.width() - 2 * pad)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cy = self.height() / 2
        x0, x1, x = self._x(1), self._x(3), self._x(self.level)
        p.fillRect(QRectF(x0, cy - 4, x1 - x0, 8), QColor(C["card2"]))
        p.fillRect(QRectF(x0, cy - 4, x - x0, 8), self.color)
        for lv in (1, 2, 3):
            p.fillRect(QRectF(self._x(lv) - 1, cy - 8, 2, 16), QColor("#3a404c"))
        p.setPen(QPen(self.color, 3))
        p.setBrush(QColor("#ffffff"))
        p.drawRect(QRectF(x - 12, cy - 12, 24, 24))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#6b7280"))
        p.drawRect(QRectF(x - 4, cy - 5, 2, 10))
        p.drawRect(QRectF(x + 2, cy - 5, 2, 10))

    def _pick(self, xpos):
        best = min((1, 2, 3), key=lambda lv: abs(self._x(lv) - xpos))
        self.set_level(best, emit=True)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._pick(e.position().x())

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self._pick(e.position().x())


class ChipGrid(QWidget):
    """Grelha de botões que passa de 6 para 3 colunas quando fica estreita."""

    def __init__(self, items, breakpoint=640):
        super().__init__()
        self.setObjectName("transparent")
        self.items, self.breakpoint, self.cols = items, breakpoint, 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(6)
        self._relayout(6)

    def _relayout(self, cols):
        if cols == self.cols:
            return
        self.cols = cols
        for w in self.items:
            self.grid.removeWidget(w)
        for i, w in enumerate(self.items):
            self.grid.addWidget(w, i // cols, i % cols)

    def resizeEvent(self, e):
        self._relayout(6 if self.width() >= self.breakpoint else 3)
        super().resizeEvent(e)


class GlowSlider(QWidget):
    valueChanged = Signal(float)
    H = 30

    def __init__(self, lo, hi, step, colors):
        super().__init__()
        self.setMinimumWidth(80)
        self.lo, self.hi, self.step = lo, hi, step
        self.colors = [QColor(c) for c in colors]
        self._value, self.enabled = lo, True
        self.setFixedHeight(self.H)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)

    def value(self):
        return self._value

    def set(self, v):
        self._value = min(max(v, self.lo), self.hi)
        self.update()

    def set_enabled(self, on):
        self.enabled = on
        self.setCursor(Qt.PointingHandCursor if on else Qt.ArrowCursor)
        self.update()

    def _gradient(self, x0, x1):
        g = QLinearGradient(x0, 0, x1, 0)
        n = len(self.colors) - 1
        for i, c in enumerate(self.colors):
            g.setColorAt(i / n, c)
        return g

    def _color_at(self, f):
        n = len(self.colors) - 1
        pos = f * n
        k = min(int(pos), n - 1)
        a, b, r = self.colors[k], self.colors[k + 1], pos - k
        return QColor(int(a.red() + (b.red() - a.red()) * r), int(a.green() + (b.green() - a.green()) * r),
                      int(a.blue() + (b.blue() - a.blue()) * r))

    def paintEvent(self, _e):
        """Barra segmentada (como uma barra de vida) com um puxador branco."""
        p = QPainter(self)
        w, h = self.width(), self.height()
        pad, th, cy = h / 2, 10, h / 2
        f = (self._value - self.lo) / (self.hi - self.lo) if self.hi > self.lo else 0
        x = pad + f * (w - 2 * pad)
        seg, gap = 6, 2
        xx = pad
        while xx < w - pad:
            sw = min(seg, w - pad - xx)
            if self.enabled and xx + sw / 2 <= x:
                c = self._color_at(min(max((xx - pad) / max(w - 2 * pad, 1), 0), 1))
            else:
                c = QColor("#1c2028")
            p.fillRect(QRectF(xx, cy - th / 2, sw, th), c)
            xx += seg + gap
        knob = QColor("#ffffff") if self.enabled else QColor("#5a5f6c")
        p.fillRect(QRectF(x - 3, cy - 10, 6, 20), QColor(0, 0, 0, 120))
        p.fillRect(QRectF(x - 2, cy - 9, 4, 18), knob)

    def _from_x(self, xpos):
        pad = self.height() / 2
        f = min(max((xpos - pad) / max(self.width() - 2 * pad, 1), 0), 1)
        v = round(round((self.lo + f * (self.hi - self.lo)) / self.step) * self.step, 4)
        if v != self._value:
            self.set(v)
            self.valueChanged.emit(v)

    def mousePressEvent(self, e):
        if self.enabled and e.button() == Qt.LeftButton:
            self._from_x(e.position().x())

    def mouseMoveEvent(self, e):
        if self.enabled and e.buttons() & Qt.LeftButton:
            self._from_x(e.position().x())


class Switch(QAbstractButton):
    def __init__(self, text, color=None, size=13):
        super().__init__()
        self.setCheckable(True)
        self.setText(text)
        self.setFont(font(size))
        self.color = QColor(color or C["accent"])
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(46 + fm.horizontalAdvance(self.text()) + 4, max(26, fm.height() + 6))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cy = self.height() / 2
        p.setPen(Qt.NoPen)
        on = self.isChecked()
        p.setBrush(self.color if on else QColor("#2a2f3a"))
        p.drawRect(QRectF(0, cy - 10, 38, 20))
        p.setBrush(QColor(C["on_accent"] if on else "#8d94a3"))
        p.drawRect(QRectF(21 if on else 3, cy - 7, 14, 14))
        p.setPen(QColor(C["text"]))
        p.setFont(self.font())
        p.drawText(QRectF(46, 0, self.width() - 46, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.profile = dict(DEFAULT_PROFILE)
        self.setMinimumHeight(150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_profile(self, p):
        self.profile = dict(p)
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        w, n = max(self.width(), 200), 64
        strip = max(26, min(54, (self.height() - 30) / 4))
        bw = w / n
        rows = [(t("original"), lambda x: (x, x, x), False),
                (t("with_profile"), lambda x: (x, x, x), True),
                ("", lambda x: colorsys.hsv_to_rgb(x, 0.85, 0.9), False),
                ("", lambda x: colorsys.hsv_to_rgb(x, 0.85, 0.9), True)]
        y = 0
        p.setFont(font(9, True))
        for i, (text, src, adj) in enumerate(rows):
            h = strip
            for j in range(n):
                rgb = src(j / (n - 1))
                if adj:
                    rgb = adjust_rgb(self.profile, rgb)
                p.fillRect(QRectF(j * bw, y, bw + 1, h), QColor.fromRgbF(*rgb))
            if text:
                p.setPen(QColor("#ffffff"))
                p.drawText(QRectF(8, y, w, h), Qt.AlignVCenter | Qt.AlignLeft, text)
            y += h + (10 if i == 1 else 4)


class Reflow(QWidget):
    """Fila que passa a coluna quando fica estreita (para a janela se adaptar ao tamanho)."""

    def __init__(self, breakpoint, spacing=14, on_change=None):
        super().__init__()
        self.setObjectName("transparent")
        self.breakpoint = breakpoint
        self.on_change = on_change
        self.box = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(spacing)

    def add(self, item, stretch=0):
        if not isinstance(item, QWidget):
            holder = QWidget()
            holder.setObjectName("transparent")
            holder.setLayout(item)
            item = holder
        self.box.addWidget(item, stretch)
        return item

    def stacked(self):
        return self.box.direction() == QBoxLayout.TopToBottom

    def resizeEvent(self, e):
        d = QBoxLayout.TopToBottom if e.size().width() < self.breakpoint else QBoxLayout.LeftToRight
        if self.box.direction() != d:
            self.box.setDirection(d)
            if self.on_change:
                self.on_change(d == QBoxLayout.TopToBottom)
        super().resizeEvent(e)


class KeyButton(QPushButton):
    """Botão que grava a tecla de captura: a pessoa clica e carrega na tecla que quiser."""
    recorded = Signal(dict)
    MODS = ((Qt.ControlModifier, "ctrl", "Ctrl"), (Qt.ShiftModifier, "shift", "Shift"), (Qt.AltModifier, "alt", "Alt"))
    SKIP = tuple(int(k) for k in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr,
                                  Qt.Key_CapsLock))

    def __init__(self, spec):
        super().__init__()
        self.setObjectName("secondary")
        self.setFixedHeight(30)
        self.setMinimumWidth(110)
        self.setFont(font(12, True))
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(t("capture_key_change"))
        self.setFocusPolicy(Qt.StrongFocus)
        self.waiting = False
        self._ate_key = False
        self.set_key(spec)
        self.clicked.connect(self.start)

    def set_key(self, spec):
        self.spec = dict(spec)
        self.waiting = False
        self.setText(self.spec["label"])

    def start(self):
        self.waiting = True
        self.setText(t("capture_key_wait"))
        self.setFocus()

    def cancel(self):
        if self.waiting:
            self.set_key(self.spec)

    @staticmethod
    def _fallback_vk(key):
        if int(Qt.Key_F1) <= key <= int(Qt.Key_F24):
            return 0x70 + (key - int(Qt.Key_F1))
        if int(Qt.Key_A) <= key <= int(Qt.Key_Z) or int(Qt.Key_0) <= key <= int(Qt.Key_9):
            return key
        return 0

    def finish(self, vk, mods, name):
        names = [label for flag, code, label in self.MODS if code in mods]
        spec = clean_capture_key({"vk": vk, "mods": mods, "label": "+".join(names + [name])})
        self.set_key(spec)
        self.recorded.emit(spec)

    def keyPressEvent(self, e):
        if not self.waiting:
            return super().keyPressEvent(e)
        self._ate_key = True
        key = int(e.key())
        if key == int(Qt.Key_Escape):
            return self.cancel()
        if key in self.SKIP:
            return
        vk = e.nativeVirtualKey() or self._fallback_vk(key)
        if not vk or vk in (0x10, 0x11, 0x12, 0x5B, 0x5C):
            return
        mods = [code for flag, code, _ in self.MODS if e.modifiers() & flag]
        name = key_label(vk) or QKeySequence(key).toString(QKeySequence.NativeText) or f"#{vk}"
        self.finish(vk, mods, name)

    def keyReleaseEvent(self, e):
        if self._ate_key:
            self._ate_key = False
            return
        super().keyReleaseEvent(e)

    def mousePressEvent(self, e):
        if self.waiting and e.button() in (Qt.BackButton, Qt.ForwardButton):
            back = e.button() == Qt.BackButton
            return self.finish(0x05 if back else 0x06, [], t("mouse_back" if back else "mouse_forward"))
        if self.waiting and e.button() == Qt.RightButton:
            return self.cancel()
        super().mousePressEvent(e)

    def focusOutEvent(self, e):
        self.cancel()
        super().focusOutEvent(e)


class CurveChip(QPushButton):
    """Botão de uma forma pronta da curva: um desenho pequeno da curva com o nome por baixo."""

    def __init__(self, text, ys):
        super().__init__(text)
        self.ys = ys
        self.setCheckable(True)
        self.setMinimumSize(76, 66)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(font(11, True))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked() and self.isEnabled()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(C["accent"] if on else C["card2"]))
        p.drawRoundedRect(QRectF(self.rect()), 12, 12)
        fg = QColor(C["on_accent"] if on else ("#c3c7d3" if self.isEnabled() else "#5a5f6c"))
        w, h = 38.0, 20.0
        x0, y0 = (self.width() - w) / 2, 10.0
        path = QPainterPath(QPointF(x0, y0 + h - curve_value(self.ys, 0) * h))
        for i in range(1, 25):
            x = i / 24
            path.lineTo(QPointF(x0 + x * w, y0 + h - curve_value(self.ys, x) * h))
        pen = p.pen()
        pen.setColor(fg)
        pen.setWidthF(2.4)
        pen.setStyle(Qt.SolidLine)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.setFont(self.font())
        p.drawText(QRectF(4, y0 + h + 4, self.width() - 8, self.height() - y0 - h - 8),
                   Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self.text())


class CurveEditor(QWidget):
    """Gráfico da curva: cinco pontos que se arrastam na vertical."""
    changed = Signal(list)
    M = 14

    def __init__(self):
        super().__init__()
        self.ys = list(CURVE_PRESETS["linear"])
        self.active = False
        self._drag = -1
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)

    def set_curve(self, ys, active):
        self.ys = list(ys or CURVE_PRESETS["linear"])
        self.active = active
        self.update()

    def _x(self, v):
        return self.M + v * (self.width() - 2 * self.M)

    def _y(self, v):
        return self.height() - self.M - v * (self.height() - 2 * self.M)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#14161b"))
        p.setPen(QColor(C["line"]))
        for i in range(5):
            p.drawLine(QPointF(self._x(i / 4), self._y(0)), QPointF(self._x(i / 4), self._y(1)))
            p.drawLine(QPointF(self._x(0), self._y(i / 4)), QPointF(self._x(1), self._y(i / 4)))
        pen = p.pen()
        pen.setColor(QColor("#4a4f5c"))
        pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.drawLine(QPointF(self._x(0), self._y(0)), QPointF(self._x(1), self._y(1)))
        pts = [QPointF(self._x(i / 80), self._y(curve_value(self.ys, i / 80))) for i in range(81)]
        if self.active:
            fill = QPainterPath(QPointF(self._x(0), self._y(0)))
            for pt in pts:
                fill.lineTo(pt)
            fill.lineTo(QPointF(self._x(1), self._y(0)))
            fill.closeSubpath()
            grad = QLinearGradient(0, self._y(1), 0, self._y(0))
            top, bottom = QColor(C["accent"]), QColor(C["accent"])
            top.setAlphaF(0.45)
            bottom.setAlphaF(0.0)
            grad.setColorAt(0, top)
            grad.setColorAt(1, bottom)
            p.fillPath(fill, grad)
        tone = QLinearGradient(self._x(0), 0, self._x(1), 0)
        tone.setColorAt(0, QColor("#05060a"))
        tone.setColorAt(1, QColor("#f4f4f6"))
        p.fillRect(QRectF(self._x(0), self.height() - 7, self._x(1) - self._x(0), 4), tone)
        pen.setStyle(Qt.SolidLine)
        pen.setWidthF(3.5)
        pen.setColor(QColor("#f1f3f6" if self.active else "#5a5f6c"))
        p.setPen(pen)
        line = QPainterPath(pts[0])
        for pt in pts[1:]:
            line.lineTo(pt)
        p.drawPath(line)
        if self.active:
            lift = round((self.ys[1] - CURVE_X[1]) * 400)
            text = t("curve_badge", value=("+" if lift >= 0 else "") + f"{lift}%")
            p.setFont(font(9, True))
            fm = p.fontMetrics()
            bw, bh = fm.horizontalAdvance(text) + 16, 22
            bx = min(self._x(CURVE_X[1]) + 14, self.width() - bw - 6)
            by = max(self._y(self.ys[1]) - bh - 10, 6)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(C["accent"]))
            p.drawRoundedRect(QRectF(bx, by, bw, bh), 7, 7)
            p.setPen(QColor(C["on_accent"]))
            p.drawText(QRectF(bx, by, bw, bh), Qt.AlignCenter, text)
            p.setPen(Qt.NoPen)
            for x, y in zip(CURVE_X, self.ys):
                p.setBrush(QColor("#ffffff"))
                p.drawEllipse(QPointF(self._x(x), self._y(y)), 8, 8)
                p.setBrush(QColor(C["accent"]))
                p.drawEllipse(QPointF(self._x(x), self._y(y)), 3.5, 3.5)

    def mousePressEvent(self, e):
        if not self.active or e.button() != Qt.LeftButton:
            return
        pos = e.position()
        best, dist = -1, 30 ** 2
        for i, (x, y) in enumerate(zip(CURVE_X, self.ys)):
            d = (self._x(x) - pos.x()) ** 2 + (self._y(y) - pos.y()) ** 2
            if d < dist:
                best, dist = i, d
        self._drag = best

    def mouseMoveEvent(self, e):
        if self._drag < 0:
            return
        y = (self.height() - self.M - e.position().y()) / max(self.height() - 2 * self.M, 1)
        y = min(max(y, 0.0), 1.0)
        i = self._drag
        if i > 0:
            y = max(y, self.ys[i - 1])
        if i < len(self.ys) - 1:
            y = min(y, self.ys[i + 1])
        self.ys[i] = round(y, 3)
        self.update()
        self.changed.emit(list(self.ys))

    def mouseReleaseEvent(self, _e):
        self._drag = -1


SWATCHES = ((38, 38, 42), (214, 170, 140), (214, 50, 48), (48, 168, 74), (52, 110, 220), (230, 200, 70))


def preset_image(img, values):
    """Aplica um preset a uma imagem PIL (curva/gama, brilho, contraste, cores e saturação)."""
    luts = [[], [], []]
    for i in range(256):
        for ch, v in enumerate(transfer(values, i / 255.0)):
            luts[ch].append(int(v * 255))
    out = img.point(luts[0] + luts[1] + luts[2])
    sat = 1 + (values.get("vibrance", 50) - 50) / 50 * 0.8
    if abs(sat - 1) > 0.01:
        from PIL import ImageEnhance
        out = ImageEnhance.Color(out).enhance(sat)
    data = out.tobytes("raw", "RGB")
    return QImage(data, out.width, out.height, out.width * 3, QImage.Format_RGB888).copy()


def paint_preset_graph(p, rect, values, swatches=False):
    """Desenha o que um preset faz: curva de luminosidade (branca), canais de cor e, se pedido, as faixas de cor."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.fillRect(rect, QColor("#14161b"))
    area = QRectF(rect)
    if swatches:
        area.setBottom(rect.bottom() - 22)
    area = area.adjusted(10, 8, -10, -6)
    pen = p.pen()
    pen.setColor(QColor("#3d4252"))
    pen.setStyle(Qt.DashLine)
    pen.setWidthF(1)
    p.setPen(pen)
    p.drawLine(area.bottomLeft(), area.topRight())

    def pt(x, y):
        return QPointF(area.left() + x * area.width(), area.bottom() - y * area.height())

    steps = 48
    curves = [[transfer(values, i / steps)[ch] for i in range(steps + 1)] for ch in range(3)]
    lum = [(curves[0][i] + curves[1][i] + curves[2][i]) / 3 for i in range(steps + 1)]
    fill = QPainterPath(pt(0, 0))
    for i, y in enumerate(lum):
        fill.lineTo(pt(i / steps, y))
    fill.lineTo(pt(1, 0))
    fill.closeSubpath()
    grad = QLinearGradient(area.topLeft(), area.bottomLeft())
    top, bottom = QColor(C["accent"]), QColor(C["accent"])
    top.setAlphaF(0.45)
    bottom.setAlphaF(0.0)
    grad.setColorAt(0, top)
    grad.setColorAt(1, bottom)
    p.fillPath(fill, grad)
    pen.setStyle(Qt.SolidLine)
    for color, ys, width in (("#ff6b6b", curves[0], 1.3), ("#5bd17a", curves[1], 1.3), ("#6aa3ff", curves[2], 1.3),
                             ("#ffffff", lum, 2.4)):
        path = QPainterPath(pt(0, ys[0]))
        for i, y in enumerate(ys[1:], 1):
            path.lineTo(pt(i / steps, y))
        pen.setColor(QColor(color))
        pen.setWidthF(width)
        p.setPen(pen)
        p.drawPath(path)
    if swatches:
        w = rect.width() / len(SWATCHES)
        for i, c in enumerate(SWATCHES):
            after = adjust_rgb(values, [v / 255 for v in c])
            x = rect.left() + i * w
            p.fillRect(QRectF(x, rect.bottom() - 22, w + 1, 11), QColor(*c))
            p.fillRect(QRectF(x, rect.bottom() - 11, w + 1, 11),
                       QColor(*[int(min(max(v, 0), 1) * 255) for v in after]))
    p.restore()


class PresetThumb(QWidget):
    """Topo do cartão: a captura do jogo com o preset aplicado; sem captura, o gráfico em grande."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(118)
        self.image = None
        self.values = dict(DEFAULT_PROFILE)

    def set_content(self, image, values):
        self.image, self.values = image, values
        self.update()

    def has_image(self):
        return self.image is not None

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(r.adjusted(0, 0, 0, 12), 14, 14)
        p.setClipPath(path)
        if self.image is not None:
            iw, ih = self.image.width(), self.image.height()
            scale = max(r.width() / iw, r.height() / ih)
            w, h = iw * scale, ih * scale
            p.drawImage(QRectF((r.width() - w) / 2, (r.height() - h) / 2, w, h), self.image)
        else:
            paint_preset_graph(p, r, self.values)
            p.setPen(QColor("#a3a8b8"))
            p.setFont(font(9))
            p.drawText(r.adjusted(10, 0, -10, -6), Qt.AlignLeft | Qt.AlignBottom, t("thumb_hint"))


class PresetGraph(QWidget):
    def __init__(self, height=76):
        super().__init__()
        self.setFixedHeight(height)
        self.values = dict(DEFAULT_PROFILE)

    def set_values(self, values):
        self.values = values
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        paint_preset_graph(p, QRectF(self.rect()), self.values, swatches=True)


class PresetCard(QFrame):
    """Cartão de um preset: imagem, gráfico, nome, resumo e o botão para aplicar."""

    def __init__(self, win, index, preset, image):
        super().__init__()
        self.win, self.index = win, index
        self.setObjectName("presetCard")
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 12)
        lay.setSpacing(0)
        # Com captura: a captura em cima e o gráfico pequeno por baixo. Sem captura: só o gráfico, em grande.
        self.thumb = PresetThumb()
        self.thumb.set_content(image, preset["values"])
        self.thumb.setVisible(image is not None)
        lay.addWidget(self.thumb)
        self.graph = PresetGraph(76 if image is not None else 150)
        self.graph.set_values(preset["values"])
        lay.addWidget(self.graph)
        body = QVBoxLayout()
        body.setContentsMargins(14, 10, 12, 0)
        body.setSpacing(4)
        head = QHBoxLayout()
        head.setSpacing(8)
        pix, initial = win._preset_badge(preset)
        badge = QLabel()
        badge.setFixedSize(30, 30)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"background: {C['card2']}; color: {C['text']};")
        if pix:
            badge.setPixmap(pix)
        else:
            badge.setText(initial)
            badge.setFont(font(13, True))
        head.addWidget(badge)
        name_lbl = label(preset["name"], 15, bold=True, display=True)
        name_lbl.setMinimumWidth(10)
        head.addWidget(name_lbl, 1)
        more = QPushButton("···")
        more.setObjectName("secondary")
        more.setFixedSize(30, 28)
        more.setToolTip(t("preset_more"))
        more.setCursor(Qt.PointingHandCursor)
        menu = QMenu(more)
        menu.addAction(t("preset_rename"), lambda: (win.select_preset(index), win.ask_rename_preset()))
        menu.addAction(t("preset_copy_code"), lambda: (win.select_preset(index), win.copy_preset_code()))
        menu.addSeparator()
        menu.addAction(t("preset_delete"), lambda: (win.select_preset(index), win.ask_delete_preset()))
        more.setMenu(menu)
        head.addWidget(more)
        body.addLayout(head)
        body.addWidget(label(win._preset_summary(preset["values"]), 11, "muted", wrap=True))
        body.addWidget(label(t("swatch_caption"), 11, "muted", wrap=True))
        body.addSpacing(6)
        self.apply_btn = button(t("preset_apply") + "  ▾", "secondary", height=34, size=12)
        self.apply_btn.clicked.connect(lambda: self._pick())
        self.apply_btn.setToolTip(t("preset_pick_target"))
        body.addWidget(self.apply_btn)
        lay.addLayout(body)
        self.set_selected(False)

    def _pick(self):
        self.win.select_preset(self.index)
        exe = self.win.pick_target(self.apply_btn)
        if exe:
            self.win.apply_selected_preset(exe)

    def set_selected(self, on):
        self.setStyleSheet(f"QFrame#presetCard {{ background: {C['card']};"
                           f" border: 1px solid {C['accent'] if on else C['line']}; }}")
        self.apply_btn.setObjectName("primary" if on else "secondary")
        self.apply_btn.style().unpolish(self.apply_btn)
        self.apply_btn.style().polish(self.apply_btn)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.win.select_preset(self.index)
        super().mousePressEvent(e)


class CardGrid(QWidget):
    """Grelha de cartões que muda o número de colunas com a largura."""

    def __init__(self, card_width=220, spacing=14):
        super().__init__()
        self.setObjectName("transparent")
        self.card_width, self.spacing = card_width, spacing
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(spacing)
        self.items = []
        self.cols = 0

    def set_items(self, items):
        for w in self.items:
            self.grid.removeWidget(w)
            w.setParent(None)
            w.deleteLater()
        self.items = list(items)
        for w in self.items:
            w.setFixedWidth(self.card_width)
        self.cols = 0
        self._relayout(self.width())

    def _relayout(self, width):
        cols = max(1, (max(width, 1) + self.spacing) // (self.card_width + self.spacing))
        if cols == self.cols:
            return
        self.cols = cols
        for w in self.items:
            self.grid.removeWidget(w)
        for i, w in enumerate(self.items):
            self.grid.addWidget(w, i // cols, i % cols, Qt.AlignTop)
        for c in range(9):
            self.grid.setColumnStretch(c, 1 if c == cols else 0)

    def resizeEvent(self, e):
        self._relayout(e.size().width())
        super().resizeEvent(e)


class CapturePreview(QWidget):
    """Captura do jogo com um divisor: à esquerda o original, à direita com o perfil."""

    def __init__(self):
        super().__init__()
        self.base = None
        self.orig = None
        self.done = None
        self.split = 0.5
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.SizeHorCursor)

    def set_image(self, path):
        self.base = self.orig = self.done = None
        try:
            from PIL import Image
            img = Image.open(path).convert("RGB")
            img.thumbnail((960, 540))
            self.base = img
            self.orig = self._qimage(img)
        except Exception:
            pass
        self.update()
        return self.base is not None

    def has_image(self):
        return self.base is not None

    @staticmethod
    def _qimage(img):
        data = img.tobytes("raw", "RGB")
        return QImage(data, img.width, img.height, img.width * 3, QImage.Format_RGB888).copy()

    def set_profile(self, p):
        if self.base is None:
            return
        luts = [[], [], []]
        for i in range(256):
            for ch, v in enumerate(transfer(p, i / 255.0)):
                luts[ch].append(int(v * 255))
        self.done = self._qimage(self.base.point(luts[0] + luts[1] + luts[2]))
        self.update()

    def paintEvent(self, _e):
        if self.orig is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        iw, ih = self.orig.width(), self.orig.height()
        scale = min(self.width() / iw, self.height() / ih)
        w, h = iw * scale, ih * scale
        target = QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)
        path = QPainterPath()
        path.addRoundedRect(target, 10, 10)
        p.setClipPath(path)
        p.drawImage(target, self.orig)
        cut = target.left() + w * self.split
        if self.done is not None:
            p.save()
            p.setClipRect(QRectF(cut, target.top(), target.right() - cut, h), Qt.IntersectClip)
            p.drawImage(target, self.done)
            p.restore()
        p.setPen(QColor("#ffffff"))
        p.drawLine(QPointF(cut, target.top()), QPointF(cut, target.bottom()))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(cut, target.center().y()), 11, 11)
        p.setFont(font(9, True))
        for text, left in ((t("original_short"), True), (t("with_curve_short"), False)):
            fm = p.fontMetrics()
            tw = fm.horizontalAdvance(text) + 14
            box = QRectF(target.left() + 8 if left else target.right() - tw - 8, target.top() + 8, tw, 22)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 170))
            p.drawRoundedRect(box, 6, 6)
            p.setPen(QColor("#ffffff"))
            p.drawText(box, Qt.AlignCenter, text)

    def _drag_to(self, e):
        self.split = min(max(e.position().x() / max(self.width(), 1), 0.02), 0.98)
        self.update()

    def mousePressEvent(self, e):
        self._drag_to(e)

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self._drag_to(e)


class ListItem(QFrame):
    clicked = Signal(str)

    def __init__(self, exe, name, sub, pixmap, initial):
        super().__init__()
        self.exe = exe
        self.setObjectName("item")
        self.setFixedHeight(56)
        self.setCursor(Qt.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 12, 0)
        lay.setSpacing(10)
        self.badge = QLabel()
        self.badge.setFixedSize(36, 36)
        self.badge.setAlignment(Qt.AlignCenter)
        if pixmap:
            self.badge.setPixmap(pixmap)
        else:
            self.badge.setText(initial)
            self.badge.setFont(font(15, True))
        lay.addWidget(self.badge)
        col = QVBoxLayout()
        col.setSpacing(0)
        col.addStretch()
        col.addWidget(label(name, 13, bold=True))
        col.addWidget(label(sub, 11, "muted"))
        col.addStretch()
        lay.addLayout(col, 1)
        self.state = label("●", 12)
        lay.addWidget(self.state)

    def set_state(self, selected, live, enabled):
        self.setStyleSheet(f"QFrame#item {{ background: {C['card'] if selected else 'transparent'};"
                           f" border-radius: 12px; }}")
        self.badge.setStyleSheet(f"background: {C['accent'] if selected else C['card2']}; border-radius: 10px;"
                                 f" color: {C['on_accent'] if selected else C['text']};")
        self.state.setText(t("live") if live else "●")
        self.state.setStyleSheet(f"color: {C['ok'] if enabled else C['line']}; background: transparent;")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.exe)


class Toast(QWidget):
    def __init__(self, title, subtitle, pixmap):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_DeleteOnClose)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = Card(radius=16, border=C["line"])
        outer.addWidget(card)
        row = QHBoxLayout()
        card.lay.setContentsMargins(12, 12, 18, 12)
        card.lay.addLayout(row)
        badge = QLabel()
        badge.setFixedSize(40, 40)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"background: {C['card2']}; border-radius: 10px;")
        if pixmap:
            badge.setPixmap(pixmap)
        row.addWidget(badge)
        txt = QVBoxLayout()
        txt.setSpacing(0)
        txt.addWidget(label(title, 13, bold=True))
        txt.addWidget(label(subtitle, 11, "muted"))
        row.addSpacing(6)
        row.addLayout(txt)
        self.setWindowOpacity(0.0)
        self.adjustSize()
        geo = QApplication.primaryScreen().availableGeometry()
        self.move(geo.right() - self.width() - 24, geo.bottom() - self.height() - 24)
        self.show()
        self._fade(0.08, 0.96, lambda: QTimer.singleShot(2400, lambda: self._fade(-0.06, 0.0, self.close)))

    def _fade(self, step, target, then=None):
        try:
            a = max(0.0, min(target if step > 0 else 1.0, self.windowOpacity() + step))
            self.setWindowOpacity(a)
        except RuntimeError:
            return  # a notificação já foi fechada
        if (step > 0 and a < target) or (step < 0 and a > target):
            QTimer.singleShot(16, lambda: self._fade(step, target, then))
        elif then:
            then()


def brand_pixmap(size):
    pm = QPixmap(resource_path(os.path.join("assets", "kolorsync_256.png")))
    return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation) if not pm.isNull() else None


def _blank(size):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    return pm


def star_pixmap(color, size, filled=True):
    """Estrela desenhada (sem emoji): cheia ou só o contorno."""
    import math
    pm = _blank(size)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    c, ro, ri = size / 2, size * 0.48, size * 0.2
    for i in range(10):
        r = ro if i % 2 == 0 else ri
        a = -math.pi / 2 + i * math.pi / 5
        pt = QPointF(c + r * math.cos(a), c + r * math.sin(a))
        path.moveTo(pt) if i == 0 else path.lineTo(pt)
    path.closeSubpath()
    pen = p.pen()
    pen.setColor(QColor(color))
    pen.setWidthF(max(1.2, size / 14))
    p.setPen(pen)
    p.setBrush(QColor(color) if filled else Qt.NoBrush)
    p.drawPath(path)
    p.end()
    return pm


def square_pixmap(color, size):
    pm = _blank(size)
    p = QPainter(pm)
    p.fillRect(QRectF(0, 0, size, size), QColor(color))
    p.end()
    return pm


def pause_pixmap(color, size):
    pm = _blank(size)
    p = QPainter(pm)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    w = size * 0.22
    p.drawRect(QRectF(size * 0.2, size * 0.12, w, size * 0.76))
    p.drawRect(QRectF(size * 0.58, size * 0.12, w, size * 0.76))
    p.end()
    return pm


def gear_pixmap(color, size):
    """Roda dentada simples: dentes quadrados à volta de um anel."""
    pm = _blank(size)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(size / 2, size / 2)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    for i in range(8):
        p.save()
        p.rotate(i * 45)
        p.drawRect(QRectF(-size * 0.09, -size * 0.48, size * 0.18, size * 0.2))
        p.restore()
    ring = QPainterPath()
    ring.addEllipse(QPointF(0, 0), size * 0.33, size * 0.33)
    hole = QPainterPath()
    hole.addEllipse(QPointF(0, 0), size * 0.14, size * 0.14)
    p.drawPath(ring.subtracted(hole))
    p.end()
    return pm


def initial_pixmap(text, size):
    pm = _blank(size)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(C["card2"]))
    p.drawRect(QRectF(0, 0, size, size))
    p.setPen(QColor(C["text"]))
    p.setFont(font(size * 0.42, True))
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, text)
    p.end()
    return pm


def app_icon():
    name = "kolorsync.ico" if sys.platform == "win32" else "kolorsync_256.png"
    return QIcon(resource_path(os.path.join("assets", name)))


class Core(QObject):
    """O que corre sempre, com ou sem janela: deteta o jogo em foco e aplica o perfil."""
    changed = Signal()
    icon_changed = Signal(str)
    captured = Signal(str)

    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.nv = make_saturation()
        self.active = None
        self.previewing = False
        self.detecting = False
        self.override = None
        self.gamma_ok = True
        self.status = ("", "muted")
        self._toast = None
        self._cleaned = False
        self._auto_done = set()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.CoarseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(700)
        QTimer.singleShot(300, self.tick)
        # A tecla de captura só é vigiada enquanto um jogo com perfil está à frente.
        self._key_was_down = False
        self.key_timer = QTimer(self)
        self.key_timer.setTimerType(Qt.CoarseTimer)
        self.key_timer.timeout.connect(self._poll_key)

    def save(self):
        return save_config(self.cfg)

    def apply_profile(self, p, display=None):
        try:
            self.gamma_ok = apply_gamma(p, display)
            self.nv.set_percent(p["vibrance"])
        except Exception:
            self.gamma_ok = False
        return self.gamma_ok

    def deactivate(self):
        try:
            reset_gamma()
            self.nv.restore()
        except Exception:
            pass
        self.active = None
        self.active_display = None

    def set_paused(self, on):
        self.cfg["paused"] = on
        self.save()
        if on:
            self.previewing = False
            self.deactivate()
        self.tick()

    def toast(self, title, subtitle, exe=None):
        try:
            if not notifications_allowed():
                return
            pm = None
            if exe:
                p = self.cfg["profiles"].get(exe, {})
                pm = pil_pixmap(game_icon(exe, p.get("path")), 30)
            old, self._toast = self._toast, None
            if old is not None:
                try:
                    old.close()
                except RuntimeError:
                    pass
            toast = Toast(title, subtitle, pm or brand_pixmap(30))
            self._toast = toast
            toast.destroyed.connect(lambda *_: self._toast is toast and setattr(self, "_toast", None))
        except Exception:
            pass

    def _poll_key(self):
        try:
            down = key_down(self.cfg["capture_key"])
        except Exception:
            down = False
        if down and not self._key_was_down:
            exe = foreground_exe()
            if exe and exe in self.cfg["profiles"]:
                QTimer.singleShot(60, lambda e=exe: self.capture(e))
        self._key_was_down = down

    def _auto_capture(self, exe):
        """Captura automática (só se ligada): espera o jogo carregar e só tira se ainda estiver à frente."""
        if self.cfg["auto_capture"] and foreground_exe() == exe and not os.path.isfile(capture_path(exe)):
            self.capture(exe)

    def capture(self, exe):
        """Guarda uma captura do ecrã para a pré-visualização da curva (fica só no PC)."""
        try:
            screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
            pm = screen.grabWindow(0)
            img = pm.toImage()
            if img.isNull():
                return False
            if img.width() > 1280:
                img = img.scaledToWidth(1280, Qt.SmoothTransformation)
            small = img.scaled(32, 18)
            total = sum(QColor(small.pixel(x, y)).lightness() for x in range(small.width())
                        for y in range(small.height()))
            name = self.cfg["profiles"][exe]["name"] or exe
            if total / (small.width() * small.height()) < 4:
                self.toast(t("capture_black"), t("capture_black_sub"), exe)
                return False
            os.makedirs(CAPTURE_DIR, exist_ok=True)
            if not img.save(capture_path(exe), "PNG"):
                return False
            self.toast(t("capture_saved"), t("capture_saved_sub", game=name), exe)
            self.captured.emit(exe)
            return True
        except Exception:
            return False

    def _set_status(self, text, color):
        if (text, color) != self.status:
            self.status = (text, color)
            self.changed.emit()

    def tick(self):
        if self.detecting:
            return
        if self.cfg["paused"]:
            self.key_timer.stop()
            self._set_status(t("paused_status"), "muted")
            return
        if self.previewing:
            self._set_status(t("testing_status"), "accent")
            return
        exe = foreground_exe()
        profiles = self.cfg["profiles"]
        prof = profiles.get(exe) if exe and exe != DESKTOP else None
        game_on = bool(prof and prof["enabled"])
        if game_on and not prof.get("path"):
            prof["path"] = foreground_path() or ""
            self.save()
            self.icon_changed.emit(exe)
        target = exe if game_on else (DESKTOP if profiles[DESKTOP]["enabled"] else None)
        if exe and exe in profiles and exe != DESKTOP:
            if not self.key_timer.isActive():
                self._key_was_down = False
                self.key_timer.start(80)
        elif self.key_timer.isActive():
            self.key_timer.stop()
        # Com um jogo à frente, as cores mudam só no monitor onde ele está (se a opção estiver ligada).
        disp = foreground_display() if (game_on and self.cfg.get("game_monitor_only", True)) else None
        if target and target == self.active and disp != getattr(self, "active_display", None):
            ov = self.override
            self.apply_profile(ov[1] if ov and ov[0] == target else profiles[target], disp)
            self.active_display = disp
        if target != self.active:
            if target:
                ov = self.override
                values = ov[1] if ov and ov[0] == target else profiles[target]
                self.apply_profile(values, disp)
                self.active_display = disp
                self.active = target
                if (target != DESKTOP and self.cfg["auto_capture"] and target not in self._auto_done
                        and not os.path.isfile(capture_path(target))):
                    self._auto_done.add(target)
                    QTimer.singleShot(20000, lambda e=target: self._auto_capture(e))
                if target != DESKTOP and self.cfg["notify"]:
                    self.toast(profiles[target]["name"] or target, t("profile_on_toast"), target)
            else:
                self.deactivate()
            self.changed.emit()
        if target and not self.gamma_ok:
            self._set_status(t("gamma_refused"), "warn")
        elif target == DESKTOP:
            self._set_status(t("applying", name=t("desktop")), "accent")
        elif target:
            self._set_status(t("applying", name=prof["name"] or exe), "ok")
        else:
            self._set_status(t("waiting", exe=exe or "—"), "muted")

    def cleanup(self):
        if self._cleaned:
            return
        self._cleaned = True
        self.timer.stop()
        self.key_timer.stop()
        self.deactivate()
        try:
            self.nv.close()
        except Exception:
            pass


class MainWindow(QMainWindow):
    def __init__(self, ctrl):
        super().__init__()
        self.ctrl, self.core = ctrl, ctrl.core
        self.cfg = self.core.cfg
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.resize(1120, 720)
        self.setMinimumSize(980, 640)
        self.selected = None
        self.dirty = False
        self.vals = dict(DEFAULT_PROFILE)
        self.sliders = {}
        self.list_items = {}
        self._pix = {}
        self.packaged = ctrl.packaged
        self.version = ctrl.version
        self.update_state, self.update_file = "idle", None

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        h = QVBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        self._build_settings_panel()
        self._build_profiles_panel()
        h.addWidget(self._build_topbar())
        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_main())
        self.pages.addWidget(self._build_presets_page())
        h.addWidget(self.pages, 1)
        self._nav, self._nav_i, self._nav_lock = [], -1, False
        self._refresh_list()
        self.pages.currentChanged.connect(lambda _i: QTimer.singleShot(0, self._nav_push))
        self.editor_tabs.currentChanged.connect(lambda _i: QTimer.singleShot(0, self._nav_push))
        self._nav_push()
        QApplication.instance().installEventFilter(self)

        self.core.changed.connect(self._on_core)
        self.core.icon_changed.connect(self._on_icon_changed)
        self.core.captured.connect(self._on_captured)
        self._on_core()
        if self.ctrl.update_info:
            self._show_update_card()
        elif not self.packaged and self.cfg["check_updates"] and not self.ctrl.update_checked:
            QTimer.singleShot(4000, self.check_updates)

    # ---------- barra de topo ----------
    def _build_topbar(self):
        bar = QFrame()
        bar.setObjectName("topbar")
        bar.setFixedHeight(64)
        h = QHBoxLayout(bar)
        h.setContentsMargins(18, 0, 18, 0)
        h.setSpacing(8)
        # O logótipo leva de volta ao início (Ambiente de trabalho).
        self.brand_btn = ClickFrame()
        self.brand_btn.setObjectName("brandBtn")
        self.brand_btn.setCursor(Qt.PointingHandCursor)
        self.brand_btn.setToolTip(t("go_home"))
        bh = QHBoxLayout(self.brand_btn)
        bh.setContentsMargins(4, 4, 8, 4)
        bh.setSpacing(8)
        img = QLabel()
        pm = brand_pixmap(32)
        if pm:
            img.setPixmap(pm)
        bh.addWidget(img)
        self.brand_lbl = label("Kolorsync", 17, bold=True, display=True)
        bh.addWidget(self.brand_lbl)
        for w in (img, self.brand_lbl):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.brand_btn.clicked.connect(self.go_home)
        h.addWidget(self.brand_btn)
        h.addSpacing(10)
        # Separadores dos favoritos: só os que cabem; o resto fica em «Mais».
        self.tabs_holder = QWidget()
        self.tabs_holder.setObjectName("transparent")
        self.tabs_holder.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.tabs_lay = QHBoxLayout(self.tabs_holder)
        self.tabs_lay.setContentsMargins(0, 0, 0, 0)
        self.tabs_lay.setSpacing(6)
        self.profile_tabs = {}
        h.addWidget(self.tabs_holder, 1)
        self.more_btn = QPushButton(t("more_profiles") + "  ▾")
        self.more_btn.setObjectName("topTab")
        self.more_btn.setFixedHeight(40)
        self.more_btn.setFont(font(12, True))
        self.more_btn.setCursor(Qt.PointingHandCursor)
        self.more_btn.clicked.connect(self.open_profiles_panel)
        h.addWidget(self.more_btn)
        add = QPushButton("+")
        add.setObjectName("topAdd")
        add.setFixedSize(40, 40)
        add.setFont(font(16, True))
        add.setCursor(Qt.PointingHandCursor)
        add.setToolTip(t("add_game").replace("＋", "").strip())
        add.clicked.connect(self.open_add_dialog)
        h.addWidget(add)
        h.addSpacing(12)
        self.presets_btn = QPushButton(t("my_presets"))
        self.presets_btn.setObjectName("topTab")
        self.presets_btn.setCheckable(True)
        self.presets_btn.setFixedHeight(40)
        self.presets_btn.setFont(font(12, True))
        self.presets_btn.setIcon(QIcon(star_pixmap(C["star"], 16)))
        self.presets_btn.setCursor(Qt.PointingHandCursor)
        self.presets_btn.setToolTip(t("my_presets"))
        self.presets_btn.clicked.connect(lambda: self.show_presets_page())
        h.addWidget(self.presets_btn)
        self.update_chip = QPushButton(t("update_short"))
        self.update_chip.setObjectName("primary")
        self.update_chip.setFixedHeight(40)
        self.update_chip.setFont(font(12, True))
        self.update_chip.setCursor(Qt.PointingHandCursor)
        self.update_chip.clicked.connect(self.open_updates_dialog)
        self.update_chip.hide()
        h.addWidget(self.update_chip)
        self.hz_chip = QPushButton(self.hz_lbl.text().upper())
        self.hz_chip.setObjectName("hzChip")
        self.hz_chip.setFixedHeight(40)
        self.hz_chip.setFont(font(13, True, display=True))
        self.hz_chip.setCursor(Qt.PointingHandCursor)
        self.hz_chip.clicked.connect(self.open_settings_panel)
        h.addWidget(self.hz_chip)
        self.pause_btn = QPushButton(t("pause_short"))
        self.pause_btn.setObjectName("topTab")
        self.pause_btn.setCheckable(True)
        self.pause_btn.setChecked(self.cfg["paused"])
        self.pause_btn.setFixedHeight(40)
        self.pause_btn.setFont(font(12, True))
        self.pause_btn.setIcon(QIcon(pause_pixmap(C["text"], 14)))
        self.pause_btn.setCursor(Qt.PointingHandCursor)
        self.pause_btn.setToolTip(t("pause"))
        self.pause_btn.toggled.connect(self.pause_sw.setChecked)
        h.addWidget(self.pause_btn)
        self.gear_btn = QPushButton()
        self.gear_btn.setObjectName("topAdd")
        self.gear_btn.setFixedSize(40, 40)
        self.gear_btn.setIcon(QIcon(gear_pixmap(C["text"], 20)))
        self.gear_btn.setIconSize(QSize(20, 20))
        self.gear_btn.setCursor(Qt.PointingHandCursor)
        self.gear_btn.setToolTip(t("settings"))
        self.gear_btn.clicked.connect(self.open_settings_panel)
        h.addWidget(self.gear_btn)
        return bar

    def _popup(self, width):
        panel = QFrame(self, Qt.Popup | Qt.FramelessWindowHint)
        panel.setObjectName("popup")
        panel.setFixedWidth(width)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(10)
        return panel, lay

    def _show_popup(self, panel, anchor, right=False):
        panel.adjustSize()
        pos = anchor.mapToGlobal(anchor.rect().bottomRight() if right else anchor.rect().bottomLeft())
        x = pos.x() - panel.width() if right else pos.x()
        panel.move(x, pos.y() + 6)
        panel.show()

    def _build_settings_panel(self):
        """Definições: monitor, pausa, notificações, arranque e atualizações (antes na barra lateral)."""
        self.settings_panel, v = self._popup(360)
        head = QHBoxLayout()
        head.addWidget(label(t("settings"), 17, bold=True, display=True))
        head.addStretch()
        v.addLayout(head)
        v.addWidget(self._build_monitor_card())

        self.update_card = Card(radius=0, color=C["card2"], border=C["accent"])
        self.update_card.lay.setContentsMargins(14, 12, 14, 12)
        uhead = QHBoxLayout()
        uhead.addWidget(label(t("update_available"), 13, bold=True))
        uhead.addStretch()
        self.update_badge = label("", 11, C["on_accent"], bold=True)
        self.update_badge.setStyleSheet(f"color: {C['on_accent']}; background: {C['accent']}; padding: 2px 8px;")
        uhead.addWidget(self.update_badge)
        self.update_card.lay.addLayout(uhead)
        self.update_card.lay.addWidget(label(t("update_card_sub"), 12, "muted"))
        self.update_card.lay.addWidget(button(t("see_whats_new"), height=32, command=self.open_updates_dialog))
        self.update_card.hide()
        v.addWidget(self.update_card)

        v.addWidget(label(t("general"), 11, "muted", bold=True, display=True))
        self.pause_sw = Switch(t("pause"))
        self.pause_sw.setChecked(self.cfg["paused"])
        self.pause_sw.toggled.connect(self.on_pause)
        self.notify_sw = Switch(t("notifications"))
        self.notify_sw.setChecked(self.cfg["notify"])
        self.notify_sw.toggled.connect(self.on_notify)
        self.monitor_only_sw = Switch(t("game_monitor_only"))
        self.monitor_only_sw.setChecked(self.cfg["game_monitor_only"])
        self.monitor_only_sw.setToolTip(t("game_monitor_only_tip"))
        self.monitor_only_sw.toggled.connect(self.on_monitor_only)
        for sw in (self.pause_sw, self.notify_sw, self.monitor_only_sw):
            v.addWidget(sw)
        if self.packaged:
            v.addWidget(button(t("start_with", os=PLATFORM_NAME) + "…", "secondary", height=30, size=12, bold=False,
                               command=open_startup_settings))
        else:
            self.auto_sw = Switch(t("start_with", os=PLATFORM_NAME))
            self.auto_sw.setChecked(autostart_get())
            self.auto_sw.toggled.connect(self.on_autostart)
            v.addWidget(self.auto_sw)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {C['line']};")
        v.addWidget(line)
        ver = QHBoxLayout()
        ver.addWidget(label(t("version_line", v=self.version), 12, "muted"))
        ver.addStretch()
        ver.addWidget(button(t("updates"), "secondary", height=32, size=12, command=self.open_updates_dialog))
        v.addLayout(ver)

    def open_settings_panel(self):
        self._show_popup(self.settings_panel, self.gear_btn, right=True)

    def _build_profiles_panel(self):
        """«Mais»: todos os perfis, com procura e a estrela para pôr ou tirar dos favoritos."""
        self.profiles_panel, v = self._popup(340)
        self.profile_search = QLineEdit()
        self.profile_search.setPlaceholderText(t("search_profile"))
        self.profile_search.setFixedHeight(36)
        self.profile_search.textChanged.connect(self._filter_profiles)
        v.addWidget(self.profile_search)
        self.list_area = QScrollArea()
        self.list_area.setWidgetResizable(True)
        self.list_area.setFrameShape(QFrame.NoFrame)
        self.list_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_area.setFixedHeight(380)
        self.list_holder = QWidget()
        self.list_holder.setObjectName("transparent")
        self.list_lay = QVBoxLayout(self.list_holder)
        self.list_lay.setContentsMargins(0, 0, 0, 0)
        self.list_lay.setSpacing(2)
        self.list_area.setWidget(self.list_holder)
        v.addWidget(self.list_area)
        v.addWidget(label(t("fav_hint"), 11, "muted", wrap=True))
        self.fav_buttons = {}

    def open_profiles_panel(self):
        self.profile_search.clear()
        self._show_popup(self.profiles_panel, self.more_btn)
        self.profile_search.setFocus()

    def _filter_profiles(self, text):
        q = text.strip().casefold()
        for exe, item in self.list_items.items():
            name = t("desktop") if exe == DESKTOP else (self.cfg["profiles"][exe]["name"] or exe)
            item.parentWidget().setVisible(not q or q in name.casefold() or q in exe)

    def toggle_favorite(self, exe):
        favs = self.cfg["favorites"]
        if exe in favs:
            favs.remove(exe)
        elif len(favs) < MAX_FAVORITES:
            favs.append(exe)
        self._save_cfg()
        self._sync_fav_buttons()
        self._refresh_tabs()

    def close_tab(self, exe):
        """Fecha o separador do topo: sai dos favoritos; se estava aberto, volta ao Ambiente de trabalho."""
        if exe == DESKTOP:
            return False
        if exe == self.selected:
            self.select_profile(DESKTOP)
            if self.selected == exe:  # cancelou por haver alterações por guardar
                return False
        if exe in self.cfg["favorites"]:
            self.cfg["favorites"].remove(exe)
            self._save_cfg()
            self._sync_fav_buttons()
        self._refresh_tabs()
        return True

    def _sync_fav_buttons(self):
        for exe, b in self.fav_buttons.items():
            fav = exe in self.cfg["favorites"]
            b.setIcon(QIcon(star_pixmap(C["text"], 16, filled=fav)))
            b.setToolTip(t("fav_remove") if fav else t("fav_add"))

    def _tab_order(self):
        favs = [e for e in self.cfg["favorites"] if e in self.cfg["profiles"]]
        if self.selected and self.selected not in favs:
            favs.append(self.selected)
        return favs

    def _refresh_tabs(self):
        while self.tabs_lay.count():
            item = self.tabs_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.profile_tabs = {}
        for exe in self._tab_order():
            p = self.cfg["profiles"][exe]
            name = t("desktop") if exe == DESKTOP else (p["name"] or exe)
            b = QPushButton(name)
            b.setObjectName("topTab")
            b.setCheckable(True)
            b.setFixedHeight(40)
            b.setFont(font(12, True))
            b.setCursor(Qt.PointingHandCursor)
            pm = self.pixmap_for(exe, 20)
            b.setIcon(QIcon(pm) if pm else QIcon(initial_pixmap(self._initial(exe), 20)))
            b.setIconSize(QSize(20, 20))
            b.clicked.connect(lambda _c=False, e=exe: self.select_profile(e))
            if exe != DESKTOP:
                # «×» para fechar o separador (o perfil continua guardado e aparece em «Mais»).
                b.setStyleSheet("QPushButton { padding-right: 30px; }")
                bl = QHBoxLayout(b)
                bl.setContentsMargins(0, 0, 6, 0)
                bl.addStretch()
                x = QToolButton()
                x.setObjectName("tabClose")
                x.setText("×")
                x.setFixedSize(20, 20)
                x.setCursor(Qt.PointingHandCursor)
                x.setToolTip(t("close_tab"))
                x.clicked.connect(lambda _c=False, e=exe: self.close_tab(e))
                bl.addWidget(x)
            self.tabs_lay.addWidget(b)
            self.profile_tabs[exe] = b
        self.tabs_lay.addStretch()
        self._fit_tabs()
        self._highlight()

    def _fit_tabs(self):
        """Mostra os separadores que cabem; o perfil aberto fica sempre visível."""
        if not getattr(self, "profile_tabs", None):
            self.more_btn.setText(t("more_profiles") + "  ▾")
            return
        avail = self.tabs_holder.width()
        order = list(self.profile_tabs)
        if self.selected in order:
            order.remove(self.selected)
            order.insert(0, self.selected)
        used, shown = 0, set()
        for exe in order:
            w = self.profile_tabs[exe].sizeHint().width() + 6
            if used + w <= avail or not shown:
                used += w
                shown.add(exe)
        for exe, b in self.profile_tabs.items():
            b.setVisible(exe in shown)
        hidden = len(self.cfg["profiles"]) - len(shown)
        self.more_btn.setText(t("more_profiles") + (f"  {hidden}" if hidden else "") + "  ▾")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "presets_btn"):
            compact = self.width() < 1180
            self.presets_btn.setText("" if compact else t("my_presets"))
            self.pause_btn.setText("" if compact else t("pause_short"))
            self.brand_lbl.setVisible(not compact)
            QTimer.singleShot(0, self._fit_tabs)

    def _build_monitor_card(self):
        card = Card(radius=14)
        card.lay.setContentsMargins(16, 12, 16, 14)
        top = QHBoxLayout()
        top.addWidget(label(t("monitor"), 13, bold=True))
        top.addStretch()
        self.hz_lbl = label("— Hz", 18, "accent", bold=True, display=True)
        top.addWidget(self.hz_lbl)
        card.lay.addLayout(top)
        self.mon_menu = QComboBox()
        self.mon_menu.setFont(font(12))
        self.mon_menu.setFixedHeight(30)
        self.mon_menu.currentIndexChanged.connect(lambda _i: self._refresh_monitor(rebuild=False, keep=True))
        card.lay.addWidget(self.mon_menu)
        self.rate_menu = QComboBox()
        self.rate_menu.setObjectName("accentCombo")
        self.rate_menu.setFont(font(13, True))
        self.rate_menu.setFixedHeight(32)
        self.rate_menu.activated.connect(self.on_rate_chosen)
        card.lay.addWidget(self.rate_menu)
        self.monitors = []
        self._confirming_hz = False
        self._refresh_monitor(rebuild=True)
        self.mon_timer = QTimer(self)
        self.mon_timer.timeout.connect(lambda: self._confirming_hz or self._refresh_monitor())
        self.mon_timer.start(5000)
        return card

    def _current_monitor(self):
        i = self.mon_menu.currentIndex()
        if 0 <= i < len(self.monitors):
            return self.monitors[i]
        return self.monitors[0] if self.monitors else None

    def _refresh_monitor(self, rebuild=False, keep=False):
        if not keep:
            try:
                mons = list_monitors()
            except Exception:
                mons = []
            changed = [m["label"] for m in mons] != [m["label"] for m in self.monitors]
            self.monitors = mons
        else:
            mons, changed = self.monitors, False
        if not mons:
            self.hz_lbl.setText("— Hz")
            if hasattr(self, "hz_chip"):
                self.hz_chip.setText("— HZ")
            self.rate_menu.blockSignals(True)
            self.rate_menu.clear()
            self.rate_menu.addItem(t("unavailable"))
            self.rate_menu.setEnabled(False)
            self.rate_menu.blockSignals(False)
            self.mon_menu.hide()
            return
        if rebuild or changed:
            current = self.mon_menu.currentText()
            self.mon_menu.blockSignals(True)
            self.mon_menu.clear()
            self.mon_menu.addItems([m["label"] for m in mons])
            idx = self.mon_menu.findText(current)
            self.mon_menu.setCurrentIndex(max(idx, 0))
            self.mon_menu.blockSignals(False)
            self.mon_menu.setVisible(len(mons) > 1)
        m = self._current_monitor()
        self.hz_lbl.setText(f"{m['hz']} Hz")
        if hasattr(self, "hz_chip"):
            self.hz_chip.setText(f"{m['hz']} HZ")
        rates = m["rates"] or [m["hz"]]
        self.rate_menu.blockSignals(True)
        self.rate_menu.clear()
        self.rate_menu.addItems([f"{r} Hz" for r in rates])
        self.rate_menu.setCurrentText(f"{m['hz']} Hz")
        self.rate_menu.setEnabled(len(rates) > 1)
        self.rate_menu.blockSignals(False)

    def on_rate_chosen(self, _index):
        m = self._current_monitor()
        if not m:
            return
        new_hz, old_hz = int(self.rate_menu.currentText().split()[0]), m["hz"]
        if new_hz == old_hz:
            return
        try:
            ok = set_refresh_rate(m["id"], new_hz)
        except Exception:
            ok = False
        if not ok:
            QMessageBox.critical(self, APP_NAME, t("hz_refused", hz=new_hz))
            self._refresh_monitor()
            return
        self._confirm_hz(m, old_hz, new_hz)

    def _confirm_hz(self, monitor, old_hz, new_hz):
        self._confirming_hz = True
        dlg = QDialog(self)
        dlg.setWindowTitle(t("hz_keep_title"))
        dlg.setFixedSize(380, 190)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(20, 22, 20, 18)
        title = label(t("hz_now", hz=new_hz), 18, bold=True)
        title.setAlignment(Qt.AlignCenter)
        info = label("", 12, "muted")
        info.setAlignment(Qt.AlignCenter)
        v.addWidget(title)
        v.addWidget(info)
        v.addStretch()
        row = QHBoxLayout()
        keep = button(t("keep"), height=38)
        revert = button(t("revert_to", hz=old_hz), "secondary", height=38, bold=False)
        row.addWidget(keep)
        row.addWidget(revert)
        v.addLayout(row)
        state = {"left": 15, "done": False}
        timer = QTimer(dlg)

        def finish(keep_it):
            if state["done"]:
                return
            state["done"] = True
            timer.stop()
            if not keep_it:
                try:
                    set_refresh_rate(monitor["id"], old_hz)
                except Exception:
                    pass
            self._confirming_hz = False
            dlg.done(0)
            self._refresh_monitor()

        def countdown():
            if state["left"] <= 0:
                finish(False)
                return
            info.setText(t("hz_countdown", hz=old_hz, s=state["left"]))
            state["left"] -= 1

        keep.clicked.connect(lambda: finish(True))
        revert.clicked.connect(lambda: finish(False))
        dlg.rejected.connect(lambda: finish(False))
        timer.timeout.connect(countdown)
        timer.start(1000)
        countdown()
        dlg.open()

    # ---------- profile list ----------
    def pixmap_for(self, exe, size):
        if exe == DESKTOP:
            return None
        key = (exe, size)
        if key not in self._pix:
            p = self.cfg["profiles"].get(exe, {})
            self._pix[key] = pil_pixmap(game_icon(exe, p.get("path")), size)
        return self._pix[key]

    def _forget_icon(self, exe):
        for k in [k for k in self._pix if k[0] == exe]:
            del self._pix[k]

    def _on_icon_changed(self, exe):
        self._forget_icon(exe)
        if not self.dirty:
            self._refresh_list(select=self.selected)

    def _preset_badge(self, preset):
        """Ícone do jogo onde o preset foi guardado (como na barra lateral). Presets antigos: jogo com o mesmo nome."""
        exe = self._preset_exe(preset)
        if not exe:
            return None, "★"
        return self.pixmap_for(exe, 22), self._initial(exe)

    def _initial(self, exe):
        p = self.cfg["profiles"][exe]
        return "🖥" if exe == DESKTOP else (p["name"] or exe)[:1].upper()

    def _refresh_list(self, select=None):
        while self.list_lay.count():
            item = self.list_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.list_items = {}
        self.fav_buttons = {}
        games = sorted((e for e in self.cfg["profiles"] if e != DESKTOP),
                       key=lambda x: self.cfg["profiles"][x]["name"].lower())
        self._list_item(DESKTOP)
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {C['line']};")
        holder = QWidget()
        hl = QVBoxLayout(holder)
        hl.setContentsMargins(12, 8, 12, 8)
        hl.addWidget(sep)
        self.list_lay.addWidget(holder)
        if not games:
            empty = label(t("no_games"), 12, "muted")
            empty.setContentsMargins(12, 8, 12, 8)
            self.list_lay.addWidget(empty)
        for exe in games:
            self._list_item(exe)
        self.list_lay.addStretch()
        order = [DESKTOP] + games
        target = select if select in order else (self.selected if self.selected in order else
                                                (games[0] if games else DESKTOP))
        self._sync_fav_buttons()
        self.load_profile(target)
        self._refresh_tabs()

    def _pick_from_panel(self, exe):
        self.profiles_panel.hide()
        self.select_profile(exe)

    def _list_item(self, exe):
        p = self.cfg["profiles"][exe]
        name = t("desktop") if exe == DESKTOP else (p["name"] or exe)
        sub = t("outside_games") if exe == DESKTOP else exe
        item = ListItem(exe, name, sub, self.pixmap_for(exe, 26), self._initial(exe))
        item.clicked.connect(self._pick_from_panel)
        row = QWidget()
        row.setObjectName("transparent")
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(4)
        rl.addWidget(item, 1)
        star = QPushButton()
        star.setObjectName("starBtn")
        star.setFixedSize(34, 34)
        star.setCursor(Qt.PointingHandCursor)
        star.clicked.connect(lambda _c=False, e=exe: self.toggle_favorite(e))
        rl.addWidget(star)
        self.fav_buttons[exe] = star
        self.list_lay.addWidget(row)
        self.list_items[exe] = item

    def _highlight(self):
        on_presets = hasattr(self, "pages") and self.pages.currentIndex() == 1
        for exe, item in self.list_items.items():
            item.set_state(exe == self.selected and not on_presets, exe == self.core.active,
                           self.cfg["profiles"][exe]["enabled"])
        for exe, b in getattr(self, "profile_tabs", {}).items():
            b.setChecked(exe == self.selected and not on_presets)
        if hasattr(self, "presets_btn"):
            self.presets_btn.setChecked(on_presets)

    # ---------- main panel ----------
    def _build_main(self):
        """Editor (versão 3): título, separadores Ajustes/Avançado, área grande à esquerda e painel à direita."""
        main = QWidget()
        main.setObjectName("root")
        v = QVBoxLayout(main)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        body = QWidget()
        body.setObjectName("root")
        bv = QVBoxLayout(body)
        bv.setContentsMargins(24, 16, 24, 12)
        bv.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(12)
        self.head_icon = QLabel()
        self.head_icon.setFixedSize(46, 46)
        self.head_icon.setAlignment(Qt.AlignCenter)
        self.head_icon.setFont(font(18, True))
        self.head_icon.setStyleSheet(f"background: {C['card2']}; color: {C['text']};")
        header.addWidget(self.head_icon)
        left = QVBoxLayout()
        left.setSpacing(0)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.exe_lbl = label("", 11, "muted", bold=True, display=True)
        top.addWidget(self.exe_lbl)
        self.remove_btn = QPushButton(t("remove"))
        self.remove_btn.setObjectName("link")
        self.remove_btn.setFont(font(11))
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        self.remove_btn.clicked.connect(self.remove_profile)
        top.addWidget(self.remove_btn)
        top.addStretch()
        left.addLayout(top)
        name_row = QHBoxLayout()
        name_row.setSpacing(14)
        self.name_entry = QLineEdit()
        self.name_entry.setObjectName("title")
        self.name_entry.setFont(font(30, True, display=True))
        self.name_entry.setMinimumWidth(220)
        self.name_entry.textEdited.connect(lambda _s: self.mark_dirty())
        name_row.addWidget(self.name_entry, 1)
        self.enabled_sw = Switch(t("profile_active"), C["accent"])
        self.enabled_sw.toggled.connect(lambda _c: self.mark_dirty())
        name_row.addWidget(self.enabled_sw)
        left.addLayout(name_row)
        header.addLayout(left, 1)
        self.tab_btns = []
        for i, key in enumerate(("tab_adjust", "tab_advanced")):
            b = QPushButton(t(key).upper())
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setFixedHeight(38)
            b.setFont(font(12, True, display=True))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, n=i: self.show_editor_tab(n))
            header.addWidget(b)
            self.tab_btns.append(b)
        bv.addLayout(header)

        row = Reflow(1060, 16)
        self.editor_row = row
        # À esquerda: o que muda com o separador (pré-visualização ou curva).
        self.editor_tabs = QStackedWidget()
        self.editor_tabs.addWidget(self._build_adjust_left())
        self.editor_tabs.addWidget(self._build_advanced_left())
        row.add(self.editor_tabs, 1)
        # À direita: o painel de controlos (também muda com o separador) e Repor/Guardar.
        aside = Panel()
        aside.setMinimumWidth(340)
        aside.setMaximumWidth(400)
        self.aside_tabs = QStackedWidget()
        self.aside_tabs.addWidget(self._build_adjust_aside())
        self.aside_tabs.addWidget(self._build_advanced_aside())
        aside.lay.addWidget(self.aside_tabs, 1)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.reset_btn = button(t("reset").upper(), "secondary", height=44, size=12, command=self.reset_values)
        self.reset_btn.setFont(font(12, True, display=True))
        btns.addWidget(self.reset_btn, 1)
        self.save_btn = button(t("saved").upper(), height=44, size=13, command=self.save)
        self.save_btn.setFont(font(13, True, display=True))
        btns.addWidget(self.save_btn, 2)
        aside.lay.addLayout(btns)
        row.add(aside, 0)
        row.on_change = lambda stacked: aside.setMaximumWidth(16777215 if stacked else 400)
        self.editor_aside = aside

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        holder = QWidget()
        holder.setObjectName("root")
        hl = QVBoxLayout(holder)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(row, 1)
        scroll.setWidget(holder)
        bv.addWidget(scroll, 1)
        v.addWidget(body, 1)
        self.show_editor_tab(0)

        # Barra de estado fina no fundo.
        footer = QFrame()
        footer.setObjectName("statusbar")
        footer.setFixedHeight(34)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(24, 0, 24, 0)
        fl.setSpacing(10)
        self.status_dot = label("●", 11, "muted")
        fl.addWidget(self.status_dot)
        self.status = label("", 12)
        fl.addWidget(self.status, 1)
        if not gamma_range_unlocked():
            tip = label("⚠", 12, "warn")
            tip.setToolTip(t("tip_gamma"))
            fl.addWidget(tip)
        nv = self.core.nv
        fl.addWidget(label(t("saturation_ok", vendor=nv.vendor) if nv.ok else SATURATION_UNAVAILABLE, 11, "muted"))
        v.addWidget(footer)
        return main

    def _build_adjust_left(self):
        page = QWidget()
        page.setObjectName("transparent")
        lv = QVBoxLayout(page)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(12)
        prev = Panel((24, 20, 24, 20), 12)
        head = QHBoxLayout()
        head.addWidget(kicker(t("preview_section"), "text"))
        head.addStretch()
        self.preview_sw = Switch(t("test_now"), size=12)
        self.preview_sw.toggled.connect(self.on_preview)
        head.addWidget(self.preview_sw)
        prev.lay.addLayout(head)
        self.preview = Preview()
        prev.lay.addWidget(self.preview, 1)
        self.preview_hint = QFrame()
        self.preview_hint.setObjectName("hintBox")
        hl = QHBoxLayout(self.preview_hint)
        hl.setContentsMargins(12, 10, 12, 10)
        hl.setSpacing(12)
        self.preview_key = QLabel()
        self.preview_key.setObjectName("keycapSmall")
        self.preview_key.setFont(font(12, True, display=True))
        self.preview_key.setAlignment(Qt.AlignCenter)
        self.preview_key.setMinimumWidth(46)
        self.preview_key.setFixedHeight(34)
        hl.addWidget(self.preview_key)
        self.preview_hint_text = label("", 12, "muted", wrap=True)
        hl.addWidget(self.preview_hint_text, 1)
        prev.lay.addWidget(self.preview_hint)
        lv.addWidget(prev, 1)
        colors = {"default": "#9ca3af", "vivid": "#f43f5e", "visibility": "#22d3ee", "cinema": "#f59e0b",
                  "night": "#3b82f6", "competitive": "#84cc16"}
        chips = []
        for name in PRESETS:
            b = QPushButton(t("preset_" + name))
            b.setObjectName("styleChip")
            b.setFixedHeight(40)
            b.setFont(font(12, True))
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(QIcon(square_pixmap(colors.get(name, "#9ca3af"), 10)))
            b.clicked.connect(lambda _c=False, n=name: self.apply_preset(n))
            chips.append(b)
        lv.addWidget(ChipGrid(chips))
        self.save_preset_btn = button(t("preset_save_current"), "secondary", height=36, size=12, bold=False,
                                      command=self.ask_save_preset)
        lv.addWidget(self.save_preset_btn)
        return page

    def _build_adjust_aside(self):
        page = QWidget()
        page.setObjectName("transparent")
        av = QVBoxLayout(page)
        av.setContentsMargins(0, 0, 0, 0)
        av.setSpacing(14)
        for i, (title, rows) in enumerate(GROUPS):
            if i:
                line = QFrame()
                line.setFixedHeight(1)
                line.setStyleSheet(f"background: {C['line']};")
                av.addWidget(line)
            av.addWidget(kicker(t("image_section") if i == 0 else t("color_section")))
            for key, text, lo, hi, step in rows:
                self._slider_row(av, key, text, lo, hi, step)
        av.addStretch()
        return page

    def _build_advanced_left(self):
        page = QWidget()
        page.setObjectName("transparent")
        lv = QVBoxLayout(page)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(12)
        lv.addWidget(self._build_curve_card(), 1)
        return page

    def _build_advanced_aside(self):
        page = QWidget()
        page.setObjectName("transparent")
        av = QVBoxLayout(page)
        av.setContentsMargins(0, 0, 0, 0)
        av.setSpacing(12)
        self._build_capture_box(av)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {C['line']};")
        av.addWidget(line)
        self._build_colorblind_box(av)
        av.addStretch()
        return page

    def _build_curve_card(self):
        card = Panel((22, 18, 22, 18), 12)
        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(kicker(t("curve_section")))
        top.addStretch()
        titles.addLayout(top)
        self.curve_title = label("", 22, bold=True, display=True)
        titles.addWidget(self.curve_title)
        head.addLayout(titles, 1)
        self.curve_sw = Switch(t("curve_use"))
        self.curve_sw.toggled.connect(self.on_curve_toggle)
        head.addWidget(self.curve_sw)
        card.lay.addLayout(head)
        self.curve_editor = CurveEditor()
        self.curve_editor.changed.connect(self.on_curve_edit)
        card.lay.addWidget(self.curve_editor, 1)
        axis = QHBoxLayout()
        for word in t("curve_axis").split(" · "):
            axis.addWidget(kicker(word.upper()))
            axis.addStretch()
        axis.takeAt(axis.count() - 1)
        card.lay.addLayout(axis)
        presets = QGridLayout()
        presets.setSpacing(6)
        self.curve_buttons = []
        for i, name in enumerate(CURVE_PRESETS):
            b = CurveChip(t("curve_chip_" + name), CURVE_PRESETS[name])
            b.clicked.connect(lambda _c=False, n=name: self.apply_curve_preset(n))
            presets.addWidget(b, 0, i)
            self.curve_buttons.append(b)
        card.lay.addLayout(presets)
        self.curve_row = card
        card.setMinimumHeight(380)
        return card

    def _build_capture_box(self, av):
        av.addWidget(kicker(t("capture_section")))
        self.capture_view = CapturePreview()
        self.capture_view.setMinimumHeight(150)
        av.addWidget(self.capture_view)
        self.capture_hint = QFrame()
        self.capture_hint.setObjectName("dashedBox")
        self.capture_hint.setMinimumHeight(140)
        hint = QVBoxLayout(self.capture_hint)
        hint.setContentsMargins(18, 14, 18, 14)
        hint.addStretch()
        title = label(t("curve_hint_title"), 14, bold=True, display=True)
        title.setAlignment(Qt.AlignCenter)
        hint.addWidget(title)
        self.capture_hint_text = label("", 12, "muted", wrap=True)
        self.capture_hint_text.setAlignment(Qt.AlignCenter)
        hint.addWidget(self.capture_hint_text)
        local = label(t("capture_local"), 11, "muted", wrap=True)
        local.setAlignment(Qt.AlignCenter)
        hint.addWidget(local)
        hint.addStretch()
        av.addWidget(self.capture_hint)
        tools = QHBoxLayout()
        self.capture_how = label("", 11, "muted", wrap=True)
        tools.addWidget(self.capture_how, 1)
        self.capture_del = button(t("capture_delete"), "secondary", height=30, size=12, bold=False,
                                  command=self.delete_capture)
        tools.addWidget(self.capture_del)
        av.addLayout(tools)
        keyrow = QHBoxLayout()
        keyrow.setSpacing(12)
        self.key_btn = KeyButton(self.cfg["capture_key"])
        self.key_btn.setObjectName("keycap")
        self.key_btn.setFixedHeight(42)
        self.key_btn.setMinimumWidth(64)
        self.key_btn.setFont(font(14, True, display=True))
        self.key_btn.recorded.connect(self.on_capture_key)
        keyrow.addWidget(self.key_btn)
        keytxt = QVBoxLayout()
        keytxt.setSpacing(0)
        keytxt.addWidget(label(t("capture_key"), 13, bold=True))
        keytxt.addWidget(label(t("capture_key_sub"), 11, "muted", wrap=True))
        keyrow.addLayout(keytxt, 1)
        keyrow.addWidget(button(t("capture_key_change_short").upper(), "secondary", height=34, size=11,
                                command=self.key_btn.click))
        av.addLayout(keyrow)
        av.addWidget(label(t("capture_key_note"), 11, "muted", wrap=True))
        self.auto_capture_sw = Switch(t("capture_auto"), size=12)
        self.auto_capture_sw.setChecked(self.cfg["auto_capture"])
        self.auto_capture_sw.toggled.connect(self.on_auto_capture)
        av.addWidget(self.auto_capture_sw)

    def _build_colorblind_box(self, av):
        CB_COLORS = {"deutan": "#22c55e", "protan": "#ef4444", "tritan": "#3b82f6"}
        av.addWidget(kicker(t("cb_section")))
        av.addWidget(label(t("cb_heading"), 15, bold=True, wrap=True, display=True))
        self.cb_type = ColorChoice([(k, t("cb_short_" + k), CB_COLORS[k]) for k in COLORBLIND_TYPES])
        av.addWidget(self.cb_type)
        lv = QHBoxLayout()
        lv.addWidget(label(t("cb_level_label"), 12, "muted"))
        lv.addStretch()
        self.cb_level_name = label(t("cb_level_2"), 13, CB_COLORS["deutan"], bold=True, display=True)
        lv.addWidget(self.cb_level_name)
        av.addLayout(lv)
        self.cb_level = GradeSlider(CB_COLORS["deutan"])
        av.addWidget(self.cb_level)
        names = QHBoxLayout()
        for i in (1, 2, 3):
            names.addWidget(label(t(f"cb_level_{i}"), 11, "muted"))
            if i < 3:
                names.addStretch()
        av.addLayout(names)
        av.addWidget(label("⇆  " + t("cb_drag_hint"), 12, "#c9ced8"))
        av.addWidget(label(t("cb_note"), 11, "muted", wrap=True))

        def refresh(apply=True):
            kind, level = self.cb_type.currentData(), self.cb_level.currentData()
            color = CB_COLORS[kind]
            self.cb_level.set_color(color)
            self.cb_level_name.setText(t(f"cb_level_{level}"))
            self.cb_level_name.setStyleSheet(f"color: {color}; background: transparent;")
            if apply:
                self.apply_colorblind(kind, level)

        self.cb_type.changed.connect(lambda _d: refresh())
        self.cb_level.changed.connect(lambda _l: refresh())
        refresh(apply=False)

    def _build_presets_page(self):
        page = QWidget()
        page.setObjectName("root")
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 24, 28, 16)
        v.setSpacing(0)
        head = Reflow(600, 10)
        self.presets_head = head
        title = QHBoxLayout()
        title.setSpacing(10)
        title.addWidget(label(t("my_presets"), 30, bold=True, display=True))
        title.addStretch()
        head.add(title, 1)
        tools = QHBoxLayout()
        tools.setSpacing(10)
        self.page_save_btn = button("+  " + t("preset_save_short"), height=36, size=13, command=self.ask_save_preset)
        self.page_save_btn.setMinimumWidth(170)
        tools.addStretch()
        tools.addWidget(self.page_save_btn)
        head.add(tools)
        v.addWidget(head)
        v.addSpacing(4)
        v.addWidget(label(t("my_presets_intro"), 13, "muted", wrap=True))
        v.addSpacing(16)

        row = Reflow(1000, 18)
        self.presets_row = row
        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(10)
        self.preset_empty = label(t("my_presets_empty_hint"), 13, "muted", wrap=True)
        left.addWidget(self.preset_empty)
        self.card_grid = CardGrid()
        left.addWidget(self.card_grid)
        left.addStretch()
        row.add(left, 1)

        side = Reflow(600, 14)
        side.box.setDirection(QBoxLayout.TopToBottom)
        self.presets_side = side
        def side_card(icon_text, kicker):
            frame = QFrame()
            frame.setObjectName("transparent")
            lay = QVBoxLayout(frame)
            lay.setContentsMargins(0, 4, 0, 0)
            lay.setSpacing(10)
            top = QHBoxLayout()
            top.setSpacing(10)
            icon = label(icon_text, 15, "#ffffff", bold=True)
            icon.setFixedSize(28, 28)
            icon.setAlignment(Qt.AlignCenter)
            icon.setStyleSheet(f"color: {C['on_accent']}; background: {C['accent']};")
            top.addWidget(icon)
            top.addWidget(label(kicker, 11, "muted", bold=True, display=True), 1)
            lay.addLayout(top)
            return frame, lay

        share_panel = Panel((16, 16, 16, 16), 12)
        seg = QHBoxLayout()
        seg.setSpacing(0)
        self.share_tab_btns = []
        for i, key in enumerate(("preset_export", "preset_receive")):
            b = QPushButton(t(key))
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setFixedHeight(36)
            b.setFont(font(12, True, display=True))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, n=i: self.show_share_tab(n))
            seg.addWidget(b, 1)
            self.share_tab_btns.append(b)
        share_panel.lay.addLayout(seg)
        self.share_stack = QStackedWidget()
        share_panel.lay.addWidget(self.share_stack)
        share, sl = side_card("⇡", t("preset_export"))
        self.share_card = share
        self.share_title = label("", 15, bold=True, wrap=True)
        sl.addWidget(self.share_title)
        self.share_code = label("", 12, "#f1f3f6")
        code_font = QFont("Consolas", 14)
        code_font.setBold(True)
        code_font.setLetterSpacing(QFont.AbsoluteSpacing, 1)
        self.share_code.setFont(code_font)
        self.share_code.setAlignment(Qt.AlignCenter)
        self.share_code.setFixedHeight(50)
        self.share_code.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.share_code.setObjectName("codeTicket")
        sl.addWidget(self.share_code)
        self.preset_copy_btn = button(t("preset_copy_code"), height=38, size=13, command=self.copy_preset_code)
        sl.addWidget(self.preset_copy_btn)
        self.preset_info = label("", 11, "muted", wrap=True)
        sl.addWidget(self.preset_info)
        sl.addStretch()
        sl.addWidget(label(t("preset_share_note"), 10, "muted", wrap=True))
        self.share_stack.addWidget(share)

        recv, rl = side_card("⇣", t("preset_receive"))
        rl.addStretch()  # com o cartão mais alto (lado a lado), o conteúdo fica centrado
        rl.addWidget(label(t("preset_receive_title"), 15, bold=True, wrap=True))
        self.code_entry = QLineEdit()
        self.code_entry.setObjectName("codeEntry")
        self.code_entry.setFixedHeight(50)
        entry_font = QFont("Consolas", 13)
        entry_font.setBold(True)
        self.code_entry.setFont(entry_font)
        self.code_entry.setAlignment(Qt.AlignCenter)
        self.code_entry.setPlaceholderText(t("preset_paste"))
        self.code_entry.textChanged.connect(self._on_code_text)
        rl.addWidget(self.code_entry)
        self.code_info = label("", 11, "muted", wrap=True)
        rl.addWidget(self.code_info)
        self.code_result = QWidget()
        self.code_result.setObjectName("transparent")
        res = QVBoxLayout(self.code_result)
        res.setContentsMargins(0, 0, 0, 0)
        res.setSpacing(8)
        self.code_graph = PresetGraph(64)
        res.addWidget(self.code_graph)
        acts = QHBoxLayout()
        acts.setSpacing(8)
        self.code_save_btn = button(t("preset_import_short"), height=38, size=13, command=self.import_code)
        self.code_save_btn.setToolTip(t("preset_import"))
        self.code_apply_btn = button(t("preset_try") + "  ▾", "secondary", height=38, size=13,
                                     command=lambda: self.apply_code())
        acts.addWidget(self.code_save_btn, 1)
        acts.addWidget(self.code_apply_btn, 1)
        res.addLayout(acts)
        rl.addWidget(self.code_result)
        rl.addStretch()
        self.share_stack.addWidget(recv)
        side.box.addWidget(share_panel, 1, Qt.AlignTop)
        side.setMinimumWidth(260)
        side.setMaximumWidth(320)
        row.add(side, 0)
        row.box.setAlignment(side, Qt.AlignTop)
        row.on_change = lambda stacked: side.setMaximumWidth(16777215 if stacked else 320)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        holder = QWidget()
        holder.setObjectName("root")
        hl = QVBoxLayout(holder)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(row, 1)
        scroll.setWidget(holder)
        v.addWidget(scroll, 1)
        self._code = None
        self._preset_sel = 0
        self._thumb_cache = {}
        self.preset_cards = []
        self._refresh_presets()
        self._on_code_text("")
        self.show_share_tab(0 if self.cfg["user_presets"] else 1)
        return page

    def show_share_tab(self, n):
        self.share_stack.setCurrentIndex(n)
        for i, b in enumerate(self.share_tab_btns):
            b.setChecked(i == n)

    def show_presets_page(self):
        self._refresh_presets()
        self.pages.setCurrentIndex(1)
        self._highlight()

    def _target_order(self):
        return [DESKTOP] + sorted((e for e in self.cfg["profiles"] if e != DESKTOP),
                                  key=lambda x: self.cfg["profiles"][x]["name"].lower())

    def _target_menu(self):
        """Lista dos perfis onde se pode aplicar um preset (com o ícone, como na barra lateral)."""
        menu = QMenu(self)
        menu.addSection(t("preset_pick_target"))
        for exe in self._target_order():
            name = t("desktop") if exe == DESKTOP else (self.cfg["profiles"][exe]["name"] or exe)
            act = menu.addAction(name)
            act.setData(exe)
            pm = self.pixmap_for(exe, 20)
            if pm:
                act.setIcon(QIcon(pm))
        return menu

    def pick_target(self, anchor):
        menu = self._target_menu()
        act = menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        return act.data() if act else None

    def _preset_exe(self, preset):
        """Jogo onde o preset foi guardado. Presets antigos: o jogo com o mesmo nome."""
        profiles = self.cfg["profiles"]
        exe = preset.get("exe")
        if exe in profiles:
            return exe
        return next((e for e, p in profiles.items()
                     if e != DESKTOP and (p["name"] or "").casefold() == preset["name"].casefold()), None)

    @staticmethod
    def _preset_summary(v):
        args = {"gamma": f"{v['gamma']:.2f}", "brightness": f"{v['brightness']:+.2f}",
                "contrast": f"{v['contrast']:.2f}", "vibrance": int(round(v["vibrance"]))}
        return t("preset_summary_curve" if v.get("curve") else "preset_summary", **args)

    def _thumb_base(self, exe):
        """Captura do jogo reduzida para os cartões (guardada em memória enquanto o ficheiro não mudar)."""
        path = capture_path(exe) if exe else ""
        if not path or not os.path.isfile(path):
            return None
        stamp = os.path.getmtime(path)
        cached = self._thumb_cache.get(exe)
        if cached and cached[0] == stamp:
            return cached[1]
        try:
            from PIL import Image
            img = Image.open(path).convert("RGB")
            img.thumbnail((480, 270))
        except Exception:
            img = None
        self._thumb_cache[exe] = (stamp, img)
        return img

    def _refresh_presets(self, select=None):
        presets = self.cfg["user_presets"]
        keep = select or (self._selected_preset() or {}).get("name")
        names = [p["name"].casefold() for p in presets]
        self._preset_sel = names.index(keep.casefold()) if keep and keep.casefold() in names else 0
        self.preset_cards = []
        for i, p in enumerate(presets):
            # Cada cartão mostra a captura do jogo onde o preset foi guardado.
            base = self._thumb_base(self._preset_exe(p) or self.selected)
            image = preset_image(base, p["values"]) if base is not None else None
            self.preset_cards.append(PresetCard(self, i, p, image))
        items = list(self.preset_cards)
        if presets:
            new = QPushButton(t("preset_new") + "\n" + t("preset_count", n=len(presets), max=MAX_USER_PRESETS))
            new.setObjectName("newCard")
            new.setMinimumHeight(150)
            new.setFont(font(13, True))
            new.setCursor(Qt.PointingHandCursor)
            new.clicked.connect(self.ask_save_preset)
            items.append(new)
        self.card_grid.set_items(items)
        self._sync_preset_buttons()

    def select_preset(self, index):
        if 0 <= index < len(self.preset_cards):
            self._preset_sel = index
            self._sync_preset_buttons()

    def _selected_preset(self):
        presets = self.cfg["user_presets"]
        i = getattr(self, "_preset_sel", -1)
        return presets[i] if presets and 0 <= i < len(presets) else None

    def _sync_preset_buttons(self):
        p = self._selected_preset()
        for i, card in enumerate(self.preset_cards):
            card.set_selected(i == self._preset_sel)
        self.preset_empty.setVisible(p is None)
        if hasattr(self, "share_tab_btns"):
            self.share_tab_btns[0].setEnabled(p is not None)
            if p is None and self.share_stack.currentIndex() == 0:
                self.show_share_tab(1)
        self.preset_copy_btn.setEnabled(p is not None)
        if p:
            self.share_title.setText(p["name"])
            self.share_code.setText(encode_preset(p["values"], p["name"]))
            self.preset_info.setText(self._preset_summary(p["values"]))

    def _apply_values(self, values):
        v = preset_values(values)
        self.vals.update({k: v[k] for k in PRESET_KEYS if k != "curve"})
        self.vals["curve"] = list(v["curve"]) if v["curve"] else None
        self._sync_sliders()
        self.capture_view.set_profile(self.vals)
        self.mark_dirty()

    def _apply_to_target(self, values, exe=None):
        """Abre o jogo escolhido no editor com os valores do preset; só fica gravado quando se carrega em Guardar."""
        exe = exe if exe in self.cfg["profiles"] else self.selected
        if not exe:
            return False
        if exe != self.selected:
            if self.dirty and not ask(self, t("unsaved_switch")):
                return False
            self.load_profile(exe)
        self.pages.setCurrentIndex(0)
        self._apply_values(values)
        self._highlight()
        return True

    def apply_selected_preset(self, exe=None):
        p = self._selected_preset()
        return bool(p) and self._apply_to_target(p["values"], exe)

    def save_user_preset(self, name, values=None, confirm=None):
        """Guarda um preset com nome. Se o nome já existir, substitui (depois de confirmar, se pedido)."""
        name = clean_preset_name(name)
        if not name:
            return False
        presets = self.cfg["user_presets"]
        names = [p["name"].casefold() for p in presets]
        item = {"name": name, "values": preset_values(self.current_values() if values is None else values)}
        if values is None and self.selected:
            item["exe"] = self.selected
        if name.casefold() in names:
            if confirm and not confirm(name):
                return False
            presets[names.index(name.casefold())] = item
        elif len(presets) >= MAX_USER_PRESETS:
            # Até 20 presets (guardados ou importados). Os que já existem nunca se apagam.
            msg = t("preset_limit", n=MAX_USER_PRESETS)
            self.preset_info.setText(msg)
            if confirm:
                QMessageBox.information(self, APP_NAME, msg)
            return False
        else:
            presets.append(item)
        self._save_cfg()
        self._refresh_presets(select=name)
        return True

    def rename_user_preset(self, index, new_name, confirm=None):
        presets = self.cfg["user_presets"]
        new_name = clean_preset_name(new_name)
        if not new_name or not 0 <= index < len(presets):
            return False
        target = presets[index]
        clash = next((p for i, p in enumerate(presets)
                      if i != index and p["name"].casefold() == new_name.casefold()), None)
        if clash is not None:
            if confirm and not confirm(new_name):
                return False
            presets.remove(clash)
        target["name"] = new_name
        self._save_cfg()
        self._refresh_presets(select=new_name)
        return True

    def delete_user_preset(self, index):
        presets = self.cfg["user_presets"]
        if 0 <= index < len(presets):
            del presets[index]
            self._save_cfg()
            self._refresh_presets()
            return True
        return False

    def _ask_name(self, text=""):
        name, ok = QInputDialog.getText(self, t("preset_name_title"), t("preset_name_prompt"),
                                       QLineEdit.Normal, text)
        return clean_preset_name(name) if ok else ""

    def _confirm_overwrite(self, name):
        return ask(self, t("preset_overwrite", name=name))

    def ask_save_preset(self):
        default = self.name_entry.text().strip() if self.selected and self.selected != DESKTOP else ""
        name = self._ask_name(default)
        if name and self.save_user_preset(name, confirm=self._confirm_overwrite) and self.pages.currentIndex() == 0:
            self.save_preset_btn.setText(t("preset_saved_btn", name=name))
            QTimer.singleShot(2000, lambda: self.save_preset_btn.setText(t("preset_save_current")))

    def ask_rename_preset(self):
        p = self._selected_preset()
        if p:
            name = self._ask_name(p["name"])
            if name and name != p["name"]:
                self.rename_user_preset(self._preset_sel, name, confirm=self._confirm_overwrite)

    def ask_delete_preset(self):
        p = self._selected_preset()
        if p and ask(self, t("preset_delete_confirm", name=p["name"])):
            self.delete_user_preset(self._preset_sel)

    def copy_preset_code(self):
        p = self._selected_preset()
        if not p:
            return ""
        code = encode_preset(p["values"], p["name"])
        QApplication.clipboard().setText(code)
        self.preset_info.setText(t("preset_copied") + " · " + self._preset_summary(p["values"]))
        return code

    def _on_code_text(self, text):
        self._code = decode_preset(text) if text.strip() else None
        bad = bool(text.strip()) and self._code is None
        self.code_entry.setProperty("state", "ok" if self._code else ("bad" if bad else ""))
        self.code_entry.style().unpolish(self.code_entry)
        self.code_entry.style().polish(self.code_entry)
        self.code_result.setVisible(self._code is not None)
        if self._code:
            values, name = self._code
            self.code_graph.set_values(values)
            self.code_info.setText(t("preset_code_ok") + " · " + (name + " · " if name else "") + self._preset_summary(values))
            color = C["ok"]
        elif bad:
            self.code_info.setText(t("preset_invalid"))
            color = C["bad"]
        else:
            self.code_info.setText(t("preset_paste_hint"))
            color = C["muted"]
        self.code_info.setStyleSheet(f"color: {color}; background: transparent;")
        self.code_apply_btn.setEnabled(self._code is not None)
        self.code_save_btn.setEnabled(self._code is not None)

    def apply_code(self, exe=None):
        if not self._code:
            return False
        exe = exe or self.pick_target(self.code_apply_btn)
        return bool(exe) and self._apply_to_target(self._code[0], exe)

    def import_code(self):
        if not self._code:
            return False
        values, name = self._code
        name = name or self._ask_name(t("preset_imported_name"))
        if name and self.save_user_preset(name, values, confirm=self._confirm_overwrite):
            self.code_entry.clear()
            return True
        return False

    def _sync_curve(self):
        on = bool(self.vals.get("curve"))
        self.curve_sw.blockSignals(True)
        self.curve_sw.setChecked(on)
        self.curve_sw.blockSignals(False)
        self.curve_editor.set_curve(self.vals.get("curve"), on)
        for b in self.curve_buttons:
            b.setEnabled(on)
        self._update_curve_title()
        sl, lbl = self.sliders["gamma"]
        sl.set_enabled(not on)
        self._fmt("gamma", lbl)
        self.capture_view.set_profile(self.vals)

    def _load_capture(self):
        exe = self.selected
        has = bool(exe) and os.path.isfile(capture_path(exe)) and self.capture_view.set_image(capture_path(exe))
        if not has:
            self.capture_view.set_image("")
        self.capture_view.setVisible(has)
        self.capture_hint.setVisible(not has)
        self.capture_del.setVisible(has)
        key = self.cfg["capture_key"]["label"]
        game = (self.cfg["profiles"].get(exe, {}).get("name") or exe) if exe and exe != DESKTOP else ""
        self.capture_hint_text.setText(t("curve_hint_text", game=game, key=key) if game
                                       else t("curve_hint_desktop", key=key))
        self.capture_how.setText(t("capture_how", key=key) if has else "")
        self.preview_key.setText(key.upper())
        self.preview_hint_text.setText(t("preview_hint", key=key))
        self.preview_hint.setVisible(not has)
        if has:
            self.capture_view.set_profile(self.vals)

    def on_curve_toggle(self, on):
        self.vals["curve"] = list(CURVE_PRESETS["shadows"]) if on else None
        self._sync_curve()
        self.preview.set_profile(self.vals)
        self.mark_dirty()

    def _update_curve_title(self):
        ys = self.vals.get("curve")
        match = next((n for n, c in CURVE_PRESETS.items()
                      if ys and all(abs(a - b) < 0.002 for a, b in zip(ys, c))), None)
        for b, name in zip(self.curve_buttons, CURVE_PRESETS):
            b.setChecked(bool(ys) and name == match)
        if not ys:
            self.curve_title.setText(t("curve_off"))
        else:
            self.curve_title.setText(t("curve_preset_" + match) if match else t("curve_custom"))

    def on_curve_edit(self, ys):
        self.vals["curve"] = list(ys)
        self._update_curve_title()
        self.preview.set_profile(self.vals)
        self.capture_view.set_profile(self.vals)
        self.mark_dirty()

    def apply_curve_preset(self, name):
        if not self.vals.get("curve"):
            return
        self.vals["curve"] = list(CURVE_PRESETS[name])
        self._sync_curve()
        self.preview.set_profile(self.vals)
        self.mark_dirty()

    def on_capture_key(self, spec):
        self.cfg["capture_key"] = clean_capture_key(spec)
        self._save_cfg()
        self._load_capture()

    def on_auto_capture(self, on):
        self.cfg["auto_capture"] = bool(on)
        self._save_cfg()

    def delete_capture(self):
        try:
            os.remove(capture_path(self.selected))
        except OSError:
            pass
        self._load_capture()

    def _on_captured(self, exe):
        self._thumb_cache.pop(exe, None)
        if exe == self.selected:
            self._load_capture()
        if self.pages.currentIndex() == 1:
            self._refresh_presets()

    def _slider_row(self, lay, key, text, lo, hi, step):
        row = QHBoxLayout()
        row.setSpacing(12)
        name = label(text, 12, "#aab1bf")
        name.setFixedWidth(86)
        row.addWidget(name)
        sl = GlowSlider(lo, hi, step, SLIDER_COLORS[key])
        sl.valueChanged.connect(lambda v, k=key: self.on_slide(k, v))
        if key == "vibrance" and not self.core.nv.ok:
            sl.set_enabled(False)
        row.addWidget(sl, 1)
        val = label("", 15, bold=True, display=True)
        val.setFixedWidth(56)
        val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row.addWidget(val)
        lay.addLayout(row)
        self.sliders[key] = (sl, val)

    # ---------- behaviour ----------
    def _on_core(self):
        text, color = self.core.status
        if not self.core.detecting:
            self.status.setText(text)
            self.status_dot.setStyleSheet(f"color: {C.get(color, C['muted'])}; background: transparent;")
        self._highlight()

    def go_home(self):
        """Logótipo do topo: abre o Ambiente de trabalho no separador Ajustes."""
        self.select_profile(DESKTOP)
        if self.pages.currentIndex() == 0 and self.selected == DESKTOP:
            self.show_editor_tab(0)

    def select_profile(self, exe):
        if self.pages.currentIndex() != 0:
            self.pages.setCurrentIndex(0)
            if exe == self.selected:
                self._highlight()
                return
        if exe == self.selected:
            return
        if self.dirty and not ask(self, t("unsaved_switch")):
            return
        self.load_profile(exe)

    def load_profile(self, exe):
        if self.preview_sw.isChecked():
            self.preview_sw.setChecked(False)
        self.selected = exe
        self.core.override = None
        p = self.cfg["profiles"][exe]
        self.vals = {k: p[k] for k in DEFAULT_PROFILE}
        self.vals["curve"] = list(p["curve"]) if p.get("curve") else None
        desk = exe == DESKTOP
        self.name_entry.setText(t("desktop") if desk else p["name"])
        self.name_entry.setReadOnly(desk)
        self.exe_lbl.setText(t("applied_when") if desk else exe)
        pm = self.pixmap_for(exe, 40)
        if pm:
            self.head_icon.setPixmap(pm)
        else:
            self.head_icon.setPixmap(QPixmap())
            self.head_icon.setText(self._initial(exe))
        self.remove_btn.setVisible(not desk)
        self.enabled_sw.blockSignals(True)
        self.enabled_sw.setChecked(p["enabled"])
        self.enabled_sw.blockSignals(False)
        self._sync_sliders()
        self._load_capture()
        self.set_dirty(False)
        if hasattr(self, "profile_tabs") and exe not in self.profile_tabs:
            self._refresh_tabs()
        self._highlight()
        self._nav_push()

    def _sync_sliders(self):
        for key, (sl, lbl) in self.sliders.items():
            sl.set(self.vals[key])
            self._fmt(key, lbl)
        self.preview.set_profile(self.vals)
        if hasattr(self, "curve_sw"):
            self._sync_curve()

    def _fmt(self, key, lbl):
        if key == "gamma" and self.vals.get("curve"):
            lbl.setText(t("gamma_by_curve"))
            return
        v = self.vals[key]
        lbl.setText(f"{int(round(v))}%" if STEPS[key] == 1 else f"{v:.2f}")

    def current_values(self):
        p = dict(self.vals)
        p["curve"] = list(self.vals["curve"]) if self.vals.get("curve") else None
        p["name"] = self.name_entry.text().strip()
        p["enabled"] = self.enabled_sw.isChecked()
        return p

    def on_slide(self, key, v):
        self.vals[key] = int(round(v)) if STEPS[key] == 1 else round(v, 2)
        self._fmt(key, self.sliders[key][1])
        self.preview.set_profile(self.vals)
        self.capture_view.set_profile(self.vals)
        self.mark_dirty()

    def mark_dirty(self):
        self.set_dirty(True)
        values = self.current_values()
        self.core.override = (self.selected, values)
        if self.preview_sw.isChecked():
            self.core.apply_profile(values)
        elif self.selected and self.core.active == self.selected:
            self.core.apply_profile(values, getattr(self.core, "active_display", None))

    def set_dirty(self, d):
        self.dirty = d
        self.save_btn.setText(t("save") if d else t("saved"))
        self.save_btn.setObjectName("primary" if d else "secondary")
        self.save_btn.style().unpolish(self.save_btn)
        self.save_btn.style().polish(self.save_btn)

    def apply_preset(self, name):
        self.vals.update({k: DEFAULT_PROFILE[k] for k in STEPS})
        self.vals.update(PRESETS[name])
        self._sync_sliders()
        self.mark_dirty()

    def apply_colorblind(self, kind=None, level=None):
        kind = kind or self.cb_type.currentData()
        level = level or self.cb_level.currentData()
        if self.cb_type.currentData() != kind:
            self.cb_type.setCurrentData(kind)
        if self.cb_level.currentData() != level:
            self.cb_level.set_level(level)
        self.vals.update({k: DEFAULT_PROFILE[k] for k in STEPS})
        self.vals.update(colorblind_values(kind, level))
        self._sync_sliders()
        self.capture_view.set_profile(self.vals)
        self.mark_dirty()
        return True

    def show_editor_tab(self, n):
        self.editor_tabs.setCurrentIndex(n)
        if hasattr(self, "aside_tabs"):
            self.aside_tabs.setCurrentIndex(n)
        for i, b in enumerate(self.tab_btns):
            b.setChecked(i == n)

    def reset_values(self):
        self.vals["curve"] = None
        self.apply_preset("default")

    def save(self):
        if not self.selected:
            return
        self.cfg["profiles"][self.selected].update(self.current_values())
        if not self._save_cfg():
            return
        self.core.override = None
        self.set_dirty(False)
        self._refresh_list(select=self.selected)

    def _save_cfg(self):
        if self.core.save():
            return True
        QMessageBox.critical(self, APP_NAME, t("save_failed"))
        return False

    def on_preview(self, on):
        self.core.previewing = on
        if on:
            self.core.apply_profile(self.current_values())
        else:
            self.core.deactivate()
        self.core.tick()

    def on_pause(self, on):
        if hasattr(self, "pause_btn") and self.pause_btn.isChecked() != on:
            self.pause_btn.blockSignals(True)
            self.pause_btn.setChecked(on)
            self.pause_btn.blockSignals(False)
        if hasattr(self, "pause_btn"):
            self.pause_btn.setToolTip(t("paused_short") if on else t("pause"))
        if on and self.preview_sw.isChecked():
            self.preview_sw.blockSignals(True)
            self.preview_sw.setChecked(False)
            self.preview_sw.blockSignals(False)
        self.core.set_paused(on)
        self.ctrl.sync_tray()

    def on_monitor_only(self, on):
        self.cfg["game_monitor_only"] = bool(on)
        self._save_cfg()
        self.core.active = None  # volta a aplicar já com a nova regra
        self.core.tick()

    def on_notify(self, on):
        self.cfg["notify"] = on
        self._save_cfg()
        if on:
            self.core.toast(t("notif_on"), t("notif_on_sub"))

    def on_autostart(self, on):
        try:
            autostart_set(on)
        except OSError as e:
            QMessageBox.critical(self, APP_NAME, t("autostart_failed", err=e))

    # ---------- adding and removing games ----------
    def _add(self, exe, path=None, name=None, refresh=True):
        exe = exe.lower()
        if exe == DESKTOP or exe in SELF_NAMES or exe == os.path.basename(sys.executable).lower():
            QMessageBox.information(self, APP_NAME, t("self_app"))
            return
        if exe not in self.cfg["profiles"]:
            self.cfg["profiles"][exe] = dict(DEFAULT_PROFILE, name=name or os.path.splitext(exe)[0].title())
        if path and not self.cfg["profiles"][exe].get("path"):
            self.cfg["profiles"][exe]["path"] = path
            self._forget_icon(exe)
        if refresh:
            self._save_cfg()
            self._refresh_list(select=exe)

    def remove_profile(self):
        if self.selected and self.selected != DESKTOP and ask(self, t("remove_confirm", exe=self.selected)):
            exe = self.selected
            del self.cfg["profiles"][exe]
            try:
                os.remove(capture_path(exe))
            except OSError:
                pass
            self._save_cfg()
            if self.core.active == exe:
                self.core.deactivate()
            self.selected = None
            self.core.override = None
            self.dirty = False
            self._refresh_list()

    def _dialog(self, title, w, h):
        dlg = QDialog(self)
        dlg.setWindowTitle(title)
        dlg.resize(w, h)
        dlg.setAttribute(Qt.WA_DeleteOnClose)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(22, 20, 20, 20)
        v.setSpacing(4)
        v.addWidget(label(title, 20, bold=True))
        return dlg, v

    def _list_box(self):
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setObjectName("listBox")
        inner = QWidget()
        inner.setObjectName("listInner")
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(3)
        area.setWidget(inner)
        return area, lay

    def open_add_dialog(self):
        dlg, v = self._dialog(t("add_game_title"), 520, 560)
        v.addWidget(label(t("add_game_hint"), 12, "muted", wrap=True))
        v.addSpacing(10)
        area, lay = self._list_box()
        for exe, title, path in list_windows():
            pil = game_icon(exe, path) if exe in self.cfg["profiles"] else None
            if pil is None:
                try:
                    pil = extract_icon_small(path)
                except Exception:
                    pil = None
            b = QPushButton(f"  {exe}\n  {title[:55]}")
            b.setObjectName("listButton")
            b.setFont(font(12))
            b.setMinimumHeight(52)
            b.setCursor(Qt.PointingHandCursor)
            pm = pil_pixmap(pil, 28)
            if pm:
                b.setIcon(QIcon(pm))
                b.setIconSize(QSize(28, 28))
            b.clicked.connect(lambda _=False, x=exe, pth=path: (dlg.close(), self._add(x, pth)))
            lay.addWidget(b)
        lay.addStretch()
        v.addWidget(area, 1)
        v.addSpacing(10)
        v.addWidget(button(t("detect_installed", src=SCAN_SOURCES), "secondary", height=40, bold=False,
                           command=lambda: (dlg.close(), self.open_scan_dialog())))
        row = QHBoxLayout()
        row.addWidget(button(t("detect_5s"), height=40, command=lambda: (dlg.close(), self.detect(5))))
        row.addWidget(button(t("browse_for", label=APP_FILE_LABEL), "secondary", height=40, bold=False,
                             command=lambda: (dlg.close(), self.browse())))
        v.addSpacing(6)
        v.addLayout(row)
        dlg.open()
        return dlg

    def open_scan_dialog(self):
        dlg, v = self._dialog(t("installed_games"), 560, 620)
        info = label(t("searching", src=SCAN_SOURCES), 12, "muted", wrap=True)
        v.addWidget(info)
        v.addSpacing(10)
        area, lay = self._list_box()
        spinner = QProgressBar()
        spinner.setRange(0, 0)
        spinner.setFixedHeight(6)
        spinner.setTextVisible(False)
        lay.addSpacing(40)
        lay.addWidget(spinner)
        lay.addStretch()
        v.addWidget(area, 1)
        v.addSpacing(10)
        btn = button(t("add_selected"), height=42, size=14)
        btn.setEnabled(False)
        v.addWidget(btn)

        def work():
            games = scan_installed_games()
            icons = {}
            for _n, _s, path in games:
                try:
                    icons[path] = extract_icon_small(path)
                except Exception:
                    icons[path] = None
            return games, icons

        def done(res):
            while lay.count():
                it = lay.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()
            games, icons = res.get("value", ([], {}))
            info.setText(t("found_games", n=len(games)) if games else t("no_games_found"))
            checks = []
            for name, store, path in games:
                exe = os.path.basename(path).lower()
                have = exe in self.cfg["profiles"]
                row = QWidget()
                row.setObjectName("transparent")
                rl = QHBoxLayout(row)
                rl.setContentsMargins(6, 3, 6, 3)
                cb = QCheckBox()
                rl.addWidget(cb)
                badge = QLabel()
                badge.setFixedSize(32, 32)
                badge.setAlignment(Qt.AlignCenter)
                badge.setStyleSheet(f"background: {C['card2']}; border-radius: 8px;")
                pm = pil_pixmap(icons.get(path), 28)
                if pm:
                    badge.setPixmap(pm)
                else:
                    badge.setText(name[:1])
                rl.addWidget(badge)
                col = QVBoxLayout()
                col.setSpacing(0)
                col.addWidget(label(name, 13, bold=True))
                col.addWidget(label(f"{store} · {os.path.basename(path)}", 11, "muted"))
                rl.addLayout(col, 1)
                if have:
                    cb.setEnabled(False)
                    rl.addWidget(label(t("already_added"), 11, "ok"))
                else:
                    checks.append((cb, name, path))
                lay.addWidget(row)
            lay.addStretch()

            def add_selected():
                chosen = [(n, p) for c, n, p in checks if c.isChecked()]
                for n, p in chosen:
                    self._add(os.path.basename(p), p, name=n, refresh=False)
                self._save_cfg()
                dlg.close()
                self._refresh_list(select=os.path.basename(chosen[0][1]).lower() if chosen else None)

            btn.clicked.connect(add_selected)
            btn.setEnabled(True)

        run_bg(dlg, work, done, 200)
        dlg.open()
        return dlg

    def detect(self, remaining):
        try:
            self._detect(remaining)
        except RuntimeError:
            self.core.detecting = False  # a janela foi fechada durante a contagem

    def _detect(self, remaining):
        if remaining > 0:
            self.core.detecting = True
            self.status.setText(t("detecting", s=remaining))
            self.status_dot.setStyleSheet(f"color: {C['warn']}; background: transparent;")
            QTimer.singleShot(1000, lambda: self.detect(remaining - 1))
            return
        self.core.detecting = False
        path = foreground_path()
        self.ctrl.show_window()
        if path:
            self._add(os.path.basename(path), path)

    def browse(self):
        filters = ";;".join(f"{name} ({pattern})" for name, pattern in APP_FILETYPES)
        path, _ = QFileDialog.getOpenFileName(self, t("choose_game"), "", filters)
        if path:
            self._add(os.path.basename(path), os.path.normpath(path))

    # ---------- updates ----------
    def check_updates(self, done=None):
        def finished(res):
            self.ctrl.update_checked = True
            if "value" in res:
                self.ctrl.update_info = res["value"]
                if updater.is_newer(res["value"]["version"], self.version):
                    self._show_update_card()
            if done:
                done("value" in res)

        run_bg(self, updater.fetch_latest, finished, 250)

    def _show_update_card(self):
        info = self.ctrl.update_info
        if info and updater.is_newer(info["version"], self.version):
            self.update_badge.setText(info["version"])
            self.update_card.show()
            self.update_chip.show()

    def open_updates_dialog(self):
        old = getattr(self, "_upd_dlg", None)
        try:
            if old is not None and old.isVisible():
                old.raise_()
                return
        except RuntimeError:
            pass
        dlg = QDialog(self)
        dlg.setAttribute(Qt.WA_DeleteOnClose)
        self._upd_dlg = dlg
        dlg.setWindowTitle(t("updates"))
        dlg.resize(540, 640)
        dlg.setMinimumSize(480, 560)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(24, 22, 24, 22)
        v.addWidget(label(t("updates"), 22, bold=True))
        v.addSpacing(8)
        self._upd_body = QWidget()
        self._upd_body.setObjectName("transparent")
        self._upd_lay = QVBoxLayout(self._upd_body)
        self._upd_lay.setContentsMargins(0, 0, 0, 0)
        v.addWidget(self._upd_body, 1)
        self._render_updates()
        if not self.packaged and self.ctrl.update_info is None:
            self.check_updates(done=lambda ok: self._render_updates(failed=not ok))
        dlg.open()
        return dlg

    def _version_box(self, text, value, highlight=False):
        box = Card(radius=14, color=C["card2"] if highlight else C["card"],
                   border=C["accent"] if highlight else None)
        box.lay.setContentsMargins(16, 14, 16, 12)
        box.lay.setSpacing(0)
        box.lay.addWidget(label(text, 12, "text" if highlight else "muted"))
        box.lay.addWidget(label(value, 24, bold=True))
        return box

    def _render_updates(self, failed=False):
        try:
            lay = self._upd_lay
            lay.count()
        except (AttributeError, RuntimeError):
            return
        self._clear(lay)
        info = self.ctrl.update_info
        newer = bool(info) and updater.is_newer(info["version"], self.version)

        row = QHBoxLayout()
        row.addWidget(self._version_box(t("installed_version"), self.version), 1)
        if info:
            row.addWidget(self._version_box(t("new_version") if newer else t("latest_version"), info["version"],
                                            highlight=newer), 1)
        lay.addLayout(row)
        lay.addSpacing(12)

        notes = Card(radius=14)
        if self.packaged:
            msg, color = t("store_updates"), "text"
        elif info is None:
            msg, color = (t("check_failed"), "warn") if failed else (t("checking"), "muted")
        elif not newer:
            msg, color = t("up_to_date"), "ok"
        else:
            msg, color = None, None
        if msg:
            notes.lay.addWidget(label(msg, 13, color, wrap=True))
        if info and newer:
            notes.lay.addWidget(label(t("whats_new"), 15, bold=True))
            for line in info["notes"] or [t("no_notes")]:
                item = QHBoxLayout()
                tick = label("✓", 13, "ok", bold=True)
                tick.setAlignment(Qt.AlignTop)
                item.addWidget(tick)
                item.addWidget(label(line, 13, "#c9ccd6", wrap=True), 1)
                notes.lay.addLayout(item)
        notes.lay.addStretch()
        if not self.packaged:
            link = QPushButton(t("all_versions"))
            link.setObjectName("link")
            link.setFont(font(12, underline=True))
            link.setCursor(Qt.PointingHandCursor)
            link.clicked.connect(lambda: webbrowser.open(updater.RELEASES_URL))
            notes.lay.addWidget(link, 0, Qt.AlignLeft)
        lay.addWidget(notes, 1)
        lay.addSpacing(12)

        if self.packaged:
            lay.addWidget(button(t("close"), "secondary", height=44, size=14, command=self._upd_dlg.close))
            return
        self._update_actions(lay, info, newer, failed)

        lay.addSpacing(14)
        auto = Switch(t("auto_check"))
        auto.setFont(font(13, True))
        auto.setChecked(self.cfg["check_updates"])

        def toggle(on):
            self.cfg["check_updates"] = on
            self._save_cfg()

        auto.toggled.connect(toggle)
        lay.addWidget(auto)
        sub = label(t("auto_check_sub"), 12, "muted", wrap=True)
        sub.setContentsMargins(46, 0, 0, 0)
        lay.addWidget(sub)

    def _clear(self, lay):
        while lay.count():
            it = lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                self._clear(it.layout())

    def _update_actions(self, lay, info, newer, failed):
        if info is None:
            if failed:
                lay.addWidget(button(t("check_now"), "secondary", height=44, size=14, command=lambda: (
                    self._render_updates(), self.check_updates(done=lambda ok: self._render_updates(failed=not ok)))))
            return
        if not newer:
            return
        if self.update_state == "downloading":
            lay.addWidget(label(t("downloading", v=info["version"]), 13))
            self._upd_bar = QProgressBar()
            self._upd_bar.setRange(0, 1000)
            self._upd_bar.setTextVisible(False)
            self._upd_bar.setFixedHeight(10)
            self._upd_bar.setValue(int(getattr(self, "_upd_progress", 0.0) * 1000))
            lay.addWidget(self._upd_bar)
            lay.addWidget(label(t("download_hint"), 12, "muted"))
            return
        if self.update_state == "ready":
            row = QHBoxLayout()
            row.addWidget(label(t("ready_restart", v=info["version"]), 13, "ok"), 1)
            row.addWidget(button(t("restart_now"), height=44, size=14, command=self.restart_with_update))
            lay.addLayout(row)
            return
        if self.update_state == "failed":
            lay.addWidget(label(t("download_failed"), 12, "warn", wrap=True))
        row = QHBoxLayout()
        if updater.can_self_update() and info.get("download"):
            primary, cmd = t("download_install"), self.download_update
        else:
            primary, cmd = t("download_page"), lambda: webbrowser.open(info["page"])
        row.addWidget(button(primary, height=44, size=14, command=cmd), 1)
        later = button(t("later"), "secondary", height=44, size=14, command=self._upd_dlg.close)
        later.setFixedWidth(130)
        row.addWidget(later)
        lay.addLayout(row)

    def download_update(self):
        self.update_state = "downloading"
        self._upd_progress = 0.0
        self._render_updates()

        def progress(f):
            self._upd_progress = f

        def tick_bar():
            try:
                self._upd_bar.setValue(int(self._upd_progress * 1000))
            except (AttributeError, RuntimeError):
                pass

        bar_timer = QTimer(self)
        bar_timer.timeout.connect(tick_bar)
        bar_timer.start(150)

        def done(res):
            bar_timer.stop()
            if "value" in res:
                self.update_file = res["value"]
                self.update_state = "ready"
            else:
                self.update_state = "failed"
            self._render_updates()

        run_bg(self, lambda: updater.download(self.ctrl.update_info, progress), done)

    def restart_with_update(self):
        if not self.update_file:
            return
        if self.dirty and not ask(self, t("unsaved_quit")):
            return
        try:
            updater.install_and_restart(self.update_file)
        except Exception:
            self.update_state = "failed"
            self._render_updates()
            return
        self.dirty = False
        self.ctrl.quit()

    # ---------- navegação (botões de recuar/avançar do rato) ----------
    def _nav_state(self):
        if self.pages.currentIndex() == 1:
            return ("presets",)
        return ("editor", self.selected, self.editor_tabs.currentIndex())

    def _nav_push(self):
        if getattr(self, "_nav_lock", True) or not hasattr(self, "_nav"):
            return
        try:
            s = self._nav_state()
        except RuntimeError:
            return
        if self._nav and self._nav[self._nav_i] == s:
            return
        del self._nav[self._nav_i + 1:]
        self._nav.append(s)
        del self._nav[:-50]
        self._nav_i = len(self._nav) - 1

    def nav_go(self, step):
        j = self._nav_i + step
        if not 0 <= j < len(self._nav):
            return False
        target = self._nav[j]
        self._nav_lock = True
        try:
            if target[0] == "presets":
                self.show_presets_page()
            elif target[1] in self.cfg["profiles"]:
                self.select_profile(target[1])
                if self.selected == target[1]:
                    self.show_editor_tab(target[2])
        finally:
            self._nav_lock = False
        if self._nav_state() == target:
            self._nav_i = j
        return True

    def eventFilter(self, obj, e):
        if e.type() == QEvent.MouseButtonPress and e.button() in (Qt.BackButton, Qt.ForwardButton):
            if isinstance(obj, QWidget) and obj.window() is self and not (isinstance(obj, KeyButton) and obj.waiting):
                self.nav_go(-1 if e.button() == Qt.BackButton else 1)
                return True
        return super().eventFilter(obj, e)

    # ---------- window ----------
    def closeEvent(self, e):
        if self.dirty and not self.ctrl.quitting and not ask(self, t("unsaved_close")):
            e.ignore()
            return
        if self.preview_sw.isChecked():
            self.core.previewing = False
            self.core.deactivate()
        self.core.override = None
        self.core.detecting = False
        e.accept()
        QApplication.instance().removeEventFilter(self)
        self.ctrl.window_closed()


QSS = f"""
QWidget {{ color: {C['text']}; }}
QMainWindow, QDialog, QWidget#root {{ background: {C['bg']}; }}
QFrame#side {{ background: {C['side']}; }}
QFrame#topbar {{ background: {C['side']}; border-bottom: 1px solid #171a20; }}
QFrame#popup {{ background: {C['card']}; border: 1px solid {C['line']}; }}
QPushButton#topTab {{ background: #0d0f13; color: #aab1bf; border: 1px solid #1f232b; border-radius: 0;
    padding: 0 12px; text-align: left; }}
QPushButton#topTab:hover {{ color: {C['text']}; border-color: #2f3540; }}
QPushButton#topTab:checked {{ color: {C['text']}; background: #15171c; border: 1px solid {C['accent']};
    border-bottom: 3px solid {C['accent']}; }}
QPushButton#topAdd {{ background: transparent; color: {C['text']}; border: 1px solid #2f3540; border-radius: 0; padding: 0; }}
QPushButton#topAdd:hover {{ background: #15171c; }}
QToolButton#tabClose {{ background: transparent; color: #8d94a3; border: 0; font-size: 15px; font-weight: 700; padding: 0; }}
QToolButton#tabClose:hover {{ background: #232833; color: {C['text']}; }}
QFrame#brandBtn {{ background: transparent; border: 1px solid transparent; }}
QFrame#brandBtn:hover {{ background: #15171c; border-color: #1f232b; }}
QPushButton#hzChip {{ background: #121418; color: {C['text']}; border: 1px solid #262a33; border-radius: 0; padding: 0 12px; }}
QPushButton#starBtn {{ background: transparent; border: none; border-radius: 0; padding: 0; }}
QPushButton#starBtn:hover {{ background: {C['card2']}; }}
QFrame#statusbar {{ background: {C['side']}; border-top: 1px solid #171a20; }}
QFrame#hintBox {{ background: {C['card2']}; border: 1px dashed #2f3540; }}
QFrame#dashedBox {{ background: transparent; border: 1px dashed #2f3540; }}
QLabel#keycapSmall {{ background: #1c2028; color: {C['text']}; border: 1px solid #2a2f3a; border-bottom: 4px solid #000;
    padding: 0 8px; }}
QPushButton#styleChip {{ background: #101318; color: #d9dde5; border: 1px solid #232833; border-radius: 0;
    text-align: left; padding: 0 12px; }}
QPushButton#styleChip:hover {{ border-color: {C['accent']}; color: {C['text']}; }}
QWidget#transparent, QScrollArea, QWidget#qt_scrollarea_viewport,
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollArea#listBox {{ background: {C['card']}; border-radius: 14px; }}
QWidget#listInner {{ background: {C['card']}; border-radius: 14px; }}
QPushButton {{ border: none; border-radius: 0; padding: 0 14px; }}
QPushButton#primary {{ background: {C['accent']}; color: {C['on_accent']}; }}
QPushButton#primary:hover {{ background: {C['accent_h']}; }}
QPushButton#primary:disabled {{ background: #2a2f3a; color: #6b7280; }}
QPushButton#secondary {{ background: {C['card2']}; color: {C['text']}; }}
QPushButton#secondary:hover {{ background: {C['line']}; }}
QPushButton#danger {{ background: transparent; color: {C['bad']}; border: 1px solid {C['line']}; }}
QPushButton#danger:hover {{ background: {C['card']}; }}
QPushButton#link {{ background: transparent; color: {C['text']}; padding: 0 4px; text-align: left; }}
QPushButton#link:hover {{ background: {C['card2']}; }}
QPushButton#listButton {{ background: transparent; text-align: left; padding: 4px 10px; }}
QPushButton#listButton:hover {{ background: {C['card2']}; }}
QLineEdit#title {{ background: transparent; border: none; padding: 0 4px; }}
QFrame#sideCard {{ background: {C['card']}; border: 1px solid {C['line']}; }}
QLabel#codeTicket {{ color: {C['text']}; background: {C['side']}; border: 1px solid #30343f; }}
QLineEdit#codeEntry {{ background: {C['side']}; color: {C['text']}; border: 1px solid #30343f; padding: 0 10px; }}
QLineEdit#codeEntry:focus {{ border: 1px solid {C['accent']}; }}
QLineEdit#codeEntry[state="ok"] {{ border: 2px solid {C['ok']}; }}
QLineEdit#codeEntry[state="bad"] {{ border: 2px solid {C['bad']}; }}
QComboBox {{ background: {C['card2']}; border: none; border-radius: 8px; padding: 0 10px; }}
QComboBox#accentCombo {{ background: {C['accent']}; color: {C['on_accent']}; }}
QComboBox#accentCombo:disabled {{ background: #2a2f3a; color: #8d94a3; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QPushButton#keycap {{ background: #1c2028; color: {C['text']}; border-radius: 0; border: 1px solid #2a2f3a;
    border-bottom: 4px solid #000; padding: 0 14px; }}
QPushButton#keycap:hover {{ background: #2c313c; }}
QPushButton#newCard {{ background: transparent; border: 2px dashed {C['line']}; border-radius: 14px;
    color: {C['muted']}; }}
QPushButton#newCard:hover {{ border-color: {C['accent']}; color: {C['text']}; }}
QPushButton#tab {{ background: transparent; color: #aab1bf; border: 1px solid #2a2f3a; border-radius: 0; padding: 0 16px; }}
QPushButton#tab:hover {{ color: {C['text']}; }}
QPushButton#tab:checked {{ background: {C['accent']}; color: {C['on_accent']}; }}
QListWidget {{ background: {C['card2']}; border: none; border-radius: 10px; padding: 4px; outline: none; }}
QListWidget::item {{ padding: 8px 10px; border-radius: 8px; }}
QListWidget::item:selected {{ background: {C['accent']}; color: {C['on_accent']}; }}
QListWidget::item:hover:!selected {{ background: {C['card']}; }}
QComboBox QAbstractItemView {{ background: {C['card2']}; border: 1px solid {C['line']};
    selection-background-color: {C['accent']}; selection-color: {C['on_accent']}; outline: none; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; background: {C['card2']};
    border: 1px solid {C['line']}; }}
QCheckBox::indicator:checked {{ background: {C['accent']}; border: 1px solid {C['accent']}; }}
QCheckBox::indicator:disabled {{ background: {C['line']}; }}
QProgressBar {{ background: {C['card2']}; border: none; border-radius: 5px; }}
QProgressBar::chunk {{ background: {C['accent']}; border-radius: 5px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {C['line']}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {C['muted']}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    height: 0; background: none; }}
QMessageBox {{ background: {C['bg']}; }}
QMenu {{ background: {C['card']}; border: 1px solid {C['line']}; padding: 4px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {C['accent']}; color: {C['on_accent']}; }}
QToolTip {{ background: {C['card2']}; color: {C['text']}; border: 1px solid {C['line']}; padding: 6px; }}
"""

SERVER_NAME = "KolorsyncInstance"


class Controller(QObject):
    """Liga o núcleo, o ícone na área de notificação e a janela (que só existe quando está aberta)."""

    def __init__(self, app, start_minimized=False):
        super().__init__()
        self.app = app
        self.core = Core()
        self.window = None
        self.quitting = False
        self.packaged = is_packaged()
        self.version = updater.current_version()
        self.update_info = None
        self.update_checked = False
        self.server = QLocalServer(self)
        QLocalServer.removeServer(SERVER_NAME)
        if self.server.listen(SERVER_NAME):
            self.server.newConnection.connect(self._on_connection)
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(app_icon(), self)
            self.tray.setToolTip(APP_NAME)
            menu = QMenu()
            open_act = QAction(t("tray_open"), menu)
            open_act.triggered.connect(self.show_window)
            self.pause_act = QAction(t("pause"), menu, checkable=True)
            self.pause_act.setChecked(self.core.cfg["paused"])
            self.pause_act.toggled.connect(self._tray_pause)
            quit_act = QAction(t("tray_quit"), menu)
            quit_act.triggered.connect(self.quit)
            for a in (open_act, self.pause_act):
                menu.addAction(a)
            menu.addSeparator()
            menu.addAction(quit_act)
            self._menu = menu
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(self._tray_activated)
            self.tray.show()
        app.setQuitOnLastWindowClosed(self.tray is None)
        if not start_minimized or self.tray is None:
            self.show_window()
        else:
            QTimer.singleShot(3000, trim_memory)

    def _on_connection(self):
        sock = self.server.nextPendingConnection()
        if sock:
            sock.disconnectFromServer()
        self.show_window()

    def _tray_activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_window()

    def _tray_pause(self, on):
        if on != self.core.cfg["paused"]:
            self.core.set_paused(on)
            if self.window is not None:
                self.window.pause_sw.blockSignals(True)
                self.window.pause_sw.setChecked(on)
                self.window.pause_sw.blockSignals(False)

    def sync_tray(self):
        if self.tray is not None:
            self.pause_act.blockSignals(True)
            self.pause_act.setChecked(self.core.cfg["paused"])
            self.pause_act.blockSignals(False)

    def show_window(self):
        if self.window is None:
            self.window = MainWindow(self)
        self.window.show()
        self.window.setWindowState(self.window.windowState() & ~Qt.WindowMinimized)
        self.window.raise_()
        self.window.activateWindow()

    def window_closed(self):
        self.window = None
        if self.quitting or self.tray is None:
            return
        QTimer.singleShot(1500, trim_memory)
        # Sempre que se fecha a janela, lembra que a app continua junto ao relógio.
        self.core.toast(t("tray_hint"), t("tray_hint_sub"))

    def quit(self):
        self.quitting = True
        if self.window is not None:
            self.window.close()
        self.core.cleanup()
        if self.tray is not None:
            self.tray.hide()
        self.app.quit()


def notify_running_instance():
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    ok = sock.waitForConnected(800)
    sock.disconnectFromServer()
    return ok


def _write_diag(path, ctrl):
    """Só para a comparação de builds no GitHub: grava como a app arrancou e fecha-a logo."""
    import json
    try:
        info = {"frozen": is_frozen(), "exe": app_exe(), "version": updater.current_version(),
                "icon": os.path.isfile(resource_path(os.path.join("assets", "kolorsync_256.png"))),
                "window": ctrl.window is not None, "font": FONT, "display": DISPLAY}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(info, f)
    finally:
        ctrl.quit()


def main(argv=None):
    argv = sys.argv if argv is None else argv
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("rubenbap.Kolorsync")
        except Exception:
            pass
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    pal = app.palette()
    for role, color in ((QPalette.Window, C["bg"]), (QPalette.Base, C["card2"]), (QPalette.AlternateBase, C["card"]),
                        (QPalette.Button, C["card2"]), (QPalette.Text, C["text"]), (QPalette.WindowText, C["text"]),
                        (QPalette.ButtonText, C["text"]), (QPalette.Highlight, C["accent"]),
                        (QPalette.HighlightedText, "#ffffff"), (QPalette.ToolTipBase, C["card2"]),
                        (QPalette.ToolTipText, C["text"]), (QPalette.PlaceholderText, C["muted"])):
        pal.setColor(role, QColor(color))
    app.setPalette(pal)
    load_fonts()
    app.setWindowIcon(app_icon())
    app.setStyleSheet(QSS)
    if FONT:
        app.setFont(font(12))
    if not acquire_single_instance():
        if not notify_running_instance():
            QMessageBox.information(None, APP_NAME, t("already_open"))
        return 0
    ctrl = Controller(app, start_minimized="--minimized" in argv)
    if os.environ.get("KOLORSYNC_DIAG"):
        QTimer.singleShot(0, lambda: _write_diag(os.environ["KOLORSYNC_DIAG"], ctrl))
    import atexit
    import signal
    atexit.register(ctrl.core.cleanup)
    try:
        signal.signal(signal.SIGTERM, lambda *_: ctrl.quit())
    except (ValueError, OSError):
        pass
    try:
        return app.exec()
    finally:
        ctrl.core.cleanup()


if __name__ == "__main__":
    sys.exit(main())
