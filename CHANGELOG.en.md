# Changelog

The full history (in Portuguese) is in [CHANGELOG.md](CHANGELOG.md).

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
