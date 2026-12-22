"""Citations and a list of references, as in LaTeX (and Pandoc).

    Light is a wave \\cite{young}, see \\cite[p.~5]{maxwell}.     Light is a wave [1], see [2, p. 5].
    Light is a wave [@young; @maxwell].                         Light is a wave [1, 2].
    \\citet{young} showed ...  /  @young showed ...               Young [1] showed ...

What they point at is written in the note, in one of three ways:

    [@young]: T. Young, *A course of lectures*, 1807.            a line of its own (like a footnote)

    ```bibtex                                                   BibTeX, in a block of its own
    @book{young, author = {Young, Thomas}, title = {A course of lectures}, year = 1807}
    ```

    \\begin{thebibliography}{9}                                  LaTeX's own list
    \\bibitem{young} T. Young, \\emph{A course of lectures}, 1807.
    \\end{thebibliography}

or in a .bib file next to the notes: bibliography: physics.bib at the note's top, or
\\bibliography{physics} in it.

The references are numbered in the order the note first cites them, and listed under a
"References" heading where \\printbibliography, \\bibliography{...}, [REFERENCES] or the
thebibliography list is, or else at the note's end. Only the ones cited are listed
(\\nocite{key} lists one more; \\nocite{*} all of them). A key with nothing written for
it shows [?], as in LaTeX. Code is left as it is.

With citation-style: author-year at the note's top (natbib's way), names and years take the
place of the numbers, and the list is in the order of the names:

    \\citep[see][p.~5]{young}, [see @young, p. 5]     (see Young, 1807, p. 5)
    \\citet{young}, \\cite{young}, @young             Young (1807)
"""
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field

from marklatex.markup.formulas.base import group_end
from marklatex.markup.formulas.macros import FENCE

KEY = r"[A-Za-z0-9_][\w:.\-/+]*"
DEFINITION = re.compile(rf"^\[@({KEY})\]:[ \t]?(.*)$")             # [@key]: its words
# \cite[pre][post]{a,b}, and the commands like it in natbib and biblatex
LATEX_CITE = re.compile(r"\\(cite|citep|citet|parencite|textcite|autocite|footcite|citeauthor|citeyear"
                        r"|citeyearpar|citealp|citealt|Citet|Citep|Textcite|Parencite|nocite)\*?\s*(?:\[([^\]]*)\])?\s*(?:\[([^\]]*)\])?"
                        r"\s*\{([^{}]*)\}")
BRACKETED = re.compile(rf"\[((?:[^\[\]]*?)@{KEY}[^\[\]]*)\](?![(:\[])")   # [@a; see @b, p. 5]
IN_BRACKETS = re.compile(rf"(?:^|(?<=\s))-?@({KEY}\w|[A-Za-z0-9])")   # @ at a word's start
IN_TEXT = re.compile(rf"(?<![\w@\\\[/])@({KEY}\w|[A-Za-z])")        # @young says ...
PLACE = re.compile(r"^[ \t]*(?:\\printbibliography\s*(?:\[([^\]]*)\])?|\\bibliography\s*\{([^{}]*)\}"
                   r"|\[references\])[ \t]*$", re.IGNORECASE | re.MULTILINE)
BIBLIOGRAPHY_STYLE = re.compile(r"^[ \t]*\\(?:bibliographystyle|addbibresource)\s*(?:\[[^\]]*\])?"
                                r"\s*\{[^{}]*\}[ \t]*\n?", re.MULTILINE)
THEBIBLIOGRAPHY = re.compile(r"\\begin\{thebibliography\}\s*\{[^{}]*\}(.*?)\\end\{thebibliography\}",
                             re.DOTALL)
BIBITEM = re.compile(rf"\\bibitem\s*(?:\[[^\]]*\])?\s*\{{({KEY})\}}")
MARK = "\ue002references\ue002"         # where the list goes, till the blocks are read
TITLE = "References"
UNKNOWN = "?"
SETTING = "citation-style"
NO_YEAR = "n.d."


@dataclass
class Entry:
    text: str                           # as it is listed (Markdown)
    names: list[str] = field(default_factory=list)   # its authors' last names (for \citet)
    year: str = ""


