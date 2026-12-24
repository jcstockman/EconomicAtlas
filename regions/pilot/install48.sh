#!/bin/bash
# Geography release 3.17 (San Francisco review): install from pilot/out48/final (fix48.py) over release 3.16.
# usage: CACHE=<cache dir> bash regions/pilot/install48.sh   (from a clean 3.16 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.17 PILOT_OUT=out48r
python3 pilot/prep48.py
cd pieces && echo 3.17 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.17 | tail -2
test -d releases/3.17 || { echo "release 3.17 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
