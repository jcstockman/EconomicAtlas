"""Inputs of Outcomes & Opportunity's cross-pillar indices, in one small file (docs/specs/layers.md, Pillar review: app, 2026-12-01).

The indices read three things from other files: the Corporate Power ledger's concentration figures for CBSAs, metropolitan
divisions and CSAs (largest company share lcs, its name lc, the biggest sector's share bs, command points cp; from
data/pillars/cpi/core.json, 2.3 MB) and the IRS county-to-county migration totals per area (in, out, local; from
data/pillars/housing/flows.json, 2.3 MB). The viewer waited for both files before drawing Outcomes; this file holds only
those fields.
Writes index_inputs.json next to this script (published as data/pillars/indices/inputs.json).
usage: python3 build_index_inputs.py --pillars DIR   (the atlas's data/pillars)
"""
import argparse, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = ("c", "cp", "lcs", "bs", "lc")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); a = ap.parse_args()
    core = json.load(open(os.path.join(a.pillars, "cpi", "core.json")))
    fl = json.load(open(os.path.join(a.pillars, "housing", "flows.json")))
    out = {"source": "data/pillars/cpi/core.json (" + str(core.get("version", "")) + ") and data/pillars/housing/flows.json (" + str(fl.get("years", "")) + ")",
           "core": {k: [{f: r.get(f) for f in KEEP} for r in core[k]] for k in ("metros", "divs", "csas")},
           "mstats": {lv: d["stats"] for lv, d in fl["levels"].items()}, "mfields": fl.get("fields")}
    p = os.path.join(HERE, "index_inputs.json")
    json.dump(out, open(p, "w"), separators=(",", ":"))
    print(f"index_inputs.json: {os.path.getsize(p) / 1e3:.0f} KB; ledger areas {sum(len(v) for v in out['core'].values())}, "
          f"migration areas {sum(len(v) for v in out['mstats'].values())}")


if __name__ == "__main__":
    main()
