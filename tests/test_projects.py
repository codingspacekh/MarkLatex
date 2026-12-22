"""Projects (models/projects.py) and the welcome page (presenters/projects_presenter.py):
a project is a folder of notes; one is open at a time, and the recent ones are kept."""
import tempfile
import unittest
from pathlib import Path

from marklatex.markup.note import read_note
from marklatex.models.history import VersionHistory
from marklatex.models.note_store import NoteError, NoteStore
from marklatex.models.projects import KINDS, OLD_COPIES, Projects
from marklatex.models.settings import Settings
from marklatex.models.starter_notes import FIRST_GUIDE, guides, sample_text
from marklatex.models.workspace import Workspace
from marklatex.presenters.editor_presenter import EditorPresenter
from marklatex.presenters.notes_presenter import NotesPresenter
from marklatex.presenters.projects_presenter import ProjectsPresenter
from tests.fakes import FakeEditor, FakeSidebar, FakeTabs, FakeWindow


class Home(unittest.TestCase):
    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.home = Path(made.name).resolve()
        self.settings = Settings.load(self.home / "settings.json")
        self.store = NoteStore.closed()

    def folder(self, name, *notes):
        folder = self.home / name
        folder.mkdir()
        for note in notes:
            (folder / f"{note}.md").write_text(f"# {note}\n", encoding="utf-8")
        return folder


class ProjectsTest(Home):

    def test_a_new_user_starts_with_no_project(self):
        projects = Projects(self.settings, self.store, first_folder=self.home / "notes")
        self.assertIsNone(projects.last())
        self.assertIsNone(projects.current)
        self.assertEqual(projects.recent(), [])
        self.assertTrue(Settings.load(self.settings.path).projects_ready)

    def test_the_notes_folder_from_before_becomes_the_first_project(self):
        notes = self.folder("notes", "Plan", "Ideas")
        (notes / f"{FIRST_GUIDE}.md").write_text(guides()[FIRST_GUIDE], encoding="utf-8")   # a copy
        (notes / "Cheat sheet - Math.md").write_text("my own changes", encoding="utf-8")      # changed
        self.settings.pinned = ["Plan"]
        projects = Projects(self.settings, self.store, first_folder=notes)
        self.assertEqual(projects.last(), notes)
        self.assertEqual([project.name for project in projects.recent()], ["notes"])
        self.assertEqual(self.settings.pins_of(notes), ["Plan"])
        self.assertFalse((notes / f"{FIRST_GUIDE}.md").exists())         # the app has it
        self.assertFalse((notes / "Cheat sheet - Math.md").exists())     # changed: put away,
        self.assertEqual((notes / OLD_COPIES / "Cheat sheet - Math.md").read_text(encoding="utf-8"),
                         "my own changes")                               # not lost
        self.assertTrue((notes / "Plan.md").exists())

    def test_copies_from_an_older_app_are_put_away(self):
        notes = self.folder("notes", "Plan", "Welcome", "Sample - Old paper", "Cheat sheet - Drawings")
        history = notes / ".history" / "Welcome"
        history.mkdir(parents=True)
        (history / "2026-12-01 10-00-00.md").write_text("# Hello", encoding="utf-8")
        self.settings.projects_ready = True                  # 1.2 started once already
        projects = Projects(self.settings, self.store, first_folder=notes)
        projects.open(notes)
        self.assertEqual([note.name for note in self.store.list_notes()], ["Plan"])
        old = notes / OLD_COPIES
        self.assertEqual(sorted(path.name for path in old.glob("*.md")),
                         ["Cheat sheet - Drawings.md", "Sample - Old paper.md", "Welcome.md"])
        self.assertTrue((old / ".history" / "Welcome" / "2026-12-01 10-00-00.md").is_file())
        self.assertTrue(Settings.load(self.settings.path).copies_put_away)
        (notes / "Welcome.md").write_text("mine", encoding="utf-8")           # once only:
        Projects(self.settings, self.store, first_folder=notes)
        self.assertTrue((notes / "Welcome.md").exists())                      # a new one stays

    def test_it_is_made_ready_once(self):
        notes = self.folder("notes", "Plan")
        Projects(self.settings, self.store, first_folder=notes)
        projects = Projects(self.settings, self.store, first_folder=notes)
        projects.close()
        self.assertIsNone(Projects(self.settings, self.store, first_folder=notes).last())

    def test_open_close_and_the_recent_list(self):
        projects = Projects(self.settings, self.store)
        for name in ("Book", "Course", "Book"):
            projects.open(self.home / name)
        self.assertEqual([project.name for project in projects.recent()], ["Book", "Course"])
        self.assertEqual(projects.current.name, "Book")
        self.assertTrue(self.store.is_open)
        projects.close()
        self.assertIsNone(projects.current)
        self.assertIsNone(Settings.load(self.settings.path).notes_folder or None)
        projects.forget(self.home / "Course")
        self.assertEqual([project.name for project in projects.recent()], ["Book"])

    def test_each_kind_of_new_project(self):
        projects = Projects(self.settings, self.store)
        for kind in KINDS:
            project, first = projects.create(self.home, f"My {kind}", kind)
            with self.subTest(kind=kind):
                self.assertEqual(projects.current, project)
                if kind == "Empty":                              # one empty note, Untitled
                    self.assertEqual((first, self.store.read(first)), ("Untitled", ""))
                else:
                    self.assertEqual(first, f"My {kind}")
                    self.assertTrue(self.store.read(first))
        projects.open(self.home / "My Book")
        self.assertEqual(sorted(note.name for note in self.store.list_notes()),
                         ["Chapter 1", "Chapter 2", "My Book"])
        self.assertIn("\\include{Chapter 2}", self.store.read("My Book"))

    def test_a_cheat_sheet_project_is_the_sample_in_parts(self):
        project, first = Projects(self.settings, self.store).create(self.home, "Revision", "Cheat sheet")
        self.assertEqual([style.label for style in self.store.list_styles()], ["maths.style"])
        self.assertEqual([note.name for note in self.store.list_notes()],
                         ["1 Functions", "2 Derivatives", "3 Integrals", "4 Complex numbers",
                          "5 Vectors in space", "6 Probability", "Revision"])
        whole = read_note(self.store.read(first), first, project.folder)
        sample = read_note(sample_text("Maths cheat sheet"), "Maths cheat sheet", None)
        self.assertEqual((list(whole.problems), list(sample.problems)), ([], []))
        self.assertEqual([(block.kind, block.text, block.look) for block in whole.blocks],
                         [(block.kind, block.text, block.look) for block in sample.blocks])
        for note in self.store.list_notes():
            self.assertFalse(read_note(self.store.read(note.name), note.name, project.folder).problems)

    def test_a_new_project_never_goes_into_a_full_folder(self):
        self.folder("Taken", "Plan")
        projects = Projects(self.settings, self.store)
        with self.assertRaises(NoteError):
            projects.create(self.home, "Taken", "Empty")
        with self.assertRaises(NoteError):
            projects.create(self.home, "a/b", "Empty")
        self.assertIsNone(projects.current)


