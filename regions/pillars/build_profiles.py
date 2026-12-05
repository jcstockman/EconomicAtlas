"""Composite metro profiles on the scored pillars (docs/specs/layers.md, Pillar review: method rebuilds, 2026-12-01;
docs/specs/pillar-expansion.md, rebuilt at each pillar stage).

Re-clusters the Composite view's metro profiles on all scored pillars: since 2026-12-05 twelve (Corporate Power, Talent,
Technology & Information (Innovation & Venture until stage 3), Infrastructure, Tourism, Manufacturing, Energy & Resources, Professional Services, Government &
Defense, Finance, Health Care, Universities & Research), Industrial & Energy having split in two (stage 1) and
Professional Services added (stage 2). The v1 profiles (2026-11) were clustered on the
seven original pillars, with Finance and Health only described.

  intensity   per area and pillar: (pillar points + 0.25 r0) / (1,000 x population share + 0.25), which pulls very small areas
              toward r0, the typical CBSA of 100,000+ (geometric mean of their intensities; kappa = 0.25 point, about the
              expected points of an 80,000-resident area). Until review B (2026-12-05): kappa 1 point toward the national
              mix, which flattened most areas under 100,000 onto it; its log is
              standardized per pillar (z-score across the CBSAs of 100,000+) so every pillar counts alike (before review B,
              Energy's spread gave it about 30 times Talent's weight)
  profiles    k-means, k = 8, 50 starts (k-means++), on the CBSAs of 100,000+ residents (397 of the 925 outside Puerto Rico;
              OMB July 2023 delineation); smaller CBSAs then take the nearest profile centre (their fit says how clearly).
              k = 8 is a choice, checked at each build: it must be stable when 80% of the CBSAs are resampled 20 times (mean
              adjusted Rand index 0.6 or more, the rule the subtypes use) and its silhouette within 0.02 of the best stable k
              in 6..10, or the build stops for a review of k and the names. The data do not pick k: in review B, k = 6..10
              were all stable (0.60-0.77) and their silhouettes (0.13-0.15) moved by up to 0.015 between seeds at the same
              fit; 8 keeps the named profiles apart (with 7, the tech and knowledge capitals join Command centers). A rebuild starts from the previous build's centres (centres_z) as well, and keeps that solution
              when it fits within 2% of the best random start, so borderline members do not reshuffle. Each profile's
              stability is the mean Jaccard overlap with its best match across the resamples. Before review B: k-means on
              all 925 CBSAs, unstandardized, k = 7 then 8 by judgement. Each cluster is
              named by rule, in this order: the highest Corporate Power centre is Command centers, the highest
              Universities & Research Research hubs, the highest Government & Defense Government and military, the
              highest Tourism Resort and visitor economies, the highest mean of Manufacturing and Energy & Resources
              (log centres) Energy, resource and port centers (Industrial, energy and port centers before the split);
              of the last two, the larger is Balanced and the other Branch and residential
  subtypes    k-means within each profile's CBSAs of 100,000+ (the smaller members take the nearest subtype), k = 2..4, the best silhouette among the splits that are stable when 80% of
              the members are resampled 20 times (mean adjusted Rand index 0.6 or more) with no subtype under 3
              members; none when no split is stable. Named from the pillars that set each subtype apart from its siblings
              (SUBNAME, else "<pillar>-leaning"); the largest subtype is the profile's core (REST) unless it stands well apart
  levels      metropolitan divisions, CSAs and counties take the nearest CBSA profile centre, then the nearest subtype
              centre (standardized as for the CBSAs); recl: the same method re-run at each of those levels (areas of 100,000+
              clustered, the rest assigned); not for counties since review B: county clusters (core
              counties, suburbs, rural counties) do not match the metro profiles, so their names misled (divisions with the undivided CBSAs, CSAs
              with the CBSAs outside CSAs, counties), each cluster named after the CBSA profile its centre matches
              (the assignment of clusters to profiles with the least total distance between centres)
  fit         distance to the own centre / distance to the nearest other centre (lower = clearer)
  context     growth (population change 2020-25, members combined; Census Vintage 2025), vti (median home value /
              median household income, household-weighted mean of member counties; ACS 2020-2024 B25077, B19013,
              B11001), age (median age, population-weighted mean; B01002), ealpc (expected annual natural-hazard loss
              per resident, FEMA NRI via the Climate county file)
contrasts   recomputed from the current pillars at CBSA level (2026-12-01, review step 7): intensities are the area's share of
            the pillar's points over its population share; wages are Economic Base's QCEW 2025 wage mass, logistics jobs
            Infrastructure's; the branch share is the Corporate Power ledger's; the R&D branch shares come from the
            2026-11-18 patent assignee flows and keep that table's metros
Writes composite_profiles.json next to this script (published as data/pillars/composite/profiles.json).
usage: python3 build_profiles.py --cache DIR --pillars DIR   (DIR: the published data/pillars, for Corporate Power,
       Finance, Base, Climate and the old profiles; the other pillars are read from this folder and regroup/)
"""
import argparse, collections, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pieces"))
import build_crosswalk as bx  # noqa: E402

P = ["cpi", "labor", "tech", "infrastructure", "tourism", "industrial", "energy", "professional", "public", "finance", "health", "research"]
LABEL = {"cpi": "Corporate Power", "labor": "Talent", "tech": "Technology & Information", "infrastructure": "Infrastructure",
         "tourism": "Tourism", "industrial": "Manufacturing", "energy": "Energy & Resources", "professional": "Professional Services", "public": "Government & Defense", "finance": "Finance",
         "health": "Health Care", "research": "Universities & Research"}
