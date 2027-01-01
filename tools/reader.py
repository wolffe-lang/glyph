"""A second reader of fonts, written from docs/READING.md. The tests hold the library to it; it shares nothing with it."""
import math
import struct

KNOWN = ("GDEF", "GPOS", "OS/2", "cmap", "glyf", "head", "hhea", "hmtx", "loca", "maxp", "name", "CFF ", "CFF2")
POINTS, PARTS, WORK = 65535, 4096, 4194304


class Fault(Exception):
    def __init__(self, why, table="", at=0):
        super().__init__(f"{why} {table or '-'} {at}")
        self.why, self.table, self.at = why, table, at


def half(n, d):
    return (2 * n + d) // (2 * d)


class Table:
    def __init__(self, name, data, start, size):
        self.name, self.data, self.start, self.size = name, data, start, size

    def take(self, form, at):
        n = struct.calcsize(form)
        if at < 0 or at + n > self.size:
            raise Fault("bad_table", self.name, at)
        return struct.unpack_from(form, self.data, self.start + at)[0]

    def u16(self, at):
        return self.take(">H", at)

    def i16(self, at):
        return self.take(">h", at)

    def u32(self, at):
        return self.take(">I", at)

    def tag(self, at):
        return self.take(">4s", at)


class Glyph:
    """The bytes of one glyph; places count from the start of `glyf`."""

    def __init__(self, table, low, high):
        self.t, self.low, self.high = table, low, high

    def take(self, form, at):
        if at < self.low or at + struct.calcsize(form) > self.high:
            raise Fault("bad_glyph", "glyf", at)
        return struct.unpack_from(form, self.t.data, self.t.start + at)[0]


