"""Geography release 3.0: install the national redraw (docs/specs/geography-pilot.md) as pieces release 3.0 and as the
metros' districts and sub-metros.

Inputs: regions/pilot/out/geo30_tracts.csv (every tract of the 111 metro areas outside Puerto Rico -> community area,
sub-district, district, sub-metro, with release IDs; geo30.py) and out/names30.csv (names after the local review;
names30.py). Puerto Rico and counties outside the metro areas are unchanged.

The ladder (every level nests exactly):
  community area  < sub-district < district < sub-metro          the Metro Viewer's levels
  community area  < atlas unit   < district                      units are what county data (QCEW, BEA) is shared to
  atlas units     a county lying in one district is a county unit; a county the districts cut is cut into its district
                  parts (county pieces). A part keeps a 2.2 piece ID when the two hold 90%+ of each other's 2025
                  residents; otherwise it takes the next unused number in its county. Pieces no longer used retire.
  subareas        the sub-districts (<cbsa>-SD<nnn>): the PUMA subareas of 1.4.1-2.2 are replaced. A sub-district can
                  span units (a group of small counties, a principal city across counties): its tracts carry their own
                  unit in crosswalk_tract_subarea.csv, and subareas_summary.csv names the unit holding most residents
                  and lists all (units)
  community areas parent: their sub-district; IDs and names from geo30 / names30
Writes in place (pieces): crosswalk_tract_piece.csv, piece_registry.csv, pieces_summary.csv, crosswalk_tract_subarea.csv,
subareas_summary.csv, subareas.geojson, subarea_names.csv, crosswalk_tract_community.csv, community_areas_summary.csv,
community_areas.geojson, release30_map.csv (old unit, subarea and community IDs -> new, with 2025 residents), VERSION;
(metros): crosswalk_unit_metro.csv, crosswalk_community_metro.csv, crosswalk_subarea_metro.csv (header only: no unit is
split), districts.csv, subregions.csv, districts.geojson, subregions.geojson, metro_units.geojson, metro_registry.csv,
metro_names.csv, district_blocks.csv, subregion_plan.csv.
Then: build_demographics.py, build_geojson.py, ../units/build_units.py, check_pieces.py, release.py --version 3.0.
usage: python3 release30.py --cache DIR
"""
import argparse, collections, csv, json, math, os, pickle, gzip, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, ".."); M = os.path.join(R, "metros"); PO = os.path.join(R, "pilot", os.environ.get("PILOT_OUT", "out"))
sys.path[:0] = [HERE, M]
import build_crosswalk as bx  # noqa: E402

VERSION = os.environ.get("GEO_VERSION", "3.0")   # 3.1: GEO_VERSION=3.1 PILOT_OUT=out31r (coherence run, pilot/prep31.py)
MAPFILE = f"release{VERSION.replace('.', '')}_map.csv"
# district size limits for size_exception: 3.0 max(200k, 0.6 T) to min(900k, 1.4 T); 3.1 (floors 20% lower) max(120k, 0.4 T) to min(950k, 1.6 T)
LIM = (120e3, 0.4, 950e3, 1.6) if VERSION != "3.0" else (200e3, 0.6, 900e3, 1.4)


def rd(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def wr(p, rows, cols=None):
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols or list(rows[0]), lineterminator="\n", extrasaction="ignore"); w.writeheader(); w.writerows(rows)


