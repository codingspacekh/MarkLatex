"""Tells the computer about the fonts that come with the app (assets/fonts), so that
the preview can use them by name, like "Kantumruy Pro" for notes in Khmer.

tkinter can only use fonts the computer knows. Installing them for good would change
the user's computer, so each one is added for this app only, while it runs. Each
system has its own way (called with ctypes, which calls a system library from Python):
- macOS: CoreText's CTFontManagerRegisterFontsForURL
- Windows: AddFontResourceExW, with FR_PRIVATE
- Linux: fontconfig's FcConfigAppFontAddFile
If it doesn't work, the preview just uses the system's own fonts.
"""
import ctypes
import ctypes.util
import sys
from pathlib import Path

FONT_FOLDER = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FILES = ["KantumruyPro-Regular.ttf", "KantumruyPro-Bold.ttf",
         "KantumruyPro-Italic.ttf", "KantumruyPro-BoldItalic.ttf"]
PROCESS_ONLY = 1                     # macOS: kCTFontManagerScopeProcess
PRIVATE = 0x10                       # Windows: FR_PRIVATE

_added: bool | None = None           # None: not tried yet


def add_app_fonts() -> bool:
    """Add our fonts for this app (once). True if they can be used. Call it before
    the first window is made: tkinter looks at the fonts when it starts."""
    global _added
    if _added is None:
        try:
            paths = [FONT_FOLDER / name for name in FILES if (FONT_FOLDER / name).is_file()]
            _added = bool(paths) and all(add_font(path) for path in paths)
        except (OSError, AttributeError, TypeError):
            _added = False
    return _added


def add_font(path: Path) -> bool:
    if sys.platform == "darwin":
        return add_on_macos(path)
    if sys.platform == "win32":
        return ctypes.windll.gdi32.AddFontResourceExW(str(path), PRIVATE, None) > 0   # type: ignore[attr-defined]
    return add_with_fontconfig(path)


def add_on_macos(path: Path) -> bool:
    core = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation") or "")
    text = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreText") or "")
    core.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
    core.CFURLCreateFromFileSystemRepresentation.argtypes = [ctypes.c_void_p, ctypes.c_char_p,
                                                             ctypes.c_long, ctypes.c_bool]
    core.CFRelease.argtypes = [ctypes.c_void_p]
    text.CTFontManagerRegisterFontsForURL.restype = ctypes.c_bool
    text.CTFontManagerRegisterFontsForURL.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    name = str(path).encode("utf-8")
    url = core.CFURLCreateFromFileSystemRepresentation(None, name, len(name), False)
    if not url:
        return False
    try:
        return bool(text.CTFontManagerRegisterFontsForURL(url, PROCESS_ONLY, None))
    finally:
        core.CFRelease(url)


def add_with_fontconfig(path: Path) -> bool:
    library = ctypes.util.find_library("fontconfig")
    if library is None:
        return False
    fontconfig = ctypes.cdll.LoadLibrary(library)
    fontconfig.FcConfigAppFontAddFile.restype = ctypes.c_int
    fontconfig.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    return bool(fontconfig.FcConfigAppFontAddFile(None, str(path).encode("utf-8")))
