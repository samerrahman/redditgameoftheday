#!/usr/bin/env python3
"""
Builds 14 bespoke 16x16 pixel-art relic icons for Dungeonle:
  - public/assets/dungeon/relics_atlas.png (128x38, 7x2 grid, 2px margin, 18px stride)
  - public/assets/dungeon/relics_atlas.json
  - scratch/relics_preview.png (6x zoomed visual inspection grid)

Each relic has an unmistakable silhouette, unified #1c1221 obsidian-plum outline,
and hue-shifted top-left directional shading. Zero reused weapon/potion/barrel sprites.
"""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "public" / "assets" / "dungeon"
OUT_PNG = OUT_DIR / "relics_atlas.png"
OUT_JSON = OUT_DIR / "relics_atlas.json"
SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/relics_preview.png"
)

Color = tuple[int, int, int, int]


def _rgba(hx: str) -> Color:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


PAL: dict[str, Color] = {
    ".": (0, 0, 0, 0),
    "#": _rgba("#1c1221"),  # obsidian-plum outline
    "k": _rgba("#16101c"),  # deep cavity
    "w": _rgba("#fff6e3"),  # warm cream specular
    # Warm stone / steel
    "S": _rgba("#42465e"),
    "s": _rgba("#76829e"),
    "l": _rgba("#b5c2d9"),
    "L": _rgba("#e4ecf5"),
    # Antique gold / brass / bronze
    "o": _rgba("#6e3b24"),
    "G": _rgba("#ab692c"),
    "g": _rgba("#deb049"),
    "y": _rgba("#f7e38b"),
    # Ruby / crimson / ember
    "R": _rgba("#781f31"),
    "r": _rgba("#c9383f"),
    "f": _rgba("#eb7a3d"),
    "a": _rgba("#f5b951"),
    # Electric cyan / sky
    "B": _rgba("#244c7a"),
    "b": _rgba("#3882b8"),
    "c": _rgba("#67c8e8"),
    "C": _rgba("#ccf4ff"),
    # Violet / arcane
    "P": _rgba("#3e245c"),
    "p": _rgba("#77499c"),
    "v": _rgba("#b07ce0"),
    "V": _rgba("#e6ccff"),
    # Emerald / venom
    "E": _rgba("#1e4d3a"),
    "e": _rgba("#3f9458"),
    "m": _rgba("#86d479"),
    "M": _rgba("#d7f5be"),
    # Leather / earth
    "D": _rgba("#4a2c24"),
    "d": _rgba("#85523b"),
    "t": _rgba("#c48b62"),
}


def paint16(rows: list[str]) -> Image.Image:
    assert len(rows) == 16, f"Expected 16 rows, got {len(rows)}"
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        assert len(r) == 16, f"Row {y} length {len(r)} != 16: {r!r}"
        for x, ch in enumerate(r):
            if ch != ".":
                px[x, y] = PAL[ch]
    return im


