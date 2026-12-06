"""The traces as they stood before the fan bill (DCI-054) was added.

The fan bill is additive: it writes new fields and changes nothing else.
Each digest below was taken from the engine before that work began, over
every field the trace, the log and the summary had then. If one moves, an
existing number changed, and the course and the labs quote those numbers.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app.engine import simulate
from app.models import Scenario
from app.presets import EIGHT_COMPUTE, GUIDED_SCENARIOS, STEADY

# Fields added by DCI-054. Everything else is pinned.
ADDED_STATE_FIELDS = {
    "sled_fan_need_pct", "sled_fan_bill_w", "sled_fan_bill_by_power_w",
}
ADDED_SUMMARY_FIELDS = {"fan_bill_wh", "fan_bill_by_power_wh"}

PINNED = {
    "default": "fc1f2042c431a55e43156b537949d1b60bfe6125e1d1a878d2b13c0929a283d0",
    "noisy-neighbor": "bdec9c2fbedac5f31ae0706bd0b8da50fc8d3d58f40b511654cb23c2d8ba6a9a",
    "grid-feed-loss": "65b3172ed770c85e5d472ffdfbe8dea6a248060a2088304d5ee21d2a3e914aca",
    "nplus1-feed-loss": "64d4636c284144519945646d414112333dffa303bc81947442180c5830b9e64e",
    "composability": "0c99a18987d3b8d6373089567013a18ccc681950a775d678d4f419894290f270",
    "power-cap": "8048f578f916bc68ee75d98a4975fa3cc9a632a87eeca77a40324cfdffea2621",
}


def _scenarios() -> dict[str, Scenario]:
    out = {"default": Scenario(config=EIGHT_COMPUTE, workload=STEADY)}
    for g in GUIDED_SCENARIOS:
        out[g.id] = g.scenario
    return out


def digest(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    payload = {
        "trace": [s.model_dump(exclude=ADDED_STATE_FIELDS) for s in trace],
        "log": [e.model_dump() for e in log],
        "summary": summary.model_dump(exclude=ADDED_SUMMARY_FIELDS),
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


@pytest.mark.parametrize("name", sorted(PINNED))
def test_fields_that_existed_before_the_fan_bill_are_byte_identical(name):
    assert digest(_scenarios()[name]) == PINNED[name]
