"""Turns our blocks and spans into HTML, the language of web pages.

Try it from the project folder:   python -m marklatex.exporters.html_renderer
"""
import base64
import dataclasses
import re
from contextvars import ContextVar
from html import escape
from urllib.parse import quote

from marklatex.markup import plot
from marklatex.markup.alerts import word_color
from marklatex.markup.formulas import equations
from marklatex.markup.grid import in_order
from marklatex.markup.icons import ICON, NAME_OF
from marklatex.markup.khmer import KHMER_RUN, word_breaks
from marklatex.markup.latex.index import places
from marklatex.markup.latex.references import CONTENTS, PAGE, heading_id, label_id
from marklatex.markup.latex.table_spans import Cell, has_spans, merged
from marklatex.markup.list_looks import shown_marker
from marklatex.markup.numbering import CSS_KINDS, style_parts
from marklatex.markup.parser import Block, bare, block_words, every_block, parse, parse_inline, task
from marklatex.markup.shapes import shape_of
from marklatex.markup.spacing import Length, css_length, is_thin
from marklatex.markup.styles import LETTERS, SIDES, Look, look_of, paint

ALSO_TAGS = {"bold": "strong", "italic": "em", "underline": "u", "strike": "del", "mark": "mark"}
INLINE_TAGS = {"strike": "del", "mark": "mark", "kbd": "kbd", "sub": "sub", "sup": "sup", "underline": "u"}


# [words]{color=red} leaves these as they are.
UNCOLOURED = ("image", "badge", "shape", "fill", "space", "break", "index")
HOLDS_WORDS = ("badge", "shape", "styled")              # their text is Markdown: read again


CELL: ContextVar[int] = ContextVar("cell", default=0)   # in a table's cell: -1; a grid's: its columns
TEXT_POINTS: ContextVar[float] = ContextVar("text_points", default=11.5)   # the text's size in print
KHMER_WORDS: ContextVar[bool] = ContextVar("khmer_words", default=False)   # lines end between words
ANCHORS: ContextVar[bool] = ContextVar("anchors", default=False)   # headings get ids (blocks_html)

def icon_html(found: re.Match[str]) -> str:
    """:book: in the icons' font; a screen reader says its name."""
    name = NAME_OF[found[0]].replace("-", " ")
    return f'<span class="icon" role="img" aria-label="{name}">{found[0]}</span>'


def inline_html(text: str) -> str:
    parts = []
    spans = parse_inline(text)
    for span in spans:
        words = escape(span.text, quote=False)            # so "<" shows as "<", not a tag
        if KHMER_WORDS.get() and span.kind not in ("math", "code", "kbd", "image", *HOLDS_WORDS):
            words = KHMER_RUN.sub(whole_words, words)
        words = ICON.sub(icon_html, words)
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
            parts.append(f'<span class="badge badge-{escape(span.target)}">{inline_html(span.text)}</span>')
        elif span.kind == "shape":                        # [1]{.circle .blue}, [words]{.box}
            parts.append(shape_html(span.text, span.target))
        elif span.kind == "styled":                       # [words]{.key}, as its style says
            parts.append(f'<span style="{escape(words_css(look_of(span.target)))}">'
                         f"{inline_html(span.text)}</span>")
        elif span.kind == "font":                         # [សាលា]{font="Moul"}: its font first,
            family = css_name(span.target)                # then the page's for letters it lacks
            parts.append(f'<span class="font" style="font-family: {family}, var(--fonts)">{words}</span>')
        elif span.kind == "color":                        # [words]{color=red}
            colour = word_color(span.target)
            parts.append(f'<span style="color: {colour}">{words}</span>' if colour else words)
        elif span.kind == "image":
            wide = f' style="width: {picture_css(span.width)}"' if span.width else ""
            parts.append(f'<img alt="{escape(span.text)}" src="{escape(span.target)}"{wide} />')
        elif span.kind in INLINE_TAGS:                    # ~~gone~~ ==marked== H~2~O x^2^ <kbd>
            parts.append(f"<{INLINE_TAGS[span.kind]}>{words}</{INLINE_TAGS[span.kind]}>")
        elif span.kind == "footnote":                     # [^1]: its number, a link to its words
            parts.append(f'<sup class="footnote-ref"><a href="#fn-{words}" id="fnref-{words}">'
                         f"{words}</a></sup>")
        elif span.kind == "index":                        # \\index{wave}: a place to link to
            parts.append(f'<span id="idx-{escape(span.target)}"></span>')
        elif span.kind == "page":                         # \\pageref{fig:a}: no pages here, so a link
            parts.append(f'<a href="#{escape(label_id(span.target))}">{words}</a>')
        elif span.kind == "fill":                         # {fill}: a dotted line to write on
            length = f' style="width: {css_length(span.target)}"' if span.target else ""
            classes = "fill" + " fixed" * bool(span.target) + " solid" * ("solid" in span.also)
            parts.append(f'<span class="{classes}"{length}></span>')
        elif span.kind == "space" and is_thin(span.target):   # \\,: the line doesn't break there
            parts.append(f'<span style="padding-left: {css_length(span.target)}"></span>')
        elif span.kind == "space":                        # {space 2cm}, or what is left of the line
            parts.append(space_html(span.target) if span.target else '<span class="stretch"></span>')
        elif span.kind == "break":                        # a line that ended with \
            parts.append("<br />\n")
        else:
            parts.append(words)
        for look in span.also:                            # **bold and *italic***: both
            if look in ALSO_TAGS:
                parts[-1] = f"<{ALSO_TAGS[look]}>{parts[-1]}</{ALSO_TAGS[look]}>"
        if span.color and span.kind not in UNCOLOURED and (colour := word_color(span.color)):
            parts[-1] = f'<span style="color: {colour}">{parts[-1]}</span>'   # in [words]{color=red}
    if any(span.kind in ("fill", "space") and not span.target for span in spans):
        return fill_lines(parts)
    return "".join(parts)


