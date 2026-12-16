"""The loop's temperature rise, computed from its heat and its flow (DCI-246).

Pure arithmetic. The steps' flows are typed; this is the check that they were
chosen for about a 10 K rise. One heat capacity, read at one design-point
temperature, stands for the whole loop, so the answer is the design-point
rise and not a measurement.
"""

from __future__ import annotations

from twinkit import fluids

#: Illustrative mid-loop temperature, a printed row of the shared table.
COOLANT_DESIGN_TEMP_C = 40.0

#: W per L/min per kelvin, unrounded: kJ/(m³·K) ÷ 60. The page copy quotes
#: the rounded figure (app/pagecopy.py).
COOLANT_W_PER_LPM_K_EXACT = (
    fluids.rho_cp(fluids.DOWFROST_30V, COOLANT_DESIGN_TEMP_C) / 60.0
)


def loop_rise_k(heat_to_coolant_watts: float, flow_lpm: float) -> float:
    """Kelvin between supply and return; 0 with no heat or no flow."""
    if heat_to_coolant_watts <= 0 or flow_lpm <= 0:
        return 0.0
    return heat_to_coolant_watts / (flow_lpm * COOLANT_W_PER_LPM_K_EXACT)
