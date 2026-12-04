"""Check of build_indicators.median_from in the open top bracket against medians the Census Bureau publishes (2026-12-04).

ACS 2020-2024 brackets (B19001 household income, top $200,000+; B25075 home value, top $2,000,000+) plus the aggregates
(B19025, B25079) give each area's median by median_from; the published medians (B19013, B25077, computed from microdata)
are the benchmark. Only areas whose median falls in the open bracket are tested:
  income     tracts with a published median of $200,000-250,000 (above that the Census Bureau publishes "250,001"), and
             places, which were not used to fit the weight OPEN_W; and the share of "250,001+" tracts estimated above $250,000
  income     the top bracket moved down to $150,000 (merging 150-200k with 200k+), tracts published at $150,000-200,000
  home value the top bracket moved down to $1,500,000 (no published medians lie above $2,000,000), tracts published at
             $1.5-2.0M; and the share of "2,000,001+" tracts estimated above $2,000,000
and, for the top-coded areas, the highest estimate (the tail floor ALPHA_MIN keeps these from running away)
Linear interpolation (the old method, which stops at the bracket edge) is shown for comparison.
usage: python3 check_open_medians.py --cache DIR
"""
import argparse, os, statistics as st, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_indicators as bi  # noqa: E402


def load(cache, t, pre):
    out = {}
    with open(os.path.join(cache, f"acsdt5y2024-{t}.dat"), encoding="latin-1") as fh:
        h = fh.readline().rstrip("\n").split("|"); E = [i for i, c in enumerate(h) if "_E" in c]
        for ln in fh:
            r = ln.rstrip("\n").split("|")
            if r[0].startswith(pre):
                try:
                    out[r[0]] = [float(r[i]) if r[i] not in ("", "null") else None for i in E]
                except ValueError:
                    pass
    return out


def _lin(c, e):
    tot, cum = sum(c), 0.0
    for i, n in enumerate(c):
        if cum + n >= tot / 2 and n:
            return e[i] if e[i + 1] is None else e[i] + (tot / 2 - cum) / n * (e[i + 1] - e[i])
        cum += n


def report(lab, pairs):
    e = [100 * (x - y) / y for x, y in pairs if x]
    print(f"  {lab:44s} n={len(e):5d}  bias {st.median(e):+5.1f}%  median |error| {st.median(abs(v) for v in e):4.1f}%"
          f"  90th pct |error| {sorted(abs(v) for v in e)[int(0.9 * len(e))]:5.1f}%")


def run(cache, tb, ta, tm, edges, w, pre, lo, hi, merge, min_n=50):
    b, a, m = load(cache, tb, pre), load(cache, ta, pre), load(cache, tm, pre)
    rows, top = [], []
    E = edges[:-2] + [None] if merge else edges
    for g, c in b.items():
        if None in c or g not in m or m[g][0] is None or g not in a:
            continue
        c = c[1:]; tot = sum(c)
        if tot < min_n:
            continue
        cc = c[:-2] + [c[-2] + c[-1]] if merge else c
        if cc[-1] <= tot / 2:
            continue
        pub = m[g][0]
        if lo <= pub <= hi:
            rows.append((bi.median_from(cc, E, a[g][0], w), _lin(cc, E), pub))
        elif pub > hi and not merge:
            top.append(bi.median_from(cc, E, a[g][0], w))
    return rows, top


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); c = ap.parse_args().cache
    I, V = bi.INC_EDGES, bi.VAL_EDGES
    for pre, lab in (("1400000US", "tracts"), ("1600000US", "places (not used to fit)")):
        rows, top = run(c, "b19001", "b19025", "b19013", I, bi.OPEN_W["inc"], pre, 200e3, 250e3, False, 50 if pre.startswith("14") else 100)
        print(f"household income, {lab}, published median $200,000-250,000:")
        report("open-bracket method", [(r[0], r[2]) for r in rows]); report("linear (old: stops at $200,000)", [(r[1], r[2]) for r in rows])
        print(f"  published 250,001+: estimated at or above $250,000 in {sum(1 for x in top if x >= 250e3)} of {len(top)}; highest estimate ${max(top):,.0f}")
    rows, _ = run(c, "b19001", "b19025", "b19013", I, bi.OPEN_W["inc"], "1400000US", 150e3, 200e3, True)
    print("household income, tracts, top bracket moved to $150,000, published $150,000-200,000:")
    report("open-bracket method", [(r[0], r[2]) for r in rows]); report("linear (old)", [(r[1], r[2]) for r in rows])
    rows, _ = run(c, "b25075", "b25079", "b25077", V, bi.OPEN_W["val"], "1400000US", 1.5e6, 2e6, True)
    print("home value, tracts, top bracket moved to $1,500,000, published $1.5-2.0M:")
    report("open-bracket method", [(r[0], r[2]) for r in rows]); report("linear (old)", [(r[1], r[2]) for r in rows])
    _, top = run(c, "b25075", "b25079", "b25077", V, bi.OPEN_W["val"], "1400000US", 0, 2e6, False)
    print(f"  home value published 2,000,001+: estimated above $2,000,000 in {sum(1 for x in top if x >= 2e6)} of {len(top)}; highest estimate ${max(top):,.0f}")


if __name__ == "__main__":
    main()
