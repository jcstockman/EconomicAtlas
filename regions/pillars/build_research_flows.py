"""Research collaboration flows for Universities & Research (docs/specs/layers.md, Pillar review: new data, 2026-12-01).

Co-authorship links 2021-2025 between US research institutions, from OpenAlex:
  institutions   every US institution in OpenAlex with more than 300 works (universities, hospitals, labs and other
                 facilities, nonprofits, government), companies and funders left out; placed in the county containing its
                 OpenAlex coordinates (Census cartographic county boundaries 2024, Connecticut planning regions)
  links          for each institution, the articles and reviews 2021-2025 it shares with each other institution (OpenAlex
                 group_by on
                 authorships.institutions.id, the 200 largest partners; datasets and other work types left out); a
                 pair's links are the smaller of its two counts and at most half of the smaller institution's own output
                 (a pair outside one side's 200 largest partners takes the other side's count). A work with authors at
                 three institutions makes three links.
  areas          county pairs are the sums of their institutions' links; links inside one area are local to it. Written
                 for counties, CBSAs, metropolitan divisions and CSAs as the viewer's generic flows (pairs under 25 links
                 dropped), with each area's links to other areas and inside itself.
Writes research_flows.json next to this script (published as data/pillars/research/flows.json). OpenAlex answers are
cached in the cache directory (openalex_*), so a rebuild makes no requests.
usage: python3 build_research_flows.py --cache DIR --geo DIR   (geo: the atlas's data/geo, for crosswalk.json)
"""
import argparse, collections, io, json, os, sys, time, urllib.parse, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pieces"))
import build_crosswalk as bx  # noqa: E402

API = "https://api.openalex.org"
UA = {"User-Agent": "EconomicAtlas-build/1.0"}
TYPES = {"education", "healthcare", "facility", "nonprofit", "government", "archive", "other"}
YEARS = "2021-2025"
WTYPES = "article|review"   # journal articles and reviews: OpenAlex also lists datasets, which made one lab pair 1.1M "works"
MIN_PAIR = 25
COUNTY_SHP = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip"


def get(url, tries=6):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return json.load(r)
        except Exception as e:
            if t == tries - 1:
                raise
            time.sleep(5 * (t + 1))


def institutions():
    p = os.path.join(bx.CACHE, "openalex_institutions_us.json")
    if os.path.exists(p):
        return json.load(open(p))
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({"filter": "country_code:US,works_count:>300", "per-page": 200, "page": page,
                                    "select": "id,display_name,geo,type,works_count"})
        d = get(f"{API}/institutions?{q}"); out += d["results"]
        if len(d["results"]) < 200 or page * 200 >= 10000:
            break
        page += 1
    json.dump(out, open(p, "w")); return out


def partners(ids):
    """{institution: {partner: works}}, cached one line per institution."""
    p = os.path.join(bx.CACHE, f"openalex_coauthors_{YEARS}_articles.jsonl"); done = {}
    if os.path.exists(p):
        for line in open(p):
            x = json.loads(line); done[x[0]] = x[1]
    with open(p, "a") as fh:
        for n, i in enumerate(ids):
            if i in done:
                continue
            q = urllib.parse.urlencode({"filter": f"institutions.id:{i},publication_year:{YEARS},type:{WTYPES}", "group_by": "authorships.institutions.id", "per-page": 200})
            d = get(f"{API}/works?{q}")
            g = {x["key"].rsplit("/", 1)[1]: x["count"] for x in d.get("group_by", []) if x.get("key")}
            done[i] = g; fh.write(json.dumps([i, g]) + "\n"); fh.flush()
            if n % 200 == 0:
                print(f"  partners {n:,}/{len(ids):,}", flush=True)
            time.sleep(0.12)
    return done


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--geo", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    import shapefile
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    inst = [x for x in institutions() if x.get("type") in TYPES and x.get("geo") and x["geo"].get("latitude") is not None]
    z = zipfile.ZipFile(bx.fetch(COUNTY_SHP)); base = [n for n in z.namelist() if n.endswith(".shp")][0][:-4]
    sf = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), dbf=io.BytesIO(z.read(base + ".dbf")))
    geoms, fips = [], []
    for sr in sf.iterShapeRecords():
        geoms.append(shape(sr.shape.__geo_interface__)); fips.append(sr.record["GEOID"])
    tree = STRtree(geoms)
    cty = {}
    for x in inst:
        pt = Point(x["geo"]["longitude"], x["geo"]["latitude"]); hit = [fips[k] for k in tree.query(pt) if geoms[k].covers(pt)]
        if hit:
            cty[x["id"].rsplit("/", 1)[1]] = hit[0]
    ids = sorted(cty)
    print(f"institutions: {len(inst):,} US research institutions with coordinates, {len(ids):,} in a county")
    P = partners(ids)
    pair, own = {}, {i: g.get(i, 0) for i, g in P.items()}
    capped = 0
    for i, g in P.items():
        for j, n in g.items():
            if j == i or j not in cty:
                continue
            m = P.get(j, {}).get(i)
            v = min(n, m) if m is not None else n
            lim = 0.5 * min(own.get(i) or v, own.get(j) or v)
            if v > lim:
                v = lim; capped += 1
            k = (i, j) if i < j else (j, i); pair[k] = max(pair.get(k, 0), v)
    print(f"  pairs capped at half the smaller institution's output: {capped}")
    xw = json.load(open(os.path.join(a.geo, "crosswalk.json")))["counties"]
    key = {"county": lambda c: c, "cbsa": lambda c: (xw.get(c) or [None] * 5)[2], "div": lambda c: ((xw.get(c) or [None] * 5)[3] or (xw.get(c) or [None] * 5)[2]),
           "csa": lambda c: (xw.get(c) or [None] * 5)[4]}
    levels = {}
    for lv, kf in key.items():
        pr, stats = collections.Counter(), collections.defaultdict(lambda: [0, 0, 0])
        for (i, j), n in pair.items():
            x, y = kf(cty[i]), kf(cty[j])
            if not x or not y:
                continue
            if x == y:
                stats[x][2] += n
            else:
                stats[x][0] += n; stats[y][0] += n; stats[x][1] += n; stats[y][1] += n
                pr[(x, y) if x < y else (y, x)] += n
        levels[lv] = {"pairs": [[x, y, round(n)] for (x, y), n in sorted(pr.items(), key=lambda kv: -kv[1]) if n >= MIN_PAIR],
                      "stats": {k: [round(x) for x in v] for k, v in stats.items()}}
    out = {"source": f"OpenAlex (articles and reviews {YEARS}; institutions with 300+ works), retrieved 2026-12-01", "unit": "co-authorship links (works)",
           "note": "Articles and reviews 2021-2025 shared by research institutions in two areas (OpenAlex): a pair of institutions counts the "
                   "smaller of their two counts of shared works, at most half the smaller institution's output; a work with authors in three "
                   "areas makes three links. Links are not directed: each pair is listed once. Pairs under 25 links dropped; links inside one "
                   "area are local to it.",
           "fields": {"stats": ["links with other areas", "links with other areas", "links inside the area"], "pairs": ["area", "area", "links"]},
           "symmetric": True, "levels": levels}
    json.dump(out, open(os.path.join(HERE, "research_flows.json"), "w"), separators=(",", ":"))
    top = sorted(levels["cbsa"]["pairs"], key=lambda r: -r[2])[:5]
    print(f"research_flows.json: {len(pair):,} institution pairs; county pairs {len(levels['county']['pairs']):,}, CBSA pairs "
          f"{len(levels['cbsa']['pairs']):,}; largest CBSA pairs {top}")


if __name__ == "__main__":
    main()
