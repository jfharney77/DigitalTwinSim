"""The liquid share at every load, not only the one Dell quotes (DCI-209).

Dell's 70 % is a full-load figure. This module walks between the trace's last
two steps (the GPUs near idle with the network up, and every GPU at its full
1,000 W) and splits each point with the engine's own ``heat_ledger``. Pure,
like the engine; the trace is untouched.

Two models of the points in between, both this twin's:

* ``straight``: every region's watts go in a straight line.
* ``cube``: the same, except the two fan banks, whose speed goes in a
  straight line between the trace's two fan percentages and whose watts go as
  a constant plus the cube of speed, fitted through both ends.

No efficiency curve for the supplies was read (Dell's technical guide returned
HTTP 403 on 12 December 2026), so supply loss is straight in both.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import (
    DELL_GPUS_PER_RACK,
    DELL_LIQUID_CAPTURE_PERCENT,
    FANS,
    FLOW_LPM,
    _LOADS,
    coolant_rise_c,
    heat_ledger,
    liquid_cooled_ids,
    liquid_share_percent,
    rack_arithmetic,
    simulate,
)
from .leveling import L
from .models import SharePoint, SweepResponse

#: The two ends, as trace steps: fabric (GPUs near idle) and full load.
IDLE_STEP = 6
FULL_STEP = 7
#: GPU load from 0 (step 6) to 1 (step 7).
UTILISATIONS = tuple(i / 20 for i in range(21))
MODELS = ("straight", "cube")


def _fan_watts(u: float, idle_w: int, full_w: int) -> float:
    """``a + b * speed**3`` through both trace points."""
    trace = simulate()
    s0, s1 = trace[IDLE_STEP].fan_percent / 100, trace[FULL_STEP].fan_percent / 100
    b = (full_w - idle_w) / (s1**3 - s0**3)
    a = idle_w - b * s0**3
    return a + b * (s0 + (s1 - s0) * u) ** 3


def load_at(u: float, model: str = "straight") -> dict[str, float]:
    """Watts by region at GPU load ``u`` between the two ends."""
    lo, hi = _LOADS[IDLE_STEP], _LOADS[FULL_STEP]
    out: dict[str, float] = {}
    for region in sorted({*lo, *hi}):
        a, b = lo.get(region, 0), hi.get(region, 0)
        if model == "cube" and region in FANS:
            out[region] = _fan_watts(u, a, b)
        else:
            out[region] = a + (b - a) * u
    return out


def point(u: float, model: str = "straight") -> SharePoint:
    _, liquid_f, air_f = heat_ledger(load_at(u, model), liquid_cooled_ids(ANATOMY))
    liquid, air = round(liquid_f), round(air_f)
    power = liquid + air
    servers = rack_arithmetic(simulate()[-1]).servers_per_rack
    return SharePoint(
        utilisation=u,
        power_watts=power,
        liquid_watts=liquid,
        air_watts=air,
        liquid_share_percent=liquid_share_percent(power, liquid),
        coolant_rise_c=coolant_rise_c(liquid, FLOW_LPM),
        rack_air_kw=round(servers * air / 1000, 1),
        rack_liquid_kw=round(servers * liquid / 1000, 1),
    )


def share_rows(model: str = "straight", us: tuple[float, ...] = UTILISATIONS) -> list[SharePoint]:
    return [point(u, model) for u in us]


NOTES = [
    L(
        standard=(
            "Dell's 70 % is a full-load figure. The parts with no cold plate "
            "(regulators, supply loss, memory, fans, network cards, drives) do "
            "not fall as far as the GPUs do, so at idle the liquid takes a "
            "smaller share and the room's air still carries a large floor. The "
            "watts per part are this twin's estimates; 70 % and 96 GPUs a rack "
            "are Dell's."
        ),
        novice=(
            "Dell says liquid carries off 70 out of every 100 parts of the heat, "
            "and that is when the machine is working flat out. When it is idle "
            "the share is smaller, because many small parts have no liquid "
            "plate and keep making heat into the room. The watt figures here "
            "are estimates made for this simulation; the 70 and the 96 chips a "
            "rack are Dell's."
        ),
        expert=(
            "70 % is full load only; uncooled parts have a floor. Per-region watts "
            "are the twin's; 70 % and 96 GPUs/rack are Dell's."
        ),
    ),
    L(
        standard=(
            "The straight model moves every part in a line between the two trace "
            "steps. The cube model lets fan power follow the cube of fan speed. "
            "No curve for the power supplies was read, so their loss stays "
            "straight in both."
        ),
        novice=(
            "There are two ways of guessing the points in between. One draws a "
            "straight line. The other knows that a fan needs much more power as "
            "it spins faster. Neither is a measurement."
        ),
        expert="Straight: linear per region. Cube: fan W = a + b*s^3. PSU loss linear in both.",
    ),
]


def sweep() -> SweepResponse:
    return SweepResponse(
        straight=share_rows("straight"),
        cube=share_rows("cube"),
        dell_capture_percent=DELL_LIQUID_CAPTURE_PERCENT,
        gpus_per_rack=DELL_GPUS_PER_RACK,
        servers_per_rack=rack_arithmetic(simulate()[-1]).servers_per_rack,
        notes=NOTES,
    )
