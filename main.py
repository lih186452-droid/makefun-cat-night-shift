"""The 3 A.M. Checkout. All drawing coordinates are in output pixels."""

import math
import random
import struct
import zlib
from pathlib import Path


SIZE = 1024
SCALE = 2
SIDE = SIZE * SCALE
INK = "30263E"
CREAM = "FFF0CB"
WHITE = "FFFCED"
FUR = "EA9650"
BROWN = "91482F"
PINK = "F18B80"
TEAL = "348D87"
SLATE = "515167"
RED = "FF4055"
NIGHT = "253457"
GOLD = "ECB550"
RUST = "C85840"


class Canvas:
    def __init__(self, background):
        self.data = bytearray(bytes.fromhex(background) * SIDE ** 2)

    def fill_span(self, y, x0, x1, color):
        left = max(0, round(x0))
        right = min(SIDE, round(x1))
        if right <= left or not 0 <= y < SIDE:
            return
        start = (y * SIDE + left) * 3
        length = right - left
        self.data[start:start + length * 3] = bytes.fromhex(color) * length

    def polygon(self, points, color):
        vertices = [(x * SCALE, y * SCALE) for x, y in points]
        edges = list(zip(vertices, vertices[1:] + vertices[:1]))
        heights = [y for x, y in vertices]
        for row in range(math.floor(min(heights)), math.ceil(max(heights))):
            y = row + 0.5
            hits = []
            for (a, b), (c, d) in edges:
                if b <= y < d or d <= y < b:
                    hits.append(a + (y - b) * (c - a) / (d - b))
            hits.sort()
            for index in range(0, len(hits), 2):
                self.fill_span(row, hits[index], hits[index + 1], color)

    def ellipse(self, cx, cy, rx, ry, color, border=0):
        if border:
            self.ellipse(cx, cy, rx, ry, INK)
            rx -= border
            ry -= border
        for row in range(round((cy - ry) * SCALE), round((cy + ry) * SCALE)):
            dy = ((row + 0.5) / SCALE - cy) / ry
            half = rx * math.sqrt(max(0, 1 - dy * dy))
            self.fill_span(row, SCALE * (cx - half), SCALE * (cx + half), color)

    def circle(self, x, y, radius, color, border=0):
        self.ellipse(x, y, radius, radius, color, border)

    def rounded_rect(self, x, y, w, h, radius, color, border=0):
        if border:
            self.rounded_rect(x, y, w, h, radius, INK)
            x += border
            y += border
            w -= 2 * border
            h -= 2 * border
            radius = max(0, radius - border)
        for row in range(round(y * SCALE), round((y + h) * SCALE)):
            offset = (row + 0.5) / SCALE - y
            dy = max(0, radius - offset, offset - h + radius)
            inset = radius - math.sqrt(max(0, radius ** 2 - dy ** 2))
            self.fill_span(row, (x + inset) * SCALE, (x + w - inset) * SCALE, color)

    def thick_line(self, start, end, width=7, color=INK):
        x, y = start
        u, v = end
        radius = width / 2
        length = math.hypot(u - x, v - y)
        if length:
            dx = (y - v) * radius / length
            dy = (u - x) * radius / length
            self.polygon([(x + dx, y + dy), (u + dx, v + dy),
                          (u - dx, v - dy), (x - dx, y - dy)], color)
        self.circle(x, y, radius, color)
        self.circle(u, v, radius, color)

    def polyline(self, points, width=7, color=INK):
        for start, end in zip(points, points[1:]):
            self.thick_line(start, end, width, color)

    def outlined(self, points, color, width=7):
        self.polygon(points, color)
        self.polyline(points + points[:1], width)

    def grain(self):
        rng = random.Random(7)
        for _ in range(18000):
            position = rng.randrange(SIDE * SIDE - 1) * 3
            delta = rng.choice((-12, 12))
            for i in range(position, position + rng.randint(1, 2) * 3):
                self.data[i] = min(255, max(0, self.data[i] + delta))

    def downsample(self):
        pixels = memoryview(self.data)
        stride = SIDE * 3
        result = bytearray()
        for y in range(SIZE):
            result.append(0)  # PNG filter type None
            start = y * 2 * stride
            top = pixels[start:start + stride]
            bottom = pixels[start + stride:start + 2 * stride]
            for x in range(0, stride, 6):
                for i in (x, x + 1, x + 2):
                    total = top[i] + top[i + 3] + bottom[i] + bottom[i + 3]
                    result.append((total + 2) // 4)
        return result


def chunk(kind, payload):
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))


