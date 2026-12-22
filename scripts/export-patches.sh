#!/bin/bash
# SPDX-License-Identifier: AGPL-3.0-only
# Rewrite patches/ from working copies in which our changes are commits on top of the pinned upstream commit.
#   scripts/export-patches.sh <web-apps checkout> <product checkout>
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export_one() {
  local base; base="$(node -e 'console.log(require(process.argv[1])[process.argv[2]].commit)' "$ROOT/upstream.json" "$1")"
  mkdir -p "$ROOT/patches/$1"; rm -f "$ROOT/patches/$1"/*.patch
  git -C "$2" format-patch -q -N --zero-commit --no-signature -o "$ROOT/patches/$1" "$base"
}
export_one web-apps "$1"
export_one product "$2"
