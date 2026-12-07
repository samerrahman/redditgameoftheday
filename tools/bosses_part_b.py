#!/usr/bin/env python3
"""
Hand-crafted native 32x32 Big-Boss pixel art (Part B: 7 skins x 12 frames = 84 frames)
for Dungeonle.

Visual Standards:
  - Exact 32x32 RGBA per frame, transparent outside 1px #1c1221 obsidian-plum outline.
  - <= 14 colors per boss (hue-shifted material ramps + high-contrast rim/core accents).
  - Center-overhead lighting ONLY (symmetric left/right shading so setFlipX never flips light).
  - Sharp 32x32 pixel clusters (layered armor, fur tufts, fissures, treads, rivets) with zero AA.

Exports:
  - build_bosses_b() -> dict[str, Image.Image]
      Keys: boss_{skin}_{anim}_{0..3}
      Skins: brute, golem, shade, yeti, sapper, tank, bull
      Anims: idle, run, attack
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

OUTLINE = (28, 18, 33, 255)  # #1c1221 obsidian-plum outline
Color = tuple[int, int, int, int]

SKINS = ("brute", "golem", "shade", "yeti", "sapper", "tank", "bull")
ANIMS = ("idle", "run", "attack")

SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/bosses_b_preview.png"
)


def _rgba(hx: str) -> Color:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


class Canvas32:
    """Crisp integer-only 32x32 pixel canvas with 4-connected outline pass."""

    def __init__(self) -> None:
        self.grid: list[list[Color | None]] = [[None] * 32 for _ in range(32)]

    def get(self, x: int, y: int) -> Color | None:
        if 0 <= x < 32 and 0 <= y < 32:
            return self.grid[y][x]
        return None

    def px(self, x: int, y: int, col: Color | None) -> None:
        if 0 <= x < 32 and 0 <= y < 32:
            self.grid[y][x] = col

    def hline(self, x0: int, x1: int, y: int, col: Color | None) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        for x in range(x0, x1 + 1):
            self.px(x, y, col)

    def vline(self, x: int, y0: int, y1: int, col: Color | None) -> None:
        if y0 > y1:
            y0, y1 = y1, y0
        for y in range(y0, y1 + 1):
            self.px(x, y, col)

    def rect(self, x0: int, y0: int, x1: int, y1: int, col: Color | None) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, col)

    def ellipse(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        col: Color | None,
        only_opaque: bool = False,
    ) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        cx = (x0 + x1) * 0.5
        cy = (y0 + y1) * 0.5
        rx = max(0.5, (x1 - x0) * 0.5 + 0.35)
        ry = max(0.5, (y1 - y0) * 0.5 + 0.35)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    if not only_opaque or self.get(x, y) is not None:
                        self.px(x, y, col)

    def shaded_dome(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        c_dark: Color,
        c_mid: Color,
        c_lit: Color,
        c_spec: Color | None = None,
    ) -> None:
        """Center-overhead lit rounded volume (brightest top-center, symmetric edges)."""
        self.ellipse(x0, y0, x1, y1, c_dark)
        w = x1 - x0
        h = y1 - y0
        if w >= 2 and h >= 2:
            self.ellipse(x0 + 1, y0, x1 - 1, max(y0, y1 - 1), c_mid, only_opaque=True)
        if w >= 4 and h >= 3:
            lx0 = x0 + max(1, w // 4)
            lx1 = x1 - max(1, w // 4)
            ly1 = y0 + max(1, h // 2)
            self.ellipse(lx0, y0, lx1, ly1, c_lit, only_opaque=True)
        if c_spec is not None and w >= 5 and h >= 4:
            sx0 = x0 + max(2, w // 3)
            sx1 = x1 - max(2, w // 3)
            self.hline(sx0, sx1, y0 + 1 if y0 + 1 < y1 else y0, c_spec)

    def line(self, x0: int, y0: int, x1: int, y1: int, col: Color | None) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.px(x, y, col)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def poly(self, pts: list[tuple[int, int]], col: Color | None) -> None:
        if len(pts) < 3:
            return
        min_y = max(0, min(p[1] for p in pts))
        max_y = min(31, max(p[1] for p in pts))
        n = len(pts)
        for y in range(min_y, max_y + 1):
            fy = y + 0.5
            xs: list[float] = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa = max(0, int(round(xs[i])))
                xb = min(31, int(round(xs[i + 1])))
                for x in range(xa, xb + 1):
                    self.px(x, y, col)
        for i in range(n):
            self.line(pts[i][0], pts[i][1], pts[(i + 1) % n][0], pts[(i + 1) % n][1], col)

    def stamp(self, ox: int, oy: int, rows: list[str], pal: dict[str, Color]) -> None:
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != ".":
                    self.px(ox + dx, oy + dy, pal[ch])

    def to_image(self, outline_col: Color = OUTLINE) -> Image.Image:
        """Render 32x32 RGBA image with 1px 4-connected #1c1221 outline around opaque pixels."""
        img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        px = img.load()
        for y in range(32):
            for x in range(32):
                c = self.grid[y][x]
                if c is not None:
                    px[x, y] = c
                else:
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if 0 <= nx < 32 and 0 <= ny < 32 and self.grid[ny][nx] is not None:
                            px[x, y] = outline_col
                            break
        return img


# ===========================================================================
# 1. BRUTE — Iron Juggernaut (13 colors)
# ===========================================================================

BRUTE_PAL: dict[str, Color] = {
    "#": OUTLINE,              # 1
    "s0": _rgba("#4d1c24"),    # 2 war-skin shadow
    "s1": _rgba("#8f2e32"),    # 3 war-skin mid
    "s2": _rgba("#c94c42"),    # 4 war-skin lit (top-center)
    "m0": _rgba("#262b3d"),    # 5 iron shadow
    "m1": _rgba("#505a78"),    # 6 iron mid
    "m2": _rgba("#8d9ab8"),    # 7 iron lit
    "m3": _rgba("#c7d4ed"),    # 8 steel edge glint
    "h0": _rgba("#8c7763"),    # 9 ivory shadow
    "h1": _rgba("#d9c8b4"),    # 10 ivory bull-horns & belt skull
    "h2": _rgba("#f7ecdc"),    # 11 ivory top highlight
    "e0": _rgba("#ba6614"),    # 12 amber eye outer
    "e1": _rgba("#f5b82e"),    # 13 glowing amber eyes
}


def _draw_brute_cleaver(c: Canvas32, mode: str, ox: int = 0, oy: int = 0) -> None:
    """Draw massive notched iron cleaver in various combat poses."""
    p = BRUTE_PAL
    if mode == "idle":
        # Vertical-tilted resting heavy cleaver on right side
        bx, by = 22 + ox, 8 + oy
        # Grip/shaft
        c.line(bx, by + 10, bx + 1, by + 16, p["h0"])
        c.px(bx + 1, by + 16, p["m2"])
        # Heavy notched blade
        c.rect(bx - 1, by, bx + 4, by + 10, p["m1"])
        c.vline(bx - 1, by, by + 10, p["m0"])
        c.hline(bx, bx + 3, by, p["m2"])
        c.vline(bx + 4, by + 1, by + 9, p["m3"])
        c.vline(bx + 3, by + 1, by + 9, p["m2"])
        # Deep notches along right cutting edge
        c.px(bx + 4, by + 3, None)
        c.px(bx + 3, by + 3, p["#"])
        c.px(bx + 4, by + 7, None)
        c.px(bx + 3, by + 7, p["#"])
        # Blade rivet
        c.px(bx + 1, by + 2, p["m3"])
        c.px(bx + 1, by + 8, p["m3"])
    elif mode == "cocked":
        # Attack 0: cleaver cocked back behind left shoulder (drawn before head/pauldron)
        c.line(8, 10, 11, 14, p["h0"])
        c.poly([(1, 4), (7, 3), (9, 10), (3, 12)], p["m1"])
        c.line(1, 4, 7, 3, p["m3"])
        c.line(1, 5, 2, 11, p["m2"])
        c.px(1, 7, None)
        c.px(2, 7, p["#"])
        c.px(7, 10, p["m0"])
    elif mode == "swing":
        # Attack 1: high sweeping arc overhead-right
        c.line(18, 12, 23, 6, p["h0"])
        c.poly([(17, 2), (27, 2), (28, 7), (19, 8)], p["m1"])
        c.hline(18, 26, 2, p["m3"])
        c.hline(19, 27, 3, p["m2"])
        c.px(23, 2, None)
        c.px(23, 3, p["#"])
        c.px(28, 6, p["m3"])
    elif mode == "cleave":
        # Attack 2: ferocious horizontal cleave extended right with crescent slash arc
        c.hline(18, 22, 16, p["h0"])
        c.poly([(21, 11), (29, 12), (29, 18), (20, 17)], p["m1"])
        c.hline(21, 28, 11, p["m2"])
        c.hline(21, 29, 17, p["m3"])
        c.hline(21, 28, 16, p["m3"])
        # Deep notches on cutting edge
        c.px(24, 17, None)
        c.px(24, 16, p["#"])
        c.px(27, 18, None)
        c.px(27, 17, p["#"])
        # Sweeping steel & amber slash sparks
        c.line(25, 6, 30, 10, p["m3"])
        c.line(27, 19, 30, 22, p["e1"])
    elif mode == "follow":
        # Attack 3: low heavy follow-through
        c.line(19, 18, 22, 22, p["h0"])
        c.poly([(21, 20), (29, 21), (28, 27), (20, 25)], p["m1"])
        c.line(21, 25, 28, 27, p["m3"])
        c.px(25, 26, None)
        c.px(25, 25, p["#"])


