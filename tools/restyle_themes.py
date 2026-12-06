#!/usr/bin/env python3
"""
Cohesive hue-shifted pixel craft pass for Dungeonle's 7 themed world sheets:
  keep, reef, haunted, neon, candy, space, sky.

Design goals ("restyling at most, no complete revamps"):
  - Slightly desaturate raw high-chroma fills (candy pastels, neon cyan/magenta,
    harsh orange pumpkins, bright reef pinks/reds) while keeping floor tiles
    noticeably calmer than walls, props, blocks, and enemies.
  - Hue-shift shadows cool (toward deep plum/indigo) and highlights warm
    (toward cream/ivory), unifying dark entity/prop outlines to #1c1221.
  - Add crisp handcrafted surface details & subtle asymmetry (stone cracks &
    bevels, wood grain, worn patina, specular glints, and clean directional
    cel shading on Reef, Neon, Haunted, and sibling mobs).

Hard invariants verified on every run:
  1. Image dimensions and every frame rect in *_sheet.json remain 100% unchanged
     (JSON files are read-only and never modified).
  2. Across reef, neon, and haunted sheets, ZERO opaque pixels (alpha > 0)
     touch the 1px outer border (x=0, x=w-1, y=0, y=h-1) of any monster frame.
  3. On reef_sheet.png, charger_* (swordfish) and boss_* (anglerfish) remain
     facing RIGHT (+x).
"""

from __future__ import annotations

import argparse
import colorsys
import io
import json
import subprocess
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw, PngImagePlugin

ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT / "public" / "assets" / "themes"
DEFAULT_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/themes_preview.png"
)

THEMES = ("keep", "reef", "haunted", "neon", "candy", "space", "sky")
MOB_PREFIXES = ("chaser_", "shooter_", "charger_", "elite_", "boss_")

INK = (28, 18, 33, 255)  # #1c1221 unified obsidian-plum outline
RESTYLE_MARKER_KEY = "dungeonle_restyled"
RESTYLE_MARKER_VAL = "v3"


@dataclass(frozen=True)
class ColorProfile:
    sat_scale: float = 0.88
    high_sat_knee: float = 0.55
    high_sat_compress: float = 0.65
    val_scale: float = 1.0
    cool_shadow_amt: float = 0.24
    warm_highlight_amt: float = 0.16
    contrast_lift: float = 0.0


@dataclass(frozen=True)
class ThemeSpec:
    name: str
    outline_rgbs: tuple[tuple[int, int, int], ...]
    interior_dark_keep: tuple[tuple[int, int, int], ...]
    outline_luma_max: float
    floor: ColorProfile
    wall: ColorProfile
    prop: ColorProfile
    mob: ColorProfile
    cel_mob_prefixes: tuple[str, ...] = ()
    cel_prop_names: tuple[str, ...] = ()
    no_outline_frames: tuple[str, ...] = ()


