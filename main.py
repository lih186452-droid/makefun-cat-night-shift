"""The 3 A.M. Checkout."""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw


INK = "#30263E"
WALL = "#CF9F87"
WOOD = "#925668"
NIGHT = "#253457"
CREAM = "#FFF0CF"
PAPER = "#FFF9E9"
ORANGE = "#EA9650"
RUST = "#B95736"
PINK = "#E78B81"
TEAL = "#348D87"
DARK_TEAL = "#226467"
MINT = "#9CDEBE"
SLATE = "#514A63"
SHADOW = "#D99D79"
BAR = "#583039"
canvas = Image.new("RGB", (2048, 2048), WALL)
pen = ImageDraw.Draw(canvas)


def scaled(values):
    return tuple(round(value * 2) for value in values)


def box(bounds, color, radius=10, width=7):
    pen.rounded_rectangle(
        scaled(bounds), radius * 2, color, INK, width * 2
    )


def oval(bounds, color, width=0):
    pen.ellipse(scaled(bounds), color, INK, width * 2)


def stroke(points, color=INK, width=7):
    pixels = [scaled(point) for point in points]
    pen.line(pixels, color, width * 2, joint="curve")
    for x, y in (pixels[0], pixels[-1]):
        pen.ellipse((x - width, y - width, x + width, y + width), color)


def path(start, *segments, fill=None, width=7, color=INK):
    """Join straight endpoints and cubic Bezier segments."""
    points = [start]
    for segment in segments:
        if len(segment) == 2:
            points.append(segment)
            continue
        x, y = points[-1]
        a, b, c, d, end_x, end_y = segment
        for step in range(1, 33):
            t = step / 32
            u = 1 - t
            px = u**3 * x + 3*u*u*t*a + 3*u*t*t*c + t**3 * end_x
            py = u**3 * y + 3*u*u*t*b + 3*u*t*t*d + t**3 * end_y
            points.append((px, py))
    if fill:
        points.append(start)
        pen.polygon([scaled(point) for point in points], fill)
    if width:
        stroke(points, color, width)


def draw_background():
    box((-38, 107, 310, 656), WOOD, 18)
    box((-30, 128, 290, 632), NIGHT, 8)
    oval((55, 184, 163, 293), CREAM)
    oval((89, 161, 186, 266), NIGHT)
    stars = [(33, 325), (206, 190), (183, 355), (241, 290), (47, 159)]
    for x, y in stars:
        path((x, y-12), (x+3, y-3), (x+9, y), (x+3, y+3),
             (x, y+12), (x-3, y+3), (x-9, y), (x-3, y-3),
             fill=CREAM, width=0)
    for x, y in [(84, 390), (234, 404), (154, 169), (36, 236), (177, 295)]:
        oval((x, y, x+5, y+5), PAPER)
    for x, y in [(-10, 467), (69, 421), (151, 512), (226, 462)]:
        box((x, y, x+84, 629), "#414665", 2, 0)
        for offset in (13, 43):
            box((x+offset, y+20, x+offset+14, y+42), "#DCA674", 2, 0)
    box((-20, 619, 329, 650), WOOD)
    box((76, -55, 757, 75), SLATE, 23)
    box((94, -21, 739, 57), CREAM, 16)
    stroke([(120, 29), (711, 29)], PAPER, 16)
    oval((807, 47, 997, 237), WOOD, 7)
    oval((819, 59, 985, 225), CREAM, 5)
    for index in range(12):
        angle = index * math.pi / 6
        dx = math.cos(angle)
        dy = math.sin(angle)
        length = 56 if index % 3 == 0 else 63
        stroke([(902+length*dx, 142+length*dy), (902+69*dx, 142+69*dy)], width=5)
    stroke([(902, 94), (902, 142), (939, 142)], width=9)
    oval((893, 133, 911, 151), INK)


def draw_shelves():
    colors = ["#C97366", "#E9B45D", "#759787", "#C97D69"]
    for index, shade in enumerate(colors):
        x = 727 + 85 * index
        path((x, 277), (x+79, 273), (x+74, 338), (x+82, 396),
             (x, 399), (x+5, 336), fill=shade, width=5)
        stroke([(x+4, 294), (x+76, 291)], width=4)
        oval((x+17, 312, x+62, 359), CREAM)
        stroke([(x+29, 341), (x+49, 328)], shade, 9)
        box((x+21, 454, x+55, 523), shade, 6, 5)
        box((x+17, 448, x+59, 469), SLATE, 5, 5)
        box((x+4, 494, x+72, 620), shade, 20, 5)
        box((x+5, 531, x+71, 587), CREAM, 4, 4)
        oval((x+24, 545, x+52, 573), shade)
    for y in (394, 616):
        box((691, y, 1050, y+30), WOOD, 5)
        stroke([(704, y+9), (1024, y+9)], "#D78770", 5)


