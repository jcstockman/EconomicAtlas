"""Tract-level outcome sources on 2020 census tracts (docs/specs/layers.md, 15: Outcomes & Opportunity).

Life expectancy and upward mobility are published for counties and, with older vintages, for 2010 census tracts. Both
are moved onto 2020 tracts here, so that atlas units, subareas and every level above are weighted means of 2020 tracts,
and each county reproduces its own published figure exactly:
  life expectancy  County Health Rankings & Roadmaps, supplemental release of March 2026 (v147: NCHS natality and
                   mortality files 2021-2023, by county; figures above 90 years or with intervals wider than 10 years
                   are not used, and those counties are treated as having none). The pattern inside a county comes from CDC's USALEEP tract
                   estimates (2010-2015, 2010 tracts; none for Maine and Wisconsin): each 2020 tract takes the mean of the
                   2010 tracts it overlaps (by shared land), shifted by its county's offset, the county figure less the
                   residents-weighted mean of its tracts. A tract without a USALEEP estimate takes the county figure; a
                   county without a CHR figure takes its state's offset.
  upward mobility  Opportunity Atlas (Chetty, Friedman, Hendren, Jones and Porter 2018; Census Bureau CES files):
                   kfr_pooled_pooled_p25, the mean household income rank at age 31-37 of children whose parents were at
                   the 25th percentile, 1978-1983 birth cohorts. Tracts are 2010 tracts; each 2020 tract takes the mean
                   of the 2010 tracts it overlaps weighted by its residents in the overlap (2020 residents x shared land
                   share), and the children counted (pooled_pooled_count) are shared the same way. Shifted to the county
                   file's estimate as for life expectancy (counties renamed or split since 2010 are mapped: Shannon SD
                   to Oglala Lakota, Wade Hampton AK to Kusilvak, Bedford city VA into Bedford County, Valdez-Cordova AK
                   to Chugach and Copper River).
Inputs are fetched through build_crosswalk.fetch (logged and pinned in regions/pieces/inputs/manifest.csv).
"""
import collections, csv, io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pieces"))
import build_crosswalk as bx  # noqa: E402

REL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/tract/tab20_tract20_tract10_natl.txt"
CHR = "https://www.countyhealthrankings.org/sites/default/files/media/document/analytic_supplement_20260325%5B1%5D.csv"
CHR_NAME = "chr_analytic_supplement_20260325.csv"
LEEP = "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/NVSS/USALEEP/CSV/US_A.CSV"
LEEP_NAME = "usaleep_US_A.csv"
OA_TRACT = "https://www2.census.gov/ces/opportunity/tract_outcomes_simple.csv"
OA_COUNTY = "https://www2.census.gov/ces/opportunity/county_outcomes_simple.csv"
LE_MAX, LE_CI_MAX = 90.0, 10.0   # a county figure above 90 years (resort counties whose residents die elsewhere) or with a 95%
                                 # interval wider than 10 years (Oliver ND: 79-137) is not used (2026-11-30)
OA_COUNTY_MAP = {"46113": ["46102"], "02270": ["02158"], "51515": ["51019"], "02261": ["02063", "02066"]}


def _get(url, name=None):
    """bx.fetch, downloading first with the build's own User-Agent (County Health Rankings refuses urllib's default)."""
    import urllib.request
    p = os.path.join(bx.CACHE, name or url.rsplit("/", 1)[1])
    if not os.path.exists(p):
        req = urllib.request.Request(url, headers={"User-Agent": "EconomicAtlas-build/1.0"})
        with urllib.request.urlopen(req) as r, open(p + ".part", "wb") as fh:
            fh.write(r.read())
        os.replace(p + ".part", p)
    return bx.fetch(url, name)


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x else None


def overlaps():
    """{2020 tract: [(2010 tract, shared land m2, 2020 tract land m2)]} from the Census tract relationship file."""
    out = collections.defaultdict(list)
    with open(bx.fetch(REL), encoding="utf-8-sig") as fh:
        r = csv.reader(fh, delimiter="|"); h = next(r); ix = {k: i for i, k in enumerate(h)}
        for row in r:
            out[row[ix["GEOID_TRACT_20"]]].append((row[ix["GEOID_TRACT_10"]], float(row[ix["AREALAND_PART"]] or 0),
                                                    float(row[ix["AREALAND_TRACT_20"]] or 0)))
    return out


def _to2020(vals, rel, tracts, pop=None):
    """Values on 2010 tracts -> 2020 tracts: mean of the overlapping 2010 tracts with a value, weighted by shared land
    (or, with pop, by the 2020 tract's residents in the overlap). Returns {t20: value}, and the weights used."""
    out, wts = {}, {}
    for t in tracts:
        ps = rel.get(t, [])
        land = sum(p[1] for p in ps)
        w = []
        for t10, part, _ in ps:
            if t10 in vals:
                share = part / land if land > 0 else 1 / len(ps)
                w.append((t10, share * (pop.get(t, 0) if pop is not None else 1)))
        tot = sum(x for _, x in w)
        if w and tot > 0:
            out[t] = sum(vals[t10] * x for t10, x in w) / tot
        elif w:
            out[t] = sum(vals[t10] for t10, _ in w) / len(w)
        wts[t] = w
    return out, wts


