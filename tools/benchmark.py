"""MarkLatex's benchmark: how fast it is, and how much LaTeX it understands.

    python tools/benchmark.py              both (about 4 minutes)
    python tools/benchmark.py speed        only how fast
    python tools/benchmark.py latex        only how much LaTeX (about 10 seconds)
    --all         time all 10 sample notes, not the 4 that stand for the rest (about 10 minutes)
    --no-save     don't keep this run for the next one to be compared with

Each run is compared with the last one kept, benchmark/last.json (not in git: speed
depends on the computer), and every run is added to benchmark/history.jsonl. What
stopped working since the last run is listed, and the benchmark then ends with an error.

Speed: each sample note is timed in a new Python, as after the app is started again:
    first PDF   the formula cache empty, so every formula is drawn (a new note)
    PDF         the cache full (a note exported before), and the same for
    preview     reading the note, laying it out and drawing its formulas at screen size
    web page, LaTeX file
Each is the middle of three runs (--repeat), apart from the first PDF (one run: it is slow).
Other programs busy on the computer make every time longer: the load is shown, and
said when it is high, so a busy computer is not taken for a slower MarkLatex.

LaTeX: the lists in benchmark_cases.py.
    formulas draw       drawn, in a sentence and on a line of their own, with nothing in
                        them written as letters by mistake (\\text{\\degree} ...)
    formulas look       two ways LaTeX writes the same thing look the same; two things
                        LaTeX draws differently don't
    words               LaTeX in a note's words (and environments): no command left showing
    documents           what LaTeX makes of a document: references, an index, merged cells ...
The LaTeX file is not compiled here (that needs xelatex): GitHub's latex check does that.
"""
import argparse
import html
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
import warnings
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
os.environ.setdefault("MPLBACKEND", "Agg")

import benchmark_cases as cases  # noqa: E402

from marklatex import __version__  # noqa: E402

SAVED = ROOT / "benchmark"
SAMPLES = ROOT / "src" / "marklatex" / "assets" / "samples"
# Formulas, Khmer, drawings, a worksheet: the samples timed when not --all.
USUAL = ("9709 Mathematics cheat sheet", "Khmer physics cheat sheet", "Geometry lesson",
         "Chemistry worksheet")
SLOWER = 0.15                  # a time this much longer (and 0.2 s or more) is shown as slower
MEASURES = ("first PDF", "PDF", "preview", "web page", "LaTeX file")


# ---------- speed ----------

def time_note(path: Path, cache: Path, first: bool) -> dict[str, float]:
    """(In its own Python.) The note's times, in seconds."""
    from marklatex.exporters import EXPORTERS
    from marklatex.markup.formulas import formula
    from marklatex.markup.note import read_note
    from marklatex.markup.rich_text import block_runs
    formula.use_cache_folder(cache)
    text, folder, title = path.read_text(encoding="utf-8"), str(path.parent), path.stem
    out = Path(tempfile.mkdtemp())

    def export(kind: str) -> None:
        EXPORTERS[kind].export(title, text, folder, out / f"note.{kind}")
    if first:
        return {"first PDF": clock(lambda: export("pdf"))}

    def preview() -> None:
        for run in block_runs(read_note(text, title, Path(folder)).blocks):
            tags = getattr(run, "tags", ())
            display = "math_block" in tags
            if ("math" in tags or display) and run.text != "\n":
                formula.draw(run.text, round(15 * (1.35 if display else 1.2)), "#000000", display=display)
    return {"preview": clock(preview), "PDF": clock(lambda: export("pdf")),
            "web page": clock(lambda: export("html")), "LaTeX file": clock(lambda: export("tex"))}


def clock(work: Callable[[], object]) -> float:
    start = time.perf_counter()
    work()
    return time.perf_counter() - start


