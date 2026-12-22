"""A note's formulas drawn ahead, several at a time, the first time it is exported.

Drawing a formula (formula.ink) takes matplotlib a few milliseconds, all of it Python,
so a note with hundreds of them makes its first PDF wait seconds; after that they come
from the cache folder. When there are many not drawn yet, a few helpers (the app
itself, started again with --draw-formulas, so an installed app needs nothing more)
each draw their share into the cache folder at the same time. Then the export finds
them all there. A helper that fails changes nothing: the export draws what is missing.
"""
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Iterable
from pathlib import Path

from marklatex.markup.formulas import formula

Request = tuple[str, float, int, bool]   # what formula.draw gets: latex, size, dpi, display
ENOUGH = 150            # fewer formulas than this to draw: not worth starting helpers (~0.7 s each)
PER_HELPER = 80         # at least this many for each helper
MOST_HELPERS = 4
WAIT = 300              # seconds, at most, for the helpers
COMMAND = "--draw-formulas"


def to_draw(requests: Iterable[Request]) -> list[Request]:
    """The requests whose formulas aren't in the cache yet, each once."""
    seen: set[Request] = set()
    found = []
    for request in requests:
        if request not in seen:
            seen.add(request)
            if not formula.is_cached(*request):
                found.append(request)
    return found


def helpers(count: int) -> int:
    """How many helpers for this many formulas: none for a few."""
    if count < ENOUGH:
        return 0
    return max(0, min(MOST_HELPERS, (os.cpu_count() or 1) - 1, count // PER_HELPER))


def command(folder: Path) -> tuple[list[str], dict[str, str]]:
    """How to start a helper: the app itself (installed), or python -m marklatex."""
    environment = dict(os.environ, MPLBACKEND="Agg")
    if getattr(sys, "frozen", False):
        return [sys.executable, COMMAND, str(folder)], environment
    package_parent = str(Path(formula.__file__).resolve().parents[2])
    paths = [package_parent, *filter(None, [os.environ.get("PYTHONPATH")])]
    environment["PYTHONPATH"] = os.pathsep.join(paths)
    return [sys.executable, "-m", "marklatex", COMMAND, str(folder)], environment


def draw_ahead(requests: Iterable[Request]) -> int:
    """Draw the formulas not in the cache yet with helpers, if there are many (and a
    cache folder to put them in). How many helpers there were."""
    folder = formula.CACHE["folder"]
    if folder is None:
        return 0
    todo = to_draw(requests)
    count = helpers(len(todo))
    if count < 2:
        return 0
    started = []
    args, environment = command(folder)
    hidden = getattr(subprocess, "CREATE_NO_WINDOW", 0)          # (Windows: no console window)
    for number in range(count):
        lines = "".join(json.dumps(request) + "\n" for request in todo[number::count])
        try:
            with tempfile.TemporaryFile() as share:                # its share, read as it goes
                share.write(lines.encode("utf-8"))
                share.seek(0)
                started.append(subprocess.Popen(args, stdin=share, stdout=subprocess.DEVNULL,
                                                stderr=subprocess.DEVNULL, env=environment,
                                                creationflags=hidden))
        except OSError:
            break
    for helper in started:                                         # all at the same time
        try:
            helper.wait(timeout=WAIT)
        except subprocess.TimeoutExpired:
            helper.kill()
    return len(started)


def work(folder: str) -> int:
    """A helper (the app started with --draw-formulas FOLDER): draw each formula read,
    one a line, into the cache folder. Its old files are left alone (the app tidies them)."""
    formula.CACHE["folder"] = Path(folder)
    for line in sys.stdin:
        try:
            latex, size, dpi, display = json.loads(line)
            formula.draw(str(latex), float(size), "#000000", dpi=int(dpi), display=bool(display))
        except Exception:                        # one formula that fails: the next one
            continue
    return 0
