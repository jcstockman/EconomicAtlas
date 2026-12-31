"""Puerto Rico districts from reviewed municipio groups (geography release 3.47, the San Juan review of 2026-12-31).

Puerto Rico has no sub-districts or community areas: its districts are groups of whole municipios (atlas county units),
built by metros/build_metros.py and left unchanged by pieces/release30.py, so the tract-level edit pipeline (fixNN.py)
cannot change them. This step rewrites one Puerto Rico area's rows in the metro files from a list of municipio groups:
  metros/crosswalk_unit_metro.csv   district_id of each municipio
  metros/districts.csv              one row per district (name, members, residents, units, work_inside from the ACS
                                    2016-2020 county-to-county commuting flows, as build_metros.py computes it)
  metros/districts.geojson          the districts' shapes, dissolved from the municipios (metros/metro_units.geojson)
  metros/metro_units.geojson        district_id of each municipio
  metros/metro_registry.csv         new district IDs (anchor: the largest municipio), status active
  metros/metro_names.csv            the reviewed names
Run after release30.py (and its --names pass) in the installer, before release.py and build_units.py.
usage (from regions/): python3 pilot/pr_districts.py --cache DIR
"""
import argparse, collections, csv, json, os, sys
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, ".."); M = os.path.join(R, "metros")
VERSION = os.environ.get("GEO_VERSION", "3.47")
CB = "41980"
# (district ID, name, municipios, note) from pilot/sju_review/build.py; the owner's verdict: the draft, draft names
GROUPS = [
    ("41980-D01", "San Juan, Guaynabo & Cataño", ["San Juan", "Guaynabo", "Cataño"],
     "The capital and its two neighbours on San Juan Bay (San Juan review, 3.47)"),
    ("41980-D02", "Bayamón & the Toas", ["Bayamón", "Toa Baja", "Toa Alta", "Dorado", "Naranjito"],
     "Bayamón with Toa Baja and Toa Alta ('the Toas'), Dorado and Naranjito (San Juan review, 3.47)"),
    ("41980-D03", "Caguas, Cayey & Humacao", ["Caguas", "Humacao", "Cayey", "Gurabo", "Cidra", "San Lorenzo", "Juncos",
                                              "Las Piedras", "Yabucoa", "Aibonito", "Naguabo", "Maunabo", "Aguas Buenas"],
     "Caguas valley, Cayey mountains and Humacao on the east coast; Aguas Buenas joins from the San Juan district (San Juan review, 3.47)"),
    ("41980-D04", "Carolina & the Northeast", ["Carolina", "Trujillo Alto", "Río Grande", "Canóvanas", "Fajardo", "Loíza",
                                               "Luquillo", "Ceiba"],
     "Carolina and the northeast coast to Fajardo and Ceiba (San Juan review, 3.47)"),
    ("41980-D05", "North Coast & Central Mountains", ["Vega Baja", "Manatí", "Corozal", "Vega Alta", "Barranquitas", "Morovis",
                                                      "Barceloneta", "Orocovis", "Comerío", "Ciales", "Florida"],
     "North Coast = Costa Norte; Central Mountains = the Cordillera Central towns (San Juan review, 3.47)"),
]


def rd(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def wr(p, rows, cols):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)


