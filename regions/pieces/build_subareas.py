"""Piece subareas: a tier nested inside county pieces, built from 2020 PUMAs (docs/specs/county-pieces.md, Subareas).

Each piece is cut along 2020 Public Use Microdata Area lines: a subarea is the part of one PUMA inside one piece
(each connected part separately). Parts holding fewer than MIN_PART 2020 residents join the neighbouring subarea in the
same piece with the longest shared boundary (islands: the nearest part of the same piece). A subarea is an exact PUMA when it holds the whole PUMA (>= 99% of its 2020
residents), so ACS 1-year PUMA estimates and PUMS apply to it directly; otherwise it is a PUMA part.

County subareas (2026-11-29): whole counties (not split into pieces) with COUNTY_MIN+ residents (Vintage 2025) in a
metropolitan CBSA of METRO_MIN+ residents (OMB 2023 delineation, the Metro Viewer's metro areas) and two or more PUMA
parts of MIN_PART+ 2020 residents get subareas by the same rule; their parent is the county itself (subarea IDs <county_fips>-<PUMA5CE>).

Reads crosswalk_tract_piece.csv and pieces_summary.csv. Writes next to this script:
  crosswalk_tract_subarea.csv  tract_geoid, piece_id, subarea_id, puma_geoid, assign (puma | absorbed | internal_point | apart);
                               piece_id is the parent unit: a piece, or a whole county (its FIPS)
  Subarea IDs are stable: <piece_id>-<PUMA5CE> of the subarea's PUMA (plus a letter where one PUMA leaves several parts).
  subareas_summary.csv         subarea_id, piece_id, county_fips, name, puma_geoid, kind (puma | puma_part), puma_share,
                               pop2020, pop2025_est, jobs_lodes, absorbed_tracts
  subareas.geojson             same fields plus neighbors, work_inside and lodes_year
usage: python3 build_subareas.py --cache DIR
"""
import argparse, collections, csv, gzip, json, os, re

from shapely.geometry import mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crosswalk as bx  # noqa: E402
import build_geojson as bgj  # noqa: E402
import build_groups as bg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_PART = 30_000  # 2020 residents; smaller PUMA parts join a neighbouring subarea in the same piece
COUNTY_MIN, METRO_MIN = 0, 500_000   # whole counties with subareas: 400k+ in 1M+ metros (2026-11-29), every county with 2+ PUMAs in 500k+ metros (2026-11-30)
EST = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv"
DELIN = "https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx"


