"""Opening, closing and making projects, and the welcome page.

The welcome page is shown wherever no note is: it offers New project, Open project and
the recent ones, like VS Code's. The project open last opens again when the app starts.
"""
from dataclasses import dataclass
from pathlib import Path

from marklatex.config import short_path
from marklatex.models.note_store import NoteError
from marklatex.models.projects import KINDS


@dataclass(frozen=True)
class RecentProject:
    name: str
    where: str                 # its folder, short: ~/MarkLatex/Bac II book
    folder: Path
    exists: bool               # False for a folder moved, deleted, or on a drive not plugged in


@dataclass(frozen=True)
class WelcomePage:
    project: str | None        # the open project's name, or None
    recent: list[RecentProject]


class ProjectsPresenter:
    def __init__(self, projects, notes, editor, workspace, window, sidebar, new_in):
        """new_in: the folder New Project offers to make projects in (~/MarkLatex)."""
        self.projects = projects
        self.notes = notes
        self.editor = editor
        self.workspace = workspace
        self.window = window
        self.sidebar = sidebar
        self.new_in = Path(new_in)
        workspace.subscribe(self.on_workspace_event)

    def on_workspace_event(self, event, document):
        if event == "activated":
            self.show_page()

    def start(self):
        """Open the project open last, if it is still there; else the welcome page."""
        folder = self.projects.last()
        if folder is not None:
            try:
                self.projects.open(folder)
            except OSError:
                pass                                  # gone since: the welcome page lists it
        self.changed()

    def welcome_page(self):
        current = self.projects.current
        recent = [RecentProject(project.name, short_path(project.folder), project.folder, project.exists)
                  for project in self.projects.recent()
                  if current is None or project.folder != current.folder]
        return WelcomePage(current.name if current else None, recent)

    def show_page(self):
        """The welcome page where no note is open; the note where one is."""
        if self.workspace.active is None:
            self.window.show_welcome(self.welcome_page(), self)
        else:
            self.window.hide_welcome()

    def changed(self):
        """Another project, or none: its notes in the sidebar, and the page to match."""
        self.notes.tag = None
        self.notes.refresh()
        self.show_page()

    # ---------- what the user does ----------
    def new_project(self):
        """File ▸ New Project…: its name, where, and what kind; then make and open it."""
        answer = self.window.ask_new_project(self.new_in, KINDS)
        if answer is None:
            return
        name, parent, kind = answer
        if not self.editor.close_all():               # saves, or asks about, the open notes
            return
        try:
            _, first = self.projects.create(parent, name, kind)
        except (NoteError, OSError) as error:
            self.window.show_error(f"Couldn't make the project: {error}")
            self.changed()
            return
        self.changed()
        self.notes.open(first)

    def open_project(self, folder=None):
        """File ▸ Open Project…: a folder of notes (any folder: its .md files are the notes)."""
        folder = folder or self.window.ask_folder()
        if not folder:
            return
        current = self.projects.current
        if current is not None and Path(folder).resolve() == current.folder.resolve():
            return                                    # open already
        if not self.editor.close_all():
            return
        try:
            self.projects.open(folder)
        except OSError as error:
            self.window.show_error(f"Couldn't open that folder: {error}")
        self.changed()

    def open_recent(self, folder):
        folder = Path(folder)
        if not folder.is_dir():
            if self.window.confirm(f'"{folder.name}" isn\'t at {short_path(folder)} any more: it may have '
                                   "been moved or deleted, or be on a drive that isn't plugged in. "
                                   "Take it off the list?", action="Take It Off"):
                self.projects.forget(folder)
                self.show_page()
            return
        self.open_project(folder)

    def forget(self, folder):
        """Take a project off the recent list (its folder and notes stay)."""
        self.projects.forget(folder)
        self.show_page()

    def close_project(self):
        """File ▸ Close Project: back to the welcome page."""
        if self.projects.current is None:
            return
        if not self.editor.close_all():
            return
        self.projects.close()
        self.changed()

    def project_menu(self):
        """The project button at the foot of the sidebar: switch, make, close."""
        items = [("New Project…", self.new_project, "plus"), ("Open Project…", self.open_project, "folder")]
        recent = [project for project in self.welcome_page().recent if project.exists]
        if recent:
            items.append(None)
            items += [(project.name, lambda folder=project.folder: self.open_project(folder), "")
                      for project in recent[:8]]
        if self.projects.current is not None:
            items += [None, ("Close Project", self.close_project, "close")]
        self.sidebar.show_project_menu(items)
