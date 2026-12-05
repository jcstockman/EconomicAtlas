"""Checks over an assembled atlas (make app OUT=DIR; make check-app OUT=DIR). Exit 1 on any failure.

The atlas's rules, as data checks:
  points     every scored pillar's county points sum to 1,000 (Corporate Power: its cp field), and its atlas units too;
             each pillar's component points (p_*) add to its points in every row
  additive   atlas units add up to their counties: whole-county units equal the county row, the pieces of a split
             county sum to it, and the subareas of a county sum to it, for every additive field (scored pillars:
             points and component points; context views: the file's "additive" list)
  files      every file the registry names exists in the tree, and every data path the scripts load as a literal exists
  race       no race or ethnicity field among a scored pillar's fields or weights, the metro profiles' inputs, the
             community-area grouping features or the base similarity sets (race shares are added only behind the
             Metro Viewer's switch: PEER_RACE)
  manifest   app_manifest.json lists exactly the files in the tree, with matching sizes and hashes
usage: python3 regions/check_app.py DIR
"""
import csv, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RACE = re.compile(r"(hispanic|latino|nh_white|nh_black|nh_asian|nh_aian|nh_nhpi|nh_other|nh_two|\brace\b|ethnic|white|black|asian)", re.I)
TOL_PTS, TOL_ADD = 0.01, 1e-4
ABS_PTS, ABS_CTX = 2e-6, 0.51   # rounding allowed per summed part: points are kept to 6 decimals, context counts to whole units or cents
fails, notes = [], []


def fail(msg):
    fails.append(msg)


def load(root, rel):
    return json.load(open(os.path.join(root, rel)))


def rows_of(d):
    F = d.get("fields"); F = list(F) if isinstance(F, dict) else F
    return F, d.get("rows") or {}


def check_points(root, reg, unit_cty):
    scored = [p for p in reg["pillars"] if p.get("status") == "live" and not p.get("kind") and not p.get("role") and p.get("files")]
    for p in scored:
        for lvl in ("counties", "units"):
            if lvl not in p["files"]:
                continue
            d = load(root, p["files"][lvl]); F, R = rows_of(d)
            key = "cp" if p["id"] == "cpi" else "pts"
            if key not in F:
                fail(f"points: {p['id']} {lvl} has no {key} field"); continue
            i = F.index(key); tot = sum((r[i] or 0) for r in R.values())
            if abs(tot - 1000) > TOL_PTS:
                fail(f"points: {p['id']} {lvl} sums to {tot:.4f}, not 1,000")
            comp = [j for j, f in enumerate(F) if f.startswith("p_")]
            if comp and key == "pts":
                bad = [k for k, r in R.items() if r[i] is not None and abs(sum((r[j] or 0) for j in comp) - r[i]) > max(1e-4, 1e-6 * abs(r[i]))]
                if bad:
                    fail(f"points: {p['id']} {lvl}: components do not add to points in {len(bad)} rows (e.g. {bad[:3]})")
        notes.append(f"points ok: {p['id']}")
    return scored


def check_additive(root, reg, scored, unit_cty, pieces_of):
    ids = {p["id"] for p in scored}
    seen = set()
    for p in reg["pillars"]:
        f = p.get("files") or {}
        if p.get("status") != "live" or "counties" not in f or "units" not in f or (f["counties"], f["units"]) in seen:
            continue
        seen.add((f["counties"], f["units"]))
        c = load(root, f["counties"]); u = load(root, f["units"]); F, CR = rows_of(c); FU, UR = rows_of(u)
        if p["id"] in ids:
            add = [x for x in F if x == "pts" or x == "cp" or x.startswith("p_")]
        else:
            add = list(c.get("additive") or [])
        if not add:
            continue
        if F != FU:
            fail(f"additive: {p['id']} counties and units have different fields"); continue
        idx = [F.index(x) for x in add if x in F]
        unit = ABS_PTS if p["id"] in ids else ABS_CTX
        close = lambda a, b, n=1: abs((a or 0) - (b or 0)) <= max(TOL_ADD * max(abs(a or 0), abs(b or 0)), unit * n)
        bad = []
        for cty, row in CR.items():
            ps = pieces_of.get(cty)
            if ps:
                got = [sum((UR[k][i] or 0) for k in ps if k in UR) for i in idx]
            else:
                if cty not in UR:
                    if any(row[i] for i in idx):
                        bad.append((cty, "no unit row"))
                    continue
                got = [UR[cty][i] for i in idx]
            for j, i in enumerate(idx):
                if not close(got[j], row[i], len(ps) if ps else 1):
                    bad.append((cty, F[i])); break
        sub = u.get("subareas") or {}
        if sub:
            by = {}
            for s in sub:
                by.setdefault(s[:5], []).append(s)
            for cty, ss in by.items():
                if cty in pieces_of:   # subareas of a piece: compare with the piece
                    continue
                ref = UR.get(cty) or CR.get(cty)
                if not ref:
                    continue
                for i in idx:
                    if not close(sum((sub[s][i] or 0) for s in ss), ref[i], len(ss)):
                        bad.append((cty, "subareas " + F[i])); break
        if bad:
            fail(f"additive: {p['id']}: {len(bad)} counties do not add up (e.g. {bad[:4]})")
        else:
            notes.append(f"additive ok: {p['id']} ({len(add)} fields)")


