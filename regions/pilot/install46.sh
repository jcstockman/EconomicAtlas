#!/bin/bash
# Geography release 3.15 (Boston review): install from pilot/out46/final (fix46.py) over release 3.14.
# usage: CACHE=<cache dir> bash regions/pilot/install46.sh   (from a clean 3.14 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.15 PILOT_OUT=out46r
python3 pilot/prep46.py
cd pieces && echo 3.15 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.15 | tail -2
test -d releases/3.15 || { echo "release 3.15 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
