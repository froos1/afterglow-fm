# -*- mode: python ; coding: utf-8 -*-
# Diagnostic console build of the exact same application entry point.
# This EXE is used only in CI to expose PyInstaller bootloader and import errors.
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = Path(SPECPATH).resolve()
ASSETS = ROOT / "assets"

av_datas, av_binaries, av_hidden = collect_all("av")
datas = list(av_datas)
datas.extend([(str(ASSETS / "los_angeles_night.jpg"), "assets"), (str(ASSETS / "afterglow_logo.png"), "assets"), (str(ASSETS / "afterglow.ico"), "assets")])
binaries = list(av_binaries)

hiddenimports = list(av_hidden)
hiddenimports += collect_submodules("mutagen")
hiddenimports += collect_submodules("unittest")
hiddenimports += [
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "PySide6.QtMultimedia",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AFTERGLOW Diagnostics",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="AFTERGLOW Diagnostics",
)
