#!/usr/bin/env python3
"""Write anime-edits/posters/: the edit's own poster, one made from its logo or banner, or else the
show's poster with the edit's name on it, as many edits share one. The posters of the seasons go in
posters/seasons/, where the addons find them by the arc's name: from the edits' sheets, covers, or made from scenes.

Run it after adding an edit to READY, ART or POSTERS, then row.py in anime-edits-addon. Needs Nix, for ImageMagick and the font:
nix shell nixpkgs#imagemagick -c python3 -I scripts/edit_posters.py
"""

import hashlib
import html
import io
import json
import re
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
YUYU_SHEET = "https://docs.google.com/spreadsheets/d/11m6y0ykpXkUkm4uqsGKKsxlafZnB1fcOfascTybTH7w/export?format=xlsx"
# Its images have no fixed addresses, so they go by their place on the page
BORUCUT = "https://sites.google.com/view/borucut/borucut"
BORUCUT_LOGO, BORUCUT_BANNER = f"{BORUCUT}#0", f"{BORUCUT}#1"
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
    "yuyuhakushopace": (YUYU_SHEET, {
        "spirit_detective": "83ea914904a6822a3e526e7a9835c4bc",
        "dark_tournament": "df0bbc396132dcb9a1ba08409f102161",
        "chapter_black": "83af4a7515b70c59842cf8864a633d92",
        "three_kings": "584477850afcb98faf904712962b65a9",
        "ovas": "0e2bec3c688b94631aa338114cc3dba2",
    }),
}
DBR_SHEET = "https://docs.google.com/spreadsheets/d/1zgU-8g85YH4Ml4YQNESm0D_oZzbMbgn5SiEDRC5_YDw/export?format=xlsx"
DBZ_SHEET = "https://docs.google.com/spreadsheets/d/1YLHNitsS3GD5rJ2L8ZF-EAm-wZBFApwO6Nr_NMTyWCM/export?format=xlsx"
DB_GUIDE = "https://docs.google.com/presentation/d/1MA7D7__nBUQACGhTJuYrzKK4b6B_Y_R07n2BeoGVy7U/export/pptx"
SEASONS["dragonballrecut"] = (DBR_SHEET, {"son_goku_saga": "e5a1f482003365d1539e3ac7fce6c82f"})
# folder/arc -> a cover for it, where the edit's sheet has none
MANGA = "https://uploads.mangadex.org/covers/"
COVERS = {
    "bleach/substitute_soul_reaper": MANGA + "239d6260-d71f-43b0-afff-074e3619e3de/3cbb1b1c-6630-4971-b2b1-e24e6cbf4f40.jpg",
    "bleach/soul_society": CONCENTRATED + "bleach_soul_society2.webp",
    "bleach/arrancar": CONCENTRATED + "hueco_mundo.webp",
    "bleach/the_lost_agent": CONCENTRATED + "The_Lost_Agent.jpg",
    "dragonballrecut/red_ribbon_saga": MANGA + "40bc649f-7b49-4645-859e-6cd94136e722/55425bfb-b978-473b-99b2-aa8306abbcc4.jpg",
    "dragonballrecut/piccolo_saga": MANGA + "40bc649f-7b49-4645-859e-6cd94136e722/ed0c980c-cc05-453a-b4ef-e84b5d8d8465.jpg",
    "berserkkai/the_golden_age_saga": MANGA + "801513ba-a712-498c-8f57-cae55b38cc92/fdca00ea-d95b-45f7-86bb-1ed502430c2f.jpg",
    "berserkkai/hundred_year_war_saga": MANGA + "801513ba-a712-498c-8f57-cae55b38cc92/7b4ce148-e8be-48fc-b0e2-4bc7964c3982.jpg",
    "berserkkai/the_eclipse_saga": MANGA + "801513ba-a712-498c-8f57-cae55b38cc92/fa1054c3-d0db-4c41-b7f5-79b240473b7b.jpg",
    "borucut/versus_momoshiki": MANGA + "46e530ce-0766-4cbd-b005-5e6fb0ba5e71/a8ce3664-93cb-478d-8782-b65fdc5c5bf3.jpg",
    "borucut/mujina_bandits": MANGA + "46e530ce-0766-4cbd-b005-5e6fb0ba5e71/deffdd18-b195-4452-9e6c-1fc434263d30.jpg",
    "borucut/ao": MANGA + "46e530ce-0766-4cbd-b005-5e6fb0ba5e71/f094c4d2-8172-4243-b1f0-ff9c4ec2aab4.jpg",
    "borucut/kawaki": MANGA + "46e530ce-0766-4cbd-b005-5e6fb0ba5e71/0ebf42b4-4e86-416c-8fb4-f7112d5b25b1.jpg",
    "borucut/code_assault": MANGA + "46e530ce-0766-4cbd-b005-5e6fb0ba5e71/a5d2cf85-44d0-4845-9f01-1eabd1f8c6fc.jpg",
    # One Piece Log's own poster
    "opguide/fish_man_island_log": METAHUB.format("tt33992229"),
    "fistrecut/part_1": MANGA + "75251a47-952c-4e38-b1c6-3572b9bfd481/4e4980c9-f07e-4d94-9f99-2104010906ef.jpg",
    "fistrecut/part_2": MANGA + "75251a47-952c-4e38-b1c6-3572b9bfd481/1cd5320b-a90c-40a5-8b02-acd3aaedaf39.jpg",
    "fistrecut/part_3": MANGA + "75251a47-952c-4e38-b1c6-3572b9bfd481/dc0524d8-7ff4-4d75-8d53-b58a5a1e1ef4.jpg",
    "fistrecut/part_4": MANGA + "75251a47-952c-4e38-b1c6-3572b9bfd481/f5a4dc79-da07-4ccd-8788-51253e3197e6.jpg",
}
# folder/arc -> MD5 of a character in Dragon Ball Z Recut's sheet, and the colours behind; under the edit's logo
SAGAS = {
    "dragonballzrecut/saiyan_saga": ("04d94cf1a6ea79d37a12b61d931a4729", "#ffb347", "#a83200"),
    "dragonballzrecut/freeza_saga": ("b0b62b503ff452dcc963623a12b19184", "#c9a2ff", "#3b1477"),
    "dragonballzrecut/cell_saga": ("b8154488c58f70c44d608985e4fd455a", "#c8f26b", "#1f5a17"),
    "dragonballzrecut/buu_saga": ("6fda8f7b979200ba482211996d3a7303", "#ffd1ea", "#a32672"),
    "dragonballkaizcut/saiyan_saga": ("e8a438c8fe48898cd9ed9fce9cfbfbeb", "#ffb347", "#a83200"),
    "dragonballkaizcut/freeza_saga": ("db8ebfe05441a0c8ce5293a1fdb0400e", "#c9a2ff", "#3b1477"),
    "dragonballkaizcut/cell_saga": ("f5178561ed85e1a272ce8250fb553d9b", "#c8f26b", "#1f5a17"),
    "dragonballkaizcut/buu_saga": ("42bf3c3fd2bc72fa519ccd0398ebc7c8", "#ffd1ea", "#a32672"),
}
Z_LOGO, KAI_LOGO = "https://i.imgur.com/TONnXtx.png", "69f2cb3849fed025cd9fa4100b6090f6"
# Fun Pace's arcs have no artwork: One Piece episode with a scene of the arc, where to cut it (0 left - 1 right), name in lines
ONE_PIECE = "https://api.tvmaze.com/shows/1505/episodes"
SCENES = {
    "funpace/best_cook_of_the_east_blue": (51, 1, "Best Cook of\nthe East Blue"),
    "funpace/warship_island": (54, 0.2, "Warship\nIsland"),
    "funpace/nanohana_sandora_desert": (102, 1, "Nanohana &\nSandora Desert"),
    "funpace/straw_hats_daily": (131, 0.8, "Straw Hats\nDaily"),
    "funpace/goat_island": (138, 0.2, "Goat\nIsland"),
    "funpace/rainbow_mist": (143, 0.5, "Rainbow\nMist"),
    "funpace/marine_base_g_8": (198, 0.8, "Marine Base\nG-8"),
    "funpace/oceans_dream": (220, 0.5, "Ocean's\nDream"),
    "funpace/foxys_return": (226, 0.8, "Foxy's\nReturn"),
    "funpace/before_the_voyage": (317, 0.8, "Before the\nVoyage"),
    "funpace/ice_hunters": (335, 0.6, "Ice\nHunters"),
    "funpace/spa_island_vacation": (382, 0.5, "Spa Island\nVacation!"),
    "funpace/brooks_struggle": (384, 0.8, "Brook's\nStruggle"),
    "funpace/little_east_blue": (428, 1, "Little\nEast Blue"),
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
    # Its site's banner, from Boruto on, over its logo
    "borucut": (
        [BORUCUT_LOGO, BORUCUT_BANNER],
        "( {1} -crop 678x800+1098+0 +repage -resize 500x590! -background #0b0b0f -gravity north -extent 500x750 ) ( -size 500x150 gradient:#0b0b0f00-#0b0b0f ) -gravity northwest -geometry +0+441 -composite ( {0} -trim +repage -resize 440x ) -geometry +30+606 -composite",
    ),
}
# id in its addon -> (poster of the show, name in lines, small text, colour)
POSTERS = {
    "opguide": (ONE_PACE, "One Pace", "WATCH GUIDE", GUIDE),
    "funpace": (ONE_PACE, "Fun Pace", "FAN EDIT", EDIT),
    "narutoguide": (METAHUB.format("tt0409591"), "Naruto", "WATCH GUIDE", GUIDE),
    "narutorecut": (METAHUB.format("tt0988824"), "NaruCannon\nRecut", "FAN EDIT", EDIT),
    "bleachguide": (METAHUB.format("tt0434665"), "Bleach", "WATCH GUIDE", GUIDE),
    "hollowedbleach": (METAHUB.format("tt0434665"), "Hollowed\nBleach", "FAN EDIT", EDIT),
    "dragonballguide": (METAHUB.format("tt0088509"), "Dragon Ball", "WATCH GUIDE", GUIDE),
    "berserkguide": (METAHUB.format("tt0318871"), "Berserk", "WATCH GUIDE", GUIDE),
    # The guide's seasons when you watch another version than One Pace, with a scene of it
    "seasons/opguide/g8_original": ("https://static.tvmaze.com/uploads/images/original_untouched/294/735122.jpg", "G-8", "ORIGINAL ANIME", GUIDE, 0.8),
    "seasons/opguide/straw_hats_original": ("https://static.tvmaze.com/uploads/images/original_untouched/294/735971.jpg", "Adventures of\nthe Straw Hats", "ORIGINAL ANIME", GUIDE, 0.45),
    "seasons/opguide/brooks_struggle_original": ("https://static.tvmaze.com/uploads/images/original_untouched/294/735890.jpg", "Brook's\nStruggle", "ORIGINAL ANIME", GUIDE, 0.8),
    # And its specials and filler outside the arcs
    "seasons/opguide/post_alabasta": ("https://static.tvmaze.com/uploads/images/original_untouched/293/734845.jpg", "Post-Alabasta\nCrew Episodes", "ORIGINAL ANIME", GUIDE, 0.8),
    "seasons/opguide/zs_ambition": ("https://static.tvmaze.com/uploads/images/original_untouched/295/739395.jpg", "Z's\nAmbition", "ORIGINAL ANIME", GUIDE, 0.4),
    "seasons/opguide/utas_past": ("https://static.tvmaze.com/uploads/images/original_untouched/419/1048838.jpg", "Uta's\nPast", "ORIGINAL ANIME", GUIDE, 0.05),
    "seasons/opguide/straw_hat_theatre": ("https://cdn.jsdelivr.net/gh/6ip/onepace-assets-prm@b10acc2fdd/public/thumbnails/specials/pp_special_straw.jpg", "Straw Hat\nTheatre", "SPECIAL", GUIDE, 0.5),
    "seasons/opguide/wapols_hurrah": ("https://cdn.jsdelivr.net/gh/6ip/onepace-assets-prm@b10acc2fdd/public/thumbnails/specials/pp_special_wapol.jpg", "Wapol's\nOmnivorous\nHurrah", "SPECIAL", GUIDE, 0.4),
    "seasons/opguide/strong_world_episode_0": ("https://image.tmdb.org/t/p/original/1oaRUHv1zX4mZNX1zq4NcHIg50m.jpg", "Strong World\nEpisode 0", "SPECIAL", GUIDE, 0.5),
    "seasons/opguide/romance_dawn_v2": ("https://cdn.jsdelivr.net/gh/6ip/onepace-assets-prm@b10acc2fdd/public/thumbnails/specials/pp_special_RO.jpg", "Romance\nDawn v2", "SPECIAL", GUIDE, 0.1),
    # A fan animation, with its first episode's picture
    "seasons/berserkguide/the_dark_age": ("https://i.ytimg.com/vi/mkTZrt7xgrU/maxresdefault.jpg", "The Dark\nAge", "FAN ANIMATION", EDIT, 0),
    "berserkkai": (METAHUB.format("tt0318871"), "Berserk\nKai", "FAN EDIT", EDIT),
    "yuyuhakushopace": (METAHUB.format("tt0185133"), "Yu Yu Hakusho\nPace", "FAN EDIT", EDIT),
    "unpadunluck": (METAHUB.format("tt21927720"), "Unpad\nUndead Unluck", "FAN EDIT", EDIT),
    "fistrecut": (METAHUB.format("tt0091211"), "Fist of the\nNorth Star\nRecut", "FAN EDIT", EDIT),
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
            if url.startswith(BORUCUT + "#"):
                page, place = url.split("#")
                images = re.findall(r"https://sites\.google\.com/sitesv-images-rt/[\w=-]+", html.unescape(fetch(page + "?")[1].read_text()))
                file.write_bytes(fetch(list(dict.fromkeys(images))[int(place)])[1].read_bytes())
                return url, file
            # MangaDex refuses scripts that say they are a browser
            request = urllib.request.Request(url, headers={"User-Agent": "edit-posters/1.0" if url.startswith(MANGA) else "Mozilla/5.0"})
            file.write_bytes(urllib.request.urlopen(request, timeout=30).read())
            return url, file

        def draw(item):
            name, (url, title, small, colour, *cut) = item
            (OUT / name).parent.mkdir(parents=True, exist_ok=True)
            lines = title.count("\n") + 1
            size = min(84, int(690 / max(map(len, title.split("\n")))))
            # The panel covers the show's own logo, which most posters have there
            top = 712 - int(lines * size * 0.98)
            panel = min(top - 74, 545)
            subprocess.run(
                ["magick", art[url]]
                + (["-resize", "x590", "-gravity", "northwest", "-crop", f"500x590+{int(cut[0] * 548)}+0", "+repage", "-background", "#0b0b0f", "-extent", "500x750"] if cut else ["-resize", "500x750^", "-gravity", "north", "-extent", "500x750"])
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

        def cover(item):
            name, url = item
            (OUT / "seasons" / name).parent.mkdir(parents=True, exist_ok=True)
            # Covers are cut a little to fill the poster; others get white sides
            shape = subprocess.run(["magick", "identify", "-format", "%[fx:w/h]", art[url]], capture_output=True, text=True, check=True).stdout
            fill = "^" if 0.65 < float(shape) < 0.72 else ""
            subprocess.run(["magick", art[url], "-resize", f"500x750{fill}", "-background", "white", "-gravity", "center", "-extent", "500x750", "-strip", "-quality", "88", OUT / "seasons" / f"{name}.jpg"], check=True)

        def saga(item):
            name, (character, light, dark) = item
            (OUT / "seasons" / name).parent.mkdir(parents=True, exist_ok=True)
            who, logo = Path(folder) / name.replace("/", "-"), art[Z_LOGO]
            who.write_bytes(inside_sheet(DBZ_SHEET)[character])
            if name.startswith("dragonballkaizcut"):
                logo = Path(folder) / f"{who.name}-logo"
                logo.write_bytes(inside_sheet(DB_GUIDE)[KAI_LOGO])
            subprocess.run(
                ["magick", "-size", "500x750", f"radial-gradient:{light}-{dark}"]
                + ["(", who, "-trim", "+repage", "-resize", "470x550", ")", "-gravity", "south", "-geometry", "+0+16", "-composite"]
                + ["(", logo, "-trim", "+repage", "-resize", "440x155", ")", "-gravity", "north", "-geometry", "+0+18", "-composite"]
                + ["-strip", "-quality", "88", OUT / "seasons" / f"{name}.jpg"],
                check=True,
            )

        def scenes(item):
            (OUT / "seasons" / "funpace").mkdir(parents=True, exist_ok=True)
            arc, (_, cut, title) = item
            draw((f"seasons/{arc}", (still[arc], title, "FUN PACE", EDIT, cut)))

        def copy(item):
            name, (url, inside) = item
            file = art[url]
            if inside:
                file = Path(folder) / name
                file.write_bytes(inside_sheet(url)[inside])
            subprocess.run(["magick", file, "-resize", "500x750^", "-gravity", "center", "-extent", "500x750", "-strip", "-quality", "88", OUT / f"{name}.jpg"], check=True)

        with ThreadPoolExecutor(4) as pool:
            episodes = json.loads(fetch(ONE_PIECE)[1].read_bytes())
            still = {arc: episodes[n - 1]["image"]["original"] for arc, (n, _, _) in SCENES.items()}
            urls = {*COVERS.values(), *still.values(), DBZ_SHEET, DB_GUIDE, Z_LOGO} | {p[0] for p in [*POSTERS.values(), *READY.values(), *SEASONS.values()]} | {u for images, _ in ART.values() for u in images}
            art = dict(pool.map(fetch, urls))
            for make, edits in ((draw, POSTERS), (compose, ART), (copy, READY), (seasons, SEASONS), (cover, COVERS), (saga, SAGAS), (scenes, SCENES)):
                list(pool.map(make, ((k, v) for k, v in edits.items() if not sys.argv[1:] or {*k.split("/")} & {*sys.argv[1:]})))


if __name__ == "__main__":
    main()
