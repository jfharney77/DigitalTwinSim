"""What the wall has to deliver (TI-013). Pure arithmetic: no IO, no clock.

The supply's 1,600 W is what it can **deliver** (DC, inside the case). The
wall delivers more, because the supply loses some of it as heat:
``wall = dc / efficiency``. A circuit is then judged against its continuous
limit, taken as 80% of the breaker rating.

* The trace's ``powerWatts`` is declared DC load. Every wattage in the trace is
  illustrative.
* ``EFFICIENCY`` is an estimate at every load; a real supply's efficiency
  varies with load and input voltage.
* The 80% continuous limit is the US National Electrical Code's rule (210.20:
  an overcurrent device rated at no less than 125% of a continuous load). It is
  applied to the 230 V circuit too as a cautious assumption, not as that
  region's code.
* Amps assume a power factor of 1.

These are ratings and arithmetic, not electrical advice.
"""

from __future__ import annotations

from .leveling import L
from .models import CircuitCheck, CircuitLoad, CircuitResponse, InferenceState

NAMEPLATE_DC_W = 1600
EFFICIENCY = 0.92  # estimate
CONTINUOUS_FRACTION = 0.8  # US NEC 210.20
# (id, label, volts, breaker amps)
CIRCUITS = [
    ("120v-15a", "120 V, 15 A", 120, 15),
    ("120v-20a", "120 V, 20 A", 120, 20),
    ("230v-16a", "230 V, 16 A", 230, 16),
]


def wall_watts(dc_watts: float, efficiency: float = EFFICIENCY) -> int:
    """Watts drawn from the wall to deliver ``dc_watts``; 0 when off."""
    return round(dc_watts / efficiency) if dc_watts > 0 else 0


def circuit_table(
    dc_watts: float, efficiency: float = EFFICIENCY, other_watts: int = 0
) -> list[CircuitCheck]:
    """Each circuit against this load plus ``other_watts`` (wall watts) of
    other equipment on the same breaker."""
    wall = wall_watts(dc_watts, efficiency)
    table = []
    for cid, label, volts, breaker in CIRCUITS:
        continuous = round(volts * breaker * CONTINUOUS_FRACTION)
        margin = continuous - wall - other_watts
        table.append(
            CircuitCheck(
                id=cid,
                label=label,
                volts=volts,
                breaker_amps=breaker,
                breaker_watts=volts * breaker,
                continuous_watts=continuous,
                wall_watts=wall,
                amps=round((wall + other_watts) / volts, 1),
                margin_w=margin,
                fits=margin >= 0,
            )
        )
    return table


def circuits_response(trace: list[InferenceState]) -> CircuitResponse:
    """The supply's rating and the trace's two generation loads, each against
    every circuit."""
    power = {s.phase: s.power_watts for s in trace}
    loads = [
        ("nameplate", "Supply at its rating", NAMEPLATE_DC_W),
        ("prefill", "Prefill, the peak", power["prefill"]),
        ("decode", "Decode, the sustained load", power["decode"]),
    ]
    return CircuitResponse(
        title="What the wall has to deliver",
        efficiency=EFFICIENCY,
        continuous_fraction=CONTINUOUS_FRACTION,
        loads=[
            CircuitLoad(
                id=i,
                label=label,
                dc_watts=dc,
                wall_watts=wall_watts(dc),
                circuits=circuit_table(dc),
            )
            for i, label, dc in loads
        ],
        summary=L(
            standard=(
                "The 1,600 W on the supply is what it delivers inside the "
                "case. The wall has to deliver more. A 15 A, 120 V circuit "
                "carries 1,440 W continuously: the decode load fits it with "
                "about 190 W to spare for everything else on the same "
                "breaker, while the prefill peak and the supply's full rating "
                "do not. NVIDIA asks for a 20 A circuit."
            ),
            novice=(
                "The power supply's 1,600 W is what it can hand to the parts "
                "inside the computer. It takes more than that from the wall "
                "socket, because some is lost as heat on the way. An ordinary "
                "North American 15 amp circuit is good for 1,440 watts hour "
                "after hour. The computer's steady work while answering fits "
                "that, with about 190 watts left for anything else plugged "
                "into the same circuit. Its busiest moment, and the supply "
                "working flat out, do not fit. NVIDIA asks for a bigger, 20 "
                "amp circuit."
            ),
            expert=(
                "1,600 W is DC output. 15 A/120 V continuous is 1,440 W: "
                "decode fits (about 190 W spare), prefill and nameplate do "
                "not. NVIDIA specifies 20 A."
            ),
        ),
        note=L(
            standard=(
                "Estimates: 92% supply efficiency at every load, a power "
                "factor of 1, and every trace wattage. The 80% continuous "
                "limit is the US electrical code's rule, applied to the 230 V "
                "circuit only as a cautious assumption. These are ratings and "
                "arithmetic; ask an electrician about a real circuit."
            ),
            novice=(
                "Some of this is estimated: how much the supply loses (8 in "
                "every 100 watts it takes) and every wattage in the "
                "walk-through. The rule that a circuit should carry only 80 "
                "percent of its rating hour after hour comes from the US "
                "electrical code; using it for the 230 volt circuit is a "
                "cautious guess. For a real socket, ask an electrician."
            ),
            expert=(
                "Estimated: 92% efficiency, PF 1, trace watts. 80% is NEC; "
                "assumed for 230 V."
            ),
        ),
    )
