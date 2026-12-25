"""Geography 3.4: local-geography fixes from the 2026-12-19 review (docs/reviews/2026-12-19/geography.md), checked before applied.
(Copy of fix50.py on the 3.19 base, for geography release 3.20: the Minneapolis-St. Paul review of 2026-12-25. The
"flags" command is 3.2-only.)

Base: the installed 3.19 geography (out50r/geo30_tracts.csv, identical to the release crosswalks) and its names
(out50r/names30.csv). apply writes out51/final/ (tracts320.csv, names320.csv, log320.csv) for prep51.py.
New in 3.5: move_d may name a new sub-metro (b = <cbsa>-S<nn> not yet in use, name = its name), and rename takes the
level "submetro".
Flags: out31d/final/flags31.csv (candidate IDs) translated to 3.1 release IDs -> out32/flags32.csv (F001..F205).

  python3 fix33.py --cache DIR flags              write out32/flags32.csv
  python3 fix33.py --cache DIR show CBSA [...]    a metro's districts, sub-districts and community areas with residents,
                                                  activity, county, centre (lon, lat), places and touching areas
  python3 fix33.py --cache DIR check EDITS.csv    apply the edits to a copy and report every problem (nothing written)
  python3 fix33.py --cache DIR apply EDITS.csv... apply, check, and write out33/final/ (tracts34.csv, names34.csv, log34.csv)

Edits CSV columns: flag, op, a, b, name, note. Ops (applied in file order):
  move_c   a=community   b=sub-district         the community area joins b (and b's district and sub-metro)
  move_sd  a=sub-district b=district            the sub-district joins district b
  new_sd   a=communities (;-separated)  name    they leave their sub-district(s) and form a new one, in the district of
                                                the first; b may name the new sub-district's district
  new_d    a=sub-districts (;-separated) name   they form a new district in their sub-metro
  merge_sd a=sub-district b=sub-district        a's community areas join b; a ends
  merge_d  a=district b=district                a's sub-districts join b; a ends
  move_t   a=tracts (;-separated) b=community   tracts join community area b
  new_c    a=tracts (;-separated) name          tracts form a new community area in the sub-district of the first;
                                                b may name its sub-district
  rename   a=community|subdistrict|district  b=id  name
  move_d   a=district  b=sub-metro (or a district in it)   the district joins that sub-metro
  resolve  (no change; note says why: already fixed, or declined with a reason)
New areas get IDs NEWSD1, NEWD1, NEWC1 ... in file order; later rows may refer to them (with several files they become
NEWSD<file><nn>, e.g. NEWSD101).
Checks: every community area in one county; every community area, sub-district and district in one piece (land, or water gaps under 2 km; island groups
of community areas under 15k each are notes); each sub-district in one district, each district in one sub-metro;
sizes by activity (residents + a third of jobs, scaled to residents): sub-districts 50-300k (metros 2.5M+) or
35-210k, districts max(120k, 0.4 T) to min(950k, 1.6 T); names unique in a metro and at most 44 characters.
A problem already present in 3.19 is reported as "(as in 3.19)".
"""
import argparse, collections, csv, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
O = os.path.join(HERE, "out51")