def in_new_python(*args: str) -> dict[str, float]:
    result = subprocess.run([sys.executable, __file__, *args], capture_output=True, text=True,
                            check=True, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    return json.loads(result.stdout.strip().splitlines()[-1])


def start_time() -> float:
    """How long the app's code takes to load (no window), in a new Python."""
    script = ("import time; start = time.perf_counter(); import marklatex.app; "
              "print(time.perf_counter() - start)")
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True,
                            env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    return float(result.stdout.strip())


def speed(every: bool, repeat: int) -> dict[str, dict[str, float]]:
    notes = sorted(SAMPLES.glob("*.md"))
    if not every:
        notes = [note for note in notes if note.stem in USUAL]
    times: dict[str, dict[str, float]] = {"(start)": {"load the app": statistics.median(
        start_time() for _ in range(repeat))}}
    for note in notes:
        print(f"  timing {note.stem} ...", file=sys.stderr)
        with tempfile.TemporaryDirectory() as cache:
            found = in_new_python("--time", str(note), cache, "first")
            runs = [in_new_python("--time", str(note), cache, "again") for _ in range(repeat)]
        found.update({name: statistics.median(run[name] for run in runs) for name in runs[0]})
        times[note.stem] = found
    return times


# ---------- LaTeX ----------

def in_note(latex: str, display: bool) -> str | None:
    """The formula as the note reader leaves it (units, packages ... written out)."""
    from marklatex.markup.parser import every_block, parse, parse_inline
    if display:
        maths = [block.text for block in every_block(parse(f"$$\n{latex}\n$$\n")) if block.kind == "math"]
    else:
        maths = [span.text for block in every_block(parse(f"Words ${latex}$ words.\n"))
                 if block.kind == "paragraph" for span in parse_inline(block.text) if span.kind == "math"]
    return maths[0] if maths else None


def formula_problems(case: str) -> list[str]:
    from marklatex.markup.formulas.base import group_end
    from marklatex.markup.formulas.formula import ODD_LETTER, WORDS, draw, mathtext_latex
    alone = case.startswith("D: ")
    latex = case.removeprefix("D: ")
    problems = []
    for display in (True,) if alone else (True, False):
        where = "on its own line" if display else "in a sentence"
        text = in_note(latex, display)
        if text is None:
            problems.append(f"not read as a formula {where}")
        elif draw(text, 15, "#000000", display=display) is None:
            problems.append(f"not drawn {where}")
        else:
            written = mathtext_latex(text, display)
            for found in WORDS.finditer(written):
                inside = written[found.end():group_end(written, found.end() - 1) - 1]
                if "\\" in inside:
                    problems.append(f"written as letters: {found[0]}{inside}}}")
            if ODD_LETTER.search(re.sub(r"\\mathdefault\{.\}", "", written)):
                problems.append("a letter the formula font holds wrongly")
    return problems


def same_picture(one: str, other: str) -> bool | None:
    from marklatex.markup.formulas.formula import draw
    pictures = [draw(in_note(latex, True) or latex, 15, "#000000", display=True) for latex in (one, other)]
    if None in pictures:
        return None
    return pictures[0].png == pictures[1].png                      # type: ignore[union-attr]


def shown_commands(note: str) -> list[str]:
    """The LaTeX commands left showing in the note's words (not in code or formulas)."""
    from marklatex.exporters.html_renderer import blocks_html
    from marklatex.markup.note import read_note
    page = blocks_html(read_note(note + "\n", "Benchmark").blocks)
    page = re.sub(r"<pre.*?</pre>|<code.*?</code>|<(span|div) class=\"math[^\"]*\">.*?</\1>", " ", page,
                  flags=re.DOTALL)
    words = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return sorted(set(re.findall(r"\\[a-zA-Z]+\*?", words)))


def document_checks() -> dict[str, Callable[[Path], bool]]:
    """What LaTeX makes of a whole document, looked for in MarkLatex's exports."""
    def page(note: str, folder: Path) -> str:
        from marklatex.exporters import EXPORTERS
        path = folder / "note.html"
        EXPORTERS["html"].export("Note", note, str(folder), path)
        return path.read_text(encoding="utf-8")

    def latex_file(note: str, folder: Path) -> str:
        from marklatex.exporters import EXPORTERS
        path = folder / "note.tex"
        EXPORTERS["tex"].export("Note", note, str(folder), path)
        return path.read_text(encoding="utf-8")

    def pdf_size(note: str, folder: Path) -> tuple[int, int]:
        import pymupdf

        from marklatex.exporters import EXPORTERS
        path = folder / "note.pdf"
        EXPORTERS["pdf"].export("Note", note, str(folder), path)
        rect = pymupdf.open(stream=path.read_bytes())[0].rect
        return round(rect.width / 72 * 25.4), round(rect.height / 72 * 25.4)

    def included(folder: Path) -> bool:
        (folder / "Chapter 1.md").write_text("The chapter's own words.\n", encoding="utf-8")
        return "own words" in page("# Book\n\n![[Chapter 1]]\n", folder)

    bib = "```bibtex\n@book{knuth, author = {Knuth, Donald}, title = {The TeXbook}, year = 1984}\n```\n"
    table = "| \\multicolumn{2}{c}{Both} | |\n|--|--|\n| \\multirow{2}{*}{a} | b |\n| | c |\n"
    return {
        "\\cite and a numbered list of references": lambda folder: (
            "[1]" in (found := page(f"As \\cite{{knuth}} says.\n\n{bib}", folder)) and "references" in found),
        "\\index and \\printindex": lambda folder: 'class="index' in page(
            "A wave\\index{wave} here.\n\n\\printindex\n", folder),
        "\\multicolumn and \\multirow": lambda folder: all(
            mark in page(table, folder) for mark in ('colspan="2"', 'rowspan="2"')),
        "\\label and \\eqref": lambda folder: "(1)" in page(
            "\\begin{equation}\nE = mc^2 \\label{e}\n\\end{equation}\n\nSee \\eqref{e}.\n", folder),
        "numbered sections and \\ref": lambda folder: "section 1" in page(
            "---\nsection-numbers: yes\n---\n# T\n\n## Waves {#waves}\n\nSee section \\ref{waves}.\n",
            folder),
        "figure and table captions": lambda folder: "Table 1" in page(
            "| a |\n|---|\n| 1 |\n\nTable: Data\n", folder),
        "\\tableofcontents": lambda folder: "toc" in page("\\tableofcontents\n\n## One\n\n## Two\n", folder),
        "\\footnote": lambda folder: "footnote" in page("Words.\\footnote{A note.}\n", folder),
        "\\input of another note": included,
        "paper: a5 landscape": lambda folder: pdf_size("---\npaper: a5 landscape\n---\nWords.\n",
                                                       folder) == (210, 148),
        "align: justify": lambda folder: "justify" in page("---\nalign: justify\n---\nWords.\n", folder),
        "theorem in the LaTeX file": lambda folder: "\\begin{" in latex_file(
            "\\begin{theorem}\nA fact.\n\\end{theorem}\n", folder),
        "\\pageref (a page number)": lambda folder: "\\pageref" not in page(
            "## A {#a}\n\nOn page \\pageref{a}.\n", folder),
        "citations author-year (natbib's \\citep)": lambda folder: "Knuth" in page(
            f"---\ncitation-style: author-year\n---\nAs \\citep{{knuth}} says.\n\n{bib}", folder).split(
            "references")[0],
    }


def latex() -> dict[str, dict[str, str]]:
    """Each part's cases: "" when it passes, else what is wrong."""
    results: dict[str, dict[str, str]] = {part: {} for part in ("formulas draw", "formulas look", "words",
                                                                  "documents")}
    for case in cases.FORMULAS:
        results["formulas draw"][case] = "; ".join(formula_problems(case))
    for one, other in cases.SAME:
        same = same_picture(one, other)
        results["formulas look"][f"{one}  =  {other}"] = "" if same else (
            "not drawn" if same is None else "looks different")
    for one, other in cases.DIFFERENT:
        same = same_picture(one, other)
        results["formulas look"][f"{one}  ≠  {other}"] = "" if same is False else (
            "not drawn" if same is None else "looks the same")
    for line in cases.WORDS:
        results["words"][line] = " ".join(shown_commands(line))
    for name, note in cases.ENVIRONMENTS.items():
        results["words"][f"\\begin{{{name}}}" if " " not in name else name] = " ".join(shown_commands(note))
    for name, check in document_checks().items():
        with tempfile.TemporaryDirectory() as folder:
            try:
                results["documents"][name] = "" if check(Path(folder)) else "not as LaTeX makes it"
            except Exception as problem:                     # a check that fails is a gap, not a crash
                results["documents"][name] = f"failed: {problem!r}"[:80]
    return results


# ---------- the report ----------

def report_latex(now: dict[str, dict[str, str]], last: dict[str, dict[str, str]] | None) -> list[str]:
    """The table of scores, then what doesn't pass; returns what stopped working."""
    print("\nLaTeX                     passing           last run")
    total = passed = 0
    for part, found in now.items():
        good = sum(1 for problem in found.values() if not problem)
        total, passed = total + len(found), passed + good
        before = ""
        if last and part in last:
            was = sum(1 for problem in last[part].values() if not problem)
            before = f"{was}/{len(last[part])}" + (f"   ({good - was:+d})" if good != was else "")
        print(f"  {part:22} {good:4}/{len(found):<4} {100 * good / len(found):5.1f}%   {before}")
    print(f"  {'all':22} {passed:4}/{total:<4} {100 * passed / total:5.1f}%")
    broken, mended = [], []
    for part, found in now.items():
        failing = {case: problem for case, problem in found.items() if problem}
        if failing:
            print(f"\n  Not passing, {part}:")
            for case, problem in failing.items():
                print(f"    {case[:70]:70}  {problem[:60]}")
        if last and part in last:
            broken += [f"{part}: {case}" for case, problem in failing.items() if last[part].get(case) == ""]
            mended += [f"{part}: {case}" for case, problem in found.items()
                       if not problem and last[part].get(case)]
    if mended:
        print("\n  Working now, not in the last run:")
        print("".join(f"    {case}\n" for case in mended), end="")
    if broken:
        print("\n  STOPPED WORKING since the last run:")
        print("".join(f"    {case}\n" for case in broken), end="")
    return broken


def report_speed(now: dict[str, dict[str, float]], last: dict[str, dict[str, float]] | None) -> None:
    print("\nSpeed, in seconds          " + "".join(f"{name:>12}" for name in MEASURES))
    slower = []
    for note, times in now.items():
        if note == "(start)":
            continue
        cells = []
        for name in MEASURES:
            seconds = times.get(name)
            before = (last or {}).get(note, {}).get(name)
            mark = ""
            if seconds is not None and before:
                change = (seconds - before) / before
                if abs(change) > SLOWER and abs(seconds - before) >= 0.2:
                    mark = "+" if change > 0 else "-"
                    if change > 0:
                        slower.append(f"{note}, {name}: {before:.2f} -> {seconds:.2f} s")
            cells.append(f"{seconds:11.2f}{mark or ' '}" if seconds is not None else f"{'':12}")
        print(f"  {note[:26]:26}" + "".join(cells))
    notes = [times for note, times in now.items() if note != "(start)"]
    print(f"  {'all of them':26}" + "".join(f"{sum(times.get(name, 0) for times in notes):11.2f} "
                                             for name in MEASURES))
    start = now["(start)"]["load the app"]
    before = (last or {}).get("(start)", {}).get("load the app")
    print(f"  loading the app's code: {start:.2f} s" + (f" (last run {before:.2f} s)" if before else ""))
    print("  (+ slower, - faster than the last run, by more than 15%)")
    if slower:
        print("\n  Slower than the last run:")
        print("".join(f"    {line}\n" for line in slower), end="")


def load() -> float:
    """How busy the computer is: programs waiting for a CPU, over the last minute."""
    return os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0


def machine() -> str:
    return (f"{platform.system()} {platform.machine()}, {os.cpu_count()} CPUs, "
            f"Python {platform.python_version()}")


def main() -> int:
    parser = argparse.ArgumentParser(description="MarkLatex's benchmark: speed and LaTeX.")
    parser.add_argument("part", nargs="?", choices=("speed", "latex", "both"), default="both")
    parser.add_argument("--all", action="store_true", help="time all 10 sample notes, not 4")
    parser.add_argument("--repeat", type=int, default=3, help="runs of each time (the middle one counts)")
    parser.add_argument("--no-save", action="store_true", help="don't keep this run")
    parser.add_argument("--time", nargs=3, help=argparse.SUPPRESS)          # (in a new Python)
    args = parser.parse_args()
    warnings.filterwarnings("ignore")                # (matplotlib's, about fonts: not the benchmark's)
    if args.time:
        note, cache, kind = args.time
        print(json.dumps(time_note(Path(note), Path(cache), kind == "first")))
        return 0
    last_file = SAVED / "last.json"
    last = json.loads(last_file.read_text(encoding="utf-8")) if last_file.exists() else {}
    run = {"version": __version__, "date": datetime.now().isoformat(timespec="seconds"), "machine": machine()}
    print(f"MarkLatex {__version__} benchmark, {run['date'].replace('T', ' ')}, {run['machine']}")
    if last:
        elsewhere = "" if last.get("machine") == run["machine"] else f", on {last.get('machine')}"
        when = last["date"].replace("T", " ")
        print(f"compared with the last run: MarkLatex {last['version']}, {when}{elsewhere}")
    broken: list[str] = []
    if args.part in ("latex", "both"):
        run["latex"] = latex()
        broken = report_latex(run["latex"], last.get("latex"))
    if args.part in ("speed", "both"):
        print("\n(timing the samples, each in a new Python ...)", file=sys.stderr)
        run["load"] = load()                          # before: the benchmark's own helpers add to it
        run["speed"] = speed(args.all, args.repeat)
        report_speed(run["speed"], last.get("speed") if last.get("machine") == run["machine"] else None)
        print(f"  the computer's load when it started: {run['load']:.1f}"
              + (f" (last run {last['load']:.1f})" if "load" in last else ""))
        if run["load"] > (os.cpu_count() or 1) / 4:
            print("  Other programs were busy, so the times are longer than usual: close them and run it\n"
                  "  again before comparing.")
    if not args.no_save:
        SAVED.mkdir(exist_ok=True)
        kept = {**last, **run}                       # a part not run this time keeps its last result
        last_file.write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
        with open(SAVED / "history.jsonl", "a", encoding="utf-8") as history:
            history.write(json.dumps(run, ensure_ascii=False) + "\n")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
