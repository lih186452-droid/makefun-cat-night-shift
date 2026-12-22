"""The 3 A.M. Checkout. All measurements are in finished poster units."""

import math
import random
import struct
import zlib
from pathlib import Path


HUE_INK = bytes.fromhex("30263E")
HUE_TAIL = bytes.fromhex("EA9650")
HUE_VEST = bytes.fromhex("348D87")
HUE_MILK = bytes.fromhex("FFF0CA")
HUE_PAPER = bytes.fromhex("FFFAE4")
HUE_SKY = bytes.fromhex("253457")
HUE_WALL = bytes.fromhex("E9B989")
HUE_TRIM = bytes.fromhex("A66051")
HUE_GOLD = bytes.fromhex("F6BC48")
HUE_RUST = bytes.fromhex("D96045")
HUE_EAR = bytes.fromhex("F48B81")
HUE_TABBY = bytes.fromhex("AA5038")
HUE_BARS = bytes.fromhex("673740")
HUE_BAGS = bytes.fromhex("BB93AF")
HUE_SLATE = bytes.fromhex("70677D")
HUE_EDGE = bytes.fromhex("49455F")
HUE_MINT = bytes.fromhex("87DFCB")
HUE_SHADOW = bytes.fromhex("E2B78E")
HUE_BEAM = bytes.fromhex("FF4055")
HUE_POOL = bytes.fromhex("FFBAB1")