THEME_SPECS: dict[str, ThemeSpec] = {
    "keep": ThemeSpec(
        name="keep",
        outline_rgbs=((28, 18, 22),),
        interior_dark_keep=(),
        outline_luma_max=0.18,
        floor=ColorProfile(
            sat_scale=0.76, high_sat_knee=0.40, high_sat_compress=0.60,
            val_scale=0.95, cool_shadow_amt=0.22, warm_highlight_amt=0.10, contrast_lift=-0.04,
        ),
        wall=ColorProfile(
            sat_scale=0.82, val_scale=0.97, cool_shadow_amt=0.24, warm_highlight_amt=0.12,
        ),
        prop=ColorProfile(
            sat_scale=0.88, high_sat_knee=0.55, high_sat_compress=0.70,
            val_scale=1.0, cool_shadow_amt=0.26, warm_highlight_amt=0.16,
        ),
        mob=ColorProfile(
            sat_scale=0.90, high_sat_knee=0.58, high_sat_compress=0.72,
            val_scale=1.0, cool_shadow_amt=0.28, warm_highlight_amt=0.18,
        ),
        cel_mob_prefixes=("chaser_", "boss_"),
        cel_prop_names=("knight_top", "knight_bottom", "urns"),
        no_outline_frames=("cobweb", "rug_l", "rug_r"),
    ),
    "reef": ThemeSpec(
        name="reef",
        outline_rgbs=((13, 42, 74),),
        interior_dark_keep=((42, 58, 112),),
        outline_luma_max=0.22,
        floor=ColorProfile(
            sat_scale=0.68, high_sat_knee=0.45, high_sat_compress=0.55,
            val_scale=0.92, cool_shadow_amt=0.14, warm_highlight_amt=0.12, contrast_lift=-0.06,
        ),
        wall=ColorProfile(
            sat_scale=0.78, high_sat_knee=0.50, high_sat_compress=0.55,
            val_scale=0.94, cool_shadow_amt=0.26, warm_highlight_amt=0.14,
        ),
        prop=ColorProfile(
            sat_scale=0.82, high_sat_knee=0.52, high_sat_compress=0.60,
            val_scale=0.99, cool_shadow_amt=0.28, warm_highlight_amt=0.16,
        ),
        mob=ColorProfile(
            sat_scale=0.83, high_sat_knee=0.50, high_sat_compress=0.55,
            val_scale=1.0, cool_shadow_amt=0.28, warm_highlight_amt=0.18,
        ),
        cel_mob_prefixes=("chaser_", "shooter_", "charger_", "elite_", "boss_"),
        cel_prop_names=("block", "coral_fan", "anemone"),
    ),
    "haunted": ThemeSpec(
        name="haunted",
        outline_rgbs=((18, 8, 24),),
        interior_dark_keep=((42, 42, 58), (42, 24, 48)),
        outline_luma_max=0.16,
        floor=ColorProfile(
            sat_scale=0.74, high_sat_knee=0.45, high_sat_compress=0.58,
            val_scale=0.92, cool_shadow_amt=0.26, warm_highlight_amt=0.10, contrast_lift=-0.04,
        ),
        wall=ColorProfile(
            sat_scale=0.78, high_sat_knee=0.48, high_sat_compress=0.60,
            val_scale=0.93, cool_shadow_amt=0.28, warm_highlight_amt=0.14,
        ),
        prop=ColorProfile(
            sat_scale=0.84, high_sat_knee=0.55, high_sat_compress=0.65,
            val_scale=0.97, cool_shadow_amt=0.28, warm_highlight_amt=0.14,
        ),
        mob=ColorProfile(
            sat_scale=0.85, high_sat_knee=0.56, high_sat_compress=0.64,
            val_scale=0.98, cool_shadow_amt=0.28, warm_highlight_amt=0.14,
        ),
        cel_mob_prefixes=("chaser_", "shooter_", "charger_", "elite_"),
        cel_prop_names=("tombstone", "cauldron"),
    ),
    "neon": ThemeSpec(
        name="neon",
        outline_rgbs=((5, 6, 15), (11, 14, 30)),
        interior_dark_keep=((11, 14, 30),),
        outline_luma_max=0.14,
        floor=ColorProfile(
            sat_scale=0.70, high_sat_knee=0.45, high_sat_compress=0.52,
            val_scale=0.92, cool_shadow_amt=0.20, warm_highlight_amt=0.08, contrast_lift=-0.03,
        ),
        wall=ColorProfile(
            sat_scale=0.72, high_sat_knee=0.46, high_sat_compress=0.48,
            val_scale=0.94, cool_shadow_amt=0.24, warm_highlight_amt=0.10,
        ),
        prop=ColorProfile(
            sat_scale=0.78, high_sat_knee=0.50, high_sat_compress=0.52,
            val_scale=0.98, cool_shadow_amt=0.26, warm_highlight_amt=0.12,
        ),
        mob=ColorProfile(
            sat_scale=0.82, high_sat_knee=0.52, high_sat_compress=0.55,
            val_scale=0.99, cool_shadow_amt=0.26, warm_highlight_amt=0.14,
        ),
        cel_mob_prefixes=("chaser_", "shooter_", "charger_", "elite_", "boss_"),
        cel_prop_names=("cone",),
    ),
    "candy": ThemeSpec(
        name="candy",
        outline_rgbs=((107, 45, 92), (58, 24, 48)),
        interior_dark_keep=((107, 45, 92), (107, 53, 32)),
        outline_luma_max=0.28,
        floor=ColorProfile(
            sat_scale=0.96, high_sat_knee=0.72, high_sat_compress=0.90,
            val_scale=0.98, cool_shadow_amt=0.06, warm_highlight_amt=0.04, contrast_lift=0.0,
        ),
        wall=ColorProfile(
            sat_scale=0.98, high_sat_knee=0.72, high_sat_compress=0.90,
            val_scale=1.0, cool_shadow_amt=0.10, warm_highlight_amt=0.10,
        ),
        prop=ColorProfile(
            sat_scale=1.0, high_sat_knee=0.75, high_sat_compress=0.92,
            val_scale=1.02, cool_shadow_amt=0.12, warm_highlight_amt=0.14,
        ),
        mob=ColorProfile(
            sat_scale=1.0, high_sat_knee=0.75, high_sat_compress=0.92,
            val_scale=1.02, cool_shadow_amt=0.12, warm_highlight_amt=0.14,
        ),
        cel_mob_prefixes=("chaser_", "shooter_", "boss_"),
        cel_prop_names=("gumdrop", "gumdrop_mint"),
    ),
    "space": ThemeSpec(
        name="space",
        outline_rgbs=((21, 11, 46),),
        interior_dark_keep=((43, 45, 85),),
        outline_luma_max=0.18,
        floor=ColorProfile(
            sat_scale=0.78, high_sat_knee=0.50, high_sat_compress=0.60,
            val_scale=0.94, cool_shadow_amt=0.20, warm_highlight_amt=0.12, contrast_lift=-0.03,
        ),
        wall=ColorProfile(
            sat_scale=0.82, high_sat_knee=0.50, high_sat_compress=0.60,
            val_scale=0.96, cool_shadow_amt=0.26, warm_highlight_amt=0.14,
        ),
        prop=ColorProfile(
            sat_scale=0.84, high_sat_knee=0.52, high_sat_compress=0.60,
            val_scale=0.99, cool_shadow_amt=0.26, warm_highlight_amt=0.16,
        ),
        mob=ColorProfile(
            sat_scale=0.82, high_sat_knee=0.50, high_sat_compress=0.55,
            val_scale=0.98, cool_shadow_amt=0.26, warm_highlight_amt=0.16,
        ),
        cel_mob_prefixes=("chaser_", "charger_", "boss_"),
        cel_prop_names=("planet", "moon_rock"),
    ),
    "sky": ThemeSpec(
        name="sky",
        outline_rgbs=((35, 48, 94),),
        interior_dark_keep=((61, 68, 106), (79, 88, 136)),
        outline_luma_max=0.26,
        floor=ColorProfile(
            sat_scale=0.72, high_sat_knee=0.40, high_sat_compress=0.55,
            val_scale=0.90, cool_shadow_amt=0.16, warm_highlight_amt=0.06, contrast_lift=-0.06,
        ),
        wall=ColorProfile(
            sat_scale=0.78, high_sat_knee=0.45, high_sat_compress=0.58,
            val_scale=0.93, cool_shadow_amt=0.22, warm_highlight_amt=0.10,
        ),
        prop=ColorProfile(
            sat_scale=0.84, high_sat_knee=0.50, high_sat_compress=0.62,
            val_scale=0.97, cool_shadow_amt=0.24, warm_highlight_amt=0.14,
        ),
        mob=ColorProfile(
            sat_scale=0.86, high_sat_knee=0.52, high_sat_compress=0.62,
            val_scale=0.98, cool_shadow_amt=0.26, warm_highlight_amt=0.14,
        ),
        cel_mob_prefixes=("chaser_", "shooter_", "boss_"),
        cel_prop_names=("cloud", "balloon_top"),
    ),
}


