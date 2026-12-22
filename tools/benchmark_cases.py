"""The LaTeX the benchmark (benchmark.py) tries, the same each run so the score can be
compared. Change a list and the score changes with it: say so when comparing.

FORMULAS     one formula a line, drawn on a line of its own and in a sentence
             ("D: " first: on a line of its own only, as in LaTeX)
SAME         two ways LaTeX writes the same thing: they should look the same
DIFFERENT    two things LaTeX draws differently: they should not look the same
WORDS        LaTeX in a note's words: no command should be left showing
ENVIRONMENTS the same, for environments, written as in a .tex file (\\begin on its own line)
"""

FORMULAS = [line for line in r"""
\frac{a}{b} + \sqrt[3]{x}
\sum_{k=1}^{n} k^2 = \frac{n(n+1)(2n+1)}{6}
\int_0^1 \!\! f(x)\,dx
\iint_D f \, dA
\iiint_V f\,dV
\oint_C \vec F \cdot d\vec r
\lim_{x \to 0^+} \frac{\sin x}{x}
\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}
\begin{bmatrix} a & b \\ c & d \end{bmatrix}
\begin{vmatrix} a & b \\ c & d \end{vmatrix}
\begin{Vmatrix} a & b \\ c & d \end{Vmatrix}
\begin{matrix} a & b \\ c & d \end{matrix}
\begin{smallmatrix} a & b \\ c & d \end{smallmatrix}
\left(\begin{array}{cc|c} 1 & 2 & 3 \\ 4 & 5 & 6 \end{array}\right)
\begin{cases} x+y=1 \\ x-y=2 \end{cases}
f(x)=\begin{cases} x & \text{if } x>0 \\ 0 & \text{otherwise} \end{cases}
\begin{dcases} x & x>0 \end{dcases}
\begin{aligned} a &= b \\ c &= d \end{aligned}
\begin{gathered} a = b \\ c = d \end{gathered}
\begin{split} a &= b \\ &= c \end{split}
\substack{i<n \\ j<m}
\sum_{\substack{i<n \\ j<m}} a_{ij}
\xrightarrow{\text{heat}}
\xleftarrow[a]{b}
\overset{?}{=}
\underset{x}{\arg\min}
\operatorname{rank}(A)
\operatorname*{argmax}_x f
\mathbb{R}^n \mathcal{L} \mathfrak{g} \mathscr{F}
\boxed{x=2}
\overline{AB} \parallel \overline{CD}
\widehat{ABC}
\overrightarrow{AB}
\overleftrightarrow{AB}
\vec{u} \cdot \vec{v}
\dddot{x}
\mathring{A}
\angle ABC = 90^\circ
\triangle ABC \sim \triangle DEF
\cong \perp \nparallel
\nmid \mid
x \in \mathbb{N} \setminus \{0\}
\emptyset \varnothing
\forall \exists \nexists
\therefore \because
\leqslant \geqslant
\lfloor x \rfloor \lceil x \rceil
\langle u, v \rangle
\| v \|
\left\| v \right\|
\left. \frac{df}{dx} \right|_{x=0}
\left\{ x \mid x>0 \right\}
\middle|
\left( a \middle| b \right)
\dfrac{1}{1+\dfrac{1}{x}}
\cfrac{1}{1+\cfrac{1}{x}}
D: \tag{1} a=b
\text{Khmer អក្សរ} x
\hbar \ell \Re \Im \aleph
\varepsilon \vartheta \varphi \varrho
\mathrm{d}x
\mathbf{F} = m\mathbf{a}
\pmb{x}
\displaystyle\sum_{i} x_i
\scriptstyle x
\color{red}{x}
\textcolor{red}{x}
\colorbox{yellow}{x}
\hspace{1cm} x
\ce{H2O}
\ce{2H2 + O2 -> 2H2O}
\pu{9.8 m/s^2}
\SI{9.8}{m/s^2}
\qty{3}{\kilo\gram}
\num{1.2e3}
\dots \cdots \ldots \vdots \ddots
\binom{n}{k}
{n \choose k}
a \over b
\sqrt{\frac{a}{b}}
x^{2^{3^{4}}}
{}^{14}_{6}\mathrm{C}
\prescript{14}{6}{C}
\overbrace{a+b}^{n}
\underbrace{a+b}_{n}
\xcancel{x}
\bcancel{x}
\cancel{x}
\cancelto{0}{x}
\mathbf{\nabla} \times \vec{B}
\partial_t u = \Delta u
\frac{\partial^2 u}{\partial x^2}
\dv{f}{x}
\pdv{f}{x}
\abs{x}
\norm{x}
\eval{f}_0^1
\bra{\psi}\ket{\phi}
\braket{a|b}
\iff \implies \impliedby
\mapsto \to \gets \hookrightarrow
\rightleftharpoons
\leftrightarrows
\uparrow \downarrow
\circlearrowleft
\star \ast \dagger \ddagger
\oplus \otimes \odot
\bigcup_{i} A_i \bigcap_i A_i
\bigoplus_i V_i
\prod_{i=1}^{n} x_i
\coprod
\varinjlim
\det A \dim V \ker f \gcd(a,b) \deg p
\log_2 x \ln x \exp x
\sin^2 x + \cos^2 x = 1
\arcsin x \sinh x \cosh x \tanh x \cot x \sec x \csc x
\mathrm{arccot}\,x
x \equiv 1 \pmod{5}
\not\in \notin \neq
\approx \simeq \propto \sim
\ll \gg
\pm \mp \times \div
\infty
\%
D: \$
\#
\&
\{ \}
\_
\checkmark
\square \blacksquare
\Box
\degree
\textdegree
\text{°C}
30\,^\circ\mathrm{C}
\unit{\meter\per\second}
\begin{array}{r|l} a & b \\ \hline c & d \end{array}
\begin{array}{c} a \\ \hline b \end{array}
\begin{alignedat}{2} a &= b &\quad c &= d \end{alignedat}
\begin{CD} A @>f>> B \end{CD}
\begin{subarray}{l} a \\ b \end{subarray}
\overparen{AB}
\wideparen{AB}
\arc{AB}
\stackrel{\text{def}}{=}
\coloneqq
\vcentcolon=
\llbracket a, b \rrbracket
[\![ a ]\!]
\text{\textbf{bold} in text}
\textsf{sans} \texttt{mono}
\mathsf{A} \mathtt{B}
\mathbf{\alpha}
\boldsymbol{\alpha}
\vec{\boldsymbol{v}}
\underline{x}
\uline{x}
\sout{x}
\overline{\overline{x}}
\sqrt[n]{x^m}
\left\lbrace x \right\rbrace
\left\langle x \right\rangle
\left\lvert x \right\rvert
\Bigg( \bigg( \Big( \big( x \big) \Big) \bigg) \Bigg)
\int\limits_0^1
\sum\nolimits_i
\lim\limits_{n\to\infty}
\mathop{\mathrm{Res}}_{z=0}
\varlimsup_{n} a_n
\limsup_{n} a_n
\sup_x \inf_x \max \min
e^{i\pi} + 1 = 0
\mathrm{e}
\i \j \imath \jmath
\Large x
\tiny x
\ensuremath{x}
\textup{x}
\textnormal{x}
\mbox{x}
D: \label{eq:a} a=b
\eqref{eq:a}
\ref{fig:a}
\smash{x}
\rule{1cm}{0.4pt}
\raisebox{1pt}{x}
\sfrac{1}{2}
\nicefrac{1}{2}
\tfrac{1}{2}
\genfrac{(}{)}{0pt}{}{n}{k}
\frac{\mathrm{d}}{\mathrm{d}t}
\dot{x} \ddot{x}
\breve{a} \acute{a} \grave{a}
\widecheck{a}
\overleftarrow{AB}
\underleftarrow{AB}
\underrightarrow{AB}
\Longrightarrow \Longleftrightarrow \longmapsto
\nRightarrow \nleftrightarrow
\nleq \ngeq \nsubseteq
\subsetneq \supsetneq \subseteq \supseteq
\sqsubset \preceq \succeq
\vdash \models \top \bot
\neg \lnot
\wedge \vee \bigwedge \bigvee
\diamond \lozenge \heartsuit \spadesuit
\clubsuit \diamondsuit
\flat \sharp \natural
\mho \Finv \Game
\beth \gimel
\dotsc \dotsb \dotsm \dotsi \dotso
\colon
\vert \Vert
\backslash
\ast \circ \bullet \cdot
\prime f'' f'''
\lVert x \rVert
\left[ \frac{a}{b} \right]
\left\lfloor \frac{a}{b} \right\rfloor
\boxed{\begin{aligned} a&=b \end{aligned}}
\begin{matrix} 1 & \cdots & 1 \\ \vdots & \ddots & \vdots \end{matrix}
\left[\begin{matrix} 1 \\ 2 \end{matrix}\right]
\begin{bmatrix} \frac12 & \sqrt{2} \\ x^2 & \int_0^1 f \end{bmatrix}
\det\begin{pmatrix} a & b \\ c & d \end{pmatrix}
\begin{pmatrix} a \\ b \end{pmatrix} \cdot \begin{pmatrix} c \\ d \end{pmatrix}
T = 25\,\text{°C}
\text{at 20 °C, ± 5 µm}
\text{the \textbf{bold} word}
\text{an \emph{italic} word}
\text{if $x > 0$, 50\% off}
x² + y³ = ±µ
½ + ¼ = ¾
\left\lbrace \frac{1}{2} \right\rbrace
\text{ចម្ងាយ ៥ °C}
\SI{25}{\celsius} + \SI{5}{\micro\metre}
""".strip().splitlines()]

