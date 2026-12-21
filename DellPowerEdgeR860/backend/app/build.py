"""A build's watts from its parts, and its draw at the wall.

Pure: no IO, no clock, no randomness.

A build is processors, DIMMs, drives, cards, fans and the board. Only the
processors' watts are sourced: the TDP, which Intel's specification page and
Table 3 of Dell's R860 Technical Guide both print (read 2026-12-19). Every
other wattage is this twin's estimate and is tagged so; Dell publishes no
power figure for a build on the pages read. The verdict's sensitivity to those estimates is served beside it
(``estimate_scale_at_flip``).

TDP is Intel's thermal design figure, used here as the processor's planning
watts. A processor can draw more than its TDP for short periods.

The 25 W booked for a PCIe card is an estimate with a ceiling behind it: the
guide's air-cooling rules (Tables 46 and 47) do not support cards above 25 W.

Wall watts are an estimate. At 200 to 240 V the curve is Dell's own efficiency
targets by load (Technical Guide, Table 33), which sit at or above the
80 PLUS minimum for each supply's class; the table does not name a voltage
and the twin assumes it is the high line. At 100 to 120 V Dell gives no
efficiency and the programme has no redundant-supply table at 115 V, so the
115 V non-redundant minimum of the same class stands in.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import eightyplus

from .supplies import EFFICIENCY, LINE_VOLTS, SUPPLIES, single_supply_watts

INTEL_8490H = "Intel: Xeon Platinum 8490H specifications, TDP 350 W, 60 cores; Dell R860 Technical Guide, Table 3 (both read 2026-12-19)"
INTEL_6418H = "Intel: Xeon Gold 6418H specifications, TDP 185 W, 24 cores; Dell R860 Technical Guide, Table 3 (both read 2026-12-19)"
ESTIMATE = "estimate: Dell publishes no figure for this part on the pages read"
CARD_ESTIMATE = (
    "estimate, at the 25 W ceiling Dell's air-cooling rules set for a card "
    "(R860 Technical Guide, Tables 46 and 47)"
)
#: Dell prints a DIMM's watts for another server: 7.7 W for a 64 GB RDIMM at
#: 5200 MT/s and 12 W for one at 4800 MT/s (R760xs service manual, thermal
#: restriction matrix, Table 3, as read for DellPowerEdgeR760xs on 2026-12-10).
#: The twin books the lower, rounded up; :data:`DIMM_HIGH_W` is the other end.
DIMM_ESTIMATE = (
    "estimate: Dell gives no DIMM power for the R860; its R760xs manual prints "
    "7.7 W to 12 W for a 64 GB RDIMM (read 2026-12-10)"
)
DIMM_W = 8
DIMM_HIGH_W = 12
#: The front chassis both builds use: their drives are NVMe and few.
LAYOUT = "16n"

SOCKETS = 4
CHANNELS_PER_SOCKET = 8  # Intel, both parts
DIMM_GB = 64


class Part(NamedTuple):
    id: str
    label: str
    qty: int
    watts_each: float
    tag: str       # "source" or "estimate"
    source: str

    @property
    def watts(self) -> int:
        return round(self.qty * self.watts_each)


class Build(NamedTuple):
    id: str
    label: str
    summary: str
    supply_id: str
    cores_per_processor: int
    parts: tuple[Part, ...]

    def part(self, part_id: str) -> Part:
        return next(p for p in self.parts if p.id == part_id)


BUILDS: dict[str, Build] = {b.id: b for b in (
    Build(
        "light", "Light build",
        "Four 24-core processors, 32 DIMMs, four NVMe drives and two cards.",
        "1400", 24,
        (
            Part("cpu", "Xeon Gold 6418H processor", 4, 185, "source", INTEL_6418H),
            Part("dimm", "64 GB DDR5 RDIMM", 32, DIMM_W, "estimate", DIMM_ESTIMATE),
            Part("drive", "2.5-inch NVMe drive", 4, 12, "estimate", ESTIMATE),
            Part("card", "PCIe card", 2, 25, "estimate", CARD_ESTIMATE),
            Part("fan", "fan, at this load", 6, 12, "estimate", ESTIMATE),
            Part("board", "system board, iDRAC, boot module and network card", 1, 60,
                 "estimate", ESTIMATE),
        ),
    ),
    Build(
        "full", "Full four-socket build",
        "Four 60-core processors, all 64 DIMM slots, eight NVMe drives and four cards.",
        "2400", 60,
        (
            Part("cpu", "Xeon Platinum 8490H processor", 4, 350, "source", INTEL_8490H),
            Part("dimm", "64 GB DDR5 RDIMM", 64, DIMM_W, "estimate", DIMM_ESTIMATE),
            Part("drive", "2.5-inch NVMe drive", 8, 12, "estimate", ESTIMATE),
            Part("card", "PCIe card", 4, 25, "estimate", CARD_ESTIMATE),
            Part("fan", "fan, at this load", 6, 20, "estimate", ESTIMATE),
            Part("board", "system board, iDRAC, boot module and network card", 1, 60,
                 "estimate", ESTIMATE),
        ),
    ),
)}


def dc_watts(build: Build, estimate_scale: float = 1.0) -> int:
    """The build's planning watts at the supplies' outputs. ``estimate_scale``
    multiplies every estimated part and leaves the sourced ones alone."""
    return round(sourced_watts(build) + estimate_scale * estimated_watts(build))


def watts_at_dimm(build: Build, dimm_w: float) -> int:
    """The build's watts with another figure for each DIMM."""
    return round(dc_watts(build) + dimms(build) * (dimm_w - build.part("dimm").watts_each))


