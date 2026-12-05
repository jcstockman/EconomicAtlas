"""Refresh the registry's Checks for every point pillar from its current county file (docs/specs/layers.md, Pillar review:
text and checks, 2026-12-01).

For each pillar: county points summed to the 2023 CBSAs; Spearman rank correlation with population and with Corporate
Power; R² and elasticity of log points on log population; the top 25; and the sensitivity of the top 25 to moving each
weight by ±50% (the others unchanged, the total rescaled to 1,000), with the changes to the top 10 in words. The numbers
replace the registry's; the prose fields ("gate", "totals") are written by hand and passed in a JSON file.
usage: python3 refresh_checks.py --pillars DIR --registry FILE [--prose FILE]
       DIR: the atlas's data/pillars (county files and ../geo); FILE: atlas_app/data/registry.json (rewritten in place)
"""
import argparse, collections, json, math, os

from validate_pillar import corr, ranks

HERE = os.path.dirname(os.path.abspath(__file__))
PILLARS = ["labor", "research", "innovation", "infrastructure", "tourism", "industrial", "energy", "professional", "public", "finance", "health"]
LABEL = {"jobs": "jobs", "dep": "deposits", "aum": "adviser assets", "hq": "bank headquarters", "rd": "university R&D",
         "np": "nonprofit research", "hied": "college jobs", "he": "college jobs", "ba25": "degree holders", "skilled": "skilled occupations",
         "dyn": "dynamism", "inv": "inventors", "form": "business formation", "cap": "capital", "air": "air",
         "port": "ports", "frt": "freight", "log": "logistics", "transit": "transit", "bb": "broadband", "lodge": "lodging",
         "exc": "visitor-serving excess", "home": "second homes", "dest": "destinations", "out": "outdoor economy",
         "cult": "culture and sports", "crea": "creative industries", "mjobs": "manufacturing jobs", "mgdp": "manufacturing GDP",
         "ag": "agriculture", "ext": "extraction", "gen": "generation", "ref": "refining", "clean": "clean-energy build-out",
         "fed": "federal jobs", "mil": "military", "state": "state government", "con": "contracts", "lab": "lab R&D",
         "reg": "regional health jobs", "stay": "non-resident stays", "phys": "physicians", "ls": "life sciences"}


def checks(pf, cpi, cb, pop_of, short):
    F = {f: i for i, f in enumerate(pf["fields"])}; W = pf["weights"]
    comp = ["p_" + k for k in W if "p_" + k in F]
    agg = collections.defaultdict(collections.Counter)
    for c, v in pf["rows"].items():
        k = cb.get(c)
        if not k:
            continue
        for f in comp:
            agg[k][f] += v[F[f]]
        agg[k]["pop"] += pop_of.get(c, 0.0)
    for c, v in cpi["rows"].items():
        if cb.get(c) in agg:
            agg[cb[c]]["cp"] += v[0]
    ks = sorted(k for k in agg if agg[k]["pop"] > 0); pts = [sum(agg[k][f] for f in comp) for k in ks]
    pop = [agg[k]["pop"] for k in ks]; cp = [agg[k]["cp"] for k in ks]
    lx = [math.log(p) for p in pop]; ly = [math.log1p(p) for p in pts]
    pos = [(math.log(q), math.log(p)) for p, q in zip(pts, pop) if p > 0]
    mx, my = sum(x for x, _ in pos) / len(pos), sum(y for _, y in pos) / len(pos)
    el = sum((x - mx) * (y - my) for x, y in pos) / sum((x - mx) ** 2 for x, _ in pos)
    order0 = sorted(range(len(ks)), key=lambda i: -pts[i]); top = order0[:25]; rank0 = {i: r for r, i in enumerate(order0)}
    shifts, notes = [], []
    for f in comp:
        for m in (0.5, 1.5):
            w = {g: (m if g == f else 1.0) for g in comp}
            tw = sum(W[g[2:]] * w[g] for g in comp)
            sc = [sum(agg[k][g] * w[g] for g in comp) / tw for k in ks]
            order = sorted(range(len(ks)), key=lambda i: -sc[i]); rk = {i: r for r, i in enumerate(order)}
            shifts += [abs(rk[i] - rank0[i]) for i in top]
            new = [ks[i] for i in order[:10] if i not in set(order0[:10])]
            if new:
                notes.append(f"{'raising' if m > 1 else 'halving'} {LABEL.get(f[2:], f[2:])} brings {' and '.join(short(k) for k in new)} into the top 10")
    shifts.sort()
    note = ("; ".join(notes[:4]) + ("; " + str(len(notes) - 4) + " other single changes also alter it" if len(notes) > 4 else "")) if notes else ""
    note = (note[0].upper() + note[1:] + ".") if note else "No single weight change of ±50% changes the top 10."
    return {"level": "CBSA", "n_cbsa": len(ks), "spearman_pop": round(corr(ranks(pts), ranks(pop)), 3), "spearman_cpi": round(corr(ranks(pts), ranks(cp)), 3),
            "r2_logpop": round(corr(lx, ly) ** 2, 3), "elasticity_pop": round(el, 3), "sens_max_shift": max(shifts),
            "sens_median_shift": shifts[len(shifts) // 2], "sens_top10_note": note,
            "top25": [[short(ks[i]), round(pts[i], 2)] for i in top]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); ap.add_argument("--registry", required=True); ap.add_argument("--prose")
    a = ap.parse_args()
    xw = json.load(open(os.path.join(a.pillars, "..", "geo", "crosswalk.json"))); XF = xw["fields"].index("cbsa")
    cb = {c: v[XF] for c, v in xw["counties"].items() if v[XF]}
    nm = json.load(open(os.path.join(a.pillars, "..", "geo", "names.json")))["cbsa"]; short = lambda k: nm.get(k, [k, k])[1]
    b = json.load(open(os.path.join(a.pillars, "base", "counties.json"))); pop_of = {c: v[b["fields"].index("pop")] for c, v in b["rows"].items()}
    cpi = json.load(open(os.path.join(a.pillars, "cpi", "counties.json")))
    reg = json.load(open(a.registry)); P = {p["id"]: p for p in reg["pillars"]}
    prose = json.load(open(a.prose)) if a.prose else {}
    for pid in PILLARS:
        pf = json.load(open(os.path.join(a.pillars, pid, "counties.json")))
        v = checks(pf, cpi, cb, pop_of, short)
        old = P[pid].get("validation") or {}
        new = {**{k: x for k, x in old.items() if k not in v and k not in ("spearman_jobs", "spearman_labor", "spearman_innovation", "intensity_spearman_pop", "intensity_median", "intensity_high", "intensity_low")}, **v}
        new.update(prose.get(pid, {})); new["checked"] = "2026-12-01 (after review steps 1-6)"
        P[pid]["validation"] = new
        print(f"{pid:15} pop {v['spearman_pop']:.3f} cpi {v['spearman_cpi']:.3f} R2 {v['r2_logpop']:.3f} el {v['elasticity_pop']:.3f} shift max {v['sens_max_shift']} "
              f"med {v['sens_median_shift']}; top5 {v['top25'][:5]}\n   {v['sens_top10_note']}")
    json.dump(reg, open(a.registry, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
