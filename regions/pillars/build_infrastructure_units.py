"""Infrastructure & Logistics on atlas units (docs/specs/layers.md, Pillars on atlas units).

The eleventh pillar rebuilt on atlas units, with its v1 components. Whole-county units keep the county's published row
(data/pillars/infrastructure/counties.json). The pieces of split counties, and the subareas of every county piece, take
each county value x their share from the component's source below the county:
  air passengers (17.5%)  p_air, enpl          the county file's airports (FAA CY2025) at their FAA AIS coordinates
                                               (joined on the location identifier); p_air by sqrt per airport
  air cargo (10%)         p_cargo, cargo_lbs   the same airports, all-cargo landed weight; p_cargo by sqrt per airport
  freight (17.5%)         p_frt, frt_ktons,    QCEW 2025 goods-handling jobs (NAICS 21, 31-33, 42, 48-49), the key the
                          frt_val              county file uses to share FAF zones to counties
  ports (15%)             p_port, port_tons,   the county file's USACE port areas at terminal points placed by hand
                          port_teu             (infrastructure_ports.csv; a port with several points is split equally);
                                               p_port by half sqrt tons, half sqrt TEUs per port, as for the county
  logistics (15%)         p_log, logjobs, fill QCEW 2025 transportation and warehousing jobs (NAICS 48-49: the piece
                                               files have no 3-digit cells for 484, 488, 492 and 493)
  transit (10%)           p_transit, upt, pmt  ACS 2020-2024 B08301_010 resident transit commuters, tract sums
  digital and power (15%) p_dig, bbhh, hh, mw  broadband half: ACS B25001 housing units, tract sums (the FCC BDC
                                               location files need an account, so the served share stays the county's);
                                               power half: EIA-860 2025 operable generators, nameplate MW without storage
                                               (BA, PS, FW, CE, ES prime movers), at the plant coordinates, sqrt per plant
  m5g, area                                    2020 tract land area
  pop, jobs                                    2025 sub-county population; QCEW 2025 total jobs
  alloc                                        p_frt + p_transit (the modelled points)
  pts                                          the sum of the component points
A facility is placed in the piece containing its point (the nearest piece of its county if the point falls outside
them). Subareas take QCEW values by the subarea keys (data/geo/subareas.json), tract sources by the tract-subarea
crosswalk and facilities by the subarea containing them. Where a source has nothing in a county's pieces, the
allocation key of the sector is used, then population. Pieces add up exactly to their county in every field. The
freight-mode structure and the flows stay at county and FAF-zone level.
Writes infrastructure_units.json next to this script (published as data/pillars/infrastructure/units.json).
usage: python3 build_infrastructure_units.py --cache DIR --pillars DIR [--geo DIR]
needs shapely and openpyxl.
"""
import argparse, collections, csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys")); sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402
from build_industrial_units import EIA860, xlsx_rows, zmember, num  # noqa: E402

FAA = "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/US_Airport/FeatureServer/0"
STORAGE = {"BA", "PS", "FW", "CE", "ES"}
GOODS = ("21", "31-33", "42", "48-49")


