#!/bin/bash
# SPDX-License-Identifier: AGPL-3.0-only
# Build Marmota Office: pinned ElixirOffice sources + our patches, icons and name.
#
#   scripts/build.sh prepare           fetch, patch, build the interface, assemble the app folder (Linux)
#   scripts/build.sh package <target>  linux | windows (electron-builder; run it on that system)
#
# The interface (web-apps) and the desktop shell are built from source. Everything we do not change
# (editor engines, converter, fonts, dictionaries) comes from the official ElixirOffice release
# named in upstream.json, checked by its SHA-256.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${WORK:-$ROOT/work}"
pin() { node -e 'console.log(process.argv[2].split("/").reduce((o,k)=>o[k],require(process.argv[1])))' "$ROOT/upstream.json" "$1"; }

checkout() { # name: a clean tree at the pinned commit with our patches applied
  local dir="$WORK/$1" commit; commit="$(pin "$1/commit")"
  if [ ! -d "$dir/.git" ]; then
    git init -q "$dir"
    git -C "$dir" remote add origin "$(pin "$1/repository")"
  fi
  git -C "$dir" cat-file -e "$commit^{commit}" 2>/dev/null || git -C "$dir" fetch -q --depth 1 origin "$commit"
  git -C "$dir" checkout -q -f "$commit"
  git -C "$dir" clean -q -fd
  local patch
  for patch in "$ROOT/patches/$1"/*.patch; do
    [ -e "$patch" ] || continue
    git -C "$dir" apply --index "$patch" || { echo "Patch does not apply: $patch" >&2; exit 1; }
  done
}

intos() { # the fonts for documents set in Aptos, see fonts.py
  local list="$ROOT/scripts/intos.sha256" commit sum file host; commit="$(pin intos/commit)"
  mkdir -p "$WORK/intos/fonts"
  if ! (cd "$WORK/intos" && grep -v '^#' "$list" | sha256sum -c --status 2>/dev/null); then
    while read -r sum file; do
      case "$file" in fonts/*) host=https://media.githubusercontent.com/media ;; *) host=https://raw.githubusercontent.com ;; esac
      curl -fsSL --retry 4 -o "$WORK/intos/$file" "$host/muglug/intos/$commit/$file"
    done < <(grep -v '^#' "$list")
    (cd "$WORK/intos" && grep -v '^#' "$list" | sha256sum -c --quiet --strict) || { echo "Intos checksum mismatch" >&2; exit 1; }
  fi
}

electron() { # a newer Electron than the one of ElixirOffice, if upstream.json names one (see updates.py)
  local new old; new="$(node -e 'console.log(require(process.argv[1]).electron?.version??"")' "$ROOT/upstream.json")"
  [ -n "$new" ] || return 0
  old="$(node -p 'require(process.argv[1]).devDependencies.electron' "$WORK/app/package.json")"
  echo "== Electron $new instead of $old"
  (cd "$WORK/app" && sed -i "s/${old//./\\.}/$new/" package.json update-policy.cjs update-production-qualification.cjs &&
    npm install --package-lock-only --no-audit --no-fund --silent)
}

prepare() {
  mkdir -p "$WORK"
  echo "== sources"
  checkout product; checkout web-apps
  echo "== release files"
  local image="$WORK/release.AppImage"
  if ! echo "$(pin release/sha256)  $image" | sha256sum -c --status 2>/dev/null; then
    curl -fsSL --retry 4 -o "$image" "$(pin release/url)"
    echo "$(pin release/sha256)  $image" | sha256sum -c --status || { echo "Release checksum mismatch" >&2; exit 1; }
  fi
  intos
  rm -rf "$WORK/release" && mkdir "$WORK/release"
  chmod +x "$image"
  (cd "$WORK/release" && "$image" --appimage-extract 'resources/*' >/dev/null)
  local official="$WORK/release/squashfs-root/resources"
  echo "== theme and icons"
  rm -rf "$WORK/web-apps/theme/elixiroffice"
  mkdir -p "$WORK/web-apps/theme"
  cp -R "$WORK/product/branding/web-apps/theme/elixiroffice" "$WORK/web-apps/theme/"
  python3 "$ROOT/scripts/icons.py" "$WORK/web-apps/theme/elixiroffice/assets/icons/toolbar"
  python3 "$ROOT/scripts/brand.py" theme "$WORK/web-apps/theme/elixiroffice"
  echo "== interface"
  rm -rf "$WORK/out"
  (cd "$WORK/web-apps/build" && npm ci --no-audit --no-fund --silent &&
    BUILD_ROOT="$WORK/out" PRODUCT_VERSION="$(pin web-apps/productVersion)" BUILD_NUMBER="$(pin web-apps/buildNumber)" \
    COMPANY_NAME="Marmota Office" THEME=elixiroffice node scripts/build-pipeline.js)
  echo "== app folder"
  rm -rf "$WORK/app" && mkdir "$WORK/app"
  cp -R "$WORK/product/desktop/." "$WORK/app/"
  rm -rf "$WORK/app/node_modules" "$WORK/app/dist"
  electron
  cp -R "$official/assets" "$WORK/app/assets"
  python3 "$ROOT/scripts/fonts.py" "$WORK/app/assets" "$WORK/intos"
  python3 "$ROOT/scripts/words.py" "$WORK/app/assets" "$ROOT/words"
  python3 "$ROOT/scripts/brand.py" app "$WORK/app" "$WORK/out/web-apps" "$ROOT"
  echo "Ready: $WORK/app"
}

package() {
  cd "$WORK/app"
  npm ci --no-audit --no-fund
  export CSC_IDENTITY_AUTO_DISCOVERY=false
  if [ "$1" = linux ]; then # start the app through marmota-display, see linux/
    mkdir -p linux-files
    cc -O2 -Wall -Wextra -o linux-files/marmota-display "$ROOT/linux/marmota-display.c"
    install -m 755 "$ROOT/linux/marmota" linux-files/marmota
  fi
  case "$1" in
    windows) npx electron-builder --win nsis zip --x64 --publish never ;;
    linux) npx electron-builder --linux ${LINUX_TARGETS:-tar.gz} --x64 --publish never ;;
    *) echo "linux or windows" >&2; exit 1 ;;
  esac
}

case "${1:-}" in prepare) prepare ;; package) package "${2:-linux}" ;; *) sed -n '3,12p' "$0"; exit 1 ;; esac
