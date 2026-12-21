"""One Image: A Snowman Waiting in Line for Hot Coffee.

Writes ONE 1024x1024 PNG to /output/entry.png using only the Python
standard library (struct + zlib PNG writer, hand-drawn flat shapes).

The joke, readable in a single glance: a snowman is politely queuing
in a coffee shop like everyone else. The sign says NOW SERVING 46;
he holds ticket 47, next in line, scarf on, carrot nose pointed at
the steaming cups on the counter. He is already melting a little —
a drip on his chin, a small puddle under him, a drip trail showing
how long he has shuffled forward — and he is ordering the one hot
drink that could melt him anyway. Patient, hopeful, doomed.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            px(x, y, c)


def circle(cx, cy, r, c):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px(x, y, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                px(x, y, c)


def ring(cx, cy, r, w, c):
    for y in range(cy - r - w, cy + r + w + 1):
        for x in range(cx - r - w, cx + r + w + 1):
            if abs(math.sqrt((x - cx) ** 2 + (y - cy) ** 2) - r) <= w:
                px(x, y, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(min(ys), max(ys) + 1):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                px(x, y, c)


def line(x0, y0, x1, y1, w, c):
    d = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(d + 1):
        circle(int(x0 + (x1 - x0) * i / d), int(y0 + (y1 - y0) * i / d), w, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)]:
        circle(cx, cy, r, c)


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'X': ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    ' ': ["00000"] * 7,
}


def text(x, y, s, scale, c):
    cx = x
    for ch in s.upper():
        g = FONT.get(ch, FONT[' '])
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == '1':
                    rect(cx + col * scale, y + r * scale, cx + (col + 1) * scale, y + (r + 1) * scale, c)
        cx += 6 * scale
    return cx


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def write_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    if len(png) > 1048576:
        raise SystemExit("PNG exceeds 1 MiB gate")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


WALL = (250, 232, 205)
FLOOR = (168, 116, 72)
FLOOR2 = (140, 94, 56)
WOOD = (120, 74, 40)
WOOD2 = (92, 54, 28)
CREAM = (255, 250, 238)
DARK = (38, 34, 40)
SNOW = (252, 253, 255)
SNOWSH = (205, 224, 240)
SNOWLN = (150, 180, 205)
RED = (214, 48, 49)
RED2 = (170, 30, 32)
ORANGE = (245, 130, 32)
ORANGE2 = (200, 95, 18)
BROWN = (110, 72, 38)
TEAL = (28, 140, 140)
TEAL2 = (18, 105, 110)
YEL = (250, 200, 60)
PINK = (246, 170, 190)
SKIN = (245, 198, 155)
SKIN2 = (200, 145, 105)
GREY = (120, 125, 135)
WATER = (150, 200, 235)
WATER2 = (110, 170, 220)
GREEN = (70, 160, 90)
PURPLE = (120, 90, 180)
STEAMC = (255, 255, 255)


def steam(x, y, s=1.0):
    # wavy wisp: stacked soft ellipses drifting sideways as they rise
    for i in range(5):
        yy = y - i * int(17 * s)
        xx = x + int(math.sin(i * 1.4) * 9 * s)
        ellipse(xx, yy, int((7 + i * 2) * s), int(11 * s), STEAMC)


def cup(x, y, s=1.0, sleeve=RED, with_steam=True):
    w, h = int(54 * s), int(66 * s)
    if with_steam:
        steam(x, y - int(16 * s), s)
    poly([(x - w // 2, y), (x + w // 2, y), (x + w // 2 - int(8 * s), y + h), (x - w // 2 + int(8 * s), y + h)], CREAM)
    rect(x - w // 2, y + int(22 * s), x + w // 2, y + int(46 * s), sleeve)
    rect(x - w // 2 - int(4 * s), y - int(8 * s), x + w // 2 + int(4 * s), y, WOOD2)


def person(x, base, h, coat, skin=SKIN, hair=DARK):
    head_r = int(h * 0.11)
    hy = base - h + head_r
    rect(x - int(h * 0.09), base - int(h * 0.34), x - int(h * 0.02), base, DARK)
    rect(x + int(h * 0.02), base - int(h * 0.34), x + int(h * 0.09), base, DARK)
    poly([(x - int(h * 0.16), base - int(h * 0.34)), (x + int(h * 0.16), base - int(h * 0.34)),
          (x + int(h * 0.13), hy + head_r), (x - int(h * 0.13), hy + head_r)], coat)
    line(x + int(h * 0.12), hy + int(h * 0.22), x + int(h * 0.30), hy + int(h * 0.34), max(4, int(h * 0.03)), coat)
    circle(x + int(h * 0.31), hy + int(h * 0.35), max(4, int(h * 0.028)), skin)
    circle(x, hy, head_r, skin)
    for yy in range(hy - head_r, hy - int(head_r * 0.25)):
        for xx in range(x - head_r, x + head_r + 1):
            if (xx - x) ** 2 + (yy - hy) ** 2 <= head_r * head_r:
                px(xx, yy, hair)
    circle(x + int(head_r * 0.38), hy + int(head_r * 0.05), max(2, int(h * 0.012)), DARK)
    return x + int(h * 0.31), hy + int(h * 0.35)


def snowman(cx, base, s=1.18):
    # melt puddle
    ellipse(cx, base + int(8 * s), int(155 * s), int(27 * s), WATER)
    ellipse(cx - int(62 * s), base + int(12 * s), int(62 * s), int(15 * s), WATER2)
    r1, r2, r3 = int(125 * s), int(92 * s), int(66 * s)
    y1 = base - r1 + int(18 * s)
    y2 = y1 - r1 - r2 + int(46 * s)
    y3 = y2 - r2 - r3 + int(34 * s)
    for (cy, r) in [(y1, r1), (y2, r2), (y3, r3)]:
        circle(cx, cy, r, SNOW)
        ring(cx, cy, r - 2, max(2, int(3 * s)), SNOWLN)
        ellipse(cx + int(r * 0.38), cy + int(r * 0.5), int(r * 0.48), int(r * 0.26), SNOWSH)
    ellipse(cx - int(r3 * 0.3), y3 - int(r3 * 0.38), int(r3 * 0.34), int(r3 * 0.19), (255, 255, 255))
    # scarf
    rect(cx - int(r3 * 0.95), y3 + int(r3 * 0.58), cx + int(r3 * 0.95), y3 + int(r3 * 0.98), RED)
    rect(cx - int(r3 * 0.95), y3 + int(r3 * 0.58), cx + int(r3 * 0.95), y3 + int(r3 * 0.7), RED2)
    poly([(cx + int(r3 * 0.55), y3 + int(r3 * 0.95)), (cx + int(r3 * 0.95), y3 + int(r3 * 0.95)),
          (cx + int(r3 * 0.85), y2 + int(r2 * 0.45)), (cx + int(r3 * 0.45), y2 + int(r2 * 0.45))], RED)
    for i in range(4):
        line(cx + int(r3 * 0.5) + i * int(8 * s), y2 + int(r2 * 0.45),
             cx + int(r3 * 0.5) + i * int(8 * s), y2 + int(r2 * 0.58), max(2, int(2 * s)), RED2)
    for by in [y2 - int(8 * s), y2 + int(30 * s), y1 - int(28 * s)]:
        circle(cx, by, max(4, int(8 * s)), DARK)
    # stick arms: left patient at his side, right raised with the ticket
    line(cx - int(r2 * 0.85), y2 - int(5 * s), cx - int(r2 * 1.5), y2 + int(r2 * 0.55), max(3, int(5 * s)), BROWN)
    line(cx - int(r2 * 1.5), y2 + int(r2 * 0.55), cx - int(r2 * 1.7), y2 + int(r2 * 0.33), max(2, int(3 * s)), BROWN)
    hx, hy = cx + int(r2 * 1.3), y2 - int(r2 * 0.6)
    line(cx + int(r2 * 0.8), y2 - int(12 * s), hx, hy, max(3, int(5 * s)), BROWN)
    line(hx, hy, hx + int(18 * s), hy - int(16 * s), max(2, int(3 * s)), BROWN)
    line(hx, hy, hx + int(22 * s), hy + int(4 * s), max(2, int(3 * s)), BROWN)
    # queue ticket 47, big and readable
    tx, ty = hx + int(8 * s), hy - int(58 * s)
    rrect(tx, ty, tx + int(70 * s), ty + int(92 * s), int(6 * s), (255, 244, 190))
    rect(tx, ty, tx + int(70 * s), ty + int(17 * s), RED)
    tw = text_w("47", 7)
    text(tx + int(35 * s) - tw // 2, ty + int(26 * s), "47", 7, DARK)
    # face: eyes toward the counter, hopeful brows
    ex = int(r3 * 0.34)
    circle(cx + ex - int(16 * s), y3 - int(12 * s), max(3, int(7 * s)), DARK)
    circle(cx + ex + int(18 * s), y3 - int(12 * s), max(3, int(7 * s)), DARK)
    line(cx + ex - int(26 * s), y3 - int(32 * s), cx + ex - int(6 * s), y3 - int(38 * s), max(2, int(3 * s)), DARK)
    line(cx + ex + int(8 * s), y3 - int(38 * s), cx + ex + int(28 * s), y3 - int(32 * s), max(2, int(3 * s)), DARK)
    # carrot nose pointing at the coffee
    poly([(cx + int(10 * s), y3), (cx + int(r3 * 1.55), y3 + int(12 * s)), (cx + int(10 * s), y3 + int(18 * s))], ORANGE)
    line(cx + int(r3 * 0.72), y3 + int(6 * s), cx + int(r3 * 0.74), y3 + int(13 * s), max(1, int(2 * s)), ORANGE2)
    # small nervous-hopeful smile, above the scarf
    for dx in range(-18, 22, 9):
        dy = int(6 * s) - int(abs(dx) * 0.16 * s)
        circle(cx + int(dx * s) + int(8 * s), y3 + int(22 * s) + dy, max(2, int(3 * s)), DARK)
    ellipse(cx - int(r3 * 0.58), y3 + int(r3 * 0.28), int(13 * s), int(8 * s), PINK)
    # melt drips: chin, raised arm, belly — plus one sweat bead on the
    # brow, so the waiting reads as effort, not just weather
    ellipse(cx + int(16 * s), y3 + int(r3 * 1.02), int(7 * s), int(14 * s), WATER2)
    ellipse(hx - int(6 * s), hy + int(28 * s), int(5 * s), int(11 * s), WATER2)
    ellipse(cx - int(r1 * 0.42), y1 + int(r1 * 0.78), int(6 * s), int(13 * s), WATER2)
    ellipse(cx - int(r3 * 0.55), y3 - int(r3 * 0.5), int(5 * s), int(9 * s), WATER2)
    return y3


def draw():
    # cafe wall and floor
    rect(0, 0, W, 800, WALL)
    rect(0, 800, W, H, FLOOR)
    for x in range(0, W, 128):
        rect(x, 800, x + 4, H, FLOOR2)
    rect(0, 792, W, 806, WOOD2)
    # snowy window: he came in from the cold
    rrect(32, 32, 292, 244, 10, WOOD2)
    rect(44, 44, 280, 232, (190, 220, 245))
    rect(158, 44, 166, 232, WOOD2)
    rect(44, 136, 280, 144, WOOD2)
    random.seed(7)
    for _ in range(42):
        circle(random.randint(52, 272), random.randint(52, 224), random.randint(2, 5), (255, 255, 255))
    ellipse(104, 226, 66, 13, (255, 255, 255))
    ellipse(222, 226, 58, 11, (255, 255, 255))
    # NOW SERVING 46 sign (he holds 47: he is next)
    rrect(310, 44, 620, 168, 10, WOOD2)
    rrect(318, 52, 612, 160, 8, (255, 255, 255))
    tw = text_w("NOW SERVING", 4)
    text(465 - tw // 2, 68, "NOW SERVING", 4, DARK)
    tw = text_w("46", 7)
    text(465 - tw // 2, 104, "46", 7, RED)
    # menu board
    rrect(644, 32, 1004, 196, 10, DARK)
    tw = text_w("HOT COFFEE", 5)
    text(800 - tw // 2, 58, "HOT COFFEE", 5, YEL)
    tw = text_w("EXTRA HOT", 5)
    text(800 - tw // 2, 112, "EXTRA HOT", 5, (255, 255, 255))
    cup(958, 116, 0.58, RED, with_steam=False)
    # counter
    rect(724, 520, 1024, 800, WOOD)
    rect(708, 496, 1024, 528, WOOD2)
    rect(724, 560, 1024, 576, WOOD2)
    for x in range(748, 1000, 64):
        rect(x, 600, x + 8, 780, WOOD2)
    # espresso machine
    rrect(884, 402, 1008, 500, 8, GREY)
    rect(896, 418, 996, 452, DARK)
    circle(920, 476, 8, RED)
    circle(948, 476, 8, GREEN)
    # steaming cups waiting on the counter
    cup(762, 432, 0.9, TEAL)
    cup(830, 440, 0.72, RED)
    # barista handing a fresh cup to the customer at the front
    circle(968, 332, 42, SKIN2)
    rect(926, 374, 1010, 500, TEAL2)
    rect(926, 374, 1010, 394, (255, 255, 255))
    ellipse(968, 298, 46, 15, RED)
    circle(954, 334, 5, DARK)
    circle(982, 334, 5, DARK)
    line(954, 358, 982, 358, 3, DARK)
    line(932, 412, 856, 448, 7, TEAL2)
    circle(854, 450, 9, SKIN2)
    cup(818, 416, 0.82, RED)
    # the queue: front customer receiving, one more ahead of the snowman
    hx, hy = person(676, 824, 330, PURPLE, SKIN, (70, 45, 20))
    person(566, 824, 308, TEAL, SKIN2, DARK)
    # queue rope in front of the line
    for px_ in [118, 500]:
        rect(px_ - 6, 706, px_ + 6, 830, DARK)
        circle(px_, 700, 12, YEL)
    for i in range(383):
        t = i / 382
        circle(int(118 + t * 382), int(712 + math.sin(t * math.pi) * 24), 5, RED2)
    # drip trail: he has been shuffling forward, melting a little
    for i, dx in enumerate([96, 140, 180]):
        ellipse(dx, 852 + i * 5, 17 - i * 2, 6, WATER)
    # the snowman, big and central, ticket raised
    snowman(308, 828, 1.18)
    # steam drifting from the counter toward his carrot nose
    steam(706, 402, 0.85)
    steam(648, 424, 0.7)
    steam(592, 444, 0.55)
    # snowy footprints marking his slow advance
    ellipse(442, 858, 20, 8, (255, 255, 255))
    ellipse(492, 872, 20, 8, (255, 255, 255))


draw()
n = write_png("/output/entry.png")
print("entry.png bytes:", n)
