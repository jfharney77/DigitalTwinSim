"""Digest pins taken on 2026-12-05 before the pace model and the fatigue
ledger touched the engine. Every field the trace carried then is hashed, so
``parallelism="independent"`` (the default) is shown to reproduce the old
output exactly.

Two deliberate changes are carved out, both fixes of saved property-test
findings: the DIMM bank and the XE9680's NVSwitch region are no longer painted
colder than the inlet air, so those two ``region_temps`` keys are left out of
the hash (the digests were recomputed without them on the untouched engine at
HEAD); and the tick on which power
trips now reports its base load, which moves one tick of ``populate`` (pinned
at its new digest and checked directly below).

TI-127 (the rack's trays fed in parallel rather than in series) moved every
XE9712 case on purpose: ``air-vs-liquid``, ``populate``, ``warm-water``,
``pump-down`` and the warm-water lab. The XE7745 and XE9680 digests are the
ones pinned before it.

IMP-982 gave the rack's water its density (it was taken as 1 kg/L), which
moved the same five XE9712 cases again, by 0.3 to 1% of the coolant's rise.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app.engine import simulate
from app.labs import LABS
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS, TRAINING, XE9680_H100

LEGACY = [
    "t", "powered_on", "cpu_power_w", "gpu_power_w", "nic_power_w", "base_power_w",
    "fan_power_w", "pump_power_w", "dc_power_w", "ac_power_w", "psu_efficiency",
    "alive_psus", "gpu_temp_hot_c", "gpu_temp_cool_c", "cpu_temp_c", "gpus_throttled",
    "liquid_watts", "air_watts", "coolant_supply_c", "coolant_return_c",
    "coolant_delta_t_c", "flow_lpm", "fan_rpm_pct", "effective_gpu_util_pct",
    "tokens_per_s", "gpu_hours_wasted", "cooling_overhead_pct", "region_temps",
]
# Painted from another part's temperature minus an offset with no floor; now
# floored at the inlet air.
REPAINTED = ("dimm", "nvswitch")
SUMMARY = [
    "peak_dc_w", "steady_dc_w", "idle_dc_w", "peak_tokens_per_s", "gpu_hours_wasted",
    "throttle_seconds", "shutdown", "shutdown_reason",
]

CASES = {"default": Scenario(config=XE9680_H100, workload=TRAINING)}
CASES.update({f"guided:{g.id}": g.scenario for g in GUIDED_SCENARIOS})
CASES.update({f"lab:{lab.id}": Scenario.model_validate(lab.start) for lab in LABS})

# Unchanged from the engine as it stood before the edit.
PINNED = {
    "default": "3e0de5e78e5a9bc2",
    "guided:positional": "b2c4230b503f6cdb",
    "guided:power-plant": "be3237c78122358e",
    "guided:starved": "bb37522f992239db",
    "guided:air-vs-liquid": "81c67735327a201e",
    "guided:populate": "fe4df397b6d94229",   # trip tick's base load, then TI-127
    "guided:warm-water": "52840cd76ac0a6a8",
    "guided:pump-down": "2595239d01b6463f",
    "lab:worst-seat": "b2c4230b503f6cdb",
    "lab:starved-not-stalled": "0d7d20c401a1d3fd",
    "lab:warm-water-pump-down": "e938869bb6c036f1",
}


def digest(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    rows = []
    for s in trace:
        d = s.model_dump()
        row = {k: d[k] for k in LEGACY}
        row["region_temps"] = {k: v for k, v in row["region_temps"].items() if k not in REPAINTED}
        rows.append(row)
    sd = summary.model_dump()
    blob = json.dumps(
        [rows, [e.model_dump() for e in log], {k: sd[k] for k in SUMMARY}], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


@pytest.mark.parametrize("name", sorted(PINNED))
def test_default_parallelism_reproduces_the_trace_from_before_the_pace_model(name):
    assert digest(CASES[name]) == PINNED[name]


def test_every_pinned_case_is_a_shipped_scenario():
    assert set(PINNED) <= set(CASES)


def test_populate_trip_tick_is_the_only_tick_whose_base_load_moved():
    trace, _, _ = simulate(CASES["guided:populate"])
    trips = [i for i in range(1, len(trace)) if trace[i - 1].powered_on and not trace[i].powered_on]
    assert len(trips) == 1
    s = trace[trips[0]]
    assert s.base_power_w > 0 and s.dc_power_w > 0
    parts = (s.cpu_power_w + s.gpu_power_w + s.nic_power_w + s.base_power_w
             + s.fan_power_w + s.pump_power_w)
    assert abs(parts - s.dc_power_w) <= 0.4
    assert all(x.base_power_w == 0 for x in trace[trips[0] + 1:])
