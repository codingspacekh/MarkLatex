from dataclasses import replace

from marklatex.markup.note import read_note
from marklatex.markup.parser import is_web_address
from marklatex.markup.rich_text import NOTE_LINK, Table, backlink_runs, block_runs, problem_runs
from marklatex.markup.spacing import spacing
from marklatex.markup.style_page import FENCE, named_problems
from marklatex.models.note_index import NoteIndex, current_texts
from marklatex.models.settings import clamp_split
from marklatex.presenters.later import Later

PREVIEW_DELAY = 300            # milliseconds: wait for a pause in typing


class PreviewPresenter:
    """Keeps the preview in step with the note you are editing.

    As in VS Code, a note or file opens with only its Markdown: a long one with many
    formulas and drawings opens at once. The Preview button (Ctrl+P) shows its preview,
    and each tab remembers whether its preview is shown."""

    def __init__(self, workspace, store, settings, preview, window, notes):
        self.workspace = workspace
        self.store = store
        self.notes = notes                              # the NotesPresenter opens [[links]]
        self.backlinks = []
        self.settings = settings
        self.preview = preview
        self.window = window
        self.waiting = Later(window, PREVIEW_DELAY, self.refresh)
        workspace.subscribe(self.on_workspace_event)

    def start(self):
        self.window.show_preview(False)
        self.window.set_split(self.settings.split)

    def split_changed(self, split):
        """The bar between the editor and the preview was dragged (or double-clicked)."""
        self.settings.split = clamp_split(split)
        self.settings.save()
        self.window.set_split(self.settings.split)

    def on_workspace_event(self, event, document):
        if event in ("activated", "renamed"):
            self.waiting.stop()
            shown = self.showing()
            self.window.show_preview(shown)             # this tab's own: on or off
            if shown:
                self.find_backlinks()                   # not while typing: it reads every note
                self.waiting.now()                      # a new tab: show it straight away
            elif self.workspace.active is None:
                self.preview.clear()                    # the last tab was closed
        elif event == "changed" and self.showing():
            self.waiting.start()                        # typing: wait for a pause
        elif event == "saved" and document is not self.workspace.active and self.showing() \
                and (document.is_style or FENCE in document.text):
            self.waiting.start()                        # a style in another tab: this note may use it

    def showing(self):
        """Whether the tab you are looking at has its preview shown."""
        document = self.workspace.active
        return document is not None and document.previewing

    def refresh(self):
        if not self.showing():
            return                                      # hidden: don't do the work
        document = self.workspace.active
        folder = document.path.parent if document.path else self.store.folder
        note = read_note(document.page, document.name, folder)      # (read once)
        self.preview.set_note_fonts(note.settings.get("font", "").strip(),
                                    note.settings.get("khmer-font", "").strip(), folder,
                                    note.settings.get("heading-font", "").strip())
        self.preview.set_spacing(spacing(note.settings))
        self.preview.set_text_color(note.settings.get("text-color", ""))
        runs = [self.with_full_path(run, folder) for run in block_runs(note.blocks)]
        runs = problem_runs(named_problems(note.problems, document.title) if document.is_style
                            else note.problems) + runs        # what its style (style: school) has wrong
        self.preview.show_runs(runs + backlink_runs(self.backlinks))

    def find_backlinks(self):
        document = self.workspace.active
        if document is None or document.is_file:
            self.backlinks = []                         # [[links]] point at notes, not files
        else:
            index = NoteIndex(current_texts(self.store, self.workspace))
            self.backlinks = index.backlinks(document.name)

    def with_full_path(self, run, folder):
        """A note says "images/cat.png". The view needs to know which folder that is in:
        the notes folder for a note, the file's own folder for a file."""
        if isinstance(run, Table):                      # a table can have pictures too
            return run.map_runs(lambda inside: self.with_full_path(inside, folder))
        if "image" in run.tags and not is_web_address(run.target):
            return replace(run, target=str(folder / run.target))
        return run

    def toggle(self):
        """The Preview button or Ctrl+P: show or hide this tab's preview."""
        document = self.workspace.active
        if document is None:
            return
        document.previewing = not document.previewing
        self.window.show_preview(document.previewing)
        if document.previewing:
            self.find_backlinks()
            self.refresh()

    def link_clicked(self, target):
        if target.startswith(NOTE_LINK):
            self.notes.open_link(target[len(NOTE_LINK):])
        elif target.startswith(("http://", "https://")):
            self.preview.open_url(target)
        else:
            self.window.show_error(f"Can't open this link: {target}")
