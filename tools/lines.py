"""The tests' own layout of lines, written from docs/LINES.md. It takes the slow and plain way: everything is measured anew."""
from reader import half

SILENT = {0xAD, 0x200B, 0x200C, 0x200D, 0x2060, *range(0xFE00, 0xFE10), *range(0xE0100, 0xE01F0)}
SHOWN = {*range(0x20), *range(0x7F, 0xA0), 0x2028, 0x2029, *range(0x202A, 0x202F), *range(0x2066, 0x206A)}
CLOSE = set(")]}!?,.:;%\u2019\u201d\u00bb\u2026")
ENDS = {"\n", "\r", "\r\n", "\u2028", "\u2029"}


def extends(c):
    """For the characters the tests use, not for all of Unicode."""
    return 0x300 <= c <= 0x36F or c in (0x200C, 0x200D) or 0xFE00 <= c <= 0xFE0F or 0x1F3FB <= c <= 0x1F3FF or 0xE0100 <= c <= 0xE01EF


def picture(c):
    return 0x1F300 <= c <= 0x1FAFF and not 0x1F3FB <= c <= 0x1F3FF


def flag(ch):
    return 0x1F1E6 <= ord(ch) <= 0x1F1FF


def clusters(text):
    out = []
    for ch in text:
        c = ord(ch)
        if out:
            last = out[-1]
            p = ord(last[-1])
            control = p in SHOWN or p in (0xAD, 0x200B, 0x2060)
            joined = p == 0x200D and picture(c) and picture(ord(last[0]))
            if last + ch == "\r\n" or not control and (extends(c) or joined or len(last) == 1 and flag(last) and flag(ch)):
                out[-1] += ch
                continue
        out.append(ch)
    return out


