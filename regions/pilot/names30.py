"""Geography release 3.0, step 2: names for the release areas (geo30_tracts.csv), before the local review.

  community areas  a kept area (90% rule) keeps its 2.2 name; an area that is mostly (70%+) part of one 2.2 area takes its
                   name, with a compass part, "Name (North)", when that 2.2 area now has two or more such parts; a whole
                   town takes the town's name; else the two largest 2.2 names it draws on, "A & B". A name still repeated
                   in a metro gets a compass part relative to its namesakes, then a number
  sub-districts    the towns (or CDPs) holding 15%+ of its residents, up to three, "A, B & C"; a part of a bigger town
                   "<town>: <its largest community area>"; a county remainder "<county>: <largest community area>"
  districts        a kept district keeps its curated 2.2 name; else the core city with a compass part when the city has
                   several districts; else the counties holding 20%+ (drafts for the review)
  sub-metros       a kept sub-metro keeps its 2.2 name; a new one takes the 2.1 name of the sub-metro it overlaps most
Names reviewed by hand override these: out/names30_review.csv (level, id, name). Writes out/names30.csv (level, id, name,
source) and out/briefs30/<cbsa>.md for the review.  usage: python3 names30.py --cache DIR
"""
import argparse, collections, csv, io, math, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, ".."); OUT = os.path.join(HERE, "out")
GAZ_CO = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_counties_national.zip"
SUFFIX = re.compile(r" (city|town|village|borough|township|charter township|CDP|municipality|city and borough|urban county|metro township|metropolitan government \(balance\)|consolidated government \(balance\)|unified government \(balance\))$")
CMP = ["East", "Northeast", "North", "Northwest", "West", "Southwest", "South", "Southeast"]
PART = re.compile(r" \((North|South|East|West|Northeast|Northwest|Southeast|Southwest|Central)\)$")


def short(n):
    return SUFFIX.sub("", n or "").split("-")[0] if " (balance)" in (n or "") else SUFFIX.sub("", n or "")


def join(ns):
    ns = [n for n in ns if n]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " & " + ns[-1] if ns else ""


