# Metro Economic Atlas: UX/UI features and design review (v288 build, app44)

Reviewer 5 (UX/UI). Review only: nothing was edited, committed or published.
Method: Playwright (Chromium) against the built app at 1440×900 (also 1280×800 and 1920×1080), iPhone 13 (390×664), light and dark. Measurements were made with in-page scripts (contrast, geometry, focus order, touch targets, URL state) and a throttled-network model.
Screenshots are in `review5/ux_shots/` (deviceScaleFactor 1). Scripts are in `review5/tools/` (`h.js` is the harness, and each check has its own file, so every number below can be re-run).

## Summary

The atlas is rich and on the whole well built. Text contrast passes everywhere (body and secondary text are 4.6–19:1). All 70 tab stops show a visible focus ring. There is a skip link. Toggles carry aria-pressed. The nav menus behave like real menus (Enter opens them, arrow keys move, Esc returns focus). Click-to-filter works from the keyboard and is kept in the link. Bad links in pillar views explain themselves.

The weak spots are layout and interaction mechanics, and they bite hardest in the Metro Viewer and on phones:

1. **The Metro Viewer map is fitted without regard to its legend.** The legend covers 19–46% of the metro, and on 1280×800 it hides New York's core entirely. The metro itself fills only 20–33% of the map area.
2. **Clicking any area on desktop scrolls the whole app shell up by 246 px.** The header and toolbar disappear and a blank band appears at the bottom. The cause is `scrollIntoView` on a document that should not scroll.
3. **On phones the chrome takes 70–81% of the first screen.** In pillar views the map and profile are left a 129 px scrolling slot. In the Metro Viewer, scrolling the page runs into about 4,400 px of blank space while the content sits in a nested scroller.
4. **Keyboard and screen-reader users cannot open a Metro Viewer area.** Neither map shapes nor table rows are focusable. In pillar views, selecting an area drops focus to `<body>` with no announcement.
5. **There are colour-system defects.** Badge text colour is picked by HSL lightness, so white text sits on yellow at 1.26–1.59:1. Several fill and point colours are identical or nearly so. "In step" and "Outside CBSAs" differ by ΔE 5. Dark-mode settlement classes 1–3 run together.

Medium issues: payload size (Metro Viewer 33–40 MB raw for one metro), URL and back-button state leaking between views, inconsistent control names and spelling, silent state changes, dense explanatory text in the hero spots, and a bubble legend that is wrong after in-app navigation.

---

## Findings ranked

### HIGH

**H1. The Metro Viewer legend covers the metro, and the map fit wastes most of the canvas**
- **Where:** `#pl-legend` over `#pl-map`, every Types shade (e.g. `metro-33340-community!s=g:hood`, `metro-35620-community!s=g:mom`).
- **Evidence** (`tools/fit.js`): the metro's bounding box fills only **20–33%** of the map area at every size. The legend is 360×641 px for Neighbourhood type and 360×553 px for Job momentum, almost all of it a methods paragraph.

  | Viewport | Legend covers this much of the metro's box | Note |
  |---|---|---|
  | 1440×900 | 19–25% | |
  | 1280×800 | **43–46%** | legend taller than the map, so its header and "show all" are clipped |
  | 1920×1080 | 0% | |

  At 1280×800 on New York the legend hides Manhattan, Brooklyn and northern NJ; only Long Island shows. See `ux_shots/dt1280_metro_35620_community_s_g_mom.png`, `dt_mv_hood.png` (the faint rectangle at x≈310–370 is the 92%-opaque legend lying over west Milwaukee) and `dt_kb_legend_enter.png` (legend title clipped).
- **Impact:** The main map of the flagship view is partly unreadable on common laptop screens. The filter's "show all" link can scroll out of reach.
- **Fix:**
  - Fit the projection to the map area minus the legend's box (`fitExtent([[legendRight+16, 16], [w-56, h-16]])` when the legend is docked left), and fill about 90% of the free area.
  - Cap the legend at `max-height: calc(100% - 24px); overflow:auto`.
  - Move the long type definitions out of the legend into a "What do the types mean?" disclosure in the panel, and keep only swatch, label and count in the legend.
  - Add a collapse button to the legend.