def clamp_u8(v: float) -> int:
    return max(0, min(255, int(round(v))))


def rgb_luma(r: int, g: int, b: int) -> float:
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def rgb_dist(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def lerp_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        clamp_u8(a[0] + (b[0] - a[0]) * t),
        clamp_u8(a[1] + (b[1] - a[1]) * t),
        clamp_u8(a[2] + (b[2] - a[2]) * t),
    )


def hue_shift_color(rgba: tuple[int, int, int, int], prof: ColorProfile) -> tuple[int, int, int, int]:
    """Desaturate high-chroma fills and shift shadows cool (plum) / highlights warm (ivory)."""
    r, g, b, a = rgba
    if a == 0:
        return rgba
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    h, l, s = colorsys.rgb_to_hls(rf, gf, bf)

    s = s * prof.sat_scale
    if s > prof.high_sat_knee:
        s = prof.high_sat_knee + (s - prof.high_sat_knee) * prof.high_sat_compress
    s = max(0.0, min(1.0, s))

    l = l * prof.val_scale
    if prof.contrast_lift != 0.0:
        l = 0.5 + (l - 0.5) * (1.0 + prof.contrast_lift)
    l = max(0.0, min(1.0, l))

    nr, ng, nb = colorsys.hls_to_rgb(h, l, s)
    rgb = (clamp_u8(nr * 255), clamp_u8(ng * 255), clamp_u8(nb * 255))

    lum = rgb_luma(*rgb)
    if lum < 0.56 and prof.cool_shadow_amt > 0.0:
        t = ((0.56 - lum) / 0.56) ** 1.25 * prof.cool_shadow_amt
        rgb = lerp_rgb(rgb, (38, 24, 58), t)

    if lum > 0.54 and prof.warm_highlight_amt > 0.0:
        t = ((lum - 0.54) / 0.46) * prof.warm_highlight_amt
        rgb = lerp_rgb(rgb, (255, 246, 224), t)

    return (rgb[0], rgb[1], rgb[2], a)


def shift_shade(rgba: tuple[int, int, int, int], step: float) -> tuple[int, int, int, int]:
    """
    Create a subtle hue-shifted cel shade from a base RGBA pixel:
      step > 0 -> warm cream highlight
      step < 0 -> cool plum-indigo shadow
    """
    r, g, b, a = rgba
    if a == 0:
        return rgba
    if step > 0:
        lifted = lerp_rgb((r, g, b), (255, 247, 224), min(0.28, step * 0.18))
        rf, gf, bf = lifted[0] / 255.0, lifted[1] / 255.0, lifted[2] / 255.0
        h, l, s = colorsys.rgb_to_hls(rf, gf, bf)
        l = min(0.94, l + step * 0.055)
        s = max(0.0, s * (1.0 - step * 0.05))
        nr, ng, nb = colorsys.hls_to_rgb(h, l, s)
        return (clamp_u8(nr * 255), clamp_u8(ng * 255), clamp_u8(nb * 255), a)
    else:
        amt = -step
        deep = lerp_rgb((r, g, b), (40, 24, 62), min(0.38, amt * 0.22))
        rf, gf, bf = deep[0] / 255.0, deep[1] / 255.0, deep[2] / 255.0
        h, l, s = colorsys.rgb_to_hls(rf, gf, bf)
        l = max(0.12, l - amt * 0.06)
        nr, ng, nb = colorsys.hls_to_rgb(h, l, s)
        return (clamp_u8(nr * 255), clamp_u8(ng * 255), clamp_u8(nb * 255), a)


def frame_category(frame_name: str) -> str:
    if frame_name.startswith("floor_"):
        return "floor"
    if frame_name.startswith("wall_"):
        return "wall"
    if frame_name.startswith(MOB_PREFIXES):
        return "mob"
    return "prop"


def is_silhouette_boundary(px, w: int, h: int, x: int, y: int) -> bool:
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if nx < 0 or nx >= w or ny < 0 or ny >= h:
            return True
        if px[nx, ny][3] == 0:
            return True
    return False


