"""Pilot (2026-12-07): districts of about 1M and over split into smaller districts built from subareas.

Building blocks inside a district: the subareas of each atlas unit that has them (PUMA parts of county pieces and of
whole counties with two or more), and whole units otherwise. A district of SPLIT_AT or more is cut into k contiguous
parts (k = ceil(pop / PART_AIM)), chosen among every contiguous labelling of its blocks (exhaustive for two parts; larger
k by repeated halving) by
    score = commuting kept inside the parts (share of the district's two-way LODES flows between its blocks)
            - W_BAL x imbalance (|largest - smallest| / district) - W_UNIT x units cut - W_BND x share of inner boundary cut
with every part of PART_MIN or more. Between SPLIT_AT and KEEP_BELOW the district stays whole when no split gives both
parts PART_KEEP or more (discretion for districts just at the line). Subregions are unchanged: splits stay inside one
district. Names are provisional: the two largest blocks' names.

usage: python3 pilot_districts.py --cache DIR --metros 12060,19100,... --out DIR
"""
import argparse, collections, csv, gzip, itertools, json, math, os, sys

import numpy as np
import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

SPLIT_AT, KEEP_BELOW = 950_000, 1_050_000
PART_AIM, PART_MIN, PART_KEEP = 850_000, 330_000, 400_000
W_BAL, W_UNIT, W_BND = 0.6, 0.08, 0.15
ST = {"01": "al", "04": "az", "06": "ca", "08": "co", "09": "ct", "10": "de", "11": "dc", "12": "fl", "13": "ga", "17": "il", "18": "in",
      "21": "ky", "22": "la", "24": "md", "25": "ma", "26": "mi", "27": "mn", "29": "mo", "32": "nv", "34": "nj", "36": "ny", "37": "nc",
      "39": "oh", "40": "ok", "41": "or", "42": "pa", "45": "sc", "47": "tn", "48": "tx", "49": "ut", "51": "va", "53": "wa", "55": "wi"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--metros", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; os.makedirs(a.out, exist_ok=True)
    keep = set(a.metros.split(","))
    D = {d["district_id"]: d for d in csv.DictReader(open(os.path.join(HERE, "districts.csv"))) if d["cbsa"] in keep}
    xw = [r for r in csv.DictReader(open(os.path.join(HERE, "crosswalk_unit_metro.csv"))) if r["district_id"] in D]
    upop = {r["unit_id"]: float(r["pop2025"]) for r in xw}; udist = {r["unit_id"]: r["district_id"] for r in xw}
    ushape = {f["properties"]["unit_id"]: shape(f["geometry"]) for f in json.load(open(os.path.join(HERE, "metro_units.geojson")))["features"]}
    uname = {f["properties"]["unit_id"]: f["properties"]["name"] for f in json.load(open(os.path.join(HERE, "metro_units.geojson")))["features"]}
    SA = {f["properties"]["subarea_id"]: f for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]}
    sapop = {r["subarea_id"]: float(r["pop2025"]) for r in csv.DictReader(open(os.path.join(R, "atlas", "indicators_subareas.csv")))}
    by_unit = collections.defaultdict(list)
    for s, f in SA.items():
        by_unit[f["properties"]["piece_id"]].append(s)
    # blocks
    blk = {}   # id -> dict(dist, unit, pop, geom, name)
    for u, d in udist.items():
        if by_unit.get(u):
            for s in by_unit[u]:
                blk[s] = {"dist": d, "unit": u, "pop": sapop[s], "geom": shapely.make_valid(shape(SA[s]["geometry"])), "name": SA[s]["properties"]["name"]}
        else:
            blk[u] = {"dist": d, "unit": u, "pop": upop[u], "geom": shapely.make_valid(ushape[u]), "name": uname.get(u, u)}
    # tracts -> blocks
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))) if r["subarea_id"]}
    t_b = {}
    for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))):
        t = r["tract_geoid"]; b = t_sa.get(t) if t_sa.get(t) in blk else r["unit_id"] if r["unit_id"] in blk else None
        if b:
            t_b[t] = b
    # commuting between blocks (LODES main and aux: jobs in the state, residents in or out of it)
    def flows():
        F = collections.Counter(); sts = sorted({t[:2] for t in t_b})
        for s2 in sts:
            for part in ("main", "aux"):
                p = None
                for yr in ("2024", "2023", "2022", "2021"):
                    q = os.path.join(a.cache, f"{ST[s2]}_od_{part}_JT00_{yr}.csv.gz")
                    if os.path.exists(q):
                        p = q; break
                if not p:
                    p = bx.fetch(f"https://lehd.ces.census.gov/data/lodes/LODES8/{ST[s2]}/od/{ST[s2]}_od_{part}_JT00_2024.csv.gz")
                with gzip.open(p, "rt") as fh:
                    rd = csv.reader(fh); next(rd)
                    for w, h, n, *_ in rd:
                        bw, bh = t_b.get(w[:11]), t_b.get(h[:11])
                        if bw and bh and bw != bh and blk[bw]["dist"] == blk[bh]["dist"]:
                            F["|".join(sorted((bw, bh)))] += int(n)
                print(f"  flows {s2} {part}: {len(F):,} pairs", flush=True)
        return dict(F)
    F = bx.cached("pilot district block flows v1 " + a.metros, flows, "LODES 8 OD between district blocks (pilot)")
    F = {tuple(k.split("|")): v for k, v in F.items()}
    out_rows, feats = [], []
    for d, dd in sorted(D.items()):
        bs = sorted(b for b in blk if blk[b]["dist"] == d)
        P = sum(blk[b]["pop"] for b in bs)
        parts = [bs]
        note = "unchanged (under %.2fM)" % (SPLIT_AT / 1e6)
        if P >= SPLIT_AT and len(bs) > 1:
            k = max(2, math.ceil(P / PART_AIM))
            res = split(bs, k, blk, F)
            if res is None:
                note = "kept: no contiguous split with parts of %.2fM+" % (PART_MIN / 1e6)
            elif P < KEEP_BELOW and min(sum(blk[b]["pop"] for b in g) for g in res) < PART_KEEP:
                note = "kept: just over the line and no split with parts of %.2fM+" % (PART_KEEP / 1e6)
            else:
                parts = res; note = "split into %d" % len(res)
        elif P >= SPLIT_AT:
            note = "kept: one block (no subareas)"
        for i, g in enumerate(parts):
            gp = sum(blk[b]["pop"] for b in g)
            ids = d if len(parts) == 1 else f"{d}{'abcdef'[i]}"
            nm = dd["name"] if len(parts) == 1 else name_of(g, blk)
            units = sorted({blk[b]["unit"] for b in g})
            out_rows.append({"district_id": ids, "parent_district": d, "cbsa": dd["cbsa"], "subregion_id": dd["subregion_id"], "name": nm,
                             "pop2025": round(gp), "blocks": len(g), "units": len(units), "note": note, "members": "; ".join(blk[b]["name"] for b in sorted(g, key=lambda b: -blk[b]["pop"]))})
            geom = unary_union([blk[b]["geom"].buffer(0.0003) for b in g]).buffer(-0.0003).simplify(0.002, preserve_topology=True)
            feats.append({"type": "Feature", "properties": {"district_id": ids, "parent": d, "cbsa": dd["cbsa"], "name": nm, "pop2025": round(gp), "split": len(parts) > 1},
                          "geometry": json.loads(json.dumps(mapping(geom)), parse_float=lambda x: round(float(x), 4))})
    with open(os.path.join(a.out, "districts_pilot.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out_rows[0])); w.writeheader(); w.writerows(out_rows)
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(a.out, "districts_pilot.geojson"), "w"), separators=(",", ":"))
    for c in sorted(keep):
        old = [d for d in D.values() if d["cbsa"] == c]; new = [r for r in out_rows if r["cbsa"] == c]
        print(f"{c}: {len(old)} districts -> {len(new)}; largest {max(r['pop2025'] for r in new) / 1e6:.2f}M, smallest {min(r['pop2025'] for r in new) / 1e6:.2f}M")
        for r in new:
            if r["district_id"] != r["parent_district"] or "kept" in r["note"]:
                print(f"   {r['district_id']:12} {r['pop2025'] / 1e6:.2f}M {r['blocks']:2} blocks {r['units']} units  {r['name'][:50]:50} {r['note']}")


