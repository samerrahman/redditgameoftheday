#!/usr/bin/env python3
"""
Hand-crafted native 32x32 Big-Boss pixel art (Part A: first 7 boss skins) for Dungeonle:
  1. slime   (King Slime)
  2. mimic   (King Mimic)
  3. mage    (Arch-Mage)
  4. myconid (Elder Myconid)
  5. archer  (Deadeye Captain)
  6. imp     (Ember Baron)
  7. warden  (Grand Warden)

Exports:
  build_bosses_a() -> dict[str, Image.Image]

Returns 84 frames (7 skins x 3 anims x 4 frames):
  boss_{skin}_{anim}_{0..3} for anim in ("idle", "run", "attack")

All frames are crisp 32x32 RGBA with binary alpha, 1px #1c1221 obsidian-plum
outlines, <= 14 colors per boss, and symmetric center-overhead lighting so
horizontal flipping (setFlipX) stays visually consistent.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

OUTLINE = "#1c1221"

SKINS = ("slime", "mimic", "mage", "myconid", "archer", "imp", "warden")
ANIMS = ("idle", "run", "attack")


def _hex(hx: str) -> tuple[int, int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), 255)


class Canvas:
    """Crisp 32x32 pixel-art buffer with palette enforcement and 1px outline pass."""

    def __init__(self, pal: dict[str, str], w: int = 32, h: int = 32) -> None:
        self.w = w
        self.h = h
        self.pal = {k: _hex(v) for k, v in pal.items()}
        self.pal["#"] = _hex(OUTLINE)
        self.buf: list[list[str | None]] = [[None] * w for _ in range(h)]

    def px(self, x: int, y: int, key: str | None) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.buf[y][x] = key

    def get(self, x: int, y: int) -> str | None:
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.buf[y][x]
        return None

    def px_if(self, x: int, y: int, key: str) -> None:
        if self.get(x, y) is not None:
            self.px(x, y, key)

    def px_empty(self, x: int, y: int, key: str) -> None:
        if 0 <= x < self.w and 0 <= y < self.h and self.buf[y][x] is None:
            self.buf[y][x] = key

    def sym_px(self, cx: float, dx: int, y: int, key: str | None) -> None:
        """Plot symmetrically around float center cx (e.g. 15.5 for 32px canvas)."""
        x_l = int(round(cx - dx))
        x_r = int(round(cx + dx))
        self.px(x_l, y, key)
        self.px(x_r, y, key)

    def hline(self, x0: int, x1: int, y: int, key: str | None) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        for x in range(x0, x1 + 1):
            self.px(x, y, key)

    def vline(self, x: int, y0: int, y1: int, key: str | None) -> None:
        if y0 > y1:
            y0, y1 = y1, y0
        for y in range(y0, y1 + 1):
            self.px(x, y, key)

    def rect(self, x0: int, y0: int, x1: int, y1: int, key: str | None) -> None:
        for y in range(y0, y1 + 1):
            self.hline(x0, x1, y, key)

    def line(self, x0: int, y0: int, x1: int, y1: int, key: str | None) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.px(x, y, key)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def ellipse(self, x0: int, y0: int, x1: int, y1: int, key: str | None) -> None:
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = max(0.5, (x1 - x0) / 2.0 + 0.35)
        ry = max(0.5, (y1 - y0) / 2.0 + 0.35)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                nx = (x - cx) / rx
                ny = (y - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    self.px(x, y, key)

    def stamp(self, x0: int, y0: int, rows: list[str]) -> None:
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != ".":
                    self.px(x0 + dx, y0 + dy, ch)

    def outline(self) -> None:
        """Apply crisp 1px 4-connected #1c1221 outline around all opaque pixels."""
        edges: list[tuple[int, int]] = []
        for y in range(self.h):
            for x in range(self.w):
                if self.buf[y][x] is not None:
                    continue
                if (
                    (x > 0 and self.buf[y][x - 1] is not None)
                    or (x + 1 < self.w and self.buf[y][x + 1] is not None)
                    or (y > 0 and self.buf[y - 1][x] is not None)
                    or (y + 1 < self.h and self.buf[y + 1][x] is not None)
                ):
                    edges.append((x, y))
        for x, y in edges:
            self.buf[y][x] = "#"

    def to_image(self) -> Image.Image:
        self.outline()
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        px = im.load()
        for y in range(self.h):
            for x in range(self.w):
                k = self.buf[y][x]
                if k is not None:
                    px[x, y] = self.pal[k]
        return im


def _draw_crown_3pt(
    c: Canvas,
    cx: int,
    y_base: int,
    gold_sh: str,
    gold_mid: str,
    gold_hi: str,
    gem_mid: str,
    gem_hi: str,
    glint: bool = False,
) -> None:
    """Draw a rich 12px-wide 3-point jeweled king crown centered around x=cx..cx+1."""
    # Base band (y_base - 1 .. y_base)
    c.hline(cx - 5, cx + 6, y_base, gold_sh)
    c.hline(cx - 4, cx + 5, y_base - 1, gold_mid)
    c.hline(cx - 1, cx + 2, y_base - 1, gold_hi)
    # Upper prongs & valley
    c.hline(cx - 5, cx + 6, y_base - 2, gold_mid)
    c.px(cx - 5, y_base - 2, gold_sh)
    c.px(cx + 6, y_base - 2, gold_sh)
    # Three crown spires
    # Left spire
    c.rect(cx - 5, y_base - 4, cx - 4, y_base - 3, gold_mid)
    c.px(cx - 5, y_base - 4, gold_sh)
    c.px(cx - 5, y_base - 5, gold_hi)
    # Right spire
    c.rect(cx + 5, y_base - 4, cx + 6, y_base - 3, gold_mid)
    c.px(cx + 6, y_base - 4, gold_sh)
    c.px(cx + 6, y_base - 5, gold_hi)
    # Tall center spire
    c.rect(cx - 1, y_base - 5, cx + 2, y_base - 3, gold_mid)
    c.rect(cx, y_base - 6, cx + 1, y_base - 4, gold_hi)
    # Centerpiece ruby (2x2) + side studs
    c.rect(cx, y_base - 2, cx + 1, y_base - 1, gem_mid)
    c.px(cx, y_base - 2, gem_hi)
    c.px(cx - 3, y_base - 1, gold_hi)
    c.px(cx + 4, y_base - 1, gold_hi)
    if glint:
        c.px(cx - 1, y_base - 6, gold_hi)
        c.px(cx + 2, y_base - 6, gold_hi)


# ===========================================================================
# 1. GIANT SLIME (12 colors)
# ===========================================================================
SLIME_PAL = {
    "s": "#183c34",  # deep emerald base shadow / pooled skirt
    "d": "#286e4c",  # emerald mid-dark
    "m": "#4eab5b",  # vibrant emerald midtone
    "l": "#9ae66e",  # bright lime top-center highlight
    "e": "#ebfad8",  # crisp specular / eye catchlight
    "k": "#112b29",  # deep translucent cavity shadow
    "t": "#258a7b",  # cool jade-teal inner depth / core halo
    "c": "#5ef2b8",  # bioluminescent cyan-mint nucleus / bubble rim
    "y": "#e6ff6b",  # volatile chartreuse attack glow / fierce eye flare
    "b": "#73c98d",  # translucent inner bubble tint
    "o": "#b8d4b0",  # muted green-tinted submerged bone speck
}


