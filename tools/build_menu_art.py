#!/usr/bin/env python3
"""
Handcrafted pixel-by-pixel Main Menu artwork for Dungeonle:
  - public/assets/ui/menu_logo.png        (192x44 native px: emblem + carved DUNGEONLE nameplate)
  - public/assets/ui/menu_backdrop.png    (320x180 native px: dungeon gatehouse vista, zero radial glow)
  - public/assets/ui/menu_panel_frame.png (48x48 native px: 9-slice carved stone + riveted brass frame)
  - scratch/menu_art_preview.png          (inspection composite)

Follows a cohesive Obsidian Torchlight palette, #1c1221 outlines, hue-shifted shading,
and strictly pixel-by-pixel placement (zero anti-aliasing, zero smooth gradients).
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "public" / "assets" / "ui"
SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/menu_art_preview.png"
)

Color = tuple[int, int, int, int]


def _rgba(hx: str) -> Color:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


# Unified Obsidian Torchlight Menu Palette (16 core colors + flame/moss accents)
INK = _rgba("#120d14")
OUTLINE = _rgba("#1c1221")
STONE_DEEP = _rgba("#18111d")
STONE_DARK = _rgba("#241b2c")
STONE_MID = _rgba("#33273d")
STONE_LIT = _rgba("#493a56")
STONE_RIM = _rgba("#685678")
MOSS_DARK = _rgba("#273d31")
MOSS_MID = _rgba("#3e5e46")
GOLD_SHADE = _rgba("#7d4423")
GOLD_MID = _rgba("#c98830")
GOLD_LIT = _rgba("#f0c24d")
CREAM = _rgba("#fff3d1")
CRIMSON_DARK = _rgba("#5c1c28")
CRIMSON_MID = _rgba("#962d36")
CRIMSON_LIT = _rgba("#c94c48")
STEEL_DARK = _rgba("#47516b")
STEEL_MID = _rgba("#8694b0")
STEEL_LIT = _rgba("#dbe5f0")
EMBER_RED = _rgba("#b8332c")
EMBER_ORANGE = _rgba("#eb7a34")
COBWEB = _rgba("#5c526b")


# ---------------------------------------------------------------------------
# 1. Carved DUNGEONLE Pixel Logo (192 x 44)
# ---------------------------------------------------------------------------

GLYPHS: dict[str, list[str]] = {
    "D": [
        "1111111..",
        "12222221.",
        "121...121",
        "131...131",
        "131...131",
        "131...131",
        "141...141",
        "141...141",
        "144...441",
        "14444441.",
        "1111111..",
    ],
    "U": [
        "121...121",
        "121...121",
        "121...121",
        "131...131",
        "131...131",
        "131...131",
        "141...141",
        "141...141",
        "144111441",
        ".1444441.",
        "..11111..",
    ],
    "N": [
        "121...121",
        "1221..121",
        "1231..121",
        "13321.131",
        "13131.131",
        "131231131",
        "141.32431",
        "141..4441",
        "141...441",
        "141...141",
        "111...111",
    ],
    "G": [
        "..111111.",
        ".1222221.",
        "1231111..",
        "121......",
        "131..1111",
        "131..1221",
        "131...131",
        "141...141",
        "144111441",
        ".1444441.",
        "..11111..",
    ],
    "E": [
        "11111111.",
        "12222221.",
        "1211111..",
        "131......",
        "132221...",
        "133331...",
        "14111....",
        "141......",
        "14411111.",
        "14444441.",
        "11111111.",
    ],
    "O": [
        "..11111..",
        ".1222221.",
        "123111221",
        "121...121",
        "131...131",
        "131...131",
        "141...141",
        "141...141",
        "144111441",
        ".1444441.",
        "..11111..",
    ],
    "L": [
        "121......",
        "121......",
        "121......",
        "131......",
        "131......",
        "131......",
        "141......",
        "141......",
        "14411111.",
        "14444441.",
        "11111111.",
    ],
}

SHIELD_36 = [
    "...##....................##.....",
    "..#Lw#..................#sL#....",
    "..#Llw#......####......#slS#....",
    "...#Llw#...##ygGG##...#slS#.....",
    "....#Llw#.#yggggGGg#.#slS#......",
    ".....#Llw##GGGGGGGG##slS#.......",
    "......#Llw#ygGGGGgy#slS#........",
    ".......###..######..###.........",
    ".....####yyggggggggGG####.......",
    "....#ygggLLLLlllllllsGGGGo#.....",
    "...#ygLLllllllllllllssSGGo#.....",
    "...#yLllssRRRRRRRssSSSGGo#......",
    "...#yLlssRRpwrrrrRRsSSGGo#......",
    "...#gLlssRRprrrrRRRsSSGGo#......",
    "...#gLlssRRrrrrRRRRsSSGGo#......",
    "...#gLlssRRRRRRRRRRsSSGGo#......",
    "...#gLllsSSRRRRRRSSsSSGGo#......",
    "...#gLllssSSRRRRSSsSSSGGo#......",
    "....#gLllssSSSSSSsSSSGGo#.......",
    "....#GllssSSsssSSSSSGGo#........",
    ".....#GllssSSSSSSSSGGo#.........",
    "......#GlssSSSSSSSGGo#..........",
    ".......#GssSSSSSSGGo#...........",
    "......#y##GSSssSSGo##...........",
    ".....#yG#.#GGoGGGo#.#d#.........",
    "....#yG#...##GGo##...#dD#.......",
    "...#dD#......###......#DD#......",
    "....##..................##......",
]


def build_menu_logo() -> Image.Image:
    w, h = 192, 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()

    # Right stone & iron banner plaque (x=28..190, y=6..33)
    bx0, by0, bx1, by1 = 28, 6, 190, 33
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            # 2px notched pixel corners on right side
            if (x >= bx1 - 1 and (y == by0 or y == by1)):
                continue
            if y == by0 or y == by1 or x == bx1 or (x == bx1 - 1 and y in (by0 + 1, by1 - 1)):
                px[x, y] = INK
            elif y == by0 + 1 or y == by0 + 2:
                px[x, y] = STONE_RIM if y == by0 + 1 else STONE_LIT
            elif y == by1 - 1 or y == by1 - 2:
                px[x, y] = STONE_DEEP if y == by1 - 1 else STONE_DARK
            elif x >= bx1 - 2:
                px[x, y] = STONE_DARK
            else:
                px[x, y] = CRIMSON_DARK

    # Subtle brick joint notches inside plaque
    for cx in (64, 108, 152):
        px[cx, by0 + 3] = INK
        px[cx, by0 + 4] = STONE_DEEP
        px[cx, by1 - 3] = INK
    for y in range(by0 + 3, by1 - 2):
        px[bx0 + 3, y] = CRIMSON_MID if y < by0 + 10 else CRIMSON_DARK
    # Inner horizontal gold pin-line inside top/bottom of nameplate
    for x in range(bx0 + 4, bx1 - 4):
        px[x, by0 + 3] = GOLD_SHADE
        px[x, by1 - 3] = GOLD_SHADE

    # Right corner iron rivets
    for ry in (by0 + 4, by1 - 4):
        px[bx1 - 5, ry] = GOLD_LIT
        px[bx1 - 4, ry] = GOLD_MID
        px[bx1 - 5, ry + 1] = GOLD_SHADE
        px[bx1 - 4, ry + 1] = INK

    # Render bold carved "DUNGEONLE" glyphs centered inside plaque
    word = "DUNGEONLE"
    glyph_w = 9
    spacing = 5
    start_x = 50
    start_y = 14

    tone_map = {
        "1": CREAM,
        "2": CREAM,
        "3": GOLD_LIT,
        "4": GOLD_MID,
    }
    # Pass 1: 1px outline & 2px drop shadow behind letters
    for idx, ch in enumerate(word):
        gx = start_x + idx * (glyph_w + spacing)
        rows = GLYPHS[ch]
        for gy, row in enumerate(rows):
            for rx, cell in enumerate(row):
                if cell in ("1", "2", "3", "4"):
                    for dx in range(-1, 3):
                        for dy in range(-1, 3):
                            tx, ty = gx + rx + dx, start_y + gy + dy
                            if 0 <= tx < w and 0 <= ty < h:
                                px[tx, ty] = INK
    # Pass 2: Crisp beveled antique-gold glyphs
    for idx, ch in enumerate(word):
        gx = start_x + idx * (glyph_w + spacing)
        rows = GLYPHS[ch]
        for gy, row in enumerate(rows):
            for rx, cell in enumerate(row):
                if cell in ("1", "2", "3", "4"):
                    # Top row cream specular, middle gold, bottom bronze bevel
                    if gy <= 1:
                        col = CREAM
                    elif gy <= 4:
                        col = GOLD_LIT
                    elif gy <= 7:
                        col = GOLD_MID
                    else:
                        col = GOLD_SHADE
                    px[gx + rx, start_y + gy] = col

    # Composite left shield-and-blades crest cleanly overlapping left plaque edge
    shield_map = {
        ".": (0, 0, 0, 0),
        "#": INK,
        "w": CREAM,
        "L": STEEL_LIT,
        "l": STEEL_MID,
        "s": STEEL_MID,
        "S": STEEL_DARK,
        "y": CREAM,
        "g": GOLD_LIT,
        "G": GOLD_MID,
        "o": GOLD_SHADE,
        "p": _rgba("#ff9680"),
        "r": CRIMSON_LIT,
        "R": CRIMSON_MID,
        "d": _rgba("#8a5338"),
        "D": _rgba("#4e2c26"),
    }
    sx0, sy0 = 2, 6
    for y, row in enumerate(SHIELD_36):
        for x, ch in enumerate(row):
            if ch != "." and 0 <= sx0 + x < w and 0 <= sy0 + y < h:
                px[sx0 + x, sy0 + y] = shield_map[ch]

    return im


# ---------------------------------------------------------------------------
# 2. Handcrafted Dungeon Gatehouse Backdrop (320 x 180)
# ---------------------------------------------------------------------------

def _hash2(x: int, y: int) -> int:
    n = (x * 374761393 + y * 668265263) ^ 0x5BF03635
    n = (n ^ (n >> 13)) * 1274126177
    return (n ^ (n >> 16)) & 0xFFFF


def draw_rect(px, w: int, h: int, x0: int, y0: int, x1: int, y1: int, col: Color) -> None:
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            px[x, y] = col


def build_menu_backdrop() -> Image.Image:
    w, h = 320, 180
    im = Image.new("RGBA", (w, h), INK)
    px = im.load()

    # 1. Staggered dungeon ashlar brickwork across whole wall (rows 0..146)
    brick_h = 12
    brick_w = 24
    for row_idx in range(0, 13):
        by0 = row_idx * brick_h
        by1 = min(145, by0 + brick_h - 1)
        offset = (brick_w // 2) if (row_idx % 2 == 1) else 0
        for col_idx in range(-1, 15):
            bx0 = col_idx * brick_w + offset
            bx1 = bx0 + brick_w - 1
            seed = _hash2(col_idx + 17, row_idx + 31)
            # Choose brick tone from 3 muted plum-slate values (darker near bottom/edges)
            dist_edge = min(row_idx, 12 - row_idx)
            if seed % 7 == 0:
                fill, top_bevel, bot_bevel = STONE_DARK, STONE_MID, STONE_DEEP
            elif seed % 5 == 0 and dist_edge >= 2:
                fill, top_bevel, bot_bevel = STONE_LIT, STONE_RIM, STONE_DARK
            else:
                fill, top_bevel, bot_bevel = STONE_MID, STONE_LIT, STONE_DARK

            for y in range(by0, by1 + 1):
                for x in range(max(0, bx0), min(w, bx1 + 1)):
                    if y == by0 or x == bx0 or y == by1:
                        px[x, y] = INK
                    elif y == by0 + 1 or (x == bx0 + 1 and y < by1 - 1):
                        px[x, y] = top_bevel
                    elif y == by1 - 1:
                        px[x, y] = bot_bevel
                    else:
                        px[x, y] = fill

            # Asymmetric pixel-by-pixel mortar cracks & moss flecks on select bricks
            if seed % 4 == 1 and 4 <= bx0 <= w - 16 and by0 >= 12:
                cx = bx0 + 5 + (seed % 10)
                cy = by0 + 3
                for k in range(4):
                    if 0 <= cx + (k // 2) < w and cy + k < by1:
                        px[cx + (k // 2), cy + k] = INK
            if seed % 9 == 2 and bx0 >= 0 and bx1 < w and by0 >= 24:
                mx = bx0 + 2 + (seed % 8)
                my = by1 - 2
                draw_rect(px, w, h, mx, my - 1, mx + 3, my, MOSS_DARK)
                px[mx + 1, my - 1] = MOSS_MID

    # 2. Twin rust-crimson tattered wall banners (flanking outer walls, x=18..40 & x=280..302)
    for bx in (18, 280):
        # Iron rod + brackets
        draw_rect(px, w, h, bx - 3, 22, bx + 24, 24, STEEL_DARK)
        draw_rect(px, w, h, bx - 3, 22, bx + 24, 22, STEEL_LIT)
        draw_rect(px, w, h, bx - 2, 21, bx, 25, GOLD_MID)
        draw_rect(px, w, h, bx + 21, 21, bx + 23, 25, GOLD_MID)
        # Banner body + shadow + center emblem stripe
        for y in range(25, 92):
            for x in range(bx, bx + 22):
                # Swallowtail notches at bottom
                dist_edge = min(x - bx, bx + 21 - x)
                cut = 86 + (dist_edge // 2)
                if y > cut:
                    continue
                if x == bx or x == bx + 21 or y == cut:
                    px[x, y] = INK
                elif x <= bx + 3:
                    px[x, y] = CRIMSON_LIT
                elif x >= bx + 18:
                    px[x, y] = CRIMSON_DARK
                elif x in (bx + 10, bx + 11) and 34 <= y <= 72:
                    px[x, y] = GOLD_MID
                else:
                    px[x, y] = CRIMSON_MID
        # Diamond crest in middle of banner
        cx, cy = bx + 11, 46
        for dy in range(-5, 6):
            span = 5 - abs(dy)
            for dx in range(-span, span + 1):
                col = GOLD_LIT if dx + dy <= 0 else GOLD_SHADE
                if abs(dx) == span:
                    col = INK
                px[cx + dx, cy + dy] = col

    # 3. Heavy Carved Stone Pillars framing the central gate (x=66..92 and x=228..254)
    for is_right, px0 in ((False, 66), (True, 228)):
        px1 = px0 + 26
        # Pillar cap + plinth
        draw_rect(px, w, h, px0 - 3, 10, px1 + 3, 22, INK)
        draw_rect(px, w, h, px0 - 2, 11, px1 + 2, 20, STONE_LIT)
        draw_rect(px, w, h, px0 - 2, 11, px1 + 2, 12, STONE_RIM)
        draw_rect(px, w, h, px0 - 2, 19, px1 + 2, 20, STONE_DARK)
        # Fluted vertical shaft
        for y in range(23, 140):
            for x in range(px0, px1 + 1):
                if x == px0 or x == px1:
                    px[x, y] = INK
                elif x <= px0 + 3:
                    px[x, y] = STONE_RIM if not is_right else STONE_LIT
                elif x >= px1 - 4:
                    px[x, y] = STONE_DEEP
                elif (x - px0) % 6 == 0:
                    px[x, y] = STONE_DARK
                else:
                    px[x, y] = STONE_MID
        # Horizontal stone bands + moss chips
        for band_y in (62, 104):
            draw_rect(px, w, h, px0, band_y, px1, band_y + 3, INK)
            draw_rect(px, w, h, px0 + 1, band_y + 1, px1 - 1, band_y + 2, STONE_LIT)
        # Pillar base block
        draw_rect(px, w, h, px0 - 3, 138, px1 + 3, 148, INK)
        draw_rect(px, w, h, px0 - 2, 139, px1 + 2, 147, STONE_MID)
        draw_rect(px, w, h, px0 - 2, 139, px1 + 2, 140, STONE_RIM)

    # 4. Grand Vaulted Archway (x=94..226, y=10..146)
    arch_cx = 160
    outer_r = 66
    inner_r = 52
    for y in range(10, 146):
        for x in range(92, 229):
            dy = max(0, 76 - y)
            dx = x - arch_cx
            d2 = dx * dx + dy * dy
            if d2 <= inner_r * inner_r:
                # Deep Vault Interior: pitch-black + iron portcullis bars near top
                is_bar = (y <= 78 and abs(dx) % 14 in (0, 1)) or (y in (52, 70) and y <= 78)
                px[x, y] = STEEL_DARK if is_bar else (STONE_DEEP if abs(dx) > inner_r - 5 else _rgba("#0b070e"))
            elif d2 <= outer_r * outer_r:
                # Voussoir stone arch ring
                border = d2 >= (outer_r - 2) * (outer_r - 2) or d2 <= (inner_r + 2) * (inner_r + 2)
                is_keystone_seam = abs(dx) in (7,) and y < 26
                if border or is_keystone_seam:
                    px[x, y] = INK
                else:
                    # Subtle wedge highlight top-left
                    px[x, y] = STONE_RIM if (dx + dy * 0.4 < -12) else STONE_LIT if dy > 24 else STONE_MID

    # 5. Twin Pixel-Art Wall Torches with crisp stepped flames (mounted on pillars!)
    # Pure pixel art: NO blur/radial halo — just crisp stepped warm stone brick edge accents!
    for tx in (79, 241):
        ty = 72
        # Wrought-iron sconce bracket
        draw_rect(px, w, h, tx - 3, ty, tx + 3, ty + 11, INK)
        draw_rect(px, w, h, tx - 2, ty + 1, tx + 2, ty + 3, STEEL_MID)
        draw_rect(px, w, h, tx - 1, ty + 4, tx + 1, ty + 10, STEEL_DARK)
        # Pixel flame (9px wide x 12px tall, crisp stepped layers)
        flame_rows = [
            "....#....",
            "...#C#...",
            "..#CYC#..",
            "..#YOY#..",
            ".#OYCYO#.",
            ".#OROYO#.",
            "#RORRROR#",
            "#RRRRRRR#",
            ".#R#R#R#.",
        ]
        fmap = {"#": INK, "C": CREAM, "Y": GOLD_LIT, "O": EMBER_ORANGE, "R": EMBER_RED}
        fy0 = ty - 9
        fx0 = tx - 4
        for fy, frow in enumerate(flame_rows):
            for fx, ch in enumerate(frow):
                if ch != ".":
                    px[fx0 + fx, fy0 + fy] = fmap[ch]
        # Crisp 1px warm ember catchlights on nearby stone pillar bevels (zero smooth gradient!)
        for kx, ky, kcol in (
            (tx - 10, ty - 2, GOLD_MID),
            (tx - 10, ty - 1, GOLD_SHADE),
            (tx + 10, ty - 2, GOLD_SHADE),
            (tx - 1, ty - 11, GOLD_SHADE),
        ):
            if 0 <= kx < w and 0 <= ky < h and px[kx, ky] != INK:
                px[kx, ky] = kcol

    # 6. Flagstone Threshold Floor & Descending Stone Steps (y=146..179)
    for y in range(146, 180):
        for x in range(0, w):
            step_row = (y - 146) // 9
            step_y = (y - 146) % 9
            in_door = 94 - step_row * 6 <= x <= 226 + step_row * 6
            if step_y == 0:
                px[x, y] = INK
            elif step_y == 1:
                px[x, y] = STONE_RIM if in_door else STONE_LIT
            elif step_y >= 7:
                px[x, y] = STONE_DEEP
            else:
                seam = (x + step_row * 16) % 32 == 0
                px[x, y] = INK if seam else (STONE_LIT if in_door else STONE_DARK)

    # 7. Subtle pixel cobwebs tucked strictly in top outer masonry corners
    for corner in (0, 1):
        for k in range(16):
            x = k if corner == 0 else w - 1 - k
            x_half = (k // 2) if corner == 0 else (w - 1 - (k // 2))
            px[x, k // 2] = COBWEB
            px[x_half, k] = COBWEB
            if k % 5 == 0 and k > 0:
                px[x, 2 + k // 3] = COBWEB

    return im


# ---------------------------------------------------------------------------
# 3. 9-Slice Carved Stone Panel Frame (48 x 48, 12px border)
# ---------------------------------------------------------------------------

def build_panel_frame() -> Image.Image:
    s = 48
    im = Image.new("RGBA", (s, s), STONE_DARK)
    px = im.load()
    for y in range(s):
        for x in range(s):
            # 2px notched pixel corners
            if (x in (0, 1, s - 2, s - 1) and y in (0, s - 1)) or (
                x in (0, s - 1) and y in (1, s - 2)
            ):
                px[x, y] = (0, 0, 0, 0)
                continue
            # Outer 2px ink contour around notched corner
            is_outer = (
                x == 0 or x == s - 1 or y == 0 or y == s - 1
                or (x in (1, s - 2) and y in (1, s - 2))
                or (x in (2, s - 3) and y in (1, s - 2))
                or (x in (1, s - 2) and y in (2, s - 3))
            )
            if is_outer:
                px[x, y] = INK
            elif x <= 2 or y <= 2:
                px[x, y] = STONE_RIM
            elif x >= s - 3 or y >= s - 3:
                px[x, y] = STONE_DEEP
            elif x <= 5 or y <= 5 or x >= s - 6 or y >= s - 6:
                px[x, y] = STONE_MID
            elif x == 6 or y == 6 or x == s - 7 or y == s - 7:
                px[x, y] = INK
            elif x == 7 or y == 7:
                px[x, y] = GOLD_SHADE
            elif x == s - 8 or y == s - 8:
                px[x, y] = GOLD_SHADE
            elif x == 8 or y == 8 or x == s - 9 or y == s - 9:
                px[x, y] = INK
            else:
                px[x, y] = _rgba("#201724")

    # Brass corner rivet brackets (top-left, top-right, bottom-left, bottom-right)
    for cx, cy in ((3, 3), (s - 6, 3), (3, s - 6), (s - 6, s - 6)):
        draw_rect(px, s, s, cx, cy, cx + 2, cy + 2, GOLD_MID)
        px[cx, cy] = CREAM if cx < 10 and cy < 10 else GOLD_LIT
        px[cx + 2, cy + 2] = GOLD_SHADE

    return im


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    logo = build_menu_logo()
    backdrop = build_menu_backdrop()
    panel = build_panel_frame()

    logo.save(OUT_DIR / "menu_logo.png")
    backdrop.save(OUT_DIR / "menu_backdrop.png")
    panel.save(OUT_DIR / "menu_panel_frame.png")

    # Inspection sheet: backdrop on left/top + 2x logo + 3x panel frame
    pw = max(backdrop.width * 2, 640)
    ph = backdrop.height * 2 + 120
    sheet = Image.new("RGBA", (pw, ph), (18, 13, 20, 255))
    sheet.alpha_composite(backdrop.resize((backdrop.width * 2, backdrop.height * 2), Image.Resampling.NEAREST), (0, 0))
    sheet.alpha_composite(logo.resize((logo.width * 2, logo.height * 2), Image.Resampling.NEAREST), (16, backdrop.height * 2 + 16))
    sheet.alpha_composite(panel.resize((panel.width * 2, panel.height * 2), Image.Resampling.NEAREST), (420, backdrop.height * 2 + 12))

    SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(SCRATCH_PREVIEW)
    print(f"Wrote menu_logo.png {logo.size}, menu_backdrop.png {backdrop.size}, menu_panel_frame.png {panel.size}")
    print(f"Preview -> {SCRATCH_PREVIEW}")


if __name__ == "__main__":
    main()