**H2. Clicking an area scrolls the whole page on desktop, hiding the controls**
- **Where:** Metro Viewer, any map click or table-row click (`metro-16980`, `metro-33340-community!s=g:hood`, …).
- **Evidence** (`tools/jump.js`): `scrollY` goes 0 → **246** after a click, and the toolbar's top moves to −90 px. The document's scrollHeight is 1,230–24,663 px in a 900 px viewport, although the layout is meant to be one screen. `ux_shots/dt_mv_profile.png` and `dt_mv_peers.png` show the header gone and a 246 px empty strip at the bottom.
- **Cause:** `metro-view.js:413` and `:445` call `$('pl-profile').scrollIntoView({block:'start'})`. That scrolls every scrollable ancestor, the window included.
- **Impact:** After every selection the user loses the metro, level and shade controls and sees a broken-looking layout. This is the most common interaction in the view.
- **Fix:** Scroll only the panel: `els.panel.scrollTo({top: p.offsetTop - 8, behavior})`. Also set `html, body { overflow: hidden }` (or `height:100dvh; overflow:hidden` on body) above 860 px, so stray overflow cannot make the document scroll.

**H3. On phones the chrome takes most of the screen, and pillar views leave a 129 px scrolling slot**
- **Where:** All pillar, context and outcomes views and Composite at 390 px (`labor`, `indices`, `composite`). The Metro Viewer is similar.
- **Evidence** (`tools/hdr.js`, `tools/m1.js`): where the header, nav and toolbar end on a 664 px phone screen:

  | View | Chrome ends at | Share of first screen |
  |---|---|---|
  | labor | 535 px | 81% |
  | indices | 516 px | 78% |
  | composite | 478 px | 72% |
  | metro | 467 px | 70% |

  On desktop the same chrome takes 25–27%. In pillar views the page itself does not scroll (`documentElement.scrollHeight = 664`), so the map and profile live in `.app` with **clientHeight 129 px and scrollHeight 2,705 px**. See `ux_shots/ph_labor.png` and `ph_cmp.png`: no map is visible above the fold.
- **Impact:** On phone, pillar views are close to unusable. The selected area's profile can only be read through a 129 px window.
- **Fix (≤600 px):**
  - Reduce the header description to one line with a "More" toggle.
  - Put the toolbar behind a "Map options" button (sheet or disclosure) that shows only the current Color by value.
  - Let the document scroll: remove `overflow-y:auto` from `.pv .app` on phones and give the map a fixed `55vh`, as the Metro Viewer already does with `min-height: 88vh`.

**H4. Phone Metro Viewer: nested scrollers, a blank page and a map that traps swipes**
- **Where:** `metro-33340-community!s=g:hood` at 390 px.
- **Evidence** (`tools/m2.js`, `m4.js`, `ta.js`, `m1.js`):
  - The window scrolls (scrollHeight 5,497 px), but the panel lives inside `.app`, a 584 px box with 14,062 px of content.
  - Scrolling the page past about 400 px shows the panel cut off and then **about 4,400 px of empty page**: `ux_shots/ph_mv_hood_y700.png`, `ph_mv_hood_scroll1200.png`.
  - `#pl-map` has `touch-action: none` over 412 px (62% of the screen), so vertical swipes on the map do not scroll.
  - The legend is a third scroller: 90 px tall with 216–552 px of content.
- **Impact:** Phone users get lost. They scroll into blank space, cannot find the table or profile, and get stuck on the map.
- **Fix:**
  - Use one document scroll on phones (`.plv .app { overflow: visible; height: auto }`).
  - Map: `touch-action: pan-y` with two-finger pan and zoom, or a "Tap to move the map" overlay.
  - Legend: collapsed to its title and the active filter by default, expandable.

**H5. Metro Viewer areas cannot be opened from the keyboard, and selections are not announced**
- **Where:** `table.pl-t tbody tr`, `#pl-map .pl-shape`, the `#pvpanel` ranking list.
- **Evidence** (`tools/a11y.js`, `kb.js`, `sr.js`):
  - The map SVG has `role=img` and no focusable shapes. Table rows have no tabindex, role or button.
  - The Tab sequence in the Metro Viewer goes legend → 3 sort headers → only **4** child buttons → peers. None of the 100–200 table rows can be reached.
  - In pillar views, activating a ranking link re-renders the panel and **focus drops to `<body>`**. `#srstatus` still reads "Talent" and `document.title` is unchanged.
  - Sortable `th` have no `aria-sort`.
- **Impact:** Keyboard and screen-reader users cannot drill into the Metro Viewer at all. In pillar views they lose their place after every selection.
- **Fix:**
  - Render each row's name as a `<button>` (or give the row `tabindex=0` with Enter/Space handlers).
  - After a selection, move focus to the panel `h2` (`tabindex=-1`) and write e.g. "Chicago, IL selected: 29.47 Talent points, rank 3 of 925" into `#srstatus`.
  - Add `aria-sort` on the active column.
  - Put the area name in `document.title`.

