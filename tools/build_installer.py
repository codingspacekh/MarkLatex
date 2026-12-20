"""Builds MarkLatex's installer for this computer, into release/:

    python tools/build_installer.py            (needs:  pip install -e . pyinstaller)

- Windows: MarkLatex-Setup-<version>.exe (Inno Setup's iscc must be installed), and
  MarkLatex-<version>-win.zip, to run without installing.
- macOS: MarkLatex-<version>-mac-<chip>.dmg (to install) and .zip (what the app
  downloads to update itself), for this Mac's chip (arm64: Apple, x64: Intel).
  Signed with the certificate named in CSC_NAME, or in ~/.marklatex/release.env
  (CSC_NAME=...): the same one the gradebook, OneEditor and MicroLab use. Without one
  it is signed "ad hoc", and that Mac copy can't update by itself.

And feed-<platform>.json: each file's name, size and SHA-256, which
tools/release_feed.py puts into the release's latest.json.

Before building it stops if the version has nothing in whats-new.json, or a shipped
package has no licence text. After, the built app checks itself (--self-check).
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from marklatex import __version__, about  # noqa: E402
from marklatex.models import updates  # noqa: E402

RELEASE = ROOT / "release"
BUILD = ROOT / "build" / "installer"
DIST = ROOT / "dist"


def say(text):
    print(f"\n== {text}", flush=True)


def run(command, **options):
    print("  $", " ".join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], check=True, **options)


def certificate_name():
    """CSC_NAME, from the environment or ~/.marklatex/release.env (never in the project)."""
    if os.environ.get("CSC_NAME"):
        return os.environ["CSC_NAME"]
    settings = Path.home() / ".marklatex" / "release.env"
    if settings.exists():
        for line in settings.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("CSC_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    return ""


def checks_first():
    say(f"MarkLatex {__version__}: checks before building")
    if not updates.whats_new(__version__):
        sys.exit(f"Write what is new in {__version__} in src/marklatex/assets/whats-new.json first.")
    try:
        licences = about.build_licences()            # stops at a package without a licence text
    except about.MissingLicence as problem:
        sys.exit(f"Not shipped: {problem}. Add its licence first (marklatex/about.py).")
    extra = BUILD / "extra"
    shutil.rmtree(extra, ignore_errors=True)
    extra.mkdir(parents=True)
    (extra / "THIRD_PARTY_LICENSES.txt").write_text(licences, encoding="utf-8")
    shutil.copy(ROOT / "LICENSE", extra / "LICENSE.txt")
    lines = len(updates.whats_new(__version__))
    print(f"  what's new: {lines} lines; licences: {len(licences):,} characters")
    return extra


def windows_version_file():
    """Windows: the version and maker in the .exe's Properties ▸ Details."""
    numbers = (list(updates.version_key(__version__)) + [0, 0, 0, 0])[:4]
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={tuple(numbers)}, prodvers={tuple(numbers)}),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'CodingSpaceKH'),
    StringStruct('FileDescription', 'MarkLatex'),
    StringStruct('FileVersion', '{__version__}'),
    StringStruct('LegalCopyright', '© 2026 CodingSpaceKH. GNU GPL v3.'),
    StringStruct('ProductName', 'MarkLatex'),
    StringStruct('ProductVersion', '{__version__}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)"""
    path = BUILD / "version.txt"
    path.write_text(text, encoding="utf-8")
    return path


def pyinstaller(extra, signer=""):
    say("PyInstaller: the app")
    environment = dict(os.environ, MARKLATEX_EXTRA=str(extra))
    if sys.platform == "win32":
        environment["MARKLATEX_VERSION_FILE"] = str(windows_version_file())
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", DIST,
         "--workpath", BUILD / "pyinstaller", ROOT / "packaging" / "marklatex.spec"], env=environment)
    if sys.platform == "darwin" and signer:
        sign_mac(DIST / "MarkLatex.app", signer)


def sign_mac(app, signer):
    """Every part of the app, signed at once with the certificate: one signer for all,
    so macOS loads Python's library into the app. (The same certificate as the running
    app is what lets a Mac copy update itself: installing.same_maker.)"""
    say(f"Signing the app ({signer})")
    run(["codesign", "--force", "--deep", "--timestamp=none", "--sign", signer, app])


