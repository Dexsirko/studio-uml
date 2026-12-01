# PyInstaller spec — builds a self-contained Studio UML (no Python needed on the target machine).
#   pyinstaller --noconfirm packaging/pyinstaller/studio-uml.spec
import os
import sys

ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
IS_WIN = sys.platform == "win32"

a = Analysis(
    [os.path.join(SPECPATH, "launcher.py")],
    pathex=[ROOT],
    datas=[(os.path.join(ROOT, "studio_uml", "fonts"), os.path.join("studio_uml", "fonts"))],
    hiddenimports=["PyQt5.QtSvg", "PyQt5.QtPrintSupport"],
    excludes=["tkinter", "PyQt5.QtWebEngineWidgets", "PyQt5.QtWebEngineCore", "PyQt5.QtQml",
              "PyQt5.QtQuick", "PyQt5.QtMultimedia", "PyQt5.QtBluetooth", "PyQt5.QtSql",
              "PyQt5.QtDesigner", "PyQt5.QtTest", "PyQt5.QtLocation", "PyQt5.QtPositioning",
              "PyQt5.QtSensors", "PyQt5.QtSerialPort", "PyQt5.QtWebSockets", "PyQt5.Qt3DCore"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="StudioUML" if IS_WIN else "studio-uml",
    console=False,
    icon=os.path.join(ROOT, "packaging", "icons", "studio-uml.ico" if IS_WIN else "studio-uml-256.png"),
    version=os.path.join(SPECPATH, "version_info.txt") if IS_WIN and os.path.exists(
        os.path.join(SPECPATH, "version_info.txt")) else None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="StudioUML")
