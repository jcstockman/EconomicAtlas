"""Bank headquarters in the published Finance county file (data/pillars/finance/counties.json, v1.0 -> v1.0.1, 2026-12-01).

The v1 county file put Wells Fargo & Company ($1.92T) and SoFi in Marin County, with none of San Francisco's holding
company assets in San Francisco (the same Marin / San Francisco slip the Tourism file had), and it placed foreign banks'
US holding companies at the main office of their largest US bank (TD and Santander in Wilmington DE, UBS in Salt Lake
City, HSBC in Tysons VA). This script re-places the bank-headquarters component (20% of the pillar) for every county:
  holding companies  FDIC active institutions, assets summed by top holding company (RSSDHCR; a bank with no holding
                     company is its own), placed at the holding company's city (CITYHCR, STALPHCR; the bank's own city when
                     it has none): the Census place of that name in the state (2020 Gazetteer), in the county with most of
                     the place's jobs (LODES 8 WAC 2024, all jobs; Alaska and Michigan 2021). A city that is not a Census
                     place (a township) falls back to the bank's own county (FDIC STCNTY).
  foreign parents    a holding company whose city is abroad is placed at its US headquarters: the table below for the
                     largest (US intermediate holding company or US bank headquarters), the main office of its largest
                     US bank for the rest (as v1).
  territories        a holding company based in Puerto Rico or another territory counts only its banks in the states, at
                     the main office of the largest of them (Popular: Popular Bank, New York).
  points             p_hq = 200 points x the county's sum of sqrt(assets) per holding company / the national sum (v1's
                     method, unchanged); pts = p_jobs + p_dep + p_aum + p_hq.
Only hq_assets, p_hq and pts change. Reads the original as counties_v1.json and detail_v1.json next to the published files
(copied there on the first run), writes the corrected counties.json and detail.json there and finance_counties.json
next to this script.
usage: python3 fix_finance_counties.py --pillars DIR --cache DIR
"""
import argparse, collections, csv, gzip, io, json, math, os, re, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pieces")); sys.path.insert(0, os.path.join(HERE, "..", "keys"))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402
from build_finance_units import fdic, GAZ, norm  # noqa: E402