SAME = [
    (r"\left\lbrace \frac{a}{b} \right\rbrace", r"\left\{ \frac{a}{b} \right\}"),
    (r"\left\lvert \frac{a}{b} \right\rvert", r"\left| \frac{a}{b} \right|"),
    (r"\left\lVert \frac{a}{b} \right\rVert", r"\left\Vert \frac{a}{b} \right\Vert"),
    (r"{n \choose k}", r"\binom{n}{k}"),
    (r"a \over b", r"\frac{a}{b}"),
    (r"\dfrac{1}{2}", r"\frac{1}{2}"),
    (r"\le", r"\leq"),
    ("±", r"\pm"),
    ("x²", "x^{2}"),
    (r"\iff", r"\Longleftrightarrow"),
    (r"\implies", r"\Longrightarrow"),
    (r"\impliedby", r"\Longleftarrow"),
    (r"\sup_{x} f", r"\mathop{\mathrm{sup}}_{x} f"),
    (r"\inf_{x} f", r"\mathop{\mathrm{inf}}_{x} f"),
    (r"\bra{a}\ket{b}", r"\braket{a|b}"),
]

DIFFERENT = [
    (r"\xcancel{x}", r"\cancel{x}"),
    (r"\bcancel{x}", r"\cancel{x}"),
    (r"{\scriptstyle x}", "x"),
    (r"{\Large x}", "x"),
    (r"\mathbf{F}", "F"),
    (r"\boldsymbol{\alpha}", r"\alpha"),
    (r"\color{red}{x}", "x"),
    (r"\widecheck{abc}", r"\check{abc}"),
    (r"\liminf_{n} a_n", r"\lim\inf_{n} a_n"),
]