def restyle_frame_colors(crop: Image.Image, frame_name: str, spec: ThemeSpec) -> Image.Image:
    """Apply category color ramp + unified #1c1221 outline on entities/props."""
    cat = frame_category(frame_name)
    prof = getattr(spec, cat)
    out = crop.copy()
    w, h = out.size
    px = out.load()
    orig = crop.load()

    allow_outline = cat in ("prop", "mob") and frame_name not in spec.no_outline_frames

    for y in range(h):
        for x in range(w):
            r, g, b, a = orig[x, y]
            if a == 0:
                continue
            rgb = (r, g, b)
            lum = rgb_luma(r, g, b)

            if allow_outline:
                is_known_outline = any(rgb_dist(rgb, oc) <= 14 for oc in spec.outline_rgbs)
                is_kept_interior = any(rgb_dist(rgb, ic) <= 10 for ic in spec.interior_dark_keep)
                on_edge = is_silhouette_boundary(orig, w, h, x, y)

                if (is_known_outline and (on_edge or not is_kept_interior)) or (
                    on_edge and lum <= spec.outline_luma_max and not is_kept_interior
                ):
                    px[x, y] = INK
                    continue
                if is_known_outline and is_kept_interior and spec.name in ("candy", "reef", "sky"):
                    px[x, y] = hue_shift_color((r, g, b, a), prof)
                    continue

            px[x, y] = hue_shift_color((r, g, b, a), prof)

    return out


def cel_shade_clusters(img: Image.Image, min_cluster: int = 14) -> Image.Image:
    """
    Add clean directional cel shading (top-left warm light, bottom-right cool plum shadow)
    only to contiguous flat-filled regions >= min_cluster pixels.
    """
    out = img.copy()
    w, h = out.size
    src = img.load()
    dst = out.load()
    visited = [[False] * w for _ in range(h)]

    for sy in range(h):
        for sx in range(w):
            if visited[sy][sx]:
                continue
            c = src[sx, sy]
            lum = rgb_luma(*c[:3]) if c[3] > 0 else 0.0
            if c[3] == 0 or c == INK or lum < 0.16 or lum > 0.84:
                visited[sy][sx] = True
                continue

            comp: list[tuple[int, int]] = []
            q = deque([(sx, sy)])
            visited[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx]:
                        nc = src[nx, ny]
                        if nc[3] > 0 and nc != INK and rgb_dist(c[:3], nc[:3]) <= 8:
                            visited[ny][nx] = True
                            q.append((nx, ny))

            if len(comp) < min_cluster:
                continue

            comp_set = set(comp)
            xs = [p[0] for p in comp]
            ys = [p[1] for p in comp]
            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)
            span = max(1, (max_x - min_x) + (max_y - min_y))

            for x, y in comp:
                diag = ((x - min_x) + (y - min_y)) / span
                up_out = (x, y - 1) not in comp_set
                left_out = (x - 1, y) not in comp_set
                down_out = (x, y + 1) not in comp_set
                right_out = (x + 1, y) not in comp_set

                if (up_out or left_out) and not (down_out and right_out) and diag < 0.45:
                    up_px = src[x, y - 1] if 0 <= y - 1 < h else (0, 0, 0, 0)
                    if up_px[3] == 0 or up_px == INK or rgb_luma(*up_px[:3]) <= lum:
                        dst[x, y] = shift_shade(src[x, y], 0.48)
                elif (down_out or right_out) and not (up_out and left_out) and diag > 0.55:
                    dn_px = src[x, y + 1] if 0 <= y + 1 < h else (0, 0, 0, 0)
                    if dn_px[3] == 0 or dn_px == INK or rgb_luma(*dn_px[:3]) >= lum:
                        dst[x, y] = shift_shade(src[x, y], -0.60)

    return out


def set_px(img: Image.Image, pts: list[tuple[int, int, tuple[int, int, int, int]]]) -> None:
    px = img.load()
    w, h = img.size
    for x, y, col in pts:
        if 0 <= x < w and 0 <= y < h:
            px[x, y] = col


def tint_px(img: Image.Image, coords: list[tuple[int, int]], step: float) -> None:
    """Shift existing opaque pixels at coords by cel step (>0 highlight, <0 shadow)."""
    px = img.load()
    w, h = img.size
    for x, y in coords:
        if 0 <= x < w and 0 <= y < h and px[x, y][3] > 0 and px[x, y] != INK:
            px[x, y] = shift_shade(px[x, y], step)


def add_wall_bevel(img: Image.Image, top_light: float = 0.55, bot_shade: float = -0.65) -> Image.Image:
    out = img.copy()
    w, h = out.size
    tint_px(out, [(x, 0) for x in range(w)] + [(0, y) for y in range(1, h - 1)], top_light)
    tint_px(out, [(x, h - 1) for x in range(w)] + [(w - 1, y) for y in range(1, h)], bot_shade)
    return out


