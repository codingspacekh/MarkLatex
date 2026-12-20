"""Turns our blocks and spans into HTML, the language of web pages.

Try it from the project folder:   python -m markdown_notes.markup.html_renderer
"""
import base64
import dataclasses
from html import escape
from urllib.parse import quote

from markdown_notes.markup import plot
from markdown_notes.markup.numbering import CSS_KINDS, style_parts
from markdown_notes.markup.parser import Block, parse, parse_inline


def inline_html(text: str) -> str:
    parts = []
    spans = parse_inline(text)
    for span in spans:
        words = escape(span.text, quote=False)            # so "<" shows as "<", not a tag
        if span.kind == "bold":
            parts.append(f"<strong>{words}</strong>")
        elif span.kind == "italic":
            parts.append(f"<em>{words}</em>")
        elif span.kind == "code":
            parts.append(f"<code>{words}</code>")
        elif span.kind == "math":                         # the web page draws it (KaTeX)
            parts.append(f'<span class="math">{words}</span>')
        elif span.kind == "link":
            parts.append(f'<a href="{escape(span.target)}">{words}</a>')
        elif span.kind == "wikilink":                     # a link to another exported note
            # quote() turns a space into %20, so "Science homework" is a working address
            parts.append(f'<a class="wikilink" href="{quote(span.target)}.html">{words}</a>')
        elif span.kind == "tag":
            parts.append(f'<span class="tag">{words}</span>')
        elif span.kind == "badge":                        # [EASY]{.green}
            parts.append(f'<span class="badge badge-{escape(span.target)}">{words}</span>')
        elif span.kind == "font":                         # [សាលា]{font="Moul"}: its font first,
            family = css_name(span.target)                # then the page's for letters it lacks
            parts.append(f'<span class="font" style="font-family: {family}, var(--fonts)">{words}</span>')
        elif span.kind == "image":
            parts.append(f'<img alt="{escape(span.text)}" src="{escape(span.target)}" />')
        elif span.kind == "fill":                         # {fill}: a dotted line to write on
            length = f' style="width: {span.target}"' if span.target else ""
            parts.append(f'<span class="fill{" fixed" if span.target else ""}"{length}></span>')
        elif span.kind == "break":                        # a line that ended with \
            parts.append("<br />\n")
        else:
            parts.append(words)
    if any(span.kind == "fill" and not span.target for span in spans):
        return fill_lines(parts)
    return "".join(parts)


def fill_lines(parts: list[str]) -> str:
    """A line with a {fill} in it becomes a row (.fill-line, a CSS flex box), so the
    fill can stretch to the line's end, as wide as what is left of it."""
    lines: list[list[str]] = [[]]
    for part in parts:
        if part == "<br />\n":
            lines.append([])
        else:
            lines[-1].append(part)
    return "\n".join(f'<span class="fill-line">{"".join(line)}</span>'
                     if any('class="fill"' in part for part in line) else "".join(line) + "<br />"
                     for line in lines).removesuffix("<br />")


def css_name(family: str) -> str:
    """A font's name for CSS, in quotes: 'Times New Roman'. (Quotes and the like are
    left out of it, so it can't end the style early.)"""
    return "'" + "".join(letter for letter in family if letter.isalnum() or letter in " -_") + "'"


def table_html(block: Block) -> str:
    """<table> with the header row in <thead>, written the way the markdown library does."""
    def row(cells: list[str], tag: str) -> str:
        parts = []
        for cell, align in zip(cells, block.align, strict=True):
            style = f' style="text-align: {align};"' if align else ""
            parts.append(f"<{tag}{style}>{inline_html(cell)}</{tag}>")
        return "<tr>\n" + "\n".join(parts) + "\n</tr>"
    if block.plain:
        return grid_html(block)
    if block.style == "headless":                         # a form: no header row, page-wide
        rows = "".join(row(cells, "td") + "\n" for cells in block.rows)
        return f'<table class="headless">\n<tbody>\n{rows}</tbody>\n</table>'
    header, *body = block.rows
    rows = "".join(row(cells, "td") + "\n" for cells in body)
    return f"<table>\n<thead>\n{row(header, 'th')}\n</thead>\n<tbody>\n{rows}</tbody>\n</table>"


def grid_html(block: Block) -> str:
    """A ::: grid: its answers in a row that wraps. Each gets an equal share of the
    line, or more if it needs it; on a narrow page they go on to the next line."""
    items = [cell for row in block.rows for cell in row if cell]
    count = len(block.align)
    style = f"--share: calc((100% - {count} * 1.5em) / {count});"
    cells = "".join(f"<div>{inline_html(item)}</div>\n" for item in items)
    return f'<div class="grid" style="{style}">\n{cells}</div>'


