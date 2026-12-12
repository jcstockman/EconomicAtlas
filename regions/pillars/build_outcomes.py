"""Outcomes & Opportunity on atlas units (docs/specs/layers.md, 15).

The Outcomes layer: rates and medians for residents, never points. Every field here is additive (a numerator or a
denominator, or a weight and a weighted sum), so any union of units, and every county, CBSA, division and CSA, is
computed by adding rows and dividing, the weighted_mean rule of regions/atlas/measures.yaml. Medians (household income)
come from Housing & Demographics, the price level from Economic Base; the Cross-Pillar Indices are computed in the
viewer from the other pillars, as before.

Fields, per atlas unit, from the indicator components (regions/atlas/components_units.csv, components_subareas.csv;
build_indicators.py and outcome_sources.py), which are 2020-tract sums:
  pa_pop, pa_emp      residents 25-54 and those employed, armed forces included (ACS 2020-2024 B23001)
  kpov_u, kpov        children under 18 with a poverty status, and those below the line (B17001)
  pov_u, pov          everyone with a poverty status, and those below the line (B17001)
  p25, ba             adults 25+, and those with a bachelor's degree or higher (B15003)
  p16, lf, clf, unemp residents 16+, in the labour force, in the civilian labour force, unemployed (B23025)
  ins_u, unins        civilian non-institutionalized residents, and those without health insurance (B27010)
  rent_u, burd        renter households with rent computed, and those paying 30%+ of income (B25070)
  ec_w, ec_s          low-SES people counted, and economic connectedness x that count (Social Capital Atlas, ZIP codes
                      to tracts, shifted to the county file; added 2026-12-12)
  pd_*, od_*, su_*    County Health Rankings county rates (premature death, drug overdose deaths, suicides) as residents
                      and rate x residents: county figures shared by residents (added 2026-12-12, Stage B)
  fa_pop, fa_la       residents 2020, and those beyond 1 mile (urban) or 10 miles (rural) of a SNAP-authorized food store
  hp_pop, hp_in       residents, and those in tracts inside a geographic primary-care HPSA (HRSA component shapes)
  svi_w, svi1_s, svi2_s, svi4_s   SVI 2022 residents and theme 1, 2, 4 percentile ranks x residents (theme 3, race, not read)
                      (ERS SRAM 2025, 2020 tracts; Stage B; the file's low-income counts add to 71% of residents and are
                      not used)
  y_pop, y_idle       residents 16-19, and those neither enrolled in school nor employed (B14005; added 2026-12-12)
  own_u, oburd        owner households with costs computed, and those paying 30%+ of income on housing (B25091; 2026-12-12)
  le_w, le_s          residents with a life expectancy estimate, and life expectancy x residents (County Health
                      Rankings, March 2026 supplement, NCHS 2021-2023; tract pattern from CDC USALEEP 2010-2015)
  mob_w, mob_s        children counted in the Opportunity Atlas (1978-1983 cohorts), and upward mobility x children
  hh_u, lt25, ge200   households with an income bracket, under $25,000 and at $200,000+ (B19001), added 2026-12-01
  ib00-ib15, inc_agg  households in each of the 16 income brackets and aggregate household income (B19001, B19025): the
                      viewer computes the Gini index of any area from them (regions/atlas/build_indicators.py, gini_from)
  pl_ad, pl_*         adults 18+ with CDC PLACES tract estimates, and adults x prevalence for six measures (obesity,
                      diabetes, smoking, frequent mental distress, depression, fair or poor health)
  acs_pop, st_*       residents, and residents in tracts of each settlement type (urban to rural)
  et_*, ep_*, ru1-ru9 residents (2025) of counties of each USDA ERS type: economic dependence (farming, mining,
                      manufacturing, government, recreation, nonspecialized) and policy types (low employment, low
                      education, population loss, persistent poverty, housing stress, retirement destination), County
                      Typology Codes 2025 edition; and of each Rural-Urban Continuum Code (2023). County types: a unit or
                      subarea counts its residents under its county's types (added 2026-12-01)
  pi, trans           personal income and transfer receipts, $ thousands (BEA CAINC4, latest year: 2025 since 2026-12-02; pieces allocated by
                      regions/data/apply_bea.py; BEA's combined areas, Virginia's independent cities with a county and
                      Maui with Kalawao, are shared by Economic Base's personal income at the combined area's transfer share)
  pop                 residents, July 1 2025 (Census Vintage 2025; pieces by the sub-county method)
A whole-county unit is its county; a county split into pieces is the sum of its pieces, exactly (every field is a tract
sum, except BEA, which apply_bea.py allocates so that pieces add up). Subareas (PUMA parts of pieces and of whole
counties of 400k+) are tract sums too, with BEA shared by the subarea keys. Puerto Rico is left out, as in every pillar.
Writes next to this script: outcomes_counties.json and outcomes_units.json (published as data/pillars/indices/).
usage: python3 build_outcomes.py --cache DIR --pillars DIR
"""
import argparse, collections, csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys")); sys.path.insert(0, os.path.join(R, "data"))
import build_crosswalk as bx  # noqa: E402
import apply_bea as ab  # noqa: E402

