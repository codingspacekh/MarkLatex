"""New versions (models/updates.py, models/installing.py, presenters/update_presenter.py),
About and the licences (about.py), the release tools, and the move to ~/MarkLatex."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

from marklatex import __version__, about, config
from marklatex.models import installing, updates
from marklatex.models.settings import Settings
from marklatex.presenters.update_presenter import UpdatePresenter, UpdateState
from tests.fakes import FakeWindow

ROOT = Path(__file__).resolve().parent.parent
SHA = "a" * 64


def feed(version="9.0.0", **files):
    entries = {key: {"name": name, "sha256": SHA, "size": 10} for key, name in files.items()}
    return json.dumps({"version": version, "notes": ["New things"], "files": entries})


class VersionTest(unittest.TestCase):

    def test_numbers_not_letters(self):
        self.assertTrue(updates.is_newer("1.10.0", "1.9.2"))
        self.assertFalse(updates.is_newer("1.0", "1.0.0"))
        self.assertFalse(updates.is_newer("v1.0.0", "1.0.0"))
        self.assertTrue(updates.is_newer("2.0.0-beta", "1.9"))
        with self.assertRaises(ValueError):
            updates.version_key("latest")

    def test_this_version_has_notes(self):
        self.assertTrue(updates.whats_new(__version__))       # the build refuses it otherwise


class FeedTest(unittest.TestCase):

    def test_read(self):
        release = updates.read_feed(feed(**{"windows-x64": "MarkLatex-Setup-9.0.0.exe"}))
        self.assertEqual(release.version, "9.0.0")
        self.assertEqual(release.notes, ["New things"])
        self.assertEqual(release.files["windows-x64"], updates.Download("MarkLatex-Setup-9.0.0.exe", SHA, 10))

    def test_a_name_cannot_lead_out_of_the_folder(self):
        release = updates.read_feed(feed(**{"mac-x64": "../../evil.zip", "mac-arm64": "fine.zip"}))
        self.assertEqual(sorted(release.files), ["mac-arm64"])

    def test_not_a_feed(self):
        for text in ("[]", '{"notes": []}', '{"version": "soon"}', "not json"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                updates.read_feed(text)

    def test_platforms(self):
        self.assertEqual(updates.platform_key("win32", "AMD64"), "windows-x64")
        self.assertEqual(updates.platform_key("darwin", "arm64"), "mac-arm64")
        self.assertEqual(updates.platform_key("darwin", "x86_64"), "mac-x64")
        self.assertIsNone(updates.platform_key("linux", "x86_64"))

    def test_addresses(self):
        self.assertEqual(updates.feed_url(), "https://github.com/codingspacekh/MarkLatex/releases/latest/download/latest.json")
        self.assertEqual(updates.file_url("1.2.0", "a.zip"),
                         "https://github.com/codingspacekh/MarkLatex/releases/download/v1.2.0/a.zip")
        with mock.patch.dict(os.environ, {"MARKLATEX_RELEASES": "http://127.0.0.1:8765/"}):
            self.assertEqual(updates.feed_url(), "http://127.0.0.1:8765/latest/download/latest.json")

    def test_a_download_is_checked(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(folder))
        source = folder / "source.bin"
        source.write_bytes(b"0123456789")
        good = updates.Download("app.zip", updates.sha256_of(source), 10)
        path = updates.fetch_file(source.as_uri(), good, folder / "out")
        self.assertEqual(path.read_bytes(), b"0123456789")
        with self.assertRaises(updates.DownloadError):
            updates.fetch_file(source.as_uri(), updates.Download("other.zip", SHA, 10), folder / "out")
        self.assertFalse((folder / "out" / "other.zip").exists())
        self.assertFalse((folder / "out" / "other.zip.part").exists())


class InstallingTest(unittest.TestCase):

    def test_mac_swap_waits_then_puts_the_old_one_back_if_it_fails(self):
        script = installing.mac_script(PurePosixPath("/tmp/new/MarkLatex.app"),
                                       PurePosixPath("/Applications/MarkLatex.app"), 123, reopen=True)
        lines = script.splitlines()
        self.assertIn("kill -0 123", lines[0])
        self.assertIn("mv /Applications/MarkLatex.app /Applications/MarkLatex.app.old", script)
        self.assertIn("else mv /Applications/MarkLatex.app.old /Applications/MarkLatex.app", script)
        self.assertEqual(lines[-1], "open /Applications/MarkLatex.app")
        quoted = installing.mac_script(PurePosixPath("/tmp/a b.app"), PurePosixPath("/x/M L.app"), 1,
                                       reopen=False)
        self.assertIn("'/tmp/a b.app'", quoted)
        self.assertNotIn("open", quoted)

    def test_windows_installer_runs_quietly_after_the_app(self):
        command = installing.windows_command(Path(r"C:\Temp\MarkLatex-Setup-9.0.0.exe"), 42, reopen=True)
        script = command[-1]
        self.assertTrue(script.startswith("Wait-Process -Id 42"))
        self.assertIn("'/VERYSILENT'", script)
        self.assertIn("'/reopen=1'", script)

    def test_only_an_app_signed_with_a_certificate_is_trusted(self):
        answers = {
            "ad hoc": "Executable=/A.app\ndesignated => cdhash H\"1234\"\n",
            "signed": 'designated => identifier "dev.codingspacekh.marklatex" and certificate leaf = H"ab"\n',
        }
        for kind, text in answers.items():
            done = mock.Mock(stdout="", stderr=text, returncode=0)
            with self.subTest(kind=kind), mock.patch.object(installing, "run", return_value=done):
                found = installing.designated_requirement(Path("/A.app"))
                self.assertEqual(found is not None, kind == "signed")

    def test_run_from_its_code_it_never_updates_itself(self):
        self.assertFalse(installing.frozen())
        self.assertIsNone(installing.running_app())


class FakeBackground:
    """Does the work straight away, on the same thread."""

    def __init__(self):
        self.works = 0

    def run(self, work, done, progress=None):
        self.works += 1
        try:
            result, error = work(progress or (lambda percent: None)), None
        except Exception as problem:
            result, error = None, problem
        done(result, error)


class PresenterTest(unittest.TestCase):

    def make(self, release=None, error=None, by_itself=False, last=__version__, on=True, key="windows-x64"):
        self.window = FakeWindow()
        self.settings = Settings(update_by_itself=by_itself, last_version=last)
        self.background = FakeBackground()
        self.quits = []
        presenter = UpdatePresenter(self.settings, self.window, self.background,
                                    lambda: self.quits.append(True), on=on, key=key)
        fetched = mock.patch.object(updates, "fetch_release",
                                    side_effect=error, return_value=release)
        fetched.start()
        self.addCleanup(fetched.stop)
        return presenter

    def statuses(self):
        return [state.status for state in self.window.updates]

    def newer(self):
        return updates.read_feed(feed("9.0.0", **{"windows-x64": "MarkLatex-Setup-9.0.0.exe"}))

    def test_looks_a_little_after_it_opens_then_every_6_hours(self):
        presenter = self.make(release=self.newer())
        presenter.start()
        self.assertEqual(len(self.window.jobs), 1)
        self.window.run_jobs()
        self.assertEqual(self.statuses(), ["checking", "available"])
        self.assertEqual(len(self.window.jobs), 1)              # the next look is waiting
        self.assertEqual(self.window.updates[-1].text(), "MarkLatex 9.0.0 is out.")

    def test_the_same_version_says_nothing(self):
        presenter = self.make(release=updates.read_feed(feed(__version__)))
        presenter.look()
        self.assertEqual(self.window.updates[-1].text(), "")

    def test_without_internet_it_says_nothing_unless_asked(self):
        presenter = self.make(error=OSError("offline"))
        presenter.look()
        self.assertEqual(self.window.updates[-1].status, "idle")
        presenter.check_now()
        self.assertEqual(self.window.updates[-1].status, "error")
        self.assertIn("internet", self.window.updates[-1].dialog_text())

    def test_download_then_it_goes_in_when_the_app_closes(self):
        presenter = self.make(release=self.newer())
        presenter.look()
        installer = installing.Prepared("windows", Path("setup.exe"))
        with mock.patch.object(updates, "fetch_file", return_value=Path("setup.exe")):
            presenter.download()
        self.assertEqual(self.statuses()[-2:], ["downloading", "ready"])
        self.assertEqual(presenter.prepared, installer)
        with mock.patch.object(installing, "install_after_quit") as install:
            presenter.restart()
            presenter.finish()
        self.assertEqual(self.quits, [True])
        install.assert_called_once_with(installer, True)

    def test_later_still_installs_at_the_next_close_without_reopening(self):
        presenter = self.make(release=self.newer())
        presenter.look()
        with mock.patch.object(updates, "fetch_file", return_value=Path("setup.exe")):
            presenter.download()
        presenter.later()
        with mock.patch.object(installing, "install_after_quit") as install:
            presenter.finish()
        install.assert_called_once_with(presenter.prepared, False)

    def test_download_by_itself(self):
        presenter = self.make(release=self.newer(), by_itself=True)
        with mock.patch.object(updates, "fetch_file", return_value=Path("setup.exe")):
            presenter.look()
        self.assertEqual(self.statuses()[-1], "ready")

    def test_a_mac_that_cannot_update_itself_gets_the_dmg(self):
        release = updates.read_feed(feed("9.0.0", **{"mac-x64": "M.zip", "mac-x64-dmg": "M.dmg"}))
        presenter = self.make(release=release, key="mac-x64")
        presenter.look()
        def fetched(url, download, folder, report):
            return folder / download.name
        app = Path("/Applications/MarkLatex.app")
        with mock.patch.object(updates, "fetch_file", side_effect=fetched), \
                mock.patch.object(installing, "running_app", return_value=app), \
                mock.patch.object(installing, "prepare_mac", return_value=None):
            presenter.download()
        state = self.window.updates[-1]
        self.assertEqual((state.status, state.message), ("manual", "M.dmg"))
        self.assertIn("Downloads", state.text())

    def test_no_file_for_this_computer_opens_the_releases_page(self):
        presenter = self.make(release=self.newer(), key="mac-arm64")
        presenter.look()
        presenter.download()
        self.assertTrue(self.window.opened.endswith("/releases/latest"))

    def test_run_from_its_code_it_never_looks(self):
        presenter = self.make(on=False)
        presenter.start()
        presenter.check_now()
        self.assertEqual(self.window.jobs, {})
        self.assertEqual(self.background.works, 0)
        self.assertEqual(self.window.update_dialog[1], "off")

    def test_updated_is_said_once(self):
        presenter = self.make(last="0.1.0", on=False)
        presenter.start()
        self.assertEqual(self.window.updates[-1].status, "updated")
        self.assertEqual(self.settings.last_version, __version__)
        again = self.make(last=__version__, on=False)
        again.start()
        self.assertFalse(hasattr(self.window, "updates"))

    def test_the_first_start_says_nothing(self):
        presenter = self.make(last="", on=False)
        presenter.start()
        self.assertFalse(hasattr(self.window, "updates"))

    def test_states_read_well(self):
        self.assertEqual(UpdateState("downloading", "9.0.0", percent=40).text(),
                         "Downloading MarkLatex 9.0.0: 40%")
        self.assertEqual(UpdateState("latest").dialog_text(), "You have the newest version.")


class AboutTest(unittest.TestCase):

    def test_about(self):
        self.assertEqual(about.APP_NAME, "MarkLatex")
        self.assertEqual(about.WEBSITE, "https://codingspacekh.dev")
        self.assertIn("GNU GPL v3", about.LICENCE)
        self.assertIn("GNU GENERAL PUBLIC LICENSE", about.gpl_text())
        licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(licence.lstrip().startswith("GNU GENERAL PUBLIC"))

    def test_every_shipped_package_has_its_licence(self):
        text = about.build_licences()
        for name in ("customtkinter", "fpdf2", "matplotlib", "pillow", "uharfbuzz", "Kantumruy Pro font"):
            with self.subTest(name=name):
                self.assertIn(name, text)

    def test_a_package_without_a_licence_stops_the_build(self):
        package = mock.Mock(files=[], version="1.0", metadata={"Name": "secret", "License-Expression": None})
        with self.assertRaises(about.MissingLicence):
            about.build_licences([package])


class ReleaseToolsTest(unittest.TestCase):

    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        import release_feed
        self.merge = release_feed.merge
        self.folder = Path(tempfile.mkdtemp())

    def part(self, key, version=__version__):
        path = self.folder / f"feed-{key}.json"
        files = {key: {"name": f"{key}.bin", "sha256": SHA, "size": 1}}
        path.write_text(json.dumps({"version": version, "files": files}), encoding="utf-8")
        return path

    def test_parts_make_latest_json(self):
        feed = self.merge([self.part(key) for key in ("windows-x64", "mac-arm64", "mac-x64")])
        release = updates.read_feed(json.dumps(feed))
        self.assertEqual(sorted(release.files), ["mac-arm64", "mac-x64", "windows-x64"])
        self.assertEqual(release.notes, updates.whats_new(__version__))

    def test_a_missing_platform_or_another_version_stops_it(self):
        with self.assertRaises(SystemExit):
            self.merge([self.part("windows-x64")])
        with self.assertRaises(SystemExit):
            self.merge([self.part("windows-x64", "0.0.1"), self.part("mac-arm64"), self.part("mac-x64")])

    def test_the_tag_and_the_version_are_one(self):
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("src/marklatex/__init__.py", workflow)
        init = ROOT / "src" / "marklatex" / "__init__.py"
        self.assertIn('__version__ = "', init.read_text(encoding="utf-8"))


class OldFolderTest(unittest.TestCase):

    def setUp(self):
        self.home = Path(tempfile.mkdtemp())

    def test_the_old_folder_is_renamed_once(self):
        old, new = self.home / "MarkdownNotes", self.home / "MarkLatex"
        (old / "notes").mkdir(parents=True)
        (old / "notes" / "a.md").write_text("mine", encoding="utf-8")
        config.move_old_folder(new, old)
        self.assertEqual((new / "notes" / "a.md").read_text(encoding="utf-8"), "mine")
        self.assertFalse(old.exists())

    def test_an_existing_folder_is_never_touched(self):
        old, new = self.home / "MarkdownNotes", self.home / "MarkLatex"
        old.mkdir()
        (new / "notes").mkdir(parents=True)
        config.move_old_folder(new, old)
        self.assertTrue(old.exists())

    def test_not_when_the_folder_is_chosen_elsewhere(self):
        old = self.home / "MarkdownNotes"
        old.mkdir()
        config.move_old_folder(self.home / "elsewhere" / "test-home", old)
        self.assertTrue(old.exists())


if __name__ == "__main__":
    unittest.main()


class MenuTest(unittest.TestCase):

    def test_every_menu_item_is_a_command_of_the_app(self):
        import re

        from marklatex.views.menu_bar import MENUS, SEPARATOR
        app = (ROOT / "src" / "marklatex" / "app.py").read_text(encoding="utf-8")
        commands = set(re.findall(r'Command\("([^"]+)"', app))
        for menu, items in MENUS.items():
            for item in items:
                if item != SEPARATOR:
                    with self.subTest(menu=menu, item=item[0]):
                        self.assertIn(item[1], commands)

    def test_shortcuts_as_menus_write_them(self):
        from marklatex.views import menu_bar
        with mock.patch.object(menu_bar, "MAC", True):
            self.assertEqual(menu_bar.accelerator("b"), "Command-B")
            self.assertEqual(menu_bar.accelerator("Z"), "Command-Shift-Z")
            self.assertEqual(menu_bar.accelerator("comma"), "Command-,")
        with mock.patch.object(menu_bar, "MAC", False):
            self.assertEqual(menu_bar.accelerator("b"), "Ctrl+B")
            self.assertEqual(menu_bar.accelerator(""), "")


class SigningTest(unittest.TestCase):
    """The Mac certificate stays on the Mac that has it, as in OneEditor and MicroLab:
    GitHub builds, tools/release_mac.py signs."""

    def test_the_certificate_is_never_asked_of_github(self):
        for path in (ROOT / ".github").rglob("*.yml"):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("CERTIFICATE", text)
                self.assertNotIn("security import", text)
        release = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
        self.assertIn("tools/release_mac.py", release)

    def test_release_mac_signs_both_chips(self):
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        import release_mac
        self.assertEqual(release_mac.CHIPS, ("arm64", "x64"))
        self.assertEqual(release_mac.REPO, "codingspacekh/MarkLatex")


class CertificatesTest(unittest.TestCase):
    """The installed Mac app's Python looks for certificates where it was built, and
    finds none: without its own, it can't check it is talking to GitHub (1.0.0 on a Mac)."""

    def test_certificates_even_where_python_has_none(self):
        nowhere = {"SSL_CERT_FILE": "/nowhere/cert.pem", "SSL_CERT_DIR": "/nowhere"}
        with mock.patch.dict(os.environ, nowhere):
            self.assertGreater(len(updates.secure_context().get_ca_certs()), 50)

    def test_both_fetches_use_them(self):
        seen = []

        def urlopen(request, timeout, context=None):
            seen.append(context)
            raise OSError("no network in tests")

        with mock.patch("urllib.request.urlopen", urlopen), tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(OSError):
                updates.fetch_text("https://example.invalid/latest.json")
            with self.assertRaises(OSError):
                updates.fetch_file("https://example.invalid/x.zip", updates.Download("x.zip", "0" * 64, 1),
                                   Path(folder))
        self.assertEqual(len(seen), 2)
        self.assertTrue(all(context is not None and context.get_ca_certs() for context in seen))
