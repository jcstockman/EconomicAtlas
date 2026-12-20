#!/bin/bash
# Geography release 3.5 (separation rule): install from pilot/out36/final (fix36.py) over release 3.4.
# usage: CACHE=<cache dir> bash regions/pilot/install36.sh   (from a clean 3.4 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.5 PILOT_OUT=out36r
python3 pilot/prep36.py
cd pieces && echo 3.5 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.5 | tail -2
test -d releases/3.5 || { echo "release 3.5 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
