"""NFIP flood insurance claims, 2000-2025 (docs/specs/layers.md, Pillar review: new data, 2026-12-01).

Pages through OpenFEMA's FIMA NFIP Redacted Claims v3 (www.fema.gov/api/open/v3/NfipClaims; the bulk file download is
refused), partitioned by state and, for the 13 states with most claims, by year of loss, keeping census block group
(censusGeoid), county, state, year of loss and the amounts paid on building, contents and increased cost of compliance.
Every claim record is kept (claims closed without payment included); add_tract_fields.py counts claims with a loss.
Writes one JSON-lines file per partition into OUTDIR (resumable); concatenate them into the claims file:
    cat OUTDIR/*.jsonl > nfip_claims_v3_2000_2025.jsonl
usage: python3 fetch_nfip_claims.py OUTDIR   (then add_tract_fields.py --nfip nfip_claims_v3_2000_2025.jsonl)
"""
import json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
ST = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR VI GU AS MP".split()
BIG = {"TX", "LA", "FL", "NJ", "NY", "NC", "SC", "PA", "MS", "AL", "VA", "MD", "CA"}
sel = "censusGeoid,countyCode,state,yearOfLoss,amountPaidOnBuildingClaim,amountPaidOnContentsClaim,amountPaidOnIncreasedCostOfComplianceClaim"
def get(url):
    for t in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "EconomicAtlas-build/1.0"}), timeout=300) as r:
                return json.load(r)
        except Exception as e:
            print('retry', url[-80:], e, flush=True); time.sleep(10 * (t + 1))
    raise SystemExit('failed ' + url)
def part(job):
    st, y0, y1 = job; out = os.path.join(OUTD, f"{st}_{y0}_{y1}.jsonl")
    if os.path.exists(out): return 0
    flt = f"state eq '{st}' and yearOfLoss ge {y0} and yearOfLoss le {y1}"; skip = 0; rows = []
    while True:
        d = get("https://www.fema.gov/api/open/v3/NfipClaims?" + urllib.parse.urlencode({"$select": sel, "$filter": flt, "$top": 10000, "$skip": skip}))
        rs = d.get("NfipClaims", []); rows += rs; skip += len(rs)
        if len(rs) < 10000: break
    with open(out + ".part", "w") as fh:
        for x in rs and rows or rows:
            fh.write(json.dumps([x.get("censusGeoid"), x.get("countyCode"), x.get("state"), x.get("yearOfLoss"), x.get("amountPaidOnBuildingClaim") or 0, x.get("amountPaidOnContentsClaim") or 0, x.get("amountPaidOnIncreasedCostOfComplianceClaim") or 0]) + "\n")
    os.replace(out + ".part", out); print(st, y0, y1, len(rows), flush=True); return len(rows)
jobs = []
for st in ST:
    if st in BIG: jobs += [(st, y, y) for y in range(2000, 2026)]
    else: jobs.append((st, 2000, 2025))
with ThreadPoolExecutor(3) as ex:
    tot = sum(ex.map(part, jobs))
print('done', tot)
