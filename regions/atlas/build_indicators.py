"""Atlas indicator tables (docs/specs/atlas-indicators.md): one table per level (atlas units, districts, subregions,
metro areas), built from additive components so that every level is computed the same way.

Components, per atlas unit:
  population   2020 census count; Vintage 2025 estimate and its April 2020 estimates base (counties: Census Bureau;
               county pieces: the county's figures shared by the sub-county method below); land area (2020 Gazetteer)
  ACS          2020-2024 five-year estimates summed from 2020 tracts (every unit is a set of whole tracts); income and
               home-value brackets for estimated medians
  QCEW 2025    establishments, employment, wages: total, government (federal + state + local), private, and the 11
               private supersectors (regions/data/qcew_2025_units.csv; 2024 until 2026-12-01, when the pillar views had
               moved to 2025)
  BEA 2025     GDP (current, real), personal income and transfers, earnings by place of work (regions/data/bea_units.csv)
Sub-county population (pieces): 2025 estimates from regions/pieces/build_tract_estimates.py (2020 blocks grown by their
city or town's 2020-2025 growth in the Census Bureau's sub-county estimates, controlled to the county), carried in
atlas_units.csv; a piece's 2020 base is the sum of its tracts' bases. BEA population (per capita income) is shared like
the 2025 estimate in regions/data/apply_bea.py. Population change is 2025 over the
estimates base, as the Census Bureau computes it (the census count differs from the base by 0.5%+ in 49 counties).
Indicators (indicator_catalogue.csv) are components or ratios of two summed components; medians are estimated from the
summed brackets by linear interpolation within the median's bracket (the Census Bureau's method for derived medians).
A level's value is missing when any member's component is missing (a QCEW or BEA cell withheld at the county, ACS
without an estimate, or BEA in Puerto Rico, which it does not cover). BEA's combined areas (Virginia's independent cities
with a neighbouring county, Maui with Kalawao) have no unit values; a level holding every member of one takes the
combined area's figure. Government jobs are QCEW total minus private (both always published), so a withheld federal,
state or local cell does not blank them. Mean commute time uses only tracts with an aggregate travel time.

Writes next to this script:
  indicator_catalogue.csv           indicator_id, label, unit, kind, numerator, denominator, scale, source, year
  components_units.csv              unit_id and every component (for re-aggregating to any union of units)
  indicators_units.csv, indicators_districts.csv, indicators_subregions.csv, indicators_metros.csv
  indicators_counties.csv           the 64 counties split into pieces (the sum of their pieces), for comparison
  indicators_us.csv                 the 50 states, DC and Puerto Rico (BEA: without Puerto Rico, which it does not cover;
                                    QCEW: BLS's national total, which also counts the US Virgin Islands, about 0.03% of jobs)
  indicators_communities.csv, components_communities.csv   community areas (regions/pieces), from tracts like subareas,
                                    without QCEW and BEA (and so without the indicators built on them)
  indicators.json                   all levels but community areas in one compact file for the atlas map (regions/map.html)
usage: python3 build_indicators.py --cache DIR
"""
import argparse, collections, csv, io, json, math, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path[:0] = [os.path.join(R, "pieces"), os.path.join(R, "keys"), os.path.join(R, "data")]
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402
import apply_bea as ab  # noqa: E402
import apply_qcew as aq  # noqa: E402
QCEW_YEAR = "2025"

GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_tracts_national.zip"
INC_EDGES = [0, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 45e3, 50e3, 60e3, 75e3, 100e3, 125e3, 150e3, 200e3, None]  # B19001_002-017
VAL_EDGES = [0, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 50e3, 60e3, 70e3, 80e3, 90e3, 100e3, 125e3, 150e3, 175e3, 200e3,
             250e3, 300e3, 400e3, 500e3, 750e3, 1e6, 1.5e6, 2e6, None]  # B25075_002-027

# ACS components: name -> (table, [variables summed])
ACS_COMP = {
    "acs_pop": ("B01001", ["001"]),
    "acs_under18": ("B01001", [f"{i:03d}" for i in list(range(3, 7)) + list(range(27, 31))]),
    "acs_65plus": ("B01001", [f"{i:03d}" for i in list(range(20, 26)) + list(range(44, 50))]),
    "acs_hisp_base": ("B03002", ["001"]), "acs_hispanic": ("B03002", ["012"]), "acs_nh_white": ("B03002", ["003"]),
    "acs_nh_black": ("B03002", ["004"]), "acs_nh_asian": ("B03002", ["006"]),
    "acs_nh_aian": ("B03002", ["005"]), "acs_nh_nhpi": ("B03002", ["007"]), "acs_nh_other": ("B03002", ["008"]),
    "acs_nh_two": ("B03002", ["009"]),   # with the four above and Hispanic, every resident once (2026-12-04)
    "acs_nativity_base": ("B05002", ["001"]), "acs_foreign_born": ("B05002", ["013"]),
    "acs_households": ("B11001", ["001"]),
    "acs_pov_base": ("B17001", ["001"]), "acs_poverty": ("B17001", ["002"]),
    "acs_pop25": ("B15003", ["001"]), "acs_bachelors_plus": ("B15003", ["022", "023", "024", "025"]),
    "acs_pop16": ("B23025", ["001"]), "acs_labor_force": ("B23025", ["002"]), "acs_civ_lf": ("B23025", ["003"]),
    "acs_employed": ("B23025", ["004"]), "acs_unemployed": ("B23025", ["005"]),
    "acs_occ_units": ("B25003", ["001"]), "acs_owner_occ": ("B25003", ["002"]),
    "acs_renters_computed": ("B25070", [f"{i:03d}" for i in range(2, 11)]), "acs_rent_burdened": ("B25070", ["007", "008", "009", "010"]),
    "acs_hh_vehicles_base": ("B08201", ["001"]), "acs_hh_no_vehicle": ("B08201", ["002"]),
    "acs_workers": ("B08301", ["001"]), "acs_work_home": ("B08301", ["021"]), "acs_travel_minutes": ("B08013", ["001"]),
    "acs_ins_base": ("B27010", ["001"]), "acs_uninsured": ("B27010", ["017", "033", "050", "066"]),
}
ACS_COMP.update({f"acs_inc_b{i:02d}": ("B19001", [f"{i + 2:03d}"]) for i in range(16)})
# income tails (2026-12-01): households under $25,000 and at $200,000+, of all households with an income bracket
ACS_COMP.update({"acs_hh_inc_base": ("B19001", ["001"]), "acs_hh_inc_lt25k": ("B19001", ["002", "003", "004", "005"]),
                 "acs_hh_inc_200k": ("B19001", ["017"]), "acs_hh_income_agg": ("B19025", ["001"]),
                 "acs_home_value_agg": ("B25079", ["001"])})   # aggregate value, owner-occupied (open-bracket medians, 2026-12-04)
