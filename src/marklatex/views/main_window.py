import sys
from collections.abc import Callable
from dataclasses import dataclass

import customtkinter as ctk

from marklatex.config import APP_NAME, MIN_SIZE, WINDOW_SIZE
from marklatex.models.settings import clamp_split
from marklatex.views import dialogs
from marklatex.views.about_dialog import AboutDialog, TextWindow, UpdateDialog, update_actions
from marklatex.views.divider import Divider
from marklatex.views.editor import Editor
from marklatex.views.history_dialog import HistoryDialog
from marklatex.views.icon import set_app_icon
from marklatex.views.menu_bar import add_menu_bar
from marklatex.views.preview import Preview
from marklatex.views.repaint import one_repaint
from marklatex.views.scroll_link import ScrollLink
from marklatex.views.settings_panel import SettingsPanel
from marklatex.views.sidebar import Sidebar
from marklatex.views.status_bar import StatusBar
from marklatex.views.tab_bar import TabBar
from marklatex.views.theme import SELECTED, ui_font
from marklatex.views.toolbar import Toolbar
from marklatex.views.welcome import Welcome

MODIFIER = "Command" if sys.platform == "darwin" else "Control"     # ⌘ on a Mac
KEY_NAMES = {"slash": "/", "comma": ",", "backslash": "\\"}
BAR_SHOWN = 3000                 # ms the read-only bar stays, on opening and on a try to type


def key_name(key):
    """How a shortcut is written for people: "Ctrl+B" (or "Cmd+B" on a Mac)."""
    return f"{'Cmd' if MODIFIER == 'Command' else 'Ctrl'}+{KEY_NAMES.get(key, key).upper()}"


@dataclass
class Command:
    """Something the user can do, with a key, a toolbar button, or both."""
    does: str                        # what it does: "Bold" (the tooltip, the shortcuts list)
    run: Callable[[], object]
    key: str = ""                    # Ctrl + this key, like "b" (a Tk key name: "comma")
    button: str = ""                 # its toolbar button's label, like "B"
    side: str = "left"               # where its button goes
    group: str = ""                  # buttons of another group have a thin line between them
    style: str = "quiet"             # "toggle" (Preview: tinted while on), "primary" (accent)
    menu: str = ""                   # not a button: an item in this button's menu (Export ▾)
    icon: str = ""                   # its button's icon (views/icons.py): then only that shows;
                                     # in a menu, the icon beside its words

    def tooltip(self):
        return f"{self.does}  ({key_name(self.key)})" if self.key else self.does


