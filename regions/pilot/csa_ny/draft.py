"""CSA integration, New York CSA: draft geography for its four outer CBSAs as areas of their own (owner, 2026-12-27:
"Most of the outlying CSA counties are parts of other CBSAs. For these, add as distinct metro areas").

Trenton-Princeton 45940 (Mercer), Kingston 28740 (Ulster): metro areas; Monticello 33910 (Sullivan), Hemlock Farms
25770 (Pike): micro areas. Community areas follow the atlas rules (towns of 12,000-50,000 whole; larger ones split by
contiguous clustering of their tracts; smaller towns grouped with neighbours); sub-districts and districts as listed
below (rules of metros under 2.5M: sub-districts 35-210k; districts 120k+, one per area where the area is smaller).
Reads outer_tracts.csv, outer_adjacency.csv; writes draft_tracts.csv (tract -> cbsa, community, sub-district,
district) and draft_areas.csv (every area with residents and jobs), and prints checks.
"""
import collections, csv, math, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
T = {r["t"]: r for r in csv.DictReader(open(os.path.join(HERE, "outer_tracts.csv")))}
ADJ = collections.defaultdict(set)
for r in csv.DictReader(open(os.path.join(HERE, "outer_adjacency.csv"))):
    ADJ[r["a"]].add(r["b"]); ADJ[r["b"]].add(r["a"])
POP = {t: float(r["pop2025"]) for t, r in T.items()}
CBSA = {"34021": "45940", "36111": "28740", "36105": "33910", "42103": "25770"}
TOWN = lambda t: T[t]["town_name"]

# community areas: (key, label, towns) or a split town (key, town, parts)
COMM = {
    "34021": [("split", "Trenton city", 4), ("split", "Hamilton township", 3), ("Ewing township",), ("Lawrence township",), ("Princeton",),
              ("West Windsor township",), ("East Windsor township", "Hightstown borough"), ("Hopewell township", "Pennington borough", "Hopewell borough"), ("Robbinsville township",)],
    "36111": [("Kingston city",), ("Ulster town", "Hurley town"), ("Saugerties town",), ("Woodstock town", "Olive town", "Shandaken town"), ("New Paltz town", "Gardiner town"),
              ("Lloyd town", "Esopus town"), ("Marlborough town", "Plattekill town"), ("Shawangunk town",), ("Wawarsing town", "Rochester town"), ("Rosendale town", "Marbletown town")],
    "36105": [("Thompson town",), ("Fallsburg town",), ("Mamakating town",), ("Liberty town", "Neversink town", "Rockland town"),
              ("Bethel town", "Callicoon town", "Delaware town", "Cochecton town", "Fremont town", "Tusten town", "Highland town", "Lumberland town", "Forestburgh town")],
    "42103": [("Dingman township", "Milford township", "Milford borough", "Westfall township", "Matamoras borough"), ("Lehman township", "Delaware township"),
              ("Blooming Grove township", "Lackawaxen township", "Greene township", "Palmyra township", "Shohola township")],
}
# sub-districts and districts: lists of community-area indexes (in COMM order) per county
SD = {"34021": [("Trenton", [0, 1, 2, 3]), ("Hamilton & Robbinsville", [4, 5, 6, 13]), ("Ewing, Lawrence & Hopewell Valley", [7, 8, 12]), ("Princeton & the Windsors", [9, 10, 11])],
      "36111": [("Kingston & Northern Ulster", [0, 1, 2, 3, 8, 9]), ("New Paltz & Southern Ulster", [4, 5, 6, 7])],
      "36105": [("Sullivan County", [0, 1, 2, 3, 4])],
      "42103": [("Pike County", [0, 1, 2])]}
DIST = {"34021": [("Trenton & Hamilton", [0, 1]), ("Princeton, Ewing & the Windsors", [2, 3])],
        "36111": [("Ulster County", [0, 1])], "36105": [("Sullivan County", [0])], "42103": [("Pike County", [0])]}


def connected(ts):
    ts = set(ts); seen = set(); st = [next(iter(ts))]
    while st:
        u = st.pop()
        if u in seen: continue
        seen.add(u); st += [v for v in ADJ[u] if v in ts and v not in seen]
    return len(seen) == len(ts)


def split(ts, k, seed=7):
    """contiguous parts of about equal residents: k-means on coordinates weighted by residents, then repair"""
    pts = {t: (float(T[t]["x"]), float(T[t]["y"]) / 1.3) for t in ts}
    best = None
    for s in range(40):
        random.seed(seed + s); cs = [pts[t] for t in random.sample(sorted(ts), k)]
        for _ in range(30):
            lab = {t: min(range(k), key=lambda i: (pts[t][0] - cs[i][0]) ** 2 + (pts[t][1] - cs[i][1]) ** 2) for t in ts}
            for i in range(k):
                m = [t for t in ts if lab[t] == i]; w = sum(POP[t] for t in m) or 1
                if m: cs[i] = (sum(pts[t][0] * POP[t] for t in m) / w, sum(pts[t][1] * POP[t] for t in m) / w)
        parts = [[t for t in ts if lab[t] == i] for i in range(k)]
        if not all(parts) or not all(connected(p) for p in parts): continue
        sz = [sum(POP[t] for t in p) for p in parts]; sc = max(sz) / min(sz)
        if best is None or sc < best[0]: best = (sc, parts)
    return best[1]


