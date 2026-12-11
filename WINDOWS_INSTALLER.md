# Build and install AFTERGLOW FM on Windows

## What the installer does

The Windows installer is built from the project with PyInstaller (one-folder mode) and Inno Setup. It creates:

`installer-output/AFTERGLOW-FM-Setup-1.0.6.exe`

The Setup program installs the app under the current Windows user's Local AppData Programs folder. It does not require the user to install Python separately.

## Build locally

Requirements:
- Windows 10/11 x64
- Python 3.10+ (Python 3.11 is used in CI)
- Inno Setup 6 or 7

1. Open the project folder in PowerShell.
2. Install Inno Setup from https://jrsoftware.org/isdl.php if it is not already installed.
3. Run:

```powershell
py -m venv .venv-build
.venv-build\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt
.\build_windows.ps1
```

The installer will be placed in `installer-output`.

If PowerShell blocks the script, run this once for the current terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then run `.\build_windows.ps1` again.

## Build through GitHub Actions (recommended)

After committing and pushing the packaging files:

1. Create a new GitHub Release tagged `v1.0.6` (the existing `v1.0.0` release stays unchanged).
2. Open the repository on GitHub.
3. Select **Actions → Build Windows installer**.
3. Choose **Run workflow** on branch `main`.
5. Keep `release_tag` as `v1.0.6` to attach the finished installer to the new release.
6. Click **Run workflow** and wait for the workflow to complete.
7. Open **Releases → v1.0.6**. The asset `AFTERGLOW-FM-Setup-1.0.6.exe` should be attached.
8. You can also download the build artifact from the completed Actions run.

The workflow uses a Windows runner so it builds a native Windows executable. A Linux/macOS build does not produce a Windows `.exe`.

## In-app update center

The installed app includes a `SOFTWARE UPDATES` button. It requests the latest stable release from GitHub, downloads the exact `AFTERGLOW-FM-Setup-x.y.z.exe` asset and its `.sha256` sidecar, verifies the downloaded installer, then launches Inno Setup after user confirmation.

The updater does not embed a GitHub access token. GitHub's unauthenticated latest-release endpoint only works for a publicly readable repository. If the source repository remains private, create a separate public releases-only repository, set `UPDATE_REPOSITORY` in `updater.py` to its `owner/name`, and attach the installer plus checksum to that public repository. Never place a personal access token in the shipped app.

## User data storage

The installed application stores its database and extracted album covers in the user's Qt `AppDataLocation`, not in the installation folder. Uninstalling or updating the application therefore does not intentionally delete those user files.

Custom backgrounds are already saved in the application's per-user settings/data location.


## Migrate your current library from the source folder

The source/development build stores `afterglow_library.db` and `covers/` beside the source files. The installed build stores the database and album art in the user's Qt `AppDataLocation`.

The migration helper copies both the SQLite database and cover files, then updates saved cover paths in the copied database. It does not alter the original project database or covers.

1. Install AFTERGLOW FM 1.0.6.
2. Close the installed player if it is running.
3. Open PowerShell in your existing `afterglow_fm` source folder.
4. Activate the existing virtual environment, or run its Python executable directly.
5. Execute:

```powershell
python migrate_library.py
```

If an AppData database already exists, the script stops instead of overwriting it. Only use the explicit overwrite option after making sure the current installed library can be replaced:

```powershell
python migrate_library.py --overwrite
```

The helper creates a backup of an existing destination database before replacing it. The source database and source covers remain untouched.

## Diagnosing frozen-app startup failures

When the packaged self-test runs, it writes its import results to `%TEMP%\\afterglow_fm_self_test.log`. If a required module cannot load, the report includes the first failing import and Python traceback. GitHub Actions prints that report in the failed step log automatically.

## Installer root executable fix in v1.0.6

The Inno Setup file list now copies `dist/AFTERGLOW FM/AFTERGLOW FM.exe` explicitly to `{app}` and copies `dist/AFTERGLOW FM/_internal/` recursively to `{app}/_internal`. The GitHub Actions workflow verifies both `AFTERGLOW FM.exe` and `_internal/python311.dll` exist before compiling the installer. This prevents publishing an installer containing the runtime folder but missing the launcher.

## Important notes

- The application bundle is not code-signed. Windows SmartScreen may show an "unknown publisher" or reputation warning on first download. Do not bypass warnings for files that did not come from your own GitHub Release.
- The installer is not a Microsoft Store package.
- Build output should be tested on a clean Windows user account before distributing widely.
- Review third-party license notices for PySide6, PyAV/FFmpeg, NumPy, SciPy, Mutagen, PyInstaller and Inno Setup before public redistribution.
