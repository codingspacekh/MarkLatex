---
title: 9709 Mathematics cheat sheet
author: 9709 Maths Study Guide
header: 9709 Mathematics | Formulas, tips and tricks | 2026–27 syllabus
footer: {author} | {date} | Page {page} of {pages}
---

# 9709 Mathematics: formulas, tips and tricks

Cambridge International AS & A Level, 2026–27 syllabus. Pure 1, Pure 3, Probability & Statistics 1 and 2. Paper 2 is covered by Pure 3.

`MF19` printed in the exam formula booklet: know how to use it. Everything without the tag must be memorised.

**Tips & tricks** shortcuts and common slips.

---

## Pure Mathematics 1 (Paper 1)

### ALL Exam technique

- Give non-exact answers to **3 s.f.**, angles in degrees to **1 d.p.**, unless told otherwise. Keep full calculator values between steps (ANS or memory).
- **Exact** means surds, fractions, $\pi$, $e$ or $\ln$: no decimals.
- **Show that**: every step, ending with the printed result. **Hence**: you must use the previous part.
- Calculator: **radians** for calculus and anything with $\pi$; degrees when the interval has degree signs.
- Sketch first: graphs, normal curves, Argand diagrams, trees, sectors.
- Sense-check: probabilities in $[0, 1]$, lengths positive, roots inside the domain.

### 1.1 Quadratics

- $x = \dfrac{-b \pm \sqrt{b^2 - 4ac}}{2a}$ `MF19`
- Completed square: $ax^2 + bx + c = a\left(x + \frac{b}{2a}\right)^2 + c - \frac{b^2}{4a}$; vertex $\left(-\frac{b}{2a},\ c - \frac{b^2}{4a}\right)$, minimum if $a > 0$.
- Discriminant $b^2 - 4ac$: $> 0$ two distinct real roots; $= 0$ one repeated root; $< 0$ no real roots. "Real roots" means $\ge 0$.
- $ax^2 + bx + c > 0$ for all $x \iff a > 0$ and $b^2 - 4ac < 0$.
- $(x - p)(x - q) < 0 \iff p < x < q$; $(x - p)(x - q) > 0 \iff x < p$ or $x > q$ (with $p < q$).

> [!TIP] Tips & tricks
> - Line and curve: substitute to get one quadratic. Two points / tangent / no meeting $\iff$ its discriminant $> 0$ / $= 0$ / $< 0$.
> - With $a \ne 1$, take $a$ out of the $x$ terms first: $2x^2 - 12x + 5 = 2(x - 3)^2 - 13$.
> - Hidden quadratics: $x^4 - 5x^2 + 4 = 0$ (put $u = x^2$); $2x - 7\sqrt{x} + 3 = 0$ (put $u = \sqrt{x}$, reject $u < 0$).
> - Never divide by $x$ or a bracket: factorise, or you lose a root.
> - $x^2 > 9$ is $x < -3$ or $x > 3$, never "$x > \pm 3$".
> - Check: roots $\alpha, \beta$ satisfy $\alpha + \beta = -\frac{b}{a}$, $\alpha\beta = \frac{c}{a}$.

### 1.2 Functions and graphs

- $fg(x) = f(g(x))$: apply g first. fg exists only if range of g $\subseteq$ domain of f.
- Only one-one functions have inverses. $f^{-1}$: write $y = f(x)$, make $x$ the subject, swap. Domain of $f^{-1}$ = range of f.
- $y = f^{-1}(x)$ is the reflection of $y = f(x)$ in $y = x$.

| graph | transformation |
|:---:|:---:|
| $f(x) + a$ | translation $\begin{pmatrix} 0 \\ a \end{pmatrix}$ |
| $f(x + a)$ | translation $\begin{pmatrix} -a \\ 0 \end{pmatrix}$ |
| $af(x)$ | stretch parallel to $y$-axis, factor $a$ |
| $f(ax)$ | stretch parallel to $x$-axis, factor $\frac{1}{a}$ |
| $-f(x)$ / $f(-x)$ | reflection in the $x$-axis / $y$-axis |

> [!TIP] Tips & tricks
> - Range: sketch over the given domain; check the vertex **and** both end points. Write it in terms of $f(x)$.
> - Inverse of a quadratic: complete the square first; pick the $\pm\sqrt{\ }$ sign that matches the domain.
> - $y = af(x) + b$: stretch, then translate. $f(ax + b)$: translate by $-b$, then stretch by $\frac{1}{a}$.
> - For increasing f, f and $f^{-1}$ meet on $y = x$: solve $f(x) = x$.
> - $f^{-1}(x) \ne \frac{1}{f(x)}$ and $f^2(x) = ff(x) \ne [f(x)]^2$.
> - Use the words "translation", "stretch", "reflection" with the vector, factor or axis. Never "shift".

### 1.3 Coordinate geometry

- Gradient $m = \dfrac{y_2 - y_1}{x_2 - x_1}$; distance $\sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}$; midpoint $\left(\frac{x_1 + x_2}{2}, \frac{y_1 + y_2}{2}\right)$.
- Line: $y - y_1 = m(x - x_1)$. Parallel: equal $m$. Perpendicular: $m_1 m_2 = -1$.
- Circle: $(x - a)^2 + (y - b)^2 = r^2$. Expanded $x^2 + y^2 + 2gx + 2fy + c = 0$: centre $(-g, -f)$, $r = \sqrt{g^2 + f^2 - c}$.
- Tangent $\perp$ radius; angle in a semicircle $= 90^\circ$; the perpendicular bisector of a chord passes through the centre.

