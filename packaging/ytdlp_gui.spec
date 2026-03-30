# -*- mode: python ; coding: utf-8 -*-
# PyInstaller's SPECPATH is the *directory* containing this spec file.
# Run from repo root: pyinstaller packaging/ytdlp_gui.spec

import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
SRC = ROOT / "src"

block_cipher = None

a = Analysis(
    [str(SRC / "ytdlp_gui" / "__main__.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[],
    hiddenimports=["yt_dlp", "PySide6", "shiboken6"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ytdlp-gui",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    name="ytdlp-gui",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="ytdlp-gui.app",
        bundle_identifier="io.github.ytdlp-gui",
        version="0.1.0",
        info_plist={
            "NSPrincipalClass": "NSApplication",
            "NSHighResolutionCapable": True,
        },
    )
