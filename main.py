"""The 3 A.M. Checkout. All measurements on the drawing board are in print pixels."""

import math
import random
import struct
import zlib
from pathlib import Path


HUE_INK = 0x30263E
HUE_TAIL = 0xEA9650
HUE_VEST = 0x348D87
HUE_MILK = 0xFFF0CD
HUE_MOON = 0xFFE39A
HUE_SKY = 0x253457
HUE_WALL = 0xD7AA7F
HUE_ROSE = 0xF48B81
HUE_RUST = 0xCA5940
HUE_HONEY = 0xE9AC39
HUE_FUR = 0xAB4F30
HUE_COCOA = 0x773D35
HUE_SLATE = 0x596078
HUE_EDGE = 0x85879A
HUE_SHADOW = 0xDAB183
HUE_LASER = 0xFF4055
HUE_PAPER = 0xFFFCED


class Sheet:
    """Store twice the print resolution until the last coat of ink dries."""

    def __init__(self):
        self.row_pitch = 2048 * 3
        self.pigment = bytearray(2048 * self.row_pitch)

    def wash_span(self, sample_row, start_edge, stop_edge, tint):
        first_sample = max(0, round(start_edge * 2))
        after_sample = min(2048, round(stop_edge * 2))
        if first_sample >= after_sample:
            return
        row_origin = sample_row * self.row_pitch
        byte_start = row_origin + first_sample * 3
        byte_stop = row_origin + after_sample * 3
        self.pigment[byte_start:byte_stop] = tint.to_bytes(3, "big") * (after_sample - first_sample)

    def box_wash(self, west, north, east, south, tint):
        for sample_row in range(max(0, round(2 * north)), min(2048, round(2 * south))):
            self.wash_span(sample_row, west, east, tint)

    def poly_wash(self, outline, tint):
        """Pair crossings at sample centres, counting a shared vertex only once."""
        first_row = max(0, round(2 * min(vertex[1] for vertex in outline)))
        final_row = min(2048, round(2 * max(vertex[1] for vertex in outline)))
        segments = list(zip(outline, outline[1:] + outline[:1]))
        for sample_row in range(first_row, final_row):
            cut_level = sample_row / 2 + 0.25
            crossings = []
            for (west_x, west_y), (east_x, east_y) in segments:
                if (west_y > cut_level) != (east_y > cut_level):
                    fraction = (cut_level - west_y) / (east_y - west_y)
                    crossings.append(west_x + fraction * (east_x - west_x))
            crossings.sort()
            for cut_index in range(0, len(crossings), 2):
                self.wash_span(sample_row, crossings[cut_index], crossings[cut_index + 1], tint)

    def oval_wash(self, axis_x, axis_y, reach_x, reach_y, tint):
        first_row = max(0, round((axis_y - reach_y) * 2))
        final_row = min(2048, round((axis_y + reach_y) * 2))
        for sample_row in range(first_row, final_row):
            relative_y = (sample_row / 2 + 0.25 - axis_y) / reach_y
            chord_half = reach_x * math.sqrt(max(0, 1 - relative_y ** 2))
            self.wash_span(sample_row, axis_x - chord_half, axis_x + chord_half, tint)

    def disc_wash(self, axis_x, axis_y, reach, tint):
        self.oval_wash(axis_x, axis_y, reach, reach, tint)

    def capsule(self, from_x, from_y, to_x, to_y, weight=7, tint=HUE_INK):
        delta_x = to_x - from_x
        delta_y = to_y - from_y
        ratio = weight / (2 * math.hypot(delta_x, delta_y))
        across_x = -delta_y * ratio
        across_y = delta_x * ratio
        ribbon = [
            (from_x + across_x, from_y + across_y),
            (to_x + across_x, to_y + across_y),
            (to_x - across_x, to_y - across_y),
            (from_x - across_x, from_y - across_y),
        ]
        self.poly_wash(ribbon, tint)
        self.disc_wash(from_x, from_y, weight / 2, tint)
        self.disc_wash(to_x, to_y, weight / 2, tint)

    def ring_oval(self, axis_x, axis_y, reach_x, reach_y, tint, rim=7):
        self.oval_wash(axis_x, axis_y, reach_x, reach_y, HUE_INK)
        self.oval_wash(axis_x, axis_y, reach_x - rim, reach_y - rim, tint)

    def ring_poly(self, outline, tint, rim=7):
        self.poly_wash(outline, tint)
        for start_vertex, end_vertex in zip(outline, outline[1:] + outline[:1]):
            self.capsule(*start_vertex, *end_vertex, rim)

    def speckle(self, west, north, east, south, quantity, tint):
        scatter = random.Random(312 + west)
        for dot_index in range(quantity):
            dot_x = scatter.uniform(west, east)
            dot_y = scatter.uniform(north, south)
            self.disc_wash(dot_x, dot_y, scatter.uniform(0.6, 2), tint)

    def halve(self):
        """Average four samples of the same channel before packing each row."""
        print_rows = bytearray()
        source_bytes = self.pigment
        for upper_start in range(0, len(source_bytes), self.row_pitch * 2):
            print_rows.append(0)
            for pixel_start in range(upper_start, upper_start + self.row_pitch, 6):
                for channel_index in range(pixel_start, pixel_start + 3):
                    below_index = channel_index + self.row_pitch
                    upper_pair = source_bytes[channel_index] + source_bytes[channel_index + 3]
                    lower_pair = source_bytes[below_index] + source_bytes[below_index + 3]
                    print_rows.append((upper_pair + lower_pair + 2) // 4)
        return print_rows

    def png_bytes(self):
        def packet(tag_bytes, contents):
            payload_size = struct.pack(">I", len(contents))
            checksum_bytes = struct.pack(">I", zlib.crc32(tag_bytes + contents))
            return payload_size + tag_bytes + contents + checksum_bytes

        file_mark = bytes.fromhex("89504e470d0a1a0a")
        print_info = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
        packed_rows = zlib.compress(self.halve(), 7)
        return file_mark + packet(b"IHDR", print_info) + packet(b"IDAT", packed_rows) + packet(b"IEND", b"")


def paint_room(board):
    board.box_wash(0, 0, 1024, 1024, HUE_WALL)
    board.speckle(0, 0, 1024, 715, 940, 0xC79570)
    board.box_wash(53, 0, 760, 68, 0xB98263)
    board.ring_poly([(30, -9), (751, -9), (732, 52), (47, 52)], HUE_SLATE)
    board.capsule(72, 21, 706, 21, 39)
    board.capsule(72, 21, 706, 21, 27, HUE_PAPER)


def paint_window(board):
    board.box_wash(0, 103, 319, 619, HUE_INK)
    board.box_wash(0, 111, 311, 610, HUE_SLATE)
    board.box_wash(0, 124, 298, 598, HUE_INK)
    board.box_wash(0, 131, 291, 590, HUE_SKY)
    board.speckle(4, 137, 283, 422, 52, HUE_MILK)
    board.disc_wash(101, 226, 53, HUE_MOON)
    board.disc_wash(122, 209, 47, HUE_SKY)
    for star_x, star_y in [(39, 319), (202, 180), (223, 312), (169, 262)]:
        board.capsule(star_x, star_y - 8, star_x, star_y + 8, 4, HUE_MOON)
        board.capsule(star_x - 6, star_y, star_x + 6, star_y, 4, HUE_MOON)

    for block_left, roof_top in [(0, 410), (62, 351), (130, 452), (182, 386), (253, 330)]:
        board.box_wash(block_left, roof_top, min(291, block_left + 72), 590, 0x161F3B)
        for pane_top in range(roof_top + 16, 540, 34):
            for pane_left in range(block_left + 11, min(280, block_left + 59), 21):
                pane_tint = HUE_MOON if (pane_left + pane_top) % 5 < 2 else 0x384568
                board.box_wash(pane_left, pane_top, pane_left + 10, pane_top + 16, pane_tint)


def paint_shelving(board):
    board.box_wash(780, 260, 1024, 723, HUE_INK)
    board.box_wash(789, 270, 1024, 709, 0x885554)
    for ledge_top in [260, 446, 660]:
        board.ring_poly([(769, ledge_top), (1031, ledge_top),
                         (1031, ledge_top + 22), (769, ledge_top + 22)], 0xBF7957)

    for item_x, wrapper_tint in zip([827, 904, 981], [HUE_HONEY, HUE_VEST, HUE_RUST]):
        snack_profile = [
            (item_x - 34, 311), (item_x + 32, 308), (item_x + 28, 336),
            (item_x + 34, 445), (item_x - 33, 445), (item_x - 27, 338),
        ]
        board.ring_poly(snack_profile, wrapper_tint, 6)
        for crimp_y in [325, 431]:
            board.capsule(item_x - 23, crimp_y, item_x + 23, crimp_y - 1, 4)
        board.disc_wash(item_x, 377, 21, HUE_MILK)
        bottle_profile = [
            (item_x - 16, 511), (item_x + 16, 511), (item_x + 16, 537),
            (item_x + 30, 555), (item_x + 30, 657), (item_x - 30, 657),
            (item_x - 30, 555), (item_x - 16, 537),
        ]
        board.ring_poly(bottle_profile, wrapper_tint, 6)
        board.box_wash(item_x - 27, 573, item_x + 27, 624, HUE_MILK)
        board.capsule(item_x - 13, 508, item_x + 13, 508, 25)
        board.capsule(item_x - 13, 508, item_x + 13, 508, 13, HUE_EDGE)


def paint_clock(board):
    board.disc_wash(891, 160, 85, 0xB88062)
    board.ring_oval(885, 150, 86, 86, HUE_RUST)
    board.ring_oval(885, 150, 72, 72, HUE_MILK, 5)
    for hour_index in range(12):
        tick_angle = hour_index * math.pi / 6
        unit_x = math.cos(tick_angle)
        unit_y = math.sin(tick_angle)
        board.capsule(885 + 54 * unit_x, 150 + 54 * unit_y,
                      885 + 60 * unit_x, 150 + 60 * unit_y, 5)
    board.capsule(885, 150, 885, 103, 8)
    board.capsule(885, 150, 922, 150, 10)
    board.disc_wash(885, 150, 10, HUE_INK)
    board.disc_wash(885, 150, 5, HUE_RUST)


def paint_counter(board):
    board.box_wash(0, 708, 1024, 1024, HUE_INK)
    board.box_wash(0, 716, 1024, 941, HUE_MILK)
    board.box_wash(0, 949, 1024, 1024, 0x873D50)
    board.box_wash(0, 949, 1024, 966, 0x672F48)
    board.speckle(0, 720, 1024, 938, 355, HUE_SHADOW)
    board.oval_wash(193, 828, 193, 32, HUE_SHADOW)
    board.oval_wash(608, 867, 323, 61, HUE_SHADOW)
    board.oval_wash(569, 746, 313, 42, HUE_SHADOW)


def paint_register(board):
    receipt_edge = [
        (101, 562), (93, 485), (75, 462), (98, 468), (115, 456),
        (132, 465), (150, 453), (169, 462), (184, 453), (202, 479), (213, 562),
    ]
    board.ring_poly(receipt_edge, HUE_PAPER)
    for mark_y in [492, 515]:
        board.capsule(117, mark_y, 141, mark_y - 5, 5, HUE_SLATE)
        board.capsule(141, mark_y - 5, 152, mark_y, 5, HUE_SLATE)
        board.capsule(152, mark_y, 177, mark_y - 6, 5, HUE_SLATE)

    board.ring_poly([(22, 759), (328, 759), (328, 832), (22, 832)], HUE_SLATE)
    board.capsule(84, 801, 260, 801, 16)
    board.ring_poly([(52, 656), (289, 656), (328, 772), (22, 772)], HUE_EDGE)
    board.ring_poly([(49, 546), (286, 546), (291, 665), (51, 665)], HUE_SLATE)
    board.ring_poly([(69, 565), (265, 565), (268, 644), (70, 644)], 0x91DCC0)
    board.capsule(94, 618, 125, 584, 10, HUE_PAPER)
    board.capsule(124, 616, 144, 594, 7, HUE_PAPER)
    for key_row in range(2):
        key_top = 682 + key_row * 40
        for key_column in range(5):
            key_left = 62 + key_column * 46
            key_tint = HUE_MILK
            if key_column == 4:
                key_tint = [HUE_TAIL, HUE_VEST][key_row]
            board.ring_poly([(key_left, key_top), (key_left + 34, key_top),
                             (key_left + 37, key_top + 24), (key_left - 3, key_top + 24)], key_tint, 5)


def paint_cat(board):
    # The waistcoat peeks out below the chin.
    board.ring_poly([(347, 714), (365, 618), (422, 552), (674, 540),
                     (735, 590), (788, 714)], HUE_VEST)
    board.ring_poly([(484, 566), (622, 572), (562, 689)], HUE_MILK)
    board.capsule(562, 690, 562, 711, 6)
    board.ring_poly([(442, 651), (516, 641), (521, 680), (447, 690)], HUE_MILK, 6)

    head_centre_x = 547
    head_centre_y = 422
    left_peak = [(326, 379), (339, 174), (351, 163), (480, 267)]
    right_peak = [(595, 263), (702, 196), (741, 215), (765, 388)]
    for ear_shape in [left_peak, right_peak]:
        board.ring_poly(ear_shape, HUE_TAIL, 9)
    board.ring_poly([(355, 329), (362, 212), (437, 278)], HUE_ROSE, 6)
    board.ring_oval(head_centre_x, head_centre_y, 238, 188, HUE_TAIL, 9)
    board.poly_wash([(330, 385), (334, 327), (448, 258), (477, 273)], HUE_TAIL)
    board.poly_wash([(605, 273), (691, 218), (757, 356)], HUE_TAIL)
    board.ring_poly([(681, 215), (713, 200), (748, 210), (800, 297),
                     (794, 319), (777, 321), (706, 279)], HUE_TAIL, 8)
    board.poly_wash([(707, 235), (763, 294), (717, 272)], HUE_ROSE)

    for stripe_left, stripe_end in [(476, 296), (527, 323), (580, 297)]:
        stripe_top = 245 + abs(stripe_left - 527) * 0.24
        board.poly_wash([(stripe_left, stripe_top), (stripe_left + 37, stripe_top - 1),
                         (stripe_left + 23, stripe_end), (stripe_left + 13, stripe_end)], HUE_FUR)
    for cheek_x, inward_step in [(321, 1), (773, -1)]:
        for cheek_y in [413, 454]:
            board.poly_wash([(cheek_x, cheek_y), (cheek_x + inward_step * 58, cheek_y + 14),
                             (cheek_x + inward_step * 6, cheek_y + 33)], HUE_FUR)

    for gaze_x, tilt_sign in [(452, 1), (643, -1)]:
        board.oval_wash(gaze_x, 435, 64, 37, 0xB48798)
        board.ring_oval(gaze_x, 404, 67, 53, HUE_MILK)
        board.oval_wash(gaze_x + tilt_sign * 13, 430, 14, 21, HUE_INK)
        lid_left = 398 + tilt_sign * 9
        lid_right = 398 - tilt_sign * 9
        board.poly_wash([(gaze_x - 72, 345), (gaze_x + 72, 345),
                         (gaze_x + 72, lid_right), (gaze_x - 72, lid_left)], HUE_TAIL)
        board.capsule(gaze_x - 70, lid_left, gaze_x + 70, lid_right, 10)
        board.capsule(gaze_x - 31, 349 + tilt_sign * 9, gaze_x + 24, 349 - tilt_sign * 9, 9)
        board.capsule(gaze_x - 20, 478, gaze_x + 14, 480, 4, HUE_FUR)

    board.oval_wash(547, 530, 112, 66, HUE_MILK)
    board.ring_poly([(525, 478), (569, 478), (549, 497)], HUE_ROSE, 6)
    board.capsule(521, 532, 573, 532, 7)
    for side_sign in [-1, 1]:
        for spot_x, spot_y in [(58, 509), (74, 520), (54, 528)]:
            board.disc_wash(547 + side_sign * spot_x, spot_y, 3.5, HUE_COCOA)
        for whisker_index in range(3):
            whisker_y = 494 + whisker_index * 21
            board.capsule(547 + side_sign * 133, whisker_y,
                          547 + side_sign * 264, whisker_y + 28 * (whisker_index - 1), 5)

    # A bent wrist bears the weight of the whole night shift.
    board.capsule(373, 708, 393, 553, 107)
    board.capsule(373, 708, 393, 553, 92, HUE_TAIL)
    board.ring_oval(383, 532, 69, 77, HUE_TAIL)
    board.oval_wash(392, 590, 40, 56, HUE_TAIL)
    board.capsule(354, 469, 358, 493, 6)
    board.capsule(391, 462, 391, 488, 6)
    for band_y in [642, 676]:
        board.poly_wash([(342, band_y), (390, band_y + 17), (338, band_y + 23)], HUE_FUR)


def paint_tail(board):
    """Trace the bend from the hip round to the narrow end on the laminate."""
    spine_samples = []
    for step_index in range(81):
        bend_angle = math.pi * step_index / 80
        bend_x = 778 + 131 * math.sin(bend_angle)
        bend_y = 755 - 101 * math.cos(bend_angle)
        spine_samples.append((bend_x, bend_y, 64 - step_index / 16))
    for step_index in range(1, 145):
        travel_ratio = step_index / 144
        sweep_x = 778 - 463 * travel_ratio
        sweep_y = 856 + 10 * travel_ratio
        brush_size = 59 - 38 * travel_ratio ** 3
        spine_samples.append((sweep_x, sweep_y, brush_size))
    for outer_extra, tail_tint in [(8, HUE_INK), (0, HUE_TAIL)]:
        for sample_x, sample_y, brush_size in spine_samples:
            board.disc_wash(sample_x, sample_y, brush_size + outer_extra, tail_tint)

    for stripe_left in [424, 487, 550, 613]:
        travel_ratio = (778 - stripe_left) / 463
        centre_level = 856 + 10 * travel_ratio
        stripe_half = 59 - 38 * travel_ratio ** 3
        stripe_top = centre_level - stripe_half
        stripe_base = centre_level + stripe_half
        board.poly_wash([(stripe_left, stripe_top), (stripe_left + 37, stripe_top - 4),
                         (stripe_left + 29, centre_level), (stripe_left + 39, stripe_base + 3),
                         (stripe_left + 4, stripe_base), (stripe_left - 4, centre_level)], HUE_COCOA)


def cast_beam(board):
    """Let the bands show through the light all the way to the scan line."""
    beam_outline = [(624, 664), (697, 707), (671, 856), (397, 866)]
    beam_mask = Sheet()
    beam_mask.poly_wash(beam_outline, HUE_PAPER)
    light_channels = (255, 150, 165)
    for sample_row in range(1328, 1732):
        row_origin = sample_row * board.row_pitch
        for sample_column in range(794, 1394):
            pixel_start = row_origin + sample_column * 3
            if not beam_mask.pigment[pixel_start]:
                continue
            for channel_offset, light_value in enumerate(light_channels):
                byte_index = pixel_start + channel_offset
                surface_value = board.pigment[byte_index]
                board.pigment[byte_index] = (surface_value * 3 + light_value * 2) // 5


def paint_scanner(board):
    board.capsule(707, 633, 788, 689, 116)
    board.capsule(707, 633, 788, 689, 101, HUE_TAIL)
    board.capsule(688, 649, 797, 724, 61)
    board.capsule(688, 649, 797, 724, 43, 0x464059)
    board.ring_oval(784, 695, 49, 55, HUE_TAIL)
    board.capsule(745, 675, 771, 685, 6)
    board.capsule(744, 706, 767, 714, 6)
    cast_beam(board)
    board.ring_poly([(592, 667), (648, 585), (678, 579), (751, 625),
                     (747, 653), (700, 728)], 0x393449, 9)
    board.capsule(660, 603, 723, 644, 10, HUE_SLATE)
    board.capsule(614, 658, 694, 705, 26)
    board.capsule(614, 658, 694, 705, 13, HUE_LASER)
    board.capsule(397, 866, 671, 856, 19, HUE_LASER)
    board.capsule(397, 866, 671, 856, 6, HUE_PAPER)


def build_picture():
    board = Sheet()
    paint_room(board)
    paint_window(board)
    paint_shelving(board)
    paint_clock(board)
    paint_counter(board)
    paint_tail(board)
    paint_cat(board)
    paint_register(board)
    paint_scanner(board)
    return board.png_bytes()


def store_picture(png_data):
    for target_folder in [Path("/output"), Path("output")]:
        try:
            target_folder.mkdir(parents=True, exist_ok=True)
            destination_path = target_folder / "entry.png"
            destination_path.write_bytes(png_data)
            return
        except OSError:
            if not target_folder.is_absolute():
                raise


if __name__ == "__main__":
    store_picture(build_picture())
