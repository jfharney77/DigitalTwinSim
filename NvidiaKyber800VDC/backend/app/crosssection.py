"""The two rack busbars' copper, for the to-scale cross-section drawing
(DCI-041).

Pure, like the engine. It adds no physics: every number is the engine's own
``busbar_loss_watts`` (I squared R in a conductor sized once, for the rated
megawatt), run at each trace step's busbar power. That is the same function
``ledger()`` uses for the rack busbar's row, and ``tests/test_cross_section.py``
holds the two equal on every step.

The trace states already carry both currents, both cross-sections and both
copper masses, so this block carries only what they do not: the busbar's own
share of the loss per step (the state sums every stage into ``lossWatts``),
the loss the drawing's glow is scaled to, and the caption.
"""

from __future__ import annotations

from .anatomy import CF_BUS_VOLTS
from .engine import (
    BUSBAR_LENGTH_M,
    CURRENT_DENSITY_A_PER_MM2,
    RATED_BUSBAR_WATTS,
    busbar_amps,
    busbar_loss_watts,
)
from .leveling import L
from .models import BusbarCrossSection


def current_ratio(volts: int) -> float:
    """Rated amps at 54 V over rated amps at ``volts``: I = P/V at one P."""
    return busbar_amps(RATED_BUSBAR_WATTS, CF_BUS_VOLTS) / busbar_amps(
        RATED_BUSBAR_WATTS, volts
    )


def caption(volts: int) -> str:
    """Why the bar cannot simply be thinner. The ratio is computed."""
    ratio = current_ratio(volts)
    density = f"{CURRENT_DENSITY_A_PER_MM2:g}"
    if abs(ratio - 1.0) < 0.05:
        return L(
            standard=(
                f"Both bars are sized at an illustrative {density} A/mm² for "
                "the same megawatt at the same voltage, so they carry the same "
                "current, hold the same copper and make the same heat."
            ),
            novice=(
                "Your path runs at the same voltage as the dashed design, so "
                "both bars carry the same number of amps for the same "
                "megawatt. This drawing gives every amp the same amount of "
                f"copper ({density} amps for each square millimetre, a figure "
                "chosen for illustration), so the two squares are the same "
                "size and they warm up by the same amount."
            ),
            expert=(
                f"Same voltage, same current: equal area at {density} A/mm² "
                "(illustrative), equal I²R."
            ),
        )
    r = f"{ratio:.1f}"
    return L(
        standard=(
            f"Both bars are sized at an illustrative {density} A/mm², so area "
            f"follows current: {r} times the amps takes {r} times the copper. "
            f"Resistance falls by {r}, but loss is current squared times "
            f"resistance, so the bigger bar still loses {r} times the watts."
        ),
        novice=(
            "Why not make the big bar thinner? This drawing gives every amp "
            f"the same amount of copper ({density} amps for each square "
            "millimetre, a figure chosen for illustration and not a "
            f"published design value). The dashed bar carries {r} times the "
            f"amps, so it needs {r} times the copper. Even with all that "
            f"copper it turns {r} times as many watts into heat, because "
            "the heat in a wire grows with the square of the current. A "
            "thinner bar would have more resistance and run hotter still."
        ),
        expert=(
            f"Sized at {density} A/mm² (illustrative): area ∝ I, "
            f"loss ∝ I²R ∝ I. Ratio {r}."
        ),
    )


def cross_section(trace, volts: int) -> BusbarCrossSection:
    """The block for one trace. ``trace`` is any list of states with a
    ``busbar_watts``; ``volts`` is the solid busbar's design voltage (a
    state's own ``bus_volts`` is 0 until the bus is live)."""
    return BusbarCrossSection(
        volts=volts,
        cf_volts=CF_BUS_VOLTS,
        loss_watts=[busbar_loss_watts(s.busbar_watts, volts) for s in trace],
        cf_loss_watts=[busbar_loss_watts(s.busbar_watts, CF_BUS_VOLTS) for s in trace],
        reference_loss_watts=busbar_loss_watts(RATED_BUSBAR_WATTS, CF_BUS_VOLTS),
        current_ratio=round(current_ratio(volts), 3),
        current_density_a_per_mm2=CURRENT_DENSITY_A_PER_MM2,
        busbar_length_m=BUSBAR_LENGTH_M,
        caption=caption(volts),
    )
