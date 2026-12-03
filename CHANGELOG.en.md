# Changelog

The full history (in Portuguese) is in [CHANGELOG.md](CHANGELOG.md).

## [2.0.0] — 2026-12-03
Big update: Kolorsync was rebuilt from scratch and is still completely free.
### New
- New PySide6 (Qt) interface: smooth resizing and maximizing, a neutral look with your favorite profiles as tabs at the top, and the new “Color iris” logo.
- Brightness curve with ready-made shapes, to lift shadows without washing out the rest.
- Game capture (key of your choice) to see before and after on your own game; optional automatic capture.
- My presets: up to 20, applied to any profile, with export and import by short code (KS2-XXXX-XXXX-XXXX).
- Color-blind assist: three types and three levels.
- With several displays, a game's profile only changes the display the game is on.
- Closing the window leaves only the lightweight core running by the clock.
### Improved
- Compiled with Nuitka: half-size .exe and faster start; less work in the background.
- Updates without a checksum (SHA-256) are refused.
### Note
- 2.0 is Windows only. On macOS, the latest version is 1.4.2.

## [2.0.0-beta.20.8] — 2026-12-03
### Changed
- Kolorsync is now completely free: there is no Pro anymore. The brightness curve, color-blind assist, 20 presets and export/import by code are available to everyone.
- The “Pro” tab is now called “Advanced” and the gold “PRO ◆” notices are gone.
### Removed
- The 2-preset limit of the free version and the test-only Pro unlock.
- Unused imports (the app starts a little lighter).

## [2.0.0-beta.20.7] — 2026-12-03
### Changed
- With several displays, a game's profile only changes colors on the display the game is on; the others stay normal. If the game moves to another display, the colors follow it. It can be turned off in Settings (“Only on the game's display”). Desktop still applies to all displays.

## [2.0.0-beta.20.6] — 2026-12-03
### Added
- Profile tabs at the top have a “×” to close them, like in a browser. The profile stays saved and shows in “More”; if it was open, you go back to Desktop.

## [2.0.0-beta.20.5] — 2026-12-03
### Changed
- The brightness curve and color-blind assist are now Pro only. In the free version they show as locked, with a gold “PRO ◆” notice. A curve that was already saved can still be turned off.

## [2.0.0-beta.20.4] — 2026-12-03
### Changed
- Exporting and importing presets by code is now Pro only. In the free version the panel shows a notice instead of the tabs; the 2 free presets are tuned by hand and can be applied to any profile.

## [2.0.0-beta.20.3] — 2026-12-03
### Changed
- My presets: the free version keeps 2 presets; with Pro you can keep up to 20 (saved or imported by code). Anyone who already has more keeps them all but can't add new ones.
- Buying Pro in the Store isn't wired up yet: for now Pro can only be turned on for testing.

## [2.0.0-beta.20.2] — 2026-12-03
### Changed
- Clicking the “Kolorsync” logo at the top goes back to the start: it opens Desktop on the “Adjustments” tab.

## [2.0.0-beta.20.1] — 2026-12-03
### Changed
- New “Color iris” logo: a six-color wheel with a square pupil, on a dark tile with cut corners. Used for the app icon, tray, taskbar and Store.
- The icon is generated from code on every build, at every size (16 to 1024 px).

## [2.0.0-beta.20] — 2026-12-03
### Changed
- New look for “Adjustments” and “Pro” (neutral version 3): big preview on the left and the controls panel on the right, with segmented bars and the value beside them; “Reset” and “Save” at the bottom of the panel; slim status bar at the bottom of the window.
- Quick styles as buttons with each one's color; a hint with the capture key when there is no capture yet.
- “Pro”: big curve with the ready-made shapes below; before and after, capture key and color blindness in the right panel.
- Color blindness: buttons in each type's color and a drag bar for the level (Mild, Moderate, Strong); applies as soon as you choose.
- Export and Import in one panel with two tabs.
- Narrow window: the controls panel moves below the preview.
### Fixed
- Updates compare beta versions correctly (before, 2.0.0-beta.20 was not seen as newer than 2.0.0-beta.19).
### Security
- An update without a checksum (SHA-256) is refused; the update script uses a unique name in the temp folder.
- Pasted share codes have a length limit; dependency versions have upper bounds.

## [2.0.0-beta.19] — 2026-12-03
### Changed
- Start of the new look (neutral version 3): neutral graphite and white, with gold only for Pro; Chakra Petch for titles and Inter for text (OFL license, bundled with the app).
- No sidebar: favorite profiles become tabs at the top; “More” opens the full list, with search and the star to add or remove favorites.
- The top bar also holds “My presets”, the display Hz, “Pause” and Settings (display, notifications, start with Windows and updates).
- Switches and buttons with square corners.

## [2.0.0-beta.18] — 2026-12-02
### Changed
- The “Import” card centers its content when it gets taller (narrow window, cards side by side).
- The code in “Export” and the paste box are no longer cut on narrow cards.
- With a narrow window, “+ Save current” keeps its normal size instead of filling the whole width.

## [2.0.0-beta.17] — 2026-12-02
### Changed
- Simpler “My presets”: the “Apply to” box at the top is gone. Each card's “Apply ▾” opens the list of your profiles and you pick where to apply there (same for “Try it”).
- Each card shows the capture of the game the preset was saved in.
- “Share” is now “Export”.

