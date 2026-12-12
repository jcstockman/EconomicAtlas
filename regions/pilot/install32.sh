#!/bin/bash
# Geography release 3.2 (review flags fixed): install from pilot/out32/final (fix32.py) over release 3.1.
# usage: CACHE=<cache dir> bash regions/pilot/install32.sh   (from a clean 3.1 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.2 PILOT_OUT=out32r
python3 pilot/prep32.py
cd pieces
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.2 | tail -2
test -d releases/3.2 || { echo "release 3.2 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