ORDER = ["Command centers", "Tech and knowledge hubs", "Research hubs", "Energy, resource and port centers", "Resort and visitor economies",
         "Government and military centers", "Branch and residential metros", "Balanced"]
DESC = {
    "Command centers": "Corporate Power well above the national rate, with Finance and Talent slightly above it: where large companies "
                       "are run from. The large diversified metros, so most other pillars sit near 1, and smaller headquarters towns.",
    "Research hubs": "Universities & Research far above the national rate, with Health Care and Technology & Information above it: university, "
                     "medical-school and federal-lab metros.",
    "Energy, resource and port centers": "Energy & Resources and Infrastructure about twice the national rate: extraction, farming, "
                                         "power, refining, ports and petrochemicals. Metros led by manufacturing alone sit in Balanced.",
    "Resort and visitor economies": "Tourism about twice the national rate: destinations, resorts and second-home metros.",
    "Government and military centers": "Government & Defense more than twice the national rate: federal agencies, bases and "
                                       "state capitals.",
    "Branch and residential metros": "Below the national rate in almost every pillar: places that house more people than they "
                                     "hold export functions (commuter, retirement and branch-plant metros).",
    "Tech and knowledge hubs": "Technology & Information, Professional Services and Universities & Research about twice the national "
                               "rate, with Finance above it: the tech and knowledge capitals, New York among them since review B.",
    "Balanced": "Near or below the national rate in most pillars, with Manufacturing above it: mid-sized industrial metros and many "
                "small towns.",
}
KAPPA, STARTS, CORE_POP, KS = 0.25, 50, 1e5, range(6, 11)
K_FIX = int(os.environ["PROFILE_K"]) if os.environ.get("PROFILE_K") else None   # skip the stability check
K = 8   # the k the names (ORDER, name_clusters) are written for
DELIN = "https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx"
ACS = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-{t}.dat"
EST = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv"


def kmeans(X, k, rng, starts=STARTS, w=None):
    best = None
    for _ in range(starts):
        C = X[rng.choice(len(X))][None]
        while len(C) < k:
            d = ((X[:, None] - C[None]) ** 2).sum(-1).min(1)
            C = np.vstack([C, X[rng.choice(len(X), p=d / d.sum())]])
        for _ in range(300):
            L = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
            Cn = np.array([X[L == j].mean(0) if (L == j).any() else C[j] for j in range(k)])
            if np.allclose(Cn, C):
                break
            C = Cn
        sse = ((X - C[L]) ** 2).sum()
        if best is None or sse < best[0]:
            best = (sse, L, C)
    return best


def silhouette(X, L):
    if len(set(L.tolist())) < 2:
        return 0.0
    s = np.zeros(len(X)); labs = sorted(set(L.tolist()))
    for i0 in range(0, len(X), 1000):
        Dm = np.sqrt(((X[i0:i0 + 1000, None] - X[None]) ** 2).sum(-1))
        for r in range(Dm.shape[0]):
            i = i0 + r; same = L == L[i]
            a = Dm[r, same].sum() / max(1, same.sum() - 1)
            b = min(Dm[r, L == j].mean() for j in labs if j != L[i])
            s[i] = 0.0 if same.sum() == 1 else (b - a) / max(a, b)
    return float(s.mean())


def ari(a, b):
    n = len(a); ct = collections.Counter(zip(a, b)); ca = collections.Counter(a); cb = collections.Counter(b)
    c2 = lambda x: x * (x - 1) / 2
    sij = sum(c2(v) for v in ct.values()); sa = sum(c2(v) for v in ca.values()); sb = sum(c2(v) for v in cb.values())
    e = sa * sb / c2(n) if n > 1 else 0.0; m = (sa + sb) / 2
    return 1.0 if m == e else (sij - e) / (m - e)


def nearest(X, C):
    d = np.sqrt(((X[:, None] - C[None]) ** 2).sum(-1)); o = np.sort(d, 1)
    return d.argmin(1), np.where(o[:, 1] > 0, o[:, 0] / o[:, 1], 0.0)


def name_clusters(C, L):
    """{cluster index: profile name} by the rules in the docstring."""
    col = {p: i for i, p in enumerate(P)}; left = set(range(len(C))); out = {}
    if len(C) >= 8:   # k = 8 (2026-12-05): the highest Technology & Information centre is Tech and knowledge hubs, named first
        j = max(left, key=lambda j: C[j, col["tech"]]); out[j] = "Tech and knowledge hubs"; left.discard(j)
    for nm, p in [("Command centers", "cpi"), ("Research hubs", "research"), ("Government and military centers", "public"),
                  ("Resort and visitor economies", "tourism"), ("Energy, resource and port centers", ("industrial", "energy"))]:
        ps = p if isinstance(p, tuple) else (p,)
        j = max(left, key=lambda j: sum(C[j, col[q]] for q in ps) / len(ps)); out[j] = nm; left.discard(j)
    rest = sorted(left, key=lambda j: -(L == j).sum())
    out[rest[0]], out[rest[1]] = "Balanced", "Branch and residential metros"
    return out


