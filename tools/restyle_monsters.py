#!/usr/bin/env python3
"""
Deterministic pixel-art craft upgrade for Dungeonle's monster atlases:
  - public/assets/dungeon/monsters_atlas.png
  - public/assets/dungeon/monsters_themed_atlas.png

Restyles palettes, 45-degree top-left directional lighting, and flicker-free
asymmetric character details while strictly preserving:
  - Exact PNG dimensions (512x242 and 1024x698)
  - Exact JSON frame rects (zero JSON modifications)
  - Zero opaque pixels outside JSON frame rects
  - Identical silhouettes and animation poses

Also renders a 4x before/after comparison sheet to:
  /Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/monsters_preview.png
"""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DUNGEON_DIR = ROOT / "public" / "assets" / "dungeon"

BASE_PNG = DUNGEON_DIR / "monsters_atlas.png"
BASE_JSON = DUNGEON_DIR / "monsters_atlas.json"
THEMED_PNG = DUNGEON_DIR / "monsters_themed_atlas.png"
THEMED_JSON = DUNGEON_DIR / "monsters_themed_atlas.json"

BASELINE_COMMIT = "60952e8"
SCRATCH_PREVIEW = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/monsters_preview.png"
)


def hex_rgba(hx: str) -> tuple[int, int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), 255)


def rgba_hex(c: tuple[int, int, int, int]) -> str:
    return f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}"


def load_baseline_image(path: Path, marker_hex: str) -> Image.Image:
    """Load untouched baseline image from disk if un-restyled, else from git baseline commit."""
    disk = Image.open(path).convert("RGBA")
    marker = hex_rgba(marker_hex)
    # Check if marker ink still exists in the disk PNG
    pixels = disk.get_flattened_data() if hasattr(disk, "get_flattened_data") else disk.getdata()
    for px in pixels:
        if px == marker:
            return disk
    rel = path.relative_to(ROOT).as_posix()
    res = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{BASELINE_COMMIT}:{rel}"],
        check=True,
        capture_output=True,
    )
    return Image.open(io.BytesIO(res.stdout)).convert("RGBA")


# ---------------------------------------------------------------------------
# Unified 4-tone hue-shifted ramps (cool plum-indigo shadows, warm parchment highlights)
# Each ramp is [shadow, mid, lit, spec]
# ---------------------------------------------------------------------------
BASE_RAMPS: dict[str, tuple[str, str, str, str]] = {
    "steel": ("#2b2740", "#464966", "#7a83a1", "#b9c2d6"),
    "steel_bright": ("#464966", "#7a83a1", "#b9c2d6", "#ebe4d3"),
    "gold": ("#8c4d27", "#cf8e30", "#ebc259", "#f7ecc1"),
    "emerald": ("#1e473c", "#3a8557", "#6db86c", "#cfe8b5"),
    "crimson": ("#5e1d32", "#b3383e", "#d66449", "#f0b489"),
    "leather": ("#3d2226", "#784635", "#b37954", "#deb58a"),
    "violet": ("#362352", "#5d4382", "#926eb8", "#ccb5de"),
    "ice": ("#2e6c99", "#589cc4", "#a5d3e3", "#eaf0e8"),
    "bone": ("#6e4d42", "#ba8a60", "#e6d2b3", "#f7eedb"),
    "ivory": ("#ba8a60", "#dfd0b6", "#f0e6d2", "#f8f2e4"),
}

BASE_INK = "#1c1221"

# Per-material specs for base monsters: map original hex -> (ramp_name, tier_idx, is_metallic_or_shiny)
def map_base_color(hx: str, skin: str) -> tuple[str, int, bool] | tuple[str, str]:
    """Return ('ink', hex) or ('eye', hex) or (ramp_name, tier, shiny)."""
    if hx == "#14131a":
        return ("ink", BASE_INK)

    # Steel / iron armor
    if hx == "#2c303e":
        return ("violet" if skin in ("mage", "shade") else "steel", 0, False)
    if hx == "#43495e":
        return ("steel", 0 if skin in ("tank", "golem", "warden", "boss") else 1, skin in ("warden", "tank", "boss", "golem"))
    if hx == "#6a738c":
        return ("steel", 2 if skin == "yeti" else 1, skin in ("warden", "tank", "boss", "golem"))
    if hx == "#a9b6cc":
        if skin == "yeti":
            return ("steel_bright", 2, False)
        if skin == "archer":
            # bowstring / arrowhead
            return ("ivory", 1, True)
        return ("steel_bright", 2, True)

    # Gold / orange-amber
    if hx == "#e6a82e":
        return ("gold", 1, True)
    if hx == "#f7df86":
        if skin == "slime":
            return ("emerald", 3, True)
        return ("gold", 2, True)
    if hx == "#f0853a":
        if skin in ("warden", "tank", "boss", "golem"):
            # Tarnished bronze/gold shadow trim on metal armor & sword edges
            return ("gold", 0, True)
        if skin in ("brute", "imp"):
            return ("crimson", 2, False)
        return ("gold", 2, True)

    # Greens
    if hx == "#265c42":
        return ("emerald", 0, False)
    if hx == "#4eab5b":
        return ("emerald", 1, skin == "slime")
    if hx == "#96db6e":
        return ("emerald", 2, skin in ("slime", "myconid"))

    # Crimsons
    if hx == "#7a222e":
        return ("crimson", 0, False)
    if hx == "#e04f44":
        return ("crimson", 1, skin in ("boss", "brute"))

    # Browns / leather / bone
    if hx == "#4d2e24":
        return ("leather", 0, False)
    if hx == "#8c5236":
        return ("leather", 1, False)
    if hx == "#d49562":
        if skin == "archer":
            return ("bone", 1, False)
        if skin == "myconid":
            return ("bone", 0, False)
        return ("leather", 2, False)

    # Violets
    if hx == "#4b356e":
        return ("violet", 1, False)
    if hx == "#a770d6":
        return ("violet", 2, False)

    # Ice / cyan
    if hx == "#45a2e5":
        return ("ice", 1, True)
    if hx == "#9edbf7":
        return ("ice", 2, True)

    # Whites / creams
    if hx == "#f2efe4":
        if skin in ("yeti",):
            return ("ice", 3, True)
        if skin in ("archer", "myconid"):
            return ("bone", 2, False)
        return ("ivory", 2, True)

    return ("eye", hx)


