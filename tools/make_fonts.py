"""Makes the fonts the rows read. Their few shapes are our own: a square, a round, a wedge, an accent.

    python3 -I tools/make_fonts.py DIR      write them all, sound and forged, and list them

`sound()` gives the good ones. `forged()` gives files with one fault each and the answer docs/READING.md demands for it, worked
out by hand here, so that two readers with the same mistake cannot agree on it.
"""
import struct
import sys
from pathlib import Path


def u16(*v):
    return b"".join(struct.pack(">H", x & 0xFFFF) for x in v)


def u32(*v):
    return b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in v)


def even(b):
    return b + b"\0" * (len(b) % 2)


# ---- glyphs

def simple(contours, wide=False, instructions=b""):
    """Contours of (x, y, on). `wide` writes every coordinate in two bytes, and never repeats a flag."""
    points = [p for c in contours for p in c]
    ends, n = [], -1
    for c in contours:
        n += len(c)
        ends.append(n)
    flags, xs, ys, px, py = [], b"", b"", 0, 0
    for x, y, on in points:
        f = 1 if on else 0
        for d, short, same in ((x - px, 2, 16), (y - py, 4, 32)):
            part = b""
            if d == 0 and not wide:
                f |= same
            elif abs(d) < 256 and not wide:
                f |= short | (same if d > 0 else 0)
                part = bytes([abs(d)])
            else:
                part = u16(d)
            if short == 2:
                xs += part
            else:
                ys += part
        flags.append(f)
        px, py = x, y
    packed, i = b"", 0
    while i < len(flags):
        k = i
        while k + 1 < len(flags) and flags[k + 1] == flags[i] and k - i < 255 and not wide:
            k += 1
        packed += bytes([flags[i] | 8, k - i]) if k > i else bytes([flags[i]])
        i = k + 1
    x = [p[0] for p in points] or [0]
    y = [p[1] for p in points] or [0]
    return even(u16(len(contours), min(x), min(y), max(x), max(y)) + u16(*ends) + u16(len(instructions)) + instructions + packed + xs + ys)


def part(glyph, x, y, scale=None, points=False, flags=0, small=False):
    f = flags | (0 if points else 2) | (0 if small else 1)
    numbers = b""
    if scale is not None:
        f |= {1: 8, 2: 0x40, 4: 0x80}[len(scale)]
        numbers = u16(*(round(s * 16384) for s in scale))
    where = struct.pack(">BB" if points else ">bb", x, y) if small else u16(x, y)
    return f, u16(glyph) + where + numbers


def parts(*list_):
    out = u16(-1, 0, 0, 0, 0)
    for i, (f, rest) in enumerate(list_):
        out += u16(f | (0x20 if i + 1 < len(list_) else 0)) + rest
    return even(out)


def square(x, y, side):
    return [(x, y, 1), (x, y + side, 1), (x + side, y + side, 1), (x + side, y, 1)]


ROUND = [(300, 0, 1), (100, 0, 0), (100, 200, 1), (100, 400, 0), (300, 400, 1), (500, 400, 0), (500, 200, 1), (500, 0, 0)]
SOFT = [(100, 0, 0), (100, 500, 0), (600, 500, 0), (600, 0, 0)]
WEDGE = [(0, 0, 1), (250, 700, 1), (500, 0, 1)]

# number: (advance, bytes). The order is the glyph's number.
GLYPHS = [
    (600, simple([square(50, 0, 500), square(100, 50, 400)[::-1]])),    # 0, the missing glyph
    (620, simple([WEDGE])),                                              # 1 A
    (600, simple([ROUND, [(300, 100, 1), (400, 200, 0), (300, 300, 1), (200, 200, 0)]])),   # 2 o
    (700, simple([SOFT])),                                               # 3 c: no point on the curve
    (560, simple([WEDGE], wide=True, instructions=b"\x4f\x4f\x4f")),     # 4 v
    (0, simple([[(-150, 520, 1), (-50, 640, 1), (-20, 520, 1)]])),       # 5 the accent
    (620, parts(part(1, 0, 0, flags=0x200), part(5, 335, 200))),         # 6 A with it
    (300, parts(part(2, 10, 20, scale=(0.5,)), part(18, 300, 0, scale=(0.5,)))),   # 7 one scale; some places fall on halves, some of them below 0
    (600, parts(part(2, 10, -20, scale=(0.75, 1.25)))),                  # 8 two
    (600, parts(part(2, 300, 0, scale=(0.6, 0.8, -0.8, 0.6)))),          # 9 turned
    (620, parts(part(6, 5, 5, small=True), part(7, 300, 0))),            # 10 parts of parts
    (700, parts(part(1, 0, 0), part(4, 2, 0, points=True))),             # 11 set point on point
    (600, parts(part(2, 100, 100, scale=(0.5, 0.25), flags=0x800))),     # 12 the offset scales too
    (400, simple([[(10, 10, 1)], square(0, 0, 100)])),                   # 13 a contour of one point
    (400, simple([square(50, 250, 100)])),                               # 14 hyphen
    (250, b""),                                                          # 15 space
    (900, simple([square(100, 0, 100), square(400, 0, 100), square(700, 0, 100)])),   # 16 ellipsis
    (500, simple([[(0, 0, 1), (32767, 0, 1), (32767, 32767, 1)]])),      # 17 as large as can be
    (0, simple([square(-401, 601, 90)])),                                # 18 a second accent
    (200, simple([square(50, 0, 100)])),                                 # 19 full stop
]
LETTERS = {0x20: 15, 0x2D: 14, 0x2E: 19, 0x41: 1, 0x42: 2, 0x43: 3, 0x56: 4, 0x61: 2, 0x62: 7, 0x63: 3, 0x64: 8, 0x65: 9, 0x66: 10,
           0x67: 11, 0x68: 12, 0x69: 13, 0x76: 4, 0xC1: 6, 0x301: 5, 0x308: 18, 0x2026: 16, 0x3A9: 17}

