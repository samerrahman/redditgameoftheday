#!/usr/bin/env python3
"""
Deterministic pixel-art restyle pass for Dungeonle's items, pickups, props, FX, and biome doors.

Edits ONLY these 3 PNGs in-place while strictly keeping every JSON rect and exact atlas size unchanged:
  - public/assets/dungeon/dungeon_atlas.png (512x236; NEVER modifies hero_* or enemy frames)
  - public/assets/dungeon/fx_atlas.png      (256x40)
  - public/assets/dungeon/doors_atlas.png   (80x120; re-extrudes 1px gutter border around all 24 frames)

Also renders a 4x zoomed before/after comparison preview to:
  /Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/dungeon_fx_preview.png
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DUNGEON_DIR = ROOT / "public" / "assets" / "dungeon"
PREVIEW_PATH = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/dungeon_fx_preview.png"
)

# Unified Obsidian-Plum Ink & Hue-Shifted Material Palette
INK = (28, 18, 33, 255)        # #1c1221 unified outline
MORTAR = (22, 16, 32, 255)     # #161020 deep stone crease

PAL: dict[str, tuple[int, int, int, int]] = {
    ".": (0, 0, 0, 0),
    "#": INK,
    "_": MORTAR,
    "k": (26, 20, 44, 255),
    # Obsidian / slate stones (floor & gothic masonry)
    "0": (31, 24, 43, 255),
    "1": (41, 32, 56, 255),
    "2": (53, 43, 73, 255),
    "3": (72, 60, 96, 255),
    "4": (96, 82, 126, 255),
    "5": (124, 108, 156, 255),
    # Moss / lichen speckles (muted sage for stone cracks)
    "m": (66, 108, 78, 255),
    "d": (42, 74, 58, 255),
    # Cold steel / silver blades (cool plum-slate shadow shift)
    "W": (248, 250, 255, 255),  # crisp specular glint
    "w": (226, 234, 248, 255),  # bright silver edge
    "c": (182, 198, 224, 255),  # steel mid
    "C": (126, 138, 170, 255),  # steel shade
    "S": (78, 74, 114, 255),    # cool plum-steel shadow
    "s": (52, 46, 82, 255),     # deep plum-iron shadow
    # Warm antique gold / forged brass (hue-shifted amber -> umber-plum shadow)
    "y": (255, 244, 180, 255),  # cream-gold specular
    "Y": (246, 212, 92, 255),   # bright gold
    "g": (224, 164, 44, 255),   # warm antique gold mid
    "G": (176, 108, 28, 255),   # aged bronze
    "o": (118, 58, 30, 255),    # cool umber-plum gold shadow
    # Warm oak / chestnut leather hilt wraps (hue-shifted toward plum in shadow)
    "t": (212, 148, 92, 255),   # lit oak / tan leather
    "b": (156, 92, 54, 255),    # mid oak / leather
    "B": (106, 52, 38, 255),    # shaded oak / leather
    "D": (66, 32, 34, 255),     # deep plum-umber crevice
    # Ruby / crimson / plum-shifted shadow
    "h": (255, 232, 216, 255),  # warm cream-coral sparkle
    "H": (252, 166, 152, 255),  # coral highlight
    "r": (228, 58, 62, 255),    # vivid ruby
    "R": (166, 30, 48, 255),    # hue-shifted deep crimson
    "X": (96, 18, 44, 255),     # deep wine-plum shadow
    # Fire / ember oranges
    "v": (255, 246, 212, 255),  # cream fire core
    "U": (252, 156, 54, 255),   # warm amber orange
    "u": (226, 84, 26, 255),    # ember tangerine
    # Emerald / healing green (potion & moss)
    "e": (212, 252, 224, 255),  # mint specular
    "l": (88, 218, 132, 255),   # bright emerald
    "L": (42, 174, 92, 255),    # mid emerald
    "f": (24, 114, 72, 255),    # cool teal-emerald shadow
    "F": (18, 72, 58, 255),     # deep forest-teal shadow
    # Arcane cyan / ice / mirror
    "q": (236, 250, 255, 255),  # ice specular
    "z": (116, 228, 248, 255),  # bright aqua
    "Z": (42, 194, 226, 255),   # mid cyan
    "a": (24, 134, 176, 255),   # deep cerulean
    "n": (22, 82, 132, 255),    # cool slate-indigo shadow
    # Amethyst / faceted plum-magenta gem
    "p": (255, 230, 255, 255),  # cool lavender-cream glint
    "P": (228, 96, 236, 255),   # vivid orchid-magenta
    "V": (156, 56, 212, 255),   # amethyst mid
    "M": (96, 32, 146, 255),    # cool royal-plum shadow
    "N": (58, 20, 94, 255),     # deep plum facet
}


def paint(
    w: int,
    h: int,
    rows: list[str],
    pal: dict[str, tuple[int, int, int, int]] | None = None,
) -> Image.Image:
    assert len(rows) == h, f"Height mismatch: expected {h}, got {len(rows)}"
    table = pal if pal is not None else PAL
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        assert len(row) == w, f"Row {y} width {len(row)} != {w}: {row}"
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = table[ch]
    return img


def set_px(
    img: Image.Image,
    pts: list[tuple[int, int, str]],
    pal: dict[str, tuple[int, int, int, int]] | None = None,
) -> Image.Image:
    table = pal if pal is not None else PAL
    out = img.copy()
    px = out.load()
    for x, y, ch in pts:
        if 0 <= x < out.width and 0 <= y < out.height:
            px[x, y] = table[ch]
    return out


def replace_frame(atlas: Image.Image, rect: dict, sprite: Image.Image) -> None:
    x, y, w, h = rect["x"], rect["y"], rect["w"], rect["h"]
    assert sprite.size == (w, h), f"Sprite size {sprite.size} != frame {(w, h)}"
    # Clear existing frame rect cleanly before pasting so no stray pixels survive
    atlas.paste((0, 0, 0, 0), (x, y, x + w, y + h))
    atlas.paste(sprite, (x, y))


def load_head_image(rel_path: str) -> Image.Image | None:
    try:
        raw = subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"HEAD:{rel_path}"],
            stderr=subprocess.DEVNULL,
        )
        from io import BytesIO
        return Image.open(BytesIO(raw)).convert("RGBA")
    except Exception:
        return None


# ==============================================================================
# 1. DUNGEON ATLAS RESTYLE (Weapons/Relics, Pickups, Props, Stone Blocks)
# ==============================================================================

def build_dungeon_updates() -> dict[str, Image.Image]:
    out: dict[str, Image.Image] = {}

    # --- tile_102: Mirror Guard (beveled antique gold rim + crisp diagonal cyan mirror) ---
    out["tile_102"] = paint(
        16, 16,
        [
            "................",
            "..############..",
            ".#yyYYYYggggGo#.",
            ".#yYqqzzzzZanG#.",
            ".#YqWWzzZZaaGG#.",
            ".#YqzWWzzZaaGo#.",
            ".#gzzqWWZaaCGo#.",
            ".#gZZzzWaanSGo#.",
            "..#gaaZZanSGo#..",
            "..#GaaaanSSo#...",
            "...#GnnnnGo#....",
            "....#GGooG#.....",
            ".....#Goo#......",
            "......####......",
            "................",
            "................",
        ],
    )

    # --- tile_103: Twin Daggers / Whetstone (crisp steel bevel + notch + leather wrap) ---
    out["tile_103"] = paint(
        16, 16,
        [
            "................",
            "........###.....",
            ".......#WWc#....",
            "......#WwcCS#...",
            ".....#WwcCS#....",
            "....#WwcCS#.....",
            "....#wcCS#......",
            ".....#cC#.......",
            "......#S#.......",
            "...#########....",
            "...#YggRggG#....",
            "....###o###.....",
            "......#t#.......",
            "......#B#.......",
            "......#g#.......",
            "......###.......",
        ],
    )

    # --- tile_105: Phantom Echo (spectral cyan bevel + dark steel guard + leather grip) ---
    out["tile_105"] = paint(
        16, 16,
        [
            "................",
            ".......###......",
            "......#qWz#.....",
            ".....#qZZZa#....",
            ".....#WzZZn#....",
            ".....#qZaZn#....",
            ".....#zZZn#.....",
            "......#Zan#.....",
            "......#Zan#.....",
            "....#######.....",
            "....#CZZZS#.....",
            ".....##B##......",
            "......#t#.......",
            "......#b#.......",
            "......#z#.......",
            "......###.......",
        ],
    )

    # --- tile_106: Longsword (crisp bevel + fuller + asymmetric nick + leather hilt) ---
    out["tile_106"] = paint(
        16, 16,
        [
            ".......##.......",
            "......#Ww#......",
            "......#wc#......",
            "......#wS#......",
            "......#wC#......",
            "......#wS#......",
            "......#wC#......",
            "......#cS#......",
            "......#CS#......",
            "...#########....",
            "...#yygRgGo#....",
            "....###B###.....",
            "......#t#.......",
            "......#B#.......",
            "......#g#.......",
            "......###.......",
        ],
    )

    # --- tile_107: Rift Cleave (ruby steel blade + notch + warm brass guard + leather grip) ---
    out["tile_107"] = paint(
        16, 16,
        [
            ".......##.......",
            "......#hH#......",
            ".....#HrRX#.....",
            ".....#hrrX#.....",
            ".....#HrRX#.....",
            ".....#rrX#......",
            ".....#rRX#......",
            ".....#rRX#......",
            "......#RX#......",
            "...#########....",
            "..#YggCrCggo#...",
            "...###rRr###....",
            "......#t#.......",
            "......#B#.......",
            "......#r#.......",
            "......###.......",
        ],
    )

    # --- Flasks: 114 emerald, 115 ember crimson, 116 cobalt frost ---
    for tile_id, hi, mid, lo, sh in [
        (114, "e", "l", "L", "f"),
        (115, "v", "U", "r", "X"),
        (116, "q", "z", "a", "n"),
    ]:
        out[f"tile_{tile_id}"] = paint(
            16, 16,
            [
                "................",
                "......####......",
                "......#tB#......",
                ".....######.....",
                ".....#wcCS#.....",
                "......#wS#......",
                ".....#w##S#.....",
                "....##qWWc##....",
                f"...#w{hi}{hi}{mid}{mid}{lo}{sh}C#...",
                f"..#w{hi}W{hi}{mid}{mid}{lo}{lo}{sh}S#..",
                f"..#{hi}{hi}{mid}{mid}{mid}{lo}{lo}{sh}{sh}S#..",
                f"..#{mid}{mid}{mid}{lo}{lo}{lo}{sh}{sh}{sh}S#..",
                f"...#{lo}{lo}{sh}{sh}{sh}{sh}{sh}S#...",
                "....########....",
                "................",
                "................",
            ],
        )

    # --- tile_117: War Hammer (chamfered steel + antique brass bands + amber rune + grained oak) ---
    out["tile_117"] = paint(
        16, 16,
        [
            "................",
            "..############..",
            ".#YwcCCCCCCCCS#.",
            ".#gwCWYyyYCSCs#.",
            ".#gcCSyggYSSSs#.",
            ".#GCSSsGGsSSss#.",
            ".#oSSSSssSSsss#.",
            "..############..",
            "......#Yg#......",
            "......#tb#......",
            "......#bB#......",
            "......#tD#......",
            "......#YG#......",
            "......#bB#......",
            "......#Go#......",
            "......###.......",
        ],
    )

    # --- tile_118: Golden Cleave (forged antique gold double-axe + asymmetric nick + grained oak) ---
    out["tile_118"] = paint(
        16, 16,
        [
            "................",
            "..###......###..",
            ".#yyY#.##.#Yyg#.",
            "#yYggG#cS#GggGg#",
            "#YgggG#gg#Gggg#.",
            "#gGGGo#GG#oGGGG#",
            ".#Goo##Bo##ooG#.",
            "..###.#tB#.###..",
            "......#bB#......",
            "......#tD#......",
            "......#bB#......",
            "......#tB#......",
            "......#Go#......",
            "......#bD#......",
            "......#o#.......",
            "......###.......",
        ],
    )

    # --- tile_119: Concussion (steel double war-axe + nick + crimson leather wrap) ---
    out["tile_119"] = paint(
        16, 16,
        [
            "................",
            ".###.......###..",
            "#WwcC#.##.#cCS#.",
            "#wcCCS#gG#CCSSs#",
            "#cCCSS#CS#SSSS#.",
            ".#CSS#.#S#.#ss#.",
            "..##..#tB#..##..",
            "......#bB#......",
            "......#tD#......",
            "......#rR#......",
            "......#RX#......",
            "......#rR#......",
            "......#gG#......",
            "......#bD#......",
            "......#o#.......",
            "......###.......",
        ],
    )

    # --- tile_129: Scatter Staff (gnarled oak + brass claw + faceted amethyst orb) ---
    out["tile_129"] = paint(
        16, 16,
        [
            "...##......##...",
            "..#Yp#....#pY#..",
            "..#gV#.##.#Vg#..",
            "...##.#pV#.##...",
            "....##pWWP##....",
            "....#YPVVMG#....",
            ".....#gVMo#.....",
            "......#gG#......",
            "......#tb#......",
            ".....#tB#.......",
            "......#bD#......",
            "......#tb#......",
            ".......#BD#.....",
            "......#bD#......",
            "......#o#.......",
            "......###.......",
        ],
    )

    # --- tile_130: Arcane Lance (faceted ice-cyan crystal + antique gold wings + leather/steel grip) ---
    out["tile_130"] = paint(
        16, 16,
        [
            ".......##.......",
            "......#qW#......",
            ".....#qzZa#.....",
            ".....#qWZn#.....",
            "....#YzZZnG#....",
            "...#Y.qaaZ.G#...",
            "...##.#gG#.##...",
            "......#YG#......",
            "......#tB#......",
            "......#CS#......",
            "......#tB#......",
            "......#CS#......",
            "......#tB#......",
            "......#CS#......",
            "......#o#.......",
            "......###.......",
        ],
    )

    # --- Coins (warm antique gold ramp: y -> Y -> g -> G -> o, crisp embossed stamp) ---
    coin_a = paint(
        16, 16,
        [
            "................",
            "................",
            ".....######.....",
            "...##yYYggG##...",
            "..#yYYggggGGGo#.",
            "..#YggyyyyGGGo#.",
            ".#YgGgyWgGYGGGo#",
            ".#YgGgyWgGYGGGo#",
            ".#GgGgyWgGYGGoo#",
            ".#GgGgggggGGooo#",
            "..#GGGoGGGGooo#.",
            "..#Goooooooooo#.",
            "...##Goooooo##..",
            ".....######.....",
            "................",
            "................",
        ],
    )
    coin_b = paint(
        16, 16,
        [
            "................",
            "................",
            "......####......",
            "....##yYgG##....",
            "...#yYgggGGo#...",
            "...#YgyyyGGo#...",
            "...#YgyWgGGo#...",
            "...#YgyWgGGo#...",
            "...#GgyggGoo#...",
            "...#Gggggooo#...",
            "...#GGoooooo#...",
            "....##oooo##....",
            "......####......",
            "................",
            "................",
            "................",
        ],
    )
    coin_c = paint(
        16, 16,
        [
            "................",
            "................",
            ".......##.......",
            "......#yY#......",
            "......#Yg#......",
            "......#yg#......",
            "......#Wg#......",
            "......#gG#......",
            "......#gG#......",
            "......#Go#......",
            "......#oo#......",
            ".......##.......",
            "................",
            "................",
            "................",
            "................",
        ],
    )
    out["coin_0"] = coin_a
    out["coin_1"] = coin_b
    out["coin_2"] = coin_c
    out["coin_3"] = coin_b.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    # --- Gems (faceted cool plum-magenta glint) ---
    gem0 = paint(
        16, 16,
        [
            "................",
            "......####......",
            ".....#pPPV#.....",
            "....#pWPPVM#....",
            "...#pPWPVVVM#...",
            "..#pPPpVVVVMN#..",
            "..#PPpPVVVMMN#..",
            "..#VVPPVVVMMN#..",
            "...#VVVVMMMN#...",
            "....#VVMMMN#....",
            ".....#VMMN#.....",
            "......#MN#......",
            ".......##.......",
            "................",
            "................",
            "................",
        ],
    )
    out["gem_0"] = gem0
    out["gem_1"] = set_px(gem0, [(5, 3, "p"), (4, 5, "W"), (5, 5, "p"), (9, 6, "P")])
    out["gem_2"] = set_px(gem0, [(6, 2, "W"), (10, 5, "p"), (8, 7, "P")])
    out["gem_3"] = set_px(gem0, [(5, 4, "p"), (7, 8, "V"), (9, 4, "p")])

    # --- Hearts (compact 9x7 ruby heart with hue-shifted deep crimson shadow + cream sparkle) ---
    heart0 = paint(
        16, 16,
        [
            "................",
            "................",
            "................",
            "................",
            "................",
            "....###.###.....",
            "...#Hrr#rrR#....",
            "...#hrrrRRX#....",
            "....#rrRRX#.....",
            ".....#rRX#......",
            "......#X#.......",
            ".......#........",
            "................",
            "................",
            "................",
            "................",
        ],
    )
    heart1 = set_px(heart0, [(4, 6, "h"), (5, 6, "H"), (4, 7, "H"), (9, 6, "H")])
    out["heart_0"] = heart0
    out["heart_1"] = heart1

    # --- Torches (wrought iron sconce + warm layered crackling flame) ---
    torch_base = paint(
        16, 16,
        [
            ".......##.......",
            "......#Yu#......",
            ".....#UYur#.....",
            ".....#uYYu#.....",
            "....#rUvYUr#....",
            "....#RUvvUr#....",
            ".....#uUUu#.....",
            ".....######.....",
            ".....#cCSs#.....",
            "......#CS#......",
            "......#tB#......",
            "......#BD#......",
            ".....#cCSs#.....",
            "......####......",
            ".......##.......",
            "................",
        ],
    )
    out["torch_0"] = torch_base
    out["torch_1"] = set_px(torch_base, [(7, 0, "u"), (6, 2, "v"), (9, 3, "U"), (8, 4, "v")])
    out["torch_2"] = set_px(torch_base, [(8, 0, "U"), (7, 1, "v"), (5, 4, "Y"), (10, 4, "R")])
    out["torch_3"] = set_px(torch_base, [(7, 1, "r"), (8, 2, "v"), (6, 4, "Y"), (8, 5, "Y")])

    # --- Fire (4 distinct asymmetric roaring flame frames) ---
    fire0 = paint(
        16, 16,
        [
            ".......##.......",
            "......#rU#......",
            ".....#rUY#......",
            "...##uUYY#..##..",
            "..#rUUYYYU##rU#.",
            "..#rUYYvYYUrUY#.",
            ".#rUUYvvvYUUYY#.",
            ".#uUYYvvvYYYYU#.",
            ".#uUYYYYYYYYUr#.",
            ".#rrUYYYYYYUUu#.",
            "..#rUUYYYYUUu#..",
            "..#XRUUUUUUrr#..",
            "...##RRRRRR##...",
            ".....######.....",
            "................",
            "................",
        ],
    )
    fire1 = paint(
        16, 16,
        [
            "........##......",
            ".......#Ur#.....",
            "..##...#YUr#....",
            ".#Ur#.#YYUu##...",
            ".#YUr#UYYYUUr#..",
            "..#YUrYYvYYUr#..",
            ".#YYUUYvvvYUUr#.",
            ".#UYYYYvvvYYUu#.",
            ".#rUYYYYYYYYUu#.",
            ".#uUUYYYYYYUrr#.",
            "..#uUUYYYYUUr#..",
            "..#rrUUUUUURX#..",
            "...##RRRRRR##...",
            ".....######.....",
            "................",
            "................",
        ],
    )
    out["fire_0"] = fire0
    out["fire_1"] = fire1
    out["fire_2"] = set_px(fire0, [(7, 3, "v"), (8, 5, "v"), (12, 2, "Y"), (6, 1, "U")])
    out["fire_3"] = set_px(fire1, [(7, 4, "v"), (9, 4, "v"), (2, 1, "r"), (6, 6, "Y")])

    # --- Spikes (recessed iron grate -> glinting emergence -> beveled steel blades) ---
    out["spikes_0"] = paint(
        16, 16,
        [
            "################",
            "#21111111111110#",
            "#1#kk#11#kk#110#",
            "#1#Ss#11#Ss#110#",
            "#1####11####110#",
            "#11111111111110#",
            "#111#kk#11#kk#0#",
            "#111#Ss#11#Ss#0#",
            "#111####11####0#",
            "#11111111111110#",
            "#1#kk#11#kk#110#",
            "#1#Ss#11#Ss#110#",
            "#1####11####110#",
            "#00000000000000#",
            "################",
            "................",
        ],
    )
    out["spikes_1"] = paint(
        16, 16,
        [
            "################",
            "#2#w##11#w##110#",
            "#1#cS#11#cS#110#",
            "#1#CS#11#CS#110#",
            "#1####11####110#",
            "#111#w##11#w##0#",
            "#111#cS#11#cS#0#",
            "#111#CS#11#CS#0#",
            "#111####11####0#",
            "#1#w##11#w##110#",
            "#1#cS#11#cS#110#",
            "#1#CS#11#CS#110#",
            "#1####11####110#",
            "#00000000000000#",
            "################",
            "................",
        ],
    )
    out["spikes_2"] = paint(
        16, 16,
        [
            "################",
            "#21##111111##10#",
            "#1#Rw#1111#wR#0#",
            "#1#cCS#11#SCc#0#",
            "#1####1111####0#",
            "#1111#1##1#1110#",
            "#111#1#Rw#1#110#",
            "#11##1#cCS#1110#",
            "#1#Rw####1#1110#",
            "#1#cCS#11##1##0#",
            "#1####111#wR##0#",
            "#11111111#cCS#0#",
            "#11111111#####0#",
            "#00000000000000#",
            "################",
            "................",
        ],
    )

    # --- barrel_tnt: Wood staves + iron bands + brass rim + crimson TNT mark + spark ---
    out["barrel_tnt"] = paint(
        16, 16,
        [
            "........##......",
            ".......#vU#.....",
            "......#b###.....",
            "....#######.....",
            "...#YggGgGo#....",
            "..#tbtBbtBDb#...",
            "..#cCCSSSSSs#...",
            "..#tbrrrRRDb#...",
            "..#tbryryRDb#...",
            "..#tbrrrRRDb#...",
            "..#cCCSSSSSs#...",
            "..#tbtBbtBDb#...",
            "...#BDDDDDD#....",
            "....########....",
            "................",
            "................",
        ],
    )

    # --- tile_064 (Obsidian Monolith) & tile_065 (Altar Column): chiseled cracks + moss tufts + high floor contrast ---
    out["tile_064"] = paint(
        16, 16,
        [
            "################",
            "#55555555555554#",
            "#44md4444444443#",
            "#433333gg333332#",
            "#432_2gZZg22232#",
            "#332_gZqqZg2232#",
            "#3322gZqqZg2_21#",
            "#32222gZZg22_m1#",
            "#222_22gg22_2d1#",
            "#221_112211_110#",
            "#211d11__111110#",
            "#11110111101110#",
            "#1000011110md00#",
            "#00000000000000#",
            "#______________#",
            "################",
        ],
    )
    out["tile_065"] = paint(
        16, 16,
        [
            "..############..",
            ".#555555555554#.",
            ".#44mdg44g4443#.",
            ".#333333333332#.",
            "..##43_22334##..",
            "...#332ZZ223#...",
            "...#322qq2_2#...",
            "...#222ZZ221#...",
            "...#222222m1#...",
            "...#221111d0#...",
            "..##11d11110##..",
            ".#433333333332#.",
            ".#32_222222221#.",
            ".#111111111110#.",
            ".##############.",
            "................",
        ],
    )

    return out


# ==============================================================================
# 2. FX ATLAS RESTYLE (Chests, Bombs, Spores, Shells, Rocks, Lasers, Projectiles)
# ==============================================================================

FX_PAL: dict[str, tuple[int, int, int, int]] = {
    **PAL,
    # Cast-iron bomb & metal cool highlights
    "I": (196, 214, 236, 255),  # cool specular crescent
    "i": (104, 120, 152, 255),  # iron mid
    "j": (54, 58, 82, 255),     # iron shade
    "J": (30, 28, 44, 255),     # deep iron shadow
    # Earthy sage-moss tones for spore_pod & spore_cloud
    "E": (202, 216, 164, 255),  # soft sage cream highlight
    "S": (140, 168, 110, 255),  # earthy sage mid
    "s": (88, 116, 76, 255),    # moss mid-dark
    "O": (50, 70, 50, 255),     # deep forest-plum moss shadow
    "K": (164, 142, 102, 255),  # warm pod husk light
    "k": (114, 94, 66, 255),    # pod husk mid
    "P": (68, 52, 46, 255),     # pod husk cool umber shadow
    # Stone / boulder planes
    "A": (204, 194, 174, 255),  # warm stone lit plane
    "a": (156, 142, 126, 255),  # stone mid
    "Q": (108, 94, 84, 255),    # stone shade
    "x": (62, 50, 48, 255),     # cool umber-plum crevice
    # Sci-fi cyan-slate laser
    "1": (36, 86, 116, 255),    # slate-teal outer sheath
    "2": (54, 136, 168, 255),   # mid cyan-slate glow
    "3": (90, 216, 240, 255),   # electric cyan beam
    "4": (176, 242, 255, 255),  # bright ice-cyan
    "5": (240, 252, 255, 255),  # crisp core
    # Candy drop (strawberry-rose + mint wrapper)
    "c": (255, 240, 246, 255),  # sugar sheen
    "C": (255, 112, 154, 255),  # rose candy lit
    "m": (216, 62, 108, 255),   # berry mid
    "M": (124, 32, 70, 255),    # cool berry-plum shadow
    "w": (204, 244, 224, 255),  # mint wrapper light
    "W": (118, 212, 176, 255),  # mint wrapper mid
    "d": (62, 152, 128, 255),   # mint wrapper shade
    "Z": (58, 24, 48, 255),     # candy plum outline
    # Wisp (mint-emerald spectral flame)
    "6": (240, 255, 224, 255),  # pale ectoplasm core
    "7": (124, 232, 144, 255),  # luminous mint
    "8": (52, 148, 100, 255),   # seafoam mid
    "9": (26, 76, 76, 255),     # deep haunted teal
    # Snowball & Bubble
    "@": (248, 252, 255, 255),  # snow/bubble crisp white
    "^": (204, 232, 250, 255),  # ice light
    "%": (122, 168, 216, 255),  # periwinkle mid
    "&": (66, 104, 156, 255),   # cool slate-blue shadow
    "*": (28, 42, 74, 255),     # ice outline
    "+": (104, 200, 240, 255),  # bubble cyan rim
    "-": (50, 130, 184, 255),   # bubble deep aqua rim
    "=": (20, 52, 84, 255),     # bubble outline
}


def build_fx_updates() -> dict[str, Image.Image]:
    out: dict[str, Image.Image] = {}

    # --- Chests (warm oak wood grain + riveted antique brass bands) ---
    out["chest_closed"] = paint(
        16, 16,
        [
            "................",
            "................",
            "................",
            "..############..",
            ".#YgtttbbtttgGo#",
            ".#gbtBbbbbbbBGo#",
            ".#Gbb##YY##bbGo#",
            ".#Y##yY##Yg##Go#",
            ".#Gbb##YY##bbGo#",
            ".#DbbbbBbbbbbBo#",
            ".#DbtttbbbbttBo#",
            ".#gBBDbDDbDBBGo#",
            ".#GBbbbbbbbbBGo#",
            "..############..",
            "................",
            "................",
        ],
        FX_PAL,
    )
    out["chest_open_0"] = paint(
        16, 16,
        [
            "................",
            "................",
            "..############..",
            ".#YgtttbbtttgGo#",
            ".#gbtBbbbbbbBGo#",
            ".#Gbb##YY##bbGo#",
            ".#Y##yY##Yg##Go#",
            ".##############.",
            ".#ygvyvYYvYgyg#.",
            ".#DbbbbBbbbbbBo#",
            ".#DbtttbbbbttBo#",
            ".#gBBDbDDbDBBGo#",
            ".#GBbbbbbbbbBGo#",
            "..############..",
            "................",
            "................",
        ],
        FX_PAL,
    )
    out["chest_open_1"] = paint(
        16, 16,
        [
            "................",
            "..############..",
            ".#gDDDDDDDDDDGo#",
            ".#GbbbbbBbbbbGo#",
            ".#gtttbbbbtttGo#",
            ".##############.",
            ".#G#vy#kk#Yv#Go#",
            ".#G############.",
            ".#Gbb##yy##bbGo#",
            ".#DbbbbBbbbbbBo#",
            ".#DbtbtbbbtbtBo#",
            ".#gBBDbDDbDBBGo#",
            ".#GBbbbbbbbbBGo#",
            "..############..",
            "................",
            "................",
        ],
        FX_PAL,
    )
    out["chest_open_2"] = paint(
        16, 16,
        [
            "..############..",
            ".#BDDDDDDDDDDB#.",
            ".#gBbbbbbbbbBGo#",
            ".#GBBbbbbbbBBGo#",
            ".#gBBBBBBBBBBGo#",
            ".######y#######.",
            ".#g#YgvyvgY#gGo#",
            ".#g#gYYYYYg#gGo#",
            ".#g###########o#",
            ".#gbb##yy##bbGo#",
            ".#DbtbbbbbbtbBo#",
            ".#gBBDbttbDBBGo#",
            ".#GBbbbbbbbbBGo#",
            "..############..",
            "................",
            "................",
        ],
        FX_PAL,
    )

    # --- Cast-iron Bombs (cool specular + brass collar + warm animated spark) ---
    out["bomb_0"] = paint(
        12, 12,
        [
            "........y...",
            ".......yUy..",
            "........t...",
            ".......b....",
            "....####b...",
            "...#Iiii#...",
            "..#IIijJJ#..",
            ".#II@ijJJJ#.",
            ".#IiijJJJJ#.",
            ".#ijjjJJJJ#.",
            "..#jJJJJJ#..",
            "...######...",
        ],
        FX_PAL,
    )
    out["bomb_1"] = paint(
        12, 12,
        [
            ".......U.y..",
            "........r...",
            ".......yUy..",
            ".......B....",
            "....####B...",
            "...#Iiii#...",
            "..#IIijJJ#..",
            ".#II@ijJJJ#.",
            ".#IiijJJJJ#.",
            ".#ijjjJJJJ#.",
            "..#jJJJJJ#..",
            "...######...",
        ],
        FX_PAL,
    )

    # --- Spore Pods (earthy sage-moss cap + warm umber-olive husk) ---
    out["spore_pod_0"] = paint(
        12, 12,
        [
            "............",
            ".....#......",
            "....#E#.....",
            "...#EES#....",
            "..#EKKkKP#..",
            ".#KKkOkkKP#.",
            ".#KkKkOkPP#.",
            ".#kPOkKkPP#.",
            ".#kkPkOkkP#.",
            "..#kPPPPk#..",
            "...######...",
            "............",
        ],
        FX_PAL,
    )
    out["spore_pod_1"] = paint(
        12, 12,
        [
            "............",
            "......#.....",
            ".....#E#....",
            "....#EES#...",
            "..##KKkK##..",
            ".#EKKOkkKPP#",
            ".#KKkkOkPP#.",
            ".#kPPOkKkP#.",
            "..#kPkOkP#..",
            "...#kPPPk#..",
            "....#####...",
            "............",
        ],
        FX_PAL,
    )

    # --- Spore Clouds (earthy sage-moss organic soft clusters & drifting motes) ---
    out["spore_cloud_0"] = paint(
        24, 24,
        [
            "........................",
            "..........E.............",
            ".........ESs............",
            ".......s..O.....E.......",
            "......ESs......ESs......",
            "......SSO.......sO......",
            "....s.......S...........",
            "...SO......ESs..........",
            "...........SSO....E.....",
            "......E..........ESs....",
            ".....ESs....s.....O.....",
            ".....sO....ESs..........",
            "..E.........SO....s.....",
            ".ESs.............SO.....",
            "..sO....E...............",
            ".......ESs.....E........",
            ".......SSO....ESs.......",
            "..s...........sO........",
            ".SO.....s..........E....",
            ".......SO....s....SO....",
            "............SO..........",
            "....E...................",
            "...sO........s..........",
            "........................",
        ],
        FX_PAL,
    )
    out["spore_cloud_1"] = paint(
        24, 24,
        [
            "........................",
            "...........E............",
            "..........ESs.....s.....",
            "......E....O.....SO.....",
            ".....ESs................",
            ".....SSO......E.........",
            "..s..........ESs...E....",
            ".SO..........sO...ESs...",
            ".......E...........O....",
            "......ESs.....s.........",
            "......sO.....ESs........",
            "...E..........SO....s...",
            "..ESs....s.........SO...",
            "...O....SO......E.......",
            "...............ESs......",
            ".....E.........SSO......",
            "....ESs....E.......s....",
            "....sO....ESs.....SO....",
            "..........sO............",
            "..s............E........",
            ".SO...........sO........",
            "......s.................",
            ".....SO......E..........",
            "........................",
        ],
        FX_PAL,
    )
    out["spore_cloud_2"] = paint(
        24, 24,
        [
            "........................",
            "........E...............",
            ".......ESs......E.......",
            ".......SSO.....ESs......",
            "...E............O.......",
            "..ESs.....s.............",
            "..sO.....ESs......E.....",
            "..........O......ESs....",
            ".....E...........SSO....",
            "....ESs....E............",
            "....SSO...ESs.....s.....",
            "..........sO.....SO.....",
            "..s.............E.......",
            ".SO.....E......ESs......",
            ".......ESs.....sO.......",
            ".......sO............s..",
            "...E..........E.....SO..",
            "..ESs........ESs........",
            "..sO.........SSO........",
            ".......s...........s....",
            "......SO..........SO....",
            "............E...........",
            "...........sO...........",
            "........................",
        ],
        FX_PAL,
    )
    out["spore_cloud_3"] = paint(
        24, 24,
        [
            "........................",
            "............E...........",
            "...........ESs..........",
            ".....E......O......E....",
            "....ESs...........ESs...",
            "....sO......s.....sO....",
            "...........ESs..........",
            "..s........SSO.....s....",
            ".SO...............SO....",
            "......E......E..........",
            ".....ESs....ESs.........",
            ".....SSO....sO.....E....",
            "..................ESs...",
            "...E.......s......sO....",
            "..ESs.....SO............",
            "..sO..........E.........",
            ".......E.....ESs....s...",
            "......ESs....SSO...SO...",
            "......sO................",
            "..s...........E.........",
            ".SO..........sO.........",
            "........s...............",
            ".......SO...............",
            "........................",
        ],
        FX_PAL,
    )

    # --- Tank Shells (brass casing + tapered steel warhead + exhaust spark) ---
    out["shell_0"] = paint(
        12, 8,
        [
            "............",
            "c..#####....",
            ".##yYYIi#...",
            "C#GYggIii##.",
            ".#GgGGijJJ#.",
            ".##oGGJJj#..",
            "c..######...",
            "............",
        ],
        FX_PAL,
    )
    out["shell_1"] = paint(
        12, 8,
        [
            "C...........",
            "...#####....",
            "c##YYyIi#...",
            ".#gYggIii##.",
            "c#GGGGijJJ#.",
            "C##oGGJJj#..",
            "...######...",
            "............",
        ],
        FX_PAL,
    )

    # --- Rocks (chiseled angular dungeon boulders, 10x10) ---
    out["rock_0"] = paint(
        10, 10,
        [
            "...####...",
            "..#AAaa#..",
            ".#AAaaQa#.",
            "#AAaQxaaQ#",
            "#AaQQxQQx#",
            "#aaQQQQxx#",
            "#aQQQQxx#.",
            ".#Qxxxx#..",
            "..#xxx#...",
            "...###....",
        ],
        FX_PAL,
    )
    out["rock_1"] = paint(
        10, 10,
        [
            "....###...",
            "..##AAa#..",
            ".#AAaaQa#.",
            "#AAaaQxQa#",
            "#AaQQxQQx#",
            "#aQQQQQxx#",
            ".#QQQxxx#.",
            ".#Qxxxx#..",
            "..#xxx#...",
            "...###....",
        ],
        FX_PAL,
    )

    # --- Lasers (cohesive sci-fi cyan-slate energy with bright core, no harsh neon magenta!) ---
    out["laser_0"] = paint(
        14, 4,
        [
            "..12223334443.",
            "12334455555554",
            "12334455555554",
            "..12223334443.",
        ],
        FX_PAL,
    )
    out["laser_1"] = paint(
        14, 4,
        [
            "..112334445432",
            "11234455555543",
            "11234455555543",
            "..112334445432",
        ],
        FX_PAL,
    )

    # --- Candy Drop (glossy strawberry-rose hard candy + crimped mint wrappers) ---
    out["candy_drop_0"] = paint(
        10, 10,
        [
            "..........",
            "Z.......Z.",
            "ZZ.ZZZZ.ZZ",
            "ZwZCcCmZWZ",
            "ZwdCmMmZdZ",
            "ZWdmMMMdZZ",
            "ZZ.ZMMZ.Z.",
            "Z...ZZ..Z.",
            "..........",
            "..........",
        ],
        FX_PAL,
    )
    out["candy_drop_1"] = paint(
        10, 10,
        [
            ".ZZZZZZZ..",
            "..ZwWWZ...",
            "...Zdd....",
            "..ZCmZZ...",
            "..ZcCmMZ..",
            "..ZCmMMZ..",
            "..ZmMMMZ..",
            "...ZMdZ...",
            ".ZZWdZ....",
            "..ZZZZZZ..",
        ],
        FX_PAL,
    )

    # --- Wisp (mint-emerald spectral flame) ---
    out["wisp_0"] = paint(
        10, 10,
        [
            "....#.....",
            "...#7#....",
            "...#77#.#.",
            "..#877##7#",
            ".#8767778#",
            ".#8666789#",
            "#98666899#",
            "#98766789#",
            ".#998889#.",
            "..######..",
        ],
        FX_PAL,
    )
    out["wisp_1"] = paint(
        10, 10,
        [
            ".....#....",
            "....#7#...",
            ".#.#77#...",
            "#7##778#..",
            "#8777688#.",
            "#98766789#",
            "#98666889#",
            "#98766789#",
            ".#988899#.",
            "..######..",
        ],
        FX_PAL,
    )

    # --- Snowball (packed snow texture + cool periwinkle shadow) ---
    out["snowball_0"] = paint(
        10, 10,
        [
            "....**....",
            "..**@@**..",
            ".*@@@^^%.*",
            ".*@@^^%%.*",
            "*@^@^^%&&*",
            "*^@^^%%&&*",
            ".*^%%&&&*.",
            ".*%&&&&&*.",
            "..**&&**..",
            "....**....",
        ],
        FX_PAL,
    )
    out["snowball_1"] = paint(
        10, 10,
        [
            "....**....",
            "..**@@**..",
            ".*@@^^^%.*",
            ".*@^^@^%.*",
            "*@^@@%%&&*",
            "*^^@%%&&&*",
            ".*^%%%&&*.",
            ".*%&&&&&*.",
            "..**&&**..",
            "....**....",
        ],
        FX_PAL,
    )

    # --- Bubble (delicate translucent rim + crisp specular crescent + bounce shimmer) ---
    out["bubble_0"] = paint(
        10, 10,
        [
            "...====...",
            "..=^++-=..",
            ".=@^..+-=.",
            "=@+....-=.",
            "=^......-=",
            "=+......-=",
            "=-+...^--=",
            ".=--..--=.",
            "..=----=..",
            "...====...",
        ],
        FX_PAL,
    )
    out["bubble_1"] = paint(
        10, 10,
        [
            "...====...",
            "..=^+--=..",
            ".=@^..+-=.",
            "=@^....-=.",
            "=+......-=",
            "=+......-=",
            "=-....^--=",
            ".=--+.-==.",
            "..=----=..",
            "...====...",
        ],
        FX_PAL,
    )

    return out


# ==============================================================================
# 3. DOORS ATLAS RESTYLE (6 Biome Doors + Mandatory 1px Border Extrusion)
# ==============================================================================

def hex_rgb(s: str) -> tuple[int, int, int, int]:
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


def build_doors_updates() -> dict[str, Image.Image]:
    """
    Build all 24 16x16 biome door tiles:
      candy, neon, space, reef, haunted, sky x (closed_l, closed_r, open_l, open_r).
    Preserves silhouettes & doorway openings while adding wood slats/grain, stone cracks,
    rivets, hue-shifted frame shadows, and warm antique brass knobs.
    """
    # Shared warm antique brass knob colors
    BRASS_HI = hex_rgb("#fff0a8")
    BRASS_MID = hex_rgb("#d8962a")
    BRASS_SH = hex_rgb("#88461e")

    def make_pair(
        rows_closed_l: list[str],
        rows_closed_r: list[str],
        rows_open_l: list[str],
        rows_open_r: list[str],
        pal: dict[str, tuple[int, int, int, int]],
    ) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
        return (
            paint(16, 16, rows_closed_l, pal),
            paint(16, 16, rows_closed_r, pal),
            paint(16, 16, rows_open_l, pal),
            paint(16, 16, rows_open_r, pal),
        )

    out: dict[str, Image.Image] = {}

    # 1. CANDY: Frosting arch with cream-pink shade & sprinkles + cocoa-wafer wood grain + antique brass knob
    candy_pal = {
        ".": (0, 0, 0, 0),
        "A": hex_rgb("#30162a"),  # deep plum-cocoa ink
        "B": hex_rgb("#fff4ec"),  # frosting cream lit
        "b": hex_rgb("#f0cbd6"),  # frosting blush shadow
        "C": hex_rgb("#d672a4"),  # berry icing shadow
        "D": hex_rgb("#f8aace"),  # pink icing mid
        "E": hex_rgb("#e09c76"),  # lit wafer wood top bevel
        "F": hex_rgb("#aa6248"),  # wafer wood mid
        "f": hex_rgb("#8c4a38"),  # wafer wood grain streak
        "H": hex_rgb("#68322e"),  # hue-shifted cool plum-cocoa shadow
        "G": hex_rgb("#74eac6"),  # mint sugar gem
        "k": BRASS_HI,
        "K": BRASS_MID,
        "V": hex_rgb("#240e1c"),  # doorway void
    }
    cl, cr, ol, or_ = make_pair(
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBBBBbBBBBBB",
            "ABBBbBBBBBBBBbBB",
            "ABBCCDBDDDBDDDBb",
            "ABBBCCAAAAAAAAAA",
            "ABBDCCAEEEEEEEEA",
            "ABBDCCAFfFFFFfFA",
            "ABBGCCAFFFFFFFFA",
            "ABBDCCAHHHHHHHHA",
            "ABBDCCAFfFFFkKFA",
            "ABBDCCAFFFFFkGFA",
            "ABBDCCAHHHHHHHHA",
            "ABBDCCAFfFFFFfFA",
            "ABBDCCAFFFFFFFFA",
            "ABBDCCAHHHHHHHHA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBbBBBBBBBBA",
            "BBbBBBBBBbBBBBBA",
            "bDBDDDBDDDBDCCBA",
            "AAAAAAAAAACCCBBA",
            "AEEEEEEEEACCDBBA",
            "AFfFFFFfFACCDBBA",
            "AFFFFFFFFACCGbBA",
            "AHHHHHHHHACCDBBA",
            "AFKkFFFFfACCDBBA",
            "AFGkFFFFFACCDBBA",
            "AHHHHHHHHACCDBBA",
            "AFfFFFFfFACCDBBA",
            "AFFFFFFFFACCDBBA",
            "AHHHHHHHHACCDBBA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBBBBbBBBBBB",
            "ABBBbBBBBBBBBbBB",
            "ABBCCDBDDDBDDDBb",
            "ABBBCCAAAAAAAAAA",
            "ABBDCCAAAAAAAAAA",
            "ABBDCCAHAVVVVVVV",
            "ABBGCCAHAVVVVVVV",
            "ABBDCCAHAVVVVVVV",
            "ABBDCCAHAVVVVVVV",
            "ABBDCCAHAVVVVVVV",
            "ABBDCCAHAVVVVVVV",
            "ABBDCCAHAVVVVVVV",
            "ABBDCCAHAVVVVVVV",
            "ABBDCCAHAVVVVVVV",
            "AAAAAAAAAVVVVVVV",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBbBBBBBBBBA",
            "BBbBBBBBBbBBBBBA",
            "bDBDDDBDDDBDCCBA",
            "AAAAAAAAAACCCBBA",
            "AAAAAAAAAACCDBBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAHACCGbBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAHACCDBBA",
            "VVVVVVVAAAAAAAAA",
        ],
        candy_pal,
    )
    out["candy_door_closed_l"] = cl
    out["candy_door_closed_r"] = cr
    out["candy_door_open_l"] = ol
    out["candy_door_open_r"] = or_

    # 2. NEON: Cyber-slate steel seams + balanced cyan/magenta glow + antique brass latch housing
    neon_pal = {
        ".": (0, 0, 0, 0),
        "A": hex_rgb("#0c0e1c"),
        "B": hex_rgb("#6074ae"),  # lit cyber-steel bevel
        "b": hex_rgb("#465688"),  # steel panel seam
        "C": hex_rgb("#e842c2"),  # cohesive magenta neon
        "c": hex_rgb("#ff9ae8"),  # neon core highlight
        "D": hex_rgb("#2e3862"),  # lintel slate
        "E": hex_rgb("#1c203e"),  # hue-shifted deep indigo shadow
        "F": hex_rgb("#26daf0"),  # balanced cyan LED
        "f": hex_rgb("#b8f8ff"),  # cyan core
        "G": hex_rgb("#22284c"),  # cyber door plate
        "g": hex_rgb("#2c345e"),  # door bevel
        "H": hex_rgb("#141630"),  # door shadow
        "k": BRASS_HI,
        "K": BRASS_MID,
        "V": hex_rgb("#080a16"),
    }
    cl, cr, ol, or_ = make_pair(
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBbBBBBBCCCC",
            "ABBBBBBBBBBBcCCC",
            "ABBDEEDDDDDDDDDD",
            "ABfDEEAAAAAAAAAA",
            "ABFDEEAfFFFFFFFA",
            "ABFDEEAgGGGGGGGA",
            "ABfDEEAGgGGGGgGA",
            "ABFDEEAGGGGGGGGA",
            "ABFDEEAGCCCCCkFA",
            "ABfDEEAGCcCCCKCA",
            "ABFDEEAGGGGGGGGA",
            "ABFDEEAgGGGGGGGA",
            "ABfDEEAGGGGGGGGA",
            "ABFDEEAHHHHHHHHA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "CCCCBBBBBbBBBBBA",
            "CCCcBBBBBBBBBBBA",
            "DDDDDDDDDDEEDBBA",
            "AAAAAAAAAAEEDfBA",
            "AFFFFFFfAAEEDFBA",
            "AGGGGGGGgAEEDFBA",
            "AGgGGGGgGAEEDfBA",
            "AGGGGGGGGAEEDFBA",
            "AFkCCCCCGAEEDFBA",
            "ACKCCCcCGAEEDfBA",
            "AGGGGGGGGAEEDFBA",
            "AGGGGGGGgAEEDFBA",
            "AGGGGGGGGAEEDfBA",
            "AHHHHHHHHAEEDFBA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBbBBBBBCCCC",
            "ABBBBBBBBBBBcCCC",
            "ABBDEEDDDDDDDDDD",
            "ABfDEEAAAAAAAAAA",
            "ABFDEEAAAAAAAAAA",
            "ABFDEEAGFVVVVVVV",
            "ABfDEEAGFVVVVVVV",
            "ABFDEEAGFVVVVVVV",
            "ABFDEEAGfVVVVVVV",
            "ABfDEEAGFVVVVVVV",
            "ABFDEEAGFVVVVVVV",
            "ABFDEEAGFVVVVVVV",
            "ABfDEEAGFVVVVVVV",
            "ABFDEEAGFVVVVVVV",
            "AAAAAAAAAVVVVVVV",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "CCCCBBBBBbBBBBBA",
            "CCCcBBBBBBBBBBBA",
            "DDDDDDDDDDEEDBBA",
            "AAAAAAAAAAEEDfBA",
            "AAAAAAAAAAEEDFBA",
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVfGAAEEDFBA"[:16],
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVFGAAEEDFBA"[:16],
            "VVVVVVVAAAAAAAAA",
        ],
        neon_pal,
    )
    # Fix neon open_r width cleanly (9 chars + 7 void = 16)
    or_ = paint(
        16, 16,
        [
            "AAAAAAAAAAAAAAAA",
            "CCCCBBBBBbBBBBBA",
            "CCCcBBBBBBBBBBBA",
            "DDDDDDDDDDEEDBBA",
            "AAAAAAAAAAEEDfBA",
            "AAAAAAAAAAEEDFBA",
            "VVVVVVVFGAEEDFBA",
            "VVVVVVVFGAEEDFBA",
            "VVVVVVVFGAEEDFBA",
            "VVVVVVVfGAEEDfBA",
            "VVVVVVVFGAEEDFBA",
            "VVVVVVVFGAEEDFBA",
            "VVVVVVVFGAEEDFBA",
            "VVVVVVVFGAEEDfBA",
            "VVVVVVVFGAEEDFBA",
            "VVVVVVVAAAAAAAAA",
        ],
        neon_pal,
    )
    out["neon_door_closed_l"] = cl
    out["neon_door_closed_r"] = cr
    out["neon_door_open_l"] = ol
    out["neon_door_open_r"] = or_

    # 3. SPACE: Steel-indigo airlock with panel rivets, seam cracks, hue-shifted shadow + brass latch
    space_pal = {
        ".": (0, 0, 0, 0),
        "A": hex_rgb("#120e22"),
        "B": hex_rgb("#9ca2d4"),  # lit bulkhead steel
        "b": hex_rgb("#7478aa"),  # panel seam
        "C": hex_rgb("#facc40"),  # amber warning light
        "D": hex_rgb("#5a5886"),  # lintel slate
        "E": hex_rgb("#363056"),  # hue-shifted deep violet-slate shadow
        "F": hex_rgb("#7e86b4"),  # door top bevel
        "G": hex_rgb("#4a4c74"),  # bulkhead door mid
        "g": hex_rgb("#5c608e"),  # rivet highlight
        "H": hex_rgb("#2c2a48"),  # bulkhead slat crease
        "k": BRASS_HI,
        "K": BRASS_MID,
        "V": hex_rgb("#0a0818"),
    }
    cl, cr, ol, or_ = make_pair(
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBBbBBBCCCBB",
            "ABCBBBBBBBBCCCbB",
            "ABBDEEDDDDDDDDDD",
            "ABBDEEAAAAAAAAAA",
            "ABBDEEAFFFFFFFFA",
            "ABBDEEAgGGGGGGgA",
            "ABBDEEAGGGGGGGGA",
            "ABBDEEAHHHHHHHHA",
            "ABBDEEAGGGGGkCCA",
            "ABBDEEAgGGGGKCgA",
            "ABBDEEAHHHHHHHHA",
            "ABBDEEAGGGGGGGGA",
            "ABBDEEAgGGGGGGgA",
            "ABBDEEAHHHHHHHHA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBCCCBBBbBBBBBBA",
            "BbCCCBBBBBBBBCBA",
            "DDDDDDDDDDEEDBBA",
            "AAAAAAAAAAEEDBBA",
            "AFFFFFFFFAEEDBBA",
            "AgGGGGGGgAEEDBBA",
            "AGGGGGGGGAEEDBBA",
            "AHHHHHHHHAEEDBBA",
            "ACCkGGGGGAEEDBBA",
            "AgCKGGGGgAEEDBBA",
            "AHHHHHHHHAEEDBBA",
            "AGGGGGGGGAEEDBBA",
            "AgGGGGGGgAEEDBBA",
            "AHHHHHHHHAEEDBBA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBBbBBBCCCBB",
            "ABCBBBBBBBBCCCbB",
            "ABBDEEDDDDDDDDDD",
            "ABBDEEAAAAAAAAAA",
            "ABBDEEAAAAAAAAAA",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "AAAAAAAAAVVVVVVV",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBCCCBBBbBBBBBBA",
            "BbCCCBBBBBBBBCBA",
            "DDDDDDDDDDEEDBBA",
            "AAAAAAAAAAEEDBBA",
            "AAAAAAAAAAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAAAAAAAAA",
        ],
        space_pal,
    )
    out["space_door_closed_l"] = cl
    out["space_door_closed_r"] = cr
    out["space_door_open_l"] = ol
    out["space_door_open_r"] = or_

    # 4. REEF: Coral-stone cracks & speckles + vertical driftwood plank grain + antique brass knob
    reef_pal = {
        ".": (0, 0, 0, 0),
        "A": hex_rgb("#102238"),
        "B": hex_rgb("#96e2ee"),  # sunlit aqua stone
        "b": hex_rgb("#5cb8cc"),  # stone crack / mid
        "C": hex_rgb("#ff8876"),  # coral speckle
        "D": hex_rgb("#3c92b6"),  # lintel teal
        "E": hex_rgb("#1e547c"),  # hue-shifted deep ocean-indigo shadow
        "F": hex_rgb("#eeae80"),  # driftwood top bevel
        "G": hex_rgb("#b87652"),  # driftwood mid
        "g": hex_rgb("#9c5e42"),  # wood grain streak
        "H": hex_rgb("#784236"),  # plank gap / plum-umber shadow
        "k": BRASS_HI,
        "K": BRASS_MID,
        "V": hex_rgb("#0e1c30"),
    }
    cl, cr, ol, or_ = make_pair(
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBBbBBBBBBBB",
            "ABBCBBbBBBbBBBBB",
            "ABBDEEDDDDDDDDDD",
            "ABBDEEAAAAAAAAAA",
            "ABBDEEAFFFFFFFFA",
            "ABBDEEAGgGHGHgGA",
            "ABBDEEAGGGHGHGGA",
            "ABBBEEAGgGHGHgGA",
            "ABBDEEAGGGHGHkBA",
            "ABBDEEAGgGHGHKGA",
            "ABBDEEAGGGHGHGGA",
            "ABBDEEAGgGHGHgGA",
            "ABBDEEAGGGHGHGGA",
            "ABBDEEAHHHHHHHHA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBBBbBBBBBBA",
            "BBBBBbBBBbBBCBBA",
            "DDDDDDDDDDEEDBBA",
            "AAAAAAAAAAEEDBBA",
            "AFFFFFFFFAEEDBBA",
            "AgGHGHgGGAEEDBBA",
            "AGGHGHGGGAEEDBBA",
            "AgGHGHgGGAEEBBBA",
            "ABkHGHGGGAEEDBBA",
            "AGKHGHgGGAEEDBBA",
            "AGGHGHGGGAEEDBBA",
            "AgGHGHgGGAEEDBBA",
            "AGGHGHGGGAEEDBBA",
            "AHHHHHHHHAEEDBBA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBBbBBBBBBBB",
            "ABBCBBbBBBbBBBBB",
            "ABBDEEDDDDDDDDDD",
            "ABBDEEAAAAAAAAAA",
            "ABBDEEAAAAAAAAAA",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBBEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "ABBDEEAHAVVVVVVV",
            "AAAAAAAAAVVVVVVV",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBBBbBBBBBBA",
            "BBBBBbBBBbBBCBBA",
            "DDDDDDDDDDEEDBBA",
            "AAAAAAAAAAEEDBBA",
            "AAAAAAAAAAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEBBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAHAEEDBBA",
            "VVVVVVVAAAAAAAAA",
        ],
        reef_pal,
    )
    out["reef_door_closed_l"] = cl
    out["reef_door_closed_r"] = cr
    out["reef_door_open_l"] = ol
    out["reef_door_open_r"] = or_

    # 5. HAUNTED: Gothic stone cracks + moss speckle + riveted iron-strapped timber + brass/glyph lock
    haunted_pal = {
        ".": (0, 0, 0, 0),
        "A": hex_rgb("#120c1c"),
        "B": hex_rgb("#826ca2"),  # lit gothic stone
        "b": hex_rgb("#5e4a7c"),  # stone crack / shade
        "C": hex_rgb("#523e6c"),  # lintel violet-slate
        "D": hex_rgb("#322248"),  # hue-shifted deep plum stone shadow
        "E": hex_rgb("#96ee7a"),  # eerie crypt glyph
        "F": hex_rgb("#687a8e"),  # iron bar / rivet lit
        "f": hex_rgb("#485468"),  # iron bar shade
        "G": hex_rgb("#3c2a4e"),  # crypt wood door
        "g": hex_rgb("#4a365e"),  # wood slat highlight
        "H": hex_rgb("#24162e"),  # deep crypt shadow
        "m": hex_rgb("#4a7052"),  # subtle crypt moss speckle
        "k": BRASS_HI,
        "K": BRASS_MID,
        "V": hex_rgb("#0c0814"),
    }
    cl, cr, ol, or_ = make_pair(
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBbBBBBBBBBB",
            "ABBmBBBBBBbBBBBB",
            "ABBCDDCCCCCCCCCC",
            "ABBCDDAAAAAAAAAA",
            "ABBEDDAFFFFFFFFA",
            "ABBBDDAGgFGGfGGA",
            "ABBCDDAGAAAAAAAA",
            "ABBCDDAGgFGGfGGA",
            "ABBCDDAGGFGGfkGA",
            "ABBCDDAGgFGGFEKA",
            "ABBCDDAGGFGGfGGA",
            "ABBCDDAGgFGGfGGA",
            "ABBCDDAGGFGGfGGA",
            "ABBCDDAHHHHHHHHA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBBBBBbBBBBA",
            "BBBBBbBBBBBBmBBA",
            "CCCCCCCCCCDDCCBA",
            "AAAAAAAAAADDCBBA",
            "AFFFFFFFFADDEBBA",
            "AGGfGGFgGADDBBBA",
            "AAAAAAAAGADDCCBA",
            "AGGfGGFgGADDCCBA",
            "AGkfGGFGGADDCCBA",
            "AKEFGGFgGADDCCBA",
            "AGGfGGFGGADDCCBA",
            "AGGfGGFgGADDCCBA",
            "AGGfGGFGGADDCCBA",
            "AHHHHHHHHADDCCBA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "ABBBBBbBBBBBBBBB",
            "ABBmBBBBBBbBBBBB",
            "ABBCDDCCCCCCCCCC",
            "ABBCDDAAAAAAAAAA",
            "ABBEDDAAAAAAAAAA",
            "ABBBDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "ABBCDDAHAVVVVVVV",
            "AAAAAAAAAVVVVVVV",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBBBBBbBBBBA",
            "BBBBBbBBBBBBmBBA",
            "CCCCCCCCCCDDCCBA",
            "AAAAAAAAAADDCBBA",
            "AAAAAAAAAADDEBBA",
            "VVVVVVVAHADDBBBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAHADDCCBA",
            "VVVVVVVAAAAAAAAA",
        ],
        haunted_pal,
    )
    out["haunted_door_closed_l"] = cl
    out["haunted_door_closed_r"] = cr
    out["haunted_door_open_l"] = ol
    out["haunted_door_open_r"] = or_

    # 6. SKY: Cloud-marble stone seams + gilded wood grain panel + sky-gem & antique brass knob
    sky_pal = {
        ".": (0, 0, 0, 0),
        "A": hex_rgb("#2c3864"),  # cool slate-indigo ink
        "B": hex_rgb("#fafcff"),  # marble lit
        "b": hex_rgb("#e0ecfc"),  # marble carved seam
        "C": hex_rgb("#ffe88c"),  # gilded gold highlight
        "D": hex_rgb("#eab848"),  # gilded panel mid
        "d": hex_rgb("#d29c36"),  # wood slat grain
        "E": hex_rgb("#d4e4fa"),  # pillar mid
        "F": hex_rgb("#94b0e2"),  # hue-shifted periwinkle shadow
        "G": hex_rgb("#b07c28"),  # antique bronze bevel
        "H": hex_rgb("#78ceff"),  # sky gem
        "k": BRASS_HI,
        "V": hex_rgb("#4476bc"),  # sky doorway void
    }
    cl, cr, ol, or_ = make_pair(
        [
            "AAAAAAAAAAAAAAAA",
            "ABBCBBBBbBBBBBBB",
            "ABBBBBBBBBBBbBBB",
            "ABDDDDDDDDDDDDDD",
            "ABBEFFAAAAAAAAAA",
            "ABBEFFACCCCCCCCA",
            "ABBEFFADdDDDDdDA",
            "ABBEFFADDCCCCCDA",
            "ABBEFFADDCGGGCDA",
            "ABBEFFADdCGHGCkA",
            "ABBEFFADDCGGGCDA",
            "ABBEFFADdCGGGCdA",
            "ABBEFFADDCCCCCDA",
            "ABBEFFADDDDDDDDA",
            "ABBEFFAGGGGGGGGA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBBbBBBBCBBA",
            "BBBbBBBBBBBBBBBA",
            "DDDDDDDDDDDDDDBA",
            "AAAAAAAAAAFFEBBA",
            "ACCCCCCCCAAFFEBBA"[:16],
            "ADdDDDDdDAFFEBBA",
            "ADDCCCCCDAAFFEBBA"[:16],
            "ADCGGGCDAFFFEBBA"[:16],
            "AkCGHGCdDAFFEBBA",
            "ADCGGGCDDAFFEBBA",
            "AdCGGGCdDAFFEBBA",
            "ADDCCCCCDAAFFEBBA"[:16],
            "ADDDDDDDDAFFEBBA",
            "AGGGGGGGGAFFEBBA",
            "AAAAAAAAAAAAAAAA",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "ABBCBBBBbBBBBBBB",
            "ABBBBBBBBBBBbBBB",
            "ABDDDDDDDDDDDDDD",
            "ABBEFFAAAAAAAAAA",
            "ABBEFFAAAAAAAAAA",
            "ABBEFFAGHVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "ABBEFFAGAVVVVVVV",
            "AAAAAAAAAVVVVVVV",
        ],
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBBbBBBBCBBA",
            "BBBbBBBBBBBBBBBA",
            "DDDDDDDDDDDDDDBA",
            "AAAAAAAAAAFFEBBA",
            "AAAAAAAAAAFFEBBA",
            "VVVVVVVHGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAGAFFEBBA",
            "VVVVVVVAAAAAAAAA",
        ],
        sky_pal,
    )
    # Double-check sky closed_r rows cleanly (all exact 16 chars)
    cr = paint(
        16, 16,
        [
            "AAAAAAAAAAAAAAAA",
            "BBBBBBBbBBBBCBBA",
            "BBBbBBBBBBBBBBBA",
            "DDDDDDDDDDDDDDBA",
            "AAAAAAAAAAFFEBBA",
            "ACCCCCCCCAFFEBBA",
            "ADdDDDDdDAFFEBBA",
            "ADDCCCCCDAFFEBBA",
            "ADCGGGCDDAFFEBBA",
            "AkCGHGCdDAFFEBBA",
            "ADCGGGCDDAFFEBBA",
            "AdCGGGCdDAFFEBBA",
            "ADDCCCCCDAFFEBBA",
            "ADDDDDDDDAFFEBBA",
            "AGGGGGGGGAFFEBBA",
            "AAAAAAAAAAAAAAAA",
        ],
        sky_pal,
    )
    out["sky_door_closed_l"] = cl
    out["sky_door_closed_r"] = cr
    out["sky_door_open_l"] = ol
    out["sky_door_open_r"] = or_

    return out


def extrude_door_borders(atlas: Image.Image, frames_meta: dict) -> None:
    """
    Re-extrude the 1px border of every 16x16 door frame into its surrounding gutter pixel
    (top, bottom, left, right, and all 4 corners) so tiled door seams stay 100% seamless.
    """
    px = atlas.load()
    for name, info in frames_meta.items():
        r = info["frame"]
        x, y, w, h = r["x"], r["y"], r["w"], r["h"]
        # Top and bottom 1px edge
        for dx in range(w):
            px[x + dx, y - 1] = px[x + dx, y]
            px[x + dx, y + h] = px[x + dx, y + h - 1]
        # Left and right 1px edge
        for dy in range(h):
            px[x - 1, y + dy] = px[x, y + dy]
            px[x + w, y + dy] = px[x + w - 1, y + dy]
        # 4 corners
        px[x - 1, y - 1] = px[x, y]
        px[x + w, y - 1] = px[x + w - 1, y]
        px[x - 1, y + h] = px[x, y + h - 1]
        px[x + w, y + h] = px[x + w - 1, y + h - 1]


# ==============================================================================
# PREVIEW & VERIFICATION
# ==============================================================================

def frame_md5(img: Image.Image, rect: dict) -> str:
    crop = img.crop((rect["x"], rect["y"], rect["x"] + rect["w"], rect["y"] + rect["h"]))
    return hashlib.md5(crop.tobytes()).hexdigest()


def render_before_after_preview(
    pairs: list[tuple[str, Image.Image, Image.Image]],
    out_path: Path,
    scale: int = 4,
) -> None:
    """Render a clean 4x zoomed before | after comparison sheet."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cols = 6
    cell_w = 180
    cell_h = 116
    margin = 16
    rows = (len(pairs) + cols - 1) // cols
    canvas = Image.new("RGBA", (cols * cell_w + margin * 2, rows * cell_h + margin * 2 + 24), (24, 20, 34, 255))
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 6), "Dungeon Items, FX & Doors — 4x Before (left) vs After (right)", fill=(246, 224, 150, 255))

    for i, (label, before, after) in enumerate(pairs):
        col = i % cols
        row = i // cols
        ox = margin + col * cell_w
        oy = margin + 24 + row * cell_h
        draw.rectangle([ox, oy, ox + cell_w - 8, oy + cell_h - 8], fill=(38, 33, 52, 255), outline=(64, 56, 86, 255))
        draw.text((ox + 6, oy + 4), label[:24], fill=(220, 215, 236, 255))

        bw, bh = before.width * scale, before.height * scale
        aw, ah = after.width * scale, after.height * scale
        # Center inside two halves (max 24x4 = 96, scaled down ONLY if needed? Never: max item here is 24x24 -> 96x96!)
        b_up = before.resize((bw, bh), Image.Resampling.NEAREST)
        a_up = after.resize((aw, ah), Image.Resampling.NEAREST)
        # Place side by side; for 24x24 (96px wide), fit neatly or shrink cell? Let's make sure 24x4 fits!
        bx = ox + 6
        by = oy + 20 + max(0, (76 - bh) // 2)
        ax = ox + 8 + max(bw + 6, 76)
        ay = oy + 20 + max(0, (76 - ah) // 2)
        if ax + aw > ox + cell_w - 10:
            # For 24x24 spore cloud at 4x (96px), draw at 3x only if needed? No, prompt says 4x zoomed preview!
            pass
        canvas.alpha_composite(b_up, (bx, by))
        canvas.alpha_composite(a_up, (ax, ay))

    canvas.save(out_path)


def render_before_after_preview_exact(
    pairs: list[tuple[str, Image.Image, Image.Image]],
    out_path: Path,
    scale: int = 4,
) -> None:
    """Render a crisp 4x zoomed before/after comparison sheet with generous room for 24x24 sprites."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cols = 5
    cell_w = 230
    cell_h = 128
    margin = 16
    rows = (len(pairs) + cols - 1) // cols
    canvas = Image.new("RGBA", (cols * cell_w + margin * 2, rows * cell_h + margin * 2 + 28), (22, 18, 32, 255))
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 8), "Dungeon Items, FX & Doors — 4x Nearest-Neighbor Before (L) / After (R)", fill=(248, 224, 146, 255))

    for i, (label, before, after) in enumerate(pairs):
        col = i % cols
        row = i // cols
        ox = margin + col * cell_w
        oy = margin + 28 + row * cell_h
        draw.rectangle([ox, oy, ox + cell_w - 8, oy + cell_h - 8], fill=(38, 32, 52, 255), outline=(66, 56, 88, 255))
        draw.text((ox + 8, oy + 5), label[:28], fill=(228, 222, 242, 255))

        b_up = before.resize((before.width * scale, before.height * scale), Image.Resampling.NEAREST)
        a_up = after.resize((after.width * scale, after.height * scale), Image.Resampling.NEAREST)

        half_w = (cell_w - 24) // 2
        bx = ox + 8 + max(0, (half_w - b_up.width) // 2)
        by = oy + 22 + max(0, (cell_h - 32 - b_up.height) // 2)
        ax = ox + 12 + half_w + max(0, (half_w - a_up.width) // 2)
        ay = oy + 22 + max(0, (cell_h - 32 - a_up.height) // 2)

        # Subtle backdrop box behind each 4x sprite for silhouette & contrast inspection
        draw.rectangle([bx - 2, by - 2, bx + b_up.width + 1, by + b_up.height + 1], fill=(28, 24, 38, 255))
        draw.rectangle([ax - 2, ay - 2, ax + a_up.width + 1, ay + a_up.height + 1], fill=(28, 24, 38, 255))
        canvas.alpha_composite(b_up, (bx, by))
        canvas.alpha_composite(a_up, (ax, ay))

    canvas.save(out_path)


def main() -> None:
    d_png = DUNGEON_DIR / "dungeon_atlas.png"
    d_json_path = DUNGEON_DIR / "dungeon_atlas.json"
    fx_png = DUNGEON_DIR / "fx_atlas.png"
    fx_json_path = DUNGEON_DIR / "fx_atlas.json"
    doors_png = DUNGEON_DIR / "doors_atlas.png"
    doors_json_path = DUNGEON_DIR / "doors_atlas.json"

    d_json = json.loads(d_json_path.read_text())
    fx_json = json.loads(fx_json_path.read_text())
    doors_json = json.loads(doors_json_path.read_text())

    d_img = Image.open(d_png).convert("RGBA")
    fx_img = Image.open(fx_png).convert("RGBA")
    doors_img = Image.open(doors_png).convert("RGBA")

    assert d_img.size == (512, 236), f"Unexpected dungeon_atlas size: {d_img.size}"
    assert fx_img.size == (256, 40), f"Unexpected fx_atlas size: {fx_img.size}"
    assert doors_img.size == (80, 120), f"Unexpected doors_atlas size: {doors_img.size}"

    # Snapshot all untouched frames (especially hero_*) before editing
    hero_hashes_before = {
        k: frame_md5(d_img, v["frame"])
        for k, v in d_json["frames"].items()
        if k.startswith("hero_")
    }
    assert len(hero_hashes_before) > 0, "Expected hero_* frames in dungeon_atlas.json"

    # Load git HEAD images for clean before/after preview even across reruns
    d_orig = load_head_image("public/assets/dungeon/dungeon_atlas.png") or d_img.copy()
    fx_orig = load_head_image("public/assets/dungeon/fx_atlas.png") or fx_img.copy()
    doors_orig = load_head_image("public/assets/dungeon/doors_atlas.png") or doors_img.copy()

    # Apply updates
    d_updates = build_dungeon_updates()
    for name, sprite in d_updates.items():
        assert not name.startswith("hero_"), f"Refusing to touch {name}"
        replace_frame(d_img, d_json["frames"][name]["frame"], sprite)

    fx_updates = build_fx_updates()
    for name, sprite in fx_updates.items():
        replace_frame(fx_img, fx_json["frames"][name]["frame"], sprite)

    doors_updates = build_doors_updates()
    for name, sprite in doors_updates.items():
        replace_frame(doors_img, doors_json["frames"][name]["frame"], sprite)
    extrude_door_borders(doors_img, doors_json["frames"])

    # Programmatic verification before saving
    assert d_img.size == (512, 236), f"dungeon_atlas size changed: {d_img.size}"
    assert fx_img.size == (256, 40), f"fx_atlas size changed: {fx_img.size}"
    assert doors_img.size == (80, 120), f"doors_atlas size changed: {doors_img.size}"

    hero_hashes_after = {
        k: frame_md5(d_img, v["frame"])
        for k, v in d_json["frames"].items()
        if k.startswith("hero_")
    }
    assert hero_hashes_before == hero_hashes_after, "hero_* pixels were modified!"

    # Verify door border extrusion is exact on all 24 frames
    dpx = doors_img.load()
    for name, info in doors_json["frames"].items():
        r = info["frame"]
        x, y, w, h = r["x"], r["y"], r["w"], r["h"]
        for dx in range(w):
            assert dpx[x + dx, y - 1] == dpx[x + dx, y], f"{name} top gutter mismatch"
            assert dpx[x + dx, y + h] == dpx[x + dx, y + h - 1], f"{name} bottom gutter mismatch"
        for dy in range(h):
            assert dpx[x - 1, y + dy] == dpx[x, y + dy], f"{name} left gutter mismatch"
            assert dpx[x + w, y + dy] == dpx[x + w - 1, y + dy], f"{name} right gutter mismatch"
        assert dpx[x - 1, y - 1] == dpx[x, y]
        assert dpx[x + w, y - 1] == dpx[x + w - 1, y]
        assert dpx[x - 1, y + h] == dpx[x, y + h - 1]
        assert dpx[x + w, y + h] == dpx[x + w - 1, y + h - 1]

    # Save updated PNGs in-place
    d_img.save(d_png)
    fx_img.save(fx_png)
    doors_img.save(doors_png)

    # Build before/after preview pairs
    pairs: list[tuple[str, Image.Image, Image.Image]] = []
    for name in d_updates:
        r = d_json["frames"][name]["frame"]
        b = d_orig.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        a = d_img.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        pairs.append((f"D:{name}", b, a))
    for name in fx_updates:
        r = fx_json["frames"][name]["frame"]
        b = fx_orig.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        a = fx_img.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        pairs.append((f"FX:{name}", b, a))
    for name in doors_updates:
        r = doors_json["frames"][name]["frame"]
        b = doors_orig.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        a = doors_img.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        pairs.append((f"Door:{name}", b, a))

    render_before_after_preview_exact(pairs, PREVIEW_PATH, scale=4)
    print(
        f"Restyled {len(d_updates)} dungeon frames, {len(fx_updates)} fx frames, "
        f"{len(doors_updates)} door frames. Verified {len(hero_hashes_after)} hero_* frames unchanged. "
        f"Preview saved to {PREVIEW_PATH}"
    )


if __name__ == "__main__":
    main()
