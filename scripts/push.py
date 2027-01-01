#!/usr/bin/env python3
"""Push the repo configs to the live AIOStreams instance.

The repo owns the shared decisions: which addons are on, result limits, sorting,
filters and ranked expressions. The server keeps what the repo never had, since
the daily sync strips it: API keys, service credentials and private addons.

Merge rules per config file:
- top-level fields the repo has: the repo wins
- top-level fields only the server has (keys, uuid, profiles...): kept
- services: the repo's list, with the server's credentials filled in by id
- presets: the union. A preset in both takes the repo's version, with server
  options filled in where the repo left them out (API keys). Server-only
  presets (private addons) are kept.
- variants: the union by id, same idea, since server profiles reference them
- catalogModifications: the repo's, plus server-only ones kept
"""

import base64
import copy
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# output file -> (uuid variable, password variable)
CONFIGS = {
    "aiostreams-config.json": ("AIOSTREAMS_UUID", "AIOSTREAMS_PASSWORD"),
    "aiostreams-config-free.json": ("AIOSTREAMS_FREE_UUID", "AIOSTREAMS_FREE_PASSWORD"),
}

# Top-level fields the sync strips from the repo, so only the server has them
SERVER_ONLY = {
    "jellyfin",
    "openposterdbApiKey",
    "openposterdbParameters",
    "pmdbApiKey",
    "profiles",
    "proxy",
    "tmdbAccessToken",
    "tmdbApiKey",
    "topPosterApiKey",
    "trusted",
    "tvdbApiKey",
    "uuid",
    "rpdbApiKey",
}


def fetch(base, uuid, password):
    token = base64.b64encode(f"{uuid}:{password}".encode()).decode()
    request = urllib.request.Request(
        f"{base.rstrip('/')}/api/v1/user",
        headers={"Authorization": f"Basic {token}", "User-Agent": "aiostreams-config-push"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        config = json.load(response)["data"]["userData"]
    if not config or not config.get("presets"):
        raise ValueError("the server returned an empty config")
    return config


def push(base, uuid, password, config):
    token = base64.b64encode(f"{uuid}:{password}".encode()).decode()
    body = json.dumps({"config": config}).encode()
    request = urllib.request.Request(
        f"{base.rstrip('/')}/api/v1/user",
        data=body,
        headers={
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
            "User-Agent": "aiostreams-config-push",
        },
        method="PUT",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def merge_services(repo_services, server_services):
    """The repo's service list, with the server's credentials filled in by id."""
    credentials = {s.get("id"): s.get("credentials") for s in server_services}
    merged = []
    for service in repo_services:
        service = copy.deepcopy(service)
        if not service.get("credentials") and credentials.get(service.get("id")):
            service["credentials"] = credentials[service["id"]]
        merged.append(service)
    return merged


def merge_presets(repo_presets, server_presets):
    """The union: shared presets take the repo's version, server-only ones stay."""
    by_id = {p.get("instanceId"): p for p in server_presets}
    merged = []
    for repo_preset in repo_presets:
        server_preset = by_id.pop(repo_preset.get("instanceId"), None)
        if server_preset is None:
            merged.append(repo_preset)
            continue
        # Options only the server has (API keys, filters) are kept
        options = dict(server_preset.get("options") or {})
        options.update(repo_preset.get("options") or {})
        preset = {**server_preset, **repo_preset, "options": options}
        merged.append(preset)
    merged.extend(by_id.values())
    return merged


def merge_by_id(repo_items, server_items):
    ids = {item.get("id") for item in repo_items}
    return copy.deepcopy(repo_items) + [
        item for item in server_items if item.get("id") not in ids
    ]


def merge(repo, server):
    merged = copy.deepcopy(server)
    for key, value in repo.items():
        if key in SERVER_ONLY:
            continue
        if key == "services":
            merged[key] = merge_services(value, server.get("services") or [])
        elif key == "presets":
            merged[key] = merge_presets(value, server.get("presets") or [])
        elif key == "variants":
            # Union by id: the repo's version wins for shared entries, server-only
            # ones (like a personal variant) are kept, since profiles reference them.
            merged[key] = merge_by_id(value, server.get(key) or [])
        elif key == "catalogModifications":
            merged[key] = merge_by_id(value, server.get("catalogModifications") or [])
        else:
            merged[key] = value
    return merged


def main():
    base = os.environ.get("AIOSTREAMS_URL", "")
    names = ["AIOSTREAMS_URL", *(name for pair in CONFIGS.values() for name in pair)]
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        sys.exit(f"Missing secrets: {', '.join(missing)}")
    if not base.startswith(("https://", "http://127.0.0.1:", "http://localhost:")):
        sys.exit("AIOSTREAMS_URL must start with https://")

    failed = False
    for file, (uuid_var, password_var) in CONFIGS.items():
        uuid = os.environ[uuid_var]
        password = os.environ[password_var]
        try:
            repo = json.loads((ROOT / file).read_text())
        except (OSError, ValueError) as error:
            sys.exit(f"{file}: could not be read ({error})")
        if not repo.get("presets"):
            sys.exit(f"{file}: has no presets, refusing to push")

        # Saving a config makes the server re-fetch every addon manifest, and a
        # flaky host (HdHub) can blow past its timeout on one attempt but not the
        # next. Retry a few times before giving up on this config.
        last_error = None
        for attempt in range(1, 4):
            try:
                server = fetch(base, uuid, password)
                merged = merge(repo, server)
                push(base, uuid, password, merged)
                last_error = None
                break
            except urllib.error.HTTPError as error:
                body = ""
                try:
                    body = error.read().decode(errors="replace")[:400]
                except OSError:
                    pass
                last_error = f"the server answered {error.code} {body}"
                # Only a manifest timeout is worth retrying; anything else is a
                # real config rejection.
                if "manifest" not in body.lower() or "timed out" not in body.lower():
                    break
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as error:
                last_error = f"push failed ({type(error).__name__})"
            if attempt < 3:
                time.sleep(5 * attempt)

        if last_error is not None:
            print(f"{file}: {last_error}", file=sys.stderr)
            failed = True
            continue
        print(f"{file}: pushed ({len(merged['presets'])} addons)")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()