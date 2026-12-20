"""One search index for the Metro Viewer (2026-12-20, task-based review H3): every metro area, sub-metro, district,
atlas unit, sub-district, community area, business centre and employment district, so one box can find any of them.

Writes regions/atlas/search_index.json: {"v": 1, "r": [[name, level, id, cbsa, residents_or_jobs], ...]}.
Levels: m metro, s sub-metro, d district, u atlas unit, b sub-district, c community area, j business centre,
e employment district. The last field is residents (2025) for areas and jobs (LODES 2024) for centres and districts;
the viewer ranks matches by it.

usage: python3 regions/atlas/build_search_index.py
"""
import csv, glob, json, os

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows(p):
    with open(os.path.join(R, p), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def num(x):
    try:
        return round(float(x))
    except (TypeError, ValueError):
        return 0


def main():
    out, metros = [], {}
    for r in rows("metros/districts.csv"):
        metros.setdefault(r["cbsa"], [r["cbsa_title"], 0])[1] += num(r["pop2025"])
        out.append([r["name"], "d", r["district_id"], r["cbsa"], num(r["pop2025"])])
    for c, (t, p) in metros.items():
        out.append([t, "m", c, c, p])
    for r in rows("metros/subregions.csv"):
        out.append([r["name"], "s", r["subregion_id"], r["cbsa"], num(r["pop2025"])])
    names = {r["unit_id"]: r["unit_name"] for r in rows("units/atlas_units.csv")}
    for r in rows("metros/crosswalk_unit_metro.csv"):
        if r["cbsa"] in metros:
            out.append([names.get(r["unit_id"], r["unit_id"]), "u", r["unit_id"], r["cbsa"], num(r["pop2025"])])
    for r in rows("metros/crosswalk_subdistrict_metro.csv"):
        out.append([r["name"], "b", r["subdistrict_id"], r["cbsa"], num(r["pop2025"])])
    cm = {r["community_id"]: r for r in rows("metros/crosswalk_community_metro.csv")}
    for r in rows("pieces/community_areas_summary.csv"):
        c = (cm.get(r["community_id"]) or {}).get("cbsa") or r["metro"]
        if c in metros:
            p = (cm.get(r["community_id"]) or {}).get("pop2025") or r["pop2020"]
            out.append([r["name"], "c", r["community_id"], c, num(p)])
    for p in sorted(glob.glob(os.path.join(R, "atlas", "layers", "*.json"))):
        c = os.path.basename(p)[:-5]
        if not c.isdigit():
            continue
        d = json.load(open(p))
        for k, lv in (("centres", "j"), ("districts", "e")):
            for f in (d.get(k) or {}).get("features", []):
                q = f["properties"]
                out.append([q["n"], lv, q["id"], c, num(q.get("j"))])
    out.sort(key=lambda x: (-x[4], x[0]))
    with open(os.path.join(R, "atlas", "search_index.json"), "w", encoding="utf-8") as fh:
        json.dump({"v": 1, "r": out}, fh, ensure_ascii=False, separators=(",", ":"))
    n = {}
    for x in out:
        n[x[1]] = n.get(x[1], 0) + 1
    print("search index:", len(out), "entries", n, round(os.path.getsize(os.path.join(R, "atlas", "search_index.json")) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
