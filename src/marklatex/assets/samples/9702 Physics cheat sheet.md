---
title: 9702 Physics cheat sheet
author: 9702 Physics Study Guide
header: 9702 Physics | Definitions, formulae, tips and tricks | 2025–27 syllabus
footer: {author} | {date} | Page {page} of {pages}
---

# 9702 Physics: definitions, formulae, tips and tricks

Cambridge International AS & A Level Physics, 2025–2027 syllabus (no significant changes for 2028). Topics 1–11 are AS (Papers 1–3); Topics 12–25 are A Level (Paper 4); practical skills cover Papers 3 and 5.

`DATA SHEET` printed on the exam data and formulae pages: know how to use it.
Everything else, and every definition, must be memorised word for word.

**Tips & tricks** shortcuts and common slips.

---

## AS Level: Topics 1–11 (Papers 1, 2 and 3)

### ALL Exam technique

#### Key points

- **Define**: exact meaning, as an equation in words with every symbol named ("force per unit positive charge"). **State**: short answer, no reason. **Explain**: give the physics reason, cause → effect. **Describe**: what happens, no reasons. **Suggest**: apply physics to a new situation. **Sketch**: right shape and key points, no scale.
- **Calculate**: formula, substitution, answer with unit, 2–3 s.f. matching the data. Keep full calculator values between steps.
- **Show that**: every step, then give the answer to one more s.f. than printed.
- Convert to SI first: cm → m, g → kg, mA → A, km h$^{-1}$ ÷ 3.6, °C + 273 → K, minutes → s.
- Prefixes: p $10^{-12}$, n $10^{-9}$, μ $10^{-6}$, m $10^{-3}$, k $10^{3}$, M $10^{6}$, G $10^{9}$, T $10^{12}$.

| Paper | Content | Time | Marks | Weight |
|:--|:--|:--|--:|:--|
| 1 | 40 MCQ (AS) | 1 h 15 | 40 | 31% AS · 15.5% A |
| 2 | Structured (AS) | 1 h 15 | 60 | 46% AS · 23% A |
| 3 | Practical (AS) | 2 h | 40 | 23% AS · 11.5% A |
| 4 | Structured (A2) | 2 h | 100 | 38.5% A |
| 5 | Planning, analysis | 1 h 15 | 30 | 11.5% A |

> [!TIP] Tips & tricks
> - Paper 1: under 2 minutes per question. Check the units of each option and try extreme values to eliminate answers.
> - Vectors need a direction: "6.0 N to the left", "towards the centre".
> - Use the mark-scheme words: "resultant force", "rate of change of momentum", "path difference", "in phase", "per unit charge".

### 1 Physical quantities and units

#### Definitions

- **SI base units**: kg, m, s, A, K, mol (and cd). Every other unit is derived from these.
- **Scalar / vector**: scalar has magnitude only (mass, energy, speed); vector has magnitude and direction (force, velocity, momentum).
- **Systematic error**: same size and sign every reading (zero error); not removed by repeating.
- **Random error**: unpredictable scatter about the true value; reduced by repeating and averaging.
- **Accuracy / precision**: accuracy = closeness to the true value; precision = closeness of repeated readings to each other.

#### Formulae and key ideas

- Homogeneous equation: same base units on each side. N = kg m s$^{-2}$, J = kg m$^2$ s$^{-2}$, W = kg m$^2$ s$^{-3}$, V = kg m$^2$ s$^{-3}$ A$^{-1}$, Ω = kg m$^2$ s$^{-3}$ A$^{-2}$.
- Uncertainties: $y = a \pm b \Rightarrow \Delta y = \Delta a + \Delta b$; $y = ab$ or $a/b \Rightarrow \frac{\Delta y}{y} = \frac{\Delta a}{a} + \frac{\Delta b}{b}$; $y = a^n \Rightarrow \frac{\Delta y}{y} = n\frac{\Delta a}{a}$.
- Resolve: $F_x = F\cos\theta$, $F_y = F\sin\theta$. Add vectors tip-to-tail; perpendicular ones by Pythagoras, $\tan\theta = F_y/F_x$.

```plot
arrow: (0, 0) (6, 2.4), orange, label "F"
arrow: (0, 0) (6, 0), blue, dashed, label "F cos θ" below
arrow: (6, 0) (6, 2.4), blue, dashed, label "F sin θ"
angle: (0, 0) from (6, 0) to (6, 2.4), label "θ"
```

> [!TIP] Tips & tricks
> - Estimates: person 70 kg, room height 3 m, walking 1.5 m s$^{-1}$, apple 1 N weight, car 1000 kg, atom $10^{-10}$ m.
> - A homogeneous equation can still be wrong (missing numbers like ½); homogeneity is necessary, not sufficient.

### 2 Kinematics

#### Definitions

- **Displacement**: distance in a stated direction.
- **Velocity**: rate of change of displacement. **Speed**: rate of change of distance.
- **Acceleration**: rate of change of velocity.

#### Formulae and key ideas

- $v = u + at$; $s = \frac{1}{2}(u + v)t$; $s = ut + \frac{1}{2}at^2$ `DATA SHEET`; $v^2 = u^2 + 2as$ `DATA SHEET`. Only for constant $a$.
- Gradient of $s$–$t$ = velocity; gradient of $v$–$t$ = acceleration; area under $v$–$t$ = displacement.
- Projectile (no air resistance): horizontal velocity constant, vertical acceleration $g$ down; the two motions share the time $t$. $u_x = u\cos\theta$, $u_y = u\sin\theta$.
- With air resistance: acceleration falls from $g$ to 0 as drag grows, reaching **terminal velocity**; the path is lower and shorter, not symmetric.

```plot
axes: x "t", y "v"
fill: (0, 0) (0, 1) (8, 2.6) (8, 0), pale orange
line: (0, 1) (8, 2.6), orange, label "gradient = a"
line: (8, 0) (8, 2.6), dashed
text: (0, 1) "u", left
text: (8, 2.6) "v", above
text: (4, 0.6) "area = displacement s"
```

```plot
curve: y = x * (10 - x) / 6 for x from 0 to 10, orange, dashed
line: (-0.5, 0) (10.5, 0), grey
arrow: (0, 0) (1.5, 2), label "u"
arrow: (0, 0) (0, 2.5), blue, label "u sin θ" left
arrow: (0, 0) (2.5, 0), blue, label "u cos θ"
arrow: (7, 3.2) (7, 2.2), green, label "g"
text: (5, 4.6) "$v_x$ constant, vertical a = g"
```

