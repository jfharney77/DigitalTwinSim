"""Digest pins: which traces a model change moved, and which it did not.

Three specs rebuilt this engine's guesses as derived models (DCI-033 the gray
link, DCI-038 lossless Ethernet under overload, DCI-048 hash collisions). Each
was allowed to move only the traces its model touches. The digests below are
over the fields the trace had before any of them (``LEGACY_FIELDS``), so a new
optional field cannot hide or fake a change.

Re-pin a digest only together with the spec that moves it, and say so in
``MODEL.md``'s list of moved numbers.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app.engine import simulate
from app.models import Scenario, SimEvent
from app.presets import (
    ALLREDUCE,
    CAMPUS,
    CAMPUS_DAY,
    ELEPHANTS,
    GUIDED_SCENARIOS,
    INCAST,
    SN6000_ADAPTIVE,
    SN6000_STATIC,
    STEADY,
    X800_FABRIC,
)

LEGACY_FIELDS = (
    "t", "demanded_gbps", "delivered_gbps", "lost_gbps", "dropped_pps",
    "pause_events_s", "stall_us_per_s", "worst_link_pct", "mean_link_pct",
    "oversub_ratio", "latency_us", "fct_ms", "allreduce_gbps", "spines_alive",
    "fabric_power_w", "optics_power_w", "asic_power_w", "status_all_green",
    "goodput_penalty_pct", "affected_flow_penalty_pct", "poe_budget_w",
    "poe_demand_w", "devices_powered", "devices_total", "region_load",
    "link_load",
)


def digest(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    rows = [{f: getattr(s, f) for f in LEGACY_FIELDS} for s in trace]
    blob = json.dumps(
        {"trace": rows, "summary": summary.model_dump()},
        sort_keys=True, separators=(",", ":"),
    )
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}
LOSSY = SN6000_STATIC.model_copy(update={"lossless_roce": False})
BIG = {"demand_gbps": 40000}

SCENARIOS: dict[str, Scenario] = {
    # Campus tree: none of the three specs touches it.
    "campus-psu": GUIDED["wire-a-floor"],
    "campus-uplink": GUIDED["uplink-down"],
    # Healthy and uncongested, no gray link.
    "default-get": Scenario(config=SN6000_ADAPTIVE, workload=ALLREDUCE),
    "steady-adaptive": Scenario(config=SN6000_ADAPTIVE, workload=STEADY, duration_s=120),
    # Lossless Ethernet past 100%.
    "lossless-incast": GUIDED["lossless-vs-drop"],
    "hash-collision": GUIDED["hash-collision"],
    # The same incast under the dynamic buffer threshold (DCI-139). New with
    # that spec, which moved no existing trace: static slices are the default.
    "dt-incast": GUIDED["dt-incast"],
    # The other two personalities under stress.
    "lossy-incast": Scenario(config=LOSSY, workload=INCAST.model_copy(update=BIG), duration_s=120),
    "lossy-elephants": Scenario(config=LOSSY, workload=ELEPHANTS.model_copy(update=BIG), duration_s=120),
    "ib-incast": Scenario(config=X800_FABRIC, workload=INCAST.model_copy(update=BIG), duration_s=120),
    "ib-allreduce": GUIDED["ib-vs-ethernet"],
    "ib-sharp": GUIDED["sharp"],
    # The gray link.
    "gray": Scenario(config=SN6000_ADAPTIVE, workload=STEADY, duration_s=120,
                     events=[SimEvent(at_s=60, action="gray-failure")]),
}

BASELINE: dict[str, str] = {
    "campus-psu": "a5163095dfe5ea64",
    "campus-uplink": "db38cd21e5c85f73",
    "default-get": "730d710b204bbf61",
    "dt-incast": "1d1c4118191c15d6",
    "gray": "40e28d8a3ba85186",
    "hash-collision": "734cf0fd0c242edd",
    "ib-allreduce": "ab6e5c441aeb46a3",
    "ib-incast": "8406e738f34f30c0",
    "ib-sharp": "b5c0bfdd52a61816",
    "lossless-incast": "425bd7398a336c91",
    "lossy-elephants": "d87698e0e01e0604",
    "lossy-incast": "a5f53e9379b53040",
    "steady-adaptive": "89def43b2d08d7e3",
}

# What each spec re-pinned, in order. Later entries win.
MOVED_BY: dict[str, dict[str, str]] = {
    "DCI-033": {"gray": "81b1cc0e92571800"},
    "DCI-038": {"hash-collision": "10f68fdc39601378", "lossless-incast": "6e8abf547d78a608"},
    "DCI-048": {
        "default-get": "45e5408aae9ca357",
        "gray": "44874caa6e5b08b5",
        "hash-collision": "9af15c0d6f32ed80",
        "ib-allreduce": "557e10b7189b0aae",
        "ib-sharp": "cd8d292cc875905a",
        "lossy-elephants": "5b2318bed53c546a",
        "steady-adaptive": "d953f15a70ae32fe",
    },
}

PINS: dict[str, str] = dict(BASELINE)
for _moved in MOVED_BY.values():
    PINS.update(_moved)


@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_trace_digest(name):
    assert digest(SCENARIOS[name]) == PINS[name], (
        f"{name}: the trace moved. If a spec meant it to, re-pin and list the "
        "numbers in MODEL.md; otherwise this is a regression."
    )


def test_each_spec_moved_only_what_its_model_touches():
    """DCI-033 is the gray link and nothing else. DCI-038 is lossless Ethernet
    past 100% and nothing else. DCI-048 replaces the hash imbalance, which
    every leaf-spine trace reads. The campus tree has no FEC model, no PFC and
    no ECMP group, so no spec ever re-pins it."""
    assert set(MOVED_BY["DCI-033"]) <= {"gray"}
    assert set(MOVED_BY["DCI-038"]) <= {"lossless-incast", "hash-collision"}
    for moved in MOVED_BY.values():
        assert not {"campus-psu", "campus-uplink"} & set(moved)
        for name, pin in moved.items():
            assert pin != BASELINE[name], f"{name} is listed as moved but did not"
