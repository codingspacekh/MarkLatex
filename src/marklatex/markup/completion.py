"""Suggestions while typing: what could come next, where the cursor is.

suggest() looks at the text before the cursor to see where it is: in the note's
settings at the top, in a ```plot drawing, in a ```variation table, in a formula,
or in plain Markdown. Then it lists what fits there and starts with what has been
typed: \\fr -> \\frac{}{} \\frac ..., cur -> curve: ..., ::: f -> ::: frame.

Like the formatting commands (format.py), it is plain Python: it gets the text and
the cursor's place, and gives back a Change, so it is tested with plain strings and
the editor (views/editor.py) only has to show the list.

A suggestion's text can hold CURSOR: the cursor goes there once it is put in, like
inside the first { } of \\frac{}{}.
"""
import re
from collections.abc import Callable
from dataclasses import dataclass

from marklatex.markup import list_looks, plot
from marklatex.markup.alerts import BADGE_COLORS
from marklatex.markup.format import Change
from marklatex.markup.front_matter import ALERT_KINDS, FONT_SETTINGS, NOTE_SETTINGS
from marklatex.markup.icons import GROUPS, OTHER_NAMES
from marklatex.markup.parser import MATH_FENCES, TABLE_LINES, ends_fence, is_fence
from marklatex.markup.shapes import BOX, SHAPES
from marklatex.markup.style_suggestions import Choice, app_first, font_use, in_look, in_sheet
from marklatex.markup.styles import Known

CURSOR = "‸"
MOST = 12                                                  # at most this many in the list
MOST_FONTS = 90                                            # ... of fonts: all the app's own


@dataclass(frozen=True)
class Suggestion:
    label: str                 # what the list shows
    text: str                  # what goes in (with CURSOR where the cursor goes)
    detail: str = ""           # a few words about it


@dataclass(frozen=True)
class Found:
    start: int                 # the typed words to replace: text[start:end]
    end: int
    items: list[Suggestion]


def accept(found: Found, item: Suggestion) -> Change:
    """The Change that puts the suggestion in place of what was typed."""
    words = item.text.replace(CURSOR, "")
    at = item.text.find(CURSOR)
    cursor = found.start + (at if at >= 0 else len(words))
    return Change(found.start, found.end, words, (cursor, cursor))


# ---------------------------------------------------------------- what can be suggested

def _latex(items: str) -> list[Suggestion]:
    """ "name=text|detail ..." lines -> suggestions, split by two spaces. text defaults to
    the name; the detail is after the last |, so a text can hold one: {c|c}."""
    found = []
    for line in items.strip().split("\n"):
        for entry in line.split("  "):
            if not entry.strip():
                continue
            head, _, detail = entry.strip().rpartition("|") if "|" in entry else (entry.strip(), "", "")
            name, _, text = head.partition("=")
            found.append(Suggestion("\\" + name, "\\" + (text or name), detail))
    return found


