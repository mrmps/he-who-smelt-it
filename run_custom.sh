#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p tmp output
python3 simulate.py --config "${1:-cabin.json}" --out runs/custom
python3 pack.py runs/custom
node lab/build.mjs output/Custom.html
printf '%s\n' "Open output/Custom.html to inspect this run."
