# Questions

`tests/read` answers these, and so does the second reader, `tools/reader.py`. The answers must be the same.

| Question | Asks |
|---|---|
| `font NAME` | read `NAME.ttf`: what is in it, or its fault. The questions below it are about this font, and are skipped if it does not open |
| `cut NAME N` | the same with only the first N bytes |
| `map A B`, `advance A B` | the glyph of each character, the advance of each glyph, from A to B |
| `outline A B` | the points of each glyph; `~` marks one off the curve, `;` the last of a contour |
| `pairs A B` | which pairs of the glyphs A to B each kerning lookup moves, and by how much |
| `spots A B` | where each mark stands on each letter |
| `unseen A B` | which glyphs each kerning lookup passes over |

`tools/check-rows` writes most questions itself. No answer is stored here: those worked out by hand are beside the forged fonts, in
`tools/make_fonts.py`.

`tests/lines` answers the rest, against `tools/lines.py`. In a text, `\N;` is the character with the number N.

| Question | Asks |
|---|---|
| `font NAME SIZE`, `font NAME SIZE even` | use a font at a size in 1/64 pixel, and with even digits: ascent and line height |
| `open NAME` | open the file, and what the calls about a font say of it: its fault, or its family, which of five characters it has, and what was dropped |
| `text T` | its width; the caret before each byte; the byte nearest each pixel; the cluster before and after each byte |
| `width T` | its width alone |
| `lines T`, `shorten T` | the lines, and the two shortened forms, at many widths from 0 to just past its own |
| `shape T` | each glyph and its place, in units |
| `steady T` | how much memory calls leave with their caller: none, or little more than what they answer |
| `kerned T` | which pairs of these characters are closer or further apart than their widths say |
