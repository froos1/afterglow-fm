## v1.1.2 — Remove sidebar background photo

- Removed the decorative photo from the lower-left sidebar scene; its space and all other player UI remain unchanged.

# Changelog

## v1.1.1 — Startup crash fix

- Fixed the left navigation sidebar being passed to `QBoxLayout.addWidget()` as a layout instead of its owning widget, which caused the application to crash during startup.
- Bumped the Windows installer and app version to `1.1.1`.


## v1.1.0 — AFTERGLOW visual redesign

- Rebuilt the main window around the new reference: left navigation, searchable track table, dedicated Now Playing panel and full-width bottom transport bar.
- Added the original AFTERGLOW sunset / palm-tree / orbital logo and new Windows application icon.
- Removed "FM" from the player name, window titles, dialogs, shortcuts, installer and update package names.
- Preserved playback, auto-advance, shuffle/repeat, library, playlists, favorites, DSP equalizer, custom backgrounds and the in-app update centre.
- Migrates existing library data, cached artwork and appearance preferences from the previous application folder.
- Windows installer output is `AFTERGLOW-Setup-1.1.0.exe`.


## v1.0.6 — Auto-play and in-app updates

- Fixed end-of-track detection with a timer-backed QAudioSink drain check and deferred track switching.
- Added sequential, shuffle, repeat-all and repeat-one playback behavior.
- Added an in-app Update Center that checks the latest stable GitHub Release.
- Downloads the Windows installer and verifies its SHA-256 checksum before allowing installation.
- Keeps the production player windowless and stores downloaded update files outside the install directory.


## v1.0.5 — Installer launcher packaging fix

- Install the main `AFTERGLOW.exe` explicitly into the installation root.
- Copy PyInstaller's `_internal` runtime directory separately and recursively.
- Verify the executable and `python311.dll` are present before creating Setup.exe.


## v1.0.4 — Visible Windows startup diagnostics

- Added a separate console-enabled PyInstaller build used only for CI smoke tests.
- Kept the production player windowless (no console window).
- GitHub Actions now captures PyInstaller bootloader output as well as the Python self-test report.
- Installer output is `AFTERGLOW-FM-Setup-1.0.4.exe`.


## v1.0.3 — Packaged startup diagnostics

- Added a persistent import self-test report in the Windows temporary directory.
- GitHub Actions now prints the exact failing import and traceback when the frozen executable fails its smoke test.
- Installer output is versioned as `AFTERGLOW-FM-Setup-1.0.3.exe`.


## v1.0.2 — Windows startup fix

- Fixed the PyInstaller build excluding Python's standard-library `unittest` module, which NumPy/SciPy require at runtime.
- Explicitly collect `unittest` submodules in the frozen application.
- Added an executable self-test in the Windows build workflow to catch missing bundled imports before publishing the installer.
- Rebuilt installer filename: `AFTERGLOW-FM-Setup-1.0.2.exe`.


## v1.0.0 — First Release

- Local desktop music player built with Python and PySide6.
- Local library, search, playlists and favorites.
- DSP equalizer with custom saved presets.
- Audio spectrum visualization.
- Customizable background images and animation effects.
- Dark VHS / synthwave visual theme.

## v1.0.1 — Windows installer and app-data storage

- Added a Windows Setup.exe build pipeline.
- Installer stores the library database and album art in per-user AppData.

## Packaging update (post-release build tooling)

- Added PyInstaller one-folder build configuration.
- Added Inno Setup installer script and local PowerShell build helper.
- Added a Windows GitHub Actions workflow to build `AFTERGLOW-FM-Setup-1.0.0.exe`.
- Moved frozen-app database and album art storage to the per-user AppData folder.