def draw_body():
    path((341, 755), (338, 565, 398, 528, 534, 526),
         (740, 506, 796, 598, 812, 754), fill=TEAL, width=9)
    path((445, 564), (545, 692), (652, 568), fill=CREAM)
    path((443, 558), (416, 642), (478, 634), (545, 692), fill=DARK_TEAL)
    path((650, 555), (690, 619), (619, 624), (545, 692), fill=DARK_TEAL)
    stroke([(545, 694), (545, 746)], width=6)
    path((424, 661), (512, 652), (516, 693), (428, 702), fill=CREAM, width=6)


def draw_eye(x, y):
    path((x-62, y+18), (x-54, y+75, x+45, y+75, x+61, y+15),
         fill="#B78FA4", width=5)
    path((x-64, y+4), (x-55, y+61, x+57, y+57, x+64, y+4),
         fill=CREAM)
    oval((x-7, y+2, x+27, y+42), INK)
    path((x-69, y+17), (x-63, y-79, x+57, y-79, x+67, y+22),
         fill="#DF8045", width=7)
    stroke([(x-72, y+17), (x+70, y+22)], width=10)
    path((x-31, y-23), (x-13, y-31, x+9, y-30, x+25, y-21),
         color=RUST, width=4)
    path((x-42, y+60), (x-27, y+69, x-9, y+70, x+4, y+69), width=4)


def draw_cat_head():
    path((331, 375), (310, 300, 318, 167, 349, 137),
         (373, 119, 455, 209, 478, 239),
         (553, 220, 662, 239, 706, 291),
         (749, 319, 782, 390, 778, 456),
         (800, 562, 683, 603, 554, 601),
         (391, 607, 277, 546, 331, 375), fill=ORANGE, width=10)
    path((353, 326), (340, 282, 343, 206, 359, 183),
         (383, 195, 415, 240, 428, 263),
         (397, 273, 373, 301, 353, 326), fill=PINK, width=6)
    path((638, 264), (682, 223, 774, 237, 843, 307),
         (863, 333, 794, 385, 764, 390),
         (740, 320, 701, 291, 638, 264), fill=ORANGE, width=9)
    path((704, 280), (747, 276, 793, 303, 810, 323),
         (807, 338, 783, 351, 767, 355),
         (754, 327, 735, 302, 704, 280), fill=PINK, width=5)
    for x, y, depth in [(481, 244, 60), (537, 238, 86), (595, 242, 58)]:
        path((x-20, y), (x-16, y+depth, x+12, y+depth, x+20, y),
             fill=RUST, width=0)
    for y in (443, 486):
        path((772, y), (695, y+10, 699, y+29, 772, y+25),
             fill=RUST, width=0)
        path((325, y), (392, y+5, 398, y+23, 325, y+26),
             fill=RUST, width=0)
    path((407, 550), (404, 499, 481, 485, 548, 502),
         (646, 479, 712, 525, 676, 573),
         (622, 603, 449, 609, 407, 550), fill=CREAM, width=0)
    draw_eye(447, 413)
    draw_eye(650, 417)
    path((391, 353), (419, 352, 451, 337, 468, 322), width=10)
    path((629, 326), (646, 344, 682, 354, 704, 355), width=10)
    path((527, 498), (531, 489, 566, 489, 570, 498),
         (572, 505, 555, 519, 549, 519),
         (542, 519, 525, 505, 527, 498), fill="#AF625D", width=6)
    stroke([(549, 520), (549, 540)], width=6)
    stroke([(510, 540), (589, 542)], width=7)
    for x in (465, 617):
        for dx, dy in [(0, 0), (17, -5), (10, 14)]:
            oval((x+dx, 519+dy, x+dx+6, 525+dy), BAR)
    for offset in (0, 23):
        path((685, 513+offset), (750, 514+offset, 791, 540+offset, 811, 565+offset), width=5)
        path((410, 508+offset), (345, 509+offset, 296, 530+offset, 264, 566+offset), width=5)


def draw_counter():
    box((-30, 718, 1057, 1011), CREAM, 4, 9)
    box((-30, 957, 1062, 1060), "#803F4C", 6, 9)
    stroke([(0, 978), (1024, 978)], "#AB6159", 9)
    oval((48, 768, 444, 846), SHADOW)
    oval((679, 741, 949, 799), SHADOW)