ERS_TYP = "https://www.ers.usda.gov/media/6174/ers-county-typology-codes-2025-edition.csv"
ERS_RUCC = "https://www.ers.usda.gov/media/5768/2023-rural-urban-continuum-codes.csv"
ERS_ATTR = {"et_farm": "High_Farming_2025", "et_mine": "High_Mining_2025", "et_manu": "High_Manufacturing_2025", "et_gov": "High_Government_2025",
            "et_rec": "High_Recreation_2025", "et_nonsp": "Nonspecialized_2025", "ep_lowemp": "Low_Employment_2025",
            "ep_lowed": "Low_PostSecondary_Ed_2025", "ep_poploss": "Population_Loss_2025", "ep_pov": "Persistent_Poverty_1721",
            "ep_hstress": "Housing_Stress_2025", "ep_retire": "Retirement_Destination_2025"}


def ers_flags():
    """{county: {field: 0/1}} from the ERS County Typology Codes (2025 edition) and Rural-Urban Continuum Codes (2023)."""
    out = collections.defaultdict(dict); inv = {v: k for k, v in ERS_ATTR.items()}
    for r in csv.DictReader(open(bx.fetch(ERS_TYP, "ers_county_typology_2025.csv"), encoding="utf-8-sig")):
        v = str(r["Value"]).strip()
        if r["Attribute"] in inv and v in ("0", "1", "0.0", "1.0"):   # 99 (not coded) and -1 (no data) are left out
            out[r["FIPStxt"].zfill(5)][inv[r["Attribute"]]] = int(float(v))
    # (review 2026-12-01) ERS codes Connecticut's types on its eight old counties and marks the nine planning regions 99 (not
    # coded): each region takes its old counties' flags, weighted by the region's 2020 census tracts in each
    bx._ct_load(); per = collections.defaultdict(collections.Counter)
    for t, reg in bx._CTY.items():
        per[reg][t[:5]] += 1
    for reg, olds in per.items():
        n = sum(olds.values())
        for f in ERS_ATTR:
            if f not in out[reg] and all(f in out[o] for o in olds):
                out[reg][f] = sum(out[o][f] * k for o, k in olds.items()) / n
    for r in csv.DictReader(open(bx.fetch(ERS_RUCC, "ers_rucc_2023.csv"), encoding="latin-1")):
        if r["Attribute"] == "RUCC_2023" and str(r["Value"]).strip().isdigit():
            out[r["FIPS"].zfill(5)][f"ru{int(r['Value'])}"] = 1
    return out

