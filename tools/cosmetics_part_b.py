#!/usr/bin/env python3
"""
Crafted Part B outfits & upgraded default Adventurer hero sprites for Dungeonle.

Exports:
  - build_part_b(atlas=None, meta=None, ski=None) -> dict[str, Image.Image]
      Returns 20x20 RGBA frames (idle_0..3, run_0..3, dash_0..1, charge_0..1) for:
        * costume_yeti     (Snow Yeti)
        * costume_gold     (Gilded Paladin)
        * costume_skeleton (Bone Knight)
        * costume_phantom  (Spectral Wraith)
      Plus default_idle_0..3 matching the upgraded Adventurer.
  - build_default_hero() -> dict[str, Image.Image]
      Returns 20x20 RGBA frames for dungeon_atlas.png:
        * hero_idle_0..3, hero_run_0..3, hero_dash_0..1, hero_charge_0..1
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image

OUTLINE = (28, 18, 33, 255)        # #1c1221 unified plum-black outline
DEEP_VOID = (26, 20, 44, 255)      # #1a142c deep shadow / eye socket
CREAM_SPEC = (243, 230, 200, 255)  # #f3e6c8 warm parchment highlight

SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/outfits_b_preview.png"
)

Color = tuple[int, int, int, int]


def _rgba(hex_str: str) -> Color:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def paint_grid20(rows: list[str], palette: dict[str, Color]) -> Image.Image:
    """Paint a 20x20 RGBA sprite from ASCII rows."""
    assert len(rows) == 20, f"Expected 20 rows, got {len(rows)}"
    img = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        assert len(row) == 20, f"Row {y} length {len(row)} != 20: {row!r}"
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = palette[ch]
    return img


def set_pixels(img: Image.Image, edits: list[tuple[int, int, Color | None]]) -> Image.Image:
    """Return a copy with explicit (x, y, color_or_None) pixel edits."""
    out = img.copy()
    px = out.load()
    for x, y, col in edits:
        if 0 <= x < out.width and 0 <= y < out.height:
            px[x, y] = (0, 0, 0, 0) if col is None else col
    return out


def shift_img(img: Image.Image, dx: int = 0, dy: int = 0) -> Image.Image:
    """Shift a 20x20 sprite cleanly within 20x20 bounds."""
    out = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    out.alpha_composite(img, (dx, dy))
    return out


def shift_upper_breath(cell20: Image.Image, anchor_y: int = 16) -> Image.Image:
    """1px breathing squash: keeps grounded feet at anchor_y..18, shifts upper body down 1px."""
    out = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    src = cell20.load()
    dst = out.load()
    for y in range(anchor_y, 20):
        for x in range(20):
            dst[x, y] = src[x, y]
    for y in range(anchor_y - 1, 0, -1):
        for x in range(20):
            c = src[x, y]
            if c[3] >= 128 and (y + 1 <= anchor_y or dst[x, y + 1][3] < 128):
                dst[x, y + 1] = c
    return out


def add_rim_highlight(
    cell20: Image.Image,
    lit_col: Color,
    trail_col: Color | None = None,
) -> Image.Image:
    """Replace outer top/left outline pixels with a directional rim highlight."""
    out = cell20.copy()
    px = out.load()
    w, h = out.size
    lit_hits: list[tuple[int, int]] = []
    trail_hits: list[tuple[int, int]] = []
    for y in range(h - 2):
        for x in range(w):
            if px[x, y][:3] == OUTLINE[:3] and px[x, y][3] >= 128:
                top_empty = y == 0 or px[x, y - 1][3] < 128
                left_empty = x == 0 or px[x - 1, y][3] < 128
                right_empty = x == w - 1 or px[x + 1, y][3] < 128
                if top_empty or left_empty or right_empty:
                    lit_hits.append((x, y))
                elif False and right_empty and trail_col is not None:
                    trail_hits.append((x, y))
    for x, y in lit_hits:
        px[x, y] = lit_col
    if trail_col is not None:
        for x, y in trail_hits:
            px[x, y] = trail_col
    return out


# ---------------------------------------------------------------------------
# 1. Default Adventurer (hero_* & default_idle_*) — 14 colors
# ---------------------------------------------------------------------------

HERO_PAL: dict[str, Color] = {
    "#": OUTLINE,           # 1
    "k": DEEP_VOID,         # 2
    "C": CREAM_SPEC,        # 3 (shared highlight / buckle glint)
    # Warm chestnut hair (uses 'u' for shared deep shadow)
    "h": _rgba("#d68e56"),  # 4 (also brass buckle mid)
    "b": _rgba("#9e5834"),  # 5 (also leather boot highlight)
    # Skin (warm peach -> rose-umber shade)
    "s": _rgba("#f2c48d"),  # 6
    "m": _rgba("#d99462"),  # 7
    "d": _rgba("#a36248"),  # 8
    # Dusty-crimson scarf
    "r": _rgba("#cf5552"),  # 9
    "R": _rgba("#9c333e"),  # 10
    # Earthy warm tunic & shared deep warm shadow (hair/tunic/boots)
    "t": _rgba("#b59872"),  # 11
    "T": _rgba("#856a4e"),  # 12
    "u": _rgba("#543f3d"),  # 13
    # Asymmetric iron shoulder pad (viewer's left)
    "i": _rgba("#b6c4d6"),  # 14 (uses 'T'/'u' or steel mid? wait: keep 14 colors!)
}
# Add steel mid while staying <=14 colors by sharing 'd' or dropping 'd' (use 'm' for blink/cheek & 'b' for hair/boot shadow?):
# Better: keep 'd' as deep umber/crimson-plum shadow? Let's make HERO_PAL exactly 14 crisp colors!
HERO_PAL = {
    "#": OUTLINE,           # 1
    "k": DEEP_VOID,         # 2
    "C": CREAM_SPEC,        # 3 (iron specular + buckle glint)
    "h": _rgba("#d68e56"),  # 4 (hair highlight + brass buckle)
    "b": _rgba("#9e5834"),  # 5 (chestnut mid + boot leather)
    "s": _rgba("#f2c48d"),  # 6 (skin light)
    "m": _rgba("#d99462"),  # 7 (skin mid + cheek)
    "r": _rgba("#cf5552"),  # 8 (dusty-crimson scarf light)
    "R": _rgba("#9c333e"),  # 9 (dusty-crimson scarf shade)
    "t": _rgba("#b59872"),  # 10 (earthy tunic light)
    "T": _rgba("#856a4e"),  # 11 (earthy tunic mid)
    "u": _rgba("#543f3d"),  # 12 (shared deep umber-plum shadow: hair/belt/tunic/boots)
    "i": _rgba("#b6c4d6"),  # 13 (iron pauldron light)
    "I": _rgba("#74859e"),  # 14 (iron pauldron mid)
}


def _build_adventurer_frames() -> dict[str, Image.Image]:
    base = paint_grid20(
        [
            "....................",
            "....................",
            "....................",
            "......########......",
            ".....#hhhbbbbu#.....",
            "....##hbbbbbbu##....",
            "....#bbmmmmmmbu#....",
            "....#bmssssssmb#....",
            "....#mssksssksm#....",
            "....##ssksssks##....",
            "....##mmssssmm##....",
            ".....#rrrrrrrr#.....",
            "...##rRRrrRrrR##....",
            "..#CiI#tTTTTTTTu#...",
            "..#iII#tTTTTTuuT#...",
            "..#II#uuhCuhTTum#...",
            "..#####TT##TT#####..",
            "...###bbu##ubb###...",
            "....................",
            "....................",
        ],
        HERO_PAL,
    )
    base = set_pixels(
        base,
        [
            # Center-overhead cel-shaded chestnut hair (lit across top crown, balanced temples)
            (6, 4, HERO_PAL["b"]), (7, 4, HERO_PAL["h"]), (8, 4, HERO_PAL["h"]),
            (9, 4, HERO_PAL["h"]), (10, 4, HERO_PAL["h"]), (11, 4, HERO_PAL["h"]),
            (12, 4, HERO_PAL["h"]), (13, 4, HERO_PAL["b"]),
            (6, 5, HERO_PAL["b"]), (7, 5, HERO_PAL["h"]), (8, 5, HERO_PAL["b"]),
            (9, 5, HERO_PAL["b"]), (10, 5, HERO_PAL["b"]), (11, 5, HERO_PAL["b"]),
            (12, 5, HERO_PAL["h"]), (13, 5, HERO_PAL["b"]),
            # Face & eyes (x=8, x=12, y=8..9)
            (5, 6, HERO_PAL["b"]), (6, 6, HERO_PAL["m"]),
            (13, 6, HERO_PAL["m"]), (14, 6, HERO_PAL["b"]), (15, 6, HERO_PAL["#"]),
            (8, 8, HERO_PAL["k"]), (12, 8, HERO_PAL["k"]),
            (8, 9, HERO_PAL["k"]), (12, 9, HERO_PAL["k"]),
            # Symmetric chest tunic top highlight -> waist shade
            (7, 13, HERO_PAL["t"]), (8, 13, HERO_PAL["t"]), (9, 13, HERO_PAL["t"]),
            (10, 13, HERO_PAL["t"]), (11, 13, HERO_PAL["t"]), (12, 13, HERO_PAL["t"]),
            (7, 14, HERO_PAL["T"]), (8, 14, HERO_PAL["T"]), (9, 14, HERO_PAL["T"]),
            (10, 14, HERO_PAL["T"]), (11, 14, HERO_PAL["T"]), (12, 14, HERO_PAL["T"]),
            # Stitched leather belt + tarnished brass buckle at y=15
            (6, 15, HERO_PAL["u"]), (7, 15, HERO_PAL["b"]), (8, 15, HERO_PAL["u"]),
            (9, 15, HERO_PAL["C"]), (10, 15, HERO_PAL["h"]),
            (11, 15, HERO_PAL["u"]), (12, 15, HERO_PAL["b"]), (13, 15, HERO_PAL["u"]),
            # Iron shoulder pad (left, x=3..5, top-lit)
            (3, 13, HERO_PAL["C"]), (4, 13, HERO_PAL["i"]), (5, 13, HERO_PAL["I"]),
            (3, 14, HERO_PAL["i"]), (4, 14, HERO_PAL["I"]), (5, 14, HERO_PAL["I"]),
            (3, 15, HERO_PAL["I"]), (4, 15, HERO_PAL["I"]),
        ],
    )

    idle0 = base
    idle1 = shift_upper_breath(idle0, anchor_y=16)

    # idle_2: dusty-crimson scarf knot flutters 1px left & iron pauldron catches specular
    idle2 = set_pixels(
        idle0,
        [
            (2, 12, HERO_PAL["#"]),
            (3, 12, HERO_PAL["r"]),
            (4, 12, HERO_PAL["R"]),
            (3, 13, HERO_PAL["C"]),
            (4, 13, HERO_PAL["C"]),
        ],
    )

    # idle_3: expressive blink
    idle3 = set_pixels(
        idle0,
        [
            (8, 8, HERO_PAL["m"]),
            (12, 8, HERO_PAL["m"]),
            (8, 9, HERO_PAL["b"]),
            (12, 9, HERO_PAL["b"]),
        ],
    )

    # run_0: lift left boot 1px up (showing sole at y=16), right arm forward, scarf fluttering
    run0 = shift_img(idle2, 0, -1)
    run0 = set_pixels(
        run0,
        [
            # Left leg lifted: boot visible at y=15, outline at y=16
            (6, 15, HERO_PAL["b"]),
            (7, 15, HERO_PAL["b"]),
            (8, 15, HERO_PAL["u"]),
            (5, 16, HERO_PAL["#"]),
            (6, 16, HERO_PAL["#"]),
            (7, 16, HERO_PAL["#"]),
            (8, 16, HERO_PAL["#"]),
            (9, 16, None),
            (4, 16, None),
            # Right arm swings forward
            (16, 14, HERO_PAL["s"]),
            (16, 15, HERO_PAL["#"]),
        ],
    )

    run1 = shift_upper_breath(idle0, anchor_y=16)

    # run_2: lift right boot 1px up, left pauldron swings slightly down
    run2 = shift_img(idle0, 0, -1)
    run2 = set_pixels(
        run2,
        [
            (11, 15, HERO_PAL["u"]),
            (12, 15, HERO_PAL["b"]),
            (13, 15, HERO_PAL["b"]),
            (10, 16, None),
            (11, 16, HERO_PAL["#"]),
            (12, 16, HERO_PAL["#"]),
            (13, 16, HERO_PAL["#"]),
            (14, 16, HERO_PAL["#"]),
            (15, 16, None),
            # Scarf streams back left
            (2, 11, HERO_PAL["#"]),
            (3, 11, HERO_PAL["r"]),
            (2, 12, HERO_PAL["#"]),
            (3, 12, HERO_PAL["R"]),
        ],
    )

    run3 = idle0.copy()

    dash0 = shift_upper_breath(
        add_rim_highlight(shift_img(idle2, 1, 0), HERO_PAL["C"], HERO_PAL["h"]),
        anchor_y=16,
    )
    dash1 = add_rim_highlight(shift_img(idle0, 0, -1), HERO_PAL["h"], HERO_PAL["T"])
    charge0 = shift_upper_breath(
        add_rim_highlight(idle0, HERO_PAL["C"], HERO_PAL["h"]),
        anchor_y=16,
    )
    charge1 = add_rim_highlight(shift_img(idle2, 0, -1), HERO_PAL["h"], HERO_PAL["C"])

    return {
        "idle_0": idle0,
        "idle_1": idle1,
        "idle_2": idle2,
        "idle_3": idle3,
        "run_0": run0,
        "run_1": run1,
        "run_2": run2,
        "run_3": run3,
        "dash_0": dash0,
        "dash_1": dash1,
        "charge_0": charge0,
        "charge_1": charge1,
    }


# ---------------------------------------------------------------------------
# 2. Snow Yeti (costume_yeti) — 11 colors
# ---------------------------------------------------------------------------

YETI_PAL: dict[str, Color] = {
    "#": OUTLINE,
    "k": DEEP_VOID,
    "C": CREAM_SPEC,
    # Pale frost-ivory -> cool ice-blue -> slate-blue fur ramp
    "w": _rgba("#eef4f8"),
    "f": _rgba("#c7d7e6"),
    "s": _rgba("#8ca3bf"),
    "S": _rgba("#556987"),
    # Weathered horns
    "h": _rgba("#d6cab2"),
    "H": _rgba("#7d7382"),
    # Expressive amber/crimson eyes
    "e": _rgba("#d94c4c"),
    "a": _rgba("#f09a54"),
}


def _build_yeti_frames() -> dict[str, Image.Image]:
    # Grounded yeti with crisp 1px outline, two weathered brow horns (x=3..5 and x=14..16, y=3..5),
    # asymmetric shaggy fur tufts, expressive amber/crimson eyes at x=8,12 y=8..9,
    # ONE crooked jutting tusk at x=11, y=10..11!
    base = paint_grid20(
        [
            "....................",
            "....................",
            "....................",
            "...##.########.##...",
            "..#hH#Cwwwwwwf#Hh#..",
            "..#H##wffffffs##H#..",
            "...#Cfffffffffsss#..",
            "..#wffssssssssfss#..",
            "..#wffsekffkesfss#..",
            "...#ffsaeffaesfss#..",
            "..#wfsffkkkCssfs#...",
            ".#CfffsskkkCsssff#..",
            ".#wff#fffffffss#fs#.",
            ".#ffs#ffwwfffss#fS#.",
            ".#fS##fwwwfffsS#SS#.",
            "..###SSffwwffSS###..",
            "...##fffS##Sffs##...",
            "...#Cff#....#fsS#...",
            "....###......###....",
            "....................",
        ],
        YETI_PAL,
    )
    base = set_pixels(
        base,
        [
            # Clean weathered horns at brow sides (left curves out, right slightly shorter/chipped)
            (3, 3, YETI_PAL["#"]), (4, 3, YETI_PAL["#"]),
            (2, 4, YETI_PAL["#"]), (3, 4, YETI_PAL["h"]), (4, 4, YETI_PAL["H"]),
            (3, 5, YETI_PAL["H"]), (4, 5, YETI_PAL["#"]),
            (15, 3, YETI_PAL["#"]), (16, 3, YETI_PAL["#"]),
            (15, 4, YETI_PAL["H"]), (16, 4, YETI_PAL["h"]), (17, 4, YETI_PAL["#"]),
            (15, 5, YETI_PAL["#"]), (16, 5, YETI_PAL["H"]),
            # Eyes at exact x=8, x=12, y=8..9
            (7, 8, YETI_PAL["s"]), (8, 8, YETI_PAL["e"]), (9, 8, YETI_PAL["s"]),
            (10, 8, YETI_PAL["f"]),
            (11, 8, YETI_PAL["s"]), (12, 8, YETI_PAL["e"]), (13, 8, YETI_PAL["s"]),
            (7, 9, YETI_PAL["f"]), (8, 9, YETI_PAL["a"]), (9, 9, YETI_PAL["f"]),
            (10, 9, YETI_PAL["f"]),
            (11, 9, YETI_PAL["f"]), (12, 9, YETI_PAL["a"]), (13, 9, YETI_PAL["f"]),
            # Mouth & ONE crooked jutting tusk on right jaw (x=11, y=10..11)
            (8, 10, YETI_PAL["f"]), (9, 10, YETI_PAL["k"]), (10, 10, YETI_PAL["k"]),
            (11, 10, YETI_PAL["C"]), (12, 10, YETI_PAL["f"]),
            (8, 11, YETI_PAL["k"]), (9, 11, YETI_PAL["k"]), (10, 11, YETI_PAL["k"]),
            (11, 11, YETI_PAL["C"]), (12, 11, YETI_PAL["s"]),
        ],
    )

    idle0 = base
    idle1 = shift_upper_breath(idle0, anchor_y=17)

    # idle_2: eye flare + shaggy chest/shoulder puff
    idle2 = set_pixels(
        idle0,
        [
            (8, 8, YETI_PAL["a"]),
            (12, 8, YETI_PAL["a"]),
            (8, 9, YETI_PAL["C"]),
            (12, 9, YETI_PAL["C"]),
            (1, 12, YETI_PAL["w"]),
            (1, 13, YETI_PAL["f"]),
        ],
    )

    # idle_3: heavy frost blink
    idle3 = set_pixels(
        idle0,
        [
            (8, 8, YETI_PAL["s"]),
            (12, 8, YETI_PAL["s"]),
            (8, 9, YETI_PAL["S"]),
            (12, 9, YETI_PAL["S"]),
        ],
    )

    # run_0: left stomp lifted, left arm tucked back, right shaggy arm reaching up/forward!
    run0 = shift_img(idle0, 0, -1)
    run0 = set_pixels(
        run0,
        [
            # Left leg lifted cleanly
            (4, 16, YETI_PAL["#"]),
            (5, 16, YETI_PAL["C"]),
            (6, 16, YETI_PAL["f"]),
            (7, 16, YETI_PAL["#"]),
            (3, 17, None),
            (4, 17, YETI_PAL["#"]),
            (5, 17, YETI_PAL["#"]),
            (6, 17, YETI_PAL["#"]),
            (7, 17, None),
            # Left arm tucked back (higher)
            (1, 13, None),
            (2, 13, YETI_PAL["#"]),
            (2, 14, YETI_PAL["#"]),
            (3, 14, None),
            # Right arm reaches outward/down
            (17, 12, YETI_PAL["f"]),
            (18, 12, YETI_PAL["#"]),
            (17, 13, YETI_PAL["s"]),
            (18, 13, YETI_PAL["#"]),
            (17, 14, YETI_PAL["#"]),
            (18, 14, None),
        ],
    )

    run1 = shift_upper_breath(idle0, anchor_y=17)

    # run_2: right stomp lifted, left shaggy arm swings wide forward!
    run2 = shift_img(idle2, 0, -1)
    run2 = set_pixels(
        run2,
        [
            # Right leg lifted cleanly
            (12, 16, YETI_PAL["#"]),
            (13, 16, YETI_PAL["f"]),
            (14, 16, YETI_PAL["S"]),
            (15, 16, YETI_PAL["#"]),
            (12, 17, None),
            (13, 17, YETI_PAL["#"]),
            (14, 17, YETI_PAL["#"]),
            (15, 17, YETI_PAL["#"]),
            (16, 17, None),
            # Left arm swings wide forward
            (0, 12, YETI_PAL["#"]),
            (1, 12, YETI_PAL["w"]),
            (0, 13, YETI_PAL["#"]),
            (1, 13, YETI_PAL["f"]),
        ],
    )

    run3 = idle0.copy()

    # Keep crisp #1c1221 inner creases; tint only upper/leading outline with glacier-ice rim
    dash0 = shift_upper_breath(
        add_rim_highlight(shift_img(idle2, 1, 0), YETI_PAL["s"], YETI_PAL["S"]),
        anchor_y=17,
    )
    dash1 = add_rim_highlight(shift_img(idle0, 0, -1), YETI_PAL["s"], YETI_PAL["S"])
    charge0 = shift_upper_breath(
        add_rim_highlight(idle0, YETI_PAL["s"], YETI_PAL["S"]),
        anchor_y=17,
    )
    charge1 = add_rim_highlight(shift_img(idle2, 0, -1), YETI_PAL["f"], YETI_PAL["s"])

    return {
        "idle_0": idle0,
        "idle_1": idle1,
        "idle_2": idle2,
        "idle_3": idle3,
        "run_0": run0,
        "run_1": run1,
        "run_2": run2,
        "run_3": run3,
        "dash_0": dash0,
        "dash_1": dash1,
        "charge_0": charge0,
        "charge_1": charge1,
    }


# ---------------------------------------------------------------------------
# 3. Gilded Paladin (costume_gold) — 11 colors
# ---------------------------------------------------------------------------

GOLD_PAL: dict[str, Color] = {
    "#": OUTLINE,
    "k": DEEP_VOID,
    "C": CREAM_SPEC,
    # Burnished antique gold ramp (NO raw Tailwind yellow)
    "y": _rgba("#e8c474"),  # pale burnished gold
    "g": _rgba("#bd883a"),  # antique ochre mid
    "G": _rgba("#875428"),  # bronze shade
    "o": _rgba("#542d2b"),  # russet-plum shadow
    # Dusty-crimson cape & tabard
    "r": _rgba("#c94d50"),
    "R": _rgba("#912f3a"),
    "X": _rgba("#591d2b"),
    # Subtle steel visor glint
    "v": _rgba("#9cb4c9"),
}


def _build_gold_frames() -> dict[str, Image.Image]:
    # Classic Paladin greathelm with T-visor & nose guard, russet-plum chin shadow,
    # integrated asymmetric left shoulder pauldron (x=2..6) with tiny battle dent at (4,11),
    # dusty-crimson cape draping cleanly down the right flank (x=14..17), grounded sabatons!
    base = paint_grid20(
        [
            "....................",
            "....................",
            "....................",
            "......########......",
            ".....#yCyyyyCy#.....",
            "....##gyyyyyyg##....",
            "....#GggggggggG#....",
            "....#yygkkgykgG#....",
            "....#ygkvkGvkvG#....",
            "....##ggokGokGo#....",
            ".....#oGGooGGo#.....",
            "...##.#o#####o#.....",
            "..#Cy#GgyyyyggG#....",
            "..#ygg#ggggggggR#...",
            "..#gGG#gGrrrrGoRX#..",
            "...#oo#GgrXXrgGRX#..",
            "....###Gg####gG##...",
            ".....##gG#..#Gg#....",
            "......###....###....",
            "....................",
        ],
        GOLD_PAL,
    )
    base = set_pixels(
        base,
        [
            # Clean centered Paladin T-visor with center-overhead brow & cheek shading:
            (6, 7, GOLD_PAL["g"]), (7, 7, GOLD_PAL["y"]), (8, 7, GOLD_PAL["y"]), (9, 7, GOLD_PAL["y"]), (10, 7, GOLD_PAL["y"]), (11, 7, GOLD_PAL["y"]), (12, 7, GOLD_PAL["y"]), (13, 7, GOLD_PAL["g"]),
            (6, 8, GOLD_PAL["G"]), (7, 8, GOLD_PAL["k"]), (8, 8, GOLD_PAL["v"]), (9, 8, GOLD_PAL["k"]), (10, 8, GOLD_PAL["k"]), (11, 8, GOLD_PAL["k"]), (12, 8, GOLD_PAL["v"]), (13, 8, GOLD_PAL["G"]),
            (6, 9, GOLD_PAL["G"]), (7, 9, GOLD_PAL["g"]), (8, 9, GOLD_PAL["g"]), (9, 9, GOLD_PAL["k"]), (10, 9, GOLD_PAL["k"]), (11, 9, GOLD_PAL["g"]), (12, 9, GOLD_PAL["g"]), (13, 9, GOLD_PAL["G"]),
            # Solid gorget collar (y=11) separating helm from breastplate cleanly
            (6, 11, GOLD_PAL["o"]), (7, 11, GOLD_PAL["g"]), (8, 11, GOLD_PAL["y"]), (9, 11, GOLD_PAL["y"]),
            (10, 11, GOLD_PAL["y"]), (11, 11, GOLD_PAL["y"]), (12, 11, GOLD_PAL["g"]), (13, 11, GOLD_PAL["o"]),
            # Compact shoulder pauldron (left, top-lit)
            (2, 11, None), (3, 11, GOLD_PAL["#"]), (4, 11, None), (5, 11, GOLD_PAL["#"]),
            (2, 12, GOLD_PAL["#"]), (3, 12, GOLD_PAL["y"]), (4, 12, GOLD_PAL["o"]), (5, 12, GOLD_PAL["y"]), (6, 12, GOLD_PAL["y"]),
            (2, 13, GOLD_PAL["#"]), (3, 13, GOLD_PAL["g"]), (4, 13, GOLD_PAL["g"]), (5, 13, GOLD_PAL["G"]), (6, 13, GOLD_PAL["g"]),
            (2, 14, None), (3, 14, GOLD_PAL["#"]), (4, 14, GOLD_PAL["G"]), (5, 14, GOLD_PAL["o"]), (6, 14, GOLD_PAL["#"]),
            (3, 15, None), (4, 15, GOLD_PAL["#"]), (5, 15, GOLD_PAL["#"]),
            # Right shoulder armor + trailing dusty-crimson cape
            (14, 12, GOLD_PAL["y"]), (15, 12, GOLD_PAL["r"]), (16, 12, GOLD_PAL["#"]),
            (14, 13, GOLD_PAL["g"]), (15, 13, GOLD_PAL["r"]), (16, 13, GOLD_PAL["R"]), (17, 13, GOLD_PAL["#"]),
            (14, 14, GOLD_PAL["G"]), (15, 14, GOLD_PAL["R"]), (16, 14, GOLD_PAL["R"]), (17, 14, GOLD_PAL["#"]),
            (14, 15, GOLD_PAL["G"]), (15, 15, GOLD_PAL["R"]), (16, 15, GOLD_PAL["X"]), (17, 15, GOLD_PAL["#"]),
            (15, 16, GOLD_PAL["X"]), (16, 16, GOLD_PAL["#"]),
            (15, 17, GOLD_PAL["#"]),
            # Symmetric forward-facing sabatons at y=16..18 (left x=6..7, right x=12..13, mirroring cleanly!)
            (6, 16, GOLD_PAL["y"]), (7, 16, GOLD_PAL["g"]), (12, 16, GOLD_PAL["g"]), (13, 16, GOLD_PAL["y"]),
            (5, 17, GOLD_PAL["#"]), (6, 17, GOLD_PAL["g"]), (7, 17, GOLD_PAL["G"]), (8, 17, GOLD_PAL["#"]),
            (9, 17, None), (10, 17, None),
            (11, 17, GOLD_PAL["#"]), (12, 17, GOLD_PAL["G"]), (13, 17, GOLD_PAL["g"]), (14, 17, GOLD_PAL["#"]),
            (5, 18, None), (6, 18, GOLD_PAL["#"]), (7, 18, GOLD_PAL["#"]), (8, 18, None),
            (11, 18, None), (12, 18, GOLD_PAL["#"]), (13, 18, GOLD_PAL["#"]), (14, 18, None),
        ],
    )

    idle0 = base
    idle1 = shift_upper_breath(idle0, anchor_y=17)

    # idle_2: specular sweep on helm & pauldron + trailing cape billow right 1px
    idle2 = set_pixels(
        idle0,
        [
            (8, 8, GOLD_PAL["C"]),
            (12, 8, GOLD_PAL["C"]),
            (3, 12, GOLD_PAL["C"]),
            (17, 14, GOLD_PAL["R"]),
            (18, 14, GOLD_PAL["#"]),
            (17, 15, GOLD_PAL["X"]),
            (18, 15, GOLD_PAL["#"]),
            (16, 16, GOLD_PAL["X"]),
            (17, 16, GOLD_PAL["#"]),
        ],
    )

    # idle_3: visor shadow pulse
    idle3 = set_pixels(
        idle0,
        [
            (8, 8, GOLD_PAL["k"]),
            (12, 8, GOLD_PAL["k"]),
        ],
    )

    # run_0: lift left sabaton cleanly
    run0 = shift_img(idle2, 0, -1)
    run0 = set_pixels(
        run0,
        [
            (6, 16, GOLD_PAL["g"]),
            (7, 16, GOLD_PAL["G"]),
            (6, 17, GOLD_PAL["#"]),
            (7, 17, GOLD_PAL["#"]),
            (8, 17, None),
            (5, 17, None),
        ],
    )

    run1 = shift_upper_breath(idle0, anchor_y=17)

    # run_2: lift right sabaton cleanly
    run2 = shift_img(idle0, 0, -1)
    run2 = set_pixels(
        run2,
        [
            (12, 16, GOLD_PAL["G"]),
            (13, 16, GOLD_PAL["o"]),
            (11, 17, None),
            (12, 17, GOLD_PAL["#"]),
            (13, 17, GOLD_PAL["#"]),
            (14, 17, None),
        ],
    )

    run3 = idle0.copy()

    dash0 = shift_upper_breath(
        add_rim_highlight(shift_img(idle2, 1, 0), GOLD_PAL["C"], GOLD_PAL["g"]),
        anchor_y=17,
    )
    dash1 = add_rim_highlight(shift_img(idle0, 0, -1), GOLD_PAL["y"], GOLD_PAL["G"])
    charge0 = shift_upper_breath(
        add_rim_highlight(idle0, GOLD_PAL["C"], GOLD_PAL["y"]),
        anchor_y=17,
    )
    charge1 = add_rim_highlight(shift_img(idle2, 0, -1), GOLD_PAL["y"], GOLD_PAL["C"])

    return {
        "idle_0": idle0,
        "idle_1": idle1,
        "idle_2": idle2,
        "idle_3": idle3,
        "run_0": run0,
        "run_1": run1,
        "run_2": run2,
        "run_3": run3,
        "dash_0": dash0,
        "dash_1": dash1,
        "charge_0": charge0,
        "charge_1": charge1,
    }


# ---------------------------------------------------------------------------
# 4. Bone Knight (costume_skeleton) — 12 colors
# ---------------------------------------------------------------------------

SKEL_PAL: dict[str, Color] = {
    "#": OUTLINE,
    "k": DEEP_VOID,
    "C": CREAM_SPEC,
    # Warm parchment ivory -> cool lavender-grey skull/bones
    "b": _rgba("#dcd0b8"),
    "l": _rgba("#9a93ab"),
    "L": _rgba("#625b78"),
    # Hollow socket emerald pinpricks
    "e": _rgba("#6dc48a"),
    "E": _rgba("#dff2cc"),
    # Asymmetric iron shoulder guard (viewer's left)
    "i": _rgba("#c0ccd9"),
    "I": _rgba("#7c8ba3"),
    "S": _rgba("#48526b"),
    # Tattered crypt hem / cloak (desaturated plum-crypt)
    "p": _rgba("#6d507d"),
    "P": _rgba("#453154"),
}


def _build_skeleton_frames() -> dict[str, Image.Image]:
    # Clean separation: cranium + hairline crack -> hollow sockets -> clean jaw & 1px neck ->
    # 2 bold horizontal sculpted ribcage slats over dark thorax void -> tattered crypt hem!
    base = paint_grid20(
        [
            "....................",
            "....................",
            "....................",
            "......########......",
            ".....#lCbbbbCl#.....",
            "....##lbbbbbbbl##...",
            "....#lbbbbbbbbl#....",
            "....#bbbbbbbbbL#....",
            "....#bkkbbkkbbL#....",
            "....##kekbkekl##....",
            ".....#bCkbkCbl#.....",
            ".....###Cbb###......",
            "...##iI#k##k#p#.....",
            "..#CiI#CCkkbl#P#....",
            "..#IS##kkkkkk#pP#...",
            "..###p#CCkkbl#PP#...",
            "...#pP#bbkkll#P#....",
            "....#P#bL##lL#......",
            "......###..###......",
            "....................",
        ],
        SKEL_PAL,
    )
    base = set_pixels(
        base,
        [
            # Hairline crack on left temple (x=6..7, y=4..6)
            (6, 4, SKEL_PAL["l"]),
            (6, 5, SKEL_PAL["L"]),
            (7, 6, SKEL_PAL["l"]),
            # Clean hollow 2x2 sockets at x=7..8 and x=11..12 (y=8..9)
            (7, 8, SKEL_PAL["k"]), (8, 8, SKEL_PAL["k"]),
            (9, 8, SKEL_PAL["b"]), (10, 8, SKEL_PAL["b"]),
            (11, 8, SKEL_PAL["k"]), (12, 8, SKEL_PAL["k"]),
            (7, 9, SKEL_PAL["k"]), (8, 9, SKEL_PAL["e"]),
            (9, 9, SKEL_PAL["k"]), (10, 9, SKEL_PAL["l"]),
            (11, 9, SKEL_PAL["k"]), (12, 9, SKEL_PAL["e"]),
            # Clean cheekbone & jaw (y=10) + narrow dark neck (y=11)
            (6, 10, SKEL_PAL["b"]), (7, 10, SKEL_PAL["C"]), (8, 10, SKEL_PAL["k"]),
            (9, 10, SKEL_PAL["C"]), (10, 10, SKEL_PAL["k"]), (11, 10, SKEL_PAL["b"]),
            (12, 10, SKEL_PAL["l"]), (13, 10, SKEL_PAL["#"]),
            (6, 11, SKEL_PAL["#"]), (7, 11, SKEL_PAL["#"]), (8, 11, SKEL_PAL["#"]),
            (9, 11, SKEL_PAL["b"]), (10, 11, SKEL_PAL["l"]),
            (11, 11, SKEL_PAL["#"]), (12, 11, SKEL_PAL["#"]), (13, 11, SKEL_PAL["#"]),
            # Ribcage slats (2 clean pairs over dark thorax void y=12..15)
            # Rib 1 (y=12)
            (7, 12, SKEL_PAL["C"]), (8, 12, SKEL_PAL["b"]),
            (9, 12, SKEL_PAL["k"]), (10, 12, SKEL_PAL["k"]),
            (11, 12, SKEL_PAL["b"]), (12, 12, SKEL_PAL["l"]),
            # Thorax void + spine (y=13)
            (7, 13, SKEL_PAL["k"]), (8, 13, SKEL_PAL["k"]),
            (9, 13, SKEL_PAL["b"]), (10, 13, SKEL_PAL["l"]),
            (11, 13, SKEL_PAL["k"]), (12, 13, SKEL_PAL["k"]),
            # Rib 2 (y=14)
            (7, 14, SKEL_PAL["C"]), (8, 14, SKEL_PAL["b"]),
            (9, 14, SKEL_PAL["k"]), (10, 14, SKEL_PAL["k"]),
            (11, 14, SKEL_PAL["b"]), (12, 14, SKEL_PAL["l"]),
            # Pelvis / waist slat (y=15)
            (7, 15, SKEL_PAL["b"]), (8, 15, SKEL_PAL["b"]),
            (9, 15, SKEL_PAL["l"]), (10, 15, SKEL_PAL["l"]),
            (11, 15, SKEL_PAL["L"]), (12, 15, SKEL_PAL["L"]),
            # Asymmetric iron shoulder guard on left (x=2..5, y=12..14)
            (3, 12, SKEL_PAL["C"]), (4, 12, SKEL_PAL["i"]), (5, 12, SKEL_PAL["I"]),
            (3, 13, SKEL_PAL["i"]), (4, 13, SKEL_PAL["I"]), (5, 13, SKEL_PAL["S"]),
            (3, 14, SKEL_PAL["I"]), (4, 14, SKEL_PAL["S"]), (5, 14, SKEL_PAL["S"]),
            # Tattered crypt hem on flanks & clean bony feet (y=16..18)
            (14, 12, SKEL_PAL["p"]), (15, 12, SKEL_PAL["#"]),
            (14, 13, SKEL_PAL["b"]), (15, 13, SKEL_PAL["P"]), (16, 13, SKEL_PAL["#"]),
            (14, 14, SKEL_PAL["l"]), (15, 14, SKEL_PAL["p"]), (16, 14, SKEL_PAL["#"]),
            (14, 15, SKEL_PAL["P"]), (15, 15, SKEL_PAL["P"]), (16, 15, SKEL_PAL["#"]),
            (6, 16, SKEL_PAL["#"]), (7, 16, SKEL_PAL["b"]), (8, 16, SKEL_PAL["l"]),
            (9, 16, SKEL_PAL["#"]), (10, 16, SKEL_PAL["#"]),
            (11, 16, SKEL_PAL["l"]), (12, 16, SKEL_PAL["L"]), (13, 16, SKEL_PAL["#"]),
        ],
    )

    idle0 = base
    idle1 = shift_upper_breath(idle0, anchor_y=17)

    idle2 = set_pixels(
        idle0,
        [
            (8, 9, SKEL_PAL["E"]),
            (12, 9, SKEL_PAL["E"]),
            (3, 16, SKEL_PAL["P"]),
            (16, 15, SKEL_PAL["p"]),
        ],
    )

    idle3 = set_pixels(
        idle0,
        [
            (8, 9, SKEL_PAL["k"]),
            (12, 9, SKEL_PAL["k"]),
        ],
    )

    run0 = shift_img(idle2, 0, -1)
    run0 = set_pixels(
        run0,
        [
            (6, 16, SKEL_PAL["#"]), (7, 16, SKEL_PAL["b"]), (8, 16, SKEL_PAL["l"]),
            (6, 17, SKEL_PAL["#"]), (7, 17, SKEL_PAL["#"]), (8, 17, SKEL_PAL["#"]),
            (9, 17, None),
        ],
    )

    run1 = shift_upper_breath(idle0, anchor_y=17)

    run2 = shift_img(idle0, 0, -1)
    run2 = set_pixels(
        run2,
        [
            (11, 16, SKEL_PAL["l"]), (12, 16, SKEL_PAL["L"]), (13, 16, SKEL_PAL["#"]),
            (10, 17, None),
            (11, 17, SKEL_PAL["#"]), (12, 17, SKEL_PAL["#"]), (13, 17, SKEL_PAL["#"]),
        ],
    )

    run3 = idle0.copy()

    dash0 = shift_upper_breath(
        add_rim_highlight(shift_img(idle2, 1, 0), SKEL_PAL["C"], SKEL_PAL["p"]),
        anchor_y=17,
    )
    dash1 = add_rim_highlight(shift_img(idle0, 0, -1), SKEL_PAL["e"], SKEL_PAL["P"])
    charge0 = shift_upper_breath(
        add_rim_highlight(idle0, SKEL_PAL["C"], SKEL_PAL["p"]),
        anchor_y=17,
    )
    charge1 = add_rim_highlight(shift_img(idle2, 0, -1), SKEL_PAL["E"], SKEL_PAL["l"])

    return {
        "idle_0": idle0,
        "idle_1": idle1,
        "idle_2": idle2,
        "idle_3": idle3,
        "run_0": run0,
        "run_1": run1,
        "run_2": run2,
        "run_3": run3,
        "dash_0": dash0,
        "dash_1": dash1,
        "charge_0": charge0,
        "charge_1": charge1,
    }


# ---------------------------------------------------------------------------
# 5. Spectral Wraith (costume_phantom) — 8 colors
# ---------------------------------------------------------------------------

PHANTOM_PAL: dict[str, Color] = {
    "#": OUTLINE,
    "k": DEEP_VOID,
    "C": CREAM_SPEC,
    # Desaturated seafoam-slate & twilight-indigo spectral ramp (NO neon cyan)
    "m": _rgba("#d4e3dc"),  # pale seafoam mist highlight
    "f": _rgba("#8eb0ad"),  # desaturated seafoam-slate
    "t": _rgba("#557382"),  # twilight teal-slate
    "d": _rgba("#36435e"),  # twilight indigo shadow
    # Hollow luminous eyes
    "g": _rgba("#b7e0cc"),
}


def _build_phantom_frames() -> dict[str, Image.Image]:
    # Draped spectral cloak silhouette (broader curved tails, NO stiff side flippers or spider spikes!),
    # desaturated seafoam-slate & twilight-indigo, hollow luminous eyes at x=8,12 y=8..9,
    # asymmetric undulating wisps across idle_0..3 & run_0..3!
    wisp_a = paint_grid20(
        [
            "....................",
            "....................",
            "....................",
            "......########......",
            ".....#dmmffmmd#.....",
            "....##dffffffd##....",
            "....#df######fd#....",
            "....#dfkkkkkkfd#....",
            "....#dtkgkkkgtd#....",
            "....#dtkmkkkmtd#....",
            "....##tfffffft##....",
            "...##tffffffftd#....",
            "..#mmffffftttdd##...",
            "..#mfffffftttddd#...",
            "..##ffftttddttd##...",
            "...#ftd#fttd#td#....",
            "...##d##ftd###d#....",
            "....#...#d#...#.....",
            ".........#..........",
            "....................",
        ],
        PHANTOM_PAL,
    )
    # Clean hood right edge & exact eyes at x=8, x=12, y=8..9
    wisp_a = set_pixels(
        wisp_a,
        [
            (13, 8, PHANTOM_PAL["t"]), (14, 8, PHANTOM_PAL["d"]), (15, 8, PHANTOM_PAL["#"]),
            (13, 9, PHANTOM_PAL["t"]), (14, 9, PHANTOM_PAL["d"]), (15, 9, PHANTOM_PAL["#"]),
            (7, 8, PHANTOM_PAL["k"]), (8, 8, PHANTOM_PAL["g"]), (9, 8, PHANTOM_PAL["k"]),
            (10, 8, PHANTOM_PAL["k"]), (11, 8, PHANTOM_PAL["k"]), (12, 8, PHANTOM_PAL["g"]),
            (7, 9, PHANTOM_PAL["k"]), (8, 9, PHANTOM_PAL["m"]), (9, 9, PHANTOM_PAL["k"]),
            (10, 9, PHANTOM_PAL["k"]), (11, 9, PHANTOM_PAL["k"]), (12, 9, PHANTOM_PAL["m"]),
            # Asymmetric curling right cloak tail
            (16, 13, PHANTOM_PAL["d"]), (17, 13, PHANTOM_PAL["#"]),
            (16, 14, PHANTOM_PAL["#"]),
        ],
    )

    # wisp_b: tendrils ripple smoothly leftward & right wisp curls upward
    wisp_b = set_pixels(
        wisp_a,
        [
            (8, 8, PHANTOM_PAL["m"]), (12, 8, PHANTOM_PAL["m"]),
            (8, 9, PHANTOM_PAL["C"]), (12, 9, PHANTOM_PAL["C"]),
            # Undulate bottom hem
            (3, 15, PHANTOM_PAL["t"]), (4, 15, PHANTOM_PAL["d"]),
            (3, 16, PHANTOM_PAL["#"]), (4, 16, PHANTOM_PAL["d"]), (5, 16, PHANTOM_PAL["#"]),
            (4, 17, PHANTOM_PAL["#"]),
            (8, 16, PHANTOM_PAL["t"]), (9, 16, PHANTOM_PAL["d"]), (10, 16, PHANTOM_PAL["#"]),
            (8, 17, PHANTOM_PAL["#"]), (9, 17, PHANTOM_PAL["#"]), (10, 17, None),
            (9, 18, None),
            (14, 16, PHANTOM_PAL["#"]), (15, 16, PHANTOM_PAL["t"]), (16, 16, PHANTOM_PAL["#"]),
            (15, 17, PHANTOM_PAL["#"]),
            # Right wisp lift
            (16, 12, PHANTOM_PAL["t"]), (17, 12, PHANTOM_PAL["#"]),
            (17, 13, PHANTOM_PAL["#"]),
        ],
    )

    # wisp_c: soft blink / dim pulse + center-right tail drift
    wisp_c = set_pixels(
        wisp_a,
        [
            (8, 8, PHANTOM_PAL["d"]), (12, 8, PHANTOM_PAL["d"]),
            (8, 9, PHANTOM_PAL["k"]), (12, 9, PHANTOM_PAL["k"]),
            (3, 16, None), (4, 16, PHANTOM_PAL["#"]),
            (10, 16, PHANTOM_PAL["d"]), (11, 16, PHANTOM_PAL["#"]),
            (10, 17, PHANTOM_PAL["d"]), (11, 17, PHANTOM_PAL["#"]),
            (10, 18, PHANTOM_PAL["#"]), (9, 18, None),
        ],
    )

    # wisp_d: mid-glide sweep
    wisp_d = set_pixels(
        wisp_b,
        [
            (8, 9, PHANTOM_PAL["g"]), (12, 9, PHANTOM_PAL["g"]),
            (2, 14, PHANTOM_PAL["#"]), (3, 14, PHANTOM_PAL["t"]),
            (15, 15, PHANTOM_PAL["d"]), (16, 15, PHANTOM_PAL["t"]), (17, 15, PHANTOM_PAL["#"]),
        ],
    )

    # dash_0 / dash_1: wispy fade on trailing left edge (dissipating pixel clusters)
    dash0 = add_rim_highlight(shift_img(wisp_b, 1, 0), PHANTOM_PAL["m"], PHANTOM_PAL["d"])
    dash0 = set_pixels(
        dash0,
        [
            (1, 10, PHANTOM_PAL["d"]),
            (2, 12, PHANTOM_PAL["t"]),
            (1, 13, PHANTOM_PAL["d"]),
            (2, 15, PHANTOM_PAL["t"]),
            (1, 16, PHANTOM_PAL["d"]),
            (4, 14, PHANTOM_PAL["d"]),
            (5, 15, PHANTOM_PAL["d"]),
        ],
    )
    dash1 = add_rim_highlight(shift_img(wisp_d, 0, -1), PHANTOM_PAL["g"], PHANTOM_PAL["t"])
    dash1 = set_pixels(
        dash1,
        [
            (1, 11, PHANTOM_PAL["t"]),
            (2, 14, PHANTOM_PAL["d"]),
            (1, 15, PHANTOM_PAL["d"]),
        ],
    )

    # Keep luminous eyes active during charge_0 & charge_1!
    charge0 = add_rim_highlight(shift_img(wisp_a, 0, 1), PHANTOM_PAL["g"], PHANTOM_PAL["t"])
    charge1 = add_rim_highlight(shift_img(wisp_b, 0, -1), PHANTOM_PAL["m"], PHANTOM_PAL["g"])

    return {
        "idle_0": wisp_a,
        "idle_1": shift_img(wisp_b, 0, 1),
        "idle_2": wisp_b,
        "idle_3": wisp_c,
        "run_0": shift_img(wisp_b, 0, -1),
        "run_1": shift_img(wisp_a, 0, 1),
        "run_2": shift_img(wisp_d, 0, -1),
        "run_3": wisp_a.copy(),
        "dash_0": dash0,
        "dash_1": dash1,
        "charge_0": charge0,
        "charge_1": charge1,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def build_default_hero() -> dict[str, Image.Image]:
    """Return all 12 20x20 RGBA frames for dungeon_atlas.png (hero_*)."""
    adv = _build_adventurer_frames()
    return {f"hero_{k}": v for k, v in adv.items()}


def build_part_b(atlas=None, meta=None, ski=None) -> dict[str, Image.Image]:
    """
    Return 20x20 RGBA frames for Part B costumes + default_idle_0..3.
    Accepts optional (atlas, meta, ski) for drop-in parity with build_costumes().
    """
    del atlas, meta, ski
    frames: dict[str, Image.Image] = {}

    adv = _build_adventurer_frames()
    for i in range(4):
        frames[f"default_idle_{i}"] = adv[f"idle_{i}"]

    builders = {
        "costume_yeti": _build_yeti_frames,
        "costume_gold": _build_gold_frames,
        "costume_skeleton": _build_skeleton_frames,
        "costume_phantom": _build_phantom_frames,
    }
    for prefix, fn in builders.items():
        for suffix, img in fn().items():
            frames[f"{prefix}_{suffix}"] = img

    return frames


def render_preview(out_path: Path = SCRATCH_PREVIEW, scale: int = 6) -> Image.Image:
    """Render 6x nearest-neighbor preview sheet: [idle_0, idle_2, run_0, run_2, dash_0, charge_0]."""
    part_b = build_part_b()
    hero = build_default_hero()

    cols_suffixes = ["idle_0", "idle_2", "run_0", "run_2", "dash_0", "charge_0"]
    rows_prefixes = [
        ("costume_yeti", part_b),
        ("costume_gold", part_b),
        ("costume_skeleton", part_b),
        ("costume_phantom", part_b),
        ("hero", hero),
    ]

    cell = 20
    pad = 2
    sheet_w = len(cols_suffixes) * (cell + pad) + pad
    sheet_h = len(rows_prefixes) * (cell + pad) + pad
    canvas = Image.new("RGBA", (sheet_w, sheet_h), (28, 22, 34, 255))

    for r_idx, (prefix, src) in enumerate(rows_prefixes):
        for c_idx, suffix in enumerate(cols_suffixes):
            im = src[f"{prefix}_{suffix}"]
            x = pad + c_idx * (cell + pad)
            y = pad + r_idx * (cell + pad)
            canvas.alpha_composite(im, (x, y))

    scaled = canvas.resize((sheet_w * scale, sheet_h * scale), Image.Resampling.NEAREST)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scaled.save(out_path)
    return scaled


if __name__ == "__main__":
    p = render_preview()
    part_b = build_part_b()
    hero = build_default_hero()
    print(f"build_part_b(): {len(part_b)} frames")
    print(f"build_default_hero(): {len(hero)} frames")
    print(f"Preview written to {SCRATCH_PREVIEW} {p.size}")
