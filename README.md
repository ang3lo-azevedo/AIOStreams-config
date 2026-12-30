# AIOStreams Configuration

<img width="1568" height="882" alt="Versions of a film in the AIOStreams app with this configuration and its quick filters" src="./images/streams.png" />

My **[AIOStreams](https://github.com/Viren070/AIOStreams)** configuration for the **[AIOStreams app](https://aiostreams.org/download)** and **[Stremio](https://www.stremio.com/)**, made for Portuguese and English content in high quality. A GitHub Action copies it from my AIOStreams instance every day, without my keys and personal addons.

I recommend using it with the AIOStreams app, available for computers, phones, tablets and TVs.

## Configurations

| File | For |
|---|---|
| [`aiostreams-config.json`](./aiostreams-config.json) | Watching with **[TorBox](https://torbox.app/)** or another debrid service |
| [`aiostreams-config-free.json`](./aiostreams-config-free.json) | Watching without a debrid service, through torrents and direct links |

The main configuration has a **`debrid` variant** with more torrent and Usenet sources. Pick it on the **Save/Install** page, or leave it out for a lighter setup.

In the AIOStreams app, each person can have their own profile and use the `debrid` variant.

> [!WARNING]
> With the free configuration, torrents play directly from other people, who can see your IP address. Your internet provider can see the traffic too. Use a VPN.

### What to expect

- **Order, main configuration:** streams already cached on your debrid service come first, then the highest resolution, starting at 4K.
- **Order, free configuration:** direct links come before torrents, then the streams with the most seeders.
- **Quality:** every resolution is kept, with up to 8 results each. Cinema recordings and screeners (CAM, TS, TC and SCR) are left out.
- **Audio:** the title's original language is preferred, then Japanese, Korean and English. Portuguese audio comes mostly from the addons under [Portuguese content](#portuguese-content). No language is filtered out.
- **Subtitles:** Portuguese is preferred, then English.

## How to use

The easiest way is a **template**: AIOStreams asks for your keys and leaves out what you don't have. Open the templates in your AIOStreams instance and import one of these links:

| Template | Link |
|---|---|
| With a debrid service | `https://raw.githubusercontent.com/ang3lo-azevedo/AIOStreams-config/main/template.json` |
| Without one | `https://raw.githubusercontent.com/ang3lo-azevedo/AIOStreams-config/main/template-free.json` |

Or import the full configuration by hand:

1. **Get an AIOStreams instance**: pick a [public one](https://aiostreams.org/getting-started/public-instances) or [host your own](https://aiostreams.org/getting-started/deployment). Some public instances turn off torrents, direct links or the app.
2. **Import** a file into AIOStreams, on the **Save/Install** page.
<img width="2880" height="1800" alt="Importing a configuration into AIOStreams" src="./images/import.png" />

3. **Add your debrid key** under **Services**, for the main configuration. Only TorBox is turned on: if you use another service, turn it on and TorBox off.
4. **Set up the addons marked 🔑** below, if you want them. They need a link or key of your own, so they come turned off.
5. **Save**, then sign in to your instance in the [AIOStreams app](https://aiostreams.org/download) (recommended), or install the addon in Stremio.

Your instance needs AIOStreams 2.39 or newer. It may also limit how many addons you can use: turn some off, or raise `MAX_ADDONS` if you host it yourself.

### Quick filters

[`quick-filters.json`](./quick-filters.json) adds buttons above the version list in the AIOStreams app, to show only some versions:

| Filter | Shows |
|---|---|
| After credits | Whether a film has scenes during or after the credits |
| Ready | Versions cached on your debrid service, which start right away |
| Ready Remux | The same, in the best picture quality |
| Ready 4K | The same, in 4K |
| Ready 4K light | The same, in 4K under 30 Mbps, for smaller files |
| Ready 1080p | The same, in 1080p |
| Ready light | Cached versions under 8 Mbps, for mobile data or slow Wi-Fi |
| Top releases | The best release groups, and the best anime releases on [SeaDex](https://releases.moe) |
| SeaDex | Anime releases recommended by SeaDex |
| Dual audio | Releases with two audio languages, mostly anime |
| Português | Portuguese audio, from Portugal or Brazil |
| Special cuts | Director's Cut, Extended, Final Cut, IMAX and similar |
| Usenet | Versions from Usenet, if you have set it up |

They are saved in your app account, so importing a configuration doesn't add them. In the app, open **Settings → Playback → Versions**, choose **Import** under quick filters and paste this link:

```text
https://raw.githubusercontent.com/ang3lo-azevedo/AIOStreams-config/main/quick-filters.json
```

They read the text this configuration writes for each version, so some won't work with another formatter. The **Ready** filters need a debrid service.

### Updating

An imported configuration doesn't update itself. To get the latest version, download the file and import it again. This replaces your services and addons, so you have to add your keys and your own changes again. Export a backup first.

Quick filters added by link update themselves.

## Addons

✅ on · 🔀 on with the `debrid` variant · 🔑 needs your own link or key

<!-- addons:start -->

### Catalogs and metadata

| Addon | Main | Free |
|---|:-:|:-:|
| [Cinemeta](https://v3-cinemeta.strem.io) | ✅ | ✅ |
| [Anime Kitsu](https://github.com/TheBeastLT/stremio-kitsu-anime) | ✅ | ✅ |
| [Stremio Stinger Pro](https://github.com/schultz911/stremio-stinger-pro) | 🔑 | 🔑 |

### Portuguese content

| Addon | Main | Free |
|---|:-:|:-:|
| [Cotonet](https://cotonetnet-cotonet.hf.space) | ✅ | ✅ |
| [TugaKids](https://e1d6cc1ff4a7-tugakids-stremio.baby-beamup.club/configure/) | 🔑 | 🔑 |
| [Tugaflix](https://tugaflix.vercel.app) | ✅ | ✅ |
| [CotonetKids](https://tvs-de-portugal.fly.dev/kids/configure) | ✅ | ✅ |
| [RTP Play](https://tvs-de-portugal.fly.dev/rtp/configure) | ✅ | ✅ |
| [SIC](https://tvs-de-portugal.fly.dev/sic/configure) | ✅ | ✅ |
| [TVI Player](https://tvs-de-portugal.fly.dev/tvi/configure) | ✅ | ✅ |
| [TVs de Portugal](https://tvs-de-portugal.fly.dev/tv/configure) | ✅ | ✅ |

### One Pace

| Addon | Main | Free |
|---|:-:|:-:|
| [One Pace Viewing Guide](https://ang3lo-azevedo.github.io/one-pace-viewing-guide/) | 🔑 | 🔑 |
| [One Pace Debrid](https://onepace.191227.xyz) | ✅ | ✅ |
| [One Pace RD Premium](https://onepace-premium.1102011.xyz) | 🔑 |  |
| [One Pace Premium P2P](https://onepace-premium.1102011.xyz) | ✅ | ✅ |
| [Fun Pace](https://github.com/ang3lo-azevedo/fun-pace-addon) | ✅ | ✅ |
| [One Pace PT-BR Subs](https://3715ec511f6d-onepace-ptbr-addon.baby-beamup.club) | ✅ | ✅ |

### Anime cuts

| Addon | Main | Free |
|---|:-:|:-:|
| [Anime Edits](https://github.com/ang3lo-azevedo/AIOStreams-config/tree/main/anime-edits) | ✅ | ✅ |
| [Anime Edits Search](https://github.com/ang3lo-azevedo/one-pace-viewing-guide/tree/main/worker) | ✅ | ✅ |
| [Naruto Recut](https://github.com/ang3lo-azevedo/naruto-recut-addon) | ✅ | ✅ |
| [Bleach Recut](https://github.com/ang3lo-azevedo/bleach-recut-addon) | ✅ | ✅ |
| [Dragon Ball Recut](https://github.com/ang3lo-azevedo/dragon-ball-recut-addon) | ✅ | ✅ |
| [Black Clover Pace](https://github.com/ang3lo-azevedo/black-clover-pace-addon) | ✅ | ✅ |
| [Berserk Kai](https://github.com/ang3lo-azevedo/berserk-kai-addon) | ✅ | ✅ |
| [Anime Recuts](https://github.com/ang3lo-azevedo/anime-recuts-addon) | ✅ | ✅ |

### Torrents and Usenet

| Addon | Main | Free |
|---|:-:|:-:|
| [StremThru Torz](https://github.com/MunifTanjim/stremthru) | ✅ | ✅ |
| [Comet](https://github.com/g0ldyy/comet) | 🔀 | ✅ |
| [SeaDex](https://releases.moe) | 🔀 |  |
| [Meteor](https://meteorfortheweebs.midnightignite.me/about) | 🔀 |  |
| [Knaben](https://knaben.org) | 🔀 |  |
| [nekoBT](https://nekobt.to) | 🔀 |  |
| [Usenet Crawler](https://www.usenet-crawler.com) | 🔑 |  |
| [Anime Tosho](https://github.com/animetosho) | 🔑 |  |
| [ameNZB](https://amenzb.moe) | 🔑 |  |
| [nzbRAGE](https://nzbrage.com) | 🔑 |  |
| [Torrentio](https://torrentio.strem.fun/configure) |  | ✅ |

### Direct links

| Addon | Main | Free |
|---|:-:|:-:|
| [HdHub](https://hdhub.thevolecitor.qzz.io) | ✅ | ✅ |
| [yastream](https://github.com/hoangtamthai/yastream) |  | ✅ |
| [Sootio](https://github.com/sooti/sootio-stremio-addon) |  | ✅ |

### Live TV and sports

| Addon | Main | Free |
|---|:-:|:-:|
| [TvVoo](https://github.com/qwertyuiop8899/tvvoo) | ✅ | ✅ |
| [StremVerse](https://stremverse1.alwaysdata.net) | ✅ | ✅ |
| [TV Portuguesa](https://tvs-de-portugal.fly.dev/portuguesa/configure) | ✅ | ✅ |

### Subtitles

| Addon | Main | Free |
|---|:-:|:-:|
| [🍿 Subtitles: Extended](https://popcorn-notes.lsoares.workers.dev) | ✅ | ✅ |
| [OpenSubtitles V3+](https://opensubtitles.stremio.homes) | ✅ | ✅ |
| [SubSource](https://subsource.net) | 🔑 | 🔑 |
| [SubDL](https://subdl.com) | 🔑 | 🔑 |
| [OpenSubtitles V3+ Backup](https://opensubtitles.stremio.homes) | ✅ | ✅ |

<!-- addons:end -->

The files also include other addons that are turned off.

Some addons can't be shared because they are tied to an account. These are worth adding yourself: [AIOMetadata](https://github.com/cedya77/aiometadata) for metadata and filler episode marks, [Watchly](https://github.com/TimilsinaBimal/Watchly) for recommendations, [Stremboxd](https://stremboxd.com) for Letterboxd and [MAL-Stremio](https://github.com/SageTendo/mal-stremio-addon) for MyAnimeList.

## Ranking and credits

The configuration started from the work of **[Tamtaro](https://discord.com/channels/1225024298490662974/1391478569607368924)** from the AIOStreams Discord community, adapted for Portuguese and English content.

Releases are ranked with regex patterns and stream expressions from **[Vidhin05/Releases-Regex](https://github.com/Vidhin05/Releases-Regex)**, with 3D and IMAX versions scored higher. If you don't have a 3D display, exclude the `3D` visual tag under **Filters**.

## How the sync works

[`scripts/sync.py`](./scripts/sync.py) publishes only fields, addon options and links it knows to be safe. It then checks the result against every private value in the original, and publishes nothing if it finds one. [Gitleaks](https://github.com/gitleaks/gitleaks) also checks every sync and push for leaked keys.

The full configurations are in `private-configs`, a private repository that only I can open and that updates itself every day too. Changes I push there are sent to my AIOStreams instance.

It reads these repository secrets:

| Secret | Value |
|---|---|
| `AIOSTREAMS_URL` | Address of the instance |
| `AIOSTREAMS_UUID`, `AIOSTREAMS_PASSWORD` | Main configuration |
| `AIOSTREAMS_FREE_UUID`, `AIOSTREAMS_FREE_PASSWORD` | Free configuration |
