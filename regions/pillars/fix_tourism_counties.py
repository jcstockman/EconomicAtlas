"""Corrections to the published Tourism county file (data/pillars/tourism/counties.json, v1.0 -> v1.0.1, 2026-11-30).

The v1 county file placed some major-league venues in the wrong county. Found while placing venues in subareas
(docs/specs/layers.md, Pillars on atlas units, Tourism), each correction moves the venue's seats offered per season
(capacity x home games) to the county the venue is in, and moves the matching culture points with them: the seats half
of Culture and sports is seats x 1000 x weight(cult) x 0.5 / national seats, so p_cult and pts change by the same amount
in both counties, and the national total stays at 1,000 points.
  Marin -> San Francisco  Oracle Park (Giants, 41,915 x 81) and Chase Center (Warriors, 18,064 x 41): the county file
                          has all 4,088,435 seats in Marin and none in San Francisco
  Essex -> Hudson         Sports Illustrated Stadium, Harrison (Red Bulls, 25,000 x 17 = 425,000): counted in Essex with
                          the Prudential Center (16,514 x 41 = 677,074), which is in Newark
  Kings -> New York       Madison Square Garden (Knicks, 19,812 x 41 = 812,292): counted in Brooklyn with the Barclays
                          Center; the Rangers' games at the Garden were already in New York County
Reads the original as counties_v1.json next to the published file (copied there on the first run), writes the corrected
counties.json there and tourism_counties.json next to this script.
usage: python3 fix_tourism_counties.py --pillars DIR
"""
import argparse, json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MOVES = [  # (from county, to county, seats, what)
    ("06041", "06075", None, "Oracle Park and Chase Center, San Francisco (all of Marin's seats)"),
    ("34013", "34017", 425_000, "Sports Illustrated Stadium (New York Red Bulls), Harrison"),
    ("36047", "36061", 812_292, "Madison Square Garden (Knicks, 19,812 x 41), Manhattan"),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); a = ap.parse_args()
    d = os.path.join(a.pillars, "tourism"); pub, orig = os.path.join(d, "counties.json"), os.path.join(d, "counties_v1.json")
    if not os.path.exists(orig):
        if "corrections" in json.load(open(pub)):
            raise SystemExit("counties.json is already corrected and counties_v1.json is missing")
        shutil.copyfile(pub, orig)
    t = json.load(open(orig)); F = {f: i for i, f in enumerate(t["fields"])}
    seat_pt = 1000 * t["weights"]["cult"] * 0.5 / t["totals"]["seats"]
    log = []
    for src, dst, seats, what in MOVES:
        s, r = t["rows"][src], t["rows"][dst]
        n = s[F["seats"]] if seats is None else seats
        assert 0 < n <= s[F["seats"]], (src, n)
        p = n * seat_pt
        for row, sign in ((s, -1), (r, 1)):
            row[F["seats"]] += sign * n
            row[F["p_cult"]] = round(row[F["p_cult"]] + sign * p, 5)
            row[F["pts"]] = round(row[F["pts"]] + sign * p, 5)
        log.append({"from": src, "to": dst, "seats": n, "points": round(p, 5), "what": what})
    t["version"] = "1.0.1"
    t["corrections"] = log
    total = sum(v[F["pts"]] for v in t["rows"].values())
    assert abs(total - 1000) < 1e-3, total
    for out in (pub, os.path.join(HERE, "tourism_counties.json")):
        json.dump(t, open(out, "w"), separators=(",", ":"))
    for m in log:
        print(f"{m['from']} -> {m['to']}: {m['seats']:,} seats, {m['points']:.3f} points ({m['what']})")
    print(f"national points {total:.5f}")


if __name__ == "__main__":
    main()
