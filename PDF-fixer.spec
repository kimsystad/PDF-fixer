# PyInstaller-oppskrift for PDF-fixer.
# Bygg:  pyinstaller PDF-fixer.spec
#   macOS   -> dist/PDF-fixer.app
#   Windows -> dist/PDF-fixer.exe (éi fil)
import os
import sys

APP_NAME = "PDF-fixer"
VERSION = os.environ.get("APP_VERSION", "1.0.0")  # set av byggjeprosessen frå git-taggen

a = Analysis(
    ["pdf_fixer_gui.py"],
    excludes=["tkinter", "PyPDF2", "numpy"],
    noarchive=False,
)
# Qt-delar programmet ikkje brukar – gjer appa litt mindre
UNUSED_QT = ("QtQml", "QtQuick", "QtVirtualKeyboard", "QtPdf", "platforminputcontexts",
             "qtvirtualkeyboard", "Qt6Qml", "Qt6Quick", "Qt6Pdf", "Qt6VirtualKeyboard")


def _keep(entry):
    return not any(u in entry[0] or u in entry[1] for u in UNUSED_QT)


a.binaries = [b for b in a.binaries if _keep(b)]
a.datas = [d for d in a.datas if _keep(d)]
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(
        pyz, a.scripts, [],
        exclude_binaries=True,
        name=APP_NAME,
        console=False,
        upx=False,
    )
    coll = COLLECT(exe, a.binaries, a.datas, name=APP_NAME, upx=False)
    app = BUNDLE(
        coll,
        name=f"{APP_NAME}.app",
        bundle_identifier="io.github.kimsystad.pdf-fixer",
        version=VERSION,
        info_plist={
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
        },
    )
else:
    exe = EXE(
        pyz, a.scripts, a.binaries, a.datas, [],
        name=APP_NAME,
        console=False,
        upx=False,
    )
