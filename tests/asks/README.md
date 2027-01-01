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
| `lines 0 0` | the room between lines, and the places and thicknesses of an underline and of a line through the text |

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

`measures` asks for all that `measures` says of the font, in the order of its fields.

These are about exact widths. SIZE is in 1/64 pixel, BEFORE a character's number, and HEX the bytes of the text, or `-` for none.

| Question | Asks |
|---|---|
| `exact SIZE BEFORE FROM TO HEX` | `width_of` |
| `reach SIZE BEFORE FROM TO ROOM MOST HEX` | `reach`: to, wide, more |
| `long SIZE COUNT HEX` | the bytes COUNT times over: their width, and how far they reach in that room and in one of 1/65536 pixel less |
| `past SIZE COUNT ROOM HEX` | one letter COUNT times over, more of them than an `int` holds the width of: what `width_of` and `reach` answer |
| `walk SIZE ROOM MOST HEX COUNT HEX` | the first bytes once and the second COUNT times: what `reach` answers, called again from where it stopped until the end |
| `rounding EM FIRST LAST UNITS` | how many of these units, at each size from FIRST to LAST, are rounded otherwise than the rule says; where the two are the same, how many of all units between the two that are given |
| `agrees T` | what `measure` and `width_of` say of the same text |
| `still SIZE COUNT HEX` | how much memory COUNT calls of both leave with their caller, and the sum of their answers |
