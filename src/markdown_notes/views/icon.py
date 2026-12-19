"""The app icon: on the window, the dialogs, the Dock (macOS) and the taskbar (Windows).
The pictures are drawn by tools/make_icon.py."""
import sys
import tkinter
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ICON_PNG = ASSETS / "icon.png"            # macOS and Linux
ICON_ICO = ASSETS / "icon.ico"            # Windows: one file with every size it needs


def set_app_icon(window):
    """Give the main window the icon. On macOS and Linux every dialog opened later
    gets it too; on Windows each dialog calls set_dialog_icon()."""
    if sys.platform == "win32":
        try:
            # Without its own id, Windows shows Python's icon in the taskbar, not ours.
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MarkdownNotes")
        except (AttributeError, OSError):
            pass
        window.iconbitmap(str(ICON_ICO))
    else:
        picture = tkinter.PhotoImage(master=window, file=str(ICON_PNG))
        window.iconphoto(True, picture)    # True: for the windows opened later as well
        window.icon_picture = picture      # keep a reference: tkinter forgets unused pictures


def set_dialog_icon(dialog):
    """CustomTkinter puts its own icon on every new window on Windows, unless
    iconbitmap() was called first. Elsewhere the main window's icon is used already."""
    if sys.platform == "win32":
        dialog.iconbitmap(str(ICON_ICO))
