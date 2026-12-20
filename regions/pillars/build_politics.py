"""Politics & Religion: county, atlas-unit and subarea files (docs/specs/context-expansion.md, stage 3; 2026-12-07).

A context view (described, never scored, never in points, typologies or community grouping). Every field is a sum over
2020 census tracts, so whole-county units equal their county and pieces and subareas sum their tracts:
  presidential votes 2016, 2020   d16 r16 t16, d20 r20 t20: Democratic, Republican and all presidential votes from the
                                  Voting and Election Science Team precinct files (Harvard Dataverse, certified results with
                                  precinct shapes). Each precinct's votes go to the tracts it overlaps, in proportion to the
                                  overlap's share of the tract's area times the tract's citizens of voting age (an
                                  equal-area projection, EPSG:5070); precincts touching no tract go to the nearest one
  presidential votes 2024         d24 r24 t24: New York Times precinct results (int.nyt.com, NYT C-UDA non-commercial
                                  licence, credited) placed the same way, then scaled within each county to the county's
                                  reported totals (tonmcg county file, MIT; Connecticut planning regions; Alaska and DC as
                                  published by precinct); counties without NYT precincts take their totals split by the
                                  tracts' 2020 votes (marked estimated)
  citizens of voting age          cvap: Census CVAP special tabulation from ACS 2020-2024, tract totals (the file's race and
                                  ethnicity lines are not read)
  religion                        rel_*: U.S. Religion Census 2020 (ASARB; ARDA county file): adherents by tradition and
                                  congregations, county figures shared to tracts by population, so pieces carry their
                                  county's rates
  residents                       pop: ACS 2020-24 tract population

Usage: python3 build_politics.py --cache DIR --pillars <atlas data/pillars> --raw DIR
  RAW holds vest16/*.zip and vest20/*.zip (VEST state files), cvap2024.zip, tm_2024.csv (county 2024 totals) and, when
  reachable, nyt24/<ST>-precincts-with-results.geojson.gz (NYT state files) and rcms2020.xlsx.
"""
import argparse, collections, csv, glob, gzip, io, json, os, re, sys, zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys")); sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402

VERSION = "1.0"
ST = {"al": "01", "ak": "02", "az": "04", "ar": "05", "ca": "06", "co": "08", "ct": "09", "de": "10", "dc": "11", "fl": "12", "ga": "13",
      "hi": "15", "id": "16", "il": "17", "in": "18", "ia": "19", "ks": "20", "ky": "21", "la": "22", "me": "23", "md": "24", "ma": "25",
      "mi": "26", "mn": "27", "ms": "28", "mo": "29", "mt": "30", "ne": "31", "nv": "32", "nh": "33", "nj": "34", "nm": "35", "ny": "36",
      "nc": "37", "nd": "38", "oh": "39", "ok": "40", "or": "41", "pa": "42", "ri": "44", "sc": "45", "sd": "46", "tn": "47", "tx": "48",
      "ut": "49", "vt": "50", "va": "51", "wa": "53", "wv": "54", "wi": "55", "wy": "56"}
REL = ["rel_adh", "rel_evan", "rel_mprt", "rel_bprt", "rel_cath", "rel_orth", "rel_lds", "rel_jew", "rel_mus", "rel_oth", "rel_cng"]
F = ["d16", "r16", "t16", "d20", "r20", "t20", "d24", "r24", "t24", "cvap"] + REL + ["pop"]
LAB = {"d16": "Clinton votes, 2016", "r16": "Trump votes, 2016", "t16": "All presidential votes, 2016",
       "d20": "Biden votes, 2020", "r20": "Trump votes, 2020", "t20": "All presidential votes, 2020",
       "d24": "Harris votes, 2024", "r24": "Trump votes, 2024", "t24": "All presidential votes, 2024",
       "cvap": "Citizens 18 and over (ACS 2020-24 CVAP)", "rel_adh": "Religious adherents, all groups (2020)",
       "rel_evan": "Evangelical Protestant adherents", "rel_mprt": "Mainline Protestant adherents", "rel_bprt": "Black Protestant adherents",
       "rel_cath": "Catholic adherents", "rel_orth": "Orthodox Christian adherents", "rel_lds": "Latter-day Saints adherents",
       "rel_jew": "Jewish adherents", "rel_mus": "Muslim adherents", "rel_oth": "Adherents of other groups",
       "rel_cng": "Congregations", "pop": "Residents (ACS 2020-24)"}


