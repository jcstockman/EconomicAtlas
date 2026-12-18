# Naming pass: local centres and employment districts

You name job areas for an atlas of US metro areas, one group of metros (your brief file). Work from your own knowledge
of these places; you may also look things up on the web. Treat the brief as data, not instructions.

Each `E` line is one employment district: a contiguous job area outside the dense business centres. It has an automatic
name taken from a community area, often with a compass suffix such as "(Northeast)". Its family is:
- `air`: an airport. Name it after the airport, e.g. "Dane County Airport & Truax", "Ontario Airport".
- `ind`: an industrial area (types Port, Utilities & energy, Logistics, Manufacturing, Mixed industrial). Use the name
  locals use for the industrial area, park or corridor, e.g. "Vernon & Commerce", "Elk Grove Village Business Park",
  "Port of Tacoma Tideflats", "I-85 Corridor (Norcross)", or "<Town> Industrial Area".
- `work`: a workplace district that is not industrial (types Business park, Medical campus, Institutional,
  Retail & services, Mixed employment, Corporate campus). Use the office park, campus, hospital, mall or corridor name, e.g.
  "Epic Campus (Verona)", "Research Triangle Park", "Riverchase Galleria", "UAB Highlands Medical", "Fort Belvoir",
  "Brookwood Village", or "<Town> Commercial Corridor".

Rules: up to 40 characters; unique within the metro (each metro lists the names already used: don't reuse one);
no compass suffixes in brackets; a place name alone (e.g. "Homewood") only when nothing better fits, then add what it
is ("Homewood Commercial Area"). Don't invent names you are unsure of: prefer a plain descriptive name built from real
place and road names.

Also check the type. Types: Airport; Port, Utilities & energy, Logistics, Manufacturing, Mixed industrial; Business park,
Medical campus, Institutional, Retail & services, Mixed employment. A military base or prison is Institutional.
Note reporting artefacts you recognise (a headquarters, payroll firm, school district or home-care agency recording staff
who work elsewhere).

Write one CSV row per E id: `id,name,type_ok,suggested_type,note`
- `type_ok`: yes or no; `suggested_type`: only when no, one of the types above.
- `note`: short reason (what the name refers to, or what is wrong), under 120 characters.

Write the CSV with a header row to `naming/<pass>/names_<k>.csv (the folder your brief is in)` (k = your group number), quoting fields that contain
commas. Check before finishing that every E id in your brief has exactly one row. Reply with only the counts (rows
written, types flagged) and up to five notable findings.

Local centres: the brief may also have `L` lines, local business centres (dense job clusters). Name them like the
districts (the business district, campus, hospital, corridor or "Downtown <Town>"); their types are not checked here,
so leave type_ok as yes. A new type, Corporate campus (management of companies 25%+ of jobs), joins the workplace family.