def rd(p):
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class Geo:
    def __init__(self, cache):
        sys.path.insert(0, os.path.join(R, "metros")); sys.path.insert(0, os.path.join(R, "pieces"))
        import build_crosswalk as bx
        bx.CACHE = cache
        import tract_land as tl
        self.adj = collections.defaultdict(set)
        for (x, y), (land, _) in tl.pairs().items():
            if land >= 0.15:
                self.adj[x].add(y); self.adj[y].add(x)
        for (x, y), d in tl.gaps().items():
            if d <= 2.0:
                self.adj[x].add(y); self.adj[y].add(x)
        self.T = {r["t"]: r for r in rd(os.path.join(cache, "pilot_tracts.csv"))}
        self.rows = rd(os.path.join(HERE, "out50r", "geo30_tracts.csv"))
        P = collections.Counter(); J = collections.Counter()
        for r in self.rows:
            t = self.T[r["tract_geoid"]]; P[r["cbsa"]] += float(t["pop"]); J[r["cbsa"]] += float(t["jobs"])
        self.P = P
        self.act = {}; self.pop = {}
        for r in self.rows:
            t = self.T[r["tract_geoid"]]; m = r["cbsa"]; f = P[m] / (P[m] + J[m] / 3)
            self.act[r["tract_geoid"]] = (float(t["pop"]) + float(t["jobs"]) / 3) * f
            self.pop[r["tract_geoid"]] = float(t["pop"])
        import pilot_redraw as pr
        self.pr = pr
        self.bands = {}
        for m in P:
            Tg = pr.district_target(P[m])
            self.bands[m] = ((50e3, 300e3) if P[m] >= 2.5e6 else (35e3, 210e3), (max(120e3, 0.4 * Tg), min(950e3, 1.6 * Tg)))
        names = {}
        for r in rd(os.path.join(HERE, "out50r", "names30.csv")):
            names[(r["level"], r["id"])] = r["name"]
        self.names = names
        self.county = {r["tract_geoid"]: r["county_fips"] for r in self.rows}   # Connecticut: planning regions
        self.state0 = self.state()

    def state(self):
        t_c = {}; c_sd = {}; sd_d = {}; d_sm = {}; c_m = {}
        for r in self.rows:
            t_c[r["tract_geoid"]] = r["community_id"]; c_sd[r["community_id"]] = r["subdistrict_id"]
            sd_d[r["subdistrict_id"]] = r["district_id"]; d_sm[r["district_id"]] = r["subregion_id"]; c_m[r["community_id"]] = r["cbsa"]
        return dict(t_c=t_c, c_sd=c_sd, sd_d=sd_d, d_sm=d_sm, c_m=c_m, names=dict(self.names))


def groups(S):
    ct = collections.defaultdict(set)
    for t, c in S["t_c"].items():
        ct[c].add(t)
    sdc = collections.defaultdict(set)
    for c, s in S["c_sd"].items():
        if c in ct:
            sdc[s].add(c)
    dsd = collections.defaultdict(set)
    for s in sdc:
        dsd[S["sd_d"][s]].add(s)
    return ct, sdc, dsd