# ---------------------------------------------------------------------------
# Themed world color maps & ramps (Candy, Neon, Space, Reef, Haunted, Sky)
# ---------------------------------------------------------------------------
WORLD_INKS: dict[str, str] = {
    "candy": "#2c1428",
    "neon": "#161024",
    "space": "#19112b",
    "reef": "#13162c",
    "haunted": "#1a1122",
    "sky": "#1c1c3b",
}

WORLD_RAMPS: dict[str, dict[str, tuple[str, str, str, str]]] = {
    "candy": {
        "mint": ("#245c58", "#42b88f", "#7ef0b8", "#dafce8"),
        "berry": ("#852452", "#eb4d80", "#ff7da8", "#ffc7de"),
        "plum": ("#4b2969", "#7b5dc7", "#ab8cf5", "#e8d6ff"),
        "caramel": ("#5e2b21", "#995135", "#d9884a", "#f7cc88"),
        "butter": ("#ba7929", "#f2b83d", "#ffe066", "#fff6d6"),
        "skyice": ("#3584bd", "#66c2f5", "#a3e4ff", "#ebfaff"),
        "cream": ("#bd95a6", "#e6c7d2", "#fff0f5", "#fffafc"),
    },
    "neon": {
        "slate": ("#23213d", "#343659", "#4e5482", "#7c84b0"),
        "cyan": ("#185773", "#2ba8bf", "#6ed4db", "#dcf2eb"),
        "orchid": ("#571c5e", "#9e3494", "#cf63b8", "#f0bde0"),
        "indigo": ("#241b4d", "#3a3180", "#6158ad", "#a9a3db"),
    },
    "space": {
        "cosmic": ("#2b1c54", "#543899", "#8366c4", "#cbb8e8"),
        "bio": ("#1b3d35", "#34754d", "#63ab6a", "#c4e3b1"),
        "hull": ("#383963", "#5c608f", "#9fa5c9", "#ede9dc"),
        "visor": ("#376d87", "#5aa1bd", "#9bd1de", "#e3f0ea"),
        "solar": ("#9c6b27", "#cfa33e", "#ebd06c", "#f7efd2"),
        "rose": ("#752d5c", "#ab4e84", "#d682af", "#f2cde0"),
    },
    "reef": {
        "teal": ("#195461", "#2e918a", "#6dc4b0", "#d1ede0"),
        "coral": ("#521b30", "#a63a42", "#d96b52", "#f0b48d"),
        "azure": ("#243361", "#3a669e", "#6aa0cf", "#c5dfeb"),
        "kelp": ("#1c5749", "#348a68", "#74bd88", "#cfe6be"),
        "gold": ("#7d5022", "#bd8f38", "#e3bf66", "#f5ebd0"),
        "orchid": ("#4d244d", "#75376e", "#b3629f", "#e3a6cf"),
        "pearl": ("#9eb3bf", "#c4d6db", "#e3ede8", "#f2f5ec"),
    },
    "haunted": {
        "slate": ("#2b243d", "#484061", "#6c6587", "#9993b3"),
        "silver": ("#4a4263", "#6c648a", "#9991b8", "#d4cde0"),
        "bone": ("#6e6563", "#a69b8d", "#d6ccb8", "#ede6d5"),
        "ecto": ("#25454a", "#41736d", "#72a68a", "#b8d69c"),
        "wine": ("#45253f", "#734663", "#a3748d", "#cfadb9"),
        "pewter": ("#3d4563", "#5d6b8a", "#8ea0bd", "#cbd3e0"),
    },
    "sky": {
        "azure": ("#263d75", "#3b6eb5", "#6aa6de", "#c7e4f2"),
        "marble": ("#4b5380", "#7680ab", "#adb6d4", "#f2ede0"),
        "gold": ("#7d4d2c", "#ba8532", "#e6bd57", "#f7ecc6"),
        "coral": ("#782c4a", "#bf5263", "#e89c84", "#f5d4c1"),
    },
}

