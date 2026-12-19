from dataclasses import replace

from markdown_notes.markup.note import read_note
from markdown_notes.markup.parser import is_web_address
from markdown_notes.markup.rich_text import NOTE_LINK, Table, backlink_runs, block_runs
from markdown_notes.models.note_index import NoteIndex, current_texts
from markdown_notes.models.settings import clamp_split

PREVIEW_DELAY = 300            # milliseconds: wait for a pause in typing


class PreviewPresenter:
    """Keeps the preview in step with the note you are editing."""

    def __init__(self, workspace, store, settings, preview, window, notes):
        self.workspace = workspace
        self.store = store
        self.notes = notes                              # the NotesPresenter opens [[links]]
        self.backlinks = []
        self.settings = settings
        self.preview = preview
        self.window = window
        self.job = None
        workspace.subscribe(self.on_workspace_event)

    def start(self):
        self.window.show_preview(self.settings.show_preview)
        self.window.set_split(self.settings.split)

    def split_changed(self, split):
        """The bar between the editor and the preview was dragged (or double-clicked)."""
        self.settings.split = clamp_split(split)
        self.settings.save()
        self.window.set_split(self.settings.split)

    def on_workspace_event(self, event, document):
        if event in ("activated", "renamed"):
            self.find_backlinks()                       # not while typing: it reads every note
            self.refresh()                              # a new tab: show it straight away
        elif event == "changed":
            if self.job is not None:                    # typing: wait for a pause
                self.window.cancel(self.job)
            self.job = self.window.schedule(PREVIEW_DELAY, self.refresh)

    def refresh(self):
        self.job = None
        if not self.settings.show_preview:
            return                                      # hidden: don't do the work
        document = self.workspace.active
        if document is None:
            self.preview.clear()
        else:
            folder = document.path.parent if document.path else self.store.folder
            note = read_note(document.text, document.name)          # (read once)
            self.preview.set_note_fonts(note.settings.get("font", "").strip(),
                                        note.settings.get("khmer-font", "").strip(), folder)
            runs = [self.with_full_path(run, folder) for run in block_runs(note.blocks)]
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
        """Ctrl+P: show or hide the preview."""
        self.settings.show_preview = not self.settings.show_preview
        self.settings.save()
        self.window.show_preview(self.settings.show_preview)
        self.refresh()

    def link_clicked(self, target):
        if target.startswith(NOTE_LINK):
            self.notes.open_link(target[len(NOTE_LINK):])
        elif target.startswith(("http://", "https://")):
            self.preview.open_url(target)
        else:
            self.window.show_error(f"Can't open this link: {target}")
