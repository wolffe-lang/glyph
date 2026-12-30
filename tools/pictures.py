"""The tests' own drawer, written from docs/PICTURES.md, docs/LINES.md and pigment's docs/PIXELS.md. It shares nothing with either library, nor with
the program that makes pigment's own pictures.

A scene is a few lines of text; tests/pictures/README.md says which. A picture is kept as text too: its size and format, then a line for each row of
pixels in hexadecimal, equal neighbours written as `count*value`.
"""
from lines import SHOWN, SILENT, Face, clusters
from reader import Fault, half

LARGEST, SIDE, TONE, ROOM = 4194304, 32768, 100, 2097152
# Pictures of more pixels than this are filled where they are seen, each time.
WHOLE = 4096


def near255(x):
    """x / 255 to the nearest whole number."""
    return (2 * x + 255) // 510


class Mask:
    """Coverage of a rectangle whose corner is at `left`, `top` in whole pixels: its rows, or the contours to fill when some of it is seen."""

    def __init__(self, left, top, rows, size=(0, 0), contours=None):
        self.left, self.top, self.rows, self.size, self.contours = left, top, rows, size, contours

    def seen(self, left, top, right, bottom):
        """The rows of a part of it, counted from its corner."""
        if self.contours is None:
            return [row[left:right] for row in self.rows[top:bottom]]
        return fill(self.contours, (self.left + left, self.top + top, self.left + right, self.top + bottom))


class Shelf:
    """What a book keeps, worked out from the page: the oldest use first. It says nothing of what is drawn."""

    def __init__(self):
        self.room, self.kept, self.made, self.dropped, self.bad = ROOM, {}, 0, 0, set()
        # The colours of the table of mixed pixels, and how often it was mixed.
        self.table, self.mixed = None, 0

    def shrink(self, more):
        while self.kept and sum(self.kept.values()) + more > self.room:
            del self.kept[next(iter(self.kept))]
            self.dropped += 1

    def used(self, key, mask):
        if mask is None:
            self.bad.add(key)
        elif key in self.kept:
            self.kept[key] = self.kept.pop(key)
        else:
            self.made += 1
            cost = mask.size[0] * mask.size[1] + 64
            if cost <= self.room:
                self.shrink(cost)
                self.kept[key] = cost


def lines_of(contour):
    """The lines a contour of (x, y, on) becomes, curves cut by pigment's rule. A contour begins at any point on the curve."""
    k = next(i for i, p in enumerate(contour) if p[2])
    ring = contour[k:] + contour[:k + 1]
    at, i = ring[0][:2], 1
    while i < len(ring):
        if ring[i][2]:
            yield at, ring[i][:2]
            at, i = ring[i][:2], i + 1
            continue
        mid, end = ring[i][:2], ring[i + 1][:2]
        d = max(abs(a - 2 * b + c) for a, b, c in zip(at, mid, end))
        n = 1
        while n < 256 and d > 64 * n * n:
            n *= 2
        start = last = at
        for t in range(1, n + 1):
            here = tuple(half((n - t) ** 2 * a + 2 * t * (n - t) * b + t * t * c, n * n) for a, b, c in zip(start, mid, end))
            yield last, here
            last = here
        at, i = end, i + 2