def draw_supporting_paw():
    path((272, 734), (265, 679, 310, 627, 305, 571),
         (273, 498, 309, 454, 339, 477),
         (357, 456, 385, 479, 380, 503),
         (422, 503, 422, 555, 389, 582),
         (378, 634, 415, 710, 393, 746),
         (371, 782, 283, 779, 272, 734), fill=ORANGE, width=9)
    path((339, 477), (349, 484, 350, 497, 347, 508), width=6)
    path((380, 503), (380, 510, 377, 520, 373, 525), width=6)
    for y in (627, 663):
        path((309, y), (369, y+2, 360, y+19, 302, y+23), fill=RUST, width=0)


def draw_till():
    path((96, 582), (88, 503), (85, 475, 65, 469, 48, 466),
         (141, 457), (187, 452, 195, 496, 192, 578), fill=PAPER)
    stroke([(110, 490), (137, 486), (161, 488)], width=4)
    stroke([(116, 510), (145, 507), (168, 508)], width=4)
    box((49, 537, 272, 706), SLATE, 18, 9)
    box((68, 558, 253, 637), MINT, 9)
    stroke([(103, 615), (133, 578)], PAPER, 9)
    stroke([(134, 615), (164, 578)], PAPER, 6)
    box((21, 730, 330, 825), SLATE, 12, 9)
    path((25, 736), (51, 657), (270, 657), (325, 736), fill="#807187")
    for row in range(2):
        for column in range(6):
            x = 63 + 37 * column - row * 6
            y = 669 + row * 29
            shade = CREAM
            if column == 5:
                shade = ORANGE
            elif column == 4:
                shade = MINT
            box((x, y, x+29, y+21), shade, 5, 4)
    box((48, 754, 302, 804), "#665A71", 8, 5)
    box((107, 772, 248, 785), INK, 6, 0)


def draw_tail():
    oval((291, 836, 954, 945), SHADOW)
    path((786, 691), (903, 644, 1004, 706, 968, 827),
         (931, 949, 660, 939, 484, 923),
         (394, 915, 341, 893, 308, 863),
         (290, 843, 317, 832, 357, 839),
         (507, 855, 784, 830, 833, 788),
         (874, 756, 829, 741, 783, 750), fill=ORANGE, width=10)
    for x, thickness in [(475, 26), (531, 36), (600, 24), (653, 39)]:
        top = 842 - (x-475) * 0.07
        bottom = 920 + (x-475) * 0.032
        path((x, top), (x+thickness, top-3),
             (x+thickness-13, top+25, x+thickness-10, bottom-21, x+thickness, bottom),
             (x, bottom), (x-12, bottom-27, x-11, top+25, x, top),
             fill=BAR, width=0)


def draw_tail_and_scanner():
    draw_tail()
    path((742, 626), (822, 600, 906, 673, 868, 744),
         (850, 777, 780, 790, 737, 754), fill=ORANGE, width=9)
    path((670, 650), (734, 615), (815, 740),
         (820, 765, 778, 782, 764, 766), fill=SLATE, width=9)
    path((709, 699), (728, 655, 795, 643, 815, 680),
         (839, 717, 773, 764, 735, 748),
         (711, 746, 698, 723, 709, 699), fill=ORANGE, width=8)
    path((714, 735), (715, 720, 725, 710, 745, 704), width=6)
    path((739, 748), (740, 737, 750, 727, 765, 722), width=6)
    light = ImageDraw.Draw(canvas, "RGBA")
    beam = [(607, 684), (683, 713), (721, 866), (418, 887)]
    light.polygon([scaled(point) for point in beam], (255, 78, 78, 68))
    path((578, 665), (610, 590), (625, 563, 658, 565, 684, 578),
         (740, 605), (763, 622, 739, 667, 692, 716), fill=SLATE, width=10)
    path((582, 645), (705, 690), (691, 729), (566, 683), fill=INK)
    stroke([(591, 669), (678, 701)], "#E57575", 10)
    stroke([(635, 594), (679, 609)], "#96899B", 9)
    line = [(418, 887), (721, 866)]
    stroke(line, "#FF263D", 15)
    stroke(line, PAPER, 4)


def add_grain(image):
    rng = random.Random(300)
    pixels = image.load()
    for _ in range(105000):
        x = rng.randrange(1024)
        y = rng.randrange(1024)
        change = rng.choice((-6, -4, 4, 6))
        pixels[x, y] = tuple(value + change for value in pixels[x, y])


def main():
    draw_background()
    draw_shelves()
    draw_body()
    draw_cat_head()
    draw_counter()
    draw_supporting_paw()
    draw_till()
    draw_tail_and_scanner()
    image = canvas.resize((1024, 1024), Image.Resampling.LANCZOS)
    add_grain(image)
    for directory in (Path("/output"), Path("output")):
        try:
            directory.mkdir(exist_ok=True)
            image.save(directory / "entry.png", optimize=True)
            return
        except OSError:
            if not directory.is_absolute():
                raise


if __name__ == "__main__":
    main()
