import ctypes
import ctypes.util
import glob
import os
import plistlib
import re
import sys
import difflib

from kolorsync_common import *
from kolorsync_common import NoSaturation, CONFIG_DIR, game_icon as _gi

PLATFORM_NAME = "macOS"
SCAN_SOURCES = t("scan_mac")
APP_FILE_LABEL = "app"
APP_FILETYPES = [(t("applications"), "*.app"), (t("all_files"), "*")]
SATURATION_UNAVAILABLE = t("sat_no_mac")

_objc = ctypes.CDLL(ctypes.util.find_library("objc"))
ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
_objc.objc_getClass.restype = ctypes.c_void_p
_objc.objc_getClass.argtypes = [ctypes.c_char_p]
_objc.sel_registerName.restype = ctypes.c_void_p
_objc.sel_registerName.argtypes = [ctypes.c_char_p]
_send_addr = ctypes.cast(_objc.objc_msgSend, ctypes.c_void_p).value


class NSSize(ctypes.Structure):
    _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]


def _cls(name):
    return _objc.objc_getClass(name.encode())


def _msg(obj, sel, *args, restype=ctypes.c_void_p, argtypes=()):
    if not obj:
        return None
    fn = ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *argtypes)(_send_addr)
    return fn(obj, _objc.sel_registerName(sel.encode()), *args)


def _str(nsstring):
    if not nsstring:
        return None
    raw = _msg(nsstring, "UTF8String", restype=ctypes.c_char_p)
    return raw.decode("utf-8") if raw else None


def _nsstring(text):
    return _msg(_cls("NSString"), "stringWithUTF8String:", text.encode("utf-8"), argtypes=(ctypes.c_char_p,))


class _Pool:
    def __enter__(self):
        self.p = _msg(_msg(_cls("NSAutoreleasePool"), "alloc"), "init")

    def __exit__(self, *a):
        _msg(self.p, "drain")


def _workspace():
    return _msg(_cls("NSWorkspace"), "sharedWorkspace")


def _app_path(app):
    bundle = _str(_msg(_msg(app, "bundleURL"), "path"))
    if bundle and bundle.endswith(".app"):
        return bundle
    return _str(_msg(_msg(app, "executableURL"), "path"))


def foreground_path():
    with _Pool():
        app = _msg(_workspace(), "frontmostApplication")
        return _app_path(app) if app else None


def foreground_exe():
    path = foreground_path()
    return os.path.basename(path).lower() if path else None


def list_windows():
    out = {}
    own = os.getpid()
    with _Pool():
        apps = _msg(_workspace(), "runningApplications")
        n = _msg(apps, "count", restype=ctypes.c_ulong) or 0
        for i in range(n):
            app = _msg(apps, "objectAtIndex:", i, argtypes=(ctypes.c_ulong,))
            if _msg(app, "activationPolicy", restype=ctypes.c_long) != 0:
                continue
            if _msg(app, "processIdentifier", restype=ctypes.c_int) == own:
                continue
            path = _app_path(app)
            name = _str(_msg(app, "localizedName")) or ""
            if path:
                key = os.path.basename(path).lower()
                if key not in ("finder.app",):
                    out.setdefault(key, (name, path))
    return sorted((k, n, p) for k, (n, p) in out.items())


def _extract_icon(path, size=256):
    from PIL import Image
    import io
    with _Pool():
        img = _msg(_workspace(), "iconForFile:", _nsstring(path), argtypes=(ctypes.c_void_p,))
        if not img:
            return None
        _msg(img, "setSize:", NSSize(size, size), restype=None, argtypes=(NSSize,))
        tiff = _msg(img, "TIFFRepresentation")
        if not tiff:
            return None
        length = _msg(tiff, "length", restype=ctypes.c_ulong)
        ptr = _msg(tiff, "bytes")
        data = ctypes.string_at(ptr, length)
    im = Image.open(io.BytesIO(data))
    best, frame = None, 0
    try:
        while True:
            im.seek(frame)
            if best is None or im.size[0] > best.size[0]:
                best = im.convert("RGBA").copy()
            frame += 1
    except EOFError:
        pass
    return best


def game_icon(exe, path=None):
    return _gi(exe, path, _extract_icon)


def extract_icon_small(path):
    img = _extract_icon(path, 64)
    return img.resize((64, 64)) if img else None


_cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
_cg.CGGetActiveDisplayList.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32),
                                       ctypes.POINTER(ctypes.c_uint32)]
_cg.CGSetDisplayTransferByTable.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_float),
                                            ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float)]