# In a formula, after a \. The first ones are the most used: they come first.
MATH_COMMANDS = _latex(r"""
frac=frac{‸}{}|fraction  dfrac=dfrac{‸}{}|big fraction  sqrt=sqrt{‸}|square root  sqrt[n]=sqrt[‸]{}|nth root
sum=sum_{‸}^{}|sum  prod=prod_{‸}^{}|product  int=int_{‸}^{}|integral  lim=lim_{x \to ‸}|limit
infty|infinity  to|arrow to  times|×  cdot|·  div|÷  pm|±  le|≤  ge|≥  neq|≠  approx|≈
text=text{‸}|words in a formula  boxed=boxed{‸}|a box round it  vec=vec{‸}|vector
overrightarrow=overrightarrow{‸}|vector AB  left(=left( ‸ \right)|tall brackets
ce=ce{‸}|a chemical equation: 2H2 + O2 -> 2H2O  xrightarrow=xrightarrow{‸}|an arrow with words over it
left[=left[ ‸ \right]|tall brackets  left\{=left\{ ‸ \right.|a system
begin{cases}=begin{cases} ‸ \\ \end{cases}|cases  begin{pmatrix}=begin{pmatrix} ‸ & \\ & \end{pmatrix}|matrix
begin{vmatrix}=begin{vmatrix} ‸ & \\ & \end{vmatrix}|determinant
begin{bmatrix}=begin{bmatrix} ‸ & \\ & \end{bmatrix}|matrix [ ]
begin{array}=begin{array}{c|c} ‸ \\ \hline \end{array}|table in a formula
begin{aligned}=begin{aligned} ‸ &= \\ &= \end{aligned}|lines lined up at =
alpha|α  beta|β  gamma|γ  delta|δ  epsilon|ε  varepsilon|ε  theta|θ  lambda|λ  mu|μ  pi|π
rho|ρ  sigma|σ  tau|τ  phi|φ  varphi|φ  omega|ω  Delta|Δ  Gamma|Γ  Theta|Θ  Lambda|Λ  Sigma|Σ
Phi|Φ  Omega|Ω  Pi|Π  partial|∂  nabla|∇
sin|sine  cos|cosine  tan|tangent  cot|cotangent  ln|natural log  log|log  exp|exponential
arcsin  arccos  arctan  sinh  cosh  tanh  det|determinant  max  min  gcd
Rightarrow|⇒  Leftarrow|⇐  Leftrightarrow|⇔  rightarrow|→  leftarrow|←  mapsto|↦  iff|⟺
in|∈  notin|∉  subset|⊂  subseteq|⊆  cup|∪  cap|∩  emptyset|∅  forall|∀  exists|∃
mathbb=mathbb{‸}|ℝ ℕ ℤ ℚ ℂ  mathbb{R}|real numbers  mathrm=mathrm{‸}|upright letters
mathbf=mathbf{‸}|bold  overline=overline{‸}|a line over it  underline=underline{‸}|a line under it
hat=hat{‸}|ˆ  bar=bar{‸}|¯  widehat=widehat{‸}|angle  tilde=tilde{‸}|~  dot=dot{‸}|derivative
equiv|≡  sim|∼  propto|∝  perp|⊥  parallel|∥  angle|∠  circ|∘ or °  degree|°
quad|a space  qquad|a big space  ldots|…  cdots|⋯  langle|⟨  rangle|⟩  lfloor|⌊  rfloor|⌋
binom=binom{‸}{}|n choose k  overset=overset{‸}{}|over  underbrace=underbrace{‸}_{}|brace
iint=iint_{‸}|double integral  oint=oint_{‸}|loop integral  nearrow|↗  searrow|↘
""")
# In plain words, after a \.
TEXT_COMMANDS = _latex(r"""
newpage|start a new page  pagebreak|start a new page  frac=frac{‸}{}|(in a formula)
cite=cite{‸}|cite a source: [1]  index=index{‸}|a word for the index  printindex|the index here
printbibliography|the references here  input=input{‸}|another note here  include=include{‸}|it, on a new page
multicolumn=multicolumn{2}{c}{‸}|a cell 2 columns wide  multirow=multirow{2}{*}{‸}|a cell 2 rows high
rowcolor=rowcolor{‸}|a colour behind this row  cellcolor=cellcolor{‸}|a colour behind this cell
ref=ref{‸}|the number of what has this name  eqref=eqref{‸}|an equation's number: (1)
autoref=autoref{‸}|Figure 1  cref=cref{‸}|fig. 1  pageref=pageref{‸}|the page it is on
nameref=nameref{‸}|its heading's words  citep=citep{‸}|cite a source, in brackets  citet=citet{‸}|Knuth [1]
newcommand=newcommand{\‸}{}|a command of your own  newtheorem=newtheorem{‸}{}|a box of your own, numbered
""")

FENCES = [Suggestion("plot", "plot\n‸\n```", "a graph or drawing"),
          Suggestion("variation", "variation\nx: ‸\nf'(x): \nf(x): \n```", "a table of variations"),
          Suggestion("style", "style\n‸\n```", "how this note looks: h2 { color: blue }"),
          Suggestion("mermaid", "mermaid\n‸\n```", "a diagram"),
          Suggestion("python", "python\n‸\n```", "Python code")]
DIVS = [Suggestion("frame", "frame ‸", "a frame with coloured corners (plain: only a thin box)"),
        Suggestion("list", "list ‸circle blue\n\n:::", "the lists inside: their numbers' shape and colour"),
        Suggestion("table", "table ‸no-lines\n\n:::", "the tables inside: no-lines, all-lines or box"),
        Suggestion("small", "small\n‸\n:::", "small grey words"),
        Suggestion("center", "center\n‸\n:::", "in the middle"),
        Suggestion("right", "right\n‸\n:::", "at the right side"),
        Suggestion("indent", "indent ‸1cm\n\n:::", "moved in, by a length or a name"),
        Suggestion("grid", "grid\n‸\n:::", "the list inside in columns"),
        Suggestion("grid down", "grid ‸2 down\n\n:::", "in columns, down each one first")]
