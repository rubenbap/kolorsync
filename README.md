<p align="center">
  <img src="assets/kolorsync_256.png" width="128" alt="Kolorsync">
</p>

<h1 align="center">Kolorsync</h1>

<p align="center"><b>English</b> · <a href="README.pt.md">Português</a></p>

<p align="center">
  Per-game color profiles for Windows and macOS.<br>
  Tune gamma, brightness, contrast, colors and saturation <b>only while each game is running</b>.<br>
  When you leave the game, your screen goes back to normal.
</p>

<p align="center">
  <img src="assets/demo.gif" width="820" alt="Kolorsync demo">
</p>

<p align="center">
  <img src="assets/screenshot.png" width="820" alt="Kolorsync panel">
</p>

> These images are a design preview; the games and icons are generic.
> The app shows the real icons, read from each game's executable.

## Features

- **Per-game profiles**: gamma, brightness, contrast, red, green, blue and saturation.
- **Automatic**: the profile is applied when the game comes to the foreground and removed when you leave (Alt+Tab included).
- **Desktop profile**: a profile of its own for when you're not gaming.
- **Installed game detection**: Steam, Epic, GOG and Riot (on macOS: Steam and the Applications folder).
- **Game icons**, read from the executable itself, no internet needed.
- **Saturation** on NVIDIA (digital vibrance) and AMD GPUs.
- **Presets**: Vivid, Visibility, Cinema, Night and Competitive.
- **Subtle notification** when a profile turns on.
- **Refresh rate**: see and change your display's Hz without opening system settings, with automatic confirmation (if the screen fails, it reverts to the previous rate after 15 s).
- **English and Portuguese**: automatically follows your system language.
- **In-app updates**: tells you when a new version is out and installs it in one click (the Store version is updated by the Store).
- **Start with the system**, quick pause and single instance.

## Download

Go to **[Releases](../../releases)** and download:

| System | File | How to open |
|---|---|---|
| Windows 10/11 | `Kolorsync.exe` | Double-click. If SmartScreen warns you: *More info → Run anyway*. |
| macOS 12+ | `Kolorsync-macOS.zip` | Unzip, drag to Applications and, the first time, *right-click → Open*. |

The warning appears because the app doesn't have a paid code-signing certificate yet.

## Anti-cheat

Kolorsync is designed not to interfere with anti-cheats (VAC, Vanguard, EAC, BattlEye, FACEIT):

- **It never touches the game**: it doesn't open the process, doesn't read or write memory, doesn't inject code, draws no overlays and installs no drivers.
- It finds the active game by asking the system which window is in the foreground, just like Task Manager.
- Colors use the same system and driver functions as f.lux, Windows Night light, NVIDIA Control Panel, AMD Adrenalin and VibranceGUI.

No anti-cheat publishes a complete list of what it allows, so there are no absolute guarantees.
FACEIT lists VibranceGUI, which uses the same method, as safe.

## Privacy

- No data collection ([privacy policy](PRIVACY.md)). The only internet access is the GitHub version's update check (can be turned off); the Store version never goes online.
- No administrator permissions needed.
- It only writes to its settings folder
  (`%APPDATA%\Kolorsync` on Windows, `~/Library/Application Support/Kolorsync` on macOS)
  and, if you turn on autostart, to a startup entry for your user.
- When it closes, it restores your display's original colors, including any calibration you already had.

## Limitations

- **macOS**: saturation isn't available (Apple doesn't expose GPU vibrance).
- **Windows**: the system limits very extreme gamma values. To allow them, create the DWORD
  `GdiIcmGammaRange = 256` in `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ICM` and restart.
- Some games in exclusive fullscreen ignore gamma; *borderless* mode always works.
- Intel GPUs: gamma and colors work; saturation doesn't.

## Build from source

You need Python 3.9+ ([python.org](https://www.python.org/downloads/); on Windows tick *Add Python to PATH*).

```bash
git clone https://github.com/rubenbap/kolorsync.git
cd kolorsync
pip install -r requirements.txt
python Kolorsync.py          # run without building
```

To build the executable:

- **Windows**: `scripts\build_windows.bat` → `dist\Kolorsync.exe`
- **macOS**: `./scripts/build_macos.sh` → `dist/Kolorsync.app`

### Releasing a version

GitHub Actions builds both versions on every push to `main` and publishes them in a Release
named after the number in the `VERSION` file. To ship a new version, change that number
(for example to `1.3.0`) and push.

## Project layout

```
Kolorsync.py          interface (CustomTkinter)
kolorsync_common.py   settings, profiles, validation and translations
platform_win.py       Windows: gamma (GDI), NVIDIA (NvAPI), AMD (ADL), game detection
platform_mac.py       macOS: gamma (CoreGraphics), active app (NSWorkspace), game detection
packaging/            Microsoft Store (MSIX) package
assets/               icon and images
scripts/              build scripts
```

## License

[MIT](LICENSE)
