# Contributing

## Sources

glyph is written from public knowledge: the OpenType specification, Apple's TrueType reference and the Unicode annexes. **Do not read
the source of another font, text, graphics or windowing library**, whatever its licence, while working on this one. Running such a
program to compare what it answers is fine. The organization's own repositories may be read. [docs/SOURCES.md](docs/SOURCES.md)
lists what was used; add to it when you use something new.

## Tests come first

1. Write the row. Run it and see it fail, for the reason you expect.
2. Commit it failing. Then make it pass, in another commit.
3. A test that has never failed proves nothing, so every kind of mistake we guard against also has a planted fault in
   `tests/plants.toml`, and `tools/check-plants` demands that the named rows catch it.

What is right never comes from the code under test. `tools/reader.py` answers the same questions from
[docs/READING.md](docs/READING.md) and shares nothing with `sfnt/`: do not open one while writing the other's half of a change. The
answers for forged fonts are worked out by hand in `tools/make_fonts.py`.

## A font's bytes

Only `byte_at` in `sfnt/` reads a byte of a font, and it checks the place. No room is made because a font says how much is coming:
only for bytes that were seen to exist, or within a limit in `limits/limits.lu`, where each has its reason.

## Style

`wolf fmt` decides the layout. Commits are small, imperative and one line. Text here is public: plain words, no private
names.
