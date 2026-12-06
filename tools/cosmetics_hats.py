#!/usr/bin/env python3
"""
Hand-crafted 24x28 animated pixel-art hats & headgear for Dungeonle.

Exports:
  build_hats() -> dict[str, Image.Image]
Generates 40 RGBA frames (4 frames x 10 hats):
  hat_<id>_0 .. hat_<id>_3
"""

from __future__ import annotations

from PIL import Image

OUTLINE = (28, 18, 33, 255)  # #1c1221 deep obsidian-plum

# Desaturated hue-shifted material ramps (warm top-left highlights -> cool bottom-right shadows)
PALETTE: dict[str, tuple[int, int, int, int]] = {
    ".": (0, 0, 0, 0),
    "#": OUTLINE,
    # Antique forged gold / brass (warm cream -> antique gold -> bronze -> cool plum-bronze)
    "Y": (246, 234, 198, 255),  # #f6eac6 warm cream gleam
    "y": (236, 206, 134, 255),  # #ecce86 sunlit gold
    "g": (200, 152, 74, 255),   # #c8984a antique gold midtone
    "G": (132, 86, 68, 255),    # #845644 cool plum-bronze shadow facet
    # Crown gems (muted ruby & emerald with cool shadow)
    "r": (214, 102, 108, 255),  # #d6666c ruby glint
    "R": (146, 52, 74, 255),    # #92344a deep ruby-plum
    "e": (114, 186, 136, 255),  # #72ba88 emerald glint
    "E": (58, 108, 92, 255),    # #3a6c5c cool emerald shadow
    # Warm cream-parchment (bunny ears)
    "w": (244, 236, 224, 255),  # #f4ece0 warm parchment highlight
    "W": (220, 206, 188, 255),  # #dccebc parchment midtone
    "b": (172, 154, 146, 255),  # #ac9a92 cool taupe-plum shadow
    "t": (106, 74, 88, 255),    # #6a4a58 stitch thread plum-brown
    # Muted dusty rose / pink inner ear & cheeks
    "p": (214, 156, 158, 255),  # #d69c9e dusty rose highlight
    "P": (162, 106, 118, 255),  # #a26a76 muted rose shadow
    "k": (208, 124, 128, 255),  # #d07c80 rosy frog cheek dot
    # Brushed warm silver (snoo antenna stem)
    "s": (234, 230, 223, 255),  # #eae6df warm silver glint
    "c": (192, 189, 196, 255),  # #c0bdc4 brushed silver mid
    "C": (126, 125, 142, 255),  # #7e7d8e cool slate-plum shadow
    # Terracotta-orange beacon & ember flame ramp (cream -> amber -> rust -> plum)
    "v": (246, 224, 190, 255),  # #f6e0be warm cream ember core
    "u": (230, 148, 86, 255),   # #e69456 warm amber / terracotta glow
    "U": (190, 88, 62, 255),    # #be583e terracotta / rust
    "f": (112, 52, 74, 255),    # #70344a plum ember shadow
    # Desaturated teal-azure cyber glass & gunmetal rim (neon_trail)
    "q": (216, 238, 238, 255),  # #d8eeee crisp diagonal specular gleam
    "z": (126, 194, 200, 255),  # #7ec2c8 teal-azure glass highlight
    "Z": (76, 144, 160, 255),   # #4c90a0 desaturated teal-azure mid
    "a": (48, 96, 116, 255),    # #306074 deep teal-slate shadow
    "A": (68, 62, 88, 255),     # #443e58 gunmetal-plum brow accent
    # Midnight indigo & plum fabric/fur (wizard_hat & cat_ears)
    "i": (106, 102, 148, 255),  # #6a6694 muted periwinkle-indigo highlight
    "I": (72, 68, 110, 255),    # #48446e midnight-indigo midtone
    "D": (46, 40, 74, 255),     # #2e284a deep plum-indigo shadow
    "h": (122, 108, 152, 255),  # #7a6c98 cat fur highlight
    "H": (84, 72, 112, 255),    # #544870 cat midnight indigo-plum fur
    "S": (54, 44, 76, 255),     # #362c4c cat deep plum fur shadow
    # Warm ochre-leather band (wizard_hat)
    "l": (184, 130, 74, 255),   # #b8824a warm ochre leather
    "L": (124, 78, 54, 255),    # #7c4e36 cool saddle-plum shadow
    # Garnet-oxblood horns (devil_horns)
    "d": (238, 218, 196, 255),  # #eedac4 horn cream tip glint
    "x": (186, 78, 84, 255),    # #ba4e54 muted garnet highlight
    "X": (134, 46, 60, 255),    # #862e3c oxblood midtone
    "N": (82, 28, 44, 255),     # #521c2c deep wine-plum shadow
    # Earthy moss-sage frog hood (frog_hat)
    "m": (184, 200, 138, 255),  # #b8c88a sunlit moss-sage highlight
    "M": (120, 152, 98, 255),   # #789862 earthy moss-sage midtone
    "F": (74, 104, 72, 255),    # #4a6848 cool deep moss shadow
    "o": (242, 234, 220, 255),  # #f2eadc warm off-white eye sclera
}


