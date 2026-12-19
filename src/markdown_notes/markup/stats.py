"""Counting words, for the status bar."""

from markdown_notes.markup.front_matter import split_front_matter

WORDS_PER_MINUTE = 200          # about how fast people read


def count_words(text: str) -> int:
    """Words are separated by spaces. Bits with no letters or digits, like "#",
    "-" or "**", are Markdown marks, so they don't count. Nor do the settings at
    the top of a note (front_matter)."""
    text = split_front_matter(text)[1]
    return sum(1 for part in text.split() if any(c.isalnum() for c in part))


def reading_minutes(words: int) -> int:
    if words == 0:
        return 0
    return max(1, round(words / WORDS_PER_MINUTE))