def bx_round(o):
    if isinstance(o, float):
        return round(o, 5)
    if isinstance(o, (list, tuple)):
        return [bx_round(x) for x in o]
    if isinstance(o, dict):
        return {k: bx_round(v) for k, v in o.items()}
    return o


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args()
    sys.path[:0] = [os.path.join(R, "pieces"), M]
    import build_crosswalk as bx
    bx.CACHE = a.cache
    import build_metros as bm

    xw = rd(os.path.join(M, "crosswalk_unit_metro.csv")); xcols = list(xw[0])
    mine = [r for r in xw if r["cbsa"] == CB]
    mg = json.load(open(os.path.join(M, "metro_units.geojson")))
    name = {f["properties"]["unit_id"]: f["properties"]["name"] for f in mg["features"] if f["properties"].get("cbsa") == CB}
    short = {u: n.replace(" Municipio", "") for u, n in name.items()}
    byn = {v: k for k, v in short.items()}
    new = {}
    for d, _, ms, _ in GROUPS:
        for m in ms:
            if m not in byn:
                raise SystemExit(f"pr_districts: unknown municipio {m}")
            new[byn[m]] = d
    if set(new) != {r["unit_id"] for r in mine}:
        raise SystemExit(f"pr_districts: groups do not cover the area: {sorted(set(new) ^ {r['unit_id'] for r in mine})}")
    pop = {r["unit_id"]: int(float(r["pop2025"])) for r in mine}
    for r in xw:
        if r["cbsa"] == CB:
            r["district_id"] = new[r["unit_id"]]
    wr(os.path.join(M, "crosswalk_unit_metro.csv"), xw, xcols)

    flows, jobs_of = bm.acs_flows(set(new))
    def work_inside(ks):
        ks = set(ks); tot = sum(jobs_of[k] for k in ks)
        return round(sum(n for (h, w), n in flows.items() if h in ks and w in ks) / tot, 4) if tot else ""

    D = rd(os.path.join(M, "districts.csv")); dcols = list(D[0])
    old = {r["district_id"]: r for r in D if r["cbsa"] == CB}
    tmpl = next(iter(old.values()))
    rows = []
    for d, nm, ms, _ in GROUPS:
        ks = sorted((byn[m] for m in ms), key=lambda k: -pop[k])
        r = dict(tmpl)
        r.update({"district_id": d, "subregion_id": "", "name": nm, "name_source": "curated",
                  "auto_name": f"{name[ks[0]]} / {name[ks[1]]} (+{len(ks) - 2})" if len(ks) > 2 else " / ".join(name[k] for k in ks),
                  "pop2025": str(sum(pop[k] for k in ks)), "units": str(len(ks)), "district_view": "True",
                  "work_inside": str(work_inside(ks)), "size_exception": "False",
                  "members": "; ".join(name[k] for k in ks), "subdistricts": "", "outlying_towns": ""})
        rows.append(r)
    out, done = [], False
    for r in D:
        if r["cbsa"] == CB:
            if not done:
                out.extend(rows); done = True
            continue
        out.append(r)
    wr(os.path.join(M, "districts.csv"), out, dcols)

    geo = {f["properties"]["unit_id"]: shape(f["geometry"]) for f in mg["features"] if f["properties"].get("cbsa") == CB}
    for f in mg["features"]:
        if f["properties"].get("cbsa") == CB:
            f["properties"]["district_id"] = new[f["properties"]["unit_id"]]
    json.dump(mg, open(os.path.join(M, "metro_units.geojson"), "w"), separators=(",", ":"))
    dg = json.load(open(os.path.join(M, "districts.geojson")))
    keep = [f for f in dg["features"] if f["properties"].get("cbsa") != CB]
    pkeys = list(next(f for f in dg["features"] if f["properties"].get("cbsa") == CB)["properties"])
    feats = []
    for r in rows:
        ks = [k for k in new if new[k] == r["district_id"]]
        g = unary_union([geo[k].buffer(0.0005) for k in ks]).buffer(-0.0005)
        props = {}
        for k in pkeys:
            v = r.get(k, "")
            props[k] = int(v) if k in ("pop2025", "units") else (v == "True" if k == "district_view" else
                       (float(v) if k == "work_inside" and v != "" else v))
        feats.append({"type": "Feature", "properties": props, "geometry": bx_round(mapping(g.simplify(0.001)))})
    json.dump({"type": "FeatureCollection", "features": feats + keep}, open(os.path.join(M, "districts.geojson"), "w"),
              separators=(",", ":"))

    reg = rd(os.path.join(M, "metro_registry.csv")); rcols = list(reg[0])
    have = {r["id"] for r in reg}
    for d, _, ms, _ in GROUPS:
        anchor = max((byn[m] for m in ms), key=lambda k: pop[k])
        if d in have:
            for r in reg:
                if r["id"] == d:
                    r["anchor_unit"] = anchor; r["status"] = "active"
        else:
            reg.append({"id": d, "level": "district", "cbsa": CB, "anchor_unit": anchor, "status": "active",
                        "since_version": VERSION, "basis": "units"})
    wr(os.path.join(M, "metro_registry.csv"), reg, rcols)

    nmr = rd(os.path.join(M, "metro_names.csv")); ncols = list(nmr[0])
    nmr = [r for r in nmr if not (r["level"] == "district" and r["id"].startswith(CB + "-"))]
    nmr += [{"id": d, "level": "district", "name": nm, "confidence": "high", "note": note} for d, nm, _, note in GROUPS]
    wr(os.path.join(M, "metro_names.csv"), nmr, ncols)
    for r in rows:
        print(f"{r['district_id']} {r['name']}: {int(r['pop2025']):,} residents, {r['units']} municipios, work inside {r['work_inside']}")


if __name__ == "__main__":
    main()
