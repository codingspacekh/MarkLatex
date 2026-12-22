"""Lets you start the app with:  python -m marklatex
Give it Markdown files to open them too:  python -m marklatex ~/Desktop/plan.md
python -m marklatex --self-check  checks the app without opening a window.
"""
import sys


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--draw-formulas":   # a helper (markup/formulas/batch.py)
        from marklatex.markup.formulas.batch import work
        sys.exit(work(sys.argv[2]))
    if sys.argv[1:] == ["--self-check"]:
        from marklatex.self_check import main as self_check
        sys.exit(self_check())
    from marklatex.app import run
    run([path for path in sys.argv[1:] if not path.startswith("-psn_")])   # (old macOS adds -psn_...)


if __name__ == "__main__":
    main()
