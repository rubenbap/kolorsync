import hashlib
import json
import os
import re
import subprocess
import tempfile

from kolorsync_common import IS_MAC, IS_WIN, LANG, app_exe, is_frozen, resource_path

REPO = "rubenbap/kolorsync"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases/latest"
DOWNLOAD_PREFIX = f"https://github.com/{REPO}/releases/download/"


def current_version():
    for name in (os.path.join("assets", "VERSION"), "VERSION"):
        try:
            with open(resource_path(name), encoding="utf-8") as f:
                value = f.read().strip()
            if value:
                return value
        except OSError:
            pass
    return "0.0.0"


def parse_version(v):
    """2.0.0 > 2.0.0-beta.20.1 > 2.0.0-beta.20 > 2.0.0-beta.19 (antes, os betas eram todos iguais)."""
    base, _, pre = (v or "").strip().lstrip("vV").partition("-")
    nums = [int(x) for x in re.findall(r"\d+", base)[:3]]
    nums += [0] * (3 - len(nums))
    if not pre:
        return tuple(nums) + (1,)
    return tuple(nums) + (0,) + tuple(int(x) for x in re.findall(r"\d+", pre))


def is_newer(latest, current):
    return parse_version(latest) > parse_version(current)


def asset_name():
    if IS_WIN:
        return "Kolorsync.exe"
    if IS_MAC:
        return "Kolorsync-macOS.zip"
    return None


def _language_section(body):
    """Notas com secções '## Português' / '## English': devolve só a da língua da app."""
    parts = re.split(r"(?m)^##\s+(Português|Portugues|English)\s*$", body or "")
    if len(parts) < 3:
        return body or ""
    sections = {("en" if name == "English" else "pt"): text for name, text in zip(parts[1::2], parts[2::2])}
    return sections.get(LANG) or sections.get("en") or parts[2]


def notes_lines(body, limit=8):
    lines = []
    for raw in _language_section(body).splitlines():
        line = raw.strip()
        if line.startswith(("- ", "* ")):
            text = re.sub(r"\*\*|`|\[([^\]]+)\]\([^)]+\)", lambda m: m.group(1) or "", line[2:]).strip()
            if text:
                lines.append(text)
        if len(lines) >= limit:
            break
    return lines


def fetch_latest(timeout=8):
    import urllib.request
    req = urllib.request.Request(API_URL, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"Kolorsync/{current_version()}",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read(1_000_000).decode("utf-8"))
    version = str(data.get("tag_name", "")).lstrip("vV")
    if not version:
        raise ValueError("release without version")
    wanted = asset_name()
    download = None
    for asset in data.get("assets") or []:
        url = str(asset.get("browser_download_url", ""))
        if asset.get("name") == wanted and url.startswith(DOWNLOAD_PREFIX):
            digest = str(asset.get("digest") or "")
            download = {"url": url, "size": int(asset.get("size") or 0),
                        "sha256": digest[7:].lower() if digest.startswith("sha256:") else None}
    page = str(data.get("html_url", ""))
    return {"version": version, "notes": notes_lines(data.get("body")),
            "page": page if page.startswith(f"https://github.com/{REPO}/") else RELEASES_URL,
            "download": download}


def can_self_update():
    if not (IS_WIN and is_frozen()):
        return False
    target = app_exe()
    return target.lower().endswith(".exe") and os.access(os.path.dirname(target), os.W_OK)


def download(info, progress=None, timeout=20):
    import urllib.request
    item = info["download"]
    fd, path = tempfile.mkstemp(prefix="Kolorsync-", suffix=".exe.part")
    digest = hashlib.sha256()
    done = 0
    try:
        req = urllib.request.Request(item["url"], headers={"User-Agent": f"Kolorsync/{current_version()}"})
        with urllib.request.urlopen(req, timeout=timeout) as resp, os.fdopen(fd, "wb") as out:
            total = int(resp.headers.get("Content-Length") or item.get("size") or 0)
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                if progress and total:
                    progress(min(done / total, 1.0))
        if item.get("size") and done != item["size"]:
            raise IOError("incomplete download")
        if not item.get("sha256") or digest.hexdigest() != item["sha256"]:
            raise IOError("missing or wrong checksum")
        final = path[:-5]
        os.replace(path, final)
        return final
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass
        raise


def install_and_restart(new_exe):
    target = app_exe()
    fd, script = tempfile.mkstemp(prefix="kolorsync_update_", suffix=".cmd")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("@echo off\r\n"
                ":wait\r\n"
                f'tasklist /FI "PID eq {os.getpid()}" | find "{os.getpid()}" >nul && '
                "(ping -n 2 127.0.0.1 >nul & goto wait)\r\n"
                "set n=0\r\n"
                ":move\r\n"
                f'move /y "{new_exe}" "{target}" >nul 2>&1 && goto start\r\n'
                "set /a n+=1\r\n"
                "if %n% lss 30 (ping -n 2 127.0.0.1 >nul & goto move)\r\n"
                ":start\r\n"
                f'start "" "{target}"\r\n'
                'del "%~f0"\r\n')
    subprocess.Popen(["cmd", "/c", script], creationflags=0x08000000 | 0x00000008, close_fds=True)
