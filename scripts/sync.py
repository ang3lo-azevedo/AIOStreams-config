#!/usr/bin/env python3
"""Publish the live AIOStreams configs without anything private in them.

Only what is listed here is published: unknown fields, options and link parts are
left out. A final check compares the result with every private value that came in
and refuses to write anything if one got through. Logs are public, so they name
where something was found and never what it was.
"""

import base64
import binascii
import copy
import datetime
import ipaddress
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent

# output file -> (uuid variable, password variable)
CONFIGS = {
    "aiostreams-config.json": ("AIOSTREAMS_UUID", "AIOSTREAMS_PASSWORD"),
    "aiostreams-config-free.json": ("AIOSTREAMS_FREE_UUID", "AIOSTREAMS_FREE_PASSWORD"),
}

# The same configs as AIOStreams templates, which ask people for their own keys:
# output file -> (config file, metadata)
AUTHOR = "ang3lo-azevedo"
RAW_FILES = f"https://raw.githubusercontent.com/{AUTHOR}/AIOStreams-config/main"
_ABOUT = (
    "European Portuguese films, series, novelas, kids' content and live TV, together with anime, "
    "Korean and English titles in high quality.\n\n"
    "- Rows grouped by theme: films, series, anime, Portuguese, kids and live\n"
    "- Portuguese subtitles first, then English\n"
    "- Original audio first, with up to 8 results for each resolution\n\n"
)
TEMPLATES = {
    "template.json": (
        "aiostreams-config.json",
        {
            "id": f"{AUTHOR}.portuguese-debrid",
            "name": "Ângelo's Portuguese + Anime (Debrid)",
            "description": _ABOUT + "Needs a debrid service; made with TorBox. Pick the `debrid` variant on the "
            "Save/Install page for more torrent sources.",
            "category": "Debrid",
            "tags": ["debrid", "portuguese", "anime", "live tv"],
            "serviceRequired": True,
        },
    ),
    "template-free.json": (
        "aiostreams-config-free.json",
        {
            "id": f"{AUTHOR}.portuguese-free",
            "name": "Ângelo's Portuguese + Anime (Free)",
            "description": _ABOUT + "Works without a debrid service, through direct links and torrents. "
            "**Torrents show your IP address to other people: use a VPN.**",
            "category": "Free",
            "tags": ["free", "p2p", "portuguese", "anime", "live tv"],
            "services": [],
        },
    ),
}

# The key each of these addons needs; custom addons need a link instead
KEY_OPTIONS = {"subsource": "subSourceApiKey", "subdl": "subDlApiKey"}

# Only these are published. Any other, such as one for a person, stays private along with the
# addons only it turns on
PUBLIC_VARIANTS = {"debrid"}
PRIVATE_ADDONS = {
    "Floppy", "Waypoint", "AIOMetadata", "Stremboxd", "MAL-Stremio Addon", "librarySync Watchlists",
    "Naruto torrents (TorBox)", "Anime edit torrents (TorBox)",
}  # fmt: skip

# No longer used
REMOVED_ADDONS = {"Youtubio"}

# These only work with a Usenet setup on your own AIOStreams server
OWN_SERVER_SERVICES = {"aiostreams"}

# The README's addon types, in order -> the AIOStreams categories they cover
ADDON_TYPES = {
    "Catalogs and metadata": {"Cinemeta", "meta_catalogs"},
    "Portuguese content": {"Tuga"},
    "One Pace": {"One Pace"},
    "Anime cuts": {"Anime cuts"},
    "Torrents and Usenet": {"Torrents", "Debrid", "Usenet"},
    "Direct links": {"HTTP"},
    "Live TV and sports": {"IPTV"},
    "Subtitles": {"Subs"},
}
OTHER_TYPE = "Other"

# Types of addons that have no category in AIOStreams
UNCATEGORISED = {
    "Anime Catalogs": "Catalogs and metadata",
    "Anime Kitsu": "Catalogs and metadata",
    "CotonetKids": "Portuguese content",
    "RTP Play": "Portuguese content",
    "SIC": "Portuguese content",
    "TVI Player": "Portuguese content",
    "TVs de Portugal": "Portuguese content",
    "Torrentio": "Torrents and Usenet",
    "Comet": "Torrents and Usenet",
    "TV Portuguesa": "Live TV and sports",
    "🏆 Nuvio Live Sports": "Live TV and sports",
    "🍿 Subtitles: Extended": "Subtitles",
    "SubDL": "Subtitles",
}

