import ctypes
import difflib
import glob
import json
import os
import re
import sys
from ctypes import wintypes

from kolorsync_common import *
from kolorsync_common import NoSaturation, APP_NAME, DEFAULT_PROFILE, game_icon as _gi

PLATFORM_NAME = "Windows"

SYSTEM32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")


def _system_dll(name):
    path = os.path.join(SYSTEM32, name)
    if not os.path.isfile(path):
        raise OSError(f"{name} not found")
    return ctypes.CDLL(path)


user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
ntdll = ctypes.WinDLL("ntdll")


class UNICODE_STRING(ctypes.Structure):
    _fields_ = [("Length", ctypes.c_ushort), ("MaximumLength", ctypes.c_ushort),
                ("Buffer", ctypes.c_void_p)]


class SYSTEM_PROCESS_ID_INFORMATION(ctypes.Structure):
    _fields_ = [("ProcessId", ctypes.c_void_p), ("ImageName", UNICODE_STRING)]


ntdll.NtQuerySystemInformation.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong,
                                           ctypes.POINTER(ctypes.c_ulong)]
ntdll.NtQuerySystemInformation.restype = ctypes.c_long
_dos_map = None


def _nt_to_dos(path):
    global _dos_map
    if _dos_map is None:
        _dos_map = {}
        buf = ctypes.create_unicode_buffer(1024)
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if kernel32.QueryDosDeviceW(f"{letter}:", buf, 1024):
                _dos_map[buf.value] = f"{letter}:"
    for dev, drive in _dos_map.items():
        if path.lower().startswith(dev.lower() + "\\"):
            return drive + path[len(dev):]
    return path