### MEDIUM

**M1. Badge and map-number text fails contrast because ink colour is chosen by HSL lightness**
- **Where:** `metro-view.js:305`, `const ink = fill => d3.hsl(fill).l > 0.62 ? '#0b0b0b' : '#ffffff'`. Used for `.pl-badge` in the table and area numbers on the map.
- **Evidence** (`tools/pal.js` plus the computation in the transcript): 14 fill colours get white text below 4.5:1. In each case black text would reach 5–15:1.

  | Fill | Text | Contrast |
  |---|---|---|
  | Rural `#e3cf1b` (light) | white | **1.59:1** |
  | Rural `#fde725` (dark) | white | **1.26:1** |
  | Satellite town, dark `#4fd3a6` | white | 1.87 |
  | Exurb `#5ec962` | white | 2.10 |
  | Job-rich orange `#e69f00` | white | 2.25 |
  | Postwar suburb `#e08a00` | white | 2.69 |
  | Declining `#e0743a` | white | 3.12 |
  | Strong growth `#2f9a5e` | white | 3.56 |
  | Suburb `#21918c` | white | 3.82 |

- **Fix:** Choose whichever of `#0b0b0b` and `#fff` has the higher WCAG contrast ratio (relative luminance), not HSL lightness.

**M2. Palette collisions and low-separation classes (normal vision and colour-vision deficiency)**
- **Evidence** (CIE76 ΔE, Machado CVD simulation):
  - **Identical fill and point colours:**
    - High-rise urban fill = Medical centre point (`#d6127e`).
    - Student quarter fill = University point (`#c0392b`).
    - Postwar suburb fill = Visitor & entertainment point (`#e08a00`).

    A centre point on a fill of its own colour shows only as its white ring.
  - **"In step" vs "Outside CBSAs"** on `base-cbsa!m=mg`: ΔE **5.4**, contrast 1.11. The 169 "in step" CBSAs merge into non-metro land (`ux_shots/dt_base_mg.png`).
  - Late-century suburb vs Water: ΔE 11, so lakes vanish in the most common suburban class.
  - Dark Settlement type: Urban vs Compact single-family ΔE 10, and Compact vs Dense suburb ΔE 10 (protanopia **0**). Dark Job momentum: Surging vs Strong growth ΔE 7.
  - Neighbourhood type: Pre-war town vs Student quarter, deuteranopia ΔE 4. Suburb vs Diversified point, protanopia ΔE 3.
- **Fix:**
  - Reserve a point palette that never reuses fill hues. Alternatively draw centre points with a dark 1.5 px ring plus a glyph.
  - Make "In step" a warm grey that is clearly darker than land, or hatch outside-CBSA land.
  - Rebuild the dark lifted-viridis ramp with even lightness steps, and darken Surging in dark mode.
  - Run every categorical set through a CVD check (the method is in `tools/`).

**M3. The shaded-measure column is clipped in the Metro Viewer table at 1440 px**
- **Where:** `.pl-tw` in `#pl-panel`.
- **Evidence** (`tools/tbl.js`): `scrollWidth` 467–489 vs `clientWidth` 423. The measure column starts at x = 1326 and the panel ends at x = 1440, so you see "$11", "Postw", "Late-centu" and the header "MEDIAN HOUSEH". Nothing signals the sideways scroll (`dt_mv_chi_income.png`, `dt_mv_hood.png`).
- **Impact:** The value the user chose to see is the one that gets cut off.
- **Fix:**
  - Put the measure column before Residents, or drop the ID sub-line into the tooltip.
  - Ellipsize long names, and let headers wrap onto 2 lines.
  - If sideways scroll remains, add an edge fade as a scroll cue.

**M4. The bubble legend is about 5× too small after in-app navigation**
- **Where:** `#pvleg` on Corporate Power or Composite in bubble mode, reached from a zoomed area.
- **Evidence** (`tools/bub3.js`): go from `politics-cbsa-12420` to `#cpi`. The legend circle for "60" has radius **4.4 px**, while Chicago's 50.26-point bubble is 22.7 px. On a fresh load the legend is correct (24.8 px). See `ux_shots/dt_cpi_after_nav.png` (legend circles 2/10/60 drawn as dots).
- **Fix:** Compute legend radii from the base (k = 1) scale after the zoom reset, or redraw the legend at zoom end.