@dataclass
class Found:
    """What a note's text says about citations, once it is read."""
    body: str                           # its text: citations as numbers, a mark where the list goes
    references: list[str]               # the list, in order: [1], [2] ...
    title: str = TITLE
    author_year: bool = False           # no numbers: names and years


def has_citations(body: str) -> bool:
    return any(sign in body for sign in ("@", "\\cite", "\\nocite", "\\bibitem", "\\textcite", "\\parencite",
                                         "\\autocite", "\\footcite", "bibliography", "[REFERENCES]",
                                         "[references]"))


def with_citations(body: str, settings: dict[str, str] | None = None,
                   read: Callable[[str], str | None] | None = None) -> Found:
    """The note's text with its citations numbered, and the list they point to.
    read(name) gives a file's text from the notes folder (None: there is none)."""
    if not has_citations(body):
        return Found(body, [])
    entries: dict[str, Entry] = {}
    files = [name.strip() for name in re.split(r"[,;]", (settings or {}).get("bibliography", ""))
             if name.strip()]
    body, place = definitions(body, entries, files)
    if read is not None:
        for name in files:
            text = read(name if name.lower().endswith(".bib") else name + ".bib")
            if text is not None:
                for key, entry in read_bibtex(text).items():
                    entries.setdefault(key, entry)
    numbers: dict[str, int] = {}
    everything = False
    by_name = (settings or {}).get(SETTING, "").strip().lower() in ("author-year", "authoryear")
    years: dict[str, str] = {}                         # with by_name: 1984, or 1984a and 1984b

    def number(key: str) -> int | None:
        if key not in entries:
            return None
        return numbers.setdefault(key, len(numbers) + 1)

    def latex(found: re.Match[str]) -> str:
        nonlocal everything
        command, first, second, keys = found[1], found[2], found[3], [k.strip() for k in found[4].split(",")]
        if command == "nocite":
            everything = everything or "*" in keys
            for key in keys:
                number(key)
            return ""
        pre, post = (first or "", second or "") if second is not None else ("", first or "")
        if by_name:
            return named(command, keys, pre, post)
        if command == "citeauthor":
            return " and ".join(author(entries.get(key)) or UNKNOWN for key in keys)
        if command == "citeyear":
            return ", ".join(entries[key].year if key in entries else UNKNOWN for key in keys)
        if command in ("citet", "Citet", "textcite", "Textcite", "citealt"):
            return "; ".join(f"{author(entries.get(key)) or key} {bracket([number(key)], '', post)}"
                             for key in keys)
        if command in ("citealp",):
            return ", ".join(str(number(key) or UNKNOWN) for key in keys)
        return bracket([number(key) for key in keys], pre, post)

    def named(command: str, keys: list[str], pre: str = "", post: str = "") -> str:
        """The same with names and years: (Young, 1807), Young (1807)."""
        parts = []
        for key in keys:
            number(key)
            who, year = author(entries.get(key)) or key, years.get(key, NO_YEAR)
            if key not in entries:
                who, year = key, UNKNOWN
            last = (f", {post}" if post else "") if key == keys[-1] else ""
            parts.append({"citeauthor": who, "citeyear": year, "citeyearpar": f"({year}{last})",
                          "citealt": f"{who} {year}{last}", "citealp": f"{who}, {year}{last}"}.get(
                command, f"{who}, {year}{last}" if command in IN_BRACKETS_TOO else f"{who} ({year}{last})"))
        words = "; ".join(parts).replace("~", "\u00a0")
        return f"({pre + ' ' if pre else ''}{words})" if command in IN_BRACKETS_TOO else words

    def pandoc(found: re.Match[str]) -> str:
        parts = [part.strip() for part in found[1].split(";")]
        keys = [IN_BRACKETS.search(part) for part in parts]
        if not all(keys) or not any(key[1] in entries for key in keys if key):
            return found[0]                            # [see me@home], [@everyone]: not a citation
        written = []
        for part, key in zip(parts, keys, strict=True):
            assert key is not None
            pre, post = part[:key.start()].strip(), part[key.end():].strip().lstrip(",").strip()
            if by_name:
                written.append(named("citep", [key[1]], pre, post)[1:-1])
                continue
            written.append(bracket([number(key[1])], pre, post)[1:-1])
        return f"({'; '.join(written)})" if by_name else "[" + ", ".join(written) + "]"

    def in_text(found: re.Match[str]) -> str:
        key = found[1]
        if key not in entries:
            return found[0]                            # an e-mail's @, or a name: left as it is
        if by_name:
            return named("citet", [key])
        return f"{author(entries[key]) or key} [{number(key)}]"

    def cited(body: str) -> str:
        out, fence = [], ""
        for line in body.splitlines(keepends=True):
            opening = FENCE.match(line)
            if fence:
                if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence):
                    fence = ""
                out.append(line)
                continue
            if opening:
                fence = opening[1]
                out.append(line)
                continue
            pieces = re.split(r"(`+.*?`+)", line)          # (code, in the odd pieces)
            out.append("".join(piece if piece.startswith("`") else
                               IN_TEXT.sub(in_text, BRACKETED.sub(pandoc, LATEX_CITE.sub(latex, piece)))
                               for piece in pieces))
        return "".join(out)

    if by_name:                                        # which are cited first: years need all of them
        cited(body)
        for key in entries if everything else ():
            number(key)
        numbers = {key: place for place, key in enumerate(sorted(numbers, key=lambda key: by_author(
            entries[key])), start=1)}
        years = letters_after_years(entries, list(numbers))
    body = cited(body)
    if everything:
        for key in entries:
            number(key)
    if not numbers:                                    # nothing cited: no list
        return Found(body.replace(MARK + "\n", "").replace(MARK, ""), [])
    title = place or TITLE
    if place is None:
        body = body.rstrip("\n") + f"\n\n{MARK}\n"
    body = body.replace(MARK, f"\n## {title} {{-}}\n\n{MARK}\n", 1)
    listed = [with_year(entries[key], years[key]) if by_name else entries[key].text
              for key in sorted(numbers, key=numbers.__getitem__)]
    return Found(body, listed, title, by_name)


