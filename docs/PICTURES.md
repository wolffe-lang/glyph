# Pictures of glyphs

How a glyph becomes pixels. The library follows this page in the files beside `wolf.pkg`; the tests' own drawer, `tools/pictures.py`, is written from it
and from [pigment](https://github.com/wolffe-lang/pigment)'s `docs/PIXELS.md`, and shares nothing with either library. `half(n / d)` is the nearest whole number, a half going up.

`S` is the size of the face in 1/64 pixel for each em, `E` the font's units for each em. **Places** are whole numbers of 1/256 pixel. `at(u) = half(4 u S / E)` is the place of `u` units.

## Fitting two heights

Tops of letters that end inside a row of pixels look grey. So below 32 pixels for each em (`S < 2048`) the heights of small letters and of capitals go to whole pixels. With `h = at(small)` and `H = at(tall)`, the font's two
heights, if `0 < h < H`:

- `h'` is the nearest multiple of 256 to `h`, at least 256; `H'` that to `H`, at least `h' + 256`.
- `fit(y)` is `y` up to 0; `half(y h' / h)` up to `h`; `h' + half((y - h)(H' - h') / (H - h))` up to `H`; and `y + H' - H` above.

Otherwise `fit(y)` is `y`. Nothing is fitted across. The programs inside a font are never run.

## The outline

1. All points of the outline are doubled, so that the point halfway between two is whole.
2. A contour of one point is left out. In the others, between two points in a row that are both off the curve, and between the last and the first, lies one on it: halfway.
3. A doubled point `(X, Y)` goes to the place `x = half(2 X S / E) + 64 q` and `y = -fit(half(2 Y S / E))`: right and down count up. `q`, 0 to 3, says at which quarter of a pixel the glyph begins.
4. A contour is a path: a line between two points on the curve, a curve with one handle where a point off it lies between.
5. The picture reaches from the whole pixel at or before the least place of any point, handles too, to that at or after the greatest. In it the path is filled by pigment's rule, inside where the turns do not add up to nothing.
6. A glyph with more than 4,194,304 pixels, or a side above 32,768, or whose outline is broken, is drawn as missing.

## Light text

Colours are mixed as they are stored, so light text on dark comes out thin. The ink counts as light if `255 (54 r + 183 g + 19 b) >= 32768 a`, its channels being multiplied by alpha. Then each coverage `c` becomes
`c + half(100 c (255 - c) / 65280)`.

## A line

The glyphs and their places in units are those of [LINES.md](LINES.md). A line begins at pixel `x`, its baseline is the upper edge of the row `base`.

- A glyph at `u` units begins at `half(at(u) / 64)` quarters of a pixel: whole pixels, and `q`. A mark that stands `v` units up is moved up `half(at(v) / 256)` whole pixels.
- The ink is put through the coverage as pigment's `stamp` does, one glyph after the other.
- **A missing glyph** is a frame: `t = max(1, half(S / 832))` pixels thick, from `L = half(at(u) / 256) + 1` to `R = max(L + 1, half(at(u + advance) / 256) - 1)`, and up from the baseline by `max(1, half(fit(at(tall)) / 256))` pixels, or, if the font gives no
  height of capitals, by the ascent. Where the frame is not wider or higher than twice its thickness it is full. The ink is blended over each pixel once.

## A terminal's cells

- A cell is as wide as the digit `0`, as a place in whole pixels and at least 1, as high as a line, and its baseline is a line's.
- A cluster is laid out as a line. With `w` the place of its width, it begins `half((256 columns wide - w) / 128)` quarters from the cell's left edge, and is cut to the cell.
- If its first character is missing, or its picture is, the frame goes from 1 pixel inside the left edge to 1 pixel inside the right, and nothing else of the cluster is drawn.
- **U+2500 to U+259F**, lines and blocks, are stretched so that neighbours meet: a doubled point goes to `x = half(128 X W / A)` and `y = half(128 (2 up - Y) high / (up - down))`, with `W` the cell's pixels across, all its columns, `A` the glyph's advance, and `up`
  and `down` the font's ascent and descent. Nothing is fitted, and the picture is the cell. If a point lands more than 32,768 pixels from the corner, the glyph is drawn as missing. This needs an advance above 0 and an ascent above the descent.
- **The shades U+2591, U+2592 and U+2593** cover every pixel of the cell by 64, 128 and 191, if the font has them. A font makes them of dots, which do not fall on pixels. Light ink strengthens them like all coverage.

## What is kept

A picture is made once for each face, glyph, quarter (or cell, if stretched) and for dark or light ink, and kept. It counts as its pixels and 64 bytes more. A book keeps at most as many bytes as it is told, 2 MiB if it is told nothing: before a
picture is added, those used longest ago go until it fits. One that is larger than the whole room is drawn and not kept. So the room changes how long drawing takes, never what is drawn. A glyph that cannot be drawn is remembered as such and counted once
for each way.

**A caller may draw inside a `region` that ends before the book does.** Pictures are memory from C's allocator, taken by pigment, and no region owns that; what glyph notes of them stands in lists of the book. The checked machine of wolf 0.2.48 and lupin 0.1.64 count such memory as
the open region's all the same and report every later use ([wolf-lang#1576](https://github.com/wolffe-lang/wolf-lang/issues/1576)). Until that is fixed, the rows that run on them make no picture inside a region that they use after it; the row `draw.steady`, on the release build, does.
