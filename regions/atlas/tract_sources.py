"""More tract-level sources on 2020 census tracts (docs/specs/atlas-indicators.md): CDC PLACES health estimates and the
settlement type (urban to rural) of each tract. Both feed regions/atlas/build_indicators.py as additive components, so
every atlas unit, subarea and larger area is a sum of its tracts.

PLACES  CDC PLACES 2025 release, census tracts (2023 boundaries: Connecticut's planning-region tract codes, the same codes
        as the atlas): model-based crude prevalence among adults 18+ (BRFSS 2023, with 2020 census and ACS 2019-2023
        inputs; Pennsylvania and Kentucky, which the 2025 release leaves without estimates, from the 2024 release, BRFSS
        2022). Each tract contributes adults x prevalence, so an area's value is the adult-weighted mean of its tracts.
        PLACES' own county estimates are modelled separately and differ slightly from these tract sums.

Settlement type (2026-12-01), from the residents per square mile of land around each tract (every tract whose internal
point lies within 3 km, about the scale of a ZIP code, so one block of townhouses in a suburb does not make it a city),
jobs per square mile and metropolitan status:
  urban          5,500+ residents per square mile, or a tract with 10,000+ jobs per square mile (downtowns, 1,000+ jobs)
  dense suburb   2,500-5,500 residents per square mile in a metropolitan county
  suburb         750-2,500 in a metropolitan county
  exurb          100-750 in a metropolitan county
  small town     750+ outside metropolitan counties (micropolitan and rural towns, downtowns included)
  rural          under 100 anywhere, and 100-750 outside metropolitan counties
The classes describe density, not position: a dense suburb can lie at a metro's edge. The density cuts follow Kolko's household-density classes for urban and suburban ZIP codes (about 2,200 households per
square mile, ~5,500 residents, separates urban from suburban; ~100 residents per square mile separates suburban from
rural), with the suburban band split at 2,500 and 750. Residents: ACS 2020-2024 (B01001); jobs: LODES 8 WAC 2024 (Michigan
2021; none for Puerto Rico); land: 2020 Gazetteer; metropolitan counties: OMB July 2023 delineation.
"""
import collections, csv, gzip, json, os, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pieces")); sys.path.insert(0, os.path.join(HERE, "..", "keys"))
import build_crosswalk as bx  # noqa: E402

PLACES_API = "https://data.cdc.gov/resource/yjkw-uj5s.json"   # PLACES: Census Tract Data (GIS Friendly Format), 2025 release
PLACES_NAME = "places_tract_2025_selected.csv"
PLACES_2024_API = "https://data.cdc.gov/resource/k9zj-b28y.json"   # 2024 release (BRFSS 2022): Pennsylvania and Kentucky,
PLACES_2024_NAME = "places_tract_2024_selected.csv"                 # which the 2025 release leaves without estimates
PLACES_MEASURES = {   # id: (PLACES column, label)
    "obesity": ("obesity_crudeprev", "Adults with obesity"),
    "diabetes": ("diabetes_crudeprev", "Adults with diagnosed diabetes"),
    "smoking": ("csmoking_crudeprev", "Adults who currently smoke"),
    "mental_distress": ("mhlth_crudeprev", "Adults with frequent mental distress (14+ days a month)"),
    "poor_health": ("ghlth_crudeprev", "Adults in fair or poor health"),
    "depression": ("depression_crudeprev", "Adults ever told they have depression"),
}
SETTLEMENT = ["urban", "dense_suburb", "suburb", "exurb", "small_town", "rural"]
SETTLEMENT_LABEL = {"urban": "Urban", "dense_suburb": "Dense suburb", "suburb": "Suburb", "exurb": "Exurb",
                    "small_town": "Small town", "rural": "Rural"}
URBAN, INNER, OUTER, RURAL = 5500, 2500, 750, 100     # residents per square mile of land
JOBS_CORE, JOBS_MIN = 10_000, 1_000                     # jobs per square mile (and at least this many jobs) for a downtown
RADIUS_KM = 3.0                                         # neighbourhood for density: tracts within 3 km