ACS_COMP.update({f"acs_val_b{i:02d}": ("B25075", [f"{i + 2:03d}"]) for i in range(26)})
# Outcomes & Opportunity (docs/specs/layers.md, 15): prime-age (25-54) employment, armed forces counted as employed;
# children under 18 for whom poverty status is determined, and those below the poverty line
_PA = [24, 31, 38, 45, 110, 117, 124, 131]   # B23001 age groups 25-29, 30-34, 35-44, 45-54 (male, female)
_KB, _KA = list(range(4, 10)) + list(range(18, 24)), list(range(33, 39)) + list(range(47, 53))
ACS_COMP.update({
    "acs_pa_pop": ("B23001", [f"{i:03d}" for i in _PA]),
    "acs_pa_emp": ("B23001", [f"{i + d:03d}" for i in _PA for d in (2, 4)]),   # in armed forces, civilian employed
    "acs_kid_pov_base": ("B17001", [f"{i:03d}" for i in _KB + _KA]), "acs_kid_poverty": ("B17001", [f"{i:03d}" for i in _KB]),
})
# Stage A additions (docs/specs/outcomes-pillars-additions.md, 2026-12-12): teens 16-19 neither enrolled in school nor
# employed (B14005: not enrolled, unemployed or not in the labour force, with or without a diploma, both sexes); owner
# households paying 30%+ of income on housing costs, with and without a mortgage, of those with the share computed (B25091)
ACS_COMP.update({
    "acs_teen_pop": ("B14005", ["001"]), "acs_teen_idle": ("B14005", ["010", "011", "014", "015", "024", "025", "028", "029"]),
    "acs_owner_cost_base": ("B25091", [f"{i:03d}" for i in list(range(3, 12)) + list(range(14, 23))]),
    "acs_owner_burdened": ("B25091", ["008", "009", "010", "011", "019", "020", "021", "022"]),
})
# life expectancy and upward mobility on 2020 tracts (outcome_sources.py): weights and weighted sums, so every level is a
# weighted mean of tracts; a unit without any tract estimate gets 0 and 0 (no value of its own, no weight in larger areas)
OUT_COMP = {"le_weight": "residents with a life expectancy estimate (ACS 2020-2024 B01001)",
            "le_sum": "life expectancy at birth x residents (CHR 2026 supplement, NCHS 2021-2023; USALEEP tract pattern)",
            "mob_weight": "children counted in the Opportunity Atlas (1978-1983 cohorts), shared to 2020 tracts",
            "mob_sum": "upward mobility rank (kfr_pooled_pooled_p25 x 100) x children counted",
            "ec_weight": "low-SES people counted in the Social Capital Atlas, shared from ZIP codes to 2020 tracts",
            "ec_sum": "economic connectedness x low-SES people counted (Social Capital Atlas 2022, shifted to the county file)",
            # Stage B (2026-12-12): County Health Rankings county rates shared to tracts by residents (ACS B01001), as weight
            # and rate x weight; food access from the ERS SNAP-authorized Retailer Access Map, 2020 tract counts
            "chr_pd_w": "residents of counties with a premature death figure (CHR v001)",
            "chr_pd_s": "years of potential life lost before 75 per 100,000 (age-adjusted, NCHS 2021-2023) x residents",
            "chr_od_w": "residents of counties with a drug overdose death rate (CHR v138)",
            "chr_od_s": "drug overdose deaths per 100,000 (NCHS 2021-2023) x residents",
            "chr_su_w": "residents of counties with a suicide rate (CHR v161)",
            "chr_su_s": "suicides per 100,000 (age-adjusted, NCHS 2019-2023) x residents",
            "fa_pop": "residents 2020 of tracts in the ERS SNAP-authorized Retailer Access Map",
            "fa_la": "residents beyond 1 mile (urban) or 10 miles (rural) of a SNAP-authorized food store (ERS SRAM 2025)",
            "hp_pop": "residents (ACS 2020-2024 B01001) of tracts with a 2020 internal point",
            "hp_in": "residents of tracts in a geographic primary-care HPSA (HRSA, December 2026)",
            "svi_w": "residents (SVI 2022 E_TOTPOP) of tracts with SVI theme ranks",
            "svi1_s": "SVI 2022 theme 1 (socioeconomic status) percentile rank x residents",
            "svi2_s": "SVI 2022 theme 2 (household characteristics) percentile rank x residents",
            "svi4_s": "SVI 2022 theme 4 (housing type and transportation) percentile rank x residents"}

# CDC PLACES health estimates and the settlement type of each tract (tract_sources.py, 2026-12-01): adults 18+ and adults x
# prevalence; residents (ACS B01001) of the tracts of each settlement type
import tract_sources as tsrc  # noqa: E402
PLACES_COMP = ["places_adults"] + [f"places_{m}" for m in tsrc.PLACES_MEASURES]
SETTLE_COMP = [f"settle_{t}" for t in tsrc.SETTLEMENT]
# the nine-class settlement type (typologies release B, 2026-12-18; regions/typologies/settlement_v2.py): the six classes
# refined in the covered metros, for the Metro Viewer; the six-class type stays the one the other builds use
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "typologies"))
import settlement_v2 as sv2  # noqa: E402
SETTLE2_COMP = [f"settle2_{t}" for t in sv2.SETTLEMENT2]
# presidential votes and religion (regions/pillars/build_politics.py, politics_tracts.csv.gz; 2026-12-07): precinct votes
# placed on tracts, citizens of voting age, Religion Census 2020 adherents shared to tracts by population; Democratic minus
# Republican votes are kept as one signed component so that a margin is a ratio of two sums
POL_FILE = os.path.join(R, "pillars", "politics_tracts.csv.gz")
POL_COMP = {"pol_dmr24": ("d24", "r24"), "pol_t24": "t24", "pol_dmr20": ("d20", "r20"), "pol_t20": "t20", "pol_cvap": "cvap",
            "rel_adh": "rel_adh", "rel_evan": "rel_evan", "rel_mprt": "rel_mprt", "rel_bprt": "rel_bprt", "rel_cath": "rel_cath",
            "rel_lds": "rel_lds", "rel_jew": "rel_jew", "rel_mus": "rel_mus", "rel_cng": "rel_cng"}

SUPERSECTORS = {"1011": "Natural resources and mining", "1012": "Construction", "1013": "Manufacturing",
                "1021": "Trade, transportation and utilities", "1022": "Information", "1023": "Financial activities",
                "1024": "Professional and business services", "1025": "Education and health services",
                "1026": "Leisure and hospitality", "1027": "Other services", "1029": "Unclassified"}
BEA_COMP = {"bea_gdp": ("CAGDP2", "1"), "bea_gdp_real": ("CAGDP9", "1"), "bea_personal_income": ("CAINC4", "10"),
            "bea_population": ("CAINC4", "20"), "bea_transfers": ("CAINC4", "47"), "bea_earnings_pow": ("CAINC4", "35")}
SECT = ["qcew_jobs_gov"] + [f"qcew_jobs_{s}" for s in SUPERSECTORS]
def rake_sectors(kids, parent, it=60):
    """(2026-12-19 review) sector jobs and the total are shared by different keys, so a small area's sectors could add
    to 300% of its jobs. Iterative proportional fitting: each child's sectors add to its total jobs, each sector adds
    to the parent's, then the rows are made exact."""
    cols = [n for n in SECT if parent.get(n) is not None]
    if not cols or parent.get("qcew_jobs") in (None, 0) or any(k.get("qcew_jobs") is None for k in kids):
        return
    P = parent["qcew_jobs"]; share = sum(parent[n] for n in cols) / P if P else 0
    rows = [k["qcew_jobs"] * share for k in kids]
    M = [[max(0.0, k.get(n) or 0.0) for n in cols] for k in kids]
    for i, r in enumerate(M):   # a child with jobs but no sector keys starts from the parent's mix
        if rows[i] > 0 and not sum(r):
            M[i] = [parent[n] for n in cols]
    for _ in range(it):
        for i, r in enumerate(M):
            s_ = sum(r); M[i] = [x * rows[i] / s_ if s_ else 0.0 for x in r]
        for j, n in enumerate(cols):
            s_ = sum(M[i][j] for i in range(len(M))); f = parent[n] / s_ if s_ else 0.0
            for i in range(len(M)):
                M[i][j] *= f
    for i, k in enumerate(kids):
        s_ = sum(M[i]); f = rows[i] / s_ if s_ else 0.0
        for j, n in enumerate(cols):
            k[n] = M[i][j] * f



# measures (measures.yaml, docs/specs/layers.md): the single registry of every measure's rollup rule and tier; the
# catalogue and themes below are read from it, so every level (and any custom area) is rolled up the same way
import yaml  # noqa: E402
MEASURES = yaml.safe_load(open(os.path.join(HERE, "measures.yaml")))
CATALOGUE = [(m["id"], m["label"], m["unit"], m["kind"], m["numerator"], m.get("denominator", ""), m.get("scale", 1), m["source"], m["year"])
             for m in MEASURES["measures"]]
THEMES = [(t, [m["id"] for m in MEASURES["measures"] if m["theme"] == t]) for t in dict.fromkeys(m["theme"] for m in MEASURES["measures"])]
RULE = {"count": "sum", "rate": "weighted_mean", "ratio": "weighted_mean", "change": "recompute", "median": "recompute", "gini": "recompute"}
for m in MEASURES["measures"]:  # the build implements these kinds; a kind's rollup must match the registry's rule
    assert RULE.get(m["kind"]) == m["rollup"], f"{m['id']}: kind {m['kind']} with rollup {m['rollup']}"


SUBEST = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_{s}.csv"


