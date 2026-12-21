from datetime import datetime

from marklatex.models.search import edited, find_notes
from marklatex.presenters.later import Later

SEARCH_DELAY = 150


class SearchPresenter:
    """The Search panel: find a note by its name while you type, then open it."""

    def __init__(self, store, panel, notes, window):
        self.store = store
        self.panel = panel
        self.notes = notes                  # the NotesPresenter, which knows how to open a note
        self.window = window
        self.found = []
        self.waiting = Later(window, SEARCH_DELAY, self.run_search)

    def query_changed(self):
        """Called on every key press in the search box: wait for a pause."""
        self.waiting.start()

    def run_search(self):
        query = self.panel.get_query()
        self.found = find_notes(self.store.list_notes(), query)
        now = datetime.now()
        self.panel.show_results([(note.name, f"edited {edited(note.modified, now)}") for note in self.found])
        if query.strip():
            count = len(self.found)
            self.panel.show_message(f"{count} note{'s' if count != 1 else ''}" if count else
                                    "No note has that name")
        else:
            self.panel.show_message("")

    def result_clicked(self, name):
        self.notes.open(name)

    def open_first(self):
        """Enter in the search box: the first note found (searching now, if still waiting)."""
        self.run_search()
        if self.found:
            self.result_clicked(self.found[0].name)
