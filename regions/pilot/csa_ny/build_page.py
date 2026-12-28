"""Review page data for the New York CSA draft (draft_tracts.csv, draft_areas.csv): new areas' shapes (dissolved 2020
tract land polygons), the CSA's covered metros' districts for context, and the draft CSA sub-metros.
usage: python3 build_page.py --cache DIR --app APPDIR   (APPDIR: a built atlas app, for districts.geojson)"""
import argparse, collections, csv, json, os, sys
from shapely.geometry import mapping, shape
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..", "..")
sys.path.insert(0, R + "/pieces"); import build_crosswalk as bx  # noqa: E402

CSA_SM = [("Mercer County (Trenton-Princeton)", ["45940"], []), ("Mid-Hudson & Catskills", ["28880", "28740", "33910"], []),
          ("Fairfield County", ["14860"], []), ("Passaic, Morris, Sussex & Pike", ["25770"], ["35620-S37"])]
TITLE = {"45940": "Trenton-Princeton, NJ", "28740": "Kingston, NY", "33910": "Monticello, NY", "25770": "Hemlock Farms, PA"}
KIND = {"45940": "metro area", "28740": "metro area", "33910": "micro area", "25770": "micro area"}


def rnd(g, tol=0.0006):
    g = g.simplify(tol, preserve_topology=True)
    def r(c): return [r(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 4), round(c[1], 4)]
    m = mapping(g); return {"type": m["type"], "coordinates": r(m["coordinates"])}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--app", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    D = list(csv.DictReader(open(os.path.join(HERE, "draft_tracts.csv")))); A = list(csv.DictReader(open(os.path.join(HERE, "draft_areas.csv"))))
    geo = bx.land_tracts({"34021", "36111", "36105", "42103"})
    by = collections.defaultdict(list)
    for r in D:
        for k in ("community_id", "subdistrict_id", "district_id", "cbsa"): by[r[k]].append(geo[r["tract_geoid"]])
    feats = {}
    for x in A:
        feats.setdefault(x["level"], []).append({"type": "Feature", "properties": {"id": x["id"], "name": x["name"], "cbsa": x["cbsa"], "parent": x["parent"], "pop": int(x["pop2025"]), "jobs": int(x["jobs"]), "towns": x["members"]}, "geometry": rnd(unary_union(by[x["id"]]))})
    dj = json.load(open(os.path.join(a.app, "data/places/districts.geojson")))
    ctx = [f for f in dj["features"] if f["properties"]["cbsa"] in ("35620", "14860", "28880")]
    sub = {r["subregion_id"]: r["name"] for r in csv.DictReader(open(R + "/metros/subregions.csv"))}
    cdist = [{"type": "Feature", "properties": {"id": f["properties"]["district_id"], "name": f["properties"]["name"], "cbsa": f["properties"]["cbsa"], "sm": f["properties"].get("subregion_id") or "", "pop": f["properties"]["pop2025"]}, "geometry": rnd(shape(f["geometry"]), 0.001)} for f in ctx]
    # CSA sub-metros: New York's sub-metros as they are; the outer and small members grouped as in CSA_SM
    sms = []
    for s, nm in sub.items():
        if s.startswith("35620-") and s != "35620-S37":
            g = unary_union([shape(f["geometry"]) for f in ctx if f["properties"].get("subregion_id") == s])
            sms.append({"type": "Feature", "properties": {"id": s, "name": nm, "new": False, "pop": sum(f["properties"]["pop2025"] for f in ctx if f["properties"].get("subregion_id") == s)}, "geometry": rnd(g, 0.001)})
    for i, (nm, cbs, keep) in enumerate(CSA_SM):
        gs = [shape(f["geometry"]) for f in ctx if f["properties"]["cbsa"] in cbs or f["properties"].get("subregion_id") in keep] + [unary_union(by[c]) for c in cbs if c in by]
        pop = sum(f["properties"]["pop2025"] for f in ctx if f["properties"]["cbsa"] in cbs or f["properties"].get("subregion_id") in keep) + sum(int(x["pop2025"]) for x in A if x["level"] == "district" and x["cbsa"] in cbs)
        sms.append({"type": "Feature", "properties": {"id": f"C408-SM{i + 1}", "name": nm, "new": True, "pop": pop, "members": cbs + keep}, "geometry": rnd(unary_union(gs), 0.001)})
    out = {"title": "New York CSA: outer areas (draft)", "cbsas": [{"cbsa": c, "title": TITLE[c], "kind": KIND[c], "pop": sum(int(x["pop2025"]) for x in A if x["level"] == "district" and x["cbsa"] == c)} for c in TITLE],
           "new": feats, "context": cdist, "csa_sm": sms}
    json.dump(out, open(os.path.join(HERE, "page", "csa_ny.json"), "w"), separators=(",", ":"))
    print({k: len(v) for k, v in feats.items()}, len(cdist), len(sms), round(os.path.getsize(os.path.join(HERE, "page", "csa_ny.json")) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