_cg.CGSetDisplayTransferByTable.restype = ctypes.c_int32
_cg.CGDisplayRestoreColorSyncSettings.restype = None


def _displays():
    ids = (ctypes.c_uint32 * 16)()
    n = ctypes.c_uint32()
    if _cg.CGGetActiveDisplayList(16, ids, ctypes.byref(n)) != 0:
        return []
    return list(ids[:n.value])


def foreground_display():
    return None  # no macOS aplica-se a todos os ecrãs


def apply_gamma(p, only=None):
    tables = [(ctypes.c_float * 256)() for _ in range(3)]
    for i in range(256):
        for ch, v in enumerate(transfer(p, i / 255.0)):
            tables[ch][i] = v
    ok = True
    for d in _displays():
        ok &= _cg.CGSetDisplayTransferByTable(d, 256, *tables) == 0
    return ok


def reset_gamma():
    _cg.CGDisplayRestoreColorSyncSettings()


_cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
_cf.CFArrayGetCount.restype = ctypes.c_long
_cf.CFArrayGetCount.argtypes = [ctypes.c_void_p]
_cf.CFArrayGetValueAtIndex.restype = ctypes.c_void_p
_cf.CFArrayGetValueAtIndex.argtypes = [ctypes.c_void_p, ctypes.c_long]
_cf.CFRelease.argtypes = [ctypes.c_void_p]
for _fn, _res in (("CGDisplayCopyDisplayMode", ctypes.c_void_p), ("CGDisplayModeGetRefreshRate", ctypes.c_double),
                  ("CGDisplayModeGetWidth", ctypes.c_size_t), ("CGDisplayModeGetHeight", ctypes.c_size_t),
                  ("CGDisplayModeGetPixelWidth", ctypes.c_size_t), ("CGDisplayCopyAllDisplayModes", ctypes.c_void_p),
                  ("CGDisplayModeRelease", None), ("CGMainDisplayID", ctypes.c_uint32),
                  ("CGBeginDisplayConfiguration", ctypes.c_int32), ("CGConfigureDisplayWithDisplayMode", ctypes.c_int32),
                  ("CGCompleteDisplayConfiguration", ctypes.c_int32), ("CGCancelDisplayConfiguration", ctypes.c_int32)):
    getattr(_cg, _fn).restype = _res
_cg.CGDisplayCopyDisplayMode.argtypes = [ctypes.c_uint32]
_cg.CGDisplayCopyAllDisplayModes.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
for _fn in ("CGDisplayModeGetRefreshRate", "CGDisplayModeGetWidth", "CGDisplayModeGetHeight",
            "CGDisplayModeGetPixelWidth", "CGDisplayModeRelease"):
    getattr(_cg, _fn).argtypes = [ctypes.c_void_p]
_cg.CGBeginDisplayConfiguration.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
_cg.CGConfigureDisplayWithDisplayMode.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]
_cg.CGCompleteDisplayConfiguration.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
_cg.CGCancelDisplayConfiguration.argtypes = [ctypes.c_void_p]


def _shape(mode):
    return (_cg.CGDisplayModeGetWidth(mode), _cg.CGDisplayModeGetHeight(mode), _cg.CGDisplayModeGetPixelWidth(mode))


def _modes_same_shape(display):
    cur = _cg.CGDisplayCopyDisplayMode(display)
    if not cur:
        return None, {}
    shape = _shape(cur)
    hz = int(round(_cg.CGDisplayModeGetRefreshRate(cur)))
    _cg.CGDisplayModeRelease(cur)
    found = {}
    arr = _cg.CGDisplayCopyAllDisplayModes(display, None)
    if arr:
        for i in range(_cf.CFArrayGetCount(arr)):
            mode = _cf.CFArrayGetValueAtIndex(arr, i)
            rate = int(round(_cg.CGDisplayModeGetRefreshRate(mode)))
            if rate > 1 and _shape(mode) == shape:
                found.setdefault(rate, i)
        found = {rate: (arr, idx) for rate, idx in found.items()}
    return (hz, shape, arr), found


def list_monitors():
    out = []
    main = _cg.CGMainDisplayID()
    for d in _displays():
        info, found = _modes_same_shape(d)
        if not info:
            continue
        hz, shape, arr = info
        primary = d == main
        out.append({"id": d, "label": t("monitor_label", n=len(out) + 1, main=t("main_display") if primary else "",
                                       w=shape[0], h=shape[1]),
                    "hz": hz, "rates": sorted(found), "primary": primary})
        if arr:
            _cf.CFRelease(arr)
    out.sort(key=lambda m: not m["primary"])
    return out