SUBNAME = {   # (profile, the pillar that most sets the subtype apart from its siblings): name
    ("Command centers", "tech"): "Corporate and professional capitals", ("Command centers", "research"): "Industrial and medical headquarters",
    ("Command centers", "health"): "Industrial and medical headquarters", ("Command centers", "industrial"): "Industrial and medical headquarters",
    ("Command centers", "cpi"): "Corporate and finance capitals", ("Command centers", "finance"): "Corporate and finance capitals",
    ("Command centers", "infrastructure"): "Corporate and logistics hubs", 
    ("Research hubs", "health"): "Medical and research centres", ("Research hubs", "tech"): "Research and tech metros",
    ("Research hubs", "research"): "University towns", ("Research hubs", "public"): "Research and federal-lab metros",
    ("Energy, resource and port centers", "infrastructure"): "Port and petrochemical centres",
    ("Energy, resource and port centers", "industrial"): "Manufacturing and energy centres",
    ("Energy, resource and port centers", "energy"): "Major energy producers", ("Command centers", "energy"): "Corporate and energy hubs",
    ("Research hubs", "energy"): "Research and resource towns", ("Resort and visitor economies", "energy"): "Resource and amenity towns",
    ("Government and military centers", "energy"): "Capitals and resource towns", ("Branch and residential metros", "energy"): "Farm and energy towns",
    ("Balanced", "energy"): "Farm and energy-leaning",
    ("Command centers", "professional"): "Corporate and professional capitals",
    ("Tech and knowledge hubs", "tech"): "Tech capitals", ("Tech and knowledge hubs", "research"): "Research and tech capitals",
    ("Tech and knowledge hubs", "public"): "Government and tech capitals", ("Tech and knowledge hubs", "professional"): "Knowledge-services capitals", ("Command centers", "public"): "Corporate and government hubs", ("Research hubs", "professional"): "Research and consulting metros",
    ("Government and military centers", "professional"): "Capitals and contractor hubs", ("Branch and residential metros", "professional"): "Professional suburbs",
    ("Balanced", "professional"): "Professional-services-leaning", ("Resort and visitor economies", "professional"): "Amenity metros with professional services",
    ("Energy, resource and port centers", "cpi"): "Manufacturing centres with headquarters",
    ("Resort and visitor economies", "infrastructure"): "Destination gateways", ("Resort and visitor economies", "tourism"): "Resort towns",
    ("Resort and visitor economies", "health"): "Amenity and retirement metros", ("Resort and visitor economies", "cpi"): "Amenity metros with headquarters",
    ("Government and military centers", "research"): "Capitals and research", ("Government and military centers", "public"): "Major installations",
    ("Branch and residential metros", "cpi"): "Branch and suburban metros", ("Branch and residential metros", "industrial"): "Branch-plant metros",
    ("Branch and residential metros", "health"): "Retirement and service metros",
    ("Balanced", "health"): "Regional service centres", ("Balanced", "industrial"): "Manufacturing-leaning",
    ("Balanced", "public"): "Public-sector-leaning", ("Balanced", "tourism"): "Visitor-leaning",
}

REST = {   # the subtype with no pillar clearly above its siblings: the profile's core
    "Command centers": "Corporate and finance capitals", "Tech and knowledge hubs": "Tech capitals", "Research hubs": "University metros",
    "Energy, resource and port centers": "Energy and resource centres", "Resort and visitor economies": "Coastal and amenity metros",
    "Government and military centers": "Bases and capitals", "Branch and residential metros": "Branch and suburban metros",
    "Balanced": "Near the national mix",
}
LOWER = {"Branch and residential metros": "Commuter and inland-growth metros", "Balanced": "Slightly below the national mix",
         "Government and military centers": "Smaller capitals and bases"}


def sub_names(profile, Cs, n):
    """Names and descriptions of a profile's subtypes, from the pillars that set each apart from its siblings (log centres).
    The largest subtype is the profile's core unless it stands well apart (a pillar 1.5 times its siblings' or more, in which
    it is also at or above the national rate: being near the national rate where a small sibling is low does not count, 2026-12-05)."""
    D = [Cs[q] - np.delete(Cs, q, 0).mean(0) for q in range(len(Cs))]
    core = max(range(len(Cs)), key=lambda q: n[q])
    if max((D[core][i] for i in range(len(P)) if Cs[core][i] >= 0), default=0) >= math.log(1.5):
        core = None
    out, seen = [], collections.Counter()
    for q, d in enumerate(D):
        o = np.argsort(-d); hi = [i for i in o[:2] if d[i] > 0.05 and Cs[q][i] >= 0]; lo = [i for i in o[::-1][:2] if d[i] < -0.05]
        if len(hi) == 2 and d[hi[1]] < 0.5 * d[hi[0]]:
            hi = hi[:1]
        if q == core:
            nm = REST.get(profile, "Nearer the national mix")
            ds = f"The profile's core: lower than the other subtypes in {' and '.join(LABEL[P[i]] for i in lo)}." if lo else "The profile's core."
        elif not hi:
            nm = LOWER.get(profile, "Lower-intensity members")
            ds = f"Lower than the other subtypes, most in {' and '.join(LABEL[P[i]] for i in lo)}." if lo else "Close to the other subtypes."
        else:
            nm = SUBNAME.get((profile, P[hi[0]])) or f"{LABEL[P[hi[0]]]}-leaning"
            if core is not None and nm == REST.get(profile):
                nm = f"{LABEL[P[hi[0]]]}-leaning"
            ds = "Higher " + " and ".join(f"{LABEL[P[i]]} ({math.exp(Cs[q][i]):.2f}x)" for i in hi) + " than the other subtypes"
            ds += f"; lower {' and '.join(LABEL[P[i]] for i in lo)}." if lo else "."
        seen[nm] += 1
        if seen[nm] > 1:
            nm = f"{nm}: {LABEL[P[o[1]]]}-leaning" if q != core and hi and d[o[1]] > 0.05 else f"{nm} ({seen[nm]})"
        out.append((nm, ds))
    return out


