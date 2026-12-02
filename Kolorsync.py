import os
import sys
import tkinter as tk
from tkinter import messagebox, filedialog

from kolorsync_common import t
import kolorsync_update as updater

try:
    import customtkinter as ctk
except ImportError:
    sys.exit(t("missing_ctk"))

if sys.platform == "win32":
    from platform_win import *
elif sys.platform == "darwin":
    from platform_mac import *
else:
    sys.exit(t("unsupported_os"))

import colorsys
import webbrowser

C = {
    "bg": "#0e0f13", "side": "#14161b", "card": "#1b1e25", "card2": "#22262f",
    "line": "#2a2f3a", "text": "#eceef2", "muted": "#8b90a0",
    "accent": "#7c5cff", "accent_h": "#6847f5", "ok": "#34d399", "warn": "#fbbf24", "bad": "#f87171",
}
FONT = ".AppleSystemUIFont" if sys.platform == "darwin" else "Segoe UI"

SLIDER_COLORS = {
    "gamma": ["#6d4aff", "#c084fc"],
    "brightness": ["#f59e0b", "#fde047"],
    "contrast": ["#0891b2", "#67e8f9"],
    "red": ["#dc2626", "#fb7185"],
    "green": ["#16a34a", "#bef264"],
    "blue": ["#2563eb", "#38bdf8"],
    "vibrance": ["#7c5cff", "#ec4899", "#fb923c", "#facc15"],
}


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class AutoScrollFrame(ctk.CTkFrame):
    STEP = 70

    def __init__(self, master, bg):
        super().__init__(master, fg_color=bg, corner_radius=0)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.bar = ctk.CTkScrollbar(self, command=self.canvas.yview, width=12,
                                    button_color="#2a2f3a", button_hover_color="#8b90a0")
        self.canvas.configure(yscrollcommand=self.bar.set)
        # A barra fica sempre no lugar (invisível quando não é precisa): se aparecesse e
        # desaparecesse, a largura do painel mudava e tudo era reorganizado ao mudar a altura.
        self._bg = bg
        self.bar.grid(row=0, column=1, sticky="ns", padx=(4, 0))
        self._bar_colors(False)
        self.inner = ctk.CTkFrame(self.canvas, fg_color=bg, corner_radius=0)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self._bar_on = False
        self._width, self._width_job = None, None
        self.inner.bind("<Configure>", lambda _e: self._update())
        self.canvas.bind("<Configure>", self._on_canvas)
        self.after(200, lambda: self.canvas.bind_all("<MouseWheel>", self._on_wheel, add="+"))

    def _on_canvas(self, e):
        # Enquanto a janela está a ser redimensionada, o conteúdo mantém a largura e só é
        # reorganizado uma vez no fim: reorganizar todos os cartões a cada pixel causava o "lag".
        if self._width is None:
            self._apply_width(e.width)
        elif e.width != self._width:
            if self._width_job:
                self.after_cancel(self._width_job)
            self._width_job = self.after(120, lambda w=e.width: self._apply_width(w))
        self._update()

    def _apply_width(self, width):
        self._width_job = None
        self._width = width
        self.canvas.itemconfigure(self._win, width=width)

    def _update(self):
        self.canvas.configure(scrollregion=(0, 0, 0, self.inner.winfo_reqheight()))
        need = self.inner.winfo_reqheight() > self.canvas.winfo_height() + 1
        if need != self._bar_on:
            self._bar_colors(need)
            if not need:
                self.canvas.yview_moveto(0)
        self._bar_on = need

    def _bar_colors(self, visible):
        if visible:
            self.bar.configure(button_color="#2a2f3a", button_hover_color="#8b90a0")
        else:
            self.bar.configure(button_color=self._bg, button_hover_color=self._bg)

    def _on_wheel(self, e):
        try:
            if not self._bar_on or not self.canvas.winfo_ismapped():
                return
            x0, y0 = self.canvas.winfo_rootx(), self.canvas.winfo_rooty()
            if not (x0 <= e.x_root < x0 + self.canvas.winfo_width() and
                    y0 <= e.y_root < y0 + self.canvas.winfo_height()):
                return
        except tk.TclError:
            return
        notches = e.delta / 120 if abs(e.delta) >= 120 else e.delta / 3
        px = int(-notches * self.STEP) or (-12 if e.delta > 0 else 12)
        self.canvas.yview_scroll(px, "units")


