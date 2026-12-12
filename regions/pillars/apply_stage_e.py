"""Stage E of the outcomes and pillar additions (docs/specs/outcomes-pillars-additions.md): the power pipeline, added in
place to Energy & Resources (4.2 -> 4.3) as context fields. Points and weights do not change: the pipeline is described,
not scored (the pillar's clean-energy build-out component already scores what is in service or under construction).

Fields (MW of nameplate capacity, additive), from EIA-860M "Inventory of Planned Generators" (October 2026 file, 50 states
and DC; the Puerto Rico sheets are left out), each generator placed at its plant's coordinates:
  pl_mw            all planned generators (statuses P, L, T, U, V, TS, OT)
  pl_sun, pl_wnd, pl_bat, pl_gas, pl_nuc, pl_oth   by energy source: solar (SUN), wind (WND), battery storage (MWH),
                   natural gas (NG), nuclear (NUC), everything else (hydro, oil, geothermal, biomass, hydrogen ...)
  pl_bld           under construction or built and not yet operating (U, V, TS)
  pl_e28           planned to start operating by the end of 2028
  rt_mw            operating generators with a planned retirement date (the "Operating" sheet), placed the same way
Atlas units and subareas take the generators inside their shapes (the nearest unit of the plant's state when a point lies
just outside, as for airports; the three offshore wind farms at their landfall, LANDFALL; any other point far offshore goes to the county EIA lists, else the nearest unit); counties are the sums of their units. Data centres have no public source: the pipeline is
shown as power, not as facilities. Berkeley Lab's interconnection queues (emp.lbl.gov) are not reachable from the build.
Leaves a file that already has the new version as it is. Run after build_extraction.py.
usage: python3 apply_stage_e.py --cache DIR
"""
import argparse, collections, csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402
from build_extraction import USPS  # noqa: E402

VERSION = ("4.2", "4.3")
EIA860M = "https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx"
NEW = ["pl_mw", "pl_sun", "pl_wnd", "pl_bat", "pl_gas", "pl_nuc", "pl_oth", "pl_bld", "pl_e28", "rt_mw"]
LABELS = {"pl_mw": "Planned generating capacity, MW (EIA-860M, October 2026: all planned generators)",
          "pl_sun": "Planned solar, MW", "pl_wnd": "Planned wind, MW", "pl_bat": "Planned battery storage, MW",
          "pl_gas": "Planned natural gas, MW", "pl_nuc": "Planned nuclear, MW", "pl_oth": "Planned other sources, MW",
          "pl_bld": "Planned capacity under construction or built, not yet operating (U, V, TS), MW",
          "pl_e28": "Planned capacity due in operation by the end of 2028, MW",
          "rt_mw": "Operating capacity with a planned retirement date, MW (EIA-860M, October 2026)"}
# offshore wind farms at their landfall (the export cable's shore station), placed by hand like the port terminals
LANDFALL = {"64550": (-75.962, 36.776),   # Coastal Virginia Offshore Wind: Camp Pendleton, Virginia Beach
            "68443": (-74.016, 40.651),   # Empire Wind 1: South Brooklyn Marine Terminal, Sunset Park
            "67435": (-72.858, 40.735)}   # Sunrise Wind: Smith Point, Brookhaven
SRC = {"SUN": "pl_sun", "WND": "pl_wnd", "MWH": "pl_bat", "NG": "pl_gas", "NUC": "pl_nuc"}


