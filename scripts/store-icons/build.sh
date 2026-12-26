#!/usr/bin/env bash
# Regenerate the store art locally. The published site needs only the WebPs.
set -euo pipefail
cd "$(dirname "$0")"
root="$PWD"
dest="${1:-$root/../../site/ajrak/objects}"
mkdir -p "$dest"
dest="$(cd "$dest" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p meshes frames still site/ajrak/objects
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
g++ -O3 -ffast-math -march=native -std=c++17 -fopenmp "$root/render.cpp" -l:libembree4.so.4 -l:libwebp.so.7 -o render
mapfile -t slots < <(cut -d' ' -f1 "$root/views.txt")
blender -b --factory-startup --python-exit-code 1 -P "$root/models.py" -- "${slots[@]}"
while read -r slot yaw pitch name; do
  ./render "$slot" 224 1 3 20 "$yaw" "$pitch" still 94
  ./render "$slot" 176 96 3 10 "$yaw" "$pitch" frames 84
  node "$root/pack.cjs" "$slot" "$name"
done < "$root/views.txt"
cells=()
for i in $(seq -w 0 35); do
  cell="still/${i}_000.webp"
  if [[ -f "$cell" ]]; then cells+=("$cell"); else cells+=("null:"); fi
done
montage "${cells[@]}" -background none -tile 6x6 -geometry 224x224+0+0 -quality 93 site/ajrak/objects/still.webp
cp site/ajrak/objects/*.webp "$dest/"
