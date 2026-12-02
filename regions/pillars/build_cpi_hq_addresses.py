"""Corporate Power headquarters addresses from SEC EDGAR (docs/specs/layers.md, Pillar review follow-up, 2026-12-01).

Three quarters of the Corporate Power ledger's sites sit on shared city points. For companies that file with the SEC, the
business address on EDGAR is the headquarters address. This script:
  1. matches the ledger's companies to SEC filers by name (www.sec.gov/files/company_tickers.json: exact match on a
     normalized name, then a unique filer sharing its first two words whose name extends it, or the reverse), for companies with a US headquarters site (roles H, C);
  2. reads each matched filer's business address from EDGAR (the company page's Atom feed);
  3. geocodes the addresses with the Census Bureau's batch geocoder (Public_AR_Current).
Writes cpi_hq_addresses.csv next to this script: ledger company id and name, CIK and SEC name, the address, and its
coordinates when the geocoder matched it. build_cpi_units.py moves a company's headquarters sites to those coordinates
when they lie within 60 km of the ledger's headquarters point (so a registered address in another state is not used).
SEC asks automated clients to name a contact in the User-Agent: the script reads it from the SEC_CONTACT environment
variable or the file ~/.sec_contact (the build never stores it). EDGAR answers and the geocoder's results are cached.
usage: python3 build_cpi_hq_addresses.py --cache DIR --pillars DIR   (DIR: the atlas's data/pillars, for cpi/core.json)
"""
import argparse, csv, io, json, os, re, sys, time, urllib.parse, urllib.request, uuid
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pieces"))
import build_crosswalk as bx  # noqa: E402

TICKERS = "https://www.sec.gov/files/company_tickers.json"
ATOM = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=10-K&dateb=&owner=include&count=10&output=atom"
GEOCODER = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"
DROP = r"\b(the|inc|incorporated|corp|corporation|co|company|companies|ltd|limited|llc|lp|plc|holdings?|group|n\.?v|s\.?a|ag|se|de|del|/de/|/md/|/new/)\b"


def contact():
    c = os.environ.get("SEC_CONTACT", "").strip()
    if not c:
        p = os.path.expanduser("~/.sec_contact")
        c = open(p).read().strip() if os.path.exists(p) else ""
    if not c:
        raise SystemExit("set SEC_CONTACT (or write ~/.sec_contact) to the contact SEC should see in the User-Agent")
    return c


