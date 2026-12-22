import base64
import mimetypes
import re
from html import escape
from pathlib import Path

from marklatex.exporters.base import Exporter
from marklatex.exporters.html_renderer import blocks_html, css_name
from marklatex.markup.alerts import (
    ALERT_COLORS,
    BADGE_COLORS,
    BAND_COLORS,
    alert_colors,
    badge_colors,
    band_colors,
    pale_band_colors,
)
from marklatex.markup.font_finder import FontFiles, find_font, fonts_named
from marklatex.markup.front_matter import (
    PLACE,
    columns,
    fill_in,
    font_size,
    hyphenates,
    is_khmer_digits,
    justified,
    margin_look,
    margin_values,
    paper,
    three_parts,
)
from marklatex.markup.note import Note, note_fonts
from marklatex.markup.numbering import CSS_KINDS, KHMER_LETTERS
from marklatex.markup.spacing import spacing

# Mermaid turns the text of each <pre class="mermaid"> into a drawing when the page opens.
# It comes from the internet, so without a connection the diagram's text is shown instead.
MERMAID = """<script type="module">
  import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
  mermaid.initialize({ startOnLoad: true });
</script>
"""

# KaTeX draws every formula: the LaTeX in each class="math" element. It also comes from
# the internet; without a connection the LaTeX itself is shown. An arc over AB (\arc{AB})
# is KaTeX's \overgroup.
KATEX = """<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16/dist/katex.min.css">
<style>   /* formulas: left */
  .math.left .katex-display { text-align: left; padding-left: 2em; }
  .math.left .katex-display > .katex { text-align: left; }
</style>
<script type="module">
  import katex from "https://cdn.jsdelivr.net/npm/katex@0.16/dist/katex.mjs";
  for (const element of document.querySelectorAll(".math")) {
    const latex = element.textContent.replace(/\\\\overset\\s*\\{\\\\frown\\}/g, "\\\\arc");   // wide
    katex.render(latex, element,
                 { displayMode: element.classList.contains("display"), throwOnError: false,
                   macros: { "\\\\arc": "\\\\overgroup{#1}", "\\\\overarc": "\\\\overgroup{#1}",
                             "\\\\wideparen": "\\\\overgroup{#1}", "\\\\overparen": "\\\\overgroup{#1}" } });
  }
</script>
"""

def list_selector(kind: str) -> str:
    """The CSS that picks a numbered list of this kind: ol[type="a" s], ol.khmer ..."""
    if kind in "AaIi":
        return f'ol[type="{kind}" s]'                       # (s: a and A are not the same)
    return f"ol.{CSS_KINDS[kind]}" if kind in "១ក" else "ol"


# ol.khmer (១. ២.) and ol.khmer-letters (ក. ខ.), and a) b) with a bracket for each kind.
LIST_CSS = "\n".join(
    [f"  ol.{name} {{ list-style-type: {name}; }}" for name in ("khmer", "khmer-letters")]
    + [f"  {list_selector(kind)}.bracket > li::marker {{ content: counter(list-item, {name}) \") \"; }}"
       for kind, name in CSS_KINDS.items()])

# Each kind of alert in its own colours: the line down its side, its title, and behind it.
ALERT_CSS = "\n".join(
    f"  .markdown-alert-{kind} {{ border-color: {strong}; background: {pale}; }}\n"
    f"  .markdown-alert-{kind} .markdown-alert-title {{ color: {strong}; }}"
    for kind in ALERT_COLORS for strong, pale in [alert_colors(kind)])
# Badges ([EASY]{.green}) and headings in a band (## Lesson {.band .blue}) in their colours.
HEADINGS = ":is(h1, h2, h3, h4, h5, h6)"
# ::: frame: a thin box with its corners in a colour (--c), drawn as 8 short bars: at
# each corner one across and one down.
BAR = "linear-gradient(var(--c), var(--c))"
FRAME_CSS = ("  .frame { border: 1px solid #d0d7de; padding: 4px 18px; margin: 16px 0; display: flow-root;\n"
             f"    background-repeat: no-repeat; background-image: {', '.join([BAR] * 8)};\n"
             f"    background-size: {', '.join(['16px 3px', '3px 16px'] * 4)};\n"
             "    background-position: top left, top left, top right, top right,\n"
             "      bottom left, bottom left, bottom right, bottom right; }")