def _draw_brute_frame(anim: str, f: int) -> Image.Image:
    c = Canvas32()
    p = BRUTE_PAL

    # Pose offsets
    if anim == "idle":
        body_dy = (0, 0, 1, 0)[f]
        chest_dy = (0, -1, 0, 0)[f]
        cx = 14
        leg_l, leg_r = 0, 0
        arm_dy = (0, -1, 1, 0)[f]
    elif anim == "run":
        body_dy = (0, 1, 0, 1)[f]
        chest_dy = body_dy
        cx = 14
        leg_l = (-2, 0, 1, 0)[f]
        leg_r = (1, 0, -2, 0)[f]
        arm_dy = (1, 0, -1, 0)[f]
    else:  # attack
        cx = (15, 14, 16, 15)[f]
        body_dy = (0, -1, 1, 1)[f]
        chest_dy = body_dy
        leg_l = (0, 0, -1, 0)[f]
        leg_r = (0, -1, 0, 0)[f]
        arm_dy = 0

    # Draw cocked cleaver behind body in attack_0 so horn & pauldron remain crisp in front
    if anim == "attack" and f == 0:
        _draw_brute_cleaver(c, "cocked")

    # --- Legs & Iron War Boots (grounded at y=29) ---
    lx0, rx0 = cx - 6, cx + 2
    for side, xbase, lift in (("L", lx0, leg_l), ("R", rx0, leg_r)):
        ly = max(-2, min(0, lift))
        # Muscular thigh
        c.rect(xbase, 21 + body_dy, xbase + 3, 25 + ly, p["s1"])
        c.vline(xbase if side == "L" else xbase + 3, 21 + body_dy, 25 + ly, p["s0"])
        c.vline(xbase + (2 if side == "L" else 1), 22 + body_dy, 24 + ly, p["s2"])
        # Heavy iron greave & boot
        by0 = 25 + ly
        by1 = 29 + ly
        c.rect(xbase - 1, by0, xbase + 4, by1, p["m1"])
        c.hline(xbase, xbase + 3, by0, p["m2"])
        c.hline(xbase - 1, xbase + 4, by1, p["m0"])
        c.px(xbase + (1 if side == "L" else 2), by0 + 1, p["m3"])

    # --- Torso & Muscular Chest ---
    ty = 11 + chest_dy
    c.shaded_dome(cx - 6, ty, cx + 6, 20 + body_dy, p["s0"], p["s1"], p["s2"])
    # Center pec line & abs definition
    c.vline(cx, ty + 2, 16 + body_dy, p["s0"])
    c.hline(cx - 4, cx - 1, ty + 4, p["s0"])
    c.hline(cx + 1, cx + 4, ty + 4, p["s0"])
    c.hline(cx - 3, cx - 1, ty + 2, p["s2"])
    c.hline(cx + 1, cx + 3, ty + 2, p["s2"])
    c.px(cx - 2, ty + 6, p["s2"])
    c.px(cx + 2, ty + 6, p["s2"])

    # --- Iron Belt & Glowing Amber Skull Buckle ---
    belt_y = 19 + body_dy
    c.rect(cx - 6, belt_y, cx + 6, belt_y + 2, p["m0"])
    c.hline(cx - 5, cx + 5, belt_y, p["m1"])
    c.px(cx - 4, belt_y + 1, p["m2"])
    c.px(cx + 4, belt_y + 1, p["m2"])
    # Belt skull
    c.rect(cx - 2, belt_y - 1, cx + 2, belt_y + 2, p["h1"])
    c.hline(cx - 1, cx + 1, belt_y - 1, p["h2"])
    c.px(cx - 2, belt_y + 2, p["h0"])
    c.px(cx + 2, belt_y + 2, p["h0"])
    c.px(cx - 1, belt_y, p["e1"])
    c.px(cx + 1, belt_y, p["e1"])
    c.px(cx, belt_y + 2, p["m0"])

    # --- Spiked Iron Pauldrons ---
    py = 9 + chest_dy
    for sx0, sx1, tip_x in ((cx - 10, cx - 5, cx - 8), (cx + 5, cx + 10, cx + 8)):
        c.shaded_dome(sx0, py + 1, sx1, py + 6, p["m0"], p["m1"], p["m2"], p["m3"])
        c.hline(sx0 + 1, sx1 - 1, py + 6, p["#"])
        # Pauldron spikes
        c.vline(tip_x, py - 1, py + 1, p["m2"])
        c.px(tip_x, py - 1, p["m3"])
        c.px(tip_x + (1 if tip_x < cx else -1), py, p["m1"])

    # --- Hulking Horned Minotaur Head ---
    hy = 5 + chest_dy
    c.shaded_dome(cx - 4, hy, cx + 4, hy + 6, p["s0"], p["s1"], p["s2"])
    # Iron brow band / helm crest
    c.hline(cx - 3, cx + 3, hy, p["m1"])
    c.hline(cx - 2, cx + 2, hy, p["m2"])
    # Fierce glowing amber eyes beneath dark brow crease
    c.hline(cx - 3, cx + 3, hy + 2, p["#"])
    c.px(cx - 2, hy + 3, p["e0"])
    c.px(cx - 1, hy + 3, p["e1"])
    c.px(cx + 1, hy + 3, p["e1"])
    c.px(cx + 2, hy + 3, p["e0"])
    # Snarling jaw & ivory tusks
    c.hline(cx - 2, cx + 2, hy + 5, p["#"])
    c.px(cx - 2, hy + 5, p["h1"])
    c.px(cx + 2, hy + 5, p["h1"])
    c.px(cx, hy + 4, p["s2"])

    # --- Curved Ivory Bull Horns ---
    for sign in (-1, 1):
        hx_base = cx + sign * 4
        # Base ring
        c.rect(hx_base if sign > 0 else hx_base - 1, hy + 1, hx_base + (1 if sign > 0 else 0), hy + 2, p["h0"])
        # Sweep outward and curve up
        c.px(cx + sign * 6, hy + 1, p["h1"])
        c.px(cx + sign * 7, hy + 1, p["h1"])
        c.px(cx + sign * 7, hy, p["h1"])
        c.px(cx + sign * 8, hy, p["h2"])
        c.px(cx + sign * 8, hy - 1, p["h2"])
        c.px(cx + sign * 7, hy - 2, p["h2"])
        c.px(cx + sign * 6, hy - 3, p["h1"])
        c.px(cx + sign * 8, hy - 2, p["h1"])

    # --- Arms & Cleaver ---
    # Left off-hand fist
    lax = cx - 9
    lay = 15 + chest_dy + (1 if anim == "run" and f in (0, 1) else 0)
    c.shaded_dome(lax, lay, lax + 3, lay + 5, p["s0"], p["s1"], p["s2"])
    c.rect(lax, lay + 3, lax + 3, lay + 5, p["m1"])
    c.hline(lax + 1, lax + 2, lay + 3, p["m2"])

    # Right weapon arm + Cleaver
    if anim == "attack":
        if f == 0:
            c.shaded_dome(cx - 8, 10, cx - 5, 14, p["s0"], p["s1"], p["s2"])
        elif f == 1:
            c.shaded_dome(cx + 4, 8, cx + 8, 13, p["s0"], p["s1"], p["s2"])
            _draw_brute_cleaver(c, "swing")
        elif f == 2:
            c.shaded_dome(cx + 5, 13, cx + 10, 17, p["s0"], p["s1"], p["s2"])
            _draw_brute_cleaver(c, "cleave")
        else:
            c.shaded_dome(cx + 4, 15, cx + 8, 19, p["s0"], p["s1"], p["s2"])
            _draw_brute_cleaver(c, "follow")
    else:
        rax = cx + 6
        ray = 15 + chest_dy + arm_dy
        c.shaded_dome(rax, ray, rax + 4, ray + 5, p["s0"], p["s1"], p["s2"])
        c.rect(rax + 1, ray + 3, rax + 4, ray + 5, p["m1"])
        c.hline(rax + 1, rax + 3, ray + 3, p["m2"])
        _draw_brute_cleaver(c, "idle", ox=0, oy=chest_dy + arm_dy)

    return c.to_image()


# ===========================================================================
# 2. GOLEM — Obsidian Colossus (12 colors)
# ===========================================================================

GOLEM_PAL: dict[str, Color] = {
    "#": OUTLINE,              # 1
    "b0": _rgba("#1f1c2e"),    # 2 deep obsidian
    "b1": _rgba("#383452"),    # 3 basalt mid
    "b2": _rgba("#5a567d"),    # 4 lit stone plate
    "b3": _rgba("#9996b8"),    # 5 bevel highlights
    "f0": _rgba("#c45114"),    # 6 molten fissure outer
    "f1": _rgba("#e67e22"),    # 7 molten amber
    "f2": _rgba("#ffd15c"),    # 8 bright gold core
    "f3": _rgba("#fff5b8"),    # 9 white-hot center
    "g0": _rgba("#234d2d"),    # 10 moss shadow
    "g1": _rgba("#3b7a47"),    # 11 mossy emerald
    "g2": _rgba("#68ad64"),    # 12 moss highlight
}


