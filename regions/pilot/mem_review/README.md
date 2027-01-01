# Memphis review (2027-01-01)

Memphis is one of four covered metros under 1.5M given sub-metros (owner, 2027-01-01; docs/specs/subregions-districts.md),
its Mississippi side a named state-line exception under the 350k floor.

- `diag.py 32820`: first-pass diagnostics against release 3.47 (`diag_output.txt`).
- `build.py OUT`: today and the draft (all four proposals: two sub-metros by the state line, Memphis & West Tennessee with
  West Memphis, Arkansas, and North Mississippi, 278k, one district; Marshall & Benton Counties to the Mississippi
  district, now DeSoto, Tate, Tunica, Marshall & Benton; the Tennessee side in four districts, revised to option B of a compactness search
  (owner, 2027-01-01): Downtown, Whitehaven, Frayser & West Memphis; East Memphis, University & Hickory Hill; Cordova,
  Germantown, Collierville & Lakeland; Bartlett, Millington, Tipton & Fayette; district compactness 0.28 -> 0.32, vote
  spread 27.0 -> 25.6), metrics, review JSON (`page/mem_review.json`). Five districts in place of three; sub-districts unchanged.
  West Memphis stays with Memphis, which it faces across the river bridges, so the Mississippi side is 278k, not the 324k
  of the screen.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: Shelby County; outer counties). 55 areas
  briefed, 53 renamed, 38 flagged for a local check. Notes from the agent: single-town areas drop compass labels
  (Millington, Oakland, Marion, Hernando); split areas take landmarks (Whitehaven (Graceland), Collierville (Town Square),
  Hickory Hill (Hickory Ridge Mall)); official parts become recognised neighbourhoods (Midtown; Downtown & Medical District;
  Berclair; Boxtown & T.O. Fuller; Soulsville; Alcy-Ball); the Lewisburg split becomes Pleasant Hill, Lewisburg and Center
  Hill; outer picks (Shelby Forest, Brighton & Mason, Potts Camp & Waterford, Eads & Fisherville) are low confidence; the
  city's neighbourhood map service was blocked, so names rest on search and the brief's coordinates.
- `page/`: the review page (artifact "Memphis boundaries review", https://claude.ai/artifact/K7RpGSr5HFPi5KdbQBSgdG,
  db-backed review sheet, collection `notes`).
