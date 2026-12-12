"""Data files for the Metro Economic Atlas's Metro Viewer (docs/specs/layers.md, Interface; docs/specs/atlas-indicators.md).

The Metro Viewer (js/metro-view.js) shows one metro area at a time, drilled down to subregions, districts and atlas units,
with the 50 Context and Outcomes indicators (pillar points come from data/geo/units.json, build_atlas_geo.py). This
script gathers the files it reads into one folder, published under data/places/ in the atlas (the folder keeps the
view's first name, Places):
  indicators.json        atlas/indicators.json, unchanged
  districts.geojson      metros/districts.geojson      } coordinates rounded to 0.0001 degrees (about 10 m; rings that collapse are dropped) and
  subregions.geojson     metros/subregions.geojson     } properties the view does not read dropped; shapes are
  metro_units.geojson    metros/metro_units.geojson    } otherwise unchanged
  subareas.geojson       pieces/subareas.geojson       }
  communities/           atlas/communities/ (build_community_files.py: one file per metro and its peers file), copied
usage: python3 build_atlas_places.py --out DIR
"""
import argparse, json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
KEEP = {
    "metros/districts.geojson": ["district_id", "cbsa", "cbsa_title", "subregion_id", "name", "pop2025", "units", "district_view",
                                 "work_inside", "members"],
    "metros/subregions.geojson": ["subregion_id", "cbsa", "cbsa_title", "name", "pop2025", "units", "districts", "district_view",
                                  "work_inside"],
    "metros/metro_units.geojson": ["unit_id", "cbsa"],
    "pieces/subareas.geojson": ["subarea_id", "piece_id", "county_fips", "name", "puma_geoid", "kind", "pop2020", "district_id"],
}
COPY = ["atlas/indicators.json"]


def rnd(c, nd=4):
    if isinstance(c[0], (int, float)):
        return [round(c[0], nd), round(c[1], nd)]
    out = [rnd(x, nd) for x in c]
    if out and isinstance(out[0][0], (int, float)):  # a ring: drop points repeated by the rounding
        out = [p for i, p in enumerate(out) if i == 0 or p != out[i - 1]]
    return out


def clean(g):
    """A rounded geometry without the rings the rounding collapsed (fewer than 4 points: slivers of a few metres, which
    d3 cannot draw and which blanked whole metro maps, e.g. Minneapolis-St. Paul's 33460-D01). A polygon whose outer ring
    collapsed is dropped with its holes. Returns (geometry, rings dropped)."""
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    out, dropped = [], 0
    for p in polys:
        if len(p[0]) < 4:
            dropped += len(p); continue
        keep = [p[0]] + [r for r in p[1:] if len(r) >= 4]
        dropped += len(p) - len(keep); out.append(keep)
    if not out:
        raise ValueError("a geometry collapsed entirely under rounding")
    return ({"type": "Polygon", "coordinates": out[0]} if len(out) == 1 else {"type": "MultiPolygon", "coordinates": out}), dropped


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    for src in COPY:
        shutil.copyfile(os.path.join(R, src), os.path.join(a.out, os.path.basename(src)))
    for src, keep in KEEP.items():
        j = json.load(open(os.path.join(R, src)))
        feats, dropped = [], 0
        for f in j["features"]:
            g, d = clean({"type": f["geometry"]["type"], "coordinates": rnd(f["geometry"]["coordinates"])})
            feats.append({"type": "Feature", "properties": {k: f["properties"].get(k) for k in keep}, "geometry": g}); dropped += d
        if dropped:
            print(f"{os.path.basename(src)}: {dropped} ring(s) collapsed by rounding dropped")
        json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(a.out, os.path.basename(src)), "w"),
                  separators=(",", ":"))
    if os.path.isdir(os.path.join(HERE, "communities")):   # community areas (2026-12-02)
        shutil.copytree(os.path.join(HERE, "communities"), os.path.join(a.out, "communities"), dirs_exist_ok=True)
    for n in sorted(os.listdir(a.out)):
        q = os.path.join(a.out, n)
        print(f"{n}: {(sum(os.path.getsize(os.path.join(q, x)) for x in os.listdir(q)) if os.path.isdir(q) else os.path.getsize(q)) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
