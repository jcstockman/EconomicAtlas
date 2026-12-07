"""Community areas: groups of whole 2020 tracts inside subareas and metro counties (docs/specs/community-areas.md).

Release 1.7 (2026-12-02), rebuilt after a review of coherence, compactness and local knowledge. Every tract of the 113
metro areas (Puerto Rico left out) is in exactly one community area; areas never cross a parent's line (the subarea
holding the tract, or the county in metro counties without subareas).
  touching      tracts touch when the line their polygons share (2020 cartographic boundaries) runs 150 m or more over
                land: rivers, lakes and bays (TIGER 2020 AREAWATER, 2 ha or more) are taken out of the line, so no area
                joins tracts across water. A part of a parent cut off by water with fewer than 6,000 residents (islands,
                water-only tracts) joins its nearest part; larger ones stay apart ("cut off by water")
  official sets Chicago's community areas and New York City's NTAs (as before) and 58 city sets in
                inputs/official/registry.csv (Boston, Philadelphia, DC clusters, Baltimore CSAs, Seattle reporting areas,
                Denver, Houston super neighborhoods, Los Angeles County statistical areas, San Francisco, San Diego and
                more): each tract goes to the unit holding most of its residents (block points) when the set holds half
                of them (tracts are never split). A unit cut by a parent's line keeps its part when that holds half the
                unit or 10,000 residents. Units under 10,000 join their most similar neighbour of the same set (Ward cost
                on the features below, doubled across the set's own groups, e.g. Philadelphia's planning districts);
                units over 60,000 are split by Ward clustering. Official units are then fixed: never split or merged away
  features      12 tract features of economic, housing and demographic character, never race or ethnicity
                (community_regions.py): density, income, poverty, degrees, ownership, ages, home values, housing age,
                working from home, no vehicle, labour-force participation; group-quarters tracts neutral
  places        a tract's place is the incorporated place or CDP holding half its 2020 residents (block assignment files),
                else the town or township holding half where those are governments (FUNCSTAT A)
  grouping      elsewhere (community_regions.place_aware_regions): runs of tracts of one place start together; places of
                12,000-50,000 stay whole; larger ones are split by contiguity-constrained Ward clustering on the features
                plus coordinates (compactness), parts of 12,000+, merging while an area's spread stays at or under 0.5
                national SD; smaller places and tracts outside places join their most similar neighbour (cost doubled
                across a place line). Sizes are looser than before by design: coherence first
  IDs           <parent>-NN, numbered from the north-west
  names         official units by their names ("Downtown" -> "Downtown Houston"); merged units by their group when they
                fill it, else "A & B"; parts of split units "<unit> (<compass>)". Generated areas: a place or town holding
                half the residents and 90% of its own gives its name (a second whole one with 15%: "A & B"); in a split
                city the area holding downtown (the tract of most jobs per square mile, 10,000+, in a place of 100,000+)
                is "Downtown <city>"; in a city with an official name set (inputs/official/name_sets.csv, release 1.7.1:
                Fort Worth's registered neighbourhood associations, Jacksonville's neighbourhood name points) the others
                take the names of the neighbourhoods holding most of their residents (15%+ each, up to two) or of the
                name points nearest their centre; others "<compass> <city>" measured from downtown ("Central" near it, "Far" well
                out), as "<city> (<compass>)" where the plain form is another place or a known district (South Boston,
                South LA...); several places: "A, B & C" (big split cities left out of lists); else the USGS GNIS
                populated place nearest the centre; else "<compass> <county>". At most 32 characters for lists. Repeats
                in a metro add the nearest GNIS place, then a number. community_names.csv (anchor_tract, name) overrides
Writes next to this script: crosswalk_tract_community.csv, community_areas_summary.csv, community_areas.geojson.
usage: python3 build_community_areas.py --cache DIR [--prefetch] [--reuse [--refresh-official] | --reuse-base]
"""
import argparse, collections, csv, heapq, io, json, math, os, pickle, re, sys, urllib.parse, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402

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


def bisect(g, adj, xy, pop):
    """two connected halves of a group of tracts cut across its longest axis, as even in residents as possible, each of
    MIN_POP or more; {} when there is none"""
    import numpy as np
    P = np.array([xy[t] for t in g]); c = P - P.mean(0)
    ax = np.linalg.svd(c, full_matrices=False)[2][0]
    order = [g[i] for i in np.argsort(c @ ax)]
    tot = sum(pop[t] for t in g); best = None; run = 0
    for i in range(1, len(order)):
        run += pop[order[i - 1]]
        a, b = order[:i], order[i:]
        if run < MIN_POP or tot - run < MIN_POP:
            continue
        if len(components(a, adj)) == 1 and len(components(b, adj)) == 1 and (best is None or abs(2 * run - tot) < best[0]):
            best = (abs(2 * run - tot), a, b)
    return {0: best[1], 1: best[2]} if best else {}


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


LO, TARGET, HI = 10000, 20000, 35000   # kept for check_pieces.py and release.py: the generated-area bounds
AREAWATER = "https://www2.census.gov/geo/tiger/TIGER2020/AREAWATER/tl_2020_{c}_areawater.zip"
GAZ_TRACT = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_tracts_national.zip"
OFF_DIR = os.path.join(HERE, "inputs", "official")
MIN_POP, MAX_POP, STOP_HET, GAMMA = 10000, 35000, 0.5, 1.0   # generated areas (release 1.8, 2026-12-07: 10-35k; was 12-50k)
OFF_MIN, OFF_MAX = 10000, 45000          # official units: smaller ones merge with their most similar neighbour, larger split (was 60k)
ISLAND = 6000                            # a part of a parent cut off by water with fewer residents joins its nearest part
WATER_MIN_M2, WATER_BUF, LAND_MIN_KM = 20000, 0.0005, 0.15   # water bodies used, their buffer (deg), land contact to touch
NAME_MAX = 32
OUT = HERE   # output folder (--out)
NS_MIN, NS_TOP = 0.15, 2                 # name sets: a name holds at least 15% of the area's residents; at most two names
GENERIC = {"downtown", "midtown", "uptown", "central", "central business district", "cbd", "north", "south", "east", "west",
           "northeast", "northwest", "southeast", "southwest", "near north", "near south", "near east", "near west", "inner city"}