ALERTS = [Suggestion(kind.upper(), f"{kind.upper()}]\n> ‸", "a box") for kind in ALERT_KINDS]
FILLS = [Suggestion("fill", "fill}‸", "dots to write on, to the end of the line"),
         Suggestion("fill 4cm", "fill ‸4cm}", "dots to write on, 4 cm long"),
         Suggestion("fill solid", "fill solid}‸", "a line to write on, not dots"),
         Suggestion("space", "space}‸", "an empty space, to the end of the line"),
         Suggestion("space 2cm", "space ‸2cm}", "an empty space: a length, or a name set at the top"),
         Suggestion("vspace 1cm", "vspace ‸1cm}", "an empty space down the page"),
         Suggestion("noindent", "noindent}‸", "this paragraph's first line isn't moved in")]
ICON_CHOICES = [Suggestion(f":{name}:", f":{name}:", "icon: " + group.lower())
                for group, names in GROUPS.items() for name in names] + \
    [Suggestion(f":{other}:", f":{other}:", f"icon: {name}") for other, name in OTHER_NAMES.items()]
COLOURS = list(BADGE_COLORS)                               # for badges, frames and headings
LOOKS = [Suggestion(look, look) for look in ("band", "pale", "center", "underline", *COLOURS)]


# The ```plot lines: their name and a start for them.
PLOT_LINES = {
    "axes": 'axes: x "x", y "y"‸', "curve": "curve: y = ‸ for x from -3 to 3",
    "line": "line: (‸0, 0) (1, 1)", "arrow": "arrow: (‸0, 0) (1, 1)", "point": 'point: (‸0, 0), label "A"',
    "points": "points: (‸0, 0) (1, 1)", "text": 'text: (‸0, 0) ""', "label": 'label: ‸A "A" above',
    "circle": "circle: (‸0, 0) radius 1", "ellipse": "ellipse: (‸0, 0) radius 2 by 1",
    "polygon": "polygon: ‸A B C", "rect": "rect: (‸0, 0) (2, 1)", "path": "path: (‸0, 0) (1, 1) (2, 0)",
    "fill": "fill: under y = ‸ for x from 0 to 1, pale blue",
    "arc": "arc: ‸O radius 1, from 0° to 90°", "sector": "sector: ‸O radius 1, from 0° to 90°",
    "angle": "angle: ‸A B C", "right angle": "right angle: ‸A B C", "length": 'length: ‸A B "5 cm"',
    "ticks": "ticks: ‸A B, A C", "grid": "grid: (‸0, 0) (4, 4)", "squares": "squares: (‸-5, -5) (5, 5)",
    "caption": 'caption: "‸"', "legend": "legend: ‸top right", "place": "place: right‸",
    "width": "width: ‸8", "height": "height: ‸5", "font": "font: ‸11", "align": "align: left‸",
    "axes 3d": "axes 3d: x, y, z‸", "projections": "projections: ‸A",
    "panel": 'panel: "‸"', "marks": "marks: (‸0, 0) (1, 0)",
    "wire": "wire: (‸0, 0) (1, 0)", "resistor": "resistor: (‸0, 0) (1, 0)", "cell": "cell: (‸0, 0) (1, 0)",
    "arrows": "arrows: (‸0, 0) (4, 0), 5, down", "ring": "ring: (‸0, 0), 6",
    "panels": "panels:‸", "frame": "frame‸",
    "bars": "bars: ‸Mon 3, Tue 5, Wed 2", "histogram": "histogram: ‸0 to 10: 4, 10 to 20: 7",
    "tree": "tree: ‸A 0.3 (B 0.6, B' 0.4), A' 0.7 (B 0.2, B' 0.8)",
    "lamp": "lamp: (‸0, 0) (1, 0)", "diode": "diode: (‸0, 0) (1, 0)", "led": "led: (‸0, 0) (1, 0)",
    "capacitor": "capacitor: (‸0, 0) (1, 0)", "switch": "switch: (‸0, 0) (1, 0)",
    "ammeter": "ammeter: (‸0, 0) (1, 0)", "voltmeter": "voltmeter: (‸0, 0) (1, 0)",
    "meter": 'meter: (‸0, 0) (1, 0) "G"', "inductor": "inductor: (‸0, 0) (1, 0)",
    "battery": "battery: (‸0, 0) (1, 0)", "variable resistor": "variable resistor: (‸0, 0) (1, 0)",
    "fuse": "fuse: (‸0, 0) (1, 0)", "motor": "motor: (‸0, 0) (1, 0)", "ground": "ground: (‸0, 0)",
    "box": "box: (‸0, 0, 0) (2, 3, 1)", "cube": "cube: (‸0, 0, 0), side 2",
    "prism": "prism: (‸0, 0, 0) (2, 0, 0) (0, 2, 0), height 3",
    "pyramid": "pyramid: (‸0, 0, 0) (2, 0, 0) (2, 2, 0) (0, 2, 0) to (1, 1, 3)",
    "cone": "cone: (‸0, 0) radius 1, height 2", "cylinder": "cylinder: (‸0, 0) radius 1, height 2",
    "sphere": "sphere: (‸0, 0) radius 1",
    "surface": "surface: z = ‸ for x from -2 to 2, y from -2 to 2",
}
PLOT_WORDS = (sorted(plot.FLAGS) + ["numbers", "equal", "exact", "both ends", *sorted(plot.SIDES)]
              + [name for name in plot.COLORS if name not in ("gray", "pale gray")])
