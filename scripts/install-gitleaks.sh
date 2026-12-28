#!/usr/bin/env bash
# Installs a pinned gitleaks on a GitHub runner, after checking its checksum
set -euo pipefail

version=8.30.1
sha256=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
archive="$RUNNER_TEMP/gitleaks.tar.gz"

curl -fsSL -o "$archive" \
  "https://github.com/gitleaks/gitleaks/releases/download/v$version/gitleaks_${version}_linux_x64.tar.gz"
echo "$sha256  $archive" | sha256sum --check --quiet
mkdir -p "$RUNNER_TEMP/gitleaks"
tar -xzf "$archive" -C "$RUNNER_TEMP/gitleaks" gitleaks
echo "$RUNNER_TEMP/gitleaks" >> "$GITHUB_PATH"
