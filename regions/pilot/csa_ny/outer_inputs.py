"""CSA integration, New York CSA (408): tract inputs for its outer member counties (docs/specs/csa-integration.md).

Mercer NJ (Trenton-Princeton), Ulster NY (Kingston), Sullivan NY (Monticello), Pike PA (Hemlock Farms). For each 2020
tract: 2020 residents (TIGERweb blocks), the town (county subdivision) holding most of them, the incorporated place or
CDP holding most, a 2025 estimate (the county's 2025 residents shared by 2020 residents: a draft value; the install uses
the sub-county estimates), LODES 2024 jobs, land, internal point and touching tracts (a shared line of 150 m or more on
the 2020 cartographic boundaries). Writes outer_tracts.csv and outer_adjacency.csv here.
usage: python3 outer_inputs.py --cache DIR
"""
import argparse, collections, csv, io, json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..", "..")
sys.path.insert(0, R + "/pieces"); sys.path.insert(0, R + "/keys"); sys.path.insert(0, R + "/atlas")
import build_crosswalk as bx  # noqa: E402

COUNTIES = {"34021": "Mercer, NJ", "36111": "Ulster, NY", "36105": "Sullivan, NY", "42103": "Pike, PA"}
ST = {"34": "NJ", "36": "NY", "42": "PA"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    import build_community_areas as bca, tract_sources as tsrc
    from shapely.ops import transform
    import pyproj
    tracts = sorted(r["tract_geoid"] for r in csv.DictReader(open(R + "/units/crosswalk_tract_unit.csv")) if r["county_fips"] in COUNTIES)
    # blocks, towns and places
    blk = {c: bca.county_blocks(c) for c in COUNTIES}
    mcd, plc = {}, {}
    for s2, ab in ST.items():
        z = zipfile.ZipFile(bx.fetch(f"https://www2.census.gov/geo/docs/maps-data/data/baf2020/BlockAssign_ST{s2}_{ab}.zip"))
        for kind, out in (("MCD", mcd), ("INCPLACE_CDP", plc)):
            with z.open(f"BlockAssign_ST{s2}_{ab}_{kind}.txt") as fh:
                rd = csv.reader(io.TextIOWrapper(fh)); next(rd)
                for row in rd:
                    b, *rest = row[0].split("|")
                    if b[:5] in COUNTIES:
                        out[b] = (s2 + rest[0] + rest[1]) if kind == "MCD" else (s2 + rest[0] if rest[0] else "")
    gname = {}
    for f in ("2020_Gaz_cousubs_national.zip", "2020_Gaz_place_national.zip"):
        z = zipfile.ZipFile(os.path.join(a.cache, f))
        with z.open(z.namelist()[0]) as fh:
            rd = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [c.strip() for c in next(rd)]
            gi, ni = h.index("GEOID"), h.index("NAME")
            for row in rd:
                if row[gi][:2] in ST:
                    gname[row[gi]] = row[ni].strip()
    p20, town, place = collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for c, bs in blk.items():
        for g, pop, lat, lon in bs:
            t = g[:11]; p20[t] += pop
            town[t][mcd.get(g, "")] += pop + 1e-6; place[t][plc.get(g, "")] += pop + 1e-6
    # 2025 draft estimates: the county's residents (atlas indicators, units level) shared by 2020 residents
    ind = json.load(open(R + "/atlas/indicators.json")); pi = [c["id"] for c in ind["catalogue"]].index("pop2025")
    c20 = collections.Counter()
    for t in tracts: c20[t[:5]] += p20[t]
    p25 = {t: ind["levels"]["units"][t[:5]][pi] * p20[t] / c20[t[:5]] if c20[t[:5]] else 0 for t in tracts}
    jobs = tsrc.tract_jobs(tracts)
    geo = bx.land_tracts(set(COUNTIES))
    T = pyproj.Transformer.from_crs(4326, 5070, always_xy=True).transform
    pg = {t: transform(T, geo[t]) for t in tracts if t in geo}
    rows = []
    for t in tracts:
        tw = town[t].most_common(1)[0][0] if town[t] else ""; pl = place[t].most_common(1)[0][0] if place[t] else ""
        g = geo.get(t); pt = g.representative_point() if g is not None else None
        rows.append(dict(t=t, county=t[:5], pop2020=p20[t], pop2025=round(p25[t], 1), jobs=jobs.get(t, 0), land_km2=round(pg[t].area / 1e6, 3) if t in pg else 0,
                         x=round(pt.x, 5) if pt else "", y=round(pt.y, 5) if pt else "", town=tw, town_name=gname.get(tw, ""), place=pl, place_name=gname.get(pl, "")))
    w = csv.DictWriter(open(os.path.join(HERE, "outer_tracts.csv"), "w", newline=""), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    adj = []
    ks = sorted(pg)
    for i, u in enumerate(ks):
        bu = pg[u].buffer(1)
        for v in ks[i + 1:]:
            if not bu.intersects(pg[v]):
                continue
            L = pg[u].boundary.intersection(pg[v].buffer(1)).length
            if L >= 150:
                adj.append(dict(a=u, b=v, shared_m=round(L)))
    w = csv.DictWriter(open(os.path.join(HERE, "outer_adjacency.csv"), "w", newline=""), fieldnames=["a", "b", "shared_m"]); w.writeheader(); w.writerows(adj)
    print(len(rows), "tracts,", sum(r["pop2020"] for r in rows), "residents 2020,", len(adj), "touching pairs;", len({r["town"] for r in rows}), "towns")


if __name__ == "__main__":
    main()