def county_estimates():
    """{county: (April 2020 estimates base, July 2025 estimate)}, Vintage 2025, Puerto Rico included."""
    sys.path.insert(0, os.path.join(R, "units"))
    import build_units as bu
    out = {}
    for r in csv.DictReader(open(bx.fetch(bu.EST), encoding="latin-1")):
        if r["SUMLEV"] == "050":
            out[r["STATE"] + r["COUNTY"]] = (int(r["ESTIMATESBASE2020"]), int(r["POPESTIMATE2025"]))
    pr = collections.defaultdict(dict)
    for r in csv.DictReader(open(bx.fetch(bu.PR_EST), encoding="latin-1")):
        if r["SUMLEV"] == "050":
            pr["72" + r["MUNICIPIO"]][r["YEAR"]] = int(r["POPESTIMATE"])
    for f, y in pr.items():
        out[f] = (y["1"], y[bu.PR_YEAR])
    return out


def national_qcew():
    """QCEW components from BLS's national rows (US000): county sums cannot give them, because of withheld cells."""
    # (2026-12-01) the 50 states and DC: BLS's national rows less Puerto Rico and the Virgin Islands (state rows 72000, 78000)
    z = zipfile.ZipFile(bx.fetch(aq.SINGLEFILE.format(y=QCEW_YEAR))); c = collections.Counter()
    with z.open(z.namelist()[0]) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh)):
            sg = -1 if r["area_fips"] in ("72000", "78000") else 1 if r["area_fips"] == "US000" else 0
            if not sg:
                continue
            a, o, i, e = r["agglvl_code"], r["own_code"], r["industry_code"], sg * float(r["annual_avg_emplvl"])
            if sg < 0:   # state rows carry the state aggregation levels: 50 total, 51 ownership, 53 supersector
                a = {"50": "10", "51": "11", "53": "13"}.get(a, "")
            if a == "10":
                c["qcew_estabs"] += sg * float(r["annual_avg_estabs"]); c["qcew_jobs"] += e; c["qcew_wages"] += sg * float(r["total_annual_wages"]); c["qcew_job_weeks"] += e * 52
            elif a == "11" and o == "5":
                c["_private"] += e
            elif a == "13" and o == "5" and i in SUPERSECTORS:
                c[f"qcew_jobs_{i}"] += e
    c = dict(c)
    c["qcew_jobs_gov"] = c["qcew_jobs"] - c.pop("_private")
    return c



# weight of the two-bracket Pareto estimate in the open top bracket (the rest: the aggregate-based one), and the floor on
# its alpha, fitted on tract medians the Census Bureau publishes (median_from, check_open_medians.py); income and home
# value differ because their tails do
OPEN_W = {"inc": 0.7, "val": 0.2}
ALPHA_MIN = 0.8


def median_from(counts, edges, agg=None, w=0.4):
    """Median of a bracketed distribution, by linear interpolation in the median bracket (the Census Bureau's method for
    derived medians). When the median falls in the open top bracket ($200,000+ household income, $2,000,000+ home value)
    linear interpolation has no upper edge and returned the edge itself, so every such area tied at it (2026-12-04: 179
    community areas and 9 subareas at $200,000, 63 and 8 at $2,000,000). There the top bracket is taken as a Pareto tail,
    N(>= x) = n_top (x / edge)^-alpha, so the median is edge x (n_top / (N/2))^(1/alpha). Two estimates of alpha give two
    medians, blended geometrically (weight w on the first): from the two highest brackets, alpha = ln((n_prev + n_top) /
    n_top) / ln(edge / prev edge), at least ALPHA_MIN, whose median runs high; and from the top bracket's mean (the
    aggregate, B19025 or B25079, less the closed brackets at their midpoints; alpha 2.2 when the aggregate leaves too
    little, as gini_from), alpha = mean / (mean - edge), whose median runs low. The floor matters where most households
    are in the top bracket and few in the one below: there the two-bracket alpha falls towards 0 and its median runs away
    (unbounded, tract estimates reached $1.9M of income and $62M of home value). check_open_medians.py tests this against
    medians the Census Bureau publishes (from microdata): income in the open bracket, tracts 2.6% median error (no bias),
    places (not used to fit) 2.9%; home value, with the top bracket moved down to $1.5M so published medians lie above
    it, 1.9%."""
    tot = sum(counts)
    if not tot:
        return None
    half, cum = tot / 2, 0.0
    for i, n in enumerate(counts):
        if cum + n >= half and n:
            lo, hi = edges[i], edges[i + 1]
            if hi is not None:
                return lo + (half - cum) / n * (hi - lo)
            return open_median(counts, edges, agg, w) or lo
        cum += n
    return None


def open_median(counts, edges, agg, w):
    """The median inside the open top bracket (median_from)."""
    tot, n, top = sum(counts), counts[-1], edges[-2]
    est = []
    if counts[-2]:
        a2 = max(ALPHA_MIN, math.log((counts[-2] + n) / n) / math.log(top / edges[-3]))
        est.append((w, top * (n / (tot / 2)) ** (1 / a2)))
    low = sum(k * (edges[i] + edges[i + 1]) / 2 for i, k in enumerate(counts[:-1]))
    m = (agg - low) / n if agg and agg > low + n * top * 1.1 else top * 2.2 / 1.2
    est.append((1 - w, top * (n / (tot / 2)) ** ((m - top) / m)))
    sw = sum(x for x, _ in est)
    return math.exp(sum(x * math.log(v) for x, v in est) / sw)


def gini_from(counts, edges, agg=None):
    """Gini index of household income from the summed brackets and aggregate household income (B19025), by the exact
    decomposition G = G_between + sum(household share x income share x G_within) over the brackets. Households in a closed
    bracket are spread evenly over it (G_within = (hi - lo) / 3(hi + lo)); the open top bracket takes the mean that makes
    the brackets add up to the aggregate, with a Pareto tail of that mean inside it (alpha = mean / (mean - edge), G_within
    = 1 / (2 alpha - 1)), or alpha 2.2 when the aggregate leaves too little for it. Within 0.004 of the published county
    Gini (B19083, from microdata) at the median, 0.011 at the 95th percentile (check_indicators.py)."""
    tot = sum(counts)
    if not tot:
        return None
    top = edges[-2]
    means = [(edges[i] + edges[i + 1]) / 2 if edges[i + 1] is not None else None for i in range(len(counts))]
    gw = [(edges[i + 1] - edges[i]) / (3 * (edges[i + 1] + edges[i])) if edges[i + 1] is not None else None for i in range(len(counts))]
    low = sum(n * m for n, m in zip(counts, means) if m is not None); n = counts[-1]
    m = (agg - low) / n if agg and n and agg > low + n * top * 1.1 else top * 2.2 / 1.2
    alpha = m / (m - top); means[-1] = m; gw[-1] = 1 / (2 * alpha - 1)
    inc = sum(c * x for c, x in zip(counts, means))
    if not inc:
        return None
    area, cp, ci = 0.0, 0.0, 0.0
    for c, x in zip(counts, means):
        p2, i2 = cp + c / tot, ci + c * x / inc
        area += (p2 - cp) * (ci + i2) / 2; cp, ci = p2, i2
    return 1 - 2 * area + sum((c / tot) * (c * x / inc) * g for c, x, g in zip(counts, means, gw))