def compass(ts, all_ts):
    cx = sum(float(T[t]["x"]) * POP[t] for t in ts) / sum(POP[t] for t in ts); cy = sum(float(T[t]["y"]) * POP[t] for t in ts) / sum(POP[t] for t in ts)
    ax = sum(float(T[t]["x"]) * POP[t] for t in all_ts) / sum(POP[t] for t in all_ts); ay = sum(float(T[t]["y"]) * POP[t] for t in all_ts) / sum(POP[t] for t in all_ts)
    dx, dy = (cx - ax) * math.cos(math.radians(ay)), cy - ay
    if math.hypot(dx, dy) < 0.006: return "Central"
    a = (math.degrees(math.atan2(dy, dx)) + 360) % 360
    return ["East", "Northeast", "North", "Northwest", "West", "Southwest", "South", "Southeast"][int(((a + 22.5) % 360) // 45)]


# names (draft, 2026-12-27): towns, villages and CDPs holding most residents; Trenton's parts by landmark
NAMES = {"45940-SD001-01": "Hiltonia & Cadwalader Heights", "45940-SD001-02": "Chambersburg & South Trenton", "45940-SD001-03": "North & East Trenton",
         "45940-SD001-04": "Downtown Trenton", "45940-SD002-01": "Mercerville & Hamilton Square", "45940-SD002-02": "West Hamilton",
         "45940-SD002-03": "Yardville & Groveville", "45940-SD003-02": "Lawrence & Lawrenceville", "45940-SD003-03": "Hopewell Valley",
         "28740-SD001-02": "Lake Katrine & Hurley", "28740-SD001-04": "Woodstock & the Catskills", "28740-SD001-05": "Ellenville & Rochester",
         "28740-SD002-02": "Highland & Esopus", "28740-SD002-03": "Marlboro & Plattekill", "28740-SD002-04": "Shawangunk & Wallkill",
         "33910-SD001-01": "Monticello & Thompson", "33910-SD001-03": "Mamakating & Wurtsboro", "33910-SD001-04": "Liberty & Livingston Manor",
         "33910-SD001-05": "Bethel & the Upper Delaware", "25770-SD001-01": "Milford & Matamoras", "25770-SD001-02": "Bushkill & Dingmans Ferry",
         "25770-SD001-03": "Hemlock Farms & Lackawaxen"}
rows, areas = {}, []
for cty, spec in COMM.items():
    cb = CBSA[cty]; cts = [t for t in T if t[:5] == cty]
    comms = []
    for s in spec:
        if s[0] == "split":
            tt = [t for t in cts if TOWN(t) == s[1]]
            for p in split(tt, s[2]):
                comms.append((f"{s[1].split(' ')[0]} ({compass(p, tt)})", p))
        else:
            tt = [t for t in cts if TOWN(t) in s]
            assert tt, s
            names = [x.rsplit(" ", 1)[0] if x.split(" ")[-1] in ("town", "township", "city", "borough") else x for x in s]
            comms.append((" & ".join(names) if len(names) <= 2 else ", ".join(names[:2]) + " & others", tt))
    used = [t for _, p in comms for t in p]
    assert len(used) == len(set(used)) == len(cts), (cty, len(used), len(set(used)), len(cts))
    for di, (dn, sdi) in enumerate(DIST[cty]):
        did = f"{cb}-D{di + 1:02d}"
        areas.append(dict(level="district", id=did, cbsa=cb, name=dn, parent=cb, members=""))
        for si in sdi:
            sn, ci = SD[cty][si]; sid = f"{cb}-SD{si + 1:03d}"
            areas.append(dict(level="subdistrict", id=sid, cbsa=cb, name=sn, parent=did, members=""))
            for j, c in enumerate(ci):
                cn, p = comms[c]; cid = f"{sid}-{j + 1:02d}"
                areas.append(dict(level="community", id=cid, cbsa=cb, name=NAMES.get(cid, cn), parent=sid, members=";".join(sorted({TOWN(t) for t in p}))))
                for t in p: rows[t] = dict(tract_geoid=t, cbsa=cb, county_fips=cty, community_id=cid, subdistrict_id=sid, district_id=did, subregion_id="")
assert len(rows) == len(T), (len(rows), len(T))
ch = collections.defaultdict(list)
for t, r in rows.items():
    for lv in ("community_id", "subdistrict_id", "district_id"): ch[r[lv]].append(t)
for a in areas:
    ts = ch[a["id"]]; a["pop2025"] = round(sum(POP[t] for t in ts)); a["jobs"] = sum(int(T[t]["jobs"]) for t in ts); a["tracts"] = len(ts)
    a["contiguous"] = connected(ts) if ts else ""
w = csv.DictWriter(open(os.path.join(HERE, "draft_tracts.csv"), "w", newline=""), fieldnames=list(next(iter(rows.values())))); w.writeheader(); w.writerows(rows.values())
w = csv.DictWriter(open(os.path.join(HERE, "draft_areas.csv"), "w", newline=""), fieldnames=list(areas[0])); w.writeheader(); w.writerows(areas)
for a in areas:
    print(f"{'  ' * ['district', 'subdistrict', 'community'].index(a['level'])}{a['id']:20s} {a['name'][:44]:44s} {a['pop2025'] / 1e3:6.1f}k  jobs {a['jobs'] / 1e3:5.1f}k  {'' if a['contiguous'] else 'NOT CONTIGUOUS'}")
