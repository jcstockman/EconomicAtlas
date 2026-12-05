# Metro Economic Atlas: the published app

Published at https://claude.ai/artifact/2dG4oEWsCRYNXv4BZvmQF3. Since 2026-12-05 the whole published tree is
assembled from this repo, and nothing lives only in the published copy:

```
make app OUT=/path/to/app        # assemble (atlas_app/build_app.py), with app_manifest.json
make check-app OUT=/path/to/app  # data checks (regions/check_app.py)
make test OUT=/path/to/app       # browser smoke tests, 1440 and 390 px (tests/smoke.js; needs Playwright)
```

Publish the assembled `OUT` folder (its `index.html`, with every other file as a supporting file). CI
(`.github/workflows/check.yml`) runs all three on every push.

## Where each published file comes from

Every path in the published tree comes from exactly one of these (the build fails on a gap or a clash):

| Kind | Where | What |
|---|---|---|
| source | `index.html`, `js/*.js`, `data/registry.json` here | the page, the scripts (shell `atlas.js`, pillar map `pillar-view.js`, Metro Viewer `metro-view.js`, Regions engine `regions-engine.js`, shared geography `atlas-geo.js`, Corporate Power ledger `cpi-map.js`) and the registry |
| built | `sources.csv` (published path, repo path) | outputs of the builders in `regions/`: every pillar's and view's county, unit and detail files, the profiles, the Metro Viewer's indicator and community files |
| frozen | `frozen/<published path>` | files no builder in this repo writes: the v1 atlas's `counties_v1.json` and several detail and flows files, the Regions network, benchmark and megaregion files (`data/regions/`), the commuting origin-destination files (`data/pillars/labor/od/`), the atlas geography (`data/geo/`), the Metro Viewer's rounded outlines (`data/places/*.geojson`), the Corporate Power regions and parity files, the Climate declarations, Housing levels and Talent's sectors and higher-education files |

The frozen files are a snapshot of the live atlas at v246 (2026-12-05); the assembled tree then matched the live
copy byte for byte (382 files), except the stamped registry. A frozen file changes only on purpose: rebuild it (for
example `make geo` for `data/geo/units*.json`, `make places` for `data/places/`), copy it here and commit. When a
builder starts writing a published file, move it from `frozen/` to `sources.csv`.

`build_app.py` stamps the registry (`atlas.built` is the commit date, `atlas.commit` the short hash, `+dirty` with
uncommitted changes, and the listed file sizes are measured) and writes `app_manifest.json` with every file's bytes,
SHA-256 and origin. `--compare DIR` reports any path whose bytes differ from another copy (index.html is wrapped by
the publisher, so compare the others).

## Checks

`regions/check_app.py` (exit 1 on failure):
- every scored pillar's county and unit points sum to 1,000, and component points add to points in every row;
- atlas units add up to their counties (whole counties equal, pieces sum, subareas sum), for points and component
  points and for every field a context view lists as additive (rounding allowed per summed part);
- every file the registry names, and every data path the scripts load by name, exists;
- no race or ethnicity field among a scored pillar's fields or weights, the metro profiles' inputs, the
  community-area grouping code or the Metro Viewer's base similarity sets (race shares are only added behind its
  "Compare by race and ethnicity" switch);
- `app_manifest.json` matches the tree.

`tests/smoke.js` opens 28 routes (every kind of view, the Metro Viewer, and every retired or split view's old link)
and fails on a page error, a missing file, NaN or undefined on the page, the wrong view, a link that does not
redirect, or sideways scrolling.

`../atlas_v1/registry.json` is the registry before the fold.
