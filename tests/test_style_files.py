"""The project's style files in the app: in the sidebar, made, opened, renamed, deleted, and shown."""
import tempfile
import unittest
from pathlib import Path

from marklatex.markup.completion import suggest
from marklatex.markup.highlighter import style_spans
from marklatex.markup.note import read_note
from marklatex.markup.style_page import named_problems, starter, style_page
from marklatex.models.history import VersionHistory
from marklatex.models.note_store import NoteError, NoteStore
from marklatex.models.settings import Settings
from marklatex.models.workspace import Workspace
from marklatex.presenters.editor_presenter import EditorPresenter
from marklatex.presenters.export_presenter import ExportPresenter
from marklatex.presenters.notes_presenter import NotesPresenter
from marklatex.presenters.preview_presenter import PreviewPresenter
from tests.fakes import FakeEditor, FakePreview, FakeSidebar, FakeTabs, FakeWindow
from tests.screen import ROOT

ASKS = "---\nstyle: {}\n---\n# Lesson\n\n[word]{{.key}}\n"
BLOCK = "```style\n.key { color: red }\n```\n"


class StylePageTest(unittest.TestCase):

    def test_a_new_style_has_nothing_wrong_and_shows_its_names(self):
        note = read_note(style_page(starter("school")), "school", None)
        self.assertFalse(note.problems)
        kinds = [block.style for block in note.blocks]
        self.assertIn("rule", kinds)
        self.assertIn("example", kinds)
        words = next(block.text for block in note.blocks if "like these" in block.text)
        self.assertIn("color: red", words)
        self.assertIn("style: school", starter("school"))

    def test_the_apps_own_styles_can_be_shown(self):
        from marklatex import assets
        for path in assets.STYLES.glob("*.style"):
            with self.subTest(style=path.name):
                page = style_page(path.read_text(encoding="utf-8"))
                self.assertFalse(read_note(page, path.stem, None).problems)

    def test_a_mistake_is_told_with_the_files_own_line(self):
        problems = read_note(style_page("h1 { color: red }\nh2 { colr: red }"), "x", None).problems
        self.assertTrue(named_problems(problems, "school.style")[0].startswith("school.style, line 2:"))

    def test_empty(self):
        self.assertFalse(read_note(style_page(""), "x", None).problems)

    def test_suggestions_from_the_first_line(self):
        def labels(text):
            found = suggest(text, len(text), sheet=True)
            return [item.label for item in found.items] if found else []
        self.assertEqual(labels("he"), ["header", "headings"])
        self.assertEqual(labels("h2 { bold: y"), ["yes"])

    def test_colours(self):
        text = 'h2 { color: red } /* a: note */'
        found = {(tag, text[start:end].strip()) for tag, start, end in style_spans(text)}
        self.assertLessEqual({("heading", "h2"), ("link", "color"), ("comment", "/* a: note */")}, found)


class StylesInAppTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = (Path(folder.name) / "notes").resolve()
        self.store = NoteStore(self.folder)
        self.store.write("Lesson", ASKS.format("school"))
        self.settings = Settings.load(Path(folder.name) / "settings.json")
        self.workspace = Workspace()
        self.sidebar, self.window, self.preview = FakeSidebar(), FakeWindow(), FakePreview()
        self.editor_view = FakeEditor()
        history = VersionHistory(self.store)
        self.editor = EditorPresenter(self.workspace, self.store, history, self.settings, FakeTabs(),
                                      self.editor_view, self.window)
        self.notes = NotesPresenter(self.store, history, self.settings, self.workspace, self.sidebar,
                                    self.editor)
        PreviewPresenter(self.workspace, self.store, self.settings, self.preview, self.window,
                         self.notes).start()
        self.notes.start()

    def new(self, name):
        self.sidebar.names_to_type = [name]
        self.notes.new_style()

    def shown(self):
        return "".join(getattr(run, "text", "") for run in self.preview.runs)

    # ---------- in the sidebar ----------
    def test_the_sidebar_lists_style_files_and_notes_used_as_one(self):
        (self.folder / "school.style").write_text("h2 { color: red }", encoding="utf-8")
        (self.folder / "styles").mkdir()
        (self.folder / "styles" / "exam.style").write_text("", encoding="utf-8")
        self.store.write("Look", BLOCK)
        self.store.write("Own", BLOCK + "a style for itself alone")
        self.store.write("Page", ASKS.format("Look, exam"))
        self.notes.refresh()
        self.assertEqual(self.sidebar.styles, ["exam.style", "Look", "school.style"])
        self.assertEqual(self.sidebar.notes, ["Lesson", "Own", "Page"])

    def test_a_pinned_style_note_stays_with_the_notes(self):
        self.store.write("school", BLOCK)
        self.notes.pinned.append("school")
        self.notes.refresh()
        self.assertEqual((self.sidebar.notes, self.sidebar.styles), (["school", "Lesson"], []))

    def test_no_styles_under_a_tag(self):
        self.store.write("Tagged", "#maths")
        self.store.write("school", BLOCK + "#maths")
        self.notes.tag_chosen("maths")
        self.assertIsNone(self.sidebar.styles)
        self.assertEqual(self.sidebar.notes, ["school", "Tagged"])

    # ---------- a new one ----------
    def test_a_new_style_opens_with_its_preview(self):
        self.new(" school.style ")
        self.assertEqual(self.sidebar.styles, ["school.style"])
        self.assertEqual(self.workspace.active.title, "school.style")
        self.assertEqual(self.sidebar.selected, str(self.folder / "school.style"))
        self.assertTrue(self.window.preview_visible)
        self.assertIn("A big heading", self.shown())
        self.assertNotIn("header-background", self.shown())       # (the style's own text isn't)
        self.assertTrue(self.editor.is_style())

    def test_names_that_cannot_be(self):
        self.new("school")
        self.store.write("Look", BLOCK)
        for name in ("School", "a, b", "a/b", " ", "look"):
            with self.subTest(name=name):
                before = len(self.sidebar.errors)
                self.new(name)
                self.assertEqual(len(self.sidebar.errors), before + 1)
        self.assertEqual(self.sidebar.styles, ["school.style"])
        self.notes.new_style()                                     # Cancel
        self.assertEqual(self.sidebar.styles, ["school.style"])

    def test_no_project(self):
        self.store.close()
        self.new("school")
        self.assertEqual(len(self.sidebar.errors), 1)
        self.assertRaises(NoteError, self.store.create_style, "x", "")

    # ---------- edit, save ----------
    def test_edit_and_save_it_and_a_note_in_another_tab_follows(self):
        self.new("school")
        self.workspace.edit(".key { color: green }")
        self.workspace.open("Lesson", self.store.read("Lesson"), previewing=True)
        self.window.jobs.clear()
        self.editor.save_document(self.workspace.documents[0])
        self.assertEqual((self.folder / "school.style").read_text(encoding="utf-8"), ".key { color: green }")
        self.assertTrue(self.window.jobs)                          # its preview is drawn again

    def test_a_mistake_names_the_file(self):
        self.new("school")
        self.workspace.edit("h2 { colr: red }")
        self.workspace.activate(self.workspace.active.name)
        self.assertIn("school.style, line 1", self.shown())

    def test_markdown_buttons_do_nothing_in_a_style(self):
        self.new("school")
        self.assertFalse(self.editor.can_format())
        self.editor.format("bold")                                 # (the fake would fail on a change)
        self.assertEqual(self.workspace.active.text, starter("school"))

    # ---------- rename, delete ----------
    def test_rename_asks_when_notes_use_it(self):
        self.new("school")
        self.sidebar.names_to_type = ["class"]
        self.sidebar.confirm_answer = False
        self.notes.rename_note()
        self.assertIn("1 note uses it", self.sidebar.question)
        self.assertEqual(self.sidebar.styles, ["school.style"])
        self.sidebar.confirm_answer = True
        self.sidebar.names_to_type = ["class"]
        self.notes.rename_note()
        self.assertEqual(self.sidebar.styles, ["class.style"])
        self.assertEqual(self.workspace.active.path, self.folder / "class.style")
        self.workspace.edit("h1 { color: red }")
        self.editor.save()                                         # goes to the new file
        self.assertEqual([path.name for path in self.folder.glob("*.style")], ["class.style"])

    def test_change_only_its_capitals(self):
        self.new("look")
        self.sidebar.names_to_type = ["Look"]
        self.notes.rename_note()
        self.assertEqual((self.sidebar.styles, self.sidebar.errors), (["Look.style"], []))

    def test_delete(self):
        self.new("school")
        self.sidebar.confirm_answer = False
        self.notes.delete_note()
        self.assertTrue((self.folder / "school.style").exists())
        self.sidebar.confirm_answer = True
        self.notes.delete_note()
        self.assertFalse((self.folder / "school.style").exists())
        self.assertEqual((self.sidebar.styles, self.workspace.active), ([], None))

    def test_a_style_from_elsewhere_is_not_the_projects(self):
        other = self.folder.parent / "other.style"
        other.write_text("h1 { color: red }", encoding="utf-8")
        self.workspace.open(str(other), "h1 { color: red }", other)
        self.notes.delete_note()
        self.assertTrue(other.exists())
        self.assertIn("outside the project", self.sidebar.errors[0])

    def test_pin_is_for_notes(self):
        self.new("school")
        self.notes.toggle_pin()
        self.assertIn("Only notes", self.sidebar.errors[0])

    # ---------- suggestions, export ----------
    def test_style_notes_are_suggested(self):
        self.store.write("Look", BLOCK)
        self.new("school")
        self.notes.open("Lesson")
        self.assertEqual(self.editor.known_styles().files[:2], ("school", "Look"))
        self.notes.open("Look")
        self.assertNotIn("Look", self.editor.known_styles().files)     # not in itself

    def test_export_writes_the_examples(self):
        self.new("school")
        said = {}

        class Exporter:
            label, extension = "Web page", ".html"

            def export(self, title, text, folder, path):
                said.update(title=title, text=text)
        self.window.ask_export_path = lambda *words: self.folder / "x.html"
        ExportPresenter(self.workspace, self.store, self.window, {"html": Exporter()}).export("html")
        self.assertEqual(said["title"], "school")
        self.assertIn("# A big heading", said["text"])


@unittest.skipIf(ROOT is None, "needs a screen")
class SidebarStylesTest(unittest.TestCase):

    def test_the_group_its_button_and_a_click(self):
        from marklatex.models.note_store import StyleInfo
        from marklatex.views.sidebar import Sidebar
        sidebar = Sidebar(ROOT)
        self.addCleanup(sidebar.destroy)
        opened = []

        class Presenter:
            open_style = staticmethod(opened.append)
            new_style = staticmethod(lambda: opened.append("new"))
        sidebar.presenter = Presenter
        style = StyleInfo("school", Path("/notes/school.style"))
        sidebar.show_folder("Book")
        sidebar.show_notes([], [], [style])
        self.assertEqual(sidebar.count.cget("text"), "0 notes  ·  1 style")
        sidebar.buttons[style.key].invoke()
        sidebar.style_button.invoke()
        self.assertEqual(opened, [style, "new"])
        sidebar.select(style.key)
        sidebar.show_notes([], [], None)                           # a tag is chosen: no group
        self.assertEqual(sidebar.buttons, {})


if __name__ == "__main__":
    unittest.main()
