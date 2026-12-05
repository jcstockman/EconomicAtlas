"""Assemble the published Metro Economic Atlas from the repo (make app OUT=DIR).

The app is three kinds of file, and every published path must come from exactly one of them:
  source    atlas_app/index.html and atlas_app/js/*.js (hand-written), atlas_app/data/registry.json (hand-written,
            stamped below)
  built     outputs of the builders in regions/, mapped to their published path in atlas_app/sources.csv
            (published_path, source)
  frozen    atlas_app/frozen/<published path>: files no builder in this repo writes (the v1 atlas's county files and
            detail files, flows, the Regions network and benchmark files, the commuting origin-destination files, the
            atlas geography files, the Metro Viewer's rounded outlines). Snapshot of the live atlas, 2026-12-05 (v246).
            Replacing a frozen file is a deliberate act: rebuild it elsewhere, copy it here, and commit it.

The registry is stamped: atlas.built (the date of the commit being assembled), atlas.commit (its short hash, with
"+dirty" when the working tree has changes) and the byte size of every file it lists. The assembled tree gets
app_manifest.json: every published path with its bytes, sha256 and origin, and the commit.

usage: python3 atlas_app/build_app.py --out DIR [--compare DIR]
  --compare DIR   also report every path whose bytes differ from DIR (e.g. a downloaded copy of the live atlas);
                  index.html and data/registry.json are expected to differ (the publisher wraps the page; stamping)
"""
import argparse, csv, datetime, hashlib, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCE = ["index.html"] + [f"js/{f}" for f in sorted(os.listdir(os.path.join(HERE, "js"))) if f.endswith(".js")]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*a):
    try:
        return subprocess.check_output(["git", "-C", ROOT, *a], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ""


def plan():
    """{published path: (origin, absolute source path)}; fails on a path claimed twice or a missing source."""
    out, errs = {}, []

    def add(rel, origin, src):
        if rel in out:
            errs.append(f"{rel}: from {out[rel][0]} and {origin}")
        elif not os.path.isfile(src):
            errs.append(f"{rel}: {origin} source missing ({os.path.relpath(src, ROOT)})")
        else:
            out[rel] = (origin, src)
    for rel in SOURCE:
        add(rel, "source", os.path.join(HERE, rel))
    add("data/registry.json", "source", os.path.join(HERE, "data", "registry.json"))
    with open(os.path.join(HERE, "sources.csv"), newline="") as fh:
        for r in csv.DictReader(fh):
            add(r["published_path"], "built", os.path.join(ROOT, r["source"]))
    fz = os.path.join(HERE, "frozen")
    for d, _, fs in os.walk(fz):
        for f in fs:
            p = os.path.join(d, f)
            add(os.path.relpath(p, fz).replace(os.sep, "/"), "frozen", p)
    if errs:
        sys.exit("build_app: " + "; ".join(errs))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--compare")
    a = ap.parse_args()
    P = plan(); out = os.path.abspath(a.out)
    if os.path.exists(out):
        shutil.rmtree(out)
    for rel, (origin, src) in P.items():
        dst = os.path.join(out, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
    # stamp the registry
    commit = git("rev-parse", "--short", "HEAD") or "unknown"
    if git("status", "--porcelain", "--untracked-files=no"):
        commit += "+dirty"
    day = git("log", "-1", "--format=%cs") or datetime.date.today().isoformat()
    rp = os.path.join(out, "data", "registry.json"); reg = json.load(open(rp))
    reg["atlas"]["built"] = day; reg["atlas"]["commit"] = commit
    if isinstance(reg.get("files"), dict):
        reg["files"] = {k: (os.path.getsize(os.path.join(out, k)) if os.path.isfile(os.path.join(out, k)) else v) for k, v in reg["files"].items()}
    json.dump(reg, open(rp, "w"), indent=1, ensure_ascii=False)
    man = {"commit": commit, "built": day, "files": {}}
    for rel in sorted(P):
        p = os.path.join(out, rel)
        man["files"][rel] = {"bytes": os.path.getsize(p), "sha256": sha(p), "origin": P[rel][0]}
    json.dump(man, open(os.path.join(out, "app_manifest.json"), "w"), indent=1)
    n = {o: sum(1 for v in P.values() if v[0] == o) for o in ("source", "built", "frozen")}
    print(f"app assembled in {out}: {len(P)} files ({n['source']} source, {n['built']} built, {n['frozen']} frozen), "
          f"{sum(v['bytes'] for v in man['files'].values()) / 1e6:.1f} MB; commit {commit}, built {day}")
    if a.compare:
        ref = os.path.abspath(a.compare); diff, only_ref = [], []
        for d, _, fs in os.walk(ref):
            for f in fs:
                rel = os.path.relpath(os.path.join(d, f), ref).replace(os.sep, "/")
                if rel == "app_manifest.json":
                    continue
                if rel not in man["files"]:
                    only_ref.append(rel)
                elif sha(os.path.join(d, f)) != man["files"][rel]["sha256"]:
                    diff.append(rel)
        new = [r for r in man["files"] if not os.path.isfile(os.path.join(ref, r))]
        print(f"compared with {ref}: {len(diff)} differ {diff[:12]}, {len(new)} only here {new[:12]}, {len(only_ref)} only there {only_ref[:12]}")


if __name__ == "__main__":
    main()
