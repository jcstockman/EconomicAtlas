#!/bin/bash
# Geography release 3.3 (Los Angeles review): install from pilot/out33/final (fix33.py) over release 3.2.
# usage: CACHE=<cache dir> bash regions/pilot/install33.sh   (from a clean 3.2 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.3 PILOT_OUT=out33r
python3 pilot/prep33.py
cd pieces
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.3 | tail -2
test -d releases/3.3 || { echo "release 3.3 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
