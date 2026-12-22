# Fonts for the PDF export, the preview and drawings

All of them are free fonts under the SIL Open Font License 1.1 (see the licence file next
to each), so they may be shipped with the app. Most are the original files, unchanged.
Kantumruy Pro, Hanuman, Nokora, Noto Sans Khmer and Noto Serif Khmer come as one "variable"
file with every weight in it; the files here were cut from it at weights 400 (Regular) and
700 (Bold), with fontTools' instancer, because some programs only read fixed weights.

| Font | Used for | Licence | From |
|---|---|---|---|
| Source Sans 3 (Regular, Italic, Bold, Bold Italic) | the text | SourceSans-LICENSE.md | github.com/adobe-fonts/source-sans |
| Sora (Bold) | headings | Sora-OFL.txt | github.com/sora-xor/sora-font |
| Source Code Pro (Regular) | code | SourceCodePro-LICENSE.md | github.com/adobe-fonts/source-code-pro |
| Kantumruy Pro (Regular, Italic, Bold, Bold Italic) | notes in Khmer: their text and headings | KantumruyPro-OFL.txt | github.com/google/fonts (ofl/kantumruypro) |
| Battambang, Hanuman, Nokora, Suwannaphum, Noto Sans Khmer, Noto Serif Khmer (Regular, Bold), Siemreap (Regular, no Latin letters) | Khmer text, where a note asks for one: `khmer-font: Battambang` | each its own: Battambang-OFL.txt ... | github.com/google/fonts (ofl/battambang ...) |
| Moul, Moulpali, Bokor, Koulen, Bayon, Angkor, Dangrek, Odor Mean Chey, Preahvihear, Kdam Thmor Pro, Metal, Freehand, Fasthand, Taprom (Regular) | Khmer titles: `heading-font: Moul` | each its own: Moul-OFL.txt ... | github.com/google/fonts (ofl/moul ...) |

A letter none of them has, like ∈, comes from DejaVu Sans, which matplotlib brings along.