def save(canvas):
    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    png = bytes.fromhex("89504e470d0a1a0a") + chunk(b"IHDR", header)
    png += chunk(b"IDAT", zlib.compress(canvas.downsample()))
    png += chunk(b"IEND", b"")
    for folder in (Path("/output"), Path("output")):
        try:
            folder.mkdir(exist_ok=True)
            destination = folder / "entry.png"
            destination.write_bytes(png)
        except OSError:
            if folder.is_absolute():
                continue
            raise
        print(destination, len(png), "bytes")
        return


def window(c):
    c.rounded_rect(-30, 100, 349, 519, 19, "85565A", 8)
    c.rounded_rect(-30, 120, 328, 474, 9, NIGHT, 7)
    c.circle(114, 235, 61, CREAM)
    c.circle(138, 215, 54, NIGHT)
    for x, y, r in [(42, 163, 10), (212, 202, 15), (172, 318, 10),
                    (60, 379, 13), (249, 368, 9), (261, 155, 6)]:
        c.polygon([(x, y-r), (x+3, y-3), (x+r, y), (x+3, y+3),
                   (x, y+r), (x-3, y+3), (x-r, y), (x-3, y-3)], CREAM)
    rng = random.Random(13)
    for _ in range(29):
        c.circle(rng.randrange(10, 283), rng.randrange(145, 415), 2, CREAM)
    for i, roof in enumerate([451, 406, 486, 446, 394, 464]):
        x = i * 49
        shade = ["414D72", "354266"][i % 2]
        c.rounded_rect(x, roof, 49, 587 - roof, 0, shade)
        for y in range(roof + 13, 562, 23):
            for dx in (10, 29):
                if rng.random() < 0.32:
                    c.rounded_rect(x + dx, y, 9, 12, 1, GOLD)
    c.rounded_rect(-30, 590, 363, 31, 9, "A46B59", 7)


def clock(c):
    c.circle(885, 150, 83, RUST, 8)
    c.circle(885, 150, 70, CREAM, 5)
    for i in range(12):
        angle = i * math.pi / 6
        dx = math.sin(angle)
        dy = math.cos(angle)
        length = 12 if i % 3 == 0 else 6
        c.thick_line((885 + 57*dx, 150 + 57*dy),
                     (885 + (57-length)*dx, 150 + (57-length)*dy), 5)
    c.polyline([(885, 108), (885, 150), (919, 150)], 9)
    c.circle(885, 150, 7, RUST)


def shelves(c):
    c.rounded_rect(767, 271, 300, 449, 6, "995E52", 8)
    for i, color in enumerate((GOLD, TEAL, RUST)):
        x = 823 + 82 * i
        packet = [(x-35, 299), (x+34, 299), (x+29, 321),
                  (x+37, 420), (x-37, 420), (x-29, 321)]
        c.outlined(packet, color, 6)
        c.thick_line((x-28, 318), (x+28, 318), 4)
        c.circle(x, 364, 22, CREAM)
        bottle = [(x-15, 491), (x+15, 491), (x+15, 527),
                  (x+31, 547), (x+31, 639), (x-31, 639),
                  (x-31, 547), (x-15, 527)]
        c.outlined(bottle, color, 6)
        c.rounded_rect(x-21, 478, 42, 24, 6, CREAM, 5)
        c.rounded_rect(x-28, 562, 56, 49, 0, CREAM)
        c.thick_line((x-18, 547), (x-12, 539), 5, WHITE)
    for y in (420, 638):
        c.rounded_rect(751, y, 300, 31, 5, "D99061", 7)


