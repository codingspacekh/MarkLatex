"""Lets you start the app with:  python -m marklatex
Give it Markdown files to open them too:  python -m marklatex ~/Desktop/plan.md
"""
import sys

from marklatex.app import run


def main():
    run(sys.argv[1:])


if __name__ == "__main__":
    main()