def join(ns):
    ns = [n for n in ns if n]
    ns = ns[:3] if len(", ".join(ns[:3])) <= 45 else ns[:2]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " & " + ns[-1] if ns else ""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    G = {r["tract_geoid"]: r for r in rd(os.path.join(PO, "geo30_tracts.csv"))}
    NM = {(r["level"], r["id"]): r for r in rd(os.path.join(PO, "names30.csv"))}
    nm = lambda lv, k: NM[(lv, k)]["name"]
    tu = {r["tract_geoid"]: r for r in rd(os.path.join(R, "units", "crosswalk_tract_unit.csv"))}
    tpop = {r["tract_geoid"]: r for r in rd(os.path.join(HERE, "tract_pop2025_metro.csv"))}
    p20 = lambda t: int(tpop[t]["pop2020"]) if t in tpop else 0
    p25 = lambda t: float(tpop[t]["pop2025_est"]) if t in tpop else 0.0
    INP = {r["t"]: r for r in rd(os.path.join(a.cache, "pilot_tracts.csv"))}
    units22 = {r["unit_id"]: r for r in rd(os.path.join(R, "units", "atlas_units.csv"))}
    reg = rd(os.path.join(HERE, "piece_registry.csv"))
    regd = {r["piece_id"]: r for r in reg}

    # ---- atlas units: county x district
    parts = collections.defaultdict(set)
    for t, r in G.items():
        parts[(r["county_fips"], r["district_id"])].add(t)
    cparts = collections.defaultdict(list)
    for k in parts:
        cparts[k[0]].append(k)
    used = collections.defaultdict(set)
    for r in reg:
        used[r["county_fips"]].add(int(r["piece_id"].split("-")[1]))
    old_members = collections.defaultdict(set)
    for t, r in tu.items():
        old_members[r["unit_id"]].add(t)
    unit_of, unit_name, kept_piece = {}, {}, {}
    for c, ks in sorted(cparts.items()):
        if len(ks) == 1:
            for t in parts[ks[0]]:
                unit_of[t] = c
            continue
        olds = sorted({tu[t]["unit_id"] for k in ks for t in parts[k] if "-" in tu[t]["unit_id"]})
        taken = set(); ids = {}
        for k in sorted(ks, key=lambda k: -sum(p25(t) for t in parts[k])):
            P = sum(p25(t) for t in parts[k]) + 1e-9
            best = None
            for o in olds:
                if o in taken:
                    continue
                both = sum(p25(t) for t in parts[k] & old_members[o]); Po = sum(p25(t) for t in old_members[o]) + 1e-9
                if both >= 0.9 * P and both >= 0.9 * Po:
                    best = o
            if best:
                ids[k] = best; taken.add(best); kept_piece[best] = True
        for k in sorted(ks, key=lambda k: -sum(p25(t) for t in parts[k])):
            if k not in ids:
                n = max(used[c], default=0) + 1; used[c].add(n); ids[k] = f"{c}-{n:02d}"
        for k, pid in ids.items():
            for t in parts[k]:
                unit_of[t] = pid
    # unit names: a kept piece keeps its name; a new piece is its district's name when it is (nearly) the whole district,
    # else its two or three largest sub-districts
    dist_pop = collections.Counter()
    for t, r in G.items():
        dist_pop[r["district_id"]] += p25(t)
    um = collections.defaultdict(set)
    for t, u in unit_of.items():
        um[u].add(t)
    for u, ts in um.items():
        if "-" not in u:
            continue
        if u in regd and kept_piece.get(u):
            unit_name[u] = regd[u]["piece_name"]; continue
        d = G[next(iter(ts))]["district_id"]
        if sum(p25(t) for t in ts) >= 0.9 * dist_pop[d]:
            unit_name[u] = nm("district", d)
        else:
            sp = collections.Counter()
            for t in ts:
                sp[G[t]["subdistrict_id"]] += p25(t)
            unit_name[u] = join([nm("subdistrict", s) for s, _ in sp.most_common(3)])
    piece_counties = {u[:5] for u in um if "-" in u}
    covered_counties = set(cparts)
    print(f"units in the metro areas: {len(um)} ({sum(1 for u in um if '-' in u)} pieces in {len(piece_counties)} counties; "
          f"{sum(kept_piece.values())} 2.2 piece IDs kept)")

    # pieces crosswalk, registry, summary
    pxw_old = {r["tract_geoid"]: r for r in rd(os.path.join(HERE, "crosswalk_tract_piece.csv"))}
    pxw = [r for t, r in pxw_old.items() if r["county_fips"] not in covered_counties]
    changed_unit = {u for u in um if "-" in u and not (kept_piece.get(u) and um[u] == old_members[u])}
    for t in sorted(t for t, u in unit_of.items() if "-" in u):
        u = unit_of[t]; o = pxw_old.get(t)
        if o and u not in changed_unit and o["piece_id"] == u:
            pxw.append(o)
        else:
            pxw.append({"tract_geoid": t, "county_fips": t[:5] if t[:5] in piece_counties else tu[t]["county_fips"], "piece_id": u,
                        "piece_name": unit_name[u], "method": "district_part", "source_id": f"geography_{VERSION}", "assign": "nested", "pop2020_share": "1.0"})
    for r in pxw:
        if r["piece_id"] in unit_name:
            r["piece_name"] = unit_name[r["piece_id"]]
        r["county_fips"] = tu[r["tract_geoid"]]["county_fips"]
    pxw.sort(key=lambda r: (r["county_fips"], r["piece_id"], r["tract_geoid"]))
    wr(os.path.join(HERE, "crosswalk_tract_piece.csv"), pxw, ["tract_geoid", "county_fips", "piece_id", "piece_name", "method", "source_id", "assign", "pop2020_share"])
    ids_now = {r["piece_id"] for r in pxw}
    for u in sorted(u for u in um if "-" in u):
        if u not in regd:
            at = max(um[u], key=p25)
            reg.append({"piece_id": u, "county_fips": u[:5], "anchor_tract": at, "piece_name": unit_name[u], "status": "active",
                        "since_version": VERSION, "note": f"{VERSION}: a district part of its county (geography release {VERSION})"})
        else:
            regd[u]["piece_name"] = unit_name[u]
            if u in changed_unit:
                regd[u]["note"] = (regd[u]["note"] + "; " if regd[u]["note"] else "") + f"{VERSION}: re-cut at the {VERSION} district lines (kept ID: 90% match)"
            if regd[u]["anchor_tract"] not in um[u]:   # a kept piece whose anchor went to a neighbour: its most populous tract
                regd[u]["anchor_tract"] = max(um[u], key=p25)
    for r in reg:
        if r["status"] == "active" and r["piece_id"] not in ids_now:
            r["status"] = "retired"; r["note"] = (r["note"] + "; " if r["note"] else "") + f"{VERSION}: retired in the geography {VERSION} re-cut"
    reg.sort(key=lambda r: r["piece_id"])
    wr(os.path.join(HERE, "piece_registry.csv"), reg)
    psum_old = {r["piece_id"]: r for r in rd(os.path.join(HERE, "pieces_summary.csv"))}
    cname = {}
    for r in units22.values():
        cname[r["county_fips"]] = r["county"].replace(" County", "").replace(" Parish", "") + ", " + r["state"]
    for r in psum_old.values():
        cname[r["county_fips"]] = r["county"]
    psum = [r for p, r in psum_old.items() if p in ids_now and p not in changed_unit]
    have = {r["piece_id"] for r in psum}
    for u in sorted(u for u in um if "-" in u and u not in have):
        ts = um[u]; sp = collections.Counter()
        for t in ts:
            sp[G[t]["subdistrict_id"]] += p25(t)
        psum.append({"piece_id": u, "county_fips": u[:5], "county": cname.get(u[:5], ""), "piece_name": unit_name[u],
                     "piece_components": " / ".join(nm("subdistrict", s) for s, _ in sp.most_common(3)), "method": "district_part",
                     "pop2020": sum(p20(t) for t in ts), "pop2025_est": round(sum(p25(t) for t in ts))})
    for r in psum:
        r["piece_name"] = unit_name.get(r["piece_id"], r["piece_name"])
    psum.sort(key=lambda r: r["piece_id"])
    wr(os.path.join(HERE, "pieces_summary.csv"), psum, ["piece_id", "county_fips", "county", "piece_name", "piece_components", "method", "pop2020", "pop2025_est"])

    # ---- subareas: the sub-districts
    sxw_old = rd(os.path.join(HERE, "crosswalk_tract_subarea.csv"))
    sxw = [r for r in sxw_old if r["tract_geoid"] not in G]
    for t in sorted(G):
        sxw.append({"tract_geoid": t, "piece_id": unit_of[t], "subarea_id": G[t]["subdistrict_id"], "puma_geoid": "", "assign": "subdistrict"})
    sxw.sort(key=lambda r: r["tract_geoid"])
    wr(os.path.join(HERE, "crosswalk_tract_subarea.csv"), sxw, ["tract_geoid", "piece_id", "subarea_id", "puma_geoid", "assign"])
    SD = collections.defaultdict(set)
    for t, r in G.items():
        SD[r["subdistrict_id"]].add(t)
    jobs = lambda t: float(INP[t]["jobs"]) if t in INP else 0.0
    ssum = []
    for s, ts in sorted(SD.items()):
        uu = collections.Counter(); cc = collections.Counter()
        for t in ts:
            uu[unit_of[t]] += p25(t); cc[tu[t]["county_fips"]] += p25(t)
        ssum.append({"subarea_id": s, "piece_id": uu.most_common(1)[0][0], "county_fips": cc.most_common(1)[0][0], "name": nm("subdistrict", s),
                     "puma_geoid": "", "kind": "subdistrict", "puma_share": "", "pop2020": sum(p20(t) for t in ts),
                     "pop2025_est": round(sum(p25(t) for t in ts)), "jobs_lodes": round(sum(jobs(t) for t in ts)), "absorbed_tracts": 0,
                     "district_id": G[next(iter(ts))]["district_id"], "units": ";".join(u for u, _ in uu.most_common())})
    wr(os.path.join(HERE, "subareas_summary.csv"), ssum)
    wr(os.path.join(HERE, "subarea_names.csv"), [{"subarea_id": r["subarea_id"], "name": r["name"], "note": f"geography {VERSION}: " + NM[("subdistrict", r["subarea_id"])]["source"]} for r in ssum])

    # ---- community areas
    cxw_old = {r["tract_geoid"]: r for r in rd(os.path.join(HERE, "crosswalk_tract_community.csv"))}
    csum_old = {r["community_id"]: r for r in rd(os.path.join(HERE, "community_areas_summary.csv"))}
    CM = collections.defaultdict(set)
    for t, r in G.items():
        CM[r["community_id"]].add(t)
    cxw = [r for t, r in cxw_old.items() if t not in G]
    for t in sorted(G):
        o = cxw_old.get(t, {})
        cxw.append({"tract_geoid": t, "community_id": G[t]["community_id"], "parent_id": G[t]["subdistrict_id"], "unit_id": unit_of[t],
                    "metro": G[t]["cbsa"], "pop2020": p20(t), "place": o.get("place", ""), "official_area": o.get("official_area", "")})
    cxw.sort(key=lambda r: r["tract_geoid"])
    wr(os.path.join(HERE, "crosswalk_tract_community.csv"), cxw)

    # shapes: land polygons of every tract in the metro areas
    from shapely.ops import unary_union
    from shapely.geometry import mapping
    land = bx.land_tracts(covered_counties)
    from pyproj import Transformer
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
    import shapely
    import numpy as np
    def dissolve(ts):
        gs = [land[t] for t in ts if t in land]
        return unary_union(gs).buffer(0) if gs else None
    def feature(props, geom):
        return {"type": "Feature", "properties": props,
                "geometry": json.loads(json.dumps(mapping(geom.simplify(0.0002, preserve_topology=True)), ), parse_float=lambda x: round(float(x), 5))}
    def pp(geom):
        g = shapely.transform(geom, lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1])))
        return round(4 * math.pi * g.area / g.length ** 2, 3) if g.length else ""
    tplace = collections.defaultdict(collections.Counter)
    for t, r in cxw_old.items():
        if r.get("place"):
            tplace[t][r["place"]] += int(r["pop2020"] or 0)
    special = {t for t, r in INP.items() if r["special"] == "1"}
    csum, cfeat = [], []
    for k, ts in sorted(CM.items()):
        P = sum(p20(t) for t in ts); geom = dissolve(ts)
        o = csum_old.get(k) if NM[("community", k)]["source"] == "kept" else None
        ov = collections.Counter()
        for t in ts:
            if t in cxw_old:
                ov[cxw_old[t]["community_id"]] += p20(t) + 0.01
        src_c = csum_old.get(ov.most_common(1)[0][0], {}) if ov else {}
        pl = collections.Counter()
        for t in ts:
            pl.update(tplace[t])
        tot = sum(pl.values()) or 1
        is_sp = all(t in special for t in ts)
        w = [(float(INP[t]["y"]), float(INP[t]["x"]), p20(t) + 1) for t in ts]
        lat = sum(y * q for y, x, q in w) / sum(q for *_, q in w); lon = sum(x * q for y, x, q in w) / sum(q for *_, q in w)
        s = G[next(iter(ts))]["subdistrict_id"]
        csum.append({"community_id": k, "name": nm("community", k), "name_rule": "kept" if o else NM[("community", k)]["source"],
                     "parent_id": s, "parent_name": nm("subdistrict", s), "metro": G[next(iter(ts))]["cbsa"],
                     "kind": "special" if is_sp else (o or src_c).get("kind", "generated") if (o or src_c).get("kind") != "special" else "generated",
                     "official_set": (o or src_c).get("official_set", ""), "official_units": (o or {}).get("official_units", ""),
                     "pop2020": P, "tracts": len(ts), "parts": len(getattr(geom, "geoms", [geom])) if geom is not None else 0,
                     "polsby_popper": pp(geom) if geom is not None else "", "het": (o or {}).get("het", ""), "water_links": (o or {}).get("water_links", ""),
                     "lat": round(lat, 5), "lon": round(lon, 5), "places": "; ".join(f"{x} {b / tot:.0%}" for x, b in pl.most_common(3)),
                     "land_use": src_c.get("land_use", "") if is_sp else ""})
        if geom is not None and not geom.is_empty:
            cfeat.append(feature({"community_id": k, "name": nm("community", k), "pop2020": P}, geom))
    wr(os.path.join(HERE, "community_areas_summary.csv"), csum)
    json.dump({"type": "FeatureCollection", "features": cfeat}, open(os.path.join(HERE, "community_areas.geojson"), "w"), separators=(",", ":"))

    # sub-district shapes
    sfeat = []
    sd_geom = {}
    for r in ssum:
        g = dissolve(SD[r["subarea_id"]]); sd_geom[r["subarea_id"]] = g
    # neighbours: sub-districts whose tracts touch (land or across 2 km of water)
    import tract_land as tl
    nb = collections.defaultdict(set)
    for (x, y), (L, _) in tl.pairs().items():
        if x in G and y in G and L >= 0.15:
            nb[x].add(y); nb[y].add(x)
    for (x, y), km in tl.gaps().items():
        if x in G and y in G and km <= 2.0:
            nb[x].add(y); nb[y].add(x)
    snb = collections.defaultdict(set)
    for t in G:
        for n in nb[t]:
            if G[n]["subdistrict_id"] != G[t]["subdistrict_id"]:
                snb[G[t]["subdistrict_id"]].add(G[n]["subdistrict_id"])
    for r in ssum:
        g = sd_geom[r["subarea_id"]]
        if g is None or g.is_empty:
            continue
        props = dict(r); props.update(county=units22.get(r["county_fips"], {}).get("unit_name", ""), piece_name=unit_name.get(r["piece_id"], units22.get(r["piece_id"], {}).get("unit_name", "")),
                                      neighbors=sorted(snb[r["subarea_id"]]))
        sfeat.append(feature(props, g))
    json.dump({"type": "FeatureCollection", "features": sfeat}, open(os.path.join(HERE, "subareas.geojson"), "w"), separators=(",", ":"))

    # ---- ID map for files keyed by 2.2 IDs (residents of each old -> new pair)
    OLD_S = {r["tract_geoid"]: r for r in sxw_old}
    with open(os.path.join(HERE, MAPFILE), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["kind", "old_id", "new_id", "pop2025"])
        acc = collections.Counter()
        for t in G:
            acc[("unit", tu[t]["unit_id"], unit_of[t])] += p25(t)
            os_ = OLD_S.get(t, {}).get("subarea_id") or tu[t]["unit_id"]
            acc[("subarea", os_, G[t]["subdistrict_id"])] += p25(t)
            oc = cxw_old.get(t, {}).get("community_id", "")
            if oc:
                acc[("community", oc, G[t]["community_id"])] += p25(t)
        for (k, o, n), v in sorted(acc.items()):
            w.writerow([k, o, n, round(v, 1)])
    open(os.path.join(HERE, "VERSION"), "w").write(VERSION + "\n")

    # ---- metros
    metros(a, G, NM, nm, unit_of, um, SD, CM, tu, p25, dissolve, feature, units22, INP)


