from tkinter import font as tkfont

import customtkinter as ctk

from markdown_notes.models.settings import APPEARANCES, MAX_FONT_SIZE, MIN_FONT_SIZE
from markdown_notes.views.icon import set_dialog_icon
from markdown_notes.views.theme import DROPDOWN, PREVIEW_FONTS, SYSTEM_FONT


class SettingsDialog(ctk.CTkToplevel):
    """Appearance, text size, the preview's font and autosave.
    Changes happen as soon as you click."""

    def __init__(self, parent, settings, presenter):
        super().__init__(parent)
        self.title("Settings")
        self.resizable(False, False)
        self.transient(parent)
        set_dialog_icon(self)

        ctk.CTkLabel(self, text="Appearance", anchor="w").pack(fill="x", padx=20, pady=(18, 4))
        mode = ctk.CTkSegmentedButton(self, values=list(APPEARANCES),
                                      command=presenter.appearance_changed)
        mode.set(settings.appearance)
        mode.pack(fill="x", padx=20)

        self.size_label = ctk.CTkLabel(self, anchor="w")
        self.size_label.pack(fill="x", padx=20, pady=(16, 4))
        def size_moved(value):
            self.size_label.configure(text=f"Text size: {int(value)}")
            presenter.font_size_changed(value)
        size = ctk.CTkSlider(self, from_=MIN_FONT_SIZE, to=MAX_FONT_SIZE,
                             number_of_steps=MAX_FONT_SIZE - MIN_FONT_SIZE, command=size_moved)
        size.set(settings.font_size)
        size.pack(fill="x", padx=20)
        self.size_label.configure(text=f"Text size: {settings.font_size}")

        ctk.CTkLabel(self, text="Preview font", anchor="w").pack(fill="x", padx=20, pady=(16, 4))
        installed = set(tkfont.families(self))
        choices = [SYSTEM_FONT] + [family for family in PREVIEW_FONTS if family in installed]
        current = settings.preview_font if settings.preview_font in choices else SYSTEM_FONT
        def font_chosen(choice):
            presenter.preview_font_changed("" if choice == SYSTEM_FONT else choice)
        family = ctk.CTkOptionMenu(self, values=choices, command=font_chosen, **DROPDOWN)
        family.set(current)
        family.pack(fill="x", padx=20)

        autosave = ctk.CTkSwitch(self, text="Save by itself while I type",
                                 command=lambda: presenter.autosave_changed(autosave.get()))
        if settings.autosave:
            autosave.select()
        autosave.pack(anchor="w", padx=20, pady=(16, 6))

        numbers = ctk.CTkSwitch(self, text="Line numbers",
                                command=lambda: presenter.line_numbers_changed(numbers.get()))
        if settings.line_numbers:
            numbers.select()
        numbers.pack(anchor="w", padx=20, pady=6)

        hints = ctk.CTkSwitch(self, text="Suggest while I type  (Ctrl+Space: any time)",
                              command=lambda: presenter.suggestions_changed(hints.get()))
        if settings.suggestions:
            hints.select()
        hints.pack(anchor="w", padx=20, pady=(6, 16))

        ctk.CTkButton(self, text="Close", width=90, command=self.destroy).pack(pady=(0, 18))
        self.bind("<Escape>", lambda event: self.destroy())