> [!TIP] Tips & tricks
> - Circle through three points: the centre is where two perpendicular bisectors meet.
> - Tangent at P: gradient $= -1/m_{CP}$ where C is the centre.
> - Line meets circle: substitute and use the discriminant, or compare the distance from the centre to the line with $r$.
> - Shortest distance from a point to a line: find the foot of the perpendicular. Check with $\dfrac{|ax_0 + by_0 + c|}{\sqrt{a^2 + b^2}}$.
> - Chord at distance $d$ from the centre has length $2\sqrt{r^2 - d^2}$.
> - Centre of $(x + 4)^2 + (y - 5)^2 = 25$ is $(-4, 5)$: the signs change.

### 1.4 Circular measure

- $\pi \text{ rad} = 180^\circ$; $1 \text{ rad} \approx 57.3^\circ$.
- Arc length $s = r\theta$ `MF19` Sector area $A = \frac{1}{2}r^2\theta$ `MF19` ($\theta$ in radians)
- Chord $= 2r\sin\frac{\theta}{2}$; triangle $= \frac{1}{2}r^2\sin\theta$; segment $= \frac{1}{2}r^2(\theta - \sin\theta)$.
- Any triangle: $\frac{1}{2}ab\sin C$; $\dfrac{a}{\sin A} = \dfrac{b}{\sin B}$; $a^2 = b^2 + c^2 - 2bc\cos A$.

> [!TIP] Tips & tricks
> - Radian mode! Quick test: $\sin\frac{\pi}{6}$ must give 0.5.
> - Sector perimeter $= 2r + r\theta$; segment perimeter $=$ arc $+$ chord (no radii).
> - Major sector angle is $2\pi - \theta$.
> - Shaded regions: build from sectors, triangles and segments, adding and subtracting. Tangent meets radius at $90^\circ$.
> - For a fixed perimeter, the sector of greatest area has $\theta = 2$ rad.

### 1.5 Trigonometry

|   | $0$ | $\frac{\pi}{6} = 30^\circ$ | $\frac{\pi}{4} = 45^\circ$ | $\frac{\pi}{3} = 60^\circ$ | $\frac{\pi}{2} = 90^\circ$ |
|---|:---:|:---:|:---:|:---:|:---:|
| **sin** | $0$ | $\frac{1}{2}$ | $\frac{\sqrt{2}}{2}$ | $\frac{\sqrt{3}}{2}$ | $1$ |
| **cos** | $1$ | $\frac{\sqrt{3}}{2}$ | $\frac{\sqrt{2}}{2}$ | $\frac{1}{2}$ | $0$ |
| **tan** | $0$ | $\frac{1}{\sqrt{3}}$ | $1$ | $\sqrt{3}$ | none |

- $\tan\theta \equiv \dfrac{\sin\theta}{\cos\theta}$, $\sin^2\theta + \cos^2\theta \equiv 1$ `MF19`
- Principal values: $-\frac{\pi}{2} \le \sin^{-1}x \le \frac{\pi}{2}$, $0 \le \cos^{-1}x \le \pi$, $-\frac{\pi}{2} < \tan^{-1}x < \frac{\pi}{2}$ `MF19`
- $\sin(180^\circ - \theta) = \sin\theta$, $\cos(360^\circ - \theta) = \cos\theta$, $\tan(180^\circ + \theta) = \tan\theta$. CAST gives the signs.
- $y = a\sin(bx) + c$: amplitude $|a|$, period $\frac{360^\circ}{b}$ (tan: $\frac{180^\circ}{b}$), range $c \pm |a|$.

> [!TIP] Tips & tricks
> - Solving: $\sin x = k \Rightarrow x = \alpha,\ 180^\circ - \alpha$; $\cos x = k \Rightarrow x = \pm\alpha$; $\tan x = k \Rightarrow x = \alpha,\ \alpha + 180^\circ$; then add whole periods.
> - $\sin 2x = k$ for $0 \le x \le 360^\circ$: find every $2x$ in $[0, 720^\circ]$, then halve.
> - Never divide by $\sin x$ or $\cos x$: factorise. Swap $\sin^2$ for $1 - \cos^2$ to get a quadratic in one function.
> - Identities: start from the harder side, write everything in sin and cos, and work to the other side.
> - $\cos\theta = -2$ has no solution: $|\sin|, |\cos| \le 1$.

### 1.6 Series

- $(a + b)^n = a^n + \binom{n}{1}a^{n-1}b + \binom{n}{2}a^{n-2}b^2 + \cdots + b^n$, $\binom{n}{r} = \dfrac{n!}{r!(n - r)!}$ `MF19`
- General term $\binom{n}{r}a^{n-r}b^r$ is the $(r + 1)$th term.
- AP: $u_n = a + (n - 1)d$, $S_n = \frac{n}{2}(a + l) = \frac{n}{2}\{2a + (n - 1)d\}$ `MF19`
- GP: $u_n = ar^{n-1}$, $S_n = \dfrac{a(1 - r^n)}{1 - r}$, $S_\infty = \dfrac{a}{1 - r}$ for $|r| < 1$ `MF19`

