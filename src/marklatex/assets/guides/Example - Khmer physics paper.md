---
title: វិញ្ញាសាត្រៀមប្រឡង រូបវិទ្យា
header: **វិទ្យាល័យគំរូ** | | រូបវិទ្យា ថ្នាក់ទី១២
footer: រៀបរៀងដោយ៖ ក្រុមគ្រូរូបវិទ្យា | **{page}** | រយៈពេល ១២០ នាទី
page-digits: khmer
header-band: blue
footer-band: blue
formulas: left
font-size: 10
---

::: frame blue
| | |
|:---|:---|
| **ឈ្មោះបេក្ខជន៖** ........................................ | **វិញ្ញាសា៖** រូបវិទ្យា (ថ្នាក់វិទ្យាសាស្ត្រ) |
| **លេខបន្ទប់៖** .............. **លេខតុ៖** .............. | **រយៈពេល៖** ១២០ នាទី · **ពិន្ទុ៖** ១០០ |
:::

::: small
ថេរ៖ $e = 1.6\times10^{-19}\ \mathrm{C}$, $m_p = 1.67\times10^{-27}\ \mathrm{kg}$ ។
:::

I. (២៥ពិន្ទុ) គេមានសៀគ្វីដូចរូប។ ប្រភពមានកម្លាំងអគ្គិសនីចលករ $E = 12\ \mathrm{V}$ និងរេស៊ីស្តង់ក្នុង $r = 1\ \Omega$ ។ គេឲ្យ $R_1 = 3\ \Omega$ និង $R_2 = R_3 = 4\ \Omega$ ។

   ```plot
   width: 4.5
   wire: (0, 0) (0, 3) (5, 3)
   wire: (5, 3) (5, 4.2) (7, 4.2) (7, 3)
   wire: (5, 3) (5, 1.8) (7, 1.8) (7, 3)
   wire: (7, 3) (8, 3) (8, 0) (0, 0)
   cell: (0, 1) (0, 2), label "E, r" left
   resistor: (1.8, 3) (3.6, 3), label "R₁" above
   resistor: (5.5, 4.2) (6.5, 4.2), label "R₂" above
   resistor: (5.5, 1.8) (6.5, 1.8), label "R₃" below
   arrow: (5, 0) (3, 0), red, label "I" below
   ```

   ១. គណនារេស៊ីស្តង់សមមូលនៃសៀគ្វីខាងក្រៅ។
   ២. គណនាអាំងតង់ស៊ីតេចរន្ត $I$ ឆ្លងកាត់ប្រភព។
   ៣. គណនាតង់ស្យុងចុង $U$ នៃប្រភព និងអានុភាពដែលបំប្លែងជាកម្ដៅក្នុង $R_1$ ។
II. (២៥ពិន្ទុ) កុងដង់សាទ័រ $C = 100\ \mu\mathrm{F}$ ត្រូវបានសាកតាមរេស៊ីស្តង់ $R = 10\ \mathrm{k\Omega}$ ដោយប្រភព $E = 10\ \mathrm{V}$ ។ ក្រាបបង្ហាញតង់ស្យុង $u_C$ តាមពេល $t$ ។

   ```plot
   width: 5.2
   height: 2.8
   axes: x "t / s", y "$u_C$ / V", numbers, x from 0 to 5, y from 0 to 11
   line: (0, 10) (5, 10), dashed
   curve: y = 10 (1 - e^(-x)) for x from 0 to 5, blue, thick
   line: (1, 0) (1, 6.3), dotted
   line: (0, 6.3) (1, 6.3), dotted
   ```

   ១. គណនាថេរពេល $\tau = RC$ ។
   ២. ពីក្រាប រកតង់ស្យុង $u_C$ ពេល $t = \tau$ ។ តើវាស្មើប៉ុន្មានភាគរយនៃ $E$ ?
   ៣. គណនាថាមពលដែលស្តុកក្នុងកុងដង់សាទ័រ ពេលវាសាកពេញ។
