#!/bin/bash
# Geography release 3.12 (Atlanta review): install from pilot/out43/final (fix43.py) over release 3.11.
# usage: CACHE=<cache dir> bash regions/pilot/install43.sh   (from a clean 3.11 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.12 PILOT_OUT=out43r
python3 pilot/prep43.py
cd pieces && echo 3.12 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.12 | tail -2
test -d releases/3.12 || { echo "release 3.12 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
