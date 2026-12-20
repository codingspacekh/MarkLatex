"""The app icon: on the window, the dialogs, the Dock (macOS) and the taskbar (Windows).
The pictures are drawn by tools/make_icon.py."""
import sys
import tkinter

from marklatex.assets import ASSETS

ICON_PNG = ASSETS / "icon.png"            # macOS and Linux
ICON_ICO = ASSETS / "icon.ico"            # Windows: one file with every size it needs


def set_app_icon(window):
    """Give the main window the icon. On macOS and Linux every dialog opened later
    gets it too; on Windows each dialog calls set_dialog_icon()."""
    if sys.platform == "win32":
        try:
            # Without its own id, Windows shows Python's icon in the taskbar, not ours.
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CodingSpaceKH.MarkLatex")
        except (AttributeError, OSError):
            pass
        window.iconbitmap(str(ICON_ICO))
    else:
        picture = tkinter.PhotoImage(master=window, file=str(ICON_PNG))
        window.iconphoto(True, picture)    # True: for the windows opened later as well
        window.icon_picture = picture      # keep a reference: tkinter forgets unused pictures


def set_dialog_icon(dialog):
    """What every dialog gets from the main window. On Windows its icon: CustomTkinter
    puts its own on every new window, unless iconbitmap() was called first. On a Mac
    its menu bar: there each window has its own, and one without shows Tk's plain
    File, Edit, Window, Help while it is in front."""
    if sys.platform == "win32":
        dialog.iconbitmap(str(ICON_ICO))
    elif sys.platform == "darwin":
        menu_bar = getattr(dialog.nametowidget("."), "menu_bar", None)
        if menu_bar is not None:
            tkinter.Toplevel.configure(dialog, menu=menu_bar)