BADGE_CSS = "\n".join(
    ["  .badge { font-size: 0.8em; font-weight: 600; padding: 1px 7px; border-radius: 4px; }",
     "  kbd { font: 0.85em var(--mono, monospace); padding: 1px 5px; border: 1px solid #c9d1d9;"
     " border-bottom-width: 2px; border-radius: 4px; background: #f6f8fa; }",
     "  mark { background: #fff3a3; padding: 0 2px; }",
     "  .task-list-item { list-style: none; } .task-list-item input { margin: 0 0.4em 0 -1.4em; }",
     "  dt { font-weight: 700; margin-top: 8px; } dd { margin: 2px 0 6px 1.6em; }",
     "  .footnotes { font-size: 0.85em; color: #57606a; margin-top: 32px; }",
     "  .footnotes hr { width: 30%; margin-left: 0; } .footnote-back { text-decoration: none; }",
     "  .index p { margin: 2px 0; } .index-1 { padding-left: 1.5em; } .index-2 { padding-left: 3em; }",
     "  .references { list-style: none; padding-left: 2.6em; } .references li { position: relative;"
     " margin: 4px 0; } .ref-label { position: absolute; left: -2.6em; }",
     "  nav.toc { margin: 12px 0 20px; } nav.toc ul { list-style: none; padding-left: 0; margin: 0; }",
     "  .toc-title { font-weight: 600; font-size: 1.15em; margin: 0 0 6px; }",
     "  nav.toc li { margin: 3px 0; } .toc-1 { padding-left: 1.5em; } .toc-2 { padding-left: 3em; }",
     "  nav.toc a { color: inherit; text-decoration: none; } nav.toc a:hover { text-decoration: underline; }",
     "  .band { padding: 4px 12px; border: none; border-radius: 4px; }",
     "  .grid { display: flex; flex-wrap: wrap; gap: 4px 1.5em; margin: 8px 0 16px; break-inside: avoid; }",
     "  .grid > div { flex: 0 1 auto; min-width: var(--share); }",
     # {fill}: dots to write on, to the end of the line (a line with one is a flex row)
     "  .fill-line { display: flex; align-items: baseline; gap: 0 0.3em; white-space: pre-wrap; }",
     "  .fill { flex: 1 1 3em; min-width: 3em; border-bottom: 1.5px dotted currentColor; }",
     "  .fill.fixed { flex: none; display: inline-block; vertical-align: baseline; margin: 0 0.2em; }",
     # {space 2cm}, {space} (what is left of its line), ::: center and ::: right
     "  .space { display: inline-block; } .stretch { flex: 1 1 0; } .fill-line { text-indent: 0; }",
     "  div.center { text-align: center; } div.right { text-align: right; }",
     "  div.center table { margin-left: auto; margin-right: auto; } div.right table { margin-left: auto; }",
     "  :is(div.center, div.right) :is(ul, ol, pre, table) { text-align: left; }",
     FRAME_CSS]
    + [f"  .frame-{name} {{ --c: {badge_colors(name)[0]}; }}" for name in BADGE_COLORS]
    + [f"  .badge-{name} {{ color: {words}; background: {back}; }}"
       for name in BADGE_COLORS for words, back in [badge_colors(name)]]
    # .band alone is dark ink; .band.blue (two classes) wins over it.
    + [f"  .band{'' if name == 'ink' else '.' + name} {{ background: {back}; color: {words}; }}"
       for name in BAND_COLORS for back, words in [band_colors(name)]]
    # ## Answer {.center .underline .blue}: a heading in the middle, underlined, blue; a pale
    # band ({.band .pale .orange}, three classes) wins over a dark one.
    + [f"  {HEADINGS}.center {{ text-align: center; }}",
       f"  {HEADINGS}.center, {HEADINGS}.underline {{ border-bottom: none; }}",
       f"  {HEADINGS}.underline {{ text-decoration: underline; text-underline-offset: 0.2em; }}"]
    + [f"  {HEADINGS}.{name}:not(.band) {{ color: {words}; }}"
       for name in BADGE_COLORS for words, _ in [badge_colors(name)]]
    + [f"  .band.pale{'' if name == 'ink' else '.' + name} {{ background: {back}; color: {words}; }}"
       for name in BAND_COLORS for back, words in [pale_band_colors(name)]])

# The same fonts as the PDF, from the internet like KaTeX. Without a connection the page
# uses the computer's own fonts instead.
FONT_LINKS = "\n".join(
    f'<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/{name}@5/{style}.css">'
    for name, style in [("source-sans-3", "400"), ("source-sans-3", "400-italic"), ("source-sans-3", "700"),
                        ("source-sans-3", "700-italic"), ("sora", "700"), ("source-code-pro", "400"),
                        ("kantumruy-pro", "400"), ("kantumruy-pro", "700")])   # (only Khmer pages load it)

