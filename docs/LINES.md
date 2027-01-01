# Lines of text

How text becomes places, widths and lines. The library follows this page in the files beside `wolf.pkg`; the tests' own copy, `tools/lines.py`,
is written from it too and shares nothing with them. `half(n / d)` is the nearest whole number, a half going up.

## Characters

| A character | becomes |
|---|---|
| U+00AD, U+200B to U+200D, U+2060, U+FE00 to U+FE0F, U+E0100 to U+E01EF | nothing: no glyph and no width |
| below U+0020, U+007F to U+009F, U+2028, U+2029, U+202A to U+202E, U+2066 to U+2069 | the missing glyph, whatever the font has: a name must not be able to hide a line's end or to turn its own ending round |
| any other | the font's glyph, or the missing glyph, number 0 |

Characters that become the missing glyph are counted as missing.

**From bytes.** `draw_bytes` draws the text in a part of a list of bytes, for a caller that keeps its texts so. What of the part lies outside of the
list is left out. Bytes that are not UTF-8 become U+FFFD: one for each longest piece that could begin a character, and for each other byte (Unicode 16.0, section 3.9). The text
is made in memory that ends before the letters are drawn, so the call leaves nothing behind but their pictures.

## Places

All of a line is added up in the font's units, in whole numbers. The pen starts at 0. For each glyph in turn:

1. For each kerning lookup that sees it, the lookup's value for the last glyph it saw and this one is added to the pen.
2. A mark, if the font says which glyphs are marks, goes where the font puts it on the last glyph that is not one; if the font does not say where, or there
   is no such glyph, at the pen. It takes no width.
3. Any other glyph goes at the pen, and its advance is added.

**Even digits**, an option of a face, for numbers that change in place. Each of `0` to `9` takes the room of the widest of the ten, and stands in its middle, `half((widest - own) / 2)` further
right. No kerning lookup adds anything for a pair with a digit in it: a digit counts as seen by none, and what was seen before it is forgotten. So numbers of as many digits are
equally wide, whatever they are and whatever stands beside them.

A size `S` is in 1/64 pixel for each em of `E` units, from 64 to 131072; other sizes count as the nearest of these. A place of `u` units is `half(u * S / (64 * E))` whole pixels. A **width** is rounded up, and never below 0.
Something **fits** in `w` pixels if `u * S <= w * 64 * E`: nothing is rounded before it is compared.

- `ascent` is the ascent as a place; `line_height`, ascent less descent as a place, at least 1.
- **Clusters** are those of UAX 29. A caret stands before a cluster, where the room of its first glyph that is not a mark begins, or at the pen if it has none; or at the end. A byte
  inside a cluster means the cluster's beginning; one outside the text, the nearer end.
- `byte_at` answers the caret nearest to a place; of two as near, the later.

## Exact widths

`width_of` and `reach` answer in 1/65536 pixel. `u` units at the size `S` are `half(u * S * 1024 / E)` of these. **Each glyph is rounded by itself:** the pen moves by the rounded
sum of what the kerning lookups say for a glyph, and then by its rounded advance, and a width is the sum of these whole numbers. It may be below 0 where kerning is strong. `S` is held to
64 to 131072 as everywhere. Digits are never made even here.

**With a character before.** The pen is set up as if that character had been written and its own room taken off: every kerning lookup that sees it has seen it, and the units begin at 0. 0, or a
character that has no glyph, is none. A mark counts as none too: a caller gives the letter that it stands on.

**Parts add up.** For a text cut at any cluster, the width of the whole is that of the first part and that of the second together, if the second is given the last character before the cut that is no mark and has a glyph.
This holds as long as no mark stands directly before or behind the cut; there a lookup that sees marks may have seen one.
The characters without a glyph are those in the first row of the table under "Characters". A mark is what the font calls one. A character that is shown as the missing glyph has a glyph.

**A part of a list** is the text that `draw_bytes` would draw: what lies outside of the list is left out, and broken bytes are U+FFFD. `from` below 0 counts as 0, one past the end as the end, and `to` before `from` as
`from`; where nothing is taken, `reach` answers that place.

**What fits.** The clusters of the part are taken one at a time. Before each: if the part is used up, that is all. If the cluster ends more than `most` bytes after `from`, that is all, and `more` is true. If the width with it is greater
than `room`, that is all. Otherwise it is taken. `wide` is the width of what was taken, and equals `width_of` for it. `most` below 1 counts as 1.

If `more` would be true before anything was taken, which takes one cluster longer than `most`, its characters are taken one at a time by the same rule instead, and at least one. So a caller that goes on from `to` always gets further.

An `int` holds the width of 16,777,472 of the widest letters there can be, at the largest size. A width that passes the greatest `int` on its way is that, and one that passes the least is the least; there parts do not add up. To `reach` the first is
wider than any room, and the second fits into every one.

Clusters are those of the text as it is drawn, found from `from` on as if the text began there. A broken piece is one U+FFFD and an ordinary character. So on broken bytes the places of clusters differ from those that `unicode.gb_next_bytes` finds, which takes
each broken byte for a cluster: E4 B8 41 is two clusters, which end at 2 and 3.

## Breaking

- **A line must end** after LF, CR, CR LF, U+2028 and U+2029. After the last of them comes one more line, which may be empty. A text without any is at least one line.
- **It may end** after a space (U+0020) or U+200B that no space follows; after U+2010, U+2013 or U+2014; and after U+002D, unless a space, a digit, a line's end or nothing stands before it, or a digit
  follows. Not before a space, nor, except after a space or U+200B, before one of `) ] } ! ? , . : ; %` and U+2019, U+201D, U+00BB, U+2026.
  This is a part of UAX 14: there is no break between ideographs yet, nor any other that needs its table.
- A line takes clusters while they fit. When one does not, the line ends at the last place it may; if there is none, before that cluster; if it is the line's first, after it. Spaces always fit, and a line takes
  all that follow its last cluster.
- What a line shows, `from` to `to`, leaves out the spaces at its end and the character that ended it. Its width is that of what it shows, measured by itself.
- With `most` above 0 only that many lines are answered.

## Shortening

A text that fits stays as it is. Otherwise some of its clusters give way to U+2026, or to three full stops if the font lacks it.

- **At the end:** the longest beginning, not ending in a space, that fits with the sign after it.
- **In the middle:** beginning and end grow by one cluster at a time, starting from none. Whichever is narrower grows, the beginning if they are equal; if its next cluster does not fit, the other grows
  instead; when neither can, that is all.
- If the sign alone does not fit, the answer is empty.
