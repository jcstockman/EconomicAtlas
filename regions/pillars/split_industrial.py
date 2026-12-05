"""Split Industrial & Energy into Manufacturing and Energy & Resources (docs/specs/pillar-expansion.md, stage 1; 2026-12-05).

Industrial & Energy (regroup v3.1) shared 1,000 points among seven components: manufacturing jobs 22.5, manufacturing
output 22.5, agriculture 12.5, extraction 12.5, net generation 12.5, refining 7.5, clean-energy build-out 10. Each
component's points are its share of the national total times 1,000 times its weight, so a component's points in a new
pillar are its old points times new weight / old weight, and every area keeps its shares:
  Manufacturing (ID industrial)   manufacturing jobs 50, manufacturing output 50
  Energy & Resources (ID energy)  agriculture, extraction, net generation, refining and clean-energy build-out in their
                                  old proportions (12.5 : 12.5 : 12.5 : 7.5 : 10, rescaled to 100)
The raw fields go with their components; population and covered jobs (the denominators) go to both. "fill" (points
from cells filled for suppression) was carried with the manufacturing jobs component in the combined file, so it goes
to Manufacturing, rescaled with it; Energy & Resources' extraction GDP and farm receipts are filled too, but the
combined file did not record those points, so its "fill" is 0 (stated in its field label). "alloc" is 0 in both.

The manufacturing industries (detail "classes") go to Manufacturing; power plants, clean-energy plants and refineries,
and the power plant control flows (EIA-860 operators), go to Energy & Resources.

build_regroup.py calls split() before writing, so a full regroup run writes the two pillars. Run alone, this converts
the combined regroup files in place (it refuses files that are already split):
usage: python3 split_industrial.py [--detail FILE --flows FILE --out-pub DIR]
       --detail/--flows: the published Industrial & Energy detail and flows files; written split to
       DIR/industrial/detail.json, DIR/energy/detail.json and DIR/energy/flows.json
"""
import argparse, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OLD_W = {"mjobs": 0.225, "mgdp": 0.225, "ag": 0.125, "ext": 0.125, "gen": 0.125, "ref": 0.075, "clean": 0.10}
MFG_W = {"mjobs": 0.5, "mgdp": 0.5}
_ES = sum(OLD_W[k] for k in ("ag", "ext", "gen", "ref", "clean"))
EN_W = {k: OLD_W[k] / _ES for k in ("ag", "ext", "gen", "ref", "clean")}
MFG_F = ["pts", "p_mjobs", "p_mgdp", "mjobs", "mgdp", "pop", "jobs", "alloc", "fill"]
EN_F = ["pts", "p_ag", "p_ext", "p_gen", "p_ref", "p_clean", "ag_rec", "minjobs", "xgdp", "gen_mwh", "ref_bcd", "bo_mw", "clean_mw",
        "wind_mw", "solar_mw", "batt_mw", "build_mw", "pop", "jobs", "alloc", "fill"]
VERSION = "4.0"


def rnd(x):
    return round(x, 6 if abs(x) >= 1 else 10)


def _row(F, v, fields, W):
    d = dict(zip(F, v)); o = {}
    for f in fields:
        if f.startswith("p_"):
            o[f] = d[f] * W[f[2:]] / OLD_W[f[2:]]
        elif f in ("pts",):
            continue
        elif f == "fill":
            o[f] = d["fill"] * MFG_W["mjobs"] / OLD_W["mjobs"] if W is MFG_W else 0.0
        elif f == "alloc":
            o[f] = 0.0
        else:
            o[f] = d[f]
    o["pts"] = sum(o[f] for f in fields if f.startswith("p_"))
    return [rnd(o[f]) for f in fields]


def split(cf, uf=None):
    """(combined county file, combined units file or None) -> {"industrial": (counties, units), "energy": (counties, units)}."""
    F = cf["fields"]
    assert "p_ag" in F and "p_mjobs" in F, "not a combined Industrial & Energy file"
    out = {}
    for pid, fields, W, name, note in (
            ("industrial", MFG_F, MFG_W, "Manufacturing", "Manufacturing: jobs and output, half each (split from Industrial & Energy, 2026-12-05)"),
            ("energy", EN_F, EN_W, "Energy & Resources", "Energy & Resources: agriculture, extraction, net generation, refining and clean-energy build-out, in Industrial & Energy's proportions (split 2026-12-05)")):
        lab = {f: cf.get("field_labels", {}).get(f, f) for f in fields}
        lab["pts"] = f"{name} points"
        lab["fill"] = ("Points from filled values (suppressed QCEW manufacturing cells)" if pid == "industrial" else
                       "Points from filled values: not recorded for Energy & Resources (its extraction GDP and farm receipts are filled for suppressed cells; see the components)")
        tot = {k: v for k, v in cf["totals"].items() if k in fields or k in ("pop", "jobs")}
        c = {"pillar": pid, "version": VERSION, "unit": cf["unit"], "fields": fields, "weights": dict(W), "totals": tot, "field_labels": lab,
             "rows": {k: _row(F, v, fields, W) for k, v in cf["rows"].items()}}
        u = None
        if uf is not None:
            UF = uf["fields"]
            u = {"pillar": pid, "version": VERSION + " (atlas units)", "unit": uf["unit"], "fields": fields, "field_labels": lab,
                 "weights": dict(W), "totals": tot, "notes": note,
                 "rows": {k: _row(UF, v, fields, W) for k, v in uf["rows"].items()},
                 "subareas": {k: _row(UF, v, fields, W) for k, v in uf["subareas"].items()}}
        out[pid] = (c, u)
    return out


def split_detail(det):
    m = {k: det[k] for k in ("classes", "class_labels") if k in det}
    e = {k: det[k] for k in ("plants", "clean_plants", "refineries") if k in det}
    return m, e


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--detail"); ap.add_argument("--flows"); ap.add_argument("--out-pub")
    a = ap.parse_args()
    R = os.path.join(HERE, "regroup")
    cf = json.load(open(os.path.join(R, "industrial_counties.json"))); uf = json.load(open(os.path.join(R, "industrial_units.json")))
    if "p_ag" not in cf["fields"]:
        raise SystemExit("regroup/industrial_counties.json is already split (no agriculture component)")
    res = split(cf, uf)
    for pid, (c, u) in res.items():
        json.dump(c, open(os.path.join(R, f"{pid}_counties.json"), "w"), separators=(",", ":"))
        json.dump(u, open(os.path.join(R, f"{pid}_units.json"), "w"), separators=(",", ":"))
        for nm, d in (("counties", c), ("units", u)):
            s = sum(v[0] for v in d["rows"].values())
            print(f"{pid} {nm}: {len(d['rows']):,} rows, points {s:.3f}" + (f", subareas {len(d['subareas']):,}" if nm == "units" else ""))
    if a.detail and a.out_pub:
        m, e = split_detail(json.load(open(a.detail)))
        for pid, d in (("industrial", m), ("energy", e)):
            os.makedirs(os.path.join(a.out_pub, pid), exist_ok=True)
            json.dump(d, open(os.path.join(a.out_pub, pid, "detail.json"), "w"), separators=(",", ":"))
    if a.flows and a.out_pub:
        os.makedirs(os.path.join(a.out_pub, "energy"), exist_ok=True)
        json.dump(json.load(open(a.flows)), open(os.path.join(a.out_pub, "energy", "flows.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
