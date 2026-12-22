---
title: Khmer fonts
header: MarkLatex | Khmer fonts | {date}
footer: Every one of them comes with the app | | Page {page} of {pages}
---

# Khmer fonts cheat sheet

These fonts come with the app: there is nothing to install, and the PDF looks the same on every computer. Write a font's name just as it is here.

## Fonts for text

| Name | Looks like | Bold |
|:-----|:-----------|:-----|
| Kantumruy Pro | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Kantumruy Pro"} | yes |
| Battambang | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Battambang"} | yes |
| Siemreap | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Siemreap"} | no |
| Hanuman | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Hanuman"} | yes |
| Nokora | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Nokora"} | yes |
| Suwannaphum | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Suwannaphum"} | yes |
| Noto Sans Khmer | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Noto Sans Khmer"} | yes |
| Noto Serif Khmer | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Noto Serif Khmer"} | yes |

Without a font of its own, a Khmer note is in Kantumruy Pro. A font with no bold writes **bold** words as the others. Siemreap has no Latin letters: a, b, c beside it are in Kantumruy Pro.

## Fonts for titles

| Name | Looks like |
|:-----|:-----------|
| Moul | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Moul"} |
| Moulpali | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Moulpali"} |
| Bokor | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Bokor"} |
| Koulen | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Koulen"} |
| Bayon | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Bayon"} |
| Angkor | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Angkor"} |
| Dangrek | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Dangrek"} |
| Odor Mean Chey | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Odor Mean Chey"} |
| Preahvihear | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Preahvihear"} |
| Kdam Thmor Pro | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Kdam Thmor Pro"} |
| Metal | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Metal"} |
| Freehand | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Freehand"} |
| Fasthand | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Fasthand"} |
| Taprom | [ភាសាខ្មែរ វិញ្ញាសាគណិតវិទ្យា ១២៣]{font="Taprom"} |

They have one weight only, so they are best for titles, headers and a few words.

## Where each font goes

### The whole note, and its headings

In the settings at a note's top:

```markdown
---
khmer-font: Battambang
heading-font: Moul
---
```

| Say | Which letters |
|:----|:--------------|
| `khmer-font: Battambang` | all of a Khmer note |
| `font: Georgia` | the Latin letters; the Khmer ones stay in `khmer-font:` |
| `heading-font: Moul` | every heading |
| `header-font: Moul` `footer-font:` | the top and foot of the pages |
| `watermark-font: Moul` | the watermark |

### Each part by itself

In a `style` block at the note's top, or in a style file for many notes (see [[Cheat sheet - Your own styles]]):

```css
text     { font: Georgia; khmer-font: Battambang }
h1       { font: Moul }
h2       { khmer-font: Koulen }
list     { khmer-font: Siemreap }
list 2   { font: Hanuman; size: 0.95em }
table    { khmer-font: Nokora }
quote    { font: Freehand }
note     { title-font: Bokor }
.theorem { khmer-font: Suwannaphum; title: "ទ្រឹស្តីបទ {number}"; title-font: Moul }
.key     { khmer-font: Moul; color: red }
```

- `font:` is for every letter the font has. `khmer-font:` is only for the Khmer letters, so English words beside them keep their own font.
- What is inside goes by what it is in: a list in a list has the outer one's font, unless `list 2` says another.
- What says nothing has the note's own fonts.

### A few words

`[សាលារៀន]{font="Moul"}` is [សាលារៀន]{font="Moul"}.

## Good to know

- After `khmer-font:` the app suggests these fonts first, as you type. Ctrl+Space shows them all.
- Another font: put its .ttf file in a `fonts` folder next to your notes, and use its name the same way.
- All of these are free fonts (SIL Open Font License), from Google Fonts.

#help #khmer #documents