III. (២៥ពិន្ទុ) ប្រូតុងមួយចូលក្នុងដែនម៉ាញេទិចឯកសណ្ឋាន $B = 0.1\ \mathrm{T}$ ដោយល្បឿន $v = 2\times10^{6}\ \mathrm{m/s}$ កែងនឹង $\vec{B}$ ។

   ```plot
   width: 2.8
   grid: (0, 0) to (6, 4), every 1, "•"
   circle: (3, 2) radius 1.4, blue, dashed
   point: (3, 0.6), big
   arrow: (3, 0.6) (1.6, 0.6), green, label "v" below
   arrow: (3, 0.6) (3, 1.6), red, label "F" right
   caption: "B ចេញពីក្រដាស"
   ```

   ១. បង្ហាញថាចលនារបស់ប្រូតុងជាចលនារង្វង់ស្មើ។
   ២. គណនាកាំ $r$ នៃគន្លង។
   ៣. គណនាខួប $T$ នៃចលនា។
IV. (២៥ពិន្ទុ) សៀគ្វី LC មាន $L = 0.1\ \mathrm{H}$ និង $C = 10\ \mu\mathrm{F}$ ។ កុងដង់សាទ័រត្រូវបានសាកដល់ $U_0 = 20\ \mathrm{V}$ មុនពេលបិទកុងតាក់។
   ១. គណនាខួបលំយោល $T_0 = 2\pi\sqrt{LC}$ ។
   ២. គណនាថាមពលសរុបនៃសៀគ្វី។
   ៣. គណនាអាំងតង់ស៊ីតេចរន្តអតិបរមា $I_0$ ។

\newpage

## ដំណោះស្រាយ {.center .underline}

I. ១. $R_2$ និង $R_3$ ខ្នងគ្នា៖ $R_{23} = \dfrac{R_2R_3}{R_2 + R_3} = \dfrac{4\times4}{4+4} = 2\ \Omega$ ។\
      ស៊េរីជាមួយ $R_1$ ៖ $R = R_1 + R_{23} = 3 + 2 = 5\ \Omega$ ។
   ២. $I = \dfrac{E}{R + r} = \dfrac{12}{5 + 1} = 2\ \mathrm{A}$ ។
   ៣. $U = E - rI = 12 - 1\times2 = 10\ \mathrm{V}$ ។ $P_1 = R_1I^2 = 3\times2^2 = 12\ \mathrm{W}$ ។
II. ១. $\tau = RC = 10^4\times10^{-4} = 1\ \mathrm{s}$ ។
   ២. ពេល $t = \tau$ ៖ $u_C = E\left(1 - e^{-1}\right) \approx 6.3\ \mathrm{V}$ គឺប្រហែល $63\%$ នៃ $E$ ។
   ៣. $W = \dfrac{1}{2}CE^2 = \dfrac{1}{2}\times10^{-4}\times10^2 = 5\times10^{-3}\ \mathrm{J}$ ។
III. ១. កម្លាំង Lorentz $\vec{F} = e\,\vec{v}\times\vec{B}$ កែងនឹង $\vec{v}$ ជានិច្ច ដូចនេះល្បឿនមានតម្លៃថេរ ហើយ $F = evB$ ថេរ៖ ចលនាជាចលនារង្វង់ស្មើ។
   ២. $r = \dfrac{m_pv}{eB} = \dfrac{1.67\times10^{-27}\times2\times10^{6}}{1.6\times10^{-19}\times0.1} \approx 0.21\ \mathrm{m}$ ។
   ៣. $T = \dfrac{2\pi m_p}{eB} = \dfrac{2\pi\times1.67\times10^{-27}}{1.6\times10^{-19}\times0.1} \approx 6.6\times10^{-7}\ \mathrm{s}$ ។
IV. ១. $T_0 = 2\pi\sqrt{0.1\times10^{-5}} = 2\pi\times10^{-3} \approx 6.3\times10^{-3}\ \mathrm{s}$ ។
   ២. $W = \dfrac{1}{2}CU_0^2 = \dfrac{1}{2}\times10^{-5}\times20^2 = 2\times10^{-3}\ \mathrm{J}$ ។
   ៣. $\dfrac{1}{2}LI_0^2 = W$ ⇒ $I_0 = \sqrt{\dfrac{2W}{L}} = \sqrt{\dfrac{4\times10^{-3}}{0.1}} = 0.2\ \mathrm{A}$ ។

#example #exam #khmer #physics
