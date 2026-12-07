#!/usr/bin/env python3
"""
Packs Dungeonle's 14 native 32x32 Big-Boss sprite sets (168 total frames) into:
  - public/assets/dungeon/bosses_atlas.png
  - public/assets/dungeon/bosses_atlas.json
Also writes a 3x visual inspection sheet to scratch/ (if writable).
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

ROOT = TOOLS_DIR.parent
DUNGEON_DIR = ROOT / "public" / "assets" / "dungeon"
OUT_PNG = DUNGEON_DIR / "bosses_atlas.png"
OUT_JSON = DUNGEON_DIR / "bosses_atlas.json"

SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/bosses_combined_preview.png"
)


def pack_boss_atlas(all_frames: dict[str, Image.Image]) -> tuple[Image.Image, dict]:
    """Pack all 168 32x32 boss frames into a clean padded grid atlas."""
    pad = 2
    cols = 12  # One full boss (idle 0..3, run 0..3, attack 0..3) per row
    items = list(all_frames.items())
    rows = (len(items) + cols - 1) // cols
    cell = 32
    atlas_w = pad + cols * (cell + pad)
    atlas_h = pad + rows * (cell + pad)
    atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
    frames_meta: dict[str, dict] = {}

    for idx, (name, img) in enumerate(items):
        if img.size != (32, 32) or img.mode != "RGBA":
            raise ValueError(f"Boss frame {name} has invalid size/mode {img.size} {img.mode}")
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell + pad)
        y = pad + r * (cell + pad)
        atlas.paste(img, (x, y))
        frames_meta[name] = {
            "frame": {"x": x, "y": y, "w": cell, "h": cell},
            "rotated": False,
            "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": cell, "h": cell},
            "sourceSize": {"w": cell, "h": cell},
        }

    meta = {
        "frames": frames_meta,
        "meta": {
            "app": "dungeonle-boss-packer",
            "version": "1.0",
            "image": "bosses_atlas.png",
            "format": "RGBA8888",
            "size": {"w": atlas_w, "h": atlas_h},
            "scale": "1",
        },
    }
    return atlas, meta


def write_preview(all_frames: dict[str, Image.Image]) -> None:
    if not SCRATCH_PREVIEW.parent.exists():
        return
    skins = [
        "slime", "mimic", "mage", "myconid", "archer", "imp", "warden",
        "brute", "golem", "shade", "yeti", "sapper", "tank", "bull",
    ]
    scale = 3
    cell = 32 * scale
    pad = 4
    cols = 12
    w = cols * (cell + pad) + pad
    h = len(skins) * (cell + pad) + pad
    canvas = Image.new("RGBA", (w, h), (26, 20, 32, 255))
    draw = ImageDraw.Draw(canvas)
    for row_idx, skin in enumerate(skins):
        col_idx = 0
        for anim in ("idle", "run", "attack"):
            for f in range(4):
                name = f"boss_{skin}_{anim}_{f}"
                img = all_frames[name].resize((cell, cell), Image.Resampling.NEAREST)
                x = pad + col_idx * (cell + pad)
                y = pad + row_idx * (cell + pad)
                canvas.paste(img, (x, y), img)
                col_idx += 1
        draw.text((pad + 2, pad + row_idx * (cell + pad) + 2), skin, fill=(245, 220, 140, 255))
    canvas.save(SCRATCH_PREVIEW)


def main() -> None:
    part_a = build_bosses_a()
    part_b = build_bosses_b()
    merged = {**part_a, **part_b}
    if len(merged) != 14 * 12:
        raise RuntimeError(f"Expected 168 boss frames, got {len(merged)}")

    atlas, meta = pack_boss_atlas(merged)
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT_PNG)
    OUT_JSON.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    write_preview(merged)
    print(f"Packed {len(merged)} native 32x32 boss frames -> {OUT_PNG.name} {atlas.size}")


if __name__ == "__main__":
    main()
