"""The composition root: the one place that builds every part and connects them."""
import customtkinter as ctk

from marklatex.config import APP_DIR, APP_NAME, FORMULA_CACHE, NOTES_DIR, SETTINGS_FILE, move_old_folder
from marklatex.markup.formulas import formula
from marklatex.models.history import VersionHistory
from marklatex.models.note_store import NoteStore
from marklatex.models.projects import Projects
from marklatex.models.settings import Settings
from marklatex.models.workspace import Workspace
from marklatex.presenters.background import Background
from marklatex.presenters.editor_presenter import EditorPresenter
from marklatex.presenters.export_presenter import ExportPresenter
from marklatex.presenters.file_presenter import FilePresenter
from marklatex.presenters.history_presenter import HistoryPresenter
from marklatex.presenters.notes_presenter import NotesPresenter
from marklatex.presenters.preview_presenter import PreviewPresenter
from marklatex.presenters.projects_presenter import ProjectsPresenter
from marklatex.presenters.search_presenter import SearchPresenter
from marklatex.presenters.settings_presenter import SettingsPresenter
from marklatex.presenters.update_presenter import UpdatePresenter
from marklatex.views.app_name import name_the_app
from marklatex.views.fonts import add_app_fonts
from marklatex.views.main_window import Command, MainWindow
from marklatex.views.theme import install_theme, use_app_fonts


def build():
    """Make the models, the views and the presenters, and plug them together."""
    move_old_folder()                                    # ~/MarkdownNotes, from before 1.0
    name_the_app(APP_NAME)                               # a Mac's menu bar, not "Python"
    settings = Settings.load(SETTINGS_FILE)
    formula.use_cache_folder(FORMULA_CACHE)
    ctk.set_appearance_mode(settings.appearance)        # before any window is made
    use_app_fonts(add_app_fonts())                       # the app's fonts, and Khmer's
    install_theme()                                      # MarkLatex's colours and font
    store = NoteStore.closed()                           # the project opens in projects.start()
    projects = Projects(settings, store, first_folder=NOTES_DIR)
    history = VersionHistory(store)
    workspace = Workspace()

    window = MainWindow()
    editor = EditorPresenter(workspace, store, history, settings,
                             window.tabs, window.editor, window)
    notes = NotesPresenter(store, history, settings, workspace, window.sidebar, editor)
    preview = PreviewPresenter(workspace, store, settings, window.preview, window, notes)
    exporter = ExportPresenter(workspace, store, window)
    versions = HistoryPresenter(history, workspace, editor, window)
    options = SettingsPresenter(settings, window)
    search = SearchPresenter(store, window.sidebar.search, notes, window)
    files = FilePresenter(store, workspace, notes, window)
    project = ProjectsPresenter(projects, notes, editor, workspace, window, window.sidebar, new_in=APP_DIR)
    updates = UpdatePresenter(settings, window, Background(window), editor.quit)

    # each view reports what the user does to its presenter
    window.sidebar.presenter = notes
    window.sidebar.files = files
    window.sidebar.projects = project
    window.read_only_bar.copy_into_project = notes.copy_into_project
    window.welcome.actions = {"new note": notes.new_note, "open file": files.open_file,
                              "cheat sheets": notes.open_guides,
                              "samples": lambda: window.sidebar.switch_mode("Samples")}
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
    # Buttons of one group sit together, with a thin line before the next group.
    commands = [
        Command("Show or hide the list of notes", notes.toggle_sidebar, key="backslash", button="☰",
                icon="sidebar", group="view"),
        Command("Heading", formatting("heading"), key="h", button="H", group="format"),
        Command("Bold", formatting("bold"), key="b", button="B", group="format"),
        Command("Italic", formatting("italic"), key="i", button="I", group="format"),
        Command("List", formatting("list"), key="l", button="•", icon="list", group="format"),
        Command("Quote", formatting("quote"), button="❝", icon="quote", group="format"),
        Command("Code", formatting("code"), button="</>", icon="code", group="format"),
        Command("Link", formatting("link"), key="k", button="Link", icon="link", group="add"),
        Command("Add a picture", editor.add_image, button="Picture", icon="picture", group="add"),
        Command("Add a logo to the header of every PDF page", editor.add_logo, button="Logo", icon="logo",
                group="add"),
        # side="right" packs from the right edge: the first is the one at the edge
        Command("Show or hide settings", options.toggle, key="comma", button="⚙", icon="settings",
                side="right", group="app"),
        Command("Cheat sheets and examples", notes.open_guides, button="?", icon="help", side="right",
                group="app"),
        Command("Older versions of this note", versions.show, button="History", icon="history", side="right",
                group="app"),
        Command("Show or hide the preview", preview.toggle, key="p", button="Preview", icon="eye",
                side="right", group="note", style="toggle"),
        # one Export ▾ button, with these four in its menu
        Command("Export as a PDF", lambda: exporter.export("pdf"), key="e", button="PDF document",
                icon="pdf", side="right", group="note", style="primary", menu="Export"),
        Command("Export as a web page", lambda: exporter.export("html"), button="Web page (HTML)",
                icon="globe", side="right", group="note", menu="Export"),
        Command("Export as a LaTeX document (for XeLaTeX)", lambda: exporter.export("tex"),
                button="LaTeX document (TeX)", icon="sigma", side="right", group="note", menu="Export"),
        Command("Save a copy as a Markdown file", lambda: exporter.export("md"), button="Markdown copy (MD)",
                icon="markdown", side="right", group="note", menu="Export"),
        Command("Save", editor.save, key="s"),
        Command("New note", notes.new_note, key="n"),
        Command("New style", notes.new_style),
        Command("New project", project.new_project),
        Command("Open a project", project.open_project),
        Command("Close the project", project.close_project),
        Command("Open a Markdown file", files.open_file, key="o"),
        Command("Import a LaTeX file", files.import_latex),
        Command("Close tab", editor.close_active, key="w"),
        Command("Find a note by its name", notes.search, key="f"),
        Command("Show shortcuts", window.show_shortcuts, key="slash"),
    ]
    window.add_commands(commands)
    window.add_menus(commands, updates.check_now, options.show, notes.search, editor.quit,
                     files.open_path)
    window.protocol("WM_DELETE_WINDOW", editor.quit)     # the X button asks first

    options.start()
    preview.start()
    notes.start()
    project.start()
    updates.start()
    return window, files, updates


def run(paths=()):
    """Start the app. paths are Markdown files to open straight away."""
    window, files, updates = build()
    for path in paths:
        files.open_path(path)
    window.mainloop()
    updates.finish()                                     # a downloaded version goes in now
