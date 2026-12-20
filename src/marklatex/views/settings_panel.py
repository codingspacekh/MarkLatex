from tkinter import font as tkfont

import customtkinter as ctk

from marklatex.models.settings import APPEARANCES, MAX_FONT_SIZE, MIN_FONT_SIZE
from marklatex.views.dropdown import Dropdown
from marklatex.views.theme import MUTED, PREVIEW_FONTS, QUIET, SIDEBAR, SYSTEM_FONT

SWITCHES = [("autosave", "Save by itself while I type", ""),     # (setting, its words, a hint)
            ("line_numbers", "Line numbers", ""),
            ("suggestions", "Suggest while I type", "Ctrl+Space shows them any time")]
WIDTH = 290


class SettingsPanel(ctk.CTkFrame):
    """Settings on the right side of the window: appearance, text size, the
    preview's font and the switches. Changes happen as soon as you click, so you
    can watch the editor and the preview change beside it.

    The panel is made once and then only shown or hidden. show_values() puts the
    saved settings into the controls each time it opens."""

    def __init__(self, parent, presenter):
        super().__init__(parent, width=WIDTH, corner_radius=0, fg_color=SIDEBAR)
        self.pack_propagate(False)                 # keep width=WIDTH, whatever is inside
        self.presenter = presenter

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(16, 6))
        ctk.CTkLabel(top, text="Settings", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="✕", width=28, height=28, **{**QUIET, "anchor": "center"},
                      command=presenter.hide).pack(side="right")

        self.heading("Appearance", first=True)
        self.mode = ctk.CTkSegmentedButton(self, values=list(APPEARANCES),
                                           command=lambda mode: presenter.change("appearance", mode))
        self.mode.pack(fill="x", padx=16)

        self.size_label = self.heading("")
        self.size = ctk.CTkSlider(self, from_=MIN_FONT_SIZE, to=MAX_FONT_SIZE,
                                  number_of_steps=MAX_FONT_SIZE - MIN_FONT_SIZE, command=self.size_moved)
        self.size.pack(fill="x", padx=16)

        self.heading("Preview font")
        installed = set(tkfont.families(self))
        self.fonts = [SYSTEM_FONT] + [family for family in PREVIEW_FONTS if family in installed]
        self.family = Dropdown(self, values=self.fonts, command=self.font_chosen)
        self.family.pack(fill="x", padx=16)

        self.switches = {}
        for number, (name, words, hint) in enumerate(SWITCHES):
            switch = ctk.CTkSwitch(self, text=words)
            switch.configure(command=lambda name=name, switch=switch: presenter.change(name, switch.get()))
            switch.pack(anchor="w", padx=16, pady=(20 if number == 0 else 6, 6))
            self.switches[name] = switch
            if hint:                               # a quiet line under it, in line with its words
                ctk.CTkLabel(self, text=hint, anchor="w", text_color=MUTED, height=16,
                             font=ctk.CTkFont(size=12)).pack(fill="x", padx=(58, 16))

    def heading(self, text, first=False):
        label = ctk.CTkLabel(self, text=text, anchor="w")
        label.pack(fill="x", padx=16, pady=(6 if first else 16, 4))
        return label

    def size_moved(self, value):
        self.size_label.configure(text=f"Text size: {int(value)}")
        self.presenter.change("font_size", value)

    def font_chosen(self, choice):
        self.presenter.change("preview_font", "" if choice == SYSTEM_FONT else choice)

    def show_values(self, settings):
        """Put the settings into the controls (without telling the presenter)."""
        self.mode.set(settings.appearance)
        self.size.set(settings.font_size)
        self.size_label.configure(text=f"Text size: {settings.font_size}")
        self.family.set(settings.preview_font if settings.preview_font in self.fonts else SYSTEM_FONT)
        for name, switch in self.switches.items():
            if getattr(settings, name):
                switch.select()
            else:
                switch.deselect()
