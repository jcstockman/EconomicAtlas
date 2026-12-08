"""Tract adjacency on land and across water for the covered metros (2026-12-07, district review).

Two census tracts that share a boundary are adjacent on land when the shared line, less the water bodies of their
counties (TIGER/Line 2020 AREAWATER, as regions/pieces/build_community_areas.land_adjacency), runs LAND_MIN_KM or more;
pairs that touch only across water (a river, bay or harbour between them) are kept apart as water pairs. Unlike the
community build, pairs in different parents (counties, pieces, subareas) and states are included, so districts and
sub-metros can be judged by whether they hold together on land.

pairs() -> {(tract, tract): (km on land, km in all)} for every touching pair (tract ids sorted in the key), cached in the
cache directory (tract_land_v2.pkl).
gaps() -> {(tract, tract): km} for the water pairs: the width of the water between them (tract_gap_v1.pkl).
"""
import math, os, pickle, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pieces"))
import build_crosswalk as bx  # noqa: E402


def pairs():
    p = os.path.join(bx.CACHE, "tract_land_v2.pkl")
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    import build_community_areas as bca
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    d = pickle.load(open(os.path.join(bx.CACHE, "community_inputs.pkl"), "rb"))
    geo = d[5]
    c20 = sorted({t[:5] for t in geo})
    water, n = [], 0
    for c in c20:
        try:
            water += bca.areawater(c)
        except Exception:
            n += 1
    wtree = STRtree(water)
    out = {}
    ids = sorted(geo); G = [geo[t] for t in ids]; tree = STRtree(G)
    for i, t in enumerate(ids):
        for j in tree.query(G[i]):
            u = ids[j]
            if u <= t:
                continue
            line = G[i].boundary.intersection(G[j].boundary)
            if line.length <= 1e-7:
                continue
            k = 111.0 * math.cos(math.radians(G[i].centroid.y))
            hits = wtree.query(line)
            land = line.difference(unary_union([water[i] for i in hits])) if len(hits) else line
            out[(t, u)] = (land.length * k if land.length else 0.0, line.length * k)
    pickle.dump(out, open(p, "wb"))
    print(f"tract pairs {len(out):,}; on land {sum(1 for v in out.values() if v[0] >= bca.LAND_MIN_KM):,}; water bodies {len(water):,} "
          f"({n} counties unreadable)", flush=True)
    return out


def special(t):
    """a special land-use or water tract (tract codes 9800-9999: parks, airports, islands, water), which does not join
    the land around it"""
    return int(t[5:9]) >= 9800


def gaps():
    """{(tract, tract): km} for the pairs that touch only across water: the distance between the two tracts' land (the tract
    less its water bodies), i.e. the width of the river, harbour or bay between them; cached (tract_gap_v1.pkl)."""
    p = os.path.join(bx.CACHE, "tract_gap_v1.pkl")
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    import build_community_areas as bca
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    P = pairs()
    wp = [k for k, v in P.items() if v[0] < bca.LAND_MIN_KM]
    geo = pickle.load(open(os.path.join(bx.CACHE, "community_inputs.pkl"), "rb"))[5]
    need = {t for k in wp for t in k}
    water = []
    for c in sorted({t[:5] for t in need}):
        try:
            water += bca.areawater(c)
        except Exception:
            pass
    wtree = STRtree(water); landg = {}
    for t in need:
        hits = wtree.query(geo[t])
        g = geo[t].difference(unary_union([water[i] for i in hits])) if len(hits) else geo[t]
        landg[t] = g if not g.is_empty else geo[t]
    out = {}
    for t, u in wp:
        k = 111.0 * math.cos(math.radians(geo[t].centroid.y))
        out[(t, u)] = landg[t].distance(landg[u]) * k
    pickle.dump(out, open(p, "wb"))
    print(f"water pairs {len(out):,}; gap over 0.5 km {sum(1 for v in out.values() if v > 0.5):,}, over 1 km {sum(1 for v in out.values() if v > 1):,}", flush=True)
    return out


if __name__ == "__main__":
    bx.CACHE = sys.argv[1]
    pairs(); gaps()
