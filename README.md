# Markdown Notes

A notes editor for Markdown files, built with Python and CustomTkinter.

## Install and run

    pip install -e .
    python -m markdown_notes

Your notes are plain .md files in a folder called MarkdownNotes/notes in your home folder.

## Test

    pip install -e ".[dev]"     # once: the test extras, the linter and the type checker
    python -m unittest          # the tests
    ruff check .                # the linter: mistakes, likely bugs, untidy imports
    mypy                        # the type checker, for models/, markup/ and exporters/

All three run on Windows, macOS and Linux for every push (see .github/workflows/tests.yml).

## Folders

    pyproject.toml          the project: name, version, what to install
    src/markdown_notes/     the app, as a Python package
        __main__.py         python -m markdown_notes starts here
        app.py              builds the models, views and presenters and connects them
        config.py           fixed settings: names, sizes, folders
        models/             data and rules, no widgets: notes on disk
        views/              CustomTkinter widgets, no rules
        presenters/         the middle: react to the views, use the models, update the views
    tests/                  unittest checks