WORLD_COLOR_LOOKUP: dict[str, dict[str, tuple[str, int, bool]]] = {
    "candy": {
        "#255f5e": ("mint", 0, False),
        "#3fae8c": ("mint", 1, True),
        "#7be0b0": ("mint", 2, True),
        "#7be0a0": ("mint", 2, True),
        "#c9f5e3": ("mint", 3, True),
        "#f4fff9": ("cream", 3, True),
        "#c6476b": ("berry", 0, False),
        "#ff5c8a": ("berry", 1, False),
        "#ff84a7": ("berry", 1, True),
        "#ff9ccc": ("berry", 2, True),
        "#ffb8d8": ("berry", 3, True),
        "#6b2d5c": ("plum", 0, False),
        "#785fc6": ("plum", 1, False),
        "#9b7bff": ("plum", 1, False),
        "#b48cff": ("plum", 2, False),
        "#c9a8ff": ("plum", 2, True),
        "#dccbff": ("plum", 3, True),
        "#6a3422": ("caramel", 0, False),
        "#8a4b2e": ("caramel", 1, False),
        "#9c5f2f": ("caramel", 1, False),
        "#c97a3d": ("caramel", 2, False),
        "#d69b6d": ("caramel", 2, False),
        "#e9b46e": ("caramel", 3, True),
        "#ffd34f": ("butter", 1, True),
        "#fff1b8": ("butter", 2, True),
        "#6fd0ff": ("skyice", 1, True),
        "#b6f0ff": ("skyice", 2, True),
        "#fff3f8": ("cream", 2, True),
        "#fbf6ff": ("cream", 2, True),
        "#ffffff": ("cream", 3, True),
    },
    "neon": {
        "#0b0e1e": ("slate", 0, False),
        "#161a30": ("slate", 0, False),
        "#1d2238": ("slate", 1, False),
        "#262c48": ("slate", 1, True),
        "#2f3657": ("slate", 2, True),
        "#3d4670": ("slate", 2, True),
        "#4b5378": ("slate", 2, True),
        "#5a6390": ("slate", 3, True),
        "#0f6f88": ("cyan", 0, True),
        "#22f0ff": ("cyan", 1, True),
        "#b8fbff": ("cyan", 2, True),
        "#c8fdff": ("cyan", 2, True),
        "#e8fdff": ("cyan", 3, True),
        "#7a1a6e": ("orchid", 0, False),
        "#d02bc8": ("orchid", 1, True),
        "#ff3df5": ("orchid", 2, True),
        "#1d1a48": ("indigo", 0, False),
        "#2e2483": ("indigo", 1, False),
        "#3b2fa8": ("indigo", 2, False),
    },
    "space": {
        "#22134d": ("cosmic", 0, False),
        "#2d1857": ("cosmic", 0, False),
        "#5b2fd6": ("cosmic", 1, False),
        "#6c47c6": ("cosmic", 1, False),
        "#9547c6": ("cosmic", 1, False),
        "#8b5cff": ("cosmic", 2, False),
        "#a884ff": ("cosmic", 2, False),
        "#c05cff": ("cosmic", 2, True),
        "#c58cff": ("cosmic", 2, True),
        "#cf84ff": ("cosmic", 2, True),
        "#f0dcff": ("cosmic", 3, True),
        "#173a2c": ("bio", 0, False),
        "#2f7a3e": ("bio", 1, False),
        "#61c653": ("bio", 2, True),
        "#7dff6b": ("bio", 2, True),
        "#4b4e85": ("hull", 1, True),
        "#6c6fa8": ("hull", 1, True),
        "#b9bde8": ("hull", 2, True),
        "#d8dcf5": ("hull", 2, True),
        "#f2f2ff": ("hull", 3, True),
        "#ffffff": ("hull", 3, True),
        "#5faec6": ("visor", 1, True),
        "#7be0ff": ("visor", 2, True),
        "#c8f4ff": ("visor", 3, True),
        "#fff23d": ("solar", 2, True),
        "#ffa3e0": ("rose", 2, False),
    },
    "reef": {
        "#147a7a": ("teal", 0, False),
        "#2fb5a5": ("teal", 1, True),
        "#7fe0c8": ("teal", 2, True),
        "#5a1a2a": ("coral", 0, False),
        "#c63c3c": ("coral", 1, False),
        "#ff4d4d": ("coral", 1, False),
        "#ff6a4d": ("coral", 2, False),
        "#ff9a6a": ("coral", 2, True),
        "#ffa070": ("coral", 2, True),
        "#2a3a70": ("azure", 0, False),
        "#3b5bab": ("azure", 1, False),
        "#2463a6": ("azure", 1, False),
        "#4fa8ff": ("azure", 2, True),
        "#7fc8ff": ("azure", 2, True),
        "#7fa8e0": ("azure", 2, True),
        "#9fc9ff": ("azure", 2, True),
        "#1f7a5a": ("kelp", 0, False),
        "#2fae7a": ("kelp", 1, False),
        "#8fe0a0": ("kelp", 2, True),
        "#ae7c18": ("gold", 0, True),
        "#d4be8e": ("gold", 1, False),
        "#f1d9a2": ("gold", 2, False),
        "#ffd34f": ("gold", 2, True),
        "#fff2b0": ("gold", 3, True),
        "#be5faa": ("orchid", 1, False),
        "#ff9ce0": ("orchid", 2, False),
        "#d6efff": ("pearl", 1, True),
        "#e0f2ff": ("pearl", 2, True),
        "#f4fbff": ("pearl", 2, True),
    },
    "haunted": {
        "#242135": ("slate", 0, False),
        "#292238": ("slate", 0, False),
        "#332e44": ("slate", 0, False),
        "#352844": ("slate", 0, False),
        "#35304a": ("slate", 0, False),
        "#382952": ("slate", 0, False),
        "#3a3048": ("slate", 0, False),
        "#423f5a": ("slate", 1, False),
        "#494360": ("slate", 1, False),
        "#4a3858": ("slate", 1, False),
        "#4a4460": ("slate", 1, False),
        "#4e3a6a": ("slate", 1, False),
        "#4f4063": ("slate", 1, False),
        "#4f4c68": ("slate", 1, False),
        "#5c5874": ("slate", 1, False),
        "#63607e": ("slate", 2, False),
        "#665e7c": ("slate", 2, False),
        "#6c6786": ("slate", 2, False),
        "#6e5a80": ("slate", 2, False),
        "#6e6384": ("slate", 2, False),
        "#6e6a86": ("slate", 2, False),
        "#716492": ("slate", 2, False),
        "#73708d": ("slate", 2, False),
        "#85839f": ("silver", 2, False),
        "#8a86a2": ("silver", 2, False),
        "#8e8ba6": ("silver", 2, False),
        "#9790ac": ("silver", 2, False),
        "#9a8aaa": ("silver", 2, False),
        "#9e8cbc": ("silver", 2, False),
        "#a09cb6": ("silver", 2, False),
        "#a5a2a5": ("silver", 2, False),
        "#a5a4bb": ("silver", 2, False),
        "#afaec6": ("silver", 3, True),
        "#bab6cc": ("silver", 3, True),
        "#c6c2d6": ("silver", 3, True),
        "#e6e4f0": ("bone", 3, True),
        "#f4f2ff": ("bone", 3, True),
        "#878483": ("bone", 0, False),
        "#bcb8a9": ("bone", 1, False),
        "#e6e2d4": ("bone", 2, True),
        "#214049": ("ecto", 0, False),
        "#2f5a5e": ("ecto", 0, False),
        "#35575f": ("ecto", 0, False),
        "#4a7a7a": ("ecto", 1, False),
        "#577678": ("ecto", 1, False),
        "#7aa49a": ("ecto", 2, False),
        "#8fdc6b": ("ecto", 3, True),
        "#4f2c49": ("wine", 0, False),
        "#694562": ("wine", 1, False),
        "#6e3e5e": ("wine", 1, False),
        "#846683": ("wine", 1, False),
        "#93607e": ("wine", 2, False),
        "#b88ea8": ("wine", 2, False),
        "#4c5776": ("pewter", 0, False),
        "#6a7a98": ("pewter", 1, False),
        "#737e9c": ("pewter", 1, False),
        "#a0b0c8": ("pewter", 2, True),
    },
    "sky": {
        "#2a4a8a": ("azure", 0, False),
        "#3f7ad0": ("azure", 1, False),
        "#3f8ad0": ("azure", 1, False),
        "#5cb8ff": ("azure", 2, True),
        "#8fd0ff": ("azure", 2, True),
        "#a8dcff": ("azure", 3, True),
        "#c8ecff": ("azure", 3, True),
        "#4f5888": ("marble", 0, False),
        "#5a6aa8": ("marble", 1, False),
        "#6a7299": ("marble", 1, False),
        "#9aa8d6": ("marble", 2, False),
        "#c9d2ee": ("marble", 2, True),
        "#dfe6f7": ("marble", 3, True),
        "#eaf7ff": ("marble", 3, True),
        "#f2f6ff": ("marble", 3, True),
        "#ffffff": ("marble", 3, True),
        "#8a5a3a": ("gold", 0, False),
        "#c6902e": ("gold", 1, True),
        "#ffd96b": ("gold", 2, True),
        "#ffe27a": ("gold", 2, True),
        "#fff27a": ("gold", 3, True),
        "#c6476b": ("coral", 0, False),
        "#ff5c6c": ("coral", 1, False),
        "#ffb08a": ("coral", 2, False),
    },
}


