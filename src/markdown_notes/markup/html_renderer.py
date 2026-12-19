"""Turns our blocks and spans into HTML, the language of web pages.

Try it from the project folder:   python -m markdown_notes.markup.html_renderer
"""
from html import escape
from urllib.parse import quote

from markdown_notes.markup.parser import Block, parse, parse_inline


def inline_html(text: str) -> str:
    parts = []
    for span in parse_inline(text):
        words = escape(span.text, quote=False)            # so "<" shows as "<", not a tag
        if span.kind == "bold":
            parts.append(f"<strong>{words}</strong>")
        elif span.kind == "italic":
            parts.append(f"<em>{words}</em>")
        elif span.kind == "code":
            parts.append(f"<code>{words}</code>")
        elif span.kind == "link":
            parts.append(f'<a href="{escape(span.target)}">{words}</a>')
        elif span.kind == "wikilink":                     # a link to another exported note
            # quote() turns a space into %20, so "Science homework" is a working address
            parts.append(f'<a class="wikilink" href="{quote(span.target)}.html">{words}</a>')
        elif span.kind == "tag":
            parts.append(f'<span class="tag">{words}</span>')
        elif span.kind == "image":
            parts.append(f'<img alt="{escape(span.text)}" src="{escape(span.target)}" />')
        else:
            parts.append(words)
    return "".join(parts)


def block_html(block: Block) -> str:
    if block.kind == "heading":
        return f"<h{block.level}>{inline_html(block.text)}</h{block.level}>"
    if block.kind == "rule":
        return "<hr />"
    if block.kind == "code":
        return f"<pre><code>{escape(block.text, quote=False)}\n</code></pre>"
    if block.kind == "quote":
        return f"<blockquote>\n<p>{inline_html(block.text)}</p>\n</blockquote>"
    if block.kind in ("list", "numbered"):
        tag = "ul" if block.kind == "list" else "ol"
        items = "\n".join(f"<li>{inline_html(item)}</li>" for item in block.items)
        return f"<{tag}>\n{items}\n</{tag}>"
    return f"<p>{inline_html(block.text)}</p>"


def to_html(text: str) -> str:
    """The HTML for a whole note (just the body, not a full page)."""
    return "\n".join(block_html(block) for block in parse(text))


if __name__ == "__main__":
    from markdown_notes.models.starter_notes import STARTER_NOTES
    print(to_html(STARTER_NOTES["Science homework"]))
