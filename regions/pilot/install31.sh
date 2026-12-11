#!/bin/bash
# Geography release 3.1 (coherence run): install from the reviewed candidate (pilot/out31d/final) over release 3.0.
# usage: CACHE=<cache dir> bash regions/pilot/install31.sh   (from a clean 3.0 tree)
set -e
cd "$(dirname "$0")/.."
export GEO_VERSION=3.1 PILOT_OUT=out31r
python3 pilot/prep31.py
cd pieces
python3 release30.py --cache "$CACHE" | tail -2
python3 release30.py --names --cache "$CACHE" | tail -1
python3 build_demographics.py --cache "$CACHE" | tail -1
python3 build_geojson.py --cache "$CACHE" | tail -1
python3 release.py --cache "$CACHE" --version 3.1 | tail -2
python3 ../units/build_units.py --cache "$CACHE" | tail -1
python3 release30.py --pops --cache "$CACHE" | tail -1
cd ../metros && python3 check_metros.py --cache "$CACHE" | grep -v "^note"
