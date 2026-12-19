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
