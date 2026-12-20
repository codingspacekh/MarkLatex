"""New versions of MarkLatex: what the newest release is, which file of it is for this
computer, and fetching that file, checked.

Every release on GitHub has a file latest.json beside its installers (made by
tools/release_feed.py):

    {"version": "1.0.1",
     "notes": ["What is new, in short lines"],
     "files": {"windows-x64": {"name": "MarkLatex-Setup-1.0.1.exe", "sha256": "...", "size": 123},
               "mac-arm64":   {"name": "MarkLatex-1.0.1-mac-arm64.zip", ...},
               "mac-arm64-dmg": {"name": "MarkLatex-1.0.1-mac-arm64.dmg", ...}, ...}}

The app reads the newest release's latest.json (only that file is asked for: nothing
about the user or their notes is sent), and fetches its file from that release by name.
"""
import hashlib
import json
import os
import platform
import re
import ssl
import sys
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from marklatex import __version__
from marklatex.assets import ASSETS

RELEASES = "https://github.com/codingspacekh/MarkLatex/releases"
FEED = "latest.json"
EVERY = 6 * 60 * 60 * 1000                     # ms: how often it looks again (6 hours)
FIRST_LOOK = 8 * 1000                          # ms after the window opens: the first look
WHATS_NEW = ASSETS / "whats-new.json"
AGENT = f"MarkLatex/{__version__}"             # GitHub asks every client to name itself


def releases() -> str:
    """Where the releases are. MARKLATEX_RELEASES can point somewhere else, to try an
    update with a little web server of your own (see docs/RELEASING.md)."""
    return os.environ.get("MARKLATEX_RELEASES", RELEASES).rstrip("/")


def feed_url() -> str:
    return f"{releases()}/latest/download/{FEED}"          # the newest published release's


def file_url(version: str, name: str) -> str:
    """A file of one release: by its version, so a release published in the meantime
    doesn't swap it for another."""
    return f"{releases()}/download/v{version}/{name}"


def version_key(version: str) -> tuple[int, ...]:
    """1.10.0 comes after 1.9.2: compare numbers, not letters. "v1.2" and "1.2.0" are
    the same; anything after the numbers ("1.2.0-beta") is left out."""
    found = re.match(r"v?(\d+(?:\.\d+)*)", version.strip())
    if not found:
        raise ValueError(f"not a version: {version!r}")
    numbers = [int(part) for part in found[1].split(".")]
    while len(numbers) > 1 and numbers[-1] == 0:
        numbers.pop()
    return tuple(numbers)


def is_newer(candidate: str, current: str = __version__) -> bool:
    return version_key(candidate) > version_key(current)


@dataclass(frozen=True)
class Download:
    name: str
    sha256: str
    size: int


@dataclass(frozen=True)
class Release:
    version: str
    notes: list[str] = field(default_factory=list)
    files: dict[str, Download] = field(default_factory=dict)


def read_feed(text: str) -> Release:
    """latest.json as a Release. ValueError if it isn't one."""
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("version"), str):
        raise ValueError("latest.json has no version")
    version_key(data["version"])
    notes = [line for line in data.get("notes", []) if isinstance(line, str)]
    files = {}
    for key, entry in (data.get("files") or {}).items():
        try:
            name, sha256, size = entry["name"], entry["sha256"], int(entry["size"])
        except (KeyError, TypeError, ValueError):
            continue                                         # a part this app can't use
        if "/" in name or "\\" in name or not re.fullmatch(r"[0-9a-f]{64}", sha256):
            continue
        files[key] = Download(name, sha256, size)
    return Release(data["version"], notes, files)


def platform_key(system: str = sys.platform, machine: str = "") -> str | None:
    """Which installer this computer takes: "windows-x64", "mac-arm64" or "mac-x64".
    None where there is none (Linux: run it from its code)."""
    machine = (machine or platform.machine()).lower()
    chip = "arm64" if machine in ("arm64", "aarch64") else "x64"
    if system == "win32":
        return "windows-x64"
    if system == "darwin":
        return f"mac-{chip}"
    return None


def secure_context() -> ssl.SSLContext:
    """What tells the app it is really talking to GitHub: the computer's own certificates
    and certifi's, which come with the app. certifi's are needed on a Mac: the app's
    Python looks for its own where it was built (a folder of Python.org's Python on the
    computer that built it), and most Macs don't have that folder."""
    import certifi
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    return context


def fetch_text(url: str, timeout: float = 20) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=timeout, context=secure_context()) as answer:   # noqa: S310
        return answer.read(1_000_000).decode("utf-8")


def fetch_release(timeout: float = 20) -> Release:
    return read_feed(fetch_text(feed_url(), timeout))


class DownloadError(Exception):
    pass


def fetch_file(url: str, download: Download, folder: Path,
               progress: Callable[[int], None] = lambda percent: None) -> Path:
    """Fetch the file into folder, and check it is the one latest.json names (its size
    and SHA-256). A file fetched before, and whole, isn't fetched again."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / download.name
    if path.exists() and path.stat().st_size == download.size and sha256_of(path) == download.sha256:
        progress(100)
        return path
    part = path.with_name(path.name + ".part")
    digest, got = hashlib.sha256(), 0
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with (urllib.request.urlopen(request, timeout=60, context=secure_context()) as answer,   # noqa: S310
          part.open("wb") as out):
        while chunk := answer.read(1 << 16):
            out.write(chunk)
            digest.update(chunk)
            got += len(chunk)
            progress(min(99, got * 100 // max(download.size, 1)))
    if got != download.size or digest.hexdigest() != download.sha256:
        part.unlink(missing_ok=True)
        raise DownloadError("The download was not complete. It will be tried again later.")
    part.replace(path)
    progress(100)
    return path


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def whats_new(version: str, path: Path = WHATS_NEW) -> list[str]:
    """What is new in a version, in short lines (assets/whats-new.json): shown when
    a new version is out, and once after the update."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    for key, lines in data.items() if isinstance(data, dict) else ():
        if version_key(key) == version_key(version) and isinstance(lines, list):
            return [str(line) for line in lines]
    return []


def friendly_error(error: BaseException) -> str:
    """What to tell the user when a look or a download fails."""
    if isinstance(error, DownloadError):
        return str(error)
    if isinstance(error, (OSError, TimeoutError)):              # no internet, or GitHub is away
        return "Could not reach the internet. MarkLatex will look again later."
    return "Could not read the newest version's details. MarkLatex will look again later."