def adjacency(bs, blk):
    G = {b: {} for b in bs}
    for x, y in itertools.combinations(bs, 2):
        gx, gy = blk[x]["geom"], blk[y]["geom"]
        if gx.buffer(0.002).intersects(gy):
            L = gx.boundary.buffer(0.002).intersection(gy.boundary).length
            if L > 0.0005 or gx.distance(gy) < 0.0005:
                G[x][y] = G[y][x] = max(L, 0.0005)
    return G


def connected(g, A):
    g = set(g); s = next(iter(g)); seen = {s}; st = [s]
    while st:
        x = st.pop()
        for y in A[x]:
            if y in g and y not in seen:
                seen.add(y); st.append(y)
    return len(seen) == len(g)


def split(bs, k, blk, F, A=None):
    """the best contiguous split of blocks into k parts (two at a time), or None"""
    A = A or adjacency(bs, blk)
    if k == 1:
        return [bs]
    P = sum(blk[b]["pop"] for b in bs)
    fl = {(x, y): v for (x, y), v in F.items() if x in A and y in A}
    ftot = sum(fl.values()) or 1; Ltot = sum(w for x in A for w in A[x].values()) / 2 or 1
    k1 = k // 2; aim = P * k1 / k
    best = None
    first, rest = bs[0], bs[1:]
    for lab in itertools.product((0, 1), repeat=len(rest)):
        g1 = [first] + [b for b, l in zip(rest, lab) if l == 0]; g2 = [b for b, l in zip(rest, lab) if l == 1]
        if not g2:
            continue
        p1 = sum(blk[b]["pop"] for b in g1); p2 = P - p1
        for ga, gb, pa, pb in ((g1, g2, p1, p2), (g2, g1, p2, p1)):   # ga gets k1 parts
            if pa < PART_MIN * k1 or pb < PART_MIN * (k - k1):
                continue
            if not connected(ga, A) or not connected(gb, A):
                continue
            sa = set(ga)
            fin = sum(v for (x, y), v in fl.items() if (x in sa) == (y in sa)) / ftot
            bal = abs(pa - aim) / P * 2
            ucut = len({blk[b]["unit"] for b in ga} & {blk[b]["unit"] for b in gb})
            bnd = sum(w for x in ga for y, w in A[x].items() if y not in sa) / Ltot
            sc = fin - W_BAL * bal - W_UNIT * ucut - W_BND * bnd
            if best is None or sc > best[0]:
                best = (sc, ga, gb)
            if k1 * 2 == k:
                break   # an even split: the two labellings are the same
    if best is None:
        return None
    _, ga, gb = best
    ra = split(sorted(ga), k1, blk, F, {x: {y: w for y, w in A[x].items() if y in ga} for x in ga})
    rb = split(sorted(gb), k - k1, blk, F, {x: {y: w for y, w in A[x].items() if y in gb} for x in gb})
    return None if ra is None or rb is None else ra + rb


def name_of(g, blk):
    nm = [blk[b]["name"] for b in sorted(g, key=lambda b: -blk[b]["pop"])]
    return nm[0] if len(nm) == 1 else f"{nm[0]} & {nm[1]}" + (" +%d" % (len(nm) - 2) if len(nm) > 2 else "")


if __name__ == "__main__":
    main()
