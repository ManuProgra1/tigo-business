# -*- mode: python ; coding: utf-8 -*-
"""Receta PyInstaller de un solo archivo (portable) para TIGO BUSINESS."""

from pathlib import Path

block_cipher = None
root = Path(SPECPATH)

a = Analysis(
    ["main.py"],
    pathex=[str(root)],
    binaries=[],
    datas=[("tigo/resources", "tigo/resources")],
    hiddenimports=["PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineCore", "PySide6.QtPrintSupport"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtDataVisualization"],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="TigoBusinessPortable",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    icon=str(root / "assets" / "tigo_business.ico"),
)