PLOT_PHRASES = {"label": 'label "‸"', "x from": "x from ‸ to ", "y from": "y from ‸ to ",
                "radius": "radius ‸", "every": "every ‸", "side": "side ‸", "height": "height ‸"}
VARIATION_LINES = [Suggestion("x", "x: ‸", "the values of x"),
                   Suggestion("f'(x)", "f'(x): ‸", "signs: +, 0, -"),
                   Suggestion("f(x)", "f(x): ‸", "values: high or low"),
                   Suggestion("frame", "frame‸", "a line all round"),
                   Suggestion("ends", "ends: close‸", "the first and last values at the table's sides"),
                   Suggestion("align", "align: left‸", "at the left"),
                   Suggestion("width", "width: ‸", "cm"), Suggestion("height", "height: ‸", "cm"),
                   Suggestion("font", "font: ‸", "points"),
                   Suggestion("place", "place: right‸", "beside the words")]


# ---------------------------------------------------------------- where the cursor is

SETTING_LINE = re.compile(r"^[ \t]*[\w-]+[ \t]*:.*$|^[ \t]*$")    # (as front_matter reads them)
MATH_OPENERS = tuple(opener for opener, _ in MATH_FENCES) + tuple(closer for _, closer in MATH_FENCES)
WORD_BEFORE = re.compile(r"[\w'-]*$")


def where(text: str, offset: int) -> tuple[str, str]:
    """(place, the line so far): place is "settings", "plot", "variation", "style", "code",
    "math" or "text"."""
    before = text[:offset]
    lines = before.split("\n")
    line = lines[-1]
    if lines[0].strip() == "---" and len(lines) > 1 and all(SETTING_LINE.match(row) for row in lines[1:-1]):
        return "settings", line                          # (a --- rule with words under it isn't)
    fence, opening, math = "", "", False
    for row in lines[:-1]:
        if fence:
            fence, opening = ("", "") if ends_fence(row, opening) else (fence, opening)
        elif is_fence(row):
            fence, opening = (row.strip().strip("`").split() or ["code"])[0], row
        elif row.strip().startswith(MATH_OPENERS) and not closed_on_line(row):
            math = not math                                # $$ on its own line opens or closes
    if fence:
        return (fence if fence in ("plot", "variation", "style") else "code"), line
    if math or odd_dollars(line):
        return "math", line
    return "text", line


def closed_on_line(row: str) -> bool:
    """$$x^2$$ opens and closes on one line."""
    words = row.strip()
    return (words.startswith("$$") and words.endswith("$$") and len(words) > 4) or \
        (words.startswith(r"\[") and words.endswith(r"\]"))


def odd_dollars(line: str) -> bool:
    """True if the cursor is inside $...$ on this line: an odd number of $ before it."""
    return len(re.findall(r"(?<!\\)\$", line.replace("$$", ""))) % 2 == 1


# ---------------------------------------------------------------- the suggestions

