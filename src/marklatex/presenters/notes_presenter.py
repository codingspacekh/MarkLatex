from marklatex.models.note_index import NoteIndex, current_texts
from marklatex.models.note_store import NO_PROJECT, NoteError, check_name, read_text_file
from marklatex.models.starter_notes import FIRST_GUIDE, guide_path, sample_path, samples


class NotesPresenter:
    """Looks after the list of the project's notes: open, new, rename, delete, pin,
    and the app's own cheat sheets and samples, which open read-only.

    It talks to two models (the store and the workspace) and one view, the sidebar.
    It never creates a widget itself, so a test can hand it a pretend sidebar.
    (Opening, closing and making projects is the ProjectsPresenter's.)
    """

    def __init__(self, store, history, settings, workspace, sidebar, editor):
        self.store = store
        self.history = history
        self.settings = settings
        self.workspace = workspace
        self.sidebar = sidebar
        self.editor = editor
        self.tag = None                        # show only notes with this tag (None = all)
        workspace.subscribe(self.on_workspace_event)

    @property
    def current(self):
        """The name of the note on screen, or None."""
        return self.workspace.active.name if self.workspace.active else None

    def on_workspace_event(self, event, document):
        if event in ("activated", "renamed"):
            self.sidebar.select(self.current)       # highlight the note whose tab is showing
        elif event == "saved":
            self.refresh()                          # the note's tags may have changed

    def start(self):
        self.sidebar.set_visible(self.settings.show_sidebar)
        self.sidebar.show_samples(samples())
        self.refresh()

    def toggle_sidebar(self):
        """Ctrl+\\: hide the list of notes for more room to write, or show it again."""
        self.settings.show_sidebar = not self.settings.show_sidebar
        self.settings.save()
        self.sidebar.set_visible(self.settings.show_sidebar)

    def search(self):
        """Ctrl+F: find a note by its name. Search lives in the sidebar, so a hidden
        sidebar comes back first."""
        if not self.settings.show_sidebar:
            self.toggle_sidebar()
        self.sidebar.show_search()

    def refresh(self):
        notes = self.store.list_notes()
        index = NoteIndex(current_texts(self.store, self.workspace))
        tags = index.tag_counts()
        if self.tag not in dict(tags):
            self.tag = None                         # nobody uses that tag any more
        if self.tag:
            with_tag = index.notes_with_tag(self.tag)
            notes = [note for note in notes if note.name in with_tag]
        pinned = set(self.pinned)
        # sorted() keeps the A-Z order inside each group, so: pinned first, then the rest
        notes = sorted(notes, key=lambda note: note.name not in pinned)
        self.sidebar.show_folder(self.store.folder.name if self.store.is_open else None)
        self.sidebar.show_tags(tags, self.tag)
        self.sidebar.show_notes(notes, pinned)
        self.sidebar.select(self.current)

    @property
    def pinned(self):
        """The open project's pinned notes (a list in the settings: change it, then save)."""
        return self.settings.pins_of(self.store.folder) if self.store.is_open else []

    def note_on_screen(self, action, done):
        """The name of the note on screen, or None after telling the user why not.
        Like note_on_screen("rename", "renamed")."""
        document = self.workspace.active
        if document is None:
            self.sidebar.show_error(f"Choose a note to {action} first.")
            return None
        if document.read_only:
            self.sidebar.show_error(f'"{document.title}" comes with the app, so it can\'t be {done}. '
                                    "Copy it into your project first.")
            return None
        if document.is_file:
            self.sidebar.show_error(f'"{document.title}" is a file from outside the project. '
                                    f"Only the project's notes can be {done} here.")
            return None
        return document.name

    def toggle_pin(self):
        name = self.note_on_screen("pin", "pinned")
        if name is None:
            return
        if name in self.pinned:
            self.pinned.remove(name)
        else:
            self.pinned.append(name)
        self.settings.save()
        self.refresh()

    def forget_pin(self, old, new=None):
        """A pinned note was renamed (new) or deleted (None)."""
        if old in self.pinned:
            self.pinned.remove(old)
            if new:
                self.pinned.append(new)
            self.settings.save()

    def tag_chosen(self, tag):
        """The tag menu: a tag, or None for all notes."""
        self.tag = tag
        self.refresh()

    def open_link(self, name):
        """A [[link]] was clicked. Open that note, or the cheat sheet of that name, or
        offer to make the note."""
        real_name = self.store.find_name(name)
        if real_name is not None:
            self.open(real_name)
            return
        if (guide := guide_path(name)) is not None:
            self.open_read_only(guide)
            return
        if not self.store.is_open:
            self.sidebar.show_error(f'There is no note called "{name}": open its project first.')
            return
        if self.sidebar.confirm(f'There is no note called "{name}" yet. Make it now?'):
            self.create_and_open(name)

    def open_guides(self):
        """The ? button: the first cheat sheet, from the app (read-only)."""
        self.open_read_only(guide_path(FIRST_GUIDE))

    def open_sample(self, name):
        """A sample in the Samples tab was clicked: open it from the app, read-only.
        Copy into this project makes it the user's to change."""
        self.open_read_only(sample_path(name))

    def open_read_only(self, path):
        """One of the app's own notes, in a tab of its own: shown, never saved."""
        name = str(path)                       # a full path: never the name of a note
        if self.workspace.find(name) is None:
            try:
                text = read_text_file(path, path.stem)
            except NoteError as error:
                self.sidebar.show_error(str(error))
                return
            self.workspace.open(name, text, path, read_only=True)
        else:
            self.workspace.activate(name)

    def copy_into_project(self):
        """The read-only note on screen, copied into the project as a note of its own
        (under a free name), and opened in its place."""
        document = self.workspace.active
        if document is None or not document.read_only:
            return
        try:
            name = self.store.unique_name(document.title)
            self.store.create(name, document.text)
        except (NoteError, OSError) as error:
            self.sidebar.show_error(str(error))
            return
        self.workspace.close(document.name)
        self.refresh()
        self.open(name)

    def open(self, name):
        if self.workspace.find(name) is not None:
            self.workspace.activate(name)      # already open: keep what is in the tab
            return
        try:
            text = self.store.read(name)
        except NoteError as error:
            self.sidebar.show_error(str(error))
            self.refresh()                     # the file may have been deleted outside the app
            return
        self.workspace.open(name, text)

    # ---------- the sidebar buttons ----------
    def new_note(self):
        if not self.store.is_open:
            self.sidebar.show_error(NO_PROJECT)
            return
        self.create_and_open(self.store.unique_name(), heading=False)   # Untitled, Untitled 2 ...: empty

    def create_and_open(self, name, heading=True):
        """Make a note, then open it. heading: it starts with its name as a heading (a
        note made from a [[link]]); a new note starts empty."""
        try:
            name = check_name(name)            # tidy it first, so the heading matches the name
            self.store.create(name, f"# {name}\n\n" if heading else "")
        except (NoteError, OSError) as error:
            self.sidebar.show_error(str(error))
            return
        self.refresh()
        self.open(name)

    def rename_note(self):
        old = self.note_on_screen("rename", "renamed")
        if old is None:
            return
        name = self.sidebar.ask_name("Rename note", old)
        if name is None:
            return
        try:
            name = self.store.rename(old, name)
        except (NoteError, OSError) as error:
            self.sidebar.show_error(str(error))
            self.refresh()                     # it may have been deleted outside the app
            return
        self.workspace.rename(old, name)       # the open tab gets the new name too
        self.history.rename(old, name)
        self.forget_pin(old, name)
        self.refresh()

    def delete_note(self):
        name = self.note_on_screen("delete", "deleted")
        if name is None:
            return
        if not self.sidebar.confirm(f'Delete "{name}"? This can\'t be undone.', action="Delete"):
            return
        try:
            self.store.delete(name)
        except NoteError:
            pass                               # already deleted outside the app: just tidy up
        except OSError as error:
            self.sidebar.show_error(f'Couldn\'t delete "{name}": {error}')
            return                             # keep the tab open, so nothing is lost
        self.workspace.close(name)
        self.history.delete(name)
        self.forget_pin(name)
        self.refresh()