def rows(path, sheet):
    import openpyxl
    ws = openpyxl.load_workbook(path, read_only=True)[sheet]; head = None
    for r in ws.iter_rows(values_only=True):
        if head is None:
            if r and "Plant ID" in r:
                head = [str(x).strip() if x is not None else "" for x in r]
            continue
        d = dict(zip(head, r))
        if d.get("Plant ID") not in (None, ""):
            yield d


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    cp, up = os.path.join(HERE, "regroup", "energy_counties.json"), os.path.join(HERE, "regroup", "energy_units.json")
    cf, uf = json.load(open(cp)), json.load(open(up))
    if cf["version"] == VERSION[1]:
        print(f"Energy & Resources already v{VERSION[1]}: left as it is"); return
    assert cf["version"] == VERSION[0], cf["version"]
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"}
    P = [(f["properties"]["unit_id"], shape(f["geometry"])) for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]
         if f["properties"]["unit_id"] in units]
    tree = STRtree([g for _, g in P])
    SA = collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))

    def place(lon, lat, st, county=""):
        pt = Point(lon, lat)
        hit = [P[k][0] for k in tree.query(pt) if P[k][1].covers(pt)]
        if hit:
            u = hit[0]
        else:
            cand = [(u, g) for u, g in P if units[u]["state_fips"] == st]
            if not cand:
                return None, None
            u, g = min(cand, key=lambda x: x[1].distance(pt))
            if g.distance(pt) > 0.5:   # offshore (wind farms): the county EIA lists, else the nearest unit of the state (the landfall)
                cn = county.lower().replace(" county", "").strip()
                inc = [(v, h) for v, h in cand if cn and units[v]["county"].lower().replace(" county", "").strip() == cn]
                if inc:
                    u = min(inc, key=lambda x: x[1].distance(pt))[0]
                offshore.append((u, round(g.distance(pt), 2)))
        sh = [s for s, g in SA.get(u, []) if g.covers(pt)]
        s = sh[0] if sh else (min(SA[u], key=lambda t: t[1].distance(pt))[0] if SA.get(u) else None)
        return u, s
    x = bx.fetch(EIA860M)
    acc = collections.defaultdict(lambda: dict.fromkeys(NEW, 0.0)); out = collections.Counter(); stat = collections.Counter()
    pts = {}; offshore = []

    def add(r, vals):
        st = USPS.get(str(r.get("Plant State") or "").strip())
        lat, lon = num(r.get("Latitude")), num(r.get("Longitude"))
        if str(r["Plant ID"]) in LANDFALL:
            lon, lat = LANDFALL[str(r["Plant ID"])]
        if not st or not (lat or lon):
            out["MW without a state or coordinates"] += vals.get("pl_mw", vals.get("rt_mw", 0)); return
        key = (r["Plant ID"], st)
        if key not in pts:
            pts[key] = place(lon, lat, st, str(r.get("County") or ""))
        u, s = pts[key]
        if not u:
            out["MW outside the atlas"] += vals.get("pl_mw", vals.get("rt_mw", 0)); return
        for k, v in vals.items():
            acc[u][k] += v
            if s:
                acc["SA:" + s][k] += v
    for r in rows(x, "Planned"):
        mw = num(r.get("Nameplate Capacity (MW)")); code = str(r.get("Status") or "")
        code = code[1:code.index(")")] if code.startswith("(") else code
        stat[code] += mw
        v = {"pl_mw": mw, SRC.get(str(r.get("Energy Source Code") or "").strip(), "pl_oth"): mw}
        if code in ("U", "V", "TS"):
            v["pl_bld"] = mw
        if num(r.get("Planned Operation Year")) and num(r.get("Planned Operation Year")) <= 2028:
            v["pl_e28"] = mw
        add(r, v)
    for r in rows(x, "Operating"):
        if num(r.get("Planned Retirement Year")) > 0:
            add(r, {"rt_mw": num(r.get("Nameplate Capacity (MW)"))})

    # append to the unit rows, subareas and counties (sums of units)
    F0 = uf["fields"]; assert not set(NEW) & set(F0)
    rnd = lambda v: round(v, 1)
    for u, row in uf["rows"].items():
        row.extend(rnd(acc[u][k]) if u in acc else 0.0 for k in NEW)
    for s, row in uf.get("subareas", {}).items():
        row.extend(rnd(acc["SA:" + s][k]) if ("SA:" + s) in acc else 0.0 for k in NEW)
    cty = collections.defaultdict(lambda: dict.fromkeys(NEW, 0.0))
    for u, v in acc.items():
        if not u.startswith("SA:"):
            for k in NEW:
                cty[units[u]["county_fips"]][k] += v[k]
    miss = [c for c in cty if c not in cf["rows"]]
    assert not miss, miss[:5]
    for c, row in cf["rows"].items():
        row.extend(rnd(cty[c][k]) if c in cty else 0.0 for k in NEW)
    T = {k: sum(v[k] for u, v in acc.items() if not u.startswith("SA:")) for k in NEW}
    note = ("Stage E (2026-12-12, version 4.3): the power pipeline as context fields, not scored: planned generators from "
            "EIA-860M (October 2026; statuses P, L, T, U, V, TS, OT) by energy source, the part under construction or built "
            "(U, V, TS), the part due by the end of 2028, and operating capacity with a planned retirement date, each placed at "
            "its plant's coordinates. Points and weights unchanged.")
    for d in (cf, uf):
        d["version"] = VERSION[1] + (" (atlas units)" if d is uf else ""); d["fields"] = F0 + NEW
        d.setdefault("field_labels", {}).update(LABELS); d["totals"].update({k: round(v, 1) for k, v in T.items()})
        d["notes"] = (d.get("notes", "") + " " + note).strip()
    json.dump(cf, open(cp, "w"), separators=(",", ":")); json.dump(uf, open(up, "w"), separators=(",", ":"))
    print(f"Energy & Resources {VERSION[0]} -> {VERSION[1]}: planned {T['pl_mw'] / 1e3:,.1f} GW (solar {T['pl_sun'] / 1e3:,.1f}, "
          f"storage {T['pl_bat'] / 1e3:,.1f}, gas {T['pl_gas'] / 1e3:,.1f}, wind {T['pl_wnd'] / 1e3:,.1f}, nuclear {T['pl_nuc'] / 1e3:,.1f}); "
          f"under construction {T['pl_bld'] / 1e3:,.1f}; by 2028 {T['pl_e28'] / 1e3:,.1f}; retiring {T['rt_mw'] / 1e3:,.1f} GW; "
          f"{len(pts):,} plants ({len(offshore)} offshore: {offshore}); left out {dict((k, round(v)) for k, v in out.items())}; status MW {dict((k, round(v)) for k, v in stat.items())}")


if __name__ == "__main__":
    main()