FIELDS = {  # field: (component, label)
    "pop": ("pop2025", "Residents, July 1 2025 (Census Vintage 2025)"),
    "pa_pop": ("acs_pa_pop", "Residents aged 25-54 (ACS 2020-2024 B23001)"),
    "pa_emp": ("acs_pa_emp", "Employed residents aged 25-54, armed forces included (B23001)"),
    "kpov_u": ("acs_kid_pov_base", "Children under 18 with a poverty status (B17001)"),
    "kpov": ("acs_kid_poverty", "Children under 18 below the poverty line (B17001)"),
    "pov_u": ("acs_pov_base", "Residents with a poverty status (B17001)"),
    "pov": ("acs_poverty", "Residents below the poverty line (B17001)"),
    "p25": ("acs_pop25", "Adults 25 and over (B15003)"),
    "ba": ("acs_bachelors_plus", "Adults 25+ with a bachelor's degree or higher (B15003)"),
    "p16": ("acs_pop16", "Residents 16 and over (B23025)"),
    "lf": ("acs_labor_force", "In the labour force (B23025)"),
    "clf": ("acs_civ_lf", "In the civilian labour force (B23025)"),
    "unemp": ("acs_unemployed", "Unemployed (B23025)"),
    "ins_u": ("acs_ins_base", "Civilian non-institutionalized residents (B27010)"),
    "unins": ("acs_uninsured", "Without health insurance (B27010)"),
    "rent_u": ("acs_renters_computed", "Renter households with gross rent as a share of income computed (B25070)"),
    "burd": ("acs_rent_burdened", "Renter households paying 30%+ of income on rent (B25070)"),
    "y_pop": ("acs_teen_pop", "Residents aged 16-19 (ACS 2020-2024 B14005)"),
    "y_idle": ("acs_teen_idle", "Residents 16-19 neither enrolled in school nor employed (B14005)"),
    "own_u": ("acs_owner_cost_base", "Owner households with housing costs as a share of income computed (B25091)"),
    "oburd": ("acs_owner_burdened", "Owner households paying 30%+ of income on housing costs (B25091)"),
    "le_w": ("le_weight", "Residents with a life expectancy estimate (ACS 2020-2024)"),
    "le_s": ("le_sum", "Life expectancy at birth x residents (CHR March 2026, NCHS 2021-2023; USALEEP tract pattern)"),
    "mob_w": ("mob_weight", "Children counted in the Opportunity Atlas, 1978-1983 cohorts"),
    "mob_s": ("mob_sum", "Upward mobility rank (0-100) x children counted (Opportunity Atlas kfr_pooled_pooled_p25)"),
    "ec_w": ("ec_weight", "Low-SES people counted in the Social Capital Atlas (2022), shared from ZIP codes to 2020 tracts"),
    "ec_s": ("ec_sum", "Economic connectedness x low-SES people counted (Chetty et al. 2022; shifted to the county estimate)"),
    "pd_w": ("chr_pd_w", "Residents of counties with a premature death figure (County Health Rankings v001)"),
    "pd_s": ("chr_pd_s", "Years of potential life lost before 75 per 100,000 (age-adjusted, NCHS 2021-2023) x residents"),
    "od_w": ("chr_od_w", "Residents of counties with a drug overdose death rate (CHR v138)"),
    "od_s": ("chr_od_s", "Drug overdose deaths per 100,000 (NCHS 2021-2023) x residents"),
    "su_w": ("chr_su_w", "Residents of counties with a suicide rate (CHR v161)"),
    "su_s": ("chr_su_s", "Suicides per 100,000 (age-adjusted, NCHS 2019-2023) x residents"),
    "fa_pop": ("fa_pop", "Residents 2020 of tracts in the ERS SNAP-authorized Retailer Access Map (2025)"),
    "fa_la": ("fa_la", "Residents beyond 1 mile (urban) or 10 miles (rural) of a SNAP-authorized food store"),
    "hp_pop": ("hp_pop", "Residents (ACS 2020-24) of tracts placed for the HPSA overlay"),
    "hp_in": ("hp_in", "Residents of tracts in a geographic primary-care Health Professional Shortage Area (HRSA)"),
    "svi_w": ("svi_w", "Residents (SVI 2022) of tracts with social vulnerability theme ranks"),
    "svi1_s": ("svi1_s", "SVI 2022 socioeconomic theme percentile x residents"),
    "svi2_s": ("svi2_s", "SVI 2022 household characteristics theme percentile x residents"),
    "svi4_s": ("svi4_s", "SVI 2022 housing type and transportation theme percentile x residents"),
    "hh_u": ("acs_hh_inc_base", "Households with an income bracket (ACS 2020-2024 B19001)"),
    "lt25": ("acs_hh_inc_lt25k", "Households with income under $25,000 (B19001)"),
    "ge200": ("acs_hh_inc_200k", "Households with income of $200,000 or more (B19001)"),
    **{f"ib{i:02d}": (f"acs_inc_b{i:02d}", f"Households in income bracket {i + 1} of 16 (B19001), for the Gini index") for i in range(16)},
    "inc_agg": ("acs_hh_income_agg", "Aggregate household income, $ (B19025), for the Gini index"),
    "pl_ad": ("places_adults", "Adults 18+ with CDC PLACES estimates (PLACES 2025; Pennsylvania and Kentucky 2024)"),
    "pl_obes": ("places_obesity", "Adults with obesity (adults x PLACES crude prevalence)"),
    "pl_diab": ("places_diabetes", "Adults with diagnosed diabetes (PLACES)"),
    "pl_smok": ("places_smoking", "Adults who currently smoke (PLACES)"),
    "pl_mhlth": ("places_mental_distress", "Adults with frequent mental distress (PLACES)"),
    "pl_dep": ("places_depression", "Adults ever told they have depression (PLACES)"),
    "pl_ghlth": ("places_poor_health", "Adults in fair or poor health (PLACES)"),
    "acs_pop": ("acs_pop", "Residents (ACS 2020-2024 B01001), the base of the settlement shares"),
    **{f"st_{t}": (f"settle_{t}", f"Residents in {t.replace('_', ' ')} tracts (atlas settlement type, regions/atlas/tract_sources.py)")
       for t in ("urban", "dense_suburb", "suburb", "exurb", "small_town", "rural")},
    **{f: ("ers", f"Residents (2025) of counties ERS types {l} (County Typology Codes, 2025 edition)") for f, (_, l) in
       {"et_farm": ("High_Farming_2025", "farming-dependent"), "et_mine": ("High_Mining_2025", "mining-dependent"),
        "et_manu": ("High_Manufacturing_2025", "manufacturing-dependent"), "et_gov": ("High_Government_2025", "government-dependent"),
        "et_rec": ("High_Recreation_2025", "recreation-dependent"), "et_nonsp": ("Nonspecialized_2025", "nonspecialized"),
        "ep_lowemp": ("Low_Employment_2025", "low employment"), "ep_lowed": ("Low_PostSecondary_Ed_2025", "low post-secondary education"),
        "ep_poploss": ("Population_Loss_2025", "population loss"), "ep_pov": ("Persistent_Poverty_1721", "persistent poverty"),
        "ep_hstress": ("Housing_Stress_2025", "housing stress"), "ep_retire": ("Retirement_Destination_2025", "retirement destination")}.items()},
    **{f"ru{k}": ("ers", f"Residents (2025) of counties with Rural-Urban Continuum Code {k} (ERS, 2023)") for k in range(1, 10)},
    "pi": ("bea_personal_income", "Personal income, $ thousands (BEA CAINC4 2025)"),
    "trans": ("bea_transfers", "Personal current transfer receipts, $ thousands (BEA CAINC4 2025)"),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"}
    comp = {r["unit_id"]: r for r in csv.DictReader(open(os.path.join(R, "atlas", "components_units.csv"))) if r["unit_id"] in units}
    scomp = {r["subarea_id"]: r for r in csv.DictReader(open(os.path.join(R, "atlas", "components_subareas.csv")))
             if r["piece_id"] in units}
    base = json.load(open(os.path.join(HERE, "base_units.json"))); bpi = base["fields"].index("pi")
    # BEA combined areas: members take Economic Base's personal income and the combined area's transfer share
    combos = collections.defaultdict(set)
    for r in csv.DictReader(open(os.path.join(R, "data", "bea_units.csv"))):
        if r["method"].startswith("bea_combined_area") and r["unit_id"] in units:
            combos[r["method"].split()[1]].add(r["unit_id"])
    cdata, _, year = ab.load("CAINC4", set(combos))
    share = {cb: cdata[cb]["47"] / cdata[cb]["10"] for cb in combos if cdata.get(cb, {}).get("10")}
    combo_of = {m: cb for cb, ms in combos.items() for m in ms}

    notes = collections.Counter()
    def row(c, uid=None):
        out = []
        for f, (n, _) in FIELDS.items():
            v = c.get(n, "")
            if v in ("", None) and f in ("pi", "trans") and uid in combo_of and combo_of[uid] in share:
                pi = base["rows"][uid][bpi] * 1000
                v = pi if f == "pi" else pi * share[combo_of[uid]]; notes[f"BEA combined area shared: {f}"] += 1
            elif n == "ers":
                v = 0   # filled below from the county's ERS types
            elif v in ("", None):
                notes[f"missing -> 0: {f}"] += 1; v = 0
            v = float(v); out.append(int(round(v)) if abs(v) >= 1000 else round(v, 3))   # whole numbers for large counts
        return out

    rows = {k: row(comp[k], k) for k in sorted(units)}
    # ERS county types (2026-12-01, step 4): each unit and subarea counts its 2025 residents under its county's types
    ERS = ers_flags(); ipop = list(FIELDS).index("pop"); ers_f = [(j, f) for j, f in enumerate(FIELDS) if FIELDS[f][0] == "ers"]
    nofl = set()
    def ers_fill(vals, cty):
        fl = ERS.get(cty)
        if not fl:
            nofl.add(cty); return
        for j, f in ers_f:
            vals[j] = int(round(vals[ipop] * fl.get(f, 0)))
    for k, v in rows.items():
        ers_fill(v, units[k]["county_fips"])
    counties = collections.defaultdict(lambda: [0.0] * len(FIELDS))
    for k, v in rows.items():
        c = counties[units[k]["county_fips"]]
        for i, x in enumerate(v):
            c[i] += x
    counties = {c: [int(round(x)) if abs(x) >= 1000 else round(x, 3) for x in v] for c, v in sorted(counties.items())}
    subs = {sa: row(r) for sa, r in sorted(scomp.items())}
    for sa, v in subs.items():
        ers_fill(v, units[scomp[sa]["piece_id"]]["county_fips"])
    if nofl:
        notes["counties without ERS types"] = len(nofl)
    # subareas of a parent in a BEA combined area (Prince William VA) have no BEA components of their own: the parent's
    # personal income and transfers, as shared above, go to them by their 2025 residents
    by_parent = collections.defaultdict(list)
    for sa, r in scomp.items():
        by_parent[r["piece_id"]].append(sa)
    ipi, itr = list(FIELDS).index("pi"), list(FIELDS).index("trans")
    for p, ss in by_parent.items():
        if p in combo_of:
            w = {sa: float(scomp[sa]["pop2025"] or 0) for sa in ss}; tw = sum(w.values()) or 1
            for sa in ss:
                subs[sa][ipi] = round(rows[p][ipi] * w[sa] / tw, 3); subs[sa][itr] = round(rows[p][itr] * w[sa] / tw, 3)
            notes["combined-area parent shared to subareas by residents: " + p] += 1
    gap = 0.0
    for p, ss in by_parent.items():
        for i, f in enumerate(FIELDS):
            t, s = rows[p][i], sum(subs[sa][i] for sa in ss)
            gap = max(gap, abs(s - t) / max(abs(t), 1))
    tot = {f: round(sum(v[i] for v in counties.values()), 1) for i, f in enumerate(FIELDS)}
    meta = {"pillar": "indices", "kind": "outcomes", "fields": list(FIELDS), "field_labels": {f: l for f, (_, l) in FIELDS.items()},
            "method": {f: n for f, (n, _) in FIELDS.items()}, "totals": tot,
            "sources": {"acs": "ACS 2020-2024 five-year, 2020 tracts (B23001, B17001, B15003, B23025, B27010, B25070, B14005, B25091)",
                        "life_expectancy": "County Health Rankings & Roadmaps analytic data, supplemental release 2026-03-25 (v147, NCHS 2021-2023); CDC NCHS USALEEP 2010-2015",
                        "chr_mortality": "County Health Rankings & Roadmaps supplemental release 2026-03-25: v001 (NCHS 2021-2023), v138 (2021-2023), v161 (2019-2023)",
                        "food_access": "USDA ERS Food Access Research Atlas, SNAP-authorized Retailer Access Map (SRAM), July 2026, 2020 tracts",
                        "connectedness": "Social Capital Atlas (Chetty et al. 2022; Data for Good at Meta via HDX), ZIP and county files, release 2022-07-31",
                        "mobility": "Opportunity Atlas tract_outcomes_simple and county_outcomes_simple (Census Bureau CES)",
                        "bea": f"BEA CAINC4 {year}",
                        "ers": "USDA ERS County Typology Codes, 2025 edition (economic dependence 2019-2021, policy types); Rural-Urban Continuum Codes 2023"}}
    json.dump(dict(meta, version="2.0", unit="county (2023 FIPS), 50 states and DC: sums of atlas units", rows=counties),
              open(os.path.join(HERE, "outcomes_counties.json"), "w"), separators=(",", ":"))
    json.dump(dict(meta, version="2.0 (atlas units)", unit="atlas unit: whole counties; pieces of the split counties and their subareas from 2020 tracts (BEA allocated)",
                   rows=rows, subareas=subs), open(os.path.join(HERE, "outcomes_units.json"), "w"), separators=(",", ":"))
    i = {f: j for j, f in enumerate(FIELDS)}
    us = lambda n, d: tot[n] / tot[d]
    print(f"outcomes: {len(counties):,} counties, {len(rows):,} units, {len(subs):,} subareas; largest subarea-sum gap {gap:.1e}; "
          f"US prime-age employment {us('pa_emp', 'pa_pop'):.1%}, child poverty {us('kpov', 'kpov_u'):.1%}, poverty {us('pov', 'pov_u'):.1%}, "
          f"life expectancy {us('le_s', 'le_w'):.2f} (residents covered {tot['le_w'] / tot['pop']:.1%} of 2025), mobility {us('mob_s', 'mob_w'):.1f}, "
          f"transfers {us('trans', 'pi'):.1%} of income; {dict(notes)}")
    zero = [k for k, v in rows.items() if v[i['le_w']] == 0]
    print(f"units without life expectancy: {len(zero)} ({sum(rows[k][i['pop']] for k in zero):,.0f} residents); "
          f"without mobility: {sum(1 for v in rows.values() if v[i['mob_w']] == 0)}")


if __name__ == "__main__":
    main()