def whole_words(khmer: re.Match[str]) -> str:
    """Khmer words for the web page: a browser may only end a line between two (<wbr>), as the
    PDF does. Left to itself it cuts the words its own list hasn't got."""
    words = word_breaks(khmer[0])
    return khmer[0] if len(words) < 2 else f'<span class="km">{"<wbr>".join(words)}</span>'


def words_css(look: Look) -> str:
    """A style's words (styles.py) for the browser: "color: #d1242f; font-weight: 700"."""
    css = [f"color: {look.colour()}"] * bool(look.colour())
    if look.back():
        css.append(f"background: {look.back()}; border-radius: 2px; padding: 0 0.15em")
    return "; ".join(css + letters_css(look))


def letters_css(look: Look, font: str = "font", usual: str = "--fonts") -> list[str]:
    css = []
    names = [css_name(look.get(font))] if look.get(font) else []
    if font == "font" and look.get("khmer-font"):         # (it has only Khmer letters: khmer_faces)
        names.insert(0, css_name(khmer_only(look.get("khmer-font"))))
    if names:
        css.append(f"font-family: {', '.join(names)}, var({usual})")
    if size := look.get("size"):                          # (--text: the page's own size)
        css.append(f"font-size: {size}" if size.endswith("em") else
                   f"font-size: calc(var(--text) * {look.times(TEXT_POINTS.get()):.4g})")
    for name, yes, no in (("bold", "font-weight: 700", "font-weight: 400"),
                          ("italic", "font-style: italic", "font-style: normal"),
                          ("underline", "text-decoration: underline", "text-decoration: none")):
        if (said := look.yes(name)) is not None:
            css.append(yes if said else no)
    return css


def khmer_only(name: str) -> str:
    """What the page calls a font that only its Khmer letters are taken from (khmer-font:)."""
    return f"{name} km"


def box_css(look: Look, usual: tuple[str, str] = ("2mm", "3mm"), padded: bool = True,
            fonts: str = "--fonts") -> str:
    """... and a style's box: its background, borders, room and place."""
    css = [f"{name}: {colour}" for name, colour in (("color", look.colour()), ("background", look.back()))
           if colour] + letters_css(look, usual=fonts)
    if look.is_box() and padded:
        css.append("padding: " + " ".join(look.padding(side, usual).css() for side in SIDES))
    for side, border in look.borders().items():
        width = max(border.width, 2.25) if border.style == "double" else border.width   # (3px: two lines)
        css.append(f"border-{side}: {width:g}pt {border.style} {border.paint()}")
    for name, wanted in (("radius", "border-radius"), ("indent", "margin-left"),
                         ("space-above", "margin-top"), ("space-below", "margin-bottom")):
        length = look.length(name)
        if length is not None:
            css.append(f"{wanted}: {length.css()}")
    if look.get("align"):
        css.append(f"text-align: {look.get('align')}")
    return "; ".join(css)


