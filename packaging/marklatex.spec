# PyInstaller's recipe for the installed MarkLatex: one folder (Windows) or MarkLatex.app
# (macOS) with Python, the app and everything it needs. tools/build_installer.py runs it:
#     pyinstaller packaging/marklatex.spec
# It reads (from tools/build_installer.py):
#   MARKLATEX_EXTRA   a folder whose files go into marklatex/assets (the licences list, LICENSE.txt)
# (The Mac app is signed after, by tools/build_installer.py: PyInstaller would sign it
# with the "hardened runtime", and then macOS refuses Python's own library, signed apart.)
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT / "src"))
from marklatex import __version__  # noqa: E402

extra = Path(os.environ["MARKLATEX_EXTRA"])
datas = (
    collect_data_files("marklatex", excludes=["**/__pycache__/*"])   # fonts, cheat sheets, samples ...
    + collect_data_files("customtkinter")                            # its themes
    + [(str(path), "marklatex/assets") for path in extra.iterdir()]
    + copy_metadata("fpdf2")                                          # fpdf2 reads its own version
)

analysis = Analysis(
    [str(ROOT / "packaging" / "launch.py")],
    pathex=[str(ROOT / "src")],
    datas=datas,
    hiddenimports=["marklatex.exporters.html_exporter", "marklatex.exporters.pdf.exporter",
                   "marklatex.exporters.markdown_exporter", "marklatex.exporters.latex_exporter",
                   "marklatex.self_check",
                   "matplotlib.backends.backend_svg",       # savefig(format=...): loaded by name
                   "matplotlib.backends.backend_pdf"],
    # Never used: matplotlib only draws pictures (Agg), not windows of its own.
    excludes=["matplotlib.backends.backend_qtagg", "matplotlib.backends.backend_qt5agg",
              "PyQt5", "PyQt6", "PySide2", "PySide6", "IPython", "pytest"],
    noarchive=False,
)
program = PYZ(analysis.pure)
mac = sys.platform == "darwin"
exe = EXE(
    program,
    analysis.scripts,
    exclude_binaries=True,
    name="MarkLatex",
    console=False,                        # a window app: no black terminal on Windows
    icon=str(ROOT / ("packaging/icon.icns" if mac else "src/marklatex/assets/icon.ico")),
    version=os.environ.get("MARKLATEX_VERSION_FILE") or None,   # Windows: Properties ▸ Details
)
folder = COLLECT(exe, analysis.binaries, analysis.datas, name="MarkLatex")

if mac:
    app = BUNDLE(
        folder,
        name="MarkLatex.app",
        icon=str(ROOT / "packaging" / "icon.icns"),
        bundle_identifier="dev.codingspacekh.marklatex",
        version=__version__,
        info_plist={
            "CFBundleName": "MarkLatex",                   # the menu bar's name
            "CFBundleDisplayName": "MarkLatex",
            "CFBundleShortVersionString": __version__,
            "CFBundleVersion": __version__,
            "NSHumanReadableCopyright": "© 2026 CodingSpaceKH. Free software under the GNU GPL v3.",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
            "NSRequiresAquaSystemAppearance": False,       # dark mode
            "CFBundleDocumentTypes": [{                    # Open With ▸ MarkLatex for .md files
                "CFBundleTypeName": "Markdown document",
                "CFBundleTypeRole": "Editor",
                "LSHandlerRank": "Alternate",
                "LSItemContentTypes": ["net.daringfireball.markdown", "public.plain-text"],
                "CFBundleTypeExtensions": ["md", "markdown"],
            }],
        },
    )
