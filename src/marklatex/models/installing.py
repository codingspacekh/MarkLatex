"""Putting a downloaded version in, after MarkLatex has closed (an app can't replace
its own files while they are open).

- Windows: the new installer runs without questions (it installs over the old one,
  for this user only), once MarkLatex has quit, and opens MarkLatex again if asked.
- macOS: the new MarkLatex.app (unzipped from its .zip) takes the old one's place,
  but only if it is signed with the same certificate as the one that is running, so
  only the maker's own builds go in. A Mac that can't (the app unsigned, or in a
  folder it can't write to) gets the new .dmg in Downloads instead, to drag in.

Only the installed app updates itself: run from its code, it never does (frozen()).
"""
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePath


def frozen() -> bool:
    """True in the installed app (made by PyInstaller), False when run from the code."""
    return bool(getattr(sys, "frozen", False))


def downloads_folder() -> Path:
    return Path(tempfile.gettempdir()) / "MarkLatex-updates"


def running_app() -> Path | None:
    """The MarkLatex.app this is (Contents/MacOS/MarkLatex is the program)."""
    if sys.platform != "darwin" or not frozen():
        return None
    app = Path(sys.executable).resolve().parents[2]
    return app if app.suffix == ".app" else None


@dataclass
class Prepared:
    """A version ready to go in when the app closes."""
    kind: str               # "windows" (an installer to run) or "mac" (an .app to swap in)
    path: Path              # the installer, or the new MarkLatex.app


def run(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)


def designated_requirement(app: Path) -> str | None:
    """What macOS knows the app by: its id and the certificate it was signed with
    ("identifier ... and certificate leaf = H\"...\""). None if it isn't signed with one
    (unsigned, or ad hoc: anyone could make such an app)."""
    result = run(["codesign", "--display", "--requirements", "-", str(app)])
    text = result.stdout + result.stderr
    for line in text.splitlines():
        if line.startswith("designated => "):
            requirement = line.removeprefix("designated => ").strip()
            return requirement if "certificate" in requirement else None
    return None


def same_maker(new_app: Path, old_app: Path) -> bool:
    """True if the new app is whole and signed by whoever signed the running one."""
    requirement = designated_requirement(old_app)
    if requirement is None:
        return False
    check = run(["codesign", "--verify", "--deep", "--strict", f"-R={requirement}", str(new_app)])
    return check.returncode == 0


def can_replace(app: Path) -> bool:
    """The app's folder can be written to (Applications, for its owner), and it isn't
    run from the disk image it came on."""
    return os.access(app.parent, os.W_OK) and not str(app).startswith("/Volumes/")


def prepare_mac(archive: Path, old_app: Path) -> Prepared | None:
    """Unzip the new version beside the download and check it. None if it can't go in
    by itself (then the .dmg is the way)."""
    if not can_replace(old_app):
        return None
    folder = archive.with_suffix("")
    shutil.rmtree(folder, ignore_errors=True)
    if run(["ditto", "-x", "-k", str(archive), str(folder)]).returncode != 0:   # keeps the
        return None                                                             # signature whole
    apps = list(folder.glob("*.app"))
    if len(apps) != 1 or not same_maker(apps[0], old_app):
        return None
    return Prepared("mac", apps[0])


def mac_script(new_app: PurePath, old_app: PurePath, pid: int, reopen: bool) -> str:
    """Wait for MarkLatex to close, then put the new app in the old one's place. If the
    move fails half way, the old app is put back."""
    new, old = shlex.quote(str(new_app)), shlex.quote(str(old_app))
    backup = shlex.quote(str(old_app) + ".old")
    lines = [
        f"while kill -0 {pid} 2>/dev/null; do sleep 0.2; done",
        f"rm -rf {backup}",
        f"mv {old} {backup} || exit 1",
        f"if mv {new} {old}; then rm -rf {backup}; else mv {backup} {old}; fi",
    ]
    if reopen:
        lines.append(f"open {old}")
    return "\n".join(lines)


def windows_command(installer: Path, pid: int, reopen: bool) -> list[str]:
    """PowerShell waits for MarkLatex to close, then runs the installer quietly. Its
    /reopen=1 makes it open MarkLatex again (installer.iss)."""
    arguments = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/NOCANCEL"]
    if reopen:
        arguments.append("/reopen=1")
    listed = ",".join(f"'{argument}'" for argument in arguments)
    path = str(installer).replace("'", "''")
    script = (f"Wait-Process -Id {pid} -ErrorAction SilentlyContinue; "
              f"Start-Process -FilePath '{path}' -ArgumentList {listed}")
    return ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script]


def install_after_quit(prepared: Prepared, reopen: bool) -> None:
    """Start the helper that puts the new version in once this process has ended."""
    pid = os.getpid()
    if prepared.kind == "windows":
        flags = 0x00000008 | 0x00000200 | 0x08000000   # DETACHED_PROCESS, NEW_PROCESS_GROUP, NO_WINDOW
        subprocess.Popen(windows_command(prepared.path, pid, reopen), creationflags=flags,
                         close_fds=True)
    else:
        old_app = running_app()
        if old_app is None:
            return
        subprocess.Popen(["/bin/sh", "-c", mac_script(prepared.path, old_app, pid, reopen)],
                         start_new_session=True, close_fds=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def show_in_folder(path: Path) -> None:
    """The file, picked out in the Finder (or Explorer)."""
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])
    elif sys.platform == "win32":
        subprocess.Popen(["explorer", "/select,", str(path)])


def user_downloads() -> Path:
    return Path.home() / "Downloads"
