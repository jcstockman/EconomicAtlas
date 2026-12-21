#!/bin/bash
# Geography release 3.7 (Chicago review): install from pilot/out38/final (fix38.py) over release 3.6.
# usage: CACHE=<cache dir> bash regions/pilot/install38.sh   (from a clean 3.6 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.7 PILOT_OUT=out38r
python3 pilot/prep38.py
cd pieces && echo 3.7 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.7 | tail -2
test -d releases/3.7 || { echo "release 3.7 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