def compass(dx, dy, central=None):
    if central is not None and math.hypot(dx, dy) < central:
        return "Central"
    a = math.degrees(math.atan2(dy, dx)) % 360
    return CMP[int(((a + 22.5) % 360) // 45)]


def plain(n):
    return PART.sub("", n)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args()
    T = {r["t"]: r for r in csv.DictReader(open(os.path.join(a.cache, "pilot_tracts.csv")))}
    G = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(OUT, "geo30_tracts.csv")))}
    M = {(r["level"], r["id"]): r for r in csv.DictReader(open(os.path.join(OUT, "geo30_matches.csv")))}
    cname = {r["community_id"]: r["name"] for r in csv.DictReader(open(os.path.join(HERE, "base22", "community_areas_summary.csv")))}
    dname = {r["district_id"]: r["name"] for r in csv.DictReader(open(os.path.join(HERE, "base22", "districts.csv")))}
    sname = {r["subregion_id"]: r["name"] for r in csv.DictReader(open(os.path.join(HERE, "base22", "subregions.csv")))}
    sys.path.insert(0, os.path.join(R, "pieces")); import build_crosswalk as bx; bx.CACHE = a.cache
    county = {}
    with zipfile.ZipFile(bx.fetch(GAZ_CO)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            d = dict(zip(h, [x.strip() for x in row])); county[d["GEOID"]] = d["NAME"].replace(" County", "").replace(" Parish", "")
    county.update({"36005": "The Bronx", "36047": "Brooklyn", "36061": "Manhattan", "36081": "Queens", "36085": "Staten Island"})
    pop = lambda t: float(T[t]["pop"]) + 0.01
    xy = lambda ts: (sum(float(T[t]["x"]) * pop(t) for t in ts) / sum(pop(t) for t in ts), sum(float(T[t]["y"]) * pop(t) for t in ts) / sum(pop(t) for t in ts))
    def members(f):
        g = collections.defaultdict(list)
        for t, r in G.items():
            if r[f]:
                g[r[f]].append(t)
        return g
    def overlap(ts, key):
        c = collections.Counter()
        for t in ts:
            c[T[t][key]] += pop(t)
        return c
    old_tot = {k: collections.Counter() for k in ("comm", "dist", "sm")}
    jur_tot = collections.Counter()
    for t, r in T.items():
        for k in old_tot:
            old_tot[k][r[k]] += pop(t)
        if r["jur"]:
            jur_tot[r["jur"]] += pop(t)
    def jname(t):
        r = T[t]
        if r["jur"]:
            return county.get(r["county"], r["county"]) if jur_tot[r["jur"]] > 4.5e6 else short(r["jname"])
        if r["pname"].endswith("CDP"):
            return short(r["pname"])
        return "Unincorporated " + county.get(r["county"], r["county"])
    names = {}; src = {}

    # community areas
    CM = members("community_id")
    part_of = {}
    for k, ts in CM.items():
        if M.get(("community", k), {}).get("kept") == "1":
            names[("community", k)] = cname.get(k, k); src[("community", k)] = "kept"; continue
        P = sum(pop(t) for t in ts); (o, v), = overlap(ts, "comm").most_common(1)
        j = overlap(ts, "jur"); (jj, jv), = j.most_common(1)
        if v / P >= 0.7 and cname.get(o):
            part_of[k] = o
        elif jj and jv / P >= 0.9 and jv / jur_tot[jj] >= 0.9:
            names[("community", k)] = jname(next(t for t in ts if T[t]["jur"] == jj)); src[("community", k)] = "town"
        else:
            ns = []
            for o2, _ in overlap(ts, "comm").most_common(3):
                p_ = plain(cname.get(o2, ""))
                if p_ and p_ not in ns:
                    ns.append(p_)
            n2 = join(ns[:2]); names[("community", k)] = n2 if len(n2) <= 44 else ns[0] if ns else n2; src[("community", k)] = "drawn on"
    parts = collections.defaultdict(list)
    for k, o in part_of.items():
        parts[o].append(k)
    for o, ks in parts.items():
        kept_sibling = any(M.get(("community", k2), {}).get("kept") == "1" and cname.get(k2) == cname[o] for k2 in CM)
        if len(ks) == 1 and not kept_sibling:
            names[("community", ks[0])] = cname[o]; src[("community", ks[0])] = "part"; continue
        c0 = xy([t for k in ks for t in CM[k]])
        sp = max(math.hypot(xy(CM[k])[0] - c0[0], xy(CM[k])[1] - c0[1]) for k in ks)
        used = collections.Counter()
        for k in ks:
            c = xy(CM[k]); q = compass(c[0] - c0[0], c[1] - c0[1], central=0.25 * sp)
            names[("community", k)] = f"{plain(cname[o])} ({q})"; src[("community", k)] = "part"; used[q] += 1
    # sub-districts
    SD = members("subdistrict_id")
    def top_comm(ts):
        c = collections.Counter()
        for t in ts:
            c[G[t]["community_id"]] += pop(t)
        return plain(names[("community", c.most_common(1)[0][0])].split(": ")[-1])
    for k, ts in SD.items():
        P = sum(pop(t) for t in ts); j = collections.Counter()
        for t in ts:
            j[jname(t)] += pop(t)
        top = [n for n, v in j.most_common(3) if v / P >= 0.15] or [j.most_common(1)[0][0]]
        jj = overlap(ts, "jur").most_common(1)[0][0]
        if jj and jur_tot[jj] > 1.15 * P and j.most_common(1)[0][1] / P >= 0.6:
            n = top[0] + ": " + top_comm(ts)
        elif top[0].startswith("Unincorporated "):
            n = top[0].replace("Unincorporated ", "") + ": " + top_comm(ts)
            if len(top) > 1 and top[1].replace("Unincorporated ", "") not in n:
                n += " & " + top[1].replace("Unincorporated ", "")
        else:
            n = join([x.replace("Unincorporated ", "Rural ") for x in top])
        names[("subdistrict", k)] = n; src[("subdistrict", k)] = "draft"
    # districts
    DM = members("district_id")
    for k, ts in DM.items():
        if M.get(("district", k), {}).get("kept") == "1":
            names[("district", k)] = dname.get(k, k); src[("district", k)] = "kept"; continue
        P = sum(pop(t) for t in ts); j = collections.Counter()
        for t in ts:
            j[jname(t)] += pop(t)
        (jn, jv), = j.most_common(1)
        if jv / P >= 0.6:
            sibs = [d for d, tt in DM.items() if d != k and collections.Counter(jname(t) for t in tt).most_common(1)[0][0] == jn
                    and sum(pop(t) for t in tt if jname(t) == jn) / sum(pop(t) for t in tt) >= 0.6]
            if sibs:
                allt = ts + [t for d in sibs for t in DM[d]]; c0 = xy(allt); c1 = xy(ts)
                sp = max(math.hypot(xy(DM[d])[0] - c0[0], xy(DM[d])[1] - c0[1]) for d in sibs + [k])
                n = f"{compass(c1[0] - c0[0], c1[1] - c0[1], central=0.25 * sp)} {jn.replace('Unincorporated ', '')}"
            else:
                n = jn.replace("Unincorporated ", "") + (" County" if jn.startswith("Unincorporated ") else "")
        else:
            cc = collections.Counter()
            for t in ts:
                cc[county.get(T[t]["county"], T[t]["county"])] += pop(t)
            top = [c for c, v in cc.most_common(3) if v / P >= 0.2] or [cc.most_common(1)[0][0]]
            n = join(top)
        names[("district", k)] = n; src[("district", k)] = "draft"
    # sub-metros
    for k, ts in members("subregion_id").items():
        if M.get(("submetro", k), {}).get("kept") == "1":
            names[("submetro", k)] = sname.get(k, k); src[("submetro", k)] = "kept"; continue
        o = overlap(ts, "sm").most_common(1)[0][0]
        names[("submetro", k)] = sname.get(o, k); src[("submetro", k)] = "2.1 overlap"
    # reviewed names override
    rv = os.path.join(OUT, "names30_review.csv")
    if os.path.exists(rv):
        for r in csv.DictReader(open(rv)):
            if (r["level"], r["id"]) in names and r["name"].strip():
                names[(r["level"], r["id"])] = r["name"].strip(); src[(r["level"], r["id"])] = "review"
    # repeats in a metro: a compass part among namesakes, then a number
    mem = {"community": CM, "subdistrict": SD, "district": DM, "submetro": members("subregion_id")}
    metro_of = {lv: {k: G[ts[0]]["cbsa"] for k, ts in m_.items()} for lv, m_ in mem.items()}   # kept community IDs start with a county code
    for lv in ("community", "subdistrict", "district", "submetro"):
        grp = collections.defaultdict(list)
        for (l, k), n in names.items():
            if l == lv:
                grp[(metro_of[lv][k], n)].append(k)
        for (cb, n), ks in grp.items():
            if len(ks) < 2:
                continue
            free = [k for k in ks if src[(lv, k)] not in ("kept", "review")] if any(src[(lv, k)] in ("kept", "review") for k in ks) else ks
            c0 = xy([t for k in ks for t in mem[lv][k]])
            sp = max(math.hypot(xy(mem[lv][k])[0] - c0[0], xy(mem[lv][k])[1] - c0[1]) for k in ks)
            for k in free:
                c = xy(mem[lv][k]); names[(lv, k)] = f"{n} ({compass(c[0] - c0[0], c[1] - c0[1], central=0.25 * sp)})"
        dbl = re.compile(r"^(.*) \(([^()]+)\) \(([^()]+)\)$")   # two compass parts: one qualifier
        for (l, k), n in list(names.items()):
            m_ = dbl.match(n) if l == lv else None
            if m_:
                base, q1, q2 = m_.groups()
                names[(l, k)] = f"{base} ({q1} 2)" if q1 == q2 else f"{base} ({q1}, {q2})"
        grp = collections.defaultdict(list)
        for (l, k), n in names.items():
            if l == lv:
                grp[(metro_of[lv][k], n)].append(k)
        for (cb, n), ks in grp.items():
            if len(ks) > 1:
                for i, k in enumerate(sorted(ks)[1:], 2):
                    names[(lv, k)] = f"{n} {i}"
    with open(os.path.join(OUT, "names30.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["level", "id", "name", "source"])
        for (l, k) in sorted(names):
            w.writerow([l, k, names[(l, k)], src[(l, k)]])
    print(collections.Counter((l, s) for (l, k), s in src.items()))
    print("numbered:", collections.Counter(l for (l, k), n in names.items() if re.search(r" \d+$", n) and src[(l, k)] != "kept"))
    # briefs for the review: per metro, each district with its sub-districts (towns, counties, residents, community areas)
    BD = os.path.join(OUT, "briefs30"); os.makedirs(BD, exist_ok=True)
    for cb in sorted({k[:5] for (l, k) in names if l == "district"}):
        lines = [f"# {cb}", ""]
        for d in sorted(k for (l, k) in names if l == "district" and k[:5] == cb):
            ts = DM[d]; P = sum(pop(t) for t in ts)
            cc = collections.Counter()
            for t in ts:
                cc[county.get(T[t]["county"], T[t]["county"])] += pop(t)
            od = overlap(ts, "dist").most_common(2)
            sm = G[ts[0]]["subregion_id"]
            lines.append(f"## {d} — {names[('district', d)]} [{src[('district', d)]}] — {P/1e3:.0f}k residents"
                         + (f" — sub-metro {sm} {names.get(('submetro', sm), '')}" if sm else ""))
            lines.append("counties: " + "; ".join(f"{c} {v/P:.0%}" for c, v in cc.most_common(5)))
            lines.append("2.2 districts it draws on: " + "; ".join(f"{dname.get(o, o)} {v/P:.0%}" for o, v in od))
            for s in sorted({G[t]["subdistrict_id"] for t in ts}):
                st = SD[s]; Ps = sum(pop(t) for t in st); j = collections.Counter()
                for t in st:
                    j[jname(t)] += pop(t)
                cms = collections.Counter()
                for t in st:
                    cms[G[t]["community_id"]] += pop(t)
                lines.append(f"- {s} — {names[('subdistrict', s)]} — {Ps/1e3:.0f}k — towns: " + "; ".join(f"{n} {v/Ps:.0%}" for n, v in j.most_common(4))
                             + " — community areas: " + "; ".join(names[("community", c)] for c, _ in cms.most_common(6)))
            lines.append("")
        open(os.path.join(BD, f"{cb}.md"), "w").write("\n".join(lines))


if __name__ == "__main__":
    main()
