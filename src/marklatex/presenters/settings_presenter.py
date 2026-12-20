from marklatex.models.settings import clamp_font_size


def editor_helpers(window, settings):
    window.apply_editor_helpers(settings.line_numbers, settings.suggestions)


class SettingsPresenter:
    """The settings panel. Every change is used straight away and saved.

    Each setting has a rule (RULES): how to clean up a value the panel sends
    (a slider gives 19.6, a switch gives 0 or 1), and how the window uses it.
    A new setting is one more line there, not one more method.
    """

    RULES = {                          # setting -> (clean it up, use it)
        "appearance": (str, lambda window, settings: window.apply_appearance(settings.appearance)),
        "font_size": (clamp_font_size, lambda window, settings: window.apply_font_size(settings.font_size)),
        "preview_font": (str, lambda window, settings: window.apply_preview_font(settings.preview_font)),
        "line_numbers": (bool, editor_helpers),
        "suggestions": (bool, editor_helpers),
        "autosave": (bool, None),      # the EditorPresenter reads it when it is time to save
    }

    def __init__(self, settings, window):
        self.settings = settings
        self.window = window
        self.shown = False             # is the panel open?

    def start(self):
        """Use the saved settings when the app opens (each way of using them once)."""
        for use in dict.fromkeys(use for _, use in self.RULES.values() if use):
            use(self.window, self.settings)

    def toggle(self):
        """The ⚙ button or Ctrl+, : open the panel, or close it when it is open."""
        if self.shown:
            self.hide()
        else:
            self.show()

    def show(self):
        """Settings… in the menu: open the panel (it stays open if it is)."""
        self.shown = True
        self.window.show_settings(self.settings, self)

    def hide(self):
        """The panel's ✕ button, Escape, or toggle()."""
        self.shown = False
        self.window.hide_settings()

    def change(self, name, value):
        """The panel changed one setting."""
        clean, use = self.RULES[name]
        value = clean(value)
        if value == getattr(self.settings, name):
            return                     # (the slider sends lots of the same number)
        setattr(self.settings, name, value)
        self.settings.save()
        if use:
            use(self.window, self.settings)