def check_files(root, reg):
    miss = []
    for p in reg["pillars"]:
        for k, v in (p.get("files") or {}).items():
            if isinstance(v, str) and v.startswith("data/") and not any(ch in v for ch in "<*") and not os.path.isfile(os.path.join(root, v)):
                miss.append(f"{p['id']}.{k}: {v}")
    for k in (reg.get("files") or {}):
        if "*" in k:
            import glob
            if not glob.glob(os.path.join(root, k)):
                miss.append(f"registry.files: {k}")
        elif not os.path.isfile(os.path.join(root, k)):
            miss.append(f"registry.files: {k}")
    lit = re.compile(r"""['"`](data/[A-Za-z0-9_./-]+\.(?:json|geojson))['"`]""")
    for js in sorted(os.listdir(os.path.join(root, "js"))):
        for m in lit.finditer(open(os.path.join(root, "js", js)).read()):
            if "${" not in m.group(1) and not os.path.isfile(os.path.join(root, m.group(1))):
                miss.append(f"js/{js}: {m.group(1)}")
    for x in miss:
        fail("files: missing " + x)
    if not miss:
        notes.append("files ok")


def check_race(root, reg, scored):
    for p in scored:
        for lvl in ("counties", "units"):
            if lvl in p["files"]:
                d = load(root, p["files"][lvl]); F, _ = rows_of(d)
                hit = [x for x in list(F) + list((d.get("weights") or {}).keys()) if RACE.search(x)]
                if hit:
                    fail(f"race: {p['id']} {lvl} has race or ethnicity fields {hit}")
    prof = load(root, "data/pillars/composite/profiles.json")
    hit = [x for x in list(prof.get("pillars") or []) + list(prof.get("cbsa_fields") or []) if RACE.search(str(x))]
    if hit:
        fail(f"race: metro profiles use {hit}")
    src = open(os.path.join(root, "js", "metro-view.js")).read()
    m = re.search(r"const PEER_SETS = \{(.*?)\n  \};", src, re.S)
    if not m:
        fail("race: PEER_SETS not found in metro-view.js")
    else:
        hit = sorted(set(x for x in re.findall(r"'([a-z0-9_]+)'", m.group(1)) if RACE.search(x)))
        if hit:
            fail(f"race: the Metro Viewer's base similarity sets include {hit} (race belongs only in PEER_RACE)")
    cr = os.path.join(HERE, "pieces", "community_regions.py")
    if os.path.isfile(cr):
        code = "\n".join(l.split("#")[0] for l in open(cr) if not l.lstrip().startswith(("#", '"', "'")))
        hit = sorted(set(re.findall(r"share_(?:hispanic|nh_[a-z]+)|B03002", code)))
        if hit:
            fail(f"race: community grouping code reads {hit}")
    bc = os.path.join(HERE, "atlas", "build_community_files.py")
    if os.path.isfile(bc):
        t = open(bc).read(); m = re.search(r"PEER_SETS = \{(.*?)\n\}", t, re.S)
        if m:
            base = re.sub(r'"[a-z]+_r":.*', "", m.group(1))
            hit = sorted(set(x for x in re.findall(r'"([a-z0-9_]+)"', base) if RACE.search(x)))
            if hit:
                fail(f"race: build_community_files base similarity sets include {hit}")
    if not any(f.startswith("race") for f in fails):
        notes.append("race ok")


def check_manifest(root):
    p = os.path.join(root, "app_manifest.json")
    if not os.path.isfile(p):
        fail("manifest: app_manifest.json missing"); return
    man = json.load(open(p))["files"]; tree = set()
    for d, _, fs in os.walk(root):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
            if rel != "app_manifest.json":
                tree.add(rel)
    if set(man) != tree:
        fail(f"manifest: lists {len(set(man) - tree)} absent files, misses {len(tree - set(man))} present ones")
    bad = [k for k, v in man.items() if k in tree and (os.path.getsize(os.path.join(root, k)) != v["bytes"] or
                                                      hashlib.sha256(open(os.path.join(root, k), "rb").read()).hexdigest() != v["sha256"])]
    if bad:
        fail(f"manifest: {len(bad)} files differ from the manifest (e.g. {bad[:3]})")
    else:
        notes.append(f"manifest ok ({len(man)} files)")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = os.path.abspath(sys.argv[1]); reg = load(root, "data/registry.json")
    units = list(csv.DictReader(open(os.path.join(HERE, "units", "atlas_units.csv"))))
    unit_cty = {u["unit_id"]: u["county_fips"] for u in units}
    pieces_of = {}
    for u in units:
        if u["unit_type"] == "piece":
            pieces_of.setdefault(u["county_fips"], []).append(u["unit_id"])
    scored = check_points(root, reg, unit_cty)
    check_additive(root, reg, scored, unit_cty, pieces_of)
    check_files(root, reg)
    check_race(root, reg, scored)
    check_manifest(root)
    for n in notes:
        print("  " + n)
    if fails:
        print(f"\nFAILED ({len(fails)}):")
        for f in fails:
            print("  - " + f)
        sys.exit(1)
    print(f"\nall checks passed ({len(notes)})")


if __name__ == "__main__":
    main()
