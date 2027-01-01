# Reading a font

These rules are the contract between a font file and glyph. Two readers are written from this page: the library's, in `sfnt/`, and the
tests', in `tools/reader.py`. They share no code and must give the same answer for every file, good or forged.

Table layouts are those of the OpenType specification. This page says what is checked, in what order, and what a fault is called.

## Words

- `at` is a place inside a table, in bytes. A **read** of 1, 2 or 4 bytes that does not lie wholly inside its table is the fault
  `bad_table`, with that table's name and the place where the read began. It is never carried out.
- `half(n / d)` is the nearest whole number, a half going up, for negative numbers too.
- The first fault found is the answer. Nothing after it is looked at.

## Opening

1. A file under 12 bytes is `not_a_font`. So is one whose first four bytes are not 0x00010000 or `true`; but `ttcf` is `collection`,
   and `OTTO` is `cff_outlines`. The table is empty and the place 0.
2. The directory: the count at 4, then records of 16 bytes from 12. If they do not fit in the file: `bad_table`, table `directory`, at the
   file's length. A name that occurs twice among the tables glyph knows: `bad_table`, `directory`, at the second record.
   Tables glyph does not know are not looked at.
3. Without `glyf`: `cff_outlines` if there is a `CFF ` or `CFF2` table, else `no_outlines`; the table is empty.
4. The needed tables are looked for in the order `head`, `maxp`, `hhea`, `hmtx`, `cmap`, `loca`, `glyf`. One that is absent is `missing_table`; one whose
   range leaves the file is `bad_table`, at 0.
5. `head`: the magic number 0x5F0F3CF5 at 12, units per em 16 to 16384 at 18, format 0 or 1 at 50; else `bad_value` there.
6. `maxp`: at least one glyph, at 4; else `bad_value`.
7. `hhea`: ascent at 4, descent at 6; the count of long metrics at 34, from 1 to the number of glyphs, else `bad_value`.
8. `hmtx` must hold all it should, else `bad_table` at its length. Side bearings are not used.
9. `loca` likewise. Then each place in turn must not be below the one before, nor past `glyf`'s length; else `bad_value` at its entry.
10. `cmap`: of the subtables, the best is taken: platform 3 encoding 10, then platform 0 encoding 4 or 6, both in format 12; then platform 3
    encoding 1, then platform 0 encoding 0 to 3, both in format 4. Of equals the first. One in another format is passed over. None left: `bad_map` at 0.
    - Format 12: all groups fit in the table, else `bad_table` at its length. A group must start above the end of the one before, not end before it
      starts, and not pass 0x10FFFF; else `bad_map` at the group.
    - Format 4: twice the number of segments is even and not 0, else `bad_map` at that number. The four lists fit, else `bad_table` at the table's
      length. Segments rise as groups do, else `bad_map` at the segment's end.
    - A glyph number past the last glyph, or a place outside the table, is glyph 0: the character is missing.

## Tables that may be broken

`GDEF`, `GPOS`, `OS/2` and `name` are read next, in this order. If one has any fault, or its range leaves the file, all of it is dropped and its name is noted.

- `OS/2`: the heights of small letters at 86 and of capitals at 88, if the version at 0 is 2 or more. Otherwise both are 0.
- `GDEF`, major version 1: the classes of glyphs, the classes of marks, and, from minor version 2, the sets of marks. An offset of 0 means none.
- `GPOS`, major version 1: every lookup that a feature named `kern` or `mark` lists, in the order of the lookup list. From `kern` come pairs (type 2, formats
  1 and 2), from `mark` marks on letters (type 4); either may be behind an extension (type 9), which may not hold another. Other types do nothing.
  - Coverage: glyphs, or ranges, strictly rise. Ranges count on without a gap. Classes: ranges strictly rise.
  - A pair's value is the advance of its first glyph (0x0004); what else a record holds is passed over. Formats above 0x00FF are a fault.
  - Pairs: there is a set for every covered glyph, and the second glyphs in a set strictly rise. Class 1 and class 2 numbers must lie in the matrix when used, else the value is 0.
  - A lookup passes over letters, joined letters or marks by its flags 2, 4 and 8; over marks outside its set by flag 16, and else outside its class by the upper
    byte. This needs `GDEF`; without it nothing is passed over. The first rule of a lookup that fits a pair is used; the values of several lookups add up.
  - Marks: each mark's class is below the count of classes. A mark or letter beyond its array does not count as covered. Anchors have format 1, 2 or 3; an offset of 0 is no anchor.
  - The work is counted: glyphs times two for each pair, mark or class list made, and one for every record looked at. Above 4,194,304 the table is dropped: a small file can point many times at the same bytes.
