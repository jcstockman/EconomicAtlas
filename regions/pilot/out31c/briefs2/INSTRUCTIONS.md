# Naming pass 2 (candidate geography 3.1)

Every `NAME` line in your brief is a sub-district (sd) or district of a US metro area that still needs a name. Each line
gives its residents and its contents (community areas with their main places and shares, or for a district its
sub-districts). Each metro section first lists the names already used in that metro.

House style (same as the published atlas):
- places, neighbourhoods or established region names the locals use, joined with ", " and " & ", at most 3 parts:
  "Brookhaven, Dunwoody & Tucker"; a big city's part as "City: Part" ("Newark: South & West Wards"); a whole county as
  "Walker County"; a compass word only when nothing better exists ("North Fulton").
- name the area for what is actually in it (largest places by residents), not for places outside it.
- at most 44 characters; plain ASCII; no IDs; no digits unless part of a real name.
- unique within the metro: a sub-district name must differ from every other sub-district name in the metro (those
  already used and the ones you give); a district name must differ from every other district and sub-metro name.
  A sub-district should not repeat its own district's exact name. Where a district's sub-district says FIXME, name the
  district from the sub-districts' contents.

Use your own knowledge of US geography; browse only if unsure of a specific local fact. Keep any working files in your
own new folder under /tmp/claude-0/-home-user-EconomicAtlas/c0111f4e-2fb8-526e-8c11-1d498c943f69/scratchpad/ (other
agents use that scratchpad too).

Output: a CSV (UTF-8, header) at the path in your task, columns exactly `cbsa,level,id,action,name,move_to,note`, one row
per NAME line: level = sd or district, action = name, move_to empty, note optional (under 200 characters).
Check before finishing that every NAME line has exactly one row and the uniqueness rules hold. Reply with a one-line summary.