def _places_file(api, name, cols):
    """The selected columns of a PLACES tract dataset: paged through the Socrata API once, cached as a CSV, logged and pinned."""
    p = os.path.join(bx.CACHE, name)
    if not os.path.exists(p):
        rows, off = [], 0
        while True:
            q = urllib.parse.urlencode({"$select": ",".join(cols), "$order": "tractfips", "$limit": 50000, "$offset": off})
            req = urllib.request.Request(api + "?" + q, headers={"User-Agent": "EconomicAtlas-build/1.0"})
            with urllib.request.urlopen(req, timeout=600) as r:
                page = json.load(r)
            rows += page; off += len(page)
            if len(page) < 50000:
                break
        with open(p + ".part", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(cols)
            for x in rows:
                w.writerow([x.get(c, "") for c in cols])
        os.replace(p + ".part", p)
    bx.fetch(api + "?$select=" + ",".join(cols), name)
    return p


def places(tracts):
    """{2020 tract: (adults 18+, {measure: prevalence %}, release)}, notes. The 2025 release, with the 2024 release (BRFSS
    2022) for tracts the 2025 release leaves without estimates (all of Pennsylvania and Kentucky). Connecticut: PLACES
    uses the planning-region tract codes, the atlas the 2020 county codes; tract numbers are the same, so they are matched
    on them (all 876 populated tracts match one atlas tract)."""
    cols = ["tractfips", "totalpop18plus"] + [c for c, _ in PLACES_MEASURES.values()]
    ct = collections.defaultdict(list)
    for g in tracts:
        if g.startswith("09"):
            ct[g[5:]].append(g)
    def read(p, release):
        out = {}
        for r in csv.DictReader(open(p)):
            g = r["tractfips"].zfill(11)
            if g.startswith("09") and g not in tracts and len(ct.get(g[5:], [])) == 1:
                g = ct[g[5:]][0]
            try:
                adults = float(r["totalpop18plus"])
            except ValueError:
                continue
            vals = {}
            for m, (c, _) in PLACES_MEASURES.items():
                try:
                    vals[m] = float(r[c])
                except (ValueError, KeyError):
                    pass
            out[g] = (adults, vals, release)
        return out
    new = read(_places_file(PLACES_API, PLACES_NAME, cols), "2025")
    old = read(_places_file(PLACES_2024_API, PLACES_2024_NAME, cols), "2024")
    notes = collections.Counter()
    for g, v in old.items():
        if len(new.get(g, (0, {}))[1]) < len(PLACES_MEASURES) and len(v[1]) == len(PLACES_MEASURES):
            new[g] = v; notes["tracts from the 2024 release (BRFSS 2022)"] += 1
    for g, v in new.items():
        for m in PLACES_MEASURES:
            if m not in v[1]:
                notes[f"no {m}"] += 1
    notes["PLACES tracts"] = len(new)
    notes["atlas tracts without PLACES (mostly unpopulated; Puerto Rico not covered)"] = sum(1 for g in tracts if g not in new)
    notes["PLACES tracts not in the atlas"] = sum(1 for g in new if g not in tracts)
    return new, notes


def metro_counties():
    """County FIPS codes in metropolitan statistical areas (OMB July 2023 delineation)."""
    import openpyxl
    import build_subareas as bs
    rows = list(openpyxl.load_workbook(bx.fetch(bs.DELIN), read_only=True).active.iter_rows(values_only=True))
    hi = [i for i, r in enumerate(rows) if r and r[0] == "CBSA Code"][0]; h = rows[hi]
    out = set()
    for r in rows[hi + 1:]:
        d = dict(zip(h, r))
        if r and r[0] and str(r[0]).isdigit() and d["Metropolitan/Micropolitan Statistical Area"] == "Metropolitan Statistical Area":
            out.add(d["FIPS State Code"] + d["FIPS County Code"])
    return out


def tract_jobs(tracts):
    """{2020 tract: jobs at the workplace}, LODES 8 WAC JT00 2024 (Michigan 2021)."""
    import build_keys as bk
    jobs = collections.Counter()
    for s2 in sorted({g[:2] for g in tracts} & set(bk.ST)):
        st = bk.ST[s2]; f = None
        for yr in [bk.LODES_YEAR.get(st, "2024"), "2023", "2022", "2021"]:   # the latest year LODES has for the state
            try:
                f = bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=yr)); break
            except Exception:
                continue
        if f is None:
            continue   # Alaska: no recent LODES file; its tracts are classed by residents alone
        with gzip.open(f, "rt") as fh:
            r = csv.reader(fh); next(r)
            for row in r:
                jobs[row[0][:11]] += int(row[1])
    return jobs


def area_density(tracts, pop, land, pts, radius_km=None):
    """{tract: residents per square mile of land over every tract whose internal point lies within radius_km of its own}:
    a neighbourhood density at about the scale of a ZIP code, so one dense block of townhouses in a suburb does not
    count as a city."""
    import math
    cell = (radius_km or RADIUS_KM) / 111.0
    grid = collections.defaultdict(list)
    for g in tracts:
        if g in pts:
            x, y = pts[g]; grid[(int(x // cell), int(y // cell))].append(g)
    out = {}
    for g in tracts:
        if g not in pts:
            continue
        x, y = pts[g]; kx = math.cos(math.radians(y)); P = A = 0.0
        cx, cy = int(x // cell), int(y // cell)
        for i in (-2, -1, 0, 1, 2):
            for j in (-1, 0, 1):
                for h in grid.get((cx + i, cy + j), ()):
                    hx, hy = pts[h]
                    if ((hx - x) * kx) ** 2 + (hy - y) ** 2 <= cell ** 2:
                        P += pop.get(h, 0.0); A += land.get(h, 0.0)
        out[g] = P / A if A > 0 else 0.0
    return out


def settlement(tracts, pop, land, pts, county_of=lambda g: g[:5], extra=None):
    """{2020 tract: settlement type}, notes. pop: {tract: residents}; land: {tract: square miles of land}; pts: {tract:
    (lon, lat) internal point}. extra, a dict, receives the neighbourhood densities ("dens") and workplace jobs ("jobs")
    for the nine-class refinement (regions/typologies/settlement_v2.py)."""
    metro, jobs = metro_counties(), tract_jobs(tracts)
    dens = area_density(tracts, pop, land, pts)
    if extra is not None:
        extra["dens"], extra["jobs"] = dens, jobs
    out, notes = {}, collections.Counter()
    for g in tracts:
        a = land.get(g, 0.0); j = jobs.get(g, 0)
        d = dens.get(g, 0.0); jd = j / a if a > 0 else 0.0
        m = county_of(g) in metro
        downtown = a > 0 and jd >= JOBS_CORE and j >= JOBS_MIN
        if d >= URBAN or downtown:
            t = "urban" if m else "small_town"
        elif d >= INNER and m:
            t = "dense_suburb"
        elif d >= OUTER:
            t = "suburb" if m else "small_town"
        elif d >= RURAL and m:
            t = "exurb"
        else:
            t = "rural"
        out[g] = t; notes[t] += 1
        if downtown and d < URBAN and m:
            notes["urban by jobs (downtowns)"] += 1
    return out, notes