def _draw_golem_frame(anim: str, f: int) -> Image.Image:
    c = Canvas32()
    p = GOLEM_PAL

    if anim == "idle":
        torso_dy = (0, 0, 1, 0)[f]
        stone_dy = (0, -1, -1, 1)[f]
        core_lvl = (1, 2, 3, 2)[f]
        fist_l_dy = (0, 1, 1, 0)[f]
        fist_r_dy = (0, 1, 1, 0)[f]
        leg_l, leg_r = 0, 0
    elif anim == "run":
        torso_dy = (0, 1, 0, 1)[f]
        stone_dy = (-1, 1, -1, 1)[f]
        core_lvl = 2
        fist_l_dy = (1, 0, -2, 0)[f]
        fist_r_dy = (-2, 0, 1, 0)[f]
        leg_l = (-2, 0, 1, 0)[f]
        leg_r = (1, 0, -2, 0)[f]
    else:  # attack: seismic double-fist raise -> ground slam
        torso_dy = (0, -1, 3, 2)[f]
        stone_dy = (-1, -2, 1, 0)[f]
        core_lvl = (2, 3, 3, 1)[f]
        fist_l_dy = 0
        fist_r_dy = 0
        leg_l = 0
        leg_r = 0

    cx = 15
    core_col = (p["f1"], p["f1"], p["f2"], p["f3"])[core_lvl]
    seam_col = p["f1"] if core_lvl >= 2 else p["f0"]

    # --- Pillar Legs & Boulder Feet ---
    for side, lx, lift in (("L", 9, leg_l), ("R", 17, leg_r)):
        ly = max(-2, min(0, lift))
        y0 = 21 + torso_dy
        y1 = 29 + ly
        c.rect(lx, y0, lx + 5, y1, p["b1"])
        c.vline(lx if side == "L" else lx + 5, y0, y1, p["b0"])
        c.hline(lx + 1, lx + 4, y0 + 1, p["b2"])
        c.hline(lx, lx + 5, y1, p["b0"])
        c.px(lx + 2, y0 + 3, seam_col)
        c.px(lx + 3, y0 + 4, p["f2"] if core_lvl >= 2 else p["f1"])
        # Asymmetric moss patch on right knee
        if side == "R":
            c.rect(lx + 2, y0 + 1, lx + 4, y0 + 3, p["g1"])
            c.px(lx + 3, y0 + 1, p["g2"])
            c.px(lx + 4, y0 + 3, p["g0"])

    # --- Broad Basalt Chest (stepped craggy shoulders + rugged waist) ---
    ty = 10 + torso_dy
    c.poly([(7, ty + 1), (10, ty), (20, ty), (23, ty + 1), (20, ty + 11), (10, ty + 11)], p["b1"])
    c.hline(10, 20, ty, p["b3"])
    c.hline(8, 22, ty + 1, p["b2"])
    c.hline(9, 21, ty + 2, p["b2"])
    # Stepped craggy side edges
    c.line(7, ty + 2, 10, ty + 11, p["b0"])
    c.line(23, ty + 2, 20, ty + 11, p["b0"])
    c.hline(10, 20, ty + 11, p["b0"])
    # Belt/pelvis stone plate
    c.rect(11, ty + 9, 19, ty + 11, p["b0"])
    c.hline(12, 18, ty + 9, p["b2"])

    # Molten Fissure Seams & Pulsing Chest Furnace Core (organic jagged fractures)
    c.rect(14, ty + 4, 16, ty + 6, p["f0"])
    c.px(15, ty + 5, core_col)
    c.px(14, ty + 5, p["f2"] if core_lvl >= 2 else p["f1"])
    c.px(16, ty + 5, p["f2"] if core_lvl >= 2 else p["f1"])
    if core_lvl >= 3:
        c.px(15, ty + 4, p["f2"])
        c.px(15, ty + 6, p["f2"])
    # Jagged volcanic crack veins
    for vx, vy in ((13, ty + 4), (12, ty + 3), (11, ty + 4), (10, ty + 3)):
        c.px(vx, vy, seam_col)
    for vx, vy in ((17, ty + 5), (18, ty + 4), (19, ty + 4), (20, ty + 2), (21, ty + 2)):
        c.px(vx, vy, seam_col)
    for vx, vy in ((13, ty + 7), (12, ty + 8), (12, ty + 9)):
        c.px(vx, vy, seam_col)
    for vx, vy in ((17, ty + 7), (18, ty + 8), (19, ty + 8)):
        c.px(vx, vy, seam_col)

    # Asymmetric mossy emerald patch on left shoulder plate
    c.rect(8, ty + 1, 11, ty + 3, p["g1"])
    c.hline(8, 10, ty + 1, p["g2"])
    c.px(9, ty, p["g2"])
    c.px(8, ty + 3, p["g0"])
    c.px(11, ty + 3, p["g0"])

    # --- Monolithic Faceted Head ---
    hy = 4 + torso_dy
    c.poly([(12, hy), (18, hy), (19, hy + 2), (19, hy + 5), (11, hy + 5), (11, hy + 2)], p["b1"])
    c.hline(12, 18, hy, p["b3"])
    c.hline(11, 19, hy + 1, p["b2"])
    c.vline(11, hy + 2, hy + 5, p["b0"])
    c.vline(19, hy + 2, hy + 5, p["b0"])
    c.hline(12, 18, hy + 5, p["#"])
    # Glowing molten eye visor slit
    c.hline(12, 18, hy + 3, p["f0"])
    c.hline(13, 17, hy + 3, p["f2"])
    c.px(15, hy + 3, p["f3"])

    # --- Floating Angular Shoulder Monoliths ---
    for sx0, sx1 in ((3, 6), (24, 27)):
        sy = 6 + stone_dy
        c.poly([(sx0 + 1, sy), (sx1, sy + 1), (sx1, sy + 4), (sx0 + 1, sy + 5), (sx0, sy + 2)], p["b1"])
        c.hline(sx0 + 1, sx1 - 1, sy, p["b3"])
        c.hline(sx0, sx1, sy + 1, p["b2"])
        c.hline(sx0 + 1, sx1, sy + 4, p["b0"])
        c.px(sx0 + 1, sy + 2, seam_col)
        c.px(sx0 + 2, sy + 3, p["f2"])

    # --- Giant Boulder-Fists ---
    if anim == "attack":
        if f == 0:
            # Raising fists to shoulder height
            for fx0 in (2, 23):
                c.shaded_dome(fx0, 10, fx0 + 5, 16, p["b0"], p["b1"], p["b2"], p["b3"])
                c.line(fx0 + 1, 13, fx0 + 4, 14, p["f1"])
        elif f == 1:
            # Hoisted high overhead!
            for fx0 in (5, 20):
                c.shaded_dome(fx0, 1, fx0 + 5, 7, p["b0"], p["b1"], p["b2"], p["b3"])
                c.line(fx0 + 1, 4, fx0 + 4, 4, p["f2"])
                c.px(fx0 + 2, 5, p["f3"])
        elif f == 2:
            # Seismic ground-slam smash!
            for fx0 in (2, 23):
                c.shaded_dome(fx0, 22, fx0 + 6, 29, p["b0"], p["b1"], p["b2"], p["b3"])
                c.line(fx0 + 1, 26, fx0 + 5, 26, p["f2"])
                c.px(fx0 + 3, 27, p["f3"])
            # Jagged erupting molten shockwave cracks & flying stone chips
            c.hline(9, 12, 28, p["f1"])
            c.hline(19, 22, 28, p["f1"])
            c.px(10, 27, p["f2"])
            c.px(20, 27, p["f2"])
            c.px(15, 28, p["f3"])
            c.px(1, 24, p["b2"])
            c.px(30, 24, p["b2"])
            c.px(8, 25, p["f2"])
            c.px(22, 25, p["f2"])
        else:
            # Heavy slam recoil
            for fx0 in (2, 23):
                c.shaded_dome(fx0, 19, fx0 + 5, 26, p["b0"], p["b1"], p["b2"], p["b3"])
                c.line(fx0 + 1, 23, fx0 + 4, 24, p["f1"])
    else:
        for side, fx0, fdy in (("L", 2, fist_l_dy), ("R", 24, fist_r_dy)):
            fy = 15 + torso_dy + fdy
            c.shaded_dome(fx0, fy, fx0 + 5, fy + 8, p["b0"], p["b1"], p["b2"], p["b3"])
            c.line(fx0 + 1, fy + 4, fx0 + 4, fy + 5, seam_col)
            c.px(fx0 + 2, fy + 5, p["f2"])
            c.px(fx0 + 3, fy + 6, p["f1"])

    return c.to_image()


# ===========================================================================
# 3. SHADE — Phantom Lord (14 colors)
# ===========================================================================

SHADE_PAL: dict[str, Color] = {
    "#": OUTLINE,              # 1
    "v0": _rgba("#1a142e"),    # 2 abyssal shroud shadow
    "v1": _rgba("#352659"),    # 3 dark dusk-violet
    "v2": _rgba("#624699"),    # 4 mid violet
    "v3": _rgba("#9c7ee0"),    # 5 lit shroud top-center
    "v4": _rgba("#cbb5ff"),    # 6 rim fold highlight
    "k0": _rgba("#7a7068"),    # 7 bone shadow
    "k1": _rgba("#bfb6a8"),    # 8 pale bone mid
    "k2": _rgba("#f5eee4"),    # 9 pale bone lit
    "c0": _rgba("#1f7ea8"),    # 10 deep cyan
    "c1": _rgba("#4ce0ff"),    # 11 icy cyan eyes/wisps/edge
    "c2": _rgba("#d6fbff"),    # 12 white-cyan core
    "i0": _rgba("#29263d"),    # 13 scythe shaft dark
    "i1": _rgba("#585278"),    # 14 scythe shaft mid
}


def _draw_wisp(c: Canvas32, cx: int, cy: int, tail_dy: int = 0) -> None:
    p = SHADE_PAL
    c.px(cx, cy - 2 + tail_dy, p["c0"])
    c.px(cx, cy - 1, p["c1"])
    c.rect(cx - 1, cy, cx + 1, cy + 1, p["c1"])
    c.px(cx, cy, p["c2"])
    c.px(cx, cy + 2, p["c0"])


