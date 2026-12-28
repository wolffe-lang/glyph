# Pictures

`scenes.txt` describes small pictures. `tools/make-pictures` draws them with the tests' own drawer into one `.px` file each, and the library must draw the same,
byte for byte, in `tests/drawing`. **No picture here ever comes from the library.** A commit that changes one changes nothing else and says why the pixels should
change. `tools/make-pictures --png DIR` enlarges them to look at, which somebody does before a picture is accepted.

| Line | Says |
|---|---|
| `scene NAME`, then `picture W H FORMAT #paper` | a new picture |
| `font NAME SIZE`, `font NAME SIZE even` | a face, its size in 1/64 pixel |
| `ink #rrggbb`, `ink #rrggbbaa` | the colour of what follows |
| `area X Y W H` | draw only there; positions still count from the picture's corner |
| `text X BASE T` | a line, its baseline the upper edge of row BASE |
| `cells X Y T` | a terminal's cells, one or two for each cluster |
| `wide X Y T` | the same with two for each cluster |
| `room N`, `stats` | how many bytes of pictures to keep; how many are kept, their bytes, how many were made and dropped, and how many glyphs are bad |
| `again N X BASE T` | a line once, and N times more in scratch memory: how much the calls leave there |
| `inside N X BASE T`, `many N X BASE T` | the same without asking; a line N times, in no scratch memory |
| `within N X BASE T` | a line N times in scratch memory, with no picture of it made before |

After a `text` the library also says which part it may have changed. In a text, `\N;` is the character with the number N. Names that begin with `small.` use only the made fonts and run on every engine.
