"""Community-area files for the Metro Viewer, one per metro area (docs/specs/community-areas.md, phase 2).

Reads the community areas (regions/pieces: crosswalk_tract_community.csv, community_areas_summary.csv,
community_areas.geojson) and their indicators (indicators_communities.csv, from build_indicators.py: tract sums, no QCEW
or BEA), and writes communities/<cbsa>.json next to this script, one per metro area:
  fields     indicator ids with values (the catalogue order of indicators.json, without the QCEW and BEA ones)
  n          per field, how many of all community areas have a value (for ranks)
  flagged    the ACS rate and ratio indicators that carry a reliability flag
  areas      {community_id: {n name, p parent, k kind, s settlement type (index into indicators.json's settlement types),
             l land in square miles, v values (in field order), r ranks among all community areas (1 = highest),
             f flags (one digit per flagged indicator: 0 reliable, 1 use with care, 2 unreliable)}}
  geo        the shapes (GeoJSON, coordinates to 4 decimals, about 11 m), property id
and communities/index.json: the metro areas with their area counts and file names, the fields, flag thresholds and notes.

Reliability (ACS 2020-2024 margins of error at 90%, from the same table-based summary files): a component's margin is
the root sum of squares of its tract and variable margins, counting only the largest margin among cells whose estimate
is zero (Census Bureau, Understanding and Using ACS Data, 2020, ch. 8); a rate's margin is
sqrt(MOE_num^2 - p^2 MOE_den^2) / den (the ratio form, with +, where that is negative) and a ratio's
sqrt(MOE_num^2 + R^2 MOE_den^2) / den. CV = (MOE / 1.645) / value: up to 0.15 reliable, 0.15-0.30 use with care, over 0.30
unreliable (a zero value with a margin counts as unreliable). Medians (household income, home value), the Gini index,
CDC PLACES (model-based), life expectancy and upward mobility (their own models) and the settlement shares carry no
flag. Tracts that the summary file leaves out (14 in Suffolk County, NY, filled from the county remainder) add no margin.
usage: python3 build_community_files.py --cache DIR
"""
import argparse, collections, csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path[:0] = [HERE, os.path.join(R, "pieces"), os.path.join(R, "keys")]
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402
import build_indicators as bi  # noqa: E402

OUT = os.path.join(HERE, "communities")
CARE, UNRELIABLE = 0.15, 0.30
SPECIAL = {"acs_commuters": [("B08301", "001"), ("B08301", "021")]}   # workers less those working at home


