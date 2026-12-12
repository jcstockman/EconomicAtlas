"""Global connections (Stage D of the outcomes and pillar additions, docs/specs/outcomes-pillars-additions.md; ID global): a
context view, described and never scored.

Fields, per atlas unit, subarea and county (all additive):
  ipax, ipax_out, ipax_in  international air passengers 2025 (BTS T-100 segment summary by origin airport, data.bts.gov
                           dataset r495-tyji: outbound and inbound international passengers, U.S. and foreign carriers),
                           at the airport's FAA point (FAA AIS airports layer); n_iair airports with any
  istu, stu                international (U.S. nonresident) students and all students, 12-month unduplicated headcount
                           2023-24 (IPEDS EFFY2024, all levels: EFYNRALT, EFYTOTLT; the file's race and ethnicity columns
                           are not read), at the institution's IPEDS coordinates (HD2024)
  pop                      residents, July 1 2025 (atlas units; subareas from the subarea summary)
Points go to the atlas unit (and subarea) whose shape covers them, else the nearest unit of the same state; counties are
the sums of their units. Puerto Rico and the territories are left out, as in every view. Foreign-born residents and
recent arrivals are in People & Migration (linked from the panel, not repeated).
Writes global_counties.json and global_units.json next to this script (published as data/pillars/global/).
usage: python3 build_global.py --cache DIR
"""
import argparse, collections, csv, io, json, os, sys, urllib.parse, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

BTS = "https://data.bts.gov/resource/r495-tyji.json"
FAA = "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/US_Airport/FeatureServer/0"
EFFY = "https://nces.ed.gov/ipeds/datacenter/data/EFFY2024.zip"
HD = "https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip"
F = ["ipax", "ipax_out", "ipax_in", "n_iair", "istu", "stu", "pop"]
LABELS = {"ipax": "International air passengers 2025, outbound and inbound (BTS T-100 segment summary)",
          "ipax_out": "Outbound international air passengers 2025", "ipax_in": "Inbound international air passengers 2025",
          "n_iair": "Airports with international passenger service in 2025",
          "istu": "International (U.S. nonresident) students, 12-month headcount 2023-24 (IPEDS EFFY2024)",
          "stu": "All students, 12-month headcount 2023-24 (IPEDS EFFY2024)", "pop": "Residents, July 1 2025"}


