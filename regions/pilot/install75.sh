#!/bin/bash
# Geography release 3.44 (Milwaukee review): install from pilot/out75/final (fix75.py) over release 3.43.
# usage: CACHE=<cache dir> bash regions/pilot/install75.sh   (from a clean 3.43 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.44 PILOT_OUT=out75r
python3 pilot/prep75.py
cd pieces && echo 3.44 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.44 | tail -2
test -d releases/3.44 || { echo "release 3.44 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
