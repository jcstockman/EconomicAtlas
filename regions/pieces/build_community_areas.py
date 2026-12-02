"""Community areas: groups of whole 2020 tracts inside subareas and metro counties (docs/specs/community-areas.md).

A level below subareas for the Metro Viewer, built for every tract in the 113 metro areas (Puerto Rico left out):
  parents       the subarea holding the tract (crosswalk_tract_subarea.csv), or, in a metro county without subareas, the
                county (regions/units, regions/metros). Community areas never cross a parent's line.
  official sets Chicago's 77 community areas and New York City's 2020 neighbourhood tabulation areas (residential ones)
                are kept as they are. Each tract goes to the area holding most of its 2020 residents (block points); a
                part of an official area in another parent stays a part when it holds half of the area's residents or
                15,000 or more, and otherwise joins a neighbouring area in its parent. An official area of more than
                100,000 residents is split into ceil(residents / 40,000) parts as generated groups are, named
                "<area> (<compass>)" from its own centre
  places        a tract's place is the incorporated place or CDP holding most of its 2020 residents (block assignment
                files x block populations, TIGERweb), when that is at least half of them; outside places, the town or
                township (a county subdivision that is an active government, FUNCSTAT A) holding half of them
  grouping      elsewhere, inside each parent: connected runs of tracts of the same place start as groups; a group of
                more than 40,000 residents is split into k = round(residents / 25,000) contiguous parts (seeds far apart,
                residents-weighted centres; region growing; boundary tracts moved toward balance); a group of under
                15,000 joins a neighbouring group, preferring one where the result stays at most 40,000, then one of the
                same place, then the smallest. Repeated until sizes hold. A parent of under 30,000 residents is one area.
                Tracts touch when their shoreline-clipped polygons share a line (2020 cartographic boundaries); a part of
                a parent touching nothing else in it (islands, water-only tracts) is linked to its nearest tract
  sizes         15,000-40,000 residents (2020), median about 25,000; official areas may fall outside
  IDs           <parent>-NN, numbered from the north-west
  names         official areas keep their names. Otherwise from the places and towns of the area's tracts: one holding
                half the residents and 90% of its own residents in the metro inside the area gives its name (with a second
                one holding a quarter: "A & B"); a place split among areas gives "<compass> <place>" from the place's
                centre ("Central" near it, "Far" well out); places of a fifth each or more: "A & B", "A, B & C"; else the USGS GNIS
                populated place nearest the area's centre; else "<compass> <county>". Names repeated in a metro add the
                nearest GNIS populated place (": Anderson Mill"), then the ZIP code, then a number. community_names.csv overrides by ID
Writes next to this script: crosswalk_tract_community.csv, community_areas_summary.csv, community_areas.geojson.
usage: python3 build_community_areas.py --cache DIR [--prefetch]   (--prefetch: only fetch the county block lists)
"""
import argparse, collections, csv, heapq, io, json, math, os, pickle, re, sys, urllib.parse, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402

LO, TARGET, HI = 15000, 25000, 40000
OFFICIAL_SPLIT = 100000   # an official area of more residents is split into ceil(residents / HI) parts
NYC = ("36005", "36047", "36061", "36081", "36085")
OFFICIAL = {  # name: (URL, name field, 2020 counties, keep-feature test)
    "Chicago community areas": ("https://data.cityofchicago.org/resource/igwz-8jzy.geojson?$limit=1000", "community", ("17031",),
                                lambda p: True),
    "NYC 2020 NTAs": ("https://data.cityofnewyork.us/resource/9nt8-h7nd.geojson?$limit=1000", "ntaname", NYC,
                      lambda p: str(p.get("ntatype")) == "0"),
}
GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip"
GAZ_COUSUB = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_cousubs_national.zip"
GNIS = "https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_National_Text.zip"
SUFFIX = (r" (city|town|village|borough|CDP|municipality|city and borough|urban county|consolidated government.*|metropolitan government.*|"
          r"unified government.*|metro government.*|metro township|zona urbana|comunidad|plantation|gore|grant|location|purchase)$")
