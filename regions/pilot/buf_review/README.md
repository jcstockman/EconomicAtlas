# Buffalo review (2027-01-02)

The remaining reviews skip sub-metros (owner, 2027-01-01): districts, sub-districts and names only.

- `diag.py 15380`: first-pass diagnostics against release 3.56, with community detail and tested groupings
  (`diag_output.txt`; `probe.py` holds the groupings).
- `build.py OUT`: today and the draft (all three proposals: five districts in place of three, Buffalo 275k, Amherst,
  Tonawanda & Grand Island 233k, Cheektowaga, Lancaster & Clarence 189k, Southtowns 249k, Niagara County 209k unchanged;
  the Buffalo: East Side & South Buffalo sub-district, 155k, in two, Buffalo: East Side 80k and Buffalo: Downtown & South
  Buffalo 76k, renamed after the naming pass found Downtown and Larkinville in it). All units in one piece (the "pt" parts
  in today's diagnostics are zero-area slivers). Splitting the Southtowns (a 94k rural district) and Amherst (a long thin
  half) were tested and left out. Metrics and review JSON (`page/buf_review.json`). 14 sub-districts in place of 13.
- `naming_briefs.py`, `naming/`: the naming pass (one agent, two briefs: today's Buffalo, Kenmore & Tonawanda district;
  the rest). 43 areas briefed, 37 renamed, 23 flagged for a local check; plus one by hand: "Grand Island & Grandyle
  Village" is all Grand Island town (Grandyle Village lies in the Tonawanda area, now Sheridan Parkside & Grandyle
  Village), so it becomes Grand Island. Notes from the agent: checked against Open Data Buffalo planning-neighbourhood
  tags, "Kensington-Bailey (Southwest)" is Hamlin Park & Fillmore-Leroy and "Broadway Fillmore (Southwest)" is Downtown &
  Larkinville; repeated place names were mostly not real (Town of Lancaster, Angola & Derby, Lewiston); Williamsville is
  split three ways (landmark qualifiers, low confidence); the Niagara Falls and Town of Tonawanda names are the least
  certain. Web fetch was blocked for the agent on most sites.
- `page/`: the review page (artifact "Buffalo boundaries review", https://claude.ai/artifact/QTGhzbQx9yXd54CZFPJb7W,
  db-backed review sheet, collection `notes`).
