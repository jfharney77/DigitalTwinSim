"""The N2248PX-ON's PoE budget: Dell's table, the arithmetic that reproduces
it, and how a budget is handed out to ports. Pure.

Every number the twin shows comes from a function here or from a constant
here that names where it was read. Nothing is rounded before it is used.

Read on 2026-12-18 (ordinary public access):

* Dell EMC PowerSwitch N2200-ON Series Warnings and Specifications, rev A01,
  March 2020 (dl.dell.com PDF): N2248PX-ON has 48 x 2.5GBase-T ports, 24 of
  802.3at Type-2 (30 W) and 24 of 802.3bt Type-3 (60 W); 4 x 25G SFP28;
  2 x QSFP+ stacking; two PSU bays; one external power supply connection;
  three fans; maximum power consumption without PoE 326 W at 54 VDC; total
  PoE budget 2,160 W; maximum thermal output without PoE 170 W = 580 BTU/h;
  0 to 45 C, less 1 C per 125 m above 950 m.
* Dell EMC Networking N-Series N2200 Getting Started Guide, version 6.6.1
  (dl.dell.com PDF), Table 1-1 "PoE Power Budget Limit": N2248PX-ON 624 W
  with one PSU ("The switch can power 19x30W or 9x60W ports") and 1,479 W
  with two ("32x30W and 7x60W ports at full power"); N2224PX-ON 712 W and
  1,567 W. The table names no line voltage and heads its second column
  "Two PSUs (2x1050W)".
* Dell Networking N2200 PowerSwitch Spec Sheet (Dell's PDF, read from a
  reseller's copy; Dell's own host refused the request with 403): power
  consumption max 2,486 W, 8,478 BTU/h, one 1,600 W supply included.

Quoted, not re-read: Dell's N2200-ON Installation Guide. Its "PoE Budget
Specifications" section is carried as the DCI-382 spec quotes it from a
stored copy retrieved 2026-10-16: the high-line rows (1,274 W and 2,160 W),
the power-shelf rows (2,096 W and 2,160 W), the supply output table (a
DPS-1600 gives 950 W on the low line and 1,600 W on the high line) and the
sharing factors (0.9 for two internal supplies, 0.85 with the shelf). Dell's
support site refused today's request for the guide (HTTP 403). These carry
``QUOTED`` wherever they appear.

The twin's own, not Dell's: reserving a round 30 W or 60 W per port by
class, the order ports are powered and shed in, and every device figure.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from twinkit.poe import CLASSES

READ = "read 2026-12-18"
QUOTED = "quoted in DCI-382 from Dell's Installation Guide, not re-read"

# --- constants, each with its source ----------------------------------------

#: Dell Warnings and Specifications (read 2026-12-18): 24 ports of 802.3at
#: Type-2 (30 W) and 24 ports of 802.3bt Type-3 (60 W).
TYPE2_PORTS = 24
TYPE3_PORTS = 24
PORTS = TYPE2_PORTS + TYPE3_PORTS
#: The class a full-power device on each port type presents, and what the
#: switch sets aside for it (IEEE 802.3bt, from ``twinkit.poe``).
TYPE2_CLASS = 4
TYPE3_CLASS = 6
TYPE2_W = int(CLASSES[TYPE2_CLASS].allocation_w)
TYPE3_W = int(CLASSES[TYPE3_CLASS].allocation_w)
#: Dell Warnings and Specifications (read 2026-12-18): "Maximum power
#: consumption without PoE ... 326 W @ 54 VDC".
OWN_DRAW_W = 326
#: Dell Warnings and Specifications (read 2026-12-18): "Total PoE budget ...
#: N2248PX-ON: 2160 W".
TOTAL_POE_BUDGET_W = 2_160
#: Dell spec sheet, reseller-hosted copy (read 2026-12-18): "Power
#: consumption max (watts) ... 2486W (N2248PX-ON)".
MAX_DRAW_W = 2_486
MAX_BTU_PER_HOUR = 8_478
#: Dell Warnings and Specifications (read 2026-12-18).
THERMAL_NO_POE_W = 170
THERMAL_NO_POE_BTU = 580
#: Physical constant: 1 W = 3.412142 BTU/h.
BTU_PER_HOUR_PER_WATT = 3.412142
#: Dell spec sheet (read 2026-12-18): one 1,600 W AC supply ships in the box.
INCLUDED_PSU_W = 1_600
#: Dell Installation Guide as quoted in DCI-382; not re-read. Watts a
#: DPS-1600 supply delivers on each line.
PSU_OUTPUT_W = {"low": 950, "high": 1_600}
#: The line names and the nominal voltage the twin's counters show.
LINE_RANGE = {"low": "100 to 120 V", "high": "200 to 240 V"}
LINE_VOLTS = {"low": 120, "high": 240}
#: Dell Installation Guide as quoted in DCI-382; not re-read.
STATED_FACTOR_TWO_INTERNAL = 0.9
STATED_FACTOR_WITH_SHELF = 0.85
#: The twin's reading: the factor that reproduces both of Dell's two-supply
#: low-line rows read today (1,479 W here, 1,567 W on the N2224PX-ON).
REPRODUCING_FACTOR_TWO_INTERNAL = 0.95
#: N2224PX-ON, for the cross-check only (Dell, read 2026-12-18).
N2224PX_OWN_DRAW_W = 238
N2224PX_BUDGET_W = {1: 712, 2: 1_567}

#: dell.com (Canada), as the DCI-382 spec read it on 2026-12-17. On
#: 2026-12-18 the Canadian, Australian and US product addresses this project
#: tried all redirected to the store's home page, so it was not re-read.
QUOTED_PRICE_CAD = 7_959.00
QUOTED_PRICE_DATE = "2026-12-17"

LINES = ("low", "high")
MODES = ("class", "lldp")
PRIORITIES = ("critical", "high", "low")
_RANK = {p: i for i, p in enumerate(PRIORITIES)}


# --- Dell's table, verbatim ---------------------------------------------------


class BudgetRow(NamedTuple):
    """One row of Dell's PoE budget table for the N2248PX-ON."""

    internal: int        # internal supplies installed
    line: str            # "low" or "high"
    shelf: str           # "" or the external shelf model
    shelf_psus: int      # supplies in the shelf feeding this switch
    dell_w: int          # the budget Dell prints
    provenance: str      # READ or QUOTED
    #: What Dell says the budget can power, where a document read today says.
    turn_on: str = ""


