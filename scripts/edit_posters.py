#!/usr/bin/env python3
"""Write anime-edits/posters/: the show's poster with the edit's name on it, as many edits share one.

Run it after adding an edit to POSTERS, then scripts/anime_edits.py. Needs Nix, for ImageMagick and the font:
nix shell nixpkgs#imagemagick -c python3 -I scripts/edit_posters.py
"""

import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "anime-edits" / "posters"
ONE_PACE = "https://cdn.jsdelivr.net/gh/6ip/onepace-assets-prm@main/public/poster.jpg"
METAHUB = "https://images.metahub.space/poster/medium/{}/img"
GUIDE, EDIT = "#f5b301", "#ff5a4f"

# id in its addon -> (poster of the show, name in lines, small text, colour)
POSTERS = {
    "opguide": (ONE_PACE, "One Pace", "WATCH GUIDE", GUIDE),
    "funpace": (ONE_PACE, "Fun Pace", "FILLER ARCS", EDIT),
    "narutoguide": (METAHUB.format("tt0409591"), "Naruto", "WATCH GUIDE", GUIDE),
    "narutoresealed": (METAHUB.format("tt0409591"), "Naruto\nResealed", "FAN EDIT", EDIT),
    "narutorecut": (METAHUB.format("tt0988824"), "NaruCannon\nRecut", "FAN EDIT", EDIT),
    "bleachguide": (METAHUB.format("tt0434665"), "Bleach", "WATCH GUIDE", GUIDE),
    "concentratedbleach": (METAHUB.format("tt0434665"), "Concentrated\nBleach", "FAN EDIT", EDIT),
    "hollowedbleach": (METAHUB.format("tt0434665"), "Hollowed\nBleach", "FAN EDIT", EDIT),
    "dragonballguide": (METAHUB.format("tt0088509"), "Dragon Ball", "WATCH GUIDE", GUIDE),
    "dragonballrecut": (METAHUB.format("tt0088509"), "Dragon Ball\nRecut", "FAN EDIT", EDIT),
    "dragonballzrecut": (METAHUB.format("tt0214341"), "Dragon Ball Z\nRecut", "FAN EDIT", EDIT),
    "dragonballkaizcut": (METAHUB.format("tt1409055"), "Dragon Ball\nKai Z-Cut", "FAN EDIT", EDIT),
    "blackcloverpace": (METAHUB.format("tt7441658"), "Black Clover\nPace", "FAN EDIT", EDIT),
    "berserkkai": (METAHUB.format("tt0318871"), "Berserk\nKai", "FAN EDIT", EDIT),
}


def font():
    packages = subprocess.run(["nix", "build", "--no-link", "--print-out-paths", "nixpkgs#montserrat"], capture_output=True, text=True, check=True).stdout
    return next(Path(packages.split()[0]).rglob("Montserrat-ExtraBold.*tf"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    black = font()
    with tempfile.TemporaryDirectory() as folder:

        def fetch(url):
            file = Path(folder) / str(abs(hash(url)))
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            file.write_bytes(urllib.request.urlopen(request, timeout=30).read())
            return url, file

        def draw(item):
            name, (url, title, small, colour) = item
            lines = title.count("\n") + 1
            size = min(84, int(690 / max(map(len, title.split("\n")))))
            # The panel covers the show's own logo, which most posters have there
            top = 712 - int(lines * size * 0.98)
            panel = min(top - 74, 545)
            subprocess.run(
                ["magick", art[url], "-resize", "500x750^", "-gravity", "north", "-extent", "500x750"]
                + ["(", "-size", "500x120", "gradient:#0b0b0f00-#0b0b0f", ")", "-geometry", f"+0+{panel - 120}", "-composite"]
                + ["-gravity", "northwest", "-fill", "#0b0b0f", "-draw", f"rectangle 0,{panel} 500,750"]
                + ["-fill", colour, "-draw", f"roundrectangle 30,{top - 58} {54 + len(small) * 17},{top - 20} 8,8"]
                + ["-font", black, "-fill", "#0b0b0f", "-pointsize", "22", "-kerning", "1.5", "-annotate", f"+42+{top - 46}", small]
                + ["-fill", "white", "-pointsize", str(size), "-kerning", "-1", "-interline-spacing", str(-int(size * 0.24)), "-annotate", f"+28+{top - 8}", title]
                + ["-strip", "-quality", "88", OUT / f"{name}.jpg"],
                check=True,
            )

        with ThreadPoolExecutor(4) as pool:
            art = dict(pool.map(fetch, {p[0] for p in POSTERS.values()}))
            wanted = sys.argv[1:] or POSTERS
            list(pool.map(draw, ((k, POSTERS[k]) for k in wanted)))


if __name__ == "__main__":
    main()
