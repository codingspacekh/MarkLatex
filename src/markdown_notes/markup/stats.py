"""Counting words, for the status bar."""

WORDS_PER_MINUTE = 200          # about how fast people read


def count_words(text: str) -> int:
    """Words are separated by spaces. Bits with no letters or digits, like "#",
    "-" or "**", are Markdown marks, so they don't count."""
    return sum(1 for part in text.split() if any(c.isalnum() for c in part))


def reading_minutes(words: int) -> int:
    if words == 0:
        return 0
    return max(1, round(words / WORDS_PER_MINUTE))