# ---------------------------------------------------------------------------
# Connected-component & 45-degree directional lighting engine
# ---------------------------------------------------------------------------
def connected_components_mask(grid: list[list[bool]]) -> list[list[int]]:
    h = len(grid)
    w = len(grid[0])
    comp = [[-1] * w for _ in range(h)]
    cid = 0
    for y in range(h):
        for x in range(w):
            if grid[y][x] and comp[y][x] == -1:
                stack = [(x, y)]
                comp[y][x] = cid
                while stack:
                    cx, cy = stack.pop()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] and comp[ny][nx] == -1:
                            comp[ny][nx] = cid
                            stack.append((nx, ny))
                cid += 1
    return comp


def restyle_frame(
    crop: Image.Image,
    world: str,
    skin: str,
    anim: str,
) -> Image.Image:
    w, h = crop.size
    px = crop.load()

    # Step 1: Classify each pixel into:
    #   None (transparent)
    #   ("ink", hex)
    #   ("mat", ramp_name, tier, shiny)
    #   ("eye", hex)
    ink_hex = BASE_INK if world == "base" else WORLD_INKS[world]
    orig_ink = "#14131a" if world == "base" else {
        "candy": "#3a1830",
        "neon": "#05060f",
        "space": "#150b2e",
        "reef": "#0b1a36",
        "haunted": "#120818",
        "sky": "#23305e",
    }[world]
    ramps = BASE_RAMPS if world == "base" else WORLD_RAMPS[world]

    info: list[list[tuple | None]] = [[None] * w for _ in range(h)]
    non_ink_mask = [[False] * w for _ in range(h)]
    mat_mask = [[False] * w for _ in range(h)]

    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] == 0:
                continue
            hx = rgba_hex(p)
            if world == "base":
                mapped = map_base_color(hx, skin)
            else:
                if hx == orig_ink:
                    mapped = ("ink", ink_hex)
                elif hx in WORLD_COLOR_LOOKUP[world]:
                    mapped = WORLD_COLOR_LOOKUP[world][hx]
                else:
                    mapped = ("eye", hx)

            if mapped[0] == "ink":
                info[y][x] = ("ink", mapped[1])
            elif mapped[0] == "eye":
                info[y][x] = ("eye", mapped[1])
                non_ink_mask[y][x] = True
            else:
                rname, tier, shiny = mapped
                info[y][x] = ["mat", rname, tier, shiny]
                non_ink_mask[y][x] = True
                mat_mask[y][x] = True

    # Protect small isolated 1-3px eye/sparkle/gem clusters surrounded by ink/dark
    # by computing connected components of identical (ramp_name, tier) or tiny non-ink blobs
    # Specifically, protect pixels whose immediate 4-neighbors are mostly ink/transparent
    # AND component of same color has size <= 3 (eyes, floating bubbles, sparks)
    same_color_visited = [[False] * w for _ in range(h)]
    protected = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if info[y][x] and info[y][x][0] == "mat" and not same_color_visited[y][x]:
                rname, tier, _ = info[y][x][1], info[y][x][2], info[y][x][3]
                stack = [(x, y)]
                same_color_visited[y][x] = True
                pts = []
                while stack:
                    cx, cy = stack.pop()
                    pts.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and not same_color_visited[ny][nx]:
                            c = info[ny][nx]
                            if c and c[0] == "mat" and c[1] == rname and c[2] == tier:
                                same_color_visited[ny][nx] = True
                                stack.append((nx, ny))
                # Protect tiny bright accent spots (e.g., eyes, gems, bubbles) <= 2px surrounded by darker/ink
                if len(pts) <= 2 and tier >= 2:
                    # Check if surrounded by ink/empty or darker tier
                    for px_x, px_y in pts:
                        ink_or_dark = 0
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = px_x + dx, px_y + dy
                            if not (0 <= nx < w and 0 <= ny < h) or info[ny][nx] is None or info[ny][nx][0] == "ink":
                                ink_or_dark += 1
                        if ink_or_dark >= 2:
                            protected[px_y][px_x] = True

    # Connected components of same material family (ignoring tier) for 45-deg shading
    mat_comp = [[-1] * w for _ in range(h)]
    comp_pts: dict[int, list[tuple[int, int]]] = {}
    cid = 0
    for y in range(h):
        for x in range(w):
            if info[y][x] and info[y][x][0] == "mat" and mat_comp[y][x] == -1:
                rname = info[y][x][1]
                stack = [(x, y)]
                mat_comp[y][x] = cid
                pts = []
                while stack:
                    cx, cy = stack.pop()
                    pts.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and mat_comp[ny][nx] == -1:
                            c = info[ny][nx]
                            if c and c[0] == "mat" and c[1] == rname:
                                mat_comp[ny][nx] = cid
                                stack.append((nx, ny))
                comp_pts[cid] = pts
                cid += 1

    # Helper to query if neighbor is darker or outside same material component
    def is_outside_mat(nx: int, ny: int, my_cid: int) -> bool:
        if not (0 <= nx < w and 0 <= ny < h):
            return True
        if info[ny][nx] is None or info[ny][nx][0] == "ink":
            return True
        return mat_comp[ny][nx] != my_cid

    # Step 2: 45-degree top-left directional beveling & bottom-right shadow crescent
    # Only apply on material components with >= 6 pixels so thin limbs/projectiles stay razor crisp
    new_tiers = [[None] * w for _ in range(h)]
    for c_id, pts in comp_pts.items():
        if len(pts) < 6 or skin in ("arrow", "ember_dart", "spore_puff"):
            continue
        min_x = min(p[0] for p in pts)
        max_x = max(p[0] for p in pts)
        min_y = min(p[1] for p in pts)
        max_y = max(p[1] for p in pts)
        mid_y = (min_y + max_y) / 2.0
        mid_x = (min_x + max_x) / 2.0

        for x, y in pts:
            if protected[y][x]:
                continue
            cell = info[y][x]
            tier = cell[2]
            shiny = cell[3]

            left_out = is_outside_mat(x - 1, y, c_id)
            top_out = is_outside_mat(x, y - 1, c_id)
            right_out = is_outside_mat(x + 1, y, c_id)
            bot_out = is_outside_mat(x, y + 1, c_id)

            in_right = not right_out
            in_bot = not bot_out
            in_left = not left_out
            in_top = not top_out

            # Top-left lit bevel: exposed on top or left while having interior mass down-right
            if (top_out and in_bot) or (left_out and in_right):
                # Avoid lighting the very bottom row of a shape unless it's a convex left edge
                if y <= mid_y + 1 or (top_out and left_out):
                    if top_out and left_out and in_right and in_bot and y <= mid_y:
                        # Crisp upper-left convex specular corner on shiny/large forms (step +1 cleanly)
                        if shiny and tier >= 1:
                            new_tiers[y][x] = min(3, tier + 1)
                        elif tier < 2:
                            new_tiers[y][x] = tier + 1
                    elif tier < 2:
                        new_tiers[y][x] = tier + 1
                    elif shiny and top_out and x <= mid_x and y <= mid_y - 1 and tier == 2:
                        new_tiers[y][x] = 3
            # Bottom-right crescent shadow: exposed on bottom or right while having interior up-left
            elif (bot_out and in_top) or (right_out and in_left):
                if y >= mid_y - 1 and x >= min_x + 1:
                    if bot_out and right_out:
                        new_tiers[y][x] = max(0, tier - 1)
                    elif bot_out and tier > 0:
                        new_tiers[y][x] = max(0, tier - 1)

    for y in range(h):
        for x in range(w):
            if new_tiers[y][x] is not None:
                info[y][x][2] = new_tiers[y][x]

    # Step 3: Clean, flicker-free asymmetric character details!
    # Anchored to detected feature bounding boxes in each frame so nothing flickers across anims.
    def set_mat(x: int, y: int, rname: str, tier: int) -> None:
        if 0 <= x < w and 0 <= y < h and info[y][x] is not None and info[y][x][0] != "ink" and not protected[y][x]:
            info[y][x] = ["mat", rname, tier, False]

    def get_pts_where(pred) -> list[tuple[int, int]]:
        return [(x, y) for y in range(h) for x in range(w) if info[y][x] is not None and pred(x, y, info[y][x])]

    if skin == "slime":
        # Crisp 45deg curved gel sheen on upper-left dome of main slime body (skip floating halos)
        body_comp = max(comp_pts.values(), key=len) if comp_pts else []
        if body_comp:
            bx0 = min(p[0] for p in body_comp)
            by0 = min(p[1] for p in body_comp)
            rname = info[body_comp[0][1]][body_comp[0][0]][1]
            for dx, dy in ((2, 1), (3, 1), (2, 2)):
                gx, gy = bx0 + dx, by0 + dy
                if 0 <= gx < w and 0 <= gy < h and info[gy][gx] and info[gy][gx][0] == "mat":
                    set_mat(gx, gy, rname, 3)

    elif skin == "warden":
        # Find right-side shield face (non-ink pixels at x >= w//2 + 2, y in mid-lower body)
        shield_pts = get_pts_where(
            lambda x, y, c: c[0] == "mat" and x >= 16 and 11 <= y <= 20
        )
        if shield_pts:
            sx0 = min(p[0] for p in shield_pts)
            sy0 = min(p[1] for p in shield_pts)
            rname_rim = info[sy0][sx0][1] if info[sy0][sx0] and info[sy0][sx0][0] == "mat" else None
            # Specular top-left glint on shield corner
            if rname_rim:
                set_mat(sx0, sy0, rname_rim, 3)
                set_mat(sx0 + 1, sy0, rname_rim, 3)
            # Consistent 2px diagonal battle nick/scratch on upper-right of shield face
            nick_pts = [(sx0 + 3, sy0 + 2), (sx0 + 4, sy0 + 3)]
            for nx, ny in nick_pts:
                if 0 <= nx < w and 0 <= ny < h and info[ny][nx] and info[ny][nx][0] == "mat":
                    rn = info[ny][nx][1]
                    set_mat(nx, ny, rn, 0)

    elif skin == "boss":
        # Crimson King: crisp blade edge + asymmetric battle-notch on shield/blade
        # Left shield mass (x <= 10, 14 <= y <= 23)
        lshield = get_pts_where(lambda x, y, c: c[0] == "mat" and x <= 10 and 14 <= y <= 23)
        if lshield:
            sx0 = min(p[0] for p in lshield)
            sy0 = min(p[1] for p in lshield)
            sx1 = max(p[0] for p in lshield)
            sy1 = max(p[1] for p in lshield)
            # Top-left shield glint
            for px_x, px_y in lshield:
                if px_x <= sx0 + 1 and px_y <= sy0 + 2:
                    set_mat(px_x, px_y, info[px_y][px_x][1], 2)
            # Small asymmetric notch on lower-left shield rim (using shadow tone)
            nx, ny = sx0 + 1, sy1 - 2
            if 0 <= nx < w and 0 <= ny < h and info[ny][nx] and info[ny][nx][0] == "mat":
                set_mat(nx, ny, info[ny][nx][1], 0)
        # Crown top-left prong glint (rows 2..6, x in 12..21)
        crown = get_pts_where(lambda x, y, c: c[0] == "mat" and 12 <= x <= 21 and 2 <= y <= 6)
        if crown:
            cx0 = min(p[0] for p in crown)
            cy0 = min(p[1] for p in crown)
            if info[cy0][cx0] and info[cy0][cx0][0] == "mat":
                set_mat(cx0, cy0, info[cy0][cx0][1], 3)

    elif skin == "myconid":
        # Mushroom: off-center moss/spore speck on upper-right slope of cap
        cap_pts = get_pts_where(lambda x, y, c: c[0] == "mat" and y <= 6)
        if cap_pts:
            cx0 = min(p[0] for p in cap_pts)
            cx1 = max(p[0] for p in cap_pts)
            cy0 = min(p[1] for p in cap_pts)
            # Top-left dome highlight
            hlx, hly = cx0 + 2, cy0 + 1
            if 0 <= hlx < w and 0 <= hly < h and info[hly][hlx] and info[hly][hlx][0] == "mat":
                set_mat(hlx, hly, info[hly][hlx][1], 3)
            # Asymmetric off-center spore speck on upper-right slope
            spx = cx1 - 2
            spy = cy0 + 2
            if 0 <= spx < w and 0 <= spy < h and info[spy][spx] and info[spy][spx][0] == "mat":
                if world == "base":
                    set_mat(spx, spy, "gold", 2)
                else:
                    set_mat(spx, spy, info[spy][spx][1], 3)

    elif skin == "archer":
        # Chipped bone accent on skull right temple + crisp left brow ivory glint
        skull = get_pts_where(lambda x, y, c: c[0] == "mat" and x <= 9 and y <= 5)
        if skull:
            kx0 = min(p[0] for p in skull)
            kx1 = max(p[0] for p in skull)
            ky0 = min(p[1] for p in skull)
            if info[ky0][kx0] and info[ky0][kx0][0] == "mat":
                set_mat(kx0, ky0, info[ky0][kx0][1], 3)
            # Subtle 1px chipped bone notch on right temple
            if ky0 + 1 < h and info[ky0 + 1][kx1] and info[ky0 + 1][kx1][0] == "mat":
                set_mat(kx1, ky0 + 1, info[ky0 + 1][kx1][1], 0)

    elif skin == "brute":
        # Crisp horn/pauldron top-left glint + subtle scar notch on right chest
        torso = get_pts_where(lambda x, y, c: c[0] == "mat" and 6 <= x <= 13 and 8 <= y <= 14)
        if torso:
            tx1 = max(p[0] for p in torso)
            ty0 = min(p[1] for p in torso)
            if info[ty0 + 2][tx1 - 1] and info[ty0 + 2][tx1 - 1][0] == "mat":
                set_mat(tx1 - 1, ty0 + 2, info[ty0 + 2][tx1 - 1][1], 0)

    elif skin == "tank":
        # Turret dome top-left specular glint + subtle right-side hull rivet
        hull = get_pts_where(lambda x, y, c: c[0] == "mat" and 5 <= x <= 18 and 13 <= y <= 18)
        if hull:
            hx1 = max(p[0] for p in hull)
            hy0 = min(p[1] for p in hull)
            if info[hy0 + 2][hx1 - 2] and info[hy0 + 2][hx1 - 2][0] == "mat":
                set_mat(hx1 - 2, hy0 + 2, info[hy0 + 2][hx1 - 2][1], 0)

    elif skin == "mimic":
        # Wood lid asymmetric grain/knot on upper-right lid
        lid = get_pts_where(lambda x, y, c: c[0] == "mat" and 4 <= x <= 15 and 3 <= y <= 7)
        if lid:
            lx1 = max(p[0] for p in lid)
            ly0 = min(p[1] for p in lid)
            if info[ly0 + 1][lx1 - 2] and info[ly0 + 1][lx1 - 2][0] == "mat":
                set_mat(lx1 - 2, ly0 + 1, info[ly0 + 1][lx1 - 2][1], 0)

    elif skin == "golem":
        # Carved top-left shoulder bevel + subtle asymmetric crack on right chest
        body = get_pts_where(lambda x, y, c: c[0] == "mat" and 6 <= x <= 17 and 8 <= y <= 16)
        if body:
            bx1 = max(p[0] for p in body)
            by1 = max(p[1] for p in body)
            cx, cy = bx1 - 2, by1 - 2
            if 0 <= cx < w and 0 <= cy < h and info[cy][cx] and info[cy][cx][0] == "mat":
                set_mat(cx, cy, info[cy][cx][1], 0)

    # Render final RGBA pixels
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()
    for y in range(h):
        for x in range(w):
            cell = info[y][x]
            if cell is None:
                continue
            if cell[0] in ("ink", "eye"):
                opx[x, y] = hex_rgba(cell[1])
            else:
                rname, tier, _ = cell[1], cell[2], cell[3]
                tier = max(0, min(3, tier))
                opx[x, y] = hex_rgba(ramps[rname][tier])
    return out


