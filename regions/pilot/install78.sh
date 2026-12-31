#!/bin/bash
# Geography release 3.47 (San Juan review): Puerto Rico districts from reviewed municipio groups (pr_districts.py) over
# release 3.46. No tract edits: the metro areas outside Puerto Rico install from pilot/out77r as in 3.46.
# usage: CACHE=<cache dir> bash regions/pilot/install78.sh   (from a clean 3.46 tree)
set -eo pipefail
cd "$(dirname "$0")/.."
export GEO_VERSION=3.47 PILOT_OUT=out77r
cd pieces && echo 3.47 > VERSION
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 ../pilot/pr_districts.py --cache "$CACHE"
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.47 | tail -2
test -d releases/3.47 || { echo "release 3.47 not written: stop"; exit 1; }
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