def heading_css(block: Block, look: Look) -> str:
    """A heading's style. The line under # and ## is there unless something else is drawn."""
    line = "" if block.level > 2 or look.usual_line() else "border-bottom: none; padding-bottom: 0; "
    return line + box_css(look, ("1mm", "2.5mm"), fonts="--heading-fonts")


def styled_html(block: Block) -> str:
    """::: theorem ... :::, a style of the note's own: a <div> as the style says."""
    look = block.look or Look()
    inside = "\n".join(block_html(inner) for inner in block.blocks)
    if not block.title:
        return f'<div class="styled" style="{escape(box_css(look))}">\n{inside}\n</div>'
    title, back = inline_html(block.title), look.back(name="title-background")
    ink = Look((("color", look.get("title-color")), ("background", look.get("title-background")))).colour()
    css = [f"color: {ink}"] * bool(ink) + letters_css(look.only(("title-font",)), "title-font")
    if not back:
        return (f'<div class="styled" style="{escape(box_css(look))}">\n<p class="styled-title" '
                f'style="{escape("; ".join(css))}">{title}</p>\n{inside}\n</div>')
    sides = [look.padding(side).css() for side in SIDES]  # its band is as wide as the box
    css += [f"background: {back}", f"padding: 1.2mm {sides[1]} 1.2mm {sides[3]}"]
    return (f'<div class="styled titled" style="{escape(box_css(look, padded=False))}">\n'
            f'<p class="styled-title" style="{escape("; ".join(css))}">{title}</p>\n'
            f'<div class="styled-inside" style="padding: {" ".join(sides)}">\n{inside}\n</div>\n</div>')


def shape_html(text: str, look: str) -> str:
    """A number in a circle, a square ..., or words in a box, in the colours of its look."""
    shape = shape_of(look)
    if shape is None:
        return inline_html(text)
    inside, edge, ink = shape.colors()
    paint = f"--in: {inside or 'transparent'}; --edge: {edge}; color: {ink}"
    return f'<span class="shape {shape.name}" style="{paint}"><span>{inline_html(text)}</span></span>'


def space_html(length: str) -> str:
    return f'<span class="space" style="width: {css_length(length)}"></span>'


def paragraph_html(block: Block) -> str:
    """<p>, its first line moved in if the note says so (indent: 1cm)."""
    words, row = inline_html(block.text), '<span class="fill-line">'
    if block.first and words.startswith(row):             # (a row of its own: a space in it)
        return f"<p>{row}{space_html(block.first)}{words.removeprefix(row)}</p>"
    style = f' style="text-indent: {css_length(block.first)}"' if block.first else ""
    return f"<p{style}>{words}</p>"


def fill_lines(parts: list[str]) -> str:
    """A line with a {fill} or a {space} in it becomes a row (.fill-line, a CSS flex box), so the
    fill can stretch to the line's end, as wide as what is left of it."""
    lines: list[list[str]] = [[]]
    for part in parts:
        if part == "<br />\n":
            lines.append([])
        else:
            lines[-1].append(part)
    def stretches(line: list[str]) -> bool:
        whole = ('<span class="fill"', '<span class="fill solid"', '<span class="stretch"')
        return any(part.startswith(whole) for part in line)
    return "\n".join(f'<span class="fill-line">{"".join(line)}</span>' if stretches(line)
                     else "".join(line) + "<br />" for line in lines).removesuffix("<br />")


def css_name(family: str) -> str:
    """A font's name for CSS, in quotes: 'Times New Roman'. (Quotes and the like are
    left out of it, so it can't end the style early.)"""
    return "'" + "".join(letter for letter in family if letter.isalnum() or letter in " -_") + "'"


