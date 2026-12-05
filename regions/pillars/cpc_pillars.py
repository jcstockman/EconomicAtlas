"""The patent technology map (docs/specs/pillar-expansion.md, stage 3; decided 2026-12-05).

Innovation & Venture's invention component is dissolved: each patent's fractional inventor credit goes to the pillar its
primary current CPC class (3 characters, PatentsView) belongs to. The map is written out class by class so it can be
checked; any class not listed is Manufacturing's ("machinery, materials and other manufactured goods").
  tech          computing, communication, electronics, semiconductors, information storage, optics and photolithography,
                displays, signalling and checking devices, acoustics and speech, ICT for specific fields, microstructures
  health        medical or veterinary science, organic chemistry (mostly drugs), biochemistry and microbiology,
                combinatorial chemistry
  energy        agriculture (Energy & Resources holds farming), power generation, conversion and distribution, earth
                drilling and mining, petroleum and gas, wind and water motors, nuclear engineering, steam generation,
                fertilisers, gas and liquid storage and distribution
  industrial    everything else: measuring and testing, vehicles, machinery and engines, materials and chemistry, building,
                consumer goods, food, and patents with no CPC class
"""
TECH = {"G06": "Computing", "H04": "Electric communication", "H01": "Electric elements (semiconductors, antennas, batteries)",
        "H10": "Semiconductor devices", "G11": "Information storage", "H03": "Electronic circuitry", "G16": "ICT for specific fields",
        "G07": "Checking devices", "G08": "Signalling", "G09": "Education, cryptography, displays", "G10": "Acoustics and speech",
        "H05": "Electric techniques n.e.c. (circuit boards)", "G02": "Optics", "G03": "Photography and photolithography", "B81": "Microstructures (MEMS)"}
HEALTH = {"A61": "Medical or veterinary science", "C07": "Organic chemistry", "C12": "Biochemistry and microbiology", "C40": "Combinatorial technology"}
ENERGY = {"A01": "Agriculture, forestry and fishing", "H02": "Electric power generation and conversion", "E21": "Earth drilling and mining",
          "C10": "Petroleum, gas and coke", "F03": "Wind, water and spring motors", "G21": "Nuclear engineering", "F22": "Steam generation",
          "C05": "Fertilisers", "F17": "Storing and distributing gases and liquids"}
PILLARS = ("tech", "health", "industrial", "energy")


def owner(cls):
    """The pillar a 3-character CPC class belongs to."""
    return "tech" if cls in TECH else "health" if cls in HEALTH else "energy" if cls in ENERGY else "industrial"


def split(classes):
    """{class: patents} -> {pillar: patents}."""
    out = dict.fromkeys(PILLARS, 0.0)
    for c, v in classes.items():
        out[owner(c)] += v
    return out