def bts_airports():
    def run():
        q = {"$select": "origin_airport_code,sum(outbound_international_1) as o,sum(inbound_international_1) as i",
             "$where": "year='2025'", "$group": "origin_airport_code", "$limit": "5000"}
        req = urllib.request.Request(BTS + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "EconomicAtlas-build/1.0"})
        return {"r": {r["origin_airport_code"]: [float(r.get("o") or 0), float(r.get("i") or 0)] for r in json.load(urllib.request.urlopen(req))}}
    return bx.cached("bts t100 segment summary by origin airport 2025 international passengers", run, "BTS T-100 international passengers by airport")["r"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"}
    P = []
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        if f["properties"]["unit_id"] in units:
            P.append((f["properties"]["unit_id"], shape(f["geometry"])))
    tree = STRtree([g for _, g in P])
    SA = collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))
    sub_pop = {r["subarea_id"]: float(r["pop2025_est"] or 0) for r in csv.DictReader(open(os.path.join(R, "pieces", "subareas_summary.csv")))}

    def place(lon, lat, st=None):
        pt = Point(lon, lat)
        hit = [P[k][0] for k in tree.query(pt) if P[k][1].covers(pt)]
        if hit:
            u = hit[0]
        else:
            cand = [(u, g) for u, g in P if st is None or units[u]["state_fips"] == st]
            if not cand:
                return None, None
            u, g = min(cand, key=lambda x: x[1].distance(pt))
            if g.distance(pt) > 0.5:   # more than ~50 km from any unit of its state: not in the atlas
                return None, None
        sh = [s for s, g in SA.get(u, []) if g.covers(pt)]
        s = sh[0] if sh else (min(SA[u], key=lambda t: t[1].distance(pt))[0] if SA.get(u) else None)
        return u, s
    acc = collections.defaultdict(lambda: [0.0] * len(F)); I = {f: i for i, f in enumerate(F)}
    notes = collections.Counter()

    def add(u, s, vals):
        for k, v in vals.items():
            acc[u][I[k]] += v
            if s:
                acc["SA:" + s][I[k]] += v

    # airports
    bts = {c: v for c, v in bts_airports().items() if v[0] + v[1] > 0}
    pts = {}
    codes = sorted(bts)
    for i in range(0, len(codes), 100):
        where = "IDENT IN (" + ",".join("'" + x.replace("'", "''") + "'" for x in codes[i:i + 100]) + ")"
        for f in bx.arcgis(FAA, where=where, fields="IDENT,STATE"):
            if f.get("geometry"):
                pts.setdefault(f["properties"]["IDENT"], (f["geometry"]["coordinates"][:2], f["properties"].get("STATE")))
    stfips = {}
    for u in units.values():
        stfips.setdefault(u["state"], u["state_fips"])
    for c, (o, i_) in bts.items():
        if c not in pts:
            notes["airports without an FAA point (territories, foreign)"] += o + i_; continue
        (lon, lat), st = pts[c]
        u, s = place(lon, lat, stfips.get(st))
        if not u:
            notes["airport passengers outside the atlas (territories)"] += o + i_; continue
        add(u, s, {"ipax": o + i_, "ipax_out": o, "ipax_in": i_, "n_iair": 1})
    # students
    z = zipfile.ZipFile(bx.fetch(EFFY))
    ef = {}
    with z.open([n for n in z.namelist() if n.lower().endswith(".csv") and "_rv" not in n.lower()][0]) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")):
            if r["EFFYALEV"] == "1":
                ef[r["UNITID"]] = (float(r["EFYNRALT"] or 0), float(r["EFYTOTLT"] or 0))
    z = zipfile.ZipFile(bx.fetch(HD))
    with z.open(z.namelist()[0]) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")):
            if r["UNITID"] not in ef:
                continue
            nra, tot = ef[r["UNITID"]]
            try:
                lat, lon = float(r["LATITUDE"]), float(r["LONGITUD"])
            except ValueError:
                notes["students without coordinates"] += tot; continue
            u, s = place(lon, lat, r["FIPS"].zfill(2))
            if not u:
                notes["students outside the atlas (territories)"] += tot; continue
            add(u, s, {"istu": nra, "stu": tot})
    rows, subs = {}, {}
    for u, x in units.items():
        v = list(acc.get(u, [0.0] * len(F))); v[I["pop"]] = float(x["pop2025_est"]); rows[u] = v
    for k, v in acc.items():
        if k.startswith("SA:"):
            s = k[3:]; v = list(v); v[I["pop"]] = sub_pop.get(s, 0.0); subs[s] = v
    for p, lst in SA.items():   # subareas with nothing placed still need a row
        for s, _ in lst:
            if s not in subs and p in units:
                v = [0.0] * len(F); v[I["pop"]] = sub_pop.get(s, 0.0); subs[s] = v
    cty = collections.defaultdict(lambda: [0.0] * len(F))
    for u, v in rows.items():
        c = units[u]["county_fips"]
        for i, x in enumerate(v):
            cty[c][i] += x
    rnd = lambda v: [int(round(x)) for x in v]
    T = {f: sum(v[I[f]] for v in rows.values()) for f in F}
    meta = {"pillar": "global", "kind": "context", "fields": F, "field_labels": LABELS, "additive": F, "totals": T,
            "sources": {"air": "BTS T-100 segment summary by origin airport (data.bts.gov r495-tyji), 2025; FAA AIS airport points",
                        "students": "IPEDS 12-month enrollment 2023-24 (EFFY2024, all levels) and institutional characteristics (HD2024)"},
            "notes": {k: round(v) for k, v in notes.items()}}
    json.dump(dict(meta, version="1.0", unit="county (2023 FIPS), 50 states and DC: sums of atlas units",
                   rows={c: rnd(v) for c, v in sorted(cty.items())}), open(os.path.join(HERE, "global_counties.json"), "w"), separators=(",", ":"))
    json.dump(dict(meta, version="1.0 (atlas units)", unit="atlas unit; subareas from airports and campuses at their points",
                   rows={u: rnd(v) for u, v in sorted(rows.items())}, subareas={s: rnd(v) for s, v in sorted(subs.items())}),
              open(os.path.join(HERE, "global_units.json"), "w"), separators=(",", ":"))
    print(f"global: {len(cty):,} counties, {len(rows):,} units, {len(subs):,} subareas; international passengers {T['ipax'] / 1e6:.1f}M at "
          f"{T['n_iair']:.0f} airports; international students {T['istu'] / 1e3:,.0f}k of {T['stu'] / 1e6:.1f}M ({T['istu'] / T['stu']:.1%}); "
          f"left out: {dict((k, round(v)) for k, v in notes.items())}")


if __name__ == "__main__":
    main()