def table_html(block: Block) -> str:
    """<table> with the header row in <thead>, written the way the markdown library does."""
    def inside(words: str) -> str:
        cell = CELL.set(-1)
        try:
            return inline_html(words)
        finally:
            CELL.reset(cell)

    def row(cells: list[Cell], tag: str) -> str:
        parts = []
        row_fill = next((cell.row_fill for cell in cells if cell.row_fill), "")   # \\rowcolor{gray}
        for cell in cells:
            align = cell.align or block.align[cell.column]
            css = [f"text-align: {align};"] * bool(align)
            if back := paint(cell.fill or row_fill, behind=True):
                css.append(f"background: {back};")
            style = f' style="{" ".join(css)}"' if css else ""
            span = (f' colspan="{cell.columns}"' if cell.columns > 1 else "") + \
                   (f' rowspan="{cell.rows}"' if cell.rows > 1 else "")
            parts.append(f"<{tag}{span}{style}>{inside(cell.text)}</{tag}>")
        return "<tr>\n" + "\n".join(parts) + "\n</tr>"
    if block.plain:
        cell = CELL.set(len(block.align))
        try:
            return grid_html(block)
        finally:
            CELL.reset(cell)
    if has_spans(block.rows):                             # \multicolumn, \multirow
        cells = merged(block.rows, len(block.align))
    else:
        cells = [[Cell(text, column) for column, text in enumerate(row)] for row in block.rows]
    lines = "".join(f" {name}" for name in block.style.split() if name != "headless")   # ::: table box
    css = f' style="{escape(table_css(block.look))}"' if block.look else ""
    lines += " own" * bool(css)                           # (table { ... } in the note's style)
    if block.style.startswith("headless"):                         # a form: no header row, page-wide
        rows = "".join(row(written, "td") + "\n" for written in cells)
        return f'<table class="headless{lines}"{css}>\n<tbody>\n{rows}</tbody>\n</table>'
    header, *body = cells
    rows = "".join(row(written, "td") + "\n" for written in body)
    kind = f' class="{lines.strip()}"' if lines else ""
    return f"<table{kind}{css}>\n<thead>\n{row(header, 'th')}\n</thead>\n<tbody>\n{rows}</tbody>\n</table>"


def table_css(look: Look) -> str:
    """A table's style: its letters, and what the page's CSS for table.own takes from it."""
    css = [f"color: {look.colour()}"] * bool(look.colour()) + letters_css(look)
    css += [f"background: {look.back()}"] * bool(look.back())
    head = Look((("color", look.get("header-color")), ("background", look.get("header-background"))))
    for name, colour in (("line", paint(look.get("line-color")) if look.get("line-color") else ""),
                         ("head", look.get("header-background") and (head.back() or "none")),
                         ("head-ink", head.colour()), ("stripe", look.back(name="stripe"))):
        css += [f"--{name}: {colour}"] * bool(colour)
    if any(look.get(f"padding-{side}") for side in SIDES):
        usual = ("1.3mm", "2mm")
        css.append("--pad: " + " ".join((look.length(f"padding-{side}") or Length.read(
            usual[side in ("left", "right")])).css() for side in SIDES))
    if look.get("align") in ("center", "right"):
        css.append("margin-left: auto" + "; margin-right: auto" * (look.get("align") == "center"))
    return "; ".join(css)


def list_css(block: Block) -> str:
    """list 2 { indent: 1cm; font: Battambang }, as the list's own style."""
    look = block.look or Look()
    said, letters = look.length("indent"), look.only(LETTERS)
    css = [f"padding-left: {said.css()}"] if said is not None else []
    css += [f"color: {letters.colour()}"] * bool(letters.colour()) + letters_css(letters)
    return f' style="{escape("; ".join(css))}"' if css else ""


PAGE_WIDTH = 760                                          # pixels: the web page's text (html_exporter)


def picture_css(width: str) -> str:
    """![cat](cat.png){width=45%}: how wide. A part of the text's width, in a table's cell too,
    where CSS would take it for a part of the cell."""
    cell = CELL.get()
    if not cell or not width.endswith("%"):
        return width
    part = float(width[:-1])
    if cell > 0:
        return f"{min(100.0, part * cell):g}%"
    return f"min({part:g}vw, {part * PAGE_WIDTH / 100:g}px)"


