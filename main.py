"""One Image: A Friendly Robot Trying to Bake Bread.

A tiny earnest kitchen robot, dusted head to wheels in flour, holds
its hilariously lopsided sourdough loaf overhead like a trophy. One
scene, readable in a glance: proud robot, wonky loaf, flour everywhere.
Rendered with the standard library only (no PIL in the grader):
shapes are scanline-filled at 2x and box-downsampled for smooth edges,
then written as a 1024x1024 PNG via zlib + struct.
"""

import math
import os
import struct
import zlib
from pathlib import Path

SS = 2                 # supersample factor
W = H = 1024 * SS      # canvas is 2048x2048, output 1024x1024


class Canvas:
    """RGB bytearray canvas with scanline shape fills."""

    def __init__(self, w, h, colour):
        self.w, self.h = w, h
        self.px = bytearray(colour * (w * h))

    def span(self, y, x0, x1, colour):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, pts, colour):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.span(y, a, b, colour)

    def thick_line(self, x0, y0, x1, y1, width, colour):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 4))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, colour)

    def arc(self, cx, cy, r, a0, a1, width, colour):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, colour)

    def vgradient(self, y0, y1, top, bottom):
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / max(1, y1 - y0)
            colour = tuple(int(top[i] + (bottom[i] - top[i]) * t)
                           for i in range(3))
            self.span(y, 0, self.w - 1, colour)


# Palette: warm kitchen, cream robot, golden loaf, flour white.
WALL_TOP = (255, 226, 178)
WALL_BOT = (250, 199, 143)
FLOOR = (196, 128, 84)
FLOOR_DARK = (172, 106, 66)
CREAM = (245, 240, 228)
CREAM_SHADE = (214, 204, 184)
TEAL = (64, 145, 150)
TEAL_DARK = (44, 108, 114)
DARK = (52, 48, 56)
LOAF = (222, 158, 76)
LOAF_DARK = (186, 116, 48)
LOAF_LIGHT = (240, 190, 110)
FLOUR = (255, 252, 244)
CHEEK = (244, 150, 138)
RED = (206, 84, 70)
WOOD = (150, 96, 58)


def s(v):
    """Scale a 1024-space coordinate to canvas space."""
    return v * SS


