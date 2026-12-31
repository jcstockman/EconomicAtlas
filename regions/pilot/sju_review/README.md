# San Juan review (2026-12-31)

The owner chose to review San Juan's districts and names only: Puerto Rico has no sub-districts or community areas (job
data, vote data and the pillars do not cover it), and its districts are groups of whole municipios built by
`regions/metros/build_metros.py`, outside the tract-level edit pipeline (`fixNN.py`) the other reviews use.

- `diag_output.txt`: today's three districts and their municipios (release 3.46).
- `build.py OUT`: today and the draft as municipio groups, with residents, compactness and parts, and the review JSON
  (`page/sju_review.json`). Draft: five districts in place of three: San Juan, Guaynabo & Cataño (440k); Carolina & the
  Northeast (382k); Bayamón & the Toas (383k); North Coast & Central Mountains (309k); Caguas, Cayey & Humacao with Aguas
  Buenas (510k). Parts above one are offshore islets. No sub-metros.
- `page/`: the review page (artifact "San Juan boundaries review", https://claude.ai/artifact/6M4jAziu1vdc9bPtgFKsTy, a
  municipio map that switches between today and the draft, db-backed verdict, collection `notes`).
