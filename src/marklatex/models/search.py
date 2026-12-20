"""Searching every note for some words, or for a pattern (a regular expression)."""
import re
from collections.abc import Iterable
from dataclasses import dataclass

MAX_RESULTS = 200
SNIPPET = 30                  # about how many characters of the line a result shows


class SearchError(Exception):
    """The pattern can't be used. The message is safe to show the user."""


@dataclass(frozen=True)
class Match:
    note: str             # which note
    line_number: int      # counting from 1, like the editor does
    line: str             # the whole line, to show in the results
    start: int            # where the match is inside the line
    end: int


def make_pattern(query: str, use_regex: bool = False) -> re.Pattern[str]:
    """Plain words or a regex, always ignoring upper/lower case."""
    if not use_regex:
        query = re.escape(query)              # "a.b" means a dot, not "any letter"
    try:
        return re.compile(query, re.IGNORECASE)
    except re.error as error:
        raise SearchError(f"That pattern has a mistake: {error}") from None


def search(notes: Iterable[tuple[str, str]], query: str, use_regex: bool = False) -> list[Match]:
    """notes is a list of (name, text). Returns a list of Match, at most MAX_RESULTS."""
    if not query.strip():
        return []
    pattern = make_pattern(query, use_regex)
    results: list[Match] = []
    for name, text in notes:
        for number, line in enumerate(text.split("\n"), start=1):
            for found in pattern.finditer(line):
                if found.start() == found.end():          # a pattern like "x*" can match nothing
                    continue
                results.append(Match(name, number, line, found.start(), found.end()))
                if len(results) >= MAX_RESULTS:
                    return results
    return results


def snippet(match: Match, width: int = SNIPPET) -> str:
    """A short piece of the line that always includes the match, with … where it was cut.

        "a long line where the word needle is far along"  ->  "…the word needle is far along"
    """
    line = match.line.rstrip()
    indent = len(line) - len(line.lstrip())
    begin = indent                                      # leave out spaces at the start
    if match.start - begin > width // 3:                # far along: start a bit before the match,
        begin = match.start - width // 3
        space = line.find(" ", begin, match.start)      # at the start of a word if there is one
        if space != -1:
            begin = space + 1
    end = max(begin + width, match.end)                 # never cut the match itself
    return (("…" if begin > indent else "") + line[begin:end]
            + ("…" if end < len(line) else ""))
