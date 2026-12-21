#!/bin/bash
# Geography release 3.8 (Dallas-Fort Worth review): install from pilot/out39/final (fix39.py) over release 3.7.
# usage: CACHE=<cache dir> bash regions/pilot/install39.sh   (from a clean 3.7 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.8 PILOT_OUT=out39r
python3 pilot/prep39.py
cd pieces && echo 3.8 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.8 | tail -2
test -d releases/3.8 || { echo "release 3.8 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