def parse_frame_key(key: str, themed: bool) -> tuple[str, str, str]:
    """Return (world, skin, anim) for a frame key."""
    parts = key.split("_")
    if themed:
        world = parts[0]
        skin = parts[1]
        anim = parts[2]
        return world, skin, anim
    # base atlas
    if parts[0] in ("arrow", "ember", "spore"):
        if parts[0] == "arrow":
            return "base", "arrow", "proj"
        if parts[0] == "ember":
            return "base", "ember_dart", "proj"
        return "base", "spore_puff", "proj"
    return "base", parts[0], parts[1]


def process_atlas(
    src_img: Image.Image,
    json_path: Path,
    out_png: Path,
    themed: bool,
) -> tuple[Image.Image, dict]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    frames = data["frames"]
    out = Image.new("RGBA", src_img.size, (0, 0, 0, 0))

    for key, meta in frames.items():
        r = meta["frame"]
        x, y, w, h = r["x"], r["y"], r["w"], r["h"]
        crop = src_img.crop((x, y, x + w, y + h))
        world, skin, anim = parse_frame_key(key, themed)
        restyled = restyle_frame(crop, world, skin, anim)
        out.paste(restyled, (x, y))

    # Strict verification: dimensions, zero border leaks, silhouette preservation
    assert out.size == src_img.size, f"Size mismatch: {out.size} != {src_img.size}"
    mask = [[False] * out.width for _ in range(out.height)]
    for key, meta in frames.items():
        r = meta["frame"]
        for yy in range(r["y"], r["y"] + r["h"]):
            for xx in range(r["x"], r["x"] + r["w"]):
                mask[yy][xx] = True
    opx = out.load()
    spx = src_img.load()
    leaks = 0
    sil_diffs = 0
    for yy in range(out.height):
        for xx in range(out.width):
            oa = opx[xx, yy][3]
            sa = spx[xx, yy][3]
            if not mask[yy][xx] and oa > 0:
                leaks += 1
            if (oa > 0) != (sa > 0):
                sil_diffs += 1
    assert leaks == 0, f"Found {leaks} opaque pixels outside JSON frame rects!"
    assert sil_diffs == 0, f"Silhouette mismatch on {sil_diffs} pixels!"

    out.save(out_png)
    return out, frames