IN_BRACKETS_TOO = ("citep", "Citep", "parencite", "Parencite", "autocite", "footcite")   # (Young, 1807)


def by_author(entry: Entry) -> tuple[list[str], str, str]:
    """The order of an author-year list: by the names, then the year."""
    return [name.casefold() for name in entry.names] or [entry.text.casefold()], entry.year, entry.text


def letters_after_years(entries: dict[str, Entry], keys: list[str]) -> dict[str, str]:
    """Each one's year, with a letter after it when the same people wrote two that year:
    1984a, 1984b."""
    same: dict[tuple[str, str], list[str]] = {}
    for key in keys:
        same.setdefault((author(entries[key]) or key, entries[key].year), []).append(key)
    return {key: (year or NO_YEAR) + (chr(97 + place % 26) if len(alike) > 1 else "")
            for (_, year), alike in same.items() for place, key in enumerate(alike)}


def with_year(entry: Entry, year: str) -> str:
    """The reference as it is listed, its year with the letter after it."""
    start = entry.text.rfind(entry.year) if entry.year and year != entry.year else -1
    return entry.text if start < 0 else entry.text[:start] + year + entry.text[start + len(entry.year):]


def bracket(numbers: list[int | None], pre: str, post: str) -> str:
    """[1, 3–5, p. 2]: the numbers in order, a run of 3 or more as first–last."""
    known = sorted({n for n in numbers if n is not None})
    words: list[str] = []
    start = 0
    while start < len(known):
        end = start
        while end + 1 < len(known) and known[end + 1] == known[end] + 1:
            end += 1
        if end - start >= 2:
            words.append(f"{known[start]}–{known[end]}")
        else:
            words += [str(n) for n in known[start:end + 1]]
        start = end + 1
    words += [UNKNOWN] * (None in numbers)
    inside = ", ".join(words)
    post = post.replace("~", "\u00a0")
    return "[" + (f"{pre} " if pre else "") + inside + (f", {post}" if post else "") + "]"


def author(entry: Entry | None) -> str:
    """Young; Young and Fresnel; Young et al."""
    if entry is None or not entry.names:
        return ""
    names = entry.names
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{names[0]} et al."


