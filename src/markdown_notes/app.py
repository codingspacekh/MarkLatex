"""The composition root: the one place that builds every part and connects them."""
import customtkinter as ctk

from markdown_notes.config import FORMULA_CACHE, NOTES_DIR, SETTINGS_FILE
from markdown_notes.markup import formula
from markdown_notes.models.history import VersionHistory
from markdown_notes.models.note_store import NoteStore
from markdown_notes.models.settings import Settings
from markdown_notes.models.starter_notes import create_starter_notes
from markdown_notes.models.workspace import Workspace
from markdown_notes.presenters.editor_presenter import EditorPresenter
from markdown_notes.presenters.export_presenter import ExportPresenter
from markdown_notes.presenters.file_presenter import FilePresenter
from markdown_notes.presenters.history_presenter import HistoryPresenter
from markdown_notes.presenters.notes_presenter import NotesPresenter
from markdown_notes.presenters.preview_presenter import PreviewPresenter
from markdown_notes.presenters.search_presenter import SearchPresenter
from markdown_notes.presenters.settings_presenter import SettingsPresenter
from markdown_notes.views.fonts import add_app_fonts
from markdown_notes.views.main_window import MainWindow


def build():
    """Make the models, the views and the presenters, and plug them together."""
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

    # each view reports what the user does to its presenter
    window.sidebar.presenter = notes
    window.sidebar.files = files
    window.tabs.presenter = editor
    window.editor.presenter = editor
    window.preview.presenter = preview
    window.divider.presenter = preview
    window.sidebar.search.presenter = search
    window.toolbar.add_buttons([             # (label, tooltip, what it does)
        ("☰", "Show or hide the list of notes  (Ctrl+\\)", notes.toggle_sidebar),
        ("H", "Heading  (Ctrl+H)", lambda: editor.format("heading")),
        ("B", "Bold  (Ctrl+B)", lambda: editor.format("bold")),
        ("I", "Italic  (Ctrl+I)", lambda: editor.format("italic")),
        ("•", "List  (Ctrl+L)", lambda: editor.format("list")),
        ("❝", "Quote", lambda: editor.format("quote")),
        ("</>", "Code", lambda: editor.format("code")),
        ("Link", "Link  (Ctrl+K)", lambda: editor.format("link")),
        ("Picture", "Add a picture", editor.add_image),
        ("Logo", "Add a logo to the header of every PDF page", editor.add_logo),
    ])
    window.toolbar.add_buttons([             # side="right" packs from the right edge
        ("⚙", "Settings  (Ctrl+,)", options.show),
        ("History", "Older versions of this note", versions.show),
        ("Preview", "Show or hide the preview  (Ctrl+P)", preview.toggle),
        ("PDF", "Export as a PDF  (Ctrl+E)", lambda: exporter.export("pdf")),
        ("HTML", "Export as a web page", lambda: exporter.export("html")),
        ("MD", "Save a copy as a Markdown file", lambda: exporter.export("md")),
        ("TeX", "Export as a LaTeX document (for XeLaTeX)", lambda: exporter.export("tex")),
    ], side="right")
    window.bind_shortcuts([
        ("s", "Save", editor.save),
        ("n", "New note", notes.new_note),
        ("o", "Open a Markdown file", files.open_file),
        ("w", "Close tab", editor.close_active),
        ("b", "Bold", lambda: editor.format("bold")),
        ("i", "Italic", lambda: editor.format("italic")),
        ("k", "Link", lambda: editor.format("link")),
        ("h", "Heading", lambda: editor.format("heading")),
        ("l", "List", lambda: editor.format("list")),
        ("p", "Show or hide the preview", preview.toggle),
        ("f", "Search all notes", notes.search),
        ("backslash", "Show or hide the list of notes", notes.toggle_sidebar),
        ("e", "Export as PDF", lambda: exporter.export("pdf")),
        ("comma", "Settings", options.show),
        ("slash", "Show shortcuts", window.show_shortcuts),
    ])
    window.protocol("WM_DELETE_WINDOW", editor.quit)     # the X button asks first

    options.start()
    preview.start()
    notes.start()
    return window, files


def run(paths=()):
    """Start the app. paths are Markdown files to open straight away."""
    window, files = build()
    for path in paths:
        files.open_path(path)
    window.mainloop()