def norm(s):
    s = s.lower().replace("&", " and ").replace("'", "")
    s = re.sub(r"[.,/()\-]", " ", s)
    s = re.sub(DROP, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def sec_get(url, ua, cache_name):
    p = os.path.join(bx.CACHE, cache_name)
    if os.path.exists(p):
        return open(p, "rb").read()
    for t in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "identity"}), timeout=60) as r:
                b = r.read(); break
        except Exception as e:
            if t == 4:
                raise
            time.sleep(3 * (t + 1))
    open(p, "wb").write(b); time.sleep(0.15)   # SEC: at most 10 requests a second
    return b


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    ua = "EconomicAtlas-build/1.0 " + contact()
    core = json.load(open(os.path.join(a.pillars, "cpi", "core.json")))
    hq_cos = {l[0] for l in core["locs"] if l[1] in ("H", "C")}
    cos = [c for c in core["companies"] if c["id"] in hq_cos]
    tick = json.loads(sec_get(TICKERS, ua, "sec_company_tickers.json"))
    by_norm, by_first = {}, {}
    for v in tick.values():
        n = norm(v["title"]); by_norm.setdefault(n, v)
        k = " ".join(n.split()[:2]); by_first.setdefault(k, []).append(v)
    match = {}
    for c in cos:
        n = norm(c["n"])
        v = by_norm.get(n)
        if not v:
            cand = {x["cik_str"]: x for x in by_first.get(" ".join(n.split()[:2]), [])}
            if len(cand) == 1 and len(n.split()) >= 2:   # one filer shares the first two words, and one name extends the other
                x = next(iter(cand.values())); m = norm(x["title"])
                if m.startswith(n) or n.startswith(m):
                    v = x
        if v:
            match[c["id"]] = v
    print(f"ledger companies with a US headquarters: {len(cos):,}; matched to SEC filers: {len(match):,}")
    from concurrent.futures import ThreadPoolExecutor   # eight at a time: EDGAR answers take seconds, so this stays under SEC's 10 a second
    def pre(v):
        cik = str(v["cik_str"]).zfill(10)
        try:
            sec_get(ATOM.format(cik=cik), ua, f"sec_edgar_atom_{cik}.xml")
        except Exception:
            pass
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(pre, match.values()))
    rows = []
    for n, (cid, v) in enumerate(sorted(match.items())):
        cik = str(v["cik_str"]).zfill(10)
        try:
            x = ET.fromstring(sec_get(ATOM.format(cik=cik), ua, f"sec_edgar_atom_{cik}.xml"))
        except Exception as e:
            print("  no feed", cik, e); continue
        ns = {"a": "http://www.w3.org/2005/Atom"}
        addr = None
        for ad in x.iter("{http://www.w3.org/2005/Atom}address"):
            if ad.get("type") == "business":
                g = lambda t: (ad.findtext("a:" + t, default="", namespaces=ns) or "").strip()
                addr = (g("street1"), g("street2"), g("city"), g("state"), (g("zip") or g("zipCode"))[:5])
        if not addr or not addr[0]:
            continue
        rows.append({"id": cid, "name": next(c["n"] for c in cos if c["id"] == cid), "cik": cik, "sec_name": v["title"],
                     "street": addr[0], "city": addr[2], "state": addr[3], "zip": addr[4]})
        if n % 250 == 0:
            print(f"  EDGAR {n:,}/{len(match):,}", flush=True)
    # Census batch geocoder (10,000 addresses a request; one request here)
    gp = os.path.join(bx.CACHE, "census_geocode_cpi_hq.csv")
    us = [r for r in rows if re.fullmatch(r"[A-Z]{2}", r["state"] or "")]
    if not os.path.exists(gp):
        buf = io.StringIO(); w = csv.writer(buf)
        for r in us:
            w.writerow([r["id"], r["street"], r["city"], r["state"], r["zip"]])
        bnd = uuid.uuid4().hex
        body = (f"--{bnd}\r\nContent-Disposition: form-data; name=\"benchmark\"\r\n\r\nPublic_AR_Current\r\n"
                f"--{bnd}\r\nContent-Disposition: form-data; name=\"addressFile\"; filename=\"a.csv\"\r\nContent-Type: text/csv\r\n\r\n"
                + buf.getvalue() + f"\r\n--{bnd}--\r\n").encode()
        req = urllib.request.Request(GEOCODER, data=body, headers={"Content-Type": f"multipart/form-data; boundary={bnd}", "User-Agent": "EconomicAtlas-build/1.0"})
        with urllib.request.urlopen(req, timeout=900) as r:
            open(gp, "wb").write(r.read())
    geo = {}
    for g in csv.reader(open(gp, encoding="utf-8", errors="replace")):
        if len(g) >= 6 and g[2] == "Match" and g[5]:
            lon, lat = g[5].split(","); geo[int(g[0])] = (float(lat), float(lon), g[3])
    with open(os.path.join(HERE, "cpi_hq_addresses.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["company_id", "name", "cik", "sec_name", "street", "city", "state", "zip", "lat", "lon", "matched_address"])
        for r in rows:
            g = geo.get(r["id"])
            w.writerow([r["id"], r["name"], r["cik"], r["sec_name"], r["street"], r["city"], r["state"], r["zip"],
                        round(g[0], 6) if g else "", round(g[1], 6) if g else "", g[2] if g else ""])
    print(f"cpi_hq_addresses.csv: {len(rows):,} EDGAR business addresses, {len(geo):,} geocoded")


if __name__ == "__main__":
    main()