**M5. Payload: the Metro Viewer downloads the nation to show one metro**
- **Evidence** (`tools/files.js`, `perf.js`, `slow.js`):
  - **Pillar view:** 26 files, 8.7 MB raw / 3.1 MB gzip. It loads all 12 pillars' `counties.json` even for one pillar.
  - **Metro Viewer:** 41–44 files, **33.5–40 MB raw / 11.4 MB+ gzip**. That includes `places/subareas.geojson` 5.5 MB, `places/indicators.json` 3.5 MB, `metro_units.geojson` 2.3 MB, `districts.geojson` 2.1 MB, `types.json` 2.0 MB and all 12 pillars' `units.json` (≈12 MB), all national.
  - First map at a simulated 10 Mbps (gzip, 100 ms RTT): pillar 1.6 s, Metro Viewer 2.4 s (districts) to 3.9 s (community areas).
  - If the host does not compress JSON, these times roughly triple. Mobile data use is heavy either way.
- **Fix:**
  - Split per metro (`places/m/<cbsa>.json`: geometry, indicators, types, layers, about 0.5–1.5 MB).
  - Load other pillars' files only when the profile's pillar strip is opened.
  - Check that the host serves gzip or brotli with long cache headers.

**M6. URL and back-button state leaks between views**
- **Evidence** (`tools/nav.js`):
  - (a) From a Settlement-type view, `location.hash='metro-16980'` becomes `#metro-16980-community!s=g:settle`. A bare link therefore shows different views depending on what was open before, and a shared link does not reproduce the same screen.
  - (b) Shade changes use `replaceState` while level and selection changes use `pushState`. Back from a profile then yields `#metro-16980-district!s=g:jh`, a state the user never saw.
  - (c) `metro-16980-community-community-XXXX` is silently ignored, whereas pillar views and unknown metros show a "the link names…" note.
- **Fix:** Treat an explicit hash as complete (missing params mean defaults). Push or replace consistently, and include the shade in each pushed entry. Show the link note for unknown area IDs in the Metro Viewer too.

**M7. Control names, spelling and level vocabulary differ across views**
- **Evidence:**
  - The same control is called "Color by" (pillars), "Shade by" (Metro Viewer) and "Colour the map by" (Regions).
  - Spelling mixes UK and US: Colour, Neighbourhood, centres, Labour force vs Color, Defense.
  - Levels:
    - Pillar views offer Counties, CBSAs, Divisions, CSAs and, separately, "Atlas": Metro areas, Sub-Metros, Districts, Atlas units.
    - The Metro Viewer offers Sub-Metros, Districts, **Atlas units**, Sub-districts, Community areas. Atlas units sit mid-hierarchy, although the help text says they are not in the drill chain.
  - Job momentum is "2019–25" in pillar views but "2019–24" in the Metro Viewer.
  - Home says the Viewer has "70 indicators"; its header says "82".
  - Under Types, "Work inside (districts and sub-metros only)" and "Work inside the area" sit side by side.
  - "Talent int." is truncated jargon.
  - The Size filter is a multi-toggle drawn exactly like single-select segmented controls, with all five pressed and black. It reads as a stuck selection.
- **Fix:**
  - Use one control name and one spelling locale (the audience is US).
  - Move Atlas units to the end and separate it.
  - Give multi-select filters a chip or checkbox style.
  - Align period labels and counts.

**M8. Silent state changes**
- **Evidence** (`tools/flt.js`): from `…community!s=g:hood&c=2`, choosing Sub-districts silently switches the shade to Settlement type and drops the filter. Disabled options are explained in the select, which is good, but the disabled "Sub-Metros" button explains itself only through a hover `title`, which also replaces its accessible name.
- **Fix:** Show an inline legend note: "Neighbourhood type is for community areas only. Showing Settlement type. [Back to community areas]". Show the Sub-Metros reason as visible helper text, and keep "Sub-Metros" as the button's name.

**M9. Hierarchy and density: prose takes the prime positions**
- **Evidence:**
  - The header description runs 34–71 words (100–119 px desktop, 232 px phone).
  - The Metro Viewer panel opens with a 70-word instruction paragraph.
  - The Neighbourhood-type legend carries a 90-word methods note.
  - The profile shows peers and two methods paragraphs before the indicator table, which is 5,700 px tall.
  - In pillar views the hero shows **points** ("29.47 Talent points, rank 3") while the map shades **size-adjusted 0.89×**. Chicago looks below average on the map but third in the headline (`dt_labor_chi.png`).
