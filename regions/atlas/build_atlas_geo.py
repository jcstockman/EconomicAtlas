"""The atlas geography as one unit across pillars (docs/specs/layers.md, Shared geography).

Every pillar of the Metro Economic Atlas publishes one row per 2023 county (data/pillars/<id>/counties.json). This script
writes data/geo/units.json, which lets any pillar be shown on the atlas geography (atlas units, districts, subregions
and the 58 metro areas) without rebuilding it:
  units        every atlas unit: [unit_id, name, county_fips, state postal, metro (CBSA of the 58, or ""), subregion_id,
               district_id, pop2025]
  districts, subregions, metros   {id: [name, metro, subregion]} for the levels above the units
  parts        {unit_id: [[district_id, subregion_id, [subarea_id or community_id, ...], {key_id: share}], ...]} for the units split between
               districts (release 1.8): the unit's row names the district holding most of its people; at the district and
               subregion levels its values are shared among its parts by the same keys, one level down (community areas,
               two levels down, where a subarea is itself split: release 1.9)
  split        {county_fips: [piece_id, ...]} for the 64 counties with pieces (55 split into several; 9 kept whole as one
               piece, share 1)
  keys         {key_id: {county_fips: [share per piece]}}: how a county figure is shared among its pieces
  key_info     {key_id: [label, basis]}
  sector_keys, class_keys   the keys for Labor's jobs by sector and for each pillar's detail classes
  fields       {pillar: {field: [rule, key_id]}}: rule "key" (share by the key; tier "derived" when the key measures the
               same thing, flagged by "exact"), "sum" (the sum of the pillar's point fields, so pieces add up), or
               "none" (not additive: left blank for pieces)
A whole-county unit takes its county's row unchanged. A piece takes county value x key share, so a county's pieces add
up exactly to the county and every level above adds up from units. These keyed values are interim: each pillar is
rebuilt on atlas units in turn (adopted pillar map), and its own unit values then replace them.

Keys: the adopted allocation keys (regions/keys/keys.csv: LODES workplace jobs and wage-weighted jobs by sector,
government jobs, ZIP Code Business Patterns establishments, ACS residence aggregates) and the atlas's own unit
components (regions/atlas/components_units.csv: 2025 population from the sub-county estimates, land area, ACS counts
summed from tracts, QCEW and BEA as allocated by sector). A key whose county total is zero falls back to population.
Also writes subareas.json next to FILE: subareas {piece_id: [subarea_id, ...]} and skeys {key_id: {piece_id: [share per
subarea]}}, the same keys one level down (regions/keys/keys_subareas.csv, regions/atlas/components_subareas.csv), so a
piece's values can be shared among its subareas (the Metro Viewer's subarea level).
With --mapshaper, also writes units-topo.json next to FILE: the unit shapes outside Puerto Rico (which the pillars do not
cover) as TopoJSON in the form of the atlas's counties-2023.json (object "counties", id = unit id), simplified
topology-aware (6% of vertices kept), so the pillar map draws atlas units with its county code.
usage: python3 build_atlas_geo.py --pillars DIR --out FILE [--mapshaper PATH]   (DIR: the atlas's data/pillars)
"""
import argparse, collections, csv, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")

