"""Dissolve Innovation & Venture into other pillars (docs/specs/pillar-expansion.md, stage 3; 2026-12-05).

Innovation & Venture (regroup v3.1: invention 45, formation 27.5, risk capital 27.5) leaves the atlas. Its parts move:
  invention     each county's patents (fractional by inventor) split by primary CPC class (cpc_pillars.py): computing,
                communication and electronics to Technology & Information (build_tech.py), and here
                  Health Care          drugs, biotechnology and medical devices        new component p_inv, 10%
                  Manufacturing        machinery, materials and other manufactured goods  p_inv, 15%
                  Energy & Resources   energy technologies and agriculture              p_inv, 10%
  formation     high-propensity business applications to Talent, beside its dynamism: p_form, 20%
  risk capital  Form D (operating companies, sqrt per issuer) and SBIR/STTR, half each, to Finance & Capital: p_cap, 15%
The other components keep their points times their new weight / old weight:
  Health Care    regional jobs 27, non-resident stays 27, physicians 13.5, life sciences 22.5 (each x 0.9)
  Manufacturing  jobs 42.5, output 42.5 (x 0.85)
  Energy & Res.  agriculture, extraction, generation 20.45 each, refining 12.27, build-out 16.36 (x 0.9)
  Talent         bachelor's+ adults 30, skilled occupations 30 (x 0.9), dynamism 20 (x 0.6)
  Finance        jobs 25.5, deposits 21.25, investment advisers 21.25, bank headquarters 17 (x 0.85)
New points: 1,000 x weight x the area's share of the national total (patents in the pillar's classes, high-propensity
applications) or, for risk capital, Innovation & Venture's points x 15 / 27.5. Atlas units take Innovation & Venture's
unit values (patents as placed times the county's class shares; applications and Form D keyed; SBIR by ZIP), so pieces
still add up to their counties. "alloc" and "fill" follow the component they belong to (Talent: skilled occupations and
dynamism), else the average factor.
Converts in place: regroup/{health,industrial,energy,labor}_{counties,units}.json and finance_{counties,units}.json; it
leaves files that already have the new component as they are. Run after build_regroup.py and the Finance build.
usage: python3 dissolve_innovation.py --pillars DIR [--backup DIR]   (pillars: the published data/pillars, for
       Innovation & Venture's detail file with each county's patents by CPC class)
"""
import argparse, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cpc_pillars as cp  # noqa: E402

PLAN = {   # pillar: (files, new component, its weight, factor per old component (None = all alike), version)
    "health": ("regroup", "inv", 0.10, None, "3.2"),
    "industrial": ("regroup", "inv", 0.15, None, "4.1"),
    "energy": ("regroup", "inv", 0.10, None, "4.1"),
    "labor": ("regroup", "form", 0.20, {"ba25": 0.9, "skilled": 0.9, "dyn": 0.6}, "3.1"),
    "finance": ("root", "cap", 0.15, None, "1.1"),
}
FILLC = {"labor": {"alloc": "skilled", "fill": "dyn"}}
NAME = {"health": "Health Care", "industrial": "Manufacturing", "energy": "Energy & Resources", "labor": "Talent", "finance": "Finance & Capital"}
INV_LAB = {"health": "drugs, biotechnology and medical devices", "industrial": "machinery, materials and other manufactured goods",
           "energy": "energy technologies and agriculture"}


def rnd(x):
    return round(x, 6 if abs(x) >= 1 else 10)


