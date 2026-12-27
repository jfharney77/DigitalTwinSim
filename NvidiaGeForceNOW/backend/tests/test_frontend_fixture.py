"""The frontend's time-ring tests (frontend/test/ringArcs.test.ts, DCI-136) run
against the two traces saved from this engine, trimmed to the fields the ring
reads. This test keeps the saved file equal to what the engine emits today, so
the node tests can never pass on a stale trace.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import STAGES, arithmetic, local_ledger, round_trip_us, simulate
from app.scenarios import TRACES

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "trace.json"
)

# What the ring reads from a step, and nothing else.
FIELDS = (
    "step", "phase",
    "inputUs", "uplinkUs", "renderUs", "encodeUs", "downlinkUs", "decodeUs",
    "displayUs", "roundTripUs", "networkUs", "queueDelayUs",
    "framesSent", "framesPastDeadline",
)


def _trim(trace) -> list[dict]:
    return [
        {k: v for k, v in s.model_dump(by_alias=True).items() if k in FIELDS}
        for s in trace
    ]


def build() -> dict:
    arith = arithmetic().model_dump(by_alias=True)
    return {
        "healthy": _trim(simulate()),
        "pathCollapses": _trim(TRACES["path-collapses"]()),
        "arithmetic": {
            k: arith[k] for k in ("slackUs", "localRoundTripUs", "localLedgerUs")
        },
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_traces_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/trace.json is stale; see this file's docstring"
    )


def test_the_local_ledger_sums_to_the_local_round_trip():
    """DCI-136: the stage split the local ring is drawn from is the engine's
    own local_ledger, every stage present, and it sums to the published total."""
    arith = arithmetic()
    assert list(arith.local_ledger_us) == list(STAGES)
    assert arith.local_ledger_us == local_ledger()
    assert sum(arith.local_ledger_us.values()) == arith.local_round_trip_us == 13_000
    assert round_trip_us(arith.local_ledger_us) == arith.local_round_trip_us
    assert {k: v for k, v in arith.local_ledger_us.items() if v} == {
        "input": 1_000, "render": 7_000, "display": 5_000,
    }


def test_the_fixture_is_small_and_carries_every_field_the_ring_reads():
    data = build()
    assert len(_text(data)) < 20_000
    for step in data["healthy"] + data["pathCollapses"]:
        assert set(step) == set(FIELDS)


# ---- The rate ladder (DCI-308, frontend/src/ratecontrol.ts) --------------------

RATE_FIXTURE = FIXTURE.with_name("ratecontrol.json")


def build_ratecontrol() -> dict:
    """What the page's copy of the frame loop must return: the default
    answer's ladder in full, and a summary of the same run for every policy
    at 36 settings."""
    from app.ratecontrol import (
        LADDER_CAPACITY, LADDER_FRAMES, LAGS_US, POLICIES, expand,
        ratecontrol_response, run_policy,
    )
    from app.engine import BITRATE_4K

    answer = ratecontrol_response().model_dump(by_alias=True)
    caps = expand(LADDER_CAPACITY, LADDER_FRAMES)
    cases = []
    for policy in POLICIES:
        for lag_us in LAGS_US:
            for threshold in (6_000, 8_000, 12_000):
                for pct in (60, 75, 90):
                    r = run_policy(policy, caps, BITRATE_4K, lag_us,
                                   threshold_us=threshold, backoff_pct=pct)
                    cases.append({
                        "policy": policy.id, "lagUs": lag_us, "thresholdUs": threshold,
                        "backoffPct": pct, "late": r["late"],
                        "lateSum": sum(r["late_frames"]),
                        "meanRateBps": r["mean_rate_bps"], "peakUs": r["peak_us"],
                        "backoffs": r["backoffs"], "steps": r["steps"],
                        "lastChange": list(r["events"][-1]) if r["events"] else None,
                    })
    return {
        "fps": answer["fps"],
        "slackUs": answer["slackUs"],
        "controller": answer["controller"],
        "policies": answer["policies"],
        "ladder": answer["ladder"],
        "margins": answer["margins"],
        "cases": cases,
    }


def test_the_saved_ladder_is_what_the_controller_emits():
    data = build_ratecontrol()
    assert len(data["cases"]) == 216
    if os.environ.get("REGEN_FIXTURES"):
        RATE_FIXTURE.write_text(_text(data), encoding="utf-8")
    assert RATE_FIXTURE.exists(), "run with REGEN_FIXTURES=1 to save the ladder fixture"
    assert RATE_FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/ratecontrol.json is stale; regenerate with REGEN_FIXTURES=1"
    )
