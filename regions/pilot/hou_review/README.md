# Houston review (2026-12-21)

Diagnostics on release 3.8 (`diag.py 26420`), a draft of the five proposals the owner asked for ("Draft all five"), a
naming pass and a review page (https://claude.ai/artifact/Sh7LrFb2YCtyMGidXdZwbf, notes in its `notes` collection).

- `build.py OUTDIR`: today and two drafts (`draft:mont`, `draft:east`: Liberty County with Conroe & East Montgomery,
  or with the east Harris district), metrics, page JSON.
- Draft: eight sub-metros along county lines and the inner city (Inner Houston; West Houston; North Harris; Montgomery
  & Liberty; Fort Bend County; Cy-Fair, Katy & Waller; East Harris & Bay Area; Galveston & Brazoria); Kingwood,
  Atascocita & Crosby apart from Greenspoint, Aldine & East Houston; Alief & Westchase apart from Uptown, Bellaire &
  Sharpstown; Montgomery in two districts; Klein & Louetta split (Bammel & Lincoln Green); Lake Houston to Atascocita,
  Huffman to Crosby & Highlands; Greenspoint with Aldine.
- Naming: four agents (`naming/brief_*.txt` -> `names_*.csv`), 252 areas, plus `names_fixes.csv` for 13 misplaced
  names outside the briefs (Downtown Houston, Jersey Village & Addicks, Memorial Villages, Dayton, Needville, Downtown
  Richmond and others). 265 proposals, 259 changed, 190 flagged to check.

Verdict (2026-12-21): draft, Liberty County with Conroe & East Montgomery, all names; note "Look at compactness of
inner sub-metros". Draft 2 (`draft('mont', 'ring')`): Inner Houston = Downtown, Third Ward & Sunnyside + Uptown,
Bellaire & Sharpstown (compactness 0.30 -> 0.56); West & Northwest Houston = Heights, Northside & Spring Branch +
Northwest Harris + Alief & Westchase (0.26 -> 0.45); spreads unchanged. Also tested: Alief with Cy-Fair/Katy (B),
the core with the Heights and Uptown (D, 1.54M), Uptown with Alief (E, F). Kingwood with Montgomery would make North
Harris more compact (0.29 -> 0.38) but crosses the county line; not taken.

Final (owner, 2026-12-21): "Use layout C" for north and east Harris after the compactness checks: Crosby, Highlands &
Barrett with the east Harris district; Huffman with Kingwood; Humble & Northeast Harris with Kingwood (the district
would otherwise fall under the floor): Kingwood, Humble & Atascocita; North & Northeast Harris = Greenspoint, Aldine &
East Houston + Kingwood, Humble & Atascocita (822k, compactness 0.47); Klein, Champions & Tomball with Cy-Fair, Katy &
Waller (1.25M); East Harris & Bay Area unchanged (978k). `build.py`'s `draft('mont', 'ring', 'C')`.