RELIC_ART: list[tuple[str, list[str]]] = [
    # 0. Whetstone: beveled sharpening stone + silver gleam spark
    (
        "relic_whetstone",
        [
            "................",
            "...........w....",
            ".......###wCw...",
            "......#Llsw#....",
            ".....#LllssS#...",
            "....#LllsSSsS#..",
            "...#LllsSSsSS#..",
            "..#LlssSSsSS#...",
            ".#llssSSsSS#....",
            ".#lSSSsSS##.....",
            "..#SSSS##..w....",
            "..#SS##...wCw...",
            "...##......w....",
            "................",
            "................",
            "................",
        ],
    ),
    # 1. Heart Vessel: winged/golden chalice cradling a glowing ruby heart
    (
        "relic_vitality",
        [
            "................",
            "....###..###....",
            "...#frr##rrf#...",
            "..#fwrfrrrrRR#..",
            "..#rrrrrrrrRR#..",
            "...#rrrrrrRR#...",
            "...#g#rrrr#g#...",
            "..#gyg####gGg#..",
            "...###yggG###...",
            ".....#ygg#......",
            ".....#gGG#......",
            "....#ygGG#......",
            "...#yggggG#.....",
            "..##GGGGGG##....",
            "..##########....",
            "................",
        ],
    ),
    # 2. Ember Wake: iron fire-brazier spitting warm stacked pixel flames
    (
        "relic_ember_wake",
        [
            ".......#........",
            "......#w#.......",
            ".....#waw#......",
            "....#waaaw#.....",
            "....#affff#.....",
            "...#rafffrr#....",
            "...#rrfrrrR#....",
            "..##SSSSSSS##...",
            ".#lssssssssSS#..",
            "..#SrrfffrRS#...",
            "..#SSSSSSSSS#...",
            "...##SS#SS##....",
            "....#S#.#S#.....",
            "...#S#...#S#....",
            "...##.....##....",
            "................",
        ],
    ),
    # 3. Arc Conduit: ribbed copper Tesla coil crackling with electric cyan bolts
    (
        "relic_arc_conduit",
        [
            ".......##.......",
            "..#...#CC#...#..",
            ".#C#..#cb#..#c#.",
            "..#c##CbbC##b#..",
            "...#C##CC##c#...",
            "..##yggGGGo##...",
            "...#o#####o#....",
            "..##yggGGGo##...",
            "...#o#####o#....",
            "..##yggGGGo##...",
            ".#Cb#ggGGGo#bC#.",
            "..#.#gGGGGo#.#..",
            "....#gGGGo#.....",
            "...#lsssssS#....",
            "..##SSSSSSS##...",
            "................",
        ],
    ),
    # 4. Decoy Mine: spiked iron proximity mine with red beacon stud
    (
        "relic_decoy_mine",
        [
            ".......##.......",
            "......#rr#......",
            "..##..#fR#..##..",
            "..#l#.#SS#.#s#..",
            "...#l#lssS#S#...",
            "...#lsssSSSs#...",
            ".##lssswwsSSS##.",
            ".#lsSSskksSSSS#.",
            ".##sSSkrrkSSSS#.",
            "...#sSSkkSSSS#..",
            "...#SSSSSSSS#...",
            "..#S#SSSSSS#S#..",
            "..##..#SS#..##..",
            "......#SS#......",
            ".......##.......",
            "................",
        ],
    ),
    # 5. Rift Cleave: curved astral-violet crescent blade slicing through dark rift
    (
        "relic_rift_cleave",
        [
            ".........#####..",
            ".......##VVvvP#.",
            ".....##VVvvppP#.",
            "....#VVvvppP##..",
            "...#VVvvpP##....",
            "..#VVvvP##..w...",
            ".#VVvvP#...wVw..",
            ".#VvvP#.....w...",
            ".#vvpP#.........",
            ".#vpP#..........",
            "..#pPP##...##...",
            "...#PPPp###pP#..",
            "....###PPPP##...",
            ".......####.....",
            "................",
            "................",
        ],
    ),
    # 6. Vortex Slam: swirling cobalt-teal maelstrom inside heavy iron ring
    (
        "relic_vortex_slam",
        [
            "................",
            ".....######.....",
            "...##lssssS##...",
            "..#ls##CC###S#..",
            ".#ls#CcccbS##S#.",
            ".#s#Cc#bB#CcbS#.",
            ".#s#c#BkkB#CbS#.",
            ".#S#b#kwwk#b#S#.",
            ".#S#B#BkkB#b#S#.",
            ".#S#bC#bB#cC#S#.",
            ".#S##SCcbbc#sS#.",
            "..#S###CC##SS#..",
            "...##SSSSSS##...",
            ".....######.....",
            "................",
            "................",
        ],
    ),
    # 7. Mirror Guard: ornate silver-trimmed octagonal rune mirror with gleam
    (
        "relic_mirror_guard",
        [
            ".....######.....",
            "...##yggggG##...",
            "..#yg#Lllls#G#..",
            ".#yg#LLCClls#G#.",
            ".#g#LLCCcllsS#o#",
            ".#g#LCccllssS#o#",
            ".#g#lccllssSS#o#",
            ".#g#clllssSSS#o#",
            ".#g#llssSScCS#o#",
            ".#G#lssSScCSS#o#",
            ".#G#sSSSSSSs#Go#",
            "..#G#SSSSSs#Go#.",
            "...##GGGGGGoo##.",
            ".....##ggG##....",
            "....#yggggG#....",
            ".....######.....",
        ],
    ),
    # 8. Reaper Siphon: curved emerald-and-bone soul siphon flask / crescent
    (
        "relic_reaper_siphon",
        [
            ".......####.....",
            "......#gGG#.....",
            ".......#g#......",
            ".....##lss##....",
            "...##MmmeeEE##..",
            "..#MMmmmeeeeEE#.",
            ".#Mm##mmeeee#EE#",
            ".#m#..#emee#..#.",
            ".#m#...#ee#.....",
            "..#E#..#mE#.....",
            "...##..#me#.....",
            "......#mmEE#....",
            ".....#mmeeEE#...",
            ".....#EEEEEE#...",
            "......######....",
            "................",
        ],
    ),
    # 9. Volt Nova: radiant capacitor core with four lightning spokes
    (
        "relic_volt_nova",
        [
            ".......##.......",
            "......#CC#......",
            "..#...#cb#...#..",
            ".#C#..#yg#..#c#.",
            "..#c##yggG##b#..",
            "...#CygCCgGo#...",
            "##.#gCwwwwCo#.##",
            "#Cb#gCwCCwCo#bC#",
            "##.#GCwwwwCo#.##",
            "...#ogcCCgGo#...",
            "..#b##GGGo##c#..",
            ".#c#..#Go#..#C#.",
            "..#...#bC#...#..",
            "......#CC#......",
            ".......##.......",
            "................",
        ],
    ),
    # 10. Shatter Quake: cracked basalt-and-amber seismic monolith core
    (
        "relic_shatter_quake",
        [
            ".....######.....",
            "...##lssssS##...",
            "..#llsss#aSSS#..",
            ".#llss#a#fa#SS#.",
            ".#lss#a#fSS#SS#.",
            ".#ls#a#f#SSS#S#.",
            ".#lSS##a#SSSS##.",
            "..#SSSS#a#SSS#..",
            ".#ss##SS#af#S#..",
            ".#s#a#SSS#f#SS#.",
            "..#S#af#SS#f#S#.",
            "..#SS##afSS#S#..",
            "...#SSSS#fSSS#..",
            "....##SSSSS##...",
            "......#####.....",
            "................",
        ],
    ),
    # 11. Phantom Echo: twin offset spectral shadow wraith cloaks
    (
        "relic_phantom_echo",
        [
            ".......#####....",
            ".....##pvvvP#...",
            "....#pvvkkvvP#..",
            "....#pkVkVkkP#..",
            "....#pvkkkkvP#..",
            ".....##pvvP##...",
            "..#####p#pP#....",
            ".#VvvvpP##P#....",
            "#VvvvpppP#......",
            "#vvkkkkvpP#.....",
            "#vkCkkCkvp#.....",
            "#vkkkkkkvp#.....",
            "#vvppppvpP#.....",
            ".#vp#vp#P#......",
            "..#...#.........",
            "................",
        ],
    ),
    # 12. Golden Cleave: crowned stamped coin crest with radiant bevels
    (
        "relic_golden_cleave",
        [
            "....#..##..#....",
            "...#y##yg##g#...",
            "...#yyggggGG#...",
            "....########....",
            "..##yyggggGG##..",
            ".#yyg##gg##GGo#.",
            ".#yg#yygGGGo#o#.",
            ".#yg#ygwggGo#o#.",
            ".#yg#ygwggGo#o#.",
            ".#gg#ggGggGo#o#.",
            ".#gG#GGo#Goo#o#.",
            ".#GG##GGGG##oo#.",
            "..##GGGGGGoo##..",
            "....########....",
            "................",
            "................",
        ],
    ),
    # 13. Concussion: heavy flanged bronze impact star-mace crest with motion stars
    (
        "relic_concussion",
        [
            "..w..........w..",
            ".waw...##...wsw.",
            "..w...#yg#...w..",
            "..##..#gG#..##..",
            ".#yg##gGGg##Go#.",
            "..#ggGGGGGGGo#..",
            ".#ygGGyggGGoGG#.",
            "#ygGGgGGGGGoGGo#",
            ".#gGGgGGGGGoGG#.",
            "..#GGGGGGGGGo#..",
            ".#Go##GooG##oo#.",
            "..##..#oo#..##..",
            "......#dd#......",
            ".....#dDD#......",
            ".....#DDD#......",
            "......###.......",
        ],
    ),
]


