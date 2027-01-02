# Tulsa review (2027-01-02)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 46140`: first-pass diagnostics against release 3.58, with community detail and tested groupings
  (`diag_output.txt`; `probe.py` holds the groupings).
- `build.py OUT`: today and the draft. First draft (all three proposals): six districts in place of three, North Tulsa, Downtown &
  Midtown 173k, East & South Tulsa 236k, Sand Springs, Sapulpa & Creek County 112k, Broken Arrow, Bixby & Jenks 188k,
  Coweta, Wagoner & Okmulgee 131k, Owasso, Claremore & Skiatook 230k unchanged; two under the 160k guide, all above the
  floor; East Tulsa, 144k, in two, East Tulsa: Eastland & Longview 73k and East Tulsa: Southroads & Briarglen 71k). All
  units in one piece (the "pt" parts in today's diagnostics are zero-area slivers). Sand Springs with North Tulsa was
  tested and left Sapulpa and Creek County at 75k. Metrics and review JSON (`page/tul_review.json`). 14 sub-districts in
  place of 13. Verdict (2027-01-02): draft, all names, with the note "Keep Tulsa as a single district and consider
  recutting suburban into one fewer"; the owner chose the layout "Okmulgee west": four districts, Tulsa 409k (the city),
  Sand Springs, Sapulpa, Jenks & Okmulgee 232k, Broken Arrow, Coweta & Wagoner 198k, Owasso, Claremore & Skiatook 230k;
  East Tulsa still split. Stone Ridge meets the rest of East Tulsa only at corner points (as in today's East Tulsa), so
  the new sub-district carries an island note.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: today's Tulsa, Sand Springs & Sapulpa district;
  the rest). 31 areas briefed, 29 renamed, 18 flagged for a local check. Notes from the agent: Broken Arrow's seven areas
  take district names (Rose District, Battle Creek, Vandever, Indian Springs, Forest Ridge, Aspen Creek & Cedar Ridge,
  Nienhuis Park); the Catoosa shares in the briefs look inconsistent (Catoosa city does reach into Wagoner County);
  "Sperry & Turley" drops Skiatook although 42% of it is Skiatook city, because plain Skiatook goes to the Osage County
  area (left as drafted, flagged); misleading compass names corrected (Far North Tulsa is Gilcrease; Wagoner (East) lies
  west of Wagoner, now Porter & Fort Gibson Lake). Web fetch was blocked for the agent on most sites.
- `page/`: the review page (artifact "Tulsa boundaries review", https://claude.ai/artifact/C5aaLAhQyJhj5gFLpSCnGr,
  db-backed review sheet, collection `notes`).