# district names that are compass phrases: never generated for another part of the city (local review, 2026-12-02)
STOP_PHRASES = {"south boston", "east boston", "south los angeles", "east los angeles", "west los angeles", "south dallas", "west dallas",
                "north minneapolis", "south minneapolis", "northeast minneapolis", "east nashville", "north nashville", "south philadelphia",
                "north philadelphia", "west philadelphia", "northeast philadelphia", "south side", "north side", "west side", "east side",
                "east atlanta", "southwest atlanta", "north houston", "east end", "west end", "southwest detroit", "east detroit",
                "west seattle", "south seattle", "north seattle", "northeast seattle", "north denver", "west denver", "south denver",
                "east harlem", "south bronx", "south miami", "north miami", "west miami", "east orange", "west orange", "south orange",
                "north las vegas", "west palm beach", "north charleston", "south pasadena", "west hollywood", "north hollywood",
                "east palo alto", "south san francisco", "west sacramento", "north richland hills", "south jordan", "west jordan",
                "north little rock", "east point", "south fulton", "west allis", "south milwaukee", "north chicago", "west chicago"}


def areawater(c):
    """Water polygons of one 2020 county (TIGER/Line 2020 AREAWATER) of 2 ha or more, buffered by WATER_BUF degrees."""
    import shapefile
    from shapely.geometry import shape
    from shapely.validation import make_valid
    z = zipfile.ZipFile(bx.fetch(AREAWATER.format(c=c)))
    base = [n for n in z.namelist() if n.endswith(".shp")][0][:-4]
    r = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), dbf=io.BytesIO(z.read(base + ".dbf")))
    i = [f[0] for f in r.fields[1:]].index("AWATER")
    return [make_valid(shape(sr.shape.__geo_interface__)).buffer(WATER_BUF) for sr in r.iterShapeRecords()
            if sr.shape.points and (sr.record[i] or 0) >= WATER_MIN_M2]


def land_adjacency(tracts, parent, geo, c20):
    """{tract: {tract}} for tracts of the same parent whose shared boundary runs at least LAND_MIN_KM over land: the line
    two tract polygons share, less the county's water bodies (rivers, lakes, bays; TIGER AREAWATER, buffered), so a river
    or bay between two tracts separates them (the cartographic boundaries only clip the coast). Also {pair: km}."""
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:   # fetch first (download in parallel), then read
        list(ex.map(lambda c: bx.fetch(AREAWATER.format(c=c)), c20))
    water = []
    for n, c in enumerate(c20):
        water += areawater(c)
        if n % 100 == 0:
            print(f"  water: {n}/{len(c20)} counties, {len(water):,} bodies", flush=True)
    wtree = STRtree(water)
    ids = [t for t in tracts if t in geo]; G = [geo[t] for t in ids]; tree = STRtree(G)
    adj, length, cut = collections.defaultdict(set), {}, 0
    for i, t in enumerate(ids):
        for j in tree.query(G[i]):
            u = ids[j]
            if u <= t or parent[u] != parent[t]:
                continue
            line = G[i].boundary.intersection(G[j].boundary)
            if line.length <= 1e-6:
                continue
            hits = wtree.query(line)
            land = line.difference(unary_union([water[k] for k in hits])) if len(hits) else line
            kmlen = land.length * 111.0 * math.cos(math.radians(G[i].centroid.y)) if land.length else 0.0
            if kmlen >= LAND_MIN_KM:
                adj[t].add(u); adj[u].add(t); length[(t, u)] = length[(u, t)] = kmlen
            else:
                cut += 1
    print(f"land adjacency: {sum(len(v) for v in adj.values()) // 2:,} pairs touch on land; {cut:,} pairs touch only across water", flush=True)
    return adj, length


def official_sets():
    """The official neighbourhood sets: inputs/official/registry.csv (release 1.7) plus Chicago's community areas and New
    York City's 2020 NTAs (fetched as before). [(set_id, city, [(unit name, group label, geometry)], group geometries)]."""
    from shapely.geometry import shape
    from shapely.validation import make_valid
    out = []
    for name, (url, key, cos, keep) in OFFICIAL.items():
        feats = [f for f in bx.cached(url, lambda: bx._open(url), name)["features"] if f.get("geometry") and keep(f["properties"])]
        sid = "chicago" if key == "community" else "nyc"
        out.append((sid, "Chicago" if sid == "chicago" else "New York", [(clean_name(f["properties"][key]) if sid == "chicago" else f["properties"][key], "",
                    make_valid(shape(f["geometry"]))) for f in feats], None))
    for r in csv.DictReader(open(os.path.join(OFF_DIR, "registry.csv"))):
        d = json.load(open(os.path.join(OFF_DIR, r["file"])))
        gfield = r["group"][6:] if r["group"].startswith("field:") else ""
        units = []
        for f in d["features"]:
            p = f["properties"]; nm = clean_name(p.get(r["name_field"]), r["name_style"])
            if nm:
                units.append((nm, clean_name(p.get(gfield)) if gfield else "", make_valid(shape(f["geometry"]))))
        groups = None
        if r["group"].startswith("file:"):
            _, gf, gk = r["group"].split(":")
            groups = [(clean_name(g["properties"].get(gk)), make_valid(shape(g["geometry"]))) for g in json.load(open(os.path.join(OFF_DIR, gf)))["features"]]
        out.append((r["set_id"], r["city"], units, groups))
    return out


