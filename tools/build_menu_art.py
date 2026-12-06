#!/usr/bin/env python3
"""
Handcrafted pixel-by-pixel Main Menu artwork for Dungeonle:
  - public/assets/ui/menu_logo.png        (208x48 native px: ruby shield crest + forged DUNGEONLE nameplate)
  - public/assets/ui/menu_backdrop.png    (320x180 native px: deep-plum iron & brass dungeon gatehouse)
  - public/assets/ui/menu_panel_frame.png (48x48 native px: 9-slice dark-iron & riveted-brass frame)
  - scratch/menu_art_preview.png          (inspection composite)

Follows a cohesive Dark-Iron / Deep-Plum / Burnished-Brass / Ruby-Crimson palette,
crisp #120a14 outlines, hue-shifted ramps, Bayer dithering where needed, and strictly
pixel-by-pixel placement (zero anti-aliasing, zero smooth gradients).
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "public" / "assets" / "ui"
SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/9053eff6-a3d7-45e1-ba69-25fdfecb07be/scratch/menu_art_preview.png"
)

Color = tuple[int, int, int, int]
TRANSPARENT: Color = (0, 0, 0, 0)


def _rgba(hx: str) -> Color:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


# ---------------------------------------------------------------------------
# Unified Dark-Iron, Deep-Plum, Burnished-Brass & Ruby-Crimson Palette
# ---------------------------------------------------------------------------
INK = _rgba("#120a14")
VOID = _rgba("#09050c")

# Deep-plum forged iron / dungeon stone ramp (hue-shifted warm->cool->deep plum)
IRON_DEEP = _rgba("#180f1f")
IRON_DARK = _rgba("#24172e")
IRON_MID = _rgba("#332240")
IRON_LIT = _rgba("#483359")
IRON_RIM = _rgba("#634a75")

# Warm torchlit masonry ramp (for crisp stepped light near wall torches)
WARM_STONE_DARK = _rgba("#361d2b")
WARM_STONE_MID = _rgba("#4f2832")
WARM_STONE_LIT = _rgba("#733b37")
WARM_STONE_RIM = _rgba("#a35c3b")

# Burnished brass & carved antique gold ramp
BRONZE_DARK = _rgba("#5c271c")
GOLD_SHADE = _rgba("#8a4621")
GOLD_MID = _rgba("#c97e28")
GOLD_LIT = _rgba("#f0b83d")
GOLD_BRIGHT = _rgba("#ffd966")
CREAM = _rgba("#fff4d2")

# Deep crimson-plum velvet & faceted ruby ramp
PLUM_WINE = _rgba("#2a0e18")
CRIMSON_DEEP = _rgba("#401422")
CRIMSON_DARK = _rgba("#571a2b")
CRIMSON_MID = _rgba("#822234")
CRIMSON_LIT = _rgba("#b83542")
RUBY_GLOW = _rgba("#e65c55")
RUBY_SPEC = _rgba("#ffc2b3")

# Forged cool-slate steel (blades & shield face)
STEEL_DEEP = _rgba("#2d3247")
STEEL_DARK = _rgba("#4a536e")
STEEL_MID = _rgba("#7c8aa8")
STEEL_LIT = _rgba("#bac7de")
STEEL_SHINE = _rgba("#e6eef8")

# Torch flame & moss accents
EMBER_RED = _rgba("#b52e2d")
EMBER_ORANGE = _rgba("#eb742f")
MOSS_DARK = _rgba("#22362d")
MOSS_MID = _rgba("#355240")
COBWEB = _rgba("#524261")


def _hash2(x: int, y: int) -> int:
    n = (x * 374761393 + y * 668265263) ^ 0x5BF03635
    n = (n ^ (n >> 13)) * 1274126177
    return (n ^ (n >> 16)) & 0xFFFF


def draw_rect(px, w: int, h: int, x0: int, y0: int, x1: int, y1: int, col: Color) -> None:
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            px[x, y] = col


def draw_rivet(px, w: int, h: int, rx: int, ry: int, bright: bool = True) -> None:
    """Crisp 3x3 beveled brass rivet with 1px dark ink drop."""
    if not (0 <= rx and rx + 2 < w and 0 <= ry and ry + 2 < h):
        return
    px[rx, ry] = CREAM if bright else GOLD_BRIGHT
    px[rx + 1, ry] = GOLD_LIT
    px[rx + 2, ry] = GOLD_SHADE
    px[rx, ry + 1] = GOLD_LIT
    px[rx + 1, ry + 1] = GOLD_MID
    px[rx + 2, ry + 1] = BRONZE_DARK
    px[rx, ry + 2] = GOLD_SHADE
    px[rx + 1, ry + 2] = BRONZE_DARK
    px[rx + 2, ry + 2] = INK


# ---------------------------------------------------------------------------
# 1. Carved DUNGEONLE Pixel Logo (208 x 48)
# ---------------------------------------------------------------------------

GLYPHS_16: dict[str, list[str]] = {
    "D": [
        "#########..",
        "##########.",
        "###########",
        "###....####",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###....####",
        "###########",
        "##########.",
        "#########..",
    ],
    "U": [
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "###.....###",
        "####...####",
        "###########",
        ".#########.",
        "..#######..",
    ],
    "N": [
        "####.....###",
        "#####....###",
        "#####....###",
        "######...###",
        "######...###",
        "###.###..###",
        "###.###..###",
        "###..###.###",
        "###..###.###",
        "###...######",
        "###...######",
        "###....#####",
        "###....#####",
        "###.....####",
        "###.....####",
        "###......###",
    ],
    "G": [
        "..#########.",
        ".###########",
        "############",
        "####.....###",
        "###......###",
        "###.........",
        "###.........",
        "###...######",
        "###...######",
        "###...######",
        "###......###",
        "###......###",
        "####....####",
        "############",
        ".###########",
        "..#########.",
    ],
    "E": [
        "##########",
        "##########",
        "##########",
        "###.......",
        "###.......",
        "###.......",
        "########..",
        "########..",
        "########..",
        "###.......",
        "###.......",
        "###.......",
        "###.......",
        "##########",
        "##########",
        "##########",
    ],
    "O": [
        "..########..",
        ".##########.",
        "############",
        "####....####",
        "###......###",
        "###......###",
        "###......###",
        "###......###",
        "###......###",
        "###......###",
        "###......###",
        "###......###",
        "####....####",
        "############",
        ".##########.",
        "..########..",
    ],
    "L": [
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "###......",
        "#########",
        "#########",
        "#########",
    ],
}


def _draw_crest(im: Image.Image) -> None:
    """Draw high-craft crossed steel broadswords + crowned brass-rimmed ruby shield (x=2..43, y=2..45)."""
    w, h = im.size
    px = im.load()

    cx = 22

    # --- Layer 1: Crossed Broadswords (behind shield) ---
    def draw_blade(side: int) -> None:
        # side = -1 for top-left->bottom-right, +1 for top-right->bottom-left
        x_start = 6 if side == -1 else 38
        y_start = 5
        dx_step = 1 if side == -1 else -1

        # Sharp forged blade tip
        tip_x = x_start - dx_step
        tip_y = y_start - 1
        for ox, oy in ((0, 0), (dx_step, 0), (0, 1)):
            px[tip_x + ox, tip_y + oy] = INK

        for t in range(0, 29):
            bx = x_start + dx_step * t
            by = y_start + t
            for off, col in (
                (-2 * dx_step, INK),
                (-1 * dx_step, STEEL_SHINE if t < 11 else STEEL_LIT),
                (0, STEEL_LIT if side == -1 else STEEL_MID),
                (1 * dx_step, STEEL_MID if side == -1 else STEEL_DARK),
                (2 * dx_step, INK),
            ):
                tx = bx + off
                ty = by
                if 0 <= tx < w and 0 <= ty < h:
                    if col == INK and px[tx, ty][3] > 0 and px[tx, ty] != INK:
                        continue
                    px[tx, ty] = col

        # Crossguard bar around t=28
        gx = x_start + dx_step * 28
        gy = y_start + 28
        for g in range(-3, 4):
            cx_g = gx - dx_step * g
            cy_g = gy + g
            for dy in (-1, 0, 1):
                tx, ty = cx_g, cy_g + dy
                if 0 <= tx < w and 0 <= ty < h:
                    px[tx, ty] = (
                        INK
                        if abs(dy) == 1 or abs(g) == 3
                        else (GOLD_BRIGHT if g <= -1 else GOLD_LIT if g == 0 else GOLD_SHADE)
                    )

        # Leather grip (t=30..32)
        for t in range(30, 33):
            hx = x_start + dx_step * t
            hy = y_start + t
            for off, col in ((-1 * dx_step, INK), (0, BRONZE_DARK), (1 * dx_step, INK)):
                if 0 <= hx + off < w and 0 <= hy < h:
                    px[hx + off, hy] = col

        # Brass pommel (t=34)
        px_c = x_start + dx_step * 34
        py_c = y_start + 34
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if abs(dx) + abs(dy) <= 2:
                    tx, ty = px_c + dx, py_c + dy
                    if 0 <= tx < w and 0 <= ty < h:
                        if abs(dx) + abs(dy) == 2:
                            px[tx, ty] = INK
                        elif dx <= 0 and dy <= 0:
                            px[tx, ty] = CREAM if (dx == 0 and dy == 0) else GOLD_BRIGHT
                        else:
                            px[tx, ty] = GOLD_SHADE

    draw_blade(-1)
    draw_blade(1)

    # --- Layer 2: Sculpted 3-Point Royal Brass Crown Crest (y=2..10) ---
    crown_rows = [
        "......##......",
        ".##..#CG#..##.",
        "#CG##CGGg##gG#",
        "#CGGgGrrGgGgo#",
        ".#CGgGrrGggo#.",
        ".#CGGGGGGggo#.",
        "..#gGooooGo#..",
        "...########...",
    ]
    cmap = {
        ".": None,
        "#": INK,
        "C": CREAM,
        "G": GOLD_BRIGHT,
        "g": GOLD_LIT,
        "o": GOLD_MID,
        "r": RUBY_GLOW,
    }
    cy0 = 3
    cx0 = cx - 7
    for ry, row in enumerate(crown_rows):
        for rx, ch in enumerate(row):
            col = cmap[ch]
            if col is not None:
                px[cx0 + rx, cy0 + ry] = col

    # --- Layer 3: Sculpted Gothic Heater Shield (y=10..42, centered at cx=22) ---
    # Half-width profile for each y from 10..42
    half_widths: dict[int, int] = {
        10: 12,
        11: 14,
        12: 14,
        13: 14,
        14: 14,
        15: 14,
        16: 14,
        17: 14,
        18: 14,
        19: 14,
        20: 14,
        21: 14,
        22: 13,
        23: 13,
        24: 13,
        25: 12,
        26: 12,
        27: 12,
        28: 11,
        29: 11,
        30: 10,
        31: 10,
        32: 9,
        33: 8,
        34: 8,
        35: 7,
        36: 6,
        37: 5,
        38: 4,
        39: 3,
        40: 2,
        41: 1,
        42: 0,
    }

    shield_mask: set[tuple[int, int]] = set()
    for y, hw in half_widths.items():
        for x in range(cx - hw, cx + hw + 1):
            shield_mask.add((x, y))

    # Helper to compute distance from shield boundary (Chebyshev/Manhattan approx via neighbor checks)
    def in_shield(x: int, y: int) -> bool:
        return (x, y) in shield_mask

    def is_border_n(x: int, y: int, dist: int) -> bool:
        for dy in range(-dist, dist + 1):
            for dx in range(-dist, dist + 1):
                if abs(dx) + abs(dy) <= dist + (1 if dist > 1 else 0):
                    if not in_shield(x + dx, y + dy):
                        return True
        return False

    for x, y in sorted(shield_mask):
        dx = x - cx
        # 1. Outer 1px crisp INK contour
        if not (in_shield(x - 1, y) and in_shield(x + 1, y) and in_shield(x, y - 1) and in_shield(x, y + 1)):
            px[x, y] = INK
            continue

        # 2. Thick 2-3px Burnished Brass Shield Rim
        if is_border_n(x, y, 2) or y in (11, 12):
            # Directional light from top-left
            if y == 11 and dx <= 4:
                px[x, y] = CREAM if dx <= -4 else GOLD_BRIGHT
            elif dx < -6 or (y <= 13 and dx <= 0):
                px[x, y] = GOLD_BRIGHT if y <= 18 else GOLD_LIT
            elif dx > 6 or y >= 34:
                px[x, y] = GOLD_SHADE if (dx > 0 or y >= 37) else GOLD_MID
            else:
                px[x, y] = GOLD_LIT if dx <= 0 else GOLD_MID
            continue

        # 3. 1px Inner Ink Groove separating brass rim from steel field
        if is_border_n(x, y, 3) or y == 13:
            px[x, y] = INK
            continue

        # 4. Faceted Heraldic Steel Shield Field (split left/right bevel down cx)
        if y == 14:
            px[x, y] = STEEL_SHINE if dx < 0 else STEEL_LIT
        elif dx < 0:
            if dx <= -8:
                px[x, y] = STEEL_LIT
            elif y >= 31:
                px[x, y] = STEEL_DARK
            else:
                px[x, y] = STEEL_MID if (dx + (y - 14) // 3 > -2) else STEEL_LIT
        elif dx == 0:
            # Subtle center ridge highlight
            px[x, y] = STEEL_LIT if y < 28 else STEEL_DARK
        else:
            if dx >= 8 or y >= 31:
                px[x, y] = STEEL_DEEP
            else:
                px[x, y] = STEEL_DARK

    # Brass rim specular rivets on upper corners of shield
    px[cx - 12, 12] = CREAM
    px[cx + 12, 12] = GOLD_BRIGHT
    px[cx, 11] = CREAM

    # --- Layer 4: Faceted Central Ruby Heart-Kite Gem (cx=22, cy=24) ---
    ruby_rows = [
        "....###....",
        "...#gGg#...",
        "..#RrrRR#..",
        ".#RpsrrrR#.",
        ".#RssrrrR#.",
        ".#RrrrrrD#.",
        ".#RrrrrRD#.",
        "..#RrrRD#..",
        "..#RRRDD#..",
        "...#RDD#...",
        "....#D#....",
        ".....#.....",
    ]
    rmap = {
        ".": None,
        "#": INK,
        "g": GOLD_LIT,
        "G": CREAM,
        "p": CREAM,
        "s": RUBY_SPEC,
        "r": RUBY_GLOW,
        "R": CRIMSON_LIT,
        "D": CRIMSON_DEEP,
    }
    ry0 = 18
    rx0 = cx - 5
    for ry, row in enumerate(ruby_rows):
        for rx, ch in enumerate(row):
            col = rmap[ch]
            if col is not None:
                px[rx0 + rx, ry0 + ry] = col
    # Tiny brass side-prongs holding the ruby gem
    px[cx - 5, 22] = GOLD_BRIGHT
    px[cx + 5, 22] = GOLD_MID
    px[cx, 30] = GOLD_LIT


def build_menu_logo() -> Image.Image:
    w, h = 208, 48
    im = Image.new("RGBA", (w, h), TRANSPARENT)
    px = im.load()

    # 1. Forged Dark-Iron & Burnished-Brass Nameplate Plaque (x=28..205, y=6..41)
    bx0, by0, bx1, by1 = 28, 6, 205, 41
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            # 2px notched pixel corners on right side
            if (x >= bx1 - 1 and y in (by0, by1)) or (x == bx1 and y in (by0 + 1, by1 - 1)):
                continue

            # Outer 1px crisp dark-plum ink contour
            if (
                y == by0
                or y == by1
                or x == bx1
                or (x == bx1 - 1 and y in (by0 + 1, by1 - 1))
                or (x == bx1 - 2 and y in (by0 + 1, by1 - 1))
            ):
                px[x, y] = INK
            # Outer Forged Dark-Iron Bezel (2px thick)
            elif y == by0 + 1:
                px[x, y] = IRON_RIM
            elif y == by0 + 2:
                px[x, y] = IRON_LIT
            elif y == by1 - 1:
                px[x, y] = IRON_DEEP
            elif y == by1 - 2:
                px[x, y] = IRON_DARK
            elif x == bx1 - 1:
                px[x, y] = IRON_DEEP
            elif x == bx1 - 2:
                px[x, y] = IRON_DARK
            # Recessed Ink Groove before Brass Rail
            elif y in (by0 + 3, by1 - 3) or x == bx1 - 3:
                px[x, y] = INK
            # Burnished Brass Inner Trim Rail (1px bright/lit top, shaded bottom/right)
            elif y == by0 + 4:
                px[x, y] = GOLD_LIT if x < bx1 - 14 else GOLD_MID
            elif y == by1 - 4:
                px[x, y] = GOLD_SHADE
            elif x == bx1 - 4:
                px[x, y] = GOLD_MID if y < by0 + 20 else GOLD_SHADE
            # Inner Ink Pin-Groove framing crimson velvet field
            elif y in (by0 + 5, by1 - 5) or x == bx1 - 5:
                px[x, y] = INK
            else:
                # Deep Crimson-Plum Velvet Plaque Interior (stepped tonal bands + subtle 2x2 Bayer dither)
                rel_y = y - (by0 + 6)
                if rel_y <= 2:
                    px[x, y] = CRIMSON_DARK
                elif rel_y == 3:
                    px[x, y] = CRIMSON_DARK if (x + y) % 2 == 0 else CRIMSON_DEEP
                elif rel_y <= 17:
                    px[x, y] = CRIMSON_DEEP
                elif rel_y == 18:
                    px[x, y] = CRIMSON_DEEP if (x + y) % 2 == 0 else PLUM_WINE
                else:
                    px[x, y] = PLUM_WINE

    # Subtle forged plate seams along top & bottom dark-iron frame
    for seam_x in (74, 118, 162):
        px[seam_x, by0 + 1] = IRON_DARK
        px[seam_x, by0 + 2] = INK
        px[seam_x, by1 - 2] = INK
        px[seam_x, by1 - 1] = VOID
        # Tiny brass stud next to seam on upper brass rail
        px[seam_x, by0 + 4] = GOLD_BRIGHT

    # Right decorative brass end-cap rivets & corner clasps (clean riveted right bezel, no stray nub)
    draw_rivet(px, w, h, bx1 - 9, by0 + 6, bright=True)
    draw_rivet(px, w, h, bx1 - 9, by1 - 8, bright=False)
    # Ornate brass corner brackets hugging the right outer bezel
    for rx_b, ry_b, top_c in ((bx1 - 5, by0 + 1, True), (bx1 - 5, by1 - 2, False)):
        draw_rect(px, w, h, rx_b, ry_b, rx_b + 3, ry_b + 1, GOLD_LIT if top_c else GOLD_MID)
        px[rx_b, ry_b] = GOLD_BRIGHT if top_c else GOLD_LIT
        px[rx_b + 3, ry_b + 1] = GOLD_SHADE
        px[rx_b - 1, ry_b] = INK
        px[rx_b - 1, ry_b + 1] = INK

    # 2. Render Bold Carved 16px-tall "DUNGEONLE" Typography
    word = "DUNGEONLE"
    gap = 4
    total_w = sum(len(GLYPHS_16[ch][0]) for ch in word) + gap * (len(word) - 1)
    # Optically balanced between shield right edge (x=37) and right rivets (x=196)
    start_x = 40 + (152 - total_w) // 2
    start_y = 16

    # Vertical gold-to-bronze metallic ramp (index 0 = brightest, 5 = darkest)
    gold_ramp = [CREAM, GOLD_BRIGHT, GOLD_LIT, GOLD_MID, GOLD_SHADE, BRONZE_DARK]

    # Collect glyph positions
    positions: list[tuple[int, str]] = []
    cur_x = start_x
    for ch in word:
        positions.append((cur_x, ch))
        cur_x += len(GLYPHS_16[ch][0]) + gap

    # Pass 1: 2px chiseled bottom-right drop shadow + 1px crisp dark-plum contour
    for gx, ch in positions:
        rows = GLYPHS_16[ch]
        gh = len(rows)
        gw = len(rows[0])
        for gy in range(gh):
            for rx in range(gw):
                if rows[gy][rx] == "#":
                    # Deep cast shadow (shifted down-right by 2px)
                    for dx in range(-1, 3):
                        for dy in range(-1, 4):
                            # Soften far-right-top corner of shadow so it stays razor-sharp
                            if dx == 2 and dy == -1:
                                continue
                            if dx == -1 and dy == 3:
                                continue
                            tx, ty = gx + rx + dx, start_y + gy + dy
                            if 0 <= tx < w and 0 <= ty < h:
                                px[tx, ty] = INK

    # Pass 2: Hand-beveled forged gold letterfaces with chiseled edge catchlights
    for gx, ch in positions:
        rows = GLYPHS_16[ch]
        gh = len(rows)
        gw = len(rows[0])

        def is_solid(x: int, y: int) -> bool:
            return 0 <= x < gw and 0 <= y < gh and rows[y][x] == "#"

        for gy in range(gh):
            for rx in range(gw):
                if not is_solid(rx, gy):
                    continue
                # Base metallic gradient tier by vertical row (strictly quantized bands)
                if gy <= 1:
                    tier = 0
                elif gy <= 4:
                    tier = 1
                elif gy <= 8:
                    tier = 2
                elif gy <= 11:
                    tier = 3
                elif gy <= 13:
                    tier = 4
                else:
                    tier = 5

                above_empty = not is_solid(rx, gy - 1)
                below_empty = not is_solid(rx, gy + 1)
                left_empty = not is_solid(rx - 1, gy)
                right_empty = not is_solid(rx + 1, gy)

                # Top edge of any horizontal bar catches warm ivory/gold glint
                if above_empty:
                    tier = max(0, tier - 2)
                elif left_empty and gy <= 6:
                    tier = max(0, tier - 1)
                # Bottom edge of any stroke gets deeper bronze bevel
                elif below_empty:
                    tier = min(5, tier + 1)
                elif right_empty and gy >= 9:
                    tier = min(5, tier + 1)

                px[gx + rx, start_y + gy] = gold_ramp[tier]

    # 3. Composite the Ruby Shield & Crossed Broadswords Crest overlapping the left edge
    _draw_crest(im)

    return im


# ---------------------------------------------------------------------------
# 2. Handcrafted Dungeon Gatehouse Backdrop (320 x 180)
# ---------------------------------------------------------------------------

BAYER2 = ((0, 2), (3, 1))


def _bayer2(x: int, y: int) -> int:
    """True 2x2 ordered Bayer matrix (0..3) so <2 produces crisp 50% diagonal checkerboard."""
    return BAYER2[y & 1][x & 1]


def build_menu_backdrop() -> Image.Image:
    w, h = 320, 180
    im = Image.new("RGBA", (w, h), INK)
    px = im.load()

    torch_centers = ((79, 69), (241, 69))

    def torch_warmth(x: int, y: int, bias: int = 0) -> int:
        """Quantized pixel-art torch warmth level 0..3 with crisp Bayer checkerboard transitions."""
        best = 9999
        for tx, ty in torch_centers:
            dx = abs(x - tx)
            dy = abs(y - ty)
            d = dx * dx + int(dy * dy * 1.15) + bias
            if d < best:
                best = d
        b = _bayer2(x, y)
        if best < 300:
            return 3
        if best < 430:
            return 3 if b < 2 else 2
        if best < 960:
            return 2
        if best < 1220:
            return 2 if b < 2 else 1
        if best < 1950:
            return 1
        if best < 2350:
            return 1 if b < 1 else 0
        return 0

    # 1. Staggered Deep-Plum Ashlar Brickwork (rows 0..146) with organic brick-level torch warmth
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
            dist_edge = min(row_idx, 12 - row_idx)
            # Brick center warmth keeps individual stones cohesive instead of slicing circles through bricks
            brick_cx = (bx0 + bx1) // 2
            brick_cy = (by0 + by1) // 2
            brick_bias = ((seed % 7) - 3) * 85
            brick_warm = torch_warmth(brick_cx, brick_cy, bias=brick_bias)

            for y in range(by0, by1 + 1):
                for x in range(max(0, bx0), min(w, bx1 + 1)):
                    if y == by0 or x == bx0 or y == by1:
                        px[x, y] = INK
                        continue

                    # Combine brick-level warmth with pixel-level warmth only on direct lit top/side bevels
                    px_warm = torch_warmth(x, y, bias=brick_bias)
                    warm = brick_warm
                    if px_warm > brick_warm and (y == by0 + 1 or x == bx0 + 1):
                        warm = px_warm

                    if warm >= 2:
                        if seed % 5 == 0:
                            fill, top_b, bot_b = WARM_STONE_LIT, WARM_STONE_RIM, WARM_STONE_DARK
                        else:
                            fill, top_b, bot_b = WARM_STONE_MID, WARM_STONE_LIT, WARM_STONE_DARK
                    elif warm == 1:
                        if seed % 6 == 0:
                            fill, top_b, bot_b = WARM_STONE_MID, WARM_STONE_LIT, IRON_DEEP
                        else:
                            fill, top_b, bot_b = WARM_STONE_DARK, WARM_STONE_MID, IRON_DEEP
                    else:
                        if seed % 7 == 0 or row_idx <= 1:
                            fill, top_b, bot_b = IRON_DARK, IRON_MID, IRON_DEEP
                        elif seed % 5 == 0 and dist_edge >= 2:
                            fill, top_b, bot_b = IRON_LIT, IRON_RIM, IRON_DARK
                        else:
                            fill, top_b, bot_b = IRON_MID, IRON_LIT, IRON_DARK

                    if y == by0 + 1 or (x == bx0 + 1 and y < by1 - 1):
                        px[x, y] = top_b
                    elif y == by1 - 1:
                        px[x, y] = bot_b
                    else:
                        px[x, y] = fill

            # Asymmetric pixel mortar cracks & subtle moss flecks
            if seed % 4 == 1 and 4 <= bx0 <= w - 16 and by0 >= 12:
                cx = bx0 + 5 + (seed % 10)
                cy = by0 + 3
                for k in range(4):
                    if 0 <= cx + (k // 2) < w and cy + k < by1:
                        px[cx + (k // 2), cy + k] = INK
            if seed % 11 == 2 and bx0 >= 0 and bx1 < w and by0 >= 36:
                mx = bx0 + 3 + (seed % 8)
                my = by1 - 2
                draw_rect(px, w, h, mx, my - 1, mx + 3, my, MOSS_DARK)
                px[mx + 1, my - 1] = MOSS_MID

    # 2. Twin Deep Crimson-Plum Heraldic Banners with Burnished Brass Trim (x=18..40 & x=280..302)
    for bx in (18, 280):
        # Forged iron crossbar + burnished-brass spear finials
        draw_rect(px, w, h, bx - 4, 21, bx + 25, 25, INK)
        draw_rect(px, w, h, bx - 2, 22, bx + 23, 24, IRON_MID)
        draw_rect(px, w, h, bx - 2, 22, bx + 23, 22, IRON_RIM)
        # Brass mounting rings & end finials
        for fx in (bx - 4, bx + 23):
            draw_rect(px, w, h, fx, 21, fx + 2, 25, INK)
            draw_rect(px, w, h, fx + 1, 22, fx + 1, 24, GOLD_LIT)
            px[fx + 1, 22] = CREAM
        for ring_x in (bx + 2, bx + 18):
            draw_rect(px, w, h, ring_x, 21, ring_x + 1, 25, GOLD_MID)
            px[ring_x, 22] = GOLD_BRIGHT

        # Banner drape (crimson-plum velvet + gold border piping + swallowtail hem)
        for y in range(25, 96):
            for x in range(bx, bx + 22):
                dist_edge = min(x - bx, bx + 21 - x)
                # Swallowtail V-cut at bottom
                cut = 94 - (dist_edge // 2) if dist_edge <= 10 else 89
                if y > cut:
                    continue
                if x == bx or x == bx + 21 or y == cut:
                    px[x, y] = INK
                elif x in (bx + 2, bx + 19) or y == cut - 2:
                    # Burnished gold woven border stripe
                    px[x, y] = GOLD_LIT if x == bx + 2 else GOLD_SHADE
                elif x == bx + 1:
                    px[x, y] = CRIMSON_LIT
                elif x == bx + 20:
                    px[x, y] = PLUM_WINE
                elif x <= bx + 6:
                    px[x, y] = CRIMSON_MID
                elif x >= bx + 16:
                    px[x, y] = CRIMSON_DEEP
                elif x in (bx + 10, bx + 11) and 33 <= y <= 76:
                    px[x, y] = GOLD_MID if x == bx + 10 else GOLD_SHADE
                else:
                    px[x, y] = CRIMSON_DARK

        # Gold-framed ruby diamond sigil on banner center
        cx, cy = bx + 11, 48
        for dy in range(-6, 7):
            span = 6 - abs(dy)
            for dx in range(-span, span + 1):
                if abs(dx) == span:
                    col = INK
                elif abs(dx) == span - 1:
                    col = GOLD_BRIGHT if dx + dy <= 0 else GOLD_SHADE
                else:
                    col = RUBY_GLOW if (dx <= 0 and dy <= 0) else CRIMSON_LIT if dy <= 1 else CRIMSON_DEEP
                px[cx + dx, cy + dy] = col

    # 3. Heavy Carved Stone & Brass-Banded Pillars flanking the central gate (x=66..92 and x=228..254)
    for is_right, px0 in ((False, 66), (True, 228)):
        px1 = px0 + 26
        # Capital cornice block
        draw_rect(px, w, h, px0 - 3, 9, px1 + 3, 22, INK)
        draw_rect(px, w, h, px0 - 2, 10, px1 + 2, 20, IRON_LIT)
        draw_rect(px, w, h, px0 - 2, 10, px1 + 2, 11, IRON_RIM)
        draw_rect(px, w, h, px0 - 2, 19, px1 + 2, 20, IRON_DARK)
        # Burnished brass capital trim strip
        draw_rect(px, w, h, px0 - 1, 14, px1 + 1, 16, GOLD_MID)
        draw_rect(px, w, h, px0 - 1, 14, px1 + 1, 14, GOLD_BRIGHT)
        draw_rect(px, w, h, px0 - 1, 16, px1 + 1, 16, GOLD_SHADE)

        # Fluted vertical pillar shaft with stepped torch warmth
        for y in range(23, 140):
            for x in range(px0, px1 + 1):
                if x == px0 or x == px1:
                    px[x, y] = INK
                    continue
                warm = torch_warmth(x, y)
                flute = (x - px0) % 6 == 0
                if warm >= 2:
                    if x <= px0 + 3:
                        px[x, y] = WARM_STONE_RIM if not is_right else WARM_STONE_LIT
                    elif x >= px1 - 4:
                        px[x, y] = WARM_STONE_DARK
                    elif flute:
                        px[x, y] = WARM_STONE_DARK
                    else:
                        px[x, y] = WARM_STONE_MID
                elif warm == 1:
                    if x <= px0 + 3:
                        px[x, y] = WARM_STONE_LIT if not is_right else IRON_LIT
                    elif x >= px1 - 4:
                        px[x, y] = IRON_DEEP
                    elif flute:
                        px[x, y] = IRON_DARK
                    else:
                        px[x, y] = WARM_STONE_DARK
                else:
                    if x <= px0 + 3:
                        px[x, y] = IRON_RIM if not is_right else IRON_LIT
                    elif x >= px1 - 4:
                        px[x, y] = IRON_DEEP
                    elif flute:
                        px[x, y] = IRON_DARK
                    else:
                        px[x, y] = IRON_MID

        # Burnished-brass riveted collar bands around pillars (echoing panel frame!)
        for band_y in (52, 106):
            draw_rect(px, w, h, px0 - 1, band_y, px1 + 1, band_y + 5, INK)
            draw_rect(px, w, h, px0, band_y + 1, px1, band_y + 4, GOLD_MID)
            draw_rect(px, w, h, px0, band_y + 1, px1, band_y + 1, GOLD_BRIGHT)
            draw_rect(px, w, h, px0, band_y + 4, px1, band_y + 4, BRONZE_DARK)
            for rx in (px0 + 4, px0 + 12, px0 + 20):
                px[rx, band_y + 2] = CREAM
                px[rx + 1, band_y + 3] = INK

        # Pillar base plinth
        draw_rect(px, w, h, px0 - 3, 138, px1 + 3, 148, INK)
        draw_rect(px, w, h, px0 - 2, 139, px1 + 2, 147, IRON_MID)
        draw_rect(px, w, h, px0 - 2, 139, px1 + 2, 140, IRON_RIM)
        draw_rect(px, w, h, px0 - 2, 145, px1 + 2, 147, IRON_DEEP)

    # 4. Grand Vaulted Gatehouse Archway (x=94..226, y=8..146)
    arch_cx = 160
    outer_r = 66
    inner_r = 52
    for y in range(8, 146):
        for x in range(92, 229):
            dy = max(0, 76 - y)
            dx = x - arch_cx
            d2 = dx * dx + dy * dy
            if d2 <= inner_r * inner_r:
                # Deep Vault Interior: subtle receding dark-plum passage ribs + raised iron/brass portcullis
                is_vert_bar = y <= 78 and abs(dx) % 14 in (0, 1)
                is_horiz_bar = y in (46, 47, 66, 67) and y <= 78
                # Pointed spikes at bottom of portcullis (y=79..83)
                is_spike = 79 <= y <= 83 and abs(dx) % 14 == 0 and (y <= 81 or abs(dx) % 28 == 0)
                if is_vert_bar or is_horiz_bar or is_spike:
                    # Highlighted left pixel of bar, shaded right pixel
                    if is_horiz_bar and y in (46, 66):
                        px[x, y] = STEEL_MID
                    elif is_vert_bar and abs(dx) % 14 == 0:
                        px[x, y] = STEEL_DARK
                    else:
                        px[x, y] = STEEL_DEEP
                    # Brass rivets at portcullis intersections
                    if abs(dx) % 14 == 0 and y in (46, 66):
                        px[x, y] = GOLD_MID
                else:
                    # Subtle receding depth ribs in the dark vault so it feels architectural, not flat void
                    if abs(dx) > inner_r - 5:
                        px[x, y] = IRON_DEEP
                    elif d2 > (inner_r - 12) * (inner_r - 12) and y < 140:
                        px[x, y] = _rgba("#110916")
                    else:
                        px[x, y] = VOID
            elif d2 <= outer_r * outer_r:
                border = d2 >= (outer_r - 2) * (outer_r - 2) or d2 <= (inner_r + 2) * (inner_r + 2)
                # Radial voussoir block seams
                is_keystone_seam = abs(dx) == 8 and y < 28
                is_mid_seam = (abs(abs(dx) - dy) <= 1 and dy > 10) or (y in (84, 108, 130) and y > 76)
                if border or is_keystone_seam or is_mid_seam:
                    px[x, y] = INK
                else:
                    warm = torch_warmth(x, y)
                    if warm >= 2:
                        px[x, y] = WARM_STONE_RIM if d2 <= (inner_r + 5) * (inner_r + 5) else WARM_STONE_LIT
                    elif warm == 1:
                        px[x, y] = WARM_STONE_LIT if d2 <= (inner_r + 5) * (inner_r + 5) else WARM_STONE_MID
                    else:
                        px[x, y] = IRON_RIM if (dx + dy * 0.4 < -12) else IRON_LIT if dy > 24 else IRON_MID

    # Carved Brass & Ruby Keystone Medallion at Arch Crown (cx=160, y=10..24)
    draw_rect(px, w, h, arch_cx - 7, 10, arch_cx + 7, 24, INK)
    draw_rect(px, w, h, arch_cx - 6, 11, arch_cx + 6, 23, IRON_LIT)
    draw_rect(px, w, h, arch_cx - 6, 11, arch_cx + 6, 12, IRON_RIM)
    draw_rect(px, w, h, arch_cx - 5, 13, arch_cx + 5, 21, GOLD_SHADE)
    draw_rect(px, w, h, arch_cx - 4, 14, arch_cx + 4, 20, GOLD_MID)
    px[arch_cx - 4, 14] = GOLD_BRIGHT
    px[arch_cx - 3, 14] = GOLD_BRIGHT
    # Tiny ruby gem at keystone center
    draw_rect(px, w, h, arch_cx - 2, 15, arch_cx + 2, 19, INK)
    draw_rect(px, w, h, arch_cx - 1, 16, arch_cx + 1, 18, CRIMSON_LIT)
    px[arch_cx - 1, 16] = RUBY_SPEC

    # 5. Twin Wrought-Iron & Brass Wall Torches with Layered Pixel Flames + Sparks
    for tx in (79, 241):
        ty = 72
        # Ornate wrought-iron & brass sconce basket
        draw_rect(px, w, h, tx - 4, ty, tx + 4, ty + 3, INK)
        draw_rect(px, w, h, tx - 3, ty + 1, tx + 3, ty + 2, GOLD_MID)
        px[tx - 3, ty + 1] = GOLD_BRIGHT
        px[tx - 2, ty + 1] = GOLD_BRIGHT
        draw_rect(px, w, h, tx - 2, ty + 3, tx + 2, ty + 13, INK)
        draw_rect(px, w, h, tx - 1, ty + 4, tx + 1, ty + 11, STEEL_DARK)
        px[tx - 1, ty + 4] = STEEL_LIT
        px[tx, ty + 12] = GOLD_MID

        # Crisp 11x13 layered pixel flame
        flame_rows = [
            ".....#.....",
            "....#Y#....",
            "....#O#....",
            "...#YCY#...",
            "..#OYCYO#..",
            "..#YCCCY#..",
            ".#ROYCYOR#.",
            ".#OROYORO#.",
            "#ROROYOROR#",
            "#RROOOORRR#",
            ".#RRRRRRR#.",
            "..#R#R#R#..",
        ]
        fmap = {
            "#": INK,
            "C": CREAM,
            "Y": GOLD_BRIGHT,
            "O": EMBER_ORANGE,
            "R": EMBER_RED,
        }
        fy0 = ty - 11
        fx0 = tx - 5
        for fy, frow in enumerate(flame_rows):
            for fx, ch in enumerate(frow):
                if ch != ".":
                    px[fx0 + fx, fy0 + fy] = fmap[ch]

        # Crisp 1px ember sparks drifting upward (pure pixel dots)
        for sx, sy, scol in (
            (tx - 3, fy0 - 3, GOLD_BRIGHT),
            (tx + 4, fy0 - 5, EMBER_ORANGE),
            (tx + 1, fy0 - 7, GOLD_LIT),
        ):
            if 0 <= sx < w and 0 <= sy < h:
                px[sx, sy] = scol

        # Warm gold rim catchlights on the inner pillar edges adjacent to flame
        for ky in range(ty - 10, ty + 6):
            for edge_x in (tx - 12, tx + 12):
                if 0 <= edge_x < w and px[edge_x, ky] != INK:
                    px[edge_x, ky] = GOLD_MID if abs(ky - (ty - 4)) <= 4 else WARM_STONE_RIM

    # 6. Flagstone Threshold Floor & Descending Stone Steps (y=146..179)
    for y in range(146, 180):
        for x in range(0, w):
            step_row = (y - 146) // 9
            step_y = (y - 146) % 9
            in_door = 94 - step_row * 6 <= x <= 226 + step_row * 6
            if step_y == 0:
                px[x, y] = INK
            elif step_y == 1:
                px[x, y] = IRON_RIM if in_door else IRON_LIT
            elif step_y >= 7:
                px[x, y] = IRON_DEEP
            else:
                seam = (x + step_row * 16) % 32 == 0
                if seam:
                    px[x, y] = INK
                else:
                    px[x, y] = IRON_LIT if in_door else IRON_DARK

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
# 3. 9-Slice Forged Dark-Iron & Riveted-Brass Panel Frame (48 x 48, 12px border)
# ---------------------------------------------------------------------------

def build_panel_frame() -> Image.Image:
    s = 48
    card_fill = _rgba("#1c1222")
    im = Image.new("RGBA", (s, s), card_fill)
    px = im.load()

    for y in range(s):
        for x in range(s):
            # 2px notched pixel corners (outer silhouette)
            if (x in (0, 1, s - 2, s - 1) and y in (0, s - 1)) or (
                x in (0, s - 1) and y in (1, s - 2)
            ):
                px[x, y] = TRANSPARENT
                continue

            # Outer 1px crisp dark-plum ink contour wrapping the notched corners
            is_outer = (
                x == 0
                or x == s - 1
                or y == 0
                or y == s - 1
                or (x in (1, s - 2) and y in (1, s - 2))
                or (x in (2, s - 3) and y in (1, s - 2))
                or (x in (1, s - 2) and y in (2, s - 3))
            )
            if is_outer:
                px[x, y] = INK
                continue

            # Distance from nearest edge (1..23)
            d = min(x, y, s - 1 - x, s - 1 - y)
            top_left = x <= 11 or y <= 11
            is_top_or_left = (y == d) or (x == d)

            # Layer A: Forged Dark-Iron Outer Frame (d=1..4)
            if d == 1:
                px[x, y] = IRON_RIM if is_top_or_left else IRON_DEEP
            elif d == 2:
                px[x, y] = IRON_LIT if is_top_or_left else IRON_DARK
            elif d == 3:
                px[x, y] = IRON_MID if is_top_or_left else IRON_DARK
            elif d == 4:
                px[x, y] = IRON_DARK if is_top_or_left else IRON_DEEP
            # Layer B: Recessed Ink Channel (d=5)
            elif d == 5:
                px[x, y] = INK
            # Layer C: Burnished Brass Filigree Rail (d=6..7)
            elif d == 6:
                px[x, y] = GOLD_LIT if is_top_or_left else GOLD_MID
            elif d == 7:
                px[x, y] = GOLD_MID if is_top_or_left else GOLD_SHADE
            # Layer D: Inner Ink Channel (d=8)
            elif d == 8:
                px[x, y] = INK
            # Layer E: Deep Crimson-Plum Velvet Inner Lip (d=9..10)
            elif d == 9:
                px[x, y] = CRIMSON_DEEP if is_top_or_left else PLUM_WINE
            elif d == 10:
                px[x, y] = PLUM_WINE
            elif d == 11:
                px[x, y] = IRON_DEEP if top_left else card_fill
            else:
                px[x, y] = card_fill

    # Ornate L-shaped Riveted Brass Corner Brackets (strictly inside 12x12 corner slices!)
    corners = (
        (0, 0, 1, 1, True),
        (s - 1, 0, -1, 1, False),
        (0, s - 1, 1, -1, False),
        (s - 1, s - 1, -1, -1, False),
    )
    for ox, oy, sx, sy, is_tl in corners:
        # Brass L-plate covering local coords (2..10, 2..4) and (2..4, 2..10)
        for lx in range(2, 11):
            for ly in range(2, 11):
                if not ((lx <= 5 or ly <= 5) and not (lx == 2 and ly == 2)):
                    continue
                gx = ox + sx * lx
                gy = oy + sy * ly
                # Outer edge of L-plate gets crisp ink outline on inner step
                if (lx == 10 and ly <= 5) or (ly == 10 and lx <= 5) or (lx == 5 and ly >= 5) or (ly == 5 and lx >= 5):
                    px[gx, gy] = INK
                elif lx == 2 or ly == 2:
                    px[gx, gy] = GOLD_BRIGHT if is_tl else GOLD_LIT
                elif lx == 4 or ly == 4:
                    px[gx, gy] = GOLD_SHADE
                else:
                    px[gx, gy] = GOLD_MID

        # Raised 3x3 specular brass corner rivet at local (3..5, 3..5) -> centered nicely at (3, 3)
        rx = ox + sx * 3 if sx > 0 else ox - 5
        ry = oy + sy * 3 if sy > 0 else oy - 5
        draw_rivet(px, s, s, rx, ry, bright=is_tl)

        # Tiny ruby-crimson corner accent stud tucked right inside the brass rail corner at local (7..8, 7..8)
        jx = ox + sx * 7
        jy = oy + sy * 7
        px[jx, jy] = RUBY_GLOW if is_tl else CRIMSON_LIT

    return im


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    logo = build_menu_logo()
    backdrop = build_menu_backdrop()
    panel = build_panel_frame()

    logo.save(OUT_DIR / "menu_logo.png")
    backdrop.save(OUT_DIR / "menu_backdrop.png")
    panel.save(OUT_DIR / "menu_panel_frame.png")

    # Inspection sheet: 2x backdrop + 3x logo + 4x panel frame
    pw = max(backdrop.width * 2, logo.width * 3 + 32, 660)
    ph = backdrop.height * 2 + 220
    sheet = Image.new("RGBA", (pw, ph), (18, 10, 20, 255))
    sheet.alpha_composite(
        backdrop.resize((backdrop.width * 2, backdrop.height * 2), Image.Resampling.NEAREST),
        (0, 0),
    )
    sheet.alpha_composite(
        logo.resize((logo.width * 3, logo.height * 3), Image.Resampling.NEAREST),
        (16, backdrop.height * 2 + 16),
    )
    sheet.alpha_composite(
        panel.resize((panel.width * 3, panel.height * 3), Image.Resampling.NEAREST),
        (16, backdrop.height * 2 + 16 + logo.height * 3 + 12),
    )
    # Wait: put panel next to logo or below? Let's make ph fit cleanly!
    ph2 = backdrop.height * 2 + max(logo.height * 2 + 32, panel.height * 3 + 32)
    sheet2 = Image.new("RGBA", (pw, ph2), (18, 10, 20, 255))
    sheet2.alpha_composite(
        backdrop.resize((backdrop.width * 2, backdrop.height * 2), Image.Resampling.NEAREST),
        (10, 0),
    )
    sheet2.alpha_composite(
        logo.resize((logo.width * 2, logo.height * 2), Image.Resampling.NEAREST),
        (16, backdrop.height * 2 + 24),
    )
    sheet2.alpha_composite(
        panel.resize((panel.width * 3, panel.height * 3), Image.Resampling.NEAREST),
        (460, backdrop.height * 2 + 14),
    )

    SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet2.save(SCRATCH_PREVIEW)
    print(f"Wrote menu_logo.png {logo.size}, menu_backdrop.png {backdrop.size}, menu_panel_frame.png {panel.size}")
    print(f"Preview -> {SCRATCH_PREVIEW}")


if __name__ == "__main__":
    main()