class MainWindow(ctk.CTk):
    """The window: the sidebar on the left, tabs and the editor in the middle,
    and the settings panel on the right when it is open."""

    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_SIZE)
        set_app_icon(self)
        # CustomTkinter repaints the whole window after making each scrollbar and
        # menu. Making them all first and painting once is half a second quicker.
        with one_repaint(self):
            self.grid_columnconfigure(1, weight=1)
            self.grid_rowconfigure(2, weight=1)

            self.sidebar = Sidebar(self)
            self.sidebar.grid(row=0, column=0, rowspan=4, sticky="ns")
            self.tabs = TabBar(self)
            self.tabs.grid(row=0, column=1, sticky="ew")
            self.toolbar = Toolbar(self)
            self.toolbar.grid(row=1, column=1, sticky="ew")

            # the editor and the preview share row 2, side by side, with a bar between them
            # (and above them, for a cheat sheet or a sample, a bar that says it is read-only)
            self.panes = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
            self.panes.grid(row=2, column=1, sticky="nsew")
            self.panes.grid_rowconfigure(1, weight=1)
            self.read_only_bar = ReadOnlyBar(self.panes)
            self.read_only_bar.grid(row=0, column=0, columnspan=3, sticky="ew")
            self.read_only_bar.grid_remove()
            self.editor = Editor(self.panes)
            self.editor.grid(row=1, column=0, sticky="nsew")
            self.divider = Divider(self.panes, self)
            self.divider.grid(row=1, column=1, sticky="ns")
            self.preview = Preview(self.panes)
            self.preview.grid(row=1, column=2, sticky="nsew")
            self.scroll_link = ScrollLink(self.editor, self.preview)   # they scroll together
            self.editor.inner.bind("<KeyPress>", self.read_only_bar.typed, add="+")
            self.welcome = Welcome(self)              # in the panes' place, while no note is open
            self.welcome.grid(row=2, column=1, sticky="nsew")
            self.welcome.grid_remove()
            self.welcome_shown = False
            self.split = 0.5                      # how much of the width the editor gets
            self.preview_visible = True
            self.set_split(self.split)
            self.status = StatusBar(self)
            self.status.grid(row=3, column=1, sticky="ew")
        self.settings_panel = None            # made the first time Settings is opened
        self.update_dialog = None             # Help ▸ Check for Updates…, while it is open
        self.bind("<Escape>", self.escape)

    def add_commands(self, commands):
        """Each Command's toolbar button (with its shortcut in the tooltip) and its key.
        Commands with the same menu share one button that opens a menu of them."""
        for side in ("left", "right"):
            group = None
            menus_done = set()
            for command in commands:
                if not command.button or command.side != side or command.menu in menus_done:
                    continue
                if group is not None and command.group != group:
                    self.toolbar.add_separator(side)
                group = command.group
                if command.menu:
                    menus_done.add(command.menu)
                    items = [(item.button, key_name(item.key) if item.key else "", item.run, item.icon)
                             for item in commands if item.menu == command.menu]
                    tooltip = f"{command.menu}: " + ", ".join(item[0] for item in items)
                    # the button shows the icon named like its menu (Export: "export")
                    self.toolbar.add_menu_button(command.menu, tooltip, items, side=side, style=command.style,
                                                 icon_name=command.menu.lower())
                else:
                    self.toolbar.add_button(command.button, command.tooltip(), command.run, side=side,
                                            style=command.style, icon_name=command.icon)
        self.bind_shortcuts([(command.key, command.does, command.run) for command in commands if command.key])

    def add_menus(self, commands, check_updates, settings, search, quit_app, open_path):
        """The menu bar (with the app's name first, on a Mac). On a Mac, files dropped
        on MarkLatex in the Dock, or opened with it in the Finder, open in a tab."""
        self.menu_bar = add_menu_bar(self, commands, self.show_about, check_updates, settings, search,
                                     quit_app)
        if sys.platform == "darwin":
            self.createcommand("::tk::mac::OpenDocument", lambda *paths: [open_path(p) for p in paths])

    def show_about(self):
        AboutDialog(self)

    def bind_shortcuts(self, shortcuts):
        """shortcuts is a list of (key, description, function)."""
        self.shortcuts = shortcuts
        for key, _description, function in shortcuts:
            def handler(event, function=function):
                function()
                return "break"              # stop tkinter's own meaning of the key
            keys = {key, key.upper()} if len(key) == 1 else {key}   # Caps Lock on or off
            for k in keys:
                sequence = f"<{MODIFIER}-{k}>"
                self.bind(sequence, handler)
                # The text box has its own Ctrl keys (Ctrl+K deletes a line!). It gets the
                # key before the window does, so it takes them too and returns "break".
                self.editor.take_key(sequence, handler)

    def show_shortcuts(self):
        dialogs.show_shortcuts(self, [(key_name(key), description) for key, description, _ in self.shortcuts])

    # ---------- called by presenters ----------
    def show_title(self, name, dirty):
        if not name:
            self.title(APP_NAME)
        else:
            self.title(f"{'● ' if dirty else ''}{name} — {APP_NAME}")

    def show_error(self, message):
        dialogs.show_error(self, message)

    # ---------- new versions (an UpdatesView, for the UpdatePresenter)
    def show_update(self, state):
        presenter = self.update_presenter
        self.status.show_update(state.text(), update_actions(state, presenter))
        if self.update_dialog is not None and self.update_dialog.alive():
            self.update_dialog.show(state)

    def show_update_dialog(self, current, state, by_itself, presenter):
        if self.update_dialog is not None and self.update_dialog.alive():
            self.update_dialog.window.lift()
        else:
            self.update_dialog = UpdateDialog(self, current, by_itself, presenter)
        self.update_dialog.show(state)

    def show_whats_new(self, version, notes):
        lines = "\n".join(f"• {line}" for line in notes) or "No notes for this version."
        TextWindow(self, f"What's new in MarkLatex {version}", lines)

    def open_url(self, url):
        import webbrowser
        webbrowser.open(url)

    def show_info(self, title, message):
        dialogs.show_info(self, title, message)

    def show_settings(self, settings, presenter):
        if self.settings_panel is None:
            with one_repaint(self):
                self.settings_panel = SettingsPanel(self, presenter)
        self.settings_panel.show_values(settings)
        self.settings_panel.grid(row=0, column=2, rowspan=4, sticky="ns")

    def hide_settings(self):
        if self.settings_panel is not None:
            self.settings_panel.grid_remove()

    def escape(self, event):
        """Escape closes the settings panel. (When the suggestions list is open, the
        editor takes Escape first and closes only the list.)"""
        if self.settings_panel is not None and self.settings_panel.winfo_ismapped():
            self.settings_panel.presenter.hide()

    def show_history(self, name, versions, presenter):
        HistoryDialog(self, name, versions, presenter)

    def apply_appearance(self, mode):
        with one_repaint(self):
            ctk.set_appearance_mode(mode)
            # CustomTkinter widgets change by themselves. Our tag colours don't.
            self.editor.apply_colors()
            self.preview.apply_colors()

    def apply_font_size(self, size):
        self.editor.set_font_size(size)
        self.preview.set_font(size=size)

    def apply_editor_helpers(self, line_numbers, suggestions):
        """Line numbers beside the editor, and suggestions while typing: on or off."""
        self.editor.set_line_numbers(line_numbers)
        self.editor.set_suggestions(suggestions)

    def apply_preview_font(self, family):
        self.preview.set_font(family=family)

    def show_preview(self, visible):
        self.preview_visible = visible
        self.toolbar.set_on("Preview", visible)
        if visible:
            self.divider.grid()                       # grid() again remembers the old place
            self.preview.grid()
        else:
            self.divider.grid_remove()
            self.preview.grid_remove()
        self.set_split(self.split)

    def set_split(self, split):
        """Give the editor this part of the width (0.5 = half) and the preview the rest.

        Columns in the same "uniform" group get widths in proportion to their weights:
        weights 600 and 400 give 60% and 40%. The divider's column has weight 0, so it
        keeps its own small width."""
        self.split = clamp_split(split)
        editor = round(self.split * 1000)
        if self.preview_visible:
            self.panes.grid_columnconfigure(0, weight=editor, uniform="panes")
            self.panes.grid_columnconfigure(2, weight=1000 - editor, uniform="panes")
        else:                                         # the editor gets everything
            self.panes.grid_columnconfigure(0, weight=1, uniform="")
            self.panes.grid_columnconfigure(2, weight=0, uniform="")

    def show_status(self, text):
        self.status.show_message(text)

    def show_counts(self, text):
        self.status.show_counts(text)

    def ask_image(self):
        return dialogs.ask_image(self)

    def ask_markdown_file(self):
        return dialogs.ask_markdown_file(self)

    def ask_latex_file(self):
        return dialogs.ask_latex_file(self)

    def ask_folder(self):
        return dialogs.ask_folder(self)

    def ask_new_project(self, folder, kinds):
        return dialogs.ask_new_project(self, folder, kinds)

    def confirm(self, question, action="Yes"):
        return dialogs.confirm(self, question, action)

    # ---------- projects (for the ProjectsPresenter) ----------
    def show_welcome(self, page, presenter):
        """No note open: the welcome page in the panes' place, and no toolbar (it has
        nothing to work on)."""
        self.welcome.show(page, presenter)
        self.welcome_shown = True
        self.panes.grid_remove()
        self.toolbar.grid_remove()
        self.welcome.grid()

    def hide_welcome(self):
        if not self.welcome_shown:              # (called each time a tab is chosen)
            return
        self.welcome_shown = False
        self.welcome.grid_remove()
        self.toolbar.grid()
        self.panes.grid()

    def show_read_only(self, read_only, can_copy):
        """The bar over a cheat sheet or a sample: it can't be changed here, but copied."""
        if read_only:
            self.read_only_bar.show(can_copy)
        else:
            self.read_only_bar.hide()

    def ask_export_path(self, name, label, extension):
        return dialogs.ask_export_path(self, name, label, extension)

    def ask_save(self, name):
        return dialogs.ask_save(self, name)

    def schedule(self, milliseconds, function):
        """Run function later. Returns an id that cancel() understands."""
        return self.after(milliseconds, function)

    def cancel(self, job):
        self.after_cancel(job)

    def close(self):
        self.destroy()