def suggest(text: str, offset: int, forced: bool = False, fonts: tuple[str, ...] = (),
            known: Callable[[], Known] = Known, sheet: bool = False) -> Found | None:
    """What could go at the cursor, or None. Without forced (Ctrl+Space), something
    must have been typed first, so the list doesn't pop up all the time. fonts are
    the names of the fonts the computer has, for font: and {font="..."}. known() gives the
    styles there are: it is only asked where one could go. sheet: the text is a style file's."""
    if sheet:                                              # a style file: all of it is a style
        return style_found(in_sheet(text[:offset], fonts), offset, forced)
    place, line = where(text, offset)
    if place == "code":
        return None
    command = re.search(r"\\[a-zA-Z{(\[]*$", line)
    if command is not None and place != "settings":        # \fr -> \frac{}{}
        choices = MATH_COMMANDS if place in ("math", "plot") else TEXT_COMMANDS + MATH_COMMANDS
        return found(offset - len(command[0]), offset, command[0], choices, forced or len(command[0]) > 1)
    if place == "settings":
        return setting_suggestions(line, offset, forced, fonts, known)
    if place == "style":
        inside = text[:offset].rpartition("```style")[2].partition("\n")[2]
        return style_found(in_sheet(inside, fonts), offset, forced)
    if place == "plot":
        return plot_suggestions(line, offset, forced)
    if place == "variation":
        if ":" in line:
            return None
        typed = line.lstrip()
        return found(offset - len(typed), offset, typed, VARIATION_LINES, forced or bool(typed))
    return markdown_suggestions(line, offset, forced, fonts, known)


def style_found(asked: tuple[str, list[Choice]], offset: int, forced: bool) -> Found | None:
    """What style_suggestions.py found, for the list."""
    typed, choices = asked
    return found(offset - len(typed), offset, typed, [Suggestion(*choice) for choice in choices],
                 forced or bool(typed), MOST_FONTS)


def found(start: int, end: int, typed: str, choices: list[Suggestion], show: bool,
          most: int = MOST) -> Found | None:
    """The choices that start with what was typed (in that case first, then any case)."""
    if not show:
        return None
    exact = [item for item in choices if item.label.startswith(typed)]
    loose = [item for item in choices if item not in exact and item.label.lower().startswith(typed.lower())]
    items = (exact + loose)[:most]
    if not items or (len(items) == 1 and items[0].text.replace(CURSOR, "") == typed):
        return None                                        # nothing, or just what is there
    return Found(start, end, items)


def setting_suggestions(line: str, offset: int, forced: bool, fonts: tuple[str, ...] = (),
                        known: Callable[[], Known] = Known) -> Found | None:
    """In the settings at the top: a setting's name, or one of its values."""
    name, colon, value = line.partition(":")
    if not colon:
        typed = line.strip()
        choices = [Suggestion(key, f"{key}: ‸", setting.help) for key, setting in NOTE_SETTINGS.items()]
        return found(offset - len(typed), offset, typed, choices, forced or bool(typed))
    setting = NOTE_SETTINGS.get(name.strip().lower())
    values = setting.values.split() if setting else []
    if name.strip().lower() in FONT_SETTINGS:
        values = app_first(fonts, name.strip().lower() == "khmer-font")
    typed = value.lstrip()
    if name.strip().lower() == "style":                    # style: school, ex
        values, typed = list(known().files), value.rpartition(",")[2].lstrip()
    choices = [Suggestion(word, word, font_use(word)) for word in values]
    return found(offset - len(typed), offset, typed, choices, forced or bool(typed), MOST_FONTS)


def plot_suggestions(line: str, offset: int, forced: bool) -> Found | None:
    """In a ```plot block: a kind of line at its start, then the words after it."""
    kind, colon, rest = line.partition(":")
    if not colon:
        typed = line.lstrip()
        if "=" in typed:                                   # A = (1, 2): a named point
            return None
        choices = [Suggestion(name, start, start.partition(":")[2].replace(CURSOR, "").strip()[:28])
                   for name, start in PLOT_LINES.items()]
        return found(offset - len(typed), offset, typed, choices, forced or bool(typed))
    last = re.split(r",\s*|:\s*", line)[-1]               # the part being written now
    word = WORD_BEFORE.search(last)
    typed = word[0] if word and not last.endswith(" ") else ""
    if '"' in last.replace('""', "") and last.count('"') % 2:   # inside "words": nothing
        return None
    choices = [Suggestion(word, word) for word in PLOT_WORDS]
    choices += [Suggestion(name, start) for name, start in PLOT_PHRASES.items()]
    whole = last.lstrip()                                  # "x fr" -> x from (two words)
    if " " in whole and (two := found(offset - len(whole), offset, whole, choices, True)) is not None:
        return two
    if typed != last.strip() and not forced:              # else only at the start of a part
        return None
    return found(offset - len(typed), offset, typed, choices, forced or bool(typed))


