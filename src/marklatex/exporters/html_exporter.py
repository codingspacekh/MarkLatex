import base64
import mimetypes
import re
from html import escape
from pathlib import Path
from urllib.parse import quote

from marklatex.assets import FONT_FILES, ICON_FONT
from marklatex.exporters.base import Exporter
from marklatex.exporters.html_renderer import (
    KHMER_WORDS,
    TEXT_POINTS,
    blocks_html,
    css_name,
    inline_html,
    khmer_only,
)
from marklatex.markup.alerts import (
    ALERT_COLORS,
    BADGE_COLORS,
    BAND_COLORS,
    alert_colors,
    badge_colors,
    band_colors,
    pale_band_colors,
    word_color,
)
from marklatex.markup.font_finder import (
    KHMER_AIR,
    FontFiles,
    find_font,
    fonts_named,
    khmer_only_fonts,
    khmer_reach,
)
from marklatex.markup.front_matter import (
    FONT_SETTINGS,
    PLACE,
    columns,
    fill_in,
    font_size,
    has_header,
    hyphenates,
    is_khmer_digits,
    justified,
    margin_look,
    margin_values,
    paper,
    three_parts,
)
from marklatex.markup.icons import FAMILY, ICON, with_icons
from marklatex.markup.note import Note, note_fonts
from marklatex.markup.numbering import CSS_KINDS, KHMER_LETTERS
from marklatex.markup.page_border import Stroke, page_border
from marklatex.markup.spacing import spacing
from marklatex.markup.watermark import LETTER, Watermark, watermark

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
  li .math.left .katex-display { padding-left: 0; }   /* in a list: under its words */
  .math.left .katex-display > .katex { text-align: left; }
  .katex .tag { background: none; color: inherit; padding: 0; }   /* (1), not a #tag */
  .styled > div.math:only-child .katex-display { margin: 0.2em 0; }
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
  // On screen a formula too wide for the page scrolls. Paper can't: there it is made to fit.
  const PAPER = 640, wide = () => document.querySelectorAll(".math.display .katex");
  addEventListener("beforeprint", () => {
    for (const formula of wide()) {
      const box = formula.closest(".math"), room = PAPER * box.clientWidth / document.body.clientWidth;
      const needs = Math.max(...[...formula.querySelectorAll(".katex-html")].map(part => part.scrollWidth));
      if (needs > room) formula.style.fontSize = 1.21 * room / needs + "em";
    }
  });
  addEventListener("afterprint", () => { for (const formula of wide()) formula.style.fontSize = ""; });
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
FRAME_CSS = ("  .frame { border: 1px solid #d0d7de; padding: 0.25em 1.1em; margin: 1em 0;\n"
             "    display: flow-root;\n"
             f"    background-repeat: no-repeat; background-image: {', '.join([BAR] * 8)};\n"
             f"    background-size: {', '.join(['16px 3px', '3px 16px'] * 4)};\n"
             "    background-position: top left, top left, top right, top right,\n"
             "      bottom left, bottom left, bottom right, bottom right; }\n"
             "  .frame-plain { background-image: none; border-color: #57606a; }")