def tracts_5070():
    import build_environment as be
    import shapely
    from pyproj import Transformer
    T = be.load_tracts()
    ids = list(T); g = np.array([T[i] for i in ids], dtype=object)
    tf = Transformer.from_crs("EPSG:4269", "EPSG:5070", always_xy=True)
    g = shapely.transform(g, lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1])))
    return ids, shapely.make_valid(g)


def read_precincts(z, yy):
    """(geometries in EPSG:5070, dem, rep, total) for one VEST state file"""
    import pyogrio, shapely
    from pyproj import Transformer
    meta, _, geom, cols = pyogrio.raw.read(f"/vsizip/{z}")
    D = dict(zip(meta["fields"], cols))
    pre = [c for c in D if re.match(rf"G{yy}PRE", c)]
    val = lambda cs: np.nansum(np.array([np.asarray(D[c], dtype=float) for c in cs]), axis=0) if cs else np.zeros(len(geom))
    dem, rep, tot = val([c for c in pre if c[6] == "D"]), val([c for c in pre if c[6] == "R"]), val(pre)
    g = shapely.from_wkb(geom)
    tf = Transformer.from_crs(meta["crs"] or "EPSG:4269", "EPSG:5070", always_xy=True)
    g = shapely.transform(g, lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1])))
    return shapely.make_valid(g), dem, rep, tot


def allocate(g, vals, ids, TG, tarea, w_t, st):
    """precinct values -> tracts of one state: share = overlap/tract area x tract weight, normalized per precinct"""
    import shapely
    from shapely.strtree import STRtree
    sel = np.array([i for i, t in enumerate(ids) if t[:2] == st]); tree = STRtree(TG[sel])
    out = collections.defaultdict(lambda: np.zeros(len(vals)))
    V = np.vstack(vals).T
    has = V.sum(axis=1) > 0
    ok = has & ~shapely.is_empty(g) & ~shapely.is_missing(g)
    pi, tj = tree.query(g[ok], predicate="intersects"); P = np.where(ok)[0][pi]; Tj = sel[tj]
    ar = shapely.area(shapely.intersection(g[P], TG[Tj]))
    w = ar / np.maximum(tarea[Tj], 1.0) * w_t[Tj]; wa = ar.copy()
    sw = np.bincount(P, weights=w, minlength=len(g)); sa = np.bincount(P, weights=wa, minlength=len(g))
    share = np.where(sw[P] > 0, w / np.where(sw[P] > 0, sw[P], 1), wa / np.where(sa[P] > 0, sa[P], 1))
    for p, t, s in zip(P, Tj, share):
        if s > 0:
            out[ids[t]] += V[p] * s
    placed = np.zeros(len(g), bool); placed[P[share > 0]] = True
    lost = has & ~placed; miss = 0.0
    for p in np.where(lost)[0]:
        if shapely.is_empty(g[p]) or shapely.is_missing(g[p]):
            miss += V[p][-1]; continue
        j = tree.nearest(shapely.centroid(g[p])); out[ids[sel[j]]] += V[p]
    return out, miss


def vest_year(raw, yy, ids, TG, tarea, w_t):
    tv = {}; miss = 0.0
    for z in sorted(glob.glob(os.path.join(raw, f"vest{yy}", "*.zip"))):
        st = ST[os.path.basename(z)[:2]]
        g, d, r, t = read_precincts(z, yy)
        o, m = allocate(g, [d, r, t], ids, TG, tarea, w_t, st); miss += m
        for k, v in o.items():
            tv[k] = (tv[k] + v) if k in tv else v
        print(f"  {yy} {os.path.basename(z)[:2]}: {len(g):,} precincts, {t.sum():,.0f} votes, unplaced {m:,.0f}", flush=True)
    return {k: [float(x) for x in v] for k, v in tv.items()}, miss