- **Fix:**
  - Use one-line view descriptions with "About this view".
  - Replace the instruction paragraph with a short how-to row of icons.
  - Lead the hero with the mapped measure and put points second, or note "map shows size-adjusted".
  - Put the indicator table before the peers.

**M10. Peer similarity uses race and ethnicity by default**
- **Where:** Profile → "Most similar community areas", where "Compare by race and ethnicity" is checked on load (`dt_mv_peers.png`).
- **Issue:** About → Rules says race and ethnicity "are shown as values but never used to rank, type or score places". Matching places by race by default at least reads as a contradiction.
- **Fix:** Default it to off, or add a sentence in About explaining why similarity is an exception. Flagged for the content reviewer.

**M11. Loading state and layout shift**
- **Evidence** (`tools/slow.js`, `ux_shots/slow_10mbps_metro_33340_community_s_g_hood_2s.png`, `_5s.png`):
  - The Metro Viewer toolbar first renders empty Metro and Shade selects, plus Normalize, Scale and a stray "Sub-districts" checkbox that vanish after load, shifting the layout by about 40 px.
  - The status line is plain text ("Loading the metro areas…") with no progress.
  - The table shows "—" for Residents while indicators load, which looks like missing data.
- **Fix:** Reserve the toolbar layout, show skeleton rows, and show "loading" in pending cells or as a shimmer.

### LOW

- **L1. Touch targets on phones** (`tools/touch.js`): in the Metro Viewer all 59 controls are under 44 px and 38 are under 24 px (WCAG 2.2 AA minimum): legend chips 20 px tall, sort headers 15 px, race checkbox 13 px, centre points 16 px, peer links 19 px. Fix: `min-height: 32–44px` on phones and larger hit areas for points.
- **L2. Truncated native selects and no Metro Viewer search.**
  - "Size-adjusted (× expected for population)" needs 276 px but has 208. The metro select reads "Chicago-Naperville-Elgin · 9.43M · 7 su…".
  - Shade by is one native select with 105 options. There is no way to find "Evanston" in the Metro Viewer, although pillar views have search.
  - Fix: a searchable combobox for the metro and shade, plus area search in the Metro Viewer.
- **L3. Hover-only information.**
  - Sequential legends show only min–max and say "Hover a swatch for its range". That does not work on touch or keyboard, and class breaks are not printed.
  - Tooltips are `role=status`, so every hover is announced.
  - Fix: print the break values and mark the tooltip `aria-hidden`.
- **L4. Search gives no feedback when nothing matches.** Typing "Zzyzx" and pressing Enter does nothing (`dt_search_none.png`). Add a "No area matches" note.
- **L5. `document.title` does not include the selected area.** It stays "Talent · Metro Economic Atlas", which weakens tabs, history and bookmarks.
- **L6. Home page:**
  - The title appears twice (header H1 and page H2 both read "Metro Economic Atlas").
  - There is no search on Home.
  - Content is capped at 960 px, leaving about 460 px empty at 1440.
  - The jargon chip "3.0 (pillar expansion)" is shown to users.
  - An unknown route (`#nosuchview`) shows Home silently and keeps the bad hash.
- **L7. Heading and label details.** The Metro Viewer has two `h2`s with the same metro name (panel and profile). Legend buttons do not say they filter, beyond the "click a type" hint; consider `aria-label="Show only Postwar suburb"`.
- **L8. Compare view.** The side-by-side pillar table, the core of a comparison, sits below commuting flows and county pairs (`dt_cmp.png`, `dt_cmp2.png`). Move it to the top. "0.0% of resident workers" needs one more decimal or "<0.1%".
- **L9. Theme.** There is no in-app theme toggle, although the CSS supports `data-theme`. The dark block in `index.html` (about lines 50–55) repeats the water, park, lu-*, road and rail declarations.
- **L10.** The Map detail popover covers the zoom buttons (`dt_mv_detail_open.png`). This is minor; offset the popover or flip it left.

### Strengths worth keeping

- Text contrast: all body and secondary text is 4.6–19:1 in both themes. The only exception is the dark-mode placeholder at 3.78:1, which is a browser default; fix it with `::placeholder { color: var(--muted) }`.
- Focus: a visible focus ring on every tab stop, and a skip link.
- Navigation: the nav menus have correct menu semantics and keyboard handling.
- Click-to-filter: works by keyboard, is kept in the URL (`&c=`), filters the table, and has a clear "showing X only · show all" state.
- Map detail: grouped, checkbox-based and clear.
- Bad links: pillar views and unknown metros explain them.
- Shade by: options that do not apply are disabled and explained.