def fill(contours, box):
    """pigment's rule for paths, inside where the turns do not add up to nothing. `box` is left, top, right, bottom in pixels."""
    left, top, right, bottom = box
    sides = [s for c in contours for s in lines_of(c) if s[0][1] != s[1][1]]
    out = []
    for row in range(top, bottom):
        total = [0] * (right - left)
        # Where a run of pixels begins and ends that are covered from side to side.
        whole = [0] * (right - left + 1)
        near = [s for s in sides if min(s[0][1], s[1][1]) < 256 * row + 256 and max(s[0][1], s[1][1]) > 256 * row]
        for y in range(256 * row + 4, 256 * row + 256, 8):
            hits = []
            for (ax, ay), (bx, by) in near:
                turn = 1
                if ay > by:
                    ax, ay, bx, by, turn = bx, by, ax, ay, -1
                if ay <= y < by:
                    hits.append((ax + half((bx - ax) * (y - ay), by - ay), turn))
            hits.sort()
            wind = 0
            for (x, turn), (then, _) in zip(hits, hits[1:]):
                wind += turn
                if wind:
                    x, then = max(x, 256 * left), min(then, 256 * right)
                    if x >= then:
                        continue
                    one, last = x // 256, then // 256
                    if one == last:
                        total[one - left] += then - x
                        continue
                    total[one - left] += 256 * one + 256 - x
                    whole[one + 1 - left] += 256
                    whole[last - left] -= 256
                    if then > 256 * last:
                        total[last - left] += then - 256 * last
        full = 0
        for i, more in enumerate(whole[:-1]):
            full += more
            total[i] += full
        out.append([(510 * t + 8192) // 16384 for t in total])
    return out


def filled(contours, box):
    size = box[2] - box[0], box[3] - box[1]
    if size[0] * size[1] > WHOLE:
        return Mask(box[0], box[1], None, size, contours)
    return Mask(box[0], box[1], fill(contours, box), size)


class Pictures:
    """The pictures of one face."""

    def __init__(self, face):
        self.face, self.font, self.s, self.e = face, face.f, face.s, face.e
        self.high, self.wide = face.height(), max(1, face.place(self.font.advance[self.font.glyph(48)]))
        self.kept = {}

    def at(self, units):
        return half(4 * units * self.s, self.e)

    def fit(self, y):
        h, tall = self.at(self.font.small), self.at(self.font.tall)
        if self.s >= 2048 or not 0 < h < tall or y <= 0:
            return y
        to = max(256, 256 * half(h, 256))
        up = max(to + 256, 256 * half(tall, 256))
        if y <= h:
            return half(y * to, h)
        return to + half((y - h) * (up - to), tall - h) if y <= tall else y + up - tall

    def doubled(self, g):
        """Contours in half units, every point between two handles put in."""
        out = []
        for c in self.font.outline(g):
            if len(c) < 2:
                continue
            ring = []
            for (x, y, on), (x2, y2, on2) in zip(c, c[1:] + c[:1]):
                ring.append((2 * x, 2 * y, on))
                if not on and not on2:
                    ring.append((x + x2, y + y2, 1))
            out.append(ring)
        return out

    def glyph(self, g, quarter):
        """Its coverage, or None if it is drawn as missing."""
        if (g, quarter) not in self.kept:
            self.kept[g, quarter] = self.make(g, quarter)
        return self.kept[g, quarter]

    def make(self, g, quarter):
        try:
            rings = self.doubled(g)
        except Fault:
            return None
        rings = [[(half(2 * x * self.s, self.e) + 64 * quarter, -self.fit(half(2 * y * self.s, self.e)), on) for x, y, on in c] for c in rings]
        if not rings:
            return Mask(0, 0, [])
        xs, ys = [p[0] for c in rings for p in c], [p[1] for c in rings for p in c]
        box = min(xs) // 256, min(ys) // 256, -(-max(xs) // 256), -(-max(ys) // 256)
        w, h = box[2] - box[0], box[3] - box[1]
        if w > SIDE or h > SIDE or w * h > LARGEST:
            return None
        return filled(rings, box)

    def stretched(self, g, across):
        if ("cell", g, across) not in self.kept:
            self.kept["cell", g, across] = self.stretch(g, across)
        return self.kept["cell", g, across]

    def too_large(self, across):
        return across > SIDE or self.high > SIDE or across * self.high > LARGEST

    def shade(self, k, across):
        if self.too_large(across):
            return None
        made = Mask(0, 0, None, (across, self.high))
        made.seen = lambda left, top, right, bottom: [[(64, 128, 191)[k]] * (right - left)] * (bottom - top)
        return made

    def stretch(self, g, across):
        try:
            rings = self.doubled(g)
        except Fault:
            return None
        if not rings:
            return Mask(0, 0, [])
        up, down, a = self.font.ascent, self.font.descent, self.font.advance[g]
        rings = [[(half(128 * x * across, a), half(128 * (2 * up - y) * self.high, up - down), on) for x, y, on in c] for c in rings]
        if self.too_large(across) or any(abs(v) > 256 * SIDE for c in rings for p in c for v in p[:2]):
            return None
        return filled(rings, (0, 0, across, self.high))

    def frame(self):
        """How high the frame of a missing glyph is, and how thick."""
        tall = self.fit(self.at(self.font.tall)) if self.font.tall > 0 else 256 * self.face.ascent()
        return max(1, half(tall, 256)), max(1, half(self.s, 832))


class Canvas:
    def __init__(self, w, h, form, paper, shelf):
        self.shelf, self.touched = shelf, []
        self.w, self.h, self.form = w, h, form
        self.px = [[paper] * w for _ in range(h)]
        self.clip = (0, 0, w, h)

    def blend(self, x, y, ink, cover):
        left, top, right, bottom = self.clip
        if not (left <= x < right and top <= y < bottom):
            return
        s = [near255(c * cover) for c in ink]
        d = [near255(c * (255 - s[0])) for c in self.px[y][x]]
        got = tuple(a + b for a, b in zip(s, d))
        if self.form == "BGRX":
            got = (255, *got[1:])
        self.px[y][x] = got

    def touch(self, left, top, wide, high):
        if wide > 0 and high > 0:
            self.touched.append((left, top, left + wide, top + high))

    def stamp(self, mask, x, y, ink, key):
        a, r, g, b = ink
        light = 255 * (54 * r + 183 * g + 19 * b) >= 32768 * a
        self.shelf.used((*key, light), mask)
        if mask is None:
            return
        self.touch(x + mask.left, y + mask.top, *mask.size)
        x += mask.left
        y += mask.top
        left, top = max(0, self.clip[0] - x), max(0, self.clip[1] - y)
        right, bottom = min(mask.size[0], self.clip[2] - x), min(mask.size[1], self.clip[3] - y)
        if left >= right or top >= bottom:
            return
        for j, row in enumerate(mask.seen(left, top, right, bottom), top):
            for i, c in enumerate(row, left):
                if light:
                    c += half(TONE * c * (255 - c), 65280)
                if c:
                    self.blend(x + i, y + j, ink, c)

    def frame(self, left, base, right, tall, thick, ink):
        self.touch(left, base - tall, right - left, tall)
        for y in range(max(base - tall, self.clip[1]), min(base, self.clip[3])):
            for x in range(max(left, self.clip[0]), min(right, self.clip[2])):
                if min(x - left, right - 1 - x, y - (base - tall), base - 1 - y) < thick:
                    self.blend(x, y, ink, 255)

    def text(self, p, x, base, text, ink, start=0):
        """`start` in quarters of a pixel."""
        tall, thick = p.frame()
        for g, u, v, _ in p.face.shape(text)[0]:
            quarter = (start + half(p.at(u), 64)) % 4
            made = None if g == 0 else p.glyph(g, quarter)
            if g:
                self.stamp(made, x + (start + half(p.at(u), 64)) // 4, base - half(p.at(v), 256), ink, (p.name, g, quarter))
            if made is None:
                left = x + half(p.at(u) + 64 * start, 256) + 1
                right = max(left + 1, x + half(p.at(u + p.font.advance[g]) + 64 * start, 256) - 1)
                self.frame(left, base, right, tall, thick, ink)

    def run(self, p, x, y, columns, text, ink, paper, singly=False):
        """One cell for each cluster, all of it paper first. A table of mixed pixels is there for the run before, or for one of 6 cells or more."""
        all_ = clusters(text)
        key = (ink, paper, self.form)
        if all_ and not singly and self.shelf.table != key and len(all_) >= 6:
            self.shelf.table, self.shelf.mixed = key, self.shelf.mixed + 1
        across = columns * p.wide
        for i, cluster in enumerate(all_):
            at = x + i * across
            for v in range(max(y, self.clip[1]), min(y + p.high, self.clip[3])):
                for u in range(max(at, self.clip[0]), min(at + across, self.clip[2])):
                    self.px[v][u] = (255, *paper[1:]) if self.form == "BGRX" else paper
            self.cell(p, at, y, columns, cluster, ink)

    def cell(self, p, x, y, columns, cluster, ink):
        across = columns * p.wide
        old = self.clip
        self.clip = (max(old[0], x), max(old[1], y), min(old[2], x + across), min(old[3], y + p.high))
        base = y + p.face.ascent()
        letters = [c for c in cluster if ord(c) not in SILENT]
        first = ord(letters[0]) if letters else 32
        g = 0 if first in SHOWN else p.font.glyph(first)
        start = half(256 * across - p.at(p.face.shape(cluster)[1]), 128)
        whole = 0x2500 <= first <= 0x259F and g and (0x2591 <= first <= 0x2593 or p.font.advance[g] > 0 and p.font.ascent > p.font.descent)
        if whole:
            shade = first - 0x2591 if 0x2591 <= first <= 0x2593 else None
            made = p.stretched(g, across) if shade is None else p.shade(shade, across)
            self.stamp(made, x, y, ink, (p.name, ("cell", columns, g, shade)))
        else:
            made = None if g == 0 else p.glyph(g, start % 4)
            if made is None and g:
                self.stamp(None, x, y, ink, (p.name, g, start % 4))
        if letters and made is None:
            tall, thick = p.frame()
            self.frame(x + 1, base, max(x + 2, x + across - 1), tall, thick, ink)
        elif letters and not whole:
            self.text(p, x, base, cluster, ink, start)
        self.clip = old


def colour(text):
    v = [int(text[i:i + 2], 16) for i in range(1, len(text), 2)]
    a = v[3] if len(v) > 3 else 255
    return (a, *(near255(c * a) for c in v[:3]))


def draw(scene, fonts, plain, said=None, shelf=None):
    """The picture of a scene, given as its lines; `fonts` answers a font by name, `plain` undoes the spelling of a text. What the library's
    calls answer on the way goes to `said`."""
    c = p = None
    ink = (255, 0, 0, 0)
    said, shelf = [] if said is None else said, shelf or Shelf()
    for line in scene:
        word, _, rest = line.partition(" ")
        if word == "picture":
            w, h, form, paper = rest.split()
            c = Canvas(int(w), int(h), form, (255, *colour(paper)[1:]) if form == "BGRX" else colour(paper), shelf)
        elif word == "font":
            name, size, *even = rest.split()
            p = Pictures(Face(fonts(name), int(size), bool(even)))
            p.name = rest
        elif word == "ink":
            ink = colour(rest)
        elif word == "area":
            x, y, w, h = map(int, rest.split())
            c.clip = (max(0, x), max(0, y), min(c.w, x + w), min(c.h, y + h))
        elif word == "text":
            x, base, text = rest.split(" ", 2)
            c.touched = []
            c.text(p, int(x), int(base), plain(text), ink)
            box = [f(t[k] for t in c.touched) for k, f in enumerate((min, min, max, max))] if c.touched else [0, 0, 0, 0]
            said.append(f"drew {box[0]} {box[1]} {box[2] - box[0]} {box[3] - box[1]}")
        elif word in ("cells", "wide"):
            x, y, text = rest.split(" ", 2)
            at = int(x)
            for cluster in clusters(plain(text)):
                columns = 2 if word == "wide" or 0x1100 <= ord(cluster[0]) <= 0x115F or 0x2E80 <= ord(cluster[0]) <= 0xFFDC or ord(cluster[0]) >= 0x1F300 else 1
                c.cell(p, at, int(y), columns, cluster, ink)
                at += columns * p.wide
        elif word in ("run", "runagain", "twin"):
            # `twin` says how many cells each piece has; the library draws the same a second time without this call and compares.
            each, x, y, columns, a, z, on, data = rest.split(" ")
            seen = bytes.fromhex(data)[max(0, int(a)):max(0, int(z))].decode("utf-8", "replace")
            all_ = clusters(seen)
            each = int(each) if word == "twin" else len(all_) or 1
            for i in range(0, len(all_), each):
                # The library's `twin` draws each piece singly first, on a copy: the pictures are used twice, and the picture is the same.
                for singly in (True, False) if word == "twin" else (False,):
                    c.run(p, int(x) + i * int(columns) * p.wide, int(y), int(columns), "".join(all_[i:i + each]), ink, colour(on), singly)
            if word != "run":
                said.append("twin same" if word == "twin" else "again 0")
        elif word == "short":
            # All of the bytes in one run, and below it the first two of them in another.
            _, x, y, columns, _, _, on, data = rest.split(" ")
            for n, part in enumerate((bytes.fromhex(data), bytes.fromhex(data)[:2])):
                c.run(p, int(x), int(y) + n * p.high, int(columns), part.decode(), ink, colour(on))
        elif word == "mixed":
            said.append(f"mixed {shelf.mixed}")
        elif word == "room":
            shelf.room = max(0, int(rest))
            shelf.shrink(0)
        elif word == "stats":
            said.append(f"stats {len(shelf.kept)} {sum(shelf.kept.values())} {shelf.made} {shelf.dropped} {len(shelf.bad)}")
        elif word in ("again", "inside", "many", "within"):
            count, x, base, text = rest.split(" ", 3)
            for _ in range(int(count) + (word not in ("many", "within"))):
                before = [row[:] for row in c.px]
                c.text(p, int(x), int(base), plain(text), ink)
                if c.px == before and word != "inside":
                    # Each time gives the same from the same, so the rest change nothing either. (What is kept is not asked after these two.)
                    break
            if word == "again":
                said.append("again 0")
        else:
            raise ValueError(line)
    return c


def written(c):
    out = [f"{c.w}x{c.h} {c.form}"]
    for row in c.px:
        words, i = [], 0
        while i < len(row):
            k = i
            while k < len(row) and row[k] == row[i]:
                k += 1
            v = "".join(f"{x:02x}" for x in row[i])
            words.append(f"{k - i}*{v}" if k - i > 1 else v)
            i = k
        out.append(" ".join(words))
    return "\n".join(out) + "\n"
