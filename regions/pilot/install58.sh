#!/bin/bash
# Geography release 3.27 (Charlotte review): install from pilot/out58/final (fix58.py) over release 3.26.
# usage: CACHE=<cache dir> bash regions/pilot/install58.sh   (from a clean 3.26 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.27 PILOT_OUT=out58r
python3 pilot/prep58.py
cd pieces && echo 3.27 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.27 | tail -2
test -d releases/3.27 || { echo "release 3.27 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
