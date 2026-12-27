"""The tests' own drawer, written from docs/PICTURES.md, docs/LINES.md and pigment's docs/PIXELS.md. It shares nothing with either library, nor with
the program that makes pigment's own pictures.

A scene is a few lines of text; tests/pictures/README.md says which. A picture is kept as text too: its size and format, then a line for each row of
pixels in hexadecimal, equal neighbours written as `count*value`.
"""
from lines import SHOWN, SILENT, Face, clusters
from reader import Fault, half

LARGEST, SIDE, TONE = 4194304, 32768, 100


def near255(x):
    """x / 255 to the nearest whole number."""
    return (2 * x + 255) // 510


class Mask:
    """Coverage of a rectangle whose corner is at `left`, `top` in whole pixels."""

    def __init__(self, left, top, rows):
        self.left, self.top, self.rows = left, top, rows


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
                    for px in range(max(left, x // 256), min(right, (then + 255) // 256)):
                        total[px - left] += min(then, 256 * px + 256) - max(x, 256 * px)
        out.append([(510 * t + 8192) // 16384 for t in total])
    return out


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
        return Mask(box[0], box[1], fill(rings, box))

    def stretched(self, g, across):
        up, down, a = self.font.ascent, self.font.descent, self.font.advance[g]
        rings = [[(half(128 * x * across, a), half(128 * (2 * up - y) * self.high, up - down), on) for x, y, on in c] for c in self.doubled(g)]
        return Mask(0, 0, fill(rings, (0, 0, across, self.high)))

    def frame(self):
        """How high the frame of a missing glyph is, and how thick."""
        tall = self.fit(self.at(self.font.tall)) if self.font.tall > 0 else 256 * self.face.ascent()
        return max(1, half(tall, 256)), max(1, half(self.s, 832))


class Canvas:
    def __init__(self, w, h, form, paper):
        self.w, self.h, self.form = w, h, form
        self.px = [[paper] * w for _ in range(h)]
        self.clip = (0, 0, w, h)
        self.seen = set()

    def blend(self, x, y, ink, cover):
        left, top, right, bottom = self.clip
        if not (left <= x < right and top <= y < bottom):
            return
        s = [near255(c * cover) for c in ink]
        d = [near255(c * (255 - s[0])) for c in self.px[y][x]]
        got = tuple(a + b for a, b in zip(s, d))
        if self.form == "BGRX":
            got = (255, *got[1:])
        if got != self.px[y][x]:
            self.seen.add((x, y))
        self.px[y][x] = got

    def stamp(self, mask, x, y, ink):
        a, r, g, b = ink
        light = 255 * (54 * r + 183 * g + 19 * b) >= 32768 * a
        for j, row in enumerate(mask.rows):
            for i, c in enumerate(row):
                if light:
                    c += half(TONE * c * (255 - c), 65280)
                if c:
                    self.blend(x + mask.left + i, y + mask.top + j, ink, c)

    def frame(self, left, base, right, tall, thick, ink):
        for y in range(base - tall, base):
            for x in range(left, right):
                if min(x - left, right - 1 - x, y - (base - tall), base - 1 - y) < thick:
                    self.blend(x, y, ink, 255)

    def text(self, p, x, base, text, ink, start=0):
        """`start` in quarters of a pixel."""
        tall, thick = p.frame()
        for g, u, v, _ in p.face.shape(text)[0]:
            made = None if g == 0 else p.glyph(g, (start + half(p.at(u), 64)) % 4)
            if made is None:
                left = x + half(p.at(u) + 64 * start, 256) + 1
                right = max(left + 1, x + half(p.at(u + p.font.advance[g]) + 64 * start, 256) - 1)
                self.frame(left, base, right, tall, thick, ink)
            else:
                self.stamp(made, x + (start + half(p.at(u), 64)) // 4, base - half(p.at(v), 256), ink)

    def cell(self, p, x, y, columns, cluster, ink):
        across = columns * p.wide
        old = self.clip
        self.clip = (max(old[0], x), max(old[1], y), min(old[2], x + across), min(old[3], y + p.high))
        base = y + p.face.ascent()
        letters = [c for c in cluster if ord(c) not in SILENT]
        first = ord(letters[0]) if letters else 32
        g = 0 if first in SHOWN else p.font.glyph(first)
        made = None if g == 0 else p.glyph(g, 0)
        if letters and made is None:
            tall, thick = p.frame()
            self.frame(x + 1, base, max(x + 2, x + across - 1), tall, thick, ink)
        elif 0x2591 <= first <= 0x2593:
            self.stamp(Mask(0, 0, [[(64, 128, 191)[first - 0x2591]] * across] * p.high), x, y, ink)
        elif 0x2500 <= first <= 0x259F and p.font.advance[g] > 0 and p.font.ascent > p.font.descent:
            self.stamp(p.stretched(g, across), x, y, ink)
        elif letters:
            wide = p.at(p.face.shape(cluster)[1])
            self.text(p, x, base, cluster, ink, half(256 * across - wide, 128))
        self.clip = old


def colour(text):
    v = [int(text[i:i + 2], 16) for i in range(1, len(text), 2)]
    a = v[3] if len(v) > 3 else 255
    return (a, *(near255(c * a) for c in v[:3]))


def draw(scene, fonts, plain):
    """The picture of a scene, given as its lines; `fonts` answers a font by name, `plain` undoes the spelling of a text."""
    c = p = None
    ink = (255, 0, 0, 0)
    for line in scene:
        word, _, rest = line.partition(" ")
        if word == "picture":
            w, h, form, paper = rest.split()
            c = Canvas(int(w), int(h), form, colour(paper))
        elif word == "font":
            name, size, *even = rest.split()
            p = Pictures(Face(fonts(name), int(size), bool(even)))
        elif word == "ink":
            ink = colour(rest)
        elif word == "area":
            x, y, w, h = map(int, rest.split())
            c.clip = (max(0, x), max(0, y), min(c.w, x + w), min(c.h, y + h))
        elif word == "text":
            x, base, text = rest.split(" ", 2)
            c.text(p, int(x), int(base), plain(text), ink)
        elif word == "cells":
            x, y, text = rest.split(" ", 2)
            at = int(x)
            for cluster in clusters(plain(text)):
                columns = 2 if 0x1100 <= ord(cluster[0]) <= 0x115F or 0x2E80 <= ord(cluster[0]) <= 0xFFDC or ord(cluster[0]) >= 0x1F300 else 1
                c.cell(p, at, int(y), columns, cluster, ink)
                at += columns * p.wide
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