def draw(c):
    # --- kitchen backdrop -------------------------------------------
    c.vgradient(0, s(760), WALL_TOP, WALL_BOT)
    c.rect(0, s(760), W, H, FLOOR)
    for i in range(6):  # floor boards
        c.rect(0, s(760 + i * 46), W, s(764 + i * 46), FLOOR_DARK)
    # window with morning light, top right
    c.rect(s(742), s(70), s(952), s(330), WOOD)
    c.rect(s(762), s(90), s(932), s(310), (255, 243, 196))
    c.circle(s(880), s(150), s(38), (255, 214, 110))
    c.rect(s(840), s(90), s(854), s(310), WOOD)
    c.rect(s(762), s(192), s(932), s(206), WOOD)
    # shelf with jars, top left
    c.rect(s(60), s(238), s(330), s(254), WOOD)
    for x, col, hgt in [(92, TEAL, 74), (158, RED, 58), (222, (232, 178, 84), 86)]:
        c.rect(s(x), s(238 - hgt), s(x + 46), s(238), col)
        c.rect(s(x - 3), s(232 - hgt), s(x + 49), s(240 - hgt), DARK)
    # bunting for warmth
    for i in range(7):
        x = 350 + i * 58
        y = 66 + int(26 * math.sin(i / 6 * math.pi))
        c.polygon([(s(x), s(y)), (s(x + 44), s(y + 4)),
                   (s(x + 22), s(y + 48))],
                  [RED, TEAL, (232, 178, 84)][i % 3])

    # --- flour mess on the floor ------------------------------------
    for cx, cy, rx in [(512, 946, 330), (300, 968, 170), (740, 962, 190),
                       (512, 918, 220)]:
        c.ellipse(s(cx), s(cy), s(rx), s(30), FLOUR)
    # tipped flour sack, left
    c.polygon([(s(120), s(884)), (s(252), s(852)), (s(286), s(946)),
               (s(150), s(966))], (226, 205, 170))
    c.ellipse(s(258), s(920), s(66), s(26), FLOUR)
    c.rect(s(150), s(896), s(216), s(910), RED)
    # rolling pin, right
    c.thick_line(s(742), s(932), s(916), s(900), s(34), (222, 182, 130))
    c.thick_line(s(716), s(938), s(746), s(932), s(16), WOOD)
    c.thick_line(s(912), s(901), s(944), s(894), s(16), WOOD)

    # --- the lopsided loaf, held overhead like a trophy -------------
    # Big bulge on the left, sad droop on the right: clearly wonky.
    c.ellipse(s(452), s(268), s(238), s(138), LOAF_DARK)     # crust edge
    c.ellipse(s(446), s(256), s(232), s(132), LOAF)
    c.ellipse(s(300), s(212), s(120), s(96), LOAF)           # proud bulge
    c.ellipse(s(640), s(322), s(96), s(62), LOAF)            # droopy end
    c.ellipse(s(408), s(196), s(150), s(66), LOAF_LIGHT)     # highlight
    # sourdough score slashes
    for x, y in [(330, 210), (440, 186), (548, 220)]:
        c.thick_line(s(x - 42), s(y + 16), s(x + 42), s(y - 16), s(15),
                     (248, 220, 168))
    # steam curls rising off the loaf (fresh from the oven, still warm)
    for x in (356, 512, 640):
        for i in range(26):
            t = i / 25
            c.circle(s(x + 20 * math.sin(t * 5.2)), s(120 - 74 * t),
                     s(7 + 5 * t), (255, 250, 238))

    # --- robot arms reaching up to the loaf -------------------------
    c.thick_line(s(392), s(596), s(300), s(392), s(46), TEAL_DARK)
    c.thick_line(s(632), s(596), s(706), s(420), s(46), TEAL_DARK)
    # oven mitts gripping the loaf
    c.ellipse(s(292), s(378), s(46), s(38), RED)
    c.ellipse(s(714), s(408), s(46), s(38), RED)
    c.ellipse(s(292), s(368), s(30), s(22), (224, 116, 100))
    c.ellipse(s(714), s(398), s(30), s(22), (224, 116, 100))

    # --- robot body ---------------------------------------------------
    c.ellipse(s(512), s(906), s(190), s(34), (170, 110, 70))  # shadow
    # little legs and shoes
    c.rect(s(446), s(826), s(486), s(884), TEAL_DARK)
    c.rect(s(538), s(826), s(578), s(884), TEAL_DARK)
    c.ellipse(s(458), s(892), s(52), s(22), DARK)
    c.ellipse(s(566), s(892), s(52), s(22), DARK)
    # round belly body
    c.ellipse(s(512), s(694), s(168), s(158), CREAM_SHADE)
    c.ellipse(s(512), s(686), s(162), s(152), CREAM)
    # apron
    c.polygon([(s(428), s(618)), (s(596), s(618)), (s(622), s(812)),
               (s(402), s(812))], (250, 246, 236))
    c.rect(s(428), s(618), s(596), s(640), TEAL)
    c.rect(s(478), s(724), s(546), s(780), (238, 230, 214))   # pocket
    c.ellipse(s(512), s(690), s(30), s(24), RED)              # heart badge
    c.polygon([(s(488), s(696)), (s(536), s(696)), (s(512), s(728))], RED)
    # flour dusted all over the apron and belly
    for cx, cy, r in [(452, 668, 26), (572, 700, 32), (512, 796, 38),
                      (430, 764, 22), (596, 640, 20)]:
        c.ellipse(s(cx), s(cy), s(r), s(r * 0.62), FLOUR)

    # --- robot head: earnest, proud, flour-dusted -------------------
    c.rect(s(492), s(540), s(532), s(576), TEAL_DARK)          # neck
    c.ellipse(s(512), s(472), s(142), s(118), CREAM_SHADE)
    c.ellipse(s(512), s(464), s(136), s(112), CREAM)
    # ear knobs
    c.circle(s(374), s(472), s(26), TEAL)
    c.circle(s(650), s(472), s(26), TEAL)
    c.circle(s(374), s(472), s(12), TEAL_DARK)
    c.circle(s(650), s(472), s(12), TEAL_DARK)
    # face screen
    c.ellipse(s(512), s(472), s(104), s(84), (58, 62, 78))
    # big eyes looking up at the loaf, full of pride
    for cx in (468, 556):
        c.ellipse(s(cx), s(452), s(27), s(34), (255, 255, 255))
        c.circle(s(cx), s(438), s(15), DARK)
        c.circle(s(cx + 6), s(432), s(6), (255, 255, 255))
    # proud open smile
    c.arc(s(512), s(486), s(34), math.radians(18), math.radians(162),
          s(11), (255, 226, 170))
    # rosy cheeks
    c.ellipse(s(436), s(500), s(20), s(13), CHEEK)
    c.ellipse(s(588), s(500), s(20), s(13), CHEEK)
    # flour on the head: white cap of dust + drips
    c.ellipse(s(512), s(368), s(96), s(34), FLOUR)
    c.ellipse(s(440), s(392), s(40), s(22), FLOUR)
    c.ellipse(s(592), s(396), s(34), s(20), FLOUR)
    # tilted chef hat, squashed under the loaf
    c.ellipse(s(428), s(338), s(58), s(40), FLOUR)
    c.ellipse(s(492), s(322), s(66), s(46), FLOUR)
    c.polygon([(s(392), s(352)), (s(540), s(330)), (s(544), s(368)),
               (s(398), s(388))], (240, 236, 224))
    # antenna with a star, bent by the loaf's weight
    c.thick_line(s(612), s(384), s(668), s(322), s(10), TEAL_DARK)
    c.circle(s(676), s(314), s(16), (244, 196, 84))

    # flour smears where they show: on the teal arms and face edge
    for cx, cy, r in [(348, 500, 24), (668, 512, 24), (330, 452, 16),
                      (690, 466, 16), (420, 540, 18), (606, 544, 18)]:
        c.ellipse(s(cx), s(cy), s(r), s(r * 0.6), FLOUR)
    c.ellipse(s(512), s(392), s(70), s(16), FLOUR)  # dust on the brow

    # --- airborne flour sparkles --------------------------------------
    dots = [(210, 420, 9), (268, 540, 7), (788, 470, 9), (836, 610, 7),
            (180, 660, 8), (858, 760, 8), (330, 150, 7), (700, 180, 7),
            (140, 300, 7), (900, 420, 7)]
    for cx, cy, r in dots:
        c.circle(s(cx), s(cy), s(r), FLOUR)


def downsample(c):
    """Box-downsample the 2x canvas to 1024x1024 RGB rows."""
    out = bytearray(1024 * 1024 * 3)
    src, w = c.px, c.w
    for y in range(1024):
        r0 = (2 * y) * w * 3
        r1 = (2 * y + 1) * w * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                out[o + 3 * x + ch] = (
                    src[i0 + ch] + src[i0 + 3 + ch]
                    + src[i1 + ch] + src[i1 + 3 + ch]) // 4
    return out


def write_png(path, rgb, size=1024):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + bytes(rgb[y * size * 3:(y + 1) * size * 3])
                   for y in range(size))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)
    return len(png)


def main() -> None:
    canvas = Canvas(W, H, WALL_TOP)
    draw(canvas)
    rgb = downsample(canvas)
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    size = write_png(output_dir / "entry.png", rgb)
    print(f"entry.png 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