WORDS = [line for line in r"""
\section{Motion}
\subsection*{Speed}
\subsubsection{Detail}
\paragraph{Para} Words.
\chapter{One}
\part{First}
\title{T}\author{A}\date{D}\maketitle
\tableofcontents
\textbf{b} \textit{i} \emph{e} \underline{u} \texttt{t} \textsc{Small Caps} \textsf{sans}
{\bf old} {\it style} {\em em}
\textcolor{red}{red} \colorbox{yellow}{hi}
\hl{marked}
\small small \large large \Large Large \footnotesize foot
\url{https://example.com} \href{https://example.com}{link}
Line one\\ line two
a~b and A--B and wait---no, ``quoted'' and \ldots{} and \S 3 and \today
\noindent Text \hfill right
\vspace{1cm}
See Figure~\ref{fig:a}.
On page \pageref{fig:a}.
\cref{fig:a} and \autoref{fig:a}.
A note.\footnote{The note.}
\marginpar{Side}
\newcommand{\school}{Sisowath High} Welcome to \school.
\def\N{\mathbb{N}} $\N$
\appendix
\setlength{\parindent}{0pt}
\renewcommand{\arraystretch}{1.5}
\clearpage
\cite{knuth}
\% and \& and \# and \$ and \{ \}
\textbackslash{} and \textasciitilde
""".strip().splitlines()]