CONSOLIDATED = {"Nashville-Davidson": "Nashville", "Louisville/Jefferson County": "Louisville", "Lexington-Fayette": "Lexington",
                "Athens-Clarke County": "Athens", "Augusta-Richmond County": "Augusta", "Macon-Bibb County": "Macon",
                "Columbus city": "Columbus", "Urban Honolulu": "Honolulu"}
JUNK = re.compile(r"\(historical\)|\d|\b(Number|No|Unit|Units|Section|Phase|Tract|Addition|Subdivision|Mobile|Mobil\w*|Trailer|RV|Court|"
                  r"Apartments?|Condominiums?|Estates|at|de|del|I|II|III|IV|V|VI)\b")
COMPASS = ["East", "Northeast", "North", "Northwest", "West", "Southwest", "South", "Southeast"]


def base_name(n):
    """'Edison township' -> 'Edison Township', 'Hempstead town' -> 'Hempstead', 'Nashville-Davidson metropolitan government (balance)' -> 'Nashville-Davidson'."""
    n = re.sub(r" \(balance\)$", "", n.strip())
    if re.search(r" (charter )?township$", n):
        return re.sub(r" (charter )?township$", " Township", n)
    n = re.sub(SUFFIX, "", n)
    return CONSOLIDATED.get(n, n)


def county_blocks(c):
    """2020 blocks of one 2020 county as [GEOID, POP100, lat, lon] (TIGERweb, paged at 100,000)."""
    def get():
        out, off = [], 0
        while True:
            q = urllib.parse.urlencode({"where": f"STATE='{c[:2]}' AND COUNTY='{c[2:]}'", "outFields": "GEOID,POP100,INTPTLAT,INTPTLON",
                                        "returnGeometry": "false", "f": "json", "resultOffset": off, "resultRecordCount": 100000,
                                        "orderByFields": "GEOID"})
            d = bx._open(bx.TG + "10/query?" + q)
            fs = d.get("features") or []
            out += [[f["attributes"]["GEOID"], f["attributes"]["POP100"] or 0, round(float(f["attributes"]["INTPTLAT"]), 6),
                     round(float(f["attributes"]["INTPTLON"]), 6)] for f in fs]
            if not d.get("exceededTransferLimit") or not fs:
                return {"blocks": out}
            off += len(fs)
    return bx.cached("tigerweb blocks2020 county " + c, get, "TIGERweb 2020 blocks, county " + c)["blocks"]


def load_tracts():
    um = {r["unit_id"]: r for r in csv.DictReader(open(os.path.join(R, "metros", "crosswalk_unit_metro.csv"))) if r["district_id"]}
    tu = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))}
    ts = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(HERE, "crosswalk_tract_subarea.csv")))}
    tracts = {t: r for t, r in tu.items() if r["unit_id"] in um and t[:2] != "72"}
    return tracts, {t: ts.get(t) or r["unit_id"] for t, r in tracts.items()}, {t: um[r["unit_id"]]["cbsa"] for t, r in tracts.items()}


def components(nodes, adj):
    nodes = set(nodes); seen, out = set(), []
    for s in sorted(nodes):
        if s in seen:
            continue
        comp, stack = [], [s]; seen.add(s)
        while stack:
            x = stack.pop(); comp.append(x)
            for y in adj[x]:
                if y in nodes and y not in seen:
                    seen.add(y); stack.append(y)
        out.append(comp)
    return out