# Each addon's page in the README. An addon that isn't here links to its own server, if it has a link.
ADDON_PAGES = {
    "Cinemeta": "https://v3-cinemeta.strem.io",
    "Anime Kitsu": "https://github.com/TheBeastLT/stremio-kitsu-anime",
    "Stremio Stinger Pro": "https://github.com/schultz911/stremio-stinger-pro",
    "TugaKids": "https://e1d6cc1ff4a7-tugakids-stremio.baby-beamup.club/configure/",
    "CotonetKids": "https://tvs-de-portugal.fly.dev/kids/configure",
    "RTP Play": "https://tvs-de-portugal.fly.dev/rtp/configure",
    "SIC": "https://tvs-de-portugal.fly.dev/sic/configure",
    "TVI Player": "https://tvs-de-portugal.fly.dev/tvi/configure",
    "TVs de Portugal": "https://tvs-de-portugal.fly.dev/tv/configure",
    "TV Portuguesa": "https://tvs-de-portugal.fly.dev/portuguesa/configure",
    "One Pace Viewing Guide": "https://ang3lo-azevedo.github.io/one-pace-viewing-guide/",
    "Fun Pace": "https://github.com/ang3lo-azevedo/fun-pace-addon",
    "Anime Edits": "https://github.com/ang3lo-azevedo/AIOStreams-config/tree/main/anime-edits",
    "Anime Edits Search": "https://github.com/ang3lo-azevedo/one-pace-viewing-guide/tree/main/worker",
    "Naruto Recut": "https://github.com/ang3lo-azevedo/naruto-recut-addon",
    "Bleach Recut": "https://github.com/ang3lo-azevedo/bleach-recut-addon",
    "Dragon Ball Recut": "https://github.com/ang3lo-azevedo/dragon-ball-recut-addon",
    "Black Clover Pace": "https://github.com/ang3lo-azevedo/black-clover-pace-addon",
    "Berserk Kai": "https://github.com/ang3lo-azevedo/berserk-kai-addon",
    "Anime Recuts": "https://github.com/ang3lo-azevedo/anime-recuts-addon",
    "StremThru Torz": "https://github.com/MunifTanjim/stremthru",
    "Comet": "https://github.com/g0ldyy/comet",
    "SeaDex": "https://releases.moe",
    "Meteor": "https://meteorfortheweebs.midnightignite.me/about",
    "Knaben": "https://knaben.org",
    "nekoBT": "https://nekobt.to",
    "Usenet Crawler": "https://www.usenet-crawler.com",
    "Anime Tosho": "https://github.com/animetosho",
    "ameNZB": "https://amenzb.moe",
    "nzbRAGE": "https://nzbrage.com",
    "Torrentio": "https://torrentio.strem.fun/configure",
    "HdHub": "https://hdhub.thevolecitor.qzz.io",
    "yastream": "https://github.com/hoangtamthai/yastream",
    "Sootio": "https://github.com/sooti/sootio-stremio-addon",
    "TvVoo": "https://github.com/qwertyuiop8899/tvvoo",
    "OpenSubtitles V3+": "https://opensubtitles.stremio.homes",
    "OpenSubtitles V3+ Backup": "https://opensubtitles.stremio.homes",
    "SubSource": "https://subsource.net",
    "SubDL": "https://subdl.com",
}

# Rating Poster Database's shared free key, meant to be public
PUBLIC_VALUES = {"t0-free-rpdb"}

# Links here name a public repository or file, not an account
PUBLIC_HOSTS = {"github.com", "raw.githubusercontent.com"}

