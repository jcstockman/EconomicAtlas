# Local coherence and naming review (candidate geography 3.1)

You are reviewing a candidate redraw of the sub-metropolitan geography of US metro areas for the Metro Economic Atlas.
Each metro is divided, from the bottom up, into: community areas (C, neighbourhood-sized, 5-35k residents) -> sub-districts
(SD, whole towns or parts of big cities, roughly 40-300k) -> districts (D, roughly 150-950k) -> sub-metros (only in metros
of 2.5M+; these are fixed). Sizes were deliberately allowed to vary so that areas follow local geography: towns,
neighbourhoods, rivers, highways, county lines and how people see their region.

Your brief lists every metro in your group as a tree: D lines, then SD lines, then C lines (community id | name |
residents | main places with their share). "KEPT: name" means the area is unchanged from the published release and keeps
its name; "NEW (from: ...)" means it is new, followed by the published areas it draws on and their shares.

## Your three jobs

1. **Name every NEW sub-district and district.** House style:
   - places, neighbourhoods or established region names the locals use, joined with ", " and " & ", at most 3 parts:
     "Brookhaven, Dunwoody & Tucker", "Fort Bend & Sugar Land"; a big city's part as "City: Part": "Newark: South & West
     Wards", "Queens: Astoria & Long Island City"; a whole county as "Walker County"; a compass word only when nothing
     better exists ("North Fulton").
   - name the area for what is actually in it (the largest places and neighbourhoods by residents), not for places outside it.
   - at most 44 characters; plain ASCII apostrophes; no IDs, no numbers unless part of a real name.
   - unique within the metro: no two sub-districts share a name, and no district shares a name with another district or a
     sub-metro. A sub-district should not repeat its district's exact name.
2. **Check every name** (kept sub-districts, districts and community areas) and give a fix only where a name is wrong or
   misleading: names a place that is not in the area or is only a sliver of it, a misspelling, an obscure label where a
   well-known name exists, or a name that duplicates another in the metro. Leave acceptable names alone; do not restyle.
3. **Flag incoherent groupings**, sub-districts and districts that do not make local sense, for example: they join places
   across a barrier with no local link (a wide river or bay without a bridge, a mountain range); they split a well-known
   neighbourhood or small town between two areas; they lump a distinct city in with a neighbour it has little to do with
   (e.g. a separate low-income city absorbed into an affluent suburb's sub-district) when a better touching neighbour
   exists; or a district reaches from the core out to distant exurbs. Where you can, propose a concrete fix: move one
   community area (by its C id) to a touching sub-district (by its SD id) in the same or a neighbouring district.
   Only propose moves between areas that touch on the ground. Keep fixes few and well-founded: aim for the clear cases.

Use your own knowledge of US geography. Do not browse the web unless you are unsure of a specific local fact.

## Output

Write a CSV (UTF-8, with header) to the path given in your task, columns exactly:
`cbsa,level,id,action,name,move_to,note`
- `level`: community | sd | district
- `action`:
  - `name`: a NEW sd or district: `name` = your name (one row for every NEW area in your brief, no exceptions)
  - `rename`: an existing name to change: `name` = the new name, `note` = why
  - `flag`: an incoherent grouping without a simple move: `note` = what is wrong and what would fix it
  - `move`: move community area `id` to sub-district `move_to`: `note` = why
- quote fields containing commas. Keep `note` under 200 characters.
When done, reply with a short summary: rows written by action, and the three most important coherence problems you saw.