def _shift(raw, county_val, pop, tracts, state_fallback=True):
    """Shift tract values so each county's weighted mean equals its published value. raw: {t: v}; county_val: {c: v};
    pop: {t: weight}. Tracts without a raw value take the county value. Returns {t: value}, notes."""
    num, den = collections.Counter(), collections.Counter()
    for t in tracts:
        if t in raw and pop.get(t, 0) > 0:
            num[t[:5]] += raw[t] * pop[t]; den[t[:5]] += pop[t]
    off = {c: county_val[c] - num[c] / den[c] for c in den if c in county_val}
    snum, sden = collections.Counter(), collections.Counter()
    for c in off:
        snum[c[:2]] += off[c] * den[c]; sden[c[:2]] += den[c]
    soff = {s: snum[s] / sden[s] for s in sden}
    out, notes = {}, collections.Counter()
    for t in tracts:
        c = t[:5]
        if t in raw and c in off:
            out[t] = raw[t] + off[c]; notes["tract, county offset"] += 1
        elif c in county_val:
            out[t] = county_val[c]; notes["county value (no tract estimate)"] += 1
        elif t in raw and state_fallback and c[:2] in soff:
            out[t] = raw[t] + soff[c[:2]]; notes["tract, state offset (no county value)"] += 1
        else:
            notes["missing"] += 1
    return out, notes


def life_expectancy(tracts, pop, rel=None):
    """{2020 tract: life expectancy at birth}, notes. pop: {2020 tract: residents} (the weights)."""
    rel = rel or overlaps()
    chr_, dropped = {}, []
    with open(_get(CHR, CHR_NAME), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            v, lo, hi = _num(r["v147_rawvalue"]), _num(r["v147_cilow"]), _num(r["v147_cihigh"])
            if r["countycode"] == "000" or v is None:
                continue
            if v > LE_MAX or (lo is not None and hi is not None and hi - lo > LE_CI_MAX):
                dropped.append(r["fipscode"]); continue   # unreliable: the county takes its tracts' pattern and its state's offset
            chr_[r["fipscode"]] = v
    leep = {}
    with open(_get(LEEP, LEEP_NAME), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            v = _num(r["e(0)"])
            if v is not None:
                leep[r["Tract ID"].zfill(11)] = v
    raw, _ = _to2020(leep, rel, tracts)
    out, notes = _shift(raw, chr_, pop, tracts)
    notes["CHR counties"] = len(chr_); notes["USALEEP tracts"] = len(leep); notes["CHR figures not used (unreliable)"] = len(dropped)
    notes["unreliable: " + ",".join(sorted(dropped))] = 1
    return out, notes


def mobility(tracts, pop, rel=None):
    """{2020 tract: (upward mobility rank 0-100, children counted)}, notes. pop: {2020 tract: residents}."""
    rel = rel or overlaps()
    kfr, cnt = {}, {}
    old_code = {"46102": "46113", "02158": "02270"}   # the Opportunity Atlas uses today's codes, the 2010 relationship file the old
    with open(bx.fetch(OA_TRACT), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            g = f"{int(r['state']):02d}{int(r['county']):03d}{int(r['tract']):06d}"
            g = old_code.get(g[:5], g[:5]) + g[5:]
            v, n = _num(r["kfr_pooled_pooled_p25"]), _num(r["pooled_pooled_count"])
            if v is not None:
                kfr[g] = 100 * v; cnt[g] = n or None   # a suppressed count is weighted by residents (below)
    cty = {}
    with open(bx.fetch(OA_COUNTY), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            c = f"{int(r['state']):02d}{int(r['county']):03d}"; v = _num(r["kfr_pooled_pooled_p25"])
            if v is not None:
                for c2 in OA_COUNTY_MAP.get(c, [c]):
                    cty.setdefault(c2, 100 * v)
    raw, wts = _to2020(kfr, rel, tracts, pop)
    # children counted, shared from each 2010 tract to the 2020 tracts by the same weights
    tot = collections.Counter()
    for t, w in wts.items():
        for t10, x in w:
            tot[t10] += x
    # children per resident where both are known, for 2010 tracts whose count is suppressed and for 2020 tracts with no
    # tract estimate (they take the county figure and are weighted by residents at the national ratio)
    kn = sum(x for t, w in wts.items() for t10, x in w if cnt.get(t10))
    R = sum(cnt[t10] for t10 in tot if cnt.get(t10) and tot[t10] > 0) / kn if kn else 0.0
    n20 = collections.Counter()
    for t, w in wts.items():
        for t10, x in w:
            if tot[t10] > 0:
                n20[t] += cnt[t10] * x / tot[t10] if cnt.get(t10) else R * x
    for t in tracts:
        if n20.get(t, 0) < 1:   # nothing (or a sliver) shared from 2010 tracts: weighted by residents
            n20[t] = max(n20.get(t, 0), R * pop.get(t, 0))
    out, notes = _shift(raw, cty, n20, tracts)
    notes["children per resident (suppressed counts)"] = round(R, 4)
    notes["OA counties"] = len(cty); notes["OA tracts"] = len(kfr)
    return {t: (v, n20.get(t, 0.0)) for t, v in out.items()}, notes
