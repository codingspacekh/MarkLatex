---
title: IMO training cheat sheet
author: IMO Training Plan
header: IMO training | Results, lemmas and tricks | Stages 1 to 3
footer: {author} | {date} | Page {page} of {pages}
---

# IMO training: results, lemmas and tricks

Companion to the IMO Training Plan and the Pathfinder to Olympiad Mathematics lesson guides. Algebra, number theory, combinatorics and geometry, plus proof and contest strategy.

`Wk 13` the training-plan week where it is taught. Olympiads give no formula sheet: learn all of it, and prove any lesser-known lemma you quote.

**Tips & tricks** how it is used, and the usual traps.

---

## Proof strategy and Algebra

### P1 Writing a proof `Wk 1–3, 70`

- **Direct**: from the hypotheses to the claim. **Contrapositive**: prove "not Q $\Rightarrow$ not P". **Contradiction**: assume the opposite, reach an impossibility.
- **Induction**: base case, then $P(n) \Rightarrow P(n + 1)$. **Strong**: assume all $P(k)$, $k \le n$. Stuck? Prove a **stronger** statement, or go forwards–backwards (all powers of 2, then $n \Rightarrow n - 1$).
- **Extremal**: take the largest, smallest, or first counterexample. **Infinite descent**: a smallest positive solution gives a smaller one.
- **Cases**: say why the cases cover everything. **WLOG** only when the problem really is symmetric under that relabelling.
- "Find all": prove these work **and** nothing else works. "Maximum": show the bound **and** an example that attains it.

> [!TIP] Tips & tricks
> - Try $n = 1, 2, 3, 4, 5$ on paper before any theory. Guess the answer, then prove it.
> - Write claims as numbered lemmas. Markers give partial credit for proved lemmas, almost nothing for an unproved answer.
> - Check where every hypothesis is used. An unused one means a gap or a misread problem.

### P2 Contest day `Wk 92–104`

- Two days, 3 problems each, 4.5 hours, 7 points per problem. Problems 1 and 4 are usually the most accessible; 3 and 6 the hardest.
- First 30 minutes: read all three, try small cases on each, then commit to one.
- Time check every hour: no progress in 75 minutes, switch problems, and come back later.
- Last 30 to 40 minutes: write up what you have. A clean partial result scores; scrap paper does not.

> [!TIP] Tips & tricks
> - Stuck: specialise, generalise, work backwards, draw it bigger, find an invariant, look at the extreme case, change variables.
> - Geometry: draw a large, accurate figure with a compass first. Conjectures come from the picture.
> - One problem fully solved beats three half-solved.

### A1 Identities and factorisations `Wk 4`