def sourced_watts(build: Build) -> int:
    return sum(p.watts for p in build.parts if p.tag == "source")


def estimated_watts(build: Build) -> int:
    return sum(p.watts for p in build.parts if p.tag == "estimate")


def estimate_scale_at_flip(build: Build, single_supply_w: int) -> float:
    """The multiple of the estimated parts at which the build's watts equal
    one supply's output: ``(supply - sourced) / estimated``."""
    return (single_supply_w - sourced_watts(build)) / estimated_watts(build)


def dimms(build: Build) -> int:
    return build.part("dimm").qty


def dimms_per_channel(build: Build) -> int:
    return dimms(build) // (SOCKETS * CHANNELS_PER_SOCKET)


def memory_gb(build: Build) -> int:
    return dimms(build) * DIMM_GB


# --- Wall draw (estimate) ----------------------------------------------------

def curve(supply_id: str, line: str) -> eightyplus.SupplyCurve:
    """The supply's efficiency curve: Dell's Table 33 targets at high line,
    the 115 V 80 PLUS minimum of the same class at low line."""
    supply = SUPPLIES[supply_id]
    if line == "low":
        return eightyplus.SupplyCurve(grade=supply.grade, input="115v-internal")
    row = eightyplus.certified(supply.grade, "230v-redundant")
    return eightyplus.SupplyCurve(
        grade=supply.grade, input="230v-redundant",
        light_load=tuple(t for t in supply.targets if t[0] < min(row)),
        light_load_source=EFFICIENCY, light_load_estimated=False,
        above_minimum=tuple((x, y) for x, y in supply.targets if x in row and y > row[x]),
        above_minimum_reason=EFFICIENCY,
    )


def efficiency(supply_id: str, line: str, per_supply_w: float) -> float:
    """The supply's efficiency at this load, as a fraction. The load is a
    share of what the supply gives at this voltage."""
    supply = SUPPLIES[supply_id]
    one = single_supply_watts(supply_id, line)
    if one is None:
        raise ValueError(f"the {supply.label} supply is not rated at this voltage")
    return eightyplus.efficiency(curve(supply_id, line), min(1.0, per_supply_w / one))


def wall(carried_w: int, supply_id: str, line: str, present: int) -> tuple[float, int, float]:
    """Efficiency, total wall watts and amps on each feed when ``present``
    supplies share ``carried_w`` equally."""
    if present == 0 or carried_w == 0:
        return 0.0, 0, 0.0
    each = carried_w / present
    eff = efficiency(supply_id, line, each)
    watts = carried_w / eff
    return eff, round(watts), watts / present / LINE_VOLTS[line]
