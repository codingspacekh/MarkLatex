from markdown_notes.models.note_index import current_texts
from markdown_notes.models.search import SearchError, search

SEARCH_DELAY = 300


class SearchPresenter:
    """The Search panel: search while you type, then jump to a result."""

    def __init__(self, store, workspace, panel, notes, editor_view, window):
        self.store = store
        self.workspace = workspace
        self.panel = panel
        self.notes = notes                  # the NotesPresenter, which knows how to open a note
        self.editor_view = editor_view
        self.window = window
        self.job = None

    def query_changed(self):
        """Called on every key press in the search box: wait for a pause."""
        if self.job is not None:
            self.window.cancel(self.job)
        self.job = self.window.schedule(SEARCH_DELAY, self.run_search)

    def run_search(self):
        self.job = None
        query, use_regex = self.panel.get_query()
        try:
            results = search(current_texts(self.store, self.workspace), query, use_regex)
        except SearchError as error:
            self.panel.show_results([])         # don't leave old results that don't match
            self.panel.show_message(str(error))
            return
        self.panel.show_results(results)
        if query.strip():
            count = len(results)
            self.panel.show_message(f"{count} match{'es' if count != 1 else ''}")
        else:
            self.panel.show_message("")

    def result_clicked(self, match):
        self.notes.open(match.note)
        if self.workspace.active and self.workspace.active.name == match.note:
            self.editor_view.show_match(match.line_number, match.start, match.end)