## [2.0.0-beta.16] — 2026-12-02
### Changed
- New look for “Share” and “Import”: both cards share the same style and height, the preset name stands out, the code sits in a bigger ticket, and the import buttons only show once you paste a valid code (with the preview).

## [2.0.0-beta.15] — 2026-12-02
### Changed
- In the sidebar, “Your games” is now “Profiles”, since the list includes the Desktop, which isn't a game.

## [2.0.0-beta.14] — 2026-12-02
### Changed
- “My presets” adapts better to the window size: the top wraps to two lines when narrow, and the “Share” and “Import” cards move below, full width, side by side.
- Tidier “Import” card: the title no longer overlaps and “Save to my presets” is no longer cut.
- The mouse back and forward buttons move between menus (presets, games and tabs).
- The notice that Kolorsync keeps running by the clock shows again every time you close the window (before, only the first time).

## [2.0.0-beta.13] — 2026-12-02
### Changed
- New “Pro” tab with every Pro feature: the brightness curve, the before and after with your capture, and color blindness (now Pro, moved out of the presets).
- Much shorter share codes: KS2-XXXX-XXXX-XXXX (five groups with a curve). They no longer carry the name; whoever imports picks one. No look-alike letters (I/1, O/0). Old KS1 codes still work.
- “Receive” is now “Import”, with a new card: a big paste box that turns green for a valid code and red for an invalid one, “Save to my presets” and “Try it”.
- Narrower preset cards with the icon of the game the preset was saved in, like in the sidebar.
- The “Saved” button no longer cuts its text and the full version shows in the sidebar.

## [2.0.0-beta.12] — 2026-12-02
### Changed
- New look for “Curve and capture”: filled graph, tone bar and a badge showing how much the shadows are lifted; ready-made shapes as buttons with a drawing of the curve; the chosen shape's name highlighted; the capture key shown as a keyboard key, with “Change”.

## [2.0.0-beta.11] — 2026-12-02
### Fixed
- Preset cards without a capture show only the graph, large, with the color strips (it used to appear twice).

## [2.0.0-beta.10] — 2026-12-02
### Changed
- My presets become cards: on top, a capture of the chosen game with the preset applied (or the graph, large, without a capture); below, a graph with the curve, color channels and before/after colors.
### Added
- Optional automatic capture (off by default), under “Curve and capture”: takes one capture the first time you open each game.

## [2.0.0-beta.9] — 2026-12-02
### Added
- Color blindness under Presets: weak green, weak red or weak blue, at mild, moderate or strong level. Boosts the difference between colors.
### Changed
- The curve and capture move to their own tab in each game (“Curve and capture”), next to “Adjustments”.
- The My presets page adapts when the window gets narrow.

## [2.0.0-beta.8] — 2026-12-02
### Changed
- My presets now has its own page in the sidebar, with the list, code sharing and the choice of game to apply to. The game editor keeps only the “Save current as preset” button, under Presets.

## [2.0.0-beta.7] — 2026-12-02
### Changed
- The app is now compiled with Nuitka: the .exe is half the size, starts faster and is harder to tamper with.

## [2.0.0-beta.6] — 2026-12-02
### Improved
- Lighter in the background: the capture key is only watched while a game with a profile is in front, the focused program is only looked up when it changes, and memory no longer in use is given back to Windows when the window closes.

## [2.0.0-beta.5] — 2026-12-02
### Changed
- My presets is limited to 20; when the list is full, the app asks you to delete one before saving another.

## [2.0.0-beta.4] — 2026-12-02
### Added
- My presets (Pro): save the current settings under any name (e.g. “donk cs2”), apply them to any game, rename or delete them.
- Share by code: copy a preset's code, and whoever pastes it sees a preview before applying or saving it. The code only carries the color values and the name.

## [2.0.0-beta.3] — 2026-12-02
### Changed
- The capture key is now your choice: click the button and press a key, a combination (e.g. Ctrl+F10) or a side mouse button.

## [2.0.0-beta.2] — 2026-12-02
### Added
- Color curve (Pro): drag five points to lift only the shadows without washing out the rest, with ready-made starting points (Visible shadows, Competitive contrast, Cinema).
- Game capture for the preview: press the capture key (F10 by default) in the game and tune the curve on an image of it, with a before/after comparison. The capture stays on your PC.

## [2.0.0-beta.1] — 2026-12-02
### Changed
- Interface rebuilt with PySide6 (Qt): resizing and maximizing the window is smooth, with no lag.
- Closing the window keeps Kolorsync running in the icon next to the clock, with only the lightweight core active. To quit, use “Quit” in that icon's menu.
- Opening Kolorsync while it's already running brings up the window instead of a notice.

## [1.4.2] — 2026-12-02
### Fixed
- Changing the window height no longer lags: the panel's scrollbar no longer pops in and out (which forced everything to re-lay out).

## [1.4.1] — 2026-12-02
### Fixed
- Resizing or maximizing the window is much smoother: the panel only re-lays out when you let go, and the sliders draw faster.

## [1.4.0] — 2026-12-01
### Added
- Updates area: the app tells you when a new version is out, shows what's new and installs it in one click (GitHub version).
- Automatic checking can be turned off under Updates.
- The Microsoft Store version has no checker of its own: updates come through the Store.

### Changed
- The language always follows the system; the language selector was removed.