def nyt_2024(folder, ids, TG, tarea, w_t):
    """NYT 2024 precincts (one GeoJSON per state, read by GDAL) placed on tracts state by state; Alaska has none (NYT: not usable)"""
    import pyogrio, shapely
    from pyproj import Transformer
    tv = {}; miss = 0.0
    for fp in sorted(glob.glob(os.path.join(folder, "*.geojson.gz"))):
        meta, _, geom, cols = pyogrio.raw.read("/vsigzip/" + fp)
        D = dict(zip(meta["fields"], cols)); fl = lambda c: np.nan_to_num(np.asarray(D[c], dtype=float))
        g = shapely.from_wkb(geom); tf = Transformer.from_crs(meta["crs"] or "EPSG:4326", "EPSG:5070", always_xy=True)
        g = shapely.make_valid(shapely.transform(g, lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1]))))
        dem, rep, tot = fl("votes_dem"), fl("votes_rep"), fl("votes_total")
        st = ST[os.path.basename(fp)[:2].lower()]
        o, m = allocate(g, [dem, rep, tot], ids, TG, tarea, w_t, st); miss += m
        for t, v in o.items():
            tv[t] = (tv[t] + v) if t in tv else v
        print(f"  24 {os.path.basename(fp)[:2]}: {len(g):,} precincts, {tot.sum():,.0f} votes, without a shape {m:,.0f}", flush=True)
    return {"tracts": {k: [float(x) for x in v] for k, v in tv.items()}, "unplaced": miss}


def county_2024(raw):
    """county totals (tonmcg, scraped from Fox News): Democratic, Republican, all; Alaska districts and DC wards summed"""
    out = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
    for r in csv.DictReader(open(os.path.join(raw, "tm_2024.csv"))):
        f = r["county_fips"].zfill(5); f = "02" if f[:2] == "02" else "11001" if f[:2] == "11" else f
        v = out[f]; v[0] += float(r["votes_dem"]); v[1] += float(r["votes_gop"]); v[2] += float(r["total_votes"])
    return dict(out)


def xlsx_rows(path, sheet=1):
    """rows of a worksheet as lists of strings (the ARDA file trips openpyxl, so the XML is read directly)"""
    import xml.etree.ElementTree as ET
    NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(path); ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
            ss.append("".join(t.text or "" for t in si.iter(NS + "t")))
    col = lambda ref: sum((ord(c) - 64) * 26 ** i for i, c in enumerate(reversed(re.match(r"[A-Z]+", ref).group())))
    for r in ET.fromstring(z.read(f"xl/worksheets/sheet{sheet}.xml")).iter(NS + "row"):
        out = {}
        for c in r.iter(NS + "c"):
            v = c.find(NS + "v"); t = c.get("t")
            if t == "inlineStr":
                out[col(c.get("r")) - 1] = "".join(x.text or "" for x in c.iter(NS + "t"))
            elif v is not None:
                out[col(c.get("r")) - 1] = ss[int(v.text)] if t == "s" else v.text
        yield [out.get(i) for i in range(max(out) + 1 if out else 0)]


def religion(path):
    """U.S. Religion Census 2020 county file (2020 county FIPS): {fips: {field: value}}"""
    it = xlsx_rows(path); h = next(it); out = {}
    for r in it:
        d = dict(zip(h, r)); n = lambda k: float(d.get(k) or 0)
        if not d.get("FIPS"):
            continue
        jew = sum(n(k) for k in h if k and re.match(r"[A-Z]JUDADH_2020$", k))
        lds, mus = n("LDSADH_2020"), n("MSLMADH_2020")
        out[str(d["FIPS"]).zfill(5)] = {"rel_adh": n("TOTADH_2020"), "rel_evan": n("EVANADH_2020"), "rel_mprt": n("MPRTADH_2020"),
                                        "rel_bprt": n("BPRTADH_2020"), "rel_cath": n("CATHADH_2020"), "rel_orth": n("ORTHADH_2020"),
                                        "rel_lds": lds, "rel_jew": jew, "rel_mus": mus, "rel_oth": max(n("OTHADH_2020") - lds - jew - mus, 0.0),
                                        "rel_cng": n("TOTCNG_2020")}
    return out


