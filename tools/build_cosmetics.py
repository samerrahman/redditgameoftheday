#!/usr/bin/env python3
"""
Builds Dungeonle's crafted pixel-art costumes, default hero, and hats/accessories,
packing them into:
  - public/assets/dungeon/cosmetics_atlas.png
  - public/assets/dungeon/cosmetics_atlas.json
  - hero_* frames stamped cleanly into public/assets/dungeon/dungeon_atlas.png
Also writes a 4x visual inspection sheet to scratch/ (if writable).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from PIL import Image

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from cosmetics_hats import build_hats  # noqa: E402
from cosmetics_part_a import build_part_a  # noqa: E402
from cosmetics_part_b import build_default_hero, build_part_b  # noqa: E402

ROOT = TOOLS_DIR.parent
DUNGEON_DIR = ROOT / "public" / "assets" / "dungeon"
ATLAS_PNG = DUNGEON_DIR / "dungeon_atlas.png"
ATLAS_JSON = DUNGEON_DIR / "dungeon_atlas.json"

OUT_PNG = DUNGEON_DIR / "cosmetics_atlas.png"
OUT_JSON = DUNGEON_DIR / "cosmetics_atlas.json"

SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/cosmetics_preview.png"
)


def pack_atlas(costumes: dict[str, Image.Image], hats: dict[str, Image.Image]) -> tuple[Image.Image, dict]:
    """Pack all 20x20 costume frames and 24x28 hat frames cleanly with 2px padding."""
    pad = 2
    cur_x = pad
    cur_y = pad
    row_h = 0
    placed: list[tuple[str, int, int, Image.Image]] = []

    def place_group(group: list[tuple[str, Image.Image]], cols_per_row: int) -> None:
        nonlocal cur_x, cur_y, row_h
        for i, (name, img) in enumerate(group):
            w, h = img.size
            if i > 0 and i % cols_per_row == 0:
                cur_x = pad
                cur_y += row_h + pad
                row_h = 0
            placed.append((name, cur_x, cur_y, img))
            cur_x += w + pad
            row_h = max(row_h, h)

    default_items = [(k, v) for k, v in costumes.items() if k.startswith("default_")]
    costume_items = [(k, v) for k, v in costumes.items() if not k.startswith("default_")]
    hat_items = list(hats.items())

    place_group(default_items, 12)
    cur_x = pad
    cur_y += row_h + pad
    row_h = 0

    place_group(costume_items, 12)
    cur_x = pad
    cur_y += row_h + pad
    row_h = 0

    place_group(hat_items, 8)
    total_h = cur_y + row_h + pad
    total_w = max(x + im.width + pad for _, x, _, im in placed)

    atlas_img = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    frames_meta: dict[str, dict] = {}
    for name, x, y, img in placed:
        atlas_img.alpha_composite(img, (x, y))
        w, h = img.size
        frames_meta[name] = {
            "frame": {"x": x, "y": y, "w": w, "h": h},
            "rotated": False,
            "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h},
            "sourceSize": {"w": w, "h": h},
        }

    atlas_json = {
        "frames": frames_meta,
        "meta": {
            "app": "dungeonle-cosmetics-builder",
            "version": "1.1",
            "image": "cosmetics_atlas.png",
            "format": "RGBA8888",
            "size": {"w": total_w, "h": total_h},
            "scale": "1",
        },
    }
    return atlas_img, atlas_json


def stamp_hero_into_dungeon_atlas(hero_frames: dict[str, Image.Image]) -> None:
    """Stamp upgraded 20x20 hero_* frames into dungeon_atlas.png at exact JSON rects."""
    atlas_img = Image.open(ATLAS_PNG).convert("RGBA")
    atlas_meta = json.loads(ATLAS_JSON.read_text())["frames"]
    for key, frame_img in hero_frames.items():
        if key not in atlas_meta:
            raise KeyError(f"Missing hero frame {key} in {ATLAS_JSON}")
        fr = atlas_meta[key]["frame"]
        if (fr["w"], fr["h"]) != frame_img.size:
            raise ValueError(f"Size mismatch for {key}: expected {(fr['w'], fr['h'])}, got {frame_img.size}")
        atlas_img.paste(frame_img, (fr["x"], fr["y"]))
    atlas_img.save(ATLAS_PNG)
    print(f"Stamped {len(hero_frames)} hero_* frames into {ATLAS_PNG} ({atlas_img.size})")


def make_preview_sheet(costumes: dict[str, Image.Image], hats: dict[str, Image.Image]) -> Image.Image:
    """Render 4x zoomed visual QA grid: all costumes, all hats on hero, and signature combos."""
    costume_names = [
        "default",
        "costume_crimson",
        "costume_forest",
        "costume_viking",
        "costume_royal",
        "costume_shadow",
        "costume_yeti",
        "costume_gold",
        "costume_skeleton",
        "costume_phantom",
    ]
    hat_names = [
        "crown_crest",
        "angel_halo",
        "bunny_ears",
        "snoo_antenna",
        "flame_halo",
        "neon_trail",
        "wizard_hat",
        "cat_ears",
        "devil_horns",
        "frog_hat",
    ]

    cell_w, cell_h = 28, 32
    cols = 10
    rows = 4
    grid = Image.new("RGBA", (cols * cell_w, rows * cell_h), (28, 22, 34, 255))

    def draw_combo(col: int, row: int, cos: str, hat: str | None, frame_idx: int = 0) -> None:
        buf = Image.new("RGBA", (24, 28), (0, 0, 0, 0))
        hero_key = f"{cos}_idle_{frame_idx}"
        buf.alpha_composite(costumes[hero_key], (2, 6))
        if hat:
            dy = 1 if frame_idx == 1 else 0
            buf.alpha_composite(hats[f"hat_{hat}_{frame_idx}"], (0, dy))
        grid.alpha_composite(buf, (col * cell_w + 2, row * cell_h + 2))

    # Row 0: All 10 outfits bare (idle_0)
    for c_idx, c_name in enumerate(costume_names):
        draw_combo(c_idx, 0, c_name, None, 0)

    # Row 1: All 10 outfits running/glinting (idle_2 or run_0)
    for c_idx, c_name in enumerate(costume_names):
        if c_name == "default":
            draw_combo(c_idx, 1, c_name, None, 2)
        else:
            buf = Image.new("RGBA", (24, 28), (0, 0, 0, 0))
            buf.alpha_composite(costumes[f"{c_name}_run_0"], (2, 6))
            grid.alpha_composite(buf, (c_idx * cell_w + 2, 1 * cell_h + 2))

    # Row 2: All 10 hats on default hero
    for h_idx, h_name in enumerate(hat_names):
        draw_combo(h_idx, 2, "default", h_name, 0)

    # Row 3: Cross-combos (diverse outfits + hats animated frame 2!)
    combos = [
        ("costume_crimson", "devil_horns"),
        ("costume_forest", "frog_hat"),
        ("costume_viking", "angel_halo"),
        ("costume_royal", "wizard_hat"),
        ("costume_shadow", "neon_trail"),
        ("costume_yeti", "bunny_ears"),
        ("costume_gold", "crown_crest"),
        ("costume_skeleton", "flame_halo"),
        ("costume_phantom", "snoo_antenna"),
        ("costume_shadow", "cat_ears"),
    ]
    for idx, (c_name, h_name) in enumerate(combos):
        draw_combo(idx, 3, c_name, h_name, 2)

    return grid.resize((grid.width * 4, grid.height * 4), Image.Resampling.NEAREST)


def main() -> None:
    costumes = {**build_part_a(), **build_part_b()}
    hats = build_hats()
    out_img, out_json = pack_atlas(costumes, hats)

    out_img.save(OUT_PNG)
    OUT_JSON.write_text(json.dumps(out_json, indent=2) + "\n")
    print(f"Wrote {OUT_PNG} {out_img.size} and {OUT_JSON} ({len(out_json['frames'])} frames)")

    hero_frames = build_default_hero()
    stamp_hero_into_dungeon_atlas(hero_frames)

    try:
        SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
        preview = make_preview_sheet(costumes, hats)
        preview.save(SCRATCH_PREVIEW)
        print(f"Wrote 4x preview sheet -> {SCRATCH_PREVIEW} {preview.size}")
    except OSError as err:
        print(f"Skipped scratch preview: {err}")


if __name__ == "__main__":
    main()
