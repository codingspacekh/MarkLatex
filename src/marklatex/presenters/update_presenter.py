"""New versions, as in OneEditor and MicroLab: MarkLatex looks a little after it opens
and every 6 hours. A new version is only said ("MarkLatex 1.0.1 is out") unless
"Download updates by itself" is on. Nothing goes in while MarkLatex is open: it goes
in with Restart and update, or when MarkLatex is next closed. It never restarts by
itself, and notes are never touched.

The installed app does all of it; run from its code (python -m marklatex) it only
says how to update (git pull).
"""
from dataclasses import dataclass, field

from marklatex import __version__
from marklatex.models import installing, updates

INSTALLED_ONLY = ("Updates come with the installed MarkLatex. This copy runs from its code: "
                  "git pull brings the newest.")


@dataclass
class UpdateState:
    status: str = "idle"      # idle, checking, latest, available, downloading, ready, manual,
                              # error, updated (once, after an update), off (run from its code)
    version: str = ""         # the new version (or the one just updated to)
    notes: list[str] = field(default_factory=list)
    percent: int = 0          # how much is downloaded
    message: str = ""         # what went wrong, or where the .dmg is

    def text(self) -> str:
        """The line in the status bar ("" shows nothing there)."""
        return {
            "available": f"MarkLatex {self.version} is out.",
            "downloading": f"Downloading MarkLatex {self.version}: {self.percent}%",
            "ready": f"MarkLatex {self.version} is ready.",
            "manual": f"MarkLatex {self.version} is in Downloads: open it, and drag MarkLatex "
                      "into Applications.",
            "updated": f"Updated to MarkLatex {self.version}.",
        }.get(self.status, "")

    def dialog_text(self) -> str:
        """The words in Check for Updates."""
        return {
            "off": INSTALLED_ONLY,
            "error": self.message,
            "checking": "Looking for a new version…",
            "latest": "You have the newest version.",
            "updated": "You have the newest version.",
        }.get(self.status) or self.text()


class UpdatePresenter:
    def __init__(self, settings, view, background, quit_app, on=None, key=None):
        self.settings = settings
        self.view = view                       # an UpdatesView
        self.background = background           # runs the internet on another thread
        self.quit_app = quit_app               # closes MarkLatex (asking to save first)
        self.on = installing.frozen() if on is None else on
        self.key = updates.platform_key() if key is None else key
        self.state = UpdateState("idle" if self.on and self.key else "off")
        self.release = None                    # the newest updates.Release, once found
        self.prepared = None                   # an installing.Prepared, once downloaded
        self.reopen = False                    # Restart and update: open again afterwards
        self.manual = False                    # the user asked (Check for Updates)

    # ---------- the app
    def start(self):
        """After the window is up: say "Updated to ..." once after an update, and start
        looking."""
        last = self.settings.last_version
        if last != __version__:
            if last and updates.is_newer(__version__, last):
                self.show(UpdateState("updated", __version__, updates.whats_new(__version__)))
            self.settings.last_version = __version__
            self.settings.save()
        if self.state.status != "off":
            self.view.schedule(updates.FIRST_LOOK, self.every_while)

    def every_while(self):
        self.look()
        self.view.schedule(updates.EVERY, self.every_while)

    def finish(self):
        """MarkLatex has closed: a downloaded version goes in now."""
        if self.state.status == "ready" and self.prepared is not None:
            installing.install_after_quit(self.prepared, self.reopen)

    # ---------- what the user does
    def check_now(self):
        """Help ▸ Check for Updates…: the dialog, and a look straight away."""
        self.view.show_update_dialog(__version__, self.state, self.settings.update_by_itself, self)
        if self.state.status == "off":
            return
        self.manual = True
        self.look()

    def set_by_itself(self, on):
        self.settings.update_by_itself = bool(on)
        self.settings.save()
        if on and self.state.status == "available":
            self.download()

    def download(self):
        if self.release is None or self.state.status in ("downloading", "ready"):
            return
        if self.release_file() is None:            # nothing for this computer: the page
            self.view.open_url(f"{updates.releases()}/latest")
            return
        self.show(UpdateState("downloading", self.release.version, self.release.notes))
        self.background.run(self.fetch, self.downloaded, progress=self.progress)

    def restart(self):
        """Restart and update."""
        self.reopen = True
        self.quit_app()

    def later(self):
        """Later: the note goes; the version still goes in when MarkLatex closes."""
        self.view.show_update(UpdateState())

    def whats_new(self):
        self.view.show_whats_new(self.state.version, self.state.notes)

    def show_download(self):
        """The .dmg, in the Finder."""
        if self.state.status == "manual":
            installing.show_in_folder(installing.user_downloads() / self.state.message)

    # ---------- looking and fetching
    def look(self):
        if self.state.status in ("checking", "downloading", "ready", "manual", "off"):
            self.show(self.state)
            return
        self.show(UpdateState("checking"))
        self.background.run(lambda report: updates.fetch_release(), self.looked)

    def looked(self, release, error):
        manual, self.manual = self.manual, False
        if error is not None:
            # Said only when asked: without the internet, it just looks again later.
            said = UpdateState("error", message=updates.friendly_error(error))
            self.show(said if manual else UpdateState())
            return
        if not updates.is_newer(release.version):
            self.show(UpdateState("latest") if manual else UpdateState())
            return
        self.release = release
        self.show(UpdateState("available", release.version, release.notes))
        if self.settings.update_by_itself:
            self.download()

    def release_file(self):
        if self.release is None or self.key is None:
            return None
        return self.release.files.get(self.key)

    def fetch(self, report):
        """On the other thread: fetch this computer's file, and make it ready."""
        release, download = self.release, self.release_file()
        path = updates.fetch_file(updates.file_url(release.version, download.name), download,
                                  installing.downloads_folder(), report)
        if self.key.startswith("windows"):
            return installing.Prepared("windows", path)
        app = installing.running_app()
        prepared = installing.prepare_mac(path, app) if app is not None else None
        if prepared is not None:
            return prepared
        dmg = release.files.get(f"{self.key}-dmg")       # it can't go in by itself: the .dmg,
        if dmg is None:                                  # in Downloads, to drag in
            raise updates.DownloadError("This Mac can't put the update in by itself. "
                                        "Download it from the MarkLatex website.")
        updates.fetch_file(updates.file_url(release.version, dmg.name), dmg,
                           installing.user_downloads(), report)
        return dmg.name

    def progress(self, percent):
        if self.state.status == "downloading":
            self.state.percent = percent
            self.show(self.state)

    def downloaded(self, prepared, error):
        version, notes = self.release.version, self.release.notes
        if error is not None:
            self.show(UpdateState("error", version, notes, message=updates.friendly_error(error)))
            return
        if isinstance(prepared, str):                    # the .dmg's name
            self.show(UpdateState("manual", version, notes, message=prepared))
            return
        self.prepared = prepared
        self.show(UpdateState("ready", version, notes))

    def show(self, state):
        self.state = state
        self.view.show_update(state)
