#!/bin/bash
# Geography release 3.50 (Louisville review): install from pilot/out81/final (fix81.py) over release 3.49.
# usage: CACHE=<cache dir> bash regions/pilot/install81.sh   (from a clean 3.49 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.50 PILOT_OUT=out81r
python3 pilot/prep81.py
cd pieces && echo 3.50 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.50 | tail -2
test -d releases/3.50 || { echo "release 3.50 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
