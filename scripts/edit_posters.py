#!/usr/bin/env python3
"""Write anime-edits/posters/: the edit's own poster, one made from its logo or banner, or else the
show's poster with the edit's name on it, as many edits share one.

Run it after adding an edit to READY, ART or POSTERS, then scripts/anime_edits.py. Needs Nix, for ImageMagick and the font:
nix shell nixpkgs#imagemagick -c python3 -I scripts/edit_posters.py
"""

import hashlib
import io
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "anime-edits" / "posters"
ONE_PACE = "https://cdn.jsdelivr.net/gh/6ip/onepace-assets-prm@main/public/poster.jpg"
METAHUB = "https://images.metahub.space/poster/medium/{}/img"
GUIDE, EDIT = "#f5b301", "#ff5a4f"

CLOVER_SHEET = "https://docs.google.com/spreadsheets/d/1e7wgCg3vmj5NYSpe0zU7IINaTPAw898aahlGJAmCI28/export?format=xlsx"
CONCENTRATED = "https://vexxxel.github.io/Concentrated_Bleach/images/"

# id in its addon -> poster made for the edit, with its MD5 if it's inside a sheet, which renames its images
READY = {
    "narutoresealed": (CONCENTRATED + "Naruto-Resealed.webp", None),
    "concentratedbleach": (CONCENTRATED + "image.png", None),
    "blackcloverpace": (CLOVER_SHEET, "cc769bb61fc532a859c7f93f4c8e10ee"),
}
# id in its addon -> images, and how ImageMagick makes a poster of them
ART = {
    # Its banner on Nyaa, with the logo moved under Goku
    "dragonballrecut": (
        ["http://i.imgur.com/vvzD4LD.png"],
        "-size 500x750 xc:#00aeef ( {0} -crop 500x450+0+0 +repage ) -geometry +0+70 -composite ( {0} -crop 590x215+505+120 +repage -resize 480x ) -geometry +10+535 -composite",
    ),
    # Its logo, on the show's poster without the show's logo
    "dragonballzrecut": (
        [METAHUB.format("tt0214341"), "https://i.imgur.com/TONnXtx.png"],
        "( {0} -resize 500x750! -crop 500x640+0+110 +repage -background #0b0b0f -gravity north -extent 500x750 ) ( -size 500x150 gradient:#0b0b0f00-#0b0b0f ) -gravity northwest -geometry +0+400 -composite -fill #0b0b0f -draw @PANEL ( {1} -trim +repage -resize 450x ) -geometry +25+570 -composite",
    ),
    # Its banner on the Internet Archive: the two flying over the logo
    "dragonballkaizcut": (
        ["https://archive.org/download/dragon-ball-kai-z-cut_ATOMIC_Kai/Banner.png"],
        "( {0} -crop 1090x950+1230+225 +repage -resize 500x436! ) -gravity north -background #0b0b0f -extent 500x750 -gravity northwest ( {0} -crop 960x655+215+435 +repage -resize 500x341! ( -size 500x24 gradient:black-white -size 500x317 xc:white -append ) -alpha off -compose CopyOpacity -composite ) -compose over -gravity northwest -geometry +0+409 -composite",
    ),
}
# id in its addon -> (poster of the show, name in lines, small text, colour)
POSTERS = {
    "opguide": (ONE_PACE, "One Pace", "WATCH GUIDE", GUIDE),
    "funpace": (ONE_PACE, "Fun Pace", "FILLER ARCS", EDIT),
    "narutoguide": (METAHUB.format("tt0409591"), "Naruto", "WATCH GUIDE", GUIDE),
    "narutorecut": (METAHUB.format("tt0988824"), "NaruCannon\nRecut", "FAN EDIT", EDIT),
    "bleachguide": (METAHUB.format("tt0434665"), "Bleach", "WATCH GUIDE", GUIDE),
    "hollowedbleach": (METAHUB.format("tt0434665"), "Hollowed\nBleach", "FAN EDIT", EDIT),
    "dragonballguide": (METAHUB.format("tt0088509"), "Dragon Ball", "WATCH GUIDE", GUIDE),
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

        def shape(name, text):
            file = Path(folder) / name
            file.write_text(text)
            return f"@{file}"

        def compose(item):
            name, (images, recipe) = item
            shapes = {"@PANEL": shape("panel", "rectangle 0,549 500,750")}
            command = [shapes.get(a) or a.format(*(art[i] for i in images)) for a in recipe.split()]
            subprocess.run(["magick", *command, "-strip", "-quality", "88", OUT / f"{name}.jpg"], check=True)

        def copy(item):
            name, (url, inside) = item
            file = art[url]
            if inside:
                file = Path(folder) / name
                sheet = zipfile.ZipFile(io.BytesIO(art[url].read_bytes()))
                images = {hashlib.md5(data).hexdigest(): data for data in (sheet.read(n) for n in sheet.namelist() if "/media/" in n)}
                file.write_bytes(images[inside])
            subprocess.run(["magick", file, "-resize", "500x750^", "-gravity", "center", "-extent", "500x750", "-strip", "-quality", "88", OUT / f"{name}.jpg"], check=True)

        with ThreadPoolExecutor(4) as pool:
            urls = {p[0] for p in [*POSTERS.values(), *READY.values()]} | {u for images, _ in ART.values() for u in images}
            art = dict(pool.map(fetch, urls))
            for make, edits in ((draw, POSTERS), (compose, ART), (copy, READY)):
                list(pool.map(make, ((k, v) for k, v in edits.items() if k in (sys.argv[1:] or edits))))


if __name__ == "__main__":
    main()