> [!TIP] Tips & tricks
> - Pick a positive direction and keep it: with up positive, $a = -9.81$ m s$^{-2}$.
> - At the top of a throw $v = 0$ but $a = g$. Time of flight comes from the vertical motion only.
> - Measuring $g$: light gates or a falling ball with a video; plot $s$ against $t^2$, gradient $= g/2$.

### 3 Dynamics

#### Definitions

- **Mass**: property that resists a change in motion (inertia). **Weight**: gravitational force on a mass, $W = mg$.
- **Momentum**: $p = mv$, a vector.
- **Newton I**: a body stays at rest or constant velocity unless a resultant force acts.
- **Newton II**: resultant force is proportional to the rate of change of momentum, $F = \Delta p/\Delta t$ ($= ma$ for constant $m$).
- **Newton III**: if A exerts a force on B, B exerts an equal and opposite force of the same type on A.
- **Conservation of momentum**: total momentum of a system is constant if no resultant external force acts.
- **Elastic collision**: kinetic energy conserved; relative speed of approach = relative speed of separation.

#### Formulae and key ideas

- Impulse $= F\Delta t = \Delta p$ = area under an $F$–$t$ graph.
- $m_1u_1 + m_2u_2 = m_1v_1 + m_2v_2$; elastic only: $u_1 - u_2 = v_2 - v_1$.
- Drag increases with speed. Terminal velocity: drag (+ upthrust) = weight, resultant force 0.

```plot
axes: x "t", y "v"
line: (0, 3) (10, 3), grey, dashed, label "terminal velocity"
curve: y = 3 * (1 - exp(-x / 2)) for x from 0 to 10, orange
text: (1.3, 0.9) "gradient g at start", orange, right
text: (5, 1.6) "drag ↑ so a ↓ to 0"
```

> [!TIP] Tips & tricks
> - Free-body diagram first: one object, every force on it.
> - Third-law pairs act on DIFFERENT bodies and are the same type of force. Weight and normal reaction are not a pair.
> - "Show the collision is inelastic": compute total KE before and after and compare.
> - Momentum is conserved in explosions too: total momentum before = 0, so the pieces move apart with equal and opposite momenta.

### 4 Forces, density and pressure

#### Definitions

- **Moment**: force × perpendicular distance from the pivot to the line of action.
- **Couple**: two equal, opposite, parallel forces not in line; torque = one force × perpendicular separation.
- **Principle of moments**: in equilibrium, sum of clockwise moments = sum of anticlockwise moments about any point.
- **Centre of gravity**: point where the whole weight appears to act.
- **Density**: mass per unit volume, $\rho = m/V$. **Pressure**: normal force per unit area, $p = F/A$.
- **Upthrust**: upward force from the pressure difference between the bottom and top of a body in a fluid.

#### Formulae and key ideas

- Equilibrium: resultant force = 0 AND resultant moment = 0. Three coplanar forces in equilibrium form a closed triangle.
- $\Delta p = \rho g \Delta h$ `DATA SHEET`; upthrust $F = \rho g V$ `DATA SHEET` (Archimedes: weight of fluid displaced).
- Floating: upthrust = weight, so a floating body displaces its own weight of fluid.

```plot
rect: (0, 0) (10, 0.4), fill pale grey
polygon: (2, 0) (1.5, -0.8) (2.5, -0.8), fill grey
text: (2, 0.8) "pivot"
arrow: (9, 1.6) (9, 0.4), orange, label "F"
line: (9, 0.4) (9, -1.2), dashed
arrow: (2, -1.2) (9, -1.2), blue, both ends, label "perpendicular distance d"
text: (6, 1.4) "moment = F × d", bold
```

```plot
rect: (0, -0.6) (8, 3.4), fill pale blue, label "fluid ρ"
rect: (3, 0.8) (5, 2.2), fill white
arrows: (3.4, 3) to (4.6, 3), 3, down 0.7
arrows: (3.4, -0.2) to (4.6, -0.2), 3, up 0.9, thick
text: (1.5, 1.5) "Δp × A = ρgV"
text: (6.5, 2) "$p_1 = \rho g h_1$"
text: (6.5, 1) "$p_2 = \rho g h_2$ (bigger)"
```

> [!TIP] Tips & tricks
> - Take moments about the force you don't know and don't need (a hinge) to remove it.
> - Total pressure at depth = atmospheric + $\rho g h$; it acts in all directions.
> - Use $\rho$ of the FLUID in $\rho g V$, and $V$ = submerged volume only.

### 5 Work, energy and power

#### Definitions

- **Work done**: force × displacement in the direction of the force.
- **Conservation of energy**: energy cannot be created or destroyed, only transferred.
- **Power**: work done (energy transferred) per unit time.
- **Efficiency**: useful energy (or power) output ÷ total input.

#### Formulae and key ideas

- $W = Fs\cos\theta$; gas: $W = p\Delta V$. $E_k = \frac{1}{2}mv^2$; $\Delta E_p = mg\Delta h$ (uniform field).
- $P = W/t = Fv$. Efficiency $= \dfrac{\text{useful out}}{\text{total in}} \times 100\%$.

> [!TIP] Tips & tricks
> - Derive $E_k = \frac{1}{2}mv^2$: $W = Fs = ma\,s$ and $v^2 = 2as$. Derive $\Delta E_p = mg\Delta h$ from $W = Fs$ with $F = mg$. Both are examined.
> - Constant speed: driving force = resistive force, so $P = F_\text{resist}\,v$.
> - Energy lost to friction = work done against friction = $F_f \times$ distance.

### 6 Deformation of solids

#### Definitions

- **Hooke's law**: extension is proportional to force, up to the limit of proportionality.
- **Spring constant**: force per unit extension, $k = F/x$.
- **Stress**: force per unit cross-sectional area, $\sigma = F/A$. **Strain**: extension per unit original length, $\varepsilon = x/L$.
- **Young modulus**: stress ÷ strain, $E = \sigma/\varepsilon = \dfrac{FL}{Ax}$.
- **Elastic / plastic**: elastic returns to original shape when the load is removed; plastic is permanent.
- **Elastic limit**: the largest load for which deformation is still elastic.

#### Formulae and key ideas

- Elastic PE = area under $F$–$x$: $E_p = \frac{1}{2}Fx = \frac{1}{2}kx^2$ (linear region).
- Springs in series $\frac{1}{k} = \frac{1}{k_1} + \frac{1}{k_2}$; in parallel $k = k_1 + k_2$.
- Loading and unloading curves (rubber, plastic metal): enclosed area = energy dissipated as heat.

```plot
axes: x "strain ε", y "stress σ"
path: (0, 0) (2, 2.4) (2.6, 2.6) (5, 2.9) (6, 2.8), orange
point: (2, 2.4), label "P"
point: (2.6, 2.6), label "E"
text: (6, 2.8) "× break"
text: (4, 2.3) "plastic"
text: (2.5, 0.8) "gradient = Young modulus", blue
caption: "P = limit of proportionality, E = elastic limit"
```

