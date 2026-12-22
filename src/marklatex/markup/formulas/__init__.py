"""Formulas: LaTeX maths read, written out plainly, and drawn as pictures.

In parts, each using only the ones before it:
    base         a drawn formula, and reading LaTeX's {groups}
    forms        LaTeX that matplotlib's mathtext can't read, in a form it can
    grid         matrices, systems and arrays, laid out cell by cell
    chemistry    \\ce{...}, the mhchem way
    macros       a note's own \\newcommand
    units        siunitx: \\SI, \\num, \\ang
    packages     physics, nicefrac and other packages' commands
    equations    align, gather and multline written on their own
    formula      drawing a formula (and the cache folder of drawn ones)
    batch        helpers that draw many formulas at once, for a quick first PDF
The rest of the app imports the part it needs: "from marklatex.markup.formulas import formula".
"""