def apply_surface_details(img: Image.Image, sheet: str, name: str) -> Image.Image:
    """Handcrafted surface details: stone cracks, bevels, wood grain, patina, specular glints."""
    out = img.copy()
    w, h = out.size
    px = out.load()

    if sheet == "keep":
        if name in ("floor_0", "floor_1", "floor_2"):
            tint_px(out, [(3, 2), (11, 10)] if name == "floor_0" else [(5, 3), (12, 12)], -0.45)
            tint_px(out, [(2, 2), (10, 10)], 0.30)
        elif name == "floor_7":
            set_px(out, [(8, 10, (218, 232, 240, 255))])
        elif name == "block":
            # Subtle corner bevels, 2 crisp stone cracks, warm rune gem glint
            tint_px(out, [(x, 1) for x in range(1, 14)] + [(1, y) for y in range(2, 13)], 0.50)
            tint_px(out, [(x, 14) for x in range(1, 15)] + [(14, y) for y in range(2, 15)], -0.75)
            tint_px(out, [(3, 3), (4, 4), (4, 5), (11, 11), (12, 12), (12, 13)], -1.10)
            set_px(out, [(7, 7, (255, 248, 214, 255))])
        elif name == "knight_top":
            tint_px(out, [(9, 4), (10, 5), (6, 13)], -0.90)
            tint_px(out, [(5, 6), (5, 7)], 0.45)
            set_px(out, [(6, 14, (92, 98, 88, 255))])
        elif name == "knight_bottom":
            tint_px(out, [(4, 12), (5, 13), (5, 14), (11, 13)], -0.85)
            tint_px(out, [(2, 12), (3, 12)], 0.45)
            set_px(out, [(12, 14, (92, 98, 88, 255)), (3, 14, (98, 102, 92, 255))])
        elif name in ("bookshelf_top", "bookshelf_bottom"):
            # Crisp oak wood grain ticks & book spine top highlights
            tint_px(out, [(3, 1), (9, 1), (5, 9), (11, 9)], 0.45)
            tint_px(out, [(2, 2), (7, 2), (12, 2), (4, 10), (10, 10)], -0.65)
            tint_px(out, [(3, 4), (6, 4), (9, 5), (12, 4)], 0.55)
        elif name == "rack":
            tint_px(out, [(4, 4), (11, 4), (4, 11), (11, 11)], -0.60)
            set_px(out, [(6, 1, (248, 248, 252, 255)), (12, 6, (242, 244, 250, 255))])
        elif name == "urns":
            set_px(out, [(3, 9, (255, 244, 222, 255)), (11, 8, (238, 245, 255, 255))])
        elif name == "candles":
            set_px(out, [(7, 2, (255, 250, 220, 255)), (4, 5, (255, 246, 205, 255)), (10, 6, (255, 246, 205, 255))])
        elif name.startswith("charger_"):
            tint_px(out, [(5, 11), (6, 11), (10, 12), (11, 12)], -0.55)
            tint_px(out, [(7, 11), (8, 11)], 0.65)
        elif name.startswith("elite_"):
            tint_px(out, [(6, 4), (12, 6)], 0.70)
        elif name.startswith("boss_"):
            tint_px(out, [(7, 2), (10, 2), (16, 3)], 0.75)

    elif sheet == "reef":
        if name in ("floor_0", "floor_1", "floor_2"):
            tint_px(out, [(4, 11), (11, 13)] if name != "floor_1" else [(6, 12), (13, 9)], -0.40)
            tint_px(out, [(4, 10), (11, 12)] if name != "floor_1" else [(6, 11)], 0.25)
        elif name.startswith("wall_"):
            out = add_wall_bevel(out, 0.45, -0.65)
        elif name == "block":
            tint_px(out, [(4, 6), (7, 5), (10, 6)], 0.55)
            set_px(out, [(7, 10, (255, 250, 234, 255))])
        elif name == "treasure":
            tint_px(out, [(4, 10), (5, 10), (10, 12), (11, 12)], -0.65)
            tint_px(out, [(4, 6), (5, 6), (6, 6)], 0.55)
            set_px(out, [(7, 8, (255, 248, 206, 255))])
        elif name.startswith("boss_"):
            # Anglerfish lure warm-white core & ruby eye specular
            for y in range(2, 8):
                for x in range(15, 23):
                    if px[x, y][3] > 0 and rgb_luma(*px[x, y][:3]) > 0.78:
                        px[x, y] = (255, 248, 214, 255)
                        break

    elif sheet == "haunted":
        if name in ("floor_0", "floor_1", "floor_2", "floor_5"):
            tint_px(out, [(3, 4), (12, 11)], -0.45)
        elif name.startswith("wall_"):
            out = add_wall_bevel(out, 0.40, -0.70)
            if name == "wall_top_1":
                set_px(out, [(6, 5, (235, 224, 210, 255))])
            elif name == "wall_top_2":
                set_px(out, [(8, 6, (255, 246, 206, 255))])
        elif name == "block":
            # Coffin dark walnut vertical wood grain + beveled lid + gold cross glint
            tint_px(out, [(3, 5), (3, 6), (4, 9), (11, 6), (11, 9), (6, 12), (9, 12)], -0.70)
            tint_px(out, [(4, 4), (5, 3), (6, 2)], 0.50)
            set_px(out, [(7, 4, (255, 244, 198, 255)), (6, 6, (255, 244, 198, 255))])
        elif name == "tombstone":
            # Worn/cracked stone patina & moss base
            tint_px(out, [(10, 3), (9, 4), (9, 5), (8, 6), (5, 11), (6, 12)], -0.95)
            tint_px(out, [(5, 3), (4, 4), (3, 6)], 0.55)
            set_px(out, [(4, 14, (74, 86, 68, 255)), (11, 14, (74, 86, 68, 255))])
        elif name in ("clock_top", "clock_bottom"):
            tint_px(out, [(3, 9), (3, 12), (12, 10), (5, 4), (11, 6)], -0.60)
            if name == "clock_top":
                set_px(out, [(6, 4, (255, 248, 230, 255))])
            else:
                set_px(out, [(7, 6, (255, 238, 175, 255))])
        elif name == "cauldron":
            set_px(out, [(4, 7, (165, 162, 188, 255)), (6, 5, (218, 255, 178, 255))])
        elif name == "pumpkin" or name.startswith("boss_"):
            # Sculpted vertical pumpkin ribs in warm plum-russet + subtle bottom shadow
            cx = w // 2
            for y in range(h):
                for x in (cx - 4, cx + 3):
                    if 0 <= x < w and px[x, y][3] > 0 and px[x, y] != INK:
                        r, g, b, _ = px[x, y]
                        if r > g + 35 and g > b + 20:
                            px[x, y] = lerp_rgb((r, g, b), (128, 46, 36), 0.42) + (255,)
                if y >= h - 5:
                    for x in range(cx, w - 1):
                        if px[x, y][3] > 0 and px[x, y] != INK:
                            r, g, b, _ = px[x, y]
                            if r > g + 35 and g > b + 20:
                                px[x, y] = lerp_rgb((r, g, b), (112, 42, 42), 0.35) + (255,)

    elif sheet == "neon":
        if name.startswith("wall_"):
            out = add_wall_bevel(out, 0.45, -0.65)
            if name == "wall_top_1":
                set_px(out, [(6, 5, (218, 250, 252, 255))])
        elif name == "block":
            tint_px(out, [(x, 2) for x in range(2, 13)] + [(2, y) for y in range(3, 13)], 0.55)
            tint_px(out, [(x, 13) for x in range(2, 14)] + [(13, y) for y in range(3, 14)], -0.65)
        elif name in ("vending_top", "neon_sign_top", "hologram"):
            set_px(out, [(3, 3, (230, 248, 255, 255)), (4, 4, (195, 235, 248, 255))])
        elif name.startswith("boss_"):
            set_px(out, [(6, 8, (132, 160, 198, 255)), (7, 7, (108, 136, 174, 255))])

    elif sheet == "candy":
        if name.startswith("wall_"):
            out = add_wall_bevel(out, 0.45, -0.60)
        elif name == "block":
            # Rich milk-chocolate top-left bevels + deep cocoa-plum grooves
            tint_px(out, [(2, 2), (3, 2), (2, 3), (9, 2), (10, 2), (9, 3), (2, 9), (3, 9), (9, 9), (10, 9)], 0.55)
            tint_px(out, [(7, y) for y in range(2, 14)] + [(x, 7) for x in range(2, 14)], -0.75)
        elif name in ("lollipop_top", "gumdrop", "gumdrop_mint", "cupcake", "donut"):
            set_px(out, [(5, 5, (255, 250, 242, 255))])
        elif name.startswith("chaser_"):
            set_px(out, [(5, 4, (255, 224, 234, 255))])

    elif sheet == "space":
        if name.startswith("wall_"):
            out = add_wall_bevel(out, 0.55, -0.70)
            if name == "wall_top_1":
                set_px(out, [(6, 6, (215, 242, 252, 255)), (7, 5, (238, 250, 255, 255))])
        elif name == "block":
            tint_px(out, [(x, 2) for x in range(2, 13)] + [(2, y) for y in range(3, 13)], 0.50)
            tint_px(out, [(x, 14) for x in range(2, 14)] + [(14, y) for y in range(3, 14)], -0.70)
            set_px(out, [(3, 3, (235, 232, 245, 255)), (12, 3, (235, 232, 245, 255))])
        elif name == "crystals":
            set_px(out, [
                (7, 3, (255, 248, 240, 255)), (7, 4, (245, 224, 248, 255)),
                (3, 8, (238, 252, 255, 255)), (12, 9, (238, 252, 255, 255)),
            ])
        elif name == "moon_rock":
            tint_px(out, [(5, 7), (6, 8), (10, 10)], -0.65)
            tint_px(out, [(4, 5), (5, 5), (9, 9)], 0.55)
        elif name == "rocket_top":
            set_px(out, [(7, 9, (235, 250, 255, 255))])
        elif name.startswith("shooter_"):
            tint_px(out, [(6, 5), (7, 4)], 0.65)

    elif sheet == "sky":
        if name.startswith("wall_"):
            out = add_wall_bevel(out, 0.35, -0.55)
            set_px(out, [(4, 4, (248, 250, 255, 255)), (5, 5, (242, 246, 255, 255))])
        elif name == "block":
            # Soft marble pillar bevels, gentle vertical flutes, delicate marble vein
            tint_px(out, [(x, 1) for x in range(2, 14)] + [(2, y) for y in range(2, 13)], 0.25)
            tint_px(out, [(x, 14) for x in range(1, 15)] + [(13, y) for y in range(2, 14)], -0.45)
            tint_px(out, [(5, y) for y in range(4, 12)] + [(10, y) for y in range(4, 12)], -0.18)
            tint_px(out, [(7, 6), (8, 7), (8, 8)], -0.38)
        elif name in ("harp", "sun"):
            set_px(out, [(6, 5, (255, 250, 222, 255))])
        elif name == "balloon_bottom":
            tint_px(out, [(7, 11), (8, 12), (7, 13)], -0.60)

    return out


