---
title: English fonts
header: MarkLatex | English fonts | {date}
footer: Every one of them comes with the app | | Page {page} of {pages}
---

# English fonts cheat sheet

These fonts come with the app: there is nothing to install, and the PDF looks the same on every computer. Write a font's name just as it is here. The Khmer ones are in [[Cheat sheet - Khmer fonts]].

## The fonts

### Textbook

For the words of a book, a handout or an exam. Every one has real bold and italic.

| Name | Looks like | Has |
|:-----|:-----------|:----|
| Crimson Text | [The area of a circle is πr²]{font="Crimson Text"} | bold, italic |
| Libre Baskerville | [The area of a circle is πr²]{font="Libre Baskerville"} | bold, italic |
| Lora | [The area of a circle is πr²]{font="Lora"} | bold, italic |
| STIX Two Text | [The area of a circle is πr²]{font="STIX Two Text"} | bold, italic |
| Bitter | [The area of a circle is πr²]{font="Bitter"} | bold, italic |

### Clean

Plain and easy to read, for worksheets and slides.

| Name | Looks like | Has |
|:-----|:-----------|:----|
| Poppins | [The area of a circle is πr²]{font="Poppins"} | bold, italic |
| Open Sans | [The area of a circle is πr²]{font="Open Sans"} | bold, italic |
| Nunito | [The area of a circle is πr²]{font="Nunito"} | bold, italic |
| Lexend | [The area of a circle is πr²]{font="Lexend"} | bold |

### Punchy

Thick and loud, for a title, a poster or a cover.

| Name | Looks like | Has |
|:-----|:-----------|:----|
| Anton | [Final Exam 2026]{font="Anton"} | – |
| Bebas Neue | [Final Exam 2026]{font="Bebas Neue"} | – |
| Oswald | [Final Exam 2026]{font="Oswald"} | bold |
| Archivo Black | [Final Exam 2026]{font="Archivo Black"} | – |
| Alfa Slab One | [Final Exam 2026]{font="Alfa Slab One"} | – |
| Bangers | [Final Exam 2026]{font="Bangers"} | – |
| Russo One | [Final Exam 2026]{font="Russo One"} | – |
| Titan One | [Final Exam 2026]{font="Titan One"} | – |

### Stylish

For a cover, a chapter's title or an invitation.

| Name | Looks like | Has |
|:-----|:-----------|:----|
| Playfair Display | [Chapter One 2026]{font="Playfair Display"} | bold, italic |
| Abril Fatface | [Chapter One 2026]{font="Abril Fatface"} | – |
| Cinzel | [Chapter One 2026]{font="Cinzel"} | bold |
| Josefin Sans | [Chapter One 2026]{font="Josefin Sans"} | bold, italic |
| Raleway | [Chapter One 2026]{font="Raleway"} | bold, italic |
| Righteous | [Chapter One 2026]{font="Righteous"} | – |
| Poiret One | [Chapter One 2026]{font="Poiret One"} | – |
| Limelight | [Chapter One 2026]{font="Limelight"} | – |

### Fancy

Flowing letters, for certificates and a few words. Hard to read in long text.

| Name | Looks like | Has |
|:-----|:-----------|:----|
| Great Vibes | [Certificate of Merit]{font="Great Vibes"} | – |
| Pacifico | [Certificate of Merit]{font="Pacifico"} | – |
| Lobster | [Certificate of Merit]{font="Lobster"} | – |
| Dancing Script | [Certificate of Merit]{font="Dancing Script"} | bold |
| Parisienne | [Certificate of Merit]{font="Parisienne"} | – |
| Pinyon Script | [Certificate of Merit]{font="Pinyon Script"} | – |
| UnifrakturCook | [Certificate of Merit]{font="UnifrakturCook"} | bold only |

### Handwriting

Like notes in a margin, or for young pupils.

| Name | Looks like | Has |
|:-----|:-----------|:----|
| Caveat | [Don't forget your homework!]{font="Caveat"} | bold |
| Patrick Hand | [Don't forget your homework!]{font="Patrick Hand"} | – |
| Indie Flower | [Don't forget your homework!]{font="Indie Flower"} | – |
| Architects Daughter | [Don't forget your homework!]{font="Architects Daughter"} | – |
| Comic Neue | [Don't forget your homework!]{font="Comic Neue"} | bold, italic |

### Typewriter

Every letter is as wide as the next.

| Name | Looks like | Has |
|:-----|:-----------|:----|
| Courier Prime | [Name: ________ Class: ____]{font="Courier Prime"} | bold, italic |

## How to use them

For the whole note, in the settings at its top:

```markdown
---
font: Lora
heading-font: Playfair Display
---
```

For one part, in a `style` block or a style file (see [[Cheat sheet - Your own styles]]):

```css
h1      { font: Anton }
h2      { font: Oswald }
list 2  { font: Nunito }
quote   { font: Caveat }
table   { font: Open Sans }
```

For a few words: `[Well done!]{font="Pacifico"}` is [Well done!]{font="Pacifico"}.

## Pairs that go well together

| For | `heading-font:` | `font:` |
|:----|:----------------|:--------|
| a textbook | Playfair Display | Lora |
| an exam | Libre Baskerville | Crimson Text |
| a worksheet | Poppins | Open Sans |
| a poster | Anton | Nunito |
| young pupils | Titan One | Comic Neue |
| a certificate | Great Vibes | Cinzel |

## English and Khmer together

These fonts have no Khmer letters. Khmer words beside them are in the note's `khmer-font:`, so say both:

```markdown
---
font: Lora
khmer-font: Battambang
---
```

In a style, `h1 { font: Anton; khmer-font: Moul }` does the same for one part.

## Good to know

- After `font:` the app suggests these fonts first, and says what each is good for. Ctrl+Space shows them all.
- A font with no bold or italic writes **bold** and *italic* words as its others.
- The letters in formulas keep their own font.
- Another font: put its .ttf file in a `fonts` folder next to your notes, and use its name the same way.
- All of these are free fonts (SIL Open Font License), from Google Fonts.

#help #documents