def acs_cells(table, tracts):
    """{tract: {var: (estimate, margin)}} from an ACS table-based summary file; margin 0 where the estimate is controlled
    (annotation -555555555 or *****), None where there is no margin."""
    out = {}
    def num(v):
        if v in ("", "null"):
            return None
        if v.startswith("*") or v == "-555555555":
            return "ctrl"
        x = float(v)
        return x if x >= 0 else None
    with open(bx.fetch(bk.ACS.format(t=table.lower()), f"acsdt5y2024-{table.lower()}.dat"), encoding="latin-1") as fh:
        head = fh.readline().rstrip("\n").split("|")
        for line in fh:
            if not line.startswith("1400000US"):
                continue
            f = line.rstrip("\n").split("|"); g = bx.tract_2020(f[0][9:])
            if g not in tracts:
                continue
            row = dict(zip(head[1:], f[1:])); d = {}
            for h in head[1:]:
                if "_E" in h:
                    v = h.split("_E")[1]; e, m = num(row[h]), num(row.get(h.replace("_E", "_M"), ""))
                    d[v] = (None if e == "ctrl" else e, 0.0 if m == "ctrl" else m)
            out[g] = d
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    P = os.path.join(R, "pieces")
    comm_of = {r["tract_geoid"]: r["community_id"] for r in csv.DictReader(open(os.path.join(P, "crosswalk_tract_community.csv")))}
    head = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(P, "community_areas_summary.csv")))}
    ind = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "indicators_communities.csv")))}
    comp = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "components_communities.csv")))}
    order = [i for _, ids in bi.THEMES for i in ids]
    cat = {c[0]: c for c in bi.CATALOGUE}
    fields = [i for i in order if any(ind[k][i] != "" for k in ind)]
    import tract_sources as tsrc

    # margins of the ACS components behind rate and ratio indicators
    spec = {n: [(t, v) for v in vs] for n, (t, vs) in bi.ACS_COMP.items()}; spec.update(SPECIAL)
    flagged = [i for i in fields if cat[i][3] in ("rate", "ratio") and cat[i][4] in spec and cat[i][5] in spec]
    need = sorted({n for i in flagged for n in (cat[i][4], cat[i][5])})
    tables = sorted({t for n in need for t, _ in spec[n]})
    cells = {t: acs_cells(t, set(comm_of)) for t in tables}
    print(f"margins from {len(tables)} ACS tables for {len(need)} components, {len(flagged)} indicators", flush=True)
    moe = collections.defaultdict(dict)   # community: {component: margin}
    for n in need:
        sq, zmax = collections.Counter(), collections.Counter()
        for g, k in comm_of.items():
            for t, v in spec[n]:
                e, m = cells[t].get(g, {}).get(v, (None, None))
                if m is None:
                    continue
                if e == 0:
                    zmax[k] = max(zmax[k], m)
                else:
                    sq[k] += m * m
        for k in head:
            moe[k][n] = math.sqrt(sq[k] + zmax[k] ** 2)
    flags, tally = {}, collections.defaultdict(collections.Counter)
    for k in head:
        out = []
        for i in flagged:
            nu, de = cat[i][4], cat[i][5]
            x, y = comp[k][nu], comp[k][de]
            if x == "" or y == "" or not float(y):
                out.append("0"); continue
            x, y = float(x), float(y); v = x / y; mn, md = moe[k][nu], moe[k][de]
            if cat[i][3] == "rate":
                rad = mn * mn - v * v * md * md
                m = math.sqrt(rad if rad >= 0 else mn * mn + v * v * md * md) / y
            else:
                m = math.sqrt(mn * mn + v * v * md * md) / y
            cv = (m / 1.645) / v if v else (math.inf if m else 0.0)
            f = "2" if cv > UNRELIABLE else "1" if cv > CARE else "0"
            out.append(f); tally[i][f] += 1
        flags[k] = "".join(out)

    # national ranks (1 = highest) among all community areas with a value
    val = {k: [None if ind[k][i] == "" else (float(ind[k][i]) if "." in ind[k][i] else int(ind[k][i])) for i in fields] for k in head}
    ranks = {k: [None] * len(fields) for k in head}; ncount = []
    for j in range(len(fields)):
        have = sorted((v[j], k) for k, v in val.items() if v[j] is not None)
        ncount.append(len(have)); have.reverse()
        prev, r = None, 0
        for pos, (x, k) in enumerate(have, 1):
            if x != prev:
                r, prev = pos, x
            ranks[k][j] = r

    # shapes, rounded
    def rnd(c):
        return [rnd(x) for x in c] if isinstance(c[0], list) else [round(c[0], 4), round(c[1], 4)]
    geo = {f["properties"]["community_id"]: {"type": f["geometry"]["type"], "coordinates": rnd(f["geometry"]["coordinates"])}
           for f in json.load(open(os.path.join(P, "community_areas.geojson")))["features"]}
    mname = {r["cbsa"]: r["name"] for r in csv.DictReader(open(os.path.join(HERE, "indicators_metros.csv")))}
    settle = {t: j for j, t in enumerate(tsrc.SETTLEMENT)}
    os.makedirs(OUT, exist_ok=True)
    by_m = collections.defaultdict(list)
    for k, h in head.items():
        by_m[h["metro"]].append(k)
    index, sizes = {}, []
    for m in sorted(by_m):
        ks = sorted(by_m[m])
        doc = {"cbsa": m, "name": mname.get(m, m), "fields": fields, "n": ncount, "flagged": flagged,
               "areas": {k: {"n": head[k]["name"], "p": head[k]["parent_id"], "k": head[k]["kind"],
                             "s": settle.get(ind[k]["settlement_type"]), "l": round(float(comp[k]["land_sqmi"] or 0), 3),
                             "v": val[k], "r": ranks[k], "f": flags[k]} for k in ks},
               "geo": {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"id": k}, "geometry": geo[k]} for k in ks if k in geo]}}
        fn = os.path.join(OUT, f"{m}.json")
        json.dump(doc, open(fn, "w"), separators=(",", ":"), ensure_ascii=False)
        sizes.append((os.path.getsize(fn), m)); index[m] = [mname.get(m, m), len(ks), f"{m}.json"]
    json.dump({"metros": index, "fields": fields, "flagged": flagged, "thresholds": {"care": CARE, "unreliable": UNRELIABLE},
               "notes": "Community areas (regions/pieces, release " + open(os.path.join(P, "VERSION")).read().strip() + "): indicators summed "
                        "from 2020 tracts; QCEW and BEA figures are not shown at this level. Flags: coefficient of variation of the ACS "
                        "2020-2024 estimate (90% margins of error), over 0.15 use with care, over 0.30 unreliable."},
              open(os.path.join(OUT, "index.json"), "w"), separators=(",", ":"))

    # checks: every area in one file, values as in the table, shapes for all
    seen = collections.Counter()
    for m in by_m:
        d = json.load(open(os.path.join(OUT, f"{m}.json")))
        for k, x in d["areas"].items():
            seen[k] += 1
            assert x["v"] == val[k] and len(x["f"]) == len(flagged), k
        assert len(d["geo"]["features"]) == len(d["areas"]), m
    assert set(seen) == set(head) and max(seen.values()) == 1
    sizes.sort()
    print(f"{len(by_m)} metro files, {len(head):,} areas, {sum(s for s, _ in sizes) / 1e6:.1f} MB; median {sizes[len(sizes) // 2][0] / 1e3:.0f} KB, "
          f"largest {sizes[-1][1]} {sizes[-1][0] / 1e3:.0f} KB")
    print("flags (share of areas: use with care / unreliable):")
    for i in flagged:
        t = tally[i]; n = sum(t.values()) or 1
        print(f"  {i:28} {t['1'] / n:6.1%} {t['2'] / n:6.1%}")


if __name__ == "__main__":
    main()
