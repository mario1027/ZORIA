# -*- mode: python ; coding: utf-8 -*-
"""ZORIA.Server.exe: servidor con Python incluido. Lo ejecuta build.ps1."""
import os

from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
# Dash y dash-spa cargan módulos y archivos de componentes de forma dinámica
for package in (
    "zoria", "dash", "dash_spa", "dash_bootstrap_components", "dash_svg",
    "dash_redux", "dash_prefix", "dash_holoniq_components",
):
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["server_entry.py"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + ["serial.tools.list_ports_windows"],
    excludes=["pytest", "matplotlib", "tkinter", "IPython", "jupyter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="ZORIA.Server",
    console=False,
    upx=False,
    icon=os.path.join(SPECPATH, "assets", "icon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="ZORIA.Server", upx=False)
