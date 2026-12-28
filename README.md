# AIOStreams Configuration

<img width="2880" height="1800" alt="Streams in Stremio with this configuration" src="https://github.com/user-attachments/assets/37a69ed0-167c-46ac-93ff-e614298a2fc4" />

My **[AIOStreams](https://github.com/Viren070/AIOStreams)** configuration for **[Stremio](https://www.stremio.com/)**, made for Portuguese and English content in high quality. A GitHub Action copies it from my AIOStreams instance every day, without my keys and personal addons.

## Configurations

| File | For |
|---|---|
| [`aiostreams-config.json`](./aiostreams-config.json) | Watching with **[TorBox](https://torbox.app/)** or another debrid service |
| [`aiostreams-config-free.json`](./aiostreams-config-free.json) | Watching without a debrid service, through torrents and direct links |

The main configuration has a **`debrid` variant** with more torrent and Usenet sources. Pick it on the **Save/Install** page, or leave it out for a lighter setup.

## How to use

1. **Import** a file into AIOStreams, on the **Save/Install** page.
<img width="2880" height="1800" alt="Importing a configuration into AIOStreams" src="https://github.com/user-attachments/assets/2aa6dbd8-3ebf-4d1e-bc6e-2edc7593fac6" />

2. **Add your debrid key** under **Services**, for the main configuration.
3. **Set up the addons marked 🔑** below, if you want them. They need a link or key of your own, so they come turned off.
4. **Save and install** the addon in Stremio.

Your instance needs AIOStreams 2.39 or newer. It may also limit how many addons you can use: turn some off, or raise `MAX_ADDONS` if you host it yourself.

## Addons

✅ on · 🔀 on with the `debrid` variant · 🔑 needs your own link or key

<!-- addons:start -->

| Addon | Main | Free |
|---|:-:|:-:|
| Cinemeta | ✅ | ✅ |
| One Pace | ✅ | ✅ |
| One Pace RD Premium | 🔑 | 🔑 |
| Anime Catalogs | ✅ | ✅ |
| Anime Kitsu | ✅ | ✅ |
| Stremio Stinger Pro | 🔑 | 🔑 |
| Cotonet | ✅ | ✅ |
| TugaKids | 🔑 | 🔑 |
| Tugaflix | ✅ | ✅ |
| StremThru Torz | ✅ | ✅ |
| WebStreamr | ✅ | ✅ |
| HdHub | ✅ | ✅ |
| Sports Streams | ✅ | ✅ |
| TvVoo | ✅ | ✅ |
| One Pace PT-BR Subs | ✅ | ✅ |
| OpenSubtitles V3+ | ✅ | ✅ |
| SubSource | 🔑 | 🔑 |
| 🏆 Nuvio Live Sports | ✅ | ✅ |
| TV Portuguesa | ✅ | ✅ |
| CotonetKids | ✅ | ✅ |
| 🍿 Subtitles: Extended | ✅ | ✅ |
| SeaDex | 🔀 |  |
| AnimeTosho | 🔀 |  |
| Meteor | 🔀 |  |
| Knaben | 🔀 |  |
| nekoBT | 🔀 |  |
| Torrentio |  | ✅ |
| Comet |  | ✅ |

<!-- addons:end -->

The files also include other addons that are turned off.

Some addons can't be shared because they are tied to an account. These are worth adding yourself: [AIOMetadata](https://github.com/cedya77/aiometadata) for metadata, [Stremboxd](https://stremboxd.com) for Letterboxd and [MAL-Stremio](https://github.com/SageTendo/mal-stremio-addon) for MyAnimeList.

## Ranking and credits

The configuration started from the work of **[Tamtaro](https://discord.com/channels/1225024298490662974/1391478569607368924)** from the AIOStreams Discord community, adapted for Portuguese and English content.

Releases are ranked with regex patterns and stream expressions from **[Vidhin05/Releases-Regex](https://github.com/Vidhin05/Releases-Regex)**, with 3D and IMAX versions scored higher. If you don't have a 3D display, exclude the `3D` visual tag under **Filters**.

## Playing in mpv on Linux

- **[Open Stremio Links on MPV](https://github.com/ang3lo-azevedo/open-stremio-links-on-mpv)**: a userscript for [Stremio Web](https://web.stremio.com) that opens streams in mpv
- **[My mpv configuration](https://github.com/ang3lo-azevedo/mpv)**

## Older configurations

[`archive/`](./archive) has the 2025 versions for Real-Debrid, including the English, Brazilian Portuguese and French ones, and the script that generated them. They are no longer updated, and some of their addons are gone.

## How the sync works

[`scripts/sync.py`](./scripts/sync.py) publishes only fields, addon options and links it knows to be safe. It then checks the result against every private value in the original, and publishes nothing if it finds one.

It reads these repository secrets:

| Secret | Value |
|---|---|
| `AIOSTREAMS_URL` | Address of the instance |
| `AIOSTREAMS_UUID`, `AIOSTREAMS_PASSWORD` | Main configuration |
| `AIOSTREAMS_FREE_UUID`, `AIOSTREAMS_FREE_PASSWORD` | Free configuration |
