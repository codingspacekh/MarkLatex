"""A small label under a button while the mouse rests on it: what an icon-only button
does, and its shortcut."""
import tkinter as tk

from marklatex.views.theme import FONTS

DELAY = 450                         # ms the mouse rests on the button before it shows
BACK, WORDS = "#2b2a38", "#f4f4f8"  # dark, in light and dark mode alike (like the system's)


class Tooltip:
    def __init__(self, widget, text):
        self.widget, self.text = widget, text
        self.job = None
        self.window = None
        widget.bind("<Enter>", self.wait, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")

    def wait(self, event=None):
        self.cancel()
        self.job = self.widget.after(DELAY, self.show)

    def cancel(self):
        if self.job is not None:
            self.widget.after_cancel(self.job)
            self.job = None

    def show(self):
        self.job = None
        if not self.text or self.window is not None or not self.widget.winfo_ismapped():
            return
        window = self.window = tk.Toplevel(self.widget)
        try:                                       # a Mac: a help window, that takes no focus
            window.tk.call("::tk::unsupported::MacWindowStyle", "style", window._w, "help", "noActivates")
        except tk.TclError:
            window.wm_overrideredirect(True)
        window.configure(background=BACK)
        tk.Label(window, text=self.text, background=BACK, foreground=WORDS, padx=8, pady=4,
                 font=(FONTS["ui"] or "TkDefaultFont", 12)).pack()
        window.update_idletasks()
        width, height = window.winfo_reqwidth(), window.winfo_reqheight()
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2 - width // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        x = max(4, min(x, self.widget.winfo_screenwidth() - width - 4))      # on the screen
        if y + height > self.widget.winfo_screenheight():
            y = self.widget.winfo_rooty() - height - 6                         # above, then
        window.wm_geometry(f"+{x}+{y}")

    def hide(self, event=None):
        self.cancel()
        if self.window is not None:
            self.window.destroy()
            self.window = None


def tip(widget, text):
    """Give the widget a tooltip; keep it on the widget, so it lives as long."""
    widget.tooltip = Tooltip(widget, text)
    return widget