```plot
axes: x "x", y "F"
fill: (0, 0) (5, 3) (5, 0), pale orange
line: (0, 0) (5, 3), orange, label "gradient k"
line: (0, 3) (5, 3), dashed
text: (0, 3) "F", left
text: (3.6, 1) "E = ½Fx = ½kx²"
```

> [!TIP] Tips & tricks
> - Young modulus experiment: long thin wire, micrometer for diameter at several places, marker for extension; $E$ = gradient of $F$–$x$ × $L/A$.
> - Use $A = \pi d^2/4$, and convert mm$^2$ to m$^2$ ($\times 10^{-6}$).

### 7 Waves

#### Definitions

- **Wavelength**: distance between adjacent points in phase. **Amplitude**: maximum displacement.
- **Period / frequency**: time for one oscillation; oscillations per unit time, $f = 1/T$.
- **Phase difference**: how far one oscillation leads another (one cycle = 360° = $2\pi$ rad).
- **Intensity**: power per unit area; $I \propto A^2$.
- **Transverse / longitudinal**: oscillations perpendicular / parallel to the direction of energy transfer. Longitudinal waves have compressions and rarefactions.
- **Polarisation**: oscillations confined to one plane containing the direction of travel (transverse only).
- **Doppler effect**: change in observed frequency when the source moves relative to the observer.

#### Formulae and key ideas

- $v = f\lambda$. EM waves travel at $c = 3.00 \times 10^8$ m s$^{-1}$ in a vacuum.
- Doppler (sound, moving source): $f_o = \dfrac{f_s v}{v \pm v_s}$ `DATA SHEET` (+ receding, − approaching).
- Malus's law: $I = I_0\cos^2\theta$.
- Spectrum (λ decreasing): radio > 0.1 m, microwave 1 mm–0.1 m, infrared 700 nm–1 mm, visible 400–700 nm, UV 10–400 nm, X-ray and γ below about 10 nm.

```plot
axes: x "distance", y "displacement"
curve: y = sin(x) for x from 0 to 4.2 pi, orange
arrow: (pi/2, 1.3) (5 pi/2, 1.3), blue, both ends, label "λ"
arrow: (pi/2, 0) (pi/2, 1), green, both ends, label "A"
```

> [!TIP] Tips & tricks
> - Displacement–distance graph gives λ; displacement–time graph gives T. Read the axis label first.
> - Oscilloscope: $T$ = divisions per cycle × time-base; amplitude = divisions × Y-gain.

### 8 Superposition

#### Definitions

- **Principle of superposition**: where waves meet, the resultant displacement is the sum of the individual displacements.
- **Diffraction**: spreading of a wave through a gap or round an edge; greatest when gap ≈ λ.
- **Coherent**: constant phase difference (same frequency).
- **Stationary wave**: two waves of the same frequency and speed travelling in opposite directions superpose; nodes (zero amplitude) and antinodes (maximum).

#### Formulae and key ideas

- Constructive: path difference $n\lambda$; destructive $(n + \frac{1}{2})\lambda$ (for sources in phase).
- Double slit $\lambda = \dfrac{ax}{D}$ ($a \ll D$); grating $d\sin\theta = n\lambda$, $d = 1/N$.
- Node to node $= \lambda/2$. String fixed both ends / open pipe: $L = \lambda/2$ fundamental. Closed pipe: $L = \lambda/4$.
- Stationary wave: no net energy transfer; points between adjacent nodes are in phase; neighbouring loops are in antiphase.

```plot
line: (0, 0) (3 pi, 0), grey
curve: y = sin(x) for x from 0 to 3 pi, orange
curve: y = -sin(x) for x from 0 to 3 pi, orange
curve: y = 0.5 sin(x) for x from 0 to 3 pi, pale orange
curve: y = -0.5 sin(x) for x from 0 to 3 pi, pale orange
point: (0, 0), label "N" below
point: (pi, 0), label "N" below
point: (2 pi, 0), label "N" below
point: (3 pi, 0), label "N" below
text: (pi/2, 1.2) "A", orange
text: (3 pi/2, 1.2) "A", orange
text: (5 pi/2, 1.2) "A", orange
arrow: (0, -1.6) (pi, -1.6), blue, both ends, label "λ/2" below
```

```plot
line: (2, -2) (2, 2), thick
line: (2, 0.2) (2, 0.4), white, thick
line: (2, -0.4) (2, -0.2), white, thick
arrow: (0, 1) (1.6, 1), label "light"
line: (2, 0.3) (9, 0.6), orange
line: (2, -0.3) (9, 0.6), orange
line: (9, -2) (9, 2), thick
marks: (9, -1.5) to (9, 1.5), 7, orange, squares
arrow: (1.6, -0.3) (1.6, 0.3), blue, both ends, label "a" left
arrow: (9.4, 0) (9.4, 0.6), blue, both ends, label "x"
arrow: (2, -1.8) (9, -1.8), green, both ends, label "D"
text: (5.5, 1.6) "λ = ax / D", bold
```

> [!TIP] Tips & tricks
> - Grating: $n_\text{max} = d/\lambda$ rounded DOWN; number of maxima $= 2n_\text{max} + 1$.
> - Fringes spread out when λ or D increases, or $a$ decreases.
> - Speed of sound: resonance tube lengths differ by $\lambda/2$, so $v = f \cdot 2\Delta L$.

### 9 Electricity

#### Definitions

- **Current**: rate of flow of charge, $I = Q/t$. **Coulomb**: charge passing when 1 A flows for 1 s.
- **Potential difference**: energy transferred from electrical to other forms per unit charge, $V = W/Q$.
- **Resistance**: $R = V/I$. **Ohm's law**: $I \propto V$ for a metallic conductor at constant temperature.
- **Resistivity**: $\rho = RA/L$, a property of the material (Ω m).

#### Formulae and key ideas

- $I = Anvq$ `DATA SHEET`. $P = VI = I^2R = V^2/R$.
- $I$–$V$: resistor straight line through origin; filament lamp curves (R rises with temperature as ions vibrate more); diode conducts forward only, above about 0.6 V.
- NTC thermistor: R falls as temperature rises. LDR: R falls as light intensity rises.

```plot
panels: 3
panel: "resistor"
axes: x "V", y "I"
line: (-2, -2) (2, 2), orange
panel: "filament lamp"
axes: x "V", y "I"
curve: y = cbrt(x) for x from -2 to 2, orange
panel: "diode"
axes: x "V", y "I"
curve: y = 0 if x < 0.6 else 8 (x - 0.6)^2 for x from -2 to 1.3, orange
```