# ---- tables


def head(em=1000, form=1, magic=0x5F0F3CF5):
    return u16(1, 0, 1, 0) + u32(0, magic) + u16(3, em) + bytes(16) + u16(-400, 0, 700, 700, 0, 8, 2, form, 0)


def hhea(full, ascent=800, descent=-200, gap=0):
    return u16(1, 0, ascent, descent, gap, 1000) + bytes(22) + u16(full)


def runs(letters):
    out = []
    for c in sorted(letters):
        g = letters[c]
        if out and c == out[-1][1] + 1 and g == out[-1][2] + c - out[-1][0]:
            out[-1][1] = c
        else:
            out.append([c, c, g])
    return out


def map4(letters):
    """Runs of rising glyphs by their distance; the capitals by a list, to use that form as well."""
    listed = [c for c in range(0x41, 0x44)]
    segments = [(a, z, (g - a) & 0xFFFF, None) for a, z, g in runs({c: g for c, g in letters.items() if c not in listed and c < 0xFFFF})]
    segments.append((listed[0], listed[-1], 0xFFFF, [letters[c] + 1 if c in letters else 0 for c in listed]))
    segments = sorted(segments) + [(0xFFFF, 0xFFFF, 1, None)]
    n, far, tail = len(segments), [], b""
    for i, (_, _, _, own) in enumerate(segments):
        far.append(0 if own is None else 2 * (n - i) + len(tail))
        tail += b"" if own is None else u16(*own)
    body = u16(2 * n, 0, 0, 0) + u16(*(s[1] for s in segments), 0) + u16(*(s[0] for s in segments)) + u16(*(s[2] for s in segments)) + u16(*far) + tail
    return u16(4, len(body) + 6, 0) + body


def map12(letters):
    r = runs(letters)
    return u16(12, 0) + u32(16 + 12 * len(r), 0, len(r)) + b"".join(u32(*x) for x in r)


def cmap(*tables):
    out, at = u16(0, len(tables)), 4 + 8 * len(tables)
    for platform, encoding, body in tables:
        out += u16(platform, encoding) + u32(at)
        at += len(body)
    return out + b"".join(x[2] for x in tables)


def os2(small=500, tall=700, version=4):
    return u16(version) + bytes(84) + u16(small, tall) + bytes(6)


def name(text="Made Sans"):
    body = text.encode("utf-16-be")
    return u16(0, 2, 30, 3, 1, 0x409, 1, len(body), 0, 3, 1, 0x409, 4, len(body), 0) + body


def coverage(glyphs, ranges=False):
    if not ranges:
        return u16(1, len(glyphs), *glyphs)
    out, k = b"", 0
    for a, z, _ in (r := runs({g: g for g in glyphs})):
        out += u16(a, z, k)
        k += z - a + 1
    return u16(2, len(r)) + out


def classes(of, listed=False):
    if listed:
        a, z = min(of), max(of)
        return u16(1, a, z - a + 1, *(of.get(g, 0) for g in range(a, z + 1)))
    return u16(2, len(of), *(v for g in sorted(of) for v in (g, g, of[g])))


def packed(fixed, *bodies):
    """A header whose last words are the offsets of the bodies that follow it."""
    at, offsets, out = len(fixed) + 2 * len(bodies), [], b""
    for b in bodies:
        offsets.append(at + len(out))
        out += b
    return fixed + u16(*offsets) + out


def pairs1(sets, f1=4, f2=0):
    """{first: {second: value}}"""
    bodies = [u16(len(s)) + b"".join(u16(g) + b"".join(u16(v if bit == 4 else 77) for f in (f1, f2) for bit in (1, 2, 4, 8) if f & bit) for g, v in sorted(s.items()))
              for _, s in sorted(sets.items())]
    cover = coverage(sorted(sets))
    first = 10 + 2 * len(bodies)
    offsets, at = [], first + len(cover)
    for b in bodies:
        offsets.append(at)
        at += len(b)
    return u16(1, first, f1, f2, len(bodies), *offsets) + cover + b"".join(bodies)


def pairs2(cover, one, two, matrix):
    a, b, c = coverage(cover, ranges=True), classes(one), classes(two, listed=True)
    cells = u16(*(v for row in matrix for v in row))
    at = 16 + len(cells)
    return u16(2, at, 4, 0, at + len(a), at + len(a) + len(b), len(matrix), len(matrix[0])) + cells + a + b + c


def anchor(x, y):
    return u16(1, x, y)


