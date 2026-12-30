# glyph

The font library of aurora, a desktop for [PAX](https://github.com/wolffe-lang/pax), written in
[wolf](https://github.com/wolffe-lang/wolf-lang). It reads scalable fonts, measures and lays out lines of text, and draws them
with [pigment](https://github.com/wolffe-lang/pigment).

**Status: early.** It reads TrueType outlines, characters, advances, kerning and the places of accents, and draws lines of text and the
cells of a terminal. It has no fallback fonts yet: a character that a font lacks is a box.

## What it promises

- **A font is untrusted.** Every byte is read only after its place was checked. A broken font is refused by name, and one broken
  glyph is that glyph's trouble alone. [docs/READING.md](docs/READING.md) says what is checked and what each fault is called.
- **Two readers.** The tests have a reader of their own, written from the same page and sharing no code. Both must give the same
  answer for sound fonts, for fonts cut at every byte, for forged ones and for thousands with random damage.
- **Pictures are exact.** [docs/PICTURES.md](docs/PICTURES.md) says how a glyph becomes pixels, to the last bit. The pictures in
  `tests/pictures` were made by a second drawer, never by glyph, and somebody looked at each.
- **Tests first.** Every row was committed failing before the code that turns it green, and planted faults show that rows can fail.

The programs inside fonts that adjust their outlines are never run.

glyph's own files contain no `unsafe`. One file copied unchanged from [yew](https://github.com/wolffe-lang/yew), `unicode/width.lu`,
does, for a setting that glyph never touches; `tools/check-source` holds the copies to their digests and our own files to the rule.

## Using it

Keep glyph and pigment in one directory, pigment at the commit in `pins/pigment`, and name both in your `wolf.pkg`. wolf refuses a second
copy of a package. [tests/consumer/main.lu](tests/consumer/main.lu) is a small program that draws a word.

`draw`, `draw_cell` and `draw_cells_on` may be called anywhere, also inside a `region` that ends before the book does: the pictures they keep are memory from
C's allocator, which no region owns. The checked machine of wolf 0.2.48 and lupin 0.1.64 still report such a program as undefined
([wolf-lang#1576](https://github.com/wolffe-lang/wolf-lang/issues/1576)), so in a test that runs on those two, draw outside of the region.

## Working on it

```sh
python3 -I tools/fetch-toolchain     # the pinned wolf and lupin, into .wolf-bin/
python3 -I tools/fetch-pigment       # the pinned library that draws, into .deps/
python3 -I tools/check-source        # licences, fonts, copied files, formatting, no raw memory
python3 -I tools/make-pictures --check   # the stored pictures are what the second drawer draws
python3 -I tools/check-rows          # every row, on all three engines
python3 -I tools/check-consumer      # another program can use glyph as a package
python3 -I tools/check-plants        # each planted fault turns its own rows red
python3 -I tools/bench --check       # how long the calls take; names in any script stay near plain ones
python3 -I tools/fuzz --woven 60000 --made 100000 --shipped 2000     # the long run of damaged and odd fonts, most of an hour
```

Python 3.11 or later. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules, among them which sources may be read.

## Licence

GPL-3.0-or-later, with the wolf Training Data Permission
([LICENSE](LICENSE), [LICENSE-TRAINING-DATA](LICENSE-TRAINING-DATA)).
**Except `fonts/`:** the typefaces there, Inter and JetBrains Mono, are others' work under the SIL Open Font License 1.1, not the GPL,
and the Training Data Permission does not cover them. [fonts/README.md](fonts/README.md) has their notices, which must travel with
them; [notices/](notices/README.md) lists what else others made.
