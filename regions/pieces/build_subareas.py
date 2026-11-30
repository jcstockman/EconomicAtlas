"""Piece subareas: a tier nested inside county pieces, built from 2020 PUMAs (docs/specs/county-pieces.md, Subareas).

Each piece is cut along 2020 Public Use Microdata Area lines: a subarea is the part of one PUMA inside one piece
(each connected part separately). Parts holding fewer than MIN_PART 2020 residents join the neighbouring subarea in the
same piece with the longest shared boundary (islands: the nearest part of the same piece). A subarea is an exact PUMA when it holds the whole PUMA (>= 99% of its 2020
residents), so ACS 1-year PUMA estimates and PUMS apply to it directly; otherwise it is a PUMA part.

County subareas (2026-11-29): whole counties (not split into pieces) with COUNTY_MIN+ residents (Vintage 2025) in a
metropolitan CBSA of METRO_MIN+ residents (OMB 2023 delineation, the Metro Viewer's metro areas) and two or more PUMA
parts of MIN_PART+ 2020 residents get subareas by the same rule; their parent is the county itself (subarea IDs <county_fips>-<PUMA5CE>).

Reads crosswalk_tract_piece.csv and pieces_summary.csv. Writes next to this script:
  crosswalk_tract_subarea.csv  tract_geoid, piece_id, subarea_id, puma_geoid, assign (puma | absorbed | internal_point);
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
    m = re.match(r"NYC-\w+ Community Districts? ([\d &]+)--(.+)", name)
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


def tidy(name, state):
    """Subarea display names (2026-11-30, release 1.5.0): 'Austin City (Southeast)' -> 'Southeast Austin'; 'Bellflower &
    Paramount Cities' -> 'Bellflower & Paramount'; 'Houston City (North)--South of Aldine' -> 'North Houston, South of
    Aldine'; 'LA' -> 'Los Angeles'. 'City' or 'Town' is dropped only where what is left is a place in the state, and the
    whole is not itself a place (Jersey City, Suisun City and Chicago's New City keep it)."""
    prot, base = (x.get(state, set()) for x in protected())
    def drop(m):
        words = m.group(1).split(" ")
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
        if re.match(r"(North|South|East|West|Central)\b", m.group(1)):
            return m.group(0)       # 'East Baton Rouge Parish (North)' stays as it is
        return f"{m.group(2)} {m.group(1)}"
    out = []
    for seg in name.split("--"):
        seg = re.sub(r"\bLA\b", "Los Angeles", seg)
        seg = re.sub(r"^City of ([A-Z][\w.]*(?: [A-Z][\w.]*)?) (" + DIR + r")$", r"\2 \1", seg)   # 'City of Milwaukee Central'
        seg = re.sub(r"^City of ", "", seg)
        seg = re.sub(r" \((" + DIR + r")\) (City|Town|Cities|Towns)\b", r" \2 (\1)", seg)   # 'Pompano Beach (South) City'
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
    return ", ".join(x for x in out if x)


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
                if border:
                    j = border.most_common(1)[0][0]
                else:  # island: nearest part of the same piece across the water
                    others = [j for j in alive if j != i and parts[j]["piece"] == parts[i]["piece"]]
                    if not others:
                        continue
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
        share = pp[main_puma] / puma_pop[main_puma] if puma_pop[main_puma] else 0
        p20 = sum(pop[g] for g in gs); scale = int(summ[pc]["pop2025_est"]) / max(1, int(summ[pc]["pop2020"]))
        exact = share >= 0.99 and pp[main_puma] >= 0.99 * p20
        nm = tidy((short_whole if len(pc) == 5 else short)(names.get(main_puma, (main_puma, 0))[0]), c[:2])   # kind marks PUMA parts
        rows.append({"subarea_id": s, "piece_id": pc, "county_fips": c, "name": nm, "puma_geoid": main_puma,
                     "kind": "puma" if exact else "puma_part", "puma_share": round(share, 4), "pop2020": p20,
                     "pop2025_est": round(p20 * scale), "jobs_lodes": jobs[s],
                     "absorbed_tracts": sum(1 for g in gs if how[g] == "absorbed")})
    # two parts of one PUMA in the same parent share a name: each takes the compass direction of its residents' centre from
    # the parts' common centre ('Bayonne, Kearney & Harrison (north)'); numbered where the directions repeat
    def centre(sid):
        gs = members[sid]; w = sum(pop[g] for g in gs) or 1
        return (sum(ipt[g][0] * pop[g] for g in gs) / w, sum(ipt[g][1] * pop[g] for g in gs) / w)
    same = collections.defaultdict(list)
    for r in rows:
        same[(r["piece_id"], r["name"])].append(r)
    for (pc, nm), rs in same.items():
        if len(rs) < 2:
            continue
        cs = {r["subarea_id"]: centre(r["subarea_id"]) for r in rs}
        mx, my = sum(c[0] for c in cs.values()) / len(cs), sum(c[1] for c in cs.values()) / len(cs)
        lab = {}
        for sid, (x, y) in cs.items():
            dx, dy = (x - mx) * 0.8, y - my   # longitude degrees are shorter
            lab[sid] = ("north" if dy > 0 else "south") if abs(dy) >= abs(dx) else ("east" if dx > 0 else "west")
        if len(set(lab.values())) < len(lab):
            lab = {sid: str(i + 1) for i, sid in enumerate(sorted(cs, key=lambda k: -cs[k][1]))}
        for r in rs:
            r["name"] = f'{nm} ({lab[r["subarea_id"]]})'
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
