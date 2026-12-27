"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and the engine's declared module
numbers carried as a ``twinkit.units.Q``. The quantity run must reproduce
the float run exactly, raise on no dimensionally invalid ``+``, ``-`` or
comparison, and leave every ``SimState`` and ``Summary`` field in the unit
its name promises. See ``twinkit/units.py``.
"""

from __future__ import annotations

import pytest

import app
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import OUTPUT_SUFFIXES, TwinUnits, check_engine, shortened

# gc_sim.py is the seeded cross-check for flash.py's closed form and is not
# called by the engine, so it is not patched here.
MODULES = ("engine", "flash", "closedloop")

SPEC = TwinUnits(
    # In this twin ``_k`` is thousands of IOPS, never kelvin; ``_gbs`` is
    # gigabytes per second; ``_tb_day`` terabytes a day.
    suffixes={**OUTPUT_SUFFIXES, "_k": "kIOPS", "_gbs": "GB/s", "_tb_day": "TB/day"},
    scenario_units={
        # flash.py: "kB = 1024 bytes"; gbps_per_iopsk_8k is 8 KiB x 1000/s.
        "block_kb": "KiB",
        # The number of daily snapshots retained: snapshot_ovh_per_snap_pct
        # is growth per retained snapshot per day, so this is a count.
        "snapshots_per_day": "1",
        # TI-142: requests in flight, a count. N over a latency in ms is
        # thousand IOPS, and Little's law gives the count back.
        "outstanding": "1",
    },
    literal_units={"engine": [
        # Throughput scales with block size against the 8 KiB reference
        # block: this 8 is kibibytes, not bits per byte.
        ("(wl.block_kb / 8.0)", 8.0, "KiB"),
        # The object stack's fixed latency floor.
        ("service += 2.0", 2.0, "ms"),
        # A block of block_kb KiB is block_kb * 1.024 kB.
        ("(block_kb * 1.024)", 1.024, "kB/KiB"),
        # A write burst lasts six hours.
        ("burst_until_h = t + 6", 6, "h"),
        # Added nodes rebalance for two hours.
        ("rebalance_until_h = t + 2", 2, "h"),
    ]},
    module_units={"engine": {"DT_H": "h"}},
    field_units={
        "region_load": "%",
        "years_to_rated_wear": "year",
        # Hours of rebuild still to go (first reached by a guided scenario
        # whose drive fails inside the shortened run, DCI-087).
        "rebuild_hours_left": "h",
        "littles_n": "1",
    },
    unitless_fields={
        "min_delivered_ratio", "live_fraction", "write_amplification",
        "write_cost_factor", "ceiling_factor", "peak_write_amplification",
        "min_ceiling_factor",
        # The latency factors (DCI-086): pure multipliers and the clamp.
        "queue_factor", "rebuild_factor", "rho_clamp",
    },
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0