def main() -> None:
    cols = 7
    rows = 2
    pad = 2
    stride = 18
    atlas_w = pad + cols * stride  # 128
    atlas_h = pad + rows * stride  # 38
    atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
    frames_meta: dict[str, dict] = {}
    rendered: list[tuple[str, Image.Image]] = []

    for idx, (name, grid) in enumerate(RELIC_ART):
        im = paint16(grid)
        col = idx % cols
        row = idx // cols
        x = pad + col * stride
        y = pad + row * stride
        atlas.alpha_composite(im, (x, y))
        frames_meta[name] = {
            "frame": {"x": x, "y": y, "w": 16, "h": 16},
            "rotated": False,
            "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": 16, "h": 16},
            "sourceSize": {"w": 16, "h": 16},
        }
        rendered.append((name, im))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT_PNG)
    OUT_JSON.write_text(
        json.dumps(
            {
                "frames": frames_meta,
                "meta": {
                    "app": "dungeonle-relics-builder",
                    "version": "1.0",
                    "image": "relics_atlas.png",
                    "format": "RGBA8888",
                    "size": {"w": atlas_w, "h": atlas_h},
                    "scale": "1",
                },
            },
            indent=2,
        )
        + "\n"
    )

    cell = 20
    preview = Image.new("RGBA", (cols * cell, rows * cell), (28, 22, 34, 255))
    for idx, (_name, im) in enumerate(rendered):
        col = idx % cols
        row = idx // cols
        bg = (36, 29, 44, 255) if (col + row) % 2 == 0 else (26, 20, 32, 255)
        tile = Image.new("RGBA", (cell, cell), bg)
        tile.alpha_composite(im, (2, 2))
        preview.alpha_composite(tile, (col * cell, row * cell))

    SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    preview.resize((preview.width * 6, preview.height * 6), Image.Resampling.NEAREST).save(SCRATCH_PREVIEW)
    print(f"Wrote {OUT_PNG} ({atlas_w}x{atlas_h}) + {OUT_JSON} ({len(rendered)} relics)")
    print(f"Preview -> {SCRATCH_PREVIEW}")


if __name__ == "__main__":
    main()