def store(c):
    c.rounded_rect(135, -45, 606, 104, 18, SLATE, 8)
    c.rounded_rect(154, -34, 568, 78, 16, WHITE, 6)
    window(c)
    shelves(c)
    clock(c)
    c.rounded_rect(-20, 710, 1064, 330, 0, "873D50", 8)
    c.rounded_rect(-20, 710, 1064, 243, 0, "F9DFB4", 8)
    c.thick_line((0, 971), (1024, 971), 6)
    c.ellipse(614, 889, 365, 46, "D2A17F")
    c.ellipse(190, 830, 192, 33, "D2A17F")


def uniform(c):
    c.outlined([(319, 742), (350, 603), (458, 537), (660, 536),
                (757, 600), (822, 745)], TEAL, 9)
    c.outlined([(469, 570), (555, 702), (638, 566)], CREAM)
    c.thick_line((555, 702), (555, 740), 6)
    c.outlined([(408, 658), (506, 640), (514, 686), (416, 704)], CREAM, 6)
    c.circle(560, 722, 6, CREAM)


def ears(c):
    left = [(331, 374), (341, 164), (349, 150), (364, 155), (493, 267)]
    c.outlined(left, FUR, 9)
    c.outlined([(365, 319), (368, 202), (449, 277)], PINK, 6)
    right = [(638, 271), (704, 219), (735, 228), (827, 324),
             (828, 341), (812, 350), (742, 347)]
    c.outlined(right, FUR, 9)
    c.outlined([(688, 285), (721, 251), (799, 327), (739, 321)], PINK, 6)


def eye(c, x, y, tilt):
    c.ellipse(x, y+13, 65, 46, "A47D9A")
    c.ellipse(x, y+4, 66, 42, FUR)
    c.ellipse(x, y, 63, 42, CREAM, 6)
    c.ellipse(x-15, y+20, 16, 18, INK)
    c.circle(x-20, y+15, 4, WHITE)
    lid = [(x-68, y+9-tilt), (x+68, y+9+tilt)]
    c.polygon(lid + [(x+68, y-45), (x-68, y-45)], FUR)
    c.polyline(lid, 10)
    c.thick_line((x-35, y+65), (x-12, y+69), 4, BROWN)


def face(c):
    ears(c)
    c.ellipse(550, 425, 239, 190, FUR, 9)
    c.polygon([(335, 365), (347, 337), (390, 296), (431, 276),
               (466, 266), (478, 283), (361, 391)], FUR)
    for x, depth in [(500, 58), (550, 86), (600, 58)]:
        y = 244 if x == 550 else 250
        c.polygon([(x-17, y), (x+17, y), (x+6, y+depth),
                   (x-5, y+depth)], BROWN)
    for side in (-1, 1):
        for y, offset in [(438, 229), (477, 219), (513, 202)]:
            x = 550 + side * offset
            c.polygon([(x, y-15), (x-side*52, y+1),
                       (x-side*6, y+14)], BROWN)
    c.ellipse(548, 537, 133, 68, CREAM)
    eye(c, 444, 411, -6)
    eye(c, 650, 416, 6)
    c.polyline([(394, 360), (424, 356), (451, 346), (467, 333)], 11)
    c.polyline([(618, 340), (631, 352), (660, 362), (694, 365)], 11)
    c.outlined([(527, 489), (566, 489), (548, 506)], PINK, 6)
    c.thick_line((548, 507), (548, 532), 5)
    c.thick_line((510, 532), (584, 534), 7)
    for side in (-1, 1):
        for dx, y in [(72, 513), (93, 522), (74, 534)]:
            c.circle(548 + dx*side, y, 3.5, BROWN)
        for i in range(3):
            y = 510 + i*19
            c.polyline([(548 + side*114, y), (548 + side*215, y+9),
                        (548 + side*(284-i*13), y+32+i*7)], 4)