def markdown_suggestions(line: str, offset: int, forced: bool, fonts: tuple[str, ...] = (),
                         known: Callable[[], Known] = Known) -> Found | None:
    """```plot, ::: frame, > [!NOTE], ## Title {.band}, [words]{font="Moul"}, {fill}."""
    if family := re.search(r'\]\{\s*font\s*=\s*"([^"}]*)$', line):    # [words]{font="Mo
        choices = [Suggestion(name, f'{name}"}}', font_use(name)) for name in app_first(fonts, False)]
        return found(offset - len(family[1]), offset, family[1], choices, True, MOST_FONTS)
    if look := re.search(r'\]\{\s*style\s*=\s*"([^"}]*)$', line):     # [words]{style="col
        return style_found(in_look(look[1], "words", fonts), offset, True)
    if name := re.search(r"(?:^|[\s(\[*])(:[a-z-]*)$", line):    # :boo -> :book:
        return found(offset - len(name[1]), offset, name[1], ICON_CHOICES, forced or len(name[1]) > 1,
                     MOST_FONTS)
    if brace := re.search(r"!\[[^\]]*\]\([^)\s]+\)\{([a-z]*)$", line):    # ![cat](cat.png){
        return found(offset - len(brace[1]), offset, brace[1],
                     [Suggestion("width", "width=‸%}", "how wide it is: 45% of the text, 4cm")], True)
    if brace := re.search(r"\]\{([fs][a-z]*)$", line):          # [words]{f
        return found(offset - len(brace[1]), offset, brace[1],
                     [Suggestion("font", 'font="‸"}', "these words in another font"),
                      Suggestion("style", 'style="‸"}', "how these words look: color: red; bold: yes")], True)
    if fence := re.fullmatch(r" {0,3}```(\w*)", line):
        return found(offset - len(fence[1]), offset, fence[1], FENCES, forced or bool(fence[1]))
    if div := re.fullmatch(r"\s*:::+\s*([^\s{}]*)", line):
        own = [Suggestion(name, f"{name} ‸\n\n:::", "a style of your own") for name in known().names]
        return found(offset - len(div[1]), offset, div[1], own + DIVS, forced or bool(div[1]))
    if frame := re.fullmatch(r"\s*:::+\s*frame\s+(\w*)", line):
        colours = [Suggestion(colour, colour) for colour in [*COLOURS, "plain"]]
        return found(offset - len(frame[1]), offset, frame[1], colours, True)
    if said := re.fullmatch(r"\s*:::+\s*(list|table)\s+(?:[\w-]+\s+)*([\w-]*)", line):
        words = [*list_looks.LOOKS, *COLOURS, *list_looks.BULLET_NAMES] if said[1] == "list" else TABLE_LINES
        choices = [Suggestion(word, word) for word in words if word[0].isalpha()]
        return found(offset - len(said[2]), offset, said[2], choices, True)
    if shaped := re.search(r"(?<!^)\]\{(?:[^{}]*\s)?\.([^\s{}.]*)$", line):  # [1]{.cir, [EASY]{.gr
        looks = (*known().names, *SHAPES, BOX, "solid", "outline", *COLOURS, "underline")
        choices = [Suggestion(look, look) for look in looks]
        return found(offset - len(shaped[1]), offset, shaped[1], choices, True)
    if alert := re.fullmatch(r"\s*>\s*\[!(\w*)", line):
        return found(offset - len(alert[1]), offset, alert[1], ALERTS, True)
    if look := re.search(r"^#{1,6}\s.*\{[^}]*\.([^\s{}.]*)$", line):
        own = [Suggestion(name, name, "a style of your own") for name in known().names]
        return found(offset - len(look[1]), offset, look[1], own + LOOKS, True)
    if fill := re.search(r"(?<!\])\{([fsvn][a-z]*)$", line):       # Name: {fi, {sp
        return found(offset - len(fill[1]), offset, fill[1], FILLS, True)
    return None