def official_membership(tracts, pop, sets, c20):
    """Each tract goes to the official unit holding most of its 2020 residents (block points), when the set holds at least
    half of them; units merged in a set's group take the group holding most of their tracts' residents.
    Returns {tract: (set_id, unit name, group label)}."""
    from shapely.geometry import Point
    from shapely.strtree import STRtree
    polys, meta, gpolys, gmeta = [], [], [], []
    for sid, city, units, groups in sets:
        for nm, grp, g in units:
            polys.append(g); meta.append((sid, nm, grp))
        for gl, g in groups or []:
            gpolys.append(g); gmeta.append((sid, gl))
    tree, gtree = STRtree(polys), STRtree(gpolys) if gpolys else None
    minx = min(g.bounds[0] for g in polys); bbs = [g.bounds for g in polys]
    votes, gvotes = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for c in c20:
        for b, p, la, lo in county_blocks(c):
            t = b[:11]
            if not p or t not in tracts:
                continue
            pt = Point(lo, la)
            for j in tree.query(pt):
                if polys[j].covers(pt):
                    votes[t][meta[j]] += p; break
            if gtree is not None:
                for j in gtree.query(pt):
                    if gpolys[j].covers(pt):
                        gvotes[t][gmeta[j]] += p; break
    out = {}
    for t, v in votes.items():
        (sid, nm, grp), n = v.most_common(1)[0]
        if sum(x for k, x in v.items() if k[0] == sid) >= 0.5 * max(pop.get(t, 0), 1):
            gv = [(k, x) for k, x in gvotes[t].items() if k[0] == sid]
            out[t] = (sid, nm, grp or (max(gv, key=lambda kv: kv[1])[0][1] if gv else ""))
    per = collections.Counter(v[0] for v in out.values())
    print(f"official sets: {len(sets)}; tracts in one {len(out):,}; by set (tracts): {dict(per.most_common())}", flush=True)
    return out


def name_sets(tracts, pop, cen):
    """Official neighbourhood names for cities without a complete boundary set (inputs/official/name_sets.csv):
    {place GEOID: {"kind": "polygon", "tract": {tract: {name: residents}}} or {"kind": "point", "pts": [(name, lat, lon)], "tree"}}.
    Polygon residents come from 2020 block points, as for the official sets."""
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    from shapely.validation import make_valid
    p = os.path.join(OFF_DIR, "name_sets.csv")
    out = {}
    for r in (csv.DictReader(open(p)) if os.path.exists(p) else []):
        feats = [f for f in json.load(open(os.path.join(OFF_DIR, r["file"])))["features"] if f.get("geometry") and (f["properties"].get(r["name_field"]) or "").strip()]
        if r["kind"] == "point":
            pts = [(f["properties"][r["name_field"]].strip(), f["geometry"]["coordinates"][1], f["geometry"]["coordinates"][0]) for f in feats]
            out[r["place"]] = {"kind": "point", "pts": pts, "tree": STRtree([Point(x, y) for _, y, x in pts])}
            continue
        polys = [make_valid(shape(f["geometry"])) for f in feats]; names = [f["properties"][r["name_field"]].strip() for f in feats]
        tree = STRtree(polys)
        minx, miny = min(g.bounds[0] for g in polys), min(g.bounds[1] for g in polys)
        maxx, maxy = max(g.bounds[2] for g in polys), max(g.bounds[3] for g in polys)
        res = collections.defaultdict(collections.Counter)
        cos = {t[:5] for t in tracts if minx - 0.1 <= cen[t][1] <= maxx + 0.1 and miny - 0.1 <= cen[t][0] <= maxy + 0.1}
        for c in sorted(cos):
            for b, pp, la, lo in county_blocks(c):
                t = b[:11]
                if not pp or t not in tracts or not (minx <= lo <= maxx and miny <= la <= maxy):
                    continue
                pt = Point(lo, la)
                for j in tree.query(pt):
                    if polys[j].covers(pt):
                        res[t][names[j]] += pp; break
        out[r["place"]] = {"kind": "polygon", "tract": dict(res)}
        print(f"name set {r['set_id']}: {len(feats)} polygons, residents in {len(res):,} tracts", flush=True)
    return out