def whole_county_parents(piece_counties, puma):
    """{county FIPS: (name, pop2025)} of whole counties that get subareas (see the module note)."""
    import openpyxl
    est, name = {}, {}
    with open(bx.fetch(EST), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            if r["SUMLEV"] == "050":
                c = r["STATE"] + r["COUNTY"]; est[c] = int(r["POPESTIMATE2025"]); name[c] = f'{r["CTYNAME"]}, {r["STNAME"]}'
    rows = list(openpyxl.load_workbook(bx.fetch(DELIN), read_only=True).active.iter_rows(values_only=True))
    hi = [i for i, r in enumerate(rows) if r and r[0] == "CBSA Code"][0]; h = rows[hi]
    cbsa_of = {}
    for r in rows[hi + 1:]:
        d = dict(zip(h, r))
        if r and r[0] and str(r[0]).isdigit() and d["Metropolitan/Micropolitan Statistical Area"] == "Metropolitan Statistical Area":
            cbsa_of[d["FIPS State Code"] + d["FIPS County Code"]] = d["CBSA Code"]
    cpop = collections.Counter()
    for c, k in cbsa_of.items():
        cpop[k] += est.get(c, 0)
    out = {}
    for c, k in cbsa_of.items():
        if c in piece_counties or c[:2] == "72" or est.get(c, 0) < COUNTY_MIN or cpop[k] < METRO_MIN:
            continue
        inside = collections.Counter()
        for t in bx.tracts(c):
            inside[puma.get(t["properties"]["GEOID"])] += t["properties"]["POP100"]
        if sum(1 for v in inside.values() if v >= MIN_PART) >= 2:   # two PUMA parts that stand as subareas (2026-11-30)
            out[c] = (name[c], est[c])
    return out


def puma_names():
    feats = bx.arcgis(bx.TG + "86", "1=1", "GEOID,BASENAME,POP100", geometry=False)
    return {f["properties"]["GEOID"]: (f["properties"]["BASENAME"], f["properties"]["POP100"]) for f in feats}


def short(name):
    """'Clark County (Central)--Spring Valley (West)' -> 'Spring Valley (West)'; keeps names without a county prefix."""
    m = re.match(r"NYC-[\w ]+? Community Districts? ([\d &]+)--(.+)", name)
    if m:  # 'NYC-Manhattan Community District 9--Morningside Heights & Hamilton Heights' -> '... (CD 9)'
        return f"{m.group(2)} (CD {m.group(1).strip()})"
    seg = name.split("--")   # leading regional-body and county segments dropped (since release 1.5.0: also regional bodies)
    while len(seg) > 1 and re.search(r"Regional Commis+ion|Development District|Council|\bCOG\b|Planning Commission|\bRegion\b|Count(y|ies)|Borough|Parish", seg[0]):
        seg.pop(0)
    return "--".join(seg)


def short_whole(name):
    """Names of whole-county subareas: leading regional-body, county and city segments dropped ('Atlanta Regional
    Commission (Northwest)--Cobb County (Southeast)--Smyrna City' -> 'Smyrna City'; 'Boston City--Allston, Brighton &
    Fenway' -> 'Allston, Brighton & Fenway'). Piece subareas keep short() (their names were reviewed in release 1.0)."""
    seg = name.split("--")
    while len(seg) > 1 and re.search(r"Regional Commis+ion|Development District|Council|\bCOG\b|Planning Commission|\bRegion\b|Count(y|ies)|Borough|Parish|\bCity\b|\bCo\b", seg[0]):
        seg.pop(0)
    return "--".join(seg)


GAZ_PLACE = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip"
DIR = r"(?:Far |Inner |Outer )?(?:(?:North|South)(?:east|west)?|East|West|Central|Downtown)(?: Central)?"
_PROT = None


def protected():
    """({state FIPS: place names that themselves end in 'City' or 'Town'}, {state FIPS: every place name}) from the 2020
    Gazetteer places file (base names, without 'city', 'town', 'CDP' and the like)."""
    global _PROT
    if _PROT is None:
        import io, zipfile
        prot, base = collections.defaultdict(set), collections.defaultdict(set)
        z = zipfile.ZipFile(bx.fetch(GAZ_PLACE))
        with z.open(z.namelist()[0]) as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [c.strip() for c in next(r)]
            gi, ni = h.index("GEOID"), h.index("NAME")
            for row in r:
                b = re.sub(r" \(balance\)$", "", row[ni].strip())
                b = re.sub(r" (city|town|village|borough|CDP|municipality|city and borough|urban county|consolidated government.*|metropolitan government.*|unified government.*|metro township|zona urbana|comunidad)$", "", b)
                base[row[gi][:2]].add(b.lower()); base[row[gi][:2]].add(b.lower().replace("'", ""))
                if re.search(r" (City|Town)$", b):
                    prot[row[gi][:2]].add(b.lower())
        _PROT = (prot, base)
    return _PROT


_PTS = None


def place_points():
    """{state FIPS: {place base name, lower case: [(lon, lat, radius in degrees)]}} from the 2020 Gazetteer places file;
    the radius is that of a circle of the place's land area."""
    global _PTS
    if _PTS is None:
        import io, math, zipfile
        _PTS = collections.defaultdict(lambda: collections.defaultdict(list))
        z = zipfile.ZipFile(bx.fetch(GAZ_PLACE))
        with z.open(z.namelist()[0]) as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [c.strip() for c in next(r)]
            gi, ni, ai, yi, xi = h.index("GEOID"), h.index("NAME"), h.index("ALAND_SQMI"), h.index("INTPTLAT"), h.index("INTPTLONG")
            for row in r:
                b = re.sub(r" \(balance\)$", "", row[ni].strip())
                b = re.sub(r" (city|town|village|borough|CDP|municipality|city and borough|urban county|consolidated government.*|metropolitan government.*|unified government.*|metro township|zona urbana|comunidad)$", "", b)
                rad = math.sqrt(float(row[ai] or 0) * 2.59 / math.pi) / 111
                _PTS[row[gi][:2]][b.lower()].append((float(row[xi]), float(row[yi]), rad))
    return _PTS


def tidy(name, state):
    """Subarea display names (2026-11-30, release 1.5.0): 'Austin City (Southeast)' -> 'Southeast Austin'; 'Bellflower &
    Paramount Cities' -> 'Bellflower & Paramount'; 'Houston City (North)--South of Aldine' -> 'North Houston, South of
    Aldine'; 'LA' -> 'Los Angeles'. 'City' or 'Town' is dropped only where what is left is a place in the state, and the
    whole is not itself a place (Jersey City, Suisun City and Chicago's New City keep it)."""
    prot, base = (x.get(state, set()) for x in protected())
    def drop(m):
        words = m.group(1).split(" ")
        rest = m.string[:m.start()] + m.string[m.end():]
        if re.search(r"(^|, |& )" + re.escape(m.group(1)) + r"( Townships?)?(,| &|$)", rest):
            return m.group(0)       # 'Lancaster City, East Lampeter, Lancaster & West Lampeter Townships': the city keeps it
        for k in range(1, len(words) + 1):
            if (" ".join(words[-k:]) + " " + m.group(2)).lower() in prot:
                return m.group(0)
        for k in range(1, len(words) + 1):
            if " ".join(words[-k:]).lower() in base or " ".join(words[-k:]).lower().replace("'", "") in base:
                return m.group(1)
        return m.group(0)
    def front(m):
        pre = m.string[:m.start()].rstrip()
        if pre and not pre.endswith((",", "&")):
            return m.group(0)       # 'District of Columbia (East)': the name does not start the phrase
        if re.match(r"(North|South|East|West|Central|The|Greater)\b", m.group(1)):
            return m.group(0)       # 'East Baton Rouge Parish (North)', 'The Woodlands (North)', 'Greater Hialeah (North)' stay
        res = f"{m.group(2)} {m.group(1)}"
        if res.lower() in base or res in m.string[m.end():]:
            return m.group(0)       # 'Chicago (West)' would read 'West Chicago', another city (or repeat a name later in the phrase)
        return res
    out = []
    for seg in name.split("--"):
        seg = re.sub(r"\bLA\b", "Los Angeles", seg)
        seg = re.sub(r"^City of ([A-Z][\w.]*(?: [A-Z][\w.]*)??) (" + DIR + r")$", r"\2 \1", seg)   # 'City of Milwaukee North Central'
        seg = re.sub(r"^City of ", "", seg)
        seg = re.sub(r" \((" + DIR + r")\) (City|Town|Cities|Towns)\b", r" \2 (\1)", seg)   # 'Pompano Beach (South) City'
        seg = re.sub(r"\b(NW|NE|SW|SE)\b", lambda m: {"NW": "Northwest", "NE": "Northeast", "SW": "Southwest", "SE": "Southeast"}[m.group(1)], seg)
        seg = re.sub(r"\((N|S|E|W)\)", lambda m: "(" + {"N": "North", "S": "South", "E": "East", "W": "West"}[m.group(1)] + ")", seg)
        seg = re.sub(r"\b(N|S|E|W) (?=[A-Z])", lambda m: {"N": "North ", "S": "South ", "E": "East ", "W": "West "}[m.group(1)], seg)
        seg = re.sub(r"\bTwp\b", "Township", seg)
        seg = re.sub(r"\s*&\s*", " & ", seg).replace(", &", " &")
        seg = re.sub(r"^([A-Z][\w.]*(?: [A-Z][\w.]*)?) (" + DIR + r")$", lambda m: f"{m.group(2)} {m.group(1)}" if m.group(1).lower() in base else m.group(0), seg)   # 'Albuquerque Northwest'
        for a, b in (("Louisville/Jefferson Co", "Louisville"), ("Kearney", "Kearny") if state == "34" else ("", ""), ("Dominquez", "Dominguez"), ("Ingelwood", "Inglewood")):
            if a:
                seg = seg.replace(a, b)
        for a, b in (("Lexington-Fayette County", "Lexington"), ("San Buenaventura (Ventura) City", "Ventura"), ("Lake Worth City", "Lake Worth Beach"),
                     ("Thompson Station town", "Thompson's Station"), ("Wappinger town", "Wappinger")):
            seg = seg.replace(a, b)   # places renamed, or named differently by the Census Bureau
        seg = re.sub(r"(\S+) ([Cc]ities|[Tt]owns|Boroughs)(?=$| \(| &|,)", lambda m: m.group(0) if m.group(1) in ("North", "South", "East", "West", "and") else m.group(1), seg)
        seg = re.sub(r"((?:[A-Z][\w'.]*(?:-[A-Z][\w'.]*)? ){0,2}[A-Z][\w'.]*(?:-[A-Z][\w'.]*)?) ([Cc]ity|[Tt]own|Borough|Municipality)\b", drop, seg)
        seg = re.sub(r"((?:[A-Z][\w'.-]* ){0,3}[A-Z][\w'.-]*) \((" + DIR + r"(?: & " + DIR + r")?)\)", front, seg)
        if state == "09":   # Connecticut planning-region PUMA names: 'Western Central' -> 'Western Connecticut (Central)'
            seg = re.sub(r"^(Western|South Central|Capitol) (North|South|East|West|Central)$",
                         lambda m: f"{m.group(1)} {'Region' if m.group(1) == 'Capitol' else 'Connecticut'} ({m.group(2)})", seg)
        out.append(re.sub(r"\s+", " ", seg).strip())
    return ": ".join(x for x in out if x)


def main():
    bx.fix_hash_seed()
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    xw = list(csv.DictReader(open(os.path.join(HERE, "crosswalk_tract_piece.csv"))))
    summ = {r["piece_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "pieces_summary.csv")))}
    piece_of = {r["tract_geoid"]: r["piece_id"] for r in xw}
    counties = sorted({r["county_fips"] for r in xw})
    puma = bg.puma_of(); names = puma_names()
    whole = whole_county_parents(set(counties), puma)
    for c, (nm, p25) in sorted(whole.items()):   # a whole county is its own parent
        ts = [t["properties"] for t in bx.tracts(c)]
        for t in ts:
            piece_of[t["GEOID"]] = c
        summ[c] = {"piece_id": c, "county": nm.split(",")[0], "piece_name": nm.split(",")[0], "pop2025_est": p25, "pop2020": sum(t["POP100"] for t in ts)}
    print(f"whole counties with subareas: {len(whole)} ({sum(p for _, p in whole.values()) / 1e6:.1f}M residents)", flush=True)
    counties = sorted(set(counties) | set(whole))
    pop, ipt = {}, {}
    for c in counties:
        for t in bx.tracts(c):
            q = t["properties"]; pop[q["GEOID"]] = q["POP100"]; ipt[q["GEOID"]] = (float(q["INTPTLON"]), float(q["INTPTLAT"]))
    puma_pop = collections.Counter()
    for g, p in puma.items():
        if g in pop:
            puma_pop[p] += pop[g]
    land = bx.land_tracts(set(counties))
    APART = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(HERE, "subarea_apart.csv")))}
    sub_of, how, parent_of = {}, {}, {}
    for c in counties:
        gs = [g for g in piece_of if bx.cty(g) == c]
        lg = [g for g in gs if g in land]
        buf = {g: land[g].buffer(0.0005) for g in lg}
        tree = STRtree([buf[g] for g in lg]); adj = collections.defaultdict(dict)
        for i, g in enumerate(lg):
            for j in tree.query(buf[g], predicate="intersects"):
                h = lg[j]
                if h != g and piece_of[h] == piece_of[g]:
                    adj[g][h] = buf[g].intersection(buf[h]).area / 0.001
        # connected parts of (piece, PUMA) on land
        part = {}; parts = []
        for g in lg:
            if g in part:
                continue
            key = (piece_of[g], puma[g]); comp = {g}; stk = [g]; part[g] = len(parts)
            while stk:
                x = stk.pop()
                for y in adj[x]:
                    if y not in part and (piece_of[y], puma[y]) == key:
                        part[y] = len(parts); comp.add(y); stk.append(y)
            parts.append({"piece": key[0], "puma": key[1], "tracts": comp, "pop": sum(pop[t] for t in comp)})
        # absorb small parts into the neighbouring part (same piece) with the longest shared boundary, smallest first
        alive = set(range(len(parts))); absorbed = collections.defaultdict(set)
        while True:
            small = sorted((i for i in alive if parts[i]["pop"] < MIN_PART), key=lambda i: parts[i]["pop"])
            moved = False
            for i in small:
                border = collections.Counter()
                for t in parts[i]["tracts"]:
                    for h, w in adj[t].items():
                        j = part[h]
                        if j != i and j in alive:
                            border[j] += w
                # its own PUMA's part in the same piece, if one lies within ~15 km, before any other neighbour: Pine Island,
                # Sanibel and Captiva touch Cape Coral by bridge but belong with the rest of the Barrier Islands (2026-11-30)
                own = [j for j in alive if j != i and parts[j]["piece"] == parts[i]["piece"] and parts[j]["puma"] == parts[i]["puma"]]
                if own:
                    gi = unary_union([land[t] for t in parts[i]["tracts"]])
                    dj = {j: min(gi.distance(land[t]) for t in parts[j]["tracts"]) for j in own}
                    own = [j for j in own if dj[j] < 0.15]
                if own:
                    j = min(own, key=lambda j: dj[j])
                elif border:
                    j = border.most_common(1)[0][0]
                else:  # island: nearest part of the same piece across the water
                    others = [j for j in alive if j != i and parts[j]["piece"] == parts[i]["piece"]]
                    if not others:
                        continue
                    others = [j for j in others if parts[j]["puma"] == parts[i]["puma"]] or others   # its own PUMA first (2026-11-30)
                    gi = unary_union([land[t] for t in parts[i]["tracts"]])
                    j = min(others, key=lambda j: min(gi.distance(land[t]) for t in parts[j]["tracts"]))
                for t in parts[i]["tracts"]:
                    part[t] = j
                absorbed[j] |= parts[i]["tracts"] | absorbed.pop(i, set())
                parts[j]["tracts"] |= parts[i]["tracts"]; parts[j]["pop"] += parts[i]["pop"]
                alive.discard(i); moved = True
                break
            if not moved:
                break
        for i in alive:
            for t in parts[i]["tracts"]:
                sub_of[t] = i; how[t] = "absorbed" if t in absorbed[i] else "puma"
        for g in gs:  # water-only tracts: subarea of the nearest land tract (internal points) in the same piece
            if g not in sub_of:
                same = [h for h in lg if piece_of[h] == piece_of[g]]
                near = min(same, key=lambda h: (ipt[h][0] - ipt[g][0]) ** 2 + (ipt[h][1] - ipt[g][1]) ** 2)
                sub_of[g] = sub_of[near]; how[g] = "internal_point"
        # stable IDs: <piece_id>-<PUMA5CE> of the part's PUMA; a letter is added when one PUMA leaves several parts in a piece
        by_key = collections.defaultdict(list)
        for i in alive:
            by_key[(parts[i]["piece"], parts[i]["puma"][2:])].append(i)
        sid = {}
        for (pc, pu), ids in by_key.items():
            ids = sorted(ids, key=lambda i: -parts[i]["pop"])
            for n, i in enumerate(ids):
                sid[i] = f"{pc}-{pu}" + ("" if len(ids) == 1 else "abcdefghij"[n]); parent_of[sid[i]] = pc
        for g in gs:
            sub_of[g] = sid[sub_of[g]] if isinstance(sub_of[g], int) else sub_of[g]
        for g in gs:   # small parts cut off by water that districts cannot share with their subarea: kept apart (subarea_apart.csv)
            if g in APART:
                sub_of[g] = sub_of[g] + APART[g]["suffix"]; how[g] = "apart"; parent_of[sub_of[g]] = piece_of[g]
        print(c, len(alive), "subareas", flush=True)
    # summary figures
    members = collections.defaultdict(list)
    for g, s in sub_of.items():
        members[s].append(g)
    jobs = collections.Counter(); res = collections.Counter(); inside = collections.Counter(); year = {}
    for st in sorted({c[:2] for c in counties}):
        abbr = bgj.ST[st]
        p, yr = bgj.lodes(a.cache, abbr, "wac")
        with gzip.open(p, "rt") as fh:
            r = csv.reader(fh); next(r)
            for row in r:
                s = sub_of.get(row[0][:11])
                if s:
                    jobs[s] += int(row[1])
        p, yr = bgj.lodes(a.cache, abbr, "od")
        with gzip.open(p, "rt") as fh:
            r = csv.reader(fh); next(r)
            for w, h, n, *_ in r:
                hs = sub_of.get(h[:11])
                if hs:
                    res[hs] += int(n)
                    if sub_of.get(w[:11]) == hs:
                        inside[hs] += int(n)
        for c in counties:
            if c[:2] == st:
                year[c] = yr
    rows = []
    for s, gs in sorted(members.items()):
        pc = parent_of[s]; c = pc[:5]
        pp = collections.Counter()
        for g in gs:
            pp[puma[g]] += pop[g]
        main_puma = pp.most_common(1)[0][0]
        full = names.get(main_puma, (None, 0))[1] or puma_pop[main_puma]   # the whole PUMA's 2020 residents (TIGER), not only
        share = pp[main_puma] / full if full else 0                           # the part in counties this build cuts (2026-11-30)
        p20 = sum(pop[g] for g in gs); scale = int(summ[pc]["pop2025_est"]) / max(1, int(summ[pc]["pop2020"]))
        exact = share >= 0.99 and pp[main_puma] >= 0.99 * p20
        nm = tidy((short_whole if len(pc) == 5 else short)(names.get(main_puma, (main_puma, 0))[0]), c[:2])   # kind marks PUMA parts
        rows.append({"subarea_id": s, "piece_id": pc, "county_fips": c, "name": nm, "puma_geoid": main_puma,
                     "kind": "puma" if exact else "puma_part", "puma_share": round(share, 4), "pop2020": p20,
                     "pop2025_est": round(p20 * scale), "jobs_lodes": jobs[s],
                     "absorbed_tracts": sum(1 for g in gs if how[g] == "absorbed")})
    # names, final pass (release 1.5.2, 2026-11-30)
    def centre(gs):
        w = sum(pop[g] for g in gs) or 1
        return (sum(ipt[g][0] * pop[g] for g in gs) / w, sum(ipt[g][1] * pop[g] for g in gs) / w)
    def compass(dx, dy, eight=True):
        dx *= 0.8   # longitude degrees are shorter
        import math
        a = (math.degrees(math.atan2(dy, dx)) + 360) % 360
        names8 = ["east", "northeast", "north", "northwest", "west", "southwest", "south", "southeast"]
        return names8[int(((a + 22.5) % 360) // 45)] if eight else ("north" if dy > 0 else "south") if abs(dy) >= abs(dx) else ("east" if dx > 0 else "west")
    # 1. a whole-county subarea whose PUMA lies mostly outside the county, and whose name names none of the county:
    #    named for where it lies in the county ('Wilson', eastern Johnston County, becomes 'East Johnston County')
    cgs = collections.defaultdict(list)
    for sid, gs in members.items():
        cgs[parent_of[sid]].extend(gs)
    for r in rows:
        pc = r["piece_id"]
        if len(pc) != 5 or r["puma_share"] >= 0.9:
            continue
        cname = summ[pc]["county"].split(",")[0]; base_name = re.sub(r" (County|Parish|Borough|city|Planning Region)$", "", cname)
        if base_name.lower() in r["name"].lower():
            continue
        # the places the name lists ('Wilson', 'Adamsville, Warrior & Graysville'): kept if any lies in or next to the
        # subarea (within its land radius plus 3 km of a tract's centre), or if the name lists no place at all
        pts = place_points()[r["county_fips"][:2]]
        cand = [re.sub(r"^(North|South|East|West|Northeast|Northwest|Southeast|Southwest|Central|Downtown)\s+", "", x).strip()
                for x in re.split(r",|&|:|/|\(|\)| and ", re.sub(r" (Townships?|Cities|Towns|Villages|Boroughs|City|Town)\b", "", r["name"]))]
        found = [pts[x.lower()] for x in cand if x and x.lower() in pts]
        tc = [ipt[g] for g in members[r["subarea_id"]]]
        if not found or any(min((x - tx) ** 2 + (y - ty) ** 2 for tx, ty in tc) ** 0.5 <= rad + 0.027
                            for f in found for x, y, rad in f):
            continue
        (sx, sy), (cx, cy) = centre(members[r["subarea_id"]]), centre(cgs[pc])
        spread = max(0.02, (sum((ipt[g][0] - cx) ** 2 + (ipt[g][1] - cy) ** 2 for g in cgs[pc]) / len(cgs[pc])) ** 0.5)
        d = compass(sx - cx, sy - cy)
        r["name"] = f"{'Central' if ((sx - cx) ** 2 + (sy - cy) ** 2) ** 0.5 < 0.35 * spread else d.capitalize()} {cname}"
        r["named_for"] = "county position"
    # 2. hand names (subarea_names.csv: id,name,note) for what the rules cannot see: places that fell to a neighbouring
    #    subarea, Census misnomers, run-on PUMA names
    hand = {}
    hp = os.path.join(HERE, "subarea_names.csv")
    if os.path.exists(hp):
        hand = {x["subarea_id"]: x["name"] for x in csv.DictReader(open(hp))}
    for r in rows:
        if r["subarea_id"] in hand:
            r["name"] = hand[r["subarea_id"]]
    # 3. repeated names in one metro area (or one parent): parts of a PUMA split across pieces or counties. In different
    #    counties each takes its county; within a county each takes the compass point of its residents' centre from the
    #    parts' common centre ('West Phoenix (north)'), numbered where the points repeat
    suffix = lambda nm, x: f"{nm[:-1]}, {x})" if nm.endswith(")") else f"{nm} ({x})"
    cbsa = {}
    mx_ = os.path.join(HERE, "..", "metros", "crosswalk_unit_metro.csv")
    if os.path.exists(mx_):
        cbsa = {x["unit_id"]: x["cbsa"] for x in csv.DictReader(open(mx_))}
    same = collections.defaultdict(list)
    for r in rows:
        same[(cbsa.get(r["piece_id"], r["piece_id"]), r["name"])].append(r)
    for (_, nm), rs in same.items():
        if len(rs) < 2:
            continue
        cty = {r["county_fips"] for r in rs}
        if len(cty) > 1:
            for r in rs:
                r["name"] = suffix(nm, re.sub(r" (County|Parish|city)$", "", summ[r["piece_id"]]["county"].split(",")[0]))
            sub = collections.defaultdict(list)
            for r in rs:
                sub[r["name"]].append(r)
            groups = [g for g in sub.values() if len(g) > 1]
        else:
            groups = [rs]
        for g in groups:
            cs = {r["subarea_id"]: centre(members[r["subarea_id"]]) for r in g}
            mx, my = sum(c[0] for c in cs.values()) / len(cs), sum(c[1] for c in cs.values()) / len(cs)
            lab = {sid: compass(x - mx, y - my, eight=False) for sid, (x, y) in cs.items()}
            if len(set(lab.values())) < len(lab):
                lab = {sid: str(i + 1) for i, sid in enumerate(sorted(cs, key=lambda k: -cs[k][1]))}
            for r in g:
                r["name"] = suffix(r["name"], lab[r["subarea_id"]])
    for r in rows:
        r.pop("named_for", None)
    with open(os.path.join(HERE, "crosswalk_tract_subarea.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["tract_geoid", "piece_id", "subarea_id", "puma_geoid", "assign"])
        for g in sorted(sub_of):
            w.writerow([g, piece_of[g], sub_of[g], puma.get(g, ""), how[g]])
    cols = list(rows[0])
    with open(os.path.join(HERE, "subareas_summary.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(rows)
    # geometry, dissolved as in build_geojson.py
    feats = []; cut = []
    geom = {}
    for c in counties:
        geo = {g: x for g, x in land.items() if bx.cty(g) == c}
        by = collections.defaultdict(list)
        for g, s in sub_of.items():
            if bx.cty(g) == c and g in geo:
                by[s].append(bgj.uninhabited_islands_removed(g, geo, cut))
        for s, xs in by.items():
            geom[s] = bgj.drop_specks(make_valid(unary_union([x.buffer(0.0005) for x in xs if x is not None]).buffer(-0.0005)))
    tree_ids = sorted(geom); tree = STRtree([geom[s] for s in tree_ids])
    for r in rows:
        s = r["subarea_id"]
        if s not in geom:
            continue
        nb = sorted(tree_ids[j] for j in tree.query(geom[s].buffer(0.001), predicate="intersects") if tree_ids[j] != s)
        feats.append({"type": "Feature", "properties": {**r, "county": summ[r["piece_id"]]["county"],
                      "piece_name": summ[r["piece_id"]]["piece_name"], "neighbors": nb,
                      "work_inside": round(inside[s] / res[s], 4) if res[s] else None, "lodes_year": int(year[r["county_fips"]])},
                      "geometry": bgj.rnd(mapping(make_valid(geom[s].simplify(bgj.SIMPLIFY, preserve_topology=True))))})
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(HERE, "subareas.geojson"), "w"), separators=(",", ":"))
    k = collections.Counter(r["kind"] for r in rows)
    print("subareas", len(rows), dict(k), "pop2020 range", min(r["pop2020"] for r in rows), max(r["pop2020"] for r in rows),
          "size MB", round(os.path.getsize(os.path.join(HERE, "subareas.geojson")) / 1e6, 1))


if __name__ == "__main__":
    main()