def problems(G, S, metros=None):
    """list of (metro, level, id, text)"""
    ct, sdc, dsd = groups(S)
    out = []
    def pieces(ts):
        return G.pr.comps(ts, lambda x: G.adj[x] & ts)
    def check_piece(m, lv, i, cs):
        ts = set().union(*(ct[c] for c in cs))
        comps = pieces(ts)
        if len(comps) > 1:
            # island groups: every extra piece made of community areas under 15k residents each is a note
            main = max(comps, key=lambda k: sum(G.pop[t] for t in k))
            extra = [k for k in comps if k is not main]
            small = all(sum(G.pop[t] for t in k) < 15e3 for k in extra)
            out.append((m, lv, i, ("note: island part(s)" if small else "in %d pieces" % len(comps)) +
                        " (" + "; ".join(f"{len(k)} tracts {sum(G.pop[t] for t in k)/1e3:.0f}k" for k in sorted(comps, key=len)[:-1]) + ")"))
    for c, ts in ct.items():
        m = S["c_m"][c]
        if metros and m not in metros:
            continue
        if len(pieces(ts)) > 1 and sum(G.pop[t] for t in ts) >= 0:
            comps = pieces(ts)
            if not all(sum(G.pop[t] for t in k) < 15e3 for k in comps if k is not max(comps, key=len)):
                out.append((m, "community", c, f"in {len(comps)} pieces"))
    for c, ts in ct.items():
        m = S["c_m"][c]
        if metros and m not in metros:
            continue
        if len({G.county[t] for t in ts}) > 1:
            out.append((m, "community", c, "spans counties " + "/".join(sorted({G.county[t] for t in ts}))))
    for s, cs in sdc.items():
        m = s.split("-")[0] if not s.startswith("NEW") else S["c_m"][next(iter(cs))]
        if metros and m not in metros:
            continue
        check_piece(m, "subdistrict", s, cs)
        a = sum(G.act[t] for c in cs for t in ct[c]); (lo, hi), _ = G.bands[m]
        if a < lo:
            out.append((m, "subdistrict", s, f"small: {a/1e3:.0f}k < {lo/1e3:.0f}k"))
        if a > hi:
            out.append((m, "subdistrict", s, f"large: {a/1e3:.0f}k > {hi/1e3:.0f}k"))
        if len({S["c_m"][c] for c in cs}) > 1:
            out.append((m, "subdistrict", s, "spans metros"))
    for d, ss in dsd.items():
        cs = set().union(*(sdc[s] for s in ss)); m = S["c_m"][next(iter(cs))]
        if metros and m not in metros:
            continue
        check_piece(m, "district", d, cs)
        a = sum(G.act[t] for c in cs for t in ct[c]); _, (lo, hi) = G.bands[m]
        if a < lo:
            out.append((m, "district", d, f"small: {a/1e3:.0f}k < {lo/1e3:.0f}k"))
        if a > hi:
            out.append((m, "district", d, f"large: {a/1e3:.0f}k > {hi/1e3:.0f}k"))
    # names: unique per metro and level, at most 44 characters
    seen = collections.defaultdict(list)
    for s in sdc:
        m = S["c_m"][next(iter(sdc[s]))]
        if metros and m not in metros:
            continue
        nm = S["names"].get(("subdistrict", s), "")
        seen[(m, "sd", nm.lower())].append(s)
        if not nm or len(nm) > 44:
            out.append((m, "subdistrict", s, f"name missing or over 44 characters: {nm!r}"))
    for d in dsd:
        m = S["c_m"][next(iter(sdc[next(iter(dsd[d]))]))]
        if metros and m not in metros:
            continue
        nm = S["names"].get(("district", d), "")
        seen[(m, "d", nm.lower())].append(d)
        if not nm or len(nm) > 44:
            out.append((m, "district", d, f"name missing or over 44 characters: {nm!r}"))
    for c in ct:
        m = S["c_m"][c]
        if metros and m not in metros:
            continue
        nm = S["names"].get(("community", c), "")
        seen[(m, "c", nm.lower())].append(c)
        if not nm or len(nm) > 44:
            out.append((m, "community", c, f"name missing or over 44 characters: {nm!r}"))
    for (m, lv, nm), ids in seen.items():
        if len(ids) > 1:
            out.append((m, {"sd": "subdistrict", "d": "district", "c": "community"}[lv], " ".join(sorted(ids)), f"name {nm!r} used {len(ids)} times"))
    return out