def inputs17(tracts, parent, c20, pop, geo, adj0):
    """Release 1.7 inputs: land adjacency, tract land area and jobs, tract features, official membership."""
    sys.path.insert(0, os.path.join(R, "atlas"))
    import community_regions as cr
    import tract_sources as tsrc
    cp = os.path.join(bx.CACHE, "community_adj17.pkl")   # the slow part (water, features), kept between runs
    if os.path.exists(cp):
        adjl, landlen, land, jobs, Z = pickle.load(open(cp, "rb"))
        return adjl, landlen, land, jobs, Z, official_membership(tracts, pop, official_sets(), c20)
    adjl, landlen = land_adjacency(tracts, parent, geo, c20)
    land, pts = {}, {}
    with zipfile.ZipFile(bx.fetch(GAZ_TRACT)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            d = dict(zip(h, [x.strip() for x in row]))
            if d["GEOID"] in tracts:
                land[d["GEOID"]] = float(d["ALAND_SQMI"])
    jobs = tsrc.tract_jobs(set(tracts))
    Z, ngq = cr.tract_features(tracts, pop, land, {t: adjl.get(t, set()) | adj0.get(t, set()) for t in tracts}, parent, bk.acs_table)
    print(f"features: {len(Z):,} tracts; {ngq} dominated by group quarters (neutral)", flush=True)
    pickle.dump((adjl, landlen, land, dict(jobs), Z), open(cp, "wb"))
    off = official_membership(tracts, pop, official_sets(), c20)
    return adjl, landlen, land, dict(jobs), Z, off


def title_case(n):
    small = {"of", "and", "the", "at", "on", "in", "de", "la", "del"}
    out = []
    for i, w in enumerate(n.split(" ")):
        lw = w.lower()
        if w in ("II", "III", "IV") or re.fullmatch(r"[A-Z]\d*|\d+\w*", w):
            out.append(w)
        elif i and lw in small:
            out.append(lw)
        elif re.match(r"mc[a-z]", lw):
            out.append("Mc" + lw[2:].capitalize())
        else:
            out.append(re.sub(r"(?<=[-'/(.])([a-z])", lambda m: m.group(1).upper(), lw.capitalize()))
    return " ".join(out)


def clean_name(n, style=""):
    """An official unit's display name: LA County 'City of X' / 'Los Angeles - X' / 'Unincorporated - X' -> 'X'; DC cluster
    lists -> the first neighbourhood; Baltimore 'A/B/C' -> 'A, B & C'; all-capitals names in title case."""
    n = re.sub(r"\s+", " ", str(n or "")).strip()
    if style == "lacsa":
        n = re.sub(r"^(City of |Los Angeles - |Unincorporated - )", "", n)
    elif style == "list":
        n = n.split(",")[0].strip()
    elif style == "slash":
        parts = [p.strip() for p in n.split("/") if p.strip()]
        n = "" if not parts else parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " & " + parts[-1]
    if n.isupper() or n.islower():
        n = title_case(n)
    return tidy_official(n.replace("Ohare", "O'Hare"))


HONOLULU = {"AliamanuSaltLakeFostrVillAirpr": "Aliamanu, Salt Lake & Foster Village", "Dmnd Head-Kapahulu-St Louis Ht": "Diamond Head & Kapahulu",
            "Makiki-Lwr Punchbowl-Tantalus": "Makiki & Lower Punchbowl", "Mccully-Moiliili": "McCully-Moiliili"}


def tidy_official(n):
    """Shorter official labels: Austin's 'Combined NPA' and association suffixes go; Honolulu's abbreviated board names
    are spelled out; a name over 32 characters made of ' - ' or '-' joined parts keeps its first two ('A & B')."""
    n = HONOLULU.get(n, n)
    n = re.sub(r"\s+(Combined NPA|NPA|Civic Association|Neighborhood Association|Neighborhood Planning Area)$", "", n)
    n = re.sub(r"\bRmma\b", "RMMA", n)
    if len(n) > NAME_MAX:
        parts = [x.strip() for x in re.split(r" - |(?<=[a-z])-(?=[A-Z])", n) if x.strip()]
        if len(parts) > 2:
            n = f"{parts[0]} & {parts[1]}"
    return n


def main():
    global MIN_POP, MAX_POP, OFF_MIN, OFF_MAX, OUT
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--prefetch", action="store_true")
    ap.add_argument("--reuse", action="store_true", help="reuse both input stages of the last run")
    ap.add_argument("--reuse-base", action="store_true", help="reuse only the first input stage (blocks, places, shapes)")
    ap.add_argument("--refresh-official", action="store_true", help="with --reuse: recompute only the official membership (registry changed)")
    # pilots (2026-12-07): other size bounds, a few metro areas, outputs written elsewhere
    ap.add_argument("--sizes", help="MIN_POP,MAX_POP,OFF_MIN,OFF_MAX (default %d,%d,%d,%d)" % (MIN_POP, MAX_POP, OFF_MIN, OFF_MAX))
    ap.add_argument("--metros", help="CBSA codes, comma-separated: only their community areas are built")
    ap.add_argument("--out", help="folder for the outputs (default: next to this script)")
    a = ap.parse_args(); bx.CACHE = a.cache
    if a.sizes:
        MIN_POP, MAX_POP, OFF_MIN, OFF_MAX = (int(x) for x in a.sizes.split(","))
    OUT = a.out or HERE
    os.makedirs(OUT, exist_ok=True)
    sys.path.insert(0, os.path.join(R, "atlas"))
    import community_regions as cr
    tracts, parent, metro = load_tracts()
    c20 = sorted({t[:5] for t in tracts})
    print(f"tracts {len(tracts):,} in {len(set(parent.values())):,} parents, {len(c20)} 2020 counties", flush=True)
    if a.prefetch:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(county_blocks, c20))
            list(ex.map(lambda c: bx.fetch(AREAWATER.format(c=c)), c20))
        print("prefetch done"); return

    from shapely.ops import unary_union
    km = lambda p, q: math.hypot((p[0] - q[0]) * 111.0, (p[1] - q[1]) * 111.0 * math.cos(math.radians((p[0] + q[0]) / 2)))
    kids = collections.defaultdict(list)
    for t in sorted(tracts):
        kids[parent[t]].append(t)
    if a.metros:
        keep = set(a.metros.split(","))
        kids = {p_: ts_ for p_, ts_ in kids.items() if metro[ts_[0]] in keep}
    sp, sp17 = os.path.join(a.cache, "community_inputs.pkl"), os.path.join(a.cache, "community_inputs17.pkl")
    if (a.reuse or a.reuse_base) and os.path.exists(sp):
        pop, cen, plc, tplace, gaz, geo, adj0, shared, _, _ = pickle.load(open(sp, "rb"))
    else:
        pop, cen, plc, tplace, gaz, geo, adj0, shared, o16, ot16 = inputs(tracts, parent, c20, kids, km)
        pickle.dump((pop, cen, plc, tplace, gaz, geo, adj0, shared, o16, ot16), open(sp, "wb"))
    if a.reuse and os.path.exists(sp17):
        adjl, landlen, land, jobs, Z, off = pickle.load(open(sp17, "rb"))
        if a.refresh_official:
            off = official_membership(tracts, pop, official_sets(), c20)
            pickle.dump((adjl, landlen, land, jobs, Z, off), open(sp17, "wb"))
    else:
        adjl, landlen, land, jobs, Z, off = inputs17(tracts, parent, c20, pop, geo, adj0)
        pickle.dump((adjl, landlen, land, jobs, Z, off), open(sp17, "wb"))
    P = lambda g: sum(pop[t] for t in g)
    xy = {t: (cen[t][1] * 111.32 * math.cos(math.radians(cen[t][0])), cen[t][0] * 110.57) for t in tracts}

    def ward_cost(g, h):
        wg, wh = P(g) + 1, P(h) + 1
        mg = sum((pop[t] + 1) * Z[t] for t in g) / wg; mh = sum((pop[t] + 1) * Z[t] for t in h) / wh
        d = mg - mh
        return wg * wh / (wg + wh) * float(d @ d)

    areas = []   # dicts: parent, g (tracts), kind, units [(set, unit, group)], water links
    stats = collections.Counter()
    for p, ts in sorted(kids.items()):
        tset = set(ts)
        A = {t: {u for u in adjl.get(t, ()) if u in tset} for t in ts}
        # parts of the parent that touch nothing else on land: the small ones (islands, water-only tracts) link to the
        # nearest part across water; larger ones stay apart and make their own areas
        comps = cr.components(ts, A); links = []
        if len(comps) > 1:   # each small part links to the nearest tract of a part already settled (largest first)
            comps.sort(key=lambda c: (-P(c), min(c)))
            settled = set(comps[0]) | {t for c in comps[1:] if P(c) >= ISLAND for t in c}
            for comp in comps[1:]:
                if P(comp) < ISLAND:
                    x, y = min(((x, y) for x in comp for y in settled), key=lambda e: (km(cen[e[0]], cen[e[1]]), e))
                    A[x].add(y); A[y].add(x); links.append((x, y)); stats["water links"] += 1; settled |= set(comp)
        # official units in this parent: a part of a unit cut by the parent's line stays when it holds half the unit's
        # residents or OFF_MIN; units under OFF_MIN join their most similar neighbour in the same set (same group first);
        # units over OFF_MAX are split by Ward clustering as big places are
        units = collections.defaultdict(list)
        for t in ts:
            if t in off:
                units[off[t][:2]].append(t)
        ufull = collections.Counter()
        for t, v in off.items():
            ufull[v[:2]] += pop[t]
        units = {k: v for k, v in units.items() if P(v) >= 0.5 * ufull[k] or P(v) >= OFF_MIN}
        grp = {k: off[v[0]][2] for k, v in units.items()}
        uset = {k: [k] for k in units}               # merged unit -> member units
        utr = {k: list(v) for k, v in units.items()}
        while True:
            small = sorted((k for k in utr if P(utr[k]) < OFF_MIN), key=lambda k: (P(utr[k]), k))
            done = True
            for k in small:
                own = set(utr[k])
                nbk = [j for j in utr if j != k and j[0] == k[0] and any(y in own for x in utr[j] for y in A[x])]
                if not nbk:
                    continue
                j = min(nbk, key=lambda j: (ward_cost(utr[k], utr[j]) * (1 + GAMMA * (grp[j] != grp[k])), j))
                utr[j] += utr.pop(k); uset[j] += uset.pop(k); done = False; stats["official units merged"] += 1
                break
            if done:
                break
        for k in [k for k in utr if P(utr[k]) < OFF_MIN]:   # still small (no neighbour in its set): grouped like other tracts
            utr.pop(k); uset.pop(k); stats["official units too small, grouped"] += 1
        fixed, fmeta = {}, {}
        parea = sum(land.get(t, 0) for t in ts) * 2.59
        X = cr.design(Z, ts, xy, parea, max(1, round(P(ts) / 25000)))
        for k, g in sorted(utr.items()):
            members = [(m[0], m[1], grp[m]) for m in sorted(uset[k], key=lambda m: -P(units[m]))]
            if P(g) > OFF_MAX:
                lab = cr.ward_regions(g, A, X, pop, min_pop=MIN_POP, max_pop=MAX_POP, stop_het=STOP_HET)
                parts = collections.defaultdict(list)
                for t in g:
                    parts[lab[t]].append(t)
                for n, part in enumerate(sorted(parts.values(), key=min)):
                    key = f"{k[0]}|{k[1]}|part{n}"; fixed[key] = part; fmeta[key] = ("official part", members, g)
                stats["official units split"] += 1
            else:
                key = f"{k[0]}|{k[1]}"; fixed[key] = g; fmeta[key] = ("official" if len(members) == 1 else "official merged", members, g)
        lab, meta = cr.place_aware_regions(ts, A, X, pop, plc, min_pop=MIN_POP, max_pop=MAX_POP, stop_het=STOP_HET, gamma=GAMMA, fixed=fixed)
        by = collections.defaultdict(list)
        for t in ts:
            by[lab[t]].append(t)
        compof = {t: i for i, c in enumerate(comps) for t in c}
        for l, g in sorted(by.items(), key=lambda kv: min(kv[1])):
            lk = meta[l][1]
            if lk:
                kind, members, whole_unit = fmeta[lk[2:]]
            else:
                kind, members, whole_unit = ("whole parent" if len(g) == len(ts) else "generated"), [], None
            if kind == "generated" and P(g) < MIN_POP and len(comps) > 1:
                kind = "cut off by water"   # a part of the parent beyond water, too small to reach the floor on its own
            gs = [g]
            if kind == "generated" and P(g) > 1.4 * MAX_POP:   # (release 1.8) an area left far over the cap by the
                sl = cr.ward_regions(g, A, X, pop, min_pop=MIN_POP, max_pop=MAX_POP, stop_het=STOP_HET)   # joins: split again
                parts = collections.defaultdict(list)
                for t in g:
                    parts[sl[t]].append(t)
                if len(parts) < 2:   # the clustering keeps it whole (one place): cut it across its longest axis instead,
                    parts = bisect(g, A, xy, pop)   # the most even cut leaving both halves connected and over the floor
                if len(parts) > 1:
                    gs = sorted(parts.values(), key=min); stats["oversized generated areas split"] += 1
            for g in gs:
                areas.append({"parent": p, "g": g, "kind": kind, "units": members, "unit_tracts": whole_unit,
                              "links": [e for e in links if e[0] in set(g) or e[1] in set(g)]})
    print(f"grouped: {len(areas):,} areas; {dict(stats)}", flush=True)
    return areas, locals()