def marks(mine, theirs, kinds):
    """{mark: (class, x, y)}, {base: [(x, y) or None for each class]}"""
    a, b = coverage(sorted(mine)), coverage(sorted(theirs))
    m, spots = u16(len(mine)), b""
    for _, (k, x, y) in sorted(mine.items()):
        m += u16(k, 2 + 4 * len(mine) + len(spots))
        spots += anchor(x, y)
    m += spots
    t, spots = u16(len(theirs)), b""
    for _, row in sorted(theirs.items()):
        for p in row:
            t += u16(2 + 2 * kinds * len(theirs) + len(spots) if p else 0)
            spots += anchor(*p) if p else b""
    t += spots
    return u16(1, 12, 12 + len(a), kinds, 12 + len(a) + len(b), 12 + len(a) + len(b) + len(m)) + a + b + m + t


def lookup(kind, flag, *tables, set_=None):
    at = 6 + 2 * len(tables) + (2 if set_ is not None else 0)
    offsets, body = [], b""
    for t in tables:
        offsets.append(at + len(body))
        body += t
    return u16(kind, flag, len(tables), *offsets) + (u16(set_) if set_ is not None else b"") + body


def extension(kind, table):
    return u16(1, kind) + u32(8) + table


def gpos(features, lookups):
    """[(name, [lookup numbers])], [lookup bytes]"""
    at, records, tail = 2 + 6 * len(features), b"", b""
    for tag, numbers in features:
        records += tag.encode() + u16(at + len(tail))
        tail += u16(0, len(numbers), *numbers)
    flist = u16(len(features)) + records + tail
    llist = packed(u16(len(lookups)), *lookups)
    scripts = u16(0)
    return u16(1, 0, 10, 12, 12 + len(flist)) + scripts + flist + llist


def gdef(of, sets=()):
    a = classes(of)
    if not sets:
        return u16(1, 0, 12, 0, 0, 0) + a
    s, at = u16(1, len(sets)), 4 + 4 * len(sets)
    body = b""
    for x in sets:
        s += u32(at + len(body))
        body += coverage(x)
    return u16(1, 2, 14, 0, 0, 0, 14 + len(a)) + a + s + body