BUDGET_TABLE: tuple[BudgetRow, ...] = (
    BudgetRow(1, "low", "", 0, 624, READ, "19x30W or 9x60W ports"),
    BudgetRow(2, "low", "", 0, 1_479, READ, "32x30W and 7x60W ports at full power"),
    BudgetRow(1, "high", "", 0, 1_274, QUOTED),
    BudgetRow(2, "high", "", 0, 2_160, QUOTED),
    BudgetRow(2, "low", "MPS-1S", 1, 2_096, QUOTED),
    BudgetRow(1, "low", "MPS-3S", 3, 2_160, QUOTED),
    BudgetRow(2, "low", "MPS-3S", 2, 2_160, QUOTED),
)

BUDGET_W = {(r.internal, r.line, r.shelf_psus): r.dell_w for r in BUDGET_TABLE}


def budget_w(internal: int, line: str, shelf_psus: int = 0) -> int:
    """Dell's printed PoE budget for a feed. 0 with no supply installed."""
    if internal == 0 and shelf_psus == 0:
        return 0
    return BUDGET_W[(internal, line, shelf_psus)]


def port_sum_w() -> int:
    """Every port at its full class: 24 x 30 + 24 x 60."""
    return TYPE2_PORTS * TYPE2_W + TYPE3_PORTS * TYPE3_W


def sharing_factor(internal: int, shelf_psus: int = 0) -> float:
    """The factor that reproduces Dell's rows: none for one supply, 0.95 for
    two internal (the twin's reading; Dell states 0.9), 0.85 with a shelf."""
    if shelf_psus:
        return STATED_FACTOR_WITH_SHELF
    return 1.0 if internal == 1 else REPRODUCING_FACTOR_TWO_INTERNAL


