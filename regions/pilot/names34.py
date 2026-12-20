"""Geography 3.3.1: names-only fixes from the 2026-12-19 naming review (docs/reviews/2026-12-19/naming.md).

  python3 names34.py build    write out34/renames34.csv (level, id, old, name, source) and print the checks
  python3 names34.py apply    apply out34/renames34.csv: out34r/names30.csv for release30.py --names, piece names in
                              pieces/piece_registry.csv, mojibake in the places columns; then run install34.sh

Sources of the renames, in order (a later source never overrides an earlier one for the same area):
  1. naming_proposals.csv rows with confidence high, plus the medium and low rows vetted here (SKIP lists the rows not
     taken, with the reason); "[local review]" placeholders are never taken.
  2. OVERRIDES: names chosen here where a proposal needed a change.
  3. Rules:
     numbered and repeated compass words in a community name ("Maryvale (West 2)", "Syracuse (North, North)"): the
       areas sharing the base name in the metro get new suffixes from their centroids (see compass_family);
     "A & B (Dir)" community areas holding residents of only some of the towns named: the absent towns are dropped
       when the shorter name is unused in the metro.
Checks on the result: names unique within a metro at each level (pieces: within a county), no mojibake, new names at
most 44 characters.
"""
import collections, csv, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
O = os.path.join(HERE, "out34"); OR = os.path.join(HERE, "out34r")
PROPOSALS = os.path.join(R, "..", "docs", "reviews", "2026-12-19", "naming_proposals.csv")

# proposals not taken (id: reason)
SKIP = {
    "19100-L06": "a merge with J17 is a typology question, not a rename",
    "46520-SD015": "the kahako spelling is not used at any other level; left as Aliamanu",
    "51760-76002-05": "needs Richmond's current neighbourhood list",
    "32820-SD010-01": "placeholder only",
    "17140-SD009-03": "placeholder only",
    "41180-SD003-03": "O'Fallon residents present; the proposal would duplicate its sibling's base",
    "17900-SD006-05": "proposed South Congaree is already a sibling's name; no better local name to hand",
    "45300-J06": "applied by top tract in apply() (the centre has no ID column in job_centre_names.csv)",
    "35620-SD061-10": "proposal over 44 characters; NTA-based bracket names left for a separate NYC pass",
}
# names chosen here instead of the proposal (id: name)
OVERRIDES = {
    "46140-SD007-01": "Skiatook & Turley",                  # proposal "Turley & Skiatook Area"; Skiatook 42%
    "45019-05": "North Charleston (Charleston County)",
    "45035-02": "North Charleston (Dorchester County)",
    # proposals that collide with an existing name in the metro
    "22220-SD001-08": "Rogers (Far Southeast)",
    "19100-SD012-01": "Southeast Dallas: Kleberg (North)",
    "20500-SD007-01": "East Durham: Oak Grove (East)",
    "31080-SD040-07": "West Anaheim: Nutwood (West)",
    "12420-SD002-09": "Georgetown (East)",
    "48113-03-02312-05": "Northwest Dallas (Far Southeast)",
}
LEVELS = {"community": "community", "subdistrict": "subdistrict", "district": "district", "subregion": "submetro", "piece": "piece",
          "centre": "typology", "centre_local": "typology", "empdistrict": "typology"}
DIRS = ["North", "Northeast", "East", "Southeast", "South", "Southwest", "West", "Northwest"]
DRX = "|".join(sorted(DIRS + ["Central"], key=len, reverse=True))


def rd(p):
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def wr(p, rows, cols=None):
    """write keeping the file's line endings (some files were written with CRLF)"""
    cols = cols or list(rows[0].keys())
    crlf = os.path.exists(p) and open(p, "rb").readline().endswith(b"\r\n")
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, lineterminator="\r\n" if crlf else "\n"); w.writeheader(); w.writerows(rows)


