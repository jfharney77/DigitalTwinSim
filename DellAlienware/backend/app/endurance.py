"""How long hybrid power lasts: the ``hybrid-endurance`` trace (DCI-404).

The plug-in trace shows the pack supplementing the adapter but ends a step or
two later. This one holds the load: the m18 R2 on its 280 W adapter, both
chips at their limits in Performance mode, from a 40% pack. It plays the
plug-in sequence on the battery clock (``engine.simulate(clock=True)``), then
keeps full load on until the pack reaches the 20% floor and the EC trims the
chips to fit the adapter.

A fixed script, like the charging-diagnostics walk: it ignores the request's
machine, adapter and dials so the numbers it teaches are always the same ones.

Pure data and arithmetic, as ``engine.py``: no IO, no clock of its own. The
minutes rest on two estimates the engine labels as such (``ETA_CHARGE`` and
``ETA_DISCHARGE``, 0.95 each; Dell does not publish the power path's
efficiency) and on the pack's rated watt-hours. A hot or aged pack holds less.
"""

from __future__ import annotations

from .engine import (
    ETA_DISCHARGE,
    HYBRID_FLOOR_PCT,
    analyze,
    duration_text,
    simulate,
)
from .leveling import L
from .models import (
    AdapterOption,
    EnduranceSummary,
    LaptopProfile,
    PowerState,
    Scenario,
    TraceScenario,
)

ENDURANCE_ID = "hybrid-endurance"

PROFILE_ID = "m18-r2"
ADAPTER_ID = "barrel-280"
START_PCT = 40.0
THERMAL_MODE = "performance"
WORKLOAD = "fullLoad"
# Minutes of hybrid power the trace stops at before the floor.
MARKS_MIN: tuple[float, ...] = (30.0, 60.0, 90.0, 120.0)

ENDURANCE_PHASES = [
    "off", "detect", "handshake", "budget", "charge", "boot", "load", "steady",
]

ENDURANCE_SCENARIO = TraceScenario(
    id=ENDURANCE_ID,
    title="Hybrid endurance",
    kind="what-if",
    summary=L(
        novice=(
            "The laptop is plugged into its 280 watt adapter and both chips "
            "are run flat out, which asks for 307 watts. The battery makes up "
            "the missing 27 watts. This trace keeps that going and puts a "
            "clock on it: a little over two hours later the battery is down "
            "to 20%, the laptop stops borrowing from it, and both chips are "
            "slowed by about a tenth so the adapter can manage alone."
        ),
        standard=(
            "Full load held for two hours on the 280 W adapter. The system "
            "wants 307.2 W, so the pack supplies 27.2 W until it reaches the "
            "20% floor, a little over two hours from 85%. Then the EC ends "
            "hybrid power and trims CPU and GPU by about a tenth to fit the "
            "adapter."
        ),
        expert=(
            "307.2 W demand on a 280 W brick: 27.2 W from the pack to the 20% "
            "floor, then CPU and GPU scaled to fit. Timed with an estimated "
            "95% discharge path on rated Wh."
        ),
    ),
    phases=ENDURANCE_PHASES,
    hero_label="battery supplement",
    illustrative=(
        "A fixed script: the m18 R2 on its 280 W adapter, Performance mode, "
        "full load, from a 40% pack. Full load is a stress test that holds "
        "both chips at their limits; games ask for less. The times assume a "
        "constant draw, the pack's rated 97 Wh, and that 95% of the energy "
        "leaving the cells reaches the system. The 95% is the twin's "
        "estimate: Dell does not publish the figure. A hot or aged pack "
        "holds less than its rating and reaches the floor sooner, and real "
        "firmware may trim the GPU before 20%."
    ),
)


def endurance_inputs(
    profiles: dict[str, LaptopProfile],
) -> tuple[LaptopProfile, AdapterOption, Scenario]:
    """The script's machine, adapter and scenario, read from the catalog."""
    profile = profiles[PROFILE_ID]
    adapter = next(a for a in profile.adapters if a.id == ADAPTER_ID)
    scenario = Scenario(
        profile_id=PROFILE_ID,
        adapter_id=ADAPTER_ID,
        start_battery_pct=START_PCT,
        thermal_mode=THERMAL_MODE,
        workload=WORKLOAD,
    )
    return profile, adapter, scenario


def simulate_endurance(
    profile: LaptopProfile, adapter: AdapterOption, scenario: Scenario
) -> list[PowerState]:
    return simulate(profile, adapter, scenario, clock=True, endurance_min=MARKS_MIN)


def analyze_endurance(
    profile: LaptopProfile,
    adapter: AdapterOption,
    scenario: Scenario,
    trace: list[PowerState],
) -> EnduranceSummary:
    """The clock's answer, read off the trace."""
    base = analyze(profile, adapter, scenario, trace)
    onset = next(s for s in trace if s.hybrid)
    arrival = next(s for s in reversed(trace) if s.hybrid)
    after = trace[-1]
    wh = (onset.battery_pct - HYBRID_FLOOR_PCT) / 100.0 * profile.battery.wh
    minutes = (arrival.elapsed_s - onset.elapsed_s) / 60.0
    ideal = wh / onset.battery_w * 60.0
    scale = (after.cpu_w + after.gpu_w) / (onset.cpu_w + onset.gpu_w)
    notes = [
        base.notes[0],
        f"Hybrid power: the pack supplied {onset.battery_w:g} W from "
        f"{onset.battery_pct:g}% to the 20% floor, {wh:.1f} Wh of its rated "
        f"{profile.battery.wh:g} Wh.",
        f"That took {duration_text(minutes)} ({minutes:.0f} minutes) on an "
        f"estimated {ETA_DISCHARGE:.0%} discharge path; with no loss, "
        f"{ideal:.0f} minutes.",
        f"At the floor the EC trimmed CPU and GPU by {1.0 - scale:.1%}: "
        f"{onset.cpu_w:g} to {after.cpu_w:g} W and {onset.gpu_w:g} to "
        f"{after.gpu_w:g} W, {after.ac_w:g} W from the adapter.",
    ]
    return EnduranceSummary(
        **{**base.model_dump(), "notes": notes},
        hybrid_wh_to_floor=round(wh, 2),
        hybrid_minutes_to_floor=round(minutes, 1),
        hybrid_minutes_ideal=round(ideal, 1),
        throttle_scale=round(scale, 4),
        eta_discharge=ETA_DISCHARGE,
    )