def metros(a, G, NM, nm, unit_of, um, SD, CM, tu, p25, dissolve, feature, units22, INP):
    xw_old = rd(os.path.join(M, "crosswalk_unit_metro.csv"))
    byc = {r["county_fips"]: r for r in xw_old}
    covered = {r["cbsa"] for r in G.values()}
    D = collections.defaultdict(set); S = collections.defaultdict(set)
    for t, r in G.items():
        D[r["district_id"]].add(t)
        if r["subregion_id"]:
            S[r["subregion_id"]].add(t)
    dsub = {d: G[next(iter(ts))]["subregion_id"] for d, ts in D.items()}
    dcb = {d: G[next(iter(ts))]["cbsa"] for d, ts in D.items()}
    ndist = collections.Counter(dcb.values())
    sdist = collections.Counter(s for s in dsub.values() if s)
    # district view: every sub-metro shows its districts (release 2.1); a metro without sub-metros shows them when it has two or more
    dview = {d: (sdist[dsub[d]] >= 2) if dsub[d] else ndist[dcb[d]] >= 2 for d in D}
    titles = {r["cbsa"]: r["cbsa_title"] for r in rd(os.path.join(M, "districts.csv"))}
    # commuting: LODES OD between community areas of one metro (residents -> jobs), for work inside
    import hashlib
    fl = os.path.join(a.cache, "geo30_flows_" + hashlib.md5(json.dumps(sorted((t, r["community_id"]) for t, r in G.items())).encode()).hexdigest()[:12] + ".pkl")
    if os.path.exists(fl):
        flows, jobs_of = pickle.load(open(fl, "rb"))
    else:
        import build_metros as bm
        flows, jobs_of = collections.Counter(), collections.Counter()
        sts = sorted({t[:2] for t in G})
        for s2 in sts:
            for part in ("main", "aux"):
                p, yr = bm.od_file(bm.ABBR[s2], part)
                with gzip.open(p, "rt") as fh:
                    rr = csv.reader(fh); next(rr)
                    for w, h, n, *_ in rr:
                        gh = G.get(h[:11])
                        if gh:
                            jobs_of[gh["community_id"]] += int(n); gw = G.get(w[:11])
                            if gw and gw["cbsa"] == gh["cbsa"]:
                                flows[(gh["community_id"], gw["community_id"])] += int(n)
        pickle.dump((flows, jobs_of), open(fl, "wb"))
    cdist = {k: G[next(iter(ts))]["district_id"] for k, ts in CM.items()}
    csub = {k: G[next(iter(ts))]["subregion_id"] for k, ts in CM.items()}
    def work_inside(key):
        inside = collections.Counter(); tot = collections.Counter()
        for k, n in jobs_of.items():
            tot[key[k]] += n
        for (h, w), n in flows.items():
            if key[h] == key[w]:
                inside[key[h]] += n
        return {g: round(inside[g] / tot[g], 4) if tot[g] else "" for g in tot}
    wi_d = work_inside(cdist); wi_s = work_inside({k: v or k for k, v in csub.items()})
    # crosswalks
    xw = [r for r in xw_old if r["cbsa"] not in covered]
    for u, ts in sorted(um.items()):
        t0 = next(iter(ts)); c = tu[t0]["county_fips"]; o = byc.get(c, {})
        xw.append({"unit_id": u, "unit_type": "piece" if "-" in u else "county", "county_fips": c, "cbsa": G[t0]["cbsa"],
                   "division": o.get("division", ""), "csa": o.get("csa", ""), "subregion_id": G[t0]["subregion_id"], "district_id": G[t0]["district_id"],
                   "district_view": dview[G[t0]["district_id"]], "pop2025": round(sum(p25(t) for t in ts)), "pieces_release": VERSION, "split": False})
    xw.sort(key=lambda r: r["unit_id"])
    wr(os.path.join(M, "crosswalk_unit_metro.csv"), xw, list(xw_old[0]))
    cm_old = rd(os.path.join(M, "crosswalk_community_metro.csv"))
    cm = []
    for k, ts in sorted(CM.items()):
        t0 = next(iter(ts))
        cm.append({"community_id": k, "parent_id": G[t0]["subdistrict_id"], "unit_id": unit_of[t0], "cbsa": G[t0]["cbsa"],
                   "subregion_id": G[t0]["subregion_id"], "district_id": G[t0]["district_id"], "district_view": dview[G[t0]["district_id"]],
                   "pop2025": round(sum(p25(t) for t in ts))})
    wr(os.path.join(M, "crosswalk_community_metro.csv"), cm, list(cm_old[0]))
    wr(os.path.join(M, "crosswalk_subarea_metro.csv"), [], ["subarea_id", "unit_id", "cbsa", "subregion_id", "district_id", "district_view", "pop2025", "split"])
    # sub-district crosswalk (new): sub-district -> district -> sub-metro
    sdx = []
    for s, ts in sorted(SD.items()):
        t0 = next(iter(ts))
        sdx.append({"subdistrict_id": s, "name": nm("subdistrict", s), "cbsa": G[t0]["cbsa"], "subregion_id": G[t0]["subregion_id"],
                    "district_id": G[t0]["district_id"], "district_view": dview[G[t0]["district_id"]], "pop2025": round(sum(p25(t) for t in ts)),
                    "units": ";".join(sorted({unit_of[t] for t in ts})), "community_areas": len({G[t]["community_id"] for t in ts})})
    wr(os.path.join(M, "crosswalk_subdistrict_metro.csv"), sdx)
    # shape exceptions: outlying towns attached to a district (pilot_shape_exceptions.csv, by working IDs -> release IDs)
    mt = {(r["level"], r["work_id"]): r["id"] for r in rd(os.path.join(PO, "geo30_matches.csv"))}
    exc_sd = {mt.get(("subdistrict", r["subdistrict"])) for r in rd(os.path.join(PO, "pilot_shape_exceptions.csv"))}
    exc_d = collections.Counter()
    for s in exc_sd:
        if s and s in SD:
            exc_d[G[next(iter(SD[s]))]["district_id"]] += 1
    # districts and sub-metros
    d_old = {r["district_id"]: r for r in rd(os.path.join(M, "districts.csv"))}
    s_old = {r["subregion_id"]: r for r in rd(os.path.join(M, "subregions.csv"))}
    sys.path.insert(0, os.path.join(R, "pilot")); import pilot_redraw as pr
    mp = collections.Counter(); mj = collections.Counter()
    for t, r in G.items():
        mp[r["cbsa"]] += float(INP[t]["pop"]); mj[r["cbsa"]] += float(INP[t]["jobs"])
    act = lambda ts: sum((float(INP[t]["pop"]) + pr.WJ * float(INP[t]["jobs"])) * mp[G[t]["cbsa"]] / (mp[G[t]["cbsa"]] + pr.WJ * mj[G[t]["cbsa"]]) for t in ts)
    def limits(cb):
        Tg = pr.district_target(mp[cb]); return max(LIM[0], LIM[1] * Tg), min(LIM[2], LIM[3] * Tg)
    drows = [r for d, r in d_old.items() if r["cbsa"] not in covered]
    for d, ts in sorted(D.items()):
        cb = dcb[d]; P = round(sum(p25(t) for t in ts)); lo, hi = limits(cb)
        sds = sorted({G[t]["subdistrict_id"] for t in ts}, key=lambda s: -sum(p25(t) for t in SD[s]))
        drows.append({"district_id": d, "cbsa": cb, "cbsa_title": titles.get(cb, ""), "subregion_id": dsub[d], "name": nm("district", d),
                      "name_source": "curated", "auto_name": NM[("district", d)]["source"], "pop2025": P, "units": len({unit_of[t] for t in ts}),
                      "district_view": dview[d], "work_inside": wi_d.get(d, ""), "size_exception": act(ts) < 0.97 * lo,
                      "members": "; ".join(nm("subdistrict", s) for s in sds), "subdistricts": len(sds), "outlying_towns": exc_d.get(d, 0)})
    wr(os.path.join(M, "districts.csv"), drows, list(d_old[next(iter(d_old))]) + ["subdistricts", "outlying_towns"])
    srows = [r for s, r in s_old.items() if r["cbsa"] not in covered]
    for s, ts in sorted(S.items()):
        cb = G[next(iter(ts))]["cbsa"]; ds = {G[t]["district_id"] for t in ts}
        srows.append({"subregion_id": s, "cbsa": cb, "cbsa_title": titles.get(cb, ""), "name": nm("submetro", s), "name_source": "curated",
                      "auto_name": NM[("submetro", s)]["source"], "pop2025": round(sum(p25(t) for t in ts)), "units": len({unit_of[t] for t in ts}),
                      "districts": len(ds), "district_view": len(ds) >= 2, "work_inside": wi_s.get(s, "")})
    wr(os.path.join(M, "subregions.csv"), srows, list(s_old[next(iter(s_old))]))
    # registry and names
    reg = rd(os.path.join(M, "metro_registry.csv")); have = {r["id"] for r in reg}
    live = set(D) | set(S)
    for r in reg:
        if r["cbsa"] in covered and r["status"] == "active" and r["id"] not in live:
            r["status"] = "redrawn"
    anchor = lambda ts: max(ts, key=p25)
    for k, ts in sorted(list(D.items()) + list(S.items())):
        if k not in have:
            reg.append({"id": k, "level": "district" if "-D" in k else "subregion", "cbsa": k[:5], "anchor_unit": G[anchor(ts)]["community_id"],
                        "status": "active", "since_version": VERSION, "basis": f"communities_{VERSION}"})
        else:
            for r in reg:
                if r["id"] == k:
                    r["anchor_unit"] = G[anchor(ts)]["community_id"]; r["basis"] = f"communities_{VERSION}"
    reg.sort(key=lambda r: (r["cbsa"], r["level"], r["id"]))
    wr(os.path.join(M, "metro_registry.csv"), reg)
    names = [r for r in rd(os.path.join(M, "metro_names.csv")) if r["id"][:5] not in covered or r["id"] in live]
    ndone = {r["id"] for r in names}
    for r in names:
        if r["id"] in live:
            lv = "district" if "-D" in r["id"] else "submetro"
            if NM[(lv, r["id"])]["source"] not in ("kept",):
                r["name"] = nm(lv, r["id"]); r["note"] = f"{VERSION}: " + NM[(lv, r["id"])]["source"]
    for k in sorted(live - ndone):
        lv = "district" if "-D" in k else "submetro"
        names.append({"id": k, "level": "district" if lv == "district" else "subregion", "name": nm(lv, k), "confidence": "high",
                      "note": f"{VERSION}: " + NM[(lv, k)]["source"]})
    names.sort(key=lambda r: r["id"])
    wr(os.path.join(M, "metro_names.csv"), names)
    # frozen assignment (community areas) and the sub-metro plan
    db_old = rd(os.path.join(M, "district_blocks.csv"))
    db = [r for r in db_old if r["cbsa"] not in covered]
    for k, ts in sorted(CM.items()):
        t0 = next(iter(ts))
        db.append({"block_id": k, "unit_id": unit_of[t0], "cbsa": G[t0]["cbsa"], "district_id": G[t0]["district_id"], "subregion_id": G[t0]["subregion_id"]})
    wr(os.path.join(M, "district_blocks.csv"), db, list(db_old[0]))
    plan = [{"cbsa": dcb[d], "district_id": d, "submetro": dsub[d], "name": nm("submetro", dsub[d]), "note": f"geography {VERSION}"} for d in sorted(D) if dsub[d]]
    wr(os.path.join(M, "subregion_plan.csv"), plan, ["cbsa", "district_id", "submetro", "name", "note"])
    # shapes
    dg = json.load(open(os.path.join(M, "districts.geojson"))); sg = json.load(open(os.path.join(M, "subregions.geojson")))
    dfeat = [f for f in dg["features"] if f["properties"]["cbsa"] not in covered]
    for r in drows:
        if r["district_id"] in D:
            g = dissolve(D[r["district_id"]])
            if g is not None:
                dfeat.append(feature({k: r[k] for k in r}, g))
    json.dump({"type": "FeatureCollection", "features": dfeat}, open(os.path.join(M, "districts.geojson"), "w"), separators=(",", ":"))
    sfeat = [f for f in sg["features"] if f["properties"]["cbsa"] not in covered]
    for r in srows:
        if r["subregion_id"] in S:
            g = dissolve(S[r["subregion_id"]])
            if g is not None:
                sfeat.append(feature({k: r[k] for k in r}, g))
    json.dump({"type": "FeatureCollection", "features": sfeat}, open(os.path.join(M, "subregions.geojson"), "w"), separators=(",", ":"))
    mg = json.load(open(os.path.join(M, "metro_units.geojson")))
    mfeat = [f for f in mg["features"] if f["properties"].get("cbsa") not in covered]
    for u, ts in sorted(um.items()):
        g = dissolve(ts)
        if g is not None:
            mfeat.append(feature({"unit_id": u, "cbsa": G[next(iter(ts))]["cbsa"]}, g))
    json.dump({"type": "FeatureCollection", "features": mfeat}, open(os.path.join(M, "metro_units.geojson"), "w"), separators=(",", ":"))
    print(f"metros: {len(D)} districts ({sum(dview.values())} in the district view), {len(S)} sub-metros, {len(SD)} sub-districts, "
          f"{len(CM)} community areas in {len(covered)} metro areas")


