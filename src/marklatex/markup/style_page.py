"""A style file by itself (school.style) says how things look, but shows nothing. Here it gets an
example of each thing it can style, so its preview (and its PDF) show what it does.

    style_page(".key { color: red }") -> a note with that style, and [these words]{.key} in it
"""
from collections.abc import Iterable

from marklatex.markup.styles import Look, read_sheet

FENCE = "```style"
# What a new style starts with. {name} is its name.
STARTER = """/* To use this style, put these three lines at the very top of a note:
   ---
   style: {name}
   ---
   Change anything here, and every note that asks for it changes too. */

h1    { color: white; background: #1d4e89; align: center; padding: 3mm }
h2    { color: #1d4e89; border-bottom: 1 solid orange }
table { lines: rows; header-background: pale blue }

/* Names of your own. A box:  ::: rule Pythagoras ... :::  */
.rule    { background: pale blue; border-left: 3 solid blue; padding: 2mm 4mm;
           title: "Rule {number}"; title-color: blue; icon: star }
.example { background: pale green; border-left: 3 solid green; padding: 2mm 4mm;
           title: "Example {number}"; title-color: green; icon: pencil }

/* Words in a line:  [important]{.key}  */
.key     { color: red; bold: yes }
"""
# A style of the user's own that says one of these is for a block (::: rule), else for [words]{.key}
OF_BLOCKS = ("title", "border", "padding", "radius", "align", "indent", "space-")
BEFORE = """# A big heading

The words of a note, some of them **bold**.

## A heading

### A smaller heading
"""
AFTER = """
- A list
- with bullets
  - and one inside it

1. A list
2. with numbers

| A table | Its header |
|:--|:--|
| one | two |
| three | four |

$$a^2 + b^2 = c^2$$

> A quote

> [!NOTE]
> An alert

```
some code
```
"""


def starter(name: str) -> str:
    """What the new style called name starts with."""
    return STARTER.replace("{name}", name)


def style_page(text: str) -> str:
    """A note that shows the style file's text: that style, and an example of each thing."""
    sheet = read_sheet(text)
    own = [example(name, look) for name in sheet.names() if (look := sheet.named(name)) is not None]
    return "\n".join([FENCE, text.rstrip("\n"), "```", "", BEFORE, *own, AFTER])


def example(name: str, look: Look) -> str:
    if any(said.startswith(OF_BLOCKS) for said, _ in look.said):
        return f"::: {name}\nA block that starts with `::: {name}`\n:::\n"
    return f"Words with `{{.{name}}}` after them: [like these]{{.{name}}}.\n"


def named_problems(problems: Iterable[str], name: str) -> list[str]:
    """What is wrong with the style on its page, said of its file: "school.style, line 3: ..."."""
    return [name + problem.removeprefix(FENCE) if problem.startswith(FENCE) else problem
            for problem in problems]
