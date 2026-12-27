"""What the twelve GPU fans might really draw, as a labelled estimate (DCI-244).

Dell gives one fan figure, 2,160 W, and the budget walk keeps it. This module
adds the physics beside it: the airflow needed follows the heat and the gap
between the inlet and the hottest air allowed, and fan power follows the cube
of airflow. It is first order only: real fans meet changing back-pressure and
lose efficiency away from their design point.

The model is calibrated so that eight 600 W cards at 30 C need the fans at
full, so it cannot be evidence for Dell's 30 C limit. Dell also lists eight
600 W Gaudi 3 cards at 35 C, which this calibration would refuse: the limit
depends on the card, and the estimate is tied to the H200 NVL.

Pure: no IO, no clock, no imports from the rest of the twin.
"""

from __future__ import annotations

from typing import NamedTuple

# The twin's (Dell's manual; pinned to engine.py by tests/test_airflow.py).
FULL_FAN_WATTS = 2160      # twin's
OTHER_WATTS = 1200         # twin's: 200 W baseboard + 1,000 W network cards
CAL_WATTS = 4800           # twin's: eight 600 W cards
CAL_INLET_C = 30           # twin's: Dell's inlet limit with H200 NVL
# This estimate's own.
AIR_LIMIT_C = 70           # assumption: hottest air allowed to leave the cards
MIN_AIRFLOW = 0.3          # assumption: slowest fan speed, as a share of full


class FanEstimate(NamedTuple):
    airflow: float
    coolable: bool
    # None when the fans cannot carry the heat: there is no honest figure.
    fan_watts: float | None
    zone_load_watts: float | None


def airflow_fraction(
    card_watts_total: float, inlet_c: float, air_limit_c: float = AIR_LIMIT_C
) -> float:
    """Airflow needed, as a share of what the fans move at full speed."""
    if card_watts_total < 0 or inlet_c >= air_limit_c:
        raise ValueError(f"no airflow carries {card_watts_total} W at {inlet_c} C")
    return (
        card_watts_total / CAL_WATTS
        * (air_limit_c - CAL_INLET_C) / (air_limit_c - inlet_c)
    )


def coolable(airflow: float) -> bool:
    return airflow <= 1 + 1e-9


def fan_watts(airflow: float, min_airflow: float = MIN_AIRFLOW) -> float:
    """The cube law, with a floor at the fans' slowest speed."""
    return FULL_FAN_WATTS * max(airflow, min_airflow) ** 3


def estimate(
    card_watts_total: float, inlet_c: float, air_limit_c: float = AIR_LIMIT_C
) -> FanEstimate:
    k = airflow_fraction(card_watts_total, inlet_c, air_limit_c)
    if not coolable(k):
        return FanEstimate(k, False, None, None)
    fans = fan_watts(k)
    return FanEstimate(k, True, fans, card_watts_total + fans + OTHER_WATTS)


def card_cap_watts(
    guaranteed_watts: float, inlet_c: float, cards: int = 8, max_card_watts: float = 600
) -> float:
    """The largest per-card cap whose estimated zone load fits inside
    ``guaranteed_watts``, by bisection: the load only rises with the cap."""

    def fits(cap: float) -> bool:
        e = estimate(cards * cap, inlet_c)
        return e.zone_load_watts is not None and e.zone_load_watts <= guaranteed_watts

    if not fits(0):
        raise ValueError(f"{guaranteed_watts} W does not carry the empty cage")
    if fits(max_card_watts):
        return max_card_watts
    lo, hi = 0.0, float(max_card_watts)
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fits(mid) else (lo, mid)
    return lo