ENVIRONMENTS = {
    'itemize': r'''\begin{itemize}
\item one
\item two
\end{itemize}''',
    'enumerate': r'''\begin{enumerate}
\item one
\item two
\end{enumerate}''',
    'enumerate[label=(\\alph*)]': r'''\begin{enumerate}[label=(\alph*)]
\item one
\item two
\end{enumerate}''',
    'description': r'''\begin{description}
\item[Term] Meaning
\end{description}''',
    'center': r'''\begin{center}
Centred
\end{center}''',
    'flushright': r'''\begin{flushright}
Right
\end{flushright}''',
    'quote': r'''\begin{quote}
Quoted words.
\end{quote}''',
    'abstract': r'''\begin{abstract}
Short.
\end{abstract}''',
    'verbatim': r'''\begin{verbatim}
raw \text
\end{verbatim}''',
    'lstlisting': r'''\begin{lstlisting}[language=Python]
code()
\end{lstlisting}''',
    'minted': r'''\begin{minted}{python}
print(1)
\end{minted}''',
    'theorem': r'''\begin{theorem}[Pythagoras]
$a^2+b^2=c^2$
\end{theorem}''',
    'proof': r'''\begin{proof}
Done.
\end{proof}''',
    'newtheorem': r'''\newtheorem{exercise}{Exercise}

\begin{exercise}
Do it.
\end{exercise}''',
    'tabular': r'''\begin{tabular}{|l|c|}
\hline
a & b \\
\hline
\end{tabular}''',
    'tabular p{}': r'''\begin{tabular}{p{3cm}r}
long text & 2 \\
\end{tabular}''',
    'table + caption': r'''\begin{table}[h]
\centering
\begin{tabular}{cc}
a & b
\end{tabular}
\caption{Tab}
\end{table}''',
    'figure + caption': r'''\begin{figure}[h]
\centering
\includegraphics[width=0.5\textwidth]{a.png}
\caption{Fig}
\label{fig:a}
\end{figure}''',
    'rowcolor, cellcolor': r'''\begin{tabular}{cc}
\rowcolor{gray} a & b \\
\cellcolor{yellow} c & d
\end{tabular}''',
    'longtable': r'''\begin{longtable}{cc}
a & b \\
\end{longtable}''',
    'tabularx': r'''\begin{tabularx}{\textwidth}{XX}
a & b \\
\end{tabularx}''',
    'minipage': r'''\begin{minipage}{0.45\textwidth}
Left
\end{minipage}''',
    'multicols': r'''\begin{multicols}{2}
Two columns.
\end{multicols}''',
    'tikzpicture': r'''\begin{tikzpicture}
\draw (0,0) -- (1,1);
\end{tikzpicture}''',
    'titlepage': r'''\begin{titlepage}
Title page
\end{titlepage}''',
    'wrapfigure': r'''\begin{wrapfigure}{r}{0.3\textwidth}
\includegraphics{a.png}
\end{wrapfigure}''',
    'subfigure': r'''\begin{figure}
\begin{subfigure}{0.4\textwidth}
\includegraphics{a.png}
\caption{A}
\end{subfigure}
\end{figure}''',
    'questions (exam class)': r'''\begin{questions}
\question What?
\end{questions}''',
    'an environment of your own': r'''\begin{exam}
x
\end{exam}''',
}
