"""Housing & Demographics on atlas units (docs/specs/layers.md, Pillars on atlas units).

The second pillar rebuilt on atlas units (Context layer: who lives where, how fast places grow, what housing costs).
Whole-county units keep the county's published row (data/pillars/housing/counties.json). The pieces of the 55 split
counties take each county value x the piece's share of the county, from the source that measures the field:
  ACS counts (exact tract sums; the county's ACS figure is the sum of its tracts)
    acs_pop, u18, a65p, fb, fb_u, hisp, wnh, bnh, anh, onh, pov_u, pov, hh, own, burd, burd_u   regions/atlas/components_units.csv
    a2544 (B01001), rent (B25003), hu (B25001), vac (B25002)                                    ACS 2020-2024 tract tables
  population
    pop25 the sub-county 2025 estimates; pop20 the tracts' April 2020 estimates base (regions/pieces/tract_pop2025.csv);
    pop24 the piece's share moved from its 2020 share toward its 2025 share in proportion to the time elapsed
  components of change, April 2020 to June 2025 (no sub-county source; estimated so that each piece's accounts close)
    births by women aged 15-44 (B01001); deaths by residents 65+; net international migration by foreign-born residents
    who entered in 2010 or later (B05005); net domestic migration = the piece's population change less its natural
    increase and international migration, with the county's remainder (the Census Bureau's residual) shared by population
  building permits 2025: homes built in 2020 or later (B25034, all units; B25127 single-family and 5+ units)
  house prices: FHFA's annual ZIP5 index (developmental, all transactions), each ZIP spread over its ZCTA's tracts by
    owner homes x land share; a piece's change is the owner-weighted mean of its ZIPs' changes, shifted so that the
    county's owner-weighted mean equals its published county change (hpi_w5 2020-25, hpi_w1 2024-25; hpi_n owner homes)
  medians (not additive): pieces from summed tract brackets (age B01001, gross rent B25063) and from the atlas
    indicators (household income, home value; regions/atlas/indicators_units.csv)
Also writes medians for the atlas levels: atlas units (whole counties: published), districts and subregions (summed
brackets and the atlas indicators), metro areas (the published CBSA medians, data/pillars/housing/levels.json).
Pieces add up exactly to their county in every additive field. Puerto Rico is left out, as in the county file.
Writes housing_units.json next to this script (published as data/pillars/housing/units.json).
usage: python3 build_housing_units.py --cache DIR --pillars DIR
"""
import argparse, collections, csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys")); sys.path.insert(0, os.path.join(R, "atlas"))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402

FHFA_ZIP = "https://www.fhfa.gov/hpi/download/annual/hpi_at_zip5.xlsx"
AGE_EDGES = [0, 5, 10, 15, 18, 20, 21, 22, 25, 30, 35, 40, 45, 50, 55, 60, 62, 65, 67, 70, 75, 80, 85, None]
RENT_EDGES = [0, 100, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 650, 700, 750, 800, 900, 1000, 1250, 1500, 2000, 2500,
              3000, 3500, None]
T24 = 4.25 / 5.25   # July 2024 is 4.25 of the 5.25 years from April 2020 to July 2025


def median_from(counts, edges):
    tot = sum(counts)
    if not tot:
        return None
    half, cum = tot / 2, 0.0
    for i, n in enumerate(counts):
        if cum + n >= half and n:
            lo, hi = edges[i], edges[i + 1]
            return lo if hi is None else lo + (half - cum) / n * (hi - lo)
        cum += n
    return None