_KINDS = (
    "Resolutions Qualities Languages Subtitles VisualTags AudioTags AudioChannels StreamTypes "
    "Encodes RegexPatterns StreamExpressions Keywords ReleaseGroups"
).split()
SAFE_FIELDS = {
    f"{verb}{kind}" for verb in ("excluded", "included", "required", "preferred") for kind in _KINDS
} | set(
    """
    addonName addonDescription addonLogo addonBackground addonCategoryColors showChanges
    rankedRegexPatterns rankedStreamExpressions regexOverrides selOverrides
    syncedRankedRegexUrls syncedRankedStreamExpressionUrls syncedPreferredRegexUrls
    excludeSeederRange includeSeederRange requiredSeederRange seederRangeTypes
    excludeAgeRange includeAgeRange requiredAgeRange ageRangeTypes
    enableSeadex excludeSeasonPacks digitalReleaseFilter
    excludeCached excludeCachedFromAddons excludeCachedFromServices
    excludeCachedFromStreamTypes excludeCachedMode
    excludeUncached excludeUncachedFromAddons excludeUncachedFromServices
    excludeUncachedFromStreamTypes excludeUncachedMode
    dynamicAddonFetching groups sortCriteria formatter resultLimits size bitrate
    hideErrors hideErrorsForResources statistics yearMatching titleMatching
    seasonEpisodeMatching episodeTitleMatching deduplicator autoPlay areYouStillThere
    precacheNextEpisode precacheSelector precacheSingleStream preloadStreams
    catalogModifications mergedCatalogs newCatalogsDisabled upstreamCatalogOrder
    externalDownloads cacheAndPlay autoRemoveDownloads checkOwned failover serviceWrap
    usePosterRedirectApi usePosterServiceForMeta
    """.split()
)

SAFE_OPTIONS = set(
    """
    name timeout resources mediaTypes libraryAddon formatPassthrough resultPassthrough
    pinPosition useMultipleInstances providers httpProviders services language languages
    sources subtitleTypes hearingImpairment searchMode paginate seasonEpisodeStrategy
    includeP2P removeTrash yourMedia usenet enabled showStreams customSearchEngines
    manifestUrl url api
    """.split()
)

# Link parts that hold settings, checked by hand. Anything else that is not a plain
# word makes the link private.
SAFE_LINK_PARTS = {
    "manifest.json",
    "OnePaceStremio",
    "cfg-uk-pt",
    "ang3lo-azevedo",
    "AIOStreams-config",
}
SAFE_LINK_SETTINGS = {
    "showCanon", "showFiller", "showMixed", "showAnimeCanon", "hideNextTitle",
    "includeSports", "timezone", "languages", "langs", "source", "aiTranslated",
    "autoAdjustment",
}  # fmt: skip
SAFE_LINK_QUERY = {"langs", "skip", "intro", "similar"}

PRIVATE_KEY = re.compile(
    r"api_?key|token|passw|secret|credential|uuid|cookie|\bauth|email|username|access_?key|encrypted",
    re.I,
)
SUSPICIOUS = {
    "a UUID": re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.I),
    "a signed token": re.compile(r"eyJ[\w-]{10,}\.[\w-]{10,}"),
    "a long hex value": re.compile(r"(?<![0-9a-f])[0-9a-f]{32,}(?![0-9a-f])", re.I),
    "an email address": re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I),
    "a private address": re.compile(
        r"(?<![\d.])(?:10\.\d+|127\.\d+|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+|localhost"
    ),
}


class Leak(Exception):
    pass


def decode_settings(part):
    """The JSON object a link part holds, written plainly or in base64."""
    text = unquote(part)
    candidates = [text]
    for altchars in (b"+/", b"-_"):
        try:
            raw = base64.b64decode(text + "=" * (-len(text) % 4), altchars, validate=True)
            candidates.append(raw.decode())
        except (binascii.Error, ValueError):
            pass
    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


def is_safe_part(part):
    text = unquote(part)
    if text in SAFE_LINK_PARTS or re.fullmatch(r"[a-z]{1,20}(?:-[a-z]{1,20}){0,3}|v\d", text):
        return True
    settings = decode_settings(part)
    if settings is not None:
        return set(settings) <= SAFE_LINK_SETTINGS
    pairs = [pair.partition("=") for pair in text.split("&")]
    if all(sep and key in SAFE_LINK_QUERY for key, sep, _ in pairs):
        return all(re.fullmatch(r"[a-z,]*", value) for _, _, value in pairs)
    # a list of plain words, such as the catalogues to show
    return "," in text and bool(re.fullmatch(r"[a-z]{1,20}(?:[,:-][a-z]{1,20})+", text))


def split_link(link):
    return urlsplit(re.sub(r"^stremio://", "https://", link.strip()))


def is_local(host):
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        return "." not in host or host.endswith((".local", ".lan", ".home", ".internal", ".arpa"))


def is_safe_link(link):
    url = split_link(link)
    return (
        url.scheme in ("http", "https")
        and not (url.username or url.password or url.query or url.fragment)
        and all(is_safe_part(part) for part in url.path.split("/") if part)
    )