---

## Quick wins (each about an hour or less)

1. Replace `scrollIntoView` with a panel-only `scrollTo`, and add `body{overflow:hidden}` on desktop. (H2)
2. Change the `ink()` function to pick by WCAG contrast. (M1)
3. Fit the Metro Viewer map to the area beside the legend, cap the legend's height, and move the type definitions out of the legend. (H1)
4. Add `aria-sort`, turn table-row names into buttons, move focus to the panel `h2`, and announce selections in `#srstatus`. (H5)
5. Recompute the bubble legend after the zoom reset. (M4)
6. Darken "In step" (for example `#b9b4a0`), and give centre points a dark ring. (M2, partly)
7. Use one control name ("Color by") and US spelling throughout the UI. (M7)
8. Add a one-line "no match" message to search and print class breaks under sequential ramps. (L3, L4)
9. Default the peers' race toggle to off, or explain the exception in About. (M10)
10. On phones, collapse the header description to one line. (H3, partly)

## Bigger design recommendations

1. **A phone layout of its own.** Use one document scroll with a compact sticky header: view name, current measure and a "Map options" button that opens a sheet. The map sits at about 55 vh with one-finger page scroll and two-finger pan. The legend is collapsed by default, and the profile is laid out as cards below the map. This fixes H3, H4 and L1 together.
2. **A legend system that reserves its space.** The legend is docked and its space is reserved in the map fit. It holds swatches, counts and the filter state only. Methods live behind an "i" button. The same component is used in pillar views, the Metro Viewer and Regions.
3. **Per-metro data bundles for the Metro Viewer.** Load in priority order: geometry, then the active shade, then the rest. Aim for under 1.5 MB gzip to first map (M5).
4. **A clear model of URL state.** The hash is the single source of truth for view, level, selection, shade and filter. Every user-visible change pushes a history entry, and loading a hash never inherits state (M6).
5. **One design vocabulary.**
   - A glossary of level names and their order.
   - One segmented-control style for single choice and one chip style for multi-select.
   - One name for the colour control.
   - Locale-consistent spelling.
   - A single categorical palette registry that keeps point and fill hues apart, with CVD-checked steps for both themes.
6. **Hierarchy within views.** Lead each view with the mapped measure and its key number; method prose comes later. In the profile, show the key indicators first, then peers, then methods. In Compare, the side-by-side table comes first.
7. **Make features easier to find.**
   - Show Types as a chip row (Settlement · Neighbourhood · Jobs-housing · Momentum) above the Metro Viewer map instead of burying them in a 105-option select.
   - Show the click-to-filter hint as a dismissible coach mark the first time.
   - Add search in the Metro Viewer.

## Screenshot index (`review5/ux_shots/`)

| Screenshot | What it shows |
|---|---|
| `dt1280_metro_35620_community_s_g_mom.png` | NYC core hidden by the legend (H1) |
| `dt_mv_hood.png`, `dt_dk_mv_hood.png`, `dt_kb_legend_enter.png` | Legend overlap and clipped legend header; filtered state (H1) |
| `dt_mv_profile.png`, `dt_mv_peers.png` | Page shifted 246 px after a click (H2) |
| `ph_labor.png`, `ph_cmp.png`, `ph_mv_chi.png` | Phone chrome dominating the screen (H3) |
| `ph_mv_hood_y400.png`, `ph_mv_hood_y700.png`, `ph_mv_hood_scroll1200.png` | Phone nested scroll and blank page (H4) |
| `dt_mv_chi_income.png` | Clipped measure column; legend without class breaks (M3, L3) |
| `dt_cpi_after_nav.png` | Bubble legend too small (M4) |
| `dt_base_mg.png` | "In step" vs "Outside CBSAs" (M2) |
| `dt_labor_chi.png` | Points hero vs size-adjusted map (M9) |
| `slow_10mbps_*` | Loading states (M11) |
| `dt_cmp.png`, `dt_cmp2.png` | Compare layout (L8) |
| `dt_mv_detail_open.png` | Map detail popover (L10) |
| `dt_regions.png`, `dt_composite.png`, `dt_indices.png`, `dt_about.png`, `dt_home.png` | Other views, light |
| `dt_dk_*.png` | Dark theme |