- $a^n - b^n = (a - b)(a^{n-1} + a^{n-2}b + \cdots + b^{n-1})$; for odd $n$: $a^n + b^n = (a + b)(a^{n-1} - a^{n-2}b + \cdots + b^{n-1})$.
- $a^3 + b^3 + c^3 - 3abc = (a + b + c)(a^2 + b^2 + c^2 - ab - bc - ca) = \frac{1}{2}(a + b + c)\left[(a - b)^2 + (b - c)^2 + (c - a)^2\right]$.
- So $a + b + c = 0 \Rightarrow a^3 + b^3 + c^3 = 3abc$.
- Sophie Germain: $a^4 + 4b^4 = (a^2 + 2ab + 2b^2)(a^2 - 2ab + 2b^2)$.
- $(a^2 + b^2)(c^2 + d^2) = (ac - bd)^2 + (ad + bc)^2$.
- $(x + y)(y + z)(z + x) = (x + y + z)(xy + yz + zx) - xyz$.
- $xy + ax + by = (x + b)(y + a) - ab$ (Simon's factoring trick).
- $\dfrac{1}{k(k + 1)} = \dfrac{1}{k} - \dfrac{1}{k + 1}$, $\dfrac{1}{\sqrt{k} + \sqrt{k + 1}} = \sqrt{k + 1} - \sqrt{k}$ (telescoping).

> [!TIP] Tips & tricks
> - Symmetric expressions in $a, b, c$: rewrite with $p = a + b + c$, $q = ab + bc + ca$, $r = abc$; e.g. $a^2 + b^2 + c^2 = p^2 - 2q$.
> - Huge numbers like $2^{4k} + 4 \cdot 3^4$: look for Sophie Germain or a difference of squares.

### A2 Polynomials `Wk 10, 39, 55`

- Remainder theorem: $P(x)$ leaves $P(a)$ on division by $x - a$. A nonzero polynomial of degree $n$ has at most $n$ roots, so two degree-$\le n$ polynomials that agree at $n + 1$ points are equal.
- Vieta, for $a_nx^n + \cdots + a_0$ with roots $r_i$: $\sum r_i = -\frac{a_{n-1}}{a_n}$, $\sum_{i<j} r_ir_j = \frac{a_{n-2}}{a_n}$, …, $\prod r_i = (-1)^n\frac{a_0}{a_n}$.
- Newton's sums, $p_k = \sum r_i^k$, $e_k$ elementary symmetric: $p_k - e_1p_{k-1} + e_2p_{k-2} - \cdots + (-1)^k ke_k = 0$ for $k \le n$.
- Integer coefficients: $a - b \mid P(a) - P(b)$. Rational roots $\frac{p}{q}$ (lowest terms) have $p \mid a_0$, $q \mid a_n$.
- Real coefficients: non-real roots come in conjugate pairs. Rational coefficients: $a + b\sqrt{d}$ roots pair with $a - b\sqrt{d}$.
- Lagrange interpolation: $P(x) = \sum_i y_i \prod_{j \ne i} \dfrac{x - x_j}{x_i - x_j}$.
- Eisenstein: if prime $p$ divides every coefficient except $a_n$, and $p^2 \nmid a_0$, then $P$ is irreducible over $\mathbb{Q}$.
- If $\deg P = n$, the $n$-th finite difference is constant $n!\,a_n$. $P(k) \in \mathbb{Z}$ at $n + 1$ consecutive integers $\Rightarrow P = \sum c_k\binom{x}{k}$ with $c_k \in \mathbb{Z}$, integer at every integer.

> [!TIP] Tips & tricks
> - Make roots: if $P(k) = k$ for many $k$, study $Q(x) = P(x) - x$.
> - Compare degrees and leading coefficients first in polynomial functional equations.
> - Roots of unity filter, $\omega = e^{2\pi i/3}$: $\sum_{3 \mid k} a_k = \frac{1}{3}\left(P(1) + P(\omega) + P(\omega^2)\right)$.

### A3 Classical inequalities `Wk 13, 21, 34, 48`

- Means (positive reals): $\sqrt{\frac{\sum a_i^2}{n}} \ge \frac{\sum a_i}{n} \ge \sqrt[n]{\prod a_i} \ge \frac{n}{\sum 1/a_i}$; equality iff all equal. Power means $M_r$ increase with $r$.
- Weighted AM–GM: $w_1a_1 + \cdots + w_na_n \ge a_1^{w_1}\cdots a_n^{w_n}$ for weights $w_i \ge 0$, $\sum w_i = 1$.
- Cauchy–Schwarz: $\left(\sum a_ib_i\right)^2 \le \sum a_i^2 \sum b_i^2$. Engel (Titu) form: $\sum \dfrac{x_i^2}{y_i} \ge \dfrac{\left(\sum x_i\right)^2}{\sum y_i}$ for $y_i > 0$.
- Hölder: $\left(\sum a_i\right)\left(\sum b_i\right)\left(\sum c_i\right) \ge \left(\sum \sqrt[3]{a_ib_ic_i}\right)^3$ for positive terms.
- Rearrangement: $\sum a_ib_i$ is largest when both are sorted the same way, smallest when opposite. Chebyshev: same order $\Rightarrow n\sum a_ib_i \ge \sum a_i \sum b_i$.
- Schur ($x, y, z \ge 0$, $t > 0$): $\sum x^t(x - y)(x - z) \ge 0$. For $t = 1$: $p^3 - 4pq + 9r \ge 0$.
- Jensen: $f$ convex $\Rightarrow f\left(\sum w_ix_i\right) \le \sum w_if(x_i)$ (reverse for concave).
- Bernoulli: $(1 + x)^r \ge 1 + rx$ for $x \ge -1$, $r \ge 1$.
- Muirhead: for symmetric sums of $x^ay^bz^c$, a majorising exponent gives the larger sum, e.g. $\sum_{\text{sym}} x^3 \ge \sum_{\text{sym}} x^2y \ge \sum_{\text{sym}} xyz$.

> [!TIP] Tips & tricks
> - Good to know: $a^2 + b^2 + c^2 \ge ab + bc + ca$; $p^2 \ge 3q$; $q^2 \ge 3pr$; Nesbitt $\sum \frac{a}{b + c} \ge \frac{3}{2}$.
> - Pick the tool from the equality case: AM–GM needs all terms equal at equality.
> - Muirhead must be shown as AM–GM steps in a written proof.

### A4 Inequality strategy `Wk 61, 66–76`

- **Homogenise** with the constraint (if $a + b + c = 1$, replace 1 by $a + b + c$). **Normalise** a homogeneous one: set $a + b + c = 3$ or $abc = 1$.
- **SOS**: write the difference as $S_a(b - c)^2 + S_b(c - a)^2 + S_c(a - b)^2$ and show the $S$'s are (mostly) nonnegative.
- **Tangent line trick**: for $\sum f(a_i)$ with $\sum a_i$ fixed, prove $f(x) \ge f(m) + f'(m)(x - m)$ at the equality point $m$.
- **Substitutions**: $abc = 1 \Rightarrow a = \frac{x}{y},\ b = \frac{y}{z},\ c = \frac{z}{x}$. Triangle sides $\Rightarrow$ Ravi: $a = y + z,\ b = z + x,\ c = x + y$ with $x, y, z > 0$.
- **pqr / uvw**: with $p, q$ fixed, a symmetric expression linear in $r$ is extreme when two variables are equal or one is 0.

> [!TIP] Tips & tricks
> - Always test $a = b = c$ and the boundary ($c \to 0$, $a = b$) first: they tell you if it is true and how tight it is.
> - Smoothing: show moving two variables closer does not increase the left side.
> - Never square or divide without checking signs.

### A5 Functional equations `Wk 25, 30, 43, 57`

- Call the equation $P(x, y)$. Try $P(0, 0)$, $P(x, 0)$, $P(x, x)$, $P(x, -x)$, $P(y, x)$, and $y = f(x)$ or a value that makes a term cancel.
- **Injective**: $f(a) = f(b) \Rightarrow a = b$ (plug both into the equation). **Surjective**: an expression in $f$ covers every value. Find $f(0)$, $f(1)$, fixed points.
- Cauchy $f(x + y) = f(x) + f(y)$: $f(x) = cx$ on $\mathbb{Q}$; on $\mathbb{R}$ also if $f$ is monotone, continuous, or bounded on some interval.
- Its relatives (with the same regularity): $f(x + y) = f(x)f(y) \Rightarrow f = a^x$ or 0; $f(xy) = f(x) + f(y)$ on $\mathbb{R}^+ \Rightarrow c\ln x$; $f(xy) = f(x)f(y)$ on $\mathbb{R}^+$, $f > 0 \Rightarrow x^c$; Jensen $f\left(\frac{x + y}{2}\right) = \frac{f(x) + f(y)}{2} \Rightarrow cx + d$.
- On $\mathbb{N}$ or $\mathbb{Z}$: compute small values, guess, then prove by (strong) induction.

> [!TIP] Tips & tricks
> - Guess first: 0, constants, $x$, $-x$, $cx$, $x^2$, $1 - x$, $1/x$. Check every answer in the original equation.
> - Pointwise trap: $f(x)^2 = x^2$ gives $f(x) = \pm x$ for each $x$ separately. You must rule out mixing.
> - Show $f$ is odd or even early; it halves the work.

### A6 Sequences and recurrences `Wk 18, 52`

- $a_{n+1} = ca_n + d$ ($c \ne 1$): with $L = \frac{d}{1 - c}$, $a_n - L = c^n(a_0 - L)$.
- $a_{n+2} = pa_{n+1} + qa_n$: roots of $t^2 = pt + q$. Distinct roots: $a_n = Ar_1^n + Br_2^n$; double root $r$: $a_n = (A + Bn)r^n$.
- Fibonacci: $F_n = \dfrac{\varphi^n - \psi^n}{\sqrt{5}}$, $\varphi, \psi = \frac{1 \pm \sqrt{5}}{2}$; $F_{m+n} = F_mF_{n+1} + F_{m-1}F_n$; $\gcd(F_m, F_n) = F_{\gcd(m,n)}$; $F_{n+1}F_{n-1} - F_n^2 = (-1)^n$.
- A bounded monotone sequence converges. A recurrence mod $m$ takes finitely many states, so it is eventually periodic.

> [!TIP] Tips & tricks
> - Non-linear recurrences: look for an invariant, e.g. $a_{n+1}a_{n-1} - a_n^2$ constant, or a substitution like $a_n = b_n + \frac{1}{b_n}$ or $a_n = 2\cos\theta_n$.
> - Compute 8 to 10 terms and compare with sequences you know: powers, Fibonacci, Catalan, factorials.

### A7 Generating functions `Wk 64`

- $\dfrac{1}{1 - x} = \sum_{n \ge 0} x^n$, $\dfrac{1}{(1 - x)^k} = \sum_{n \ge 0}\dbinom{n + k - 1}{k - 1}x^n$, $(1 + x)^n = \sum\dbinom{n}{k}x^k$.
- Multiplying series convolves coefficients: the coefficient of $x^n$ in $A(x)B(x)$ is $\sum_k a_kb_{n-k}$.
- Distinct parts $\prod(1 + x^k)$ equals odd parts $\prod \frac{1}{1 - x^{2k-1}}$: as many partitions into distinct parts as into odd parts.

> [!TIP] Tips & tricks
> - Counting subsets by sum mod $m$: put $x$ = each $m$-th root of unity and average.
> - A linear recurrence always has a rational generating function.

\newpage

## Number theory

### N1 Divisibility, primes, gcd `Wk 5`

- Euclid: $\gcd(a, b) = \gcd(b, a - kb)$. Bézout: $ax + by = \gcd(a, b)$ has integer solutions; $ax + by = 1$ solvable iff $\gcd(a, b) = 1$.
- $\gcd(a, b) \cdot \mathrm{lcm}(a, b) = ab$. If $a \mid bc$ and $\gcd(a, b) = 1$ then $a \mid c$. If $p$ is prime and $p \mid ab$ then $p \mid a$ or $p \mid b$.
- $n = \prod p_i^{e_i}$: number of divisors $\tau(n) = \prod(e_i + 1)$; sum of divisors $\sigma(n) = \prod \dfrac{p_i^{e_i+1} - 1}{p_i - 1}$. $\tau(n)$ is odd iff $n$ is a square.
- $\gcd(a^m - 1, a^n - 1) = a^{\gcd(m,n)} - 1$. $\gcd(n, n + 1) = 1$. Any $k$ consecutive integers contain a multiple of $k$, and their product is divisible by $k!$.
- Infinitely many primes; infinitely many $\equiv 3 \pmod{4}$ and $\equiv 1 \pmod{4}$.

> [!TIP] Tips & tricks
> - Let $d = \gcd(a, b)$, write $a = dx$, $b = dy$ with $\gcd(x, y) = 1$.
> - To show $\gcd(A, B) = 1$: take a prime $p$ dividing both and reach a contradiction.
> - $a \mid b$ and $b \ne 0$ gives $|a| \le |b|$: the main bounding tool.

### N2 Congruences `Wk 9, 14, 50`

- Fermat: $a^p \equiv a \pmod{p}$; $a^{p-1} \equiv 1$ if $p \nmid a$. Euler: $a^{\varphi(n)} \equiv 1 \pmod{n}$ if $\gcd(a, n) = 1$.
- $\varphi(n) = n\prod_{p \mid n}\left(1 - \frac{1}{p}\right)$, multiplicative; $\sum_{d \mid n}\varphi(d) = n$.
- Wilson: $(p - 1)! \equiv -1 \pmod{p}$ iff $p$ is prime.
- $a$ has an inverse mod $n$ iff $\gcd(a, n) = 1$. $ax \equiv b \pmod{n}$ is solvable iff $\gcd(a, n) \mid b$.
- CRT: for pairwise coprime $n_i$, $x \equiv a_i \pmod{n_i}$ has exactly one solution mod $\prod n_i$.

| Powers | mod 3 | mod 4 | mod 8 | mod 9 | mod 16 |
|:---:|:---:|:---:|:---:|:---:|:---:|
| $x^2$ | 0, 1 | 0, 1 | 0, 1, 4 | 0, 1, 4, 7 | 0, 1, 4, 9 |
| $x^3$ | | | | 0, 1, 8 | |
| $x^4$ | | | | | 0, 1 |

> [!TIP] Tips & tricks
> - Pick the modulus from the exponents: squares mod 4 or 8, cubes mod 7 or 9, fourth powers mod 16 or 5, $k$-th powers mod a prime $p$ with $k \mid p - 1$.
> - Last digits: work mod 10, 100 or 1000 with CRT (mod 8 and mod 125).

### N3 Orders, primitive roots, residues `Wk 28, 32`

- $\mathrm{ord}_n(a)$ = least $d > 0$ with $a^d \equiv 1 \pmod{n}$. Then $a^k \equiv 1 \iff \mathrm{ord}_n(a) \mid k$; so $\mathrm{ord}_n(a) \mid \varphi(n)$.
- Primitive roots (order $\varphi(n)$) exist exactly for $n = 1, 2, 4, p^k, 2p^k$ ($p$ odd prime).
- If prime $q \mid a^p - 1$ ($p$ prime) then $q \mid a - 1$ or $q \equiv 1 \pmod{p}$.
- Prime $q \mid x^2 + 1 \Rightarrow q = 2$ or $q \equiv 1 \pmod{4}$. If $q \equiv 3 \pmod{4}$ and $q \mid x^2 + y^2$, then $q \mid x$ and $q \mid y$.
- Legendre symbol: $\left(\frac{a}{p}\right) \equiv a^{(p-1)/2} \pmod{p}$ (Euler). Exactly $\frac{p - 1}{2}$ nonzero squares mod $p$.
- $\left(\frac{-1}{p}\right) = (-1)^{\frac{p-1}{2}}$, $\left(\frac{2}{p}\right) = (-1)^{\frac{p^2-1}{8}}$, reciprocity $\left(\frac{p}{q}\right)\left(\frac{q}{p}\right) = (-1)^{\frac{p-1}{2}\cdot\frac{q-1}{2}}$.

> [!TIP] Tips & tricks
> - $n \mid 2^n - 1$ type problems: take the **smallest** prime $p \mid n$; its order divides $\gcd(n, p - 1) = 1$.
> - 2 is a square mod $p$ iff $p \equiv \pm 1 \pmod{8}$.

### N4 Valuations and LTE `Wk 37`

- $v_p(ab) = v_p(a) + v_p(b)$; $v_p(a + b) \ge \min(v_p(a), v_p(b))$, with equality when the two differ.
- Legendre: $v_p(n!) = \sum_{k \ge 1}\left\lfloor \frac{n}{p^k} \right\rfloor = \dfrac{n - s_p(n)}{p - 1}$ ($s_p$ = base-$p$ digit sum).
- Kummer: $v_p\binom{m + n}{m}$ = number of carries when adding $m$ and $n$ in base $p$.
- LTE, $p$ odd, $p \mid a - b$, $p \nmid ab$: $v_p(a^n - b^n) = v_p(a - b) + v_p(n)$. For odd $n$ and $p \mid a + b$: $v_p(a^n + b^n) = v_p(a + b) + v_p(n)$.
- LTE, $p = 2$, $a, b$ odd: $n$ odd $\Rightarrow v_2(a^n - b^n) = v_2(a - b)$; $n$ even $\Rightarrow v_2(a^n - b^n) = v_2(a - b) + v_2(a + b) + v_2(n) - 1$.

> [!TIP] Tips & tricks
> - Equations like $a^n - b^n = p^k$ or $x^2 + 1 = 2^y$: compare $v_p$ of both sides.
> - $v_p$ of a sum is only guaranteed when the valuations differ: check that first.
> - Quote LTE by name, but check the hypotheses $p \mid a - b$ and $p \nmid ab$ in writing.

### N5 Diophantine equations `Wk 20, 41, 85`

- Pythagorean triples, primitive: $(m^2 - n^2,\ 2mn,\ m^2 + n^2)$, $m > n > 0$, $\gcd(m, n) = 1$, opposite parity.
- Pell $x^2 - dy^2 = 1$ ($d$ not a square): all positive solutions are $x + y\sqrt{d} = (x_1 + y_1\sqrt{d})^k$ from the smallest one.
- Sum of two squares: $n$ is one iff every prime $\equiv 3 \pmod{4}$ appears to an even power. Three squares: iff $n \ne 4^a(8b + 7)$. Every $n \ge 0$ is a sum of four squares.
- No positive solutions to $x^4 + y^4 = z^2$ (infinite descent), hence none to $x^4 + y^4 = z^4$.
- **Vieta jumping**: treat the equation as a quadratic in $a$; the other root $a'$ (from the sum or product of roots) is again an integer solution, usually smaller. Descend to a base case.

> [!TIP] Tips & tricks
> - Order of attack: small cases, mod 2/3/4/8/9, factorise, bound (sizes between consecutive squares or cubes), then descent.
> - $n^2 < m < (n + 1)^2$ means $m$ is not a square: squeeze $x^2 + ax + b$ between two squares.
> - Exponential equations: fix a modulus where the powers cycle (e.g. $2^k$ mod 7 cycles with period 3).

### N6 Floors and digits `Wk 46, 89`

- $x - 1 < \lfloor x \rfloor \le x$; $\lfloor x + n \rfloor = \lfloor x \rfloor + n$ for $n \in \mathbb{Z}$; $\lfloor x \rfloor + \lfloor y \rfloor \le \lfloor x + y \rfloor \le \lfloor x \rfloor + \lfloor y \rfloor + 1$.
- Hermite: $\lfloor x \rfloor + \left\lfloor x + \frac{1}{n} \right\rfloor + \cdots + \left\lfloor x + \frac{n - 1}{n} \right\rfloor = \lfloor nx \rfloor$. Also $\left\lfloor \frac{\lfloor x \rfloor}{n} \right\rfloor = \left\lfloor \frac{x}{n} \right\rfloor$.
- Multiples of $d$ in $1, \ldots, n$: $\lfloor n/d \rfloor$. $\sum_{k=1}^n \lfloor n/k \rfloor = \sum_{k=1}^n \tau(k)$.
- Digit sum $s(n) \equiv n \pmod{9}$; alternating digit sum $\equiv n \pmod{11}$.

> [!TIP] Tips & tricks
> - Write $x = n + f$ with $n = \lfloor x \rfloor$, $0 \le f < 1$, then bound $f$.
> - Sums of floors: count lattice points under a line, or pair $k$ with $n - k$.

### N7 Polynomials and sequences mod $p$ `Wk 55, 59, 90`

- Over $\mathbb{Z}_p$, a nonzero polynomial of degree $n$ has at most $n$ roots; $x^p - x \equiv \prod_{a=0}^{p-1}(x - a)$.
- $(a + b)^p \equiv a^p + b^p \pmod{p}$; $\binom{p}{k} \equiv 0$ for $0 < k < p$.
- $\sum_{x=0}^{p-1} x^k \equiv 0 \pmod{p}$ unless $(p - 1) \mid k$ and $k > 0$, when it is $\equiv -1$.
- Lucas: $\binom{m}{n} \equiv \prod\binom{m_i}{n_i} \pmod{p}$, digits in base $p$.
- Every non-constant integer polynomial has infinitely many prime divisors (primes dividing some $P(n)$).

> [!TIP] Tips & tricks
> - $P(n)$ prime for all $n$ is impossible: $P(a) \mid P(a + kP(a))$.
> - $p \mid 2^p - 2$ for every prime: a free check on long calculations.

\newpage

## Combinatorics

### C1 Counting and binomials `Wk 6, 15`

- Arrangements of $n$ objects with $a, b, \ldots$ alike: $\dfrac{n!}{a!\,b!\cdots}$. Ordered choices: $\dfrac{n!}{(n - k)!}$; unordered: $\dbinom{n}{k}$.
- Stars and bars: $x_1 + \cdots + x_k = n$ has $\dbinom{n + k - 1}{k - 1}$ solutions in integers $\ge 0$, and $\dbinom{n - 1}{k - 1}$ in integers $\ge 1$.
- Pascal $\binom{n}{k} = \binom{n-1}{k-1} + \binom{n-1}{k}$; $\sum_k\binom{n}{k} = 2^n$; $\sum_k k\binom{n}{k} = n2^{n-1}$; $\sum_k(-1)^k\binom{n}{k} = 0$ ($n \ge 1$).
- Vandermonde $\sum_i\binom{m}{i}\binom{n}{k-i} = \binom{m+n}{k}$; so $\sum_k\binom{n}{k}^2 = \binom{2n}{n}$. Hockey stick $\sum_{i=r}^n\binom{i}{r} = \binom{n+1}{r+1}$.
- Lattice paths from $(0, 0)$ to $(a, b)$ with unit steps right or up: $\binom{a+b}{a}$. Catalan $C_n = \frac{1}{n+1}\binom{2n}{n}$: paths that never go above the diagonal, bracketings, triangulations of an $(n + 2)$-gon; $1, 1, 2, 5, 14, 42$.
- Derangements $D_n = n!\sum_{k=0}^n\frac{(-1)^k}{k!}$, $D_n = (n - 1)(D_{n-1} + D_{n-2})$; $1, 2, 9, 44$ for $n = 2..5$. Surjections from $n$ onto $k$: $\sum_{j=0}^k(-1)^j\binom{k}{j}(k - j)^n$.

> [!TIP] Tips & tricks
> - Prove an identity by counting one set two ways (committee with a chair, paths through a point).
> - Check a formula on $n = 1, 2, 3$ before you use it.
> - Circular arrangements of $n$ distinct objects: $(n - 1)!$; divide by 2 more if flips count as the same.

### C2 Pigeonhole and extremal principle `Wk 11, 29`

- $N$ objects in $k$ boxes: some box holds at least $\lceil N/k \rceil$.
- Among any $n + 1$ numbers from $\{1, \ldots, 2n\}$, two are coprime (neighbours) and one divides another (same odd part).
- Any $n$ integers contain a nonempty subset with sum divisible by $n$ (prefix sums).
- Erdős–Szekeres: a sequence of $mn + 1$ distinct reals has an increasing subsequence of length $m + 1$ or a decreasing one of length $n + 1$.
- Extremal: a finite set has a largest and smallest element; consider the longest path, the closest pair, the minimal counterexample.

> [!TIP] Tips & tricks
> - The art is choosing the boxes: residues, pairs $\{k, 2n + 1 - k\}$, sub-squares, colour classes.
> - "Prove some two are close": split the range into equal intervals.

### C3 Invariants and monovariants `Wk 19`

- **Invariant**: a quantity no move changes (parity, sum or product mod $m$, a weighted sum, a colour count). Different values at start and target $\Rightarrow$ impossible.
- **Monovariant**: a quantity that strictly decreases each move and is a nonnegative integer $\Rightarrow$ the process stops.
- Weights like $2^{-d}$ or $\varphi^{-d}$ ($d$ = distance to a target) handle chip-moving and peg problems.

> [!TIP] Tips & tricks
> - Play the process by hand and write down what does not change.
> - Termination plus "at the end no move is possible" often gives the final state for free.

### C4 Inclusion–exclusion and recursion `Wk 23`

- $|A \cup B \cup C| = |A| + |B| + |C| - |A \cap B| - |B \cap C| - |C \cap A| + |A \cap B \cap C|$. In general: add singles, subtract pairs, add triples, …
- Recursion: classify by the first or last step. Tilings of a $2 \times n$ strip by dominoes: $t_n = t_{n-1} + t_{n-2}$ (Fibonacci).
- Binary strings of length $n$ with no two adjacent 1s: $F_{n+2}$.

> [!TIP] Tips & tricks
> - Count the complement when "at least one" appears.
> - Set up a recurrence with several states (ending in 0 / ending in 1) when one sequence will not do.

### C5 Double counting and bijections `Wk 47`

- Count pairs (element, set containing it) by elements and by sets: $\sum_x d(x) = \sum_S |S|$.
- Handshake: $\sum \deg v = 2E$, so the number of odd-degree vertices is even.
- Bijection: match the set you want with one you can count (paths, binary strings, subsets).

> [!TIP] Tips & tricks
> - Then apply Cauchy–Schwarz or convexity to $\sum d(x)^2$ or $\sum\binom{d(x)}{2}$: the standard way to bound a family of sets.
> - Count triples (point, point, set) when pairs of sets meet in few points.

### C6 Graph theory `Wk 38, 60`

- A tree on $n$ vertices is connected with $n - 1$ edges and no cycles (any two of these imply the third).
- Euler: a connected graph has a closed walk using every edge once iff every degree is even.
- Bipartite iff no odd cycle. Hall: a bipartite graph has a matching saturating side $A$ iff $|N(S)| \ge |S|$ for all $S \subseteq A$.
- Planar connected: $V - E + F = 2$; simple planar with $V \ge 3$: $E \le 3V - 6$.
- Mantel: a triangle-free graph on $n$ vertices has at most $\lfloor n^2/4 \rfloor$ edges. Ramsey: $R(3, 3) = 6$; $R(s, t) \le R(s - 1, t) + R(s, t - 1)$.
- Dirac: $n \ge 3$ and every degree $\ge n/2 \Rightarrow$ a Hamiltonian cycle.

> [!TIP] Tips & tricks
> - Translate first: people and acquaintances, cities and roads, a tournament as a directed complete graph.
> - Take a longest path or a vertex of maximum degree (extremal principle).

### C7 Colouring, tiling and games `Wk 33, 42`

- Chessboard colouring: each domino covers one black and one white square. Colour by $(i + j) \bmod k$ or $i \bmod k$ for $1 \times k$ tiles.
- Games: a position is losing (P) if every move goes to a winning (N) position, and winning if some move goes to P. Work backwards from the end.
- Nim: the first player wins iff the XOR of the heap sizes is nonzero.
- Strategy stealing: if an extra move never hurts, the second player cannot have a winning strategy.

> [!TIP] Tips & tricks
> - Symmetry or pairing strategy: copy the opponent's move through the centre.
> - Compute the P-positions for small sizes and spot the pattern (often a residue class).

### C8 Combinatorial geometry, processes, constructions `Wk 51, 56, 83`

- Pick: a lattice polygon has area $I + \frac{B}{2} - 1$ ($I$ inside, $B$ on the boundary).
- Convex hull, smallest enclosing circle, a sweeping line: the standard extremal objects.
- Greedy algorithm: prove it works with an exchange argument, or show it fails with a small example.
- Lower bound plus construction: give an explicit example for the answer, and prove nothing smaller works.

> [!TIP] Tips & tricks
> - Constructions: try the most symmetric one, then small $n$ by hand, then induction on $n$.
> - Points in general position: take the pair at minimum distance, or the line with the fewest points on one side.

### C9 Expectation and the probabilistic method `Wk 63`

- Linearity: $E[X_1 + \cdots + X_n] = E[X_1] + \cdots + E[X_n]$, even for dependent $X_i$. Indicators: $E[\mathbf{1}_A] = P(A)$.
- Some outcome has $X \ge E[X]$, and some has $X \le E[X]$.
- Union bound: $P(A_1 \cup \cdots \cup A_n) \le \sum P(A_i)$; if it is $< 1$, an outcome avoiding all $A_i$ exists.

> [!TIP] Tips & tricks
> - Example: a random 2-colouring of $K_n$ has $\binom{n}{3} \cdot \frac{1}{4}$ monochromatic triangles on average.
> - Write it up as a counting argument (average over all choices) if you prefer no probability.

\newpage

## Geometry

### G0 Notation

- Triangle $ABC$: sides $a = BC$, $b = CA$, $c = AB$; $s = \frac{a + b + c}{2}$; area $\Delta$; circumcentre $O$, radius $R$; incentre $I$, inradius $r$; excentre $I_A$, exradius $r_a$; centroid $G$; orthocentre $H$.

### G1 Angles and circles `Wk 7, 12`

- Inscribed angle = half the central angle on the same arc; angles in the same segment are equal; an angle in a semicircle is $90^\circ$.
- $ABCD$ is cyclic iff $\angle A + \angle C = 180^\circ$, iff $\angle ACB = \angle ADB$ ($C, D$ on the same side of $AB$).
- Tangent–chord: the angle between a tangent and a chord equals the inscribed angle on the other side. Tangent lengths from a point are equal.
- Incentre–excentre lemma: the midpoint $M$ of arc $BC$ (not containing $A$) has $MB = MC = MI = MI_A$.
- $\angle BIC = 90^\circ + \frac{A}{2}$, $\angle BHC = 180^\circ - A$, $\angle BOC = 2A$ (acute triangle).

> [!TIP] Tips & tricks
> - Mark every equal angle on the diagram; then hunt for cyclic quadrilaterals.
> - Configuration issues: say which side of a line a point lies on, or use directed angles mod $180^\circ$.

### G2 Power of a point and radical axis `Wk 17, 27`

- Power of $P$: $\mathrm{pow}(P) = OP^2 - r^2 = PA \cdot PB$ (signed) for any line through $P$ meeting the circle at $A, B$; $= PT^2$ for a tangent $PT$.
- Converse: if lines $AB$ and $CD$ meet at $P$ and $PA \cdot PB = PC \cdot PD$ (signed), then $A, B, C, D$ are concyclic.
- Radical axis of two circles: the points of equal power, a line perpendicular to the line of centres. Three circles' radical axes are concurrent (or parallel).
- Ptolemy: $ABCD$ cyclic $\iff AC \cdot BD = AB \cdot CD + AD \cdot BC$; in any quadrilateral $AC \cdot BD \le AB \cdot CD + AD \cdot BC$.

> [!TIP] Tips & tricks
> - To show a point lies on a radical axis, show equal powers. To show four points concyclic, show equal products.

### G3 Triangle lengths and areas `Wk 22, 31, 40`

- $\Delta = \frac{1}{2}ab\sin C = rs = \dfrac{abc}{4R} = \sqrt{s(s - a)(s - b)(s - c)} = r_a(s - a)$.
- Sine rule $\dfrac{a}{\sin A} = 2R$; cosine rule $a^2 = b^2 + c^2 - 2bc\cos A$.
- Tangent lengths: from $A$ to the incircle $s - a$; to the $A$-excircle $s$. The incircle and $A$-excircle touch $BC$ at points symmetric about its midpoint.
- Angle bisector: $\dfrac{BD}{DC} = \dfrac{AB}{AC}$. Median: $m_a^2 = \dfrac{2b^2 + 2c^2 - a^2}{4}$.
- Stewart: cevian $AD = d$, $BD = m$, $DC = n$: $b^2m + c^2n = a(d^2 + mn)$.
- Euler: $OI^2 = R^2 - 2Rr$, so $R \ge 2r$. $r = 4R\sin\frac{A}{2}\sin\frac{B}{2}\sin\frac{C}{2}$; $\cos A + \cos B + \cos C = 1 + \frac{r}{R}$.
- $AH = 2R\cos A$; reflections of $H$ in the sides and in the side midpoints lie on the circumcircle.

> [!TIP] Tips & tricks
> - Triangle inequality problems: use Ravi $a = y + z$ and $s - a = x$.

### G4 Concurrence and collinearity `Wk 22, 36`

- Ceva: cevians $AD, BE, CF$ are concurrent iff $\dfrac{BD}{DC} \cdot \dfrac{CE}{EA} \cdot \dfrac{AF}{FB} = 1$. Trig Ceva: $\dfrac{\sin\angle BAD}{\sin\angle DAC} \cdot \dfrac{\sin\angle CBE}{\sin\angle EBA} \cdot \dfrac{\sin\angle ACF}{\sin\angle FCB} = 1$.
- Menelaus: $D, E, F$ on lines $BC, CA, AB$ are collinear iff the same product (signed lengths) equals $-1$.
- Euler line: $O, G, H$ collinear with $\overrightarrow{OH} = \overrightarrow{OA} + \overrightarrow{OB} + \overrightarrow{OC}$ and $OG : GH = 1 : 2$.
- Nine-point circle: through the side midpoints, the feet of the altitudes and the midpoints of $AH, BH, CH$; centre the midpoint of $OH$, radius $\frac{R}{2}$.
- Pascal: for six points on a conic, the three intersections of opposite sides of hexagon $ABCDEF$ are collinear. Desargues: two triangles perspective from a point are perspective from a line.

> [!TIP] Tips & tricks
> - Concurrence: show the lines are altitudes, bisectors or radical axes of something, or use Ceva.
> - Collinearity: Menelaus, a homothety, or Pascal (degenerate hexagons $AABBCC$ use tangents).

### G5 Transformations `Wk 36, 49, 58`

- Homothety centre $X$, ratio $k$: maps lines to parallel lines and circles to circles. Two circles have an external and an internal centre of homothety (where common tangents meet).
- Spiral similarity: if $AB$ and $CD$ meet at $X$, the centre taking $AB$ to $CD$ is the second intersection of circles $XAC$ and $XBD$.
- Miquel: for points on the sides of a triangle, the three circles through a vertex and its two neighbouring points share a common point.
- Inversion centre $O$, radius $k$: $OP \cdot OP' = k^2$. Lines through $O$ stay; other lines $\leftrightarrow$ circles through $O$; circles not through $O \to$ circles. Angles are preserved; $P'Q' = \dfrac{k^2\,PQ}{OP \cdot OQ}$.

> [!TIP] Tips & tricks
> - Tangent circles and many circles through one point: invert about that point.
> - Incircle tangent to a circle: look for the homothety centre on a line through the tangency point.

### G6 Projective tools `Wk 62`

- Cross ratio $(A, B; C, D) = \dfrac{CA}{CB} \Big/ \dfrac{DA}{DB}$ (signed), preserved by projection through a point and by inversion on a circle.
- Harmonic: $(A, B; C, D) = -1$. For concurrent cevians $AD, BE, CF$, if $EF$ meets $BC$ at $X$, then $(B, C; D, X) = -1$.
- Pole and polar: the polar of an outside point $P$ is the chord of contact of its tangents. La Hire: $P$ is on the polar of $Q$ iff $Q$ is on the polar of $P$.
- Brocard: for cyclic $ABCD$ with $AB \cap CD = P$, $AD \cap BC = Q$, $AC \cap BD = R$, the centre $O$ is the orthocentre of $PQR$.

> [!TIP] Tips & tricks
> - A harmonic bundle plus a right angle gives an angle bisector.

### G7 Coordinates: complex and barycentric `Wk 45, 54, 84`

- Complex, circumcircle the unit circle: $\bar{a} = \frac{1}{a}$; $h = a + b + c$; $g = \frac{a + b + c}{3}$.
- $a, b, c$ collinear iff $\frac{a - b}{a - c}$ is real; $AB \perp CD$ iff $\frac{a - b}{c - d}$ is purely imaginary; $a, b, c, d$ concyclic iff $\frac{(a - c)(b - d)}{(a - d)(b - c)}$ is real.
- On the unit circle: foot from $p$ to chord $ab$ is $\frac{1}{2}(a + b + p - ab\bar{p})$; chords $ab$ and $cd$ meet at $\dfrac{ab(c + d) - cd(a + b)}{ab - cd}$.
- Barycentric: $A = (1 : 0 : 0)$; $G = (1 : 1 : 1)$, $I = (a : b : c)$, $I_A = (-a : b : c)$, $O = (\sin 2A : \sin 2B : \sin 2C)$, $H = (\tan A : \tan B : \tan C)$. Circumcircle: $a^2yz + b^2zx + c^2xy = 0$.
- Three points (normalised) are collinear iff the determinant of their coordinates is 0; that determinant is the signed area ratio $[PQR]/[ABC]$.

> [!TIP] Tips & tricks
> - Bash when the problem has one triangle and many derived points; avoid it with several unrelated circles.
> - Incentre in complex: put $a = x^2$, $b = y^2$, $c = z^2$; then $i = -(xy + yz + zx)$ with the right sign choices.

### G8 Trigonometry in the triangle `Wk 40`

- $A + B + C = \pi \Rightarrow \tan A + \tan B + \tan C = \tan A\tan B\tan C$; $\cos^2 A + \cos^2 B + \cos^2 C + 2\cos A\cos B\cos C = 1$.
- $\sin A + \sin B + \sin C = 4\cos\frac{A}{2}\cos\frac{B}{2}\cos\frac{C}{2} \le \frac{3\sqrt{3}}{2}$ (Jensen, $\sin$ concave on $[0, \pi]$); $\cos A + \cos B + \cos C \le \frac{3}{2}$.
- Product to sum: $2\sin x\cos y = \sin(x + y) + \sin(x - y)$; $2\cos x\cos y = \cos(x + y) + \cos(x - y)$; $2\sin x\sin y = \cos(x - y) - \cos(x + y)$.

> [!TIP] Tips & tricks
> - Turn lengths into sines with $a = 2R\sin A$, then the problem becomes a trig identity.
> - Ratio lemma: $\dfrac{BD}{DC} = \dfrac{AB\sin\angle BAD}{AC\sin\angle DAC}$ for $D$ on $BC$.

---

*Made for the IMO Training Plan and its Stage 1 to 3 lesson guides. Every identity and formula was checked numerically.*
