"""Coherence run: apply the local review (out31/review/group*.csv, written by the review agents from out31/briefs).
  move    community area -> touching sub-district: accepted only if the two touch over land (or across water under 2 km),
          stay in one sub-metro, the area's old sub-district and district stay in one piece, and the sizes stay within
          the loosened bands (sub-district at most 1.15 x its ceiling, the old one at least half its floor; district at
          most its ceiling); a move into another district moves the area's district too
  name    a NEW sub-district or district takes the reviewer's name; one left unnamed is flagged (FIXME)
  rename  an existing sub-district, district or community area name is replaced
  flag    kept for the owner's review (out31/final/flags31.csv)
Names must be unique per metro (sub-districts among sub-districts; districts among districts and sub-metros): clashes
are listed in the log.
Writes out31/final/: tracts31.csv, names31.csv (level, id, name, source), flags31.csv, log31.csv.
usage: python3 apply31.py --cache DIR
"""
import argparse, collections, csv, glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import pilot_redraw as pr  # noqa: E402

O = os.path.join(HERE, os.environ.get("OUT31", "out31")); F = os.path.join(O, "final")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args()
    sys.path.insert(0, os.path.join(R, "metros")); sys.path.insert(0, os.path.join(R, "pieces"))
    import build_crosswalk as bx
    bx.CACHE = a.cache
    import tract_land as tl
    adj = collections.defaultdict(set)
    for (x, y), (land, _) in tl.pairs().items():
        if land >= 0.15:
            adj[x].add(y); adj[y].add(x)
    for (x, y), d in tl.gaps().items():
        if d <= 2.0:
            adj[x].add(y); adj[y].add(x)
    T = {r["t"]: r for r in csv.DictReader(open(os.path.join(a.cache, "pilot_tracts.csv")))}
    rows = list(csv.DictReader(open(os.path.join(O, "tracts31.csv"))))
    act = {}
    P = collections.Counter(); J = collections.Counter()
    for r in rows:
        P[r["cbsa"]] += float(T[r["tract_geoid"]]["pop"]); J[r["cbsa"]] += float(T[r["tract_geoid"]]["jobs"])
    for r in rows:
        t = T[r["tract_geoid"]]; m = r["cbsa"]; f = P[m] / (P[m] + J[m] / 3)
        act[r["tract_geoid"]] = (float(t["pop"]) + float(t["jobs"]) / 3) * f
    cts = collections.defaultdict(set); c_sd = {}; sd_d = {}; c_m = {}; sd_fr = {}
    for r in rows:
        cts[r["community_id"]].add(r["tract_geoid"]); c_sd[r["community_id"]] = r["subdistrict_id"]
        sd_d[r["subdistrict_id"]] = r["district_id"]; c_m[r["community_id"]] = r["cbsa"]; sd_fr[r["subdistrict_id"]] = r["subregion_id"]
    cact = {c: sum(act[t] for t in ts) for c, ts in cts.items()}
    def members(sd):
        return {c for c, s in c_sd.items() if s == sd}
    def dmembers(d):
        return {c for c, s in c_sd.items() if sd_d[s] == d}
    def connected(cs):
        ts = set().union(*(cts[c] for c in cs)) if cs else set()
        return len(pr.comps(ts, lambda x: adj[x] & ts)) <= 1
    bands = {}
    for m in P:
        big = P[m] >= 2.5e6; Tg = pr.district_target(P[m])
        bands[m] = ((50e3, 300e3) if big else (35e3, 210e3), (max(120e3, 0.4 * Tg), min(950e3, 1.6 * Tg)))   # floors -20% (2026-12-11)
    rev = []
    for p in sorted(glob.glob(os.path.join(O, "review", "group*.csv"))):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
            r["file"] = os.path.basename(p); rev.append(r)
    log = []; flags = []
    # ---- moves
    for r in [r for r in rev if r.get("action") == "move"]:
        c, to = r.get("id", ""), r.get("move_to", "")
        why = None
        if c not in c_sd:
            why = "unknown community"
        elif to not in sd_d:
            why = "unknown sub-district"
        elif c_sd[c] == to:
            why = "already there"
        elif sd_fr[to] != sd_fr[c_sd[c]]:
            why = "other sub-metro"
        elif not any(adj[t] & set().union(*(cts[x] for x in members(to))) for t in cts[c]):
            why = "does not touch"
        if not why:
            src = c_sd[c]; m = c_m[c]; (slo, shi), (dlo, dhi) = bands[m]
            rest = members(src) - {c}
            if not rest:
                why = "would empty its sub-district"
            elif not connected(rest):
                why = "would cut its sub-district in two"
            elif sum(cact[x] for x in members(to)) + cact[c] > 1.15 * shi:
                why = "target sub-district too big"
            elif sum(cact[x] for x in rest) < 0.5 * slo:
                why = "source sub-district too small"
            elif sd_d[to] != sd_d[src]:
                drest = dmembers(sd_d[src]) - {c}
                if not connected(drest):
                    why = "would cut its district in two"
                elif sum(cact[x] for x in dmembers(sd_d[to])) + cact[c] > dhi:
                    why = "target district too big"
                elif not drest:
                    why = "would empty its district"
        if why:
            log.append(dict(file=r["file"], action="move", id=c, to=to, status="rejected", reason=why))
            flags.append(dict(cbsa=r.get("cbsa", ""), level="community", id=c, note=f"move to {to} not applied ({why}): {r.get('note', '')}"))
        else:
            c_sd[c] = to
            log.append(dict(file=r["file"], action="move", id=c, to=to, status="applied", reason=r.get("note", "")))
    # ---- names
    sdn = {x["subarea_id"]: x["name"] for x in csv.DictReader(open(os.path.join(R, "pieces", "subareas_summary.csv")))}
    dn = {x["district_id"]: x["name"] for x in csv.DictReader(open(os.path.join(R, "metros", "districts.csv")))}
    smn = {x["subregion_id"]: x["name"] for x in csv.DictReader(open(os.path.join(R, "metros", "subregions.csv")))}
    cn = {x["community_id"]: x["name"] for x in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv")))}
    names = {}; src = {}
    for sd in sd_d:
        names[("sd", sd)] = sdn.get(sd, ""); src[("sd", sd)] = "3.0" if sd in sdn else ""
    for d in set(sd_d.values()):
        names[("district", d)] = dn.get(d, ""); src[("district", d)] = "3.0" if d in dn else ""
    for c in c_sd:
        names[("community", c)] = cn.get(c, ""); src[("community", c)] = "3.0"
    for r in rev:
        lv, i, nm = r.get("level", ""), r.get("id", ""), r.get("name", "")
        if r.get("action") not in ("name", "rename"):
            if r.get("action") == "flag":
                flags.append(dict(cbsa=r.get("cbsa", ""), level=lv, id=i, note=r.get("note", "")))
            continue
        k = (lv, i)
        if k not in names or not nm:
            log.append(dict(file=r["file"], action=r["action"], id=i, to="", status="rejected", reason="unknown id or empty name")); continue
        if len(nm) > 44:
            log.append(dict(file=r["file"], action=r["action"], id=i, to=nm, status="note", reason="over 44 characters"))
        if r["action"] == "rename":
            log.append(dict(file=r["file"], action="rename", id=i, to=nm, status="applied", reason=f"was {names[k]}: {r.get('note', '')}"))
        names[k] = nm; src[k] = "review " + r["action"]
    for k, v in names.items():
        if not v:
            names[k] = "FIXME"; src[k] = "missing"
    # uniqueness per metro
    mof = {("sd", s): s.split("-")[0] for s in sd_d}
    mof.update({("district", d): d.split("-")[0] for d in sd_d.values()})
    seen = collections.defaultdict(list)
    used_d = set(sd_d.values())
    for k, v in names.items():
        if k[0] in ("sd", "district") and (k[0] == "sd" or k[1] in used_d):
            seen[(mof[k], "sd" if k[0] == "sd" else "d", v.lower())].append(k[1])
    for sm, v in smn.items():
        seen[(sm.split("-")[0], "d", v.lower())].append(sm)
    for (m, lv, v), ids in seen.items():
        if len(ids) > 1:
            log.append(dict(file="", action="unique", id=" ".join(ids), to=v, status="clash", reason=f"{lv} name used {len(ids)} times in {m}"))
    os.makedirs(F, exist_ok=True)
    w = csv.writer(open(os.path.join(F, "tracts31.csv"), "w"))
    w.writerow(["tract_geoid", "cbsa", "community_id", "subdistrict_id", "district_id", "subregion_id"])
    for r in rows:
        c = r["community_id"]; s = c_sd[c]
        w.writerow([r["tract_geoid"], r["cbsa"], c, s, sd_d[s], r["subregion_id"]])
    live = {("sd", s) for s in c_sd.values()} | {("district", sd_d[s]) for s in c_sd.values()} | {("community", c) for c in c_sd}
    w = csv.writer(open(os.path.join(F, "names31.csv"), "w")); w.writerow(["level", "id", "name", "source"])
    for k in sorted(live):
        w.writerow([k[0], k[1], names[k], src[k]])
    for fn, data, cols in (("flags31.csv", flags, ["cbsa", "level", "id", "note"]), ("log31.csv", log, ["file", "action", "id", "to", "status", "reason"])):
        x = csv.DictWriter(open(os.path.join(F, fn), "w"), fieldnames=cols); x.writeheader(); x.writerows(data)
    cnt = collections.Counter((l["action"], l["status"]) for l in log)
    print("review rows:", collections.Counter(r.get("action") for r in rev))
    print("log:", dict(cnt)); print("flags:", len(flags), "; names missing:", sum(1 for k in live if names[k] == "FIXME"))


if __name__ == "__main__":
    main()