def self_check(program):
    say("The built app checks itself")
    log = BUILD / "self-check.txt"
    log.unlink(missing_ok=True)
    environment = dict(os.environ, MARKLATEX_CHECK_LOG=str(log))
    result = subprocess.run([str(program), "--self-check"], env=environment, check=False)
    if sys.platform == "win32" and log.exists():          # (a window app prints nothing there)
        print(log.read_text(encoding="utf-8"), end="")
    if result.returncode != 0:
        sys.exit("The built app failed its self-check.")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def entry(path):
    return {"name": path.name, "size": path.stat().st_size, "sha256": sha256(path)}


def write_feed(key, files):
    """feed-<key>.json: this computer's part of latest.json."""
    path = RELEASE / f"feed-{key}.json"
    path.write_text(json.dumps({"version": __version__, "files": files}, indent=2), encoding="utf-8")
    print(f"  {path.name}: {', '.join(sorted(files))}")


def build_mac(signer):
    chip = updates.platform_key("darwin", platform.machine()).removeprefix("mac-")
    app = DIST / "MarkLatex.app"
    if signer:
        say(f"Checking the signature ({signer})")
        run(["codesign", "--verify", "--deep", "--strict", "--verbose=1", app])
    self_check(app / "Contents" / "MacOS" / "MarkLatex")
    write_feed(f"mac-{chip}", mac_files(app, chip))


def make_image(folder, image, tries=5):
    """hdiutil sometimes fails with "Resource busy" (on GitHub's Macs most of all), when
    something is still looking at the files: wait, and try again."""
    command = ["hdiutil", "create", "-volname", "MarkLatex", "-srcfolder", folder, "-ov",
               "-format", "UDZO", image]
    for attempt in range(1, tries + 1):
        try:
            run(command)
            return
        except subprocess.CalledProcessError:
            if attempt == tries:
                raise
            say(f"hdiutil failed (try {attempt} of {tries}): again in {5 * attempt} s")
            time.sleep(5 * attempt)


def mac_files(app, chip, version=__version__):
    """The .zip (what the app downloads to update itself) and the .dmg (to install), into
    release/. Their part of latest.json."""
    stem = f"MarkLatex-{version}-mac-{chip}"
    archive, image = RELEASE / f"{stem}.zip", RELEASE / f"{stem}.dmg"
    RELEASE.mkdir(exist_ok=True)
    archive.unlink(missing_ok=True)
    say(f"The .zip (for updates) and the .dmg (to install): {stem}")
    run(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", app, archive])
    with tempfile.TemporaryDirectory() as folder:          # the disk image: the app, and a
        shutil.copytree(app, Path(folder) / "MarkLatex.app", symlinks=True)    # link to drag it to
        os.symlink("/Applications", Path(folder) / "Applications")
        make_image(folder, image)
    return {f"mac-{chip}": entry(archive), f"mac-{chip}-dmg": entry(image)}


def build_windows():
    self_check(DIST / "MarkLatex" / "MarkLatex.exe")
    say("The installer (Inno Setup) and the .zip")
    iscc = shutil.which("iscc") or r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    run([iscc, f"/DVersion={__version__}", f"/DSource={DIST / 'MarkLatex'}", f"/DOutput={RELEASE}",
         f"/DRoot={ROOT}", ROOT / "packaging" / "windows" / "installer.iss"])
    installer = RELEASE / f"MarkLatex-Setup-{__version__}.exe"
    portable = RELEASE / f"MarkLatex-{__version__}-win"
    shutil.make_archive(str(portable), "zip", DIST, "MarkLatex")
    write_feed("windows-x64", {"windows-x64": entry(installer)})


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--app-only", action="store_true", help="build and check the app, no installer")
    options = parser.parse_args()
    if sys.platform not in ("darwin", "win32"):
        sys.exit("Installers are made on Windows and macOS.")
    extra = checks_first()
    signer = certificate_name() if sys.platform == "darwin" else ""
    if sys.platform == "darwin" and not signer:
        print("  No CSC_NAME: the Mac app is signed ad hoc, and won't update by itself.")
    shutil.rmtree(DIST, ignore_errors=True)
    pyinstaller(extra, signer)
    if options.app_only:
        program = (DIST / "MarkLatex.app/Contents/MacOS/MarkLatex" if sys.platform == "darwin"
                   else DIST / "MarkLatex" / "MarkLatex.exe")
        self_check(program)
        return
    RELEASE.mkdir(exist_ok=True)
    if sys.platform == "darwin":
        build_mac(signer)
    else:
        build_windows()
    say(f"Done: {RELEASE}")
    for path in sorted(RELEASE.iterdir()):
        print(f"  {path.name}  ({path.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