> [!TIP] Tips & tricks
> - Doubling diameter quarters R. A thinner section of the same wire has a higher drift speed.
> - Drift speed is about mm s$^{-1}$; the signal travels near $c$.

### 10 D.C. circuits

#### Definitions

- **E.m.f.**: energy transferred from other forms to electrical per unit charge by the source.
- **Internal resistance**: resistance of the source itself, causing "lost volts" $Ir$.
- **Kirchhoff's first law**: currents in = currents out at a junction (conservation of charge).
- **Kirchhoff's second law**: round a loop, sum of e.m.f.s = sum of p.d.s (conservation of energy).

#### Formulae and key ideas

- Series $R = R_1 + R_2 + \dots$ `DATA SHEET`; parallel $\frac{1}{R} = \frac{1}{R_1} + \frac{1}{R_2} + \dots$ `DATA SHEET`.
- $E = V + Ir = I(R + r)$: a $V$–$I$ graph has intercept $E$, gradient $-r$.
- Potential divider $V_{out} = V_{in}\dfrac{R_2}{R_1 + R_2}$. Potentiometer: at balance, galvanometer current = 0.

```plot
wire: (0, 0) (0, 4) (4, 4) (4, 0) (0, 0)
cell: (0, 1.5) (0, 2.5), label "$V_{in}$" left
resistor: (4, 2.5) (4, 3.7), label "$R_1$" right
resistor: (4, 0.3) (4, 1.5), label "$R_2$" right
wire: (4, 2) (5.2, 2)
wire: (4, 0) (5.2, 0)
point: (4, 2)
point: (5.2, 2), hollow
point: (5.2, 0), hollow
arrow: (5.9, 0) (5.9, 2), orange, both ends, label "$V_{out}$" right
caption: "$V_{out} = V_{in} R_2 / (R_1 + R_2)$"
```

```plot
axes: x "I", y "V"
line: (0, 3) (8, 1), orange, label "gradient = −r"
point: (0, 3), label "E" left
text: (4.5, 3.2) "V = E − Ir", bold
```

> [!TIP] Tips & tricks
> - Maximum power to the load when $R = r$.
> - Ideal ammeter: zero resistance, in series. Ideal voltmeter: infinite resistance, in parallel.
> - Thermistor sensor: "output rises with temperature" means the output is across the FIXED resistor.

### 11 Particle physics

#### Definitions

- **Nucleon number A / proton number Z**: protons + neutrons / protons. **Isotopes**: same Z, different numbers of neutrons.
- **Hadron**: made of quarks: **baryon** (qqq, p = uud, n = udd) or **meson** (q q̄).
- **Lepton**: fundamental, not made of quarks (electron, neutrino).
- **Antiparticle**: same mass, opposite charge.

#### Formulae and key ideas

- α scattering: most pass straight through (mostly empty space); a few deflect through large angles (tiny, dense, positive nucleus). Nucleus ≈ $10^{-15}$ m, atom ≈ $10^{-10}$ m.
- α: ${}^4_2\text{He}$, stopped by paper, discrete energies. β: stopped by a few mm of Al, continuous energies (a neutrino shares the energy). γ: EM, reduced by cm of lead.
- $\beta^-$: $n \to p + e^- + \bar{\nu}$ (d → u). $\beta^+$: $p \to n + e^+ + \nu$ (u → d). Weak interaction.
- Quark charges: u, c, t $+\frac{2}{3}e$; d, s, b $-\frac{1}{3}e$. Conserved: charge, nucleon number, lepton number.

```plot
point: (6, 0), orange, big, label "nucleus" right
arrow: (0, 2) (10, 2), grey, label "most: straight through"
arrow: (0, 1.6) (10, 1.6), grey
path: (0, 0.6) (6, 0.9) (10, 1.5), smooth, arrow, blue, label "few: deflected"
path: (0, 0.25) (4.6, 0.2) (5.4, -0.15) (4.6, -0.5) (0, -1.5), smooth, arrow, green, label "very few: bounce back" below
arrow: (0, -2.6) (10, -2.6), grey
```

> [!TIP] Tips & tricks
> - Balance A (top) and Z (bottom). Electron ${}^{\ 0}_{-1}e$, positron ${}^{0}_{+1}e$.
> - $\beta^-$ gives an antineutrino, $\beta^+$ a neutrino (check lepton number).

\newpage

## A Level: Topics 12–25 (Paper 4)

### 12 Motion in a circle

#### Definitions

- **Radian**: angle subtended at the centre by an arc equal in length to the radius.
- **Angular speed**: rate of change of angular displacement, $\omega = \Delta\theta/\Delta t = 2\pi/T$.
- **Centripetal acceleration**: acceleration towards the centre of the circle, magnitude $v^2/r$.

#### Formulae and key ideas

- $s = r\theta$; $v = r\omega$; $a = r\omega^2 = \dfrac{v^2}{r}$; $F = mr\omega^2 = \dfrac{mv^2}{r}$.
- Constant speed in a circle is still acceleration: the direction of velocity changes, so a resultant force acts towards the centre.
- The centripetal force does no work (perpendicular to $v$); it is provided by tension, friction, normal force, gravity or a magnetic force.
- Vertical circle: top $T + mg = \frac{mv^2}{r}$; bottom $T - mg = \frac{mv^2}{r}$. Conical pendulum or banked road: $\tan\theta = \frac{v^2}{rg}$.

```plot
circle: (0, 0) radius 2, grey, dashed
point: (0, 0)
line: (0, 0) (-1.4, -1.4), label "r"
point: (2, 0), big, hollow
arrow: (2, 0) (2, 1.2), blue, label "v"
arrow: (2, 0) (1, 0), orange, label "F, a"
text: (4.5, 1) "a = v²/r = rω²"
text: (4.5, 0.3) "F and a towards centre", orange
text: (4.5, -0.3) "v along the tangent", blue
```

> [!TIP] Tips & tricks
> - Never draw "centripetal force" as an extra force on a free-body diagram.
> - Angles in radians; $T$ in seconds.

### 13 Gravitational fields

#### Definitions

- **Gravitational field strength**: force per unit mass, $g = F/m$.
- **Newton's law of gravitation**: force between point masses is proportional to the product of the masses and inversely proportional to the square of their separation.
- **Gravitational potential**: work done per unit mass bringing a small test mass from infinity to the point.
- **Geostationary orbit**: period 24 h, above the equator, moving west to east: stays above one point.

#### Formulae and key ideas