def current():
    """{(level, id): (name, metro or county)}"""
    cur = {}
    cs = rd(os.path.join(R, "pieces", "community_areas_summary.csv"))
    for r in cs:
        cur[("community", r["community_id"])] = (r["name"], r["metro"])
    for r in rd(os.path.join(R, "metros", "crosswalk_subdistrict_metro.csv")):
        cur[("subdistrict", r["subdistrict_id"])] = (r["name"], r["cbsa"])
    for r in rd(os.path.join(R, "metros", "districts.csv")):
        cur[("district", r["district_id"])] = (r["name"], r["cbsa"])
    for r in rd(os.path.join(R, "metros", "subregions.csv")):
        cur[("submetro", r["subregion_id"])] = (r["name"], r["cbsa"])
    for r in rd(os.path.join(R, "pieces", "piece_registry.csv")):
        if r["status"] == "active":
            cur[("piece", r["piece_id"])] = (r["piece_name"], r["county_fips"])
    for r in rd(os.path.join(R, "metros", "job_centre_names.csv")):
        if not r["drop"]:
            cur[("typology", r["centre_id_2_2"])] = (r["name"], r["centre_id_2_2"].split("-")[0])
    for r in rd(os.path.join(R, "typologies", "names.csv")):
        cur[("typology", r["id"])] = (r["name"], r["id"].split("-")[0])
    return cur, cs


def bearing(lat0, lon0, lat, lon):
    dx = (lon - lon0) * math.cos(math.radians(lat0)); dy = lat - lat0
    return (math.degrees(math.atan2(dx, dy)) + 360) % 360, math.hypot(dx, dy)