def definitions(body: str, entries: dict[str, Entry], files: list[str]) -> tuple[str, str | None]:
    """The text without what the references say ([@key]: lines, ```bibtex blocks and
    thebibliography), which goes into entries; and the list's title, if the note says
    where it goes (None: at the end). files gets the .bib files \\bibliography{} names."""
    place: str | None = None

    def bibliography(found: re.Match[str]) -> str:
        nonlocal place
        inside = found[1]
        items = list(BIBITEM.finditer(inside))
        for item, after in zip(items, [*items[1:], None], strict=False):    # (none: an empty list)
            words = inside[item.end():after.start() if after else len(inside)]
            entries.setdefault(item[1], written_entry(" ".join(words.split())))
        if place is None:
            place = TITLE
            return f"\n{MARK}\n"
        return ""

    body = THEBIBLIOGRAPHY.sub(bibliography, body)
    body = BIBLIOGRAPHY_STYLE.sub("", body)
    kept: list[str] = []
    lines, i, fence = body.split("\n"), 0, ""
    bibtex: list[str] | None = None                    # the lines of a ```bibtex block
    while i < len(lines):
        line = lines[i]
        opening = FENCE.match(line)
        if fence:
            if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence):
                fence = ""
                if bibtex is not None:
                    for key, entry in read_bibtex("\n".join(bibtex)).items():
                        entries.setdefault(key, entry)
                    bibtex = None
                    i += 1
                    continue
            if bibtex is not None:
                bibtex.append(line)
            else:
                kept.append(line)
            i += 1
            continue
        if opening:
            fence = opening[1]
            if line.strip()[len(fence):].strip().lower() in ("bibtex", "bib", "biblatex"):
                bibtex = []
                i += 1
                continue
            kept.append(line)
            i += 1
            continue
        if found := DEFINITION.match(line):
            words = [found[2].strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) >= 2:
                words.append(lines[i].strip())
                i += 1
            entries.setdefault(found[1], written_entry(" ".join(words)))
            continue
        if found := PLACE.fullmatch(line):
            if found[2]:                               # \bibliography{physics}: physics.bib
                files += [name.strip() for name in found[2].split(",") if name.strip()]
            title = re.search(r"title\s*=\s*\{?([^,}\]]*)", found[1] or "")
            if place is None:
                place = title[1].strip() if title else TITLE
                kept.append(MARK)
            i += 1
            continue
        kept.append(line)
        i += 1
    return "\n".join(kept), place


def written_entry(text: str) -> Entry:
    """A reference written out: "A. Fresnel and T. Young, *Mémoire*, 1819." Its authors'
    last names are the last words before its first comma (or full stop after a name),
    if they look like names; its year is the last one in it."""
    who = re.split(r",|\.\s+(?=[*\"“A-Z])(?<![A-Z]\.\s)", re.sub(r"^\W+", "", text), maxsplit=1)[0]
    names: list[str] = []
    for name in re.split(r"\s+(?:and|&)\s+|,\s*", who):
        words = [word for word in re.sub(r"[*_\\{}]", "", name).split() if word]
        if not words or len(words) > 4 or not all(word[:1].isupper() for word in words):
            names = []
            break
        names.append(words[-1].rstrip("."))
    years = re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", text)
    return Entry(text, names, years[-1] if years else "")


# ---------- BibTeX ----------

ACCENTS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303", "=": "\u0304",
           ".": "\u0307", "u": "\u0306", "v": "\u030c", "H": "\u030b", "c": "\u0327", "k": "\u0328",
           "r": "\u030a", "d": "\u0323", "b": "\u0331"}
LETTERS = {"ss": "ß", "o": "ø", "O": "Ø", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "aa": "å",
           "AA": "Å", "l": "ł", "L": "Ł", "i": "ı", "j": "ȷ", "&": "&", "%": "%", "$": "$", "#": "#",
           "_": "_", "textendash": "–", "textemdash": "—", "S": "§"}
MONTHS = {"jan": "January", "feb": "February", "mar": "March", "apr": "April", "may": "May", "jun": "June",
          "jul": "July", "aug": "August", "sep": "September", "oct": "October", "nov": "November",
          "dec": "December"}


def read_bibtex(text: str) -> dict[str, Entry]:
    """@book{key, author = {...}, title = "...", year = 1807} ... -> each key's entry."""
    strings = dict(MONTHS)
    entries: dict[str, Entry] = {}
    at = 0
    while (start := text.find("@", at)) >= 0:
        head = re.match(r"@\s*(\w+)\s*([{(])", text[start:])
        if not head:
            at = start + 1
            continue
        kind = head[1].lower()
        opening = start + head.end() - 1
        end = matching(text, opening)
        inside = text[opening + 1:end - 1]
        at = end
        if kind in ("comment", "preamble"):
            continue
        if kind == "string":
            for name, value in fields(inside, strings):
                strings[name] = value
            continue
        key, _, rest = inside.partition(",")
        values = dict(fields(rest, strings))
        entries[key.strip()] = entry(kind, values)
    return entries