def apply_edits(G, S, edits, log):
    S = {k: dict(v) for k, v in S.items()}
    n = collections.Counter()
    ct, sdc, dsd = groups(S)
    def sub_of(d):
        return S["d_sm"][d]
    for e in edits:
        op = e["op"].strip(); a = e.get("a", "").strip(); b = e.get("b", "").strip(); nm = e.get("name", "").strip()
        tag = f"{e.get('flag', '')} {op} {a} {b}".strip()
        try:
            if op == "resolve":
                log.append((e.get("flag", ""), op, "", e.get("note", ""))); continue
            if op == "move_c":
                assert a in S["c_sd"] and b in S["sd_d"], "unknown id"
                S["c_sd"][a] = b
            elif op == "move_sd":
                assert a in S["sd_d"] and b in S["d_sm"], "unknown id"
                S["sd_d"][a] = b
            elif op == "new_sd":
                cs = [x.strip() for x in a.split(";") if x.strip()]
                assert cs and all(c in S["c_sd"] for c in cs), "unknown community"
                n[("sd", e.get("_file", 1))] += 1; new = f"NEWSD{e.get('_file', 1)}{n[('sd', e.get('_file', 1))]:02d}"
                S["sd_d"][new] = b if b else S["sd_d"][S["c_sd"][cs[0]]]
                assert S["sd_d"][new] in S["d_sm"], "unknown district"
                for c in cs:
                    S["c_sd"][c] = new
                S["names"][("subdistrict", new)] = nm
                log.append((e.get("flag", ""), op, new, nm))
            elif op == "new_d":
                ss = [x.strip() for x in a.split(";") if x.strip()]
                assert ss and all(s in S["sd_d"] for s in ss), "unknown sub-district"
                sms = {sub_of(S["sd_d"][s]) for s in ss}
                assert len(sms) == 1, "sub-districts in more than one sub-metro"
                n[("d", e.get("_file", 1))] += 1; new = f"NEWD{e.get('_file', 1)}{n[('d', e.get('_file', 1))]:02d}"
                S["d_sm"][new] = sms.pop()
                for s in ss:
                    S["sd_d"][s] = new
                S["names"][("district", new)] = nm
                log.append((e.get("flag", ""), op, new, nm))
            elif op == "move_d":
                # a district joins another sub-metro: b = a sub-metro id, or a district whose sub-metro it joins
                assert a in S["d_sm"], "unknown district"
                sm = b if b in set(S["d_sm"].values()) else S["d_sm"].get(b)
                if not sm and re.match(r"^\d{5}-S\d+$", b) and b[:5] == a[:5] and nm:   # 3.5: a new sub-metro
                    sm = b; S["names"][("submetro", b)] = nm
                assert sm, "unknown sub-metro"
                S["d_sm"][a] = sm
            elif op == "merge_sd":
                assert a in S["sd_d"] and b in S["sd_d"], "unknown id"
                for c, s in list(S["c_sd"].items()):
                    if s == a:
                        S["c_sd"][c] = b
            elif op == "merge_d":
                assert a in S["d_sm"] and b in S["d_sm"], "unknown id"
                for s, d in list(S["sd_d"].items()):
                    if d == a:
                        S["sd_d"][s] = b
            elif op == "move_t":
                ts = [x.strip() for x in a.split(";") if x.strip()]
                assert all(t in S["t_c"] for t in ts) and b in S["c_sd"], "unknown id"
                for t in ts:
                    S["t_c"][t] = b
            elif op == "new_c":
                ts = [x.strip() for x in a.split(";") if x.strip()]
                assert ts and all(t in S["t_c"] for t in ts), "unknown tract"
                n[("c", e.get("_file", 1))] += 1; new = f"NEWC{e.get('_file', 1)}{n[('c', e.get('_file', 1))]:02d}"
                S["c_sd"][new] = b if b else S["c_sd"][S["t_c"][ts[0]]]
                S["c_m"][new] = S["c_m"][S["t_c"][ts[0]]]
                for t in ts:
                    S["t_c"][t] = new
                S["names"][("community", new)] = nm
                log.append((e.get("flag", ""), op, new, nm))
            elif op == "rename":
                lv = a if a in ("community", "subdistrict", "district", "submetro") else {"sd": "subdistrict", "c": "community", "d": "district", "s": "submetro"}.get(a)
                assert lv and nm, "rename needs a level and a name"
                S["names"][(lv, b)] = nm
            else:
                raise AssertionError("unknown op")
            if op != "new_sd" and op != "new_d" and op != "new_c":
                log.append((e.get("flag", ""), op, f"{a} {b}".strip(), nm or e.get("note", "")))
        except AssertionError as x:
            log.append((e.get("flag", ""), op, f"{a} {b}".strip(), f"ERROR {x}"))
    # areas emptied by the edits end
    return S


