from markdown_notes.models.settings import clamp_font_size


class SettingsPresenter:
    """The Settings window. Every change is used straight away and saved."""

    def __init__(self, settings, window):
        self.settings = settings
        self.window = window

    def start(self):
        """Use the saved settings when the app opens."""
        self.window.apply_appearance(self.settings.appearance)
        self.window.apply_font_size(self.settings.font_size)
        self.window.apply_preview_font(self.settings.preview_font)
        self.window.apply_editor_helpers(self.settings.line_numbers, self.settings.suggestions)

    def show(self):
        self.window.show_settings(self.settings, self)

    def appearance_changed(self, mode):
        self.settings.appearance = mode
        self.settings.save()
        self.window.apply_appearance(mode)

    def font_size_changed(self, size):
        size = clamp_font_size(size)
        if size == self.settings.font_size:
            return                           # the slider sends lots of the same number
        self.settings.font_size = size
        self.settings.save()
        self.window.apply_font_size(size)

    def preview_font_changed(self, family):
        """family is a font's name, or "" for the system's font."""
        self.settings.preview_font = family
        self.settings.save()
        self.window.apply_preview_font(family)

    def line_numbers_changed(self, on):
        self.settings.line_numbers = bool(on)
        self.settings.save()
        self.window.apply_editor_helpers(self.settings.line_numbers, self.settings.suggestions)

    def suggestions_changed(self, on):
        self.settings.suggestions = bool(on)
        self.settings.save()
        self.window.apply_editor_helpers(self.settings.line_numbers, self.settings.suggestions)

    def autosave_changed(self, on):
        self.settings.autosave = bool(on)
        self.settings.save()
