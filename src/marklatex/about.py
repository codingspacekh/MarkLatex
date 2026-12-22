"""Help ▸ About MarkLatex: who makes it, its licence and where to find more, as in OneEditor.

And the licences of everything MarkLatex brings with it that CodingSpaceKH did not
write (About ▸ Licences). The installer build writes that list to
assets/THIRD_PARTY_LICENSES.txt (tools/licences.py); run from its code, it is made
from the installed packages.
"""
import re
import sys
from importlib import metadata
from pathlib import Path

from marklatex import __version__
from marklatex.assets import ASSETS, MORE_FONTS

APP_NAME = "MarkLatex"
VERSION = __version__
SUMMARY = ("Write notes, worksheets and exams in Markdown and LaTeX, and export them "
           "as PDF, web pages and LaTeX.")
COPYRIGHT = "© 2026 CodingSpaceKH."
LICENCE = "Free and open-source software under the GNU GPL v3."
LICENCE_MORE = ("You may use, share and change it. Copies, changed or not, are free software "
                "under the same licence, with their source code.")
WEBSITE = "https://codingspacekh.dev"
SITE = "codingspacekh.dev"

LICENCES_FILE = ASSETS / "THIRD_PARTY_LICENSES.txt"
GPL_FILE = ASSETS / "LICENSE.txt"                       # a copy of LICENSE, made by the build

# Shipped with the app, not as Python packages: (what, its licence file in assets).
OWN_FILES = [
    ("Kantumruy Pro font", "fonts/KantumruyPro-OFL.txt"),
    *[(f"{name} font", f"fonts/{name.replace(' ', '')}-OFL.txt") for name in MORE_FONTS],
    ("Icons (Phosphor Icons)", "icons/Phosphor-LICENSE.txt"),
    ("Emoji (Twemoji, © Twitter and other contributors, CC-BY 4.0; font by Mozilla)",
     "icons/Twemoji-LICENSE.md"),
    ("Sora font", "fonts/Sora-OFL.txt"),
    ("Source Code Pro font", "fonts/SourceCodePro-LICENSE.md"),
    ("Source Sans 3 font", "fonts/SourceSans-LICENSE.md"),
    ("Khmer word list (from ICU)", "words/ICU-LICENSE.txt"),
    ("English hyphenation patterns (hyph-utf8)", "words/hyph-en-us-LICENSE.txt"),
]
LICENCE_FILE = re.compile(r"(^|/)(licen[cs]e|copying|notice)[^/]*$", re.IGNORECASE)
RULE = "=" * 78


class MissingLicence(Exception):
    pass


def shipped_packages(root: str = "marklatex") -> list[metadata.Distribution]:
    """The packages MarkLatex needs to run, and the ones they need, and so on."""
    found: dict[str, metadata.Distribution] = {}

    def visit(name: str) -> None:
        for requirement in metadata.distribution(name).requires or []:
            if "extra ==" in requirement:                 # only for a part not used
                continue
            other = re.split(r"[ ;<>=!~\[(]", requirement, maxsplit=1)[0]
            key = other.lower().replace("_", "-")
            if key in found:
                continue
            try:
                found[key] = metadata.distribution(other)
            except metadata.PackageNotFoundError:          # not for this computer
                continue
            visit(other)

    visit(root)
    return [found[key] for key in sorted(found)]


def licence_texts(package: metadata.Distribution) -> list[str]:
    files = [file for file in package.files or [] if LICENCE_FILE.search(str(file))
             and ".dist-info/" in str(file)]
    return [Path(file.locate()).read_text(encoding="utf-8", errors="replace").strip() for file in files]


def build_licences(packages: list[metadata.Distribution] | None = None) -> str:
    """Every package, font and program MarkLatex ships, each with its licence text.
    MissingLicence for a package without one: an installer must not ship it."""
    packages = shipped_packages() if packages is None else packages
    parts = [f"{APP_NAME} {VERSION} brings these with it. Each is used under its own licence, below.\n"
             f"MarkLatex itself: {LICENCE} (LICENSE).\n"]
    python = sys.version.split()[0]
    parts.append(f"{RULE}\nPython {python}\nPSF License Agreement: https://docs.python.org/3/license.html\n"
                 "Tcl/Tk (tkinter): BSD-style, https://www.tcl-lang.org/software/tcltk/license.html")
    for package in packages:
        name, version = package.metadata["Name"], package.version
        texts = licence_texts(package)
        if not texts:
            raise MissingLicence(f"{name} {version} has no licence text")
        kind = (package.metadata.get_all("License-Expression") or [""])[0]
        parts.append(f"{RULE}\n{name} {version}{f' ({kind})' if kind else ''}\n\n" + "\n\n".join(texts))
    for what, path in OWN_FILES:
        parts.append(f"{RULE}\n{what}\n\n" + (ASSETS / path).read_text(encoding="utf-8").strip())
    return "\n\n".join(parts) + "\n"


def third_party_licences() -> str:
    """The list for About ▸ Licences."""
    try:
        return LICENCES_FILE.read_text(encoding="utf-8")
    except OSError:
        pass
    try:
        return build_licences()
    except (MissingLicence, metadata.PackageNotFoundError, OSError) as problem:
        return f"The list of licences could not be made here ({problem})."


def gpl_text() -> str:
    """The GNU GPL v3, for About ▸ Licence: beside the code (LICENSE), or in the app."""
    for path in (GPL_FILE, ASSETS.parents[2] / "LICENSE"):
        try:
            return path.read_text(encoding="utf-8")
        except OSError:
            continue
    return f"{LICENCE}\nThe licence is at https://www.gnu.org/licenses/gpl-3.0.html"
