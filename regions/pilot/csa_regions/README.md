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
  flags). Page: https://claude.ai/artifact/ (see the session notes for the link).