> [!TIP] Tips & tricks
> - Coefficient of $x^k$ in $\left(ax + \frac{b}{x}\right)^n$: power of $x$ in the general term is $n - 2r$; set it equal to $k$.
> - In $(1 + 2x)(1 - x)^6$, the $x^2$ term $= 1 \times (x^2 \text{ term}) + 2x \times (x \text{ term})$.
> - Bracket the whole second term: $(-2x)^3 = -8x^3$.
> - Three terms $a, b, c$: AP $\iff 2b = a + c$; GP $\iff b^2 = ac$. And $u_n = S_n - S_{n-1}$.
> - "5% increase each year" is a GP with $r = 1.05$, not an AP.
> - "Least $n$": solve with logs or trial, round **up**, and check $n - 1$ and $n$.

### 1.7 Differentiation

- $\dfrac{d}{dx}x^n = nx^{n-1}$ `MF19` for any rational $n$.
- Chain rule $\dfrac{dy}{dx} = \dfrac{dy}{du} \cdot \dfrac{du}{dx}$; $\dfrac{d}{dx}(ax + b)^n = an(ax + b)^{n-1}$.
- Tangent $y - y_1 = m(x - x_1)$; normal gradient $-\frac{1}{m}$.
- $f'(x) > 0$ increasing, $f'(x) < 0$ decreasing. Stationary: $f'(x) = 0$; $f'' < 0$ maximum, $f'' > 0$ minimum.
- Connected rates: $\dfrac{dy}{dt} = \dfrac{dy}{dx} \times \dfrac{dx}{dt}$.

> [!TIP] Tips & tricks
> - Rewrite first: $\dfrac{3}{x^2} = 3x^{-2}$, $\sqrt{x} = x^{1/2}$, $\dfrac{x^2 + 1}{\sqrt{x}} = x^{3/2} + x^{-1/2}$.
> - Optimisation: use the constraint to write the quantity in **one** variable, differentiate, set to 0, check with $f''$, answer what was asked (the maximum *value*?).
> - Rates: write $V$ in terms of $h$, find $\frac{dV}{dh}$, then $\frac{dh}{dt} = \frac{dV/dt}{dV/dh}$. Substitute numbers **after** differentiating.
> - "Increasing for all $x$": complete the square on $f'(x)$ to show it is positive.
> - If $f'' = 0$, test the sign of $f'$ either side.

### 1.8 Integration

- $\displaystyle\int x^n\,dx = \frac{x^{n+1}}{n + 1} + c\ (n \ne -1)$ `MF19` $\displaystyle\int (ax + b)^n\,dx = \frac{(ax + b)^{n+1}}{a(n + 1)} + c$
- $\displaystyle\int_a^b f(x)\,dx = F(b) - F(a)$. Area below the $x$-axis comes out negative.
- Area between curves $= \int (\text{top} - \text{bottom})\,dx$; next to the $y$-axis $= \int x\,dy$.
- Volumes: $V = \pi\int y^2\,dx$ (about $x$-axis), $V = \pi\int x^2\,dy$ (about $y$-axis); hollow: $\pi\int (y_1^2 - y_2^2)\,dx$.
- Improper: $\int_1^\infty$ or an infinite integrand: replace by a letter and take the limit.

> [!TIP] Tips & tricks
> - Check any integral by differentiating it.
> - Gradient + point gives the curve: integrate, then substitute the point to find $c$.
> - Curve crosses the axis? Split at the roots and add the sizes of the pieces.
> - Parabola and line meeting at $\alpha, \beta$: area $= \dfrac{|p|(\beta - \alpha)^3}{6}$ ($p$ = coefficient of $x^2$). A fast check.
> - Volumes: square $y$ first, then expand. $\pi\int (y_1 - y_2)^2$ is wrong.
> - Cannot integrate a product term by term: expand or divide first.

\newpage

## Pure Mathematics 3 (Paper 3, also covers Paper 2)

### 3.1 Algebra

- $|x - a| < b \iff a - b < x < a + b$; $|x - a| > b \iff x < a - b$ or $x > a + b$; $|p| = |q| \iff p^2 = q^2$.
- $p(x) = d(x)q(x) + r(x)$. Remainder on dividing by $ax + b$ is $p\left(-\frac{b}{a}\right)$; $(x - a)$ is a factor $\iff p(a) = 0$.
- Partial fractions: $\dfrac{A}{ax + b}$; repeated $\dfrac{B}{cx + d} + \dfrac{C}{(cx + d)^2}$; quadratic $\dfrac{Bx + C}{x^2 + c^2}$.
- $(1 + x)^n = 1 + nx + \dfrac{n(n - 1)}{2!}x^2 + \dfrac{n(n - 1)(n - 2)}{3!}x^3 + \ldots$, $|x| < 1$ `MF19`
- $(a + bx)^n = a^n\left(1 + \frac{b}{a}x\right)^n$, valid for $|x| < \left|\frac{a}{b}\right|$.

