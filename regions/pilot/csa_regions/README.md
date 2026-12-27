# CSA level and CSA-anchored flow regions (2026-12-27, proposal)

Owner (2026-12-27): "Start with CSAs integrated within Metro Viewer; for Region Viewer, let's discuss options", then
"Mock up the CSA level; flow regions anchored on CSAs; flag any that are close calls for decisions".

- `make_inputs.py <cache>`: CBSA -> CSA, county -> CBSA and CBSA titles from the OMB 2023 delineation (list1), and the
  113 covered metros (`inputs.json`). 76 CSAs hold a covered metro, 12 of them two or more; 17 covered metros (plus the
  Puerto Rico remainder) are in no CSA.
- `build_regions.js`: flow regions on the Regions tool's CBSA-level network (`atlas_app/frozen/data/regions/network_cbsa.json`,
  default weights, lambda 150 km, links to 450 km, lower 48 and DC) with `atlas_app/js/regions-engine.js`. Anchors: every
  CSA holding a covered metro (all its CBSAs pinned) and every covered metro in no CSA (91 anchors). Other CSAs join an
  anchor whole (lowest residents-weighted flow distance); other CBSAs and rural counties join the anchor at the lowest flow
  distance. Close calls: second anchor within ln(1.25). Ties: an anchor's main metro within ln(4) of another anchor.
  Writes `regions.json`.
- `contiguity.py`: county-level contiguity of the regions (`contiguity.json`): 18 detached parts in 12 regions.
- `build_mockup_data.py OUT`: data for the mock-up page (`docs/mockups/csa/`: CSA view for 17 CSAs; flow regions with
  flags). Page: https://claude.ai/artifact/A8Wo2mhhuPpUa6X1o2qa2p.

Draft 2 (owner's answers, 2026-12-27): merge San Diego into Los Angeles and Palm Bay-Melbourne into Orlando; the 14 CSAs
of 500k+ without a covered metro anchor regions of their own (`config.json`: merge, extra_csa). Coverage and detached
parts "for review": `config.json` also carries the tested remote-anchor rule (extra_cbsa; a metro of 150k+ linked under
1% to its anchor or more than 300 km away anchors a region, with its CSA: 17 anchors; `config_r1.json` is the same).
Residents more than 300 km from their anchor: 4.53M to 1.01M. 120 regions; 13 detached parts (7 over water).

Draft 3 (owner, 2026-12-27: "Second round at 100k+; keep over water if connected by bridge or ferry; accept land rule"):
- `rounds.py`: remote anchors, round 1 at 150k+ (17), then rounds at 100k+ until none left (one round, 6: Texarkana,
  Wausau, Tupelo, Missoula, Kalispell, Paducah); recorded in `config.json` (rounds, extra_cbsa). 126 regions; residents
  more than 300 km from their anchor 4.53M to 0.73M.
- `water.json`: the bridge, tunnel and ferry links kept (Hampton Roads Peninsula, Virginia's and Maryland's Eastern
  Shores, the eastern Upper Peninsula, Martha's Vineyard, Nantucket, the San Juan Islands).
- `finalize.py`: parts cut off over land join the touching region with the strongest flows (6 moves: LaSalle LA,
  Bleckley GA, Presque Isle MI, Coleman TX, Bourbon KS, Door WI); writes `final.json` (county and unit regions).
Order: make_inputs.py, rounds.py (runs build_regions.js), contiguity.py, finalize.py, build_mockup_data.py.

Draft 4 (owner, 2026-12-27: "Re-anchor both"): a remote anchor smaller than a CSA it took in hands the region to that CSA,
repeated until none is left (`rounds.py`, `config.json` reanchor): Valdosta to Tallahassee; Wausau to Green Bay, then Green
Bay to Appleton (Appleton-Oshkosh-Neenah, 424k, is larger than Green Bay-Shawano, 383k). 126 regions; residents more than
300 km from their anchor 0.66M; 4 land moves (LaSalle LA, Coleman TX, Presque Isle MI, Bourbon KS).

Merge candidates and decisions (owner, 2026-12-27: "Add decision feedback ... identify good candidates for merger into
neighbors (size, population, compactness)"):
- `merge_candidates.py`: per region residents, area, compactness (Polsby-Popper), commuting self-containment, and the tie
  to each touching region (share of the region's own commuting, migration and patient travel running there, mean of the
  three). Good: under 1M with a tie of 8%+ (20); possible: under 1.5M with 6%+, or under 1M with 4%+ and compactness
  under 0.15 (38). Writes `merge_candidates.json` (copied to `docs/mockups/csa/merge_mock.json`).
- The mock-up page now has a Merge candidates tab (decision per region: merge into one of its three closest neighbours,
  keep, unsure, with a note), decisions on the largest contested areas, CSA-level questions and a general note, saved in
  the page's db (collection `decisions`; Claude reads them with db_list).

Round 1 of decisions (owner, 2026-12-27: "apply first round of decisions"; read from the page's db): 31 regions merged
whole into a touching neighbour, chains followed (Dothan into Columbus GA into Atlanta); St. George's Nevada part (Lincoln
County) to Las Vegas, per the owner's note (`decisions_round1.json`, applied in `finalize.py`). 95 regions. Kept: 26
regions; Texarkana left undecided (stays). Contested areas: no decisions yet. CSA level: "build with changes", outer areas
at county level, all 76 CSAs; the changes were not written down. Merge candidates recomputed on the merged map: 7 good,
18 possible (most of those already marked keep).