def path_from_pid(pid):
    if not pid:
        return None
    buf = ctypes.create_unicode_buffer(1024)
    info = SYSTEM_PROCESS_ID_INFORMATION()
    info.ProcessId = pid
    info.ImageName.Length = 0
    info.ImageName.MaximumLength = ctypes.sizeof(buf)
    info.ImageName.Buffer = ctypes.cast(buf, ctypes.c_void_p)
    status = ntdll.NtQuerySystemInformation(88, ctypes.byref(info), ctypes.sizeof(info), None)
    if status != 0:
        return None
    if not info.ImageName.Length:
        return None
    return _nt_to_dos(ctypes.wstring_at(info.ImageName.Buffer, info.ImageName.Length // 2))


def exe_from_hwnd(hwnd):
    if not hwnd:
        return None
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return path_from_pid(pid.value)


_fg_cache = [None, None, None]  # janela, processo, caminho


def foreground_path():
    """Caminho do programa em primeiro plano. Só volta a perguntar ao Windows quando a janela ou o processo mudam."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if _fg_cache[0] == hwnd and _fg_cache[1] == pid.value:
        return _fg_cache[2]
    path = path_from_pid(pid.value)
    _fg_cache[:] = [hwnd, pid.value, path]
    return path


def foreground_exe():
    path = foreground_path()
    return os.path.basename(path).lower() if path else None


EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def list_windows():
    found = {}

    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                path = exe_from_hwnd(hwnd)
                if path:
                    exe = os.path.basename(path).lower()
                    if exe not in found and exe != "explorer.exe":
                        found[exe] = (buf.value, path)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return sorted((exe, t, p) for exe, (t, p) in found.items())


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD), ("yHotspot", wintypes.DWORD),
                ("hbmMask", wintypes.HBITMAP), ("hbmColor", wintypes.HBITMAP)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


user32.PrivateExtractIconsW.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                        ctypes.POINTER(wintypes.HICON), ctypes.POINTER(wintypes.UINT),
                                        wintypes.UINT, wintypes.UINT]
user32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.POINTER(ICONINFO)]
user32.DestroyIcon.argtypes = [wintypes.HICON]
gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                            ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]


def _extract_icon(path, size=256):
    from PIL import Image
    hicon = wintypes.HICON()
    icon_id = wintypes.UINT()
    if user32.PrivateExtractIconsW(path, 0, size, size, ctypes.byref(hicon),
                                   ctypes.byref(icon_id), 1, 0) != 1 or not hicon:
        return None
    info = ICONINFO()
    try:
        if not user32.GetIconInfo(hicon, ctypes.byref(info)) or not info.hbmColor:
            return None
        bmi = BITMAPINFOHEADER(biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=size, biHeight=-size,
                               biPlanes=1, biBitCount=32, biCompression=0)
        buf = ctypes.create_string_buffer(size * size * 4)
        hdc = gdi32.CreateCompatibleDC(None)
        got = gdi32.GetDIBits(hdc, info.hbmColor, 0, size, buf, ctypes.byref(bmi), 0)
        gdi32.DeleteDC(hdc)
        if not got:
            return None
        img = Image.frombuffer("RGBA", (size, size), buf.raw, "raw", "BGRA", 0, 1)
        if img.getchannel("A").getextrema()[1] == 0:
            img.putalpha(255)
        bbox = img.getbbox()
        return img.crop(bbox) if bbox else img
    finally:
        for bm in (info.hbmColor, info.hbmMask):
            if bm:
                gdi32.DeleteObject(bm)
        user32.DestroyIcon(hicon)


class DISPLAY_DEVICEW(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32),
                ("DeviceString", wintypes.WCHAR * 128), ("StateFlags", wintypes.DWORD),
                ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128)]


Ramp = (wintypes.WORD * 256) * 3
gdi32.CreateDCW.restype = wintypes.HDC
gdi32.CreateDCW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p]
gdi32.SetDeviceGammaRamp.argtypes = [wintypes.HDC, ctypes.c_void_p]
gdi32.GetDeviceGammaRamp.argtypes = [wintypes.HDC, ctypes.c_void_p]
_original_ramps = {}
gdi32.DeleteDC.argtypes = [wintypes.HDC]


def displays():
    out, i = [], 0
    while True:
        dd = DISPLAY_DEVICEW()
        dd.cb = ctypes.sizeof(dd)
        if not user32.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
            break
        if dd.StateFlags & 0x1:
            out.append(dd.DeviceName)
        i += 1
    return out


def build_ramp(p):
    ramp = Ramp()
    for i in range(256):
        for ch, v in enumerate(transfer(p, i / 255.0)):
            ramp[ch][i] = int(v * 65535)
    return ramp


def _set_ramp(name, ramp):
    hdc = gdi32.CreateDCW(None, name, None, None)
    if not hdc:
        return False
    try:
        if name not in _original_ramps:
            orig = Ramp()
            if gdi32.GetDeviceGammaRamp(hdc, ctypes.byref(orig)):
                _original_ramps[name] = orig
        return bool(gdi32.SetDeviceGammaRamp(hdc, ctypes.byref(ramp)))
    finally:
        gdi32.DeleteDC(hdc)


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", ctypes.c_wchar * 32)]


user32.MonitorFromWindow.restype = ctypes.c_void_p
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]


def foreground_display():
    """Nome do monitor (ex.: DISPLAY1) onde está a janela em primeiro plano, ou None."""
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        mon = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
        if not mon:
            return None
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(mi)
        if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            return None
        return mi.szDevice or None
    except Exception:
        return None


def apply_gamma(p, only=None):
    """Aplica o perfil a todos os monitores ou, com only, só a esse (os outros voltam ao original)."""
    ramp = build_ramp(p)
    names = displays()
    if only not in names:
        only = None
    linear = None
    ok = True
    for name in names:
        if only is None or name == only:
            ok &= _set_ramp(name, ramp)
        else:
            linear = linear or build_ramp(DEFAULT_PROFILE)
            _set_ramp(name, _original_ramps.get(name, linear))
    return ok


def reset_gamma():
    linear = build_ramp(DEFAULT_PROFILE)
    for name in displays():
        _set_ramp(name, _original_ramps.get(name, linear))


class DEVMODEW(ctypes.Structure):
    _fields_ = [("dmDeviceName", wintypes.WCHAR * 32), ("dmSpecVersion", wintypes.WORD),
                ("dmDriverVersion", wintypes.WORD), ("dmSize", wintypes.WORD), ("dmDriverExtra", wintypes.WORD),
                ("dmFields", wintypes.DWORD), ("dmPositionX", ctypes.c_int32), ("dmPositionY", ctypes.c_int32),
                ("dmDisplayOrientation", wintypes.DWORD), ("dmDisplayFixedOutput", wintypes.DWORD),
                ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short),
                ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short), ("dmFormName", wintypes.WCHAR * 32),
                ("dmLogPixels", wintypes.WORD), ("dmBitsPerPel", wintypes.DWORD), ("dmPelsWidth", wintypes.DWORD),
                ("dmPelsHeight", wintypes.DWORD), ("dmDisplayFlags", wintypes.DWORD),
                ("dmDisplayFrequency", wintypes.DWORD), ("dmICMMethod", wintypes.DWORD),
                ("dmICMIntent", wintypes.DWORD), ("dmMediaType", wintypes.DWORD), ("dmDitherType", wintypes.DWORD),
                ("dmReserved1", wintypes.DWORD), ("dmReserved2", wintypes.DWORD),
                ("dmPanningWidth", wintypes.DWORD), ("dmPanningHeight", wintypes.DWORD)]


ENUM_CURRENT_SETTINGS = -1
DM_DISPLAYFREQUENCY = 0x00400000
CDS_UPDATEREGISTRY, CDS_TEST = 0x01, 0x02
user32.EnumDisplaySettingsW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(DEVMODEW)]
user32.ChangeDisplaySettingsExW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(DEVMODEW), wintypes.HWND,
                                            wintypes.DWORD, ctypes.c_void_p]
user32.ChangeDisplaySettingsExW.restype = ctypes.c_long


def _devmode(name, index):
    dm = DEVMODEW()
    dm.dmSize = ctypes.sizeof(DEVMODEW)
    if user32.EnumDisplaySettingsW(name, index & 0xFFFFFFFF, ctypes.byref(dm)):
        return dm
    return None


def list_monitors():
    out, i = [], 0
    while True:
        dd = DISPLAY_DEVICEW()
        dd.cb = ctypes.sizeof(dd)
        if not user32.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
            break
        i += 1
        if not dd.StateFlags & 0x1:
            continue
        cur = _devmode(dd.DeviceName, ENUM_CURRENT_SETTINGS)
        if not cur:
            continue
        rates, k = set(), 0
        while True:
            dm = _devmode(dd.DeviceName, k)
            if not dm:
                break
            k += 1
            if (dm.dmPelsWidth, dm.dmPelsHeight, dm.dmBitsPerPel) == (cur.dmPelsWidth, cur.dmPelsHeight,
                                                                     cur.dmBitsPerPel) and dm.dmDisplayFrequency > 1:
                rates.add(int(dm.dmDisplayFrequency))
        primary = bool(dd.StateFlags & 0x4)
        label = t("monitor_label", n=len(out) + 1, main=t("main_display") if primary else "",
                  w=cur.dmPelsWidth, h=cur.dmPelsHeight)
        out.append({"id": dd.DeviceName, "label": label, "hz": int(cur.dmDisplayFrequency),
                    "rates": sorted(rates), "primary": primary})
    out.sort(key=lambda m: not m["primary"])
    return out


def set_refresh_rate(monitor_id, hz):
    dm = _devmode(monitor_id, ENUM_CURRENT_SETTINGS)
    if not dm:
        return False
    dm.dmDisplayFrequency = int(hz)
    dm.dmFields = DM_DISPLAYFREQUENCY
    if user32.ChangeDisplaySettingsExW(monitor_id, ctypes.byref(dm), None, CDS_TEST, None) != 0:
        return False
    return user32.ChangeDisplaySettingsExW(monitor_id, ctypes.byref(dm), None, CDS_UPDATEREGISTRY, None) == 0


class NV_DVC_INFO(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("currentLevel", ctypes.c_int32),
                ("minLevel", ctypes.c_int32), ("maxLevel", ctypes.c_int32)]


class NvidiaVibrance:
    vendor = "NVIDIA"

    def __init__(self):
        self.ok = False
        self.handles, self.original, self.max_level = [], {}, 63
        try:
            dll = _system_dll("nvapi64.dll" if ctypes.sizeof(ctypes.c_void_p) == 8 else "nvapi.dll")
            qi = dll.nvapi_QueryInterface
            qi.restype = ctypes.c_void_p
            qi.argtypes = [ctypes.c_uint]

            def fn(addr, *args):
                ptr = qi(addr)
                if not ptr:
                    raise OSError("NvAPI function missing")
                return ctypes.CFUNCTYPE(ctypes.c_int, *args)(ptr)

            init = fn(0x0150E828)
            enum = fn(0x9ABDD40D, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))
            self._get = fn(0x4085DE45, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(NV_DVC_INFO))
            self._set = fn(0x172409B4, ctypes.c_void_p, ctypes.c_uint, ctypes.c_int)
            if init() != 0:
                return
            i = 0
            while True:
                h = ctypes.c_void_p()
                if enum(i, ctypes.byref(h)) != 0:
                    break
                self.handles.append(h.value)
                i += 1
            for h in self.handles:
                info = self._info(h)
                if info:
                    self.original[h] = info.currentLevel
                    self.max_level = info.maxLevel or 63
            self.ok = bool(self.original)
        except OSError:
            self.ok = False

    def _info(self, h):
        info = NV_DVC_INFO()
        info.version = ctypes.sizeof(NV_DVC_INFO) | (1 << 16)
        return info if self._get(h, 0, ctypes.byref(info)) == 0 else None

    def set_percent(self, pct):
        if not self.ok:
            return
        level = round((min(max(pct, 50), 100) - 50) / 50 * self.max_level)
        for h in self.handles:
            self._set(h, 0, level)

    def restore(self):
        if self.ok:
            for h, lvl in self.original.items():
                self._set(h, 0, lvl)

    def close(self):
        pass


class AdapterInfo(ctypes.Structure):
    _fields_ = [("iSize", ctypes.c_int), ("iAdapterIndex", ctypes.c_int), ("strUDID", ctypes.c_char * 256),
                ("iBusNumber", ctypes.c_int), ("iDeviceNumber", ctypes.c_int), ("iFunctionNumber", ctypes.c_int),
                ("iVendorID", ctypes.c_int), ("strAdapterName", ctypes.c_char * 256),
                ("strDisplayName", ctypes.c_char * 256), ("iPresent", ctypes.c_int), ("iExist", ctypes.c_int),
                ("strDriverPath", ctypes.c_char * 256), ("strDriverPathExt", ctypes.c_char * 256),
                ("strPNPString", ctypes.c_char * 256), ("iOSDisplayIndex", ctypes.c_int)]


class ADLDisplayID(ctypes.Structure):
    _fields_ = [("iDisplayLogicalIndex", ctypes.c_int), ("iDisplayPhysicalIndex", ctypes.c_int),
                ("iDisplayLogicalAdapterIndex", ctypes.c_int), ("iDisplayPhysicalAdapterIndex", ctypes.c_int)]


class ADLDisplayInfo(ctypes.Structure):
    _fields_ = [("displayID", ADLDisplayID), ("iDisplayControllerIndex", ctypes.c_int),
                ("strDisplayName", ctypes.c_char * 256), ("strDisplayManufacturerName", ctypes.c_char * 256),
                ("iDisplayType", ctypes.c_int), ("iDisplayOutputType", ctypes.c_int),
                ("iDisplayConnector", ctypes.c_int), ("iDisplayInfoMask", ctypes.c_int),
                ("iDisplayInfoValue", ctypes.c_int)]


ADL_COLOR_SATURATION = 4


class AmdSaturation:
    vendor = "AMD"

    def __init__(self):
        self.ok, self.targets = False, []
        try:
            self.dll = dll = _system_dll("atiadlxx.dll" if ctypes.sizeof(ctypes.c_void_p) == 8 else "atiadlxy.dll")
            libc = ctypes.cdll.msvcrt
            libc.malloc.restype = ctypes.c_void_p
            libc.malloc.argtypes = [ctypes.c_size_t]
            self._malloc = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_int)(lambda n: libc.malloc(n))
            if dll.ADL_Main_Control_Create(self._malloc, 1) != 0:
                return
            n = ctypes.c_int()
            if dll.ADL_Adapter_NumberOfAdapters_Get(ctypes.byref(n)) != 0 or n.value <= 0:
                return
            infos = (AdapterInfo * n.value)()
            for a in infos:
                a.iSize = ctypes.sizeof(AdapterInfo)
            dll.ADL_Adapter_AdapterInfo_Get(infos, ctypes.sizeof(infos))
            seen = set()
            for a in infos:
                idx = a.iAdapterIndex
                num, ptr = ctypes.c_int(), ctypes.POINTER(ADLDisplayInfo)()
                if dll.ADL_Display_DisplayInfo_Get(idx, ctypes.byref(num), ctypes.byref(ptr), 0) != 0:
                    continue
                for i in range(num.value):
                    d = ptr[i]
                    disp = d.displayID.iDisplayLogicalIndex
                    if (d.iDisplayInfoValue & 3) != 3 or d.displayID.iDisplayLogicalAdapterIndex != idx:
                        continue
                    if (idx, disp) in seen:
                        continue
                    cur, dflt, mn, mx, st = (ctypes.c_int() for _ in range(5))
                    if dll.ADL_Display_Color_Get(idx, disp, ADL_COLOR_SATURATION, ctypes.byref(cur),
                                                 ctypes.byref(dflt), ctypes.byref(mn), ctypes.byref(mx),
                                                 ctypes.byref(st)) == 0:
                        seen.add((idx, disp))
                        self.targets.append((idx, disp, dflt.value, mx.value, cur.value))
            self.ok = bool(self.targets)
        except Exception:
            self.ok = False

    def set_percent(self, pct):
        if not self.ok:
            return
        pct = min(max(pct, 50), 100)
        for idx, disp, dflt, mx, _orig in self.targets:
            self.dll.ADL_Display_Color_Set(idx, disp, ADL_COLOR_SATURATION,
                                           round(dflt + (pct - 50) / 50 * (mx - dflt)))

    def restore(self):
        if self.ok:
            for idx, disp, _d, _m, orig in self.targets:
                self.dll.ADL_Display_Color_Set(idx, disp, ADL_COLOR_SATURATION, orig)

    def close(self):
        if getattr(self, "dll", None) is not None:
            try:
                self.dll.ADL_Main_Control_Destroy()
            except Exception:
                pass


def make_saturation():
    for cls in (NvidiaVibrance, AmdSaturation):
        try:
            backend = cls()
            if backend.ok:
                return backend
        except Exception:
            pass
    return NoSaturation()


SKIP_EXE = ("unins", "setup", "redist", "vcredist", "vc_redist", "dxsetup", "crash", "report", "helper",
            "prereq", "easyanticheat", "battleye", "beservice", "eac", "updater", "install", "dotnet",
            "directx", "ue4prereq", "uninstall", "cefprocess", "webhelper", "touchup", "cleanup", "dump")
SKIP_DIRS = {"redist", "_commonredist", "commonredist", "directx", "dotnet", "vcredist", "support",
             "installers", "__installer", "easyanticheat", "battleye", "engine", "prerequisites"}
SKIP_GAMES = ("redistributable", "steamworks", "sdk", "dedicated server", "proton", "soundtrack",
              "steam linux runtime", "benchmark")


def _norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def _acronym(name):
    return "".join(w if w.isdigit() else w[0] for w in re.split(r"[^A-Za-z0-9]+", name) if w).lower()


def best_exe(folder, name, max_depth=5):
    cands = []
    base_depth = folder.rstrip("\\/").count(os.sep)
    for root, dirs, files in os.walk(folder):
        if root.count(os.sep) - base_depth >= max_depth:
            dirs[:] = []
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS]
        for f in files:
            fl = f.lower()
            if fl.endswith(".exe") and not any(k in fl for k in SKIP_EXE):
                p = os.path.join(root, f)
                try:
                    cands.append((p, os.path.getsize(p)))
                except OSError:
                    pass
        if len(cands) > 300:
            break
    if not cands:
        return None
    biggest = max(sz for _p, sz in cands) or 1
    n, acr = _norm(name), _acronym(name)

    def score(item):
        p, sz = item
        stem = _norm(os.path.splitext(os.path.basename(p))[0])
        sc = difflib.SequenceMatcher(None, n, stem).ratio() * 4
        if len(acr) >= 2 and stem.startswith(acr):
            sc += 3
        if "shipping" in stem:
            sc += 3
        if "launcher" in stem or "bootstrap" in stem:
            sc -= 2
        return sc + sz / biggest * 1.5

    return max(cands, key=score)[0]


def _steam_games():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            steam = winreg.QueryValueEx(k, "SteamPath")[0].replace("/", "\\")
    except OSError:
        return []
    libs = {steam}
    try:
        with open(os.path.join(steam, "steamapps", "libraryfolders.vdf"), encoding="utf-8") as f:
            libs |= {p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"(.+?)"', f.read())}
    except OSError:
        pass
    out = []
    for lib in libs:
        for acf in glob.glob(os.path.join(lib, "steamapps", "appmanifest_*.acf")):
            try:
                txt = open(acf, encoding="utf-8", errors="ignore").read()
                name = re.search(r'"name"\s+"(.+?)"', txt).group(1)
                inst = re.search(r'"installdir"\s+"(.+?)"', txt).group(1)
            except (OSError, AttributeError):
                continue
            if any(k in name.lower() for k in SKIP_GAMES):
                continue
            folder = os.path.join(lib, "steamapps", "common", inst)
            if os.path.isdir(folder):
                out.append((name, "Steam", folder, None))
    return out


def _epic_games():
    out = []
    pdata = os.environ.get("ProgramData", r"C:\ProgramData")
    for item in glob.glob(os.path.join(pdata, "Epic", "EpicGamesLauncher", "Data", "Manifests", "*.item")):
        try:
            with open(item, encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            continue
        name, folder, exe = m.get("DisplayName"), m.get("InstallLocation"), m.get("LaunchExecutable")
        if not (name and folder and exe) or "games" not in [c.lower() for c in m.get("AppCategories", ["games"])]:
            continue
        hint = os.path.join(folder, exe)
        if "launcher" in exe.lower():
            hint = None
        out.append((name, "Epic", folder, hint))
    return out


def _gog_games():
    import winreg
    out = []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\GOG.com\Games")
    except OSError:
        return out
    i = 0
    while True:
        try:
            sub = winreg.EnumKey(root, i)
        except OSError:
            break
        i += 1
        try:
            with winreg.OpenKey(root, sub) as k:
                name = winreg.QueryValueEx(k, "gameName")[0]
                exe = winreg.QueryValueEx(k, "exe")[0]
                folder = winreg.QueryValueEx(k, "path")[0]
            out.append((name, "GOG", folder, exe))
        except OSError:
            continue
    return out


RIOT_KNOWN = {"valorant": ("VALORANT", r"ShooterGame\Binaries\Win64\VALORANT-Win64-Shipping.exe"),
              "league of legends": ("League of Legends", r"Game\League of Legends.exe")}


def _riot_games():
    out = []
    try:
        pdata = os.environ.get("ProgramData", r"C:\ProgramData")
        with open(os.path.join(pdata, "Riot Games", "RiotClientInstalls.json"), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return out
    for folder in (data.get("associated_client") or {}):
        folder = os.path.normpath(folder)
        if not os.path.isdir(folder):
            continue
        low = folder.lower()
        for key, (name, rel) in RIOT_KNOWN.items():
            if key in low:
                out.append((name, "Riot", folder, os.path.join(folder, rel)))
                break
        else:
            name = os.path.basename(os.path.dirname(folder)) if low.endswith("live") else os.path.basename(folder)
            out.append((name, "Riot", folder, None))
    return out


def scan_installed_games():
    found = {}
    for fn in (_steam_games, _epic_games, _gog_games, _riot_games):
        try:
            entries = fn()
        except Exception:
            entries = []
        for name, store, folder, hint in entries:
            exe = hint if hint and os.path.isfile(hint) else None
            if not exe:
                try:
                    exe = best_exe(folder, name)
                except Exception:
                    exe = None
            if exe:
                key = os.path.basename(exe).lower()
                found.setdefault(key, (name, store, exe))
    return sorted(found.values(), key=lambda g: g[0].lower())


GWL_EXSTYLE = -20
WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TRANSPARENT = 0x08000000, 0x00000080, 0x00000020
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.GetParent.restype = wintypes.HWND
user32.GetParent.argtypes = [wintypes.HWND]


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_cmd():
    if is_frozen():
        return f'"{app_exe()}" --minimized'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.isfile(pyw):
        pyw = sys.executable
    return f'"{pyw}" "{os.path.abspath(sys.argv[0])}" --minimized'


def is_packaged():
    length = ctypes.c_uint32(0)
    try:
        fn = kernel32.GetCurrentPackageFullName
    except AttributeError:
        return False
    fn.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_wchar_p]
    return fn(ctypes.byref(length), None) != 15700


def open_startup_settings():
    os.startfile("ms-settings:startupapps")


def autostart_get():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_NAME)
            return True
    except OSError:
        return False


def autostart_set(on):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, autostart_cmd())
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass


def gamma_range_unlocked():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ICM") as k:
            return winreg.QueryValueEx(k, "GdiIcmGammaRange")[0] == 256
    except OSError:
        return False


def game_icon(exe, path=None):
    return _gi(exe, path, _extract_icon)


def extract_icon_small(path):
    return _extract_icon(path, 64)


TOAST_KEY = "#010203"


shell32 = ctypes.WinDLL("shell32")


def notifications_allowed():
    state = ctypes.c_int(0)
    try:
        if shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0:
            return state.value not in (3, 4)
    except Exception:
        pass
    return True


def prepare_toast(t):
    t.configure(bg=TOAST_KEY)
    t.attributes("-transparentcolor", TOAST_KEY)
    return TOAST_KEY


def make_click_through(t):
    try:
        hwnd = user32.GetParent(t.winfo_id()) or t.winfo_id()
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT)
    except Exception:
        pass


_mutex = None


def acquire_single_instance():
    global _mutex
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    _mutex = kernel32.CreateMutexW(None, False, "Local\\KolorsyncSingleInstance")
    return ctypes.get_last_error() != 183


user32.GetParent.argtypes = [wintypes.HWND]
user32.GetParent.restype = wintypes.HWND
user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int,
                              wintypes.UINT]
user32.LoadImageW.restype = wintypes.HANDLE
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = wintypes.LPARAM
_window_icons = []


def _icon_size(metric, hwnd):
    try:
        dpi = user32.GetDpiForWindow(wintypes.HWND(hwnd)) or 96
        return user32.GetSystemMetricsForDpi(metric, dpi)
    except AttributeError:
        return user32.GetSystemMetrics(metric)


def _apply_window_icons(root, path):
    try:
        hwnd = user32.GetParent(root.winfo_id()) or root.winfo_id()
        for kind, metric in ((1, 11), (0, 49)):
            size = _icon_size(metric, hwnd)
            hicon = user32.LoadImageW(None, path, 1, size, size, 0x10)
            if hicon:
                _window_icons.append(hicon)
                user32.SendMessageW(hwnd, 0x0080, kind, hicon)
    except Exception:
        pass


def set_window_icon(root):
    from kolorsync_common import resource_path
    path = resource_path(os.path.join("assets", "kolorsync.ico"))
    try:
        root.iconbitmap(path)
    except Exception:
        pass
    root.after(300, lambda: _apply_window_icons(root, path))


SCAN_SOURCES = t("scan_win")
APP_FILE_LABEL = ".exe"
APP_FILETYPES = [(t("executables"), "*.exe")]
SATURATION_UNAVAILABLE = t("sat_no_gpu")


user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
user32.MapVirtualKeyW.restype = wintypes.UINT
user32.GetKeyNameTextW.argtypes = [wintypes.LONG, wintypes.LPWSTR, ctypes.c_int]
user32.GetKeyNameTextW.restype = ctypes.c_int
_MOD_VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12}
_EXTENDED = set(range(0x21, 0x29)) | {0x2D, 0x2E, 0x6F, 0x90, 0xA3, 0xA5}


def _pressed(vk):
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


def key_down(spec):
    """Lê o estado da tecla sem a intercetar: o jogo continua a recebê-la."""
    vk = spec.get("vk") if isinstance(spec, dict) else None
    if not vk or not _pressed(vk):
        return False
    return all(_pressed(_MOD_VK[m]) for m in spec.get("mods", []) if m in _MOD_VK)


def key_label(vk):
    """Nome da tecla tal como o Windows o mostra no teclado da pessoa."""
    try:
        scan = user32.MapVirtualKeyW(vk, 0)
        if not scan:
            return ""
        buf = ctypes.create_unicode_buffer(40)
        n = user32.GetKeyNameTextW((scan << 16) | ((vk in _EXTENDED) << 24), buf, 40)
        return buf.value if n else ""
    except Exception:
        return ""


kernel32.GetCurrentProcess.restype = wintypes.HANDLE
kernel32.SetProcessWorkingSetSize.argtypes = [wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t]


def trim_memory():
    """Devolve ao Windows a memória que a app já não está a usar (ex.: depois de fechar a janela)."""
    import gc
    gc.collect()
    try:
        kernel32.SetProcessWorkingSetSize(kernel32.GetCurrentProcess(), ctypes.c_size_t(-1), ctypes.c_size_t(-1))
    except Exception:
        pass