def contrasts(old, groups, pts, pop, T, pillars):
    """The Composite panel's four contrast tables, from the current pillars (2026-12-01): which metros stand out on one
    measure against another."""
    base = json.load(open(os.path.join(pillars, "base", "counties.json"))); bf = base["fields"]
    inf = json.load(open(os.path.join(pillars, "infrastructure", "counties.json"))); xf = inf["fields"]
    core = json.load(open(os.path.join(pillars, "cpi", "core.json")))
    bs = {m["c"]: m.get("bs") for m in core["metros"]}
    W = {c: r[bf.index("wages25")] or 0.0 for c, r in base["rows"].items()}; LJ = {c: r[xf.index("logjobs")] or 0.0 for c, r in inf["rows"].items()}
    TW, TL = sum(W.values()), sum(LJ.values())
    rows = {}
    for k, cs in groups.items():
        P_ = sum(pop.get(c, 0.0) for c in cs); sh = P_ / T if T else 0
        if sh <= 0:
            continue
        it = lambda p: round(sum(pts[p].get(c, 0.0) for c in cs) / 1000 / sh, 2)
        rows[k] = {"k": k, "pop": round(P_), "talent": it("labor"), "command": it("cpi"), "innov": it("tech"), "tour": it("tourism"),
                   "logi": round(sum(LJ.get(c, 0.0) for c in cs) / TL / sh, 2), "wage": round(sum(W.get(c, 0.0) for c in cs) / TW / sh, 2),
                   "branch": bs.get(k), "cp": round(sum(pts["cpi"].get(c, 0.0) for c in cs), 2)}
    def rho(xs, ys):
        def rk(v):
            o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v)
            for n_, i in enumerate(o):
                r[i] = n_
            return r
        a_, b_ = rk(xs), rk(ys); n = len(a_); ma, mb = sum(a_) / n, sum(b_) / n
        return sum((x - ma) * (y - mb) for x, y in zip(a_, b_)) / math.sqrt(sum((x - ma) ** 2 for x in a_) * sum((y - mb) ** 2 for y in b_))
    O = {c["id"]: c for c in old}; out = []
    big = [r for r in rows.values() if r["pop"] >= 250000]
    tc = sorted(big, key=lambda r: -(r["talent"] / max(r["command"], 0.05)))[:12]
    out.append({"id": "talent_command", "title": "Skilled workforce, few headquarters", "x": "talent", "y": "command", "xl": "Talent intensity (degree holders, skilled occupations, dynamism, formation)",
                "yl": "Corporate Power intensity", "note": "Metros of 250k+ whose Talent intensity (degree holders, skilled occupations, young-firm dynamism and business formation) most exceeds their Corporate Power intensity, relative to population.", "rows": tc})
    if "innov_command" in O:   # R&D branch shares from the patent assignee flows (2026-11-18); the other figures current
        ic = dict(O["innov_command"]); ic["rows"] = [{**rows.get(r["k"], {}), "rbs": r.get("rbs"), "icr": r.get("icr")} for r in ic["rows"] if r["k"] in rows]
        ic["note"] = ic["note"].rstrip(".") + ". R&D branch shares from the 2026-11-18 patent flows; the other figures current."
        for kk in ("title", "xl", "yl", "note"):   # Innovation & Venture was dissolved (2026-12-05): the intensity is Technology & Information's
            if isinstance(ic.get(kk), str):
                ic[kk] = ic[kk].replace("Innovation & Venture", "Technology & Information").replace("Innovation intensity", "Technology & Information intensity")
        out.append(ic)
    bl = [r for r in rows.values() if r["cp"] >= 2 and r["branch"] is not None]
    out.append({"id": "branch_logistics", "title": "Run from elsewhere, and logistics", "x": "branch", "y": "logi", "xl": "CPI branch share (run from elsewhere)", "yl": "Logistics workforce intensity",
                "note": f"Metros with 2+ Corporate Power points and the highest share of it run from elsewhere, with their logistics-jobs intensity. Across those {len(bl)} metros, branch share and logistics intensity rank-correlate at ρ = {rho([r['branch'] for r in bl], [r['logi'] for r in bl]):.2f}.",
                "rows": sorted(bl, key=lambda r: -r["branch"])[:12]})
    tw = [r for r in rows.values() if r["pop"] >= 100000 and r["wage"] > 0]
    out.append({"id": "tour_wage", "title": "Visitors against the local payroll", "x": "tour", "y": "wage", "xl": "Tourism intensity", "yl": "Wage-mass intensity",
                "note": "Metros of 100k+ with the highest Tourism intensity relative to wage-mass intensity (Economic Base, QCEW 2025 wages): where visitors weigh most against the local payroll.",
                "rows": sorted(tw, key=lambda r: -(r["tour"] / r["wage"]))[:12]})
    for c in out:
        if c["id"] in O and O[c["id"]].get("title"):
            c["title"] = O[c["id"]]["title"]
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    import openpyxl
    rows = list(openpyxl.load_workbook(bx.fetch(DELIN), read_only=True).active.iter_rows(values_only=True))
    hi = [i for i, r in enumerate(rows) if r and r[0] == "CBSA Code"][0]
    D = [dict(zip(rows[hi], r)) for r in rows[hi + 1:] if r and r[0] and str(r[0]).isdigit()]
    D = [d for d in D if d["FIPS State Code"] != "72"]
    cbsa = {d["FIPS State Code"] + d["FIPS County Code"]: d["CBSA Code"] for d in D}
    div = {d["FIPS State Code"] + d["FIPS County Code"]: d["Metropolitan Division Code"] for d in D if d["Metropolitan Division Code"]}
    csa = {d["FIPS State Code"] + d["FIPS County Code"]: d["CSA Code"] for d in D if d["CSA Code"]}
    src = {p: os.path.join(HERE, "regroup", f"{p}_counties.json") for p in ("labor", "infrastructure", "industrial", "energy", "public", "health")}
    src |= {"cpi": os.path.join(a.pillars, "cpi", "counties.json"), "finance": os.path.join(a.pillars, "finance", "counties.json"),
            "research": os.path.join(HERE, "research_counties.json"), "tourism": os.path.join(HERE, "tourism_counties.json"),
            "professional": os.path.join(HERE, "professional_counties.json"), "tech": os.path.join(HERE, "tech_counties.json")}
    pts = {p: {c: r[0] for c, r in json.load(open(src[p]))["rows"].items()} for p in P}
    base = json.load(open(os.path.join(a.pillars, "base", "counties.json"))); BF = base["fields"].index("pop")
    pop = {c: r[BF] for c, r in base["rows"].items()}
    counties = sorted(pop); T = sum(pop.values())
    for p in P:
        print(f"  {p}: {sum(pts[p].values()):.1f} points")

    # context, per county
    def acs(t, col):
        out = {}
        with open(bx.fetch(ACS.format(t=t), f"acsdt5y2024-{t}.dat"), encoding="latin-1") as fh:
            h = fh.readline().rstrip("\n").split("|"); i = h.index(col)
            for line in fh:
                x = line.rstrip("\n").split("|")
                if x[0].startswith("0500000US"):
                    try:
                        out[x[0][9:]] = float(x[i])
                    except ValueError:
                        pass
        return out
    inc, val, age, hh = acs("b19013", "B19013_E001"), acs("b25077", "B25077_E001"), acs("b01002", "B01002_E001"), acs("b11001", "B11001_E001")
    import csv
    p20, p25 = {}, {}
    with open(bx.fetch(EST), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            if r["SUMLEV"] == "050":
                p20[r["STATE"] + r["COUNTY"]] = float(r["ESTIMATESBASE2020"]); p25[r["STATE"] + r["COUNTY"]] = float(r["POPESTIMATE2025"])
    clim = json.load(open(os.path.join(a.pillars, "climate", "counties.json"))); CE = clim["fields"].index("eal")
    eal = {c: r[CE] for c, r in clim["rows"].items()}

    def context(members):
        cs = [c for c in members if c in pop]
        g20, g25 = sum(p20.get(c, 0) for c in cs), sum(p25.get(c, 0) for c in cs)
        vw = [(val[c] / inc[c], hh.get(c, 0)) for c in cs if c in val and c in inc and inc[c] > 0]
        aw = [(age[c], pop[c]) for c in cs if c in age]
        sp = sum(pop[c] for c in cs)
        return {"growth": round(g25 / g20 - 1, 4) if g20 else None,
                "vti": round(sum(v * w for v, w in vw) / sum(w for _, w in vw), 2) if vw and sum(w for _, w in vw) else None,
                "age": round(sum(v * w for v, w in aw) / sum(w for _, w in aw), 1) if aw else None,
                "ealpc": round(sum(eal.get(c, 0) for c in cs) / sp) if sp else None}

    # areas at each level: {key: [counties]}
    def group(of):
        g = collections.defaultdict(list)
        for c in counties:
            if c in of:
                g[of[c]].append(c)
        return dict(g)
    G = {"cbsa": group(cbsa), "div": group(div), "csa": group(csa), "county": {c: [c] for c in counties}}
    # recl levels: divisions + undivided CBSAs; CSAs + CBSAs outside CSAs
    divided = {cbsa[c] for c in div}; in_csa = {cbsa[c] for c in csa}
    R = {"div": G["div"] | {k: v for k, v in G["cbsa"].items() if k not in divided},
         "csa": G["csa"] | {k: v for k, v in G["cbsa"].items() if k not in in_csa}, "county": G["county"]}

    R0 = np.ones(len(P))   # the intensity small areas are pulled toward (set below: the typical CBSA of 100,000+)

    def X_of(groups):
        keys = sorted(groups)
        X = np.array([[math.log((sum(pts[p].get(c, 0.0) for c in groups[g]) + KAPPA * R0[j]) / (1000 * sum(pop[c] for c in groups[g]) / T + KAPPA))
                       for j, p in enumerate(P)] for g in keys])
        return keys, X, np.array([sum(pop[c] for c in groups[g]) for g in keys])

    rng = np.random.default_rng(20261201)
    old = json.load(open(os.path.join(a.pillars, "composite", "profiles.json")))
    # standardization (review B, 2026-12-05): per pillar, across the CBSAs of 100,000+
    _, Xc, Wc = X_of(G["cbsa"]); R0 = np.exp(Xc[Wc >= CORE_POP].mean(0))   # first pass: the typical 100k+ CBSA's intensity per pillar
    _, Xc, Wc = X_of(G["cbsa"]); MU, SD = Xc[Wc >= CORE_POP].mean(0), Xc[Wc >= CORE_POP].std(0)
    zs = lambda X: (X - MU) / SD

    def boot(Z, k, L, starts=10):
        """mean ARI of refits on 80% resamples, and per cluster the mean Jaccard overlap with its best match"""
        aris, jac = [], np.zeros(k)
        for _ in range(20):
            s = rng.choice(len(Z), int(0.8 * len(Z)), replace=False)
            _, Lb, Cb = kmeans(Z[s], k, rng, starts=starts); Lb = nearest(Z[s], Cb)[0]
            aris.append(ari(L[s].tolist(), Lb.tolist()))
            for j in range(k):
                A = set(np.where(L[s] == j)[0].tolist())
                jac[j] += max((len(A & set(np.where(Lb == q)[0].tolist())) / max(1, len(A | set(np.where(Lb == q)[0].tolist()))) for q in range(k)), default=0) / 20
        return float(np.mean(aris)), jac

    def choose_k(Z):
        tab = []
        for k in KS:
            _, L, _ = kmeans(Z, k, rng, starts=30); st, _ = boot(Z, k, L)
            tab.append((k, st, silhouette(Z, L)))
        ok = [t for t in tab if t[1] >= 0.6]
        print("  k: " + ", ".join(f"{k} (stability {st:.2f}, silhouette {sl:.3f})" for k, st, sl in tab))
        top = max((t[2] for t in ok), default=0.0)   # silhouettes within 0.02 of the best are a tie (run-to-run spread)
        return [t[0] for t in ok if t[2] >= top - 0.02], tab

    def anchored(Z, C0):
        """Lloyd's iterations from the previous build's centres"""
        C = C0.copy()
        for _ in range(300):
            L = ((Z[:, None] - C[None]) ** 2).sum(-1).argmin(1)
            Cn = np.array([Z[L == j].mean(0) if (L == j).any() else C[j] for j in range(len(C))])
            if np.allclose(Cn, C):
                break
            C = Cn
        return ((Z - C[L]) ** 2).sum(), L, C

    def cluster(groups, label, ref=None):
        keys, X, W = X_of(groups); Z = zs(X); core = np.where(W >= CORE_POP)[0]; Zc = Z[core]
        info = {}
        if ref is None:
            fine, tab = ([K], None) if K_FIX else choose_k(Zc); info["k_table"] = tab
            if K not in fine:
                sys.exit(f"build_profiles: k = {K} is no longer stable, or fits clearly worse than the stable k (acceptable: {fine}); "
                         "review k and the profile names (PROFILE_K=8 skips this check)")
        sse, L, C = kmeans(Zc, K, rng)
        if ref is None and old.get("centres_z") and old.get("pillars") == P and len(old["centres_z"]) == K:
            C0 = (np.array(old["centres_z"]) * np.array(old["sd"]) + np.array(old["mu"]) - MU) / SD   # previous centres, restandardized
            sa, La, Ca = anchored(Zc, C0)
            info["anchored"] = bool(sa <= 1.02 * sse)
            if info["anchored"]:
                sse, L, C = sa, La, Ca
        if ref is None:   # named on log-intensity centres (the docstring's rules), not the standardized ones
            names = name_clusters(np.array([X[core][L == j].mean(0) for j in range(K)]), L)
        else:   # re-clustered levels: each cluster takes the CBSA profile whose centre it best matches (least total distance)
            import itertools
            dd = np.sqrt(((C[:, None] - ref[None]) ** 2).sum(-1))
            perm = min(itertools.permutations(range(K)), key=lambda q: sum(dd[j, q[j]] for j in range(K)))
            names = {j: ORDER[perm[j]] for j in range(K)}
        idx = {names[j]: ORDER.index(names[j]) for j in range(K)}
        C2 = np.zeros_like(C)
        for j in range(K):
            C2[idx[names[j]]] = C[j]
        C = C2; Lc = nearest(Zc, C)[0]; L, fit = nearest(Z, C)
        sil = silhouette(Zc, Lc); r2 = 1 - ((Zc - C[Lc]) ** 2).sum() / ((Zc - Zc.mean(0)) ** 2).sum()
        jac = boot(Zc, K, Lc)[1] if ref is None else None
        profiles, sub_of = [], np.zeros(len(keys), int)
        for j, nm in enumerate(ORDER):
            m = np.where(L == j)[0]; mc = core[Lc == j]
            pr = {"name": nm, "desc": DESC[nm], "n": int(len(m)), "n_core": int(len(mc)), "pop": int(W[m].sum()),
                  "centroid": {p: round(math.exp(v), 2) for p, v in zip(P, X[mc].mean(0))} if len(mc) else {},
                  "examples": [keys[i] for i in sorted(m, key=lambda i: -W[i])[:8]],
                  "context": context([c for i in m for c in groups[keys[i]]])}
            if jac is not None:
                pr["stability"] = round(float(jac[j]), 2)
            # subtypes, on the profile's areas of 100,000+; the smaller members take the nearest subtype
            best = None
            if len(mc) >= 8:
                Zm = Z[mc]
                for ks in (2, 3, 4):
                    if len(mc) < 3 * ks:
                        continue
                    _, Ls, Cs = kmeans(Zm, ks, rng, starts=20)
                    if min(collections.Counter(Ls.tolist()).values()) < 3:
                        continue
                    aris = []
                    for _ in range(20):
                        s_ = rng.choice(len(mc), int(0.8 * len(mc)), replace=False)
                        _, Lb, Cb = kmeans(Zm[s_], ks, rng, starts=5)
                        aris.append(ari(Ls[s_].tolist(), nearest(Zm[s_], Cb)[0].tolist()))
                    if os.environ.get("PROFILE_DEBUG"):
                        print(f"    {label} {nm} k={ks}: stability {np.mean(aris):.2f}, sizes {sorted(collections.Counter(Ls.tolist()).values())}")
                    if np.mean(aris) < 0.6:
                        continue
                    sl = silhouette(Zm, Ls)
                    if best is None or sl > best[0]:
                        best = (sl, Ls, Cs, float(np.mean(aris)))
            if best:
                sl, Ls, Cs, st = best
                Lall = nearest(Z[m], Cs)[0]
                order = np.argsort([-W[m][Lall == q].sum() for q in range(len(Cs))]); remap = {int(q): r for r, q in enumerate(order)}
                Cs = Cs[order]; Ls = np.array([remap[int(q)] for q in Ls]); Lall = np.array([remap[int(q)] for q in Lall])
                Xs = np.array([X[mc][Ls == q].mean(0) for q in range(len(Cs))])   # log intensity centres, for names and display
                pr["sub_silhouette"] = round(sl, 3); pr["sub_stability"] = round(st, 3); pr["subtypes"] = []
                SN = sub_names(nm, Xs, [int((Ls == q).sum()) for q in range(len(Cs))])
                for q in range(len(Cs)):
                    mm = m[Lall == q]; snm, sds = SN[q]
                    pr["subtypes"].append({"name": snm, "desc": sds, "n": int(len(mm)), "n_core": int((Ls == q).sum()), "pop": int(W[mm].sum()),
                                           "centroid": {p: round(math.exp(v), 2) for p, v in zip(P, Xs[q])},
                                           "examples": [keys[i] for i in sorted(mm, key=lambda i: -W[i])[:8]],
                                           "context": context([c for i in mm for c in groups[keys[i]]])})
                    sub_of[mm] = q
                pr["_C"] = Cs
            profiles.append(pr)
        print(f"  {label}: {len(keys)} areas ({len(core)} of 100k+ clustered), silhouette {sil:.3f}, R2 {r2:.3f}{'; anchored' if info.get('anchored') else ''}; " +
              ", ".join(f"{p['name'].split(',')[0].split(' ')[0]} {p['n']} ({len(p.get('subtypes', []))})" for p in profiles))
        return {"keys": keys, "X": X, "Z": Z, "W": W, "L": L, "fit": fit, "C": C, "sub": sub_of, "profiles": profiles, "sil": sil, "r2": r2,
                "core": core, "Lc": Lc, "info": info}

    def rows_for(res, full=True):
        out = {}
        for i, k in enumerate(res["keys"]):
            r = [int(res["L"][i]), round(float(res["fit"][i]), 2)]
            if full:
                r += [round(math.exp(v), 3) for v in res["X"][i]]
            out[k] = r + [int(res["sub"][i])]
        return out

    def assign(res, groups, full=True):
        keys, X, W = X_of(groups); Z = zs(X); L, fit = nearest(Z, res["C"]); out = {}
        for i, k in enumerate(keys):
            pr = res["profiles"][L[i]]; s = int(nearest(Z[i:i + 1], pr["_C"])[0][0]) if "_C" in pr else 0
            r = [int(L[i]), round(float(fit[i]), 2)] + ([round(math.exp(v), 3) for v in X[i]] if full else [])
            out[k] = r + [s]
        return out

    print("Composite profiles")
    cb = cluster(G["cbsa"], "cbsa")
    recl = {}
    for lv in ("div", "csa"):   # not counties (review B): county clusters (core counties, suburbs, rural) do not match the metro
        rr = cluster(R[lv], f"recl {lv}", ref=cb["C"])     # profiles, so the names would mislead ("Resort" at Tourism 0.58x)
        recl[lv] = {"units": len(rr["keys"]), "silhouette": round(rr["sil"], 3), "profiles": rr["profiles"], "rows": rows_for(rr, lv != "county")}

    # correlations across CBSAs (Spearman)
    def rank(v):
        o = np.argsort(v); r = np.empty(len(v)); r[o] = np.arange(len(v)); return r
    keys, X, W = cb["keys"], cb["X"], cb["W"]
    Zc, Wc_ = cb["Z"][cb["core"]], W[cb["core"]]
    ptsm = np.array([[sum(pts[p].get(c, 0.0) for c in G["cbsa"][g]) for p in P] for g in keys])
    def spear(M):
        Rk = np.column_stack([rank(M[:, j]) for j in range(M.shape[1])]); return np.round(np.corrcoef(Rk.T), 3).tolist()
    corr_points = {"cols": P + ["population"], "m": spear(np.column_stack([ptsm, W]))}
    corr_int = {"cols": P + ["population"], "m": spear(np.column_stack([X, W]))}
    # variance explained by six population-size groups, for comparison
    cuts = [0, 50_000, 100_000, 250_000, 500_000, 1_000_000]
    grp = np.array([max(i for i, lo in enumerate(cuts) if w >= lo) for w in Wc_]); gs = sorted(set(grp.tolist()))
    Cg = {g: Zc[grp == g].mean(0) for g in gs}
    r2g = 1 - sum(((Zc[i] - Cg[grp[i]]) ** 2).sum() for i in range(len(Zc))) / ((Zc - Zc.mean(0)) ** 2).sum()   # same standardized space, same areas
    for pr in [p for v in recl.values() for p in v["profiles"]]:
        pr.pop("_C", None)
    out = {"version": "3.0",
           "method": f"k-means (k = {K}, {STARTS} starts) on the {len(cb['core'])} CBSAs of 100,000+ residents over all {len(P)} scored pillars, "
                     "each pillar's log shrunk intensity standardized (z-score across those CBSAs) so every pillar counts alike: "
                     f"(pillar points + {KAPPA} r0) / (1,000 × population share + {KAPPA}), κ = {KAPPA} point, r0 the typical 100k+ CBSA's intensity (so very small areas are pulled toward the typical metro, not the national mix). The {len(keys) - len(cb['core'])} smaller CBSAs take the nearest profile "
                     "centre. k = 8 is a choice checked at each build: stable under resampling (mean adjusted Rand index 0.6+) and within 0.02 silhouette of the best stable k in 6..10 (the data do not pick k: those differences are within the run-to-run spread; see k_table). "
                     "Clusters are named by rule (highest Technology & Information centre = Tech and knowledge hubs, then highest Corporate Power = Command centers, and so on).",
           "pillars": P, "pillar_labels": {p: LABEL[p] for p in P}, "kappa": KAPPA, "k": K, "core_min_pop": int(CORE_POP),
           "k_table": [{"k": k, "stability": round(st, 3), "silhouette": round(sl, 3)} for k, st, sl in (cb["info"].get("k_table") or [])],
           "anchored": bool(cb["info"].get("anchored", False)),
           "r0": [round(float(v), 6) for v in R0], "mu": [round(float(v), 6) for v in MU], "sd": [round(float(v), 6) for v in SD], "centres_z": [[round(float(v), 6) for v in c] for c in cb["C"]],
           "silhouette": round(cb["sil"], 3), "r2_profiles": round(cb["r2"], 3), "r2_population_groups": round(float(r2g), 3),
           "profiles": [{k2: v for k2, v in p.items()} for p in cb["profiles"]],
           "cbsa": rows_for(cb), "cbsa_fields": ["profile index", "fit (distance to own centre ÷ next centre; lower = clearer)"]
           + [f"shrunk intensity: {LABEL[p]}" for p in P] + ["subtype index (within profile)"]}
    cbC = cb
    # nearest CBSA profile and subtype (standardized centres kept from the clustering)
    out["div"] = assign(cbC, G["div"]); out["csa"] = assign(cbC, G["csa"]); out["county"] = assign(cbC, G["county"], full=False)
    for pr in cbC["profiles"]:
        pr.pop("_C", None)
    out["profiles"] = cbC["profiles"]
    out["recl"] = recl
    out["levels_note"] = ("Divisions, CSAs and counties are assigned to the nearest CBSA profile centre, then the nearest subtype centre, on "
                          "the same standardized shrunk intensities; undivided CBSAs and CBSAs outside CSAs keep their CBSA profile. Re-clustered "
                          "levels cluster their areas of 100,000+ and assign the rest.")
    out["corr_points"] = corr_points; out["corr_intensity"] = corr_int
    out["contrasts"] = contrasts(old.get("contrasts", []), G["cbsa"], pts, pop, T, a.pillars)
    out["pillars_desc"] = []
    out["refreshed"] = ("2026-12-05 (review B, version 3.0): pillars standardized, the CBSAs of 100,000+ clustered and the smaller ones "
                        "assigned, κ 0.25 point, k by stability, rebuilds anchored on the previous centres; also after review B's pillar "
                        "fixes (Health Care and Professional Services excess per metro, Talent skilled occupations by residence, Government "
                        "contracts less 31-33/51/54, Finance without bank headquarters). "
                        "2026-12-05: re-clustered with Technology & Information in place of Innovation & Venture, whose parts moved to "
                        "Health Care, Manufacturing, Energy & Resources, Talent and Finance (stage 3). "
                        "2026-12-05: re-clustered on twelve pillars with Professional Services (stage 2). "
                        "2026-12-05: re-clustered on eleven pillars after Industrial & Energy split into Manufacturing and Energy & "
                        "Resources (docs/specs/pillar-expansion.md, stage 1). "
                        "2026-12-01: re-clustered on all ten pillars after the pillar review's method rebuilds (Universities & Research "
                        "dollar parity, Health Care regional stays, Infrastructure transit and port complexes, Tourism outdoor and excess), and again "
                        "after the data fixes of step 5 (Finance headquarters, Health benchmark and catchment, refining, state schools and federal hospitals). "
                        "The contrasts are recomputed from the current pillars (R&D branch shares from the 2026-11-18 patent flows).")
    out["context_fields"] = old.get("context_fields")
    out["fit_note"] = ("Profile fit = distance to own profile centre ÷ distance to the nearest other centre, on standardized log shrunk "
                       "intensity (at most 1, since every area takes its nearest centre; above 0.85 is borderline).")
    json.dump(out, open(os.path.join(HERE, "composite_profiles.json"), "w"), separators=(",", ":"), ensure_ascii=False)
    onames = [x["name"] for x in old["profiles"]]; nnames = [x["name"] for x in out["profiles"]]
    moved = sum(1 for k, r in out["cbsa"].items() if k in old["cbsa"] and onames[old["cbsa"][k][0]] != nnames[r[0]])
    print(f"composite_profiles.json: {len(out['cbsa'])} CBSAs, silhouette {out['silhouette']}, R2 {out['r2_profiles']} "
          f"(population groups {out['r2_population_groups']}); {moved} CBSAs changed profile name from the previous build")


if __name__ == "__main__":
    main()