def supply_output_w(internal: int, line: str, shelf_psus: int = 0, factor: float | None = None) -> float:
    """Watts the supplies deliver together after the sharing factor."""
    units = internal + shelf_psus
    if units == 0:
        return 0.0
    f = sharing_factor(internal, shelf_psus) if factor is None else factor
    return units * PSU_OUTPUT_W[line] * f


def derive_w(internal: int, line: str, shelf_psus: int = 0, factor: float | None = None) -> float:
    """Supply output less the switch's own 326 W, before the port-sum cap."""
    return supply_output_w(internal, line, shelf_psus, factor) - OWN_DRAW_W


class Explanation(NamedTuple):
    """How one of Dell's rows comes out of the supply figures."""

    row: BudgetRow
    units: int
    psu_w: int
    factor: float
    uncapped_w: float
    capped_w: float
    #: The same sum with the factor Dell's guide states, where that differs.
    stated_factor: float | None
    stated_w: float | None
    text: str


def explain(internal: int, line: str, shelf_psus: int = 0) -> Explanation:
    """The arithmetic behind a row of ``BUDGET_TABLE``."""
    row = next(r for r in BUDGET_TABLE if (r.internal, r.line, r.shelf_psus) == (internal, line, shelf_psus))
    units = internal + shelf_psus
    psu = PSU_OUTPUT_W[line]
    factor = sharing_factor(internal, shelf_psus)
    raw = derive_w(internal, line, shelf_psus)
    capped = min(raw, port_sum_w())
    stated = stated_w = None
    if internal == 2 and not shelf_psus:
        stated = STATED_FACTOR_TWO_INTERNAL
        stated_w = min(derive_w(internal, line, 0, stated), port_sum_w())
    if units == 1:
        text = f"{psu:,} - {OWN_DRAW_W} = {raw:,.0f} W"
    else:
        text = f"{units} x {psu:,} x {factor:g} - {OWN_DRAW_W} = {raw:,.1f} W".replace(".0 W", " W")
    if raw > port_sum_w():
        text += f", capped at the ports' own sum of {port_sum_w():,} W"
    elif raw != math.floor(raw):
        text += f"; Dell prints {row.dell_w:,} W"
    if stated is not None and stated_w != capped:
        text += (
            f". With the guide's stated {stated:g} the same sum is "
            f"{stated_w:,.0f} W, which is not the row Dell prints"
        )
    return Explanation(row, units, psu, factor, raw, capped, stated, stated_w, text)


# --- what a budget buys -------------------------------------------------------


def max_ports(budget: float, per_port_w: float, available: int, guard_w: float = 0.0) -> int:
    """Ports of ``per_port_w`` a budget covers, never more than exist.
    ``guard_w`` is watts held back from the budget (0 in the twin's model)."""
    if per_port_w <= 0:
        return available
    return max(0, min(available, math.floor((budget - guard_w) / per_port_w + 1e-9)))


class BuysRow(NamedTuple):
    internal: int
    line: str
    budget: int
    type3_alone: int
    type2_alone: int
    both_short_w: int      # 0 when both halves fit at full class
    dell_turn_on: str


def buys(internal: int, line: str) -> BuysRow:
    b = budget_w(internal, line)
    row = next(r for r in BUDGET_TABLE if (r.internal, r.line, r.shelf_psus) == (internal, line, 0))
    return BuysRow(
        internal, line, b,
        max_ports(b, TYPE3_W, TYPE3_PORTS),
        max_ports(b, TYPE2_W, TYPE2_PORTS),
        max(0, port_sum_w() - b),
        row.turn_on,
    )


def buys_rows() -> list[BuysRow]:
    return [buys(1, "low"), buys(2, "low"), buys(1, "high"), buys(2, "high")]


