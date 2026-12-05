#!/usr/bin/env python3
"""Draw the Cutest Puppy entry.

The entry is one picture of a cute puppy, drawn entirely with code by
this program: a golden cartoon pup with big floppy ears, huge glossy
eyes, a small black nose and its pink tongue out, sitting against a soft
blue sky with a few clouds. No photo, no copied artwork, no external
file: every shape below is a circle, an ellipse, a polygon or a thick
line, computed by this program.

This program is the entrypoint the grader runs. It does one thing, and
it does it the same way every time:

1. Draw the puppy on a 2048 by 2048 canvas (2x supersampling for smooth
   edges), using only the standard library.
2. Downsample to 1024 by 1024 and encode a PNG, again with the standard
   library only (``zlib`` + ``struct``).
3. Check that the PNG is at most 1 MiB and exactly 1024 by 1024 -- the
   gate the competition publishes -- and write it to
   ``$MAKEFUN_OUTPUT_DIR/entry.png`` (``/output/entry.png`` in the
   grader).

No network, no clock, no randomness, no environment secrets: the same
bytes go out on every run.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024            # output image is SIZE by SIZE
SS = 2                 # supersampling factor
W = SIZE * SS
MAX_BYTES = 1_048_576  # gate: at most 1 MiB
OUTPUT_NAME = "entry.png"

# Palette (flat cartoon style, from the reference sketch).
SKY = (169, 214, 232)
CLOUD = (255, 255, 255)
GOLD = (246, 198, 103)       # body, head, legs
EAR = (233, 172, 78)         # floppy ears, darker gold
EAR_INNER = (240, 185, 90)   # ear fold, lighter than the ear
DARK = (36, 31, 46)          # eyes, nose, mouth
TONGUE = (242, 140, 160)
TONGUE_LINE = (214, 110, 130)
TOE = (222, 158, 62)
SHADOW = (150, 200, 220)


class Canvas:
    """An RGB canvas in 1024-space coordinates, rendered at SSx."""

    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def _span(self, y, x0, x1, color):
        """Fill one horizontal run on scanline y (SS pixels)."""
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W, x1)
        if x1 <= x0:
            return
        row = y * W * 3
        self.buf[row + x0 * 3: row + x1 * 3] = bytes(color) * (x1 - x0)

    def fill(self, color):
        self.buf[:] = bytes(color) * (W * W)

    def ellipse(self, cx, cy, rx, ry, color):
        """Filled ellipse; centre and radii in 1024-space."""
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._span(y, int(cx - dx), int(cx + dx) + 1, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        """Filled polygon; points in 1024-space (x, y) pairs."""
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i]), int(xs[i + 1]) + 1, color)

    def rotated_ellipse(self, cx, cy, rx, ry, angle_deg, color):
        """Filled ellipse rotated by angle_deg clockwise (y points down)."""
        a = math.radians(angle_deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(72):
            t = 2.0 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, color)

    def thick_line(self, x1, y1, x2, y2, width, color):
        """A line with round caps, drawn as stamped circles."""
        length = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(length / max(1.0, width / 4.0)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2.0, color)

    def downsample(self):
        """Average each SSxSS block into one output pixel (RGB bytes)."""
        out = bytearray(SIZE * SIZE * 3)
        src = self.buf
        for oy in range(SIZE):
            y0 = oy * SS
            orow = oy * SIZE * 3
            for ox in range(SIZE):
                x0 = ox * SS
                r = g = b = 0
                for dy in range(SS):
                    base = ((y0 + dy) * W + x0) * 3
                    for dx in range(SS):
                        o = base + dx * 3
                        r += src[o]
                        g += src[o + 1]
                        b += src[o + 2]
                n = SS * SS
                o = orow + ox * 3
                out[o] = r // n
                out[o + 1] = g // n
                out[o + 2] = b // n
        return bytes(out)


def png_bytes(rgb, size):
    """Encode raw RGB bytes as a PNG (colour type 2, 8 bit)."""
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    raw = b"".join(
        b"\x00" + rgb[y * size * 3:(y + 1) * size * 3]
        for y in range(size)
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def draw_puppy():
    """Draw the puppy and return its 1024x1024 RGB bytes."""
    c = Canvas()
    c.fill(SKY)

    # Soft ground shadow.
    c.ellipse(512, 988, 235, 20, SHADOW)

    # Clouds: clusters of overlapping ellipses.
    for cx, cy, rx, ry in [(70, 55, 120, 55), (160, 80, 110, 58),
                           (235, 50, 90, 45)]:
        c.ellipse(cx, cy, rx, ry, CLOUD)
    for cx, cy, rx, ry in [(875, 120, 110, 52), (955, 140, 105, 50),
                           (1010, 105, 75, 42)]:
        c.ellipse(cx, cy, rx, ry, CLOUD)
    for cx, cy, rx, ry in [(640, 8, 110, 32), (705, 22, 80, 28)]:
        c.ellipse(cx, cy, rx, ry, CLOUD)

    # Curly tail, behind the body: a thick curling path, its centre
    # carved out again so it reads as a curl.
    tail = [(690, 735), (755, 705), (805, 660), (812, 608),
            (780, 582), (745, 595), (738, 628)]
    for (x1, y1), (x2, y2) in zip(tail, tail[1:]):
        c.thick_line(x1, y1, x2, y2, 56, EAR)
    c.circle(768, 618, 30, GOLD)

    # Sitting body, haunches and back paws. The body overlaps the
    # head's chin so there is no gap of sky at the neck.
    c.ellipse(512, 775, 185, 175, GOLD)
    c.ellipse(362, 850, 95, 108, GOLD)
    c.ellipse(662, 850, 95, 108, GOLD)
    c.ellipse(372, 940, 56, 30, GOLD)
    c.ellipse(652, 940, 56, 30, GOLD)
    for px in (360, 384, 640, 664):
        c.thick_line(px, 930, px, 950, 5, TOE)

    # Front legs and paws, with toe lines and a centre seam so the
    # two legs read as two columns.
    c.ellipse(445, 865, 56, 96, GOLD)
    c.ellipse(583, 865, 56, 96, GOLD)
    c.ellipse(445, 950, 62, 32, GOLD)
    c.ellipse(583, 950, 62, 32, GOLD)
    for px in (425, 465, 563, 603):
        c.thick_line(px, 938, px, 962, 5, TOE)
    c.thick_line(514, 850, 514, 930, 5, TOE)

    # Floppy ears, drawn before the head so the head overlaps their
    # inner top edges.
    c.rotated_ellipse(282, 425, 92, 212, 20, EAR)
    c.rotated_ellipse(300, 420, 60, 170, 20, EAR_INNER)
    c.rotated_ellipse(748, 335, 102, 208, -28, EAR)
    c.rotated_ellipse(732, 340, 68, 168, -28, EAR_INNER)

    # Big round head.
    c.ellipse(512, 385, 255, 235, GOLD)

    # Huge glossy eyes with highlights.
    c.circle(392, 402, 60, DARK)
    c.circle(638, 382, 63, DARK)
    c.circle(370, 380, 20, CLOUD)
    c.circle(616, 360, 21, CLOUD)
    c.circle(410, 424, 9, CLOUD)
    c.circle(656, 404, 9, CLOUD)

    # Small black nose with a highlight.
    c.ellipse(515, 493, 38, 26, DARK)
    c.ellipse(500, 484, 10, 6, CLOUD)

    # Happy open mouth: a wide smile under the nose, a dark open
    # mouth at its centre, and the pink tongue hanging out over the
    # chest.
    c.thick_line(455, 530, 515, 562, 9, DARK)
    c.thick_line(515, 562, 575, 530, 9, DARK)
    c.ellipse(515, 568, 44, 30, DARK)
    c.ellipse(515, 600, 38, 55, TONGUE)
    c.thick_line(515, 572, 515, 640, 4, TONGUE_LINE)

    return c.downsample()


def main():
    rgb = draw_puppy()
    data = png_bytes(rgb, SIZE)
    if len(data) > MAX_BYTES:
        print("error: PNG is %d bytes, over the 1 MiB gate" % len(data),
              file=sys.stderr)
        return 1
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        print("error: PNG encoding failed", file=sys.stderr)
        return 1
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (SIZE, SIZE):
        print("error: PNG is %dx%d, expected %dx%d"
              % (width, height, SIZE, SIZE), file=sys.stderr)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, OUTPUT_NAME)
    with open(target, "wb") as handle:
        handle.write(data)
    with open(target, "rb") as handle:
        if handle.read() != data:
            print("error: entry.png mismatch after write", file=sys.stderr)
            return 1
    print("wrote %s: %d bytes, %dx%d PNG" % (target, len(data), SIZE, SIZE))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