def outlines(glyphs, long=True):
    places, body = [0], b""
    for _, b in glyphs:
        body += b
        places.append(len(body))
    return (u32(*places) if long else u16(*(p // 2 for p in places))), body


KERN1 = pairs1({1: {4: -80, 3: 25}, 4: {1: -90}})
KERN2 = pairs2([1, 2, 3, 4], {2: 1, 3: 1, 4: 2}, {1: 1, 2: 2, 3: 2}, [[0, -10, -20], [0, 0, 5], [0, -999, -45]])
KERN3 = pairs1({2: {14: -30}}, f1=0x000F, f2=0x0004)
MARKS = marks({5: (0, -100, 500), 18: (1, -355, 600)}, {1: [(250, 700), (250, 720)], 2: [(300, 400), None]}, 2)
GPOS = gpos([("cpsp", [0]), ("kern", [1, 2]), ("mark", [3]), ("mkmk", [4])],
            [lookup(1, 0), lookup(2, 0, KERN1, KERN2), lookup(9, 16, extension(2, KERN3), set_=0), lookup(4, 0, MARKS), lookup(6, 0)])
GDEF = gdef({1: 1, 2: 1, 5: 3, 18: 3}, sets=[[5]])


def tables(**change):
    loca, glyf = outlines(GLYPHS)
    t = {"GDEF": GDEF, "GPOS": GPOS, "OS/2": os2(), "cmap": cmap((3, 1, map4(LETTERS))), "glyf": glyf, "head": head(), "hhea": hhea(len(GLYPHS)),
         "hmtx": b"".join(u16(a, 0) for a, _ in GLYPHS), "loca": loca, "maxp": u32(0x00010000) + u16(len(GLYPHS)) + bytes(26), "name": name(), "xtra": b"not ours"}
    for k, v in change.items():
        k = {"os2": "OS/2"}.get(k, k)
        t.pop(k) if v is None else t.__setitem__(k, v)
    return t


def file(t, signature=b"\0\1\0\0", records=None):
    """`records` may change {name: (offset, length)} after the layout."""
    at, body, out = 12 + 16 * len(t), b"", b""
    for k in sorted(t):
        o, n = at + len(body), len(t[k])
        if records and k in records:
            o, n = records[k](o, n)
        out += k.encode("latin1") + u32(0, o, n)
        body += t[k] + b"\0" * (-len(t[k]) % 4)
    return signature + u16(len(t), 0, 0, 0) + out + body


def glyphs_with(changes, long=True):
    """The fonts' glyphs with some replaced: the tables that change."""
    g = [(a, changes.get(i, b)) for i, (a, b) in enumerate(GLYPHS)]
    loca, glyf = outlines(g, long)
    return {"loca": loca, "glyf": glyf}


def sound():
    short, body = outlines(GLYPHS, long=False)
    far = LETTERS | {0x1F600: 2, 0x1F601: 3, 0x10FFFF: 4, 0xFFFF: 1}
    few = 12
    metrics = b"".join(u16(a, 0) for a, _ in GLYPHS[:few]) + u16(*[0] * (len(GLYPHS) - few))
    return {
        "plain": file(tables()),
        "far": file(tables(cmap=cmap((0, 3, map4({0x41: 2})), (3, 1, map4({0x41: 3})), (3, 10, map12(far))), loca=short, glyf=body, head=head(em=2048, form=0),
                           hhea=hhea(few), hmtx=metrics, os2=os2(1118, 1490), GPOS=None, GDEF=None), signature=b"true"),
        "bare": file(tables(GPOS=None, GDEF=None, os2=None, name=None, xtra=None, cmap=cmap((0, 3, map4(LETTERS))))),
        # Digits of uneven width, two of them kerned.
        "digits": file(tables(cmap=cmap((3, 1, map4(LETTERS | {0x30 + i: (1, 4, 2, 7, 8, 9, 13, 14, 19, 3)[i] for i in range(10)}))))),
        "old": file(tables(os2=os2(version=1), name=name("Ünï \U0001F600"))),
    }


def counted():
    """Digits of which two are accents, by what the font says of them. One of those has a place on the A."""
    of = (2, 5, 18, 7, 8, 9, 13, 14, 19, 3)
    return file(tables(cmap=cmap((3, 1, map4(LETTERS | {0x30 + i: g for i, g in enumerate(of)})))))


def heaped():
    """Kerning at its limits: three lookups that each move a pair as far as a number of 16 bits goes, in Latin, Greek and Cyrillic letters. In the
    fourth lookup the a is of class 65,535, for which there is no row: the pair is as far apart as without it, and the rule after it is not asked."""
    far = lookup(2, 0, pairs1({1: {4: -32768}, 4: {1: 32767}, 17: {17: -32768}}))
    last = lookup(2, 0, pairs2([1, 2, 3, 4], {2: 65535, 3: 1}, {2: 1, 3: 65535, 4: 1}, [[0, -10], [0, 40]]), pairs1({2: {3: -100, 4: -100}, 3: {2: -7}}))
    more = {0x391: 1, 0x3B1: 2, 0x3A9: 17, 0x410: 1, 0x412: 4, 0x430: 2, 0x441: 3, 0x4E2D: 3, 0x4E2E: 2}
    return file(tables(GPOS=gpos([("kern", [0, 1, 2, 3])], [far, far, far, last]), cmap=cmap((3, 1, map4(LETTERS | more)))))


def post(under=-111, thick=47):
    return u32(0x00030000, 0) + u16(under, thick) + bytes(20)


def ruled(under=-111, thick=47, gap=57, strike=311, strike_thick=43, **change):
    """A font that says all of its heights, each another number. Its 0 is 300 units wide."""
    lines = os2(507, 709)
    t = {"hhea": hhea(len(GLYPHS), 801, -203, gap), "os2": lines[:26] + u16(strike_thick, strike) + lines[30:], "post": post(under, thick), "cmap": cmap((3, 1, map4(LETTERS | {0x30: 7})))}
    return tables(**(t | change))


def ruled_oddly():
    """The same with one thing another way, {name: font}. What each must answer is worked out in tools/check-rows."""
    fine, lines = ruled(), ruled()["OS/2"]
    out = {f"ruled-short-{n}": file(fine | {"post": post()[:n]}) for n in (0, 10, 11, 12)}
    out |= {f"ruled-os2-{v}": file(fine | {"OS/2": u16(v) + lines[2:78]}) for v in (0, 1)}
    return out | {"ruled-below": file(ruled(111, -47, -57, -311, -43)), "ruled-no-post": file({k: v for k, v in fine.items() if k != "post"}), "ruled-no-os2": file(ruled(os2=None)),
                  "ruled-os2-29": file(fine | {"OS/2": u16(1) + lines[2:29]}), "ruled-far": file(fine, records={"post": lambda o, n: (o, 1 << 24)}),
                  "ruled-twice": file(fine | {"posu": post(5, 6)}).replace(b"posu", b"post"), "ruled-no-zero": file(ruled(cmap=cmap((3, 1, map4(LETTERS)))))}


def ruled_badly():
    """[(name, font, what was read of its lines)]: what is broken is not read, and the rest is."""
    fine = ruled()
    return [("ruled-post-far", file(fine, records={"post": lambda o, n: (0xFFFFFFF0, n)}), "lines 0 0: 57 0 0 311 43"),
            ("ruled-post-claims", file(fine, records={"post": lambda o, n: (o, 0xFFFFFFFF)}), "lines 0 0: 57 0 0 311 43"),
            # Too short for the heights of letters, which its version promises: all of the table is dropped.
            ("ruled-os2-short", file(fine | {"OS/2": fine["OS/2"][:88]}), "lines 0 0: 57 -111 47 0 0"),
            ("ruled-at-limits", file(ruled(-32768, 32767, -32768, 32767, -32768)), "lines 0 0: -32768 -32768 32767 32767 -32768")]


def worked():
    """The font of the widths that tools/check-rows has worked out by hand: an a 500 units wide, a b of 600 and a c of 620. A b stands 50 closer behind an
    a and 30 closer behind a c."""
    glyphs = [GLYPHS[0], (500, GLYPHS[1][1]), (600, GLYPHS[2][1]), (620, GLYPHS[3][1])]
    loca, glyf = outlines(glyphs)
    return file(tables(loca=loca, glyf=glyf, maxp=u32(0x00010000) + u16(len(glyphs)), hhea=hhea(len(glyphs)), cmap=cmap((3, 1, map4({0x61: 1, 0x62: 2, 0x63: 3}))),
                       hmtx=b"".join(u16(a, 0) for a, _ in glyphs), GPOS=gpos([("kern", [0])], [lookup(2, 0, pairs1({1: {2: -50}, 3: {2: -30}}))]), GDEF=None))


def sunk():
    """An a of no width, in the smallest em there is, that three kerning lookups each put 32,768 units closer behind an a."""
    glyphs = [GLYPHS[0], (0, GLYPHS[1][1])]
    loca, glyf = outlines(glyphs)
    closer = lookup(2, 0, pairs1({1: {1: -32768}}))
    return file(tables(head=head(em=16), loca=loca, glyf=glyf, maxp=u32(0x00010000) + u16(len(glyphs)), hhea=hhea(len(glyphs)), cmap=cmap((3, 1, map4({0x61: 1}))),
                       hmtx=b"".join(u16(a, 0) for a, _ in glyphs), GPOS=gpos([("kern", [0, 1, 2])], [closer, closer, closer]), GDEF=None))


def pressed():
    """The made font with one kerning lookup, which sees marks: a V stands 40 closer behind the accent."""
    return file(tables(GPOS=gpos([("kern", [0])], [lookup(2, 0, pairs1({5: {4: -40}}))])))


def broad():
    """Letters as wide as a number of 16 bits goes, in the smallest em there is: a is 65,535 units, b 65,534 and, behind an a, 32,768 closer."""
    glyphs = [GLYPHS[0], (65535, GLYPHS[1][1]), (65534, GLYPHS[2][1])]
    loca, glyf = outlines(glyphs)
    return file(tables(head=head(em=16), loca=loca, glyf=glyf, maxp=u32(0x00010000) + u16(len(glyphs)), hhea=hhea(len(glyphs)), cmap=cmap((3, 1, map4({0x61: 1, 0x62: 2}))),
                       hmtx=b"".join(u16(a, 0) for a, _ in glyphs), GPOS=gpos([("kern", [0])], [lookup(2, 0, pairs1({1: {2: -32768}}))]), GDEF=None))


def large():
    """A square of 32,767 units at A; the same with an advance of 1 at U+2500, so that a cell stretches it 32,767 times; half a cell at U+2501
    and U+2592; and a line of 32,767 by 1 at the hyphen."""
    huge = simple([square(0, 0, 32767)])
    glyphs = [GLYPHS[0], (1000, huge), (1, huge), (500, simple([square(0, -200, 250)])),
              (1000, simple([[(0, 0, 1), (0, 1, 1), (32767, 1, 1), (32767, 0, 1)]]))]
    loca, glyf = outlines(glyphs)
    letters = {0x2D: 4, 0x30: 3, 0x41: 1, 0x2500: 2, 0x2501: 3, 0x2592: 3}
    return file(tables(loca=loca, glyf=glyf, maxp=u32(0x00010000) + u16(len(glyphs)), hhea=hhea(len(glyphs)), cmap=cmap((3, 1, map4(letters))),
                       hmtx=b"".join(u16(a, 0) for a, _ in glyphs), GPOS=None, GDEF=None))


def wide(count=60000):
    """The made font with so many glyphs, all but its own without an outline and in no list of characters."""
    more = count - len(GLYPHS)
    loca, glyf = outlines(GLYPHS)
    last = loca[-4:]
    return file(tables(loca=loca + last * more, glyf=glyf, maxp=u32(0x00010000) + u16(count), hmtx=b"".join(u16(a, 0) for a, _ in GLYPHS) + u16(0) * more))


def narrow(size):
    """The made font with its own 20 glyphs, in a file of this many bytes."""
    room = size - len(file(tables(xtra=b"")))
    out = file(tables(xtra=bytes(room)))
    assert room > 0 and len(out) == size
    return out


WOVEN = "AVBovabcdefgh-. \u2026\u0301\u0308017\u2500\u2501\u2588\u2592"


def woven(r):
    """A font whose tables are all in order and whose contents are as odd as they may be, which random damage hardly ever makes: `r` is a random.Random.

    - Glyphs made of parts of parts: chains of up to 60, trees, rings and loose heaps; scaled by up to 2 and down to nothing, turned over, moved as
      far as a number goes, and hung on points that are there or not.
    - Contours of no curve point, of one point, of points that lie on each other; glyphs of no contour.
    - Advances of nothing and of 65,535; an ascent below the descent; heights of letters that are equal, the wrong way round or below 0.
    - Several kerning lookups that pass over marks, letters or nothing, with the largest values both ways, and accents hung far away.
    """
    em = r.choice((16, 33, 100, 1000, 1000, 1000, 2048, 16384))
    plan = r.choice(("heap",) * 6 + ("chain",) * 3 + ("tree",) * 2 + ("doubling",))
    count = 60 if plan == "doubling" else r.randrange(5, 40)
    if plan == "tree":
        count = 40 if r.random() < 0.05 else 8
    span = r.choice((em, em, 3 * em, 16383))
    numbers = (0, 0, 1, -1, em, -em, 127, -128, 32767, -32768)

    def shape():
        contours = []
        for _ in range(r.choice((0, 1, 1, 1, 2, 3))):
            on = r.choice((0, 0.5, 0.8, 1))
            points = [(r.randint(-span // 4, span), r.randint(-span // 4, span), int(r.random() < on)) for _ in range(r.choice((1, 2, 3, 3, 4, 5, 8)))]
            contours.append(points + points[:1] if r.random() < 0.1 else points)
        return simple(contours, wide=r.random() < 0.3)

    def piece(i):
        to = i + 1 if plan != "heap" else r.randrange(i + 1, count)
        if r.random() < 0.004:
            to = r.choice((i, max(1, i - 1), count, 65535))
        near2 = 32767 / 16384
        one = (lambda: r.choice((near2, -2))) if plan == "doubling" else (lambda: r.choice((near2, -2, 1, -1, 0, 0.5, 1 / 16384, r.uniform(-2, 1.99))))
        scale = None if plan != "doubling" and r.random() < 0.4 else tuple(one() for _ in range(1 if plan == "doubling" else r.choice((1, 2, 4))))
        flags = r.choice((0, 0, 0x800, 0x1000, 0x1800, 0x204, 0x410))
        if plan != "doubling" and r.random() < 0.05:
            return part(to, r.randrange(4), r.randrange(3), scale=scale, points=True, flags=flags, small=r.random() < 0.5)
        if r.random() < 0.3:
            return part(to, r.randint(-128, 127), r.randint(-128, 127), scale=scale, flags=flags, small=True)
        far = r.choice((0, 0, 0, 1)) if plan == "doubling" else 1
        return part(to, far * r.choice((*numbers, r.randint(-em, em))), far * r.choice((*numbers, r.randint(-em, em))), scale=scale, flags=flags)
    glyphs = []
    for i in range(count):
        made = 0 < i < count - 1 and r.random() < (0.5 if plan == "heap" else 0.99)
        pieces = 2 if plan == "tree" else 1 if plan in ("chain", "doubling") else r.randrange(1, 4)
        body = parts(*(piece(i) for _ in range(pieces))) if made else shape()
        glyphs.append((r.choice((0, 1, em // 2, em // 2, em, r.randrange(2 * em), 65535 if r.random() < 0.2 else em)), body))
    loca, glyf = outlines(glyphs)
    letters = {ord(c): r.randrange(count) if r.random() < 0.8 else min(1, count - 1) for c in WOVEN}
    small, tall = r.choice(((em // 2, em * 7 // 10),) * 4 + ((em, em), (em, em // 2), (-em, em), (1, 2), (0, 0), (32767, 32767), (em // 2, 32767)))
    ascent, descent = r.choice(((em * 4 // 5, -em // 5),) * 4 + ((0, 0), (5, 5), (-em, em), (32767, -32768), (1, 0)))
    those = range(1, count)
    sort = {g: r.choice((1, 1, 1, 2, 3)) for g in those if r.random() < 0.9} or {1: 1}
    some = lambda n: sorted(r.sample(those, min(len(those), n)))
    value = lambda: r.choice((0, -em // 10, em // 10, -em, -32768, 32767, r.randint(-em, em)))
    lookups = []
    for _ in range(r.randrange(0, 4)):
        rules = []
        for _ in range(r.randrange(1, 3)):
            if r.random() < 0.5:
                rules.append(pairs1({a: {b: value() for b in some(5)} for a in some(6)}))
            else:
                rules.append(pairs2(some(9), {g: r.randrange(3) for g in some(9)}, {g: r.randrange(3) for g in some(9)}, [[value() for _ in range(3)] for _ in range(3)]))
        flag = r.choice((0, 0, 2, 4, 8, 8, 16))
        lookups.append(lookup(2, flag, *rules, set_=0 if flag == 16 else None))
    kerns = list(range(len(lookups)))
    accents = [g for g in sort if sort[g] == 3]
    others = [g for g in those if g not in accents]
    if accents and others:
        spot = lambda: (r.choice((*numbers, r.randint(-em, em))), r.choice((*numbers, r.randint(-em, em))))
        lookups.append(lookup(4, 0, marks({g: (r.randrange(2), *spot()) for g in accents}, {g: [spot() if r.random() < 0.9 else None for _ in range(2)] for g in others}, 2)))
    features = ([("kern", kerns)] if kerns else []) + ([("mark", [len(lookups) - 1])] if len(lookups) > len(kerns) else [])
    return file(tables(loca=loca, glyf=glyf, maxp=u32(0x00010000) + u16(count), head=head(em=em), hhea=hhea(count, ascent, descent), cmap=cmap((3, 1, map4(letters))),
                       hmtx=b"".join(u16(a, 0) for a, _ in glyphs), os2=os2(small, tall), GPOS=gpos(features, lookups) if lookups else None,
                       GDEF=gdef(sort, sets=[accents or [1]])))


def forged():
    """name: (file, the answer to `font`, or to `outline N` when that is what is wrong)"""
    out = {}

    def put(name_, data, answer):
        out[name_] = (data, answer)
    t = tables()
    good = file(t)
    n = len(GLYPHS)
    put("empty", b"", "fault not_a_font - 0")
    put("eleven", good[:11], "fault not_a_font - 0")
    put("text", b"This is not a font at all", "fault not_a_font - 0")
    put("collection", b"ttcf" + good[4:], "fault collection - 0")
    put("cff", b"OTTO" + good[4:], "fault cff_outlines - 0")
    put("many-tables", good[:4] + u16(0xFFFF) + good[6:], f"fault bad_table directory {len(good)}")
    put("twice", file(t).replace(b"xtra", b"head", 1), f"fault bad_table directory {12 + 16 * 11}")
    put("no-glyf", file(tables(glyf=None)), "fault no_outlines - 0")
    put("cff-inside", file({**tables(glyf=None), "CFF ": b"\1\0\4\1"}), "fault cff_outlines - 0")
    for k in ("head", "maxp", "hhea", "hmtx", "cmap", "loca"):
        put(f"no-{k}", file(tables(**{k: None})), f"fault missing_table {k} 0")
    for k in ("head", "maxp", "hhea", "hmtx", "cmap", "loca", "glyf"):
        put(f"past-{k}", file(t, records={k: lambda o, m: (o, len(good) - o + 1)}), f"fault bad_table {k} 0")
        put(f"away-{k}", file(t, records={k: lambda o, m: (0xFFFFFFFF, 0xFFFFFFFF)}), f"fault bad_table {k} 0")
        # Nothing in `glyf` itself is read at opening, so there the last place in `loca` is what is wrong.
        first = {"head": 12, "maxp": 4, "hhea": 4, "hmtx": 0, "cmap": 2, "loca": 0}
        put(f"none-{k}", file(t, records={k: lambda o, m: (o, 0)}), "fault bad_value loca 4" if k == "glyf" else f"fault bad_table {k} {first[k]}")
    put("magic", file(tables(head=head(magic=0x5F0F3CF4))), "fault bad_value head 12")
    for em in (0, 15, 16385):
        put(f"em-{em}", file(tables(head=head(em=em))), "fault bad_value head 18")
    put("loca-form", file(tables(head=head(form=2))), "fault bad_value head 50")
    put("no-glyphs", file(tables(maxp=u32(0x00010000) + u16(0))), "fault bad_value maxp 4")
    put("glyphs-claimed", file(tables(maxp=u32(0x00010000) + u16(65535))), f"fault bad_table hmtx {4 * n}")
    put("no-metrics", file(tables(hhea=hhea(0))), "fault bad_value hhea 34")
    put("more-metrics", file(tables(hhea=hhea(n + 1))), "fault bad_value hhea 34")
    put("loca-falls", file(tables(loca=t["loca"][:8] + u32(1) + t["loca"][12:])), "fault bad_value loca 8")
    put("loca-past", file(tables(loca=t["loca"][:-4] + u32(len(t["glyf"]) + 1))), f"fault bad_value loca {4 * n}")
    put("loca-short", file(tables(loca=t["loca"][:-1])), f"fault bad_table loca {4 * n + 3}")

    def twelve(*groups, count=None):
        return file(tables(cmap=cmap((3, 10, u16(12, 0) + u32(16, 0, len(groups) if count is None else count) + b"".join(u32(*g) for g in groups)))))
    put("map-none", file(tables(cmap=cmap((1, 0, map4(LETTERS))))), "fault bad_map cmap 0")
    put("map-other-form", file(tables(cmap=cmap((3, 10, map4(LETTERS))))), "fault bad_map cmap 0")
    put("groups-claimed", twelve((65, 66, 1), count=0xFFFFFFFF), "fault bad_table cmap 40")
    spare = cmap((3, 10, u16(12, 0) + u32(16, 0, 9, 65, 66, 1) + b"spare"))
    put("groups-claimed-more-bytes", file(tables(cmap=spare)), "fault bad_table cmap 45")
    put("groups-fall", twelve((65, 70, 1), (60, 64, 1)), "fault bad_map cmap 40")
    put("groups-overlap", twelve((65, 70, 1), (70, 80, 1)), "fault bad_map cmap 40")
    put("group-backwards", twelve((70, 65, 1)), "fault bad_map cmap 28")
    put("group-too-far", twelve((65, 0x110000, 1)), "fault bad_map cmap 28")
    seg = map4(LETTERS)
    put("segments-odd", file(tables(cmap=cmap((3, 1, seg[:6] + u16(7) + seg[8:])))), "fault bad_map cmap 18")
    put("segments-none", file(tables(cmap=cmap((3, 1, seg[:6] + u16(0) + seg[8:])))), "fault bad_map cmap 18")
    put("segments-claimed", file(tables(cmap=cmap((3, 1, seg[:6] + u16(0xFFFE) + seg[8:])))), f"fault bad_table cmap {12 + len(seg)}")
    put("segments-fall", file(tables(cmap=cmap((3, 1, seg[:14] + u16(0xFFF0) + seg[16:])))), "fault bad_map cmap 28")

    # One bad glyph: the font opens. The answer is to `outline 2`; the place is counted from glyph 2.
    start = sum(len(b) for _, b in GLYPHS[:2])

    def bad(name_, data, why, at, also=None):
        put("glyph-" + name_, file(tables(**glyphs_with({2: data, **(also or {})}))), f"outline 2 fault {why} {start + at}")
    box = simple([square(0, 0, 100)], wide=True)
    bad("in-itself", parts(part(2, 0, 0)), "bad_glyph", 12)
    put("glyph-ring-of-two", file(tables(**glyphs_with({2: parts(part(3, 0, 0)), 3: parts(part(2, 0, 0))}))), f"outline 2 fault bad_glyph {start + 18 + 12}")
    put("glyph-ring-of-three", file(tables(**glyphs_with({2: parts(part(3, 0, 0)), 3: parts(part(4, 0, 0)), 4: parts(part(2, 0, 0))}))),
        f"outline 2 fault bad_glyph {start + 36 + 12}")
    bad("part-past-last", parts(part(1, 0, 0), part(n, 0, 0)), "bad_glyph", 20)
    bad("no-such-point", parts(part(1, 0, 0), part(4, 3, 0, points=True)), "bad_glyph", 22)
    bad("header-only", u16(1, 0, 0, 0, 0), "bad_glyph", 10)
    bad("ends-fall", u16(2, 0, 0, 0, 0, 5, 5) + box[12:], "bad_glyph", 12)
    bad("contours-claimed", u16(32767) + box[2:], "bad_glyph", 12)
    bad("points-claimed", box[:10] + u16(65535 - 1) + box[12:], "bad_glyph", 14 + len(box) - 14)
    bad("too-many-points", box[:10] + u16(65535) + box[12:], "too_much", 12)
    bad("long-instructions", box[:12] + u16(60000) + box[14:], "bad_glyph", 14 + 60000)
    bad("repeat-past-last", box[:14] + bytes([9, 200]) + box[16:], "bad_glyph", 14)
    bad("runs-out", box[:14] + bytes(4), "bad_glyph", 18)
    bad("leaves-the-range", simple([[(30000, 0, 1), (30000 + 30000, 0, 1), (0, 0, 1)]], wide=True), "bad_glyph", 19)
    # Forty glyphs, each made of the next one twice.
    deep = [(500, GLYPHS[0][1])] + [(500, parts(part(i + 2, 0, 0), part(i + 2, 1, 1))) for i in range(40)] + [(500, box)]
    loca, glyf = outlines(deep)
    put("glyph-doubles", file(tables(loca=loca, glyf=glyf, maxp=u32(0x00010000) + u16(len(deep)), hhea=hhea(1), hmtx=u16(500) + bytes(2 * len(deep)), GPOS=None, GDEF=None)),
        "outline 1 fault too_much")   # the place is left to the readers

    # Fifty glyphs, each the next one at nearly twice its size. From the inside out the seventeenth is the first to pass 8,388,608. A glyph of one scaled
    # part has 20 bytes, and its two numbers stand 14 in.
    grown = [(500, GLYPHS[0][1])] + [(500, parts(part(i + 2, 0, 0, scale=(32767 / 16384,)))) for i in range(50)] + [(500, box)]
    loca, glyf = outlines(grown)
    put("glyph-grows", file(tables(loca=loca, glyf=glyf, maxp=u32(0x00010000) + u16(len(grown)), hhea=hhea(1), hmtx=u16(500) + bytes(2 * len(grown)), GPOS=None, GDEF=None)),
        f"outline 1 fault bad_glyph {len(GLYPHS[0][1]) + 20 * (50 - 17) + 14}")

    # Tables that may be broken: the font opens without them.
    def lost(name_, table, data):
        put("lost-" + name_, file(tables(**{table.replace("OS/2", "os2"): data})), f"dropped {table}")
    lost("os2-short", "OS/2", os2()[:88])
    lost("name-short", "name", name()[:40])
    lost("gdef-version", "GDEF", u16(2) + GDEF[2:])
    lost("gdef-cut", "GDEF", GDEF[:-1])
    lost("gpos-cut", "GPOS", GPOS[:60])
    one = [("kern", [0])]
    lost("gpos-lookup-past", "GPOS", gpos([("kern", [1])], [lookup(2, 0, KERN1)]))
    lost("gpos-extension-twice", "GPOS", gpos(one, [lookup(9, 0, extension(9, extension(2, KERN1)))]))
    lost("gpos-extension-far", "GPOS", gpos(one, [lookup(9, 0, u16(1, 2) + u32(0x7FFFFFFF))]))
    lost("gpos-every-bit", "GPOS", gpos(one, [lookup(2, 0, KERN1[:4] + u16(0xFFFF) + KERN1[6:])]))
    lost("gpos-coverage-falls", "GPOS", gpos(one, [lookup(2, 0, KERN1.replace(u16(1, 2, 1, 4), u16(1, 2, 4, 1)))]))
    lost("gpos-seconds-fall", "GPOS", gpos(one, [lookup(2, 0, KERN1.replace(u16(3, 25, 4, -80), u16(4, -80, 3, 25)))]))
    lost("gpos-few-sets", "GPOS", gpos(one, [lookup(2, 0, KERN1[:8] + u16(1) + KERN1[10:])]))
    lost("gpos-mark-class", "GPOS", gpos([("mark", [0])], [lookup(4, 0, MARKS[:6] + u16(1) + MARKS[8:])]))
    lost("gpos-matrix-claimed", "GPOS", gpos(one, [lookup(2, 0, KERN2[:12] + u16(65535, 65535) + KERN2[16:])]))
    # A lookup of 65,000 tables that are all the same one.
    many = 32000
    lost("gpos-same-table", "GPOS", gpos(one, [u16(2, 0, many, *[6 + 2 * many] * many) + KERN2]))
    return out


if __name__ == "__main__":
    where = Path(sys.argv[1])
    where.mkdir(parents=True, exist_ok=True)
    for k, v in sound().items():
        (where / f"{k}.ttf").write_bytes(v)
        print(f"{k} {len(v)}")
    for k, (v, answer) in forged().items():
        (where / f"{k}.ttf").write_bytes(v)
        print(f"{k} {len(v)} {answer}")
