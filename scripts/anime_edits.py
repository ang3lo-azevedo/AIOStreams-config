#!/usr/bin/env python3
"""Write anime-edits/: a Discover row of fan edits, with each anime in its dropdown.

The films are a row of their own with the same name, as the AIOStreams app shows only movies or only
shows in a row, and its Movies/Shows switch goes to the row of the same name.

It only lists them. Their pages and streams come from their own addons, which have to be in the
same AIOStreams config. Run it after changing EDITS:  python3 -I scripts/anime_edits.py
"""

import json
import shutil
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "anime-edits"
GUIDE = "https://one-pace-guide.nos4a2.workers.dev"
ONE_PACE = "https://cdn.jsdelivr.net/gh/6ip/onepace-assets-prm@main/public"
# Drawn by scripts/edit_posters.py, as the show's own would look the same for several of them
POSTER = "https://raw.githubusercontent.com/ang3lo-azevedo/AIOStreams-config/main/anime-edits/posters/{}.jpg"
METAHUB = "https://images.metahub.space/poster/medium/{}/img"

# anime -> (id in its addon, name, poster, description)
EDITS = {
    "One Piece": [
        ("opguide", "One Pace Viewing Guide", POSTER.format("opguide"), "One Pace, the specials and the filler worth watching, in the best order."),
        ("pp_onepacee", "One Pace", f"{ONE_PACE}/poster.jpg", "One Piece without filler and padding, closer to the manga."),
        ("pp_muhnpace", "Muhn Pace", f"{ONE_PACE}/poster_muhn.jpg", "An alternative cut of One Piece's arcs."),
        ("pp_onipace", "Onigashima Paced", f"{ONE_PACE}/poster_onig.jpg", "A tighter cut of Wano's Onigashima."),
        ("pp_KUMA_SHAVED", "Shaved Egghead & Kuma Cut", f"{ONE_PACE}/poster_shaved.jpg", "A tighter cut of Egghead, and Kuma's story."),
        ("funpace", "Fun Pace", POSTER.format("funpace"), "One Piece's filler arcs, cut to fit between One Pace's."),
    ],
    "Naruto": [
        ("narutoguide", "Naruto Watch Guide", POSTER.format("narutoguide"), "Naruto without filler from start to finish: Naruto Resealed, NaruCannon Recut, The Last, Sarada Uchiha and BoruCut."),
        ("narutoresealed", "Naruto Resealed", POSTER.format("narutoresealed"), "The first arc, Land of Waves, with both audio tracks."),
        ("narutorecut", "NaruCannon Recut", POSTER.format("narutorecut"), "All of Naruto and Shippuden without filler, in regular-length episodes."),
        ("borucut", "BoruCut", POSTER.format("borucut"), "Boruto with only what is in the manga, in Japanese. Three episodes of the last arc are missing for now."),
    ],
    "Bleach": [
        ("bleachguide", "Bleach Watch Guide", POSTER.format("bleachguide"), "Bleach without filler from start to finish: Concentrated Bleach, Hollowed Bleach and Thousand-Year Blood War."),
        ("concentratedbleach", "Concentrated Bleach", POSTER.format("concentratedbleach"), "Bleach closer to the manga, up to the Arrancar arc for now."),
        ("hollowedbleach", "Hollowed Bleach", POSTER.format("hollowedbleach"), "The Arrancar and Lost Agent arcs, with two specials."),
    ],
    "Dragon Ball": [
        ("dragonballguide", "Dragon Ball Watch Guide", POSTER.format("dragonballguide"), "Dragon Ball without filler from start to finish: both Recuts, the TV specials, the films, Super and Daima."),
        ("dragonballrecut", "Dragon Ball Recut", POSTER.format("dragonballrecut"), "The first series, in Japanese and English."),
        ("dragonballzrecut", "Dragon Ball Z Recut", POSTER.format("dragonballzrecut"), "Dragon Ball Z in the manga's order, in Japanese."),
        ("dragonballkaizcut", "Dragon Ball Kai Z-Cut", POSTER.format("dragonballkaizcut"), "Kai's dialogue and pace with Z's picture, for the English dub."),
    ],
    "Black Clover": [
        ("blackcloverpace", "Black Clover Pace", POSTER.format("blackcloverpace"), "Black Clover without filler: the edit up to the Seabed Temple for now, then the original episodes."),
    ],
    "Berserk": [
        ("berserkguide", "Berserk Watch Guide", POSTER.format("berserkguide"), "The 1997 series, then The Dark Age, its fan-animated continuation."),
        ("berserkkai", "Berserk Kai", POSTER.format("berserkkai"), "Berserk closer to the manga, from all its adaptations put together. English dub."),
    ],
    "Yu Yu Hakusho": [
        ("yuyuhakushopace", "Yu Yu Hakusho Pace", POSTER.format("yuyuhakushopace"), "All of Yu Yu Hakusho without filler and padding, with the three OVAs. English dub."),
    ],
    "Undead Unluck": [
        ("unpadunluck", "Unpad Undead Unluck", POSTER.format("unpadunluck"), "Undead Unluck without recaps, repeated scenes and padding, subbed or dubbed."),
    ],
    "Fist of the North Star": [
        ("fistrecut", "Fist of the North Star Recut", POSTER.format("fistrecut"), "The first series without what was not in the manga, 76 episodes instead of 109."),
    ],
}  # fmt: skip
GUIDES = ("opguide", "narutoguide", "bleachguide", "dragonballguide", "berserkguide")

