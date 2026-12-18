"""Business centres for the Metro Viewer (docs/specs/subregions-districts.md, Business centres; release 2.2).

From LODES 8 workplace jobs (WAC, all jobs, 2024; the latest year where a state has none for 2024, e.g. Michigan 2021), by 2020 tract, in
every covered metro area outside Puerto Rico (LODES does not cover it):
  1. density: a tract's jobs per km2 of land (2020 Census Gazetteer land, which leaves out inland rivers and lakes; the
     boundary polygon counted them as land, up to 78% too much along Pittsburgh's rivers: typology review round 3), less
     the jobs reported at payroll addresses (regions/typologies/payroll_adjust.py; they are worked across homes and schools)
  2. clusters: tracts of DENSITY+ jobs per km2 and MIN_TRACT+ jobs, connected on land (regions/metros/tract_land.py: a
     shared boundary of 50 m or more on land); a cluster of MIN_JOBS+ jobs is a centre
  3. peaks: a centre of more than BIG jobs is split into the centres its tracts form at 1.5, 2.25 or 3.4 x the density
     (up to 7.6 x: the first that gives two or more; repeatedly), the rest of its tracts joining the nearest peak, so Midtown and Lower Manhattan, or downtown and a nearby district,
     stand apart. A metro with no centre takes its largest cluster at half the density and jobs as its CBD
  4. kinds: the metro's largest centre is its CBD (central business district); centres of MAJOR+ jobs are major centres,
     the rest centres. A centre of one tract with ONE_TRACT_FLAG+ jobs is flagged: LODES places a multi-site employer's
     jobs at the address it reports, so such a tract can hold jobs done elsewhere (a hospital system, a school district)
Names: the community area holding most of the centre's jobs (its neighbourhood or town), unless job_centre_names.csv
(top_tract, name, kind, drop, note; by the centre's top tract) gives a curated one; its kind may name the CBD where the
largest centre is not the downtown (a medical or university campus), and drop=1 removes an artefact of headquarters
reporting.
Writes next to this script: job_centres.csv (centre_id <CBSA>-J<nn> by jobs, cbsa, kind, name, name_source, jobs, km2,
density, tracts, top_tract, lon, lat (job-weighted), flag), job_centre_tracts.csv (centre_id, tract_geoid, jobs) and
job_centres.geojson (the centres' tract unions).
usage: python3 build_job_centres.py --cache DIR
"""
import argparse, collections, csv, gzip, json, math, os, sys

from shapely.geometry import mapping
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402
import build_metros as bm  # noqa: E402
import tract_land  # noqa: E402
sys.path.insert(0, os.path.join(R, "typologies"))
import typ_common  # noqa: E402

DENSITY, MIN_TRACT, MIN_JOBS, BIG, MAJOR, ONE_TRACT_FLAG = 4_000, 300, 10_000, 150_000, 50_000, 25_000
WAC = "https://lehd.ces.census.gov/data/lodes/LODES8/{st}/wac/{st}_wac_S000_JT00_{yr}.csv.gz"


