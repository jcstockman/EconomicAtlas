#!/bin/bash
# Geography release 3.30 (Sacramento review): install from pilot/out61/final (fix61.py) over release 3.29.
# usage: CACHE=<cache dir> bash regions/pilot/install61.sh   (from a clean 3.29 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.30 PILOT_OUT=out61r
python3 pilot/prep61.py
cd pieces && echo 3.30 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.30 | tail -2
test -d releases/3.30 || { echo "release 3.30 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