def pops():
    """After ../units/build_units.py: 2025 residents of every 3.0 area from the units' estimates (atlas_units.csv), each
    unit's tract estimates rounded by largest remainder to its total and summed upwards, so community areas add up to
    their unit, sub-district, district and sub-metro exactly (as release 1.9 did)."""
    units = {r["unit_id"]: float(r["pop2025_est"]) for r in rd(os.path.join(R, "units", "atlas_units.csv"))}
    tu = {r["tract_geoid"]: r["unit_id"] for r in rd(os.path.join(R, "units", "crosswalk_tract_unit.csv"))}
    t25 = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd(os.path.join(HERE, "tract_pop2025_metro.csv"))}
    cx = rd(os.path.join(HERE, "crosswalk_tract_community.csv"))
    cu = collections.defaultdict(lambda: collections.Counter())   # unit -> community -> raw 2025
    for r in cx:
        cu[tu[r["tract_geoid"]]][r["community_id"]] += t25.get(r["tract_geoid"], 0.0)
    cp = {}
    for u, cs in cu.items():
        tot = round(units[u]); raw = sum(cs.values()) or 1
        x = {k: v * tot / raw for k, v in cs.items()}; al = {k: int(v) for k, v in x.items()}
        for k in sorted(x, key=lambda k: -(x[k] - al[k]))[:tot - sum(al.values())]:
            al[k] += 1
        for k, v in al.items():
            cp[k] = cp.get(k, 0) + v
    # district view (release 2.1): a sub-metro shows its districts when it has two or more; a metro without sub-metros
    # when it has two or more
    D = rd(os.path.join(M, "districts.csv"))
    nsd = collections.Counter(r["subregion_id"] for r in D if r["subregion_id"]); ncb = collections.Counter(r["cbsa"] for r in D)
    view = {r["district_id"]: str(nsd[r["subregion_id"]] >= 2 if r["subregion_id"] else ncb[r["cbsa"]] >= 2) for r in D}
    for fn in ("districts.csv", "crosswalk_unit_metro.csv", "crosswalk_community_metro.csv", "crosswalk_subdistrict_metro.csv"):
        rows = rd(os.path.join(M, fn))
        for r in rows:
            if r.get("district_id") in view:
                r["district_view"] = view[r["district_id"]]
        wr(os.path.join(M, fn), rows)
    g = json.load(open(os.path.join(M, "districts.geojson")))
    for f in g["features"]:
        if f["properties"]["district_id"] in view:
            f["properties"]["district_view"] = view[f["properties"]["district_id"]] == "True"
    json.dump(g, open(os.path.join(M, "districts.geojson"), "w"), separators=(",", ":"))
    cm = rd(os.path.join(M, "crosswalk_community_metro.csv"))
    agg = collections.defaultdict(collections.Counter)
    for r in cm:
        r["pop2025"] = cp[r["community_id"]]
        for f in ("parent_id", "district_id", "subregion_id"):
            if r[f]:
                agg[f][r[f]] += cp[r["community_id"]]
    wr(os.path.join(M, "crosswalk_community_metro.csv"), cm)
    for fn, key, src in (("crosswalk_subdistrict_metro.csv", "subdistrict_id", "parent_id"), ("districts.csv", "district_id", "district_id"),
                         ("subregions.csv", "subregion_id", "subregion_id")):
        rows = rd(os.path.join(M, fn))
        for r in rows:
            if r[key] in agg[src]:
                r["pop2025"] = agg[src][r[key]]
        wr(os.path.join(M, fn), rows)
        if fn != "crosswalk_subdistrict_metro.csv":
            g = json.load(open(os.path.join(M, fn.replace(".csv", ".geojson"))))
            for f in g["features"]:
                if f["properties"][key] in agg[src]:
                    f["properties"]["pop2025"] = agg[src][f["properties"][key]]
            json.dump(g, open(os.path.join(M, fn.replace(".csv", ".geojson")), "w"), separators=(",", ":"))
    xw = rd(os.path.join(M, "crosswalk_unit_metro.csv"))
    for r in xw:
        if r["unit_id"] in units and r["pieces_release"] == VERSION:
            r["pop2025"] = round(units[r["unit_id"]])
    wr(os.path.join(M, "crosswalk_unit_metro.csv"), xw)
    sx = rd(os.path.join(HERE, "subareas_summary.csv"))
    for r in sx:
        r["pop2025_est"] = agg["parent_id"].get(r["subarea_id"], r["pop2025_est"])
    wr(os.path.join(HERE, "subareas_summary.csv"), sx)
    print(f"2025 residents set from the units for {len(cp)} community areas")