def matching(text: str, opening: int) -> int:
    """Just past the bracket that closes the one at opening ({ or ()."""
    if text[opening] == "{":
        return group_end(text, opening)
    depth = 0
    for at in range(opening, len(text)):
        depth += {"(": 1, ")": -1}.get(text[at], 0)
        if depth == 0:
            return at + 1
    return len(text)


def fields(text: str, strings: dict[str, str]) -> list[tuple[str, str]]:
    """name = {value} | "value" | 1807 | name, # joins parts."""
    out: list[tuple[str, str]] = []
    at = 0
    while found := re.compile(r"\s*,?\s*([\w\-]+)\s*=\s*").match(text, at):
        name, at = found[1].lower(), found.end()
        parts = []
        while at < len(text):
            if text[at] == "{":
                end = group_end(text, at)
                parts.append(text[at + 1:end - 1])
            elif text[at] == '"':
                end = at + 1
                depth = 0
                while end < len(text) and not (text[end] == '"' and depth == 0):
                    depth += {"{": 1, "}": -1}.get(text[end], 0)
                    end += 1
                parts.append(text[at + 1:end])
                end += 1
            else:
                word = re.compile(r"[^\s,#}]+").match(text, at)
                end = word.end() if word else at + 1
                value = word[0] if word else ""
                parts.append(strings.get(value.lower(), value))
            at = end
            joined = re.compile(r"\s*#\s*").match(text, at)
            if not joined:
                break
            at = joined.end()
        out.append((name, "".join(parts)))
    return out


def plain(text: str) -> str:
    """BibTeX's LaTeX as letters: {\\"o} -> ö, \\& -> &, -- -> –, braces gone;
    \\emph{x} and \\textit{x} -> *x*, \\textbf{x} -> **x**, formulas kept."""
    def accent(found: re.Match[str]) -> str:
        letter = found[2].replace("\\i", "i").replace("\\j", "j")
        return unicodedata.normalize("NFC", letter + ACCENTS[found[1]]) if letter else found[0]
    text = re.sub(r"\\([`'^\"~=.])\s*\{?(\\?[A-Za-z])\}?", accent, text)
    text = re.sub(r"\\([uvHckrdb])\s*(?:\{(\\?[A-Za-z])\}|\s+(\\?[A-Za-z]))",
                  lambda f: unicodedata.normalize("NFC", (f[2] or f[3]).lstrip("\\") + ACCENTS[f[1]]), text)
    text = re.sub(r"\\(ss|ae|AE|oe|OE|aa|AA|textendash|textemdash|[oOlLijS&%$#_])(?![A-Za-z])\s?",
                  lambda f: LETTERS[f[1]], text)
    text = re.sub(r"\\(?:emph|textit|textsl)\s*\{([^{}]*)\}", r"*\1*", text)
    text = re.sub(r"\\textbf\s*\{([^{}]*)\}", r"**\1**", text)
    text = re.sub(r"\\(?:url|texttt)\s*\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\(?:textsc|textrm|textup|mbox|text|textnormal)\s*\{([^{}]*)\}", r"\1", text)
    pieces = re.split(r"(\$[^$]*\$)", text)
    text = "".join(piece if piece.startswith("$") else
                   piece.replace("{", "").replace("}", "").replace("---", "—").replace("--", "–")
                   .replace("~", "\u00a0") for piece in pieces)
    return " ".join(text.split())


def people(text: str) -> list[tuple[str, str]]:
    """ "Young, Thomas and Augustin Fresnel" -> [("Thomas", "Young"), ("Augustin", "Fresnel")]."""
    found = []
    for name in re.split(r"\s+and\s+(?![^{]*\})", text.strip()):
        name = name.strip()
        if not name:
            continue
        if name.lower() == "others":
            found.append(("", "others"))
            continue
        if "," in name:
            last, _, first = name.partition(",")
        elif name.startswith("{") and name.endswith("}"):
            first, last = "", name
        else:
            words = name.split()
            # von, van, de ... go with the last name
            at = next((i for i, word in enumerate(words[:-1]) if word[:1].islower()), len(words) - 1)
            first, last = " ".join(words[:at]), " ".join(words[at:])
        found.append((plain(first.strip()), plain(last.strip())))
    return found


