"""Fewer repaints: changing light/dark mode quickly, and quiet scrollbars.
Only tkinter here, so it can be tested without a window."""
import tkinter
from contextlib import contextmanager


@contextmanager
def one_repaint(window):
    """Inside this, the window is repainted once at the end instead of again and again.

    After it redraws a widget for light or dark mode, CustomTkinter asks tkinter to
    repaint the whole window straight away (update_idletasks). With 60 widgets that is
    60 repaints, about a second. Here those requests are skipped, and one repaint at
    the end shows the same result about 20 times faster.
    """
    repaint = tkinter.Misc.update_idletasks
    tkinter.Misc.update_idletasks = lambda widget: None
    try:
        yield
    finally:
        tkinter.Misc.update_idletasks = repaint        # always put it back
        window.update_idletasks()


def quiet_scrollbar(scrollbar):
    """A CTkScrollbar asks tkinter to repaint the whole window straight away
    (update_idletasks) every time it moves. Text moves its scrollbar on almost every
    key, and laying out a long note again takes long. Without that, the scrollbar
    is painted with everything else when tkinter is next idle: a moment later."""
    scrollbar._canvas.update_idletasks = lambda: None
    return scrollbar


def draw_again(text):
    """Make a Text that was just scrolled draw its lines again, not copy them.

    When a Text scrolls, Tk copies the pixels it has to their new place and draws only
    the new lines. On a Mac that copy goes through a picture of the whole window, and
    takes longer (30 ms on a big window) than drawing every line it shows. Told that all
    of it needs drawing (an <Expose> event), Tk has nothing left to copy."""
    if text.tk.call("tk", "windowingsystem") == "aqua" and text.winfo_ismapped():
        text.event_generate("<Expose>", x=0, y=0, width=text.winfo_width(), height=text.winfo_height())
