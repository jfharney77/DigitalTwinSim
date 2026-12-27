"""Dell's rules for the PowerEdge R360, transcribed as data, and the pure
functions that read them.

The R360 is a one-socket 1U server that is mostly bought for a room that is
not a data hall: a branch office's comms closet, a shop's back room. Dell's
manual turns that room into hard rules. Every rule here is one sentence of a
Dell page, carried with the table or section it came from, the URL, and
whether this twin's author read it (``verified``):

* **Dell US product page** (``PRODUCT_URL``, read 2026-12-10): the eighteen
  processors and their TDPs, the two supply families and their voltage
  wording ("200-240V ONLY, not for 100-120V outlet"), the A3 (40C) and A4
  (45C) options, the NVIDIA A2 GPU.
* **Installation and Service Manual**, dell.com support pages read
  2026-12-10: environmental specifications (Tables 1 to 4: the three ASHRAE
  classes, "reduced by 1°C/300 m ... above 900 m" on all three, 3,048 m,
  the gradient limits), the thermal restriction matrix (Tables 3 and 4: fans
  and heat sink by configuration, 35 °C) and the "ASHRAE A3/A4 environment"
  list (no table number on the page).
* **Technical Guide, Rev. A03** (``GUIDE_URL``): Dell's server refused this
  twin's reader (HTTP 403). The catalog spec (DCI-102) quotes it as giving
  A3 a slope of 1 °C per 175 m and A4 1 °C per 125 m. Those two figures are
  carried as a second, *unverified* reading (``slopes="guide"``) and never
  used unless asked for.

The two Dell documents disagree, and the twin says so rather than choosing
quietly: the manual's tables give 300 m per degree for every class, the
guide (as quoted) a steeper slope for the hotter classes; and the manual's
A3/A4 section says derating starts at 950 m where its own Tables 1 to 3 say
900 m. The twin derates from 900 m, the tables' figure.

Pure: no I/O, no clock, no randomness (AST-checked in ``tests/test_rules.py``).
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import Cell, EnvClass, Matrix, build_ceiling, build_verdict, class_max_c

PRODUCT_URL = "https://www.dell.com/en-us/shop/ipovw/poweredge-r360"
ISM_ENV_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r360/r360_ism/environmental-specifications?guid=guid-b37de606-f941-479c-b5e4-349199f021d4&lang=en-us"
ISM_MATRIX_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r360/r360_ism/thermal-restriction-matrix?guid=guid-c019fb75-3ad4-4b91-a6bf-04f8a339696e&lang=en-us"
ISM_AIR_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r360/r360_ism/thermal-air-restrictions?guid=guid-ba3a8589-5519-40c6-accb-a39feeab1b6e&lang=en-us"
GUIDE_URL = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r360-technical-guide.pdf"
READ_ON = "2026-12-10"


class Cpu(NamedTuple):
    model: str
    family: str     # "Xeon 6", "Xeon E" or "Pentium"
    cores: int
    tdp_watts: int  # the product page's figure


#: Every processor the US product page listed on 2026-12-10, in its order.
CPUS: tuple[Cpu, ...] = (
    Cpu("6315P", "Xeon 6", 4, 55),
    Cpu("6325P", "Xeon 6", 4, 55),
    Cpu("6333P", "Xeon 6", 6, 65),
    Cpu("6337P", "Xeon 6", 6, 80),
    Cpu("6349P", "Xeon 6", 6, 95),
    Cpu("6353P", "Xeon 6", 8, 65),
    Cpu("6357P", "Xeon 6", 8, 80),
    Cpu("6369P", "Xeon 6", 8, 95),
    Cpu("6377P", "Xeon 6", 12, 95),
    Cpu("E-2414", "Xeon E", 4, 55),
    Cpu("E-2434", "Xeon E", 4, 55),
    Cpu("E-2436", "Xeon E", 6, 65),
    Cpu("E-2456", "Xeon E", 6, 80),
    Cpu("E-2468", "Xeon E", 8, 65),
    Cpu("E-2478", "Xeon E", 8, 80),
    Cpu("E-2486", "Xeon E", 6, 95),
    Cpu("G7400", "Pentium", 2, 46),
    Cpu("G7400T", "Pentium", 2, 35),
)
CPU_BY_MODEL = {c.model: c for c in CPUS}

#: The manual's Table 3 and 4 columns: "Config 1: With riser", "Config 2:
#: With N1-BOSS", "Config 3: Without riser and N1-BOSS".
SLOTS = ("riser", "boss", "none")
SLOT_LABEL = {
    "riser": "Butterfly riser (Config 1)",
    "boss": "BOSS-N1 boot module (Config 2)",
    "none": "Neither riser nor BOSS-N1 (Config 3)",
}
#: Table 3 (without GPU): the fans each configuration takes.
SLOT_FANS = {"riser": "4 x STD", "boss": "1 x Silver + 3 x STD", "none": "3 x STD"}
FAN_TIERS = ("3 x STD", "4 x STD", "1 x Silver + 3 x STD")

#: Peripheral cards, as the A3/A4 list sorts them.
CARDS = ("none", "dell-le25", "over25")
CARD_LABEL = {
    "none": "No peripheral card",
    "dell-le25": "A Dell-qualified card of 25 W or less",
    "over25": "A card over 25 W, or not Dell-qualified",
}

PSU_TYPES = ("600-platinum", "700-titanium")
PSU_LABEL = {
    "600-platinum": "600 W Platinum, MM (100-240Vac)",
    "700-titanium": "700 W Titanium, MM HLAC (200-240V ONLY, not for 100-120V outlet)",
}
PSU_WATTS = {"600-platinum": 600, "700-titanium": 700}
#: The lowest outlet voltage each supply takes, from the product page wording.
PSU_MIN_VOLTS = {"600-platinum": 100, "700-titanium": 200}
OUTLETS = (120, 230)
PSU_COUNTS = (1, 2)

#: Manual Table 4: "3,048 meters (10,000 feet)".
MAX_ALTITUDE_M = 3048
DERATE_ABOVE_M = 900          # Tables 1 to 3
DERATE_ABOVE_M_A3A4_TEXT = 950  # the A3/A4 section's own sentence
#: Table 4: "20°C in an hour ... and 5°C in 15 minutes".
GRADIENT_C_PER_HOUR = 20.0
GRADIENT_C_PER_15_MIN = 5.0
#: A2 GPU, product page: "NVIDIA Ampere A2, PCIe, 60W, ... Low Profile GPU".
A2_GPU_WATTS = 60
#: Table 3: the 1U STD heat sink for TDP of 80 W or less, Performance at 95 W.
STD_HEATSINK_MAX_W = 80
#: A3/A4 list: "CPU TDP greater than 80 W is not supported."
A3A4_CPU_MAX_W = 80

SLOPE_READINGS = ("manual", "guide")


class Rule(NamedTuple):
    """One sentence of a Dell page that the configurator applies."""

    id: str
    source: str     # the table or section
    quote: str      # Dell's words, verbatim where ``verified``
    url: str
    verified: bool  # read by this twin's author on ``READ_ON``


_ISM_TABLES = "Installation and Service Manual"
RULES: dict[str, Rule] = {r.id: r for r in (
    Rule("a2-range", f"{_ISM_TABLES}, Table 1",
         "10–35°C (50–95°F) with no direct sunlight on the equipment", ISM_ENV_URL, True),
    Rule("a3-range", f"{_ISM_TABLES}, Table 2",
         "5–40°C (41–104°F) with no direct sunlight on the equipment", ISM_ENV_URL, True),
    Rule("a4-range", f"{_ISM_TABLES}, Table 3",
         "5–45°C (41–113°F) with no direct sunlight on the equipment", ISM_ENV_URL, True),
    Rule("derate-manual", f"{_ISM_TABLES}, Tables 1 to 3",
         "Maximum temperature is reduced by 1°C/300 m (1.8°F/984 ft) above 900 m (2953 ft).",
         ISM_ENV_URL, True),
    Rule("derate-guide", "Technical Guide Rev. A03, Tables 36 to 38 (as quoted by DCI-102)",
         "A3: -1 °C per 175 m; A4: -1 °C per 125 m, above 900 m", GUIDE_URL, False),
    Rule("derate-950", f"{_ISM_TABLES}, ASHRAE A3/A4 environment",
         "The operating temperature is for a maximum altitude of 950 m for ASHRAE A3/A4 Cooling.",
         ISM_AIR_URL, True),
    Rule("max-altitude", f"{_ISM_TABLES}, Table 4", "3,048 meters (10,000 feet)", ISM_ENV_URL, True),
    Rule("gradient", f"{_ISM_TABLES}, Table 4",
         "20°C in an hour* (36°F in an hour) and 5°C in 15 minutes (9°F in 15 minutes)",
         ISM_ENV_URL, True),
    Rule("matrix-heatsink", f"{_ISM_TABLES}, Table 3",
         "≤80 W: 1U STD heat sink; 95 W: 1U Performance heat sink; max ambient 35 °C (95 °F)",
         ISM_MATRIX_URL, True),
    Rule("matrix-fans", f"{_ISM_TABLES}, Table 3",
         "With riser: 4 × STD fans; With N1-BOSS: 1 × Silver fan + 3 × STD fans; "
         "Without riser and N1-BOSS: 3 × STD fans", ISM_MATRIX_URL, True),
    Rule("gpu-no-riser", f"{_ISM_TABLES}, Table 4 (with GPU)",
         "Config 3: Without riser and N1-BOSS: Not supported", ISM_MATRIX_URL, True),
    Rule("gpu-slot2", f"{_ISM_TABLES}, Table 4 note",
         "When A2 GPU card is populated, PCIe slot 2 has to be populated or should have a blank installed.",
         ISM_MATRIX_URL, True),
    Rule("a3a4-cpu", f"{_ISM_TABLES}, ASHRAE A3/A4 environment",
         "CPU TDP greater than 80 W is not supported.", ISM_AIR_URL, True),
    Rule("a3a4-boss", f"{_ISM_TABLES}, ASHRAE A3/A4 environment",
         "BOSS-N1 (M.2) module is not supported.", ISM_AIR_URL, True),
    Rule("a3a4-gpu", f"{_ISM_TABLES}, ASHRAE A3/A4 environment",
         "A2 GPU card is not supported.", ISM_AIR_URL, True),
    Rule("a3a4-cards", f"{_ISM_TABLES}, ASHRAE A3/A4 environment",
         "Non-Dell qualified peripheral cards and/or peripheral cards greater than 25 W are not supported.",
         ISM_AIR_URL, True),
    Rule("a3a4-psu", f"{_ISM_TABLES}, ASHRAE A3/A4 environment",
         "Two PSUs are required in redundant mode.", ISM_AIR_URL, True),
    Rule("psu-600", "Dell US product page, power supply",
         "Dual, (1+1) Redundant, Hot-Plug Power Supply, 600W MM (100-240Vac)", PRODUCT_URL, True),
    Rule("psu-700-hlac", "Dell US product page, power supply",
         "Dual, (1+1)Fully Redundant, H-P PSU, 700W MM HLAC (200-240V ONLY, not for 100-120V outlet) Titanium",
         PRODUCT_URL, True),
    Rule("store-classes", "Dell US product page, thermal options",
         "ASHRAE A3, 40C ambient environment / ASHRAE A4, 45C ambient environment / "
         "Requires 30C or less Ambient Temp", PRODUCT_URL, True),
)}

#: Which rule refuses each part at A3 and A4, by the part id below.
_A3A4_RULE = {"cpu-95": "a3a4-cpu", "slot-boss": "a3a4-boss", "gpu-a2": "a3a4-gpu",
              "card-over25": "a3a4-cards", "psu-1": "a3a4-psu"}


def _cell(rule_id: str, verdict: str, note: str = "") -> Cell:
    return Cell(verdict, note or RULES[rule_id].quote, RULES[rule_id].source)


def _classes(reading: str) -> tuple[EnvClass, ...]:
    if reading == "manual":
        slopes = {"A2": 300, "A3": 300, "A4": 300}
        tables = {k: f"{_ISM_TABLES}, Table {n}" for k, n in (("A2", 1), ("A3", 2), ("A4", 3))}
    else:
        slopes = {"A2": 300, "A3": 175, "A4": 125}
        tables = {k: RULES["derate-guide"].source for k in ("A2", "A3", "A4")}
    return (
        EnvClass("A2", 10, 35, DERATE_ABOVE_M, slopes["A2"], tables["A2"]),
        EnvClass("A3", 5, 40, DERATE_ABOVE_M, slopes["A3"], tables["A3"]),
        EnvClass("A4", 5, 45, DERATE_ABOVE_M, slopes["A4"], tables["A4"]),
    )


def _parts() -> dict[str, dict[str, Cell]]:
    """Every part a build can name, by class. A2 is Table 3 or 4 read at
    35 °C; A3 and A4 add the A3/A4 list."""
    parts: dict[str, dict[str, Cell]] = {}

    def row(part: str, a2: Cell, refused_hot: bool) -> None:
        hot = _cell(_A3A4_RULE[part], "not-supported") if refused_hot else a2
        parts[part] = {"A2": a2, "A3": hot, "A4": hot}

    row("cpu-le80", _cell("matrix-heatsink", "heatsink:1U STD", "TDP ≤ 80 W: 1U STD heat sink"), False)
    parts["cpu-le80"]["A3"] = parts["cpu-le80"]["A4"] = _cell(
        "a3a4-cpu", "heatsink:1U STD", "TDP ≤ 80 W: allowed in A3 and A4")
    row("cpu-95", _cell("matrix-heatsink", "heatsink:1U Performance", "95 W: 1U Performance heat sink"), True)
    for slot in SLOTS:
        part = f"slot-{slot}"
        a2 = _cell("matrix-fans", f"fan:{SLOT_FANS[slot]}", f"{SLOT_LABEL[slot]}: {SLOT_FANS[slot]} fans")
        if slot == "boss":
            row(part, a2, True)
        else:
            parts[part] = {"A2": a2, "A3": a2, "A4": a2}
    row("gpu-a2", _cell("gpu-slot2", "std"), True)
    #: Table 4: with a GPU, Config 3 is not supported in any class.
    refused = _cell("gpu-no-riser", "not-supported")
    parts["gpu-a2-no-riser"] = {"A2": refused, "A3": refused, "A4": refused}
    parts["card-none"] = {k: Cell("std", "no card", RULES["a3a4-cards"].source) for k in ("A2", "A3", "A4")}
    ok = _cell("a3a4-cards", "std", "Dell-qualified and 25 W or less: allowed")
    parts["card-dell-le25"] = {"A2": ok, "A3": ok, "A4": ok}
    row("card-over25", Cell("std", "no A2 rule found for card watts", RULES["a3a4-cards"].source), True)
    row("psu-1", Cell("std", "one supply: no A2 rule", RULES["a3a4-psu"].source), True)
    two = _cell("a3a4-psu", "std", "two supplies in redundant mode")
    parts["psu-2"] = {"A2": two, "A3": two, "A4": two}
    return parts


_PARTS = _parts()
MATRICES: dict[str, Matrix] = {
    reading: Matrix(
        product="PowerEdge R360",
        source=("Installation and Service Manual (dell.com, read 2026-12-10)" if reading == "manual"
                else "Technical Guide Rev. A03 slopes as quoted by DCI-102 (not re-read: HTTP 403)"),
        classes=_classes(reading),
        parts=_PARTS,
        ceilings={},
        fan_tiers=FAN_TIERS,
    )
    for reading in SLOPE_READINGS
}
CLASS_IDS = ("A2", "A3", "A4")


class Build(NamedTuple):
    cpu: str
    slot: str
    gpu: bool
    card: str
    psus: int
    psu_type: str
    outlet_v: int
    altitude_m: int
    slopes: str = "manual"


DEFAULT_BUILD = Build("6377P", "boss", False, "none", 2, "600-platinum", 120, 0, "manual")


def check(build: Build) -> Build:
    """``KeyError`` for anything the tables do not name, or outside them."""
    CPU_BY_MODEL[build.cpu]
    for value, allowed in ((build.slot, SLOTS), (build.card, CARDS), (build.psus, PSU_COUNTS),
                           (build.psu_type, PSU_TYPES), (build.outlet_v, OUTLETS),
                           (build.slopes, SLOPE_READINGS)):
        if value not in allowed:
            raise KeyError(value)
    if not 0 <= build.altitude_m <= MAX_ALTITUDE_M:
        raise KeyError(build.altitude_m)
    return build


def parts_of(build: Build) -> list[str]:
    """The part ids of a build, in the order the configurator lists them."""
    cpu = "cpu-95" if CPU_BY_MODEL[build.cpu].tdp_watts > A3A4_CPU_MAX_W else "cpu-le80"
    parts = [cpu, f"slot-{build.slot}"]
    if build.gpu:
        parts.append("gpu-a2-no-riser" if build.slot == "none" else "gpu-a2")
    parts += [f"card-{build.card}", f"psu-{build.psus}"]
    return parts


def outlet_ok(build: Build) -> bool:
    """The product page: the 700 W Titanium is "200-240V ONLY, not for
    100-120V outlet"; the 600 W Platinum takes 100-240 Vac."""
    return build.outlet_v >= PSU_MIN_VOLTS[build.psu_type]