- `name`: the family, name 16 or else 1, of platform 3 (encoding 1 or 10) or 0, language 0x0409 before others, else the first. A broken half of a character is U+FFFD.

## Where lines go

What `measures` says of lines is looked up in the file when it is asked for. Nothing that is wrong with it is a fault, and no name is noted. All five numbers are signed.

- `hhea`, which was checked: the room between lines at 8.
- `post`: the upper edge of an underline at 8 and its thickness at 10. Both are 0 if the table is absent, shorter than 12 bytes or leaves the file. Of two the first counts.
- `OS/2`, of any version: the thickness of a line through the text at 26 and its upper edge at 28. Both are 0 if the table is absent, shorter than 30 bytes or was dropped.

## What an open font holds

The bytes of its file, and the places in it that the steps above found. Advances, outlines, characters, kerning and marks are looked up in the bytes
when they are asked for, by halving in the lists that are sorted, so nothing is held for each glyph of the font.

Beside the file there is one table for 1,697 characters that most text is made of: Latin, Greek, Cyrillic, Vietnamese and punctuation. It has their
glyphs and advances and what the kerning rules must know of them, the kerning of all pairs of ASCII, and that of the pairs of Greek and of Cyrillic
letters. Without kerning it takes 45 KiB, with the five rules of Inter 105. Every other character is right too, but measured more slowly. A font
with more than twelve kerning rules has its kerning looked up for all characters but ASCII. If the kerning of some pair needs more than 16 bits, which
takes several lookups at their limits, all pairs of these letters are looked up.

The rows `hold` open a font a hundred times and allow each at most 160 KiB beyond its file; one of them has 60,000 glyphs,
and may hold at most 30 KiB more than a font of 20 glyphs in as large a file.

## An outline

The bytes of a glyph are those between its two places in `loca`; no bytes means no outline. A read outside them is `bad_glyph`, at the place in `glyf`.

- A count of contours of 0 ends the glyph. Below 0 it is made of parts.
- The ends of contours strictly rise from 0 up, else `bad_glyph` at the end. Instructions are passed over but must lie inside.
- A flag repeated past the last point is `bad_glyph` at the flag. A coordinate that leaves -32768 to 32767 is `bad_glyph` at its bytes.
- **Parts** are put together in order. A part's points are scaled, `x = half((a x + c y) / 16384)` and `y = half((b x + d y) / 16384)`, and then moved. The table's scale flags are looked at
  in the order one scale, two scales, four numbers. If the offset scales too (flag 0x0800, and not 0x1000), x is multiplied by the length of (a, b), y by that of (c, d), both `half(v * isqrt(...) / 16384)`.
  Without flag 0x0002 the numbers name two points, of what is there already and of the part, that must fall together; one that does not exist is `bad_glyph` at the first of the two numbers.
- A part that is not a glyph, or that is already being made further up, is `bad_glyph` at its number.
- More than 65,535 points or 4,096 parts in one glyph is `too_much`, at the count of contours' end or at the part's number.
- After a part is scaled and moved its points may leave that range, but not go beyond 8,388,608 either way: that is `bad_glyph` at the first of the part's two numbers. Parts of parts could otherwise double
  a point until no number holds it.