FOREIGN = {  # RSSDHCR of a foreign parent: (US headquarters city, state, county when the city is not a Census place, what)
    "1238565": ("Cherry Hill", "NJ", "34007", "TD Bank US Holding Company (TD Bank, America's Most Convenient Bank)"),
    "1239254": ("Boston", "MA", None, "Santander Holdings USA"),
    "1857108": ("New York", "NY", None, "HSBC USA Inc."),
    "4795461": ("New York", "NY", None, "UBS Americas Holding LLC"),
    "1231418": ("New York", "NY", None, "Barclays US LLC"),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    d = os.path.join(a.pillars, "finance")
    for f in ("counties", "detail"):
        pub, orig = os.path.join(d, f + ".json"), os.path.join(d, f + "_v1.json")
        if not os.path.exists(orig):
            if json.load(open(pub)).get("version", "1.0") != "1.0" and f == "counties":
                raise SystemExit("counties.json is already corrected and counties_v1.json is missing")
            shutil.copy(pub, orig)
    fin = json.load(open(os.path.join(d, "counties_v1.json"))); det = json.load(open(os.path.join(d, "detail_v1.json")))
    F = {f: i for i, f in enumerate(fin["fields"])}
    xw = json.load(open(os.path.join(a.pillars, "..", "geo", "crosswalk.json")))["counties"]

    inst = fdic("institutions", "ACTIVE:1", "CERT,ASSET,RSSDHCR,NAMEHCR,NAME,CITYHCR,STALPHCR,CITY,STALP,STCNTY")
    hc = {}
    for i in inst:
        k = str(i["RSSDHCR"]) if i.get("RSSDHCR") and str(i["RSSDHCR"]) != "0" else "cert" + str(i["CERT"])
        v = hc.setdefault(k, {"assets": 0.0, "name": None, "city": None, "st": None, "banks": collections.Counter()})
        x = (i.get("ASSET") or 0) / 1000.0; v["assets"] += x
        v["banks"][(i.get("CITY"), i.get("STALP"), str(i.get("STCNTY") or "").zfill(5))] += x
        if v["name"] is None:
            own = k[:4] != "cert" and i.get("CITYHCR")
            v["name"] = (i.get("NAMEHCR") if own else None) or i.get("NAME")
            v["city"], v["st"] = (i["CITYHCR"], i.get("STALPHCR")) if own else (i.get("CITY"), i.get("STALP"))
    for k, v in hc.items():
        if k in FOREIGN:
            v["city"], v["st"], v["cty"], v["us"] = FOREIGN[k]
        elif not re.fullmatch(r"[A-Z]{2}", str(v["st"] or "")):          # abroad: the largest US bank's main office
            (v["city"], v["st"], _), _ = v["banks"].most_common(1)[0]

    gaz = collections.defaultdict(list)
    with zipfile.ZipFile(bx.fetch(GAZ)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            g = dict(zip(h, [x.strip() for x in row])); gaz[(g["USPS"], norm(g["NAME"]))].append(g["GEOID"])
    gaz[("HI", "honolulu")] = gaz[("HI", "urban honolulu")]
    want = {}
    for k, v in hc.items():
        pl = gaz.get((v["st"], norm(v["city"] or "")))
        if pl:
            want.setdefault(pl[0], []).append(k)
    # place -> county -> jobs, for the places named (LODES all jobs by block; 2020 blocks, Connecticut to planning regions)
    def cty_of(t):   # a 2020 tract's current county (Connecticut: its planning region)
        return bx.cty(t)
    PJ = collections.defaultdict(collections.Counter)
    for ss in sorted({p[:2] for p in want}):
        st = bk.ST[ss]; up = st.upper(); place = {}
        with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=ss, ST=up))).open(f"BlockAssign_ST{ss}_{up}_INCPLACE_CDP.txt") as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
            for bl, pl in r:
                if pl and ss + pl in want:
                    place[bl] = ss + pl
        for yr in [bk.LODES_YEAR.get(st, "2024"), "2023", "2022", "2021"]:   # the latest year LODES has for the state
            try:
                wac = bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=yr)); break
            except Exception:
                p_ = os.path.join(a.cache, bk.LODES.format(st=st, jt="JT00", yr=yr).rsplit("/", 1)[1])
                if os.path.exists(p_) and not os.path.getsize(p_):
                    os.remove(p_)
        with gzip.open(wac, "rt") as fh:
            r = csv.reader(fh); hh = next(r); ia = hh.index("C000")
            for row in r:
                pl = place.get(row[0])
                if pl:
                    PJ[pl][cty_of(row[0][:11])] += int(row[ia])
    ct = collections.Counter(); out = []
    S, A = collections.defaultdict(float), collections.defaultdict(float)
    for k, v in hc.items():
        if v["assets"] <= 0:
            continue
        pl = gaz.get((v["st"], norm(v["city"] or "")))
        c = v.get("cty") or (PJ[pl[0]].most_common(1)[0][0] if pl and PJ.get(pl[0]) else None)
        if c is None:
            c = v["banks"].most_common(1)[0][0][2]; ct["fallback: bank county"] += 1
        else:
            ct["place"] += 1
        if c not in fin["rows"]:   # a territory's holding company (Popular, San Juan): only its banks in the states, at the largest
            us = {b: x for b, x in v["banks"].items() if b[2] in fin["rows"]}
            if not us:
                continue
            v["assets"] = sum(us.values()); c = max(us, key=us.get)[2]; ct["territory: banks in the states"] += 1
        S[c] += math.sqrt(v["assets"]); A[c] += v["assets"]
        out.append([(v["name"] or "").title(), c, round(v["assets"]), v.get("us"), v["city"], v["st"]])
    tot = sum(x for c, x in S.items() if c in fin["rows"]); P = sum(r[F["p_hq"]] for r in fin["rows"].values())
    rows, old = {}, fin["rows"]
    missing = [c for c in S if c not in old]
    for c, r in old.items():
        r = list(r); r[F["hq_assets"]] = round(A.get(c, 0.0), 1); r[F["p_hq"]] = round(P * S.get(c, 0.0) / tot, 6)
        r[F["pts"]] = round(sum(r[F[x]] for x in ("p_jobs", "p_dep", "p_aum", "p_hq")), 6); rows[c] = r
    fin2 = dict(fin); fin2["rows"] = rows; fin2["version"] = "1.0.1"
    fin2["totals"] = dict(fin.get("totals", {}), hq_assets=round(sum(A.values())))
    fin2["notes"] = (fin.get("notes") or []) + ["v1.0.1 (2026-12-01): bank headquarters re-placed for every county "
                    "(regions/pillars/fix_finance_counties.py): each holding company in the county with most of its headquarters "
                    "city's jobs, foreign parents at their US headquarters. Wells Fargo and SoFi move from Marin to San Francisco; "
                    "TD to Camden NJ, Santander to Suffolk MA, HSBC, UBS and Barclays to New York County."]
    out.sort(key=lambda r: -r[2])
    det2 = dict(det); det2["holding_companies"] = [r[:3] for r in out[:400]]
    for f, obj in (("counties", fin2), ("detail", det2)):
        json.dump(obj, open(os.path.join(d, f + ".json"), "w"), separators=(",", ":"))
    json.dump(fin2, open(os.path.join(HERE, "finance_counties.json"), "w"), separators=(",", ":"))
    moves = sorted(((round(rows[c][F["p_hq"]] - old[c][F["p_hq"]], 3), c) for c in old), key=lambda t: -abs(t[0]))
    print(f"holding companies {len(out):,} ({dict(ct)}); assets ${sum(A.values()) / 1e6:.2f}T (v1 ${fin['totals']['hq_assets'] / 1e6:.2f}T); "
          f"p_hq total {P:.3f}; counties not in the file {missing}; largest p_hq changes {moves[:16]}")
    for r in out[:20]:
        print("  ", r)


if __name__ == "__main__":
    main()
