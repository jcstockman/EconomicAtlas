"""Census of Governments finance item codes -> Public Finance fields (docs/specs/pillar-expansion.md, stage 6).

Codes from the Government Finance and Employment Classification Manual (Census, 2006): the first character is the kind
(T taxes, A current charges and utility/liquor revenue, U miscellaneous general revenue, B/C/D intergovernmental revenue
from the federal government / the state / other local governments, E current operations, F construction, I interest,
J assistance and subsidies, L/M/Q intergovernmental expenditure to the state / other local governments / school
districts, 19U..64V debt), the next two the function. Summing the local governments of an area counts revenue from
other local governments (D) and payments to them (M, Q) once: neither is counted, as in Census's local totals.
"""

FUNC = {   # direct general expenditure by function (E, F, I89, J): field -> function codes
    "x_k12": ["12"], "x_higher": ["16", "18"], "x_oth_edu": ["19", "21"], "x_library": ["52"],
    "x_welfare": ["67", "68", "74", "75", "77", "79"], "x_hospital": ["36", "38"], "x_health": ["32"],
    "x_highway": ["44", "45"], "x_air": ["01"], "x_parking": ["60"], "x_port": ["87"], "x_transit_sub": ["47"],
    "x_police": ["62"], "x_fire": ["24"], "x_correction": ["04", "05"], "x_inspect": ["66"],
    "x_natres": ["54", "55", "56", "59"], "x_parks": ["61"], "x_housing": ["50"], "x_sewer": ["80"], "x_solid": ["81"],
    "x_finadmin": ["23"], "x_judicial": ["25"], "x_buildings": ["31"], "x_oth_admin": ["26", "29"],
    "x_other": ["03", "22", "30", "89"],
}
UTIL = ["91", "92", "93", "94"]


def classify(code):
    """[(field, sign)] the item code adds to (amounts in $ thousands)."""
    k, f = code[0], code[1:]
    out = []
    if code in ("19U", "29U", "39U", "49U", "61V", "64V"):
        return [({"19U": "debt_lt_beg", "29U": "debt_issued", "39U": "debt_retired", "49U": "debt_lt", "61V": "debt_st_beg",
                  "64V": "debt_st"}[code], 1)]
    if k == "T":
        n = int(f)
        sub = "tax_prop" if n == 1 else "tax_gsales" if n == 9 else "tax_ssales" if 10 <= n <= 19 else \
              "tax_inc" if n in (40, 41) else "tax_other"
        return [("tax", 1), (sub, 1), ("rev_own", 1), ("rev_gen", 1)]
    if k == "A":
        if f in UTIL:
            return [("rev_util", 1)]
        if f == "90":
            return [("rev_liquor", 1)]
        return [("charges", 1), ("rev_own", 1), ("rev_gen", 1)]
    if k == "U":
        return [("misc", 1), ("rev_own", 1), ("rev_gen", 1)]
    if k == "B":
        return [("aid_fed", 1), ("rev_gen", 1)]
    if k == "C":
        return [("aid_state", 1), ("rev_gen", 1)]
    if k == "D":
        return [("aid_local", 1)]   # shown for a single government only; not summed into revenue
    if k == "Y":
        return [("rev_ins", 1)]
    if k in "EFIJ":
        if k == "I" and f in UTIL:
            return [("x_utility", 1), ("exp_dir", 1)]
        if f in UTIL:
            return [("x_utility", 1), ("exp_dir", 1)] + ([("cap", 1)] if k == "F" else [])
        if f == "90":
            return [("x_liquor", 1), ("exp_dir", 1)]
        fld = "x_interest" if code == "I89" else next((x for x, fs in FUNC.items() if f in fs), "x_other")
        out = [(fld, 1), ("exp_gen", 1), ("exp_dir", 1)]
        if k == "F":
            out += [("cap_gen", 1), ("cap", 1)]
        return out
    if k == "L":
        return [("x_to_state", 1)]
    if k in "MQ":
        return [("x_to_local", 1)]
    return [("unclassified", 1)]