def restyle_sheet(sheet_name: str, src_img: Image.Image, meta: dict) -> Image.Image:
    spec = THEME_SPECS[sheet_name]
    out = Image.new("RGBA", src_img.size, (0, 0, 0, 0))
    frames = meta["frames"]

    for fname, fdata in frames.items():
        r = fdata["frame"]
        x, y, w, h = r["x"], r["y"], r["w"], r["h"]
        crop = src_img.crop((x, y, x + w, y + h))
        cat = frame_category(fname)

        # 1. Category-aware hue-shifted palette + unified #1c1221 outline
        styled = restyle_frame_colors(crop, fname, spec)

        # 2. Directional cel shading only on broad flat-filled bodies
        if (cat == "mob" and fname.startswith(spec.cel_mob_prefixes)) or (
            cat == "prop" and fname in spec.cel_prop_names
        ):
            styled = cel_shade_clusters(styled, min_cluster=14)

        # 3. Handcrafted surface details & specular glints
        styled = apply_surface_details(styled, sheet_name, fname)

        # Never bleed pixels onto transparent pixels
        orig_px = crop.load()
        st_px = styled.load()
        for py in range(h):
            for px_i in range(w):
                if orig_px[px_i, py][3] == 0:
                    st_px[px_i, py] = (0, 0, 0, 0)

        out.paste(styled, (x, y))

    return out