class Font:
    def __init__(self, data):
        self.data = data
        n = len(data)
        if n < 12:
            raise Fault("not_a_font")
        if data[:4] == b"ttcf":
            raise Fault("collection")
        if data[:4] == b"OTTO":
            raise Fault("cff_outlines")
        if data[:4] not in (b"\0\1\0\0", b"true"):
            raise Fault("not_a_font")
        count = struct.unpack_from(">H", data, 4)[0]
        if 12 + 16 * count > n:
            raise Fault("bad_table", "directory", n)
        found, post = {}, None
        for i in range(count):
            tag, _, at, size = struct.unpack_from(">4sIII", data, 12 + 16 * i)
            name = tag.decode("latin1")
            if name == "post" and post is None:
                post = (at, size)
            if name not in KNOWN:
                continue
            if name in found:
                raise Fault("bad_table", "directory", 12 + 16 * i)
            found[name] = (at, size)
        if "glyf" not in found:
            raise Fault("cff_outlines" if {"CFF ", "CFF2"} & set(found) else "no_outlines")
        t = {}
        for name in ("head", "maxp", "hhea", "hmtx", "cmap", "loca", "glyf"):
            if name not in found:
                raise Fault("missing_table", name)
            at, size = found[name]
            if at + size > n:
                raise Fault("bad_table", name)
            t[name] = Table(name, data, at, size)
        head = t["head"]
        if head.u32(12) != 0x5F0F3CF5:
            raise Fault("bad_value", "head", 12)
        self.em = head.u16(18)
        if not 16 <= self.em <= 16384:
            raise Fault("bad_value", "head", 18)
        long = head.u16(50)
        if long > 1:
            raise Fault("bad_value", "head", 50)
        self.glyphs = t["maxp"].u16(4)
        if self.glyphs == 0:
            raise Fault("bad_value", "maxp", 4)
        hhea = t["hhea"]
        self.ascent, self.descent = hhea.i16(4), hhea.i16(6)
        full = hhea.u16(34)
        self.gap = hhea.i16(8)
        if not 1 <= full <= self.glyphs:
            raise Fault("bad_value", "hhea", 34)
        hmtx = t["hmtx"]
        if 4 * full + 2 * (self.glyphs - full) > hmtx.size:
            raise Fault("bad_table", "hmtx", hmtx.size)
        self.advance = [hmtx.u16(4 * min(g, full - 1)) for g in range(self.glyphs)]
        loca, self.glyf = t["loca"], t["glyf"]
        step = 4 if long else 2
        if (self.glyphs + 1) * step > loca.size:
            raise Fault("bad_table", "loca", loca.size)
        self.place = []
        for g in range(self.glyphs + 1):
            v = loca.u32(4 * g) if long else 2 * loca.u16(2 * g)
            if v > self.glyf.size or self.place and v < self.place[-1]:
                raise Fault("bad_value", "loca", g * step)
            self.place.append(v)
        # Every number that a kerning pair has, for the row about rounding.
        self.values = {0}
        self.read_map(t["cmap"])
        self.dropped = []
        self.marks, self.mark_class, self.mark_sets = {}, {}, []
        self.kern, self.mark = [], []
        self.small = self.tall = self.strike = self.strike_thick = 0
        self.family = ""
        for name, read in (("GDEF", self.read_gdef), ("GPOS", self.read_gpos), ("OS/2", self.read_os2), ("name", self.read_name)):
            if name not in found:
                continue
            at, size = found[name]
            self.work = 0
            try:
                if at + size > n:
                    raise Fault("bad_table", name)
                read(Table(name, data, at, size))
            except Fault:
                self.dropped.append(name)
        self.read_post(post)

    # ---- characters

    def read_map(self, t):
        best = (0, 0, 0)
        for i in range(t.u16(2)):
            platform, encoding, at = t.u16(4 + 8 * i), t.u16(6 + 8 * i), t.u32(8 + 8 * i)
            rank = 0
            if (platform, encoding) == (3, 10):
                rank = 4
            elif platform == 0 and encoding in (4, 6):
                rank = 3
            elif (platform, encoding) == (3, 1):
                rank = 2
            elif platform == 0 and encoding <= 3:
                rank = 1
            if rank > best[0] and t.u16(at) == (12 if rank > 2 else 4):
                best = (rank, at, t.u16(at))
        if best[0] == 0:
            raise Fault("bad_map", "cmap", 0)
        _, at, form = best
        self.runs = []
        last = -1
        if form == 12:
            n = t.u32(at + 12)
            if at + 16 + 12 * n > t.size:
                raise Fault("bad_table", "cmap", t.size)
            for i in range(n):
                p = at + 16 + 12 * i
                a, z, g = t.u32(p), t.u32(p + 4), t.u32(p + 8)
                if a <= last or z < a or z > 0x10FFFF:
                    raise Fault("bad_map", "cmap", p)
                self.runs.append((a, z, lambda c, a=a, g=g: g + c - a))
                last = z
            return
        twice = t.u16(at + 6)
        if twice == 0 or twice % 2:
            raise Fault("bad_map", "cmap", at + 6)
        if at + 16 + 4 * twice > t.size:
            raise Fault("bad_table", "cmap", t.size)
        for p in range(at + 14, at + 14 + twice, 2):
            z, a, move, far = t.u16(p), t.u16(p + twice + 2), t.u16(p + 2 * twice + 2), t.u16(p + 3 * twice + 2)
            if a <= last or z < a:
                raise Fault("bad_map", "cmap", p)

            def one(c, a=a, move=move, far=far, here=p + 3 * twice + 2):
                if far == 0:
                    return (c + move) % 65536
                where = here + far + 2 * (c - a)
                if where + 2 > t.size:
                    return 0
                g = t.u16(where)
                return (g + move) % 65536 if g else 0
            self.runs.append((a, z, one))
            last = z

    def glyph(self, c):
        for a, z, of in self.runs:
            if a <= c <= z:
                g = of(c)
                return g if g < self.glyphs else 0
        return 0

    # ---- tables that may be broken

    def count(self, n):
        self.work += n
        if self.work > WORK:
            raise Fault("too_much")

    def read_os2(self, t):
        if t.u16(0) >= 2:
            self.small, self.tall = t.i16(86), t.i16(88)
        # A table of an older version may end before these, and is sound.
        if t.size >= 30:
            self.strike_thick, self.strike = t.i16(26), t.i16(28)

    def read_post(self, found):
        """The first table of this name, which no font needs: where it is not sound the numbers are 0, and nothing is said."""
        self.under = self.under_thick = 0
        if found and found[0] + found[1] <= len(self.data) and found[1] >= 12:
            self.under, self.under_thick = struct.unpack_from(">hh", self.data, found[0] + 8)

    def measures(self):
        zero = self.glyph(48)
        return (self.em, self.ascent, self.descent, self.gap, self.small, self.tall, self.advance[zero] if zero else 0, self.under, self.under_thick, self.strike, self.strike_thick)

    def read_name(self, t):
        n, store = t.u16(2), t.u16(4)
        best = None
        for i in range(n):
            platform, encoding, language, what, size, at = (t.u16(6 + 12 * i + 2 * k) for k in range(6))
            if what not in (1, 16) or not (platform == 0 or platform == 3 and encoding in (1, 10)):
                continue
            rank = (what != 16, language != 0x409, i)
            if best is None or rank < best[0]:
                best = (rank, store + at, size)
        if best is None:
            return
        _, at, size = best
        units = [t.u16(at + 2 * k) for k in range(size // 2)]
        out, k = "", 0
        while k < len(units):
            u = units[k]
            k += 1
            if 0xD800 <= u < 0xDC00 and k < len(units) and 0xDC00 <= units[k] < 0xE000:
                out += chr(0x10000 + (u - 0xD800 << 10) + units[k] - 0xDC00)
                k += 1
            else:
                out += "\ufffd" if 0xD800 <= u < 0xE000 else chr(u)
        self.family = out

    def coverage(self, t, at):
        """{glyph: its number in the list}"""
        self.count(2 * self.glyphs)
        form, n = t.u16(at), t.u16(at + 2)
        out, last = {}, -1
        if form == 1:
            for i in range(n):
                g = t.u16(at + 4 + 2 * i)
                self.count(1)
                if g <= last:
                    raise Fault("bad_value")
                out[g] = i
                last = g
        elif form == 2:
            sofar = 0
            for i in range(n):
                a, z, index = (t.u16(at + 4 + 6 * i + 2 * k) for k in range(3))
                self.count(1)
                if a <= last or z < a or index != sofar:
                    raise Fault("bad_value")
                out.update((g, sofar + g - a) for g in range(a, z + 1))
                sofar += z - a + 1
                last = z
        else:
            raise Fault("bad_value")
        return out

    def classes(self, t, at):
        self.count(2 * self.glyphs)
        form, out = t.u16(at), {}
        if form == 1:
            first = t.u16(at + 2)
            for i in range(t.u16(at + 4)):
                self.count(1)
                out[first + i] = t.u16(at + 6 + 2 * i)
        elif form == 2:
            last = -1
            for i in range(t.u16(at + 2)):
                a, z, k = (t.u16(at + 4 + 6 * i + 2 * j) for j in range(3))
                self.count(1)
                if a <= last or z < a:
                    raise Fault("bad_value")
                out.update((g, k) for g in range(a, z + 1))
                last = z
        else:
            raise Fault("bad_value")
        return out

    def read_gdef(self, t):
        if t.u16(0) != 1:
            raise Fault("bad_value")
        minor, glyphs, attach = t.u16(2), t.u16(4), t.u16(10)
        sets = t.u16(12) if minor >= 2 else 0
        a = self.classes(t, glyphs) if glyphs else {}
        b = self.classes(t, attach) if attach else {}
        c = []
        if sets:
            if t.u16(sets) != 1:
                raise Fault("bad_value")
            for i in range(t.u16(sets + 2)):
                c.append(self.coverage(t, sets + t.u32(sets + 4 + 4 * i)))
        self.marks, self.mark_class, self.mark_sets = a, b, c

    def read_gpos(self, t):
        if t.u16(0) != 1:
            raise Fault("bad_value")
        features, lookups = t.u16(6), t.u16(8)
        wanted = {"kern": set(), "mark": set()}
        for i in range(t.u16(features)):
            tag = t.tag(features + 2 + 6 * i).decode("latin1")
            where = features + t.u16(features + 6 + 6 * i)
            if tag not in wanted:
                continue
            for k in range(t.u16(where + 2)):
                self.count(1)
                wanted[tag].add(t.u16(where + 4 + 2 * k))
        n = t.u16(lookups)
        if any(i >= n for x in wanted.values() for i in x):
            raise Fault("bad_value")
        kern, mark = [], []
        for i in range(n):
            if i not in wanted["kern"] and i not in wanted["mark"]:
                continue
            at = lookups + t.u16(lookups + 2 + 2 * i)
            kind, flag, m = t.u16(at), t.u16(at + 2), t.u16(at + 4)
            which = t.u16(at + 6 + 2 * m) if flag & 16 else -1
            pairs, marks = [], []
            for k in range(m):
                self.count(1)
                s, real = at + t.u16(at + 6 + 2 * k), kind
                if kind == 9:
                    if t.u16(s) != 1:
                        raise Fault("bad_value")
                    real, s = t.u16(s + 2), s + t.u32(s + 4)
                    if real == 9:
                        raise Fault("bad_value")
                if real == 2 and i in wanted["kern"]:
                    pairs.append(self.read_pairs(t, s))
                if real == 4 and i in wanted["mark"]:
                    marks.append(self.read_marks(t, s))
            if pairs:
                kern.append((flag, which, pairs))
            if marks:
                mark.append(marks)
        self.kern, self.mark = kern, mark

    def read_pairs(self, t, at):
        form = t.u16(at)
        if form not in (1, 2):
            raise Fault("bad_value")
        f1, f2 = t.u16(at + 4), t.u16(at + 6)
        if f1 > 255 or f2 > 255:
            raise Fault("bad_value")
        size = 2 * (f1.bit_count() + f2.bit_count())
        skip = 2 * (f1 & 3).bit_count()

        def value(p):
            v = t.i16(p + skip) if f1 & 4 else 0
            self.values.add(v)
            return v
        cover = self.coverage(t, at + t.u16(at + 2))
        if form == 1:
            n = t.u16(at + 8)
            if n < len(cover):
                raise Fault("bad_value")
            sets = []
            for i in range(len(cover)):
                p = at + t.u16(at + 10 + 2 * i)
                rows, last = {}, -1
                for k in range(t.u16(p)):
                    self.count(1)
                    q = p + 2 + k * (2 + size)
                    g = t.u16(q)
                    if g <= last:
                        raise Fault("bad_value")
                    rows[g] = value(q + 2)
                    last = g
                sets.append(rows)
            return lambda a, b: sets[cover[a]].get(b) if a in cover else None
        one, two = self.classes(t, at + t.u16(at + 8)), self.classes(t, at + t.u16(at + 10))
        rows, across = t.u16(at + 12), t.u16(at + 14)
        self.count(rows * across)
        table = [[value(at + 16 + (r * across + c) * size) for c in range(across)] for r in range(rows)]

        def look(a, b):
            if a not in cover:
                return None
            r, c = one.get(a, 0), two.get(b, 0)
            return table[r][c] if r < rows and c < across else 0
        return look

    def anchor(self, t, at):
        if not 1 <= t.u16(at) <= 3:
            raise Fault("bad_value")
        return t.i16(at + 2), t.i16(at + 4)

    def read_marks(self, t, at):
        if t.u16(at) != 1:
            raise Fault("bad_value")
        marks, bases = self.coverage(t, at + t.u16(at + 2)), self.coverage(t, at + t.u16(at + 4))
        kinds, m, b = t.u16(at + 6), at + t.u16(at + 8), at + t.u16(at + 10)
        ours = []
        for i in range(t.u16(m)):
            self.count(1)
            k = t.u16(m + 2 + 4 * i)
            if k >= kinds:
                raise Fault("bad_value")
            ours.append((k, self.anchor(t, m + t.u16(m + 4 + 4 * i))))
        n = t.u16(b)
        self.count(n * kinds)
        theirs = []
        for i in range(n):
            row = []
            for k in range(kinds):
                far = t.u16(b + 2 + 2 * (i * kinds + k))
                row.append(self.anchor(t, b + far) if far else None)
            theirs.append(row)

        def look(base, mark):
            i, j = marks.get(mark, len(ours)), bases.get(base, len(theirs))
            if i >= len(ours) or j >= len(theirs):
                return None
            kind, (x, y) = ours[i]
            to = theirs[j][kind]
            return (to[0] - x, to[1] - y) if to else None
        return look

    def spot(self, letter, mark):
        """Where a mark's origin goes on a letter. The first rule of a lookup that fits, and the last lookup of several."""
        out = None
        for rules in self.mark:
            out = next((v for r in rules if (v := r(letter, mark)) is not None), out)
        return out

    def unseen(self, flag, which, g):
        """Whether a lookup with these flags passes over a glyph."""
        k = self.marks.get(g, 0)
        if k in (1, 2):
            return bool(flag & (2 * k))
        if k != 3:
            return False
        if flag & 8:
            return True
        if flag & 16:
            return which >= len(self.mark_sets) or g not in self.mark_sets[which]
        return flag >> 8 not in (0, self.mark_class.get(g, 0))

    # ---- outlines

    def outline(self, g):
        """Contours of (x, y, on the curve)."""
        ends, points, parts = [], [], [0]

        def add(g, above):
            low, high = self.place[g], self.place[g + 1]
            if low == high:
                return
            b = Glyph(self.glyf, low, high)
            n = b.take(">h", low)
            p = low + 10
            if n >= 0:
                simple(b, n, p)
                return
            while True:
                flag, part = b.take(">H", p), b.take(">H", p + 2)
                parts[0] += 1
                if parts[0] > PARTS:
                    raise Fault("too_much", "glyf", p + 2)
                if part >= self.glyphs or part in above:
                    raise Fault("bad_glyph", "glyf", p + 2)
                where = p + 4
                form = {(1, 2): "h", (1, 0): "H", (0, 2): "b", (0, 0): "B"}[(flag & 1, flag & 2)]
                wide = 2 if flag & 1 else 1
                one, two = b.take(">" + form, where), b.take(">" + form, where + wide)
                p = where + 2 * wide
                m = [16384, 0, 0, 16384]
                if flag & 8:
                    m[0] = m[3] = b.take(">h", p)
                    p += 2
                elif flag & 0x40:
                    m[0], m[3] = b.take(">h", p), b.take(">h", p + 2)
                    p += 4
                elif flag & 0x80:
                    m = [b.take(">h", p + 2 * k) for k in range(4)]
                    p += 8
                first = len(points)
                add(part, above | {part})
                if m != [16384, 0, 0, 16384]:
                    for k in range(first, len(points)):
                        x, y, on = points[k]
                        points[k] = (half(m[0] * x + m[2] * y, 16384), half(m[1] * x + m[3] * y, 16384), on)
                if flag & 2:
                    if flag & 0x800 and not flag & 0x1000:
                        one = half(one * math.isqrt(m[0] ** 2 + m[1] ** 2), 16384)
                        two = half(two * math.isqrt(m[2] ** 2 + m[3] ** 2), 16384)
                else:
                    if one >= first or first + two >= len(points):
                        raise Fault("bad_glyph", "glyf", where)
                    a, z = points[one], points[first + two]
                    one, two = a[0] - z[0], a[1] - z[1]
                for k in range(first, len(points)):
                    x, y, on = points[k]
                    points[k] = (x + one, y + two, on)
                if any(abs(v) > 8388608 for p_ in points[first:] for v in p_[:2]):
                    raise Fault("bad_glyph", "glyf", where)
                if not flag & 0x20:
                    return

        def simple(b, n, p):
            if n == 0:
                return
            first, last = len(points), -1
            mine = []
            for i in range(n):
                e = b.take(">H", p + 2 * i)
                if e <= last:
                    raise Fault("bad_glyph", "glyf", p + 2 * i)
                mine.append(first + e)
                last = e
            p += 2 * n
            if first + last + 1 > POINTS:
                raise Fault("too_much", "glyf", p)
            p += 2 + b.take(">H", p)
            flags = []
            while len(flags) <= last:
                f = b.take(">B", p)
                times = 1
                if f & 8:
                    times += b.take(">B", p + 1)
                if len(flags) + times > last + 1:
                    raise Fault("bad_glyph", "glyf", p)
                flags += [f] * times
                p += 2 if f & 8 else 1
            axes = []
            for short, same in ((2, 16), (4, 32)):
                v, out = 0, []
                for f in flags:
                    q = p
                    if f & short:
                        d = b.take(">B", p)
                        v += d if f & same else -d
                        p += 1
                    elif not f & same:
                        v += b.take(">h", p)
                        p += 2
                    if not -32768 <= v <= 32767:
                        raise Fault("bad_glyph", "glyf", q)
                    out.append(v)
                axes.append(out)
            points.extend((x, y, f & 1) for x, y, f in zip(*axes, flags))
            ends.extend(mine)

        add(g, frozenset([g]))
        out, a = [], 0
        for e in ends:
            out.append(points[a:e + 1])
            a = e + 1
        return out