def d8(b):
    return DIRS[int(((b + 22.5) % 360) // 45)]


def base_of(n):
    return re.sub(r"\s*\((?:[^()]*)\)(?:\s*\d)?\s*$", "", n).strip()


def compass_family(cs, used):
    """New suffixes for numbered or repeated compass names. A family is the community areas of one metro whose names are
    "<base> (<compass words>)" (optionally followed by a number). Only faulty members are renamed, each to the first of
    these candidates not used in the family:
      numbered "(D 2)" / "(D) 2": D combined with the side it lies on from its "(D)" sibling ("West" north of its
        sibling -> "Northwest"); then "Far D" or "Inner D" by distance from the family's centroid; when no sibling holds
        "(D)", the lowest-numbered member takes "(D)" first;
      repeated "(A, A)": "Far A";
      any fault, last: the 8-point direction from the family's centroid, then "Far" + that direction.
    A faulty name with no free candidate is left as it is."""
    num = re.compile(r"^\((?:(%s) (\d)|(%s)\) (\d))" % (DRX, DRX))
    bad = re.compile(r"\((?:Far |Inner )?(?:%s) \d\)|\(\s*(?:%s)\s*\)\s*\d$|\b(%s)\b, \1\b" % (DRX, DRX, DRX))
    fam = collections.defaultdict(list)
    for r in cs:
        if r["kind"] == "special":
            continue
        m = re.match(r"^(.*?) (\((?:(?:Far |Inner )?(?:%s)(?: \d)?)(?:, (?:Far |Inner )?(?:%s)(?: \d)?)*\)(?: \d)?)$" % (DRX, DRX), r["name"])
        if m:
            fam[(r["metro"], m.group(1))].append((r, m.group(2)))
    out = {}
    def side(d, frm, to):
        dx = (float(to["lon"]) - float(frm["lon"])) * math.cos(math.radians(float(frm["lat"]))); dy = float(to["lat"]) - float(frm["lat"])
        if d in ("North", "South"):
            return d + ("east" if dx > 0 else "west")
        if d in ("East", "West"):
            return ("North" if dy > 0 else "South") + d.lower()
        return None
    for (metro, base), rs in fam.items():
        faulty = [(r, sfx) for r, sfx in rs if bad.search(r["name"])]
        if not faulty:
            continue
        lat0 = sum(float(r["lat"]) for r, _ in rs) / len(rs); lon0 = sum(float(r["lon"]) for r, _ in rs) / len(rs)
        dist = {r["community_id"]: bearing(lat0, lon0, float(r["lat"]), float(r["lon"])) for r, _ in rs}
        taken = {r["name"] for r, _ in rs if (r, _) not in faulty}
        plain = {r["name"]: r for r, _ in rs if (r, _) not in faulty}
        for r, sfx in sorted(faulty, key=lambda t: t[0]["name"]):
            cands = []
            m = num.match(sfx)
            b8 = d8(dist[r["community_id"]][0])
            if m:
                d = m.group(1) or m.group(3)
                sib = plain.get(f"{base} ({d})")
                if sib is None and f"{base} ({d})" not in taken:
                    cands.append(d)
                elif sib is not None:
                    sd = side(d, sib, r)
                    if sd:
                        cands.append(sd)
                    cands.append(("Far " if dist[r["community_id"]][1] > dist[sib["community_id"]][1] else "Inner ") + d)
            mm = re.match(r"^\((%s), \1\)$" % DRX, sfx)
            if mm:
                cands.append("Far " + mm.group(1))
            cands += [b8, "Far " + b8]
            for c in cands:
                nm = f"{base} ({c})"
                if nm not in taken:
                    out[r["community_id"]] = nm; taken.add(nm); plain[nm] = r
                    break
    return out


TYPEW = r"\s+(city|town|village|CDP|borough|township|charter township|municipality|plantation|city and borough|urban county|consolidated government|metropolitan government|unified government|\(balance\))+$"


def place_names(s):
    out = {}
    for part in s.split(";"):
        part = part.strip()
        m = re.match(r"^(.*?)\s+(\d+)%$", part)
        if m:
            out[re.sub(TYPEW, "", m.group(1)).strip()] = int(m.group(2))
    return out


def drop_absent(cs, used_by_metro):
    """{community_id: name} for 'A & B (Dir)' areas whose places hold some named towns and not others"""
    out = {}
    for r in cs:
        if r["kind"] != "generated":
            continue
        m = re.match(r"^([^():]+?) \(((?:Far |Inner )?(?:%s))\)$" % DRX, r["name"])
        if not m or "&" not in m.group(1):
            continue
        towns = [t.strip() for t in re.split(r",|&", m.group(1)) if t.strip()]
        towns = [t[:-len(" Townships")] if t.endswith(" Townships") else t for t in towns]
        pl = place_names(r["places"])
        if not pl:
            continue
        present = [t for t in towns if t in pl or t + " Township" in pl or t + " charter Township" in pl]
        if not present or len(present) == len(towns) or any(t for t in towns if t not in pl and any(t in p or p in t for p in pl)):
            continue
        if m.group(1).endswith(" Townships"):
            present = [t[:-len(" Townships")] if t.endswith(" Townships") else t for t in present]
            if len(present) == 1:
                present = [present[0] + " Township"]
            else:
                present[-1] += " Townships"
        nn = (" & ".join(present) if len(present) <= 2 else ", ".join(present[:-1]) + " & " + present[-1]) + f" ({m.group(2)})"
        if nn not in used_by_metro[r["metro"]]:
            out[r["community_id"]] = nn; used_by_metro[r["metro"]].add(nn)
    return out


def build():
    cur, cs = current()
    used = collections.defaultdict(set)
    for (lv, i), (n, m) in cur.items():
        used[(lv, m)].add(n)
    ren = {}   # (level, id) -> (name, source)
    for r in rd(PROPOSALS):
        lv = LEVELS[r["level"]]; i = r["id"]
        if i in SKIP or "[" in r["proposed"] or (r["confidence"] == "low" and i not in LOW_TAKEN):
            continue
        name = OVERRIDES.get(i, r["proposed"])
        ren[(lv, i)] = (name, "review " + r["finding"])
    for i, n in OVERRIDES.items():
        lv = "piece" if re.fullmatch(r"\d{5}-\d{2}", i) and ("piece", i) in cur else "community"
        ren.setdefault((lv, i), (n, "review override"))
    for c, n in compass_family(cs, used).items():
        ren.setdefault(("community", c), (n, "rule: compass family"))
    um = collections.defaultdict(set)
    for (lv, i), (n, m) in cur.items():
        if lv == "community":
            um[m].add(n)
    for (lv, i), (n, s) in ren.items():
        if lv == "community":
            um[cur[(lv, i)][1]].add(n)
    for c, n in drop_absent(cs, um).items():
        ren.setdefault(("community", c), (n, "rule: town not in the area dropped"))
    # a dropped-town name whose base is now alone in the metro loses its compass suffix ("Wrentham (North)" -> "Wrentham")
    fin = collections.defaultdict(list)
    for (lv, i), (n, m) in cur.items():
        if lv == "community":
            fin[m].append(ren.get((lv, i), (n,))[0])
    for (lv, i), (n, s_) in list(ren.items()):
        if s_.startswith("rule: town"):
            b = base_of(n); m = cur[(lv, i)][1]
            if sum(1 for x in fin[m] if x == b or x.startswith(b + " (")) == 1:
                ren[(lv, i)] = (b, s_)
    rows, prob = [], []
    final = {k: v[0] for k, v in cur.items()}
    for k, (n, s) in ren.items():
        if k not in cur:
            prob.append(f"unknown id {k}"); continue
        if n != cur[k][0]:
            final[k] = n; rows.append(dict(level=k[0], id=k[1], old=cur[k][0], name=n, source=s))
    seen = collections.Counter((k[0], cur[k][1], n) for k, n in final.items() if k[0] != "typology")
    for r in rows:
        k = (r["level"], r["id"])
        if r["level"] != "typology" and seen[(k[0], cur[k][1], r["name"])] > 1:
            prob.append(f"duplicate in {cur[k][1]}: {r['level']} {r['id']} {r['name']}")
        if len(r["name"]) > 44:
            prob.append(f"over 44 characters: {r['id']} {r['name']}")
        if "Ã" in r["name"]:
            prob.append(f"mojibake: {r['id']}")
    os.makedirs(O, exist_ok=True)
    wr(os.path.join(O, "renames34.csv"), rows, ["level", "id", "old", "name", "source"])
    print(f"renames {len(rows)}:", dict(collections.Counter(r["level"] for r in rows)), dict(collections.Counter(r["source"].split(":")[0] for r in rows)))
    for p in prob:
        print("PROBLEM", p)
    return prob


LOW_TAKEN = {"17140-SD030", "26420-SD019-05", "31080-SD046-01", "33100-SD039-02", "46140-SD007-01", "12420-SD004-10",
             "19100-SD003-10", "19100-SD003-12", "40900-SD015-01", "33100-SD027-04", "35840-SD006-03",
             "06073-03-07311-04", "06073-07-07326-10", "41180-SD003-02", "26900-SD011-01", "31080-SD008-04", "31080-SD009-01"}


def fix_text(s):
    if "Ã" in s:
        try:
            return s.encode("latin-1").decode("utf-8")
        except Exception:
            return s
    return s


def apply():
    import shutil
    rows = rd(os.path.join(O, "renames34.csv"))
    os.makedirs(OR, exist_ok=True)
    for f in ("names30.csv", "geo30_tracts.csv"):
        shutil.copy(os.path.join(HERE, "out33r", f), os.path.join(OR, f))
    nm = rd(os.path.join(OR, "names30.csv"))
    ch = {(r["level"], r["id"]): r["name"] for r in rows if r["level"] in ("community", "subdistrict", "district", "submetro")}
    for r in nm:
        k = (r["level"], r["id"])
        if k in ch:
            r["name"] = ch[k]; r["source"] = "3.3.1 naming review"
    wr(os.path.join(OR, "names30.csv"), nm)
    # piece names
    pn = {r["id"]: r["name"] for r in rows if r["level"] == "piece"}
    p = os.path.join(R, "pieces", "piece_registry.csv"); reg = rd(p)
    for r in reg:
        if r["piece_id"] in pn:
            r["piece_name"] = pn[r["piece_id"]]
            r["note"] = (r["note"] + "; " if r["note"] else "") + "3.3.1: renamed (naming review 2026-12-19)"
    wr(p, reg)
    # typology names
    tn = {r["id"]: r["name"] for r in rows if r["level"] == "typology"}
    p = os.path.join(R, "typologies", "names.csv"); tr = rd(p)
    for r in tr:
        if r["id"] in tn:
            r["name"] = tn[r["id"]]
            if "note" in r:
                r["note"] = (r["note"] + "; " if r["note"] else "") + "renamed in the 2026-12-19 naming review"
    wr(p, tr)
    p = os.path.join(R, "metros", "job_centre_names.csv"); jr = rd(p)
    for r in jr:
        if not r["centre_id_2_2"] and r["top_tract"] == "12057002500" and r["name"] == "St. Joseph's Hospital & Raymond James Stadium":
            r["name"] = "St. Joseph's Hospital"   # review M6 (45300-J06): the stadium is named by 45300-L05
            r["note"] = (r["note"] + "; " if r["note"] else "") + "renamed in the 2026-12-19 naming review"
        if r["centre_id_2_2"] in tn:
            r["name"] = tn[r["centre_id_2_2"]]
            r["note"] = (r["note"] + "; " if r["note"] else "") + "renamed in the 2026-12-19 naming review"
    wr(p, jr)
    # mojibake in places columns and community names of the tract crosswalk
    cnames = {r["id"]: r["name"] for r in nm if r["level"] == "community"}
    for f in ("community_areas_summary.csv", "crosswalk_tract_community.csv"):
        p = os.path.join(R, "pieces", f); rs = rd(p)
        for r in rs:
            for k in r:
                r[k] = fix_text(r[k])
            if f.startswith("crosswalk") and "community_name" in r:
                r["community_name"] = cnames.get(r["community_id"], r["community_name"])
        wr(p, rs)
    print(f"names30 {sum(1 for r in nm if r['source'] == '3.3.1 naming review')} changed; pieces {len(pn)}; typology {len(tn)}")


if __name__ == "__main__":
    {"build": build, "apply": apply}[sys.argv[1]]()