def build_slime() -> dict[str, Image.Image]:
    frames: dict[str, Image.Image] = {}

    def make(
        w_half: int,
        top_y: int,
        bot_y: int,
        bubble_dy: int = 0,
        eye_mode: str = "normal",
        surge: int = 0,
        droplets: list[tuple[int, int, str]] | None = None,
        crest_lobes: bool = False,
        puff_ring: bool = False,
        airborne: bool = False,
        pool_level: int = 1,
    ) -> Image.Image:
        c = Canvas(SLIME_PAL)
        cx = 15.5
        x0 = max(2, int(round(cx - w_half)))
        x1 = min(29, int(round(cx + w_half)))

        # Grounded puddle outer silhouettes scale inversely with vertical stretch;
        # airborne frames omit ground pooling entirely.
        if not airborne:
            if pool_level == 2:
                c.ellipse(max(1, x0 - 1), bot_y - 2, min(30, x0 + 3), bot_y, "s")
                c.ellipse(max(1, x1 - 3), bot_y - 2, min(30, x1 + 1), bot_y, "s")
            elif pool_level >= 3:
                c.ellipse(max(1, x0 - 2), bot_y - 3, min(30, x0 + 4), bot_y, "s")
                c.ellipse(max(1, x1 - 4), bot_y - 3, min(30, x1 + 2), bot_y, "s")

        # Main dome: shadow shell -> emerald mid -> top-center lit dome
        c.ellipse(x0, top_y, x1, bot_y, "s")

        if not airborne:
            # Flatten bottom base into ground-contact skirt scaled by pool_level
            if pool_level == 0:
                c.hline(x0 + 2, x1 - 2, bot_y, "s")
            else:
                c.hline(max(1, x0 - (pool_level - 1)), min(30, x1 + (pool_level - 1)), bot_y, "s")

        c.ellipse(x0 + 1, top_y, x1 - 1, bot_y - 1, "d")

        if not airborne:
            if pool_level == 2:
                c.ellipse(max(2, x0), bot_y - 2, min(29, x0 + 2), bot_y - 1, "d")
                c.ellipse(max(2, x1 - 2), bot_y - 2, min(29, x1), bot_y - 1, "d")
            elif pool_level >= 3:
                c.ellipse(max(2, x0 - 1), bot_y - 2, min(29, x0 + 3), bot_y - 1, "d")
                c.ellipse(max(2, x1 - 3), bot_y - 2, min(29, x1 + 1), bot_y - 1, "d")

        # Midtone center dome (symmetric center-overhead)
        c.ellipse(x0 + 2, top_y + 1, x1 - 2, bot_y - 2, "m")
        # Top-center bright lime highlight cap
        cap_bot = min(bot_y - 3, top_y + max(5, (bot_y - top_y) // 2))
        c.ellipse(x0 + 4, top_y + 1, x1 - 4, cap_bot, "l")

        # Optional volatile upper-dome crest lobes during attack surge
        if crest_lobes:
            c.ellipse(10, max(1, top_y - 1), 13, top_y + 2, "m")
            c.ellipse(18, max(1, top_y - 1), 21, top_y + 2, "m")
            c.px(11, max(1, top_y - 1), "l")
            c.px(20, max(1, top_y - 1), "l")
            c.ellipse(14, max(1, top_y - 2), 17, top_y + 1, "l")
            c.hline(15, 16, max(1, top_y - 1), "e")

        # Crisp overhead specular crescent
        c.hline(13, 18, top_y + 1, "e")
        c.px(12, top_y + 2, "e")
        c.px(19, top_y + 2, "e")

        # Symmetric rim light accents on upper flanks
        c.px(x0 + 2, top_y + 4, "m")
        c.px(x1 - 2, top_y + 4, "m")
        c.px(x0 + 3, top_y + 3, "l")
        c.px(x1 - 3, top_y + 3, "l")

        # Grounded gelatinous puddle rim detail (omitted completely when airborne)
        if not airborne:
            if pool_level == 0:
                c.hline(x0 + 4, x1 - 4, bot_y - 1, "d")
                c.hline(x0 + 5, x1 - 5, bot_y - 2, "m")
            elif pool_level == 1:
                c.hline(x0 + 1, x1 - 1, bot_y - 1, "d")
                c.hline(x0 + 4, x1 - 4, bot_y - 2, "m")
            elif pool_level == 2:
                c.hline(max(2, x0), min(29, x1), bot_y - 1, "d")
                c.hline(x0 + 2, x1 - 2, bot_y - 2, "m")
            else:
                c.hline(max(2, x0 - 1), min(29, x1 + 1), bot_y - 1, "d")
                c.hline(max(2, x0 + 1), min(29, x1 - 1), bot_y - 2, "m")
        else:
            # Clean rounded airborne belly bottom highlight (no puddle edge)
            c.hline(x0 + 3, x1 - 3, bot_y - 2, "m")

        # Translucent internal bubbles & soft submerged gelatinous depth
        # (Kept small, off-center, and un-outlined so nothing below the eyes ever reads as a mouth.)
        rel_y = min(bot_y - 4, top_y + 7 + bubble_dy)
        bx_l = max(x0 + 3, 7)
        bx_r = min(x1 - 3, 24)
        # Soft internal jelly gradient pocket near bottom skirt (wide horizontal ripple, no oval hole)
        if not airborne:
            c.hline(x0 + 5, x1 - 5, bot_y - 3, "t")
            c.hline(x0 + 7, x1 - 7, bot_y - 2, "t")
            if surge >= 2:
                c.hline(x0 + 6, x1 - 6, bot_y - 3, "c")
                c.px(14, bot_y - 2, "c")
                c.px(17, bot_y - 2, "c")
        else:
            c.hline(x0 + 3, x1 - 3, bot_y - 3, "t")

        # Rising translucent bubbles inside flanks
        if surge == 0:
            c.rect(bx_l, rel_y + 1, bx_l + 1, rel_y + 2, "t")
            c.px(bx_l, rel_y + 1, "b")
            c.px(bx_l + 1, rel_y - 1, "e")
            c.rect(bx_r - 1, rel_y, bx_r, rel_y + 1, "t")
            c.px(bx_r - 1, rel_y, "c")
            c.px(bx_r, rel_y - 2, "e")
            # Tiny submerged bone chip tucked near left lower skirt
            c.px(bx_l + 1, min(bot_y - 2, rel_y + 5), "o")
            c.px(bx_l + 2, min(bot_y - 2, rel_y + 5), "o")
        else:
            c.px(x0 + 3, top_y + 5, "c")
            c.px(x0 + 4, top_y + 6, "e")
            c.px(x1 - 3, top_y + 5, "c")
            c.px(x1 - 4, top_y + 6, "e")
            c.px(x0 + 4, bot_y - 4, "c")
            c.px(x1 - 4, bot_y - 4, "c")

        # Expressive boss eyes (centered cleanly on the face — ZERO mouth anywhere)
        ey = min(bot_y - 5, top_y + max(5, (bot_y - top_y) // 2 - 2))
        if eye_mode == "squint":
            c.hline(10, 13, ey, "#")
            c.hline(18, 21, ey, "#")
            c.px(11, ey - 1, "e")
            c.px(20, ey - 1, "e")
        elif eye_mode == "glare":
            # Fierce furrowed `\ /` boss eyes sloping down toward center
            c.rect(10, ey, 13, ey + 2, "#")
            c.rect(18, ey, 21, ey + 2, "#")
            # Raise outer brow corner (`\   /` angle) and tuck inner top corner down
            c.px(10, ey - 1, "#")
            c.px(11, ey - 1, "#")
            c.px(21, ey - 1, "#")
            c.px(20, ey - 1, "#")
            c.px(13, ey, "m")
            c.px(18, ey, "m")
            # Sharp glowing irises
            c.px(11, ey + 1, "e" if surge >= 2 else "c")
            c.px(12, ey + 1, "y")
            c.px(20, ey + 1, "e" if surge >= 2 else "c")
            c.px(19, ey + 1, "y")
        else:
            c.rect(10, ey, 13, ey + 2, "#")
            c.rect(18, ey, 21, ey + 2, "#")
            c.px(11, ey, "e")
            c.px(19, ey, "e")
            c.px(10, ey + 2, "l")
            c.px(21, ey + 2, "l")

        if puff_ring:
            c.px(max(1, x0 - 1), bot_y - 3, "l")
            c.px(min(30, x1 + 1), bot_y - 3, "l")
            c.px(max(1, x0 - 1), bot_y - 4, "c")
            c.px(min(30, x1 + 1), bot_y - 4, "c")

        if droplets:
            for dx, dy, col in droplets:
                if 1 <= dx <= 30 and 1 <= dy <= 30:
                    c.px(dx, dy, col)

        return c.to_image()

    # Idle: heavy rhythmic squash/jiggle + floating core & bubbles
    frames["idle_0"] = make(11, 9, 28, bubble_dy=0, pool_level=1)
    frames["idle_1"] = make(12, 10, 28, bubble_dy=1, pool_level=1)
    frames["idle_2"] = make(13, 11, 29, bubble_dy=1, pool_level=2)
    frames["idle_3"] = make(10, 8, 28, bubble_dy=-1, pool_level=0)

    # Run: compressed launch -> high airborne stretch -> forward bound -> heavy splat
    frames["run_0"] = make(13, 13, 29, bubble_dy=1, eye_mode="squint", pool_level=2)
    frames["run_1"] = make(
        8, 4, 23, bubble_dy=-1, airborne=True,
        droplets=[(9, 25, "l"), (9, 26, "m"), (22, 25, "l"), (22, 26, "m"), (15, 26, "c")],
    )
    frames["run_2"] = make(
        9, 6, 25, bubble_dy=0, airborne=True,
        droplets=[(8, 26, "m"), (23, 26, "m"), (15, 28, "t")],
    )
    frames["run_3"] = make(
        14, 14, 29, bubble_dy=1, eye_mode="squint", pool_level=3,
        droplets=[(2, 22, "l"), (3, 23, "m"), (29, 22, "l"), (28, 23, "m")],
    )

    # Attack: puff wide & glare -> volatile crest swell & nucleus surge -> ooze eruption -> settle
    frames["attack_0"] = make(12, 9, 28, bubble_dy=-1, eye_mode="glare", surge=1, puff_ring=True, pool_level=1)
    frames["attack_1"] = make(
        13, 8, 29, bubble_dy=0, eye_mode="glare", surge=2, crest_lobes=True, pool_level=2,
        droplets=[(5, 11, "c"), (26, 11, "c"), (4, 15, "l"), (27, 15, "l")],
    )
    frames["attack_2"] = make(
        14, 9, 29, bubble_dy=1, eye_mode="glare", surge=2, crest_lobes=True, puff_ring=True, pool_level=2,
        droplets=[
            (4, 8, "y"), (5, 9, "c"), (27, 8, "y"), (26, 9, "c"),
            (3, 17, "l"), (28, 17, "l"), (9, 5, "l"), (22, 5, "l"),
        ],
    )
    frames["attack_3"] = make(
        12, 10, 29, bubble_dy=0, eye_mode="glare", surge=1, pool_level=1,
        droplets=[(7, 8, "c"), (24, 8, "c")],
    )

    return frames


# ===========================================================================
# 2. KING MIMIC (14 colors)
# ===========================================================================
MIMIC_PAL = {
    "W": "#4e2618",  # mahogany wood shadow
    "w": "#8c4727",  # mahogany wood midtone
    "L": "#c2763b",  # warm mahogany highlight
    "B": "#94631c",  # tarnished brass shadow
    "b": "#f0c444",  # brass band & crown gold
    "Y": "#fff8c4",  # bright brass / gold glint
    "t": "#d4ccc2",  # ivory teeth base
    "T": "#fff8e8",  # sharp fang white & eye gleam
    "p": "#b3384a",  # crimson tongue shadow & ruby
    "P": "#f06c7a",  # bright pink-crimson tongue highlight
    "a": "#ff9e2c",  # blazing amber eye glow
    "i": "#525a70",  # dark iron feet & chain shadow
    "I": "#8d96ad",  # iron foot & chain specular
}


def build_mimic() -> dict[str, Image.Image]:
    frames: dict[str, Image.Image] = {}

    def make(
        lid_y: int,
        maw_h: int,
        body_dy: int = 0,
        tongue_len: int = 2,
        tongue_dx: int = 0,
        feet_splay: int = 0,
        foot_lift: bool = False,
        snap_teeth: bool = False,
        spit: list[tuple[int, int, str]] | None = None,
    ) -> Image.Image:
        c = Canvas(MIMIC_PAL)

        # Stubby clawed iron feet (protruding clearly beneath chest box even during leap)
        box_top = lid_y + 7 + maw_h
        box_bot = min(25 if foot_lift else 28, box_top + (6 if foot_lift else 7))
        fy = min(29, box_bot + 1) if foot_lift else min(29, 28 + body_dy)
        fx_l = 7 - feet_splay
        fx_r = 21 + feet_splay
        for fx in (fx_l, fx_r):
            c.rect(fx, fy - 2, fx + 3, fy + 1, "i")
            c.hline(fx + 1, fx + 2, fy - 1, "I")
            c.px(fx, fy + 1, "I")
            c.px(fx + 3, fy + 1, "I")

        c.rect(5, box_top, 26, box_bot, "w")
        c.rect(5, box_bot - 1, 26, box_bot, "W")
        c.vline(5, box_top, box_bot, "W")
        c.vline(26, box_top, box_bot, "W")
        # Wood plank grooves
        if box_bot - box_top >= 4:
            c.hline(6, 25, box_top + 2, "W")
        c.hline(12, 19, box_top + 1, "L")

        # Vertical brass straps on lower chest + rivets
        for bx in (7, 23):
            c.rect(bx, box_top, bx + 1, box_bot, "b")
            c.vline(bx + 1, box_top, box_bot, "B")
            c.px(bx, box_top + 1, "Y")
            c.px(bx, box_bot - 1, "Y")
        # Brass corner bands & hanging iron chain
        c.hline(5, 26, box_top, "b")
        c.hline(12, 19, box_top, "Y")
        c.px(10, box_top + 2, "i")
        c.px(10, box_top + 3, "I")
        c.px(11, box_top + 4, "i")
        c.px(21, box_top + 2, "i")
        c.px(21, box_top + 3, "I")
        c.px(20, box_top + 4, "i")

        # Ornate central brass lockplate
        ly = min(box_bot - 2, box_top + 1)
        c.rect(14, ly, 17, ly + 2, "B")
        c.rect(14, ly, 16, ly + 1, "b")
        c.px(15, ly, "Y")
        c.px(15, ly + 1, "#")

        # Dark gaping maw cavity between lid and lower box, with hinged side struts
        maw_top = lid_y + 5
        maw_bot = box_top
        c.rect(5, maw_top, 26, maw_bot, "#")
        # Side chest hinges / mahogany jaw tendons so lid & box read as one hinged chest
        c.vline(5, maw_top + 1, maw_bot - 1, "W")
        c.vline(26, maw_top + 1, maw_bot - 1, "W")
        c.vline(6, maw_top + 2, maw_bot - 2, "w")
        c.vline(25, maw_top + 2, maw_bot - 2, "w")

        # Arched mahogany lid above maw
        c.rect(5, lid_y + 2, 26, lid_y + 6, "w")
        c.hline(6, 25, lid_y + 1, "w")
        c.hline(8, 23, lid_y, "w")
        c.hline(11, 20, lid_y, "L")
        c.hline(9, 22, lid_y + 1, "L")
        c.hline(6, 25, lid_y + 3, "W")
        c.hline(10, 21, lid_y + 2, "L")
        c.vline(5, lid_y + 2, lid_y + 6, "W")
        c.vline(26, lid_y + 2, lid_y + 6, "W")
        # Brass lid bands & rivets
        for bx in (7, 23):
            c.rect(bx, lid_y + 1, bx + 1, lid_y + 6, "b")
            c.vline(bx + 1, lid_y + 1, lid_y + 6, "B")
            c.px(bx, lid_y + 2, "Y")
        c.hline(5, 26, lid_y + 6, "b")
        c.hline(11, 20, lid_y + 6, "Y")

        # Fierce jagged ivory teeth (upper and lower rows)
        upper_y = lid_y + 7
        lower_y = box_top - 1
        tooth_xs = (7, 10, 13, 16, 19, 22)
        for idx, tx in enumerate(tooth_xs):
            fang = 2 if (idx % 2 == 0 or maw_h >= 6) else 1
            for dy in range(fang):
                c.px(tx, upper_y + dy, "t" if dy == 0 else "T")
                c.px(tx + 1, upper_y + dy, "T" if dy == fang - 1 else "t")
        if not snap_teeth:
            for idx, tx in enumerate(tooth_xs):
                fang = 2 if (idx % 2 == 1 or maw_h >= 6) else 1
                for dy in range(fang):
                    c.px(tx, lower_y - dy, "t" if dy == 0 else "T")
                    c.px(tx + 1, lower_y - dy, "T" if dy == fang - 1 else "t")

        # Blazing amber eyes glaring inside the dark maw (below upper fangs!)
        if maw_h >= 4:
            eye_y = upper_y + (3 if maw_h >= 7 else 1)
            for ex in (10, 20):
                c.rect(ex, eye_y, ex + 1, eye_y + 1, "a")
                c.px(ex + (0 if ex == 10 else 1), eye_y, "T")

        # Thick lolling crimson-pink tongue spilling out over lower jaw
        if tongue_len > 0:
            ty0 = max(maw_top + 3, box_top - 1)
            ty1 = min(29, ty0 + tongue_len)
            txc = 15 + tongue_dx
            c.rect(txc - 1, ty0, txc + 2, ty1 - 1, "p")
            c.rect(txc, ty0, txc + 1, ty1 - 1, "P")
            c.hline(txc, txc + 1, ty1, "p")
            c.px(txc + 1, ty1, "P")
            # Tongue centerline crease
            c.vline(txc, ty0 + 1, max(ty0 + 1, ty1 - 2), "#")

        if spit:
            for sx, sy, col in spit:
                c.px(sx, sy, col)

        # Jeweled gold king crown perched on the lid
        _draw_crown_3pt(c, 15, max(7, lid_y), "B", "b", "Y", "p", "P", glint=(maw_h >= 8))
        return c.to_image()

    # Idle: heavy breathing lid & quivering tongue
    frames["idle_0"] = make(lid_y=9, maw_h=4, tongue_len=4, tongue_dx=0)
    frames["idle_1"] = make(lid_y=8, maw_h=5, tongue_len=5, tongue_dx=1)
    frames["idle_2"] = make(lid_y=9, maw_h=4, tongue_len=4, tongue_dx=0)
    frames["idle_3"] = make(lid_y=10, maw_h=3, tongue_len=3, tongue_dx=-1)

    # Run: hopping/chomping bound on stubby iron feet
    frames["run_0"] = make(lid_y=11, maw_h=2, body_dy=1, tongue_len=2, feet_splay=1, snap_teeth=True)
    frames["run_1"] = make(lid_y=7, maw_h=6, body_dy=-2, tongue_len=4, foot_lift=True)
    frames["run_2"] = make(lid_y=8, maw_h=3, body_dy=-2, tongue_len=3, foot_lift=True, snap_teeth=True)
    frames["run_3"] = make(lid_y=10, maw_h=4, body_dy=1, tongue_len=5, feet_splay=1)

    # Attack: jaw snapped wide open (~11-12px maw opening) -> lunging tongue strike -> bite snap
    frames["attack_0"] = make(lid_y=8, maw_h=5, tongue_len=3, feet_splay=1)
    frames["attack_1"] = make(lid_y=7, maw_h=10, tongue_len=5, feet_splay=1)
    frames["attack_2"] = make(
        lid_y=7, maw_h=10, tongue_len=8, tongue_dx=0, feet_splay=1,
        spit=[(11, 24, "P"), (20, 24, "P"), (15, 29, "P"), (16, 29, "T")],
    )
    frames["attack_3"] = make(
        lid_y=11, maw_h=2, tongue_len=1, snap_teeth=True,
        spit=[(9, 20, "T"), (22, 20, "T")],
    )

    return frames


# ===========================================================================
# 3. ARCH-MAGE (12 colors)
# ===========================================================================
MAGE_PAL = {
    "V": "#2b1844",  # deep void-violet shadow
    "v": "#552e80",  # royal violet midtone
    "l": "#8f5cd4",  # lit arcane violet
    "a": "#c79cff",  # pale amethyst crystal glow
    "G": "#d99d2b",  # burnished gold trim
    "Y": "#ffe07a",  # radiant gold highlight
    "W": "#5c382e",  # gnarled dark staff wood
    "w": "#945c44",  # gnarled wood highlight
    "c": "#3098c9",  # cyan rune halo
    "C": "#6ce8ff",  # glowing cyan eyes & orb
    "e": "#ffffff",  # white-hot rune & eye gleam
}


def build_mage() -> dict[str, Image.Image]:
    frames: dict[str, Image.Image] = {}

    def make(
        bob_y: int = 0,
        hem_phase: int = 0,
        staff_dy: int = 0,
        staff_dx: int = 0,
        staff_tilt: int = 0,
        crystal_flare: int = 0,
        orb_dy: int = 0,
        burst_forward: bool = False,
    ) -> Image.Image:
        c = Canvas(MAGE_PAL)
        hy = bob_y + 1

        # Floating runic halo behind cowl (crescent arch of glowing runes)
        halo_pts = ((-6, 4), (-5, 2), (-3, 1), (0, 0), (3, 1), (5, 2), (6, 4))
        for hx, hy_off in halo_pts:
            px_x = 15 + hx + (1 if hx > 0 else 0)
            px_y = max(1, 2 + hy + hy_off)
            c.px(px_x, px_y, "C" if (crystal_flare or hx == 0) else "c")
            if crystal_flare >= 2 and px_y > 1:
                c.px(px_x, px_y - 1, "e")

        # Tall pointed void-violet cowl (curved silhouette + center-overhead lighting)
        c.hline(15, 16, 2 + hy, "l")
        c.hline(14, 17, 3 + hy, "l")
        c.hline(13, 18, 4 + hy, "v")
        c.hline(14, 17, 4 + hy, "l")
        c.rect(12, 5 + hy, 19, 6 + hy, "v")
        c.hline(14, 17, 5 + hy, "l")
        c.rect(11, 7 + hy, 20, 11 + hy, "V")
        c.vline(11, 7 + hy, 11 + hy, "v")
        c.vline(20, 7 + hy, 11 + hy, "v")
        # Gold hood trim framing deep #1c1221 cowl cavity
        c.rect(13, 6 + hy, 18, 11 + hy, "#")
        c.hline(13, 18, 6 + hy, "G")
        c.hline(15, 16, 6 + hy, "Y")
        c.vline(12, 7 + hy, 10 + hy, "G")
        c.vline(19, 7 + hy, 10 + hy, "G")
        # Twin glowing cyan-white eyes inside shadowed cowl
        c.rect(13, 8 + hy, 14, 9 + hy, "C")
        c.rect(17, 8 + hy, 18, 9 + hy, "C")
        c.px(14, 8 + hy, "e")
        c.px(17, 8 + hy, "e")

        # Horned shoulder mantle + gold collar clasp
        sy = 12 + hy
        c.rect(9, sy, 22, sy + 2, "v")
        c.hline(12, 19, sy, "l")
        # Upturned shoulder horns
        c.rect(6, sy - 1, 8, sy + 2, "V")
        c.px(7, sy, "v")
        c.px(6, sy - 2, "G")
        c.px(6, sy - 3, "Y")
        c.rect(23, sy - 1, 25, sy + 2, "V")
        c.px(24, sy, "v")
        c.px(25, sy - 2, "G")
        c.px(25, sy - 3, "Y")
        c.hline(9, 22, sy + 2, "G")
        c.rect(14, sy + 1, 17, sy + 2, "Y")

        # Flowing robes with sculpted sleeves, center-lit pleats & gold rune tabard
        ry0 = sy + 3
        ry1 = min(29, 28 + hy)
        for y in range(ry0, ry1 + 1):
            t = (y - ry0) / max(1, ry1 - ry0)
            half_w = int(round(4 + t * 4))
            x_l = 15 - half_w
            x_r = 16 + half_w
            if y == ry1:
                for x in range(x_l, x_r + 1):
                    rip = (x + hem_phase) % 3
                    if rip == 0:
                        c.px(x, y, "V")
                    elif rip == 1:
                        c.px(x, y, "v")
                continue
            c.hline(x_l, x_r, y, "V")
            c.hline(x_l + 1, x_r - 1, y, "v")
            c.hline(13, 18, y, "l")
            # Vertical dark fold shadows separating sleeves from tabard
            if y < ry1 - 2:
                c.px(12, y, "V")
                c.px(19, y, "V")
            # Central gold rune embroidery tabard
            c.rect(15, y, 16, y, "G")
            if (y - ry0) % 3 == 1:
                c.px(14, y, "G")
                c.px(15, y, "Y")
                c.px(16, y, "Y")
                c.px(17, y, "G")
        # Draped wizard bell sleeves reaching toward orb & staff
        c.rect(7, ry0, 10, ry0 + 4, "V")
        c.rect(8, ry0, 10, ry0 + 3, "v")
        c.hline(7, 10, ry0 + 4, "G")
        c.rect(21, ry0, 24, ry0 + 4, "V")
        c.rect(21, ry0, 23, ry0 + 3, "v")
        c.hline(21, 24, ry0 + 4, "G")
        # Gold robe hem border
        c.hline(9, 22, ry1 - 1, "G")
        c.hline(13, 18, ry1 - 1, "Y")

        # Floating runic grimoire/orb on left hand
        ox = 4
        oy = 16 + hy + orb_dy
        c.rect(ox, oy, ox + 2, oy + 2, "c")
        c.px(ox + 1, oy + 1, "C")
        c.px(ox + 1, oy, "e")
        c.px(ox - 1, oy + 1, "a")
        c.px(ox + 3, oy + 1, "G")

        # Long gnarled gold-crowned arcane staff on right
        sx_base = 25 + staff_dx
        top_sy = max(3, 5 + hy + staff_dy)
        bot_sy = min(28, 27 + hy + (staff_dy // 2))
        c.line(sx_base + staff_tilt, top_sy + 4, sx_base, bot_sy, "W")
        c.line(sx_base + staff_tilt, top_sy + 4, sx_base, bot_sy - 2, "w")
        # Gold crown cradle around crystal
        cx_st = sx_base + staff_tilt
        c.hline(cx_st - 1, cx_st + 1, top_sy + 3, "G")
        c.px(cx_st - 2, top_sy + 2, "Y")
        c.px(cx_st + 2, top_sy + 2, "Y")
        c.px(cx_st, top_sy + 4, "Y")
        # Pulsing amethyst crystal
        c.rect(cx_st - 1, top_sy, cx_st + 1, top_sy + 2, "l")
        c.px(cx_st, top_sy, "a")
        c.px(cx_st, top_sy + 1, "e" if crystal_flare else "a")
        if crystal_flare >= 1:
            c.px(cx_st, top_sy - 1, "C")
            c.px(cx_st - 2, top_sy + 1, "C")
            c.px(cx_st + 2, top_sy + 1, "C")
        if crystal_flare >= 2:
            c.px(cx_st, top_sy - 2, "e")
            c.px(cx_st - 2, top_sy - 1, "Y")
            c.px(cx_st + 2, top_sy - 1, "Y")

        if burst_forward:
            # Sharp 4-point arcane star & forward energy flare
            bx = 27
            by = 12 + hy
            c.hline(bx - 2, bx + 3, by, "C")
            c.vline(bx + 1, by - 3, by + 3, "C")
            c.rect(bx, by - 1, bx + 2, by + 1, "a")
            c.px(bx + 1, by, "e")
            c.px(bx + 3, by, "e")
            c.px(bx + 1, by - 3, "e")
            c.px(bx + 1, by + 3, "e")
            c.px(bx + 2, by - 2, "Y")
            c.px(bx + 2, by + 2, "Y")

        return c.to_image()

    # Idle: hovering levitation + robe hem ripple + glowing crystal
    frames["idle_0"] = make(bob_y=0, hem_phase=0, crystal_flare=0, orb_dy=0)
    frames["idle_1"] = make(bob_y=-1, hem_phase=1, crystal_flare=1, orb_dy=-1)
    frames["idle_2"] = make(bob_y=-1, hem_phase=2, crystal_flare=1, orb_dy=0)
    frames["idle_3"] = make(bob_y=0, hem_phase=1, crystal_flare=0, orb_dy=1)

    # Run: billowing glide forward
    frames["run_0"] = make(bob_y=-1, hem_phase=0, staff_tilt=1, orb_dy=-1)
    frames["run_1"] = make(bob_y=-2, hem_phase=1, staff_tilt=2, crystal_flare=1, orb_dy=0)
    frames["run_2"] = make(bob_y=-1, hem_phase=2, staff_tilt=2, crystal_flare=1, orb_dy=1)
    frames["run_3"] = make(bob_y=-1, hem_phase=0, staff_tilt=1, orb_dy=0)

    # Attack: raise staff high with radiant rune flare -> slam burst forward
    frames["attack_0"] = make(bob_y=-1, staff_dy=-3, crystal_flare=1, orb_dy=-2)
    frames["attack_1"] = make(bob_y=-2, staff_dy=-4, crystal_flare=2, orb_dy=-2)
    frames["attack_2"] = make(bob_y=0, staff_dy=2, staff_dx=1, staff_tilt=2, crystal_flare=2, burst_forward=True)
    frames["attack_3"] = make(bob_y=0, staff_dy=1, staff_tilt=1, crystal_flare=1, orb_dy=1)

    return frames


# ===========================================================================
# 4. ELDER MYCONID (14 colors)
# ===========================================================================
MYCONID_PAL = {
    "C": "#5e1b28",  # deep crimson cap shadow
    "c": "#a8303b",  # crimson cap midtone
    "o": "#e35d49",  # burnt-orange top-center highlight
    "O": "#f29a79",  # warm cap crest highlight
    "g": "#8c7d70",  # pleated gill shadow
    "G": "#d4c9b8",  # pleated gill ivory mid
    "W": "#e8dec8",  # cream spots & bright gill ridges
    "b": "#4f3529",  # gnarled dark bark shadow
    "B": "#855b42",  # bark torso & root-feet midtone
    "M": "#2a5438",  # deep moss shadow
    "m": "#529954",  # vibrant moss drape
    "s": "#a3e635",  # glowing lime eyes & spore core
    "S": "#e6ff99",  # bright lime eye gleam & spore pop
}


def build_myconid() -> dict[str, Image.Image]:
    frames: dict[str, Image.Image] = {}

    def make(
        cap_dy: int = 0,
        cap_spread: int = 0,
        body_dy: int = 0,
        step_l: int = 0,
        step_r: int = 0,
        eye_bright: bool = False,
        spore_level: int = 0,
    ) -> Image.Image:
        c = Canvas(MYCONID_PAL)

        # Chunky root-feet with visible dark leg gap so lumbering stride reads clearly
        fy_l = min(29, 28 - step_l)
        fy_r = min(29, 28 - step_r)
        for fx, fy in ((9, fy_l), (19, fy_r)):
            c.rect(fx, fy - 4, fx + 3, fy, "b")
            c.rect(fx + 1, fy - 4, fx + 2, fy - 1, "B")
            c.px(fx - 1, fy, "b")
            c.px(fx + 4, fy, "b")
            c.px(fx + 1, fy - 2, "m")

        # Moss-draped bark torso & heavy arms (tapered waist above legs)
        ty0 = 13 + body_dy
        ty1 = 23 + body_dy
        c.rect(9, ty0, 22, ty1, "b")
        c.rect(10, ty0 + 1, 21, ty1 - 1, "B")
        # Bark grain & moss shoulder mantle
        c.rect(8, ty0 + 1, 23, ty0 + 4, "M")
        c.hline(10, 21, ty0 + 1, "m")
        for mx in (9, 12, 16, 19, 22):
            c.vline(mx, ty0 + 2, ty0 + 6, "m")
            c.px(mx, ty0 + 7, "M")
        # Heavy hanging mossy fists
        arm_dy_l = -1 if step_r > 0 else (1 if step_l > 0 else 0)
        arm_dy_r = -1 if step_l > 0 else (1 if step_r > 0 else 0)
        c.rect(5, ty0 + 3 + arm_dy_l, 7, ty0 + 10 + arm_dy_l, "b")
        c.rect(6, ty0 + 3 + arm_dy_l, 7, ty0 + 7 + arm_dy_l, "m")
        c.rect(24, ty0 + 3 + arm_dy_r, 26, ty0 + 10 + arm_dy_r, "b")
        c.rect(24, ty0 + 3 + arm_dy_r, 25, ty0 + 7 + arm_dy_r, "m")

        # Stern brow shadow & glowing lime-green eyes
        ey = ty0 + 3
        c.hline(10, 21, ey - 1, "#")
        c.rect(11, ey, 13, ey + 1, "#")
        c.rect(18, ey, 20, ey + 1, "#")
        eye_c = "S" if eye_bright else "s"
        c.px(12, ey, eye_c)
        c.px(13, ey, "S")
        c.px(18, ey, "S")
        c.px(19, ey, eye_c)

        # Massive crimson/burnt-orange spotted mushroom canopy
        cy0 = max(3, 4 + cap_dy)
        cy1 = min(15, 14 + cap_dy)
        cx0 = max(2, 3 - cap_spread)
        cx1 = min(29, 28 + cap_spread)
        c.ellipse(cx0, cy0, cx1, cy1, "C")
        c.ellipse(cx0 + 1, cy0, cx1 - 1, cy1 - 1, "c")
        c.ellipse(cx0 + 4, cy0, cx1 - 4, cy1 - 3, "o")
        c.hline(12, 19, cy0, "O")
        c.hline(13, 18, cy0 + 1, "O")

        # Dense pleated ivory gill underside along lower cap rim
        gy0 = cy1 - 2
        for x in range(cx0 + 2, cx1 - 1):
            c.px(x, gy0, "g" if x % 2 == 0 else "G")
            c.px(x, gy0 + 1, "g" if x % 2 == 0 else "W")
            c.px(x, gy0 + 2, "C" if x % 2 == 0 else "g")

        # Cream spots scattered symmetrically-balanced across cap
        spots = [
            (7, cy0 + 4, 2, 2),
            (23, cy0 + 4, 2, 2),
            (11, cy0 + 2, 2, 2),
            (19, cy0 + 2, 2, 2),
            (15, cy0 + 5, 2, 1),
            (5, cy0 + 6, 1, 1),
            (26, cy0 + 6, 1, 1),
        ]
        for sx, sy, sw, sh in spots:
            if cx0 + 1 <= sx and sx + sw <= cx1 - 1 and sy + sh <= gy0 - 1:
                c.rect(sx, sy, sx + sw - 1, sy + sh - 1, "W")
                c.px(sx, sy + sh - 1, "G")

        # Spore vent eruption at cap & shoulders
        if spore_level == 1:
            # Cracks glowing lime along cap vents before pop
            c.px(12, cy0 + 1, "s")
            c.px(19, cy0 + 1, "s")
            c.px(15, cy0 + 1, "S")
            c.px(16, cy0 + 1, "S")
        elif spore_level >= 2:
            # Popping spore plumes from cap crown and shoulder vents!
            for sx, sy in ((11, cy0 - 1), (15, cy0 - 2), (16, cy0 - 2), (20, cy0 - 1)):
                c.rect(sx, sy, sx + 1, sy + 1, "s")
                c.px(sx, sy, "S")
            c.px(6, ty0, "S")
            c.px(5, ty0 - 1, "s")
            c.px(25, ty0, "S")
            c.px(26, ty0 - 1, "s")
            if spore_level == 3:
                for sx, sy in ((9, 1), (13, 1), (18, 1), (22, 1), (3, 11), (28, 11), (4, 14), (27, 14)):
                    c.px(sx, sy, "W" if (sx + sy) % 2 == 0 else "S")
                c.px(15, 1, "W")
                c.px(16, 1, "W")

        return c.to_image()

    # Idle: cap heave & glowing eyes
    frames["idle_0"] = make(cap_dy=0, body_dy=0, eye_bright=False)
    frames["idle_1"] = make(cap_dy=1, cap_spread=1, body_dy=0, eye_bright=True)
    frames["idle_2"] = make(cap_dy=1, cap_spread=1, body_dy=1, eye_bright=True)
    frames["idle_3"] = make(cap_dy=0, body_dy=0, eye_bright=False)

    # Run: lumbering root stride
    frames["run_0"] = make(cap_dy=0, step_l=2, step_r=0)
    frames["run_1"] = make(cap_dy=-1, body_dy=-1, step_l=1, step_r=1, eye_bright=True)
    frames["run_2"] = make(cap_dy=0, step_l=0, step_r=2)
    frames["run_3"] = make(cap_dy=1, cap_spread=1, body_dy=0, step_l=0, step_r=0)

    # Attack: cap compressing -> popping spore vent eruption at cap & shoulders
    frames["attack_0"] = make(cap_dy=3, cap_spread=2, body_dy=1, eye_bright=True, spore_level=1)
    frames["attack_1"] = make(cap_dy=-1, cap_spread=0, body_dy=-1, eye_bright=True, spore_level=2)
    frames["attack_2"] = make(cap_dy=-1, cap_spread=1, body_dy=0, eye_bright=True, spore_level=3)
    frames["attack_3"] = make(cap_dy=1, body_dy=0, eye_bright=False, spore_level=1)

    return frames


# ===========================================================================
# 5. DEADEYE CAPTAIN (14 colors)
# ===========================================================================
ARCHER_PAL = {
    "F": "#1b332a",  # deep forest cloak shadow
    "f": "#2f6148",  # forest cloak & hat midtone
    "H": "#4e9162",  # lit sage-forest crest highlight
    "L": "#543127",  # dark leather boots/quiver shadow
    "l": "#8f563e",  # warm leather midtone
    "k": "#e0a97b",  # face / leather trim
    "B": "#a36c1c",  # burnished brass shadow
    "b": "#e6b845",  # gilded brass pauldrons/bow/buckle
    "Y": "#fff0a8",  # gold & arrow tip highlight
    "R": "#b52d3c",  # crimson plume & fletching shadow
    "r": "#eb5459",  # bright crimson plume & fletching
    "i": "#dcd6c8",  # bowstring & arrow shaft
    "c": "#8ff5ff",  # glowing enchanted arrow gleam
}


def build_archer() -> dict[str, Image.Image]:
    frames: dict[str, Image.Image] = {}

    def make(
        bob_y: int = 0,
        stride: int = 0,
        cloak_sway: int = 0,
        draw_pull: int = 0,
        arrow_fired: bool = False,
        gleam: bool = False,
    ) -> Image.Image:
        c = Canvas(ARCHER_PAL)

        # Quiver of crimson-fletched arrows on back (left shoulder)
        c.rect(7, 10 + bob_y, 9, 16 + bob_y, "L")
        c.vline(8, 10 + bob_y, 15 + bob_y, "l")
        for qx, qy in ((6, 7), (8, 6), (10, 7)):
            c.px(qx, qy + bob_y, "r")
            c.px(qx, qy + 1 + bob_y, "R")
            c.px(qx + 1, qy + 2 + bob_y, "i")

        # Agile boots & crisp breeches/legs (2px step alternation)
        lx = 11 - (2 if stride == -1 else 0)
        ly = 23 - (1 if stride == -1 else 0)
        rx = 18 + (2 if stride == 1 else 0)
        ry = 23 - (1 if stride == 1 else 0)
        for bx, by in ((lx, ly), (rx, ry)):
            # Dark green breeches upper leg
            c.rect(bx, by, bx + 2, by + 2, "F")
            c.px(bx + 1, by + 1, "f")
            # Cuffed leather boot
            c.rect(bx, by + 3, bx + 2, min(29, by + 6), "L")
            c.hline(bx, bx + 2, by + 3, "l")
            c.vline(bx + 1, by + 4, min(28, by + 5), "l")
            c.px(bx + 3, min(29, by + 6), "L")

        # Forest cloak & torso
        ty = 13 + bob_y
        c.rect(10, ty, 21, ty + 10, "F")
        c.rect(11, ty + 1, 20, ty + 9, "f")
        c.rect(13, ty + 1, 18, ty + 8, "H")
        # Flowing cloak tail behind legs
        c.hline(9 - cloak_sway, 12, ty + 9, "F")
        c.hline(9 - cloak_sway, 11, ty + 10, "f")
        c.hline(19, 22 + cloak_sway, ty + 9, "F")
        # Leather cross-strap & burnished brass chest buckle
        c.line(11, ty + 2, 19, ty + 8, "L")
        c.rect(14, ty + 4, 17, ty + 6, "B")
        c.rect(15, ty + 4, 16, ty + 5, "b")
        c.px(15, ty + 4, "Y")

        # Broad burnished brass pauldrons
        for px0 in (7, 20):
            c.rect(px0, ty, px0 + 4, ty + 2, "B")
            c.hline(px0 + 1, px0 + 3, ty, "b")
            c.px(px0 + 2, ty, "Y")
            c.hline(px0 + 1, px0 + 3, ty + 1, "b")

        # Face + hooded cowl side-folds + shadowed brow + sharp twin eyes
        hy = 6 + bob_y
        c.rect(12, hy + 3, 19, hy + 6, "F")
        c.rect(13, hy + 3, 18, hy + 5, "k")
        c.hline(13, 18, hy + 3, "#")
        c.px(15, hy + 4, "l")
        c.px(16, hy + 4, "l")
        c.px(13, hy + 4, "c" if gleam else "Y")
        c.px(14, hy + 4, "Y")
        c.px(17, hy + 4, "Y")
        c.px(18, hy + 4, "c" if gleam else "Y")
        # Cloak scarf under chin
        c.hline(12, 19, hy + 6, "F")
        c.hline(14, 17, hy + 6, "f")

        # Feathered ranger tricorn / cowl
        c.rect(10, hy + 1, 21, hy + 3, "F")
        c.hline(11, 20, hy + 2, "f")
        c.hline(13, 18, hy + 1, "H")
        c.hline(12, 19, hy, "f")
        c.hline(14, 17, hy, "H")
        c.hline(14, 17, hy - 1, "H")
        c.hline(13, 18, hy + 2, "b")
        # Sweeping crimson feather plume
        c.px(13 - cloak_sway, hy - 2, "r")
        c.px(12 - cloak_sway, hy - 3, "r")
        c.px(11 - cloak_sway, hy - 3, "R")
        c.px(14, hy - 1, "R")

        # Ornate gilded heavy recurve bow on right side
        bow_x = 24
        bow_cy = 16 + bob_y
        flex = 1 if draw_pull >= 2 else 0
        # Upper & lower recurve limbs
        c.px(bow_x - 2 - flex, bow_cy - 7, "Y")
        c.px(bow_x - 1 - flex, bow_cy - 6, "b")
        c.px(bow_x + 1, bow_cy - 5, "b")
        c.px(bow_x + 2, bow_cy - 4, "B")
        c.vline(bow_x + 2, bow_cy - 3, bow_cy + 3, "b")
        c.px(bow_x + 2, bow_cy, "Y")
        c.px(bow_x + 2, bow_cy + 4, "B")
        c.px(bow_x + 1, bow_cy + 5, "b")
        c.px(bow_x - 1 - flex, bow_cy + 6, "b")
        c.px(bow_x - 2 - flex, bow_cy + 7, "Y")

        # Bowstring (pulled taut toward draw_pull)
        str_x = bow_x - 1 - flex - draw_pull
        c.line(bow_x - 1 - flex, bow_cy - 6, str_x, bow_cy, "i")
        c.line(str_x, bow_cy, bow_x - 1 - flex, bow_cy + 6, "i")
        # Bow arm & draw hand visibly gripping bow & string
        c.hline(21, bow_x + 2, bow_cy, "f")
        c.rect(bow_x + 1, bow_cy - 1, bow_x + 2, bow_cy + 1, "L")
        c.px(bow_x + 2, bow_cy, "l")
        if draw_pull > 0:
            c.rect(str_x - 1, bow_cy - 1, str_x, bow_cy + 1, "L")
            c.px(str_x, bow_cy, "k")

        # Drawn glowing arrow / fired release
        if not arrow_fired:
            arr_x0 = str_x
            arr_x1 = 28 - (draw_pull // 2)
            c.hline(arr_x0, arr_x1, bow_cy, "i")
            c.px(arr_x0, bow_cy, "r")
            c.px(arr_x0 + 1, bow_cy, "R")
            c.px(arr_x1, bow_cy, "c" if gleam else "Y")
            if gleam:
                c.px(arr_x1 + 1, bow_cy, "Y")
                c.px(arr_x1, bow_cy - 1, "c")
                c.px(arr_x1, bow_cy + 1, "c")
        else:
            # Release recoil + blazing bolt streak forward
            c.hline(26, 30, bow_cy, "c")
            c.px(29, bow_cy, "Y")
            c.px(28, bow_cy - 1, "c")
            c.px(28, bow_cy + 1, "c")
            c.px(25, bow_cy, "Y")

        return c.to_image()

    # Idle: poised breath + cloak flutter
    frames["idle_0"] = make(bob_y=0, cloak_sway=0, draw_pull=0)
    frames["idle_1"] = make(bob_y=1, cloak_sway=1, draw_pull=0)
    frames["idle_2"] = make(bob_y=0, cloak_sway=1, draw_pull=0, gleam=True)
    frames["idle_3"] = make(bob_y=0, cloak_sway=0, draw_pull=0)

    # Run: agile boot stride (2px step alternation, crisp legs)
    frames["run_0"] = make(bob_y=0, stride=-1, cloak_sway=1, draw_pull=0)
    frames["run_1"] = make(bob_y=-1, stride=0, cloak_sway=2, draw_pull=0)
    frames["run_2"] = make(bob_y=0, stride=1, cloak_sway=2, draw_pull=0)
    frames["run_3"] = make(bob_y=-1, stride=0, cloak_sway=1, draw_pull=0)

    # Attack: pulling bowstring taut -> full draw gleam -> release recoil
    frames["attack_0"] = make(bob_y=0, draw_pull=2)
    frames["attack_1"] = make(bob_y=0, draw_pull=4, gleam=True)
    frames["attack_2"] = make(bob_y=1, cloak_sway=1, draw_pull=0, arrow_fired=True, gleam=True)
    frames["attack_3"] = make(bob_y=0, cloak_sway=0, draw_pull=1)

    return frames


# ===========================================================================
# 6. EMBER BARON / IMP (13 colors)
# ===========================================================================
IMP_PAL = {
    "D": "#4a1420",  # deep crimson hide shadow
    "r": "#912432",  # crimson hide midtone
    "R": "#d9483b",  # bright crimson top-center highlight
    "w": "#261829",  # charcoal bat-wing membrane
    "W": "#422b47",  # dark wing bone & horn mid
    "h": "#684770",  # obsidian horn & wing rim highlight
    "s": "#8a92a8",  # spiked steel shoulder cuff
    "S": "#d4dce8",  # horn/spike metal gleam
    "o": "#e05a1b",  # fiery orange flame outer
    "a": "#ff9e2c",  # blazing amber eyes & flame mid
    "y": "#ffe866",  # hot yellow flame core
    "e": "#ffffff",  # white-hot spark center
}


def build_imp() -> dict[str, Image.Image]:
    frames: dict[str, Image.Image] = {}

    def make(
        bob_y: int = 0,
        wing_pose: int = 0,
        tail_dx: int = 0,
        flame_size: int = 1,
        hurl_fire: bool = False,
        dive_glide: bool = False,
    ) -> Image.Image:
        c = Canvas(IMP_PAL)
        hy = bob_y + 1

        # Charcoal bat-wings behind shoulders
        # wing_pose: 0=mid, 1=up, -1=down, 2=flared wide
        for side in (-1, 1):
            cx_w = 15 if side == -1 else 16
            if wing_pose == 1:
                wy_top = 4 + hy
                wy_bot = 17 + hy
                span = 11
            elif wing_pose == -1:
                wy_top = 10 + hy
                wy_bot = 23 + hy
                span = 11
            elif wing_pose == 2:
                wy_top = 3 + hy
                wy_bot = 21 + hy
                span = 13
            else:
                wy_top = 7 + hy
                wy_bot = 20 + hy
                span = 11
            if dive_glide:
                wy_top += 2
                span = 10
            # Wing membrane fill
            for step in range(4, span + 1):
                wx = cx_w + side * step
                if not (1 <= wx <= 30):
                    continue
                t = (step - 4) / max(1, span - 4)
                y_a = int(round(wy_top + (1 - t) * 4))
                y_b = int(round(wy_bot - t * 4))
                # Scallop underside
                if step % 3 == 0:
                    y_b -= 1
                c.vline(wx, y_a, y_b, "w")
                c.px(wx, y_a, "W")
                if step >= span - 2:
                    c.px(wx, y_a, "h")
            # Wing arm strut
            c.line(cx_w + side * 4, 13 + hy, max(2, min(29, cx_w + side * (span - 1))), wy_top + 1, "W")
            c.px(max(2, min(29, cx_w + side * (span - 1))), wy_top, "h")

        # Barbed tail flicking in an S-curve
        ty = 20 + hy
        c.line(12, ty, 8 + tail_dx, ty + 2, "D")
        c.line(8 + tail_dx, ty + 2, 6 + tail_dx, ty + 5, "r")
        c.px(9 + tail_dx, ty + 1, "r")
        # Spade barb
        bx = max(2, 5 + tail_dx)
        by = min(28, ty + 5)
        c.rect(bx, by, bx + 2, by + 1, "R")
        c.px(bx, by + 1, "S")

        # Digitigrade clawed demon legs
        ly = 21 + hy + (1 if dive_glide else 0)
        for lx in (11, 18):
            c.rect(lx, ly, lx + 2, ly + 4, "D")
            c.vline(lx + 1, ly, ly + 3, "r")
            c.px(lx + 1, ly + 1, "R")
            c.px(lx, ly + 5, "h")
            c.px(lx + 2, ly + 5, "h")

        # V-tapered muscled crimson torso (center-overhead lighting)
        c.rect(10, 13 + hy, 21, 17 + hy, "D")
        c.rect(11, 13 + hy, 20, 21 + hy, "D")
        c.rect(12, 13 + hy, 19, 20 + hy, "r")
        c.rect(13, 14 + hy, 18, 17 + hy, "R")
        c.vline(15, 14 + hy, 19 + hy, "r")
        c.vline(16, 14 + hy, 19 + hy, "r")
        c.px(14, 14 + hy, "R")
        c.px(17, 14 + hy, "R")

        # Spiked steel shoulder cuffs
        for sx, tip_dx in ((9, -1), (21, 1)):
            c.rect(sx, 12 + hy, sx + 1, 14 + hy, "s")
            c.px(sx + tip_dx, 11 + hy, "S")
            c.px(sx + tip_dx, 13 + hy, "S")

        # Demon head & glowing fiery-amber eyes
        c.rect(12, 7 + hy, 19, 12 + hy, "D")
        c.rect(13, 7 + hy, 18, 11 + hy, "r")
        c.hline(14, 17, 7 + hy, "R")
        c.hline(14, 17, 8 + hy, "R")
        c.rect(12, 9 + hy, 14, 10 + hy, "#")
        c.rect(17, 9 + hy, 19, 10 + hy, "#")
        c.px(13, 9 + hy, "a")
        c.px(14, 9 + hy, "y")
        c.px(17, 9 + hy, "y")
        c.px(18, 9 + hy, "a")
        # Grimacing fangs
        c.px(14, 11 + hy, "S")
        c.px(17, 11 + hy, "S")

        # Sweeping jagged obsidian crown-horns
        c.rect(14, 5 + hy, 17, 6 + hy, "W")
        c.px(15, 5 + hy, "h")
        c.px(16, 5 + hy, "h")
        for side in (-1, 1):
            hx = 12 if side == -1 else 19
            c.rect(hx, 5 + hy, hx, 7 + hy, "W")
            c.px(hx + side, 4 + hy, "W")
            c.px(hx + side * 2, 3 + hy, "h")
            c.px(hx + side * 2, 2 + hy, "W")
            c.px(hx + side, 1 + hy, "S")
            c.px(hx + side, 2 + hy, "h")

        # Clawed arms angled outward & blazing twin flame-orbs
        if not hurl_fire:
            for hx, side in ((6, -1), (23, 1)):
                ax_elbow = 9 if side == -1 else 22
                c.line(ax_elbow, 15 + hy, hx + (1 if side == -1 else 0), 18 + hy, "D")
                c.rect(hx + (1 if side == -1 else 0), 17 + hy, hx + (2 if side == -1 else 1), 19 + hy, "r")
                fx = hx + (0 if side == -1 else 0)
                fy = 14 + hy
                c.rect(fx, fy, fx + 2, fy + 2, "o")
                c.rect(fx + (1 if side == -1 else 0), fy + 1, fx + (2 if side == -1 else 1), fy + 2, "a")
                c.px(fx + 1, fy + 1, "y")
                if flame_size >= 1:
                    c.px(fx + 1, fy - 1, "y")
                if flame_size >= 2:
                    c.px(fx + 1, fy, "e")
                    c.px(fx + (0 if side == -1 else 2), fy - 1, "a")
        else:
            # Hurling bright ember flare forward!
            c.rect(21, 15 + hy, 23, 17 + hy, "R")
            c.ellipse(23, 13 + hy, 29, 19 + hy, "o")
            c.ellipse(24, 14 + hy, 28, 18 + hy, "a")
            c.rect(25, 15 + hy, 27, 17 + hy, "y")
            c.px(26, 16 + hy, "e")
            c.px(30, 16 + hy, "y")
            c.px(29, 13 + hy, "a")
            c.px(29, 19 + hy, "a")

        return c.to_image()

    # Idle: hovering wing flap & flicking tail
    frames["idle_0"] = make(bob_y=0, wing_pose=0, tail_dx=0, flame_size=1)
    frames["idle_1"] = make(bob_y=-1, wing_pose=1, tail_dx=1, flame_size=2)
    frames["idle_2"] = make(bob_y=0, wing_pose=-1, tail_dx=0, flame_size=1)
    frames["idle_3"] = make(bob_y=1, wing_pose=0, tail_dx=-1, flame_size=2)

    # Run: sweeping wing-dive glide
    frames["run_0"] = make(bob_y=-1, wing_pose=1, tail_dx=-1, dive_glide=True, flame_size=2)
    frames["run_1"] = make(bob_y=0, wing_pose=-1, tail_dx=-2, dive_glide=True, flame_size=2)
    frames["run_2"] = make(bob_y=-1, wing_pose=0, tail_dx=-1, dive_glide=True, flame_size=1)
    frames["run_3"] = make(bob_y=-1, wing_pose=1, tail_dx=0, dive_glide=True, flame_size=2)

    # Attack: wings flared wide -> hurling bright ember flare forward
    frames["attack_0"] = make(bob_y=-1, wing_pose=2, tail_dx=1, flame_size=2)
    frames["attack_1"] = make(bob_y=-1, wing_pose=2, tail_dx=-1, flame_size=2)
    frames["attack_2"] = make(bob_y=0, wing_pose=-1, tail_dx=-1, hurl_fire=True)
    frames["attack_3"] = make(bob_y=0, wing_pose=0, tail_dx=0, flame_size=1)

    return frames


# ===========================================================================
# 7. GRAND WARDEN (14 colors)
# ===========================================================================
WARDEN_PAL = {
    "S": "#222638",  # deep gunmetal shadow
    "s": "#404966",  # gunmetal steel midtone
    "l": "#7280a6",  # lit steel plate highlight
    "W": "#b8c4e0",  # steel specular rim & mace gleam
    "G": "#94631c",  # burnished gold shadow
    "g": "#f0c444",  # gleaming gold trim & shield border
    "Y": "#fff4b8",  # bright gold highlight & rivet
    "R": "#701c28",  # crimson plume shadow
    "r": "#b3303d",  # crimson plume midtone
    "p": "#e85654",  # bright crimson plume highlight
    "a": "#ff9e2c",  # piercing amber visor glow
    "y": "#ffe87a",  # blazing visor center & slash spark
    "w": "#523224",  # mace haft leather/wood
}


def build_warden() -> dict[str, Image.Image]:
    frames: dict[str, Image.Image] = {}

    def make(
        bob_y: int = 0,
        plume_wave: int = 0,
        step: int = 0,
        shield_dx: int = 0,
        mace_pose: str = "guard",
        visor_blaze: bool = False,
    ) -> Image.Image:
        c = Canvas(WARDEN_PAL)

        # Heavy marching greaves & sabatons
        # step: 0=idle, -1=left step, 1=right step
        ly = 24 - (1 if step == -1 else 0)
        ry = 24 - (1 if step == 1 else 0)
        lx = 10 - (1 if step == -1 else 0)
        rx = 18 + (1 if step == 1 else 0)
        for gx, gy in ((lx, ly), (rx, ry)):
            c.rect(gx, gy, gx + 3, min(29, gy + 5), "S")
            c.rect(gx + 1, gy, gx + 2, min(28, gy + 4), "s")
            c.px(gx + 1, gy + 1, "l")
            c.hline(gx + 1, gx + 2, gy + 2, "g")
            c.hline(gx, gx + 3, min(29, gy + 5), "S")
            c.px(gx + 1, min(29, gy + 4), "l")

        # Heavy cuirass & layered tassets (center-overhead lighting)
        ty = 14 + bob_y
        c.rect(10, ty, 21, ty + 10, "S")
        c.rect(11, ty, 20, ty + 9, "s")
        c.rect(13, ty + 1, 18, ty + 7, "l")
        c.vline(15, ty + 1, ty + 5, "W")
        c.vline(16, ty + 1, ty + 5, "W")
        # Gold belt & citadel cross chest trim
        c.hline(10, 21, ty + 7, "G")
        c.hline(11, 20, ty + 7, "g")
        c.rect(14, ty + 6, 17, ty + 8, "g")
        c.px(15, ty + 7, "Y")
        c.px(16, ty + 7, "Y")

        # Layered heavy pauldrons with gold trim & rivets
        for px0 in (7, 20):
            c.rect(px0, ty - 1, px0 + 4, ty + 3, "S")
            c.rect(px0 + 1, ty - 1, px0 + 3, ty + 2, "s")
            c.hline(px0 + 1, px0 + 3, ty - 1, "l")
            c.hline(px0, px0 + 4, ty + 2, "g")
            c.px(px0 + 2, ty, "W")

        # Horned greathelm + flowing crimson crest plume
        hy = 6 + bob_y
        c.rect(11, hy, 20, hy + 7, "S")
        c.rect(12, hy, 19, hy + 6, "s")
        c.rect(14, hy + 1, 17, hy + 6, "l")
        c.vline(15, hy + 1, hy + 5, "W")
        c.vline(16, hy + 1, hy + 5, "W")
        # Gold brow crown band
        c.hline(11, 20, hy + 1, "g")
        c.hline(14, 17, hy + 1, "Y")
        # Visor slit + piercing amber eyes
        c.hline(12, 19, hy + 3, "#")
        c.px(13, hy + 3, "a")
        c.px(14, hy + 3, "y" if visor_blaze else "a")
        c.px(17, hy + 3, "y" if visor_blaze else "a")
        c.px(18, hy + 3, "a")
        # Steel-and-gold helm horns
        for side in (-1, 1):
            hx = 10 if side == -1 else 21
            c.rect(hx, hy + 1, hx, hy + 2, "G")
            c.px(hx + side, hy, "g")
            c.px(hx + side * 2, hy - 1, "l")
            c.px(hx + side * 2, hy - 2, "W")
        # Flowing crimson crest plume
        c.rect(14, hy - 3, 17, hy - 1, "r")
        c.hline(14, 17, hy - 3, "p")
        c.px(13 - plume_wave, hy - 3, "r")
        c.px(12 - plume_wave, hy - 2, "R")
        c.px(18 + plume_wave, hy - 3, "p")
        c.px(19 + plume_wave, hy - 2, "r")

        # Colossal gilded heater tower shield on left side
        sx0 = 2 + shield_dx
        sx1 = sx0 + 7
        sy0 = 13 + bob_y
        sy1 = 26 + bob_y
        for y in range(sy0, sy1 + 1):
            taper = max(0, (y - (sy1 - 3)))
            c.hline(sx0 + taper, sx1 - taper, y, "g")
        c.rect(sx0 + 1, sy0 + 1, sx1 - 1, sy1 - 3, "s")
        c.hline(sx0 + 2, sx1 - 2, sy0 + 1, "l")
        c.hline(sx0 + 1, sx1 - 1, sy0 + 4, "S")
        # Embossed gold citadel cross & corner rivets
        c.vline(sx0 + 3, sy0 + 2, sy1 - 3, "g")
        c.vline(sx0 + 4, sy0 + 2, sy1 - 3, "Y")
        c.hline(sx0 + 2, sx1 - 2, sy0 + 5, "g")
        c.px(sx0 + 1, sy0 + 1, "Y")
        c.px(sx1 - 1, sy0 + 1, "Y")

        # Heavy flanged iron-and-gold war mace on right side
        if mace_pose == "guard":
            mx = 26
            my = 10 + bob_y
            c.vline(mx, my + 4, my + 12, "w")
            # Flanged mace head
            c.rect(mx - 2, my, mx + 2, my + 4, "s")
            c.rect(mx - 1, my, mx + 1, my + 4, "l")
            c.px(mx, my - 1, "g")
            c.px(mx - 3, my + 2, "g")
            c.px(mx + 3, my + 2, "g")
            c.px(mx, my + 2, "Y")
            c.px(mx - 1, my + 1, "W")
            c.px(mx + 1, my + 1, "W")
        elif mace_pose == "raise":
            mx = 24
            my = 3 + bob_y
            c.vline(mx, my + 5, my + 12, "w")
            # Armored gauntlet gripping haft
            c.rect(mx - 1, my + 8, mx + 1, my + 10, "s")
            c.px(mx, my + 9, "l")
            c.rect(mx - 2, my, mx + 2, my + 4, "l")
            c.px(mx, my - 1, "Y")
            c.px(mx - 3, my + 2, "Y")
            c.px(mx + 3, my + 2, "Y")
            c.rect(mx - 1, my + 1, mx + 1, my + 3, "g")
            c.px(mx, my + 1, "W")
        elif mace_pose == "smash":
            # Smashing downward-forward blow + bright kinetic arc
            c.line(21, 16 + bob_y, 26, 22 + bob_y, "w")
            mx, my = 27, 23 + bob_y
            c.rect(mx - 2, my - 2, mx + 2, my + 2, "s")
            c.rect(mx - 1, my - 1, mx + 1, my + 1, "g")
            c.px(mx + 3, my, "Y")
            c.px(mx, my + 3, "Y")
            c.px(mx, my - 3, "W")
            # Continuous golden-steel smash arc
            c.line(26, 10, 29, 14, "W")
            c.line(29, 14, 30, 19, "y")
            c.line(30, 19, 28, 25, "y")
            c.px(25, 27, "W")

        return c.to_image()

    # Idle: armored breathing + plume sway
    frames["idle_0"] = make(bob_y=0, plume_wave=0)
    frames["idle_1"] = make(bob_y=1, plume_wave=1)
    frames["idle_2"] = make(bob_y=1, plume_wave=1, visor_blaze=True)
    frames["idle_3"] = make(bob_y=0, plume_wave=0)

    # Run: heavy marching greaves (idle / step_L / passing / step_R)
    frames["run_0"] = make(bob_y=0, step=-1, plume_wave=1, shield_dx=1)
    frames["run_1"] = make(bob_y=-1, step=0, plume_wave=2, shield_dx=1)
    frames["run_2"] = make(bob_y=0, step=1, plume_wave=1, shield_dx=1)
    frames["run_3"] = make(bob_y=1, step=0, plume_wave=0, shield_dx=1)

    # Attack: shield brace + raise mace overhead -> smash forward blow
    frames["attack_0"] = make(bob_y=0, shield_dx=3, mace_pose="raise", visor_blaze=True)
    frames["attack_1"] = make(bob_y=-1, shield_dx=3, mace_pose="raise", plume_wave=1, visor_blaze=True)
    frames["attack_2"] = make(bob_y=1, shield_dx=2, mace_pose="smash", plume_wave=2, visor_blaze=True)
    frames["attack_3"] = make(bob_y=1, shield_dx=1, mace_pose="guard", plume_wave=0)

    return frames


# ===========================================================================
# EXPORT & VERIFICATION
# ===========================================================================
def build_bosses_a() -> dict[str, Image.Image]:
    """Return all 84 32x32 RGBA frames for the first 7 Dungeonle boss skins."""
    builders = {
        "slime": build_slime,
        "mimic": build_mimic,
        "mage": build_mage,
        "myconid": build_myconid,
        "archer": build_archer,
        "imp": build_imp,
        "warden": build_warden,
    }
    frames: dict[str, Image.Image] = {}
    for skin in SKINS:
        built = builders[skin]()
        for anim in ANIMS:
            for idx in range(4):
                suffix = f"{anim}_{idx}"
                frames[f"boss_{skin}_{suffix}"] = built[suffix]
    return frames


def validate_frames(frames: dict[str, Image.Image]) -> dict[str, int]:
    """Verify 84 frames, exact 32x32 RGBA, binary alpha, 1px outline, and <=14 colors/boss."""
    assert len(frames) == 84, f"Expected 84 frames, got {len(frames)}"
    outline_rgb = _hex(OUTLINE)[:3]
    color_counts: dict[str, int] = {}

    for skin in SKINS:
        skin_colors: set[tuple[int, int, int]] = set()
        for anim in ANIMS:
            for idx in range(4):
                key = f"boss_{skin}_{anim}_{idx}"
                assert key in frames, f"Missing frame {key}"
                im = frames[key]
                assert im.size == (32, 32) and im.mode == "RGBA", f"Bad spec {key}: {im.size} {im.mode}"
                px = im.load()
                for y in range(32):
                    for x in range(32):
                        r, g, b, a = px[x, y]
                        assert a in (0, 255), f"Semi-transparent pixel in {key} at ({x},{y}) a={a}"
                        if a == 255:
                            skin_colors.add((r, g, b))
                            # Verify every opaque pixel adjacent to transparency is #1c1221
                            is_edge = False
                            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                                if not (0 <= nx < 32 and 0 <= ny < 32) or px[nx, ny][3] == 0:
                                    is_edge = True
                                    break
                            if is_edge:
                                assert (r, g, b) == outline_rgb, (
                                    f"Non-outline border pixel in {key} at ({x},{y}): {(r, g, b)}"
                                )
        assert len(skin_colors) <= 14, f"{skin} exceeds 14 colors: {len(skin_colors)}"
        color_counts[skin] = len(skin_colors)
    return color_counts


def render_preview(frames: dict[str, Image.Image], out_path: Path) -> None:
    """Save a labeled 3x-zoomed preview sheet showing all 7 bosses x 12 frames."""
    cols = [f"{anim}_{i}" for anim in ANIMS for i in range(4)]
    label_w = 64
    header_h = 16
    cell = 34
    w = label_w + len(cols) * cell
    h = header_h + len(SKINS) * cell
    sheet = Image.new("RGBA", (w, h), (26, 20, 32, 255))
    draw = ImageDraw.Draw(sheet)

    for c_idx, col_name in enumerate(cols):
        x0 = label_w + c_idx * cell
        short = col_name.replace("idle_", "i").replace("run_", "r").replace("attack_", "a")
        draw.text((x0 + 10, 3), short, fill=(220, 212, 235, 255))

    for r_idx, skin in enumerate(SKINS):
        y0 = header_h + r_idx * cell
        draw.text((6, y0 + 12), skin, fill=(245, 210, 130, 255))
        for c_idx, col_name in enumerate(cols):
            x0 = label_w + c_idx * cell
            bg = (36, 28, 44, 255) if (r_idx + c_idx) % 2 == 0 else (30, 23, 37, 255)
            tile = Image.new("RGBA", (cell, cell), bg)
            tile.alpha_composite(frames[f"boss_{skin}_{col_name}"], (1, 1))
            sheet.alpha_composite(tile, (x0, y0))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    scaled = sheet.resize((sheet.width * 3, sheet.height * 3), Image.Resampling.NEAREST)
    scaled.save(out_path)
    print(f"Saved 3x preview ({scaled.size}) -> {out_path}")


if __name__ == "__main__":
    all_frames = build_bosses_a()
    counts = validate_frames(all_frames)
    print(f"Total frames: {len(all_frames)}")
    for skin_name, n_cols in counts.items():
        print(f"  {skin_name}: 12 frames OK, {n_cols}/14 unique RGB colors")
    preview = Path(
        "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/bosses_a_preview.png"
    )
    render_preview(all_frames, preview)