> [!TIP] Tips & tricks
> - $|2x - 1| < |x + 3|$: both sides are $\ge 0$, so square and solve the quadratic inequality. Or sketch both V-graphs.
> - Cover-up for distinct linear factors: $\dfrac{5x + 1}{(x - 1)(x + 2)}$: $A = \frac{6}{3} = 2$ (put $x = 1$, cover $x - 1$), $B = \frac{-9}{-3} = 3$.
> - Degree of top $\ge$ degree of bottom: divide first.
> - Long division: write missing powers as $0x^2$.
> - Sum of two expansions: validity is the **smaller** interval.
> - $(2 + x)^{-1} = 2^{-1}\left(1 + \frac{x}{2}\right)^{-1}$: the factor is $2^n$, not 2.

### 3.2 Logarithms and exponentials

- $\log_a x = y \iff a^y = x$; $\log_a 1 = 0$, $\log_a a = 1$; only for $x > 0$.
- $\log xy = \log x + \log y$, $\log\frac{x}{y} = \log x - \log y$, $\log x^k = k\log x$, $\log_a b = \dfrac{\ln b}{\ln a}$.
- $e^{\ln x} = x$, $\ln e^x = x$; $y = e^x$ and $y = \ln x$ are reflections in $y = x$.
- $y = kx^n \Rightarrow \ln y = \ln k + n\ln x$ (plot $\ln y$ against $\ln x$). $y = ka^x \Rightarrow \ln y = \ln k + x\ln a$ (plot $\ln y$ against $x$).

> [!TIP] Tips & tricks
> - $a^x = b \Rightarrow x = \dfrac{\ln b}{\ln a}$. In an inequality, dividing by $\ln a < 0$ (when $0 < a < 1$) reverses the sign.
> - $e^{2x} - 5e^x + 6 = 0$: put $u = e^x$; reject $u \le 0$.
> - Line on a log graph: gradient $= n$ (or $\ln a$), intercept $= \ln k$, so $k = e^{\text{intercept}}$.
> - Half-life of $N_0e^{-kt}$ is $\frac{\ln 2}{k}$.
> - No rule for $\log(x + y)$. Reject solutions that make a log's argument $\le 0$.

### 3.3 Trigonometry

- $\sec\theta = \frac{1}{\cos\theta}$, $\operatorname{cosec}\theta = \frac{1}{\sin\theta}$, $\cot\theta = \frac{\cos\theta}{\sin\theta}$; $1 + \tan^2\theta \equiv \sec^2\theta$, $\cot^2\theta + 1 \equiv \operatorname{cosec}^2\theta$ `MF19`
- $\sin(A \pm B) \equiv \sin A\cos B \pm \cos A\sin B$; $\cos(A \pm B) \equiv \cos A\cos B \mp \sin A\sin B$; $\tan(A \pm B) \equiv \dfrac{\tan A \pm \tan B}{1 \mp \tan A\tan B}$ `MF19`
- $\sin 2A \equiv 2\sin A\cos A$; $\cos 2A \equiv \cos^2 A - \sin^2 A \equiv 2\cos^2 A - 1 \equiv 1 - 2\sin^2 A$; $\tan 2A \equiv \dfrac{2\tan A}{1 - \tan^2 A}$ `MF19`
- $a\sin\theta \pm b\cos\theta = R\sin(\theta \pm \alpha)$; $a\cos\theta \pm b\sin\theta = R\cos(\theta \mp \alpha)$; $R = \sqrt{a^2 + b^2}$, $\tan\alpha = \frac{b}{a}$.

> [!TIP] Tips & tricks
> - Greatest and least of $R\sin(\theta + \alpha)$ are $\pm R$; so $\dfrac{1}{5 + R\sin(\theta + \alpha)}$ is greatest when $\sin = -1$.
> - Solving $R\sin(\theta + \alpha) = k$: shift the interval by $\alpha$ first.
> - Exact values: $\tan 75^\circ = \tan(45^\circ + 30^\circ) = 2 + \sqrt{3}$; $\cos 15^\circ = \frac{\sqrt{6} + \sqrt{2}}{4}$.
> - $\sin 3\theta$, $\cos 3\theta$: write $3\theta$ as $2\theta + \theta$.
> - Choose the $\cos 2A$ form that leaves one function: $1 - 2\sin^2 A$ if the rest is in sin.
> - sec goes with cos; cosec with sin.

### 3.4 Differentiation

| $f(x)$ | $f'(x)$ | $f(x)$ | $f'(x)$ |
|---|---|---|---|
| $e^x$ | $e^x$ | $\ln x$ | $\frac{1}{x}$ |
| $\sin x$ | $\cos x$ | $\cos x$ | $-\sin x$ |
| $\tan x$ | $\sec^2 x$ | $\sec x$ | $\sec x\tan x$ |
| $\operatorname{cosec} x$ | $-\operatorname{cosec} x\cot x$ | $\cot x$ | $-\operatorname{cosec}^2 x$ |
| $\tan^{-1} x$ | $\frac{1}{1 + x^2}$ | $a^x$ | $a^x\ln a$ |

