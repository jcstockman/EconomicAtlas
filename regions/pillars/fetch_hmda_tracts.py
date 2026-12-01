"""HMDA home-purchase lending by census tract, 2024 (docs/specs/layers.md, Pillar review: new data, 2026-12-01).

Streams the CFPB HMDA Data Browser's 2024 loan-level CSV state by state (ffiec.cfpb.gov data-browser-api; the CSV
redirects to files.ffiec.cfpb.gov) with these filters: years=2024, loan_purposes=1 (home purchase), actions_taken=1,2,3
(originated, approved but not accepted, denied: the applications with a decision; withdrawn and incomplete files left
out). No filter on lien status, occupancy, loan type or construction method: second liens, investor and second-home
purchases and manufactured homes (including chattel loans, which are denied more often) are counted. Race, ethnicity and
sex fields are not read. Per tract (or "c" + county where the tract is missing): [applications, originations, denials,
amount originated in dollars]. Python's HTTP client is refused by the file host, so the CSV is read through curl.
Writes the JSON {state: {tract: [...]}} to the path given (resumable: finished states are kept).
usage: python3 fetch_hmda_tracts.py OUT.json   (then add_tract_fields.py --hmda OUT.json)
"""
import csv, io, json, os, subprocess, sys, time, collections
OUT = sys.argv[1]
ST = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
done = {}
if os.path.exists(OUT):
    done = json.load(open(OUT))
for st in ST:
    if st in done: continue
    url = f"https://ffiec.cfpb.gov/v2/data-browser-api/view/csv?states={st}&years=2024&actions_taken=1,2,3&loan_purposes=1"
    for t in range(5):
        try:
            agg = collections.defaultdict(lambda: [0, 0, 0, 0.0]); n = 0
            pr = subprocess.Popen(["curl", "-sS", "-L", "--fail", "--max-time", "1800", "-A", "EconomicAtlas-build/1.0", url], stdout=subprocess.PIPE)
            if True:
                for row in csv.DictReader(io.TextIOWrapper(pr.stdout, encoding="utf-8", newline="")):
                    tr = row["census_tract"]; a = row["action_taken"]; n += 1
                    if not tr or tr == "NA": tr = "c" + (row["county_code"] or "NA")
                    g = agg[tr]; g[0] += 1
                    if a == "1":
                        g[1] += 1
                        try: g[3] += float(row["loan_amount"])
                        except ValueError: pass
                    elif a == "3": g[2] += 1
            if pr.wait() != 0: raise RuntimeError("curl exit %s" % pr.returncode)
            break
        except Exception as e:
            print("retry", st, e, flush=True); time.sleep(20 * (t + 1))
    else:
        raise SystemExit("failed " + st)
    done[st] = {k: v for k, v in agg.items()}
    json.dump(done, open(OUT + ".part", "w")); os.replace(OUT + ".part", OUT)
    print(st, n, len(agg), flush=True)
print("done")
