"""The Dell Pro Tower's order arithmetic: parts, two supplies, one verdict.

Pure: no I/O, no clock, no randomness. An order is a processor, a graphics
card and a supply. ``planned_dc_w`` adds the order up at full load,
``verdict`` lets the supply accept or refuse it, and ``wall_w`` turns a DC
load into wall power on the supply's 80 PLUS curve.

Every wattage carries a tag:

``dell``      read on a Dell page (see ``sources.json``)
``maker``     read on the part maker's own page
``estimate``  this twin's figure; no page read for it gives one

What is from where, in short. Dell: the two supplies' ratings, the 65 W
of the Core Ultra processors, the card names.
Makers: 50 W for the RTX A400 and 145 W for the GeForce RTX 5060 (NVIDIA),
55 W for the Radeon RX 7400 (AMD). Estimates: the supplies' 80 PLUS grades,
60 W for the Core i3-14100, 65 W for the Core i5-14500 and i7-14700, 32 W
for the Radeon RX 6300 (AMD has no page for this OEM card), every "rest" row,
every share of a part's power a step draws, the supplies' efficiency below 20 % load, and the
decision to hold the processor at its base power.

Watts are carried as whole tenths (integers) so the ledger closes exactly.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import eightyplus

# --- parts -------------------------------------------------------------------


class Part(NamedTuple):
    id: str
    name: str
    dc_watts: float
    source: str      # "dell" | "maker" | "estimate"
    note: str


class Card(NamedTuple):
    id: str
    name: str
    dc_watts: float
    source: str
    note: str
    #: Where Dell lists it, in a few words (read 2026-12-19).
    listing: str
    #: Over the 75 W a PCIe slot delivers, so it needs a cable from the supply.
    needs_cable: bool
    #: Offered on Dell's US configurator the day it was read.
    on_configurator: bool


class Supply(NamedTuple):
    id: str
    name: str
    rated_w: int
    grade: str
    curve: eightyplus.SupplyCurve


#: A PCIe slot's own power limit (PCI-SIG CEM): a card above it has a cable.
SLOT_LIMIT_W = 75

_ON_CONFIGURATOR = "on Dell's US configurator, 2026-12-19"

CPUS: dict[str, Part] = {p.id: p for p in (
    Part("i3-14100", "Intel Core i3-14100", 60, "estimate",
         "60 W is this twin's estimate; no Dell page read for it gives the figure."),
    Part("i5-14500", "Intel Core i5-14500", 65, "estimate",
         "65 W is this twin's estimate; no Dell page read for it gives the figure. The default build on dell.com."),
    Part("i7-14700", "Intel Core i7-14700", 65, "estimate",
         "65 W is this twin's estimate; no Dell page read for it gives the figure."),
    Part("ultra5-235", "Intel Core Ultra 5 235", 65, "dell",
         "65W on Dell's US configurator."),
    Part("ultra7-265", "Intel Core Ultra 7 265", 65, "dell",
         "65W on Dell's US configurator."),
)}

CARDS: dict[str, Card] = {c.id: c for c in (
    Card("integrated", "Intel integrated graphics", 0, "estimate",
         "No card: the graphics are inside the processor and counted in its watts.",
         _ON_CONFIGURATOR, False, True),
    Card("rx-6300", "AMD Radeon RX 6300, 2 GB", 32, "estimate",
         "AMD publishes no page for this OEM card, so 32 W is this twin's estimate.",
         _ON_CONFIGURATOR, False, True),
    Card("rtx-a400", "NVIDIA RTX A400, 4 GB", 50, "maker",
         "NVIDIA: maximum power 50 W.",
         _ON_CONFIGURATOR, False, True),
    Card("rx-7400", "AMD Radeon RX 7400, 8 GB", 55, "maker",
         "AMD: typical board power 55 W.",
         _ON_CONFIGURATOR, False, True),
    Card("rtx-5060", "NVIDIA GeForce RTX 5060, 8 GB", 145, "maker",
         "NVIDIA: total graphics power 145 W, one PCIe 8-pin cable.",
         "named in Dell's brochure as read on 2026-12-13 (not re-read since); not on the US "
         "configurator on 2026-12-19",
         True, False),
)}

#: Everything that is neither processor nor card, at full load. Estimates:
#: Dell publishes no power figure for any of them. The board row is read as
#: including the processor regulator's losses and the fans.
REST: dict[str, Part] = {p.id: p for p in (
    Part("board", "System board, ports and fans", 25, "estimate",
         "Chipset, regulator losses, USB ports, the cooler's fan and the chassis fan."),
    Part("memory", "Two DDR5 modules", 6, "estimate", "About 3 W a module under load."),
    Part("drive", "M.2 SSD", 4, "estimate", "One NVMe drive while it is being written."),
)}

REST_W = sum(p.dc_watts for p in REST.values())  # 35

# --- supplies ----------------------------------------------------------------

#: Dell's US power cord is a 125 V one, so the 115 V row of the 80 PLUS table.
INPUT = "115v-internal"

#: Nothing is certified below 20 % of the rating. These two points are
#: estimates, and they matter here: an idle tower sits under 20 % on both
#: supplies, and at about 6 % on the larger one.
_LIGHT_SOURCE = "estimate: 80 PLUS certifies nothing below 20 % load at these grades"

SUPPLIES: dict[str, Supply] = {s.id: s for s in (
    Supply("180", "180 W Bronze", 180, "bronze", eightyplus.SupplyCurve(
        grade="bronze", input=INPUT,
        light_load=((0.05, 0.70), (0.10, 0.78)),
        light_load_source=_LIGHT_SOURCE, light_load_estimated=True,
    )),
    Supply("360", "360 W Platinum", 360, "platinum", eightyplus.SupplyCurve(
        grade="platinum", input=INPUT,
        light_load=((0.05, 0.80), (0.10, 0.86)),
        light_load_source=_LIGHT_SOURCE, light_load_estimated=True,
    )),
)}

SMALL, LARGE = "180", "360"

DEFAULT_CPU = "i5-14500"
DEFAULT_CARD = "rx-7400"
DEFAULT_SUPPLY = SMALL

#: The first load fraction the 80 PLUS row certifies at these grades.
FIRST_CERTIFIED_LOAD = 0.20


def other(supply_id: str) -> str:
    return LARGE if supply_id == SMALL else SMALL


# --- arithmetic --------------------------------------------------------------


def tenths(watts: float) -> int:
    """Whole tenths of a watt."""
    return round(watts * 10)


def planned_dc_w(cpu_id: str, card_id: str) -> float:
    """The order at full load: processor at base power, card at board power,
    and the rest."""
    return (tenths(CPUS[cpu_id].dc_watts) + tenths(CARDS[card_id].dc_watts) + tenths(REST_W)) / 10


def card_allowance_w(cpu_id: str, supply_id: str) -> float:
    """What the supply leaves for a card once the processor and the rest are
    counted."""
    return (SUPPLIES[supply_id].rated_w * 10 - tenths(CPUS[cpu_id].dc_watts) - tenths(REST_W)) / 10


class Fits(NamedTuple):
    planned_w: float
    rated_w: int
    headroom_w: float


class Refused(NamedTuple):
    planned_w: float
    rated_w: int
    short_by_w: float
    reason: str


def verdict(cpu_id: str, card_id: str, supply_id: str) -> Fits | Refused:
    """The supply accepts the order when its rating covers the order's full
    load. This is the twin's rule, the plain sum; Dell's own rule for which
    card needs which supply was not found."""
    planned = planned_dc_w(cpu_id, card_id)
    supply = SUPPLIES[supply_id]
    if tenths(planned) <= supply.rated_w * 10:
        return Fits(planned, supply.rated_w, (supply.rated_w * 10 - tenths(planned)) / 10)
    short = (tenths(planned) - supply.rated_w * 10) / 10
    return Refused(planned, supply.rated_w, short,
                   f"{planned:g} W asked of a {supply.rated_w} W supply: {short:g} W short")


def fits(cpu_id: str, card_id: str, supply_id: str) -> bool:
    return isinstance(verdict(cpu_id, card_id, supply_id), Fits)


def efficiency(dc_w: float, supply_id: str) -> float:
    """Efficiency (0 to 1) at a DC load: the grade's certified minimums with
    straight lines between them, and the light-load estimates below 20 %."""
    supply = SUPPLIES[supply_id]
    return eightyplus.efficiency(supply.curve, dc_w / supply.rated_w)


def estimated(dc_w: float, supply_id: str) -> bool:
    """True where the efficiency is this twin's estimate and no certificate's."""
    return dc_w / SUPPLIES[supply_id].rated_w < FIRST_CERTIFIED_LOAD


def other_estimated(dc_w: float, supply_id: str) -> bool:
    """The same question about the supply that was not ordered."""
    return estimated(dc_w, other(supply_id))


def wall_w(dc_w: float, supply_id: str) -> float:
    """Wall watts for a DC load, to a tenth of a watt. Zero in, zero out."""
    if dc_w <= 0:
        return 0.0
    return round(dc_w / efficiency(dc_w, supply_id) * 10) / 10


def supply_heat_w(dc_w: float, supply_id: str) -> float:
    """What stays in the supply: wall minus DC, exact in tenths."""
    return (tenths(wall_w(dc_w, supply_id)) - tenths(dc_w)) / 10


def can_carry(dc_w: float, supply_id: str) -> bool:
    return tenths(dc_w) <= SUPPLIES[supply_id].rated_w * 10