def v1_counties(pillars, pid):
    """The v1 county file (counties_v1.json since the regroup replaced counties.json), else counties.json."""
    q = os.path.join(pillars, pid, "counties_v1.json")
    return q if os.path.exists(q) else os.path.join(pillars, pid, "counties.json")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    ic = json.load(open(v1_counties(a.pillars, "infrastructure")))
    det = json.load(open(os.path.join(a.pillars, "infrastructure", "detail.json")))
    fields = ic["fields"]; FI = {f: i for i, f in enumerate(fields)}; T = ic["totals"]; W = ic["weights"]
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    pieces = collections.defaultdict(list)
    for u in units:
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(u["unit_id"])
    pieces = {c: sorted(ps) for c, ps in pieces.items()}
    for c in sp.parents():   # whole counties with subareas: their own parent, like a county kept whole as one piece
        pieces.setdefault(c, [c])
    split = {c: ps for c, ps in pieces.items() if len(ps) > 1}
    pcounty = {p: c for c, ps in pieces.items() for p in ps}
    pop25 = {u["unit_id"]: float(u["pop2025_est"]) for u in units}
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    raw = collections.defaultdict(lambda: collections.defaultdict(float))

    P, SA = [], collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            P.append((f["properties"]["unit_id"], f["properties"]["county_fips"], shape(f["geometry"])))
    tree = STRtree([g for *_, g in P])
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))

    def place(lat, lon, c):
        """(piece, subarea) of county c for a point: the piece containing it, else c's nearest piece."""
        pt = Point(float(lon), float(lat))
        hit = [P[k][0] for k in tree.query(pt) if P[k][1] == c and P[k][2].covers(pt)]
        p = hit[0] if hit else min(((p, g.distance(pt)) for p, cc, g in P if cc == c), key=lambda t: t[1])[0]
        sh = [s for s, g in SA.get(p, []) if g.covers(pt)]
        s = sh[0] if sh else (min(SA[p], key=lambda t: t[1].distance(pt))[0] if SA.get(p) else None)
        return p, s

    def add(cells, src, v):
        for p, s, w in cells:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w

    # 1. airports at their FAA AIS points
    faa = {}
    need = sorted({a[0] for a in det["airports"] if a[2] in pieces})
    for i in range(0, len(need), 100):   # by identifier (the layer's paging stops short of its 19,558 records)
        where = "IDENT IN (" + ",".join("'" + x.replace("'", "''") + "'" for x in need[i:i + 100]) + ")"
        for f in bx.arcgis(FAA, where=where, fields="IDENT,STATE"):
            if f.get("geometry"):
                faa.setdefault(f["properties"]["IDENT"], f["geometry"]["coordinates"])
    nair, unair = 0, []
    for code, name, c, enpl, cargo in det["airports"]:
        if c not in pieces:
            continue
        if code in faa:
            lon, lat = faa[code][:2]; cells = [(*place(lat, lon, c), 1.0)]
        else:
            cells = [(p, None, 1.0 / len(pieces[c])) for p in pieces[c]]; unair.append(code)
        add(cells, "enpl", enpl or 0); add(cells, "air_sqrt", math.sqrt(enpl or 0))
        add(cells, "cargo", cargo or 0); add(cells, "cargo_sqrt", math.sqrt(cargo or 0)); nair += 1

    # 2. ports at hand-placed terminal points; p_port weight per port as in the county file (half sqrt tons, half sqrt TEUs)
    st_tons = sum(math.sqrt(t) for _, _, t, _ in det["ports"]); st_teu = sum(math.sqrt(e) for *_, e in det["ports"])
    pts_of = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(HERE, "infrastructure_ports.csv"))):
        pts_of[(r["port"], r["county_fips"])].append((float(r["lat"]), float(r["lon"])))
    nport, unport = 0, []
    for name, cs, tons, teu in det["ports"]:
        for c in cs:
            if c not in pieces:
                continue
            k = 1.0 / len(cs); pts = pts_of.get((name, c))
            if pts:
                cells = [(*place(lat, lon, c), 1.0 / len(pts)) for lat, lon in pts]
            else:
                cells = [(p, None, 1.0 / len(pieces[c])) for p in pieces[c]]; unport.append(name)
            add(cells, "tons", tons * k); add(cells, "teu", teu * k)
            add(cells, "port_w", k * (math.sqrt(tons) / st_tons + (math.sqrt(teu) / st_teu if st_teu else 0))); nport += 1

    # 3. generating capacity: EIA-860 2025 operable generators without storage, at the plant coordinates
    plant = {}
    for r in xlsx_rows(zmember(bx.fetch(EIA860), r"2___Plant_Y2025\.xlsx$"), "Plant", "Plant Code"):
        if r.get("Plant Code") is not None:
            plant[int(r["Plant Code"])] = (r.get("Latitude"), r.get("Longitude"), r.get("State"), r.get("County"))
    cap = collections.Counter()
    for r in xlsx_rows(zmember(bx.fetch(EIA860), r"3_1_Generator_Y2025\.xlsx$"), "Operable", "Plant Code"):
        if r.get("Plant Code") is not None and str(r.get("Prime Mover") or "").strip() not in STORAGE:
            cap[int(r["Plant Code"])] += num(r.get("Nameplate Capacity (MW)"))
    # a plant's county: the piece containing its point, if any (plants on a county line keep their point)
    nplant = 0
    for pid, mw in cap.items():
        lat, lon = plant.get(pid, (None, None, None, None))[:2]
        if mw <= 0 or lat in (None, "") or lon in (None, ""):
            continue
        pt = Point(float(lon), float(lat)); hit = [P[k] for k in tree.query(pt) if P[k][2].covers(pt)]
        if hit:
            p, s = place(lat, lon, hit[0][1]); add([(p, s, 1.0)], "mw", mw); add([(p, s, 1.0)], "mw_sqrt", math.sqrt(mw))
            nplant += 1

    # 4. tract sources: ACS B08301_010 transit commuters, B25001 housing units, 2020 land area
    tracts = {t for t, p in t_unit.items() if p in pcounty}
    for t, v in bk.acs_table("B08301", tracts).items():
        add([(t_unit[t], t_sa.get(t), 1.0)], "transit", v.get("B08301_010") or 0.0)
    for t, v in bk.acs_table("B25001", tracts).items():
        add([(t_unit[t], t_sa.get(t), 1.0)], "hu", v.get("B25001_001") or 0.0)
    land = {}
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            if r["GEOID_TRACT_20"] in tracts:
                land[r["GEOID_TRACT_20"]] = float(r["AREALAND_TRACT_20"] or 0)
    for t, v in land.items():
        add([(t_unit[t], t_sa.get(t), 1.0)], "land", v)

    # 5. QCEW 2025 jobs by piece (subareas by the subarea keys)
    q = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        if r["emplvl"] not in ("", None):
            q[r["piece_id"]][r["naics_sector"]] = float(r["emplvl"])
    sp.fill_qcew(q, a.pillars)
    qall = {r["unit_id"]: float(r["emplvl"]) for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv")))
            if r["level"] == "total" and r["emplvl"] not in ("", None)}
    SUBKEY = {"21": "jobs_21", "31-33": "jobs_31-33", "42": "jobs_private_42", "48-49": "jobs_48-49"}
    for p in pcounty:
        raw[p]["q4849"] = q[p].get("48-49", 0.0); raw[p]["qall"] = qall.get(p, 0.0); raw[p]["pop"] = pop25[p]
        for j, s in enumerate(sub_of_piece.get(p, [])):
            ky = lambda k: (sk.get(k) or sk["u_pop"]).get(p)
            for sec in GOODS:
                kv = ky(SUBKEY[sec]); raw[s]["goods"] += q[p].get(sec, 0.0) * (kv[j] if kv else 0.0)
            for src, v, k in (("q4849", raw[p]["q4849"], "jobs_48-49"), ("qall", raw[p]["qall"], "u_jobs"), ("pop", pop25[p], "u_pop")):
                kv = ky(k); raw[s][src] = v * (kv[j] if kv else 0.0)
        raw[p]["goods"] = sum(q[p].get(sec, 0.0) for sec in GOODS)

    keys = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        if r["key_id"] in ("jobs_48-49", "jobs_31-33", "jobs_total", "jobs_22"):
            keys[r["key_id"]][r["piece_id"]] = float(r["share"])
    FBK = {"goods": "jobs_31-33", "q4849": "jobs_48-49", "qall": "jobs_total", "mw": "jobs_22", "mw_sqrt": "jobs_22",
           "enpl": "jobs_48-49", "air_sqrt": "jobs_48-49", "cargo": "jobs_48-49", "cargo_sqrt": "jobs_48-49",
           "tons": "jobs_48-49", "teu": "jobs_48-49", "port_w": "jobs_48-49"}
    SRC = {"p_air": "air_sqrt", "enpl": "enpl", "p_cargo": "cargo_sqrt", "cargo_lbs": "cargo", "p_frt": "goods",
           "frt_ktons": "goods", "frt_val": "goods", "p_port": "port_w", "port_tons": "tons", "port_teu": "teu",
           "p_log": "q4849", "logjobs": "q4849", "fill": "q4849", "p_transit": "transit", "upt": "transit",
           "pmt": "transit", "mw": "mw", "bbhh": "hu", "hh": "hu", "m5g": "land", "area": "land", "pop": "pop",
           "jobs": "qall", "dig_bb": "hu", "dig_mw": "mw_sqrt"}
    DIG_BB = W["dig"] * 1000 * 0.5 / T["bbhh"]   # broadband half of p_dig per served unit
    assert set(fields) == (set(SRC) - {"dig_bb", "dig_mw"}) | {"pts", "p_dig", "alloc"}
    PTS = [f for f in fields if f.startswith("p_")]
    rows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        c = u["county_fips"]
        if c in ic["rows"] and c not in split:
            rows[u["unit_id"]] = ic["rows"][c]

    def shares(areas, src, wts, use_keys):
        vs = [raw[x][src] for x in areas]; t = sum(vs)
        if t > 0:
            return [v / t for v in vs], None
        if use_keys and src in FBK:
            kv = [keys[FBK[src]].get(x) for x in areas]
            if None not in kv and sum(kv) > 0:
                return [v / sum(kv) for v in kv], "key"
        t = sum(wts)
        return ([w / t for w in wts] if t else [1.0 / len(areas)] * len(areas)), "pop"

    def build(row, areas, wts, tag):
        val = dict(zip(fields, row)); bb = min(val["bbhh"] * DIG_BB, val["p_dig"])
        val["dig_bb"], val["dig_mw"] = bb, val["p_dig"] - bb
        out = {x: collections.defaultdict(float) for x in areas}
        for f, src in SRC.items():
            v = val[f]
            if v:
                sh, how = shares(areas, src, wts, tag is not None)
                if how and tag:
                    fb[f"{f}<-{how}"] += 1
                for x, w in zip(areas, sh):
                    out[x][f] = v * w
        res = {}
        for x in areas:
            o = out[x]; o["p_dig"] = o["dig_bb"] + o["dig_mw"]; o["alloc"] = o["p_frt"] + o["p_transit"]
            o["pts"] = sum(o[k] for k in PTS); res[x] = [o[f] for f in fields]
        return res
    rnd = lambda o: [round(x, 6 if abs(x) >= 1 else 10) for x in o]
    for c, ps in split.items():
        if c in ic["rows"]:
            for p, o in build(ic["rows"][c], ps, [pop25[p] for p in ps], c).items():
                rows[p] = rnd(o)
    for p, ss in sub_of_piece.items():
        if p in rows and ss:
            for s, o in build(rows[p], ss, [raw[s]["pop"] for s in ss], None).items():
                srows[s] = rnd(o)
    worst = max(abs(sum(rows[p][i] for p in ps) - ic["rows"][c][i]) / abs(ic["rows"][c][i])
                for c, ps in split.items() if c in ic["rows"] for i in range(len(fields)) if ic["rows"][c][i])
    res = {"pillar": "infrastructure", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; "
           "pieces of the split counties and their subareas from airports, ports and plants placed, QCEW jobs and ACS tracts",
           "fields": fields, "field_labels": ic.get("field_labels", {}), "weights": W,
           "method": {f: SRC.get(f, {"p_dig": "dig_bb + dig_mw", "alloc": "p_frt + p_transit"}.get(f, "sum of the component points"))
                      for f in fields}, "totals": T, "rows": rows, "subareas": srows}
    p = os.path.join(HERE, "infrastructure_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"infrastructure_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest "
          f"piece-sum gap {worst:.1e}; airports in county pieces {nair} (no FAA point: {unair or 'none'}), port entries {nport} "
          f"(no points: {unport or 'none'}), plants {nplant:,}; fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