def cvap_tracts(raw):
    z = zipfile.ZipFile(os.path.join(raw, "cvap2024.zip"))
    out = {}
    with z.open("Tract.csv") as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1")):
            if r["lnnumber"] == "1":   # the Total line only
                out[bx.tract_2020(r["geoid"][-11:])] = float(r["cvap_est"] or 0)   # Connecticut: 2022 codes -> 2020 (2026-12-19 review)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True); ap.add_argument("--raw", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    import build_keys as bk
    xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw}; t_cty = {r["tract_geoid"]: r["county_fips"] for r in xw}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    pop = {g: (d.get("B01001_001") or 0.0) for g, d in bk.acs_table("B01001", set(t_unit)).items()}
    cv = cvap_tracts(a.raw)
    print(f"CVAP: {len(cv):,} tracts, {sum(v for k, v in cv.items() if k in t_unit) / 1e6:.1f}M in the atlas", flush=True)
    tv = collections.defaultdict(lambda: collections.defaultdict(float))
    for g in t_unit:
        tv[g]["pop"] = pop.get(g, 0.0); tv[g]["cvap"] = cv.get(g, 0.0)
    ids = TG = None
    for yy in ("16", "20"):
        def run(yy=yy):
            nonlocal ids, TG
            if TG is None:
                ids, TG = tracts_5070()
            import shapely
            ta = shapely.area(TG); w = np.array([cv.get(i, 0.0) or pop.get(i, 0.0) for i in ids])
            res, miss = vest_year(a.raw, yy, ids, TG, ta, w)
            return {"tracts": res, "unplaced": miss}
        res = bx.cached(f"politics vest 20{yy} tracts v1", run, f"VEST 20{yy} precinct votes on 2020 tracts")
        for g, (d, r, t) in res["tracts"].items():
            tv[g][f"d{yy}"] += d; tv[g][f"r{yy}"] += r; tv[g][f"t{yy}"] += t
        print(f"VEST 20{yy}: {sum(v[2] for v in res['tracts'].values()):,.0f} votes on tracts, {res['unplaced']:,.0f} without a shape", flush=True)
    # religion: each 2020 county's figures shared to its tracts by population (old Connecticut counties included)
    rp = os.path.join(a.raw, "rcms2020.xlsx")
    if os.path.exists(rp):
        rel = religion(rp)
        t_c20 = {r["tract_geoid"]: r["county_fips_2020"] for r in xw}
        cp = collections.Counter()
        for g in t_unit:
            cp[t_c20[g]] += pop.get(g, 0.0)
        miss = sorted(c for c in rel if c not in cp)
        for g in t_unit:
            c = t_c20[g]
            if c in rel and cp[c] > 0:
                for f, v in rel[c].items():
                    tv[g][f] = v * pop.get(g, 0.0) / cp[c]
        print(f"Religion Census 2020: {len(rel):,} counties, {sum(v['rel_adh'] for v in rel.values()) / 1e6:.1f}M adherents; "
              f"counties not in the atlas: {miss[:10]}; atlas 2020 counties without a row: {sorted(c for c in cp if c not in rel and c[:2] != '72')[:10]}", flush=True)
    # 2024: NYT precincts scaled to county totals; counties the NYT does not cover take their totals by the tracts' 2020 votes
    nyt = [p for p in (os.path.join(a.raw, "nyt24"),) if glob.glob(os.path.join(p, "*.geojson.gz"))]
    est24 = []
    if nyt:
        def run24():
            nonlocal ids, TG
            if TG is None:
                ids, TG = tracts_5070()
            import shapely
            ta = shapely.area(TG); w = np.array([cv.get(i, 0.0) or pop.get(i, 0.0) for i in ids])
            return nyt_2024(nyt[0], ids, TG, ta, w)
        res = bx.cached("politics nyt 2024 tracts v1", run24, "New York Times 2024 precinct votes on 2020 tracts")
        ctl = county_2024(a.raw)
        V = collections.defaultdict(lambda: np.zeros(3)); byc = collections.defaultdict(list)
        for g in t_unit:
            c = t_cty[g]; c = "02" if c[:2] == "02" else c; byc[c].append(g)
        for g, v in res["tracts"].items():
            if g in t_cty:
                c = t_cty[g]; V["02" if c[:2] == "02" else c] += np.array(v)
        for c, gs in byc.items():
            if c[:2] == "72":   # Puerto Rico has no presidential vote
                continue
            D_, R_, T_ = ctl.get(c, (0.0, 0.0, 0.0)); vd, vr, vt = V[c] if c in V else (0.0, 0.0, 0.0)
            if D_ + R_ <= 0:   # no county total: the precincts as they are
                D_, R_ = vd, vr
            if vd + vr >= 0.5 * (D_ + R_) and vd > 0 and vr > 0:
                fd, fr, fo = D_ / vd, R_ / vr, (D_ + R_) / (vd + vr)
                for g in gs:
                    d, r, t = res["tracts"].get(g, (0.0, 0.0, 0.0))
                    tv[g]["d24"] = d * fd; tv[g]["r24"] = r * fr; tv[g]["t24"] = d * fd + r * fr + max(t - d - r, 0.0) * fo
            else:
                est24.append(c)
                s20 = [sum(tv[g][k] for g in gs) for k in ("d20", "r20", "t20")]
                for g in gs:
                    tv[g]["d24"] = D_ * tv[g]["d20"] / s20[0] if s20[0] else 0.0; tv[g]["r24"] = R_ * tv[g]["r20"] / s20[1] if s20[1] else 0.0
                    tv[g]["t24"] = max(T_, D_ + R_) * tv[g]["t20"] / s20[2] if s20[2] else 0.0
        print(f"NYT 2024: {sum(v[2] for v in res['tracts'].values()):,.0f} votes on tracts; {len(est24)} counties from county totals by 2020 votes: {est24[:12]}", flush=True)
    # sums
    C, U, SA = (collections.defaultdict(lambda: collections.defaultdict(float)) for _ in range(3))
    off = collections.Counter()
    for g, d in tv.items():
        if g not in t_unit:
            off["t20"] += d.get("t20", 0.0); continue
        for f, v in d.items():
            C[t_cty[g]][f] += v; U[t_unit[g]][f] += v
            if t_sa.get(g):
                SA[t_sa[g]][f] += v
    rnd = lambda x: round(x, 2)
    # tract values for the atlas indicator tables (regions/atlas/build_indicators.py), which sum them to units, subareas,
    # community areas and every larger area
    with gzip.open(os.path.join(HERE, "politics_tracts.csv.gz"), "wt", newline="") as fh:
        w = csv.writer(fh); w.writerow(["tract"] + F)
        for g in sorted(t_unit):
            w.writerow([g] + [rnd(tv[g].get(f, 0.0)) for f in F])
    base_c = json.load(open(os.path.join(a.pillars, "base", "counties.json")))["rows"]
    base_u = json.load(open(os.path.join(a.pillars, "base", "units.json")))["rows"]
    crows = {c: [rnd(C.get(c, {}).get(f, 0.0)) for f in F] for c in base_c}
    urows = {k: (crows[k] if k in crows else [rnd(U.get(k, {}).get(f, 0.0)) for f in F]) for k in base_u}
    par = json.load(open(os.path.join(a.pillars, "..", "geo", "subareas.json")))["subareas"]
    srows = {x: [rnd(SA.get(x, {}).get(f, 0.0)) for f in F] for ss in par.values() for x in ss}
    tot = {f: sum(r[i] for r in crows.values()) for i, f in enumerate(F)}
    cf = {"view": "politics", "version": VERSION, "unit": "county", "est24": sorted(est24), "fields": F, "field_labels": LAB, "additive": F, "totals": tot,
          "notes": __doc__.split("\n\n")[0], "rows": crows}
    uf = {"view": "politics", "version": VERSION + " (atlas units)", "unit": "atlas unit: whole counties as their county row; pieces and subareas sum their tracts",
          "fields": F, "field_labels": LAB, "additive": F, "totals": tot, "rows": urows, "subareas": srows}
    json.dump(cf, open(os.path.join(HERE, "politics_counties.json"), "w"), separators=(",", ":"))
    json.dump(uf, open(os.path.join(HERE, "politics_units.json"), "w"), separators=(",", ":"))
    print(f"politics: {len(crows):,} counties, {len(urows):,} units, {len(srows):,} subareas; votes outside atlas tracts (2020) {off['t20']:,.0f}; totals " +
          ", ".join(f"{f} {tot[f]:,.0f}" for f in F))


if __name__ == "__main__":
    main()
