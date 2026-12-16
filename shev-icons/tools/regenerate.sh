#!/usr/bin/env bash
# Rebuild every generated resource (icons in all five styles, appfilter, wallpapers) from upstream data.
# Needs: python3 with numpy + Pillow, node 18+, curl.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="$HERE/.data"; WORK="$HERE/.work"; MAIN="$HERE/../app/src/main"
mkdir -p "$DATA" "$WORK"
cd "$DATA"
SI_VERSION="${SI_VERSION:-16.41.0}"; MS_VERSION="${MS_VERSION:-0.51.0}"
[ -f arcticons_appfilter.xml ] || curl -fsSL -o arcticons_appfilter.xml \
  https://raw.githubusercontent.com/Arcticons-Team/Arcticons/main/app/src/main/res/xml/appfilter.xml
[ -d si ] || { npm pack "simple-icons@$SI_VERSION" --silent >/dev/null; mkdir si; tar xzf simple-icons-*.tgz -C si; }
[ -d ms ] || { npm pack "@material-symbols/svg-400@$MS_VERSION" --silent >/dev/null; mkdir ms; tar xzf material-symbols-svg-400-*.tgz -C ms; }
cd "$HERE"
[ -d node_modules/@resvg ] || npm install --silent
python3 build_map.py "$DATA" "$WORK/icons.json"
rm -rf "$WORK/png"
# one icon set per style (dark, color, glass, glassColor, blue), rendered in parallel
pids=()
for style in dark color glass glassColor blue; do
  node render.js "$WORK/icons.json" "$DATA" "$WORK/png/$style" 192 "$style" & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
python3 generate.py "$DATA" "$WORK/icons.json" "$WORK/png" "$MAIN"