def piece_name(cands, limit=45):
    """the first name that fits: three, two or one of the largest sub-districts, else the district's name"""
    for n in cands:
        if n and len(n) <= limit:
            return n
    return cands[-1][:limit].rsplit(" ", 1)[0] if cands and cands[-1] else ""


def rename():
    """Names from out/names30.csv into every 3.0 file (no geometry rebuilt), and names of the pieces new in 3.0 recomputed
    (at most 45 characters). Run after a review changes names30.csv."""
    NM = {(r["level"], r["id"]): r["name"] for r in rd(os.path.join(PO, "names30.csv"))}
    t25 = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd(os.path.join(HERE, "tract_pop2025_metro.csv"))}
    G = {r["tract_geoid"]: r for r in rd(os.path.join(PO, "geo30_tracts.csv"))}
    reg = rd(os.path.join(HERE, "piece_registry.csv"))
    pxw = rd(os.path.join(HERE, "crosswalk_tract_piece.csv"))
    pts = collections.defaultdict(list)
    for r in pxw:
        pts[r["piece_id"]].append(r["tract_geoid"])
    dpop = collections.Counter()
    for t, r in G.items():
        dpop[r["district_id"]] += t25.get(t, 0)
    pname = {}
    frozen = os.path.exists(os.path.join(HERE, "releases", VERSION, "piece_registry.csv"))   # a frozen release keeps its piece names
    for r in reg:
        if not frozen and r["status"] == "active" and r["since_version"] == VERSION and pts.get(r["piece_id"]):
            ts = pts[r["piece_id"]]; sp = collections.Counter(); d = G[ts[0]]["district_id"]
            for t in ts:
                sp[G[t]["subdistrict_id"]] += t25.get(t, 0)
            top = [NM[("subdistrict", k)] for k, _ in sp.most_common(3)]
            dn = NM[("district", d)]
            whole = sum(t25.get(t, 0) for t in ts) >= 0.9 * dpop[d]
            pname[r["piece_id"]] = piece_name(([dn] if whole else []) + [join(top[:3]), join(top[:2]), top[0], dn])
            r["piece_name"] = pname[r["piece_id"]]
    # names unique within each county
    seen = collections.Counter((r["county_fips"], r["piece_name"]) for r in reg if r["status"] == "active")
    for r in reg:
        if r["status"] == "active" and seen[(r["county_fips"], r["piece_name"])] > 1 and r["piece_id"] in pname:
            r["piece_name"] = pname[r["piece_id"]] = piece_name([r["piece_name"][:38] + " " + r["piece_id"][-2:]])
    wr(os.path.join(HERE, "piece_registry.csv"), reg)
    allp = {r["piece_id"]: r["piece_name"] for r in reg if r["status"] == "active"}
    for r in pxw:
        r["piece_name"] = allp.get(r["piece_id"], r["piece_name"])
    wr(os.path.join(HERE, "crosswalk_tract_piece.csv"), pxw)
    ps = rd(os.path.join(HERE, "pieces_summary.csv"))
    for r in ps:
        r["piece_name"] = allp.get(r["piece_id"], r["piece_name"])
    wr(os.path.join(HERE, "pieces_summary.csv"), ps)
    g = json.load(open(os.path.join(HERE, "pieces.geojson")))
    for f in g["features"]:
        f["properties"]["name"] = allp.get(f["properties"]["piece_id"], f["properties"]["name"])
    json.dump(g, open(os.path.join(HERE, "pieces.geojson"), "w"), separators=(",", ":"))
    cs = rd(os.path.join(HERE, "community_areas_summary.csv"))
    for r in cs:
        r["name"] = NM.get(("community", r["community_id"]), r["name"]); r["parent_name"] = NM.get(("subdistrict", r["parent_id"]), r["parent_name"])
    wr(os.path.join(HERE, "community_areas_summary.csv"), cs)
    g = json.load(open(os.path.join(HERE, "community_areas.geojson")))
    for f in g["features"]:
        f["properties"]["name"] = NM.get(("community", f["properties"]["community_id"]), f["properties"]["name"])
    json.dump(g, open(os.path.join(HERE, "community_areas.geojson"), "w"), separators=(",", ":"))
    ss = rd(os.path.join(HERE, "subareas_summary.csv"))
    for r in ss:
        r["name"] = NM.get(("subdistrict", r["subarea_id"]), r["name"])
    wr(os.path.join(HERE, "subareas_summary.csv"), ss)
    sn = rd(os.path.join(HERE, "subarea_names.csv"))
    for r in sn:
        r["name"] = NM.get(("subdistrict", r["subarea_id"]), r["name"])
    wr(os.path.join(HERE, "subarea_names.csv"), sn)
    g = json.load(open(os.path.join(HERE, "subareas.geojson")))
    for f in g["features"]:
        p_ = f["properties"]; p_["name"] = NM.get(("subdistrict", p_["subarea_id"]), p_["name"]); p_["piece_name"] = allp.get(p_["piece_id"], p_.get("piece_name"))
    json.dump(g, open(os.path.join(HERE, "subareas.geojson"), "w"), separators=(",", ":"))
    sx = rd(os.path.join(M, "crosswalk_subdistrict_metro.csv"))
    for r in sx:
        r["name"] = NM.get(("subdistrict", r["subdistrict_id"]), r["name"])
    wr(os.path.join(M, "crosswalk_subdistrict_metro.csv"), sx)
    sdp = collections.defaultdict(list)
    for r in sx:
        sdp[r["district_id"]].append((-int(r["pop2025"]), r["name"]))
    for fn, key, lv in (("districts", "district_id", "district"), ("subregions", "subregion_id", "submetro")):
        rows = rd(os.path.join(M, fn + ".csv"))
        for r in rows:
            if (lv, r[key]) in NM:
                r["name"] = NM[(lv, r[key])]
                if lv == "district":
                    r["members"] = "; ".join(n for _, n in sorted(sdp[r[key]]))
        wr(os.path.join(M, fn + ".csv"), rows)
        by = {r[key]: r for r in rows}
        g = json.load(open(os.path.join(M, fn + ".geojson")))
        for f in g["features"]:
            k = f["properties"][key]
            if (lv, k) in NM:
                f["properties"]["name"] = by[k]["name"]
                if lv == "district":
                    f["properties"]["members"] = by[k]["members"]
        json.dump(g, open(os.path.join(M, fn + ".geojson"), "w"), separators=(",", ":"))
    mn = rd(os.path.join(M, "metro_names.csv"))
    for r in mn:
        lv = "district" if r["level"] == "district" else "submetro"
        r["name"] = NM.get((lv, r["id"]), r["name"])
    wr(os.path.join(M, "metro_names.csv"), mn)
    pl = rd(os.path.join(M, "subregion_plan.csv"))
    for r in pl:
        r["name"] = NM.get(("submetro", r["submetro"]), r["name"])
    wr(os.path.join(M, "subregion_plan.csv"), pl)
    print(f"names written; {len(pname)} piece names (new in 3.0) recomputed, longest {max(map(len, allp.values()))} characters")


if __name__ == "__main__":
    if "--names" in sys.argv:
        rename()
    elif "--pops" in sys.argv:
        pops()
    else:
        main()