PAGE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{title}</title>
{FONT_LINKS}
<style>
  body {{ --fonts: "Source Sans 3", system-ui, sans-serif; --heading-fonts: Sora, system-ui, sans-serif; }}
  :lang(km) body {{ --fonts: "Kantumruy Pro", system-ui, sans-serif; --heading-fonts: var(--fonts); }}
  body {{ font-family: var(--fonts); font-size: 17px; max-width: 760px;
         margin: 40px auto; padding: 0 16px; line-height: 1.6; color: #1f2328; }}
  h1, h2, h3, h4 {{ font-family: var(--heading-fonts); font-weight: 700; line-height: 1.25; }}
  /* a note in Khmer: Kantumruy Pro, for its Latin letters too, so they match (above) */
  :lang(km) .math .text {{ font-family: KaTeX_Main, "Kantumruy Pro", serif; }}   /* Khmer in a formula */
  h1, h2 {{ padding-bottom: 0.25em; border-bottom: 1px solid #d0d7de; }}
  hr {{ border: none; border-top: 1px solid #d0d7de; margin: 24px 0; }}
  code, pre {{ font-family: "Source Code Pro", Consolas, Menlo, monospace; font-size: 0.9em;
              background: #eaeef2; border-radius: 4px; }}
  code {{ padding: 1px 4px; }}
  pre {{ padding: 12px; overflow-x: auto; }}
  blockquote {{ margin: 0; padding-left: 16px; border-left: 4px solid #d0d7de; color: #57606a; }}
  .small {{ font-size: 0.85em; color: #57606a; }}
  p.caption {{ font-size: 0.9em; text-align: center; margin: 4px 0 16px; }}
  blockquote > :first-child, .markdown-alert > :nth-child(2) {{ margin-top: 0; }}
  blockquote > :last-child, .markdown-alert > :last-child {{ margin-bottom: 0; }}
  .markdown-alert {{ margin: 16px 0; padding: 8px 16px; border-left: 4px solid; border-radius: 0 6px 6px 0; }}
  .markdown-alert-title {{ margin: 0 0 6px; font-weight: 600; }}
  @counter-style khmer-letters {{ system: alphabetic; suffix: ". "; symbols: {KHMER_LETTER_SYMBOLS}; }}
{LIST_CSS}
{ALERT_CSS}
{BADGE_CSS}
  img {{ max-width: 100%; }}
  .tag {{ background: #d8f3f1; color: #1b7c83; padding: 1px 6px; border-radius: 10px; }}
  table {{ border-collapse: collapse; margin: 16px 0; }}
  th, td {{ border: 1px solid #d0d7de; padding: 6px 13px; }}
  th {{ background: #f0f2f4; }}
  table.headless {{ width: 100%; }}                 /* a form: its header row was empty */
  pre.mermaid {{ background: none; text-align: center; }}
  div.math {{ text-align: center; margin: 16px 0; overflow-x: auto; }}
  .page-break {{ border-top: 1px dashed #d0d7de; margin: 24px 0; }}
  figure.plot {{ margin: 16px 0; text-align: center; }}
  figure.plot img {{ max-width: 100%; }}
  .plot-problem {{ margin: 4px 0; color: #cf222e; font-size: 0.85em; }}
  /* place: right in a plot block: the drawing beside the words that follow it */
  figure.plot-right {{ float: right; width: 40%; margin: 4px 0 8px 20px; }}
  figure.plot-left {{ float: left; width: 40%; margin: 4px 20px 8px 0; }}
  h1, h2, h3, h4, hr, .page-break, figure.plot:not(.plot-right):not(.plot-left) {{ clear: both; }}
  .markdown-alert, pre, div.math {{ display: flow-root; }}   /* beside it, not under it */
  /* Printing (or saving as PDF from the browser): pages like a word processor's. */
  @media print {{
    body {{ margin: 0 auto; }}
    .page-break {{ break-after: page; border: none; margin: 0; }}
    p, li {{ orphans: 2; widows: 2; }}
    h1, h2, h3, h4, h5, h6 {{ break-after: avoid-page; }}
    tr, img, pre, div.math, figure, .markdown-alert-title {{ break-inside: avoid; }}
    /* a question stays with its drawing, and the drawing with its answers */
    p:has(+ figure.plot), figure.plot:has(+ .grid), p:has(+ .grid) {{ break-after: avoid; }}
  }}
{PAGE_CSS}
</style>
</head>
<body>
{body}
{scripts}</body>
</html>
"""


class HtmlExporter(Exporter):
    label = "Web page"
    extension = ".html"

    def write(self, note: Note, notes_folder: Path, path: Path) -> None:
        settings, title = note.settings, note.title
        body = self.fix_image_paths(blocks_html(note.blocks), notes_folder, self.embed)
        scripts = MERMAID if 'class="mermaid"' in body else ""     # only pages with diagrams
        if 'class="math' in body:                                  # or with formulas
            scripts += KATEX
        values = margin_values(settings, title)
        margins = page_css(settings, values)
        margins += print_layout(settings) + text_css(settings)
        links, fonts_css = font_css(note, notes_folder)
        margins += fonts_css
        lang = "km" if note.khmer else "en"                       # Khmer: its own font
        page = PAGE.format(title=escape(title), lang=lang, body=body, scripts=scripts, ALERT_CSS=ALERT_CSS,
                           BADGE_CSS=BADGE_CSS, FONT_LINKS=FONT_LINKS + links, PAGE_CSS=margins,
                           KHMER_LETTER_SYMBOLS=" ".join(f'"{letter}"' for letter in KHMER_LETTERS),
                           LIST_CSS=LIST_CSS)
        path.write_text(page, encoding="utf-8")

    @staticmethod
    def embed(image_path: Path) -> str | None:
        """Put the picture inside the page itself (a "data URL"), so the one .html
        file works anywhere, even without the images folder."""
        try:
            data = image_path.read_bytes()
        except OSError:
            return None                                  # missing: show the alt text instead
        kind = mimetypes.guess_type(image_path.name)[0] or "image/png"
        return f"data:{kind};base64,{base64.b64encode(data).decode('ascii')}"


def font_css(note: Note, notes_folder: str | Path) -> tuple[str, str]:
    """The fonts a note chooses (font:, khmer-font:, [words]{font="..."}).

    A browser looks along a list of fonts for each letter: "Georgia", "Battambang"
    writes the Latin letters in Georgia and the Khmer ones, which Georgia doesn't
    have, in Battambang. Each font is loaded from where the browser can find it: its
    file, if it is in the notes' fonts folder (put inside the page, like pictures),
    or Google's free fonts (from the internet, like the app's own fonts), or the
    computer, if it is installed there. Gives (links for the page's head, its CSS)."""
    settings = note.settings
    names = fonts_named(settings, note.blocks)
    if not names:
        return "", ""
    css, links = [], []
    for name in names:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        links += [f'<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/{slug}@5/{weight}.css">'
                  for weight in ("400", "700")]
        font = find_font(name, notes_folder)
        if font is not None and Path(notes_folder) / "fonts" in font.file("").parents:   # the notes' own
            css += font_faces(name, font)
    if settings.get("font", "").strip() or settings.get("khmer-font", "").strip():
        fonts = note_fonts(settings, note.khmer)       # (a browser finds them itself)
        listed = ", ".join(css_name(name) for name in fonts.names())
        heading = ", ".join(css_name(name) for name in fonts.heading_names())
        css.append(f"  body {{ --fonts: {listed}, system-ui, sans-serif; "
                   f"--heading-fonts: {heading}, var(--fonts); }}")
    return "\n" + "\n".join(links), "\n" + "\n".join(css)


def font_faces(name: str, font: FontFiles) -> list[str]:
    """@font-face rules with the font's files inside them, as data: addresses. (Not a
    collection of fonts, .ttc: a browser can't take one; it finds the font by name.)"""
    faces = []
    for style, path in font.files.items():
        if path.suffix.lower() == ".ttc":
            continue
        try:
            data = base64.b64encode(path.read_bytes()).decode("ascii")
        except OSError:
            continue
        kind = "opentype" if path.suffix.lower() == ".otf" else "truetype"
        faces.append(f"  @font-face {{ font-family: {css_name(name)}; "
                     f"src: url(data:font/{path.suffix[1:]};base64,{data}) format('{kind}'); "
                     f"font-weight: {700 if 'B' in style else 400}; "
                     f"font-style: {'italic' if 'I' in style else 'normal'}; }}")
    return faces


def page_css(settings: dict[str, str], values: dict[str, str]) -> str:
    """The header and footer of printed pages, in CSS's page margins. Browsers count
    the pages themselves: {page} becomes counter(page). Chrome and Edge show them.
    A margin holds plain words: **bold** loses its stars, and a logo, a band, a
    double line and page-start: are only in the PDF."""
    digits = ", khmer" if is_khmer_digits(settings) else ""
    boxes: list[str] = []                                  # every page's
    first: list[str] = []                                  # page 1's own
    for which, edge in (("header", "top"), ("footer", "bottom")):
        colour = margin_look(settings, which).colour                    # header-color: red
        strong = badge_colors(colour)[0] if colour else ""
        look = f'font: 9pt "Source Sans 3", system-ui, sans-serif; color: {strong or "#57606a"};'
        lines = [(boxes, settings.get(which, ""))]
        if f"first-{which}" in settings:                  # page 1's own: @page :first
            lines.append((first, settings[f"first-{which}"]))
        for into, line in lines:
            for text, side in zip(three_parts(line), ("left", "center", "right"), strict=True):
                content = css_content(plain_words(text), values, digits) if text else "none"
                if text or into is first:                  # (none: page 1 without this part)
                    into.append(f"    @{edge}-{side} {{ content: {content}; {look} }}")
    if not boxes and not first:
        return ""
    css = "  @page {\n    margin: 22mm 18mm;\n" + "\n".join(boxes) + "\n  }"
    return css + ("\n  @page :first {\n" + "\n".join(first) + "\n  }" if first else "")


def plain_words(text: str) -> str:
    """ "**Bac II** 2026" -> "Bac II 2026": a page's margin can't mix bold and plain."""
    text = re.sub("\ue003[^\ue003]*\ue003", "", text)      # (\index{} marks)
    return re.sub(r"(\*\*|__|\*|_)(.+?)\1", r"\2", text).replace("$", "")


def text_css(settings: dict[str, str]) -> str:
    """align: justify and hyphenate: yes, for the browser (which breaks words itself), and the
    note's spaces: line-spacing:, paragraph-gap:, list-indent:."""
    rules = []
    if justified(settings):
        rules.append("text-align: justify;")
    if hyphenates(settings):
        rules.append("hyphens: auto; -webkit-hyphens: auto;")
    said = spacing(settings)
    if said.line != 1:
        rules.append(f"line-height: {1.6 * said.line:.3g};")
    css = f"\n  p, li, dd {{ {' '.join(rules)} }}" if rules else ""
    if said.paragraph_gap is not None:
        css += f"\n  p {{ margin: 0 0 {said.paragraph_gap.css()}; }}"
    if said.list_indent is not None:
        css += f"\n  ul, ol {{ padding-left: {said.list_indent.css()}; }}"
    return css


def print_layout(settings: dict[str, str]) -> str:
    """columns: 2 and font-size: 9 in a note's settings, for the printed page. On
    screen the page stays one easy-to-read column."""
    rules = []
    count, size = columns(settings), font_size(settings)
    sheet = paper(settings)
    if sheet.chosen:                                       # paper: a5 landscape, margin: 2cm
        size_words = {"executive": "7.25in 10.5in"}.get(sheet.name, sheet.name.upper()
                                                      if sheet.name[0] in "ab" else sheet.name)
        margin = " ".join(f"{sheet.margins.get(side, 22.0 if side in ('top', 'bottom') else 18.0):g}mm"
                          for side in ("top", "right", "bottom", "left"))
        rules.append(f"    @page {{ size: {size_words}{' landscape' if sheet.landscape else ''}; "
                     f"margin: {margin}; }}")
    if count > 1:
        rules.append(f"    body {{ max-width: none; column-count: {count}; column-gap: 8mm; }}\n"
                     "    h1, h2, h3, h4 { break-after: avoid-column; }\n"
                     "    .page-break { break-after: page; }\n"
                     "    pre, table, figure, div.math { break-inside: avoid-column; }")
    if size:
        rules.append(f"    body {{ font-size: {min(max(size, 6), 16):g}pt; }}")
    return "\n  @media print {\n" + "\n".join(rules) + "\n  }" if rules else ""


def css_content(text: str, values: dict[str, str], digits: str = "") -> str:
    """ "Page {page} of {pages}" -> "Page " counter(page) " of " counter(pages).
    digits ", khmer" writes the numbers in Khmer: counter(page, khmer)."""
    text = fill_in(text, {name: value for name, value in values.items() if name not in ("page", "pages")})
    parts, at = [], 0
    for found in PLACE.finditer(text):
        if found[1].lower() in ("page", "pages"):
            parts.append(css_string(text[at:found.start()]))
            parts.append(f"counter({found[1].lower()}{digits})")
            at = found.end()
    parts.append(css_string(text[at:]))
    return " ".join(part for part in parts if part != '""') or '""'


def css_string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'