def guard_band_range() -> tuple[int, int]:
    """Watts held back that would make the round 30 W and 60 W arithmetic
    give the three port counts Dell's Getting Started Guide prints (19 x 30
    or 9 x 60 on 624 W; 32 x 30 and 7 x 60 on 1,479 W). Returns (above, at
    most): any guard g with above < g <= at_most reproduces all three. The
    twin does not apply one; nothing Dell publishes was read that names it."""
    cases = (
        (624, 19 * 30, 20 * 30),
        (624, 9 * 60, 10 * 60),
        (1_479, 32 * 30 + 7 * 60, 32 * 30 + 8 * 60),
    )
    above = max(b - nxt for b, _, nxt in cases)
    at_most = min(b - ok for b, ok, _ in cases)
    return above, at_most


# --- ports and devices --------------------------------------------------------


class Port(NamedTuple):
    """One front-panel port and what is plugged into it."""

    number: int          # 1..48
    port_type: int       # 2 (802.3at, 30 W) or 3 (802.3bt Type 3, 60 W)
    device: str = ""     # "camera", "ap" or "" for nothing plugged in
    poe_class: int = 0
    priority: str = "low"
    ask_w: float = 0.0   # what the device asks for over LLDP (estimate)
    draw_w: float = 0.0  # what it typically draws at the port (estimate)


#: The twin's drawing: ports 1 to 24 are the 30 W half and 25 to 48 the 60 W
#: half. The Dell documents read do not say which ports are which.
def port_type(number: int) -> int:
    return 2 if number <= TYPE2_PORTS else 3


#: Device figures. All four are estimates of this project, not Dell's and
#: not a device maker's; they are shown beside every result that uses them.
CAMERA_ASK_W = 20.0
CAMERA_DRAW_W = 14.0
AP_ASK_W = 40.0
AP_DRAW_W = 32.0


def camera(number: int) -> Port:
    return Port(number, port_type(number), "camera", TYPE2_CLASS, "low", CAMERA_ASK_W, CAMERA_DRAW_W)


def access_point(number: int) -> Port:
    assert port_type(number) == 3, "a 60 W device needs a Type-3 port"
    return Port(number, 3, "ap", TYPE3_CLASS, "high", AP_ASK_W, AP_DRAW_W)


def reserve_w(port: Port, mode: str) -> float:
    """Watts the switch sets aside for a port: the round class figure, or
    what the device asked for."""
    if not port.device:
        return 0.0
    if mode == "lldp":
        return port.ask_w
    return float(TYPE3_W if port.poe_class >= TYPE3_CLASS else TYPE2_W)


def power_order(ports: list[Port]) -> list[Port]:
    """The order ports are offered power in: by priority, then lowest port
    number first. The twin's assumption; not read from Dell's OS6 guide."""
    return sorted((p for p in ports if p.device), key=lambda p: (_RANK[p.priority], p.number))


class Allocation(NamedTuple):
    powered: tuple[int, ...]   # port numbers, ascending
    denied: tuple[int, ...]
    reserved_w: float
    drawn_w: float
    demand_w: float            # what every plugged-in device would reserve


def allocate(ports: list[Port], budget: float, mode: str = "class") -> Allocation:
    """Hand a budget to ports in ``power_order``. A port is powered when its
    reservation still fits; one that does not fit is denied and the next is
    tried."""
    assert mode in MODES
    reserved = drawn = demand = 0.0
    on, off = [], []
    for p in power_order(ports):
        need = reserve_w(p, mode)
        demand += need
        if reserved + need <= budget + 1e-9:
            reserved += need
            drawn += p.draw_w
            on.append(p.number)
        else:
            off.append(p.number)
    return Allocation(tuple(sorted(on)), tuple(sorted(off)), reserved, drawn, demand)


def shed(ports: list[Port], powered: tuple[int, ...], new_budget: float, mode: str = "class") -> tuple[int, ...]:
    """The ports turned off when the budget falls, in the order they go:
    the lowest priority first, and the highest port number first within a
    priority. A port is turned off when it no longer fits once the new
    budget is handed to the powered ports afresh in ``power_order``, so a
    small low-priority port can keep power that a larger one had to give up."""
    assert mode in MODES
    by_number = {p.number: p for p in ports}
    live = [by_number[n] for n in powered]
    kept = set(allocate(live, new_budget, mode).powered)
    return tuple(p.number for p in reversed(power_order(live)) if p.number not in kept)
