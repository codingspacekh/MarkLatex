---
title: Chemistry cheat sheet
header: MarkLatex | Chemistry cheat sheet | {date}
footer: Chemical equations with \ce | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Chemistry cheat sheet

Write a formula or an equation inside `$\ce{ ... }$` the way you would on the board: the numbers drop, the charges go up, and the arrows are drawn for you. It works in a sentence, in `$$ ... $$`, in tables, and in every export.

More: [[Cheat sheet - Math]], [[Cheat sheet - LaTeX in Markdown]], [[Cheat sheet - Graphs of functions]].

## Formulas

| You write | You get |
|:----------|:--------|
| `\ce{H2SO4}` | $\ce{H2SO4}$ |
| `\ce{Fe2(SO4)3}` | $\ce{Fe2(SO4)3}$ |
| `\ce{C6H12O6}` | $\ce{C6H12O6}$ |
| `\ce{CuSO4*5H2O}` | $\ce{CuSO4*5H2O}$ (a hydrate) |
| `\ce{NaCl(aq)}` `\ce{CO2(g)}` | $\ce{NaCl(aq)}$ $\ce{CO2(g)}$ |

A number after an element or a bracket goes down; a number in front of a formula stays: `\ce{4Fe}` is $\ce{4Fe}$.

## Ions

| You write | You get |
|:----------|:--------|
| `\ce{Na+}` `\ce{Cl-}` | $\ce{Na+}$ $\ce{Cl-}$ |
| `\ce{SO4^2-}` | $\ce{SO4^2-}$ |
| `\ce{Fe^{3+}}` | $\ce{Fe^{3+}}$ |
| `\ce{e-}` | $\ce{e-}$ (an electron) |
| `\ce{Ag+ (aq)}` | $\ce{Ag+ (aq)}$: a space before an ion's state |

## Equations and arrows

| You write | You get |
|:----------|:--------|
| `->` | $\ce{A -> B}$ |
| `<=>` | $\ce{A <=> B}$ (equilibrium) |
| `<-` `<->` | $\ce{A <- B}$ $\ce{A <-> B}$ |
| `->[MnO2]` | $\ce{A ->[MnO2] B}$ (a catalyst over it) |
| `->[heat]` | $\ce{A ->[heat] B}$ |
| ` v ` (spaces round it) | $\ce{AgCl v}$ a precipitate |
| ` ^ ` | $\ce{CO2 ^}$ a gas given off |

$$
\ce{2H2 + O2 -> 2H2O}
$$

$$
\ce{N2 + 3H2 <=> 2NH3} \qquad \Delta H = -92\ \mathrm{kJ\,mol^{-1}}
$$

$$
\ce{2H2O2 ->[MnO2] 2H2O + O2 ^}
$$

## Ionic equations

$$
\ce{Ag+ (aq) + Cl- (aq) -> AgCl(s) v}
$$

$$
\ce{CH3COOH <=> CH3COO- + H+}
$$

## Redox: half-equations

$$
\begin{aligned}
&\ce{Cu -> Cu^{2+} + 2e-} &&\text{oxidation} \\
&\ce{Ag+ + e- -> Ag} &&\text{reduction}
\end{aligned}
$$

## Nuclear reactions

`^{14}_{6}C` puts the mass number over the atomic number.

$$
\ce{^{238}_{92}U -> ^{234}_{90}Th + ^{4}_{2}He}
$$

$$
\ce{^{14}_{6}C -> ^{14}_{7}N + ^{0}_{-1}e}
$$

## Amounts and equilibrium

| You write | You get |
|:----------|:--------|
| `n = \frac{m}{M}` | $n = \frac{m}{M}$ |
| `c = \frac{n}{V}` | $c = \frac{n}{V}$ |
| `PV = nRT` | $PV = nRT$ |
| `\mathrm{pH} = -\log[\ce{H+}]` | $\mathrm{pH} = -\log[\ce{H+}]$ |

$$
K_c = \frac{[\ce{NH3}]^2}{[\ce{N2}]\,[\ce{H2}]^3}
$$

## An energy profile

```text
axes: x "progress of reaction", y "energy", x from 0 to 10, y from 0 to 8
path: (0.5, 3) (1.5, 3) (2.5, 3.2) (3.5, 5.8) (4.5, 6.8) (5.5, 5.4) (6.5, 2.1) (7.5, 1.6) (9.5, 1.6), smooth, blue
line: (0.5, 3) (9.5, 3), dotted, grey
line: (3, 6.8) (4.5, 6.8), dotted, grey
arrow: (3, 3) (3, 6.8), both ends, label "Eₐ" left
arrow: (8.5, 3) (8.5, 1.6), both ends, label "ΔH" right
text: (1.4, 3.6) "reactants"
text: (8.3, 1.1) "products"
width: 7
height: 5
```

```plot
axes: x "progress of reaction", y "energy", x from 0 to 10, y from 0 to 8
path: (0.5, 3) (1.5, 3) (2.5, 3.2) (3.5, 5.8) (4.5, 6.8) (5.5, 5.4) (6.5, 2.1) (7.5, 1.6) (9.5, 1.6), smooth, blue
line: (0.5, 3) (9.5, 3), dotted, grey
line: (3, 6.8) (4.5, 6.8), dotted, grey
arrow: (3, 3) (3, 6.8), both ends, label "Eₐ" left
arrow: (8.5, 3) (8.5, 1.6), both ends, label "ΔH" right
text: (1.4, 3.6) "reactants"
text: (8.3, 1.1) "products"
width: 7
height: 5
```

## Rate of reaction

```text
axes: x "time / s", y "volume of gas / cm³", x from 0 to 120, y from 0 to 60
curve: y = 50 (1 - e^(-x/20)) for x from 0 to 120, blue, label "warm"
curve: y = 50 (1 - e^(-x/45)) for x from 0 to 120, orange, label "cold"
line: (0, 50) (120, 50), dashed, grey
legend: right
width: 7
height: 5
```

```plot
axes: x "time / s", y "volume of gas / cm³", x from 0 to 120, y from 0 to 60
curve: y = 50 (1 - e^(-x/20)) for x from 0 to 120, blue, label "warm"
curve: y = 50 (1 - e^(-x/45)) for x from 0 to 120, orange, label "cold"
line: (0, 50) (120, 50), dashed, grey
legend: right
width: 7
height: 5
```

## A titration curve

```text
axes: x "volume of NaOH / cm³", y "pH", numbers 5, x from 0 to 50, y from 0 to 14
path: (0, 1) (10, 1.3) (20, 1.9) (24, 2.6) (25, 7) (26, 11.3) (30, 12) (40, 12.4) (50, 12.6), smooth, blue
line: (25, 0) (25, 7), dashed, grey, label "end point" right
point: (25, 7)
width: 7
height: 5
```

```plot
axes: x "volume of NaOH / cm³", y "pH", numbers 5, x from 0 to 50, y from 0 to 14
path: (0, 1) (10, 1.3) (20, 1.9) (24, 2.6) (25, 7) (26, 11.3) (30, 12) (40, 12.4) (50, 12.6), smooth, blue
line: (25, 0) (25, 7), dashed, grey, label "end point" right
point: (25, 7)
width: 7
height: 5
```

> [!TIP] `\ce` in Export ▸ LaTeX
> The app turns `\ce{...}` into plain LaTeX, so the `.tex` file builds without the mhchem package.

#help #chemistry