class GlowSlider(tk.Canvas):
    H = 30

    def __init__(self, master, from_, to, step, colors, command=None, bg="#1b1e25"):
        super().__init__(master, height=self.H, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.lo, self.hi, self.step = from_, to, step
        self.colors = [_hex(c) for c in colors]
        self.command, self.bgc = command, _hex(bg)
        self.value, self.enabled, self._img = from_, True, None
        self._last_w, self._job = None, None
        self.bind("<Configure>", self._on_resize)
        self.bind("<Button-1>", self._click)
        self.bind("<B1-Motion>", self._click)

    def _on_resize(self, e):
        if e.width == self._last_w:
            return
        self._last_w = e.width
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(60, self._draw)

    def set(self, v):
        self.value = min(max(v, self.lo), self.hi)
        self._draw()

    def get(self):
        return self.value

    def configure_state(self, enabled):
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw()

    def _x_to_v(self, x):
        w = max(self.winfo_width(), 50)
        pad = self.H / 2
        f = min(max((x - pad) / (w - 2 * pad), 0), 1)
        v = self.lo + f * (self.hi - self.lo)
        return round(round(v / self.step) * self.step, 4)

    def _click(self, e):
        if not self.enabled:
            return
        v = self._x_to_v(e.x)
        if v != self.value:
            self.set(v)
            if self.command:
                self.command(v)

    def _gradient(self, n):
        cols, out = self.colors, []
        for i in range(n):
            t = i / max(n - 1, 1) * (len(cols) - 1)
            k = min(int(t), len(cols) - 2)
            f = t - k
            a, b = cols[k], cols[k + 1]
            out.append(tuple(int(a[j] + (b[j] - a[j]) * f) for j in range(3)))
        return out

    def _draw(self):
        from PIL import Image, ImageDraw, ImageFilter, ImageTk
        self._job = None
        w = self.winfo_width()
        if w < 20:
            return
        ss, H = 2, self.H
        W2, H2 = w * ss, H * ss
        img = Image.new("RGBA", (W2, H2), self.bgc + (255,))
        pad, th = H2 // 2, 14 * ss
        y0, y1 = H2 // 2 - th // 2, H2 // 2 + th // 2
        f = (self.value - self.lo) / (self.hi - self.lo) if self.hi > self.lo else 0
        x_end = int(pad + f * (W2 - 2 * pad))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([pad - th // 2, y0, W2 - pad + th // 2, y1], radius=th // 2, fill=(37, 42, 52, 255))
        if self.enabled and x_end > pad - th // 2:
            grad = Image.new("RGBA", (W2, H2))
            gl = self._gl = getattr(self, "_gl", None) or self._gradient(256)
            x0 = pad - th // 2
            strip = Image.new("RGBA", (256, 1))
            strip.putdata([c + (255,) for c in gl])
            grad.paste(strip.resize((x_end - x0 + 1, H2), Image.BILINEAR), (x0, 0))
            mask = Image.new("L", (W2, H2), 0)
            ImageDraw.Draw(mask).rounded_rectangle([pad - th // 2, y0, x_end + th // 2, y1], radius=th // 2, fill=255)
            glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            glow.paste(grad, (0, 0), mask)
            # Desfocar numa cópia reduzida é muito mais rápido e o brilho fica igual.
            small = glow.resize((max(W2 // 4, 1), max(H2 // 4, 1)), Image.BILINEAR)
            glow = small.filter(ImageFilter.GaussianBlur(1.5 * ss)).resize((W2, H2), Image.BILINEAR)
            r, g, b, a = glow.split()
            glow.putalpha(a.point(lambda v: int(v * 0.45)))
            img = Image.alpha_composite(img, glow)
            fill = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            fill.paste(grad, (0, 0), mask)
            img = Image.alpha_composite(img, fill)
            dot = gl[-1] if f > 0 else gl[0]
        else:
            dot = (90, 96, 110)
        d = ImageDraw.Draw(img)
        r = 11 * ss
        cy = H2 // 2
        m = r + 8 * ss
        shadow = Image.new("RGBA", (2 * m, 2 * m), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).ellipse([m - r, m - r + 2 * ss, m + r, m + r + 2 * ss], fill=(0, 0, 0, 150))
        shadow = shadow.filter(ImageFilter.GaussianBlur(3 * ss))
        layer = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        layer.paste(shadow, (x_end - m, cy - m))
        img = Image.alpha_composite(img, layer)
        d = ImageDraw.Draw(img)
        knob = (255, 255, 255) if self.enabled else (120, 126, 140)
        d.ellipse([x_end - r, cy - r, x_end + r, cy + r], fill=knob + (255,))
        d.ellipse([x_end - 4 * ss, cy - 4 * ss, x_end + 4 * ss, cy + 4 * ss], fill=dot + (255,))
        self._img = ImageTk.PhotoImage(img.resize((w, H), Image.LANCZOS))
        self.delete("all")
        self.create_image(0, 0, image=self._img, anchor="nw")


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


def curve(p, x):
    out = []
    for mult in (p["red"], p["green"], p["blue"]):
        v = x ** (1.0 / max(p["gamma"], 0.05))
        v = (v - 0.5) * p["contrast"] + 0.5 + p["brightness"]
        out.append(min(max(v * mult, 0.0), 1.0))
    return out


def adjust_rgb(p, rgb):
    r, g, b = rgb
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    s = min(s * (1 + (p["vibrance"] - 50) / 50 * 0.8), 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    res = []
    for ch, val in enumerate((r, g, b)):
        res.append(curve(p, val)[ch])
    return res


def hexc(rgb):
    return "#%02x%02x%02x" % tuple(int(c * 255) for c in rgb)


class App(ctk.CTk):
    def __init__(self, start_minimized=False):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=C["bg"])
        self.title(APP_NAME)
        set_window_icon(self)
        self.geometry("1120x720")
        self.minsize(980, 640)

        self.cfg = load_config()
        self.nv = make_saturation()
        self.selected = None
        self.active = None
        self.previewing = False
        self.dirty = False
        self.vals = dict(DEFAULT_PROFILE)
        self.sliders = {}
        self.list_items = {}
        self.packaged = is_packaged()
        self.version = updater.current_version()
        self.update_info = None
        self.update_state = "idle"
        self.update_file = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_main()
        self._refresh_list()

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        if start_minimized:
            self.iconify()
        self.after(300, self.tick)
        if not self.packaged and self.cfg["check_updates"]:
            self.after(4000, self.check_updates)

    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=290, corner_radius=0, fg_color=C["side"])
        sb.grid(row=0, column=0, sticky="nsw")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(3, weight=1)
        sb.grid_columnconfigure(0, weight=1)

        logo = ctk.CTkFrame(sb, fg_color="transparent")
        logo.grid(row=0, column=0, sticky="ew", padx=22, pady=(26, 4))
        ctk.CTkLabel(logo, text="", image=self.brand(40)).pack(side="left")
        txt = ctk.CTkFrame(logo, fg_color="transparent")
        txt.pack(side="left", padx=12)
        ctk.CTkLabel(txt, text="Kolorsync", font=(FONT, 20, "bold"), text_color=C["text"]).pack(anchor="w")
        ctk.CTkLabel(txt, text=t("tagline"), font=(FONT, 12), text_color=C["muted"]).pack(anchor="w")

        ctk.CTkButton(sb, text=t("add_game"), height=42, corner_radius=12, font=(FONT, 14, "bold"),
                      fg_color=C["accent"], hover_color=C["accent_h"],
                      command=self.open_add_dialog).grid(row=1, column=0, sticky="ew", padx=20, pady=(22, 14))

        ctk.CTkLabel(sb, text=t("your_games"), font=(FONT, 11, "bold"), text_color=C["muted"]
                     ).grid(row=2, column=0, sticky="w", padx=24, pady=(4, 6))
        self.list_frame = ctk.CTkScrollableFrame(sb, fg_color="transparent", corner_radius=0)
        self.list_frame.grid(row=3, column=0, sticky="nsew", padx=10)

        self._build_monitor_card(sb)

        self.update_card = ctk.CTkFrame(sb, fg_color="#1d1830", corner_radius=14, border_width=1,
                                        border_color=C["accent"])
        head = ctk.CTkFrame(self.update_card, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(12, 2))
        ctk.CTkLabel(head, text=t("update_available"), font=(FONT, 13, "bold"), text_color=C["text"]).pack(side="left")
        self.update_badge = ctk.CTkLabel(head, text="", font=(FONT, 11, "bold"), text_color="#ffffff",
                                         fg_color=C["accent"], corner_radius=10, height=20)
        self.update_badge.pack(side="right")
        ctk.CTkLabel(self.update_card, text=t("update_card_sub"), font=(FONT, 12), text_color="#b4b8c6",
                     anchor="w").pack(fill="x", padx=14)
        ctk.CTkButton(self.update_card, text=t("see_whats_new"), height=32, corner_radius=9, font=(FONT, 13, "bold"),
                      fg_color=C["accent"], hover_color=C["accent_h"],
                      command=self.open_updates_dialog).pack(fill="x", padx=14, pady=(8, 12))

        bottom = ctk.CTkFrame(sb, fg_color=C["card"], corner_radius=14)
        bottom.grid(row=6, column=0, sticky="ew", padx=16, pady=(8, 16))
        self.paused = tk.BooleanVar(value=self.cfg["paused"])
        self.autostart = tk.BooleanVar(value=autostart_get())
        self.notify = tk.BooleanVar(value=self.cfg["notify"])
        packaged = self.packaged
        switches = [(t("pause"), self.paused, self.on_pause),
                    (t("notifications"), self.notify, self.on_notify)]
        if not packaged:
            switches.append((t("start_with", os=PLATFORM_NAME), self.autostart, self.on_autostart))
        for text, var, cmd in switches:
            ctk.CTkSwitch(bottom, text=text, variable=var, command=cmd, font=(FONT, 13),
                          progress_color=C["accent"], text_color=C["text"]
                          ).pack(anchor="w", padx=16, pady=8)
        if packaged:
            ctk.CTkButton(bottom, text=t("start_with", os=PLATFORM_NAME) + "…", height=30, corner_radius=8,
                          fg_color=C["card2"], hover_color=C["line"], text_color=C["text"], font=(FONT, 12),
                          command=open_startup_settings).pack(fill="x", padx=16, pady=(4, 4))
        ver = ctk.CTkFrame(bottom, fg_color="transparent")
        ver.pack(fill="x", padx=16, pady=(2, 10))
        ctk.CTkLabel(ver, text=t("version_line", v=self.version), font=(FONT, 12), text_color=C["muted"]).pack(side="left")
        ctk.CTkButton(ver, text=t("updates"), width=10, height=24, corner_radius=6, font=(FONT, 12, "underline"),
                      fg_color="transparent", hover_color=C["card2"], text_color="#b9a8ff",
                      command=self.open_updates_dialog).pack(side="left", padx=(4, 0))

    def _build_monitor_card(self, sb):
        card = ctk.CTkFrame(sb, fg_color=C["card"], corner_radius=14)
        card.grid(row=4, column=0, sticky="ew", padx=16, pady=(8, 0))
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(top, text=t("monitor"), font=(FONT, 13, "bold"), text_color=C["text"]).pack(side="left")
        self.hz_lbl = ctk.CTkLabel(top, text="— Hz", font=(FONT, 18, "bold"), text_color=C["accent"])
        self.hz_lbl.pack(side="right")
        self.mon_var = tk.StringVar()
        self.mon_menu = ctk.CTkOptionMenu(card, variable=self.mon_var, values=["—"], height=30, corner_radius=8,
                                          fg_color=C["card2"], button_color=C["line"], button_hover_color=C["accent"],
                                          font=(FONT, 12), dropdown_font=(FONT, 12),
                                          command=lambda _v: self._refresh_monitor(rebuild=True))
        self.rate_var = tk.StringVar()
        self.rate_menu = ctk.CTkOptionMenu(card, variable=self.rate_var, values=["—"], height=32, corner_radius=8,
                                           fg_color=C["accent"], button_color=C["accent_h"],
                                           button_hover_color=C["accent_h"], font=(FONT, 13, "bold"),
                                           dropdown_font=(FONT, 13), command=self.on_rate_chosen)
        self.rate_menu.pack(fill="x", padx=16, pady=(4, 14))
        self.monitors = []
        self._refresh_monitor(rebuild=True)
        self.after(5000, self._monitor_loop)

    def _current_monitor(self):
        for m in self.monitors:
            if m["label"] == self.mon_var.get():
                return m
        return self.monitors[0] if self.monitors else None

    def _refresh_monitor(self, rebuild=False):
        try:
            mons = list_monitors()
        except Exception:
            mons = []
        changed = [m["label"] for m in mons] != [m["label"] for m in self.monitors]
        self.monitors = mons
        if not mons:
            self.hz_lbl.configure(text="— Hz")
            self.rate_menu.configure(values=[t("unavailable")], state="disabled")
            self.rate_var.set(t("unavailable"))
            return
        if rebuild or changed:
            labels = [m["label"] for m in mons]
            self.mon_menu.configure(values=labels)
            if self.mon_var.get() not in labels:
                self.mon_var.set(labels[0])
            if len(mons) > 1:
                self.mon_menu.pack(fill="x", padx=16, pady=(4, 0), before=self.rate_menu)
            else:
                self.mon_menu.pack_forget()
        m = self._current_monitor()
        self.hz_lbl.configure(text=f"{m['hz']} Hz")
        rates = m["rates"] or [m["hz"]]
        self.rate_menu.configure(values=[f"{r} Hz" for r in rates],
                                 state="normal" if len(rates) > 1 else "disabled")
        self.rate_var.set(f"{m['hz']} Hz")

    def _monitor_loop(self):
        if not getattr(self, "_confirming_hz", False):
            self._refresh_monitor()
        self.after(5000, self._monitor_loop)

    def on_rate_chosen(self, value):
        m = self._current_monitor()
        if not m:
            return
        new_hz, old_hz = int(value.split()[0]), m["hz"]
        if new_hz == old_hz:
            return
        try:
            ok = set_refresh_rate(m["id"], new_hz)
        except Exception:
            ok = False
        if not ok:
            messagebox.showerror(APP_NAME, t("hz_refused", hz=new_hz))
            self._refresh_monitor()
            return
        self._confirm_hz(m, old_hz, new_hz)

    def _confirm_hz(self, monitor, old_hz, new_hz):
        self._confirming_hz = True
        dlg = ctk.CTkToplevel(self, fg_color=C["bg"])
        dlg.title(t("hz_keep_title"))
        dlg.geometry("380x190")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.after(100, dlg.grab_set)
        ctk.CTkLabel(dlg, text=t("hz_now", hz=new_hz), font=(FONT, 18, "bold"), text_color=C["text"]
                     ).pack(pady=(22, 4))
        info = ctk.CTkLabel(dlg, text="", font=(FONT, 12), text_color=C["muted"])
        info.pack()
        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(pady=18)
        state = {"left": 15, "done": False}

        def finish(keep):
            if state["done"]:
                return
            state["done"] = True
            if not keep:
                try:
                    set_refresh_rate(monitor["id"], old_hz)
                except Exception:
                    pass
            self._confirming_hz = False
            if dlg.winfo_exists():
                dlg.destroy()
            self._refresh_monitor()

        def countdown():
            if state["done"] or not dlg.winfo_exists():
                return
            if state["left"] <= 0:
                finish(False)
                return
            info.configure(text=t("hz_countdown", hz=old_hz, s=state['left']))
            state["left"] -= 1
            dlg.after(1000, countdown)

        ctk.CTkButton(row, text=t("keep"), width=130, height=38, corner_radius=10, fg_color=C["accent"],
                      hover_color=C["accent_h"], font=(FONT, 13, "bold"),
                      command=lambda: finish(True)).pack(side="left", padx=6)
        ctk.CTkButton(row, text=t("revert_to", hz=old_hz), width=130, height=38, corner_radius=10,
                      fg_color=C["card2"], hover_color=C["line"], font=(FONT, 13),
                      command=lambda: finish(False)).pack(side="left", padx=6)
        dlg.protocol("WM_DELETE_WINDOW", lambda: finish(False))
        countdown()

    def _refresh_list(self, select=None):
        for w in self.list_frame.winfo_children():
            w.destroy()
        self.list_items = {}
        games = sorted((e for e in self.cfg["profiles"] if e != DESKTOP),
                       key=lambda x: self.cfg["profiles"][x]["name"].lower())
        self._list_item(DESKTOP)
        ctk.CTkFrame(self.list_frame, height=1, fg_color=C["line"]).pack(fill="x", padx=12, pady=8)
        order = [DESKTOP] + games
        if not games:
            ctk.CTkLabel(self.list_frame, text=t("no_games"),
                         font=(FONT, 12), text_color=C["muted"], justify="left").pack(anchor="w", padx=12, pady=8)
        for exe in games:
            self._list_item(exe)
        target = select if select in order else (self.selected if self.selected in order else
                                                (games[0] if games else DESKTOP))
        self.load_profile(target)

    def _list_item(self, exe):
        p = self.cfg["profiles"][exe]
        item = ctk.CTkFrame(self.list_frame, fg_color="transparent", corner_radius=12, height=56)
        item.pack(fill="x", pady=2)
        item.pack_propagate(False)
        badge = ctk.CTkFrame(item, width=36, height=36, corner_radius=10, fg_color=C["card2"])
        badge.pack(side="left", padx=(10, 10))
        badge.pack_propagate(False)
        img = self.icon_for(exe, 26)
        initial = "🖥" if exe == DESKTOP else (p["name"] or exe)[:1].upper()
        letter = ctk.CTkLabel(badge, text="" if img else initial, image=img,
                              font=(FONT, 15, "bold"), text_color=C["text"])
        letter.pack(expand=True)
        txt = ctk.CTkFrame(item, fg_color="transparent")
        txt.pack(side="left", fill="x", expand=True)
        name = ctk.CTkLabel(txt, text=t("desktop") if exe == DESKTOP else (p["name"] or exe), font=(FONT, 13, "bold"), text_color=C["text"], anchor="w")
        name.pack(anchor="w")
        sub = ctk.CTkLabel(txt, text=t("outside_games") if exe == DESKTOP else exe, font=(FONT, 11), text_color=C["muted"], anchor="w")
        sub.pack(anchor="w")
        state = ctk.CTkLabel(item, text="●", font=(FONT, 12),
                             text_color=C["ok"] if p["enabled"] else C["line"])
        state.pack(side="right", padx=12)
        for w in (item, badge, letter, txt, name, sub, state):
            w.bind("<Button-1>", lambda _e, x=exe: self.select_profile(x))
        self.list_items[exe] = (item, badge, state)

    def _highlight(self):
        for exe, (item, badge, state) in self.list_items.items():
            sel = exe == self.selected
            item.configure(fg_color=C["card"] if sel else "transparent")
            badge.configure(fg_color=C["accent"] if sel else C["card2"])
            live = exe == self.active
            p = self.cfg["profiles"][exe]
            state.configure(text=t("live") if live else "●",
                            text_color=C["ok"] if p["enabled"] else C["line"])

    def _build_main(self):
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=28, pady=(24, 16))
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)
        self.main = main

        self.empty = ctk.CTkFrame(main, fg_color=C["card"], corner_radius=20)
        ctk.CTkLabel(self.empty, text="", image=self.brand(96)).pack(pady=(70, 10))
        ctk.CTkLabel(self.empty, text=t("empty_title"), font=(FONT, 22, "bold"),
                     text_color=C["text"]).pack()
        ctk.CTkLabel(self.empty, text=t("empty_text"),
                     font=(FONT, 13), text_color=C["muted"]).pack(pady=8)
        ctk.CTkButton(self.empty, text=t("add_game"), height=42, corner_radius=12,
                      fg_color=C["accent"], hover_color=C["accent_h"], font=(FONT, 14, "bold"),
                      command=self.open_add_dialog).pack(pady=16)

        self.header = ctk.CTkFrame(main, fg_color="transparent")
        self.header.grid_columnconfigure(0, weight=1)
        head = ctk.CTkFrame(self.header, fg_color="transparent")
        head.grid(row=0, column=0, sticky="w")
        self.head_icon = ctk.CTkLabel(head, text="", width=56, height=56, corner_radius=14,
                                      fg_color=C["card"], font=(FONT, 22, "bold"), text_color=C["text"])
        self.head_icon.pack(side="left", padx=(0, 8))
        left = ctk.CTkFrame(head, fg_color="transparent")
        left.pack(side="left")
        self.name_var = tk.StringVar()
        self.name_entry = ctk.CTkEntry(left, textvariable=self.name_var, font=(FONT, 26, "bold"),
                                       fg_color=C["bg"], border_width=0, width=420,
                                       text_color=C["text"])
        self.name_entry.pack(anchor="w")
        self.name_entry.bind("<KeyRelease>", lambda _e: self.mark_dirty())
        self.exe_lbl = ctk.CTkLabel(left, text="", font=(FONT, 12), text_color=C["muted"])
        self.exe_lbl.pack(anchor="w", padx=6)

        right = ctk.CTkFrame(self.header, fg_color="transparent")
        right.grid(row=0, column=1, sticky="e")
        self.enabled = tk.BooleanVar()
        ctk.CTkSwitch(right, text=t("profile_active"), variable=self.enabled, font=(FONT, 13),
                      progress_color=C["ok"], command=self.mark_dirty).pack(side="left", padx=12)
        self.remove_btn = ctk.CTkButton(right, text=t("remove"), width=90, height=34, corner_radius=10,
                                        fg_color="transparent", border_width=1, border_color=C["line"],
                                        text_color=C["bad"], hover_color=C["card"],
                                        command=self.remove_profile)
        self.remove_btn.pack(side="left")

        self.body_scroll = AutoScrollFrame(main, C["bg"])
        self.body = self.body_scroll.inner
        self.body.grid_columnconfigure(0, weight=3)
        self.body.grid_columnconfigure(1, weight=2)
        self.body.grid_rowconfigure(1, weight=1)

        for col, (title, rows) in enumerate(GROUPS):
            card = self._card(self.body, title)
            card.grid(row=col, column=0, sticky="nsew", padx=(0, 14), pady=(0, 14))
            for key, label, lo, hi, step in rows:
                self._slider_row(card, key, label, lo, hi, step)

        prev = self._card(self.body, t("preview"))
        prev.grid(row=0, column=1, sticky="nsew", pady=(0, 14))
        self.canvas = tk.Canvas(prev, height=150, bg=C["card"], highlightthickness=0)
        self.canvas.pack(fill="x", padx=18, pady=(4, 6))
        self._prev_w, self._prev_job = None, None
        self.canvas.bind("<Configure>", self._on_preview_resize)
        self.preview = tk.BooleanVar()
        ctk.CTkSwitch(prev, text=t("test_now"), variable=self.preview, font=(FONT, 13),
                      progress_color=C["accent"], command=self.on_preview).pack(anchor="w", padx=18, pady=(4, 16))

        pre = self._card(self.body, t("presets"))
        pre.grid(row=1, column=1, sticky="nsew", pady=(0, 14))
        grid = ctk.CTkFrame(pre, fg_color="transparent")
        grid.pack(fill="x", padx=14, pady=(0, 14))
        for i, name in enumerate(PRESETS):
            ctk.CTkButton(grid, text=t("preset_" + name), height=36, corner_radius=10, fg_color=C["card2"],
                          hover_color=C["line"], text_color=C["text"], font=(FONT, 13),
                          command=lambda n=name: self.apply_preset(n)
                          ).grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=4)
        grid.grid_columnconfigure((0, 1), weight=1)

        self.footer = ctk.CTkFrame(main, fg_color=C["card"], corner_radius=14, height=58)
        self.footer.grid_columnconfigure(1, weight=1)
        self.status_dot = ctk.CTkLabel(self.footer, text="●", font=(FONT, 14), text_color=C["muted"])
        self.status_dot.grid(row=0, column=0, padx=(18, 6), pady=14)
        self.status = ctk.CTkLabel(self.footer, text="", font=(FONT, 13), text_color=C["text"], anchor="w")
        self.status.grid(row=0, column=1, sticky="w")
        self.nv_lbl = ctk.CTkLabel(self.footer, font=(FONT, 12), text_color=C["muted"],
                                   text=t("saturation_ok", vendor=self.nv.vendor) if self.nv.ok else SATURATION_UNAVAILABLE)
        self.nv_lbl.grid(row=0, column=2, padx=10)
        self.reset_btn = ctk.CTkButton(self.footer, text=t("reset"), width=80, height=36, corner_radius=10,
                                       fg_color=C["card2"], hover_color=C["line"], command=self.reset_values)
        self.reset_btn.grid(row=0, column=3, padx=4)
        self.save_btn = ctk.CTkButton(self.footer, text=t("saved"), width=120, height=36, corner_radius=10,
                                      fg_color=C["accent"], hover_color=C["accent_h"],
                                      font=(FONT, 13, "bold"), command=self.save)
        self.save_btn.grid(row=0, column=4, padx=(4, 12))

        if not gamma_range_unlocked():
            self.tip = ctk.CTkLabel(main, font=(FONT, 11), text_color=C["warn"], justify="left", anchor="w",
                                    wraplength=640,
                                    text=t("tip_gamma"))
        else:
            self.tip = None

    def _card(self, parent, title):
        card = ctk.CTkFrame(parent, fg_color=C["card"], corner_radius=18)
        ctk.CTkLabel(card, text=title, font=(FONT, 15, "bold"), text_color=C["text"]
                     ).pack(anchor="w", padx=18, pady=(12, 2))
        return card

    def _slider_row(self, card, key, label, lo, hi, step):
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 6))
        top = ctk.CTkFrame(row, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text=label, font=(FONT, 12), text_color=C["muted"]).pack(side="left")
        val = ctk.CTkLabel(top, text="", font=(FONT, 13, "bold"), text_color=C["text"])
        val.pack(side="right")
        sl = GlowSlider(row, lo, hi, step, SLIDER_COLORS[key], bg=C["card"],
                        command=lambda v, k=key: self.on_slide(k, v))
        sl.pack(fill="x", pady=(2, 0))
        if key == "vibrance" and not self.nv.ok:
            sl.configure_state(False)
        self.sliders[key] = (sl, val)

    def select_profile(self, exe):
        if exe == self.selected:
            return
        if self.dirty and not messagebox.askyesno(
                APP_NAME, t("unsaved_switch")):
            return
        self.load_profile(exe)

    def load_profile(self, exe):
        if self.preview.get():
            self.preview.set(False)
            self.on_preview()
        self.selected = exe
        for w in (self.empty, self.header, self.body_scroll, self.footer):
            w.grid_forget()
        if self.tip:
            self.tip.grid_forget()
        if not exe:
            self.empty.grid(row=0, column=0, rowspan=3, sticky="nsew")
            self._highlight()
            return
        self.header.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        self.body_scroll.grid(row=1, column=0, sticky="nsew")
        self.footer.grid(row=2, column=0, sticky="ew")
        if self.tip:
            self.tip.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        p = self.cfg["profiles"][exe]
        self.vals = {k: p[k] for k in DEFAULT_PROFILE}
        desk = exe == DESKTOP
        self.name_var.set(t("desktop") if desk else p["name"])
        self.name_entry.configure(state="disabled" if desk else "normal")
        self.exe_lbl.configure(text=t("applied_when") if desk else exe)
        img = None if desk else self.icon_for(exe, 40)
        self.head_icon.configure(image=img, text="" if img else ("🖥" if desk else (p["name"] or exe)[:1].upper()))
        if desk:
            self.remove_btn.pack_forget()
        elif not self.remove_btn.winfo_ismapped():
            self.remove_btn.pack(side="left")
        self.enabled.set(p["enabled"])
        self._sync_sliders()
        self.set_dirty(False)
        self._highlight()

    def _sync_sliders(self):
        for key, (sl, lbl) in self.sliders.items():
            sl.set(self.vals[key])
            self._fmt(key, lbl)
        self.draw_preview()

    def _fmt(self, key, lbl):
        v = self.vals[key]
        lbl.configure(text=f"{int(round(v))}%" if STEPS[key] == 1 else f"{v:.2f}")

    def current_values(self):
        p = dict(self.vals)
        p["name"] = self.name_var.get().strip()
        p["enabled"] = self.enabled.get()
        return p

    def brand(self, size):
        if not hasattr(self, "_brand"):
            self._brand = {}
        if size not in self._brand:
            try:
                from PIL import Image
                self._brand[size] = ctk.CTkImage(Image.open(resource_path(os.path.join("assets", "kolorsync_256.png"))), size=(size, size))
            except Exception:
                self._brand[size] = None
        return self._brand[size]

    def icon_for(self, exe, size):
        if not hasattr(self, "_icons"):
            self._icons, self._pil = {}, {}
        if exe == DESKTOP:
            return None
        key = (exe, size)
        if key not in self._icons:
            if exe not in self._pil:
                p = self.cfg["profiles"].get(exe, {})
                self._pil[exe] = game_icon(exe, p.get("path"))
            pil = self._pil[exe]
            self._icons[key] = ctk.CTkImage(pil, size=(size, size)) if pil else None
        return self._icons[key]

    def _forget_icon(self, exe):
        if hasattr(self, "_icons"):
            self._pil.pop(exe, None)
            for k in [k for k in self._icons if k[0] == exe]:
                del self._icons[k]

    SELF_NAMES = {"python.exe", "pythonw.exe", "kolorsync.exe", "kolorsync.app", "python.app", "python", "python3"}

    def _add(self, exe, path=None, name=None, refresh=True):
        exe = exe.lower()
        if exe == DESKTOP or exe in self.SELF_NAMES or exe == os.path.basename(sys.executable).lower():
            messagebox.showinfo(APP_NAME, t("self_app"))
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
        if self.selected and self.selected != DESKTOP and messagebox.askyesno(APP_NAME, t("remove_confirm", exe=self.selected)):
            exe = self.selected
            del self.cfg["profiles"][exe]
            self._save_cfg()
            if self.active == exe:
                self.deactivate()
            self.selected = None
            self._refresh_list()

    def open_scan_dialog(self):
        dlg = ctk.CTkToplevel(self, fg_color=C["bg"])
        dlg.title(t("installed_games"))
        dlg.geometry("560x620")
        dlg.transient(self)
        dlg.after(100, dlg.grab_set)
        ctk.CTkLabel(dlg, text=t("installed_games"), font=(FONT, 20, "bold"), text_color=C["text"]
                     ).pack(anchor="w", padx=22, pady=(20, 2))
        info = ctk.CTkLabel(dlg, text=t("searching", src=SCAN_SOURCES), font=(FONT, 12),
                            text_color=C["muted"])
        info.pack(anchor="w", padx=22)
        lst = ctk.CTkScrollableFrame(dlg, fg_color=C["card"], corner_radius=14)
        lst.pack(fill="both", expand=True, padx=20, pady=14)
        spinner = ctk.CTkProgressBar(lst, mode="indeterminate", progress_color=C["accent"])
        spinner.pack(fill="x", padx=20, pady=40)
        spinner.start()
        btn = ctk.CTkButton(dlg, text=t("add_selected"), height=42, corner_radius=12,
                            fg_color=C["accent"], hover_color=C["accent_h"], font=(FONT, 14, "bold"),
                            state="disabled")
        btn.pack(fill="x", padx=20, pady=(0, 20))

        import threading
        result = {}

        def work():
            games = scan_installed_games()
            icons = {}
            for _n, _s, path in games:
                try:
                    icons[path] = extract_icon_small(path)
                except Exception:
                    icons[path] = None
            result["games"], result["icons"] = games, icons

        threading.Thread(target=work, daemon=True).start()

        def poll():
            if not dlg.winfo_exists():
                return
            if "games" not in result:
                dlg.after(200, poll)
                return
            spinner.destroy()
            games = result["games"]
            info.configure(text=t("found_games", n=len(games)) if games else t("no_games_found"))
            checks = []
            for name, store, path in games:
                exe = os.path.basename(path).lower()
                have = exe in self.cfg["profiles"]
                row = ctk.CTkFrame(lst, fg_color="transparent")
                row.pack(fill="x", pady=3, padx=6)
                var = tk.BooleanVar(value=False)
                cb = ctk.CTkCheckBox(row, text="", variable=var, width=24, fg_color=C["accent"],
                                     hover_color=C["accent_h"])
                cb.pack(side="left")
                pil = result["icons"].get(path)
                ctk.CTkLabel(row, text="" if pil else name[:1], width=32, height=32, corner_radius=8,
                             fg_color=C["card2"], image=ctk.CTkImage(pil, size=(28, 28)) if pil else None
                             ).pack(side="left", padx=(4, 10))
                col = ctk.CTkFrame(row, fg_color="transparent")
                col.pack(side="left", fill="x", expand=True)
                ctk.CTkLabel(col, text=name, font=(FONT, 13, "bold"), text_color=C["text"], anchor="w").pack(anchor="w")
                ctk.CTkLabel(col, text=f"{store} · {os.path.basename(path)}", font=(FONT, 11),
                             text_color=C["muted"], anchor="w").pack(anchor="w")
                if have:
                    cb.configure(state="disabled")
                    ctk.CTkLabel(row, text=t("already_added"), font=(FONT, 11), text_color=C["ok"]).pack(side="right")
                else:
                    checks.append((var, name, path))

            def add_selected():
                chosen = [(n, p) for v, n, p in checks if v.get()]
                for n, p in chosen:
                    self._add(os.path.basename(p), p, name=n, refresh=False)
                self._save_cfg()
                dlg.destroy()
                self._refresh_list(select=os.path.basename(chosen[0][1]).lower() if chosen else None)

            btn.configure(state="normal", command=add_selected)

        poll()

    def open_add_dialog(self):
        dlg = ctk.CTkToplevel(self, fg_color=C["bg"])
        dlg.title(t("add_game_title"))
        dlg.geometry("520x560")
        dlg.transient(self)
        dlg.after(100, dlg.grab_set)

        ctk.CTkLabel(dlg, text=t("add_game_title"), font=(FONT, 20, "bold"), text_color=C["text"]
                     ).pack(anchor="w", padx=22, pady=(20, 2))
        ctk.CTkLabel(dlg, text=t("add_game_hint"),
                     font=(FONT, 12), text_color=C["muted"]).pack(anchor="w", padx=22)

        lst = ctk.CTkScrollableFrame(dlg, fg_color=C["card"], corner_radius=14)
        lst.pack(fill="both", expand=True, padx=20, pady=14)
        for exe, title, path in list_windows():
            pil = game_icon(exe, path) if exe in self.cfg["profiles"] else None
            if pil is None:
                try:
                    pil = extract_icon_small(path)
                except Exception:
                    pil = None
            img = ctk.CTkImage(pil, size=(28, 28)) if pil else None
            b = ctk.CTkButton(lst, text=f"  {exe}\n  {title[:55]}", anchor="w", height=52, corner_radius=10,
                              image=img, compound="left",
                              fg_color="transparent", hover_color=C["card2"], text_color=C["text"],
                              font=(FONT, 12), command=lambda x=exe, pth=path: (dlg.destroy(), self._add(x, pth)))
            b.pack(fill="x", pady=2)

        ctk.CTkButton(dlg, text=t("detect_installed", src=SCAN_SOURCES), height=40,
                      corner_radius=12, fg_color=C["card2"], hover_color=C["line"], font=(FONT, 13),
                      command=lambda: (dlg.destroy(), self.open_scan_dialog())
                      ).pack(fill="x", padx=20, pady=(0, 8))
        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 20))
        row.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(row, text=t("detect_5s"), height=40, corner_radius=12, fg_color=C["accent"],
                      hover_color=C["accent_h"], font=(FONT, 13, "bold"),
                      command=lambda: (dlg.destroy(), self.detect(5))).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(row, text=t("browse_for", label=APP_FILE_LABEL), height=40, corner_radius=12, fg_color=C["card2"],
                      hover_color=C["line"], font=(FONT, 13),
                      command=lambda: (dlg.destroy(), self.browse())).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def detect(self, remaining):
        if remaining > 0:
            self.detecting = True
            self.status.configure(text=t("detecting", s=remaining))
            self.status_dot.configure(text_color=C["warn"])
            self.after(1000, lambda: self.detect(remaining - 1))
            return
        self.detecting = False
        path = foreground_path()
        self.deiconify()
        self.lift()
        if path:
            self._add(os.path.basename(path), path)

    def browse(self):
        path = filedialog.askopenfilename(title=t("choose_game"), filetypes=APP_FILETYPES)
        if path:
            self._add(os.path.basename(path), path)

    def on_slide(self, key, v):
        self.vals[key] = int(round(v)) if STEPS[key] == 1 else round(v, 2)
        self._fmt(key, self.sliders[key][1])
        self.draw_preview()
        self.mark_dirty()

    def mark_dirty(self):
        self.set_dirty(True)
        if self.preview.get() or (self.selected and self.active == self.selected):
            self.apply_profile(self.current_values())

    def set_dirty(self, d):
        self.dirty = d
        self.save_btn.configure(text=t("save") if d else t("saved"),
                                fg_color=C["accent"] if d else C["card2"])

    def apply_preset(self, name):
        self.vals.update({k: DEFAULT_PROFILE[k] for k in STEPS})
        self.vals.update(PRESETS[name])
        self._sync_sliders()
        self.mark_dirty()

    def reset_values(self):
        self.apply_preset("default")

    def save(self):
        if not self.selected:
            return
        self.cfg["profiles"][self.selected].update(self.current_values())
        if not self._save_cfg():
            return
        self.set_dirty(False)
        self._refresh_list(select=self.selected)

    def on_preview(self):
        self.previewing = self.preview.get()
        if self.previewing:
            self.apply_profile(self.current_values())
        else:
            self.deactivate()

    def _save_cfg(self):
        if save_config(self.cfg):
            return True
        messagebox.showerror(APP_NAME, t("save_failed"))
        return False

    def on_pause(self):
        self.cfg["paused"] = self.paused.get()
        self._save_cfg()
        if self.paused.get():
            if self.preview.get():
                self.preview.set(False)
                self.previewing = False
            self.deactivate()

    def on_notify(self):
        self.cfg["notify"] = self.notify.get()
        self._save_cfg()
        if self.notify.get():
            self.toast(t("notif_on"), t("notif_on_sub"), None)

    def check_updates(self, done=None):
        import threading
        result = {}

        def work():
            try:
                result["info"] = updater.fetch_latest()
            except Exception:
                result["error"] = True

        threading.Thread(target=work, daemon=True).start()

        def poll():
            if not result:
                self.after(250, poll)
                return
            if "info" in result:
                self.update_info = result["info"]
                if updater.is_newer(self.update_info["version"], self.version):
                    self.update_badge.configure(text=f"  {self.update_info['version']}  ")
                    self.update_card.grid(row=5, column=0, sticky="ew", padx=16, pady=(8, 0))
            if done:
                done("info" in result)

        poll()

    def open_updates_dialog(self):
        old = getattr(self, "_upd_dlg", None)
        if old is not None and old.winfo_exists():
            old.focus()
            return
        dlg = ctk.CTkToplevel(self, fg_color=C["side"])
        self._upd_dlg = dlg
        dlg.title(t("updates"))
        dlg.geometry("540x640")
        dlg.minsize(480, 560)
        dlg.transient(self)
        dlg.after(100, dlg.grab_set)
        ctk.CTkLabel(dlg, text=t("updates"), font=(FONT, 22, "bold"), text_color=C["text"]
                     ).pack(anchor="w", padx=26, pady=(22, 12))
        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=(0, 22))
        self._upd_body = body
        self._render_updates()
        if not self.packaged and self.update_info is None:
            self.check_updates(done=lambda ok: self._render_updates(failed=not ok))

    def _version_box(self, parent, label, value, highlight=False, sub=None):
        box = ctk.CTkFrame(parent, fg_color="#1d1830" if highlight else C["card"], corner_radius=14,
                           border_width=1 if highlight else 0, border_color=C["accent"])
        ctk.CTkLabel(box, text=label, font=(FONT, 12), text_color="#b9a8ff" if highlight else C["muted"]
                     ).pack(anchor="w", padx=16, pady=(14, 0))
        ctk.CTkLabel(box, text=value, font=(FONT, 24, "bold"), text_color=C["text"]).pack(anchor="w", padx=16)
        ctk.CTkLabel(box, text=sub or "", font=(FONT, 11), text_color=C["muted"]).pack(anchor="w", padx=16,
                                                                                        pady=(0, 12))
        return box

    def _render_updates(self, failed=False):
        body = getattr(self, "_upd_body", None)
        if body is None or not body.winfo_exists():
            return
        for w in body.winfo_children():
            w.destroy()
        info = self.update_info
        newer = bool(info) and updater.is_newer(info["version"], self.version)

        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x")
        row.grid_columnconfigure((0, 1), weight=1, uniform="v")
        self._version_box(row, t("installed_version"), self.version).grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        if info:
            self._version_box(row, t("new_version") if newer else t("latest_version"), info["version"],
                              highlight=newer).grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        notes = ctk.CTkScrollableFrame(body, fg_color=C["card"], corner_radius=14)
        notes.pack(fill="both", expand=True, pady=12)
        if self.packaged:
            msg, color = t("store_updates"), C["text"]
        elif info is None:
            msg, color = (t("check_failed"), C["warn"]) if failed else (t("checking"), C["muted"])
        elif not newer:
            msg, color = t("up_to_date"), C["ok"]
        else:
            msg, color = None, None
        if msg:
            ctk.CTkLabel(notes, text=msg, font=(FONT, 13), text_color=color, wraplength=420, justify="left"
                         ).pack(anchor="w", padx=12, pady=(10, 6))
        if info and newer:
            ctk.CTkLabel(notes, text=t("whats_new"), font=(FONT, 15, "bold"), text_color=C["text"]
                         ).pack(anchor="w", padx=12, pady=(10, 6))
            for line in info["notes"] or [t("no_notes")]:
                item = ctk.CTkFrame(notes, fg_color="transparent")
                item.pack(fill="x", padx=12, pady=3)
                ctk.CTkLabel(item, text="✓", font=(FONT, 13, "bold"), text_color=C["ok"], width=18).pack(side="left", anchor="n")
                ctk.CTkLabel(item, text=line, font=(FONT, 13), text_color="#c9ccd6", wraplength=400, justify="left",
                             anchor="w").pack(side="left", fill="x", expand=True)
        if not self.packaged:
            ctk.CTkButton(notes, text=t("all_versions"), height=26, width=10, fg_color="transparent",
                          hover_color=C["card2"], text_color="#b9a8ff", font=(FONT, 12, "underline"),
                          command=lambda: webbrowser.open(updater.RELEASES_URL)).pack(anchor="w", padx=8, pady=(8, 8))

        if self.packaged:
            ctk.CTkButton(body, text=t("close"), height=44, corner_radius=12, fg_color=C["card2"],
                          hover_color=C["line"], font=(FONT, 14, "bold"),
                          command=self._upd_dlg.destroy).pack(fill="x")
            return
        self._update_actions(body, info, newer, failed)

        auto = ctk.CTkFrame(body, fg_color="transparent")
        auto.pack(fill="x", pady=(14, 0))
        var = tk.BooleanVar(value=self.cfg["check_updates"])

        def toggle():
            self.cfg["check_updates"] = var.get()
            self._save_cfg()

        ctk.CTkSwitch(auto, text=t("auto_check"), variable=var, command=toggle, font=(FONT, 13, "bold"),
                      progress_color=C["accent"], text_color=C["text"]).pack(anchor="w")
        ctk.CTkLabel(auto, text=t("auto_check_sub"), font=(FONT, 12), text_color=C["muted"], wraplength=460,
                     justify="left").pack(anchor="w", padx=(50, 0))

    def _update_actions(self, body, info, newer, failed):
        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.pack(fill="x")
        if info is None:
            if failed:
                ctk.CTkButton(actions, text=t("check_now"), height=44, corner_radius=12, fg_color=C["card2"],
                              hover_color=C["line"], font=(FONT, 14, "bold"),
                              command=lambda: (self._render_updates(), self.check_updates(
                                  done=lambda ok: self._render_updates(failed=not ok)))).pack(fill="x")
            return
        if not newer:
            return
        if self.update_state == "downloading":
            ctk.CTkLabel(actions, text=t("downloading", v=info["version"]), font=(FONT, 13), text_color=C["text"]
                         ).pack(anchor="w")
            self._upd_bar = ctk.CTkProgressBar(actions, progress_color=C["accent"], height=10)
            self._upd_bar.pack(fill="x", pady=6)
            self._upd_bar.set(getattr(self, "_upd_progress", 0.0))
            ctk.CTkLabel(actions, text=t("download_hint"), font=(FONT, 12), text_color=C["muted"]).pack(anchor="w")
            return
        if self.update_state == "ready":
            ctk.CTkLabel(actions, text=t("ready_restart", v=info["version"]), font=(FONT, 13),
                         text_color=C["ok"]).pack(side="left")
            ctk.CTkButton(actions, text=t("restart_now"), height=44, corner_radius=12, fg_color=C["accent"],
                          hover_color=C["accent_h"], font=(FONT, 14, "bold"),
                          command=self.restart_with_update).pack(side="right")
            return
        if self.update_state == "failed":
            ctk.CTkLabel(actions, text=t("download_failed"), font=(FONT, 12), text_color=C["warn"],
                         wraplength=460, justify="left").pack(anchor="w", pady=(0, 8))
        btns = ctk.CTkFrame(actions, fg_color="transparent")
        btns.pack(fill="x")
        if updater.can_self_update() and info.get("download"):
            primary, cmd = t("download_install"), self.download_update
        else:
            primary, cmd = t("download_page"), lambda: webbrowser.open(info["page"])
        ctk.CTkButton(btns, text=primary, height=44, corner_radius=12, fg_color=C["accent"], hover_color=C["accent_h"],
                      font=(FONT, 14, "bold"), command=cmd).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(btns, text=t("later"), width=130, height=44, corner_radius=12, fg_color=C["card2"],
                      hover_color=C["line"], font=(FONT, 14, "bold"),
                      command=self._upd_dlg.destroy).pack(side="left", padx=(10, 0))

    def download_update(self):
        import threading
        self.update_state = "downloading"
        self._upd_progress = 0.0
        self._render_updates()
        result = {}

        def progress(f):
            self._upd_progress = f

        def work():
            try:
                result["file"] = updater.download(self.update_info, progress)
            except Exception:
                result["error"] = True

        threading.Thread(target=work, daemon=True).start()

        def poll():
            bar = getattr(self, "_upd_bar", None)
            if bar is not None and bar.winfo_exists():
                bar.set(self._upd_progress)
            if not result:
                self.after(150, poll)
                return
            if "file" in result:
                self.update_file = result["file"]
                self.update_state = "ready"
            else:
                self.update_state = "failed"
            self._render_updates()

        poll()

    def restart_with_update(self):
        if not self.update_file:
            return
        if self.dirty and not messagebox.askyesno(APP_NAME, t("unsaved_quit")):
            return
        try:
            updater.install_and_restart(self.update_file)
        except Exception:
            self.update_state = "failed"
            self._render_updates()
            return
        self.cleanup()
        self.destroy()

    def toast(self, title, subtitle, exe):
        try:
            if notifications_allowed():
                self._toast_window(title, subtitle, exe)
        except Exception:
            pass

    def _toast_window(self, title, subtitle, exe):
        old = getattr(self, "_toast", None)
        if old is not None and old.winfo_exists():
            old.destroy()
        t = tk.Toplevel(self)
        self._toast = t
        t.overrideredirect(True)
        key = prepare_toast(t)
        t.attributes("-topmost", True)
        t.attributes("-alpha", 0.0)
        card = ctk.CTkFrame(t, fg_color=C["card"], corner_radius=16, border_width=1,
                            border_color=C["line"], bg_color=key)
        card.pack()
        img = self.icon_for(exe, 30) if exe else None
        img = img or self.brand(30)
        ctk.CTkLabel(card, text="", image=img, width=40, height=40, corner_radius=10,
                     fg_color=C["card2"], font=(FONT, 18, "bold"), text_color=C["accent"]
                     ).pack(side="left", padx=(12, 10), pady=12)
        txt = ctk.CTkFrame(card, fg_color="transparent")
        txt.pack(side="left", padx=(0, 18), pady=10)
        ctk.CTkLabel(txt, text=title, font=(FONT, 13, "bold"), text_color=C["text"], anchor="w").pack(anchor="w")
        ctk.CTkLabel(txt, text=subtitle, font=(FONT, 11), text_color=C["muted"], anchor="w").pack(anchor="w")
        t.update_idletasks()
        make_click_through(t)
        w, h = t.winfo_reqwidth(), t.winfo_reqheight()
        t.geometry(f"+{t.winfo_screenwidth() - w - 24}+{t.winfo_screenheight() - h - 72}")

        def fade(step, target, then=None):
            if not t.winfo_exists():
                return
            a = t.attributes("-alpha") + step
            t.attributes("-alpha", max(0.0, min(target, a)))
            if (step > 0 and a < target) or (step < 0 and a > target):
                t.after(16, lambda: fade(step, target, then))
            elif then:
                then()

        fade(0.08, 0.96, lambda: t.after(2400, lambda: fade(-0.06, 0.0, t.destroy)))

    def on_autostart(self):
        try:
            autostart_set(self.autostart.get())
        except OSError as e:
            messagebox.showerror(APP_NAME, t("autostart_failed", err=e))

    def _on_preview_resize(self, e):
        if e.width == self._prev_w:
            return
        self._prev_w = e.width
        if self._prev_job:
            self.after_cancel(self._prev_job)
        self._prev_job = self.after(60, self.draw_preview)

    def draw_preview(self):
        self._prev_job = None
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 200)
        p = self.vals
        n = 48
        bw = w / n
        rows = [(t("original"), lambda x: (x, x, x), False),
                (t("with_profile"), lambda x: (x, x, x), True),
                ("", lambda x: colorsys.hsv_to_rgb(x, 0.85, 0.9), False),
                ("", lambda x: colorsys.hsv_to_rgb(x, 0.85, 0.9), True)]
        y = 0
        for i, (label, src, adj) in enumerate(rows):
            h = 30
            for j in range(n):
                rgb = src(j / (n - 1))
                if adj:
                    rgb = adjust_rgb(p, rgb)
                c.create_rectangle(j * bw, y, (j + 1) * bw + 1, y + h, fill=hexc(rgb), width=0)
            if label:
                c.create_text(8, y + h / 2, text=label, anchor="w", fill="#ffffff",
                              font=(FONT, 9, "bold"))
            y += h + (10 if i == 1 else 4)

    def apply_profile(self, p):
        try:
            self.gamma_ok = apply_gamma(p)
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

    def tick(self):
        try:
            if getattr(self, "detecting", False):
                pass
            elif self.paused.get():
                self.status.configure(text=t("paused_status"))
                self.status_dot.configure(text_color=C["muted"])
            elif self.previewing:
                self.status.configure(text=t("testing_status"))
                self.status_dot.configure(text_color=C["accent"])
            else:
                exe = foreground_exe()
                profiles = self.cfg["profiles"]
                prof = profiles.get(exe) if exe and exe != DESKTOP else None
                game_on = bool(prof and prof["enabled"])
                if game_on and not prof.get("path"):
                    prof["path"] = foreground_path() or ""
                    save_config(self.cfg)
                    self._forget_icon(exe)
                    if not self.dirty:
                        self._refresh_list(select=self.selected)
                target = exe if game_on else (DESKTOP if profiles[DESKTOP]["enabled"] else None)
                if target != self.active:
                    if target:
                        values = self.current_values() if target == self.selected else profiles[target]
                        self.apply_profile(values)
                        self.active = target
                        if target != DESKTOP and self.notify.get():
                            self.toast(f"{profiles[target]['name'] or target}", t("profile_on_toast"), target)
                    else:
                        self.deactivate()
                    self._highlight()
                if target and not getattr(self, "gamma_ok", True):
                    self.status.configure(text=t("gamma_refused"))
                    self.status_dot.configure(text_color=C["warn"])
                elif target == DESKTOP:
                    self.status.configure(text=t("applying", name=t("desktop")))
                    self.status_dot.configure(text_color=C["accent"])
                elif target:
                    self.status.configure(text=t("applying", name=prof['name'] or exe))
                    self.status_dot.configure(text_color=C["ok"])
                else:
                    self.status.configure(text=t("waiting", exe=exe or '—'))
                    self.status_dot.configure(text_color=C["muted"])
        finally:
            self.after(700, self.tick)

    def cleanup(self):
        if getattr(self, "_cleaned", False):
            return
        self._cleaned = True
        self.deactivate()
        try:
            self.nv.close()
        except Exception:
            pass

    def on_close(self):
        if self.dirty and not messagebox.askyesno(APP_NAME, t("unsaved_quit")):
            return
        self.cleanup()
        self.destroy()


def main():
    if not acquire_single_instance():
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo(APP_NAME, t("already_open"))
        root.destroy()
        return
    app = App(start_minimized="--minimized" in sys.argv)
    import atexit
    import signal
    atexit.register(app.cleanup)
    try:
        signal.signal(signal.SIGTERM, lambda *_: (app.cleanup(), sys.exit(0)))
    except (ValueError, OSError):
        pass
    try:
        app.mainloop()
    finally:
        app.cleanup()


if __name__ == "__main__":
    main()