def inputs(tracts, parent, c20, kids, km):
    """Block residents, centres and places per tract; tract adjacency; official-set membership."""
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    from shapely.validation import make_valid

    # blocks: residents, residents-weighted centres, places; block points kept only where official sets are read
    place_of_block = {}
    for ss in sorted({c[:2] for c in c20}):
        up = bk.ST[ss].upper()
        with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=ss, ST=up))).open(f"BlockAssign_ST{ss}_{up}_INCPLACE_CDP.txt") as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
            for bl, pl in r:
                if pl:
                    place_of_block[bl] = ss + pl
    mcd_name = {}   # county subdivisions that are active governments (towns, townships): FUNCSTAT A
    with zipfile.ZipFile(bx.fetch(GAZ_COUSUB)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            d = dict(zip(h, [x.strip() for x in row]))
            if d["FUNCSTAT"] == "A":
                mcd_name[d["GEOID"]] = d["NAME"]
    mcd_of_block = {}
    for ss in sorted({c[:2] for c in c20}):
        up = bk.ST[ss].upper()
        with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=ss, ST=up))) as z:
            if f"BlockAssign_ST{ss}_{up}_MCD.txt" not in z.namelist():
                continue
            with z.open(f"BlockAssign_ST{ss}_{up}_MCD.txt") as fh:
                r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
                for bl, co, cs in r:
                    if ss + co + cs in mcd_name:
                        mcd_of_block[bl] = ss + co + cs
    off_counties = {c for v in OFFICIAL.values() for c in v[2]}
    pop, acc = collections.Counter(), collections.defaultdict(lambda: [0.0, 0.0, 0.0])
    tplace, tmcd, bpts = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for c in c20:
        for g, p, la, lo in county_blocks(c):
            t = g[:11]
            if t not in tracts:
                continue
            pop[t] += p; q = acc[t]; w = p + 0.01; q[0] += la * w; q[1] += lo * w; q[2] += w
            tplace[t][place_of_block.get(g)] += p; tmcd[t][mcd_of_block.get(g)] += p
            if p > 0 and c in off_counties:
                bpts[t].append((p, la, lo))
    del place_of_block, mcd_of_block
    cen = {t: (q[0] / q[2], q[1] / q[2]) for t, q in acc.items()}
    plc = {}
    for t in tracts:
        top = tplace[t].most_common(1)
        plc[t] = top[0][0] if top and top[0][0] and pop[t] > 0 and top[0][1] >= 0.5 * pop[t] else None
        if not plc[t]:   # outside places: the town or township, where it is a government
            top = tmcd[t].most_common(1)
            plc[t] = top[0][0] if top and top[0][0] and pop[t] > 0 and top[0][1] >= 0.5 * pop[t] else None
    gaz = {}
    with zipfile.ZipFile(bx.fetch(GAZ)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            d = dict(zip(h, [x.strip() for x in row])); gaz[d["GEOID"]] = d["NAME"]
    gaz.update(mcd_name)
    print(f"blocks read: {sum(pop.values()):,} residents; tracts in a place {sum(1 for v in plc.values() if v and len(v) == 7):,}, "
          f"in a town or township outside places {sum(1 for v in plc.values() if v and len(v) == 10):,}", flush=True)

    # adjacency: shared lines between shoreline-clipped tract polygons, inside the same parent
    geo = bx.land_tracts(sorted({r["county_fips"] for r in tracts.values()}))
    ids = [t for t in tracts if t in geo]; G = [geo[t] for t in ids]; tree = STRtree(G)
    adj, shared = collections.defaultdict(set), {}
    for i, t in enumerate(ids):
        for j in tree.query(G[i]):
            u = ids[j]
            if u > t and parent[u] == parent[t]:
                L = G[i].boundary.intersection(G[j].boundary).length
                if L > 1e-6:
                    adj[t].add(u); adj[u].add(t); shared[(t, u)] = shared[(u, t)] = L
    linked = 0
    for p, ts in kids.items():   # parts touching nothing else in their parent: a link to the nearest tract, until connected
        while True:
            comps = components(ts, adj)
            if len(comps) == 1:
                break
            comp = min(comps, key=len); cs = set(comp)
            x, y = min(((x, y) for x in comp for y in ts if y not in cs), key=lambda e: km(cen[e[0]], cen[e[1]]))
            adj[x].add(y); adj[y].add(x); shared[(x, y)] = shared[(y, x)] = 1e-9; linked += 1
    print(f"adjacency: {sum(len(v) for v in adj.values()) // 2:,} pairs; {linked} links across water or gaps", flush=True)

    # official sets: tract -> area holding most of its residents
    official = {}
    for name, (url, key, cos, keep) in OFFICIAL.items():
        feats = [f for f in bx.cached(url, lambda: bx._open(url), name)["features"] if f.get("geometry") and keep(f["properties"])]
        fix = lambda n: {"Ohare": "O'Hare", "Mckinley Park": "McKinley Park"}.get(n.title(), n.title())   # Chicago's names are upper case
        polys = [(fix(f["properties"][key]) if key == "community" else f["properties"][key], make_valid(shape(f["geometry"]))) for f in feats]
        ptree = STRtree([g for _, g in polys])
        for t in tracts:
            if t[:5] not in cos:
                continue
            votes = collections.Counter()
            for p_, la, lo in bpts[t]:
                pt = Point(lo, la)
                for j in ptree.query(pt):
                    if polys[j][1].covers(pt):
                        votes[polys[j][0]] += p_; break
            if votes:
                official[t] = votes.most_common(1)[0][0]
        print(f"{name}: {len(polys)} areas, {sum(1 for t in official if t[:5] in cos):,} tracts", flush=True)
    off_tot = collections.Counter()
    for t, n in official.items():
        off_tot[n] += pop[t]
    return pop, cen, plc, tplace, gaz, geo, adj, shared, official, off_tot


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--prefetch", action="store_true")
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args(); bx.CACHE = a.cache
    tracts, parent, metro = load_tracts()
    c20 = sorted({t[:5] for t in tracts})
    print(f"tracts {len(tracts):,} in {len(set(parent.values())):,} parents, {len(c20)} 2020 counties", flush=True)
    if a.prefetch:
        from concurrent.futures import ThreadPoolExecutor
        done = [0]
        def one(c):
            county_blocks(c); done[0] += 1
            if done[0] % 50 == 0:
                print(f"  blocks: {done[0]}/{len(c20)} counties", flush=True)
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(one, c20))
        print("prefetch done"); return

    from shapely.ops import unary_union
    km = lambda p, q: math.hypot((p[0] - q[0]) * 111.0, (p[1] - q[1]) * 111.0 * math.cos(math.radians((p[0] + q[0]) / 2)))
    kids = collections.defaultdict(list)
    for t in sorted(tracts):
        kids[parent[t]].append(t)
    sp = os.path.join(a.cache, "community_inputs.pkl")
    if a.reuse and os.path.exists(sp):   # inputs of the last run (for trying grouping rules)
        pop, cen, plc, tplace, gaz, geo, adj, shared, official, off_tot = pickle.load(open(sp, "rb"))
    else:
        pop, cen, plc, tplace, gaz, geo, adj, shared, official, off_tot = inputs(tracts, parent, c20, kids, km)
        pickle.dump((pop, cen, plc, tplace, gaz, geo, adj, shared, official, off_tot), open(sp, "wb"))

    P = lambda g: sum(pop[t] for t in g)
    lab = lambda g: collections.Counter(plc[t] for t in g).most_common(1)[0][0]

    def border(g, h):
        hs = set(h)
        return sum(shared.get((x, y), 0) for x in g for y in adj[x] if y in hs)

    def merge_small(groups, small, cap=HI):
        """Join each group for which small(group) holds to a neighbour, smallest first, until none can move."""
        groups = [list(g) for g in groups]
        while True:
            where = {t: i for i, g in enumerate(groups) for t in g}
            cand = sorted((i for i, g in enumerate(groups) if small(g)), key=lambda i: P(groups[i]))
            for i in cand:
                g = groups[i]
                nb = {where[y] for x in g for y in adj[x] if where.get(y, i) != i}
                if not nb:
                    continue
                lg = lab(g); bd = {j: border(g, groups[j]) for j in nb}
                j = min(nb, key=lambda j: (P(groups[j]) + P(g) > cap, bd[j] < 1e-6, lg is None or lab(groups[j]) != lg, P(groups[j]), -bd[j]))
                groups[j] += g; groups.pop(i); break
            else:
                return groups

    def split(g, k, first=None):
        """k contiguous parts of the connected group g: seeds far apart; the smallest part takes its nearest free neighbour, in
        turn; then boundary tracts move from a larger part to a smaller neighbouring one while that evens them out."""
        gs = set(g); C = {t: cen[t] for t in g}
        cand = [t for t in g if pop[t] > 0] or list(g)
        seeds = [first or max(cand, key=lambda t: (pop[t], t))]
        while len(seeds) < min(k, len(cand)):
            seeds.append(max((t for t in cand if t not in seeds), key=lambda t: (min(km(C[t], C[s]) for s in seeds), t)))
        k = len(seeds)
        part = {s: i for i, s in enumerate(seeds)}; size = [pop[s] for s in seeds]
        front = [{y for y in adj[s] if y in gs} for s in seeds]
        while len(part) < len(g):
            live = [i for i in range(k) if front[i] - part.keys()]
            if not live:
                break
            i = min(live, key=lambda i: (size[i], i))
            y = min(front[i] - part.keys(), key=lambda y: (km(C[y], C[seeds[i]]), y))
            part[y] = i; size[i] += pop[y]; front[i] |= {z for z in adj[y] if z in gs}
        for x in g:   # not reached (should not happen in a connected group): the nearest seed
            if x not in part:
                part[x] = min(range(k), key=lambda i: km(C[x], C[seeds[i]])); size[part[x]] += pop[x]
        for _ in range(60):
            moved = False
            for x in sorted(g):
                i = part[x]
                for j in sorted({part[y] for y in adj[x] if y in gs} - {i}):
                    if size[j] + pop[x] >= size[i] or pop[x] == 0:
                        continue
                    rest = [z for z in g if part[z] == i and z != x]
                    if rest and len(components(rest, adj)) == 1:
                        part[x] = j; size[i] -= pop[x]; size[j] += pop[x]; moved = True; break
            if not moved:
                break
        out = collections.defaultdict(list)
        for x in g:
            out[part[x]].append(x)
        return [v for v in out.values() if v]

    def best_split(g, k):
        """split(); when a part falls outside 15,000-40,000, the best of restarts from other first seeds."""
        bad = lambda s: (min(P(x) for x in s) < LO or max(P(x) for x in s) > HI, max(P(x) for x in s) - min(P(x) for x in s))
        out = split(g, k)
        if bad(out)[0]:
            for t in sorted(t for t in g if pop[t] > 0)[:60]:
                s = split(g, k, t)
                if bad(s) < bad(out):
                    out = s
        return out

    def generate(ts):
        if P(ts) < 2 * LO:
            return [list(ts)]
        key = lambda t: plc[t] or ("none", t[:5])
        groups = [c for lb in sorted({key(t) for t in ts}, key=str) for c in components([t for t in ts if key(t) == lb], adj)]
        for _ in range(8):
            nxt = []
            for g in groups:
                k = round(P(g) / TARGET)
                nxt += best_split(g, k) if P(g) > HI and k >= 2 else [g]
            groups = merge_small(nxt, lambda g: P(g) < LO)
            if all(P(g) <= HI for g in groups):
                break
        out = []
        for g in groups:   # still above 40,000 (a small group with only one neighbour): the split with the most even parts of 15,000+
            if P(g) > HI:
                tries = [s for k in range(2, max(2, P(g) // LO) + 1) for s in [best_split(g, k)] if min(P(x) for x in s) >= LO]
                if tries:
                    out += min(tries, key=lambda s: (max(P(x) for x in s) > HI, abs(sum(P(x) for x in s) / len(s) - TARGET)))
                    continue
            out.append(g)
        return out

    areas = []   # (parent, tracts, kind, official name)
    for p, ts in kids.items():
        off = [t for t in ts if t in official]
        rest = [t for t in ts if t not in official]
        if off:
            name_of = lambda g: collections.Counter(official[t] for t in g if t in official).most_common(1)[0][0]
            groups = [[t for t in off if official[t] == n] for n in sorted({official[t] for t in off})]   # parts across water stay one area
            sliver = lambda g: all(t in official for t in g) and P(g) < LO and P(g) < 0.5 * off_tot[name_of(g)]
            gen = [c for c in components(rest, adj) for c in (generate(c) if P(c) >= LO else [c])]
            groups = merge_small(groups + gen, lambda g: sliver(g) or (not any(t in official for t in g) and P(g) < LO), cap=10 ** 9)
            for g in groups:
                if not any(t in official for t in g):
                    areas.append((p, g, "generated", ""))
                elif P(g) > OFFICIAL_SPLIT:   # Elmhurst, Near North Side, Lake View...: parts named after the official area
                    areas += [(p, x, "official part", name_of(g)) for x in best_split(g, math.ceil(P(g) / HI))]
                else:
                    areas.append((p, g, "official", name_of(g)))
        else:
            for g in generate(ts):
                areas.append((p, g, "whole parent" if len(g) == len(ts) else "generated", ""))

    # IDs from the north-west, shapes, names, outputs
    by_p = collections.defaultdict(list)
    for x in areas:
        by_p[x[0]].append(x)
    sub_names = {r["subarea_id"]: r["name"] for r in csv.DictReader(open(os.path.join(HERE, "subareas_summary.csv")))}
    cty_names = {r["county_fips"]: r["county"] for r in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv")))}

    def cy(g):
        w = [pop[t] + 1 for t in g]
        return (sum(cen[t][0] * x for t, x in zip(g, w)) / sum(w), sum(cen[t][1] * x for t, x in zip(g, w)) / sum(w))
    A = []   # dicts per area
    for p in sorted(by_p):
        xs = sorted(by_p[p], key=lambda x: (-round(cy(x[1])[0] * 20), cy(x[1])[1]))
        for n, (_, g, kind, oname) in enumerate(xs, 1):
            gs = [geo[t] for t in g if t in geo]
            A.append({"id": f"{p}-{n:02d}", "parent": p, "g": g, "kind": kind, "oname": oname, "c": cy(g),
                      "poly": unary_union(gs) if gs else None, "metro": metro[g[0]]})

    # places and towns: residents per metro, centre and spread (for compass names)
    U = collections.defaultdict(lambda: [0, 0.0, 0.0])
    for t in tracts:
        if plc[t]:
            u = U[(metro[t], plc[t])]; u[0] += pop[t]; u[1] += cen[t][0] * pop[t]; u[2] += cen[t][1] * pop[t]
    ucen = {k: (v[1] / v[0], v[2] / v[0]) for k, v in U.items() if v[0]}
    spread = collections.Counter()
    for t in tracts:
        if plc[t] and (metro[t], plc[t]) in ucen:
            spread[(metro[t], plc[t])] += pop[t] * km(cen[t], ucen[(metro[t], plc[t])]) ** 2
    rms = {k: math.sqrt(spread[k] / U[k][0]) for k in ucen}

    def compass(c, o, r):
        """'Central' within 0.3 of the place's spread (root mean square distance of its residents) from its centre, 'Far ...'
        beyond 1.5 of it, else the direction."""
        d = km(c, o)
        if d < 0.3 * r:
            return "Central"
        ang = math.degrees(math.atan2((c[0] - o[0]) * 111.0, (c[1] - o[1]) * 111.0 * math.cos(math.radians(o[0]))))
        return ("Far " if d > 1.5 * r else "") + COMPASS[int(((ang + 22.5) % 360) // 45)]

    zips = collections.defaultdict(collections.Counter)   # tract: {ZCTA: residents, shared by land area}
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for d in csv.DictReader(fh, delimiter="|"):
            t = d["GEOID_TRACT_20"]
            if t in tracts and d["GEOID_ZCTA5_20"] and int(d["AREALAND_TRACT_20"] or 0) > 0:
                zips[t][d["GEOID_ZCTA5_20"]] += pop[t] * int(d["AREALAND_PART"]) / int(d["AREALAND_TRACT_20"])

    # USGS GNIS populated places (public domain): plain names of up to three words (not historical ones, numbered subdivisions,
    # mobile-home or RV parks, estates, apartments)
    states = {t[:2] for t in tracts}
    known = collections.defaultdict(dict)   # metro: {place or town name, lower case: unit}
    for (m, u) in U:
        for n in (base_name(gaz.get(u, u)), re.sub(r" Township$", "", base_name(gaz.get(u, u)))):
            known[m][n.lower()] = u
    gn = []
    with zipfile.ZipFile(bx.fetch(GNIS)) as z, z.open([x for x in z.namelist() if x.endswith(".txt")][0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="utf-8-sig"), delimiter="|"); h = next(r)
        fi, ci, si, yi, xi = (h.index(x) for x in ("feature_name", "feature_class", "state_numeric", "prim_lat_dec", "prim_long_dec"))
        for row in r:
            if row[ci] == "Populated Place" and row[si] in states and row[yi] and not JUNK.search(row[fi]) and len(row[fi].split()) <= 3:
                gn.append((row[fi], float(row[yi]), float(row[xi])))
    from shapely.geometry import Point
    from shapely.strtree import STRtree
    gtree = STRtree([Point(x, y) for _, y, x in gn])

    def gnis(a, avoid=()):
        """The GNIS populated place nearest the area's centre, inside it; not a place or town of the metro with no residents in
        the area, nor the place the area is already named after."""
        if a["poly"] is None:
            return ""
        own = {plc[t] for t in a["g"] if plc[t]}
        bad = lambda n: n in avoid or n.lower() in a["name"].lower() or (n.lower() in known[a["metro"]] and known[a["metro"]][n.lower()] not in own)
        hits = [gn[j] for j in gtree.query(a["poly"], predicate="contains") if not bad(gn[j][0])]
        return min(hits, key=lambda h: (km(a["c"], (h[1], h[2])), h[0]))[0] if hits else ""

    bases = collections.defaultdict(set)
    for k, v in gaz.items():
        bases[k[:2]].add(base_name(v).lower())
    hand = {}
    hp = os.path.join(HERE, "community_names.csv")
    if os.path.exists(hp):
        hand = {r["community_id"]: r["name"] for r in csv.DictReader(open(hp)) if r["name"].strip()}
    for a in A:
        res = collections.Counter()
        for t in a["g"]:
            res[plc[t]] += pop[t]
        tot = sum(res.values()) or 1
        lead = [(u, v / tot) for u, v in res.most_common() if u]
        whole = lambda u: res[u] >= 0.9 * U[(a["metro"], u)][0]
        nm = lambda u: base_name(gaz.get(u, u))
        if a["kind"] == "official":
            a["name"], a["rule"] = a["oname"], "official"
        elif a["kind"] == "official part":
            whole_g = [t for b in A if b["kind"] == "official part" and b["parent"] == a["parent"] and b["oname"] == a["oname"] for t in b["g"]]
            o = cy(whole_g); r = math.sqrt(sum(pop[t] * km(cen[t], o) ** 2 for t in whole_g) / max(1, P(whole_g)))
            d = compass(a["c"], o, r).replace("Far ", "")
            a["name"] = a["oname"][:-1] + f", {d})" if a["oname"].endswith(")") else f"{a['oname']} ({d})"   # 'Upper West Side (Central, Northeast)'
            a["rule"] = "official part"
        elif lead and lead[0][1] >= 0.5:
            u = lead[0][0]
            if whole(u):
                a["name"], a["rule"] = nm(u), "place"
            else:
                d = compass(a["c"], ucen[(a["metro"], u)], rms[(a["metro"], u)])
                paren = f"{d} {nm(u)}".lower() in bases[u[:2]] or re.match(r"(North|South|East|West|Central)\b", nm(u))
                a["name"] = f"{nm(u)} ({d})" if paren else f"{d} {nm(u)}"   # 'Las Vegas (North)', not the city of North Las Vegas
                a["rule"] = "place part"
            if len(lead) > 1 and lead[1][1] >= 0.25 and whole(lead[1][0]):
                a["name"] += " & " + nm(lead[1][0])
        elif [u for u, sh in lead if sh >= 0.2]:
            us = list(dict.fromkeys(nm(u) for u, sh in lead if sh >= 0.2))[:3]
            tw = len(us) > 1 and all(x.endswith(" Township") for x in us)
            us = [x[:-9] for x in us] if tw else us
            for n in range(len(us), 0, -1):   # as many as fit in 45 characters
                a["name"] = (us[0] if len(us[:n]) == 1 else ", ".join(us[:n - 1]) + " & " + us[n - 1]) + (" Townships" if tw else "")
                if len(a["name"]) <= 45:
                    break
            a["rule"] = "places"
        else:
            a["name"] = ""; gname = gnis(a)
            if gname:
                a["name"], a["rule"] = gname, "gnis"
            else:
                co = tracts[a["g"][0]]["county_fips"]
                cc = [t for t in tracts if tracts[t]["county_fips"] == co]
                a["name"], a["rule"] = f"{compass(a['c'], cy(cc), 1e-9)} {re.sub(' (County|Parish|Borough|Municipality)$', '', cty_names.get(co, co))}", "county"
    # names repeated in a metro: the nearest GNIS populated place
    for _ in range(2):
        seen = collections.defaultdict(list)
        for a in A:
            seen[(a["metro"], a["name"])].append(a)
        for (m, name), xs in seen.items():
            if len(xs) > 1:
                used = set()
                for a in sorted(xs, key=lambda a: a["id"]):
                    gname = gnis(a, used)
                    if gname and ":" not in a["name"]:
                        used.add(gname); a["name"] += ": " + gname
    seen = collections.defaultdict(list)   # still repeated: the ZIP code area holding most residents, then a number
    for a in A:
        seen[(a["metro"], a["name"])].append(a)
    for xs in seen.values():
        if len(xs) > 1:
            used = set()
            for a in sorted(xs, key=lambda a: -P(a["g"])):   # each takes its largest ZIP code area not taken by another
                z = collections.Counter()
                for t in a["g"]:
                    z.update(zips[t])
                zs = [k for k, _ in z.most_common() if k not in used]
                if zs:
                    used.add(zs[0])
                    a["name"] = a["name"][:-1] + f", {zs[0]})" if a["name"].endswith(")") else a["name"] + f" ({zs[0]})"
    seen = collections.defaultdict(list)
    for a in A:
        seen[(a["metro"], a["name"])].append(a)
    for xs in seen.values():
        if len(xs) > 1:
            for i, a in enumerate(sorted(xs, key=lambda a: a["id"]), 1):
                a["name"] += f" {i}"
    for a in A:
        if a["id"] in hand:
            a["name"], a["rule"] = hand[a["id"]], "hand"

    rows, cw, feats = [], [], []
    for a in A:
        g, poly = a["g"], a["poly"]; pl = collections.Counter()
        for t in g:
            pl.update(tplace[t])
        tot = sum(pl.values()) or 1
        top = [(gaz.get(k, k), v / tot) for k, v in pl.most_common(4) if k][:3]
        pp = round(4 * math.pi * poly.area / poly.length ** 2, 3) if poly is not None and poly.length else ""
        rows.append({"community_id": a["id"], "name": a["name"], "name_rule": a["rule"], "parent_id": a["parent"],
                     "parent_name": sub_names.get(a["parent"], ""), "metro": a["metro"], "kind": a["kind"], "official_name": a["oname"],
                     "pop2020": P(g), "tracts": len(g), "parts": len(getattr(poly, "geoms", [poly])) if poly else 0,
                     "polsby_popper": pp, "lat": round(a["c"][0], 5), "lon": round(a["c"][1], 5),
                     "places": "; ".join(f"{x} {b:.0%}" for x, b in top)})
        for t in g:
            cw.append({"tract_geoid": t, "community_id": a["id"], "parent_id": a["parent"], "unit_id": tracts[t]["unit_id"], "metro": metro[t],
                       "pop2020": pop[t], "place": gaz.get(plc[t], "") if plc[t] else "", "official_area": official.get(t, "")})
        if poly is not None:
            feats.append({"type": "Feature", "properties": {"community_id": a["id"], "name": a["name"], "pop2020": P(g)},
                          "geometry": json.loads(json.dumps(poly.simplify(0.0002, preserve_topology=True).__geo_interface__),
                                                 parse_float=lambda x: round(float(x), 5))})
    with open(os.path.join(HERE, "crosswalk_tract_community.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(cw[0])); w.writeheader(); w.writerows(sorted(cw, key=lambda r: r["tract_geoid"]))
    with open(os.path.join(HERE, "community_areas_summary.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(os.path.join(HERE, "community_areas.geojson"), "w") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh, separators=(",", ":"))
    ps = sorted(r["pop2020"] for r in rows); gen = [r["pop2020"] for r in rows if r["kind"] == "generated"]
    print(f"community areas {len(rows):,} {dict(collections.Counter(r['kind'] for r in rows))}; residents median {ps[len(ps) // 2]:,} "
          f"(min {ps[0]:,}, max {ps[-1]:,}); generated under 15k {sum(1 for x in gen if x < LO)}, over 40k {sum(1 for x in gen if x > HI)}; "
          f"tracts {len(cw):,} of {len(tracts):,}")


if __name__ == "__main__":
    bx.fix_hash_seed()
    main()