# unit components used as keys (components_units.csv column, label, basis)
COMP = {
    "u_pop": ("pop2025", "Population 2025 (sub-county estimates)", "residence"),
    "u_land": ("land_sqmi", "Land area", "area"),
    "u_ba": ("acs_bachelors_plus", "Adults 25+ with a bachelor's or higher (ACS)", "residence"),
    "u_pop25": ("acs_pop25", "Adults 25+ (ACS)", "residence"),
    "u_acs_pop": ("acs_pop", "Population (ACS)", "residence"),
    "u_u18": ("acs_under18", "Under 18 (ACS)", "residence"),
    "u_65p": ("acs_65plus", "65 and over (ACS)", "residence"),
    "u_hisp": ("acs_hispanic", "Hispanic (ACS)", "residence"),
    "u_wnh": ("acs_nh_white", "Non-Hispanic White (ACS)", "residence"),
    "u_bnh": ("acs_nh_black", "Non-Hispanic Black (ACS)", "residence"),
    "u_anh": ("acs_nh_asian", "Non-Hispanic Asian (ACS)", "residence"),
    "u_onh": (None, "Non-Hispanic other or multiple (ACS)", "residence"),
    "u_fb": ("acs_foreign_born", "Foreign-born (ACS)", "residence"),
    "u_fb_u": ("acs_nativity_base", "Population, nativity universe (ACS)", "residence"),
    "u_pov": ("acs_poverty", "Below poverty (ACS)", "residence"),
    "u_pov_u": ("acs_pov_base", "Poverty universe (ACS)", "residence"),
    "u_hh": ("acs_households", "Households (ACS)", "residence"),
    "u_own": ("acs_owner_occ", "Owner-occupied units (ACS)", "residence"),
    "u_rent": ("acs_renters_computed", "Renter households with rent burden computed (ACS)", "residence"),
    "u_burd": ("acs_rent_burdened", "Renters paying 30%+ of income (ACS)", "residence"),
    "u_occ": ("acs_occ_units", "Occupied housing units (ACS)", "residence"),
    "u_jobs": ("qcew_jobs", "QCEW jobs 2024, allocated by sector", "work"),
    "u_wages": ("qcew_wages", "QCEW wages 2024, allocated by sector", "work"),
    "u_estabs": ("qcew_estabs", "QCEW establishments 2024, allocated by sector", "work"),
    "u_gdp": ("bea_gdp", "BEA GDP 2024, allocated by industry", "work"),
    "u_rgdp": ("bea_gdp_real", "BEA real GDP 2024, allocated by industry", "work"),
    "u_pi": ("bea_personal_income", "BEA personal income 2024, allocated by component", "residence"),
}
X = "exact"  # the key measures the same thing as the field: pieces are exact sums of tracts (tier derived)
POP, JOBS, WAGES, LAND = "u_pop", "u_jobs", "u_wages", "u_land"
FIELDS = {
    "base": {"gdp": "u_gdp", "pi": "u_pi", "pop": POP, "pop1664": POP, "jobs": JOBS, "ad25": ("u_pop25", X), "jobs19": JOBS,
             "jobs24": JOBS, "jobs25": JOBS, "wages24": WAGES, "wages25": WAGES, "rgdp2019": "u_rgdp", "rgdp2024": "u_rgdp",
             "rgdp2025": "u_rgdp", "pi2019": "u_pi", "pi2025": "u_pi", "pop2025": POP, "rpi2025": "u_pi"},   # BEA 2025 (2026-12-02)
    "labor": {"p_emp": JOBS, "emp": JOBS, "p_wages": WAGES, "wages": WAGES, "p_ba25": ("u_ba", X), "ba25": ("u_ba", X),
              "p_skilled": "wages_total", "skilled": "wages_total", "p_dyn": "jobs_private_total", "dyn_h": "jobs_private_total",
              "dyn_g": "jobs_private_total", "p_hied": "jobs_61", "enr": "jobs_61", "deg": "jobs_61", "hejobs": "jobs_61",
              "online": "jobs_61", "pop1664": POP, "alloc": JOBS, "fill": JOBS},
    "innovation": {"p_inv": "u_ba", "patents": "u_ba", "p_res": "jobs_61", "rd": "jobs_61", "rd_raw": "jobs_61", "nih_np": "jobs_62",
                   "p_tech": "jobs_54", "tech": "jobs_54", "p_form": "est_total", "apps": "est_total", "p_cap": "jobs_54",
                   "formd": "jobs_54", "formd_raw": "jobs_54", "sbir": "jobs_54", "jobs": JOBS, "alloc": JOBS, "fill": JOBS},
    "infrastructure": {"p_air": "jobs_48-49", "enpl": "jobs_48-49", "p_cargo": "jobs_48-49", "cargo_lbs": "jobs_48-49",
                       "p_frt": "jobs_48-49", "frt_ktons": "jobs_48-49", "frt_val": "jobs_48-49", "p_port": "jobs_48-49",
                       "port_tons": "jobs_48-49", "port_teu": "jobs_48-49", "p_log": "jobs_48-49", "logjobs": "jobs_48-49",
                       "p_transit": POP, "upt": POP, "pmt": POP, "p_dig": "u_occ", "mw": "jobs_22", "bbhh": "u_occ", "hh": "u_occ",
                       "m5g": LAND, "area": LAND, "pop": POP, "jobs": JOBS, "alloc": JOBS, "fill": JOBS},
    "tourism": {"p_lodge": "jobs_72", "lodge": "jobs_72", "food": "jobs_72", "arts": "jobs_71", "p_exc": "jobs_72", "exc": "jobs_72",
                "p_home": "u_occ", "home": "u_occ", "p_dest": "jobs_71", "visits": "jobs_71", "parkatt": "jobs_71", "p_out": LAND,
                "outva": LAND, "p_cult": "jobs_71", "musrev": "jobs_71", "seats": "jobs_71", "j711": "jobs_71", "j712": "jobs_71",
                "j713": "jobs_71", "p_crea": "jobs_51", "crea": "jobs_51", "film": "jobs_51", "bcast": "jobs_51", "pub": "jobs_51",
                "artists": "jobs_51", "pop": POP, "jobs": JOBS, "alloc": JOBS, "fill": JOBS},
    "industrial": {"p_mjobs": "jobs_private_31-33", "mjobs": "jobs_private_31-33", "p_mgdp": "wages_private_31-33",
                   "mgdp": "wages_private_31-33", "p_ag": LAND, "ag_rec": LAND, "p_ext": "jobs_21", "minjobs": "jobs_21",
                   "xgdp": "jobs_21", "p_gen": "jobs_22", "gen_mwh": "jobs_22", "p_ref": "jobs_31-33", "ref_bcd": "jobs_31-33",
                   "p_clean": LAND, "clean_mw": LAND, "wind_mw": LAND, "solar_mw": LAND, "batt_mw": LAND, "build_mw": LAND,
                   "pop": POP, "jobs": JOBS, "alloc": JOBS, "fill": JOBS},
    "public": {"p_fed": "jobs_federal", "fedjobs": "jobs_federal", "postal": "jobs_federal", "p_mil": "res_armed_forces",
               "mil": "res_armed_forces", "p_state": "jobs_state", "statejobs": "jobs_state", "localjobs": "jobs_state_local",
               "p_con": "jobs_54", "contracts": "jobs_54", "p_gra": "jobs_61", "grants": "jobs_61", "p_lab": "jobs_54",
               "labrd": "jobs_54", "pop": POP, "jobs": JOBS, "alloc": JOBS, "fill": JOBS},
    "finance": {"p_jobs": "jobs_private_52", "finjobs": "jobs_private_52", "p_dep": "est_52", "dep_capped": "est_52",
                "dep_booked": "est_52", "cu_dep": "est_52", "p_aum": "wages_private_52", "aum": "wages_private_52",
                "p_hq": "wages_private_52", "hq_assets": "wages_private_52", "pop": POP, "jobs": JOBS, "alloc": JOBS, "fill": JOBS},
    "health": {"p_care": "jobs_62", "carejobs": "jobs_62", "p_hosp": "jobs_62", "hospjobs": "jobs_62", "beds": "jobs_62",
               "tbeds": "jobs_62", "majteach": "jobs_62", "p_nih": "jobs_62", "nih": "jobs_62", "p_ls": "jobs_54", "lsjobs": "jobs_54",
               "pharma": "jobs_31-33", "devices": "jobs_31-33", "biotech": "jobs_54", "p_phys": "jobs_62", "phys": "jobs_62",
               "pop": POP, "jobs": JOBS, "alloc": JOBS, "fill": JOBS},
    "housing": {"pop20": POP, "pop24": POP, "pop25": POP, "births": POP, "deaths": POP, "intmig": POP, "dommig": POP,
                "acs_pop": ("u_acs_pop", X), "u18": ("u_u18", X), "a2544": "u_acs_pop", "a65p": ("u_65p", X), "fb": ("u_fb", X),
                "fb_u": ("u_fb_u", X), "hisp": ("u_hisp", X), "wnh": ("u_wnh", X), "bnh": ("u_bnh", X), "anh": ("u_anh", X),
                "onh": ("u_onh", X), "pov_u": ("u_pov_u", X), "pov": ("u_pov", X), "hh": ("u_hh", X), "own": ("u_own", X),
                "rent": "u_occ", "hu": "u_occ", "vac": "u_occ", "burd": ("u_burd", X), "burd_u": ("u_rent", X), "permits": "u_occ",
                "permits1": "u_occ", "permits5": "u_occ", "hpi_w5": "housing_services", "hpi_w1": "housing_services",
                "hpi_n": "housing_services", "med_age": None, "med_inc": None, "med_val": None, "med_rent": None},
    "climate": {"eal": "housing_services", "bval": "housing_services", "risk_w": POP, "sovi_w": POP, "resl_w": POP, "nri_p": POP,
                "nfip": "u_occ", "res_str": "u_occ", "sfha_str": "u_occ", "nfip_sfha": "u_occ", "cl_p": POP, "jul_w": POP,
                "jan_w": POP, "pcp_w": POP, "cdd_w": POP, "hdd_w": POP, "dd_p": POP, "warm_w": POP, "warm_p": POP, "aq_p": POP,
                "aqi_w": POP, "usg_w": POP, "aq_n": LAND, "ghg": "jobs_22", "ghg_pwr": "jobs_22", "ghg_n": LAND, "gen": "jobs_22",
                "gen_ren": "jobs_22", "gen_cf": "jobs_22"},
    "cpi": {"cp": "jobs_55", "hp": "jobs_55", "dp": "jobs_55", "ss": "jobs_total", "co": "jobs_total"},
}
# labor's sector file (sectors.json columns) and the pillars' detail classes, each shared by one key
SECTOR_KEYS = {"99": "jobs_private_total", "GOV": "jobs_state_local"}
CLASS_KEYS = {"innovation": "u_ba", "infrastructure": "jobs_48-49", "tourism": "jobs_71", "industrial": "jobs_private_31-33",
              "public": "jobs_state_local", "finance": "jobs_private_52", "health": "jobs_62"}
