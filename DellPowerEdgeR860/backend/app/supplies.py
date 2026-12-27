"""Dell's power supply list for the PowerEdge R860, and the one question the
twin asks of it: what does a single supply give at this feed's voltage?

Pure: no IO, no clock, no randomness. Every cell names where it was read.

Read on 2026-12-19:

* Dell's product page and specification sheet: the five supplies, their
  80 PLUS class and input range. The 1,800 W and 2,800 W supplies are listed
  for 200 to 240 V AC only; the other three for 100 to 240 V AC.
* Dell's R860 Technical Guide, Rev. A05: two supplies with 1+1 redundancy
  (page 5 and Appendix A); continuous and peak output at high and low line
  (Table 32, and the two notes under Table 18); the cords (Table 19); the
  efficiency targets by load (Table 33).

A supply's rating is its DC output. The verdict therefore compares the
build's DC watts with one supply's continuous output at the feed's voltage;
wall watts are a separate, estimated, figure. Dell's "peak power" lines are
served beside the ratings and are never used in a verdict, because the guide
does not say how long a supply can hold them.
"""

from __future__ import annotations

from typing import NamedTuple

PRODUCT_PAGE = "Dell R860 product page, read 2026-12-19"
GUIDE = "Dell R860 Technical Guide, Rev. A05, read 2026-12-19"
RATINGS = GUIDE + ", Table 32"
CORDS = GUIDE + ", Table 19"
EFFICIENCY = GUIDE + ", Table 33"

#: "Two AC or DC power supply units with 1+1 redundancy".
SUPPLY_BAYS = 2
SUPPLY_BAYS_SOURCE = GUIDE + ", page 5 and Appendix A"

LINES = ("high", "low")
LINE_LABEL = {"high": "200 to 240 V", "low": "100 to 120 V"}
#: The voltage used for amps: the low end of the high range and the North
#: American nominal. The verdict does not depend on either.
LINE_VOLTS = {"high": 200, "low": 120}


class Supply(NamedTuple):
    id: str
    label: str
    grade: str              # 80 PLUS class, as Dell names it
    rated_w: int            # Table 32, high line
    voltage_range: str      # product page, AC part
    low_line_w: int | None  # Table 32, low line; None where it prints N/A
    peak_high_w: int        # Table 32, peak power, high line
    peak_low_w: int | None  # Table 32, peak power, low line
    cord: str               # Table 19
    #: Table 33: (load fraction, efficiency). The table names no voltage.
    targets: tuple[tuple[float, float], ...]


_PLATINUM = ((0.10, 0.89), (0.20, 0.93), (0.50, 0.94), (1.00, 0.915))
_TITANIUM_1100 = ((0.10, 0.90), (0.20, 0.94), (0.50, 0.96), (1.00, 0.915))
_TITANIUM = ((0.10, 0.90), (0.20, 0.94), (0.50, 0.96), (1.00, 0.94))

SUPPLIES: dict[str, Supply] = {s.id: s for s in (
    Supply("1100", "1,100 W Titanium", "titanium", 1100, "100 to 240 V AC", 1050, 1870, 1785, "C13", _TITANIUM_1100),
    Supply("1400", "1,400 W Platinum", "platinum", 1400, "100 to 240 V AC", 1050, 2380, 1785, "C13", _PLATINUM),
    Supply("1800", "1,800 W Titanium", "titanium", 1800, "200 to 240 V AC", None, 3060, None, "C15", _TITANIUM),
    Supply("2400", "2,400 W Platinum", "platinum", 2400, "100 to 240 V AC", 1400, 4080, 2380, "C19", _PLATINUM),
    Supply("2800", "2,800 W Titanium", "titanium", 2800, "200 to 240 V AC", None, 4760, None, "C21", _TITANIUM),
)}


def single_supply_watts(supply_id: str, line: str) -> int | None:
    """One supply's continuous DC output at this feed's voltage; ``None``
    where Dell does not rate the supply for it."""
    supply = SUPPLIES[supply_id]
    if line == "high":
        return supply.rated_w
    if line == "low":
        return supply.low_line_w
    raise ValueError(f"unknown line {line!r}")


class Verdict(NamedTuple):
    redundant: bool
    reason: str
    headroom_w: int | None


def redundant(build_watts: int, supply_id: str, line: str) -> Verdict:
    """With two supplies, 1+1 means either one alone carries the build."""
    supply = SUPPLIES[supply_id]
    one = single_supply_watts(supply_id, line)
    if one is None:
        return Verdict(
            False,
            f"Dell lists the {supply.label} supply for {supply.voltage_range} only, "
            f"so it is not rated on a {LINE_LABEL[line]} feed.",
            None,
        )
    gap = one - build_watts
    if gap >= 0:
        return Verdict(
            True,
            f"One {supply.label} supply gives {one:,} W at {LINE_LABEL[line]}; the build "
            f"asks for {build_watts:,} W, so either supply carries it with {gap:,} W spare.",
            gap,
        )
    return Verdict(
        False,
        f"One {supply.label} supply gives {one:,} W at {LINE_LABEL[line]}; the build asks "
        f"for {build_watts:,} W, {-gap:,} W more than one supply has.",
        gap,
    )


def largest_low_line() -> Supply:
    return max((s for s in SUPPLIES.values() if s.low_line_w is not None),
               key=lambda s: s.low_line_w)