def name_and_write(areas, L):
    """IDs from the north-west, names, outputs (see the module docstring, names)."""
    import community_regions as cr
    from shapely.geometry import Point
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    tracts, metro, pop, cen, plc, tplace, gaz, geo, Z, off, jobs, land, km, P = (L[k] for k in
        ("tracts", "metro", "pop", "cen", "plc", "tplace", "gaz", "geo", "Z", "off", "jobs", "land", "km", "P"))
    sub_names = {r["subarea_id"]: r["name"] for r in csv.DictReader(open(os.path.join(HERE, "subareas_summary.csv")))}
    cty_names = {r["county_fips"]: r["county"] for r in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv")))}
    city_of = {"chicago": "Chicago", "nyc": "New York"}
    for r in csv.DictReader(open(os.path.join(OFF_DIR, "registry.csv"))):
        city_of[r["set_id"]] = re.sub(r" (MO|OH|NY|VA|CO|OR|NJ|MA|DC)$", "", r["city"]).replace("Washington", "Washington").replace(" County", "")

    def cy(g):
        w = [pop[t] + 1 for t in g]
        return (sum(cen[t][0] * x for t, x in zip(g, w)) / sum(w), sum(cen[t][1] * x for t, x in zip(g, w)) / sum(w))
    by_p = collections.defaultdict(list)
    for x in areas:
        by_p[x["parent"]].append(x)
    A = []
    for p in sorted(by_p):
        xs = sorted(by_p[p], key=lambda x: (-round(cy(x["g"])[0] * 20), cy(x["g"])[1]))
        for n, x in enumerate(xs, 1):
            gs = [geo[t] for t in x["g"] if t in geo]
            A.append({**x, "id": f"{p}-{n:02d}", "c": cy(x["g"]), "poly": unary_union(gs) if gs else None, "metro": metro[x["g"][0]]})

    # places and towns: residents per metro, downtown (the tract of most jobs per square mile, 10,000+, in a place of 100,000+)
    # and the origin for compass words (downtown, else the residents' centre), with the residents' spread around it
    U = collections.defaultdict(list)
    for t in tracts:
        if plc[t]:
            U[(metro[t], plc[t])].append(t)
    upop = {k: P(v) for k, v in U.items()}
    downtown, origin, rms = {}, {}, {}
    for k, ts in U.items():
        dens = [(jobs.get(t, 0) / max(land.get(t, 0), 0.05), t) for t in ts if jobs.get(t, 0) >= 1000]
        best = max(dens) if dens else None
        if best and best[0] >= 10000 and upop[k] >= 100000:
            downtown[k] = best[1]
        o = cen[downtown[k]] if k in downtown else cy(ts); origin[k] = o
        rms[k] = math.sqrt(sum(pop[t] * km(cen[t], o) ** 2 for t in ts) / max(1, upop[k]))

    def compass(c, o, r):
        d = km(c, o)
        if d < 0.3 * r:
            return "Central"
        ang = math.degrees(math.atan2((c[0] - o[0]) * 111.0, (c[1] - o[1]) * 111.0 * math.cos(math.radians(o[0]))))
        return ("Far " if d > 1.5 * r else "") + COMPASS[int(((ang + 22.5) % 360) // 45)]
    bases = collections.defaultdict(set)
    for k, v in gaz.items():
        bases[k[:2]].add(base_name(v).lower())
    known = collections.defaultdict(set)   # official unit names in each metro
    for t, (sid, nm, grp) in off.items():
        known[metro[t]].add(nm.lower())
    nm = lambda u: base_name(gaz.get(u, u))

    def disp(sid, unit):   # 'Downtown' -> 'Downtown Houston', 'North East' -> 'Northeast Tacoma', 'Central Business District' -> 'Downtown Pittsburgh'
        unit = re.sub(r"^(North|South) (East|West)$", lambda m: m.group(1) + m.group(2).lower(), tidy_official(unit))
        if re.fullmatch(r"(?i)central business district|cbd|downtown|central business district \(cbd\)", unit):
            return f"Downtown {city_of.get(sid, '')}".strip()
        return f"{unit} {city_of.get(sid, '')}".strip() if unit.lower() in GENERIC else unit
    is_dt = lambda sid, unit: disp(sid, unit).startswith("Downtown ")

    def join_list(names, tw=False):
        names = list(dict.fromkeys(n for n in names if n))
        if tw and len(names) > 1 and all(n.endswith(" Township") for n in names):
            names = [n[:-9] for n in names]; suffix = " Townships"
        else:
            suffix = ""
        for k in range(len(names), 0, -1):
            s = (names[0] if k == 1 else ", ".join(names[:k - 1]) + " & " + names[k - 1]) + suffix
            if len(s) <= NAME_MAX or k == 1:
                return s
        return ""
    meaningful = lambda g: bool(g) and not re.fullmatch(r"[\d .A-Z]{0,3}|(North|South|East|West|Central|Northeast|Northwest|Southeast|Southwest)", g)

    # USGS GNIS populated places, plain names only (no numbered subdivisions, apartments, courts, malls, junctions, projects)
    states = {t[:2] for t in tracts}
    JUNK2 = re.compile(JUNK.pattern + r"|\b(Homes|Courts?|Mall|Junction|Crossing|Plaza|Cent(er|re)|Shopping|Gardens|Towers|Manor|Village Green|Trailer|Park Apartments)\b")
    gn = []
    with zipfile.ZipFile(bx.fetch(GNIS)) as z, z.open([x for x in z.namelist() if x.endswith(".txt")][0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="utf-8-sig"), delimiter="|"); h = next(r)
        fi, ci, si, yi, xi = (h.index(x) for x in ("feature_name", "feature_class", "state_numeric", "prim_lat_dec", "prim_long_dec"))
        for row in r:
            if row[ci] == "Populated Place" and row[si] in states and row[yi] and not JUNK2.search(row[fi]) and len(row[fi].split()) <= 3:
                gn.append((row[fi], float(row[yi]), float(row[xi])))
    gtree = STRtree([Point(x, y) for _, y, x in gn])
    placenames = collections.defaultdict(set)
    for (m, u) in U:
        placenames[m].add(nm(u).lower())

    def gnis(a, avoid=()):
        if a["poly"] is None:
            return ""
        bad = lambda n: n in avoid or n.lower() in a["name"].lower() or n.lower() in placenames[a["metro"]]
        hits = [gn[j] for j in gtree.query(a["poly"], predicate="contains") if not bad(gn[j][0])]
        return min(hits, key=lambda h: (km(a["c"], (h[1], h[2])), h[0]))[0] if hits else ""

    # official neighbourhood names where a city publishes names but no complete boundary set (inputs/official/name_sets.csv):
    # a generated area that is part of the city takes the names of the neighbourhoods holding most of its residents
    # (polygons: block points; each name at least NS_MIN of the area's residents, up to two) or of the name points
    # nearest its residents' centre (points inside the area, up to two), instead of a compass name
    nsets = name_sets(tracts, pop, cen)

    def hood_names(a, u):
        ns = nsets.get(u)
        if not ns:
            return []
        if ns["kind"] == "polygon":
            res = collections.Counter()
            for t in a["g"]:
                res.update(ns["tract"].get(t, {}))
            tot = P(a["g"]) or 1
            return [n for n, v in res.most_common(NS_TOP) if v >= NS_MIN * tot]
        if a["poly"] is None:
            return []
        hits = [ns["pts"][j] for j in ns["tree"].query(a["poly"], predicate="contains")]
        return [n for n, _, _ in sorted(hits, key=lambda h: (km(a["c"], (h[1], h[2])), h[0]))[:NS_TOP]]

    for a in A:
        g = a["g"]
        if a["kind"].startswith("official"):
            mem = a["units"]; sid = mem[0][0]
            if a["kind"] == "official":
                a["name"], a["rule"] = disp(sid, mem[0][1]), "official"
            elif a["kind"] == "official merged":
                gl = {m[2] for m in mem}
                allg = len(gl) == 1 and meaningful(next(iter(gl))) and \
                    {u[1] for t, u in off.items() if u[0] == sid and u[2] in gl and L["parent"][t] == a["parent"]} <= {m[1] for m in mem}
                ordered = sorted(mem, key=lambda m: not is_dt(sid, m[1]))   # downtown first, then by residents
                a["name"] = disp(sid, next(iter(gl))) if allg else join_list([disp(sid, m[1]) for m in ordered])
                a["rule"] = "official group" if allg else "official merged"
            else:
                base = join_list([disp(sid, m[1]) for m in mem]); ug = a["unit_tracts"]
                o = cy(ug); rr = math.sqrt(sum(pop[t] * km(cen[t], o) ** 2 for t in ug) / max(1, P(ug)))
                d = compass(a["c"], o, rr).replace("Far ", "")
                a["name"] = base[:-1] + f", {d})" if base.endswith(")") else f"{base} ({d})"; a["rule"] = "official part"
            continue
        res = collections.Counter()
        for t in g:
            res[plc[t]] += pop[t]
        tot = sum(res.values()) or 1
        lead = [(u, v / tot) for u, v in res.most_common() if u]
        whole = lambda u: res[u] >= 0.9 * upop[(a["metro"], u)]
        if lead and lead[0][1] >= 0.5:
            u = lead[0][0]; k = (a["metro"], u)
            if whole(u):
                a["name"], a["rule"] = nm(u), "place"
            elif k in downtown and downtown[k] in set(g):
                a["name"], a["rule"] = f"Downtown {nm(u)}", "downtown"
            elif hood_names(a, u):
                a["name"], a["rule"] = join_list(hood_names(a, u)), "official names"
            else:
                d = compass(a["c"], origin[k], rms[k]); phrase = f"{d} {nm(u)}"
                paren = phrase.lower() in bases[u[:2]] or phrase.lower() in STOP_PHRASES or phrase.lower() in known[a["metro"]] or \
                    re.match(r"(North|South|East|West|Central)\b", nm(u))
                a["name"] = f"{nm(u)} ({d})" if paren else phrase; a["rule"] = "place part"
            sec = [x for x, sh in lead[1:3] if sh >= 0.15 and whole(x)]
            if sec and a["rule"] == "place":
                a["name"] = join_list([a["name"]] + [nm(x) for x in sec], tw=True)
        elif [u for u, sh in lead if sh >= 0.2]:
            us = [u for u, sh in lead if sh >= 0.2 and (whole(u) or upop[(a["metro"], u)] < 100000)] or [lead[0][0]]
            a["name"], a["rule"] = join_list([nm(u) for u in us[:3]], tw=True), "places"
        else:
            a["name"] = ""; gname = gnis(a)
            if gname:
                a["name"], a["rule"] = gname, "gnis"
            else:
                co = tracts[g[0]]["county_fips"]; cc = [t for t in tracts if tracts[t]["county_fips"] == co]
                a["name"], a["rule"] = f"{compass(a['c'], cy(cc), 1e-9)} {re.sub(' (County|Parish|Borough|Municipality)$', '', cty_names.get(co, co))}", "county"
    # names repeated in a metro: the nearest GNIS populated place, then a number
    for _ in range(2):
        seen = collections.defaultdict(list)
        for a in A:
            seen[(a["metro"], a["name"])].append(a)
        for xs in seen.values():
            if len(xs) > 1:
                used = set()
                for a in sorted(xs, key=lambda a: a["id"]):
                    gname = gnis(a, used)
                    if gname and ":" not in a["name"]:
                        used.add(gname); a["name"] += ": " + gname
    seen = collections.defaultdict(list)   # still repeated: each takes a different compass point around the repeats' centre
    for a in A:
        seen[(a["metro"], a["name"])].append(a)
    for xs in seen.values():
        if 1 < len(xs) <= 8:
            o = (sum(a["c"][0] for a in xs) / len(xs), sum(a["c"][1] for a in xs) / len(xs))
            ang = {a["id"]: math.degrees(math.atan2((a["c"][0] - o[0]) * 111.0, (a["c"][1] - o[1]) * 111.0 * math.cos(math.radians(o[0])))) % 360 for a in xs}
            free = list(range(8)); pairs = sorted(((min(abs(ang[a["id"]] - 45 * j), 360 - abs(ang[a["id"]] - 45 * j)), a["id"], j) for a in xs for j in range(8)))
            got = {}
            for _, aid, j in pairs:
                if aid not in got and j in free:
                    got[aid] = j; free.remove(j)
            for a in xs:
                d = COMPASS[got[a["id"]]]
                a["name"] = a["name"][:-1] + f", {d})" if a["name"].endswith(")") else f"{a['name']} ({d})"
    seen = collections.defaultdict(list)
    for a in A:
        seen[(a["metro"], a["name"])].append(a)
    for xs in seen.values():
        if len(xs) > 1:
            for i, a in enumerate(sorted(xs, key=lambda a: a["id"]), 1):
                a["name"] += f" {i}"
    hp = os.path.join(HERE, "community_names.csv")   # hand names, by a tract inside the area (IDs change between releases)
    hand = {r["anchor_tract"]: r["name"] for r in csv.DictReader(open(hp)) if r.get("name", "").strip()} if os.path.exists(hp) else {}
    for a in A:
        for t in a["g"]:
            if t in hand:
                a["name"], a["rule"] = hand[t], "hand"

    rows, cw, feats = [], [], []
    for a in A:
        g, poly = a["g"], a["poly"]; pl = collections.Counter()
        for t in g:
            pl.update(tplace[t])
        tot = sum(pl.values()) or 1
        top = [(gaz.get(k, k), v / tot) for k, v in pl.most_common(4) if k][:3]
        pp = ""
        if poly is not None:
            pr = cr_project(poly)
            pp = round(4 * math.pi * pr.area / pr.length ** 2, 3) if pr.length else ""
        rows.append({"community_id": a["id"], "name": a["name"], "name_rule": a["rule"], "parent_id": a["parent"],
                     "parent_name": sub_names.get(a["parent"], ""), "metro": a["metro"], "kind": a["kind"],
                     "official_set": a["units"][0][0] if a["units"] else "", "official_units": "; ".join(m[1] for m in a["units"]),
                     "pop2020": P(g), "tracts": len(g), "parts": len(getattr(poly, "geoms", [poly])) if poly else 0,
                     "polsby_popper": pp, "het": round(cr.het([Z[t] for t in g], [pop[t] for t in g]), 3), "water_links": len(a["links"]),
                     "lat": round(a["c"][0], 5), "lon": round(a["c"][1], 5), "places": "; ".join(f"{x} {b:.0%}" for x, b in top)})
        for t in g:
            cw.append({"tract_geoid": t, "community_id": a["id"], "parent_id": a["parent"], "unit_id": tracts[t]["unit_id"], "metro": metro[t],
                       "pop2020": pop[t], "place": gaz.get(plc[t], "") if plc[t] else "",
                       "official_area": f"{off[t][0]}: {off[t][1]}" if t in off else ""})
        if poly is not None:
            feats.append({"type": "Feature", "properties": {"community_id": a["id"], "name": a["name"], "pop2020": P(g)},
                          "geometry": json.loads(json.dumps(poly.simplify(0.0002, preserve_topology=True).__geo_interface__),
                                                 parse_float=lambda x: round(float(x), 5))})
    with open(os.path.join(OUT, "crosswalk_tract_community.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(cw[0])); w.writeheader(); w.writerows(sorted(cw, key=lambda r: r["tract_geoid"]))
    with open(os.path.join(OUT, "community_areas_summary.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(os.path.join(OUT, "community_areas.geojson"), "w") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh, separators=(",", ":"))
    # coherence: share of tract variation (12 features) between areas, inside parents
    import numpy as np
    ssw = sst = 0.0
    for p, xs in by_p.items():
        ts = [t for x in xs for t in x["g"]]; w = np.array([pop[t] + 1.0 for t in ts]); X = np.array([Z[t] for t in ts])
        mu = (w[:, None] * X).sum(0) / w.sum(); sst += float((w[:, None] * (X - mu) ** 2).sum())
        for x in xs:
            ww = np.array([pop[t] + 1.0 for t in x["g"]]); XX = np.array([Z[t] for t in x["g"]])
            m = (ww[:, None] * XX).sum(0) / ww.sum(); ssw += float((ww[:, None] * (XX - m) ** 2).sum())
    ps = sorted(r["pop2020"] for r in rows); gen = [r["pop2020"] for r in rows if r["kind"] == "generated"]
    pps = sorted(r["polsby_popper"] for r in rows if r["polsby_popper"] != "")
    print(f"community areas {len(rows):,} {dict(collections.Counter(r['kind'] for r in rows))}; residents median {ps[len(ps) // 2]:,} "
          f"(p10 {ps[len(ps) // 10]:,}, p90 {ps[9 * len(ps) // 10]:,}, min {ps[0]:,}, max {ps[-1]:,}); generated under {MIN_POP:,}: "
          f"{sum(1 for x in gen if x < MIN_POP)}, over {MAX_POP:,}: {sum(1 for x in gen if x > MAX_POP)}; coherence R2 {1 - ssw / sst:.3f}; "
          f"compactness median {pps[len(pps) // 2]:.3f}, under 0.2 {sum(1 for x in pps if x < 0.2) / len(pps):.1%}; "
          f"names {dict(collections.Counter(r['name_rule'] for r in rows))}; tracts {len(cw):,} of {len(tracts):,}")


def cr_project(geom):
    """A geometry in a local equirectangular projection (km), for compactness."""
    import shapely
    import numpy as np
    k = math.cos(math.radians(geom.centroid.y))
    return shapely.transform(geom, lambda a: np.c_[a[:, 0] * 111.32 * k, a[:, 1] * 110.57])


if __name__ == "__main__":
    bx.fix_hash_seed()
    areas, L = main()
    name_and_write(areas, L)
