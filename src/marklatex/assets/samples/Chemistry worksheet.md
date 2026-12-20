---
title: Chemistry worksheet: reactions and rates
header: Example High School | Chemistry · Grade 11 | Name: {fill 4cm}
footer: | Page {page} of {pages} |
---

# Reactions and rates

## A. Equations {.band .blue}

1. Balance: $\ce{Fe + O2 -> Fe2O3}$ {fill}
2. Complete the ionic equation: $\ce{Ag+(aq) + Cl-(aq) -> AgCl(s) v}$
3. Equilibrium: $\ce{N2(g) + 3H2(g) <=> 2NH3(g)}$ $\quad \Delta H = -92\ \mathrm{kJ\,mol^{-1}}$
4. With a catalyst: $\ce{2H2O2 ->[MnO2] 2H2O + O2 ^}$
5. The isotope $\ce{^{14}_{6}C}$ decays to $\ce{^{14}_{7}N}$. Write the equation. {fill}
6. Iron(III) ions $\ce{Fe^{3+}}$ and sulfate $\ce{SO4^2-}$ make $\ce{Fe2(SO4)3}$.
   Blue copper sulfate is a hydrate: $\ce{CuSO4*5H2O}$.

## B. Multiple choice {.band .blue}

7. Which is a strong acid?
   ::: grid 4
   - A. $\ce{CH3COOH}$
   - B. $\ce{HCl}$
   - C. $\ce{H2CO3}$
   - D. $\ce{NH3}$
   :::
8. The rate of a reaction **doubles** when the temperature rises by 10 °C. This is because[^energy]:
   - [ ] the activation energy falls
   - [ ] more particles have energy $\geq E_a$
   - [ ] the particles get bigger

[^energy]: See the Maxwell–Boltzmann distribution, page 112.

## C. Lab results {.band .blue}

Marble chips react with hydrochloric acid: $\ce{CaCO3(s) + 2HCl(aq) -> CaCl2(aq) + H2O(l) + CO2(g)}$.

| Trial | Volume of HCl / cm³ | Time / s | Rate / s⁻¹ |
|:-----:|:-------------------:|---------:|-----------:|
| 1 | 10.0 | 42 | $2.4 \times 10^{-2}$ |
| 2 | 20.0 | 21 | |
| 3 | 30.0 | 14 | |

```plot
axes: x "time / s", y "volume of gas / cm³", numbers
curve: y = 60*(1 - exp(-x/20)) for x from 0 to 100
curve: y = 30*(1 - exp(-x/20)) for x from 0 to 100, dashed, label "half the acid" right
width: 8
```

9. Work out the rates for trials 2 and 3. {fill}
10. The graph shows the gas made, with the acid and with half as much.
    What is the volume of gas at the end of each? {fill}

## Words to know {.band .blue}

Catalyst
: speeds up a reaction without being used up.

Activation energy, $E_a$
: the least energy particles need to react when they collide.

Rate of reaction
: how fast a reactant is used up, or a product made[^units].

[^units]: In cm³ s⁻¹ for a gas, or mol dm⁻³ s⁻¹ for a solution.

::: small
Remember: ==a catalyst lowers the activation energy==; heating gives the particles more energy.
Water is H~2~O; the volume of a cube is x^3^. ~~Bigger particles~~ are not the reason.
:::

\newpage

## Answers {.center .underline}

1. $\ce{4Fe + 3O2 -> 2Fe2O3}$
7. B
8. More particles have energy $\geq E_a$.
9. $4.8 \times 10^{-2}$ and $7.1 \times 10^{-2}\ \mathrm{s^{-1}}$