def path(pid, nm):
    loc = PLAN[pid][0]
    return os.path.join(HERE, "regroup", f"{pid}_{nm}.json") if loc == "regroup" else os.path.join(HERE, f"{pid}_{nm}.json")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); ap.add_argument("--backup")
    a = ap.parse_args()
    ic = json.load(open(os.path.join(HERE, "regroup", "innovation_counties.json"))); IF = {f: i for i, f in enumerate(ic["fields"])}
    iu = json.load(open(os.path.join(HERE, "regroup", "innovation_units.json")))
    idet = json.load(open(os.path.join(a.pillars, "innovation", "detail.json")))
    share = {}   # county -> {pillar: share of its patents}
    for c, cl in idet["classes"].items():
        s = cp.split(cl); t = sum(s.values())
        share[c] = {k: v / t for k, v in s.items()} if t > 0 else {}
    for pid, (_, comp, w, fac, ver) in PLAN.items():
        cf, uf = json.load(open(path(pid, "counties"))), json.load(open(path(pid, "units")))
        if f"p_{comp}" in cf["fields"]:
            print(f"{NAME[pid]:20} already has p_{comp}: left as it is"); continue
        if a.backup:
            os.makedirs(a.backup, exist_ok=True)
            for nm in ("counties", "units"):
                shutil.copy(path(pid, nm), os.path.join(a.backup, f"{pid}_{nm}.json"))
        ow = cf["weights"]; f_all = 1 - w
        fac = fac or {k: f_all for k in ow}
        newW = {k: ow[k] * fac[k] for k in ow} | {comp: w}
        assert abs(sum(newW.values()) - 1) < 1e-9, (pid, newW)
        if comp == "inv":
            extra = [f"patents"]; lab = {"p_inv": f"Invention points ({INV_LAB[pid]})",
                                          "patents": f"Utility patents granted 2021-2025 in {INV_LAB[pid]} (CPC classes; fractional by inventor county)"}
        elif comp == "form":
            extra = ["apps", "apps_hp"]; lab = {"p_form": "Business formation points (high-propensity applications)",
                                                 "apps": ic["field_labels"]["apps"], "apps_hp": ic["field_labels"]["apps_hp"]}
        else:
            extra = ["formd", "formd_raw", "sbir"]; lab = {"p_cap": "Risk capital points (Form D and SBIR/STTR, half each)"} | {f: ic["field_labels"][f] for f in extra}
        F0 = cf["fields"]; ipts = F0.index("pts")
        # new fields: the component's points after the other p_ fields, the raw fields before pop/jobs/alloc/fill
        pidx = max(i for i, f in enumerate(F0) if f.startswith("p_")) + 1
        tail = next(i for i, f in enumerate(F0) if f in ("pop", "pop1664", "jobs", "alloc", "fill"))
        F = F0[:pidx] + [f"p_{comp}"] + F0[pidx:tail] + extra + F0[tail:]

        def val(key, row_i, cty):
            """raw values of the new component for an area (innovation row, the area's county)"""
            if row_i is None:
                return {f: 0.0 for f in extra}
            if comp == "inv":
                return {"patents": row_i[IF["patents"]] * share.get(cty, {}).get(pid, 0.0)}
            return {f: row_i[IF[f]] for f in extra}
        cvals = {c: val(c, ic["rows"].get(c), c) for c in cf["rows"]}
        tot = sum(v[extra[0] if comp != "cap" else "formd"] for v in cvals.values())

        def convert(row, v, irow):
            d = dict(zip(F0, row)); o = {}
            for f in F0:
                if f.startswith("p_"):
                    o[f] = d[f] * fac[f[2:]]
                elif f in ("alloc", "fill"):
                    k = FILLC.get(pid, {}).get(f)
                    o[f] = d[f] * (fac[k] if k else f_all)
                elif f != "pts":
                    o[f] = d[f]
            o.update(v)
            if comp == "cap":
                o["p_cap"] = (irow[IF["p_cap"]] * w / 0.275) if irow is not None else 0.0
            else:
                o[f"p_{comp}"] = 1000 * w * v[extra[-1] if comp == "form" else "patents"] / tot_main
            o["pts"] = sum(o[f] for f in F if f.startswith("p_"))
            return [rnd(o[f]) for f in F]
        tot_main = sum(v["apps_hp" if comp == "form" else "patents"] for v in cvals.values()) if comp != "cap" else 1.0
        ncf = dict(cf); ncf["fields"] = F; ncf["weights"] = newW; ncf["version"] = ver
        ncf["field_labels"] = dict(cf.get("field_labels", {})) | lab
        ncf["totals"] = dict(cf["totals"]) | {f: sum(v[f] for v in cvals.values()) for f in extra}
        ncf["rows"] = {c: convert(r, cvals[c], ic["rows"].get(c)) for c, r in cf["rows"].items()}
        cty_of = {}
        for k in list(uf["rows"]) + list(uf.get("subareas", {})):
            cty_of[k] = k[:5]
        nuf = dict(uf); nuf["fields"] = F; nuf["weights"] = newW; nuf["field_labels"] = ncf["field_labels"]; nuf["totals"] = ncf["totals"]
        nuf["version"] = ver + " (atlas units)"
        ir = lambda k: iu["rows"].get(k) if k in iu["rows"] else iu["subareas"].get(k)
        nuf["rows"] = {k: convert(r, val(k, ir(k), cty_of[k]), ir(k)) for k, r in uf["rows"].items()}
        nuf["subareas"] = {k: convert(r, val(k, ir(k), cty_of[k]), ir(k)) for k, r in uf.get("subareas", {}).items()}
        note = f"Stage 3 (2026-12-05): {comp} from Innovation & Venture at {round(100 * w)}%."
        nuf["notes"] = uf["notes"] + [note] if isinstance(uf.get("notes"), list) else (str(uf.get("notes") or "") + " " + note).strip()
        json.dump(ncf, open(path(pid, "counties"), "w"), separators=(",", ":"))
        json.dump(nuf, open(path(pid, "units"), "w"), separators=(",", ":"))
        cs = sum(r[0] for r in ncf["rows"].values()); us = sum(r[0] for r in nuf["rows"].values())
        ip = F.index(f"p_{comp}")
        print(f"{NAME[pid]:20} v{ver}: p_{comp} {sum(r[ip] for r in ncf['rows'].values()):.2f} pts (weight {w}); counties {cs:.3f}, units {us:.3f}; "
              f"weights {', '.join(f'{k} {v:.4f}' for k, v in newW.items())}")


if __name__ == "__main__":
    main()