def grid_html(block: Block) -> str:
    """A ::: grid: its answers in a row that wraps. Each gets an equal share of the
    line, or more if it needs it; on a narrow page they go on to the next line."""
    items = [cell for cell in in_order(block.rows, block.down) if cell]
    count = len(block.align)
    if block.down:                                        # down each column: rows of a CSS grid
        cells = "".join(f"<div>{inline_html(item)}</div>\n" for item in items)
        return f'<div class="grid down" style="--rows: {len(block.rows)}">\n{cells}</div>'
    style = f"--share: calc((100% - {count} * 1.5em) / {count});"
    cells = "".join(f"<div>{inline_html(item)}</div>\n" for item in items)
    pictures = " pictures" * bool(block.align and block.align[0])
    return f'<div class="grid{pictures}" style="{style}">\n{cells}</div>'


def problems_html(source: str) -> str:
    """The lines of a ```plot block that couldn't be read, to go under its drawing."""
    return "".join(f'<p class="plot-problem">plot: {escape(problem, quote=False)}</p>'
                   for problem in plot.problems(source))


def block_html(block: Block) -> str:
    if block.label and ANCHORS.get():                     # a place for \\pageref to link to
        place = f'<a id="{escape(label_id(block.label))}"></a>'
        return place + block_html(dataclasses.replace(block, label=""))
    if block.small:                                       # ::: small: in a <div class="small">
        return f'<div class="small">{block_html(dataclasses.replace(block, small=False))}</div>'
    if block.kind == "heading":                           # ## Lesson {.band}: class="band"
        classes = f' class="{escape(block.style)}"' if block.style else ""
        anchor = f' id="{escape(heading_id(block.text))}"' if ANCHORS.get() else ""   # for a [TOC]
        if block.look:                                    # ... or as the note's style says
            classes += f' style="{escape(heading_css(block, block.look))}"'
        return f"<h{block.level}{anchor}{classes}>{inline_html(block.text)}</h{block.level}>"
    if block.kind == "toc":                               # [TOC]: links to the headings after it
        top = min((int(level) for level, _ in block.rows), default=1)
        items = "\n".join(f'<li class="toc-{int(level) - top}"><a href="#{escape(heading_id(words))}">'
                          f"{inline_html(words)}</a></li>" for level, words in block.rows)
        return f'<nav class="toc">\n<p class="toc-title">{CONTENTS}</p>\n<ul>\n{items}\n</ul>\n</nav>'

    if block.kind == "styled":                            # ::: theorem: a style of the note's own
        return styled_html(block)
    if block.kind == "caption":                           # Figure 1: words (captions.py)
        return f'<p class="caption">{inline_html(block.text)}</p>'
    if block.kind == "rule":
        return "<hr />"
    if block.kind == "space":                             # {vspace 1cm}
        return f'<div class="vspace" style="height: {css_length(block.style)}"></div>'
    if block.kind in ("placed", "indented"):              # ::: center, ::: indent 1cm
        inside = "\n".join(block_html(inner) for inner in block.blocks)
        look = f'class="{block.style}"' if block.kind == "placed" else \
            f'style="margin-left: {css_length(block.style)}"'
        return f"<div {look}>\n{inside}\n</div>"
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
        return f'<figure class="plot{place}"{style}>{image}{problems_html(block.text)}</figure>'
    if block.kind == "code":
        code = escape(block.text, quote=False)
        if block.language == "mermaid":                   # a diagram: the page draws it (Mermaid)
            return f'<pre class="mermaid">{code}\n</pre>'
        language = f' class="language-{escape(block.language)}"' if block.language else ""
        if block.plain:                                   # in its style's box (styled_blocks.py)
            return f'<pre class="bare{" " + block.style if block.style else ""}"><code{language}>' \
                   f"{code}\n</code></pre>"
        under = problems_html(block.text) if block.language == "plot" else ""
        return f"<pre><code{language}>{code}\n</code></pre>{under}"
    if block.kind == "table":
        return table_html(block)
    if block.kind == "math" and block.environment:        # \begin{align}: a \tag on each row
        left = " left" if block.style == "left" else ""
        latex = equations.written_out(block.text, block.environment, block.row_numbers, block.number,
                                      web=True)
        return f'<div class="math display{left}">{escape(latex, quote=False)}</div>'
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
        items = "\n".join(item_html(block, number, item) for number, item in enumerate(block.items))
        tasks = any(task(item)[0] is not None for item in block.items)
        if block.mark:                                    # markers of its own: list-numbers:, bullets:
            return f'<{tag} class="marked"{list_css(block)}>\n{items}\n</{tag}>'
        classes = ' class="contains-task-list"' if tasks else ""
        return f"<{tag}{list_attributes(block)}{classes}{list_css(block)}>\n{items}\n</{tag}>"
    if block.kind == "definitions":                       # Catalyst / : speeds up a reaction
        rows = "\n".join((f"<dt>{inline_html(word)}</dt>\n" if word else "")
                         + f"<dd>{inline_html(meaning)}</dd>" for word, meaning in block.rows)
        return f"<dl>\n{rows}\n</dl>"
    if block.kind == "index":                             # \\printindex: each word, and links
        lines = []                                        # to the sections it is in
        for level, words, see, marks in block.rows:
            links = [f'<a href="#idx-{number}">{inline_html(heading) if heading else "↑"}</a>'
                     for number, heading in places(block, marks)]
            more = ", ".join(links + ([f"<em>{escape(see)}</em>"] if see else []))
            lines.append(f'<p class="index-{level}">{inline_html(words)}{", " + more if more else ""}</p>')
        return f'<section class="index">\n<h2 id="index">{escape(block.title)}</h2>\n' + "\n".join(lines) + \
            "\n</section>"
    if block.kind == "bibliography" and block.style:      # citation-style: author-year: no numbers
        items = "\n".join(f"<li>{inline_html(words)}</li>" for words in block.items)
        return f'<ul class="references author-year">\n{items}\n</ul>'
    if block.kind == "bibliography":                      # the references: [1] its words
        items = "\n".join(f'<li id="ref-{number}"><span class="ref-label">[{number}]</span> '
                          f"{inline_html(words)}</li>" for number, words in enumerate(block.items, start=1))
        return f'<ol class="references">\n{items}\n</ol>'
    if block.kind == "footnotes":                         # at the note's end, numbered
        notes = "\n".join(f'<li id="fn-{number}">{inline_html(words)} '
                          f'<a href="#fnref-{number}" class="footnote-back">↩</a></li>'
                          for number, words in enumerate(block.items, start=1))
        return f"<section class=\"footnotes\">\n<hr />\n<ol>\n{notes}\n</ol>\n</section>"
    return paragraph_html(block)


