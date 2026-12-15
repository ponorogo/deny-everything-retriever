#!/usr/bin/env python3
"""Deny Everything: an editorial cartoon drawn with pure stdlib raster shapes.

A golden retriever sits proudly in the middle of an exploded sofa cushion,
fluff everywhere, one paw raised in perfect innocence. Rendered at 2x and
box-downsampled to 1024x1024 for clean anti-aliased edges; the PNG is written
by hand (zlib + struct), so no imaging library is needed anywhere.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024
IW, IH = W * S, H * S
buf = bytearray(IW * IH * 3)

# ---------------------------------------------------------------- palette
INK    = (43, 26, 18)      # warm near-black outline
WALL   = (246, 231, 200)   # cream wall
WALL_D = (232, 211, 168)
FLOOR  = (198, 140, 90)
FLOOR_D = (172, 116, 70)
RUG    = (188, 82, 62)
RUG_D  = (158, 64, 48)
TEAL   = (31, 111, 120)    # sofa
TEAL_L = (47, 138, 146)
TEAL_D = (22, 84, 94)
GOLD   = (232, 163, 61)    # retriever coat
GOLD_L = (245, 190, 96)
GOLD_D = (183, 106, 38)    # ears / shading
CREAM  = (253, 238, 205)   # muzzle, chest, paws
FLUFF  = (255, 253, 245)
FLUFF_S = (216, 228, 232)  # fluff shading
PINK   = (240, 150, 140)
HALO   = (245, 196, 66)
WHITE  = (255, 255, 255)


def _row(y, x0, x1, c):
    """Fill one internal scanline span [x0, x1] inclusive."""
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0); x1 = min(IW - 1, x1)
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * S), int(y1 * S)):
        _row(y, int(x0 * S), int(x1 * S) - 1, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _row(y, int(cx - dx), int(cx + dx), c)


def poly(pts, c):
    """Scanline polygon fill; pts in output coordinates."""
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(p)
        for i in range(n):
            x0, y0 = p[i]; x1, y1 = p[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _row(y, int(xs[i]), int(xs[i + 1]), c)


def rot_ellipse(cx, cy, rx, ry, deg, c):
    a = math.radians(deg)
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(a) - y * math.sin(a),
                    cy + x * math.sin(a) + y * math.cos(a)))
    poly(pts, c)


def rrect(x0, y0, x1, y1, r, c):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(13):
            a = math.radians(a0 + 90 * i / 12)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(pts, c)


def line(pts, w, c):
    """Thick polyline with round joints/caps (stamped circles)."""
    r = w / 2
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(d / max(2.0, r * 0.45)))
        for i in range(steps + 1):
            t = i / steps
            ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    pts = []
    n = max(8, int(abs(a1 - a0) / 6))
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    line(pts, w, c)


# ------------------------------------------------- outlined shape helpers
def o_ellipse(cx, cy, rx, ry, c, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, c)


def o_rot(cx, cy, rx, ry, deg, c, ow=7):
    rot_ellipse(cx, cy, rx + ow, ry + ow, deg, INK)
    rot_ellipse(cx, cy, rx, ry, deg, c)


def o_rrect(x0, y0, x1, y1, r, c, ow=7):
    rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
    rrect(x0, y0, x1, y1, r, c)


def o_poly(pts, c, ow=7):
    """Polygon with outline: stroke the rim thick, then fill."""
    line(pts + [pts[0]], ow * 2, INK)
    poly(pts, c)


def o_line(pts, w, c, ow=7):
    line(pts, w + ow * 2, INK)
    line(pts, w, c)


def cloud(puffs, shade=True):
    """A fluff cloud: union of circles, ink rim, soft shaded underside.

    puffs: list of (cx, cy, r). Drawing every rim circle first, then every
    fill circle, leaves only the outer rim visible -- one lumpy cloud.
    """
    for cx, cy, r in puffs:
        ellipse(cx, cy, r + 6, r + 6, INK)
    if shade:
        for cx, cy, r in puffs:
            ellipse(cx, cy + r * 0.34, r * 0.92, r * 0.78, FLUFF_S)
    for cx, cy, r in puffs:
        ellipse(cx, cy, r, r * 0.92, FLUFF)


def fluff_bit(cx, cy, rx, ry, deg):
    rot_ellipse(cx, cy, rx + 4, ry + 4, deg, INK)
    rot_ellipse(cx, cy, rx, ry, deg, FLUFF)


def piping(x0, y0, x1, y1, r, c):
    """Neat dashed stitching around a cushion: this one survived."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(25):
            a = math.radians(a0 + 90 * i / 24)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    dist = 0.0
    for p, q in zip(pts, pts[1:] + pts[:1]):
        seg = math.hypot(q[0] - p[0], q[1] - p[1])
        if dist % 26 < 16:                        # dash on, gap off
            line([p, q], 5, c)
        dist += seg