def wac(st):
    for yr in (2024, 2023, 2022, 2021):
        try:
            return bx.fetch(WAC.format(st=st, yr=yr)), yr
        except Exception:
            continue
    raise SystemExit(f"no LODES WAC file for {st}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    tc = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_community.csv")))
          if not r["tract_geoid"].startswith("72")}
    cname = {r["community_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv")))}
    titles = {r["cbsa"]: r["cbsa_title"] for r in csv.DictReader(open(os.path.join(HERE, "districts.csv")))}
    land = bx.land_tracts(sorted({bx.cty(t) for t in tc}))
    J = collections.Counter(); years = {}
    for st in sorted({t[:2] for t in tc}):
        p, yr = wac(bm.ABBR[st]); years[bm.ABBR[st]] = yr
        with gzip.open(p, "rt") as fh:
            r = csv.reader(fh); next(r)
            for row in r:
                J[row[0][:11]] += int(row[1])
    for t, d in typ_common.payroll_delta(a.cache, removed_only=True).items():   # jobs reported at payroll addresses removed (typologies release A)
        if t in tc: J[t] += d[0]
    gz = typ_common.gaz_land_km2(a.cache)
    S = [t for t in tc if t in land and gz.get(t, 0) > 0]
    km2 = {t: gz[t] for t in S}
    dens = {t: J[t] / max(0.02, km2[t]) for t in S}
    adj = collections.defaultdict(set); Sset = set(S)
    for (x, y), (kl, _) in tract_land.pairs().items():
        if x in Sset and y in Sset and kl >= 0.05:
            adj[x].add(y); adj[y].add(x)
    def comps(pool, thr):
        hot = {g for g in pool if dens[g] >= thr and J[g] >= MIN_TRACT}; out = []
        for s0 in sorted(hot):
            if s0 not in hot:
                continue
            hot.discard(s0); c = {s0}; stk = [s0]
            while stk:
                x = stk.pop()
                for y in sorted(adj[x]):
                    if y in hot:
                        hot.discard(y); c.add(y); stk.append(y)
            out.append(c)
        return out
    cur = {}
    p = os.path.join(HERE, "job_centre_names.csv")
    for r in (csv.DictReader(open(p)) if os.path.exists(p) else []):
        cur[r["top_tract"]] = r
    by_m = collections.defaultdict(list)
    for t in S:
        by_m[tc[t]["metro"]].append(t)
    rows, feats, members = [], [], []
    for m in sorted(by_m):
        todo = [(c, DENSITY) for c in comps(by_m[m], DENSITY)]; out = []
        while todo:
            c, thr = todo.pop(); j = sum(J[g] for g in c)
            if j < MIN_JOBS:
                continue
            if j > BIG:   # peaks: the first of 1.5x ... 7.6x the density that splits it
                for f in (1.5, 2.25, 3.375, 5.0625, 7.59375):
                    sub = comps(c, thr * f)
                    if sum(1 for x in sub if sum(J[g] for g in x) >= MIN_JOBS) >= 2:
                        break
                else:
                    sub = None
                if sub:   # the peaks of MIN_JOBS+ grow back over the rest of the cluster (nearest by adjacency), so no job is lost
                    peaks = [set(x) for x in sub if sum(J[g] for g in x) >= MIN_JOBS]
                    own = {g: i for i, x in enumerate(peaks) for g in x}
                    front = sorted(own)
                    while front:
                        nxt = []
                        for g in front:
                            for y in sorted(adj[g]):
                                if y in c and y not in own:
                                    own[y] = own[g]; peaks[own[g]].add(y); nxt.append(y)
                        front = nxt
                    todo += [(x, thr * f) for x in peaks]; continue
            out.append((j, sorted(c)))
        if not out:   # no centre at the thresholds: the metro's densest cluster at half of them stands as its CBD
            cs = [(sum(J[g] for g in c), sorted(c)) for c in comps(by_m[m], DENSITY / 2)]
            cs = [x for x in cs if x[0] >= MIN_JOBS / 2]
            out = sorted(cs, key=lambda x: (-x[0], x[1][0]))[:1]
        out.sort(key=lambda x: (-x[0], x[1][0]))
        for i, (j, c) in enumerate(out):
            top = max(c, key=lambda g: (J[g], g))
            cj = collections.Counter()
            for g in c:
                cj[tc[g]["community_id"]] += J[g]
            auto = cname.get(cj.most_common(1)[0][0], "") or tc[top]["place"]
            k = cur.get(top)
            if k and k.get("drop") == "1":
                continue
            area = sum(km2[g] for g in c)
            lon = sum(land[g].centroid.x * J[g] for g in c) / j; lat = sum(land[g].centroid.y * J[g] for g in c) / j
            kind = "cbd" if not rows or rows[-1]["cbsa"] != m else ("major" if j >= MAJOR else "centre")
            if k and k.get("kind"):   # a curated kind: the review names the metro's CBD where the largest centre is not it
                kind = k["kind"]
            rid = f"{m}-J{sum(1 for r in rows if r['cbsa'] == m) + 1:02d}"
            flag = "one tract: may hold jobs reported at a headquarters address" if len(c) == 1 and j >= ONE_TRACT_FLAG else ""
            rows.append({"centre_id": rid, "cbsa": m, "kind": kind, "name": k["name"] if k else auto, "name_source": "curated" if k else "automatic",
                         "jobs": j, "km2": round(area, 2), "density": round(j / area), "tracts": len(c), "top_tract": top,
                         "lon": round(lon, 5), "lat": round(lat, 5), "flag": flag})
            members += [{"centre_id": rid, "tract_geoid": x, "jobs": J[x]} for x in c]
            g = unary_union([land[x].buffer(0.0002) for x in c]).buffer(-0.0002).simplify(0.0003)
            feats.append({"type": "Feature", "properties": {x: rows[-1][x] for x in ("centre_id", "cbsa", "kind", "name", "jobs", "density")},
                          "geometry": json.loads(json.dumps(mapping(g)))})
    with open(os.path.join(HERE, "job_centres.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(HERE, "job_centres.geojson"), "w"), separators=(",", ":"))
    with open(os.path.join(HERE, "job_centre_tracts.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["centre_id", "tract_geoid", "jobs"], lineterminator="\n"); w.writeheader(); w.writerows(members)
    n = collections.Counter(r["kind"] for r in rows)
    tot = sum(J[t] for t in S); inc = sum(r["jobs"] for r in rows)
    print(f"job_centres: {len(rows):,} in {len({r['cbsa'] for r in rows})} metros ({dict(n)}); {inc:,} jobs, {inc / tot:.1%} of the covered "
          f"metros' {tot:,}; flagged one-tract {sum(1 for r in rows if r['flag'])}; LODES years {dict(collections.Counter(years.values()))}")


if __name__ == "__main__":
    main()