def item_html(block: Block, number: int, item: str) -> str:
    """One <li>: a checkbox first for - [ ] and - [x] (as GitHub writes it), and its own
    number if the list's numbers skip (an answer key's 1. 7. 12.)."""
    ticked, words = task(item)
    box = kind = ""
    if ticked is not None:
        box = ('<input type="checkbox" class="task-list-item-checkbox" disabled'
               + (" checked" if ticked else "") + " /> ")
        kind = ' class="task-list-item"'
    value = f' value="{block.numbers[number]}"' if number < len(block.numbers) else ""
    under = block.nested.get(number, [])
    gap = block.look.length("gap") if block.look and number else None    # list { gap: 2mm }
    if gap is not None:
        value += f' style="margin-top: {gap.css()}"'
    if block.mark:                                        # its marker is words of the page's own
        value = value[value.index(" style"):] if gap is not None else ""
        alone = " alone" * (not words and bool(under))   # (VI. ក.: beside what is under it)
        marker = inline_html(shown_marker(block, number + 1))
        box = f'<span class="marker{alone}"><span>{marker}</span></span>{box}'
        if alone and bare(under[0]).kind == "math":             # level with the formula's middle
            box, under = f'<div class="beside">{box}{block_html(under[0])}</div>\n', under[1:]
    return f"<li{kind}{value}>{box}{inline_html(words)}{nested_html(under)}</li>"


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
    """With a [TOC] or a \\pageref, the headings and what has a name get ids, for links to go to."""
    anchors = ANCHORS.set(any(block.kind == "toc" or any(PAGE in words for words in block_words(block))
                              for block in every_block(blocks)))
    try:
        return "\n".join(block_html(block) for block in blocks)
    finally:
        ANCHORS.reset(anchors)


if __name__ == "__main__":
    from marklatex.models.starter_notes import FIRST_GUIDE, guides
    print(to_html(guides()[FIRST_GUIDE]))
