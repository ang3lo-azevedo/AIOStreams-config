#!/usr/bin/env python3
"""Write anime-edits/posters/: the edit's own poster, one made from its logo or banner, or else the
show's poster with the edit's name on it, as many edits share one. The posters of the seasons, from the
edits' sheets, go in posters/seasons/; the addons find them there by the arc's name.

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
NARUCANNON_SHEET = "https://docs.google.com/spreadsheets/d/1_oOiH5PpxXkjzI5hr3Y1me1jP8tzgiuenajIH6cjs_E/export?format=xlsx"
CONCENTRATED = "https://vexxxel.github.io/Concentrated_Bleach/images/"

# id in its addon -> poster made for the edit, with its MD5 if it's inside a sheet, which renames its images
READY = {
    "narutoresealed": (CONCENTRATED + "Naruto-Resealed.webp", None),
    "concentratedbleach": (CONCENTRATED + "image.png", None),
    "blackcloverpace": (CLOVER_SHEET, "cc769bb61fc532a859c7f93f4c8e10ee"),
}
# id in its addon -> its sheet, and the MD5 of each arc's image there
SEASONS = {
    "blackcloverpace": (CLOVER_SHEET, {
        "magic_knights_entrance": "3b27430987df47fe3b985d9778e25fbd",
        "dungeon_exploration": "ccdb69efdd238603d8fcc26b7be976cc",
        "royal_capital_assault": "e816935f4770ed3536f08c46b42776ee",
        "eye_of_the_midnight_sun_encounter": "2f494bd35a548da8a73806b1ba738624",
        "seabed_temple": "3ee27e1db9e2eb73f26a3f64958e9db8",
        "witches_forest": "71216344579dae92bac762e0ddce9be7",
        "royal_knights": "679de04acc362494197b8532c88a4c9a",
        "elf_reincarnation": "8c885cd59165a53565b3d215db1402b4",
        "heart_kingdom_joint_struggle": "511a7f2f31912890ac6208b9abb08ee1",
        "spade_kingdom_raid": "e191bd5cb22e89dca1a8e1da4396bb0d",
    }),
    "narutorecut": (NARUCANNON_SHEET, {
        "land_of_waves": "fffb37bb53c840c2acd9fec8886672bf",
        "chunin_exams": "12e80b18272f914e25b351a745dadbb5",
        "search_for_tsunade": "9abcc89a377516f0a4116eae4561a1bf",
        "sasuke_retrieval_mission": "a7d7e8f073a65de74b4432697e379cf7",
        "kakashi_chronicles": "2a7b48bf49d03d08eb055fce869c958c",
        "kazekage_rescue_mission": "deeb114c2c405675182e441a21718e51",
        "tenchi_bridge_mission": "0bb8fb851f21a1d4ab4d1f792dec1c7e",
        "akatsuki_suppression_mission": "23796b34689fb3c7e911c30d349ee6b8",
        "itachi_pursuit_mission": "e0288779a7688e8bb02b18f8b74e9581",
        "pains_assault": "118b0d74b9ed98caff6b8affa3ef2606",
        "five_kage_summit": "5a0b791fddfe1d4ffdc0e9231880a0d8",
        "fourth_great_ninja_war": "669b6cf4586cab552ee3a806b8eec167",
        "sarada_uchiha": "9303a001c321b01989dff71c905ccbff",
    }),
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

        def inside_sheet(url):
            sheet = zipfile.ZipFile(io.BytesIO(art[url].read_bytes()))
            return {hashlib.md5(data).hexdigest(): data for data in (sheet.read(n) for n in sheet.namelist() if "/media/" in n)}

        def seasons(item):
            name, (url, arcs) = item
            images = inside_sheet(url)
            (OUT / "seasons" / name).mkdir(parents=True, exist_ok=True)
            for arc, inside in arcs.items():
                command = ["magick", "-", "-resize", "500x750", "-background", "white", "-gravity", "center", "-extent", "500x750"]
                subprocess.run([*command, "-strip", "-quality", "88", OUT / "seasons" / name / f"{arc}.jpg"], input=images[inside], check=True)

        def copy(item):
            name, (url, inside) = item
            file = art[url]
            if inside:
                file = Path(folder) / name
                file.write_bytes(inside_sheet(url)[inside])
            subprocess.run(["magick", file, "-resize", "500x750^", "-gravity", "center", "-extent", "500x750", "-strip", "-quality", "88", OUT / f"{name}.jpg"], check=True)

        with ThreadPoolExecutor(4) as pool:
            urls = {p[0] for p in [*POSTERS.values(), *READY.values(), *SEASONS.values()]} | {u for images, _ in ART.values() for u in images}
            art = dict(pool.map(fetch, urls))
            for make, edits in ((draw, POSTERS), (compose, ART), (copy, READY), (seasons, SEASONS)):
                list(pool.map(make, ((k, v) for k, v in edits.items() if k in (sys.argv[1:] or edits))))


if __name__ == "__main__":
    main()
