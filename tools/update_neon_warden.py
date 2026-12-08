#!/usr/bin/env python3
"""
Enlarges Neon City's Robot Armored Warden (`elite_idle_0..3`, `elite_attack_0..1`)
from tiny 22x22 (~17x17px) sprites to chunky native 28x28 (~24x24px) sprites so
it matches the imposing size of the Keep Armored Warden at 1:1 PIXEL_SCALE.

Preserves every other tile, prop, mob, and boss in `public/assets/themes/neon_sheet.png`
and expands `neon_sheet.json` height from 114 -> 144 to hold the 6 new 28x28 frames.
"""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
NEON_PNG = ROOT / "public" / "assets" / "themes" / "neon_sheet.png"
NEON_JSON = ROOT / "public" / "assets" / "themes" / "neon_sheet.json"

PAL: dict[str, tuple[int, int, int, int]] = {
    "#": (28, 18, 33, 255),      # #1c1221 unified outline
    "k": (35, 33, 61, 255),      # #23213d deep mech slate shadow
    "s": (52, 54, 89, 255),      # #343659 mech slate mid-dark
    "m": (78, 84, 130, 255),     # #4e5482 steel armor midtone
    "l": (124, 132, 176, 255),   # #7c84b0 bright steel highlight
    "h": (172, 177, 197, 255),   # #acb1c5 crisp overhead steel gleam
    "C": (24, 87, 115, 255),     # #185773 deep cyan energy frame
    "c": (43, 168, 191, 255),    # #2ba8bf cyan energy mid
    "b": (73, 210, 220, 255),    # #49d2dc neon cyan glow
    "e": (220, 242, 235, 255),   # #dcf2eb bright cyan-white core gleam
    "p": (158, 52, 148, 255),    # #9e3494 deep magenta visor rim
    "M": (224, 90, 217, 255),    # #e05ad9 bright neon magenta visor / baton
    "P": (240, 189, 224, 255),   # #f0bde0 pale magenta highlight
}


class Grid:
    def __init__(self, w: int = 28, h: int = 28) -> None:
        self.w = w
        self.h = h
        self.buf: dict[tuple[int, int], str] = {}

    def px(self, x: int, y: int, ch: str) -> None:
        if 1 <= x <= self.w - 2 and 1 <= y <= self.h - 2:
            self.buf[(x, y)] = ch

    def rect(self, x0: int, y0: int, x1: int, y1: int, ch: str) -> None:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, ch)

    def hline(self, x0: int, x1: int, y: int, ch: str) -> None:
        for x in range(x0, x1 + 1):
            self.px(x, y, ch)

    def vline(self, x: int, y0: int, y1: int, ch: str) -> None:
        for y in range(y0, y1 + 1):
            self.px(x, y, ch)

    def to_image(self) -> Image.Image:
        # Place 1px # outline around all painted pixels while keeping 1px outer border (0, 27) empty
        coords = list(self.buf.keys())
        outlined = dict(self.buf)
        for x, y in coords:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 1 <= nx <= self.w - 2 and 1 <= ny <= self.h - 2 and (nx, ny) not in self.buf:
                    outlined[(nx, ny)] = "#"
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        pix = img.load()
        for (x, y), ch in outlined.items():
            pix[x, y] = PAL[ch]
        return img