def set_refresh_rate(monitor_id, hz):
    info, found = _modes_same_shape(monitor_id)
    if not info:
        return False
    arr = info[2]
    try:
        if int(hz) not in found:
            return False
        mode = _cf.CFArrayGetValueAtIndex(arr, found[int(hz)][1])
        cfg = ctypes.c_void_p()
        if _cg.CGBeginDisplayConfiguration(ctypes.byref(cfg)) != 0:
            return False
        if _cg.CGConfigureDisplayWithDisplayMode(cfg, monitor_id, mode, None) != 0:
            _cg.CGCancelDisplayConfiguration(cfg)
            return False
        return _cg.CGCompleteDisplayConfiguration(cfg, 2) == 0
    finally:
        if arr:
            _cf.CFRelease(arr)


def gamma_range_unlocked():
    return True


def make_saturation():
    return NoSaturation()


def notifications_allowed():
    return True


_lock_file = None


def acquire_single_instance():
    global _lock_file
    import fcntl
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        _lock_file = open(os.path.join(CONFIG_DIR, ".lock"), "w")
        fcntl.flock(_lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


_AGENT = os.path.expanduser("~/Library/LaunchAgents/com.kolorsync.app.plist")


def _launch_args():
    if getattr(sys, "frozen", False):
        return [sys.executable, "--minimized"]
    return [sys.executable, os.path.abspath(sys.argv[0]), "--minimized"]


def is_packaged():
    return False


def open_startup_settings():
    pass


def autostart_get():
    return os.path.exists(_AGENT)


def autostart_set(on):
    if on:
        os.makedirs(os.path.dirname(_AGENT), exist_ok=True)
        with open(_AGENT, "wb") as f:
            plistlib.dump({"Label": "com.kolorsync.app", "ProgramArguments": _launch_args(),
                           "RunAtLoad": True}, f)
    elif os.path.exists(_AGENT):
        os.remove(_AGENT)


SKIP_GAMES = ("redistributable", "steamworks", "sdk", "dedicated server", "soundtrack", "benchmark")


def _norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def _best_app(folder, name):
    apps = [p for p in glob.glob(os.path.join(folder, "*.app")) + glob.glob(os.path.join(folder, "*", "*.app"))
            if not any(k in os.path.basename(p).lower() for k in ("uninstall", "crash", "launcher", "setup"))]
    if not apps:
        return None
    n = _norm(name)
    return max(apps, key=lambda p: difflib.SequenceMatcher(None, n, _norm(os.path.basename(p)[:-4])).ratio())


def _steam_games():
    steam = os.path.expanduser("~/Library/Application Support/Steam")
    libs = {steam}
    try:
        with open(os.path.join(steam, "steamapps", "libraryfolders.vdf"), encoding="utf-8") as f:
            libs |= set(re.findall(r'"path"\s+"(.+?)"', f.read()))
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
            app = _best_app(os.path.join(lib, "steamapps", "common", inst), name)
            if app:
                out.append((name, "Steam", app))
    return out


def _applications_games():
    out = []
    for base in ("/Applications", os.path.expanduser("~/Applications")):
        for app in glob.glob(os.path.join(base, "*.app")) + glob.glob(os.path.join(base, "*", "*.app")):
            try:
                with open(os.path.join(app, "Contents", "Info.plist"), "rb") as f:
                    info = plistlib.load(f)
            except Exception:
                continue
            cat = str(info.get("LSApplicationCategoryType", "")).lower()
            if "games" in cat:
                name = info.get("CFBundleDisplayName") or info.get("CFBundleName") or os.path.basename(app)[:-4]
                out.append((name, t("applications"), app))
    return out


def scan_installed_games():
    found = {}
    for fn in (_steam_games, _applications_games):
        try:
            for name, store, path in fn():
                found.setdefault(os.path.basename(path).lower(), (name, store, path))
        except Exception:
            pass
    return sorted(found.values(), key=lambda g: g[0].lower())


def prepare_toast(t):
    try:
        t.attributes("-transparent", True)
        t.configure(bg="systemTransparent")
        return "systemTransparent"
    except Exception:
        return "#1b1e25"


def make_click_through(t):
    pass


def set_window_icon(root):
    try:
        from PIL import Image, ImageTk
        root._kolor_icon = ImageTk.PhotoImage(Image.open(resource_path(os.path.join("assets", "kolorsync_256.png"))))
        root.iconphoto(True, root._kolor_icon)
    except Exception:
        pass


def key_down(spec):
    return False


def key_label(vk):
    return ""


def trim_memory():
    import gc
    gc.collect()
