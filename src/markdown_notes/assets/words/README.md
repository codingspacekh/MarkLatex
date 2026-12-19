# Word lists

`khmer-words.txt.gz` is ICU's Khmer word list (`khmerdict.txt`, one word on each line),
gzipped and otherwise unchanged. ICU, the Unicode library that browsers use, breaks
Khmer lines between the words in it; the app does the same in the PDF and the preview
(markup/khmer.py), because Khmer has no spaces between words.

| File | Licence | From |
|---|---|---|
| khmer-words.txt.gz | Unicode License V3 and the ICU License, in ICU-LICENSE.txt | github.com/unicode-org/icu (icu4c/source/data/brkitr/dictionaries/khmerdict.txt) |
