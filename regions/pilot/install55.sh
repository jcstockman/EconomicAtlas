#!/bin/bash
# Geography release 3.24 (Baltimore review): install from pilot/out55/final (fix55.py) over release 3.23.
# usage: CACHE=<cache dir> bash regions/pilot/install55.sh   (from a clean 3.23 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.24 PILOT_OUT=out55r
python3 pilot/prep55.py
cd pieces && echo 3.24 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.24 | tail -2
test -d releases/3.24 || { echo "release 3.24 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
