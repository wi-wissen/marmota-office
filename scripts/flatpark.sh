#!/bin/bash
# SPDX-License-Identifier: AGPL-3.0-only
# Assemble the FlatPark package (https://flatpark.org) from flatpak/ and the app icons.
#
#   scripts/flatpark.sh <release tar.gz> <folder> [url]
#
# <folder> becomes registry/io.github.wi_wissen.MarmotaOffice of a FlatPark checkout. Without a url it is the
# address of the file in the GitHub release of version.json; the file must be the one published there.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ID=io.github.wi_wissen.MarmotaOffice
[ $# -ge 2 ] || { sed -n '3,9p' "$0"; exit 1; }
version="$(sed -E 's/.*"version": *"([^"]+)".*/\1/' "$ROOT/version.json")"
url="${3:-https://github.com/wi-wissen/marmota-office/releases/download/v$version/$(basename "$1")}"
sum="$(sha256sum "$1" | cut -d' ' -f1)" size="$(stat -c %s "$1")"
mkdir -p "$2"
cp "$ROOT"/flatpak/* "$2/"
cp "$ROOT/icons/app/gnome/suite.svg" "$2/$ID.svg"
for kind in Documents Spreadsheets Presentations; do cp "$ROOT/icons/app/gnome/${kind,}.svg" "$2/$ID.$kind.svg"; done
for icon in "$ROOT"/icons/files/gnome/{documents,spreadsheets,presentations}*.svg; do cp "$icon" "$2/$ID.file-$(basename "$icon")"; done
sed -i -E "/# placeholder/d; s|^( *url: ).*|\1$url|; s|^( *sha256: ).*|\1$sum|; s|^( *size: ).*|\1$size|" "$2/$ID.yml"
sed -i -E "s|<release version=\"[^\"]*\" date=\"[^\"]*\"|<release version=\"$version\" date=\"$(date -u +%F)\"|" "$2/$ID.metainfo.xml"
