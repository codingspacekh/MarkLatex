# Word lists

`khmer-words.txt.gz` is ICU's Khmer word list (`khmerdict.txt`, one word on each line),
gzipped and otherwise unchanged. ICU, the Unicode library that browsers use, breaks
Khmer lines between the words in it; the app does the same in the PDF and the preview
(markup/khmer.py), because Khmer has no spaces between words.

`khmer-school-words.txt` is our own list of school maths and science words that ICU's hasn't
got (អាស៊ីមតូត, អរតូណរម៉ាល់ ...), one on each line. Add to it when the app cuts a word in two.

`hyph-en-us.tex` is TeX's hyphenation patterns for American English, unchanged: the PDF
breaks an English word between two lines where they say it may (hyphenate: yes, or
align: justify, in a note's settings; markup/hyphenation.py), as LaTeX does.

| File | Licence | From |
|---|---|---|
| khmer-words.txt.gz | Unicode License V3 and the ICU License, in ICU-LICENSE.txt | github.com/unicode-org/icu (icu4c/source/data/brkitr/dictionaries/khmerdict.txt) |
| hyph-en-us.tex | Copying and distribution permitted, with the notice kept: hyph-en-us-LICENSE.txt | github.com/hyphenation/tex-hyphen (hyph-utf8/tex/generic/hyph-utf8/patterns/tex/hyph-en-us.tex) |