def paw_print(cx, cy, s, deg, c):
    """A paw pressed into spilled stuffing: the trail gives him away."""
    a = math.radians(deg)
    def at(dx, dy):
        return (cx + (dx * math.cos(a) - dy * math.sin(a)) * s,
                cy + (dx * math.sin(a) + dy * math.cos(a)) * s)
    x, y = at(0, 11)
    rot_ellipse(x, y, 21 * s, 15 * s, deg, c)
    for dx, dy in ((-25, -7), (-9, -16), (9, -16), (25, -7)):
        x, y = at(dx, dy)
        rot_ellipse(x, y, 7.5 * s, 10.5 * s, deg, c)


_FONT = {                                          # 3x5, only what we need
    "E": ("111", "100", "110", "100", "111"),
    "X": ("101", "101", "010", "101", "101"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "B": ("110", "101", "110", "101", "110"),
    "T": ("111", "010", "010", "010", "010"),
    "A": ("010", "101", "111", "101", "101"),
    " ": ("000", "000", "000", "000", "000"),
}


def evidence_tag(cx, cy, deg):
    """Crime-scene tag tied to the wreckage. Exhibit A, your honour."""
    a = math.radians(deg)
    def at(x, y):
        return (cx + x * math.cos(a) - y * math.sin(a),
                cy + x * math.sin(a) + y * math.cos(a))
    o_poly([at(-98, -35), at(74, -35), at(98, -11), at(98, 35),
            at(-98, 35)], (250, 240, 210), 6)
    line([at(-58, 19), at(88, 19)], 4, RUG)        # red rule under the text
    for n, ch in enumerate("EXHIBIT A"):
        for row, bits in enumerate(_FONT[ch]):
            for col, bit in enumerate(bits):
                if bit == "1":
                    x, y = -58 + n * 17 + col * 4, -14 + row * 4
                    poly([at(x, y), at(x + 3.4, y), at(x + 3.4, y + 3.4),
                          at(x, y + 3.4)], INK)
    hx, hy = at(-82, 0)                            # reinforced string hole
    ellipse(hx, hy, 10, 10, RUG)
    ellipse(hx, hy, 5, 5, INK)


# ------------------------------------------------------------------- scene
def draw():
    # room ---------------------------------------------------------------
    rect(0, 0, W, 800, WALL)
    rect(0, 800, W, H, FLOOR)
    for y in (852, 908, 964):                      # floorboards
        rect(0, y, W, y + 5, FLOOR_D)
    rect(0, 782, W, 802, WALL_D)                   # skirting board
    line([(0, 782), (W, 782)], 6, INK)

    # crooked picture of a paw print -- the room itself looks startled
    frame = [(96, 108), (252, 84), (272, 252), (116, 276)]
    o_poly(frame, (250, 244, 224), 8)
    inner = [(118, 128), (238, 108), (254, 234), (134, 254)]
    poly(inner, (206, 226, 224))
    o_ellipse(186, 196, 30, 24, TEAL_D, 4)         # pad
    for cx, cy in ((146, 158), (176, 142), (208, 144), (230, 164)):
        ellipse(cx, cy, 13, 17, TEAL_D)            # toes

    # rug
    ellipse(512, 912, 448, 100, INK)
    ellipse(512, 912, 440, 93, RUG)
    ellipse(512, 912, 392, 76, RUG_D)
    ellipse(512, 912, 384, 70, RUG)

    # sofa shadow + legs
    ellipse(512, 838, 452, 52, (150, 96, 58))
    for x in (150, 826):
        o_rrect(x, 796, x + 44, 852, 8, (92, 56, 34), 6)

    # sofa back + cushions
    o_rrect(112, 352, 912, 668, 64, TEAL, 8)
    o_rrect(148, 386, 368, 616, 44, TEAL_L, 6)
    o_rrect(656, 386, 876, 616, 44, TEAL_L, 6)
    o_rrect(392, 386, 632, 616, 44, TEAL_L, 6)    # centre, mostly dog
    for cx in (258, 766):                          # tufting buttons
        for cy in (452, 548):
            ellipse(cx, cy, 11, 11, TEAL_D)
            ellipse(cx - 3, cy - 3, 4, 4, TEAL_L)
    # side cushions pristine, piping neat -- only the centre one exploded
    piping(168, 406, 348, 596, 36, TEAL_D)
    piping(676, 406, 856, 596, 36, TEAL_D)

    # burst lines radiating from the cushion (behind everything else)
    for pts in ([(300, 640), (238, 600)], [(724, 640), (786, 600)],
                [(272, 712), (198, 706)], [(752, 712), (826, 706)]):
        line(pts, 9, INK)

    # sofa arms + seat
    o_rrect(66, 524, 240, 806, 58, TEAL, 8)
    o_rrect(784, 524, 958, 806, 58, TEAL, 8)
    ellipse(153, 548, 78, 34, TEAL_L)
    ellipse(871, 548, 78, 34, TEAL_L)
    o_rrect(196, 646, 828, 816, 40, TEAL_D, 8)
    o_rrect(214, 632, 452, 748, 36, TEAL_L, 6)    # intact left cushion
    o_rrect(572, 632, 810, 748, 36, TEAL_L, 6)    # intact right cushion

    # tail sweeping across the seat to the right, cream tip in the fluff
    o_line([(620, 730), (716, 772), (798, 764)], 48, GOLD_D, 7)
    cloud([(812, 756, 30), (786, 780, 24)])

    # stuffing erupting out of the centre cushion, over the seat
    cloud([(306, 676, 66), (402, 630, 76), (512, 614, 82),
           (622, 630, 76), (718, 676, 66), (356, 716, 70),
           (668, 716, 70), (512, 700, 80)])

    # the exploded centre cushion: big torn fabric flaps, jagged seam
    o_poly([(356, 716), (262, 786), (356, 786), (330, 842), (438, 792),
            (512, 848), (586, 792), (694, 842), (668, 786), (762, 786),
            (668, 716), (596, 772), (512, 736), (428, 772)], TEAL, 7)
    # torn flaps peeled right back: pale backing, snapped stitches, and
    # burst ticks at the tips so the rip reads at thumbnail size
    o_poly([(332, 716), (212, 630), (354, 616)], TEAL_D, 6)   # flap, left
    o_poly([(692, 716), (812, 630), (670, 616)], TEAL_D, 6)   # flap, right
    poly([(324, 698), (240, 642), (340, 632)], (168, 205, 200))
    poly([(700, 698), (784, 642), (684, 632)], (168, 205, 200))
    for x0, y0, x1, y1 in ((262, 656, 288, 650), (302, 646, 328, 640),
                           (762, 656, 736, 650), (722, 646, 696, 640)):
        line([(x0, y0), (x1, y1)], 5, WALL)        # stitches, snapped
    for pts in ([(190, 602), (164, 578)], [(184, 634), (150, 634)],
                [(198, 666), (172, 690)], [(834, 602), (860, 578)],
                [(840, 634), (874, 634)], [(826, 666), (852, 690)]):
        line(pts, 7, INK)                          # burst ticks
    for x0, y0, x1, y1 in ((330, 800, 374, 776), (452, 812, 488, 788),
                           (538, 788, 574, 812), (650, 776, 694, 800)):
        line([(x0, y0), (x1, y1)], 6, WALL)        # snapped stitches

    # ------------------------------------------------------------- the dog
    # tail draped over the left arm, wagging hard: not a remorseful bone
    # in his body. Drawn before the haunches so its base tucks behind him.
    o_line([(398, 728), (306, 764), (232, 744), (196, 700)], 44, GOLD_D, 7)
    o_rot(192, 696, 36, 25, -52, CREAM, 7)         # cream tip
    arc(192, 700, 58, 58, 152, 228, 7, INK)        # wag motion arcs
    arc(192, 700, 84, 84, 158, 222, 7, INK)

    # haunches splayed either side, planted in the wreckage
    o_rot(382, 712, 104, 78, -24, GOLD, 7)
    o_rot(642, 712, 104, 78, 24, GOLD, 7)
    # hind paws, toes up, utterly relaxed
    o_rot(330, 792, 62, 34, -14, CREAM, 7)
    o_rot(694, 792, 62, 34, 14, CREAM, 7)
    for x, y in ((306, 778), (338, 772), (686, 772), (718, 778)):
        line([(x, y), (x + 4, y + 20)], 6, INK)

    # body, chest out, proud as a statue
    o_ellipse(512, 592, 158, 182, GOLD, 8)
    ellipse(512, 636, 98, 128, CREAM)              # chest bib
    arc(512, 636, 98, 128, 24, 156, 6, GOLD_D)     # bib edge

    # planted front leg (viewer left)
    o_line([(448, 636), (436, 768)], 64, GOLD, 7)
    o_ellipse(432, 792, 56, 34, CREAM, 7)
    for x in (408, 436, 464):
        line([(x, 776), (x, 798)], 6, INK)

    # raised paw (viewer right): "who, me?" in limb form
    o_line([(584, 592), (700, 504), (752, 410)], 62, GOLD, 7)
    o_rot(768, 372, 50, 60, 16, CREAM, 7)
    ellipse(768, 388, 22, 17, PINK)                # main pad
    for cx, cy in ((732, 340), (760, 326), (790, 330), (812, 352)):
        ellipse(cx, cy, 11, 14, PINK)              # toe beans
    # a scrap of cushion fabric still clinging to the innocent paw --
    # big enough to convict, pale backing and snapped stitches showing
    o_poly([(714, 412), (788, 438), (734, 496)], TEAL, 5)
    poly([(728, 430), (768, 444), (740, 478)], (168, 205, 200))
    line([(738, 452), (754, 462)], 5, WALL)

    # ears first, head over them
    o_rot(362, 392, 56, 122, 16, GOLD_D, 7)
    o_rot(662, 392, 56, 122, -16, GOLD_D, 7)
    rot_ellipse(370, 410, 30, 86, 16, (205, 138, 66))
    rot_ellipse(654, 410, 30, 86, -16, (205, 138, 66))

    # head, chin up
    o_ellipse(512, 362, 168, 148, GOLD, 8)
    ellipse(512, 306, 118, 74, GOLD_L)             # forehead light
    o_ellipse(512, 432, 100, 68, CREAM, 6)         # muzzle
    ellipse(404, 428, 30, 18, PINK)                # blush
    ellipse(620, 428, 30, 18, PINK)

    # nose + smug little mouth
    o_ellipse(512, 414, 36, 26, INK, 3)
    ellipse(499, 405, 11, 7, (120, 96, 84))
    line([(512, 440), (512, 456)], 7, INK)
    arc(486, 448, 28, 20, 8, 96, 7, INK)           # left lip
    arc(540, 444, 30, 22, 74, 178, 7, INK)         # smirk rising right

    # side-eye: pupils slid hard left, lids half down, brows serenely up
    for cx in (448, 576):
        o_ellipse(cx, 360, 34, 36, WHITE, 6)
        ellipse(cx - 19, 368, 14, 17, INK)         # pupil, looking away
        ellipse(cx - 23, 362, 5, 6, WHITE)
        arc(cx, 356, 36, 38, 190, 350, 20, GOLD_D)  # heavy, unbothered lid
        arc(cx, 338, 38, 30, 208, 332, 9, INK)      # raised brow

    # fluff wig perched on top, side puffs over the ears
    cloud([(412, 252, 46), (472, 224, 54), (540, 220, 56),
           (602, 244, 48), (368, 292, 36), (652, 292, 36)])
    # a halo of pure innocence, slightly crooked
    arc(512, 158, 86, 26, 0, 360, 11, HALO)
    arc(512, 158, 86, 26, 150, 330, 11, (214, 158, 40))

    # one incriminating tuft stuck to the cheek
    cloud([(636, 452, 24), (658, 470, 18)], shade=False)

    # stuffing piled against the haunches: the dog sits IN the explosion
    cloud([(298, 762, 46), (352, 786, 38)])
    cloud([(726, 762, 46), (672, 786, 38)])
    cloud([(512, 826, 40), (458, 838, 30), (566, 838, 30)])

    # the torn front seam, hanging in plain sight below his belly:
    # jagged fabric, stuffing bursting through the slit, burst ticks
    cloud([(512, 816, 27), (478, 826, 20), (546, 826, 20)])
    o_poly([(436, 828), (478, 808), (512, 832), (546, 808), (588, 828),
            (570, 868), (512, 848), (454, 868)], TEAL, 6)
    line([(458, 838), (486, 829), (512, 841), (538, 829), (566, 838)],
         6, INK)                                    # jagged slit
    for x0, y0, x1, y1 in ((452, 836, 468, 848), (556, 848, 572, 836)):
        line([(x0, y0), (x1, y1)], 5, WALL)        # snapped stitches
    for pts in ([(424, 806), (396, 784)], [(600, 806), (628, 784)],
                [(420, 848), (390, 848)], [(604, 848), (634, 848)]):
        line(pts, 7, INK)                          # burst ticks

    # ------------------------------------------------- fluff, everywhere
    # flying puffs
    for cx, cy, r in ((168, 392, 40), (238, 300, 30), (884, 282, 40),
                      (908, 452, 34), (128, 520, 30), (788, 196, 34),
                      (262, 168, 28), (700, 116, 24), (330, 96, 20)):
        cloud([(cx, cy, r), (cx + r * 0.8, cy + r * 0.3, r * 0.66)])
    # drifts on the arms
    cloud([(140, 528, 36), (196, 540, 28)])
    cloud([(884, 528, 36), (828, 540, 28)])
    # foreground drifts spilling onto rug and floor
    cloud([(196, 866, 58), (282, 886, 48), (140, 902, 44)])
    cloud([(828, 866, 58), (742, 886, 48), (884, 902, 44)])
    cloud([(452, 902, 44), (540, 916, 50), (618, 900, 40)])
    # paw prints pressed into the drifts, trailing off across the rug
    paw_print(212, 884, 1.0, -16, (146, 172, 182))
    paw_print(812, 884, 1.0, 14, (146, 172, 182))
    paw_print(368, 948, 0.75, -12, (240, 220, 200))
    # evidence tag tied to the torn seam, hanging over the wreckage
    line([(548, 860), (536, 890), (556, 918)], 6, RUG)   # string
    evidence_tag(642, 912, -7)
    # loose bits in the air and on the floor
    for cx, cy, rx, ry, d in ((196, 640, 30, 13, -30), (836, 640, 30, 13, 24),
                              (300, 470, 24, 11, 40), (724, 282, 22, 10, -36),
                              (168, 742, 26, 12, 18), (862, 752, 26, 12, -18),
                              (398, 150, 20, 9, 28), (96, 330, 22, 10, -24),
                              (936, 586, 24, 11, 30), (512, 962, 30, 12, -8),
                              (286, 962, 24, 10, 16), (742, 962, 24, 10, -16)):
        fluff_bit(cx, cy, rx, ry, d)


# ------------------------------------------------------------------- output
def write_png(path):
    # box downsample 2x -> 1x
    raw = bytearray()
    for y in range(H):
        raw.append(0)                              # filter: none
        r0 = (2 * y) * IW * 3
        r1 = r0 + IW * 3
        for x in range(W):
            i = r0 + 6 * x
            j = r1 + 6 * x
            raw += bytes((
                (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2,
                (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2,
                (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2,
            ))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