def show(G, S, m):
    ct, sdc, dsd = groups(S)
    T = G.T
    def info(ts):
        a = sum(G.act[t] for t in ts); p = sum(G.pop[t] for t in ts)
        w = sum(G.pop[t] + 1 for t in ts)
        x = sum(float(T[t]["x"]) * (G.pop[t] + 1) for t in ts) / w; y = sum(float(T[t]["y"]) * (G.pop[t] + 1) for t in ts) / w
        cty = collections.Counter(T[t]["county"] for t in ts).most_common(2)
        pl = collections.Counter()
        for t in ts:
            if T[t]["pname"]:
                pl[T[t]["pname"]] += G.pop[t]
        return a, p, x, y, [c for c, _ in cty], [k for k, v in pl.most_common(3) if v > 500]
    t_c = S["t_c"]
    lines = []
    _, (dlo, dhi) = G.bands[m]; (slo, shi), _ = G.bands[m]
    lines.append(f"### {m}  metro {G.P[m]/1e6:.2f}M; sizes by activity: sub-districts {slo/1e3:.0f}-{shi/1e3:.0f}k, districts {dlo/1e3:.0f}-{dhi/1e3:.0f}k")
    ds = sorted({d for d in dsd if any(S["c_m"][c] == m for s in dsd[d] for c in sdc[s])})
    for d in ds:
        cs = set().union(*(sdc[s] for s in dsd[d])); ts = set().union(*(ct[c] for c in cs))
        a, p, x, y, cty, pl = info(ts)
        nbd = sorted({S["sd_d"][S["c_sd"][t_c[u]]] for t in ts for u in G.adj[t] if u in t_c and S["c_m"].get(t_c[u]) == m} - {d})
        lines.append(f"D {d} | {S['names'].get(('district', d), '')} | sub-metro {S['d_sm'][d]} | act {a/1e3:.0f}k pop {p/1e3:.0f}k | ({x:.3f},{y:.3f}) | touches {', '.join(nbd)}")
        for s in sorted(dsd[d]):
            sts = set().union(*(ct[c] for c in sdc[s])); a, p, x, y, cty, pl = info(sts)
            nbs = sorted({S["c_sd"][t_c[u]] for t in sts for u in G.adj[t] if u in t_c and S["c_m"].get(t_c[u]) == m} - {s})
            lines.append(f"  SD {s} | {S['names'].get(('subdistrict', s), '')} | act {a/1e3:.0f}k pop {p/1e3:.0f}k | ({x:.3f},{y:.3f}) | touches {', '.join(nbs)}")
            for c in sorted(sdc[s]):
                a, p, x, y, cty, pl = info(ct[c])
                nbc = sorted({t_c[u] for t in ct[c] for u in G.adj[t] if u in t_c and S["c_m"].get(t_c[u]) == m} - {c})
                nbc = [f"{q}({S['c_sd'][q].split('-', 1)[1]})" for q in nbc]
                lines.append(f"    C {c} | {S['names'].get(('community', c), '')} | pop {p/1e3:.1f}k act {a/1e3:.1f}k | ({x:.3f},{y:.3f}) | county {'/'.join(cty)} | {'; '.join(pl)} | touches {' '.join(nbc)}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    ap.add_argument("cmd"); ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    G = Geo(a.cache); S0 = G.state0
    os.makedirs(O, exist_ok=True)
    if a.cmd == "flags":
        idm = {r["candidate_id"]: r["release_id"] for r in rd(os.path.join(HERE, "out31r", "id_map31.csv"))}
        import re
        out = []
        for i, r in enumerate(rd(os.path.join(HERE, "out31d", "final", "flags31.csv")), 1):
            # "move to <candidate id>" is the final candidate's ID; other IDs in the reviewer's text are the first run's
            note = re.sub(r"^move to (\S+)", lambda mm: "move to " + idm.get(mm.group(1), mm.group(1)), r["note"])
            out.append(dict(flag=f"F{i:03d}", cbsa=r["cbsa"], level=r["level"], id=idm.get(r["id"], r["id"]), note=note))
        with open(os.path.join(O, "flags32.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["flag", "cbsa", "level", "id", "note"]); w.writeheader(); w.writerows(out)
        print(len(out), "flags ->", os.path.join(O, "flags32.csv"))
    elif a.cmd == "show":
        for m in a.args:
            print(show(G, S0, m)); print()
    elif a.cmd in ("check", "apply"):
        edits = []
        import re
        for fi, p in enumerate(a.args, 1):
            # placeholder IDs (NEWSD1, NEWD1, NEWC1) are numbered per file: make them unique across files
            for r in rd(p):
                r = {k: re.sub(r"\bNEW(SD|D|C)(\d+)\b", lambda mm: f"NEW{mm.group(1)}{fi}{int(mm.group(2)):02d}", v or "")
                     if k in ("a", "b") else v for k, v in r.items()}
                r["_file"] = fi
                edits.append(r)
        log = []
        S = apply_edits(G, S0, edits, log)
        # metros touched: any id in a or b (tracts, community, sub-district or district ids), looked up in the base
        tm = {r["tract_geoid"]: r["cbsa"] for r in G.rows}
        idm = dict(S0["c_m"]); idm.update(tm)
        for c, sd in S0["c_sd"].items():
            idm.setdefault(sd, S0["c_m"][c]); idm.setdefault(S0["sd_d"][sd], S0["c_m"][c])
        metros = set()
        for e in edits:
            for k in ("a", "b"):
                for x in (e.get(k) or "").split(";"):
                    x = x.strip()
                    if x in idm:
                        metros.add(idm[x])
                    elif x.split("-")[0] in G.P:
                        metros.add(x.split("-")[0])
        metros = {x for x in metros if x in G.P}
        before = {(m, lv, i, t) for m, lv, i, t in problems(G, S0, metros)}
        after = problems(G, S, metros)
        errs = [l for l in log if l[3].startswith("ERROR")]
        for l in errs:
            print("EDIT", *l)
        newp = 0
        for p in sorted(after):
            old = p in before
            newp += (not old and not p[3].startswith("note"))
            print(("   " if old else "NEW") , *p, "(as in 3.19)" if old else "")
        print(f"{len(edits)} edits, {len(errs)} edit errors, {newp} new problems in {len(metros)} metros")
        if a.cmd == "apply":
            F = os.path.join(O, "final"); os.makedirs(F, exist_ok=True)
            ct, sdc, dsd = groups(S)
            with open(os.path.join(F, "tracts320.csv"), "w", newline="") as fh:
                w = csv.writer(fh); w.writerow(["tract_geoid", "cbsa", "county_fips", "community_id", "subdistrict_id", "district_id", "subregion_id"])
                for r in G.rows:
                    c = S["t_c"][r["tract_geoid"]]; s = S["c_sd"][c]; d = S["sd_d"][s]
                    w.writerow([r["tract_geoid"], r["cbsa"], r["county_fips"], c, s, d, S["d_sm"][d]])
            live = {("community", c) for c in ct} | {("subdistrict", s) for s in sdc} | {("district", d) for d in dsd}
            with open(os.path.join(F, "names320.csv"), "w", newline="") as fh:
                w = csv.writer(fh); w.writerow(["level", "id", "name"])
                for k in sorted(live):
                    w.writerow([k[0], k[1], S["names"].get(k, "")])
                for k, v in sorted(S["names"].items()):
                    if k[0] == "submetro":
                        w.writerow([k[0], k[1], v])
            with open(os.path.join(F, "log320.csv"), "w", newline="") as fh:
                w = csv.writer(fh); w.writerow(["flag", "op", "ids", "note"]); w.writerows(log)
            print("written", F)


if __name__ == "__main__":
    main()
