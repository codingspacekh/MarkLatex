"""What the suggestions list can hold (completion.py chooses from it): LaTeX's commands and
environments, the starts of blocks, the /snippets, the lines of a drawing.

Only what the app can read belongs here: tests/test_completion.py draws every formula command,
and reads every snippet and environment.

In a text, CURSOR is where the cursor goes. More of them are the places Tab goes to next, as
is every empty { } or "" after the first, and the end (stops() in completion.py).
"""
from dataclasses import dataclass

from marklatex.markup import plot
from marklatex.markup.alerts import BADGE_COLORS
from marklatex.markup.formulas.units import POWERS, PREFIXES, UNITS
from marklatex.markup.front_matter import ALERT_KINDS
from marklatex.markup.icons import GROUPS, OTHER_NAMES

CURSOR = "‸"


@dataclass(frozen=True)
class Suggestion:
    label: str                 # what the list shows
    text: str                  # what goes in (with CURSOR where the cursor goes)
    detail: str = ""           # a few words about it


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
infty|infinity ∞  to|arrow to →  times|times ×  cdot|dot ·  div|divided by ÷  pm|plus or minus ±
le|less or equal ≤  ge|greater or equal ≥  neq|not equal ≠  approx|about ≈
text=text{‸}|words in a formula  boxed=boxed{‸}|a box round it  vec=vec{‸}|vector
overrightarrow=overrightarrow{‸}|vector AB  left(=left( ‸ \right)|tall brackets
ce=ce{‸}|a chemical equation: 2H2 + O2 -> 2H2O  xrightarrow=xrightarrow{‸}|an arrow with words over it
left[=left[ ‸ \right]|tall brackets  left\{=left\{ ‸ \right.|a system
left|=left\vert ‸ \right\vert|tall bars, absolute value
alpha|α  beta|β  gamma|γ  delta|δ  epsilon|ε  varepsilon|ε  zeta|ζ  eta|η  theta|θ  vartheta|ϑ  iota|ι
kappa|κ  lambda|λ  mu|μ  nu|ν  xi|ξ  pi|π  rho|ρ  varrho|ϱ  sigma|σ  varsigma|ς  tau|τ  upsilon|υ
phi|φ  varphi|φ  chi|χ  psi|ψ  omega|ω
Delta|Δ  Gamma|Γ  Theta|Θ  Lambda|Λ  Xi|Ξ  Pi|Π  Sigma|Σ  Upsilon|Υ  Phi|Φ  Psi|Ψ  Omega|Ω
partial|∂  nabla|gradient ∇  hbar|ħ  ell|ℓ  Re|real part  Im|imaginary part  aleph|ℵ  prime|′
sin|sine  cos|cosine  tan|tangent  cot|cotangent  sec|secant  csc|cosecant
ln|natural logarithm  log|logarithm  exp|exponential  arcsin|inverse sine  arccos|inverse cosine
arctan|inverse tangent  sinh|hyperbolic sine  cosh|hyperbolic cosine  tanh|hyperbolic tangent
det|determinant  max|maximum  min|minimum  sup|supremum  inf|infimum  limsup|upper limit  liminf|lower limit
gcd|common divisor  arg|argument  ker|kernel  dim|dimension
operatorname=operatorname{‸}|a function's name: upright  bmod|mod n  pmod=pmod{‸}|(mod n)
Rightarrow|implies ⇒  Leftarrow|⇐  Leftrightarrow|equivalent ⇔  implies|⟹  iff|if and only if ⟺
rightarrow|→  leftarrow|←  leftrightarrow|↔  uparrow|up ↑  downarrow|down ↓  longrightarrow|⟶
mapsto|maps to ↦  nearrow|increasing ↗  searrow|decreasing ↘  rightleftharpoons|equilibrium ⇌
in|belongs to ∈  notin|not in ∉  subset|⊂  subseteq|⊆  supset|⊃  supseteq|⊇  cup|union ∪
cap|intersection ∩  setminus|minus a set ∖  emptyset|empty set ∅  varnothing|empty set ∅
bigcup=bigcup_{‸}^{}|big union ⋃  bigcap=bigcap_{‸}^{}|big intersection ⋂
forall|for all ∀  exists|there exists ∃  nexists|there is no ∄  neg|not ¬  land|and ∧  lor|or ∨
therefore|∴  because|∵
mathbb=mathbb{‸}|ℝ ℕ ℤ ℚ ℂ  mathbb{R}|real numbers ℝ  mathbb{N}|natural numbers ℕ  mathbb{Z}|integers ℤ
mathbb{Q}|rational numbers ℚ  mathbb{C}|complex numbers ℂ
mathrm=mathrm{‸}|upright letters  mathbf=mathbf{‸}|bold  mathcal=mathcal{‸}|curly letters
mathfrak=mathfrak{‸}|old letters  boldsymbol=boldsymbol{‸}|bold symbols
overline=overline{‸}|a line over it  underline=underline{‸}|a line under it
hat=hat{‸}|ˆ  bar=bar{‸}|mean ¯  widehat=widehat{‸}|angle  tilde=tilde{‸}|~  widetilde=widetilde{‸}|wide ~
dot=dot{‸}|derivative  ddot=ddot{‸}|second derivative  arc=arc{‸}|an arc over AB
overleftarrow=overleftarrow{‸}|an arrow over it ←  overleftrightarrow=overleftrightarrow{‸}|line AB ↔
equiv|identical ≡  sim|similar ∼  simeq|≃  cong|congruent ≅  propto|proportional ∝  ll|much less ≪
gg|much greater ≫  perp|perpendicular ⊥  parallel|parallel ∥  nparallel|not parallel ∦  mid|divides ∣
nmid|doesn't divide ∤  angle|angle ∠  triangle|triangle △  circ|∘ or °  degree|degrees °
mp|minus or plus ∓  ast|∗  star|⋆  bullet|•  oplus|⊕  otimes|⊗  dagger|†
quad|a space  qquad|a big space  ldots|dots …  cdots|dots ⋯  vdots|dots down ⋮  ddots|dots ⋱
langle|⟨  rangle|⟩  lfloor|floor ⌊  rfloor|⌋  lceil|ceiling ⌈  rceil|⌉
binom=binom{‸}{}|n choose k  overset=overset{‸}{}|over  underset=underset{‸}{}|under
underbrace=underbrace{‸}_{}|brace  overbrace=overbrace{‸}^{}|brace
tfrac=tfrac{‸}{}|small fraction  cfrac=cfrac{‸}{}|continued fraction  nicefrac=nicefrac{‸}{}|slanted: ¹⁄₂
cancel=cancel{‸}|struck out  cancelto=cancelto{‸}{}|struck out, with its value: {0}{x}
iint=iint_{‸}|double integral  iiint=iiint_{‸}|triple integral  oint=oint_{‸}|loop integral
dv=dv{‸}{}|derivative dy/dx  pdv=pdv{‸}{}|partial derivative  abs=abs{‸}|absolute value
norm=norm{‸}|length ‖v‖
bra=bra{‸}|physics: ⟨a  ket=ket{‸}|physics: ψ⟩  coloneqq|is defined as :=
textcolor=textcolor{‸}{}|in a colour  phantom=phantom{‸}|room for it, not drawn
SI=SI{‸}{}|a number with its unit  num=num{‸}|a number: 6.02e23  ang=ang{‸}|an angle: 30°
""")
# Environments inside a formula.
MATH_ENVIRONMENTS = _latex(r"""
begin{cases}=begin{cases} ‸ \\ \end{cases}|cases  begin{pmatrix}=begin{pmatrix} ‸ & \\ & \end{pmatrix}|matrix
begin{vmatrix}=begin{vmatrix} ‸ & \\ & \end{vmatrix}|determinant
begin{bmatrix}=begin{bmatrix} ‸ & \\ & \end{bmatrix}|matrix [ ]
begin{array}=begin{array}{c|c} ‸ \\ \hline \end{array}|table in a formula
begin{aligned}=begin{aligned} ‸ &= \\ &= \end{aligned}|lines lined up at =
begin{matrix}=begin{matrix} ‸ & \\ & \end{matrix}|matrix with no brackets
begin{Bmatrix}=begin{Bmatrix} ‸ & \\ & \end{Bmatrix}|matrix { }
begin{Vmatrix}=begin{Vmatrix} ‸ & \\ & \end{Vmatrix}|matrix ‖ ‖
begin{smallmatrix}=begin{smallmatrix} ‸ & \\ & \end{smallmatrix}|a small matrix
begin{dcases}=begin{dcases} ‸ \\ \end{dcases}|cases with big fractions
begin{rcases}=begin{rcases} ‸ \\ \end{rcases}|cases, the brace at the right
begin{gathered}=begin{gathered} ‸ \\ \end{gathered}|lines in the middle
""")
# In a formula on its own lines: about the whole equation.
EQUATION_COMMANDS = _latex(r"""
label=label{‸}|a name, for \eqref  tag=tag{‸}|its own number: (★)  nonumber|no number for this line
intertext=intertext{‸}|words between two lines
""")
# In plain words, after a \.
TEXT_COMMANDS = _latex(r"""
textbf=textbf{‸}|bold  textit=textit{‸}|italic  emph=emph{‸}|stressed: italic  texttt=texttt{‸}|code letters
underline=underline{‸}|underlined  textcolor=textcolor{‸}{}|words in a colour  hl=hl{‸}|marked
sout=sout{‸}|struck out  textsuperscript=textsuperscript{‸}|raised  textsubscript=textsubscript{‸}|lowered
section=section{‸}|a heading (##)  subsection=subsection{‸}|a smaller heading (###)
subsubsection=subsubsection{‸}|a small heading (####)  chapter=chapter{‸}|a chapter's heading (#)
newpage|start a new page  pagebreak|start a new page  tableofcontents|the contents here
footnote=footnote{‸}|a footnote  href=href{‸}{}|a link: address, words  url=url{‸}|a link
includegraphics=includegraphics{‸}|a picture  caption=caption{‸}|a picture's or table's words
label=label{‸}|a name, for \ref  item|a list's next item
cite=cite{‸}|cite a source: [1]  index=index{‸}|a word for the index  printindex|the index here
printbibliography|the references here  bibliography=bibliography{‸}|the sources' .bib file
input=input{‸}|another note here  include=include{‸}|it, on a new page
multicolumn=multicolumn{2}{c}{‸}|a cell 2 columns wide  multirow=multirow{2}{*}{‸}|a cell 2 rows high
rowcolor=rowcolor{‸}|a colour behind this row  cellcolor=cellcolor{‸}|a colour behind this cell
ref=ref{‸}|the number of what has this name  eqref=eqref{‸}|an equation's number: (1)
autoref=autoref{‸}|Figure 1  cref=cref{‸}|fig. 1  Cref=Cref{‸}|Figure 1  pageref=pageref{‸}|the page it is on
nameref=nameref{‸}|its heading's words  citep=citep{‸}|cite a source, in brackets  citet=citet{‸}|Knuth [1]
newcommand=newcommand{\‸}{}|a command of your own  newtheorem=newtheorem{‸}{}|a box of your own, numbered
hspace=hspace{‸}|a space in the line: 2cm  vspace=vspace{‸}|a space down the page: 1cm
hfill|all that is left of the line  bigskip|a space down the page  noindent|this paragraph isn't moved in
SI=SI{‸}{}|a number with its unit  num=num{‸}|a number: 6.02e23  ang=ang{‸}|an angle: 30°
""")
THEOREM_KINDS = ("theorem", "lemma", "definition", "example", "corollary", "proposition", "exercise",
                 "remark", "solution", "proof")


def environment(name: str, inside: str, detail: str, options: str = "") -> Suggestion:
    begin = rf"\begin{{{name}}}"
    return Suggestion(begin, f"{begin}{options}\n{inside}\n" + rf"\end{{{name}}}", detail)


# In plain words, after \begin.
TEXT_ENVIRONMENTS = [
    environment("itemize", r"\item ‸", "a list with bullets"),
    environment("enumerate", r"\item ‸", "a numbered list"),
    environment("description", r"\item[‸] ", "words and what they mean"),
    environment("equation", "‸", "a formula with a number"),
    environment("align", "‸ &= \\\\\n&= ", "lines lined up at =, numbered"),
    environment("align*", "‸ &= \\\\\n&= ", "lines lined up at =, no numbers"),
    environment("gather", "‸", "lines in the middle, numbered"),
    environment("multline", "‸", "one long formula over lines, broken with \\\\"),
    environment("tabular", "‸ &  \\\\\n &  ", "a table", "{ll}"),
    environment("figure", "\\includegraphics{‸}\n\\caption{}\n\\label{fig:}", "a picture with a number"),
    environment("table", "\\caption{‸}\n\\begin{tabular}{ll}\n &  \\\\\n &  \n\\end{tabular}",
                "a table with a number"),
    environment("center", "‸", "in the middle"),
    environment("quote", "‸", "a quote"),
    environment("verbatim", "‸", "as it is written"),
    environment("questions", r"\question[‸] ", "an exam's questions, with points"),
    environment("choices", "\\choice ‸\n\\choice ", "answers A B C"),
    *(environment(name, "‸", "a box: " + name.capitalize()) for name in THEOREM_KINDS)]

# \SI{9.8}{\metre\per\second}: the names of units, and what goes with them.
UNIT_SIGNS = {"ohm": "Ω", "angstrom": "Å", "celsius": "°C", "degreeCelsius": "°C"}
UNIT_NAMES = [Suggestion("\\" + name, "\\" + name, UNIT_SIGNS.get(name, letters))
              for name, letters in UNITS.items()] \
    + [Suggestion(r"\per", r"\per", "divided by"), Suggestion(r"\degree", r"\degree", "°"),
       Suggestion(r"\percent", r"\percent", "%")] \
    + [Suggestion("\\" + name, "\\" + name, f"to the power {power}") for name, power in POWERS.items()] \
    + [Suggestion("\\" + name, "\\" + name, "µ" if name == "micro" else letters)
       for name, letters in PREFIXES.items()]

FENCES = [Suggestion("plot", "plot\n‸\n```", "a graph or drawing"),
          Suggestion("variation", "variation\nx: ‸\nf'(x): \nf(x): \n```", "a table of variations"),
          Suggestion("style", "style\n‸\n```", "how this note looks: h2 { color: blue }"),
          Suggestion("bibtex", "bibtex\n‸\n```", "the sources \\cite points at"),
          Suggestion("mermaid", "mermaid\n‸\n```", "a diagram (drawn on the web page)"),
          Suggestion("python", "python\n‸\n```", "Python code"),
          Suggestion("latex", "latex\n‸\n```", "LaTeX, shown as it is written"),
          Suggestion("text", "text\n‸\n```", "words, shown as they are written")]
# In a ```bibtex block, after an @.
SOURCES = [Suggestion(f"@{kind}", f"@{kind}{{‸" + "".join(f",\n  {name} = {{}}" for name in names) + "\n}",
                      detail)
           for kind, detail, names in (
               ("book", "a book", ("author", "title", "publisher", "year")),
               ("article", "a paper in a journal", ("author", "title", "journal", "volume", "pages", "year")),
               ("misc", "a web page, or anything else", ("author", "title", "howpublished", "year")),
               ("inproceedings", "a paper at a conference", ("author", "title", "booktitle", "year")),
               ("phdthesis", "a thesis", ("author", "title", "school", "year")))]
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



# At the start of a line: /table, /graph ... A block to fill in.
SNIPPETS = [Suggestion("/" + name, text, detail) for name, text, detail in (
    ("table", "| ‸ |  |\n|:--|:--|\n|  |  |\n", "a table (Return adds a row)"),
    ("table3", "| ‸ |  |  |\n|:--|:--|:--|\n|  |  |  |\n", "a table with 3 columns"),
    ("formula", "$$\n‸\n$$\n", "a formula on its own line"),
    ("equation", "\\begin{equation}\n‸ \\label{}\n\\end{equation}\n", "a formula with a number"),
    ("working", "$$\n\\begin{aligned}\n‸ &= ‸ \\\\\n&= ‸\n\\end{aligned}\n$$\n", "lines lined up at ="),
    ("system", "$$\n\\left\\{\\begin{aligned}\n‸ &= ‸ \\\\\n‸ &= ‸\n\\end{aligned}\\right.\n$$\n",
     "a system of equations"),
    ("matrix", "$$\n\\begin{pmatrix} ‸ & ‸ \\\\ ‸ & ‸ \\end{pmatrix}\n$$\n", "a 2 by 2 matrix"),
    ("chemistry", "$$\n\\ce{‸}\n$$\n", "a chemical equation: 2H2 + O2 -> 2H2O"),
    ("graph",
     "```plot\naxes: x \"x\", y \"y\"\ncurve: y = ‸x^2 for x from -3 to 3\n```\n", "a graph of a function"),
    ("drawing", "```plot\nA = (0, 0)\nB = (4, 0)\nC = (1, 3)\npolygon: A B C\nlabel: A \"A\" below\n"
     "label: B \"B\" below\nlabel: C \"C\" above\n‸\n```\n", "a triangle to change"),
    ("circuit", "```plot\ncell: (0, 0) (0, 3)\nwire: (0, 3) (4, 3)\n"
     "resistor: (4, 3) (4, 0)\nwire: (4, 0) (0, 0)\n‸\n```\n",
     "a cell and a resistor"),
    ("barchart", "```plot\nbars: ‸Mon 3, Tue 5, Wed 2\n```\n", "bars"),
    ("variation", "```variation\nx: ‸-inf, 0, +inf\nf'(x): -, 0, +\nf(x): +inf, 0, +inf\n```\n",
     "a table of variations"),
    ("picture", "![‸](‸)\n", "a picture"),
    ("figure", "![](‸)\nFigure: ‸ {#fig:‸}\n", "a picture with a number and a name"),
    ("note", "> [!NOTE] ‸\n> ", "a blue box"),
    ("tip", "> [!TIP] ‸\n> ", "a green box"),
    ("warning", "> [!WARNING] ‸\n> ", "an orange box"),
    ("example", "> [!EXAMPLE] ‸\n> ", "a box for an example"),
    ("theorem", "> [!IMPORTANT] Theorem 1 (‸)\n> ", "a box for a theorem"),
    ("frame", "::: frame blue\n‸\n:::\n", "a frame with coloured corners"),
    ("columns", "::: grid 2\n- ‸\n- \n:::\n", "a list in 2 columns"),
    ("choices", "::: grid 4\nA. ‸\nB. ‸\nC. ‸\nD. ‸\n:::\n", "answers A B C D side by side"),
    ("tasks", "- [ ] ‸", "a list to tick off"),
    ("answer", "{fill}\n\n{fill}\n\n{fill}\n", "3 dotted lines to write on"),
    ("contents", "[TOC]\n", "the headings, with their pages"),
    ("newpage", "\\newpage\n", "start a new page"),
    ("code", "```python\n‸\n```\n", "a block of code"),
    ("style", "```style\nh2 { color: ‸ }\n```\n", "how this note looks"),
    ("sources",
     "```bibtex\n@book{‸,\n  author = {},\n  title = {},\n  publisher = {},\n  year = {}\n}\n```\n",
     "a source for \\cite"))]
SETTINGS_BLOCK = Suggestion("---", "---\ntitle: ‸\nfooter: Page {page} of {pages}\n---\n\n‸",
                            "the note's settings: title, footer ...")
MARGIN_WORDS = [Suggestion(f"{{{name}}}", f"{{{name}}}", detail) for name, detail in (
    ("page", "this page's number"), ("pages", "how many pages"), ("title", "the note's title"),
    ("date", "today"))]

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
