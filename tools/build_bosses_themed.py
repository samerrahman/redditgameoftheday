#!/usr/bin/env python3
"""
Builds biome-themed 32x32 boss variants across Dungeonle's 6 themed worlds:
  candy, neon, space, reef, haunted, sky.

Applies crisp semantic material-ramp swaps aligned 1:1 with the palettes used
in monsters_themed_atlas.png across the 13 non-mimic bosses (936 frames total):
  - public/assets/dungeon/bosses_themed_atlas.png
  - public/assets/dungeon/bosses_themed_atlas.json

Also writes a 3x visual side-by-side comparison sheet (Keep + all 6 worlds)
to the scratch/artifact folder so every boss can be inspected together.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from bosses_part_a import build_bosses_a  # noqa: E402
from bosses_part_b import build_bosses_b  # noqa: E402
from restyle_monsters import WORLD_INKS, WORLD_RAMPS  # noqa: E402

ROOT = TOOLS_DIR.parent
DUNGEON_DIR = ROOT / "public" / "assets" / "dungeon"
OUT_PNG = DUNGEON_DIR / "bosses_themed_atlas.png"
OUT_JSON = DUNGEON_DIR / "bosses_themed_atlas.json"

ARTIFACT_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/bosses_themed_preview.png"
)

THEMED_WORLDS = ("candy", "neon", "space", "reef", "haunted", "sky")
THEMED_BOSS_SKINS = (
    "slime",
    "mage",
    "myconid",
    "archer",
    "imp",
    "warden",
    "brute",
    "golem",
    "shade",
    "yeti",
    "sapper",
    "tank",
    "bull",
)

BASE_INK = "#1c1221"

# Map every exact hex color in each base boss palette -> (material_role, tier_float 0..3)
# Roles: "primary" | "secondary" | "accent" | "eye"
SKIN_ROLE_MAP: dict[str, dict[str, tuple[str, float]]] = {
    "slime": {
        "#1e473c": ("primary", 0.0),
        "#2b654a": ("primary", 0.45),
        "#3a8557": ("primary", 1.0),
        "#6db86c": ("primary", 2.0),
        "#cfe8b5": ("primary", 3.0),
        "#225c4e": ("secondary", 0.3),
        "#8fd6a0": ("accent", 2.0),
        "#f5eb9d": ("accent", 3.0),
        "#f0e6d2": ("eye", 3.0),
        "#b8ceb5": ("eye", 2.0),
    },
    "mage": {
        "#2b1844": ("primary", 0.0),
        "#552e80": ("primary", 1.0),
        "#8f5cd4": ("primary", 2.0),
        "#c79cff": ("primary", 3.0),
        "#5c382e": ("secondary", 0.0),
        "#945c44": ("secondary", 1.5),
        "#d99d2b": ("accent", 1.2),
        "#ffe07a": ("accent", 2.8),
        "#3098c9": ("eye", 1.0),
        "#6ce8ff": ("eye", 2.2),
        "#ffffff": ("eye", 3.0),
    },
    "myconid": {
        "#5e1b28": ("primary", 0.0),
        "#a8303b": ("primary", 1.0),
        "#e35d49": ("primary", 2.0),
        "#f29a79": ("primary", 3.0),
        "#4f3529": ("secondary", 0.0),
        "#855b42": ("secondary", 1.2),
        "#8c7d70": ("secondary", 1.8),
        "#d4c9b8": ("secondary", 2.5),
        "#e8dec8": ("secondary", 3.0),
        "#2a5438": ("accent", 0.0),
        "#529954": ("accent", 1.2),
        "#a3e635": ("accent", 2.4),
        "#e6ff99": ("eye", 3.0),
    },
    "archer": {
        "#1b332a": ("primary", 0.0),
        "#2f6148": ("primary", 1.0),
        "#4e9162": ("primary", 2.2),
        "#543127": ("secondary", 0.0),
        "#8f563e": ("secondary", 1.2),
        "#e0a97b": ("secondary", 2.5),
        "#a36c1c": ("accent", 0.5),
        "#e6b845": ("accent", 1.8),
        "#fff0a8": ("accent", 3.0),
        "#b52d3c": ("accent", 0.9),
        "#eb5459": ("accent", 2.2),
        "#dcd6c8": ("eye", 2.5),
        "#8ff5ff": ("eye", 3.0),
    },
    "imp": {
        "#4a1420": ("primary", 0.0),
        "#912432": ("primary", 1.0),
        "#d9483b": ("primary", 2.2),
        "#261829": ("secondary", 0.0),
        "#422b47": ("secondary", 0.7),
        "#684770": ("secondary", 1.5),
        "#8a92a8": ("secondary", 2.2),
        "#d4dce8": ("secondary", 3.0),
        "#e05a1b": ("accent", 0.8),
        "#ff9e2c": ("accent", 2.0),
        "#ffe866": ("accent", 3.0),
        "#ffffff": ("eye", 3.0),
    },
    "warden": {
        "#222638": ("primary", 0.0),
        "#404966": ("primary", 1.0),
        "#7280a6": ("primary", 2.0),
        "#b8c4e0": ("primary", 3.0),
        "#523224": ("secondary", 0.0),
        "#701c28": ("secondary", 0.5),
        "#b3303d": ("secondary", 1.5),
        "#e85654": ("secondary", 2.5),
        "#94631c": ("accent", 0.4),
        "#f0c444": ("accent", 2.0),
        "#fff4b8": ("accent", 3.0),
        "#ff9e2c": ("eye", 1.8),
        "#ffe87a": ("eye", 3.0),
    },
    "brute": {
        "#4d1c24": ("primary", 0.0),
        "#8f2e32": ("primary", 1.2),
        "#c94c42": ("primary", 2.4),
        "#262b3d": ("secondary", 0.0),
        "#505a78": ("secondary", 1.0),
        "#8d9ab8": ("secondary", 2.0),
        "#c7d4ed": ("secondary", 3.0),
        "#ba6614": ("accent", 0.8),
        "#f5b82e": ("accent", 2.4),
        "#8c7763": ("eye", 0.8),
        "#d9c8b4": ("eye", 2.0),
        "#f7ecdc": ("eye", 3.0),
    },
    "golem": {
        "#1f1c2e": ("primary", 0.0),
        "#383452": ("primary", 1.0),
        "#5a567d": ("primary", 2.0),
        "#9996b8": ("primary", 3.0),
        "#234d2d": ("secondary", 0.0),
        "#3b7a47": ("secondary", 1.2),
        "#68ad64": ("secondary", 2.4),
        "#c45114": ("accent", 0.0),
        "#e67e22": ("accent", 1.0),
        "#ffd15c": ("accent", 2.2),
        "#fff5b8": ("eye", 3.0),
    },
    "shade": {
        "#1a142e": ("primary", 0.0),
        "#352659": ("primary", 0.7),
        "#624699": ("primary", 1.4),
        "#9c7ee0": ("primary", 2.2),
        "#cbb5ff": ("primary", 3.0),
        "#29263d": ("secondary", 0.2),
        "#585278": ("secondary", 1.6),
        "#1f7ea8": ("accent", 0.6),
        "#4ce0ff": ("accent", 2.0),
        "#d6fbff": ("accent", 3.0),
        "#7a7068": ("eye", 0.5),
        "#bfb6a8": ("eye", 1.8),
        "#f5eee4": ("eye", 3.0),
    },
    "yeti": {
        "#2d4a70": ("primary", 0.0),
        "#5d8ab8": ("primary", 1.0),
        "#a3c9e8": ("primary", 2.0),
        "#eef7ff": ("primary", 3.0),
        "#232b40": ("secondary", 0.0),
        "#3e4c6b": ("secondary", 1.3),
        "#1f6ea8": ("accent", 0.2),
        "#40bfff": ("accent", 1.4),
        "#a8e8ff": ("accent", 2.4),
        "#ffffff": ("accent", 3.0),
        "#cad9e8": ("eye", 2.5),
    },
    "sapper": {
        "#264d36": ("primary", 0.0),
        "#45804f": ("primary", 1.2),
        "#72b568": ("primary", 2.4),
        "#242836": ("secondary", 0.0),
        "#495169": ("secondary", 1.2),
        "#828eab": ("secondary", 2.4),
        "#5c3324": ("secondary", 0.5),
        "#995a3d": ("secondary", 1.7),
        "#8a5518": ("accent", 0.4),
        "#d99d2b": ("accent", 1.6),
        "#ffe066": ("accent", 2.8),
        "#ff5e2b": ("accent", 2.2),
        "#7ee8fa": ("eye", 2.6),
    },
    "tank": {
        "#1e1d29": ("primary", 0.0),
        "#3a384d": ("primary", 1.0),
        "#62607d": ("primary", 2.0),
        "#9896b5": ("primary", 3.0),
        "#6b4714": ("secondary", 0.0),
        "#9c6e24": ("secondary", 1.0),
        "#e8b838": ("secondary", 2.2),
        "#fff099": ("secondary", 3.0),
        "#9aa3b5": ("accent", 1.8),
        "#e6edf5": ("accent", 3.0),
        "#b83b14": ("eye", 1.0),
        "#ff8822": ("eye", 2.6),
    },
    "bull": {
        "#3d211b": ("primary", 0.0),
        "#6e3c2c": ("primary", 1.0),
        "#a66346": ("primary", 2.0),
        "#cf8a69": ("primary", 3.0),
        "#232838": ("secondary", 0.0),
        "#363d54": ("secondary", 0.9),
        "#6d7799": ("secondary", 2.0),
        "#aeb8d6": ("secondary", 3.0),
        "#bfa888": ("accent", 1.2),
        "#fff2d6": ("accent", 2.8),
        "#f5c842": ("accent", 2.2),
        "#ff2e2e": ("eye", 2.0),
        "#e8eef5": ("eye", 3.0),
    },
}

# Exact world ramp assignments matching monsters_themed_atlas.png
SKIN_WORLD_RAMPS: dict[str, dict[str, dict[str, str]]] = {
    "slime": {
        "candy":   {"primary": "berry",  "secondary": "berry",   "accent": "cream",  "eye": "cream"},
        "neon":    {"primary": "indigo", "secondary": "slate",   "accent": "cyan",   "eye": "cyan"},
        "space":   {"primary": "bio",    "secondary": "cosmic",  "accent": "solar",  "eye": "solar"},
        "reef":    {"primary": "teal",   "secondary": "azure",   "accent": "gold",   "eye": "pearl"},
        "haunted": {"primary": "silver", "secondary": "slate",   "accent": "ecto",   "eye": "ecto"},
        "sky":     {"primary": "marble", "secondary": "azure",   "accent": "gold",   "eye": "gold"},
    },
    "mage": {
        "candy":   {"primary": "mint",   "secondary": "caramel", "accent": "butter", "eye": "cream"},
        "neon":    {"primary": "slate",  "secondary": "indigo",  "accent": "orchid", "eye": "cyan"},
        "space":   {"primary": "cosmic", "secondary": "hull",    "accent": "solar",  "eye": "visor"},
        "reef":    {"primary": "coral",  "secondary": "teal",    "accent": "gold",   "eye": "pearl"},
        "haunted": {"primary": "slate",  "secondary": "wine",    "accent": "ecto",   "eye": "bone"},
        "sky":     {"primary": "azure",  "secondary": "marble",  "accent": "gold",   "eye": "gold"},
    },
    "myconid": {
        "candy":   {"primary": "mint",   "secondary": "plum",    "accent": "berry",  "eye": "cream"},
        "neon":    {"primary": "cyan",   "secondary": "slate",   "accent": "orchid", "eye": "cyan"},
        "space":   {"primary": "bio",    "secondary": "hull",    "accent": "cosmic", "eye": "solar"},
        "reef":    {"primary": "azure",  "secondary": "kelp",    "accent": "coral",  "eye": "pearl"},
        "haunted": {"primary": "slate",  "secondary": "ecto",    "accent": "wine",   "eye": "bone"},
        "sky":     {"primary": "marble", "secondary": "azure",   "accent": "gold",   "eye": "coral"},
    },
    "archer": {
        "candy":   {"primary": "plum",   "secondary": "caramel", "accent": "berry",  "eye": "cream"},
        "neon":    {"primary": "slate",  "secondary": "indigo",  "accent": "cyan",   "eye": "orchid"},
        "space":   {"primary": "bio",    "secondary": "hull",    "accent": "visor",  "eye": "solar"},
        "reef":    {"primary": "coral",  "secondary": "azure",   "accent": "gold",   "eye": "pearl"},
        "haunted": {"primary": "silver", "secondary": "slate",   "accent": "ecto",   "eye": "bone"},
        "sky":     {"primary": "marble", "secondary": "coral",   "accent": "gold",   "eye": "azure"},
    },
    "imp": {
        "candy":   {"primary": "caramel", "secondary": "berry",  "accent": "butter", "eye": "cream"},
        "neon":    {"primary": "orchid",  "secondary": "slate",  "accent": "cyan",   "eye": "cyan"},
        "space":   {"primary": "cosmic",  "secondary": "hull",   "accent": "solar",  "eye": "visor"},
        "reef":    {"primary": "azure",   "secondary": "coral",  "accent": "gold",   "eye": "pearl"},
        "haunted": {"primary": "silver",  "secondary": "wine",   "accent": "ecto",   "eye": "bone"},
        "sky":     {"primary": "azure",   "secondary": "coral",  "accent": "gold",   "eye": "marble"},
    },
    "warden": {
        "candy":   {"primary": "caramel", "secondary": "plum",   "accent": "butter", "eye": "berry"},
        "neon":    {"primary": "slate",   "secondary": "indigo", "accent": "orchid", "eye": "cyan"},
        "space":   {"primary": "cosmic",  "secondary": "hull",   "accent": "rose",   "eye": "visor"},
        "reef":    {"primary": "teal",    "secondary": "azure",  "accent": "gold",   "eye": "coral"},
        "haunted": {"primary": "silver",  "secondary": "slate",  "accent": "bone",   "eye": "ecto"},
        "sky":     {"primary": "azure",   "secondary": "marble", "accent": "gold",   "eye": "coral"},
    },
    "brute": {
        "candy":   {"primary": "plum",   "secondary": "caramel", "accent": "berry",  "eye": "butter"},
        "neon":    {"primary": "slate",  "secondary": "indigo",  "accent": "cyan",   "eye": "orchid"},
        "space":   {"primary": "bio",    "secondary": "hull",    "accent": "cosmic", "eye": "solar"},
        "reef":    {"primary": "azure",  "secondary": "teal",    "accent": "gold",   "eye": "coral"},
        "haunted": {"primary": "slate",  "secondary": "silver",  "accent": "wine",   "eye": "ecto"},
        "sky":     {"primary": "marble", "secondary": "azure",   "accent": "gold",   "eye": "coral"},
    },
    "golem": {
        "candy":   {"primary": "caramel", "secondary": "plum",   "accent": "berry", "eye": "butter"},
        "neon":    {"primary": "slate",   "secondary": "indigo", "accent": "cyan",  "eye": "orchid"},
        "space":   {"primary": "hull",    "secondary": "cosmic", "accent": "solar", "eye": "bio"},
        "reef":    {"primary": "azure",   "secondary": "teal",   "accent": "coral", "eye": "kelp"},
        "haunted": {"primary": "slate",   "secondary": "pewter", "accent": "ecto",  "eye": "bone"},
        "sky":     {"primary": "marble",  "secondary": "azure",  "accent": "gold",  "eye": "coral"},
    },
    "shade": {
        "candy":   {"primary": "plum",   "secondary": "berry",  "accent": "skyice", "eye": "cream"},
        "neon":    {"primary": "indigo", "secondary": "slate",  "accent": "cyan",   "eye": "orchid"},
        "space":   {"primary": "bio",    "secondary": "cosmic", "accent": "visor",  "eye": "solar"},
        "reef":    {"primary": "coral",  "secondary": "azure",  "accent": "teal",   "eye": "pearl"},
        "haunted": {"primary": "slate",  "secondary": "wine",   "accent": "ecto",   "eye": "bone"},
        "sky":     {"primary": "marble", "secondary": "azure",  "accent": "gold",   "eye": "coral"},
    },
    "yeti": {
        "candy":   {"primary": "mint",   "secondary": "skyice", "accent": "berry", "eye": "cream"},
        "neon":    {"primary": "slate",  "secondary": "indigo", "accent": "orchid","eye": "cyan"},
        "space":   {"primary": "cosmic", "secondary": "hull",   "accent": "visor", "eye": "solar"},
        "reef":    {"primary": "azure",  "secondary": "pearl",  "accent": "teal",  "eye": "coral"},
        "haunted": {"primary": "silver", "secondary": "pewter", "accent": "ecto",  "eye": "bone"},
        "sky":     {"primary": "marble", "secondary": "azure",  "accent": "gold",  "eye": "coral"},
    },
    "sapper": {
        "candy":   {"primary": "plum",   "secondary": "mint",  "accent": "butter", "eye": "berry"},
        "neon":    {"primary": "slate",  "secondary": "cyan",  "accent": "orchid", "eye": "cyan"},
        "space":   {"primary": "bio",    "secondary": "hull",  "accent": "solar",  "eye": "visor"},
        "reef":    {"primary": "teal",   "secondary": "kelp",  "accent": "coral",  "eye": "gold"},
        "haunted": {"primary": "silver", "secondary": "ecto",  "accent": "bone",   "eye": "wine"},
        "sky":     {"primary": "marble", "secondary": "azure", "accent": "gold",   "eye": "coral"},
    },
    "tank": {
        "candy":   {"primary": "caramel", "secondary": "plum",   "accent": "butter", "eye": "berry"},
        "neon":    {"primary": "slate",   "secondary": "orchid", "accent": "cyan",   "eye": "cyan"},
        "space":   {"primary": "cosmic",  "secondary": "hull",   "accent": "rose",   "eye": "solar"},
        "reef":    {"primary": "coral",   "secondary": "azure",  "accent": "gold",   "eye": "pearl"},
        "haunted": {"primary": "slate",   "secondary": "bone",   "accent": "ecto",   "eye": "ecto"},
        "sky":     {"primary": "azure",   "secondary": "marble", "accent": "gold",   "eye": "coral"},
    },
    "bull": {
        "candy":   {"primary": "berry",  "secondary": "plum",   "accent": "cream",  "eye": "butter"},
        "neon":    {"primary": "slate",  "secondary": "indigo", "accent": "cyan",   "eye": "orchid"},
        "space":   {"primary": "bio",    "secondary": "hull",   "accent": "cosmic", "eye": "solar"},
        "reef":    {"primary": "azure",  "secondary": "teal",   "accent": "gold",   "eye": "coral"},
        "haunted": {"primary": "silver", "secondary": "slate",  "accent": "bone",   "eye": "ecto"},
        "sky":     {"primary": "marble", "secondary": "azure",  "accent": "gold",   "eye": "coral"},
    },
}


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _sample_ramp(ramp: tuple[str, str, str, str], tier: float) -> tuple[int, int, int, int]:
    t = max(0.0, min(3.0, tier))
    lo = int(t)
    hi = min(3, lo + 1)
    frac = t - lo
    c0 = _hex_to_rgb(ramp[lo])
    c1 = _hex_to_rgb(ramp[hi])
    return (
        round(c0[0] + (c1[0] - c0[0]) * frac),
        round(c0[1] + (c1[1] - c0[1]) * frac),
        round(c0[2] + (c1[2] - c0[2]) * frac),
        255,
    )


def build_palette_lut(skin: str, world: str) -> dict[tuple[int, int, int], tuple[int, int, int, int]]:
    lut: dict[tuple[int, int, int], tuple[int, int, int, int]] = {
        _hex_to_rgb(BASE_INK): (*_hex_to_rgb(WORLD_INKS[world]), 255),
    }
    world_ramps = WORLD_RAMPS[world]
    role_ramps = SKIN_WORLD_RAMPS[skin][world]
    for src_hex, (role, tier) in SKIN_ROLE_MAP[skin].items():
        ramp_name = role_ramps[role]
        lut[_hex_to_rgb(src_hex)] = _sample_ramp(world_ramps[ramp_name], tier)
    return lut


def recolor_image(img: Image.Image, skin: str, world: str, lut: dict[tuple[int, int, int], tuple[int, int, int, int]]) -> Image.Image:
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    src_px = img.load()
    dst_px = out.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = src_px[x, y]
            if a == 0:
                continue
            mapped = lut.get((r, g, b))
            if mapped is None:
                raise KeyError(f"Unmapped color #{r:02x}{g:02x}{b:02x} in {skin} ({world})")
            dst_px[x, y] = mapped
    return out


def pack_themed_atlas(frames: dict[str, Image.Image]) -> tuple[Image.Image, dict]:
    pad = 2
    cols = 24  # 2 bosses per row (24 * 32)
    items = list(frames.items())
    rows = (len(items) + cols - 1) // cols
    cell = 32
    atlas_w = pad + cols * (cell + pad)
    atlas_h = pad + rows * (cell + pad)
    atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
    meta_frames: dict[str, dict] = {}

    for idx, (name, img) in enumerate(items):
        if img.size != (32, 32) or img.mode != "RGBA":
            raise ValueError(f"Invalid frame {name}: {img.size} {img.mode}")
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell + pad)
        y = pad + r * (cell + pad)
        atlas.paste(img, (x, y))
        meta_frames[name] = {
            "frame": {"x": x, "y": y, "w": cell, "h": cell},
            "rotated": False,
            "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": cell, "h": cell},
            "sourceSize": {"w": cell, "h": cell},
        }

    meta = {
        "frames": meta_frames,
        "meta": {
            "app": "dungeonle-themed-boss-packer",
            "version": "1.0",
            "image": OUT_PNG.name,
            "format": "RGBA8888",
            "size": {"w": atlas_w, "h": atlas_h},
            "scale": "1",
        },
    }
    return atlas, meta


def write_comparison_preview(
    base_frames: dict[str, Image.Image],
    themed_frames: dict[str, Image.Image],
) -> None:
    if not ARTIFACT_PREVIEW.parent.exists():
        return
    scale = 3
    cell = 32 * scale
    pad = 6
    label_w = 96
    cols = ["keep", *THEMED_WORLDS]
    col_bg: dict[str, tuple[int, int, int, int]] = {
        "keep": (34, 28, 42, 255),
        "candy": (72, 38, 66, 255),
        "neon": (14, 16, 34, 255),
        "space": (22, 16, 44, 255),
        "reef": (16, 34, 52, 255),
        "haunted": (24, 16, 34, 255),
        "sky": (34, 48, 84, 255),
    }
    header_h = 28
    w = label_w + len(cols) * (cell + pad) + pad
    h = header_h + len(THEMED_BOSS_SKINS) * (cell + pad) + pad
    sheet = Image.new("RGBA", (w, h), (18, 14, 24, 255))
    draw = ImageDraw.Draw(sheet)

    for ci, world in enumerate(cols):
        cx = label_w + pad + ci * (cell + pad)
        draw.text((cx + 8, 8), world.upper(), fill=(245, 224, 150, 255))

    for ri, skin in enumerate(THEMED_BOSS_SKINS):
        ry = header_h + pad + ri * (cell + pad)
        draw.text((10, ry + cell // 2 - 6), skin, fill=(235, 228, 215, 255))
        for ci, world in enumerate(cols):
            cx = label_w + pad + ci * (cell + pad)
            draw.rectangle([cx, ry, cx + cell - 1, ry + cell - 1], fill=col_bg[world])
            frame_img = (
                base_frames[f"boss_{skin}_idle_0"]
                if world == "keep"
                else themed_frames[f"tboss_{world}_{skin}_idle_0"]
            )
            scaled = frame_img.resize((cell, cell), Image.Resampling.NEAREST)
            sheet.paste(scaled, (cx, ry), scaled)

    sheet.save(ARTIFACT_PREVIEW)
    print(f"Saved preview ({sheet.size}) -> {ARTIFACT_PREVIEW}")


def main() -> None:
    base_frames = {**build_bosses_a(), **build_bosses_b()}
    themed_frames: dict[str, Image.Image] = {}

    for world in THEMED_WORLDS:
        for skin in THEMED_BOSS_SKINS:
            lut = build_palette_lut(skin, world)
            for anim in ("idle", "run", "attack"):
                for f in range(4):
                    src = base_frames[f"boss_{skin}_{anim}_{f}"]
                    themed_frames[f"tboss_{world}_{skin}_{anim}_{f}"] = recolor_image(
                        src, skin, world, lut
                    )

    expected = len(THEMED_WORLDS) * len(THEMED_BOSS_SKINS) * 12
    if len(themed_frames) != expected:
        raise RuntimeError(f"Expected {expected} frames, got {len(themed_frames)}")

    atlas, meta = pack_themed_atlas(themed_frames)
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT_PNG)
    OUT_JSON.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    write_comparison_preview(base_frames, themed_frames)
    print(f"Packed {len(themed_frames)} native 32x32 themed boss frames -> {OUT_PNG.name} {atlas.size}")


if __name__ == "__main__":
    main()