def verify_invariants(sheet_name: str, orig_img: Image.Image, new_img: Image.Image, meta: dict) -> None:
    assert new_img.size == orig_img.size, f"{sheet_name}: size changed {orig_img.size} -> {new_img.size}"

    frames = meta["frames"]
    if sheet_name in ("reef", "neon", "haunted"):
        px = new_img.load()
        for fname, fdata in frames.items():
            if not fname.startswith(MOB_PREFIXES):
                continue
            r = fdata["frame"]
            x0, y0, w, h = r["x"], r["y"], r["w"], r["h"]
            touches = 0
            for ix in range(w):
                if px[x0 + ix, y0][3] > 0:
                    touches += 1
                if px[x0 + ix, y0 + h - 1][3] > 0:
                    touches += 1
            for iy in range(1, h - 1):
                if px[x0, y0 + iy][3] > 0:
                    touches += 1
                if px[x0 + w - 1, y0 + iy][3] > 0:
                    touches += 1
            assert touches == 0, f"{sheet_name}:{fname} has {touches} opaque pixels on 1px outer border!"

    if sheet_name == "reef":
        for prefix in ("charger_", "boss_"):
            for fname, fdata in frames.items():
                if not fname.startswith(prefix):
                    continue
                r = fdata["frame"]
                x0, y0, w, h = r["x"], r["y"], r["w"], r["h"]
                orig_crop = orig_img.crop((x0, y0, x0 + w, y0 + h))
                new_crop = new_img.crop((x0, y0, x0 + w, y0 + h))
                opx = orig_crop.load()
                npx = new_crop.load()
                for iy in range(h):
                    for ix in range(w):
                        assert (opx[ix, iy][3] > 0) == (npx[ix, iy][3] > 0), (
                            f"reef:{fname} silhouette altered at ({ix},{iy})"
                        )