BADGE_CSS = "\n".join(
    ["  .badge { font-size: 0.8em; font-weight: 600; padding: 1px 7px; border-radius: 4px; }",
     "  kbd { font: 0.85em var(--mono, monospace); padding: 1px 5px; border: 1px solid #c9d1d9;"
     " border-bottom-width: 2px; border-radius: 4px; background: #f6f8fa; }",
     "  mark { background: #fff3a3; padding: 0 2px; }",
     "  .task-list-item { list-style: none; } .task-list-item input { margin: 0 0.4em 0 -1.4em; }",
     "  dt { font-weight: 700; margin-top: 0.5em; } dd { margin: 0.1em 0 0.4em 1.6em; }",
     "  .footnotes { font-size: 0.85em; color: #57606a; margin-top: 2.2em; }",
     "  .footnotes hr { width: 30%; margin-left: 0; } .footnote-back { text-decoration: none; }",
     "  .index p { margin: 2px 0; } .index-1 { padding-left: 1.5em; } .index-2 { padding-left: 3em; }",
     "  .references { list-style: none; padding-left: 2.6em; } .references li { position: relative;"
     " margin: 0.25em 0; } .ref-label { position: absolute; left: -2.6em; }"
     " .author-year { padding-left: 1.5em; } .author-year li { text-indent: -1.5em; }",
     "  nav.toc { margin: 0.7em 0 1.2em; } nav.toc ul { list-style: none; padding-left: 0; margin: 0; }",
     "  .toc-title { font-weight: 600; font-size: 1.15em; margin: 0 0 0.3em; }",
     "  nav.toc li { margin: 0.2em 0; } .toc-1 { padding-left: 1.5em; } .toc-2 { padding-left: 3em; }",
     "  nav.toc a { color: inherit; text-decoration: none; } nav.toc a:hover { text-decoration: underline; }",
     # ::: theorem ... :::, a style of the note's own (styles.py; its own look is in its style="")
     "  .styled { margin: 1em 0; display: flow-root; }",
     "  .styled-title { margin: 0 0 0.35em; font-weight: 700; }",
     "  .styled > :first-child, .styled-inside > :first-child { margin-top: 0; }",
     "  .styled > :last-child, .styled-inside > :last-child { margin-bottom: 0; }",
     "  .styled[style*='text-align'] :is(p, li, dd) { text-align: inherit; }",
     "  .styled-title + * { margin-top: 0; }",
     "  .styled.titled { overflow: hidden; } .styled.titled > .styled-title { margin: 0; }",
     "  .styled th { background: rgba(128, 128, 128, 0.15); } .styled :is(code, pre) { color: #1f2328; }",
     "  .band { padding: 0.2em 0.6em; border: none; border-radius: 4px; }",
     "  .grid { display: flex; flex-wrap: wrap; gap: 0.25em 1.5em; margin: 0.5em 0 1em;"
     " break-inside: avoid; }",
     "  .grid > div { flex: 0 1 auto; min-width: var(--share); }",
     "  .grid.pictures { text-align: center; justify-content: center; }",
     "  .grid.pictures > div { flex: 0 0 var(--share); }",
     "  td img, th img { vertical-align: middle; }",
     # {fill}: dots to write on, to the end of the line (a line with one is a flex row)
     "  .fill-line { display: flex; align-items: baseline; gap: 0 0.3em; white-space: pre-wrap; }",
     "  .fill { flex: 1 1 3em; min-width: 3em; border-bottom: 1.5px dotted currentColor; }",
     "  .fill.solid { border-bottom-style: solid; border-bottom-width: 1px; }",
     # [1]{.circle .blue}: a number in a shape (shapes.py). A diamond is cut out of two boxes,
     # its line's colour and then its own over it.
     "  .shape { display: inline-block; box-sizing: border-box; min-width: 1.6em; padding: 0 0.35em;"
     " line-height: 1.5; text-align: center; font-weight: 700; text-indent: 0; background: var(--in);"
     " border: 1px solid var(--edge); }",
     "  .shape.circle { border-radius: 1em; } .shape.rounded { border-radius: 0.35em; }",
     "  .shape.diamond { --far: calc(100% - 0.55em); --cut: polygon(0.55em 0, var(--far) 0, 100% 0.55em,"
     " 100% var(--far), var(--far) 100%, 0.55em 100%, 0 var(--far), 0 0.55em); border: none;"
     " padding: 1px 0.5em; background: var(--edge); clip-path: var(--cut); position: relative;"
     " isolation: isolate; }",
     "  .shape.diamond::before { content: ''; position: absolute; inset: 1.2px; z-index: -1;"
     " clip-path: var(--cut); background: linear-gradient(var(--in), var(--in)), white; }",
     "  .shape.box { font-weight: inherit; padding: 2px 0.4em; max-width: 100%; }",
     "  .marked { list-style: none; } .marked > li { position: relative; }",
     # (no wider than nothing: it sticks out to the left, on the first line of the item's words)
     "  .marker { display: inline-flex; justify-content: flex-end; width: 0; white-space: nowrap;"
     " text-indent: 0; } .marker > span { margin-right: 0.5em; }",
     "  .marker.alone { position: absolute; left: 0; } .beside { position: relative; }",
     "  .beside > .marker.alone { top: 50%; transform: translateY(-50%); }"
     " .beside > div.math { margin: 0.5em 0; }",
     "  .marked > li:has(> .marker .shape) { margin: 0.25em 0; }",
     "  .grid.down { display: grid; grid-auto-flow: column; grid-template-rows: repeat(var(--rows), auto);"
     " grid-auto-columns: 1fr; }",
     # ::: table no-lines, all-lines (a web page has them all already) and box
     "  table.no-lines :is(th, td) { border: none; } table.box { border: 1px solid #d0d7de; }",
     # table { ... } and code { ... } in the note's style (html_renderer.table_css)
     "  table.row-lines :is(th, td) { border-width: 0 0 1px; }",
     "  table.own { border-color: var(--line, #d0d7de); }",
     "  table.own :is(th, td) { border-color: var(--line, #d0d7de); padding: var(--pad, 0.35em 0.75em); }",
     "  table.own th { background: var(--head, #f0f2f4); color: var(--head-ink, inherit); }",
     "  table.own tbody tr:nth-child(even) { background: var(--stripe, none); }",
     "  pre.bare { padding: 0; margin: 0; } .styled :is(pre.bare, pre.bare code) { background: none;"
     " padding: 0; color: inherit; } pre.sized, pre.sized code { font-size: 1em; }",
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
  body {{ --text: 17px; font-family: var(--fonts); font-size: var(--text); max-width: 760px;
         margin: 40px auto; padding: 0 16px; line-height: 1.6; color: #1f2328; }}
  /* The gaps go with the text's size (em). A heading is nearer to its own words than to those above. */
  h1, h2, h3, h4 {{ font-family: var(--heading-fonts); font-weight: 700; line-height: 1.25;
                   margin: 1.4em 0 0.4em; }}
  h1 {{ margin: 1em 0 0.4em; }}
  :is(h1, h2, h3, h4) + :is(p, ul, ol) {{ margin-top: 0.5em; }}
  .vspace + * {{ margin-top: 0; }}   /* the gap above it is there already: only its own is more */
  .vspace + :is(h1, h2, h3, h4) {{ margin-top: 0.6em; }}
  /* a note in Khmer: Kantumruy Pro, for its Latin letters too, so they match (above) */
  :lang(km) .math .text {{ font-family: KaTeX_Main, "Kantumruy Pro", serif; }}   /* Khmer in a formula */
  h1, h2 {{ padding-bottom: 0.25em; border-bottom: 1px solid #d0d7de; }}
  .km {{ white-space: nowrap; }} .km wbr {{ white-space: normal; }}   /* Khmer: lines end between words */
  hr {{ border: none; border-top: 1px solid #d0d7de; margin: 1.4em 0; }}
  code, pre {{ font-family: "Source Code Pro", Consolas, Menlo, monospace; font-size: 0.9em;
              background: #eaeef2; border-radius: 4px; }}
  code {{ padding: 1px 4px; }}
  pre {{ padding: 0.8em; overflow-x: auto; }}
  blockquote {{ margin: 0; padding-left: 1em; border-left: 4px solid #d0d7de; color: #57606a; }}
  .small {{ font-size: 0.85em; color: #57606a; }}
  p.caption {{ font-size: 0.9em; text-align: center; margin: 0.25em 0 1.1em; }}
  blockquote > :first-child, .markdown-alert > :nth-child(2) {{ margin-top: 0; }}
  blockquote > :last-child, .markdown-alert > :last-child {{ margin-bottom: 0; }}
  .markdown-alert {{ margin: 1em 0; padding: 0.5em 1em; border-left: 4px solid; border-radius: 0 6px 6px 0; }}
  .markdown-alert-title {{ margin: 0 0 0.35em; font-weight: 600; }}
  @counter-style khmer-letters {{ system: alphabetic; suffix: ". "; symbols: {KHMER_LETTER_SYMBOLS}; }}
{LIST_CSS}
{ALERT_CSS}
{BADGE_CSS}
  img {{ max-width: 100%; }}
  .tag {{ background: #d8f3f1; color: #1b7c83; padding: 1px 6px; border-radius: 10px; }}
  table {{ border-collapse: collapse; margin: 1em 0; }}
  th, td {{ border: 1px solid #d0d7de; padding: 0.35em 0.75em; }}
  th {{ background: #f0f2f4; }}
  table.headless {{ width: 100%; }}                 /* a form: its header row was empty */
  pre.mermaid {{ background: none; text-align: center; }}
  div.math {{ text-align: center; margin: 1em 0; overflow-x: auto; }}
  .page-break {{ border-top: 1px dashed #d0d7de; margin: 24px 0; }}
  figure.plot {{ margin: 1em 0; text-align: center; }}
  figure.plot img {{ max-width: 100%; }}
  .plot-problem {{ margin: 0.3em 0; color: #cf222e; font-size: 0.85em; }}
  /* place: right in a plot block: the drawing beside the words that follow it */
  figure.plot-right {{ float: right; width: 40%; margin: 0.25em 0 0.5em 1.2em; }}
  figure.plot-left {{ float: left; width: 40%; margin: 0.25em 1.2em 0.5em 0; }}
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
        words = KHMER_WORDS.set(True)
        points = TEXT_POINTS.set(font_size(settings) or TEXT_POINTS.get())
        try:
            body = self.fix_image_paths(blocks_html(note.blocks), notes_folder, self.embed)
        finally:
            KHMER_WORDS.reset(words)
            TEXT_POINTS.reset(points)
        scripts = MERMAID if 'class="mermaid"' in body else ""     # only pages with diagrams
        if 'class="math' in body:                                  # or with formulas
            scripts += KATEX
        values = margin_values(settings, title)
        mark = watermark(settings, values)
        body += self.fix_image_paths(watermark_html(mark), notes_folder, self.embed) if mark else ""
        margins = page_css(settings, values) + (WATERMARK_CSS if mark else "")
        margins += print_layout(settings) + border_css(settings)
        margins += text_css(settings, *khmer_lines(note, notes_folder))
        links, fonts_css = font_css(note, notes_folder)
        margins += fonts_css
        if ICON.search(body + margins):
            data = base64.b64encode(ICON_FONT.read_bytes()).decode("ascii")
            margins += ICON_CSS.format(family=FAMILY, data=data)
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
                  for weight in web_weights(name)]
        font = find_font(name, notes_folder)
        own = font is not None and Path(notes_folder) / "fonts" in font.file("").parents   # the notes' own
        if font is not None and own:
            css += font_faces(name, font)
        if name in khmer_only_fonts(note.blocks):
            css += khmer_faces(name, slug, font if own else None)
    if any(settings.get(name, "").strip() for name in FONT_SETTINGS):
        fonts = note_fonts(settings, note.khmer)       # (a browser finds them itself)
        listed = ", ".join(css_name(name) for name in fonts.names())
        heading = ", ".join(css_name(name) for name in fonts.heading_names())
        css.append(f"  body, :lang(km) body {{ --fonts: {listed}, system-ui, sans-serif; "
                   f"--heading-fonts: {heading}, var(--fonts); }}")
    return "\n" + "\n".join(links), "\n" + "\n".join(css)


def web_weights(name: str) -> list[str]:
    """The files of a font to ask Google's free fonts for: "400", "700", "400-italic" ... Only the
    ones there are, if it is one of the app's."""
    files = FONT_FILES.get(name, {"": "", "B": ""})
    named = {"": "400", "B": "700", "I": "400-italic", "BI": "700-italic"}
    return [weight for style, weight in named.items() if style in files]


def khmer_faces(name: str, slug: str, font: FontFiles | None) -> list[str]:
    """@font-face rules for only a font's Khmer letters, so the Latin ones beside them keep
    their own font: h2 { khmer-font: Moul }. font: its files, to put in the page; else it comes
    from the computer or the internet."""
    if font is not None:
        faces = font_faces(khmer_only(name), font)
        return [face.replace(" }", " unicode-range: " + KHMER_RANGE + "; }") for face in faces]
    place = f"https://cdn.jsdelivr.net/npm/@fontsource/{slug}@5/files/{slug}-khmer-{{}}-normal.woff2"
    bold = find_font(name)
    weights = (("400", "400"), ("700", "700")) if bold and "B" in bold.files else (("400", "100 900"),)
    return [f"  @font-face {{ font-family: {css_name(khmer_only(name))}; font-weight: {weight}; "
            f"src: url({place.format(number)}) format('woff2')"
            + (f", local({css_name(name)}), local({css_name(name + ' Regular')})" if number == "400" else "")
            + f"; unicode-range: {KHMER_RANGE}; }}" for number, weight in weights]


KHMER_RANGE = "U+1780-17FF, U+19E0-19FF, U+200B-200D, U+25CC"

ICON_CSS = """
  @font-face {{ font-family: '{family}'; src: url(data:font/ttf;base64,{data}) format('truetype'); }}
  .icon {{ font-family: '{family}'; font-weight: 400; font-style: normal; line-height: 1; }}"""

WATERMARK_CSS = """
  .watermark { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center;
    overflow: hidden; pointer-events: none; user-select: none; z-index: -1; }   /* on each page, printed */
  .watermark.over { z-index: 9; }
  .watermark > div { transform: rotate(var(--turn)); white-space: nowrap; font-weight: 700; line-height: 1; }
  .watermark img { display: block; width: 100%; }"""


def watermark_html(mark: Watermark) -> str:
    """The watermark, behind the page (or over it), and on every page once it is printed."""
    page = "min(100vw, 210mm)"
    long = mark.width(1, 1.414)                            # of the page's width
    if mark.picture:
        width = f"{mark.points:g}pt" if mark.points else f"calc({page} * {long:.3g})"
        css, inside = f"width: {width}", f'<img alt="" src="{escape(mark.picture)}" />'
    else:
        # A browser can't be asked how wide words will be here: about 0.62 of a letter's height each
        # (Khmer: only the letters with a place of their own, a little wider)
        count = sum(0.8 if "ក" <= letter <= "ឳ" else 0 if "\u17b4" <= letter <= "\u17d3" else 0.62
                    for letter in plain_words(mark.words)) or 1
        size = f"{mark.points:g}pt" if mark.points else f"calc({page} * {min(long / count, LETTER):.3g})"
        font = f"font-family: {css_name(mark.font)}, var(--fonts); " if mark.font else ""
        css, inside = f"{font}font-size: {size}; color: {mark.colour}", inline_html(mark.words)
    return (f'\n<div class="watermark{" over" * mark.over}" aria-hidden="true" '
            f'style="opacity: {mark.opacity:g}; --turn: {-mark.angle:g}deg"><div style="{escape(css)}">'
            f"{inside}</div></div>")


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
        strong = margin_look(settings, which).ink_alone()               # header-color: red
        own = settings.get(f"{which}-font", "").strip()
        named = f"{css_name(own)}, " if own else ""
        look = f'font: 9pt {named}"Source Sans 3", "{FAMILY}", system-ui, sans-serif; ' \
            f'color: {strong or "#57606a"};'
        lines = [(boxes, settings.get(which, ""))]
        if f"first-{which}" in settings:                  # page 1's own: @page :first
            lines.append((first, settings[f"first-{which}"]))
        for into, line in lines:
            for text, side in zip(three_parts(line), ("left", "center", "right"), strict=True):
                content = css_content(plain_words(with_icons(text)), values, digits) if text else "none"
                if text or into is first:                  # (none: page 1 without this part)
                    into.append(f"    @{edge}-{side} {{ content: {content}; {look} }}")
    if not boxes and not first:
        return ""
    css = "  @page {\n    margin: 22mm 18mm;\n" + "\n".join(boxes) + "\n  }"
    for which, place in (("header", "before"), ("footer", "after")):
        if own := settings.get(f"{which}-font", "").strip():       # (a browser only fetches a font that
            css += (f"\n  body::{place} {{ content: 'Aក'; font-family: {css_name(own)}; "    # the page uses)
                    "position: absolute; visibility: hidden; }")
    return css + ("\n  @page :first {\n" + "\n".join(first) + "\n  }" if first else "")


def plain_words(text: str) -> str:
    """ "**Bac II** 2026" -> "Bac II 2026": a page's margin can't mix bold and plain."""
    text = re.sub("\ue003[^\ue003]*\ue003", "", text)      # (\index{} marks)
    return re.sub(r"(\*\*|__|\*|_)(.+?)\1", r"\2", text).replace("$", "")


WEB_LINE, HEADING_LINE = 1.6, 1.25                         # ems from one line to the next


def khmer_lines(note: Note, notes_folder: str | Path) -> tuple[float, float]:
    """The least room a line of words, and one of a heading, needs (ems) for the note's Khmer letters:
    more than usual if their font is a tall one."""
    if not note.khmer:
        return 0.0, 0.0
    chosen = note_fonts(note.settings, True, lambda name: find_font(name, notes_folder) is not None)

    def least(name: str) -> float:
        font = find_font(name, notes_folder)
        return 0.0 if font is None else sum(khmer_reach(str(font.file("")), font.face("")), KHMER_AIR)
    letters = chosen.khmer or chosen.text
    return least(letters), max(least(letters), least(chosen.heading))


def text_css(settings: dict[str, str], least: float = 0.0, heading: float = 0.0) -> str:
    """align: justify and hyphenate: yes, for the browser (which breaks words itself), and the
    note's spaces: line-spacing:, paragraph-gap:, list-indent:."""
    rules = []
    if justified(settings):
        rules.append("text-align: justify;")
    if hyphenates(settings):
        rules.append("hyphens: auto; -webkit-hyphens: auto;")
    said = spacing(settings)
    if said.line != 1 or least > WEB_LINE:                 # (tall Khmer letters: never on each other)
        rules.append(f"line-height: {max(WEB_LINE * said.line, least):.3g};")
    css = f"\n  p, li, dd {{ {' '.join(rules)} }}" if rules else ""
    if heading > HEADING_LINE:
        css += f"\n  h1, h2, h3, h4 {{ line-height: {heading:.3g}; }}"
    if said.paragraph_gap is not None:
        css += f"\n  p {{ margin: 0 0 {said.paragraph_gap.css()}; }}"
    if said.list_indent is not None:
        css += f"\n  ul, ol {{ padding-left: {said.list_indent.css()}; }}"
    if colour := word_color(settings.get("text-color", "")):
        css += f"\n  body {{ color: {colour}; }}"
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
        if sheet.facing:                                   # margin-inside: (page 1 is a right-hand one)
            inside, outside = (f"{sheet.margins.get(side, 18.0):g}mm" for side in ("left", "right"))
            rules += [f"    @page :right {{ margin-left: {inside}; margin-right: {outside}; }}",
                      f"    @page :left {{ margin-left: {outside}; margin-right: {inside}; }}"]
    if count > 1:
        rules.append(f"    body {{ max-width: none; column-count: {count}; column-gap: 8mm; }}\n"
                     "    h1, h2, h3, h4 { break-after: avoid-column; }\n"
                     "    .page-break { break-after: page; }\n"
                     "    pre, table, figure, div.math { break-inside: avoid-column; }")
    if size:
        rules.append(f"    body {{ --text: {min(max(size, 6), 16):g}pt; }}")
    return "\n  @media print {\n" + "\n".join(rules) + "\n  }" if rules else ""


def border_css(settings: dict[str, str]) -> str:
    """The border of printed pages: a picture as big as the page, in the box at its top left corner.
    (Browsers print it even with "Background graphics" off, and cut off what is put in a page's
    margins in any other way.)"""
    border = page_border(settings)
    if border is None:
        return ""
    sheet = paper(settings)
    sides = {side: sheet.margins.get(side, 22.0 if side in ("top", "bottom") else 18.0)
             for side in ("top", "right", "bottom", "left")}
    footer = any(settings.get(name) for name in ("footer", "first-footer", "last-footer"))
    sides = border.margins(sides, has_header(settings), footer)

    def page(which: str, sides: dict[str, float], drawn: bool) -> str:
        margin = " ".join(f"{sides[side]:.4g}mm" for side in ("top", "right", "bottom", "left"))
        content = border_picture(border.strokes(sheet.width, sheet.height, sides), border.colour,
                                 sheet.width, sheet.height) if drawn else "none"
        return f"    @page{which} {{ margin: {margin}; @top-left-corner {{ content: {content}; {CORNER} }} }}"
    every, turned = border.pages != "first", {**sides, "left": sides["right"], "right": sides["left"]}
    rules = [f"    @page {{ size: {sheet.width:g}mm {sheet.height:g}mm; }}", page("", sides, every)]
    if sheet.facing:
        rules.append(page(" :left", turned, every))
    if border.pages != "all":
        rules.append(page(" :first", sides, not every))
    inside = border.gap + border.thick                     # the header is in what is left of the margin
    for edge, near, far in (("top", "top", "bottom"), ("bottom", "bottom", "top")):
        side = far if border.around_text else near
        rules += [f"    @page {{ @{edge}-{place} {{ padding-{side}: {inside:.4g}mm; }} }}"
                  for place in ("left", "center", "right")]
    return "\n  @media print {\n" + "\n".join(rules) + "\n  }"


CORNER = "padding: 0; overflow: visible; vertical-align: top; text-align: left;"


def border_picture(strokes: list[Stroke], colour: str, width: float, height: float) -> str:
    """The lines as an SVG picture, in CSS."""
    paths = []
    for stroke in strokes:
        path = "".join(name + " ".join(f"{number:.3f}".rstrip("0").rstrip(".") for number in numbers)
                       for name, numbers in stroke.path)
        look = f"fill='none' stroke='{colour}' stroke-width='{stroke.width:.3f}'" if stroke.width else \
            f"fill='{colour}'"
        if stroke.dash:
            look += f" stroke-dasharray='{stroke.dash[0]:g} {stroke.dash[1]:.3f}'"
            look += "" if stroke.dash[0] else " stroke-linecap='round'"
        paths.append(f"<path d='{path}' {look}/>")
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{width:g}mm' height='{height:g}mm' "
           f"viewBox='0 0 {width:g} {height:g}'>{''.join(paths)}</svg>")
    written = quote(svg, safe=" =:/'")
    return f'url("data:image/svg+xml,{written}")'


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