class ReadOnlyBar(ctk.CTkFrame):
    """Over a cheat sheet or a sample: it comes with the app, so it can be read, copied
    from and exported, but changed only as a copy in the project."""

    def __init__(self, parent):
        super().__init__(parent, corner_radius=0, fg_color=SELECTED, height=40)
        self.copy_into_project = None             # set by the app: NotesPresenter.copy_into_project
        self.active = False                       # a read-only note is the one shown
        self.job = None                           # when it goes away
        self.words = ctk.CTkLabel(self, text="", anchor="w", font=ui_font(13))
        self.words.pack(side="left", padx=(14, 8), pady=6)
        self.button = ctk.CTkButton(self, text="Copy into this project", height=28, corner_radius=8,
                                    font=ui_font(13, "bold"), command=lambda: self.copy_into_project())
        self.button.pack(side="right", padx=10, pady=6)

    def show(self, can_copy):
        if can_copy:
            self.words.configure(text="This comes with MarkLatex, so it can't be changed here. "
                                      "Copy it into your project to make it your own.")
            self.button.pack(side="right", padx=10, pady=6)
        else:
            self.words.configure(text="This comes with MarkLatex: read it, copy from it, or export it. "
                                      "Open a project to keep a copy of your own.")
            self.button.pack_forget()
        self.active = True
        self.flash()

    def flash(self):
        """Shown for a few seconds, then out of the way."""
        if self.job is not None:
            self.after_cancel(self.job)
        self.grid()
        self.job = self.after(BAR_SHOWN, self.grid_remove)

    def hide(self):
        self.active = False
        if self.job is not None:
            self.after_cancel(self.job)
            self.job = None
        self.grid_remove()

    def typed(self, event):
        """A key in the editor: on a read-only note, the bar comes back to say why nothing
        changes (and to offer the copy). Shortcuts such as Cmd+C are not typing."""
        if not self.active or event.state & (0x4 | 0x8):          # Control, Command
            return
        if (event.char and event.char.isprintable()) or event.keysym in ("BackSpace", "Delete", "Return"):
            self.flash()