class Sheet:
    """Keep two samples along each axis until the ink has dried."""

    def __init__(self):
        self.row_pitch = 2048 * 3
        self.pigment_map = bytearray(self.row_pitch * 2048)

    def wash_span(self, sample_row, first_sample, after_sample, hue_mix):
        start_column = max(0, round(first_sample))
        stop_column = min(2048, round(after_sample))
        if stop_column <= start_column:
            return
        first_byte = sample_row * self.row_pitch + start_column * 3
        run_length = stop_column - start_column
        self.pigment_map[first_byte:first_byte + 3 * run_length] = hue_mix * run_length

    def poly_wash(self, hue_mix, *corners_xy):
        """Pair crossings at the middle of each sample row."""
        scaled_path = [(2 * pos_x, 2 * pos_y) for pos_x, pos_y in corners_xy]
        path_edges = list(zip(scaled_path[-1:] + scaled_path[:-1], scaled_path))
        row_limits = [pos_y for pos_x, pos_y in scaled_path]
        first_row = max(0, math.floor(min(row_limits)))
        after_row = min(2048, math.ceil(max(row_limits)))
        for sample_row in range(first_row, after_row):
            probe_y = sample_row + 0.5
            cross_list = []
            for (from_x, from_y), (to_x, to_y) in path_edges:
                if (from_y > probe_y) != (to_y > probe_y):
                    fraction_along = (probe_y - from_y) / (to_y - from_y)
                    cross_list.append(from_x + fraction_along * (to_x - from_x))
            cross_list.sort()
            for left_edge, right_edge in zip(cross_list[::2], cross_list[1::2]):
                self.wash_span(sample_row, left_edge, right_edge, hue_mix)

    def oval_wash(self, centre_x, centre_y, radius_x, radius_y, hue_mix):
        first_row = max(0, round(2 * (centre_y - radius_y)))
        after_row = min(2048, round(2 * (centre_y + radius_y)))
        for sample_row in range(first_row, after_row):
            relative_y = (sample_row + 0.5 - 2 * centre_y) / (2 * radius_y)
            half_run = 2 * radius_x * math.sqrt(max(0, 1 - relative_y ** 2))
            self.wash_span(sample_row, centre_x * 2 - half_run, centre_x * 2 + half_run, hue_mix)

    def disc_wash(self, centre_x, centre_y, disc_radius, hue_mix):
        self.oval_wash(centre_x, centre_y, disc_radius, disc_radius, hue_mix)

    def box_wash(self, left_x, top_y, right_x, base_y, hue_mix):
        for sample_row in range(max(0, round(top_y * 2)), min(2048, round(base_y * 2))):
            self.wash_span(sample_row, left_x * 2, right_x * 2, hue_mix)

    def capsule(self, start_x, start_y, end_x, end_y, pen_size=7, hue_mix=HUE_INK):
        pen_radius = pen_size / 2
        delta_x = end_x - start_x
        delta_y = end_y - start_y
        normal_factor = pen_radius / max(0.001, math.hypot(delta_x, delta_y))
        offset_x = -delta_y * normal_factor
        offset_y = delta_x * normal_factor
        self.poly_wash(
            hue_mix,
            (start_x + offset_x, start_y + offset_y),
            (end_x + offset_x, end_y + offset_y),
            (end_x - offset_x, end_y - offset_y),
            (start_x - offset_x, start_y - offset_y),
        )
        self.disc_wash(start_x, start_y, pen_radius, hue_mix)
        self.disc_wash(end_x, end_y, pen_radius, hue_mix)

    def ring_oval(self, centre_x, centre_y, radius_x, radius_y, hue_mix, rim_size=7):
        self.oval_wash(centre_x, centre_y, radius_x, radius_y, HUE_INK)
        self.oval_wash(centre_x, centre_y, radius_x - rim_size, radius_y - rim_size, hue_mix)

    def ring_poly(self, hue_mix, *corners_xy, rim_size=7):
        self.poly_wash(hue_mix, *corners_xy)
        for edge_start, edge_end in zip(corners_xy[-1:] + corners_xy[:-1], corners_xy):
            self.capsule(*edge_start, *edge_end, rim_size)

    def speckle(self, seed_value, dot_count, left_x, top_y, right_x, base_y, hue_mix):
        dice_roll = random.Random(seed_value)
        for dot_index in range(dot_count):
            dot_x = dice_roll.uniform(left_x, right_x)
            dot_y = dice_roll.uniform(top_y, base_y)
            self.disc_wash(dot_x, dot_y, dice_roll.uniform(0.55, 1.6), hue_mix)

    def light_spill(self):
        """Tint the fur under the scanner fan while keeping each bar legible."""
        for sample_row in range(1420, 1724):
            poster_y = sample_row / 2
            left_limit = 609 - (poster_y - 710) * 208 / 152
            right_limit = 687 + (poster_y - 756) * 6 / 94
            for sample_x in range(round(left_limit * 2), round(right_limit * 2)):
                if poster_y > 862 - (sample_x / 2 - 401) * 12 / 292:
                    break
                pixel_start = sample_row * self.row_pitch + sample_x * 3
                for channel_number, light_value in enumerate(HUE_POOL):
                    byte_position = pixel_start + channel_number
                    fur_value = self.pigment_map[byte_position]
                    self.pigment_map[byte_position] = (3 * fur_value + 2 * light_value) // 5

    def halve(self):
        """Gather each quartet in channel order, rounding half up."""
        source_map = self.pigment_map
        reduced_map = bytearray()
        for upper_row in range(0, len(source_map), self.row_pitch * 2):
            lower_row = upper_row + self.row_pitch
            for column_byte in range(0, self.row_pitch, 6):
                upper_byte = upper_row + column_byte
                lower_byte = lower_row + column_byte
                for channel_index in range(3):
                    top_index = upper_byte + channel_index
                    base_index = lower_byte + channel_index
                    top_pair = source_map[top_index] + source_map[top_index + 3]
                    base_pair = source_map[base_index] + source_map[base_index + 3]
                    reduced_map.append((top_pair + base_pair + 2) // 4)
        return reduced_map

    def png_bytes(self):
        def framed_block(block_kind, block_payload):
            signed_part = block_kind + block_payload
            payload_size = struct.pack(">I", len(block_payload))
            checksum_word = struct.pack(">I", zlib.crc32(signed_part))
            return payload_size + signed_part + checksum_word

        final_map = self.halve()
        row_stream = bytearray()
        for row_start in range(0, len(final_map), 3072):
            row_stream.append(0)
            row_stream.extend(final_map[row_start:row_start + 3072])
        png_header = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
        return b"".join((
            bytes.fromhex("89504E470D0A1A0A"),
            framed_block(b"IHDR", png_header),
            framed_block(b"IDAT", zlib.compress(row_stream, 7)),
            framed_block(b"IEND", b""),
        ))


def paint_room(poster_sheet):
    poster_sheet.box_wash(0, 0, 1024, 1024, HUE_WALL)
    poster_sheet.speckle(817, 1200, 0, 0, 1024, 716, bytes.fromhex("D8A277"))
    poster_sheet.box_wash(0, 626, 1024, 716, HUE_TRIM)
    poster_sheet.capsule(0, 626, 1024, 626)
    poster_sheet.ring_poly(HUE_EDGE, (95, -20), (766, -20), (729, 57), (132, 57))
    poster_sheet.capsule(151, 24, 707, 24, 39, HUE_MILK)
    poster_sheet.capsule(152, 21, 705, 21, 20, HUE_PAPER)


def paint_window(poster_sheet):
    poster_sheet.ring_poly(HUE_TRIM, (-10, 106), (311, 106), (311, 607), (-10, 607))
    poster_sheet.ring_poly(HUE_SKY, (-8, 124), (293, 124), (293, 587), (-8, 587))
    poster_sheet.speckle(31, 50, 0, 135, 282, 412, HUE_MILK)
    poster_sheet.disc_wash(106, 236, 58, HUE_MILK)
    poster_sheet.disc_wash(129, 215, 53, HUE_SKY)
    for star_x, star_y in [(40, 169), (196, 268), (222, 175), (67, 349), (255, 322)]:
        poster_sheet.capsule(star_x, star_y - 8, star_x, star_y + 8, 4, HUE_MILK)
        poster_sheet.capsule(star_x - 6, star_y, star_x + 6, star_y, 4, HUE_MILK)
    poster_sheet.capsule(116, 402, 116, 336, 5)
    poster_sheet.disc_wash(116, 336, 5, HUE_BEAM)
    for tower_x, roof_y in [(-10, 419), (75, 377), (150, 447), (221, 361)]:
        poster_sheet.box_wash(tower_x, roof_y, tower_x + 76, 587, HUE_INK)
        for storey_y in range(roof_y + 16, 540, 30):
            for pane_x in range(tower_x + 11, tower_x + 66, 22):
                pane_hue = HUE_EDGE
                if (pane_x + storey_y) % 7 < 3:
                    pane_hue = HUE_GOLD
                poster_sheet.box_wash(pane_x, storey_y, pane_x + 11, storey_y + 16, pane_hue)


def paint_shelving(poster_sheet):
    poster_sheet.box_wash(789, 267, 1024, 712, HUE_TRIM)
    poster_sheet.capsule(789, 267, 789, 713)
    for rail_y in (255, 448, 656):
        poster_sheet.ring_poly(HUE_SHADOW, (777, rail_y), (1034, rail_y),
                               (1034, rail_y + 23), (777, rail_y + 23))
    for snack_x, snack_hue in zip((834, 917, 1000), (HUE_GOLD, HUE_VEST, HUE_RUST)):
        poster_sheet.ring_poly(
            snack_hue,
            (snack_x - 36, 305), (snack_x + 36, 305),
            (snack_x + 31, 365), (snack_x + 37, 445),
            (snack_x - 37, 445), (snack_x - 30, 371),
            rim_size=5,
        )
        for seam_y in (320, 428):
            poster_sheet.capsule(snack_x - 31, seam_y, snack_x + 31, seam_y, 4)
        poster_sheet.disc_wash(snack_x, 374, 23, HUE_MILK)
    for bottle_x, bottle_hue in zip((842, 921, 1000), (HUE_TAIL, HUE_VEST, HUE_RUST)):
        poster_sheet.ring_poly(
            bottle_hue,
            (bottle_x - 15, 504), (bottle_x + 15, 504),
            (bottle_x + 15, 538), (bottle_x + 30, 555),
            (bottle_x + 30, 653), (bottle_x - 30, 653),
            (bottle_x - 30, 555), (bottle_x - 15, 538),
            rim_size=5,
        )
        poster_sheet.box_wash(bottle_x - 21, 492, bottle_x + 21, 511, HUE_INK)
        poster_sheet.box_wash(bottle_x - 16, 496, bottle_x + 16, 506, HUE_GOLD)
        poster_sheet.box_wash(bottle_x - 27, 570, bottle_x + 27, 627, HUE_MILK)
        poster_sheet.disc_wash(bottle_x, 598, 12, bottle_hue)


def paint_clock(poster_sheet):
    poster_sheet.disc_wash(890, 158, 82, HUE_TRIM)
    poster_sheet.ring_oval(885, 150, 82, 82, HUE_RUST)
    poster_sheet.ring_oval(885, 150, 70, 70, HUE_MILK, 4)
    for tick_number in range(12):
        tick_angle = tick_number * math.pi / 6
        unit_x = math.cos(tick_angle)
        unit_y = math.sin(tick_angle)
        tick_start = 48 if tick_number % 3 == 0 else 54
        poster_sheet.capsule(885 + tick_start * unit_x, 150 + tick_start * unit_y,
                             885 + 59 * unit_x, 150 + 59 * unit_y, 5)
    poster_sheet.capsule(885, 150, 885, 103, 8)
    poster_sheet.capsule(885, 150, 921, 150, 10)
    poster_sheet.disc_wash(885, 150, 6, HUE_RUST)


def paint_counter(poster_sheet):
    poster_sheet.box_wash(0, 715, 1024, 945, HUE_MILK)
    poster_sheet.capsule(0, 715, 1024, 715)
    poster_sheet.box_wash(0, 945, 1024, 1024, bytes.fromhex("893F50"))
    poster_sheet.capsule(0, 945, 1024, 945, 9)
    poster_sheet.box_wash(0, 950, 1024, 963, HUE_TRIM)
    poster_sheet.oval_wash(174, 828, 205, 29, HUE_SHADOW)
    poster_sheet.oval_wash(604, 860, 338, 59, HUE_SHADOW)
    poster_sheet.oval_wash(606, 765, 316, 40, HUE_SHADOW)


def paint_register(poster_sheet):
    # Paper trails back over a small roll.
    poster_sheet.ring_oval(112, 488, 35, 28, HUE_SHADOW)
    poster_sheet.ring_poly(HUE_PAPER, (81, 477), (97, 461), (198, 461),
                           (222, 482), (232, 571), (128, 571), (116, 490), (106, 477))
    for mark_y in (498, 519):
        poster_sheet.capsule(143, mark_y, 164, mark_y - 3, 5, HUE_SLATE)
        poster_sheet.capsule(164, mark_y - 3, 176, mark_y + 2, 5, HUE_SLATE)
        poster_sheet.capsule(176, mark_y + 2, 199, mark_y - 2, 5, HUE_SLATE)
    poster_sheet.ring_poly(HUE_EDGE, (24, 764), (328, 764), (328, 831), (24, 831))
    poster_sheet.capsule(81, 800, 268, 800, 14)
    poster_sheet.ring_poly(HUE_SLATE, (24, 768), (59, 652), (291, 652), (328, 768))
    poster_sheet.ring_poly(HUE_EDGE, (48, 548), (299, 548), (291, 658), (59, 658))
    poster_sheet.ring_poly(HUE_MINT, (69, 569), (277, 569), (273, 637), (75, 637))
    poster_sheet.capsule(98, 614, 126, 586, 10, HUE_PAPER)
    poster_sheet.capsule(125, 615, 145, 595, 7, HUE_PAPER)
    for key_row in range(2):
        key_y = 684 + 44 * key_row
        for key_index in range(5):
            key_x = 72 + key_index * 51
            key_hue = HUE_MILK
            if key_index == 4:
                key_hue = (HUE_TAIL, HUE_VEST)[key_row]
            poster_sheet.ring_poly(key_hue, (key_x - 18, key_y - 11), (key_x + 18, key_y - 11),
                                   (key_x + 20, key_y + 15), (key_x - 20, key_y + 15), rim_size=5)


def paint_cat(poster_sheet):
    poster_sheet.ring_poly(HUE_VEST, (335, 717), (365, 602), (457, 534),
                           (674, 535), (781, 605), (837, 717))
    poster_sheet.ring_poly(HUE_MILK, (498, 584), (656, 577), (576, 690))
    poster_sheet.capsule(576, 690, 576, 714, 5)
    poster_sheet.ring_poly(HUE_MILK, (439, 647), (520, 635), (527, 676), (446, 688), rim_size=5)
    head_centre_x = 550
    head_centre_y = 425
    poster_sheet.ring_poly(HUE_TAIL, (332, 367), (351, 152), (364, 137), (380, 143), (512, 263))
    poster_sheet.ring_poly(HUE_EAR, (367, 313), (375, 188), (462, 270), rim_size=5)
    poster_sheet.ring_poly(HUE_TAIL, (567, 257), (708, 179), (746, 192), (755, 367))
    poster_sheet.ring_poly(HUE_EAR, (630, 260), (710, 210), (728, 317), rim_size=5)
    poster_sheet.ring_oval(head_centre_x, head_centre_y, 238, 188, HUE_TAIL)
    poster_sheet.ring_poly(HUE_TAIL, (696, 188), (721, 176), (750, 192),
                           (813, 312), (812, 331), (791, 338), (721, 300))
    poster_sheet.poly_wash(HUE_EAR, (723, 235), (783, 316), (741, 293))
    for stripe_x, stripe_y, stripe_tip in [(492, 252, 302), (550, 245, 321), (608, 252, 299)]:
        poster_sheet.poly_wash(HUE_TABBY, (stripe_x - 17, stripe_y + 4),
                              (stripe_x + 17, stripe_y + 4), (stripe_x, stripe_tip))
    for cheek_side in (-1, 1):
        cheek_x = 550 + cheek_side * 222
        poster_sheet.poly_wash(HUE_TABBY, (cheek_x, 425), (cheek_x, 454), (cheek_x - cheek_side * 60, 447))
        poster_sheet.poly_wash(HUE_TABBY, (cheek_x - cheek_side * 9, 471),
                              (cheek_x - cheek_side * 21, 494), (cheek_x - cheek_side * 64, 480))
        eye_x = 550 + cheek_side * 96
        poster_sheet.oval_wash(eye_x, 437, 67, 38, HUE_BAGS)
        poster_sheet.ring_oval(eye_x, 400, 68, 56, HUE_MILK)
        pupil_x = eye_x - cheek_side * 14
        poster_sheet.oval_wash(pupil_x, 424, 15, 25, HUE_INK)
        poster_sheet.box_wash(eye_x - 70, 342, eye_x + 70, 406, HUE_TAIL)
        poster_sheet.capsule(eye_x - 73, 405, eye_x + 73, 405, 10)
        poster_sheet.capsule(eye_x - cheek_side * 38, 346, eye_x + cheek_side * 16, 362, 9)
        poster_sheet.oval_wash(550 + cheek_side * 38, 514, 66, 47, HUE_MILK)
        for freckle_x, freckle_y in [(57, 504), (77, 514), (53, 524)]:
            poster_sheet.disc_wash(550 + cheek_side * freckle_x, freckle_y, 3.5, HUE_BARS)
        for whisker_index in range(3):
            whisker_y = 500 + 17 * whisker_index
            poster_sheet.capsule(550 + cheek_side * 114, whisker_y,
                                 550 + cheek_side * 252, 475 + 45 * whisker_index, 5)
    poster_sheet.ring_poly(HUE_EAR, (529, 478), (571, 478), (550, 498), rim_size=6)
    poster_sheet.capsule(550, 498, 550, 536, 5)
    poster_sheet.capsule(522, 536, 578, 536, 6)
    # The elbow takes the weight of the whole shift.
    poster_sheet.capsule(389, 564, 370, 718, 117)
    poster_sheet.capsule(389, 564, 370, 718, 103, HUE_TAIL)
    poster_sheet.ring_oval(386, 536, 71, 74, HUE_TAIL)
    poster_sheet.oval_wash(385, 588, 44, 34, HUE_TAIL)
    poster_sheet.capsule(361, 475, 362, 501, 6)
    poster_sheet.capsule(397, 470, 395, 495, 6)
    poster_sheet.poly_wash(HUE_TABBY, (329, 627), (327, 651), (374, 641))
    poster_sheet.poly_wash(HUE_TABBY, (324, 670), (322, 694), (368, 684))


def paint_tail(poster_sheet):
    # Turn the bend first, then let the brush run out toward the till.
    brush_track = []
    for arc_step in range(101):
        arc_angle = -1.57 + arc_step * 0.0314
        brush_track.append((805 + 95 * math.cos(arc_angle), 759 + 95 * math.sin(arc_angle), 56))
    for run_step in range(496):
        progress_ratio = run_step / 495
        track_y = 854 + 11 * progress_ratio
        brush_track.append((805 - run_step, track_y, 56 - 34 * progress_ratio ** 3))
    for extra_rim, fur_hue in [(7, HUE_INK), (0, HUE_TAIL)]:
        for track_x, track_y, track_radius in brush_track:
            poster_sheet.disc_wash(track_x, track_y, track_radius + extra_rim, fur_hue)
    for stripe_left in (427, 491, 555, 619):
        stripe_mid = 854 + (805 - stripe_left) / 45
        stripe_span = 56 - 34 * ((805 - stripe_left) / 495) ** 3
        poster_sheet.poly_wash(HUE_BARS, (stripe_left, stripe_mid - stripe_span),
                              (stripe_left + 35, stripe_mid - stripe_span - 4),
                              (stripe_left + 46, stripe_mid),
                              (stripe_left + 36, stripe_mid + stripe_span + 2),
                              (stripe_left, stripe_mid + stripe_span), (stripe_left + 9, stripe_mid))


def paint_scanner(poster_sheet):
    poster_sheet.light_spill()
    poster_sheet.poly_wash(HUE_POOL, (609, 710), (687, 756), (690, 792), (497, 792))
    poster_sheet.capsule(401, 862, 693, 850, 16, HUE_BEAM)
    poster_sheet.capsule(401, 862, 693, 850, 5, bytes.fromhex("FFFFFF"))
    poster_sheet.capsule(703, 651, 812, 721, 64)
    poster_sheet.capsule(703, 651, 812, 721, 48, HUE_EDGE)
    poster_sheet.ring_oval(776, 688, 62, 60, HUE_TAIL)
    for finger_y in (671, 697):
        poster_sheet.capsule(720, finger_y, 749, finger_y + 5, 6)
    poster_sheet.ring_poly(HUE_EDGE, (592, 704), (650, 614), (687, 599),
                           (739, 633), (738, 676), (687, 766))
    poster_sheet.ring_poly(HUE_INK, (590, 704), (607, 677), (704, 739), (687, 766))
    poster_sheet.capsule(611, 704, 678, 747, 12, HUE_BEAM)
    poster_sheet.capsule(659, 633, 682, 622, 8, HUE_SLATE)


def build_picture():
    poster_sheet = Sheet()
    paint_room(poster_sheet)
    paint_window(poster_sheet)
    paint_shelving(poster_sheet)
    paint_clock(poster_sheet)
    paint_counter(poster_sheet)
    paint_cat(poster_sheet)
    paint_register(poster_sheet)
    paint_tail(poster_sheet)
    paint_scanner(poster_sheet)
    return poster_sheet.png_bytes()


def store_picture(encoded_poster):
    for target_folder in (Path("/output"), Path("output")):
        try:
            target_folder.mkdir(parents=True, exist_ok=True)
            target_file = target_folder / "entry.png"
            target_file.write_bytes(encoded_poster)
            return target_file
        except OSError:
            if not target_folder.is_absolute():
                raise


if __name__ == "__main__":
    print(store_picture(build_picture()))