def leaning_paw(c):
    c.outlined([(301, 745), (285, 538), (382, 551), (398, 745)], FUR, 8)
    c.ellipse(336, 523, 67, 81, FUR, 8)
    c.rounded_rect(302, 550, 74, 76, 21, FUR)
    for x, y in [(307, 461), (343, 450)]:
        c.thick_line((x, y), (x+7, y+28), 6)
    for y in (617, 652):
        c.polygon([(298, y), (343, y+13), (300, y+24)], BROWN)


def register(c):
    paper = [(101, 570), (100, 532), (82, 493), (94, 477),
             (198, 477), (214, 495), (222, 566)]
    c.outlined(paper, WHITE, 6)
    for y in (503, 522):
        c.polyline([(117, y), (136, y+3), (158, y-2), (184, y)], 4, SLATE)
    c.rounded_rect(18, 737, 317, 100, 15, SLATE, 9)
    c.outlined([(22, 767), (57, 553), (267, 553), (330, 767)], SLATE, 9)
    c.rounded_rect(42, 543, 245, 124, 16, INK)
    c.rounded_rect(56, 557, 217, 96, 9, "96D9BD")
    for x in (96, 125):
        c.thick_line((x, 631), (x+36, 577), 10, WHITE)
    for row in range(2):
        for col in range(5):
            color = [CREAM, CREAM, CREAM, FUR, TEAL][col]
            c.rounded_rect(54+col*49, 677+row*40, 42, 34, 7, color, 5)
    c.rounded_rect(87, 791, 176, 17, 8, INK)


def tail_path():
    controls = [(843, 696, 59), (896, 737, 61), (916, 790, 62),
                (886, 831, 61), (809, 853, 60), (690, 861, 58),
                (431, 866, 48), (316, 863, 25)]
    # Cut corners twice to soften the turn around the scanner hand.
    for _ in range(2):
        smooth = [controls[0]]
        for start, end in zip(controls, controls[1:]):
            for fraction in (0.25, 0.75):
                smooth.append(tuple(a + (b-a)*fraction for a, b in zip(start, end)))
        controls = smooth + [controls[-1]]
    for start, end in zip(controls, controls[1:]):
        steps = math.ceil(math.dist(start, end) / 4)
        for i in range(steps):
            yield tuple(a + (b-a)*i/steps for a, b in zip(start, end))
    yield controls[-1]


def tail(c):
    for border in (8, 0):
        for x, y, radius in tail_path():
            c.circle(x, y, radius+border, INK if border else FUR)
    for i, x in enumerate((439, 499, 566, 633)):
        height = 47 + i*2
        y = 866 - i
        width = (28, 39, 23, 36)[i]
        c.polygon([(x-width/2-6, y-height), (x+width/2-6, y-height),
                   (x+width/2+6, y+height), (x-width/2+6, y+height)], BROWN)
    c.thick_line((398, 865), (693, 865), 14, RED)
    c.thick_line((398, 865), (693, 865), 4, WHITE)


def scanner(c):
    c.ellipse(805, 704, 74, 63, FUR, 8)
    c.outlined([(713, 649), (752, 614), (837, 717), (801, 749)], SLATE, 9)
    c.ellipse(772, 700, 47, 49, FUR, 7)
    for y in (685, 710):
        c.thick_line((733, y), (759, y+5), 6)
    c.outlined([(628, 644), (675, 575), (695, 570), (775, 620),
                (781, 640), (733, 703), (711, 705), (632, 659)], SLATE, 10)
    c.thick_line((644, 652), (718, 697), 29)
    c.thick_line((646, 653), (712, 693), 11, RED)
    c.thick_line((691, 593), (731, 618), 7, "898399")


def main():
    canvas = Canvas("C9A189")
    store(canvas)
    uniform(canvas)
    face(canvas)
    leaning_paw(canvas)
    register(canvas)
    canvas.polygon([(641, 660), (711, 699), (688, 865), (396, 865)], "FFBAB2")
    tail(canvas)
    scanner(canvas)
    canvas.grain()
    save(canvas)


if __name__ == "__main__":
    main()