- Table above (except $a^x$) `MF19`. Product $(uv)' = uv' + vu'$; quotient $\left(\frac{u}{v}\right)' = \dfrac{vu' - uv'}{v^2}$; parametric $\dfrac{dy}{dx} = \dfrac{dy/dt}{dx/dt}$ `MF19`
- Chain: $\frac{d}{dx}e^{f(x)} = f'(x)e^{f(x)}$, $\frac{d}{dx}\ln f(x) = \frac{f'(x)}{f(x)}$, $\frac{d}{dx}\sin(ax + b) = a\cos(ax + b)$.
- Implicit: $\frac{d}{dx}y^2 = 2y\frac{dy}{dx}$; $\frac{d}{dx}(xy) = x\frac{dy}{dx} + y$.

> [!TIP] Tips & tricks
> - Simplify logs before differentiating: $\ln\left(x^2\sqrt{x + 1}\right) = 2\ln x + \frac{1}{2}\ln(x + 1)$.
> - $\frac{d}{dx}\ln(5x) = \frac{1}{x}$, not $\frac{1}{5x}$.
> - Stationary points: factor out $e^{()}$, which is never 0.
> - Implicit stationary points: set the numerator of $\frac{dy}{dx}$ to 0 and solve with the curve's equation.
> - Trig derivatives need radians.

### 3.5 Integration

