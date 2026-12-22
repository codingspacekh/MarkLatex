"""marklatex --self-check: the installed app checks itself, without a window, before
an installer is published (tools/build_installer.py runs it on the app it built).
It checks what a missing file in the installer would break: the fonts, icons and styles,
the cheat sheets and samples, formulas, drawings, Khmer, every export, the licences and
tkinter. It prints what it checked, and ends with an error if anything is wrong.
"""
import os
import sys
import tempfile
from pathlib import Path

NOTE = """---
title: Self-check
style: textbook
watermark: DRAFT
page-border: double blue
---
# Self-check ក

A formula $\\frac{a}{b} = \\sqrt{x^2}$, a reaction $\\ce{2H2 + O2 -> 2H2O}$, H~2~O and a note[^1].
An icon :book:, an emoji 😀.

```plot
axes: x "x", y "y", numbers
curve: y = x^2 for x from -2 to 2
```

[^1]: Footnote.
"""


def check() -> int:
    from marklatex import __version__, about
    from marklatex.assets import GUIDES, SAMPLES
    from marklatex.exporters import EXPORTERS
    from marklatex.markup.formulas import formula
    from marklatex.models import updates

    done = []
    with tempfile.TemporaryDirectory() as folder:
        formula.use_cache_folder(Path(folder) / "cache")
        for kind in ("pdf", "html", "tex", "md"):
            path = Path(folder) / f"self-check.{kind}"
            EXPORTERS[kind].export("Self-check", NOTE, folder, path)
            if path.stat().st_size < 200:
                raise RuntimeError(f"the {kind} export is empty")
            done.append(kind)
        helper_draws(Path(folder) / "cache")
    guides, samples = list(GUIDES.glob("*.md")), list(SAMPLES.glob("*.md"))
    if not guides or not samples:
        raise RuntimeError("the cheat sheets or the samples are missing")
    licences = about.third_party_licences()
    if "contourpy" not in licences or "GNU GENERAL PUBLIC LICENSE" not in about.gpl_text():
        raise RuntimeError("the licences are missing")
    if not updates.whats_new(__version__):
        raise RuntimeError(f"whats-new.json has nothing for {__version__}")
    if not updates.secure_context().get_ca_certs():
        raise RuntimeError("no certificates to check updates come from GitHub")
    import tkinter
    tkinter.Tcl().eval("info patchlevel")                # Tcl's library files are there
    say(f"MarkLatex {__version__} self-check passed: exports {', '.join(done)}; "
        f"{len(guides)} cheat sheets, {len(samples)} samples; formula helper; licences; what's new; "
        "certificates; Tcl/Tk")
    return 0


def helper_draws(cache: Path) -> None:
    """The app started again as a formula helper (--draw-formulas, batch.py)
    draws a formula into the cache folder."""
    import json
    import subprocess

    from marklatex.markup.formulas import batch, formula
    request = ("\\int_0^1 x^3 \\, dx = \\tfrac{1}{4}", 12.0, 300, False)
    args, environment = batch.command(cache)
    subprocess.run(args, input=(json.dumps(request) + "\n").encode(), env=environment, timeout=180,
                   check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not formula.is_cached(*request):
        raise RuntimeError("a formula helper (--draw-formulas) drew nothing")


def say(line: str) -> None:
    """Printed, and written to MARKLATEX_CHECK_LOG if it is set: the Windows app has no
    console to print to (it is a window app), so the build reads the file."""
    if sys.stdout is not None:
        print(line)
    if os.environ.get("MARKLATEX_CHECK_LOG"):
        Path(os.environ["MARKLATEX_CHECK_LOG"]).write_text(line + "\n", encoding="utf-8")


def main() -> int:
    try:
        return check()
    except Exception as problem:                          # any failure fails the build
        say(f"MarkLatex self-check FAILED: {problem!r}")
        return 1