EAL_KEY = "housing_services"  # every climate hazard loss (eal_*) is keyed by property value
POSTAL = {"01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL",
          "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY", "22": "LA", "23": "ME",
          "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
          "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI",
          "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI",
          "56": "WY", "72": "PR"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--mapshaper")
    ap.add_argument("--geography-only", metavar="UNITS_JSON", help="refresh only the geography of an existing units.json (units' "
                    "metro, subregion and district, the districts, subregions, metros and split-unit parts), keeping its keys and fields")
    a = ap.parse_args()
    cur = json.load(open(a.geography_only)) if a.geography_only else None
    units = list(csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))))
    xw = {r["unit_id"]: r for r in csv.DictReader(open(os.path.join(R, "metros", "crosswalk_unit_metro.csv")))}
    comp = {r["unit_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "components_units.csv")))}
    split = {}
    for u in units:
        if u["unit_type"] == "piece":
            split.setdefault(u["county_fips"], []).append(u["unit_id"])
    # every county with pieces, also the 9 kept whole as one piece (their unit id is the piece id; share 1)
    split = {c: sorted(ps) for c, ps in sorted(split.items())}

    # keys: unit components, then the adopted allocation keys
    def cval(uid, k):
        r = comp[uid]
        if k == "u_onh":
            return max(0.0, float(r["acs_hisp_base"]) - sum(float(r[c]) for c in ("acs_hispanic", "acs_nh_white", "acs_nh_black", "acs_nh_asian")))
        v = r[COMP[k][0]]
        return float(v) if v not in ("", None) else 0.0
    raw = {k: {c: [cval(p, k) for p in ps] for c, ps in split.items()} for k in COMP}
    kc = {}
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        kc.setdefault(r["key_id"], {}).setdefault(r["county_fips"], {})[r["piece_id"]] = float(r["value"])
    for k, byc in kc.items():
        raw[k] = {c: [byc.get(c, {}).get(p, 0.0) for p in ps] for c, ps in split.items()}
    # subareas: the same keys, one level down
    scomp = {r["subarea_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "components_subareas.csv")))}
    subs = {}
    for sa, r in sorted(scomp.items()):
        subs.setdefault(r["piece_id"], []).append(sa)
    def scval(sa, k):
        r = scomp[sa]
        if k == "u_onh":
            f = lambda c: float(r[c] or 0)
            return max(0.0, f("acs_hisp_base") - sum(f(c) for c in ("acs_hispanic", "acs_nh_white", "acs_nh_black", "acs_nh_asian")))
        v = r[COMP[k][0]]
        return float(v) if v not in ("", None) else 0.0
    sraw = {k: {p: [scval(sa, k) for sa in ss] for p, ss in subs.items()} for k in COMP}
    sk = {}
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys_subareas.csv"))):
        sk.setdefault(r["key_id"], {})[r["subarea_id"]] = float(r["value"])
    for k, byS in sk.items():
        sraw[k] = {p: [byS.get(sa, 0.0) for sa in ss] for p, ss in subs.items()}
    # release 3.0: the subareas are sub-districts, which can span units. A unit's shares go to each sub-district's part in
    # it (its community areas there: components_communities.csv, keys_communities.csv), so subs lists, per unit, every
    # sub-district touching it, and a sub-district spanning units appears under each
    if any(r.get("kind") == "subdistrict" for r in csv.DictReader(open(os.path.join(R, "pieces", "subareas_summary.csv")))):
        ccomp3 = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "components_communities.csv")))}
        ckey3 = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(R, "keys", "keys_communities.csv")))}
        cu3 = {r["community_id"]: (r["parent_id"], r["unit_id"]) for r in csv.DictReader(open(os.path.join(R, "metros", "crosswalk_community_metro.csv")))}
        subs = {}
        for c, (sa, u) in sorted(cu3.items()):
            if sa not in subs.setdefault(u, []):
                subs[u].append(sa)
        for u in subs:
            subs[u].sort()
        def cv3(c, k):
            r = ccomp3.get(c, {})
            if k == "u_onh":
                f = lambda x: float(r.get(x) or 0)
                return max(0.0, f("acs_hisp_base") - sum(f(x) for x in ("acs_hispanic", "acs_nh_white", "acs_nh_black", "acs_nh_asian")))
            v = r.get(COMP[k][0], "") if k in COMP else ckey3.get(c, {}).get(k, "")
            return float(v) if v not in ("", None) else 0.0
        allk = set(COMP) | set(sk)
        acc = {k: collections.defaultdict(float) for k in allk}
        for c, (sa, u) in cu3.items():
            for k in allk:
                acc[k][(u, sa)] += cv3(c, k)
        sraw = {k: {u: [acc[k][(u, sa)] for sa in ss] for u, ss in subs.items()} for k in allk}
    info = {k: [v[1], v[2]] for k, v in COMP.items()}
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys_catalog.csv"))):
        info[r["key_id"]] = [r["description"], r["basis"]]

    fields, used, fallbacks = {}, set(), {}
    for pid, fmap in ({} if cur else FIELDS).items():
        cv1 = os.path.join(a.pillars, pid, "counties_v1.json")   # the field keys describe the v1 county files (since the regroup)
        cf = json.load(open(cv1 if os.path.exists(cv1) else os.path.join(a.pillars, pid, "counties.json")))
        out = {}
        for f in cf["fields"]:
            if f == "pts":
                out[f] = ["sum"]; continue
            if pid == "climate" and f.startswith("eal_"):
                spec = EAL_KEY
            elif f not in fmap:
                raise SystemExit(f"{pid}.{f}: no key")
            else:
                spec = fmap[f]
            if spec is None:
                out[f] = ["none"]; continue
            k, exact = (spec if isinstance(spec, tuple) else (spec, None))
            if k not in raw:
                raise SystemExit(f"{pid}.{f}: unknown key {k}")
            out[f] = ["key", k] + (["exact"] if exact else []); used.add(k)
        fields[pid] = out
    if cur:
        sector_keys = cur["sector_keys"]; used.update(cur["keys"])
    else:
        sec = json.load(open(os.path.join(a.pillars, "labor", "sectors.json")))["sectors"]
        sector_keys = [SECTOR_KEYS.get(x, f"jobs_private_{x}") for x in sec]
    used.update(sector_keys); used.update(CLASS_KEYS.values())
    used.add(POP)
    keys = {}
    for k in sorted(used):
        keys[k] = {}
        for c, vs in raw[k].items():
            t = sum(vs)
            if t <= 0:
                if len(vs) > 1:
                    fallbacks[k] = fallbacks.get(k, 0) + 1
                vs, t = raw[POP][c], sum(raw[POP][c])
            keys[k][c] = [round(v / t, 6) for v in vs]
    skeys = {}
    for k in sorted(used):
        skeys[k] = {}
        for p, vs in sraw[k].items():
            t = sum(vs)
            if t <= 0:
                vs, t = sraw[POP][p], sum(sraw[POP][p])
            skeys[k][p] = [round(v / t, 6) for v in vs]

    def name(u):
        return u["unit_name"]
    rows = []
    for u in units:
        x = xw.get(u["unit_id"], {})
        rows.append([u["unit_id"], name(u), u["county_fips"], POSTAL[u["state_fips"]], x.get("cbsa", ""), x.get("subregion_id", ""),
                     x.get("district_id", ""), int(u["pop2025_est"])])
    dj = json.load(open(os.path.join(R, "metros", "districts.geojson")))["features"]
    sj = json.load(open(os.path.join(R, "metros", "subregions.geojson")))["features"]
    districts = {f["properties"]["district_id"]: [f["properties"]["name"], f["properties"]["cbsa"], f["properties"]["subregion_id"] or ""] for f in dj}
    subregions = {f["properties"]["subregion_id"]: [f["properties"]["name"], f["properties"]["cbsa"], ""] for f in sj}
    metros = {}
    for f in dj:
        metros[f["properties"]["cbsa"]] = [f["properties"]["cbsa_title"], f["properties"]["cbsa"], ""]
    # split units (geography release 1.8): a unit whose subareas lie in more than one district adds to each district by
    # its part there: [district, subregion, [subarea ids], {key: the part's share of the unit}] per part
    # (release 1.9) a subarea split between districts, or a split unit without subareas, adds by its community areas: a
    # community area's share of the unit is its parent subarea's share times its own share of the subarea, by the same
    # keys once more (regions/keys/keys_communities.csv, components_communities.csv)
    parts = {}
    xsp, xcp = os.path.join(R, "metros", "crosswalk_subarea_metro.csv"), os.path.join(R, "metros", "crosswalk_community_metro.csv")
    xs_ = list(csv.DictReader(open(xsp))) if os.path.exists(xsp) else []
    xc_ = list(csv.DictReader(open(xcp))) if os.path.exists(xcp) else []
    split_s = {r["subarea_id"] for r in xs_ if r.get("split") == "True"}
    split_u = {r["unit_id"] for r in xw.values() if r.get("split") == "True"}
    for r in xs_:
        if r["subarea_id"] not in split_s:
            u = r["unit_id"]; P = parts.setdefault(u, {})
            P.setdefault(r["district_id"], [r["district_id"], r["subregion_id"], [], {}])[2].append(r["subarea_id"])
    cm = [r for r in xc_ if r["parent_id"] in split_s or (r["parent_id"] == r["unit_id"] and r["unit_id"] in split_u)]
    for r in cm:
        u = r["unit_id"]; P = parts.setdefault(u, {})
        P.setdefault(r["district_id"], [r["district_id"], r["subregion_id"], [], {}])[2].append(r["community_id"])
    cshare = {}
    if cm:
        ccomp = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "components_communities.csv")))}
        ckey = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(R, "keys", "keys_communities.csv")))}
        cpar = collections.defaultdict(list)
        for k, r in ccomp.items():
            cpar[r["parent_id"]].append(k)
        def ccv(c, k):
            r = ccomp[c]
            if k == "u_onh":
                f = lambda x: float(r[x] or 0)
                return max(0.0, f("acs_hisp_base") - sum(f(x) for x in ("acs_hispanic", "acs_nh_white", "acs_nh_black", "acs_nh_asian")))
            v = r[COMP[k][0]] if k in COMP else ckey.get(c, {}).get(k, "")
            return float(v) if v not in ("", None) else 0.0
        for p_ in {r["parent_id"] for r in cm}:
            ks = cpar[p_]
            for k in sorted(used):
                vs = [ccv(c, k) for c in ks]; t = sum(vs)
                if t <= 0:
                    vs = [ccv(c, POP) for c in ks]; t = sum(vs) or 1.0
                for c, v in zip(ks, vs):
                    cshare.setdefault(c, {})[k] = v / t
    pof = {r["community_id"]: r["parent_id"] for r in cm}
    for u, P in parts.items():
        idx = {sa: j for j, sa in enumerate(subs.get(u, []))}
        def msh(m, k):
            if m in idx:
                return skeys[k][u][idx[m]]
            p_ = pof[m]
            return cshare[m][k] * (1.0 if p_ == u else skeys[k][u][idx[p_]])
        for pt in P.values():
            pt[3] = {k: round(sum(msh(m, k) for m in pt[2]), 6) for k in sorted(used)}
        parts[u] = sorted(P.values())
    out = {"note": "Atlas geography for every pillar: county rows -> atlas units (whole counties unchanged; pieces by key share) "
                   "-> districts, subregions, metro areas. Keyed piece values are interim until each pillar is rebuilt on atlas units.",
           "units": rows, "districts": districts, "subregions": subregions, "metros": metros, "split": split, "parts": parts,
           "keys": keys, "key_info": {k: info[k] for k in sorted(used)}, "fields": fields, "sector_keys": sector_keys,
           "class_keys": CLASS_KEYS}
    sout = os.path.join(os.path.dirname(os.path.abspath(a.out)), "subareas.json")
    snote = ("Subarea shares of each piece, per key (the same keys as units.json, one level down); a piece's keyed or "
             "whole-county values times these shares give its subareas' values.")
    if cur:   # the counties with pieces and their keys change too (pieces releases, e.g. 2.0); the field rules stand
        cur.update({k: out[k] for k in ("units", "districts", "subregions", "metros", "parts", "split", "keys")})
        cur["key_info"] = {k: info[k] for k in sorted(used)}
        json.dump(cur, open(a.out, "w"), separators=(",", ":"), ensure_ascii=False)
        json.dump({"note": snote, "subareas": subs, "skeys": skeys}, open(sout, "w"), separators=(",", ":"))   # subareas change too (pieces releases)
        print(f"units.json (geography only): {len(rows)} units, {len(districts)} districts, {len(subregions)} subregions, "
              f"{len(split)} counties with pieces, {len(parts)} split units; {os.path.getsize(a.out) / 1e6:.2f} MB")
    else:
        json.dump(out, open(a.out, "w"), separators=(",", ":"), ensure_ascii=False)
        json.dump({"note": snote, "subareas": subs, "skeys": skeys}, open(sout, "w"), separators=(",", ":"))
        n = sum(len(v) for v in fields.values())
        print(f"{os.path.basename(a.out)}: {len(rows):,} units, {len(split)} split counties, {len(keys)} keys, {n} pillar fields "
              f"({sum(1 for v in fields.values() for s in v.values() if 'exact' in s)} exact); {os.path.getsize(a.out) / 1e3:.0f} KB")
    print(f"subareas.json: {sum(len(v) for v in subs.values())} subareas in {len(subs)} pieces; {os.path.getsize(sout) / 1e3:.0f} KB")
    if a.mapshaper:
        topo = os.path.join(os.path.dirname(os.path.abspath(a.out)), "units-topo.json")
        subprocess.run([a.mapshaper, "-i", os.path.join(R, "units", "atlas_units.geojson"), "-filter", 'state_fips != "72"',
                        "-filter-fields", "unit_id", "-snap", "-simplify", "0.06", "keep-shapes", "planar", "-rename-layers", "counties",
                        "-o", topo, "format=topojson", "id-field=unit_id", "quantization=100000"], check=True)
        t = json.load(open(topo))
        for g in t["objects"]["counties"]["geometries"]:
            g.pop("properties", None)
        json.dump(t, open(topo, "w"), separators=(",", ":"))
        print(f"units-topo.json: {len(t['objects']['counties']['geometries']):,} units, {os.path.getsize(topo) / 1e6:.2f} MB")
    if fallbacks:
        print("population fallback (key with a zero county total):", ", ".join(f"{k} {n}" for k, n in sorted(fallbacks.items())))


if __name__ == "__main__":
    main()