def _paint_grid(rows: list[str]) -> Image.Image:
    assert len(rows) == 28, f"Expected 28 rows, got {len(rows)}"
    img = Image.new("RGBA", (24, 28), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        assert len(row) == 24, f"Row {y} len {len(row)} != 24: {row}"
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = PALETTE[ch]
    return img


def _stamp_rows(rows_spec: list[tuple[int, str]]) -> Image.Image:
    rows = ["." * 24 for _ in range(28)]
    for y, row in rows_spec:
        rows[y] = row
    return _paint_grid(rows)


def _set_pixels(img: Image.Image, points: list[tuple[int, int, str]]) -> Image.Image:
    out = img.copy()
    px = out.load()
    for x, y, ch in points:
        if 0 <= x < out.width and 0 <= y < out.height:
            px[x, y] = PALETTE[ch]
    return out


def _paint_grid_patch(rows: list[str]) -> Image.Image:
    h = len(rows)
    w = len(rows[0])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = PALETTE[ch]
    return img


def build_hats() -> dict[str, Image.Image]:
    """
    Build all 10 animated 24x28 pixel-art hats/accessories (40 total frames).

    Hero 20x20 maps to (2, 6) inside 24x28:
      - Hero crown top: y=9..10, x=7..16
      - Hero eyes: y=15..16, x=10 & 14
    """
    frames: dict[str, Image.Image] = {}

    # 1. crown_crest: Antique gold filigree crown, cool plum shadow facets, emerald & ruby gems
    crown_base = _stamp_rows(
        [
            (3, "...........##..........."),
            (4, "......#...#Yy#...#......"),
            (5, ".....#y#.#yggG#.#g#....."),
            (6, ".....#yg##yggG##gG#....."),
            (7, ".....#ygEyrRgGEygG#....."),
            (8, ".....#ygggggGGGGGG#....."),
            (9, "......#GGGGGGGGGG#......"),
            (10, ".......##########......."),
        ]
    )
    frames["hat_crown_crest_0"] = crown_base
    frames["hat_crown_crest_1"] = _set_pixels(
        crown_base, [(11, 4, "Y"), (12, 4, "Y"), (11, 5, "Y"), (11, 7, "Y")]
    )
    frames["hat_crown_crest_2"] = _set_pixels(
        crown_base, [(17, 5, "y"), (16, 6, "y"), (15, 7, "e"), (11, 7, "Y"), (6, 5, "Y")]
    )
    frames["hat_crown_crest_3"] = _set_pixels(
        crown_base, [(7, 8, "Y"), (8, 8, "y"), (8, 7, "e"), (12, 7, "r")]
    )

    # 2. angel_halo: Forged antique gold -> cream gleam hovering oval ring with shimmer rotation
    def make_halo(dy: int) -> Image.Image:
        return _stamp_rows(
            [
                (3 + dy, "........########........"),
                (4 + dy, "......##yggggggG##......"),
                (5 + dy, ".....#yg#......#GG#....."),
                (6 + dy, "......##gGGGGGGG##......"),
                (7 + dy, "........########........"),
            ]
        )

    halo_0 = make_halo(0)
    halo_up = make_halo(-1)
    halo_dn = make_halo(1)
    frames["hat_angel_halo_0"] = _set_pixels(
        halo_0, [(8, 4, "Y"), (9, 4, "Y"), (10, 4, "y"), (6, 5, "Y"), (7, 5, "y")]
    )
    frames["hat_angel_halo_1"] = _set_pixels(
        halo_up, [(11, 3, "Y"), (12, 3, "Y"), (13, 3, "y"), (14, 3, "y"), (9, 3, "y")]
    )
    frames["hat_angel_halo_2"] = _set_pixels(
        halo_0, [(14, 4, "y"), (15, 4, "Y"), (17, 5, "Y"), (16, 5, "y"), (8, 4, "y")]
    )
    frames["hat_angel_halo_3"] = _set_pixels(
        halo_dn, [(9, 7, "y"), (10, 7, "Y"), (11, 7, "Y"), (8, 7, "y"), (7, 6, "y")]
    )

    # 3. bunny_ears: Warm cream-parchment ears, muted rose inner felt, asymmetrical flopped right tip + stitch
    bunny_0 = _stamp_rows(
        [
            (1, ".......###.............."),
            (2, "......#wWb#....####....."),
            (3, "......#wpb#...#wWWb#...."),
            (4, "......#wpb#..#wPWwtb#..."),
            (5, "......#wpb#..#wP#####..."),
            (6, "......#wPb#..#wpb#......"),
            (7, "......#wPb#..#wPb#......"),
            (8, "......#Wbb#..#Wbb#......"),
            (9, "......#WWb#..#WWb#......"),
            (10, ".......###....###......."),
        ]
    )
    bunny_1 = _stamp_rows(
        [
            (1, ".......###.....####....."),
            (2, "......#wWb#...#wWWb#...."),
            (3, "......#wpb#..#wPWwtb#..."),
            (4, "......#wpb#..#wP#####..."),
            (5, "......#wpb#..#wpb#......"),
            (6, "......#wPb#..#wPb#......"),
            (7, "......#wPb#..#wPb#......"),
            (8, "......#Wbb#..#Wbb#......"),
            (9, "......#WWb#..#WWb#......"),
            (10, ".......###....###......."),
        ]
    )
    bunny_2 = _stamp_rows(
        [
            (1, ".......###.............."),
            (2, "......#wWb#............."),
            (3, "......#wpb#...#####....."),
            (4, "......#wpb#..#wWwtb#...."),
            (5, "......#wpb#..#wPPW#....."),
            (6, "......#wPb#..#wP####...."),
            (7, "......#wPb#..#wpb#......"),
            (8, "......#Wbb#..#Wbb#......"),
            (9, "......#WWb#..#WWb#......"),
            (10, ".......###....###......."),
        ]
    )
    frames["hat_bunny_ears_0"] = bunny_0
    frames["hat_bunny_ears_1"] = _set_pixels(bunny_1, [(7, 2, "w"), (15, 2, "w")])
    frames["hat_bunny_ears_2"] = bunny_2
    frames["hat_bunny_ears_3"] = _set_pixels(bunny_0, [(7, 2, "w"), (16, 3, "w")])

    # 4. snoo_antenna: Brushed warm silver stem curving right, terracotta-orange glowing beacon tip pulsing
    snoo_norm = _stamp_rows(
        [
            (1, "..............####......"),
            (2, ".............#vuUU#....."),
            (3, "............#suUUU#....."),
            (4, "...........#s##UUf#....."),
            (5, "..........#sc#.##......."),
            (6, "..........#sC#.........."),
            (7, "..........#cC#.........."),
            (8, "..........#cC#.........."),
            (9, "...........##..........."),
        ]
    )
    snoo_bob = _stamp_rows(
        [
            (2, "..............####......"),
            (3, ".............#vuUU#....."),
            (4, "............#suUUU#....."),
            (5, "...........#s##UUf#....."),
            (6, "..........#sc#.##......."),
            (7, "..........#cC#.........."),
            (8, "..........#cC#.........."),
            (9, "...........##..........."),
        ]
    )
    frames["hat_snoo_antenna_0"] = snoo_norm
    frames["hat_snoo_antenna_1"] = _set_pixels(
        snoo_norm, [(14, 2, "v"), (15, 2, "v"), (14, 3, "v"), (15, 3, "u"), (16, 3, "u")]
    )
    frames["hat_snoo_antenna_2"] = _set_pixels(
        snoo_bob, [(14, 3, "v"), (15, 3, "v"), (15, 4, "v"), (16, 4, "u"), (17, 4, "u")]
    )
    frames["hat_snoo_antenna_3"] = _set_pixels(
        snoo_bob, [(14, 3, "u"), (15, 3, "u"), (16, 3, "U"), (15, 4, "U"), (16, 4, "f")]
    )

    # 5. flame_halo: 3 distinct organic asymmetric ember wisps (cream -> amber -> rust -> plum) orbiting head
    wisp_large = _paint_grid_patch(
        [
            "...#...",
            "..#f#..",
            "..#U#..",
            ".#uU#..",
            ".#vuU#.",
            ".#UvU#.",
            "..###..",
        ]
    )
    wisp_large_bright = _paint_grid_patch(
        [
            "..#....",
            "..#u#..",
            ".#vU#..",
            ".#vuU#.",
            "#uvvf#.",
            ".#uU#..",
            "..###..",
        ]
    )
    wisp_med = _paint_grid_patch(
        [
            "..#..",
            ".#f#.",
            "#uU#.",
            "#vu#.",
            "#Uf#.",
            ".##..",
        ]
    )
    wisp_small = _paint_grid_patch(
        [
            ".#...",
            "#f#..",
            "#uU#.",
            "#vU#.",
            ".##..",
        ]
    )

    def compose_embers(placements: list[tuple[Image.Image, int, int]]) -> Image.Image:
        img = Image.new("RGBA", (24, 28), (0, 0, 0, 0))
        for patch, x, y in placements:
            img.alpha_composite(patch, (x, y))
        return img

    frames["hat_flame_halo_0"] = compose_embers(
        [(wisp_large_bright, 9, 1), (wisp_med, 1, 10), (wisp_small, 19, 11)]
    )
    frames["hat_flame_halo_1"] = compose_embers(
        [(wisp_large, 16, 4), (wisp_med, 2, 5), (wisp_small, 1, 14)]
    )
    frames["hat_flame_halo_2"] = compose_embers(
        [(wisp_large_bright, 18, 9), (wisp_med, 9, 2), (wisp_small, 2, 13)]
    )
    frames["hat_flame_halo_3"] = compose_embers(
        [(wisp_large, 1, 8), (wisp_med, 17, 5), (wisp_small, 11, 1)]
    )

    # 6. neon_trail: Sleek obsidian-rimmed cyber visor with desaturated teal-azure glass & diagonal gleam
    visor_base = _stamp_rows(
        [
            (14, ".......##########......."),
            (15, "......#AZZZaaZZZa#......"),
            (16, "......#aZZZaaZZZa#......"),
            (17, ".......####..####......."),
        ]
    )
    frames["hat_neon_trail_0"] = _set_pixels(
        visor_base,
        [(8, 15, "q"), (9, 15, "z"), (8, 16, "z"), (10, 15, "z"), (15, 15, "z"), (16, 15, "A")],
    )
    frames["hat_neon_trail_1"] = _set_pixels(
        visor_base,
        [(10, 15, "z"), (11, 15, "q"), (10, 16, "q"), (9, 16, "z"), (15, 15, "z"), (16, 15, "A")],
    )
    frames["hat_neon_trail_2"] = _set_pixels(
        visor_base,
        [(13, 15, "q"), (14, 15, "z"), (12, 16, "q"), (13, 16, "z"), (15, 15, "z"), (16, 15, "A")],
    )
    frames["hat_neon_trail_3"] = _set_pixels(
        visor_base,
        [(15, 15, "q"), (16, 15, "z"), (14, 16, "q"), (15, 16, "z"), (8, 15, "z"), (16, 16, "a")],
    )

    # 7. wizard_hat: Muted midnight-indigo crooked witch/wizard hat, curled tilted tip, ochre-leather band & brass buckle
    wiz_a = _stamp_rows(
        [
            (0, ".............####......."),
            (1, "............#iII##......"),
            (2, "..........##iIIDD#......"),
            (3, ".........#iIIDD###......"),
            (4, "........#iIIID#........."),
            (5, ".......#iiIIDD#........."),
            (6, ".......#iIIIDD#........."),
            (7, ".......#lYyllL#........."),
            (8, ".....###lgGllL###......."),
            (9, "....#iIIIIDDDDDDDD#....."),
            (10, ".....#############......"),
        ]
    )
    wiz_b = _stamp_rows(
        [
            (1, ".............#####......"),
            (2, "...........##iIIDD#....."),
            (3, ".........##iIIDD##......"),
            (4, "........#iIIID#........."),
            (5, ".......#iiIIDD#........."),
            (6, ".......#iIIIDD#........."),
            (7, ".......#lYyllL#........."),
            (8, ".....###lgGllL###......."),
            (9, "....#iIIIIDDDDDDDD#....."),
            (10, ".....#############......"),
        ]
    )
    frames["hat_wizard_hat_0"] = wiz_a
    frames["hat_wizard_hat_1"] = _set_pixels(wiz_a, [(9, 7, "Y"), (10, 8, "Y"), (8, 5, "i")])
    frames["hat_wizard_hat_2"] = _set_pixels(wiz_b, [(10, 7, "Y"), (10, 8, "y"), (6, 9, "i")])
    frames["hat_wizard_hat_3"] = _set_pixels(wiz_b, [(9, 7, "y"), (9, 8, "Y"), (15, 2, "i")])

    # 8. cat_ears: Midnight indigo-plum furry ears, dusty pink inner ear, small notch on left ear
    cat_base = _stamp_rows(
        [
            (4, "......##........##......"),
            (5, ".....#hH#......#Hh#....."),
            (6, "......#pH#....#HpH#....."),
            (7, ".....#hpHS#..#SHpS#....."),
            (8, ".....#hPHS#..#SHPS#....."),
            (9, ".....#HHHS#..#SHHS#....."),
            (10, "......####....####......"),
        ]
    )
    cat_twitch = _stamp_rows(
        [
            (4, "......##................"),
            (5, ".....#hH#.......###....."),
            (6, "......#pH#.....#HhS#...."),
            (7, ".....#hpHS#...#HpPS#...."),
            (8, ".....#hPHS#...#HPPS#...."),
            (9, ".....#HHHS#..#SHHS#....."),
            (10, "......####....####......"),
        ]
    )
    frames["hat_cat_ears_0"] = cat_base
    frames["hat_cat_ears_1"] = cat_base
    frames["hat_cat_ears_2"] = cat_twitch
    frames["hat_cat_ears_3"] = _set_pixels(cat_base, [(16, 5, "h"), (15, 6, "h")])

    # 9. devil_horns: Muted garnet-oxblood curved horns with top-left cream glint & small chip/notch on right horn
    horns_base = _stamp_rows(
        [
            (2, "......#..........#......"),
            (3, ".....#d#........#d#....."),
            (4, "....#dx#........#dx#...."),
            (5, "....#xXN#......#xX#....."),
            (6, "....#xXN#......#xXN#...."),
            (7, ".....#XXN#....#XXN#....."),
            (8, ".....#XNN#....#XNN#....."),
            (9, "......#NN#....#NN#......"),
            (10, ".......##......##......."),
        ]
    )
    frames["hat_devil_horns_0"] = horns_base
    frames["hat_devil_horns_1"] = _set_pixels(
        horns_base, [(5, 5, "d"), (6, 3, "d"), (17, 3, "d")]
    )
    frames["hat_devil_horns_2"] = _set_pixels(
        horns_base, [(5, 6, "d"), (5, 5, "d"), (17, 6, "d"), (17, 7, "x")]
    )
    frames["hat_devil_horns_3"] = _set_pixels(
        horns_base, [(6, 7, "x"), (6, 8, "X"), (17, 7, "x"), (16, 8, "x")]
    )

    # 10. frog_hat: Earthy moss-sage frog cap with slightly asymmetric blinking bug eyes & rosy cheek dots
    frog_open = _stamp_rows(
        [
            (4, ".......###....###......."),
            (5, "......#ooM#..#Moo#......"),
            (6, "......#o#M####M#o#......"),
            (7, "......#mMmmmmmmMm#......"),
            (8, "......#mMMMMMMMFm#......"),
            (9, "......#MkFFFFFFkM#......"),
            (10, ".......##########......."),
        ]
    )
    frog_wink = _stamp_rows(
        [
            (4, "..............###......."),
            (5, ".......###...#Moo#......"),
            (6, "......#mFm####M#o#......"),
            (7, "......#mMmmmmmmMm#......"),
            (8, "......#mMMMMMMMFm#......"),
            (9, "......#MkFFFFFFkM#......"),
            (10, ".......##########......."),
        ]
    )
    frog_blink = _stamp_rows(
        [
            (5, ".......###....###......."),
            (6, "......#mFm####mFm#......"),
            (7, "......#mMmmmmmmMm#......"),
            (8, "......#mMMMMMMMFm#......"),
            (9, "......#MkFFFFFFkM#......"),
            (10, ".......##########......."),
        ]
    )
    frames["hat_frog_hat_0"] = frog_open
    frames["hat_frog_hat_1"] = _set_pixels(frog_open, [(8, 5, "#"), (8, 6, "o"), (15, 5, "o")])
    frames["hat_frog_hat_2"] = frog_wink
    frames["hat_frog_hat_3"] = frog_blink

    return frames
