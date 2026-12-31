#!/usr/bin/env python3
"""Draw the icon of the Anime Edits addon from the posters, in their style. Needs Nix, for ImageMagick and the font:
nix shell nixpkgs#imagemagick -c python3 -I scripts/edit_icon.py ../anime-edits-addon/icon.png
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edit_posters import OUT, font  # noqa: E402

# poster, middle of the face, and how much of the poster's width to show
FACES = [("narutoguide", 232, 318, 205), ("dragonballguide", 322, 345, 330), ("concentratedbleach", 212, 220, 250)]
SIZE, TALL, SLANT, GAP = 1024, 700, 130, 16


def main():
    wide = (SIZE + SLANT) / len(FACES)
    command = ["magick", "-size", f"{SIZE}x{SIZE}", "xc:#0b0b0f"]
    for n, (poster, x, y, part) in enumerate(FACES):
        left = n * wide - SLANT
        box = int(wide + SLANT)
        scale = box / part
        high = int(TALL / scale)
        # The middle of a slanted panel is the middle of its box
        command += ["(", OUT / f"{poster}.jpg", "-crop", f"{part}x{high}+{x - part // 2}+{max(0, y - high // 2)}", "+repage"]
        command += ["-resize", f"{box}x{TALL}!", "-unsharp", "0x1.5"]
        shape = f"polygon {SLANT + GAP / 2},0 {box - GAP / 2},0 {box - SLANT - GAP / 2},{TALL} {GAP / 2},{TALL}"
        command += ["(", "-size", f"{box}x{TALL}", "xc:black", "-fill", "white", "-draw", shape, ")", "-alpha", "off", "-compose", "CopyOpacity", "-composite", ")"]
        command += ["-compose", "Over", "-geometry", f"{int(left):+d}+0", "-composite"]
    command += ["(", "-size", f"{SIZE}x260", "gradient:#0b0b0f00-#0b0b0f", ")", "-geometry", f"+0+{TALL - 258}", "-composite"]
    black = font()
    command += ["-fill", "#ff5a4f", "-draw", "roundrectangle 78,596 356,678 20,20"]
    command += ["-font", black, "-fill", "#0b0b0f", "-pointsize", "60", "-kerning", "4", "-gravity", "northwest", "-annotate", "+100+614", "ANIME"]
    command += ["-fill", "white", "-pointsize", "280", "-kerning", "-8", "-annotate", "+66+690", "Edits"]
    mask = ["(", "-size", f"{SIZE}x{SIZE}", "xc:black", "-fill", "white", "-draw", f"roundrectangle 0,0 {SIZE - 1},{SIZE - 1} 224,224", ")"]
    command += [*mask, "-alpha", "off", "-compose", "CopyOpacity", "-composite", "-resize", "512x512", "-strip", sys.argv[1]]
    subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