class Finding(NamedTuple):
    rule: str
    verdict: str   # "blocks" | "refuses" | "allows" | "note"
    text: str


def blocking(build: Build, class_id: str) -> list[str]:
    """Every part that the class refuses for this build (not just the
    strictest one): the configurator names them all."""
    m = MATRICES[build.slopes]
    return [p for p in parts_of(build) if build_verdict(m, [p], class_id).refused]


def highest_class(build: Build) -> str:
    """"A4", "A3", "A2", or "" when no class takes the build."""
    return build_ceiling(MATRICES[build.slopes], parts_of(build), build.altitude_m).class_id


def ceiling_c(build: Build) -> float | None:
    """The build's inlet limit at its altitude: its highest class, derated."""
    return build_ceiling(MATRICES[build.slopes], parts_of(build), build.altitude_m).limit_c


def class_ceiling_c(class_id: str, altitude_m: float, slopes: str = "manual") -> float:
    cls = next(c for c in MATRICES[slopes].classes if c.id == class_id)
    return class_max_c(cls, altitude_m)


def meeting_altitude_m(a: str, b: str, slopes: str) -> float | None:
    """Where two classes' derated ceilings meet, or None if they never do
    (equal slopes)."""
    ca = next(c for c in MATRICES[slopes].classes if c.id == a)
    cb = next(c for c in MATRICES[slopes].classes if c.id == b)
    da, db = 1 / ca.derate_m_per_c, 1 / cb.derate_m_per_c
    if da == db:
        return None
    return DERATE_ABOVE_M + (cb.max_c - ca.max_c) / (db - da)


