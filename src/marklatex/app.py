"""The composition root: the one place that builds every part and connects them."""
import customtkinter as ctk

from marklatex.config import APP_NAME, FORMULA_CACHE, NOTES_DIR, SETTINGS_FILE, move_old_folder
from marklatex.markup import formula
from marklatex.models.history import VersionHistory
from marklatex.models.note_store import NoteStore
from marklatex.models.settings import Settings
from marklatex.models.starter_notes import create_starter_notes
from marklatex.models.workspace import Workspace
from marklatex.presenters.background import Background
from marklatex.presenters.editor_presenter import EditorPresenter
from marklatex.presenters.export_presenter import ExportPresenter
from marklatex.presenters.file_presenter import FilePresenter
from marklatex.presenters.history_presenter import HistoryPresenter
from marklatex.presenters.notes_presenter import NotesPresenter
from marklatex.presenters.preview_presenter import PreviewPresenter
from marklatex.presenters.search_presenter import SearchPresenter
from marklatex.presenters.settings_presenter import SettingsPresenter
from marklatex.presenters.update_presenter import UpdatePresenter
from marklatex.views.app_name import name_the_app
from marklatex.views.fonts import add_app_fonts
from marklatex.views.main_window import Command, MainWindow


def build():
    """Make the models, the views and the presenters, and plug them together."""
    move_old_folder()                                    # ~/MarkdownNotes, from before 1.0
    name_the_app(APP_NAME)                               # a Mac's menu bar, not "Python"
    settings = Settings.load(SETTINGS_FILE)
    formula.use_cache_folder(FORMULA_CACHE)
    ctk.set_appearance_mode(settings.appearance)        # before any window is made
    try:
        store = NoteStore(settings.notes_folder or NOTES_DIR)
    except OSError:                                      # the chosen folder is gone, like a
        store = NoteStore(NOTES_DIR)                     # USB stick that isn't plugged in
    create_starter_notes(store)
    history = VersionHistory(store)
    workspace = Workspace()

    add_app_fonts()                                      # Kantumruy Pro, for notes in Khmer
    window = MainWindow()
    editor = EditorPresenter(workspace, store, history, settings,
                             window.tabs, window.editor, window)
    notes = NotesPresenter(store, history, settings, workspace, window.sidebar, editor)
    preview = PreviewPresenter(workspace, store, settings, window.preview, window, notes)
    exporter = ExportPresenter(workspace, store, window)
    versions = HistoryPresenter(history, workspace, editor, window)
    options = SettingsPresenter(settings, window)
    search = SearchPresenter(store, workspace, window.sidebar.search, notes, window.editor, window)
    files = FilePresenter(store, workspace, notes, window)
    updates = UpdatePresenter(settings, window, Background(window), editor.quit)

    # each view reports what the user does to its presenter
    window.sidebar.presenter = notes
    window.sidebar.files = files
    window.tabs.presenter = editor
    window.editor.presenter = editor
    window.preview.presenter = preview
    window.divider.presenter = preview
    window.sidebar.search.presenter = search
    window.update_presenter = updates
    def formatting(command):
        return lambda: editor.format(command)

    # Every command, once: what it does, and its key (Ctrl+key) and its toolbar button,
    # if it has them. The tooltips and the shortcuts list are made from this.
    commands = [
        Command("Show or hide the list of notes", notes.toggle_sidebar, key="backslash", button="☰"),
        Command("Heading", formatting("heading"), key="h", button="H"),
        Command("Bold", formatting("bold"), key="b", button="B"),
        Command("Italic", formatting("italic"), key="i", button="I"),
        Command("List", formatting("list"), key="l", button="•"),
        Command("Quote", formatting("quote"), button="❝"),
        Command("Code", formatting("code"), button="</>"),
        Command("Link", formatting("link"), key="k", button="Link"),
        Command("Add a picture", editor.add_image, button="Picture"),
        Command("Add a logo to the header of every PDF page", editor.add_logo, button="Logo"),
        # side="right" packs from the right edge: the first is the one at the edge
        Command("Show or hide settings", options.toggle, key="comma", button="⚙", side="right"),
        Command("Cheat sheets and examples", notes.open_guides,
                button="?", side="right"),
        Command("Older versions of this note", versions.show, button="History", side="right"),
        Command("Show or hide the preview", preview.toggle, key="p", button="Preview", side="right"),
        Command("Export as a PDF", lambda: exporter.export("pdf"), key="e", button="PDF", side="right"),
        Command("Export as a web page", lambda: exporter.export("html"), button="HTML", side="right"),
        Command("Save a copy as a Markdown file", lambda: exporter.export("md"), button="MD", side="right"),
        Command("Export as a LaTeX document (for XeLaTeX)", lambda: exporter.export("tex"),
                button="TeX", side="right"),
        Command("Save", editor.save, key="s"),
        Command("New note", notes.new_note, key="n"),
        Command("Open a Markdown file", files.open_file, key="o"),
        Command("Close tab", editor.close_active, key="w"),
        Command("Search all notes", notes.search, key="f"),
        Command("Show shortcuts", window.show_shortcuts, key="slash"),
    ]
    window.add_commands(commands)
    window.add_menus(commands, updates.check_now, options.show, notes.search, editor.quit,
                     files.open_path)
    window.protocol("WM_DELETE_WINDOW", editor.quit)     # the X button asks first

    options.start()
    preview.start()
    notes.start()
    updates.start()
    return window, files, updates


def run(paths=()):
    """Start the app. paths are Markdown files to open straight away."""
    window, files, updates = build()
    for path in paths:
        files.open_path(path)
    window.mainloop()
    updates.finish()                                     # a downloaded version goes in now