class ProjectsPresenterTest(Home):

    def setUp(self):
        super().setUp()
        self.projects = Projects(self.settings, self.store)
        self.workspace = Workspace()
        self.sidebar, self.window = FakeSidebar(), FakeWindow()
        editor = EditorPresenter(self.workspace, self.store, VersionHistory(self.store), self.settings,
                                 FakeTabs(), FakeEditor(), self.window)
        self.notes = NotesPresenter(self.store, VersionHistory(self.store), self.settings, self.workspace,
                                    self.sidebar, editor)
        self.presenter = ProjectsPresenter(self.projects, self.notes, editor, self.workspace, self.window,
                                           self.sidebar, new_in=self.home)
        self.notes.start()

    def test_the_welcome_page_when_nothing_is_open(self):
        self.presenter.start()
        self.assertIsNone(self.window.welcome.project)
        self.assertEqual(self.window.welcome.recent, [])
        self.assertIsNone(self.sidebar.folder)

    def test_the_last_project_opens_again(self):
        self.projects.open(self.folder("Book", "Chapter 1"))
        self.presenter.start()
        self.assertEqual(self.sidebar.notes, ["Chapter 1"])
        self.assertEqual(self.window.welcome.project, "Book")        # no note open yet
        self.notes.open("Chapter 1")
        self.assertIsNone(self.window.welcome)                       # the note, not the welcome page

    def test_a_last_project_that_is_gone(self):
        self.projects.open(self.home / "Gone")
        (self.home / "Gone").rmdir()
        self.projects.close()
        self.settings.notes_folder = str(self.home / "Gone")
        self.presenter.start()
        self.assertIsNone(self.projects.current)
        self.assertFalse(self.window.welcome.recent[0].exists)       # listed, as not found

    def test_new_project(self):
        self.window.new_project = ("Bac II book", str(self.home), "Book")
        self.presenter.new_project()
        self.assertEqual(self.window.offered_folder, self.home)
        self.assertEqual(self.sidebar.folder, "Bac II book")
        self.assertEqual(self.sidebar.notes, ["Bac II book", "Chapter 1", "Chapter 2"])
        self.assertEqual(self.workspace.active.name, "Bac II book")

    def test_new_project_cancelled(self):
        self.presenter.new_project()
        self.assertIsNone(self.projects.current)

    def test_open_another_project_saves_the_open_notes_first(self):
        self.projects.open(self.folder("Book", "Chapter 1"))
        self.presenter.start()
        self.notes.open("Chapter 1")
        self.workspace.edit("# Chapter one\n")
        self.window.folder_to_pick = str(self.folder("Course", "Lesson"))
        self.presenter.open_project()
        self.assertEqual((self.home / "Book" / "Chapter 1.md").read_text(encoding="utf-8"), "# Chapter one\n")
        self.assertEqual(self.sidebar.notes, ["Lesson"])
        self.assertEqual(self.workspace.documents, [])
        self.assertEqual([project.name for project in self.window.welcome.recent], ["Book"])

    def test_a_folder_that_cant_be_opened(self):
        blocker = self.home / "file.txt"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        self.window.folder_to_pick = str(blocker / "notes")
        self.presenter.open_project()
        self.assertEqual(len(self.window.errors), 1)
        self.assertIsNone(self.projects.current)

    def test_close_project(self):
        self.projects.open(self.folder("Book", "Chapter 1"))
        self.presenter.start()
        self.presenter.close_project()
        self.assertIsNone(self.projects.current)
        self.assertEqual(self.sidebar.notes, [])
        self.assertEqual([project.name for project in self.window.welcome.recent], ["Book"])

    def test_a_recent_project_that_is_gone_can_be_taken_off(self):
        self.projects.open(self.home / "Gone")
        self.projects.close()
        (self.home / "Gone").rmdir()
        self.presenter.open_recent(self.home / "Gone")
        self.assertEqual(self.projects.recent(), [])

    def test_the_project_menu(self):
        self.projects.open(self.folder("Course", "Lesson"))
        self.projects.open(self.folder("Book", "Chapter 1"))
        self.presenter.start()
        self.presenter.project_menu()
        self.assertEqual(self.sidebar.project_menu,
                         ["New Project…", "Open Project…", None, "Course", None, "Close Project"])
        self.sidebar.project_menu_actions["Course"]()
        self.assertEqual(self.projects.current.name, "Course")


if __name__ == "__main__":
    unittest.main()