def build_preview(
    base_before: Image.Image,
    base_after: Image.Image,
    base_frames: dict,
    themed_before: Image.Image,
    themed_after: Image.Image,
    themed_frames: dict,
) -> None:
    """Render a 4x zoomed before/after comparison sheet for visual inspection."""
    SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    skins = [
        "slime", "mage", "brute", "warden", "shade",
        "yeti", "sapper", "tank", "bull", "boss",
        "archer", "imp", "mimic", "golem", "myconid",
    ]
    worlds = ["candy", "neon", "space", "reef", "haunted", "sky"]
    floor_bg = {
        "base": (31, 24, 43, 255),
        "candy": (72, 38, 66, 255),
        "neon": (14, 16, 34, 255),
        "space": (16, 12, 36, 255),
        "reef": (24, 62, 92, 255),
        "haunted": (28, 18, 38, 255),
        "sky": (92, 148, 204, 255),
    }

    cell = 34
    # Section A: 15 base monsters (Before vs After side-by-side: 2 columns per monster, 3 cols of pairs -> 5 rows x 6 cells)
    # Plus Section B: Animation consistency strip for key monsters (slime, warden, boss, myconid, archer)
    # Plus Section C: 6 themed worlds (7 sample monsters Before/After)
    sample_skins = ["slime", "warden", "brute", "boss", "myconid", "archer", "golem"]

    # Layout in 1x native pixels, then 4x nearest upscale
    cols_a = 10  # 5 monsters per row * (before, after)
    rows_a = 3
    anim_skins = ["slime", "warden", "boss", "myconid", "archer"]
    rows_b = len(anim_skins)  # idle_0, run_1, attack_1 before/after (6 cols)
    rows_c = len(worlds)
    cols_c = len(sample_skins) * 2  # before, after per monster

    grid_w = max(cols_a, cols_c) * cell
    grid_h = (rows_a + 1 + rows_b + 1 + rows_c) * cell
    canvas = Image.new("RGBA", (grid_w, grid_h), floor_bg["base"])

    # Section A: All 15 base monsters idle_0 (Before | After)
    for idx, s in enumerate(skins):
        row = idx // 5
        col = (idx % 5) * 2
        r = base_frames[f"{s}_idle_0"]["frame"]
        cb = base_before.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        ca = base_after.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        ox = (cell - r["w"]) // 2
        oy = (cell - r["h"]) // 2
        canvas.alpha_composite(cb, (col * cell + ox, row * cell + oy))
        canvas.alpha_composite(ca, ((col + 1) * cell + ox, row * cell + oy))

    # Section B: Animation strip (idle_0, idle_2, run_1, attack_0, attack_2) AFTER only + idle_0 BEFORE
    y_off_b = (rows_a + 1) * cell
    anim_keys = ["idle_0", "idle_2", "run_1", "attack_0", "attack_2"]
    for ri, s in enumerate(anim_skins):
        r0 = base_frames[f"{s}_idle_0"]["frame"]
        cb0 = base_before.crop((r0["x"], r0["y"], r0["x"] + r0["w"], r0["y"] + r0["h"]))
        canvas.alpha_composite(cb0, ((cell - r0["w"]) // 2, y_off_b + ri * cell + (cell - r0["h"]) // 2))
        for ci, ak in enumerate(anim_keys):
            rk = base_frames[f"{s}_{ak}"]["frame"]
            ca = base_after.crop((rk["x"], rk["y"], rk["x"] + rk["w"], rk["y"] + rk["h"]))
            canvas.alpha_composite(
                ca,
                ((ci + 2) * cell + (cell - rk["w"]) // 2, y_off_b + ri * cell + (cell - rk["h"]) // 2),
            )

    # Extras (mimic_wake_2, arrow_0, ember_dart_0, spore_puff_0) Before | After on right of Section B
    extras = ["mimic_wake_2", "arrow_0", "ember_dart_0", "spore_puff_0"]
    for ei, ek in enumerate(extras):
        re_ = base_frames[ek]["frame"]
        cb_e = base_before.crop((re_["x"], re_["y"], re_["x"] + re_["w"], re_["y"] + re_["h"]))
        ca_e = base_after.crop((re_["x"], re_["y"], re_["x"] + re_["w"], re_["y"] + re_["h"]))
        ox = (cell - re_["w"]) // 2
        oy = (cell - re_["h"]) // 2
        canvas.alpha_composite(cb_e, (9 * cell + ox, y_off_b + ei * cell + oy))
        canvas.alpha_composite(ca_e, (10 * cell + ox, y_off_b + ei * cell + oy))

    # Section C: 6 Themed worlds (Before | After for 7 representative skins)
    y_off_c = (rows_a + 1 + rows_b + 1) * cell
    for wi, wname in enumerate(worlds):
        bg_tile = Image.new("RGBA", (grid_w, cell), floor_bg[wname])
        canvas.paste(bg_tile, (0, y_off_c + wi * cell))
        for si, s in enumerate(sample_skins):
            r = themed_frames[f"{wname}_{s}_idle_0"]["frame"]
            cb = themed_before.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
            ca = themed_after.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
            ox = (cell - r["w"]) // 2
            oy = (cell - r["h"]) // 2
            canvas.alpha_composite(cb, (si * 2 * cell + ox, y_off_c + wi * cell + oy))
            canvas.alpha_composite(ca, ((si * 2 + 1) * cell + ox, y_off_c + wi * cell + oy))

    zoomed = canvas.resize((grid_w * 4, grid_h * 4), Image.NEAREST)
    draw = ImageDraw.Draw(zoomed)
    # Subtle dividers between Before/After pairs in Section A and C
    for idx in range(15):
        row = idx // 5
        col = (idx % 5) * 2
        x_mid = (col + 1) * cell * 4
        draw.line([(x_mid, row * cell * 4), (x_mid, (row + 1) * cell * 4 - 1)], fill=(90, 75, 110, 140), width=1)
        x_end = (col + 2) * cell * 4 - 1
        draw.line([(x_end, row * cell * 4), (x_end, (row + 1) * cell * 4 - 1)], fill=(150, 130, 175, 200), width=2)

    zoomed.save(SCRATCH_PREVIEW)


def main() -> None:
    base_src = load_baseline_image(BASE_PNG, "#14131a")
    themed_src = load_baseline_image(THEMED_PNG, "#05060f")

    base_out, base_frames = process_atlas(base_src, BASE_JSON, BASE_PNG, themed=False)
    themed_out, themed_frames = process_atlas(themed_src, THEMED_JSON, THEMED_PNG, themed=True)

    build_preview(base_src, base_out, base_frames, themed_src, themed_out, themed_frames)
    print(f"Restyled {BASE_PNG} ({len(base_frames)} frames) and {THEMED_PNG} ({len(themed_frames)} frames)")
    print(f"Saved 4x preview to {SCRATCH_PREVIEW}")


if __name__ == "__main__":
    main()