def clean_options(options):
    """Returns the public options, and whether the addon still needs a link or key."""
    public, incomplete = {}, False
    for key, value in options.items():
        if isinstance(value, bool) or re.fullmatch(r"[a-z]+_catalogs", key):
            public[key] = value
        elif key not in SAFE_OPTIONS:
            incomplete |= bool(PRIVATE_KEY.search(key)) and value not in (None, "")
        elif isinstance(value, dict):
            public[key], inner = clean_options(value)
            incomplete |= inner
        elif key in ("manifestUrl", "url") and isinstance(value, str) and value:
            url = split_link(value)
            if is_safe_link(value):
                public[key] = value.strip()
            else:
                public[key] = f"https://{url.hostname}/manifest.json"
                incomplete = True
        else:
            public[key] = value
    return public, incomplete


def links_in(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("manifestUrl", "url") and isinstance(item, str) and item:
                yield item
            else:
                yield from links_in(item)


def script_targets(script):
    return set(re.findall(r'enable\s+presets\[instanceId\s*=\s*"?([\w-]+)"?\]', script))


def is_private_addon(preset, private_only, own_hosts):
    options = preset.get("options") or {}
    if preset.get("instanceId") in private_only or options.get("name") in PRIVATE_ADDONS | REMOVED_ADDONS:
        return True
    hosts = {split_link(link).hostname or "" for link in links_in(options)}
    return any(is_local(host) or host in own_hosts for host in hosts)


def clean_variant(variant, removed):
    """Keeps only lines that turn a published addon on or off, or rename the addon."""
    lines = []
    for line in variant["script"].splitlines():
        code = line.split("#")[0].strip()
        target = re.fullmatch(r'(?:enable|disable)\s+presets\[instanceId\s*=\s*"?([\w-]+)"?\]', code)
        if (target and target[1] not in removed) or re.fullmatch(r'set addonName = "[^"]*"', code):
            lines.append(line.rstrip())
    return {
        **{key: variant[key] for key in ("id", "name", "enabled") if key in variant},
        "script": "\n".join(lines),
    }


def sanitise(config, own_hosts=frozenset()):
    """Returns the public config and the names of addons people must set up themselves."""
    config = copy.deepcopy(config)
    variants = [v for v in config.get("variants") or [] if v.get("enabled") is not False]
    public_variants = [v for v in variants if v["id"] in PUBLIC_VARIANTS and not v.get("when")]
    presets = config.get("presets") or []

    shown = {p["instanceId"] for p in presets if p.get("enabled")}
    for variant in public_variants:
        shown |= script_targets(variant["script"])
    private_only = set()
    for variant in variants:
        if variant not in public_variants:
            private_only |= script_targets(variant["script"]) - shown

    removed, incomplete, public_presets = set(), [], []
    for preset in presets:
        if is_private_addon(preset, private_only, own_hosts):
            removed.add(preset["instanceId"])
            continue
        options, needs_setup = clean_options(preset.get("options") or {})
        services = options.get("services")
        needs_setup |= bool(services) and set(services) <= OWN_SERVER_SERVICES
        public = {key: preset[key] for key in ("type", "instanceId", "enabled", "category") if key in preset}
        public["options"] = options
        if needs_setup:
            public["enabled"] = False
            if preset["instanceId"] in shown:
                incomplete.append(options.get("name", preset["type"]))
        public_presets.append(public)

    result = {key: value for key, value in config.items() if key in SAFE_FIELDS}
    result["presets"] = public_presets
    result["services"] = [
        {
            "id": s["id"],
            "enabled": bool(s.get("enabled")) and s["id"] not in OWN_SERVER_SERVICES,
            "credentials": {},
        }
        for s in config.get("services") or []
    ]
    result["posterService"] = "rpdb"
    result["rpdbApiKey"] = "t0-free-rpdb"

    def from_removed(catalog_id):
        return any(catalog_id.startswith(instance) for instance in removed)

    result["catalogModifications"] = [
        c for c in config.get("catalogModifications") or [] if not from_removed(c["id"])
    ]
    merged = []
    for catalog in config.get("mergedCatalogs") or []:
        catalog["catalogIds"] = [
            i for i in catalog["catalogIds"] if not from_removed(i.removeprefix("id="))
        ]
        if catalog["catalogIds"]:
            merged.append(catalog)
    result["mergedCatalogs"] = merged

    needs_setup = {p["instanceId"] for p in public_presets if p["options"].get("name") in incomplete}
    public_variants = [clean_variant(v, removed | needs_setup) for v in public_variants]
    if public_variants:
        result["variants"] = public_variants
    return result, incomplete


def private_values(value, key="", found=None):
    """Every private value in a config, including ones packed inside links."""
    found = set() if found is None else found
    if isinstance(value, dict):
        for name, item in value.items():
            inherits = PRIVATE_KEY.search(key) and key != "key"
            private_values(item, key if inherits else str(name), found)
    elif isinstance(value, list):
        for item in value:
            private_values(item, key, found)
    elif isinstance(value, str):
        value = value.strip()
        if PRIVATE_KEY.search(key) and not value.startswith("http"):
            found.add(value)
        for link in re.findall(r"(?:https?|stremio)://[^\s\"']+", value):
            url = split_link(link)
            if url.hostname in PUBLIC_HOSTS and not url.query:
                continue
            for part in [*url.path.split("/"), *re.split(r"[&=]", url.query)]:
                if not part or is_safe_part(part):
                    continue
                found |= {part, unquote(part)}
                settings = decode_settings(part) or {}
                for name, item in settings.items():
                    if name not in SAFE_LINK_SETTINGS and isinstance(item, str):
                        found.add(item)
    return {item for item in found if len(item) >= 6} - PUBLIC_VALUES


def strings_in(value, path="config"):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from strings_in(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from strings_in(item, f"{path}[{index}]")
    elif isinstance(value, str):
        yield path, value


def check(public, private):
    """Raises Leak when anything private is left in a public config."""
    for path, text in strings_in(public):
        readable = [text, unquote(text)]
        for link in re.findall(r"https?://[^\s\"']+", text):
            for part in split_link(link).path.split("/"):
                settings = decode_settings(part) if part else None
                if settings:
                    readable.append(json.dumps(settings))
        for version in readable:
            if any(value in version for value in private):
                raise Leak(f"{path} contains a private value")
            for what, pattern in SUSPICIOUS.items():
                if pattern.search(version):
                    raise Leak(f"{path} looks like it contains {what}")


def fetch(base, uuid, password):
    token = base64.b64encode(f"{uuid}:{password}".encode()).decode()
    request = urllib.request.Request(
        f"{base.rstrip('/')}/api/v1/user",
        headers={"Authorization": f"Basic {token}", "User-Agent": "aiostreams-config-sync"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        config = json.load(response)["data"]["userData"]
    if not config or not config.get("presets"):
        raise ValueError("the server returned an empty config")
    return config


def addon_type(preset, name):
    for title, categories in ADDON_TYPES.items():
        if preset.get("category") in categories:
            return title
    return UNCATEGORISED.get(name, OTHER_TYPE)


def addon_page(preset, name):
    link = next(links_in(preset["options"]), "")
    return ADDON_PAGES.get(name) or (link and f"https://{split_link(link).hostname}")


def addon_table(files):
    """The README's addon list: a table per type, a row per addon, a column per config."""
    rows = {}
    types = {}
    pages = {}
    for column, (config, incomplete) in enumerate(files):
        debrid = set()
        for variant in config.get("variants") or []:
            debrid |= script_targets(variant["script"])
        for preset in config["presets"]:
            name = preset["options"].get("name") or preset["type"]
            state = ""
            if preset.get("enabled"):
                state = "✅"
            elif name in incomplete:
                state = "🔑"
            elif preset["instanceId"] in debrid:
                state = "🔀"
            if state:
                page = addon_page(preset, name)
                if page:
                    pages.setdefault(name.replace("|", "\\|"), page)
                types.setdefault(name.replace("|", "\\|"), addon_type(preset, name))
                rows.setdefault(name.replace("|", "\\|"), [""] * len(files))[column] = state
    sections = []
    for title in [*ADDON_TYPES, OTHER_TYPE]:
        names = [name for name in rows if types[name] == title]
        if names:
            lines = [f"### {title}", "", "| Addon | Main | Free |", "|---|:-:|:-:|"]
            for name in names:
                shown = f"[{name}]({pages[name]})" if name in pages else name
                lines.append(f"| {shown} | {' | '.join(rows[name])} |")
            sections.append("\n".join(lines))
    return "\n\n".join(sections)


def template(config, incomplete, metadata, file):
    """The public config as a template. Addons that need a link or key are only added if people give one."""
    config = copy.deepcopy(config)
    targets = set()
    for variant in config.get("variants") or []:
        targets |= script_targets(variant["script"])

    inputs, presets = [], []
    for preset in config["presets"]:
        name = preset["options"].get("name")
        if name in incomplete:
            option = "manifestUrl" if preset["type"] == "custom" else KEY_OPTIONS.get(preset["type"])
            if not option:
                continue
            field = f"addon_{preset['instanceId']}"
            link = option == "manifestUrl"
            inputs.append(
                {
                    "id": field,
                    "name": f"{name} {'link' if link else 'API key'}",
                    "description": (
                        f"Optional. Set it up at https://{split_link(preset['options'][option]).hostname} and paste "
                        "your manifest link. Leave it empty to go without this addon."
                        if link
                        else "Optional. Leave it empty to go without this addon."
                    ),
                    "type": "url" if link else "password",
                    "required": False,
                }
            )
            preset = {"__if": f"inputs.{field}", **preset, "enabled": True}
            preset["options"][option] = f"{{{{inputs.{field}}}}}"
        elif not preset.get("enabled") and preset["instanceId"] not in targets:
            continue
        presets.append(preset)
    config["presets"] = presets

    kept = {p["instanceId"] for p in presets}
    config["catalogModifications"] = [
        c
        for c in config["catalogModifications"]
        if c["id"].startswith("aiostreams.") or any(c["id"].startswith(i) for i in kept)
    ]
    # Asked for when the template is loaded
    for key in ("services", "posterService", "rpdbApiKey"):
        config.pop(key, None)
    return {
        "metadata": {
            **metadata,
            "author": AUTHOR,
            "source": "external",
            "sourceUrl": f"{RAW_FILES}/{file}",
            "inputs": inputs,
        },
        "config": config,
    }


def with_version(new, old, today):
    """A version from the date (2026.1229.0), only raised when something else changed."""
    before = (old or {}).get("metadata", {}).get("version")
    if before:
        new["metadata"]["version"] = before
        if new == old:
            return new
    version = [today.year, today.month * 100 + today.day, 0]
    if before:
        last = [int(part) for part in before.split(".")]
        if last >= version:
            version = [*last[:2], last[2] + 1]
    new["metadata"]["version"] = ".".join(map(str, version))
    return new


def readme_with(table):
    text = (ROOT / "README.md").read_text()
    updated, count = re.subn(
        r"(<!-- addons:start -->\n).*?(<!-- addons:end -->)",
        lambda m: f"{m[1]}\n{table}\n\n{m[2]}",
        text,
        flags=re.S,
    )
    if count != 1:
        raise ValueError("README.md is missing its addon markers")
    return updated


def main():
    base = os.environ.get("AIOSTREAMS_URL", "")
    names = ["AIOSTREAMS_URL", *(name for pair in CONFIGS.values() for name in pair)]
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        sys.exit(f"Missing secrets: {', '.join(missing)}")
    if not base.startswith(("https://", "http://127.0.0.1:")):
        sys.exit("AIOSTREAMS_URL must start with https://")

    raw = {}
    for file, (uuid, password) in CONFIGS.items():
        try:
            raw[file] = fetch(base, os.environ[uuid], os.environ[password])
        except urllib.error.HTTPError as error:
            sys.exit(f"{file}: the server answered {error.code}")
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as error:
            sys.exit(f"{file}: could not read the config ({type(error).__name__})")

    # One config's secrets must not show up in another's file either
    private = {os.environ[name] for pair in CONFIGS.values() for name in pair}
    for config in raw.values():
        private |= private_values(config)
    host = urlsplit(base).hostname
    own_hosts = {host}

    results = {}
    for file, config in raw.items():
        results[file] = sanitise(config, own_hosts)
        try:
            check(results[file][0], private | {host})
        except Leak as leak:
            sys.exit(f"Nothing was published. {file}: {leak}")

    templates = {}
    for file, (source, metadata) in TEMPLATES.items():
        new = template(*results[source], metadata, file)
        try:
            check(new, private | {host})
        except Leak as leak:
            sys.exit(f"Nothing was published. {file}: {leak}")
        path = ROOT / file
        old = json.loads(path.read_text()) if path.exists() else None
        templates[file] = with_version(new, old, datetime.datetime.now(datetime.UTC).date())

    readme = readme_with(addon_table(list(results.values())))
    for file, (config, incomplete) in results.items():
        (ROOT / file).write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
        print(f"{file}: {len(config['presets'])} addons, {len(incomplete)} need a personal link or key")
    for file, content in templates.items():
        (ROOT / file).write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n")
        print(f"{file}: version {content['metadata']['version']}")
    (ROOT / "README.md").write_text(readme)


if __name__ == "__main__":
    main()
