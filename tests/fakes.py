"""Pretend views for testing presenters. They remember what they were told,
and give back answers that the test sets up in advance. No windows appear."""


class FakeSidebar:
    def __init__(self):
        self.notes = []
        self.selected = None
        self.folder = None
        self.errors = []
        self.names_to_type = []          # answers for ask_name, used in order
        self.confirm_answer = True
        self.folder_to_pick = None

    def show_folder(self, name):
        self.folder = name

    def show_notes(self, notes, pinned=(), styles=None):
        self.notes = [note.name for note in notes]
        self.styles = None if styles is None else [style.label for style in styles]
        self.style_infos = styles
        self.pinned = set(pinned)

    def show_tags(self, tag_counts, selected):
        self.tags = tag_counts
        self.selected_tag = selected

    def show_samples(self, samples):
        self.samples = [sample.name for sample in samples]

    def select(self, name):
        self.selected = name

    def set_visible(self, visible):
        self.visible = visible

    def show_search(self):
        self.searching = True

    def ask_name(self, title, initial, label="Note name:"):
        self.offered_name = initial
        return self.names_to_type.pop(0) if self.names_to_type else None

    def confirm(self, question, action="Yes"):
        self.question = question
        self.action = action
        return self.confirm_answer

    def show_error(self, message):
        self.errors.append(message)

    def ask_folder(self):
        return self.folder_to_pick

    def show_project_menu(self, items):
        self.project_menu = [item and item[0] for item in items]
        self.project_menu_actions = {item[0]: item[1] for item in items if item}


class FakeTabs:
    def __init__(self):
        self.names = []
        self.labels = {}                 # name -> what the tab shows
        self.selected = None
        self.dirty = set()

    def add_tab(self, name, label=None):
        self.names.append(name)
        self.labels[name] = label or name

    def remove_tab(self, name):
        self.names.remove(name)
        self.dirty.discard(name)

    def rebuild(self, tabs, dirty_names):
        self.names, self.dirty = [name for name, _ in tabs], set(dirty_names)
        self.labels = dict(tabs)

    def select(self, name):
        self.selected = name

    def set_dirty(self, name, dirty):
        (self.dirty.add if dirty else self.dirty.discard)(name)


class FakeEditor:
    def __init__(self):
        self.text = None
        self.selection = (0, 0)
        self.presenter = None

    def show_text(self, text):
        self.text = text

    def get_selection(self):
        return (self.text, *self.selection)

    def show_highlights(self, spans):
        self.highlights = spans

    def apply_change(self, change):
        """Like the real editor: change the text, then report it to the presenter."""
        self.text = self.text[:change.start] + change.new_text + self.text[change.end:]
        self.selection = change.select
        self.presenter.text_changed(self.text)

    def set_read_only(self, read_only):
        self.read_only = read_only

    def clear(self):
        self.text = None


class FakeSearchPanel:
    def __init__(self):
        self.query = ""
        self.results, self.message = None, ""

    def get_query(self):
        return self.query

    def show_results(self, matches):
        self.results = matches

    def show_message(self, text):
        self.message = text


class FakeNotesPresenter:
    """The NotesPresenter, which the search and the preview use to open notes."""
    def __init__(self, workspace=None):
        self.workspace = workspace
        self.links = []

    def open(self, name):
        self.workspace.open(name, "")

    def open_link(self, name):
        self.links.append(name)


class FakePreview:
    def __init__(self):
        self.runs = None
        self.opened = []

    def show_runs(self, runs):
        self.runs = runs

    def set_note_fonts(self, font, khmer_font, folder, heading_font=""):
        self.note_fonts = (font, khmer_font)

    def set_spacing(self, spacing):
        self.spacing = spacing

    def set_text_color(self, color):
        self.text_color = color

    def clear(self):
        self.runs = None

    def open_url(self, url):
        self.opened.append(url)


class FakeWindow:
    def __init__(self):
        self.title = ""
        self.errors = []
        self.status = ""
        self.jobs = {}                   # id -> function, waiting to run
        self.save_answers = []           # answers for ask_save, used in order
        self.asked_about = []
        self.closed = False
        self.image_to_pick = None
        self.file_to_open = None
        self.latex_to_import = None
        self.export_path = None
        self.counts = ""
        self.folder_to_pick = None
        self.new_project = None          # what ask_new_project answers: (name, where, kind)
        self.confirm_answer = True
        self.welcome = None              # the WelcomePage on show, or None
        self.read_only = (False, False)

    def ask_folder(self):
        return self.folder_to_pick

    def ask_new_project(self, folder, kinds):
        self.offered_folder, self.kinds = folder, kinds
        return self.new_project

    def confirm(self, question, action="Yes"):
        self.question = question
        return self.confirm_answer

    def show_welcome(self, page, presenter):
        self.welcome = page

    def hide_welcome(self):
        self.welcome = None

    def show_read_only(self, read_only, can_copy):
        self.read_only = (read_only, can_copy)

    def show_status(self, text):
        self.status = text

    def show_counts(self, text):
        self.counts = text

    def ask_export_path(self, name, label, extension):
        return self.export_path

    def ask_image(self):
        return self.image_to_pick

    def ask_markdown_file(self):
        return self.file_to_open

    def ask_latex_file(self):
        return self.latex_to_import

    def show_preview(self, visible):
        self.preview_visible = visible

    def set_split(self, split):
        self.split = split

    def schedule(self, milliseconds, function):
        job = f"job{len(self.jobs)}-{id(function)}"
        self.jobs[job] = function
        return job

    def cancel(self, job):
        del self.jobs[job]

    def run_jobs(self):
        """Pretend the time has passed."""
        jobs, self.jobs = self.jobs, {}
        for function in jobs.values():
            function()

    def show_info(self, title, message):
        self.info, self.info_text = title, message

    def show_update(self, state):
        self.updates = getattr(self, "updates", []) + [state]

    def show_update_dialog(self, current, state, by_itself, presenter):
        self.update_dialog = (current, state.status, by_itself)

    def show_whats_new(self, version, notes):
        self.whats_new = (version, notes)

    def open_url(self, url):
        self.opened = url

    def show_history(self, name, versions, presenter):
        self.history_shown = versions

    def show_settings(self, settings, presenter):
        self.settings_shown = True

    def hide_settings(self):
        self.settings_shown = False

    def apply_appearance(self, mode):
        self.appearance = mode

    def apply_font_size(self, size):
        self.font_size = size

    def apply_preview_font(self, family):
        self.preview_font = family

    def apply_editor_helpers(self, line_numbers, suggestions):
        self.editor_helpers = (line_numbers, suggestions)

    def ask_save(self, name):
        self.asked_about.append(name)
        return self.save_answers.pop(0)

    def close(self):
        self.closed = True

    def show_title(self, name, dirty):
        self.title = f"{'● ' if dirty else ''}{name}"

    def show_error(self, message):
        self.errors.append(message)
