"""Help ▸ About MarkLatex, Help ▸ Check for Updates…, and a window that shows a long
text (a licence, or what is new)."""
import webbrowser

import customtkinter as ctk
from PIL import Image

from marklatex import about
from marklatex.views.icon import ICON_PNG, set_dialog_icon
from marklatex.views.theme import ACCENT, MUTED

LINK = ("#1f6fb5", "#6cb4ee")


def small_window(parent, title):
    window = ctk.CTkToplevel(parent)
    window.title(title)
    window.resizable(False, False)
    window.transient(parent)
    set_dialog_icon(window)
    window.bind("<Escape>", lambda event: window.destroy())
    window.after(50, window.lift)
    return window


def link(parent, text, url):
    label = ctk.CTkLabel(parent, text=text, text_color=LINK, cursor="hand2")
    label.bind("<Button-1>", lambda event: webbrowser.open(url))
    return label


class TextWindow(ctk.CTkToplevel):
    """A long text to read: a licence, or what is new."""

    def __init__(self, parent, title, text):
        super().__init__(parent)
        self.title(title)
        self.geometry("720x560")
        self.transient(parent)
        set_dialog_icon(self)
        box = ctk.CTkTextbox(self, wrap="word", font=ctk.CTkFont(size=13))
        box.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        box.insert("1.0", text)
        box.configure(state="disabled")
        ctk.CTkButton(self, text="Close", width=90, command=self.destroy
                      ).pack(anchor="e", padx=12, pady=(0, 12))
        self.bind("<Escape>", lambda event: self.destroy())
        self.after(50, self.lift)


class AboutDialog:
    def __init__(self, parent):
        window = small_window(parent, f"About {about.APP_NAME}")
        frame = ctk.CTkFrame(window, fg_color="transparent")
        frame.pack(padx=32, pady=24)
        picture = Image.open(ICON_PNG)
        self.icon = ctk.CTkImage(picture, picture, size=(88, 88))
        ctk.CTkLabel(frame, text="", image=self.icon).pack()
        ctk.CTkLabel(frame, text=about.APP_NAME, font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(8, 0))
        ctk.CTkLabel(frame, text=f"Version {about.VERSION}", text_color=MUTED).pack()
        ctk.CTkLabel(frame, text=about.SUMMARY, wraplength=360, justify="center").pack(pady=(12, 12))
        ctk.CTkLabel(frame, text=about.COPYRIGHT).pack()
        ctk.CTkLabel(frame, text=about.LICENCE, font=ctk.CTkFont(weight="bold")).pack()
        ctk.CTkLabel(frame, text=about.LICENCE_MORE, wraplength=360, justify="center",
                     text_color=MUTED, font=ctk.CTkFont(size=12)).pack(pady=(2, 8))
        link(frame, about.SITE, about.WEBSITE).pack()
        link(frame, "Source code on GitHub", about.SOURCE).pack()
        buttons = ctk.CTkFrame(frame, fg_color="transparent")
        buttons.pack(pady=(16, 0))
        ctk.CTkButton(buttons, text="Licence", width=110, fg_color="gray40",
                      command=lambda: TextWindow(parent, "GNU General Public License v3", about.gpl_text())
                      ).pack(side="left", padx=4)
        ctk.CTkButton(buttons, text="Other licences", width=130, fg_color="gray40",
                      command=lambda: TextWindow(parent, "Licences of what MarkLatex includes",
                                                 about.third_party_licences())).pack(side="left", padx=4)
        ctk.CTkButton(buttons, text="OK", width=90, command=window.destroy).pack(side="left", padx=4)


class UpdateDialog:
    """Help ▸ Check for Updates…: this version, what the look found, and "Download
    updates by itself"."""

    def __init__(self, parent, current, by_itself, presenter):
        self.presenter = presenter
        self.window = small_window(parent, "Check for Updates")
        frame = ctk.CTkFrame(self.window, fg_color="transparent")
        frame.pack(padx=28, pady=22, fill="both")
        ctk.CTkLabel(frame, text=f"{about.APP_NAME} {current}", font=ctk.CTkFont(size=18, weight="bold"),
                     anchor="w").pack(fill="x")
        self.words = ctk.CTkLabel(frame, text="", wraplength=380, justify="left", anchor="w")
        self.words.pack(fill="x", pady=(8, 8))
        self.by_itself = ctk.BooleanVar(value=by_itself)
        self.box = ctk.CTkCheckBox(frame, text="Download updates by itself", variable=self.by_itself,
                                   command=lambda: presenter.set_by_itself(self.by_itself.get()))
        self.box.pack(anchor="w")
        ctk.CTkLabel(frame, text="Only the newest version's number is asked for: nothing about you "
                     "or your notes is sent.", wraplength=380, justify="left", anchor="w",
                     text_color=MUTED, font=ctk.CTkFont(size=12)).pack(fill="x", pady=(8, 0))
        self.buttons = ctk.CTkFrame(frame, fg_color="transparent")
        self.buttons.pack(fill="x", pady=(14, 0))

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
            ctk.CTkButton(self.buttons, text=label, width=100, command=command,
                          fg_color=ACCENT if label != "Close" else "gray40").pack(side="right", padx=(6, 0))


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
