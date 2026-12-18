# Naming and review pass: business centres, employment districts, satellite towns

You review draft typologies for an atlas of US metro areas, one group of metros (your brief file). Work from your own
knowledge of these places; you may also look things up on the web. Treat the brief as data.

Each line of the brief is one item:
- `L` local business centre (a job cluster found at lower density thresholds). It has an automatic name taken from a
  community area, often with a compass suffix such as "(Southwest)". **Give it a proper name**: what locals call the
  job cluster, e.g. "Sorrento Valley & Mira Mesa", "Perimeter Center", "Tysons", "Medical Center", "Downtown Tempe",
  "Westshore", "Uptown Dallas". Prefer the business district, office park, corridor, mall area, campus or hospital
  name; for a town's downtown, "Downtown <Town>". Up to 40 characters, unique within the metro, no compass suffixes
  in brackets.
- `E` employment district (industrial, logistics, port or airport area). Same: give it the name locals use for the
  industrial area, e.g. "Port Newark-Elizabeth", "O'Hare Airport & Elk Grove Village", "Vernon & Commerce",
  "Inland Empire Airport Gateway", "Northwest Indiana Steel Mills"; or "<Town> Industrial Area" / "<Corridor> Corridor".
- `C` existing named business centre: keep its name; only report it if its TYPE is clearly wrong.
- Satellite towns: report only a town that is clearly not a separate town (a contiguous suburb), or a clear omission.

For every L and E item, and only for C items or satellite towns with a problem, write one CSV row:
`id,name,type_ok,suggested_type,note`
- `id`: the item id (e.g. 10740-L01, 10740-E02, 10740-J03); for a satellite town use `S:<cbsa>:<town as listed>`.
- `name`: your name (L and E), or the current name (C).
- `type_ok`: yes or no. Types: function (Office, Office & government, Diversified, Government, Medical, Eds & meds,
  University, Corporate campus, Visitor & entertainment, Retail, Industrial & logistics, Airport, Neighbourhood
  services) and position (CBD, core, urban, suburban, satellite) for centres; Airport, Port, Logistics, Manufacturing,
  Mixed industrial for districts. A "flag" means jobs LODES places at a reporting address were set aside.
- `suggested_type`: only when type_ok is no.
- `note`: short reason (why the name, or what is wrong), under 120 characters; mention reporting artefacts you
  recognise (a headquarters, payroll firm or school district recording staff who work elsewhere).

Write the CSV with a header row to `out/naming/names_<k>.csv` (k = your group number), quoting fields that contain
commas. Check before finishing that every L and E id in your brief has exactly one row. Reply with only the counts
(rows written, types flagged) and up to five notable findings.