def num(x):
    return None if x in ("", None) else float(x)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    U = os.path.join(R, "units")
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(U, "atlas_units.csv")))}
    unit_of = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(U, "crosswalk_tract_unit.csv")))}
    tracts = set(unit_of)
    comp = {k: collections.defaultdict(lambda: None) for k in units}
    # subareas: PUMA parts of county pieces, each a set of whole tracts (regions/pieces/crosswalk_tract_subarea.csv)
    # (release 3.0: the subareas are sub-districts, which can span units; a part is a subarea's tracts in one unit)
    sub_of, sub_piece, part_of = {}, {}, {}
    for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))):
        sub_of[r["tract_geoid"]] = r["subarea_id"]; sub_piece.setdefault(r["subarea_id"], r["piece_id"])
        part_of[r["tract_geoid"]] = (r["subarea_id"], r["piece_id"])
    parts = sorted(set(part_of.values()))
    scomp = {k: collections.defaultdict(lambda: None) for k in sub_piece}
    # community areas (docs/specs/community-areas.md, phase 2): groups of whole tracts inside subareas or metro counties;
    # every component summed from tracts as for subareas, QCEW and BEA left out (they would only be the parent's, keyed)
    comm_of = {r["tract_geoid"]: r["community_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_community.csv")))}
    comm_head = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv")))}
    ccomp = {k: collections.defaultdict(lambda: None) for k in comm_head}
    TG = ((sub_of, scomp), (comm_of, ccomp))   # tract groupings: {tract: group}, {group: components}
    for k, u in units.items():
        comp[k]["pop2020"] = float(u["pop2020"]); comp[k]["pop2025"] = float(u["pop2025_est"])
    # April 2020 estimates base: counties from the Census Bureau; pieces from their tracts (regions/pieces/tract_pop2025.csv,
    # the sub-county method, which also gives the pieces' 2025 estimates in atlas_units.csv)
    import build_tract_estimates as te
    est, tre = county_estimates(), te.load()
    pcs = collections.defaultdict(list)
    for k, u in units.items():
        if u["unit_type"] == "piece":
            pcs[u["county_fips"]].append(k)
    tbase = collections.Counter()
    for g, k in unit_of.items():
        if g in tre and units[k]["unit_type"] == "piece":
            tbase[k] += tre[g][2]
    # (2026-12-19 review) a piece of a county with no sub-county tract estimates takes its share of the county's base by
    # 2020 census population, not the whole county's base (which made 9 newly split counties' growth negative)
    cp20 = collections.Counter()
    for k, u in units.items():
        if u["unit_type"] == "piece" and k not in tbase:
            cp20[u["county_fips"]] += float(u["pop2020"])
    for k, u in units.items():
        b0 = float(est[u["county_fips"]][0])
        comp[k]["pop_base2020"] = tbase[k] if k in tbase else b0 * float(u["pop2020"]) / cp20[u["county_fips"]] \
            if u["unit_type"] == "piece" and cp20[u["county_fips"]] else b0
    # subareas: 2020 count, estimates base and 2025 estimate from their tracts; 2025 rounded by largest remainder within
    # each piece, so a piece's subareas add up to its 2025 estimate
    s20, sbase, s25 = collections.Counter(), collections.Counter(), collections.Counter()
    # (3.0: sub-districts cover whole metro counties too, so tract estimates come from every metro county's file)
    trm = {r["tract_geoid"]: (int(r["pop2020"]), float(r["est_base2020"]), float(r["pop2025_est"]))
           for r in csv.DictReader(open(os.path.join(R, "pieces", "tract_pop2025_metro.csv")))}
    for g, pt in part_of.items():
        if g in trm:
            s20[pt] += trm[g][0]; sbase[pt] += trm[g][1]; s25[pt] += trm[g][2]
        elif g in tre:
            s20[pt] += tre[g][1]; sbase[pt] += tre[g][2]; s25[pt] += tre[g][3]
    ppop = {}
    for p in {pt[1] for pt in parts}:
        ss = [pt for pt in parts if pt[1] == p]
        tot = round(comp[p]["pop2025"]); raw = sum(s25[pt] for pt in ss) or 1
        x = {pt: s25[pt] * tot / raw for pt in ss}; al = {pt: int(x[pt]) for pt in ss}
        for pt in sorted(ss, key=lambda pt: -(x[pt] - al[pt]))[:tot - sum(al.values())]:
            al[pt] += 1
        ppop.update(al)
    for sa in sub_piece:
        scomp[sa]["pop2020"] = scomp[sa]["pop_base2020"] = scomp[sa]["pop2025"] = 0.0
    for pt in parts:
        sa = pt[0]
        scomp[sa]["pop2020"] += float(s20[pt]); scomp[sa]["pop_base2020"] += sbase[pt]; scomp[sa]["pop2025"] += float(ppop[pt])
    # community areas: the same from the tract estimates of every metro county (tract_pop2025_metro.csv), the 2025 estimate
    # rounded within each parent (subarea, or county without subareas) so a parent's areas add up to it
    c20, cbase, c25, cpar = collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(list)
    for g, k in comm_of.items():
        c20[k] += trm[g][0]; cbase[k] += trm[g][1]; c25[k] += trm[g][2]
    for k, h in comm_head.items():
        cpar[h["parent_id"]].append(k)
    for p, ks in cpar.items():
        ks.sort(); tot = round((scomp[p] if p in scomp else comp[p])["pop2025"]); raw = sum(c25[k] for k in ks) or 1
        x = {k: c25[k] * tot / raw for k in ks}; al = {k: int(x[k]) for k in ks}
        for k in sorted(ks, key=lambda k: -(x[k] - al[k]))[:tot - sum(al.values())]:
            al[k] += 1
        for k in ks:
            ccomp[k]["pop2020"] = float(c20[k]); ccomp[k]["pop_base2020"] = cbase[k]; ccomp[k]["pop2025"] = float(al[k])

    # land area: 2020 Gazetteer tracts (square miles)
    z = zipfile.ZipFile(bx.fetch(GAZ))
    land, sland, cland = collections.Counter(), collections.Counter(), collections.Counter()
    with z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [c.strip() for c in next(r)]
        gi, li, yi, xi = h.index("GEOID"), h.index("ALAND_SQMI"), h.index("INTPTLAT"), h.index("INTPTLONG")
        tland, tpts = {}, {}
        for row in r:
            if row[gi] in unit_of:
                tland[row[gi]] = float(row[li]); tpts[row[gi]] = (float(row[xi]), float(row[yi]))
            if row[gi] in unit_of:
                land[unit_of[row[gi]]] += float(row[li])
            if row[gi] in sub_of:
                sland[sub_of[row[gi]]] += float(row[li])
            if row[gi] in comm_of:
                cland[comm_of[row[gi]]] += float(row[li])
    for k in units:
        comp[k]["land_sqmi"] = land[k]
    for sa in sub_piece:
        scomp[sa]["land_sqmi"] = sland[sa]
    for k in comm_head:
        ccomp[k]["land_sqmi"] = cland[k]
    # land use (release 2.2; regions/pieces/build_land_use.py): parks and institutional land, as each tract's share of its
    # land polygon times its Gazetteer land; residential land is the rest. Only where every tract of the area is measured
    # (the covered metro areas), else missing
    lu_rows = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(R, "pieces", "tract_land_use.csv")))}
    INST = ("military", "airport", "prison", "campus", "hospital", "cemetery", "civic")
    lu_cov = {r["tract_geoid"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_community.csv")))}
    def lu_of(t):
        r = lu_rows.get(t)
        if r is None:   # a covered tract without a land polygon is all water; outside the covered metros, unmeasured
            return (0.0, 0.0, tland.get(t, 0.0)) if t in lu_cov else None
        L_ = max(1, int(r["land_m2"])); g = tland.get(t, 0.0)
        pk = min(1.0, int(r["park_m2"]) / L_); ins = min(1.0 - pk, sum(int(r[c + "_m2"]) for c in INST) / L_)
        return g * pk, g * ins, g * max(0.0, 1.0 - pk - ins)
    for grp, cmp_ in ((unit_of, comp), (sub_of, scomp), (comm_of, ccomp)):
        acc, miss = collections.defaultdict(lambda: [0.0, 0.0, 0.0]), set()
        for t, k in grp.items():
            v = lu_of(t)
            if v is None:
                miss.add(k); continue
            for i in range(3):
                acc[k][i] += v[i]
        for k in cmp_:
            ok = k in acc and k not in miss
            cmp_[k]["park_sqmi"], cmp_[k]["inst_sqmi"], cmp_[k]["resland_sqmi"] = (acc[k] if ok else (None, None, None))

    # ACS: sum tracts to units; a unit's component is missing only if no tract has an estimate
    missing_tracts = collections.Counter()
    by_table = collections.defaultdict(list)
    for name, (t, vs) in ACS_COMP.items():
        by_table[t].append((name, vs))
    per_tract = {}
    for t, items in sorted(by_table.items()):
        data = bk.acs_table(t, tracts)
        if t in ("B08301", "B08013", "B01001"):
            per_tract[t] = data
        for name, vs in items:
            s = collections.Counter(); seen = set(); gs = [(collections.Counter(), set()) for _ in TG]
            for g, d in data.items():
                vals = [d.get(f"{t}_{v}") for v in vs]
                if all(x is not None for x in vals):
                    s[unit_of[g]] += sum(vals); seen.add(unit_of[g])
                    for (of, _), (ss_, sseen) in zip(TG, gs):
                        if g in of:
                            ss_[of[g]] += sum(vals); sseen.add(of[g])
                else:
                    missing_tracts[name] += 1
            for k in units:
                comp[k][name] = s[k] if k in seen else None  # tracts without an estimate (mostly empty tracts) count as 0
            for (_, gc), (ss_, sseen) in zip(TG, gs):
                for sa in gc:
                    gc[sa][name] = ss_[sa] if sa in sseen else None
        print(f"ACS {t}: {len(data):,} tracts", flush=True)
    # commuters (workers not working from home) only in tracts with an aggregate travel time, to match its numerator
    commuters, seen, gs = collections.Counter(), set(), [(collections.Counter(), set()) for _ in TG]
    for g, d in per_tract["B08013"].items():
        w = per_tract["B08301"].get(g, {})
        if d.get("B08013_001") is not None and w.get("B08301_001") is not None and w.get("B08301_021") is not None:
            commuters[unit_of[g]] += w["B08301_001"] - w["B08301_021"]; seen.add(unit_of[g])
            for (of, _), (scom, sseen) in zip(TG, gs):
                if g in of:
                    scom[of[g]] += w["B08301_001"] - w["B08301_021"]; sseen.add(of[g])
    for k in units:
        comp[k]["acs_commuters"] = commuters[k] if k in seen else None
    for (_, gc), (scom, sseen) in zip(TG, gs):
        for sa in gc:
            gc[sa]["acs_commuters"] = scom[sa] if sa in sseen else None
    # life expectancy and upward mobility (outcome_sources.py), weighted by residents and by children counted
    import outcome_sources as osrc
    tpop = {g: d.get("B01001_001") or 0.0 for g, d in per_tract["B01001"].items()}
    rel = osrc.overlaps()
    le, le_notes = osrc.life_expectancy(tracts, tpop, rel)
    mob, mob_notes = osrc.mobility(tracts, tpop, rel)
    ec, ec_notes = osrc.connectedness(set(tracts), tpop)
    chr_r = osrc.chr_rates(); fa, fa_notes = osrc.food_access()
    hp, hp_notes = osrc.hpsa_primary_care(tpts); sv, sv_notes = osrc.svi_themes()
    print("primary-care HPSAs:", hp_notes, "; SVI:", sv_notes, flush=True)
    print("food access:", fa_notes, "; CHR counties with rates:", len(chr_r), flush=True)
    print("life expectancy:", dict(le_notes), "\nupward mobility:", dict(mob_notes), "\neconomic connectedness:", dict(ec_notes), flush=True)
    oc, soc, coc = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for g in tracts:
        k, sa, ca = unit_of[g], sub_of.get(g), comm_of.get(g)
        add = {}
        if g in le and tpop.get(g, 0) > 0:
            add["le_weight"] = tpop[g]; add["le_sum"] = le[g] * tpop[g]
        if g in mob and mob[g][1] > 0:
            add["mob_weight"] = mob[g][1]; add["mob_sum"] = mob[g][0] * mob[g][1]
        if g in ec and ec[g][1] > 0:
            add["ec_weight"] = ec[g][1]; add["ec_sum"] = ec[g][0] * ec[g][1]
        cr = chr_r.get(g[:5], {})
        for q in ("pd", "od", "su"):   # (not k: k is the tract's unit here)
            if q in cr and tpop.get(g, 0) > 0:
                add[f"chr_{q}_w"] = tpop[g]; add[f"chr_{q}_s"] = cr[q] * tpop[g]
        if g in fa:
            add["fa_pop"], add["fa_la"] = fa[g][0], fa[g][1]
        if g in tpts and tpop.get(g, 0) > 0:
            add["hp_pop"] = tpop[g]; add["hp_in"] = tpop[g] if g in hp else 0.0
        if g in sv and sv[g][0] > 0:
            add["svi_w"] = sv[g][0]; add["svi1_s"], add["svi2_s"], add["svi4_s"] = (sv[g][0] * x for x in sv[g][1:])
        for n, v in add.items():
            oc[k][n] += v
            if sa:
                soc[sa][n] += v
            if ca:
                coc[ca][n] += v
    for k in units:
        for n in OUT_COMP:
            comp[k][n] = oc[k][n]
    for sa in sub_piece:
        for n in OUT_COMP:
            scomp[sa][n] = soc[sa][n]
    for ca in comm_head:
        for n in OUT_COMP:
            ccomp[ca][n] = coc[ca][n]
    # CDC PLACES (adults x prevalence) and settlement type (residents by type of their tract)
    pl, pl_notes = tsrc.places(tracts)
    st_ex = {}
    st, st_notes = tsrc.settlement(tracts, tpop, tland, tpts, county_of=lambda g: units[unit_of[g]]["county_fips"], extra=st_ex)   # CT: planning regions
    st_metro = {g: comm_head[comm_of[g]]["metro"] for g in tracts if comm_of.get(g) in comm_head and comm_head[comm_of[g]]["metro"]}
    st2, st_town = sv2.refine(st, st_metro, tpop, tland, tpts, st_ex["dens"], st_ex["jobs"], sv2.cbd_tracts())
    print("settlement (nine classes, covered metros):", dict(collections.Counter(st2[g] for g in st_metro)), "satellite towns:", len(set(st_town.values())), flush=True)
    print("PLACES:", dict(pl_notes), "\nsettlement:", dict(st_notes), flush=True)
    xc, sxc, cxc = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for g in tracts:
        k, sa, ca = unit_of[g], sub_of.get(g), comm_of.get(g)
        add = {}
        if g in pl and len(pl[g][1]) == len(tsrc.PLACES_MEASURES):
            ad = pl[g][0]; add["places_adults"] = ad
            for m_, v in pl[g][1].items():
                add[f"places_{m_}"] = ad * v / 100
        add[f"settle_{st[g]}"] = tpop.get(g, 0.0); add[f"settle2_{st2[g]}"] = tpop.get(g, 0.0)
        for n, v in add.items():
            xc[k][n] += v
            if sa:
                sxc[sa][n] += v
            if ca:
                cxc[ca][n] += v
    for k in units:
        for n in PLACES_COMP + SETTLE_COMP + SETTLE2_COMP:
            comp[k][n] = xc[k][n] if (n.startswith("settle") or xc[k]["places_adults"]) else None
    for sa in sub_piece:
        for n in PLACES_COMP + SETTLE_COMP + SETTLE2_COMP:
            scomp[sa][n] = sxc[sa][n] if (n.startswith("settle") or sxc[sa]["places_adults"]) else None
    for ca in comm_head:
        for n in PLACES_COMP + SETTLE_COMP + SETTLE2_COMP:
            ccomp[ca][n] = cxc[ca][n] if (n.startswith("settle") or cxc[ca]["places_adults"]) else None

    # presidential votes and religion (build_politics.py): tract sums
    import gzip
    pc, spc, cpc = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for r in csv.DictReader(gzip.open(POL_FILE, "rt")):
        g = r["tract"]
        if g not in unit_of:
            continue
        k, sa, ca = unit_of[g], sub_of.get(g), comm_of.get(g)
        for n, src in POL_COMP.items():
            v = float(r[src[0]]) - float(r[src[1]]) if isinstance(src, tuple) else float(r[src])
            pc[k][n] += v
            if sa:
                spc[sa][n] += v
            if ca:
                cpc[ca][n] += v
    for k in units:
        for n in POL_COMP:
            comp[k][n] = pc[k][n]
    for sa in sub_piece:
        for n in POL_COMP:
            scomp[sa][n] = spc[sa][n]
    for ca in comm_head:
        for n in POL_COMP:
            ccomp[ca][n] = cpc[ca][n]

    # QCEW 2025: total, government, supersectors
    for r in csv.DictReader(open(os.path.join(R, "data", f"qcew_{QCEW_YEAR}_units.csv"))):
        k = r["unit_id"]; c = comp[k]; e = num(r["emplvl"])
        if r["level"] == "total":
            c["qcew_estabs"] = num(r["estabs"]); c["qcew_jobs"] = e; c["qcew_wages"] = num(r["total_wages"])
            c["qcew_job_weeks"] = None if e is None else e * 52
        elif r["level"] == "ownership" and r["own_code"] == "5":
            c["_private"] = e
        elif r["level"] == "supersector" and r["own_code"] == "5":
            c[f"qcew_jobs_{r['industry_code']}"] = e
    # (2026-12-19 review) cells BLS withholds are estimated from what it publishes: the withheld ownerships share the total
    # less the published ones, and the withheld supersectors share the private total less the published ones, each by its
    # national total (published cells), so a county with one withheld cell no longer blanks its metro's industry shares
    own = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", f"qcew_{QCEW_YEAR}_units.csv"))):
        if r["level"] == "ownership":
            own[r["unit_id"]][r["own_code"]] = num(r["emplvl"])
    nat_own, nat_ss = collections.Counter(), collections.Counter()
    for k in units:
        for o, v in own[k].items():
            nat_own[o] += v or 0.0
        for s in SUPERSECTORS:
            nat_ss[s] += comp[k].get(f"qcew_jobs_{s}") or 0.0
    def share_out(resid, keys, nat):
        w = sum(nat[x] for x in keys) or len(keys)
        return {x: max(0.0, resid) * (nat[x] if sum(nat[y] for y in keys) else 1.0) / w for x in keys}
    QCEW_FILLED = collections.Counter()
    for k in units:
        c = comp[k]; pv = c.pop("_private", None); tot = c["qcew_jobs"]
        if tot is not None and pv is None and own[k]:
            wh = [o for o, v in own[k].items() if v is None]
            if "5" in wh:
                pv = share_out(tot - sum(v for v in own[k].values() if v is not None), wh, nat_own)["5"]; QCEW_FILLED["private"] += 1
        c["qcew_jobs_gov"] = None if tot is None or pv is None else tot - pv  # total - private
        if tot is not None:
            for s in SUPERSECTORS:
                if f"qcew_jobs_{s}" not in c:
                    c[f"qcew_jobs_{s}"] = 0.0  # no row: no private jobs in that supersector
            wh = [s for s in SUPERSECTORS if c[f"qcew_jobs_{s}"] is None]
            if wh and pv is not None:
                for s, v in share_out(pv - sum(c[f"qcew_jobs_{x}"] for x in SUPERSECTORS if x not in wh), wh, nat_ss).items():
                    c[f"qcew_jobs_{s}"] = v
                QCEW_FILLED["supersector cells"] += len(wh)
    print("QCEW withheld cells estimated:", dict(QCEW_FILLED), flush=True)
    # pieces of a county: sectors and total are shared among them by different keys, so each county's pieces are raked to
    # their own totals and the county's sector totals (2026-12-19 review)
    byc = collections.defaultdict(list)
    for k, u in units.items():
        if u["unit_type"] == "piece" and comp[k]["qcew_jobs"] is not None:
            byc[u["county_fips"]].append(comp[k])
    for c_, ks in byc.items():
        par = {n: (None if any(x[n] is None for x in ks) else sum(x[n] for x in ks)) for n in SECT + ["qcew_jobs"]}
        rake_sectors(ks, par)
    # BEA, latest year: 2025 since 2026-12-02 (combined areas: kept apart, used where a level holds all their members)
    combos = collections.defaultdict(set)
    for r in csv.DictReader(open(os.path.join(R, "data", "bea_units.csv"))):
        if r["method"].startswith("bea_combined_area"):
            combos[r["method"].split()[1]].add(r["unit_id"])
        for name, (t, l) in BEA_COMP.items():
            if r["table"] == t and r["line"] == l and r["method"] in ("published", "allocated"):
                comp[r["unit_id"]][name] = num(r["value"])
    combo_val = collections.defaultdict(dict)
    for t in sorted({t for t, _ in BEA_COMP.values()}):
        data, _, _ = ab.load(t, set(combos))
        for name, (t2, l) in BEA_COMP.items():
            if t2 == t:
                for cb in combos:
                    combo_val[cb][name] = data.get(cb, {}).get(l)
    # (2026-12-19 review) a BEA combined area (Virginia county-city areas, Maui + Kalawao) is shared among its members as
    # the pillars share it: GDP and earnings by QCEW wages, income, transfers and population by residents (estimated)
    for cb, ms in combos.items():
        wg = {m: comp[m]["qcew_wages"] or 0.0 for m in ms}; pp = {m: comp[m]["pop2025"] or 0.0 for m in ms}
        for name in BEA_COMP:
            v = combo_val[cb].get(name); w = wg if name in ("bea_gdp", "bea_gdp_real", "bea_earnings_pow") and sum(wg.values()) else pp
            for m in ms:
                comp[m][name] = None if v is None or not sum(w.values()) else v * w[m] / sum(w.values())
    print("BEA combined areas shared among members:", len(combos), "areas,", sum(len(ms) for ms in combos.values()), "units", flush=True)
    combos, combo_of = collections.defaultdict(set), {}

    names = ["pop2020", "pop2025", "pop_base2020", "land_sqmi", "park_sqmi", "inst_sqmi", "resland_sqmi"] + list(ACS_COMP) + ["acs_commuters"] + list(OUT_COMP) + PLACES_COMP + SETTLE_COMP + SETTLE2_COMP + list(POL_COMP) + ["qcew_estabs", "qcew_jobs", "qcew_wages",
             "qcew_job_weeks", "qcew_jobs_gov"] + [f"qcew_jobs_{s}" for s in SUPERSECTORS] + list(BEA_COMP)
    with open(os.path.join(HERE, "components_units.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["unit_id"] + names)
        for k in sorted(units):
            w.writerow([k] + ["" if comp[k][n] is None else round(comp[k][n], 3) for n in names])

    # subareas: a piece's QCEW and BEA figures shared among its subareas by subarea keys (regions/keys/keys_subareas.csv,
    # the allocation keys one level down), as a county's are shared among its pieces; a key with no value in the piece
    # falls back to population
    skey = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys_subareas.csv"))):
        skey[r["key_id"]][(r["subarea_id"], r["piece_id"])] = float(r["value"])
    def keyed(key_ids):
        return {pt: sum(skey[k].get(pt, 0.0) for k in key_ids) for pt in parts}
    SS_NAICS = {"1011": ["11", "21"], "1012": ["23"], "1013": ["31-33"], "1021": ["22", "42", "44-45", "48-49"], "1022": ["51"],
                "1023": ["52", "53"], "1024": ["54", "55", "56"], "1025": ["61", "62"], "1026": ["71", "72"], "1027": ["81"]}
    SKEY = {"qcew_estabs": ["est_total"], "qcew_jobs": ["jobs_total"], "qcew_wages": ["wages_total"],
            "qcew_jobs_gov": ["jobs_federal", "jobs_state_local"], "bea_gdp": ["wages_total"], "bea_gdp_real": ["wages_total"],
            "bea_earnings_pow": ["wages_total"], "bea_transfers": ["res_social_security_income", "res_ssi_pa_income"],
            "bea_personal_income": ["res_wage_selfemp_income", "res_dir_income", "res_social_security_income", "res_ssi_pa_income"]}
    SKEY.update({f"qcew_jobs_{s}": [f"jobs_private_{n}" for n in SS_NAICS[s]] if s in SS_NAICS else ["jobs_private_total"] for s in SUPERSECTORS})
    spop = {pt: float(ppop[pt]) for pt in parts}
    by_piece = collections.defaultdict(list)
    for pt in parts:
        by_piece[pt[1]].append(pt)
    partv = collections.defaultdict(dict)
    for n in [x for x in names if x.startswith("qcew_") or x in BEA_COMP]:
        if n == "qcew_job_weeks":
            continue
        kv = spop if n == "bea_population" else keyed(SKEY[n])
        for p, ss in by_piece.items():
            v = comp[p][n]; t = sum(kv[pt] for pt in ss); w = kv if t > 0 else spop; t = t if t > 0 else sum(spop[pt] for pt in ss)
            for pt in ss:
                partv[pt][n] = None if v is None else v * w[pt] / t if t else None
    for p, ss in by_piece.items():
        rake_sectors([partv[pt] for pt in ss], comp[p])
    for n in [x for x in names if x.startswith("qcew_") or x in BEA_COMP]:
        if n == "qcew_job_weeks":
            continue
        acc = {}
        for pt, d in partv.items():
            x = d.get(n)
            acc[pt[0]] = x if pt[0] not in acc else (None if acc[pt[0]] is None or x is None else acc[pt[0]] + x)
        for sa in sub_piece:
            scomp[sa][n] = acc.get(sa)
    for sa in sub_piece:
        j = scomp[sa]["qcew_jobs"]; scomp[sa]["qcew_job_weeks"] = None if j is None else j * 52
    with open(os.path.join(HERE, "components_subareas.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["subarea_id", "piece_id"] + names)
        for sa in sorted(sub_piece):
            w.writerow([sa, sub_piece[sa]] + ["" if scomp[sa][n] is None else round(scomp[sa][n], 3) for n in names])

    # community areas (release 1.9): their parent's (subarea's or unit's) QCEW and BEA figures shared among them by the
    # community keys (regions/keys/keys_communities.csv) in the same way. Modelled: jobs are LODES counts at the workplace,
    # but pay, output and income are the parent's, shared by its areas' jobs, wage-weighted jobs and residents' income
    ckey = {}
    with open(os.path.join(R, "keys", "keys_communities.csv")) as fh:
        rr = csv.DictReader(fh); need = sorted({k for ks in SKEY.values() for k in ks})
        for r in rr:
            ckey[r["community_id"]] = {k: float(r[k]) for k in need}
    cpop = {k: ccomp[k]["pop2025"] for k in comm_head}
    for n in [x for x in names if x.startswith("qcew_") or x in BEA_COMP]:
        if n == "qcew_job_weeks":
            continue
        kv = cpop if n == "bea_population" else {k: sum(ckey.get(k, {}).get(x, 0.0) for x in SKEY[n]) for k in comm_head}
        for p, ks in cpar.items():
            v = (scomp[p] if p in scomp else comp[p])[n]; t = sum(kv[k] for k in ks); w = kv if t > 0 else cpop
            t = t if t > 0 else sum(cpop[k] for k in ks)
            for k in ks:
                ccomp[k][n] = None if v is None else v * w[k] / t if t else None
                # (2026-12-19 review) income shared by residents' income keys: an area with residents but no income key
                # (group quarters; Suffolk tracts the ACS file leaves out) is left blank rather than shown as $0
                if n in ("bea_personal_income", "bea_transfers") and t > 0 and kv is not cpop and not kv[k] and cpop[k] > 0:
                    ccomp[k][n] = None
    for p, ks in cpar.items():
        rake_sectors([ccomp[k] for k in ks], scomp[p] if p in scomp else comp[p])
    for k in comm_head:
        j = ccomp[k]["qcew_jobs"]; ccomp[k]["qcew_job_weeks"] = None if j is None else j * 52
    with open(os.path.join(HERE, "components_communities.csv"), "w", newline="") as fh:   # QCEW and BEA columns modelled
        cn = names
        w = csv.writer(fh); w.writerow(["community_id", "parent_id"] + cn)
        for k in sorted(comm_head):
            w.writerow([k, comm_head[k]["parent_id"]] + ["" if ccomp[k][n] is None else round(ccomp[k][n], 3) for n in cn])

    def summed(members, bea_skip=(), lenient=False):
        """component sums over members: atlas units, or subareas (the parts of units split between districts)"""
        out = {}
        ms = set(members)
        C = lambda m: comp[m] if m in comp else scomp[m] if m in scomp else ccomp[m]
        for n in names:
            if n in BEA_COMP:
                vs, used = [], set()
                for m in members:
                    if m[:2] in bea_skip:
                        continue
                    cb = combo_of.get(m)
                    if cb is None:
                        vs.append(C(m)[n])
                    elif cb not in used:
                        used.add(cb); vs.append(combo_val[cb].get(n) if combos[cb] <= ms else None)
            else:
                vs = [C(m)[n] for m in members]
                if lenient:  # national row: an ACS gap in a tiny unit (Kalawao) should not blank the US
                    vs = [v for v in vs if v is not None] or [None]
            out[n] = None if any(v is None for v in vs) else sum(vs)
        return out

    RATE_OVER = collections.Counter()
    def indicators(c):
        row = {}
        for iid, _, unit, kind, nu, de, sc, *_ in CATALOGUE:
            if kind in ("median", "gini"):
                pre = nu.rstrip("*"); bins = sorted(n for n in names if n.startswith(pre))
                vals = [c[b] for b in bins]
                inc = "inc" in pre
                v = None if any(x is None for x in vals) else median_from(vals, INC_EDGES if inc else VAL_EDGES, c.get("acs_hh_income_agg" if inc else "acs_home_value_agg"),
                                                                          OPEN_W["inc" if inc else "val"]) if kind == "median" \
                    else gini_from(vals, INC_EDGES, c["acs_hh_income_agg"])
                row[iid] = "" if v is None else round(v) if kind == "median" else round(v, 3)
            elif kind == "count":
                row[iid] = "" if c[nu] is None else round(c[nu])
            else:
                n_, d_ = c[nu], c[de]
                if n_ is None or not d_:
                    row[iid] = ""
                elif iid == "turnout_2024" and not n_:
                    row[iid] = ""   # no presidential votes recorded (Puerto Rico, uninhabited areas): not 0%
                else:
                    v = (n_ / d_ - 1) * sc if kind == "change" else n_ / d_ * sc
                    # (2026-12-19 review) a share over 100% comes from a numerator and denominator that do not match
                    # (votes cast where voters live elsewhere, congregations counted where they meet): left blank
                    if unit == "%" and kind == "rate" and v > 100.5:
                        row[iid] = ""; RATE_OVER[iid] += 1; continue
                    row[iid] = round(v) if unit.startswith("$") or unit == "per sq mi" else round(v, 1 if unit == "minutes" else 2)
        return row

    # levels
    M = os.path.join(R, "metros")
    xw = list(csv.DictReader(open(os.path.join(M, "crosswalk_unit_metro.csv"))))
    D = {r["district_id"]: r for r in csv.DictReader(open(os.path.join(M, "districts.csv")))}
    S = {r["subregion_id"]: r for r in csv.DictReader(open(os.path.join(M, "subregions.csv")))}
    dmem, smem, cmem, ctitle = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list), {}
    # a unit split between districts (geography release 1.8) adds to each by its subareas there; a subarea split between
    # them, or a split unit without subareas (release 1.9: districts drawn from community areas), by its community areas
    xsp, xcp = os.path.join(M, "crosswalk_subarea_metro.csv"), os.path.join(M, "crosswalk_community_metro.csv")
    xs = list(csv.DictReader(open(xsp))) if os.path.exists(xsp) else []
    xc = list(csv.DictReader(open(xcp))) if os.path.exists(xcp) else []
    split_u = {r["unit_id"] for r in xw if r.get("split") == "True"} | {r["unit_id"] for r in xs}
    split_s = {r["subarea_id"] for r in xs if r.get("split") == "True"}
    for r in xw:
        cmem[r["cbsa"]].append(r["unit_id"])
        if r["unit_id"] in split_u:
            continue
        dmem[r["district_id"]].append(r["unit_id"])
        if r["subregion_id"]:
            smem[r["subregion_id"]].append(r["unit_id"])
    for r in xs:
        if r["subarea_id"] in split_s:
            continue
        dmem[r["district_id"]].append(r["subarea_id"])
        if r["subregion_id"]:
            smem[r["subregion_id"]].append(r["subarea_id"])
    for r in xc:
        if r["parent_id"] in split_s or (r["parent_id"] == r["unit_id"] and r["unit_id"] in split_u):
            dmem[r["district_id"]].append(r["community_id"])
            if r["subregion_id"]:
                smem[r["subregion_id"]].append(r["community_id"])
    for d in D.values():
        ctitle[d["cbsa"]] = d["cbsa_title"]
    iids = [c[0] for c in CATALOGUE]
    levels = {
        "units": [({"unit_id": k, "unit_type": u["unit_type"], "name": u["unit_name"], "county_fips": u["county_fips"], "state": u["state"]},
                   [k]) for k, u in sorted(units.items())],
        "districts": [({"district_id": k, "name": d["name"], "cbsa": d["cbsa"], "subregion_id": d["subregion_id"],
                        "district_view": d["district_view"], "units": d["units"], "work_inside": d["work_inside"]}, dmem[k]) for k, d in sorted(D.items())],
        "subregions": [({"subregion_id": k, "name": s["name"], "cbsa": s["cbsa"], "units": s["units"], "districts": s["districts"],
                         "work_inside": s["work_inside"]}, smem[k]) for k, s in sorted(S.items())],
        "metros": [({"cbsa": c, "name": ctitle[c], "units": len(ms)}, ms) for c, ms in sorted(cmem.items())],
    }
    # combined statistical areas holding a covered metro (2026-12-27, the Metro Viewer's CSA level): every atlas unit of
    # every member CBSA, covered or not (regions/metros/csa_counties.csv, from build_csas.py)
    csp = os.path.join(M, "csa_counties.csv")
    if os.path.exists(csp):
        csm, csn = collections.defaultdict(list), {}
        for r in csv.DictReader(open(csp)):
            csn[r["csa"]] = r["csa_name"]
            csm[r["csa"]] += [x for x in r["unit_ids"].split(";") if x and x in units]
        levels["csas"] = [({"csa": c, "name": csn[c], "units": len(ms)}, sorted(set(ms))) for c, ms in sorted(csm.items())]
    ctys = collections.defaultdict(list)
    for k, u in units.items():
        if u["unit_type"] == "piece":
            ctys[u["county_fips"]].append(k)
    levels["counties"] = [({"county_fips": c, "name": f"{units[ms[0]]['county']}, {units[ms[0]]['state']}", "units": len(ms)}, sorted(ms))
                          for c, ms in sorted(ctys.items())]
    sj = {f["properties"]["subarea_id"]: f["properties"] for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]}
    levels["subareas"] = [({"subarea_id": sa, "name": sj[sa]["name"], "piece_id": sub_piece[sa], "county_fips": sa[:5], "puma_geoid": sj[sa]["puma_geoid"]},
                           None) for sa in sorted(sub_piece)]
    levels["communities"] = [({"community_id": k, "name": h["name"], "parent_id": h["parent_id"], "metro": h["metro"], "kind": h["kind"]}, None)
                             for k, h in sorted(comm_head.items())]
    blanks, land_of = {}, {}
    for lvl, rows in levels.items():
        out = []
        for head, ms in rows:
            c = summed(ms) if ms is not None else scomp[head["subarea_id"]] if "subarea_id" in head else ccomp[head["community_id"]]
            ind = indicators(c)
            sh = {t: c[f"settle_{t}"] or 0 for t in tsrc.SETTLEMENT}
            ind["settlement_type"] = max(tsrc.SETTLEMENT, key=lambda t: sh[t]) if sum(sh.values()) else ""
            sh2 = {t: c[f"settle2_{t}"] or 0 for t in sv2.SETTLEMENT2}
            ind["settlement2_type"] = max(sv2.SETTLEMENT2, key=lambda t: sh2[t]) if sum(sh2.values()) else ""
            out.append({**head, **ind})
            land_of.setdefault(lvl, {})[head[list(head)[0]]] = round(c["land_sqmi"], 3) if c["land_sqmi"] is not None else None
        with open(os.path.join(HERE, f"indicators_{lvl}.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
        blanks[lvl] = {i: sum(r[i] == "" for r in out) for i in iids}
        print(f"{lvl}: {len(out):,} rows", flush=True)
    print("rates over 100% left blank:", dict(RATE_OVER), flush=True)
    # national row: every unit (BEA without Puerto Rico, which it does not cover)
    # (2026-12-01) the 50 states and DC, as the pillar views' national figures (Puerto Rico had been counted outside BEA)
    us_units = sorted(u for u in units if u[:2] != "72")
    us = {"area": "United States (50 states and DC)", "units": len(us_units),
          **indicators({**summed(us_units, lenient=True), **national_qcew()})}
    with open(os.path.join(HERE, "indicators_us.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(us)); w.writeheader(); w.writerow(us)
    # one compact file for the map: catalogue with themes, then values in catalogue order per area and level
    theme_of = {i: t for t, ids in THEMES for i in ids}
    assert set(theme_of) == set(iids), set(iids) ^ set(theme_of)
    order = [i for _, ids in THEMES for i in ids]
    cat = {c[0]: c for c in CATALOGUE}
    vals = lambda r: [None if r[i] == "" else r[i] for i in order]
    mreg = {m["id"]: m for m in MEASURES["measures"]}
    js = {"catalogue": [{"id": i, "label": cat[i][1], "unit": cat[i][2], "kind": cat[i][3], "source": cat[i][7], "year": cat[i][8],
                         "theme": theme_of[i], "layer": mreg[i]["layer"], "group": mreg[i]["group"], "rollup": mreg[i]["rollup"],
                         "tier": mreg[i]["tier"]} for i in order], "us": vals(us), "levels": {},
          "with_pieces": {lvl: sorted(head[list(head)[0]] for head, ms in rows if any(m not in units or units[m]["unit_type"] == "piece" for m in ms))
                          for lvl, rows in levels.items() if lvl not in ("units", "subareas", "communities")}}
    keycol = {"units": "unit_id", "districts": "district_id", "subregions": "subregion_id", "metros": "cbsa", "counties": "county_fips",
              "subareas": "subarea_id", **({"csas": "csa"} if "csas" in levels else {})}
    for lvl, kc in keycol.items():
        js["levels"][lvl] = {r[kc]: vals(r) for r in csv.DictReader(open(os.path.join(HERE, f"indicators_{lvl}.csv")))}
        for r in js["levels"][lvl].values():
            for j, v in enumerate(r):
                if v is not None:
                    r[j] = float(v) if "." in v else int(v)
    # settlement type per area: the type of tract holding the most residents (categorical, not added up); since
    # typologies release B (2026-12-18) the Metro Viewer shows the nine-class type (regions/typologies/settlement_v2.py)
    js["settlement"] = {"types": sv2.SETTLEMENT2, "labels": [sv2.LABEL2[t] for t in sv2.SETTLEMENT2],
                        "rule": "the nine-class settlement type of tract holding the most residents (ACS 2020-2024)", "levels": {}}
    for lvl, kc in keycol.items():
        js["settlement"]["levels"][lvl] = {r[kc]: sv2.SETTLEMENT2.index(r["settlement2_type"]) for r in csv.DictReader(open(os.path.join(HERE, f"indicators_{lvl}.csv")))
                                           if r["settlement2_type"]}
    js["land_sqmi"] = {k: v for k, v in land_of.items() if k in keycol}   # land area per area and level (square miles); community
    # areas are left out of indicators.json: they go in per-metro files (build_community_files.py)
    json.dump(js, open(os.path.join(HERE, "indicators.json"), "w"), separators=(",", ":"))
    print(f"indicators.json {os.path.getsize(os.path.join(HERE, 'indicators.json')) / 1e6:.1f} MB", flush=True)
    with open(os.path.join(HERE, "indicator_catalogue.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["indicator_id", "label", "unit", "kind", "numerator", "denominator", "scale", "source", "year"])
        w.writerows(CATALOGUE)

    # checks: levels add up (counts), every unit in one district per covered area, totals
    tot = lambda lvl, i: sum(float(r[i]) for r in csv.DictReader(open(os.path.join(HERE, f"indicators_{lvl}.csv"))) if r[i] != "")
    us_pop = tot("units", "pop2025")
    cov = sum(comp[k]["pop2025"] for ms in cmem.values() for k in ms)
    bad = []
    for lvl in ("districts", "metros"):
        if abs(tot(lvl, "pop2025") - cov) > 1:
            bad.append(f"{lvl} pop2025 {tot(lvl, 'pop2025'):,.0f} vs covered units {cov:,.0f}")
    for n in ("pop2025", "pop2020", "acs_pop", "qcew_jobs", "qcew_wages", "bea_gdp", "bea_personal_income", "land_sqmi"):
        worst = 0.0
        # (3.0: sub-districts can span units, so they are checked against all the units they cover together)
        # (a sub-district that touches a unit without a value, such as a Virginia BEA combined area, is left blank, so
        # it and every unit and sub-district linked to it are left out of the comparison)
        su = collections.defaultdict(set)
        for pt in parts:
            su[pt[0]].add(pt[1])
        bs = {sa for sa in sub_piece if scomp[sa][n] is None}; bu = set()
        while True:
            nbu = bu | {u for sa in bs for u in su[sa]}; nbs = bs | {sa for sa in sub_piece if su[sa] & nbu}
            if nbu == bu and nbs == bs:
                break
            bu, bs = nbu, nbs
        pv = sum(comp[p][n] or 0 for p in by_piece if p not in bu); sv = sum(scomp[sa][n] or 0 for sa in sub_piece if sa not in bs)
        worst = abs(sv - pv) / pv if pv else 0.0
        if worst > 1e-6:
            bad.append(f"subareas {n} off their piece by up to {worst:.2e}")
    for n in ("pop2025", "pop2020", "acs_pop", "land_sqmi"):   # community areas add up to their parents
        worst = 0.0
        for p, ks in cpar.items():
            pv = (scomp[p] if p in scomp else comp[p])[n]
            if pv:
                worst = max(worst, abs(sum(ccomp[k][n] or 0 for k in ks) - pv) / pv)
        if worst > 1e-6:
            bad.append(f"community areas {n} off their parent by up to {worst:.2e}")
    print(f"units pop2025 {us_pop:,.0f}; covered by districts {cov:,.0f}; checks failed: {bad}")
    print("blank values by level (indicators with any):", {lvl: {i: n for i, n in b.items() if n} for lvl, b in blanks.items()})
    print("ACS tracts without an estimate, by component (largest):", missing_tracts.most_common(6))
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
