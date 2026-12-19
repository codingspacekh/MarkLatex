"""Lets you start the app with:  python -m markdown_notes
Give it Markdown files to open them too:  python -m markdown_notes ~/Desktop/plan.md
"""
import sys

from markdown_notes.app import run


def main():
    run(sys.argv[1:])


if __name__ == "__main__":
    main()