def written_names(names: list[tuple[str, str]]) -> str:
    """T. Young, A. Fresnel and J. C. Maxwell (and others: et al.)."""
    whole = []
    for first, last in names:
        if last == "others":
            whole.append("et al.")
            continue
        initials = " ".join(part[0] + "." if part[0].isalpha() else part
                            for part in re.split(r"(?<=\.)|\s+", first) if part.strip())
        initials = re.sub(r"(\w)\.-", r"\1.-", initials)
        whole.append(f"{initials} {last}".strip())
    if whole and whole[-1] == "et al.":
        return (", ".join(whole[:-1]) + " et al.") if len(whole) > 1 else "et al."
    if len(whole) <= 2:
        return " and ".join(whole)
    return ", ".join(whole[:-1]) + " and " + whole[-1]


def sentence(words: str) -> str:
    """The words with a full stop after them, unless they end in one (or ? or !)."""
    words = words.rstrip()
    end = words.rstrip("*_")                           # (an italic title: *Is it?*)
    return words if end.endswith((".", "?", "!")) else words + "."


def entry(kind: str, values: dict[str, str]) -> Entry:
    """One reference, written like LaTeX's plain style:
    T. Young. A course of lectures. J. Johnson, London, 1807."""
    get = {name: plain(value) for name, value in values.items()}
    raw = values.get("author") or values.get("editor") or ""
    names = people(raw)
    who = written_names(names)
    if not values.get("author") and values.get("editor"):
        who += ", editor" + ("s" if len(names) > 1 else "")
    year = get.get("year") or get.get("date", "")[:4]
    title = get.get("title", "")
    italic_title = kind in ("book", "booklet", "manual", "phdthesis", "mastersthesis", "proceedings",
                            "thesis")
    parts: list[str] = []
    if who:
        parts.append(who)
    if title:
        parts.append(f"*{title}*" if italic_title else title)
    where = []
    if kind == "article":
        journal = get.get("journal") or get.get("journaltitle", "")
        volume = get.get("volume", "")
        number = get.get("number", "")
        pages = get.get("pages", "")
        detail = f"*{journal}*" if journal else ""
        if volume:
            detail += f", {volume}" + (f"({number})" if number else "")
        if pages:
            detail += (":" if volume else ", ") + pages
        where.append(detail.strip(", "))
    elif kind in ("inproceedings", "incollection", "inbook", "conference"):
        book = get.get("booktitle", "")
        if book:
            where.append(f"In *{book}*" + (f", pages {get['pages']}" if get.get("pages") else ""))
        where += [get[name] for name in ("publisher", "address") if get.get(name)]
    elif kind in ("phdthesis", "mastersthesis", "thesis"):
        where.append({"phdthesis": "PhD thesis", "mastersthesis": "Master's thesis"}.get(kind, "Thesis"))
        where += [get[name] for name in ("school", "institution", "address") if get.get(name)]
    elif kind in ("techreport", "report"):
        where.append("Technical Report" + (f" {get['number']}" if get.get("number") else ""))
        where += [get[name] for name in ("institution", "address") if get.get(name)]
    else:
        if get.get("edition"):
            where.append(f"{get['edition']} edition")
        where += [get[name] for name in ("howpublished", "publisher", "organization", "institution",
                                         "address") if get.get(name)]
    month = get.get("month", "")
    when = f"{month} {year}".strip() if year else ""
    tail = ", ".join([piece for piece in where if piece] + ([when] if when else []))
    if tail:
        parts.append(tail)
    text = " ".join(sentence(part) for part in parts)
    if get.get("note"):
        text += f" {get['note'].rstrip('.')}."
    if values.get("doi"):
        doi = values["doi"].strip()
        text += f" doi:[{doi}](https://doi.org/{doi})"
    elif values.get("url"):
        url = values["url"].strip()
        text += f" [{url}]({url})"
    return Entry(text, [last for _, last in names if last != "others"], year)