- $\int e^x = e^x$; $\int \frac{1}{x} = \ln|x|$; $\int \sin x = -\cos x$; $\int \cos x = \sin x$; $\int \sec^2 x = \tan x$; $\displaystyle\int \frac{1}{x^2 + a^2} = \frac{1}{a}\tan^{-1}\frac{x}{a}$ `MF19`
- $\displaystyle\int \frac{f'(x)}{f(x)}dx = \ln|f(x)|$; $\displaystyle\int u\frac{dv}{dx}dx = uv - \int v\frac{du}{dx}dx$ `MF19`
- Linear inside: $\int f(ax + b)\,dx = \frac{1}{a}F(ax + b) + c$, e.g. $\int e^{3x} = \frac{1}{3}e^{3x}$, $\int \frac{1}{2x + 1} = \frac{1}{2}\ln|2x + 1|$.
- $\sin^2 x = \frac{1}{2}(1 - \cos 2x)$, $\cos^2 x = \frac{1}{2}(1 + \cos 2x)$, $\tan^2 x = \sec^2 x - 1$.
- Trapezium rule: $\int_a^b y\,dx \approx \frac{h}{2}\{y_0 + 2(y_1 + \cdots + y_{n-1}) + y_n\}$, $h = \frac{b - a}{n}$.

> [!TIP] Tips & tricks
> - By parts, choose $u$ by LIATE: Log, Inverse trig, Algebraic, Trig, Exponential. $\int \ln x\,dx = x\ln x - x$ ($u = \ln x$, $v' = 1$).
> - Substitution: replace $x$, $dx$ **and the limits**.
> - Spot $\frac{f'}{f}$: $\int \frac{x}{x^2 + 1}dx = \frac{1}{2}\ln(x^2 + 1)$; $\int \tan x\,dx = \ln|\sec x|$.
> - Trapezium rule over-estimates where the curve is concave up (bends upwards), under-estimates where concave down.
> - Exact answers: combine logs, e.g. $\ln\frac{125}{16}$.

### 3.6 Numerical solution of equations

- f continuous on $[a, b]$ and $f(a), f(b)$ of opposite signs $\Rightarrow$ a root in $(a, b)$.
- Iteration $x_{n+1} = F(x_n)$: a limit $\alpha$ satisfies $\alpha = F(\alpha)$. It converges near $\alpha$ if $|F'(\alpha)| < 1$.
- Root $= \alpha$ to 3 d.p.: show a sign change over $[\alpha - 0.0005,\ \alpha + 0.0005]$.

> [!TIP] Tips & tricks
> - Say "continuous" when you use a sign change; give both values and their signs.
> - Calculator: type $x_0$, =, then the formula with ANS; press = repeatedly. Write each iterate to one more d.p. than required.
> - Count roots by sketching two simple graphs (e.g. $y = e^x$ and $y = 4 - x$) and counting crossings.
> - "What equation does the iteration solve?": put $x_{n+1} = x_n = x$ and simplify.
> - A sign change across an asymptote (like $\tan x$ at $\frac{\pi}{2}$) is not a root.

### 3.7 Vectors

- $|\mathbf{a}| = \sqrt{x^2 + y^2 + z^2}$; unit vector $\frac{\mathbf{a}}{|\mathbf{a}|}$; $\overrightarrow{AB} = \mathbf{b} - \mathbf{a}$; midpoint $\frac{1}{2}(\mathbf{a} + \mathbf{b})$.
- $\mathbf{a} \cdot \mathbf{b} = a_1b_1 + a_2b_2 + a_3b_3 = |\mathbf{a}||\mathbf{b}|\cos\theta$ `MF19`; perpendicular $\iff \mathbf{a} \cdot \mathbf{b} = 0$.
- Line $\mathbf{r} = \mathbf{a} + \lambda\mathbf{b}$; through A and B: $\mathbf{r} = \mathbf{a} + \lambda(\mathbf{b} - \mathbf{a})$.
- Two lines: parallel if directions are multiples; otherwise solve two components, test the third: intersect or **skew**.
- Acute angle between lines: $\cos\theta = \dfrac{|\mathbf{b} \cdot \mathbf{d}|}{|\mathbf{b}||\mathbf{d}|}$ (direction vectors only).
- Foot N of perpendicular from P: $(\mathbf{a} + \lambda\mathbf{b} - \mathbf{p}) \cdot \mathbf{b} = 0$; distance $= |\overrightarrow{PN}|$.

> [!TIP] Tips & tricks
> - Is P on the line? Find $\lambda$ from one component, check the other two.
> - Use different letters ($\lambda, \mu$) for different lines.
> - Parallelogram ABCD: $\mathbf{d} = \mathbf{a} + \mathbf{c} - \mathbf{b}$. P divides AB in $m : n$: $\mathbf{p} = \dfrac{n\mathbf{a} + m\mathbf{b}}{m + n}$.
> - Reflection of P in a line: $\mathbf{p}' = 2\mathbf{n} - \mathbf{p}$ (N = foot of perpendicular).
> - Angle at B: both vectors must start at B ($\overrightarrow{BA}, \overrightarrow{BC}$).

### 3.8 Differential equations

- Separable: $\dfrac{dy}{dx} = f(x)g(y) \Rightarrow \displaystyle\int \frac{1}{g(y)}dy = \int f(x)\,dx$, with **one** constant.
- $\dfrac{dy}{dt} = ky \Rightarrow y = Ae^{kt}$. "Proportional to" brings in $k$; "decreasing" needs a minus sign.
- Cooling: $\theta = \theta_{\text{room}} + (\theta_0 - \theta_{\text{room}})e^{-kt}$.

> [!TIP] Tips & tricks
> - $\ln|y| = x^2 + c \Rightarrow y = Ae^{x^2}$, not $e^{x^2} + c$.
> - Use the initial condition for the constant straight after integrating; use a second fact to find $k$.
> - $\dfrac{1}{y(a - y)}$ needs partial fractions before integrating.
> - Long-term behaviour: let $t \to \infty$ and say what it means in context.

### 3.9 Complex numbers

- $i^2 = -1$; $z = x + iy$; $z^* = x - iy$; $zz^* = |z|^2$; $z + z^* = 2\,\mathrm{Re}\,z$.
- Divide: multiply top and bottom by the conjugate of the bottom.
- $|z| = \sqrt{x^2 + y^2}$; $\arg z \in (-\pi, \pi]$; $z = r(\cos\theta + i\sin\theta) = re^{i\theta}$.
- $|z_1z_2| = |z_1||z_2|$, $\arg(z_1z_2) = \arg z_1 + \arg z_2$; for $\frac{z_1}{z_2}$ divide moduli, subtract arguments.
- Real coefficients: non-real roots come in pairs $w, w^*$; $(z - w)(z - w^*) = z^2 - 2\,\mathrm{Re}(w)z + |w|^2$.
- Loci: $|z - a| = r$ circle; $|z - a| = |z - b|$ perpendicular bisector; $\arg(z - a) = \theta$ half-line from $a$.

> [!TIP] Tips & tricks
> - Sketch for the argument: $\arg(-1 - i) = -\frac{3\pi}{4}$, not $\frac{\pi}{4}$.
> - Square roots of $a + ib$: $(x + iy)^2$: $x^2 - y^2 = a$, $2xy = b$; $x, y$ are real.
> - Least and greatest $|z|$ on $|z - a| = r$: $|a| \mp r$.
> - Multiplying by $i$ rotates $90^\circ$ anticlockwise.
> - $\mathrm{Im}(3 + 4i) = 4$, not $4i$.

\newpage

## Probability & Statistics 1 (Paper 5)

### 5.1 Representation of data

- $\bar{x} = \dfrac{\Sigma x}{n} = \dfrac{\Sigma xf}{\Sigma f}$; $\mathrm{SD} = \sqrt{\dfrac{\Sigma x^2}{n} - \bar{x}^2} = \sqrt{\dfrac{\Sigma x^2 f}{\Sigma f} - \bar{x}^2}$ `MF19`
- Coded: $\bar{x} = a + \dfrac{\Sigma(x - a)}{n}$; $\mathrm{Var} = \dfrac{\Sigma(x - a)^2}{n} - \left(\dfrac{\Sigma(x - a)}{n}\right)^2$.
- $y = ax + b \Rightarrow \bar{y} = a\bar{x} + b$, $\mathrm{SD}_y = |a|\,\mathrm{SD}_x$.
- Histogram: frequency density $= \dfrac{\text{frequency}}{\text{class width}}$; area $\propto$ frequency.
- $\mathrm{IQR} = Q_3 - Q_1$. Outliers (if asked): below $Q_1 - 1.5\,\mathrm{IQR}$ or above $Q_3 + 1.5\,\mathrm{IQR}$.

> [!TIP] Tips & tricks
> - Use class boundaries: "10–19" (whole numbers) is 9.5 to 19.5.
> - Cumulative frequency: plot at **upper** boundaries; median at $\frac{n}{2}$, quartiles at $\frac{n}{4}$, $\frac{3n}{4}$.
> - Combine two groups: add $n$, $\Sigma x$, $\Sigma x^2$; never average the SDs.
> - Compare: one average **and** one spread, in context. Median/IQR resist outliers.
> - Stem-and-leaf needs a key.

### 5.2 Permutations and combinations

- $n$ different objects in a row: $n!$ ($0! = 1$). With repeats: $\dfrac{n!}{p!\,q!\cdots}$.
- ${}^nP_r = \dfrac{n!}{(n - r)!}$ (order matters); ${}^nC_r = \dfrac{n!}{r!(n - r)!}$ (order does not).
- "And" multiplies; "or" (separate cases) adds.

> [!TIP] Tips & tricks
> - Together: glue into one block, then multiply by the arrangements inside it.
> - Apart: total $-$ together (for two items); for several, the gap method: arrange the others, then choose gaps.
> - Fill restricted positions first; split into cases when restrictions overlap. Zero cannot lead a number.
> - "At least one" = total $-$ none, or add cases. Never "choose one, then any".
> - Swap two chosen items: if the outcome changes, order matters (P); if not, use C.

### 5.3 Probability

- $P(A') = 1 - P(A)$; $P(A \cup B) = P(A) + P(B) - P(A \cap B)$.
- Mutually exclusive: $P(A \cap B) = 0$. Independent: $P(A \cap B) = P(A)P(B)$.
- $P(A \mid B) = \dfrac{P(A \cap B)}{P(B)}$.

> [!TIP] Tips & tricks
> - Trees: multiply along branches, add the paths you want. Without replacement, the denominators drop.
> - "At least one" $= 1 - P(\text{none})$.
> - Show independence with numbers: work out both $P(A \cap B)$ and $P(A)P(B)$.
> - Exclusive events (non-zero probabilities) are never independent.
> - Reverse ("given the later event"): one path $\div$ all paths to that event.
> - Two dice: count 36 ordered pairs, not 11 totals. "One red, one blue" happens in two orders.

### 5.4 Discrete random variables

- $\Sigma p = 1$; $E(X) = \Sigma xp$, $\mathrm{Var}(X) = \Sigma x^2p - \{E(X)\}^2$ `MF19`
- $B(n, p)$: $P(X = r) = \binom{n}{r}p^r(1 - p)^{n-r}$, $\mu = np$, $\sigma^2 = np(1 - p)$ `MF19`
- $\mathrm{Geo}(p)$: $P(X = r) = p(1 - p)^{r-1}$, $\mu = \frac{1}{p}$ `MF19`; $P(X > r) = (1 - p)^r$, $P(X \le r) = 1 - (1 - p)^r$.

> [!TIP] Tips & tricks
> - Binomial conditions in context: fixed number of independent trials, two outcomes, constant $p$.
> - Write the inequality first: "more than 3" is $X \ge 4$; "at least 2" is $1 - P(X \le 1)$.
> - Fair game: expected gain $= 0$.
> - Geometric: $P(X \ge r) = (1 - p)^{r-1}$; careful with $>$ versus $\ge$.
> - Mode: the value with the largest probability.

### 5.5 The normal distribution

- $Z = \dfrac{X - \mu}{\sigma} \sim N(0, 1)$; $\Phi(z) = P(Z \le z)$; $\Phi(-z) = 1 - \Phi(z)$ (table in MF19).
- About 68%, 95%, 99.7% lie within 1, 2, 3 SDs of $\mu$.
- $B(n, p) \approx N(np,\ np(1 - p))$ when $np > 5$ and $n(1 - p) > 5$, with a continuity correction.

| **discrete** | $X \le 20$ | $X < 20$ | $X \ge 20$ | $X > 20$ | $X = 20$ |
|---|:---:|:---:|:---:|:---:|:---:|
| **normal** | $Y < 20.5$ | $Y < 19.5$ | $Y > 19.5$ | $Y > 20.5$ | $19.5 < Y < 20.5$ |

| **tail area** | 10% | 5% | 2.5% | 1% | 0.5% |
|:---:|:---:|:---:|:---:|:---:|:---:|
| $z$ | 1.282 | 1.645 | 1.960 | 2.326 | 2.576 |

> [!TIP] Tips & tricks
> - Always sketch and shade. $N(50, 16)$ has $\sigma = 4$, not 16.
> - Inverse: area to the left $\to z$; if that area is below 0.5, $z$ is negative. Then $x = \mu + z\sigma$.
> - Two unknowns: one equation $\frac{x - \mu}{\sigma} = z$ for each given probability; solve simultaneously.
> - Use $z$ to at least 3 s.f. (1.645, not 1.6). Show the standardisation: it earns a mark.

\newpage

## Probability & Statistics 2 (Paper 6)

### 6.1 The Poisson distribution

- $\mathrm{Po}(\lambda)$: $P(X = r) = e^{-\lambda}\dfrac{\lambda^r}{r!}$, $\mu = \lambda$, $\sigma^2 = \lambda$ `MF19`
- Conditions: events occur singly, independently, at random, at a constant average rate.
- Scale $\lambda$ with the interval. $X \sim \mathrm{Po}(\lambda)$, $Y \sim \mathrm{Po}(\mu)$ independent $\Rightarrow X + Y \sim \mathrm{Po}(\lambda + \mu)$.
- $B(n, p) \approx \mathrm{Po}(np)$ if $n > 50$, $np < 5$. $\mathrm{Po}(\lambda) \approx N(\lambda, \lambda)$ if $\lambda > 15$ (continuity correction).

> [!TIP] Tips & tricks
> - New interval? Find the new mean first; never scale a probability.
> - $P(X \ge 3) = 1 - P(X \le 2)$: there is no upper end to add up to.
> - Recurrence: $P(X = r + 1) = \frac{\lambda}{r + 1}P(X = r)$.
> - Data fits a Poisson model if mean $\approx$ variance.
> - $2X$ and $X - Y$ are not Poisson.

### 6.2 Linear combinations of random variables

- $E(aX + b) = aE(X) + b$; $\mathrm{Var}(aX + b) = a^2\mathrm{Var}(X)$.
- $E(aX + bY) = aE(X) + bE(Y)$; independent: $\mathrm{Var}(aX \pm bY) = a^2\mathrm{Var}(X) + b^2\mathrm{Var}(Y)$.
- Independent normals: $aX + bY \sim N(a\mu_X + b\mu_Y,\ a^2\sigma_X^2 + b^2\sigma_Y^2)$.
- $X_1 + \cdots + X_n$: variance $n\sigma^2$. $nX$: variance $n^2\sigma^2$.

> [!TIP] Tips & tricks
> - Variances always **add**, even for differences. Square root only at the end.
> - $P(X > Y) = P(X - Y > 0)$. "More than twice" uses $X - 2Y$; "more than two items" uses $X - Y_1 - Y_2$.
> - Total of 12 separate people: $12\sigma^2$, not $144\sigma^2$.
> - State the distribution, e.g. "$T \sim N(900, 1728)$", before standardising.

### 6.3 Continuous random variables

- $f(x) \ge 0$, $\int f(x)\,dx = 1$; $P(a < X < b) = \int_a^b f(x)\,dx$; $P(X = a) = 0$.
- $E(X) = \int xf(x)\,dx$, $\mathrm{Var}(X) = \int x^2f(x)\,dx - \{E(X)\}^2$ `MF19`
- Median $m$: $\int_{\text{lower}}^m f(x)\,dx = 0.5$. Percentiles the same way.
- Uniform on $[a, b]$: $f = \frac{1}{b - a}$, mean $\frac{a + b}{2}$, variance $\frac{(b - a)^2}{12}$.

> [!TIP] Tips & tricks
> - $f(x)$ is not a probability and can be greater than 1.
> - Symmetric pdf: mean = median = the line of symmetry; say so, no integration needed.
> - Median equation with several roots: keep the one inside the range, and say why.
> - Infinite range: show the limit, e.g. $\frac{1}{x^3} \to 0$ as $x \to \infty$.
> - Positive skew: mode $<$ median $<$ mean.

### 6.4 Sampling and estimation

- $\bar{X} \sim N\left(\mu, \frac{\sigma^2}{n}\right)$: exact if $X$ is normal; approximately, for large $n$, by the Central Limit Theorem `MF19`
- Unbiased estimates: $\bar{x} = \frac{\Sigma x}{n}$, $s^2 = \dfrac{1}{n - 1}\left(\Sigma x^2 - \dfrac{(\Sigma x)^2}{n}\right)$ `MF19`
- CI for $\mu$: $\bar{x} \pm z\dfrac{\sigma}{\sqrt{n}}$ (use $s$ for large $n$). 90%, 95%, 98%, 99%: $z = 1.645,\ 1.96,\ 2.326,\ 2.576$.
- CI for $p$: $\hat{p} \pm z\sqrt{\dfrac{\hat{p}(1 - \hat{p})}{n}}$; sample proportion $\approx N\left(p, \frac{p(1 - p)}{n}\right)$ `MF19`

> [!TIP] Tips & tricks
> - One item uses $\sigma$; the mean of $n$ items uses $\frac{\sigma}{\sqrt{n}}$.
> - Coded data: $\Sigma(x - a)$ shifts the mean by $a$; the variance does not change.
> - 95% CI meaning: 95% of intervals made this way contain $\mu$. Not "95% chance $\mu$ is in it".
> - To halve the width, multiply $n$ by 4. Minimum sample size: round **up**.
> - Random sample: every possible sample equally likely. Explain bias in context.

### 6.5 Hypothesis tests

- $H_0$: parameter = value; $H_1$: $<, >$ (one-tailed) or $\ne$ (two-tailed: $\frac{\alpha}{2}$ in each tail).
- Binomial or Poisson: compare $P(X \ge x)$ or $P(X \le x)$ with $\alpha$. Never $P(X = x)$.
- Mean: $z = \dfrac{\bar{x} - \mu_0}{\sigma/\sqrt{n}}$; compare with the critical value.
- Type I: reject a true $H_0$; $P = \alpha$ (normal) or the actual significance level (discrete). Type II: fail to reject a false $H_0$.

> [!TIP] Tips & tricks
> - Define the parameter in context: "$p$ = proportion of all customers who …".
> - Scale $\lambda$: 3.2 per month for 4 months is $\mathrm{Po}(12.8)$.
> - Critical region (discrete): show the two tail probabilities either side of $\alpha$.
> - Type II: find the acceptance region under $H_0$, then its probability under the new value.
> - Conclude in context with "evidence": "There is sufficient evidence at the 5% level that …". Say "do not reject $H_0$", never "accept".

---

*Made for the 9709 Maths Study Guide. Formulas checked against the 2026–27 syllabus and its MF19 list. Mechanics (Paper 4) is not included.*