- $F = \dfrac{GMm}{r^2}$; $g = \dfrac{GM}{r^2}$; $\phi = -\dfrac{GM}{r}$ `DATA SHEET`; $E_P = -\dfrac{GMm}{r}$ `DATA SHEET`.
- $g = -\dfrac{d\phi}{dr}$: gradient of $\phi$–$r$. Area under $g$–$r$ = $\Delta\phi$.
- Orbit: $\dfrac{GMm}{r^2} = \dfrac{mv^2}{r} \Rightarrow v^2 = \dfrac{GM}{r}$, $T^2 = \dfrac{4\pi^2}{GM}r^3$.
- Potential is negative because gravity attracts: work is done BY the field as a mass comes in from infinity.
- Outside a uniform sphere the mass acts as a point at its centre. Near the surface the field is uniform: $\Delta E_P = mg\Delta h$.

```plot
axes: x "r"
line: (1, -1.6) (1, 1.6), grey, dashed
text: (1, -1.8) "R"
curve: y = 1 / x^2 for x from 1 to 10, blue, dashed
curve: y = -1 / x for x from 1 to 10, orange
text: (1.3, 0.85) "g ∝ 1/r²", blue, right
text: (4, -0.5) "φ = −GM/r (always negative)", orange, right
text: (5, 0.3) "gradient of φ–r = g"
```

> [!TIP] Tips & tricks
> - $r$ is from the CENTRE: $r = R + h$.
> - Ratios: $g \propto 1/r^2$; $T \propto r^{3/2}$ (4× radius → 8× period).
> - Orbit energy: KE $= +\frac{GMm}{2r}$, total $= -\frac{GMm}{2r}$. A satellite losing energy to drag drops lower and speeds up.
> - Astronauts feel weightless because they and the craft are in free fall together, not because $g = 0$.

### 14 Temperature

#### Definitions

- **Thermal equilibrium**: no net flow of thermal energy between objects at the same temperature.
- **Absolute zero**: the temperature at which a system has minimum internal energy (0 K).
- **Specific heat capacity**: energy per unit mass per kelvin rise, $E = mc\Delta\theta$.
- **Specific latent heat**: energy per unit mass to change state without temperature change, $E = mL$.

#### Formulae and key ideas

- $T/\text{K} = \theta/{}^\circ\text{C} + 273.15$. The thermodynamic scale does not depend on any substance's property.
- Thermometers use a property that varies with temperature: resistance (thermistor), e.m.f. (thermocouple: small, fast, wide range, non-linear).
- Melting/boiling: energy breaks bonds, PE rises, KE (temperature) constant. $L_v \gg L_f$: molecules separate fully and do work against the atmosphere.

```plot
axes: x "time", y "θ"
path: (0, 0.5) (3, 1.5) (5, 1.5) (7, 3) (9, 3) (10, 3.8), orange
text: (1, 1.3) "E = mcΔθ", blue
text: (4, 1.8) "melting"
text: (4, 1.1) "KE const, PE ↑", grey
text: (8, 3.3) "boiling"
text: (8, 2.6) "E = mL", blue
```

> [!TIP] Tips & tricks
> - Two-power method cancels heat loss: $(V_1I_1 - V_2I_2)t = (m_1 - m_2)L$.
> - A temperature difference is the same in K and °C.

### 15 Ideal gases

#### Definitions

- **Mole**: amount containing $N_A = 6.02 \times 10^{23}$ particles.
- **Ideal gas**: obeys $pV \propto T$ at all $p$, $V$, $T$.

#### Formulae and key ideas

- $pV = nRT = NkT$; $k = R/N_A$.
- Kinetic theory: $pV = \frac{1}{3}Nm\langle c^2\rangle$ `DATA SHEET`. Then $\frac{1}{2}m\langle c^2\rangle = \frac{3}{2}kT$; $c_\text{rms} = \sqrt{3kT/m}$.
- Assumptions: random motion, elastic collisions, negligible molecular volume, no forces except in collisions, collision time ≪ time between.
- Pressure: molecules change momentum ($2mc$) at the walls; force = rate of change of momentum.

```plot
axes: x "V", y "p"
curve: y = 1 / x for x from 0.25 to 8, blue, label "$T_1$"
curve: y = 2 / x for x from 0.4 to 8, orange, label "$T_2$ (hotter)"
legend: top right
text: (6, 2.2) "isotherms: pV = nRT"
```

> [!TIP] Tips & tricks
> - Always kelvin. $V$ in m$^3$ (1 cm$^3$ = $10^{-6}$ m$^3$), molecular mass in kg.
> - Heat a gas at constant V: molecules faster, so MORE collisions per second AND bigger momentum change per collision.

### 16 Thermodynamics

#### Definitions

- **Internal energy**: sum of the random kinetic and potential energies of the molecules.
- **First law**: $\Delta U = q + W$: increase in internal energy = heat supplied TO + work done ON the system.

#### Formulae and key ideas

- Ideal gas: no PE, so $U$ depends only on $T$. Work done on gas: $W = -p\Delta V$ (compression positive).
- Isothermal $\Delta U = 0$; constant volume $W = 0$; adiabatic $q = 0$; full cycle $\Delta U = 0$.

```plot
axes: x "V", y "p"
fill: (2, 1) (2, 3) (7, 3) (7, 1), pale orange
arrow: (2, 3) (7, 3), orange, label "expansion: W on gas = −pΔV"
arrow: (7, 3) (7, 1), orange
arrow: (7, 1) (2, 1), orange
arrow: (2, 1) (2, 3), orange
text: (4.5, 2) "enclosed area = net work by gas"
```

> [!TIP] Tips & tricks
> - Write the sign of $W$ before calculating; most first-law errors are sign slips.
> - $p$–$V$ diagram: work = area under the curve.

### 17 Oscillations

#### Definitions

- **SHM**: acceleration proportional to displacement from a fixed point and always directed towards that point.
- **Angular frequency**: $\omega = 2\pi f = 2\pi/T$.
- **Damping**: loss of energy to resistive forces, so amplitude decreases.
- **Resonance**: maximum amplitude when driving frequency = natural frequency.

#### Formulae and key ideas

- $a = -\omega^2x$ `DATA SHEET`; $x = x_0\sin\omega t$ `DATA SHEET`; $v = v_0\cos\omega t$ `DATA SHEET`; $v = \pm\omega\sqrt{x_0^2 - x^2}$ `DATA SHEET`.
- $v_0 = \omega x_0$, $a_\text{max} = \omega^2x_0$. $E = \frac{1}{2}m\omega^2x_0^2$; $E_k = \frac{1}{2}m\omega^2(x_0^2 - x^2)$.
- $v$ leads $x$ by 90°; $a$ is in antiphase with $x$. Period independent of amplitude. KE and PE oscillate at twice $f$.
- Light damping: amplitude decays, period almost unchanged. Critical: back to equilibrium fastest without oscillating. Heavy: slow return.
- More damping: lower, broader resonance peak, shifted slightly to lower frequency.

