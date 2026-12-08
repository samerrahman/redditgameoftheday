#!/usr/bin/env python3
"""
Prepares Dungeonle's 7 human-composed CC0 Public Domain soundtrack files into
`public/assets/audio/*.mp3`:
  - Uses original source `.ogg`/`.mp3` files
  - Trims leading & trailing dead silence so loops transition seamlessly
  - Loudness-normalizes to -16 LUFS so switching rooms/biomes never jumps volume
  - Encodes compactly at 96 kbps MP3 (44.1 kHz) and generates LICENSE.txt
"""

from __future__ import annotations

import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_OUT = ROOT / "public" / "assets" / "audio"
SCRATCH_AUDIO = Path(
    "/Users/Samer/.gemini/antigravity/brain/681e0dd1-392e-45a9-b08c-5ca9e857fe94/scratch/music-audition/audio"
)
FFMPEG = "/opt/homebrew/bin/ffmpeg"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

TRACKS = [
    {
        "out": "title_ending.mp3",
        "local": SCRATCH_AUDIO / "junkala_action_ending.mp3",
        "url": "https://opengameart.org/sites/default/files/ending.mp3",
        "title": "Ending (5 Chiptunes - Action)",
        "author": "Juhani Junkala (SubspaceAudio)",
        "page": "https://opengameart.org/content/5-chiptunes-action",
        "role": "Title / Start Screen",
    },
    {
        "out": "dungeon_keep.mp3",
        "local": SCRATCH_AUDIO / "slimeking_beta.mp3",
        "url": "https://opengameart.org/sites/default/files/BGM_Beta.mp3",
        "title": "BGM_Beta (The Slimeking's Tower OST)",
        "author": "looneybits",
        "page": "https://opengameart.org/content/the-slimekings-tower-ost-retro-like",
        "role": "Keep (Dungeon Stage)",
    },
    {
        "out": "boss_theme.mp3",
        "local": None,
        "url": "https://opengameart.org/sites/default/files/Boss.ogg",
        "title": "Boss (NES Shooter Music)",
        "author": "Chris_M_The_Gamer",
        "page": "https://opengameart.org/content/nes-shooter-music-5-tracks-3-jingles",
        "role": "Boss Battles",
    },
    {
        "out": "biome_tech.mp3",
        "local": None,
        "url": "https://opengameart.org/sites/default/files/Mars.ogg",
        "title": "Mars (NES Shooter Music)",
        "author": "Chris_M_The_Gamer",
        "page": "https://opengameart.org/content/nes-shooter-music-5-tracks-3-jingles",
        "role": "Neon City & Space World",
    },
    {
        "out": "biome_haunted.mp3",
        "local": SCRATCH_AUDIO / "dark_forest_theme.mp3",
        "url": "https://opengameart.org/sites/default/files/GameMusic_ForestTheme_24.mp3",
        "title": "Dark Forest Theme",
        "author": "josepharaoh99",
        "page": "https://opengameart.org/content/dark-forest-theme",
        "role": "Haunted Manor",
    },
    {
        "out": "biome_candy.mp3",
        "local": SCRATCH_AUDIO / "talking_cute_chiptune.mp3",
        "url": "https://opengameart.org/sites/default/files/TalkingCuteChiptune.mp3",
        "title": "Talking Cute (Chiptune)",
        "author": "josepharaoh99",
        "page": "https://opengameart.org/content/talking-cute-chiptune",
        "role": "Candy Land & Coral Reef",
    },
    {
        "out": "biome_sky.mp3",
        "local": None,
        "url": "https://opengameart.org/sites/default/files/Juhani%20Junkala%20%5BChiptune%20Adventures%5D%201.%20Stage%201.ogg",
        "title": "Stage 1 (4 Chiptunes - Adventure)",
        "author": "Juhani Junkala (SubspaceAudio)",
        "page": "https://opengameart.org/content/4-chiptunes-adventure",
        "role": "Sky Kingdom",
    },
]


def fetch_url(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dst.write_bytes(resp.read())


def transcode(src: Path, dst: Path) -> None:
    af = (
        "silenceremove=start_periods=1:start_threshold=-50dB,"
        "areverse,"
        "silenceremove=start_periods=1:start_threshold=-50dB,"
        "areverse,"
        "loudnorm=I=-16:TP=-1.5:LRA=11"
    )
    cmd = [
        FFMPEG,
        "-y",
        "-i",
        str(src),
        "-vn",
        "-af",
        af,
        "-c:a",
        "libmp3lame",
        "-b:a",
        "96k",
        "-ar",
        "44100",
        str(dst),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on {src}:\n{res.stderr}")


def main() -> None:
    AUDIO_OUT.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    lines = [
        "Dungeonle Soundtrack Licenses (All Tracks CC0 1.0 Public Domain)",
        "=" * 64,
        "",
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        for idx, spec in enumerate(TRACKS):
            local: Path | None = spec["local"]
            if local and local.is_file():
                src = local
            else:
                ext = Path(urllib.parse.unquote(spec["url"])).suffix or ".ogg"
                src = tmp / f"src_{idx}{ext}"
                fetch_url(spec["url"], src)

            out_path = AUDIO_OUT / spec["out"]
            transcode(src, out_path)
            data = out_path.read_bytes()
            if len(data) < 20_000:
                raise RuntimeError(f"Output file too small: {out_path} ({len(data)} bytes)")
            total_bytes += len(data)
            kb = round(len(data) / 1024)
            print(f"[OK] {spec['out']:20s} {kb:4d} KB  ({spec['role']})")

            lines.append(f"- File: {spec['out']}")
            lines.append(f"  Title: {spec['title']}")
            lines.append(f"  Author: {spec['author']}")
            lines.append(f"  License: CC0 1.0 Universal (Public Domain)")
            lines.append(f"  Source: {spec['page']}")
            lines.append("")

    (AUDIO_OUT / "LICENSE.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nTotal public/assets/audio/ size: {total_bytes / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    main()
