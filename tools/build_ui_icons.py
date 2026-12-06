#!/usr/bin/env python3
"""
Handcrafted pure pixel-art PNG UI icons (zero SVGs) for Dungeonle:
  - public/assets/icons/gem.png             (16x16)
  - public/assets/icons/medal.png           (16x16)
  - public/assets/icons/streak.png          (16x16)
  - public/assets/icons/heart.png           (16x16)
  - public/assets/icons/home.png            (16x16)
  - public/assets/icons/dungeonle_crest.png (32x32)

All icons use unified #1c1221 obsidian-plum outlines, restricted hue-shifted ramps,
top-left directional lighting, and crisp binary alpha.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "public" / "assets" / "icons"
SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/ui_icons_preview.png"
)

Color = tuple[int, int, int, int]


def _rgba(hx: str) -> Color:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


PAL: dict[str, Color] = {
    ".": (0, 0, 0, 0),
    "#": _rgba("#1c1221"),
    "w": _rgba("#fff7e8"),
    # Cyan / gem tones
    "C": _rgba("#dcf9ff"),
    "c": _rgba("#7ce0f5"),
    "t": _rgba("#339bc4"),
    "T": _rgba("#1d5a8a"),
    # Gold / brass
    "y": _rgba("#fae88c"),
    "g": _rgba("#ebb63f"),
    "G": _rgba("#b57628"),
    "o": _rgba("#6e3922"),
    # Crimson / heart / ribbon / ember
    "p": _rgba("#ff9680"),
    "r": _rgba("#e23c3c"),
    "R": _rgba("#9e2230"),
    "X": _rgba("#5e1726"),
    # Orange flame
    "f": _rgba("#f58231"),
    "a": _rgba("#fcb941"),
    # Steel / stone
    "L": _rgba("#e6eef7"),
    "l": _rgba("#aebbd1"),
    "s": _rgba("#6d7994"),
    "S": _rgba("#3f445c"),
    # Warm brown wood/stone
    "d": _rgba("#8a5338"),
    "D": _rgba("#4e2c26"),
}


def paint(rows: list[str]) -> Image.Image:
    h = len(rows)
    w = len(rows[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        assert len(row) == w, f"Row {y} len {len(row)} != {w}"
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = PAL[ch]
    return im


GEM_16 = [
    "................",
    "......####......",
    "....##CCcc##....",
    "...#CCwwwccT#...",
    "..#CCwccctttT#..",
    "..#CccctttttT#..",
    "..#ccttCCtttT#..",
    "..#ctttcctttT#..",
    "...#tttttttT#...",
    "....#tttTTT#....",
    ".....#tTTT#.....",
    "......#TT#......",
    ".......##.......",
    "................",
    "................",
    "................",
]

MEDAL_16 = [
    "....########....",
    "...#rRR##RRr#...",
    "...#rRR##RRr#...",
    "....#RR##RR#....",
    ".....######.....",
    "....#yyggGG#....",
    "...#yyggggGG#...",
    "..#yygwyggGGo#..",
    "..#ygwwggGGGo#..",
    "..#ygggyggGGo#..",
    "..#gGGggGGooo#..",
    "...#gGGGGGGoo#..",
    "....#GGGGoo#....",
    ".....######.....",
    "................",
    "................",
]

STREAK_16 = [
    "................",
    ".......##.......",
    "......#w#.......",
    ".....#way#......",
    ".....#waay#.....",
    "....#faaaf#.....",
    "...#ffawaff#....",
    "..#rffwwaaff#...",
    "..#rrfaaaaff#...",
    "..#rffwaaaff#...",
    "...#rffwafr#....",
    "...#rrfffrR#....",
    "....#rRRRXX#....",
    ".....######.....",
    "................",
    "................",
]

HEART_16 = [
    "................",
    "................",
    "...###....###...",
    "..#prr#..#rrR#..",
    ".#pwrrr##rrrrR#.",
    ".#prrrrrrrrrRR#.",
    ".#rrrrrrrrrrRR#.",
    ".#rrrrrrRRRRRR#.",
    "..#rrrrrRRRRR#..",
    "...#rrrrRRRR#...",
    "....#rrrRRR#....",
    ".....#rRRR#.....",
    "......#RR#......",
    ".......##.......",
    "................",
    "................",
]

HOME_16 = [
    ".......##.......",
    "......#rr#......",
    ".....#prrR#.....",
    "....#prrrrR#....",
    "...#prrrrrrR#...",
    "..#prrrrrrrrR#..",
    ".##rrrrrrrrrr##.",
    ".#LllssssssSS#..",
    "..#lssGGGGssS#..",
    "..#lsGddGGSsS#..",
    "..#lsGdDdGSsS#..",
    "..#lsGdDdGSSs#..",
    "..#ssGddGGSSs#..",
    "..############..",
    "................",
    "................",
]

# Handcrafted 32x32 pixel crest: crossed blades behind riveted iron/gold shield & crown
CREST_32 = [
    "................................",
    "....##....................##....",
    "...#Lw#..................#sL#...",
    "...#Llw#......####......#slS#...",
    "....#Llw#...##yygg##...#slS#....",
    ".....#Llw#.#yggggGGg#.#slS#.....",
    "......#Llw##GGGGGGGG##slS#......",
    ".......#Llw#ygGGGGgy#slS#.......",
    "........###..######..###........",
    "......####yyggggggggGG####......",
    ".....#ygggLLLLlllllllsGGGGo#....",
    "....#ygLLllllllllllllssSGGo#....",
    "....#yLllssRRRRRRRssSSSGGo#.....",
    "....#yLlssRRpwrrrrRRsSSGGo#.....",
    "....#gLlssRRprrrrRRRsSSGGo#.....",
    "....#gLlssRRrrrrRRRRsSSGGo#.....",
    "....#gLlssRRRRRRRRRRsSSGGo#.....",
    "....#gLllsSSRRRRRRSSsSSGGo#.....",
    "....#gLllssSSRRRRSSsSSSGGo#.....",
    ".....#gLllssSSSSSSsSSSGGo#......",
    ".....#GllssSSsssSSSSSGGo#.......",
    "......#GllssSSSSSSSSGGo#........",
    ".......#GlssSSSSSSSGGo#.........",
    "........#GssSSSSSSGGo#..........",
    ".......#y##GSSssSSGo##..........",
    "......#yG#.#GGoGGGo#.#d#........",
    ".....#yG#...##GGo##...#dD#......",
    "....#dD#......###......#DD#.....",
    ".....##..................##.....",
    "................................",
    "................................",
    "................................",
]


def normalize_grid(rows: list[str], w: int, h: int) -> list[str]:
    out = []
    for r in rows[:h]:
        out.append((r + "." * w)[:w])
    while len(out) < h:
        out.append("." * w)
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    icons: list[tuple[str, Image.Image]] = [
        ("gem.png", paint(normalize_grid(GEM_16, 16, 16))),
        ("medal.png", paint(normalize_grid(MEDAL_16, 16, 16))),
        ("streak.png", paint(normalize_grid(STREAK_16, 16, 16))),
        ("heart.png", paint(normalize_grid(HEART_16, 16, 16))),
        ("home.png", paint(normalize_grid(HOME_16, 16, 16))),
        ("dungeonle_crest.png", paint(normalize_grid(CREST_32, 32, 32))),
    ]
    for name, im in icons:
        im.save(OUT_DIR / name)
        print(f"Wrote {OUT_DIR / name} ({im.size})")

    # 6x preview strip
    preview = Image.new("RGBA", (6 * 36 + 16, 44), (26, 20, 32, 255))
    x = 6
    for _name, im in icons:
        preview.alpha_composite(im, (x, 22 - im.height // 2))
        x += im.width + 10
    SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    preview.resize((preview.width * 5, preview.height * 5), Image.Resampling.NEAREST).save(SCRATCH_PREVIEW)
    print(f"Preview -> {SCRATCH_PREVIEW}")


if __name__ == "__main__":
    main()