```plot
axes: x "t"
curve: y = sin(x) for x from 0 to 2.2 pi, orange, label "x"
curve: y = cos(x) for x from 0 to 2.2 pi, blue, dashed, label "v"
curve: y = -sin(x) for x from 0 to 2.2 pi, green, dotted, label "a"
legend: right
caption: "v leads x by 90°; a is in antiphase with x"
```

```plot
axes: x "f driving", y "amplitude"
curve: y = 1 / sqrt((1 - x^2)^2 + (0.05 x)^2) / 6 for x from 0 to 2.2, orange, label "light damping"
curve: y = 1 / sqrt((1 - x^2)^2 + (0.4 x)^2) / 6 for x from 0 to 2.2, blue, label "more"
curve: y = 1 / sqrt((1 - x^2)^2 + (1.2 x)^2) / 6 for x from 0 to 2.2, green, label "heavy"
line: (1, 0) (1, 3.4), grey, dashed
text: (1, -0.2) "$f_0$"
legend: top right
```

> [!TIP] Tips & tricks
> - Calculator in RADIANS. Start at equilibrium → sin; released from an extreme → cos.
> - At $x = x_0/2$: $v = 0.87v_0$ and KE = ¾ of the total.

### 18 Electric fields

#### Definitions

- **Electric field strength**: force per unit positive charge, $E = F/q$ (N C$^{-1}$ = V m$^{-1}$).
- **Coulomb's law**: force between point charges ∝ product of charges ÷ separation squared.
- **Electric potential**: work done per unit positive charge bringing a small test charge from infinity to the point.

#### Formulae and key ideas

- $F = \dfrac{Qq}{4\pi\varepsilon_0 r^2}$; $E = \dfrac{Q}{4\pi\varepsilon_0 r^2}$; $V = \dfrac{Q}{4\pi\varepsilon_0 r}$ `DATA SHEET`; $E_P = \dfrac{Qq}{4\pi\varepsilon_0 r}$ `DATA SHEET`.
- Uniform field $E = \Delta V/\Delta d$: a charge moves on a parabola, $a = qE/m$.
- $E = -\dfrac{dV}{dr}$. Lines + → −, perpendicular to conductors and to equipotentials.
- Vs gravity: both inverse square, but charges can repel, so $V$ can be positive.

```plot
panels: 2
panel: "uniform: E = V/d"
line: (0, 3) (5, 3), orange, thick, label "+" left
line: (0, 0) (5, 0), blue, thick, label "−" left
arrows: (1, 3) to (4, 3), 4, down 3
panel: "radial: E ∝ 1/r²"
point: (0, 0), orange, big, label "+"
arrows: around (0, 0), 8, from 0.6 to 2
```

> [!TIP] Tips & tricks
> - Potentials (scalars) add; fields (vectors) add as vectors. Between like charges $E = 0$ somewhere, but $V \ne 0$.
> - $1/4\pi\varepsilon_0 = 8.99 \times 10^9$ m F$^{-1}$ (data sheet).

### 19 Capacitance

#### Definitions

- **Capacitance**: charge per unit p.d., $C = Q/V$ (farad = C V$^{-1}$). Sphere: $V$ is its potential; parallel plates: $V$ between plates, $Q$ on one plate.
- **Time constant**: $\tau = RC$: time to fall to $1/e$ (37%) of the initial value.

#### Formulae and key ideas

- Series $\frac{1}{C} = \frac{1}{C_1} + \frac{1}{C_2} + \dots$ `DATA SHEET`; parallel $C = C_1 + C_2 + \dots$ `DATA SHEET`. Isolated sphere $C = 4\pi\varepsilon_0R$.
- Energy = area under $V$–$Q$: $W = \frac{1}{2}QV = \frac{1}{2}CV^2 = \dfrac{Q^2}{2C}$.
- Discharge: $x = x_0e^{-t/RC}$ `DATA SHEET` for $Q$, $V$ and $I$.
- Charging from a battery: battery supplies $QV$, capacitor stores $\frac{1}{2}QV$; half is lost in the resistance.

```plot
axes: x "t", y "Q, V or I"
curve: y = exp(-x) for x from 0 to 6, orange
line: (0, 0.37) (1, 0.37), dashed
line: (1, 0) (1, 0.37), dashed
text: (0, 1) "$Q_0$", left
text: (0, 0.37) "$0.37Q_0$", left
text: (1, -0.08) "τ = RC"
text: (3.5, 0.8) "$x = x_0 e^{-t/RC}$"
```

> [!TIP] Tips & tricks
> - $\ln V = \ln V_0 - \dfrac{t}{RC}$: gradient of $\ln V$–$t$ = $-1/RC$. Half-life $= 0.69RC$.
> - $\Delta W = \frac{1}{2}C(V_1^2 - V_2^2)$, not $\frac{1}{2}C(V_1 - V_2)^2$.
> - Series capacitors share the same $Q$; parallel ones share the same $V$.

### 20 Magnetic fields and induction

#### Definitions

- **Magnetic flux density**: force per unit current per unit length on a wire at right angles to the field. 1 T = 1 N A$^{-1}$ m$^{-1}$.
- **Magnetic flux**: $\Phi = BA$ ($A$ perpendicular to $B$), weber. **Flux linkage**: $N\Phi$.
- **Faraday's law**: induced e.m.f. ∝ rate of change of flux linkage.
- **Lenz's law**: the induced e.m.f. opposes the change that produces it.

#### Formulae and key ideas

- $F = BIL\sin\theta$; $F = BQv\sin\theta$. Fleming's left hand: First finger Field, seCond Current, thuMb Motion.
- Circle in a field: $r = \dfrac{mv}{BQ}$. Velocity selector: $v = E/B$.
- Hall voltage $V_H = \dfrac{BI}{ntq}$ `DATA SHEET`; larger in semiconductors (small $n$).
- $\varepsilon = -\dfrac{\Delta(N\Phi)}{\Delta t}$; rod $\varepsilon = BLv$; rotating coil $\varepsilon = NBA\omega\sin\omega t$.
- Fields: wire = concentric circles (right-hand grip); solenoid uniform inside; an iron core strengthens it. Parallel currents in the same direction attract.

```plot
grid: (0, 0) to (10, 5), every 1, "×", grey
circle: (4, 2.5) radius 1.6, orange, dashed
point: (4, 0.9), orange, big, label "+"
arrow: (4, 0.9) (5.4, 0.9), blue, label "v" below
arrow: (4, 0.9) (4, 2), label "$F = BQv$" left
text: (7.5, 3.5) "r = mv/BQ", bold
text: (9, -0.4) "B into page", grey
```

