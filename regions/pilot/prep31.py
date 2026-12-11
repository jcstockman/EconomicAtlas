"""Geography release 3.1 (coherence run, docs/specs/geography-pilot.md): release IDs and the installer's inputs.

Reads out31d/final/tracts31.csv and names31.csv (the reviewed candidate) and the installed 3.0 files, and writes
out31r/ in the shape regions/pieces/release30.py reads (PILOT_OUT=out31r):
  geo30_tracts.csv   tract -> county, community area, sub-district, district, sub-metro, with release IDs
  names30.csv        level, id, name, source (community, subdistrict, district, submetro)
  geo30_matches.csv  identity rows (IDs are final already)
  pilot_shape_exceptions.csv   header only (the coherence run records no outlying-town exceptions)
IDs: community areas and sub-metros are unchanged (3.0 IDs). A sub-district or district that kept 90% of a 3.0 area's
activity both ways already carries its 3.0 ID; every other one takes the next number never used in its metro:
sub-districts <cbsa>-SD<nnn> after the highest 3.0 number (numbered by district, then west to east), districts
<cbsa>-D<nn> after the highest in metro_registry.csv (every status; largest first).
usage: python3 prep31.py
"""
import collections, csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
F = os.path.join(HERE, "out31d", "final"); O = os.path.join(HERE, "out31r")


def rd(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    rows = rd(os.path.join(F, "tracts31.csv"))
    nm = {(r["level"], r["id"]): r for r in rd(os.path.join(F, "names31.csv"))}
    g30 = {r["tract_geoid"]: r for r in rd(os.path.join(HERE, "out", "geo30_tracts.csv"))}
    tpop = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd(os.path.join(R, "pieces", "tract_pop2025_metro.csv"))}
    cn = {r["community_id"]: r for r in rd(os.path.join(R, "pieces", "community_areas_summary.csv"))}
    smn = {r["subregion_id"]: r["name"] for r in rd(os.path.join(R, "metros", "subregions.csv"))}
    reg = rd(os.path.join(R, "metros", "metro_registry.csv"))
    sdmax = collections.Counter()
    for r in g30.values():
        m = re.match(r"(\d{5})-SD(\d+)$", r["subdistrict_id"])
        sdmax[m.group(1)] = max(sdmax[m.group(1)], int(m.group(2)))
    dmax = collections.Counter()
    for r in reg:
        m = re.match(r"(\d{5})-D(\d+)$", r["id"])
        if m:
            dmax[m.group(1)] = max(dmax[m.group(1)], int(m.group(2)))
    pop = collections.Counter(); lon = collections.defaultdict(list)
    for r in rows:
        p = tpop.get(r["tract_geoid"], 0.0)
        pop[("d", r["district_id"])] += p; pop[("sd", r["subdistrict_id"])] += p
        lon[r["subdistrict_id"]].append(float(cn[r["community_id"]]["lon"] or 0))
    dmap = {}
    for m in sorted({r["cbsa"] for r in rows}):
        new = sorted({r["district_id"] for r in rows if r["cbsa"] == m and "-DM" in r["district_id"]}, key=lambda d: -pop[("d", d)])
        for d in new:
            dmax[m] += 1; dmap[d] = f"{m}-D{dmax[m]:02d}"
    did = lambda d: dmap.get(d, d)
    sdmap = {}
    for m in sorted({r["cbsa"] for r in rows}):
        new = sorted({(did(r["district_id"]), r["subdistrict_id"]) for r in rows if r["cbsa"] == m and "-SDM" in r["subdistrict_id"]},
                     key=lambda x: (x[0], min(lon[x[1]])))
        for _, s in new:
            sdmax[m] += 1; sdmap[s] = f"{m}-SD{sdmax[m]:03d}"
    sid = lambda s: sdmap.get(s, s)
    os.makedirs(O, exist_ok=True)
    with open(os.path.join(O, "geo30_tracts.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["tract_geoid", "cbsa", "county_fips", "community_id", "subdistrict_id", "district_id", "subregion_id"])
        for r in rows:
            w.writerow([r["tract_geoid"], r["cbsa"], r["tract_geoid"][:5], r["community_id"], sid(r["subdistrict_id"]), did(r["district_id"]), r["subregion_id"]])
    src = lambda k: "kept" if nm[k]["source"] in ("3.0",) else nm[k]["source"]
    out = []
    for (lv, i), r in sorted(nm.items()):
        if lv == "community":
            out.append({"level": "community", "id": i, "name": r["name"], "source": src((lv, i))})
        elif lv == "sd":
            out.append({"level": "subdistrict", "id": sid(i), "name": r["name"], "source": "kept" if "-SDM" not in i and r["source"] == "3.0" else "3.1 review"})
        else:
            out.append({"level": "district", "id": did(i), "name": r["name"], "source": "kept" if "-DM" not in i and r["source"] == "3.0" else "3.1 review"})
    for s in sorted({r["subregion_id"] for r in rows if r["subregion_id"]}):
        out.append({"level": "submetro", "id": s, "name": smn[s], "source": "kept"})
    with open(os.path.join(O, "names30.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["level", "id", "name", "source"], lineterminator="\n"); w.writeheader(); w.writerows(out)
    with open(os.path.join(O, "geo30_matches.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["level", "work_id", "id", "kept", "share_of_new", "share_of_old"])
    with open(os.path.join(O, "pilot_shape_exceptions.csv"), "w", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerow(["cbsa", "subdistrict", "district", "jur", "act", "km_from_urban"])
    with open(os.path.join(O, "id_map31.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["level", "candidate_id", "release_id"])
        for a, b in sorted(sdmap.items()):
            w.writerow(["subdistrict", a, b])
        for a, b in sorted(dmap.items()):
            w.writerow(["district", a, b])
    print(f"sub-districts: {len({sid(r['subdistrict_id']) for r in rows})} ({len(sdmap)} new IDs); districts: {len({did(r['district_id']) for r in rows})} "
          f"({len(dmap)} new IDs); names {len(out)}")


if __name__ == "__main__":
    main()
