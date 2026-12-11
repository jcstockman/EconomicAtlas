"""Provisional names for the pilot areas (docs/specs/geography-pilot.md). Rule-based, for review only; a release would
name areas by local review as before.
  community areas  today's name where the area and one of today's areas share 70%+ of each other's residents; else the
                   town, if the area is a whole town; else the two largest of today's names it draws on ("A & B")
  sub-districts    the towns holding 15%+ of its residents (up to three, "A, B & C"; the unincorporated county remainder
                   as "Unincorporated <county>"); a part of a bigger town as "<town>: <its largest community areas>"
  districts        today's name on a 70% two-way match; else the core city, with a compass part when it has several
                   districts; else the largest towns of its sub-districts
  sub-metros       the release 2.1 names
Writes out/pilot_names.csv (level, id, name).  usage: python3 pilot_names.py --cache DIR
"""
import argparse, collections, csv, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, ".."); OUT = os.path.join(HERE, "out")
GAZ_CO = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_counties_national.zip"
SUFFIX = re.compile(r" (city|town|village|borough|township|charter township|CDP|municipality)$")


def short(n):
    return SUFFIX.sub("", n or "")


def join(ns):
    ns = [n for n in ns if n]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " & " + ns[-1] if ns else ""


def compass(dx, dy):
    a = math.degrees(math.atan2(dy, dx)) % 360
    return ["East", "Northeast", "North", "Northwest", "West", "Southwest", "South", "Southeast"][int(((a + 22.5) % 360) // 45)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args()
    T = {r["t"]: r for r in csv.DictReader(open(os.path.join(a.cache, "pilot_tracts.csv")))}
    new = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(OUT, "pilot_tracts.csv")))}
    cname = {r["community_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv")))}
    dname = {r["district_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "metros", "districts.csv")))}
    sname = {r["subregion_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "metros", "subregions.csv")))}
    import io, sys, zipfile
    sys.path.insert(0, os.path.join(R, "pieces")); import build_crosswalk as bx; bx.CACHE = a.cache
    county = {}
    with zipfile.ZipFile(bx.fetch(GAZ_CO)) as z, z.open(z.namelist()[0]) as fh:   # 2020 Gazetteer counties
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            d = dict(zip(h, [x.strip() for x in row])); county[d["GEOID"]] = d["NAME"].replace(" County", "").replace(" Parish", "")
    county.update({"36005": "The Bronx", "36047": "Brooklyn", "36061": "Manhattan", "36081": "Queens", "36085": "Staten Island"})
    pop = lambda t: float(T[t]["pop"]) + 0.01
    def members(level):
        g = collections.defaultdict(list)
        for t, r in new.items():
            if r[level]:
                g[r[level]].append(t)
        return g
    def overlap(ts, key):
        c = collections.Counter()
        for t in ts:
            c[T[t][key]] += pop(t)
        return c
    old_tot = {k: collections.Counter() for k in ("comm", "dist", "sm")}
    for t, r in T.items():
        for k in old_tot:
            old_tot[k][r[k]] += pop(t)
    jur_tot = collections.Counter()
    for t, r in T.items():
        if r["jur"]:
            jur_tot[r["jur"]] += pop(t)
    def jname(t):   # the town; outside towns the CDP (Mableton, Paradise), else the county remainder
        r = T[t]
        if r["jur"]:
            if jur_tot[r["jur"]] > 4.5e6:   # a city too big to keep whole (New York) is named by its counties (boroughs)
                return county.get(r["county"], r["county"])
            return short(r["jname"])
        if r["pname"].endswith("CDP"):
            return short(r["pname"])
        return "Unincorporated " + county.get(r["county"], r["county"])
    def plain(n):   # a community name without its parent prefix or part suffix
        return re.sub(r" \((North|South|East|West|Northeast|Northwest|Southeast|Southwest|Central)\)$", "", n.split(": ")[-1])
    rows = []
    cm_name = {}
    for k, ts in members("community").items():
        P = sum(pop(t) for t in ts); ov = overlap(ts, "comm"); (o, v), = ov.most_common(1)
        j = overlap(ts, "jur"); (jj, jv), = j.most_common(1)
        if v / P >= 0.7 and v / old_tot["comm"][o] >= 0.7 and cname.get(o):
            n = cname[o]
        elif jj and jv / P >= 0.9 and jv / jur_tot[jj] >= 0.9:
            n = jname(next(t for t in ts if T[t]["jur"] == jj))
        else:
            ns = []
            for o2, _ in ov.most_common(3):
                p_ = plain(cname.get(o2, ""))
                if p_ and p_ not in ns:
                    ns.append(p_)
            n = join(ns[:2])
        cm_name[k] = n; rows.append(("community", k, n))
    sd_name = {}
    for k, ts in members("subdistrict").items():
        P = sum(pop(t) for t in ts); j = collections.Counter()
        for t in ts:
            j[jname(t)] += pop(t)
        top = [n for n, v in j.most_common(3) if v / P >= 0.15] or [j.most_common(1)[0][0]]
        jj = overlap(ts, "jur").most_common(1)[0][0]
        if jj and jur_tot[jj] > 1.15 * P:   # a part of a bigger town
            cms = collections.Counter()
            for t in ts:
                cms[new[t]["community"]] += pop(t)
            n = top[0] + ": " + plain(cm_name[cms.most_common(1)[0][0]])
        elif top[0].startswith("Unincorporated "):   # a county remainder: the county and its largest community area
            cms = collections.Counter()
            for t in ts:
                cms[new[t]["community"]] += pop(t)
            n = top[0].replace("Unincorporated ", "") + ": " + plain(cm_name[cms.most_common(1)[0][0]])
            if len(top) > 1 and top[1].replace("Unincorporated ", "") not in n:
                n += " & " + top[1].replace("Unincorporated ", "")
        else:
            n = join(top)
        sd_name[k] = n; rows.append(("subdistrict", k, n))
    dm = members("district")
    for k, ts in dm.items():
        P = sum(pop(t) for t in ts); ov = overlap(ts, "dist"); (o, v), = ov.most_common(1)
        j = collections.Counter()
        for t in ts:
            j[jname(t)] += pop(t)
        (jn, jv), = j.most_common(1)
        if v / P >= 0.7 and v / old_tot["dist"][o] >= 0.7 and dname.get(o):
            n = dname[o]
        elif jv / P >= 0.6:
            sibs = [d for d, tt in dm.items() if d != k and collections.Counter(jname(t) for t in tt).most_common(1)[0][0] == jn
                    and sum(pop(t) for t in tt if jname(t) == jn) / sum(pop(t) for t in tt) >= 0.6]
            if sibs:
                cx = lambda tt: (sum(float(T[t]["x"]) * pop(t) for t in tt) / sum(pop(t) for t in tt), sum(float(T[t]["y"]) * pop(t) for t in tt) / sum(pop(t) for t in tt))
                allt = ts + [t for d in sibs for t in dm[d]]; c0 = cx(allt); c1 = cx(ts)
                n = f"{compass(c1[0] - c0[0], c1[1] - c0[1])} {jn.replace('Unincorporated ', '').replace('The ', '')}"
            else:
                n = jn
        else:   # mostly county remainders and small towns: name by the counties holding 20%+
            cc = collections.Counter()
            for t in ts:
                cc[county.get(T[t]["county"], T[t]["county"])] += pop(t)
            top = [c for c, v in cc.most_common(3) if v / P >= 0.2] or [cc.most_common(1)[0][0]]
            n = join(top)
            if len(top) == 1:
                sibs = [d for d, tt in dm.items() if d != k and collections.Counter(county.get(T[t]["county"]) for t in tt).most_common(1)[0][0] == top[0]]
                if sibs:
                    cx = lambda tt: (sum(float(T[t]["x"]) * pop(t) for t in tt) / sum(pop(t) for t in tt), sum(float(T[t]["y"]) * pop(t) for t in tt) / sum(pop(t) for t in tt))
                    allt = ts + [t for d in sibs for t in dm[d]]; c0 = cx(allt); c1 = cx(ts)
                    n = f"{compass(c1[0] - c0[0], c1[1] - c0[1])} {top[0].replace('The ', '')}"
        rows.append(("district", k, n))
    for k, ts in members("submetro").items():
        ov = overlap(ts, "sm"); rows.append(("submetro", k, sname.get(ov.most_common(1)[0][0], k)))
    # repeats inside a metro get the largest community area's name
    seen = collections.Counter((l, k[:5], n) for l, k, n in rows)
    w = csv.writer(open(os.path.join(OUT, "pilot_names.csv"), "w")); w.writerow(["level", "id", "name"])
    for l, k, n in rows:
        w.writerow([l, k, n if seen[(l, k[:5], n)] == 1 else f"{n} ({k.split('-')[-1]})"])
    print(len(rows), "names;", sum(1 for l, k, n in rows if seen[(l, k[:5], n)] > 1), "numbered as repeats")


if __name__ == "__main__":
    main()