> [!TIP] Tips & tricks
> - For an electron, the current is opposite to its velocity.
> - Lenz answer: the induced current's field opposes the motion, so work is done, which becomes electrical energy (energy conservation).
> - Gradient of $N\Phi$–$t$ = e.m.f.; area under $\varepsilon$–$t$ = $\Delta(N\Phi)$.

### 21 Alternating currents

#### Definitions

- **Root-mean-square current**: the steady d.c. that dissipates the same mean power in a resistor.

#### Formulae and key ideas

- $x = x_0\sin\omega t$ `DATA SHEET`. $I_\text{rms} = \dfrac{I_0}{\sqrt{2}}$, $V_\text{rms} = \dfrac{V_0}{\sqrt{2}}$. Mean power $= \frac{1}{2}P_\text{max} = I_\text{rms}V_\text{rms}$.
- Half-wave: one diode. Full-wave: bridge of four diodes. A smoothing capacitor across the load reduces ripple; larger $RC$ = less ripple.

```plot
axes: x "t", y "V"
curve: y = abs(sin(x)) for x from 0 to 3.2 pi, grey, dashed
curve: y = max(abs(sin(x)), exp(-((x - pi/2) % pi) / 2)) if x > pi/2 else sin(x) for x from 0 to 3.2 pi, orange
caption: "grey: full-wave rectified · orange: with smoothing"
```

> [!TIP] Tips & tricks
> - r.m.s. rules are for sine waves only (square wave: r.m.s. = peak).
> - 230 V mains is r.m.s.: peak ≈ 325 V.

### 22 Quantum physics

#### Definitions

- **Photon**: a quantum of electromagnetic energy, $E = hf$.
- **Electronvolt**: energy gained by an electron through 1 V: $1.60 \times 10^{-19}$ J.
- **Work function**: minimum energy to remove an electron from the metal surface. **Threshold frequency**: minimum frequency for emission.
- **de Broglie wavelength**: wavelength of a moving particle, $\lambda = h/p$.

#### Formulae and key ideas

- $E = hf = \dfrac{hc}{\lambda}$; $p = \dfrac{E}{c}$; $hf = \Phi + \frac{1}{2}mv^2_\text{max}$; $hf = E_1 - E_2$.
- Photoelectric evidence for particles: instant emission; none below $f_0$ at any intensity; KE$_\text{max}$ depends on $f$ only; intensity sets the current.
- Electron diffraction (rings through graphite) shows matter waves. $\lambda = \dfrac{h}{\sqrt{2meV}}$.
- Emission line: electron drops a level and emits one photon. Absorption: dark lines at the same energies.

```plot
line: (0, 4) (6, 4), grey, dashed, label "0 (free)" right
line: (0, 3.5) (6, 3.5), label "n = 4" left, "−0.85 eV" right
line: (0, 3.1) (6, 3.1), label "n = 3" left, "−1.51 eV" right
line: (0, 2.4) (6, 2.4), label "n = 2" left, "−3.4 eV" right
line: (0, 0) (6, 0), label "n = 1" left, "−13.6 eV" right
arrow: (3.5, 3.1) (3.5, 2.4), orange
arrow: (1.5, 2.4) (1.5, 0), orange
arrow: (5, 3.5) (5, 0), orange
text: (2.6, 1.2) "$hf = E_1 - E_2$", orange
caption: "not to scale (hydrogen)"
```

```plot
axes: x "f", y "$KE_{max}$"
line: (0, -1.5) (8, 2.5), orange, label "gradient = h"
point: (3, 0), hollow, label "$f_0$" below
text: (0, -1.5) "−Φ", left
```

> [!TIP] Tips & tricks
> - Convert eV ↔ J. Graph of KE$_\text{max}$ against $f$: gradient $h$, x-intercept $f_0$, y-intercept $-\Phi$.
> - $n$ levels give $\frac{n(n-1)}{2}$ possible lines.

### 23 Nuclear physics

#### Definitions

- **Mass defect**: mass of separate nucleons − mass of the nucleus.
- **Binding energy**: minimum energy to separate a nucleus into its individual nucleons.
- **Activity**: decays per unit time (Bq). **Decay constant**: probability of decay per unit time.
- **Half-life**: mean time for half the active nuclei to decay.

#### Formulae and key ideas

- $E = mc^2$, $\Delta E = \Delta m\,c^2$; 1 u ≈ 931.5 MeV.
- BE per nucleon peaks at Fe-56. Fusion (light) and fission (heavy) both move towards the peak and release energy.
- $A = \lambda N$; $x = x_0e^{-\lambda t}$ `DATA SHEET`; $\lambda = \dfrac{0.693}{t_{1/2}}$ `DATA SHEET`.
- Decay is random (fluctuating count rate) and spontaneous (unaffected by temperature, pressure, chemistry).

```plot
axes: x "nucleon number A", y "BE per nucleon"
curve: y = 8.8 * (1 - exp(-x / 8)) - 0.006 * max(x - 56, 0) for x from 1 to 240, orange
point: (56, 8.7), label "Fe-56" below
arrow: (5, 1.5) (40, 1.5), blue, label "fusion"
arrow: (220, 2.5) (90, 2.5), green, label "fission"
```

> [!TIP] Tips & tricks
> - Keep 5+ s.f. in masses: $\Delta m$ is small.
> - For $A = \lambda N$ in Bq, $\lambda$ must be in s$^{-1}$.

### 24 Medical physics

#### Definitions

- **Piezoelectric effect**: a p.d. changes the crystal's shape; a change of shape generates an e.m.f.
- **Acoustic impedance**: $Z = \rho c$.
- **Attenuation**: decrease in intensity through matter; $\mu$ = linear attenuation coefficient.
- **Tracer**: substance with radioactive nuclei, absorbed by the tissue being studied.

#### Formulae and key ideas

- $\dfrac{I_R}{I_0} = \dfrac{(Z_1 - Z_2)^2}{(Z_1 + Z_2)^2}$ `DATA SHEET`; $I = I_0e^{-\mu x}$; half-value thickness $= \dfrac{\ln 2}{\mu}$.
- Ultrasound: pulses, echo time gives depth (halve the round trip). Gel avoids ≈ 99.9% reflection at air–skin.
- X-rays: electrons hit a metal target; $\lambda_\text{min} = \dfrac{hc}{eV}$. Contrast: bone attenuates far more than soft tissue. CT: many angles → 2D slice; many slices → 3D.
- PET: $\beta^+$ tracer, positron annihilates with an electron → two γ photons in opposite directions, each $m_ec^2 \approx 0.51$ MeV. Arrival-time difference locates the event.

