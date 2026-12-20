"""Proves the LaTeX export works: every cheat sheet and sample is exported to .tex
and compiled with XeLaTeX, as someone who opens the file in Overleaf or TeX Live would.

    python tools/compile_tex.py out        (needs xelatex; the PDFs are left in out/)

Each file is compiled twice (a [TOC] needs the second time). For one that fails, the
lines of XeLaTeX's log around its errors are printed; the script fails if any did. A
letter the font doesn't have fails too: XeLaTeX only notes it in its log and leaves a gap.
"""
import subprocess
import sys
import time
from pathlib import Path

from marklatex import assets
from marklatex.exporters import EXPORTERS

ERRORS_SHOWN = 12                       # log lines shown around each error


def notes() -> list[Path]:
    return sorted(assets.GUIDES.glob("*.md")) + sorted(assets.SAMPLES.glob("*.md"))


def compile_one(note: Path, folder: Path) -> str:
    """"" if it compiled, or what XeLaTeX said was wrong."""
    name = note.stem.replace(" ", "-")
    tex = folder / f"{name}.tex"
    EXPORTERS["tex"].export(note.stem, note.read_text(encoding="utf-8"), str(note.parent), tex)
    for _ in range(2):
        done = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", f"-jobname={name}",
                               rf"\tracinglostchars=1 \input{{{tex.name}}}"],   # (a missing letter: logged)
                              cwd=folder, capture_output=True, text=True, errors="replace", timeout=600)
        if done.returncode != 0:
            return errors(folder / f"{name}.log")
    return missing_letters(folder / f"{name}.log")


def missing_letters(log: Path) -> str:
    """XeLaTeX's "Missing character: There is no □ (U+25A1) in font ..." lines."""
    text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
    return "\n".join(sorted({line for line in text.splitlines() if line.startswith("Missing character")}))


def errors(log: Path) -> str:
    """The log's error lines ("! ..."), each with what follows it."""
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else []
    found = [i for i, line in enumerate(lines) if line.startswith("!")]
    if not found:
        return "\n".join(lines[-ERRORS_SHOWN * 2:])
    return "\n...\n".join("\n".join(lines[i:i + ERRORS_SHOWN]) for i in found[:3])


def main() -> int:
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "tex-out").resolve()
    folder.mkdir(parents=True, exist_ok=True)
    failed = []
    for note in notes():
        start = time.monotonic()
        problem = compile_one(note, folder)
        took = time.monotonic() - start
        print(f"{'FAILED' if problem else 'ok':6}  {took:5.1f} s  {note.stem}", flush=True)
        if problem:
            failed.append(note.stem)
            print(problem + "\n", flush=True)
    print(f"\n{len(notes()) - len(failed)} of {len(notes())} compiled" +
          (f"; failed: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
