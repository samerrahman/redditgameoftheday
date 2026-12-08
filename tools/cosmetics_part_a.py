#!/usr/bin/env python3
"""
Handcrafted 20x20 pixel-art outfits (Part A) for Dungeonle:
  1. costume_crimson (Crimson Berserker)
  2. costume_forest  (Forest Ranger)
  3. costume_viking  (Frost Viking)
  4. costume_royal   (Royal Archmage)
  5. costume_shadow  (Shadow Shinobi)

Exports:
  build_part_a(atlas=None, meta=None) -> dict[str, Image.Image]

All frames are crisp 20x20 RGBA (binary alpha, #1c1221 obsidian-plum outlines,
top-left 45-degree lighting with hue-shifted ramps, y=17 ground baseline,
eyes centered around x=8/12, y=9 for hat/visor alignment).
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image

# Unified Obsidian Torchlight outline & eye ink
OUTLINE = (28, 18, 33, 255)      # #1c1221
EYE_DARK = (26, 20, 44, 255)     # #1a142c

# Shared hue-shifted skin ramp (warm parchment highlight -> cool plum-terracotta shade)
SKIN_LIGHT = (246, 210, 162, 255)  # #f6d2a2
SKIN_MID = (222, 156, 102, 255)    # #de9c66
SKIN_SHADE = (166, 99, 83, 255)    # #a66353

COMMON_PAL: dict[str, tuple[int, int, int, int]] = {
    ".": (0, 0, 0, 0),
    "#": OUTLINE,
    "k": EYE_DARK,
    "s": SKIN_LIGHT,
    "m": SKIN_MID,
    "d": SKIN_SHADE,
}

# 1. Crimson Berserker (14 colors max: outline/eye + 3 skin + 3 crimson + 3 leather + 2 brass + 1 glint)
CRIMSON_PAL = {
    **COMMON_PAL,
    "^": (92, 29, 46, 255),     # shared selout / cool plum-crimson shadow
    "C": (92, 29, 46, 255),     # #5c1d2e cool plum-crimson shadow
    "R": (143, 43, 51, 255),    # #8f2b33 deep rust
    "r": (184, 64, 60, 255),    # #b8403c muted rust-crimson mid
    "l": (217, 107, 82, 255),   # #d96b52 warm salmon-rust highlight
    "L": (54, 33, 41, 255),     # #362129 dark leather / eyepatch / boot cuff
    "b": (94, 58, 51, 255),     # #5e3a33 leather umber
    "B": (138, 90, 68, 255),    # #8a5a44 lit leather
    "t": (201, 168, 130, 255),  # #c9a882 stitched leather / tan
    "g": (217, 171, 82, 255),   # #d9ab52 brass buckle
    "G": (138, 90, 68, 255),    # reuse warm leather-ochre for brass shadow
    "y": (246, 210, 162, 255),  # reuse warm cream highlight for tiny brass/eye glint
}

# 2. Forest Ranger (14 colors max: outline/eye + 3 skin + 4 moss/pine + 3 beard/quiver + 2 bronze/fletch)
FOREST_PAL = {
    **COMMON_PAL,
    "^": (33, 56, 46, 255),     # shared selout / deep pine shadow
    "P": (33, 56, 46, 255),     # #21382e deep pine shadow / boots
    "f": (54, 89, 63, 255),     # #36593f forest mid-dark
    "M": (88, 125, 78, 255),    # #587d4e sage-moss mid
    "h": (134, 168, 104, 255),  # #86a868 warm lichen highlight
    "U": (71, 42, 40, 255),     # #472a28 dark umber (beard/quiver shadow)
    "b": (115, 71, 56, 255),    # #734738 bark brown (beard/quiver mid)
    "B": (158, 105, 73, 255),   # #9e6949 warm chestnut (beard/quiver light)
    "Z": (115, 71, 56, 255),    # reuse bark umber for bronze leaf shadow
    "z": (199, 141, 70, 255),   # #c78d46 bronze leaf clasp light
    "q": (232, 220, 192, 255),  # #e8dcc0 fletching cream
    "y": (232, 220, 192, 255),  # reuse cream for crisp glint
}

# 3. Frost Viking (14 colors max: outline/eye + 2 skin + 4 slate-iron + 3 wolf-pelt/horn + 2 tunic/beard)
VIKING_PAL = {
    **COMMON_PAL,
    "d": (166, 99, 83, 255),
    "m": (166, 99, 83, 255),    # reuse warm shade for viking cheeks under helm
    "~": (59, 70, 92, 255),     # shared selout / dark slate-iron
    "S": (59, 70, 92, 255),     # #3b465c dark slate-iron
    "I": (97, 112, 138, 255),   # #61708a mid iron
    "c": (147, 163, 189, 255),  # #93a3bd brushed steel
    "w": (203, 215, 230, 255),  # #cbd7e6 frost steel highlight
    "P": (97, 112, 138, 255),   # reuse mid slate for wolf pelt shadow
    "p": (140, 145, 158, 255),  # #8c919e wolf pelt mid-taupe
    "v": (214, 203, 184, 255),  # #d6cbb8 cream ivory horn/pelt
    "V": (243, 230, 200, 255),  # #f3e6c8 warm bone/cream highlight
    "T": (59, 70, 92, 255),     # reuse dark slate for tunic shadow
    "t": (62, 105, 130, 255),   # #3e6982 nordic tunic mid
    "b": (143, 79, 50, 255),    # #8f4f32 russet beard / belt leather
    "B": (189, 114, 69, 255),   # #bd7245 beard highlight
}

# 4. Royal Archmage (14 colors max: outline/eye + 3 skin + 3 plum + 3 antique-gold + 2 scroll/glow)
ROYAL_PAL = {
    **COMMON_PAL,
    "^": (54, 31, 66, 255),     # shared selout / deep plum shadow
    "N": (54, 31, 66, 255),     # #361f42 deep plum shadow
    "V": (89, 51, 102, 255),    # #593366 muted royal violet
    "v": (125, 77, 135, 255),   # #7d4d87 dusty plum mid
    "i": (163, 114, 168, 255),  # #a372a8 lit orchid-plum
    "o": (122, 68, 36, 255),    # #7a4424 russet gold shadow
    "G": (181, 121, 51, 255),   # #b57933 antique ochre
    "g": (223, 176, 92, 255),   # #dfb05c warm antique gold highlight
    "p": (243, 230, 200, 255),  # #f3e6c8 parchment scroll / cream
    "P": SKIN_MID,              # reuse warm ochre-tan for parchment shade (14-color budget)
    "e": (223, 176, 92, 255),   # reuse warm gold for amber eye base
    "y": (243, 230, 200, 255),  # reuse warm parchment cream for bright eye/brooch spark
    "q": (153, 214, 214, 255),  # #99d6d6 subtle arcane brooch gem
}

# 5. Shadow Shinobi (14 colors max: outline/eye + 4 slate-indigo + 3 crimson + 2 forearm wrap + 2 cyan glint)
SHADOW_PAL = {
    **COMMON_PAL,
    "~": (32, 34, 59, 255),     # shared selout / abyssal indigo shadow
    "D": (32, 34, 59, 255),     # #20223b abyssal indigo shadow
    "I": (49, 55, 92, 255),     # #31375c deep slate-indigo
    "i": (75, 86, 130, 255),    # #4b5682 mid slate-blue
    "h": (110, 125, 168, 255),  # #6e7da8 lit steel-indigo edge
    "C": (94, 28, 43, 255),     # #5e1c2b dark crimson scarf shadow
    "r": (153, 46, 59, 255),    # #992e3b muted crimson scarf
    "R": (196, 77, 79, 255),    # #c44d4f lit dusty crimson scarf
    "w": (140, 137, 153, 255),  # #8c8999 forearm wrap shade
    "W": (189, 184, 196, 255),  # #bdb8c4 forearm wrap highlight
    "z": (110, 212, 224, 255),  # #6ed4e0 sharp cyan eye glint
    "q": (217, 251, 255, 255),  # #d9fbff peak eye glint
}


def paint_grid(
    w: int,
    h: int,
    rows: list[str],
    pal: dict[str, tuple[int, int, int, int]],
) -> Image.Image:
    assert len(rows) == h, f"Expected {h} rows, got {len(rows)}"
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        assert len(row) == w, f"Row {y} len {len(row)} != {w}: {row!r}"
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = pal[ch]
    return img


def set_px(
    img: Image.Image,
    points: list[tuple[int, int, tuple[int, int, int, int] | None]],
) -> Image.Image:
    out = img.copy()
    px = out.load()
    for x, y, col in points:
        if 0 <= x < out.width and 0 <= y < out.height:
            px[x, y] = (0, 0, 0, 0) if col is None else col
    return out


def shift_img(img: Image.Image, dx: int, dy: int) -> Image.Image:
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(img, (dx, dy))
    return out


def shift_upper_breath(cell20: Image.Image) -> Image.Image:
    """Shift upper body (y <= 14) down 1px while keeping boots anchored at y=16..17."""
    out = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    src = cell20.load()
    dst = out.load()
    for y in range(15, 19):
        for x in range(20):
            dst[x, y] = src[x, y]
    for y in range(14, 0, -1):
        for x in range(20):
            c = src[x, y]
            if c[3] >= 128 and (y + 1 <= 15 or dst[x, y + 1][3] < 128):
                dst[x, y + 1] = c
    return out


def make_step_walk_20(base20: Image.Image, side: str) -> Image.Image:
    """Keep upper body steady (dy=0) while scissoring legs wide horizontally and lifting active foot."""
    src = base20.load()
    out = base20.copy()
    px = out.load()

    # Clear lower legs/boots (y=16..18) while leaving upper body & head (y=0..15) completely steady
    for y in range(16, 19):
        for x in range(20):
            px[x, y] = (0, 0, 0, 0)

    # Wide horizontal scissor: left boot steps -2px left, right boot steps +2px right
    left_lift = -1 if side == "left" else 0
    right_lift = -1 if side == "right" else 0

    for y in (16, 17):
        for x in range(3, 10):
            c = src[x, y]
            if c[3] >= 128 and 0 <= x - 2 < 20:
                px[x - 2, y + left_lift] = c
        for x in range(10, 17):
            c = src[x, y]
            if c[3] >= 128 and 0 <= x + 2 < 20:
                px[x + 2, y + right_lift] = c

    # Ground the planted sole on row 18 so stride depth reads even with a flat head
    if side == "left":
        for x in range(12, 18):
            if src[x - 2, 17][3] >= 128:
                px[x, 18] = OUTLINE
    else:
        for x in range(2, 8):
            if src[x + 2, 17][3] >= 128:
                px[x, 18] = OUTLINE
    return out


def make_pass_walk_20(base20: Image.Image) -> Image.Image:
    """Passing contact frame (dy=0): keep head steady and pull both legs neatly together at center."""
    src = base20.load()
    out = base20.copy()
    px = out.load()
    for y in range(16, 19):
        for x in range(20):
            px[x, y] = (0, 0, 0, 0)
    for y in (16, 17):
        for x in range(4, 10):
            c = src[x, y]
            if c[3] >= 128 and x + 1 <= 9:
                px[x + 1, y] = c
        for x in range(10, 16):
            c = src[x, y]
            if c[3] >= 128 and x - 1 >= 10:
                px[x - 1, y] = c
    return out


def apply_rim_highlight(
    cell20: Image.Image,
    rim_col: tuple[int, int, int, int],
    *,
    bottom_keep_y: int = 17,
) -> Image.Image:
    """Apply subtle energy rim highlight on outer silhouette outline pixels above boot soles."""
    out = cell20.copy()
    px = out.load()
    w, h = out.size
    hits: list[tuple[int, int]] = []
    for y in range(h):
        if y >= bottom_keep_y:
            continue
        for x in range(w):
            c = px[x, y]
            if c[3] >= 128 and c[:3] == OUTLINE[:3]:
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] < 128:
                        hits.append((x, y))
                        break
    for x, y in hits:
        px[x, y] = rim_col
    return out


def build_crimson() -> dict[str, Image.Image]:
    """1. Crimson Berserker: rust-crimson bandana + trailing knot tail, clean two-eye face, diagonal leather bandolier + brass buckle, cuffed boots."""
    # Base idle_0 (head crown y=3..5, eyes y=9, boots y=16..17, center-overhead lighting)
    base_rows = [
        "....................",  # 0
        "....................",  # 1
        "....................",  # 2
        "......########......",  # 3  crown outline
        ".....#rllllllr#.....",  # 4  rust-crimson bandana lit top-center
        "....#rllrrrrllr#....",  # 5  center-overhead bandana highlight + folded crease
        "....#RrRRRRRRrR##...",  # 6  lower bandana brim + knot forming on right
        "....#ssssssssss#r#..",  # 7  clear forehead + bandana tail
        "....#ssssssssss#R#..",  # 8  clean brow + lower bandana tail
        "....#mssksssksm##...",  # 9  centered symmetric eyes at x=8 and x=12 (no eyepatch)
        "....##dmssssmd##....",  # 10 jawline
        ".....#BBtRRRRR#.....",  # 11 diagonal stitched leather bandolier
        "....##RBbtGRRR##....",  # 12 diagonal bandolier + brass buckle top G
        "...#LLRRbBtgBRLL#...",  # 13 cuffed gauntlets + brass buckle g + stitched strap
        "..#bB#RrllBllt#bb#..",  # 14 arms + chest top-center highlight
        "..#LL#RRRRbbtR#LL#..",  # 15 cuffed boot tops + tunic hem
        "..#####LL##LL#####..",  # 16 dark boot cuffs
        "...####bb##bb####...",  # 17 symmetric leather soles grounded at y=17
        "....................",  # 18
        "....................",  # 19
    ]
    idle0 = paint_grid(20, 20, base_rows, CRIMSON_PAL)

    # Secondary flutter frame (tail whips upward/outward + brass buckle glint)
    idle2 = set_px(
        idle0,
        [
            (15, 5, CRIMSON_PAL["r"]),
            (16, 5, CRIMSON_PAL["#"]),
            (17, 5, CRIMSON_PAL["#"]),
            (15, 6, CRIMSON_PAL["l"]),
            (16, 6, CRIMSON_PAL["r"]),
            (17, 6, CRIMSON_PAL["R"]),
            (18, 6, CRIMSON_PAL["#"]),
            (15, 7, CRIMSON_PAL["R"]),
            (16, 7, CRIMSON_PAL["C"]),
            (17, 7, CRIMSON_PAL["#"]),
            (18, 7, None),
            (15, 8, CRIMSON_PAL["#"]),
            (16, 8, CRIMSON_PAL["#"]),
            (17, 8, None),
            (9, 13, CRIMSON_PAL["y"]),  # buckle glint
        ],
    )

    # Blink frame (both eyes close cleanly to skin mid, knot settles)
    idle3 = set_px(
        idle0,
        [
            (8, 9, CRIMSON_PAL["m"]),
            (12, 9, CRIMSON_PAL["m"]),
            (16, 7, CRIMSON_PAL["C"]),
            (16, 8, CRIMSON_PAL["#"]),
            (17, 8, None),
        ],
    )

    idle1 = shift_upper_breath(idle0)

    # Run cycle: left scissor stride, passing center, right scissor stride, passing center (steady head)
    run0 = make_step_walk_20(idle2, "left")
    run1 = make_pass_walk_20(idle0)
    run2 = make_step_walk_20(
        set_px(
            idle0,
            [
                (16, 7, CRIMSON_PAL["#"]),
                (17, 7, None),
                (16, 8, CRIMSON_PAL["R"]),
                (17, 8, CRIMSON_PAL["C"]),
                (18, 8, CRIMSON_PAL["#"]),
                (16, 9, CRIMSON_PAL["#"]),
                (17, 9, CRIMSON_PAL["#"]),
            ],
        ),
        "right",
    )
    run3 = make_pass_walk_20(set_px(idle0, [(9, 13, CRIMSON_PAL["y"])]))
    run3 = set_px(idle0, [(9, 13, CRIMSON_PAL["y"])])

    # Dash: lean forward (+1x), bandana tail sweeps briskly within x<=18
    dash0_base = shift_upper_breath(shift_img(idle0, 1, 0))
    dash0_base = set_px(
        dash0_base,
        [
            (17, 7, CRIMSON_PAL["R"]),
            (18, 7, CRIMSON_PAL["#"]),
            (17, 8, CRIMSON_PAL["#"]),
            (10, 14, CRIMSON_PAL["y"]),
        ],
    )
    dash0 = apply_rim_highlight(dash0_base, CRIMSON_PAL["l"], bottom_keep_y=17)
    dash1 = apply_rim_highlight(shift_img(idle0, 0, -1), CRIMSON_PAL["l"], bottom_keep_y=16)

    # Charge: braced compression + glowing brass/eye focus
    charge0 = apply_rim_highlight(shift_upper_breath(idle0), CRIMSON_PAL["g"], bottom_keep_y=17)
    charge1 = apply_rim_highlight(
        shift_img(set_px(idle2, [(8, 9, CRIMSON_PAL["y"]), (10, 12, CRIMSON_PAL["y"])]), 0, -1),
        CRIMSON_PAL["l"],
        bottom_keep_y=16,
    )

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


def build_forest() -> dict[str, Image.Image]:
    """2. Forest Ranger: sage-moss hooded cloak, asymmetrical bronze leaf clasp, angled leather quiver + fletched arrows on left, textured brown beard, dark pine boots."""
    base_rows = [
        "....................",  # 0
        "....................",  # 1
        "....................",  # 2
        "......########......",  # 3  sage-moss hood crown (overhead lit)
        ".....#MhhhhhhM#.....",  # 4  lit top-center hood -> balanced sage sides
        "..###MMffffffMM#....",  # 5  arrow tip outline + hood brow ridge
        ".#qq#Mff####ffM#....",  # 6  2 cream fletched arrows peeking over left shoulder
        ".#qB#M#ssssss#M#....",  # 7  angled quiver opening B + centered face inside hood
        ".#Ub#MssssssssM#....",  # 8  leather quiver body Ub
        "..#U#MssksssksM#....",  # 9  centered eyes at x=8,12 y=9
        "..##BmBbbBBbbBM#....",  # 10 textured brown beard (overhead highlight across cheeks)
        "...##hMbbUBbbMh#....",  # 11 full textured beard + sage hood mantle
        "...#fMMhffffzhPP#...",  # 12 bronze leaf clasp + balanced mantle highlight
        "..#MM#MfffffMM#MM#..",  # 13 cloak drape & sleeves
        "..#Mf#fMMMMffM#fM#..",  # 14 cloak hem
        "..#fP#PPffffPP#PP#..",  # 15 cloak lower fold
        "..#####PP##PP#####..",  # 16 dark pine boots
        "...####ff##ff####...",  # 17 dark pine soles grounded at y=17
        "....................",  # 18
        "....................",  # 19
    ]
    idle0 = paint_grid(20, 20, base_rows, FOREST_PAL)

    # Cloak bounce / leaf clasp glint & arrow feather rustle
    idle2 = set_px(
        idle0,
        [
            (2, 6, FOREST_PAL["y"]),   # arrow fletching highlight
            (12, 12, FOREST_PAL["y"]), # bronze leaf clasp glint
            (3, 14, FOREST_PAL["h"]),  # cloak left hem bounce highlight
            (4, 15, FOREST_PAL["M"]),
            (15, 13, FOREST_PAL["M"]), # subtle cloak sway
            (15, 14, FOREST_PAL["f"]),
        ],
    )

    # Blink frame
    idle3 = set_px(
        idle0,
        [
            (8, 9, FOREST_PAL["m"]),
            (12, 9, FOREST_PAL["m"]),
        ],
    )

    idle1 = shift_upper_breath(idle0)

    # Run frames: steady head + horizontal leg scissor stride
    run0 = make_step_walk_20(
        set_px(idle2, [(3, 15, FOREST_PAL["h"]), (15, 15, FOREST_PAL["f"])]),
        "left",
    )
    run1 = make_pass_walk_20(idle0)
    run2 = make_step_walk_20(
        set_px(idle0, [(16, 14, FOREST_PAL["f"]), (12, 12, FOREST_PAL["z"])]),
        "right",
    )
    run3 = make_pass_walk_20(set_px(idle0, [(12, 12, FOREST_PAL["y"])]))

    # Dash & Charge
    dash0 = apply_rim_highlight(
        shift_upper_breath(shift_img(idle2, 1, 0)),
        FOREST_PAL["h"],
        bottom_keep_y=17,
    )
    dash1 = apply_rim_highlight(shift_img(idle0, 0, -1), FOREST_PAL["h"], bottom_keep_y=16)

    charge0 = apply_rim_highlight(shift_upper_breath(idle0), FOREST_PAL["z"], bottom_keep_y=17)
    charge1 = apply_rim_highlight(
        shift_img(set_px(idle2, [(13, 12, FOREST_PAL["y"])]), 0, -1),
        FOREST_PAL["h"],
        bottom_keep_y=16,
    )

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


def build_viking() -> dict[str, Image.Image]:
    """3. Frost Viking: brushed slate-iron horned helm with NOTCHED/CHIPPED right horn & noseguard, asymmetric shaggy cream-to-slate wolf pelt, riveted belt."""
    base_rows = [
        "....................",  # 0
        "....................",  # 1
        "....................",  # 2
        "..##...#######......",  # 3  intact left horn tip; right horn chipped shorter
        ".#Vv#.#Icwwwwc#.#...",  # 4  overhead steel crown highlight w across top center
        ".#vVvSIccIIIIcIvp#..",  # 5  horns socketed into slate-iron helm (S); chipped right horn
        "..###IIccIIIIIIvp#..",  # 6  helm brow band
        "...##ccIIwIIcc###...",  # 7  clean steel brow rim (open face below)
        "....#sssssssss#.....",  # 8  clear open forehead/cheeks
        "....#sskssskss#.....",  # 9  clean centered dark eyes at x=8,12
        "....#mBbbbbbbm#.....",  # 10 tidy russet beard (no white obstruction on face)
        "....#PpbBbbBtt#.....",  # 11 beard over muted slate-taupe collar & tunic
        "..##VVvpBbbttII#....",  # 12 wolf-pelt mantle draped cleanly on left shoulder only
        ".#VVvvP#tttttttt#...",  # 13 shaggy left shoulder tuft + nordic tunic right
        ".#vvP#bwbSSwSSwb#...",  # 14 riveted leather/iron belt (3 crisp steel rivets w!)
        "..#P#SS#ttTTtt#II#..",  # 15 pelt tip + armored greaves
        "..#####SS##SS#####..",  # 16 iron-plated boots
        "...####SS##SS####...",  # 17 slate soles grounded at y=17
        "....................",  # 18
        "....................",  # 19
    ]
    idle0 = paint_grid(20, 20, base_rows, VIKING_PAL)

    # Glint & pelt fluff bounce
    idle2 = set_px(
        idle0,
        [
            (2, 4, VIKING_PAL["V"]),   # left horn shine
            (9, 7, VIKING_PAL["w"]),   # brow rim specular
            (2, 13, VIKING_PAL["V"]),  # wolf pelt fluff highlight
            (10, 14, VIKING_PAL["V"]), # center belt rivet gleam
        ],
    )

    # Blink frame
    idle3 = set_px(
        idle0,
        [
            (8, 9, VIKING_PAL["m"]),
            (12, 9, VIKING_PAL["m"]),
        ],
    )

    idle1 = shift_upper_breath(idle0)

    # Run frames: steady head + horizontal leg scissor stride
    run0 = make_step_walk_20(idle2, "left")
    run1 = make_pass_walk_20(idle0)
    run2 = make_step_walk_20(
        set_px(idle0, [(1, 13, None), (2, 13, VIKING_PAL["#"]), (3, 14, VIKING_PAL["P"])]),
        "right",
    )
    run3 = make_pass_walk_20(set_px(idle0, [(10, 14, VIKING_PAL["V"])]))

    # Dash & Charge (use brushed steel c for rim so horns & helm stay crisp!)
    dash0 = apply_rim_highlight(
        shift_upper_breath(shift_img(idle2, 1, 0)),
        VIKING_PAL["c"],
        bottom_keep_y=17,
    )
    dash1 = apply_rim_highlight(shift_img(idle0, 0, -1), VIKING_PAL["c"], bottom_keep_y=16)

    charge0 = apply_rim_highlight(shift_upper_breath(idle0), VIKING_PAL["c"], bottom_keep_y=17)
    charge1 = apply_rim_highlight(
        shift_img(set_px(idle2, [(7, 5, VIKING_PAL["w"]), (10, 14, VIKING_PAL["V"])]), 0, -1),
        VIKING_PAL["c"],
        bottom_keep_y=16,
    )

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


def build_royal() -> dict[str, Image.Image]:
    """4. Royal Archmage: centered eyes (x=8,12), center-overhead antique-gold hair highlight, muted plum-violet mantle with filigree, brooch, tucked scroll."""
    base_rows = [
        "....................",  # 0
        "....................",  # 1
        "....................",  # 2
        ".....###########....",  # 3  symmetric crown outline centered at x=10
        "....#GgggggggggG#...",  # 4  center-overhead antique-gold crown highlight
        "....#GgGgggggGgG#...",  # 5  balanced side locks
        "....#GsssssssssG#...",  # 6  symmetric cheeks inside hair
        "....#GsssssssssG#...",  # 7  clear forehead
        "....#GsskssskssG#...",  # 8  centered eyes at x=8 and x=12 (2px skin + 1px hair on both sides)
        "....#GsskssskssG#...",  # 9  centered eyes at x=8 and x=12 (lower pixel)
        ".....##dmdddmd##....",  # 10 jawline shadow centered at x=10
        "....#iiGVVVVGii#....",  # 11 overhead-lit plum-violet shoulders + filigree
        "...#iivgVVqgVvii#...",  # 12 tilted gold brooch g/q
        "..#ivv#vVVVVV#pP##..",  # 13 tucked parchment spell scroll (p/P) on hip
        "..#vvV#gGoVVV#pPo#..",  # 14 gold filigree trim + scroll tied with russet ribbon o
        "...#VV#VVVVNN#PP#...",  # 15 mantle tails + scroll base
        "...###gG#NN#Gg###...",  # 16 antique-gold trimmed robe hem & boots
        "....##oo####oo##....",  # 17 russet soles grounded at y=17
        "....................",  # 18
        "....................",  # 19
    ]
    idle0 = paint_grid(20, 20, base_rows, ROYAL_PAL)

    # Warm eye glow + brooch shimmer + filigree sparkle
    idle2 = set_px(
        idle0,
        [
            (7, 9, ROYAL_PAL["e"]),    # symmetric warm eye glint flanks
            (13, 9, ROYAL_PAL["e"]),
            (10, 12, ROYAL_PAL["y"]),  # brooch spark
            (11, 12, ROYAL_PAL["q"]),
            (7, 14, ROYAL_PAL["g"]),   # filigree glint
            (14, 13, ROYAL_PAL["y"]),  # scroll parchment sheen
        ],
    )

    # Blink frame (softly closes centered eyes to skin mid)
    idle3 = set_px(
        idle0,
        [
            (8, 8, ROYAL_PAL["m"]),
            (8, 9, ROYAL_PAL["m"]),
            (12, 8, ROYAL_PAL["m"]),
            (12, 9, ROYAL_PAL["m"]),
        ],
    )

    idle1 = shift_upper_breath(idle0)

    # Run frames: steady head + horizontal leg scissor stride
    run0 = make_step_walk_20(idle2, "left")
    run1 = make_pass_walk_20(idle0)
    run2 = make_step_walk_20(
        set_px(idle0, [(7, 9, ROYAL_PAL["e"]), (13, 9, ROYAL_PAL["e"]), (14, 14, ROYAL_PAL["p"])]),
        "right",
    )
    run3 = make_pass_walk_20(set_px(idle0, [(10, 12, ROYAL_PAL["y"])]))

    # Dash & Charge
    dash0 = apply_rim_highlight(
        shift_upper_breath(shift_img(idle2, 1, 0)),
        ROYAL_PAL["g"],
        bottom_keep_y=17,
    )
    dash1 = apply_rim_highlight(shift_img(idle0, 0, -1), ROYAL_PAL["i"], bottom_keep_y=16)

    charge0 = apply_rim_highlight(
        shift_upper_breath(set_px(idle0, [(7, 9, ROYAL_PAL["y"]), (13, 9, ROYAL_PAL["y"])])),
        ROYAL_PAL["g"],
        bottom_keep_y=17,
    )
    charge1 = apply_rim_highlight(
        shift_img(idle2, 0, -1),
        ROYAL_PAL["y"],
        bottom_keep_y=16,
    )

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


def build_shadow() -> dict[str, Image.Image]:
    """5. Shadow Shinobi: deep slate-indigo hooded cowl with asymmetric face wrap, flowing muted crimson scarf trailing right, sharp eye glints, forearm wrap."""
    base_rows = [
        "....................",  # 0
        "....................",  # 1
        "....................",  # 2
        "......########......",  # 3  deep slate-indigo hooded cowl
        ".....#IhhhhhhI#.....",  # 4  center-overhead lit cowl crown -> balanced slate flanks
        "....#IiIIIIIIIi#....",  # 5  symmetric cowl folds
        "....#II######II#....",  # 6  cowl brow opening
        "....#I#DDDDDD#I#....",  # 7  deep shadowed eye recess
        "....#I#DzDDDz#I#....",  # 8  sharp cyan eye glints centered at x=8,12
        "....#I#DkiiID#I#....",  # 9  asymmetric face wrap higher on right cheek (x=10..12)
        "....##iIiIiii##.....",  # 10 lower wrap diagonal fold
        ".....#RrrrCCr###....",  # 11 muted crimson scarf neck + start of right tail
        "....#RrIIIIIrRrR#...",  # 12 scarf knot & flowing tail trailing right!
        "...#Ww#IIiII#rCr#...",  # 13 forearm wrap (W/w) on left arm! scarf tail billows
        "..#WwI#IIiII#D##....",  # 14 wrapped left forearm vs bare dark right sleeve
        "..#DD#IDDDDDD#DD#...",  # 15 shinobi tunic & shin guards
        "..#####DD##DD#####..",  # 16 dark tabi boots
        "...####II##II####...",  # 17 slate soles grounded at y=17
        "....................",  # 18
        "....................",  # 19
    ]
    idle0 = paint_grid(20, 20, base_rows, SHADOW_PAL)

    # Flowing scarf billows further right + razor-sharp peak eye glints
    idle2 = set_px(
        idle0,
        [
            (8, 8, SHADOW_PAL["q"]),   # sharp eye glint peak
            (12, 8, SHADOW_PAL["q"]),
            (15, 11, SHADOW_PAL["R"]), # scarf wave lift
            (16, 11, SHADOW_PAL["r"]),
            (17, 11, SHADOW_PAL["#"]),
            (16, 12, SHADOW_PAL["R"]),
            (17, 12, SHADOW_PAL["r"]),
            (18, 12, SHADOW_PAL["#"]),
            (16, 13, SHADOW_PAL["C"]),
            (17, 13, SHADOW_PAL["#"]),
        ],
    )

    # Blink frame (slits close over dark mask cavity)
    idle3 = set_px(
        idle0,
        [
            (7, 8, SHADOW_PAL["D"]),
            (8, 8, SHADOW_PAL["D"]),
            (11, 8, SHADOW_PAL["D"]),
            (12, 8, SHADOW_PAL["D"]),
            (8, 9, SHADOW_PAL["D"]),
            (12, 9, SHADOW_PAL["D"]),
        ],
    )

    idle1 = shift_upper_breath(idle0)

    # Run frames: crimson scarf whips horizontally while legs scissor with steady head
    run0 = make_step_walk_20(idle2, "left")
    run1 = make_pass_walk_20(idle0)
    run2 = make_step_walk_20(
        set_px(
            idle0,
            [
                (16, 12, SHADOW_PAL["#"]),
                (15, 13, SHADOW_PAL["r"]),
                (16, 13, SHADOW_PAL["C"]),
                (17, 13, SHADOW_PAL["#"]),
                (15, 14, SHADOW_PAL["#"]),
                (16, 14, SHADOW_PAL["#"]),
            ],
        ),
        "right",
    )
    run3 = make_pass_walk_20(set_px(idle0, [(8, 8, SHADOW_PAL["q"]), (12, 8, SHADOW_PAL["q"])]))

    # Dash & Charge (use cool steel-indigo h on dash/charge0 so silhouette stays sleek!)
    dash0_base = shift_upper_breath(shift_img(idle0, 1, 0))
    dash0_base = set_px(
        dash0_base,
        [
            (9, 9, SHADOW_PAL["q"]),
            (13, 9, SHADOW_PAL["q"]),
            (17, 13, SHADOW_PAL["R"]),
            (18, 13, SHADOW_PAL["#"]),
        ],
    )
    dash0 = apply_rim_highlight(dash0_base, SHADOW_PAL["h"], bottom_keep_y=17)
    dash0 = set_px(dash0, [(18, 13, SHADOW_PAL["#"]), (18, 14, SHADOW_PAL["#"])])
    dash1 = apply_rim_highlight(shift_img(idle0, 0, -1), SHADOW_PAL["h"], bottom_keep_y=16)

    charge0 = apply_rim_highlight(shift_upper_breath(idle0), SHADOW_PAL["h"], bottom_keep_y=17)
    charge1 = apply_rim_highlight(
        shift_img(idle2, 0, -1),
        SHADOW_PAL["z"],
        bottom_keep_y=16,
    )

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


def build_part_a(atlas=None, meta=None) -> dict[str, Image.Image]:
    """Return all 60 20x20 RGBA frames for the 5 Part-A outfits."""
    del atlas, meta  # unused; outfits are handcrafted self-contained 20x20 assets
    builders = {
        "costume_crimson": build_crimson,
        "costume_forest": build_forest,
        "costume_viking": build_viking,
        "costume_royal": build_royal,
        "costume_shadow": build_shadow,
    }
    frames: dict[str, Image.Image] = {}
    for prefix, fn in builders.items():
        for suffix, img in fn().items():
            frames[f"{prefix}_{suffix}"] = img
    return frames


def validate_frames(frames: dict[str, Image.Image]) -> None:
    expected_suffixes = [
        "idle_0", "idle_1", "idle_2", "idle_3",
        "run_0", "run_1", "run_2", "run_3",
        "dash_0", "dash_1",
        "charge_0", "charge_1",
    ]
    costumes = [
        "costume_crimson",
        "costume_forest",
        "costume_viking",
        "costume_royal",
        "costume_shadow",
    ]
    assert len(frames) == 60, f"Expected 60 frames, got {len(frames)}"
    for cos in costumes:
        cos_colors: set[tuple[int, int, int]] = set()
        for suf in expected_suffixes:
            key = f"{cos}_{suf}"
            assert key in frames, f"Missing {key}"
            im = frames[key]
            assert im.size == (20, 20) and im.mode == "RGBA", f"Bad spec on {key}: {im.size} {im.mode}"
            px = im.load()
            for y in range(20):
                for x in range(20):
                    r, g, b, a = px[x, y]
                    assert a in (0, 255), f"Semi-transparent pixel at {key} ({x},{y}) a={a}"
                    if a == 255:
                        assert 1 <= x <= 18 and 1 <= y <= 18, (
                            f"Clipped/border pixel on {key} at ({x},{y})"
                        )
                        cos_colors.add((r, g, b))
        assert 4 <= len(cos_colors) <= 14, f"{cos} color budget {len(cos_colors)} outside 4..14"
        print(f"{cos}: 12 frames OK, {len(cos_colors)} unique RGB colors")


def render_preview(frames: dict[str, Image.Image], out_path: Path) -> None:
    costumes = [
        "costume_crimson",
        "costume_forest",
        "costume_viking",
        "costume_royal",
        "costume_shadow",
    ]
    cols = ["idle_0", "idle_2", "run_0", "run_2", "dash_0", "charge_0"]
    cell = 24
    sheet = Image.new("RGBA", (len(cols) * cell, len(costumes) * cell), (28, 22, 34, 255))
    for r, cos in enumerate(costumes):
        for c, suf in enumerate(cols):
            # Subtle checkerboard tile backdrop per cell for contrast inspection
            bg_col = (34, 27, 42, 255) if (r + c) % 2 == 0 else (28, 22, 34, 255)
            tile = Image.new("RGBA", (cell, cell), bg_col)
            tile.alpha_composite(frames[f"{cos}_{suf}"], (2, 2))
            sheet.alpha_composite(tile, (c * cell, r * cell))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scaled = sheet.resize((sheet.width * 6, sheet.height * 6), Image.Resampling.NEAREST)
    scaled.save(out_path)
    print(f"Saved 6x preview ({scaled.size}) -> {out_path}")


if __name__ == "__main__":
    all_frames = build_part_a()
    validate_frames(all_frames)
    preview_path = Path(
        "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/outfits_a_preview.png"
    )
    render_preview(all_frames, preview_path)
