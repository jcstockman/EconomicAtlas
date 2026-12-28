#!/bin/bash
# Geography release 3.33 (Las Vegas review): install from pilot/out64/final (fix64.py) over release 3.32.
# usage: CACHE=<cache dir> bash regions/pilot/install64.sh   (from a clean 3.32 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.33 PILOT_OUT=out64r
python3 pilot/prep64.py
cd pieces && echo 3.33 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.33 | tail -2
test -d releases/3.33 || { echo "release 3.33 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
