"""Whole counties with subareas (docs/specs/county-pieces.md, Subareas; added 2026-11-29).

Counties of 400k+ residents in metro areas of 1M+ that are not split into pieces get subareas too (regions/pieces/
build_subareas.py); their parent is the county itself, as for the nine counties kept whole as one piece. The pillar
builders treat them as single pieces: parents() lists them, and fill_qcew / fill_bea give them the county's own sector
figures where the builders read the piece files (which list pieces only).
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")


def parents():
    """Whole counties that are the parent of subareas (5-digit parent IDs in the subarea crosswalk)."""
    with open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")) as fh:
        return sorted({r["piece_id"] for r in csv.DictReader(fh) if len(r["piece_id"]) == 5})


def fill_qcew(q, pillars):
    """q {piece: {NAICS sector: jobs}} from qcew_2025_pieces_detail.csv: adds each whole-county parent's own QCEW 2025
    private jobs by sector (Labor's county sector file, suppressed cells filled from the county's undisclosed jobs)."""
    sec = json.load(open(os.path.join(pillars, "labor", "sectors.json")))
    for c in parents():
        if not q.get(c) and c in sec["rows"]:
            q[c] = {s: float(v) for s, v in zip(sec["sectors"], sec["rows"][c])}
    return q


def fill_bea(bea, table, lines):
    """bea {unit: {line: value}} from bea_pieces_detail.csv: adds each whole-county parent's published county lines."""
    want = set(parents())
    with open(os.path.join(R, "data", "bea_units.csv")) as fh:
        for r in csv.DictReader(fh):
            if r["unit_id"] in want and r["table"] == table and r["line"] in lines and r["value"] not in ("", None) and not bea.get(r["unit_id"], {}).get(r["line"]):
                bea.setdefault(r["unit_id"], {})[r["line"]] = float(r["value"])
    return bea