def _draw_shade_frame(anim: str, f: int) -> Image.Image:
    c = Canvas32()
    p = SHADE_PAL

    if anim == "idle":
        bob = (0, -1, 0, 1)[f]
        cx = 13
        lean = 0
        tail_wave = (0, 1, 0, -1)[f]
    elif anim == "run":
        bob = (-1, 0, -1, 0)[f]
        cx = 16
        lean = 2
        tail_wave = (-2, -1, -2, -1)[f]
    else:  # attack
        bob = (0, -1, 0, 1)[f]
        cx = (12, 14, 17, 15)[f]
        lean = (-1, 0, 2, 1)[f]
        tail_wave = (-1, 0, -2, -1)[f]

    # --- Layered Tattered Dusk-Violet Cloak ---
    hood_y = 4 + bob
    robe_y = 12 + bob
    # Mantle & upper robe
    c.poly(
        [
            (cx - 5, robe_y),
            (cx + 5, robe_y),
            (cx + 8 - (1 if lean > 0 else 0), robe_y + 11),
            (cx - 8 - lean * 2, robe_y + 11),
        ],
        p["v1"],
    )
    # Center-overhead shroud folds
    c.poly(
        [
            (cx - 3, robe_y),
            (cx + 3, robe_y),
            (cx + 4, robe_y + 10),
            (cx - 4 - lean, robe_y + 10),
        ],
        p["v2"],
    )
    c.poly(
        [
            (cx - 1, robe_y),
            (cx + 1, robe_y),
            (cx + 2, robe_y + 7),
            (cx - 2, robe_y + 7),
        ],
        p["v3"],
    )
    c.hline(cx - 2, cx + 2, robe_y, p["v4"])
    # Deep shadow folds
    c.vline(cx - 5 - lean, robe_y + 2, robe_y + 9, p["v0"])
    c.vline(cx + 5, robe_y + 2, robe_y + 9, p["v0"])

    # Jagged billowing bottom cloak tatters (floating, no feet!)
    tatter_tips = [
        (cx - 7 - lean * 2 + tail_wave, robe_y + 15),
        (cx - 3 - lean + tail_wave, robe_y + 16),
        (cx + 1 - lean + (tail_wave // 2), robe_y + 15),
        (cx + 5 + tail_wave, robe_y + 14),
    ]
    for tx, ty in tatter_tips:
        ty = min(29, ty)
        tx = max(2, min(28, tx))
        c.line(tx + lean, robe_y + 10, tx, ty, p["v1"])
        c.px(tx, ty, p["v0"])
        c.px(tx + (1 if tx < cx else -1), ty - 2, p["v2"])

    # --- Deep Cowl Hood ---
    c.shaded_dome(cx - 5, hood_y, cx + 5, hood_y + 8, p["v0"], p["v1"], p["v3"], p["v4"])
    c.rect(cx - 3, hood_y + 2, cx + 3, hood_y + 7, p["v0"])

    # --- Floating Horned Pale-Bone Reaper Mask ---
    # Curved bone horns rising from crown
    for sign in (-1, 1):
        c.px(cx + sign * 3, hood_y + 1, p["k1"])
        c.px(cx + sign * 4, hood_y, p["k2"])
        c.px(cx + sign * 4, hood_y - 1, p["k2"])
        c.px(cx + sign * 3, hood_y - 2, p["k1"])
    # Skull mask face
    c.rect(cx - 2, hood_y + 2, cx + 2, hood_y + 6, p["k1"])
    c.hline(cx - 2, cx + 2, hood_y + 2, p["k2"])
    c.px(cx, hood_y + 3, p["k2"])
    c.px(cx - 2, hood_y + 6, p["k0"])
    c.px(cx + 2, hood_y + 6, p["k0"])
    c.px(cx, hood_y + 7, p["k0"])
    # Hollow sockets with piercing icy-cyan eyes
    c.px(cx - 1, hood_y + 4, p["c1"])
    c.px(cx + 1, hood_y + 4, p["c1"])
    c.px(cx - 2, hood_y + 4, p["c0"])
    c.px(cx + 2, hood_y + 4, p["c0"])
    # Nasal slit & jaw teeth
    c.px(cx, hood_y + 5, p["v0"])
    c.px(cx - 1, hood_y + 7, p["k2"])
    c.px(cx + 1, hood_y + 7, p["k2"])

    # --- Twin Orbiting Ghostly Flame Wisps ---
    if anim == "idle":
        w_l_y = 14 + (0, -2, 0, 2)[f]
        w_r_y = 14 + (0, 2, 0, -2)[f]
        _draw_wisp(c, 3, w_l_y, tail_dy=(-1 if f % 2 else 0))
        _draw_wisp(c, 27, w_r_y, tail_dy=(0 if f % 2 else -1))
    elif anim == "run":
        _draw_wisp(c, 3, 10 + (f % 2), tail_dy=-1)
        _draw_wisp(c, 7, 21 - (f % 2), tail_dy=0)
    else:
        _draw_wisp(c, 3, 12 + (f % 2))
        _draw_wisp(c, 27 if f != 2 else 5, 11 + (f % 2))

    # --- Skeletal Claw Hands & Sweeping Shadow-Scythe ---
    if anim == "attack":
        if f == 0:
            # Drawing scythe wide back to the left
            c.line(5, 22, 13, 8, p["i1"])
            c.line(5, 23, 13, 9, p["i0"])
            c.poly([(13, 8), (6, 2), (2, 6), (9, 9)], p["v0"])
            c.line(6, 2, 2, 6, p["c1"])
            c.px(3, 4, p["c2"])
            c.rect(cx - 4, robe_y + 3, cx - 2, robe_y + 4, p["k2"])
        elif f == 1:
            # High sweep overhead-right (clear of skull mask)
            c.line(15, 17, 25, 5, p["i1"])
            c.poly([(25, 5), (20, 1), (16, 2), (22, 6)], p["v0"])
            c.line(20, 1, 16, 2, p["c1"])
            c.px(18, 2, p["c2"])
            c.rect(cx + 2, robe_y + 1, cx + 4, robe_y + 2, p["k2"])
        elif f == 2:
            # Lunging slash arc right!
            c.line(15, 16, 27, 13, p["i1"])
            c.poly([(27, 13), (24, 21), (19, 25), (23, 16)], p["v0"])
            c.line(27, 13, 19, 25, p["c1"])
            # Luminous crescent slash trail
            c.line(23, 5, 29, 10, p["c1"])
            c.line(29, 10, 28, 19, p["c2"])
            c.line(28, 19, 21, 26, p["c1"])
            c.px(29, 14, p["c2"])
            c.rect(cx + 3, robe_y + 3, cx + 5, robe_y + 4, p["k2"])
        else:
            # Follow-through recovery
            c.line(15, 18, 25, 24, p["i1"])
            c.poly([(25, 24), (19, 28), (15, 27), (21, 24)], p["v0"])
            c.line(19, 28, 15, 27, p["c1"])
            c.rect(cx + 2, robe_y + 4, cx + 4, robe_y + 5, p["k1"])
    elif anim == "run":
        # Scythe held trailing boldly behind during phantom dash
        c.line(5, 21 + bob, 22, 11 + bob, p["i1"])
        c.line(5, 22 + bob, 22, 12 + bob, p["i0"])
        c.poly([(5, 21 + bob), (2, 12 + bob), (6, 8 + bob), (8, 18 + bob)], p["v0"])
        c.line(2, 12 + bob, 6, 8 + bob, p["c1"])
        c.px(3, 10 + bob, p["c2"])
        c.px(5, 9 + bob, p["c2"])
        c.rect(cx + 2, robe_y + 2, cx + 4, robe_y + 3, p["k2"])
    else:
        # Tall vertical-sweeping shadow-scythe on right side (blade sweeps right, keeping skull clear!)
        sx = 22
        c.vline(sx, 6 + bob, 26 + bob, p["i1"])
        c.vline(sx - 1, 8 + bob, 25 + bob, p["i0"])
        # Sweeping crescent blade curving outward-right
        c.poly([(sx, 5 + bob), (28, 3 + bob), (29, 8 + bob), (sx + 2, 7 + bob)], p["v0"])
        c.line(28, 3 + bob, 29, 8 + bob, p["c1"])
        c.line(sx + 1, 5 + bob, 28, 3 + bob, p["c1"])
        c.px(28, 4 + bob, p["c2"])
        c.px(29, 6 + bob, p["c2"])
        # Skeletal claw gripping shaft
        c.rect(sx - 2, 16 + bob, sx, 17 + bob, p["k2"])
        c.px(sx - 2, 18 + bob, p["k1"])
        # Left claw extended slightly
        c.rect(cx - 5, 16 + bob, cx - 3, 17 + bob, p["k1"])
        c.px(cx - 5, 17 + bob, p["k2"])

    return c.to_image()


# ===========================================================================
# 4. YETI — Frost Behemoth (12 colors)
# ===========================================================================

YETI_PAL: dict[str, Color] = {
    "#": OUTLINE,              # 1
    "f0": _rgba("#2d4a70"),    # 2 deep glacial fur shadow
    "f1": _rgba("#5d8ab8"),    # 3 ice-blue fur mid
    "f2": _rgba("#a3c9e8"),    # 4 pale frost fur
    "f3": _rgba("#eef7ff"),    # 5 snow-white top-center tufts
    "d0": _rgba("#232b40"),    # 6 dark slate muzzle/palms
    "d1": _rgba("#3e4c6b"),    # 7 slate brow mid
    "i0": _rgba("#1f6ea8"),    # 8 deep ice crystal
    "i1": _rgba("#40bfff"),    # 9 glowing ice-blue eyes & horns
    "i2": _rgba("#a8e8ff"),    # 10 crystal highlight
    "i3": _rgba("#ffffff"),    # 11 pure white frost spec
    "t0": _rgba("#cad9e8"),    # 12 fangs & claws
}


def _draw_ice_boulder(c: Canvas32, cx: int, cy: int) -> None:
    p = YETI_PAL
    c.poly([(cx - 4, cy - 3), (cx + 1, cy - 5), (cx + 5, cy - 1), (cx + 3, cy + 4), (cx - 3, cy + 3)], p["i1"])
    c.poly([(cx - 3, cy - 3), (cx + 1, cy - 4), (cx + 3, cy - 1), (cx - 1, cy)], p["i2"])
    c.hline(cx - 2, cx + 1, cy - 4, p["i3"])
    c.hline(cx - 3, cx + 2, cy + 3, p["i0"])
    c.px(cx + 4, cy + 1, p["i0"])


def _draw_yeti_frame(anim: str, f: int) -> Image.Image:
    c = Canvas32()
    p = YETI_PAL

    if anim == "idle":
        dy = (0, -1, 0, 0)[f]
        tuft_shift = (0, 1, 0, -1)[f]
        leg_l, leg_r = 0, 0
    elif anim == "run":
        dy = (0, -1, 0, 1)[f]
        tuft_shift = (0, 1, 0, -1)[f]
        leg_l = (-2, 0, 1, 0)[f]
        leg_r = (1, 0, -2, 0)[f]
    else:  # attack
        dy = (2, -1, 1, 0)[f]
        tuft_shift = 0
        leg_l = 0
        leg_r = 0

    cx = 15

    # --- Sturdy Hind Legs ---
    for side, lx, lift in (("L", 9, leg_l), ("R", 17, leg_r)):
        ly = max(-2, min(0, lift))
        c.rect(lx, 21 + dy, lx + 5, 29 + ly, p["f1"])
        c.vline(lx if side == "L" else lx + 5, 21 + dy, 29 + ly, p["f0"])
        c.hline(lx + 1, lx + 4, 22 + dy, p["f2"])
        # Claws
        c.px(lx + 1, 29 + ly, p["t0"])
        c.px(lx + 3, 29 + ly, p["t0"])
        c.px(lx + 4, 29 + ly, p["t0"])

    # --- Massive Shaggy Hunchback Torso & Shoulders ---
    ty = 7 + dy
    c.shaded_dome(5, ty, 25, 22 + dy, p["f0"], p["f1"], p["f2"], p["f3"])
    # Shaggy layered fur tufts along top shoulders & organic V-shaped chest fur clusters
    for tx in (7, 10, 13, 17, 20, 23):
        c.px(tx, ty - 1, p["f3"] if 10 <= tx <= 20 else p["f2"])
    # Organic layered fur mane & chest V-tufts (no polka-dots!)
    c.poly([(9, ty + 4), (21, ty + 4), (18, ty + 8), (15, ty + 9), (12, ty + 8)], p["f3"])
    c.hline(10, 20, ty + 5, p["f2"])
    c.px(11, ty + 8, p["f0"])
    c.px(15, ty + 9, p["f0"])
    c.px(19, ty + 8, p["f0"])
    c.hline(12 + tuft_shift, 14 + tuft_shift, ty + 11, p["f2"])
    c.hline(16 - tuft_shift, 18 - tuft_shift, ty + 11, p["f2"])
    c.px(13 + tuft_shift, ty + 12, p["f0"])
    c.px(17 - tuft_shift, ty + 12, p["f0"])

    # --- Shoulder Icicle Spines ---
    for sign, sx in ((-1, 6), (1, 24)):
        c.vline(sx, ty - 3, ty, p["i1"])
        c.px(sx, ty - 3, p["i3"])
        c.px(sx, ty - 2, p["i2"])
        c.vline(sx + sign * 2, ty - 2, ty + 1, p["i1"])
        c.px(sx + sign * 2, ty - 2, p["i2"])
        c.px(sx - sign, ty, p["i0"])

    # --- Heavy Furrowed Yeti Head ---
    hy = 6 + dy
    c.shaded_dome(10, hy, 20, hy + 8, p["f1"], p["f2"], p["f3"])
    # Dark slate face/brow
    c.rect(12, hy + 2, 18, hy + 6, p["d1"])
    c.hline(12, 18, hy + 2, p["d0"])
    c.hline(13, 17, hy + 6, p["d0"])
    # Glowing ice-blue eyes beneath heavy brow
    c.hline(12, 18, hy + 3, p["#"])
    c.px(13, hy + 4, p["i1"])
    c.px(14, hy + 4, p["i3"])
    c.px(16, hy + 4, p["i3"])
    c.px(17, hy + 4, p["i1"])
    # Snarling mouth & underbite fangs
    c.hline(13, 17, hy + 6, p["#"])
    c.px(13, hy + 6, p["t0"])
    c.px(17, hy + 6, p["t0"])

    # --- Sweeping Frosted Ice-Horns ---
    for sign in (-1, 1):
        c.px(cx + sign * 5, hy + 2, p["i0"])
        c.px(cx + sign * 6, hy + 1, p["i1"])
        c.px(cx + sign * 7, hy, p["i2"])
        c.px(cx + sign * 7, hy - 1, p["i3"])
        c.px(cx + sign * 6, hy - 2, p["i2"])

    # --- Huge Knuckle-Walking Forelimbs ---
    if anim == "attack":
        if f == 0:
            # Crouching low gripping jagged ice boulder in front
            for ax0 in (3, 23):
                c.shaded_dome(ax0, 15, ax0 + 5, 25, p["f0"], p["f1"], p["f2"])
                c.rect(ax0 + 1, 22, ax0 + 4, 25, p["d0"])
            _draw_ice_boulder(c, 16, 23)
        elif f == 1:
            # Hoisting crystalline ice boulder high overhead!
            for ax0 in (7, 19):
                c.shaded_dome(ax0, 6, ax0 + 4, 15, p["f0"], p["f1"], p["f2"])
            _draw_ice_boulder(c, 15, 6)
        elif f == 2:
            # Hurling/slamming bigger jagged ice boulder forward-right with frost shards!
            c.shaded_dome(3, 13, 8, 22, p["f0"], p["f1"], p["f2"])
            c.shaded_dome(17, 12, 22, 18, p["f0"], p["f1"], p["f2"])
            _draw_ice_boulder(c, 25, 16)
            c.px(25, 11, p["i3"])
            c.px(29, 12, p["i2"])
            c.px(29, 20, p["i2"])
            c.px(22, 21, p["i1"])
        else:
            # Follow-through roar
            for ax0 in (2, 23):
                c.shaded_dome(ax0, 12, ax0 + 5, 22, p["f0"], p["f1"], p["f2"])
                c.px(ax0 + 2, 22, p["t0"])
    else:
        l_arm_dy = (0, 0, 0, 0)[f] if anim == "idle" else (-2, -1, 1, 0)[f]
        r_arm_dy = (0, 0, 0, 0)[f] if anim == "idle" else (1, 0, -2, -1)[f]
        for ax0, ady in ((2, l_arm_dy), (23, r_arm_dy)):
            ay0 = 13 + dy + ady
            ay1 = min(29, 26 + dy + ady)
            c.shaded_dome(ax0, ay0, ax0 + 5, ay1, p["f0"], p["f1"], p["f2"], p["f3"])
            # Shaggy forearm tufts
            c.px(ax0 + 1, ay0 + 4, p["f3"])
            c.px(ax0 + 3, ay0 + 6, p["f2"])
            # Dark knuckle-walk hand + claws
            c.rect(ax0 + 1, ay1 - 3, ax0 + 4, ay1, p["d0"])
            c.hline(ax0 + 1, ax0 + 4, ay1 - 3, p["d1"])
            c.px(ax0 + 1, ay1, p["t0"])
            c.px(ax0 + 3, ay1, p["t0"])

    return c.to_image()


# ===========================================================================
# 5. SAPPER — Demolition King (14 colors)
# ===========================================================================

SAPPER_PAL: dict[str, Color] = {
    "#": OUTLINE,              # 1
    "g0": _rgba("#264d36"),    # 2 goblin skin shadow
    "g1": _rgba("#45804f"),    # 3 goblin skin mid
    "g2": _rgba("#72b568"),    # 4 goblin skin lit
    "i0": _rgba("#242836"),    # 5 dark iron helm/bomb
    "i1": _rgba("#495169"),    # 6 mid iron
    "i2": _rgba("#828eab"),    # 7 lit iron
    "b0": _rgba("#8a5518"),    # 8 brass shadow
    "b1": _rgba("#d99d2b"),    # 9 brass rim/crown/band
    "b2": _rgba("#ffe066"),    # 10 gold glint / bright spark
    "l0": _rgba("#7ee8fa"),    # 11 goggle cyan lenses
    "l1": _rgba("#5c3324"),    # 12 leather shadow
    "l2": _rgba("#995a3d"),    # 13 leather bandolier/gloves
    "s0": _rgba("#ff5e2b"),    # 14 orange fuse spark
}


def _draw_mega_bomb(c: Canvas32, cx: int, cy: int, spark_phase: int, big_flare: bool = False) -> None:
    p = SAPPER_PAL
    # Oversized black-iron & brass-banded royal mega-bomb
    c.shaded_dome(cx - 4, cy - 4, cx + 4, cy + 4, p["i0"], p["i1"], p["i2"])
    # Brass belly band & royal collar
    c.hline(cx - 4, cx + 4, cy, p["b1"])
    c.hline(cx - 2, cx + 2, cy, p["b2"])
    c.px(cx - 4, cy, p["b0"])
    c.px(cx + 4, cy, p["b0"])
    c.rect(cx - 1, cy - 5, cx + 1, cy - 4, p["b1"])
    c.px(cx, cy - 5, p["b2"])
    # Fuse cord
    c.px(cx + 1, cy - 6, p["l2"])
    c.px(cx + 2, cy - 7, p["l1"])
    # Sputtering bright sparks (connected cleanly so outline stays cohesive)
    sx, sy = cx + 3, cy - 7
    if big_flare:
        c.rect(sx - 1, sy - 2, sx + 1, sy, p["s0"])
        c.px(sx, sy - 1, p["b2"])
        c.px(sx - 1, sy - 2, p["b2"])
        c.px(sx + 2, sy - 1, p["b2"])
        c.px(sx, sy - 3, p["s0"])
    else:
        if spark_phase % 2 == 0:
            c.px(sx, sy, p["s0"])
            c.px(sx + 1, sy - 1, p["b2"])
            c.px(sx, sy - 1, p["s0"])
        else:
            c.px(sx, sy, p["b2"])
            c.px(sx - 1, sy - 1, p["s0"])
            c.px(sx + 1, sy, p["s0"])


def _draw_sapper_frame(anim: str, f: int) -> Image.Image:
    c = Canvas32()
    p = SAPPER_PAL

    if anim == "idle":
        dy = (0, 1, 0, 1)[f]
        leg_l, leg_r = 0, 0
    elif anim == "run":
        dy = (0, 1, 0, 1)[f]
        leg_l = (-2, 0, 1, 0)[f]
        leg_r = (1, 0, -2, 0)[f]
    else:  # attack
        dy = (1, 2, 0, 1)[f]
        leg_l = 0
        leg_r = 0

    cx = 13

    # --- Short Sturdy Boots ---
    for side, lx, lift in (("L", cx - 5, leg_l), ("R", cx + 1, leg_r)):
        ly = max(-2, min(0, lift))
        c.rect(lx, 24 + dy, lx + 4, 29 + ly, p["i0"])
        c.hline(lx, lx + 4, 24 + dy, p["i1"])
        c.hline(lx + 1, lx + 3, 25 + dy, p["i2"])
        c.px(lx + 2, 26 + dy, p["b1"])

    # --- Bulky Armored Torso & Bomb Bandolier ---
    ty = 15 + dy
    c.shaded_dome(cx - 7, ty, cx + 7, 24 + dy, p["i0"], p["i1"], p["i2"])
    # Strapped leather bandolier diagonally across chest
    c.line(cx - 5, ty + 1, cx + 5, ty + 8, p["l2"])
    c.line(cx - 6, ty + 2, cx + 4, ty + 9, p["l1"])
    # Mini grenades along bandolier
    for gx, gy in ((cx - 3, ty + 3), (cx, ty + 5), (cx + 3, ty + 7)):
        c.px(gx, gy, p["b1"])
        c.px(gx - 1, gy + 1, p["i0"])
    # Brass belt buckle
    c.hline(cx - 6, cx + 6, 22 + dy, p["l1"])
    c.rect(cx - 1, 21 + dy, cx + 1, 23 + dy, p["b1"])
    c.px(cx, 22 + dy, p["b2"])

    # --- Wide Goblin Head, Pointed Ears & Toothy Grin ---
    hy = 8 + dy
    # Pointed goblin ears jutting left & right
    c.poly([(cx - 6, hy + 2), (cx - 10, hy + 1), (cx - 7, hy + 5)], p["g1"])
    c.hline(cx - 9, cx - 7, hy + 1, p["g2"])
    c.poly([(cx + 6, hy + 2), (cx + 10, hy + 1), (cx + 7, hy + 5)], p["g1"])
    c.hline(cx + 7, cx + 9, hy + 1, p["g2"])

    # Goblin head lower jaw & nose
    c.shaded_dome(cx - 6, hy, cx + 6, hy + 7, p["g0"], p["g1"], p["g2"])
    c.rect(cx - 1, hy + 3, cx + 1, hy + 4, p["g2"])
    # Manic toothy grin
    c.hline(cx - 3, cx + 3, hy + 6, p["#"])
    c.px(cx - 2, hy + 6, p["b2"])  # gold tooth!
    c.px(cx + 1, hy + 6, p["i2"])

    # --- Spiked Iron Blast-Helm & Brass Royal Crown ---
    c.shaded_dome(cx - 6, hy - 3, cx + 6, hy + 2, p["i0"], p["i1"], p["i2"])
    # Brass crown crest on top-center
    c.hline(cx - 3, cx + 3, hy - 3, p["b1"])
    c.px(cx - 3, hy - 4, p["b2"])
    c.px(cx, hy - 5, p["b2"])
    c.px(cx + 3, hy - 4, p["b2"])
    c.px(cx, hy - 4, p["b1"])
    # Side iron spikes
    c.px(cx - 7, hy - 1, p["i2"])
    c.px(cx + 7, hy - 1, p["i2"])

    # --- Brass-Rimmed Aviator Blast Goggles (chunky 2x2 lenses) ---
    for gx in (cx - 4, cx + 1):
        c.rect(gx, hy - 1, gx + 3, hy + 2, p["b1"])
        c.rect(gx + 1, hy, gx + 2, hy + 1, p["l0"])
        c.px(gx + 1, hy - 1, p["b2"])
    c.px(cx, hy + 1, p["b0"])  # goggle bridge

    # --- Arms & Royal Mega-Bomb ---
    if anim == "attack":
        if f == 0:
            # Winding up low
            c.rect(cx + 4, ty + 3, cx + 7, ty + 6, p["l2"])
            _draw_mega_bomb(c, 22, 20, f)
        elif f == 1:
            # Hoisting mega-bomb high overhead-right!
            c.rect(cx + 3, hy - 1, cx + 6, hy + 2, p["l2"])
            c.rect(cx - 6, ty - 1, cx - 4, ty + 2, p["l2"])
            _draw_mega_bomb(c, 22, 11, f, big_flare=True)
        elif f == 2:
            # Pitching mega-bomb forward-right with launch spark trail!
            c.rect(cx + 4, ty, cx + 8, ty + 3, p["g1"])
            c.rect(cx + 7, ty, cx + 9, ty + 3, p["l2"])
            c.line(18, 12, 20, 13, p["s0"])
            _draw_mega_bomb(c, 25, 13, f, big_flare=True)
        else:
            # Triumphant cackling arms-up celebration!
            c.rect(cx - 8, ty - 3, cx - 6, ty + 1, p["l2"])
            c.rect(cx + 6, ty - 3, cx + 8, ty + 1, p["l2"])
            c.px(cx - 7, ty - 4, p["b2"])
            c.px(cx + 7, ty - 4, p["b2"])
    else:
        b_dx = (0, 0, 1, 0)[f] if anim == "run" else 0
        b_dy = (0, 1, 0, 1)[f]
        # Left arm reaching across to cradle bomb
        c.rect(cx - 8, ty + 2, cx - 5, ty + 6, p["g1"])
        c.rect(cx - 6, ty + 4, cx - 4, ty + 6, p["l2"])
        # Right arm holding mega-bomb
        c.rect(cx + 5, ty + 2, cx + 8, ty + 5, p["l2"])
        _draw_mega_bomb(c, 22 + b_dx, 18 + b_dy, f)

    return c.to_image()


# ===========================================================================
# 6. TANK — Siege Dreadnought (13 colors)
# ===========================================================================

TANK_PAL: dict[str, Color] = {
    "#": OUTLINE,              # 1
    "g0": _rgba("#1e1d29"),    # 2 deep gunmetal / tread shadow
    "g1": _rgba("#3a384d"),    # 3 gunmetal mid
    "g2": _rgba("#62607d"),    # 4 lit gunmetal armor
    "g3": _rgba("#9896b5"),    # 5 top-center bevel highlight
    "b0": _rgba("#6b4714"),    # 6 brass shadow
    "b1": _rgba("#9c6e24"),    # 7 brass mid
    "b2": _rgba("#e8b838"),    # 8 brass cupola & rivets
    "b3": _rgba("#fff099"),    # 9 brass gleam / muzzle core
    "v0": _rgba("#b83b14"),    # 10 deep orange glow
    "v1": _rgba("#ff8822"),    # 11 glowing orange viewport & flame
    "s0": _rgba("#9aa3b5"),    # 12 steam shadow
    "s1": _rgba("#e6edf5"),    # 13 steam bright
}


def _draw_steam_puff(c: Canvas32, phase: int, x_base: int, y_base: int) -> None:
    p = TANK_PAL
    if phase == 0:
        c.rect(x_base, y_base - 2, x_base + 2, y_base - 1, p["s1"])
        c.px(x_base, y_base - 1, p["s0"])
    elif phase == 1:
        c.rect(x_base - 1, y_base - 4, x_base + 2, y_base - 2, p["s1"])
        c.hline(x_base - 1, x_base + 2, y_base - 2, p["s0"])
    elif phase == 2:
        c.rect(x_base - 1, y_base - 5, x_base + 1, y_base - 3, p["s0"])
        c.px(x_base, y_base - 5, p["s1"])
        c.px(x_base + 1, y_base - 4, p["s1"])
    else:
        c.hline(x_base, x_base + 1, y_base - 3, p["s0"])
        c.px(x_base + 1, y_base - 4, p["s1"])


def _draw_tank_frame(anim: str, f: int) -> Image.Image:
    c = Canvas32()
    p = TANK_PAL

    if anim == "idle":
        hull_dy = (0, 0, 1, 0)[f]
        turret_dy = (0, -1, 0, 0)[f]
        tread_phase = f % 2
        recoil = 0
        barrel_tilt = 0
    elif anim == "run":
        hull_dy = (0, -1, 0, -1)[f]
        turret_dy = hull_dy
        tread_phase = f
        recoil = 0
        barrel_tilt = 0
    else:  # attack
        hull_dy = (0, 1, 1, 0)[f]
        turret_dy = (0, 1, 0, 0)[f]
        tread_phase = f % 2
        recoil = (0, -3, -2, -1)[f]
        barrel_tilt = (-1, 0, 0, 0)[f]

    # --- Wide Armored Caterpillar Treads (y=21..29) ---
    c.rect(3, 21, 27, 29, p["g0"])
    c.hline(4, 26, 21, p["g2"])
    c.hline(4, 26, 29, p["g0"])
    # Rolling tread cleats along top & bottom edges
    for tx in range(4, 27):
        if (tx + tread_phase) % 2 == 0:
            c.px(tx, 21, p["g3"])
            c.px(tx, 29, p["g1"])
    # 4 Armored road wheels with brass axle caps
    for wx in (6, 12, 18, 24):
        c.rect(wx - 1, 23, wx + 2, 27, p["g1"])
        c.hline(wx, wx + 1, 23, p["g2"])
        c.px(wx + (tread_phase % 2), 25, p["b2"])
    # Armored mudguard skirt with brass rivets
    c.rect(2, 19 + hull_dy, 27, 21 + hull_dy, p["g1"])
    c.hline(3, 26, 19 + hull_dy, p["g2"])
    for rx in (4, 9, 15, 21, 25):
        c.px(rx, 20 + hull_dy, p["b2"])

    # --- Riveted Sloped Gunmetal Hull (y=13..19) ---
    hy = 13 + hull_dy
    c.poly([(4, hy), (24, hy), (27, hy + 6), (3, hy + 6)], p["g1"])
    c.hline(5, 23, hy, p["g3"])
    c.hline(5, 24, hy + 1, p["g2"])
    c.line(4, hy, 3, hy + 6, p["g0"])
    c.line(24, hy, 27, hy + 6, p["g0"])
    # Brass front bumper trim & rivets
    c.rect(24, hy + 2, 26, hy + 5, p["b1"])
    c.px(25, hy + 3, p["b2"])
    c.px(6, hy + 3, p["b2"])
    c.px(11, hy + 3, p["b2"])
    # Glowing orange viewport slit
    c.rect(16, hy + 2, 22, hy + 4, p["g0"])
    c.hline(17, 21, hy + 3, p["v1"])
    c.px(19, hy + 3, p["b3"] if (anim == "attack" and f in (0, 1)) else p["v1"])

    # --- Rear Vertical Exhaust Smokestack + Steam Puffs ---
    c.rect(4, 7 + hull_dy, 6, 13 + hull_dy, p["g1"])
    c.vline(4, 7 + hull_dy, 13 + hull_dy, p["g0"])
    c.hline(4, 6, 7 + hull_dy, p["b2"])
    _draw_steam_puff(c, f, 4, 7 + hull_dy)

    # --- Reinforced Turret & Brass Commander Cupola ---
    ty = 7 + turret_dy
    c.shaded_dome(7, ty, 19, ty + 6, p["g0"], p["g1"], p["g2"], p["g3"])
    c.hline(8, 18, ty + 6, p["#"])
    # Brass cupola hatch on top
    c.rect(9, ty - 2, 15, ty, p["b1"])
    c.hline(10, 14, ty - 2, p["b2"])
    c.px(12, ty - 2, p["b3"])
    c.px(9, ty, p["b0"])
    c.px(15, ty, p["b0"])

    # --- Twin-Barrel Siege Cannon (pointing right) ---
    bx0 = 18 + recoil
    bx1 = 28 + recoil
    by = ty + 1 + barrel_tilt
    # Upper & lower reinforced barrels
    c.hline(bx0, bx1, by, p["g2"])
    c.hline(bx0, bx1, by + 1, p["g1"])
    c.hline(bx0, bx1, by + 3, p["g2"])
    c.hline(bx0, bx1, by + 4, p["g0"])
    c.hline(bx0 + 1, bx1 - 2, by, p["g3"])
    # Brass muzzle collar & breech
    c.rect(bx0, by, bx0 + 2, by + 4, p["b1"])
    c.px(bx0 + 1, by + 1, p["b2"])
    c.vline(bx1 - 1, by, by + 4, p["b2"])
    c.vline(bx1, by, by + 4, p["b1"])

    # --- Attack Muzzle Flash & Smoke ---
    if anim == "attack":
        if f == 1:
            # Massive brass-orange muzzle blast!
            mx = bx1 + 1
            c.rect(mx, by, mx + 1, by + 4, p["b3"])
            c.rect(mx + 2, by - 1, mx + 3, by + 5, p["v1"])
            c.px(mx + 3, by + 2, p["b3"])
            c.px(mx + 1, by - 2, p["v1"])
            c.px(mx + 1, by + 6, p["v1"])
            c.px(mx + 4, by + 1, p["v0"])
            c.px(mx + 4, by + 3, p["v0"])
        elif f == 2:
            # Lingering muzzle smoke
            c.rect(27, by, 29, by + 3, p["s1"])
            c.px(28, by + 2, p["s0"])
            c.px(30, by + 1, p["s0"])

    return c.to_image()


# ===========================================================================
# 7. BULL — Stampede Alpha (14 colors)
# ===========================================================================

BULL_PAL: dict[str, Color] = {
    "#": OUTLINE,              # 1
    "h0": _rgba("#3d211b"),    # 2 hide shadow
    "h1": _rgba("#6e3c2c"),    # 3 hide mid
    "h2": _rgba("#a66346"),    # 4 hide lit
    "h3": _rgba("#cf8a69"),    # 5 top-center shoulder hump highlight
    "s0": _rgba("#232838"),    # 6 steel shadow
    "s1": _rgba("#363d54"),    # 7 steel mid
    "s2": _rgba("#6d7799"),    # 8 steel lit
    "s3": _rgba("#aeb8d6"),    # 9 steel rim/rivet gleam
    "v0": _rgba("#bfa888"),    # 10 horn shade
    "v1": _rgba("#fff2d6"),    # 11 curved ivory horns
    "g0": _rgba("#f5c842"),    # 12 gold horn tip rings & nose ring
    "r0": _rgba("#ff2e2e"),    # 13 glowing red eyes
    "w0": _rgba("#e8eef5"),    # 14 hot steam snorts
}


def _draw_bull_frame(anim: str, f: int) -> Image.Image:
    c = Canvas32()
    p = BULL_PAL

    if anim == "idle":
        body_dy = (0, 0, 1, 0)[f]
        head_dy = (0, 1, 1, 0)[f]
        head_dx = 0
        body_dx = 0
        # Pawing front right hoof
        paw_pose = f
    elif anim == "run":
        body_dy = (0, -1, 0, 1)[f]
        head_dy = body_dy + 1
        head_dx = 1
        body_dx = 0
        paw_pose = -1
    else:  # attack: lowering armored skull -> charging bull gore!
        body_dx = (-1, 0, 1, 0)[f]
        body_dy = (1, 0, 0, -1)[f]
        head_dx = (-1, 1, 2, 0)[f]
        head_dy = (3, 2, 2, -1)[f]
        paw_pose = -1

    # --- Flicking Bull Tail ---
    tx = 3 + body_dx
    ty = 14 + body_dy
    c.line(tx, ty, tx - 1, ty + 4 + (f % 2), p["h0"])
    c.px(tx - 1, ty + 5 + (f % 2), p["h1"])

    # --- Massive Muscular War-Bull Body & Hump ---
    bx0, bx1 = 4 + body_dx, 22 + body_dx
    by0, by1 = 10 + body_dy, 23 + body_dy
    c.shaded_dome(bx0, by0, bx1, by1, p["h0"], p["h1"], p["h2"], p["h3"])
    # Extra shoulder hump highlight top-center
    c.shaded_dome(bx0 + 6, by0 - 2, bx1 - 3, by0 + 6, p["h1"], p["h2"], p["h3"])
    c.hline(bx0 + 8, bx1 - 5, by0 - 2, p["h3"])

    # --- Hind & Fore Legs + Cloven Hooves ---
    if anim == "run":
        # Thundering gallop stride
        hind_x = (5, 7, 9, 6)[f]
        hind_y = (27, 25, 29, 28)[f]
        fore_x = (20, 18, 22, 21)[f]
        fore_y = (25, 28, 26, 29)[f]
        # Hind leg
        c.rect(hind_x, 21 + body_dy, hind_x + 3, hind_y, p["h1"])
        c.vline(hind_x, 21 + body_dy, hind_y, p["h0"])
        c.hline(hind_x, hind_x + 3, hind_y, p["s0"])
        # Second hind leg
        c.rect(hind_x + 4, 22 + body_dy, hind_x + 6, 29 - (f % 2) * 2, p["h0"])
        # Fore leg
        c.rect(fore_x - 2, 20 + body_dy, fore_x + 1, fore_y, p["h1"])
        c.vline(fore_x + 1, 20 + body_dy, fore_y, p["h0"])
        c.hline(fore_x - 2, fore_x + 1, fore_y, p["s0"])
        # Second fore leg
        c.rect(fore_x - 5, 21 + body_dy, fore_x - 3, 29 - ((f + 1) % 2) * 2, p["h0"])
    else:
        # Back legs (2 planted heavy muscular hindlegs)
        for lx in (5 + body_dx, 9 + body_dx):
            c.rect(lx, 21 + body_dy, lx + 3, 29, p["h1"])
            c.vline(lx, 21 + body_dy, 29, p["h0"])
            c.hline(lx, lx + 3, 29, p["s0"])
        # Front left leg planted
        c.rect(16 + body_dx, 21 + body_dy, 18 + body_dx, 29, p["h0"])
        c.hline(16 + body_dx, 18 + body_dx, 29, p["s0"])
        # Front right leg (pawing in idle!)
        fx = 19 + body_dx
        if paw_pose == 1:
            c.rect(fx, 21 + body_dy, fx + 2, 25, p["h1"])
            c.rect(fx - 2, 25, fx + 1, 27, p["h1"])
            c.hline(fx - 2, fx, 27, p["s0"])
        elif paw_pose == 2:
            c.rect(fx, 21 + body_dy, fx + 3, 26, p["h2"])
            c.rect(fx + 1, 26, fx + 3, 28, p["h1"])
            c.hline(fx + 1, fx + 3, 28, p["s0"])
        else:
            c.rect(fx, 21 + body_dy, fx + 3, 29, p["h1"])
            c.vline(fx + 2, 22 + body_dy, 28, p["h2"])
            c.hline(fx, fx + 3, 29, p["s0"])

    # --- Riveted Steel Shoulder Armor Plate ---
    sx0, sx1 = 13 + body_dx, 21 + body_dx
    sy0, sy1 = 11 + body_dy, 19 + body_dy
    c.shaded_dome(sx0, sy0, sx1, sy1, p["s0"], p["s1"], p["s2"], p["s3"])
    c.px(sx0 + 2, sy0 + 2, p["s3"])
    c.px(sx1 - 2, sy0 + 2, p["s3"])
    c.px(sx0 + 2, sy1 - 2, p["s3"])
    c.px(sx1 - 2, sy1 - 2, p["s3"])
    c.hline(sx0 + 1, sx1 - 1, sy1, p["#"])

    # --- Heavy Bovine Head, Chamfered Steel Brow Plate & Glowing Red Eye ---
    hx = 18 + head_dx
    hy = 10 + head_dy
    c.shaded_dome(hx, hy, hx + 8, hy + 8, p["h0"], p["h1"], p["h2"])
    # Chamfered riveted steel brow plate sloping forward over forehead & snout
    c.poly([(hx + 1, hy), (hx + 6, hy), (hx + 8, hy + 3), (hx + 7, hy + 4), (hx + 1, hy + 3)], p["s1"])
    c.hline(hx + 2, hx + 5, hy, p["s3"])
    c.hline(hx + 1, hx + 6, hy + 1, p["s2"])
    c.px(hx + 2, hy + 2, p["s3"])
    c.px(hx + 6, hy + 2, p["s2"])
    c.hline(hx + 2, hx + 7, hy + 4, p["s0"])
    # Fierce glowing red eye beneath brow visor!
    c.px(hx + 4, hy + 4, p["#"])
    c.px(hx + 5, hy + 4, p["r0"])
    c.px(hx + 6, hy + 4, p["r0"])
    # Flared muzzle & golden nose ring
    c.rect(hx + 6, hy + 5, hx + 9, hy + 8, p["h0"])
    c.px(hx + 7, hy + 5, p["h2"])
    c.px(hx + 8, hy + 6, p["#"])  # nostril
    c.px(hx + 8, hy + 8, p["g0"])
    c.px(hx + 9, hy + 8, p["g0"])
    c.px(hx + 8, hy + 9, p["g0"])

    # --- Massive Curved Ivory Horns Tipped with Gold Rings ---
    # Far horn (sweeping high & slightly backward/up for clear 3D separation)
    c.px(hx + 2, hy - 1, p["v0"])
    c.px(hx + 1, hy - 2, p["v1"])
    c.px(hx + 1, hy - 3, p["v1"])
    c.px(hx + 2, hy - 4, p["g0"])  # gold ring
    c.px(hx + 3, hy - 5, p["v1"])
    # Near foreground horn (huge sweeping curve forward & up!)
    c.rect(hx + 1, hy + 1, hx + 2, hy + 2, p["v0"])
    c.px(hx + 3, hy + 1, p["v1"])
    c.px(hx + 5, hy + 1, p["v1"])
    c.px(hx + 7, hy, p["v1"])
    c.px(hx + 8, hy - 1, p["v1"])
    c.px(hx + 9, hy - 2, p["g0"])  # gold tip ring!
    c.px(hx + 9, hy - 3, p["v1"])
    if anim == "attack" and f in (1, 2):
        # Forward lowered goring horn tip thrusting straight right!
        c.px(hx + 9, hy - 1, p["g0"])
        c.px(hx + 10, hy - 1, p["v1"])

    # --- Hot Steam Snorts & Charge Hoof-Kick Dust ---
    if anim == "idle":
        if f == 1:
            c.rect(hx + 9, hy + 5, hx + 10, hy + 6, p["w0"])
        elif f == 2:
            c.rect(hx + 9, hy + 4, hx + 11, hy + 6, p["w0"])
            c.px(hx + 11, hy + 4, None)
        elif f == 3:
            c.hline(hx + 9, hx + 10, hy + 4, p["w0"])
    elif anim == "attack" and f in (1, 2):
        # Nostril steam streak
        c.hline(hx + 9, hx + 10, hy + 6, p["w0"])

    return c.to_image()


# ===========================================================================
# Public Export & Preview
# ===========================================================================


def build_bosses_b() -> dict[str, Image.Image]:
    """
    Build all 7 Part-B 32x32 RGBA boss skins x 12 frames = 84 frames.
    Key order: boss_{skin}_{anim}_{0..3}
    """
    builders = {
        "brute": _draw_brute_frame,
        "golem": _draw_golem_frame,
        "shade": _draw_shade_frame,
        "yeti": _draw_yeti_frame,
        "sapper": _draw_sapper_frame,
        "tank": _draw_tank_frame,
        "bull": _draw_bull_frame,
    }
    frames: dict[str, Image.Image] = {}
    for skin in SKINS:
        fn = builders[skin]
        for anim in ANIMS:
            for f in range(4):
                frames[f"boss_{skin}_{anim}_{f}"] = fn(anim, f)
    return frames


def count_boss_colors(frames: dict[str, Image.Image], skin: str) -> int:
    colors: set[Color] = set()
    for anim in ANIMS:
        for f in range(4):
            img = frames[f"boss_{skin}_{anim}_{f}"]
            px = img.load()
            for y in range(32):
                for x in range(32):
                    c = px[x, y]
                    if c[3] > 0:
                        colors.add(c)
    return len(colors)


def verify_outline_integrity(img: Image.Image, key: str) -> None:
    """Assert every opaque pixel is fully opaque and non-outline pixels never border transparency or canvas edge."""
    px = img.load()
    for y in range(32):
        for x in range(32):
            c = px[x, y]
            assert c[3] in (0, 255), f"{key} ({x},{y}) non-binary alpha {c[3]}"
            if c[3] == 255 and c[:3] != OUTLINE[:3]:
                assert 1 <= x <= 30 and 1 <= y <= 30, f"{key} interior pixel on border ({x},{y})"
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    assert px[nx, ny][3] == 255, f"{key} ({x},{y}) exposed to transparency at ({nx},{ny})"


def render_preview(frames: dict[str, Image.Image], out_path: Path = SCRATCH_PREVIEW, scale: int = 3) -> Image.Image:
    """Render a labeled 3x-zoomed preview PNG of all 7 bosses x 12 frames."""
    cols = [f"{anim}_{f}" for anim in ANIMS for f in range(4)]
    cell = 32
    pad = 4
    left_label_w = 56
    top_header_h = 18

    sheet_w = left_label_w + len(cols) * (cell + pad) + pad
    sheet_h = top_header_h + len(SKINS) * (cell + pad) + pad

    # 1x pixel sheet with subtle dark checkerboard cell backgrounds
    base = Image.new("RGBA", (sheet_w, sheet_h), (20, 16, 26, 255))
    bpx = base.load()
    for r, skin in enumerate(SKINS):
        cy0 = top_header_h + pad + r * (cell + pad)
        for col_idx, suffix in enumerate(cols):
            cx0 = left_label_w + pad + col_idx * (cell + pad)
            for y in range(cell):
                for x in range(cell):
                    tile = ((x // 4) + (y // 4)) % 2
                    bpx[cx0 + x, cy0 + y] = (34, 28, 44, 255) if tile == 0 else (42, 35, 54, 255)
            base.alpha_composite(frames[f"boss_{skin}_{suffix}"], (cx0, cy0))

    scaled = base.resize((sheet_w * scale, sheet_h * scale), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(scaled)

    for col_idx, suffix in enumerate(cols):
        tx = (left_label_w + pad + col_idx * (cell + pad)) * scale + 4
        ty = 6
        draw.text((tx, ty), suffix, fill=(225, 220, 240, 255))

    for r, skin in enumerate(SKINS):
        tx = 8
        ty = (top_header_h + pad + r * (cell + pad) + 12) * scale
        n_col = count_boss_colors(frames, skin)
        draw.text((tx, ty), f"{skin}\n({n_col}c)", fill=(245, 210, 140, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    scaled.save(out_path)
    return scaled


if __name__ == "__main__":
    all_frames = build_bosses_b()
    assert len(all_frames) == 84, f"Expected 84 frames, got {len(all_frames)}"
    expected_keys = [
        f"boss_{skin}_{anim}_{f}"
        for skin in SKINS
        for anim in ANIMS
        for f in range(4)
    ]
    assert list(all_frames.keys()) == expected_keys, "Frame key order mismatch"

    for k, img in all_frames.items():
        assert img.size == (32, 32), f"{k} bad size {img.size}"
        assert img.mode == "RGBA", f"{k} bad mode {img.mode}"
        verify_outline_integrity(img, k)

    print(f"Frame count: {len(all_frames)}")
    for skin in SKINS:
        c_cnt = count_boss_colors(all_frames, skin)
        assert c_cnt <= 14, f"{skin} exceeded 14 colors: {c_cnt}"
        print(f"  {skin:<7}: {c_cnt:2d} colors (<= 14 OK)")

    preview = render_preview(all_frames)
    print(f"Saved preview: {SCRATCH_PREVIEW} ({preview.size[0]}x{preview.size[1]})")
