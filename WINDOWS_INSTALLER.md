# Windows installer build

The Windows package is built as a PyInstaller one-folder application and wrapped with Inno Setup.

## Local build

1. Install Python 3.11 and Inno Setup 6 or 7.
2. Open PowerShell in the project folder.
3. Create and activate a virtual environment:
   ```powershell
   py -3.11 -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
4. Run the build helper:
   ```powershell
   .\build_windows.ps1
   ```

The installer and SHA-256 sidecar are written to `installer-output/`:

- `AFTERGLOW-Setup-1.1.0.exe`
- `AFTERGLOW-Setup-1.1.0.exe.sha256`

The script also builds a console diagnostics executable and runs its frozen-app import self-test before creating the installer.

## GitHub Actions build

The workflow is `.github/workflows/build-windows-installer.yml`.

1. Push the source changes and create a GitHub Release tagged `v1.1.0`.
2. Open **Actions → Build Windows installer → Run workflow**.
3. Select the `main` branch and set `release_tag` to `v1.1.0`.
4. When the workflow completes, check that the installer and `.sha256` file are attached to the release.

## Updating from the previous branded build

The installer keeps the existing AppId so it can upgrade the previous installation in place. The application migrates its SQLite library, album covers, custom banner files and appearance preferences from the old `AFTERGLOW FM` AppData folder. It does not delete the old data folder.