# The guide has these as episodes, as One Pace released them too, so they aren't among its films
# (IMDb id, name, year, rating, description, the film it goes next to, 0 for before it or 1 for after)
MORE_FILMS = [
    ("tt7947592", "Special: Strong World Episode 0 (2010 prologue short)", "2010", "7.5", 'Watch after "Episode 506: The Straw Hats\' Reactions"\nCanon prologue written by Eiichiro Oda. Watch right before Movie 10: Strong World.', "tt1485763", 0),
    ("tt33998607", "TV Special 14 - One Piece Fan Letter (2024)", "2024", "9.2", 'Watch after "Return to Sabaody 03 - Dive, Dive, Dive!"\n2024 special directed by Megumi Ishitani, from the novel Straw Hat Stories.', "tt5098548", 1),
]  # fmt: skip


def films():
    """The films in the One Pace Viewing Guide, in its order, with MORE_FILMS."""
    request = urllib.request.Request(f"{GUIDE}/catalog/movie/opguide-films.json", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        found = json.load(response)["metas"]
    if not found:
        raise SystemExit("the guide has no films")
    for imdb, name, year, rating, text, neighbour, after in MORE_FILMS:
        ids = [film["id"] for film in found]
        if imdb in ids:
            continue
        film = {
            "id": imdb,
            "type": "movie",
            "name": name,
            "poster": METAHUB.format(imdb),
            "background": f"https://images.metahub.space/background/medium/{imdb}/img",
            "description": text,
            "releaseInfo": year,
            "imdbRating": rating,
        }
        found.insert(ids.index(neighbour) + after if neighbour in ids else len(found), film)
    return found


def write(path, content):
    file = OUT / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(content, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    rows = {
        anime: [{"id": i, "type": "series", "name": name, "poster": poster, "description": text} for i, name, poster, text in edits]
        for anime, edits in EDITS.items()
    }
    everything = [meta for metas in rows.values() for meta in metas]
    rows = {"All": everything, "Watch guides": [meta for meta in everything if meta["id"] in GUIDES], **rows}
    catalogs = {("anime", "anime_edits"): rows, ("movie", "anime_edits_films"): {"One Piece": films()}}
    shutil.rmtree(OUT / "catalog", ignore_errors=True)
    write(
        "manifest.json",
        {
            "id": "io.github.ang3lo-azevedo.anime-edits",
            "version": "1.3.0",
            "name": "Anime Edits",
            "description": "Fan edits of anime in one row. Needs the edits' own addons for their pages and streams.",
            "types": ["anime", "movie"],
            "resources": ["catalog"],
            "catalogs": [
                {"type": kind, "id": key, "name": "Anime Edits", "extra": [{"name": "genre", "options": [*rows], "isRequired": True}]}
                for (kind, key), rows in catalogs.items()
            ],
        },
    )
    for (kind, key), rows in catalogs.items():
        write(f"catalog/{kind}/{key}.json", {"metas": next(iter(rows.values()))})
        for anime, metas in rows.items():
            write(f"catalog/{kind}/{key}/genre={anime}.json", {"metas": metas})


if __name__ == "__main__":
    main()
