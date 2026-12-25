"""Geography release 3.20 (Minneapolis-St. Paul review of 2026-12-25, fix51.py): the installer's inputs (copy of prep50.py on
the 3.19 base).

Reads out51/final/tracts320.csv and names320.csv (fix51.py apply) and writes them in the candidate format prep31.py reads
(out51/final/tracts31.csv, names31.csv, submetro_names.csv): new areas NEWSDk / NEWDk become <cbsa>-SDMk / <cbsa>-DMk (prep31 gives them
the next unused release numbers) and a new community area NEWCk becomes <its sub-district>-<nn> (next unused nn);
names keep source "3.19" when unchanged, else "3.20 geography review". Then runs prep31.py with IN_DIR=out51/final
OUT_DIR=out51r BASE_GEO=out50r/geo30_tracts.csv (the installed 3.19 geography), which numbers the new IDs, repairs
empty slivers, frames and cut-off fragments, and writes out51r/ for release30.py (GEO_VERSION=3.20 PILOT_OUT=out51r).
usage: CACHE=<cache> python3 prep51.py
"""
import collections, csv, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, "out51", "final")


def rd(p):
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    rows = rd(os.path.join(F, "tracts320.csv")); names = rd(os.path.join(F, "names320.csv"))
    old = {(r["level"], r["id"]): r["name"] for r in rd(os.path.join(HERE, "out50r", "names30.csv"))}
    cmap = {}; used = collections.defaultdict(set)
    for r in rows:
        m = re.match(r"(.+)-(\d+)$", r["community_id"])
        if m and "-SD" in m.group(1):
            used[m.group(1)].add(int(m.group(2)))
    def mof(r):
        return r["cbsa"]
    for r in rows:
        c = r["community_id"]
        if c.startswith("NEWC") and c not in cmap:
            sd = r["subdistrict_id"]
            base = sd if not sd.startswith("NEWSD") else None
            if base is None:   # numbered after its sub-district gets an ID; use the metro's placeholder prefix
                base = f"{mof(r)}-SDM{sd[5:]}"
            n = max(used[base] | {0}) + 1; used[base].add(n); cmap[c] = f"{base}-{n:02d}"
    sdm = lambda s, m: f"{m}-SDM{s[5:]}" if s.startswith("NEWSD") else s
    dm = lambda d, m: f"{m}-DM{d[4:]}" if d.startswith("NEWD") else d
    with open(os.path.join(F, "tracts31.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["tract_geoid", "cbsa", "community_id", "subdistrict_id", "district_id", "subregion_id"])
        for r in rows:
            m = r["cbsa"]
            w.writerow([r["tract_geoid"], m, cmap.get(r["community_id"], r["community_id"]), sdm(r["subdistrict_id"], m), dm(r["district_id"], m), r["subregion_id"]])
    metro = {}
    for r in rows:
        metro[("community", r["community_id"])] = r["cbsa"]; metro[("subdistrict", r["subdistrict_id"])] = r["cbsa"]; metro[("district", r["district_id"])] = r["cbsa"]
    out = []; sm_out = []
    for r in names:
        lv, i, nm = r["level"], r["id"], r["name"]
        if lv == "submetro":
            sm_out.append({"id": i, "name": nm}); continue
        if (lv, i) not in metro:
            continue
        m = metro[(lv, i)]
        src = "3.19" if old.get((lv, i)) == nm else "3.20 geography review"
        if lv == "community":
            out.append(dict(level="community", id=cmap.get(i, i), name=nm, source=src))
        elif lv == "subdistrict":
            out.append(dict(level="sd", id=sdm(i, m), name=nm, source=src))
        else:
            out.append(dict(level="district", id=dm(i, m), name=nm, source=src))
    with open(os.path.join(F, "names31.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["level", "id", "name", "source"], lineterminator="\n"); w.writeheader(); w.writerows(out)
    with open(os.path.join(F, "submetro_names.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["id", "name"], lineterminator="\n"); w.writeheader(); w.writerows(sm_out)
    print(f"new community areas {len(cmap)}; names {len(out)} ({sum(1 for o in out if o['source'] != '3.2')} new or changed)")
    env = dict(os.environ, IN_DIR="out51/final", OUT_DIR="out51r", BASE_GEO="out50r/geo30_tracts.csv", KEEP_SRC="3.19", NEW_LABEL="3.20 geography review")
    subprocess.run([sys.executable, os.path.join(HERE, "prep31.py")], check=True, env=env)


if __name__ == "__main__":
    main()