def block_html(block: Block) -> str:
    if block.small:                                       # ::: small: in a <div class="small">
        return f'<div class="small">{block_html(dataclasses.replace(block, small=False))}</div>'
    if block.kind == "heading":                           # ## Lesson {.band}: class="band"
        classes = f' class="{escape(block.style)}"' if block.style else ""
        return f"<h{block.level}{classes}>{inline_html(block.text)}</h{block.level}>"
    if block.kind == "rule":
        return "<hr />"
    if block.kind == "pagebreak":                         # printing starts a new page here
        return '<div class="page-break"></div>'
    if block.kind == "code" and block.language == "plot" and (svg := plot.svg_data(
            plot.beside_source(block.text) if plot.placement(block.text) else block.text)):
        picture = base64.b64encode(svg.encode("utf-8")).decode("ascii")   # SVG: sharp at any zoom
        place = f" plot-{side}" if (side := plot.placement(block.text)) else ""   # beside the words
        image = f'<img alt="drawing" src="data:image/svg+xml;base64,{picture}">'
        wide = plot.share(block.text)                     # place: right 50%
        style = f' style="width: {wide:.0%}"' if side and wide != plot.SHARE else ""
        if not side and (align := plot.alignment(block.text)) != "center":
            style = f' style="text-align: {align}"'
        return f'<figure class="plot{place}"{style}>{image}</figure>'
    if block.kind == "code":
        code = escape(block.text, quote=False)
        if block.language == "mermaid":                   # a diagram: the page draws it (Mermaid)
            return f'<pre class="mermaid">{code}\n</pre>'
        language = f' class="language-{escape(block.language)}"' if block.language else ""
        return f"<pre><code{language}>{code}\n</code></pre>"
    if block.kind == "table":
        return table_html(block)
    if block.kind == "math":                              # KaTeX puts a \tag at the right side
        tag = f" \\tag{{{block.number}}}" if block.number else ""
        left = " left" if block.style == "left" else ""  # formulas: left
        return f'<div class="math display{left}">{escape(block.text + tag, quote=False)}</div>'
    if block.kind == "frame":                             # ::: frame red: a box with red corners
        inside = "\n".join(block_html(inner) for inner in block.blocks)
        return f'<div class="frame frame-{escape(block.style)}">\n{inside}\n</div>'
    if block.kind == "quote":
        inside = "\n".join(block_html(inner) for inner in block.blocks)
        if block.alert:                                   # the same HTML GitHub makes
            title = f'<p class="markdown-alert-title">{inline_html(block.title)}</p>'
            return f'<div class="markdown-alert markdown-alert-{block.alert}">\n{title}\n{inside}\n</div>'
        return f"<blockquote>\n{inside}\n</blockquote>"
    if block.kind in ("list", "numbered"):
        tag = "ul" if block.kind == "list" else "ol"
        items = "\n".join(f"<li>{inline_html(item)}{nested_html(block.nested.get(number, []))}</li>"
                          for number, item in enumerate(block.items))
        return f"<{tag}{list_attributes(block)}>\n{items}\n</{tag}>"
    return f"<p>{inline_html(block.text)}</p>"


def list_attributes(block: Block) -> str:
    """<ol type="I" start="3">: HTML knows 1 A a I i. The two Khmer kinds, and a) b) with
    a bracket, are classes the HTML exporter's page has CSS for: "khmer-letters bracket"."""
    kind, bracket = style_parts(block.style)
    attributes = f' start="{block.start}"' if block.start != 1 else ""
    if kind in ("A", "a", "I", "i"):
        attributes = f' type="{kind}"' + attributes
    classes = [CSS_KINDS[kind]] * (kind in ("១", "ក")) + ["bracket"] * bracket
    return (f' class="{" ".join(classes)}"' if classes else "") + attributes


def nested_html(blocks: list[Block]) -> str:
    """The lists inside a list item, as the markdown library writes them."""
    return "".join(block_html(inner) + "\n" for inner in blocks)


def to_html(text: str) -> str:
    """The HTML for a whole note (just the body, not a full page)."""
    return blocks_html(parse(text))


def blocks_html(blocks: list[Block]) -> str:
    return "\n".join(block_html(block) for block in blocks)


if __name__ == "__main__":
    from markdown_notes.models.starter_notes import STARTER_NOTES
    print(to_html(STARTER_NOTES["Science homework"]))
