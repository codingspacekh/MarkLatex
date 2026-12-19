import customtkinter as ctk

from markdown_notes.models.settings import APPEARANCES, MAX_FONT_SIZE, MIN_FONT_SIZE
from markdown_notes.views.icon import set_dialog_icon


class SettingsDialog(ctk.CTkToplevel):
    """Appearance, text size and autosave. Changes happen as soon as you click."""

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

        autosave = ctk.CTkSwitch(self, text="Save by itself while I type",
                                 command=lambda: presenter.autosave_changed(autosave.get()))
        if settings.autosave:
            autosave.select()
        autosave.pack(anchor="w", padx=20, pady=16)

        ctk.CTkButton(self, text="Close", width=90, command=self.destroy).pack(pady=(0, 18))
        self.bind("<Escape>", lambda event: self.destroy())
