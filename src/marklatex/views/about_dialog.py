"""Help ▸ About MarkLatex, Help ▸ Check for Updates…, and a window that shows a long
text (a licence, or what is new)."""
import tkinter
import webbrowser

import customtkinter as ctk
from PIL import Image

from marklatex import about
from marklatex.views.icon import ICON_PNG, set_dialog_icon
from marklatex.views.theme import ACCENT_TEXT, HOVER, LINE, MUTED, TEXT, brand_font, ui_font

LINK = ACCENT_TEXT
SECOND = {"fg_color": "transparent", "hover_color": HOVER, "text_color": TEXT, "border_width": 1,
          "border_color": LINE}        # a button beside the main one: only its frame


def small_window(parent, title):
    """A dialog, hidden until center_on_screen() shows it, so it doesn't jump there."""
    window = ctk.CTkToplevel(parent)
    window.withdraw()
    window.title(title)
    window.resizable(False, False)
    window.transient(parent)
    set_dialog_icon(window)
    window.bind("<Escape>", lambda event: window.destroy())
    return window


def center_on_screen(window):
    """Put the window in the middle of the screen, and show it. (Tk's own geometry,
    not CustomTkinter's: that one would scale the place as well as the size.)"""
    window.update_idletasks()
    width, height = window.winfo_reqwidth(), window.winfo_reqheight()
    x = max(0, (window.winfo_screenwidth() - width) // 2)
    y = max(0, (window.winfo_screenheight() - height) // 2)
    tkinter.Wm.wm_geometry(window, f"+{x}+{y}")
    window.deiconify()
    window.lift()
    window.focus_force()
    return x, y


def link(parent, text, url):
    label = ctk.CTkLabel(parent, text=text, text_color=LINK, cursor="hand2")
    label.bind("<Button-1>", lambda event: webbrowser.open(url))
    return label


class TextWindow(ctk.CTkToplevel):
    """A long text to read: a licence, or what is new."""

    def __init__(self, parent, title, text):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.geometry("720x560")
        self.transient(parent)
        set_dialog_icon(self)
        box = ctk.CTkTextbox(self, wrap="word", font=ui_font(14))
        box.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        box.insert("1.0", text)
        box.configure(state="disabled")
        ctk.CTkButton(self, text="Close", width=90, command=self.destroy
                      ).pack(anchor="e", padx=12, pady=(0, 12))
        self.bind("<Escape>", lambda event: self.destroy())
        center_on_screen(self)


class AboutDialog:
    """Help ▸ About MarkLatex, in the middle of the screen."""

    def __init__(self, parent):
        self.window = window = small_window(parent, f"About {about.APP_NAME}")
        frame = ctk.CTkFrame(window, fg_color="transparent")
        frame.pack(padx=36, pady=28)
        picture = Image.open(ICON_PNG)
        self.icon = ctk.CTkImage(picture, picture, size=(96, 96))
        ctk.CTkLabel(frame, text="", image=self.icon).pack()
        ctk.CTkLabel(frame, text=about.APP_NAME, font=brand_font(26)).pack(pady=(10, 0))
        ctk.CTkLabel(frame, text=f"Version {about.VERSION}", text_color=MUTED, font=ui_font(13)).pack()
        ctk.CTkLabel(frame, text=about.SUMMARY, wraplength=370, justify="center",
                     font=ui_font(15)).pack(pady=(14, 14))
        ctk.CTkLabel(frame, text=about.COPYRIGHT, font=ui_font(13)).pack()
        ctk.CTkLabel(frame, text=about.LICENCE, font=ui_font(13, "bold")).pack()
        ctk.CTkLabel(frame, text=about.LICENCE_MORE, wraplength=370, justify="center",
                     text_color=MUTED, font=ui_font(12)).pack(pady=(2, 10))
        link(frame, about.SITE, about.WEBSITE).pack()
        link(frame, "Source code on GitHub", about.SOURCE).pack()
        buttons = ctk.CTkFrame(frame, fg_color="transparent")
        buttons.pack(pady=(18, 0))
        ctk.CTkButton(buttons, text="Licence", width=100, **SECOND,
                      command=lambda: TextWindow(parent, "GNU General Public License v3", about.gpl_text())
                      ).pack(side="left", padx=4)
        ctk.CTkButton(buttons, text="Other licences", width=124, **SECOND,
                      command=lambda: TextWindow(parent, "Licences of what MarkLatex includes",
                                                 about.third_party_licences())).pack(side="left", padx=4)
        ctk.CTkButton(buttons, text="OK", width=90, command=window.destroy).pack(side="left", padx=4)
        center_on_screen(window)


class UpdateDialog:
    """Help ▸ Check for Updates…: this version, what the look found, and "Download
    updates by itself"."""

    def __init__(self, parent, current, by_itself, presenter):
        self.presenter = presenter
        self.window = small_window(parent, "Check for Updates")
        frame = ctk.CTkFrame(self.window, fg_color="transparent")
        frame.pack(padx=28, pady=22, fill="both")
        ctk.CTkLabel(frame, text=f"{about.APP_NAME} {current}", font=brand_font(18),
                     anchor="w").pack(fill="x")
        self.words = ctk.CTkLabel(frame, text="", wraplength=380, justify="left", anchor="w")
        self.words.pack(fill="x", pady=(8, 8))
        self.by_itself = ctk.BooleanVar(value=by_itself)
        self.box = ctk.CTkCheckBox(frame, text="Download updates by itself", variable=self.by_itself,
                                   command=lambda: presenter.set_by_itself(self.by_itself.get()))
        self.box.pack(anchor="w")
        ctk.CTkLabel(frame, text="Only the newest version's number is asked for: nothing about you "
                     "or your notes is sent.", wraplength=380, justify="left", anchor="w",
                     text_color=MUTED, font=ui_font(12)).pack(fill="x", pady=(8, 0))
        self.buttons = ctk.CTkFrame(frame, fg_color="transparent")
        self.buttons.pack(fill="x", pady=(14, 0))
        self.placed = False                    # put in the middle of the screen at the first show()

    def alive(self):
        return self.window.winfo_exists()

    def show(self, state):
        self.words.configure(text=state.dialog_text())
        if state.status == "off":
            self.box.configure(state="disabled")
        for button in self.buttons.winfo_children():
            button.destroy()
        actions = update_actions(state, self.presenter)
        actions.append(("Close", self.window.destroy))
        for label, command in reversed(actions):
            look = SECOND if label == "Close" else {}
            ctk.CTkButton(self.buttons, text=label, width=100, command=command, **look
                          ).pack(side="right", padx=(6, 0))
        if not self.placed:                    # (its words are in now: its size is known)
            self.placed = True
            center_on_screen(self.window)


def update_actions(state, presenter):
    """The buttons for a state: [(label, command)]."""
    return {
        "available": [("What's new", presenter.whats_new), ("Download", presenter.download)],
        "ready": [("What's new", presenter.whats_new), ("Restart and update", presenter.restart),
                  ("Later", presenter.later)],
        "manual": [("Show it", presenter.show_download)],
        "updated": [("What's new", presenter.whats_new), ("OK", presenter.later)],
        "error": [("Try again", presenter.download)] if state.version else [],
    }.get(state.status, [])