def build_comparison_preview(
    originals: dict[str, Image.Image],
    restyled: dict[str, Image.Image],
    metas: dict[str, dict],
    out_path: Path,
    scale: int = 3,
) -> None:
    """Render a 3x zoomed before/after comparison sheet covering all 7 themes (floors, walls, props, mobs)."""
    sample_frames: dict[str, list[str]] = {
        "keep": [
            "floor_0", "floor_3", "rug_l", "block", "knight_top", "knight_bottom",
            "bookshelf_top", "bookshelf_bottom", "rack", "urns", "candles",
            "chaser_idle_0", "shooter_idle_0", "charger_idle_0", "elite_idle_0", "boss_idle_0",
        ],
        "reef": [
            "floor_0", "floor_5", "wall_top_0", "wall_side_0", "block", "treasure",
            "coral_fan", "anemone", "kelp_top", "starfish",
            "chaser_idle_0", "shooter_idle_0", "charger_idle_0", "elite_idle_0", "boss_idle_0",
        ],
        "haunted": [
            "floor_0", "floor_5", "wall_top_1", "wall_side_0", "block", "tombstone",
            "pumpkin", "cauldron", "clock_top", "clock_bottom",
            "chaser_idle_0", "shooter_idle_0", "charger_idle_0", "elite_idle_0", "boss_idle_0",
        ],
        "neon": [
            "floor_0", "floor_1", "wall_top_0", "wall_top_1", "block", "vending_top",
            "neon_sign_top", "cone", "hologram",
            "chaser_idle_0", "shooter_idle_0", "charger_idle_0", "elite_idle_0", "boss_idle_0",
        ],
        "candy": [
            "floor_0", "floor_1", "floor_2", "wall_top_0", "wall_side_0", "block",
            "lollipop_top", "cupcake", "donut", "gumdrop",
            "chaser_idle_0", "shooter_idle_0", "charger_idle_0", "elite_idle_0", "boss_idle_0",
        ],
        "space": [
            "floor_1", "wall_top_0", "wall_top_1", "block", "crystals", "planet",
            "rocket_top", "moon_rock", "dish",
            "chaser_idle_0", "shooter_idle_0", "charger_idle_0", "elite_idle_0", "boss_idle_0",
        ],
        "sky": [
            "floor_0", "floor_5", "wall_top_0", "wall_side_0", "block", "rainbow_top",
            "balloon_top", "harp", "sun", "cloud",
            "chaser_idle_0", "shooter_idle_0", "charger_idle_0", "elite_idle_0", "boss_idle_0",
        ],
    }

    pad = 4 * scale
    label_w = 88
    cell_max_h = 26 * scale
    cols = max(len(v) for v in sample_frames.values())
    cell_step = 28 * scale
    width = label_w + cols * cell_step + pad * 2
    row_h = cell_max_h * 2 + 18
    height = len(THEMES) * row_h + 44

    canvas = Image.new("RGBA", (width, height), (24, 20, 30, 255))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 10), "BEFORE (top) vs AFTER (bottom) — 3x nearest", fill=(235, 228, 240, 255))

    for ti, tname in enumerate(THEMES):
        y_base = 34 + ti * row_h
        draw.rectangle([0, y_base - 4, width, y_base + row_h - 8], fill=(32, 27, 40, 255))
        draw.text((10, y_base + 14), tname.upper(), fill=(240, 215, 165, 255))
        draw.text((10, y_base + 30), "before", fill=(160, 154, 172, 255))
        draw.text((10, y_base + cell_max_h + 10), "after", fill=(156, 225, 184, 255))

        meta = metas[tname]["frames"]
        for ci, fname in enumerate(sample_frames[tname]):
            r = meta[fname]["frame"]
            rx, ry, rw, rh = r["x"], r["y"], r["w"], r["h"]
            x_dst = label_w + ci * cell_step

            for row_idx, src_sheet in enumerate((originals[tname], restyled[tname])):
                y_dst = y_base + row_idx * (cell_max_h + 6)
                draw.rectangle(
                    [x_dst - 2, y_dst - 2, x_dst + rw * scale + 1, y_dst + rh * scale + 1],
                    fill=(42, 36, 52, 255),
                    outline=(64, 56, 78, 255),
                )
                crop = src_sheet.crop((rx, ry, rx + rw, ry + rh)).resize(
                    (rw * scale, rh * scale), Image.NEAREST
                )
                canvas.alpha_composite(crop, (x_dst, y_dst))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def load_source_image(sheet_name: str, orig_dir: Path | None) -> tuple[Image.Image, bool]:
    if orig_dir is not None:
        return Image.open(orig_dir / f"{sheet_name}_sheet.png").convert("RGBA"), False

    disk_path = THEMES_DIR / f"{sheet_name}_sheet.png"
    disk_img = Image.open(disk_path)
    already_marked = bool(disk_img.info.get(RESTYLE_MARKER_KEY))

    if already_marked:
        for rev in ("HEAD", "60952e8"):
            try:
                res = subprocess.run(
                    ["git", "-C", str(ROOT), "show", f"{rev}:public/assets/themes/{sheet_name}_sheet.png"],
                    check=True,
                    capture_output=True,
                )
                rev_img = Image.open(io.BytesIO(res.stdout))
                if not rev_img.info.get(RESTYLE_MARKER_KEY):
                    return rev_img.convert("RGBA"), False
            except Exception:
                pass
        return disk_img.convert("RGBA"), True

    return disk_img.convert("RGBA"), False


def main() -> None:
    parser = argparse.ArgumentParser(description="Restyle all 7 Dungeonle theme sheets.")
    parser.add_argument("--orig-dir", type=Path, default=None, help="Directory with pre-restyle PNGs.")
    parser.add_argument("--preview", type=Path, default=DEFAULT_PREVIEW, help="Output 3x comparison PNG.")
    parser.add_argument("--force", action="store_true", help="Apply even if marker is present.")
    args = parser.parse_args()

    originals: dict[str, Image.Image] = {}
    restyled: dict[str, Image.Image] = {}
    metas: dict[str, dict] = {}

    for tname in THEMES:
        meta = json.loads((THEMES_DIR / f"{tname}_sheet.json").read_text())
        metas[tname] = meta
        src_img, already_marked = load_source_image(tname, args.orig_dir)
        originals[tname] = src_img

        if already_marked and not args.force:
            print(f"[{tname}] already restyled; verifying invariants only.")
            out_img = src_img
        else:
            out_img = restyle_sheet(tname, src_img, meta)
            pnginfo = PngImagePlugin.PngInfo()
            pnginfo.add_text(RESTYLE_MARKER_KEY, RESTYLE_MARKER_VAL)
            out_img.save(THEMES_DIR / f"{tname}_sheet.png", pnginfo=pnginfo)
            print(f"[{tname}] restyled -> {THEMES_DIR / f'{tname}_sheet.png'} ({out_img.size})")

        verify_invariants(tname, src_img, out_img, meta)
        restyled[tname] = out_img

    build_comparison_preview(originals, restyled, metas, args.preview, scale=3)
    print(f"Preview written: {args.preview}")
    print("All hard invariants verified!")


if __name__ == "__main__":
    main()
