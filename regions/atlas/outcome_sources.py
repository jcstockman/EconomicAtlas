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


# economic connectedness (Stage A, docs/specs/outcomes-pillars-additions.md; verified 2026-12-12 on HDX): Social Capital
# Atlas (Chetty et al. 2022, Data for Good at Meta, release of 2022-07-31; Meta's dataset licence: use and redistribution
# allowed if the licence goes with the data, no re-identification). ec = 2 x the share of high-SES friends among low-SES
# people; num_below_p50 = low-SES people counted (the weight). No race fields in the files.
SCA_ZIP = ("https://data.humdata.org/dataset/85ee8e10-0c66-4635-b997-79b6fad44c71/resource/"
           "ab878625-279b-4bef-a2b3-c132168d536e/download/social_capital_zip.csv")
SCA_COUNTY = ("https://data.humdata.org/dataset/85ee8e10-0c66-4635-b997-79b6fad44c71/resource/"
              "ec896b64-c922-4737-b759-e4bd7f73b8cc/download/social_capital_county.csv")
ZCTA_REL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tract20_natl.txt"


def connectedness(tracts, pop):
    """{2020 tract: (economic connectedness, low-SES people)}, notes.
    ZIP codes are read as 2020 ZCTAs. Each ZIP's low-SES count is shared to its tracts by the tract's residents in the
    overlap (residents x shared land share); a tract's value is the mean of its ZIPs weighted by those shares. Then, as
    for upward mobility, tracts are shifted so each county reproduces the county file's estimate (a county without one,
    such as Connecticut's planning regions, takes its state's offset); a tract with no ZIP estimate (ZIPs with too few
    users are withheld for privacy) takes the county figure and is weighted by residents at the national ratio."""
    zv, zw = {}, {}
    with open(_get(SCA_ZIP, "social_capital_zip.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            v, n = _num(r["ec_zip"]), _num(r["num_below_p50"])
            if v is not None and n:
                z = r["zip"].zfill(5); zv[z] = v; zw[z] = n
    cty = {}
    with open(_get(SCA_COUNTY, "social_capital_county.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            v = _num(r["ec_county"])
            if v is not None:
                for c2 in OA_COUNTY_MAP.get(r["county"].zfill(5), [r["county"].zfill(5)]):
                    cty.setdefault(c2, v)
    parts = collections.defaultdict(list)   # zcta -> [(tract, residents in the overlap)]
    with open(bx.fetch(ZCTA_REL), encoding="utf-8-sig") as fh:
        rd = csv.reader(fh, delimiter="|"); h = next(rd); ix = {k.lstrip("﻿"): i for i, k in enumerate(h)}
        for row in rd:
            z, t = row[ix["GEOID_ZCTA5_20"]], row[ix["GEOID_TRACT_20"]]
            if z in zv and t in tracts:
                lt = float(row[ix["AREALAND_TRACT_20"]] or 0); lp = float(row[ix["AREALAND_PART"]] or 0)
                parts[z].append((t, pop.get(t, 0.0) * (lp / lt if lt > 0 else 0.0)))
    num, den = collections.Counter(), collections.Counter()
    used = 0
    for z, ps in parts.items():
        tot = sum(x for _, x in ps)
        if tot <= 0:
            continue
        used += 1
        for t, x in ps:
            w = zw[z] * x / tot; num[t] += zv[z] * w; den[t] += w
    raw = {t: num[t] / den[t] for t in den if den[t] > 0}
    covered = sum(pop.get(t, 0.0) for t in den if den[t] > 0)
    R = sum(den.values()) / covered if covered else 0.0
    n = {t: den[t] if den.get(t, 0) >= 1 else R * pop.get(t, 0.0) for t in tracts}
    out, notes = _shift(raw, cty, n, tracts)
    notes["SCA ZIPs"] = len(zv); notes["ZIPs matched to ZCTAs"] = used; notes["SCA counties"] = len(cty)
    notes["low-SES people per resident"] = round(R, 4)
    return {t: (v, n.get(t, 0.0)) for t, v in out.items()}, notes


# Stage B (docs/specs/outcomes-pillars-additions.md; sources checked 2026-12-12):
# County Health Rankings & Roadmaps, supplemental release 2026-03-25 (the file life expectancy already uses; codebook
# "Analytic Dataset Codebook Supplemental Release 20260325"): premature death (v001, years of potential life lost before
# 75 per 100,000, age-adjusted; NCHS 2021-2023; suppressed under 20 deaths), drug overdose deaths (v138, per 100,000;
# NCHS 2021-2023), suicides (v161, per 100,000, age-adjusted; NCHS 2019-2023). Only the *_rawvalue columns are read
# (the file's race and ethnicity columns are not). County figures, shared to tracts by residents.
CHR_RATES = {"pd": "v001_rawvalue", "od": "v138_rawvalue", "su": "v161_rawvalue"}


def chr_rates():
    """{county (5 digits, as in 2020 tract codes): {pd, od, su}} from the CHR supplement; Connecticut's eight old counties
    are the codes its 2020 tracts carry."""
    out = collections.defaultdict(dict)
    with open(_get(CHR, CHR_NAME), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            if r["countycode"] == "000":
                continue
            for k, col in CHR_RATES.items():
                v = _num(r[col])
                if v is not None:
                    out[r["fipscode"]][k] = v
    return out


# USDA ERS Food Access Research Atlas, SNAP-authorized Retailer Access Map (SRAM), initial release July 2026, 2020 census
# tracts: residents beyond 1 mile (urban tracts) or 10 miles (rural) of a SNAP-authorized food store by straight-line
# distance (SD_SRAM_LAPOP1_10), the low-income residents among them (SD_SRAM_LALOWI1_10), and the tract's 2020 census
# population (POP2020). The files' race and ethnicity columns are not read.
SRAM = "https://www.ers.usda.gov/media/29395/2025-snap-authorized-retailer-access-map-sram-data.zip?v=58037"


def food_access():
    """{2020 tract: (residents 2020, low-access residents, low-income low-access residents)}, notes."""
    import zipfile
    z = zipfile.ZipFile(_get(SRAM, "ers_sram_2025.zip"))
    pop = {}
    with z.open("SRAM General Tract Characteristics Data.csv") as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1")):
            r = {k.lstrip("ï»¿"): v for k, v in r.items()}
            p = _num(r["POP2020"])
            if p is not None:
                pop[r["CensusTract20"].zfill(11)] = p
    out, blank = {}, 0
    with z.open("SRAM Straight Line Distance Data.csv") as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1")):
            r = {k.lstrip("ï»¿"): v for k, v in r.items()}
            t = r["CensusTract20"].zfill(11); la, li = _num(r["SD_SRAM_LAPOP1_10"]), _num(r["SD_SRAM_LALOWI1_10"])
            if t in pop and la is not None:
                out[t] = (pop[t], la, li or 0.0)
            elif t in pop:
                blank += 1
    return out, {"SRAM tracts": len(out), "tracts without a low-access count": blank}


# ---- Stage B, second part (2026-12-12): primary-care shortage areas and social vulnerability ----
HPSA_SHP = "https://data.hrsa.gov/DataDownload/DD_Files/HPSA_CMPPC_SHP.zip"
SVI = "https://svi.cdc.gov/Documents/Data/2022/csv/states/SVI_2022_US.csv"


def hpsa_primary_care(pts):
    """{2020 tract: 1} for tracts whose internal point (2020 Gazetteer) lies in a geographic primary-care HPSA: HRSA's
    current component shapes (counties, county subdivisions and census tracts of HPSAs of type 'HPSA Geographic' or 'HPSA
    Geographic High Needs', status Designated or Proposed For Withdrawal, which stay designated until withdrawn).
    Population HPSAs (low-income, Medicaid, migrant, homeless groups) and facility HPSAs are left out: they do not cover
    every resident of an area. pts: {tract: (lon, lat)}. Returns (flags, notes)."""
    import tempfile, zipfile
    import shapefile
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    z = zipfile.ZipFile(_get(HPSA_SHP, "hrsa_hpsa_cmppc_shp.zip"))
    base = [n[:-4] for n in z.namelist() if n.lower().endswith(".shp")][0]
    with tempfile.TemporaryDirectory() as td:
        for ext in (".shp", ".shx", ".dbf"):
            z.extract(base + ext, td)
        r = shapefile.Reader(os.path.join(td, base))
        F = [f[0] for f in r.fields[1:]]
        polys, n_comp, ids = [], 0, set()
        for sr in r.iterShapeRecords():
            d = dict(zip(F, sr.record))
            if d["HpsStatDes"] not in ("Designated", "Proposed For Withdrawal") or d["HpsTypDes"] not in ("HPSA Geographic", "HPSA Geographic High Needs"):
                continue
            if str(d.get("StFips", "")) in ("72", "78", "60", "66", "69", "64", "68", "70") or not sr.shape.points:
                continue
            try:
                g = shape(sr.shape.__geo_interface__).buffer(0)
            except Exception:
                continue
            polys.append(g); n_comp += 1; ids.add(d["HpsSrcID"])
    tree = STRtree(polys)
    out = {}
    for t, (x, y) in pts.items():
        p = Point(x, y)
        if any(polys[i].covers(p) for i in tree.query(p)):
            out[t] = 1
    return out, {"geographic primary-care HPSA components": n_comp, "HPSAs": len(ids), "tracts inside": len(out)}


def svi_themes():
    """{2020 tract: (residents, theme 1, theme 2, theme 4 percentile ranks)} from CDC/ATSDR SVI 2022 (US file, tracts
    ranked against the nation). Theme 3 (racial and ethnic minority status) and the overall rank, which includes it, are
    not read (the atlas does not map or rank by race). Connecticut's 2022 tract codes are moved to 2020 codes."""
    out, miss = {}, 0
    with open(_get(SVI, "svi_2022_us.csv"), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            v = [_num(r[k]) for k in ("RPL_THEME1", "RPL_THEME2", "RPL_THEME4")]; p = _num(r["E_TOTPOP"])
            if p is None or any(x is None or x < 0 for x in v):
                miss += 1; continue
            out[bx.tract_2020(r["FIPS"].zfill(11))] = (p, *v)
    return out, {"SVI tracts": len(out), "tracts without ranks": miss}
