"""Coherence run (coherence31.py): provisional IDs and the briefs for the local coherence and naming review.
IDs: a 3.1 sub-district or district that holds 90% of a 3.0 area's activity and 90% of its own in it (two-way) keeps the
3.0 ID and name; every other area gets <cbsa>-SDN<nn> / <cbsa>-DN<nn> (provisional, numbered west to east).
Writes out31/tracts31.csv (tract -> community, sub-district, district, sub-metro), out31/areas31.csv (every 3.1
sub-district and district: id, kept or new, members, activity, 3.0 areas it draws on) and out31/briefs/<group>.txt.
usage: python3 brief31.py --groups 6
"""
import argparse, collections, csv, os, pickle

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
O = os.path.join(HERE, os.environ.get("OUT31", "out31"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--groups", type=int, default=6); a = ap.parse_args()
    raw = pickle.load(open(os.path.join(O, "raw31.pkl"), "rb"))
    cn = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv")))}
    sdn = {r["subarea_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "pieces", "subareas_summary.csv")))}
    dn = {r["district_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "metros", "districts.csv")))}
    smn = {r["subregion_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "metros", "subregions.csv")))}
    title = {r["cbsa"]: r["cbsa_title"] for r in csv.DictReader(open(os.path.join(R, "metros", "districts.csv")))}
    jn = {}
    for r in csv.DictReader(open(os.path.join(os.environ.get("CACHE", ""), "pilot_tracts.csv"))) if os.environ.get("CACHE") else []:
        jn[r["t"]] = r["jname"]
    bym = collections.defaultdict(list)
    for r in raw:
        bym[r["cbsa"]].append(r)
    tw = csv.writer(open(os.path.join(O, "tracts31.csv"), "w"))
    tw.writerow(["tract_geoid", "cbsa", "community_id", "subdistrict_id", "district_id", "subregion_id"])
    areas = []; briefs = {}
    for m, rs in sorted(bym.items()):
        ids = {}
        for lvl, new, old, pre in (("sd", "sd", "sd30", os.environ.get("PRE_SD", "SDN")), ("d", "district", "d30", os.environ.get("PRE_D", "DN"))):
            ax = collections.Counter(); ao = collections.Counter(); ov = collections.Counter(); x = collections.defaultdict(list)
            for r in rs:
                ax[r[new]] += r["act"]; ao[r[old]] += r["act"]; ov[(r[new], r[old])] += r["act"]; x[r[new]].append(r)
            keep = {}
            for (n, o), v in ov.items():
                if v >= 0.9 * ax[n] and v >= 0.9 * ao[o]:
                    keep[n] = o
            west = sorted([n for n in ax if n not in keep], key=lambda n: min(float(cn[r["community_id"]]["lon"] or 0) for r in x[n]))
            for k, n in enumerate(west, 1):
                ids[(lvl, n)] = f"{m}-{pre}{k:02d}"
            for n, o in keep.items():
                ids[(lvl, n)] = o
            for n in ax:
                src = sorted(((o, v / ax[n]) for (n2, o), v in ov.items() if n2 == n), key=lambda z: -z[1])
                areas.append(dict(cbsa=m, level=lvl, id=ids[(lvl, n)], kept=int(n in keep), act=round(ax[n]),
                                  name=(sdn if lvl == "sd" else dn).get(keep.get(n), ""),
                                  from30="; ".join(f"{o} {(sdn if lvl == 'sd' else dn).get(o, '')} {s:.0%}" for o, s in src[:4])))
        for r in rs:
            tw.writerow([r["tract_geoid"], m, r["community_id"], ids[("sd", r["sd"])], ids[("d", r["district"])], r["subregion_id"]])
        # brief: sub-metro > district > sub-district > community areas (name, residents, main places)
        L = [f"### {m} {title[m]}"]
        tree = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float)))
        for r in rs:
            tree[(r["subregion_id"], ids[("d", r["district"])])][ids[("sd", r["sd"])]][r["community_id"]] += r["pop"]
        info = {(x["level"], x["id"]): x for x in areas if x["cbsa"] == m}
        for (sm, d) in sorted(tree):
            di = info[("d", d)]
            L.append(f"D {d} | {'KEPT: ' + di['name'] if di['kept'] else 'NEW (from: ' + di['from30'] + ')'} | {di['act']/1e3:.0f}k"
                     + (f" | sub-metro {sm} {smn.get(sm, '')}" if sm else ""))
            for sd in sorted(tree[(sm, d)]):
                si = info[("sd", sd)]
                L.append(f"  SD {sd} | {'KEPT: ' + si['name'] if si['kept'] else 'NEW (from: ' + si['from30'] + ')'} | {si['act']/1e3:.0f}k")
                for c, p in sorted(tree[(sm, d)][sd].items(), key=lambda z: -z[1]):
                    h = cn.get(c, {})
                    pl = (h.get("places") or "")[:70]
                    L.append(f"    C {c} | {h.get('name', '')} | {p/1e3:.1f}k" + (f" | {pl}" if pl else "") + (f" | land use: {h['land_use']}" if h.get("land_use") else ""))
        briefs[m] = "\n".join(L)
    w = csv.DictWriter(open(os.path.join(O, "areas31.csv"), "w"), fieldnames=list(areas[0])); w.writeheader(); w.writerows(areas)
    # groups of about equal brief length, metros kept whole, by state order
    os.makedirs(os.path.join(O, "briefs"), exist_ok=True)
    tot = sum(len(b) for b in briefs.values()); goal = tot / a.groups; g, acc = 1, 0
    files = collections.defaultdict(list)
    for m in sorted(briefs, key=lambda m: title[m].split(", ")[-1] + title[m]):
        if acc > goal * g and g < a.groups:
            g += 1
        files[g].append(briefs[m]); acc += len(briefs[m])
    for g, bs in files.items():
        open(os.path.join(O, "briefs", f"group{g}.txt"), "w").write("\n\n".join(bs) + "\n")
        print(f"group{g}: {len(bs)} metros, {sum(len(b) for b in bs) / 1e3:.0f} KB")
    print("kept: sub-districts", sum(1 for x in areas if x["level"] == "sd" and x["kept"]), "of", sum(1 for x in areas if x["level"] == "sd"),
          "; districts", sum(1 for x in areas if x["level"] == "d" and x["kept"]), "of", sum(1 for x in areas if x["level"] == "d"))


if __name__ == "__main__":
    main()
