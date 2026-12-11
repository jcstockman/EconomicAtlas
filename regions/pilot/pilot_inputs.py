"""Tract table for the geography pilot (docs/specs/geography-pilot.md): 2025 residents, LODES 2024 jobs, settlement type,
jurisdiction and today's ladder (community area, subarea, district, sub-metro) for every tract in the covered metros.

  jur    the incorporated place holding half or more of the tract's 2020 residents (block assignment), or outside places
         the town or township where it is a government (MCD); CDPs are not jurisdictions (kept in place/pname)
  st     settlement type (regions/atlas/tract_sources.settlement)
Writes <cache>/pilot_tracts.csv.  usage: python3 pilot_inputs.py --cache DIR
"""
import argparse, csv, io, os, pickle, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, R + "/pieces"); sys.path.insert(0, R + "/keys"); sys.path.insert(0, R + "/atlas")
import build_crosswalk as bx  # noqa: E402

GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_tracts_national.zip"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    import tract_sources as tsrc
    cw = {r["tract_geoid"]: r for r in csv.DictReader(open(R + "/pieces/crosswalk_tract_community.csv"))}
    p25 = {r["tract_geoid"]: float(r["pop2025_est"]) for r in csv.DictReader(open(R + "/pieces/tract_pop2025_metro.csv"))}
    sub = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(R + "/pieces/crosswalk_tract_subarea.csv"))}
    blk = {r["block_id"]: r for r in csv.DictReader(open(R + "/metros/district_blocks.csv"))}
    kind = {r["community_id"]: r["kind"] for r in csv.DictReader(open(R + "/pieces/community_areas_summary.csv"))}
    cou = {r["unit_id"]: r["county_fips"] for r in csv.DictReader(open(R + "/metros/crosswalk_unit_metro.csv"))}
    tracts = sorted(cw)
    z = zipfile.ZipFile(bx.fetch(GAZ)); land, pts = {}, {}
    with z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [c.strip() for c in next(r)]
        gi, li, yi, xi = h.index("GEOID"), h.index("ALAND_SQMI"), h.index("INTPTLAT"), h.index("INTPTLONG")
        for row in r:
            if row[gi] in cw:
                land[row[gi]] = float(row[li]); pts[row[gi]] = (float(row[xi]), float(row[yi]))
    pop = {t: p25.get(t, float(cw[t]["pop2020"] or 0)) for t in tracts}
    jobs = tsrc.tract_jobs(tracts)
    st, _ = tsrc.settlement(tracts, pop, land, pts, county_of=lambda g: cou.get(cw[g]["unit_id"], g[:5]))
    _, _, plc, _, gaz, _, _, _, _, _ = pickle.load(open(os.path.join(a.cache, "community_inputs.pkl"), "rb"))
    out = []
    for t in tracts:
        c = cw[t]; b = blk.get(c["community_id"], {}); pl = plc.get(t)
        jur = pl if pl and (len(pl) == 10 or not gaz.get(pl, "").endswith("CDP")) else None
        out.append(dict(t=t, metro=c["metro"], county=cou.get(c["unit_id"], t[:5]), unit=c["unit_id"], sub=sub.get(t, ""),
                        comm=c["community_id"], special=int(kind.get(c["community_id"]) == "special"), dist=b.get("district_id", ""),
                        sm=b.get("subregion_id", ""), pop=round(pop[t], 1), jobs=jobs.get(t, 0), land=land.get(t, 0.0),
                        x=pts.get(t, (0, 0))[0], y=pts.get(t, (0, 0))[1], st=st.get(t, ""), place=pl or "", jur=jur or "",
                        jname=gaz.get(jur, "") if jur else "", pname=gaz.get(pl, "") if pl else ""))
    w = csv.DictWriter(open(os.path.join(a.cache, "pilot_tracts.csv"), "w"), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print(len(out), "tracts")


if __name__ == "__main__":
    main()