def fhfa_changes():
    """{zip5: (change 2020-25, change 2024-25)} as fractions, from FHFA's annual ZIP5 index."""
    import openpyxl
    ws = openpyxl.load_workbook(bx.fetch(FHFA_ZIP), read_only=True).active
    idx = collections.defaultdict(dict)
    for r in ws.iter_rows(values_only=True):
        if r and isinstance(r[1], int) and r[1] in (2020, 2024, 2025) and isinstance(r[3], (int, float)):
            idx[str(r[0]).zfill(5)][r[1]] = float(r[3])
    return {z: (v[2025] / v[2020] - 1 if 2020 in v and 2025 in v else None, v[2025] / v[2024] - 1 if 2024 in v and 2025 in v else None)
            for z, v in idx.items() if 2025 in v}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--levels-only", action="store_true", help="recompute only the district, subregion and metro medians of the existing housing_units.json")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    H = json.load(open(os.path.join(a.pillars, "housing", "counties.json")))
    L = json.load(open(os.path.join(a.pillars, "housing", "levels.json")))
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"}
    unit_of = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))
               if r["unit_id"] in units}
    xw = {r["unit_id"]: r for r in csv.DictReader(open(os.path.join(R, "metros", "crosswalk_unit_metro.csv")))}
    comp = {r["unit_id"]: r for r in csv.DictReader(open(os.path.join(R, "atlas", "components_units.csv")))}
    ind = {lvl: {r[k]: r for r in csv.DictReader(open(os.path.join(R, "atlas", f"indicators_{lvl}.csv")))}
           for lvl, k in (("units", "unit_id"), ("districts", "district_id"), ("subregions", "subregion_id"))}
    pieces = collections.defaultdict(list)
    for k, u in units.items():
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(k)
    split = {c: sorted(ps) for c, ps in pieces.items() if len(ps) > 1}
    piece_ids = {p for ps in split.values() for p in ps}
    # tracts read from ACS: every tract of a unit in the 58 metro areas (district and subregion medians) and of the pieces
    need = {g for g, k in unit_of.items() if k in xw or k in piece_ids}

    tab = {t: bk.acs_table(t, need) for t in ("B01001", "B25001", "B25002", "B25003", "B25034", "B25127", "B05005", "B25063")}
    def tsum(t, vs, keyf):
        out = collections.Counter()
        for g, d in tab[t].items():
            k = keyf(g)
            if k is None:
                continue
            out[k] += sum(d.get(f"{t}_{v:03d}") or 0 for v in vs)
        return out
    U = lambda g: unit_of.get(g)
    acs = {
        "a2544": tsum("B01001", [11, 12, 13, 14, 35, 36, 37, 38], U),
        "w1544": tsum("B01001", [30, 31, 32, 33, 34, 35, 36, 37, 38], U),
        "rent": tsum("B25003", [3], U), "hu": tsum("B25001", [1], U), "vac": tsum("B25002", [3], U),
        "built20": tsum("B25034", [2], U), "built20_1": tsum("B25127", [4, 47], U), "built20_5": tsum("B25127", [6, 7, 8, 49, 50, 51], U),
        "recent_fb": tsum("B05005", [4], U),
    }
    age_b = [tsum("B01001", [3 + i, 27 + i], U) for i in range(23)]            # 23 age brackets, both sexes
    rent_b = [tsum("B25063", [3 + i], U) for i in range(24)]                    # 24 cash-rent brackets
    f = lambda k, c: float(comp[k][c]) if comp.get(k) and comp[k][c] not in ("", None) else 0.0
    onh = lambda k: max(0.0, f(k, "acs_hisp_base") - sum(f(k, c) for c in ("acs_hispanic", "acs_nh_white", "acs_nh_black", "acs_nh_asian")))
    tre = {r["tract_geoid"]: float(r["est_base2020"]) for r in csv.DictReader(open(os.path.join(R, "pieces", "tract_pop2025.csv")))}
    base20 = collections.Counter()
    for g, v in tre.items():
        if g in unit_of:
            base20[unit_of[g]] += v
    COMPF = {"acs_pop": "acs_pop", "u18": "acs_under18", "a65p": "acs_65plus", "fb": "acs_foreign_born", "fb_u": "acs_nativity_base",
             "hisp": "acs_hispanic", "wnh": "acs_nh_white", "bnh": "acs_nh_black", "anh": "acs_nh_asian", "pov_u": "acs_pov_base",
             "pov": "acs_poverty", "hh": "acs_households", "own": "acs_owner_occ", "burd": "acs_rent_burdened", "burd_u": "acs_renters_computed"}
    # ACS coverage: the 2024 tract file has no rows for 14 of Suffolk County's 2020 tracts (76,505 residents in 2020), though
    # its county figures include them; a piece's ACS sums are scaled by its 2020 population over that of its tracts with ACS
    pop20t = {r["tract_geoid"]: int(r["pop2020"]) for r in csv.DictReader(open(os.path.join(R, "pieces", "tract_pop2025.csv")))}
    have, tot20 = collections.Counter(), collections.Counter()
    for g, k in unit_of.items():
        if k in piece_ids:
            tot20[k] += pop20t.get(g, 0)
            if g in tab["B01001"]:
                have[k] += pop20t.get(g, 0)
    cover = {k: tot20[k] / have[k] if have[k] else 1.0 for k in piece_ids}
    adjusted = sorted(k for k, v in cover.items() if v > 1.0001)
    def piece_val(src, p):
        if src == "pop25":
            return float(units[p]["pop2025_est"])
        if src == "pop20":
            return base20[p]
        if src in COMPF.values():
            return f(p, src) * cover.get(p, 1.0)
        if src == "onh":
            return onh(p) * cover.get(p, 1.0)
        return float(acs[src].get(p, 0.0)) * cover.get(p, 1.0)
    SRC = {"pop20": "pop20", "pop25": "pop25", "births": "w1544", "deaths": "acs_65plus", "intmig": "recent_fb", "a2544": "a2544",
           "onh": "onh", "rent": "rent", "hu": "hu", "vac": "vac", "permits": "built20", "permits1": "built20_1", "permits5": "built20_5",
           "hpi_n": "acs_owner_occ"}
    SRC.update(COMPF)
    fields = H["fields"]; ix = {k: i for i, k in enumerate(fields)}
    def shares(c, src):
        ps = split[c]; vs = [piece_val(src, p) for p in ps]; t = sum(vs)
        if t <= 0:
            vs = [piece_val("pop25", p) for p in ps]; t = sum(vs)
        return [v / t for v in vs]

    # FHFA ZIP changes -> tracts (owner homes x land share of the tract in the ZCTA) -> pieces
    chg = fhfa_changes()
    owners_t = {g: (d.get("B25003_002") or 0) for g, d in tab["B25003"].items()}
    zp = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])   # piece -> [w5 weight, w5 sum, w1 weight, w1 sum]
    tland, parts = {}, []
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh, delimiter="|"):
            z, g = row["GEOID_ZCTA5_20"], row["GEOID_TRACT_20"]
            if z and g and unit_of.get(g) in piece_ids:
                tland[g] = float(row["AREALAND_TRACT_20"] or 0); parts.append((z, g, float(row["AREALAND_PART"] or 0)))
    zip_cov = collections.Counter()
    for z, g, part in parts:
        w = owners_t.get(g, 0) * (part / tland[g] if tland[g] else 0); p = unit_of[g]
        c5, c1 = chg.get(z, (None, None))
        if c5 is not None:
            zp[p][0] += w; zp[p][1] += w * c5; zip_cov[p] += w
        if c1 is not None:
            zp[p][2] += w; zp[p][3] += w * c1

    rows, notes = {}, collections.Counter()
    for k, u in units.items():
        if u["county_fips"] in H["rows"] and u["county_fips"] not in split:
            rows[k] = H["rows"][u["county_fips"]]
    for c, ps in split.items():
        row = H["rows"][c]; out = [[None] * len(fields) for _ in ps]
        for fld in fields:
            i = ix[fld]
            if fld in SRC:
                sh = shares(c, SRC[fld])
                for j in range(len(ps)):
                    out[j][i] = None if row[i] is None else row[i] * sh[j]
        # pop24: shares moved from the 2020 base toward 2025 by the time elapsed
        s20, s25 = shares(c, "pop20"), shares(c, "pop25")
        for j in range(len(ps)):
            out[j][ix["pop24"]] = row[ix["pop24"]] * (s20[j] + (s25[j] - s20[j]) * T24)
        # domestic migration: each piece's accounts close; the county's remainder (residual) shared by population
        raw = [out[j][ix["pop25"]] - out[j][ix["pop20"]] - out[j][ix["births"]] + out[j][ix["deaths"]] - out[j][ix["intmig"]] for j in range(len(ps))]
        rem = row[ix["dommig"]] - sum(raw)
        for j in range(len(ps)):
            out[j][ix["dommig"]] = raw[j] + rem * s25[j]
        # house prices: piece changes from ZIPs, shifted to the county's published change; owner homes as hpi_n
        n_c = row[ix["hpi_n"]] or 0
        for wf, wi, si in (("hpi_w5", 0, 1), ("hpi_w1", 2, 3)):
            if not n_c:
                for j in range(len(ps)):
                    out[j][ix[wf]] = 0.0
                continue
            C = row[ix[wf]] / n_c
            own = [out[j][ix["hpi_n"]] for j in range(len(ps))]
            loc = [zp[p][si] / zp[p][wi] if zp[p][wi] > 0 else None for p in ps]
            if any(x is None for x in loc):
                notes[f"{wf} county change (no ZIP index)"] += 1; loc = [C if x is None else x for x in loc]
            shift = C - sum(o * x for o, x in zip(own, loc)) / sum(own)
            for j in range(len(ps)):
                out[j][ix[wf]] = (loc[j] + shift) * own[j]
        # medians
        for j, p in enumerate(ps):
            ri = ind["units"].get(p, {})
            out[j][ix["med_age"]] = round(median_from([b[p] for b in age_b], AGE_EDGES), 1) if sum(b[p] for b in age_b) else None
            out[j][ix["med_rent"]] = round(median_from([b[p] for b in rent_b], RENT_EDGES)) if sum(b[p] for b in rent_b) else None
            out[j][ix["med_inc"]] = float(ri["median_hh_income"]) if ri.get("median_hh_income") else None
            out[j][ix["med_val"]] = float(ri["median_home_value"]) if ri.get("median_home_value") else None
        for j, p in enumerate(ps):
            rows[p] = [None if v is None else round(v, 4) for v in out[j]]

    # medians for the atlas levels
    mi = [ix[m] for m in L["fields"]]
    levels = {"unit": {k: [r[i] for i in mi] for k, r in rows.items()}, "district": {}, "subregion": {}, "metro": {}}
    new_units = []
    if a.levels_only:   # the published unit medians (with any later fixes) stand
        levels["unit"] = json.load(open(os.path.join(HERE, "housing_units.json")))["levels"]["unit"]
        # units new since the published file (pieces release 2.0 re-cut): their medians from brackets and the indicators
        for p in units:
            if p not in levels["unit"]:
                ri = ind["units"].get(p, {})
                levels["unit"][p] = [round(median_from([b[p] for b in age_b], AGE_EDGES), 1) if sum(b[p] for b in age_b) else None,
                                     float(ri["median_hh_income"]) if ri.get("median_hh_income") else None,
                                     float(ri["median_home_value"]) if ri.get("median_home_value") else None,
                                     round(median_from([b[p] for b in rent_b], RENT_EDGES)) if sum(b[p] for b in rent_b) else None]
                new_units.append(p)
    # members with weights: a unit split between districts (geography release 1.8) adds its age and rent brackets to
    # each by its part's share of residents (income and home value medians come from the atlas indicators, built by subarea)
    mem = {"district": collections.defaultdict(list), "subregion": collections.defaultdict(list), "metro": collections.defaultdict(list)}
    xsp = os.path.join(R, "metros", "crosswalk_subarea_metro.csv")
    parts = collections.defaultdict(lambda: collections.defaultdict(float))
    xcp = os.path.join(R, "metros", "crosswalk_community_metro.csv")   # release 1.9: by community areas where drawn from them
    xc = list(csv.DictReader(open(xcp))) if os.path.exists(xcp) else []
    split_u = {k for k, r in xw.items() if r.get("split") == "True"}
    for r in xc:
        if r["unit_id"] in split_u:
            parts[r["unit_id"]][(r["district_id"], r["subregion_id"])] += float(r["pop2025"])
    xcu = {x["unit_id"] for x in xc}
    for r in (csv.DictReader(open(xsp)) if os.path.exists(xsp) else []):
        if r["unit_id"] not in xcu:
            parts[r["unit_id"]][(r["district_id"], r["subregion_id"])] += float(r["pop2025"])
    for k, r in xw.items():
        if k not in units:
            continue
        mem["metro"][r["cbsa"]].append((k, 1.0))
        P = parts.get(k) or {(r["district_id"], r["subregion_id"]): 1.0}
        t = sum(P.values())
        for (d, sb), v in P.items():
            mem["district"][d].append((k, v / t))
            if sb:
                mem["subregion"][sb].append((k, v / t))
    for lv, il in (("district", "districts"), ("subregion", "subregions")):
        for a_, ms in mem[lv].items():
            if len(ms) == 1 and ms[0][1] == 1.0:
                levels[lv][a_] = levels["unit"][ms[0][0]]; continue
            ri = ind[il].get(a_, {})
            levels[lv][a_] = [round(median_from([sum(b[m] * w for m, w in ms) for b in age_b], AGE_EDGES), 1),
                              float(ri["median_hh_income"]) if ri.get("median_hh_income") else None,
                              float(ri["median_home_value"]) if ri.get("median_home_value") else None,
                              round(median_from([sum(b[m] * w for m, w in ms) for b in rent_b], RENT_EDGES))]
    for cb in mem["metro"]:
        levels["metro"][cb] = L["cbsa"].get(cb)
    if a.levels_only:   # geography change (e.g. release 1.8 districts): only the level medians of the published file
        p = os.path.join(HERE, "housing_units.json"); cur = json.load(open(p))
        cur["levels"] = {"fields": L["fields"], **levels}
        for p in new_units:   # the new units' rows carry the same medians
            if p in cur["rows"]:
                for m, v in zip(L["fields"], levels["unit"][p]):
                    cur["rows"][p][cur["fields"].index(m)] = v
        json.dump(cur, open(p, "w"), separators=(",", ":"))
        print("housing_units.json: level medians only: " + ", ".join(f"{k} {len(v)}" for k, v in levels.items())); return

    # checks: pieces add up to their county in every additive field; ACS tract sums against the county ACS figures
    worst, acs_gap = 0.0, 0.0
    for c, ps in split.items():
        for fld in H["additive"]:
            i = ix[fld]; cv = H["rows"][c][i]
            if cv:
                worst = max(worst, abs(sum(rows[p][i] for p in ps) - cv) / abs(cv))
        for fld in ("a2544", "rent", "hu", "vac"):
            cv = H["rows"][c][ix[fld]]
            if cv:
                acs_gap = max(acs_gap, abs(sum(acs[fld].get(p, 0) * cover.get(p, 1.0) for p in ps) - cv) / cv)
    out = {"pillar": "housing", "version": "2.0 (atlas units)", "kind": "context",
           "unit": "atlas unit: whole counties as published; pieces of the 55 split counties by the source of each field",
           "fields": fields, "additive": H["additive"], "field_labels": H.get("field_labels", {}),
           "method": {fld: SRC.get(fld, {"pop24": "pop20 -> pop25 shares by time", "dommig": "accounts closed, residual by population",
                                         "hpi_w5": "FHFA ZIP5 2020-25, shifted to the county", "hpi_w1": "FHFA ZIP5 2024-25, shifted to the county",
                                         "med_age": "B01001 brackets", "med_rent": "B25063 brackets", "med_inc": "B19001 brackets (atlas indicators)",
                                         "med_val": "B25075 brackets (atlas indicators)"}.get(fld)) for fld in fields},
           "rows": rows, "levels": {"fields": L["fields"], **levels}}
    p = os.path.join(HERE, "housing_units.json")
    json.dump(out, open(p, "w"), separators=(",", ":"))
    print(f"housing_units.json: {len(rows):,} units ({len(piece_ids)} pieces of {len(split)} split counties), {len(fields)} fields; "
          f"{os.path.getsize(p) / 1e3:.0f} KB; largest piece-sum gap {worst:.1e}; ACS tract sums vs county figures, largest gap {acs_gap:.1e}; "
          f"ACS coverage-adjusted pieces {adjusted}; FHFA ZIP indexes {len(chg):,}; notes {dict(notes) or 'none'}; level medians: " + ", ".join(f"{k} {len(v)}" for k, v in levels.items()))


if __name__ == "__main__":
    main()