_BLOCK_TEXT = {
    "cpu-95": "the {tdp} W processor",
    "slot-boss": "the BOSS-N1 boot module",
    "gpu-a2": "the A2 GPU",
    "card-over25": "the card over 25 W",
    "psu-1": "the single supply",
}


def findings(build: Build) -> list[Finding]:
    """Every rule that binds this build, in the configurator's order."""
    cpu = CPU_BY_MODEL[build.cpu]
    out: list[Finding] = []
    big = cpu.tdp_watts > STD_HEATSINK_MAX_W
    out.append(Finding("matrix-heatsink", "allows",
                       f"Xeon {cpu.model} at {cpu.tdp_watts} W takes the 1U "
                       f"{'Performance' if big else 'STD'} heat sink, up to 35 °C."))
    out.append(Finding("matrix-fans", "allows",
                       f"{SLOT_LABEL[build.slot]}: {SLOT_FANS[build.slot]} fans."))
    if build.gpu and build.slot == "none":
        out.append(Finding("gpu-no-riser", "refuses",
                           "An A2 GPU with neither riser nor BOSS-N1 is not supported in any room."))
    elif build.gpu:
        out.append(Finding("gpu-slot2", "note", "Slot 2 must hold a card or a blank beside the A2 GPU."))
    hot = set(blocking(build, "A3"))
    for part, rule in _A3A4_RULE.items():
        if part in hot or (part == "gpu-a2" and "gpu-a2-no-riser" in hot):
            what = _BLOCK_TEXT[part].format(tdp=cpu.tdp_watts)
            out.append(Finding(rule, "blocks", f"A3 and A4: {what} is not supported."))
    if outlet_ok(build):
        out.append(Finding("psu-700-hlac" if build.psu_type == "700-titanium" else "psu-600", "allows",
                           f"{PSU_LABEL[build.psu_type]} on a {build.outlet_v} V outlet."))
    else:
        out.append(Finding("psu-700-hlac", "refuses",
                           f"The 700 W Titanium supply is 200-240 V only, and the outlet is {build.outlet_v} V."))
    if build.altitude_m > DERATE_ABOVE_M:
        out.append(Finding("derate-manual" if build.slopes == "manual" else "derate-guide", "note",
                           f"At {build.altitude_m:,} m every ceiling is derated."))
        if build.altitude_m <= DERATE_ABOVE_M_A3A4_TEXT:
            out.append(Finding("derate-950", "note",
                               "Between 900 and 950 m the manual's A3/A4 section and its tables disagree; "
                               "the twin derates from the tables' 900 m."))
    return out


def refused(build: Build) -> bool:
    return highest_class(build) == "" or not outlet_ok(build)