def make_frame(
    bob: int = 0,
    left_foot_dy: int = 0,
    right_foot_dy: int = 0,
    shield_dx: int = 0,
    attack_phase: int = 0,  # 0=idle, 1=windup raise, 2=bash+baton strike
) -> Image.Image:
    g = Grid(28, 28)

    hy = 3 + bob
    ty = 9 + bob

    # Two chunky mech legs & heavy steel boots
    ly_bot = min(25, 24 + left_foot_dy)
    ry_bot = min(25, 24 + right_foot_dy)
    # Left leg (under shield side)
    g.rect(9, ty + 9, 12, ly_bot - 1, "k")
    g.rect(10, ty + 9, 12, ly_bot - 2, "s")
    g.rect(8, ly_bot - 1, 12, ly_bot, "m")
    g.hline(9, 11, ly_bot - 1, "l")
    # Right leg
    g.rect(15, ty + 9, 18, ry_bot - 1, "k")
    g.rect(15, ty + 9, 17, ry_bot - 2, "s")
    g.rect(15, ry_bot - 1, 19, ry_bot, "m")
    g.hline(16, 18, ry_bot - 1, "l")

    # Heavy armored torso + waist belt
    g.rect(8, ty + 1, 19, ty + 9, "s")
    g.rect(9, ty + 1, 18, ty + 7, "m")
    g.hline(10, 17, ty + 1, "l")
    # Waist armor band + cyan buckle
    g.hline(8, 19, ty + 8, "k")
    g.hline(12, 15, ty + 8, "b")

    # Massive shoulder pauldrons
    g.rect(6, ty, 10, ty + 4, "m")
    g.hline(7, 9, ty, "h")
    g.rect(7, ty + 1, 9, ty + 3, "l")
    g.rect(17, ty, 21, ty + 4, "m")
    g.hline(18, 20, ty, "h")
    g.rect(18, ty + 1, 20, ty + 3, "l")

    # Glowing cyan chest reactor core
    g.rect(12, ty + 3, 15, ty + 6, "C")
    g.rect(13, ty + 4, 14, ty + 5, "b")
    g.px(13, ty + 4, "e")

    # Domed mech helmet with twin comms nubs & glowing magenta visor slit
    g.rect(10, hy, 17, hy + 6, "s")
    g.rect(11, hy, 16, hy + 5, "m")
    g.hline(11, 16, hy, "l")
    g.hline(12, 15, hy, "h")
    # Twin helmet antennae / sensor fins
    g.px(9, max(2, hy - 1), "c")
    g.px(9, hy, "l")
    g.px(18, max(2, hy - 1), "c")
    g.px(18, hy, "l")
    # Dark visor recess + glowing magenta visor slit
    g.rect(10, hy + 2, 17, hy + 4, "k")
    g.hline(11, 16, hy + 3, "M")
    g.hline(13, 14, hy + 3, "P")

    # Heavy Plasma Baton in right hand (x=20..25)
    if attack_phase == 0:
        g.rect(20, ty + 4, 21, ty + 8, "s")
        g.vline(22, ty + 2, ty + 9, "k")
        g.vline(23, ty + 2, ty + 8, "l")
        g.rect(22, max(2, ty - 1), 24, ty + 1, "c")
        g.px(23, max(2, ty - 1), "e")
        g.px(23, ty, "b")
    elif attack_phase == 1:
        # Baton raised high overhead with magenta-cyan charge flare
        g.rect(20, ty + 2, 22, ty + 5, "s")
        g.vline(22, max(2, ty - 4), ty + 3, "l")
        g.rect(21, max(2, ty - 6), 24, max(3, ty - 3), "M")
        g.px(22, max(2, ty - 5), "e")
        g.px(23, max(2, ty - 4), "P")
    else:
        # Forward baton slam & glowing slash trail
        g.rect(20, ty + 4, 22, ty + 7, "s")
        g.hline(22, 25, ty + 6, "l")
        g.rect(24, ty + 5, 25, ty + 8, "b")
        g.px(25, ty + 6, "e")
        g.vline(25, ty + 2, ty + 4, "M")
        g.px(24, ty + 1, "P")

    # Large glowing Cyber Riot Shield on left flank (pushes forward during bash)
    sx0 = max(2, 3 + shield_dx)
    sx1 = sx0 + 4
    sy0 = ty + (1 if attack_phase == 1 else 2)
    sy1 = min(23, sy0 + 10)
    g.rect(sx0, sy0, sx1, sy1, "k")
    g.rect(sx0 + 1, sy0, sx1 - 1, sy1, "m")
    g.hline(sx0 + 1, sx1 - 1, sy0, "h")
    g.rect(sx0 + 1, sy0 + 2, sx1 - 1, sy1 - 2, "C")
    g.vline(sx0 + 2, sy0 + 2, sy1 - 2, "b")
    if attack_phase == 2:
        g.vline(sx0 + 2, sy0 + 3, sy1 - 3, "e")
        g.px(max(2, sx0 - 1), sy0 + 5, "b")
        g.px(max(2, sx0 - 1), sy0 + 6, "e")
    else:
        g.px(sx0 + 2, sy0 + 4, "e")
        g.px(sx0 + 2, sy0 + 5, "e")

    img = g.to_image()
    bb = img.getbbox()
    assert bb is not None
    assert bb[0] >= 1 and bb[1] >= 1 and bb[2] <= 27 and bb[3] <= 27, f"Border touch: {bb}"
    return img


def main() -> None:
    sheet = Image.open(NEON_PNG).convert("RGBA")
    meta = json.loads(NEON_JSON.read_text(encoding="utf-8"))

    old_w, old_h = sheet.size
    assert old_w == 290 and old_h == 114, f"Unexpected neon_sheet size {sheet.size}"

    # Expand canvas vertically to fit 6 chunky 28x28 elite frames cleanly
    new_h = 144
    out = Image.new("RGBA", (old_w, new_h), (0, 0, 0, 0))
    out.paste(sheet, (0, 0))

    # Clear old tiny 22x22 elite region cleanly so no orphan sprite fragments remain
    clear_box = Image.new("RGBA", (144, 22), (0, 0, 0, 0))
    out.paste(clear_box, (146, 62))

    frames = [
        ("elite_idle_0", make_frame(bob=0, left_foot_dy=0, right_foot_dy=0, shield_dx=0, attack_phase=0)),
        ("elite_idle_1", make_frame(bob=1, left_foot_dy=1, right_foot_dy=0, shield_dx=0, attack_phase=0)),
        ("elite_idle_2", make_frame(bob=0, left_foot_dy=0, right_foot_dy=1, shield_dx=0, attack_phase=0)),
        ("elite_idle_3", make_frame(bob=1, left_foot_dy=0, right_foot_dy=0, shield_dx=0, attack_phase=0)),
        ("elite_attack_0", make_frame(bob=0, left_foot_dy=0, right_foot_dy=-1, shield_dx=0, attack_phase=1)),
        ("elite_attack_1", make_frame(bob=1, left_foot_dy=1, right_foot_dy=1, shield_dx=-1, attack_phase=2)),
    ]

    row_y = 114
    for idx, (name, img) in enumerate(frames):
        x = 2 + idx * 30
        out.paste(img, (x, row_y))
        meta["frames"][name] = {
            "frame": {"x": x, "y": row_y, "w": 28, "h": 28},
            "rotated": False,
            "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": 28, "h": 28},
            "sourceSize": {"w": 28, "h": 28},
        }

    meta["meta"]["size"] = {"w": old_w, "h": new_h}
    out.save(NEON_PNG)
    NEON_JSON.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Updated 6 native 28x28 Neon Robot Warden frames -> {NEON_PNG.name} {out.size}")


if __name__ == "__main__":
    main()