```plot
ring: (0, 0) radius 2, 20, squares, grey
point: (0, 0)
arrow: (0, 0) (-1.6, 1.1), orange
arrow: (0, 0) (1.1, -1.4), orange
text: (4, 1) "e⁺ + e⁻ → 2γ"
text: (4, 0.4) "each γ: $m_e c^2$ = 0.51 MeV"
text: (4, -0.2) "opposite directions"
text: (4, -0.7) "(momentum conserved)", grey
```

> [!TIP] Tips & tricks
> - $\lambda_\text{min}$ depends only on the tube p.d., not the target or current.
> - Match units of $\mu$ and $x$ (cm$^{-1}$ with cm).

### 25 Astronomy and cosmology

#### Definitions

- **Luminosity**: total power of radiation emitted by a star.
- **Radiant flux intensity**: power per unit area received, $F = \dfrac{L}{4\pi d^2}$.
- **Standard candle**: object of known luminosity (Cepheid, type 1a supernova).
- **Redshift**: increase in wavelength from a receding source.

#### Formulae and key ideas

- Wien $\lambda_\text{max} \propto \dfrac{1}{T}$; $L = 4\pi\sigma r^2T^4$ `DATA SHEET`; $\dfrac{\Delta\lambda}{\lambda} \approx \dfrac{\Delta f}{f} \approx \dfrac{v}{c}$ `DATA SHEET`.
- Hubble's law $v \approx H_0d$ (SI units). Age of Universe $\approx 1/H_0$.
- All distant galaxies are redshifted, more so further away ⇒ Universe expanding ⇒ began hot and dense (Big Bang).

```plot
axes: x "λ", y "intensity"
curve: y = 360 / x^5 / (exp(4.8 / x) - 1) for x from 0.3 to 4, orange
curve: y = 360 / x^5 / (exp(6.4 / x) - 1) for x from 0.3 to 4, blue
line: (0.967, 0) (0.967, 3.00), grey, dotted
line: (1.289, 0) (1.289, 0.71), grey, dotted
text: (1.6, 2.8) "hotter: higher peak at shorter $\lambda_{max}$ (Wien)", right
```

```plot
axes: x "distance d", y "recession v"
points: (1, 0.6) (2, 0.9) (3, 1.6) (4, 1.9) (5, 2.3) (6, 2.8) (7, 3.7) (8, 3.9) (9, 4.2)
line: (0, 0.1) (9.5, 4.3), orange, label "gradient = $H_0$"
text: (3, 3.4) "age ≈ 1/$H_0$"
```

> [!TIP] Tips & tricks
> - Wien by ratio with the Sun, then $\dfrac{r}{r_\odot} = \sqrt{\dfrac{L}{L_\odot}}\left(\dfrac{T_\odot}{T}\right)^2$.
> - Distance from a standard candle: $d = \sqrt{\dfrac{L}{4\pi F}}$.

\newpage

## Practical skills (Papers 3 and 5)

### P3 Tables, graphs and uncertainties

#### Key points

- Table: headings "quantity / unit" (e.g. $I$ / mA); raw readings to the same d.p., matching the instrument; calculated values to $n$ or $n + 1$ s.f. ($n$ = least s.f. in the raw data). $\lg 76.5 = 1.884$: d.p. of a log = s.f. of the number.
- Graph: points fill at least half the grid both ways; scales 1, 2 or 5 per 2 cm (never 3); labels every 2 cm; plot to 1 mm; best-fit line with points balanced; circle anomalies.
- Gradient: big triangle, points ON the line, more than half the line apart. False origin: get $c$ from $y = mx + c$ with a point.
- Uncertainty: half the range of repeats; % uncertainty $= \Delta x/x \times 100\%$. Stop-watch: reaction time ≈ 0.1–0.5 s, so time 10–20 oscillations.
- Testing $k$ = constant: % difference between two $k$ values vs the stated % uncertainty; within it ⇒ supports.

```plot
axes: x "x", y "y"
points: (1, 0.8) (2, 1.6) (3, 1.9) (4, 2.6) (5, 2.9) (6, 3.7), marker ×
line: (0, 0.5) (7, 3.9), orange
text: (0, 0.5) "c", left, orange
line: (1, 1) (6, 1), blue, dashed, label "Δx (over half the line)" below
line: (6, 1) (6, 3.4), blue, dashed, label "Δy" right
```

> [!TIP] Tips & tricks
> - Q2 evaluation: 4 limitations + 4 matching improvements for THIS experiment. "Two readings are not enough" ↔ "take more readings and plot a graph".
> - Never write "human error" or "be careful". Good fixes: video with a timer/scale, light gates, fiducial marker, set square, clamp, larger quantities.

### P5 Planning and analysis

#### Key points

- Plan: independent, dependent and ≥2 control variables; labelled workable diagram; how to measure each (named instruments); how to vary the independent variable; the graph to plot and what the gradient/intercept give; relationship valid if straight line (through origin if expected); a specific safety precaution with a reason.
- $y = ax^n$: plot $\lg y$ vs $\lg x$ (gradient $n$, intercept $\lg a$). $y = ae^{kx}$: plot $\ln y$ vs $x$ (gradient $k$, intercept $\ln a$).
- Error bars: $\Delta(\ln y) = \dfrac{\Delta y}{y}$; $\Delta(\lg y) = 0.434\dfrac{\Delta y}{y}$. Worst line: steepest or shallowest through ALL bars, dashed.
- $\Delta m$ = gradient of best line − gradient of worst line; same for the intercept. Then combine % uncertainties for the final constant.

```plot
axes: x "x", y "y"
points: (1, 1.2 ± 0.3) (2, 1.6 ± 0.3) (3, 2.3 ± 0.25) (4, 2.6 ± 0.3) (5, 3.2 ± 0.3), error bars
line: (0.5, 1.1) (5.5, 3.3), orange
line: (0.5, 0.8) (5.5, 3.7), blue, dashed
text: (5.6, 3.2) "best fit", orange, right
text: (5.6, 3.8) "worst line (dashed): through all bars", blue, right
```

> [!TIP] Tips & tricks
> - Final answer: value ± uncertainty with unit, uncertainty to 1–2 s.f., value to the same d.p.: $g = 9.7 \pm 0.3$ m s$^{-2}$.
> - Extra-detail marks: preliminary trial, repeat and average, measure at several places, use a light gate/data logger, oscilloscope for time or p.d.

---

*Constants ($g$, $c$, $e$, $h$, $m_e$, $m_p$, u, $G$, $R$, $k$, $N_A$, $\varepsilon_0$, $\sigma$) are also printed on the data sheet. Values to remember for checks: 1 eV = $1.60 \times 10^{-19}$ J, 1 u ≈ 931.5 MeV.*
