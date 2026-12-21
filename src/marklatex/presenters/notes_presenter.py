from marklatex.models.note_index import NoteIndex, current_texts
from marklatex.models.note_store import NoteError, check_name
from marklatex.models.starter_notes import FIRST_GUIDE, add_guides, add_sample, samples


class NotesPresenter:
    """Looks after the list of notes: open, new, rename, delete, change folder.

    It talks to two models (the store and the workspace) and one view, the sidebar.
    It never creates a widget itself, so a test can hand it a pretend sidebar.
    It asks the editor presenter to deal with unsaved notes before changing folder.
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
        pinned = set(self.settings.pinned)
        # sorted() keeps the A-Z order inside each group, so: pinned first, then the rest
        notes = sorted(notes, key=lambda note: note.name not in pinned)
        self.sidebar.show_folder(self.store.folder.name)
        self.sidebar.show_tags(tags, self.tag)
        self.sidebar.show_notes(notes, pinned)
        self.sidebar.select(self.current)

    def note_on_screen(self, action, done):
        """The name of the note on screen, or None after telling the user why not.
        Like note_on_screen("rename", "renamed")."""
        document = self.workspace.active
        if document is None:
            self.sidebar.show_error(f"Choose a note to {action} first.")
            return None
        if document.is_file:
            self.sidebar.show_error(f'"{document.title}" is a file from outside your notes folder. '
                                    f"Only notes can be {done} here.")
            return None
        return document.name

    def toggle_pin(self):
        name = self.note_on_screen("pin", "pinned")
        if name is None:
            return
        if name in self.settings.pinned:
            self.settings.pinned.remove(name)
        else:
            self.settings.pinned.append(name)
        self.settings.save()
        self.refresh()

    def forget_pin(self, old, new=None):
        """A pinned note was renamed (new) or deleted (None)."""
        if old in self.settings.pinned:
            self.settings.pinned.remove(old)
            if new:
                self.settings.pinned.append(new)
            self.settings.save()

    def tag_chosen(self, tag):
        """The tag menu: a tag, or None for all notes."""
        self.tag = tag
        self.refresh()

    def open_link(self, name):
        """A [[link]] was clicked. Open that note, or offer to make it."""
        real_name = self.store.find_name(name)
        if real_name is not None:
            self.open(real_name)
            return
        if self.sidebar.confirm(f'There is no note called "{name}" yet. Make it now?'):
            self.create_and_open(name)

    def open_guides(self):
        """The ? button: put in any cheat sheet the folder doesn't have (never over a
        note), then open the first one."""
        try:
            added = add_guides(self.store)
        except OSError as error:
            self.sidebar.show_error(f"Could not add the cheat sheets: {error}")
            return
        if added:
            self.refresh()
        self.open(FIRST_GUIDE)

    def open_sample(self, name):
        """A sample in the Samples tab was clicked: open its copy among the notes,
        copying it in the first time. The copy is the user's to change; the sample
        itself stays as it came, so it can be copied again after the copy is deleted."""
        try:
            note, copied = add_sample(self.store, name)
        except OSError as error:
            self.sidebar.show_error(f'Could not copy the sample "{name}": {error}')
            return
        if copied:
            self.refresh()
        self.open(note)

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
        name = self.sidebar.ask_name("New note", self.store.unique_name())
        if name is not None:                   # None means Cancel
            self.create_and_open(name)

    def create_and_open(self, name):
        """Make a note that starts with its name as a heading, then open it."""
        try:
            name = check_name(name)            # tidy it first, so the heading matches the name
            self.store.create(name, f"# {name}\n\n")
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

    def change_folder(self):
        folder = self.sidebar.ask_folder()
        if not folder:
            return
        if not self.editor.close_all():        # saves or asks about unsaved notes
            return
        try:
            self.store.use_folder(folder)      # the editor shares this store, so it moves too
        except OSError as error:
            self.sidebar.show_error(f"Couldn't use that folder: {error}")
            return
        self.settings.notes_folder = str(folder)
        self.settings.save()                   # remember it next time
        self.refresh()