class Face:
    def __init__(self, font, size, even=False):
        self.f, self.s, self.e = font, max(64, min(131072, size)), font.em
        self.digits = {font.glyph(c) for c in range(48, 58)}
        self.room = max(font.advance[g] for g in self.digits) if even else None

    def glyphs(self, text):
        """[(glyph, whether it is a digit to be made even)]"""
        return [(0 if ord(c) in SHOWN else self.f.glyph(ord(c)), self.room is not None and c in "0123456789") for c in text if ord(c) not in SILENT]

    def missing(self, text):
        return sum(g == 0 for g, _ in self.glyphs(text))

    def shape(self, text):
        """[(glyph, x, y, where its room begins)] in units, and the pen at the end."""
        f, pen, out = self.f, 0, []
        seen, base = [None] * len(f.kern), None
        for g, even in self.glyphs(text):
            if even:
                own = f.advance[g]
                at = pen + half(self.room - own, 2)
                out.append((g, at, 0, pen))
                seen, base = [None] * len(f.kern), (g, at)
                pen += self.room
                continue
            for k, (flags, which, rules) in enumerate(f.kern):
                if f.unseen(flags, which, g):
                    continue
                if seen[k] is not None:
                    pen += next((v for r in rules if (v := r(seen[k], g)) is not None), 0)
                seen[k] = g
            if f.marks.get(g) == 3:
                at = f.spot(base[0], g) if base else None
                out.append((g, base[1] + at[0], at[1], pen) if at else (g, pen, 0, pen))
                continue
            out.append((g, pen, 0, pen))
            base = (g, pen)
            pen += f.advance[g]
        return out, pen

    def fits(self, text, width):
        return self.shape(text)[1] * self.s <= width * 64 * self.e

    def place(self, units):
        return half(units * self.s, 64 * self.e)

    def width(self, text):
        return max(0, -(-self.shape(text)[1] * self.s // (64 * self.e)))

    def ascent(self):
        return self.place(self.f.ascent)

    def height(self):
        return max(1, self.place(self.f.ascent - self.f.descent))

    def carets(self, text):
        """[(byte, units)] for each place between clusters."""
        out, sofar = [], ""
        for c in clusters(text):
            before, pen = self.shape(sofar)
            new = self.shape(sofar + c)[0][len(before):]
            first = next((x for g, _, _, x in new if self.f.marks.get(g) != 3), pen)
            out.append((len(sofar.encode()), first))
            sofar += c
        return out + [(len(text.encode()), self.shape(text)[1])]

    def caret(self, text, byte):
        return self.place(max(x for x in self.carets(text) if x[0] <= max(byte, 0))[1])

    def byte(self, text, x):
        best = None
        for at, units in self.carets(text):
            far = abs(units * self.s - x * 64 * self.e)
            if best is None or far <= best[0]:
                best = (far, at)
        return best[1]

    @staticmethod
    def may_end(all_, k):
        """Whether a line may end between clusters k - 1 and k."""
        a, b = all_[k - 1], all_[k]
        if b == " ":
            return False
        if a in (" ", "\u200b"):
            return True
        if b[0] in CLOSE:
            return False
        if a in ("\u2010", "\u2013", "\u2014"):
            return True
        digits = "0123456789"
        return a == "-" and k >= 2 and all_[k - 2] != " " and all_[k - 2][0] not in digits and all_[k - 2] not in ENDS and b[0] not in digits

    def lines(self, text, width, most):
        all_, out, i = clusters(text), [], 0
        size = [0]
        for c in all_:
            size.append(size[-1] + len(c.encode()))

        def add(a, b):
            while b > a and all_[b - 1] == " ":
                b -= 1
            shown = "".join(all_[a:b])
            out.append((size[a], size[b], self.width(shown), self.missing(shown)))
        while True:
            k, may = i, None
            while k < len(all_) and all_[k] not in ENDS:
                if k > i and self.may_end(all_, k):
                    may = k
                if all_[k] != " " and not self.fits("".join(all_[i:k + 1]), width):
                    break
                k += 1
            if k == len(all_):
                add(i, k)
                break
            if all_[k] in ENDS:
                add(i, k)
                i = k + 1
                continue
            end = may if may is not None else max(k, i + 1)
            while end < len(all_) and all_[end] == " ":
                end += 1
            add(i, end)
            i = end
            if i == len(all_):
                break
            if all_[i] in ENDS:
                i += 1
        return out[:most] if most > 0 else out

    def shorten(self, text, width, middle):
        if self.fits(text, width):
            return text
        sign = "\u2026" if self.f.glyph(0x2026) else "..."
        all_ = clusters(text)
        if not self.fits(sign, width):
            return ""
        if not middle:
            for k in range(len(all_) - 1, 0, -1):
                if all_[k - 1] != " " and self.fits("".join(all_[:k]) + sign, width):
                    return "".join(all_[:k]) + sign
            return sign
        a, z = "", ""
        i, j = 0, len(all_)
        while i < j:
            left = (a + all_[i], z, i + 1, j)
            right = (a, all_[j - 1] + z, i, j - 1)
            order = (left, right) if self.shape(a)[1] <= self.shape(z)[1] else (right, left)
            grown = next((x for x in order if self.fits(x[0] + sign + x[1], width)), None)
            if grown is None:
                break
            a, z, i, j = grown
        return a + sign + z


def moves(font, size, text, before=0):
    """What each character moves the pen by, in 1/65536 pixel: its kerning rounded, and then its advance rounded."""
    size = max(64, min(131072, size))

    def one(units):
        return half(units * size * 1024, font.em)

    def glyph(c):
        return 0 if c in SHOWN else font.glyph(c)
    seen, out = [None] * len(font.kern), []
    if 0 < before <= 0x10FFFF and before not in SILENT and font.marks.get(g := glyph(before)) != 3:
        seen = [None if font.unseen(flags, which, g) else g for flags, which, _ in font.kern]
    for c in map(ord, text):
        if c in SILENT:
            out.append(0)
            continue
        g, kerning = glyph(c), 0
        for k, (flags, which, rules) in enumerate(font.kern):
            if not font.unseen(flags, which, g):
                if seen[k] is not None:
                    kerning += next((v for r in rules if (v := r(seen[k], g)) is not None), 0)
                seen[k] = g
        out.append(one(kerning) + (0 if font.marks.get(g) == 3 else one(font.advance[g])))
    return out


def pieces(data):
    """[(character, how many bytes it has)], with U+FFFD for each longest piece that only begins one, and for each other byte."""
    out, at = [], 0
    while at < len(data):
        part = data[at:at + 4]
        try:
            ch = part.decode()[0]
            n = len(ch.encode())
        except UnicodeDecodeError as e:
            ch = part[:e.start].decode()[0] if e.start else "\ufffd"
            n = len(ch.encode()) if e.start else e.end
        out.append((ch, n))
        at += n
    return out


def part_of(data, a, z):
    """A part of some bytes: its first byte, and its characters with their lengths. What lies outside of the list is left out."""
    a = min(max(a, 0), len(data))
    return a, pieces(data[a:max(a, min(z, len(data)))])


def width_of(font, size, data, a, z, before):
    return sum(moves(font, size, "".join(c for c, _ in part_of(data, a, z)[1]), before))


def reach(font, size, data, a, z, before, room, most):
    """(to, wide, more)"""
    a, got = part_of(data, a, z)
    text = "".join(c for c, _ in got)
    each, most = moves(font, size, text, before), max(most, 1)

    def taken(counts, one_at_least):
        i = to = wide = 0
        for n in counts:
            long, w = sum(x for _, x in got[i:i + n]), sum(each[i:i + n])
            if i > 0 or not one_at_least:
                if to + long > most:
                    return to, wide, True
                if wide + w > room:
                    return to, wide, False
            i, to, wide = i + n, to + long, wide + w
        return to, wide, False
    to, wide, more = taken([len(c) for c in clusters(text)], False)
    if more and to == 0:
        to, wide, more = taken([1] * len(text), True)
    return a + to, wide, more


def cuts(font, data):
    """[(place, the last character before it that is no mark and takes room, or 0, whether the parts must add up there)] for each cluster of some bytes."""
    got = pieces(data)
    out, at, i, last = [], 0, 0, 0

    def mark(c):
        return ord(c) not in SILENT and ord(c) not in SHOWN and font.marks.get(font.glyph(ord(c))) == 3
    for cluster in clusters("".join(c for c, _ in got)):
        # The nearest on both sides that have a glyph.
        behind = next((c for c, _ in reversed(got[:i]) if ord(c) not in SILENT), "A")
        ahead = next((c for c, _ in got[i:] if ord(c) not in SILENT), "A")
        out.append((at, last, not mark(behind) and not mark(ahead)))
        for c, n in got[i:i + len(cluster)]:
            at += n
            if ord(c) not in SILENT and not mark(c):
                last = ord(c)
        i += len(cluster)
    return out + [(at, last, True)]
